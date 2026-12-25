# -*- coding: utf-8 -*-
"""
d00198: 二维反射率伪彩场叠加极值轨迹曲线（Nature Nanotechnology 风格）
复刻对象: lib1_04743_m03.png (面板 d)
核心元素:
  - 横轴: 有效折射率 n_2 ∈ [1.0, 2.3]
  - 纵轴: 有效折射率 n_1 ∈ [1.0, 2.2]
  - 二维场: 反射率 (dB), 范围 [-30, 0], 默认 inferno 连续色图
  - 叠加曲线: 极小反射率轨迹 R_min (白色实线 + 白色公式标注)
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colormap():
    """默认严格复刻原图 inferno 色图；换色环境变量启用时自动切换。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        colors = get_palette("auto")
        if len(colors) >= 2:
            return LinearSegmentedColormap.from_list("nma_custom_seq", colors[:6], N=256)
    return plt.get_cmap("inferno")


def _build_rmin_curve(n2_vals: np.ndarray) -> np.ndarray:
    """构建极小反射率轨迹 n_1(n_2)，保留左侧拐点与平滑起伏。"""
    # 主体平滑控制点 (n2 >= 1.092)
    ctrl_n2 = np.array([
        1.092, 1.135, 1.185, 1.215, 1.260, 1.315, 1.375, 1.430, 1.500,
        1.565, 1.625, 1.675, 1.715, 1.775, 1.845, 1.920, 1.985, 2.025,
        2.065, 2.100, 2.138, 2.185, 2.240, 2.300,
    ])
    ctrl_n1 = np.array([
        1.088, 1.052, 1.028, 1.024, 1.045, 1.102, 1.158, 1.177, 1.179,
        1.210, 1.268, 1.307, 1.317, 1.292, 1.236, 1.182, 1.166, 1.192,
        1.278, 1.398, 1.448, 1.428, 1.378, 1.320,
    ])
    interp = PchipInterpolator(ctrl_n2, ctrl_n1)

    n1_vals = np.empty_like(n2_vals)
    left_mask = n2_vals <= ctrl_n2[0]
    # 左侧从 (1.0, 1.0) 近线性上升至拐点 (1.092, 1.088)
    t = (n2_vals[left_mask] - 1.0) / (ctrl_n2[0] - 1.0)
    n1_vals[left_mask] = 1.0 + 0.088 * t
    n1_vals[~left_mask] = interp(n2_vals[~left_mask])
    return n1_vals


