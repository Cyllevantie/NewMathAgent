# -*- coding: utf-8 -*-
"""Gate for the geometry/mechanism argument table."""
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

import check_geometry_decisions as G  # noqa: E402

HEADER = ("| id | 类型 | 模型 | 问题 | 视图 | 回答什么 | 与谁互补 | "
          "不画会怎样 | 符号 | 比例 | claim | 决策 |")
SEP = "|" + "---|" * 12


def _row(fid="fig_geometry_test", view="3D 整体", answer="整体形状？",
         complement="与横截面配对", loss="读者不知道对象形状", decision="draw",
         model="M1", kind="geometry", claim="Q1.1") -> str:
    return (f"| {fid} | {kind} | {model} | Q1 | {view} | {answer} | "
            f"{complement} | {loss} | R | 径向按比例 | {claim} | {decision} |")


def _write(root: Path, rows: list[str], chain: str | None = None,
           plan_placement: str = "body", qa_ok: bool = True,
           artifact: bool = True) -> None:
    (root / "reports").mkdir(parents=True)
    (root / "figures").mkdir()
    table = "\n".join([HEADER, SEP] + rows)
    chain_block = f"\n```text\n{chain}\n```\n" if chain else ""
    (root / "reports" / "DRAWIO_REPORT.md").write_text(
        "# 几何/机理图决策表\n\n## 几何/机理图决策\n\n" + table + "\n" + chain_block,
        encoding="utf-8")
    fids = []
    for row in rows:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        if cells and cells[0] and cells[0] not in fids:
            fids.append(cells[0])
    fids = fids or ["fig_geometry_test"]
    plan_rows = "\n".join(
        f"| {fid} | schematic | Q1.1 | {plan_placement} | 模型建立 | "
        "180×90 | true | — | 正文必插 |"
        for fid in fids)
    (root / "reports" / "FIGURE_PLAN.md").write_text(
        "| id | 类型 | claim | 放置 | 章节 | 尺寸 | body_must | absorbed_by | 备注 |\n"
        "|---|---|---|---|---|---|---|---|---|\n" + plan_rows + "\n",
        encoding="utf-8")
    (root / "figures" / "manifest.json").write_text(json.dumps({
        "figures": {
            fid: {
                "artifacts": [f"figures/{fid}.pdf", f"figures/{fid}.png"],
                "included": True,
            }
            for fid in fids
        }
    }, ensure_ascii=False), encoding="utf-8")
    (root / "reports" / "FIG_GEOMETRY_3D_QA.json").write_text(json.dumps({
        "ok": qa_ok,
        "parts": {G._qa_part(fid): {"report": {"ok": qa_ok}} for fid in fids},
    }, ensure_ascii=False), encoding="utf-8")
    if artifact:
        for fid in fids:
            (root / "figures" / f"{fid}.pdf").write_bytes(b"%PDF-1.4\n%%EOF")
            (root / "figures" / f"{fid}.png").write_bytes(b"\x89PNG\r\n")


class GeometryDecisionTests(unittest.TestCase):
    def test_complete_two_view_figure_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(view="3D 整体", answer="整体形状？"),
                _row(view="横截面", answer="径向内部怎么分层？",
                     complement="与 3D 整体配对", loss="读者不知道径向机理"),
            ], chain="chain fig_geometry_test: 整体→截面：轴向给尺度，径向给机理。")
            result = G.check(root)
            self.assertTrue(result["ok"], result["issues"])

    def test_duplicate_answer_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(view="3D 整体", answer="整体形状？"),
                _row(view="横截面", answer="整体形状？",
                     complement="与 3D 整体配对", loss="读者不知道径向机理"),
            ], chain="chain fig_geometry_test: 整体→截面。")
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_duplicate_answer"
                                for i in result["issues"]))

    def test_multi_view_without_chain_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(view="3D 整体", answer="整体形状？"),
                _row(view="横截面", answer="径向内部怎么分层？",
                     complement="与 3D 整体配对", loss="读者不知道径向机理"),
            ])
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_chain_missing"
                                for i in result["issues"]))

    def test_missing_artifact_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(view="3D 整体", answer="整体形状？"),
                _row(view="横截面", answer="径向内部怎么分层？",
                     complement="与 3D 整体配对", loss="读者不知道径向机理"),
            ], chain="chain fig_geometry_test: 整体→截面。", artifact=False)
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_artifact_file_missing"
                                for i in result["issues"]))

    def test_3d_without_section_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [_row(view="3D 整体", answer="整体形状？")])
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_view_incomplete"
                                for i in result["issues"]))

    def test_short_skip_reason_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [_row(view="3D 整体", answer="整体形状？",
                               decision="skip:不画")])
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_skip_reason_short"
                                for i in result["issues"]))

    def test_same_model_may_have_multiple_figures_for_different_questions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(fid="fig_geometry_a", view="3D 整体", answer="整体形状？",
                     complement="与局部图互补", loss="读者不知道整体形状"),
                _row(fid="fig_geometry_b", view="局部放大", answer="边界层怎么加？",
                     complement="与整体图互补", loss="读者不知道边界位置"),
            ])
            result = G.check(root)
            self.assertTrue(result["ok"], result["issues"])

    def test_same_model_duplicate_question_still_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write(root, [
                _row(fid="fig_geometry_a", view="3D 整体", answer="整体形状？",
                     complement="与局部图互补", loss="读者不知道整体形状"),
                _row(fid="fig_geometry_b", view="3D 整体", answer="整体形状？",
                     complement="与局部图互补", loss="读者不知道整体形状"),
            ])
            result = G.check(root)
            self.assertFalse(result["ok"])
            self.assertTrue(any(i["code"] == "geometry_model_duplicate"
                                for i in result["issues"]))


if __name__ == "__main__":
    unittest.main()
