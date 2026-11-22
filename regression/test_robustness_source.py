"""Robustness scalar sources require preauthorization and real execution evidence."""
from __future__ import annotations

import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills/research-figures"
for directory in (PROJECT, PROJECT / "lib/web", SKILL, SKILL / "director",
                  SKILL / "data-figures/scripts"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import studio
import check_data_freeze
from director import custom_panels, render_panels
from lib.result_contract.execution import execute
from lib.visualization.evidence import sha, write_json
from lib.visualization.provenance import certify_empirical_reference, check_literals
from lib.visualization.robustness_source import declaration_issues


PRODUCER = '''import argparse, json
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--fit'); p.add_argument('--parameters'); p.add_argument('--out')
a = p.parse_args()
rows = json.loads(Path(a.fit).read_text())
params = json.loads(Path(a.parameters).read_text())
effect = sum(float(row['value']) for row in rows) / len(rows) * params['alpha']
Path(a.out).write_text(json.dumps({'effect': effect}))
'''

EVALUATOR = '''import argparse, json, math
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--evaluation'); p.add_argument('--result')
a = p.parse_args()
rows = json.loads(Path(a.evaluation).read_text())
value = json.loads(Path(a.result).read_text())['effect']
passed = bool(rows) and math.isfinite(value) and all(abs(value-float(row['expected'])) < 1e-12 for row in rows)
print(json.dumps({'checks': [{'id': 'analytic', 'passed': passed, 'evidence': str(value) + ' against supplied analytic cases'}]}))
'''


class RobustnessSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="robustness_source_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        for name in ("visualization.json", "figure_contract.json"):
            shutil.copy2(PROJECT / "config" / name, self.root / "config" / name)
        self.source = {"source_type": "robustness", "output_id": "ROB1", "field": "effect"}
        self.claim = {
            "claim_id": "R1", "claim_type": "contrast", "importance": "supporting",
            "evidence_shape": "groups", "statement": "扰动参数改变后指标与基线不同。",
            "falsifier": "指标不变。",
            "evidence_refs": [{"bundle": "baseline", "structure": "groups",
                               "fields": {"group": "group", "value": "value"}}],
            "robustness": {"schema_version": 1, "outputs": [{
                "id": "ROB1", "source": "results/robust.json",
                "registry": "results/robust-registry.json",
                "fields": {"effect": {"pointer": "/effect", "metric_id": "effect", "unit": "h"}},
            }]},
        }
        self.put("data/fit.json", [{"case_id": "A", "batch": "d1", "value": 1},
                                   {"case_id": "B", "batch": "d1", "value": 3}])
        self.put("data/evaluate.json", [{"case_id": "X", "batch": "d2", "expected": 4}])
        studio.save_claims(self.root, [self.claim])
        studio.save_data(self.root, "baseline", {"group": np.array(["A", "B"]),
                                                "value": np.array([1., 2.])},
                         claims=["R1"], sources=["reports/CLAIMS.json", "data/fit.json"],
                         structures=[{"kind": "groups", "group": "group", "value": "value"}],
                         statistics={"unit": "scenario"},
                         field_roles={"group": ["group"], "value": ["value"]},
                         units={"group": "1", "value": "h"})
        self.text("code/robust-producer.py", PRODUCER)
        self.text("code/robust-evaluator.py", EVALUATOR)
        self.put("code/robust-params.json", {"alpha": 2})
        self.put("results/robust-validation-spec.json", {
            "schema_version": 1, "kind": "custom", "script": "code/robust-evaluator.py",
            "inputs": ["data/fit.json", "data/evaluate.json", "reports/CLAIMS.json", "results/robust.json"],
            "checks_required": ["analytic"]})
        self.spec = {
            "schema_version": 1, "problem_id": "fixture", "run_id": "robust-label",
            "inputs": ["data/fit.json", "data/evaluate.json", "reports/CLAIMS.json"],
            "scripts": ["code/robust-producer.py"],
            "metrics": [{"id": "effect", "label": "Effect", "unit": "h", "scenario": "perturbed",
                         "source": "results/robust.json", "pointer": "/effect", "precision": 3}],
            "experiment": {"schema_version": 1, "importance": "strong",
                "parameters": "code/robust-params.json", "time_mode": "static",
                "producer": ["code/robust-producer.py", "--fit", "{partition:fit}",
                             "--parameters", "{parameters}", "--out", "{metric:effect}"],
                "validation_spec": "results/robust-validation-spec.json",
                "partitions": {
                    "fit": {"source": "data/fit.json", "role": "fit", "case_column": "case_id"},
                    "evaluation": {"source": "data/evaluate.json", "role": "evaluate", "case_column": "case_id"}},
                "evaluator": {"partition": "evaluation", "argv": ["--evaluation", "{partition:evaluation}",
                                                                   "--result", "{metric:effect}"]},
                "experimental_unit": "case_id", "resampling_unit": "batch", "source_kind": "fitted"},
        }
        self.put("results/robust-metric-spec.json", self.spec)
        with patch.dict(os.environ, {"FMA_STAGE": "robustness", "FMA_WORKFLOW_RUN_ID": "fixture-chain"}):
            self.registry = execute(self.root, "results/robust-metric-spec.json",
                                    registry_path="results/robust-registry.json")
        self.outputs = {"schema_version": 1, "outputs": [{
            "id": "ROB1", "kind": "new_result", "claim_id": "R1", "source": "results/robust.json",
            "registry": "results/robust-registry.json", "fields": ["effect"]}]}
        self.evidence = {"schema_version": 1, "measurements": [{
            "claim_id": "R1", "output_id": "ROB1", "field": "effect", "value": 4.0,
            "source": "results/robust.json", "execution_id": self.registry["execution"]["execution_id"]}]}
        self.put("reports/ROBUSTNESS_OUTPUTS.json", self.outputs)
        self.put("reports/ROBUSTNESS_EVIDENCE.json", self.evidence)
        self.freeze()

    def text(self, relative, text):
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def put(self, relative, value):
        write_json(self.root / relative, value)

    def freeze(self):
        self.put("figures/DATA_FREEZE.json", {
            "schema_version": 1, "owner": "6Robustness", "claims": ["R1"],
            "source_hash": {relative: sha(self.root / relative) for relative in
                            ("reports/CLAIMS.json", "figures/data/baseline.npz")},
            "robustness_outputs": {relative: sha(self.root / relative) for relative in
                                   ("reports/ROBUSTNESS_OUTPUTS.json", "results/robust.json",
                                    "results/robust-registry.json")},
            "robustness_evidence": {"reports/ROBUSTNESS_EVIDENCE.json": sha(self.root / "reports/ROBUSTNESS_EVIDENCE.json")},
        })

    def certify(self):
        return certify_empirical_reference(self.root, self.source)

    def literal(self, value=4.0):
        return {"literal": value, "literal_kind": "empirical", "unit": "h", "source": self.source}

    def test_actual_execution_scalar_is_certified(self):
        self.assertEqual(self.certify(), (4.0, "h"))
        self.assertTrue(check_data_freeze.check(self.root)["ok"])
        self.assertEqual(check_literals({"effect": self.literal()}, {"effect": "empirical"}, root=self.root), [])

    def test_real_result_binds_and_renders_custom_panel(self):
        mapping = {"categories": {"literal": ["Effect"]}, "values": [self.literal()]}
        data = custom_panels.bind_custom("custom:ablation", mapping, {}, root=self.root)
        self.assertEqual(data["values"], [4.0])
        fig = plt.figure(figsize=(160 / 25.4, 90 / 25.4))
        self.addCleanup(plt.close, fig)
        render_panels.render_bound(fig, [{"panel_id": "a", "atlas": "custom:ablation",
            "bundle": "baseline", "field_map": mapping, "rect_mm": [20, 15, 120, 60],
            "options": {"xlabel": "Effect / h"}}],
            root=self.root, project_root=PROJECT, width_mm=160, height_mm=90)
        target = self.root / "figures/robust-preview.png"
        fig.savefig(target, dpi=120)
        self.assertGreater(target.stat().st_size, 1000)

    def test_manual_json_is_not_implicitly_authenticated(self):
        with self.assertRaises(ValueError):
            certify_empirical_reference(self.root, {"artifact": "results/robust.json", "pointer": "/effect"})
        self.assertTrue(check_literals({"effect": self.literal(9)}, {"effect": "empirical"}, root=self.root))

    def test_fresh_freeze_does_not_hide_output_mutation(self):
        self.put("results/robust.json", {"effect": 99})
        self.evidence["measurements"][0]["value"] = 99
        self.put("reports/ROBUSTNESS_EVIDENCE.json", self.evidence)
        self.freeze()
        with self.assertRaisesRegex(ValueError, "执行证据"):
            self.certify()

    def test_handwritten_owner_or_missing_runner_does_not_authenticate(self):
        self.put("results/robust-registry.json", {"owner": "6Robustness", "spec": "results/robust-metric-spec.json"})
        self.freeze()
        with self.assertRaisesRegex(ValueError, "执行证据"):
            self.certify()

    def test_foreign_stage_execution_is_rejected(self):
        with patch.dict(os.environ, {"FMA_STAGE": "drawio"}):
            execute(self.root, "results/robust-metric-spec.json", registry_path="results/robust-registry.json")
        self.freeze()
        with self.assertRaisesRegex(ValueError, "robustness 阶段"):
            self.certify()

    def test_current_claim_file_cannot_grant_post_lock_authorization(self):
        claims = json.loads((self.root / "reports/CLAIMS.json").read_text(encoding="utf-8"))
        claims["claims"][0]["robustness"]["outputs"][0]["fields"]["effect"]["unit"] = "K"
        self.put("reports/CLAIMS.json", claims)
        self.freeze()
        with self.assertRaises(ValueError):
            self.certify()

    def test_primary_and_unknown_declarations_are_not_saved(self):
        for patch_value in ({"importance": "primary"}, {"robustness": {"schema_version": 2, "outputs": []}}):
            claim = copy.deepcopy(self.claim)
            claim.update(patch_value)
            self.assertTrue(declaration_issues(claim))
            with self.assertRaises(ValueError):
                studio.save_claims(self.root, [claim])

    def test_unregistered_output_and_field_are_rejected(self):
        for changes in ({"output_id": "UNDECLARED"}, {"field": "other"}, {"artifact": "results/robust.json"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                certify_empirical_reference(self.root, {**self.source, **changes})

    def test_measurement_must_bind_actual_execution_and_value(self):
        self.evidence["measurements"][0]["execution_id"] = "self-reported"
        self.put("reports/ROBUSTNESS_EVIDENCE.json", self.evidence)
        self.freeze()
        with self.assertRaisesRegex(ValueError, "measurement"):
            self.certify()

    def test_registry_metric_metadata_cannot_override_executed_spec(self):
        self.registry["metrics"]["effect"]["unit"] = "K"
        self.put("results/robust-registry.json", self.registry)
        self.freeze()
        with self.assertRaisesRegex(ValueError, "结果登记"):
            self.certify()

    def test_changed_parameters_and_evaluator_invalidate_execution(self):
        self.put("code/robust-params.json", {"alpha": 9})
        self.freeze()
        with self.assertRaisesRegex(ValueError, "执行证据"):
            self.certify()
        self.put("code/robust-params.json", {"alpha": 2})
        self.text("code/robust-evaluator.py", EVALUATOR + "\n# changed\n")
        self.freeze()
        with self.assertRaisesRegex(ValueError, "执行证据"):
            self.certify()

    def test_failed_validation_cannot_be_authenticated_by_refreezing(self):
        self.registry["execution"]["validation"]["checks"][0]["passed"] = False
        self.put("results/robust-registry.json", self.registry)
        self.freeze()
        with self.assertRaisesRegex(ValueError, "执行证据"):
            self.certify()

    def test_missing_stage_four_lock_rejects_otherwise_matching_evidence(self):
        (self.root / "figures/baseline.lock.json").unlink()
        with self.assertRaisesRegex(ValueError, "预授权"):
            self.certify()

    def test_freeze_hash_and_optional_section_scope(self):
        freeze = json.loads((self.root / "figures/DATA_FREEZE.json").read_text(encoding="utf-8"))
        freeze.pop("robustness_outputs")
        freeze.pop("robustness_evidence")
        self.put("figures/DATA_FREEZE.json", freeze)
        self.assertTrue(check_data_freeze.check(self.root)["ok"])
        with self.assertRaises(ValueError):
            self.certify()
        self.put("reports/figure_map.json", {"figures": [{"panels": [{"source": self.source}]}]})
        self.assertFalse(check_data_freeze.check(self.root)["ok"])

    def test_invalid_authored_array_is_not_a_scalar_metric(self):
        self.put("results/robust.json", {"effect": [4.0]})
        self.freeze()
        with self.assertRaises((ValueError, TypeError)):
            self.certify()


if __name__ == "__main__":
    unittest.main()
