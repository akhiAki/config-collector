"""Task 4: classify valid configs by country (and city) and write output files.

Reads cache/valid.txt, resolves each server host to an IP, looks the IP up in
the free DB-IP Lite city database (downloaded once, no account needed), and
writes one file per country named with the full English country name
(e.g. output/Germany.txt, output/United_States.txt).
Also writes output/all-config.txt (a copy of every config from all country files)
and output/_summary.txt with counts per country and city.

Note: this locates the SERVER address in each config. For servers behind a CDN
the real exit location can differ; that cannot be known without connecting.
"""
import gzip
import re
import shutil
import unicodedata
import socket
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validator import validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "cache" / "valid.txt"
DB = ROOT / "cache" / "dbip-city-lite.mmdb"
OUT_DIR = ROOT / "output"
DB_URL = "https://download.db-ip.com/free/dbip-city-lite-{ym}.mmdb.gz"
WORKERS = 64
UNKNOWN = "Unknown"
ALL_FILE = "all-config.txt"


def safe_name(name: str) -> str:
    """'United States' -> 'United_States'; accents removed (safe for raw URLs)."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9\-]+", "_", name).strip("_")
    return name or UNKNOWN


def ensure_db() -> None:
    if DB.exists():
        return
    DB.parent.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    months = [now.strftime("%Y-%m")]
    prev = (now.replace(day=1) - timedelta(days=1))
    months.append(prev.strftime("%Y-%m"))  # fallback if this month is not out yet
    for ym in months:
        url = DB_URL.format(ym=ym)
        try:
            r = requests.get(url, stream=True, timeout=120)
            r.raise_for_status()
        except requests.RequestException as exc:
            print(f"[db] {url} -> {exc}", file=sys.stderr)
            continue
        gz = DB.with_suffix(".gz")
        with open(gz, "wb") as f:
            shutil.copyfileobj(r.raw, f)
        with gzip.open(gz, "rb") as src, open(DB, "wb") as dst:
            shutil.copyfileobj(src, dst)
        gz.unlink()
        print(f"[db] downloaded {url}")
        return
    sys.exit("Could not download the DB-IP database.")


def resolve(host: str) -> str | None:
    try:
        socket.inet_pton(socket.AF_INET, host)
        return host
    except OSError:
        pass
    try:
        socket.inet_pton(socket.AF_INET6, host)
        return host
    except OSError:
        pass
    try:
        return socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)[0][4][0]
    except OSError:
        return None


def make_lookup():
    import maxminddb  # imported here so tests run without the package
    reader = maxminddb.open_database(str(DB))

    def lookup(ip: str):
        try:
            rec = reader.get(ip) or {}
        except ValueError:
            return UNKNOWN, ""
        c = rec.get("country") or {}
        country = (c.get("names") or {}).get("en") or c.get("iso_code") or UNKNOWN
        city = ((rec.get("city") or {}).get("names") or {}).get("en", "")
        return country, city

    return lookup


def classify(lines, resolver, lookup):
    """Return ({country: [lines]}, Counter of (country, city))."""
    parsed = []
    for line in lines:
        info = validate(line)
        if info:
            parsed.append((line.strip(), info["host"]))
    hosts = sorted({h for _, h in parsed})
    with ThreadPoolExecutor(WORKERS) as pool:
        ips = dict(zip(hosts, pool.map(resolver, hosts)))
    by_country, cities = defaultdict(list), Counter()
    for line, host in parsed:
        ip = ips.get(host)
        if not ip:
            continue  # host does not resolve
        country, city = lookup(ip)
        by_country[country].append(line)
        cities[(country, city)] += 1
    return by_country, cities


def main() -> None:
    if not IN.exists():
        sys.exit("cache/valid.txt not found. Run src/validator.py first.")
    ensure_db()
    lines = IN.read_text(encoding="utf-8").splitlines()
    by_country, cities = classify(lines, resolve, make_lookup())
    OUT_DIR.mkdir(exist_ok=True)
    for old in OUT_DIR.glob("*.txt"):
        old.unlink()  # drop countries that no longer have configs
    for country, items in by_country.items():
        (OUT_DIR / f"{safe_name(country)}.txt").write_text("\n".join(items) + "\n", encoding="utf-8")
    everything = [line for c in sorted(by_country) for line in by_country[c]]
    (OUT_DIR / ALL_FILE).write_text("\n".join(everything) + "\n", encoding="utf-8")
    summary = [f"{c}\t{n}" for c, n in sorted(
        ((k, len(v)) for k, v in by_country.items()), key=lambda x: -x[1])]
    summary.append("")
    summary += [f"{c}\t{city or '-'}\t{n}" for (c, city), n in cities.most_common()]
    (OUT_DIR / "_summary.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(f"{len(everything)} configs in {len(by_country)} countries (also in {ALL_FILE})")


if __name__ == "__main__":
    main()
