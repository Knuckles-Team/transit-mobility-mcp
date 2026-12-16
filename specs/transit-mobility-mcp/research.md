# CONN-TRANSIT-MOBILITY-MCP — Research

Governing spec: [spec.md](spec.md). Plan: [plan.md](plan.md).

## Grounding

- Entry point: `transit_mobility_mcp/__init__.py:8` builds the `Connector` the SDK serves, one tool per `Api` method.
- Caller: the served tools reach `transit_mobility_mcp/api_client.py:269` (`get_station_information`) and `:286` (`get_station_status`).
- Shared read path: `transit_mobility_mcp/api_client.py:259` (`Api._read_feed`) discovers, guards and reads.
- Parsers: `transit_mobility_mcp/api_client.py:149` and `:179`; discovery scan at `:215` and `:243`.
- Allowlist guards: `transit_mobility_mcp/systems.py:77` (`system_or_refuse`) and `:85` (`allowed_feed_url`); hosts at `:22`, path pattern at `:27`.
- Data store: none. The systems table at `transit_mobility_mcp/systems.py:42` is static data.
- Client declaration: `transit_mobility_mcp/auth.py:11` sets the base URL setting and `NoAuth` at `:12`.
- Contract: `transit_mobility_mcp/connector_contracts.py:30` and `:45` declare the typed refusals.
- Resource: `transit_mobility_mcp/resources.py:25` serves `connector://systems`.
- Source declaration: `transit_mobility_mcp/connector_sources.py:22` holds `SOURCES = ()`.
- Ontology: `transit_mobility_mcp/ontology/transit-mobility.ttl:1`.
- SDK error path: `Api` methods run in `scion_sdk/mcp/_method_invoke.py:136` with no exception handling. The middleware at `scion_sdk/mcp/middleware.py:125` keeps three kinds of error as they are (`scion_sdk/mcp/middleware.py:59`). They are an error with an integer `code` and string `reason`, a `PermissionError` and a `ToolError`. A plain `ValueError` or `TypeError` reaches the FastMCP handler (`fastmcp/server/middleware/error_handling.py:105`). The caller then sees JSON-RPC error -32602 `Invalid params` with the exception text. No code under `scion_sdk/mcp/` reads `ToolStep.refusals`. The `Refusal` entries only feed the contracts graph (`scion_sdk/surface_contracts/__init__.py:335`).
- Existing rows: `CONN-TRANSIT-MOBILITY-MCP-R001`, `CONN-TRANSIT-MOBILITY-MCP-R002`, `CONN-TRANSIT-MOBILITY-MCP-R003`, `CONN-TRANSIT-MOBILITY-MCP-R004`.
- Cross-repo rows: `MEDULLA-GEOSPATIAL-R001` and `MEDULLA-GEOSPATIAL-R002` (vocabulary and shapes).
- Cross-repo rows: `SCION-SOURCE-INGEST-R001` (source lifecycle) and `SCION-SOURCE-INGEST-R018` (live-feed convention).

## Assumptions

- A-1: The feeds are public documents that need no credential. Status: resolved-by-fact `transit_mobility_mcp/auth.py:12`. Decision: use `NoAuth`.
- A-2: The vocabulary has no bikeshare station class. Status: resolved-by-fact `transit_mobility_mcp/connector_sources.py:1` and `CONN-TRANSIT-MOBILITY-MCP-R002`. Decision: declare no station source; the traffic families declare their own classes and sources (CONN-TRANSIT-MOBILITY-MCP-R006).
- A-3: One feed URL host list covers the three systems. Status: resolved-by-fact `transit_mobility_mcp/systems.py:22`. Decision: guard every discovered URL against it.
- A-4: Callers retry a failed read. Status: decided D-1. Decision: reads are idempotent and keep no state, so a retry is safe.
- A-5: A discovery document without the requested feed refuses. Status: decided D-2. Decision: the refusal is a plain `ValueError` at `transit_mobility_mcp/api_client.py:250`; it carries no typed code, so rows list only declared codes.

## Gap sweep

