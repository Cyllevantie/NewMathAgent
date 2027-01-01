import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
from matplotlib.ticker import LogLocator, NullFormatter

# 兼容导入 NewMathAgent 调色板工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 字体与出版级排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.9
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"
plt.rcParams["xtick.major.width"] = 0.85
plt.rcParams["ytick.major.width"] = 0.85
plt.rcParams["xtick.major.size"] = 3.2
plt.rcParams["ytick.major.size"] = 3.2


def _build_default_cmap():
    """1:1 复刻原图标志性的 深海蓝-电青蓝-黑-深绯红-亮橙-纯白 高对比热图色带。"""
    stops = [
        (0.00, "#05196e"),
        (0.14, "#0b46cc"),
        (0.28, "#0e7ef2"),
        (0.39, "#2eb6ff"),
        (0.45, "#060d2b"),
        (0.51, "#0b0305"),
        (0.62, "#6a0407"),
        (0.74, "#c9160a"),
        (0.84, "#f44f08"),
        (0.93, "#ffbe1a"),
        (1.00, "#ffffff"),
    ]
    return LinearSegmentedColormap.from_list("nma_hall_default", stops, N=512)


def _build_sub_cmap():
    """子图 b/c/h 的高对比 蓝-青-黑-红-橙-黄 色带（忠实原图）。"""
    stops = [
        (0.00, "#0a2a9c"),
        (0.18, "#0d74eb"),
        (0.35, "#32c2ff"),
        (0.48, "#08122e"),
        (0.58, "#080305"),
        (0.72, "#9a0808"),
        (0.86, "#e83408"),
        (0.95, "#ffb419"),
        (1.00, "#fff29e"),
    ]
    return LinearSegmentedColormap.from_list("nma_hall_sub", stops, N=512)


def _resolve_colors_and_cmaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        try:
            cmap_main = plt.get_cmap(env_cmap)
            cmap_sub = plt.get_cmap(env_cmap)
        except Exception:
            cmap_main = get_colormap(env_cmap) if get_colormap else _build_default_cmap()
            cmap_sub = cmap_main
    else:
        cmap_main = _build_default_cmap()
        cmap_sub = _build_sub_cmap()

    if (env_pal or env_custom) and get_palette is not None:
        pal = get_palette("auto")
        # 保障至少 6 个颜色
        fallback = ["#1E77B4", "#E5231B", "#191970", "#1EA7D8", "#4B0F6B", "#C61F1F"]
        pal = (list(pal) + fallback)[:6]
        colors = {
            "rxx_blue": pal[0],
            "rxy_red": pal[1],
            "hyst_dark": pal[2],
            "hyst_light": pal[3],
            "temp_low": pal[0],
            "temp_mid": pal[4],
            "temp_high": pal[1],
            "field_0": pal[3],
            "field_1": pal[0],
            "field_2": pal[2],
            "field_3": pal[4],
        }
    else:
        colors = {
            "rxx_blue": "#1b78b8",
            "rxy_red": "#e62117",
            "hyst_dark": "#151a6e",
            "hyst_light": "#16a2d8",
            "temp_low": "#2349ba",
            "temp_mid": "#943537",
            "temp_high": "#c91c18",
            "field_0": "#1b73e8",
            "field_1": "#2946b8",
            "field_2": "#3e2291",
            "field_3": "#4c0a6e",
        }
    return cmap_main, cmap_sub, colors


