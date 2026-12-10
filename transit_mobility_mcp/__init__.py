"""MCP connector for operator GBFS bikeshare feeds."""

from scion_sdk.connector import Connector

from .api_client import Api
from .auth import get_client
from .resources import register_systems_resource

connector = Connector(
    api=Api,
    get_client=get_client,
    extra_registrations=(register_systems_resource,),
    instructions=(
        "Operate the allowlisted operator GBFS bikeshare feeds. Read station "
        "information and live station status from the systems catalog; the "
        "feeds are public documents — never invent a station the feed does "
        "not report."
    ),
)
