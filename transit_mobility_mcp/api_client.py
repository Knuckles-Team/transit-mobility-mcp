"""The GBFS bikeshare-feed operations. The SDK serves one MCP tool per public method.

Operator GBFS feeds report bikeshare station information (the fixed docks:
id, name, position, capacity) and station status (live bike and dock
availability). The connector reads the two feed operations the
gods-eye-view GBFS reader uses — station_information and station_status —
discovered through each allowlisted system's ``gbfs.json`` and parsed with
the same tolerance for provider field-name variations (station_id vs id,
lat vs latitude, GBFS v3 localized names, PBSC's geofenced_capacity).

The feeds are public documents: read-only, no authentication, no write
path. A ``system_url`` outside the allowlist never reaches the HTTP client,
and a feed URL the discovery document names is fetched only when its host
and path pass the same guards. The connector declares no ingest source:
the geospatial-v1 vocabulary declares no class for bikeshare stations
(CONN-TRANSIT-MOBILITY-MCP-R002).

Two open-data families sit beside the feeds (CONN-TRANSIT-MOBILITY-MCP-R006):
``traffic_counts`` reads one road segment's vehicle-volume series and
``planned_road_projects`` reads one jurisdiction's planned road projects,
both through the Socrata resource API of an allowlisted dataset. A
``source_url`` outside the dataset table never reaches the HTTP client.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import httpx
from scion_sdk.exceptions import RefusalError

from .systems import (
    DISCOVERY_PATH,
    PLANNED_ROAD_PROJECTS,
    TRAFFIC_COUNTS,
    allowed_feed_url,
    dataset_or_refuse,
    system_or_refuse,
)


def _first_present(*values: Any) -> Any:
    """The first value that is not None — the GBFS ``??`` chain."""
    for value in values:
        if value is not None:
            return value
    return None


def _normalize_gbfs_bool(value: Any, fallback: bool = True) -> bool:
    """Coerce a GBFS boolean field: some feeds send 0/1 or yes/no text."""
    if value is None:
        return fallback
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("true", "yes"):
            return True
        if text in ("false", "no"):
            return False
        try:
            return float(text) != 0
        except ValueError:
            return fallback
    return fallback


def _to_non_negative_integer(value: Any) -> int | None:
    """A non-negative integer, or None when the feed's value is not one."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
    else:
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return round(number)


def _coordinate_number(value: Any) -> float:
    """A numeric coordinate without treating blank text or other JSON types as zero."""
    if isinstance(value, bool):
        return math.nan
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value.strip():
        try:
            return float(value.strip())
        except ValueError:
            return math.nan
    return math.nan


def _tidy_station_name(text: str) -> str:
    """JCDecaux contracts prefix names with underscores; an underscore reads as a word break."""
    return re.sub(r"\s*_+\s*", " ", text).strip()


def _station_name(value: Any) -> str:
    """Legacy text or a GBFS v3 localized string, preferring usable English text."""
    if isinstance(value, str):
        return _tidy_station_name(value)
    if not isinstance(value, list):
        return ""
    fallback = ""
    for translation in value:
        if not isinstance(translation, dict):
            continue
        text = translation.get("text")
        if not isinstance(text, str):
            continue
        text = _tidy_station_name(text)
        if not text:
            continue
        if not fallback:
            fallback = text
        language = translation.get("language")
        if isinstance(language, str) and re.match(
            r"^en(?:-|$)", language.strip(), re.IGNORECASE
        ):
            return text
    return fallback


def _extract_stations_array(payload: Any) -> list[Any]:
    """The stations array of a GBFS payload, across the shapes feeds use."""
    data = payload.get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict) and isinstance(data.get("stations"), list):
        return data["stations"]
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, dict) and isinstance(value.get("stations"), list):
                return value["stations"]
    return []


