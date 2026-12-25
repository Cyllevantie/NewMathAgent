# -*- coding: utf-8 -*-
"""d00078: 双联三维耦合势能曲面与交互响应地形图 (1:1 复刻 Nat Methods 风格).

默认配色 100% 忠实原图（薄荷绿 + 珊瑚红），并完整支持通过环境变量
NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

# 兼容导入 NewMathAgent 统一配色钩子
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette

# 全局中文字体与数学排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hx), dtype=np.float64)


def _shade_surface(
    Z: np.ndarray,
    base_rgb: np.ndarray,
    light_rgb: np.ndarray,
    dark_rgb: np.ndarray,
    dx: float,
    dy: float,
    light_dir: tuple[float, float, float] = (0.78, -0.32, 0.54),
    view_dir: tuple[float, float, float] = (-0.52, -0.78, 0.28),
    cmap: matplotlib.colors.Colormap | None = None,
    use_cmap_only: bool = False,
) -> np.ndarray:
    """用强对比 Blinn-Phong 光照还原原图左侧深影、右侧通透高光的立体质感."""
    dz_dy, dz_dx = np.gradient(Z, dy, dx)
    nx = -dz_dx
    ny = -dz_dy
    nz = np.ones_like(Z)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx /= norm
    ny /= norm
    nz /= norm

    lv = np.array(light_dir, dtype=np.float64)
    lv /= np.linalg.norm(lv)
    vv = np.array(view_dir, dtype=np.float64)
    vv /= np.linalg.norm(vv)
    hv = lv + vv
    hv /= np.linalg.norm(hv)

    ndotl = np.clip(nx * lv[0] + ny * lv[1] + nz * lv[2], 0.0, 1.0)
    # 轻微天顶环境光
    ambient = 0.08 + 0.14 * np.clip(nz, 0.0, 1.0)
    # 轻度半高光，使峰顶更圆润丝滑
    spec = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0.0, 1.0) ** 18

    z_min, z_max = float(Z.min()), float(Z.max())
    z_norm = (Z - z_min) / (z_max - z_min + 1e-12)

    shade = ambient + 0.78 * (ndotl ** 0.95) + 0.10 * z_norm
    shade = np.clip(shade, 0.0, 1.0)

    if cmap is not None and use_cmap_only:
        albedo = cmap(np.clip(0.06 + 0.90 * z_norm, 0.0, 1.0))[..., :3]
        dark_col = albedo * 0.34
        light_col = np.clip(albedo * 1.18 + 0.10, 0.0, 1.0)
        rgb = dark_col + (light_col - dark_col) * shade[..., None]
    else:
        t = shade[..., None]
        low_t = np.clip(t / 0.54, 0.0, 1.0)
        high_t = np.clip((t - 0.54) / 0.46, 0.0, 1.0)
        rgb = (
            dark_rgb * (1.0 - low_t)
            + base_rgb * low_t * (1.0 - high_t)
            + light_rgb * high_t
        )

    rgb = rgb + (0.20 * spec[..., None]) * (1.0 - rgb * 0.38)
    rgb = np.clip(rgb, 0.0, 1.0)

    rgba = np.ones((Z.shape[0], Z.shape[1], 4), dtype=np.float64)
    rgba[..., :3] = rgb
    return rgba


def _gaussian(
    X: np.ndarray, Y: np.ndarray,
    cx: float, cy: float,
    sx: float, sy: float,
    amp: float, theta: float = 0.0,
) -> np.ndarray:
    dx = X - cx
    dy = Y - cy
    ct, st = np.cos(theta), np.sin(theta)
    xr = ct * dx + st * dy
    yr = -st * dx + ct * dy
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _build_local_coupling_surface(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """左图：多峰崎岖的局部耦合势能地形（1:1 复刻原图 Hydrogen bonding 轮廓）.

    视角 azim=-126°, elev=15°：
      (-1, -1) -> 前下角点
      (-1, +1) -> 左侧角点
      (+1, -1) -> 右侧角点
      (+1, +1) -> 后上角点
    """
    Z = np.full_like(X, 0.11)
    # 主中心尖峰（显著高于两侧峰，挺拔锐利，右侧受光最亮）
    Z += _gaussian(X, Y, -0.05, -0.10, 0.22, 0.22, 0.84, theta=0.12)
    # 左侧高耸侧峰（略微内收，使最左缘平滑垂落而非悬空卷起）
    Z += _gaussian(X, Y, -0.58, 0.52, 0.21, 0.24, 0.68, theta=-0.18)
    # 主峰右后方尖峰（从主峰右上肩部探出）
    Z += _gaussian(X, Y, 0.12, 0.72, 0.19, 0.21, 0.58, theta=0.12)
    # 最右侧独立小尖峰
    Z += _gaussian(X, Y, 0.76, -0.16, 0.15, 0.18, 0.34, theta=0.10)
    # 前下方小波浪隆起（前缘柔和起伏）
    Z += _gaussian(X, Y, -0.44, -0.70, 0.22, 0.18, 0.18, theta=-0.12)
    # 右前侧浅鞍连接中心峰与右小峰
    Z += _gaussian(X, Y, 0.36, 0.04, 0.26, 0.22, 0.12, theta=0.10)
    # 左侧峰与中心峰之间的深凹谷
    Z -= _gaussian(X, Y, -0.54, -0.02, 0.24, 0.24, 0.12)
    Z -= _gaussian(X, Y, -0.02, -0.76, 0.28, 0.22, 0.08)
    # 边角自然收低贴近基准网格
    Z -= _gaussian(X, Y, -0.92, 0.88, 0.28, 0.28, 0.08)
    Z -= _gaussian(X, Y, 0.74, -0.82, 0.26, 0.22, 0.05)
    # 细微有机起伏
    Z += 0.012 * np.sin(2.8 * X + 0.4) * np.cos(2.3 * Y - 0.2)
    return Z


def _build_global_synergy_surface(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """右图：高耸平滑的全局协同势能单峰穹顶（1:1 复刻原图 Solvation energy 轮廓）."""
    Z = np.full_like(X, 0.07)
    # 主峰（比左图主峰明显更高，峰顶圆润饱满）
    Z += _gaussian(X, Y, 0.08, 0.14, 0.36, 0.38, 1.06, theta=0.12)
    # 左后方自然延伸肩脊，左侧暗部轮廓贴合原图
    Z += _gaussian(X, Y, -0.32, 0.20, 0.28, 0.30, 0.25, theta=-0.22)
    # 前下裙摆与右侧裙摆的细微有机波动
    Z += _gaussian(X, Y, -0.30, -0.66, 0.26, 0.20, 0.04, theta=0.12)
    Z += _gaussian(X, Y, 0.46, -0.40, 0.28, 0.22, 0.06, theta=-0.12)
    Z += _gaussian(X, Y, 0.56, 0.20, 0.26, 0.26, 0.09, theta=0.18)
    # 前角轻轻贴近基准面
    Z -= _gaussian(X, Y, -0.78, -0.76, 0.34, 0.28, 0.04)
    Z += 0.010 * np.cos(2.5 * X - 0.3) * np.sin(2.2 * Y + 0.2)
    return Z


def _draw_base_grid(ax, z_base: float, line_color: str = "#706F6C") -> None:
    """在势能曲面下方绘制极简 3×3 虚线基准网格与向内短刻度."""
    ticks = np.linspace(-1.0, 1.0, 4)
    for t in ticks:
        is_edge = abs(abs(t) - 1.0) < 1e-6
        lw = 0.55 if is_edge else 0.48
        alpha = 0.72 if is_edge else 0.58
        ls = (0, (3.2, 2.0)) if is_edge else (0, (2.2, 1.8))
        ax.plot([t, t], [-1.0, 1.0], [z_base, z_base], color=line_color, lw=lw, ls=ls, alpha=alpha, zorder=1)
        ax.plot([-1.0, 1.0], [t, t], [z_base, z_base], color=line_color, lw=lw, ls=ls, alpha=alpha, zorder=1)

    # 沿左前与右前两条外边缘绘制细微向内刻度线
    tick_len = 0.075
    for t in ticks[1:-1]:
        ax.plot([t, t], [-1.0, -1.0 + tick_len], [z_base, z_base], color="#4E4D4B", lw=0.65, alpha=0.85, zorder=2)
        ax.plot([-1.0, -1.0 + tick_len], [t, t], [z_base, z_base], color="#4E4D4B", lw=0.65, alpha=0.85, zorder=2)


def _derive_shades(hex_color: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """根据任意主题主色推导协调的暗部 / 中间调 / 亮部 RGB."""
    base = _hex_to_rgb(hex_color)
    h, s, v = mcolors.rgb_to_hsv(base)
    dark = mcolors.hsv_to_rgb((h, min(1.0, s * 1.18 + 0.08), max(0.16, v * 0.36)))
    mid = mcolors.hsv_to_rgb((h, min(1.0, s * 1.05), max(0.30, v * 0.80)))
    light = mcolors.hsv_to_rgb((h, max(0.18, s * 0.55), min(1.0, v * 1.14 + 0.10)))
    return dark, mid, light


def _setup_3d_axes(ax, z_base: float, z_top: float) -> None:
    # 接近正交投影，还原原图紧凑不畸变的菱形透视
    ax.set_proj_type("ortho")
    ax.view_init(elev=18, azim=-126)
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-1.02, 1.02)
    ax.set_zlim(z_base - 0.03, z_top)
    ax.set_box_aspect((1.0, 1.0, 0.74))
    ax.computed_zorder = False
    ax.set_axis_off()
    ax.patch.set_alpha(0.0)


def main() -> None:
    env_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    env_cmap_name = (os.environ.get("NMA_FIG_CMAP") or "").strip()

    if env_palette:
        pal = get_palette("auto")
        c_left_hex = pal[0]
        c_right_hex = pal[1] if len(pal) > 1 else pal[0]
        left_dark, left_mid, left_light = _derive_shades(c_left_hex)
        right_dark, right_mid, right_light = _derive_shades(c_right_hex)
    else:
        # 100% 忠实原图采样的薄荷绿与珊瑚红三阶明暗色（暗影更深邃饱满）
        left_dark = _hex_to_rgb("#2C562D")
        left_mid = _hex_to_rgb("#5EB85E")
        left_light = _hex_to_rgb("#9DFF9D")

        right_dark = _hex_to_rgb("#682B2E")
        right_mid = _hex_to_rgb("#D86667")
        right_light = _hex_to_rgb("#FF8E8E")

    use_cmap_only = bool(env_cmap_name)
    active_cmap = None
    if env_cmap_name:
        try:
            active_cmap = plt.get_cmap(env_cmap_name)
        except Exception:
            active_cmap = get_colormap()

    n = 160
    u = np.linspace(-1.0, 1.0, n)
    X, Y = np.meshgrid(u, u)
    du = float(u[1] - u[0])

    Z_left = _build_local_coupling_surface(X, Y)
    Z_right = _build_global_synergy_surface(X, Y)

    # 基准网格位于表面裙摆正下方，留出清晰悬浮间隙
    z_base = -0.09
    z_top = 1.15

    # 右前上方主光源，使每座山峰左侧呈深影、右侧呈明快高光
    rgba_left = _shade_surface(
        Z_left, left_mid, left_light, left_dark, du, du,
        light_dir=(0.76, -0.32, 0.56),
        view_dir=(-0.56, -0.78, 0.26),
        cmap=active_cmap, use_cmap_only=use_cmap_only,
    )
    rgba_right = _shade_surface(
        Z_right, right_mid, right_light, right_dark, du, du,
        light_dir=(0.74, -0.30, 0.60),
        view_dir=(-0.56, -0.78, 0.26),
        cmap=active_cmap, use_cmap_only=use_cmap_only,
    )

    # 严格匹配原图纵横比 761 x 400 (ar = 1.9025)
    fig = plt.figure(figsize=(7.61, 4.00), dpi=240, facecolor="#FFFFFF")

    # 双 3D 坐标轴严格控制在 [0, 1] 画布内，精确锁定原图 1.903 纵横比
    ax_left = fig.add_axes([-0.030, 0.220, 0.560, 0.800], projection="3d")
    ax_right = fig.add_axes([0.470, 0.220, 0.560, 0.800], projection="3d")

    _setup_3d_axes(ax_left, z_base, z_top)
    _setup_3d_axes(ax_right, z_base, z_top)

    _draw_base_grid(ax_left, z_base)
    _draw_base_grid(ax_right, z_base)

    ax_left.plot_surface(
        X, Y, Z_left,
        facecolors=rgba_left,
        rstride=1, cstride=1,
        linewidth=0, edgecolor="none",
        antialiased=False, shade=False,
        zorder=10,
    )
    ax_right.plot_surface(
        X, Y, Z_right,
        facecolors=rgba_right,
        rstride=1, cstride=1,
        linewidth=0, edgecolor="none",
        antialiased=False, shade=False,
        zorder=10,
    )

    # 子图标题与底部采样量注记（常规字重，零 findfont 警告）
    fig.text(0.252, 0.240, "局部耦合势能", ha="center", va="center", fontsize=17.5, color="#141414")
    fig.text(0.748, 0.240, "全局协同势能", ha="center", va="center", fontsize=17.5, color="#141414")
    fig.text(
        0.500, 0.085,
        r"~$10^{6}$–$10^{7}$ 采样构型",
        ha="center", va="center",
        fontsize=16.5, color="#141414",
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00078.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
