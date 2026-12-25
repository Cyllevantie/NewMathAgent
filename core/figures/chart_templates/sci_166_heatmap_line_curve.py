# -*- coding: utf-8 -*-
"""d00166: 带特征高亮带与不确定性包络阴影的多曲线光谱演化图 (Nat Nanotechnol 1:1 复刻)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator
from scipy.ndimage import gaussian_filter1d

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


def _resolve_colors():
    """默认严格使用原图精确配色；在换色环境变量启用时实时替换。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        c_alpha = pal[0 % len(pal)]
        c_beta = pal[1 % len(pal)]
        c_betap = pal[2 % len(pal)]
        c_band_src = pal[0 % len(pal)]
        c_env_src = pal[3 % len(pal)] if len(pal) > 3 else pal[-1]
        c_band = mcolors.to_rgba(c_band_src, alpha=0.26)
        c_env = mcolors.to_rgba(c_env_src, alpha=0.38)
        return c_alpha, c_beta, c_betap, c_band, c_env

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_alpha = cm(0.15)
        c_beta = cm(0.50)
        c_betap = cm(0.85)
        c_band = mcolors.to_rgba(cm(0.25), alpha=0.26)
        c_env = mcolors.to_rgba(cm(0.65), alpha=0.34)
        return c_alpha, c_beta, c_betap, c_band, c_env

    # 原图精确采样配色
    return "#E34234", "#4169E1", "#FFBF00", "#FAD3D3", "#DCDCDC"


