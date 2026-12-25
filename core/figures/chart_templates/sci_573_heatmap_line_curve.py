# -*- coding: utf-8 -*-
"""
d00573: 地壳黏度高程演化剖面与地形曲线 (3×3 多阶段物理场演化对照图)
纯代码独立复刻脚本 — numpy / scipy / matplotlib / PIL only
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.cm import ScalarMappable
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
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["xtick.major.width"] = 0.75
plt.rcParams["ytick.major.width"] = 0.75
plt.rcParams["xtick.major.size"] = 4.0
plt.rcParams["ytick.major.size"] = 4.0


# ---------------------------------------------------------------------------
# 配色与主题换色钩子
# ---------------------------------------------------------------------------
def resolve_theme():
    """默认精确还原原图色板；环境变量触发主题换色时显著切换配色。"""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    visc_stops = [
        "#FAFAFA", "#DBDBDA", "#CAC7BD", "#C2BDA4", "#BAB185",
        "#B29F69", "#AC8F61", "#A9825E", "#A5755B", "#A26759",
        "#9D5855", "#93454B", "#813137", "#6B1D20", "#510407",
    ]
    elev_stops = [
        "#08369B", "#1951A6", "#2269B0", "#297FBA", "#3496C3",
        "#47ADCD", "#62C4D4", "#87D9D7", "#A9E7D2", "#C5EABD",
        "#D1E09C", "#D0CA72", "#C6AE4F", "#BA9437", "#AD7B27",
    ]

    cmap_visc = mcolors.LinearSegmentedColormap.from_list("visc_ref", visc_stops, N=512)
    cmap_elev = mcolors.LinearSegmentedColormap.from_list("elev_ref", elev_stops, N=512)
    moho_color = "#00BFFF"
    line_colors = ["#E69F00", "#4D4D4D", "#009E73"]

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            line_colors = [pal[0], pal[2], pal[1]]
            moho_color = pal[3]
            cmap_visc = mcolors.LinearSegmentedColormap.from_list(
                "visc_theme", ["#F7F7F7", pal[4 % len(pal)], pal[1], pal[0]], N=512
            )

    if env_cmap:
        cmap_elev = plt.get_cmap(env_cmap)
        if not (env_pal or env_custom):
            cmap_visc = plt.get_cmap(env_cmap).reversed()

    return cmap_visc, cmap_elev, moho_color, line_colors


# ---------------------------------------------------------------------------
# 多尺度域扭曲噪声与物理场生成
# ---------------------------------------------------------------------------
def fbm_2d(rng, ny, nx, octaves):
    """生成指定各向异性平滑核的多八度高斯随机场，零外部依赖。"""
    acc = np.zeros((ny, nx), dtype=np.float64)
    w_sum = 0.0
    for sy, sx, w in octaves:
        n = rng.standard_normal((ny, nx))
        f = gaussian_filter(n, sigma=(sy, sx), mode="reflect")
        std = f.std()
        if std > 1e-12:
            f = f / std
        acc += w * f
        w_sum += w
    return acc / max(w_sum, 1e-12)


def fbm_1d(rng, nx, octaves):
    """生成一维多尺度平滑随机扰动。"""
    acc = np.zeros(nx, dtype=np.float64)
    w_sum = 0.0
    for sx, w in octaves:
        n = rng.standard_normal(nx)
        f = gaussian_filter(n, sigma=sx, mode="reflect")
        std = f.std()
        if std > 1e-12:
            f = f / std
        acc += w * f
        w_sum += w
    return acc / max(w_sum, 1e-12)


def build_elevation_field(stage_idx, x, y, seed):
    """
    构造 2D 表面高程场 E(y, x) (单位: km)，呈现张裂谷—两侧隆起肩部的三阶段演化：
    - stage 0 (1.4 百万年): 浅槽初现，微弱肩部抬升，沿 Y 方向呈条带状起伏
    - stage 1 (2.1 百万年): 中央不对称深槽加深，东侧陡坡与双侧隆起明显
    - stage 2 (2.7 百万年): 宽深主裂谷与编织状内部断块，东缘主边界断层陡崖突出
    """
    rng = np.random.default_rng(seed)
    nx, ny = len(x), len(y)
    X, Y = np.meshgrid(x, y)

    # 沿 Y 方向拉伸的编织状/扭曲断层纹理（含更细的高频编织脊槽）
    warp_x = fbm_2d(rng, ny, nx, [(36.0, 20.0, 1.0), (14.0, 8.0, 0.58), (5.5, 3.0, 0.30)])
    warp_y = fbm_2d(rng, ny, nx, [(24.0, 12.0, 1.0), (9.0, 4.5, 0.48)])
    braid_coarse = fbm_2d(rng, ny, nx, [(30.0, 4.2, 1.0), (12.0, 2.2, 0.72)])
    braid_fine = fbm_2d(rng, ny, nx, [(7.5, 1.25, 1.0), (3.0, 0.65, 0.70)])
    braid_micro = fbm_2d(rng, ny, nx, [(3.5, 0.6, 1.0), (1.8, 0.35, 0.65)])
    plain_tex = fbm_2d(rng, ny, nx, [(16.0, 20.0, 1.0), (5.0, 7.0, 0.45)])
    # 用于剖面曲线的细小断裂微锯齿
    micro_x = fbm_1d(rng, nx, [(1.6, 1.0), (0.65, 0.65)])

    # 沿 Y 方向轻微蜿蜒的裂谷中轴偏移
    yn = Y / 256.0
    if stage_idx == 0:
        center_shift = 2.5 * np.sin(1.5 * np.pi * yn + 0.6) + 5.8 * warp_x
        Xw = X - center_shift
        half_w = 34.0

        valley_mask = 0.5 * (1.0 - np.tanh((np.abs(Xw) - half_w) / 6.2))
        trough = -1.45 * valley_mask * (1.0 + 0.22 * np.tanh(Xw / 18.0))
        sub_horst = 0.92 * np.exp(-((Xw + 1.0 - 4.0 * warp_y) / 9.5) ** 2) * valley_mask
        sub_graben_l = -0.62 * np.exp(-((Xw + 20.0) / 8.0) ** 2)
        sub_graben_r = -0.72 * np.exp(-((Xw - 16.0) / 8.5) ** 2)

        shoulder_l = 0.52 * np.exp(-((Xw + 46.0) / 18.0) ** 2) + 0.22 * np.exp(-((Xw + 40.0) / 7.5) ** 2)
        shoulder_r = 0.48 * np.exp(-((Xw - 44.0) / 20.0) ** 2) + 0.20 * np.exp(-((Xw - 38.0) / 8.0) ** 2)
        far_swell = 0.12 * np.exp(-(Xw / 135.0) ** 2)

        ridge_tex = valley_mask * (0.48 * braid_coarse + 0.34 * braid_fine + 0.16 * braid_micro)
        flank_tex = (1.0 - valley_mask) * (0.14 * braid_coarse + 0.10 * plain_tex + 0.08 * braid_fine)
        elev = trough + sub_horst + sub_graben_l + sub_graben_r + shoulder_l + shoulder_r + far_swell + ridge_tex + flank_tex
        elev += 0.08 * np.sin(0.9 * np.pi * yn + 0.4) * np.exp(-(Xw / 55.0) ** 2)
        elev += 0.07 * micro_x[None, :] * (0.4 + 0.6 * valley_mask)

    elif stage_idx == 1:
        center_shift = -2.8 * np.sin(1.35 * np.pi * yn - 0.5) + 5.2 * warp_x
        Xw = X - center_shift

        left_edge = -46.0 + 3.2 * np.sin(2.1 * np.pi * yn + 0.3)
        right_edge = 26.0 + 3.5 * np.sin(1.6 * np.pi * yn - 0.8)
        s_left = 0.5 * (1.0 + np.tanh((Xw - left_edge) / 5.2))
        s_right = 0.5 * (1.0 - np.tanh((Xw - right_edge) / 3.6))
        valley_mask = s_left * s_right

        tilt_floor = np.clip((Xw - left_edge) / (right_edge - left_edge), 0.0, 1.0)
        floor_depth = -1.75 - 2.65 * (tilt_floor ** 1.35)
        trough = valley_mask * floor_depth

        # 谷内西侧断块阶梯与中央偏斜编织脊（避免整块单调深蓝）
        inner_step = 1.65 * np.exp(-((Xw + 18.0 - 5.5 * warp_y) / 9.2) ** 2) * valley_mask
        inner_ridge = 0.85 * np.exp(-((Xw + 0.5 - 6.0 * braid_coarse) / 5.8) ** 2) * valley_mask
        inner_deep = -0.95 * np.exp(-((Xw - 16.0 - 3.5 * warp_y) / 7.8) ** 2) * valley_mask

        sh_l_mask = 0.5 * (1.0 - np.tanh((Xw - left_edge) / 5.2))
        sh_r_mask = 0.5 * (1.0 + np.tanh((Xw - right_edge) / 3.6))
        shoulder_l = sh_l_mask * (1.75 * np.exp(-((Xw - (left_edge - 7.0)) / 42.0) ** 2)
                                  + 0.72 * np.exp(-((Xw - (left_edge - 3.5)) / 10.0) ** 2))
        shoulder_r = sh_r_mask * (2.15 * np.exp(-((Xw - (right_edge + 5.5)) / 36.0) ** 2)
                                  + 0.95 * np.exp(-((Xw - (right_edge + 3.5)) / 8.5) ** 2))

        ridge_env = np.exp(-((Xw + 8.0) / 52.0) ** 2)
        braid_var = (0.88 * braid_coarse + 0.68 * braid_fine + 0.34 * braid_micro) * valley_mask
        shoulder_var = (0.34 * braid_coarse + 0.22 * braid_fine) * (1.0 - valley_mask) * ridge_env
        bg_var = 0.08 * plain_tex * (1.0 - ridge_env)

        y_trend = -0.30 * np.tanh(yn * 1.1) * valley_mask - 0.14 * yn * np.exp(-((Xw - 22.0) / 18.0) ** 2)
        north_boost = 0.62 * np.exp(-((yn - 0.5) / 0.55) ** 2) * np.exp(-((Xw - 33.0) / 15.0) ** 2)

        elev = (trough + inner_step + inner_ridge + inner_deep
                + shoulder_l + shoulder_r + braid_var + shoulder_var
                + bg_var - y_trend + north_boost)
        elev -= 0.14 * np.exp(-(np.abs(Xw) / 205.0) ** 2) * (1.0 - ridge_env)
        elev += 0.10 * micro_x[None, :] * (0.3 + 0.7 * ridge_env)

    else:
        center_shift = -3.8 * np.sin(1.4 * np.pi * yn + 0.25) + 5.8 * warp_x
        Xw = X - center_shift

        left_edge = -54.0 + 3.8 * np.sin(2.0 * np.pi * yn - 0.4)
        right_edge = 36.0 + 3.6 * np.sin(1.7 * np.pi * yn + 0.7)
        s_left = 0.5 * (1.0 + np.tanh((Xw - left_edge) / 5.4))
        s_right = 0.5 * (1.0 - np.tanh((Xw - right_edge) / 3.4))
        valley_mask = s_left * s_right

        tilt_floor = np.clip((Xw - left_edge) / (right_edge - left_edge), 0.0, 1.0)
        floor_depth = -1.65 - 3.35 * (tilt_floor ** 1.25)
        trough = valley_mask * floor_depth

        oblique_warp = np.sin(2.2 * np.pi * (Y / 170.0 + Xw / 62.0) + 1.4 * warp_y)
        inner_ridge_l = 1.90 * np.exp(-((Xw + 26.0 - 5.5 * warp_y) / 9.5) ** 2) * valley_mask
        inner_ridge_c = 1.35 * np.exp(-((Xw + 3.0 - 7.0 * oblique_warp) / 7.2) ** 2) * valley_mask
        inner_deep = -1.10 * np.exp(-((Xw - 21.0 - 3.8 * warp_y) / 8.8) ** 2) * valley_mask

        sh_l_mask = 0.5 * (1.0 - np.tanh((Xw - left_edge) / 5.4))
        sh_r_mask = 0.5 * (1.0 + np.tanh((Xw - right_edge) / 3.4))
        shoulder_l = sh_l_mask * (2.05 * np.exp(-((Xw - (left_edge - 8.0)) / 50.0) ** 2)
                                  + 0.88 * np.exp(-((Xw - (left_edge - 4.0)) / 11.0) ** 2))
        shoulder_r = sh_r_mask * (2.60 * np.exp(-((Xw - (right_edge + 6.5)) / 44.0) ** 2)
                                  + 1.22 * np.exp(-((Xw - (right_edge + 4.0)) / 9.5) ** 2))

        ridge_env = np.exp(-((Xw + 6.0) / 68.0) ** 2)
        braid_var = (1.02 * braid_coarse + 0.82 * braid_fine + 0.42 * braid_micro) * valley_mask
        shoulder_var = (0.40 * braid_coarse + 0.24 * braid_fine) * (1.0 - valley_mask) * ridge_env
        bg_var = 0.09 * plain_tex * (1.0 - ridge_env)

        south_deep = -0.68 * np.exp(-((yn + 0.5) / 0.52) ** 2) * np.exp(-((Xw - 14.0) / 26.0) ** 2)
        north_ridge = 0.72 * np.exp(-((yn - 0.5) / 0.50) ** 2) * np.exp(-((Xw - 45.0) / 16.0) ** 2)
        north_valley_fill = 0.88 * np.exp(-((yn - 0.5) / 0.55) ** 2) * valley_mask * np.exp(-((Xw - 8.0) / 28.0) ** 2)

        elev = (trough + inner_ridge_l + inner_ridge_c + inner_deep
                + shoulder_l + shoulder_r + braid_var + shoulder_var
                + bg_var + south_deep + north_ridge + north_valley_fill)
        elev -= 0.16 * np.exp(-(np.abs(Xw) / 210.0) ** 2) * (1.0 - ridge_env)
        elev += 0.12 * micro_x[None, :] * (0.3 + 0.7 * ridge_env)

    # 极轻度平滑以保留尖锐编织断裂脊线
    elev = gaussian_filter(elev, sigma=(0.45, 0.38))
    return elev


def build_viscosity_section(stage_idx, x, z, elev_y0, seed):
    """
    构造 2D 黏度对数场 log10(eta / Pa·s)，X ∈ [-256, 256] km, Z ∈ [0, 100] km：
    - 地表以上 (Z < Z_surf) 设为 NaN，呈现纯白背景
    - 上地壳 (Z_surf 至 Moho ≈ 35 km): 高黏度深酒红脆性层，叠加细密共轭剪切断裂带与颗粒噪点
    - Moho 界面下方紧邻冷硬上地幔薄层 (高黏度暗红带)
    - 深部地幔随深度温度升高平滑过渡至暖棕/橄榄灰低黏度层
    - 裂谷正下方形成斜向上隆起的淡灰米色低黏度弱化楔体
    """
    rng = np.random.default_rng(seed)
    nx, nz = len(x), len(z)
    X, Z = np.meshgrid(x, z)

    # 1. 地表自由界面与地形线 (Y = 0 km 剖面) 保持物理一致
    # 轻微放大浅部微地形起伏并叠加断崖微锯齿
    surf_rough = 0.25 * fbm_1d(rng, nx, [(2.5, 1.0), (0.9, 0.5)])
    z_surf = 14.8 - 1.05 * elev_y0 + surf_rough
    z_surf = np.clip(z_surf, 8.5, 25.5)

    # 2. 界面（Moho）深度曲线（亮青色曲线）
    moho_noise = 0.35 * fbm_1d(rng, nx, [(6.0, 1.0), (2.0, 0.55), (0.8, 0.35)])
    if stage_idx == 0:
        z_moho = 35.0 - 2.4 * np.exp(-((X[0] - 4.0) / 14.0) ** 2) + 0.55 * moho_noise
    elif stage_idx == 1:
        z_moho = (35.0
                  - 6.2 * np.exp(-((X[0] - 12.0) / 14.0) ** 2)
                  - 1.8 * np.exp(-((X[0] + 18.0) / 28.0) ** 2)
                  + 0.8 * np.exp(-((X[0] - 2.0) / 5.5) ** 2)
                  + 0.65 * moho_noise)
    else:
        z_moho = (35.0
                  - 11.8 * np.exp(-((X[0] - 18.0) / 18.0) ** 2)
                  - 3.8 * np.exp(-((X[0] + 2.0) / 24.0) ** 2)
                  - 1.6 * np.exp(-((X[0] - 46.0) / 28.0) ** 2)
                  + 0.75 * moho_noise)

    z_moho = np.maximum(z_moho, z_surf + 3.0)
    Z_surf = z_surf[None, :]
    Z_moho = z_moho[None, :]

    # 3. 基底黏度结构 (log10 Pa·s)
    # 脆性地壳: 深酒红极高黏度 (25.4 ~ 26.0)，反衬浅黄色共轭断层颗粒带
    crust_noise = fbm_2d(rng, nz, nx, [(1.6, 5.0, 1.0), (0.7, 1.6, 0.55)])
    log_eta_crust = 25.88 - 0.008 * (Z - Z_surf) + 0.16 * crust_noise

    # 上地幔冷硬暗红层 + 随深度丝滑递减的暖棕/橄榄灰韧性层
    dm = np.maximum(Z - Z_moho, 0.0)
    x_cusp = [2.0, 12.0, 18.0][stage_idx]
    thin_fac = 1.0 - [0.16, 0.34, 0.46][stage_idx] * np.exp(-((X - x_cusp) / 34.0) ** 2)
    h_lid = 8.2 * thin_fac
    lid_strength = np.exp(-((dm / np.maximum(h_lid, 2.5)) ** 2.3))

    # 深部黏度平滑由 ~24.0 渐降至 ~21.65（避免过白）
    mantle_grad = 23.95 - 0.036 * (Z - 35.0) - 0.00004 * (np.maximum(Z - 45.0, 0.0) ** 2)
    # 极柔和细微的羽状流变波纹
    striations = fbm_2d(rng, nz, nx, [(10.0, 1.8, 1.0), (4.5, 0.9, 0.45)])
    stria_mask = np.exp(-((dm - 19.0) / 18.0) ** 2)
    mantle_tex = 0.14 * striations * stria_mask + 0.07 * fbm_2d(rng, nz, nx, [(8.0, 16.0, 1.0)])

    log_eta_mantle = mantle_grad + 2.05 * lid_strength + mantle_tex

    # 4. 裂谷下方斜向上隆起的淡灰米色弱化楔体（严格控制在 20.1 ~ 21.8，绝不发纯白）
    if stage_idx == 0:
        cx_plume = 0.0 - 0.06 * (Z - 38.0)
        w_plume = 13.0 + 0.50 * np.maximum(Z - 34.0, 0.0)
        amp_plume = 0.65 * np.exp(-((Z - 76.0) / 42.0) ** 2)
        aux_plume = 0.0
    elif stage_idx == 1:
        cx_plume = 10.0 - 0.40 * (Z - 32.0)
        w_plume = 10.5 + 0.58 * np.maximum(Z - 30.0, 0.0)
        amp_plume = 1.48 * np.exp(-((Z - 72.0) / 40.0) ** 2)
        aux_plume = 0.42 * np.exp(-((X - 36.0) / 28.0) ** 2) * np.exp(-((Z - 85.0) / 26.0) ** 2)
    else:
        cx_plume = 18.0 - 0.54 * (Z - 26.0)
        w_plume = 12.0 + 0.65 * np.maximum(Z - 24.0, 0.0)
        amp_plume = 1.88 * np.exp(-((Z - 68.0) / 42.0) ** 2)
        aux_plume = 0.62 * np.exp(-((X - 48.0) / 36.0) ** 2) * np.exp(-((Z - 88.0) / 28.0) ** 2)

    plume_drop = amp_plume * np.exp(-((X - cx_plume) / w_plume) ** 2) + aux_plume
    plume_fade = 0.5 * (1.0 + np.tanh((Z - (Z_moho + 1.5)) / 4.5))
    log_eta_mantle -= plume_drop * plume_fade

    # 5. 组合地壳与地幔（沿 Moho 紧致过渡）
    in_crust = 0.5 * (1.0 - np.tanh((Z - Z_moho) / 0.85))
    log_eta = in_crust * log_eta_crust + (1.0 - in_crust) * log_eta_mantle

    # 6. 脆性共轭剪切断裂带与颗粒状细线（拉格朗日粒子亮黄/米色点阵）
    shear_drop = np.zeros_like(log_eta)
    n_main = [16, 20, 24][stage_idx]
    for k in range(n_main):
        sign = 1.0 if (k % 2 == 0) else -1.0
        slope = sign * rng.uniform(0.68, 1.08)
        if stage_idx == 0:
            x0 = rng.normal(0.0, 26.0)
            z0 = rng.uniform(22.0, 38.0)
            width = rng.uniform(0.45, 0.90)
            strength = rng.uniform(2.8, 4.9)
        elif stage_idx == 1:
            x0 = rng.normal(6.0, 18.0)
            z0 = rng.uniform(24.0, 38.0)
            width = rng.uniform(0.50, 1.08)
            strength = rng.uniform(3.2, 5.2)
        else:
            x0 = rng.normal(14.0, 18.0)
            z0 = rng.uniform(20.0, 36.0)
            width = rng.uniform(0.50, 1.25)
            strength = rng.uniform(3.4, 5.5)

        dist = np.abs((X - x0) - slope * (Z - z0))
        z_env = np.exp(-((Z - 31.0) / 18.0) ** 2)
        speck = (rng.random((nz, nx)) < 0.62).astype(np.float64)
        band = np.exp(-0.5 * (dist / width) ** 2) * z_env * speck
        shear_drop = np.maximum(shear_drop, strength * band)

    n_flank = [46, 28, 20][stage_idx]
    for _ in range(n_flank):
        sign = 1.0 if rng.random() < 0.5 else -1.0
        slope = sign * rng.uniform(0.62, 1.12)
        x0 = rng.uniform(-235.0, 235.0)
        z0 = rng.uniform(20.0, 38.0)
        width = rng.uniform(0.32, 0.58)
        strength = rng.uniform(2.2, 4.2)
        dist = np.abs((X - x0) - slope * (Z - z0))
        z_env = np.exp(-((Z - 31.0) / 15.0) ** 2)
        speck = (rng.random((nz, nx)) < 0.45).astype(np.float64)
        band = np.exp(-0.5 * (dist / width) ** 2) * z_env * speck
        shear_drop = np.maximum(shear_drop, strength * band)

    if stage_idx >= 1:
        x_tip = 12.0 if stage_idx == 1 else 18.0
        z_tip = 29.0 if stage_idx == 1 else 23.0
        for sign, w0, amp0 in [(-1.0, 1.35, 4.6), (1.0, 1.15, 4.2)]:
            dist = np.abs((X - x_tip) - sign * 0.92 * (Z - z_tip))
            z_lim = 0.5 * (1.0 + np.tanh((Z - (Z_surf + 0.5)) / 1.5)) * np.exp(-((Z - (z_tip + 6.0)) / 24.0) ** 2)
            speck = (rng.random((nz, nx)) < 0.72).astype(np.float64)
            core = amp0 * np.exp(-0.5 * (dist / w0) ** 2) * z_lim * (0.35 + 0.65 * speck)
            shear_drop = np.maximum(shear_drop, core)

    shear_mask = 0.5 * (1.0 - np.tanh((Z - (Z_moho + 10.0)) / 5.5))
    log_eta -= shear_drop * shear_mask

    # Moho 界面下方清晰离散浅黄颗粒带
    sub_moho_band = np.exp(-0.5 * ((Z - (Z_moho + 3.6)) / 2.2) ** 2)
    grain_prob = [0.11, 0.095, 0.08][stage_idx] * sub_moho_band
    grains = (rng.random((nz, nx)) < grain_prob).astype(np.float64)
    log_eta -= grains * rng.uniform(3.0, 5.2, size=(nz, nx))

    log_eta = np.clip(log_eta, 19.0, 26.0)
    log_eta = np.where(Z < Z_surf, np.nan, log_eta)

    return log_eta, z_moho, z_surf


# ---------------------------------------------------------------------------
# 主绘图流程
# ---------------------------------------------------------------------------
def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_visc, cmap_elev, moho_color, line_colors = resolve_theme()
    cmap_visc = cmap_visc.copy()
    cmap_visc.set_bad(color="#FFFFFF")

    # 网格定义 (物理域 X ∈ [-256, 256], Y ∈ [-256, 256], Z ∈ [0, 100])
    nx_map, ny_map = 420, 280
    x_map = np.linspace(-256.0, 256.0, nx_map)
    y_map = np.linspace(-256.0, 256.0, ny_map)

    nx_sec, nz_sec = 520, 240
    x_sec = np.linspace(-256.0, 256.0, nx_sec)
    z_sec = np.linspace(0.0, 100.0, nz_sec)

    stages = ["1.4 百万年", "2.1 百万年", "2.7 百万年"]
    panel_labels = [
        ["a", "b", "c"],
        ["d", "e", "f"],
        ["g", "h", "i"],
    ]

    # 画布精确复刻原图宽高比 2168 / 1433 = 1.5129
    fig = plt.figure(figsize=(11.35, 7.50), facecolor="#FFFFFF")

    # 精确面板布局（归一化坐标，严格对照原图测量结果）
    col_x0 = [0.0555, 0.3833, 0.7110]
    col_w = 0.2875
    row_y0 = [0.6435, 0.3545, 0.0650]
    row_h = 0.2094

    # 顶部双色标（带两端尖角 extend='both'）
    cax_visc = fig.add_axes([0.0675, 0.9125, 0.4285, 0.0215])
    cax_elev = fig.add_axes([0.5575, 0.9125, 0.4285, 0.0215])

    sm_visc = ScalarMappable(norm=mcolors.Normalize(vmin=19.0, vmax=26.0), cmap=cmap_visc)
    sm_visc.set_array([])
    cb_visc = fig.colorbar(sm_visc, cax=cax_visc, orientation="horizontal", extend="both", extendfrac=0.025)
    cb_visc.outline.set_linewidth(0.75)
    cb_visc.outline.set_edgecolor("#222222")
    cax_visc.xaxis.set_ticks_position("top")
    cax_visc.xaxis.set_label_position("top")
    cb_visc.set_ticks([19, 20, 21, 22, 23, 24, 25, 26])
    cb_visc.set_ticklabels([rf"$10^{{{p}}}$" for p in range(19, 27)])
    cax_visc.tick_params(axis="x", labelsize=9.2, pad=3, length=3.5, width=0.75, direction="out")
    cax_visc.set_xlabel(r"黏度，$\eta$ ($\mathrm{Pa\cdot s}$)", fontsize=10.8, labelpad=6, color="#111111")

    sm_elev = ScalarMappable(norm=mcolors.Normalize(vmin=-5.0, vmax=3.0), cmap=cmap_elev)
    sm_elev.set_array([])
    cb_elev = fig.colorbar(sm_elev, cax=cax_elev, orientation="horizontal", extend="both", extendfrac=0.025)
    cb_elev.outline.set_linewidth(0.75)
    cb_elev.outline.set_edgecolor("#222222")
    cax_elev.xaxis.set_ticks_position("top")
    cax_elev.xaxis.set_label_position("top")
    cb_elev.set_ticks([-5, -4, -3, -2, -1, 0, 1, 2, 3])
    cb_elev.set_ticklabels(["−5", "−4", "−3", "−2", "−1", "0", "1", "2", "3"])
    cax_elev.tick_params(axis="x", labelsize=9.2, pad=3, length=3.5, width=0.75, direction="out")
    cax_elev.set_xlabel("高程 (km)", fontsize=10.8, labelpad=6, color="#111111")

    # 剖面切片 Y 位置与视觉分层偏置（与原图一致：+128, 0, -128 km 依次偏置 +0.7, -0.3, -1.3 km）
    y_slices = [128.0, 0.0, -128.0]
    y_offsets = [0.72, -0.28, -1.28]
    y_labels = [r"$Y = 128$ km", r"$Y = 0$ km", r"$Y = -128$ km"]

    # 逐列生成并绘制三阶段结果
    for j in range(3):
        elev_map = build_elevation_field(j, x_map, y_map, seed=101 + j * 37)

        # 提取 Y = 0 剖面并插值到黏度剖面的 X 网格
        idx_y0 = int(np.argmin(np.abs(y_map - 0.0)))
        elev_y0_sec = np.interp(x_sec, x_map, elev_map[idx_y0])
        log_eta, z_moho, _ = build_viscosity_section(j, x_sec, z_sec, elev_y0_sec, seed=303 + j * 53)

        # ---- 第 0 行 (a, b, c): 黏度剖面 ----
        ax0 = fig.add_axes([col_x0[j], row_y0[0], col_w, row_h])
        ax0.imshow(
            log_eta,
            origin="upper",
            extent=[-256.0, 256.0, 100.0, 0.0],
            aspect="auto",
            cmap=cmap_visc,
            vmin=19.0,
            vmax=26.0,
            interpolation="nearest",
            zorder=1,
        )
        ax0.plot(x_sec, z_moho, color=moho_color, lw=2.0, solid_capstyle="round", zorder=3)
        ax0.set_xlim(-256.0, 256.0)
        ax0.set_ylim(100.0, 0.0)
        ax0.set_xticks([-200, -100, 0, 100, 200])
        ax0.set_xticklabels([])
        ax0.set_yticks([0, 50, 100])
        ax0.spines["top"].set_visible(False)
        ax0.spines["right"].set_visible(False)
        if j == 0:
            ax0.set_ylabel(r"深度，$Z$ (km)", fontsize=10.5, labelpad=6)
        else:
            ax0.set_yticklabels([])
        ax0.tick_params(axis="both", direction="out", length=4.0, width=0.75, labelsize=9.2, pad=4)
        ax0.text(
            0.0, 1.028, panel_labels[0][j],
            transform=ax0.transAxes, fontsize=14.0, fontweight="bold",
            va="bottom", ha="left", color="#000000",
        )
        ax0.text(
            0.968, 0.045, stages[j],
            transform=ax0.transAxes, fontsize=9.0,
            va="bottom", ha="right", color="#111111", zorder=5,
        )

        # ---- 第 1 行 (d, e, f): 高程平面分布 ----
        ax1 = fig.add_axes([col_x0[j], row_y0[1], col_w, row_h])
        ax1.imshow(
            elev_map,
            origin="lower",
            extent=[-256.0, 256.0, -256.0, 256.0],
            aspect="auto",
            cmap=cmap_elev,
            vmin=-5.0,
            vmax=3.0,
            interpolation="bilinear",
            zorder=1,
        )
        ax1.set_xlim(-256.0, 256.0)
        ax1.set_ylim(-256.0, 256.0)
        ax1.set_xticks([-200, -100, 0, 100, 200])
        ax1.set_xticklabels([])
        ax1.set_yticks([-200, 0, 200])
        if j == 0:
            ax1.set_ylabel(r"$Y$ (km)", fontsize=10.5, labelpad=4)
            ax1.set_yticklabels(["−200", "0", "200"])
        else:
            ax1.set_yticklabels([])
        ax1.tick_params(axis="both", direction="out", length=4.0, width=0.75, labelsize=9.2, pad=4)
        ax1.text(
            0.0, 1.028, panel_labels[1][j],
            transform=ax1.transAxes, fontsize=14.0, fontweight="bold",
            va="bottom", ha="left", color="#000000",
        )
        ax1.text(
            0.968, 0.045, stages[j],
            transform=ax1.transAxes, fontsize=9.0,
            va="bottom", ha="right", color="#111111", zorder=5,
        )

        # ---- 第 2 行 (g, h, i): 高程横向剖面曲线 ----
        ax2 = fig.add_axes([col_x0[j], row_y0[2], col_w, row_h])
        for k, (ys, yoff, lbl) in enumerate(zip(y_slices, y_offsets, y_labels)):
            idx_y = int(np.argmin(np.abs(y_map - ys)))
            prof = elev_map[idx_y] + yoff
            ax2.plot(x_map, prof, color=line_colors[k], lw=1.75, label=lbl, zorder=4 - k)

        ax2.set_xlim(-256.0, 256.0)
        ax2.set_ylim(-8.0, 6.0)
        ax2.set_xticks([-200, -100, 0, 100, 200])
        ax2.set_xticklabels(["−200", "−100", "0", "100", "200"])
        ax2.set_yticks([-8, -6, -4, -2, 0, 2, 4, 6])
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.set_xlabel(r"$X$ (km)", fontsize=10.5, labelpad=5)
        if j == 0:
            ax2.set_ylabel("高程 (km)", fontsize=10.5, labelpad=6)
            ax2.set_yticklabels(["−8", "−6", "−4", "−2", "0", "2", "4", "6"])
        else:
            ax2.set_yticklabels([])
        ax2.tick_params(axis="both", direction="out", length=4.0, width=0.75, labelsize=9.2, pad=4)

        leg = ax2.legend(
            loc="lower left",
            bbox_to_anchor=(0.015, 0.015),
            frameon=False,
            fontsize=8.6,
            handlelength=1.65,
            handletextpad=0.65,
            labelspacing=0.35,
            borderpad=0.25,
        )
        for txt in leg.get_texts():
            txt.set_color("#111111")

        ax2.text(
            0.0, 1.028, panel_labels[2][j],
            transform=ax2.transAxes, fontsize=14.0, fontweight="bold",
            va="bottom", ha="left", color="#000000",
        )
        ax2.text(
            0.968, 0.045, stages[j],
            transform=ax2.transAxes, fontsize=9.0,
            va="bottom", ha="right", color="#111111", zorder=5,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
