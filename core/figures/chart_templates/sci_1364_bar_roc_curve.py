# -*- coding: utf-8 -*-
"""
1:1 Pure-code Matplotlib replication of d08907
(Multi-panel time-series classification, regression, waveform reconstruction,
dense scatter regression, ROC curves, and multimodal QA evaluation).
Chinese-localized and domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import norm

# Standard portable import header
_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return default reference colors, or theme-recolored colors when env overrides exist."""
    recolor_palette = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
        bar9 = [mcolors.to_hex(cmap(x)) for x in np.linspace(0.12, 0.92, 9)]
        roc9 = [mcolors.to_hex(cmap(x)) for x in np.linspace(0.10, 0.90, 9)]
        scat_a = mcolors.to_hex(cmap(0.82))
        scat_b = mcolors.to_hex(cmap(0.22))
        wf_cols = [mcolors.to_hex(cmap(x)) for x in np.linspace(0.18, 0.88, 6)]
        f_cols = [mcolors.to_hex(cmap(0.20)), mcolors.to_hex(cmap(0.50)), mcolors.to_hex(cmap(0.85))]
        return bar9, roc9, scat_a, scat_b, wf_cols, f_cols

    if recolor_palette or recolor_custom:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        cmap_p = mcolors.LinearSegmentedColormap.from_list("nma_theme", pal[: max(3, min(len(pal), 6))])
        bar9 = [mcolors.to_hex(cmap_p(x)) for x in np.linspace(0.0, 1.0, 9)]
        roc9 = [mcolors.to_hex(pal[i % len(pal)]) for i in range(9)]
        scat_a = pal[0]
        scat_b = pal[1 % len(pal)]
        wf_cols = [pal[i % len(pal)] for i in range(6)]
        f_cols = [pal[2 % len(pal)], pal[1 % len(pal)], pal[0]]
        return bar9, roc9, scat_a, scat_b, wf_cols, f_cols

    # Exact reference indigo -> lavender -> pale blush rose palette
    bar9 = [
        "#3A3D6A",  # ResNet1d18
        "#505480",  # ResNet1d34
        "#686B97",  # ResNet1d50
        "#7D81AC",  # ResNet1d101
        "#8F93BC",  # Inception1d
        "#B0B4D3",  # MSDNN
        "#E5E5F0",  # TSFM-Tiny
        "#ECCED9",  # TSFM-Base
        "#EFC0CE",  # TSFM-Large
    ]
    roc9 = [
        "#323560",  # ResNet1d-18
        "#484B78",  # ResNet1d-34
        "#5E6290",  # ResNet1d-50
        "#7478A6",  # ResNet1d-101
        "#898DBA",  # Inception time
        "#9FA6CC",  # MSDNN
        "#C3C8E0",  # TSFM-Tiny
        "#DBA5B8",  # TSFM-Base
        "#E5B8C8",  # TSFM-Large
    ]
    scat_a = "#E06666"  # TSFM-Tiny coral-red
    scat_b = "#7D85B9"  # AutoEncoder periwinkle
    wf_cols = [
        "#3A3D6A",  # BiLSTM
        "#5C6396",  # UNet1D
        "#8F94BA",  # AutoEncoder
        "#B0B5D6",  # TSFM-Tiny
        "#D85C68",  # TSFM-Base
        "#EA8DA0",  # TSFM-Large
    ]
    f_cols = [
        "#C8C8C8",  # 通用多模态模型 (LLaVA)
        "#9490B2",  # 融合 Transformer
        "#EBC8D8",  # TSFM
    ]
    return bar9, roc9, scat_a, scat_b, wf_cols, f_cols


def _make_bar_points(mean, sd, n, rng):
    """Generate deterministic jittered replicate points matching mean & sd closely."""
    raw = rng.normal(0.0, 1.0, size=n)
    raw = (raw - raw.mean()) / (raw.std() + 1e-12)
    return mean + raw * sd


