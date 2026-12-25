# -*- coding: utf-8 -*-
"""
d00396 — 多波段系外行星凌星光变曲线与拟合残差图 (Nature Fig.1 1:1 复刻)
纯 NumPy / Matplotlib 独立脚本，零外部数据依赖，支持主题换色钩子。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 原图精确采样 9 波段渐变色（由短波深青蓝渐变至长波暗酒红）
_DEFAULT_BAND_COLORS = [
    "#005F73",
    "#0A9396",
    "#94D2BD",
    "#E9D8A6",
    "#EE9B00",
    "#CA6702",
    "#BB3E03",
    "#AE2012",
    "#9B2226",
]


def _resolve_band_colors(n_bands: int) -> list:
    """默认严格使用原图精确配色；检测到换色环境变量时切换至主题色板/色图。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= n_bands:
            return pal[:n_bands]
        if len(pal) >= 2:
            cm = LinearSegmentedColormap.from_list("nma_theme_ramp", pal, N=256)
            return [cm(v) for v in np.linspace(0.0, 1.0, n_bands)]
        return [pal[0]] * n_bands

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return [cm(v) for v in np.linspace(0.08, 0.92, n_bands)]

    return list(_DEFAULT_BAND_COLORS[:n_bands])


def _circle_overlap_fraction(z: np.ndarray, p: float) -> np.ndarray:
    """两圆（星盘半径 1，行星半径 p）中心距 z 时的精确几何遮挡面积分数。"""
    occ = np.zeros_like(z, dtype=float)
    full = z <= (1.0 - p)
    occ[full] = p * p
    partial = (z > np.abs(1.0 - p)) & (z < (1.0 + p))
    if np.any(partial):
        zp = z[partial]
        k0 = np.arccos(np.clip((p * p + zp * zp - 1.0) / (2.0 * p * zp), -1.0, 1.0))
        k1 = np.arccos(np.clip((1.0 - p * p + zp * zp) / (2.0 * zp), -1.0, 1.0))
        sq = np.maximum(0.0, (-zp + p + 1.0) * (zp + p - 1.0) * (zp - p + 1.0) * (zp + p + 1.0))
        area = p * p * k0 + k1 - 0.5 * np.sqrt(sq)
        occ[partial] = area / np.pi
    return occ


def _transit_model(t: np.ndarray, p: float, t_half: float, b: float, u1: float, u2: float) -> np.ndarray:
    """带温和二次临边昏暗近似的平滑凌星相对通量模型。"""
    # 沿轨道弦长投影的归一化星面中心距 z(t)
    t_contact = t_half * np.sqrt(max(0.0, (1.0 + p) ** 2 - b * b))
    x_proj = (t / t_contact) * np.sqrt(max(0.0, (1.0 + p) ** 2 - b * b))
    z = np.sqrt(x_proj * x_proj + b * b)

    occ = _circle_overlap_fraction(z, p)
    # 以局部遮挡位置中心距近似二次临边昏暗权重，并做总通量归一化
    mu = np.sqrt(np.maximum(0.0, 1.0 - np.clip(z, 0.0, 1.0) ** 2))
    norm = 1.0 - u1 / 3.0 - u2 / 6.0
    ld_factor = (1.0 - u1 * (1.0 - mu) - u2 * (1.0 - mu) ** 2) / norm
    return 1.0 - occ * ld_factor


