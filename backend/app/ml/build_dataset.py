"""Build a labelled ``url,label`` CSV from real sources.

    python -m app.ml.build_dataset --phishing verified_online.csv \
        --tranco tranco.csv --out data/real_urls.csv

``--phishing`` accepts a PhishTank CSV (with a ``url`` column) or an OpenPhish
text feed (one URL per line). ``--tranco`` is the ``rank,domain`` list.

Tranco only lists bare domains. A model trained on bare domains against long
phishing links learns "has a path = phishing", so pass ``--legit-urls`` (one
full legitimate URL per line) whenever you can.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path


def read_phishing(path: Path) -> list[str]:
    with path.open(encoding="utf-8", errors="replace", newline="") as handle:
        first = handle.readline()
        handle.seek(0)
        if "url" in [c.strip().lower() for c in first.split(",")]:
            return [row["url"].strip() for row in csv.DictReader(handle) if row.get("url")]
        return [line.strip() for line in handle if line.strip().lower().startswith("http")]


def read_tranco(path: Path, limit: int) -> list[str]:
    urls: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.reader(handle):
            if len(row) >= 2 and row[1]:
                urls.append(f"https://{row[1].strip()}")
            if len(urls) >= limit:
                break
    return urls


def build(
    phishing: Path, tranco: Path, out: Path, legit_urls: Path | None, limit: int, seed: int = 42
) -> int:
    rng = random.Random(seed)
    bad = list(dict.fromkeys(read_phishing(phishing)))
    good: list[str] = []
    if legit_urls:
        good = [u.strip() for u in legit_urls.read_text(encoding="utf-8").splitlines() if u.strip()]
    good = list(dict.fromkeys(good + read_tranco(tranco, limit)))

    size = min(len(bad), len(good), limit)
    rows = [(u, 1) for u in rng.sample(bad, size)] + [(u, 0) for u in rng.sample(good, size)]
    rng.shuffle(rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["url", "label"])
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phishing", type=Path, required=True)
    parser.add_argument("--tranco", type=Path, required=True)
    parser.add_argument("--legit-urls", type=Path)
    parser.add_argument("--limit", type=int, default=20_000, help="maximum rows per class")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    total = build(args.phishing, args.tranco, args.out, args.legit_urls, args.limit)
    print(f"Wrote {total} rows to {args.out}")


if __name__ == "__main__":
    main()
