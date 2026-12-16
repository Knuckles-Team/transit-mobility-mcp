# transit-mobility-mcp

![PyPI - Version](https://img.shields.io/pypi/v/transit-mobility-mcp)
![PyPI - License](https://img.shields.io/pypi/l/transit-mobility-mcp)
![GitHub last commit](https://img.shields.io/github/last-commit/Knuckles-Team/transit-mobility-mcp)

> MCP connector for operator GBFS bikeshare feeds.

**Narrated overview:** [watch the video (about a minute)](https://github.com/Knuckles-Team/transit-mobility-mcp/releases/download/video-0.1.0/final.mp4) ·
[poster frame](https://github.com/Knuckles-Team/transit-mobility-mcp/releases/download/video-0.1.0/poster.png)

## Overview

The SDK serves everything over MCP: tools, prompts, skills, ontology resources and the read-only systems catalog (`connector://systems`).

The connector reads the allowlisted systems' station feeds — AMBici
(nextbike, CC0-1.0), BiciMAD (EMT Madrid) and Oslo Bysykkel (NLOD 2.0) —
with the parse tolerance the feeds' provider variations demand. It declares
no ingest source: the medulla geospatial-v1 vocabulary declares no class
for bikeshare stations, so the honest gap is declared, not forced onto a
near class. The feeds model station infrastructure, never people. See
`specs/transit-mobility-mcp/`.

## Tools

The SDK serves one tool per `Api` method of `transit_mobility_mcp/api_client.py`, named `<prefix>_<method>`. Every tool is read-only.

| Tool | What it does |
|---|---|
| `transit_mobility_get_station_information` | GET <system_url>/gbfs.json then the station_information feed: read one system's station catalog. |
| `transit_mobility_get_station_status` | GET <system_url>/gbfs.json then the station_status feed: read one system's live availability. |
| `transit_mobility_traffic_counts` | Read one road segment's vehicle-volume series from an allowlisted dataset. Coverage: New York City only, not national data. Rows come in window order, paged up to `limit`; `truncated` is true when the cap cut the series short. |
| `transit_mobility_planned_road_projects` | Read one county's planned road projects from an allowlisted plan. Coverage: New York State only, not national data. Rows come in project-id order, paged up to `limit`; `truncated` is true when the cap cut the list short. |

Data resources served beside the tools: `connector://systems`.

## Data sources

The station feeds declare no ingest stream, because the geospatial vocabulary has no bikeshare station class; the reason is stated in `transit_mobility_mcp/connector_sources.py` and in the spec. The traffic count and planned road project reads declare their own sources (`TrafficCount`, `RoadProject`). Their coverage is one city's traffic dataset and one state's improvement plan; a caller must not read them as national data.

## Installation

```bash
pip install transit-mobility-mcp
transit-mobility-mcp --transport stdio
```

For HTTP, `transit-mobility-mcp --transport streamable-http --host 0.0.0.0 --port 8000`. The connector is also published as a container image by the shared release pipeline.

## Configuration

| Variable | Kind |
|---|---|
| `TRANSIT_MOBILITY_BASE_URL` | Endpoint |

`TRANSIT_MOBILITY_BASE_URL` — the client's anchor base (e.g.
`https://gbfs.nextbike.net/maps/gbfs/v2/nextbike_bs`); every request the
connector makes names an allowlisted absolute URL from its systems table.
The feeds are public documents: no token is required.

Transport, auth, TLS profile, retries and credential rotation are SDK components; see the scion-sdk documentation for the inherited `SCION_*` and `MCP_*` variables.

## Specifications

Every behavior is a row in `specs/transit-mobility-mcp/` with a bound test (`specs/README.md` indexes the specs). Status is computed, never written.

## Development

```bash
uv sync --all-extras
uv run pytest
pre-commit run --all-files
```

`AGENTS.md` holds the contributor guidance, the spec-driven flow and the release steps (bump first, tag last).

## License

MIT. See `LICENSE`.
