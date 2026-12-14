# CONN-TRANSIT-MOBILITY-MCP — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).
Component: Connector
Code: ../../transit_mobility_mcp/api_client.py ../../transit_mobility_mcp/systems.py ../../transit_mobility_mcp/resources.py ../../transit_mobility_mcp/connector_sources.py ../../tests/

## Summary

The connector serves two read-only tools over the allowlisted operator bikeshare feeds. Each tool discovers a feed through the system's discovery document and parses the station document. The live caller is a fleet agent reaching the server through arbora. The runtime owner is `scion-sdk`, whose `Connector` and `client_factory` this package reuses. The station feeds declare no ingest source, because the geospatial vocabulary has no bikeshare station class (CONN-TRANSIT-MOBILITY-MCP-R002); the traffic count and planned road project reads declare their own sources and classes (CONN-TRANSIT-MOBILITY-MCP-R006).

## Technical Context

- **Language/Version**: Python 3.12–3.14
- **Primary Dependencies**: `scion-sdk`, and the SDK HTTP client
- **Storage**: N/A; the connector stores nothing and each call is stateless
- **Testing**: pytest with a mocked HTTP client; the SDK pytest plugin for generated behavior tests
- **Target Platform**: Linux containers built by the fleet pipeline
- **Project Type**: connector (MCP server)
- **Performance Goals**: two HTTP reads per tool call; no retained state
- **Constraints**: public documents only; every fetched URL passes the allowlist guards
- **Scale/Scope**: two served tools, one resource, three allowlisted systems

## Constitution Check

- One owner per concept: pass. The connector owns the feed reads and the allowlist; the vocabulary belongs to medulla and the runtime to `scion-sdk`.
- Connectors depend on the SDK only: pass. The package imports `scion_sdk` and the standard library.
- No ratchets: pass. The rows add no suppression.

## Project Structure

```text
transit_mobility_mcp/__init__.py          existing  Connector declaration
transit_mobility_mcp/api_client.py        existing  Api: two feed reads and the tolerant parsers
transit_mobility_mcp/systems.py           existing  allowlisted systems table and URL guards
transit_mobility_mcp/resources.py         existing  connector://systems resource
transit_mobility_mcp/auth.py              existing  client factory with no outbound auth
transit_mobility_mcp/connector_contracts.py existing tool-use contracts and typed refusals
transit_mobility_mcp/connector_sources.py existing  empty source declaration
transit_mobility_mcp/ontology/            existing  sync bookkeeping ontology
transit_mobility_mcp/prompts/             existing  packaged prompts
transit_mobility_mcp/skills/              existing  packaged skills
tests/test_api_client.py                  existing  offline connector tests
```

## Phase 0: Research

No unknowns remain. [research.md](research.md) grounds each row in code and records the decisions.

## Phase 1: Design

- **Owner:** transit-mobility-mcp owns every row; `scion-sdk` owns serving and the source lifecycle.
- **Cohesion:** the API client reads and parses; `systems.py` alone decides which URLs are allowed.
- **Dependency direction:** the package depends on `scion-sdk` only; nothing depends on it.
- **Interface depth:** None. The SDK serves one tool per `Api` method.
- **Special cases:** a missing feed in discovery refuses; a feed URL off the allowlist refuses.
- **State:** none. Each call discovers and reads afresh.
- **Environment:** Python 3.12–3.14; tests mock the HTTP client.

## Phase 2: Task approach

`tasks.md` holds one task line per requirement row. The allowlist guards come before the tools that call them.

## Complexity Tracking

None. The constitution check passed; no row adds a suppression or an exception.

## Build contract

The repository pre-commit hooks apply: ruff, `connector-standard`, `secrets`, `spec` and the fast tests. The offline suite has no live-network dependency, and each row has a bound test that runs.

## Production caller chain

1. A fleet agent reaches the `transit-mobility-mcp` server through arbora over MCP.
2. The `Connector` in `transit_mobility_mcp/__init__.py` serves one tool per `Api` method and the systems resource.
3. The tool calls `Api._read_feed`, which checks the allowlist, discovers the feed and reads it.
4. The effect boundary is the read-only feed response.

## Cross-repo seams

- `MEDULLA-GEOSPATIAL-R001`: the vocabulary has no bikeshare station class, so the connector declares no stream.
- `SCION-SOURCE-INGEST-R018`: the live-feed convention refuses a class hint outside the vocabulary.
