# -*- coding: utf-8 -*-
"""
1:1 像素级复刻：二维时空演化热图与侧边联动波形剖面图 (Nature)
原图参考：lib1_00972_m03.png (784x619, ar=1.267)
支持环境变量实时换色：NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP
"""

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import ConnectionPatch, Rectangle
from matplotlib.gridspec import GridSpec

# 兼容导入 NewMathAgent 调色板接口
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

try:
    from core.figures.plot_utils import get_colormap
except Exception:
    get_colormap = None


# 字体与排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_theme():
    """默认 100% 忠实原图暖陶土/沙棕高质感配色；环境变量存在时实时切换。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    # 原图精确采样暖陶土 -> 玫瑰陶土 -> 暖沙棕 -> 香槟米黄渐变
    default_stops = [
        (0.00, "#5E4E4A"),
        (0.14, "#8E706B"),
        (0.28, "#AD6F6F"),
        (0.42, "#BA7B7A"),
        (0.56, "#C68D84"),
        (0.70, "#CEA690"),
        (0.85, "#D9C19D"),
        (1.00, "#E7DFAC"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("nature_terracotta", default_stops)

    if cmap_env:
        try:
            cmap = plt.get_cmap(cmap_env)
        except Exception:
            cmap = get_colormap(cmap_env) if get_colormap is not None else default_cmap
    elif pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            cmap = LinearSegmentedColormap.from_list("nma_dynamic", [pal[2], pal[1], pal[0]])
        elif len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_dynamic", [pal[1], pal[0]])
        else:
            cmap = default_cmap
    else:
        cmap = default_cmap

    if pal_env or custom_env:
        pal = get_palette("auto")
        accent = pal[0] if pal else "#141110"
        trace_color = pal[3] if len(pal) > 3 else "#141110"
    else:
        accent = "#12100F"
        trace_color = "#12100F"

    return cmap, accent, trace_color


def build_kymograph_data(nt=840, nx=720, seed=42):
    """合成高清晰度二维时空演化热图矩阵，1:1 复现原图锐利横纹、垂向接缝、微颗粒感与沙黄响应带。"""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 25.0, nt)[:, None]  # (nt, 1)
    x = np.linspace(0.0, 40.0, nx)[None, :]  # (1, nx)

    # 1) 基础暖陶土场
    field = np.full((nt, nx), 0.50, dtype=np.float32)

    # 左侧边缘 (x < 4.5 cm) 略呈冷灰陶土色调
    left_mask = 1.0 / (1.0 + np.exp((x - 4.45) / 0.16))
    field -= 0.16 * left_mask

    # 锐利高频水平扫描横纹（显著增强对比度以还原原图光学/力学干涉条纹）
    # 原图每 1 ms 约有 4~5 条亮暗交替细纹
    fine_h = (
        0.155 * np.sin(2.0 * np.pi * t / 0.22 + 0.18 * np.sin(0.32 * x))
        + 0.075 * np.sin(2.0 * np.pi * t / 0.11 + 0.3)
    )
    # 左侧 x in [4.5, 13.5] 横纹略宽更明显
    left_band = np.exp(-((x - 8.8) / 4.4) ** 2)
    fine_h *= (1.0 + 0.35 * left_band)
    # 添加慢速行波包络（模拟原图微弱的周期性水平明暗带）
    slow_h = 0.045 * np.sin(2.0 * np.pi * t / 1.85 + 0.25)
    field += fine_h + slow_h

    # 2) 离散空间单元垂向接缝纹理（原图标志性细竖线）
    col_profile = np.zeros((1, nx), dtype=np.float32)
    seam_positions = [
        (1.5, 0.14, -0.07),
        (3.15, 0.13, -0.08),
        (4.55, 0.16, -0.18),
        (5.45, 0.12, -0.06),
        (6.75, 0.14, -0.10),
        (8.15, 0.18, -0.05),
        (10.5, 0.15, -0.05),
        (12.6, 0.14, -0.10),
        (15.05, 0.14, -0.08),
        (17.55, 0.14, -0.08),
        (21.4, 0.18, -0.04),
        (24.2, 0.15, -0.05),
        (28.8, 0.17, -0.04),
        (33.6, 0.16, -0.04),
        (37.3, 0.14, -0.05),
    ]
    for pos, w, amp in seam_positions:
        col_profile += amp * np.exp(-((x - pos) / w) ** 2)
    # 随机列间增益细微波动
    col_gain = rng.normal(0.0, 0.042, (1, nx)).astype(np.float32)
    field += col_profile + col_gain

    # 3) 主沙黄响应带：从白星 (x≈4.85, t≈3.85) 向下延伸，t>17.5 明显展宽并带清晰左前缘
    onset1 = 1.0 / (1.0 + np.exp(-(t - 4.0) / 0.45))
    onset1_strong = 1.0 / (1.0 + np.exp(-(t - 17.6) / 0.40))
    # 细窄起始高亮柱
    streak_narrow = 0.25 * onset1 * np.exp(-((x - 4.88) / 0.46) ** 2)
    # 底部展宽的暖沙金带 (x ≈ 4.8..12.5, t ≈ 18..25)，左边缘锐利
    band1_left = 1.0 / (1.0 + np.exp(-(x - 4.78) / 0.14))
    band1_right = 1.0 / (1.0 + np.exp((x - (7.6 + 0.65 * np.maximum(0.0, t - 17.5))) / 0.72))
    band1_mod = 0.80 + 0.22 * np.cos(2.0 * np.pi * (x - 5.1) / 1.25)
    streak_wide = 0.46 * onset1_strong * band1_left * band1_right * band1_mod
    field += streak_narrow + streak_wide

    # 4) 次级前缘沙黄斑带 (x ≈ 14.8..19.5, t ≈ 18.2..25)，左边缘锐利亮脊
    onset2 = 1.0 / (1.0 + np.exp(-(t - 18.4) / 0.35))
    band2_left = 1.0 / (1.0 + np.exp(-(x - 14.9) / 0.16))
    band2_right = 1.0 / (1.0 + np.exp((x - 18.6) / 1.05))
    band2_crest = 0.26 * np.exp(-((x - 15.25) / 0.35) ** 2)
    band2_mod = 0.78 + 0.18 * np.sin(2.0 * np.pi * x / 1.4)
    streak2 = onset2 * band2_right * (0.38 * band2_left * band2_mod + band2_crest)
    field += streak2

    # 5) t=17..25 底部左中区域微弱斜向波动
    rip_zone = (
        (1.0 / (1.0 + np.exp(-(t - 17.0) / 0.45)))
        * (1.0 / (1.0 + np.exp(-(x - 2.0) / 0.6)))
        * (1.0 / (1.0 + np.exp((x - 21.5) / 1.8)))
    )
    field += 0.045 * rip_zone * np.sin(2.0 * np.pi * (0.52 * t - 0.22 * x))

    # 6) 锐利实验微颗粒噪声（还原原图高真实感实测纹理）
    fine_noise = rng.normal(0.0, 0.115, (nt, nx)).astype(np.float32)
    row_jitter = rng.normal(0.0, 0.036, (nt, 1)).astype(np.float32)
    field += fine_noise + row_jitter

    # 7) 右侧中上部略微温暖明亮
    field += 0.035 * np.exp(-((x - 28.5) / 14.0) ** 2 - ((t - 8.0) / 7.5) ** 2)

    return np.clip(field, 0.0, 1.0)


def build_waveform_data(nt=2800, seed=7):
    """合成右侧联动高频振动波形剖面，精准对齐星标(3.85ms)、圆点(16.55ms)、主瞬态峰(18.8ms)与底部尾段。"""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 25.0, nt)

    # 基础高频中轴振动（比上一轮略厚实一点，更贴合原图黑色竖轴感）
    env_base = 0.055 + 0.025 * np.exp(-((t - 11.5) / 6.5) ** 2)
    # 白星位置 t=3.85 ms 处的小幅脉冲
    env_star = 0.16 * np.exp(-((t - 3.85) / 0.16) ** 2)
    # 黑圆点位置 t=16.55 ms 处的前驱脉冲
    env_dot = 0.18 * np.exp(-((t - 16.55) / 0.20) ** 2)
    # 主瞬态冲击波包：峰值 t=18.8 ms
    dt_main = t - 18.8
    env_main = np.where(
        dt_main < 0,
        0.92 * np.exp(-(dt_main / 0.38) ** 2),
        0.92 * np.exp(-dt_main / 1.10) * (0.70 + 0.30 * np.exp(-(dt_main / 0.30) ** 2)),
    )
    # 尖锐毛刺峰
    env_spike = 0.80 * np.exp(-((t - 18.80) / 0.055) ** 2)

    env_total = env_base + env_star + env_dot + env_main + env_spike
    carrier = (
        0.52 * np.sin(2.0 * np.pi * t * 15.8)
        + 0.32 * np.sin(2.0 * np.pi * t * 31.7 + 0.9)
        + 0.36 * rng.normal(0.0, 1.0, nt)
    )
    sig = env_total * carrier * 1.15

    # 原图 22.8..23.7 ms 有明显静默空白段
    sig_out = sig.copy()
    sig_out[(t > 22.75) & (t < 23.78)] = np.nan
    # 23.8..25.0 ms 为紧凑短竖尾段
    tail_mask = t >= 23.78
    sig_out[tail_mask] = 0.055 * np.sin(2.0 * np.pi * t[tail_mask] * 22.0)

    peak = np.nanmax(np.abs(sig_out)) + 1e-8
    sig_out = sig_out / peak * 1.12
    return t, sig_out


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00069.png")
    cmap, accent, trace_color = resolve_theme()

    # 精确匹配原图纵横比 784/619 = 1.2666
    fig = plt.figure(figsize=(6.33, 5.0), facecolor="#FFFFFF")
    gs = GridSpec(
        1, 2,
        width_ratios=[1.0, 0.132],
        wspace=0.058,
        left=0.148, right=0.952,
        top=0.918, bottom=0.168,
    )

    ax_hm = fig.add_subplot(gs[0, 0])
    ax_wf = fig.add_subplot(gs[0, 1], sharey=ax_hm)

    # ================= 1. 左侧二维时空演化热图 =================
    data = build_kymograph_data()
    ax_hm.imshow(
        data,
        extent=[0.0, 40.0, 25.0, 0.0],  # 0 在顶部，25 在底部
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        rasterized=False,
    )

    # 关键特征点坐标（1:1 对齐原图）
    x_star, t_star = 4.85, 3.85
    x_dot, t_dot = 6.80, 16.55

    # 水平虚线
    ax_hm.plot(
        [x_star + 0.85, 40.0], [t_star, t_star],
        linestyle=(0, (5.2, 3.5)), color=accent, lw=1.25, zorder=5,
    )
    ax_hm.plot(
        [x_dot + 0.95, 40.0], [t_dot, t_dot],
        linestyle=(0, (5.2, 3.5)), color=accent, lw=1.25, zorder=5,
    )

    # 跨子图虚线连接：热图右边界 (40, t_star) -> 右侧波形中轴 (0, t_star)
    conn = ConnectionPatch(
        xyA=(40.0, t_star), coordsA=ax_hm.transData,
        xyB=(0.0, t_star), coordsB=ax_wf.transData,
        linestyle=(0, (5.2, 3.5)), color=accent, lw=1.25, zorder=6,
    )
    fig.add_artist(conn)

    # 两条垂直虚线
    ax_hm.plot(
        [x_star, x_star], [t_star + 0.70, 25.0],
        linestyle=(0, (5.0, 3.5)), color=accent, lw=1.25, zorder=5,
    )
    ax_hm.plot(
        [x_dot, x_dot], [t_dot + 0.70, 25.0],
        linestyle=(0, (5.0, 3.5)), color=accent, lw=1.25, zorder=5,
    )

    # 白星标记
    ax_hm.plot(
        x_star, t_star,
        marker="*", markersize=16.0,
        markerfacecolor="#FFFFFF", markeredgecolor="#FFFFFF", markeredgewidth=0.5,
        zorder=8,
    )

    # 黑实心圆点带白色外圈
    ax_hm.plot(
        x_dot, t_dot,
        marker="o", markersize=11.4,
        markerfacecolor=accent, markeredgecolor="#FFFFFF", markeredgewidth=1.8,
        zorder=8,
    )

    # 双向时间间隔箭头 Δt_c
    x_arr = 33.2
    ax_hm.annotate(
        "", xy=(x_arr, t_dot), xytext=(x_arr, t_star),
        arrowprops=dict(arrowstyle="<|-|>", color=accent, lw=1.2, mutation_scale=11.5, shrinkA=0.5, shrinkB=0.5),
        zorder=7,
    )
    ax_hm.text(
        x_arr - 1.0, 0.5 * (t_star + t_dot) + 0.12,
        r"$\Delta t_{\mathrm{c}}$",
        ha="right", va="center", fontsize=13.0, color=accent, zorder=7,
    )

    # 特征间距对向箭头 ℓ_c
    t_lc = 21.85
    ax_hm.annotate(
        "", xy=(x_star, t_lc), xytext=(x_star - 3.0, t_lc),
        arrowprops=dict(arrowstyle="-|>", color=accent, lw=1.2, mutation_scale=10.5, shrinkB=0.3),
        zorder=7,
    )
    ax_hm.annotate(
        "", xy=(x_dot, t_lc), xytext=(x_dot + 3.0, t_lc),
        arrowprops=dict(arrowstyle="-|>", color=accent, lw=1.2, mutation_scale=10.5, shrinkB=0.3),
        zorder=7,
    )
    ax_hm.text(
        x_dot + 3.25, t_lc + 0.08,
        r"$\ell_{\mathrm{c}}$",
        ha="left", va="center", fontsize=13.0, color=accent, zorder=7,
    )

    # 右下角速度标尺内嵌白底方框（更贴合原图紧凑高对比度比例）
    box_x0, box_y0, box_w, box_h = 30.6, 17.2, 8.6, 6.95
    inset_rect = Rectangle(
        (box_x0, box_y0), box_w, box_h,
        facecolor="#FFFFFF", edgecolor=accent, lw=1.35, zorder=7,
    )
    ax_hm.add_patch(inset_rect)

    # 对角标尺线
    pad_x, pad_y = 0.58, 0.48
    lx = [box_x0 + pad_x, box_x0 + box_w - pad_x]
    ly = [box_y0 + pad_y, box_y0 + box_h - pad_y]
    ax_hm.plot(lx, ly, color=accent, lw=1.65, solid_capstyle="butt", zorder=8)

    p0 = ax_hm.transData.transform((lx[0], ly[0]))
    p1 = ax_hm.transData.transform((lx[1], ly[1]))
    diag_deg = np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0]))
    ax_hm.text(
        box_x0 + 0.58 * box_w, box_y0 + 0.37 * box_h,
        r"$10\ \mathrm{m\ s}^{-1}$",
        rotation=diag_deg, rotation_mode="anchor",
        ha="center", va="center", fontsize=11.4, color=accent, zorder=9,
    )

    # 坐标轴与刻度设置
    ax_hm.set_xlim(0.0, 40.0)
    ax_hm.set_ylim(25.0, 0.0)
    ax_hm.set_xticks([0, 10, 20, 30, 40])
    ax_hm.set_yticks([0, 5, 10, 15, 20, 25])
    ax_hm.tick_params(axis="both", which="major", labelsize=10.8, length=3.8, width=0.85, color="#1F1C1A", labelcolor="#1F1C1A", pad=4)
    ax_hm.set_xlabel("空间位置 (cm)", fontsize=11.8, color="#1F1C1A", labelpad=5)
    ax_hm.set_ylabel("演化时间 (ms)", fontsize=11.8, color="#1F1C1A", labelpad=5)
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#2B2624")

    # ================= 2. 右侧联动波形剖面图 =================
    t_wf, sig_wf = build_waveform_data()
    ax_wf.plot(sig_wf, t_wf, color=trace_color, lw=0.78, solid_joinstyle="round", zorder=4)
    # 底部竖向短尾加粗一点更贴合原图质感
    ax_wf.plot([0.0, 0.0], [23.85, 24.95], color=trace_color, lw=1.6, solid_capstyle="butt", zorder=5)

    ax_wf.set_xlim(-1.82, 1.82)
    ax_wf.set_ylim(25.0, 0.0)
    ax_wf.set_xticks([])
    ax_wf.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)
    for sp in ax_wf.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#2B2624")

    # 右侧面板底部水平比例尺（1,000 m s^-2）
    bar_half = 0.27
    ax_wf.plot(
        [-bar_half, bar_half], [26.35, 26.35],
        color=trace_color, lw=1.7, clip_on=False, solid_capstyle="butt",
    )
    ax_wf.text(
        0.0, 27.10,
        "1,000\n" + r"$\mathrm{m\ s}^{-2}$",
        ha="center", va="top", fontsize=10.2, color="#1F1C1A",
        linespacing=1.18, clip_on=False,
    )

    # 左上角子图标识 c（与原图留出舒适呼吸感）
    fig.text(0.032, 0.962, "c", fontsize=18, fontweight="bold", ha="left", va="top", color="#0F0E0D")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
