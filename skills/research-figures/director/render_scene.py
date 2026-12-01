# -*- coding: utf-8 -*-
"""Render a high-level scene JSON through the geometry compiler.

Prototype entry point:
    python skills/research-figures/director/render_scene.py \
        --scene skills/research-figures/director/scenes/three_circle_common.json \
        --out C:/tmp/scene_proto/three_circle_common.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
ATLAS = PROJECT / "skills" / "research-figures" / "atlas"
for path in (str(PROJECT), str(HERE), str(ATLAS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

from atlas_runtime import studio
from custom_panels import scene_reserve
from scene_compiler import compile_scene, localize
from lib.visualization.render_facts import write_meta


def render(scene: dict, out_path: str | Path, *, width: float = 6.4,
           height: float = 5.2, dpi: int = 300,
           width_mm: float | None = None,
           height_mm: float | None = None,
           axes_rect_mm: tuple[float, float, float, float] | None = None,
           type_mm: float | None = None, tight: bool = True,
           root: str | Path | None = None) -> Path:
    """Render a fixed-canvas delivery or a cropped, uncertified preview."""
    if root is not None and tight:
        raise ValueError("交付Scene必须保持固定画布；请设置 tight=False / --no-tight")
    if width_mm:
        width = float(width_mm) / 25.4
    if height_mm:
        height = float(height_mm) / 25.4
    reserve = scene_reserve(scene)
    if axes_rect_mm:
        rect = tuple(float(value) for value in axes_rect_mm)
        type_width = float(type_mm or rect[2])
    else:
        rect = None
        if any(reserve.values()):
            canvas_w = float(width) * 25.4
            canvas_h = float(height) * 25.4
            x = 0.09 * canvas_w + reserve["left"]
            y = 0.11 * canvas_h + reserve["bottom"]
            w = 0.86 * canvas_w - reserve["left"] - reserve["right"]
            h = 0.82 * canvas_h - reserve["bottom"] - reserve["top"]
            if w < 30.0 or h < 30.0:
                raise ValueError(
                    f"画布 {canvas_w:g}×{canvas_h:g} mm 不足以留出框外空间；"
                    "请增大 --width-mm/--height-mm 或显式给 --axes-rect")
            rect = (x, y, w, h)
            type_width = float(type_mm or w)
        else:
            type_width = float(type_mm) if type_mm else width_mm
    context_root = Path(root).resolve() if root is not None else PROJECT
    ctx = (studio.context(context_root, width_mm=type_width) if type_width
           else studio.context(context_root))
    typo = studio._typo(ctx, type_width)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })
    spec = compile_scene(localize(scene, ctx.language), width_mm=type_width)
    fig = plt.figure(figsize=(float(width), float(height)), facecolor="white")
    if rect is not None:
        ax = studio.axes_mm(fig, *rect,
                            width_mm=float(width) * 25.4,
                            height_mm=float(height) * 25.4)
    else:
        ax = fig.add_axes([0.09, 0.11, 0.86, 0.82])
    studio.geom_panel(ax, spec, ctx)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"bbox_inches": "tight"} if tight else {}
    fig.savefig(out, dpi=int(dpi), facecolor="white", **kwargs)
    write_meta(fig, out.with_suffix(""), root=root,
               metadata={"fixed_canvas": not tight,
                         "render_scope": "delivery" if root is not None else "preview"})
    plt.close(fig)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--width", type=float, default=6.4)
    parser.add_argument("--height", type=float, default=5.2)
    parser.add_argument("--width-mm", type=float, default=None)
    parser.add_argument("--height-mm", type=float, default=None)
    parser.add_argument("--axes-rect", type=float, nargs=4, default=None,
                        metavar=("X", "Y", "W", "H"),
                        help="axes rectangle in mm on the canvas; leaves "
                             "room for outside legends and notes")
    parser.add_argument("--type-mm", type=float, default=None,
                        help="typography width (defaults to the axes width)")
    parser.add_argument("--no-tight", action="store_true",
                        help="keep the declared canvas instead of tight bbox")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--root", default=None,
                        help="explicit delivery workspace; requires --no-tight")
    args = parser.parse_args(argv)
    scene = json.loads(Path(args.scene).read_text(encoding="utf-8-sig"))
    print(render(scene, args.out, width=args.width, height=args.height,
                 dpi=args.dpi, width_mm=args.width_mm,
                 height_mm=args.height_mm, axes_rect_mm=args.axes_rect,
                 type_mm=args.type_mm, tight=not args.no_tight, root=args.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