def _synth_panel_a(rng):
    """合成主二维相图 R_xx(n_e, D)（对数 10^2 .. 10^6 Ω），精准复刻竖条带、低阻弧槽、QAH水滴与背景调制纹理。"""
    nx, ny = 420, 420
    ne = np.linspace(-2.32, 0.22, nx)
    D = np.linspace(-0.295, 0.295, ny)
    NE, DD = np.meshgrid(ne, D)

    # 基础蓝背景（log10(R_xx) ~ 2.45..3.05）+ 微妙斜向干涉条纹与噪声
    logR = 2.68 - 0.14 * np.abs(DD) * 2.0 + 0.12 * np.sin(2.4 * NE + 5.0 * DD)
    logR += 0.10 * np.exp(-((NE + 1.55) ** 2 / 0.22 + (DD - 0.02) ** 2 / 0.06))
    logR -= 0.18 * np.exp(-((NE + 0.80) ** 2 / 0.18 + (DD - 0.01) ** 2 / 0.08))

    # 细微 Landau/莫尔倾斜条带
    stripes = 0.07 * np.sin(28.0 * (NE + 0.55 * DD)) * np.exp(-((NE + 1.7) ** 2) / 0.3)
    logR += stripes

    # ν = -4 强绝缘峰（左上 D > 0 强，左下弱，叠加微扰模拟真实扫场纹理）
    c_m4 = -2.14 - 0.06 * DD + 0.010 * np.sin(18.0 * DD)
    logR += 2.6 * np.exp(-((NE - c_m4) / 0.052) ** 2) * (1.0 / (1.0 + np.exp(-(DD - 0.035) * 32.0)))
    logR += 0.8 * np.exp(-((NE - c_m4) / 0.045) ** 2) * (1.0 / (1.0 + np.exp((DD - 0.02) * 20.0)))

    # ν = -2 强绝缘峰（上白芯大柱 + 下细红柱）
    c_m2 = -1.09 - 0.04 * DD + 0.012 * np.sin(15.0 * DD + 0.6)
    w_m2_top = 0.058 + 0.03 * np.exp(-((DD - 0.21) / 0.08) ** 2)
    top_pillar = np.exp(-((NE - c_m2) / w_m2_top) ** 2) * np.exp(-np.abs((DD - 0.19) / 0.115) ** 2.6)
    bot_pillar = np.exp(-((NE - c_m2) / 0.030) ** 2) * np.exp(-np.abs((DD + 0.13) / 0.085) ** 2.4)
    logR += 3.55 * top_pillar + 2.85 * bot_pillar

    # ν = 0 中心三段白芯强绝缘核（CNP）
    c_0 = -0.01 + 0.022 * np.sin(DD * 9.0) + 0.008 * np.cos(DD * 24.0)
    cnp_top = np.exp(-((NE - c_0) / 0.048) ** 2) * np.exp(-np.abs((DD - 0.20) / 0.095) ** 2.4)
    cnp_mid = np.exp(-((NE - c_0) / 0.060) ** 2) * np.exp(-np.abs((DD + 0.005) / 0.075) ** 2.5)
    cnp_bot = np.exp(-((NE - c_0) / 0.046) ** 2) * np.exp(-np.abs((DD + 0.22) / 0.095) ** 2.4)
    logR += 3.65 * cnp_top + 3.50 * cnp_mid + 3.55 * cnp_bot

    # 左侧负电场微弱次级条纹（约 -1.35, -0.10 处的深暗椭圆泡）
    dark_blob = np.exp(-((NE + 1.35) / 0.14) ** 2 - ((DD + 0.10) / 0.038) ** 2)
    logR += 1.45 * dark_blob * (0.7 + 0.3 * np.sin(110.0 * DD))

    # SC 低阻弧带（-2.0..-1.75, -0.16..-0.11）
    sc_curve = -0.14 + 0.13 * (NE + 1.88)
    sc_band = np.exp(-((DD - sc_curve) / 0.012) ** 2) * np.exp(-((NE + 1.86) / 0.13) ** 2)
    logR -= 0.72 * sc_band

    # 左上角亮红微峰伴随弧线（靠近 ν=-2 左侧边缘）
    arc_m2 = -1.16 - 0.08 * (DD - 0.22)
    logR += 0.65 * np.exp(-((NE - arc_m2) / 0.025) ** 2) * (DD > 0.06)

    # 顶部右近 0 处微弱浅蓝斜纹
    logR -= 0.35 * np.exp(-((NE + 0.20 + 0.55 * (DD - 0.22)) / 0.045) ** 2) * (DD > 0.12)

    # QAH 水滴斑块（-0.57, -0.21）：外黑红环 + 中心深蓝
    r_qah = np.sqrt(((NE + 0.57) / 0.065) ** 2 + ((DD + 0.21) / 0.042) ** 2)
    qah_ring = np.exp(-((r_qah - 0.85) / 0.30) ** 2)
    qah_core = np.exp(-(r_qah / 0.55) ** 2)
    logR += 1.35 * qah_ring - 0.75 * qah_core

    # 平滑并加入细微真实测量颗粒
    logR = gaussian_filter(logR, sigma=1.1)
    logR += rng.normal(0.0, 0.045, size=logR.shape)

    # 限制到 10^2 .. 10^6 Ω
    R_xx = np.clip(10 ** logR, 80.0, 1.4e6)
    return ne, D, R_xx


def _synth_panel_b(rng):
    """合成 b 子图 SC 放大区域 R_xx (0..400 Ω)。"""
    nx, ny = 240, 240
    ne = np.linspace(-2.06, -1.72, nx)
    D = np.linspace(-0.165, -0.105, ny)
    NE, DD = np.meshgrid(ne, D)

    # 锐利的斜弧形相界
    boundary = -0.140 + 0.155 * (NE + 1.88) + 0.18 * (NE + 1.88) ** 2
    dist = DD - boundary

    # 左侧（dist > 0）中蓝 + 靠相界电青低阻沟槽
    val = 100.0 + 35.0 * np.exp(-((NE + 1.98) / 0.12) ** 2)
    # 沿相界上沿的亮电青低阻带
    trough = np.exp(-((dist - 0.0055) / 0.0058) ** 2) * np.exp(-((NE + 1.90) / 0.13) ** 2)
    val = val * (1.0 - 0.86 * trough)
    # 相界右下侧陡升至红/橙高阻区（细腻平滑，无规则条纹）
    right_mask = 1.0 / (1.0 + np.exp(dist / 0.0018))
    high_r = 255.0 + 135.0 * np.exp(-((NE + 1.77) / 0.075) ** 2 - ((DD + 0.142) / 0.022) ** 2)
    high_r += 14.0 * np.sin(38.0 * NE + 95.0 * DD) * np.exp(-((NE + 1.79) / 0.09) ** 2)
    val = val * (1.0 - right_mask) + high_r * right_mask

    # 最左边界微小深紫噪纹
    val += 28.0 * np.exp(-((NE + 2.05) / 0.03) ** 2)
    val = gaussian_filter(val, sigma=0.9)
    val += rng.normal(0.0, 9.5, size=val.shape)
    return ne, D, np.clip(val, 0.0, 420.0)


