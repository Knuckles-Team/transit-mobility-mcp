---
name: transit-mobility-operations
skill_type: skill
domain: connector
description: >-
  Read the allowlisted operator GBFS bikeshare feeds through the connector's
  MCP tools. Use when answering questions about station locations, capacity
  or live bike and dock availability.
---

# Transit Mobility operations

1. Read a system's station catalog with `transit_mobility_get_station_information`, naming an allowlisted `system_url` — the connector's systems catalog resource (`connector://systems`) lists them with their licences.
2. Read live availability with `transit_mobility_get_station_status` for the same system.
3. Report stations with their ids, positions, capacities and availability, crediting the operator per the systems catalog. Never invent a station the feed does not report.
4. These feeds model station infrastructure, never people: no answer names a natural person as a subject of the data, and no rider data exists in these feeds.