def _gauss2d(X, Y, x0, y0, sx, sy, theta=0.0):
    """旋转二维高斯核，用于构造局域谐振暗谷与亮斑。"""
    ct, st = np.cos(theta), np.sin(theta)
    dx = X - x0
    dy = Y - y0
    xr = ct * dx + st * dy
    yr = -st * dx + ct * dy
    return np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _compute_reflectance_field(N2: np.ndarray, N1: np.ndarray) -> np.ndarray:
    """
    构造连续光滑的二维反射率场 R(n_2, n_1) [dB]，
    融合微弯干涉条纹（类双层薄膜/波导拍频响应）与局域相位相消暗谷。
    """
    # 轻微左弯的横向相位（上部条纹随 n1 升高微向左偏移）
    bend = 0.062 * (N1 - 1.35) + 0.018 * (N1 - 1.35) ** 2
    phi = 2.0 * np.pi * (N2 + bend - 1.135) / 0.365

    # 整体偏暖橘红的柔和基底（贴合原图 upper-mid 约 -8 ~ -12 dB 色域）
    base = -9.9 + 1.15 * (N2 - 1.55) - 0.55 * np.clip(N1 - 1.72, 0.0, 1.0)
    # 柔和低对比干涉条纹（原图上部橙/玫红过渡柔和，无刺眼亮黄条纹）
    ridge = np.cos(phi)
    fringe_db = 1.65 * ridge - 0.55 * (1.0 - ridge) ** 2 * 0.35

    R = base + fringe_db

    # 暖橘高反射瓣（集中在中部与右下方，避免过曝到浅黄）
    R += 1.05 * _gauss2d(N2, N1, 1.16, 1.50, 0.14, 0.36, theta=0.10)
    R += 1.15 * _gauss2d(N2, N1, 1.51, 1.54, 0.16, 0.38, theta=0.10)
    R += 1.35 * _gauss2d(N2, N1, 1.86, 1.58, 0.15, 0.42, theta=0.10)
    R += 1.55 * _gauss2d(N2, N1, 1.82, 1.08, 0.14, 0.18, theta=0.06)
    R += 1.45 * _gauss2d(N2, N1, 1.50, 1.05, 0.14, 0.12, theta=0.04)
    R += 2.35 * _gauss2d(N2, N1, 2.25, 1.09, 0.12, 0.25, theta=0.08)
    R += 1.25 * _gauss2d(N2, N1, 2.22, 1.62, 0.13, 0.36, theta=0.12)

    # 左侧与中部柔和暗干涉谷（偏玫红-洋红，对比度克制）
    R -= 3.8 * _gauss2d(N2, N1, 1.01, 1.72, 0.055, 0.52, theta=0.08)
    R -= 2.3 * _gauss2d(N2, N1, 1.33, 1.60, 0.068, 0.40, theta=0.09)
    R -= 2.1 * _gauss2d(N2, N1, 1.68, 1.66, 0.066, 0.38, theta=0.09)
    # 右侧贯穿上下的清晰紫色暗带 (n2 ~ 2.09 -> 1.98)
    trough_x = 2.085 - 0.115 * (N1 - 1.48) - 0.012 * (N1 - 1.48) ** 2
    trough_env = np.exp(-0.5 * ((N2 - trough_x) / 0.044) ** 2) * (
        0.58 + 0.42 * np.tanh((N1 - 1.18) / 0.14)
    )
    R -= 6.8 * trough_env

    # 沿着极小反射率轨迹 R_min 附近的柔和凹槽背景
    rmin_y = _build_rmin_curve(N2)
    valley_band = np.exp(-0.5 * ((N1 - rmin_y) / 0.062) ** 2)
    R -= 3.0 * valley_band

    # 关键局域深黑相消谐振谷 (贴近原图尺寸与锐度)
    # 1) 左上角斜向深黑长谷
    R -= 21.5 * _gauss2d(N2, N1, 1.185, 2.162, 0.060, 0.025, theta=-0.70)
    R -= 6.8 * _gauss2d(N2, N1, 1.245, 2.085, 0.058, 0.045, theta=-0.52)

    # 2) 左边缘偏下深暗斑
    R -= 18.0 * _gauss2d(N2, N1, 0.992, 1.168, 0.032, 0.082, theta=-0.08)
    R -= 4.2 * _gauss2d(N2, N1, 1.075, 1.045, 0.085, 0.065, theta=0.40)

    # 3) 左下底边深黑谷
    R -= 18.5 * _gauss2d(N2, N1, 1.228, 1.006, 0.046, 0.038, theta=0.18)
    R -= 5.8 * _gauss2d(N2, N1, 1.275, 1.072, 0.052, 0.046, theta=0.45)

    # 4) 中左暗谷带 (平台下方)
    R -= 14.2 * _gauss2d(N2, N1, 1.430, 1.160, 0.060, 0.040, theta=0.12)
    R -= 8.8 * _gauss2d(N2, N1, 1.545, 1.180, 0.055, 0.046, theta=0.22)

    # 5) 中央暗谷 (位于 R_min 峰下方)
    R -= 14.5 * _gauss2d(N2, N1, 1.662, 1.300, 0.046, 0.050, theta=0.35)
    R -= 5.6 * _gauss2d(N2, N1, 1.615, 1.235, 0.042, 0.040, theta=0.42)

    # 6) 中右下方深黑谷 (紧邻 n2=2.0)
    R -= 17.5 * _gauss2d(N2, N1, 2.012, 1.150, 0.038, 0.048, theta=-0.16)

    # 7) 右侧主峰尖端处锐利的深黑水滴谷
    R -= 21.5 * _gauss2d(N2, N1, 2.106, 1.468, 0.026, 0.056, theta=-0.16)
    R -= 6.5 * _gauss2d(N2, N1, 2.092, 1.395, 0.030, 0.046, theta=0.06)

    # 8) 最右下角沿曲线的轻微阴影过渡
    R -= 3.8 * _gauss2d(N2, N1, 2.265, 1.345, 0.056, 0.038, theta=-0.52)

    # 上方左边缘略微压暗以贴近原图色调
    R -= 3.4 * _gauss2d(N2, N1, 1.045, 2.165, 0.085, 0.130, theta=-0.25)

    return np.clip(R, -30.0, 0.0)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 计算高分辨率二维反射率场
    n2_min, n2_max = 1.0, 2.3
    n1_min, n1_max = 1.0, 2.2
    n2_grid = np.linspace(n2_min, n2_max, 520)
    n1_grid = np.linspace(n1_min, n1_max, 480)
    N2, N1 = np.meshgrid(n2_grid, n1_grid)
    R_db = _compute_reflectance_field(N2, N1)

    # 计算极小反射率轨迹
    n2_curve = np.linspace(n2_min, n2_max, 450)
    n1_curve = _build_rmin_curve(n2_curve)

    cmap = _resolve_colormap()

    # 画布尺寸精确匹配原图纵横比 (754/631 = 1.195)
    fig = plt.figure(figsize=(6.28, 5.26), dpi=240, facecolor="#FFFFFF")

    # 主图区（与 1.3:1.2 物理长宽比一致）
    ax = fig.add_axes([0.190, 0.170, 0.595, 0.655])
    ax.set_aspect("equal", adjustable="box")

    im = ax.imshow(
        R_db,
        origin="lower",
        extent=[n2_min, n2_max, n1_min, n1_max],
        cmap=cmap,
        vmin=-30.0,
        vmax=0.0,
        interpolation="bicubic",
        aspect="equal",
        zorder=1,
    )

    # 叠加白色极小反射率曲线 R_min
    ax.plot(
        n2_curve,
        n1_curve,
        color="#FFFFFF",
        linewidth=2.8,
        solid_capstyle="round",
        solid_joinstyle="round",
        clip_on=True,
        zorder=3,
    )

    # 白色公式标注 R_min
    ax.text(
        1.686,
        1.356,
        r"$R_{\mathrm{min}}$",
        color="#FFFFFF",
        fontsize=12.5,
        ha="center",
        va="bottom",
        zorder=4,
    )

    # 坐标轴范围、刻度与标签
    ax.set_xlim(n2_min, n2_max)
    ax.set_ylim(n1_min, n1_max)
    ax.set_xticks([1.0, 1.5, 2.0])
    ax.set_yticks([1.0, 1.5, 2.0])
    ax.set_xticklabels(["1.0", "1.5", "2.0"], fontsize=11.5, color="#1A1A1A")
    ax.set_yticklabels(["1.0", "1.5", "2.0"], fontsize=11.5, color="#1A1A1A")

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, pad=5, color="#1A1A1A")

    # 仅保留左、下两条坐标轴框线（贴合原图）
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.set_xlabel(r"有效折射率 $n_2$", fontsize=13.0, color="#111111", labelpad=8)
    ax.set_ylabel(r"有效折射率 $n_1$", fontsize=13.0, color="#111111", labelpad=8)

    # 与主图严密对齐的色条（位于主图右侧）
    pos = ax.get_position()
    cax = fig.add_axes([pos.x1 + 0.022, pos.y0, 0.025, pos.height])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0, -5, -10, -15, -20, -25, -30])
    cbar.set_ticklabels(["0", "−5", "−10", "−15", "−20", "−25", "−30"])
    cbar.ax.tick_params(direction="out", length=4.0, width=0.75, pad=4, labelsize=11.0, colors="#1A1A1A")
    cbar.outline.set_linewidth(0.75)
    cbar.outline.set_edgecolor("#1A1A1A")
    cbar.set_label("反射率 (dB)", fontsize=13.0, color="#111111", rotation=270, labelpad=19)

    # 面板编号 d（左上角粗体，紧贴主图上方对齐原图）
    fig.text(
        0.048,
        pos.y1 + 0.015,
        "d",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
