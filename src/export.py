"""Build the output folder.

output/
  all-config.txt         every config (renamed), Cloudflare ones included
  Cloudflare.txt         configs whose server IP belongs to Cloudflare
  README.md              statistics + sources report
  countries/<Country>.txt  (countries with < MIN_COUNTRY configs: countries/Others.txt)
  protocols/<protocol>.txt
  limited/all-config.txt at most LIMIT configs, spread across countries

Configs behind Cloudflare are NOT put in country files: the IP shows Cloudflare's
data centre, not the real server location.
"""
import base64
import ipaddress
import json
import os
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from check import canonical_key
from validator import _b64

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
LIMIT = 1000
MIN_COUNTRY = 20  # countries with fewer configs go into countries/Others.txt
UNKNOWN = "Unknown"
CF_LABEL = "Cloudflare"

REPO = os.environ.get("GITHUB_REPOSITORY", "akhiAki/config-collector")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/output"

# Cloudflare's published ranges (fallback if the live list cannot be fetched).
CF_V4 = """173.245.48.0/20 103.21.244.0/22 103.22.200.0/22 103.31.4.0/22
141.101.64.0/18 108.162.192.0/18 190.93.240.0/20 188.114.96.0/20
197.234.240.0/22 198.41.128.0/17 162.158.0.0/15 104.16.0.0/13
104.24.0.0/14 172.64.0.0/13 131.0.72.0/22""".split()
CF_V6 = """2400:cb00::/32 2606:4700::/32 2803:f800::/32 2405:b500::/32
2405:8100::/32 2a06:98c0::/29 2c0f:f248::/32""".split()


def cloudflare_networks():
    cidrs = []
    try:
        for url in ("https://www.cloudflare.com/ips-v4", "https://www.cloudflare.com/ips-v6"):
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            cidrs += r.text.split()
        nets = [ipaddress.ip_network(c, strict=False) for c in cidrs]
        if nets:
            return nets
    except (requests.RequestException, ValueError):
        pass
    return [ipaddress.ip_network(c) for c in CF_V4 + CF_V6]


def safe_name(name: str) -> str:
    """'United States' -> 'United_States'; accents removed (safe for raw URLs)."""
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9\-]+", "_", name).strip("_")
    return name or UNKNOWN


def rename(line: str, name: str) -> str:
    """Set the display name of a config (vmess: 'ps' field, others: #fragment)."""
    if line.lower().startswith("vmess://"):
        try:
            data = json.loads(_b64(line[len("vmess://"):].split("#")[0]))
            data["ps"] = name
            blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            return "vmess://" + base64.b64encode(blob.encode("utf-8")).decode()
        except (TypeError, ValueError):
            return line
    return f"{line.split('#', 1)[0]}#{quote(name)}"


def _write(path: Path, lines) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def spread(groups: dict, limit: int) -> list:
    """Take configs round-robin from every group until `limit` is reached."""
    pools = [groups[k] for k in sorted(groups)]
    out, i = [], 0
    while len(out) < limit and any(i < len(p) for p in pools):
        for p in pools:
            if i < len(p) and len(out) < limit:
                out.append(p[i])
        i += 1
    return out


def sources_table(by_source: dict, valid_set: set, final_set: set) -> list:
    """Per-source report. Duplicates are matched by canonical key, so a config that
    only differs by name in two sources counts for BOTH (no first-source bias)."""
    keys = {url: {canonical_key(x) for x in lines} for url, lines in by_source.items()}
    final_keys = {canonical_key(x) for x in final_set}
    seen_in = Counter()
    for ks in keys.values():
        seen_in.update(ks & final_keys)
    rows = []
    for url, lines in by_source.items():
        s = set(lines)
        usable = keys[url] & final_keys
        unique = sum(1 for k in usable if seen_in[k] == 1)
        flag = "failed or empty" if not s else ("no unique configs" if unique == 0 else "")
        rows.append((unique, len(usable), len(s & valid_set), len(s), url, flag))
    rows.sort(reverse=True)
    out = ["| Source | Lines | Valid | Usable | Unique | Note |", "|---|---:|---:|---:|---:|---|"]
    for unique, usable, valid, total, url, flag in rows:
        out.append(f"| `{url}` | {total} | {valid} | {usable} | {unique} | {flag} |")
    return out


