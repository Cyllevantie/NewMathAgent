# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors(default_colors, n=None):
    """Use reference colors by default; switch cleanly when recolor env vars are set."""
    need = n if n is not None else len(default_colors)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(need)]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return [cm(v) for v in np.linspace(0.12, 0.88, need)]
    return [default_colors[i % len(default_colors)] for i in range(need)]


def _draw_logo_panel(ax, stacks, row_label, color_map, x_max=22, y_max=2.45):
    """Draw a publication-grade sequence-logo style stacked glyph chart."""
    ax.set_xlim(0.25, x_max + 0.75)
    ax.set_ylim(0.0, y_max)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    ax.text(
        -0.02, 0.48, row_label, transform=ax.transAxes,
        ha="right", va="center", fontsize=10.5, fontweight="bold",
        color="#111111", linespacing=1.18,
    )

    col_width = 0.88
    fp = matplotlib.font_manager.FontProperties(family="DejaVu Sans", weight="bold")
    for pos_idx, col_items in enumerate(stacks, start=1):
        y_cursor = 0.03
        # Draw bottom-to-top so tallest dominant letter ends on top
        ordered = sorted(col_items, key=lambda kv: kv[1])
        for ch, h in ordered:
            if h <= 0.02:
                continue
            tp = TextPath((0, 0), ch, size=1.0, prop=fp)
            bb = tp.get_extents()
            bw = max(bb.width, 1e-4)
            bh = max(bb.height, 1e-4)
            sx = col_width / bw
            sy = h / bh
            tx = (pos_idx - col_width * 0.5) - bb.x0 * sx
            ty = y_cursor - bb.y0 * sy
            trans = Affine2D().scale(sx, sy).translate(tx, ty) + ax.transData
            patch = PathPatch(
                tp, transform=trans,
                facecolor=color_map.get(ch, "#222222"),
                edgecolor="none", lw=0.0, antialiased=True,
            )
            ax.add_patch(patch)
            y_cursor += h + 0.015

    # Subtle baseline
    ax.plot([0.4, x_max + 0.6], [0.02, 0.02], color="#333333", lw=0.75)


def _draw_tree_clade(ax, p0, base_angle_deg, length, leaves, color, rng,
                     trunk_black_frac=0.34, lw_trunk=1.25, lw_leaf=1.05):
    """Draw a realistic unrooted radial sub-tree with internal splits."""
    rad = np.deg2rad(base_angle_deg)
    p1 = (p0[0] + length * np.cos(rad), p0[1] + length * np.sin(rad))
    pm = (
        p0[0] + length * trunk_black_frac * np.cos(rad),
        p0[1] + length * trunk_black_frac * np.sin(rad),
    )
    ax.plot([p0[0], pm[0]], [p0[1], pm[1]], color="#151515", lw=lw_trunk,
            solid_capstyle="round", zorder=2)
    ax.plot([pm[0], p1[0]], [pm[1], p1[1]], color=color, lw=lw_trunk,
            solid_capstyle="round", zorder=2)

    tips = []
    for d_ang, l_len, sub_split in leaves:
        a = np.deg2rad(base_angle_deg + d_ang)
        if sub_split <= 1:
            pt = (p1[0] + l_len * np.cos(a), p1[1] + l_len * np.sin(a))
            ax.plot([p1[0], pt[0]], [p1[1], pt[1]], color=color, lw=lw_leaf,
                    solid_capstyle="round", zorder=2)
            tips.append((pt, base_angle_deg + d_ang))
        else:
            split_frac = rng.uniform(0.32, 0.56)
            ps = (
                p1[0] + l_len * split_frac * np.cos(a),
                p1[1] + l_len * split_frac * np.sin(a),
            )
            ax.plot([p1[0], ps[0]], [p1[1], ps[1]], color=color, lw=lw_leaf,
                    solid_capstyle="round", zorder=2)
            spread = np.linspace(-5.5, 5.5, sub_split)
            for ds in spread:
                sa = np.deg2rad(base_angle_deg + d_ang + ds)
                sl = l_len * (1.0 - split_frac) * rng.uniform(0.84, 1.18)
                pt = (ps[0] + sl * np.cos(sa), ps[1] + sl * np.sin(sa))
                ax.plot([ps[0], pt[0]], [ps[1], pt[1]], color=color, lw=lw_leaf * 0.92,
                        solid_capstyle="round", zorder=2)
                tips.append((pt, base_angle_deg + d_ang + ds))
    return p1, tips


