# transit-mobility-mcp

MCP connector for operator GBFS bikeshare feeds. The SDK serves everything
over MCP: tools, prompts, skills, ontology resources and the read-only
systems catalog (`connector://systems`).

    pip install transit-mobility-mcp
    transit-mobility-mcp --transport stdio

Settings: `TRANSIT_MOBILITY_BASE_URL` — the client's anchor base (e.g.
`https://gbfs.nextbike.net/maps/gbfs/v2/nextbike_bs`); every request the
connector makes names an allowlisted absolute URL from its systems table.
The feeds are public documents: no token is required.

The connector reads the allowlisted systems' station feeds — AMBici
(nextbike, CC0-1.0), BiciMAD (EMT Madrid) and Oslo Bysykkel (NLOD 2.0) —
with the parse tolerance the feeds' provider variations demand. It declares
no ingest source: the medulla geospatial-v1 vocabulary declares no class
for bikeshare stations, so the honest gap is declared, not forced onto a
near class. The feeds model station infrastructure, never people. See
`specs/transit-mobility-mcp/`.
