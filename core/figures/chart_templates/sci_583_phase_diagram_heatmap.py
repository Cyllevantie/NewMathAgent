# -*- coding: utf-8 -*-
"""
d00583: 二维纵向阻值相图热力图（含双放大插图）
1:1 复刻 Nature 物理场相图，全要素纯代码合成与中文化脱敏。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import ConnectionPatch, Polygon, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        cmap = plt.get_cmap(cmap_env).copy()
    else:
        # 严格还原原图色阶：青 -> 蓝 -> 深蓝 -> 黑 -> 深红 -> 红 -> 橙 -> 黄
        stops = [
            (0.000, "#00F6FF"),
            (0.083, "#00A8FF"),
            (0.167, "#0052FF"),
            (0.250, "#0000FB"),
            (0.333, "#0000A5"),
            (0.417, "#000057"),
            (0.500, "#010001"),
            (0.583, "#520000"),
            (0.667, "#A80000"),
            (0.750, "#F70000"),
            (0.833, "#FF4E00"),
            (0.917, "#FFA400"),
            (1.000, "#FFF800"),
        ]
        cmap = LinearSegmentedColormap.from_list("d00583_rxx", stops, N=512)
    cmap.set_bad("#717171")
    return cmap


def _point_in_poly(xg, yg, verts):
    """射线法判定二维网格点是否在多边形内部。"""
    n = len(verts)
    inside = np.zeros(xg.shape, dtype=bool)
    x1, y1 = verts[-1]
    for x2, y2 in verts:
        cond = (y2 > yg) != (y1 > yg)
        # 避免除零
        dy = y1 - y2
        if abs(dy) > 1e-12:
            x_int = (x1 - x2) * (yg - y2) / dy + x2
            inside ^= cond & (xg < x_int)
        x1, y1 = x2, y2
    return inside


def _generate_main_field(nx_dim=720, ny_dim=820, seed=42):
    rng = np.random.default_rng(seed)
    ux = np.linspace(0.0, 1.0, nx_dim)
    uy = np.linspace(0.0, 1.0, ny_dim)
    X, Y = np.meshgrid(ux, uy)

    # 中心沙漏颈部坐标
    x0, y0 = 0.662, 0.505

    # 1) 基础蓝-青色分布（左侧更偏亮青，右侧稍偏深青蓝，靠近中心略升高）
    R = np.full_like(X, 0.145)
    # 左侧渐变
    R += 0.095 * np.exp(-((X - 0.56) / 0.24) ** 2) * (X < x0)
    # 右侧基础偏深
    R += 0.09 * (1.0 / (1.0 + np.exp(-(X - x0) / 0.02)))
    R += 0.14 * np.exp(-((X - 0.72) / 0.14) ** 2) * (1.0 / (1.0 + np.exp(-(X - x0) / 0.015)))
    # 中心左右柔和深蓝过渡带
    R += 0.21 * np.exp(-((X - 0.635) / 0.042) ** 2) * np.exp(-((Y - 0.50) / 0.21) ** 2)
    R += 0.17 * np.exp(-((X - 0.722) / 0.058) ** 2) * np.exp(-((Y - 0.54) / 0.20) ** 2)

    # 2) 从中心点辐射出的细微斜向能带条纹（全部使用平滑过渡，无硬接缝）
    dx = X - x0
    dy = Y - y0
    ang = np.arctan2(dy, dx)
    dist = np.hypot(dx, dy)

    # 左侧上斜射线（明显青/蓝分界）
    w_ul = (1.0 / (1.0 + np.exp((X - 0.52) / 0.03))) * (1.0 / (1.0 + np.exp(-(Y - 0.52) / 0.03)))
    ray_ul1 = np.exp(-((ang - 2.66) / 0.072) ** 2) * w_ul
    ray_ul2 = np.exp(-((ang - 2.38) / 0.062) ** 2) * w_ul
    R += 0.11 * ray_ul1 + 0.075 * ray_ul2
    # 左上深蓝小凹槽/尖峰（靠近 x=0.40..0.52, y=0.66..0.77）
    lobe_ul = np.exp(-((X - 0.445) / 0.055) ** 2 - ((Y - 0.695) / 0.065) ** 2)
    lobe_ul2 = np.exp(-((X - 0.415) / 0.035) ** 2 - ((Y - 0.718) / 0.025) ** 2)
    R += 0.19 * lobe_ul * (1.0 / (1.0 + np.exp((Y - 0.79) / 0.02))) + 0.30 * lobe_ul2
    # 左侧上部宽青色亮带
    cyan_ul = np.exp(-((X - 0.48) / 0.075) ** 2 - ((Y - 0.62) / 0.09) ** 2)
    R -= 0.09 * cyan_ul
    # 左上尖角特征（贴近灰色楔形左缘 x≈0.495, y≈0.768）
    cusp = np.exp(-((X - 0.502) / 0.024) ** 2 - ((Y - 0.762) / 0.022) ** 2)
    R += 0.38 * cusp

    # 左侧下方两条清晰斜向深蓝带
    w_dl = 1.0 / (1.0 + np.exp((Y - 0.43) / 0.03))
    ray_dl1 = np.exp(-((X - (0.37 + 0.38 * Y)) / 0.034) ** 2) * w_dl * (1.0 / (1.0 + np.exp((X - 0.55) / 0.025)))
    ray_dl2 = np.exp(-((X - (0.14 + 0.56 * Y)) / 0.042) ** 2) * w_dl * (1.0 / (1.0 + np.exp((X - 0.42) / 0.025)))
    R += 0.28 * ray_dl1 + 0.22 * ray_dl2

    # 左侧更远区域轻微放射纹理
    fan_left = (0.022 * np.sin(18.0 * ang) + 0.014 * np.sin(37.0 * ang + 0.7)) * (1.0 / (1.0 + np.exp((X - 0.58) / 0.03)))
    R += fan_left * np.clip(dist / 0.35, 0.0, 1.0)

    # 右侧斜向深蓝弧带（全部使用平滑 sigmoid，彻底消除 y=0.50 横向硬切缝）
    w_right = 1.0 / (1.0 + np.exp(-(X - 0.68) / 0.02))
    w_r_up = 1.0 / (1.0 + np.exp(-(Y - 0.48) / 0.05))
    w_r_dn = 1.0 / (1.0 + np.exp((Y - 0.52) / 0.05))
    ray_r1 = np.exp(-((X - (0.80 - 0.20 * (Y - 0.50))) / 0.044) ** 2) * w_right * w_r_up * (1.0 / (1.0 + np.exp((Y - 0.76) / 0.04)))
    ray_r2 = np.exp(-((X - (0.76 + 0.48 * (0.50 - Y))) / 0.052) ** 2) * w_right * w_r_dn
    ray_r3 = np.exp(-((X - (0.82 + 0.36 * (Y - 0.70))) / 0.042) ** 2) * w_right * (1.0 / (1.0 + np.exp(-(Y - 0.63) / 0.04)))
    R += 0.24 * ray_r1 + 0.20 * ray_r2 + 0.14 * ray_r3
    # 右侧小盒附近偏深蓝背景（增强对比）
    R += 0.24 * np.exp(-((X - 0.835) / 0.10) ** 2 - ((Y - 0.73) / 0.10) ** 2)
    # 右上边缘明亮青蓝过渡 & 右侧中下部亮青回落
    R -= 0.075 * np.exp(-((X - 0.92) / 0.08) ** 2 - ((Y - 0.91) / 0.12) ** 2)
    R -= 0.055 * np.exp(-((X - 0.95) / 0.09) ** 2 - ((Y - 0.36) / 0.18) ** 2)
    # 右下边缘青色亮尾
    R -= 0.10 * np.exp(-((X - 0.96) / 0.07) ** 2 - ((Y - 0.11) / 0.08) ** 2)

    # 3) 中央电荷中性点（CNP）双分支高阻脊（黄-橙-红-黑）
    waist = 2.40 * np.exp(-((X - x0) / 0.0115) ** 2 - ((Y - y0) / 0.062) ** 2)
    waist_halo = 0.90 * np.exp(-((X - x0) / 0.024) ** 2 - ((Y - y0) / 0.090) ** 2)
    R = np.maximum(R, waist_halo)
    R = np.maximum(R, waist)

    # 左上短脊（沿上灰楔左缘下段向上微左倾）
    y_ul = np.clip((Y - y0) / 0.175, 0.0, 1.0)
    x_ul_ridge = x0 - 0.039 * y_ul
    ul_env = (1.0 / (1.0 + np.exp(-(Y - (y0 - 0.01)) / 0.01))) * (1.0 / (1.0 + np.exp((Y - 0.682) / 0.012)))
    ul_ridge = ul_env * 2.18 * np.exp(-((X - x_ul_ridge) / 0.0095) ** 2)
    ul_halo = ul_env * 1.28 * np.exp(-((X - x_ul_ridge) / 0.020) ** 2)
    R = np.maximum(R, ul_halo)
    R = np.maximum(R, ul_ridge)

    # 右上主高阻亮黄脊（自颈部向右上方一路冲至顶边）
    x_ur_ridge = x0 + 0.056 * np.clip((Y - y0) / 0.22, 0.0, 1.0) + 0.068 * np.clip((Y - 0.72) / 0.28, 0.0, 1.0)
    ur_width = 0.0105 + 0.014 * np.clip((Y - 0.58) / 0.42, 0.0, 1.0)
    ur_env = 1.0 / (1.0 + np.exp(-(Y - (y0 - 0.01)) / 0.01))
    ur_ridge = ur_env * 2.55 * np.exp(-((X - x_ur_ridge) / ur_width) ** 2)
    ur_dark = ur_env * 1.18 * np.exp(-((X - (x_ur_ridge + 0.024 + 0.008 * np.clip((Y - 0.7) / 0.3, 0.0, 1.0))) / 0.017) ** 2)
    R = np.maximum(R, ur_dark)
    R = np.maximum(R, ur_ridge)

    # 右下细高阻脊（贴着下灰楔右缘）
    x_lr_ridge = x0 + 0.018 * np.clip((y0 - Y) / 0.14, 0.0, 1.0) + 0.068 * np.clip((0.365 - Y) / 0.14, 0.0, 1.0)
    lr_env = (1.0 / (1.0 + np.exp((Y - (y0 + 0.01)) / 0.01))) * (1.0 / (1.0 + np.exp(-(Y - 0.265) / 0.012)))
    lr_ridge = lr_env * 2.32 * np.exp(-((X - x_lr_ridge) / 0.0095) ** 2)
    R = np.maximum(R, lr_ridge)

    # 4) 左下方高阻扇形带（圆润拱顶 + 剧烈横向条纹噪声 + 底部亮青黄斑块）
    x_ll_right = x0 - 0.036 * np.clip((y0 - Y) / 0.50, 0.0, 1.0)
    x_ll_left = 0.542 - 0.128 * np.clip((0.38 - Y) / 0.38, 0.0, 1.0)
    # 拱形顶缘：在 x=0.585 处最高 (0.388)，向左圆滑垂落至 0.315
    y_top_ll = 0.388 - 22.0 * np.maximum(0.582 - X, 0.0) ** 2 - 4.0 * np.maximum(X - 0.595, 0.0) ** 2
    d_left = (X - x_ll_left) / 0.018
    d_right = (x_ll_right + 0.010 - X) / 0.012
    d_top = (y_top_ll - Y) / 0.022
    ll_env = np.clip(np.minimum(np.minimum(d_left, d_right), d_top), 0.0, 1.0)
    # 沿 x 方向的渐变：中间偏右明亮黄橙，左右过渡红黑
    x_frac_ll = np.clip((X - x_ll_left) / np.maximum(x_ll_right - x_ll_left, 1e-4), 0.0, 1.0)
    ll_base = 1.25 + 1.25 * np.exp(-((x_frac_ll - 0.62) / 0.42) ** 2)
    shoulder = 0.55 * np.exp(-((X - 0.568) / 0.034) ** 2 - ((Y - 0.325) / 0.052) ** 2)
    # 更锐利的横向切换噪声条纹
    row_noise_1 = rng.normal(0.0, 1.0, ny_dim)
    row_noise_1 = gaussian_filter(row_noise_1, sigma=0.45)
    row_noise_2 = rng.normal(0.0, 1.0, ny_dim)
    row_noise_2 = gaussian_filter(row_noise_2, sigma=1.6)
    striation = (0.48 * row_noise_1 + 0.30 * row_noise_2)[:, None]
    # 底部亮青色斑块（带黄-青交错碎纹）
    bot_pocket = np.exp(-((X - 0.520) / 0.078) ** 2 - ((Y - 0.018) / 0.044) ** 2)
    pocket_noise = gaussian_filter(rng.normal(0.0, 1.0, (ny_dim, nx_dim)), sigma=(0.7, 3.8))
    ll_val = ll_base + shoulder + striation * (0.38 + 1.15 * np.clip((0.26 - Y) / 0.26, 0.0, 1.0))
    ll_val -= 2.15 * np.clip(bot_pocket + 0.40 * pocket_noise * bot_pocket, 0.0, 1.0)
    # 左侧下缘一条狭窄极亮黄条
    ll_edge_bright = 2.42 * np.exp(-((X - x_ll_right) / 0.0095) ** 2) * (1.0 / (1.0 + np.exp((Y - 0.49) / 0.015)))
    R = np.maximum(R * (1.0 - ll_env) + np.clip(ll_val, 0.0, 2.5) * ll_env, ll_edge_bright)

    # 沿左下高阻带左外缘的狭窄深蓝包边
    left_rim = np.exp(-((X - (x_ll_left - 0.018)) / 0.022) ** 2) * (1.0 / (1.0 + np.exp((Y - 0.36) / 0.025)))
    R += 0.24 * left_rim * (1.0 - ll_env)

    # 5) 左侧 SC1（超导₁）标志性纤细弯曲亮青色水滴形零阻相
    t_sc = np.clip((X - 0.285) / 0.168, -0.2, 1.2)
    # 下缘微向上拱起，右上圆润饱满，左下尖细如弯月/鱼鳍
    y_upper_sc = 0.322 + 0.125 * np.clip(t_sc, 0.0, 1.0) ** 0.55 - 0.028 * np.maximum(t_sc - 0.72, 0.0) ** 2 * 10.0
    y_lower_sc = 0.312 + 0.072 * np.clip(t_sc, 0.0, 1.0) ** 1.15
    sc1_mask = (t_sc > 0.0) & (t_sc < 1.0) & (Y >= y_lower_sc) & (Y <= y_upper_sc)
    sc1_dist = np.abs(Y - 0.5 * (y_upper_sc + y_lower_sc)) / np.maximum(0.5 * (y_upper_sc - y_lower_sc), 1e-4)
    R = np.where(sc1_mask, 0.004 + 0.012 * np.clip(sc1_dist, 0.0, 1.0) ** 4, R)

    # 6) 右侧红框内极细微弱 SC2（超导₂）亮青色斜条纹
    sc2_u = (X - 0.835) * np.cos(np.deg2rad(60.0)) + (Y - 0.732) * np.sin(np.deg2rad(60.0))
    sc2_v = -(X - 0.835) * np.sin(np.deg2rad(60.0)) + (Y - 0.732) * np.cos(np.deg2rad(60.0))
    sc2_streak = np.exp(-((sc2_u) / 0.022) ** 2 - ((sc2_v) / 0.0042) ** 2)
    R -= 0.36 * sc2_streak

    # 7) 叠加微弱真实测量颗粒噪声（保持物理数据质感）
    fine_noise = gaussian_filter(rng.normal(0.0, 0.024, (ny_dim, nx_dim)), sigma=(0.55, 0.65))
    R = np.clip(R + fine_noise, 0.0, 2.48)

    # 8) 上下未测灰色楔形掩膜（严格 1:1 对应原图边界）
    upper_poly = [
        (0.205, 1.05),
        (0.768, 1.05),
        (0.742, 0.855),
        (0.718, 0.735),
        (0.695, 0.655),
        (0.678, 0.605),
        (0.665, 0.562),
        (0.655, 0.592),
        (0.640, 0.642),
        (0.618, 0.685),
        (0.578, 0.722),
        (0.535, 0.752),
        (0.506, 0.762),
        (0.495, 0.778),
        (0.455, 0.808),
        (0.365, 0.878),
        (0.278, 0.946),
        (0.205, 1.005),
    ]
    lower_poly = [
        (0.620, -0.05),
        (1.05, -0.05),
        (1.05, 0.070),
        (0.960, 0.105),
        (0.875, 0.155),
        (0.790, 0.222),
        (0.725, 0.286),
        (0.688, 0.348),
        (0.667, 0.428),
        (0.658, 0.415),
        (0.645, 0.320),
        (0.631, 0.195),
        (0.623, 0.080),
        (0.620, 0.00),
    ]
    mask_upper = _point_in_poly(X, Y, upper_poly)
    mask_lower = _point_in_poly(X, Y, lower_poly)
    R[mask_upper | mask_lower] = np.nan
    return R


def _generate_sc2_inset(n=220, seed=107):
    """生成右上红框放大插图（vmin=0, vmax=1）：红暗左区 + 深蓝右区 + 斜向亮青窄带。"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 1.0, n)
    v = np.linspace(0.0, 1.0, n)
    U, V = np.meshgrid(u, v)

    # 斜向相界（左下 u=0.22 -> 右上 u=0.77）
    u_bound = 0.22 + 0.55 * V
    d = U - u_bound

    # 左侧暗红-黑交错高阻区（0.48~0.68），右侧深蓝低阻区（0.18~0.34）
    left_val = 0.58 + 0.08 * np.exp(-((U - 0.16) / 0.22) ** 2) - 0.09 * np.clip(-d / 0.08, 0.0, 1.0)
    right_val = 0.25 + 0.08 * np.clip(d / 0.45, 0.0, 1.0) - 0.04 * np.exp(-((d - 0.10) / 0.14) ** 2)
    t = 1.0 / (1.0 + np.exp(-d / 0.016))
    Z = left_val * (1.0 - t) + right_val * t

    # 紧贴相界右侧的鲜明斜向青色窄条（SC2）
    along = (V - 0.44) / 0.22
    cross = (d + 0.005) / 0.028
    streak = np.exp(-(cross ** 2)) * np.exp(-(along ** 4))
    Z = Z * (1.0 - 0.96 * streak) + 0.01 * streak

    # 真实实验颗粒纹理与微弱竖斜向扫场噪声
    grain_fine = rng.normal(0.0, 0.068, (n, n))
    grain_streak = gaussian_filter(rng.normal(0.0, 0.105, (n, n)), sigma=(2.8, 0.42))
    Z = np.clip(Z + grain_fine + grain_streak, 0.0, 1.0)
    return Z


