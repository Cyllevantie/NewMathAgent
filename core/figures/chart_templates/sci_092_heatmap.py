# -*- coding: utf-8 -*-
"""
二维相干拉比振荡干涉条纹伪彩热图（1:1 像素级复刻 Nature Electronics 风格）
支持环境变量 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。
"""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# 兼容接入 NewMathAgent 统一配色引擎
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 字体与排版规范
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图色条精确采样的 Nature Electronics 高对比紫-洋红-橙-金渐变色标
NAT_ELEC_STOPS = [
    (0.00, "#02020E"),
    (0.15, "#2D0B59"),
    (0.30, "#6C186E"),
    (0.45, "#A92E5F"),
    (0.60, "#DE5238"),
    (0.75, "#F98D0A"),
    (0.88, "#F8CD37"),
    (1.00, "#F5F992"),
]


def resolve_colormap():
    """默认使用原图精确取色伪彩；当环境变量存在时实时切换至目标主题。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        if get_colormap is not None:
            try:
                return get_colormap(cmap_env)
            except Exception:
                pass
        return plt.get_cmap(cmap_env)

    if (pal_env or cust_env) and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 3:
                return LinearSegmentedColormap.from_list("nma_rabi_pal", pal[:6], N=512)
        except Exception:
            pass

    return LinearSegmentedColormap.from_list("nat_elec_inferno", NAT_ELEC_STOPS, N=512)


def generate_rabi_dataset(nx=620, ny=520, seed=202509):
    """
    基于双势阱交换耦合相干演化模型合成二维拉比振荡干涉条纹与真实频谱。
    f(eps) = A * 0.5 * (sqrt(eps^2 + 4*tc^2) + eps) + c  (MHz)
    """
    rng = np.random.default_rng(seed)

    eps = np.linspace(0.0, -10.0, nx)  # 横轴：失谐参数 δɛ (mV)，左 0 右 -10
    t_ns = np.linspace(0.0, 100.0, ny)  # 纵轴：脉冲时长 (ns)，下 0 上 100
    EE, TT = np.meshgrid(eps, t_ns)

    # 电荷噪声引起的微弱列间相位/失谐抖动（模拟实测漂移）
    col_jitter = rng.normal(0.0, 0.012, size=nx)
    # 平滑低频漂移
    kernel = np.hanning(7)
    kernel /= kernel.sum()
    col_drift = np.convolve(rng.normal(0.0, 0.018, size=nx), kernel, mode="same")
    eps_eff = eps + col_jitter + col_drift

    # 模拟 eps ≈ -1.5 mV 处典型电荷跃迁微扰
    jump_idx = np.argmin(np.abs(eps + 1.50))
    eps_eff[:jump_idx] += 0.035

    # 双量子态交换耦合频率规律（与原图精确反演吻合）
    A_freq = 994.65
    tc_mv = 1.09
    c_off = -38.15
    f_mhz = A_freq * 0.5 * (np.sqrt(eps_eff**2 + 4.0 * tc_mv**2) + eps_eff) + c_off
    f_mhz = np.clip(f_mhz, 25.0, 1200.0)

    # 计算频域灵敏度 |df/dε| 以物理刻画退相干速率 Γ(ε)
    df_deps = np.abs(np.gradient(f_mhz, eps))
    gamma_t = 0.0022 + 0.00018 * df_deps  # (ns^-1)

    # 针对各列二维广播
    FF = f_mhz[np.newaxis, :]          # MHz
    GG = gamma_t[np.newaxis, :]        # ns^-1

    # 脉冲上升沿延迟 t0 ≈ 1.45 ns（自然再现底部 t≈1.4ns 暗紫干涉带，t=0 处呈亮橙红）
    t0 = 1.45
    phase = 2.0 * np.pi * (FF * 1e-3) * (TT - t0) + np.pi

    # 相干包络（高斯 + 指数混合退相干，失谐越大相干越持久）
    envelope = np.exp(-0.5 * (TT * GG * 1.12) ** 2) * np.exp(-TT * 0.0022)
    # 低失谐处高频读出可见度衰减，高失谐处高对比度深紫—亮金干涉条纹
    vis = 0.42 * (0.42 + 0.58 * (1.0 - np.exp(-np.abs(EE) / 2.1)))

    # 干净干涉信号（中心略微偏向亮区以凸显鲜明黄金亮纹）
    clean_signal = 0.495 + vis * envelope * np.cos(phase)

    # 列间微弱读出基准起伏（复现实验条纹中的淡淡垂直纹理）
    col_gain = 1.0 + np.convolve(rng.normal(0.0, 0.042, size=nx), np.ones(3) / 3.0, mode="same")
    col_offset = np.convolve(rng.normal(0.0, 0.015, size=nx), np.ones(5) / 5.0, mode="same")
    # 轻微垂直暗纹（模拟个别采样列信号波动）
    streak_locs = [-4.25, -5.05, -6.48, -1.50]
    streak_mask = np.zeros(nx)
    for loc in streak_locs:
        streak_mask += np.exp(-0.5 * ((eps - loc) / 0.060) ** 2)
    streak_att = 1.0 - 0.13 * streak_mask

    ps_map = 0.495 + (clean_signal - 0.495) * col_gain[np.newaxis, :] * streak_att[np.newaxis, :] + col_offset[np.newaxis, :]

    # eps ≈ -1.5 mV 处局部暗缝微扰
    notch_x = np.exp(-0.5 * ((EE + 1.50) / 0.030) ** 2)
    notch_t = np.exp(-0.5 * ((TT - 48.0) / 9.0) ** 2)
    ps_map -= 0.17 * notch_x * notch_t

    # 精细实验读出噪声
    readout_noise = rng.normal(0.0, 0.056, size=ps_map.shape)
    ps_map = np.clip(ps_map + readout_noise, 0.05, 0.96)

    # 对真实二维振荡信号沿时间轴做快速傅里叶变换（用于内嵌频谱图）
    dt_ns = t_ns[1] - t_ns[0]
    n_fft = 2048
    win = np.hanning(ny)[:, np.newaxis]
    sig_centered = (clean_signal - clean_signal.mean(axis=0, keepdims=True)) * win
    fft_mag = np.abs(np.fft.rfft(sig_centered, n=n_fft, axis=0))
    freqs_mhz = np.fft.rfftfreq(n_fft, d=dt_ns) * 1000.0

    # 截取内嵌图频率范围 [50, 420] MHz，呈现纤细淡雅的真实主频脊线
    f_mask = (freqs_mhz >= 50.0) & (freqs_mhz <= 420.0)
    fft_sub = fft_mag[f_mask, :]
    freqs_sub = freqs_mhz[f_mask]
    col_norm = np.max(fft_sub, axis=0, keepdims=True) + 1e-9
    amp_weight = np.clip((col_norm / np.max(col_norm)) ** 2.3, 0.0, 1.0)
    # 提高脊线锐度并压低高频端透明度，复现原图精致灰黑细弧线
    freq_fade = np.clip(1.0 - (freqs_sub[:, np.newaxis] - 210.0) / 185.0, 0.0, 1.0)
    fft_disp = ((fft_sub / col_norm) ** 4.2) * (0.12 + 0.88 * amp_weight) * (freq_fade ** 0.7)

    return eps, t_ns, ps_map, freqs_sub, fft_disp


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00092.png")
    cmap = resolve_colormap()

    eps, t_ns, ps_map, freqs_sub, fft_disp = generate_rabi_dataset()

    # 精确匹配原图 1392x757 (ar = 1.839)
    fig = plt.figure(figsize=(9.2, 5.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.105, 0.155, 0.768, 0.735])

    im = ax.imshow(
        ps_map,
        origin="lower",
        aspect="auto",
        extent=[0.0, -10.0, 0.0, 100.0],
        cmap=cmap,
        vmin=0.10,
        vmax=0.90,
        interpolation="bilinear",
    )

    # 坐标轴刻度与外观（与原图 1:1 对应）
    ax.set_xlim(0.0, -10.0)
    ax.set_ylim(0.0, 100.0)
    ax.set_xticks(np.arange(0, -11, -1))
    ax.set_xticklabels(["0", "−1", "−2", "−3", "−4", "−5", "−6", "−7", "−8", "−9", "−10"], fontsize=11.5)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=11.5)

    ax.set_xlabel(r"失谐参数 $\delta\varepsilon$ (mV)", fontsize=13.5, labelpad=7, color="#111827")
    ax.set_ylabel("脉冲时长 (ns)", fontsize=13.5, labelpad=8, color="#111827")

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.9, colors="#111827", pad=5)
    for spine in ax.spines.values():
        spine.set_linewidth(0.9)
        spine.set_color("#111827")

    # 左上角面板标签 d
    fig.text(
        0.032, 0.942, "d",
        fontsize=20, fontweight="bold", color="#000000",
        ha="left", va="top",
    )

    # 内嵌白底 FFT 频谱图（精准覆盖左上角 x: [0, -2.5], y: [56.5, 100]）
    ax_ins = ax.inset_axes([0.00, 0.562, 0.258, 0.438], facecolor="#FFFFFF")
    ax_ins.imshow(
        fft_disp,
        origin="lower",
        aspect="auto",
        extent=[0.0, -10.0, freqs_sub[0], freqs_sub[-1]],
        cmap="Greys",
        vmin=0.08,
        vmax=1.08,
        interpolation="bilinear",
    )
    ax_ins.set_xlim(0.0, -10.0)
    ax_ins.set_ylim(50.0, 420.0)
    ax_ins.set_xticks([])
    ax_ins.yaxis.tick_right()
    ax_ins.set_yticks([100, 400])
    ax_ins.set_yticklabels(["100", "400"], fontsize=11.0, color="#FFFFFF")
    ax_ins.tick_params(axis="y", which="major", direction="out", length=3.8, width=1.0, colors="#FFFFFF", pad=3)

    for spine in ax_ins.spines.values():
        spine.set_linewidth(0.85)
        spine.set_color("#111827")

    # 内嵌图白色标签（位于主热图紫红底上，高对比度清晰可读）
    ax.text(
        -2.68, 79.0, r"$f$ (MHz)",
        color="#FFFFFF", fontsize=11.8, ha="left", va="center",
        zorder=8,
    )
    ax.text(
        -1.32, 51.5, r"$\delta\varepsilon$",
        color="#FFFFFF", fontsize=12.2, ha="center", va="center",
        zorder=8,
    )

    # 右侧细长色条（精确匹配原图高度比例与刻度 0.1 / 0.5 / 0.9）
    cax = fig.add_axes([0.892, 0.165, 0.014, 0.715])
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    cbar.set_ticks([0.1, 0.5, 0.9])
    cbar.set_ticklabels(["0.1", "0.5", "0.9"])
    cbar.ax.tick_params(labelsize=11.5, length=4.0, width=0.9, colors="#111827", pad=5)
    cbar.set_label(r"$P_{\mathrm{S}}$", fontsize=13.5, rotation=270, labelpad=18, color="#111827")
    cbar.outline.set_linewidth(0.9)
    cbar.outline.set_edgecolor("#111827")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
