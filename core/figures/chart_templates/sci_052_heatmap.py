# -*- coding: utf-8 -*-
"""
二维拓扑能带色散伪彩谱热图（1:1 复刻 Nature 面板 e）
原图参考：lib1_01219_m07.png (515×509, ar=1.012)
支持环境变量 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse

# 兼容导入 NewMathAgent 公共配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    """默认 100% 忠实原图深靛蓝—铜棕—明黄伪彩谱带，环境变量存在时实时换色。"""
    default_cmap_stops = [
        (0.00, "#FFFFFF"),
        (0.10, "#F4F5F9"),
        (0.22, "#DCDFE9"),
        (0.35, "#9BA2C0"),
        (0.47, "#4F578E"),
        (0.57, "#1F265A"),
        (0.66, "#33376F"),
        (0.74, "#8E3B26"),
        (0.82, "#C85A1D"),
        (0.91, "#F2B60C"),
        (1.00, "#FFEC00"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("topo_indigo_gold", default_cmap_stops, N=512)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            cmap = plt.get_cmap(cmap_env)
        except Exception:
            cmap = get_colormap() if get_colormap is not None else default_cmap
    else:
        cmap = default_cmap

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
        except Exception:
            pal = ["#33376F", "#656DA0", "#EFC811", "#B15836"]
        use_custom_pal = True
    else:
        pal = ["#33376F", "#656DA0", "#EFC811", "#B15836", "#8D92B3"]
        use_custom_pal = False

    return cmap, pal, use_custom_pal


def _smooth_step(x, edge, width):
    return 0.5 * (1.0 + np.tanh((x - edge) / width))


def _synthesize_spectral_map(nx=640, ny=640):
    """合成高分辨率二维表面拓扑能带色散谱函数 A(k_a, E)。"""
    k = np.linspace(-0.10, 0.10, nx)
    E = np.linspace(-30.0, 70.0, ny)
    K, EE = np.meshgrid(k, E)
    u = np.abs(K)

    # ------------------------------------------------------------------
    # 1. W 型高亮度拓扑边界态色散曲线 E_edge(k)（光滑三次样条）
    # ------------------------------------------------------------------
    # 锚点精细对齐原图：中心回升至 -7，双极小值在 (0.020, -17.5)，
    # 上升支穿过 (0.0385, 0), (0.048, 20), (0.055, 40), (0.061, 60), (0.064, 70)
    xp = np.array([0.0, 0.006, 0.012, 0.0195, 0.027, 0.0335, 0.0388, 0.0445, 0.0495, 0.0552, 0.0608, 0.0642, 0.072])
    ep = np.array([-7.2, -9.8, -14.2, -17.6, -14.0, -6.5, 0.5, 11.2, 22.8, 40.0, 60.0, 72.0, 102.0])
    # 奇偶对称边界条件确保 k=0 处零斜率平滑
    edge_interp = CubicSpline(xp, ep, bc_type=((1, 0.0), "natural"))
    E_edge = edge_interp(u)

    # 反向映射：给定能量 E 对应的边界态外壁波矢位置 u_edge(E)
    e_inv_idx = ep >= -17.5
    u_edge_of_E = PchipInterpolator(
        np.array([-17.6, -14.0, -6.5, 0.5, 11.2, 22.8, 40.0, 60.0, 72.0]),
        np.array([0.0195, 0.027, 0.0335, 0.0388, 0.0445, 0.0495, 0.0552, 0.0608, 0.0642]),
    )
    u_edge_wall = u_edge_of_E(np.clip(EE, -17.6, 72.0))

    # 计算垂直到边界态曲线的视觉归一化距离（x 跨度 0.20, y 跨度 100 -> 1:500）
    dE_dk = edge_interp.derivative()(u)
    slope_scale = np.sqrt(1.0 + (dE_dk * 0.0020) ** 2)
    dist_edge = (EE - E_edge) / slope_scale

    # 边界态线宽与亮度随能量连续演变：
    # 谷底 (E < 5)：饱满 bright yellow 核心 + 柔和橙红/深靛渐变包络
    # 上升支 (E > 15)：收窄锐化，峰值由明黄平滑过渡至铜红/橙棕（0.76~0.83）
    upper_t = _smooth_step(EE, 12.0, 15.0)
    k_fade_center = _smooth_step(u, 0.0072, 0.0038)
    edge_peak = k_fade_center * (1.00 - 0.21 * upper_t)
    gamma_edge = 2.05 - 0.92 * upper_t

    # 单一平滑高斯—洛伦兹复合轮廓，彻底消除外侧阶跃灰晕
    core = np.exp(-0.5 * (dist_edge / (gamma_edge * 0.68)) ** 2)
    tail = np.exp(-0.5 * (dist_edge / (gamma_edge * 1.48)) ** 2)
    A_edge = edge_peak * (0.68 * core + 0.34 * tail)

    # ------------------------------------------------------------------
    # 2. 下方中央体带锥（k ∈ [-0.021, 0.021], E ∈ [-30, -6.5]）
    # ------------------------------------------------------------------
    w_low = 0.0035 + 0.0175 * np.maximum((-6.5 - EE) / 23.5, 0.0) ** 0.90
    inside_low = _smooth_step(w_low - u, 0.0, 0.0022) * _smooth_step(-6.2 - EE, 0.0, 2.2)
    A_low = 0.56 * inside_low * (0.62 + 0.38 * np.clip((-6.2 - EE) / 22.0, 0.0, 1.0))
    # 顶点柔和淡蓝光晕
    halo_low = 0.18 * np.exp(-0.5 * ((EE + 5.8 + 820.0 * u) / 4.2) ** 2) * np.exp(-(u / 0.017) ** 2)
    # 底部两侧极微弱淡蓝肩部（原图 k≈±0.036, E≈-28 处）
    shoulder_low = 0.18 * np.exp(-0.5 * ((u - 0.035) / 0.0075) ** 2) * np.exp(-0.5 * ((EE + 30.0) / 8.0) ** 2)

    # ------------------------------------------------------------------
    # 3. 上方中央 V 型体态连续谱（顶点 (0, 14)，两侧淡蓝平滑展开，E>49 处收窄）
    # ------------------------------------------------------------------
    ep_cen = np.array([12.0, 15.0, 23.0, 33.0, 42.0, 48.8, 55.5, 62.0, 72.0])
    wp_cen = np.array([0.000, 0.005, 0.0125, 0.0215, 0.0295, 0.0332, 0.0278, 0.0245, 0.0222])
    cen_interp = PchipInterpolator(ep_cen, wp_cen)
    w_cen = np.where(EE >= 12.0, cen_interp(np.clip(EE, 12.0, 72.0)), -1.0)
    # 边缘平滑柔化（上部边缘锐利、底尖柔和）
    edge_soft_cen = 0.0014 + 0.0022 * np.exp(-np.maximum(EE - 13.0, 0.0) / 14.0)
    mask_cen = _smooth_step(w_cen - u, 0.0, edge_soft_cen) * _smooth_step(EE - 14.2, 0.0, 2.5)
    depth_cen = np.clip((EE - 13.0) / 48.0, 0.0, 1.0)
    A_cen = mask_cen * (0.25 + 0.19 * depth_cen ** 0.85)
    # 在凹口两侧 (E ≈ 32~55) 略微加深靛蓝层次感
    rim_cen = np.exp(-0.5 * ((w_cen - u) / 0.0055) ** 2) * mask_cen * _smooth_step(EE - 28.0, 0.0, 8.0)
    A_cen += 0.09 * rim_cen

    # ------------------------------------------------------------------
    # 4. 上方两侧伴随体带翼（紧密贴合边界态内壁，在 VHS 处收腰并与边界态无缝衔接）
    # ------------------------------------------------------------------
    ep_wl = np.array([15.0, 21.0, 30.0, 41.0, 48.8, 55.5, 62.0, 72.0])
    wp_wl = np.array([0.047, 0.0435, 0.0385, 0.0362, 0.0348, 0.0402, 0.0452, 0.0502])
    wl_interp = PchipInterpolator(ep_wl, wp_wl)
    u_wing_l = np.where(EE >= 15.0, wl_interp(np.clip(EE, 15.0, 72.0)), 1.0)
    # 右边界直接贴紧边界态曲线，确保无白缝
    u_wing_r = u_edge_wall + 0.0002

    mask_wing = (
        _smooth_step(u - u_wing_l, 0.0, 0.0013)
        * _smooth_step(u_wing_r - u, 0.0, 0.0013)
        * _smooth_step(EE - 18.0, 0.0, 3.0)
    )
    grad_wing = np.clip((u - u_wing_l) / np.maximum(u_wing_r - u_wing_l, 0.004), 0.0, 1.0)
    A_wing = mask_wing * (0.36 + 0.24 * grad_wing ** 1.05)
    # 内侧凹口锐边轻微加强深靛
    notch_rim = np.exp(-0.5 * ((u - u_wing_l) / 0.0015) ** 2) * mask_wing * _smooth_step(EE - 35.0, 0.0, 5.0)
    A_wing += 0.13 * notch_rim

    # ------------------------------------------------------------------
    # 5. 双范霍夫奇点 / 鞍点奇点（VHSs）高亮铜橙弯曲竖脊
    # ------------------------------------------------------------------
    # 微呈向内弯曲的括号弧形（贴合原图左右对称 `(` `)` 特征）
    dE_vhs = EE - 49.0
    curve_offset = 0.000045 * (dE_vhs ** 2)
    du_vhs = (u - 0.0338) - curve_offset
    A_vhs = 0.87 * np.exp(-0.5 * ((du_vhs / 0.00135) ** 2 + (dE_vhs / 3.1) ** 2))
    A_vhs_halo = 0.48 * np.exp(-0.5 * ((du_vhs / 0.0032) ** 2 + (dE_vhs / 4.8) ** 2))

    # ------------------------------------------------------------------
    # 6. 柔和光滑合成所有分量（零硬阶跃伪影）
    # ------------------------------------------------------------------
    # 体带背景层
    spec_bg = np.maximum.reduce([A_low + halo_low + shoulder_low, A_cen, A_wing])
    # 叠加 VHS 鞍点奇点及其靛蓝过渡颈部
    spec = np.maximum(spec_bg, np.maximum(A_vhs_halo, A_vhs))
    # 平滑叠加边界态主谱带（直接以连续亮度融合，外部无缝衰减至纯白 0.0）
    spec = np.maximum(spec, A_edge)
    # 在边缘内侧紧贴处柔和加强深靛衬底（无分离重影，增强明黄—深靛自然过渡）
    inner_contrast = (
        0.44
        * np.exp(-0.5 * ((dist_edge - 1.15 * gamma_edge) / (1.05 * gamma_edge)) ** 2)
        * _smooth_step(EE, -18.0, 4.0)
        * _smooth_step(u, 0.011, 0.004)
        * _smooth_step(26.0 - EE, 0.0, 12.0)
    )
    spec = np.maximum(spec, inner_contrast)

    # 在中心 k=0 下方尖端压低一点避免过亮发橙
    center_damp = 1.0 - 0.35 * np.exp(-(u / 0.0075) ** 2) * np.exp(-((EE + 6.5) / 4.5) ** 2)
    spec = np.clip(spec * center_damp, 0.0, 1.0)

    # 返回参考边界态脊线
    rk = np.linspace(0.014, 0.064, 160)
    rE = edge_interp(rk)
    return k, E, spec, rk, rE


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    cmap, pal, use_custom_pal = _resolve_colors_and_cmap()
    k, E, spec, rk, rE = _synthesize_spectral_map(nx=640, ny=640)

    # 匹配原图 515×509 (ar=1.012) 的近似正方形画布
    fig = plt.figure(figsize=(4.6, 4.55), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.23, 0.18, 0.68, 0.69])

    ax.imshow(
        spec,
        origin="lower",
        extent=[k[0], k[-1], E[0], E[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )

    # 仅在自定义调色盘时叠加细脊线以直观响应调色盘切换；默认与原图 1:1 无额外干扰线
    if use_custom_pal:
        ax.plot(rk, rE, color=pal[0], lw=0.8, alpha=0.45, ls="-")
        ax.plot(-rk, rE, color=pal[0], lw=0.8, alpha=0.45, ls="-")

    # 坐标范围与刻度（精准复刻原图：x ∈ [-0.1, 0.1], y ∈ [-30, 70]）
    ax.set_xlim(-0.10, 0.10)
    ax.set_ylim(-30.0, 70.0)
    ax.set_xticks([-0.1, 0.0, 0.1])
    ax.set_xticklabels([r"$-0.1$", "0", "0.1"], fontsize=11.5, color="#111111")
    ax.set_yticks([0, 60])
    ax.set_yticklabels(["0", "60"], fontsize=11.5, color="#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.9, colors="#111111", pad=5)

    ax.set_xlabel(r"波矢 $k_a$ ($2\pi/a$)", fontsize=12, color="#111111", labelpad=7)
    ax.set_ylabel(r"能量 $E$ (meV)", fontsize=12, color="#111111", labelpad=7)

    # 四边 crisp 细黑框
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    # 顶部简洁中文标题与 Nature 风格小写面板标号 e
    fig.text(0.055, 0.905, "e", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#000000", family="Arial")
    fig.text(0.57, 0.916, "二维拓扑能带色散伪彩谱", fontsize=11.0, fontweight="normal", ha="center", va="center", color="#1A1A1A")

    # ------------------------------------------------------------------
    # 双范霍夫奇点（VHSs）白色虚线正圆与对称箭头
    # ------------------------------------------------------------------
    circle_r_x = 0.0089
    circle_r_y = circle_r_x * 500.0
    for cx in (-0.0340, 0.0340):
        ell = Ellipse(
            (cx, 49.0),
            width=2.0 * circle_r_x,
            height=2.0 * circle_r_y,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=1.15,
            linestyle=(0, (1.2, 1.2)),
            zorder=6,
        )
        ax.add_patch(ell)

    # 中央白色标注 + 双箭头
    ax.text(
        0.0, 56.4, "奇点",
        fontsize=10.5, color="#FFFFFF", fontweight="normal",
        ha="center", va="center", zorder=7,
    )
    ax.annotate(
        "", xy=(-0.0254, 52.0), xytext=(-0.0112, 55.6),
        arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=8.5),
        zorder=7,
    )
    ax.annotate(
        "", xy=(0.0254, 52.0), xytext=(0.0112, 55.6),
        arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=8.5),
        zorder=7,
    )

    # 左侧空白区黑色「边界态」标签（对应原图 Edge）
    edge_label_color = pal[0] if use_custom_pal else "#111111"
    ax.text(-0.068, -6.5, "边界态", fontsize=11.0, color=edge_label_color, ha="center", va="center", zorder=6)

    # ------------------------------------------------------------------
    # 右下角内嵌竖直伪彩色条（Low -> High，极简细黑框无刻度）
    # ------------------------------------------------------------------
    cax = fig.add_axes([0.805, 0.285, 0.026, 0.165])
    cb_grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(cb_grad, origin="lower", aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0)
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.8)
    cax.text(0.5, 1.09, "高", transform=cax.transAxes, fontsize=10.5, ha="center", va="bottom", color="#111111")
    cax.text(0.5, -0.09, "低", transform=cax.transAxes, fontsize=10.5, ha="center", va="top", color="#111111")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
