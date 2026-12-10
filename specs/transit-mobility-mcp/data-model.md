# CONN-TRANSIT-MOBILITY-MCP — Data model

## Entities

- **System** (`transit_mobility_mcp/systems.py`): a frozen record with `key`, `system_url`, `name`, `operator`, `licence` and `credit`. The static `SYSTEMS` table holds the allowlisted systems (`CONN-TRANSIT-MOBILITY-MCP-R002`).
- **Station record** (returned by the tools): `station_id`, `name`, `lat`, `lon`, `capacity` and the three operational flags (`CONN-TRANSIT-MOBILITY-MCP-R001`).
- **Status record** (returned by the tools): `station_id`, bikes and docks available, the flags and `last_reported` (`CONN-TRANSIT-MOBILITY-MCP-R001`).
- **TransitSyncRun** (ontology): a sub-class of `core:Event` with the property `syncsSystem` (`CONN-TRANSIT-MOBILITY-MCP-R003`).

The connector stores none of these. Each is built per call or read from static data.
