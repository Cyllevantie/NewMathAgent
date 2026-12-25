# -*- coding: utf-8 -*-
"""
d00323: 双曲极化激元交叉波前二维场图（1:1 Nature 风格复刻）
参考图: lib1_02208_p07.png (538x680, ar=0.791)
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


def _build_field(x_grid: np.ndarray, y_grid: np.ndarray) -> np.ndarray:
    """构造点偶极激励下双曲极化激元交叉波前二维实部场强 Re(E_z)。

    物理特征：
      - 群速度包络沿双曲射线 |y| = m_env * |x| (m_env ≈ 0.65) 传播，随距离缓慢展宽并指数衰减；
      - 相位波前沿 |y| = m_phase * |x| (m_phase ≈ 0.76) 振荡，横向波数 k_u 使中心蓝叉在
        r > 2 μm 后与内侧红瓣发生平滑强度交替，外侧呈现对称淡蓝次级条纹；
      - 叠加微弱的有限边界反射干涉波纹，复现全波仿真边缘的轻微周期调制。
    """
    ax = np.abs(x_grid)
    ay = np.abs(y_grid)
    r = np.hypot(x_grid, y_grid)

    # 平滑双曲坐标（保持原点处连续可导的 X 交叉形状）
    eps_p = 0.055
    eps_e = 0.14
    m_phase = 0.755
    m_env = 0.640

    # 横向相位坐标：沿 y = ±m_phase * x 为 0（中心深蓝射线）
    sx_p = np.sqrt(ax ** 2 + eps_p ** 2) - eps_p
    sy_p = np.sqrt(ay ** 2 + eps_p ** 2) - eps_p
    u_phase = sy_p - m_phase * sx_p

    # 横向包络坐标：沿 y = ±m_env * x 为 0（群速度能量通道）
    sx_e = np.sqrt(ax ** 2 + eps_e ** 2) - eps_e
    sy_e = np.sqrt(ay ** 2 + eps_e ** 2) - eps_e
    u_env = sy_e - m_env * sx_e

    # 沿射线随距离缓慢展宽的横向高斯包络（中远场略微收束，突出红瓣与柔化外侧蓝纹）
    width_env = 0.34 + 0.056 * sx_e
    env_transverse = np.exp(-0.5 * (u_env / width_env) ** 2)

    # 径向衰减：近场饱满饱和、远场柔和渐变至淡红/淡紫蓝条纹
    env_radial = np.exp(-0.185 * r) / ((r + 0.56) ** 0.62)

    # 主双曲波前相位（负峰在 u_phase=0 处，正峰在内侧 u_phase ≈ -0.73 μm）
    k_u = 4.28
    phase_shift = np.pi + 0.015 * sx_p
    wave_main = np.cos(k_u * u_phase + phase_shift)

    # 近场深蓝交叉核心增强（平滑衰减，避免 r≈2.5 处出现台阶感）
    core_blue = -0.82 * np.exp(-0.5 * ((u_phase / 0.21) ** 2)) * np.exp(-0.46 * r)
    # 中心交点紧致加厚
    origin_core = -0.32 * np.exp(-0.5 * ((r / 0.28) ** 2))

    # x 轴与 y 轴近场正瓣增强（复现交叉点两侧亮红与上下窄红晕）
    inner_lobe_x = 0.48 * np.exp(-0.5 * ((ay / 0.43) ** 2)) * np.exp(-0.5 * (((ax - 0.78) / 0.62) ** 2))
    inner_lobe_y = 0.22 * np.exp(-0.5 * ((ax / 0.30) ** 2)) * np.exp(-0.5 * (((ay - 0.46) / 0.24) ** 2))

    # 远场微弱有限边界驻波/高频调制（复现 |x|>4.5 处淡红/淡蓝条纹的轻微串珠起伏）
    ripple = 1.0 + 0.14 * np.sin(2.0 * np.pi * (sx_p - 0.15) / 1.55) * np.clip((sx_p - 3.2) / 2.4, 0.0, 1.0)

    # 主波前叠加
    raw_wave = wave_main * env_transverse * env_radial * 1.52
    field = (raw_wave + core_blue + origin_core + inner_lobe_x + inner_lobe_y) * ripple

    # 近场柔和饱和、远场保持原图淡红强于淡蓝的自然衰减特征
    field = np.tanh(field * 0.98) / np.tanh(0.98)
    field = np.where(field < 0, field * (0.98 + 0.12 * np.exp(-0.35 * r)), field * 1.08)
    field = np.clip(field, -1.0, 1.0)

    # 软截断边缘，与原图近边框处淡出效果一致
    edge_fade = np.exp(-((np.maximum(ax - 6.66, 0.0) / 0.28) ** 2))
    edge_fade *= np.exp(-((np.maximum(ay - 5.15, 0.0) / 0.55) ** 2))
    field = np.clip(field * edge_fade, -1.0, 1.0)
    return field


def _get_colormap():
    """默认精确使用蓝-白-红线性发散色图；换色模式下响应 NMA_FIG_CMAP / NMA_FIG_PALETTE。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#FFFFFF", pal[1]], N=512)
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#FFFFFF", pal[1]], N=512)

    # 原图色标精准采样：左 #0404FF -> 中 #FFFFFF -> 右 #FA1407
    return LinearSegmentedColormap.from_list(
        "hphp_bwr",
        [
            (0.00, "#0404FF"),
            (0.25, "#7F7FFF"),
            (0.50, "#FFFFFF"),
            (0.75, "#FD8982"),
            (1.00, "#FA1407"),
        ],
        N=512,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 生成二维规则网格
    n_pts = 561
    lim = 6.95
    xs = np.linspace(-lim, lim, n_pts)
    ys = np.linspace(-lim, lim, n_pts)
    X, Y = np.meshgrid(xs, ys)
    Z = _build_field(X, Y)

    cmap = _get_colormap()

    # 画布尺寸 1:1 匹配原图 538x680 (ar = 0.7912)
    fig = plt.figure(figsize=(5.38, 6.80), facecolor="#FFFFFF")

    # 主图坐标轴精确布局：与原图 bbox (left=0.227, right=0.922, bottom=0.297, top=0.868) 对齐
    ax = fig.add_axes([0.227, 0.297, 0.695, 0.571])
    im = ax.imshow(
        Z,
        origin="lower",
        extent=[-lim, lim, -lim, lim],
        cmap=cmap,
        vmin=-1.0,
        vmax=1.0,
        interpolation="bilinear",
        aspect="auto",
    )

    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ticks = [-6, -4, -2, 0, 2, 4, 6]
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=0.9,
        color="#1A1A1A",
        labelcolor="#1A1A1A",
        labelsize=13.5,
        pad=5.5,
    )

    for spine in ax.spines.values():
        spine.set_color("#1A1A1A")
        spine.set_linewidth(0.85)

    ax.set_xlabel(r"$x$ ($\mu$m)", fontsize=14.0, color="#1A1A1A", labelpad=8.5)
    ax.set_ylabel(r"$y$ ($\mu$m)", fontsize=14.0, color="#1A1A1A", labelpad=7.0)
    ax.set_title(r"波数 $\omega = 900\ \mathrm{cm}^{-1}$", fontsize=14.0, color="#1A1A1A", pad=10.5)

    # 左上角面板标签 f（保持 Nature 原生粗体无衬线风格，与原图位置比例一致）
    fig.text(0.072, 0.906, "f", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="baseline")

    # 底部无边框横向色条（精确匹配原图位置与尺寸）
    cax = fig.add_axes([0.366, 0.116, 0.411, 0.033])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_visible(False)
    cb.set_ticks([])

    # 色条两侧标注 −1 与 1（垂直居中紧贴色条左右）
    fig.text(0.351, 0.1325, "−1", fontsize=14.0, color="#1A1A1A", ha="right", va="center")
    fig.text(0.793, 0.1325, "1", fontsize=14.0, color="#1A1A1A", ha="left", va="center")

    # 色条下方标签：中文化物理术语 + 标准数学符号
    fig.text(0.5715, 0.072, r"场强实部 $\mathrm{Re}(E_z)$", fontsize=14.0, color="#1A1A1A", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
