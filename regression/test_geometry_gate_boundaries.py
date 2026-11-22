"""Geometry applicability, report parsing and complementary-view boundaries."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills" / "7Route-diagram" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_figure_plan as F  # noqa: E402
import check_geometry_decisions as G  # noqa: E402

HEADER = ("id", "类型", "模型", "问题", "视图", "回答什么", "与谁互补",
          "不画会怎样", "比例", "claim", "决策")


def row(**changes) -> dict:
    values = {"id": "fig_geometry_case", "类型": "geometry", "模型": "M1",
              "问题": "Q1", "视图": "二维横截面", "回答什么": "局部径向关系",
              "与谁互补": "独立二维关系，无需整体视图", "不画会怎样": "无法定位边界",
              "比例": "按比例", "claim": "Q1.1", "决策": "draw"}
    values.update(changes)
    return values


class GeometryGateBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "reports").mkdir()
        (self.root / "figures").mkdir()

    def write_json(self, relative: str, value) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def write_table(self, rows, *, prefix="", suffix="") -> None:
        table = ["| " + " | ".join(HEADER) + " |",
                 "|" + "---|" * len(HEADER)]
        table += ["| " + " | ".join(str(value.get(key) or "") for key in HEADER)
                  + " |" for value in rows]
        text = prefix + "## 几何/机理图决策\n\n" + "\n".join(table) + suffix
        (self.root / G.DECISION_REPORT).write_text(text, encoding="utf-8")

    def write_artifacts(self, fid="fig_geometry_case") -> None:
        (self.root / G.FIGURE_PLAN).write_text(
            "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            f"| {fid} | schematic | Q1.1 | body | 模型建立 | 160×80 | true | — | 解释对象 |\n",
            encoding="utf-8")
        artifact = f"figures/{fid}.pdf"
        (self.root / artifact).write_bytes(b"%PDF-1.4\n%%EOF")
        self.write_json(G.MANIFEST, {"figures": {
            fid: {"artifacts": [artifact], "included": True}}})
        self.write_json(G.QA_REPORT, {"parts": {
            G._qa_part(fid): {"report": {"ok": True}}}})

    def issues(self) -> set[str]:
        return {item["code"] for item in G.check(self.root)["issues"]}

    def test_only_target_table_is_read(self):
        self.write_table([row()],
                         prefix="# 生成报告\n\n| id | 决策 |\n| --- | --- |\n| unrelated | later |\n\n",
                         suffix="\n\n## 导出记录\n| 图 | 渲染器 |\n|---|---|\n| f1 | matplotlib |\n")
        rows, _ = G._read_table(self.root)
        self.assertEqual([item["id"] for item in rows], ["fig_geometry_case"])

    def test_blank_line_ends_table_before_another_table(self):
        self.write_table([row()], suffix="\n\n| 图 | 渲染器 |\n|---|---|\n| f1 | mpl |\n")
        rows, _ = G._read_table(self.root)
        self.assertEqual(len(rows), 1)

    def test_document_title_is_not_mistaken_for_target_section(self):
        self.write_table([row()], prefix="# 几何/机理图决策表\n\n")
        rows, _ = G._read_table(self.root)
        self.assertEqual(len(rows), 1)

    def test_header_without_section_remains_readable(self):
        self.write_table([row()])
        path = self.root / G.DECISION_REPORT
        path.write_text(path.read_text(encoding="utf-8").replace(
            "## 几何/机理图决策\n\n", ""), encoding="utf-8")
        self.assertEqual(len(G._read_table(self.root)[0]), 1)

    def test_skip_does_not_require_another_view(self):
        self.write_table([row(视图="3D 整体", 与谁互补="与横截面配对",
                              决策="skip:本题只有二维关系不需要立体视图")])
        self.assertEqual(self.issues(), set())

    def test_merge_does_not_require_another_view(self):
        self.write_artifacts()
        self.write_table([row(视图="3D 整体", 与谁互补="与横截面配对",
                              决策="merge:fig_geometry_case")])
        self.assertEqual(self.issues(), set())

    def test_skipped_alternative_does_not_create_a_multi_view_figure(self):
        self.write_artifacts()
        self.write_table([row(), row(视图="3D 整体", 决策="skip:本题二维剖面已能独立解释关系")])
        self.assertEqual(self.issues(), set())

    def test_mechanism_section_is_not_forced_to_have_overall_view(self):
        self.write_artifacts("fig_method")
        self.write_table([row(id="fig_method", 类型="mechanism",
                              与谁互补="与整体流程配对")])
        self.assertEqual(self.issues(), set())

    def test_independent_two_dimensional_section_passes(self):
        self.write_artifacts()
        self.write_table([row()])
        self.assertEqual(self.issues(), set())

    def test_overall_without_declared_ambiguity_passes(self):
        self.write_artifacts()
        self.write_table([row(视图="3D 整体", 与谁互补="无需截面，投影无歧义")])
        self.assertEqual(self.issues(), set())

    def test_declared_section_dependency_is_enforced(self):
        self.write_artifacts()
        self.write_table([row(视图="3D 整体", 与谁互补="与横截面配对")])
        self.assertIn("geometry_view_incomplete", self.issues())

    def test_declared_spatial_ambiguity_is_enforced(self):
        self.write_artifacts()
        self.write_table([row(视图="3D 整体", 与谁互补="内部不可见",
                              不画会怎样="投影存在歧义")])
        self.assertIn("geometry_view_incomplete", self.issues())

    def test_section_that_explicitly_needs_overall_view_is_enforced(self):
        self.write_artifacts()
        self.write_table([row(与谁互补="与3D整体配对")])
        self.assertIn("geometry_view_incomplete", self.issues())

    def test_no_geometry_workspace_can_omit_table(self):
        self.assertTrue(G.check(self.root)["ok"])
        self.assertEqual(G.check(self.root)["counts"]["rows"], 0)

    def test_roadmap_only_manifest_does_not_require_geometry_table(self):
        self.write_json(G.MANIFEST, {"figures": {
            "fig_roadmap": {"type": "schematic", "included": True}}})
        self.assertTrue(G.check(self.root)["ok"])

    def test_model_request_requires_table_without_report(self):
        (self.root / G.MODEL_REPORT).write_text(
            "## 问题一\n图：径向控制体和展开网格示意。\n", encoding="utf-8")
        self.assertIn("geometry_table_missing", self.issues())

    def test_registered_geometry_requires_table(self):
        self.write_artifacts()
        self.assertIn("geometry_table_missing", self.issues())

    def test_actual_geometry_artifact_requires_table(self):
        (self.root / "figures/fig_geometry_case.png").write_bytes(b"png")
        self.assertIn("geometry_table_missing", self.issues())

    def test_scene_in_map_requires_table_for_nonstandard_figure_id(self):
        self.write_json("reports/figure_map.json", {"figures": [{
            "figure_id": "f1", "panels": [{"atlas": "custom:scene"}]}]})
        self.assertIn("geometry_table_missing", self.issues())

    def test_plan_entry_calls_geometry_when_drawio_report_is_missing(self):
        self.write_artifacts()
        with patch.object(G, "check", wraps=G.check) as checker:
            result = F.check(self.root)
        self.assertEqual(checker.call_count, 1)
        self.assertTrue(any("几何决策" in item for item in result["issues"]))

    def test_plan_entry_checks_geometry_before_missing_plan_return(self):
        (self.root / G.MODEL_REPORT).write_text("图：控制体示意。", encoding="utf-8")
        with patch.object(G, "check", wraps=G.check) as checker:
            result = F.check(self.root)
        self.assertEqual(checker.call_count, 1)
        self.assertTrue(any("几何决策" in item for item in result["issues"]))

    def test_plan_entry_checks_geometry_before_empty_plan_return(self):
        (self.root / G.FIGURE_PLAN).write_text("# 图计划\n", encoding="utf-8")
        (self.root / G.MODEL_REPORT).write_text("图：控制体示意。", encoding="utf-8")
        with patch.object(G, "check", wraps=G.check) as checker:
            result = F.check(self.root)
        self.assertEqual(checker.call_count, 1)
        self.assertTrue(any("几何决策" in item for item in result["issues"]))


if __name__ == "__main__":
    unittest.main()
