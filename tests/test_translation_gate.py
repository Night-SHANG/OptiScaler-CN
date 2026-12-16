import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_localization as gate
from loclib import sha


class TranslationGateTests(unittest.TestCase):
    def run_gate(self, zh, *extra):
        catalog = {"entries":{"key":{"source":"Restore", "source_hash":sha("Restore")}}}
        english = {"locale":"en-US", "entries":{"key":{"text":"Restore"}}}
        def load(path, default=None):
            return {"catalog.json": catalog, "zh-CN.json": {"locale":"zh-CN","entries":zh},
                    "en-US.json": english}[path.name]
        with patch.object(gate, "load_json", load), patch.object(sys, "argv", ["check", "--channel", "stable", *extra]):
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                return gate.main()

    def test_fallback_use_remains_available_but_explicit_strict_builds_stop(self):
        self.assertEqual(self.run_gate({}), 0)
        self.assertNotEqual(self.run_gate({}, "--strict"), 0)
        stale = {"key":{"text":"恢复", "source_hash":sha("Reset"),"state":"reviewed"}}
        self.assertNotEqual(self.run_gate(stale, "--strict"), 0)
        valid = {"key":{"text":"恢复", "source_hash":sha("Restore"),"state":"reviewed"}}
        self.assertEqual(self.run_gate(valid, "--strict"), 0)
