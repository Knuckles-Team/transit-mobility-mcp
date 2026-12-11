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
from transit_mobility_mcp.systems import SYSTEMS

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
def test_the_declared_sources_are_empty() -> None:
    assert SOURCES == ()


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
