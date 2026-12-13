"""One test per feature, plus WHOIS behaviour and highlighting."""

import time
from datetime import datetime, timedelta, timezone

import pytest

from app.ml import features as f


def extract(url: str, age: int = -1) -> dict[str, float]:
    return f.extract_features(url, age_lookup=lambda _domain: age)


def test_url_length():
    assert extract("https://example.com/ab")["url_length"] == 22


def test_hostname_length():
    assert extract("https://example.com/long/path")["hostname_length"] == 11


def test_path_length():
    assert extract("https://example.com/abc?q=1")["path_length"] == 4


@pytest.mark.parametrize("url", ["http://93.184.216.34/x", "http://[2606:4700::1111]/x"])
def test_is_ip_address(url):
    assert extract(url)["is_ip_address"] == 1
    assert extract("http://example.com")["is_ip_address"] == 0


def test_has_at_symbol():
    assert extract("http://paypal.com@evil.com/")["has_at_symbol"] == 1
    assert extract("http://evil.com/")["has_at_symbol"] == 0


def test_subdomain_count_ignores_www():
    assert extract("https://a.b.c.example.co.uk")["subdomain_count"] == 3
    assert extract("https://www.example.com")["subdomain_count"] == 0


def test_dot_count():
    assert extract("https://a.example.com/index.html")["dot_count"] == 3


def test_hyphen_count():
    assert extract("https://my-secure-site.com/a-b")["hyphen_count"] == 3


def test_digit_count():
    assert extract("https://example1.com/22/333")["digit_count"] == 6


def test_special_char_count():
    assert extract("https://example.com/p?a=1&b=2")["special_char_count"] == 4


def test_uses_https():
    assert extract("https://example.com")["uses_https"] == 1
    assert extract("http://example.com")["uses_https"] == 0


@pytest.mark.parametrize("keyword", f.SUSPICIOUS_KEYWORDS)
def test_suspicious_keywords(keyword):
    assert extract(f"https://example.com/{keyword}")["suspicious_keyword_count"] == 1


def test_brand_in_subdomain_or_path():
    assert extract("https://paypal.com.evil.xyz/")["brand_in_subdomain_or_path"] == 1
    assert extract("https://evil.com/apple/id")["brand_in_subdomain_or_path"] == 1
    assert extract("https://www.paypal.com/paypal")["brand_in_subdomain_or_path"] == 0
    assert extract("https://example.com/pineapple")["brand_in_subdomain_or_path"] == 0


def test_is_shortener():
    assert extract("https://bit.ly/abc123")["is_shortener"] == 1
    assert extract("https://example.com/abc123")["is_shortener"] == 0


def test_has_double_slash_redirect():
    assert extract("https://example.com/go//evil.com")["has_double_slash_redirect"] == 1
    assert extract("https://example.com/go/")["has_double_slash_redirect"] == 0


def test_has_punycode():
    assert extract("https://xn--pypal-4ve.com")["has_punycode"] == 1
    # A Cyrillic "а" is converted to punycode, so look-alikes are caught too.
    assert extract("https://pаypal.com")["has_punycode"] == 1


def test_suspicious_tld(monkeypatch):
    assert extract("https://example.xyz")["suspicious_tld"] == 1
    assert extract("https://example.com")["suspicious_tld"] == 0
    monkeypatch.setenv("SUSPICIOUS_TLDS", "com")
    assert extract("https://example.com")["suspicious_tld"] == 1


def test_hostname_entropy():
    assert f.shannon_entropy("aaaa") == 0
    assert f.shannon_entropy("abcd") == 2
    assert extract("https://example.com")["hostname_entropy"] > 2


def test_domain_age():
    known = extract("https://example.com", age=400)
    assert (known["domain_age_days"], known["domain_age_unknown"]) == (400, 0)
    unknown = extract("https://example.com")
    assert (unknown["domain_age_days"], unknown["domain_age_unknown"]) == (-1, 1)


def test_age_lookup_errors_never_fail_the_scan():
    def boom(_domain):
        raise OSError("whois down")

    assert f.extract_features("https://example.com", age_lookup=boom)["domain_age_days"] == -1


def test_no_age_lookup_for_ip_hosts():
    calls = []
    f.extract_features("http://93.184.216.34", age_lookup=lambda d: calls.append(d) or 1)
    assert calls == []


def test_every_feature_has_metadata():
    assert tuple(extract("https://example.com")) == f.FEATURE_ORDER


class Record:
    def __init__(self, creation_date):
        self.creation_date = creation_date


def test_lookup_domain_age_reads_whois(monkeypatch):
    f._age_cache.clear()
    created = datetime.now(timezone.utc) - timedelta(days=10)
    monkeypatch.setattr(f.whois, "whois", lambda *a, **k: Record([created, created]))
    assert f.lookup_domain_age("example.com") == 10
    # Second call is served from the cache.
    monkeypatch.setattr(f.whois, "whois", lambda *a, **k: Record(None))
    assert f.lookup_domain_age("example.com") == 10


@pytest.mark.parametrize("value", [None, "not a date", []])
def test_lookup_domain_age_without_a_date(monkeypatch, value):
    f._age_cache.clear()
    monkeypatch.setattr(f.whois, "whois", lambda *a, **k: Record(value))
    assert f.lookup_domain_age("example.com") == -1


def test_lookup_domain_age_timeout_and_failure(monkeypatch):
    f._age_cache.clear()
    monkeypatch.setattr(f, "WHOIS_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(f.whois, "whois", lambda *a, **k: time.sleep(0.5))
    started = time.monotonic()
    assert f.lookup_domain_age("slow.com") == -1
    assert time.monotonic() - started < 0.4
    assert f.lookup_domain_age("") == -1


def test_highlight_spans_mark_suspicious_parts():
    analysis = f.analyse_url("http://paypal.com.account.evil.xyz/login//next")
    url = analysis.parsed.url
    spans = f.highlight_spans(analysis)
    marked = {url[s["start"] : s["end"]]: s["reason"] for s in spans}
    assert marked["http"] == "uses_https"
    assert marked["paypal.com.account"] == "subdomain_count"
    assert marked[".xyz"] == "suspicious_tld"
    assert marked["//"] == "has_double_slash_redirect"
    assert marked["login"] == "suspicious_keyword_count"
    ends = [s["end"] for s in spans]
    assert all(s["start"] >= previous for s, previous in zip(spans[1:], ends, strict=False))


@pytest.mark.parametrize(
    ("url", "text"),
    [
        ("http://93.184.216.34/a", "93.184.216.34"),
        ("http://user@example.com/", "user@"),
        ("https://bit.ly/x", "bit.ly"),
        ("https://xn--abc-9na.com", "xn--abc-9na.com"),
        ("https://example.com/a@b", "@"),
    ],
)
def test_highlight_specific_parts(url, text):
    analysis = f.analyse_url(url)
    found = [analysis.parsed.url[s["start"] : s["end"]] for s in f.highlight_spans(analysis)]
    assert text in found
