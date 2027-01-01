# -*- coding: utf-8 -*-
"""
d00118: 多历元高能辐射喷流强度演化二维亮度场序列面板
复刻自 Nature 00462_nature_Fig1 (1830x1837, ar=0.996)
支持 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。
"""
import os
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib.collections import LineCollection

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与公式设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_fire_cmap():
    """精确采样自原图的黑—极深紫褐—深红—烈焰橙—明黄—炽白热色序列"""
    stops = [
        (0.00, "#000000"),
        (0.10, "#140101"),
        (0.24, "#310303"),
        (0.38, "#580604"),
        (0.52, "#8B1404"),
        (0.66, "#C44507"),
        (0.78, "#EB881A"),
        (0.89, "#FBC241"),
        (0.96, "#FDE892"),
        (1.00, "#FFFFF2"),
    ]
    return LinearSegmentedColormap.from_list("jet_fire_ref", stops, N=512)


def _resolve_theme():
    """解析默认原图主题或 NMA 环境变量动态换色"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    cmap = _build_default_fire_cmap()
    using_custom_cmap = False
    if env_cmap:
        using_custom_cmap = True
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            if get_colormap is not None:
                try:
                    cmap = get_colormap(env_cmap)
                except Exception:
                    pass

    # 左半幅偏振短线段默认冰蓝→天蓝→炽青白
    pol_stops = [
        (0.00, "#1E4B8A"),
        (0.42, "#4592DC"),
        (0.78, "#93CCF8"),
        (1.00, "#F2FAFF"),
    ]
    pol_cmap = LinearSegmentedColormap.from_list("pol_ice", pol_stops, N=256)

    # 右半幅流场矢量箭头默认深栗红→烈焰橙→金黄→亮白
    vec_stops = [
        (0.00, "#9A2504"),
        (0.36, "#D65A0C"),
        (0.70, "#F6A82C"),
        (0.90, "#FEE472"),
        (1.00, "#FFFFF0"),
    ]
    vec_cmap = LinearSegmentedColormap.from_list("vec_gold", vec_stops, N=256)

    marker_color = "#E44A12"

    if (env_pal or env_custom) and get_palette is not None:
        try:
            pal = get_palette("auto")
            if pal and len(pal) >= 2:
                marker_color = pal[0]
                c_a = pal[1] if len(pal) > 1 else pal[0]
                c_b = pal[0]
                c_c = pal[2] if len(pal) > 2 else pal[1]
                pol_cmap = LinearSegmentedColormap.from_list(
                    "pol_dyn", [(0.0, "#1E293B"), (0.45, c_a), (0.85, "#E0F2FE"), (1.0, "#FFFFFF")], N=256
                )
                if using_custom_cmap:
                    vec_cmap = cmap
                else:
                    vec_cmap = LinearSegmentedColormap.from_list(
                        "vec_dyn", [(0.0, c_c), (0.55, c_b), (0.90, "#FEF08A"), (1.0, "#FFFFFF")], N=256
                    )
        except Exception:
            pass
    elif using_custom_cmap:
        vec_cmap = cmap
        pol_cmap = LinearSegmentedColormap.from_list(
            "pol_from_cmap",
            [cmap(0.28), cmap(0.58), cmap(0.84), "#FFFFFF"],
            N=256,
        )

    return cmap, pol_cmap, vec_cmap, marker_color


def _smooth_fbm(ny, nx, seed=0, sigmas=(6.0, 14.0, 26.0), weights=(0.30, 0.42, 0.28)):
    """非常丝滑的大尺度低频流体纹理（无高频噪点颗粒）"""
    rng = np.random.default_rng(seed)
    base = rng.standard_normal((ny, nx))
    out = np.zeros((ny, nx), dtype=np.float64)
    for s, w in zip(sigmas, weights):
        f = gaussian_filter(base, sigma=s, mode="reflect")
        f = (f - f.mean()) / (f.std() + 1e-8)
        out += w * f
    return out


def _gauss2d(X, Y, x0, y0, sx, sy, angle=0.0, amp=1.0):
    ca, sa = np.cos(angle), np.sin(angle)
    xr = ca * (X - x0) + sa * (Y - y0)
    yr = -sa * (X - x0) + ca * (Y - y0)
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _make_panel_a(ny=260, nx=540):
    """面板 a：左侧尖锐炽白核心 -> 束颈 -> 宽阔上下双瓣张开与右下弧翼"""
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    X, Y = np.meshgrid(x, y)

    lin = np.zeros_like(X)
    # 尖锐明亮左端核心
    lin += _gauss2d(X, Y, 0.115, 0.505, 0.025, 0.022, 0.0, amp=3.4)
    lin += _gauss2d(X, Y, 0.165, 0.505, 0.055, 0.036, 0.08, amp=1.25)
    lin += _gauss2d(X, Y, 0.255, 0.515, 0.078, 0.048, 0.14, amp=0.45)

    # 中段宽展主脊与上下张开瓣
    lin += _gauss2d(X, Y, 0.455, 0.520, 0.165, 0.105, 0.12, amp=0.22)
    lin += _gauss2d(X, Y, 0.475, 0.700, 0.115, 0.095, 0.25, amp=0.115)
    lin += _gauss2d(X, Y, 0.415, 0.355, 0.105, 0.085, -0.22, amp=0.145)

    # 下右激波亮斑与宽阔丝滑尾流
    lin += _gauss2d(X, Y, 0.675, 0.360, 0.125, 0.072, -0.18, amp=0.078)
    lin += _gauss2d(X, Y, 0.780, 0.460, 0.205, 0.155, -0.05, amp=0.055)
    lin += _gauss2d(X, Y, 0.880, 0.550, 0.180, 0.200, 0.12, amp=0.026)

    # 极微弱平滑流体丝纹
    fbm = _smooth_fbm(ny, nx, seed=11, sigmas=(7.0, 16.0, 30.0), weights=(0.35, 0.40, 0.25))
    lin *= np.clip(0.88 + 0.16 * fbm, 0.55, 1.35)
    # 左侧硬切柔和黑边
    left_cut = 1.0 / (1.0 + np.exp(-(X - 0.068) / 0.014))
    lin *= left_cut
    # 叠加纯净炽白核
    lin += _gauss2d(X, Y, 0.110, 0.503, 0.020, 0.018, 0.0, amp=3.8) * left_cut
    lin = np.clip(lin, 1e-6, None)

    logI = np.log10(lin)
    logI = np.clip((logI + 3.45) / 4.05, 0.0, 1.0)
    logI = np.where(logI < 0.08, 0.0, (logI - 0.08) / 0.92)
    logI = gaussian_filter(logI, sigma=1.6)

    # 左半幅平滑偏振角（围绕中轴呈现优雅上下双瓣绕流，绝无僵硬水平栅栏）
    # 背景基底为偏竖直微倾角，营造细腻蓝点/短棒
    pol_angle = np.pi / 2.0 - 0.20 * (X - 0.50) + 0.35 * np.sin(3.6 * X) * np.cos(2.6 * Y)
    # 上瓣弧形展开（向左斜上绕向右斜上）
    w_up = np.exp(-((X - 0.46) / 0.16) ** 2 - ((Y - 0.68) / 0.15) ** 2)
    pol_angle = (1 - w_up) * pol_angle + w_up * (np.pi / 2.0 - 2.3 * (X - 0.46))
    # 中脊线左右展开呈现对称弧面
    w_mid = np.exp(-((X - 0.43) / 0.11) ** 2 - ((Y - 0.51) / 0.07) ** 2)
    pol_angle = (1 - w_mid) * pol_angle + w_mid * (0.08 + 0.35 * (Y - 0.51))
    # 下瓣放射扇弧
    w_lo = np.exp(-((X - 0.44) / 0.14) ** 2 - ((Y - 0.34) / 0.13) ** 2)
    pol_angle = (1 - w_lo) * pol_angle + w_lo * (np.pi / 2.0 + 2.4 * (X - 0.44))
    # 左端核心处呈亮白扇形放射
    w_core = np.exp(-((X - 0.14) / 0.085) ** 2 - ((Y - 0.505) / 0.07) ** 2)
    pol_angle = (1 - w_core) * pol_angle + w_core * (0.45 + 0.9 * np.sin(10.0 * (Y - 0.50)))

    # 右半幅流场矢量（像素空间等距顺滑曲线流动）
    vx = np.ones_like(X)
    vy = (
        0.52 * (Y - 0.50) * np.exp(-((X - 0.36) / 0.17) ** 2) * 3.0
        - 0.28 * np.sin(2.6 * np.pi * (X - 0.16)) * np.exp(-((X - 0.48) / 0.32) ** 2)
        - 0.10 * np.clip((X - 0.60) / 0.40, 0, 1)
    )
    # 沿像素比例归一
    vmag = np.hypot(vx, vy) + 1e-8
    vx /= vmag
    vy /= vmag

    # 右半幅亮度与左半幅一致，加极优雅光滑的纤维高光条纹（不噪）
    wave = np.sin(20.0 * (Y - 0.50) - 3.0 * np.sin(4.5 * X) + 0.8 * fbm)
    logI_r = np.clip(logI * (0.93 + 0.09 * wave), 0.0, 1.0)
    logI_r = np.maximum(logI_r, _gauss2d(X, Y, 0.110, 0.503, 0.028, 0.026, amp=0.98))
    logI_r = gaussian_filter(logI_r, sigma=1.1)

    return X, Y, logI, logI_r, pol_angle, vx, vy


def _make_panel_b(ny=260, nx=540):
    """面板 b：细长束颈 + 下垂双亮橙圆结节 + 右上方宽大丝滑暗红尾羽"""
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    X, Y = np.meshgrid(x, y)

    lin = np.zeros_like(X)
    # 左侧核心与平直纤细颈部
    lin += _gauss2d(X, Y, 0.105, 0.475, 0.024, 0.022, 0.0, amp=3.5)
    lin += _gauss2d(X, Y, 0.195, 0.460, 0.088, 0.040, -0.06, amp=0.68)
    lin += _gauss2d(X, Y, 0.310, 0.435, 0.065, 0.042, -0.18, amp=0.22)

    # 下方两个极醒目的圆润亮橙结节
    lin += _gauss2d(X, Y, 0.405, 0.295, 0.044, 0.062, 0.32, amp=1.05)
    lin += _gauss2d(X, Y, 0.605, 0.220, 0.048, 0.046, -0.35, amp=0.82)

    # 中段暗红连接体
    lin += _gauss2d(X, Y, 0.525, 0.385, 0.155, 0.095, 0.05, amp=0.065)
    lin += _gauss2d(X, Y, 0.725, 0.365, 0.190, 0.150, -0.12, amp=0.052)

    # 右上方宽大飘逸高空暗红尾羽
    lin += _gauss2d(X, Y, 0.875, 0.650, 0.165, 0.235, -0.22, amp=0.050)
    lin += _gauss2d(X, Y, 0.945, 0.480, 0.120, 0.180, 0.08, amp=0.036)

    fbm = _smooth_fbm(ny, nx, seed=29, sigmas=(7.0, 16.0, 30.0), weights=(0.35, 0.40, 0.25))
    lin *= np.clip(0.88 + 0.15 * fbm, 0.55, 1.35)
    left_cut = 1.0 / (1.0 + np.exp(-(X - 0.065) / 0.014))
    lin *= left_cut
    lin += _gauss2d(X, Y, 0.105, 0.475, 0.020, 0.018, 0.0, amp=3.6) * left_cut
    lin = np.clip(lin, 1e-6, None)

    logI = np.log10(lin)
    logI = np.clip((logI + 3.05) / 3.60, 0.0, 1.0)
    logI = np.where(logI < 0.09, 0.0, (logI - 0.09) / 0.91)
    logI = gaussian_filter(logI, sigma=1.5)

    # 偏振方向：默认偏竖直（像原图右上尾羽的纤细蓝竖点），双结节呈现明亮切向旋流
    pol_angle = np.pi / 2.0 - 0.18 + 0.22 * np.sin(3.2 * X + 2.0 * Y)
    w_k1 = np.exp(-((X - 0.405) / 0.075) ** 2 - ((Y - 0.295) / 0.095) ** 2)
    pol_angle = (1 - w_k1) * pol_angle + w_k1 * (np.arctan2(Y - 0.295, X - 0.405) + np.pi / 2.3)
    w_k2 = np.exp(-((X - 0.605) / 0.075) ** 2 - ((Y - 0.220) / 0.080) ** 2)
    pol_angle = (1 - w_k2) * pol_angle + w_k2 * (-0.80 + 1.8 * (X - 0.605) * 3.8)
    w_neck = np.exp(-((X - 0.185) / 0.115) ** 2 - ((Y - 0.460) / 0.055) ** 2)
    pol_angle = (1 - w_neck) * pol_angle + w_neck * (-0.34 + 0.20 * np.sin(9.0 * X))

    # 矢量流场：左→右→向双结节轻俯→向右上宽羽舒展飘升
    vx = np.ones_like(X)
    vy = (
        -0.55 * np.exp(-((X - 0.38) / 0.11) ** 2 - ((Y - 0.32) / 0.14) ** 2)
        + 0.42 * np.exp(-((X - 0.80) / 0.20) ** 2 - ((Y - 0.62) / 0.24) ** 2)
        - 0.16 * np.sin(3.8 * X)
    )
    vmag = np.hypot(vx, vy) + 1e-8
    vx /= vmag
    vy /= vmag

    wave = np.sin(22.0 * Y + 2.2 * np.sin(3.5 * X) + 0.7 * fbm)
    logI_r = np.clip(logI * (0.93 + 0.09 * wave), 0.0, 1.0)
    logI_r = np.maximum(logI_r, _gauss2d(X, Y, 0.105, 0.475, 0.026, 0.024, amp=0.98))
    logI_r = gaussian_filter(logI_r, sigma=1.1)

    return X, Y, logI, logI_r, pol_angle, vx, vy


def _make_panel_c(ny=260, nx=540):
    """面板 c：标志性 S 形弯折喷流 + 右下大尺度同心弧形扇面"""
    x = np.linspace(0.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    X, Y = np.meshgrid(x, y)

    lin = np.zeros_like(X)
    # 锐利 S 形折臂核心
    lin += _gauss2d(X, Y, 0.105, 0.500, 0.024, 0.024, 0.50, amp=3.0)
    lin += _gauss2d(X, Y, 0.148, 0.590, 0.044, 0.030, 0.45, amp=2.2)
    lin += _gauss2d(X, Y, 0.245, 0.490, 0.068, 0.030, -0.78, amp=0.52)
    lin += _gauss2d(X, Y, 0.365, 0.365, 0.048, 0.042, 0.18, amp=1.15)

    # 后段宽展暗红尾流与右下明亮弧形团块
    lin += _gauss2d(X, Y, 0.555, 0.410, 0.150, 0.100, 0.06, amp=0.082)
    lin += _gauss2d(X, Y, 0.725, 0.270, 0.100, 0.145, -0.15, amp=0.175)
    lin += _gauss2d(X, Y, 0.865, 0.360, 0.155, 0.185, 0.10, amp=0.060)
    lin += _gauss2d(X, Y, 0.790, 0.600, 0.175, 0.125, 0.22, amp=0.046)

    fbm = _smooth_fbm(ny, nx, seed=47, sigmas=(7.0, 16.0, 30.0), weights=(0.35, 0.40, 0.25))
    lin *= np.clip(0.88 + 0.15 * fbm, 0.55, 1.35)
    left_cut = 1.0 / (1.0 + np.exp(-(X - 0.068) / 0.014))
    lin *= left_cut
    lin += _gauss2d(X, Y, 0.135, 0.565, 0.028, 0.022, 0.45, amp=2.8) * left_cut
    lin = np.clip(lin, 1e-6, None)

    logI = np.log10(lin)
    logI = np.clip((logI + 3.00) / 3.55, 0.0, 1.0)
    logI = np.where(logI < 0.09, 0.0, (logI - 0.09) / 0.91)
    logI = gaussian_filter(logI, sigma=1.5)

    # 偏振方向：默认竖直微倾 + S 臂切向 + 右下优雅同心圆弧
    pol_angle = np.pi / 2.0 + 0.15 * np.sin(3.5 * X)
    w_s = np.exp(-((X - 0.145) / 0.068) ** 2 - ((Y - 0.565) / 0.075) ** 2)
    pol_angle = (1 - w_s) * pol_angle + w_s * (-0.75 + 0.35 * np.sin(8.0 * X))
    w_arm = np.exp(-((X - 0.255) / 0.088) ** 2 - ((Y - 0.475) / 0.085) ** 2)
    pol_angle = (1 - w_arm) * pol_angle + w_arm * 0.72
    w_k = np.exp(-((X - 0.365) / 0.078) ** 2 - ((Y - 0.365) / 0.078) ** 2)
    pol_angle = (1 - w_k) * pol_angle + w_k * (-0.82 + 2.4 * (X - 0.365))
    # 右下优雅同心圆弧扇面（标志性特征）
    w_fan = np.exp(-((X - 0.725) / 0.165) ** 2 - ((Y - 0.270) / 0.185) ** 2)
    fan_ang = np.arctan2(Y - 0.11, X - 0.62) + np.pi / 2.0
    pol_angle = (1 - w_fan) * pol_angle + w_fan * fan_ang

    # 矢量场：顺 S 臂向上->俯冲->舒展向右
    vx = np.ones_like(X)
    vy = (
        0.65 * np.exp(-((X - 0.125) / 0.055) ** 2)
        - 0.78 * np.exp(-((X - 0.245) / 0.085) ** 2)
        + 0.18 * np.sin(4.4 * X + 1.2 * Y)
    )
    vmag = np.hypot(vx, vy) + 1e-8
    vx /= vmag
    vy /= vmag

    wave = np.sin(24.0 * Y + 2.5 * np.sin(3.8 * X) + 0.7 * fbm)
    logI_r = np.clip(logI * (0.93 + 0.09 * wave), 0.0, 1.0)
    logI_r = np.maximum(logI_r, _gauss2d(X, Y, 0.135, 0.565, 0.032, 0.025, 0.45, amp=0.98))
    logI_r = gaussian_filter(logI_r, sigma=1.1)

    return X, Y, logI, logI_r, pol_angle, vx, vy


def _make_epoch_strip(n_epochs=6, row_idx=0, ny=130, nx_per=200):
    """合成顶部一行 6 个丝滑明亮、带火舌与弧羽结构的连续历元喷流亮度带"""
    strip = np.zeros((ny, nx_per * n_epochs), dtype=np.float64)
    y = np.linspace(0.0, 1.0, ny)
    x = np.linspace(0.0, 1.0, nx_per)
    X, Y = np.meshgrid(x, y)

    for i in range(n_epochs):
        g_idx = row_idx * n_epochs + i
        t = g_idx / 11.0
        fbm = _smooth_fbm(ny, nx_per, seed=500 + g_idx * 17, sigmas=(4.5, 11.0, 22.0), weights=(0.35, 0.40, 0.25))

        lin = np.zeros_like(X)
        core_y = 0.29 + 0.025 * np.sin(g_idx * 0.9)

        if g_idx == 11:
            # 第 12 帧标志性 S 形折弯火舌（与面板 c 呼应）
            lin += _gauss2d(X, Y, 0.11, 0.34, 0.028, 0.024, 0.5, amp=2.8)
            lin += _gauss2d(X, Y, 0.16, 0.41, 0.042, 0.028, 0.4, amp=2.0)
            lin += _gauss2d(X, Y, 0.23, 0.33, 0.052, 0.026, -0.75, amp=0.95)
            lin += _gauss2d(X, Y, 0.31, 0.25, 0.048, 0.036, 0.12, amp=1.35)
        else:
            # 炽白明亮核心 + 略带起伏的火焰舌状主脊
            lin += _gauss2d(X, Y, 0.11, core_y, 0.028, 0.025, 0.05, amp=3.2)
            lin += _gauss2d(X, Y, 0.19, core_y + 0.015, 0.056, 0.035, -0.05, amp=1.55)
            lin += _gauss2d(X, Y, 0.28 + 0.03 * t, core_y - 0.02 + 0.03 * np.sin(g_idx), 0.072, 0.048, 0.15, amp=0.68 + 0.25 * t)
            lin += _gauss2d(X, Y, 0.37 + 0.05 * t, core_y + 0.02 + 0.04 * np.cos(g_idx * 0.8), 0.088, 0.062, 0.28, amp=0.38 + 0.18 * t)

        # 标志性向上弯曲的暗红/橙黄喷流弧羽（极富动感）
        arc_x = 0.46 + 0.12 * t + 0.03 * np.sin(g_idx * 1.1)
        arc_y = 0.56 + 0.05 * np.cos(g_idx * 0.7)
        lin += _gauss2d(X, Y, arc_x, arc_y, 0.135 + 0.04 * t, 0.195, -0.25, amp=0.14 + 0.06 * t)
        lin += _gauss2d(X, Y, arc_x + 0.11, arc_y - 0.08, 0.13, 0.16, 0.10, amp=0.075 + 0.04 * t)

        # 精细明亮的向上弯弧丝带（复刻原图第 1-4 帧优雅弯曲的红弧！）
        ribbon = np.exp(-((X - (0.34 + 0.10 * t + 0.18 * (Y - 0.30) ** 1.4)) / 0.045) ** 2)
        ribbon *= np.exp(-((Y - 0.52) / 0.20) ** 2)
        lin += (0.09 + 0.04 * np.sin(g_idx)) * ribbon

        # 左/右/上下边界柔和黑化
        mask = (1.0 / (1.0 + np.exp(-(X - 0.055) / 0.018))) * (1.0 / (1.0 + np.exp((X - 0.88) / 0.075)))
        mask *= (1.0 / (1.0 + np.exp(-(Y - 0.08) / 0.035))) * (1.0 / (1.0 + np.exp((Y - 0.90) / 0.055)))
        lin = np.clip(lin * mask * np.clip(0.86 + 0.18 * fbm, 0.55, 1.35), 1e-6, None)

        if g_idx != 11:
            lin += _gauss2d(X, Y, 0.108, core_y, 0.022, 0.019, amp=3.8)
        else:
            lin += _gauss2d(X, Y, 0.115, 0.35, 0.022, 0.019, amp=3.2)

        logI = np.log10(lin)
        logI = np.clip((logI + 2.85) / 3.40, 0.0, 1.0)
        logI = np.where(logI < 0.08, 0.0, (logI - 0.08) / 0.92)
        logI = gaussian_filter(logI, sigma=1.15)
        strip[:, i * nx_per : (i + 1) * nx_per] = logI

    return strip


def _draw_pol_ticks(ax, X, Y, logI, pol_angle, pol_cmap, fig_aspect=2.10, nx_grid=44, ny_grid=21, thresh=0.06):
    """在像素各向同性坐标系下绘制克制精致的偏振主方向短线段/微点"""
    ys = np.linspace(8, logI.shape[0] - 8, ny_grid).astype(int)
    xs = np.linspace(10, logI.shape[1] - 10, nx_grid).astype(int)
    segs = []
    colors = []
    lws = []

    for j in ys:
        for i in xs:
            val = logI[j, i]
            if val < thresh:
                continue
            xc, yc = X[j, i], Y[j, i]
            ang = pol_angle[j, i]
            # 长度在 y 数据坐标上定义；x 方向除以 fig_aspect 严格保持像素空间等长！
            half_len_y = 0.0055 + 0.0155 * (val ** 0.78)
            dx = (half_len_y / fig_aspect) * np.cos(ang)
            dy = half_len_y * np.sin(ang)
            segs.append([(xc - dx, yc - dy), (xc + dx, yc + dy)])
            c_idx = np.clip((val - thresh) / (0.88 - thresh), 0.0, 1.0) ** 0.85
            colors.append(pol_cmap(c_idx))
            lws.append(0.75 + 0.85 * (val ** 0.72))

    if segs:
        lc = LineCollection(segs, colors=colors, linewidths=lws, capstyle="round", zorder=4)
        ax.add_collection(lc)


def _draw_flow_arrows(ax, X, Y, logI, vx, vy, vec_cmap, fig_aspect=2.10, nx_grid=34, ny_grid=20, thresh=0.08):
    """在像素各向同性坐标系下绘制高密度、流畅金橙色流线矢量箭头"""
    ys = np.linspace(9, logI.shape[0] - 9, ny_grid).astype(int)
    xs = np.linspace(12, logI.shape[1] - 12, nx_grid).astype(int)

    xx = X[np.ix_(ys, xs)]
    yy = Y[np.ix_(ys, xs)]
    vv = logI[np.ix_(ys, xs)]
    ux = vx[np.ix_(ys, xs)]
    uy = vy[np.ix_(ys, xs)]

    mask = vv >= thresh
    if not np.any(mask):
        return

    c_idx = np.clip((vv[mask] - thresh) / (0.88 - thresh), 0.0, 1.0) ** 0.80
    rgba = vec_cmap(c_idx)

    # 使用 axes 比例坐标系（units='width' + angles='xy'）手工校正纵横比，获得极流畅不畸变箭头
    # 先归一化方向向量到显示像素单位
    norm = np.hypot(ux[mask], uy[mask]) + 1e-8
    du_px = ux[mask] / norm
    dv_px = uy[mask] / norm
    scale_len = 0.68 + 0.42 * (vv[mask] ** 0.75)

    ax.quiver(
        xx[mask],
        yy[mask],
        du_px * scale_len,
        dv_px * scale_len,
        color=rgba,
        pivot="mid",
        angles="uv",
        units="width",
        scale=36.0,
        width=0.0023,
        headwidth=3.8,
        headlength=4.6,
        headaxislength=4.0,
        alpha=0.95,
        zorder=4,
    )


def _draw_timeline_bar(ax, years_pos, ticks_minor, ticks_major, marker_color):
    """绘制顶部灰色时间轴条、密集黑细刻度与橘红高亮选中历元竖线"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    ax.add_patch(Rectangle((0.0, 0.02), 1.0, 0.48, facecolor="#D6D4D1", edgecolor="none", zorder=1))

    for xpos, yr_txt in years_pos:
        ax.text(xpos, 0.56, yr_txt, fontsize=9.8, fontweight="normal", color="#111111",
                ha="left", va="bottom", zorder=3)

    for tx in ticks_minor:
        ax.plot([tx, tx], [0.02, 0.48], color="#181818", lw=0.72, zorder=2)

    for tx in ticks_major:
        ax.plot([tx, tx], [-0.14, 0.52], color=marker_color, lw=2.3, solid_capstyle="butt", zorder=4, clip_on=False)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00118.png")
    cmap, pol_cmap, vec_cmap, marker_color = _resolve_theme()

    # 精确匹配原图 1830x1837 (ar=0.996)
    fig = plt.figure(figsize=(10.0, 10.04), facecolor="#FFFFFF")

    L = 0.008
    W = 0.946

    # 极简克制的中文脱敏主标题
    fig.text(
        L + W * 0.50, 0.995,
        "多历元高能辐射喷流强度演化二维亮度场序列面板",
        fontsize=10.6, fontweight="bold", color="#111111",
        ha="center", va="top",
    )

    # ---------------- Row 1: 1995-2007 时间轴 + 6 历元帧 ----------------
    ax_tl1 = fig.add_axes([L, 0.930, W, 0.044])
    rng1 = np.random.default_rng(101)
    minor1 = np.sort(np.concatenate([
        np.linspace(0.016, 0.088, 4) + rng1.uniform(-0.006, 0.006, 4),
        np.array([0.138, 0.195, 0.222, 0.236, 0.340, 0.398]),
        np.linspace(0.66, 0.72, 9) + rng1.uniform(-0.005, 0.005, 9),
        np.array([0.758, 0.865, 0.932]),
    ]))
    major1 = [0.184, 0.635, 0.742, 0.916]
    _draw_timeline_bar(
        ax_tl1,
        years_pos=[(0.002, "1995"), (0.365, "2000"), (0.728, "2005")],
        ticks_minor=minor1,
        ticks_major=major1,
        marker_color=marker_color,
    )

    ax_r1 = fig.add_axes([L, 0.834, W, 0.096], facecolor="#000000")
    nx_p = 200
    strip1 = _make_epoch_strip(n_epochs=6, row_idx=0, ny=130, nx_per=nx_p)
    ax_r1.imshow(strip1, origin="lower", aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
    box_a = Rectangle((3 * nx_p + 5, 6), nx_p * 0.40, 50, linewidth=1.25, edgecolor="#FFFFFF", facecolor="none", zorder=5)
    ax_r1.add_patch(box_a)
    ax_r1.text(3 * nx_p + 8, 60, "a", color="#FFFFFF", fontsize=9.8, fontweight="bold", va="bottom", ha="left", zorder=6)
    ax_r1.set_xticks([])
    ax_r1.set_yticks([])
    for sp in ax_r1.spines.values():
        sp.set_visible(False)

    # Row 1 右侧比例尺 (7.1 尺度)
    ax_sc1 = fig.add_axes([L + W + 0.007, 0.834, 0.036, 0.096])
    ax_sc1.set_xlim(0, 1)
    ax_sc1.set_ylim(0, 1)
    ax_sc1.axis("off")
    ax_sc1.plot([0.14, 0.14], [0.02, 0.98], color="#111111", lw=1.2)
    ax_sc1.text(0.62, 0.50, "7.1 尺度", fontsize=8.8, color="#111111", rotation=90, ha="center", va="center")

    # ---------------- Row 2: 2010-2023 时间轴 + 6 历元帧 + 色条 ----------------
    ax_tl2 = fig.add_axes([L, 0.778, W, 0.044])
    rng2 = np.random.default_rng(202)
    minor2 = np.sort(np.concatenate([
        np.linspace(0.015, 0.11, 12) + rng2.uniform(-0.004, 0.004, 12),
        np.array([0.15, 0.175, 0.255, 0.315, 0.365, 0.40, 0.43, 0.495, 0.525, 0.555, 0.585]),
        np.linspace(0.62, 0.72, 6) + rng2.uniform(-0.005, 0.005, 6),
        np.linspace(0.76, 0.992, 34) + rng2.uniform(-0.0025, 0.0025, 34),
    ]))
    major2 = [0.212, 0.358, 0.618, 0.750, 0.968]
    _draw_timeline_bar(
        ax_tl2,
        years_pos=[(0.096, "2010"), (0.452, "2015"), (0.812, "2020")],
        ticks_minor=minor2,
        ticks_major=major2,
        marker_color=marker_color,
    )

    ax_r2 = fig.add_axes([L, 0.682, W, 0.096], facecolor="#000000")
    strip2 = _make_epoch_strip(n_epochs=6, row_idx=1, ny=130, nx_per=nx_p)
    ax_r2.imshow(strip2, origin="lower", aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
    box_b = Rectangle((3 * nx_p + 5, 6), nx_p * 0.40, 50, linewidth=1.25, edgecolor="#FFFFFF", facecolor="none", zorder=5)
    ax_r2.add_patch(box_b)
    ax_r2.text(3 * nx_p + 8, 60, "b", color="#FFFFFF", fontsize=9.8, fontweight="bold", va="bottom", ha="left", zorder=6)
    box_c = Rectangle((5 * nx_p + 5, 6), nx_p * 0.40, 50, linewidth=1.25, edgecolor="#FFFFFF", facecolor="none", zorder=5)
    ax_r2.add_patch(box_c)
    ax_r2.text(5 * nx_p + 8, 60, "c", color="#FFFFFF", fontsize=9.8, fontweight="bold", va="bottom", ha="left", zorder=6)
    ax_r2.set_xticks([])
    ax_r2.set_yticks([])
    for sp in ax_r2.spines.values():
        sp.set_visible(False)

    # Row 2 右侧垂直色条（刻度 -6 到 -1）
    cax = fig.add_axes([L + W + 0.005, 0.682, 0.015, 0.096])
    sm = mpl.cm.ScalarMappable(cmap=cmap, norm=Normalize(vmin=-6.0, vmax=-1.0))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([-6, -5, -4, -3, -2, -1])
    cb.ax.tick_params(labelsize=8.0, length=2.4, pad=2.0, color="#111111")
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor("#111111")

    # ---------------- 下方三大放大面板 a, b, c ----------------
    panel_specs = [
        ("a", 0.454, 0.224, _make_panel_a),
        ("b", 0.227, 0.224, _make_panel_b),
        ("c", 0.000, 0.224, _make_panel_c),
    ]

    half_w = W * 0.50
    fig_aspect = (half_w * 10.0) / (0.224 * 10.04)  # 精确像素纵横比 (~2.10)

    for idx_p, (label, y0, ph, maker) in enumerate(panel_specs):
        X, Y, logI_l, logI_r, pol_ang, vx, vy = maker(ny=260, nx=540)

        # 左半幅：偏振主方向场（各向同性短线段）
        ax_l = fig.add_axes([L, y0, half_w, ph], facecolor="#000000")
        ax_l.imshow(logI_l, origin="lower", extent=[0, 1, 0, 1], aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
        _draw_pol_ticks(ax_l, X, Y, logI_l, pol_ang, pol_cmap, fig_aspect=fig_aspect, nx_grid=44, ny_grid=21, thresh=0.06)
        ax_l.text(0.020, 0.94, label, color="#FFFFFF", fontsize=14.2, fontweight="bold", ha="left", va="top", zorder=6)
        if idx_p == 0:
            ax_l.text(0.064, 0.920, "偏振主方向场", color="#D8E6F3", fontsize=8.3, ha="left", va="top", zorder=6)
        ax_l.set_xlim(0, 1)
        ax_l.set_ylim(0, 1)
        ax_l.set_xticks([])
        ax_l.set_yticks([])
        for sp in ax_l.spines.values():
            sp.set_visible(False)

        # 右半幅：通量矢量箭头场（各向同性流线箭头）
        ax_r = fig.add_axes([L + half_w, y0, half_w, ph], facecolor="#000000")
        ax_r.imshow(logI_r, origin="lower", extent=[0, 1, 0, 1], aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
        _draw_flow_arrows(ax_r, X, Y, logI_r, vx, vy, vec_cmap, fig_aspect=fig_aspect, nx_grid=34, ny_grid=20, thresh=0.08)
        if idx_p == 0:
            ax_r.text(0.025, 0.920, "通量矢量场", color="#FCE7C8", fontsize=8.3, ha="left", va="top", zorder=6)
        ax_r.set_xlim(0, 1)
        ax_r.set_ylim(0, 1)
        ax_r.set_xticks([])
        ax_r.set_yticks([])
        for sp in ax_r.spines.values():
            sp.set_visible(False)

    # Panel a 右侧竖排对数强度标注
    ax_lbl = fig.add_axes([L + W + 0.004, 0.454, 0.039, 0.224])
    ax_lbl.set_xlim(0, 1)
    ax_lbl.set_ylim(0, 1)
    ax_lbl.axis("off")
    ax_lbl.text(0.45, 0.62, r"对数强度  $\log_{10}(I/I_0)$", fontsize=9.1, color="#111111", rotation=90, ha="center", va="center")

    # Panel c 右侧比例尺 (2 尺度)
    ax_sc2 = fig.add_axes([L + W + 0.007, 0.000, 0.036, 0.224])
    ax_sc2.set_xlim(0, 1)
    ax_sc2.set_ylim(0, 1)
    ax_sc2.axis("off")
    ax_sc2.plot([0.14, 0.14], [0.02, 0.98], color="#111111", lw=1.2)
    ax_sc2.text(0.62, 0.50, "2 尺度", fontsize=9.1, color="#111111", rotation=90, ha="center", va="center")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