def _baseline_ramp(t: np.ndarray, amp_fast: float, tau_fast: float, slope: float) -> np.ndarray:
    """模拟中红外探测器观测初期的指数弛豫与微弱线性基线漂移。"""
    t0 = t - t[0]
    return amp_fast * np.exp(-t0 / tau_fast) + slope * t0


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202404604)

    # 9 个波段参数：（波长标签，残差 ppm 标签，偏移量，ppm 数值，深度 Rp/Rs，临边昏暗 u1, u2，初期漂移参数）
    bands = [
        ("5.125 ± 0.125 μm", "889 ppm\n(1.12×)",   1.000,  889, 0.1462, 0.11, 0.08, ( 0.0055, 0.48,  0.00000)),
        ("5.875 ± 0.125 μm", "1,030 ppm\n(1.12×)", 0.970, 1030, 0.1456, 0.10, 0.07, ( 0.0052, 0.50, -0.00008)),
        ("6.625 ± 0.125 μm", "1,429 ppm\n(1.14×)", 0.940, 1429, 0.1452, 0.09, 0.06, ( 0.0050, 0.55, -0.00005)),
        ("7.375 ± 0.125 μm", "1,461 ppm\n(1.13×)", 0.910, 1461, 0.1448, 0.08, 0.06, ( 0.0046, 0.62,  0.00000)),
        ("8.125 ± 0.125 μm", "2,002 ppm\n(1.16×)", 0.880, 2002, 0.1458, 0.07, 0.05, ( 0.0044, 0.68, -0.00004)),
        ("8.875 ± 0.125 μm", "2,125 ppm\n(1.40×)", 0.850, 2125, 0.1450, 0.06, 0.05, ( 0.0038, 0.72, -0.00005)),
        ("9.625 ± 0.125 μm", "2,505 ppm\n(1.14×)", 0.820, 2505, 0.1445, 0.05, 0.04, ( 0.0022, 0.85, -0.00010)),
        ("10.375 ± 0.125 μm","3,132 ppm\n(1.15×)", 0.782, 3132, 0.1445, 0.04, 0.04, (-0.0012, 0.55, -0.00005)),
        ("11.125 ± 0.125 μm","4,299 ppm\n(1.13×)", 0.730, 4299, 0.1440, 0.03, 0.03, (-0.0078, 0.95,  0.00060)),
    ]

    n_bands = len(bands)
    colors = _resolve_band_colors(n_bands)

    # 观测时间序列（覆盖 -4.5 h 至 +3.35 h，共 1420 个等间隔采样点）
    n_pts = 1420
    t = np.linspace(-4.50, 3.35, n_pts)
    t_half = 1.255  # 凌星半宽基准时间尺度（对应首末接触约 ±1.41 h，全凌约 ±0.97 h）
    b_impact = 0.28

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(11.2, 7.69), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.058, right=0.924, top=0.968, bottom=0.082, wspace=0.50)

    for idx, (wl_label, ppm_label, offset, ppm_val, rp_rs, u1, u2, ramp_cfg) in enumerate(bands):
        col = colors[idx]
        amp_fast, tau_fast, slope = ramp_cfg

        # 与原图视觉散度一致：单帧未分箱噪声标准差按 ppm 等比例放大
        sigma = 0.00192 * (ppm_val / 889.0)
        # 误差棒长度略高于点分散度（低信噪比长波端误差帘幕感更明显）
        err_base = sigma * (1.05 + 0.025 * idx)
        yerr = err_base * rng.uniform(0.92, 1.10, size=n_pts)

        # 生成含基线弛豫的平滑模型曲线
        flux_tr = _transit_model(t, rp_rs, t_half, b_impact, u1 + 0.04, u2 + 0.02)
        baseline = _baseline_ramp(t, amp_fast, tau_fast, slope)
        # 让第 8 波段初期呈极轻微拱形（与原图 10.375 μm 一致）
        if idx == 7:
            t0 = t - t[0]
            baseline = -0.0012 * np.exp(-t0 / 0.35) + 0.0011 * np.exp(-((t + 3.2) / 1.5) ** 2) - 0.00012 * t0
            baseline -= np.mean(baseline[t > 1.5]) - 0.0022
        elif idx == 8:
            # 11.125 μm 左侧显著向上弛豫，凌星底部及右侧趋于平缓微升
            t0 = t - t[0]
            baseline = -0.0072 * np.exp(-t0 / 1.10) + 0.00048 * t0 + 0.0056
        else:
            baseline += 0.0012

        model_y = offset + (flux_tr - 1.0) + baseline
        resid = rng.normal(0.0, sigma, size=n_pts)
        # 在第 6 波段（8.875 μm，1.40×）引入极轻微的红噪声起伏，还原实测特征
        if idx == 5:
            red = 0.0009 * np.sin(2.0 * np.pi * t / 1.35 + 0.7) + 0.0006 * np.cos(2.0 * np.pi * t / 0.62)
            resid = resid * 0.96 + red
        data_y = model_y + resid

        # 面板 a：误差棒 + 散点（适度饱满的误差帘幕层次）+ 粗黑拟合曲线
        err_alpha = 0.42 if idx < 7 else (0.38 if idx == 7 else 0.34)
        pt_alpha = 0.72 if idx < 7 else 0.66
        ax_a.errorbar(
            t,
            data_y,
            yerr=yerr,
            fmt="o",
            color=col,
            ecolor=col,
            markersize=3.2,
            markeredgewidth=0.0,
            elinewidth=1.25 if idx < 7 else 1.45,
            capsize=0,
            alpha=err_alpha,
            zorder=2 + idx * 0.01,
        )
        ax_a.scatter(
            t,
            data_y,
            s=12.5,
            color=col,
            alpha=pt_alpha,
            edgecolors="none",
            zorder=2.5 + idx * 0.01,
            rasterized=False,
        )
        ax_a.plot(t, model_y, color="#000000", linewidth=2.55, solid_capstyle="round", zorder=20)

        # 右侧波长标注紧跟基线末端水平对齐
        label_y_a = float(np.mean(model_y[-80:]))
        ax_a.text(
            3.60,
            label_y_a,
            wl_label,
            ha="left",
            va="center",
            fontsize=9.3,
            color="#111111",
            clip_on=False,
        )

        # 面板 b：无误差棒彩色散点残差 + 右侧 ppm / 噪声倍比标注
        resid_center = offset if idx != 7 else 0.780
        ax_b.scatter(
            t,
            resid_center + resid,
            s=14.5,
            color=col,
            alpha=0.95,
            edgecolors="none",
            zorder=3,
        )
        ax_b.text(
            3.60,
            resid_center,
            ppm_label,
            ha="left",
            va="center",
            fontsize=9.2,
            linespacing=1.18,
            color="#111111",
            clip_on=False,
        )

    # 统一双面板坐标轴样式（Nature 极简开放式左下轴）
    y_ticks = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 1.00]
    x_ticks = [-4, -2, 0, 2]

    for ax, ylabel, panel_tag in [
        (ax_a, "归一化通量 + 偏移量", "a"),
        (ax_b, "残差 + 偏移量", "b"),
    ]:
        ax.set_xlim(-4.70, 3.72)
        ax.set_ylim(0.672, 1.022)
        ax.set_xticks(x_ticks)
        ax.set_yticks(y_ticks)
        ax.set_yticklabels([f"{v:.2f}" for v in y_ticks], fontsize=9.8, color="#111111")
        ax.set_xticklabels([f"{v:d}" if v >= 0 else f"−{abs(v):d}" for v in x_ticks], fontsize=9.8, color="#111111")

        ax.set_xlabel("距凌星中点时间 (h)", fontsize=10.5, labelpad=6, color="#111111")
        ax.set_ylabel(ylabel, fontsize=10.5, labelpad=6, color="#111111")

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")
        ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.9, colors="#111111")

        ax.text(
            -0.165,
            1.006,
            panel_tag,
            transform=ax.transAxes,
            fontsize=13.5,
            fontweight="bold",
            ha="left",
            va="top",
            color="#000000",
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
