"""What the transit surface declares: tool use, links, data locations and roles.

The SDK serves these as the `ontology://` contracts resource and answers "how
do I do task X" from them. Every tool is called by a step and named by a link.
The location holds the bikeshare station data the feeds carry — a data shape
the geospatial-v1 vocabulary declares no class for, which is why the
connector declares no ingest stream (CONN-TRANSIT-MOBILITY-MCP-R002); the
connector's own ontology declares only its sync-lifecycle bookkeeping
(CONN-TRANSIT-MOBILITY-MCP-R003).
"""

from scion_sdk.surface_contracts import (
    BusinessRole,
    DataLocation,
    Refusal,
    SurfaceLink,
    ToolStep,
    ToolUseContract,
)

CONTRACTS = (
    ToolUseContract(
        "read-transit-station-feed",
        (
            ToolStep(
                "transit_mobility_get_station_information",
                params=("system_url",),
                result=("system_url", "last_updated", "ttl", "stations"),
                refusals=(
                    Refusal(
                        "UNKNOWN_SYSTEM",
                        "the system URL is outside the allowlisted GBFS systems",
                    ),
                ),
            ),
            ToolStep(
                "transit_mobility_get_station_status",
                params=("system_url",),
                result=("system_url", "last_updated", "ttl", "stations"),
                refusals=(
                    Refusal(
                        "UNKNOWN_SYSTEM",
                        "the system URL is outside the allowlisted GBFS systems",
                    ),
                    Refusal(
                        "FEED_OUTSIDE_ALLOWLIST",
                        "the discovered feed URL is outside the GBFS host allowlist or names no station feed path",
                    ),
                ),
            ),
        ),
    ),
)
LINKS = (
    SurfaceLink(
        "read-transit-station-feed",
        tools=(
            "transit_mobility_get_station_information",
            "transit_mobility_get_station_status",
        ),
        prompts=("transit-mobility-operator", "transit-mobility-steward"),
        skills=("transit-mobility-operations",),
    ),
)
LOCATIONS = (
    DataLocation(
        "transit_gbfs_station_feed",
        ("BikeshareStation",),
        "TRANSIT_MOBILITY_BASE_URL",
        "transit_mobility_get_station_information",
        federation_key="station_id",
    ),
)
ROLES = (BusinessRole("steward", tasks=("read-transit-station-feed",)),)
