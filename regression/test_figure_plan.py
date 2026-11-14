# -*- coding: utf-8 -*-
"""⑦ 图计划 ↔ manifest/spec/论文放置 的机械判据。

覆盖三件事：
1. `build_figure_plan.py` 能把 manifest/spec 变成初稿，并把被 plate 吸收的 spec
   指到承载它的 plate；
2. `check_figure_plan.py` 的格式/覆盖/body_must/absorbed_by/尺寸判据；
3. 论文写出来后，正文/附录放置与计划一致；被吸收的 spec 不能再单独出现。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills" / "7Route-diagram" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build_figure_plan as B  # noqa: E402
import check_figure_plan as C  # noqa: E402


class FigurePlanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._fixtures()
        self.text, self.warnings = B.build(self.root)
        self.plan = self.root / "reports" / "FIGURE_PLAN.md"
        self.plan.parent.mkdir(parents=True, exist_ok=True)
        self.plan.write_text(self.text, encoding="utf-8")

    def _fixtures(self):
        (self.root / "figures" / "data").mkdir(parents=True)
        (self.root / "figures" / "spec").mkdir(parents=True)
        (self.root / "figures" / "data" / "a.npz").write_bytes(b"not-a-real-npz")
        manifest = {
            "schema_version": 1,
            "figures": {
                "fig_roadmap": {
                    "width_mm": 160, "included": True, "claim": "分析流程图",
                    "script": "figures/make_roadmap.py",
                    "artifacts": ["figures/fig_roadmap.pdf"],
                },
                "fig_a_plate": {
                    "width_mm": 160, "included": True, "claim": "Q1 主图",
                    "script": "figures/plate_a.py",
                    "artifacts": ["figures/fig_a_plate.pdf"],
                },
                "fig_support": {
                    "width_mm": 160, "included": True, "claim": "Q1 支撑 | 带竖线",
                    "script": "figures/make_figures.py",
                    "artifacts": ["figures/fig_support.pdf"],
                },
            },
        }
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        for fid, size in (("fig_roadmap", (160, 230)),
                          ("fig_a_plate", (160, 100)),
                          ("fig_support", (160, 90))):
            (self.root / "figures" / f"{fid}.meta.json").write_text(
                json.dumps({"width_mm": size[0], "height_mm": size[1]}), encoding="utf-8")
            (self.root / "figures" / f"{fid}.pdf").write_bytes(b"%PDF-1.4\n")
        spec = {
            "figure_id": "fig_absorbed",
            "claim": "被 plate 吸收的标定面板",
            "data": {"path": "figures/data/a.npz", "fields": ["m"]},
            "panels": [{"id": "a", "recipe": "profiles", "fields": ["m"]}],
        }
        (self.root / "figures" / "spec" / "fig_absorbed.json").write_text(
            json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        (self.root / "figures" / "plate_a.py").write_text(
            "import numpy as np\n"
            "b = np.load('figures/data/a.npz')\n"
            "m = b['m']\n"
            "ax.imshow(m)\n"
            "ax.plot(m)\n", encoding="utf-8")
        # Plate scripts are retired; absorption is declared by the composite
        # plan (a registered composite carries the bundle's claims).
        (self.root / "figures" / "composite_plan.json").write_text(
            json.dumps({
                "composites": [{"id": "fig_a_plate"}],
                "absorbed_bundles": {"fig_absorbed": "fig_a_plate"},
            }, ensure_ascii=False), encoding="utf-8")
        sections = self.root / "paper" / "sections"
        sections.mkdir(parents=True)
        (sections / "1_restatement.tex").write_text(
            "\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n"
            "\\paperfigure{fig_a_plate}{问题一主图}{fig_a_plate}\n", encoding="utf-8")
        app = self.root / "paper_appendix"
        app.mkdir()
        (app / "main.tex").write_text(
            "\\appfigure{demo_shot}{交互 Demo 截图}{demo_shot}\n"
            "\\appfigure{fig_support}{问题一补充图}{fig_support}\n", encoding="utf-8")

    def _rewrite(self, fid, **cells):
        names = ("id", "类型", "claim", "放置", "章节", "尺寸", "body_must",
                 "absorbed_by", "备注")
        lines = []
        for line in self.plan.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"| {fid} |"):
                vals = C._split_row(line)
                for key, value in cells.items():
                    vals[names.index(key)] = value
                line = "| " + " | ".join(
                    str(v).replace("|", r"\|") for v in vals) + " |"
            lines.append(line)
        self.plan.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _check(self, stage="format"):
        return C.check(self.root, stage=stage)

    def _write_writing_plan(self, carrier="细节补充：5.1", placement="附录",
                            fid="fig_support"):
        text = (
            "| 图 id | 正文/附录 | 章节 | 尺寸 W×H mm | 图面 mm² | 正文承载 | 备注 |\n"
            "|---|---|---|---|---|---|---|\n"
            f"| {fid} | {placement} | 问题一结果 | 160×90 | 14400 | {carrier} | 测试 |\n")
        p = self.root / "reports" / "WRITING_PLAN.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def _carrier(self, claim="Q1 支撑图", carrier="细节补充：5.1"):
        self._write_writing_plan(carrier)
        return C._writing_plan_carrier_issues(
            self.root,
            {"fig_support": {"claim": claim, "body_must": "false",
                             "absorbed_by": "—", "放置": "appendix"}},
            {"fig_a_plate"}, {"fig_support"})

    def test_builder_emits_a_row_for_every_manifest_and_spec(self):
        rows = {r["id"]: r for r in C.parse_plan(self.text)[0]}
        self.assertEqual(set(rows), {"fig_roadmap", "fig_a_plate", "fig_support",
                                     "fig_absorbed"})
        self.assertEqual(rows["fig_absorbed"]["absorbed_by"], "fig_a_plate")
        self.assertEqual(rows["fig_a_plate"]["body_must"], "true")
        self.assertEqual(rows["fig_support"]["body_must"], "false")
        self.assertEqual(self.warnings, [])

    def test_valid_plan_passes(self):
        # Builder defaults support to body; move it to appendix to match the
        # appendix fixture.
        self._rewrite("fig_support", 放置="appendix")
        result = self._check()
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_partial_spec_is_not_marked_absorbed(self):
        # panel a duplicates the plate's matrix; panel b is a unique line.
        (self.root / "figures" / "spec" / "fig_partial.json").write_text(
            json.dumps({
                "figure_id": "fig_partial",
                "claim": "部分重复",
                "data": {"path": "figures/data/a.npz"},
                "panels": [
                    {"id": "a", "recipe": "annotated_heatmap", "fields": ["m"]},
                    {"id": "b", "recipe": "profiles", "fields": ["t"]},
                ],
            }, ensure_ascii=False), encoding="utf-8")
        text, warnings = B.build(self.root)
        rows = {r["id"]: r for r in C.parse_plan(text)[0]}
        self.assertEqual(rows["fig_partial"]["absorbed_by"], "—")
        self.assertTrue(any("fig_partial" in w and "不是全量重复" in w
                            for w in warnings), warnings)

    def test_partial_spec_cannot_be_absorbed(self):
        (self.root / "figures" / "spec" / "fig_partial.json").write_text(
            json.dumps({
                "figure_id": "fig_partial",
                "claim": "部分重复",
                "data": {"path": "figures/data/a.npz"},
                "panels": [
                    {"id": "a", "recipe": "annotated_heatmap", "fields": ["m"]},
                    {"id": "b", "recipe": "profiles", "fields": ["t"]},
                ],
            }, ensure_ascii=False), encoding="utf-8")
        with self.plan.open("a", encoding="utf-8") as fh:
            fh.write("| fig_partial | support | 部分重复 | body | 问题一结果 | — | "
                     "false | fig_a_plate | 吸收 |\n")
        result = self._check("drawio")
        self.assertIn("未被主图/合成图覆盖", " ".join(result["issues"]))

    def test_absorbed_by_must_point_to_a_plate(self):
        (self.root / "figures" / "spec" / "fig_dup2.json").write_text(
            json.dumps({
                "figure_id": "fig_dup2",
                "claim": "全量重复",
                "data": {"path": "figures/data/a.npz"},
                "panels": [{"id": "a", "recipe": "profiles", "fields": ["m"]}],
            }, ensure_ascii=False), encoding="utf-8")
        with self.plan.open("a", encoding="utf-8") as fh:
            fh.write("| fig_dup2 | support | 全量重复 | body | 问题一结果 | — | "
                     "false | fig_support | 吸收到支撑图 |\n")
        result = self._check("drawio")
        self.assertIn("必须指向主图", " ".join(result["issues"]))

    def test_excluded_plate_cannot_disappear(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_a_plate"]["included"] = False
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        self.plan.write_text("\n".join(
            line for line in self.plan.read_text(encoding="utf-8").splitlines()
            if not line.startswith("| fig_a_plate |")) + "\n", encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("不能 included=false", " ".join(result["issues"]))

    def test_non_object_composite_plan_warns_instead_of_crashing(self):
        (self.root / "figures/composite_plan.json").write_text(
            '[{"id": "x"}]', encoding="utf-8")
        text, warnings = B.build(self.root)
        self.assertIn("composite_plan", " ".join(warnings))
        self.assertTrue(text.startswith("# 图计划"))

    def test_non_object_composite_plan_is_a_checker_issue(self):
        (self.root / "figures/composite_plan.json").write_text(
            '[{"id": "x"}]', encoding="utf-8")
        result = self._check("drawio")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("composite_plan.json 不是对象", " ".join(result["issues"]))

    def test_a_spec_cannot_hide_behind_included_false(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_absorbed"] = {
            "included": False, "width_mm": 160, "claim": "被 plate 吸收的标定面板"}
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("有 spec 的图不能 included=false", " ".join(result["issues"]))

    def test_declared_schematic_is_forced_into_the_body(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_q4_material"] = {
            "included": True, "width_mm": 160, "claim": "材料坐标示意",
            "script": "figures/make_geometry.py",
            "artifacts": ["figures/fig_q4_material.pdf"]}
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        (self.root / "figures" / "fig_q4_material.meta.json").write_text(
            json.dumps({"width_mm": 160, "height_mm": 100}), encoding="utf-8")
        (self.root / "figures" / "fig_q4_material.pdf").write_bytes(b"%PDF-1.4\n")
        with self.plan.open("a", encoding="utf-8") as fh:
            fh.write("| fig_q4_material | schematic | 材料坐标示意 | appendix | "
                     "模型建立 | 160×100 | false | — | 示意图 |\n")
        result = self._check("drawio")
        self.assertIn("body_must 图必须放正文", " ".join(result["issues"]))

    def test_appfigure_optional_width_is_not_read_as_the_file(self):
        self._rewrite("fig_support", 放置="appendix")
        app = self.root / "paper_appendix" / "main.tex"
        app.write_text(
            "\\appfigure{demo_shot}{交互 Demo 截图}{demo_shot}\n"
            "\\appfigure[0.8\\textwidth]{fig_support}{问题一补充图}\n",
            encoding="utf-8")
        result = self._check("format")
        self.assertEqual(result["status"], "PASS", result["issues"])
        self.assertEqual(result["appendix_figures"],
                         ["demo_shot", "fig_support"])

    def test_empty_artifacts_is_not_a_rendered_figure(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_support"]["artifacts"] = []
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("artifacts 为空", " ".join(result["issues"]))

    def test_malformed_manifest_entry_fails_not_crashes(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_support"] = "oops"
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("manifest 条目不是对象", " ".join(result["issues"]))

    def test_manifest_height_is_used_when_meta_is_missing(self):
        (self.root / "figures" / "fig_support.meta.json").unlink()
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_support"]["height_mm"] = 90
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        text, _ = B.build(self.root)
        rows = C.parse_plan(text)[0]
        support = next(row for row in rows if row["id"] == "fig_support")
        self.assertEqual(support["尺寸"], "160×90")

    def test_write_stage_fails_when_a_body_must_figure_is_missing(self):
        # 正文已经存在（fixture 的 sections/ 在），只是把 roadmap 从正文删掉。
        section = self.root / "paper" / "sections" / "1_restatement.tex"
        section.write_text(
            section.read_text(encoding="utf-8")
            .replace("\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n", ""),
            encoding="utf-8")
        self._write_writing_plan()
        result = self._check("write")
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("fig_roadmap" in i and "没有插入正文" in i
                            for i in result["issues"]), result["issues"])

    def test_write_stage_fails_when_appendix_carrier_is_missing(self):
        self._rewrite("fig_support", 放置="appendix")
        self._write_writing_plan(carrier="")
        result = self._check("write")
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("正文承载" in i for i in result["issues"]), result["issues"])

    def test_appendix_figure_missing_from_writing_plan_fails(self):
        self._write_writing_plan(fid="fig_other")
        probs = C._writing_plan_carrier_issues(
            self.root,
            {"fig_support": {"claim": "Q1", "body_must": "false",
                             "absorbed_by": "—", "放置": "appendix"}},
            {"fig_a_plate"}, {"fig_support"})
        self.assertTrue(any("附录" in p and "没有这一行" in p for p in probs), probs)

    def test_writing_plan_carrier_passes_for_a_detail_figure(self):
        self.assertEqual(self._carrier(), [])

    def test_writing_plan_carrier_is_required_for_every_appendix_figure(self):
        probs = self._carrier(carrier="")
        self.assertTrue(any("缺 `正文承载`" in p for p in probs), probs)

    def test_limiting_claim_cannot_hide_behind_detail_only(self):
        probs = self._carrier(
            claim="问题一预测的缺陷画像与真实缺陷基线方向相反，不能当作证据",
            carrier="细节补充：5.3.4")
        self.assertTrue(any("限制性结论" in p and "细节补充" in p for p in probs), probs)

    def test_limiting_claim_needs_a_verbatim_body_sentence(self):
        probs = self._carrier(
            claim="问题一预测的缺陷画像与真实缺陷基线方向相反，不能当作证据",
            carrier="正文句：5.3.4｜正文里其实没有这句话")
        self.assertTrue(any("引文在 paper/sections 中找不到" in p for p in probs), probs)

    def test_limiting_claim_passes_when_the_body_sentence_exists(self):
        quote = "问题一预测的缺陷画像与真实缺陷基线方向相反"
        section = self.root / "paper" / "sections" / "1_restatement.tex"
        section.write_text(section.read_text(encoding="utf-8") + "\n" + quote + "。\n",
                           encoding="utf-8")
        probs = self._carrier(
            claim="问题一预测的缺陷画像与真实缺陷基线方向相反，不能当作证据",
            carrier=f"正文句：5.3.4｜{quote}")
        self.assertEqual(probs, [])

    def test_writing_plan_requires_the_carrier_column(self):
        p = self.root / "reports" / "WRITING_PLAN.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            "| 图 id | 正文/附录 | 章节 | 尺寸 W×H mm | 图面 mm² | 备注 |\n"
            "|---|---|---|---|---|---|\n"
            "| fig_support | 附录 | 问题一结果 | 160×90 | 14400 | 测试 |\n",
            encoding="utf-8")
        probs = C._writing_plan_carrier_issues(
            self.root, {"fig_support": {"claim": "Q1", "body_must": "false",
                                        "absorbed_by": "—", "放置": "appendix"}},
            {"fig_a_plate"}, {"fig_support"})
        self.assertTrue(any("缺 `正文承载` 列" in p for p in probs), probs)

    def test_missing_height_cannot_be_hand_filled(self):
        (self.root / "figures" / "fig_support.meta.json").write_text(
            json.dumps({"width_mm": 160}), encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("缺 height_mm", " ".join(result["issues"]))

    def test_missing_width_cannot_be_hand_filled(self):
        (self.root / "figures" / "fig_support.meta.json").unlink()
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_support"].pop("width_mm", None)
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("缺 width_mm", " ".join(result["issues"]))

    def test_multiline_claim_is_flattened_into_one_row(self):
        manifest = json.loads(
            (self.root / "figures" / "manifest.json").read_text(encoding="utf-8"))
        manifest["figures"]["fig_support"]["claim"] = "第一行\n第二行"
        (self.root / "figures" / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
        text, _ = B.build(self.root)
        rows = C.parse_plan(text)[0]
        support = next(row for row in rows if row["id"] == "fig_support")
        self.assertEqual(support["claim"], "第一行 第二行")

    def test_bom_table_first_plan_parses(self):
        table = self.text[self.text.index("| id |"):]
        self.plan.write_text("﻿" + table, encoding="utf-8")
        result = self._check("drawio")
        self.assertNotIn("没有找到图计划表头", " ".join(result["issues"]))
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_missing_plan_fails(self):
        self.plan.unlink()
        result = self._check("drawio")
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("缺 reports/FIGURE_PLAN.md", " ".join(result["issues"]))

    def test_missing_manifest_figure_row_fails(self):
        self.plan.write_text("\n".join(
            line for line in self.plan.read_text(encoding="utf-8").splitlines()
            if not line.startswith("| fig_support |")) + "\n", encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("fig_support", " ".join(result["issues"]))

    def test_missing_absorbed_spec_row_fails(self):
        self.plan.write_text("\n".join(
            line for line in self.plan.read_text(encoding="utf-8").splitlines()
            if not line.startswith("| fig_absorbed |")) + "\n", encoding="utf-8")
        result = self._check("drawio")
        self.assertIn("fig_absorbed", " ".join(result["issues"]))

    def test_plate_must_be_body_must(self):
        self._rewrite("fig_a_plate", body_must="false")
        result = self._check("drawio")
        self.assertIn("body_must=true", " ".join(result["issues"]))

    def test_body_must_cannot_be_appendix(self):
        self._rewrite("fig_roadmap", 放置="appendix")
        result = self._check("drawio")
        self.assertIn("不能放附录", " ".join(result["issues"]))

    def test_absorbed_by_must_exist(self):
        self._rewrite("fig_absorbed", absorbed_by="fig_nope")
        result = self._check("drawio")
        self.assertIn("不在已登记图里", " ".join(result["issues"]))

    def test_size_must_match_meta(self):
        self._rewrite("fig_support", 尺寸="160×200")
        result = self._check("drawio")
        self.assertIn("计划高 200", " ".join(result["issues"]))

    def test_escaped_braces_in_caption_do_not_break_parser(self):
        tex = (r"\paperfigure[0.85\textwidth]{fig_q1_plate}"
               r"{可行域 $\left\{x \mid Ax \le b\right.$ 与约束}{fig_q1_plate}")
        self.assertEqual(C._figure_ids_from_tex(tex), {"fig_q1_plate"})

    def test_escaped_pipe_in_claim_is_one_cell(self):
        rows = C.parse_plan(self.text)[0]
        support = next(r for r in rows if r["id"] == "fig_support")
        self.assertEqual(support["claim"], "Q1 支撑 | 带竖线")

    def test_body_must_figure_missing_from_body_fails(self):
        sections = self.root / "paper" / "sections" / "1_restatement.tex"
        sections.write_text(
            "\\paperfigure[0.85\\textwidth]{fig_roadmap}{分析流程图}{fig_roadmap}\n",
            encoding="utf-8")
        result = self._check("format")
        self.assertIn("fig_a_plate", " ".join(result["issues"]))

    def test_appendix_plan_may_appear_in_body(self):
        # `placement=appendix` is a recommendation: an optional support figure
        # may stay in the body if ⑨ needs it there.
        self._rewrite("fig_support", 放置="appendix")
        (self.root / "paper_appendix" / "main.tex").write_text(
            "\\appfigure{demo_shot}{交互 Demo 截图}{demo_shot}\n", encoding="utf-8")
        sections = self.root / "paper" / "sections" / "2.tex"
        sections.write_text(
            "\\paperfigure{fig_support}{问题一补充图}{fig_support}\n", encoding="utf-8")
        result = self._check("format")
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_optional_body_plan_may_appear_in_appendix(self):
        # Conversely, a support planned for body may be moved to the appendix.
        result = self._check("format")
        self.assertEqual(result["status"], "PASS", result["issues"])

    def test_same_figure_in_body_and_appendix_fails(self):
        sections = self.root / "paper" / "sections" / "2.tex"
        sections.write_text(
            "\\paperfigure{fig_support}{问题一补充图}{fig_support}\n", encoding="utf-8")
        result = self._check("format")
        self.assertIn("同时出现在正文和附录", " ".join(result["issues"]))

    def test_planned_optional_figure_missing_everywhere_fails(self):
        (self.root / "paper_appendix" / "main.tex").write_text(
            "\\appfigure{demo_shot}{交互 Demo 截图}{demo_shot}\n", encoding="utf-8")
        result = self._check("format")
        self.assertIn("正文和附录都没插入", " ".join(result["issues"]))

    def test_body_must_figure_in_appendix_fails(self):
        app = self.root / "paper_appendix" / "main.tex"
        app.write_text(
            "\\appfigure{fig_support}{问题一补充图}{fig_support}\n"
            "\\appfigure{fig_a_plate}{问题一主图}{fig_a_plate}\n", encoding="utf-8")
        result = self._check("format")
        self.assertIn("body_must 图出现在附录", " ".join(result["issues"]))

    def test_absorbed_spec_must_not_appear_standalone(self):
        sections = self.root / "paper" / "sections" / "2.tex"
        sections.write_text(
            "\\paperfigure{fig_absorbed}{标定面板}{fig_absorbed}\n", encoding="utf-8")
        result = self._check("format")
        self.assertIn("仍以独立图出现在论文里", " ".join(result["issues"]))

    def test_unknown_paper_figure_fails(self):
        sections = self.root / "paper" / "sections" / "2.tex"
        sections.write_text(
            "\\paperfigure{fig_ghost}{幽灵图}{fig_ghost}\n", encoding="utf-8")
        result = self._check("format")
        self.assertIn("计划外的图", " ".join(result["issues"]))


class FigureMapAbsorptionTests(unittest.TestCase):
    """figure_map 的 absorbed_bundles 也是合法吸收记录，不只 composite_plan。"""

    def test_absorbed_bundle_owned_by_a_main_figure_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in ("reports", "figures/spec", "figures/data",
                        "paper/sections"):
                (root / rel).mkdir(parents=True)
            (root / "reports/figure_map.json").write_text(json.dumps({
                "schema_version": 1,
                "figures": [{
                    "figure_id": "F1", "figure_level": "main",
                    "section": "问题一结果", "primary_claim": "C1",
                    "absorbed_bundles": ["b1"],
                    "panels": [{"panel_id": "a", "role": "hero",
                                "claim_id": "C1", "atlas": "D02",
                                "fields": ["x"], "why": "测试。"}],
                }],
            }, ensure_ascii=False), encoding="utf-8")
            (root / "figures/manifest.json").write_text(json.dumps({
                "figures": {"F1": {
                    "width_mm": 160, "height_mm": 100, "included": True,
                    "claim": "主图", "script": "figures/make_figures.py",
                    "artifacts": ["figures/F1.pdf"]}},
            }, ensure_ascii=False), encoding="utf-8")
            (root / "figures/F1.meta.json").write_text(
                json.dumps({"width_mm": 160, "height_mm": 100}), encoding="utf-8")
            (root / "figures/F1.pdf").write_bytes(b"%PDF-1.4\n")
            (root / "figures/spec/F1.json").write_text(json.dumps({
                "figure_id": "F1",
                "panels": [{"id": "a", "recipe": "profiles", "fields": ["x"]}],
            }), encoding="utf-8")
            (root / "figures/spec/fig_panels.json").write_text(json.dumps({
                "figure_id": "fig_panels", "claim": "b1 panels",
                "data": {"path": "figures/data/b1.npz"},
                "panels": [{"id": "a", "recipe": "profiles", "fields": ["x"]}],
            }), encoding="utf-8")
            (root / "paper/sections/1.tex").write_text(
                "\\paperfigure{F1}{主图}{F1}\n", encoding="utf-8")

            text, _ = B.build(root)
            (root / "reports/FIGURE_PLAN.md").write_text(text, encoding="utf-8")
            result = C.check(root, stage="format")
            self.assertEqual(result["status"], "PASS", result["issues"])


if __name__ == "__main__":
    unittest.main()
