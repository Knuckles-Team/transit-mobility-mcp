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
