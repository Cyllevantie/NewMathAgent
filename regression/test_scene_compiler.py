# -*- coding: utf-8 -*-
"""Prototype: high-level scene -> geometry kernel -> render."""
from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DIRECTOR = PROJECT / "skills" / "research-figures" / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))

import geom_design as D  # noqa: E402
import geometry_kernel as G  # noqa: E402
import scene_compiler as C  # noqa: E402
import synthesis_candidates as SC  # noqa: E402
import synthesis_ir as I  # noqa: E402
from render_scene import render  # noqa: E402
from render_synth import render_ir  # noqa: E402


class GeometryKernelTests(unittest.TestCase):
    def test_circle_circle_intersections(self):
        points = G.circle_circle_intersections((0, 0), 5, (6, 0), 5)
        self.assertEqual(len(points), 2)
        for x, y in points:
            self.assertAlmostEqual(x, 3.0)
            self.assertAlmostEqual(abs(y), 4.0)

    def test_polygon_clip_area(self):
        a = [(0, 0), (2, 0), (2, 2), (0, 2)]
        b = [(1, 1), (3, 1), (3, 3), (1, 3)]
        clipped = G.clip_polygon(a, b)
        self.assertAlmostEqual(G.polygon_area(clipped), 1.0)

    def test_line_line_intersection(self):
        point = G.line_line_intersection((0, 0), (2, 2), (0, 2), (2, 0))
        self.assertAlmostEqual(point[0], 1.0)
        self.assertAlmostEqual(point[1], 1.0)

    def test_circumcircle(self):
        circle = G.circumcircle((0, 0), (2, 0), (0, 2))
        self.assertIsNotNone(circle)
        center, radius = circle
        self.assertAlmostEqual(center[0], 1.0)
        self.assertAlmostEqual(center[1], 1.0)
        self.assertAlmostEqual(radius, math.sqrt(2.0))

    def test_tangent_points(self):
        points = G.tangent_points((5, 0), (0, 0), 3)
        self.assertEqual(len(points), 2)
        for x, y in points:
            self.assertAlmostEqual(x, 1.8)
            self.assertAlmostEqual(abs(y), 2.4)

    def test_polygon_boolean_areas(self):
        a = [(0, 0), (2, 0), (2, 2), (0, 2)]
        b = [(1, 1), (3, 1), (3, 3), (1, 3)]
        union = G.polygon_boolean(a, b, "union")
        intersection = G.polygon_boolean(a, b, "intersection")
        difference = G.polygon_boolean(a, b, "difference")
        self.assertAlmostEqual(sum(G.polygon_area(x) for x in union), 7.0)
        self.assertAlmostEqual(sum(G.polygon_area(x) for x in intersection), 1.0)
        self.assertAlmostEqual(sum(G.polygon_area(x) for x in difference), 3.0)

    def test_difference_from_hole_region(self):
        objects = {
            "O": {"type": "polygon",
                  "points": [[0, 0], [4, 0], [4, 4], [0, 4]]},
            "H": {"type": "polygon",
                  "points": [[1.5, 1.5], [2.5, 1.5],
                             [2.5, 2.5], [1.5, 2.5]]},
            "A": {"type": "difference", "of": ["O", "H"]},
            "C1": {"type": "polygon",
                   "points": [[0.2, 0.2], [0.8, 0.2],
                              [0.8, 0.8], [0.2, 0.8]]},
            "C2": {"type": "polygon",
                   "points": [[1.8, 1.8], [2.2, 1.8],
                              [2.2, 2.2], [1.8, 2.2]]},
            "C3": {"type": "polygon",
                   "points": [[2.2, 2.2], [3.0, 2.2],
                              [3.0, 3.0], [2.2, 3.0]]},
        }
        loops = G.difference_objects(["A", "C1"], objects)
        area = sum(G.signed_area(loop) for loop in loops)
        self.assertAlmostEqual(area, 16.0 - 1.0 - 0.36, places=6)
        loops = G.difference_objects(["A", "C2"], objects)
        area = sum(G.signed_area(loop) for loop in loops)
        self.assertAlmostEqual(area, 15.0, places=6)
        with self.assertRaises(G.BooleanGeometryError):
            G.difference_objects(["A", "C3"], objects)

    def test_polygon_boolean_hole_returns_ring(self):
        outer = G.circle_polygon((0, 0), 3)
        inner = G.circle_polygon((0, 0), 1)
        loops = G.polygon_boolean(outer, inner, "difference")
        self.assertEqual(len(loops), 2)
        areas = sorted(G.signed_area(loop) for loop in loops)
        self.assertLess(areas[0], 0.0)
        self.assertGreater(abs(areas[0]), 3.0)
        self.assertGreater(areas[1], 28.0)

    def test_line_circle_intersections(self):
        points = G.line_circle_intersections((-5, 0), (5, 0), (0, 0), 2)
        self.assertEqual(len(points), 2)
        self.assertAlmostEqual(points[0][0], -2.0)
        self.assertAlmostEqual(points[1][0], 2.0)
        segment = G.line_circle_intersections(
            (0, 0), (1, 0), (0, 0), 2, segment=True)
        self.assertEqual(segment, [])

    def test_perpendicular_foot(self):
        foot = G.perpendicular_foot((1, 3), (0, 0), (4, 0))
        self.assertAlmostEqual(foot[0], 1.0)
        self.assertAlmostEqual(foot[1], 0.0)

    def test_clip_halfplane_keeps_the_left_side(self):
        square = [(0, 0), (2, 0), (2, 2), (0, 2)]
        left = G.clip_halfplane(square, (1, 0), (1, 1))
        right = G.clip_halfplane(square, (1, 0), (1, -1))
        self.assertAlmostEqual(G.polygon_area(left), 2.0)
        self.assertAlmostEqual(G.polygon_area(right), 2.0)
        self.assertEqual(G.clip_halfplane(square, (5, 0), (5, -1)), [])

    def test_seven_cells_partition_the_disk(self):
        sites = G.ring_sites((0, 0), 1130.0, 6, 90.0)
        disk = G.circle_polygon((0, 0), 1800.0, 180)
        cells = G.voronoi_cells(sites, disk)
        self.assertEqual([index for index, _ in cells], [0, 1, 2, 3, 4, 5, 6])
        total = sum(G.polygon_area(cell) for _, cell in cells)
        expected = G.polygon_area(disk)
        self.assertAlmostEqual(total, expected, delta=1e-9 * expected)

    def test_centre_cell_is_a_hexagon(self):
        sites = G.ring_sites((0, 0), 1130.0, 6, 90.0)
        centre = dict(G.voronoi_cells(
            sites, G.circle_polygon((0, 0), 1800.0)))[0]
        self.assertEqual(len(centre), 6)
        for x, y in centre:
            self.assertAlmostEqual(math.hypot(x, y),
                                   1130.0 / math.sqrt(3.0), places=6)
        expected = 3.0 * math.sqrt(3.0) / 2.0 * (1130.0 / math.sqrt(3.0)) ** 2
        self.assertAlmostEqual(G.polygon_area(centre), expected,
                               delta=1e-9 * expected)

    def test_adjacent_cells_share_an_edge(self):
        sites = G.ring_sites((0, 0), 1130.0, 6, 90.0)
        cells = dict(G.voronoi_cells(
            sites, G.circle_polygon((0, 0), 1800.0)))
        pairs = ([(0, k) for k in range(1, 7)]
                 + [(k, k + 1) for k in range(1, 6)] + [(6, 1)])
        for a, b in pairs:
            inter = G.clip_polygon(cells[a], G.orient_ccw(cells[b]))
            overlap = G.polygon_area(inter) if len(inter) >= 3 else 0.0
            self.assertLess(overlap, 1e-9 * G.polygon_area(cells[a]))
            shared = [v for v in cells[a]
                      if min(math.hypot(v[0] - w[0], v[1] - w[1])
                             for w in cells[b]) < 1e-6]
            self.assertEqual(len(shared), 2, (a, b))

    def test_dedupe_keeps_tiny_geometry(self):
        square = [(0, 0), (1e-5, 0), (1e-5, 1e-5), (0, 1e-5)]
        self.assertEqual(len(G._dedupe_loop(square)), 4)

    def test_arc_intersections(self):
        points = G.arc_arc_intersections(((0, 0), 2, 0, 90),
                                         ((2, 0), 2, 90, 180))
        self.assertEqual(len(points), 1)
        self.assertAlmostEqual(points[0][0], 1.0, places=6)
        self.assertAlmostEqual(points[0][1], math.sqrt(3.0), places=6)
        points = G.arc_line_intersections((-5, 1), (5, 1),
                                          (0, 0), 2, 0, 180)
        self.assertEqual(len(points), 2)
        self.assertTrue(all(abs(point[1] - 1.0) < 1e-9 for point in points))

    def test_offset_polygon(self):
        square = [(0, 0), (2, 0), (2, 2), (0, 2)]
        outer = G.offset_polygon(square, 1.0)
        self.assertAlmostEqual(G.polygon_area(outer), 16.0, places=6)
        inner = G.offset_polygon(square, -0.5)
        self.assertAlmostEqual(G.polygon_area(inner), 1.0, places=6)
        with self.assertRaises(ValueError):
            G.offset_polygon([(0, 0), (4, 0), (4, 4), (2, 2), (0, 4)], 1.0)

    def test_voronoi_rejects_degenerate_input(self):
        disk = G.circle_polygon((0, 0), 1800.0)
        with self.assertRaises(ValueError):
            G.voronoi_cells([(0, 0), (0, 0)], disk)
        with self.assertRaises(ValueError):
            G.voronoi_cells([(0, 0), (100, 0)],
                            [(0, 0), (4, 0), (4, 4), (2, 2), (0, 4)])