def _plot_model_bar(ax, means, sds, models, bar_colors, title, ylabel, ylim, yticks, rng, n_pts=4):
    """Plot a 9-model bar chart with thin error bars and open circular replicate markers."""
    x = np.arange(len(models))
    ax.bar(x, means, width=0.72, color=bar_colors, edgecolor="none", zorder=2)

    for i in range(len(models)):
        pts = _make_bar_points(means[i], sds[i], n_pts, rng)
        jitter = rng.uniform(-0.10, 0.10, size=n_pts)
        # Error bar
        ax.errorbar(
            x[i],
            means[i],
            yerr=sds[i],
            fmt="none",
            ecolor="#2B2B2B",
            elinewidth=0.75,
            capsize=2.0,
            capthick=0.75,
            zorder=4,
        )
        # Hollow scatter replicate points
        ax.scatter(
            x[i] + jitter,
            pts,
            s=7.5,
            facecolors="white",
            edgecolors="#4A4A4A",
            linewidths=0.45,
            zorder=5,
            alpha=0.92,
        )

    ax.set_title(title, fontsize=9.0, fontweight="normal", pad=5.5, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=8.4, labelpad=3.5, color="#1A1A1A")
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_xticks(x)
    ax.set_xticklabels(models, rotation=90, ha="right", va="center", rotation_mode="anchor", fontsize=6.6, color="#1A1A1A")
    ax.tick_params(axis="y", direction="in", length=2.8, width=0.65, labelsize=7.5, colors="#1A1A1A")
    ax.tick_params(axis="x", direction="in", length=2.5, width=0.65, pad=3.0)
    for sp in ax.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#2A2A2A")
    ax.set_xlim(-0.62, len(models) - 0.38)


def _synth_waveform(t):
    """Synthesize a realistic 2.5-cycle arterial-style periodic pressure waveform on [2.0, 4.0]."""
    period = 0.80
    # Slight cycle-to-cycle amplitude drift matching reference
    cycle_idx = np.floor((t - 2.0) / period).astype(int)
    amp_scale = np.array([0.96, 1.00, 1.03, 0.99])[np.clip(cycle_idx, 0, 3)]
    phase = ((t - 2.0) % period) / period

    # Sharp systolic upstroke + primary peak + dicrotic notch + secondary bump + diastolic decay
    upstroke = np.exp(-((phase - 0.14) / 0.075) ** 2) * 1.00
    shoulder = np.exp(-((phase - 0.25) / 0.085) ** 2) * 0.48
    dicrotic_notch = -np.exp(-((phase - 0.35) / 0.032) ** 2) * 0.14
    dicrotic_wave = np.exp(-((phase - 0.43) / 0.085) ** 2) * 0.32
    decay = np.exp(-np.clip(phase - 0.18, 0, 1) * 3.1) * 0.38 * (phase > 0.14)

    base = 84.0 + 62.0 * amp_scale * (upstroke + shoulder + dicrotic_notch + dicrotic_wave + 0.35 * decay)
    # Smooth baseline dip just before upstroke
    pre_dip = -6.0 * np.exp(-((phase - 0.03) / 0.05) ** 2)
    ripple = 0.7 * np.sin(2 * np.pi * t * 3.5)
    return base + pre_dip + ripple


