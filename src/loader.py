"""Task 2: load all sources, merge, dedupe.

Reads URLs from sources.txt, downloads them in parallel (one retry each), decodes
base64 subscriptions, removes blank/comment lines and exact duplicates, and writes
cache/merged.txt plus cache/by_source.json (lines per source, for the sources report).
"""
import base64
import binascii
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources.txt"
OUT = ROOT / "cache" / "merged.txt"
TIMEOUT = 30
WORKERS = 8
HEADERS = {"User-Agent": "config-collector"}


def read_sources(path: Path = SOURCES) -> list[str]:
    urls = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


def maybe_b64_decode(text: str) -> str:
    """Many subscriptions are one base64 blob. Decode it if it is one."""
    body = "".join(text.split())
    if not body or "://" in text:
        return text
    body += "=" * (-len(body) % 4)
    try:
        return base64.b64decode(body, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return text


def split_lines(text: str) -> list[str]:
    lines = []
    for line in maybe_b64_decode(text).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


def fetch(url: str) -> list[str]:
    error = None
    for _ in range(2):  # one retry
        try:
            resp = requests.get(url, timeout=TIMEOUT, headers=HEADERS)
            resp.raise_for_status()
            return split_lines(resp.text)
        except requests.RequestException as exc:
            error = exc
    print(f"[skip] {url} -> {error}", file=sys.stderr)
    return []


def dedupe(lines: list[str]) -> list[str]:
    return list(dict.fromkeys(lines))  # keeps first-seen order


def main() -> None:
    urls = read_sources()
    if not urls:
        sys.exit("sources.txt has no URLs yet.")
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(fetch, urls))  # keeps the order of sources.txt
    all_lines: list[str] = []
    by_source: dict[str, list[str]] = {}
    for url, got in zip(urls, results):
        print(f"[ok] {len(got):>6} lines  {url}")
        by_source[url] = dedupe(got)
        all_lines.extend(got)
    unique = dedupe(all_lines)
    OUT.parent.mkdir(exist_ok=True)
    (OUT.parent / "by_source.json").write_text(json.dumps(by_source), encoding="utf-8")
    OUT.write_text("\n".join(unique) + "\n", encoding="utf-8")
    print(f"total {len(all_lines)} -> unique {len(unique)} -> {OUT}")


if __name__ == "__main__":
    main()
