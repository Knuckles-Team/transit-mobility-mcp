"""Declared data sources: typed data the SDK reads with `load_declaration`.

The two traffic families declare their own classes, `TrafficCount` and
`RoadProject`, in this connector's ontology: the geospatial-v1 vocabulary
holds no class for them (CONN-TRANSIT-MOBILITY-MCP-R006). The bikeshare
station feeds stay without a source. The twenty classes
`scion_sdk.geospatial.resolve_ontology_class` resolves
(MEDULLA-GEOSPATIAL-R001) carry no station class, and :GroundStation is a
space-object ground site, not a city bike dock; a feed with no class in the
vocabulary is served as read tools, not forced onto a near class
(CONN-TRANSIT-MOBILITY-MCP-R002). See the binding contracts: medulla
specs/geospatial-world-model/contracts/connector-geospatial-mapping.md and
scion-sdk specs/scion-source-ingest/contracts/geospatial-live-feed.md.
"""

from scion_sdk.ingest.live_declaration import source_meta

SCHEMA_VERSION = 1

SOURCES = (
    source_meta(
        tool="transit_mobility_traffic_counts",
        source_id="transit_mobility_traffic_count",
        record_type="TrafficCount",
        id_field="count_id",
        ontology_class="TrafficCount",
        fields={"count_id": "count_id"},
    ),
    source_meta(
        tool="transit_mobility_planned_road_projects",
        source_id="transit_mobility_road_project",
        record_type="RoadProject",
        id_field="project_id",
        ontology_class="RoadProject",
        fields={"project_id": "project_id"},
    ),
)
