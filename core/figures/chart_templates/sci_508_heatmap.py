# -*- coding: utf-8 -*-
"""d00508: 三组地壳断层黏度高程剖面 1:1 纯代码复刻（中文化与术语脱敏）."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colorbar import ColorbarBase
from matplotlib.ticker import FixedLocator
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _build_default_viscosity_cmap():
    """精确还原原图左色标（对数黏度 10^19 ~ 10^26 Pa s^-1）。"""
    stops = [
        (0.00, "#FAFAFA"),
        (0.11, "#D3D2CE"),
        (0.21, "#C3BFA9"),
        (0.30, "#B8AD7E"),
        (0.40, "#AE9563"),
        (0.50, "#A9815E"),
        (0.60, "#A46F5A"),
        (0.70, "#9E5B56"),
        (0.79, "#8F4047"),
        (0.89, "#722328"),
        (1.00, "#4F0205"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("visc_ref", stops, N=512)


def _build_default_elevation_cmap():
    """精确还原原图右色标（高程 -5 ~ 3 km）。"""
    stops = [
        (0.00, "#06349A"),
        (0.11, "#1C59A9"),
        (0.21, "#287AB8"),
        (0.30, "#379AC5"),
        (0.40, "#55BAD1"),
        (0.50, "#86D9D7"),
        (0.60, "#B5EACC"),
        (0.70, "#D0E3A3"),
        (0.79, "#CEC369"),
        (0.89, "#BD9C3D"),
        (1.00, "#AD7926"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("elev_ref", stops, N=512)


def _fbm_1d(x, seed, freqs=(0.06, 0.14, 0.30, 0.62), amps=(1.0, 0.55, 0.30, 0.15)):
    """确定性一维多频叠加扰动，用于生成自然断层起伏。"""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, dtype=float)
    for f, a in zip(freqs, amps):
        ph = rng.uniform(0, 2 * np.pi)
        out += a * np.sin(f * x + ph)
    return out


def _shear_band_network(X, Z, cx, width_x, z_top, z_bot, angle_deg, seed, n_lines=22, lw=1.05):
    """生成共轭剪切带交叉网络（模拟数值力学模型中的局部化应变带）。"""
    rng = np.random.default_rng(seed)
    field = np.zeros_like(X, dtype=float)
    tan_a = np.tan(np.deg2rad(angle_deg))
    # 空间包络
    env_x = np.exp(-0.5 * ((X - cx) / width_x) ** 2)
    env_z = np.clip((Z - z_top) / 3.0, 0.0, 1.0) * np.clip((z_bot - Z) / 6.0, 0.0, 1.0)
    env = env_x * env_z

    for _ in range(n_lines):
        sign = rng.choice([-1.0, 1.0])
        x0 = rng.normal(cx, width_x * 0.62)
        z0 = rng.uniform(z_top + 1.0, z_bot - 4.0)
        w = rng.uniform(0.45, 1.15) * lw
        amp = rng.uniform(0.40, 0.95)
        dist = np.abs((X - x0) - sign * tan_a * (Z - z0))
        wiggle = 0.55 * np.sin(0.22 * Z + rng.uniform(0, 2 * np.pi))
        band = np.exp(-0.5 * ((dist + wiggle) / w) ** 2)
        field = np.maximum(field, amp * band)

    return field * env


def _generate_case_field(case_id, nx=720, nz=360):
    """合成三组工况（D1/D2/D3）的二维对数黏度场、顶面地形及分界面曲线。"""
    x = np.linspace(-160.0, 160.0, nx)
    z = np.linspace(0.0, 100.0, nz)
    X, Z = np.meshgrid(x, z)

    if case_id == "D1":
        seed = 101
        rng = np.random.default_rng(seed)
        shoulder_l = -2.4 * np.exp(-0.5 * ((x + 30.0) / 8.0) ** 2)
        shoulder_r = -1.2 * np.exp(-0.5 * ((x - 32.0) / 8.5) ** 2)
        rift_trough = 3.8 * np.exp(-0.5 * (x / 17.0) ** 2)
        rough = 0.65 * _fbm_1d(x, seed + 1, (0.20, 0.45, 0.95, 1.7), (0.6, 0.5, 0.35, 0.2))
        rough *= np.exp(-0.5 * (x / 34.0) ** 2) + 0.08
        z_surf = 14.9 + shoulder_l + shoulder_r + rift_trough + rough

        # 蓝色分界面（约 34 km，中央轻微隆起至 ~28 km，带细微锯齿）
        dome = -6.2 * np.exp(-0.5 * (x / 27.0) ** 2)
        saw = 1.25 * _fbm_1d(x, seed + 2, (0.30, 0.65, 1.25, 2.2), (0.55, 0.60, 0.45, 0.30))
        saw *= np.exp(-0.5 * (x / 26.0) ** 2)
        z_moho = 34.2 + dome + saw + 0.18 * np.sin(0.05 * x)

        # 上层非常深暗的栗红高黏度层（精确贴合原图 D1 深色质感）
        eta_crust_base = 25.85 - 0.85 * np.exp(-0.5 * ((Z - 24.5) / 3.4) ** 2)
        eta_crust_base += 0.20 * np.sin(0.04 * X + 0.22 * Z)
        eta_top_rim = -0.20 * np.exp(-0.5 * ((Z - z_surf[None, :]) / 0.8) ** 2)

        # 界面下方深暗红褐硬盖层（约 10 km 厚）
        lid_thickness = 10.5 - 3.2 * np.exp(-0.5 * (x / 30.0) ** 2)
        lid_blend = 0.5 * (1.0 - np.tanh((Z - (z_moho[None, :] + lid_thickness[None, :])) / 3.2))
        eta_lid = 25.55 - 0.85 * np.clip((Z - z_moho[None, :]) / 12.0, 0.0, 1.0)
        # 下部暖褐基底
        eta_mantle = 23.30 - 0.011 * (Z - 46.0) - 0.0005 * (np.abs(X) - 65.0)
        eta_mantle = np.clip(eta_mantle, 22.35, 23.55)

        # 中央暖橄榄金黄上涌区（原图底部约 21.1~21.6，不发白）
        plume_w = 17.5 + 0.22 * np.clip(Z - 32.0, 0.0, 68.0)
        plume_env = np.exp(-0.5 * (X / plume_w) ** 2)
        plume_z = np.clip((Z - 30.0) / 14.0, 0.0, 1.0)
        plume_drop = (1.35 + 0.30 * np.clip((Z - 55.0) / 45.0, 0.0, 1.0)) * plume_env * plume_z
        core_drop = 0.35 * np.exp(-0.5 * ((X - 2.0 * np.sin(0.05 * Z)) / (8.5 + 0.14 * np.clip(Z - 48.0, 0, 55))) ** 2)
        core_drop *= np.clip((Z - 34.0) / 20.0, 0.0, 1.0)

        in_crust = 0.5 * (1.0 - np.tanh((Z - z_moho[None, :]) / 0.70))
        sub_moho = eta_lid * lid_blend + eta_mantle * (1.0 - lid_blend)
        eta = in_crust * (eta_crust_base + eta_top_rim) + (1.0 - in_crust) * sub_moho
        eta -= (plume_drop + core_drop)

        # 壳内中央狭窄颈缩区的锐利白/浅黄共轭细裂带
        sb_upper = _shear_band_network(X, Z, 0.0, 18.0, 14.0, 35.0, 26.0, seed + 10, n_lines=26, lw=0.65)
        eta -= 4.2 * sb_upper

        # 界面下方柔和细密的近竖向斜交波纹（Z = 44~68 km）
        rip1 = np.sin(0.62 * (X + 0.24 * Z) + 0.5 * np.sin(0.08 * Z))
        rip2 = np.sin(0.62 * (X - 0.24 * Z) + 0.5 * np.sin(0.08 * Z))
        rip_env = np.exp(-0.5 * ((Z - 54.0) / 13.0) ** 2) * (0.45 + 0.55 * np.exp(-0.5 * (X / 65.0) ** 2))
        eta -= 0.16 * (rip1 + rip2) * rip_env

        # 下方极其柔和的浅色柱状脉纹（不抢眼）
        sb_lower = _shear_band_network(X, Z, 0.0, 22.0, 34.0, 92.0, 26.0, seed + 20, n_lines=16, lw=1.8)
        eta -= 0.28 * sb_lower

    elif case_id == "D2":
        seed = 202
        rng = np.random.default_rng(seed)
        shoulder_l = -0.8 * np.exp(-0.5 * ((x + 36.0) / 9.5) ** 2)
        shoulder_r = -0.7 * np.exp(-0.5 * ((x - 35.0) / 9.5) ** 2)
        rift_trough = 2.8 * np.exp(-0.5 * (x / 21.0) ** 2)
        rough = 0.70 * _fbm_1d(x, seed + 1, (0.22, 0.48, 0.96, 1.8), (0.55, 0.50, 0.35, 0.22))
        rough *= np.exp(-0.5 * (x / 38.0) ** 2) + 0.08
        z_surf = 15.1 + shoulder_l + shoulder_r + rift_trough + rough

        # 蓝色分界面（中央呈较宽锯齿状隆起至 ~25.5 km）
        dome = -8.0 * np.exp(-0.5 * (x / 33.0) ** 2)
        saw = 2.05 * _fbm_1d(x, seed + 2, (0.28, 0.60, 1.12, 2.05), (0.55, 0.65, 0.52, 0.32))
        saw *= np.exp(-0.5 * (x / 31.0) ** 2)
        z_moho = 34.2 + dome + saw + 0.20 * np.cos(0.04 * x)

        # 上层柔和暖红褐，顶部带一细条深栗红帽层
        eta_crust_base = 24.30 + 0.85 * np.exp(-0.5 * ((Z - 16.0) / 1.9) ** 2)
        eta_crust_base += 0.35 * np.exp(-0.5 * ((Z - (z_moho[None, :] - 2.2)) / 2.6) ** 2)
        eta_crust_base += 0.16 * np.sin(0.05 * X + 0.22 * Z)
        eta_top_rim = -0.18 * np.exp(-0.5 * ((Z - z_surf[None, :]) / 0.75) ** 2)

        # 界面下方鲜明深栗红硬盖层（约 9 km 厚，贴合原图）
        lid_thickness = 9.0 - 3.0 * np.exp(-0.5 * (x / 35.0) ** 2)
        lid_blend = 0.5 * (1.0 - np.tanh((Z - (z_moho[None, :] + lid_thickness[None, :])) / 2.8))
        eta_lid = 25.45 - 0.80 * np.clip((Z - z_moho[None, :]) / 11.0, 0.0, 1.0)
        eta_mantle = 23.10 - 0.0125 * (Z - 46.0) - 0.0005 * (np.abs(X) - 65.0)
        eta_mantle = np.clip(eta_mantle, 22.05, 23.35)

        # 中央更宽的暖奶黄-橄榄上涌区（原图底部约 20.6~21.3，绝不刺白）
        plume_w = 22.0 + 0.26 * np.clip(Z - 28.0, 0.0, 72.0)
        plume_env = np.exp(-0.5 * (X / plume_w) ** 2)
        plume_z = np.clip((Z - 26.0) / 14.0, 0.0, 1.0)
        plume_drop = (1.60 + 0.40 * np.clip((Z - 52.0) / 48.0, 0.0, 1.0)) * plume_env * plume_z
        core_drop = 0.50 * np.exp(-0.5 * ((X - 2.5 * np.sin(0.045 * Z)) / (11.0 + 0.15 * np.clip(Z - 44.0, 0, 56))) ** 2)
        core_drop *= np.clip((Z - 30.0) / 18.0, 0.0, 1.0)

        in_crust = 0.5 * (1.0 - np.tanh((Z - z_moho[None, :]) / 0.70))
        sub_moho = eta_lid * lid_blend + eta_mantle * (1.0 - lid_blend)
        eta = in_crust * (eta_crust_base + eta_top_rim) + (1.0 - in_crust) * sub_moho
        eta -= (plume_drop + core_drop)

        # 壳内及界面附近鲜明的细密共轭交叉剪切网
        sb_upper = _shear_band_network(X, Z, 0.0, 26.0, 14.0, 39.0, 31.0, seed + 10, n_lines=38, lw=0.62)
        eta -= 4.4 * sb_upper

        # 细密近竖向褶皱波纹条带（Z = 42~75 km，贴合原图 D2 竖纹）
        rip1 = np.sin(0.68 * (X + 0.28 * Z) + 0.6 * np.sin(0.09 * Z))
        rip2 = np.sin(0.68 * (X - 0.28 * Z) + 0.6 * np.sin(0.09 * Z))
        rip_env = np.exp(-0.5 * ((Z - 55.0) / 15.0) ** 2) * (0.58 + 0.42 * np.exp(-0.5 * (X / 78.0) ** 2))
        eta -= 0.24 * (rip1 + rip2) * rip_env

        # 下部柔和斜向浅色细带（大幅克制避免刺白）
        sb_lower = _shear_band_network(X, Z, 0.0, 30.0, 30.0, 96.0, 30.0, seed + 20, n_lines=22, lw=1.6)
        eta -= 0.40 * sb_lower

    else:  # D3
        seed = 303
        rng = np.random.default_rng(seed)
        shoulder_l = -0.9 * np.exp(-0.5 * ((x + 38.0) / 10.0) ** 2)
        shoulder_r = -3.8 * np.exp(-0.5 * ((x - 52.0) / 10.5) ** 2)
        rift_trough = 3.0 * np.exp(-0.5 * (x / 22.0) ** 2)
        rough = 0.72 * _fbm_1d(x, seed + 1, (0.22, 0.50, 1.0, 1.85), (0.55, 0.55, 0.35, 0.22))
        rough *= np.exp(-0.5 * (x / 40.0) ** 2) + 0.10
        z_surf = 15.1 + shoulder_l + shoulder_r + rift_trough + rough

        # 蓝色分界面（中央多峰锐利锯齿，略偏右有深谷）
        dome = -7.5 * np.exp(-0.5 * ((x - 4.0) / 35.0) ** 2)
        saw = 2.40 * _fbm_1d(x, seed + 2, (0.30, 0.65, 1.22, 2.15), (0.52, 0.68, 0.55, 0.35))
        saw *= np.exp(-0.5 * ((x - 5.0) / 32.0) ** 2)
        z_moho = 34.4 + dome + saw + 0.22 * np.sin(0.042 * x + 0.4)

        eta_crust_base = 24.25 + 0.80 * np.exp(-0.5 * ((Z - 16.0) / 2.0) ** 2)
        eta_crust_base += 0.35 * np.exp(-0.5 * ((Z - (z_moho[None, :] - 2.3)) / 2.6) ** 2)
        eta_crust_base += 0.18 * np.sin(0.05 * X - 0.22 * Z)
        eta_top_rim = -0.18 * np.exp(-0.5 * ((Z - z_surf[None, :]) / 0.75) ** 2)

        lid_thickness = 8.8 - 3.2 * np.exp(-0.5 * ((x - 4.0) / 36.0) ** 2)
        lid_blend = 0.5 * (1.0 - np.tanh((Z - (z_moho[None, :] + lid_thickness[None, :])) / 2.8))
        eta_lid = 25.40 - 0.82 * np.clip((Z - z_moho[None, :]) / 11.0, 0.0, 1.0)
        eta_mantle = 23.05 - 0.0125 * (Z - 46.0) - 0.0005 * (np.abs(X) - 65.0)
        eta_mantle = np.clip(eta_mantle, 22.00, 23.30)

        # D3特征：深部浅灰奶白倾斜主柱向左下弯曲（保留柔和灰白质感，不截断成纯白块）
        axis_x = -24.0 * np.clip((Z - 32.0) / 68.0, 0.0, 1.0) ** 1.15 + 3.0
        plume_w = 22.0 + 0.24 * np.clip(Z - 28.0, 0.0, 72.0)
        plume_env = np.exp(-0.5 * ((X - axis_x) / plume_w) ** 2)
        plume_z = np.clip((Z - 26.0) / 14.0, 0.0, 1.0)
        plume_drop = (1.65 + 0.55 * np.clip((Z - 52.0) / 48.0, 0.0, 1.0)) * plume_env * plume_z

        # 左侧主浅灰白核（最低约 ~19.9）
        core_l = 1.15 * np.exp(-0.5 * ((X - (axis_x + 2.0)) / (11.5 + 0.14 * np.clip(Z - 46.0, 0, 54))) ** 2)
        core_l *= np.clip((Z - 40.0) / 24.0, 0.0, 1.0)
        # 右侧次级暖橄榄叶瓣
        axis_r = 22.0 * np.clip((Z - 40.0) / 60.0, 0.0, 1.0) + 4.0
        core_r = 0.72 * np.exp(-0.5 * ((X - axis_r) / 13.5) ** 2) * np.clip((Z - 46.0) / 24.0, 0.0, 1.0)

        in_crust = 0.5 * (1.0 - np.tanh((Z - z_moho[None, :]) / 0.70))
        sub_moho = eta_lid * lid_blend + eta_mantle * (1.0 - lid_blend)
        eta = in_crust * (eta_crust_base + eta_top_rim) + (1.0 - in_crust) * sub_moho
        eta -= (plume_drop + core_l + core_r)

        # 中央密集细裂剪切带网络
        sb_upper = _shear_band_network(X, Z, 6.0, 29.0, 14.0, 41.0, 32.0, seed + 10, n_lines=40, lw=0.60)
        eta -= 4.5 * sb_upper

        # 细密近竖向褶皱波纹条带
        rip1 = np.sin(0.64 * (X + 0.30 * Z) + 0.65 * np.sin(0.085 * Z))
        rip2 = np.sin(0.64 * (X - 0.30 * Z) + 0.65 * np.sin(0.085 * Z))
        rip_env = np.exp(-0.5 * ((Z - 57.0) / 16.0) ** 2) * (0.60 + 0.40 * np.exp(-0.5 * (X / 80.0) ** 2))
        eta -= 0.25 * (rip1 + rip2) * rip_env

        # 下部斜向浅色细带（克制柔和）
        sb_lower = _shear_band_network(X, Z, -4.0, 34.0, 30.0, 96.0, 31.0, seed + 20, n_lines=24, lw=1.6)
        eta -= 0.48 * sb_lower

    # 轻微高斯平滑和极微颗粒纹理，贴合有限元渲染质感
    eta = gaussian_filter(eta, sigma=(0.45, 0.55))
    grain = rng.normal(0.0, 0.06, size=eta.shape)
    eta += gaussian_filter(grain, sigma=0.45)

    # 顶面以上留白（NaN -> 白色背景）
    eta_masked = np.where(Z >= z_surf[None, :], eta, np.nan)
    eta_masked = np.clip(eta_masked, 19.0, 26.0)
    return x, z, eta_masked, z_surf, z_moho


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 换色钩子：默认精准还原原图配色；环境变量激活时动态切换色图与曲线色
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap_visc = plt.get_cmap(env_cmap).copy()
        cmap_elev = plt.get_cmap(env_cmap + "_r").copy() if (env_cmap + "_r") in plt.colormaps() else plt.get_cmap(env_cmap).copy()
    else:
        cmap_visc = _build_default_viscosity_cmap()
        cmap_elev = _build_default_elevation_cmap()
    cmap_visc.set_bad(color="#FFFFFF")

    if env_pal or env_custom:
        pal = get_palette("auto")
        moho_color = pal[0] if len(pal) > 0 else "#06B8F4"
    else:
        moho_color = "#06B8F4"

    # 画布尺寸严格匹配参考图 AR = 2320 / 680 = 3.4118
    fig = plt.figure(figsize=(11.6, 3.40), facecolor="#FFFFFF")

    # 按参考图像素比例精准定位色标和三幅子图
    cb_y = 0.704
    cb_h = 0.044
    ax_cb1 = fig.add_axes([0.102, cb_y, 0.390, cb_h])
    ax_cb2 = fig.add_axes([0.560, cb_y, 0.391, cb_h])

    # 左色标：对数黏度 10^19 ~ 10^26
    norm_visc = mcolors.Normalize(vmin=19.0, vmax=26.0)
    cb1 = ColorbarBase(ax_cb1, cmap=cmap_visc, norm=norm_visc, orientation="horizontal", extend="both")
    cb1.outline.set_edgecolor("#1A1A1A")
    cb1.outline.set_linewidth(0.85)
    cb1.set_ticks(np.arange(19, 27))
    cb1.set_ticklabels([rf"$10^{{{p}}}$" for p in range(19, 27)])
    ax_cb1.xaxis.set_ticks_position("top")
    ax_cb1.xaxis.set_label_position("top")
    ax_cb1.tick_params(axis="x", which="major", direction="out", length=4.2, width=0.85, pad=3.2, labelsize=8.6, colors="#111111")
    ax_cb1.set_xlabel(r"黏度，$\eta$ (Pa s$^{-1}$)", fontsize=10.5, labelpad=7.5, color="#111111")

    # 右色标：高程 -5 ~ 3 km
    norm_elev = mcolors.Normalize(vmin=-5.0, vmax=3.0)
    cb2 = ColorbarBase(ax_cb2, cmap=cmap_elev, norm=norm_elev, orientation="horizontal", extend="both")
    cb2.outline.set_edgecolor("#1A1A1A")
    cb2.outline.set_linewidth(0.85)
    elev_ticks = np.arange(-5, 4)
    cb2.set_ticks(elev_ticks)
    cb2.set_ticklabels([f"−{abs(t)}" if t < 0 else str(t) for t in elev_ticks])
    ax_cb2.xaxis.set_ticks_position("top")
    ax_cb2.xaxis.set_label_position("top")
    ax_cb2.tick_params(axis="x", which="major", direction="out", length=4.2, width=0.85, pad=3.2, labelsize=8.6, colors="#111111")
    ax_cb2.set_xlabel("高程 (km)", fontsize=10.5, labelpad=7.5, color="#111111")

    # 三幅子图配置
    panels = [
        ("a", "D1", "9.0 百万年", 0.0845),
        ("b", "D2", "3.0 百万年", 0.3909),
        ("c", "D3", "0.9 百万年", 0.6974),
    ]
    pw = 0.2694
    py = 0.1368
    ph = 0.4412
    x_ticks = [-125.0, -62.5, 0.0, 62.5, 125.0]

    for idx, (letter, code, time_txt, px) in enumerate(panels):
        ax = fig.add_axes([px, py, pw, ph])
        x, z, eta_masked, z_surf, z_moho = _generate_case_field(code)

        # 绘制二维黏度场
        ax.imshow(
            eta_masked,
            extent=[x[0], x[-1], z[-1], z[0]],
            cmap=cmap_visc,
            norm=norm_visc,
            aspect="auto",
            interpolation="bilinear",
            origin="upper",
            rasterized=True,
        )

        # 蓝色分界面曲线（地壳-地幔过渡界面，此处脱敏为纯分界面）
        ax.plot(x, z_moho, color=moho_color, lw=2.35, solid_joinstyle="round", solid_capstyle="round", zorder=4)

        # 坐标范围与刻度
        ax.set_xlim(-160.0, 160.0)
        ax.set_ylim(100.0, 0.0)
        ax.xaxis.set_major_locator(FixedLocator(x_ticks))
        ax.set_xticklabels([])
        ax.set_yticks([0, 50, 100])
        if idx == 0:
            ax.set_yticklabels(["0", "50", "100"], fontsize=9.2, color="#111111")
            ax.set_ylabel("深度，$Z$ (km)", fontsize=10.5, labelpad=6.0, color="#111111")
        else:
            ax.set_yticklabels([])

        ax.tick_params(axis="both", which="major", direction="out", length=4.8, width=0.85, colors="#1A1A1A", top=False, right=False)

        # 边框
        for sp in ax.spines.values():
            sp.set_edgecolor("#1A1A1A")
            sp.set_linewidth(0.85)

        # 子图左上字母标签（a / b / c）
        ax.text(
            0.0, 1.045, letter,
            transform=ax.transAxes,
            ha="left", va="bottom",
            fontsize=13.5, fontweight="bold", color="#000000",
        )

        # 子图右上工况标识（D1 / D2 / D3）
        ax.text(
            0.968, 0.945, code,
            transform=ax.transAxes,
            ha="right", va="top",
            fontsize=9.4, color="#111111",
        )

        # 子图右下演化时间标签
        ax.text(
            0.968, 0.042, time_txt,
            transform=ax.transAxes,
            ha="right", va="bottom",
            fontsize=9.0, color="#111111",
        )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
