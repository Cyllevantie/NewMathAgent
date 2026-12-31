import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath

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


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint_with_white(h: str, amt: float = 0.65) -> tuple:
    rgb = _hex_to_rgb(h)
    mixed = rgb * (1.0 - amt) + np.ones(3) * amt
    return tuple(float(np.clip(c, 0.0, 1.0)) for c in mixed)


def _get_colors():
    is_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if is_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        cmap_name = os.environ.get("NMA_FIG_CMAP", "")
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            pal = [
                matplotlib.colors.to_hex(cm(v))
                for v in np.linspace(0.12, 0.88, 8)
            ]
        series_colors = {
            "A": pal[0],
            "B": pal[1],
            "C": pal[2],
            "D": pal[3],
            "E": pal[4],
            "F": pal[5],
            "G": pal[6],
            "NEG": "#1A1A1A",
        }
        return {
            "recolor": True,
            "accent_i": pal[0],
            "b_yellow": _tint_with_white(pal[4], 0.35),
            "b_mint": _tint_with_white(pal[2], 0.35),
            "b_purple": _tint_with_white(pal[1], 0.30),
            "c_mint": _tint_with_white(pal[2], 0.25),
            "c_yellow": _tint_with_white(pal[4], 0.25),
            "c_purple": _tint_with_white(pal[1], 0.25),
            "c_chord": pal[0],
            "c_chord_alt": _tint_with_white(pal[5], 0.15),
            "series": series_colors,
            "strip_bg": _tint_with_white(pal[3], 0.72),
            "cluster_bg": _tint_with_white(pal[0], 0.82),
        }

    return {
        "recolor": False,
        "accent_i": "#E8862B",
        "b_yellow": "#FBFACD",
        "b_mint": "#BDEAD5",
        "b_purple": "#CAA5C9",
        "c_mint": "#BDEAD5",
        "c_yellow": "#FBFACC",
        "c_purple": "#CAA5C9",
        "c_chord": "#EC8681",
        "c_chord_alt": "#C4C6C5",
        "series": {
            "A": "#FD3837",
            "B": "#FE38FD",
            "C": "#3AFE3A",
            "D": "#3C3CFE",
            "E": "#F2F41C",
            "F": "#B8B8B8",
            "G": "#F8A52B",
            "NEG": "#111111",
        },
        "strip_bg": "#D9D9D9",
        "cluster_bg": "#EFEFEF",
    }


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.015, 0.790, 0.970, 0.195])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel label A
    fig.text(0.008, 0.972, "A", fontsize=17, fontweight="bold", va="top", ha="left")

    # Node 1: orange leading glyph + bold Chinese title (clean gap, zero overlap)
    ax.text(
        0.024,
        0.60,
        "源",
        fontsize=30,
        fontweight="bold",
        color=colors["accent_i"],
        ha="right",
        va="center",
    )
    ax.text(
        0.029,
        0.60,
        "数据池",
        fontsize=27,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
    )
    ax.text(
        0.056,
        0.25,
        "~100 节点\n时序信号序列",
        fontsize=12.5,
        color="#1A1A1A",
        ha="center",
        va="center",
        linespacing=1.28,
    )

    # Nodes 2..5
    nodes = [
        (0.278, "15\n目标环", "1 簇群"),
        (0.488, "39\n目标环", "2 簇群*"),
        (0.706, "38,500\n目标环", "30k 簇群"),
        (0.935, "220,000\n数据集", ""),
    ]
    for nx, main_txt, sub_txt in nodes:
        if sub_txt:
            ax.text(
                nx,
                0.61,
                main_txt,
                fontsize=24.5,
                fontweight="bold",
                color="#111111",
                ha="center",
                va="center",
                linespacing=1.12,
            )
            ax.text(
                nx,
                0.20,
                sub_txt,
                fontsize=12.5,
                color="#1A1A1A",
                ha="center",
                va="center",
            )
        else:
            ax.text(
                nx,
                0.50,
                main_txt,
                fontsize=25.5,
                fontweight="bold",
                color="#111111",
                ha="center",
                va="center",
                linespacing=1.15,
            )

    # Arrows between nodes
    arrows = [
        (0.130, 0.214, "初筛引擎", "单一数据集", "环状折叠\n特征筛选"),
        (0.342, 0.422, "索引检索", "广域库规模", "子串索引\n快速匹配"),
        (0.556, 0.634, "局部比对", "59k 数据集", "多段局部\n序列对齐"),
        (0.785, 0.863, "隐马检索", "广域库规模", "状态模型\n深度搜索"),
    ]
    for x0, x1, top_title, top_sub, bot_txt in arrows:
        xm = 0.5 * (x0 + x1)
        ax.annotate(
            "",
            xy=(x1, 0.48),
            xytext=(x0, 0.48),
            arrowprops=dict(
                arrowstyle="-|>,head_width=0.52,head_length=0.72",
                color="#1A1A1A",
                lw=3.0,
                shrinkA=0,
                shrinkB=0,
            ),
        )
        ax.text(
            xm,
            0.76,
            top_title,
            fontsize=13.5,
            fontweight="bold",
            fontstyle="italic",
            color="#111111",
            ha="center",
            va="center",
        )
        ax.text(
            xm,
            0.585,
            top_sub,
            fontsize=10.5,
            color="#222222",
            ha="center",
            va="center",
        )
        ax.text(
            xm,
            0.275,
            bot_txt,
            fontsize=10.5,
            color="#222222",
            ha="center",
            va="center",
            linespacing=1.25,
        )


