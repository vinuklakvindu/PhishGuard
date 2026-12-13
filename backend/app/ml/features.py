"""Turn a raw URL into the numeric feature vector used by the model."""

from __future__ import annotations

import math
import os
import re
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone

import tldextract
import whois

from app.utils.urls import ParsedUrl, parse_url

WHOIS_TIMEOUT_SECONDS = 3.0
UNKNOWN_AGE = -1

SUSPICIOUS_KEYWORDS = (
    "login",
    "verify",
    "update",
    "secure",
    "account",
    "banking",
    "confirm",
    "password",
    "signin",
    "webscr",
)

COMMON_BRANDS = (
    "paypal",
    "apple",
    "icloud",
    "google",
    "microsoft",
    "office365",
    "amazon",
    "facebook",
    "instagram",
    "whatsapp",
    "netflix",
    "linkedin",
    "dropbox",
    "ebay",
    "dhl",
    "fedex",
    "chase",
    "wellsfargo",
    "hsbc",
    "sampath",
    "combank",
)

URL_SHORTENERS = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "ow.ly",
        "is.gd",
        "buff.ly",
        "rebrand.ly",
        "cutt.ly",
        "rb.gy",
        "shorturl.at",
        "tiny.cc",
    }
)

DEFAULT_SUSPICIOUS_TLDS = "tk,ml,ga,cf,gq,xyz,top,work,click,link,zip,mov,icu,cam,rest,buzz,monster"

_SPECIAL_CHARS = frozenset("@?-_=&%#!~+$*,;|^")

# The bundled public-suffix snapshot is used so that no download happens at runtime.
_extract = tldextract.TLDExtract(suffix_list_urls=())

_whois_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="whois")
_age_cache: dict[str, tuple[float, int]] = {}


def suspicious_tlds() -> frozenset[str]:
    raw = os.getenv("SUSPICIOUS_TLDS") or DEFAULT_SUSPICIOUS_TLDS
    return frozenset(t.strip().lstrip(".").lower() for t in raw.split(",") if t.strip())


@dataclass(frozen=True)
class UrlAnalysis:
    """Everything derived from the URL string, shared by features and highlighting."""

    parsed: ParsedUrl
    subdomain: str
    registered_domain: str
    suffix: str
    keywords: tuple[str, ...]
    brands: tuple[str, ...]


def _find_brands(parsed: ParsedUrl, subdomain: str, domain_label: str) -> tuple[str, ...]:
    """Brands named in the subdomain or path of a site that is not that brand."""
    path_tokens = set(re.split(r"[^a-z0-9]+", parsed.path.lower()))
    return tuple(
        brand
        for brand in COMMON_BRANDS
        if brand != domain_label and (brand in subdomain or brand in path_tokens)
    )


def analyse_url(url: str) -> UrlAnalysis:
    parsed = parse_url(url, block_private=False)
    if parsed.ip is not None:
        subdomain, domain_label, suffix, registered = "", "", "", ""
    else:
        ext = _extract(parsed.host)
        subdomain, domain_label, suffix = ext.subdomain, ext.domain, ext.suffix
        registered = f"{domain_label}.{suffix}" if domain_label and suffix else ""

    lowered = parsed.url.lower()
    return UrlAnalysis(
        parsed=parsed,
        subdomain=subdomain,
        registered_domain=registered,
        suffix=suffix,
        keywords=tuple(k for k in SUSPICIOUS_KEYWORDS if k in lowered),
        brands=_find_brands(parsed, subdomain, domain_label),
    )


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    length = len(text)
    return -sum((n / length) * math.log2(n / length) for n in Counter(text).values())


def _age_in_days(created: object) -> int:
    if isinstance(created, list):
        dates = [d for d in created if isinstance(d, datetime)]
        created = min(dates, key=lambda d: d.replace(tzinfo=None)) if dates else None
    if not isinstance(created, datetime):
        return UNKNOWN_AGE
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return max((datetime.now(timezone.utc) - created).days, 0)


def _query_whois(domain: str) -> int:
    record = whois.whois(domain, quiet=True, timeout=WHOIS_TIMEOUT_SECONDS)
    return _age_in_days(record.creation_date)


