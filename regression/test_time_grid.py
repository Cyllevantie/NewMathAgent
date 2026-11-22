"""Strict time grids distinguish delivery requirements from internal integration steps."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from lib.problem_contract.time_grid import check_time_grid, structure_messages


class TimeGridTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.entry = {"id": "timeline", "artifact": "times.json", "axis_column": 1,
                      "window": {"start": 0, "end": 180},
                      "time_grid": {"axis_kind": "output", "kind": "uniform",
                                    "strict": True, "step": 60}}
        self.write_times([0, 60, 120, 180])

    def write_times(self, values):
        (self.root / "times.json").write_text(
            json.dumps({"headers": ["time", "value"], "rows": [[t, 1] for t in values]}),
            encoding="utf-8")

    def check(self):
        return check_time_grid(self.root, self.entry)

    def test_uniform_output_grid_passes(self):
        self.assertEqual(self.check(), [])

    def test_positive_difference_median_cannot_hide_repeated_blocks(self):
        self.write_times([0, 60, 120, 60, 120, 180])
        self.assertTrue(any(item["id"].endswith(".order") for item in self.check()))

    def test_equal_row_count_and_endpoints_do_not_prove_the_grid(self):
        self.write_times([0, 30, 150, 180])
        self.assertTrue(any(item["id"].endswith(".grid") for item in self.check()))

    def test_missing_grid_point_is_reported(self):
        self.write_times([0, 60, 180])
        self.assertTrue(self.check())

    def test_duplicate_and_reverse_axes_are_reported(self):
        for values in ([0, 60, 60, 180], [180, 120, 60, 0]):
            with self.subTest(values=values):
                self.write_times(values)
                self.assertTrue(any(item["id"].endswith(".order") for item in self.check()))

    def test_invalid_actual_cells_are_not_skipped(self):
        for value in (None, "", "bad", True, float("nan"), float("inf")):
            with self.subTest(value=value):
                self.write_times([0, value, 120, 180])
                self.assertTrue(any(item["id"].endswith(".axis") for item in self.check()))

    def test_csv_numeric_text_is_valid(self):
        (self.root / "times.csv").write_text("time,value\n0,1\n60,1\n120,1\n180,1\n", encoding="utf-8")
        self.entry["artifact"] = "times.csv"
        self.assertEqual(self.check(), [])

    def test_ragged_time_row_is_not_dropped(self):
        (self.root / "times.json").write_text(
            json.dumps({"headers": ["time"], "rows": [[0], [], [120], [180]]}), encoding="utf-8")
        self.assertTrue(self.check())

    def test_empty_actual_axis_is_reported(self):
        self.write_times([])
        self.assertTrue(self.check())

    def test_nonuniform_adaptive_integration_passes(self):
        self.entry["time_grid"] = {"axis_kind": "integration", "kind": "adaptive", "strict": True}
        self.write_times([0, .2, 1.8, 17, 180])
        self.assertEqual(self.check(), [])

    def test_adaptive_steps_still_require_monotonicity_when_strict(self):
        self.entry["time_grid"] = {"axis_kind": "integration", "kind": "adaptive", "strict": True}
        self.write_times([0, .2, .2, 17, 180])
        self.assertTrue(self.check())

    def test_axis_purpose_does_not_disable_the_declared_grid(self):
        self.entry["time_grid"]["axis_kind"] = "integration"
        self.write_times([0, 30, 150, 180])
        self.assertTrue(self.check())

    def test_explicit_output_can_be_nonuniform(self):
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "explicit", "strict": True,
                                   "values": [0, 1, 37, 180]}
        self.write_times([0, 1, 37, 180])
        self.assertEqual(self.check(), [])

    def test_explicit_values_can_reference_independent_json(self):
        (self.root / "expected.json").write_text(json.dumps({"times": [0, 2, 180]}), encoding="utf-8")
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "explicit", "strict": True,
                                   "values": {"artifact": "expected.json", "pointer": "/times"}}
        self.write_times([0, 2, 180])
        self.assertEqual(self.check(), [])
        self.write_times([0, 3, 180])
        self.assertTrue(self.check())

    def test_uniform_step_can_reference_independent_json(self):
        (self.root / "expected.json").write_text('{"step":60}', encoding="utf-8")
        self.entry["time_grid"]["step"] = {"artifact": "expected.json", "pointer": "/step"}
        self.assertEqual(self.check(), [])

    def test_declared_expected_axis_cannot_be_duplicate_or_nonfinite(self):
        for values in ([0, 60, 60, 180], [0, None, 180], [0, float("nan"), 180]):
            with self.subTest(values=values):
                self.entry["time_grid"] = {"axis_kind": "output", "kind": "explicit",
                                           "strict": True, "values": values}
                self.assertTrue(self.check())

    def test_strict_is_off_by_default(self):
        del self.entry["time_grid"]["strict"]
        self.write_times([0, 60, 120, 60, 120, 180])
        self.assertEqual(self.check(), [])

    def test_missing_declaration_fields_cannot_hide_behind_strict_false(self):
        for key in ("axis_kind", "kind", "step"):
            with self.subTest(key=key):
                entry = copy.deepcopy(self.entry)
                entry["time_grid"]["strict"] = False
                del entry["time_grid"][key]
                self.assertTrue(structure_messages(entry))

    def test_invalid_enum_and_nonbool_strict_are_reported(self):
        for key, value in (("axis_kind", "future"), ("axis_kind", []),
                           ("kind", "declared"), ("kind", {}), ("strict", "false")):
            with self.subTest(key=key):
                entry = copy.deepcopy(self.entry)
                entry["time_grid"][key] = value
                self.assertTrue(structure_messages(entry))

    def test_tolerance_does_not_mask_duplicates_or_grid_spacing(self):
        self.entry["time_grid"]["tolerance"] = 60
        self.assertTrue(self.check())

    def test_negative_and_nonfinite_step_or_tolerance_are_reported(self):
        for key, values in (("step", [0, -1, True, float("nan")]),
                            ("tolerance", [-1, True, float("inf")])):
            for value in values:
                with self.subTest(key=key, value=value):
                    entry = copy.deepcopy(self.entry)
                    entry["time_grid"][key] = value
                    self.assertTrue(structure_messages(entry))

    def test_window_must_end_on_the_uniform_grid(self):
        self.entry["window"]["end"] = 181
        self.assertTrue(self.check())

    def test_reversed_or_malformed_window_is_a_declaration_error(self):
        for window in (5, {"start": 180, "end": 0}, {"start": 0}):
            with self.subTest(window=window):
                self.entry["window"] = window
                self.entry["time_grid"]["strict"] = False
                self.assertTrue(structure_messages(self.entry))

    def test_reference_cannot_drop_invalid_points_or_use_an_unknown_pointer(self):
        (self.root / "expected.json").write_text('{"times":[0,null,180]}', encoding="utf-8")
        self.entry["time_grid"] = {"axis_kind": "output", "kind": "explicit", "strict": True,
                                   "values": {"artifact": "expected.json", "pointer": "/times"}}
        self.assertTrue(self.check())
        self.entry["time_grid"]["values"]["pointer"] = "/missing"
        self.assertTrue(self.check())

    def test_bad_referenced_step_does_not_fall_back_to_actual_sampling(self):
        (self.root / "expected.json").write_text('{"step":0}', encoding="utf-8")
        self.entry["time_grid"]["step"] = {"artifact": "expected.json", "pointer": "/step"}
        self.assertTrue(self.check())

    def test_tiny_step_is_rejected_by_length_without_allocating_a_grid(self):
        self.entry["time_grid"].update(step=1e-200, tolerance=0)
        self.assertTrue(self.check())

    def test_absent_grid_keeps_the_original_scope(self):
        del self.entry["time_grid"]
        self.write_times([0, 60, 120, 60, 120, 180])
        self.assertEqual(self.check(), [])


if __name__ == "__main__":
    unittest.main()
