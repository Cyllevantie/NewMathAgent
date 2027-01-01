# -*- coding: utf-8 -*-
"""耦合机制知识库构建与交互比例特征统计模板（切面机理图 + 多源汇聚徽标 + 双比例饼图）。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, PathPatch, Rectangle, Wedge
from matplotlib.path import Path as MplPath

# Ensure repository root is importable when executed standalone
_HERE = Path(__file__).resolve()
for _cand in (
    ([_HERE.parents[3]] if len(_HERE.parents) >= 4 else [])
    + ([_HERE.parents[2] / "nma_runtime"] if len(_HERE.parents) >= 3 else [])
):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover - standalone fallback
    def get_palette(name: str = "auto") -> tuple[str, ...]:
        return ("#1f4e79", "#2e7d6f", "#c97b3a", "#7f4f7d", "#5b6c7d", "#a63a50")

    def get_colormap(name: str | None = None):
        return plt.get_cmap(name or "viridis")


# ---------------------------------------------------------------------------
# Font & RC setup (clean Chinese + Latin sans-serif, mathtext STIX, vector text)
# ---------------------------------------------------------------------------
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": [
        "Microsoft YaHei",
        "SimHei",
        "PingFang SC",
        "Noto Sans CJK SC",
        "WenQuanYi Micro Hei",
        "DejaVu Sans",
    ],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
})


# ---------------------------------------------------------------------------
# Color utilities & live-recolor contract
# ---------------------------------------------------------------------------
def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    s = str(h).strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, int(round(r))))
    gi = max(0, min(255, int(round(g))))
    bi = max(0, min(255, int(round(b))))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def _mix_hex(a: str, b: str, t: float) -> str:
    t = max(0.0, min(1.0, float(t)))
    ra, ga, ba = _hex_to_rgb(a)
    rb, gb, bb = _hex_to_rgb(b)
    return _rgb_to_rgb_hex(
        ra + (rb - ra) * t,
        ga + (gb - ga) * t,
        ba + (bb - ba) * t,
    )


def _rgb_to_rgb_hex(r: float, g: float, b: float) -> str:
    return _rgb_to_hex(r, g, b)


def _luminance(h: str) -> float:
    r, g, b = [c / 255.0 for c in _hex_to_rgb(h)]

    def _lin(u: float) -> float:
        return u / 12.92 if u <= 0.03928 else ((u + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def _contrast_ink(bg_hex: str) -> str:
    return "#FFFFFF" if _luminance(bg_hex) < 0.30 else "#0F172A"


def _to_hex(color) -> str:
    if isinstance(color, str) and color.startswith("#"):
        s = color.lstrip("#")
        if len(s) == 3:
            s = "".join(ch * 2 for ch in s)
        return f"#{s.upper()}"
    rgba = matplotlib.colors.to_rgba(color)
    return _rgb_to_hex(rgba[0] * 255.0, rgba[1] * 255.0, rgba[2] * 255.0)


def _resolve_theme() -> dict[str, object]:
    """Resolve active palette colors with live recolor support and crisp reference fallback."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_pal or has_custom:
        raw = [_to_hex(c) for c in get_palette("auto")]
        cols = [raw[i % len(raw)] for i in range(6)]
        c0, c1, c2, c3, c4, c5 = cols
        return {
            "sub1": c0,
            "sub2": _mix_hex(c0, "#FFFFFF", 0.48),
            "sub2_text": _mix_hex(c0, "#475569", 0.32),
            "agon": c2,
            "antag": c3,
            "bilayer_fill": _mix_hex(c2, "#FFFFFF", 0.74),
            "bilayer_edge": _mix_hex(c2, "#1E293B", 0.56),
            "emblem_cell_l": c0,
            "emblem_core_l": _mix_hex(c0, "#0F172A", 0.38),
            "emblem_bub_l": _mix_hex(c0, "#FFFFFF", 0.38),
            "emblem_cell_r": c1,
            "emblem_core_r": _mix_hex(c1, "#0F172A", 0.36),
            "emblem_bub_r": _mix_hex(c1, "#FFFFFF", 0.38),
            "wordmark": [c3, c5, c1, c0, c4],
            "pie1": [c2, c1, c0],   # 60%, 21%, 19%
            "pie2": [c1, c3],       # 48%, 52%
        }

    if has_cmap:
        cmap = get_colormap(os.environ["NMA_FIG_CMAP"])
        pts = [_to_hex(cmap(t)) for t in (0.12, 0.28, 0.44, 0.60, 0.76, 0.90)]
        c0, c1, c2, c3, c4, c5 = pts
        return {
            "sub1": c0,
            "sub2": _mix_hex(c0, "#FFFFFF", 0.46),
            "sub2_text": _mix_hex(c0, "#334155", 0.32),
            "agon": c4,
            "antag": c1,
            "bilayer_fill": _mix_hex(c4, "#FFFFFF", 0.76),
            "bilayer_edge": _mix_hex(c1, "#0F172A", 0.52),
            "emblem_cell_l": c1,
            "emblem_core_l": _mix_hex(c1, "#0F172A", 0.40),
            "emblem_bub_l": _mix_hex(c2, "#FFFFFF", 0.30),
            "emblem_cell_r": c3,
            "emblem_core_r": _mix_hex(c3, "#0F172A", 0.38),
            "emblem_bub_r": _mix_hex(c4, "#FFFFFF", 0.30),
            "wordmark": [c0, c2, c3, c1, c4],
            "pie1": [c5, c3, c1],
            "pie2": [c2, c0],
        }

    # Publication-calibrated default matching ref_cutaway_zoom.png 1:1
    return {
        "sub1": "#1032B5",
        "sub2": "#9CBDF0",
        "sub2_text": "#5E7BB3",
        "agon": "#F57C00",
        "antag": "#E61919",
        "bilayer_fill": "#E8DCA2",
        "bilayer_edge": "#4A3C14",
        "emblem_cell_l": "#2A7FB8",
        "emblem_core_l": "#0D476E",
        "emblem_bub_l": "#66ADD6",
        "emblem_cell_r": "#59C75E",
        "emblem_core_r": "#1F7A38",
        "emblem_bub_r": "#8BD48E",
        "wordmark": ["#F2736D", "#12B04B", "#08B8BF", "#609CFE", "#C484D4"],
        "pie1": ["#F27C72", "#13B24B", "#629CFE"],  # 60%, 21%, 19%
        "pie2": ["#00B7BF", "#C68CD4"],             # 48%, 52%
    }


