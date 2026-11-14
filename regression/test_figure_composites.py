# -*- coding: utf-8 -*-
"""合成图层的回归：一张图按图计、被吸收 bundle 不再重复出图。

这里钉四件容易回退的事：
  · 合成图按**图**计一次视觉家族，不按面板数累加预算；
  · ``composite_plan.json`` 里 absorbed_bundles 的 spec 不再单独统计/渲染；
  · 合成图没有自己的 bundle，但仍要逐一来料 bundle 验锁；
  · 默认图库的 id 与 ⑦ SKILL 的说明保持同一套。
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
SCRIPTS = PROJECT / "skills/research-figures/data-figures/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

try:
    import matplotlib
    matplotlib.use("Agg")
    import studio
    import figure_lock
    import check_figure_mix
    import composites
except ImportError as exc:                       # pragma: no cover
    studio = None
    IMPORT_ERROR = str(exc)
else:
    IMPORT_ERROR = ""


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


@unittest.skipIf(studio is None, f"scientific stack missing: {IMPORT_ERROR}")
class CompositeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        config = json.loads((PROJECT / "config/visualization.json")
                            .read_text(encoding="utf-8"))
        _write_json(self.root / "config/visualization.json", config)

    def _spec(self, fid: str, recipes) -> None:
        _write_json(self.root / "figures" / "spec" / f"{fid}.json", {
            "schema_version": 2,
            "figure_id": fid,
            "claim": "演示 claim。",
            "statistics": {},
            "data": {"path": f"figures/data/{fid}.npz"},
            "panels": [{"id": chr(ord("a") + i), "recipe": r}
                       for i, r in enumerate(recipes)],
        })

    def test_figure_counts_once_per_family_and_skips_absorbed(self):
        self._spec("q1_profiles", ["profiles", "profiles"])
        _write_json(self.root / "figures" / "manifest.json",
                   {"schema_version": 1, "figures": {}})
        _write_json(self.root / "figures" / "DATA_MANIFEST.json", {"figures": {}})
        _write_json(self.root / "figures" / "composite_plan.json", {
            "composites": [{
                "id": "mix_demo",
                "panels": [
                    {"id": "a", "recipe": "grouped_bars", "family": "bar",
                     "bundle": "q1_profiles"},
                    {"id": "b", "recipe": "profiles", "family": "line",
                     "bundle": "q1_profiles"},
                ],
            }],
            "absorbed_bundles": {"q1_profiles": "mix_demo"},
        })
        result = check_figure_mix.check(self.root)
        self.assertEqual(result["line_panels"], 1)
        self.assertEqual(result["bar_panels"], 1)
        self.assertFalse(any("q1_profiles" in issue for issue in result["issues"]))

    def test_lock_provenance_follows_composite_sources(self):
        (self.root / "results").mkdir()
        (self.root / "results/q1.json").write_text('{"ok": true}', encoding="utf-8")
        r = np.linspace(0, 1, 8)
        studio.save_data(
            self.root, "q1_profiles",
            {"r": r, "C": np.exp(-r)},
            claims=["C1"],
            sources=["results/q1.json"],
            structures=[{"kind": "series", "x": "r", "series": "C"}],
            statistics={"unit": "演示"},
            field_roles={"r": ["x"], "C": ["series", "value"]},
        )
        _write_json(self.root / "figures" / "composite_plan.json", {
            "composites": [{"id": "mix_demo",
                            "panels": [{"id": "a", "bundle": "q1_profiles"}]}],
            "absorbed_bundles": {"q1_profiles": "mix_demo"},
        })
        self.assertEqual(figure_lock.verify_one(self.root, "mix_demo"), [])
        # Tamper with the source bundle: the composite must report a contract
        # issue instead of silently passing on a missing lock of its own.
        bundle = self.root / "figures" / "data" / "q1_profiles.npz"
        bundle.write_bytes(bundle.read_bytes() + b"x")
        kinds = {i["kind"] for i in figure_lock.verify_one(self.root, "mix_demo")}
        self.assertIn("contract", kinds)

    def test_the_default_gallery_is_gone(self):
        self.assertFalse(hasattr(composites, "GALLERY"),
                         "默认九图库已删除；合成只走 composite_plan v2")
        skill = (PROJECT / "skills/7Route-diagram/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("render_composites.py", skill)
        self.assertIn("composite_plan.json", skill)

    def test_no_v2_plan_does_not_scaffold(self):
        self._spec("q1_profiles", ["profiles"])
        self.assertEqual(composites.render(self.root, write_plan=False), ([], {}),
                         "没有 v2 计划时不应再从 spec 自动生成 starter")

    def test_family_mapping_for_custom_panels(self):
        self.assertEqual(composites._family({"recipe": "dot_interval"}), "dot")
        self.assertEqual(composites._family({"recipe": "trend-line"}), "line")
        self.assertEqual(composites._family({"recipe": "boxplot"}), "distribution")
        self.assertTrue(composites._is_heavy({"recipe": "correlation-heatmap"}))
        self.assertTrue(composites._has_colorbar({"recipe": "correlation-heatmap"}))
        self.assertEqual(composites._family({"recipe": "grouped_bars"}), "bar")
        self.assertEqual(composites._family({"recipe": "custom",
                                             "role": "sensitivity"}), "sensitivity")
        self.assertEqual(composites._family({"recipe": "custom",
                                             "role": "convergence"}), "convergence")

    def _make_bundle(self, fid: str) -> None:
        (self.root / "results").mkdir(exist_ok=True)
        (self.root / "results/x.json").write_text("{}", encoding="utf-8")
        r = np.linspace(0, 1, 8)
        studio.save_data(
            self.root, fid, {"r": r, "C": np.exp(-r), "C2": np.exp(-2 * r)},
            claims=["C1"], sources=["results/x.json"],
            structures=[{"kind": "series", "x": "r", "series": "C"}],
            statistics={"unit": "演示"},
            field_roles={"r": ["x"], "C": ["series", "value"],
                         "C2": ["series", "value"]},
        )

    def _free_panel(self, pid: str, bundle_id: str) -> dict:
        return {"id": pid, "bundle": bundle_id, "recipe": "profiles",
                "fields": ["r", "C", "C2"],
                "field_mapping": {"x": "r", "series": ["C", "C2"]},
                "options": {"series_labels": [pid, pid + "b"],
                            "xlabel": "r", "ylabel": "C"}}

    def test_free_plan_renders_panels_from_two_bundles(self):
        self._make_bundle("ba")
        self._make_bundle("bb")
        plan = {"schema_version": 2, "absorbed_bundles": {},
                "composites": [{"id": "mix_demo", "claim": "演示合成。",
                                "caption": "演示合成。", "width_mm": 160,
                                "height_mm": 90, "absorbed": ["ba", "bb"],
                                "panels": [self._free_panel("a", "ba"),
                                           self._free_panel("b", "bb")]}]}
        _write_json(self.root / "figures" / "composite_plan.json", plan)
        _write_json(self.root / "figures" / "manifest.json",
                   {"schema_version": 1, "figures": {}})
        results, absorbed = composites.render(self.root, write_plan=True)
        self.assertEqual(results[0]["status"], "ok", results[0].get("error"))
        self.assertTrue((self.root / "figures/mix_demo.png").is_file())
        self.assertEqual(absorbed, {"ba": "mix_demo", "bb": "mix_demo"})
        saved = json.loads((self.root / "figures" / "composite_plan.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(saved["schema_version"], 2)

    def test_free_plan_rejects_more_than_four_panels(self):
        spec = {"id": "too_many", "claim": "x", "caption": "x",
                "absorbed": [], "panels": [self._free_panel(str(i), "ba")
                                           for i in range(5)]}
        with self.assertRaises(ValueError) as ctx:
            composites._render_declarative(self.root, spec)
        self.assertIn("1–4", str(ctx.exception))

    def test_heavy_panel_in_four_up_still_lays_out(self):
        panels = [{"id": "a", "recipe": "field_heatmap"},
                  {"id": "b", "recipe": "profiles"},
                  {"id": "c", "recipe": "grouped_bars"},
                  {"id": "d", "recipe": "dot_interval"}]
        boxes = composites._auto_boxes(panels, 160.0, 100.0)
        self.assertEqual(len(boxes), 4)

    def test_two_heavy_panels_layout_side_by_side(self):
        panels = [{"id": "a", "recipe": "field_heatmap"},
                  {"id": "b", "recipe": "surface3d"}]
        boxes = composites._auto_boxes(panels, 160.0, 100.0)
        self.assertLess(boxes[0][0] + boxes[0][2], boxes[1][0])

    def test_two_panel_both_sides_must_be_rich(self):
        bundle = {"r": np.linspace(0, 1, 4), "C": np.linspace(1, 0, 4),
                  "C2": np.linspace(1, 0.2, 4),
                  "cats": ["a", "b", "c"], "vals": [1.0, 2.0, 3.0],
                  "m": [1.0, 2.0], "p": [2.0, 3.0]}
        single = {"recipe": "profiles", "fields": ["r", "C"],
                  "field_mapping": {"x": "r", "series": ["C"]}}
        two = {"recipe": "profiles", "fields": ["r", "C", "C2"],
               "field_mapping": {"x": "r", "series": ["C", "C2"]}}
        dot = {"recipe": "dot_interval", "fields": ["cats", "vals"],
               "field_mapping": {"labels": "cats", "values": "vals"}}
        dumbbell = {"recipe": "paired_dumbbell", "fields": ["m", "p"],
                    "field_mapping": {"before": "m", "after": "p"}}
        self.assertFalse(composites._is_rich(single, bundle))
        self.assertTrue(composites._is_rich(two, bundle))
        self.assertTrue(composites._is_rich(dot, bundle))
        self.assertTrue(composites._is_rich(dumbbell, bundle))

    def test_heavy_panel_gets_a_hero_box(self):
        panels = [{"id": "a", "recipe": "profiles"},
                  {"id": "b", "recipe": "annotated_heatmap"}]
        boxes = composites._auto_boxes(panels, 160.0, 100.0)
        hero = boxes[1]
        share = (hero[2] * hero[3]) / (160.0 * 100.0)
        self.assertGreaterEqual(share, 0.28)
        self.assertTrue(hero[2] >= 0.5 * 160.0 or hero[3] >= 0.5 * 100.0)
        # 轻面板仍占另一侧，不是 2×2 的一格
        self.assertGreater(boxes[0][2] * boxes[0][3], 0.15 * 160.0 * 100.0)

    def test_two_panels_stay_side_by_side(self):
        boxes = composites._auto_boxes(
            [{"id": "a", "recipe": "profiles"}, {"id": "b", "recipe": "profiles"}],
            160.0, 100.0)
        self.assertEqual(round(boxes[0][1], 3), round(boxes[1][1], 3))
        self.assertEqual(round(boxes[0][3], 3), round(boxes[1][3], 3))
        self.assertLess(boxes[0][0] + boxes[0][2], boxes[1][0])

    def test_three_panels_have_no_flat_strip(self):
        panels = [{"id": str(i), "recipe": "profiles"} for i in range(3)]
        boxes = composites._auto_boxes(panels, 160.0, 100.0)
        for box in boxes:
            self.assertLess(box[2], 0.85 * 160.0)
            self.assertGreater(box[3], 0.20 * 100.0)

    def test_four_light_panels_still_pack(self):
        panels = [{"id": str(i), "recipe": "profiles"} for i in range(4)]
        boxes = composites._auto_boxes(panels, 160.0, 100.0)
        self.assertEqual(len(boxes), 4)
        self.assertEqual(len({(round(b[0]), round(b[1])) for b in boxes}), 4)

if __name__ == "__main__":
    unittest.main()
