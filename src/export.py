"""Build the output folder (published on the `data` branch, history reset every run).

all-config.txt          every config (renamed), CDN ones included
Cloudflare.txt          configs whose server is behind Cloudflare
CDN.txt                 configs behind other CDNs (Fastly, Akamai, ... by provider name)
README.md               statistics, changes since last run, sources report
countries/<Country>.txt countries with fewer than MIN_COUNTRY configs -> Others.txt
protocols/<proto>.txt
limited/all-config.txt  at most LIMIT configs, spread across countries
_state/                 small files remembered between runs (failures, history, ...)

Configs behind a CDN are NOT put in country files: the IP shows the CDN's data
centre, not the real server location.
"""
import base64
import hashlib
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
STATE_IN = ROOT / "cache" / "state"       # loaded from the data branch before the run
STATE_NEW = ROOT / "cache" / "new_state"  # written by check.py during the run
LIMIT = 1000
MIN_COUNTRY = 20     # countries with fewer configs go into countries/Others.txt
STREAK_LIMIT = 5     # runs in a row before a source is flagged "consider removing"
HISTORY_ROWS = 90
UNKNOWN = "Unknown"
CF_LABEL = "Cloudflare"
CDN_LABEL = "CDN"
CDN_LABELS = {CF_LABEL, CDN_LABEL}
# Provider-name keywords (from the ASN database) that identify other CDNs.
CDN_KEYWORDS = ("cloudflare", "fastly", "akamai", "g-core", "gcore", "cdn77", "datacamp",
                "incapsula", "imperva", "stackpath", "edgecast", "edgio", "cloudfront")

REPO = os.environ.get("GITHUB_REPOSITORY", "akhiAki/config-collector")
DATA_BRANCH = "data"
RAW = f"https://raw.githubusercontent.com/{REPO}/{DATA_BRANCH}"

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


def flag(iso: str) -> str:
    """'DE' -> flag emoji; '' if the code is not two letters."""
    iso = (iso or "").upper()
    if len(iso) != 2 or not iso.isascii() or not iso.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in iso)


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


def _load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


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


def key_hash(line: str) -> str:
    return hashlib.sha1(repr(canonical_key(line)).encode()).hexdigest()[:12]


def sources_table(by_source: dict, valid_set: set, final_set: set, streaks: dict):
    """Per-source report + updated streak counters.

    Duplicates are matched by canonical key, so a config that only differs by name in
    two sources counts for BOTH (no first-source bias)."""
    keys = {url: {canonical_key(x) for x in lines} for url, lines in by_source.items()}
    final_keys = {canonical_key(x) for x in final_set}
    seen_in = Counter()
    for ks in keys.values():
        seen_in.update(ks & final_keys)
    rows, new = [], {}
    for url, lines in by_source.items():
        s = set(lines)
        usable = keys[url] & final_keys
        unique = sum(1 for k in usable if seen_in[k] == 1)
        old = streaks.get(url, {})
        empty = old.get("empty", 0) + 1 if not s else 0
        no_unique = old.get("no_unique", 0) + 1 if (s and unique == 0) else 0
        new[url] = {"empty": empty, "no_unique": no_unique}
        notes = []
        if not s:
            notes.append(f"failed or empty ({empty} runs)")
        elif unique == 0:
            notes.append(f"no unique configs ({no_unique} runs)")
        elif len(usable) < 0.02 * len(s):
            notes.append("low yield")
        if max(empty, no_unique) >= STREAK_LIMIT:
            notes.append("consider removing")
        rows.append((unique, len(usable), len(s & valid_set), len(s), url, "; ".join(notes)))
    rows.sort(reverse=True)
    out = ["| Source | Lines | Valid | Usable | Unique | Note |", "|---|---:|---:|---:|---:|---|"]
    for unique, usable, valid, total, url, note in rows:
        out.append(f"| `{url}` | {total} | {valid} | {usable} | {unique} | {note} |")
    return out, new