# ---------------------------------------------------------------------------
# Smooth cubic Bezier helpers
# ---------------------------------------------------------------------------
def _bezier_path(start: tuple[float, float], segments: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]], *, close: bool = True) -> MplPath:
    verts = [start]
    codes = [MplPath.MOVETO]
    for c1, c2, end in segments:
        verts.extend([c1, c2, end])
        codes.extend([MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])
    if close:
        verts.append(start)
        codes.append(MplPath.CLOSEPOLY)
    return MplPath(verts, codes)


def _mirror_x(pt: tuple[float, float], xm: float) -> tuple[float, float]:
    return (2.0 * xm - pt[0], pt[1])


def _mirror_bezier_segments(start, segments, xm: float):
    ms = _mirror_x(start, xm)
    msegs = [(_mirror_x(c1, xm), _mirror_x(c2, xm), _mirror_x(e, xm)) for c1, c2, e in segments]
    return ms, msegs


def _draw_subunit_pair(ax, theme: dict[str, object]) -> None:
    """Draw symmetric paired multi-subunit receptor/channel curves with nestled ligand ovals."""
    xm = 225.0

    # Left subunit (亚基 1) outer silhouette in (x, y) coords matching 898x560 canvas
    start = (194.0, 44.0)
    segs = [
        # Bottom rounded foot left side
        ((176.0, 44.0), (168.0, 62.0), (174.0, 84.0)),
        # Narrow into lower stalk
        ((178.0, 99.0), (183.0, 114.0), (183.0, 134.0)),
        # Straight-ish stalk up to intracellular bulge
        ((183.0, 152.0), (183.0, 165.0), (177.0, 174.0)),
        # Smooth left intracellular dome bulge
        ((155.0, 194.0), (149.0, 238.0), (174.0, 260.0)),
        # Neck returning inside transmembrane channel
        ((181.0, 266.0), (182.0, 276.0), (182.0, 290.0)),
        # Straight neck through bilayer
        ((182.0, 314.0), (182.0, 336.0), (178.0, 344.0)),
        # Sweeping extracellular head curving left and upward
        ((171.0, 353.0), (129.0, 355.0), (112.0, 378.0)),
        # Outer curve rising around pocket
        ((96.0, 400.0), (105.0, 430.0), (127.0, 430.0)),
        # Rounded upper-left crest dipping smoothly into concave ligand pocket
        ((142.0, 430.0), (147.0, 404.0), (164.0, 402.0)),
        # Inner floor of pocket climbing to inner peak lip
        ((178.0, 401.0), (181.0, 420.0), (189.0, 417.0)),
        # Inner vertical wall descending past bilayer
        ((198.0, 412.0), (206.0, 365.0), (208.0, 310.0)),
        # Inner wall through bilayer and lower stalk
        ((210.0, 250.0), (210.0, 180.0), (210.0, 128.0)),
        # Flare out into inner edge of bottom foot
        ((210.0, 106.0), (218.0, 92.0), (219.0, 74.0)),
        # Bottom-right foot closing back to bottom center
        ((220.0, 54.0), (210.0, 44.0), (194.0, 44.0)),
    ]

    path1 = _bezier_path(start, segs, close=True)
    ax.add_patch(PathPatch(path1, facecolor="#FFFFFF", edgecolor=theme["sub1"], linewidth=2.3, joinstyle="round", zorder=4))

    ms, msegs = _mirror_bezier_segments(start, segs, xm)
    path2 = _bezier_path(ms, msegs, close=True)
    ax.add_patch(PathPatch(path2, facecolor="#FFFFFF", edgecolor=theme["sub2"], linewidth=2.3, joinstyle="round", zorder=4))

    # Ligand ovals nestled inside the upper pockets
    oval1 = Ellipse((164.0, 425.0), width=40.0, height=58.0, angle=24.0,
                    facecolor=theme["sub1"], edgecolor=theme["sub1"], linewidth=1.0, zorder=5)
    oval2 = Ellipse((2.0 * xm - 164.0, 425.0), width=40.0, height=58.0, angle=-24.0,
                    facecolor=theme["sub2"], edgecolor=theme["sub2"], linewidth=1.0, zorder=5)
    ax.add_patch(oval1)
    ax.add_patch(oval2)


