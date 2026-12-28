import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
from scipy.stats import norm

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


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_theme:
        pal = get_palette("auto")
        return pal[0], pal[1]
    # 1:1 reference palette (orange control, pure blue target)
    return "#FF8000", "#0000FF"


def _standardize_to_stats(values, target_mean, target_std):
    arr = np.asarray(values, dtype=float)
    arr = (arr - arr.mean()) / arr.std(ddof=1)
    return arr * target_std + target_mean


def _build_data():
    rng = np.random.default_rng(42)

    # Panel 1: Fill Factor (%), Control ~ 81.64 ± 1.31, Target ~ 82.24 ± 0.81
    ff_ctrl_raw = np.array(
        [
            78.92, 79.02, 79.10, 79.72, 80.50, 80.56, 80.64, 80.72, 81.00,
            81.10, 81.18, 81.25, 81.42, 81.55, 81.62, 82.10, 82.18, 82.25,
            82.32, 82.46, 82.55, 82.62, 82.70, 82.76, 82.84, 82.92, 83.18,
            83.24,
        ]
    )
    ff_ctrl = _standardize_to_stats(ff_ctrl_raw, 81.64, 1.31)
    ff_ctrl_jitter = rng.uniform(-0.20, 0.20, size=ff_ctrl.size)
    # Place lower tail slightly tighter, matching reference dot cloud
    ff_ctrl_jitter[ff_ctrl < 80.0] *= 0.55

    ff_tgt_raw = np.array(
        [
            80.05, 80.22, 80.58, 81.22, 81.30, 81.98, 82.02, 82.05, 82.08,
            82.12, 82.18, 82.24, 82.30, 82.35, 82.42, 82.48, 82.54, 82.60,
            82.65, 82.70, 82.74, 82.78, 82.82, 82.88, 82.94, 83.00, 83.08,
        ]
    )
    ff_tgt = _standardize_to_stats(ff_tgt_raw, 82.24, 0.81)
    ff_tgt_jitter = rng.uniform(-0.20, 0.20, size=ff_tgt.size)
    ff_tgt_jitter[ff_tgt < 81.4] *= 0.35

    # Panel 2: Open-circuit Voltage (V), Control ~ 8.91 ± 0.24, Target ~ 9.35 ± 0.11
    voc_ctrl_raw = np.array(
        [
            8.38, 8.44, 8.51, 8.62, 8.66, 8.69, 8.71, 8.73, 8.82, 8.86,
            8.97, 8.99, 9.00, 9.01, 9.03, 9.05, 9.07, 9.08, 9.09, 9.10,
            9.11, 9.12, 9.13, 9.14, 9.15, 9.16, 9.17, 9.19,
        ]
    )
    voc_ctrl = _standardize_to_stats(voc_ctrl_raw, 8.91, 0.24)
    voc_ctrl_jitter = rng.uniform(-0.20, 0.20, size=voc_ctrl.size)
    voc_ctrl_jitter[voc_ctrl < 8.75] *= 0.55

    voc_tgt_raw = np.array(
        [
            9.08, 9.14, 9.20, 9.22, 9.25, 9.26, 9.28, 9.29, 9.30, 9.31,
            9.32, 9.33, 9.34, 9.35, 9.36, 9.37, 9.38, 9.39, 9.40, 9.41,
            9.42, 9.43, 9.44, 9.45, 9.45, 9.46, 9.46,
        ]
    )
    voc_tgt = _standardize_to_stats(voc_tgt_raw, 9.35, 0.11)
    voc_tgt_jitter = rng.uniform(-0.20, 0.20, size=voc_tgt.size)
    voc_tgt_jitter[voc_tgt < 9.22] *= 0.40

    return (
        (ff_ctrl, ff_ctrl_jitter, ff_tgt, ff_tgt_jitter),
        (voc_ctrl, voc_ctrl_jitter, voc_tgt, voc_tgt_jitter),
    )