def _draw_rod_segment_with_bulges(
    ax,
    x_arr,
    half_h_top,
    half_h_bot,
    glow_color,
    glow_lw=11.0,
    line_lw=1.35,
    z_glow=1,
    z_line=3,
):
    if glow_color is not None:
        ax.fill_between(
            x_arr,
            -half_h_bot - 0.16,
            half_h_top + 0.16,
            color=glow_color,
            alpha=0.92,
            linewidth=0,
            zorder=z_glow,
        )
    ax.plot(x_arr, half_h_top, color="#111111", lw=line_lw, solid_capstyle="round", zorder=z_line)
    ax.plot(x_arr, -half_h_bot, color="#111111", lw=line_lw, solid_capstyle="round", zorder=z_line)


def _draw_cruciform_branch(
    ax,
    xc,
    direction,
    length,
    bulges,
    glow_color,
    stem_half=0.09,
    glow_pad=0.22,
    line_lw=1.35,
):
    """Draw a vertical stem-loop branch attached to the rod at x=xc."""
    s = np.linspace(0.0, length, 240)
    hw_l = np.full_like(s, stem_half)
    hw_r = np.full_like(s, stem_half)
    for pos, wid, amp_l, amp_r in bulges:
        bump = np.exp(-0.5 * ((s - pos) / wid) ** 2)
        hw_l += amp_l * bump
        hw_r += amp_r * bump

    # Taper smoothly to closed terminal loop near s = length
    tip_mask = s > (length - 0.24)
    if np.any(tip_mask):
        t = (s[tip_mask] - (length - 0.24)) / 0.24
        cap = np.sqrt(np.clip(1.0 - t**2, 0.0, 1.0))
        hw_l[tip_mask] *= cap
        hw_r[tip_mask] *= cap

    ys = direction * (0.10 + s)
    xl = xc - hw_l
    xr = xc + hw_r

    if glow_color is not None:
        poly_x = np.concatenate([xl - glow_pad * 0.85, xr[::-1] + glow_pad * 0.85])
        poly_y = np.concatenate([ys, ys[::-1]])
        ax.fill(poly_x, poly_y, color=glow_color, alpha=0.92, lw=0, zorder=1)
        ax.scatter(
            [xc],
            [ys[-1]],
            s=115,
            color=glow_color,
            edgecolors="none",
            zorder=1,
        )

    # White interior mask so branch cleanly opens from main backbone
    poly_wx = np.concatenate([xl, xr[::-1]])
    poly_wy = np.concatenate([ys, ys[::-1]])
    ax.fill(poly_wx, poly_wy, color="#FFFFFF", lw=0, zorder=2)

    ax.plot(xl, ys, color="#111111", lw=line_lw, solid_capstyle="round", zorder=3)
    ax.plot(xr, ys, color="#111111", lw=line_lw, solid_capstyle="round", zorder=3)


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.012, 0.620, 0.976, 0.155])
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(-1.85, 1.85)
    ax.axis("off")

    fig.text(0.008, 0.752, "B", fontsize=17, fontweight="bold", va="top", ha="left")

    rng = np.random.default_rng(202408)
    x = np.linspace(0.6, 99.4, 2400)
    base_h = 0.070
    ht = np.full_like(x, base_h)
    hb = np.full_like(x, base_h)

    # Authentic-looking sequence of internal loops and asymmetric bulges along the rod
    bulge_specs = [
        (2.4, 0.28, 0.10, 0.10),
        (5.5, 0.22, 0.08, 0.04),
        (8.0, 0.25, 0.12, 0.12),
        (12.2, 0.30, 0.17, 0.17),
        (15.2, 0.24, 0.14, 0.14),
        (18.0, 0.18, 0.05, 0.12),
        (20.6, 0.22, 0.10, 0.05),
        (23.1, 0.36, 0.24, 0.24),
        (26.8, 0.20, 0.08, 0.08),
        (29.8, 0.22, 0.12, 0.04),
        (31.8, 0.26, 0.16, 0.16),
        (34.5, 0.20, 0.08, 0.08),
        (37.2, 0.28, 0.18, 0.10),
        (40.1, 0.20, 0.04, 0.14),
        (42.2, 0.16, 0.12, 0.02),
        # larger central white oval loop separating yellow and mint domains
        (44.2, 0.44, 0.28, 0.28),
        (46.8, 0.24, 0.12, 0.12),
        (49.0, 0.30, 0.22, 0.22),
        (52.2, 0.22, 0.10, 0.10),
        (55.4, 0.26, 0.16, 0.16),
        (58.0, 0.22, 0.10, 0.10),
        (60.4, 0.24, 0.15, 0.06),
        (62.8, 0.22, 0.10, 0.10),
        (68.2, 0.24, 0.12, 0.12),
        (71.4, 0.26, 0.17, 0.17),
        (74.6, 0.22, 0.10, 0.10),
        (77.2, 0.24, 0.12, 0.06),
        (79.1, 0.36, 0.24, 0.24),
        (81.8, 0.20, 0.08, 0.12),
        (84.4, 0.22, 0.10, 0.10),
        (87.2, 0.26, 0.16, 0.16),
        (90.2, 0.20, 0.09, 0.09),
        (92.8, 0.24, 0.14, 0.06),
        (95.4, 0.22, 0.10, 0.10),
        (97.7, 0.22, 0.12, 0.12),
    ]
    # Add fine secondary micro-bulges for authentic Cell figure density
    for _ in range(38):
        pos = rng.uniform(1.8, 98.2)
        if abs(pos - 9.4) < 1.2 or abs(pos - 65.5) < 1.3:
            continue
        wid = rng.uniform(0.10, 0.18)
        at = rng.uniform(0.02, 0.085) if rng.random() > 0.3 else 0.0
        ab = rng.uniform(0.02, 0.085) if rng.random() > 0.3 else 0.0
        bulge_specs.append((pos, wid, at, ab))

    for pos, wid, at, ab in bulge_specs:
        g = np.exp(-0.5 * ((x - pos) / wid) ** 2)
        ht += at * g
        hb += ab * g

    # Rounded end caps
    left_cap = x < 1.15
    if np.any(left_cap):
        t = np.clip((x[left_cap] - 0.6) / 0.55, 0.0, 1.0)
        cap = np.sqrt(1.0 - (1.0 - t) ** 2)
        ht[left_cap] *= cap
        hb[left_cap] *= cap
    right_cap = x > 98.85
    if np.any(right_cap):
        t = np.clip((99.4 - x[right_cap]) / 0.55, 0.0, 1.0)
        cap = np.sqrt(1.0 - (1.0 - t) ** 2)
        ht[right_cap] *= cap
        hb[right_cap] *= cap

    # Domain highlight glow bands (yellow left, purple bridge markers, mint right)
    m_yel = (x >= 0.4) & (x <= 43.3)
    m_mint = (x >= 45.2) & (x <= 99.6)
    m_pur1 = (x >= 35.1) & (x <= 37.9)
    m_pur2 = (x >= 50.6) & (x <= 53.3)

    ax.fill_between(
        x[m_yel],
        -hb[m_yel] - 0.30,
        ht[m_yel] + 0.30,
        color=colors["b_yellow"],
        alpha=0.92,
        lw=0,
        zorder=0.8,
    )
    ax.fill_between(
        x[m_mint],
        -hb[m_mint] - 0.30,
        ht[m_mint] + 0.30,
        color=colors["b_mint"],
        alpha=0.92,
        lw=0,
        zorder=0.8,
    )
    # Soft purple accent overlays matching Panel C purple tick markers
    ax.fill_between(
        x[m_pur1],
        -hb[m_pur1] - 0.30,
        -0.02,
        color=colors["b_purple"],
        alpha=0.92,
        lw=0,
        zorder=1.2,
    )
    ax.fill_between(
        x[m_pur2],
        0.02,
        ht[m_pur2] + 0.30,
        color=colors["b_purple"],
        alpha=0.92,
        lw=0,
        zorder=1.2,
    )

    # White interior of main rod
    ax.fill_between(x, -hb, ht, color="#FFFFFF", lw=0, zorder=2.0)

    # Main rod black outlines
    ax.plot(x, ht, color="#111111", lw=1.35, solid_capstyle="round", zorder=3.0)
    ax.plot(x, -hb, color="#111111", lw=1.35, solid_capstyle="round", zorder=3.0)

    # Left cruciform stem-loop (yellow domain) around x = 9.4
    _draw_cruciform_branch(
        ax,
        xc=9.4,
        direction=1.0,
        length=1.12,
        bulges=[
            (0.35, 0.12, 0.11, 0.11),
            (0.76, 0.11, 0.08, 0.06),
            (0.98, 0.09, 0.08, 0.08),
        ],
        glow_color=colors["b_yellow"],
        stem_half=0.105,
        glow_pad=0.22,
        line_lw=1.35,
    )
    _draw_cruciform_branch(
        ax,
        xc=9.4,
        direction=-1.0,
        length=0.78,
        bulges=[(0.30, 0.11, 0.10, 0.10), (0.62, 0.09, 0.08, 0.08)],
        glow_color=colors["b_yellow"],
        stem_half=0.10,
        glow_pad=0.22,
        line_lw=1.35,
    )

    # Right cruciform stem-loop (mint domain) around x = 65.5
    _draw_cruciform_branch(
        ax,
        xc=65.5,
        direction=1.0,
        length=1.22,
        bulges=[
            (0.28, 0.11, 0.09, 0.09),
            (0.64, 0.12, 0.14, 0.11),
            (1.02, 0.10, 0.10, 0.10),
        ],
        glow_color=colors["b_mint"],
        stem_half=0.105,
        glow_pad=0.24,
        line_lw=1.35,
    )
    _draw_cruciform_branch(
        ax,
        xc=65.5,
        direction=-1.0,
        length=0.92,
        bulges=[
            (0.28, 0.11, 0.10, 0.10),
            (0.58, 0.10, 0.09, 0.12),
            (0.79, 0.09, 0.08, 0.08),
        ],
        glow_color=colors["b_mint"],
        stem_half=0.10,
        glow_pad=0.24,
        line_lw=1.35,
    )


