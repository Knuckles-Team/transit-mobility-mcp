# CONN-TRANSIT-MOBILITY-MCP — Transit Mobility connector

Owner: transit-mobility-mcp.

## Outcome

The transit connector serves the allowlisted operator GBFS bikeshare feeds
over MCP: one read tool per feed operation (station information and station
status), discovered through each system's `gbfs.json` and parsed with the
tolerance the feeds' provider variations demand. The connector declares no
ingest source: the geospatial-v1 vocabulary declares no class for bikeshare
stations, so the feeds stay read tools and the honest gap is declared, not
forced onto a near class — station data enters the world model when
medulla's vocabulary decides how, with no person as a subject anywhere in
the feeds.

## Caller chain

A caller reads a system through the served tools
`transit_mobility_get_station_information` and
`transit_mobility_get_station_status`
(`transit_mobility_mcp/api_client.py`); the SDK serves one tool per `Api`
method and the read-only systems catalog (`transit_mobility_mcp/resources.py`)
as the `connector://systems` resource. The allowlisted-systems table
(`transit_mobility_mcp/systems.py`) guards every URL the client fetches. No
ingest path exists today (CONN-TRANSIT-MOBILITY-MCP-R002); when a vocabulary
decision lands, ingestion rides the SDK source lifecycle
(SCION-SOURCE-INGEST-R001) with no connector-side change to the reads.

## Cross-repo seams

- Binds the medulla contract `specs/geospatial-world-model/contracts/connector-geospatial-mapping.md` (MEDULLA-GEOSPATIAL-R001 vocabulary, MEDULLA-GEOSPATIAL-R002 shapes): the connector declares no stream because the vocabulary declares no class for bikeshare stations; it never forces a mapping and never re-declares a domain class.
- Binds the scion-sdk contract `specs/scion-source-ingest/contracts/geospatial-live-feed.md` (SCION-SOURCE-INGEST-R018/R018.1): the resolver boundary `resolve_ontology_class` (the twenty classes, every other hint refused) is the reason the gap is honest; the ethics line (no person class, no natural-person subject) is stated in the prompts, the skill and this spec.

## Scope

In scope: the feed operations, the allowlist guards, the honest-gap source
declaration, the systems catalog resource, the prompts, skills and ontology
bookkeeping of the transit surface.
Out of scope: server start, tests of SDK behavior, version files, container
rendering and gates (the SDK and pipelines own them); the geospatial
vocabulary itself (medulla); retention enforcement (the engine); rider or
person data (out of scope by the feeds' own terms).

## Why a new spec

No spec in this repository owns the transit operations, and no connector
spec owns the GBFS feed surface. The geospatial vocabulary this connector
would map onto is owned by medulla (MEDULLA-GEOSPATIAL); the adapter family
convention is owned by scion-sdk (SCION-SOURCE-INGEST-R018). This spec owns
this connector's behavior against those contracts, including the honest gap
they leave open.
