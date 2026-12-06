"""Automatic tests. Run with:  python -m unittest discover -s tests -v"""
import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import check  # noqa: E402
import export  # noqa: E402
import loader  # noqa: E402
from validator import validate  # noqa: E402

UID = "123e4567-e89b-12d3-a456-426614174000"


def vmess(ps="x", port=443, path="/"):
    d = {"add": "a.example.com", "port": str(port), "id": UID, "ps": ps, "net": "ws", "path": path}
    return "vmess://" + base64.b64encode(json.dumps(d).encode()).decode()


class ValidatorTests(unittest.TestCase):
    def test_valid_configs(self):
        self.assertEqual(validate(f"vless://{UID}@1.2.3.4:443?type=ws#n")["proto"], "vless")
        self.assertEqual(validate(vmess())["host"], "a.example.com")
        self.assertEqual(validate("trojan://pw@host.example.com:443")["port"], 443)
        self.assertEqual(validate("hy2://pw@1.2.3.4:443")["proto"], "hysteria2")

    def test_invalid_configs(self):
        for bad in ("hello", "http://x.com", "vless://abc@1.2.3.4:443",
                    f"vless://{UID}@1.2.3.4:0", "trojan://host.example.com:443"):
            self.assertIsNone(validate(bad), bad)


class DedupeTests(unittest.TestCase):
    def test_same_config_different_name(self):
        a = f"vless://{UID}@8.8.8.8:443?type=ws&path=%2Fa#one"
        b = f"vless://{UID.upper()}@8.8.8.8:443?path=%2Fa&type=ws#two"
        self.assertEqual(check.canonical_key(a), check.canonical_key(b))
        self.assertEqual(len(check.smart_dedupe([a, b])), 1)
        self.assertEqual(check.canonical_key(vmess("x")), check.canonical_key(vmess("y")))

    def test_different_settings_are_kept(self):
        self.assertNotEqual(check.canonical_key(vmess(path="/a")), check.canonical_key(vmess(path="/b")))
        a = f"vless://{UID}@8.8.8.8:443?path=%2Fa"
        b = f"vless://{UID}@8.8.8.8:443?path=%2Fb"
        self.assertEqual(len(check.smart_dedupe([a, b])), 2)


class FailureMemoryTests(unittest.TestCase):
    def test_rules(self):
        targets = [("a", 1), ("b", 1), ("c", 1), ("d", 1)]
        prev = {"b|1": {"ok": 1, "fails": 0}, "c|1": {"ok": 1, "fails": 2}}
        kept, new, open_n, kept_failing, dropped = check.apply_failure_memory(
            targets, [True, False, False, False], prev, max_fails=3)
        self.assertEqual(kept, {("a", 1), ("b", 1)})     # open + known server failing once
        self.assertEqual(new["b|1"]["fails"], 1)
        self.assertNotIn("c|1", new)                     # third failure in a row: removed
        self.assertNotIn("d|1", new)                     # never open: dropped, not remembered
        self.assertEqual((open_n, kept_failing, dropped), (1, 1, 1))

    def test_recovery_resets_counter(self):
        _, new, *_ = check.apply_failure_memory([("c", 1)], [True], {"c|1": {"ok": 1, "fails": 2}})
        self.assertEqual(new["c|1"]["fails"], 0)


class NamingTests(unittest.TestCase):
    def test_rename(self):
        out = export.rename(vmess("old"), "Germany - 1")
        data = json.loads(base64.b64decode(out[len("vmess://"):]))
        self.assertEqual(data["ps"], "Germany - 1")
        self.assertTrue(export.rename("trojan://pw@h:443#old", "A B").endswith("#A%20B"))

    def test_flag_and_safe_name(self):
        self.assertEqual(export.flag("DE"), "\U0001F1E9\U0001F1EA")
        self.assertEqual(export.flag(""), "")
        self.assertEqual(export.flag("XYZ"), "")
        self.assertEqual(export.safe_name("Côte d'Ivoire"), "Cote_d_Ivoire")
        self.assertEqual(export.safe_name("United States"), "United_States")

    def test_spread_is_diverse_and_capped(self):
        groups = {"A": [f"a{i}" for i in range(10)], "B": ["b0", "b1"]}
        out = export.spread(groups, 5)
        self.assertEqual(len(out), 5)
        self.assertEqual(out[:4], ["a0", "b0", "a1", "b1"])


class LoaderTests(unittest.TestCase):
    def test_base64_and_comments(self):
        blob = base64.b64encode(b"trojan://x@h:1\n# c\n\nss://y\n").decode()
        self.assertEqual(loader.split_lines(blob), ["trojan://x@h:1", "ss://y"])
        self.assertEqual(loader.dedupe(["a", "b", "a"]), ["a", "b"])


class ExportEndToEnd(unittest.TestCase):
    def test_layout_state_and_changes(self):
        def rec(line, ip, country, iso, city, org="", proto="trojan"):
            return {"line": line, "proto": proto, "host": ip, "port": 443, "ip": ip,
                    "country": country, "iso": iso, "city": city, "org": org}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            export.OUT_DIR, export.STATE_IN, export.STATE_NEW = tmp / "out", tmp / "in", tmp / "new"
            export.cloudflare_networks = lambda: [export.ipaddress.ip_network(c) for c in export.CF_V4]
            records = [rec(f"trojan://p{i}@8.8.8.8:443", "8.8.8.8", "Germany", "DE", "Berlin (Mitte)") for i in range(25)]
            records += [rec("trojan://p@104.16.1.1:443", "104.16.1.1", "United States", "US", "SF"),
                        rec("trojan://p@2.2.2.2:443", "2.2.2.2", "France", "FR", "Paris", org="Fastly, Inc."),
                        rec("trojan://p@3.3.3.3:443", "3.3.3.3", "Chile", "CL", "Santiago")]
            export.write_output([dict(r) for r in records], {"s1": [r["line"] for r in records], "s2": []},
                                {r["line"] for r in records}, None)
            out = export.OUT_DIR
            for f in ("all-config.txt", "Cloudflare.txt", "CDN.txt", "README.md", "limited/all-config.txt",
                      "countries/Germany.txt", "countries/Others.txt", "protocols/trojan.txt",
                      "_state/previous.json", "_state/history.csv", "_state/sources.json"):
                self.assertTrue((out / f).exists(), f)
            self.assertFalse((out / "countries" / "Chile.txt").exists())  # small country -> Others
            self.assertIn("Berlin%20-%201", (out / "countries" / "Germany.txt").read_text().splitlines()[0])
            readme = (out / "README.md").read_text()
            self.assertIn("First run with change tracking", readme)
            self.assertIn("failed or empty (1 runs)", readme)
            # second run, with state from the first, and one config removed
            export.STATE_IN = tmp / "state2"
            (tmp / "state2").mkdir()
            for f in ("previous.json", "history.csv", "sources.json"):
                (tmp / "state2" / f).write_text((out / "_state" / f).read_text())
            export.write_output([dict(r) for r in records[:-1]], {"s1": [r["line"] for r in records], "s2": []},
                                {r["line"] for r in records}, None)
            readme2 = (export.OUT_DIR / "README.md").read_text()
            self.assertIn("Added: **0** | Removed: **1**", readme2)
            self.assertIn("failed or empty (2 runs)", readme2)


if __name__ == "__main__":
    unittest.main()