def write_output(records: list, by_source: dict, valid_set: set, stats: dict | None = None) -> None:
    nets = cloudflare_networks()

    def is_cf(ip):
        try:
            a = ipaddress.ip_address(ip)
        except ValueError:
            return False
        return any(a in n for n in nets)

    for r in records:
        r["label"] = CF_LABEL if is_cf(r["ip"]) else r["country"]
        # "Frankfurt am Main (Innenstadt I)" -> "Frankfurt am Main"
        r["city"] = re.sub(r"\s*\([^)]*\)", "", r["city"]).strip()
    records.sort(key=lambda r: (r["label"], r["city"], r["host"], r["port"]))

    counter, groups, protocols, cities = Counter(), defaultdict(list), defaultdict(list), Counter()
    for r in records:
        counter[r["label"]] += 1
        parts = [r["label"]]
        if r["label"] != CF_LABEL and r["city"]:
            parts.append(r["city"])
        parts.append(str(counter[r["label"]]))
        r["out"] = rename(r["line"], " - ".join(parts))
        groups[r["label"]].append(r["out"])
        protocols[r["proto"]].append(r["out"])
        if r["label"] != CF_LABEL:
            cities[(r["label"], r["city"] or "-")] += 1

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)  # output/ is fully generated; start clean
    everything = [x for k in sorted(groups) for x in groups[k]]
    _write(OUT_DIR / "all-config.txt", everything)
    if CF_LABEL in groups:
        _write(OUT_DIR / "Cloudflare.txt", groups[CF_LABEL])
    countries = {k: v for k, v in groups.items() if k != CF_LABEL}
    big = {k: v for k, v in countries.items() if len(v) >= MIN_COUNTRY}
    small = {k: v for k, v in countries.items() if len(v) < MIN_COUNTRY}
    for k, v in big.items():
        _write(OUT_DIR / "countries" / f"{safe_name(k)}.txt", v)
    others = [x for k in sorted(small) for x in small[k]]
    if others:
        _write(OUT_DIR / "countries" / "Others.txt", others)
    for k, v in protocols.items():
        _write(OUT_DIR / "protocols" / f"{k}.txt", v)
    limited = spread(groups, LIMIT)
    _write(OUT_DIR / "limited" / "all-config.txt", limited)

    md = [f"# Statistics", "",
          f"Updated: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", "",
          f"- Total configs: **{len(everything)}**",
          f"- Countries: **{len(countries)}**",
          f"- Behind Cloudflare: **{len(groups.get(CF_LABEL, []))}** "
          f"([Cloudflare.txt]({RAW}/Cloudflare.txt))",
          f"- All configs: [all-config.txt]({RAW}/all-config.txt)",
          f"- Limited version: {len(limited)} configs (max {LIMIT}, spread across countries): "
          f"[limited/all-config.txt]({RAW}/limited/all-config.txt)", "",
          ]
    if stats:
        md += ["## Pipeline", "",
               f"- Valid configs: {stats['valid']}",
               f"- After smart dedupe: {stats['after_dedupe']}",
               f"- TCP servers tested: {stats['tcp_tested']} (open: {stats['tcp_alive']}, "
               f"liveness check: {stats['liveness']})",
               f"- UDP-based configs kept untested: {stats['udp_kept']}",
               f"- Final (after locating): {len(records)}",
               "- An open port does not prove the proxy works.", ""]
    md += ["## Protocols", "", "| Protocol | Configs | File |", "|---|---:|---|"]
    for k, v in sorted(protocols.items(), key=lambda x: -len(x[1])):
        md.append(f"| {k} | {len(v)} | [{k}.txt]({RAW}/protocols/{k}.txt) |")
    md += ["", "## Countries", "", "| Country | Configs | File |", "|---|---:|---|"]
    for k, v in sorted(big.items(), key=lambda x: -len(x[1])):
        md.append(f"| {k} | {len(v)} | [{safe_name(k)}.txt]({RAW}/countries/{safe_name(k)}.txt) |")
    if others:
        md.append(f"| Others ({len(small)} countries) | {len(others)} | "
                  f"[Others.txt]({RAW}/countries/Others.txt) |")
        md += ["", f"Others holds countries with fewer than {MIN_COUNTRY} configs: "
               + ", ".join(f"{k} ({len(small[k])})" for k in sorted(small)) + "."]
    md += ["", "## Top cities", "", "| Country | City | Configs |", "|---|---|---:|"]
    for (c, city), n in cities.most_common(15):
        md.append(f"| {c} | {city} | {n} |")
    md += ["", "## Sources", "",
           "Sorted by unique configs (alive and found in no other source). *Usable* = alive and located; "
           "configs that differ only by name count as the same config.",
           ""] + sources_table(by_source, valid_set, {r["line"] for r in records})
    _write(OUT_DIR / "README.md", md)
    print(f"{len(everything)} configs, {len(countries)} countries, "
          f"{len(groups.get(CF_LABEL, []))} Cloudflare, limited {len(limited)}")
