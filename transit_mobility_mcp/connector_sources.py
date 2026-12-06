"""Declared data sources: typed data the SDK reads with `load_declaration`.

The honest gap: this connector declares no ingest source. The GBFS feeds it
reads describe bikeshare stations — fixed city-bike docks with live
availability — and the geospatial-v1 vocabulary declares no class for them:
the twenty classes `scion_sdk.geospatial.resolve_ontology_class` resolves
(MEDULLA-GEOSPATIAL-R001) carry no station class, and :GroundStation is a
space-object ground site, not a city bike dock. The mapping contract binds
every declared stream to a class the vocabulary declares, and the live-feed
contract refuses an `ontology_class` hint outside the vocabulary; a feed
with no class in the vocabulary is served as read tools, not forced onto a
near class. So SOURCES stays empty: station data enters the world model
when medulla's vocabulary decides how, and this connector's surfaces stay
honest until then. See CONN-TRANSIT-MOBILITY-MCP-R002 and the binding
contracts: medulla
specs/geospatial-world-model/contracts/connector-geospatial-mapping.md and
scion-sdk specs/scion-source-ingest/contracts/geospatial-live-feed.md.
"""

SCHEMA_VERSION = 1

SOURCES = ()