class SceneCompilerTests(unittest.TestCase):
    def test_three_circle_scene_compiles_intersection(self):
        scene = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "objects": [
                {"id": "A", "type": "circle", "center": [-1, 0], "r": 3},
                {"id": "B", "type": "circle", "center": [1, 0], "r": 3},
                {"id": "C", "type": "circle", "center": [0, 2], "r": 2.5},
                {"id": "K", "type": "intersection", "of": ["A", "B", "C"],
                 "label": "公共区域"},
            ],
        }
        spec = C.compile_scene(scene)
        polygons = [r for r in spec["regions"] if r["kind"] == "polygon"]
        self.assertTrue(polygons)
        self.assertGreater(G.polygon_area(polygons[0]["xy"]), 0.1)

    def test_tangent_scene_compiles_two_tangents(self):
        scene = {
            "xlim": [-4, 7], "ylim": [-4, 5],
            "objects": [
                {"id": "O", "type": "circle", "center": [0, 0], "r": 3},
                {"id": "P", "type": "point", "at": [6, 3]},
                {"id": "T", "type": "tangent", "from": "P", "to": "O"},
            ],
        }
        spec = C.compile_scene(scene)
        self.assertEqual(len(spec["lines"]), 2)
        self.assertEqual(len(spec["points"]), 3)

    def test_tangent_from_inside_is_rejected(self):
        scene = {
            "objects": [
                {"id": "O", "type": "circle", "center": [0, 0], "r": 3},
                {"id": "P", "type": "point", "at": [1, 0]},
                {"id": "T", "type": "tangent", "from": "P", "to": "O"},
            ],
        }
        with self.assertRaises(ValueError):
            C.compile_scene(scene)

    def test_union_and_difference_compile(self):
        scene = {
            "objects": [
                {"id": "A", "type": "circle", "center": [0, 0], "r": 2},
                {"id": "B", "type": "circle", "center": [2, 0], "r": 2},
                {"id": "U", "type": "union", "of": ["A", "B"],
                 "label": "并集"},
                {"id": "D", "type": "difference", "of": ["A", "B"],
                 "label": "差集"},
            ],
        }
        spec = C.compile_scene(scene)
        polygons = [r for r in spec["regions"] if r["kind"] == "polygon"]
        self.assertGreaterEqual(len(polygons), 2)
        areas = sorted((G.polygon_area(r["xy"]) for r in polygons),
                       reverse=True)
        self.assertGreater(areas[0], areas[1])

    def test_difference_hole_compiles_to_region(self):
        scene = {
            "objects": [
                {"id": "A", "type": "circle", "center": [0, 0], "r": 3},
                {"id": "B", "type": "circle", "center": [0, 0], "r": 1},
                {"id": "D", "type": "difference", "of": ["A", "B"],
                 "label": "环形区"},
            ],
        }
        spec = C.compile_scene(scene)
        polygons = [r for r in spec["regions"] if r["kind"] == "polygon"]
        self.assertEqual(len(polygons), 1)
        self.assertEqual(len(polygons[0]["holes"]), 1)

    def test_circle_circle_emits_near_point(self):
        scene = {
            "objects": [
                {"id": "A", "type": "circle", "center": [0, 0], "r": 2},
                {"id": "B", "type": "circle", "center": [3, 0], "r": 2},
                {"id": "V", "type": "circle_circle", "of": ["A", "B"],
                 "which": "near", "near": [1.5, 0]},
            ],
        }
        spec = C.compile_scene(scene)
        self.assertEqual(len(spec["points"]), 1)
        self.assertAlmostEqual(spec["points"][0]["x"], 1.5)
        self.assertAlmostEqual(abs(spec["points"][0]["y"]),
                               math.sqrt(4.0 - 2.25), places=6)

    def test_farthest_pair_emits_the_longest_diagonal(self):
        scene = {
            "objects": [
                {"id": "P", "type": "polygon",
                 "points": [[0, 0], [4, 0], [4, 3], [0, 2]]},
                {"id": "AB", "type": "farthest_pair", "of": "P",
                 "labels": ["A", "B"]},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        line = spec["lines"][0]
        distance = math.hypot(line["x"][1] - line["x"][0],
                              line["y"][1] - line["y"][0])
        self.assertAlmostEqual(distance, 5.0, places=6)
        self.assertEqual([point["text"] for point in spec["points"]],
                         ["A", "B"])
        derived = spec["_derived"]["AB"]
        self.assertAlmostEqual(derived["distance"], 5.0, places=6)

    def test_intersection_accepts_same_winding_polygons(self):
        objects = {
            "A": {"type": "polygon",
                  "points": [[0, 0], [0, 2], [2, 2], [2, 0]]},
            "B": {"type": "polygon",
                  "points": [[1, 0], [1, 2], [3, 2], [3, 0]]},
        }
        poly = G.intersect_objects(["A", "B"], objects)
        self.assertGreaterEqual(len(poly), 3)
        self.assertAlmostEqual(abs(G.polygon_area(poly)), 2.0, places=6)

    def test_polygon_of_object_accepts_same_winding_intersection(self):
        objects = {
            "A": {"type": "polygon",
                  "points": [[0, 0], [0, 2], [2, 2], [2, 0]]},
            "B": {"type": "polygon",
                  "points": [[1, 0], [1, 2], [3, 2], [3, 0]]},
        }
        k = {"type": "intersection", "of": ["A", "B"]}
        poly = G.polygon_of_object(k, objects)
        self.assertGreaterEqual(len(poly), 3)
        self.assertAlmostEqual(G.polygon_area(poly), 2.0, places=6)

    def test_cover_circle_radius_covers_every_vertex(self):
        scene = {
            "objects": [
                {"id": "P", "type": "polygon",
                 "points": [[-2, -2], [2, -2], [2, 2], [-2, 2]]},
                {"id": "C", "type": "cover_circle", "of": "P",
                 "center": [0, 0], "face": "none"},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        circle = next(region for region in spec["regions"]
                      if region["kind"] == "circle")
        self.assertAlmostEqual(circle["r"], math.sqrt(8.0), places=6)
        self.assertAlmostEqual(spec["_derived"]["C"]["radius"],
                               math.sqrt(8.0), places=6)

    def test_arc_scene_and_intersections(self):
        scene = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "objects": [
                {"id": "A", "type": "arc", "center": [0, 0], "r": 2,
                 "theta1": 0, "theta2": 180},
                {"id": "B", "type": "arc", "center": [2, 0], "r": 2,
                 "theta1": 90, "theta2": 180},
                {"id": "X", "type": "arc_arc", "of": ["A", "B"],
                 "labels": ["P"]},
                {"id": "L", "type": "line",
                 "through": [[-5, 1], [5, 1]]},
                {"id": "Y", "type": "line_arc", "line": "L", "arc": "A",
                 "labels": ["U", "V"]},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        self.assertEqual(len(spec["arcs"]), 2)
        labels = [point.get("text") for point in spec["points"]
                  if point.get("text")]
        self.assertEqual(sorted(labels), ["P", "U", "V"])

    def test_offset_arc_emits_parallel_arc(self):
        scene = {
            "objects": [
                {"id": "A", "type": "arc", "center": [0, 0], "r": 2,
                 "theta1": 0, "theta2": 90},
                {"id": "O", "type": "offset", "of": "A", "distance": 0.5},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        self.assertEqual(len(spec["arcs"]), 2)
        self.assertAlmostEqual(spec["arcs"][-1]["r"], 2.5, places=6)
        self.assertAlmostEqual(spec["_derived"]["O"]["length"],
                               math.pi / 2 * 2.5, places=6)

    def test_polyline_offset_emits_band(self):
        scene = {
            "xlim": [-1, 4], "ylim": [-1, 4],
            "objects": [
                {"id": "P", "type": "polyline",
                 "points": [[0, 0], [2, 0], [2, 2]]},
                {"id": "O", "type": "offset", "of": "P",
                 "distance": 0.5, "label": "带"},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        self.assertEqual(len(spec["lines"]), 2)
        band = next(region for region in spec["regions"]
                    if region.get("label") == "带")
        self.assertGreater(G.polygon_area(band["xy"]), 2.5)

    def test_extrude_emits_prism_regions(self):
        scene = {
            "xlim": [-1, 4], "ylim": [-1, 4],
            "objects": [
                {"id": "S", "type": "polygon",
                 "points": [[0, 0], [2, 0], [2, 2], [0, 2]]},
                {"id": "E", "type": "extrude", "of": "S",
                 "offset": [0.6, 0.6], "label": "棱柱"},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        sides = [region for region in spec["regions"]
                 if region.get("_extrude") == "side"]
        tops = [region for region in spec["regions"]
                if region.get("_extrude") == "top"]
        self.assertEqual(len(sides), 4)
        self.assertEqual(len(tops), 1)
        self.assertAlmostEqual(G.polygon_area(tops[0]["xy"]), 4.0, places=6)
        self.assertEqual(spec["_derived"]["E"]["offset"], [0.6, 0.6])

    def test_offset_scene_emits_region_and_derived(self):
        scene = {
            "xlim": [-2, 4], "ylim": [-2, 4],
            "objects": [
                {"id": "S", "type": "polygon",
                 "points": [[0, 0], [2, 0], [2, 2], [0, 2]]},
                {"id": "O", "type": "offset", "of": "S",
                 "distance": 1.0, "label": "外扩"},
                {"id": "C", "type": "circle", "center": [0, 0], "r": 1},
                {"id": "OC", "type": "offset", "of": "C", "distance": 0.5},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        offset = next(region for region in spec["regions"]
                      if region.get("label") == "外扩")
        self.assertAlmostEqual(G.polygon_area(offset["xy"]), 16.0, places=6)
        self.assertAlmostEqual(spec["_derived"]["O"]["area"], 16.0, places=6)
        radii = sorted(region["r"] for region in spec["regions"]
                       if region.get("kind") == "circle")
        self.assertAlmostEqual(radii[-1], 1.5, places=6)

    def test_ring_voronoi_compiles_partition(self):
        scene = {
            "xlim": [-2050, 2050], "ylim": [-2050, 2050],
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 1130.0, "n": 6, "start_angle": 90.0,
                 "boundary_r": 1800.0, "center_label": "$V_0$",
                 "labels": ["$V_1$", "$V_2$", "$V_3$",
                            "$V_4$", "$V_5$", "$V_6$"],
                 "site_labels": ["V0", "V1", "V2", "V3",
                                 "V4", "V5", "V6"]},
            ],
        }
        spec = C.compile_scene(scene, width_mm=80)
        cells = [region for region in spec["regions"]
                 if "_cell" in region]
        self.assertEqual(len(cells), 7)
        centre = next(region for region in cells if region["_cell"] == 0)
        self.assertEqual(len(centre["xy"]), 6)
        self.assertEqual(len(spec["points"]), 7)
        derived = spec["_derived"]["V"]
        self.assertEqual(len(derived["areas"]), 7)
        self.assertAlmostEqual(derived["area_sum"], derived["boundary_area"],
                               delta=1e-9 * derived["boundary_area"])
        self.assertEqual({region["_role"] for region in cells}, {"base"})

    def test_ring_voronoi_uses_explicit_label_positions(self):
        scene = {
            "xlim": [-2050, 2050], "ylim": [-2050, 2050],
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 1130.0, "n": 6, "boundary_r": 1800.0,
                 "center_label": "$V_0$",
                 "labels": ["$V_1$", "$V_2$", "$V_3$",
                            "$V_4$", "$V_5$", "$V_6$"]},
            ],
        }
        spec = C.compile_scene(scene, width_mm=80)
        cells = [region for region in spec["regions"] if "_cell" in region]
        self.assertTrue(all(region.get("label_pos") for region in cells))
        self.assertFalse(any(region.get("_auto_label") for region in cells))

    def test_ring_voronoi_site_reference_and_offset(self):
        scene = {
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 1130.0, "n": 6, "start_angle": 90.0,
                 "boundary_r": 1800.0, "sites": False},
                {"id": "P", "type": "point",
                 "at": {"site": "V", "index": 1, "offset": [12.0, 8.0]}},
                {"id": "D", "type": "dim",
                 "p0": {"site": "V", "index": 0},
                 "p1": {"site": "V", "index": 1},
                 "text": "1130 m"},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        point = spec["points"][0]
        self.assertAlmostEqual(point["x"], 12.0, places=6)
        self.assertAlmostEqual(point["y"], 1130.0 + 8.0, places=6)
        dim = spec["dims"][0]
        distance = math.hypot(dim["p1"][0] - dim["p0"][0],
                              dim["p1"][1] - dim["p0"][1])
        self.assertAlmostEqual(distance, 1130.0, places=6)
        for bad in ({"site": "V", "index": 7},
                    {"site": "missing", "index": 0}):
            broken = copy.deepcopy(scene)
            broken["objects"][2]["p1"] = bad
            with self.assertRaises(ValueError):
                C.compile_scene(broken, design=None)

    def test_dimension_preserves_explicit_font_size_and_shrink(self):
        scene = {"objects": [{"id": "span", "type": "dim", "p0": [0, 0],
                              "p1": [2, 0], "text": "2 m", "fontsize": 9, "shrink": 0}]}
        dimension = C.compile_scene(scene, width_mm=150)["dims"][0]
        self.assertEqual(dimension["fontsize"], 9)
        self.assertEqual(dimension["shrink"], 0)

    def test_ring_voronoi_accepts_convex_boundary(self):
        scene = {
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 2.0, "n": 4, "sites": False,
                 "boundary": [[-5, -5], [5, -5], [5, 5], [-5, 5]]},
            ],
        }
        spec = C.compile_scene(scene, design=None)
        cells = [region for region in spec["regions"] if "_cell" in region]
        self.assertEqual(len(cells), 5)
        total = sum(G.polygon_area(region["xy"]) for region in cells)
        self.assertAlmostEqual(total, 100.0, places=6)
        self.assertAlmostEqual(spec["_derived"]["V"]["boundary_area"],
                               100.0, places=6)

    def test_partition_palette_suppresses_overload(self):
        faces = ["#FDE9B8", "#F4B6C2", "#B9DDB4", "#B7CFEA",
                 "#F2CDA0", "#D3C9EC", "#B7E1D8"]
        scene = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "design": {"preserve_colors": True,
                       "palette_mode": "partition"},
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 2.0, "n": 6, "boundary_r": 4.0,
                 "cell_faces": faces},
            ],
        }
        spec = C.compile_scene(scene, width_mm=80)
        codes = {issue["code"] for issue in D.audit_spec(spec, width_mm=80)}
        self.assertNotIn("palette_overload", codes)
        scene["design"].pop("palette_mode")
        spec = C.compile_scene(scene, width_mm=80)
        codes = {issue["code"] for issue in D.audit_spec(spec, width_mm=80)}
        self.assertIn("palette_overload", codes)

    def test_ring_voronoi_rejects_nonpositive_radius(self):
        scene = {
            "objects": [
                {"id": "V", "type": "ring_voronoi",
                 "ring_r": 0.0, "n": 6, "boundary_r": 1800.0},
            ],
        }
        with self.assertRaises(ValueError):
            C.compile_scene(scene)

    def test_axes_fraction_text_does_not_move_data_layout(self):
        base = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "objects": [{"id": "P", "type": "point", "at": [0, 0],
                         "text": "P"}],
        }
        with_note = copy.deepcopy(base)
        with_note["objects"].append(
            {"id": "note", "type": "text", "at": [0.0, -0.12],
             "coords": "axes", "text": "框外注记", "va": "top"})
        plain = C.compile_scene(base, width_mm=80)
        noted = C.compile_scene(with_note, width_mm=80)
        self.assertEqual(D._spans(plain), D._spans(noted))
        self.assertEqual(plain["points"][0]["dx"], noted["points"][0]["dx"])
        self.assertEqual(plain["points"][0]["dy"], noted["points"][0]["dy"])
        self.assertEqual(noted["texts"][-1]["coords"], "axes")

    def test_text_rejects_unknown_coordinate_system(self):
        scene = {
            "objects": [{"id": "t", "type": "text", "at": [0, 0],
                         "coords": "figure", "text": "x"}],
        }
        with self.assertRaises(ValueError):
            C.compile_scene(scene)

    def test_line_circle_emits_two_points(self):
        scene = {
            "objects": [
                {"id": "C", "type": "circle", "center": [0, 0], "r": 2},
                {"id": "L", "type": "ray", "origin": [-5, 0],
                 "angle": 0, "length": 10},
                {"id": "H", "type": "line_circle", "line": "L",
                 "circle": "C", "labels": ["A", "B"]},
            ],
        }
        spec = C.compile_scene(scene)
        labelled = [p for p in spec["points"] if p.get("text")]
        self.assertEqual([p["text"] for p in labelled], ["A", "B"])

    def test_global_label_layout_for_small_scene(self):
        scene = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "label_layout": "global",
            "objects": [
                {"id": "A", "type": "circle", "center": [-1.2, 0],
                 "r": 2.2, "face": "none", "label": "区域 A"},
                {"id": "B", "type": "circle", "center": [1.2, 0],
                 "r": 2.2, "face": "none", "label": "区域 B"},
            ],
        }
        spec = C.compile_scene(scene, width_mm=80)
        labels = [region for region in spec["regions"]
                  if region.get("label")]
        self.assertTrue(all(region.get("label_pos") for region in labels))
        hard = [issue for issue in D.audit_spec(spec, width_mm=80)
                if issue["severity"] == "hard"
                and issue["code"] == "label_collision"]
        self.assertEqual(hard, [])

    def test_auto_label_offsets(self):
        scene = {
            "xlim": [-5, 5], "ylim": [-5, 5],
            "label_layout": "auto",
            "objects": [
                {"id": "P", "type": "point", "at": [0, 0], "text": "P"},
                {"id": "Q", "type": "point", "at": [0.2, 0.1], "text": "Q"},
            ],
        }
        spec = C.compile_scene(scene)
        self.assertTrue(all("dx" in p and "dy" in p for p in spec["points"]))
        self.assertNotEqual(
            (spec["points"][0]["dx"], spec["points"][0]["dy"]),
            (spec["points"][1]["dx"], spec["points"][1]["dy"]))

    def test_scene_ir_renders_through_synth_renderer(self):
        payload = json.loads(
            (DIRECTOR / "scenes" / "three_circle_common.json").read_text(
                encoding="utf-8-sig"))
        ir = C.build_scene_ir(payload, scene_id="three_circle_common")
        self.assertEqual(ir["mark"]["kind"], "scene")
        self.assertTrue(ir["id"].startswith("synth:mechanism:"))
        with tempfile.TemporaryDirectory(prefix="scene_ir_") as td:
            out = Path(td) / "scene_ir.png"
            render_ir(ir, PROJECT, out)
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 10_000)

    def test_mechanism_items_include_scene_candidate(self):
        claim = {"claim_id": "c1", "claim_type": "mechanism",
                 "statement": "三个检测点的视域公共区域进一步收窄"}
        items = SC._mechanism_items(claim, {}, {}, limit=3)
        templates = [item["synth"]["template"] for item in items]
        self.assertIn("scene:three_station_common", templates)
        scene = next(item for item in items
                     if item["synth"]["template"] == "scene:three_station_common")
        ir = scene["synth"]["ir"]
        verdict = I.validate_ir(ir)
        self.assertTrue(verdict["ok"], verdict["issues"])
        self.assertEqual(scene["atlas"], "custom:" + ir["id"])
        claim = {"claim_id": "c2", "claim_type": "mechanism",
                 "statement": "中心站与六个环向检测站按 Voronoi 划分责任区"}
        items = SC._mechanism_items(claim, {}, {}, limit=3)
        templates = [item["synth"]["template"] for item in items]
        self.assertIn("scene:ring_voronoi_seven", templates)

    def test_data_claim_gets_no_scene_candidate(self):
        claim = {"claim_id": "d1", "claim_type": "trend",
                 "statement": "两条曲线的交集随时间变化"}
        items = SC.candidates_for_claim(claim, {}, profiles={}, limit=6)
        self.assertEqual(items, [])

    def test_scene_selector_matches_keywords(self):
        matches = C.select_scene({"statement": "三个检测点的视域公共区域进一步收窄"})
        self.assertEqual(matches[0]["id"], "three_station_common")
        self.assertIsNotNone(C.scene_for_claim({"statement": "从外点向圆作切线"}))
        self.assertIsNotNone(C.scene_for_claim({"statement": "扣除遮挡区后的剩余可视范围"}))
        self.assertIsNone(C.scene_for_claim({"statement": "温度随时间变化"}))
        self.assertEqual(C.select_scene({"statement": "两条曲线的交集"}), [])
        # "环形" alone is not an internal-obstacle signal: a radial control
        # volume claim must fall through to the cylinder schematic instead.
        self.assertEqual(C.select_scene(
            {"statement": "圆柱几何与径向截面的传递方向，径向环形微元是控制体"}), [])
        matches = C.select_scene(
            {"statement": "中心站与六个环向检测站按 Voronoi 划分责任区"})
        self.assertEqual(matches[0]["id"], "ring_voronoi_seven")

    def test_scene_presets_render(self):
        scenes = DIRECTOR / "scenes"
        with tempfile.TemporaryDirectory(prefix="scene_proto_") as td:
            for name in ("three_circle_common", "band_intersection",
                         "tangent_construction", "two_station_common",
                         "three_station_common", "coverage_union",
                         "occlusion_ray", "shadow_difference",
                         "inner_obstacle", "ring_voronoi_seven"):
                with self.subTest(scene=name):
                    scene = json.loads((scenes / f"{name}.json").read_text(
                        encoding="utf-8"))
                    out = render(scene, Path(td) / f"{name}.png")
                    self.assertTrue(out.is_file())
                    self.assertGreater(out.stat().st_size, 10_000)

    def test_scene_presets_pass_design_audit(self):
        scenes = DIRECTOR / "scenes"
        for name in ("three_circle_common", "band_intersection",
                     "tangent_construction", "two_station_common",
                     "three_station_common", "coverage_union",
                     "occlusion_ray", "shadow_difference",
                     "inner_obstacle", "ring_voronoi_seven"):
            with self.subTest(scene=name):
                scene = json.loads((scenes / f"{name}.json").read_text(
                    encoding="utf-8"))
                spec = C.compile_scene(scene, width_mm=80)
                hard = [issue for issue in D.audit_spec(spec, width_mm=80)
                        if issue["severity"] == "hard"]
                self.assertEqual(hard, [], name)


if __name__ == "__main__":
    unittest.main()