def _synth_panel_c(rng):
    """合成 c 子图 QAH 放大区域 R_xx (0..5 kΩ)。"""
    nx, ny = 240, 240
    ne = np.linspace(-0.74, -0.42, nx)
    D = np.linspace(-0.305, -0.150, ny)
    NE, DD = np.meshgrid(ne, D)

    # 浅蓝背景
    val = 1.35 + 0.15 * np.exp(-((NE + 0.57) / 0.16) ** 2)
    # 不对称盾形/水滴状量子态轮廓（微扰更贴合真实实验图）
    cx = -0.585 + 0.06 * (DD + 0.22)
    cy = -0.222
    rx = 0.072 - 0.20 * np.maximum(DD - (-0.215), 0.0)
    ry = 0.056
    dx_n = (NE - cx) / np.clip(rx, 0.025, 0.10)
    dy_n = (DD - cy) / ry
    theta = np.arctan2(dy_n, dx_n)
    perturb = 1.0 + 0.07 * np.sin(3.0 * theta + 0.4) + 0.04 * np.cos(5.0 * theta - 0.2)
    rad = np.sqrt(dx_n ** 2 + dy_n ** 2) / perturb
    # 内部不对称深蓝-电青核
    inner = np.exp(-np.abs(rad / 0.65) ** 3.0)
    sub_lobe = np.exp(-((NE + 0.59) / 0.032) ** 2 - ((DD + 0.225) / 0.030) ** 2)
    val = val * (1.0 - 0.72 * inner) - 0.35 * sub_lobe
    # 外圈黑红尖锐边界环
    ring = np.exp(-((rad - 0.92) / 0.14) ** 2)
    val += 2.35 * ring
    # 下方局部亮黄橙高阻锋
    bot_hot = np.exp(-((NE + 0.60) / 0.035) ** 2 - ((DD + 0.268) / 0.011) ** 2)
    val += 2.9 * bot_hot
    # 右上斜向暗斑噪声
    val += 0.32 * np.exp(-((NE + 0.49) / 0.03) ** 2 - ((DD + 0.18) / 0.04) ** 2) * np.sin(240.0 * DD)

    val = gaussian_filter(val, sigma=0.85)
    val += rng.normal(0.0, 0.055, size=val.shape)
    return ne, D, np.clip(val, 0.02, 5.1)


def _synth_panel_d(rng):
    """沿 a 中黄虚线切出的 R_xx（左对数轴）与 R_xy（右线性轴）。"""
    ne = np.linspace(-2.12, -0.38, 700)

    # 基础 R_xx 背景
    log_rxx = 2.02 + 0.45 * np.exp(-((ne + 1.66) / 0.25) ** 2)
    log_rxx += 0.38 * np.exp(-((ne + 1.10) / 0.22) ** 2)
    log_rxx += 0.85 * np.exp(-((ne + 0.58) / 0.18) ** 2)
    # ν=-2 尖峰
    log_rxx += 1.65 * np.exp(-((ne + 1.09) / 0.020) ** 2)
    # ν=-2 右侧缓慢过渡
    log_rxx += 0.32 * (1.0 / (1.0 + np.exp(-(ne + 0.68) * 18.0))) * np.exp(-((ne + 0.55) / 0.18) ** 2)
    rxx = 10 ** (log_rxx + rng.normal(0.0, 0.032, size=ne.size))

    # SC 低阻深谷（n_e ≈ -1.865）带微细噪声毛刺
    sc_dip = np.exp(-((ne + 1.865) / 0.015) ** 4)
    sc_noise = np.abs(rng.normal(0.0, 2.2, size=ne.size)) * np.exp(-((ne + 1.865) / 0.022) ** 2)
    rxx = rxx * (1.0 - 0.996 * sc_dip) + sc_noise

    # QAH 低阻深谷（n_e ≈ -0.57）
    qah_dip = np.exp(-((ne + 0.57) / 0.018) ** 4)
    qah_noise = np.abs(rng.normal(0.0, 1.5, size=ne.size)) * np.exp(-((ne + 0.57) / 0.022) ** 2)
    rxx = rxx * (1.0 - 0.997 * qah_dip) + qah_noise
    rxx = np.clip(rxx, 0.28, 3.8e4)

    # R_xy 线性（kΩ），在 QAH 处达到 h/4e^2 ≈ 6.453 kΩ
    rxy = 6.453 * np.exp(-np.abs((ne + 0.57) / 0.048) ** 4.2)
    # ν=-2 处高频尖锐噪声簇
    spike_env = np.exp(-((ne + 1.09) / 0.026) ** 2)
    spikes = np.abs(rng.standard_t(3, size=ne.size)) * 0.85 * spike_env
    rxy += spikes + rng.normal(0.0, 0.03, size=ne.size)
    rxy = np.clip(rxy, -0.15, 7.0)
    return ne, rxx, rxy


def _synth_panel_ef(rng):
    """合成磁滞回线 R_xy 与纵向磁阻尖峰 R_xx。"""
    b_up = np.linspace(-130.0, 130.0, 320)
    b_dn = b_up[::-1]

    # R_xy 锐利矩形磁滞（矫顽场 ~ 64 mT）
    rxy_up = -0.25 + 0.50 * (1.0 / (1.0 + np.exp(-(b_up - 64.0) / 1.1)))
    rxy_dn = -0.25 + 0.50 * (1.0 / (1.0 + np.exp(-(b_dn + 64.0) / 1.1)))
    rxy_up += rng.normal(0.0, 0.0012, size=b_up.size)
    rxy_dn += rng.normal(0.0, 0.0012, size=b_dn.size)

    # R_xx 尖峰（上下扫描反向错位）
    rxx_up = 0.0215 * np.exp(-((b_up - 67.0) / 3.2) ** 2)
    rxx_up += 0.0022 * np.exp(-((b_up - 18.0) / 9.0) ** 2)
    rxx_up += rng.normal(0.0, 0.00045, size=b_up.size)

    rxx_dn = 0.0155 * np.exp(-((b_dn + 66.0) / 3.2) ** 2)
    rxx_dn += 0.0020 * np.exp(-((b_dn + 14.0) / 10.0) ** 2)
    rxx_dn += rng.normal(0.0, 0.00045, size=b_dn.size)
    return b_up, b_dn, rxy_up, rxy_dn, rxx_up, rxx_dn


