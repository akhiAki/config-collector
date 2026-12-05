"""Task 3: validate configs.

Reads cache/merged.txt, keeps only structurally valid configs for the common
protocols (vmess, vless, trojan, ss, hysteria2/hy2, hysteria, tuic), and writes
cache/valid.txt. validate() also returns host and port, which task 4 needs for
the exit-IP lookup.
"""
import base64
import binascii
import json
import re
import sys
import uuid
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "cache" / "merged.txt"
OUT = ROOT / "cache" / "valid.txt"

SS_METHODS = {
    "aes-128-gcm", "aes-192-gcm", "aes-256-gcm", "chacha20-ietf-poly1305",
    "xchacha20-ietf-poly1305", "2022-blake3-aes-128-gcm",
    "2022-blake3-aes-256-gcm", "2022-blake3-chacha20-poly1305",
    "aes-128-cfb", "aes-192-cfb", "aes-256-cfb", "chacha20-ietf", "rc4-md5",
}
HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9\-\.]*[A-Za-z0-9])?$")


def _b64(s: str) -> str | None:
    s = s.strip().replace("-", "+").replace("_", "/")
    s += "=" * (-len(s) % 4)
    try:
        return base64.b64decode(s, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        return None


def _host_ok(host: str | None) -> bool:
    if not host or len(host) > 253:
        return False
    if ":" in host:  # IPv6 (urlsplit strips the brackets)
        return bool(re.fullmatch(r"[0-9A-Fa-f:\.]+", host)) and host.count(":") >= 2
    return bool(HOST_RE.match(host))


def _port_ok(port) -> bool:
    try:
        return 1 <= int(port) <= 65535
    except (TypeError, ValueError):
        return False


def _uuid_ok(value: str | None) -> bool:
    try:
        uuid.UUID(value or "")
        return True
    except ValueError:
        return False


def _result(proto, host, port):
    return {"proto": proto, "host": host, "port": int(port)}


def _v_vmess(line):
    raw = _b64(line[len("vmess://"):].split("#")[0])
    if not raw:
        return None
    try:
        d = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    host, port, uid = d.get("add"), d.get("port"), d.get("id")
    if _host_ok(host) and _port_ok(port) and _uuid_ok(uid):
        return _result("vmess", host, port)
    return None


def _v_vless(line):
    u = urlsplit(line)
    try:
        port = u.port
    except ValueError:
        return None
    if _uuid_ok(u.username) and _host_ok(u.hostname) and _port_ok(port):
        return _result("vless", u.hostname, port)
    return None


def _v_trojan(line):
    u = urlsplit(line)
    try:
        port = u.port
    except ValueError:
        return None
    if u.username and _host_ok(u.hostname) and _port_ok(port):
        return _result("trojan", u.hostname, port)
    return None


def _v_ss(line):
    body = line[len("ss://"):].split("#")[0].split("?")[0]
    if "@" in body:  # ss://base64(method:pass)@host:port  or plain method:pass@host:port
        userinfo, _, hostport = body.rpartition("@")
        decoded = _b64(userinfo)
        creds = decoded if decoded and ":" in decoded else userinfo
    else:  # ss://base64(method:pass@host:port)
        decoded = _b64(body)
        if not decoded or "@" not in decoded:
            return None
        creds, _, hostport = decoded.rpartition("@")
    method, _, password = creds.partition(":")
    if method.lower() not in SS_METHODS or not password:
        return None
    u = urlsplit("//" + hostport)
    try:
        port = u.port
    except ValueError:
        return None
    if _host_ok(u.hostname) and _port_ok(port):
        return _result("ss", u.hostname, port)
    return None


def _v_hy2(line):
    u = urlsplit(line)
    try:
        port = u.port
    except ValueError:
        return None
    if u.username and _host_ok(u.hostname) and _port_ok(port):
        return _result("hysteria2", u.hostname, port)
    return None


def _v_hysteria(line):
    u = urlsplit(line)
    try:
        port = u.port
    except ValueError:
        return None
    if _host_ok(u.hostname) and _port_ok(port):
        return _result("hysteria", u.hostname, port)
    return None


def _v_tuic(line):
    u = urlsplit(line)
    try:
        port = u.port
    except ValueError:
        return None
    if _uuid_ok(u.username) and u.password and _host_ok(u.hostname) and _port_ok(port):
        return _result("tuic", u.hostname, port)
    return None


VALIDATORS = {
    "vmess://": _v_vmess, "vless://": _v_vless, "trojan://": _v_trojan,
    "ss://": _v_ss, "hysteria2://": _v_hy2, "hy2://": _v_hy2,
    "hysteria://": _v_hysteria, "tuic://": _v_tuic,
}


def validate(line: str) -> dict | None:
    """Return {'proto','host','port'} if the config looks valid, else None."""
    line = line.strip()
    for prefix, fn in VALIDATORS.items():
        if line.lower().startswith(prefix):
            try:
                return fn(line)
            except Exception:  # never let one bad line stop the run
                return None
    return None


def main() -> None:
    if not IN.exists():
        sys.exit("cache/merged.txt not found. Run src/loader.py first.")
    kept, stats, dropped = [], Counter(), 0
    for line in IN.read_text(encoding="utf-8").splitlines():
        info = validate(line)
        if info:
            kept.append(line.strip())
            stats[info["proto"]] += 1
        else:
            dropped += 1
    OUT.write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(f"valid {len(kept)}, dropped {dropped}")
    for proto, n in stats.most_common():
        print(f"  {proto:<10} {n}")


if __name__ == "__main__":
    main()
