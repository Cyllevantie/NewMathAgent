# -*- coding: utf-8 -*-
"""1:1 replication of d08901 (散点生长曲线突变示意与柱状面板 | 高密复合数据面板 | Cell).

Chinese-localized & domain-desensitized standalone pure matplotlib script.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c: str) -> tuple[float, float, float]:
    return mcolors.to_rgb(c)


def _blend(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    a = np.array(_hex_to_rgb(c1))
    b = np.array(_hex_to_rgb(c2))
    return tuple((1.0 - t) * a + t * b)


def _get_colors() -> dict:
    """Return default reference palette or theme-recolored palette when env vars are set."""
    recolor_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_cmap:
        if recolor_pal:
            pal = list(get_palette("auto"))
            while len(pal) < 8:
                pal.extend(pal)
        else:
            cm = plt.get_cmap(recolor_cmap)
            pal = [mcolors.to_hex(cm(v)) for v in np.linspace(0.12, 0.90, 8)]
        c_wt = pal[0]
        c_s1 = pal[1]
        c_s5 = pal[2]
        c_s6 = pal[3]
        c_sg = pal[4]
        c_s10 = pal[5]
        c_s13 = pal[6]
        c_ctrl = pal[7]
        c_glow_s1 = pal[1]
        c_glow_s10 = pal[5]
        c_pill = mcolors.to_hex(_blend(pal[2], "#FFFFFF", 0.35))
        c_pill_s10 = mcolors.to_hex(_blend(pal[5], "#FFFFFF", 0.40))
        c_cap = mcolors.to_hex(_blend(pal[7], "#FFFFFF", 0.35))
        is_recolor = True
    else:
        c_wt = "#111111"
        c_s1 = "#C8421B"
        c_s5 = "#5B7124"
        c_s6 = "#8D2F7D"
        c_sg = "#C97A9B"
        c_s10 = "#2340C7"
        c_s13 = "#B87719"
        c_ctrl = "#5BA79B"
        c_glow_s1 = "#D8CF82"
        c_glow_s10 = "#D8CF82"
        c_pill = "#D9DF8E"
        c_pill_s10 = "#D9DF8E"
        c_cap = "#B7B7B9"
        is_recolor = False

    return {
        "a_groups": [c_wt, c_s1, c_s5, c_s6, c_sg, c_s10, c_s13, c_ctrl],
        "wt": c_wt,
        "s1": c_s1,
        "s10": c_s10,
        "glow_s1": c_glow_s1,
        "glow_s10": c_glow_s10,
        "pill_s1": c_pill,
        "pill_s10": c_pill_s10,
        "cap": c_cap,
        "is_recolor": is_recolor,
    }


def _style_axis_clean(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", which="major", width=1.1, length=4.2, color="#111111", labelsize=9.5)
    ax.tick_params(axis="both", which="minor", width=0.75, length=2.4, color="#111111")


def _build_panel_a(fig: plt.Figure, colors: dict) -> None:
    ax = fig.add_axes([0.095, 0.705, 0.355, 0.215])
    _style_axis_clean(ax)

    labels = [
        "基准组",
        "变体 S1",
        "变体 S5",
        "变体 S6",
        "控制端\n模块",
        "变体 S10",
        "变体 S13",
        "尾部对照",
    ]
    # Reconstructed representative values matching reference log positions
    data = [
        np.array([1080.0, 1280.0, 1880.0, 2650.0]),
        np.array([145.0, 310.0, 880.0, 1320.0]),
        np.array([205.0, 330.0, 620.0, 1080.0]),
        np.array([540.0, 690.0, 1420.0, 2620.0]),
        np.array([10.0, 10.0, 28.0]),
        np.array([10.0, 10.0, 28.0]),
        np.array([420.0, 790.0, 1180.0, 1460.0]),
        np.array([10.0, 10.0, 10.0]),
    ]
    # Horizontal offsets within each group matching spread in reference
    offsets = [
        np.array([-0.14, 0.14, -0.05, 0.04]),
        np.array([-0.02, 0.09, -0.08, 0.03]),
        np.array([0.04, -0.07, 0.02, 0.09]),
        np.array([-0.14, 0.14, 0.02, -0.03]),
        np.array([-0.06, 0.06, 0.0]),
        np.array([-0.07, 0.07, 0.0]),
        np.array([0.02, -0.04, 0.05, -0.01]),
        np.array([-0.16, 0.0, 0.16]),
    ]

    lod = 10.0
    ax.axhline(lod, color="#111111", linestyle=(0, (1.8, 1.8)), linewidth=1.15, zorder=1)

    grp_colors = colors["a_groups"]
    for i, (vals, offs, col) in enumerate(zip(data, offsets, grp_colors)):
        xs = i + offs
        ax.scatter(xs, vals, s=26, color=col, edgecolors="none", zorder=4, clip_on=False)
        mean_v = float(np.mean(vals))
        sd_v = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        # Mean horizontal bar
        ax.plot([i - 0.30, i + 0.30], [mean_v, mean_v], color=col, linewidth=1.65, zorder=3)
        if i < 7 and sd_v > 0:
            lo = max(lod, mean_v - sd_v)
            hi = mean_v + sd_v
            if hi > lo:
                ax.plot([i, i], [lo, hi], color=col, linewidth=1.1, zorder=2.5)
                if mean_v - sd_v >= lod:
                    ax.plot([i - 0.14, i + 0.14], [lo, lo], color=col, linewidth=1.05, zorder=2.5)
                ax.plot([i - 0.14, i + 0.14], [hi, hi], color=col, linewidth=1.05, zorder=2.5)

    ax.set_yscale("log")
    ax.set_xlim(-0.62, 7.65)
    ax.set_ylim(5.5, 1.2e4)
    ax.set_yticks([10, 100, 1000, 10000])
    ax.set_yticklabels(["检出限", r"$10^2$", r"$10^3$", r"$10^4$"], fontsize=9.8)
    ax.yaxis.set_minor_locator(
        matplotlib.ticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12)
    )
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())

    ax.set_xticks(range(8))
    ax.set_xticklabels(labels, rotation=42, ha="right", rotation_mode="anchor", fontsize=9.4)
    ax.set_ylabel("输出幅值 (a.u.)", fontsize=11.0, labelpad=6)

    # Significance brackets above axis top
    brackets = [
        (0, 1, 4.1e3, "*"),
        (0, 2, 6.8e3, "*"),
        (0, 4, 1.15e4, "****"),
        (0, 5, 1.95e4, "****"),
        (0, 7, 3.25e4, "****"),
    ]
    for x0, x1, y_bar, star in brackets:
        ax.plot([x0, x1], [y_bar, y_bar], color="#111111", linewidth=1.15, clip_on=False)
        ax.text(
            0.5 * (x0 + x1),
            y_bar * 0.96,
            star,
            ha="center",
            va="bottom",
            fontsize=11.0 if star == "*" else 10.2,
            fontweight="bold",
            color="#111111",
            clip_on=False,
        )


def _stem_nodes(
    start: tuple[float, float],
    angle_deg: float,
    n_pairs: int,
    step: float = 0.88,
    half_width: float = 0.72,
    bulges: dict[int, tuple[float, float]] | None = None,
) -> tuple[list[tuple[float, float]], list[tuple[float, float]], list[tuple[int, int]]]:
    """Generate two parallel node chains for a stem along angle_deg."""
    rad = np.deg2rad(angle_deg)
    u = np.array([np.cos(rad), np.sin(rad)])
    perp = np.array([-np.sin(rad), np.cos(rad)])  # left normal
    p0 = np.array(start, dtype=float)
    left_pts = []
    right_pts = []
    pairs = []
    bulges = bulges or {}
    for k in range(n_pairs):
        dl, dr = bulges.get(k, (0.0, 0.0))
        c = p0 + k * step * u
        lp = c + (half_width + dl) * perp
        rp = c - (half_width + dr) * perp
        left_pts.append((float(lp[0]), float(lp[1])))
        right_pts.append((float(rp[0]), float(rp[1])))
        pairs.append((k, k))
    return left_pts, right_pts, pairs


def _hairpin_loop(
    p_left: tuple[float, float],
    p_right: tuple[float, float],
    angle_deg: float,
    n_loop: int = 4,
    bulge: float = 1.15,
) -> list[tuple[float, float]]:
    """Smooth rounded hairpin loop nodes going from p_left to p_right."""
    pl = np.array(p_left, dtype=float)
    pr = np.array(p_right, dtype=float)
    mid = 0.5 * (pl + pr)
    rad = np.deg2rad(angle_deg)
    u = np.array([np.cos(rad), np.sin(rad)])
    perp = np.array([-np.sin(rad), np.cos(rad)])
    hw = 0.5 * np.linalg.norm(pl - pr)
    center = mid + 0.55 * bulge * u
    rx = max(hw * 1.15, 0.85)
    ry = max(bulge * 0.95, 0.85)
    angles = np.linspace(np.pi * 0.82, -np.pi * 0.82, n_loop + 2)[1:-1]
    pts = []
    for a in angles:
        # start near perp (+), arc through u (+), end near -perp (-)
        pt = center + rx * np.sin(a) * perp + ry * np.cos(a) * u
        pts.append((float(pt[0]), float(pt[1])))
    return pts


def _build_s1_geometry() -> tuple[
    list[tuple[float, float]],
    list[tuple[int, int]],
    set[int],
    list[tuple[int, str, tuple[float, float]]],
]:
    """Build exact Y-shaped branched topology for Panel B (lowSS1)."""
    # Bottom vertical stem: 8 pairs
    b_l, b_r, _ = _stem_nodes((0.0, 0.0), 90.0, 8, step=0.88, half_width=0.72)

    # Junction center around (0, 8.2)
    # Upper-left arm (angle ~134 deg): 9 pairs with internal bulge
    la_bulges = {3: (0.45, 0.25), 4: (0.45, 0.25), 7: (0.22, 0.15)}
    la_l, la_r, _ = _stem_nodes((-1.55, 8.15), 134.0, 10, step=0.86, half_width=0.70, bulges=la_bulges)
    la_loop = _hairpin_loop(la_l[-1], la_r[-1], 134.0, n_loop=4, bulge=1.08)

    # Upper-right arm (angle ~34 deg): 7 pairs with small bulge
    ra_bulges = {3: (0.25, 0.30)}
    ra_l, ra_r, _ = _stem_nodes((1.55, 7.60), 34.0, 7, step=0.86, half_width=0.70, bulges=ra_bulges)
    ra_loop = _hairpin_loop(ra_l[-1], ra_r[-1], 34.0, n_loop=4, bulge=1.08)

    # Extra junction nodes bridging la_r[0] -> ra_l[0]
    j_mid = [
        (-0.75, 8.25),
        (-0.02, 8.38),
        (0.75, 8.22),
    ]
    # Extra lower-left junction transition node
    j_left = [(-1.25, 7.25)]
    # Extra lower-right junction transition node
    j_right = [(1.28, 6.72)]

    # Assemble ordered backbone chain: bottom-left up -> left arm outer -> tip -> left arm inner
    # -> junction arc -> right arm upper -> tip -> right arm lower -> bottom-right down
    nodes: list[tuple[float, float]] = []
    # 0..7: bottom left stem ascending
    nodes.extend(b_l)
    idx_jl = len(nodes)
    nodes.extend(j_left)
    idx_lal_start = len(nodes)
    nodes.extend(la_l)
    nodes.extend(la_loop)
    idx_lar_end = len(nodes)
    la_r_rev = list(reversed(la_r))
    nodes.extend(la_r_rev)
    idx_jmid_start = len(nodes)
    nodes.extend(j_mid)
    idx_ral_start = len(nodes)
    nodes.extend(ra_l)
    nodes.extend(ra_loop)
    idx_rar_end = len(nodes)
    ra_r_rev = list(reversed(ra_r))
    nodes.extend(ra_r_rev)
    idx_jr = len(nodes)
    nodes.extend(j_right)
    idx_br_start = len(nodes)
    nodes.extend(reversed(b_r))

    pairs: list[tuple[int, int]] = []
    # Bottom stem pairs
    for k in range(8):
        pairs.append((k, idx_br_start + (7 - k)))
    # Left arm pairs
    for k in range(10):
        pairs.append((idx_lal_start + k, idx_lar_end + (9 - k)))
    # Right arm pairs
    for k in range(7):
        pairs.append((idx_ral_start + k, idx_rar_end + (6 - k)))

    # Mutated node indices mirroring Panel B visual pattern
    mutated: set[int] = set(range(0, 8))  # bottom-left 8 nodes
    mutated.update([idx_jl, idx_lal_start + 1, idx_lal_start + 2])
    mutated.update([idx_lal_start + 6, idx_lal_start + 7, idx_lal_start + 8])
    mutated.update([idx_lar_end + 8, idx_lar_end + 9])  # near junction on inner side
    mutated.update([idx_jmid_start + 1, idx_jmid_start + 2])
    mutated.update([idx_ral_start + 1, idx_ral_start + 2, idx_ral_start + 3, idx_ral_start + 4])

    # Numeric index callouts around structure (80, 90, 100, 110, 120, 130)
    callouts = [
        (6, "80", (-1.55, 0.0)),
        (idx_lal_start + 3, "90", (-1.20, -1.15)),
        (idx_lal_start + 12, "100", (1.25, 1.40)),
        (idx_jmid_start + 1, "110", (0.0, 1.40)),
        (idx_ral_start + 8, "120", (1.20, 1.25)),
        (idx_br_start + 1, "130", (1.55, 0.0)),
    ]
    return nodes, pairs, mutated, callouts


def _build_panel_b(fig: plt.Figure, colors: dict) -> None:
    ax = fig.add_axes([0.015, 0.345, 0.238, 0.275])
    ax.set_aspect("equal")
    ax.axis("off")

    nodes, pairs, mutated, callouts = _build_s1_geometry()
    xs = [p[0] for p in nodes]
    ys = [p[1] for p in nodes]

    # Backbone lines
    for i in range(len(nodes) - 1):
        ax.plot(
            [nodes[i][0], nodes[i + 1][0]],
            [nodes[i][1], nodes[i + 1][1]],
            color="#333333",
            linewidth=0.95,
            zorder=1,
        )
    # Base-pair dashes
    for a, b in pairs:
        ax.plot(
            [nodes[a][0], nodes[b][0]],
            [nodes[a][1], nodes[b][1]],
            color="#666666",
            linewidth=0.75,
            zorder=1,
        )

    # Neutral desensitized node code letters (not A/U/G/C)
    codes = ["P", "Q", "R", "S"]
    r_node = 0.43
    mut_col = colors["s1"]
    for i, (nx, ny) in enumerate(nodes):
        is_mut = i in mutated
        fc = mut_col if is_mut else "#FFFFFF"
        ec = "#111111"
        tc = "#FFFFFF" if is_mut else "#222222"
        circ = Circle((nx, ny), radius=r_node, facecolor=fc, edgecolor=ec, linewidth=0.72, zorder=3)
        ax.add_patch(circ)
        ax.text(
            nx,
            ny,
            codes[(i * 7 + 3) % 4],
            ha="center",
            va="center",
            fontsize=4.6,
            fontweight="bold" if is_mut else "normal",
            color=tc,
            zorder=4,
        )

    # Tick marks & numeric labels (80..130)
    for idx, label, offset in callouts:
        nx, ny = nodes[idx]
        ox, oy = offset
        tx, ty = nx + ox, ny + oy
        ax.plot(
            [nx + 0.45 * ox, nx + 0.72 * ox],
            [ny + 0.45 * oy, ny + 0.72 * oy],
            color="#333333",
            linewidth=0.65,
            zorder=2,
        )
        ax.text(tx, ty, label, ha="center", va="center", fontsize=6.3, color="#222222", zorder=5)

    # Legend at top-right of Panel B
    leg_x, leg_y = -0.35, 13.45
    ax.add_patch(
        Circle((leg_x, leg_y), radius=0.58, facecolor=mut_col, edgecolor="#111111", linewidth=0.95, zorder=5)
    )
    ax.text(leg_x, leg_y, "N", ha="center", va="center", fontsize=6.8, fontweight="bold", color="#FFFFFF", zorder=6)
    ax.text(leg_x + 0.95, leg_y, "突变\n节点", ha="left", va="center", fontsize=9.2, color="#111111", linespacing=1.12)

    ax.set_xlim(min(xs) - 2.0, max(xs) + 2.2)
    ax.set_ylim(min(ys) - 1.1, max(ys) + 2.0)


def _build_s10_geometry() -> tuple[
    list[tuple[float, float]],
    list[tuple[int, int]],
    list[tuple[int, int]],
    set[int],
    list[tuple[int, str, tuple[float, float]]],
    tuple[float, float, float, float],
]:
    """Build exact two-domain branched topology for Panel C (lowSS10)."""
    # Left domain bottom stem: 5 pairs vertical at x=-6.2
    x0 = -5.8
    b_l, b_r, _ = _stem_nodes((x0, 0.0), 90.0, 5, step=0.88, half_width=0.72)

    # Central multi-branch loop centered around (x0, 7.6) with 4 stems radiating
    cx, cy = x0, 7.6
    # Radiating stems:
    # 1. Left-down stem (angle 165 deg)
    s1_l, s1_r, _ = _stem_nodes((cx - 3.05, cy + 0.95), 158.0, 3, step=0.84, half_width=0.68)
    s1_lp = _hairpin_loop(s1_l[-1], s1_r[-1], 158.0, n_loop=4, bulge=1.02)

    # 2. Upper-left stem (angle 115 deg)
    s2_l, s2_r, _ = _stem_nodes((cx - 0.85, cy + 3.05), 112.0, 4, step=0.84, half_width=0.68)
    s2_lp = _hairpin_loop(s2_l[-1], s2_r[-1], 112.0, n_loop=4, bulge=1.02)

    # 3. Upper-right stem (angle 65 deg)
    s3_bulge = {2: (0.28, 0.25)}
    s3_l, s3_r, _ = _stem_nodes((cx + 2.05, cy + 2.45), 58.0, 5, step=0.84, half_width=0.68, bulges=s3_bulge)
    s3_lp = _hairpin_loop(s3_l[-1], s3_r[-1], 58.0, n_loop=4, bulge=1.02)

    # 4. Lower-right stem (angle -18 deg)
    s4_l, s4_r, _ = _stem_nodes((cx + 3.05, cy - 0.55), -18.0, 3, step=0.84, half_width=0.68)
    s4_lp = _hairpin_loop(s4_l[-1], s4_r[-1], -18.0, n_loop=4, bulge=1.02)

    # Loop arcs between stems
    def _arc_pts(a0_deg: float, a1_deg: float, n: int, r: float = 2.95) -> list[tuple[float, float]]:
        angs = np.deg2rad(np.linspace(a0_deg, a1_deg, n + 2)[1:-1])
        return [(float(cx + r * np.cos(a)), float(cy + r * np.sin(a))) for a in angs]

    arc_b_s1 = _arc_pts(248, 178, 4)
    arc_s1_s2 = _arc_pts(145, 118, 2)
    arc_s2_s3 = _arc_pts(92, 66, 2)
    arc_s3_s4 = _arc_pts(35, -2, 3)
    arc_s4_b = _arc_pts(-35, -68, 3)

    # Connector line at bottom with 2 white nodes
    conn_nodes = [(x0 + 3.0, -0.05), (x0 + 7.2, -0.05)]

    # Right domain: tall vertical stem-loop (14 pairs + 4-node loop)
    rx0 = 6.2
    r_bulges = {4: (0.28, 0.28), 9: (0.24, 0.24)}
    r_l, r_r, _ = _stem_nodes((rx0, 0.0), 90.0, 14, step=0.88, half_width=0.72, bulges=r_bulges)
    r_lp = _hairpin_loop(r_l[-1], r_r[-1], 90.0, n_loop=4, bulge=1.05)

    nodes: list[tuple[float, float]] = []
    backbone_edges: list[tuple[int, int]] = []
    pairs: list[tuple[int, int]] = []

    def _add_chain(pts: list[tuple[float, float]], link_prev: bool = True) -> int:
        start_idx = len(nodes)
        for k, pt in enumerate(pts):
            nodes.append(pt)
            if k > 0:
                backbone_edges.append((start_idx + k - 1, start_idx + k))
            elif link_prev and start_idx > 0:
                backbone_edges.append((start_idx - 1, start_idx))
        return start_idx

    # Build left domain continuous chain
    i_bl = _add_chain(b_l, link_prev=False)
    i_ab1 = _add_chain(arc_b_s1)
    i_s1l = _add_chain(s1_l)
    i_s1lp = _add_chain(s1_lp)
    i_s1r = _add_chain(list(reversed(s1_r)))
    i_a12 = _add_chain(arc_s1_s2)
    i_s2l = _add_chain(s2_l)
    i_s2lp = _add_chain(s2_lp)
    i_s2r = _add_chain(list(reversed(s2_r)))
    i_a23 = _add_chain(arc_s2_s3)
    i_s3l = _add_chain(s3_l)
    i_s3lp = _add_chain(s3_lp)
    i_s3r = _add_chain(list(reversed(s3_r)))
    i_a34 = _add_chain(arc_s3_s4)
    i_s4l = _add_chain(s4_l)
    i_s4lp = _add_chain(s4_lp)
    i_s4r = _add_chain(list(reversed(s4_r)))
    i_a4b = _add_chain(arc_s4_b)
    i_br = _add_chain(list(reversed(b_r)))

    # Connector chain
    i_conn = _add_chain(conn_nodes)

    # Right domain chain
    i_rl = _add_chain(r_l)
    i_rlp = _add_chain(r_lp)
    i_rr = _add_chain(list(reversed(r_r)))

    # Pairs
    for k in range(5):
        pairs.append((i_bl + k, i_br + (4 - k)))
    for k in range(3):
        pairs.append((i_s1l + k, i_s1r + (2 - k)))
    for k in range(4):
        pairs.append((i_s2l + k, i_s2r + (3 - k)))
    for k in range(5):
        pairs.append((i_s3l + k, i_s3r + (4 - k)))
    for k in range(3):
        pairs.append((i_s4l + k, i_s4r + (2 - k)))
    for k in range(14):
        pairs.append((i_rl + k, i_rr + (13 - k)))

    # Mutated blue node indices mimicking Panel C
    mutated: set[int] = {
        i_bl + 1,
        i_bl + 2,
        i_br + 1,
        i_br + 3,
        i_br + 4,
        i_s1l + 1,
        i_s1lp + 1,
        i_s2l + 1,
        i_s2l + 2,
        i_s2r + 1,
        i_s3l + 2,
        i_s3l + 3,
        i_s3lp + 2,
        i_s3r + 1,
        i_s3r + 2,
        i_s4l + 1,
        i_s4r + 1,
        i_a4b + 1,
        i_rl + 1,
        i_rl + 4,
        i_rl + 9,
        i_rr + 1,
        i_rr + 3,
        i_rr + 11,
        i_rr + 13,
    }

    callouts = [
        (i_bl + 4, "5060", (-2.05, -0.35)),
        (i_ab1 + 2, "5070", (-2.15, -0.35)),
        (i_s1r + 1, "5080", (-0.95, 1.75)),
        (i_s2lp + 0, "5090", (-1.65, 1.10)),
        (i_s3lp + 1, "5100", (1.65, 1.15)),
        (i_s3r + 4, "5120", (1.75, -0.55)),
        (i_s4lp + 2, "5130", (1.85, -0.95)),
        (i_br + 1, "5140", (1.80, 0.0)),
        (i_br + 3, "5150", (1.80, 0.0)),
        (i_rl + 3, "5160", (-1.85, 0.0)),
        (i_rl + 9, "5170", (-1.85, 0.0)),
        (i_rr + 4, "5180", (1.85, 0.0)),
        (i_rr + 10, "5190", (1.85, 0.0)),
    ]
    # Start-anchor bracket box around bottom 3 left-stem nodes
    box = (x0 - 1.25, -0.45, 1.05, 2.68)
    return nodes, backbone_edges, pairs, mutated, callouts, box


def _build_panel_c(fig: plt.Figure, colors: dict) -> None:
    ax = fig.add_axes([0.012, 0.015, 0.245, 0.305])
    ax.set_aspect("equal")
    ax.axis("off")

    nodes, backbone_edges, pairs, mutated, callouts, box = _build_s10_geometry()
    xs = [p[0] for p in nodes]
    ys = [p[1] for p in nodes]

    # Backbone lines
    for a, b in backbone_edges:
        ax.plot(
            [nodes[a][0], nodes[b][0]],
            [nodes[a][1], nodes[b][1]],
            color="#444444",
            linewidth=0.68,
            zorder=1,
        )
    # Pair ticks
    for a, b in pairs:
        ax.plot(
            [nodes[a][0], nodes[b][0]],
            [nodes[a][1], nodes[b][1]],
            color="#777777",
            linewidth=0.55,
            zorder=1,
        )

    # Start anchor box bracket
    bx, by, bw, bh = box
    ax.add_patch(
        Rectangle(
            (bx, by),
            bw,
            bh,
            facecolor="none",
            edgecolor="#111111",
            linewidth=0.95,
            zorder=2,
        )
    )
    ax.text(bx - 0.35, by + 0.5 * bh, "起始\n锚点", ha="right", va="center", fontsize=8.0, color="#111111", linespacing=1.12)

    codes = ["P", "Q", "R", "S"]
    r_node = 0.39
    mut_col = colors["s10"]
    for i, (nx, ny) in enumerate(nodes):
        is_mut = i in mutated
        fc = mut_col if is_mut else "#FFFFFF"
        ec = "#111111"
        tc = "#FFFFFF" if is_mut else "#222222"
        circ = Circle((nx, ny), radius=r_node, facecolor=fc, edgecolor=ec, linewidth=0.55, zorder=3)
        ax.add_patch(circ)
        ax.text(
            nx,
            ny,
            codes[(i * 5 + 1) % 4],
            ha="center",
            va="center",
            fontsize=3.4,
            fontweight="bold" if is_mut else "normal",
            color=tc,
            zorder=4,
        )

    for idx, label, offset in callouts:
        nx, ny = nodes[idx]
        ox, oy = offset
        tx, ty = nx + ox, ny + oy
        ax.plot(
            [nx + 0.35 * ox, nx + 0.62 * ox],
            [ny + 0.35 * oy, ny + 0.62 * oy],
            color="#444444",
            linewidth=0.5,
            zorder=2,
        )
        ax.text(tx, ty, label, ha="center", va="center", fontsize=4.8, color="#222222", zorder=5)

    # Legend at top-right of Panel C
    leg_x, leg_y = 2.95, 15.2
    ax.add_patch(
        Circle((leg_x, leg_y), radius=0.72, facecolor=mut_col, edgecolor="#111111", linewidth=0.95, zorder=5)
    )
    ax.text(leg_x, leg_y, "N", ha="center", va="center", fontsize=6.6, fontweight="bold", color="#FFFFFF", zorder=6)
    ax.text(leg_x + 1.15, leg_y, "突变\n节点", ha="left", va="center", fontsize=9.2, color="#111111", linespacing=1.12)

    ax.set_xlim(min(xs) - 3.2, max(xs) + 2.6)
    ax.set_ylim(min(ys) - 1.2, max(ys) + 1.8)


def _build_growth_panel(
    fig: plt.Figure,
    rect: list[float],
    wt_vals: np.ndarray,
    wt_err_lo: np.ndarray,
    wt_err_hi: np.ndarray,
    mut_vals: np.ndarray,
    mut_err_lo: np.ndarray,
    mut_err_hi: np.ndarray,
    mut_label: str,
    mut_color: str,
    wt_color: str,
    stars: list[tuple[float, float, str]],
) -> None:
    ax = fig.add_axes(rect)
    _style_axis_clean(ax)
    hours = np.array([1.0, 12.0, 24.0, 48.0])

    ax.errorbar(
        hours,
        wt_vals,
        yerr=[wt_err_lo, wt_err_hi],
        color=wt_color,
        marker="o",
        markersize=4.5,
        linewidth=1.35,
        capsize=3.0,
        elinewidth=1.05,
        capthick=1.0,
        label="基准组",
        zorder=4,
    )
    ax.errorbar(
        hours,
        mut_vals,
        yerr=[mut_err_lo, mut_err_hi],
        color=mut_color,
        marker="o",
        markersize=4.5,
        linewidth=1.35,
        capsize=3.0,
        elinewidth=1.05,
        capthick=1.0,
        label=mut_label,
        zorder=3,
    )

    for sx, sy, st in stars:
        ax.text(sx, sy, st, ha="center", va="top", fontsize=11.5, fontweight="bold", color=mut_color, zorder=5)

    ax.set_yscale("log")
    ax.set_xlim(-1.0, 51.0)
    ax.set_ylim(1.0e3, 1.35e8)
    ax.set_xticks([0, 12, 24, 36, 48])
    ax.set_yticks([1e3, 1e4, 1e5, 1e6, 1e7, 1e8])
    ax.yaxis.set_minor_locator(
        matplotlib.ticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12)
    )
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())

    ax.set_xlabel("运行时间 (h)", fontsize=10.8, labelpad=4)
    ax.set_ylabel("输出幅值 (a.u.)", fontsize=10.8, labelpad=4)
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(0.99, 0.04), fontsize=9.8, handlelength=2.0)


def _draw_glow(ax: plt.Axes, cx: float, cy: float, rx: float, ry: float, color_hex: str, peak_alpha: float) -> None:
    """Draw a smooth elliptical Gaussian glow halo using imshow."""
    n = 128
    gx = np.linspace(-1.0, 1.0, n)
    gy = np.linspace(-1.0, 1.0, n)
    xx, yy = np.meshgrid(gx, gy)
    r2 = xx * xx + yy * yy
    alpha = peak_alpha * np.exp(-2.8 * r2) * np.clip(1.0 - r2, 0.0, 1.0) ** 0.35
    rgb = _hex_to_rgb(color_hex)
    rgba = np.zeros((n, n, 4), dtype=float)
    rgba[:, :, 0] = rgb[0]
    rgba[:, :, 1] = rgb[1]
    rgba[:, :, 2] = rgb[2]
    rgba[:, :, 3] = alpha
    ax.imshow(
        rgba,
        extent=[cx - rx, cx + rx, cy - ry, cy + ry],
        origin="lower",
        aspect="auto",
        zorder=0,
        interpolation="bilinear",
    )


def _draw_s1_silhouette(ax: plt.Axes, ox: float, oy: float, scale: float, mut_col: str | None) -> None:
    """Crisp black (and optional colored mutated segments) Y-shaped hairpin silhouette."""
    lw = 2.0
    # Left & right vertical base lines connecting to baseline
    def P(dx: float, dy: float) -> tuple[float, float]:
        return (ox + dx * scale, oy + dy * scale)

    # Full backbone polyline mimicking Y-shaped lowSS1 reporter
    pts_left = [
        P(-1.35, 0.0), P(-0.22, 0.0), P(-0.22, 0.62),
        P(-0.78, 1.15), P(-0.98, 1.38), P(-1.25, 1.65),
        P(-1.12, 1.88), P(-0.88, 1.62), P(-0.66, 1.40),
        P(-0.26, 1.02),
    ]
    pts_mid = [P(-0.26, 1.02), P(0.05, 1.10), P(0.32, 0.98)]
    pts_right = [
        P(0.32, 0.98), P(0.68, 1.24), P(0.95, 1.14),
        P(0.84, 0.90), P(0.56, 0.72), P(0.22, 0.56),
        P(0.22, 0.0), P(1.25, 0.0),
    ]
    for seg in (pts_left, pts_mid, pts_right):
        ax.plot([p[0] for p in seg], [p[1] for p in seg], color="#111111", linewidth=lw, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    if mut_col is not None:
        # Highlighted mutated segments matching reference orange-red pattern
        hl_segs = [
            [P(-0.22, 0.02), P(-0.22, 0.58)],
            [P(-0.82, 1.20), P(-1.05, 1.44)],
            [P(-0.62, 1.36), P(-0.34, 1.10)],
            [P(0.34, 0.99), P(0.64, 1.20)],
        ]
        for seg in hl_segs:
            ax.plot([p[0] for p in seg], [p[1] for p in seg], color=mut_col, linewidth=lw * 1.18, solid_capstyle="round", zorder=4)


def _draw_s10_silhouette(ax: plt.Axes, ox: float, oy: float, scale: float, mut_col: str | None) -> None:
    """Crisp two-domain silhouette mimicking lowSS10 reporter."""
    lw = 1.95
    def P(dx: float, dy: float) -> tuple[float, float]:
        return (ox + dx * scale, oy + dy * scale)

    # Left multi-arm loop + bottom baseline + tall right stem-loop
    left_dom = [
        P(-1.55, 0.0), P(-0.78, 0.0), P(-0.78, 0.50),
        P(-1.12, 0.72), P(-1.05, 0.98), P(-1.42, 1.18), P(-1.32, 1.36), P(-0.92, 1.18),
        P(-0.80, 1.32), P(-0.96, 1.66), P(-0.72, 1.76), P(-0.56, 1.42),
        P(-0.36, 1.44), P(-0.18, 1.76), P(0.06, 1.64), P(-0.14, 1.30),
        P(-0.08, 1.12), P(0.28, 1.06), P(0.28, 0.86), P(-0.10, 0.82),
        P(-0.22, 0.58), P(-0.52, 0.48), P(-0.52, 0.0),
    ]
    bridge = [P(-0.52, 0.0), P(0.62, 0.0)]
    right_dom = [
        P(0.62, 0.0), P(0.62, 1.46), P(0.74, 1.58), P(0.86, 1.46), P(0.86, 0.0), P(1.45, 0.0),
    ]
    for seg in (left_dom, bridge, right_dom):
        ax.plot([p[0] for p in seg], [p[1] for p in seg], color="#111111", linewidth=lw, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    if mut_col is not None:
        hl_segs = [
            [P(-0.78, 0.14), P(-0.78, 0.46)],
            [P(-1.38, 1.18), P(-1.26, 1.34)],
            [P(-0.94, 1.60), P(-0.74, 1.72)],
            [P(-0.18, 1.72), P(0.02, 1.62)],
            [P(-0.52, 0.0), P(-0.52, 0.42)],
            [P(0.62, 0.30), P(0.62, 0.65)],
            [P(0.86, 0.05), P(0.86, 0.45)],
            [P(0.86, 0.92), P(0.86, 1.32)],
        ]
        for seg in hl_segs:
            ax.plot([p[0] for p in seg], [p[1] for p in seg], color=mut_col, linewidth=lw * 1.18, solid_capstyle="round", zorder=4)


def _draw_reporter_row(
    ax: plt.Axes,
    y_base: float,
    title: str,
    draw_fn,
    mut_col: str,
    glow_left: str,
    glow_right: str,
    pill_col: str,
    cap_col: str,
    alpha_left: float,
    alpha_right: float,
) -> None:
    ax.text(0.50, y_base + 0.315, title, ha="center", va="center", fontsize=11.6, fontweight="bold", color="#111111")

    for side_idx, (x_origin, state_label, use_mut, glow_c, glow_a) in enumerate(
        [
            (0.03, "基准态", None, glow_left, alpha_left),
            (0.535, "解旋态", mut_col, glow_right, alpha_right),
        ]
    ):
        # Soft radial glow around output pill
        _draw_glow(ax, x_origin + 0.345, y_base + 0.09, 0.165, 0.175, glow_c, glow_a)

        # State label above left
        ax.text(x_origin + 0.005, y_base + 0.235, state_label, ha="left", va="center", fontsize=11.0, color="#111111")

        # Cap circle
        cap_cx, cap_cy = x_origin + 0.030, y_base + 0.09
        cap_r = 0.031
        ax.add_patch(
            Circle((cap_cx, cap_cy), radius=cap_r, facecolor=cap_col, edgecolor="#111111", linewidth=1.25, zorder=4)
        )
        ax.text(cap_cx, cap_cy, "端帽", ha="center", va="center", fontsize=8.0, color="#111111", zorder=5)

        # Baseline from cap to pill
        line_start = cap_cx + cap_r
        line_end = x_origin + 0.278
        ax.plot([line_start, x_origin + 0.112], [cap_cy, cap_cy], color="#111111", linewidth=1.65, zorder=2)
        ax.text(
            x_origin + 0.088,
            cap_cy,
            "起始",
            ha="center",
            va="center",
            fontsize=8.2,
            color="#111111",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8),
            zorder=5,
        )

        # Hairpin / multi-arm silhouette
        draw_fn(ax, x_origin + 0.180, cap_cy, 0.082, use_mut)

        # Connect silhouette right to pill
        ax.plot([x_origin + 0.245, line_end], [cap_cy, cap_cy], color="#111111", linewidth=1.65, zorder=2)

        # Output pill capsule
        pill = FancyBboxPatch(
            (line_end, cap_cy - 0.037),
            0.122,
            0.074,
            boxstyle="round,pad=0.0,rounding_size=0.035",
            facecolor=pill_col,
            edgecolor="#111111",
            linewidth=1.35,
            zorder=4,
        )
        ax.add_patch(pill)
        ax.text(line_end + 0.061, cap_cy, "输出核", ha="center", va="center", fontsize=10.2, color="#111111", zorder=5)


def _build_panel_f(fig: plt.Figure, colors: dict) -> None:
    ax = fig.add_axes([0.505, 0.565, 0.485, 0.405])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    is_recolor = colors["is_recolor"]
    _draw_reporter_row(
        ax,
        y_base=0.60,
        title="变体 S1 指示模块",
        draw_fn=_draw_s1_silhouette,
        mut_col=colors["s1"],
        glow_left=colors["glow_s1"],
        glow_right=colors["glow_s1"],
        pill_col=colors["pill_s1"],
        cap_col=colors["cap"],
        alpha_left=0.72 if is_recolor else 0.62,
        alpha_right=0.62 if is_recolor else 0.46,
    )
    _draw_reporter_row(
        ax,
        y_base=0.08,
        title="变体 S10 指示模块",
        draw_fn=_draw_s10_silhouette,
        mut_col=colors["s10"],
        glow_left=colors["glow_s10"],
        glow_right=colors["glow_s10"],
        pill_col=colors["pill_s10"],
        cap_col=colors["cap"],
        alpha_left=0.58 if is_recolor else 0.44,
        alpha_right=0.88 if is_recolor else 0.80,
    )


def _build_dot_fold_panel(
    fig: plt.Figure,
    rect: list[float],
    title: str,
    wt_6: np.ndarray,
    mut_6: np.ndarray,
    wt_8: np.ndarray,
    mut_8: np.ndarray,
    wt_color: str,
    mut_color: str,
    ylim: tuple[float, float],
    yticks: list[float],
    stats_6: tuple[str, str],
    stats_8: tuple[str, str],
    bracket_y: float,
    val_y: float,
    rng: np.random.Generator,
) -> None:
    ax = fig.add_axes(rect)
    _style_axis_clean(ax)
    ax.axhline(1.0, color="#111111", linestyle=(0, (1.8, 1.8)), linewidth=1.05, zorder=1)

    groups = [
        (0.0, wt_6, wt_color),
        (0.45, mut_6, mut_color),
        (1.30, wt_8, wt_color),
        (1.75, mut_8, mut_color),
    ]
    for gx, vals, col in groups:
        n = len(vals)
        jitter = rng.uniform(-0.11, 0.11, size=n)
        ax.scatter(gx + jitter, vals, s=22, color=col, edgecolors="none", zorder=4)
        mean_v = float(np.mean(vals))
        sem_v = float(np.std(vals, ddof=1) / np.sqrt(n))
        ax.plot([gx - 0.18, gx + 0.18], [mean_v, mean_v], color=col, linewidth=1.45, zorder=3)
        ax.plot([gx, gx], [mean_v - sem_v, mean_v + sem_v], color=col, linewidth=1.05, zorder=2.5)
        ax.plot([gx - 0.09, gx + 0.09], [mean_v - sem_v, mean_v - sem_v], color=col, linewidth=0.95, zorder=2.5)
        ax.plot([gx - 0.09, gx + 0.09], [mean_v + sem_v, mean_v + sem_v], color=col, linewidth=0.95, zorder=2.5)

    for (x0, x1), (star, vtxt) in zip([(0.0, 0.45), (1.30, 1.75)], [stats_6, stats_8]):
        ax.plot([x0 - 0.06, x1 + 0.06], [bracket_y, bracket_y], color="#111111", linewidth=1.15)
        xm = 0.5 * (x0 + x1)
        ax.text(xm, bracket_y * 1.02, star, ha="center", va="bottom", fontsize=10.6, fontweight="bold", color="#111111")
        ax.text(xm, val_y, vtxt, ha="center", va="top", fontsize=9.0, fontweight="bold", color=mut_color)

    ax.set_yscale("log")
    ax.set_xlim(-0.42, 2.18)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{t:.1f}" for t in yticks], fontsize=9.4)
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())

    ax.set_xticks([0.225, 1.525])
    ax.set_xticklabels(["6h", "8h"], fontsize=9.8)
    ax.set_ylabel("归一化响应\n相对倍数", fontsize=9.8, labelpad=3, linespacing=1.12)
    ax.set_title(title, fontsize=10.8, pad=6, color="#111111")


def _add_side_legend(fig: plt.Figure, x: float, y: float, title: str, wt_color: str, mut_color: str) -> None:
    handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.8, markerfacecolor=wt_color, markeredgecolor="none", label="基准态"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.8, markerfacecolor=mut_color, markeredgecolor="none", label="解旋态"),
    ]
    fig.text(x, y + 0.055, title, fontsize=10.8, color="#111111", ha="left", va="bottom")
    fig.legend(
        handles=handles,
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(x - 0.012, y + 0.055),
        fontsize=10.0,
        handletextpad=0.35,
        labelspacing=0.45,
    )


def build_figure() -> plt.Figure:
    colors = _get_colors()
    rng = np.random.default_rng(202604)

    fig = plt.figure(figsize=(13.7, 10.0), facecolor="#FFFFFF")

    # Panel A: Dot + mean/SD plot
    _build_panel_a(fig, colors)

    # Panel B & C: Branched node-chain topologies
    _build_panel_b(fig, colors)
    _build_panel_c(fig, colors)

    # Panel D & E: Log-scale time-course curves
    _build_growth_panel(
        fig,
        rect=[0.320, 0.370, 0.172, 0.215],
        wt_vals=np.array([3.6e3, 5.2e6, 4.9e7, 2.4e6]),
        wt_err_lo=np.array([1.2e3, 2.8e6, 2.1e7, 0.8e6]),
        wt_err_hi=np.array([2.2e3, 4.5e6, 3.2e7, 1.0e6]),
        mut_vals=np.array([3.1e3, 4.1e5, 1.8e7, 1.9e6]),
        mut_err_lo=np.array([1.1e3, 1.8e5, 0.9e7, 0.7e6]),
        mut_err_hi=np.array([1.8e3, 3.2e5, 1.5e7, 0.8e6]),
        mut_label="变体 S1",
        mut_color=colors["s1"],
        wt_color=colors["wt"],
        stars=[(12.0, 2.2e5, "**"), (24.0, 7.6e6, "*")],
    )
    _build_growth_panel(
        fig,
        rect=[0.320, 0.062, 0.172, 0.215],
        wt_vals=np.array([4.8e3, 4.5e6, 4.8e7, 2.5e6]),
        wt_err_lo=np.array([2.5e3, 2.4e6, 2.2e7, 0.5e6]),
        wt_err_hi=np.array([4.5e3, 4.0e6, 3.0e7, 0.6e6]),
        mut_vals=np.array([6.0e3, 1.4e6, 3.8e6, 1.35e5]),
        mut_err_lo=np.array([2.2e3, 1.1e6, 1.8e6, 0.5e5]),
        mut_err_hi=np.array([3.2e3, 2.0e6, 2.6e6, 0.7e5]),
        mut_label="变体 S10",
        mut_color=colors["s10"],
        wt_color=colors["wt"],
        stars=[(24.0, 1.8e6, "**"), (48.0, 7.6e4, "**")],
    )

    # Panel F: Reporter schematics with soft glow halos
    _build_panel_f(fig, colors)

    # Panel G: Normalized response fold change (lowSS1)
    _build_dot_fold_panel(
        fig,
        rect=[0.600, 0.320, 0.118, 0.195],
        title="激活工况",
        wt_6=np.array([0.84, 0.90, 0.96, 1.00, 1.02, 1.05, 1.07, 1.14, 1.18]),
        mut_6=np.array([0.60, 0.63, 0.67, 0.74, 0.79, 0.85, 0.88, 0.91, 0.95]),
        wt_8=np.array([0.88, 0.94, 0.98, 1.00, 1.02, 1.05, 1.09, 1.13, 1.18]),
        mut_8=np.array([0.52, 0.65, 0.68, 0.72, 0.78, 0.82, 0.85, 0.89, 0.92]),
        wt_color=colors["wt"],
        mut_color=colors["s1"],
        ylim=(0.43, 2.35),
        yticks=[0.5, 0.8, 1.0, 1.4, 2.0],
        stats_6=("**", "0.8"),
        stats_8=("**", "0.7"),
        bracket_y=1.55,
        val_y=1.42,
        rng=rng,
    )
    _build_dot_fold_panel(
        fig,
        rect=[0.782, 0.320, 0.118, 0.195],
        title="静息工况",
        wt_6=np.array([0.90, 0.96, 1.01, 1.05, 1.09]),
        mut_6=np.array([0.63, 0.66, 0.75, 0.83, 0.88]),
        wt_8=np.array([0.87, 0.91, 1.02, 1.08, 1.15]),
        mut_8=np.array([0.62, 0.66, 0.72, 0.81, 0.90]),
        wt_color=colors["wt"],
        mut_color=colors["s1"],
        ylim=(0.43, 2.35),
        yticks=[0.5, 0.8, 1.0, 1.4, 2.0],
        stats_6=("**", "0.8"),
        stats_8=("*", "0.7"),
        bracket_y=1.55,
        val_y=1.42,
        rng=rng,
    )
    _add_side_legend(fig, 0.922, 0.402, "变体 S1", colors["wt"], colors["s1"])

    # Panel H: Normalized response fold change (lowSS10)
    _build_dot_fold_panel(
        fig,
        rect=[0.600, 0.048, 0.118, 0.195],
        title="激活工况",
        wt_6=np.array([0.78, 0.88, 0.95, 0.99, 1.02, 1.05, 1.10, 1.24]),
        mut_6=np.array([1.58, 1.66, 1.72, 1.79, 1.84, 1.92, 2.05]),
        wt_8=np.array([0.89, 0.93, 0.97, 1.00, 1.03, 1.07, 1.12, 1.16]),
        mut_8=np.array([1.68, 1.72, 1.77, 1.83, 1.89, 1.95, 2.15]),
        wt_color=colors["wt"],
        mut_color=colors["s10"],
        ylim=(0.60, 3.30),
        yticks=[0.7, 1.0, 1.4, 2.0, 2.8],
        stats_6=("***", "1.8"),
        stats_8=("***", "1.9"),
        bracket_y=2.72,
        val_y=2.52,
        rng=rng,
    )
    _build_dot_fold_panel(
        fig,
        rect=[0.782, 0.048, 0.118, 0.195],
        title="静息工况",
        wt_6=np.array([0.79, 0.86, 0.93, 0.98, 1.02, 1.08, 1.22]),
        mut_6=np.array([1.56, 1.64, 1.69, 1.78, 1.89, 2.02]),
        wt_8=np.array([0.82, 0.92, 0.98, 1.01, 1.05, 1.20]),
        mut_8=np.array([1.60, 1.67, 1.74, 1.86, 2.08, 2.28]),
        wt_color=colors["wt"],
        mut_color=colors["s10"],
        ylim=(0.60, 3.30),
        yticks=[0.7, 1.0, 1.4, 2.0, 2.8],
        stats_6=("***", "1.8"),
        stats_8=("***", "1.9"),
        bracket_y=2.72,
        val_y=2.52,
        rng=rng,
    )
    _add_side_legend(fig, 0.922, 0.130, "变体 S10", colors["wt"], colors["s10"])

    # Panel letters A-H (placed cleanly matching reference positions)
    panel_letters = [
        (0.010, 0.968, "A"),
        (0.010, 0.625, "B"),
        (0.010, 0.312, "C"),
        (0.258, 0.625, "D"),
        (0.258, 0.312, "E"),
        (0.508, 0.968, "F"),
        (0.508, 0.515, "G"),
        (0.508, 0.242, "H"),
    ]
    for px, py, ch in panel_letters:
        fig.text(px, py, ch, fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
