# Contract — live-feed convention seam

Provider: scion-sdk SCION-SOURCE-INGEST-R018
Consumer: transit-mobility-mcp CONN-TRANSIT-MOBILITY-MCP-R002

Rows: `SCION-SOURCE-INGEST-R018` (live-feed convention), `SCION-SOURCE-INGEST-R001` (source lifecycle).

## Wire shape

A source declaration carries an `ontology_class` hint. The connector keeps `SOURCES` empty, so no hint reaches the resolver.

## Refusal codes

The convention refuses a hint outside the vocabulary. The connector triggers no such refusal.