def _draw_panel(
    ax,
    ctrl_vals,
    ctrl_jitter,
    tgt_vals,
    tgt_jitter,
    color_ctrl,
    color_tgt,
    ylabel,
    ylim,
    major_ticks,
    minor_ticks,
    curve_span_ctrl,
    curve_span_tgt,
    text_y_top,
    text_y_bot,
    curve_scale=0.22,
):
    groups = [
        (0.0, ctrl_vals, ctrl_jitter, color_ctrl, curve_span_ctrl),
        (1.0, tgt_vals, tgt_jitter, color_tgt, curve_span_tgt),
    ]

    for x0, vals, jit, col, span in groups:
        mu = float(np.mean(vals))
        sd = float(np.std(vals, ddof=1))

        # Scatter cloud (translucent filled circles with subtle crisp outline)
        ax.scatter(
            x0 + jit,
            vals,
            s=58,
            facecolor=col,
            edgecolor=col,
            alpha=0.47,
            linewidths=0.65,
            zorder=3,
        )

        # Half-normal density curve extending rightward from group center
        ys = np.linspace(span[0], span[1], 240)
        pdf = norm.pdf(ys, loc=mu, scale=sd)
        pdf_norm = pdf / np.max(pdf)
        ax.plot(
            x0 + pdf_norm * curve_scale,
            ys,
            color=col,
            linewidth=1.40,
            solid_capstyle="round",
            zorder=4,
        )

        # Mean ± SD annotation at top of panel (tight two-line block)
        ax.text(
            x0,
            text_y_top,
            f"{mu:.2f}",
            ha="center",
            va="bottom",
            fontsize=11.6,
            color="#111111",
            fontweight="normal",
        )
        ax.text(
            x0,
            text_y_bot,
            f"±{sd:.2f}",
            ha="center",
            va="bottom",
            fontsize=11.6,
            color="#111111",
            fontweight="normal",
        )

    ax.set_xlim(-0.51, 1.51)
    ax.set_ylim(ylim)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["对照组", "目标组"], fontsize=11.8, color="#111111")

    ax.set_yticks(major_ticks)
    ax.set_yticks(minor_ticks, minor=True)
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%g"))
    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=4.5,
        width=1.05,
        labelsize=11.8,
        colors="#111111",
        pad=4.0,
    )
    ax.tick_params(
        axis="y",
        which="minor",
        direction="out",
        length=2.8,
        width=0.9,
        colors="#111111",
    )
    ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=4.5,
        width=1.05,
        colors="#111111",
        pad=5.5,
    )

    ax.set_ylabel(ylabel, fontsize=12.0, color="#111111", labelpad=5.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["bottom"].set_color("#111111")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00575.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    color_ctrl, color_tgt = _resolve_colors()
    (ff_ctrl, ff_cj, ff_tgt, ff_tj), (voc_ctrl, voc_cj, voc_tgt, voc_tj) = _build_data()

    # Reference AR: 636 / 472 = 1.3475
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.26, 3.90), facecolor="#FFFFFF")
    fig.subplots_adjust(
        left=0.145,
        right=0.955,
        bottom=0.155,
        top=0.940,
        wspace=0.52,
    )

    _draw_panel(
        ax=ax1,
        ctrl_vals=ff_ctrl,
        ctrl_jitter=ff_cj,
        tgt_vals=ff_tgt,
        tgt_jitter=ff_tj,
        color_ctrl=color_ctrl,
        color_tgt=color_tgt,
        ylabel="填充因子 (%)",
        ylim=(77.2, 86.6),
        major_ticks=[78, 81, 84],
        minor_ticks=[79.5, 82.5, 85.5],
        curve_span_ctrl=(78.55, 83.42),
        curve_span_tgt=(79.65, 83.46),
        text_y_top=85.58,
        text_y_bot=84.90,
        curve_scale=0.22,
    )

    _draw_panel(
        ax=ax2,
        ctrl_vals=voc_ctrl,
        ctrl_jitter=voc_cj,
        tgt_vals=voc_tgt,
        tgt_jitter=voc_tj,
        color_ctrl=color_ctrl,
        color_tgt=color_tgt,
        ylabel="开路电压 (V)",
        ylim=(7.68, 10.48),
        major_ticks=[8, 9, 10],
        minor_ticks=[8.5, 9.5],
        curve_span_ctrl=(8.20, 9.60),
        curve_span_tgt=(9.08, 9.60),
        text_y_top=10.12,
        text_y_bot=9.90,
        curve_scale=0.22,
    )

    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.18,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