def write_output(records: list, by_source: dict, valid_set: set, stats: dict | None = None) -> None:
    nets = cloudflare_networks()

    def is_cf(ip):
        try:
            a = ipaddress.ip_address(ip)
        except ValueError:
            return False
        return any(a in n for n in nets)

    for r in records:
        low = r.get("org", "").lower()
        if is_cf(r["ip"]) or "cloudflare" in low:
            r["label"] = CF_LABEL
        elif any(k in low for k in CDN_KEYWORDS):
            r["label"] = CDN_LABEL
        else:
            r["label"] = r["country"]
        # "Frankfurt am Main (Innenstadt I)" -> "Frankfurt am Main"
        r["city"] = re.sub(r"\s*\([^)]*\)", "", r["city"]).strip()
    records.sort(key=lambda r: (r["label"], r["city"], r["host"], r["port"]))

    counter, groups, protocols = Counter(), defaultdict(list), defaultdict(list)
    cities, providers = Counter(), Counter()
    for r in records:
        label = r["label"]
        counter[label] += 1
        head = label
        if label not in CDN_LABELS and flag(r.get("iso", "")):
            head = f"{flag(r['iso'])} {label}"
        parts = [head]
        if label not in CDN_LABELS and r["city"]:
            parts.append(r["city"])
        parts.append(str(counter[label]))
        r["out"] = rename(r["line"], " - ".join(parts))
        groups[label].append(r["out"])
        protocols[r["proto"]].append(r["out"])
        if label not in CDN_LABELS:
            cities[(label, r["city"] or "-")] += 1
        if r.get("org"):
            providers[(r["org"], label in CDN_LABELS)] += 1

    # ---- state remembered from the previous run (read before output/ is wiped)
    prev_keys = _load_json(STATE_IN / "previous.json", None)
    prev_history = []
    try:
        prev_history = (STATE_IN / "history.csv").read_text(encoding="utf-8").splitlines()[1:]
    except OSError:
        pass
    current_keys = {key_hash(r["line"]) for r in records}

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)  # output/ is fully generated; start clean
    everything = [x for k in sorted(groups) for x in groups[k]]
    _write(OUT_DIR / "all-config.txt", everything)
    for label, fname in ((CF_LABEL, "Cloudflare.txt"), (CDN_LABEL, "CDN.txt")):
        if label in groups:
            _write(OUT_DIR / fname, groups[label])
    countries = {k: v for k, v in groups.items() if k not in CDN_LABELS}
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

    # ---- sources report + streaks
    src_lines, new_streaks = sources_table(by_source, valid_set, {r["line"] for r in records},
                                           _load_json(STATE_IN / "sources.json", {}))

    # ---- state for the next run
    now = datetime.now(timezone.utc)
    row = f"{now:%Y-%m-%d %H:%M},{len(everything)},{len(groups.get(CF_LABEL, []))}," \
          f"{len(groups.get(CDN_LABEL, []))},{len(countries)}"
    history = (prev_history + [row])[-HISTORY_ROWS:]
    state = OUT_DIR / "_state"
    _write(state / "previous.json", [json.dumps(sorted(current_keys))])
    _write(state / "history.csv", ["date,total,cloudflare,cdn,countries"] + history)
    _write(state / "sources.json", [json.dumps(new_streaks)])
    if (STATE_NEW / "failures.json").exists():
        shutil.copy(STATE_NEW / "failures.json", state / "failures.json")

    # ---- README
    cf_n, cdn_n = len(groups.get(CF_LABEL, [])), len(groups.get(CDN_LABEL, []))
    md = ["# Statistics", "", f"Updated: {now:%Y-%m-%d %H:%M} UTC", "",
          f"- Total configs: **{len(everything)}**",
          f"- Countries: **{len(countries)}**",
          f"- Behind Cloudflare: **{cf_n}** ([Cloudflare.txt]({RAW}/Cloudflare.txt))",
          f"- Behind other CDNs: **{cdn_n}**" + (f" ([CDN.txt]({RAW}/CDN.txt))" if cdn_n else ""),
          f"- All configs: [all-config.txt]({RAW}/all-config.txt)",
          f"- Limited version: {len(limited)} configs (max {LIMIT}, spread across countries): "
          f"[limited/all-config.txt]({RAW}/limited/all-config.txt)", ""]
    if stats:
        md += ["## Pipeline", "",
               f"- Valid configs: {stats['valid']}",
               f"- After smart dedupe: {stats['after_dedupe']}",
               f"- TCP servers tested: {stats['tcp_tested']} (open: {stats['tcp_alive']}, "
               f"liveness check: {stats['liveness']})",
               f"- Failed this run but kept (failure memory): {stats.get('tcp_kept_failing', 0)}; "
               f"removed after repeated failures: {stats.get('tcp_dropped', 0)}",
               f"- UDP-based configs kept untested: {stats['udp_kept']}",
               f"- Final (after locating): {len(records)}",
               "- An open port does not prove the proxy works.", ""]
    md += ["## Changes since last run", ""]
    if prev_keys is None:
        md += ["- First run with change tracking; the next run will show differences.", ""]
    else:
        prev_set = set(prev_keys)
        md += [f"- Added: **{len(current_keys - prev_set)}** | Removed: **{len(prev_set - current_keys)}** "
               f"| Previous run: {len(prev_set)} configs", ""]
    md += ["### Recent runs", "", "| Date (UTC) | Total | Cloudflare | CDN | Countries |", "|---|---:|---:|---:|---:|"]
    for h in reversed(history[-7:]):
        md.append("| " + " | ".join(h.split(",")) + " |")
    md += ["", "## Protocols", "", "| Protocol | Configs | File |", "|---|---:|---|"]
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
    if providers:
        md += ["", "## Top providers (network)", "", "| Provider | Configs | Type |", "|---|---:|---|"]
        for (org, is_cdn), n in providers.most_common(15):
            md.append(f"| {org} | {n} | {'CDN' if is_cdn else ''} |")
    md += ["", "## Sources", "",
           "Sorted by unique configs (alive and found in no other source). *Usable* = alive and "
           "located; configs that differ only by name count as the same config.", ""] + src_lines
    _write(OUT_DIR / "README.md", md)
    print(f"{len(everything)} configs, {len(countries)} countries, {cf_n} Cloudflare, "
          f"{cdn_n} CDN, limited {len(limited)}")
