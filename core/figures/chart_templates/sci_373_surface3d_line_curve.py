# -*- coding: utf-8 -*-
"""
d00373 — Nature Fig.1 1:1 复刻: 三维催化反应曲面与动力学曲线
纯 Matplotlib + NumPy 独立脚本 (无 pandas/seaborn/networkx/plotly 依赖)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.85


# ---------------------------------------------------------------------------
# 配色与换色钩子
# ---------------------------------------------------------------------------
_RECOLOR_PAL = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
_CMAP_ENV = os.environ.get("NMA_FIG_CMAP", "").strip()

if _RECOLOR_PAL:
    _pal = get_palette("auto")
    BAR_COLOR = _pal[0]
    CURVE_COLORS = [_pal[i % len(_pal)] for i in range(5)]
    COL_PROD = _pal[0]
    COL_PROD_FILL = _pal[0]
    COL_SUB2 = _pal[1] if len(_pal) > 1 else _pal[0]
    COL_SUB1 = _pal[2] if len(_pal) > 2 else _pal[0]
    COL_HIGHLIGHT = _pal[0]
    COL_EQ1 = "#666666"
    COL_LINEAR = "#999999"
else:
    BAR_COLOR = "#0D9E6E"
    CURVE_COLORS = ["#1F5FA7", "#8BB8DC", "#9A9A9A", "#EAB582", "#DE7A35"]
    COL_PROD = "#E31A1C"
    COL_PROD_FILL = "#F58684"
    COL_SUB2 = "#E88D44"
    COL_SUB1 = "#A8BCD9"
    COL_HIGHLIGHT = "#E31A1C"
    COL_EQ1 = "#808080"
    COL_LINEAR = "#9A9A9A"

_NATURE_RDYLBU_STOPS = [
    "#A50026",
    "#D73027",
    "#E95538",
    "#F88C51",
    "#FDBE70",
    "#FEEFA6",
    "#E4F4F1",
    "#9BCCE2",
    "#6297C6",
    "#3E5EA8",
    "#35429B",
    "#313695",
]
if _CMAP_ENV:
    SURF_CMAP = plt.get_cmap(_CMAP_ENV)
else:
    SURF_CMAP = LinearSegmentedColormap.from_list("nature_rdylbu", _NATURE_RDYLBU_STOPS, N=256)


# ---------------------------------------------------------------------------
# 动力学 ODE 求解器 (双分子竞争耦合)
# ---------------------------------------------------------------------------
def simulate_kinetics(e1_0: float, e2_0: float, ratio: float, conv_target: float = 0.99, return_traj: bool = False):
    """
    ratio = k_hetero / k_homo
    返回终态 (e3_homo, e1, e2)；若 return_traj=True，返回转化率轨迹数组
    """
    L1 = 0.5 * (1.0 + e1_0)
    D1 = 0.5 * (1.0 - e1_0)
    L2 = 0.5 * (1.0 + e2_0)
    D2 = 0.5 * (1.0 - e2_0)
    LL = 0.0
    DD = 0.0

    # RK4 自适应固定步长积分（双分子方程非常光滑）
    def deriv(state):
        l1, d1, l2, d2, ll, dd = state
        r_ll = l1 * l2
        r_dd = d1 * d2
        r_ld = ratio * l1 * d2
        r_dl = ratio * d1 * l2
        return np.array([
            -(r_ll + r_ld),
            -(r_dd + r_dl),
            -(r_ll + r_dl),
            -(r_dd + r_ld),
            r_ll,
            r_dd,
        ])

    state = np.array([L1, D1, L2, D2, LL, DD], dtype=float)
    trajs = [(0.0, (e1_0 + e2_0) / (1.0 + e1_0 * e2_0), e1_0, e2_0)]

    # 逐步增大时间步长以高效逼近高转化率
    dt = 0.02
    for step_idx in range(2500):
        tot = state[0] + state[1]
        conv = 1.0 - tot
        if conv >= conv_target:
            break
        if step_idx > 200:
            dt = 0.08
        if step_idx > 600:
            dt = 0.25
        if step_idx > 1000:
            dt = 0.8

        k1 = deriv(state)
        k2 = deriv(state + 0.5 * dt * k1)
        k3 = deriv(state + 0.5 * dt * k2)
        k4 = deriv(state + dt * k3)
        nxt = state + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        nxt = np.maximum(nxt, 0.0)
        tot_nxt = nxt[0] + nxt[1]
        if 1.0 - tot_nxt > conv_target:
            # 线性插值到目标转化率
            alpha = (tot - (1.0 - conv_target)) / max(tot - tot_nxt, 1e-12)
            state = state + alpha * (nxt - state)
            tot_c = state[0] + state[1]
            s_p = state[4] + state[5]
            if return_traj and s_p > 1e-12:
                trajs.append((
                    conv_target,
                    (state[4] - state[5]) / s_p,
                    (state[0] - state[1]) / max(tot_c, 1e-12),
                    (state[2] - state[3]) / max(state[2] + state[3], 1e-12),
                ))
            break
        state = nxt
        if return_traj:
            s_p = state[4] + state[5]
            tot_1 = state[0] + state[1]
            tot_2 = state[2] + state[3]
            if s_p > 1e-12:
                trajs.append((
                    1.0 - tot_1,
                    (state[4] - state[5]) / s_p,
                    (state[0] - state[1]) / max(tot_1, 1e-12),
                    (state[2] - state[3]) / max(tot_2, 1e-12),
                ))

    if return_traj:
        arr = np.array(trajs)
        return arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 3]

    s_p = state[4] + state[5]
    if s_p < 1e-12:
        e3 = (e1_0 + e2_0) / (1.0 + e1_0 * e2_0)
    else:
        e3 = (state[4] - state[5]) / s_p
    e1 = (state[0] - state[1]) / max(state[0] + state[1], 1e-12)
    e2 = (state[2] - state[3]) / max(state[2] + state[3], 1e-12)
    return e3, e1, e2


# ---------------------------------------------------------------------------
# Panel a: 简洁键线式反应方程式 & 催化单元
# ---------------------------------------------------------------------------
def _bond(ax, p1, p2, lw=1.05, color="#111111", offset=0.0):
    x1, y1 = p1
    x2, y2 = p2
    if offset != 0.0:
        dx, dy = x2 - x1, y2 - y1
        L = max(np.hypot(dx, dy), 1e-9)
        nx, ny = -dy / L * offset, dx / L * offset
        ax.plot([x1 + nx, x2 + nx], [y1 + ny, y2 + ny], color=color, lw=lw, solid_capstyle="round")
    else:
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle="round")


def draw_panel_a(ax):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 分子 1: R1-CH(*)(NHAc)-C≡N
    x0, y0 = 0.022, 0.50
    p_me = (x0, y0)
    p_co = (x0 + 0.022, y0 + 0.14)
    p_nh = (x0 + 0.044, y0 + 0.00)
    p_ca = (x0 + 0.066, y0 + 0.14)
    p_cn = (x0 + 0.088, y0 + 0.00)
    _bond(ax, p_me, p_co)
    _bond(ax, p_co, p_nh)
    _bond(ax, p_co, (p_co[0], p_co[1] + 0.19), offset=-0.0030)
    _bond(ax, p_co, (p_co[0], p_co[1] + 0.19), offset=+0.0030)
    ax.text(p_co[0], p_co[1] + 0.25, "O", ha="center", va="center", fontsize=8.0)
    ax.text(p_nh[0], p_nh[1] - 0.05, "NH", ha="center", va="top", fontsize=7.6,
            bbox=dict(boxstyle="square,pad=0.06", fc="white", ec="none"))
    _bond(ax, (p_nh[0] + 0.004, p_nh[1] + 0.025), p_ca)
    _bond(ax, p_ca, (p_ca[0], p_ca[1] + 0.20))
    ax.text(p_ca[0], p_ca[1] + 0.26, r"$\mathrm{R}^1$", ha="center", va="center", fontsize=8.0)
    ax.text(p_ca[0], p_ca[1] - 0.13, "*", ha="center", va="center", fontsize=9.5, fontweight="bold")
    _bond(ax, p_ca, (p_cn[0] - 0.002, p_cn[1] + 0.020))
    # 三键 C≡N (清晰的三条平行线)
    p_n = (p_cn[0] + 0.024, p_cn[1] - 0.11)
    for off in (-0.0048, 0.0, 0.0048):
        _bond(ax, (p_cn[0] - 0.002, p_cn[1] + 0.020), (p_n[0] - 0.002, p_n[1] + 0.032), lw=0.72, offset=off)
    ax.text(p_n[0] + 0.003, p_n[1] - 0.015, "N", ha="left", va="center", fontsize=8.0,
            bbox=dict(boxstyle="square,pad=0.04", fc="white", ec="none"))
    ax.text(x0 + 0.045, 0.10, "1", ha="center", va="center", fontsize=8.5, fontweight="bold")

    # 加号
    ax.text(0.148, 0.57, "+", ha="center", va="center", fontsize=11)

    # 分子 2: H2N-CH(*)(R2)-C(=O)-XH
    x0, y0 = 0.195, 0.62
    p_n2 = (x0, y0)
    p_ca2 = (x0 + 0.024, y0 - 0.12)
    p_co2 = (x0 + 0.048, y0 + 0.00)
    p_xh2 = (x0 + 0.072, y0 - 0.12)
    ax.text(p_n2[0] - 0.003, p_n2[1] + 0.01, r"$\mathrm{H}_2\mathrm{N}$", ha="right", va="bottom", fontsize=7.8)
    _bond(ax, (p_n2[0], p_n2[1]), p_ca2)
    _bond(ax, p_ca2, p_co2)
    _bond(ax, p_ca2, (p_ca2[0], p_ca2[1] - 0.21))
    ax.text(p_ca2[0], p_ca2[1] - 0.27, r"$\mathrm{R}^2$", ha="center", va="center", fontsize=8.0)
    ax.text(p_ca2[0], p_ca2[1] + 0.13, "*", ha="center", va="center", fontsize=9.5, fontweight="bold")
    _bond(ax, p_co2, (p_co2[0], p_co2[1] + 0.19), offset=-0.0030)
    _bond(ax, p_co2, (p_co2[0], p_co2[1] + 0.19), offset=+0.0030)
    ax.text(p_co2[0], p_co2[1] + 0.25, "O", ha="center", va="center", fontsize=8.0)
    _bond(ax, p_co2, p_xh2)
    ax.text(p_xh2[0] + 0.003, p_xh2[1] - 0.02, "XH", ha="left", va="center", fontsize=7.8,
            bbox=dict(boxstyle="square,pad=0.04", fc="white", ec="none"))
    ax.text(x0 + 0.036, 0.10, "2", ha="center", va="center", fontsize=8.5, fontweight="bold")

    # 反应箭头与条件
    ax.annotate("", xy=(0.422, 0.58), xytext=(0.305, 0.58),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.05))
    ax.text(0.363, 0.72, "4 或 5", ha="center", va="center", fontsize=8.0, fontweight="bold")
    ax.text(0.363, 0.45, r"$\mathrm{D}_2\mathrm{O}$", ha="center", va="center", fontsize=7.5)
    ax.text(0.363, 0.34, "pD 7.5–9.5; 5–60 °C", ha="center", va="center", fontsize=6.9)
    ax.text(0.363, 0.22, "1–15 天", ha="center", va="center", fontsize=6.9)
    ax.text(0.363, 0.10, "X = O, NH, NR", ha="center", va="center", fontsize=6.8)

    # 产物分子 3
    x0, y0 = 0.440, 0.50
    q0 = (x0, y0)
    q1 = (x0 + 0.021, y0 + 0.13)
    q2 = (x0 + 0.042, y0 + 0.00)
    q3 = (x0 + 0.063, y0 + 0.13)
    q4 = (x0 + 0.084, y0 + 0.00)
    q5 = (x0 + 0.105, y0 + 0.13)
    q6 = (x0 + 0.126, y0 + 0.00)
    q7 = (x0 + 0.147, y0 + 0.13)
    q8 = (x0 + 0.168, y0 + 0.00)
    _bond(ax, q0, q1)
    _bond(ax, q1, (q1[0], q1[1] + 0.19), offset=-0.0030)
    _bond(ax, q1, (q1[0], q1[1] + 0.19), offset=+0.0030)
    ax.text(q1[0], q1[1] + 0.25, "O", ha="center", va="center", fontsize=7.8)
    _bond(ax, q1, q2)
    ax.text(q2[0], q2[1] - 0.03, "NH", ha="center", va="top", fontsize=7.0,
            bbox=dict(boxstyle="square,pad=0.04", fc="white", ec="none"))
    _bond(ax, q2, q3)
    _bond(ax, q3, (q3[0], q3[1] + 0.19))
    ax.text(q3[0], q3[1] + 0.25, r"$\mathrm{R}^1$", ha="center", va="center", fontsize=7.8)
    ax.text(q3[0], q3[1] - 0.13, "*", ha="center", va="center", fontsize=9.0, fontweight="bold")
    _bond(ax, q3, q4)
    _bond(ax, q4, (q4[0], q4[1] - 0.18), offset=-0.0030)
    _bond(ax, q4, (q4[0], q4[1] - 0.18), offset=+0.0030)
    ax.text(q4[0], q4[1] - 0.25, "NH", ha="center", va="center", fontsize=7.0)
    _bond(ax, q4, q5)
    ax.text(q5[0], q5[1] + 0.04, "NH", ha="center", va="bottom", fontsize=7.0,
            bbox=dict(boxstyle="square,pad=0.04", fc="white", ec="none"))
    _bond(ax, q5, q6)
    _bond(ax, q6, (q6[0], q6[1] - 0.19))
    ax.text(q6[0], q6[1] - 0.25, r"$\mathrm{R}^2$", ha="center", va="center", fontsize=7.8)
    ax.text(q6[0], q6[1] + 0.13, "*", ha="center", va="center", fontsize=9.0, fontweight="bold")
    _bond(ax, q6, q7)
    _bond(ax, q7, (q7[0], q7[1] + 0.19), offset=-0.0030)
    _bond(ax, q7, (q7[0], q7[1] + 0.19), offset=+0.0030)
    ax.text(q7[0], q7[1] + 0.25, "O", ha="center", va="center", fontsize=7.8)
    _bond(ax, q7, q8)
    ax.text(q8[0] + 0.002, q8[1] - 0.02, "XH", ha="left", va="center", fontsize=7.6,
            bbox=dict(boxstyle="square,pad=0.04", fc="white", ec="none"))
    ax.text(x0 + 0.084, 0.10, "3", ha="center", va="center", fontsize=8.5, fontweight="bold")

    # 催化单元 4
    c4x, c4y = 0.695, 0.50
    r0 = (c4x, c4y)
    r1 = (c4x + 0.020, c4y + 0.13)
    r2 = (c4x + 0.040, c4y + 0.00)
    r3 = (c4x + 0.060, c4y + 0.13)
    r4 = (c4x + 0.080, c4y + 0.00)
    r5 = (c4x + 0.100, c4y + 0.13)
    _bond(ax, r0, r1)
    _bond(ax, r1, (r1[0], r1[1] + 0.18), offset=-0.0028)
    _bond(ax, r1, (r1[0], r1[1] + 0.18), offset=+0.0028)
    ax.text(r1[0], r1[1] + 0.24, "O", ha="center", va="center", fontsize=7.6)
    _bond(ax, r1, r2)
    ax.text(r2[0], r2[1] - 0.03, "NH", ha="center", va="top", fontsize=6.8,
            bbox=dict(boxstyle="square,pad=0.03", fc="white", ec="none"))
    _bond(ax, r2, r3)
    _bond(ax, r3, (r3[0], r3[1] + 0.21))
    _bond(ax, (r3[0], r3[1] + 0.21), (r3[0] - 0.018, r3[1] + 0.30), offset=-0.0028)
    _bond(ax, (r3[0], r3[1] + 0.21), (r3[0] - 0.018, r3[1] + 0.30), offset=+0.0028)
    ax.text(r3[0] - 0.022, r3[1] + 0.33, "O", ha="right", va="center", fontsize=7.4)
    _bond(ax, (r3[0], r3[1] + 0.21), (r3[0] + 0.017, r3[1] + 0.30))
    ax.text(r3[0] + 0.020, r3[1] + 0.33, "OH", ha="left", va="center", fontsize=7.2)
    ax.text(r3[0], r3[1] - 0.12, "*", ha="center", va="center", fontsize=8.8, fontweight="bold")
    _bond(ax, r3, r4)
    _bond(ax, r4, r5)
    ax.text(r5[0] + 0.003, r5[1] + 0.01, "SH", ha="left", va="center", fontsize=7.4)
    ax.text(c4x + 0.052, 0.21, "4", ha="center", va="center", fontsize=8.5, fontweight="bold")

    # 催化单元 5
    c5x, c5y = 0.835, 0.50
    s0 = (c5x, c5y)
    s1 = (c5x + 0.020, c5y + 0.13)
    s2 = (c5x + 0.040, c5y + 0.00)
    s3 = (c5x + 0.060, c5y + 0.13)
    s4 = (c5x + 0.080, c5y + 0.00)
    s5 = (c5x + 0.100, c5y + 0.13)
    _bond(ax, s0, s1)
    _bond(ax, s1, (s1[0], s1[1] + 0.18), offset=-0.0028)
    _bond(ax, s1, (s1[0], s1[1] + 0.18), offset=+0.0028)
    ax.text(s1[0], s1[1] + 0.24, "O", ha="center", va="center", fontsize=7.6)
    _bond(ax, s1, s2)
    ax.text(s2[0], s2[1] - 0.03, "NH", ha="center", va="top", fontsize=6.8,
            bbox=dict(boxstyle="square,pad=0.03", fc="white", ec="none"))
    _bond(ax, s2, s3)
    _bond(ax, s3, s4)
    _bond(ax, s4, s5)
    ax.text(s5[0] + 0.003, s5[1] + 0.01, "SH", ha="left", va="center", fontsize=7.4)
    ax.text(c5x + 0.052, 0.21, "5", ha="center", va="center", fontsize=8.5, fontweight="bold")

    ax.text(0.822, 0.06, "催化单元", ha="center", va="center", fontsize=8.2)


# ---------------------------------------------------------------------------
# Panel b: Nature 风格三线表 + 18 组柱状图
# ---------------------------------------------------------------------------
def draw_panel_b_table(ax):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    cols = [0.06, 0.28, 0.52, 0.74, 0.92]
    headers = [
        "序号",
        "前体腈基\n1",
        "协同配体\n2",
        "3 选择比\n(L-4)",
        "3 选择比\n(5)",
    ]
    rows = [
        ("A", "rac-A-CN", "L-B",              "1.9:1", "2.0:1"),
        ("B", "rac-C-CN", "L-B",              "1.5:1", "1.5:1"),
        ("C", "rac-A-CN", "D-B",              "1.7:1", "1.9:1"),
        ("D", "L-A-CN",   "rac-B",            "1.7:1", "1.9:1"),
        ("E", "rac-A-CN", r"L-B-$\mathrm{NH}_2$", "3.6:1", "3.8:1"),
    ]

    # 表头
    for x, h in zip(cols, headers):
        ax.text(x, 0.80, h, ha="center", va="center", fontsize=7.8, fontweight="normal", linespacing=1.25)

    # 三线表水平分隔线
    ax.plot([0.0, 1.0], [0.69, 0.69], color="#222222", lw=0.85)
    ax.plot([0.0, 1.0], [0.06, 0.06], color="#222222", lw=0.85)

    ys = np.linspace(0.58, 0.14, len(rows))
    for y, row in zip(ys, rows):
        for j, (x, val) in enumerate(zip(cols, row)):
            ax.text(x, y, val, ha="center", va="center", fontsize=7.6,
                    color="#1A1A1A", fontweight="normal")


def draw_panel_b_bars(ax):
    labels = [
        "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9",
        "L10", "L11", "L12", "L13", "L1-L1", "L13-L13", "L1-L6", "L13-L7", r"L13-$\mathrm{NH}_2$",
    ]
    heights = np.array([
        1.27, 1.62, 1.15, 1.37, 1.18, 1.02, 1.75, 1.50, 1.39,
        1.39, 1.28, 1.45, 1.97, 1.88, 3.00, 1.72, 2.95, 3.80,
    ])
    x = np.arange(len(labels))
    bar_colors = [BAR_COLOR] * len(labels)
    if _RECOLOR_PAL:
        pal = get_palette("auto")
        bar_colors = [pal[i % len(pal)] for i in range(len(labels))]

    ax.bar(x, heights - 1.0, bottom=1.0, width=0.46, color=bar_colors, edgecolor="none", zorder=3)
    ax.set_ylim(1.0, 4.0)
    ax.set_xlim(-0.8, len(labels) - 0.2)
    ax.set_yticks([1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=90, fontsize=6.6, ha="center", va="top")
    ax.set_ylabel("选择比 (d.r.)", fontsize=8.0, labelpad=4)
    ax.set_title("rac-A-CN 1；催化单元 5", fontsize=8.0, pad=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="y", labelsize=7.2, length=3)
    ax.tick_params(axis="x", length=0, pad=3)

    # 内部动力学拆分示意图（置于上方空白区域，避开右侧高柱）
    ax.text(0.4, 3.16, r"$1^{\mathrm{L}}$", fontsize=8.4, ha="center", va="center", fontweight="bold")
    ax.text(0.4, 2.56, r"$1^{\mathrm{D}}$", fontsize=8.4, ha="center", va="center", fontweight="bold")
    ax.text(0.4, 2.86, "+", fontsize=8.5, ha="center", va="center")

    ax.annotate("", xy=(3.7, 3.45), xytext=(1.1, 3.20),
                arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color="#222222", lw=0.9))
    ax.text(2.2, 3.50, r"$2^{\mathrm{L}}$", fontsize=7.6, ha="center", va="bottom")
    ax.text(2.5, 3.14, r"$k_{\mathrm{homo}}$", fontsize=7.4, ha="center", va="top")
    ax.text(4.5, 3.48, r"$3^{\mathrm{LL}}$", fontsize=8.4, ha="center", va="center", fontweight="bold")

    ax.annotate("", xy=(3.7, 2.28), xytext=(1.1, 2.53),
                arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color="#222222", lw=0.9))
    ax.text(2.2, 2.55, r"$2^{\mathrm{L}}$", fontsize=7.6, ha="center", va="bottom")
    ax.text(2.5, 2.18, r"$k_{\mathrm{hetero}}$", fontsize=7.4, ha="center", va="top")
    ax.text(4.5, 2.25, r"$3^{\mathrm{DL}}$", fontsize=8.4, ha="center", va="center", fontweight="bold")

    ax.text(6.0, 3.48, "同型通道：次要", fontsize=7.2, ha="left", va="center")
    ax.text(6.0, 2.86, "动力学拆分", fontsize=7.2, ha="left", va="center", fontweight="normal")
    ax.text(6.0, 2.25, "异型通道：主要", fontsize=7.2, ha="left", va="center")


# ---------------------------------------------------------------------------
# Panel c: 左侧公式 + 中央 3D 曲面 + 右侧双曲线图
# ---------------------------------------------------------------------------
def draw_panel_c_text(ax):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 反应通路
    def rxn_row(y, lhs, rate, rhs):
        ax.text(0.02, y, lhs, ha="left", va="center", fontsize=7.6)
        ax.annotate("", xy=(0.64, y), xytext=(0.35, y),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color="#222222", lw=0.9))
        ax.text(0.495, y + 0.020, rate, ha="center", va="bottom", fontsize=6.8)
        ax.text(0.68, y, rhs, ha="left", va="center", fontsize=7.6)

    rxn_row(0.84, r"$1^{\mathrm{L}} + 2^{\mathrm{L}}$", r"$k_{\mathrm{homo}}$", r"$3^{\mathrm{LL}}$")
    rxn_row(0.76, r"$1^{\mathrm{D}} + 2^{\mathrm{D}}$", r"$k_{\mathrm{homo}}$", r"$3^{\mathrm{DD}}$")
    rxn_row(0.66, r"$1^{\mathrm{L}} + 2^{\mathrm{D}}$", r"$k_{\mathrm{hetero}}$", r"$3^{\mathrm{LD}}$")
    rxn_row(0.58, r"$1^{\mathrm{D}} + 2^{\mathrm{L}}$", r"$k_{\mathrm{hetero}}$", r"$3^{\mathrm{DL}}$")

    # 公式 (1)
    ax.text(0.02, 0.44, "公式 (1)，预测值", fontsize=7.6, ha="left", va="center", fontweight="bold")
    ax.text(0.02, 0.39, "同型产物纯度 e.e.：", fontsize=7.4, ha="left", va="center")
    ax.text(0.02, 0.29,
            r"$\mathrm{e.e.}_{3,\mathrm{homo}} = \dfrac{\mathrm{e.e.}_{1} + \mathrm{e.e.}_{2}}{1 + \mathrm{e.e.}_{1} \times \mathrm{e.e.}_{2}}$",
            fontsize=8.2, ha="left", va="center")

    # 公式 (2)
    ax.text(0.02, 0.17, "公式 (2)，实验值", fontsize=7.6, ha="left", va="center", fontweight="bold")
    ax.text(0.02, 0.12, "同型产物纯度 e.e.：", fontsize=7.4, ha="left", va="center")
    ax.text(0.02, 0.02,
            r"$\mathrm{e.e.}_{3,\mathrm{homo}} = \dfrac{[3^{\mathrm{LL}}] - [3^{\mathrm{DD}}]}{[3^{\mathrm{LL}}] + [3^{\mathrm{DD}}]}$",
            fontsize=8.2, ha="left", va="center")


def draw_panel_c_3d(ax):
    n = 11  # 10x10 离散格面，与原图 1:1 对应
    e_vals = np.linspace(0.0, 1.0, n)
    Z_4 = np.zeros((n, n))
    for i, e2 in enumerate(e_vals):
        for j, e1 in enumerate(e_vals):
            Z_4[i, j], _, _ = simulate_kinetics(e1, e2, ratio=4.0, conv_target=0.99)

    E1, E2 = np.meshgrid(e_vals, e_vals)

    # 离散面片绘制（使用均值 z 着色，无光照畸变，还原 Nature 锐利分格效果）
    norm = Normalize(vmin=0.0, vmax=1.0)
    surf = ax.plot_surface(
        E1, E2, Z_4,
        cmap=SURF_CMAP,
        norm=norm,
        rstride=1,
        cstride=1,
        shade=False,
        antialiased=True,
        edgecolor="#FFFFFF",
        linewidth=0.12,
        zorder=2,
    )

    # 在前左侧面 e1 = 0 上绘制 5 条不同 k_hetero:k_homo 的截面曲线
    e_fine = np.linspace(0.0, 1.0, 50)
    ratios = [4.0, 2.0, 1.0, 0.5, 0.25]
    r_labels = ["4:1", "2:1", "1:1", "1:2", "1:4"]
    z_curves = {}
    for r, lab in zip(ratios, r_labels):
        zc = np.array([simulate_kinetics(0.0, ev, ratio=r, conv_target=0.99)[0] for ev in e_fine])
        z_curves[lab] = zc

    # 填充 4:1 到 1:4 之间的柔和截面带，增加立体层次感
    verts_band = []
    for k in range(len(e_fine)):
        verts_band.append((0.0, e_fine[k], z_curves["4:1"][k]))
    for k in range(len(e_fine) - 1, -1, -1):
        verts_band.append((0.0, e_fine[k], z_curves["1:4"][k]))
    band_col = "#F6F0D8" if not _CMAP_ENV else "#D9ECE2"
    poly = Poly3DCollection([verts_band], facecolor=band_col, edgecolor="none", alpha=0.65, zorder=3)
    ax.add_collection3d(poly)

    for lab in r_labels:
        ax.plot(np.zeros_like(e_fine), e_fine, z_curves[lab], color="#1A1A1A", lw=0.9, zorder=4)

    # 透明背景墙 + 浅灰立体立方框
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor("#CCCCCC")
    ax.yaxis.pane.set_edgecolor("#CCCCCC")
    ax.zaxis.pane.set_edgecolor("#CCCCCC")
    ax.grid(True, color="#D8D8D8", linewidth=0.45)
    ax.xaxis._axinfo["grid"]["color"] = (0.82, 0.82, 0.82, 1.0)
    ax.yaxis._axinfo["grid"]["color"] = (0.82, 0.82, 0.82, 1.0)
    ax.zaxis._axinfo["grid"]["color"] = (0.82, 0.82, 0.82, 1.0)
    ax.xaxis._axinfo["grid"]["linewidth"] = 0.5
    ax.yaxis._axinfo["grid"]["linewidth"] = 0.5
    ax.zaxis._axinfo["grid"]["linewidth"] = 0.5

    # 外框棱线（保证立方体边界利落）
    frame_kw = dict(color="#777777", lw=0.75, zorder=1)
    for z in (0.0, 1.0):
        ax.plot([0, 1], [0, 0], [z, z], **frame_kw)
        ax.plot([0, 1], [1, 1], [z, z], **frame_kw)
        ax.plot([0, 0], [0, 1], [z, z], **frame_kw)
        ax.plot([1, 1], [0, 1], [z, z], **frame_kw)
    for xi in (0.0, 1.0):
        for yi in (0.0, 1.0):
            ax.plot([xi, xi], [yi, yi], [0, 1], **frame_kw)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_zlim(0.0, 1.0)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_zticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=6.6)
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=6.6)
    ax.set_zticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=6.6)
    ax.set_xlabel(r"$\mathrm{e.e.}_1$", fontsize=8.4, labelpad=-2)
    ax.set_ylabel(r"$\mathrm{e.e.}_2$", fontsize=8.4, labelpad=-2)
    ax.set_zlabel(r"同型产物 $\mathrm{e.e.}_{3,\mathrm{homo}}$", fontsize=8.0, labelpad=2)
    ax.tick_params(axis="x", pad=-3)
    ax.tick_params(axis="y", pad=-3)
    ax.tick_params(axis="z", pad=1)

    # 关键视角: (0,0,0) 在正前下尖端，e1 向右上，e2 向左上，z 轴垂直居左
    ax.view_init(elev=28, azim=-135)
    ax.set_box_aspect((1.0, 1.0, 1.0))

    # 2D 屏幕叠加注释（指向 e1=0 截面上的 5 条曲线，清晰绝不重叠）
    # 用 fig/axes 投影计算准确 3D->2D 位置更稳健
    return surf, z_curves, e_fine


def annotate_3d_ratios(fig, ax3d, z_curves, e_fine):
    from mpl_toolkits.mplot3d import proj3d
    fig.canvas.draw()
    pos_3d = ax3d.get_position()

    # 创建一个覆盖 3D ax 的透明 2D overlay 用于锐利矢量箭头与标注
    ov = fig.add_axes(pos_3d, frameon=False, zorder=10)
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.axis("off")

    def to_ov(x, y, z):
        x2, y2, _ = proj3d.proj_transform(x, y, z, ax3d.get_proj())
        disp = ax3d.transData.transform((x2, y2))
        return ov.transData.inverted().transform(disp)

    # 文本与箭头彻底分离，置于左侧纯白留白区（绝无重叠、箭头水平锐利）
    targets = [
        ("4:1", 0.56, 0.165, 0.590),
        ("2:1", 0.58, 0.165, 0.525),
        ("1:1", 0.60, 0.165, 0.460),
        ("1:2", 0.62, 0.165, 0.395),
        ("1:4", 0.64, 0.165, 0.330),
    ]
    for lab, e2_pt, lx, ly in targets:
        z_pt = float(np.interp(e2_pt, e_fine, z_curves[lab]))
        tx, ty = to_ov(0.0, e2_pt, z_pt)
        ov.text(lx, ly, lab, fontsize=7.0, ha="right", va="center", color="#111111")
        ov.annotate(
            "",
            xy=(tx, ty),
            xytext=(lx + 0.012, ly),
            arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#111111", lw=0.75),
        )
    # 总标签 k_hetero : k_homo
    ov.text(0.185, 0.258, r"$k_{\mathrm{hetero}}{:}k_{\mathrm{homo}}$",
            fontsize=7.2, ha="center", va="center")


def draw_panel_c_right(ax_top, ax_bot):
    ratios = [4.0, 2.0, 1.0, 0.5, 0.25]
    r_labels = ["4:1", "2:1", "1:1", "1:2", "1:4"]
    e_grid = np.linspace(0.0, 1.0, 60)

    # 上图: e.e.1 = e.e.2
    for r, lab, col in zip(ratios, r_labels, CURVE_COLORS):
        y = np.array([simulate_kinetics(ev, ev, ratio=r, conv_target=0.99)[0] for ev in e_grid])
        ax_top.plot(e_grid, y, color=col, lw=1.25, label=lab)
    ax_top.plot([0, 1], [0, 1], ls=":", color="#888888", lw=0.9)
    ax_top.set_xlim(0.0, 1.0)
    ax_top.set_ylim(0.0, 1.02)
    ax_top.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_top.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_top.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.0)
    ax_top.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.0)
    ax_top.set_xlabel(r"$\mathrm{e.e.}_1$ 与 $\mathrm{e.e.}_2$", fontsize=8.0, labelpad=2)
    ax_top.set_ylabel(r"同型产物 $\mathrm{e.e.}_{3,\mathrm{homo}}$", fontsize=7.8, labelpad=3)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.text(0.06, 0.90, "协同放大", fontsize=7.4, ha="left", va="center")
    ax_top.annotate("", xy=(0.24, 0.77), xytext=(0.43, 0.56),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=0.9))
    ax_top.text(0.28, 0.14, "线性", fontsize=7.2, ha="left", va="center")
    ax_top.legend(
        title=r"$k_{\mathrm{hetero}}{:}k_{\mathrm{homo}}$",
        loc="center left",
        bbox_to_anchor=(1.01, 0.66),
        frameon=False,
        fontsize=6.9,
        title_fontsize=7.2,
        handlelength=1.1,
        labelspacing=0.35,
    )

    # 下图: e.e.1 = 0
    for r, lab, col in zip(ratios, r_labels, CURVE_COLORS):
        y = np.array([simulate_kinetics(0.0, ev, ratio=r, conv_target=0.99)[0] for ev in e_grid])
        ax_bot.plot(e_grid, y, color=col, lw=1.25, label=lab)
    ax_bot.set_xlim(0.0, 1.0)
    ax_bot.set_ylim(0.0, 1.02)
    ax_bot.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_bot.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_bot.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.0)
    ax_bot.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.0)
    ax_bot.set_xlabel(r"$\mathrm{e.e.}_2$", fontsize=8.0, labelpad=2)
    ax_bot.set_ylabel(r"同型产物 $\mathrm{e.e.}_{3,\mathrm{homo}}$", fontsize=7.8, labelpad=3)
    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.text(0.06, 0.90, r"$\mathrm{e.e.}_1 = 0$", fontsize=7.6, ha="left", va="center")
    ax_bot.text(0.07, 0.66, "协同放大", fontsize=7.2, ha="left", va="center")
    ax_bot.annotate("", xy=(0.28, 0.61), xytext=(0.39, 0.47),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=0.9))
    ax_bot.annotate("", xy=(0.45, 0.27), xytext=(0.39, 0.41),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=0.9))
    ax_bot.text(0.49, 0.22, "衰减", fontsize=7.2, ha="left", va="center")
    ax_bot.legend(
        title="$k_{\\mathrm{hetero}}{:}k_{\\mathrm{homo}}$",
        loc="center left",
        bbox_to_anchor=(1.01, 0.66),
        frameon=False,
        fontsize=6.9,
        title_fontsize=7.0,
        handlelength=1.1,
        labelspacing=0.35,
    )


# ---------------------------------------------------------------------------
# Panel d: 下方双动力学验证图
# ---------------------------------------------------------------------------
def draw_panel_d(ax_l, ax_r):
    # 左图: 同型产物终态 e.e. vs 初始 e.e.i (ratio = 2.0 对应 d.r. ≈ 2.0:1)
    e_grid = np.linspace(0.0, 1.0, 80)
    y_model = np.array([simulate_kinetics(ev, ev, ratio=2.0, conv_target=0.90)[0] for ev in e_grid])
    y_eq1 = (2.0 * e_grid) / (1.0 + e_grid ** 2)

    ax_l.plot(e_grid, y_model, color=COL_PROD, lw=1.2, label="模型预测", zorder=2)
    ax_l.plot(e_grid, y_eq1, color=COL_EQ1, lw=1.0, ls=(0, (6, 3)), label="公式 (1)", zorder=1)
    ax_l.plot([0, 1], [0, 1], color=COL_LINEAR, lw=0.85, ls=(0, (3, 2.5)), label="线性", zorder=1)

    exp_x = np.array([0.2, 0.4, 0.5, 0.6, 0.8])
    exp_y = np.array([0.555, 0.805, 0.892, 0.922, 0.962])
    # 非高亮点
    mask_other = exp_x != 0.5
    ax_l.scatter(exp_x[mask_other], exp_y[mask_other], s=42, facecolors=COL_PROD_FILL,
                 edgecolors=COL_PROD, linewidths=0.85, alpha=0.85, zorder=3)
    # 0.5 重点实心红点
    ax_l.scatter([0.5], [0.892], s=46, facecolors=COL_HIGHLIGHT,
                 edgecolors="#111111", linewidths=1.0, zorder=4)
    ax_l.annotate(
        r"$\mathrm{e.e.}_{\mathrm{i},1} = 0.5$" + "\n" + r"$\mathrm{e.e.}_{\mathrm{i},2} = 0.5$" + "\n" + r"$\mathrm{e.e.}_{\mathrm{f},3} = 0.9$",
        xy=(0.5, 0.905),
        xytext=(0.15, 0.90),
        fontsize=7.6,
        ha="left",
        va="center",
        linespacing=1.45,
        arrowprops=dict(arrowstyle="-", color="#111111", lw=0.9),
    )

    ax_l.set_xlim(0.0, 1.02)
    ax_l.set_ylim(0.0, 1.02)
    ax_l.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_l.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_l.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.2)
    ax_l.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.2)
    ax_l.set_xlabel(r"前体 1 与配体 2 初始 $\mathrm{e.e.}_{\mathrm{i}}$", fontsize=8.0, labelpad=4)
    ax_l.set_ylabel(r"同型产物 3 $\mathrm{e.e.}_{\mathrm{f},3}$", fontsize=8.0, labelpad=4)
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)

    leg_handles = [
        Line2D([0], [0], marker="o", color="w", label="实验数据",
               markerfacecolor="#FFFFFF", markeredgecolor=COL_PROD, markeredgewidth=1.3, markersize=6.0),
        Line2D([0], [0], color=COL_PROD, lw=1.2, label="模型预测"),
        Line2D([0], [0], color=COL_EQ1, lw=1.0, ls=(0, (6, 3)), label="公式 (1)"),
        Line2D([0], [0], color=COL_LINEAR, lw=0.85, ls=(0, (3, 2.5)), label="线性"),
    ]
    ax_l.legend(handles=leg_handles, loc="lower right", frameon=False, fontsize=7.3,
                handlelength=1.6, labelspacing=0.35, bbox_to_anchor=(0.98, 0.02))

    # 右图: e.e. 随反应转化率演化 (e1_0=0.5, e2_0=0.5, ratio=2.0)
    conv, e3_t, e1_t, e2_t = simulate_kinetics(0.5, 0.5, ratio=2.0, conv_target=0.96, return_traj=True)
    ax_r.plot(conv, e3_t, color=COL_PROD, lw=1.2, zorder=2)
    ax_r.plot(conv, e1_t, color="#1A1A1A", lw=1.1, zorder=2)

    c_exp = np.array([0.30, 0.60, 0.90])
    e3_exp = np.array([0.822, 0.845, 0.892])
    e2_exp = np.array([0.573, 0.652, 0.822])
    e1_exp = np.array([0.550, 0.635, 0.742])

    ax_r.scatter([0.0], [0.512], s=42, facecolors=COL_SUB1, edgecolors="#111111", linewidths=0.85, zorder=3)
    ax_r.scatter(c_exp[:2], e3_exp[:2], s=42, facecolors=COL_PROD_FILL, edgecolors=COL_PROD, linewidths=0.85, zorder=3)
    ax_r.scatter([0.90], [0.892], s=46, facecolors=COL_HIGHLIGHT, edgecolors="#111111", linewidths=1.0, zorder=4)
    ax_r.scatter(c_exp, e2_exp, s=42, facecolors=COL_SUB2, edgecolors="#111111", linewidths=0.85, zorder=3)
    ax_r.scatter(c_exp, e1_exp, s=42, facecolors=COL_SUB1, edgecolors="#111111", linewidths=0.85, zorder=3)

    ax_r.text(0.04, 0.91, r"$\mathrm{e.e.}_{\mathrm{i},1} = 0.5$" + "\n" + r"$\mathrm{e.e.}_{\mathrm{i},2} = 0.5$",
              fontsize=7.6, ha="left", va="center", linespacing=1.45)
    ax_r.annotate(
        r"$\mathrm{e.e.}_{\mathrm{f},3} = 0.9$",
        xy=(0.90, 0.905),
        xytext=(0.73, 0.935),
        fontsize=7.6,
        ha="right",
        va="center",
        arrowprops=dict(arrowstyle="-", color="#111111", lw=0.9),
    )
    ax_r.text(0.30, 0.76, "产物 3", fontsize=7.4, ha="left", va="center")
    ax_r.text(0.18, 0.58, "底物 2", fontsize=7.4, ha="center", va="center")
    ax_r.text(0.42, 0.535, "底物 1", fontsize=7.4, ha="center", va="center")

    ax_r.set_xlim(0.0, 1.01)
    ax_r.set_ylim(0.50, 1.00)
    ax_r.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_r.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax_r.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.2)
    ax_r.set_yticklabels(["0.5", "0.6", "0.7", "0.8", "0.9", "1.0"], fontsize=7.2)
    ax_r.set_xlabel("反应转化率", fontsize=8.0, labelpad=4)
    ax_r.set_ylabel("组分 1、2 与 3 的 e.e.", fontsize=8.0, labelpad=4)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)

    leg_r = [
        Line2D([0], [0], marker="o", color="w", label="实验数据",
               markerfacecolor="#D0D4D8", markeredgecolor="#111111", markeredgewidth=0.85, markersize=5.8),
        Line2D([0], [0], color="#1A1A1A", lw=1.1, label="模型预测"),
    ]
    ax_r.legend(handles=leg_r, loc="lower right", frameon=False, fontsize=7.3,
                handlelength=1.4, labelspacing=0.35, bbox_to_anchor=(0.98, 0.02))


# ---------------------------------------------------------------------------
# 主构建流程
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    # 参考原图宽高比: 1938 / 2168 = 0.894
    fig = plt.figure(figsize=(9.0, 10.07), facecolor="#FFFFFF")

    # 精确面板布局 [left, bottom, width, height]
    ax_a = fig.add_axes([0.02, 0.875, 0.96, 0.115])
    ax_bt = fig.add_axes([0.02, 0.680, 0.46, 0.165])
    ax_bb = fig.add_axes([0.555, 0.665, 0.415, 0.185])
    ax_ct = fig.add_axes([0.02, 0.255, 0.195, 0.340])
    ax_c3 = fig.add_axes([0.238, 0.242, 0.422, 0.382], projection="3d")
    ax_cr1 = fig.add_axes([0.718, 0.445, 0.205, 0.155])
    ax_cr2 = fig.add_axes([0.718, 0.250, 0.205, 0.155])
    ax_dl = fig.add_axes([0.085, 0.055, 0.365, 0.155])
    ax_dr = fig.add_axes([0.545, 0.055, 0.365, 0.155])

    draw_panel_a(ax_a)
    draw_panel_b_table(ax_bt)
    draw_panel_b_bars(ax_bb)
    draw_panel_c_text(ax_ct)
    _, z_curves, e_fine = draw_panel_c_3d(ax_c3)
    draw_panel_c_right(ax_cr1, ax_cr2)
    draw_panel_d(ax_dl, ax_dr)

    # 面板角标 a, b, c, d
    fig.text(0.012, 0.978, "a", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.012, 0.855, "b", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.012, 0.618, "c", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.012, 0.232, "d", fontsize=12.5, fontweight="bold", ha="left", va="top")

    # 3D 截面曲线叠加注释
    annotate_3d_ratios(fig, ax_c3, z_curves, e_fine)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
