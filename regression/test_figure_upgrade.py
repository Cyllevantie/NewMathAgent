"""Integration checks for figure contracts, polish requests and actual PDF placement."""
import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pymupdf as fitz

from regression import test_figure_explanation as EX
PROJECT = EX.PROJECT
import sys
sys.path.insert(0, str(PROJECT / "skills/research-figures"))
from lib.visualization import explanation, placement, polish_queue, render_facts
import studio
from director import build_specs


class FigureUpgradeTests(unittest.TestCase):
    setUp = EX.ExplanationTests.setUp
    draw = EX.ExplanationTests.draw
    def test_explanation_is_checked_and_serialized(self):
        figure = copy.deepcopy(self.figure)
        figure.update(primary_claim="C1", figure_level="support")
        figure["panels"] = [{"panel_id": "a", "role": "mechanism", "claim_id": "C1",
                              "atlas": "custom:scene", "why": "Explain the boundary",
                              "scene": {"objects": [{"id": "surface", "type": "circle", "r": 1}]}}]
        paths = build_specs.build({"claims": [{"claim_id": "C1"}]}, {"figures": [figure]},
                                  self.root / "figures/spec", root=self.root)
        self.assertEqual(json.loads(paths[0].read_text())["explanation"], figure["explanation"])
        figure["explanation"]["schema_version"] = 2
        with self.assertRaises(ValueError):
            build_specs.build({"claims": [{"claim_id": "C1"}]}, {"figures": [figure]},
                              self.root / "figures/spec", root=self.root)

    def test_malformed_explanation_never_silently_disappears(self):
        for bad in (None, [], {"schema_version": True}, {"schema_version": 1, "scale_kind": []}):
            figure = {**self.figure, "explanation": bad}
            self.assertTrue(explanation.validate(figure, self.root))

    def test_polish_is_validated_without_scheduling(self):
        self.assertEqual(polish_queue.check(self.root)["status"], "NOT_APPLICABLE")
        queue = {"schema_version": 1, "generated_by": "8Figure-gate", "figures": {
            "geometry": [{"id": "P1", "category": "diagram", "severity": "soft",
                          "evidence": "Extra right margin", "fix": "Move legend", "recheck": "Inspect PNG"}]}}
        (self.root / "reports/figure_map.json").write_text(
            json.dumps({"figures": [{"figure_id": "geometry"}]}), encoding="utf-8")
        path = self.root / polish_queue.REL
        path.write_text(json.dumps(queue), encoding="utf-8")
        self.assertEqual(polish_queue.check(self.root)["status"], "PASS")
        queue["figures"]["geometry"][0]["severity"] = "hard"
        path.write_text(json.dumps(queue), encoding="utf-8")
        self.assertEqual(polish_queue.check(self.root)["status"], "FAIL")

    def test_malformed_label_and_queue_values_report_without_crashing(self):
        for field in ("figure_kind", "label_kind"):
            annotation = {"text": "r=R", "figure_kind": "geometry", "label_kind": "boundary",
                          "object_id": "surface", "source_anchor": self.anchor, field: []}
            self.assertFalse(render_facts.annotation_valid(self.root, annotation))
        (self.root / "reports/figure_map.json").write_text("[]", encoding="utf-8")
        (self.root / polish_queue.REL).write_text(json.dumps({"schema_version": 1,
            "generated_by": "8Figure-gate", "figures": {"geometry": [{"id": "P1",
            "category": "diagram", "severity": [], "evidence": "x", "fix": "x", "recheck": "x"}]}}), encoding="utf-8")
        self.assertEqual(polish_queue.check(self.root)["status"], "FAIL")

    def test_fv_component_returns_actual_regions_and_grid(self):
        fig, ax = plt.subplots(figsize=(7, 4))
        self.addCleanup(lambda: plt.close(fig))
        ax._fma_panel_id = "a"
        ctx = studio.context(PROJECT)
        with studio.style(ctx):
            studio.radial_fv_pair(ax, ctx, n_actual=80, n_display=12)
            facts = render_facts.collect(fig, self.root)
        names = {o["object_id"] for o in facts["objects"]}
        self.assertTrue({"center_cv", "interior_cv", "surface_cv", "unwrapped_grid", "cell_faces"} <= names)
        self.assertTrue(any("80" in t.get_text() and "12" in t.get_text() for t in ax.texts))
        with self.assertRaises(ValueError):
            studio.radial_fv_strip(ax, studio.context(PROJECT), n_actual=80, n_display=12, schematic=False)

    def test_explicit_panel_headings_align_after_axes_aspect_adjustment(self):
        from director.render_panels import render_bound

        ctx = studio.context(PROJECT, template="zh/cumcm-latex", width_mm=160)
        # This test isolates heading alignment; a wider synthetic canvas keeps
        # the separate canvas-overflow guard from masking the alignment check.
        fig = plt.figure(figsize=(200 / 25.4, 90 / 25.4))
        self.addCleanup(lambda: plt.close(fig))
        titles = ["圆截面", "径向网格"]
        panels = [
            {"panel_id": panel, "atlas": atlas, "rect_mm": [x, 15, 65, 61],
             "data": {}, "options": {"panel_title": title}}
            for panel, atlas, x, title in zip(("a", "b"), ("D130", "D131"), (25, 115), titles)
        ]
        left, right = render_bound(fig, panels, root=PROJECT, width_mm=200, height_mm=90, ctx=ctx)
        self.assertGreater(abs(left.get_position().y1 - right.get_position().y1), 0.05)
        renderer = fig.canvas.get_renderer()
        self.assertEqual([ax.get_title(loc="left") for ax in (left, right)], titles)
        boxes = [ax._left_title.get_window_extent(renderer) for ax in (left, right)]
        self.assertAlmostEqual(boxes[0].y0, boxes[1].y0, delta=0.5)

    def test_panel_letters_only_for_heterogeneous_three_plus(self):
        from director.render_panels import _needs_panel_letters

        two = [{"claim_id": "Q1", "fields": ["x"]}, {"claim_id": "Q2", "fields": ["x"]}]
        homogeneous = [{"claim_id": "Q1", "fields": ["x"]} for _ in range(4)]
        heterogeneous = [{"claim_id": f"Q{i}", "fields": ["x"]} for i in range(3)]
        self.assertFalse(_needs_panel_letters(two))
        self.assertFalse(_needs_panel_letters(homogeneous))
        self.assertTrue(_needs_panel_letters(heterogeneous))

    def test_panel_heading_letter_is_not_duplicated(self):
        from director import render_panels

        ctx = studio.context(PROJECT, template="zh/cumcm-latex", width_mm=160)
        fig, ax = plt.subplots(figsize=(4, 3))
        self.addCleanup(lambda: plt.close(fig))
        render_panels._place_panel_heading(
            ax, "A. 圆截面", (10, 10, 60, 40), 100, 100, ctx, letter="A")
        self.assertEqual(ax.get_title(loc="left"), "A. 圆截面")
        with self.assertRaises(ValueError):
            render_panels._place_panel_heading(
                ax, "B. 圆截面", (10, 10, 60, 40), 100, 100, ctx, letter="A")

    def test_standalone_atlas_keeps_legacy_render_and_text_rules(self):
        source = PROJECT / "skills/research-figures"
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "skills/research-figures"
            for rel in ("data-figures/scripts", "data-figures/assets", "atlas/atlas_runtime",
                        "atlas/atlas_lib/visualization", "atlas/config", "atlas/assets"):
                shutil.copytree(source / rel, skill / rel,
                                ignore=shutil.ignore_patterns("__pycache__", "color_previews"))
            program = dedent(r"""
                import importlib.util
                import json
                import sys
                from pathlib import Path

                import matplotlib
                matplotlib.use("Agg")
                import matplotlib.pyplot as plt

                root = Path.cwd()
                sys.path.insert(0, str(root))
                # Windows pywin32 ships a namespace package named ``lib``;
                # only reject a ``lib`` that resolves under the copied root.
                lib_spec = importlib.util.find_spec("lib")
                assert lib_spec is None or not any(
                    Path(location).resolve().is_relative_to(root.resolve())
                    for location in (lib_spec.submodule_search_locations or [])
                )
                from atlas_runtime import studio
                from language_check import pdf_problems

                assert studio.charts.__name__ == "atlas_lib.visualization.charts"
                ctx = studio.context(root, template="english")
                claim = {"claim_id": "C1", "statement": "The profile decreases",
                         "claim_type": "spatial_pattern", "evidence_shape": "series",
                         "evidence_refs": ["profile"], "falsifier": "The profile increases"}
                studio.save_claims(root, [claim])
                claims_path = root / "reports/CLAIMS.json"
                saved = claims_path.read_bytes()
                assert json.loads(saved)["claims"][0]["claim_id"] == "C1"
                for extension in ("event", "evidence_sets", "robustness"):
                    try:
                        studio.save_claims(root, [{**claim, extension: {}}])
                    except ValueError as err:
                        assert extension in str(err) and "完整项目" in str(err)
                    else:
                        raise AssertionError(f"Expected {extension} to require the full project")
                    assert claims_path.read_bytes() == saved
                (root / "figures").mkdir()
                (root / "figures/draw.py").write_text("# Render source.\n", encoding="utf-8")
                args = dict(sources=["config/visualization.json"], script="figures/draw.py",
                            claim="A comparison of the geometry", caption="Geometry",
                            meta={"schema_version": 2, "render_facts": {"objects": ["fake"]}})
                with studio.style(ctx) as settings:
                    fig, (ax, strip) = plt.subplots(1, 2, figsize=(7, 4))
                    studio.geom_panel(ax, {"regions": [{"kind": "circle", "r": 1}]}, ctx)
                    studio.radial_fv_strip(strip, ctx, n_cells=8, show_env=False,
                                           n_actual=None, n_display=None, schematic=True,
                                           label_annotations=None)
                    try:
                        studio.radial_fv_strip(strip, ctx, n_actual=8)
                    except ValueError as err:
                        assert "n_actual" in str(err) and "完整项目" in str(err)
                    else:
                        raise AssertionError("Expected an actual grid count to require the full project")
                    label = ax.text(0, 0, "r=R")
                    try:
                        studio.save_figure(fig, root, "geometry", ctx, settings, **args)
                    except ValueError as err:
                        assert "r=R" in str(err)
                    else:
                        raise AssertionError("An unbound equation passed the legacy text guard")
                    label.remove()
                    entry = studio.save_figure(fig, root, "geometry", ctx, settings, **args)
                assert (root / "figures/geometry.pdf").exists()
                assert len(entry["artifacts"]) == 3
                assert not pdf_problems(root, root / "figures/geometry.pdf")
                meta = json.loads((root / "figures/geometry.meta.json").read_text(encoding="utf-8"))
                assert meta["schema_version"] == 1
                assert "render_facts" not in meta
            """)
            proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", program],
                                  cwd=skill / "atlas", encoding="utf-8", capture_output=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_save_figure_cannot_accept_caller_object_facts(self):
        (self.root / "config").mkdir()
        shutil.copy2(PROJECT / "config/visualization.json", self.root / "config/visualization.json")
        (self.root / "figures").mkdir()
        (self.root / "figures/draw.py").write_text("# Figure source.\n", encoding="utf-8")
        fig, _ = self.draw()
        ctx = studio.context(PROJECT)
        with studio.style(ctx) as settings:
            studio.save_figure(fig, self.root, "geometry", ctx, settings,
                               sources=["reports/ANALYSIS_MODELING_REPORT.md"], script="figures/draw.py",
                               claim="The surface boundary", caption="Boundary location",
                               meta={"schema_version": 1, "objects": [{"object_id": "fake"}],
                                     "render_facts": {"objects": [{"object_id": "fake"}]}})
        meta = json.loads((self.root / "figures/geometry.meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["schema_version"], 2)
        self.assertNotIn("objects", meta)
        self.assertTrue(meta["render_facts"]["objects"])
        self.assertNotIn("fake", str(meta["render_facts"]["objects"]))

    def test_transparent_and_axes_clipped_lines_are_not_visible_coverage(self):
        fig, ax = plt.subplots()
        self.addCleanup(lambda: plt.close(fig))
        ax.set(xlim=(0, 1), ylim=(0, 1))
        transparent, = ax.plot([0.2, 0.8], [0.2, 0.8], color=(1, 0, 0, 0))
        outside, = ax.plot([1.1, 1.2], [0.2, 0.8])
        render_facts.record_object(ax, "transparent", [transparent])
        render_facts.record_object(ax, "outside", [outside])
        facts = render_facts.collect(fig, self.root)
        self.assertFalse(any(row["visible"] for row in facts["objects"]))

    def test_deleted_artist_cannot_satisfy_explanation(self):
        fig, ax = plt.subplots()
        self.addCleanup(lambda: plt.close(fig))
        line, = ax.plot([0, 1], [0, 1])
        render_facts.record_object(ax, "removed", [line])
        line.remove()
        self.assertFalse(render_facts.collect(fig, self.root)["objects"][0]["visible"])

    def test_copied_render_metadata_is_rejected(self):
        fig, _ = self.draw()
        stem = self.root / "figures/other"
        stem.parent.mkdir()
        fig.savefig(stem.with_suffix(".pdf"))
        render_facts.write_meta(fig, stem, root=self.root)
        shutil.copyfile(stem.with_suffix(".meta.json"), stem.with_name("geometry.meta.json"))
        self.assertEqual(explanation.coverage(self.figure, self.root)["status"], "FAIL")


class PlacementTests(unittest.TestCase):
    def test_compiled_scaling_and_actual_small_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            asset = fitz.open()
            page = asset.new_page(width=360, height=240)
            for xy, text in [((30, 35), "Surface boundary"), ((210, 80), "Interior cell"),
                             ((70, 190), "Radial coordinate"), ((210, 210), "Centre cell")]:
                page.insert_text(xy, text, fontsize=10)
            figure_pdf = root / "figure.pdf"
            asset.save(figure_pdf)
            paper = fitz.open()
            out = paper.new_page(width=600, height=800)
            out.show_pdf_page(fitz.Rect(70, 150, 250, 270), asset, 0)
            paper_pdf = root / "paper.pdf"
            paper.save(paper_pdf)
            result = placement.measure(figure_pdf, paper_pdf, min_font_pt=8)
            self.assertEqual(result["status"], "FAIL", result)
            self.assertAlmostEqual(result["placements"][0]["scale"], 0.5, places=3)
            self.assertAlmostEqual(result["placements"][0]["actual_min_font_pt"], 5, places=3)
            self.assertEqual(placement.measure(figure_pdf, paper_pdf, min_font_pt=4)["status"], "PASS")
            paper.close()
            asset.close()

    def test_unknown_placement_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("figure", "paper"):
                doc = fitz.open()
                doc.new_page().insert_text((30, 30), "Only one anchor")
                doc.save(root / f"{name}.pdf")
                doc.close()
            self.assertEqual(placement.measure(root / "figure.pdf", root / "paper.pdf")["status"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
