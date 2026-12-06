"""Resolve each config's server to an IP, locate it, and write the output folder.

Reads cache/checked.txt (and cache/by_source.json for the sources report), looks IPs
up in the free DB-IP Lite city database (downloaded once, no account needed), and
hands the result to export.py, which writes everything under output/.

Note: this locates the SERVER address in each config. For servers behind a CDN
the real exit location can differ; Cloudflare ones are separated in export.py.
"""
import gzip
import json
import shutil
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validator import validate  # noqa: E402
from export import UNKNOWN, write_output  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VALID = ROOT / "cache" / "valid.txt"
CHECKED = ROOT / "cache" / "checked.txt"
STATS = ROOT / "cache" / "stats.json"
DB = ROOT / "cache" / "dbip-city-lite.mmdb"
DB_URL = "https://download.db-ip.com/free/dbip-city-lite-{ym}.mmdb.gz"
WORKERS = 64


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
    """Return one record per valid config whose host resolves."""
    parsed = []
    for line in lines:
        info = validate(line)
        if info:
            parsed.append((line.strip(), info))
    hosts = sorted({i["host"] for _, i in parsed})
    with ThreadPoolExecutor(WORKERS) as pool:
        ips = dict(zip(hosts, pool.map(resolver, hosts)))
    records = []
    for line, info in parsed:
        ip = ips.get(info["host"])
        if not ip:
            continue  # host does not resolve
        country, city = lookup(ip)
        records.append({"line": line, "proto": info["proto"], "host": info["host"],
                        "port": info["port"], "ip": ip, "country": country, "city": city})
    return records


def main() -> None:
    src = CHECKED if CHECKED.exists() else VALID
    if not src.exists():
        sys.exit("cache/checked.txt not found. Run src/validator.py and src/check.py first.")
    ensure_db()
    lines = src.read_text(encoding="utf-8").splitlines()
    cache = ROOT / "cache"
    by_source = json.loads((cache / "by_source.json").read_text(encoding="utf-8")) \
        if (cache / "by_source.json").exists() else {}
    valid_set = {x.strip() for x in VALID.read_text(encoding="utf-8").splitlines()} \
        if VALID.exists() else set()
    stats = json.loads(STATS.read_text(encoding="utf-8")) if STATS.exists() else None
    records = classify(lines, resolve, make_lookup())
    write_output(records, by_source, valid_set, stats)


if __name__ == "__main__":
    main()