def lookup_domain_age(domain: str) -> int:
    """Age of a registered domain in days, or -1. This function never raises."""
    if not domain:
        return UNKNOWN_AGE
    cached = _age_cache.get(domain)
    if cached and cached[0] > time.monotonic():
        return cached[1]
    try:
        age = _whois_pool.submit(_query_whois, domain).result(timeout=WHOIS_TIMEOUT_SECONDS)
    except Exception:  # WHOIS servers fail in many ways; a scan must survive all of them
        age = UNKNOWN_AGE
    if len(_age_cache) > 5000:
        _age_cache.clear()
    ttl = 86_400 if age != UNKNOWN_AGE else 300
    _age_cache[domain] = (time.monotonic() + ttl, age)
    return age


AgeLookup = Callable[[str], int]


def features_from_analysis(analysis: UrlAnalysis, age_days: int) -> dict[str, float]:
    parsed = analysis.parsed
    url, host = parsed.url, parsed.host
    subdomains = [label for label in analysis.subdomain.split(".") if label]
    if subdomains[:1] == ["www"]:
        subdomains = subdomains[1:]

    return {
        "url_length": len(url),
        "hostname_length": len(host),
        "path_length": len(parsed.path),
        "is_ip_address": int(parsed.ip is not None),
        "has_at_symbol": int("@" in url),
        "subdomain_count": len(subdomains),
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "digit_count": sum(c.isdigit() for c in url),
        "special_char_count": sum(c in _SPECIAL_CHARS for c in url),
        "uses_https": int(parsed.scheme == "https"),
        "suspicious_keyword_count": len(analysis.keywords),
        "brand_in_subdomain_or_path": int(bool(analysis.brands)),
        "is_shortener": int(analysis.registered_domain in URL_SHORTENERS),
        "has_double_slash_redirect": int("//" in parsed.path),
        "has_punycode": int("xn--" in host),
        "suspicious_tld": int(analysis.suffix.split(".")[-1] in suspicious_tlds()),
        "hostname_entropy": round(shannon_entropy(host), 4),
        "domain_age_days": age_days,
        "domain_age_unknown": int(age_days == UNKNOWN_AGE),
    }


def extract_features(url: str, *, age_lookup: AgeLookup | None = None) -> dict[str, float]:
    """Compute all features for a raw URL.

    ``age_lookup`` replaces the live WHOIS query (used by training and tests).
    """
    analysis = analyse_url(url)
    lookup = age_lookup or lookup_domain_age
    try:
        age = lookup(analysis.registered_domain) if analysis.registered_domain else UNKNOWN_AGE
    except Exception:
        age = UNKNOWN_AGE
    return features_from_analysis(analysis, age)


@dataclass(frozen=True)
class FeatureInfo:
    name: str
    warning_text: str
    is_warning: Callable[[float], bool]
    good_text: str | None = None
    is_good: Callable[[float], bool] | None = None


