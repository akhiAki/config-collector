"""Smart dedupe + liveness check.   cache/valid.txt -> cache/checked.txt

1. Smart dedupe: configs with the same server, port, credentials and transport
   settings are duplicates even if only their names differ (first one is kept).
2. Liveness: ONE short TCP connection per unique host:port, TCP protocols only.
   UDP-based protocols (hysteria, hysteria2, tuic) cannot be tested this way and
   are kept untested. Set SKIP_LIVENESS=1 to skip this step.
3. Failure memory: a server that was open before is kept until it fails MAX_FAILS
   runs in a row (so one blocked or flaky run does not remove it). A server that
   has never been seen open and fails is dropped at once.

A successful connection only means the port is open; it does not prove the proxy
works. Servers that block GitHub's IP ranges look dead although they work elsewhere.
"""
import json
import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validator import _b64, validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "cache" / "valid.txt"
OUT = ROOT / "cache" / "checked.txt"
STATS = ROOT / "cache" / "stats.json"
STATE_IN = ROOT / "cache" / "state" / "failures.json"
STATE_OUT = ROOT / "cache" / "new_state" / "failures.json"
MAX_FAILS = 3    # consecutive failed runs before a known server is removed
TIMEOUT = 3      # seconds per connection
WORKERS = 100    # connections in parallel
UDP = {"hysteria", "hysteria2", "tuic"}


def canonical_key(line: str):
    """Identity of a config without its display name."""
    low = line.lower()
    try:
        if low.startswith("vmess://"):
            d = json.loads(_b64(line[len("vmess://"):].split("#")[0]))
            low_keys = ("net", "host", "tls", "sni", "type")
            return ("vmess", str(d.get("add")).lower(), str(d.get("port")),
                    str(d.get("id")).lower(), str(d.get("path", "")),
                    *(str(d.get(k, "")).lower() for k in low_keys))
        if low.startswith("ss://"):
            body, _, query = line[len("ss://"):].split("#")[0].partition("?")
            if "@" in body:
                userinfo, _, hostport = body.rpartition("@")
                dec = _b64(userinfo)
                creds = dec if dec and ":" in dec else userinfo
            else:
                creds, _, hostport = _b64(body).rpartition("@")
            u = urlsplit("//" + hostport)
            return ("ss", creds, (u.hostname or "").lower(), u.port, query)
        u = urlsplit(line)
        scheme = "hysteria2" if u.scheme.lower() == "hy2" else u.scheme.lower()
        query = tuple(sorted((k.lower(), v) for k, v in parse_qsl(u.query, keep_blank_values=True)))
        user = u.username or ""
        if scheme in ("vless", "tuic"):
            user = user.lower()  # UUIDs are case-insensitive
        return (scheme, (u.hostname or "").lower(), u.port, user, u.password or "", query)
    except Exception:
        return ("raw", line)


def smart_dedupe(lines: list) -> list:
    seen, kept = set(), []
    for line in lines:
        key = canonical_key(line)
        if key not in seen:
            seen.add(key)
            kept.append(line)
    return kept


def tcp_alive(target) -> bool:
    host, port = target
    try:
        with socket.create_connection((host, port), timeout=TIMEOUT):
            return True
    except OSError:
        return False


def apply_failure_memory(targets, results, prev, max_fails=MAX_FAILS):
    """Decide which servers stay. Returns (kept_targets, new_state, open_n, kept_failing, dropped)."""
    kept, new = set(), {}
    open_n = kept_failing = dropped = 0
    for target, ok in zip(targets, results):
        key = f"{target[0]}|{target[1]}"
        old = prev.get(key, {})
        if ok:
            new[key] = {"ok": 1, "fails": 0}
            kept.add(target)
            open_n += 1
        elif old.get("ok"):
            fails = old.get("fails", 0) + 1
            if fails < max_fails:
                new[key] = {"ok": 1, "fails": fails}
                kept.add(target)
                kept_failing += 1
            else:
                dropped += 1
        # never seen open and failing now -> dropped, nothing remembered
    return kept, new, open_n, kept_failing, dropped


def load_failures() -> dict:
    try:
        return json.loads(STATE_IN.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> None:
    if not IN.exists():
        sys.exit("cache/valid.txt not found. Run src/validator.py first.")
    lines = [x.strip() for x in IN.read_text(encoding="utf-8").splitlines() if x.strip()]
    unique = smart_dedupe(lines)
    infos = [(line, validate(line)) for line in unique]
    targets = sorted({(i["host"], i["port"]) for _, i in infos if i and i["proto"] not in UDP})
    prev = load_failures()
    STATE_OUT.parent.mkdir(parents=True, exist_ok=True)
    if os.environ.get("SKIP_LIVENESS") == "1":
        alive, new_state, open_n, kept_failing, dropped, mode = set(targets), prev, len(targets), 0, 0, "skipped"
    else:
        print(f"testing {len(targets)} servers ({WORKERS} at a time, {TIMEOUT}s timeout)...")
        with ThreadPoolExecutor(WORKERS) as pool:
            results = list(pool.map(tcp_alive, targets))
        alive, new_state, open_n, kept_failing, dropped = apply_failure_memory(targets, results, prev)
        mode = "done"
    STATE_OUT.write_text(json.dumps(new_state), encoding="utf-8")
    kept = [line for line, i in infos
            if i and (i["proto"] in UDP or (i["host"], i["port"]) in alive)]
    udp = sum(1 for _, i in infos if i and i["proto"] in UDP)
    OUT.write_text("\n".join(kept) + "\n", encoding="utf-8")
    stats = {"valid": len(lines), "after_dedupe": len(unique), "tcp_tested": len(targets),
             "tcp_alive": open_n, "tcp_kept_failing": kept_failing, "tcp_dropped": dropped,
             "udp_kept": udp, "final": len(kept), "liveness": mode}
    STATS.write_text(json.dumps(stats), encoding="utf-8")
    print(stats)


if __name__ == "__main__":
    main()
