# CONN-TRANSIT-MOBILITY-MCP — Test specification

| Test ID | Requirement | Proving test |
|---|---|---|
| T-001 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_station_information_reads_its_document` |
| T-002 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_station_status_reads_its_document` |
| T-003 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_system_url_outside_the_allowlist_refuses` |
| T-004 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_discovered_feed_url_outside_the_allowlist_refuses` |
| T-005 | `CONN-TRANSIT-MOBILITY-MCP-R001` | `tests/test_api_client.py::test_a_relative_feed_url_resolves_against_the_system` |
| T-006 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_no_station_source_is_declared` |
| T-007 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_the_source_module_cites_the_resolver_boundary` |
| T-008 | `CONN-TRANSIT-MOBILITY-MCP-R002` | `tests/test_api_client.py::test_the_systems_catalog_is_the_declared_resource` |
| T-009 | `CONN-TRANSIT-MOBILITY-MCP-R003` | `tests/test_api_client.py::test_the_ontology_declares_only_sync_bookkeeping` |
| T-010 | `CONN-TRANSIT-MOBILITY-MCP-R004` | `tests/test_api_client.py::test_the_connector_never_tracks_a_person` |
| T-011 | `CONN-TRANSIT-MOBILITY-MCP-R007` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` |
| T-012 | `CONN-TRANSIT-MOBILITY-MCP-R007` | `tests/test_repo_video_source.py::test_the_video_source_stays_inside_the_sentence_ceiling` |
| T-013 | `CONN-TRANSIT-MOBILITY-MCP-R007` | `tests/test_repo_video_source.py::test_the_video_source_names_its_grounding` |
| T-014 | `CONN-TRANSIT-MOBILITY-MCP-R007` | `tests/test_repo_video_source.py::test_the_video_source_holds_no_private_content` |
| T-015 | `CONN-TRANSIT-MOBILITY-MCP-R008` | `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` |
| T-016 | `CONN-TRANSIT-MOBILITY-MCP-R008` | `tests/test_repo_video_source.py::test_the_readme_links_the_video_by_release_asset_url` |

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-TRANSIT-MOBILITY-MCP-R001` | `CONN-TRANSIT-MOBILITY-MCP-R001` (system URL and feed host guards refuse; the feed path guard has no bound test) | n/a: the missing-feed refusal is code only and has no bound test | n/a: each call is a stateless read | `CONN-TRANSIT-MOBILITY-MCP-R001` (a failed second read returns no partial result) | `CONN-TRANSIT-MOBILITY-MCP-R001` (reads are idempotent) | n/a: the SDK HTTP client owns timeouts | `CONN-TRANSIT-MOBILITY-MCP-R001` (the allowlist bounds every fetch) | n/a: no stored state to migrate |
| `CONN-TRANSIT-MOBILITY-MCP-R002` | n/a: the source list takes no input | n/a: the declaration is static data | n/a: the declaration is immutable | n/a: no I/O | n/a: the declaration is static | n/a: no I/O | `CONN-TRANSIT-MOBILITY-MCP-R004` (no person class declared) | `CONN-TRANSIT-MOBILITY-MCP-R002` (a later vocabulary decision adds a source) |
| `CONN-TRANSIT-MOBILITY-MCP-R003` | n/a: the ontology takes no input | n/a: the file ships in the package | n/a: the file is immutable | n/a: no I/O | n/a: static file | n/a: no I/O | n/a: no credential in the ontology | `CONN-TRANSIT-MOBILITY-MCP-R002` (a later vocabulary decision adds a class) |
| `CONN-TRANSIT-MOBILITY-MCP-R004` | `CONN-TRANSIT-MOBILITY-MCP-R004` (a person-naming declaration is refused by its test) | n/a: no runtime dependency | n/a: static declarations | n/a: no I/O | n/a: static declarations | n/a: no I/O | `CONN-TRANSIT-MOBILITY-MCP-R004` (the boundary is the rule) | n/a: no stored state to migrate |

SDK-generated behavior tests (fleet name, content, ontology, source, startup,
version) run from the SDK pytest plugin in any environment that installs it;
this repository copies none of them.
| `CONN-TRANSIT-MOBILITY-MCP-R005` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-TRANSIT-MOBILITY-MCP-R005` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
| `CONN-TRANSIT-MOBILITY-MCP-R006` | CONN-TRANSIT-MOBILITY-MCP-R001 (the system allowlist refuses an unknown system before any request) | n/a: the SDK client owns the HTTP dependency | n/a: the tool holds no state | n/a: one request returns one reply | n/a: the SDK client owns retries and each tool call is independent | n/a: the SDK client owns the timeout and the retries | n/a: the SDK client sends the declared credential and the provider enforces access | n/a: the tools hold no stored data |
| `CONN-TRANSIT-MOBILITY-MCP-R007` | `CONN-TRANSIT-MOBILITY-MCP-R007` (an empty sentence or a broken palette color refuses, named by the bound test) | n/a: the bound test reads no external service | n/a: one test process reads the files | n/a: validation refuses before any upload | n/a: the suite reruns identically | n/a: the suite bounds the run | n/a: the test reads the checkout only | n/a: no state persists between releases |
| `CONN-TRANSIT-MOBILITY-MCP-R008` | `CONN-TRANSIT-MOBILITY-MCP-R008` (a stale digest refuses before any upload) | n/a: the README holds a plain release URL | n/a: one release cuts per version | n/a: a missing asset fails the release procedure | n/a: cutting the release is idempotent | n/a: the release procedure bounds the run | n/a: only the owner cuts a release | n/a: a removed release fails the embed check |

## Row test entries

- `CONN-TRANSIT-MOBILITY-MCP-R007`: `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` (with the ceiling, grounding and privacy tests beside it): the committed source validates against its shape, stays inside the sentence ceiling, names the document each sentence echoes, and holds no private content.
- `CONN-TRANSIT-MOBILITY-MCP-R008`: `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` (with the release-asset embed test beside it): the recorded scene content digest matches the committed scene sources, and the README links the video by release asset URL.

- `CONN-TRANSIT-MOBILITY-MCP-R005`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.
- `CONN-TRANSIT-MOBILITY-MCP-R006`: `tests/test_api_client.py::test_traffic_operations_call_their_endpoints`: each traffic operation calls its endpoint and a source outside the allowlisted-systems table refuses before any request. `tests/test_api_client.py::test_traffic_reads_send_a_deterministic_order_and_page_by_offset` binds the order and paging, and `tests/test_api_client.py::test_a_capped_read_says_it_is_truncated` binds the truncated signal.
