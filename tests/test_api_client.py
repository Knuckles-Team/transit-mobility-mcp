"""Tests of the transit client logic and its declarations. SDK behavior is tested by the SDK plugin."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, call

import pytest
from scion_sdk.exceptions import RefusalError

from transit_mobility_mcp.api_client import Api
from transit_mobility_mcp.connector_contracts import LOCATIONS
from transit_mobility_mcp.connector_sources import SOURCES
from transit_mobility_mcp.resources import register_systems_resource
from transit_mobility_mcp.systems import DATASETS, SYSTEMS

PKG = Path(__file__).resolve().parents[1] / "transit_mobility_mcp"

AMBICI = "https://gbfs.nextbike.net/maps/gbfs/v2/nextbike_bs"
FEED_BASE = AMBICI + "/en"

DISCOVERY = {
    "last_updated": 1,
    "ttl": 60,
    "data": {
        "en": {
            "feeds": [
                {
                    "name": "station_information",
                    "url": FEED_BASE + "/station_information.json",
                },
                {"name": "station_status", "url": FEED_BASE + "/station_status.json"},
            ]
        }
    },
}

INFORMATION_DOCUMENT = {
    "last_updated": 2,
    "ttl": 300,
    "data": {
        "stations": [
            {
                "station_id": "42",
                "name": "Plaça de Catalunya",
                "lat": 41.387,
                "lon": 2.17,
                "capacity": 40,
                "is_installed": True,
                "is_renting": True,
                "is_returning": True,
            },
            {"station_id": "", "name": "Skipped", "lat": 41.3, "lon": 2.1},
            {
                "id": "7",
                "latitude": "41.4",
                "longitude": 2.2,
                "short_name": [
                    {"text": "_PLAZA_", "language": "es"},
                    {"text": "Catalunya", "language": "en"},
                ],
                "capacity": 839,
                "geofenced_capacity": 800,
            },
        ]
    },
}

STATUS_DOCUMENT = {
    "last_updated": 3,
    "ttl": 15,
    "data": {
        "stations": [
            {
                "station_id": "42",
                "num_bikes_available": 5,
                "num_docks_available": 30,
                "is_installed": True,
                "is_renting": True,
                "is_returning": True,
                "last_reported": 1796575925,
            },
            {
                "station_id": "7",
                "num_bikes_available": "0",
                "num_docks_available": None,
                "last_reported": "abc",
            },
        ]
    },
}


def _response(payload: Any) -> MagicMock:
    response = MagicMock()
    response.json.return_value = payload
    return response


# spec: CONN-TRANSIT-MOBILITY-MCP-R001
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R001")
def test_station_information_reads_its_document() -> None:
    http = MagicMock()
    http.get.side_effect = [_response(DISCOVERY), _response(INFORMATION_DOCUMENT)]
    api = Api(http)

    result = api.get_station_information(AMBICI)

    http.get.assert_has_calls(
        [call(AMBICI + "/gbfs.json"), call(FEED_BASE + "/station_information.json")]
    )
    assert result["system_url"] == AMBICI
    assert result["last_updated"] == 2
    assert result["stations"] == [
        {
            "station_id": "42",
            "name": "Plaça de Catalunya",
            "lat": 41.387,
            "lon": 2.17,
            "capacity": 40,
            "is_installed": True,
            "is_renting": True,
            "is_returning": True,
        },
        {
            "station_id": "7",
            "name": "Catalunya",
            "lat": 41.4,
            "lon": 2.2,
            "capacity": 39,
            "is_installed": True,
            "is_renting": True,
            "is_returning": True,
        },
    ]


# spec: CONN-TRANSIT-MOBILITY-MCP-R001
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R001")
def test_station_status_reads_its_document() -> None:
    http = MagicMock()
    http.get.side_effect = [_response(DISCOVERY), _response(STATUS_DOCUMENT)]
    api = Api(http)

    result = api.get_station_status(AMBICI)

    http.get.assert_has_calls(
        [call(AMBICI + "/gbfs.json"), call(FEED_BASE + "/station_status.json")]
    )
    assert result["ttl"] == 15
    assert result["stations"] == [
        {
            "station_id": "42",
            "num_bikes_available": 5,
            "num_docks_available": 30,
            "is_installed": True,
            "is_renting": True,
            "is_returning": True,
            "last_reported": 1796575925,
        },
        {
            "station_id": "7",
            "num_bikes_available": 0,
            "num_docks_available": None,
            "is_installed": True,
            "is_renting": True,
            "is_returning": True,
            "last_reported": None,
        },
    ]


# spec: CONN-TRANSIT-MOBILITY-MCP-R001
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R001")
@pytest.mark.parametrize(
    "system_url",
    [
        "https://evil.example.com/gbfs",
        AMBICI + "/../etc",
        "",
        "ftp://gbfs.nextbike.net/x",
        AMBICI + "/",
        "https://madrid.publicbikesystem.net/customer/gbfs/v2/en",
    ],
)
def test_a_system_url_outside_the_allowlist_refuses(system_url: str) -> None:
    http = MagicMock()
    with pytest.raises(RefusalError) as caught:
        Api(http).get_station_status(system_url)
    assert caught.value.reason == "UNKNOWN_SYSTEM"
    http.get.assert_not_called()


# spec: CONN-TRANSIT-MOBILITY-MCP-R001
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R001")
def test_a_discovered_feed_url_outside_the_allowlist_refuses() -> None:
    http = MagicMock()
    discovery = json.loads(json.dumps(DISCOVERY))
    discovery["data"]["en"]["feeds"][1]["url"] = (
        "https://evil.example.com/station_status.json"
    )
    http.get.return_value = _response(discovery)

    with pytest.raises(RefusalError) as caught:
        Api(http).get_station_status(AMBICI)
    assert caught.value.reason == "FEED_OUTSIDE_ALLOWLIST"

    assert http.get.call_count == 1


# spec: CONN-TRANSIT-MOBILITY-MCP-R001
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R001")
def test_a_relative_feed_url_resolves_against_the_system() -> None:
    http = MagicMock()
    discovery = json.loads(json.dumps(DISCOVERY))
    discovery["data"]["en"]["feeds"][1]["url"] = "station_status.json"
    http.get.side_effect = [_response(discovery), _response(STATUS_DOCUMENT)]

    result = Api(http).get_station_status(AMBICI)

    http.get.assert_has_calls(
        [call(AMBICI + "/gbfs.json"), call(AMBICI + "/station_status.json")]
    )
    assert result["stations"][0]["station_id"] == "42"


# spec: CONN-TRANSIT-MOBILITY-MCP-R002
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R002")
def test_no_station_source_is_declared() -> None:
    # The station feeds stay read tools; only the two traffic families declare sources (R006).
    assert {
        source["tool"] for entry in SOURCES for source in entry["connector_sources"]
    } == {
        "transit_mobility_traffic_counts",
        "transit_mobility_planned_road_projects",
    }


# spec: CONN-TRANSIT-MOBILITY-MCP-R002
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R002")
def test_the_source_module_cites_the_resolver_boundary() -> None:
    module = importlib.import_module("transit_mobility_mcp.connector_sources")
    doc = module.__doc__ or ""
    assert "resolve_ontology_class" in doc
    assert "connector-geospatial-mapping.md" in doc
    assert "geospatial-live-feed.md" in doc


# spec: CONN-TRANSIT-MOBILITY-MCP-R002
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R002")
def test_the_systems_catalog_is_the_declared_resource() -> None:
    registered: dict[str, Any] = {}

    def capture(uri: str, mime_type: str | None = None) -> Any:
        def decorator(function: Any) -> Any:
            registered[uri] = function
            return function

        return decorator

    context = MagicMock()
    context.server.resource.side_effect = capture
    register_systems_resource(context)

    catalog = json.loads(registered["connector://systems"]())
    assert {system["system_url"] for system in catalog["systems"]} == {
        system.system_url for system in SYSTEMS
    }
    assert all(system["licence"] for system in catalog["systems"])


# spec: CONN-TRANSIT-MOBILITY-MCP-R003
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R003")
def test_the_ontology_declares_only_sync_bookkeeping() -> None:
    body = (PKG / "ontology" / "transit-mobility.ttl").read_text(encoding="utf-8")

    assert ":TransitSyncRun a owl:Class" in body
    assert "rdfs:subClassOf core:Event" in body
    for domain_class in (
        ":Fix a",
        ":GroundStation a",
        ":BikeshareStation a",
        ":Person a",
    ):
        assert domain_class not in body, f"the connector redeclares {domain_class}"


# spec: CONN-TRANSIT-MOBILITY-MCP-R004
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R004")
def test_the_connector_never_tracks_a_person() -> None:
    for entry in SOURCES:
        assert "person" not in str(entry).lower()
    for location in LOCATIONS:
        assert all("person" not in held.lower() for held in location.holds)
    body = (PKG / "ontology" / "transit-mobility.ttl").read_text(encoding="utf-8")
    assert ":Person" not in body
    for prompt_path in sorted((PKG / "prompts").glob("*.json")):
        document = json.loads(prompt_path.read_text(encoding="utf-8"))
        never = document["agent"]["guardrails"]["never"]
        assert any("natural person" in line for line in never), prompt_path
    skill = (PKG / "skills" / "transit-mobility-operations" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "never people" in skill


TRAFFIC_URL = "https://data.cityofnewyork.us/resource/7ym2-wayt.json"
PROJECTS_URL = "https://data.ny.gov/resource/ygg4-74a7.json"

TRAFFIC_ROWS = [
    {
        "requestid": "12512",
        "boro": "Queens",
        "yr": "2013",
        "m": "3",
        "d": "7",
        "hh": "4",
        "mm": "15",
        "vol": "5",
        "segmentid": "55135",
        "wktgeom": "POINT (1035363.4 185093.4)",
        "street": "122 PL",
        "fromst": "SUTTER AV",
        "tost": "ROCKAWAY BLVD",
        "direction": "SB",
    },
    {
        "requestid": "12512",
        "boro": "Queens",
        "yr": "2013",
        "m": "3",
        "d": "7",
        "hh": "4",
        "mm": "30",
        "vol": "8",
        "segmentid": "55135",
        "wktgeom": "POINT (1035363.4 185093.4)",
        "street": "122 PL",
        "fromst": "SUTTER AV",
        "tost": "ROCKAWAY BLVD",
        "direction": "SB",
    },
    {
        "segmentid": "55135",
        "yr": "2013",
        "m": "3",
        "d": "7",
        "hh": "4",
        "mm": "x",
        "vol": "1",
    },
]

PROJECT_ROWS = [
    {
        "region": "10",
        "mpo": "N/STCC",
        "pin": "001769",
        "county": "SUFFOLK",
        "agency": "NYSDOT",
        "title": "RMC OVER STATE BOAT CHANNEL DRAWBRIDGE REHABILITATION",
        "description": "DRAWBRIDGE REHABILITATION, TOWN OF ISLIP.",
        "fund_types_all": "NHPP, SDF",
        "_2026": "0",
        "_2028": "25000000",
        "fa_cost": "20000000",
        "nfarollup": "5000000",
    },
    {"region": "10", "title": "No identifier"},
]


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
def test_traffic_operations_call_their_endpoints() -> None:
    http = MagicMock()
    http.get.return_value = _response(TRAFFIC_ROWS)
    result = Api(http).traffic_counts(TRAFFIC_URL, "55135", year=2013, limit=50)

    http.get.assert_called_once_with(
        TRAFFIC_URL,
        params={
            "segmentid": "55135",
            "yr": "2013",
            "$order": "yr,m,d,hh,mm,direction,requestid",
            "$limit": 51,
            "$offset": 0,
        },
    )
    assert result["count_window"] == {
        "start": "2013-03-07T04:15-05:00",
        "end": "2013-03-07T04:45-05:00",
    }
    assert [count["volume"] for count in result["counts"]] == [5, 8]
    assert result["counts"][0] == {
        "count_id": "55135:SB:2013-03-07T04:15-05:00",
        "segment_id": "55135",
        "street": "122 PL",
        "from_street": "SUTTER AV",
        "to_street": "ROCKAWAY BLVD",
        "direction": "SB",
        "borough": "Queens",
        "window_start": "2013-03-07T04:15-05:00",
        "window_minutes": 15,
        "volume": 5,
        "geometry_wkt": "POINT (1035363.4 185093.4)",
    }

    http = MagicMock()
    http.get.return_value = _response(PROJECT_ROWS)
    result = Api(http).planned_road_projects(PROJECTS_URL, "Suffolk")

    http.get.assert_called_once_with(
        PROJECTS_URL,
        params={
            "county": "SUFFOLK",
            "$order": "pin,title",
            "$limit": 1000,
            "$offset": 0,
        },
    )
    assert result["truncated"] is False
    assert result["county"] == "SUFFOLK"
    assert result["projects"] == [
        {
            "project_id": "001769",
            "title": "RMC OVER STATE BOAT CHANNEL DRAWBRIDGE REHABILITATION",
            "description": "DRAWBRIDGE REHABILITATION, TOWN OF ISLIP.",
            "county": "SUFFOLK",
            "region": "10",
            "mpo": "N/STCC",
            "agency": "NYSDOT",
            "fund_types": "NHPP, SDF",
            "funding_by_year": {"2026": 0.0, "2028": 25000000.0},
            "federal_aid_cost": 20000000.0,
            "non_federal_aid_cost": 5000000.0,
        }
    ]


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
@pytest.mark.parametrize(
    "source_url",
    [
        "https://evil.example.com/resource/x.json",
        TRAFFIC_URL + "?x=1",
        "",
        PROJECTS_URL,
    ],
)
def test_a_traffic_source_outside_the_allowlist_refuses(source_url: str) -> None:
    http = MagicMock()
    with pytest.raises(RefusalError) as caught:
        Api(http).traffic_counts(source_url, "55135")
    assert caught.value.reason == "UNKNOWN_SOURCE"
    with pytest.raises(RefusalError) as caught:
        Api(http).planned_road_projects(
            source_url if source_url != PROJECTS_URL else TRAFFIC_URL, "SUFFOLK"
        )
    assert caught.value.reason == "UNKNOWN_SOURCE"
    http.get.assert_not_called()


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
@pytest.mark.parametrize(
    "call_",
    [
        lambda api: api.traffic_counts(TRAFFIC_URL, "12; drop"),
        lambda api: api.traffic_counts(TRAFFIC_URL, ""),
        lambda api: api.traffic_counts(TRAFFIC_URL, "1", year=99),
        lambda api: api.traffic_counts(TRAFFIC_URL, "1", limit=0),
        lambda api: api.traffic_counts(TRAFFIC_URL, "1", limit=5001),
        lambda api: api.planned_road_projects(PROJECTS_URL, "x' OR '1'='1"),
        lambda api: api.planned_road_projects(PROJECTS_URL, ""),
        lambda api: api.planned_road_projects(PROJECTS_URL, "SUFFOLK", limit=True),
    ],
)
def test_a_bad_traffic_argument_refuses_before_any_request(call_: Any) -> None:
    http = MagicMock()
    with pytest.raises(RefusalError) as caught:
        call_(Api(http))
    assert caught.value.reason == "INVALID_ARGUMENT"
    http.get.assert_not_called()


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
def test_the_traffic_surface_is_declared_and_never_names_a_person() -> None:
    from transit_mobility_mcp.connector_contracts import CONTRACTS, LINKS

    tools = {step.tool for contract in CONTRACTS for step in contract.steps}
    assert {
        "transit_mobility_traffic_counts",
        "transit_mobility_planned_road_projects",
    } <= tools
    results = {
        step.tool: step.result
        for contract in CONTRACTS
        for step in contract.steps
        if step.tool.startswith(
            ("transit_mobility_traffic", "transit_mobility_planned")
        )
    }
    assert results and all("truncated" in result for result in results.values())
    linked = {tool for link in LINKS for tool in link.tools}
    assert tools == linked
    for contract in CONTRACTS:
        for step in contract.steps:
            if step.tool in {
                "transit_mobility_traffic_counts",
                "transit_mobility_planned_road_projects",
            }:
                assert {"UNKNOWN_SOURCE", "INVALID_ARGUMENT"} <= {
                    r.code for r in step.refusals
                }
    body = (PKG / "ontology" / "transit-mobility.ttl").read_text(encoding="utf-8")
    assert ":TrafficCount a owl:Class" in body
    assert "rdfs:subClassOf core:Observation" in body
    assert ":RoadProject a owl:Class" in body
    assert "rdfs:subClassOf core:WorkItem" in body
    assert {dataset.family for dataset in DATASETS} == {
        "traffic_counts",
        "planned_road_projects",
    }


def _numbered_rows(first: int, last: int) -> list[dict[str, str]]:
    return [
        {"pin": f"{number:06d}", "title": f"PROJECT {number}", "county": "SUFFOLK"}
        for number in range(first, last + 1)
    ]


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
def test_traffic_reads_send_a_deterministic_order_and_page_by_offset() -> None:
    http = MagicMock()
    http.get.side_effect = [
        _response(_numbered_rows(1, 1000)),
        _response(_numbered_rows(1001, 1500)),
    ]

    result = Api(http).planned_road_projects(PROJECTS_URL, "SUFFOLK", limit=2000)

    first, second = http.get.call_args_list
    assert first.kwargs["params"]["$order"] == "pin,title"
    assert second.kwargs["params"]["$order"] == "pin,title"
    assert [first.kwargs["params"]["$offset"], second.kwargs["params"]["$offset"]] == [
        0,
        1000,
    ]
    assert len(result["projects"]) == 1500
    assert result["projects"][0]["project_id"] == "000001"
    assert result["projects"][-1]["project_id"] == "001500"
    assert result["truncated"] is False

    http = MagicMock()
    http.get.return_value = _response([])
    Api(http).traffic_counts(TRAFFIC_URL, "55135")
    assert (
        http.get.call_args.kwargs["params"]["$order"]
        == "yr,m,d,hh,mm,direction,requestid"
    )


# spec: CONN-TRANSIT-MOBILITY-MCP-R006
@pytest.mark.spec("CONN-TRANSIT-MOBILITY-MCP-R006")
def test_a_capped_read_says_it_is_truncated() -> None:
    http = MagicMock()
    http.get.return_value = _response(_numbered_rows(1, 4))

    result = Api(http).planned_road_projects(PROJECTS_URL, "SUFFOLK", limit=3)

    assert [project["project_id"] for project in result["projects"]] == [
        "000001",
        "000002",
        "000003",
    ]
    assert result["truncated"] is True

    http = MagicMock()
    http.get.return_value = _response(_numbered_rows(1, 3))
    exact = Api(http).planned_road_projects(PROJECTS_URL, "SUFFOLK", limit=3)
    assert len(exact["projects"]) == 3
    assert exact["truncated"] is False

    http = MagicMock()
    http.get.return_value = _response(TRAFFIC_ROWS[:2] + TRAFFIC_ROWS[:1])
    assert Api(http).traffic_counts(TRAFFIC_URL, "55135", limit=2)["truncated"] is True