FEATURE_INFO: dict[str, FeatureInfo] = {
    "url_length": FeatureInfo(
        "Very long link",
        "The link is unusually long, which can hide where it really goes.",
        lambda v: v > 75,
    ),
    "hostname_length": FeatureInfo(
        "Long website name",
        "The website name is unusually long.",
        lambda v: v > 30,
    ),
    "path_length": FeatureInfo(
        "Long page address",
        "The part after the website name is unusually long.",
        lambda v: v > 60,
    ),
    "is_ip_address": FeatureInfo(
        "IP address instead of a name",
        "The link uses an IP address instead of a website name.",
        lambda v: v == 1,
        "The link uses a website name, not a bare IP address.",
        lambda v: v == 0,
    ),
    "has_at_symbol": FeatureInfo(
        "Contains an @ symbol",
        "The link contains an @ symbol, which can hide the real destination.",
        lambda v: v == 1,
        "There is no @ symbol hiding the destination.",
        lambda v: v == 0,
    ),
    "subdomain_count": FeatureInfo(
        "Many subdomains",
        "The website name has a long chain of subdomains.",
        lambda v: v >= 3,
    ),
    "dot_count": FeatureInfo(
        "Many dots",
        "The link contains an unusual number of dots.",
        lambda v: v >= 5,
    ),
    "hyphen_count": FeatureInfo(
        "Many hyphens",
        "The link contains many hyphens, often used to imitate real names.",
        lambda v: v >= 4,
    ),
    "digit_count": FeatureInfo(
        "Many numbers",
        "The link contains an unusual number of digits.",
        lambda v: v >= 12,
    ),
    "special_char_count": FeatureInfo(
        "Many special characters",
        "The link contains many special characters.",
        lambda v: v >= 8,
    ),
    "uses_https": FeatureInfo(
        "No HTTPS",
        "The link does not use HTTPS, so anything you type can be intercepted.",
        lambda v: v == 0,
        "The link uses HTTPS. This protects data in transit but does not prove the site is honest.",
        lambda v: v == 1,
    ),
    "suspicious_keyword_count": FeatureInfo(
        "Pressure words",
        "The link contains words such as “login” or “verify” that phishing pages often use.",
        lambda v: v >= 1,
    ),
    "brand_in_subdomain_or_path": FeatureInfo(
        "Brand name in the wrong place",
        "A well-known brand is named in the link, but the website does not belong to that brand.",
        lambda v: v == 1,
        "No well-known brand name is used in a misleading place.",
        lambda v: v == 0,
    ),
    "is_shortener": FeatureInfo(
        "Shortened link",
        "A link shortener hides the real destination.",
        lambda v: v == 1,
    ),
    "has_double_slash_redirect": FeatureInfo(
        "Hidden redirect",
        "There is a “//” inside the page address, which can redirect you elsewhere.",
        lambda v: v == 1,
    ),
    "has_punycode": FeatureInfo(
        "Look-alike characters",
        "The website name uses encoded international characters that can imitate other letters.",
        lambda v: v == 1,
    ),
    "suspicious_tld": FeatureInfo(
        "Unusual domain ending",
        "The domain ending is one that is frequently abused.",
        lambda v: v == 1,
    ),
    "hostname_entropy": FeatureInfo(
        "Random-looking name",
        "The website name looks randomly generated.",
        lambda v: v > 4.0,
    ),
    "domain_age_days": FeatureInfo(
        "Very new website",
        "The domain was registered less than six months ago.",
        lambda v: 0 <= v < 180,
        "The domain has been registered for more than a year.",
        lambda v: v > 365,
    ),
    # A missing WHOIS record is not evidence either way, so it never warns.
    "domain_age_unknown": FeatureInfo(
        "Domain age unknown",
        "The age of the domain could not be checked.",
        lambda v: False,
    ),
}

FEATURE_ORDER: tuple[str, ...] = tuple(FEATURE_INFO)


def highlight_spans(analysis: UrlAnalysis) -> list[dict[str, object]]:
    """Non-overlapping character ranges of the normalised URL worth pointing out."""
    parsed = analysis.parsed
    url = parsed.url
    lowered = url.lower()
    host_start = url.find("://") + 3
    if parsed.userinfo:
        host_start += len(parsed.userinfo) + 1
    if url[host_start : host_start + 1] == "[":
        host_start += 1
    host_end = host_start + len(parsed.host)

    spans: list[tuple[int, int, str]] = []
    if parsed.userinfo:
        start = url.find("://") + 3
        spans.append((start, start + len(parsed.userinfo) + 1, "has_at_symbol"))
    elif "@" in url:
        spans.append((url.find("@"), url.find("@") + 1, "has_at_symbol"))
    if parsed.ip is not None:
        spans.append((host_start, host_end, "is_ip_address"))
    if analysis.registered_domain in URL_SHORTENERS:
        spans.append((host_start, host_end, "is_shortener"))
    if "xn--" in parsed.host:
        spans.append((host_start, host_end, "has_punycode"))

    features = features_from_analysis(analysis, UNKNOWN_AGE)
    brand_in_subdomain = any(b in analysis.subdomain for b in analysis.brands)
    if analysis.subdomain and (brand_in_subdomain or features["subdomain_count"] >= 3):
        spans.append((host_start, host_start + len(analysis.subdomain), "subdomain_count"))
    if features["suspicious_tld"]:
        spans.append((host_end - len(analysis.suffix) - 1, host_end, "suspicious_tld"))
    if features["has_double_slash_redirect"]:
        index = url.find("//", url.find("/", host_end))
        spans.append((index, index + 2, "has_double_slash_redirect"))
    if parsed.scheme == "http":
        spans.append((0, 4, "uses_https"))
    for words, reason in (
        (analysis.brands, "brand_in_subdomain_or_path"),
        (analysis.keywords, "suspicious_keyword_count"),
    ):
        for word in words:
            for match in re.finditer(re.escape(word), lowered):
                spans.append((match.start(), match.end(), reason))

    result: list[dict[str, object]] = []
    taken_until = 0
    # Stable sort: for the same start, the span added first (more specific) wins.
    for start, end, reason in sorted(spans, key=lambda s: s[0]):
        if start >= taken_until:
            result.append({"start": start, "end": end, "reason": reason})
            taken_until = end
    return result
