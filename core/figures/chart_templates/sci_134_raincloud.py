# -*- coding: utf-8 -*-
"""
d00134 — 界面浸润状态演化与分组云雨统计分布（半小提琴+散点+箱线）组合图
1:1 复刻自 Nat Chem 风格液滴浸润机理示意与云雨图组合 (data 轨)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import gaussian_kde
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Arc, Wedge, Rectangle
import matplotlib.colors as mcolors

# ---- 兼容导入 NewMathAgent 配色工具 ----
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

# ---- 中文字体与数学排版 ----
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"


def _lighten(hex_color: str, factor: float = 0.72) -> str:
    """将颜色向白色混合得到柔和浅底/浅描边色。"""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb + (1.0 - rgb) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """默认 100% 忠实原图配色，并实时响应 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS。"""
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if pal_env and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 3:
                c_blue = pal[1]
                c_coral_line = pal[0]
                c_coral_fill = _lighten(c_coral_line, 0.45)
                c_green = pal[2]
                c_blue_light = _lighten(c_blue, 0.42)
                c_blue_tint = _lighten(c_blue, 0.84)
                return {
                    "blue": c_blue,
                    "blue_light": c_blue_light,
                    "blue_tint": c_blue_tint,
                    "coral_line": c_coral_line,
                    "coral_fill": c_coral_fill,
                    "green": c_green,
                    "droplet_fill": "#E5E4EB",
                    "ink": "#111111",
                }
        except Exception:
            pass

    # 原图精确采样配色
    return {
        "blue": "#0808FA",         # 电蓝（浸润弧、纯相 B 与混合态上支）
        "blue_light": "#9393FC",   # 浅紫蓝（非浸润上弧 L_A）
        "blue_tint": "#E1E2FE",    # 极浅淡蓝紫（分散相 A 内部填充）
        "coral_line": "#EB3D3D",   # 珊瑚红描边/密度曲线/散点（双相 A/B）
        "coral_fill": "#F48282",   # 珊瑚粉箱体填充（原图采样 #F48282）
        "green": "#047E04",        # 翠绿色（纯相 A 与混合态下支）
        "droplet_fill": "#E5E4EB", # 浅灰连续相液滴底色（原图采样 #E5E4EB）
        "ink": "#0A0A0A",
    }


def _draw_wetting_schematic(ax, colors: dict):
    """左侧界面浸润几何机制示意图（纯矢量精准绘制）。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # 几何圆心与半径：下大圆为连续相基底液滴 B，上小圆为嵌入其上界的分散相微球 A
    cx, cy_b, r_b = 0.50, 0.455, 0.255
    cy_a, r_a = 0.635, 0.212

    # 计算两圆交角 (相对微球 A 圆心)
    d = cy_a - cy_b
    # 余弦定理求交点处相对于 +y 轴或 +x 轴的角度
    cos_t = np.clip((r_b**2 - r_a**2 - d**2) / (2.0 * r_a * d), -1.0, 1.0)
    # 交点纵坐标相对于 cy_a: y_rel = r_a * sin(theta) = (r_b^2 - r_a^2 - d^2) / (2*d)
    y_rel = (r_b**2 - r_a**2 - d**2) / (2.0 * d)
    # 保证交点在合理范围
    sin_alpha = np.clip(y_rel / r_a, -0.98, 0.98)
    alpha_deg = np.rad2deg(np.arcsin(sin_alpha))
    # 下弧 (L_B, 位于基底液滴 B 内) 的起止角：从 (180 - alpha) 经过 270° 到 (360 + alpha)
    ang_right = alpha_deg
    ang_left = 180.0 - alpha_deg

    # 1) 基底液滴 B：浅灰实心圆
    base_fill = Circle(
        (cx, cy_b), r_b,
        facecolor=colors["droplet_fill"], edgecolor="none", zorder=1
    )
    ax.add_patch(base_fill)

    # 2) 基底液滴 B 外缘：加粗黑色短虚线圆环（顶部被微球 A 遮挡）
    base_ring = Circle(
        (cx, cy_b), r_b,
        facecolor="none", edgecolor=colors["ink"],
        linewidth=3.0, linestyle=(0, (1.5, 1.15)), zorder=2
    )
    ax.add_patch(base_ring)

    # 3) 分散相微球 A：淡紫蓝实心圆，覆盖基底液滴 B 上部
    top_fill = Circle(
        (cx, cy_a), r_a,
        facecolor=colors["blue_tint"], edgecolor="none", zorder=3
    )
    ax.add_patch(top_fill)

    # 4) 分散相微球 A 上弧（非浸润段 L_A，浅紫蓝粗弧）
    arc_upper = Arc(
        (cx, cy_a), 2.0 * r_a, 2.0 * r_a,
        angle=0.0, theta1=ang_right, theta2=ang_left,
        color=colors["blue_light"], linewidth=4.2, capstyle="round", zorder=4
    )
    ax.add_patch(arc_upper)

    # 5) 分散相微球 A 下弧（浸润界面段 L_B，电蓝粗弧）
    arc_lower = Arc(
        (cx, cy_a), 2.0 * r_a, 2.0 * r_a,
        angle=0.0, theta1=ang_left, theta2=360.0 + ang_right,
        color=colors["blue"], linewidth=4.3, capstyle="round", zorder=5
    )
    ax.add_patch(arc_lower)

    # 6) 精炼脱敏标注（与原图字号层级与位置 1:1 对齐，零重叠）
    ax.text(
        cx, 0.925, "分散相 A",
        fontsize=13.2, fontweight="normal", color=colors["blue"],
        ha="center", va="center",
    )
    ax.text(
        0.195, 0.745, r"$L_{\mathrm{A}}$",
        fontsize=14.0, color=colors["blue_light"],
        ha="center", va="center",
    )
    ax.text(
        cx, 0.345, r"$L_{\mathrm{B}}$",
        fontsize=14.0, color=colors["blue"],
        ha="center", va="center",
    )
    ax.text(
        cx, 0.068, "富集连续相\n液滴 B",
        fontsize=12.6, color=colors["ink"],
        ha="center", va="center", linespacing=1.32,
    )


