"""The one place the transit client is declared, from SDK components."""

from scion_sdk.auth.declare import NoAuth, client_factory

from .api_client import Api

# The operator GBFS feeds are public documents: no outbound authentication.
# Auth scheme, TLS profile, delegation, retries and credential rotation are
# SDK components. The base URL is the client's anchor: every request the
# connector makes names an allowlisted absolute URL from the systems table.
_http = client_factory(
    url_env="TRANSIT_MOBILITY_BASE_URL",
    auth=NoAuth(),
    tls="transit-mobility",
    delegation=False,
)


def get_client() -> Api:
    """Return the transit client over the SDK-governed HTTP client."""
    return Api(_http())
