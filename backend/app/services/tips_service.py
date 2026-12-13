"""Pick short safety tips that match the warning signs found."""

from __future__ import annotations

MIN_TIPS = 2
MAX_TIPS = 4

TIPS: dict[str, str] = {
    "is_ip_address": "Real companies rarely send links that use a bare IP address.",
    "has_at_symbol": "Everything before an @ in a link is ignored by the browser. Read what comes after it.",
    "uses_https": "Never enter a password or card number on a page that does not use HTTPS.",
    "brand_in_subdomain_or_path": "Check the last part of the website name. That shows who really owns it.",
    "subdomain_count": "Read the website name from right to left; long prefixes are often a disguise.",
    "suspicious_keyword_count": "Do not sign in from a link in a message. Type the address yourself.",
    "is_shortener": "Expand or preview short links before opening them, or ask the sender where they lead.",
    "domain_age_days": "Be wary of brand-new websites asking for personal or payment details.",
    "suspicious_tld": "An unexpected domain ending is a reason to stop and check the sender.",
    "has_punycode": "Look-alike letters can copy a real name. Type known addresses yourself.",
    "has_double_slash_redirect": "A link can bounce you to another site. Check the address bar after it opens.",
    "hyphen_count": "Extra words joined with hyphens are a common way to imitate a real company.",
    "url_length": "If a link is too long to read, go to the company's website directly.",
}

GENERAL_TIPS: tuple[str, ...] = (
    "If a message pressures you to act quickly, slow down and verify it another way.",
    "Turn on two-factor authentication so a stolen password is not enough on its own.",
)


def tips_for(warning_features: list[str]) -> list[str]:
    """2 to 4 tips; matching tips first, in the order of the warning signs."""
    tips = [TIPS[key] for key in warning_features if key in TIPS][:MAX_TIPS]
    for tip in GENERAL_TIPS:
        if len(tips) >= MIN_TIPS:
            break
        tips.append(tip)
    return tips