def _pos_to_rad(pos: float, total: float = 1164.0) -> float:
    return np.deg2rad(90.0 - (pos / total) * 360.0)


def _draw_arc_arrow(
    ax,
    start_pos,
    end_pos,
    r_mid=1.24,
    width=0.145,
    head_span_pos=30.0,
    head_extra=0.075,
    facecolor="#BDEAD5",
    edgecolor="#111111",
    lw=0.95,
    zorder=4,
):
    """Draw a clockwise curved ribbon arrow along the outer circle."""
    body_end = end_pos - head_span_pos
    n_body = 160
    t_body = np.linspace(_pos_to_rad(start_pos), _pos_to_rad(body_end), n_body)
    r_in = r_mid - 0.5 * width
    r_out = r_mid + 0.5 * width

    t_tip = _pos_to_rad(end_pos)
    t_base = _pos_to_rad(body_end)

    xs_out = r_out * np.cos(t_body)
    ys_out = r_out * np.sin(t_body)
    xs_in = r_in * np.cos(t_body[::-1])
    ys_in = r_in * np.sin(t_body[::-1])

    pts_x = np.concatenate(
        [
            xs_out,
            [(r_out + head_extra) * np.cos(t_base)],
            [r_mid * np.cos(t_tip)],
            [(r_in - head_extra) * np.cos(t_base)],
            xs_in,
        ]
    )
    pts_y = np.concatenate(
        [
            ys_out,
            [(r_out + head_extra) * np.sin(t_base)],
            [r_mid * np.sin(t_tip)],
            [(r_in - head_extra) * np.sin(t_base)],
            ys_in,
        ]
    )
    poly = mpatches.Polygon(
        np.column_stack([pts_x, pts_y]),
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        lw=lw,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(poly)


def _draw_panel_c(fig, colors):
    ax = fig.add_axes([0.015, 0.042, 0.312, 0.548])
    ax.set_xlim(-1.44, 1.44)
    ax.set_ylim(-1.44, 1.44)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.text(0.008, 0.578, "C", fontsize=17, fontweight="bold", va="top", ha="left")

    total = 1164.0
    r_inner = 0.935
    r_scale = 0.985
    r_back = 1.24

    # Draw dense rod-like folding chords inside r_inner
    rng = np.random.default_rng(7711)

    def add_chord(p1, p2, col, lw=0.72, alpha=0.82, pull=0.22):
        t1 = _pos_to_rad(p1, total)
        t2 = _pos_to_rad(p2, total)
        x1, y1 = r_inner * np.cos(t1), r_inner * np.sin(t1)
        x2, y2 = r_inner * np.cos(t2), r_inner * np.sin(t2)
        cx, cy = pull * 0.5 * (x1 + x2), pull * 0.5 * (y1 + y2)
        verts = [(x1, y1), (cx, cy), (x2, y2)]
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
        patch = mpatches.PathPatch(
            MplPath(verts, codes),
            facecolor="none",
            edgecolor=col,
            lw=lw,
            alpha=alpha,
            zorder=2,
        )
        ax.add_patch(patch)

    # Right half self-folding pairs (0..286 <-> 576..292)
    p_right = np.linspace(6, 272, 138)
    for p in p_right:
        # skip tiny loop gaps for authentic visual texture
        if 76 < p < 82 or 178 < p < 185 or 232 < p < 238:
            continue
        q = 578.0 - p + rng.uniform(-6.0, 6.0)
        if q <= p + 22:
            continue
        add_chord(p, q, colors["c_chord"], lw=rng.uniform(0.75, 1.15), alpha=0.89, pull=0.23)

    # Left half self-folding pairs (588..865 <-> 1158..885)
    p_left = np.linspace(592, 858, 138)
    for p in p_left:
        if 645 < p < 652 or 736 < p < 743 or 812 < p < 818:
            continue
        q = 1744.0 - p + rng.uniform(-6.0, 6.0)
        if q <= p + 22:
            continue
        add_chord(p, q, colors["c_chord"], lw=rng.uniform(0.75, 1.15), alpha=0.89, pull=0.23)

    # Cross-connecting minor bands sweeping across center
    for _ in range(36):
        p = rng.uniform(12, 260)
        q = rng.uniform(310, 565)
        add_chord(p, q, colors["c_chord"], lw=0.75, alpha=0.75, pull=0.08)
    for _ in range(36):
        p = rng.uniform(600, 845)
        q = rng.uniform(895, 1150)
        add_chord(p, q, colors["c_chord"], lw=0.75, alpha=0.75, pull=0.08)

    # Short grey loop chords near branch junctions (matching reference grey arcs)
    grey_pairs = [
        (522, 558), (528, 554), (534, 549),
        (256, 294), (262, 289),
        (825, 862), (831, 857),
        (1092, 1126), (1098, 1121),
    ]
    for p, q in grey_pairs:
        add_chord(p, q, colors["c_chord_alt"], lw=1.05, alpha=0.88, pull=0.68)

    # Center label with subtle thin halo for crisp readability
    txt = ax.text(
        0.0,
        0.0,
        "正向",
        fontsize=24,
        fontweight="bold",
        fontstyle="italic",
        color="#111111",
        ha="center",
        va="center",
        zorder=6,
    )
    txt.set_path_effects([pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.52)])

    # Inner coordinate ring
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(r_scale * np.cos(th), r_scale * np.sin(th), color="#111111", lw=0.95, zorder=3)

    # Ticks every 20, major ticks & labels every 100 + 1 and 1164
    for pos in range(0, 1161, 20):
        ang = _pos_to_rad(pos, total)
        is_maj = pos % 100 == 0 and pos > 0
        tlen = 0.028 if is_maj else 0.014
        ax.plot(
            [r_scale * np.cos(ang), (r_scale + tlen) * np.cos(ang)],
            [r_scale * np.sin(ang), (r_scale + tlen) * np.sin(ang)],
            color="#111111",
            lw=0.85 if is_maj else 0.5,
            zorder=3,
        )

    label_positions = [
        (100, "100"), (200, "200"), (300, "300"), (400, "400"),
        (500, "500"), (600, "600"), (700, "700"), (800, "800"),
        (900, "900"), (1000, "1000"), (1100, "1100"),
    ]
    for pos, lab in label_positions:
        ang = _pos_to_rad(pos, total)
        deg = (np.rad2deg(ang) + 180.0) % 360.0 - 180.0
        rot = deg - 90.0 if 0.0 <= deg <= 180.0 else deg + 90.0
        r_lab = r_scale + 0.068
        ax.text(
            r_lab * np.cos(ang),
            r_lab * np.sin(ang),
            lab,
            fontsize=7.6,
            color="#111111",
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=5,
        )

    # Keep "1164" and "1" clearly separated near 12 o'clock
    ang_1 = _pos_to_rad(10, total)
    ax.text(
        (r_scale + 0.068) * np.cos(ang_1),
        (r_scale + 0.068) * np.sin(ang_1),
        "1",
        fontsize=7.3,
        color="#111111",
        ha="left",
        va="center",
        zorder=5,
    )
    ang_end = _pos_to_rad(1152, total)
    ax.text(
        (r_scale + 0.068) * np.cos(ang_end),
        (r_scale + 0.068) * np.sin(ang_end),
        "1164",
        fontsize=7.1,
        color="#111111",
        ha="right",
        va="center",
        zorder=5,
    )

    # Outer thick black circular backbone
    ax.plot(r_back * np.cos(th), r_back * np.sin(th), color="#111111", lw=2.9, zorder=3)

    # Two curved ribbon arrows
    _draw_arc_arrow(
        ax,
        start_pos=62,
        end_pos=628,
        r_mid=r_back,
        width=0.145,
        head_span_pos=32,
        head_extra=0.068,
        facecolor=colors["c_mint"],
        edgecolor="#111111",
        lw=0.95,
        zorder=4,
    )
    _draw_arc_arrow(
        ax,
        start_pos=728,
        end_pos=886,
        r_mid=r_back,
        width=0.145,
        head_span_pos=32,
        head_extra=0.068,
        facecolor=colors["c_yellow"],
        edgecolor="#111111",
        lw=0.95,
        zorder=4,
    )

    # Tangential labels inside ribbon arrows
    ang_m1 = _pos_to_rad(365, total)
    ax.text(
        r_back * np.cos(ang_m1),
        r_back * np.sin(ang_m1),
        "模块-1",
        fontsize=8.2,
        fontweight="bold",
        color="#111111",
        ha="center",
        va="center",
        rotation=np.rad2deg(ang_m1) + 90.0,
        rotation_mode="anchor",
        zorder=5,
    )
    ang_m2 = _pos_to_rad(792, total)
    ax.text(
        r_back * np.cos(ang_m2),
        r_back * np.sin(ang_m2),
        "模块-2",
        fontsize=8.0,
        fontweight="bold",
        color="#111111",
        ha="center",
        va="center",
        rotation=np.rad2deg(ang_m2) - 90.0,
        rotation_mode="anchor",
        zorder=5,
    )

    # Two purple radial marker bars crossing outer backbone
    for p_mark in (36.0, 676.0):
        ang_c = _pos_to_rad(p_mark, total)
        da = np.deg2rad(1.0)
        r0, r1 = r_back - 0.088, r_back + 0.088
        pts = [
            (r0 * np.cos(ang_c - da), r0 * np.sin(ang_c - da)),
            (r1 * np.cos(ang_c - da), r1 * np.sin(ang_c - da)),
            (r1 * np.cos(ang_c + da), r1 * np.sin(ang_c + da)),
            (r0 * np.cos(ang_c + da), r0 * np.sin(ang_c + da)),
        ]
        ax.add_patch(
            mpatches.Polygon(
                pts,
                closed=True,
                facecolor=colors["c_purple"],
                edgecolor="#111111",
                lw=0.85,
                zorder=5,
            )
        )


