# -*- coding: utf-8 -*-
"""②/④ facts -> ⑦ single mechanism decision table."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills" / "7Route-diagram" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_figure_plan as P  # noqa: E402
import check_mechanism_decisions as M  # noqa: E402

REPORT_HEADER = (
    "| id | 类型 | 模型 | 问题 | 视图 | 回答什么 | 与谁互补 | 不画会怎样 | "
    "符号 | 比例 | claim | 决策 |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|\n"
)


def _methods() -> dict:
    return {
        "schema_version": 1,
        "methods": [
            {
                "method_id": "M1",
                "name": "half-cell Robin",
                "kind": "numerical",
                "problem": "Q1",
                "statement": "Surface Robin is applied on a half control volume.",
                "equations": ["CF-1"],
                "objects": ["control volume", "surface half cell"],
                "relations": ["flux balance"],
                "where_used": ["Section 4.1"],
            },
            {
                "method_id": "M2",
                "name": "material coordinate",
                "kind": "transformation",
                "problem": "Q4",
                "statement": "Use xi=r/R(t) on the shrinking cylinder.",
                "equations": ["CF-7"],
                "objects": ["shrinking cylinder"],
                "relations": ["xi = r / R(t)"],
                "where_used": ["Section 4.4"],
            },
        ],
    }


def _notes() -> dict:
    return {
        "schema_version": 1,
        "notes": [
            {"method_id": "M1", "status": "implemented",
             "implemented_as": "Robin eliminated into the boundary node",
             "where": "code/q1.py:solve"},
            {"method_id": "M2", "status": "deviates",
             "implemented_as": "xi stored as a cell-centre array",
             "where": "code/q4.py:solve",
             "note": "The model writes xi continuously; the code uses cell centres."},
        ],
    }


def _inventory(methods: dict | None = None) -> dict:
    rows = []
    for method in (methods or _methods())["methods"]:
        rows.append({**method,
                     "source": ["reports/METHODS.json",
                                "reports/IMPLEMENTATION_NOTES.json"],
                     "implementation": {
                         "status": "implemented",
                         "implemented_as": "implemented in code",
                         "where": "code/q1.py:solve",
                     }})
    return {"schema_version": 1,
            "source_status": {"methods": "ok", "implementation_notes": "ok"},
            "methods": rows}


def _decision(mid: str, decision: str, **extra) -> dict:
    base = {
        "method_id": mid,
        "decision": decision,
        "necessity": "high",
        "why_diagram": "The relation is easier to read as a diagram than as prose.",
        "loss_if_skipped": "Readers cannot map the model statement to the object.",
    }
    base.update(extra)
    return base


def _decisions() -> dict:
    return {"schema_version": 1, "decisions": [
        _decision("M1", "merge:fig_q1", target="fig_q1",
                  view="control-volume inset", question="Where is the half cell?",
                  answers="The Robin half cell sits on the surface.",
                  complements="fig_q1 field panel",
                  claim="Q1.1", visual_kind="inset"),
        _decision("M2", "skip:the material coordinate is already fully described by the transform in the text",
                  loss_if_skipped="The coordinate change is already explicit in the model equations."),
    ]}


def _write(root: Path, *, methods=None, notes=None, inventory=None,
           decisions=None, plan: bool = True, manifest: bool = True,
           report: bool = True, figure_map=None) -> None:
    reports = root / "reports"
    reports.mkdir(parents=True)
    figures = root / "figures"
    figures.mkdir()
    methods = _methods() if methods is None else methods
    if methods is not None:
        (reports / "METHODS.json").write_text(
            json.dumps(methods, ensure_ascii=False), encoding="utf-8")
    notes = _notes() if notes is None else notes
    if notes is not None:
        (reports / "IMPLEMENTATION_NOTES.json").write_text(
            json.dumps(notes, ensure_ascii=False), encoding="utf-8")
    inventory = _inventory(methods) if inventory is None and methods else inventory
    if inventory is not None:
        (reports / "METHOD_INVENTORY.json").write_text(
            json.dumps(inventory, ensure_ascii=False), encoding="utf-8")
    decisions = _decisions() if decisions is None else decisions
    if decisions is not None:
        (reports / "MECHANISM_DECISIONS.json").write_text(
            json.dumps(decisions, ensure_ascii=False), encoding="utf-8")
    if plan:
        (reports / "FIGURE_PLAN.md").write_text(
            "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            "| fig_mechanism_a | schematic | Q1.1 | body | 模型建立 | 140×90 | true | — | 方法示意 |\n"
            "| fig_q1 | main | Q1.1 | body | 问题一结果 | 140×95 | true | — | 主图 |\n",
            encoding="utf-8")
    if manifest:
        (figures / "manifest.json").write_text(json.dumps({
            "figures": {
                "fig_mechanism_a": {"artifacts": ["figures/fig_mechanism_a.pdf"],
                                    "included": True},
                "fig_q1": {"artifacts": ["figures/fig_q1.pdf"], "included": True},
            }
        }, ensure_ascii=False), encoding="utf-8")
    if figure_map is not None:
        (reports / "figure_map.json").write_text(
            json.dumps(figure_map, ensure_ascii=False), encoding="utf-8")
    if report:
        (reports / "DRAWIO_REPORT.md").write_text(
            "# 报告\n\n## 几何/机理图决策\n\n" + REPORT_HEADER
            + "| fig_mechanism_a | 物理立体 | M1 | Q1 | 半单元 | 边界在哪？ | "
              "与 fig_q1 互补 | 读者对不上几何 | R | 按比例 | Q1.1 | draw |\n",
            encoding="utf-8")


def _codes(result: dict) -> set[str]:
    return {str(item.get("code")) for item in result["issues"]}


class MechanismDecisionTests(unittest.TestCase):
    def test_legacy_workspace_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])
            self.assertTrue(any(item["code"] == "mechanism_inventory_absent"
                                for item in result["advisories"]))

    def test_analysis_requires_methods_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = M.check(Path(tmp), "analysis")
            self.assertFalse(result["ok"])
            self.assertIn("methods_missing", _codes(result))

    def test_facts_cannot_contain_draw_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            methods = _methods()
            methods["methods"][0]["draw"] = "fig_mechanism_a"
            _write(Path(tmp), methods=methods)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_leaked_into_facts", _codes(result))

    def test_code_requires_implementation_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp), notes=None)
            (Path(tmp) / "reports" / "IMPLEMENTATION_NOTES.json").unlink()
            result = M.check(Path(tmp), "code")
            self.assertFalse(result["ok"])
            self.assertIn("implementation_notes_missing", _codes(result))

    def test_inventory_must_cover_every_method(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = _inventory()
            inventory["methods"] = inventory["methods"][:1]
            _write(Path(tmp), inventory=inventory)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("inventory_coverage_missing", _codes(result))

    def test_draw_requires_plan_manifest_and_report_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw", figure_id="fig_mechanism_a",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions, plan=False, manifest=False,
                   report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            for code in ("draw_not_in_plan", "draw_not_in_manifest",
                         "report_row_missing"):
                self.assertIn(code, _codes(result))

    def test_draw_with_plan_manifest_and_report_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw", figure_id="fig_mechanism_a",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions)
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])
            self.assertEqual(result["counts"]["draw"], 1)

    def test_existing_geometry_in_non_data_list_needs_a_draw_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp), report=False)
            (Path(tmp) / "reports" / "DRAWIO_REPORT.md").write_text(
                "# 报告\n\n## 非数据图示清单\n\n"
                "| 文件 | 类型 | 来源依据 | 用途 | 状态 |\n"
                "|---|---|---|---|---|\n"
                "| `figures/fig_geometry_x.pdf` | 物理立体 | METHODS | 控制体 | 已导出 |\n",
                encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("report_non_data_unmapped", _codes(result))

    def test_draw_decision_and_figure_id_must_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw:fig_mechanism_a", figure_id="fig_q1",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_target_mismatch", _codes(result))

    def test_draw_may_be_recorded_in_the_non_data_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw", figure_id="fig_mechanism_a",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions, report=False)
            (Path(tmp) / "reports" / "DRAWIO_REPORT.md").write_text(
                "# 报告\n\n## 非数据图示清单\n\n"
                "| 文件 | 类型 | 来源依据 | 用途 | 状态 |\n"
                "|---|---|---|---|---|\n"
                "| `figures/fig_mechanism_a.pdf` | 机理 | METHODS | 控制体 | 已导出 |\n",
                encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])

    def test_non_data_list_accepts_a_bare_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw", figure_id="fig_mechanism_a",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions, report=False)
            (Path(tmp) / "reports" / "DRAWIO_REPORT.md").write_text(
                "# 报告\n\n## 非数据图示清单\n\n### 文件列表\n\n"
                "| 序号 | 名称 | 类型 | 来源依据 | 用途 | 状态 |\n"
                "|---|---|---|---|---|---|\n"
                "| 1 | `fig_mechanism_a.pdf` | 机理 | METHODS | 控制体 | 已导出 |\n",
                encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])

    def test_low_necessity_cannot_draw(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "draw", figure_id="fig_mechanism_a", necessity="low",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1",
                claim="Q1.1", visual_kind="physical3d")
            _write(Path(tmp), decisions=decisions)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("materialized_low_necessity", _codes(result))

    def test_merge_target_cannot_be_an_absorbed_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = (
                "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |\n"
                "|---|---|---|---|---|---|---|---|---|\n"
                "| fig_q1 | main | Q1.1 | body | 问题一结果 | 140×95 | true | fig_other | 主图 |\n")
            _write(Path(tmp), plan=False, report=False)
            (Path(tmp) / "reports" / "FIGURE_PLAN.md").write_text(plan, encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_target_absorbed", _codes(result))

    def test_merge_target_cannot_be_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp), report=False)
            manifest_path = Path(tmp) / "figures" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["figures"]["fig_q1"]["included"] = False
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_target_excluded", _codes(result))

    def test_merge_target_must_be_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = (
                "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |\n"
                "|---|---|---|---|---|---|---|---|---|\n"
                "| fig_q1 | main | Q1.1 | appendix | 附录 | 140×95 | true | — | 主图 |\n")
            _write(Path(tmp), plan=False)
            (Path(tmp) / "reports" / "FIGURE_PLAN.md").write_text(plan, encoding="utf-8")
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_target_not_body", _codes(result))

    def test_integrate_requires_mechanism_panel(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "integrate:fig_q1", target="fig_q1",
                where_in_figure="panel d inset",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="inset")
            figure_map = {"figures": [{"figure_id": "fig_q1", "panels": [
                {"panel_id": "a", "role": "hero", "atlas": "D01"}]}]}
            _write(Path(tmp), decisions=decisions, figure_map=figure_map,
                   report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("integrate_not_materialized", _codes(result))

    def test_integrate_with_mechanism_panel_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][0] = _decision(
                "M1", "integrate:fig_q1", target="fig_q1",
                where_in_figure="panel d inset",
                view="half cell", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q1.1", visual_kind="inset")
            figure_map = {"figures": [{"figure_id": "fig_q1", "panels": [
                {"panel_id": "a", "role": "hero", "atlas": "D01"},
                {"panel_id": "d", "role": "mechanism", "atlas": "custom:scene"}]}]}
            _write(Path(tmp), decisions=decisions, figure_map=figure_map,
                   report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])

    def test_skip_reason_must_be_specific(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][1] = _decision("M2", "skip:不画")
            _write(Path(tmp), decisions=decisions)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("skip_reason_short", _codes(result))

    def test_no_methods_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            methods = {"schema_version": 1, "methods": [],
                       "no_methods_reason": "This is a pure table-lookup task."}
            inventory = {"schema_version": 1, "methods": [],
                         "no_methods_reason": "This is a pure table-lookup task."}
            decisions = {"schema_version": 1, "decisions": []}
            _write(Path(tmp), methods=methods, notes={"schema_version": 1, "notes": []},
                   inventory=inventory, decisions=decisions, report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])
            self.assertEqual(result["counts"]["draw"], 0)

    def test_inventory_may_supplement_a_figure_method(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = _inventory()
            inventory["source_status"] = {"methods": "supplemented",
                                          "implementation_notes": "ok"}
            inventory["fallback_reason"] = (
                "The existing geometry figure documents a method ② omitted.")
            inventory["methods"].append({
                "method_id": "M3",
                "name": "existing geometry method",
                "kind": "geometry",
                "problem": "Q1",
                "statement": "The existing geometry figure documents this method.",
                "equations": [],
                "objects": ["control volume"],
                "relations": ["boundary"],
                "where_used": ["Section 4.1"],
                "source": ["reports/DRAWIO_REPORT.md"],
            })
            decisions = _decisions()
            decisions["decisions"].append(_decision(
                "M3", "skip:the existing geometry figure already answers this question",
                loss_if_skipped="No loss; the existing geometry figure already answers it."))
            _write(Path(tmp), inventory=inventory, decisions=decisions, report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])

    def test_inventory_can_fall_back_to_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            inventory = _inventory()
            inventory["source_status"] = {"methods": "fallback_extracted",
                                          "implementation_notes": "missing"}
            inventory["fallback_reason"] = "② did not write METHODS.json in this legacy run."
            decisions = _decisions()
            _write(Path(tmp), methods=None, notes=None, inventory=inventory,
                   decisions=decisions, report=False)
            result = M.check(Path(tmp), "drawio")
            self.assertTrue(result["ok"], result["issues"])

    def test_duplicate_question_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            decisions = _decisions()
            decisions["decisions"][1] = _decision(
                "M2", "merge:fig_q1", target="fig_q1",
                view="material coordinate", question="Where is the half cell?",
                answers="At the surface.", complements="fig_q1 field",
                claim="Q4.1", visual_kind="diagram")
            _write(Path(tmp), decisions=decisions)
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("duplicate_question", _codes(result))

    def test_report_draw_row_without_decision_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp), decisions={"schema_version": 1, "decisions": []})
            result = M.check(Path(tmp), "drawio")
            self.assertFalse(result["ok"])
            self.assertIn("decision_coverage_missing", _codes(result))
            self.assertIn("report_row_unmapped", _codes(result))

    def test_figure_plan_checker_surfaces_mechanism_issues(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write(Path(tmp))
            (Path(tmp) / "reports" / "METHOD_INVENTORY.json").unlink()
            result = P.check(Path(tmp), "drawio")
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("机理决策" in issue for issue in result["issues"]))

    def test_notes_cannot_name_unknown_method(self):
        with tempfile.TemporaryDirectory() as tmp:
            notes = _notes()
            notes["notes"].append({
                "method_id": "M9", "status": "not_implemented",
                "note": "not used in this problem",
            })
            _write(Path(tmp), notes=notes)
            result = M.check(Path(tmp), "code")
            self.assertFalse(result["ok"])
            self.assertIn("implementation_unknown_method", _codes(result))

    def test_added_methods_in_code_pass_and_require_inventory_and_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            added = {
                "method_id": "M-CODE-NEW",
                "name": "adaptive surrogate sampler",
                "kind": "algorithm",
                "problem": "Q2",
                "statement": "Code introduces a 2-stage adaptive boundary refinement loop.",
                "objects": ["coarse grid", "boundary band"],
                "relations": ["error > tol triggers local split"],
                "where_used": ["Section 4.2"],
                "implemented_as": "2-stage adaptive sampler",
                "where": "code/q2.py:refine",
            }
            notes = _notes()
            notes["added_methods"] = [added]
            notes["notes"].append({
                "method_id": "M-CODE-NEW",
                "status": "added_in_code",
                "implemented_as": "2-stage adaptive sampler",
                "where": "code/q2.py:refine",
            })
            _write(root, notes=notes)
            self.assertTrue(M.check(root, "code")["ok"])

            # Without inventory/decision coverage in drawio stage, it must fail
            missing_res = M.check(root, "drawio")
            self.assertFalse(missing_res["ok"])
            self.assertIn("inventory_coverage_missing", _codes(missing_res))

        with tempfile.TemporaryDirectory() as tmp2:
            root2 = Path(tmp2)
            # Once inventoried and decided, it passes
            inv = _inventory()
            inv["methods"].append({
                **added,
                "source": ["reports/IMPLEMENTATION_NOTES.json"],
                "implementation": {
                    "status": "added_in_code",
                    "implemented_as": "2-stage adaptive sampler",
                    "where": "code/q2.py:refine",
                },
            })
            decs = _decisions()
            decs["decisions"].append(_decision(
                "M-CODE-NEW", "draw:fig_mechanism_a", figure_id="fig_mechanism_a",
                view="adaptive refinement loop",
                question="How does the 2-stage sampler refine the boundary?",
                answers="Cells exceeding tol split around the boundary.",
                complements="fig_q1", claim="Q2.1", visual_kind="flow",
                chain="M1 geometry + M-CODE-NEW refinement",
            ))
            _write(root2, notes=notes, inventory=inv, decisions=decs)
            draw_res = M.check(root2, "drawio")
            self.assertTrue(draw_res["ok"], draw_res["issues"])

    def test_added_methods_rejects_leaked_decision_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            notes = _notes()
            notes["added_methods"] = [{
                "method_id": "M-CODE-LEAK",
                "name": "bad leak",
                "kind": "algorithm",
                "problem": "Q1",
                "statement": "Should not carry decision keys.",
                "objects": ["a"],
                "where_used": ["S1"],
                "implemented_as": "foo",
                "where": "code/q1.py:f",
                "draw": "fig_bad",
            }]
            _write(Path(tmp), notes=notes)
            res = M.check(Path(tmp), "code")
            self.assertFalse(res["ok"])
            self.assertIn("decision_leaked_into_facts", _codes(res))


if __name__ == "__main__":
    unittest.main()
