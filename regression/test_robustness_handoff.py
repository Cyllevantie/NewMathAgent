"""⑥ completes its data checks before ⑦ receives either fresh or resumed work."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib.visualization import trial
from lib.visualization.evidence import sha, write_json
from lib.web import check_robustness_handoff as H

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import derive_views as D


class RobustnessHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "workspace"
        trial.prepare_workspace(self.root)

    def read(self, relative):
        return json.loads((self.root / relative).read_text(encoding="utf-8"))

    def update_freeze(self, **changes):
        data = self.read(H.FREEZE_REL)
        data.update(changes)
        write_json(self.root / H.FREEZE_REL, data)

    def freeze_files(self, *paths):
        data = self.read(H.FREEZE_REL)
        data.setdefault("derived_contract", {}).update({relative: sha(self.root / relative)
                                                      for relative in paths})
        write_json(self.root / H.FREEZE_REL, data)

    def test_complete_current_handoff_passes_without_a_figure_map(self):
        self.assertFalse((self.root / "reports/figure_map.json").exists())
        result = H.check(self.root)
        self.assertEqual(result["status"], "PASS", result)
        self.assertIsNone(H.floor(self.root))

    def test_workspace_without_figure_setup_keeps_its_legacy_scope(self):
        root = Path(self.temp.name) / "legacy"
        root.mkdir()
        self.assertEqual(H.check(root)["status"], "NOT_APPLICABLE")
        self.assertIsNone(H.floor(root))

    def test_missing_freeze_blocks_the_handoff(self):
        (self.root / H.FREEZE_REL).unlink()
        result = H.floor(self.root)
        self.assertEqual(result["target"], "robustness")
        self.assertIn("缺失", result["issues"][0]["evidence"])

    def test_a_field_changed_between_stages_is_rejected(self):
        import numpy as np
        path = self.root / "figures/data/response.npz"
        with np.load(path) as data:
            changed = {key: data[key].copy() for key in data.files}
        changed["response"][0] += 100
        np.savez(path, **changed)
        self.assertFalse(H.check(self.root)["ok"])

    def test_refreezing_changed_base_data_does_not_replace_its_stage_four_lock(self):
        import numpy as np
        path = self.root / "figures/data/response.npz"
        with np.load(path) as data:
            changed = {key: data[key].copy() for key in data.files}
        changed["response"][0] += 100
        np.savez(path, **changed)
        data = self.read(H.FREEZE_REL)
        data["source_hash"]["figures/data/response.npz"] = sha(path)
        self.update_freeze(source_hash=data["source_hash"])
        self.assertFalse(H.check(self.root)["ok"])

    def test_hash_guard_does_not_rerun_derived_or_scalar_certification(self):
        with patch.object(H, "_derived_checker") as derived, patch.object(H, "certify") as scalar:
            self.assertTrue(H.check(self.root, full=False)["ok"])
        derived.assert_not_called()
        scalar.assert_not_called()

    def test_matching_hashes_do_not_hide_an_omitted_manifest(self):
        data = self.read(H.FREEZE_REL)
        data["source_hash"].pop(H.MANIFEST)
        self.update_freeze(source_hash=data["source_hash"])
        self.assertFalse(H.check(self.root)["ok"])
        self.assertIn(H.MANIFEST, " ".join(H.check(self.root)["issues"]))

    def test_new_registered_bundle_cannot_escape_the_freeze_inventory(self):
        manifest = self.read(H.MANIFEST)
        manifest["figures"]["extra"] = manifest["figures"]["response"]
        write_json(self.root / H.MANIFEST, manifest)
        data = self.read(H.FREEZE_REL)
        data["source_hash"][H.MANIFEST] = sha(self.root / H.MANIFEST)
        self.update_freeze(source_hash=data["source_hash"])
        result = H.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("extra" in item for item in result["issues"]), result)

    def test_claim_ids_are_compared_to_the_actual_claims_document(self):
        self.update_freeze(claims=["invented"])
        self.assertFalse(H.check(self.root)["ok"])

    def test_freeze_owner_and_version_cannot_be_self_omitted(self):
        for key, value in (("owner", "7Route-diagram"), ("schema_version", True),
                           ("schema_version", 2)):
            with self.subTest(key=key, value=value):
                before = self.read(H.FREEZE_REL)
                self.update_freeze(**{key: value})
                self.assertFalse(H.check(self.root)["ok"])
                write_json(self.root / H.FREEZE_REL, before)

    def test_valid_derived_evidence_is_checked_and_accepted_at_stage_six(self):
        entry = D.derive(self.root, "absolute", "abs", "response:response", {})
        self.freeze_files(H.DERIVED, entry["path"])
        self.assertTrue(H.check(self.root)["ok"], H.check(self.root))

    def test_derived_results_must_be_in_the_existing_freeze(self):
        entry = D.derive(self.root, "absolute", "abs", "response:response", {})
        write_json(self.root / H.OUTPUTS, {"schema_version": 1, "outputs": [
            {"id": "derived-six", "kind": "derived", "source": entry["path"], "fields": ["value"]}]})
        self.assertFalse(H.check(self.root)["ok"])

    def test_signing_a_bad_derived_array_cannot_replace_recomputation(self):
        import numpy as np
        entry = D.derive(self.root, "absolute", "abs", "response:response", {})
        path = self.root / entry["path"]
        np.savez(path, value=np.array([900., 950.]))
        self.freeze_files(H.DERIVED, entry["path"])
        result = H.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any(row["id"] == "derived_data" and row["status"] == "FAIL"
                            for row in result["checks"]), result)

    def test_claim_drawability_runs_at_the_handoff(self):
        with patch.object(H, "check_sufficiency", return_value={"issues": ["missing grid"]}) as checker:
            result = H.check(self.root)
        checker.assert_called_once()
        self.assertFalse(result["ok"])

    def test_checker_crash_is_unverified_instead_of_empty_success(self):
        with patch.object(H, "check_sufficiency", side_effect=RuntimeError("unavailable")):
            result = H.check(self.root)
        self.assertEqual(result["status"], "UNVERIFIED")

    def own_derived(self):
        entry = D.derive(self.root, "six", "abs", "response:response", {})
        write_json(self.root / H.OUTPUTS, {"schema_version": 1, "outputs": [
            {"id": "derived-six", "kind": "derived", "source": entry["path"], "fields": ["value"]}]})
        return entry

    def test_mechanical_writer_signs_exact_stage_six_entries(self):
        self.own_derived()
        self.assertTrue(H.write_freeze(self.root)["ok"])
        freeze = self.read(H.FREEZE_REL)
        self.assertEqual(set(freeze["derived_entries"]), {"six"})
        self.assertFalse(any(H.DERIVED in (freeze.get(section) or {}) for section in H.SECTIONS))

    def test_stage_seven_can_append_an_independent_visual_view(self):
        self.own_derived()
        H.write_freeze(self.root)
        D.derive(self.root, "seven", "offset", "response:response", {"offset": 2})
        self.assertTrue(H.check(self.root)["ok"], H.check(self.root))

    def test_stage_seven_bad_unowned_view_does_not_reopen_stage_six(self):
        import numpy as np
        self.own_derived()
        H.write_freeze(self.root)
        entry = D.derive(self.root, "seven", "offset", "response:response", {"offset": 2})
        np.savez(self.root / entry["path"], value=np.array([900., 950.]))
        self.assertTrue(H.check(self.root)["ok"], H.check(self.root))

    def test_stage_six_definition_changes_are_rejected_by_the_hash_guard(self):
        self.own_derived()
        H.write_freeze(self.root)
        manifest = self.read(H.DERIVED)
        manifest["entries"]["six"]["params"]["unrecorded_change"] = 1
        write_json(self.root / H.DERIVED, manifest)
        self.assertFalse(H.check(self.root, full=False)["ok"])

    def test_presentation_citation_flag_does_not_change_a_frozen_derivation(self):
        self.own_derived()
        H.write_freeze(self.root)
        manifest = self.read(H.DERIVED)
        manifest["entries"]["six"]["cited"] = True
        write_json(self.root / H.DERIVED, manifest)
        self.assertTrue(H.check(self.root)["ok"])

    def test_legacy_whole_manifest_freeze_keeps_its_original_scope(self):
        entry = D.derive(self.root, "six", "abs", "response:response", {})
        self.freeze_files(H.DERIVED, entry["path"])
        self.assertTrue(H.check(self.root)["ok"])
        D.derive(self.root, "seven", "offset", "response:response", {"offset": 2})
        self.assertFalse(H.check(self.root)["ok"])

    def test_writer_migrates_a_valid_whole_manifest_without_losing_its_entries(self):
        entry = D.derive(self.root, "six", "abs", "response:response", {})
        self.freeze_files(H.DERIVED, entry["path"])
        H.write_freeze(self.root)
        self.assertEqual(set(self.read(H.FREEZE_REL)["derived_entries"]), {"six"})
        D.derive(self.root, "seven", "offset", "response:response", {"offset": 2})
        self.assertTrue(H.check(self.root)["ok"])

    def test_writer_refuses_drifted_upstream_inputs_without_resigning_them(self):
        path = self.root / H.FREEZE_REL
        before, mtime = path.read_bytes(), path.stat().st_mtime_ns
        write_json(self.root / "results/trial_inputs.json", {"changed": True})
        with self.assertRaises(ValueError):
            H.write_freeze(self.root)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(path.stat().st_mtime_ns, mtime)

    def test_failed_final_validation_restores_the_existing_freeze(self):
        before = (self.root / H.FREEZE_REL).read_bytes()
        with patch.object(H, "check_sufficiency", return_value={"issues": ["missing grid"]}):
            with self.assertRaises(ValueError):
                H.write_freeze(self.root)
        self.assertEqual((self.root / H.FREEZE_REL).read_bytes(), before)

    def test_stage_seven_cannot_call_the_freeze_writer(self):
        with patch.dict(os.environ, {"FMA_STAGE": "drawio"}):
            with self.assertRaisesRegex(ValueError, "只能由⑥"):
                H.write_freeze(self.root)


class RobustnessScalarHandoffTests(unittest.TestCase):
    def setUp(self):
        from regression import test_robustness_source as sources
        self.fixture = sources.RobustnessSourceTests("test_actual_execution_scalar_is_certified")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.complete_freeze()

    def complete_freeze(self):
        self.fixture.freeze()
        freeze = json.loads((self.root / H.FREEZE_REL).read_text(encoding="utf-8"))
        for relative in (H.MANIFEST, "figures/baseline.lock.json", "data/fit.json"):
            freeze["source_hash"][relative] = sha(self.root / relative)
        write_json(self.root / H.FREEZE_REL, freeze)

    def test_certifies_predeclared_scalar_before_any_figure_references_it(self):
        self.assertFalse((self.root / "reports/figure_map.json").exists())
        result = H.check(self.root)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["counts"]["robustness_fields"], 1)

    def test_measurement_mismatch_is_caught_before_stage_seven(self):
        self.fixture.evidence["measurements"][0]["value"] = 999
        self.fixture.put(H.EVIDENCE, self.fixture.evidence)
        self.complete_freeze()
        result = H.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("measurement" in item for item in result["issues"]), result)

    def test_refreezing_changed_output_cannot_refresh_the_execute_receipt(self):
        self.fixture.put("results/robust.json", {"effect": 999})
        self.complete_freeze()
        result = H.check(self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any(row["id"] == "robustness_sources" and row["status"] != "PASS"
                            for row in result["checks"]), result)


if __name__ == "__main__":
    unittest.main()
