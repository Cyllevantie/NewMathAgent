# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy.stats import gaussian_kde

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


def _blend_with_white(color_hex: str, weight_color: float) -> tuple:
    rgb = np.array(mcolors.to_rgb(color_hex))
    return tuple(rgb * weight_color + np.ones(3) * (1.0 - weight_color))


def _resolve_colors() -> dict:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        c_a = pal[0]
        c_b = pal[1] if len(pal) > 1 else pal[2 % len(pal)]
        return {
            "a_violin": _blend_with_white(c_a, 0.72),
            "a_box": c_a,
            "a_dot": _blend_with_white(c_a, 0.85),
            "b_violin": _blend_with_white(c_b, 0.72),
            "b_box": c_b,
            "b_dot": _blend_with_white(c_b, 0.85),
            "bar_bg": "#E7E8E8",
            "arrow": "#4A5660",
            "edge": "#1F1F1F",
        }
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_a = mcolors.to_hex(cmap(0.22))
        c_b = mcolors.to_hex(cmap(0.78))
        return {
            "a_violin": _blend_with_white(c_a, 0.72),
            "a_box": c_a,
            "a_dot": _blend_with_white(c_a, 0.85),
            "b_violin": _blend_with_white(c_b, 0.72),
            "b_box": c_b,
            "b_dot": _blend_with_white(c_b, 0.85),
            "bar_bg": "#E7E8E8",
            "arrow": "#4A5660",
            "edge": "#1F1F1F",
        }
    return {
        "a_violin": "#C7DFEE",
        "a_box": "#97C5E1",
        "a_dot": "#A6CBE0",
        "b_violin": "#B0D9B0",
        "b_box": "#7FC280",
        "b_dot": "#8CC68E",
        "bar_bg": "#E7E8E8",
        "arrow": "#4B5661",
        "edge": "#1E1E1E",
    }


def _gen_mixture(rng: np.random.Generator, specs: list, low: float, high: float) -> np.ndarray:
    parts = []
    for n, mu, sd in specs:
        parts.append(rng.normal(mu, sd, int(n)))
    vals = np.concatenate(parts)
    return np.clip(vals, low, high)