def _synth_panel_g(rng):
    """合成变温与变磁场下的低阻谷退化曲线。"""
    ne = np.linspace(-1.978, -1.800, 260)
    # 基准高阻背景（左侧 ~95 Ω，右侧抬升至 ~240 Ω）
    base = 95.0 + 152.0 * (1.0 / (1.0 + np.exp(-(ne + 1.855) / 0.010)))
    base -= 25.0 * np.exp(-((ne + 1.815) / 0.018) ** 2)
    # 低阻谷形态
    dip_shape = np.exp(-np.abs((ne + 1.884) / 0.022) ** 2.6) * (1.0 / (1.0 + np.exp(-(ne + 1.930) / 0.012)))
    dip_shape = dip_shape / dip_shape.max()

    # 上图：温度升高抑制超导谷
    temps = [
        (15, 0.99, 10.0),
        (55, 0.72, 13.0),
        (70, 0.34, 15.0),
    ]
    t_curves = []
    for _, depth, noise_sd in temps:
        y = base * (1.0 - depth * dip_shape) + rng.normal(0.0, noise_sd, size=ne.size)
        t_curves.append(np.clip(y, -4.0, 295.0))

    # 下图：磁场增强抑制低阻谷（更干净）
    fields = [
        (0.0, 1.00, 3.8),
        (3.0, 0.85, 3.6),
        (6.0, 0.56, 3.4),
        (9.0, 0.25, 3.2),
    ]
    b_curves = []
    for _, depth, noise_sd in fields:
        y = base * (1.0 - depth * dip_shape) + rng.normal(0.0, noise_sd, size=ne.size)
        b_curves.append(np.clip(y, -3.0, 295.0))
    return ne, t_curves, b_curves


def _synth_panel_h(rng):
    """合成非线性微分电阻 dV/dI (I_DC, B_z) 热图，呈现标志性双括号亮橙临界电流锋。"""
    nx, ny = 220, 220
    idc = np.linspace(-6.0, 6.0, nx)
    bz = np.linspace(-14.0, 14.0, ny)
    II, BB = np.meshgrid(idc, bz)

    # 椭圆形临界电流边界 I_c(B_z)
    ic_b = 2.65 * np.sqrt(np.clip(1.0 - (BB / 12.2) ** 2, 0.0, 1.0))
    abs_i = np.abs(II)

    # 外部正常态背景：饱满深绯红到血红暗晕（复刻原图震撼红黑光晕）
    val = 282.0 + 38.0 * np.exp(-((abs_i - 3.3) / 2.4) ** 2 - (BB / 12.0) ** 2)
    val -= 56.0 * (abs_i / 6.0) ** 1.6 * (np.abs(BB) / 14.0) ** 1.4

    # 内部低阻椭圆形核（电青蓝 ~40..115 Ω）
    inside = 1.0 / (1.0 + np.exp((abs_i - ic_b + 0.10) / 0.44))
    inside *= 1.0 / (1.0 + np.exp((np.abs(BB) - 10.6) / 1.6))
    core = 58.0 + 52.0 * (abs_i / 2.6) ** 2 + 28.0 * (np.abs(BB) / 10.0) ** 2
    val = val * (1.0 - inside) + core * inside

    # 左右双括号亮橙黄临界电流峰（|B_z| < 6 mT 极亮！）
    peak = np.exp(-((abs_i - ic_b) / 0.62) ** 2) * np.exp(-np.abs(BB / 5.8) ** 2.2)
    val += 130.0 * peak

    val = gaussian_filter(val, sigma=0.7)
    val += rng.normal(0.0, 12.0, size=val.shape)
    return idc, bz, np.clip(val, 0.0, 415.0)