def _dock_capacity(raw: dict[str, Any]) -> int | None:
    """The docks a station physically has.

    PBSC adds the bikes a station accepts in its geofenced area to capacity
    and reports that part as ``geofenced_capacity``; without the extension,
    or when it would exceed the total, capacity is read as given.
    """
    capacity = _to_non_negative_integer(raw.get("capacity"))
    geofenced = _to_non_negative_integer(raw.get("geofenced_capacity"))
    if capacity is None or geofenced is None or geofenced > capacity:
        return capacity
    return capacity - geofenced


def _parse_station_information(payload: Any) -> list[dict[str, Any]]:
    """The station catalog as readable records; stations with invalid positions are skipped."""
    stations: list[dict[str, Any]] = []
    for raw in _extract_stations_array(payload):
        if not isinstance(raw, dict):
            continue
        raw_id = _first_present(raw.get("station_id"), raw.get("id"))
        station_id = "" if raw_id is None else str(raw_id).strip()
        lat = _coordinate_number(_first_present(raw.get("lat"), raw.get("latitude")))
        lon = _coordinate_number(_first_present(raw.get("lon"), raw.get("longitude")))
        if not station_id or not math.isfinite(lat) or not math.isfinite(lon):
            continue
        if abs(lat) > 90 or abs(lon) > 180:
            continue
        stations.append(
            {
                "station_id": station_id,
                "name": _station_name(raw.get("name"))
                or _station_name(raw.get("short_name")),
                "lat": lat,
                "lon": lon,
                "capacity": _dock_capacity(raw),
                "is_installed": _normalize_gbfs_bool(raw.get("is_installed")),
                "is_renting": _normalize_gbfs_bool(raw.get("is_renting")),
                "is_returning": _normalize_gbfs_bool(raw.get("is_returning")),
            }
        )
    return stations


def _parse_station_status(payload: Any) -> list[dict[str, Any]]:
    """The live availability as readable records, as the operator reports it."""
    stations: list[dict[str, Any]] = []
    for raw in _extract_stations_array(payload):
        if not isinstance(raw, dict):
            continue
        raw_id = _first_present(raw.get("station_id"), raw.get("id"))
        station_id = "" if raw_id is None else str(raw_id).strip()
        if not station_id:
            continue
        stations.append(
            {
                "station_id": station_id,
                "num_bikes_available": _to_non_negative_integer(
                    raw.get("num_bikes_available")
                ),
                "num_docks_available": _to_non_negative_integer(
                    raw.get("num_docks_available")
                ),
                "is_installed": _normalize_gbfs_bool(raw.get("is_installed")),
                "is_renting": _normalize_gbfs_bool(raw.get("is_renting")),
                "is_returning": _normalize_gbfs_bool(raw.get("is_returning")),
                "last_reported": _to_non_negative_integer(raw.get("last_reported")),
            }
        )
    return stations


def _feed_entries(feeds: Any) -> list[dict[str, Any]]:
    return (
        [entry for entry in feeds if isinstance(entry, dict)]
        if isinstance(feeds, list)
        else []
    )


def _feeds_from_discovery(payload: Any) -> list[dict[str, Any]]:
    """The feed entries of a ``gbfs.json`` document, preferring the English locale.

    GBFS discovery documents carry their feeds unlocaledd (``data.feeds``)
    or per locale (``data.en.feeds``); some feeds nest them one level
    deeper. The tolerant scan mirrors the gods-eye-view GBFS reader.
    """
    if not isinstance(payload, dict):
        return []
    data = payload.get("data")
    if not isinstance(data, dict):
        return []
    direct = _feed_entries(data.get("feeds"))
    if direct:
        return direct
    english = data.get("en")
    if isinstance(english, dict):
        locale_feeds = _feed_entries(english.get("feeds"))
        if locale_feeds:
            return locale_feeds
    for value in data.values():
        if isinstance(value, dict):
            locale_feeds = _feed_entries(value.get("feeds"))
            if locale_feeds:
                return locale_feeds
    return []


def _discovery_feed_url(payload: Any, feed_name: str) -> str:
    """The URL the discovery document names for one feed, or a typed refusal."""
    for entry in _feeds_from_discovery(payload):
        if entry.get("name") == feed_name:
            url = entry.get("url")
            if isinstance(url, str) and url.strip():
                return url.strip()
    raise ValueError(f"the system's gbfs.json names no {feed_name} feed")