def _synth_roc(auc_target, rng, n_grid=260):
    """Synthesize realistic empirical-style ROC curve hitting the specified AUC closely."""
    d_prime = np.sqrt(2.0) * norm.ppf(np.clip(auc_target, 0.501, 0.995))
    fpr = np.linspace(0.0, 1.0, n_grid)
    # Slightly asymmetric binormal curve for realistic visual contour
    sigma_ratio = 0.90 + 0.10 * (auc_target > 0.92)
    z = norm.ppf(np.clip(fpr, 1e-5, 1 - 1e-5))
    tpr = norm.cdf(d_prime + sigma_ratio * z)
    # Subtle empirical step jitter
    noise = rng.normal(0.0, 0.008, size=n_grid)
    tpr = np.clip(tpr + np.cumsum(noise) * 0.15, 0.0, 1.0)
    tpr = np.maximum.accumulate(tpr)
    tpr[0] = 0.0
    tpr[-1] = 1.0
    # Slight blend to lock exact shape smoothly
    smooth_tpr = norm.cdf(d_prime + sigma_ratio * z)
    smooth_tpr[0] = 0.0
    smooth_tpr[-1] = 1.0
    out = 0.65 * tpr + 0.35 * smooth_tpr
    out = np.maximum.accumulate(out)
    out[0] = 0.0
    out[-1] = 1.0
    return fpr, out


