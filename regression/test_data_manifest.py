# -*- coding: utf-8 -*-
"""④ 交事实与结构、⑦ 选视觉编码：DATA_MANIFEST v2 契约的回归。

三件容易回退的事：
  · ④ 只写 bundle/manifest/lock/CLAIMS，不写 spec/draft，也不交视觉键；
  · manifest 的 claims/structures/fields.roles 是数据契约，改了就是数据问题（交 ⑤）；
  · figure_lock v2 认的是 claims/structures/fields，不是 panels/supported_encodings。
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    import matplotlib
    matplotlib.use("Agg")
    import studio
    import figure_lock
    import check_spec_claims
except ImportError as exc:                       # pragma: no cover
    studio = None
    IMPORT_ERROR = str(exc)
else:
    IMPORT_ERROR = ""


def _kinds(issues):
    return [i["kind"] for i in issues]


def _claim(claim_id="Q3.1", claim_type="threshold_event", shape="series"):
    return {
        "claim_id": claim_id,
        "statement": "含水率场在 5 h 内推进到中心。",
        "claim_type": claim_type,
        "evidence_shape": shape,
        "section": "Q3",
        "importance": "primary",
        "evidence_refs": [{"bundle": "q3_demo", "structure": "grid",
                           "fields": {"x": "r", "y": "t", "z": "C"}}],
        "falsifier": "若 5 h 时中心含水率仍高于 0.15，则 claim 不成立。",
    }


@unittest.skipIf(studio is None, f"scientific stack missing: {IMPORT_ERROR}")
class DataManifestV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        for name in ("visualization.json", "figure_contract.json"):
            shutil.copy2(PROJECT / "config" / name, self.root / "config" / name)
        (self.root / "results").mkdir()
        (self.root / "results/q3.json").write_text('{"ok": true}', encoding="utf-8")
        self.r = np.linspace(0, 1, 12)
        self.t = np.linspace(0, 5, 8)
        self.C = np.exp(-np.outer(self.t, self.r))
        studio.save_claims(self.root, [_claim()])
        self._save()

    def _save(self, **overrides):
        kwargs = dict(
            claims=["Q3.1"],
            sources=["results/q3.json"],
            structures=[{"kind": "grid", "x": "r", "y": "t", "value": "C"}],
            statistics={"unit": "确定性模拟"},
            field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "C": ["value"]},
            units={"r": "cm", "t": "h", "C": "kg/kg"},
        )
        kwargs.update(overrides)
        return studio.save_data(
            self.root, "q3_demo", {"r": self.r, "t": self.t, "C": self.C}, **kwargs)

    def _manifest(self):
        return json.loads((self.root / "figures/DATA_MANIFEST.json")
                          .read_text(encoding="utf-8"))

    def _lock(self):
        return json.loads((self.root / "figures/q3_demo.lock.json")
                          .read_text(encoding="utf-8"))

    def test_coding_stage_writes_facts_not_a_spec(self):
        self.assertTrue((self.root / "figures/data/q3_demo.npz").is_file())
        self.assertTrue((self.root / "figures/DATA_MANIFEST.json").is_file())
        self.assertTrue((self.root / "figures/q3_demo.lock.json").is_file())
        self.assertFalse((self.root / "figures/spec/q3_demo.json").exists(),
                         "④ 又写了 spec —— 视觉编码应归 ⑦")
        self.assertFalse((self.root / "reports/figure_drafts/q3_demo.json").exists())
        self.assertEqual(self._lock()["schema_version"], 2)
        self.assertEqual(figure_lock.verify(self.root), [])

    def test_manifest_carries_claims_structures_and_field_roles(self):
        manifest = self._manifest()
        self.assertEqual(manifest["schema_version"], 2)
        entry = manifest["figures"]["q3_demo"]
        self.assertEqual(set(entry), {
            "figure_id", "question", "claims", "caption", "statistics",
            "data", "fields", "structures", "sources"})
        self.assertEqual(entry["claims"], ["Q3.1"])
        self.assertEqual(entry["fields"]["C"]["roles"], ["value"])
        self.assertEqual(entry["structures"][0]["kind"], "grid")
        for forbidden in ("panels", "recipe", "supported_encodings",
                          "layout", "width_mm", "height_mm", "render",
                          "field_mapping", "encoding_options"):
            self.assertNotIn(forbidden, entry)

    def test_lock_records_claims_structures_and_roles(self):
        lock = self._lock()
        self.assertEqual(lock["claims"], ["Q3.1"])
        self.assertEqual(lock["structures"][0]["kind"], "grid")
        self.assertEqual(lock["fields"]["C"]["roles"], ["value"])
        self.assertNotIn("panels", lock)
        self.assertEqual(lock["claim_numbers"], ["5"])

    def test_visual_keys_are_rejected(self):
        with self.assertRaises(ValueError) as caught:
            self._save(structures=[{"kind": "grid", "x": "r", "y": "t",
                                    "value": "C", "recipe": "field_contour"}])
        self.assertIn("视觉键", str(caught.exception))

    def test_structure_must_reference_existing_fields(self):
        with self.assertRaises(ValueError) as caught:
            self._save(structures=[{"kind": "grid", "x": "nope",
                                    "y": "t", "value": "C"}])
        self.assertIn("nope", str(caught.exception))

    def test_every_field_needs_a_role(self):
        with self.assertRaises(ValueError) as caught:
            self._save(field_roles={"r": ["x"], "t": ["y"]})
        self.assertIn("roles", str(caught.exception))

    def test_old_panel_contract_is_retired(self):
        with self.assertRaises(TypeError):
            studio.save_data(
                self.root, "old", {"x": np.arange(3)},
                claim="旧 claim。", sources=[], panels=[])

    def test_manifest_claim_edit_is_a_data_issue(self):
        path = self.root / "figures/DATA_MANIFEST.json"
        manifest = self._manifest()
        manifest["figures"]["q3_demo"]["claims"] = ["Q3.2"]
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        issues = figure_lock.verify(self.root)
        self.assertIn("data", _kinds(issues),
                      "manifest 的 claims 是数据事实；应交给 ⑤，不是让 ⑦ 重画")
        self.assertTrue(any("claims/structures/fields" in i["message"]
                            for i in issues))

    def test_structure_edit_is_a_data_issue(self):
        manifest = self._manifest()
        manifest["figures"]["q3_demo"]["structures"][0]["kind"] = "series"
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        issues = figure_lock.verify(self.root)
        self.assertIn("data", _kinds(issues))

    def test_bundle_edit_without_relocking_is_a_data_issue(self):
        path = self.root / "figures/data/q3_demo.npz"
        np.savez_compressed(path, r=self.r, t=self.t, C=self.C * 0 + 1)
        issues = figure_lock.verify(self.root)
        self.assertIn("data", _kinds(issues))
        self.assertTrue(any("sha256" in i["message"] for i in issues))

    def test_source_edit_without_relocking_is_a_data_issue(self):
        (self.root / "results/q3.json").write_text('{"ok": false}', encoding="utf-8")
        issues = figure_lock.verify(self.root)
        self.assertIn("data", _kinds(issues))
        self.assertTrue(any("source" in i["message"] for i in issues))

    def test_check_spec_claims_accepts_a_v2_manifest(self):
        result = check_spec_claims.check(self.root, stage="code")
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_structure_channel_must_match_field_role_at_save(self):
        with self.assertRaises(ValueError) as caught:
            self._save(field_roles={"r": ["y", "time"], "t": ["y", "time"],
                                    "C": ["value"]})
        self.assertIn("structures[0].x", str(caught.exception))

    def test_claim_evidence_refs_must_be_registered_at_save(self):
        with self.assertRaises(ValueError) as caught:
            self._save(claims=["Q3.2"])
        self.assertIn("Q3.1", str(caught.exception))

    def test_manifest_check_catches_unregistered_claim_reference(self):
        self._save()
        manifest = self._manifest()
        manifest["figures"]["q3_demo"]["claims"] = []
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = check_spec_claims.check(self.root, stage="code")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("没登记", " ".join(result["issues"]))

    def test_manifest_check_catches_structure_role_mismatch(self):
        self._save()
        manifest = self._manifest()
        manifest["figures"]["q3_demo"]["fields"]["r"]["roles"] = ["y", "time"]
        (self.root / "figures/DATA_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = check_spec_claims.check(self.root, stage="code")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("structures[0].x", " ".join(result["issues"]))

    def test_manifest_check_catches_unknown_claim_structure(self):
        self._save()
        claims = json.loads((self.root / "reports/CLAIMS.json")
                            .read_text(encoding="utf-8"))
        claims["claims"][0]["evidence_refs"][0]["structure"] = "series"
        (self.root / "reports/CLAIMS.json").write_text(
            json.dumps(claims, ensure_ascii=False), encoding="utf-8")
        result = check_spec_claims.check(self.root, stage="code")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("structures 里不存在", " ".join(result["issues"]))

    def test_claim_type_must_be_in_the_contract(self):
        with self.assertRaises(ValueError) as caught:
            studio.save_claims(self.root, [_claim("Q9.9", claim_type="comparison")])
        self.assertIn("claim_type", str(caught.exception))

    def test_claim_needs_a_falsifier(self):
        bad = _claim("Q9.9")
        bad.pop("falsifier")
        with self.assertRaises(ValueError) as caught:
            studio.save_claims(self.root, [bad])
        self.assertIn("falsifier", str(caught.exception))

    def test_save_claims_merges_by_id(self):
        studio.save_claims(self.root, [_claim("Q3.2", claim_type="trend",
                                              shape="series")])
        doc = json.loads((self.root / "reports/CLAIMS.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual({c["claim_id"] for c in doc["claims"]}, {"Q3.1", "Q3.2"})

    def test_coding_skill_points_to_the_evidence_derivation_pack(self):
        skill = (PROJECT / "skills/4Coding-and-computation/SKILL.md").read_text(
            encoding="utf-8")
        self.assertIn("references/evidence-derivation.md", skill)
        pack = (PROJECT / "skills/4Coding-and-computation/references/"
                "evidence-derivation.md").read_text(encoding="utf-8")
        for token in ("grid", "series", "response_surface", "groups",
                      "structures", "field_roles"):
            self.assertIn(token, pack)

    def test_profile_panel_supports_logx_and_markevery(self):
        import matplotlib.pyplot as plt
        ctx = studio.context(self.root)
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        studio.profile_panel(
            ax, [1, 2, 3], {"a": [1, 2, 3]}, ctx,
            markers=True, markevery=2, logx=True, direct=False)
        self.assertEqual(ax.get_xscale(), "log")
        self.assertEqual(ax.lines[0].get_markevery(), 2)

    def test_lock_sources_include_the_manifest(self):
        rels = studio.lock_sources(self.root, "q3_demo")
        self.assertIn("figures/DATA_MANIFEST.json", rels)
        self.assertIn("figures/data/q3_demo.npz", rels)


class AuthorityBoundaryTests(unittest.TestCase):
    """⑦ 只作图：数据充分性由 ⑤/⑥ 判，不把“缺数据”做成 ⑦ 的交回。"""

    def test_drawio_skill_says_data_sufficiency_is_not_its_call(self):
        text = (PROJECT / "skills/7Route-diagram/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("数据充分性", text)
        self.assertIn("不写 `reports/HANDBACK_REQUEST.md`", text)
        self.assertIn("⑤ 结果可信度审计 / ⑥ 稳健性", text)

    def test_audit_and_robustness_own_the_data_sufficiency_check(self):
        for rel in ("skills/5Result-credibility-audit/SKILL.md",
                    "skills/6Robustness/SKILL.md"):
            p = PROJECT / rel
            parts = [p.read_text(encoding="utf-8")]
            refs_dir = p.parent / "references"
            if refs_dir.is_dir():
                parts.extend(
                    rf.read_text(encoding="utf-8") for rf in sorted(refs_dir.glob("*.md"))
                )
            text = "\n".join(parts)
            self.assertIn("DATA_MANIFEST", text)
            self.assertTrue("数据充分性" in text or "字段/网格" in text,
                            f"{rel} 没有写数据充分性检查")

    def test_coding_skill_does_not_assign_visual_encoding(self):
        skill_dir = PROJECT / "skills/4Coding-and-computation"
        text = "\n".join(
            [(skill_dir / "SKILL.md").read_text(encoding="utf-8")]
            + [p.read_text(encoding="utf-8") for p in sorted((skill_dir / "references").glob("*.md"))]
        )
        self.assertIn("视觉编码由 ⑦ 决定", text)
        for forbidden in ("panels", "recipe", "supported_encodings", "layout",
                          "width_mm", "height_mm", "render", "field_mapping"):
            self.assertIn(forbidden, text, "禁写清单要逐项列出来")


if __name__ == "__main__":
    unittest.main()
