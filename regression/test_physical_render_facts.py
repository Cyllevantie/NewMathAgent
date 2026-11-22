"""Independent geometry exports and final-placement typography checks."""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import fitz
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills/research-figures/director"
PHYSICAL = PROJECT / "skills/7Route-diagram/assets/physical3d"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

from render_scene import render


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


STYLE = module("physical_facts_style", PHYSICAL / "style3d.py")
SOLID = module("physical_facts_solid", PHYSICAL / "solid3d.py")
QA = module("physical_facts_qa", PHYSICAL / "qa_physical3d.py")


class PhysicalRenderFactsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "reports").mkdir()
        (self.root / "reports/ANALYSIS_MODELING_REPORT.md").write_text(
            "Surface boundary: r=R.", encoding="utf-8")
        self.anchor = {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "r=R"}
        self.addCleanup(plt.close, "all")

    def read_meta(self, stem):
        return json.loads((self.root / f"{stem}.meta.json").read_text(encoding="utf-8"))

    def scene(self):
        return {"xlim": [-2, 2], "ylim": [-2, 2], "objects": [
            {"id": "body", "type": "circle", "center": [0, 0], "r": 1},
            {"id": "boundary", "type": "text", "at": [0, 1.4], "text": "r=R",
             "label_kind": "boundary", "source_anchor": self.anchor}]}

    def test_independent_scene_writes_actual_objects(self):
        render(self.scene(), self.root / "scene.pdf", width_mm=100, height_mm=80,
               tight=False, root=self.root)
        meta = self.read_meta("scene")
        self.assertEqual(meta["schema_version"], 2)
        self.assertTrue(meta["fixed_canvas"])
        ids = {row["object_id"] for row in meta["render_facts"]["objects"]}
        self.assertTrue({"body", "boundary"} <= ids)
        self.assertTrue(meta["render_facts"]["labels"])

    def test_preview_does_not_guess_workspace_from_output_directory(self):
        render(self.scene(), self.root / "preview.png", width_mm=100, height_mm=80)
        meta = self.read_meta("preview")
        self.assertFalse(meta["fixed_canvas"])
        self.assertEqual(meta["render_scope"], "preview")
        self.assertEqual(meta["render_facts"]["labels"], [])

    def test_delivery_scene_rejects_tight_canvas_before_writing(self):
        target = self.root / "bad.pdf"
        with self.assertRaisesRegex(ValueError, "固定画布"):
            render(self.scene(), target, root=self.root)
        self.assertFalse(target.exists())

    def test_route_a_writes_non_overridable_actual_artist_facts(self):
        fig, ax = plt.subplots(figsize=(3, 2))
        circle = Circle((0.5, 0.5), 0.2)
        circle.set_gid("body")
        ax.add_patch(circle)
        STYLE.save(fig, "wire", self.root, dpi=90, metadata={
            "schema_version": 900, "render_facts": {"objects": [{"object_id": "fake"}]}})
        meta = self.read_meta("wire")
        self.assertEqual(meta["schema_version"], 2)
        ids = {row["object_id"] for row in meta["render_facts"]["objects"]}
        self.assertIn("body", ids)
        self.assertNotIn("fake", ids)

    def test_route_a_fixed_width_preserves_existing_interface(self):
        fig, ax = plt.subplots(figsize=(3, 2))
        ax.plot([0, 1], [0, 1])
        pdf, png = STYLE.save_fixed(fig, "fixed", self.root, 100, dpi=70)
        self.assertTrue(pdf.is_file())
        self.assertTrue(png.is_file())
        self.assertAlmostEqual(self.read_meta("fixed")["width_mm"], 100)

    def test_route_a_collects_actual_three_dimensional_artists(self):
        fig = plt.figure(figsize=(3, 3))
        ax = fig.add_subplot(projection="3d")
        STYLE.setup_ax(ax, xlim=(-2, 2), ylim=(-2, 2), zlim=(0, 3))
        STYLE.half_cyl(ax, 1, 0, 2)
        STYLE.ring(ax, 1, 2)
        STYLE.annotate3d(ax, (0, 0, 2), "axis", xytext=(8, 8))
        STYLE.save(fig, "wire3d", self.root, dpi=70)
        objects = self.read_meta("wire3d")["render_facts"]["objects"]
        self.assertTrue(objects)
        self.assertTrue(any(item["visible"] and item["bbox_pt"] for item in objects))

    def test_route_b_reuses_scene_records_and_collects_actual_labels(self):
        scene = SOLID.Scene(SOLID.Camera())
        scene.cylinder(1, 0, 2, segments=12, name="body")
        scene.label((1, 0, 1), "r=R", offset=(14, 0), auto=False,
                    name="boundary", label_kind="boundary", source_anchor=self.anchor)
        fig, ax = plt.subplots(figsize=(4, 3))
        scene.fit(ax)
        scene.draw(ax, fig)
        scene.save(fig, "solid", self.root, dpi=80, root=self.root)
        details = json.loads((self.root / "solid.scene.json").read_text(encoding="utf-8"))
        self.assertEqual(details["faces"], len(scene.faces))
        self.assertEqual(details["projection"], "orthographic")
        meta = self.read_meta("solid")
        self.assertEqual(meta["scene"], "solid.scene.json")
        objects = meta["render_facts"]["objects"]
        self.assertTrue(any(item["object_id"].startswith("body") for item in objects))
        self.assertTrue(any(item["object_id"] == "boundary" for item in objects))
        self.assertEqual(meta["render_facts"]["labels"][0]["text"], "r=R")

    def test_route_b_does_not_invent_objects_without_draw(self):
        scene = SOLID.Scene()
        scene.cylinder(1, 0, 2, segments=12)
        fig = plt.figure(figsize=(2, 2))
        scene.save(fig, "not_drawn", self.root, dpi=60, write_json=False)
        self.assertEqual(self.read_meta("not_drawn")["render_facts"]["objects"], [])


class PlacementFontTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def pdf(self, size=10, *, text=True):
        path = self.root / "drawing.pdf"
        doc = fitz.open()
        page = doc.new_page(width=180 / 25.4 * 72, height=80 / 25.4 * 72)
        if text:
            page.insert_text((20, 40), "boundary", fontsize=size)
        doc.save(path)
        doc.close()
        return path

    def test_five_point_label_fails_at_actual_placement(self):
        result = QA.check_pdf(self.pdf(5), "Helvetica", 180, placed_width_mm=163.2)
        self.assertFalse(result["ok"])
        self.assertEqual(result["info"]["font_check"], "FAIL")
        self.assertAlmostEqual(result["info"]["placed_min_font_pt"], 5 * 163.2 / 180,
                               places=6)

    def test_adequate_final_size_passes(self):
        result = QA.check_pdf(self.pdf(10), "Helvetica", 180, placed_width_mm=163.2)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["info"]["font_check"], "PASS")

    def test_scale_uses_pdf_width_rather_than_declared_design_width(self):
        result = QA.check_pdf(self.pdf(8), "Helvetica", 90, placed_width_mm=180)
        self.assertAlmostEqual(result["info"]["placement_scale"], 1, places=6)
        self.assertEqual(result["info"]["font_check"], "PASS")

    def test_missing_placement_remains_explicitly_unverified(self):
        result = QA.check_pdf(self.pdf(5), "Helvetica", 180)
        self.assertTrue(result["ok"])
        self.assertEqual(result["info"]["font_check"], "UNVERIFIED")
        self.assertNotIn("placed_min_font_pt", result["info"])

    def test_no_text_cannot_certify_font_size(self):
        result = QA.check_pdf(self.pdf(text=False), None, 180, placed_width_mm=160)
        self.assertFalse(result["ok"])
        self.assertEqual(result["info"]["font_check"], "UNVERIFIED")

    def test_invalid_placement_width_is_rejected(self):
        path = self.pdf()
        for width in (0, -1, float("nan"), float("inf")):
            with self.subTest(width=width):
                result = QA.check_pdf(path, None, 180, placed_width_mm=width)
                self.assertFalse(result["ok"])

    def test_cli_accepts_placed_width_and_reports_failure(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = QA.main(["--pdf", str(self.pdf(5)), "--placed-width-mm", "163.2"])
        self.assertEqual(code, 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["parts"]["pdf"]["info"]["font_check"], "FAIL")


if __name__ == "__main__":
    unittest.main()
