#!/usr/bin/env python3
"""
d00142: 多模块子系统强耦合交互关系环形弦图（Circos Chord Diagram）
1:1 visual replication of Nature Fig. (lib1_08934_p04.png), desensitized to
general systems-engineering / modular architecture coupling terminology.
Supports NewMathAgent live palette/cmap recoloring via environment variables.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, PathPatch
from matplotlib.path import Path as MplPath

# --- NewMathAgent palette integration ---
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# Typography & crisp math rendering
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return 5 module arc colors + inner chord colors + outer loop color."""
    orig_sectors = ["#46276A", "#404588", "#23888E", "#41B178", "#A5C83D"]
    orig_chord = "#1C9D88"
    orig_accent = "#46276A"
    orig_outer = "#404588"

    has_env_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    has_env_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_env_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        sectors = pal[:5]
        chord = pal[2] if len(pal) > 2 else pal[0]
        accent = pal[0]
        outer = pal[1] if len(pal) > 1 else pal[0]
        return sectors, chord, accent, outer

    if has_env_cmap:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            cmap = get_colormap() if get_colormap is not None else plt.get_cmap(cmap_name)
        except Exception:
            cmap = plt.get_cmap(cmap_name)
        sectors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
        chord = matplotlib.colors.to_hex(cmap(0.55))
        accent = matplotlib.colors.to_hex(cmap(0.15))
        outer = matplotlib.colors.to_hex(cmap(0.28))
        return sectors, chord, accent, outer

    return orig_sectors, orig_chord, orig_accent, orig_outer


