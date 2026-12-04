"""Security policy for user-configurable outbound HTTP endpoints.

The application supports public OpenAI-compatible providers and an explicitly
selected local Ollama instance.  Arbitrary private-network destinations are not
valid model providers: accepting them would turn the local API into an SSRF
proxy for any web page that can reach it.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


class UnsafeOutboundUrl(ValueError):
    """Raised when a model provider URL crosses the outbound trust boundary."""


def is_loopback_client(host: str | None) -> bool:
    """Return whether a request peer is the local machine."""
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _blocked_address(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return any((
        address.is_private,
        address.is_loopback,
        address.is_link_local,
        address.is_multicast,
        address.is_reserved,
        address.is_unspecified,
    ))


def validate_outbound_base_url(url: str, *, allow_loopback: bool = False) -> str:
    """Validate and normalize an outbound provider URL.

    Public HTTPS/HTTP provider endpoints are accepted.  Private, link-local,
    multicast, unspecified and reserved destinations are rejected.  Loopback
    is accepted only for the explicit local-provider path (currently Ollama)
    and only when the caller itself is local.
    """
    candidate = (url or "").strip().rstrip("/")
    if not candidate:
        raise UnsafeOutboundUrl("模型服务地址不能为空")

    parsed = urlparse(candidate)
    if parsed.scheme not in {"https", "http"}:
        raise UnsafeOutboundUrl("模型服务地址只允许 http 或 https")
    if not parsed.hostname:
        raise UnsafeOutboundUrl("模型服务地址缺少有效主机名")
    if parsed.username or parsed.password:
        raise UnsafeOutboundUrl("模型服务地址不得包含用户名或密码")
    if parsed.fragment:
        raise UnsafeOutboundUrl("模型服务地址不得包含 URL 片段")

    host = parsed.hostname.strip().lower()
    if host == "localhost" or host.endswith(".localhost"):
        if not allow_loopback:
            raise UnsafeOutboundUrl("模型服务地址不得访问本机回环地址")
        return candidate
    if host.endswith(".local"):
        raise UnsafeOutboundUrl("模型服务地址不得访问本地网络名称")

    addresses: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    try:
        addresses.add(ipaddress.ip_address(host))
    except ValueError:
        try:
            for info in socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80)):
                addresses.add(ipaddress.ip_address(info[4][0]))
        except (OSError, ValueError) as exc:
            raise UnsafeOutboundUrl("模型服务主机名无法解析") from exc

    for address in addresses:
        if address.is_loopback and allow_loopback:
            continue
        if _blocked_address(address):
            raise UnsafeOutboundUrl("模型服务地址不得访问本机、内网或保留地址")

    return candidate