def _draw_panel_d(fig, colors):
    fig.text(0.340, 0.578, "D", fontsize=17, fontweight="bold", va="top", ha="left")

    # Data approximating all 8 facets of the reference panel D
    facets = [
        {
            "key": "A",
            "title": "样本 A",
            "x": [0, 75, 110, 140, 185, 235, 242, 330],
            "y": [3.0e-5, 1.4e-4, 2.2e-4, 3.6e-4, 5.2e-4, 1.8e-5, 1.0e-4, 5.0e-5],
            "xlim": (-12, 352),
            "xticks": [0, 100, 200, 300],
        },
        {
            "key": "B",
            "title": "样本 B",
            "x": [0, 22, 50, 108, 118, 145, 205, 268],
            "y": [2.0e-5, 2.4e-5, 9.0e-6, 2.2e-5, 5.5e-6, 2.2e-6, 1.8e-5, 3.8e-5],
            "xlim": (-12, 286),
            "xticks": [0, 100, 200],
        },
        {
            "key": "C",
            "title": "样本 C",
            "x": [0, 30, 85, 138, 165, 225],
            "y": [5.5e-6, 2.4e-5, 3.5e-6, 6.2e-6, 1.0e-6, 1.5e-5],
            "xlim": (-10, 238),
            "xticks": [0, 50, 100, 150, 200],
        },
        {
            "key": "D",
            "title": "样本 D",
            "x": [0, 43, 92],
            "y": [7.0e-6, 1.8e-6, 1.2e-5],
            "xlim": (-4, 98),
            "xticks": [0, 25, 50, 75],
        },
        {
            "key": "E",
            "title": "样本 E",
            "x": [0, 12, 45, 75, 210, 235, 255, 380],
            "y": [1.0e-6, 7.5e-6, 1.0e-6, 1.0e-6, 1.0e-6, 1.0e-6, 1.0e-6, 1.0e-6],
            "xlim": (-15, 405),
            "xticks": [0, 100, 200, 300, 400],
        },
        {
            "key": "F",
            "title": "样本 F",
            "x": [0, 15, 140],
            "y": [1.0e-6, 1.0e-6, 5.0e-6],
            "xlim": (-6, 150),
            "xticks": [0, 50, 100],
        },
        {
            "key": "G",
            "title": "样本 G",
            "x": [0, 42, 92, 150, 180, 215],
            "y": [1.0e-6, 3.2e-6, 1.0e-6, 1.0e-6, 1.0e-6, 1.0e-6],
            "xlim": (-8, 230),
            "xticks": [0, 50, 100, 150, 200],
        },
        {
            "key": "NEG",
            "title": "基线组 (97 样本)",
            "x": list(np.linspace(0, 360, 42)) + [455, 535, 625, 745, 835],
            "y": [1.0e-6] * 47,
            "xlim": (-35, 875),
            "xticks": [0, 200, 400, 600, 800],
        },
    ]

    x_left = 0.398
    col_w = 0.130
    col_gap = 0.009
    row_h = 0.071
    strip_h = 0.022
    row_gap = 0.032
    y_top_first = 0.566 - strip_h - row_h

    for idx, f in enumerate(facets):
        r = idx // 2
        c = idx % 2
        ax_x = x_left + c * (col_w + col_gap)
        ax_y = y_top_first - r * (row_h + strip_h + row_gap)

        # Header strip axes
        sax = fig.add_axes([ax_x, ax_y + row_h, col_w, strip_h])
        sax.set_xlim(0, 1)
        sax.set_ylim(0, 1)
        sax.set_xticks([])
        sax.set_yticks([])
        sax.set_facecolor(colors["strip_bg"])
        for sp in sax.spines.values():
            sp.set_edgecolor("#444444")
            sp.set_linewidth(0.85)
        sax.text(
            0.5,
            0.48,
            f["title"],
            fontsize=8.6,
            fontweight="bold",
            color="#111111",
            ha="center",
            va="center",
        )

        # Data plot axes
        ax = fig.add_axes([ax_x, ax_y, col_w, row_h])
        ax.set_yscale("log")
        ax.set_ylim(7.2e-7, 2.2e-3)
        ax.set_xlim(*f["xlim"])
        ax.set_yticks([1e-6, 1e-5, 1e-4, 1e-3])
        ax.grid(axis="y", color="#E3E3E3", lw=0.65, zorder=0)

        col = colors["series"][f["key"]]
        if f["key"] == "NEG":
            ax.plot(f["x"], f["y"], color=col, lw=2.2, zorder=2)
            ax.scatter(
                f["x"],
                f["y"],
                s=22,
                facecolor="none",
                edgecolor="#111111",
                linewidths=0.8,
                zorder=3,
                clip_on=True,
            )
        else:
            ax.plot(f["x"], f["y"], color=col, lw=2.9, zorder=2)
            ax.scatter(
                f["x"],
                f["y"],
                s=36,
                facecolor=col,
                edgecolor="#111111",
                linewidths=0.95,
                zorder=3,
                clip_on=True,
            )

        ax.set_xticks(f["xticks"])
        ax.tick_params(axis="x", labelsize=7.5, pad=2.0, length=2.8, width=0.75, color="#333333")
        if c == 0:
            ax.set_yticklabels(["$10^{-6}$", "$10^{-5}$", "$10^{-4}$", "$10^{-3}$"])
            ax.tick_params(axis="y", labelsize=7.8, pad=2.5, length=2.8, width=0.75, color="#333333")
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=2.5, width=0.65, color="#333333")

        ax.minorticks_on()
        ax.tick_params(axis="x", which="minor", bottom=False, top=False)
        ax.tick_params(axis="y", which="minor", length=1.4, width=0.5, color="#777777")

        for sp in ax.spines.values():
            sp.set_edgecolor("#444444")
            sp.set_linewidth(0.85)

    # Shared Y and X labels
    fig.text(
        0.354,
        0.332,
        "相对目标信号-$\\alpha$ 水平",
        fontsize=12.8,
        fontweight="bold",
        color="#111111",
        rotation=90,
        ha="center",
        va="center",
    )
    fig.text(
        x_left + col_w + 0.5 * col_gap,
        0.042,
        "距首次采样时间 (天)",
        fontsize=12.8,
        fontweight="bold",
        color="#111111",
        ha="center",
        va="center",
    )