def _luminance(hex_color: str) -> float:
    r, g, b = matplotlib.colors.to_rgb(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Coordinate mapping: 1..632 clockwise starting near 12 o'clock with small top gap
TOTAL_POS = 632.0
START_DEG = 86.2
SPAN_DEG = 352.4  # leaves ~7.6 deg crisp white gap at top between 632 and 1


def pos_to_deg(pos: float) -> float:
    return START_DEG - ((pos - 1.0) / (TOTAL_POS - 1.0)) * SPAN_DEG


def pos_to_xy(pos: float, radius: float) -> tuple[float, float]:
    rad = np.deg2rad(pos_to_deg(pos))
    return radius * np.cos(rad), radius * np.sin(rad)


def add_bezier_chord(
    ax,
    p1: float,
    p2: float,
    r_anchor: float,
    r_ctrl: float,
    color: str,
    lw: float = 1.7,
    alpha: float = 0.96,
    zorder: int = 3,
    outer: bool = False,
):
    """Draw a smooth quadratic Bezier link between two ring coordinates."""
    x1, y1 = pos_to_xy(p1, r_anchor)
    x2, y2 = pos_to_xy(p2, r_anchor)

    d1 = pos_to_deg(p1)
    d2 = pos_to_deg(p2)
    # Use shortest circular arc for midpoint angle
    diff = ((d2 - d1 + 180.0) % 360.0) - 180.0
    mid_deg = d1 + 0.5 * diff
    mid_rad = np.deg2rad(mid_deg)

    if outer:
        cx, cy = r_ctrl * np.cos(mid_rad), r_ctrl * np.sin(mid_rad)
    else:
        cx, cy = r_ctrl * np.cos(mid_rad), r_ctrl * np.sin(mid_rad)

    verts = [(x1, y1), (cx, cy), (x2, y2)]
    codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
    patch = PathPatch(
        MplPath(verts, codes),
        facecolor="none",
        edgecolor=color,
        linewidth=lw,
        alpha=alpha,
        capstyle="round",
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(patch)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00142.png"
    )

    sectors, chord_col, accent_col, outer_col = resolve_colors()

    # Exact aspect ratio matching original 834 x 742 (ar = 1.124)
    fig = plt.figure(figsize=(8.34, 7.42), dpi=240, facecolor="#FFFFFF")
    # Center the circular diagram with exact generous Nature whitespace around the ring
    ax = fig.add_axes([0.16, 0.068, 0.78, 0.855], facecolor="#FFFFFF")
    ax.set_aspect("equal")
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.26, 1.28)
    ax.axis("off")

    R_OUT = 1.00
    R_IN = 0.892
    R_MID = 0.5 * (R_OUT + R_IN)
    WIDTH = R_OUT - R_IN

    # 5 modular sub-domains matching exact angular spans of lib1_08934_p04.png
    modules = [
        ("核心域", 1.0, 145.0, sectors[0]),    # NTD
        ("接口域", 145.0, 238.0, sectors[1]),  # KD1
        ("桥接",   238.0, 372.0, sectors[2]),  # KI
        ("运算域", 372.0, 578.0, sectors[3]),  # KD2
        ("输出",   578.0, 632.0, sectors[4]),  # CTD
    ]

    # 1. Draw colored arc wedges (clean flat borders, exact gap at top)
    for label, s_pos, e_pos, col in modules:
        theta2 = pos_to_deg(s_pos)
        theta1 = pos_to_deg(e_pos)
        wedge = Wedge(
            center=(0.0, 0.0),
            r=R_OUT,
            theta1=theta1,
            theta2=theta2,
            width=WIDTH,
            facecolor=col,
            edgecolor="none",
            zorder=4,
        )
        ax.add_patch(wedge)

        # Curved/tangent label centered inside each arc wedge
        mid_pos = 0.5 * (s_pos + e_pos)
        mid_deg = pos_to_deg(mid_pos)
        lx, ly = pos_to_xy(mid_pos, R_MID)
        # Normalize mid_deg to (-180, 180] so every module label reads cleanly upright
        deg_norm = ((mid_deg + 180.0) % 360.0) - 180.0
        rot = deg_norm - 90.0 if deg_norm >= 0.0 else deg_norm + 90.0
        txt_col = "#FFFFFF" if _luminance(col) < 0.52 else "#111827"
        ax.text(
            lx,
            ly,
            label,
            fontsize=13.5,
            fontweight="normal",
            color=txt_col,
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=6,
        )

    # 2. Outer radial ticks (minor every 10, major every 50 + endpoints 1 and 630)
    minor_positions = np.arange(10, 631, 10)
    major_positions = [1, 50, 100, 150, 200, 250, 300, 350, 400, 450, 500, 550, 600, 630]

    for p in minor_positions:
        if p in major_positions:
            continue
        x0, y0 = pos_to_xy(p, R_OUT)
        x1, y1 = pos_to_xy(p, R_OUT + 0.017)
        ax.plot([x0, x1], [y0, y1], color="#1F2937", lw=0.9, solid_capstyle="butt", zorder=5)

    for p in major_positions:
        x0, y0 = pos_to_xy(p, R_OUT)
        x1, y1 = pos_to_xy(p, R_OUT + 0.032)
        ax.plot([x0, x1], [y0, y1], color="#111827", lw=1.25, solid_capstyle="butt", zorder=5)

        deg = pos_to_deg(p)
        r_lbl = R_OUT + (0.072 if p in (600, 630) else 0.056)
        tx, ty = pos_to_xy(p, r_lbl)
        # Match original radial label orientation: aligned cleanly outward along radius
        if -90.0 <= deg <= 90.0:
            rot = deg
            ha = "left"
        else:
            rot = deg + 180.0
            ha = "right"
        ax.text(
            tx,
            ty,
            str(p),
            fontsize=12.8,
            color="#111827",
            ha=ha,
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=6,
        )

    # 3. Inner coupling chords (matching exact visual topology & Bézier curvature of original)
    # Cluster A: Output (M5: 598..625) <-> Core/Interface (M1/M2: 136..178)
    cluster_a = [
        (599, 149, 0.36),
        (600, 152, 0.42),
        (602, 138, 0.30),
        (606, 138, 0.25),
        (611, 149, 0.28),
        (618, 138, 0.34),
    ]
    for p1, p2, rc in cluster_a:
        add_bezier_chord(ax, p1, p2, R_IN, rc, chord_col, lw=1.75, zorder=3)

    # Cluster B: Tight intra-Output loops (M5: 596..626)
    cluster_b = [
        (598, 611, 0.44),
        (600, 618, 0.40),
        (602, 622, 0.46),
        (609, 625, 0.50),
        (616, 626, 0.54),
    ]
    for p1, p2, rc in cluster_b:
        add_bezier_chord(ax, p1, p2, R_IN, rc, chord_col, lw=1.65, zorder=3)

    # Cluster C: Compute (M4: 540) <-> Output (M5: 599)
    add_bezier_chord(ax, 540, 599, R_IN, 0.42, chord_col, lw=1.75, zorder=3)

    # Cluster D: Compute (M4: 450, 476) <-> Interface (M2: 149, 182, 194) + intra-M4 loop
    cluster_d = [
        (476, 450, 0.36),
        (476, 184, 0.14),
        (450, 149, 0.10),
        (450, 194, 0.22),
    ]
    for p1, p2, rc in cluster_d:
        add_bezier_chord(ax, p1, p2, R_IN, rc, chord_col, lw=1.80, zorder=3)

    # Cluster E: Bridge (M3: 292..308) <-> Interface (M2: 136..196) + intra-M3 loop
    cluster_e = [
        (292, 137, 0.28),
        (293, 150, 0.24),
        (294, 173, 0.32),
        (295, 184, 0.36),
        (296, 196, 0.40),
        (293, 309, 0.46),
    ]
    for p1, p2, rc in cluster_e:
        add_bezier_chord(ax, p1, p2, R_IN, rc, chord_col, lw=1.75, zorder=3)

    # Cluster F: Dense Interface hub (M2: 136..202) teal arcs
    cluster_f_teal = [
        (136, 149, 0.56),
        (136, 173, 0.52),
        (149, 173, 0.48),
        (149, 184, 0.40),
        (150, 195, 0.44),
        (173, 185, 0.54),
        (174, 195, 0.48),
        (178, 198, 0.46),
        (182, 200, 0.50),
        (184, 206, 0.52),
        (186, 208, 0.56),
        (192, 214, 0.58),
    ]
    for p1, p2, rc in cluster_f_teal:
        add_bezier_chord(ax, p1, p2, R_IN, rc, chord_col, lw=1.65, zorder=3)

    # Cluster F accent: Deep purple intra-M2 structural cross-links (exact Nature detail!)
    cluster_f_purple = [
        (149, 173, 0.51),
        (181, 193, 0.58),
        (183, 196, 0.62),
    ]
    for p1, p2, rc in cluster_f_purple:
        add_bezier_chord(ax, p1, p2, R_IN, rc, accent_col, lw=1.95, zorder=4)

    # 4. Outer self-loop arcs above Output (M5: 601..620) in royal indigo-blue (clear of 600!)
    outer_loops = [
        (602, 610, 1.112),
        (605, 615, 1.124),
        (608, 621, 1.132),
    ]
    for p1, p2, rc in outer_loops:
        add_bezier_chord(ax, p1, p2, R_OUT, rc, outer_col, lw=1.95, zorder=5, outer=True)

    # 5. Top-left minimal editorial annotation matching original figure position
    fig.text(
        0.042,
        0.892,
        "多模块子系统\n强耦合交互关系\n（基线 + 扰动）",
        fontsize=13.0,
        fontweight="normal",
        color="#111827",
        linespacing=1.35,
        va="top",
        ha="left",
    )

    out_dir = Path(out_path).parent
    if out_dir and not out_dir.exists():
        out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
