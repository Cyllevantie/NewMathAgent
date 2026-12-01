# -*- coding: utf-8 -*-
"""P2: plan -> declarative IR -> PNG, with no production writes."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from regression.workspace_cases import workspace_case

DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import matplotlib.image as mpimg  # noqa: E402
import numpy as np  # noqa: E402
import check_synthesis_print as PRINT  # noqa: E402
import schematic_ir as S  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402
import render_synth  # noqa: E402
from render_synth import render_ir  # noqa: E402


def _manifest() -> dict:
    return json.loads((PROJECT / P.MANIFEST_REL).read_text(encoding="utf-8"))


def _view(figure_id: str) -> dict:
    return P.build_view(_manifest()["figures"][figure_id])


def _series_view(bundle="signal"):
    return P.build_view({
        "figure_id": bundle,
        "fields": {"time": {"roles": ["time"], "shape": [4], "unit": "s"},
                   "reading": {"roles": ["value"], "shape": [4], "unit": "1"}},
        "structures": [{"kind": "series", "x": "time", "series": ["reading"]}],
    })


def _grid_view():
    return P.build_view({
        "figure_id": "temperature",
        "fields": {
            "distance": {"roles": ["spatial"], "shape": [4], "unit": "cm"},
            "time": {"roles": ["time"], "shape": [5], "unit": "s"},
            "temperature": {"roles": ["value"], "shape": [5, 4], "unit": "°C"},
        },
        "structures": [{"kind": "grid", "x": "distance", "y": "time",
                        "value": "temperature"}],
    })


class SynthesisRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = P.load_profiles(PROJECT)
        cls.grammar = P.load_grammar(PROJECT)

    def ir(self, atlas, source, *, allow_p4=False, **options):
        view = _view(source) if isinstance(source, str) else source
        plan = P.plan(self.profiles[atlas], view, options,
                      self.grammar, allow_p4=allow_p4)
        self.assertNotEqual(plan["mode"], "blocked", plan["missing"])
        return I.build_ir(plan, self.profiles[atlas], claim_id="test",
                          options=options)

    def test_ir_is_deterministic_and_data_specific(self):
        first = self.ir("D69", _series_view())
        second = self.ir("D69", _series_view())
        self.assertEqual(first["id"], second["id"])
        other = self.ir("D69", _series_view("second_signal"))
        self.assertNotEqual(first["id"], other["id"])
        self.assertEqual(first["mark"]["type"], "series_line")

    def test_blocked_plan_cannot_make_an_ir(self):
        plan = P.plan(self.profiles["D06"], _series_view(), {},
                      self.grammar)
        self.assertEqual(plan["mode"], "blocked")
        with self.assertRaises(I.SynthesisError):
            I.build_ir(plan, self.profiles["D06"])

    def test_materialize_matrix(self):
        plan = P.plan(self.profiles["D18"], _grid_view(), {}, self.grammar)
        with tempfile.TemporaryDirectory(prefix="synth_grid_") as td:
            root = Path(td)
            data = root / "figures/data"
            data.mkdir(parents=True)
            np.savez(data / "temperature.npz", distance=np.arange(4),
                     time=np.arange(5), temperature=np.arange(20).reshape(5, 4))
            arrays = I.materialize(plan["bindings"]["matrix"], root,
                                   default_bundle="temperature")
        self.assertEqual(arrays["matrix"].ndim, 2)
        self.assertEqual(len(arrays["rows"]), arrays["matrix"].shape[0])
        self.assertEqual(len(arrays["columns"]), arrays["matrix"].shape[1])

    @workspace_case
    def test_three_real_samples_render(self):
        samples = [
            ("D69", "convergence", {}),
            ("D18", "q1_field",
             {"structure": {"kind": "grid", "value": "T_field"}}),
            ("D08", "q4_material", {}),
        ]
        with tempfile.TemporaryDirectory(prefix="synth_p2_") as td:
            for atlas, figure_id, options in samples:
                with self.subTest(atlas=atlas):
                    ir = self.ir(atlas, figure_id, **options)
                    out = Path(td) / f"{atlas}.png"
                    result = render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 10_000)
                    image = mpimg.imread(out)
                    self.assertGreaterEqual(image.shape[0], 400)
                    self.assertGreaterEqual(image.shape[1], 400)
                    self.assertEqual(result["dpi"], 300)

    @workspace_case
    def test_extended_marks_render(self):
        samples = [
            ("D55", "q4_material", {}),
            ("D77", "q4_factor",
             {"column_groups": ["A", "B"], "n_rows": 2, "n_cols": 2}),
            ("D12", "q1_field",
             {"structure": {"kind": "grid", "value": "C_field"},
              "split_at": 1.5, "n_groups": 3}),
            ("D60", "q4_material", {}),
        ]
        with tempfile.TemporaryDirectory(prefix="synth_p2_ext_") as td:
            for atlas, figure_id, options in samples:
                with self.subTest(atlas=atlas):
                    ir = self.ir(atlas, figure_id, **options)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 8_000)

    @workspace_case
    def test_source_rows_export(self):
        cases = [
            ("D69", "convergence", {}, ["series", "x", "y"]),
            ("D18", "q1_field",
             {"structure": {"kind": "grid", "value": "T_field"}},
             ["row", "column", "value"]),
            ("D08", "q4_material", {}, ["group", "side", "value"]),
            ("D70", "sensitivity", {}, ["label", "value", "low", "high"]),
        ]
        for atlas, figure_id, options, header in cases:
            with self.subTest(atlas=atlas):
                ir = self.ir(atlas, figure_id, **options)
                got_header, rows = I.export_rows(ir, PROJECT)
                self.assertEqual(got_header, header)
                self.assertTrue(rows)
                self.assertTrue(all(len(row) == len(header) for row in rows))

    @workspace_case
    def test_field3d_samples_render(self):
        options = {"quantity": "temperature", "literals": {"level": 30}}
        with tempfile.TemporaryDirectory(prefix="synth_p4_") as td:
            for atlas in ("D01", "D02", "D25", "D26"):
                with self.subTest(atlas=atlas):
                    plan = P.plan(self.profiles[atlas], _view("q1_field"),
                                  options, self.grammar, allow_p4=True)
                    self.assertEqual(plan["mode"], "bind")
                    ir = I.build_ir(plan, self.profiles[atlas],
                                    claim_id="Q1.1", options=options)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 10_000)

    @workspace_case
    def test_p4_waterfall_and_circular_render(self):
        cases = [("D96", "q1_field", {}), ("D74", "q4_effects", {})]
        with tempfile.TemporaryDirectory(prefix="synth_p4b_") as td:
            for atlas, figure_id, options in cases:
                with self.subTest(atlas=atlas):
                    plan = P.plan(self.profiles[atlas], _view(figure_id),
                                  options, self.grammar, allow_p4=True)
                    self.assertEqual(plan["mode"], "bind")
                    ir = I.build_ir(plan, self.profiles[atlas],
                                    claim_id="test", options=options)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 10_000)

    def test_process_steps_row_wrap_connectors(self):
        import matplotlib.pyplot as plt
        from matplotlib.patches import FancyArrowPatch

        def step(index):
            return {"label": f"步骤 {index}",
                    "spec": {"xlim": [-1, 1], "ylim": [-1, 1],
                             "axis": False, "ticks": False}}

        cases = [
            (6, 3, [0.5]),
            (4, 2, [0.5]),
            (5, 3, [0.5]),
            (3, 1, [2 / 3 + 0.01, 1 / 3 + 0.01]),
            (2, 3, []),
        ]
        for count, cols, expected_y in cases:
            with self.subTest(count=count, cols=cols):
                ir = S.build_schematic(
                    "process_steps", template="D125",
                    params={"steps": [step(i) for i in range(count)],
                            "cols": cols})
                fig = plt.figure(figsize=(3, 3))
                ax = fig.add_subplot(111)
                try:
                    render_synth.draw_ir(fig, ax, ir, PROJECT)
                    arrows = [patch for patch in ax.patches
                              if isinstance(patch, FancyArrowPatch)]
                    self.assertEqual(len(arrows), len(expected_y))
                    for arrow, y in zip(arrows, expected_y):
                        self.assertIs(arrow.get_transform(), ax.transAxes)
                        self.assertAlmostEqual(arrow._posA_posB[0][1], y,
                                               places=6)
                finally:
                    plt.close(fig)

    def test_mechanism_schematics_render(self):
        cases = [("incline", "D82"), ("block", "D83"),
                 ("pulley", "D84"), ("cylinder_section", "D99"),
                 ("force_diagram", "D88"), ("flange", "D100"),
                 ("concentric", "D108"), ("nozzle", "D107"),
                 ("quarter_sphere", "D104"), ("spring", "D86"),
                 ("connected_blocks", "D85"), ("cart", "D87"),
                 ("three_force", "D89"), ("polar_rose", "D92"),
                 ("cycloid", "D93"), ("conic_panels", "D90"),
                 ("conic_section", "D91"), ("entity_graph", "D42"),
                 ("cylinder_assembly", "D101"), ("radial_cylinder", "D109"),
                 ("quadric3d", "D94"), ("transparent_cylinder", "D98"),
                 ("oblique_section", "D102"), ("hollow_cylinder", "D103"),
                 ("sphere_assembly", "D105"),
                 ("quarter_sphere_section", "D106"),
                 ("region_overlap", "D115"), ("coverage_layout", "D116"),
                 ("sector_region", "D117"), ("route_map", "D118"),
                 ("geometry_construction", "D119"),
                 ("axonometric_sketch", "D129"), ("process_steps", "D125"),
                 ("graph_count", "D145")]
        with tempfile.TemporaryDirectory(prefix="synth_schematic_") as td:
            for kind, template in cases:
                with self.subTest(kind=kind):
                    ir = S.build_schematic(kind, template=template,
                                           claim_id="demo")
                    self.assertTrue(I.validate_ir(ir)["ok"])
                    out = Path(td) / f"{kind}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    # PNG 字节数只作“确实画了东西”的烟测；边距/字体差异会让
                    # 合法小图的字节数在 8k 附近抖动，别用它卡渲染质量。
                    self.assertGreater(out.stat().st_size, 7_000)
                    header, rows = I.export_rows(ir, PROJECT)
                    self.assertEqual(header, ["kind"])
                    self.assertEqual(rows, [[kind]])

    @workspace_case
    def test_category_marks_render(self):
        cases = [
            ("D14", "q4_effects", "lollipop"),
            ("D15", "convergence", "step"),
            ("D16", "q4_material", "grouped_bar"),
            ("D68", "sensitivity", "dot_grid"),
            ("D71", "q4_effects", "dot_rank"),
            ("D72", "q4_effects", "bar_label"),
        ]
        with tempfile.TemporaryDirectory(prefix="synth_cat_") as td:
            for atlas, figure_id, mark_type in cases:
                with self.subTest(atlas=atlas):
                    plan = P.plan(self.profiles[atlas], _view(figure_id), {},
                                  self.grammar)
                    self.assertNotEqual(plan["mode"], "blocked", plan["missing"])
                    ir = I.build_ir(plan, self.profiles[atlas], claim_id="test")
                    self.assertEqual(ir["mark"]["type"], mark_type)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 8_000)
                    header, rows = I.export_rows(ir, PROJECT)
                    self.assertTrue(header and rows)

    @workspace_case
    def test_p4_bars3d_density_and_front_render(self):
        cases = [
            ("D73", "q1_field", {}, "bars3d"),
            ("D97", "q1_field", {}, "density_contour"),
            ("D66", "q1_field",
             {"literals": {"level": 30}, "quantity": "temperature"}, "field"),
        ]
        with tempfile.TemporaryDirectory(prefix="synth_p4c_") as td:
            for atlas, figure_id, options, mark_type in cases:
                with self.subTest(atlas=atlas):
                    plan = P.plan(self.profiles[atlas], _view(figure_id),
                                  options, self.grammar, allow_p4=True)
                    self.assertNotEqual(plan["mode"], "blocked", plan["missing"])
                    ir = I.build_ir(plan, self.profiles[atlas],
                                    claim_id="test", options=options)
                    self.assertEqual(ir["mark"]["type"], mark_type)
                    out = Path(td) / f"{atlas}.png"
                    render_ir(ir, PROJECT, out)
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 10_000)

    @workspace_case
    def test_field_waterfall_keeps_its_grid_profile_mark(self):
        ir = self.ir("D03", "q2_moist_field")
        self.assertEqual(ir["mark"]["type"], "grid_profiles")
        header, rows = I.export_rows(ir, PROJECT)
        self.assertEqual(header, ["x", "profile", "value"])
        self.assertTrue(rows)

    @workspace_case
    def test_print_gate_rejects_single_value_groups(self):
        ir = self.ir("D36", "q4_effects")
        issues = PRINT._check_one(ir, PROJECT, self.profiles["D36"])
        self.assertTrue(any("4" in issue for issue in issues), issues)

    @workspace_case
    def test_p4_grouped_circular_bars_render(self):
        options = {"group_labels": ["Q3", "Q4"]}
        plan = P.plan(self.profiles["D74"], _view("sensitivity"), options,
                      self.grammar, allow_p4=True)
        self.assertEqual(plan["mode"], "synthesize")
        ir = I.build_ir(plan, self.profiles["D74"], claim_id="R2",
                        options=options)
        self.assertEqual(ir["mark"]["variant"], "grouped")
        header, rows = I.export_rows(ir, PROJECT)
        self.assertEqual(header, ["group", "label", "value"])
        self.assertEqual({row[0] for row in rows}, {"Q3", "Q4"})
        self.assertEqual(PRINT._check_one(ir, PROJECT, self.profiles["D74"]), [])
        with tempfile.TemporaryDirectory(prefix="synth_p4circ_") as td:
            out = Path(td) / "D74.png"
            render_ir(ir, PROJECT, out)
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 10_000)

    @workspace_case
    def test_p4_new_marks_export_source_rows(self):
        bars = self.ir("D73", "q1_field", allow_p4=True)
        self.assertEqual(I.export_rows(bars, PROJECT)[0],
                         ["row", "column", "value"])
        density = self.ir("D97", "q1_field", allow_p4=True)
        header, rows = I.export_rows(density, PROJECT)
        self.assertEqual(header, ["x", "y"])
        self.assertGreater(len(rows), 100)
        front = self.ir("D66", "q1_field", allow_p4=True,
                        literals={"level": 30}, quantity="temperature")
        self.assertEqual(front["mark"]["front"], "front")
        self.assertEqual(I.export_rows(front, PROJECT)[0],
                         ["x", "y", "value"])

    def test_claim_labels_and_units_override_field_names(self):
        ir = self.ir("D73", _grid_view(), allow_p4=True,
                     labels={"x": "月份", "y": "年份", "z": "温度"},
                     units={"z": "℃"})
        self.assertEqual(ir["mark"]["labels"],
                         {"x": "月份", "y": "年份", "z": "温度"})
        self.assertEqual(ir["mark"]["units"]["z"], "℃")

    def test_grouped_bars3d_requires_and_uses_a_group_matrix(self):
        view = {
            "bundle": "d75_fixture",
            "fields": {
                "variable1": {"roles": {"group"}, "shape": [3], "unit": "",
                              "arity": "array"},
                "variable2": {"roles": {"group"}, "shape": [2], "unit": "",
                              "arity": "array"},
                "values": {"roles": {"value"}, "shape": [2, 3], "unit": "",
                           "arity": "matrix"},
                "groups": {"roles": {"group"}, "shape": [2, 3], "unit": "",
                           "arity": "matrix"},
            },
            "structures": [{"kind": "matrix", "row": "variable2",
                            "column": "variable1", "matrix": "values"}],
            "series_count": 0,
            "warnings": [],
        }
        plan = P.plan(self.profiles["D75"], view, {}, self.grammar,
                      allow_p4=True)
        self.assertNotEqual(plan["mode"], "blocked", plan["missing"])
        ir = I.build_ir(plan, self.profiles["D75"], claim_id="test")
        self.assertEqual(ir["mark"]["type"], "bars3d_grouped")
        fixture = {
            "variable1": ["a", "b", "c"],
            "variable2": ["r1", "r2"],
            "values": [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]],
            "groups": [[0, 1, 2], [1, 2, 0]],
        }
        with mock.patch.object(I, "_bundle", return_value=fixture), \
                mock.patch.object(I.D, "_bundle", return_value=fixture):
            header, rows = I.export_rows(ir, PROJECT)
            self.assertEqual(header, ["row", "column", "value", "group"])
            self.assertEqual(len(rows), 6)
            with tempfile.TemporaryDirectory(prefix="synth_p4d_") as td:
                out = Path(td) / "D75.png"
                render_ir(ir, PROJECT, out)
                self.assertTrue(out.is_file())
                self.assertGreater(out.stat().st_size, 10_000)

    def test_ir_validation(self):
        ir = self.ir("D69", _series_view())
        self.assertTrue(I.validate_ir(ir)["ok"])
        bad = json.loads(json.dumps(ir))
        bad["id"] = "synth:line:tampered"
        self.assertFalse(I.validate_ir(bad)["ok"])
        missing_ref = json.loads(json.dumps(ir))
        missing_ref["mark"]["binding"] = "missing"
        self.assertFalse(I.validate_ir(missing_ref)["ok"])
        wrong_family = json.loads(json.dumps(ir))
        wrong_family["mark"]["type"] = "bars3d"
        self.assertFalse(I.validate_ir(wrong_family)["ok"])

    @workspace_case
    def test_print_gate_flags_a_dense_scatter_matrix(self):
        ok_ir = self.ir("D69", _series_view())
        self.assertEqual(
            PRINT._check_one(ok_ir, PROJECT, self.profiles["D69"]), [])
        dense_ir = self.ir("D20", "q1_profiles")
        issues = PRINT._check_one(dense_ir, PROJECT, self.profiles["D20"])
        self.assertTrue(any("scatter_matrix" in issue for issue in issues))

    def test_ir_keeps_provenance(self):
        ir = self.ir("D69", _series_view())
        self.assertEqual(ir["provenance"]["template"], "D69")
        self.assertEqual(ir["provenance"]["claim_id"], "test")
        self.assertTrue(ir["provenance"]["plan_reasons"])


if __name__ == "__main__":
    unittest.main()
