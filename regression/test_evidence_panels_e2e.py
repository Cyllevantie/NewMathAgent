# -*- coding: utf-8 -*-
"""End-to-end: bundle -> render_bound -> save_figure for an evidence panel."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(PROJECT), str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from atlas_runtime import studio  # noqa: E402
from director import custom_panels, render_panels  # noqa: E402


class EvidencePanelEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "config").mkdir()
        shutil.copy(PROJECT / "config" / "visualization.json",
                    self.root / "config" / "visualization.json")
        (self.root / "reports").mkdir()
        (self.root / "reports" / "FIGURE_CONTEXT.json").write_text(json.dumps({
            "schema_version": 1, "template": "zh/cumcm-latex",
            "language": "zh", "width_mm": 160.0, "height_mm": 100.0,
            "dpi": 300, "font": "Microsoft YaHei",
        }, ensure_ascii=False), encoding="utf-8")
        (self.root / "figures" / "data").mkdir(parents=True)
        (self.root / "figures" / "evidence_demo.py").write_text(
            "# fixture renderer\n", encoding="utf-8")
        np.savez(self.root / "figures" / "data" / "b1.npz",
                 categories=np.array(["湿球帽", "变物性"]),
                 values=np.array([63.12, 57.75]),
                 baseline=np.array(57.75),
                 low=np.array([62.9, 57.6]),
                 high=np.array([63.3, 57.9]))

    def test_render_and_save_ablation(self):
        ctx = studio.context(self.root)
        spec = {
            "panel_id": "a", "role": "hero", "atlas": "custom:ablation",
            "bundle": "b1",
            "field_map": {"categories": "categories", "values": "values",
                          "baseline": "baseline", "low": "low", "high": "high"},
            "fields": ["categories", "values", "baseline"],
            "rect_mm": [20.0, 14.0, 132.0, 76.0],
            "why": "同条件下逐项关闭模块，直接读每个变体的 t_dry 与区间。",
        }
        with studio.style(ctx, width_mm=160) as settings:
            fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                                constrained=False)
            try:
                render_panels.render_bound(
                    fig, [spec], root=self.root, project_root=self.root,
                    width_mm=160, height_mm=100)
                bundle = studio._translate_bundle(
                    dict(np.load(self.root / "figures" / "data" / "b1.npz")), ctx)
                data = custom_panels.bind_custom(
                    "custom:ablation", spec["field_map"], bundle)
                header, rows = custom_panels.export_rows("custom:ablation", data)
                studio.save_figure(
                    fig, self.root, "evidence_ablation", ctx, settings,
                    sources=["figures/data/b1.npz"],
                    script="figures/evidence_demo.py",
                    claim="C1", caption="同条件消融",
                    source_data={"a": (header, rows)},
                    meta={"intervals": "low/high 由 bundle 给出",
                          "exclusions": "无"})
            finally:
                plt.close(fig)
        for suffix in (".png", ".pdf", ".svg"):
            self.assertTrue((self.root / "figures" /
                             f"evidence_ablation{suffix}").is_file(), suffix)
        self.assertTrue((self.root / "figures" / "source_data" /
                         "evidence_ablation__a.csv").is_file())
        manifest = json.loads((self.root / "figures" / "manifest.json")
                              .read_text(encoding="utf-8"))
        entry = manifest["figures"]["evidence_ablation"]
        self.assertEqual(entry["auto_issues"], [])

    def test_custom_panel_honors_color_family(self):
        ctx = studio.context(self.root)
        field_map = {"categories": "categories", "values": "values",
                     "baseline": "baseline", "low": "low", "high": "high"}
        bundle = studio._translate_bundle(
            dict(np.load(self.root / "figures" / "data" / "b1.npz")), ctx)
        data = custom_panels.bind_custom("custom:ablation", field_map, bundle)
        spec = {
            "panel_id": "a", "role": "hero", "atlas": "custom:ablation",
            "data": data, "color_family": "C6", "color_scope": "category",
            "rect_mm": [20.0, 14.0, 132.0, 76.0],
            "why": "同条件下逐项关闭模块，直接读每个变体的 t_dry 与区间。",
        }
        with studio.style(ctx, width_mm=160):
            fig = studio.canvas(ctx, width_mm=160, height_mm=100,
                                constrained=False)
            try:
                axes = render_panels.render(fig, [spec], ctx=ctx,
                                            width_mm=160, height_mm=100)
                colors = {mcolors.to_hex(rgba).lower()
                          for collection in axes[0].collections
                          for rgba in collection.get_facecolors()
                          if len(rgba) == 4 and rgba[3] > 0}
                self.assertIn("#0072b2", colors)
            finally:
                plt.close(fig)


if __name__ == "__main__":
    unittest.main()