def _synth_dense_scatter(mode, rng, n=2600):
    """Synthesize dense bivariate regression scatter clouds matching R2 and visual contours."""
    if mode == "sbp":
        # Ground truth mostly 85..185 with tails down to 50 and up to 245
        gt_main = rng.normal(122.0, 22.0, size=int(n * 0.88))
        gt_tail = rng.uniform(55.0, 220.0, size=n - len(gt_main))
        gt = np.clip(np.concatenate([gt_main, gt_tail]), 48.0, 258.0)

        # TSFM-Tiny (red, R2 = 0.735) tighter to diagonal + faint horizontal lower cloud
        pred_t = 12.0 + 0.88 * gt + rng.normal(0.0, 11.0, size=n)
        idx_low = rng.choice(n, size=int(n * 0.07), replace=False)
        gt[idx_low] = np.clip(rng.uniform(90.0, 155.0, size=len(idx_low)), 55.0, 165.0)
        pred_t[idx_low] = np.clip(rng.normal(92.0, 8.5, size=len(idx_low)), 72.0, 115.0)

        # AutoEncoder (blue-purple, R2 = 0.549) flatter slope, wider spread
        pred_a = 45.0 + 0.62 * gt + rng.normal(0.0, 15.0, size=n)

        # Small far outliers matching reference
        gt_out = np.array([250.0, 253.0, 178.0, 225.0, 240.0])
        pt_out = np.array([115.0, 128.0, 145.0, 108.0, 142.0])
        pa_out = np.array([103.0, 134.0, 115.0, 120.0, 138.0])
        gt = np.concatenate([gt, gt_out])
        pred_t = np.concatenate([pred_t, pt_out])
        pred_a = np.concatenate([pred_a, pa_out])
        return gt, np.clip(pred_t, 45.0, 265.0), np.clip(pred_a, 45.0, 265.0)

    # DBP mode: ground truth mostly 40..115
    gt_main = rng.normal(67.0, 15.0, size=int(n * 0.90))
    gt_tail = rng.uniform(28.0, 135.0, size=n - len(gt_main))
    gt = np.clip(np.concatenate([gt_main, gt_tail]), 24.0, 140.0)

    # TSFM-Tiny (red, R2 = 0.763)
    pred_t = 9.0 + 0.85 * gt + rng.normal(0.0, 7.2, size=n)
    # AutoEncoder (blue-purple, R2 = 0.479)
    pred_a = 27.0 + 0.56 * gt + rng.normal(0.0, 10.0, size=n)

    # Far outliers matching reference bottom-right
    gt_out = np.array([235.0, 238.0, 241.0, 195.0, 180.0])
    pt_out = np.array([50.0, 56.0, 48.0, 52.0, 49.0])
    pa_out = np.array([54.0, 58.0, 52.0, 51.0, 55.0])
    gt = np.concatenate([gt, gt_out])
    pred_t = np.concatenate([pred_t, pt_out])
    pred_a = np.concatenate([pred_a, pa_out])
    return gt, np.clip(pred_t, 18.0, 240.0), np.clip(pred_a, 18.0, 240.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    bar9, roc9, scat_a, scat_b, wf_cols, f_cols = _resolve_colors()

    # Exact target aspect ratio: 2039 x 2389 (AR = 0.8535)
    fig = plt.figure(figsize=(10.6, 12.42), facecolor="white")

    models_bar = [
        "ResNet1d18",
        "ResNet1d34",
        "ResNet1d50",
        "ResNet1d101",
        "Inception1d",
        "MSDNN",
        "TSFM-Tiny",
        "TSFM-Base",
        "TSFM-Large",
    ]

    # ------------------------------------------------------------------
    # Row a: Classification benchmarks (3 panels)
    # ------------------------------------------------------------------
    a_specs = [
        (
            [0.082, 0.834, 0.258, 0.126],
            "状态分类—数据集 A",
            "宏平均 F1 分数",
            [0.606, 0.634, 0.562, 0.590, 0.600, 0.617, 0.658, 0.662, 0.677],
            [0.015, 0.022, 0.024, 0.030, 0.025, 0.012, 0.006, 0.009, 0.007],
            "类别：4 | 信号：便携通道 A",
        ),
        (
            [0.405, 0.834, 0.258, 0.126],
            "状态分类—数据集 B",
            "宏平均 F1 分数",
            [0.324, 0.328, 0.322, 0.326, 0.322, 0.292, 0.340, 0.358, 0.338],
            [0.006, 0.008, 0.005, 0.006, 0.008, 0.012, 0.010, 0.006, 0.008],
            "类别：44 | 信号：12 通道阵列",
        ),
        (
            [0.728, 0.834, 0.250, 0.126],
            "状态分类—数据集 C",
            "宏平均 F1 分数",
            [0.354, 0.334, 0.344, 0.350, 0.346, 0.336, 0.354, 0.356, 0.398],
            [0.010, 0.010, 0.014, 0.022, 0.010, 0.007, 0.006, 0.016, 0.036],
            "类别：4 | 信号：光学脉冲信号",
        ),
    ]
    for rect, title, ylabel, means, sds, caption in a_specs:
        ax = fig.add_axes(rect)
        _plot_model_bar(
            ax,
            means,
            sds,
            models_bar,
            bar9,
            title,
            ylabel,
            ylim=(0.2, 0.74),
            yticks=[0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
            rng=rng,
        )
        cx = rect[0] + rect[2] / 2.0
        fig.text(cx, 0.749, caption, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    fig.text(0.012, 0.968, "a", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Row b: Regression & binary prediction benchmarks (3 panels)
    # ------------------------------------------------------------------
    b_specs = [
        (
            [0.082, 0.606, 0.258, 0.114],
            "寿命预测—库 D",
            "MAE（越低越好）",
            [10.58, 10.68, 10.62, 10.55, 10.18, 10.25, 9.93, 9.96, 9.89],
            [0.22, 0.34, 0.20, 0.45, 0.26, 0.28, 0.02, 0.11, 0.03],
            (9.0, 11.5),
            [9.0, 9.5, 10.0, 10.5, 11.0, 11.5],
            "回归 | 信号：通道 II + 光学信号",
        ),
        (
            [0.405, 0.606, 0.258, 0.114],
            "类型判别—库 D",
            "AUC（越高越好）",
            [0.761, 0.763, 0.773, 0.766, 0.791, 0.749, 0.777, 0.805, 0.807],
            [0.016, 0.016, 0.009, 0.006, 0.007, 0.017, 0.014, 0.005, 0.006],
            (0.70, 0.825),
            [0.70, 0.75, 0.80],
            "二分类 | 信号：通道 II + 光学信号",
        ),
        (
            [0.728, 0.606, 0.250, 0.114],
            "负载指标预测—库 D",
            "MAE（越低越好）",
            [2.76, 2.80, 2.69, 2.73, 2.73, 2.81, 2.62, 2.55, 2.49],
            [0.18, 0.04, 0.06, 0.07, 0.02, 0.02, 0.04, 0.01, 0.03],
            (2.4, 3.2),
            [2.4, 2.6, 2.8, 3.0, 3.2],
            "回归 | 信号：通道 II + 光学信号",
        ),
    ]
    for rect, title, ylabel, means, sds, ylim, yticks, caption in b_specs:
        ax = fig.add_axes(rect)
        _plot_model_bar(
            ax,
            means,
            sds,
            models_bar,
            bar9,
            title,
            ylabel,
            ylim=ylim,
            yticks=yticks,
            rng=rng,
        )
        cx = rect[0] + rect[2] / 2.0
        fig.text(cx, 0.521, caption, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    fig.text(0.012, 0.731, "b", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Row c: Waveform reconstruction (left) + Dense scatter (middle, right)
    # ------------------------------------------------------------------
    fig.text(0.012, 0.493, "c", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")

    t = np.linspace(2.0, 4.0, 400)
    y_gt = _synth_waveform(t)

    # Top waveform subplot: baselines
    ax_wf1 = fig.add_axes([0.056, 0.402, 0.204, 0.056])
    y_bilstm = 0.76 * y_gt + 24.0 + 3.0 * np.sin(2 * np.pi * (t - 2.0) / 0.80) - 6.0 * (np.sin(2 * np.pi * (t - 2.0) / 0.80) > 0.3)
    y_unet = 0.88 * np.interp(t - 0.02, t, y_gt) + 12.0
    y_ae = 0.62 * np.convolve(y_gt, np.ones(11) / 11.0, mode="same") + 38.0
    # Fix convolution boundary cleanly
    y_ae[:8] = 0.62 * y_gt[:8] + 38.0
    y_ae[-8:] = 0.62 * y_gt[-8:] + 38.0

    ax_wf1.plot(t, y_gt, color="#111111", lw=1.05, ls="-", label="真实值")
    ax_wf1.plot(t, y_bilstm, color=wf_cols[0], lw=0.85, ls="--", label="BiLSTM")
    ax_wf1.plot(t, y_unet, color=wf_cols[1], lw=0.85, ls="-.", label="UNet1D")
    ax_wf1.plot(t, y_ae, color=wf_cols[2], lw=0.85, ls=":", label="AutoEncoder")
    ax_wf1.set_title("BiLSTM、UNet1D、AutoEncoder", fontsize=7.6, pad=3.0, color="#1A1A1A")
    ax_wf1.set_ylabel("幅值", fontsize=8.0, labelpad=3.0)
    ax_wf1.set_xlim(2.0, 4.0)
    ax_wf1.set_ylim(78, 166)
    ax_wf1.set_yticks([100, 120, 140, 160])
    ax_wf1.set_xticks([])
    ax_wf1.tick_params(axis="y", direction="in", length=2.4, width=0.6, labelsize=7.0)
    for sp in ax_wf1.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#2A2A2A")

    # Bottom waveform subplot: foundation models
    ax_wf2 = fig.add_axes([0.056, 0.328, 0.204, 0.056])
    y_tiny = 0.94 * y_gt + 6.5
    y_base = 0.98 * y_gt + 2.2
    y_large = 1.00 * y_gt + 0.6 + 1.5 * np.sin(2 * np.pi * t * 2.5) * 0.5

    ax_wf2.plot(t, y_gt, color="#111111", lw=1.05, ls="-", label="真实值")
    ax_wf2.plot(t, y_tiny, color=wf_cols[3], lw=0.90, ls=":", label="TSFM-Tiny")
    ax_wf2.plot(t, y_base, color=wf_cols[4], lw=0.90, ls="-.", label="TSFM-Base")
    ax_wf2.plot(t, y_large, color=wf_cols[5], lw=0.90, ls="--", label="TSFM-Large")
    ax_wf2.set_title("时序基础模型", fontsize=7.6, pad=3.0, color="#1A1A1A")
    ax_wf2.set_ylabel("幅值", fontsize=8.0, labelpad=3.0)
    ax_wf2.set_xlabel("时间 (s)", fontsize=8.0, labelpad=2.5)
    ax_wf2.set_xlim(2.0, 4.0)
    ax_wf2.set_ylim(78, 166)
    ax_wf2.set_yticks([100, 120, 140, 160])
    xticks_wf = np.arange(2.0, 4.01, 0.25)
    ax_wf2.set_xticks(xticks_wf)
    ax_wf2.set_xticklabels([f"{v:.2f}" for v in xticks_wf], rotation=42, ha="right", rotation_mode="anchor", fontsize=6.6)
    ax_wf2.tick_params(axis="both", direction="in", length=2.4, width=0.6, labelsize=7.0)
    for sp in ax_wf2.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#2A2A2A")

    fig.text(0.158, 0.483, "连续压力波形重构—库 D", ha="center", va="center", fontsize=8.8, color="#1A1A1A")
    fig.text(0.158, 0.273, "代表性示例", ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # Shared waveform legend placed neatly between waveforms and scatter plot
    wf_handles = [
        Line2D([0], [0], color="#111111", lw=1.1, ls="-", label="真实值"),
        Line2D([0], [0], color=wf_cols[0], lw=0.9, ls="--", label="BiLSTM"),
        Line2D([0], [0], color=wf_cols[1], lw=0.9, ls="-.", label="UNet1D"),
        Line2D([0], [0], color=wf_cols[2], lw=0.9, ls=":", label="AutoEncoder"),
        Line2D([0], [0], color=wf_cols[3], lw=0.9, ls=":", label="TSFM-Tiny"),
        Line2D([0], [0], color=wf_cols[4], lw=0.9, ls="-.", label="TSFM-Base"),
        Line2D([0], [0], color=wf_cols[5], lw=0.9, ls="--", label="TSFM-Large"),
    ]
    fig.legend(
        handles=wf_handles,
        loc="center left",
        bbox_to_anchor=(0.264, 0.392),
        frameon=False,
        fontsize=6.9,
        handlelength=1.55,
        handletextpad=0.45,
        labelspacing=0.48,
    )

    # Dense scatter plots: SBP (峰值指标) and DBP (谷值指标)
    scat_specs = [
        (
            [0.422, 0.312, 0.250, 0.168],
            "sbp",
            "峰值指标真实值 (kPa)",
            "峰值指标预测值 (kPa)",
            (38, 272),
            (38, 272),
            [50, 100, 150, 200, 250],
            [50, 100, 150, 200, 250],
            0.735,
            0.549,
        ),
        (
            [0.732, 0.312, 0.246, 0.168],
            "dbp",
            "谷值指标真实值 (kPa)",
            "谷值指标预测值 (kPa)",
            (18, 250),
            (10, 252),
            [50, 100, 150, 200, 250],
            [0, 50, 100, 150, 200],
            0.763,
            0.479,
        ),
    ]
    for rect, mode, xlabel, ylabel, xlim, ylim, xticks, yticks, r2_t, r2_a in scat_specs:
        ax = fig.add_axes(rect)
        gt, pt, pa = _synth_dense_scatter(mode, rng)
        ax.scatter(gt, pt, s=4.8, c=scat_a, alpha=0.52, edgecolors="none", rasterized=True, zorder=2)
        ax.scatter(gt, pa, s=4.8, c=scat_b, alpha=0.50, edgecolors="none", rasterized=True, zorder=3)

        # Regression lines matching visual slopes
        xg = np.array([gt.min(), max(xlim[1] - 10, gt.max())])
        if mode == "sbp":
            ax.plot(xg, 18.0 + 0.84 * xg, color=scat_a, lw=1.05, zorder=4)
            ax.plot(xg, 48.0 + 0.60 * xg, color=scat_b, lw=1.05, zorder=4)
        else:
            ax.plot(xg, 11.0 + 0.86 * xg, color=scat_a, lw=1.05, zorder=4)
            ax.plot(xg, 29.0 + 0.59 * xg, color=scat_b, lw=1.05, zorder=4)

        # Identity line
        dmin = max(xlim[0], ylim[0]) + 8
        dmax = min(xlim[1], ylim[1]) - 10
        ax.plot([dmin, dmax], [dmin, dmax], color="#1A1A1A", ls="--", lw=1.1, zorder=5)

        handles_s = [
            Line2D([0], [0], marker="o", color="none", markerfacecolor=scat_a, markersize=3.8, alpha=0.8, label=f"TSFM-Tiny ($R^2$ = {r2_t:.3f})"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=scat_b, markersize=3.8, alpha=0.8, label=f"AutoEncoder ($R^2$ = {r2_a:.3f})"),
            Line2D([0], [0], color=scat_a, lw=1.1, label="TSFM-Tiny 回归线"),
            Line2D([0], [0], color=scat_b, lw=1.1, label="AutoEncoder 回归线"),
        ]
        ax.legend(
            handles=handles_s,
            loc="upper left",
            frameon=False,
            fontsize=6.9,
            handlelength=1.45,
            handletextpad=0.45,
            labelspacing=0.38,
            borderaxespad=0.45,
        )

        ax.set_xlabel(xlabel, fontsize=8.0, labelpad=3.0)
        ax.set_ylabel(ylabel, fontsize=8.0, labelpad=3.0)
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.tick_params(axis="both", direction="in", length=2.8, width=0.65, labelsize=7.3)
        for sp in ax.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#2A2A2A")

    fig.text(0.700, 0.273, "稠密回归 | 信号：通道 II + 光学信号", ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # ------------------------------------------------------------------
    # Row d & e: ROC curves
    # ------------------------------------------------------------------
    roc_names = [
        "ResNet1d-18",
        "ResNet1d-34",
        "ResNet1d-50",
        "ResNet1d-101",
        "Inception time",
        "MSDNN",
        "TSFM-Tiny",
        "TSFM-Base",
        "TSFM-Large",
    ]
    roc_styles = ["-", "--", ":", "-.", "-", "--", ":", "-.", "--"]

    roc_specs = [
        (
            "d",
            0.012,
            [0.056, 0.118, 0.205, 0.118],
            "1 年失效风险预测 ROC 曲线—库 E",
            [0.813, 0.809, 0.810, 0.775, 0.816, 0.808, 0.835, 0.844, 0.842],
            "二分类 | 信号：六通道信号",
            (0.160, 0.048),
        ),
        (
            "e",
            0.356,
            [0.415, 0.118, 0.205, 0.118],
            "误报事件判别 ROC 曲线—库 F",
            [0.867, 0.885, 0.852, 0.864, 0.873, 0.931, 0.967, 0.966, 0.958],
            "二分类 | 信号：通道 II + 光学信号",
            (0.518, 0.048),
        ),
    ]

    for lbl, lx, rect, title, aucs, caption, leg_center in roc_specs:
        fig.text(lx, 0.249, lbl, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
        ax = fig.add_axes(rect)
        handles_r = []
        for i, (mname, auc_val) in enumerate(zip(roc_names, aucs)):
            fpr, tpr = _synth_roc(auc_val, rng)
            lw = 0.95 if i < 6 else 1.15
            ax.plot(fpr, tpr, color=roc9[i], ls=roc_styles[i], lw=lw, zorder=2 + i * 0.1)
            handles_r.append(
                Line2D([0], [0], color=roc9[i], ls=roc_styles[i], lw=lw, label=f"{mname} (AUC = {auc_val:.3f})")
            )

        ax.plot([0, 1], [0, 1], color="#555555", ls="--", lw=0.80, zorder=1)
        handles_r.append(Line2D([0], [0], color="#555555", ls="--", lw=0.80, label="随机基准"))

        ax.set_title(title, fontsize=8.4, pad=5.0, color="#1A1A1A")
        ax.set_xlabel("假正例率", fontsize=8.0, labelpad=2.8)
        ax.set_ylabel("真正例率", fontsize=8.0, labelpad=3.0)
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.04)
        ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.tick_params(axis="both", direction="in", length=2.6, width=0.65, labelsize=7.2)
        for sp in ax.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#2A2A2A")

        fig.legend(
            handles=handles_r,
            loc="center",
            bbox_to_anchor=leg_center,
            ncol=2,
            frameon=False,
            fontsize=6.6,
            columnspacing=0.95,
            handlelength=1.45,
            handletextpad=0.38,
            labelspacing=0.28,
        )
        cx = rect[0] + rect[2] / 2.0
        fig.text(cx, 0.009, caption, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # ------------------------------------------------------------------
    # Panel f: Question answering grouped bar chart
    # ------------------------------------------------------------------
    fig.text(0.706, 0.249, "f", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax_f = fig.add_axes([0.764, 0.055, 0.214, 0.184])

    cats = ["全部", "核验", "选择", "查询"]
    f_means = np.array(
        [
            [0.242, 0.402, 0.598],  # 全部
            [0.335, 0.436, 0.625],  # 核验
            [0.382, 0.440, 0.648],  # 选择
            [0.058, 0.278, 0.478],  # 查询
        ]
    )
    f_sds = np.array(
        [
            [0.004, 0.015, 0.006],
            [0.005, 0.018, 0.008],
            [0.006, 0.025, 0.015],
            [0.003, 0.016, 0.008],
        ]
    )
    f_labels = ["通用多模态模型", "融合 Transformer", "TSFM"]
    x_cat = np.arange(len(cats))
    bw = 0.255
    offsets = [-bw, 0.0, bw]

    for j in range(3):
        ax_f.bar(
            x_cat + offsets[j],
            f_means[:, j],
            width=bw * 0.96,
            color=f_cols[j],
            edgecolor="none",
            label=f_labels[j],
            zorder=2,
        )
        for i in range(len(cats)):
            if j > 0:
                ax_f.errorbar(
                    x_cat[i] + offsets[j],
                    f_means[i, j],
                    yerr=f_sds[i, j],
                    fmt="none",
                    ecolor="#2B2B2B",
                    elinewidth=0.75,
                    capsize=2.0,
                    capthick=0.75,
                    zorder=4,
                )
                pts = _make_bar_points(f_means[i, j], f_sds[i, j], 3, rng)
                jit = rng.uniform(-0.04, 0.04, size=3)
                ax_f.scatter(
                    x_cat[i] + offsets[j] + jit,
                    pts,
                    s=6.5,
                    facecolors="white",
                    edgecolors="#4A4A4A",
                    linewidths=0.45,
                    zorder=5,
                )

    ax_f.set_title("多模态问答评估—基准 G", fontsize=8.4, pad=5.0, color="#1A1A1A")
    ax_f.set_ylabel("改进宏平均 F1 分数", fontsize=8.0, labelpad=3.2)
    ax_f.set_xticks(x_cat)
    ax_f.set_xticklabels(cats, fontsize=7.6, color="#1A1A1A")
    ax_f.set_ylim(0.0, 1.0)
    ax_f.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_f.tick_params(axis="y", direction="in", length=2.6, width=0.65, labelsize=7.2)
    ax_f.tick_params(axis="x", length=0, pad=3.5)
    ax_f.set_xlim(-0.55, 3.55)
    ax_f.legend(
        loc="upper left",
        frameon=False,
        fontsize=6.9,
        handlelength=1.0,
        handleheight=1.0,
        handletextpad=0.45,
        labelspacing=0.45,
        borderaxespad=0.55,
    )
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#2A2A2A")

    fig.text(0.871, 0.009, "类别：103 | 信号：12 通道信号 + 文本", ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