def build_figure(out_png: Path):
    rng = np.random.default_rng(42)

    # Exact reference palette (overridden cleanly under recolor env vars)
    ref_bar_colors = [
        "#E6CA61",  # Ⅰ型长程簇
        "#299E2C",  # Ⅱ型短程簇
        "#F07E23",  # Ⅲ型桥接簇
        "#8F63B6",  # Ⅳ型非典型簇
        "#DC6AA8",  # Ⅴ型调节簇
        "#0CB4CA",  # Ⅵ型广谱簇
        "#DC3B2E",  # Ⅶ型阻断簇
        "#1F6FB2",  # Ⅷ型专有簇
    ]
    bar_colors = _resolve_colors(ref_bar_colors, 8)

    ref_pie_colors = ["#0CB4CA", "#9FA3A6", "#E02B25"]
    pie_colors = _resolve_colors(ref_pie_colors, 3)

    ref_region_colors = ["#228B22", "#F57C00", "#8E5CC4", "#00B4C8"]  # 区域A, B, C, D
    reg_colors = _resolve_colors(ref_region_colors, 4)

    ref_logo_colors = ["#1CA01C", "#E01B1B", "#1F5BD6", "#111111", "#8E44AD"]
    logo_cat_colors = _resolve_colors(ref_logo_colors, 5)
    c_pos, c_neg, c_pol, c_hyd, c_oth = logo_cat_colors

    aa_color_map = {}
    for ch in "KRH":
        aa_color_map[ch] = c_pos
    for ch in "DE":
        aa_color_map[ch] = c_neg
    for ch in "STNQ":
        aa_color_map[ch] = c_pol
    for ch in "AVILMFWYP":
        aa_color_map[ch] = c_hyd
    for ch in "CG":
        aa_color_map[ch] = c_oth

    fig = plt.figure(figsize=(8.0, 11.36), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # Panel labels (A-E) positioned cleanly matching the reference layout
    panel_label_kw = dict(fontsize=14.5, fontweight="bold", color="#111111",
                          ha="left", va="top")
    fig.text(0.012, 0.985, "A", **panel_label_kw)
    fig.text(0.555, 0.985, "B", **panel_label_kw)
    fig.text(0.012, 0.720, "C", **panel_label_kw)
    fig.text(0.415, 0.720, "D", **panel_label_kw)
    fig.text(0.012, 0.545, "E", **panel_label_kw)

    # =========================================================================
    # PANEL A: Stacked Bar Chart (top left)
    # =========================================================================
    ax_a = fig.add_axes([0.085, 0.798, 0.305, 0.165])

    # 10 bars: 初始库 | 通道M (S1,S2,S3) | 节点α1 (S1,S2,S3) | 节点α7 (S1,S2,S3)
    x_pos = np.array([0.0, 1.15, 1.85, 2.55, 3.60, 4.30, 5.00, 6.05, 6.75, 7.45])
    bar_w = 0.56

    # Rows = 8 categories bottom-to-top; Cols = 10 bars
    fractions = np.array([
        [0.19, 0.21, 0.64, 0.94, 0.22, 0.70, 0.985, 0.21, 0.89, 0.975],  # Ⅰ型长程簇
        [0.33, 0.35, 0.17, 0.04, 0.33, 0.15, 0.008, 0.33, 0.08, 0.015],  # Ⅱ型短程簇
        [0.01, 0.01, 0.01, 0.002, 0.01, 0.005, 0.001, 0.01, 0.003, 0.002],  # Ⅲ型桥接簇
        [0.18, 0.17, 0.08, 0.008, 0.18, 0.06, 0.002, 0.19, 0.015, 0.003],  # Ⅳ型非典型簇
        [0.03, 0.04, 0.02, 0.002, 0.04, 0.015, 0.001, 0.03, 0.004, 0.001],  # Ⅴ型调节簇
        [0.21, 0.17, 0.065, 0.005, 0.17, 0.055, 0.002, 0.18, 0.005, 0.002],  # Ⅵ型广谱簇
        [0.02, 0.02, 0.008, 0.002, 0.02, 0.008, 0.001, 0.02, 0.002, 0.001],  # Ⅶ型阻断簇
        [0.03, 0.03, 0.007, 0.001, 0.03, 0.007, 0.000, 0.03, 0.001, 0.001],  # Ⅷ型专有簇
    ])
    fractions = fractions / fractions.sum(axis=0, keepdims=True)

    cat_names = [
        "Ⅰ型长程簇", "Ⅱ型短程簇", "Ⅲ型桥接簇", "Ⅳ型非典型簇",
        "Ⅴ型调节簇", "Ⅵ型广谱簇", "Ⅶ型阻断簇", "Ⅷ型专有簇",
    ]
    bottom = np.zeros(len(x_pos))
    for i in range(8):
        ax_a.bar(
            x_pos, fractions[i], width=bar_w, bottom=bottom,
            color=bar_colors[i], edgecolor="#333333", linewidth=0.35,
            label=cat_names[i], zorder=3,
        )
        bottom += fractions[i]

    ax_a.set_xlim(-0.55, 8.0)
    ax_a.set_ylim(0.0, 1.03)
    ax_a.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_a.set_yticklabels(["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=8.5)
    ax_a.set_ylabel("样本库占比", fontsize=10.5, labelpad=4)
    ax_a.set_xticks(x_pos)
    ax_a.set_xticklabels(
        ["初始库", "S1", "S2", "S3", "S1", "S2", "S3", "S1", "S2", "S3"],
        fontsize=8.2,
    )
    ax_a.tick_params(axis="x", length=2.5, pad=3)
    ax_a.tick_params(axis="y", length=3.0, pad=3)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)

    # Group labels below S1/S2/S3
    for gx, glabel in [(1.85, "通道M"), (4.30, "节点α1"), (6.75, "节点α7")]:
        ax_a.text(gx, -0.17, glabel, transform=ax_a.get_xaxis_transform(),
                  ha="center", va="top", fontsize=9.0, color="#111111")

    ax_a.legend(
        loc="upper left", bbox_to_anchor=(1.03, 1.02), frameon=False,
        fontsize=8.4, handlelength=1.4, handleheight=0.72,
        labelspacing=0.62, handletextpad=0.55, borderpad=0.1,
    )

    # =========================================================================
    # PANEL B: Styled Metrics Table (top right)
    # =========================================================================
    ax_b = fig.add_axes([0.585, 0.778, 0.390, 0.192])
    ax_b.set_axis_off()

    headers = ["排名", "计数", "变体", r"$K_{\mathrm{D}}$ (pM)"]
    rows = [
        ["30", "29698", "V-L5", "240"],
        ["35", "23726", "V-L6", "< 10"],
        ["43", "17919", "V-L15", "610"],
        ["60", "5628", "V-L2", "720"],
        ["63", "4734", "V-L9", "250"],
        ["76", "2951", "V-L3", "110"],
        ["96", "577", "V-L8", "< 10"],
    ]
    tbl = ax_b.table(
        cellText=rows,
        colLabels=headers,
        loc="center",
        cellLoc="center",
        colWidths=[0.22, 0.25, 0.28, 0.25],
        bbox=[0.0, 0.0, 1.0, 0.96],
    )
    tbl.auto_set_font_size(False)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#FFFFFF")
        cell.set_linewidth(1.5)
        if r == 0:
            cell.set_facecolor("#0C0D0E")
            cell.set_text_props(color="#FFFFFF", fontweight="bold", fontsize=9.2)
            cell.set_height(0.135)
        else:
            bg = "#E8E8E9" if r % 2 == 1 else "#D2D3D5"
            cell.set_facecolor(bg)
            is_rank = (c == 0)
            cell.set_text_props(
                color="#111111",
                fontweight="bold" if is_rank else "normal",
                fontsize=9.1,
            )
            cell.set_height(0.123)

    # =========================================================================
    # PANEL C: Pie Chart (middle left)
    # =========================================================================
    ax_c = fig.add_axes([0.015, 0.556, 0.242, 0.158])
    sizes = [8, 42, 99]
    pie_order_colors = [pie_colors[2], pie_colors[1], pie_colors[0]]  # red, grey, cyan
    wedges, _ = ax_c.pie(
        sizes,
        colors=pie_order_colors,
        startangle=90,
        counterclock=True,
        radius=1.02,
        wedgeprops=dict(edgecolor="#111111", linewidth=1.3),
    )
    # Exact numeric annotations placed inside each slice
    total = sum(sizes)
    ang = 90.0
    txt_colors = ["#FFFFFF", "#111111", "#111111"]
    rad_fracs = [0.76, 0.58, 0.44]
    for sz, tc, rf in zip(sizes, txt_colors, rad_fracs):
        sweep = sz / total * 360.0
        mid = np.deg2rad(ang + sweep * 0.5)
        ax_c.text(
            rf * np.cos(mid), rf * np.sin(mid), str(sz),
            ha="center", va="center", fontsize=12.0, fontweight="bold", color=tc,
        )
        ang += sweep
    ax_c.set_aspect("equal")

    # Legend for Panel C (matching order: cyan, grey, red)
    c_handles = [
        Rectangle((0, 0), 1, 1, facecolor=pie_colors[0], edgecolor="#111111", lw=1.0),
        Rectangle((0, 0), 1, 1, facecolor=pie_colors[1], edgecolor="#111111", lw=1.0),
        Rectangle((0, 0), 1, 1, facecolor=pie_colors[2], edgecolor="#111111", lw=1.0),
    ]
    c_labels = ["目标结合", "功能失效", "逃逸偏移"]
    ax_c.legend(
        c_handles, c_labels,
        loc="center left", bbox_to_anchor=(0.98, 0.50),
        frameon=False, fontsize=9.8, handlelength=0.95, handleheight=0.85,
        labelspacing=0.68, handletextpad=0.55,
    )

    # =========================================================================
    # PANEL D: Dual Sequence-Logo-Style Stacked Glyph Plot (middle right)
    # =========================================================================
    stacks_binding = [
        [("C", 2.05)],
        [("Y", 1.75), ("F", 0.16), ("L", 0.10)],
        [("T", 1.25), ("R", 0.22), ("K", 0.15), ("S", 0.12)],
        [("K", 1.05), ("M", 0.34), ("R", 0.14), ("T", 0.10)],
        [("T", 1.28), ("M", 0.38), ("V", 0.12)],
        [("W", 1.95)],
        [("C", 2.05)],
        [("D", 1.92), ("E", 0.12)],
        [("A", 0.65), ("G", 0.32), ("D", 0.22), ("R", 0.18), ("S", 0.12)],
        [("F", 0.68), ("W", 0.36), ("Y", 0.18)],
        [("C", 1.98)],
        [("S", 0.85), ("G", 0.30), ("R", 0.22), ("T", 0.16), ("N", 0.10)],
        [("S", 0.72), ("T", 0.32), ("I", 0.22), ("V", 0.14)],
        [("R", 1.90)],
        [("G", 1.98)],
        [("K", 1.92)],
        [("R", 0.86), ("V", 0.56), ("K", 0.16)],
        [("V", 0.72), ("I", 0.42), ("D", 0.24), ("E", 0.16)],
        [("E", 1.22), ("D", 0.46), ("L", 0.14)],
        [("L", 1.48), ("I", 0.22), ("M", 0.12)],
        [("G", 1.98)],
        [("C", 2.05)],
    ]
    stacks_escape = [
        [("C", 2.05)],
        [("Y", 1.88)],
        [("T", 1.28), ("R", 0.32), ("K", 0.16)],
        [("K", 1.22), ("M", 0.28), ("T", 0.10)],
        [("T", 1.05), ("M", 0.52)],
        [("W", 1.96)],
        [("C", 2.05)],
        [("D", 1.24), ("A", 0.42), ("W", 0.22)],
        [("R", 0.58), ("D", 0.46), ("E", 0.16)],
        [("W", 0.88), ("F", 0.34), ("Y", 0.14)],
        [("C", 1.98)],
        [("S", 1.18), ("T", 0.38), ("K", 0.14)],
        [("S", 0.68), ("K", 0.28), ("G", 0.16)],
        [("R", 1.94)],
        [("G", 1.98)],
        [("K", 1.96)],
        [("V", 1.82)],
        [("I", 0.76), ("V", 0.88)],
        [("E", 1.96)],
        [("L", 1.94)],
        [("G", 1.98)],
        [("C", 2.05)],
    ]

    ax_d1 = fig.add_axes([0.495, 0.644, 0.482, 0.070])
    _draw_logo_panel(ax_d1, stacks_binding, "通道M\n结合态", aa_color_map, x_max=22, y_max=2.16)

    ax_d2 = fig.add_axes([0.495, 0.564, 0.482, 0.070])
    _draw_logo_panel(ax_d2, stacks_escape, "逃逸\n偏移态", aa_color_map, x_max=22, y_max=2.16)

    # Category color bar below Panel D
    ax_dbar = fig.add_axes([0.495, 0.541, 0.482, 0.020])
    ax_dbar.set_xlim(0.0, 5.0)
    ax_dbar.set_ylim(0.0, 1.0)
    ax_dbar.set_axis_off()
    cat_bar_labels = ["正电簇", "负电簇", "极性簇", "疏水簇", "其他簇"]
    for i, (lbl, col) in enumerate(zip(cat_bar_labels, logo_cat_colors)):
        rect = Rectangle((i + 0.04, 0.08), 0.92, 0.84, facecolor=col, edgecolor="none")
        ax_dbar.add_patch(rect)
        ax_dbar.text(i + 0.50, 0.50, lbl, ha="center", va="center",
                     fontsize=7.6, fontweight="bold", color="#FFFFFF")

    # =========================================================================
    # PANEL E: Unrooted Radial Branching Tree (bottom half)
    # =========================================================================
    ax_e = fig.add_axes([0.015, 0.012, 0.970, 0.520])
    ax_e.set_xlim(-1.06, 1.06)
    ax_e.set_ylim(-0.98, 0.98)
    ax_e.set_aspect("equal")
    ax_e.set_axis_off()

    c_a, c_b, c_c, c_d = reg_colors

    # Central unrooted backbone nodes (black trunk segments)
    hub0 = (0.04, -0.02)
    hub_n = (0.06, 0.09)
    hub_ne = (0.14, 0.06)
    hub_e = (0.20, 0.01)
    hub_nw = (-0.04, 0.14)
    hub_w = (-0.15, -0.07)
    hub_sw = (-0.07, -0.15)
    hub_s = (-0.01, -0.19)
    hub_se = (0.11, -0.14)

    for p_u, p_v in [
        (hub0, hub_n), (hub_n, hub_nw), (hub_n, hub_ne), (hub_ne, hub_e),
        (hub0, hub_w), (hub0, hub_sw), (hub_sw, hub_s), (hub_s, hub_se),
    ]:
        ax_e.plot([p_u[0], p_v[0]], [p_u[1], p_v[1]], color="#151515", lw=1.35,
                solid_capstyle="round", zorder=2)

    # Top green clades (V-L2, V-L8, V-L3e, V-L8t)
    _, tips_top_l = _draw_tree_clade(
        ax_e, hub_nw, 114, 0.42,
        [(14, 0.36, 1), (8, 0.34, 1), (4, 0.30, 1), (-3, 0.24, 1), (-10, 0.38, 1)],
        c_a, rng, trunk_black_frac=0.22,
    )
    _, tips_top_m = _draw_tree_clade(
        ax_e, hub_n, 92, 0.38,
        [(8, 0.36, 1), (2, 0.44, 1), (-4, 0.32, 1)],
        c_a, rng, trunk_black_frac=0.24,
    )
    _, tips_top_r = _draw_tree_clade(
        ax_e, hub_n, 71, 0.40,
        [(5, 0.38, 1), (-2, 0.30, 1), (-9, 0.22, 1)],
        c_a, rng, trunk_black_frac=0.22,
    )

    # Top-right orange clade (V-L6t)
    _, tips_ne_o = _draw_tree_clade(
        ax_e, hub_ne, 52, 0.34,
        [(4, 0.28, 1), (-2, 0.26, 1), (-8, 0.18, 1)],
        c_b, rng, trunk_black_frac=0.20,
    )
    # Upper-right green/purple/cyan mix
    _, tips_ne_c = _draw_tree_clade(
        ax_e, hub_ne, 36, 0.36,
        [(10, 0.26, 1), (3, 0.34, 1), (-4, 0.56, 1)],
        c_d, rng, trunk_black_frac=0.22,
    )
    _, tips_ne_p = _draw_tree_clade(
        ax_e, hub_e, 26, 0.30,
        [(12, 0.24, 1), (4, 0.26, 1), (-3, 0.28, 2)],
        c_c, rng, trunk_black_frac=0.25,
    )
    _, tips_e_c = _draw_tree_clade(
        ax_e, hub_e, 16, 0.34,
        [(6, 0.30, 1), (-2, 0.28, 1)],
        c_d, rng, trunk_black_frac=0.22,
    )
    # Mid-right purple cluster (V-L4t)
    _, tips_e_p = _draw_tree_clade(
        ax_e, hub_e, -2, 0.28,
        [(10, 0.34, 1), (3, 0.28, 2), (-5, 0.26, 2), (-14, 0.22, 1)],
        c_c, rng, trunk_black_frac=0.26,
    )

    # Lower-right purple fan + long cyan branch
    _, tips_se_p1 = _draw_tree_clade(
        ax_e, hub_se, -32, 0.32,
        [(10, 0.42, 2), (2, 0.48, 2), (-6, 0.44, 1)],
        c_c, rng, trunk_black_frac=0.24,
    )
    _, tips_se_c = _draw_tree_clade(
        ax_e, hub_se, -46, 0.46,
        [(3, 0.52, 1), (-3, 0.48, 1)],
        c_d, rng, trunk_black_frac=0.20,
    )
    _, tips_se_p2 = _draw_tree_clade(
        ax_e, hub_se, -58, 0.32,
        [(6, 0.34, 1), (-1, 0.38, 2), (-9, 0.32, 1)],
        c_c, rng, trunk_black_frac=0.22,
    )

    # Bottom orange clade (V-L3, V-L9)
    _, tips_s_o = _draw_tree_clade(
        ax_e, hub_s, -78, 0.36,
        [(8, 0.36, 1), (1, 0.44, 1), (-5, 0.38, 1), (-11, 0.30, 1)],
        c_b, rng, trunk_black_frac=0.20,
    )

    # Bottom-left green + orange clade (V-L15, V-L5, V-L6)
    _, tips_sw_g1 = _draw_tree_clade(
        ax_e, hub_sw, -104, 0.32,
        [(7, 0.32, 1), (0, 0.38, 1), (-7, 0.28, 1)],
        c_a, rng, trunk_black_frac=0.22,
    )
    _, tips_sw_o = _draw_tree_clade(
        ax_e, hub_sw, -118, 0.36,
        [(5, 0.42, 1), (-2, 0.40, 1), (-8, 0.34, 1)],
        c_b, rng, trunk_black_frac=0.22,
    )
    _, tips_sw_g2 = _draw_tree_clade(
        ax_e, hub_sw, -128, 0.32,
        [(6, 0.36, 1), (-1, 0.42, 1), (-8, 0.30, 1)],
        c_a, rng, trunk_black_frac=0.24,
    )

    # Lower-left purple fan
    _, tips_w_p1 = _draw_tree_clade(
        ax_e, hub_sw, -148, 0.34,
        [(8, 0.40, 2), (0, 0.44, 1), (-9, 0.38, 2)],
        c_c, rng, trunk_black_frac=0.26,
    )

    # Left cyan long fork + orange + green
    _, tips_w_c = _draw_tree_clade(
        ax_e, hub_w, 184, 0.42,
        [(6, 0.44, 1), (-2, 0.46, 1), (-8, 0.38, 1)],
        c_d, rng, trunk_black_frac=0.30,
    )
    _, tips_w_g = _draw_tree_clade(
        ax_e, hub_w, 168, 0.36,
        [(6, 0.34, 1), (0, 0.40, 1), (-6, 0.32, 1)],
        c_a, rng, trunk_black_frac=0.24,
    )
    _, tips_w_o = _draw_tree_clade(
        ax_e, hub_w, 157, 0.30,
        [(5, 0.28, 1), (-3, 0.24, 1)],
        c_b, rng, trunk_black_frac=0.25,
    )

    # Upper-left purple fan + green branch
    _, tips_nw_p = _draw_tree_clade(
        ax_e, hub_nw, 140, 0.34,
        [(10, 0.38, 2), (1, 0.34, 2), (-8, 0.32, 1)],
        c_c, rng, trunk_black_frac=0.26,
    )
    _, tips_nw_g = _draw_tree_clade(
        ax_e, hub_nw, 128, 0.30,
        [(4, 0.32, 1), (-4, 0.26, 1)],
        c_a, rng, trunk_black_frac=0.24,
    )

    # Clade text labels (generic region-colored descriptors, zero overlaps)
    clade_labels = [
        (0.03, 0.88, "簇-G1", c_a, "center"),
        (0.30, 0.78, "簇-G2", c_a, "left"),
        (0.47, 0.56, "簇-O1", c_b, "left"),
        (0.24, 0.34, "簇-G3", c_a, "right"),
        (0.84, 0.68, "簇-D1", c_d, "center"),
        (0.62, 0.49, "簇-C1", c_c, "left"),
        (0.75, 0.36, "簇-D2", c_d, "left"),
        (0.86, 0.18, "簇-C2", c_c, "left"),
        (0.63, 0.05, "簇-C3", c_c, "left"),
        (0.79, 0.02, "簇-C4", c_c, "left"),
        (0.55, -0.10, "簇-C5", c_c, "left"),
        (0.79, -0.42, "簇-C6", c_c, "left"),
        (0.86, -0.59, "簇-C7", c_c, "left"),
        (0.77, -0.82, "簇-D3", c_d, "center"),
        (0.34, -0.71, "簇-C8", c_c, "left"),
        (0.31, -0.81, "簇-O2", c_b, "left"),
        (0.04, -0.84, "簇-O3", c_b, "center"),
        (-0.15, -0.80, "簇-G4", c_a, "center"),
        (-0.27, -0.92, "簇-O4", c_b, "center"),
        (-0.46, -0.85, "簇-G5", c_a, "center"),
        (-0.67, -0.76, "簇-C9", c_c, "center"),
        (-0.78, -0.43, "簇-C10", c_c, "center"),
        (-0.88, -0.04, "簇-D4", c_d, "center"),
        (-0.84, 0.17, "簇-G6", c_a, "center"),
        (-0.66, 0.32, "簇-O5", c_b, "center"),
        (-0.68, 0.50, "簇-C11", c_c, "center"),
        (-0.52, 0.59, "簇-G7", c_a, "center"),
        (-0.48, 0.72, "簇-C12", c_c, "center"),
    ]
    for lx, ly, ltxt, lcol, lha in clade_labels:
        ax_e.text(lx, ly, ltxt, color=lcol, fontsize=8.3, fontweight="bold",
                  style="italic", ha=lha, va="center", zorder=4)

    # Highlighted node markers (black = reference variants, red = shifted variants)
    node_markers = [
        (tips_top_l[0][0], "#E02B25", "V-L3e", (-0.06, -0.045), "right"),
        (tips_top_l[1][0], "#E02B25", "V-L8t", (-0.05, 0.048), "right"),
        (tips_top_l[2][0], "#111111", "V-L2", (0.055, -0.015), "left"),
        (tips_top_l[4][0], "#111111", "V-L8", (0.05, 0.025), "left"),
        (tips_ne_o[0][0], "#E02B25", "V-L6t", (0.035, 0.055), "left"),
        (tips_ne_p[0][0], "#E02B25", "V-L1e", (0.0, 0.075), "center"),
        (tips_e_c[0][0], "#E02B25", "V-L5t", (0.04, 0.055), "left"),
        (tips_e_p[2][0], "#E02B25", "V-L4t", (0.06, -0.045), "left"),
        (tips_s_o[0][0], "#111111", "V-L9", (0.05, -0.035), "left"),
        (tips_s_o[1][0], "#111111", "V-L3", (-0.045, -0.045), "right"),
        (tips_sw_g1[2][0], "#111111", "V-L15", (-0.055, -0.03), "right"),
        (tips_sw_g2[1][0], "#111111", "V-L5", (-0.055, 0.028), "right"),
        (tips_sw_o[1][0], "#111111", "V-L6", (0.045, -0.032), "left"),
    ]
    for (nx, ny), mcol, nlbl, (ox, oy), nha in node_markers:
        ax_e.scatter([nx], [ny], s=36, color=mcol, edgecolor="#FFFFFF",
                     linewidth=0.45, zorder=6)
        ax_e.text(nx + ox, ny + oy, nlbl, color=mcol, fontsize=7.6,
                  fontweight="bold", ha=nha, va="center", zorder=7)

    # Region Legend Box (top left of Panel E)
    e_handles = [
        Rectangle((0, 0), 1, 1, facecolor=c_a, edgecolor="#111111", lw=0.9),
        Rectangle((0, 0), 1, 1, facecolor=c_b, edgecolor="#111111", lw=0.9),
        Rectangle((0, 0), 1, 1, facecolor=c_c, edgecolor="#111111", lw=0.9),
        Rectangle((0, 0), 1, 1, facecolor=c_d, edgecolor="#111111", lw=0.9),
    ]
    e_labels = ["区域 A", "区域 B", "区域 C", "区域 D"]
    leg_e = ax_e.legend(
        e_handles, e_labels,
        loc="upper left", bbox_to_anchor=(0.015, 0.96),
        frameon=False, fontsize=10.0, handlelength=1.65, handleheight=0.95,
        labelspacing=0.48, handletextpad=0.55,
    )
    for txt, col in zip(leg_e.get_texts(), [c_a, c_b, c_c, c_d]):
        txt.set_color(col)
        txt.set_fontweight("bold")

    # Scale bar at bottom right of Panel E
    sb_x0, sb_x1, sb_y = 0.62, 0.78, -0.89
    ax_e.plot([sb_x0, sb_x1], [sb_y, sb_y], color="#111111", lw=2.0,
            solid_capstyle="butt", zorder=5)
    ax_e.text((sb_x0 + sb_x1) * 0.5, sb_y - 0.055, "0.05 单位/位点",
              ha="center", va="top", fontsize=9.2, color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
