# -*- coding: utf-8 -*-
"""DATA_FREEZE is the zero-backward boundary before ⑦ renders."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))

import check_data_freeze as F  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DataFreezeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures").mkdir()
        (self.root / "results").mkdir()
        (self.root / "figures" / "data").mkdir()
        self.source = self.root / "results" / "q1.json"
        self.source.write_text("{}", encoding="utf-8")
        self.bundle = self.root / "figures" / "data" / "b1.npz"
        self.bundle.write_bytes(b"npz")
        self.freeze = self.root / "figures" / "DATA_FREEZE.json"

    def _write(self, **overrides):
        data = {
            "schema_version": 1,
            "source_hash": {"results/q1.json": _sha(self.source),
                            "figures/data/b1.npz": _sha(self.bundle)},
            "transform_code": {"results/q1.json": _sha(self.source)},
            "claims": ["C1"],
        }
        data.update(overrides)
        self.freeze.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_missing_freeze_fails(self):
        result = F.check(self.root)
        self.assertFalse(result["ok"])
        self.assertIn("DATA_FREEZE", " ".join(result["issues"]))

    def test_a_matching_freeze_passes(self):
        self._write()
        self.assertTrue(F.check(self.root)["ok"], F.check(self.root)["issues"])

    def test_changed_source_fails(self):
        self._write()
        self.source.write_text('{"x": 1}', encoding="utf-8")
        self.assertFalse(F.check(self.root)["ok"])

    def test_missing_claims_fails(self):
        self._write(claims=[])
        self.assertFalse(F.check(self.root)["ok"])

    def test_empty_hash_does_not_skip_the_comparison(self):
        self._write(source_hash={"results/q1.json": ""})
        result = F.check(self.root)
        self.assertFalse(result["ok"])
        self.assertIn("sha256 缺失", " ".join(result["issues"]))


if __name__ == "__main__":
    unittest.main()