def _synthesize_data() -> dict:
    rng = np.random.default_rng(7302026)

    # Top-left: T1 horizon, Group A (strict constraint)
    tl_0 = _gen_mixture(
        rng,
        [(180, 235, 68), (110, 345, 95), (65, 520, 88), (38, 665, 85), (14, 105, 45), (12, 815, 42)],
        18, 905,
    )
    tl_1 = _gen_mixture(
        rng,
        [(170, 215, 24), (80, 275, 45), (32, 345, 48), (20, 145, 28), (6, 485, 45), (4, 795, 10)],
        85, 815,
    )
    tl_2 = _gen_mixture(
        rng,
        [(160, 218, 25), (65, 280, 42), (24, 340, 38), (18, 130, 30), (5, 495, 42), (4, 798, 9)],
        68, 812,
    )
    tl_3 = np.array([108, 128, 192, 196, 206, 210])
    tl_4 = np.array([98, 118])
    tl_5 = _gen_mixture(
        rng,
        [(165, 255, 58), (65, 185, 55), (45, 340, 48), (16, 85, 35), (8, 425, 24)],
        16, 470,
    )

    # Top-right: T1 horizon, Group B (relaxed constraint)
    tr_0_body = _gen_mixture(
        rng,
        [(360, 190, 48), (220, 265, 68), (110, 135, 26), (95, 365, 72), (55, 495, 85)],
        82, 680,
    )
    tr_0_tail = np.concatenate([
        rng.uniform(460, 740, 58),
        rng.uniform(740, 920, 26),
    ])
    tr_0 = np.concatenate([tr_0_body, tr_0_tail])

    tr_1_body = _gen_mixture(
        rng,
        [(280, 182, 42), (140, 232, 48), (65, 122, 20), (35, 310, 42)],
        76, 435,
    )
    tr_1 = np.concatenate([tr_1_body, rng.uniform(335, 425, 18)])

    tr_2_body = _gen_mixture(
        rng,
        [(270, 178, 38), (130, 224, 42), (65, 120, 22), (28, 295, 38)],
        74, 415,
    )
    tr_2 = np.concatenate([tr_2_body, rng.uniform(315, 408, 16)])

    tr_3 = _gen_mixture(
        rng,
        [(220, 152, 26), (65, 118, 16), (50, 188, 18)],
        86, 228,
    )
    tr_4 = np.concatenate([
        _gen_mixture(rng, [(240, 112, 10), (70, 134, 16), (16, 165, 14)], 96, 200),
        np.array([224, 230, 237, 241]),
    ])
    tr_5_body = _gen_mixture(
        rng,
        [(300, 185, 46), (155, 250, 54), (70, 124, 22), (45, 355, 65)],
        76, 520,
    )
    tr_5 = np.concatenate([tr_5_body, rng.uniform(365, 685, 46)])

    # Bottom-left: T2 horizon, Group A
    bl_0 = _gen_mixture(
        rng,
        [(200, 595, 165), (140, 825, 210), (75, 1180, 235), (42, 1520, 195), (20, 265, 125), (10, 1860, 130)],
        18, 2140,
    )
    bl_1 = _gen_mixture(
        rng,
        [(185, 565, 78), (95, 785, 135), (40, 995, 125), (22, 345, 92), (8, 1260, 110), (5, 1510, 38)],
        110, 1615,
    )
    bl_2 = _gen_mixture(
        rng,
        [(170, 585, 105), (90, 825, 165), (36, 1085, 165), (26, 295, 115), (7, 1445, 65)],
        20, 1550,
    )
    bl_3 = np.array([260, 290, 412, 434, 548, 616])
    bl_4 = np.array([258, 292, 298])
    bl_5 = _gen_mixture(
        rng,
        [(185, 635, 145), (95, 865, 165), (55, 415, 125), (22, 145, 68), (12, 1190, 115), (5, 1465, 32)],
        18, 1535,
    )

    # Bottom-right: T2 horizon, Group B
    br_0_body = _gen_mixture(
        rng,
        [(360, 520, 155), (235, 745, 195), (110, 320, 85), (95, 1020, 215), (42, 1350, 200)],
        125, 1650,
    )
    br_0 = np.concatenate([br_0_body, rng.uniform(1400, 2105, 36)])

    br_1_body = _gen_mixture(
        rng,
        [(295, 530, 125), (155, 740, 150), (65, 365, 72), (42, 975, 125)],
        210, 1250,
    )
    br_1 = np.concatenate([br_1_body, rng.uniform(1060, 1270, 22)])

    br_2_body = _gen_mixture(
        rng,
        [(285, 505, 118), (140, 710, 140), (62, 350, 68), (35, 920, 118)],
        210, 1190,
    )
    br_2 = np.concatenate([br_2_body, rng.uniform(1020, 1185, 18)])

    br_3 = np.concatenate([
        _gen_mixture(rng, [(240, 412, 30), (65, 365, 22), (45, 458, 22)], 310, 520),
        np.array([224, 232, 240, 250, 265, 578, 592, 608, 622]),
    ])
    br_4 = np.concatenate([
        _gen_mixture(rng, [(220, 355, 52), (75, 275, 28), (60, 435, 36)], 222, 530),
        np.array([588, 605, 618, 632, 642]),
    ])
    br_5_body = _gen_mixture(
        rng,
        [(310, 535, 130), (160, 735, 155), (75, 350, 75), (48, 980, 145)],
        130, 1280,
    )
    br_5 = np.concatenate([br_5_body, rng.uniform(1120, 1525, 30)])

    return {
        "shares_a": [100.0, 24.0, 10.0, 4.0, 1.5, 32.0],
        "shares_b": [100.0, 52.0, 45.0, 13.0, 11.0, 67.0],
        "tl": [tl_0, tl_1, tl_2, tl_3, tl_4, tl_5],
        "tr": [tr_0, tr_1, tr_2, tr_3, tr_4, tr_5],
        "bl": [bl_0, bl_1, bl_2, bl_3, bl_4, bl_5],
        "br": [br_0, br_1, br_2, br_3, br_4, br_5],
    }


