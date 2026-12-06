# CONN-TRANSIT-MOBILITY-MCP — Test specification

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_station_information_reads_its_document` |
| T-002 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_station_status_reads_its_document` |
| T-003 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_system_url_outside_the_allowlist_refuses` |
| T-004 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_discovered_feed_url_outside_the_allowlist_refuses` |
| T-005 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_relative_feed_url_resolves_against_the_system` |
| T-006 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_the_declared_sources_are_empty` |
| T-007 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_the_source_module_cites_the_resolver_boundary` |
| T-008 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_the_systems_catalog_is_the_declared_resource` |
| T-009 | `CONN-TRANSIT-MOBILITY-MCP-R003` | `tests/test_api_client.py::test_the_ontology_declares_only_sync_bookkeeping` |
| T-010 | `CONN-TRANSIT-MOBILITY-MCP-R004` | `tests/test_api_client.py::test_the_connector_never_tracks_a_person` |

SDK-generated behavior tests (fleet name, content, ontology, source, startup,
version) run from the SDK pytest plugin in any environment that installs it;
this repository copies none of them.
