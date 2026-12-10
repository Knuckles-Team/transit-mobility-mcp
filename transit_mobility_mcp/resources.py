"""The read-only systems catalog the connector serves as an MCP resource.

The connector holds one fact of its own: the allowlisted GBFS systems it
will talk to, with their operators, licences and credits. It serves that
catalog as the ``connector://systems`` resource so a caller can discover
what the surface reads without guessing URLs. This is a declared data
resource, not an ingest stream: the geospatial-v1 vocabulary declares no
class for bikeshare stations, so the connector declares no source (the
honest gap of CONN-TRANSIT-MOBILITY-MCP-R002).
"""

from __future__ import annotations

import json
from typing import Any

from scion_sdk.connector_hooks import RegistrationContext

from .systems import SYSTEMS


def register_systems_resource(context: RegistrationContext) -> None:
    """Serve the allowlisted systems catalog as a read-only MCP resource."""

    @context.server.resource("connector://systems", mime_type="application/json")
    def systems() -> str:
        """The allowlisted GBFS systems: base URL, operator, licence and credit."""
        catalog: list[dict[str, Any]] = [
            {
                "key": system.key,
                "system_url": system.system_url,
                "name": system.name,
                "operator": system.operator,
                "licence": system.licence,
                "credit": system.credit,
            }
            for system in SYSTEMS
        ]
        return json.dumps({"systems": catalog}, indent=2)
