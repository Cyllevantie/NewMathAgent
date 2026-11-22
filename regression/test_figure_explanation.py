"""Check model-linked geometry labels and actual explanation object coverage."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT = Path(__file__).resolve().parents[1]
for folder in (PROJECT, PROJECT / "skills/research-figures/director",
               PROJECT / "skills/research-figures/data-figures/scripts"):
    sys.path.insert(0, str(folder))

import figure_text_guard
import language_check
import scene_compiler
import studio
from lib.visualization import explanation, render_facts


class ExplanationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "reports").mkdir()
        (self.root / "reports/ANALYSIS_MODELING_REPORT.md").write_text(
            "The surface is r=R and the centre is r=0.", encoding="utf-8")
        self.anchor = {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "surface is r=R"}
        self.figure = {"figure_id": "geometry", "panels": [{"panel_id": "a"}],
                       "explanation": {"schema_version": 1, "goal": "Identify the surface",
                           "scale_kind": "schematic", "source_anchors": [self.anchor],
                           "views": [{"id": "cross_section", "purpose": "Locate the surface", "panel_ids": ["a"]}],
                           "requirements": [{"id": "surface", "statement": "Surface boundary is visible",
                               "realized_by": [{"panel_id": "a", "object_ids": ["surface"]}]}]}}

    def draw(self):
        fig, ax = plt.subplots(figsize=(4, 3))
        self.addCleanup(lambda: plt.close(fig))
        ax._fma_panel_id = "a"
        scene = {"xlim": [-2, 2], "ylim": [-2, 2], "design": {"axes": False},
                 "objects": [{"id": "surface", "type": "circle", "center": [0, 0], "r": 1,
                              "face": "none", "label": "r=R", "label_pos": [1.3, 0],
                              "label_kind": "boundary", "source_anchor": self.anchor}]}
        studio.geom_panel(ax, scene_compiler.compile_scene(scene), studio.context(PROJECT))
        return fig, ax

    def test_local_schema_and_anchor(self):
        self.assertEqual(explanation.validate(self.figure, self.root), [])
        bad = copy.deepcopy(self.figure)
        bad["explanation"]["schema_version"] = 99
        self.assertTrue(explanation.validate(bad, self.root))
        bad = copy.deepcopy(self.figure)
        bad["explanation"]["requirements"][0]["realized_by"][0]["panel_id"] = "missing"
        self.assertTrue(explanation.validate(bad, self.root))

    def test_bound_label_passes_but_same_data_text_does_not(self):
        fig, ax = self.draw()
        self.assertFalse(figure_text_guard.text_problems(fig, self.root, ""))
        ax.text(0, 1.5, "r=R")
        self.assertTrue(figure_text_guard.text_problems(fig, self.root, ""))

    def test_ascii_policy_and_roadmap_scope(self):
        self.assertTrue(language_check.span_problems("迁移后=源值", "zh", {}))
        self.assertEqual(language_check.span_problems("迁移后＝源值", "zh", {}), [])
        fake = {"figure_kind": "roadmap", "object_id": "node", "label_kind": "boundary",
                "source_anchor": self.anchor, "text": "r=R"}
        self.assertTrue(language_check.span_problems("r=R", "", {}, annotation=fake, root=self.root))

    def test_runtime_coverage_and_missing_view(self):
        fig, _ = self.draw()
        stem = self.root / "figures/geometry"
        stem.parent.mkdir()
        fig.savefig(stem.with_suffix(".pdf"))
        render_facts.write_meta(fig, stem, root=self.root,
                                metadata={"schema_version": 1, "render_facts": {"objects": []}})
        result = explanation.coverage(self.figure, self.root)
        self.assertEqual(result["status"], "PASS", result)
        missing = copy.deepcopy(self.figure)
        missing["explanation"]["requirements"][0]["realized_by"][0]["object_ids"] = ["unwrapped_grid"]
        self.assertEqual(explanation.coverage(missing, self.root)["status"], "FAIL")

    def test_pdf_uses_label_position_and_current_asset(self):
        fig, _ = self.draw()
        stem = self.root / "figures/geometry"
        stem.parent.mkdir()
        pdf = stem.with_suffix(".pdf")
        fig.savefig(pdf)
        render_facts.write_meta(fig, stem, root=self.root)
        self.assertEqual(language_check.pdf_problems(self.root, pdf, ""), [])
        data = json.loads(stem.with_suffix(".meta.json").read_text(encoding="utf-8"))
        data["render_facts"]["artifacts"][pdf.name] = "0" * 64
        stem.with_suffix(".meta.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertTrue(language_check.pdf_problems(self.root, pdf, ""))

    def test_hidden_objects_do_not_satisfy_plan(self):
        fig, ax = self.draw()
        for artist in ax.patches:
            artist.set_visible(False)
        for artist in ax.texts:
            artist.set_visible(False)
        facts = render_facts.collect(fig, self.root)
        self.assertFalse(any(x["visible"] for x in facts["objects"]))


if __name__ == "__main__":
    unittest.main()
