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
station ingest path exists today (CONN-TRANSIT-MOBILITY-MCP-R002); the traffic
families declare their own sources (CONN-TRANSIT-MOBILITY-MCP-R006). When a vocabulary
decision lands, station ingestion rides the SDK source lifecycle
(SCION-SOURCE-INGEST-R001) with no connector-side change to the reads.

## Cross-repo seams

- Binds the medulla contract `specs/geospatial-world-model/contracts/connector-geospatial-mapping.md` (MEDULLA-GEOSPATIAL-R001 vocabulary, MEDULLA-GEOSPATIAL-R002 shapes): the connector declares no station stream because the vocabulary declares no class for bikeshare stations; it never forces a mapping and never redeclares a domain class.
- Binds the scion-sdk contract `specs/scion-source-ingest/contracts/geospatial-live-feed.md` (SCION-SOURCE-INGEST-R018/R018.1): the convention admits only classes the vocabulary declares, which is the reason the gap is honest; the ethics line (no person class, no natural-person subject) is stated in the prompts, the skill and this spec.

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

## User Scenarios & Testing

### User Story 1 - Read a bikeshare system (Priority: P1)

An operator reads the station catalog and the live availability of one allowlisted bikeshare system.

**Acceptance Scenarios**:

1. **Given** an allowlisted system URL, **When** the station information tool runs, **Then** the reply carries the stations with ids, names, positions and capacities.
2. **Given** an allowlisted system URL, **When** the station status tool runs, **Then** the reply carries bikes and docks available per station.
3. **Given** a system URL outside the allowlist, **When** either tool runs, **Then** the call refuses and no request leaves the connector.

### User Story 2 - Discover what the connector reads (Priority: P2)

A caller lists the allowlisted systems and sees that no ingest source exists yet.

**Acceptance Scenarios**:

1. **Given** the served connector, **When** a caller reads `connector://systems`, **Then** the reply lists each system with its operator, licence and credit.
2. **Given** the declared sources, **When** the SDK loads them, **Then** the list is empty.

### User Story 3 - Stations, never people (Priority: P2)

A steward checks that the surface models infrastructure only.

**Acceptance Scenarios**:

1. **Given** the connector declarations, **When** the steward inspects them, **Then** no stream, field or class names a person.

### Edge Cases

- A discovery document that names no feed of the requested kind refuses with a clear message.
- A discovered feed URL on a host outside the allowlist refuses before any fetch.
- A discovered feed path that names no station feed refuses before any fetch.
- A relative feed URL resolves against the system discovery URL, then passes the same guards.
- A station with a missing id or an invalid position is skipped from the catalog, not returned.
- A feed document that is not a JSON object yields an empty station list.

## Assumptions

- The operator feeds stay public documents that need no credential.
- The geospatial vocabulary declares no bikeshare station class until medulla decides one.
- The `scion-sdk` runtime owns serving, transport, retries and the source lifecycle.

## Cross-connector use cases

The station feeds and the planned road families join with the classes other fleet
connectors serve through the identities below. Each competency question joins this
connector's records with the records of at least two other fleet connectors.

### CQ-1 Which bikeshare stations sit on or near the planned road projects that the land-record connectors map for the same jurisdiction?

- Join keys: station latitude and longitude to parcel and road-project geometry; jurisdiction id
- OWL: station feed records are place records; planned road projects join onto `core:WorkItem` and parcel features onto `core:Feature`
- SHACL: every station record names its system and a latitude and longitude
- UQL: SELECT ?s ?p WHERE { ?s a core:Place ; core:partOf ?j . ?p a core:WorkItem ; core:partOf ?j }

### CQ-2 Which stations are fully docked while the weather and air-quality connectors report a hazard at the same place and hour?

- Join keys: station place id and observation hour to the weather and air-quality observation place and hour
- OWL: station status records and hazard observations are `core:Observation` records at a shared `core:Place`
- SHACL: every station status record carries one observation time with a time zone
- UQL: SELECT ?s ?h WHERE { ?s a core:Observation ; core:observedAt ?pl . ?h a core:Observation ; core:observedAt ?pl }

### CQ-3 Which traffic count series and station status series move together on the road segments that the transit connectors and the satellite-earth connectors both cover?

- Join keys: road segment id and window start to station place id and window start
- OWL: traffic counts and station status records are `core:Observation` records with the same place link
- SHACL: every traffic count names its road segment and a count window
- UQL: SELECT ?c ?s WHERE { ?c a core:Observation ; core:observedAt ?pl . ?s a core:Observation ; core:observedAt ?pl }

Cross-repo ID: PIPE-PAGES-R071 (pipelines' video hosting rule — the release-asset publication of CONN-TRANSIT-MOBILITY-MCP-R008; it resolves against pipelines' main when its hosting PR merges).