def _draw_violin_and_box(
    ax: plt.Axes,
    pos: int,
    vals: np.ndarray,
    v_color,
    b_color,
    d_color,
    edge_color: str,
    width: float = 0.44,
    bw_scale: float = 1.0,
    sparse_only: bool = False,
    outlier_thresh: float = None,
    show_upper_dots: bool = False,
) -> None:
    if sparse_only:
        ax.scatter(
            np.full(len(vals), pos, dtype=float),
            vals,
            s=11,
            color=d_color,
            edgecolors="none",
            alpha=0.88,
            zorder=4,
        )
        return

    y_min = float(np.min(vals))
    y_max = float(np.max(vals))
    grid = np.linspace(y_min, y_max, 240)
    kde = gaussian_kde(vals)
    if bw_scale != 1.0:
        kde.set_bandwidth(kde.factor * bw_scale)
    dens = kde(grid)
    d_max = float(np.max(dens))
    if d_max > 0:
        dens = dens / d_max * width

    ax.fill_betweenx(
        grid,
        pos - dens,
        pos + dens,
        facecolor=v_color,
        edgecolor="none",
        alpha=0.88,
        zorder=2,
    )

    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    w_lo = float(np.min(vals[vals >= q1 - 1.5 * iqr]))
    w_hi = float(np.max(vals[vals <= q3 + 1.5 * iqr]))

    ax.plot([pos, pos], [w_lo, w_hi], color=edge_color, linewidth=1.0, zorder=3)

    box_w = 0.145
    rect = mpatches.Rectangle(
        (pos - box_w / 2.0, q1),
        box_w,
        max(q3 - q1, 1e-3),
        facecolor=b_color,
        edgecolor=edge_color,
        linewidth=1.05,
        zorder=4,
    )
    ax.add_patch(rect)
    ax.plot([pos - box_w / 2.0, pos + box_w / 2.0], [med, med], color=edge_color, linewidth=1.45, zorder=5)

    if show_upper_dots:
        if outlier_thresh is None:
            outliers = vals[(vals > w_hi) | (vals < w_lo)]
        else:
            outliers = vals[(vals > outlier_thresh) | (vals < w_lo)]
        if len(outliers) > 0:
            ax.scatter(
                np.full(len(outliers), pos, dtype=float),
                outliers,
                s=8.5,
                color=d_color,
                edgecolors="none",
                alpha=0.85,
                zorder=3.2,
            )


def _draw_stepline_arrow(ax: plt.Axes, pts: list, color: str, lw: float = 0.95) -> None:
    xs = [p[0] for p in pts[:-1]]
    ys = [p[1] for p in pts[:-1]]
    if len(xs) >= 2:
        ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="butt", zorder=6)
    p_start = pts[-2]
    p_end = pts[-1]
    ax.annotate(
        "",
        xy=p_end,
        xytext=p_start,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.38,head_width=0.22",
            color=color,
            lw=lw,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=6,
    )


