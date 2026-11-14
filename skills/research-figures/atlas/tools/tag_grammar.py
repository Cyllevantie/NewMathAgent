# -*- coding: utf-8 -*-
"""Add drawing_mode / view / primitives / style_pack to mechanism manifests."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"

TAGS = {
    # 2D schematics
    "schematic_generic": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["node_link", "arrow", "label"],
        "style_pack": "statistical",
    },
    "inclined_plane_forces": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["wedge", "block", "force_arrow", "angle_arc", "label"],
        "style_pack": "mechanism_schematic",
    },
    "block_forces": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["block", "force_arrow", "angle_arc", "label"],
        "style_pack": "mechanism_schematic",
    },
    "pulley_system": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["pulley", "rope", "block", "force_arrow"],
        "style_pack": "mechanism_schematic",
    },
    "connected_bodies": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["block", "pulley", "rope", "force_arrow"],
        "style_pack": "mechanism_schematic",
    },
    "spring_mass": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["wall", "spring", "block", "dimension"],
        "style_pack": "mechanism_schematic",
    },
    "cart_track": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["cart", "wheel", "track", "velocity_arrow", "dimension"],
        "style_pack": "mechanism_schematic",
    },
    "free_body_diagram": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["sphere", "force_arrow", "angle_arc", "label"],
        "style_pack": "mechanism_schematic",
    },
    "suspension_equilibrium": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": ["ceiling", "rope", "block", "angle_arc"],
        "style_pack": "mechanism_schematic",
    },
    # 2D constructions
    "conic_sections": {
        "drawing_mode": ["construction_2d"], "view": "2d",
        "primitives": ["ellipse", "parabola", "hyperbola", "focus_directrix"],
        "style_pack": "mechanism_line",
    },
    "conic_section_3d": {
        "drawing_mode": ["construction_2d"], "view": "2d",
        "primitives": ["cone", "cut_plane", "intersection_curve"],
        "style_pack": "mechanism_line",
    },
    "polar_plot": {
        "drawing_mode": ["construction_2d"], "view": "2d",
        "primitives": ["polar_grid", "polar_curve", "point"],
        "style_pack": "mechanism_line",
    },
    "roulette_curve": {
        "drawing_mode": ["construction_2d"], "view": "2d",
        "primitives": ["circle", "cycloid", "tangent_arrow"],
        "style_pack": "mechanism_line",
    },
    "quadric_surface": {
        "drawing_mode": ["surface3d"], "view": "3d",
        "primitives": ["parametric_surface", "mesh"],
        "style_pack": "statistical",
    },
    # structure types
    "wireframe_structure": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["tube", "window", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "section_structure": {
        "drawing_mode": ["section"], "view": "section",
        "primitives": ["tube", "section_hatch", "centerline", "dimension"],
        "style_pack": "mechanism_section",
    },
    "isometric_wireframe_structure": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "whole",
        "primitives": ["flange", "bolt_circle", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "gradient_solid_structure": {
        "drawing_mode": ["solid"], "view": "whole",
        "primitives": ["tube", "gradient_fill", "end_face", "dimension"],
        "style_pack": "mechanism_solid",
    },
    "oblique_cylinder_cut": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["cylinder", "oblique_cut", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "hollow_cylinder_cut": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["tube", "window", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "sphere_quarter_cut": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["sphere", "quarter_cut", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "hemisphere_shell_cut": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["hemisphere_shell", "axial_cut", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "torus_quarter_cut": {
        "drawing_mode": ["axonometric", "wireframe"], "view": "cutaway",
        "primitives": ["torus", "quarter_cut", "hidden_line", "dimension"],
        "style_pack": "mechanism_line",
    },
    "nozzle_section": {
        "drawing_mode": ["section"], "view": "section",
        "primitives": ["revolve_profile", "section_hatch", "centerline",
                       "dimension"],
        "style_pack": "mechanism_section",
    },
    "concentric_layers_section": {
        "drawing_mode": ["section"], "view": "section",
        "primitives": ["concentric_annuli", "section_hatch", "centerline",
                       "dimension"],
        "style_pack": "mechanism_section",
    },
}

FIELDS = ("drawing_mode", "view", "primitives", "style_pack")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing grammar fields")
    args = ap.parse_args(argv)

    changed = 0
    for manifest in sorted(DATA.glob("*/manifest.json")):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        tags = TAGS.get(data.get("id"))
        if not tags:
            continue
        update = {}
        for key, value in tags.items():
            if args.force or key not in data:
                update[key] = value
        if not update:
            continue
        data.update(update)
        manifest.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        changed += 1
        print(f"{data.get('index', '?'):>4} {data.get('name', '')}: "
              f"{', '.join(update)}")
    print(f"tagged {changed} manifests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
