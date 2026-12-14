"""The allowlisted GBFS systems: the one place a system URL enters the surface.

Three keyless operator feeds, landed in the gods-eye-view bikeshare registry
and checked against their live ``gbfs.json`` discovery documents: AMBici
(nextbike), BiciMAD (EMT Madrid, served by PBSC) and Oslo Bysykkel (Urban
Sharing). The table is the parameter guard (CONN-TRANSIT-MOBILITY-MCP-R001):
a ``system_url`` outside it never reaches the HTTP client, and a feed URL the
discovery document names is fetched only when its host and path pass the
same guards. Licences and credits follow gods-eye-view's DATA_SOURCES.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from scion_sdk.exceptions import RefusalError

#: The discovery document every allowlisted system serves at <system_url>/gbfs.json.
DISCOVERY_PATH = "/gbfs.json"

#: The hosts a discovered feed URL may name: the three systems' own hosts.
ALLOWED_HOSTS = frozenset(
    {"gbfs.nextbike.net", "madrid.publicbikesystem.net", "gbfs.urbansharing.com"}
)

#: A GBFS station feed path, the .json suffix optional (PBSC serves it without).
_FEED_PATH = re.compile(r"/station_(?:information|status)(?:\.json)?$", re.IGNORECASE)


@dataclass(frozen=True)
class System:
    """One allowlisted GBFS system."""

    key: str
    system_url: str
    name: str
    operator: str
    licence: str
    credit: str


SYSTEMS: tuple[System, ...] = (
    System(
        key="ambici",
        system_url="https://gbfs.nextbike.net/maps/gbfs/v2/nextbike_bs",
        name="AMBici",
        operator="Àrea Metropolitana de Barcelona, operated by nextbike",
        licence="CC0-1.0",
        credit="AMBici, Àrea Metropolitana de Barcelona, operated by nextbike",
    ),
    System(
        key="bicimad",
        system_url="https://madrid.publicbikesystem.net/customer/gbfs/v2",
        name="BiciMAD",
        operator="EMT Madrid",
        licence="EMT Madrid open-data terms — reuse with attribution required",
        credit="Powered by EMT de Madrid",
    ),
    System(
        key="oslo-bysykkel",
        system_url="https://gbfs.urbansharing.com/oslobysykkel.no",
        name="Oslo Bysykkel",
        operator="Oslo Bysykkel, via Urban Sharing",
        licence=(
            "NLOD 2.0 (Norwegian Licence for Open Government Data) — attribution required"
        ),
        credit=(
            "Contains data under the Norwegian licence for Open Government data (NLOD) "
            "made available by Oslo Bysykkel"
        ),
    ),
)

SYSTEMS_BY_URL = {system.system_url: system for system in SYSTEMS}


def system_or_refuse(system_url: str) -> System:
    """The allowlisted system a ``system_url`` names, or a typed refusal."""
    system = SYSTEMS_BY_URL.get(system_url)
    if system is None:
        raise RefusalError(
            "UNKNOWN_SYSTEM",
            f"system_url {system_url!r} is not an allowlisted GBFS system",
        )
    return system


def allowed_feed_url(feed_url: str) -> str:
    """The discovered feed URL when its host and path pass the GBFS guards.

    Mirrors the gods-eye-view GBFS source guards: an https URL whose host is
    allowlisted and whose path names a station feed. The ``.json`` suffix is
    optional because PBSC serves its feeds without one.
    """
    parts = urlsplit(feed_url)
    if parts.scheme != "https" or (parts.hostname or "") not in ALLOWED_HOSTS:
        raise RefusalError(
            "FEED_OUTSIDE_ALLOWLIST",
            f"feed URL {feed_url!r} is outside the GBFS host allowlist",
        )
    if not _FEED_PATH.search(parts.path):
        raise RefusalError(
            "FEED_OUTSIDE_ALLOWLIST",
            f"feed URL {feed_url!r} does not name a station feed path",
        )
    return feed_url


@dataclass(frozen=True)
class Dataset:
    """One allowlisted open-data table of a traffic family (CONN-TRANSIT-MOBILITY-MCP-R006)."""

    key: str
    family: str
    dataset_url: str
    name: str
    publisher: str
    licence: str
    credit: str
    timezone: str


#: The family names the two traffic operations serve.
TRAFFIC_COUNTS = "traffic_counts"
PLANNED_ROAD_PROJECTS = "planned_road_projects"

#: Two keyless open-data tables, read through the Socrata SODA resource API.
#: The table is the parameter guard for the traffic operations: a
#: ``source_url`` outside it never reaches the HTTP client.
DATASETS: tuple[Dataset, ...] = (
    Dataset(
        key="nyc-automated-traffic-volume",
        family=TRAFFIC_COUNTS,
        dataset_url="https://data.cityofnewyork.us/resource/7ym2-wayt.json",
        name="Automated Traffic Volume Counts",
        publisher="New York City Department of Transportation",
        licence="NYC Open Data terms of use",
        credit="Automated Traffic Volume Counts, NYC Open Data",
        timezone="America/New_York",
    ),
    Dataset(
        key="nysdot-stip",
        family=PLANNED_ROAD_PROJECTS,
        dataset_url="https://data.ny.gov/resource/ygg4-74a7.json",
        name="Statewide Transportation Improvement Plan",
        publisher="New York State Department of Transportation",
        licence="NY open data terms of use",
        credit="Statewide Transportation Improvement Plan, New York State Department of Transportation",
        timezone="America/New_York",
    ),
)

DATASETS_BY_URL = {dataset.dataset_url: dataset for dataset in DATASETS}


def dataset_or_refuse(source_url: str, family: str) -> Dataset:
    """The allowlisted dataset of a family a ``source_url`` names, or a typed refusal."""
    dataset = DATASETS_BY_URL.get(source_url)
    if dataset is None or dataset.family != family:
        raise RefusalError(
            "UNKNOWN_SOURCE",
            f"source_url {source_url!r} is not an allowlisted {family} dataset",
        )
    return dataset