- crud: CONN-TRANSIT-MOBILITY-MCP-R001
- consumers: CONN-TRANSIT-MOBILITY-MCP-R002
- config: n/a: the only setting is the SDK-owned base URL; the connector adds no knob
- docs: CONN-TRANSIT-MOBILITY-MCP-R002
- observability: n/a: the SDK serves trace events and metrics; the connector adds none
- security-privacy: CONN-TRANSIT-MOBILITY-MCP-R004
- performance: n/a: each call makes two bounded reads and holds no state
- deploy: n/a: the fleet pipeline builds the image; the connector has no deploy step of its own
- non-goals: CONN-TRANSIT-MOBILITY-MCP-R002

## Contradictions

- same-repo: none found against the rows of this repository
- cross-repo-index: none found; the connector cites only the geospatial and source-ingest rows above
- constitution: none found
- ecosystem-boundaries: none found; the connector owns one external system's calls and depends on `scion-sdk` only
- C-1: Row R001 says a refused URL gets a typed reason; the code raises a plain ValueError, the contract names the typed code, and the SDK does not map it. Resolution: decided D-3.

## Decisions

- D-1: Reads are idempotent and keep no state, so a caller may retry.
- D-2: A discovery document without the requested feed raises a plain `ValueError`; the contract declares no code for it.
- D-3: The typed codes live in the surface contract (`transit_mobility_mcp/connector_contracts.py:30`). The wire carries -32602 `Invalid params` with the `ValueError` text. Mapping codes onto errors belongs to scion-sdk. (Superseded by CONN-TRANSIT-MOBILITY-MCP-R005: SDK 0.16 ships `RefusalError`, so the declared `UNKNOWN_SYSTEM` and `FEED_OUTSIDE_ALLOWLIST` refusals now ride the typed-refusal exception and carry their codes. The code-less missing-feed refusal of A-5/D-2 stays a plain `ValueError`.)
- D-4: The cross-repo rows stay cited as written. The `contract-coverage` gate and the cross-repo index check them once the index is available.
- D-5: The two guards without a bound test stay in `CONN-TRANSIT-MOBILITY-MCP-R001`. The failure-mode cells say so instead of claiming test coverage.
- D-6: The contract file lives in the package, outside `specs/`. This spec records the missing `FEED_OUTSIDE_ALLOWLIST` entry on the station information tool and leaves the code unchanged.

## Alternatives

- Map stations onto the nearest geospatial class. Rejected: the mapping contract refuses a hint outside the vocabulary.
- Serve one tool per system. Rejected: the system URL is a parameter of one operation.
- Follow any URL the discovery document names. Rejected: an unguarded fetch breaks the host allowlist.
- Cache feed documents in the connector. Rejected: the feeds publish their own TTL and the connector holds no state.

## Review

Author: connector author agent
Reviewer: independent reviewer agent
- R-1: The surface contract codes are not mapped onto the raised errors; C-1 and D-3 claimed the SDK maps them, which is false. Closed by: decided D-3
- R-2: Grounding cited `auth.py` one line late and A-5 cited the `ValueError` at the wrong line; both are corrected. Closed by: CONN-TRANSIT-MOBILITY-MCP-R001
- R-3: No bound test covers the missing-feed refusal (`api_client.py:250`) or the non-station feed path refusal (`systems.py:95`). Closed by: decided D-5
- R-4: The contract declares `FEED_OUTSIDE_ALLOWLIST` only on the station status tool, yet `Api._read_feed` guards both tools. Closed by: decided D-6
- R-5: `spec.md` and `requirements.md` named `scion_sdk.geospatial.resolve_ontology_class`; the installed scion-sdk has no such module. The text now cites the live-feed convention only. Closed by: CONN-TRANSIT-MOBILITY-MCP-R002
R-6: The cited cross-repo rows `MEDULLA-GEOSPATIAL-*` and `SCION-SOURCE-INGEST-*` are absent from the local medulla and scion-sdk spec trees, and the installed scion-sdk has no `geospatial` module. Closed by: decided D-4
- The hosting rule and the digest reference implementation are owned in pipelines (PIPE-PAGES-R071): CONN-TRANSIT-MOBILITY-MCP-R007 and CONN-TRANSIT-MOBILITY-MCP-R008 consume them by reference; this connector commits the scene sources, the digest record and the README embed.
