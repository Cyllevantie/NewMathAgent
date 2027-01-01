import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    stops = [
        (0.00, "#000084"),
        (0.11, "#0008E8"),
        (0.24, "#0064FF"),
        (0.36, "#00DCFF"),
        (0.49, "#78FF84"),
        (0.60, "#FFE900"),
        (0.73, "#FF8A00"),
        (0.86, "#E81300"),
        (1.00, "#860000"),
    ]
    return LinearSegmentedColormap.from_list("hhg_jet", stops, N=512)


def _generate_spectrogram(t, e, seed=168):
    """合成高次谐波时频联合演化谱（对数功率谱密度，范围 [-14, 0]）。"""
    rng = np.random.default_rng(seed)
    T, E = np.meshgrid(t, e)

    # 半周期突发谐波脉冲：(中心时刻, 截止光子能量 eV, 峰值偏移 dB, 时间半宽系数, 微倾角)
    bursts = [
        (0.68, 70.0, -7.2, 0.25, 0.16),
        (1.16, 122.0, -3.9, 0.245, 0.12),
        (1.66, 206.0, -0.7, 0.248, 0.06),
        (2.15, 240.0, -0.4, 0.246, 0.04),
        (2.65, 282.0, -0.2, 0.246, 0.02),
        (3.15, 285.0, -0.1, 0.244, 0.00),
        (3.65, 284.0, -0.1, 0.244, -0.01),
        (4.15, 279.0, -0.2, 0.242, -0.01),
        (4.65, 276.0, -0.2, 0.242, -0.02),
        (5.15, 270.0, -0.3, 0.242, -0.02),
        (5.65, 260.0, -0.3, 0.244, -0.03),
        (6.15, 246.0, -0.4, 0.246, -0.04),
        (6.65, 222.0, -0.6, 0.250, -0.06),
        (7.16, 174.0, -2.0, 0.256, -0.09),
        (7.66, 118.0, -5.0, 0.270, -0.12),
        (8.14, 72.0, -7.8, 0.285, -0.15),
    ]

    power = np.full_like(T, 1e-14, dtype=np.float64)

    for tc, ep, peak_db, wt, asym in bursts:
        e_norm = np.maximum(0.0, (E - 22.0) / max(ep - 22.0, 1.0))
        # 轻微前/后倾模拟短/长轨道色散
        dt = T - tc - asym * (np.clip(e_norm, 0.0, 1.2) - 0.35) * 0.14
        # 对数能量包络：低能红炽平坦，接近截止能量陡降至 -12 ~ -14
        db_e = peak_db - 0.65 - 11.5 * (e_norm ** 2.38)
        # 对数时间拱形：低能端相邻脉冲融合为红海，高能端形成鲜明拱尖与深蓝谷
        sharp = 0.72 + 10.8 * (np.clip(e_norm, 0.0, 1.2) ** 2.0)
        db_t = -sharp * (np.abs(dt) / wt) ** 2.32
        db = db_e + db_t
        power += np.power(10.0, np.clip(db, -15.5, 0.5))

    # 左侧上升翼（t ~ 0.9-1.5, E ~ 30-110 eV）与右侧拖尾翼（t ~ 7.0-7.9）
    left_wing_db = -4.0 - 8.2 * ((T - 1.16) / 0.42) ** 2 - 4.8 * (np.maximum(0.0, E - 36.0) / 62.0) ** 2
    right_wing_db = -4.4 - 7.8 * ((T - 7.22) / 0.50) ** 2 - 5.0 * (np.maximum(0.0, E - 30.0) / 58.0) ** 2
    # 底部连续低能发射带（确保左右边缘底部柔和过渡至青绿—深蓝，中段炽红）
    base_e_db = -1.2 - 10.8 * (np.maximum(0.0, E - 22.0) / 46.0) ** 2.15
    base_t_env = -6.8 * (np.maximum(0.0, 1.52 - T) / 0.78) ** 2 - 6.6 * (np.maximum(0.0, T - 6.85) / 0.88) ** 2
    power += (
        np.power(10.0, np.clip(left_wing_db, -15.5, 0.2))
        + np.power(10.0, np.clip(right_wing_db, -15.5, 0.2))
        + np.power(10.0, np.clip(base_e_db + base_t_env, -15.5, 0.2))
    )

    log_p = np.log10(power)

    # 量子路径相干干涉光滑亮黄斑与柔和脉动（仅作用于有效信号区）
    active_mask = np.clip((log_p + 12.6) / 3.8, 0.0, 1.0)
    plateau_mask = np.clip((178.0 - E) / 55.0, 0.0, 1.0) * np.clip((log_p + 8.0) / 4.2, 0.0, 1.0)
    upper_mask = np.clip((E - 175.0) / 50.0, 0.0, 1.0) * np.clip((log_p + 12.0) / 3.5, 0.0, 1.0)

    speckle_med = gaussian_filter(rng.normal(0.0, 1.0, size=T.shape), sigma=(3.0, 3.2))
    speckle_med /= np.std(speckle_med) + 1e-12

    speckle_soft = gaussian_filter(rng.normal(0.0, 1.0, size=T.shape), sigma=(1.9, 2.0))
    speckle_soft /= np.std(speckle_soft) + 1e-12

    # 多路径拍频斜条纹（营造柔和的炽红—亮橙干涉海）
    beat = (
        np.cos(2 * np.pi * (E / 14.0) + 1.4 * np.sin(2 * np.pi * T / 0.50))
        * np.cos(2 * np.pi * (T / 0.25) + 0.30 * E / 35.0)
    )

    # 标志性亮黄色发光小点（在炽红/橙色基底上的光滑局部谷点，对应 -3.8 ~ -5.2 dB）
    yellow_specks = gaussian_filter((rng.random(T.shape) > 0.9966).astype(float), sigma=(1.9, 1.9))
    yellow_specks /= yellow_specks.max() + 1e-9

    # 少量高能拱顶内的深蓝干涉暗孔
    dark_holes = gaussian_filter((rng.random(T.shape) > 0.9980).astype(float), sigma=(1.8, 1.8))
    dark_holes /= dark_holes.max() + 1e-9

    log_p += (
        0.34 * speckle_med * active_mask
        + 0.26 * speckle_soft * active_mask
        + 0.34 * beat * plateau_mask
        - 3.8 * yellow_specks * plateau_mask * np.clip((log_p + 4.4) / 3.2, 0.0, 1.0)
        - 2.6 * dark_holes * upper_mask
    )

    # 顶部纯净深蓝边界
    top_fade = 1.0 / (1.0 + np.exp((E - 294.0) / 7.5))
    log_p = -14.0 + (log_p + 14.0) * top_fade

    # 柔和微滤以匹配原图小波谱平滑发光质地（消除细碎颗粒噪点）
    log_p = gaussian_filter(log_p, sigma=(1.05, 1.05))
    return np.clip(log_p, -14.0, 0.0)


