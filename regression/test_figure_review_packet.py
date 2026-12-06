# -*- coding: utf-8 -*-
"""Tests for single-figure design locks, independent registration, and review-packet."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lib.visualization import evidence, trial
from lib.visualization.review_packet import build_review_packet, hard_issues, inspect_artifacts

PROJECT = Path(__file__).resolve().parents[1]
RESEARCH = PROJECT / "skills" / "research-figures"
SCRIPTS = RESEARCH / "data-figures" / "scripts"
for _p in (RESEARCH, SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from director import build_panel_plan, build_specs, gate as director_gate, render_figure  # noqa: E402
import resolve_context  # noqa: E402


def _make_figure_map(*, height2: float = 105.0) -> dict:
    return {
        "schema_version": 1,
        "figures": [
            {
                "figure_id": "fig_q1_coverage",
                "figure_level": "main",
                "section": "Q1",
                "primary_claim": "Q1.1",
                "supporting_claim_ids": [],
                "absorbed_bundles": ["coverage"],
                "width_mm": 160,
                "height_mm": 110,
                "layout": {"mode": "single"},
                "alternatives": [
                    {"atlas": "D54", "reason": "直方图无法表现边界位置"},
                    {"atlas": "D66", "reason": "连续场模板不适合离散矩形"},
                ],
                "panels": [
                    {
                        "panel_id": "hero",
                        "role": "hero",
                        "claim_id": "Q1.1",
                        "atlas": "D115",
                        "bundle": "coverage",
                        "fields": ["a", "b", "overlap_area"],
                        "field_map": {
                            "overlap": {"dict": {"area": "overlap_area"}},
                            "regions": {"list": [{"dict": {"xy": "a"}}, {"dict": {"xy": "b"}}]},
                        },
                        "why": "双矩形真实坐标与公共交叠面积对比",
                    }
                ],
            },
            {
                "figure_id": "fig_q2_response",
                "figure_level": "main",
                "section": "Q2",
                "primary_claim": "Q2.1",
                "supporting_claim_ids": [],
                "absorbed_bundles": ["response"],
                "width_mm": 160,
                "height_mm": height2,
                "layout": {"mode": "single"},
                "alternatives": [
                    {"atlas": "D16", "reason": "柱状图弱化连续时间递减斜率"},
                    {"atlas": "D54", "reason": "分布直方图丢失时间顺序"},
                ],
                "panels": [
                    {
                        "panel_id": "hero",
                        "role": "hero",
                        "claim_id": "Q2.1",
                        "atlas": "D95",
                        "bundle": "response",
                        "fields": ["time", "response"],
                        "field_map": {
                            "series": {
                                "form": "list",
                                "x": "time",
                                "y": ["response"],
                                "label": ["响应 / kg"],
                            }
                        },
                        "panel_rect_mm": [16, 14, 130, 70],
                        "why": "时间响应曲线直接体现增量递减趋势",
                    }
                ],
            },
        ],
    }


def _prepare_director_workspace(root: Path) -> None:
    trial.prepare_workspace(root)
    (root / "figures" / "make_figures.py").write_text(
        "# -*- coding: utf-8 -*-\n"
        "from pathlib import Path\n"
        "def main():\n"
        "    return 0\n",
        encoding="utf-8",
    )
    resolve_context.resolve(root)
    ctx_doc = resolve_context.resolve(root)
    (root / "reports" / "FIGURE_CONTEXT.json").write_text(
        json.dumps(ctx_doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (root / "reports" / "VISUAL_REVIEW.md").write_text(
        "# Visual Review\n\n"
        "- `fig_q1_coverage`: 几何交叠清晰。\n"
        "- `fig_q2_response`: 响应递增但增量递减。\n",
        encoding="utf-8",
    )
    fmap = _make_figure_map()
    (root / "reports" / "figure_map.json").write_text(
        json.dumps(fmap, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    claims = json.loads((root / "reports" / "CLAIMS.json").read_text(encoding="utf-8"))
    build_specs.build(claims, fmap, root / "figures" / "spec", root=root)
    plan_doc = build_panel_plan.build(claims, fmap)
    (root / "reports" / "panel_plan.json").write_text(
        json.dumps(plan_doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )


class FigureReviewPacketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "ws"
        _prepare_director_workspace(self.root)

    def test_write_figure_designs_is_byte_preserving_for_untouched_figures(self):
        render_figure.write_figure_designs(self.root)
        d1 = self.root / "figures" / "design" / "fig_q1_coverage.json"
        d2 = self.root / "figures" / "design" / "fig_q2_response.json"
        self.assertTrue(d1.is_file())
        self.assertTrue(d2.is_file())
        d1_bytes = d1.read_bytes()
        d2_bytes = d2.read_bytes()

        # Modify only fig_q2_response height and rebuild panel_plan
        fmap2 = _make_figure_map(height2=112.0)
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(fmap2, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        claims = json.loads((self.root / "reports" / "CLAIMS.json").read_text(encoding="utf-8"))
        plan_doc = build_panel_plan.build(claims, fmap2)
        (self.root / "reports" / "panel_plan.json").write_text(
            json.dumps(plan_doc, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        render_figure.write_figure_designs(self.root)

        self.assertEqual(d1.read_bytes(), d1_bytes)
        self.assertNotEqual(d2.read_bytes(), d2_bytes)

    def test_single_figure_preview_and_independent_registration(self):
        prev = render_figure.plot(self.root, "fig_q1_coverage", final=False)
        self.assertFalse(prev["registered"])
        self.assertTrue((self.root / prev["image"]).is_file())
        self.assertGreater(len(prev["layout_text"]), 0)
        self.assertFalse((self.root / "figures" / "fig_q1_coverage.png").exists())
        self.assertFalse((self.root / "figures" / "manifest.json").exists())

        res1 = render_figure.plot(
            self.root, "fig_q1_coverage", final=True, caption="矩形交集示意"
        )
        res2 = render_figure.plot(
            self.root, "fig_q2_response", final=True, caption="时间响应曲线"
        )
        self.assertTrue(res1["registered"] and res2["registered"])
        self.assertTrue((self.root / "reports" / "FIGURE_LAYOUT_fig_q1_coverage.json").is_file())
        self.assertTrue((self.root / "reports" / "FIGURE_LAYOUT_fig_q2_response.json").is_file())

        evidence.review(self.root, "fig_q1_coverage", reviewer="tester", note="矩形边界与面积 2.0 一致且可读")
        evidence.review(self.root, "fig_q2_response", reviewer="tester", note="曲线单调递增且标签清晰无遮挡")
        self.assertEqual(evidence.audit(self.root), [])

        fig1_snap = {
            suf: (self.root / f"figures/fig_q1_coverage{suf}").read_bytes()
            for suf in (".pdf", ".svg", ".png", ".meta.json")
        }
        manifest_before = evidence.load(self.root)["figures"]["fig_q1_coverage"]["snapshot"]

        # Re-render ONLY fig_q2_response after changing its height & caption
        fmap2 = _make_figure_map(height2=102.0)
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(fmap2, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        claims = json.loads((self.root / "reports" / "CLAIMS.json").read_text(encoding="utf-8"))
        plan_doc = build_panel_plan.build(claims, fmap2)
        (self.root / "reports" / "panel_plan.json").write_text(
            json.dumps(plan_doc, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        render_figure.plot(
            self.root, "fig_q2_response", final=True, caption="时间响应增量曲线"
        )

        for suf, old_bytes in fig1_snap.items():
            self.assertEqual((self.root / f"figures/fig_q1_coverage{suf}").read_bytes(), old_bytes)
        self.assertEqual(
            evidence.load(self.root)["figures"]["fig_q1_coverage"]["snapshot"],
            manifest_before,
        )

    def test_stale_figure_design_is_caught_by_director_gate_and_review_packet(self):
        render_figure.plot(self.root, "fig_q1_coverage", final=True, caption="矩形交集示意")
        render_figure.plot(self.root, "fig_q2_response", final=True, caption="时间响应曲线")
        evidence.review(self.root, "fig_q1_coverage", reviewer="tester", note="矩形边界与面积 2.0 一致且可读")
        evidence.review(self.root, "fig_q2_response", reviewer="tester", note="曲线单调递增且标签清晰无遮挡")

        fmap2 = _make_figure_map(height2=108.0)
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(fmap2, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.assertEqual(render_figure.stale_figure_designs(self.root), ["fig_q2_response"])
        gate_issues = director_gate.issues(self.root)
        self.assertTrue(any("figure_design stale: fig_q2_response" in msg for msg in gate_issues), gate_issues)

        packet = build_review_packet(self.root)
        self.assertFalse(packet["ok"])
        self.assertEqual(packet["packet_flags"]["stale_design_figures"], ["fig_q2_response"])
        by_id = {f["figure_id"]: f for f in packet["figures"]}
        self.assertTrue(by_id["fig_q2_response"]["design_stale"])
        self.assertFalse(by_id["fig_q1_coverage"]["design_stale"])

    def test_review_packet_extracts_svg_pdf_labels_and_source_data_ranges(self):
        render_figure.plot(self.root, "fig_q1_coverage", final=True, caption="矩形交集示意")
        render_figure.plot(self.root, "fig_q2_response", final=True, caption="时间响应曲线")
        evidence.review(self.root, "fig_q1_coverage", reviewer="tester", note="矩形边界与面积 2.0 一致且可读")
        evidence.review(self.root, "fig_q2_response", reviewer="tester", note="曲线单调递增且标签清晰无遮挡")

        packet = build_review_packet(self.root)
        self.assertTrue(packet["ok"], packet)
        self.assertEqual(packet["packet_flags"]["empty_body_figures"], [])
        self.assertEqual(packet["packet_flags"]["outside_label_figures"], [])

        by_id = {f["figure_id"]: f for f in packet["figures"]}
        q2 = by_id["fig_q2_response"]
        re_info = q2["rendered_evidence"]
        self.assertTrue(re_info["svg_inspected"])
        self.assertTrue(re_info["pdf_inspected"])
        self.assertFalse(re_info["empty_body"])
        self.assertEqual(re_info["outside_pdf_labels"], [])
        self.assertGreaterEqual(re_info["min_pdf_pt"], 7.0)
        self.assertEqual(q2["layout_telemetry"]["outside_text_count"], 0)
        self.assertIn("hero", q2["source_data_summary"])
        ranges = q2["source_data_summary"]["hero"]["numeric_ranges"]
        self.assertEqual(ranges["time"], [0.0, 6.0])
        self.assertEqual(ranges["response"], [0.0, 3.0])

    def test_review_packet_detects_empty_body_and_outside_pdf_labels(self):
        import fitz

        blank_svg = self.root / "tmp" / "blank.svg"
        blank_svg.parent.mkdir(parents=True, exist_ok=True)
        blank_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<text x="10" y="20">Caption Only</text></svg>',
            encoding="utf-8",
        )
        blank_pdf = self.root / "tmp" / "blank.pdf"
        doc = fitz.open()
        doc.new_page(width=200, height=120)
        doc.save(blank_pdf)
        doc.close()

        blank_info = inspect_artifacts(blank_svg, blank_pdf)
        self.assertTrue(blank_info["empty_body"])

        out_pdf = self.root / "tmp" / "outside.pdf"
        doc2 = fitz.open()
        p2 = doc2.new_page(width=200, height=120)
        p2.insert_text((180, 60), "OUTSIDE_TAG", fontsize=12)
        doc2.save(out_pdf)
        doc2.close()

        out_info = inspect_artifacts(None, out_pdf)
        self.assertTrue(
            any("OUT" in lbl for lbl in out_info["outside_pdf_labels"]),
            out_info["outside_pdf_labels"],
        )

    def test_cli_review_packet_writes_output_file(self):
        render_figure.plot(self.root, "fig_q1_coverage", final=True, caption="矩形交集示意")
        render_figure.plot(self.root, "fig_q2_response", final=True, caption="时间响应曲线")
        evidence.review(self.root, "fig_q1_coverage", reviewer="tester", note="矩形边界与面积 2.0 一致且可读")
        evidence.review(self.root, "fig_q2_response", reviewer="tester", note="曲线单调递增且标签清晰无遮挡")

        proc = subprocess.run(
            [
                sys.executable, "-B", "-m", "lib.visualization",
                "--root", str(self.root),
                "review-packet", "--out", "reports/FIGURE_REVIEW_PACKET.json",
            ],
            cwd=PROJECT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out_path = self.root / "reports" / "FIGURE_REVIEW_PACKET.json"
        self.assertTrue(out_path.is_file())
        data = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(len(data["figures"]), 2)

    def test_cross_process_manifest_register_is_lossless(self):
        import concurrent.futures

        for i in range(8):
            p = self.root / "figures" / f"fig_p_{i}.png"
            p.write_bytes(f"PNG-{i}".encode("ascii"))

        script = (
            "import sys; sys.path.insert(0, sys.argv[1]); "
            "from lib.visualization import evidence; "
            "i = int(sys.argv[3]); "
            "evidence.register(sys.argv[2], f'fig_p_{i}', "
            "artifacts=[f'figures/fig_p_{i}.png'], sources=['reports/figure_map.json'], script='figures/make_figures.py', "
            "claim=f'Q1.{i}', caption=f'图 {i}', width_mm=160.0, height_mm=100.0)"
        )

        def _run_one(i):
            return subprocess.run(
                [sys.executable, "-B", "-c", script, str(PROJECT), str(self.root), str(i)],
                capture_output=True, text=True, timeout=60,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(_run_one, range(8)))
        for res in results:
            self.assertEqual(res.returncode, 0, res.stderr)

        manifest = evidence.load(self.root)
        self.assertEqual(sorted(manifest["figures"].keys()), [f"fig_p_{i}" for i in range(8)])
        self.assertFalse((self.root / "figures" / ".manifest.lock").exists())

    def test_render_batch_parallel_isolates_failures_and_writes_board(self):
        board = render_figure.render_batch(
            self.root,
            figure_ids=["fig_q1_coverage", "fig_missing_bad", "fig_q2_response"],
            final=True,
            captions={"fig_q1_coverage": "矩形交集示意", "fig_q2_response": "时间响应曲线"},
            workers=2,
            review_packet=True,
        )
        self.assertFalse(board["ok"])
        self.assertEqual(board["counts"], {"done": 2, "blocked": 1, "total": 3})
        by_id = {c["figure_id"]: c for c in board["cards"]}
        self.assertEqual(by_id["fig_q1_coverage"]["status"], "done")
        self.assertTrue(by_id["fig_q1_coverage"]["registered"])
        self.assertEqual(by_id["fig_q2_response"]["status"], "done")
        self.assertTrue(by_id["fig_q2_response"]["registered"])
        self.assertEqual(by_id["fig_missing_bad"]["status"], "blocked")
        self.assertTrue(by_id["fig_missing_bad"]["error"])
        board_file = self.root / "reports" / "FIGURE_BOARD.json"
        self.assertTrue(board_file.is_file())
        saved = json.loads(board_file.read_text(encoding="utf-8"))
        self.assertEqual(saved["counts"], {"done": 2, "blocked": 1, "total": 3})

    def test_hard_issues_catches_empty_body_and_stale_design_and_wires_into_server_floor(self):
        import importlib.util
        import matplotlib as mpl
        import fitz
        from test_workflow import load_server

        # Legacy workspace without manifest/design passes cleanly
        self.assertEqual(hard_issues(self.root), [])

        render_figure.plot(self.root, "fig_q1_coverage", final=True, caption="矩形交集示意")
        render_figure.plot(self.root, "fig_q2_response", final=True, caption="时间响应曲线")
        evidence.review(self.root, "fig_q1_coverage", reviewer="tester", note="矩形边界与面积 2.0 一致且可读")
        evidence.review(self.root, "fig_q2_response", reviewer="tester", note="曲线单调递增且标签清晰无遮挡")
        self.assertEqual(hard_issues(self.root), [])

        # Overwrite fig_q1_coverage with blank text-only SVG + PDF
        (self.root / "figures" / "fig_q1_coverage.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<text x="10" y="20">Caption Only</text></svg>',
            encoding="utf-8",
        )
        blank_doc = fitz.open()
        blank_doc.new_page(width=200, height=120)
        blank_doc.save(self.root / "figures" / "fig_q1_coverage.pdf")
        blank_doc.close()

        # Also drift figure_map for fig_q2_response
        fmap2 = _make_figure_map(height2=108.0)
        (self.root / "reports" / "figure_map.json").write_text(
            json.dumps(fmap2, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        issues = hard_issues(self.root)
        self.assertTrue(any("figure_empty_body: fig_q1_coverage" in x for x in issues), issues)
        self.assertTrue(any("figure_design stale: fig_q2_response" in x for x in issues), issues)

        # Verify server Stage 8 mechanical floor surfaces figure_empty_body
        (self.root / "config").mkdir(parents=True, exist_ok=True)
        (self.root / "config" / "visualization.json").write_text("{}", encoding="utf-8")
        srv = load_server(self.root)
        srv.audit_figures = lambda root: []
        srv._audit_studio_issues = lambda: []
        srv._check_director_issues = lambda: []
        srv._check_figure_mix_issues = lambda: []
        srv._check_figure_plan_issues = lambda: []
        srv._check_flowchart_issues = lambda: []
        srv._check_roadmap_design_issues = lambda: []
        srv._check_roadmap_renderer_issues = lambda: []
        stage = next(x for x in srv.STAGES if x["id"] == "figreview")
        floor = srv._mechanical_floor(stage)
        self.assertIsNotNone(floor)
        self.assertEqual(floor["target"], "drawio")
        self.assertTrue(
            any("figure_empty_body: fig_q1_coverage" in i.get("evidence", "")
                for i in floor["issues"]),
            floor,
        )

        # Verify D98 / atlas configure(lang) switches typography between zh and en (when local atlas exists)
        d98_path = PROJECT / "skills" / "research-figures" / "atlas" / "figures" / "data" / "透明线框结构图" / "figure.py"
        atlas_dir = PROJECT / "skills" / "research-figures" / "atlas" / "figures" / "data"
        old_sans = list(mpl.rcParams["font.sans-serif"])
        old_size = mpl.rcParams["font.size"]
        try:
            if d98_path.is_file():
                spec = importlib.util.spec_from_file_location("d98_fig", d98_path)
                d98 = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(d98)
                d98.configure("en")
                self.assertEqual(mpl.rcParams["font.sans-serif"][0], "Arial")
                self.assertEqual(mpl.rcParams["font.size"], 7.0)
                d98.configure()
                self.assertEqual(mpl.rcParams["font.sans-serif"][0], "Microsoft YaHei")
                self.assertEqual(mpl.rcParams["font.size"], 9.0)

            if atlas_dir.is_dir():
                hardcoded = [
                    p.parent.name for p in sorted(atlas_dir.glob("*/figure.py"))
                    if 'def configure() -> None:\n    typo = TYPOGRAPHY["zh"]' in p.read_text(encoding="utf-8")
                    or 'def configure() -> None:\r\n    typo = TYPOGRAPHY["zh"]' in p.read_text(encoding="utf-8")
                ]
                self.assertEqual(hardcoded, [], hardcoded)
                sample_path = atlas_dir / "2D 剖切结构图" / "figure.py"
                if sample_path.is_file():
                    s_spec = importlib.util.spec_from_file_location("d_2d_cut", sample_path)
                    s_mod = importlib.util.module_from_spec(s_spec)
                    s_spec.loader.exec_module(s_mod)
                    s_mod.configure("en")
                    self.assertEqual(mpl.rcParams["font.sans-serif"][0], "Arial")
        finally:
            mpl.rcParams["font.sans-serif"] = old_sans
            mpl.rcParams["font.size"] = old_size


if __name__ == "__main__":
    unittest.main()