def _add_phase_annotations(
    ax: plt.Axes,
    cfg: dict,
    arrow_color: str,
) -> None:
    kw_title = dict(fontsize=7.6, fontweight="bold", color="#111111", va="bottom", ha="left", zorder=7)
    kw_body = dict(fontsize=7.0, color="#1F1F1F", va="top", ha="left", linespacing=1.22, zorder=7)

    # 1. Formative phase
    f = cfg["formative"]
    ax.text(f["tx"], f["ty"], "形成期", **kw_title)
    ax.text(f["tx"], f["ty"] - f["gap"], "初期规划与\n失效率约束", **kw_body)
    _draw_stepline_arrow(ax, f["arrow"], arrow_color)

    # 2. Acceleration phase
    a = cfg["accel"]
    ax.text(a["tx"], a["ty"], "加速期", **kw_title)
    ax.text(a["tx"], a["ty"] - a["gap"], "年均增速（CAGR）\n阶段 1–2 区间", **kw_body)
    _draw_stepline_arrow(ax, a["arrow"], arrow_color)

    # 3. Stable growth phase
    s = cfg["stable"]
    ax.text(s["tx"], s["ty"], "平稳增长期", **kw_title)
    ax.text(s["tx"], s["ty"] - s["gap"], "后期最大年增量归一化至\n基准容量水平：", **kw_body)
    h_y = s["hy"]
    ax.plot([s["hx0"], 4.0], [h_y, h_y], color=arrow_color, linewidth=0.95, zorder=6)
    _draw_stepline_arrow(ax, [(3.0, h_y), (3.0, s["dy3"])], arrow_color)
    _draw_stepline_arrow(ax, [(4.0, h_y), (4.0, s["dy4"])], arrow_color)
    ax.text(2.91, h_y - s["sgap"], "…基准点", fontsize=6.9, color="#1F1F1F", ha="right", va="top", zorder=7)
    ax.text(3.08, h_y - s["sgap"], "…增长曲线\n最陡斜率点", fontsize=6.9, color="#1F1F1F", ha="left", va="top", linespacing=1.18, zorder=7)

    # 4. Relaxed constraints
    r = cfg["relaxed"]
    ax.text(r["tx"], r["ty"], "松弛约束", fontsize=7.6, fontweight="bold", color="#111111", ha="center", va="bottom", zorder=7)
    ax.text(
        r["tx"],
        r["ty"] - r["gap"],
        "双倍规划与零失效率\n对标系统高增速\n（极端理想假设）",
        fontsize=6.9,
        color="#1F1F1F",
        ha="center",
        va="top",
        linespacing=1.22,
        zorder=7,
    )


def _draw_legend_box_icon(fig: plt.Figure, rect_fig: list, fill_color, box_color, edge_color: str) -> None:
    ax_ic = fig.add_axes(rect_fig)
    ax_ic.set_xlim(0, 1)
    ax_ic.set_ylim(0, 1)
    ax_ic.axis("off")
    ax_ic.add_patch(mpatches.Rectangle((0.02, 0.02), 0.96, 0.96, facecolor=fill_color, edgecolor="none"))
    ax_ic.plot([0.5, 0.5], [0.14, 0.88], color=edge_color, linewidth=0.95)
    ax_ic.add_patch(mpatches.Rectangle((0.27, 0.30), 0.46, 0.40, facecolor=box_color, edgecolor=edge_color, linewidth=0.95))
    ax_ic.plot([0.27, 0.73], [0.50, 0.50], color=edge_color, linewidth=1.25)


