# CONN-TRANSIT-MOBILITY-MCP quickstart

Run the proof from a fresh checkout after `uv sync --locked`:

- `uv run pytest tests/test_api_client.py -q` — the connector tests; no live network.
- `uv run pytest tests/test_api_client.py::test_station_information_reads_its_document -q` — the served read scenario.

The served scenario calls `Api.get_station_information` over a mocked HTTP client.
It reads the discovery document, then the named feed, and checks the parsed stations.
The refusal scenarios pass a system URL or a discovered feed URL outside the allowlist.
