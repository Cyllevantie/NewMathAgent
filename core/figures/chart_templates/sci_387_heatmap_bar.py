# -*- coding: utf-8 -*-
"""1:1 replication of d00387: Timeline, bidirectional bar chart, and clustered pathway heatmap."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(hex_color, amount=0.45):
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - amount) + np.array([1.0, 1.0, 1.0]) * amount
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            base = list(pal)
            while len(pal) < 8:
                pal.append(_blend_with_white(base[len(pal) % len(base)], 0.25))
        c_ctrl = pal[1]
        c_treat = pal[0]
        c_trigger = pal[2]
        c_sample = pal[3]
        sub_colors = [pal[i % len(pal)] for i in range(8)]
    else:
        c_ctrl = "#243591"
        c_treat = "#E6261E"
        c_trigger = "#19804A"
        c_sample = "#7D7BBF"
        sub_colors = [
            "#FF8B00",  # 特征呈现与映射
            "#FF4500",  # 应激响应 / 感知 / 趋化
            "#8C0001",  # 阻断感应 / 稳态防御
            "#FFD801",  # 主簇节点单元
            "#B8860B",  # 激活态中继节点
            "#8A2AE3",  # 能量代谢与输运
            "#ADD9E6",  # 周期演进与扩增
            "#26408B",  # 协同效应单元
        ]

    colors = {
        "ctrl_up": "#11248C" if not has_pal else c_ctrl,
        "treat_up": "#E6261E" if not has_pal else c_treat,
        "ctrl_dn": "#7A84C1" if not has_pal else _blend_with_white(c_ctrl, 0.42),
        "treat_dn": "#EE918C" if not has_pal else _blend_with_white(c_treat, 0.42),
        "strip_ctrl": "#3B4994" if not has_pal else c_ctrl,
        "strip_treat": "#EB0300" if not has_pal else c_treat,
        "trigger": c_trigger,
        "sample": c_sample,
        "sub_colors": sub_colors,
        "na_gray": "#E9E9EA",
        "capsule_bg": "#EFEFF1",
    }

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    elif has_pal:
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "pal_div", [c_ctrl, "#F2F2F4", c_treat], N=256
        )
    else:
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_nes",
            [
                (0.00, "#259157"),
                (0.25, "#74AD89"),
                (0.50, "#EBECEE"),
                (0.75, "#D28FA3"),
                (1.00, "#B03060"),
            ],
            N=256,
        )
    return colors, hm_cmap


def _draw_unit_icon(ax, x, y, color, scale=1.0):
    """Draw a compact geometric node/agent glyph (desensitized cohort icon)."""
    head = mpatches.Circle((x, y + 0.019 * scale), 0.0085 * scale, fc=color, ec="none", zorder=5)
    body = FancyBboxPatch(
        (x - 0.008 * scale, y - 0.008 * scale),
        0.016 * scale,
        0.020 * scale,
        boxstyle=f"round,pad=0.001,rounding_size={0.004 * scale}",
        fc=color,
        ec="none",
        zorder=5,
    )
    leg_l = Rectangle((x - 0.006 * scale, y - 0.022 * scale), 0.0046 * scale, 0.015 * scale, fc=color, ec="none", zorder=5)
    leg_r = Rectangle((x + 0.0014 * scale, y - 0.022 * scale), 0.0046 * scale, 0.015 * scale, fc=color, ec="none", zorder=5)
    for p in (head, body, leg_l, leg_r):
        ax.add_patch(p)


def _draw_trigger_icon(ax, tip_x, tip_y, color):
    """Draw a sleek angled pulse-injector icon pointing down-left toward timeline."""
    # Direction vector pointing up-right from tip
    ang = np.deg2rad(52)
    ux, uy = np.cos(ang), np.sin(ang)
    nx, ny = -uy, ux

    def pt(s, n):
        return (tip_x + s * ux + n * nx, tip_y + s * uy + n * ny)

    # Tip pointer line
    ax.plot([tip_x, pt(0.08, 0)[0]], [tip_y, pt(0.08, 0)[1]], color=color, lw=1.4, zorder=6)
    # Barrel body
    barrel = Polygon(
        [pt(0.08, -0.022), pt(0.08, 0.022), pt(0.24, 0.022), pt(0.24, -0.022)],
        closed=True,
        fc=_blend_with_white(color, 0.55),
        ec=color,
        lw=1.1,
        zorder=6,
    )
    ax.add_patch(barrel)
    # Filled portion
    fill_b = Polygon(
        [pt(0.08, -0.020), pt(0.08, 0.020), pt(0.19, 0.020), pt(0.19, -0.020)],
        closed=True,
        fc=color,
        ec="none",
        zorder=6,
    )
    ax.add_patch(fill_b)
    # Collar
    ax.plot([pt(0.24, -0.040)[0], pt(0.24, 0.040)[0]], [pt(0.24, -0.040)[1], pt(0.24, 0.040)[1]], color=color, lw=1.8, zorder=7)
    # Plunger shaft & cap
    ax.plot([pt(0.24, 0)[0], pt(0.32, 0)[0]], [pt(0.24, 0)[1], pt(0.32, 0)[1]], color=color, lw=1.4, zorder=6)
    ax.plot([pt(0.32, -0.028)[0], pt(0.32, 0.028)[0]], [pt(0.32, -0.028)[1], pt(0.32, 0.028)[1]], color=color, lw=2.0, zorder=7)


def _panel_a_timeline(ax, colors):
    ax.set_xlim(-2.68, 8.75)
    ax.set_ylim(-0.62, 0.86)
    ax.axis("off")

    # Non-linear schematic time positions for clarity (1:1 spacing with reference)
    day_pos = {
        -10: 0.00,
        -3: 0.82,
        -2: 1.24,
        -1: 1.66,
        0: 2.08,
        1: 2.50,
        3: 3.04,
        7: 3.74,
        14: 4.52,
        28: 5.56,
        29: 6.08,
        35: 6.82,
        56: 7.78,
    }
    week_ticks = [(-1.5, 0.00), (0, 2.08), (1, 3.74), (2, 4.52), (4, 5.56), (5, 6.82), (8, 7.78)]

    # Cohort icon rows on the left
    y_treat = 0.285
    y_ctrl = 0.045
    ax.text(-2.62, y_treat, "9 干预组", fontsize=8.1, color=colors["strip_treat"], va="center", ha="left", fontweight="bold")
    ax.text(-2.62, y_ctrl, "9 对照组", fontsize=8.1, color=colors["strip_ctrl"], va="center", ha="left", fontweight="bold")
    for i in range(9):
        ix = -1.52 + i * 0.125
        _draw_unit_icon(ax, ix, y_treat, colors["strip_treat"], scale=2.05)
        _draw_unit_icon(ax, ix, y_ctrl, colors["strip_ctrl"], scale=2.05)

    # Timeline main arrow
    y_line = 0.16
    ax.annotate(
        "",
        xy=(8.35, y_line),
        xytext=(-0.22, y_line),
        arrowprops=dict(arrowstyle="-|>", color="#1F1F1F", lw=1.4, mutation_scale=11),
        zorder=2,
    )

    # Day ticks & labels below timeline
    for d, x in day_pos.items():
        ax.plot([x, x], [y_line - 0.045, y_line + 0.045], color="#1F1F1F", lw=1.2, zorder=3)
        lbl = str(d)
        ax.text(x, y_line - 0.115, lbl, fontsize=6.8, color="#262626", ha="center", va="top")
    ax.text(8.18, y_line - 0.115, "天", fontsize=7.0, color="#262626", ha="left", va="top")

    # Week labels above timeline
    for w, x in week_ticks:
        lbl = f"{w:g}"
        ax.text(x, y_line + 0.16, lbl, fontsize=7.0, color="#262626", ha="center", va="bottom")
    ax.text(8.18, y_line + 0.16, "周", fontsize=7.0, color="#262626", ha="left", va="bottom")

    # Red intervention bar ("干预窗") spanning day -3 to 0.5
    bar_x0 = day_pos[-3] - 0.05
    bar_x1 = day_pos[0] + 0.30
    ax.add_patch(
        Rectangle((bar_x0, y_line - 0.032), bar_x1 - bar_x0, 0.095, fc=colors["strip_treat"], ec="none", zorder=4)
    )
    ax.text(bar_x0 + 0.42, y_line + 0.105, "干预窗", fontsize=7.6, color=colors["strip_treat"], ha="center", va="bottom", fontweight="bold")

    # Green trigger markers at day 0 and day 28
    for d_trig, label in [(0, "阶段Ⅰ\n触发"), (28, "阶段Ⅱ\n触发")]:
        tx = day_pos[d_trig]
        ax.add_patch(
            Rectangle((tx - 0.11, y_line - 0.068), 0.22, 0.136, fc=colors["trigger"], ec="none", zorder=5)
        )
        _draw_trigger_icon(ax, tx + 0.02, y_line + 0.12, colors["trigger"])
        ax.text(tx + 0.58, y_line + 0.40, label, fontsize=7.2, color=colors["trigger"], ha="left", va="center", linespacing=1.20, fontweight="bold")

    # Bottom sampling track
    y_samp = -0.34
    sample_days = [-10, 0, 1, 3, 7, 14, 28, 29, 35, 56]
    xs_samp = [day_pos[d] for d in sample_days]
    ax.text(-2.62, y_samp, "时序状态采样", fontsize=7.9, color="#222222", ha="left", va="center")
    ax.plot([xs_samp[0], xs_samp[-1]], [y_samp, y_samp], color="#1F1F1F", lw=1.4, zorder=2)
    ax.scatter(xs_samp, [y_samp] * len(xs_samp), s=48, facecolor=colors["sample"], edgecolor="#1A1A1A", linewidth=1.0, zorder=4)


def _panel_b_bars(ax, colors):
    days = ["D0", "D1", "D3", "D7", "D14", "D28", "D29", "D35", "D56"]
    ctrl_up = [30, 307, 23, 178, 548, 15, 62, 42, 30]
    treat_up = [45, 261, 22, 88, 485, 31, 52, 32, 11]
    ctrl_dn = [23, 178, 45, 93, 650, 17, 33, 78, 42]
    treat_dn = [15, 155, 40, 20, 460, 18, 35, 29, 24]

    n = len(days)
    x = np.arange(n, dtype=float)
    bw = 0.39

    # Background rounded gray capsule pillars
    for xi in x:
        cap = FancyBboxPatch(
            (xi - 0.44, -710),
            0.88,
            1350,
            boxstyle="round,pad=0.0,rounding_size=0.22",
            fc=colors["capsule_bg"],
            ec="none",
            zorder=0,
        )
        ax.add_patch(cap)

    # White horizontal grid lines across capsules
    for gy in [-600, -400, -200, 0, 200, 400, 600]:
        ax.axhline(gy, color="#FFFFFF", lw=1.0, zorder=1)

    # Bars (left = ctrl blue, right = treat red)
    ax.bar(x - bw / 2 - 0.008, ctrl_up, width=bw, color=colors["ctrl_up"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="对照组上调")
    ax.bar(x + bw / 2 + 0.008, treat_up, width=bw, color=colors["treat_up"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="干预组上调")
    ax.bar(x - bw / 2 - 0.008, [-v for v in ctrl_dn], width=bw, color=colors["ctrl_dn"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="对照组下调")
    ax.bar(x + bw / 2 + 0.008, [-v for v in treat_dn], width=bw, color=colors["treat_dn"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="干预组下调")

    # Crisp zero line segment inside each capsule
    for xi in x:
        ax.plot([xi - 0.41, xi + 0.41], [0, 0], color="#2B2B2B", lw=0.75, zorder=4)

    # Value labels with generous padding to avoid overlap
    for i in range(n):
        ax.text(x[i] - bw / 2 - 0.012, ctrl_up[i] + 18, str(ctrl_up[i]), ha="center", va="bottom", fontsize=6.1, color="#1F1F1F", zorder=5)
        ax.text(x[i] + bw / 2 + 0.012, treat_up[i] + 18, str(treat_up[i]), ha="center", va="bottom", fontsize=6.1, color="#1F1F1F", zorder=5)
        ax.text(x[i] - bw / 2 - 0.012, -ctrl_dn[i] - 20, str(ctrl_dn[i]), ha="center", va="top", fontsize=6.1, color="#1F1F1F", zorder=5)
        ax.text(x[i] + bw / 2 + 0.012, -treat_dn[i] - 20, str(treat_dn[i]), ha="center", va="top", fontsize=6.1, color="#1F1F1F", zorder=5)

    # Day headers above capsules
    for i, d in enumerate(days):
        ax.text(x[i], 680, d, ha="center", va="bottom", fontsize=7.6, color="#222222")

    ax.set_xlim(-0.62, n - 0.38)
    ax.set_ylim(-750, 720)
    ax.set_yticks([-600, -400, -200, 0, 200, 400, 600])
    ax.set_yticklabels(["-600", "-400", "-200", "0", "200", "400", "600"], fontsize=7.2, color="#262626")
    ax.set_xticks([])
    ax.set_ylabel("显著响应指标数", fontsize=9.2, color="#1A1A1A", labelpad=5)
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["left"].set_linewidth(0.9)
    ax.tick_params(axis="y", length=3.5, width=0.85, color="#333333", pad=3)

    # Split legend matching reference: up pair above, down pair below
    h_tu = mpatches.Patch(fc=colors["treat_up"], ec="none", label="干预组上调")
    h_cu = mpatches.Patch(fc=colors["ctrl_up"], ec="none", label="对照组上调")
    h_td = mpatches.Patch(fc=colors["treat_dn"], ec="none", label="干预组下调")
    h_cd = mpatches.Patch(fc=colors["ctrl_dn"], ec="none", label="对照组下调")
    leg1 = ax.legend(
        handles=[h_tu, h_cu],
        loc="upper left",
        bbox_to_anchor=(1.01, 0.78),
        frameon=False,
        fontsize=6.5,
        handlelength=1.1,
        handleheight=0.75,
        handletextpad=0.45,
        labelspacing=0.35,
    )
    ax.add_artist(leg1)
    ax.legend(
        handles=[h_td, h_cd],
        loc="upper left",
        bbox_to_anchor=(1.01, 0.42),
        frameon=False,
        fontsize=6.5,
        handlelength=1.1,
        handleheight=0.75,
        handletextpad=0.45,
        labelspacing=0.35,
    )


def _get_heatmap_data():
    # 8 subgroups totaling 49 rows (desensitized functional module labels)
    subgroups = [
        ("特征呈现与映射", 2),
        ("应激响应/感知/趋化", 6),
        ("阻断感应/稳态防御", 6),
        ("主簇节点单元", 6),
        ("激活态中继节点", 6),
        ("能量代谢与输运", 4),
        ("周期演进与扩增", 11),
        ("协同效应单元", 8),
    ]

    row_labels = [
        # Group 0: 特征呈现与映射 (2)
        "特征呈现富集簇 (II) (M95.0)",
        "特征呈现富集簇 (III) (M95.1)",
        # Group 1: 应激响应/感知/趋化 (6)
        "中继节点表层特征 (S5)",
        "核心感知簇 A-B (M146)",
        "级联感知与应激信号 (M16)",
        "趋化聚合模块簇 (II) (M27.1)",
        "系统扰动应激响应 (M33)",
        "静息中继表层特征 (S10)",
        # Group 2: 阻断感应/稳态防御 (6)
        "模式识别传导信号 (M68)",
        "防御反馈调节特征 (M75)",
        "固有稳态阻断响应 (M150)",
        "I型传导调控响应 (M127)",
        "扰动感应与调控网络 (I) (M111.0)",
        "扰动感应与调控网络 (II) (M111.1)",
        # Group 3: 主簇节点单元 (6)
        "复合受体协同网络 (M23)",
        "富集主簇单元 (I) (M4.15)",
        "富集主簇单元 (II) (M11.0)",
        "富集主簇单元 (III) (M73)",
        "富集主簇单元 (IV) (M118.0)",
        "主簇单元表层特征 (S4)",
        # Group 4: 激活态中继节点 (6)
        "激活态中继节点 (M67)",
        "耦合簇趋化与响应因子 (M86.0)",
        "富集激活中继节点 (I) (M119)",
        "富集激活中继节点 (II) (M165)",
        "富集激活中继/主簇 (M64)",
        "应激传感与信号簇 (M53)",
        # Group 5: 能量代谢与输运 (4)
        "核心能量输运链 A (M216)",
        "核心能量输运链 B (M219)",
        "核心能量输运链 C (M231)",
        "核心能量输运链 D (M238)",
        # Group 6: 周期演进与扩增 (11)
        "上游调控因子网络 R8 (M8)",
        "驱动态分裂调控 (M15)",
        "周期演进阶段 (I) (M4.1)",
        "周期演进阶段 (II) (M4.10)",
        "周期演进阶段 (III) (M103)",
        "单元倍增 (激活态 C4) (M46)",
        "激活态 C4 单元倍增 (M4.6)",
        "常规周期演进 (M4.7)",
        "周期演进-序列复制 (M4.4)",
        "激活态周期演进 (M4.5)",
        "常规单元分裂 (M6)",
        # Group 7: 协同效应单元 (8)
        "效应单元激活 (I) (M7.1)",
        "效应单元激活 (II) (M7.3)",
        "IKT/PK 路径分化调控 (M18)",
        "效应单元表层特征 (S0)",
        "表层特征与激活态 (M36)",
        "富集效应单元 (I) (M7.0)",
        "富集效应单元 (II) (M223)",
        "效应单元信号传导 (I) (M35.0)",
    ]

    # Exact 49x16 NES matrix extracted from reference image (0 = non-significant gray cell)
    matrix = np.array(
        [
            [0.0, 1.9, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0, -2.5, 1.8, 0.0, 0.0],
            [0.0, 1.9, 0.0, 0.0, 0.0, 0.0, 0.0, 1.9, 0.0, 0.0, 0.0, 0.0, -2.6, 1.7, 0.0, 0.0],
            [0.0, 1.8, 0.0, 0.0, -2.0, 0.0, 0.0, 1.6, -2.6, 0.0, 1.9, 1.6, 0.0, 0.0, 2.2, 0.0],
            [2.2, 2.2, 0.0, 2.0, 0.0, 0.0, 0.0, 2.1, 0.0, 0.0, 0.0, 0.0, -2.9, 1.9, 0.0, -2.4],
            [0.0, 2.6, 0.0, 2.9, -2.9, 2.3, 2.2, 2.8, -3.4, 0.0, 2.3, 2.2, 0.0, 1.9, 2.9, 0.0],
            [1.9, 2.1, 0.0, 0.0, 0.0, 0.0, 0.0, 1.7, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 2.1, 0.0, 2.2, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 1.8, 0.0, 2.1, -2.1, 0.0, 0.0, 1.7, -2.5, 0.0, 0.0, 1.6, 0.0, 1.9, 2.4, 0.0],
            [2.0, 2.3, -2.7, 0.0, -2.6, 0.0, 0.0, 1.9, -2.7, 0.0, 2.3, 2.1, 0.0, 0.0, 0.0, 0.0],
            [2.6, 2.8, -2.5, 0.0, -3.3, 0.0, 0.0, 2.2, -3.2, 0.0, 2.7, 2.6, 0.0, 0.0, 1.8, 0.0],
            [2.5, 2.6, -2.9, 0.0, -3.1, 0.0, 0.0, 2.1, -2.7, 0.0, 2.5, 2.4, 0.0, 0.0, 0.0, 0.0],
            [2.7, 2.7, -2.9, 0.0, -3.0, 0.0, 0.0, 2.1, -2.8, 0.0, 2.5, 2.5, 0.0, 0.0, 0.0, 0.0],
            [2.3, 2.6, -2.7, 0.0, -2.6, 0.0, 0.0, 2.4, -2.8, 0.0, 2.2, 1.9, 0.0, 0.0, 0.0, 0.0],
            [2.4, 2.6, -2.8, 0.0, -2.7, 0.0, 0.0, 2.0, -2.6, 0.0, 2.4, 2.1, 0.0, 0.0, 0.0, 0.0],
            [0.0, 2.1, -2.3, 2.0, -2.7, 0.0, 0.0, 2.0, -2.3, 0.0, 0.0, 0.0, 0.0, 1.9, 1.8, 0.0],
            [2.1, 2.1, 0.0, 2.1, 0.0, 0.0, 0.0, 1.9, 0.0, 0.0, 0.0, 1.9, 0.0, 1.9, 1.8, 0.0],
            [2.4, 3.5, -2.0, 3.7, -2.8, 2.1, 2.5, 3.5, -3.8, 1.6, 2.2, 2.6, 0.0, 2.9, 3.4, 1.5],
            [0.0, 1.9, 0.0, 1.8, 0.0, 0.0, 0.0, 2.2, -2.6, 0.0, 0.0, 1.8, 0.0, 2.0, 2.0, 0.0],
            [0.0, 2.2, 0.0, 2.4, -2.1, 0.0, 2.1, 2.6, -3.2, 0.0, 1.9, 1.7, 0.0, 2.0, 2.7, 0.0],
            [0.0, 2.6, 0.0, 3.2, -2.9, 1.7, 1.7, 2.8, -3.5, 0.0, 1.7, 2.5, 0.0, 2.4, 3.1, 1.8],
            [2.2, 2.4, -2.6, 0.0, -2.4, 0.0, 0.0, 2.2, -2.7, 0.0, 2.4, 2.3, 0.0, 0.0, 0.0, 0.0],
            [0.0, 2.0, -2.5, 0.0, 0.0, 0.0, 0.0, 1.8, -2.3, 0.0, 0.0, 0.0, 0.0, 1.7, 0.0, 0.0],
            [0.0, 2.2, -2.5, 0.0, 0.0, 0.0, 0.0, 2.1, -2.5, 0.0, 1.8, 1.8, 0.0, 1.7, 1.8, 0.0],
            [2.6, 2.9, -3.0, 0.0, -3.0, 0.0, 0.0, 2.8, -3.3, 0.0, 2.7, 2.7, 0.0, 0.0, 2.1, 0.0],
            [0.0, 2.3, -2.4, 1.8, -2.5, 0.0, 0.0, 2.2, -2.7, 0.0, 0.0, 1.7, 0.0, 2.0, 2.2, 0.0],
            [0.0, 2.1, 0.0, 1.9, 0.0, 0.0, 0.0, 2.0, -2.3, 0.0, 0.0, 0.0, 0.0, 1.7, 0.0, 0.0],
            [2.3, 1.8, 0.0, 0.0, 2.2, 0.0, 0.0, 0.0, 2.1, 0.0, 0.0, -2.3, 0.0, 0.0, -2.8, -2.7],
            [2.5, 1.7, 0.0, 0.0, 2.4, 0.0, 0.0, 0.0, 2.1, 0.0, 0.0, -2.6, -2.9, 0.0, -2.9, -3.1],
            [2.3, 1.8, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 1.9, 0.0, 0.0, 0.0, -2.3, 0.0, -2.7, -2.7],
            [2.6, 1.9, 1.8, 0.0, 2.5, 0.0, 0.0, 0.0, 2.2, 0.0, 0.0, 0.0, -2.8, 0.0, -2.9, -2.7],
            [0.0, 0.0, 0.0, 0.0, 0.0, 2.3, 0.0, 2.5, -2.1, 1.8, 0.0, 0.0, 2.3, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 1.8, 2.3, 0.0, 2.5, 0.0, 2.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [-2.2, 0.0, -2.0, 0.0, 2.4, 3.6, 0.0, 3.8, -2.9, 3.1, 0.0, -2.5, 3.2, -2.9, -2.2, -3.1],
            [0.0, 0.0, 0.0, 1.8, 1.9, 2.3, 0.0, 2.5, 0.0, 2.2, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 2.0, 2.5, 0.0, 2.7, 0.0, 2.0, 0.0, -2.1, 2.2, -2.2, -2.1, -2.3],
            [0.0, 0.0, 0.0, 0.0, 0.0, 2.6, 0.0, 2.8, -2.3, 2.1, 0.0, 0.0, 2.1, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0, 2.2, 0.0, 2.5, -2.6, 0.0, 0.0, 0.0, 2.3, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0, 2.9, 0.0, 2.7, -2.4, 2.2, 0.0, 0.0, 2.5, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 1.9, 2.5, 0.0, 2.5, 0.0, 2.2, 0.0, 0.0, 2.2, 0.0, -2.3, -2.2],
            [0.0, 0.0, 0.0, 0.0, 2.0, 2.3, 0.0, 2.5, -2.1, 2.0, 0.0, 0.0, 2.3, -2.2, -2.1, -2.3],
            [0.0, -2.6, 0.0, 0.0, 2.3, 2.4, 0.0, 2.9, -2.2, 2.2, 0.0, -2.3, 2.7, -2.4, 0.0, -2.5],
            [0.0, -2.3, 0.0, -2.3, 2.0, 0.0, -2.6, -2.7, 2.2, 0.0, 0.0, -2.7, 0.0, 0.0, -3.1, -2.3],
            [0.0, 0.0, 0.0, 0.0, 1.9, 0.0, -2.5, -2.1, 1.9, 0.0, 0.0, 0.0, 0.0, 0.0, -2.9, -2.2],
            [0.0, -2.3, 0.0, 0.0, 1.7, 0.0, 0.0, -2.3, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2.6, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -2.5, 1.8, 0.0, 0.0, 0.0, 0.0, 0.0, -2.8, 0.0],
            [0.0, 2.1, 0.0, 0.0, 0.0, 0.0, 0.0, 1.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, -1.9, 0.0, 0.0, 2.1, 0.0, -2.7, -2.8, 2.4, 0.0, -2.3, -2.9, 0.0, 0.0, -3.3, -2.3],
            [0.0, 0.0, 0.0, 0.0, 1.7, 0.0, 0.0, -2.3, 2.0, 0.0, 0.0, 0.0, 0.0, -2.5, -2.4, 0.0],
            [0.0, 0.0, -2.5, 0.0, 0.0, 0.0, 0.0, 0.0, -2.0, 0.0, 0.0, 0.0, 0.0, 2.1, 0.0, 0.0],
        ],
        dtype=float,
    )
    return subgroups, row_labels, matrix


def _panel_c_heatmap(ax, colors, hm_cmap):
    subgroups, row_labels, matrix = _get_heatmap_data()
    n_rows, n_cols = matrix.shape  # 49, 16
    days = ["D1", "D3", "D7", "D14", "D28", "D29", "D35", "D56"]

    # Column geometry: 8 pairs, wider white gap between pairs than inside a pair
    cell_w = 1.0
    gap_in = 0.06
    gap_pair = 0.24
    col_x = []
    cur_x = 0.0
    for p in range(8):
        col_x.append(cur_x)
        cur_x += cell_w + gap_in
        col_x.append(cur_x)
        cur_x += cell_w + (gap_pair if p < 7 else 0.0)
    total_w = cur_x

    # Row geometry (top-to-bottom): thin white gap inside subgroup, slightly wider gap between subgroups
    cell_h = 1.0
    row_gap_in = 0.07
    row_gap_grp = 0.22
    row_y = []
    sub_spans = []
    cur_y = 0.0
    r_idx = 0
    for g_idx, (_, cnt) in enumerate(subgroups):
        g_top = cur_y
        for k in range(cnt):
            row_y.append(cur_y)
            cur_y += cell_h + (row_gap_in if k < cnt - 1 else 0.0)
            r_idx += 1
        g_bot = cur_y
        sub_spans.append((g_idx, g_top, g_bot))
        if g_idx < len(subgroups) - 1:
            cur_y += row_gap_grp
    total_h = cur_y

    # Flip y so row 0 is at top
    norm = mcolors.Normalize(vmin=-4.0, vmax=4.0)
    for r in range(n_rows):
        y0 = total_h - row_y[r] - cell_h
        for c in range(n_cols):
            val = matrix[r, c]
            fc = colors["na_gray"] if val == 0.0 else hm_cmap(norm(val))
            ax.add_patch(Rectangle((col_x[c], y0), cell_w, cell_h, fc=fc, ec="none", zorder=2))
        ax.text(-0.82, y0 + cell_h / 2.0, row_labels[r], ha="right", va="center", fontsize=6.9, color="#1F1F1F")

    # Left subgroup color bars
    bar_x = -0.62
    bar_w = 0.38
    for g_idx, g_top, g_bot in sub_spans:
        y0 = total_h - g_bot
        h = g_bot - g_top
        ax.add_patch(Rectangle((bar_x, y0), bar_w, h, fc=colors["sub_colors"][g_idx], ec="none", zorder=3))

    # Top condition bar strip (blue=ctrl, red=treat)
    strip_y = total_h + 0.38
    strip_h = 0.65
    for p in range(8):
        ax.add_patch(Rectangle((col_x[2 * p], strip_y), cell_w, strip_h, fc=colors["strip_ctrl"], ec="none", zorder=3))
        ax.add_patch(Rectangle((col_x[2 * p + 1], strip_y), cell_w, strip_h, fc=colors["strip_treat"], ec="none", zorder=3))
        cx = 0.5 * (col_x[2 * p] + col_x[2 * p + 1] + cell_w)
        ax.text(cx, strip_y + strip_h + 0.55, days[p], ha="center", va="bottom", fontsize=8.0, color="#1A1A1A")

    # Phase bracket headers: Prime vs Day 0 (D1..D28) & Boost vs Day 28 (D29..D56)
    y_brk = strip_y + strip_h + 2.05
    p1_x0, p1_x1 = col_x[0], col_x[9] + cell_w
    p2_x0, p2_x1 = col_x[10], col_x[15] + cell_w
    ax.plot([p1_x0, p1_x1], [y_brk, y_brk], color="#1A1A1A", lw=1.25)
    ax.plot([p2_x0, p2_x1], [y_brk, y_brk], color="#1A1A1A", lw=1.25)
    ax.text(0.5 * (p1_x0 + p1_x1), y_brk + 0.48, "阶段Ⅰ对比第 0 天", ha="center", va="bottom", fontsize=9.8, color="#141414", fontweight="normal")
    ax.text(0.5 * (p2_x0 + p2_x1), y_brk + 0.48, "阶段Ⅱ对比第 28 天", ha="center", va="bottom", fontsize=9.8, color="#141414", fontweight="normal")

    ax.set_xlim(-0.8, total_w + 0.2)
    ax.set_ylim(-0.2, y_brk + 2.2)
    ax.axis("off")

    return total_w, total_h, subgroups


def _draw_panel_c_legends(fig, colors, hm_cmap, subgroups):
    # Right-side legend stack positioned cleanly next to heatmap
    lx = 0.628
    top_y = 0.728

    # Subgroup legend
    fig.text(lx, top_y, "功能模块族\n（子群分类）", fontsize=9.0, fontweight="bold", color="#1A1A1A", ha="left", va="top", linespacing=1.22)
    sw_size_w = 0.0148
    sw_size_h = 0.0126
    y_cur = top_y - 0.050
    for idx, (gname, _) in enumerate(subgroups):
        rect = Rectangle((lx, y_cur), sw_size_w, sw_size_h, transform=fig.transFigure, fc=colors["sub_colors"][idx], ec="none")
        fig.patches.append(rect)
        fig.text(lx + sw_size_w + 0.008, y_cur + sw_size_h / 2.0, gname, fontsize=8.0, color="#1F1F1F", ha="left", va="center")
        y_cur -= 0.0176

    # Condition legend
    y_cond = y_cur - 0.025
    fig.text(lx, y_cond, "实验条件", fontsize=8.8, fontweight="bold", color="#1A1A1A", ha="left", va="top")
    y_cond -= 0.030
    for c_hex, c_lbl in [(colors["strip_ctrl"], "对照组"), (colors["strip_treat"], "干预组")]:
        rect = Rectangle((lx, y_cond), sw_size_w, sw_size_h, transform=fig.transFigure, fc=c_hex, ec="none")
        fig.patches.append(rect)
        fig.text(lx + sw_size_w + 0.008, y_cond + sw_size_h / 2.0, c_lbl, fontsize=7.6, color="#1F1F1F", ha="left", va="center")
        y_cond -= 0.0175

    # Horizontal NES colorbar
    y_cb_title = y_cond - 0.025
    fig.text(lx, y_cb_title, "NES（富集得分）", fontsize=8.8, fontweight="bold", color="#1A1A1A", ha="left", va="top")
    cax = fig.add_axes([lx, y_cb_title - 0.040, 0.100, 0.016])
    grad = np.linspace(-4.0, 4.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=hm_cmap, vmin=-4.0, vmax=4.0, extent=[-4.0, 4.0, 0, 1])
    cax.set_yticks([])
    cax.set_xticks([-4, -2, 0, 2, 4])
    cax.set_xticklabels(["-4", "-2", "0", "2", "4"], fontsize=7.2, color="#262626")
    cax.tick_params(axis="x", length=0, pad=3)
    for sp in cax.spines.values():
        sp.set_visible(False)


def main():
    colors, hm_cmap = _resolve_colors()

    # Exact aspect ratio match to reference (3333 x 3906 -> 0.8533)
    fig = plt.figure(figsize=(11.11, 13.02), facecolor="#FFFFFF")

    # Anchor full canvas slightly inside so tight bbox preserves exact 0.853 aspect ratio
    ax_a = fig.add_axes([0.018, 0.818, 0.435, 0.160])
    _panel_a_timeline(ax_a, colors)

    ax_b = fig.add_axes([0.515, 0.822, 0.402, 0.146])
    _panel_b_bars(ax_b, colors)

    ax_c = fig.add_axes([0.298, 0.010, 0.305, 0.786])
    _, _, subgroups = _panel_c_heatmap(ax_c, colors, hm_cmap)
    _draw_panel_c_legends(fig, colors, hm_cmap, subgroups)

    # Panel labels (A, B, C)
    fig.text(0.012, 0.985, "A", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.460, 0.985, "B", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.012, 0.790, "C", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")

    # Transparent anchor at bottom-right so bbox stays tight to intended canvas proportions
    fig.text(0.992, 0.008, " ", fontsize=1)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
