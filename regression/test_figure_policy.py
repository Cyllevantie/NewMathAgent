# -*- coding: utf-8 -*-
"""Figure-level policy tests: chart mix, language rules, flow wiring.

These are the failure modes that per-figure checks missed in the 2026-10 run:

* a support set where almost every figure was a family of line profiles;
* a paper figure whose panels were all field maps;
* stale geometry duplicates left on disk after a model switch;
* a route tree whose Q3 branch had a "是" label but no incoming arrow.

The tests build tiny temporary workspaces; they do not read or rewrite the
current run's figures.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "skills" / "research-figures/data-figures" / "scripts"))
sys.path.insert(0, str(PROJECT / "skills" / "7Route-diagram" / "scripts"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import check_figure_mix  # noqa: E402
import check_roadmap_design  # noqa: E402
import figure_text_guard  # noqa: E402
import roadmap_style  # noqa: E402
import language_check  # noqa: E402
import render_specs  # noqa: E402
import studio  # noqa: E402


class _Workspace(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        (self.root / "figures" / "spec").mkdir(parents=True)
        (self.root / "figures" / "data").mkdir(parents=True)
        self._config()

    def _config(self, line_recipes=None):
        mix = {}
        if line_recipes is not None:
            mix["line_recipes"] = line_recipes
        (self.root / "config" / "visualization.json").write_text(json.dumps({
            "chart_mix": mix,
        }, ensure_ascii=False), encoding="utf-8")

    def _spec(self, fid, recipe, data="figures/data/x.npz"):
        (self.root / "figures" / "spec" / f"{fid}.json").write_text(json.dumps({
            "figure_id": fid,
            "data": {"path": data},
            "panels": [{"id": "a", "recipe": recipe,
                        "fields": ["x", "y", "z"]}],
        }, ensure_ascii=False), encoding="utf-8")

    def _manifest(self, ids, artifacts=True):
        figures = {fid: {"artifacts": [f"figures/{fid}.png"] if artifacts else []}
                   for fid in ids}
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps({"figures": figures}, ensure_ascii=False), encoding="utf-8")


class LanguageRuleTests(unittest.TestCase):
    def setUp(self):
        self.rules = language_check.load_rules(PROJECT)
        self.labels = {"flanders old brown", "tripel", "m4-ester"}

    def test_chinese_template_rejects_english_explanatory_labels(self):
        for text in ("held at source", "binding", "macro (n≥10)", "SD", "generic"):
            self.assertTrue(language_check.span_problems(text, "zh", self.rules, self.labels),
                            text)

    def test_chinese_template_allows_data_labels_and_technical_names(self):
        for text in ("Flanders old brown", "A_hops", "M4-ester", "DMS", "StyleFid",
                     "rank-Gaussian copula", "LOSO Jaccard"):
            self.assertEqual(language_check.span_problems(text, "zh", self.rules, self.labels),
                             [], text)

    def test_english_template_rejects_cjk(self):
        self.assertTrue(language_check.span_problems("含水量", "en", self.rules, self.labels))

    def test_equals_descriptions_are_rejected_in_both_languages(self):
        for text in ("迁移后 = 源值", "J = 0.5", "n=12,500", "λ=1",
                     "点位置=值", "p = 0.411"):
            problems = language_check.span_problems(text, "zh", self.rules, self.labels)
            self.assertTrue(any("等号" in p for p in problems), (text, problems))
        problems = language_check.span_problems("after = source", "en",
                                                self.rules, self.labels)
        self.assertTrue(any("等号" in p for p in problems), problems)

    def test_figure_text_guard_catches_equals(self):
        fig = plt.figure(figsize=(1.2, 0.9))
        fig.text(0.1, 0.1, "迁移后 = 源值")
        self.assertTrue(studio.figure_equals_texts(fig))
        plt.close(fig)

    def test_figure_text_guard_catches_whole_figure_titles(self):
        for make in (lambda f: f.suptitle("不同时刻含水率剖面"),
                     lambda f: f.text(0.01, 0.995, "不同时刻含水率剖面",
                                      ha="left", va="top", fontweight="bold")):
            fig = plt.figure(figsize=(2.0, 1.4))
            make(fig)
            problems = figure_text_guard.text_problems(fig, PROJECT)
            self.assertTrue(any("整图标题" in p for p in problems), problems)
            plt.close(fig)

    def test_figure_text_guard_catches_panel_letter_with_description(self):
        fig = plt.figure(figsize=(1.2, 0.9))
        fig.text(0.1, 0.1, "(a) 初始时刻")
        problems = figure_text_guard.text_problems(fig, PROJECT)
        self.assertTrue(any("a/b/c" in p for p in problems), problems)
        plt.close(fig)

    def test_figure_text_guard_catches_corner_panel_letter(self):
        fig, ax = plt.subplots(figsize=(1.2, 0.9))
        ax.text(-0.058, 1.012, "(a)", transform=ax.transAxes)
        problems = figure_text_guard.text_problems(fig, PROJECT)
        self.assertTrue(any("a/b/c" in p for p in problems), problems)
        plt.close(fig)

    def test_figure_text_guard_allows_uppercase_panel_letter(self):
        fig = plt.figure(figsize=(1.2, 0.9))
        text = fig.text(0.1, 0.96, "A", fontweight="bold")
        text._fma_panel_letter = True
        problems = figure_text_guard.text_problems(fig, PROJECT)
        self.assertFalse(any("整图标题" in p or "a/b/c" in p for p in problems), problems)
        plt.close(fig)

    def test_top_row_panel_letter_stays_inside_canvas(self):
        ctx = studio.context(PROJECT)
        fig = plt.figure(figsize=(160 / 25.4, 110 / 25.4))
        self.addCleanup(lambda: plt.close(fig))
        text = studio.add_panel_letter(
            fig, "A", (10, 80, 60, 30), width_mm=160, height_mm=110, ctx=ctx)
        fig.canvas.draw()
        bbox = text.get_window_extent(fig.canvas.get_renderer())
        self.assertLessEqual(bbox.y1, fig.bbox.y1 + 0.5)

    def test_panel_letter_is_sequential(self):
        self.assertEqual([studio.panel_letter("a", i) for i in range(5)],
                         ["A", "B", "C", "D", "E"])
        self.assertEqual(language_check.panel_letter_problem("A"), "")
        self.assertEqual(language_check.panel_letter_problem("(A)"), "")
        self.assertTrue(language_check.panel_letter_problem("(a)"))
        self.assertTrue(language_check.panel_letter_problem("A.", allow_uppercase=False))

    def test_middle_dot_separators_are_rejected_but_units_allowed(self):
        for text in ("是·达标", "1−|ρ| · k 15", "A · B",
                     "M4·alcohol", "M1·ester"):
            problems = language_check.span_problems(text, "zh", self.rules, self.labels)
            self.assertTrue(any("·" in p for p in problems), (text, problems))
        for text in ("kg·kg⁻¹", "N·m", "m·s⁻¹", "D / (kg·kg⁻¹)"):
            self.assertEqual(
                language_check.span_problems(text, "zh", self.rules, self.labels),
                [], text)

    def test_internal_filenames_are_rejected_in_figure_text(self):
        for text in ("1.csv 丰度矩阵", "3.xlsx 感官卡", "2026A 试算",
                     "figures/fig_q1.png", "result3.xlsx"):
            problems = language_check.span_problems(text, "zh", self.rules, self.labels)
            self.assertTrue(any("内部文件名" in p for p in problems), (text, problems))
        self.assertEqual(
            language_check.span_problems("csv 与 xlsx 是文件格式", "zh",
                                         self.rules, self.labels), [])

    def test_raw_data_labels_must_use_the_chinese_map(self):
        raw = {"Tripel", "DMS", "isopentyl_acetate", "alcohol"}
        mapping = {"Tripel": "三料", "DMS": "二甲基硫",
                   "isopentyl_acetate": "乙酸异戊酯", "alcohol": "酒精感"}
        for text in ("Tripel", "DMS", "isopentyl_acetate", "alcohol",
                     "StyleFid（Tripel 概率）"):
            problems = language_check.span_problems(
                text, "zh", self.rules, self.labels, raw, mapping)
            self.assertTrue(any("应显示为" in p for p in problems), (text, problems))
        for text in ("三料", "二甲基硫（DMS）", "乙酸异戊酯", "酒精感",
                     "StyleFid（三料概率）"):
            self.assertEqual(
                language_check.span_problems(
                    text, "zh", self.rules, self.labels, raw, mapping),
                [], text)

    def test_unit_products_with_cubic_and_prefixed_units_are_allowed(self):
        for text in ("W·m⁻²·K⁻¹", "mg·L⁻¹·h⁻¹", "mol·m⁻³·s⁻¹",
                     "kJ·kg⁻¹·K⁻¹"):
            self.assertEqual(
                language_check.span_problems(text, "zh", self.rules, self.labels),
                [], text)
        self.assertTrue(
            language_check.span_problems("m3·K", "zh", self.rules, self.labels))

    def test_label_map_allows_longer_parenthetical_traceability(self):
        raw = {"Brown", "alcohol", "Low/No alcohol", "Flanders old brown"}
        mapping = {"Brown": "棕色", "alcohol": "酒精感",
                   "Low/No alcohol": "低醇/无醇",
                   "Flanders old brown": "弗兰德老棕"}
        for text in ("低醇/无醇（Low/No alcohol）",
                     "弗兰德老棕（Flanders old brown）"):
            self.assertEqual(
                language_check.span_problems(text, "zh", self.rules,
                                             self.labels, raw, mapping),
                [], text)

    def test_internal_filename_immediately_after_cjk_is_rejected(self):
        for text in ("来源1.csv", "见figures/fig_q1.png",
                     "数据来自result3.xlsx"):
            problems = language_check.span_problems(
                text, "zh", self.rules, self.labels)
            self.assertTrue(any("内部文件名" in p for p in problems),
                            (text, problems))

    def test_script_guard_ignores_comments_and_tmp_previews(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "make.py"
            p.write_text(
                "# fig.suptitle('x'); bbox_inches='tight'; cmap='jet'\n"
                "fig.savefig('tmp/preview.png', bbox_inches='tight')\n",
                encoding="utf-8")
            self.assertEqual(figure_text_guard.script_problems(p), [])
            p.write_text(
                "fig.savefig('figures/out.pdf', bbox_inches='tight')\n",
                encoding="utf-8")
            self.assertTrue(figure_text_guard.script_problems(p))


class FigureMixTests(_Workspace):
    def test_duplicate_panel_ids_are_not_treated_as_full_coverage(self):
        (self.root / "figures" / "spec" / "dupids.json").write_text(json.dumps({
            "figure_id": "dupids",
            "data": {"path": "figures/data/q2_props.npz"},
            "panels": [
                {"id": "a", "recipe": "surface3d", "fields": ["x", "y", "z"]},
                {"id": "a", "recipe": "surface3d", "fields": ["x", "y", "z"]},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        self._manifest([])
        self.assertEqual(check_figure_mix.duplicate_ids(self.root), [])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("panel id 重复", " ".join(result["issues"]))

    def test_non_object_spec_fails_instead_of_crashing(self):
        (self.root / "figures" / "spec" / "bad.json").write_text(
            json.dumps([{"figure_id": "bad"}], ensure_ascii=False),
            encoding="utf-8")
        self._manifest([])
        self.assertEqual(check_figure_mix.duplicate_ids(self.root), [])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("spec 不是对象", " ".join(result["issues"]))

    def test_legacy_list_data_does_not_crash_the_detector(self):
        (self.root / "figures" / "spec" / "legacy.json").write_text(json.dumps({
            "figure_id": "legacy",
            "data": [{"path": "figures/data/legacy.npz"}],
            "panels": [{"id": "a", "recipe": "profiles", "fields": ["x"]}],
        }, ensure_ascii=False), encoding="utf-8")
        self._manifest([])
        try:
            duplicate_ids = check_figure_mix.duplicate_ids(self.root)
        except Exception as exc:          # noqa: BLE001
            self.fail(f"legacy data list crashed the detector: {exc}")
        self.assertEqual(duplicate_ids, [])

    def test_capitalized_time_and_radius_are_still_space_time(self):
        (self.root / "figures" / "spec" / "capital.json").write_text(json.dumps({
            "figure_id": "capital",
            "data": {"path": "figures/data/capital.npz"},
            "panels": [{"id": "a", "recipe": "surface3d",
                        "fields": ["Time", "Radius", "C"]}],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertTrue(any("时空场" in str(x) for x in result["issues"]),
                        result["issues"])

    def test_recipe_alias_is_normalized_before_budget_counting(self):
        # `trend-line` must count as a line panel, not slip past the budget.
        self._spec("alias", "trend-line", "figures/data/alias.npz")
        self._manifest(["alias"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["line_panels"], 1)

    def test_narrowed_line_recipes_does_not_readd_defaults(self):
        self._config(line_recipes=["profiles"])
        self._spec("roc", "roc_curve")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["line_panels"], 0)

    def test_surface3d_temperature_T_is_not_a_space_time_field(self):
        (self.root / "figures" / "spec" / "response.json").write_text(json.dumps({
            "figure_id": "response",
            "data": {"path": "figures/data/response.npz"},
            "panels": [{"id": "a", "recipe": "surface3d",
                        "fields": ["C", "T", "D"]}],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertFalse(any("时空场" in str(x) for x in result["issues"]),
                         result["issues"])

    def test_field_heatmap_and_annotated_heatmap_are_counted(self):
        self._spec("field", "field_heatmap")
        self._spec("matrix", "annotated_heatmap")
        self._manifest([])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["field_map_panels"], 1)
        self.assertEqual(result["heatmap_panels"], 1)
        self.assertEqual(result["annotated_heatmaps"], 1)

    def test_excluded_support_figures_still_count_in_the_visual_mix(self):
        self._spec("support", "field_contour")
        (self.root / "figures" / "manifest.json").write_text(json.dumps({
            "figures": {"support": {"included": False,
                                    "artifacts": ["figures/support.png"]}}
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["field_map_panels"], 1)
        self.assertIn("有 spec 的图不能 included=false",
                      " ".join(result["issues"]))

    def test_family_counts_are_reported_without_fixed_limits(self):
        for fid in ("f1", "f2"):
            self._spec(fid, "field_contour")
        for fid in ("d1", "d2"):
            self._spec(fid, "field_raincloud")
        self._manifest(["f1", "f2", "d1", "d2"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["field_map_panels"], 2)
        self.assertEqual(result["distribution_panels"], 2)
        self.assertFalse(any("预算" in item for item in result["advisories"]))

    def test_a_lingering_combined_geometry_figure_is_reported(self):
        for name in ("fig_geometry_shared.png", "fig_geometry_q4.png",
                     "fig_geometry_3d.png"):
            (self.root / "figures" / name).write_bytes(b"x")
        self._manifest(["fig_geometry_3d"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("旧几何图仍在", result["issues"][0])
        (self.root / "figures" / "fig_geometry_3d.png").unlink()
        self._manifest([])
        self.assertEqual(check_figure_mix.check(self.root)["status"], "PASS")

    def test_line_family_counts_panels_per_figure(self):
        for fid in ("a", "b", "c"):
            self._spec(fid, "profiles")
        self._manifest(["a", "b", "c"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["line_panels"], 3)

    def test_sensitivity_figures_are_counted(self):
        self._spec("s1", "sensitivity_dot")
        self._spec("s2", "sensitivity_dot")
        self._manifest([])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["sensitivity_figures"], 2)

    def test_multiple_sensitivity_panels_in_one_figure_are_allowed(self):
        (self.root / "figures" / "spec" / "s1.json").write_text(json.dumps({
            "figure_id": "s1",
            "data": {"path": "figures/data/x.npz"},
            "panels": [
                {"id": "a", "recipe": "sensitivity_dot", "fields": ["x"]},
                {"id": "b", "recipe": "sensitivity_dot", "fields": ["y"]},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        self._manifest([])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["sensitivity_figures"], 1)
        self.assertFalse(any("敏感性/龙卷风图" in x for x in result["issues"]),
                         result["issues"])

    def test_raincloud_counts_distribution_family(self):
        for fid in ("d1", "d2"):
            self._spec(fid, "paired_raincloud")
        self._manifest([])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["distribution_panels"], 2)

    def test_field_raincloud_is_not_a_line_panel(self):
        self._spec("q3_dryfront", "field_raincloud")
        self._manifest(["q3_dryfront"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["line_panels"], 0)

    def test_claim_first_counts_come_from_figure_map_even_if_spec_is_stale(self):
        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        (self.root / "reports" / "figure_map.json").write_text(json.dumps({
            "figures": [{
                "figure_id": "F1",
                "panels": [
                    {"panel_id": "a", "atlas": "D01", "fields": ["r", "t", "T"]},
                    {"panel_id": "b", "atlas": "D05", "fields": ["r", "T"]},
                    {"panel_id": "c", "atlas": "D18", "fields": ["C", "T", "D"]},
                ],
            }],
        }, ensure_ascii=False), encoding="utf-8")
        # Stale v2 spec still points at D04; the map is the claim-first authority.
        (self.root / "figures" / "spec" / "F1.json").write_text(json.dumps({
            "figure_id": "F1",
            "panels": [{"panel_id": "a", "atlas": "D04", "fields": ["xi"]}],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["mode"], "claim_first")
        self.assertEqual(result["atlas_types"], 3)
        self.assertEqual(result["line_panels"], 1)
        self.assertEqual(result["heatmap_panels"], 1)
        self.assertEqual(result["annotated_heatmaps"], 1)
        self.assertEqual(result["field_map_panels"], 1)
        self.assertFalse(any("折线面板只有 0" in x
                             for x in result["advisories"]),
                         result["advisories"])

    def _write_map(self, panels, fid="F1"):
        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        (self.root / "reports" / "figure_map.json").write_text(json.dumps({
            "figures": [{"figure_id": fid, "panels": panels}],
        }, ensure_ascii=False), encoding="utf-8")

    def test_claim_first_single_field_panel_is_not_an_all_field_figure(self):
        self._write_map([{"panel_id": "a", "atlas": "D25",
                          "fields": ["C", "T", "D"]}])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["field_map_panels"], 1)
        self.assertFalse(any("全是" in item for item in result["issues"]))

    def test_legacy_spec_with_recipe_and_atlas_stays_recipe_mode(self):
        (self.root / "figures" / "spec" / "F1.json").write_text(json.dumps({
            "figure_id": "F1",
            "panels": [{"panel_id": "a", "recipe": "profiles",
                        "atlas": "D05", "fields": ["t", "T"]}],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["mode"], "recipe")
        self.assertEqual(result["line_panels"], 1)

    def test_claim_first_map_ignores_stale_spec_visual_checks(self):
        self._write_map([{"panel_id": "a", "atlas": "D05", "fields": ["t"]}])
        (self.root / "figures" / "spec" / "F1.json").write_text(json.dumps({
            "figure_id": "F1",
            "panels": [
                {"panel_id": "a", "atlas": "D04", "fields": ["xi"]},
                {"panel_id": "b", "atlas": "D04", "fields": ["xi"]},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["line_panels"], 1)
        self.assertEqual(result["field_map_panels"], 0)

    def test_legacy_dot_interval_is_not_in_the_bar_bucket(self):
        for fid in ("a", "b"):
            self._spec(fid, "dot_interval")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["bar_panels"], 0)

    def test_custom_scene_is_not_an_unknown_atlas(self):
        self._write_map([
            {"panel_id": "a", "atlas": "custom:scene", "fields": ["r"]},
            {"panel_id": "b", "atlas": "D02", "fields": ["C"]},
        ])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_unknown_atlas_id_is_an_issue(self):
        self._write_map([{"panel_id": "a", "atlas": "D999",
                          "fields": ["t"]}])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("atlas 编号不在 taxonomy", " ".join(result["issues"]))

    def test_missing_atlas_taxonomy_is_reported(self):
        original = check_figure_mix._ATLAS_META
        check_figure_mix._ATLAS_META = {}
        try:
            self._write_map([{"panel_id": "a", "atlas": "D05",
                              "fields": ["t"]}])
            result = check_figure_mix.check(self.root)
        finally:
            check_figure_mix._ATLAS_META = original
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("atlas 编号不在 taxonomy", " ".join(result["issues"]))

    def test_claim_first_bar_bucket_excludes_dot_interval(self):
        self._write_map([
            {"panel_id": "a", "atlas": "D15", "fields": ["x"]},
            {"panel_id": "b", "atlas": "D14", "fields": ["x"]},
            {"panel_id": "c", "atlas": "D16", "fields": ["x"]},
            {"panel_id": "d", "atlas": "D17", "fields": ["x"]},
        ])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["bar_panels"], 1)

    def test_claim_first_scatter_and_annotated_line_are_not_misclassified(self):
        (self.root / "reports").mkdir(parents=True, exist_ok=True)
        (self.root / "reports" / "figure_map.json").write_text(json.dumps({
            "figures": [
                {"figure_id": "F1", "panels": [
                    {"panel_id": "a", "atlas": "D47", "fields": ["t"]}]},
                {"figure_id": "F2", "panels": [
                    {"panel_id": "a", "atlas": "D95", "fields": ["t"]}]},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["line_panels"], 1)
        self.assertEqual(result["annotated_heatmaps"], 0)

    def test_an_all_field_paper_figure_needs_a_distribution_or_comparison_panel(self):
        (self.root / "figures" / "spec" / "q3.json").write_text(json.dumps({
            "figure_id": "q3", "data": {"path": "figures/data/q3.npz"},
            "panels": [{"id": "a", "recipe": "field_contour", "fields": ["x", "y", "z"]},
                       {"id": "b", "recipe": "field_contour", "fields": ["x", "y", "z"]}],
        }, ensure_ascii=False), encoding="utf-8")
        self._manifest(["q3"])
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("全是场图", result["issues"][0])


class RecipeAliasRenderTests(unittest.TestCase):
    def test_documented_aliases_reach_the_renderer(self):
        self.assertEqual(studio._resolved_recipe_name({"recipe": "boxplot"}),
                         "distribution_box")
        self.assertEqual(studio._resolved_recipe_name({"recipe": "tuning-surface-3d"}),
                         "surface3d")
        self.assertEqual(studio._resolved_recipe_name({"recipe": "field-raincloud"}),
                         "field_raincloud")


class RoadmapDesignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures").mkdir()
        (self.root / "reports").mkdir()
        (self.root / "skills" / "7Route-diagram" / "scripts").mkdir(parents=True)

    def _script(self):
        names = ["q1h", "q1b2", "q1b3", "q2h", "q3h", "q4h", "d1", "d2", "d3", "c1"]
        body = chr(10).join(f'V("{n}", 0, 0, 1, 1, "", "")' for n in names)
        (self.root / "skills" / "7Route-diagram" / "scripts" / "flow1_roadmap.py").write_text(
            body, encoding="utf-8")

    def _drawio(self, ids):
        cells = "".join(
            f'<mxCell id="{i}" value="{i}" vertex="1"><mxGeometry x="0" y="0" width="1" height="1"/></mxCell>'
            for i in ids)
        (self.root / "figures" / "fig_roadmap.drawio").write_text(
            f'<mxfile><diagram><mxGraphModel><root><mxCell id="0"/>{cells}</root>'
            f'</mxGraphModel></diagram></mxfile>', encoding="utf-8")

    def test_reusing_the_reference_skeleton_is_rejected(self):
        self._script()
        self._drawio(["q1h", "q1b2", "q1b3", "q2h", "q3h", "q4h", "d1", "d2", "d3", "c1"])
        (self.root / "reports" / "ROADMAP_DESIGN.md").write_text("design", encoding="utf-8")
        issues = check_roadmap_design.check(self.root)
        self.assertTrue(any("参考实现的节点骨架" in x for x in issues), issues)

    def test_a_different_layout_passes_when_the_design_note_exists(self):
        self._script()
        self._drawio(["b1", "q1_head", "q2_head", "q3_head", "q4_head", "x1", "x2"])
        (self.root / "reports" / "ROADMAP_DESIGN.md").write_text("design", encoding="utf-8")
        self.assertEqual(check_roadmap_design.check(self.root), [])

    def test_a_missing_design_note_is_reported(self):
        self._script()
        self._drawio(["b1", "q1_head"])
        issues = check_roadmap_design.check(self.root)
        self.assertTrue(any("ROADMAP_DESIGN.md" in x for x in issues), issues)

    def test_english_explanation_and_red_diamond_are_rejected(self):
        self._script()
        cells = ('<mxCell id="d1" value="缺陷 binding" vertex="1" '
                 'style="rhombus;fillColor=#FFF7E6;strokeColor=#EF4444;">'
                 '<mxGeometry x="0" y="0" width="1" height="1"/></mxCell>')
        (self.root / "figures" / "fig_roadmap.drawio").write_text(
            f'<mxfile><diagram><mxGraphModel><root><mxCell id="0"/>{cells}</root>'
            f'</mxGraphModel></diagram></mxfile>', encoding="utf-8")
        (self.root / "reports" / "ROADMAP_DESIGN.md").write_text("design", encoding="utf-8")
        issues = check_roadmap_design.check(self.root)
        text = " ".join(issues)
        self.assertIn("红色描边", text)
        self.assertIn("binding", text)

    def _one_box(self, style: str):
        cells = (f'<mxCell id="b1" value="检验" vertex="1" style="{style}">'
                 '<mxGeometry x="0" y="0" width="1" height="1"/></mxCell>')
        (self.root / "figures" / "fig_roadmap.drawio").write_text(
            f'<mxfile><diagram><mxGraphModel><root><mxCell id="0"/>{cells}</root>'
            f'</mxGraphModel></diagram></mxfile>', encoding="utf-8")
        (self.root / "reports" / "ROADMAP_DESIGN.md").write_text("design", encoding="utf-8")

    def test_a_gray_labeled_box_is_rejected(self):
        self._script()
        self._one_box("rounded=1;fillColor=#EEF2F7;strokeColor=#64748B;")
        issues = check_roadmap_design.check(self.root)
        self.assertTrue(any("灰色填充" in x for x in issues), issues)

    def test_a_semantic_test_box_is_not_gray(self):
        self._script()
        self._one_box(roadmap_style.test_box())
        self.assertEqual(check_roadmap_design.check(self.root), [])


class FlowWiringTests(unittest.TestCase):
    SCRIPT = PROJECT / "skills" / "research-figures/diagrams" / "scripts" / "check_layout.py"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def _xml(self, *, start_edge=True, branch_edge=True, diamond_exits=2):
        cells = [
            '<mxCell id="a" value="开始" style="rounded=1;fillColor=#eee;" vertex="1">'
            '<mxGeometry x="120" y="20" width="80" height="24" as="geometry"/></mxCell>',
            '<mxCell id="b" value="处理" style="rounded=1;fillColor=#eee;" vertex="1">'
            '<mxGeometry x="120" y="100" width="100" height="32" as="geometry"/></mxCell>',
            '<mxCell id="c" value="校核" style="rounded=1;fillColor=#eee;" vertex="1">'
            '<mxGeometry x="120" y="180" width="100" height="24" as="geometry"/></mxCell>',
            '<mxCell id="d" value="判断？" style="rhombus;fillColor=#fff;" vertex="1">'
            '<mxGeometry x="120" y="240" width="100" height="44" as="geometry"/></mxCell>',
            '<mxCell id="r1" value="结果1" style="rounded=1;fillColor=#eee;" vertex="1">'
            '<mxGeometry x="80" y="320" width="80" height="24" as="geometry"/></mxCell>',
            '<mxCell id="r2" value="结果2" style="rounded=1;fillColor=#eee;" vertex="1">'
            '<mxGeometry x="180" y="320" width="80" height="24" as="geometry"/></mxCell>',
        ]
        edges = []
        if start_edge:
            edges.append('<mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
                         '<mxGeometry><mxPoint x="160" y="45" as="sourcePoint"/>'
                         '<mxPoint x="170" y="99" as="targetPoint"/></mxGeometry></mxCell>')
        edges.append('<mxCell id="e2" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
                     '<mxGeometry><mxPoint x="170" y="133" as="sourcePoint"/>'
                     '<mxPoint x="170" y="179" as="targetPoint"/></mxGeometry></mxCell>')
        if branch_edge:
            edges.append('<mxCell id="e3" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
                         '<mxGeometry><mxPoint x="170" y="205" as="sourcePoint"/>'
                         '<mxPoint x="170" y="239" as="targetPoint"/></mxGeometry></mxCell>')
        for k in range(diamond_exits):
            edges.append(f'<mxCell id="d{k}" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
                         f'<mxGeometry><mxPoint x="{120 + k * 100}" y="285" as="sourcePoint"/>'
                         f'<mxPoint x="{120 + k * 100}" y="319" as="targetPoint"/></mxGeometry></mxCell>')
        return ('<mxfile><diagram><mxGraphModel pageWidth="400" pageHeight="360"><root>'
                '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells + edges) +
                '</root></mxGraphModel></diagram></mxfile>')

    def _run(self, xml):
        p = self.root / "flow.drawio"
        p.write_text(xml, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-X", "utf8", str(self.SCRIPT), str(p), "--flow"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        return proc.returncode, proc.stdout + proc.stderr

    def test_a_complete_chain_passes(self):
        code, out = self._run(self._xml())
        self.assertEqual(code, 0, out)

    def test_english_start_and_result_labels_are_recognized(self):
        xml = (self._xml().replace('value="开始"', 'value="Start"')
               .replace('value="结果1"', 'value="Result 1"')
               .replace('value="结果2"', 'value="Result 2"'))
        code, out = self._run(xml)
        self.assertEqual(code, 0, out)

    def test_a_missing_start_arrow_is_reported(self):
        code, out = self._run(self._xml(start_edge=False))
        self.assertNotEqual(code, 0, out)
        self.assertIn("没有出口箭头", out)
        self.assertIn("没有入口箭头", out)

    def test_a_branch_without_an_incoming_arrow_is_reported(self):
        code, out = self._run(self._xml(branch_edge=False))
        self.assertNotEqual(code, 0, out)
        self.assertIn("d: 支链/节点没有入口箭头", out)

    def test_a_diamond_with_one_exit_is_reported(self):
        code, out = self._run(self._xml(diamond_exits=1))
        self.assertNotEqual(code, 0, out)
        self.assertIn("判断菱形只有 1 个出口", out)

    def _bus_xml(self, bus_y=112):
        """Four input cards inside a dashed band, joined by one horizontal bus."""
        cells = [
            '<mxCell id="fr" value="" style="rounded=1;dashed=1;fillColor=none;" vertex="1">'
            '<mxGeometry x="10" y="55" width="380" height="95" as="geometry"/></mxCell>',
        ]
        for k, x in enumerate((30, 120, 210, 300)):
            cells.append(f'<mxCell id="c{k}" value="卡{k}" style="rounded=0;fillColor=#eef;" vertex="1">'
                         f'<mxGeometry x="{x}" y="70" width="70" height="30" as="geometry"/></mxCell>')
        edges = ['<mxCell id="bus" style="edgeStyle=orthogonalEdgeStyle;endArrow=none;" edge="1">'
                 f'<mxGeometry><mxPoint x="65" y="{bus_y}" as="sourcePoint"/>'
                 f'<mxPoint x="335" y="{bus_y}" as="targetPoint"/></mxGeometry></mxCell>']
        for k, xc in enumerate((65, 155, 245, 335)):
            edges.append(f'<mxCell id="t{k}" style="edgeStyle=orthogonalEdgeStyle;endArrow=none;" edge="1">'
                         f'<mxGeometry><mxPoint x="{xc}" y="101" as="sourcePoint"/>'
                         f'<mxPoint x="{xc}" y="{bus_y - 1}" as="targetPoint"/></mxGeometry></mxCell>')
        return ('<mxfile><diagram><mxGraphModel pageWidth="400" pageHeight="360"><root>'
                '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells + edges) +
                '</root></mxGraphModel></diagram></mxfile>')

    def test_an_input_bus_flush_with_the_cards_is_reported(self):
        code, out = self._run(self._bus_xml(bus_y=102))
        self.assertNotEqual(code, 0, out)
        self.assertIn("输入母线离卡片底边", out)

    def test_a_brace_with_visible_taps_passes(self):
        code, out = self._run(self._bus_xml(bus_y=112))
        self.assertEqual(code, 0, out)

    def test_crossing_a_dashed_container_is_not_a_failure(self):
        """The dashed frame is a grouping edge, not a wall (⑦ used to split
        arrows at it and open white gaps in the border — both looked broken)."""
        xml = ('<mxfile><diagram><mxGraphModel pageWidth="400" pageHeight="360"><root>'
               '<mxCell id="0"/><mxCell id="1" parent="0"/>'
               '<mxCell id="fr" value="" style="rounded=1;dashed=1;fillColor=none;" vertex="1">'
               '<mxGeometry x="60" y="100" width="200" height="100" as="geometry"/></mxCell>'
               '<mxCell id="start" value="开始" style="rounded=1;fillColor=#eee;" vertex="1">'
               '<mxGeometry x="120" y="20" width="80" height="24" as="geometry"/></mxCell>'
               '<mxCell id="inner" value="模型" style="rounded=1;fillColor=#eee;" vertex="1">'
               '<mxGeometry x="110" y="140" width="100" height="30" as="geometry"/></mxCell>'
               '<mxCell id="res" value="结果" style="rounded=1;fillColor=#eee;" vertex="1">'
               '<mxGeometry x="120" y="260" width="80" height="24" as="geometry"/></mxCell>'
               '<mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
               '<mxGeometry><mxPoint x="160" y="44" as="sourcePoint"/>'
               '<mxPoint x="160" y="139" as="targetPoint"/></mxGeometry></mxCell>'
               '<mxCell id="e2" style="edgeStyle=orthogonalEdgeStyle;" edge="1">'
               '<mxGeometry><mxPoint x="160" y="170" as="sourcePoint"/>'
               '<mxPoint x="160" y="259" as="targetPoint"/></mxGeometry></mxCell>'
               '</root></mxGraphModel></diagram></mxfile>')
        code, out = self._run(xml)
        self.assertEqual(code, 0, out)


class FieldRaincloudSmokeTests(unittest.TestCase):
    def test_field_raincloud_renders_time_groups(self):
        ctx = studio.context(PROJECT)
        x = np.linspace(0, 2, 21)
        t = np.linspace(0, 60, 61)
        z = 2.5 * np.exp(-t[:, None] / 20) + 0.02 * x[None, :]
        fig, ax = plt.subplots(figsize=(5, 3))
        with studio.style(ctx):
            studio.field_raincloud(ax, x, t, z, ctx, group_by="time",
                                   groups=[0, 20, 40, 60],
                                   xlabel="C / (kg/kg)", reference=0.15)
        out = Path(tempfile.mkdtemp()) / "raincloud.png"
        fig.savefig(out, dpi=100)
        plt.close(fig)
        self.assertTrue(out.is_file() and out.stat().st_size > 1000)

    def test_constant_groups_do_not_crash_the_kde(self):
        ctx = studio.context(PROJECT)
        fig, ax = plt.subplots(figsize=(4, 2.5))
        with studio.style(ctx):
            studio.raincloud_groups(ax, {"a": np.full(10, 2.5), "b": np.arange(10)},
                                    ctx, xlabel="C")
        plt.close(fig)

    def test_the_declarative_dispatch_routes_sampled_bars(self):
        ctx = studio.context(PROJECT)
        x = np.linspace(0, 50, 51)
        y = np.exp(-x / 20)
        panel = {
            "id": "a", "recipe": "sampled_bars",
            "fields": ["t", "M"],
            "field_mapping": {"x": "t", "series": ["M"],
                              "series_labels": ["M_s"]},
            "options": {"times": [0, 10, 50], "xlabel": "时间 / h"},
        }
        fig, ax = plt.subplots(figsize=(4, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, {"t": x, "M": y}, ctx)
        self.assertEqual(len([p for p in ax.patches if p.get_height() > 0]), 3)
        plt.close(fig)

    def test_sampled_bars_forwards_the_gradient_switch(self):
        """`sampled_bars` 收了 gradient 参数就必须传给 grouped_bars。"""
        ctx = studio.context(PROJECT)
        calls = {}
        original = studio.grouped_bars

        def probe(ax, cats, series, ctx_, **kw):
            calls.update(kw)
            return original(ax, cats, series, ctx_, **kw)

        studio.grouped_bars = probe
        self.addCleanup(lambda: setattr(studio, "grouped_bars", original))
        x = np.linspace(0, 50, 51)
        fig, ax = plt.subplots(figsize=(4, 3))
        with studio.style(ctx):
            studio.sampled_bars(ax, x, {"M": np.exp(-x / 20)}, ctx,
                                times=[0, 25, 50], gradient=False)
        self.assertIs(calls.get("gradient"), False)
        plt.close(fig)

    def test_split_raincloud_draws_the_two_halves_on_opposite_sides(self):
        ctx = studio.context(PROJECT)
        fig, ax = plt.subplots(figsize=(5, 3))
        calls = []
        original = ax.fill_between

        def probe(x, y1, y2, **kw):
            calls.append((float(np.min(y1)), float(np.max(y2))))
            return original(x, y1, y2, **kw)

        ax.fill_between = probe
        with studio.style(ctx):
            studio.split_raincloud(
                ax, {"w": (np.linspace(1, 2, 50), np.linspace(3, 4, 50))},
                ctx, labels=("A", "B"), legend=False)
        self.assertEqual(len(calls), 2, calls)
        # one half must sit above the category line (0), the other below it
        self.assertTrue(any(lo == 0.0 and hi > 0 for lo, hi in calls), calls)
        self.assertTrue(any(lo < 0 and hi == 0.0 for lo, hi in calls), calls)
        plt.close(fig)

    def test_annotated_heatmap_downsamples_and_writes_numbers(self):
        ctx = studio.context(PROJECT)
        rows = np.linspace(0, 2, 40)
        cols = np.linspace(28, 50, 30)
        mat = np.add.outer(rows, cols * 0.01)
        panel = {
            "id": "a", "recipe": "annotated_heatmap",
            "fields": ["C", "T", "D"],
            "field_mapping": {"rows": "C", "columns": "T", "values": "D"},
            "options": {"max_rows": 6, "max_cols": 5},
        }
        fig, ax = plt.subplots(figsize=(5, 4))
        with studio.style(ctx):
            studio._render_panel(ax, panel, {"C": rows, "T": cols, "D": mat}, ctx)
        # 6x5 cells each get a numeric annotation
        self.assertGreaterEqual(len(ax.texts), 30)
        plt.close(fig)

    def test_field_split_raincloud_renders_time_windows(self):
        ctx = studio.context(PROJECT)
        x = np.linspace(0, 2, 21)
        t = np.linspace(0, 3, 61)
        z = 28 + 8 * (t[:, None] / 3) ** 1.5 + 2 * (x[None, :] / 2) ** 2
        panel = {
            "id": "a", "recipe": "field_split_raincloud",
            "fields": ["r", "t", "T"],
            "field_mapping": {"x": "r", "y": "t", "z": "T"},
            "options": {"n_windows": 4, "xlabel": "T / °C",
                        "band_labels": ["中心区", "表面区"]},
        }
        fig, ax = plt.subplots(figsize=(5, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, {"r": x, "t": t, "T": z}, ctx)
        self.assertEqual(len(ax.get_yticks()), 4)
        plt.close(fig)

    def test_declarative_dot_interval_forwards_global_interval_scope(self):
        ctx = studio.context(PROJECT)
        panel = {
            "id": "a", "recipe": "dot_interval",
            "fields": ["labels", "values", "low", "high"],
            "field_mapping": {"labels": "labels", "values": "values",
                              "low": "low", "high": "high"},
            "options": {"interval_scope": "global",
                        "interval_note": "统一 ±0.5 h"},
        }
        bundle = {"labels": np.array(["A", "B", "C"]),
                  "values": np.array([1.0, 2.0, 3.0]),
                  "low": np.array([0.5, 1.5, 2.5]),
                  "high": np.array([1.5, 2.5, 3.5])}
        fig, ax = plt.subplots(figsize=(4, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, bundle, ctx)
        self.assertIn("统一 ±0.5 h", [t.get_text() for t in ax.texts])
        plt.close(fig)

    def test_dot_interval_highlight_threshold_colors_outliers(self):
        ctx = studio.context(PROJECT)
        panel = {
            "id": "a", "recipe": "dot_interval",
            "fields": ["labels", "values"],
            "field_mapping": {"labels": "labels", "values": "values"},
            "options": {"reference": 0.0, "sort": False,
                        "highlight_threshold": 5.0},
        }
        bundle = {"labels": np.array(["inside", "above", "below"]),
                  "values": np.array([1.0, 7.0, -6.0])}
        fig, ax = plt.subplots(figsize=(4, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, bundle, ctx)
        colors = [tuple(c.get_facecolor()[0][:3]) for c in ax.collections]
        self.assertNotEqual(colors[0], colors[1])
        self.assertEqual(colors[1], colors[2])
        plt.close(fig)

    def test_dot_interval_highlight_threshold_uses_reference(self):
        ctx = studio.context(PROJECT)
        panel = {
            "id": "a", "recipe": "dot_interval",
            "fields": ["labels", "values"],
            "field_mapping": {"labels": "labels", "values": "values"},
            "options": {"reference": 1.0, "sort": False,
                        "highlight_threshold": 0.05},
        }
        bundle = {"labels": np.array(["a", "b", "c"]),
                  "values": np.array([0.97, 1.03, 1.06])}
        fig, ax = plt.subplots(figsize=(4, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, bundle, ctx)
        colors = [tuple(c.get_facecolor()[0][:3]) for c in ax.collections]
        self.assertEqual(colors[0], colors[1])
        self.assertNotEqual(colors[1], colors[2])
        plt.close(fig)

    def test_the_declarative_dispatch_routes_field_raincloud(self):
        ctx = studio.context(PROJECT)
        x = np.linspace(0, 2, 21)
        t = np.linspace(0, 60, 61)
        z = 2.5 * np.exp(-t[:, None] / 20) + 0.02 * x[None, :]
        panel = {
            "id": "a", "recipe": "field_raincloud",
            "fields": ["x", "t", "z"],
            "field_mapping": {"x": "x", "y": "t", "z": "z"},
            "options": {"group_by": "time", "times": [0, 20, 40, 60],
                        "xlabel": "C", "level": 0.15},
        }
        fig, ax = plt.subplots(figsize=(5, 3))
        with studio.style(ctx):
            studio._render_panel(ax, panel, {"x": x, "t": t, "z": z}, ctx)
        self.assertEqual(len(ax.get_yticks()), 4)
        plt.close(fig)


class PanelRuleConsistencyTests(unittest.TestCase):
    """Server prompt and checkers must agree on panel letters and dashed containers."""

    def test_server_prompt_teaches_uppercase_panel_letters(self):
        text = (PROJECT / "lib/web/server.py").read_text(encoding="utf-8")
        self.assertNotIn("(a) 短描述", text)
        self.assertIn("A/B/C…", text)
        self.assertIn("figure_text_guard", text)

    def test_roadmap_checks_allow_crossing_the_dashed_container(self):
        layout = (PROJECT / "skills/research-figures/diagrams/scripts/check_layout.py").read_text(encoding="utf-8")
        self.assertNotIn("连线穿过容器虚线框", layout)
        ref = (PROJECT / "skills/7Route-diagram/references/route-diagram.md").read_text(encoding="utf-8")
        self.assertIn("容器虚线边允许", ref)
        self.assertIn("大括号", ref)


class VendoredFigureCopyTests(unittest.TestCase):
    def test_vendored_checker_is_a_thin_wrapper(self):
        path = (PROJECT / "skills/research-figures/atlas/atlas_runtime"
                / "check_figure_mix.py")
        text = path.read_text(encoding="utf-8")
        self.assertIn("data-figures", text)
        for needle in ("max_line_panels", "line_budget", "预算参考"):
            self.assertNotIn(needle, text)

    def test_vendored_server_copy_is_removed(self):
        path = (PROJECT / "skills/research-figures/atlas/atlas_lib/web"
                / "server.py")
        self.assertFalse(path.exists(),
                         "vendored 旧驱动副本不应留在 atlas_lib/web")

    def test_vendored_claude_launcher_and_ui_are_removed(self):
        web = PROJECT / "skills/research-figures/atlas/atlas_lib/web"
        self.assertFalse((web / "claude_bin.py").exists(),
                         "ZCode-only 项目不应打包 Claude CLI 查找器")
        static = (web / "static/index.html").read_text(encoding="utf-8").lower()
        for stale in ("claude code", "claude cli", "webdriver_claude",
                      "anthropic_base_url", "anthropic_auth_token"):
            self.assertNotIn(stale, static, stale)

    def test_atlas_charts_prefers_the_project_config(self):
        path = (PROJECT / "skills/research-figures/atlas/atlas_lib"
                / "visualization/charts.py")
        text = path.read_text(encoding="utf-8")
        self.assertIn("_PROJECT_CONFIG", text)
        self.assertIn("_ATLAS_CONFIG", text)

    def test_visualization_configs_have_no_recipe_budget_keys(self):
        old = ("max_line_panels", "min_line_panels", "max_field_panels",
               "max_field_maps", "max_heatmaps", "min_annotated_heatmaps",
               "max_distribution_panels", "max_bar_panels",
               "max_sensitivity_figures", "subfamily_balance_share")
        for rel in ("config/visualization.json",
                    "skills/research-figures/atlas/config/visualization.json"):
            data = json.loads((PROJECT / rel).read_text(encoding="utf-8"))
            chart_mix = data["chart_mix"]
            self.assertNotIn("line_budget", chart_mix)
            self.assertIn("recipe_groups", chart_mix)
            for key in old:
                self.assertNotIn(key, chart_mix["recipe_groups"])


if __name__ == "__main__":
    unittest.main()
