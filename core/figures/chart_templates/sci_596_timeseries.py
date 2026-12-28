"""Standalone 1:1 replication of multi-channel pulse time-series figure (d00596).

Fully localized in Chinese and desensitized to generic signal-channel terminology.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


def _resolve_colors(n: int = 6):
    """Use exact reference hues by default; honor theme recolor env hooks."""
    default_colors = [
        "#D86034",  # 通道 1: 橙红
        "#2F71B3",  # 通道 2: 钴蓝
        "#3B6452",  # 通道 3: 深森绿
        "#48B992",  # 通道 4: 薄荷青绿
        "#F0A53B",  # 通道 5: 琥珀黄橙
        "#AD7AA2",  # 通道 6: 灰紫粉
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < n and cmap_env:
            cmap = plt.get_cmap(cmap_env)
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, n)]
        elif len(pal) < n:
            pal = (pal * ((n // max(len(pal), 1)) + 1))[:n]
        return pal[:n], True
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, n)], True
    return default_colors[:n], False


def _build_spike_times(rng: np.random.Generator, duration: float, mode: str) -> np.ndarray:
    """Generate realistic clustered pulse event times matching each channel density."""
    if mode == "ch1":
        # 中高密度，成簇分布，中间有数个明显静默段
        clusters = [
            (0.24, 0.42, 4),
            (0.47, 0.56, 2),
            (0.66, 0.82, 4),
            (1.04, 1.38, 6),
            (1.64, 1.96, 6),
            (2.05, 2.38, 7),
            (2.47, 2.62, 2),
        ]
    elif mode == "ch2":
        # 高密度，保留若干自然短间隙，避免圆点连成死板实线
        clusters = [
            (0.03, 0.25, 5),
            (0.32, 0.58, 6),
            (0.65, 1.00, 8),
            (1.09, 1.40, 7),
            (1.56, 1.95, 8),
            (2.06, 2.38, 7),
            (2.49, 2.71, 5),
        ]
    elif mode == "ch3":
        # 极稀疏，仅 4 个紧凑的双/三脉冲簇
        clusters = [
            (0.30, 0.39, 3),
            (0.75, 0.86, 3),
            (2.33, 2.38, 2),
            (2.65, 2.70, 2),
        ]
    elif mode == "ch4":
        # 高密度，成簇分布并带少量自然间断
        clusters = [
            (0.06, 0.24, 4),
            (0.32, 0.62, 7),
            (0.70, 1.04, 7),
            (1.14, 1.44, 6),
            (1.58, 1.72, 3),
            (1.82, 2.04, 5),
            (2.14, 2.31, 4),
            (2.39, 2.68, 6),
        ]
    elif mode == "ch5":
        # 中等密度，脉冲间距略宽，尖峰突出
        clusters = [
            (0.03, 0.32, 3),
            (0.40, 0.62, 3),
            (0.70, 0.98, 3),
            (1.06, 1.36, 4),
            (1.44, 1.72, 4),
            (1.78, 1.92, 3),
            (2.06, 2.34, 5),
            (2.41, 2.68, 5),
        ]
    else:
        # 通道 6: 较高密度，整体连续带小空隙
        clusters = [
            (0.11, 0.20, 2),
            (0.25, 0.60, 7),
            (0.68, 0.94, 5),
            (1.02, 1.38, 7),
            (1.52, 1.70, 3),
            (1.78, 2.04, 5),
            (2.14, 2.38, 5),
            (2.46, 2.65, 3),
        ]

    pts = []
    for t0, t1, count in clusters:
        if count == 1:
            pts.append(0.5 * (t0 + t1))
        else:
            base = np.linspace(t0, t1, count)
            span = (t1 - t0) / max(count, 1)
            jitter = rng.uniform(-0.32 * span, 0.32 * span, size=count)
            pts.extend(np.clip(base + jitter, 0.02, duration - 0.02))
    arr = np.sort(np.asarray(pts, dtype=float))
    # 确保最小间距，避免圆点粘连重叠
    if len(arr) > 1:
        kept = [arr[0]]
        for x in arr[1:]:
            if x - kept[-1] >= 0.038:
                kept.append(x)
        arr = np.asarray(kept, dtype=float)
    return arr


def _make_trace(
    t: np.ndarray,
    spikes: np.ndarray,
    rng: np.random.Generator,
    noise_sd: float,
    spike_amp: float,
    spike_width: float,
    extra_sub_spikes: int,
    bg_drift_amp: float,
):
    """Synthesize a realistic high-frequency noisy signal with sharp upward pulses."""
    n = len(t)
    # 带轻微时间相关的背景噪声，呈现致密带状质感
    white = rng.normal(0.0, 1.0, size=n)
    drift = np.convolve(rng.normal(0.0, 1.0, size=n + 24), np.hanning(25) / np.hanning(25).sum(), mode="valid")
    y = noise_sd * (0.90 * white + 0.35 * np.roll(white, 1) * 0.4) + bg_drift_amp * drift

    # 添加被检测到的主脉冲（非对称快升慢降尖峰）
    for sp in spikes:
        dt = t - sp
        amp = spike_amp * rng.uniform(0.72, 1.28)
        mask = (dt >= -spike_width * 2.5) & (dt <= spike_width * 5.0)
        dm = dt[mask]
        pulse = np.where(dm < 0, np.exp(dm / (spike_width * 0.75)), np.exp(-dm / (spike_width * 1.15)))
        y[mask] += amp * pulse

    # 添加少量未达标的小波动尖峰，使视觉更自然
    if extra_sub_spikes > 0:
        sub_pos = rng.uniform(0.02, t[-1] - 0.02, size=extra_sub_spikes)
        for sp in sub_pos:
            dt = t - sp
            amp = spike_amp * rng.uniform(0.28, 0.56)
            mask = (dt >= -spike_width * 2.0) & (dt <= spike_width * 4.0)
            dm = dt[mask]
            pulse = np.where(dm < 0, np.exp(dm / (spike_width * 0.8)), np.exp(-dm / (spike_width * 1.1)))
            y[mask] += amp * pulse

    return y


def _make_avg_waveform(t_ms: np.ndarray, peak: float, tau_rise: float, tau_decay: float, seed: int) -> np.ndarray:
    """Create sharp cusp-like event-triggered average waveform centered at 0 ms."""
    rng = np.random.default_rng(seed)
    w = np.where(
        t_ms < 0,
        np.exp(t_ms / tau_rise),
        np.exp(-t_ms / tau_decay),
    )
    # 轻微归零尾端，使左右两端贴近基线
    edge_taper = np.clip(1.0 - np.exp(-(5.0 - np.abs(t_ms)) / 0.8), 0.0, 1.0)
    w = w * (0.22 + 0.78 * edge_taper)
    w -= w.min()
    w = w / (w.max() + 1e-12) * peak
    # 极微弱的自然记录纹理
    micro = np.convolve(rng.normal(0.0, 0.015 * peak, size=len(t_ms) + 6), np.ones(7) / 7.0, mode="valid")
    w += micro * (0.4 + 0.6 * np.exp(-np.abs(t_ms) / 3.0))
    w[0] *= 0.85
    w[-1] *= 0.85
    return w


def build_figure() -> plt.Figure:
    colors, recolored = _resolve_colors(6)
    rng = np.random.default_rng(20260416)

    duration = 2.75  # s (使 1 s 比例尺约占主波形宽度的 36.4%)
    n_pts = 1850
    t = np.linspace(0.0, duration, n_pts)
    t_ms = np.linspace(-5.0, 5.0, 220)

    # 6 个通道配置（已脱敏中文化）
    channels = [
        {
            "label": "通道 1\n(主/辅)",
            "mode": "ch1",
            "noise_sd": 0.23,
            "spike_amp": 1.80,
            "spike_width": 0.0022,
            "extra": 16,
            "drift": 0.09,
            "dot_y": 1.24,
            "avg_peak": 2.48,
            "tau_r": 1.55,
            "tau_d": 1.85,
            "baseline_shift": -0.10,
        },
        {
            "label": "通道 2",
            "mode": "ch2",
            "noise_sd": 0.30,
            "spike_amp": 1.42,
            "spike_width": 0.0024,
            "extra": 26,
            "drift": 0.15,
            "dot_y": 1.44,
            "avg_peak": 0.92,
            "tau_r": 1.65,
            "tau_d": 1.95,
            "baseline_shift": -0.12,
        },
        {
            "label": "通道 3",
            "mode": "ch3",
            "noise_sd": 0.21,
            "spike_amp": 2.15,
            "spike_width": 0.0020,
            "extra": 7,
            "drift": 0.07,
            "dot_y": 1.28,
            "avg_peak": 2.82,
            "tau_r": 1.45,
            "tau_d": 1.75,
            "baseline_shift": -0.12,
        },
        {
            "label": "通道 4",
            "mode": "ch4",
            "noise_sd": 0.28,
            "spike_amp": 1.22,
            "spike_width": 0.0023,
            "extra": 30,
            "drift": 0.13,
            "dot_y": 1.38,
            "avg_peak": 0.90,
            "tau_r": 1.65,
            "tau_d": 1.95,
            "baseline_shift": -0.12,
        },
        {
            "label": "通道 5",
            "mode": "ch5",
            "noise_sd": 0.25,
            "spike_amp": 1.74,
            "spike_width": 0.0023,
            "extra": 22,
            "drift": 0.12,
            "dot_y": 1.36,
            "avg_peak": 1.55,
            "tau_r": 1.60,
            "tau_d": 1.90,
            "baseline_shift": -0.12,
        },
        {
            "label": "通道 6",
            "mode": "ch6",
            "noise_sd": 0.24,
            "spike_amp": 1.52,
            "spike_width": 0.0023,
            "extra": 20,
            "drift": 0.11,
            "dot_y": 1.36,
            "avg_peak": 1.48,
            "tau_r": 1.55,
            "tau_d": 1.88,
            "baseline_shift": -0.10,
        },
    ]

    # 画布尺寸精确匹配参考图比例 (458 x 436, AR=1.050)
    fig = plt.figure(figsize=(4.58, 4.36), dpi=240, facecolor="#FFFFFF")

    # 主时序波形与右侧平均波形使用统一水平布局（左侧留出舒适呼吸间距）
    trace_x0, trace_w = 0.270, 0.472
    avg_x0, avg_w = 0.762, 0.098
    row_tops = [0.898, 0.774, 0.650, 0.526, 0.402, 0.278]
    row_h = 0.114

    # 左侧垂直灰条与通道组标题
    bar_x = 0.132
    bar_color = "#9E9E9E"
    fig.lines.append(
        matplotlib.lines.Line2D(
            [bar_x, bar_x],
            [row_tops[-1] - row_h + 0.015, row_tops[0] + 0.002],
            transform=fig.transFigure,
            color=bar_color,
            linewidth=2.0,
            solid_capstyle="butt",
        )
    )
    fig.text(
        0.096,
        0.535,
        "输出通道",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="normal",
        color="#111111",
    )

    for idx, ch in enumerate(channels):
        color = colors[idx]
        y_top = row_tops[idx]
        y_bottom = y_top - row_h

        # 通道文字标签（与灰条右侧对齐，贴合各行上部）
        lbl_y = y_top - 0.028 if "\n" in ch["label"] else y_top - 0.016
        fig.text(
            0.145,
            lbl_y,
            ch["label"],
            ha="left",
            va="center",
            fontsize=10.5,
            linespacing=1.18,
            color="#111111",
        )

        # 生成时序数据与检测脉冲点
        spikes = _build_spike_times(rng, duration, ch["mode"])
        y_trace = _make_trace(
            t,
            spikes,
            rng,
            noise_sd=ch["noise_sd"],
            spike_amp=ch["spike_amp"],
            spike_width=ch["spike_width"],
            extra_sub_spikes=ch["extra"],
            bg_drift_amp=ch["drift"],
        )

        # 主时序子图
        ax_tr = fig.add_axes([trace_x0, y_bottom, trace_w, row_h])
        ax_tr.set_facecolor("none")
        ax_tr.plot(t, y_trace, color=color, linewidth=0.72, alpha=0.95, zorder=2, solid_joinstyle="round")
        ax_tr.scatter(
            spikes,
            np.full_like(spikes, ch["dot_y"]),
            s=8.8,
            facecolors="none",
            edgecolors="#141414",
            linewidths=0.58,
            zorder=4,
            clip_on=False,
        )
        ax_tr.set_xlim(0.0, duration)
        ax_tr.set_ylim(-0.92, 2.02)
        ax_tr.axis("off")

        # 右侧事件平均波形子图
        # 为保证各行峰高比例真实一致，统一使用同一 y 范围 [-0.45, 3.25]
        # 其中 2.0 个单位对应右下角 "2% 相对变化" 比例尺
        ax_av = fig.add_axes([avg_x0, y_bottom, avg_w, row_h])
        ax_av.set_facecolor("none")
        avg_y = _make_avg_waveform(t_ms, ch["avg_peak"], ch["tau_r"], ch["tau_d"], seed=100 + idx * 17)
        ax_av.plot(
            t_ms,
            avg_y + ch["baseline_shift"],
            color=color,
            linewidth=1.45,
            solid_joinstyle="round",
            solid_capstyle="round",
        )
        ax_av.set_xlim(-5.2, 5.2)
        ax_av.set_ylim(-0.45, 3.25)
        ax_av.axis("off")

    # 左下角时间比例尺：1 s
    scale_y = 0.145
    one_s_w = trace_w * (1.0 / duration)
    fig.lines.append(
        matplotlib.lines.Line2D(
            [trace_x0, trace_x0 + one_s_w],
            [scale_y, scale_y],
            transform=fig.transFigure,
            color="#111111",
            linewidth=1.6,
            solid_capstyle="butt",
        )
    )
    fig.text(
        trace_x0 + 0.5 * one_s_w,
        scale_y - 0.036,
        "1 s",
        ha="center",
        va="center",
        fontsize=11.0,
        color="#111111",
    )

    # 右下角时间比例尺：5 ms（长度等于平均波形窗宽 10 ms 的一半）
    five_ms_w = avg_w * (5.0 / 10.4)
    ms_x0 = avg_x0 + 0.002
    fig.lines.append(
        matplotlib.lines.Line2D(
            [ms_x0, ms_x0 + five_ms_w],
            [scale_y, scale_y],
            transform=fig.transFigure,
            color="#111111",
            linewidth=1.6,
            solid_capstyle="butt",
        )
    )
    fig.text(
        ms_x0 + 0.5 * five_ms_w,
        scale_y - 0.036,
        "5 ms",
        ha="center",
        va="center",
        fontsize=11.0,
        color="#111111",
    )

    # 右下角幅值比例尺：2% 相对变化（严格对应平均波形坐标系中的 2.0 单位）
    vbar_h = row_h * (2.0 / (3.25 - (-0.45)))
    vbar_y0 = row_tops[-1] - row_h + row_h * ((0.0 - (-0.45)) / (3.25 - (-0.45)))
    vbar_x = avg_x0 + avg_w + 0.016
    fig.lines.append(
        matplotlib.lines.Line2D(
            [vbar_x, vbar_x],
            [vbar_y0, vbar_y0 + vbar_h],
            transform=fig.transFigure,
            color="#111111",
            linewidth=1.6,
            solid_capstyle="butt",
        )
    )
    fig.text(
        vbar_x + 0.032,
        vbar_y0 + 0.5 * vbar_h,
        "2% 相对变化",
        rotation=90,
        ha="center",
        va="center",
        fontsize=9.2,
        color="#111111",
    )

    # 隐藏锚点确保 bbox_inches="tight" 与参考图留白比例接近 1:1
    fig.text(0.055, 0.945, " ", fontsize=2)
    fig.text(0.955, 0.070, " ", fontsize=2)

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
