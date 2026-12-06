"""Task 2: load all sources, merge, dedupe.

Reads URLs from sources.txt, downloads each one, decodes base64 subscriptions,
removes blank/comment lines and exact duplicates, and writes cache/merged.txt.
Validation and geo-sorting come in later tasks.
"""
import base64
import binascii
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources.txt"
OUT = ROOT / "cache" / "merged.txt"
TIMEOUT = 30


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
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"[skip] {url} -> {exc}", file=sys.stderr)
        return []
    return split_lines(resp.text)


def dedupe(lines: list[str]) -> list[str]:
    return list(dict.fromkeys(lines))  # keeps first-seen order


def main() -> None:
    urls = read_sources()
    if not urls:
        sys.exit("sources.txt has no URLs yet.")
    all_lines: list[str] = []
    by_source: dict[str, list[str]] = {}
    for url in urls:
        got = fetch(url)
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