def _draw_raincloud_branch(
    ax,
    x_pos: float,
    values: np.ndarray,
    edge_color: str,
    fill_color: str,
    rng: np.random.Generator,
    kde_width: float = 0.25,
    kde_bw: float | None = None,
    kde_range: tuple[float, float] | None = None,
    jitter_mode: str = "normal",
    collapsed: bool = False,
):
    """
    在 x_pos 处绘制单个经典 Origin/NatChem 风格云雨分支：
    左侧箱线图 + 中间菱形抖动散点 + 右侧半边核密度轮廓线（无填充）。
    """
    y = np.asarray(values, dtype=float)
    q1, med, q3 = np.percentile(y, [25, 50, 75])
    iqr = q3 - q1
    mean_v = float(np.mean(y))

    # --- 1) 左侧箱线图 (中心 x_pos - 0.22) ---
    bx = x_pos - 0.22
    bw = 0.31
    if collapsed:
        # 紧致贴合 0% 或 100% 边界的水平扁箱条（1:1 复刻原图第 1/3/4 组）
        ax.plot(
            [bx - bw * 0.56, bx + bw * 0.56], [med, med],
            color=edge_color, lw=2.0, solid_capstyle="butt", zorder=5
        )
        # 微小空心方框均值标记
        ax.plot(
            [bx], [mean_v], marker="s", markersize=2.6,
            markerfacecolor="none", markeredgecolor=edge_color,
            markeredgewidth=0.6, zorder=6,
        )
    else:
        lo_whisk = float(np.min(y[y >= q1 - 1.5 * iqr]))
        hi_whisk = float(np.max(y))
        # 箱体矩形
        rect = Rectangle(
            (bx - bw / 2.0, q1), bw, q3 - q1,
            facecolor=fill_color, edgecolor=edge_color,
            linewidth=1.8, alpha=0.88, zorder=4
        )
        ax.add_patch(rect)
        # 中位数粗横线
        ax.plot(
            [bx - bw / 2.0, bx + bw / 2.0], [med, med],
            color=edge_color, lw=1.9, zorder=5
        )
        # 上下须线与短横帽
        ax.plot([bx, bx], [q3, hi_whisk], color=edge_color, lw=1.7, zorder=4)
        ax.plot([bx, bx], [lo_whisk, q1], color=edge_color, lw=1.7, zorder=4)
        cap_w = bw * 0.28
        ax.plot([bx - cap_w, bx + cap_w], [hi_whisk, hi_whisk], color=edge_color, lw=1.7, zorder=4)
        ax.plot([bx - cap_w, bx + cap_w], [lo_whisk, lo_whisk], color=edge_color, lw=1.7, zorder=4)
        # 均值空心小叉/方框标记
        ax.plot(
            [bx], [mean_v], marker="x", markersize=3.5,
            color=edge_color, markeredgewidth=0.8, alpha=0.75, zorder=6
        )

    # --- 2) 右侧半边核密度轮廓线 (从 x_pos 向右凸出) ---
    if kde_range is None:
        kde_lo, kde_hi = float(np.min(y)) - 8.0, float(np.max(y)) + 8.0
    else:
        kde_lo, kde_hi = kde_range

    y_grid = np.linspace(kde_lo, kde_hi, 240)
    if np.std(y) < 1e-4:
        # 极端集中点阵使用窄高斯模拟
        dens = np.exp(-0.5 * ((y_grid - med) / 1.5) ** 2)
    else:
        if kde_bw is not None:
            kde = gaussian_kde(y, bw_method=kde_bw)
        else:
            kde = gaussian_kde(y)
        dens = kde(y_grid)
    d_max = float(np.max(dens))
    if d_max > 0:
        x_kde = x_pos + (dens / d_max) * kde_width
    else:
        x_kde = np.full_like(y_grid, x_pos)

    ax.plot(x_kde, y_grid, color=edge_color, lw=1.65, solid_capstyle="round", zorder=5)

    # --- 3) 菱形抖动散点（分布在 x_pos 与半小提琴轮廓之间） ---
    if jitter_mode == "normal":
        # 按当前 y 处的密度宽度做自然抖动分布（视觉与 Origin 云雨图完全一致）
        if np.std(y) < 1e-4:
            local_w = np.full_like(y, kde_width)
        else:
            dens_y = np.interp(y, y_grid, dens)
            local_w = (dens_y / max(d_max, 1e-9)) * kde_width
        xj = x_pos + rng.uniform(0.04, 0.90, size=len(y)) * np.maximum(local_w, 0.04)
    elif jitter_mode == "band_low":
        xj = x_pos + np.where(
            y < 0.4,
            rng.uniform(0.01, kde_width * 1.02, size=len(y)),
            rng.uniform(0.01, kde_width * 0.42, size=len(y)),
        )
    elif jitter_mode == "band_high":
        xj = x_pos + np.where(
            y > 99.6,
            rng.uniform(0.01, kde_width * 1.02, size=len(y)),
            rng.uniform(0.01, kde_width * 0.48, size=len(y)),
        )
    else:
        xj = x_pos + rng.uniform(0.02, kde_width * 0.9, size=len(y))

    ax.scatter(
        xj, y,
        marker="D",
        s=10.5,
        facecolor=edge_color,
        edgecolor="none",
        alpha=0.92,
        zorder=6,
    )