def _draw_crescent(ax, center: tuple[float, float], scale: float, angle_deg: float, color: str, *, mirror: bool = False) -> None:
    """Draw a sharp-horned smooth cubic Bezier crescent ligand shape."""
    # Canonical crescent opening toward bottom-right
    start = (-26.0, 11.0)
    segs = [
        # Outer convex arc (top-left -> top-right -> right)
        ((-12.0, 29.0), (19.0, 24.0), (25.0, 0.0)),
        # Lower horn curving inward slightly
        ((28.0, -14.0), (16.0, -24.0), (10.0, -28.0)),
        # Inner concave bite curving back to upper-left horn
        ((9.0, -8.0), (-6.0, 5.0), (-26.0, 11.0)),
    ]
    verts = [start]
    codes = [MplPath.MOVETO]
    for c1, c2, e in segs:
        verts.extend([c1, c2, e])
        codes.extend([MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4])
    verts.append(start)
    codes.append(MplPath.CLOSEPOLY)

    arr = np.asarray(verts, dtype=float) * scale
    if mirror:
        arr[:, 0] = -arr[:, 0]
    rad = np.deg2rad(angle_deg)
    rot = np.array([[np.cos(rad), -np.sin(rad)], [np.sin(rad), np.cos(rad)]])
    arr = arr @ rot.T + np.asarray(center)
    ax.add_patch(PathPatch(MplPath(arr, codes), facecolor=color, edgecolor="none", zorder=6))