def _draw_device_inset(ax):
    """在面板 a 左上角绘制极简优雅的多层异质结器件堆叠示意图。"""
    ax_in = ax.inset_axes([0.14, 0.77, 0.36, 0.21])
    ax_in.set_xlim(0, 10)
    ax_in.set_ylim(0, 7.6)
    ax_in.axis("off")

    # 顶/底石墨烯电极（灰圆角矩形）
    top_g = patches.FancyBboxPatch((1.3, 6.0), 4.9, 1.05, boxstyle="round,pad=0.06,rounding_size=0.25",
                                   facecolor="#59626a", edgecolor="#181a1f", linewidth=0.9)
    bot_g = patches.FancyBboxPatch((1.3, 0.35), 4.9, 1.05, boxstyle="round,pad=0.06,rounding_size=0.25",
                                   facecolor="#59626a", edgecolor="#181a1f", linewidth=0.9)
    # 介质层 hBN（绿圆角矩形）
    top_h = patches.FancyBboxPatch((1.3, 4.45), 4.9, 1.25, boxstyle="round,pad=0.06,rounding_size=0.22",
                                   facecolor="#3ca045", edgecolor="#181a1f", linewidth=0.9)
    bot_h = patches.FancyBboxPatch((1.3, 1.70), 4.9, 1.25, boxstyle="round,pad=0.06,rounding_size=0.22",
                                   facecolor="#3ca045", edgecolor="#181a1f", linewidth=0.9)
    for p in (top_g, bot_g, top_h, bot_h):
        ax_in.add_patch(p)

    # 中间五层周期阶梯堆叠折线
    xs = [1.8, 2.5, 2.5, 3.2, 3.2, 3.9, 3.9, 4.6, 4.6, 5.3, 5.3, 6.0]
    ys = [3.9, 3.9, 3.65, 3.65, 3.4, 3.4, 3.15, 3.15, 3.4, 3.4, 3.65, 3.65]
    # 改为清晰规则的 5 层横线交替阶梯
    for k in range(5):
        y_k = 3.20 + k * 0.24
        x0 = 1.9 + (k % 2) * 0.30
        ax_in.plot([x0, x0 + 3.4], [y_k, y_k], color="#0d111a", lw=1.0)
        if k < 4:
            ax_in.plot([x0 + 1.0, x0 + 1.0], [y_k, y_k + 0.24], color="#0d111a", lw=0.7)
            ax_in.plot([x0 + 2.4, x0 + 2.4], [y_k, y_k + 0.24], color="#0d111a", lw=0.7)

    # 标签
    ax_in.text(3.75, 6.52, "顶栅极", ha="center", va="center", fontsize=6.8, color="#ffffff", fontweight="bold")
    ax_in.text(3.75, 5.08, "介质层", ha="center", va="center", fontsize=6.8, color="#ffffff", fontweight="bold")
    ax_in.text(3.75, 2.32, "介质层", ha="center", va="center", fontsize=6.8, color="#ffffff", fontweight="bold")
    ax_in.text(3.75, 0.87, "底栅极", ha="center", va="center", fontsize=6.8, color="#ffffff", fontweight="bold")
    ax_in.text(6.6, 3.65, "五层堆叠", ha="left", va="center", fontsize=6.6, color="#ffffff", fontweight="bold")
    ax_in.text(0.95, 4.15, "界面\n调制", ha="right", va="center", fontsize=6.3, color="#ffffff", fontweight="bold",
               linespacing=1.05)
    ax_in.annotate("", xy=(2.1, 4.25), xytext=(1.05, 4.10),
                   arrowprops=dict(arrowstyle="->", color="#ffffff", lw=0.9))


def _panel_tag(fig, ax, tag, dx=-0.032, dy=0.010):
    pos = ax.get_position()
    fig.text(pos.x0 + dx, pos.y1 + dy, tag, fontsize=13.5, fontweight="bold",
             color="#111318", va="bottom", ha="left")