def _draw_panel_e(fig, colors):
    fig.text(0.688, 0.578, "E", fontsize=17, fontweight="bold", va="top", ha="left")

    ax = fig.add_axes([0.742, 0.098, 0.212, 0.468])
    ax.set_xlim(-0.465, 0.215)
    ax.set_ylim(-0.312, 0.222)
    ax.set_xticks([-0.4, -0.2, 0.0])
    ax.set_yticks([-0.3, -0.2, -0.1, 0.0, 0.1, 0.2])
    ax.tick_params(axis="both", labelsize=8.3, length=3.2, width=0.8, color="#333333")
    for sp in ax.spines.values():
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.85)

    # Cluster ellipses (carefully matched to reference geometry)
    ellipses = [
        # (cx, cy, width, height, angle, label, label_xy, line_end_xy, ha)
        (-0.335, 0.095, 0.225, 0.275, 42, "簇群 4", (-0.375, -0.052), (-0.315, -0.008), "center"),
        (0.058, 0.058, 0.088, 0.195, 22, "簇群 5", (-0.068, 0.024), (0.015, 0.024), "right"),
        (0.064, -0.092, 0.066, 0.125, -4, "簇群 1", (-0.065, -0.092), (0.030, -0.092), "right"),
        (0.035, -0.262, 0.068, 0.105, -24, "簇群 2", (-0.085, -0.262), (0.002, -0.262), "right"),
        (0.173, 0.190, 0.062, 0.048, 0, "簇群 3", (0.065, 0.190), (0.141, 0.190), "right"),
    ]
    for cx, cy, w, h, ang, lab, lxy, exy, ha in ellipses:
        ell = mpatches.Ellipse(
            (cx, cy),
            width=w,
            height=h,
            angle=ang,
            facecolor=colors["cluster_bg"],
            edgecolor="#222222",
            lw=0.95,
            zorder=1,
        )
        ax.add_patch(ell)
        ax.plot([lxy[0], exy[0]], [lxy[1], exy[1]], color="#111111", lw=0.85, zorder=2)
        tx = lxy[0] - 0.010 if ha == "right" else lxy[0]
        ty = lxy[1] - 0.016 if ha == "center" else lxy[1]
        ax.text(
            tx,
            ty,
            lab,
            fontsize=9.4,
            fontweight="bold",
            color="#111111",
            ha=ha,
            va="center",
            zorder=5,
        )

    # PCA scatter points by group A..G
    pts = {
        "C": [(-0.425, 0.122), (-0.420, 0.115), (-0.335, 0.100), (-0.315, 0.172), (-0.280, 0.020), (-0.235, 0.000)],
        "G": [(0.015, 0.100)],
        "D": [(0.072, 0.012), (0.088, 0.009), (0.105, 0.013)],
        "F": [(0.062, -0.058), (0.068, -0.122)],
        "B": [(0.048, -0.232), (0.042, -0.262), (0.032, -0.282), (0.020, -0.268), (0.038, -0.258)],
        "A": [(0.172, 0.188), (0.178, 0.186), (0.170, 0.195), (0.168, 0.184), (0.175, 0.192), (0.182, 0.189), (0.166, 0.188)],
        "E": [(0.172, 0.198)],
    }
    # Add tiny dark backing dot inside cluster 3 matching reference overlap
    ax.scatter([0.176], [0.185], s=68, facecolor="#787878", edgecolor="#111111", linewidths=0.8, zorder=3)
    for key in ["F", "C", "G", "D", "B", "A", "E"]:
        xs = [p[0] for p in pts[key]]
        ys = [p[1] for p in pts[key]]
        ax.scatter(
            xs,
            ys,
            s=76,
            facecolor=colors["series"][key],
            edgecolor="#111111",
            linewidths=0.9,
            zorder=4,
        )

    ax.set_xlabel("主成分 1 (47.0%)", fontsize=12.2, fontweight="bold", labelpad=6)
    ax.set_ylabel("主成分 2 (27.3%)", fontsize=12.2, fontweight="bold", labelpad=6)

    # Vertical legend to the right of Panel E
    handles = [
        plt.Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors["series"][k],
            markeredgecolor="#111111",
            markeredgewidth=0.9,
            markersize=9.2,
            label=k,
        )
        for k in ["A", "B", "C", "D", "E", "F", "G"]
    ]
    ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(1.03, 0.50),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.45,
        fontsize=9.2,
        borderaxespad=0.0,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _get_colors()
    fig = plt.figure(figsize=(15.0, 8.0), facecolor="#FFFFFF")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)
    _draw_panel_d(fig, colors)
    _draw_panel_e(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
