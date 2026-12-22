"""The visitor's IP address, used to key rate limits.

Each proxy in front of the API appends the address it received the request from to
X-Forwarded-For. With TRUSTED_PROXIES = n, the n-th entry from the right was added by
the outermost proxy we trust, so it's the visitor. Anything further left came from the
visitor and could be invented, so it's ignored.
"""

from fastapi import Request

from app.core.config import get_settings


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else "unknown"
    hops = get_settings().trusted_proxies
    if hops == 0:
        return peer
    header = ",".join(request.headers.getlist("x-forwarded-for"))
    addresses = [part.strip() for part in header.split(",") if part.strip()]
    if not addresses:
        return peer
    return addresses[-hops] if len(addresses) >= hops else addresses[0]
