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
4. Read a road segment's vehicle volumes with `transit_mobility_traffic_counts`, naming a traffic-count `source_url` from the `datasets` list of `connector://systems`, a digit `segment_id`, and optionally a `year` and `limit`.
5. Read a jurisdiction's planned road projects with `transit_mobility_planned_road_projects`, naming a planned-project `source_url` from the same list and a `county`. A source outside the list refuses `UNKNOWN_SOURCE`.
6. These feeds and datasets model station infrastructure, never people: no answer names a natural person as a subject of the data, and no rider data exists in these feeds.