_SEGMENT_ID = re.compile(r"[0-9]{1,10}")
_COUNTY = re.compile(r"[A-Za-z][A-Za-z .'-]{0,39}")
_YEAR_COLUMN = re.compile(r"_([0-9]{4})")
_COUNT_MINUTES = 15
_MAX_ROWS = 5000
_PAGE_ROWS = 1000
_TRAFFIC_ORDER = "yr,m,d,hh,mm,direction,requestid"
_PROJECT_ORDER = "pin,title"


def _bounded_limit(limit: int) -> int:
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= _MAX_ROWS
    ):
        raise RefusalError(
            "INVALID_ARGUMENT", f"limit must be an integer from 1 to {_MAX_ROWS}"
        )
    return limit


def _read_rows(
    http: Any, url: str, params: dict[str, Any], order: str, limit: int
) -> tuple[list[dict[str, Any]], bool]:
    """Read up to `limit` rows in the upstream's `$order`, paging with `$offset`.

    One row past the cap is read to learn whether the window holds more:
    the second value is True when the cap cut the window short.
    """
    rows: list[dict[str, Any]] = []
    while len(rows) <= limit:
        page_size = min(_PAGE_ROWS, limit + 1 - len(rows))
        page = _expect_rows(
            _get_json(
                http,
                url,
                {
                    **params,
                    "$order": order,
                    "$limit": page_size,
                    "$offset": len(rows),
                },
            )
        )
        rows.extend(page)
        if len(page) < page_size:
            break
    return rows[:limit], len(rows) > limit


def _get_json(http: Any, url: str, params: dict[str, Any] | None = None) -> Any:
    """One GET whose reply is a 2xx JSON body, or a typed refusal.

    The SDK client retries but does not raise on an error status, so the
    status is checked here: a non-2xx reply or a body that is not JSON
    refuses and never reaches the parsers as an empty answer.
    """
    try:
        response = http.get(url) if params is None else http.get(url, params=params)
    except httpx.TimeoutException:
        raise RefusalError("TIMEOUT", "the call exceeded its bound") from None
    except httpx.RequestError:
        raise RefusalError(
            "UPSTREAM_UNAVAILABLE", "the upstream is unreachable"
        ) from None
    status = response.status_code
    if status == 429:
        raise RefusalError(
            "RATE_LIMITED", "the upstream rate limited the call (HTTP 429)"
        )
    if status in (400, 422):
        raise RefusalError(
            "INVALID_ARGUMENT", f"the upstream refused the arguments (HTTP {status})"
        )
    if not 200 <= status < 300:
        raise RefusalError(
            "UPSTREAM_UNAVAILABLE", f"the upstream answered HTTP {status}"
        )
    try:
        return response.json()
    except ValueError:
        raise RefusalError(
            "UPSTREAM_UNAVAILABLE", "the upstream body is not JSON"
        ) from None


def _expect_rows(document: Any) -> list[dict[str, Any]]:
    """The documented row array of a SODA reply, or a refusal naming the shape."""
    if not isinstance(document, list) or not all(
        isinstance(row, dict) for row in document
    ):
        shape = (
            f"an object with keys {sorted(document)[:5]}"
            if isinstance(document, dict)
            else f"a {type(document).__name__}"
        )
        raise RefusalError(
            "UPSTREAM_UNAVAILABLE",
            f"the upstream body is {shape}, not an array of row objects",
        )
    return document


def _expect_object(document: Any, what: str) -> dict[str, Any]:
    """A GBFS document object, or a refusal naming the shape."""
    if not isinstance(document, dict):
        raise RefusalError(
            "UPSTREAM_UNAVAILABLE",
            f"the {what} is a {type(document).__name__}, not a JSON object",
        )
    return document


def _count_window_start(raw: dict[str, Any], zone: ZoneInfo) -> str | None:
    """The ISO start, with its offset, of one 15-minute count window, or None when the row names none."""
    try:
        start = datetime(
            int(raw["yr"]),
            int(raw["m"]),
            int(raw["d"]),
            int(raw["hh"]),
            int(raw["mm"]),
            tzinfo=zone,
        )
    except (KeyError, TypeError, ValueError):
        return None
    return start.isoformat(timespec="minutes")


