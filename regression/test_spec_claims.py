# -*- coding: utf-8 -*-
"""④ 出 spec 时的图 claim/statistics 自检。

这些缺陷都曾绕过 ⑤（它只审结果层）并在 ⑧ 才暴露：
* 同一 claim 混用两个 p 值口径；
* 多面板 spec 的 unit 只写了一个粒度；
* “第 1 名”没有说明是 π 名次还是交付 AggRank；
* spec/brief/lock 三处 claim 不一致。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills" / "research-figures/data-figures" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_spec_claims as C  # noqa: E402


class SpecClaimTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "figures" / "spec").mkdir(parents=True)

    def _spec(self, fid="fig_a", *, claim="A 与 B 的差为 0.42。",
              stats=None, panels=None, lock=None):
        panels = panels if panels is not None else [
            {"id": "a", "claim": "A 随 B 上升。", "fields": ["x", "y"]}
        ]
        spec = {
            "figure_id": fid,
            "claim": claim,
            "statistics": stats or {
                "test": {"kind": "none", "p_values": False},
                "unit": "每个点是一个样本",
                "interval": {"kind": "none", "method": "不适用"},
                "paired": False,
            },
            "panels": panels,
        }
        (self.root / "figures" / "spec" / f"{fid}.json").write_text(
            json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        # The lock is optional; create it only when the test asks for it.
        if lock is not None:
            (self.root / "figures" / f"{fid}.lock.json").write_text(
                json.dumps({"claim": lock}, ensure_ascii=False), encoding="utf-8")
        return spec

    def _check(self):
        return C.check(self.root)

    def test_valid_spec_passes(self):
        self._spec()
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_mixed_p_values_fail(self):
        self._spec(
            claim="缺失共 73 细胞；χ² p=0.411。",
            stats={"test": {"kind": "chi2", "name": "卡方 p=0.344",
                            "p_values": True},
                   "unit": "每个点是一个样本"},
        )
        result = self._check()
        self.assertIn("不在 statistics", " ".join(result["issues"]))

    def test_p_less_than_is_checked_against_registered_p(self):
        self._spec(
            claim="两组差异显著（p<0.001）。",
            stats={"test": {"kind": "t", "name": "p=0.0004", "p_values": True},
                   "unit": "每个点是一个样本"})
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_uppercase_p_and_p_value_spelling_are_checked(self):
        self._spec(
            claim="差异显著（P=0.03）。",
            stats={"test": {"kind": "t", "name": "p=0.02", "p_values": True},
                   "unit": "每个点是一个样本"})
        result = self._check()
        self.assertIn("不在 statistics", " ".join(result["issues"]))

    def test_panel_claim_p_value_is_checked(self):
        self._spec(
            claim="面板见下。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "每个点是一个样本"},
            panels=[{"id": "a", "claim": "两组差异 p=0.03。", "fields": ["x"]}])
        result = self._check()
        self.assertIn("没有登记", " ".join(result["issues"]))

    def test_exact_claim_cannot_be_supported_by_a_bound_only(self):
        self._spec(
            claim="差异显著（p=0.03）。",
            stats={"test": {"kind": "t", "name": "p<0.05", "p_values": True},
                   "unit": "每个点是一个样本"})
        result = self._check()
        self.assertIn("不在 statistics", " ".join(result["issues"]))

    def test_structured_statistics_p_value_is_registered(self):
        self._spec(
            claim="差异显著（p=0.03）。",
            stats={"test": {"kind": "t", "p_value": 0.03},
                   "unit": "每个点是一个样本"})
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_two_p_values_in_one_claim_fail(self):
        self._spec(
            claim="226 单列口径 p=0.411；73 细胞口径 p=0.344。",
            stats={"test": {"kind": "chi2", "name": "卡方 p=0.344",
                            "p_values": True},
                   "unit": "每个点是一个样本"},
        )
        result = self._check()
        self.assertIn("2 个不同 p 值", " ".join(result["issues"]))

    def test_multi_panel_single_granularity_needs_panel_units(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "每根条是列级比例"},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("只写了一个粒度", " ".join(result["issues"]))

    def test_multi_panel_per_column_phrase_needs_panel_units(self):
        self._spec(
            claim="左图细胞级、右图每列一个化合物。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "每列是一个化合物"},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "每列删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("只写了一个粒度", " ".join(result["issues"]))

    def test_panel_units_resolves_multi_panel_units(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "见 panel_units",
                   "panel_units": {"a": "细胞级", "b": "列级"}},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_panel_units_missing_a_panel_fails(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "见 panel_units",
                   "panel_units": {"a": "细胞级"}},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("panel_units 缺面板", " ".join(result["issues"]))

    def test_panel_units_with_unknown_panel_fails(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "见 panel_units",
                   "panel_units": {"a": "细胞级", "b": "列级", "c": "多余"}},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("未知面板", " ".join(result["issues"]))

    def test_empty_panel_unit_fails(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "见 panel_units",
                   "panel_units": {"a": "", "b": "列级"}},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("panel_units[a] 为空", " ".join(result["issues"]))

    def test_unit_pointing_to_missing_panel_units_fails(self):
        self._spec(
            claim="左图细胞级、右图列级。",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "见 panel_units"},
            panels=[
                {"id": "a", "claim": "细胞级 LOD 率。", "fields": ["x"]},
                {"id": "b", "claim": "列级删失率。", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("panel_units 不存在", " ".join(result["issues"]))

    def test_rank_without_scope_fails(self):
        self._spec(
            claim="分层 bootstrap 下每维第 1 名通常稳定。",
            panels=[{"id": "a", "claim": "第 1 名普遍最高。",
                     "fields": ["ranks", "pi_rank_1"], "options": {"xlabel": "名次"}}],
        )
        result = self._check()
        self.assertIn("π 名次", " ".join(result["issues"]))

    def test_english_scope_needs_panel_units(self):
        self._spec(
            claim="Left cell-level, right column-level.",
            stats={"test": {"kind": "none", "p_values": False},
                   "unit": "per cell"},
            panels=[
                {"id": "a", "claim": "cell-level LOD", "fields": ["x"]},
                {"id": "b", "claim": "column-level missing", "fields": ["y"]},
            ],
        )
        result = self._check()
        self.assertIn("只写了一个粒度", " ".join(result["issues"]))

    def test_generic_ranking_does_not_require_pi_scope(self):
        self._spec(
            claim="化合物按效应量排名前 10。",
            panels=[{"id": "a", "claim": "前 10 化合物。", "fields": ["effect"]}])
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_panel_title_can_qualify_a_rank_claim(self):
        self._spec(
            claim="第 1 名通常稳定。",
            panels=[{"id": "a", "claim": "第 1 名通常稳定。",
                     "title": "π 名次", "fields": ["pi_rank_1"]}])
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_rank_with_pi_scope_passes(self):
        self._spec(
            claim="名次按 π 降序；第 1 名通常稳定。",
            panels=[{"id": "a", "claim": "按 π 名次的第 1 名最高。",
                     "fields": ["ranks", "pi_rank_1"],
                     "options": {"xlabel": "π 名次"}}],
        )
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_lock_claim_mismatch_fails(self):
        self._spec(lock="另一个 claim")
        result = self._check()
        self.assertIn("lock.json", " ".join(result["issues"]))

    def test_empty_unit_fails(self):
        self._spec(stats={"test": {"kind": "none", "p_values": False}, "unit": ""})
        result = self._check()
        self.assertIn("unit 为空", " ".join(result["issues"]))

    def test_empty_panels_fail(self):
        self._spec(claim="x", panels=[])
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("没有 panel", " ".join(result["issues"]))

    def test_missing_panel_id_fails(self):
        self._spec(claim="x", panels=[{"claim": "a", "fields": ["x"]}])
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("panel id 不能为空", " ".join(result["issues"]))

    def test_duplicate_panel_ids_fail(self):
        self._spec(claim="x", panels=[
            {"id": "a", "claim": "a", "fields": ["x"]},
            {"id": "a", "claim": "b", "fields": ["y"]},
        ])
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("panel id 重复", " ".join(result["issues"]))

    def test_no_specs_fails(self):
        result = self._check()
        self.assertIn("没有 spec", " ".join(result["issues"]))

    def test_non_object_spec_fails_instead_of_crashing(self):
        (self.root / "figures" / "spec" / "fig_bad.json").write_text(
            json.dumps([{"figure_id": "fig_bad"}], ensure_ascii=False),
            encoding="utf-8")
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("不是对象", " ".join(result["issues"]))

    def test_statistics_must_be_an_object(self):
        self._spec(claim="x", stats=[1])
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("statistics 必须是对象", " ".join(result["issues"]))

    def test_panels_must_be_an_array(self):
        self._spec(claim="x", panels={"a": {"id": "a"}})
        result = self._check()
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("panels 必须是数组", " ".join(result["issues"]))


if __name__ == "__main__":
    unittest.main()