def _build_data():
    """构造 1:1 复刻的光谱演化曲线与包络区间数据（61 点基准后精细插值）。"""
    x_raw = np.linspace(-0.1, 0.1, 61)

    y_alpha = np.array([
        3.461, 3.426, 3.219, 3.007, 2.890, 2.815, 2.844, 2.893, 2.871, 2.875,
        2.921, 2.993, 3.096, 3.035, 2.962, 2.955, 2.961, 2.955, 2.967, 3.026,
        3.079, 3.108, 2.991, 2.797, 2.598, 2.382, 2.133, 1.817, 1.308, 0.853,
        0.705, 1.047, 1.683, 2.218, 2.504, 2.657, 2.762, 2.825, 2.898, 2.934,
        2.899, 2.947, 3.003, 2.983, 2.998, 3.101, 3.298, 3.428, 3.437, 3.426,
        3.472, 3.480, 3.539, 3.430, 3.327, 3.337, 3.309, 3.300, 3.346, 3.381,
        3.388,
    ])

    y_beta = np.array([
        2.916, 2.892, 2.735, 2.555, 2.457, 2.393, 2.361, 2.412, 2.455, 2.481,
        2.539, 2.599, 2.660, 2.680, 2.691, 2.719, 2.787, 2.817, 2.870, 2.965,
        3.073, 3.152, 3.082, 2.915, 2.703, 2.483, 2.223, 1.827, 1.431, 0.984,
        0.810, 1.258, 1.663, 2.067, 2.406, 2.489, 2.588, 2.671, 2.713, 2.736,
        2.758, 2.853, 2.933, 2.916, 2.948, 3.034, 3.192, 3.369, 3.475, 3.499,
        3.567, 3.662, 3.755, 3.709, 3.663, 3.674, 3.674, 3.693, 3.770, 3.836,
        3.854,
    ])

    y_betap = np.array([
        2.000, 1.966, 1.894, 1.785, 1.716, 1.685, 1.598, 1.646, 1.772, 1.863,
        1.972, 2.058, 2.098, 2.217, 2.351, 2.427, 2.547, 2.603, 2.685, 2.831,
        2.916, 2.937, 2.858, 2.662, 2.478, 2.247, 1.991, 1.631, 1.157, 0.890,
        0.755, 1.276, 1.918, 2.147, 2.313, 2.298, 2.345, 2.409, 2.396, 2.388,
        2.449, 2.601, 2.678, 2.648, 2.707, 2.781, 2.906, 3.084, 3.178, 3.200,
        3.264, 3.364, 3.462, 3.471, 3.406, 3.388, 3.404, 3.418, 3.498, 3.566,
        3.579,
    ])

    # 修正原图次刻度线处的两个噪点 (idx 15 & idx 45)
    env_lo = np.array([
        1.809, 1.773, 1.715, 1.697, 1.665, 1.640, 1.636, 1.699, 1.692, 1.728,
        1.753, 1.787, 1.809, 1.820, 1.829, 1.858, 1.888, 1.921, 1.951, 1.987,
        2.067, 2.137, 2.180, 2.202, 2.097, 1.933, 1.712, 1.373, 0.885, 0.560,
        0.360, 0.443, 0.643, 0.818, 1.036, 1.303, 1.604, 1.867, 2.099, 2.342,
        2.494, 2.416, 2.355, 2.315, 2.281, 2.305, 2.328, 2.337, 2.303, 2.218,
        2.124, 2.063, 1.962, 1.937, 1.924, 1.933, 1.908, 1.892, 1.888, 1.845,
        1.820,
    ])

    env_hi = np.array([
        2.843, 2.849, 2.827, 2.838, 2.845, 2.854, 2.800, 2.816, 2.809, 2.798,
        2.764, 2.719, 2.742, 2.748, 2.818, 2.854, 2.924, 2.951, 3.018, 2.928,
        2.876, 2.874, 2.800, 2.591, 2.460, 2.420, 2.340, 2.180, 1.847, 1.470,
        1.348, 1.600, 1.820, 2.040, 2.210, 2.393, 2.634, 2.791, 2.856, 2.899,
        2.865, 3.155, 3.456, 3.649, 3.782, 3.876, 3.876, 3.876, 3.858, 3.757,
        3.652, 3.557, 3.420, 3.373, 3.303, 3.236, 3.189, 3.058, 2.930, 2.825,
        2.753,
    ])

    x = np.linspace(-0.1, 0.1, 361)

    def _smooth(arr, sigma=1.1):
        return gaussian_filter1d(np.interp(x, x_raw, arr), sigma=sigma, mode="nearest")

    return (
        x,
        _smooth(y_alpha, sigma=0.9),
        _smooth(y_beta, sigma=0.9),
        _smooth(y_betap, sigma=0.9),
        _smooth(env_lo, sigma=1.5),
        _smooth(env_hi, sigma=1.5),
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_alpha, c_beta, c_betap, c_band, c_env = _resolve_colors()
    x, y_alpha, y_beta, y_betap, env_lo, env_hi = _build_data()

    fig = plt.figure(figsize=(5.6, 5.85), facecolor="#FFFFFF")
    # 1:1 匹配原图轴区比例 [134..506]/560, [113..469]/585
    ax = fig.add_axes([0.239, 0.193, 0.664, 0.609], facecolor="#FFFFFF")

    # 1. 特征高亮带（最低层）
    ax.axvspan(-0.0108, 0.0108, ymin=0.0, ymax=1.0, facecolor=c_band, edgecolor="none", zorder=1)

    # 2. 不确定性包络阴影（位于高亮带之上、曲线之下）
    ax.fill_between(
        x, env_lo, env_hi, facecolor=c_env, edgecolor="none", zorder=2, alpha=1.0
    )

    # 3. 三条演化光谱曲线（还原原图叠层关系：β′ 下、β 中、α 上）
    ax.plot(x, y_betap, color=c_betap, lw=2.3, solid_capstyle="round", solid_joinstyle="round", label="β′ 态", zorder=3)
    ax.plot(x, y_beta, color=c_beta, lw=2.3, solid_capstyle="round", solid_joinstyle="round", label="β 态", zorder=4)
    ax.plot(x, y_alpha, color=c_alpha, lw=2.3, solid_capstyle="round", solid_joinstyle="round", label="α 态", zorder=5)

    # 调整图例顺序为 α、β、β′
    handles, labels = ax.get_legend_handles_labels()
    order = [2, 1, 0]
    leg = ax.legend(
        [handles[i] for i in order],
        [labels[i] for i in order],
        loc="lower center",
        bbox_to_anchor=(0.5, 1.035),
        ncol=3,
        frameon=False,
        handlelength=1.15,
        handletextpad=0.45,
        columnspacing=1.55,
        fontsize=14.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")

    # 坐标轴范围与刻度
    ax.set_xlim(-0.1, 0.1)
    ax.set_ylim(0.0, 4.0)

    ax.xaxis.set_major_locator(FixedLocator([-0.1, 0.0, 0.1]))
    ax.set_xticklabels(["\u22120.1", "0", "0.1"], fontsize=13.5, color="#1A1A1A")
    ax.xaxis.set_minor_locator(FixedLocator([-0.05, 0.05]))

    ax.yaxis.set_major_locator(FixedLocator([1.0, 2.0, 3.0, 4.0]))
    ax.set_yticklabels(["1.0", "2.0", "3.0", "4.0"], fontsize=13.5, color="#1A1A1A")

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=7.0,
        width=1.1,
        colors="#1A1A1A",
        top=False,
        right=False,
        pad=7,
    )
    ax.tick_params(
        axis="x",
        which="minor",
        direction="in",
        length=6.0,
        width=1.0,
        colors="#1A1A1A",
        top=False,
    )
    ax.tick_params(axis="y", which="minor", left=False, right=False)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.1)
        spine.set_color("#1A1A1A")
        spine.set_zorder(10)

    ax.set_xlabel("偏置电压 (V)", fontsize=15.0, labelpad=11, color="#1A1A1A")
    ax.set_ylabel("归一化微分响应 (a.u.)", fontsize=15.0, labelpad=10, color="#1A1A1A")

    # 左上角图版标签
    fig.text(
        0.072,
        0.922,
        "d",
        fontsize=24,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
