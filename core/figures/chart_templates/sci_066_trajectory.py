# -*- coding: utf-8 -*-
"""八面板多参数动力学演化轨迹与置信区间曲线网格（1:1 复刻顶刊多子图网格样式）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 默认忠实复刻原图靛蓝 / 翡翠绿对比配色
DEFAULT_PALETTE = ["#282B99", "#32BE42", "#686AB5", "#6CBF7C", "#999DB0", "#222222"]


def _resolve_colors() -> tuple[str, str, str]:
    """根据环境变量动态解析配色：默认忠实原图，换色时真实接入 NewMathAgent 调色板。"""
    if (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")) and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1], "#222222"
    return DEFAULT_PALETTE[0], DEFAULT_PALETTE[1], DEFAULT_PALETTE[5]


def _build_band(
    z_grid: np.ndarray,
    z_knots: list[float],
    y_knots: list[float],
    lo_knots: list[float],
    hi_knots: list[float],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """基于分段保形插值生成平滑但保留真实估计起伏感的置信带。"""
    f_mid = PchipInterpolator(z_knots, y_knots)
    f_lo = PchipInterpolator(z_knots, lo_knots)
    f_hi = PchipInterpolator(z_knots, hi_knots)
    ym = f_mid(z_grid)
    ylo = f_lo(z_grid)
    yhi = f_hi(z_grid)
    return ym, np.minimum(ylo, ym), np.maximum(yhi, ym)


def _parametric_band(
    z_grid: np.ndarray,
    p0: float,
    pa: float,
    s_pivot: float,
    slope_err: float,
    z_pivot: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """参数化对照模型（含枢轴点最窄腰部的误差传播置信带）。"""
    u = z_grid / (1.0 + z_grid)
    u_p = z_pivot / (1.0 + z_pivot)
    ym = p0 + pa * u
    sigma = np.sqrt(s_pivot**2 + (slope_err * (u - u_p)) ** 2)
    return ym, ym - sigma, ym + sigma


def _panel_specs() -> list[dict]:
    """定义 2×4 八个子图的参数化与非参数演化轨迹控制点。"""
    return [
        # a: 基线 I
        {
            "tag": "a",
            "label": "基线 I",
            "z_knots": [0.00, 0.14, 0.25, 0.36, 0.48, 0.62, 0.78, 0.96, 1.08, 1.25, 1.50],
            "y_knots": [1.85, 1.15, -0.45, -1.18, -1.56, -1.68, -1.48, -0.98, -0.76, -0.64, -0.72],
            "lo_knots": [0.75, -0.10, -1.25, -1.78, -2.18, -2.08, -1.96, -1.68, -1.54, -1.56, -1.72],
            "hi_knots": [2.95, 2.25, 0.28, -0.60, -1.04, -1.22, -0.92, -0.26, 0.04, 0.26, 0.35],
            "param": (-0.14, -2.74, 0.085, 1.08, 0.56),
        },
        # b: 基线 I + 数据集 A
        {
            "tag": "b",
            "label": "基线 I + 数据集 A",
            "z_knots": [0.00, 0.08, 0.15, 0.26, 0.35, 0.45, 0.58, 0.71, 0.84, 0.98, 1.15, 1.32, 1.50],
            "y_knots": [-0.56, -0.98, -1.26, -0.82, -0.34, -0.72, -1.48, -1.76, -1.52, -1.04, -0.66, -0.52, -0.62],
            "lo_knots": [-0.88, -1.32, -1.52, -1.14, -0.66, -1.08, -1.84, -2.06, -1.92, -1.62, -1.46, -1.44, -1.68],
            "hi_knots": [-0.24, -0.62, -0.98, -0.46, -0.02, -0.38, -1.10, -1.36, -1.08, -0.42, 0.16, 0.40, 0.48],
            "param": (-0.88, -0.34, 0.055, 0.62, 0.32),
        },
        # c: 基线 I + 数据集 B
        {
            "tag": "c",
            "label": "基线 I + 数据集 B",
            "z_knots": [0.00, 0.09, 0.17, 0.24, 0.33, 0.42, 0.53, 0.65, 0.76, 0.89, 1.06, 1.24, 1.50],
            "y_knots": [-1.04, -0.58, -1.02, -1.36, -0.84, -0.40, -0.78, -1.44, -1.72, -1.42, -0.84, -0.56, -0.64],
            "lo_knots": [-1.62, -0.94, -1.36, -1.68, -1.16, -0.74, -1.14, -1.84, -2.06, -1.88, -1.56, -1.48, -1.68],
            "hi_knots": [-0.46, -0.22, -0.66, -1.04, -0.48, -0.04, -0.42, -1.04, -1.28, -0.90, -0.06, 0.36, 0.44],
            "param": (-0.68, -1.05, 0.065, 0.84, 0.40),
        },
        # d: 基线 I + 数据集 C
        {
            "tag": "d",
            "label": "基线 I + 数据集 C",
            "z_knots": [0.00, 0.09, 0.17, 0.28, 0.39, 0.50, 0.62, 0.74, 0.87, 1.04, 1.24, 1.50],
            "y_knots": [-0.46, -0.96, -1.20, -0.92, -0.72, -0.86, -1.18, -1.32, -1.20, -0.88, -0.74, -0.76],
            "lo_knots": [-0.90, -1.32, -1.52, -1.28, -1.06, -1.18, -1.54, -1.72, -1.70, -1.62, -1.62, -1.86],
            "hi_knots": [0.02, -0.58, -0.86, -0.56, -0.38, -0.54, -0.84, -0.90, -0.66, -0.14, 0.12, 0.32],
            "param": (-0.76, -0.84, 0.060, 0.74, 0.40),
        },
        # e: 基线 II
        {
            "tag": "e",
            "label": "基线 II",
            "z_knots": [0.00, 0.08, 0.17, 0.27, 0.37, 0.48, 0.60, 0.72, 0.84, 0.99, 1.18, 1.36, 1.50],
            "y_knots": [0.80, 0.42, -0.62, -1.22, -0.92, -0.66, -0.94, -1.34, -1.52, -1.36, -1.04, -0.88, -0.82],
            "lo_knots": [-1.42, -1.32, -1.62, -1.86, -1.46, -1.14, -1.34, -1.76, -1.88, -1.68, -1.52, -1.52, -1.54],
            "hi_knots": [2.25, 1.48, 0.04, -0.68, -0.36, -0.14, -0.56, -0.94, -1.14, -0.94, -0.54, -0.26, -0.10],
            "param": (-0.54, -1.34, 0.075, 0.88, 0.50),
        },
        # f: 基线 II + 数据集 A
        {
            "tag": "f",
            "label": "基线 II + 数据集 A",
            "z_knots": [0.00, 0.08, 0.15, 0.27, 0.41, 0.55, 0.68, 0.81, 0.95, 1.14, 1.32, 1.50],
            "y_knots": [-0.68, -1.02, -1.18, -0.86, -0.62, -0.84, -1.28, -1.52, -1.38, -1.04, -0.88, -0.80],
            "lo_knots": [-0.94, -1.28, -1.42, -1.18, -0.94, -1.14, -1.62, -1.86, -1.78, -1.52, -1.48, -1.52],
            "hi_knots": [-0.42, -0.74, -0.94, -0.54, -0.30, -0.54, -0.94, -1.18, -0.96, -0.54, -0.28, -0.08],
            "param": (-0.90, -0.24, 0.048, 0.52, 0.36),
        },
        # g: 基线 II + 数据集 B
        {
            "tag": "g",
            "label": "基线 II + 数据集 B",
            "z_knots": [0.00, 0.09, 0.18, 0.26, 0.35, 0.46, 0.58, 0.70, 0.82, 0.96, 1.14, 1.32, 1.50],
            "y_knots": [-1.06, -0.48, -1.00, -1.40, -0.86, -0.36, -0.78, -1.38, -1.62, -1.42, -1.00, -0.86, -0.78],
            "lo_knots": [-1.72, -0.84, -1.36, -1.70, -1.18, -0.70, -1.12, -1.74, -1.94, -1.78, -1.48, -1.44, -1.48],
            "hi_knots": [-0.42, -0.14, -0.64, -1.08, -0.52, -0.02, -0.44, -1.00, -1.28, -1.04, -0.52, -0.26, -0.08],
            "param": (-0.72, -0.78, 0.056, 0.68, 0.42),
        },
        # h: 基线 II + 数据集 C
        {
            "tag": "h",
            "label": "基线 II + 数据集 C",
            "z_knots": [0.00, 0.10, 0.19, 0.32, 0.48, 0.62, 0.74, 0.86, 1.02, 1.22, 1.50],
            "y_knots": [-0.40, -0.94, -1.18, -0.94, -0.64, -0.94, -1.28, -1.46, -1.30, -1.04, -0.84],
            "lo_knots": [-0.88, -1.30, -1.48, -1.26, -0.96, -1.26, -1.62, -1.80, -1.70, -1.62, -1.66],
            "hi_knots": [0.08, -0.58, -0.88, -0.62, -0.32, -0.62, -0.92, -1.10, -0.86, -0.44, -0.08],
            "param": (-0.80, -0.56, 0.052, 0.60, 0.40),
        },
    ]


def build_figure() -> plt.Figure:
    c_blue, c_green, c_ref = _resolve_colors()

    # 匹配原图 1504×667（ar = 2.255）的黄金紧密比例
    fig, axes = plt.subplots(2, 4, figsize=(12.2, 5.42), sharex=False, sharey=False)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.056, right=0.992, bottom=0.118, top=0.982, wspace=0.058, hspace=0.145)

    # 适量采样点数，再现顶刊真实后验重建带的微折质感
    z_grid = np.linspace(0.0, 1.5, 42)
    specs = _panel_specs()

    for idx, (ax, spec) in enumerate(zip(axes.flat, specs)):
        row, col = divmod(idx, 4)
        ax.set_facecolor("#FFFFFF")

        ym_b, ylo_b, yhi_b = _build_band(
            z_grid,
            spec["z_knots"],
            spec["y_knots"],
            spec["lo_knots"],
            spec["hi_knots"],
        )
        ym_g, ylo_g, yhi_g = _parametric_band(z_grid, *spec["param"])

        # 靛蓝非参数重建置信带（底部实层）
        ax.fill_between(z_grid, ylo_b, yhi_b, color=c_blue, alpha=0.94, linewidth=0.0, zorder=2)

        # 基准参考线 w = -1（穿插于绿带下方，忠实原图层级）
        ax.axhline(-1.0, color=c_ref, linestyle=(0, (8, 5)), linewidth=0.95, zorder=3)

        # 翡翠绿参数化对照带（半透明叠层，透出底部蓝带融合层次）
        ax.fill_between(z_grid, ylo_g, yhi_g, color=c_green, alpha=0.75, linewidth=0.0, zorder=4)

        # 靛蓝带白实线中值轨迹
        ax.plot(z_grid, ym_b, color="#FFFFFF", linestyle="-", linewidth=1.20, zorder=5)

        # 翡翠绿带白虚线中值轨迹
        ax.plot(z_grid, ym_g, color="#FFFFFF", linestyle=(0, (3.2, 1.8)), linewidth=1.20, zorder=6)

        # 坐标范围与刻度（四面细黑框 + 向内刻度）
        ax.set_xlim(0.0, 1.5)
        ax.set_ylim(-2.5, 1.0)
        ax.set_xticks([0.0, 0.5, 1.0, 1.5])
        ax.set_yticks([-2, -1, 0, 1])

        ax.tick_params(
            axis="both",
            which="major",
            direction="in",
            length=4.5,
            width=0.95,
            color="#111111",
            labelsize=11.5,
            top=False,
            right=False,
        )
        if row == 1:
            x_labels = ["0", "0.5", "1.0", "1.5"] if col == 3 else ["0", "0.5", "1.0", ""]
            ax.set_xticklabels(x_labels, color="#111111")
            ax.tick_params(axis="x", pad=5)
        else:
            ax.tick_params(axis="x", labelbottom=False)

        if col == 0:
            ax.set_yticklabels(["−2", "−1", "0", "1"], color="#111111")
            ax.tick_params(axis="y", pad=5)
        else:
            ax.tick_params(axis="y", labelleft=False)

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.95)
            spine.set_color("#111111")

        # 右上角粗体子图序号
        ax.text(
            0.935,
            0.935,
            spec["tag"],
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=18.5,
            fontweight="bold",
            color="#111111",
            zorder=8,
        )

        # 左下角配置标签（微调位置，零擦碰置信带底缘）
        ax.text(
            0.048,
            0.042,
            spec["label"],
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=10.2,
            fontweight="normal",
            color="#111111",
            zorder=8,
        )

    # 全局共享轴标题
    fig.text(0.524, 0.026, "演化参数 $z$", ha="center", va="center", fontsize=13.5, color="#111111")
    fig.text(0.015, 0.550, "$w(z)$", ha="center", va="center", rotation=90, fontsize=14.8, color="#111111")

    return fig


def main() -> None:
    out_png = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