def build_figure():
    rng = np.random.default_rng(202507)
    colors = _resolve_colors()

    # 原图 1020 x 764, ar = 1.335
    fig = plt.figure(figsize=(8.0, 6.08), dpi=240, facecolor="#FFFFFF")

    # ---- 左侧机理示意图 Axes (对齐原图上半区，顶部与 100 刻度平齐) ----
    ax_sch = fig.add_axes([0.025, 0.305, 0.292, 0.640])
    _draw_wetting_schematic(ax_sch, colors)

    # ---- 右侧分组云雨图 Axes (匹配原图高挑比例) ----
    ax = fig.add_axes([0.382, 0.205, 0.575, 0.728])

    # ---- 合成贴合原图统计形态与离散密度的 4 组数据 ----
    # 第 1 组：纯相 A（几乎全部为 0%，偶有 0.5~2.2% 微扰）
    g1 = np.concatenate([
        np.zeros(24),
        np.array([0.4, 0.6, 0.9, 1.1, 1.4, 1.7, 2.0, 2.2]),
    ])

    # 第 2 组：双相 A/B（中位 ~32%，Q1~23.5%，Q3~39.5%，须范围 16.0~62.0%）
    g2 = np.array([
        16.0, 17.1, 17.8, 18.5, 19.6, 21.8, 22.4, 23.0,
        23.8, 25.0, 26.2, 27.1, 27.9, 29.2, 30.8, 31.6,
        32.1, 32.8, 33.4, 34.0, 35.1, 36.2, 38.4, 39.2,
        39.9, 40.6, 42.1, 43.4, 44.5, 45.2, 47.6, 62.0,
    ])

    # 第 3 组：纯相 B（几乎全部贴合 100%，6 个点略下沉至 90~97%）
    g3 = np.concatenate([
        np.full(26, 100.0),
        np.array([89.8, 91.5, 93.2, 94.6, 96.1, 96.9]),
    ])

    # 第 4 组：混合态 A/B（双峰分离：下支近 0%，上支近 100%）
    g4_low = np.concatenate([
        np.zeros(18),
        np.array([6.5, 7.6, 8.9, 11.8]),
    ])
    g4_high = np.concatenate([
        np.full(22, 100.0),
        np.array([83.8, 86.2, 88.5, 89.4, 91.2, 99.1]),
    ])

    # ---- 绘制 4 组云雨分布 ----
    _draw_raincloud_branch(
        ax, 0.0, g1,
        edge_color=colors["green"], fill_color=colors["green"],
        rng=rng, kde_width=0.22, kde_bw=0.45, kde_range=(-1.2, 2.8),
        jitter_mode="band_low", collapsed=True,
    )
    _draw_raincloud_branch(
        ax, 1.0, g2,
        edge_color=colors["coral_line"], fill_color=colors["coral_fill"],
        rng=rng, kde_width=0.26, kde_bw=0.45, kde_range=(-3.0, 68.0),
        jitter_mode="normal", collapsed=False,
    )
    _draw_raincloud_branch(
        ax, 2.0, g3,
        edge_color=colors["blue"], fill_color=colors["blue"],
        rng=rng, kde_width=0.26, kde_bw=0.62, kde_range=(87.0, 110.5),
        jitter_mode="band_high", collapsed=True,
    )
    _draw_raincloud_branch(
        ax, 3.0, g4_low,
        edge_color=colors["green"], fill_color=colors["green"],
        rng=rng, kde_width=0.26, kde_bw=0.68, kde_range=(-5.5, 13.0),
        jitter_mode="band_low", collapsed=True,
    )
    _draw_raincloud_branch(
        ax, 3.0, g4_high,
        edge_color=colors["blue"], fill_color=colors["blue"],
        rng=rng, kde_width=0.26, kde_bw=0.55, kde_range=(81.5, 110.5),
        jitter_mode="band_high", collapsed=True,
    )

    # ---- 顶部定义公式（位置对齐原图上方留白区） ----
    ax.text(
        0.92, 77.5,
        r"$A_{\mathrm{B}} = L_{\mathrm{B}} \times 100\% / (L_{\mathrm{B}} + L_{\mathrm{A}})$",
        fontsize=13.8, color=colors["ink"],
        ha="center", va="center",
    )

    # ---- 坐标轴、刻度与四边框线（极简顶刊风格，无网格线） ----
    ax.set_xlim(-0.48, 3.48)
    ax.set_ylim(-5.0, 110.0)
    ax.set_xticks([0.0, 1.0, 2.0, 3.0])
    ax.set_xticklabels(
        ["纯相 A", "双相 A/B", "纯相 B", "混合态\nA / B"],
        fontsize=13.0, color=colors["ink"],
        rotation=42, ha="right", rotation_mode="anchor",
    )
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=12.4, color=colors["ink"])
    ax.set_ylabel("界面浸润度 (%)", fontsize=13.6, color=colors["ink"], labelpad=8)

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, color=colors["ink"], pad=5)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(colors["ink"])
        sp.set_linewidth(0.95)
    ax.grid(False)

    # ---- 左上角子图编号 "h" ----
    fig.text(
        0.042, 0.925, "h",
        fontsize=20.5, fontweight="bold", color=colors["ink"],
        ha="left", va="center",
    )

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00134.png"
    )
    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
