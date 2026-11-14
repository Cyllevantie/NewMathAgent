# -*- coding: utf-8 -*-
"""Derived views are pure transforms with hashes and a rerun check."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "skills/research-figures/data-figures/scripts"))

import derive_views as D  # noqa: E402
import check_derived_data as C  # noqa: E402


class DeriveViewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "figures" / "data").mkdir(parents=True)
        np.savez_compressed(
            self.root / "figures/data/b1.npz",
            t=np.arange(6.0), y=np.array([1.0, 2, 3, 4, 5, 6]),
            g=np.array(["a", "a", "b", "b", "c", "c"]),
            x=np.arange(4.0), y2=np.arange(3.0),
            z=np.arange(12.0).reshape(3, 4))

    def test_aggregate_by_group(self):
        entry = D.derive(self.root, "mean", "aggregate", "b1:y",
                         {"by": "b1:g", "method": "mean"})
        self.assertEqual(entry["op"], "aggregate")
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["value"]), [1.5, 3.5, 5.5])
        self.assertEqual(C.check(self.root)["issues"], [])

    def test_slice_and_normalize(self):
        D.derive(self.root, "part", "slice", "b1:y", {"start": 1, "stop": 4})
        D.derive(self.root, "norm", "normalize", "b1:y", {"mode": "max"})
        with np.load(self.root / "figures/data/derived/part.npz") as npz:
            self.assertEqual(list(npz["value"]), [2.0, 3.0, 4.0])
        with np.load(self.root / "figures/data/derived/norm.npz") as npz:
            self.assertAlmostEqual(float(npz["value"][-1]), 1.0)
        self.assertEqual(C.check(self.root)["issues"], [])

    def test_threshold_crossing(self):
        np.savez_compressed(self.root / "figures/data/b1.npz",
                            t=np.arange(6.0), y=np.array([6.0, 5, 4, 3, 2, 1]),
                            g=np.array(["a", "a", "b", "b", "c", "c"]))
        D.derive(self.root, "cross", "threshold_crossing", "b1:y",
                 {"level": 3.5, "axis": 0})
        with np.load(self.root / "figures/data/derived/cross.npz") as npz:
            self.assertEqual(int(npz["index"]), 3)
            self.assertTrue(bool(npz["crossed"]))


    def test_profiles_from_grid(self):
        entry = D.derive(self.root, "prof", "profiles", "b1:z",
                         {"x": "b1:x", "y": "b1:y2", "axis": 0, "n": 2})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["profile_0"]), [0.0, 1.0, 2.0, 3.0])
            self.assertEqual(list(npz["profile_1"]), [8.0, 9.0, 10.0, 11.0])
            self.assertEqual(list(npz["label"]), ["0", "2"])

    def test_points_and_groups(self):
        entry = D.derive(self.root, "pts", "points", "b1:z",
                         {"x": "b1:x", "n": 6})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["points"].shape[1], 2)
            self.assertLessEqual(npz["points"].shape[0], 6)
        entry = D.derive(self.root, "grp", "groups", "b1:z", {"axis": 0})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(len(npz["group"]), 12)
            self.assertEqual(len(npz["value"]), 12)

    def test_paired_and_panels(self):
        entry = D.derive(self.root, "pair", "paired", "b1:y",
                         {"other": "b1:t"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["before"]), [1, 2, 3, 4, 5, 6])
            self.assertEqual(list(npz["after"]), [0, 1, 2, 3, 4, 5])
        entry = D.derive(self.root, "pan", "panels", "b1:y",
                         {"sources": ["b1:y", "b1:t"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(len(npz["panel"]), 12)


    def test_events_interval_rank(self):
        entry = D.derive(self.root, "ev", "events", "b1:y",
                         {"level": 4.5, "time": "b1:t", "label": "中心"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["event"]), ["中心"])
            self.assertEqual(float(npz["time"][0]), 0.0)
        entry = D.derive(self.root, "iv", "interval", "b1:y", {"by": "b1:g"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["labels"]), ["a", "b", "c"])
            self.assertEqual(list(npz["values"]), [1.5, 3.5, 5.5])
        entry = D.derive(self.root, "rk", "rank", "b1:y", {"by": "b1:g"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["labels"]), ["c", "b", "a"])

    def test_correlation_composition(self):
        entry = D.derive(self.root, "cor", "correlation", "b1:y",
                         {"sources": ["b1:y", "b1:t"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["matrix"].shape, (2, 2))
            self.assertAlmostEqual(float(npz["matrix"][0, 1]), 1.0)
        entry = D.derive(self.root, "cmp", "composition", "b1:y",
                         {"by": "b1:g"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["label"]), ["a", "b", "c"])
            self.assertAlmostEqual(float(npz["share"].sum()), 1.0)

    def test_front_gradient_phase(self):
        entry = D.derive(self.root, "fr", "front", "b1:z",
                         {"x": "b1:x", "y": "b1:y2", "level": 5.5})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["mask_boundary"].shape[1], 2)
        entry = D.derive(self.root, "gr", "gradient", "b1:z",
                         {"x": "b1:x", "y": "b1:y2"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["u"].shape, (3, 4))
            self.assertEqual(npz["v"].shape, (3, 4))
        entry = D.derive(self.root, "ph", "phase", "b1:y",
                         {"x": "b1:y", "y": "b1:t"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["path"].shape, (6, 2))

    def test_unknown_op_is_rejected(self):
        with self.assertRaises(ValueError):
            D.derive(self.root, "bad", "simulate", "b1:y", {})

    def test_changed_output_is_caught(self):
        D.derive(self.root, "mean", "aggregate", "b1:y",
                 {"by": "b1:g", "method": "mean"})
        path = self.root / "figures/data/derived/mean.npz"
        np.savez_compressed(path, value=np.array([9.0, 9.0, 9.0]),
                            label=np.array(["a", "b", "c"]))
        self.assertTrue(C.check(self.root)["issues"])

    def test_changed_source_is_caught(self):
        D.derive(self.root, "mean", "aggregate", "b1:y",
                 {"by": "b1:g", "method": "mean"})
        np.savez_compressed(self.root / "figures/data/b1.npz",
                            t=np.arange(6.0), y=np.arange(6.0),
                            g=np.array(["a", "a", "b", "b", "c", "c"]))
        issues = C.check(self.root)["issues"]
        self.assertTrue(any("source" in issue for issue in issues))

    def test_columns_assembles_sources_and_derived_columns(self):
        entry = D.derive(self.root, "assembled", "columns", "b1:t", {
            "sources": ["b1:t", "b1:y"],
            "derived": [{"source": "b1:y", "op": "difference",
                         "params": {"other": "b1:t"}, "prefix": "d_"}]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["t"]), [0, 1, 2, 3, 4, 5])
            self.assertEqual(list(npz["d_value"]), [1, 1, 1, 1, 1, 1])
        self.assertEqual(C.check(self.root)["issues"], [])

    def test_events_op_accepts_multiple_sources(self):
        entry = D.derive(self.root, "events2", "events", "b1:y", {
            "sources": ["b1:y", "b1:y"], "time": "b1:t", "level": 2.5,
            "labels": ["a", "b"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["event"]), ["a", "b"])
            self.assertEqual(list(npz["time"]), [0.0, 0.0])

    def test_front_op_exposes_split_curve_columns(self):
        entry = D.derive(self.root, "front", "front", "b1:z", {
            "x": "b1:x", "level": 4.0})
        with np.load(self.root / entry["path"]) as npz:
            for key in ("front_x", "front_y", "mask_x", "mask_y"):
                self.assertIn(key, npz.files)
            self.assertEqual(npz["front"].shape[1], 2)

    def test_concat_and_signed_bounds(self):
        entry = D.derive(self.root, "joined", "concat", "b1:y", {
            "sources": ["b1:y", "b1:y"], "groups": ["a", "b"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["value"])[:3], [1, 2, 3])
            self.assertEqual(list(npz["group"])[:3], ["a", "a", "a"])
        entry = D.derive(self.root, "bounds", "signed_bounds", "b1:y", {})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["low"]), [0, 0, 0, 0, 0, 0])
            self.assertEqual(list(npz["high"]), [1, 2, 3, 4, 5, 6])

    def test_offset_subtracts_a_literal(self):
        entry = D.derive(self.root, "offset", "offset", "b1:y", {"value": 1.0})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["value"]), [0, 1, 2, 3, 4, 5])

    def test_abs_and_matrix_view(self):
        entry = D.derive(self.root, "abs", "abs", "b1:y", {})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["value"]), [1, 2, 3, 4, 5, 6])
        entry = D.derive(self.root, "mv", "matrix_view", "b1:z", {
            "x": "b1:x", "y": "b1:y2", "n_rows": 2, "n_cols": 3,
            "scale": 10.0, "encodings": True, "side": True,
            "groups": ["低", "高"], "row_format": "%.1f",
            "col_format": "%.2f"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(npz["matrix"].shape, (2, 3))
            self.assertEqual(list(npz["rows"]), ["0.0", "2.0"])
            self.assertEqual(list(npz["columns"]), ["0.00", "2.00", "3.00"])
            self.assertEqual(npz["side_values"].shape, (2,))
            self.assertEqual(set(npz["column_groups"]), {"低", "高"})
            self.assertEqual(npz["size"].shape, (2, 3))
            self.assertAlmostEqual(float(npz["matrix"][0, 0]), 0.0)
            self.assertAlmostEqual(float(npz["matrix"][0, 2]), 30.0)

    def test_band_means(self):
        entry = D.derive(self.root, "bands", "band_means", "b1:y", {
            "by": "b1:t", "n_bands": 2, "sources": ["b1:y"],
            "scales": [2.0]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(list(npz["labels"]), ["0–2", "3–5"])
            self.assertEqual(list(npz["series_0"]), [4.0, 10.0])

    def test_concat_truncates_labels(self):
        entry = D.derive(self.root, "short", "concat", "b1:y", {
            "sources": ["b1:y", "b1:y"], "groups": ["a", "b"],
            "label_sources": ["b1:t", "b1:t"], "label_max": 1})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(set(npz["label"]), {"0", "1", "2", "3", "4", "5"})

    def test_split_groups_makes_two_sides(self):
        entry = D.derive(self.root, "split", "split_groups", "b1:z", {
            "x": "b1:x", "axis": 0, "n": 2, "split_at": 2.0,
            "sides": ["left", "right"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(set(npz["side"]), {"left", "right"})
            self.assertEqual(set(npz["group"]), {"0", "2"})
            self.assertEqual(npz["value"].size, 8)

    def test_features_and_interval_panels(self):
        split = D.derive(self.root, "splitb", "split_groups", "b1:z", {
            "x": "b1:x", "y": "b1:y2", "axis": 0, "n": 2,
            "split_at": 2.0, "sides": ["左", "右"], "balanced": True})
        entry = D.derive(self.root, "feat", "features", "derived/splitb:value", {
            "group": "derived/splitb:group", "side": "derived/splitb:side"})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(len(npz["feature"]), 4)
            self.assertEqual(len(npz["a"]), 4)
            self.assertEqual(len(npz["b"]), 4)
            self.assertEqual(set(npz["feature"]), {"0", "2"})
            self.assertIn("series_0_a", npz.files)
        entry = D.derive(self.root, "panels", "interval_panels", "b1:z", {
            "sources": ["b1:z", "b1:z"], "by": "b1:y2",
            "n_windows": 2, "panels": ["A", "B"]})
        with np.load(self.root / entry["path"]) as npz:
            self.assertEqual(set(npz["panel"]), {"A", "B"})
            self.assertEqual(len(npz["labels"]), 4)
            self.assertTrue(np.all(npz["low"] <= npz["values"]))
            self.assertTrue(np.all(npz["values"] <= npz["high"]))


if __name__ == "__main__":
    unittest.main()
