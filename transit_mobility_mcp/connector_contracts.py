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
                    Refusal(
                        "UPSTREAM_UNAVAILABLE",
                        "the feed host answered an error status or a body that is not a JSON object",
                    ),
                    Refusal("RATE_LIMITED", "the feed host throttled the request"),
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
                        "UPSTREAM_UNAVAILABLE",
                        "the feed host answered an error status or a body that is not a JSON object",
                    ),
                    Refusal("RATE_LIMITED", "the feed host throttled the request"),
                    Refusal(
                        "FEED_OUTSIDE_ALLOWLIST",
                        "the discovered feed URL is outside the GBFS host allowlist or names no station feed path",
                    ),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "read-traffic-counts",
        (
            ToolStep(
                "transit_mobility_traffic_counts",
                params=("source_url", "segment_id", "year", "limit"),
                result=(
                    "source_url",
                    "segment_id",
                    "count_window",
                    "counts",
                    "truncated",
                ),
                refusals=(
                    Refusal(
                        "UNKNOWN_SOURCE",
                        "the source URL is outside the allowlisted traffic count datasets",
                    ),
                    Refusal(
                        "INVALID_ARGUMENT",
                        "the segment id, year or limit is not a valid value",
                    ),
                    Refusal(
                        "UPSTREAM_UNAVAILABLE",
                        "the dataset host did not answer, answered an error status, or sent a body that is not an array of row objects",
                    ),
                    Refusal("RATE_LIMITED", "the dataset host throttled the request"),
                ),
            ),
        ),
    ),
    ToolUseContract(
        "read-planned-road-projects",
        (
            ToolStep(
                "transit_mobility_planned_road_projects",
                params=("source_url", "county", "limit"),
                result=("source_url", "county", "projects", "truncated"),
                refusals=(
                    Refusal(
                        "UNKNOWN_SOURCE",
                        "the source URL is outside the allowlisted planned road project datasets",
                    ),
                    Refusal(
                        "INVALID_ARGUMENT",
                        "the county or limit is not a valid value",
                    ),
                    Refusal(
                        "UPSTREAM_UNAVAILABLE",
                        "the dataset host did not answer, answered an error status, or sent a body that is not an array of row objects",
                    ),
                    Refusal("RATE_LIMITED", "the dataset host throttled the request"),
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
    SurfaceLink(
        "read-traffic-counts",
        tools=("transit_mobility_traffic_counts",),
        prompts=("transit-mobility-operator", "transit-mobility-steward"),
        skills=("transit-mobility-operations",),
    ),
    SurfaceLink(
        "read-planned-road-projects",
        tools=("transit_mobility_planned_road_projects",),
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
    DataLocation(
        "transit_traffic_counts",
        ("TrafficCount",),
        "TRANSIT_MOBILITY_BASE_URL",
        "transit_mobility_traffic_counts",
        federation_key="count_id",
    ),
    DataLocation(
        "transit_planned_road_projects",
        ("RoadProject",),
        "TRANSIT_MOBILITY_BASE_URL",
        "transit_mobility_planned_road_projects",
        federation_key="project_id",
    ),
)
ROLES = (
    BusinessRole(
        "steward",
        tasks=(
            "read-transit-station-feed",
            "read-traffic-counts",
            "read-planned-road-projects",
        ),
    ),
)