def _generate_rt_curve(seed=23):
    """生成右下角插图 R_xx(T) 转变曲线。"""
    rng = np.random.default_rng(seed)
    T = np.linspace(0.0, 400.0, 160)
    # 低温平台接近 0 Ω，约 320 mK 处陡峭转变至 ~358 Ω
    base = 358.0 / (1.0 + np.exp(-(T - 318.0) / 14.5))
    # 平坦区与转变后轻微实测噪声
    noise = rng.normal(0.0, 3.8, size=T.shape)
    noise *= np.where(T < 260.0, 1.15, 0.75)
    R = np.clip(base + noise, -4.0, 390.0)
    R[T < 255.0] = np.clip(R[T < 255.0], 0.0, 16.0)
    return T, R


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()
    pal = get_palette("auto") if (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")) else None
    accent_red = pal[0] if pal else "#EE0000"
    curve_color = pal[1] if pal else "#111111"

    # 原图 904 x 1176 (AR = 0.7687)
    fig = plt.figure(figsize=(6.03, 7.84), dpi=240, facecolor="#FFFFFF")

    # 主图轴框（严格对齐原图留白比例）
    ax = fig.add_axes([0.056, 0.125, 0.888, 0.772])
    ax.set_facecolor("#717171")

    x_min, x_max = -1.91, 0.97
    y_min, y_max = -1.0, 1.0
    R = _generate_main_field()
    ax.imshow(
        R,
        origin="lower",
        extent=[x_min, x_max, y_min, y_max],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=2.45,
        interpolation="bilinear",
        zorder=1,
    )

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5])
    ax.set_xticklabels(["−1.5", "−1.0", "−0.5", "0", "0.5"], fontsize=13, color="#111111")
    ax.set_yticks([-0.90, -0.45, 0.0, 0.45, 0.90])
    ax.set_yticklabels([])
    ax.tick_params(axis="both", which="major", direction="in", length=6.0, width=0.9, color="#111111", pad=5)
    for sp in ax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.9)

    ax.set_xlabel(r"载流子密度 $n_{\mathrm{e}}\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=13.5, color="#111111", labelpad=8)

    # 左上子图编号 c
    fig.text(0.055, 0.946, "c", fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left")

    # 归一化坐标转数据坐标助手
    def n2d(nx, ny):
        return x_min + nx * (x_max - x_min), y_min + ny * (y_max - y_min)

    # 顶部主色条（R_xx, 0..2.45 kΩ）
    cax = fig.add_axes([0.788, 0.910, 0.156, 0.020])
    grad = np.linspace(0.0, 2.45, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=2.45, extent=[0.0, 2.45, 0.0, 1.0])
    cax.set_yticks([])
    cax.set_xticks([0.0, 1.0, 2.0])
    cax.set_xticklabels(["0", "1", "2"], fontsize=12.5, color="#111111")
    cax.xaxis.tick_top()
    cax.tick_params(axis="x", which="major", direction="out", length=0.0, pad=4)
    for sp in cax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.8)
    fig.text(0.778, 0.920, r"阻值 $R_{xx}$ (kΩ)", fontsize=12.5, color="#111111", ha="right", va="center")

    # 主图 SC2 小红框
    rx0, ry0 = n2d(0.772, 0.681)
    rw = 0.127 * (x_max - x_min)
    rh = 0.102 * (y_max - y_min)
    small_box = Rectangle((rx0, ry0), rw, rh, fill=False, edgecolor=accent_red, linewidth=2.0, zorder=8)
    ax.add_patch(small_box)

    # 右上 SC2 放大插图
    # 转换为 figure 坐标（与主轴严格对应）
    ax_pos = ax.get_position()
    def n2f(nx, ny):
        return ax_pos.x0 + nx * ax_pos.width, ax_pos.y0 + ny * ax_pos.height

    bx0, by0 = n2f(0.547, 0.728)
    bw = 0.190 * ax_pos.width
    bh = 0.184 * ax_pos.height
    ax_zoom = fig.add_axes([bx0, by0, bw, bh])
    Z_inset = _generate_sc2_inset()
    ax_zoom.imshow(Z_inset, origin="lower", aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="nearest")
    ax_zoom.set_xticks([])
    ax_zoom.set_yticks([])
    for sp in ax_zoom.spines.values():
        sp.set_color(accent_red)
        sp.set_linewidth(2.0)

    # 放大连接线（从放大框右上下角连向小红框左上下角）
    con_top = ConnectionPatch(
        xyA=(1.0, 1.0), coordsA=ax_zoom.transAxes,
        xyB=(rx0, ry0 + rh), coordsB=ax.transData,
        color=accent_red, linewidth=1.8, zorder=7,
    )
    con_bot = ConnectionPatch(
        xyA=(1.0, 0.0), coordsA=ax_zoom.transAxes,
        xyB=(rx0, ry0), coordsB=ax.transData,
        color=accent_red, linewidth=1.8, zorder=7,
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)

    # 放大插图顶部小色条（0..1），置于灰楔内部、留足与顶部边框的间距
    cb2_x0, cb2_y0 = n2f(0.562, 0.924)
    cax2 = fig.add_axes([cb2_x0, cb2_y0, 0.145 * ax_pos.width, 0.024 * ax_pos.height])
    grad2 = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax2.imshow(grad2, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, extent=[0.0, 1.0, 0.0, 1.0])
    cax2.set_yticks([])
    cax2.set_xticks([0.0, 1.0])
    cax2.set_xticklabels(["0", "1"], fontsize=11.5, color="#111111")
    cax2.xaxis.tick_top()
    cax2.tick_params(axis="x", which="major", direction="out", length=0.0, pad=2.5)
    for sp in cax2.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.8)

    # 右下角 R_xx(T) 转变曲线插图（白底黑框，位于右下灰楔内）
    ix0, iy0 = n2f(0.735, 0.095)
    iw = 0.146 * ax_pos.width
    ih = 0.118 * ax_pos.height
    ax_rt = fig.add_axes([ix0, iy0, iw, ih])
    ax_rt.set_facecolor("#FFFFFF")
    T_data, R_data = _generate_rt_curve()
    ax_rt.plot(T_data, R_data, color=curve_color, linewidth=1.35)
    ax_rt.set_xlim(0.0, 405.0)
    ax_rt.set_ylim(-15.0, 415.0)
    ax_rt.set_xticks([0, 300])
    ax_rt.set_xticklabels(["0", "300"], fontsize=10.5, color="#111111")
    ax_rt.set_yticks([0, 300])
    ax_rt.set_yticklabels(["0", "300"], fontsize=10.5, color="#111111")
    ax_rt.tick_params(axis="both", which="major", direction="in", length=3.0, width=0.8, color="#111111", pad=2.5)
    ax_rt.set_xlabel(r"温度 $T$ (mK)", fontsize=10.5, color="#111111", labelpad=2.0)
    ax_rt.set_ylabel(r"$R_{xx}$ (Ω)", fontsize=10.5, color="#111111", labelpad=1.5)
    for sp in ax_rt.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.85)

    # 白色标注与箭头：超导_1 指向水滴区，超导_2 指向小红框内斜条纹（mathtext 下标零缺字）
    sc1_tip = n2d(0.415, 0.392)
    sc1_tail = n2d(0.745, 0.232)
    ax.annotate(
        "",
        xy=sc1_tip,
        xytext=sc1_tail,
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.35, mutation_scale=12, shrinkA=2, shrinkB=2),
        zorder=9,
    )
    sc1_tx, sc1_ty = n2d(0.460, 0.416)
    ax.text(sc1_tx, sc1_ty, r"超导$_1$", fontsize=12.0, fontweight="bold", color="#FFFFFF", va="center", ha="left", zorder=10)

    sc2_tip = n2d(0.842, 0.738)
    sc2_tail = n2d(0.910, 0.785)
    ax.annotate(
        "",
        xy=sc2_tip,
        xytext=sc2_tail,
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.35, mutation_scale=11, shrinkA=2, shrinkB=2),
        zorder=9,
    )
    sc2_tx, sc2_ty = n2d(0.916, 0.800)
    ax.text(sc2_tx, sc2_ty, r"超导$_2$", fontsize=12.0, fontweight="bold", color="#FFFFFF", va="bottom", ha="center", zorder=10)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
