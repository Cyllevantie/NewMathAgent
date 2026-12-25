# -*- coding: utf-8 -*-
"""
d00036: 非线性 S 型判别响应曲线簇与内嵌阈值对比图
复刻参考：Science Advances 风格（单面板 9 阶灰阶拟合 S 曲线簇 + 散点 + 内嵌离散色阶条 + 内嵌等效阈值子图）
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

# 兼容加载 NewMathAgent 公共配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_colormap = None
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme(n_levels: int = 9) -> dict[str, object]:
    """默认忠实原图 9 阶极简灰阶 + 琥珀金框；外部指定色板/色图时平滑映射换色。"""
    ext_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    ext_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    ext_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if ext_cmap:
        try:
            cmap = plt.get_cmap(ext_cmap)
        except Exception:
            cmap = get_colormap() if get_colormap is not None else plt.get_cmap("viridis")
        colors = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.10, 0.94, n_levels)]
        edge_accent = mcolors.to_hex(cmap(0.95))
    elif (ext_pal or ext_custom) and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = pal + ["#222222"]
        cmap = mcolors.LinearSegmentedColormap.from_list("nma_custom_seq", pal[: min(5, len(pal))])
        colors = [mcolors.to_hex(cmap(t)) for t in np.linspace(0.0, 1.0, n_levels)]
        edge_accent = pal[1] if len(pal) > 1 else pal[0]
    else:
        # 严格取自原图 9 阶灰阶（底浅灰 -> 顶纯黑）
        colors = [
            "#d9d9d9",
            "#c3c3c3",
            "#a8a8a8",
            "#8c8c8c",
            "#6f6f6f",
            "#545454",
            "#383838",
            "#1e1e1e",
            "#080808",
        ]
        edge_accent = "#c99c4a"

    return {
        "levels_colors": colors,
        "pse_edge": edge_accent,
        "spine": "#1a1a1a",
        "ref_line": "#6e6e6e",
        "text": "#111111",
    }


def _logistic_through_pse(
    x: np.ndarray,
    pse: float,
    slope: float,
    g: float,
    l: float,
) -> np.ndarray:
    """构造严格在 x = pse 处通过 y = 0.5 的带上下渐近线 Logistic S 型曲线。"""
    target_ratio = (0.5 - g) / (1.0 - g - l)
    target_ratio = np.clip(target_ratio, 1e-4, 1.0 - 1e-4)
    logit_val = np.log(target_ratio / (1.0 - target_ratio))
    x0 = pse - logit_val / slope
    return g + (1.0 - g - l) / (1.0 + np.exp(-slope * (x - x0)))


def main() -> None:
    prev_levels = np.array([-4, -3, -2, -1, 0, 1, 2, 3, 4], dtype=float)
    n_levels = len(prev_levels)
    theme = _resolve_theme(n_levels)
    level_colors: list[str] = theme["levels_colors"]  # type: ignore[assignment]
    pse_edge: str = theme["pse_edge"]  # type: ignore[assignment]
    spine_color: str = theme["spine"]  # type: ignore[assignment]
    ref_color: str = theme["ref_line"]  # type: ignore[assignment]
    text_color: str = theme["text"]  # type: ignore[assignment]

    # 精确复刻原图 9 组 PSE 阈值位置（含 -3/-2/-1 微幅非单调波动）
    pse_vals = np.array([-0.41, 0.06, -0.08, 0.03, 0.27, 0.39, 0.65, 0.74, 1.10])
    # 对应各条 S 曲线的斜率与上下渐近线（还原原图左侧收束在 0.06-0.165，右侧紧凑收束在 0.84-0.935）
    slopes = np.array([0.70, 0.72, 0.69, 0.67, 0.66, 0.66, 0.64, 0.62, 0.60])
    low_asym = np.array([0.055, 0.088, 0.128, 0.095, 0.062, 0.052, 0.046, 0.040, 0.032])
    high_asym = np.array([0.032, 0.036, 0.058, 0.082, 0.066, 0.068, 0.056, 0.048, 0.042])

    rng = np.random.default_rng(7672)
    x_grid = np.linspace(-4.0, 4.0, 360)
    x_pts = np.array([-4, -3, -2, -1, 0, 1, 2, 3, 4], dtype=float)

    fig, ax = plt.subplots(figsize=(5.8, 6.16), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # 垂直基准虚线 x = 0
    ax.axvline(0.0, color=ref_color, ls=(0, (5, 4)), lw=1.0, zorder=0.8)

    # 绘制 9 阶 S 型拟合曲线与对应观测散点
    for i in range(n_levels):
        c = level_colors[i]
        y_curve = _logistic_through_pse(x_grid, pse_vals[i], slopes[i], low_asym[i], high_asym[i])
        y_pts_true = _logistic_through_pse(x_pts, pse_vals[i], slopes[i], low_asym[i], high_asym[i])

        # 轻微真实感离散抖动（紧贴曲线，仅保留原图几处典型离散点）
        noise = rng.normal(0.0, 0.013, size=len(x_pts))
        if i == 1:
            noise[1] = 0.055   # 原图 x=-3 处偏高灰点
        if i == 7:
            noise[3] = -0.085  # 原图 x=-1 处明显偏低黑点
        if i == 8:
            noise[7] = -0.058  # 原图 x=3 处略低黑点
            noise[4] = 0.024   # 原图 x=0 处贴近 0.39
        y_pts = np.clip(y_pts_true + noise, 0.045, 0.955)

        ax.plot(x_grid, y_curve, color=c, lw=1.65, solid_capstyle="round", zorder=2.0 + i * 0.05)
        ax.scatter(x_pts, y_pts, s=11, color=c, edgecolors="none", zorder=2.8 + i * 0.05)

    # 叠加 y = 0.5 处的 9 个金边等效阈值（PSE）方块
    for i in range(n_levels):
        c = level_colors[i]
        ax.scatter(
            [pse_vals[i]],
            [0.5],
            marker="s",
            s=38,
            facecolors=c,
            edgecolors=pse_edge,
            linewidths=1.05,
            zorder=5.0 + i * 0.04,
        )

    # 主坐标轴样式（极简顶刊：去上右框线，向内短刻度）
    ax.set_xlim(-4.0, 4.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([-4, -2, 0, 2, 4])
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"], fontsize=12.0, color=text_color)
    ax.set_xticklabels(["-4", "-2", "0", "2", "4"], fontsize=12.0, color=text_color)
    ax.tick_params(axis="both", which="major", direction="in", length=4.2, width=0.95, pad=6, colors=text_color)

    ax.set_xlabel("输入强度 $n$", fontsize=13.5, color=text_color, labelpad=8)
    ax.set_ylabel("正向判别概率 $P(n)$", fontsize=13.5, color=text_color, labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_color(spine_color)
    ax.spines["bottom"].set_linewidth(1.1)

    # 左上内嵌离散 9 阶色带图例
    cax = ax.inset_axes([0.145, 0.635, 0.064, 0.245])
    cax.set_xlim(0.0, 1.0)
    cax.set_ylim(0.0, n_levels)
    for i, c in enumerate(level_colors):
        rect = Rectangle((0.0, i), 1.0, 1.0, facecolor=c, edgecolor="#404040", linewidth=0.35)
        cax.add_patch(rect)
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_color(spine_color)
        sp.set_linewidth(0.85)
    cax.set_xticks([])
    cax.set_yticks([0.5, 4.5, 8.5])
    cax.set_yticklabels(["-4", "0", "4"], fontsize=11.0, color=text_color)
    cax.tick_params(axis="y", length=0, pad=4)
    cax.text(
        1.28,
        4.5,
        "前序强度\n$n-1$",
        rotation=90,
        ha="left",
        va="center",
        fontsize=11.0,
        color=text_color,
        linespacing=1.08,
    )

    # 右下内嵌子图：前序强度 vs 等效阈值（PSE）
    iax = ax.inset_axes([0.692, 0.165, 0.275, 0.252])
    iax.set_facecolor("#FFFFFF")
    iax.axhline(0.0, color=ref_color, ls=(0, (4, 3)), lw=0.85, zorder=0.8)

    for i in range(n_levels):
        iax.scatter(
            [prev_levels[i]],
            [pse_vals[i]],
            marker="s",
            s=30,
            facecolors=level_colors[i],
            edgecolors=pse_edge,
            linewidths=0.95,
            zorder=3.0,
        )

    iax.set_xlim(-4.8, 4.8)
    iax.set_ylim(-0.62, 1.38)
    iax.set_xticks([-4, -2, 0, 2, 4])
    iax.set_xticklabels(["-4", "-2", "0", "2", "4"], fontsize=9.8, color=text_color)
    iax.set_yticks([-0.5, 0.0, 0.5, 1.0])
    iax.set_yticklabels(["-0.5", "0", "0.5", "1"], fontsize=9.8, color=text_color)
    iax.tick_params(axis="both", which="major", direction="in", length=3.0, width=0.8, pad=3.5, colors=text_color)
    iax.set_xlabel("前序强度 $n-1$", fontsize=10.0, color=text_color, labelpad=3)
    iax.set_ylabel("等效阈值", fontsize=10.0, color=text_color, labelpad=2)

    iax.spines["top"].set_visible(False)
    iax.spines["right"].set_visible(False)
    iax.spines["left"].set_color(spine_color)
    iax.spines["left"].set_linewidth(0.85)
    iax.spines["bottom"].set_color(spine_color)
    iax.spines["bottom"].set_linewidth(0.85)

    # 左上角面板标识 C
    fig.text(0.045, 0.945, "C", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="top")

    fig.subplots_adjust(left=0.175, right=0.955, top=0.885, bottom=0.135)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00036.png")
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_file), dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
