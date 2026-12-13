"""Generate the small SYNTHETIC sample dataset that ships with the project.

The rows only exist so that the pipeline runs out of the box. Scores measured on
them say nothing about real-world performance. Run:
``python -m app.ml.make_sample_data``
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

SAMPLE_PATH = Path(__file__).parent / "data" / "sample_urls.csv"

LEGIT_DOMAINS = [
    "google.com",
    "youtube.com",
    "wikipedia.org",
    "github.com",
    "stackoverflow.com",
    "microsoft.com",
    "apple.com",
    "amazon.com",
    "paypal.com",
    "bbc.co.uk",
    "nytimes.com",
    "reddit.com",
    "linkedin.com",
    "dropbox.com",
    "netflix.com",
    "mozilla.org",
    "python.org",
    "w3.org",
    "cloudflare.com",
    "adobe.com",
    "spotify.com",
    "zoom.us",
    "slack.com",
    "coursera.org",
    "mit.edu",
    "ox.ac.uk",
    "londonmet.ac.uk",
    "gov.uk",
    "who.int",
    "un.org",
    "theguardian.com",
    "medium.com",
    "wordpress.org",
    "npmjs.com",
    "sampath.lk",
    "dialog.lk",
    "daraz.lk",
    "bbc.com",
    "imdb.com",
    "booking.com",
    "airbnb.com",
    "etsy.com",
    "yahoo.com",
    "bing.com",
    "duckduckgo.com",
    "twitch.tv",
    "pinterest.com",
    "quora.com",
    "canva.com",
    "figma.com",
    "atlassian.com",
    "oracle.com",
    "ibm.com",
    "intel.com",
    "nvidia.com",
    "samsung.com",
]

WORDS = [
    "news",
    "sport",
    "blog",
    "docs",
    "help",
    "about",
    "team",
    "store",
    "travel",
    "food",
    "garden",
    "photo",
    "music",
    "book",
    "school",
    "city",
    "health",
    "market",
    "design",
    "studio",
    "craft",
    "river",
    "cloud",
    "green",
    "blue",
    "star",
    "home",
]

BRANDS = [
    "paypal",
    "apple",
    "google",
    "microsoft",
    "amazon",
    "facebook",
    "netflix",
    "dhl",
    "sampath",
    "ebay",
]
LURES = [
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
]
BAD_TLDS = ["xyz", "top", "tk", "click", "icu", "work", "link", "buzz"]


def _token(rng: random.Random, length: int) -> str:
    return "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(length))


def _legit(rng: random.Random) -> tuple[str, int]:
    if rng.random() < 0.05:  # plenty of honest links are shortened too
        return f"https://{rng.choice(['bit.ly', 'tinyurl.com', 'cutt.ly'])}/{_token(rng, 7)}", (
            rng.randint(2000, 6000)
        )
    small_site = rng.random() < 0.2
    if small_site:
        domain = f"{rng.choice(WORDS)}{rng.choice(WORDS)}.{rng.choice(['com', 'org', 'lk', 'net'])}"
    else:
        domain = rng.choice(LEGIT_DOMAINS)
    sub = rng.choice(["", "", "www.", "www.", "docs.", "mail.", "support.", "en."])
    scheme = "http" if rng.random() < 0.07 else "https"
    path = rng.choice(
        [
            "",
            "",
            "/",
            "/about",
            f"/{rng.choice(WORDS)}",
            f"/{rng.choice(WORDS)}/{rng.choice(WORDS)}-{rng.randint(1, 9999)}",
            f"/search?q={rng.choice(WORDS)}+{rng.choice(WORDS)}",
            f"/{rng.choice(['login', 'account/settings', 'signin', 'help/password'])}",
            f"/item/{_token(rng, rng.randint(8, 30))}?ref={rng.choice(WORDS)}&id={rng.randint(1, 10**8)}",
        ]
    )
    if rng.random() < 0.05:
        age = -1
    else:
        age = rng.randint(20, 700) if small_site else rng.randint(900, 10_000)
    return f"{scheme}://{sub}{domain}{path}", age


def _phishing(rng: random.Random) -> tuple[str, int]:
    brand, lure = rng.choice(BRANDS), rng.choice(LURES)
    scheme = "https" if rng.random() < 0.5 else "http"
    tld = rng.choice(BAD_TLDS + ["com", "net", "info"])
    kind = rng.choices(
        ["ip", "subdomain", "hyphen", "at", "short", "plain", "puny"],
        weights=[14, 24, 24, 5, 8, 20, 5],
    )[0]
    other = rng.choice(LURES)
    # Many real phishing links name no brand at all, so only some rows do.
    name = brand if rng.random() < 0.5 else rng.choice(WORDS)
    lure_path = rng.choice(
        [
            f"{lure}-{other}",
            f"{lure}/{name}",
            f"{lure}-{other}/{rng.choice(LURES)}-{rng.choice(LURES)}",
        ]
    )
    if kind == "ip":
        ip = f"{rng.choice(['203.0.113', '198.51.100'])}.{rng.randint(1, 254)}"
        url = f"{scheme}://{ip}/{lure_path}"
    elif kind == "subdomain":
        url = f"{scheme}://{name}.com.{lure}.{_token(rng, 6)}.{tld}/{lure_path}"
    elif kind == "hyphen":
        url = f"{scheme}://{lure}-{name}-{other}.{tld}/{_token(rng, rng.randint(5, 40))}"
    elif kind == "at":
        url = f"{scheme}://www.{brand}.com@{_token(rng, 9)}.{tld}/{lure}"
    elif kind == "short":
        url = f"https://{rng.choice(['bit.ly', 'tinyurl.com', 'cutt.ly'])}/{_token(rng, 7)}"
    elif kind == "puny":
        url = f"{scheme}://xn--{brand}-{_token(rng, 4)}.{tld}/{lure}"
    else:  # deliberately hard: looks almost like an ordinary small site
        url = f"{scheme}://{rng.choice(WORDS)}{rng.choice(WORDS)}.{tld}/" + rng.choice(
            ["", rng.choice(WORDS), f"{rng.choice(WORDS)}/{lure}", f"wp-content/{brand}/index.php"]
        )
    roll = rng.random()
    if roll < 0.25:
        age = -1
    elif roll < 0.35:
        age = rng.randint(700, 5000)  # compromised older sites
    else:
        age = rng.randint(0, 200)
    if kind == "short":
        age = rng.randint(2000, 6000)
    return url, age


def generate(path: Path = SAMPLE_PATH, per_class: int = 800, seed: int = 42) -> None:
    rng = random.Random(seed)
    rows: dict[str, tuple[int, int]] = {}
    for label, make in ((0, _legit), (1, _phishing)):
        count = 0
        while count < per_class:
            url, age = make(rng)
            if url not in rows:
                rows[url] = (label, age)
                count += 1
    items = list(rows.items())
    rng.shuffle(items)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["url", "label", "domain_age_days"])
        writer.writerows([url, label, age] for url, (label, age) in items)


if __name__ == "__main__":
    generate()
    print(f"Wrote {SAMPLE_PATH}")
