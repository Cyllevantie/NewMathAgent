"""Empirical literals use inputs certified before the drawing stage."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
for path in (PROJECT, SCRIPTS):
    sys.path.insert(0, str(path))

from lib.visualization.provenance import (certify_empirical_reference, check_literals,
                                          read_reference)
import derive_views
import figure_lock
import studio


def save_locked_fixture(root, arrays, units, sources):
    """Create real stage-④ v2 data with JSON inputs present before signing."""
    root = Path(root)
    (root / "config").mkdir(exist_ok=True)
    (root / "config/visualization.json").write_bytes((PROJECT / "config/visualization.json").read_bytes())
    (root / "reports").mkdir(exist_ok=True)
    (root / "reports/CLAIMS.json").write_text(json.dumps({"schema_version": 2, "claims": [
        {"claim_id": "C1", "statement": "Synthetic series for source validation."}]}), encoding="utf-8")
    for rel, body in sources.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body), encoding="utf-8")
    y = next(name for name in arrays if name != "x")
    studio.save_data(root, "b1", arrays, claims=["C1"], sources=list(sources),
                     structures=[{"kind": "series", "x": "x", "y": y}],
                     field_roles={name: ["coordinate" if name == "x" else "value"] for name in arrays},
                     units=units)
    return json.loads((root / "figures/DATA_MANIFEST.json").read_text(encoding="utf-8"))


class SourceCertificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="source_certification_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.arrays = {"x": np.array([0., 1.]), "v": np.array([110., 120.])}
        self.manifest = save_locked_fixture(self.root, self.arrays, {"x": "s", "v": "h"}, {
            "results/audited.json": {"value": [110., 120.], "unit": "h"}})

    def write(self, rel, value):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def literal(self, value, source, unit="h"):
        return {"values": {"literal": value, "literal_kind": "empirical", "unit": unit,
                            "source": source}}

    def issues(self, value, source, unit="h"):
        return check_literals(self.literal(value, source, unit), {"values": "empirical"}, root=self.root)

    def test_json_source_present_before_signing_is_certified(self):
        self.assertEqual(self.issues([110., 120.], {"artifact": "results/audited.json"}), [])
        self.assertEqual(figure_lock.verify_one(self.root, "b1", check_meta=False), [])

    def test_direct_locked_bundle_field_is_certified(self):
        value, unit = certify_empirical_reference(self.root, {"bundle": "b1", "field": "v"})
        np.testing.assert_array_equal(value, [110., 120.])
        self.assertEqual(unit, "h")

    def test_post_lock_json_and_matching_literal_are_not_certified(self):
        source = {"artifact": "results/fake.json"}
        for values in ([900., 950.], [999., 999.]):
            with self.subTest(values=values):
                self.write("results/fake.json", {"value": values, "unit": "h"})
                self.assertTrue(any("未被④数据锁认证" in x for x in self.issues(values, source)))
        self.assertEqual(figure_lock.verify_one(self.root, "b1", check_meta=False), [])

    def test_appending_to_current_manifest_sources_does_not_certify_a_file(self):
        self.write("results/fake.json", {"value": [900., 950.], "unit": "h"})
        self.manifest["figures"]["b1"]["sources"].append("results/fake.json")
        self.write("figures/DATA_MANIFEST.json", self.manifest)
        self.assertEqual(figure_lock.verify_one(self.root, "b1", check_meta=False), [])
        self.assertTrue(self.issues([900., 950.], {"artifact": "results/fake.json"}))

    def test_read_reference_stays_a_reader_without_claiming_certification(self):
        self.write("results/unverified.json", {"value": [900., 950.], "unit": "h"})
        source = {"artifact": "results/unverified.json"}
        self.assertEqual(read_reference(self.root, source), ([900., 950.], "h"))
        with self.assertRaisesRegex(ValueError, "未被④数据锁认证"):
            certify_empirical_reference(self.root, source)

    def test_locked_json_value_change_is_rejected_even_with_matching_literal(self):
        self.write("results/audited.json", {"value": [900., 950.], "unit": "h"})
        self.assertTrue(any("来源锁失效" in x for x in self.issues(
            [900., 950.], {"artifact": "results/audited.json"})))

    def test_locked_json_unit_change_is_rejected_even_with_matching_literal(self):
        self.write("results/audited.json", {"value": [110., 120.], "unit": "K"})
        self.assertTrue(any("来源锁失效" in x for x in self.issues(
            [110., 120.], {"artifact": "results/audited.json"}, "K")))

    def test_locked_npz_change_is_rejected_even_with_matching_literal(self):
        np.savez(self.root / "figures/data/b1.npz", x=self.arrays["x"], v=np.array([900., 950.]))
        self.assertTrue(any("来源锁失效" in x for x in self.issues(
            [900., 950.], {"bundle": "b1", "field": "v"})))

    def test_duplicate_manifest_unit_metadata_cannot_override_the_lock(self):
        self.manifest["figures"]["b1"]["data"]["fields"]["v"]["unit"] = "K"
        self.write("figures/DATA_MANIFEST.json", self.manifest)
        self.assertEqual(figure_lock.verify_one(self.root, "b1", check_meta=False), [])
        self.assertTrue(any("单位元数据与锁不一致" in x for x in self.issues(
            [110., 120.], {"bundle": "b1", "field": "v"}, "K")))

    def test_manifest_semantic_role_drift_invalidates_the_source(self):
        self.manifest["figures"]["b1"]["fields"]["v"]["roles"] = ["coordinate"]
        self.write("figures/DATA_MANIFEST.json", self.manifest)
        self.assertTrue(any("来源锁失效" in x for x in self.issues(
            [110., 120.], {"bundle": "b1", "field": "v"})))

    def test_missing_and_unknown_locks_do_not_certify_a_bundle(self):
        path = self.root / "figures/b1.lock.json"
        lock = json.loads(path.read_text(encoding="utf-8"))
        for version in (1, 99):
            lock["schema_version"] = version
            self.write("figures/b1.lock.json", lock)
            with self.subTest(version=version):
                self.assertTrue(self.issues([110., 120.], {"bundle": "b1", "field": "v"}))
        path.unlink()
        self.assertTrue(self.issues([110., 120.], {"bundle": "b1", "field": "v"}))

    def test_derived_literal_requires_a_valid_locked_base(self):
        derive_views.derive(self.root, "slice", "slice", "b1:v", {"stop": 1})
        source = {"bundle": "derived/slice", "field": "value"}
        self.assertEqual(self.issues([110.], source), [])
        (self.root / "figures/b1.lock.json").unlink()
        self.assertTrue(self.issues([110.], source))

    def test_derived_certificate_covers_the_actual_file_being_read(self):
        derive_views.derive(self.root, "slice", "slice", "b1:v", {"stop": 1})
        path = self.root / "figures/derived_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["entries"]["slice"]["path"] = "figures/data/b1.npz"
        self.write("figures/derived_manifest.json", manifest)
        self.assertTrue(self.issues([110.], {"bundle": "derived/slice", "field": "value"}))


if __name__ == "__main__":
    unittest.main()