def main():
    rng = np.random.default_rng(20260405)
    cmap_main, cmap_sub, C = _resolve_colors_and_cmaps()

    fig = plt.figure(figsize=(12.88, 10.0), dpi=240, facecolor="#FFFFFF")

    # 精确不对称网格布置（留出充裕标签间距，零碰撞）
    ax_a = fig.add_axes([0.068, 0.388, 0.415, 0.544])
    ax_b = fig.add_axes([0.068, 0.066, 0.160, 0.212])
    ax_c = fig.add_axes([0.305, 0.066, 0.158, 0.212])

    ax_d = fig.add_axes([0.556, 0.708, 0.378, 0.226])
    ax_e = fig.add_axes([0.556, 0.388, 0.152, 0.228])
    ax_f = fig.add_axes([0.808, 0.388, 0.156, 0.228])

    ax_g1 = fig.add_axes([0.556, 0.178, 0.176, 0.104])
    ax_g2 = fig.add_axes([0.556, 0.066, 0.176, 0.104])
    ax_h = fig.add_axes([0.808, 0.066, 0.156, 0.216])

    # ---------- 面板 a ----------
    ne_a, D_a, R_a = _synth_panel_a(rng)
    im_a = ax_a.pcolormesh(ne_a, D_a, R_a, cmap=cmap_main,
                           norm=LogNorm(vmin=1e2, vmax=1e6), shading="auto", rasterized=True)
    ax_a.set_xlim(-2.32, 0.22)
    ax_a.set_ylim(-0.295, 0.295)
    ax_a.set_xlabel(r"$n_e\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=10.5, labelpad=3)
    ax_a.set_ylabel(r"$D\ (\mathrm{V\ nm}^{-1})$", fontsize=10.5, labelpad=2)
    ax_a.set_xticks([-2.0, -1.5, -1.0, -0.5, 0.0])
    ax_a.set_yticks([-0.2, -0.1, 0.0, 0.1, 0.2])
    ax_a.tick_params(labelsize=9.2)

    # 顶轴填充因子 ν
    ax_a_top = ax_a.twiny()
    ax_a_top.set_xlim(ax_a.get_xlim())
    ax_a_top.set_xticks([-2.14, -1.09])
    ax_a_top.set_xticklabels([r"$-4$", r"$-2$"], fontsize=9.2)
    ax_a_top.set_xlabel(r"$\nu$", fontsize=10.5, labelpad=3)

    # 水平紧凑色条嵌入顶部右侧
    cax_a = fig.add_axes([0.335, 0.942, 0.148, 0.024])
    cb_a = fig.colorbar(im_a, cax=cax_a, orientation="horizontal")
    cb_a.set_ticks([1e2, 1e4, 1e6])
    cb_a.ax.xaxis.set_ticks_position("top")
    cb_a.ax.tick_params(labelsize=8.5, length=2.5, pad=1.5)
    cb_a.ax.xaxis.set_minor_formatter(NullFormatter())
    cax_a.text(0.5, 0.48, r"$R_{xx}\ (\Omega)$", transform=cax_a.transAxes,
               ha="center", va="center", fontsize=8.5, fontweight="bold", color="#ffffff")

    # 器件堆叠插图
    _draw_device_inset(ax_a)

    # 标注：强/弱调制，低阻相，量子态，黄虚线切片
    ax_a.text(-2.06, 0.048, "强调制", color="#ffffff", fontsize=8.5, fontweight="bold", ha="center", va="bottom")
    ax_a.text(-2.06, -0.042, "弱调制", color="#ffffff", fontsize=8.5, fontweight="bold", ha="center", va="top")
    ax_a.annotate("", xy=(-2.06, 0.045), xytext=(-2.06, 0.008),
                  arrowprops=dict(arrowstyle="->", color="#ffffff", lw=1.1))
    ax_a.annotate("", xy=(-2.06, -0.039), xytext=(-2.06, -0.002),
                  arrowprops=dict(arrowstyle="->", color="#ffffff", lw=1.1))

    ax_a.plot([-2.10, -0.38], [-0.123, -0.228], linestyle=(0, (3.2, 3.0)), color="#ffe84a", lw=1.35)
    ax_a.annotate("低阻相", xy=(-1.86, -0.140), xytext=(-1.88, -0.228),
                  color="#ffffff", fontsize=8.8, fontweight="bold", ha="center",
                  arrowprops=dict(arrowstyle="->", color="#ffffff", lw=1.05))
    ax_a.annotate("量子态", xy=(-0.60, -0.215), xytext=(-0.84, -0.252),
                  color="#ffffff", fontsize=8.8, fontweight="bold", ha="center",
                  arrowprops=dict(arrowstyle="->", color="#ffffff", lw=1.05))

    # ---------- 面板 b ----------
    ne_b, D_b, R_b = _synth_panel_b(rng)
    im_b = ax_b.pcolormesh(ne_b, D_b, R_b, cmap=cmap_sub, vmin=0, vmax=400, shading="auto", rasterized=True)
    ax_b.set_xlabel(r"$n_e\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=9.8, labelpad=2)
    ax_b.set_ylabel(r"$D\ (\mathrm{V\ nm}^{-1})$", fontsize=9.8, labelpad=2)
    ax_b.set_xticks([-2.0, -1.8])
    ax_b.set_yticks([-0.16, -0.14, -0.12])
    ax_b.tick_params(labelsize=8.8)
    ax_b.text(-2.035, -0.112, "低阻相", color="#ffffff", fontsize=9.0, fontweight="bold", va="top")
    ax_b_top = ax_b.twiny()
    ax_b_top.set_xlim(ax_b.get_xlim())
    ax_b_top.set_xticks([-2.00, -1.89, -1.78])
    ax_b_top.set_xticklabels([r"$-3.7$", r"$-3.5$", r"$-3.3$"], fontsize=8.5)
    ax_b_top.set_xlabel(r"$\nu$", fontsize=9.8, labelpad=3)

    cax_b = fig.add_axes([0.232, 0.140, 0.011, 0.132])
    cb_b = fig.colorbar(im_b, cax=cax_b)
    cb_b.set_ticks([0, 400])
    cb_b.ax.tick_params(labelsize=8.4, length=2.2, pad=2)
    cb_b.set_label(r"$R_{xx}\ (\Omega)$", fontsize=8.8, labelpad=-6)

    # ---------- 面板 c ----------
    ne_c, D_c, R_c = _synth_panel_c(rng)
    im_c = ax_c.pcolormesh(ne_c, D_c, R_c, cmap=cmap_sub, vmin=0, vmax=5.0, shading="auto", rasterized=True)
    ax_c.set_xlabel(r"$n_e\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=9.8, labelpad=2)
    ax_c.set_ylabel(r"$D\ (\mathrm{V\ nm}^{-1})$", fontsize=9.8, labelpad=2)
    ax_c.set_xticks([-0.7, -0.6, -0.5])
    ax_c.set_yticks([-0.3, -0.2])
    ax_c.tick_params(labelsize=8.8)
    ax_c.text(-0.725, -0.162, "量子态", color="#ffffff", fontsize=9.0, fontweight="bold", va="top")
    ax_c_top = ax_c.twiny()
    ax_c_top.set_xlim(ax_c.get_xlim())
    ax_c_top.set_xticks([-0.68, -0.58, -0.48])
    ax_c_top.set_xticklabels([r"$-1.2$", r"$-1.0$", r"$-0.8$"], fontsize=8.5)
    ax_c_top.set_xlabel(r"$\nu$", fontsize=9.8, labelpad=3)

    cax_c = fig.add_axes([0.467, 0.140, 0.011, 0.132])
    cb_c = fig.colorbar(im_c, cax=cax_c)
    cb_c.set_ticks([0, 5])
    cb_c.ax.tick_params(labelsize=8.4, length=2.2, pad=2)
    cb_c.set_label(r"$R_{xx}\ (\mathrm{k}\Omega)$", fontsize=8.8, labelpad=0)

    # ---------- 面板 d ----------
    ne_d, rxx_d, rxy_d = _synth_panel_d(rng)
    ax_d.semilogy(ne_d, rxx_d, color=C["rxx_blue"], lw=1.25, label=r"$R_{xx}$")
    ax_d.set_xlim(-2.15, -0.35)
    ax_d.set_ylim(0.28, 3.6e4)
    ax_d.set_xlabel(r"$n_e\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=10.2, labelpad=3)
    ax_d.set_ylabel(r"$R_{xx}\ (\Omega)$", fontsize=10.2, labelpad=3)
    ax_d.set_xticks([-2.0, -1.5, -1.0, -0.5])
    ax_d.set_yticks([1e0, 1e1, 1e2, 1e3, 1e4])
    ax_d.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1))
    ax_d.yaxis.set_minor_formatter(NullFormatter())
    ax_d.tick_params(labelsize=9.0)

    ax_d_r = ax_d.twinx()
    ax_d_r.plot(ne_d, rxy_d, color=C["rxy_red"], lw=1.35, label=r"$R_{xy}$")
    ax_d_r.set_ylim(-0.35, 7.75)
    ax_d_r.set_yticks([0, 2, 4, 6])
    ax_d_r.set_ylabel(r"$R_{xy}\ (\mathrm{k}\Omega)$", fontsize=10.2, rotation=270, labelpad=14)
    ax_d_r.tick_params(labelsize=9.0)
    # 量子平台虚线与标注（留出舒适顶空，不压线）
    ax_d_r.plot([-0.74, -0.39], [6.453, 6.453], ls="--", color="#1a1c22", lw=1.15)
    ax_d_r.text(-0.76, 6.45, r"$h/4e^2$", ha="right", va="center", fontsize=8.8, fontweight="bold")
    ax_d_r.text(-0.57, 6.86, "量子态", ha="center", va="bottom", fontsize=8.8, fontweight="bold")

    ax_d.annotate("低阻相", xy=(-1.865, 2.2e2), xytext=(-1.865, 2.2e3),
                  ha="center", va="bottom", fontsize=8.8, fontweight="bold",
                  arrowprops=dict(arrowstyle="->", color="#1a1c22", lw=1.1))

    # 顶轴 D（V nm^-1）
    ax_d_top = ax_d.twiny()
    ax_d_top.set_xlim(ax_d.get_xlim())
    d_ticks_val = [-0.14, -0.16, -0.18, -0.20, -0.22]
    d_ticks_pos = [-2.10 + (v - (-0.123)) / (-0.228 - (-0.123)) * (-0.38 - (-2.10)) for v in d_ticks_val]
    ax_d_top.set_xticks(d_ticks_pos)
    ax_d_top.set_xticklabels([f"{v:.2f}" for v in d_ticks_val], fontsize=8.8)
    ax_d_top.set_xlabel(r"$D\ (\mathrm{V\ nm}^{-1})$", fontsize=10.2, labelpad=4)

    # ---------- 面板 e ----------
    b_up, b_dn, rxy_up, rxy_dn, rxx_up, rxx_dn = _synth_panel_ef(rng)
    ax_e.plot(b_up, rxy_up, color=C["rxy_red"], lw=1.45)
    ax_e.plot(b_dn, rxy_dn, color=C["rxy_red"], lw=1.45)
    ax_e.set_xlim(-132, 132)
    ax_e.set_ylim(-0.30, 0.30)
    ax_e.set_xticks([-100, 0, 100])
    ax_e.set_yticks([-0.25, 0, 0.25])
    ax_e.set_xlabel(r"$B_z\ (\mathrm{mT})$", fontsize=10.0, labelpad=2)
    ax_e.set_ylabel(r"$R_{xy}\ (h/e^2)$", fontsize=10.0, labelpad=2)
    ax_e.tick_params(labelsize=9.0)
    ax_e.plot([-132, -88], [-0.25, -0.25], ls="--", color="#1a1c22", lw=1.15)
    ax_e.plot([88, 132], [0.25, 0.25], ls="--", color="#1a1c22", lw=1.15)
    ax_e.text(98, 0.222, r"$h/4e^2$", ha="center", va="top", fontsize=8.2, fontweight="bold")
    # 扫场方向小箭头
    ax_e.annotate("", xy=(38, 0.205), xytext=(-28, 0.205),
                  arrowprops=dict(arrowstyle="->", color=C["rxy_red"], lw=1.15, ls="--"))
    ax_e.annotate("", xy=(-38, -0.205), xytext=(28, -0.205),
                  arrowprops=dict(arrowstyle="->", color=C["rxy_red"], lw=1.15, ls="--"))

    # ---------- 面板 f ----------
    ax_f.axhline(0, ls="--", color="#1a1c22", lw=1.05, zorder=1)
    ax_f.plot(b_dn, rxx_dn, color=C["hyst_dark"], lw=1.35, zorder=2)
    ax_f.plot(b_up, rxx_up, color=C["hyst_light"], lw=1.35, zorder=3)
    ax_f.set_xlim(-132, 132)
    ax_f.set_ylim(-0.0022, 0.0255)
    ax_f.set_xticks([-100, 0, 100])
    ax_f.set_yticks([0, 0.01, 0.02])
    ax_f.set_yticklabels(["0", "0.01", "0.02"])
    ax_f.set_xlabel(r"$B_z\ (\mathrm{mT})$", fontsize=10.0, labelpad=2)
    ax_f.set_ylabel(r"$R_{xx}\ (h/e^2)$", fontsize=10.0, labelpad=2)
    ax_f.tick_params(labelsize=9.0)
    ax_f.annotate("", xy=(28, 0.0068), xytext=(-28, 0.0068),
                  arrowprops=dict(arrowstyle="->", color=C["hyst_light"], lw=1.25))
    ax_f.annotate("", xy=(-28, 0.0052), xytext=(28, 0.0052),
                  arrowprops=dict(arrowstyle="->", color=C["hyst_dark"], lw=1.25))

    # ---------- 面板 g（上下双子图） ----------
    ne_g, t_curves, b_curves = _synth_panel_g(rng)
    ax_g1.axhline(0, ls="--", color="#1a1c22", lw=0.95)
    ax_g1.plot(ne_g, t_curves[0], color=C["temp_low"], lw=1.2)
    ax_g1.plot(ne_g, t_curves[1], color=C["temp_mid"], lw=1.2)
    ax_g1.plot(ne_g, t_curves[2], color=C["temp_high"], lw=1.2)
    ax_g1.set_xlim(-1.978, -1.800)
    ax_g1.set_ylim(-28, 298)
    ax_g1.set_yticks([0, 200])
    ax_g1.set_xticklabels([])
    ax_g1.tick_params(labelsize=8.8)
    ax_g1.set_ylabel(r"$R_{xx}\ (\Omega)$", fontsize=9.6, labelpad=2)
    ax_g1.text(-1.898, 232, "70 mK", color=C["temp_high"], fontsize=8.4, fontweight="bold", ha="center")
    ax_g1.text(-1.855, 86, "55 mK", color=C["temp_mid"], fontsize=8.4, fontweight="bold", ha="left")
    ax_g1.text(-1.855, 22, "15 mK", color=C["temp_low"], fontsize=8.4, fontweight="bold", ha="left")

    ax_g2.axhline(0, ls="--", color="#1a1c22", lw=0.95)
    field_cols = [C["field_0"], C["field_1"], C["field_2"], C["field_3"]]
    for yc, col in zip(b_curves, field_cols):
        ax_g2.plot(ne_g, yc, color=col, lw=1.2)
    ax_g2.set_xlim(-1.978, -1.800)
    ax_g2.set_ylim(-28, 298)
    ax_g2.set_yticks([0, 200])
    ax_g2.set_xticks([-1.95, -1.90, -1.85, -1.80])
    ax_g2.tick_params(labelsize=8.8)
    ax_g2.set_xlabel(r"$n_e\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=9.8, labelpad=2)
    ax_g2.set_ylabel(r"$R_{xx}\ (\Omega)$", fontsize=9.6, labelpad=2)
    ax_g2.text(-1.922, 212, r"$B_z = 9\ \mathrm{mT}$", color=C["field_3"], fontsize=8.2, fontweight="bold")
    ax_g2.text(-1.860, 74, r"$B_z = 0$", color=C["field_0"], fontsize=8.2, fontweight="bold")

    # ---------- 面板 h ----------
    idc_h, bz_h, dvdi = _synth_panel_h(rng)
    im_h = ax_h.pcolormesh(idc_h, bz_h, dvdi, cmap=cmap_sub, vmin=0, vmax=400, shading="auto", rasterized=True)
    ax_h.set_xlim(-6.0, 6.0)
    ax_h.set_ylim(-14.0, 14.0)
    ax_h.set_xticks([-5, 0, 5])
    ax_h.set_yticks([-10, -5, 0, 5, 10])
    ax_h.set_xlabel(r"$I_{\mathrm{DC}}\ (\mathrm{nA})$", fontsize=9.8, labelpad=2)
    ax_h.set_ylabel(r"$B_z\ (\mathrm{mT})$", fontsize=9.8, labelpad=1)
    ax_h.tick_params(labelsize=8.8)

    cax_h = fig.add_axes([0.888, 0.292, 0.076, 0.014])
    cb_h = fig.colorbar(im_h, cax=cax_h, orientation="horizontal")
    cb_h.set_ticks([0, 400])
    cb_h.ax.xaxis.set_ticks_position("top")
    cb_h.ax.tick_params(labelsize=8.4, length=2.2, pad=1.5)
    cax_h.text(-0.14, 0.5, r"$\mathrm{d}V/\mathrm{d}I\ (\Omega)$", transform=cax_h.transAxes,
               ha="right", va="center", fontsize=8.5, fontweight="bold")

    # ---------- 统一子图编号 a–h ----------
    _panel_tag(fig, ax_a, "a", dx=-0.056, dy=0.015)
    _panel_tag(fig, ax_b, "b", dx=-0.056, dy=0.014)
    _panel_tag(fig, ax_c, "c", dx=-0.044, dy=0.014)
    _panel_tag(fig, ax_d, "d", dx=-0.048, dy=0.015)
    _panel_tag(fig, ax_e, "e", dx=-0.048, dy=0.008)
    _panel_tag(fig, ax_f, "f", dx=-0.036, dy=0.008)
    _panel_tag(fig, ax_g1, "g", dx=-0.048, dy=0.012)
    _panel_tag(fig, ax_h, "h", dx=-0.048, dy=0.014)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00112.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