def _draw_emblem(ax, theme: dict[str, object]) -> None:
    """Draw structured multi-component vector emblem (sender node + exchange bubbles + receiver node)."""
    # 1. Left organic sender node (deep layered core)
    s_start = (646.0, 306.0)
    s_segs = [
        ((636.0, 306.0), (630.0, 318.0), (639.0, 326.0)),
        ((646.0, 333.0), (648.0, 344.0), (660.0, 349.0)),
        ((672.0, 354.0), (677.0, 342.0), (687.0, 340.0)),
        ((699.0, 338.0), (703.0, 326.0), (696.0, 317.0)),
        ((690.0, 309.0), (684.0, 297.0), (670.0, 300.0)),
        ((659.0, 303.0), (654.0, 306.0), (646.0, 306.0)),
    ]
    ax.add_patch(PathPatch(_bezier_path(s_start, s_segs), facecolor=theme["emblem_cell_l"],
                           edgecolor=theme["emblem_core_l"], linewidth=1.3, zorder=4))

    # Inner nucleus
    n_start = (654.0, 314.0)
    n_segs = [
        ((646.0, 320.0), (649.0, 332.0), (660.0, 333.0)),
        ((671.0, 335.0), (680.0, 328.0), (678.0, 318.0)),
        ((676.0, 309.0), (662.0, 308.0), (654.0, 314.0)),
    ]
    ax.add_patch(PathPatch(_bezier_path(n_start, n_segs), facecolor=theme["emblem_core_l"],
                           edgecolor="none", zorder=5))

    # 2. Left signal bubble (with secreted quantum dots)
    bl = Ellipse((697.0, 367.0), width=52.0, height=34.0, angle=6.0,
                 facecolor=theme["emblem_bub_l"], edgecolor="none", alpha=0.92, zorder=5)
    ax.add_patch(bl)
    tail_l = MplPath([(681.0, 353.0), (678.0, 343.0), (691.0, 350.0), (681.0, 353.0)],
                     [MplPath.MOVETO, MplPath.LINETO, MplPath.LINETO, MplPath.CLOSEPOLY])
    ax.add_patch(PathPatch(tail_l, facecolor=theme["emblem_bub_l"], edgecolor="none", alpha=0.92, zorder=5))
    for dx, dy, r in ((685.0, 369.0, 2.3), (696.0, 362.0, 2.7), (705.0, 372.0, 2.2), (714.0, 365.0, 2.4)):
        ax.add_patch(Circle((dx, dy), r, facecolor=theme["emblem_core_l"], edgecolor="none", zorder=6))

    # 3. Right signal bubble (overlapping gently, with Y-shaped receptor motifs)
    br = Ellipse((742.0, 366.0), width=52.0, height=34.0, angle=-8.0,
                 facecolor=theme["emblem_bub_r"], edgecolor="none", alpha=0.88, zorder=5)
    ax.add_patch(br)
    tail_r = MplPath([(749.0, 352.0), (762.0, 344.0), (758.0, 356.0), (749.0, 352.0)],
                     [MplPath.MOVETO, MplPath.LINETO, MplPath.LINETO, MplPath.CLOSEPOLY])
    ax.add_patch(PathPatch(tail_r, facecolor=theme["emblem_bub_r"], edgecolor="none", alpha=0.88, zorder=5))
    # Tiny crisp Y-shaped binding motifs inside right bubble
    for cx, cy, ang in ((734.0, 369.0, 15.0), (748.0, 370.0, -18.0), (743.0, 359.0, 5.0)):
        rad = np.deg2rad(ang)
        c, s = np.cos(rad), np.sin(rad)

        def _rot(px, py):
            return cx + px * c - py * s, cy + px * s + py * c

        stem0, stem1 = _rot(0.0, -3.5), _rot(0.0, 0.8)
        arm_l, arm_r = _rot(-3.0, 4.2), _rot(3.0, 4.2)
        ax.plot([stem0[0], stem1[0]], [stem0[1], stem1[1]], color="#FFFFFF", linewidth=1.4, solid_capstyle="round", zorder=6)
        ax.plot([arm_l[0], stem1[0], arm_r[0]], [arm_l[1], stem1[1], arm_r[1]], color="#FFFFFF", linewidth=1.4, solid_capstyle="round", zorder=6)

    # Small white-ringed interaction node in overlap zone
    ax.add_patch(Circle((719.0, 365.0), 3.3, facecolor=theme["emblem_core_l"], edgecolor="#FFFFFF", linewidth=1.0, zorder=7))

    # 4. Right structured receiver organelle/node
    outer_r = Ellipse((800.0, 323.0), width=76.0, height=44.0, angle=-20.0,
                      facecolor=theme["emblem_cell_r"], edgecolor=theme["emblem_core_r"], linewidth=1.4, zorder=4)
    inner_r = Ellipse((799.0, 323.0), width=62.0, height=31.0, angle=-20.0,
                      facecolor="none", edgecolor=theme["emblem_core_r"], linewidth=1.0, alpha=0.85, zorder=5)
    ax.add_patch(outer_r)
    ax.add_patch(inner_r)

    # Stylized internal membrane folds (smooth curved arcs rotated -20°)
    ang_r = np.deg2rad(-20.0)
    cr, sr = np.cos(ang_r), np.sin(ang_r)

    def _tr(px, py):
        return 799.0 + px * cr - py * sr, 323.0 + px * sr + py * cr

    fold_defs = [
        ((-23.0, 5.0), (-11.0, 12.0), (-7.0, 1.0), (-16.0, -3.0)),
        ((-6.0, 11.0), (2.0, 8.0), (4.0, -2.0), (-4.0, -4.0)),
        ((9.0, 10.0), (20.0, 12.0), (23.0, 2.0), (14.0, -3.0)),
        ((-15.0, -11.0), (-4.0, -12.0), (-3.0, -4.0), (-10.0, -6.0)),
        ((6.0, -11.0), (17.0, -11.0), (18.0, -3.0), (10.0, -5.0)),
    ]
    for p0, p1, p2, p3 in fold_defs:
        fp = _bezier_path(_tr(*p0), [(_tr(*p1), _tr(*p2), _tr(*p3))], close=False)
        ax.add_patch(PathPatch(fp, facecolor="none", edgecolor=theme["emblem_core_r"], linewidth=1.25, capstyle="round", zorder=6))


