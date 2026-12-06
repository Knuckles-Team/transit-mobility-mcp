# CONN-TRANSIT-MOBILITY-MCP — Plan

## Architecture

`transit_mobility_mcp/systems.py` holds the allowlisted-systems table — the
one place a system URL enters the surface — with the host and path guards a
discovered feed URL must pass. `transit_mobility_mcp/api_client.py` holds one
method per GBFS feed operation: discover through the system's `gbfs.json`,
guard the discovered URL, read the feed, parse it with the tolerance the
gods-eye-view GBFS reader uses. `transit_mobility_mcp/resources.py` serves
the read-only systems catalog as the `connector://systems` MCP resource.
`transit_mobility_mcp/auth.py` builds the client from SDK components
(`NoAuth` — the feeds are public documents). The SDK `Connector` and `run`
entry serve one tool per method, the prompts, skills, ontology resources and
the (empty) source declaration.

## Interfaces

Entry point `scion_sdk.connector`: `transit-mobility-mcp = "transit_mobility_mcp:connector"`.
Settings: `TRANSIT_MOBILITY_BASE_URL` (the client's anchor; every request
names an allowlisted absolute URL). Tools:
`transit_mobility_get_station_information`,
`transit_mobility_get_station_status`. Resource: `connector://systems`.
Sources: none (the honest gap of R002).

## Reuse

Auth, TLS, delegation and retries: `scion_sdk.auth.client_factory`. The GBFS
parse tolerance and the host/path guards: the gods-eye-view GBFS reader
(`src/sources/gbfsStations.js`, `src/data/gbfsSource.js`), mirrored here.
The geospatial vocabulary and its resolver boundary: medulla geospatial-v1
(MEDULLA-GEOSPATIAL-R001) and `scion_sdk.geospatial.resolve_ontology_class`
(SCION-SOURCE-INGEST-R018). The source lifecycle a future mapping would
ride: SCION-SOURCE-INGEST-R001.

## Decisions

- Discovery, not hardcoded feed URLs: each tool reads the system's
  `gbfs.json` and resolves the feed URL from it, so a system that moves its
  feeds keeps working; the discovered URL still passes the host and path
  guards before the client fetches it.
- The allowlisted-systems table is the parameter guard: an exact-match
  lookup refuses every URL outside the three landed systems, and the
  discovered-URL guards (https, allowlisted host, station-feed path) are the
  second layer — stricter than a character-set regex because the systems
  are known, keyless and few.
- The honest gap instead of a forced mapping: the vocabulary declares no
  class for bikeshare stations (`:GroundStation` is a space-object ground
  site), so `SOURCES` stays empty and the feeds are served as read tools;
  the declared data resource is the read-only systems catalog, which is the
  surface standard's second resource path.
- One tool per feed operation, not one tool per system: the system is a
  parameter of the two public feed operations (never a dispatch tool).
- Bookkeeping-only ontology: the connector declares `TransitSyncRun`, never
  a domain class (the medulla mapping contract).
- No retention code: the window fact is governed engine-side (R005).
- Public documents need no token: `NoAuth`, no secret in source or config.