def main() -> None:
    colors = _resolve_colors()
    data = _synthesize_data()

    fig = plt.figure(figsize=(10.0, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas white anchor patches at exact opposite corners to lock 1:1 aspect under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, linewidth=0.1)

    # Precise 2x2 axes rectangles matching reference proportions (minimal inner horizontal gap, compact vertical gap)
    left_x = 0.072
    panel_w = 0.433
    mid_gap_x = 0.0
    right_x = left_x + panel_w + mid_gap_x

    bot_y = 0.115
    panel_h = 0.376
    mid_gap_y = 0.038
    top_y = bot_y + panel_h + mid_gap_y

    ax_tl = fig.add_axes([left_x, top_y, panel_w, panel_h])
    ax_tr = fig.add_axes([right_x, top_y, panel_w, panel_h])
    ax_bl = fig.add_axes([left_x, bot_y, panel_w, panel_h])
    ax_br = fig.add_axes([right_x, bot_y, panel_w, panel_h])

    # Top custom legend matching Nature Climate Change graphic style
    leg_y = 0.946
    fig.text(
        0.370, leg_y + 0.017,
        "基准评估路径累计规模\n（左纵轴）",
        ha="right", va="center", fontsize=8.8, color="#1A1A1A", linespacing=1.22,
    )
    _draw_legend_box_icon(fig, [0.378, leg_y - 0.003, 0.036, 0.040], colors["a_violin"], colors["a_box"], colors["edge"])
    fig.text(0.420, leg_y + 0.017, "严格工况组 A", ha="left", va="center", fontsize=8.8, color="#1A1A1A")

    _draw_legend_box_icon(fig, [0.545, leg_y - 0.003, 0.036, 0.040], colors["b_violin"], colors["b_box"], colors["edge"])
    fig.text(0.587, leg_y + 0.017, "宽松工况组 B", ha="left", va="center", fontsize=8.8, color="#1A1A1A")

    fig.text(
        0.805, leg_y + 0.017,
        "可行路径占比\n（右纵轴）",
        ha="right", va="center", fontsize=8.8, color="#1A1A1A", linespacing=1.22,
    )
    ax_g = fig.add_axes([0.813, leg_y - 0.003, 0.036, 0.040])
    ax_g.set_xlim(0, 1)
    ax_g.set_ylim(0, 1)
    ax_g.axis("off")
    ax_g.add_patch(mpatches.Rectangle((0.02, 0.02), 0.96, 0.96, facecolor=colors["bar_bg"], edgecolor="none"))

    # Column and row headings
    fig.text(left_x + panel_w / 2.0, top_y + panel_h + 0.008, "严格工况组 A", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.text(right_x + panel_w / 2.0, top_y + panel_h + 0.008, "宽松工况组 B", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.text(left_x + panel_w + mid_gap_x / 2.0, top_y + panel_h + 0.008, "T1 阶段", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#111111")

    fig.text(left_x + panel_w / 2.0, bot_y + panel_h + 0.008, "严格工况组 A", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.text(right_x + panel_w / 2.0, bot_y + panel_h + 0.008, "宽松工况组 B", ha="center", va="bottom", fontsize=9.2, color="#111111")
    fig.text(left_x + panel_w + mid_gap_x / 2.0, bot_y + panel_h + 0.008, "T2 阶段", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#111111")

    x_labels = [
        "全部路径",
        "阶段 1 可行",
        "阶段 2 可行",
        "受限于 $G_0$",
        "受限于 $G_{\\max}$",
        "最乐观工况",
    ]
    xs = np.arange(6)

    panels = [
        (ax_tl, data["tl"], data["shares_a"], "a", (10, 990), [250, 500, 750], ["250", "500", "750"], True, False, "T1 阶段累计容量规模（单位）", False),
        (ax_tr, data["tr"], data["shares_b"], "b", (10, 990), [250, 500, 750], ["250", "500", "750"], False, True, "", False),
        (ax_bl, data["bl"], data["shares_a"], "a", (10, 2290), [500, 1000, 1500, 2000], ["500", "1,000", "1,500", "2,000"], True, False, "T2 阶段累计容量规模（单位）", True),
        (ax_br, data["br"], data["shares_b"], "b", (10, 2290), [500, 1000, 1500, 2000], ["500", "1,000", "1,500", "2,000"], False, True, "", True),
    ]

    annot_cfgs = {
        "tl": {
            "formative": {"tx": 0.12, "ty": 925, "gap": 12, "arrow": [(0.58, 868), (1.0, 868), (1.0, 822)]},
            "accel": {"tx": 1.07, "ty": 725, "gap": 12, "arrow": [(1.12, 610), (2.0, 610), (2.0, 495)]},
            "stable": {"tx": 2.08, "ty": 505, "gap": 12, "hy": 388, "hx0": 2.15, "dy3": 235, "dy4": 148, "sgap": 14},
            "relaxed": {"tx": 4.78, "ty": 635, "gap": 12},
        },
        "tr": {
            "formative": {"tx": 0.12, "ty": 925, "gap": 12, "arrow": [(0.58, 868), (1.0, 868), (1.0, 575)]},
            "accel": {"tx": 1.07, "ty": 725, "gap": 12, "arrow": [(1.12, 610), (2.0, 610), (2.0, 468)]},
            "stable": {"tx": 2.08, "ty": 505, "gap": 12, "hy": 388, "hx0": 2.15, "dy3": 248, "dy4": 265, "sgap": 14},
            "relaxed": {"tx": 4.78, "ty": 830, "gap": 12},
        },
        "bl": {
            "formative": {"tx": 0.12, "ty": 2145, "gap": 28, "arrow": [(0.58, 2015), (1.0, 2015), (1.0, 1650)]},
            "accel": {"tx": 1.07, "ty": 1995, "gap": 28, "arrow": [(1.12, 1745), (2.0, 1745), (2.0, 1575)]},
            "stable": {"tx": 2.08, "ty": 1495, "gap": 28, "hy": 1225, "hx0": 2.15, "dy3": 680, "dy4": 355, "sgap": 34},
            "relaxed": {"tx": 4.78, "ty": 1765, "gap": 28},
        },
        "br": {
            "formative": {"tx": 0.12, "ty": 2145, "gap": 28, "arrow": [(0.58, 2015), (1.0, 2015), (1.0, 1345)]},
            "accel": {"tx": 1.07, "ty": 1705, "gap": 28, "arrow": [(1.12, 1445), (2.0, 1445), (2.0, 1230)]},
            "stable": {"tx": 2.08, "ty": 1355, "gap": 28, "hy": 1095, "hx0": 2.15, "dy3": 680, "dy4": 700, "sgap": 34},
            "relaxed": {"tx": 4.78, "ty": 1825, "gap": 28},
        },
    }

    keys = ["tl", "tr", "bl", "br"]
    for idx, (ax, series, shares, grp, ylim, yticks, yticklabels, show_left, show_right, ylabel_left, show_x) in enumerate(panels):
        key = keys[idx]
        ax.set_xlim(-0.5, 5.5)
        ax.set_ylim(*ylim)
        ax.set_facecolor("#FFFFFF")

        # Background share step-bars on twin right axis
        ax_r = ax.twinx()
        ax_r.set_ylim(0, 100)
        ax_r.bar(
            xs,
            shares,
            width=1.0,
            color=colors["bar_bg"],
            edgecolor="none",
            align="center",
            zorder=0,
        )
        # Keep violin axis above bar axis
        ax.set_zorder(ax_r.get_zorder() + 1)
        ax.patch.set_visible(False)

        v_col = colors[f"{grp}_violin"]
        b_col = colors[f"{grp}_box"]
        d_col = colors[f"{grp}_dot"]

        for p_i, vals in enumerate(series):
            is_sparse = (grp == "a" and p_i in (3, 4))
            show_dots = (grp == "b" and p_i in (0, 1, 2, 3, 4, 5)) or (grp == "a" and p_i in (0, 1, 2, 5))
            bw_s = 0.85 if (grp == "b" and p_i == 4) else (0.95 if p_i in (1, 2) else 1.0)
            w_v = 0.46 if p_i == 0 else (0.43 if p_i in (1, 2, 5) else 0.40)
            _draw_violin_and_box(
                ax,
                p_i,
                vals,
                v_col,
                b_col,
                d_col,
                colors["edge"],
                width=w_v,
                bw_scale=bw_s,
                sparse_only=is_sparse,
                show_upper_dots=show_dots,
            )

        _add_phase_annotations(ax, annot_cfgs[key], colors["arrow"])

        # Spines & ticks
        for sp in ("top", "bottom", "left", "right"):
            ax.spines[sp].set_color("#222222")
            ax.spines[sp].set_linewidth(0.85)
            ax_r.spines[sp].set_visible(False)

        ax.set_yticks(yticks)
        if show_left:
            ax.set_yticklabels(yticklabels, fontsize=8.2, color="#1A1A1A")
            ax.tick_params(axis="y", length=3.5, width=0.8, color="#222222", pad=4)
            ax.set_ylabel(ylabel_left, fontsize=9.2, color="#1A1A1A", labelpad=8)
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", left=False, right=False)

        ax_r.set_yticks([20, 40, 60, 80])
        if show_right:
            ax_r.set_yticklabels(["20", "40", "60", "80"], fontsize=8.2, color="#1A1A1A")
            ax_r.tick_params(axis="y", length=3.5, width=0.8, color="#222222", pad=4, left=False, right=True)
            ax_r.set_ylabel("各工况组可行路径占比（%）", fontsize=9.2, color="#1A1A1A", labelpad=10)
        else:
            ax_r.set_yticklabels([])
            ax_r.tick_params(axis="y", left=False, right=False)

        ax.set_xticks(xs)
        if show_x:
            ax.set_xticklabels(x_labels, fontsize=8.4, color="#1A1A1A", rotation=40, ha="right", rotation_mode="anchor")
            ax.tick_params(axis="x", length=3.5, width=0.8, color="#222222", pad=4)
        else:
            ax.set_xticklabels([])
            ax.tick_params(axis="x", bottom=False, top=False)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