def _parse_traffic_counts(
    rows: list[dict[str, Any]], zone: ZoneInfo
) -> list[dict[str, Any]]:
    """Traffic count records, one per segment, direction and 15-minute window, in the upstream's order."""
    counts: list[dict[str, Any]] = []
    for raw in rows:
        segment_id = str(raw.get("segmentid") or "").strip()
        window_start = _count_window_start(raw, zone)
        volume = _to_non_negative_integer(raw.get("vol"))
        if not segment_id or window_start is None or volume is None:
            continue
        direction = str(raw.get("direction") or "").strip()
        counts.append(
            {
                "count_id": f"{segment_id}:{direction}:{window_start}",
                "segment_id": segment_id,
                "street": str(raw.get("street") or "").strip(),
                "from_street": str(raw.get("fromst") or "").strip(),
                "to_street": str(raw.get("tost") or "").strip(),
                "direction": direction,
                "borough": str(raw.get("boro") or "").strip(),
                "window_start": window_start,
                "window_minutes": _COUNT_MINUTES,
                "volume": volume,
                "geometry_wkt": str(raw.get("wktgeom") or "").strip(),
            }
        )
    return counts


def _number_or_none(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _parse_road_projects(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Planned road project records, one per improvement-plan row with an id."""
    projects: list[dict[str, Any]] = []
    for raw in rows:
        project_id = str(raw.get("pin") or "").strip()
        if not project_id:
            continue
        funding_by_year = {
            match.group(1): amount
            for key, value in raw.items()
            if (match := _YEAR_COLUMN.fullmatch(key))
            and (amount := _number_or_none(value)) is not None
        }
        projects.append(
            {
                "project_id": project_id,
                "title": str(raw.get("title") or "").strip(),
                "description": str(raw.get("description") or "").strip(),
                "county": str(raw.get("county") or "").strip(),
                "region": str(raw.get("region") or "").strip(),
                "mpo": str(raw.get("mpo") or "").strip(),
                "agency": str(raw.get("agency") or "").strip(),
                "fund_types": str(raw.get("fund_types_all") or "").strip(),
                "funding_by_year": funding_by_year,
                "federal_aid_cost": _number_or_none(raw.get("fa_cost")),
                "non_federal_aid_cost": _number_or_none(raw.get("nfarollup")),
            }
        )
    return projects


class Api:
    """One method per GBFS bikeshare-feed or traffic operation."""

    def __init__(self, http: Any) -> None:
        self._http = http

    def _read_feed(self, system_url: str, feed_name: str) -> dict[str, Any]:
        """Discover the system's feed URL and read the feed document."""
        system = system_or_refuse(system_url)
        discovery_url = system.system_url + DISCOVERY_PATH
        discovery = _expect_object(
            _get_json(self._http, discovery_url), "discovery document"
        )
        feed_url = _discovery_feed_url(discovery, feed_name)
        feed_url = allowed_feed_url(urljoin(discovery_url, feed_url))
        return _expect_object(_get_json(self._http, feed_url), "feed document")

    def get_station_information(self, system_url: str) -> dict[str, Any]:
        """GET <system_url>/gbfs.json then the station_information feed: read one system's station catalog.

        `system_url` names an allowlisted GBFS system (the connector's
        systems catalog resource lists them); a URL outside the allowlist
        refuses. The stations carry their ids, names, positions and dock
        capacities as the operator publishes them. Read-only: the feed is a
        public document.
        """
        document = self._read_feed(system_url, "station_information")
        return {
            "system_url": system_url,
            "last_updated": document.get("last_updated"),
            "ttl": document.get("ttl"),
            "stations": _parse_station_information(document),
        }

    def get_station_status(self, system_url: str) -> dict[str, Any]:
        """GET <system_url>/gbfs.json then the station_status feed: read one system's live availability.

        `system_url` names an allowlisted GBFS system; a URL outside the
        allowlist refuses. Each station reports the bikes and docks
        available and the operator's own operational flags, as the feed
        states them. Read-only: the feed is a public document.
        """
        document = self._read_feed(system_url, "station_status")
        return {
            "system_url": system_url,
            "last_updated": document.get("last_updated"),
            "ttl": document.get("ttl"),
            "stations": _parse_station_status(document),
        }

    def traffic_counts(
        self,
        source_url: str,
        segment_id: str,
        year: int | None = None,
        limit: int = 1000,
    ) -> dict[str, Any]:
        """GET <source_url>?segmentid=...: read the count series of one road segment.

        Coverage: the allowlisted dataset is one city's (New York City)
        automated traffic volume counts, not national data; a segment
        outside that city has no series. `source_url` names an allowlisted
        traffic-count dataset; a URL outside the allowlist refuses before
        any request. `segment_id` is the dataset's road segment id (digits).
        `year` narrows the series to one calendar year. Rows are read in
        window order and paged until the window is exhausted or `limit`
        (1 to 5000) rows are read; `truncated` is true when the cap cut the
        series short, so a caller never mistakes it for the whole window.
        Each record is one direction's vehicle volume in one 15-minute
        window; the series states its first and last window. Read-only: the
        dataset is a public document of vehicle volumes, never of people.
        """
        dataset = dataset_or_refuse(source_url, TRAFFIC_COUNTS)
        if not isinstance(segment_id, str) or not _SEGMENT_ID.fullmatch(segment_id):
            raise RefusalError("INVALID_ARGUMENT", "segment_id must be digits")
        limit = _bounded_limit(limit)
        params: dict[str, Any] = {"segmentid": segment_id}
        if year is not None:
            if (
                isinstance(year, bool)
                or not isinstance(year, int)
                or not 1900 <= year <= 2200
            ):
                raise RefusalError("INVALID_ARGUMENT", "year must be a four-digit year")
            params["yr"] = str(year)
        rows, truncated = _read_rows(
            self._http, dataset.dataset_url, params, _TRAFFIC_ORDER, limit
        )
        counts = _parse_traffic_counts(rows, ZoneInfo(dataset.timezone))
        window_end = None
        if counts:
            window_end = (
                datetime.fromisoformat(counts[-1]["window_start"])
                + timedelta(minutes=_COUNT_MINUTES)
            ).isoformat(timespec="minutes")
        return {
            "source_url": source_url,
            "segment_id": segment_id,
            "count_window": {
                "start": counts[0]["window_start"] if counts else None,
                "end": window_end,
            },
            "counts": counts,
            "truncated": truncated,
        }

    def planned_road_projects(
        self, source_url: str, county: str, limit: int = 1000
    ) -> dict[str, Any]:
        """GET <source_url>?county=...: read the planned road projects of one jurisdiction.

        Coverage: the allowlisted dataset is one state's (New York State)
        transportation improvement plan, not national data; a county outside
        that state has no projects. `source_url` names an allowlisted
        planned-project dataset; a URL outside the allowlist refuses before
        any request. `county` names the jurisdiction the plan lists the
        project under, matched without regard to case. Rows are read in
        project-id order and paged until the plan is exhausted or `limit`
        (1 to 5000) rows are read; `truncated` is true when the cap cut the
        list short. Each record carries the plan's project id, title,
        description, agency and funding as the publisher states them.
        Read-only: the plan is a public document.
        """
        dataset = dataset_or_refuse(source_url, PLANNED_ROAD_PROJECTS)
        if not isinstance(county, str) or not _COUNTY.fullmatch(county):
            raise RefusalError("INVALID_ARGUMENT", "county must be a jurisdiction name")
        limit = _bounded_limit(limit)
        params = {"county": county.strip().upper()}
        rows, truncated = _read_rows(
            self._http, dataset.dataset_url, params, _PROJECT_ORDER, limit
        )
        return {
            "source_url": source_url,
            "county": params["county"],
            "projects": _parse_road_projects(rows),
            "truncated": truncated,
        }