def _draw_pie(ax, center: tuple[float, float], radius: float, values: list[float], colors: list[str],
              start_angle_deg: float, *, clockwise: bool = True, label_r_frac: float = 0.56,
              fontsize: float = 13.0) -> None:
    """Draw a crisp vector pie chart with exact angular order and luminance-aware bold percentages."""
    total = float(sum(values))
    cur = start_angle_deg
    cx, cy = center
    for val, col in zip(values, colors):
        span = 360.0 * (val / total)
        if clockwise:
            theta1, theta2 = cur - span, cur
            mid = cur - 0.5 * span
            cur -= span
        else:
            theta1, theta2 = cur, cur + span
            mid = cur + 0.5 * span
            cur += span
        wedge = Wedge((cx, cy), radius, theta1, theta2, facecolor=col, edgecolor="none", zorder=4)
        ax.add_patch(wedge)
        rad = np.deg2rad(mid)
        tx = cx + radius * label_r_frac * np.cos(rad)
        ty = cy + radius * label_r_frac * np.sin(rad)
        ax.text(tx, ty, f"{int(round(val))}%", ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color=_contrast_ink(col), zorder=6)


def main() -> None:
    theme = _resolve_theme()

    # Exact aspect ratio of ref_cutaway_zoom.png (898x560, aspect 1.6036)
    fig = plt.figure(figsize=(10.5, 6.55), dpi=160)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 898.0)
    ax.set_ylim(0.0, 560.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Crisp outer frame border
    ax.add_patch(Rectangle((2.0, 2.0), 894.0, 556.0, fill=False,
                           edgecolor="#111111", linewidth=1.5, zorder=20))

    # Centered bold title
    ax.text(449.0, 526.0, "耦合机制知识库构建与交互统计", ha="center", va="center",
            fontsize=24.5, fontweight="bold", color="#0F172A", zorder=10)

    # ------------------------------------------------------------------
    # LEFT PANEL: Cutaway bilayer + paired multi-subunit receptor diagram
    # ------------------------------------------------------------------
    # Membrane bilayer band (spans left side horizontally behind subunits)
    bx0, bw = 32.0, 386.0
    ax.add_patch(Rectangle((bx0, 286.0), bw, 24.0, facecolor=theme["bilayer_fill"],
                           edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((bx0, 310.0), bw, 7.0, facecolor=theme["bilayer_edge"],
                           edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((bx0, 279.0), bw, 7.0, facecolor=theme["bilayer_edge"],
                           edgecolor="none", zorder=2))

    # Symmetric paired multi-subunit channels (亚基 1 & 亚基 2)
    _draw_subunit_pair(ax, theme)

    # Upper interaction ligands (crescent shapes facing downward-inward toward pockets)
    _draw_crescent(ax, (108.0, 466.0), scale=0.84, angle_deg=-5.0, color=theme["agon"], mirror=False)
    _draw_crescent(ax, (342.0, 466.0), scale=0.84, angle_deg=5.0, color=theme["antag"], mirror=True)

    # Crisp italic scientific labels for ligands & channels
    ax.text(68.0, 498.0, "激活配体", ha="center", va="center",
            fontsize=15.0, fontweight="bold", fontstyle="italic", color=theme["agon"], zorder=10)
    ax.text(404.0, 434.0, "抑制配体", ha="center", va="center",
            fontsize=15.0, fontweight="bold", fontstyle="italic", color=theme["antag"], zorder=10)
    ax.text(225.0, 474.0, "界面配体", ha="center", va="center",
            fontsize=16.5, fontstyle="italic", color="#0F172A", zorder=10)
    ax.text(225.0, 21.0, "耦合通道", ha="center", va="center",
            fontsize=16.5, fontstyle="italic", color="#0F172A", zorder=10)

    # Flanking vertical functional-domain callout boxes (opaque white crossing bilayer)
    ax.add_patch(Rectangle((46.0, 198.0), 50.0, 178.0, facecolor="#FFFFFF",
                           edgecolor=theme["antag"], linewidth=3.4, zorder=6))
    ax.text(71.0, 287.0, "协同抑制区", rotation=90, ha="center", va="center",
            fontsize=15.0, fontweight="bold", color=theme["antag"], zorder=7)

    ax.add_patch(Rectangle((354.0, 198.0), 50.0, 178.0, facecolor="#FFFFFF",
                           edgecolor=theme["agon"], linewidth=3.4, zorder=6))
    ax.text(379.0, 287.0, "协同激活区", rotation=90, ha="center", va="center",
            fontsize=15.0, fontweight="bold", color=theme["agon"], zorder=7)

    # Vertical subunit labels beside lower intracellular domes
    ax.text(132.0, 184.0, "亚基 1", rotation=90, ha="center", va="center",
            fontsize=15.0, fontweight="bold", color=theme["sub1"], zorder=7)
    ax.text(318.0, 184.0, "亚基 2", rotation=90, ha="center", va="center",
            fontsize=15.0, fontweight="bold", color=theme["sub2_text"], zorder=7)

    # ------------------------------------------------------------------
    # RIGHT-TOP PANEL: Data-source pipeline -> arrow -> structured emblem
    # ------------------------------------------------------------------
    ax.text(612.0, 476.0, "•  标准数据库", ha="left", va="center",
            fontsize=18.0, color="#111827", zorder=10)
    ax.text(612.0, 444.0, "•  文献知识库", ha="left", va="center",
            fontsize=18.0, color="#111827", zorder=10)

    arrow = FancyArrowPatch((712.0, 429.0), (712.0, 389.0),
                            arrowstyle="-|>,head_length=8.5,head_width=4.8",
                            color="#0F172A", linewidth=1.8, zorder=9)
    ax.add_patch(arrow)

    _draw_emblem(ax, theme)

    # Multi-color bold geometric emblem wordmark
    wm_chars = ["机", "制", "知", "识", "库"]
    wm_xs = np.linspace(592.0, 840.0, len(wm_chars))
    for ch, x_pos, col in zip(wm_chars, wm_xs, theme["wordmark"]):
        ax.text(x_pos, 256.0, ch, ha="center", va="center",
                fontsize=34.0, fontweight="bold", color=col, zorder=10)

    # ------------------------------------------------------------------
    # RIGHT-BOTTOM PANEL: Stacked proportion pies + vertical summary + legends
    # ------------------------------------------------------------------
    # Vertical summary label & divider line
    ax.text(448.0, 114.0, "机制知识库", rotation=90, ha="center", va="center",
            fontsize=13.5, fontweight="bold", color="#1E293B", zorder=10)
    ax.text(473.0, 114.0, "约 2,021 对耦合关系", rotation=90, ha="center", va="center",
            fontsize=13.2, color="#1E293B", zorder=10)
    ax.plot([494.0, 494.0], [16.0, 212.0], color="#1E293B", linewidth=1.35, zorder=5)

    # Top pie (60% / 21% / 19%) — 19% top-right, 21% bottom-right, 60% left
    p1_cols = theme["pie1"]  # [60%, 21%, 19%]
    _draw_pie(
        ax,
        center=(558.0, 166.0),
        radius=50.0,
        values=[19.0, 21.0, 60.0],
        colors=[p1_cols[2], p1_cols[1], p1_cols[0]],
        start_angle_deg=90.0,
        clockwise=True,
        label_r_frac=0.58,
        fontsize=12.8,
    )

    # Bottom pie (48% / 52%) — 48% right, 52% left
    p2_cols = theme["pie2"]  # [48%, 52%]
    _draw_pie(
        ax,
        center=(558.0, 58.0),
        radius=49.0,
        values=[48.0, 52.0],
        colors=[p2_cols[0], p2_cols[1]],
        start_angle_deg=90.0,
        clockwise=True,
        label_r_frac=0.52,
        fontsize=12.8,
    )

    # Top pie right-aligned color-swatch legend
    top_legend = [
        (p1_cols[0], "分泌信号"),
        (p1_cols[1], "界面交互"),
        (p1_cols[2], "直接接触"),
    ]
    for idx, (col, lbl) in enumerate(top_legend):
        ly = 194.0 - idx * 28.0
        ax.add_patch(Rectangle((630.0, ly - 8.5), 18.0, 17.0, facecolor=col, edgecolor="none", zorder=6))
        ax.text(660.0, ly, lbl, ha="left", va="center", fontsize=15.5, color="#0F172A", zorder=10)

    # Bottom pie right-aligned color-swatch legend
    bot_legend = [
        (p2_cols[0], "异源复合体"),
        (p2_cols[1], "其他类型"),
    ]
    for idx, (col, lbl) in enumerate(bot_legend):
        ly = 73.0 - idx * 29.0
        ax.add_patch(Rectangle((630.0, ly - 8.5), 18.0, 17.0, facecolor=col, edgecolor="none", zorder=6))
        ax.text(660.0, ly, lbl, ha="left", va="center", fontsize=15.5, color="#0F172A", zorder=10)

    # Resolve output path (supports .png, .svg, .pdf)
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_kwargs = {"facecolor": "#FFFFFF"}
    if out_path.suffix.lower() == ".png":
        save_kwargs["dpi"] = 180
    fig.savefig(str(out_path), **save_kwargs)
    plt.close(fig)


if __name__ == "__main__":
    main()