def _generate_spectrum(e, seed=268):
    """合成高次谐波产额对数曲线（eV -> a.u. log scale）。"""
    rng = np.random.default_rng(seed)

    # 分段物理包络：低能尖峰 -> 第一平台 -> He+ 陡降 -> 第二平台 (DER) -> 截止后衰减
    env = np.zeros_like(e, dtype=np.float64)

    # 1. 低能基频附近尖峰（E ~ 3 eV 达 ~5.2）
    peak0 = 5.4 * np.exp(-((e - 3.2) / 2.2) ** 2)
    dip0 = -2.2 * np.exp(-((e - 9.2) / 3.0) ** 2)

    # 2. 第一平台 (10 - 131 eV) 温和下降: +1.5 -> +0.85
    p1 = 1.55 - 0.0045 * e
    # 3. 131 - 161 eV (He -> He+) 过渡下降: +0.9 -> -1.4
    s_he = 1.0 / (1.0 + np.exp((e - 142.0) / 8.5))
    # 4. 161 - 220 eV 陡降: -1.4 -> -10.5
    drop1 = -11.5 / (1.0 + np.exp(-(e - 189.0) / 14.0))
    # 5. 220 - 266 eV 第二缓平台 (DER 截止前)
    # 6. 266 - 330 eV 截止后继续跌至 -14.8
    drop2 = -4.2 / (1.0 + np.exp(-(e - 279.0) / 9.5))

    env = p1 + drop1 + drop2 + peak0 + dip0
    # 稍微修正 130-150 eV 处的轻微鼓包和 225-260 eV 处的平肩
    env += 0.95 * np.exp(-((e - 134.0) / 13.0) ** 2)
    env += 1.05 * np.exp(-((e - 245.0) / 18.0) ** 2)
    env += 0.25 * (1.0 - s_he) * np.exp(-((e - 168.0) / 15.0) ** 2)

    # 高频谐波级次振荡（奇次谐波峰谷，周期约 3.1 eV，叠加多频率调制产生真实不规则性）
    # 对应 800 nm 激光（光子能量 1.55 eV），奇次谐波间隔 ~3.1 eV
    harmonic_osc = (
        0.72 * np.cos(2 * np.pi * e / 3.10 + 0.4)
        + 0.48 * np.cos(2 * np.pi * e / 5.45 + 1.2)
        + 0.34 * np.cos(2 * np.pi * e / 8.70 + 2.5)
        + 0.28 * np.sin(2 * np.pi * e / 2.18 + 0.9)
    )
    # 低频随机起伏
    noise = gaussian_filter(rng.normal(0.0, 1.0, size=e.shape), sigma=2.0)
    noise = noise / (np.std(noise) + 1e-12) * 0.55

    # 振荡幅度随能量区间略微变化（170-215 eV 剧烈起伏，220-260 eV 较整齐，>285 eV 触底抖动）
    amp_env = (
        0.82
        + 0.45 * np.exp(-((e - 190.0) / 24.0) ** 2)
        - 0.22 * np.exp(-((e - 242.0) / 20.0) ** 2)
        - 0.25 * (1.0 / (1.0 + np.exp(-(e - 295.0) / 10.0)))
    )

    y = env + amp_env * (harmonic_osc * 0.78 + noise)

    # 复刻原图中若干标志性的深谷尖刺（增强视觉还原度）
    notches = [
        (48.5, -2.3, 0.9),
        (73.2, -3.1, 0.9),
        (106.0, -1.9, 1.1),
        (147.0, -1.7, 1.1),
        (178.5, -2.4, 1.0),
        (201.0, -2.3, 1.1),
        (216.0, -2.1, 1.2),
        (289.5, -2.1, 1.3),
        (294.0, -1.8, 1.2),
    ]
    for pos, depth, width in notches:
        y += depth * np.exp(-((e - pos) / width) ** 2)

    # 200 eV 左侧稍微收紧，确保在 E=0 处从 ~0 附近陡升
    start_mask = np.clip(e / 3.0, 0.0, 1.0)
    y[0:10] = y[0:10] * start_mask[0:10]

    # 精确裁剪至原图可见范围 [-15.0, 5.8]
    y = np.clip(y, -15.0, 5.8)
    return y


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = _build_default_cmap()

    if pal_env or custom_env:
        pal = get_palette("auto")
        color_curve = pal[0]
        color_he_b = pal[1 % len(pal)]
        color_he_plus_b = pal[2 % len(pal)]
        color_der_b = pal[3 % len(pal)]
        # 在换色模式下依然保持热图上的参考线高对比可读
        line_der_a = "#FFE93B"
        line_he_plus_a = "#FF4FD8"
        line_he_a = "#FFFFFF"
    else:
        color_curve = "#0D70B8"
        color_he_b = "#E10A01"
        color_he_plus_b = "#FE6503"
        color_der_b = "#0A22D8"
        line_der_a = "#F5EC16"
        line_he_plus_a = "#FF00FF"
        line_he_a = "#FFFFFF"

    # 生成数据
    t = np.linspace(0.28, 8.52, 620)
    e_img = np.linspace(22.0, 330.0, 420)
    spec = _generate_spectrogram(t, e_img)

    e_line = np.linspace(0.0, 330.0, 1200)
    yield_line = _generate_spectrum(e_line)

    # 创建复合画布，纵横比对齐原图 (1056 / 1025 ≈ 1.030)
    fig = plt.figure(figsize=(8.0, 7.765), facecolor="#FFFFFF")

    # 手工精排坐标轴位置（确保与原图比例、色条、面板标签完全吻合且无重叠）
    ax_a = fig.add_axes([0.105, 0.525, 0.785, 0.440])
    cax = fig.add_axes([0.908, 0.525, 0.025, 0.440])
    ax_b = fig.add_axes([0.105, 0.088, 0.865, 0.348])

    # ---------- 面板 a：时频联合演化谱热图 ----------
    im = ax_a.imshow(
        spec,
        extent=[t[0], t[-1], e_img[0], e_img[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-14.0,
        vmax=0.0,
        interpolation="bilinear",
    )

    # 参考水平虚线（平方点状粗线）
    e_he = 131.0
    e_he_plus = 161.0
    e_der = 266.0

    for y_val, col in [(e_der, line_der_a), (e_he_plus, line_he_plus_a), (e_he, line_he_a)]:
        ax_a.axhline(y_val, color=col, linestyle=(0, (1.2, 1.35)), linewidth=2.9, zorder=4)

    # 面板 a 内部文字标注（位于深蓝背景上，清晰高对比）
    ax_a.text(
        0.42,
        312.0,
        "理论计算\n对数标度",
        color="#FFFFFF",
        fontsize=12.0,
        va="top",
        ha="left",
        linespacing=1.28,
        zorder=5,
    )
    ax_a.text(8.20, e_der + 7.5, "DER 截止", color=line_der_a, fontsize=11.5, va="bottom", ha="right", zorder=5)
    ax_a.text(8.20, e_he_plus + 7.5, r"$\mathrm{He}^+$", color=line_he_plus_a, fontsize=11.5, va="bottom", ha="right", zorder=5)
    ax_a.text(8.20, e_he + 7.5, r"$\mathrm{He}$", color=line_he_a, fontsize=11.5, va="bottom", ha="right", zorder=5)

    ax_a.set_xlim(t[0], t[-1])
    ax_a.set_ylim(e_img[0], e_img[-1])
    ax_a.set_xticks([1, 2, 3, 4, 5, 6, 7, 8])
    ax_a.set_yticks([50, 100, 150, 200, 250, 300])
    ax_a.set_xlabel("驱动激光时间 (周期)", fontsize=12.8, labelpad=6)
    ax_a.set_ylabel("高次谐波光子能量 (eV)", fontsize=12.8, labelpad=7)
    ax_a.tick_params(axis="both", which="major", direction="in", length=3.5, width=0.85, labelsize=10.8, color="#222222", pad=5)
    for spine in ax_a.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#111111")

    # 色条
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0, -2, -4, -6, -8, -10, -12, -14])
    cbar.ax.tick_params(axis="y", direction="in", length=3.0, width=0.8, labelsize=10.5, pad=4)
    cbar.outline.set_linewidth(0.95)
    cbar.outline.set_edgecolor("#111111")

    # ---------- 面板 b：谐波阶次产额曲线 ----------
    ax_b.plot(e_line, yield_line, color=color_curve, linewidth=1.65, solid_joinstyle="round", zorder=3)

    # 垂直截止能量参考虚线
    for x_val, col in [(e_he, color_he_b), (e_he_plus, color_he_plus_b), (e_der, color_der_b)]:
        ax_b.axvline(x_val, color=col, linestyle=(0, (2.2, 1.8)), linewidth=2.1, zorder=4)

    # 面板 b 内部标签
    ax_b.text(e_he - 4.0, 3.85, r"$\mathrm{He}$", color=color_he_b, fontsize=11.8, va="center", ha="right", zorder=5)
    ax_b.text(e_he_plus + 4.0, 3.85, r"$\mathrm{He}^+$", color=color_he_plus_b, fontsize=11.8, va="center", ha="left", zorder=5)
    ax_b.text(e_der + 5.0, 3.1, "DER\n截止", color=color_der_b, fontsize=11.5, va="center", ha="left", linespacing=1.18, zorder=5)

    ax_b.text(
        10.5,
        -6.3,
        "理论计算\n对数标度",
        color="#111111",
        fontsize=12.0,
        va="top",
        ha="left",
        linespacing=1.28,
        zorder=5,
    )
    ax_b.text(
        10.5,
        -12.5,
        r"$I_{\mathrm{Laser}} = 2.25 \times 10^{15}\ \mathrm{W\ cm}^{-2}$",
        color="#111111",
        fontsize=11.8,
        va="center",
        ha="left",
        zorder=5,
    )

    ax_b.set_xlim(0.0, 330.0)
    ax_b.set_ylim(-15.0, 6.6)
    ax_b.set_xticks([0, 50, 100, 150, 200, 250, 300])
    ax_b.set_yticks([-15, -10, -5, 0, 5])
    ax_b.set_xlabel("高次谐波光子能量 (eV)", fontsize=12.8, labelpad=6)
    ax_b.set_ylabel("谐波产额 (a.u.)", fontsize=12.8, labelpad=7)
    ax_b.tick_params(axis="both", which="major", direction="in", length=4.0, width=0.9, labelsize=10.8, pad=5)
    for spine in ax_b.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#111111")

    # 面板编号 a / b（左上角无框粗体小写）
    fig.text(0.015, 0.968, "a", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.015, 0.445, "b", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
