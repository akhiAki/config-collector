"""Resolve each config's server to an IP, locate it, and write the output folder.

Reads cache/checked.txt (and cache/by_source.json for the sources report), looks IPs
up in the free DB-IP Lite city and ASN databases (downloaded once, no account), and
hands the result to export.py, which writes everything under output/.

Note: this locates the SERVER address in each config. For servers behind a CDN the
real location can differ; export.py separates Cloudflare and other CDNs.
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
CACHE = ROOT / "cache"
VALID = CACHE / "valid.txt"
CHECKED = CACHE / "checked.txt"
STATS = CACHE / "stats.json"
CITY_DB = CACHE / "dbip-city-lite.mmdb"
ASN_DB = CACHE / "dbip-asn-lite.mmdb"
DB_URL = "https://download.db-ip.com/free/dbip-{kind}-lite-{ym}.mmdb.gz"
WORKERS = 64


def ensure_db(kind: str, path: Path, required: bool = True) -> bool:
    """Download a DB-IP Lite database if missing. Returns True when it is available."""
    if path.exists():
        return True
    path.parent.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    prev = now.replace(day=1) - timedelta(days=1)  # fallback if this month is not out yet
    for ym in (now.strftime("%Y-%m"), prev.strftime("%Y-%m")):
        url = DB_URL.format(kind=kind, ym=ym)
        try:
            r = requests.get(url, stream=True, timeout=120)
            r.raise_for_status()
        except requests.RequestException as exc:
            print(f"[db] {url} -> {exc}", file=sys.stderr)
            continue
        gz = path.with_suffix(".gz")
        with open(gz, "wb") as f:
            shutil.copyfileobj(r.raw, f)
        with gzip.open(gz, "rb") as src, open(path, "wb") as dst:
            shutil.copyfileobj(src, dst)
        gz.unlink()
        print(f"[db] downloaded {url}")
        return True
    if required:
        sys.exit(f"Could not download the DB-IP {kind} database.")
    print(f"[db] {kind} database not available; continuing without it.", file=sys.stderr)
    return False


def resolve(host: str) -> str | None:
    for family in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(family, host)
            return host
        except OSError:
            pass
    try:
        return socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)[0][4][0]
    except OSError:
        return None


def make_lookup():
    """Return lookup(ip) -> (country name, city, ISO code, network/provider name)."""
    import maxminddb  # imported here so tests run without the package
    city_reader = maxminddb.open_database(str(CITY_DB))
    asn_reader = maxminddb.open_database(str(ASN_DB)) if ASN_DB.exists() else None

    def lookup(ip: str):
        try:
            rec = city_reader.get(ip) or {}
        except ValueError:
            return UNKNOWN, "", "", ""
        c = rec.get("country") or {}
        country = (c.get("names") or {}).get("en") or c.get("iso_code") or UNKNOWN
        city = ((rec.get("city") or {}).get("names") or {}).get("en", "")
        org = ""
        if asn_reader is not None:
            try:
                org = (asn_reader.get(ip) or {}).get("autonomous_system_organization") or ""
            except ValueError:
                pass
        return country, city, c.get("iso_code") or "", org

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
        country, city, iso, org = lookup(ip)
        records.append({"line": line, "proto": info["proto"], "host": info["host"],
                        "port": info["port"], "ip": ip, "country": country, "city": city,
                        "iso": iso, "org": org})
    return records


def main() -> None:
    src = CHECKED if CHECKED.exists() else VALID
    if not src.exists():
        sys.exit("cache/checked.txt not found. Run src/validator.py and src/check.py first.")
    ensure_db("city", CITY_DB)
    ensure_db("asn", ASN_DB, required=False)
    lines = src.read_text(encoding="utf-8").splitlines()
    by_source = json.loads((CACHE / "by_source.json").read_text(encoding="utf-8")) \
        if (CACHE / "by_source.json").exists() else {}
    valid_set = {x.strip() for x in VALID.read_text(encoding="utf-8").splitlines()} \
        if VALID.exists() else set()
    stats = json.loads(STATS.read_text(encoding="utf-8")) if STATS.exists() else None
    records = classify(lines, resolve, make_lookup())
    write_output(records, by_source, valid_set, stats)


if __name__ == "__main__":
    main()
