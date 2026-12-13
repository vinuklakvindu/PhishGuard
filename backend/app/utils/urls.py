"""URL parsing, normalisation and SSRF-safe validation.

Nothing in this module performs a network request: hosts are judged purely from
the URL string.
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048

IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address

_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.\-]*):(.*)$", re.DOTALL)
_HOST_RE = re.compile(r"^[a-z0-9_\-.]+$")
_LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".home.arpa", ".lan")


class UrlValidationError(ValueError):
    """Raised when a URL cannot or must not be scanned."""


@dataclass(frozen=True)
class ParsedUrl:
    url: str
    scheme: str
    userinfo: str
    host: str
    port: int | None
    path: str
    query: str
    fragment: str
    ip: IPAddress | None


def _parse_ipv4_number(part: str) -> int | None:
    """Parse one IPv4 part the way browsers do (decimal, octal or hex)."""
    try:
        if part.lower().startswith("0x"):
            return int(part[2:] or "0", 16)
        if len(part) > 1 and part.startswith("0"):
            return int(part, 8)
        return int(part, 10) if part.isdigit() else None
    except ValueError:
        return None


def parse_ip(host: str) -> IPAddress | None:
    """Return the address a host denotes, including obfuscated IPv4 forms.

    Browsers accept ``2130706433``, ``0x7f.1`` and ``0177.0.0.1`` as 127.0.0.1,
    so the private-address check has to understand them too.
    """
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass

    parts = host.split(".")
    if not 1 <= len(parts) <= 4:
        return None
    numbers = [_parse_ipv4_number(p) if p else None for p in parts]
    values = [n for n in numbers if n is not None]
    if len(values) != len(parts):
        return None
    *head, last = values
    if any(n > 255 for n in head) or last >= 256 ** (4 - len(head)):
        return None
    total = last
    for index, number in enumerate(head):
        total += number << (8 * (3 - index))
    return ipaddress.IPv4Address(total)


def _is_blocked_host(host: str, ip: IPAddress | None) -> bool:
    if ip is not None:
        mapped = getattr(ip, "ipv4_mapped", None)
        target = mapped or ip
        return not target.is_global or target.is_multicast
    if host == "localhost" or host.endswith(_LOCAL_SUFFIXES):
        return True
    return "." not in host  # single-label names only resolve inside a network


def parse_url(raw: str, *, block_private: bool = True) -> ParsedUrl:
    """Validate and normalise a user-supplied URL.

    A missing scheme defaults to ``https``. The scheme and host are lower-cased
    and international host names are converted to punycode so that look-alike
    characters stay visible.
    """
    url = (raw or "").strip()
    if not url:
        raise UrlValidationError("Enter a link to check.")
    if len(url) > MAX_URL_LENGTH:
        raise UrlValidationError(f"Links longer than {MAX_URL_LENGTH} characters are not accepted.")
    if any(c.isspace() or unicodedata.category(c).startswith("C") for c in url):
        raise UrlValidationError("A link cannot contain spaces or control characters.")
    url = url.replace("\\", "/")

    match = _SCHEME_RE.match(url)
    # "example.com:8080/x" looks like a scheme but the remainder is a port.
    if match and not re.match(r"^\d+($|[/?#])", match.group(2)):
        if match.group(1).lower() not in ("http", "https") or not match.group(2).startswith("//"):
            raise UrlValidationError("Only http and https links can be checked.")
    else:
        url = "https://" + url.lstrip("/")

    try:
        split = urlsplit(url)
        port = split.port
    except ValueError as exc:
        raise UrlValidationError("That does not look like a valid link.") from exc

    userinfo, _, hostport = split.netloc.rpartition("@")
    if hostport.startswith("["):
        host = hostport[1:].split("]")[0].lower()
    else:
        host = hostport.split(":")[0]
        host = unicodedata.normalize("NFKC", host).replace("。", ".").lower()
    host = host.rstrip(".")
    if not host:
        raise UrlValidationError("The link has no website name.")

    if not host.isascii():
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise UrlValidationError("The website name is not valid.") from exc

    ip = parse_ip(host)
    if ip is None and (
        not _HOST_RE.match(host) or ".." in host or len(host) > 253 or host.startswith(".")
    ):
        raise UrlValidationError("The website name is not valid.")
    if block_private and _is_blocked_host(host, ip):
        raise UrlValidationError("Local and private network addresses cannot be checked.")

    scheme = split.scheme.lower()
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    if userinfo:
        netloc = f"{userinfo}@{netloc}"
    normalised = f"{scheme}://{netloc}{split.path}"
    if split.query:
        normalised += f"?{split.query}"
    if split.fragment:
        normalised += f"#{split.fragment}"

    return ParsedUrl(
        url=normalised,
        scheme=scheme,
        userinfo=userinfo,
        host=host,
        port=port,
        path=split.path,
        query=split.query,
        fragment=split.fragment,
        ip=ip,
    )
