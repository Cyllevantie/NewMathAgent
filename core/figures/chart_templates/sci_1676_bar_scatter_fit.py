import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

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


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _blend_with_white(hex_color: str, white_weight: float) -> str:
    rgb = _hex_to_rgb(hex_color)
    blended = rgb * (1.0 - white_weight) + np.ones(3) * white_weight
    return matplotlib.colors.to_hex(np.clip(blended, 0.0, 1.0))


def _darken(hex_color: str, factor: float) -> str:
    rgb = _hex_to_rgb(hex_color)
    return matplotlib.colors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_task, c_data, c_hybrid = pal[0], pal[1], pal[2]
        return {
            "task_bar": _blend_with_white(c_task, 0.45),
            "task_line": _darken(c_task, 0.45),
            "task_dot": _darken(c_task, 0.65),
            "task_brk": _darken(c_task, 0.45),
            "data_bar": _blend_with_white(c_data, 0.42),
            "data_line": _darken(c_data, 0.72),
            "data_dot": _darken(c_data, 0.58),
            "data_brk": _darken(c_data, 0.72),
            "hybrid_bar": _blend_with_white(c_hybrid, 0.46),
            "hybrid_line": _darken(c_hybrid, 0.85),
            "hybrid_dot": _darken(c_hybrid, 0.88),
            "hybrid_brk": _darken(c_hybrid, 0.85),
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_task = matplotlib.colors.to_hex(cmap(0.22))
        c_data = matplotlib.colors.to_hex(cmap(0.55))
        c_hybrid = matplotlib.colors.to_hex(cmap(0.84))
        return {
            "task_bar": _blend_with_white(c_task, 0.42),
            "task_line": _darken(c_task, 0.48),
            "task_dot": _darken(c_task, 0.65),
            "task_brk": _darken(c_task, 0.48),
            "data_bar": _blend_with_white(c_data, 0.40),
            "data_line": _darken(c_data, 0.70),
            "data_dot": _darken(c_data, 0.58),
            "data_brk": _darken(c_data, 0.70),
            "hybrid_bar": _blend_with_white(c_hybrid, 0.44),
            "hybrid_line": _darken(c_hybrid, 0.82),
            "hybrid_dot": _darken(c_hybrid, 0.85),
            "hybrid_brk": _darken(c_hybrid, 0.82),
        }

    # Exact reference palette (Nature grayscale + sage/mint green)
    return {
        "task_bar": "#BBBEBF",
        "task_line": "#231F20",
        "task_dot": "#56595C",
        "task_brk": "#231F20",
        "data_bar": "#A9B4AB",
        "data_line": "#056738",
        "data_dot": "#344A39",
        "data_brk": "#056738",
        "hybrid_bar": "#BFE2BC",
        "hybrid_line": "#009E4F",
        "hybrid_dot": "#4AA85E",
        "hybrid_brk": "#00A651",
    }


def _sample_truncated_side(
    rng: np.random.Generator,
    mean_val: float,
    bound: float,
    sigma: float,
    count: int,
    upper: bool,
) -> np.ndarray:
    """Rejection-sample smoothly inside [mean_val, bound] or [bound, mean_val] without boundary pileup."""
    out = np.empty(count, dtype=float)
    filled = 0
    while filled < count:
        batch = abs(rng.normal(0.0, sigma, size=max(32, (count - filled) * 3)))
        span = (bound - mean_val) if upper else (mean_val - bound)
        valid = batch[batch <= span]
        take = min(len(valid), count - filled)
        if take > 0:
            out[filled : filled + take] = (
                mean_val + valid[:take] if upper else mean_val - valid[:take]
            )
            filled += take
    return out


def _generate_model_points(
    rng: np.random.Generator,
    mean_val: float,
    n_pts: int,
    low_clip: float,
    high_clip: float,
    sigma_low: float,
    sigma_high: float,
) -> tuple[np.ndarray, np.ndarray]:
    # Smooth truncated two-sided Gaussian centered on bar mean (no flat clipping line at extrema)
    n_hi = int(round(n_pts * (0.48 if mean_val < 0.55 else 0.50)))
    n_lo = n_pts - n_hi
    ys_lo = _sample_truncated_side(rng, mean_val, low_clip, sigma_low, n_lo, upper=False)
    ys_hi = _sample_truncated_side(rng, mean_val, high_clip, sigma_high, n_hi, upper=True)
    ys = np.concatenate([ys_lo, ys_hi])
    # Guarantee a point close to the top and bottom range naturally for realistic envelope
    ys[0] = high_clip - rng.uniform(0.002, 0.015)
    ys[1] = low_clip + rng.uniform(0.002, 0.018)
    rng.shuffle(ys)

    # Softly concentrated horizontal jitter matching reference strip texture
    xs = rng.normal(0.0, 0.135, size=n_pts)
    xs = np.clip(xs, -0.275, 0.275)
    mask = rng.random(n_pts) < 0.30
    xs[mask] = rng.uniform(-0.27, 0.27, size=mask.sum())
    return xs, ys


def build_figure():
    colors = _resolve_colors()
    rng = np.random.default_rng(20261225)

    models = [
        "NASNet",
        "VGG19",
        "IncptnRN-V2",
        "Xception",
        "DenseNet169",
        "AlexNet",
        "CORnet-S",
        "MobileNet",
        "ResNet50",
        "RN50-robust",
        "单深度网络",
        "集成模型",
        "集成模型(本文)",
    ]

    means = np.array([
        0.402, 0.406, 0.413, 0.419, 0.431,
        0.443, 0.449, 0.457, 0.466, 0.479,
        0.408, 0.480, 0.622,
    ])

    low_clips = [
        0.085, 0.095, 0.095, 0.080, 0.090,
        0.080, 0.095, 0.115, 0.110, 0.105,
        0.085, 0.130, 0.185,
    ]
    high_clips = [
        0.760, 0.710, 0.775, 0.715, 0.785,
        0.750, 0.770, 0.745, 0.765, 0.822,
        0.780, 0.822, 0.840,
    ]

    # Exact aspect ratio matching 708x754 (AR = 0.939)
    fig = plt.figure(figsize=(5.95, 6.28), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.125, 0.200, 0.840, 0.625], facecolor="#FFFFFF")

    x_pos = np.arange(len(models), dtype=float)
    bar_width = 0.81

    # 1) Bars
    bar_colors = (
        [colors["task_bar"]] * 10
        + [colors["data_bar"]] * 2
        + [colors["hybrid_bar"]]
    )
    ax.bar(
        x_pos,
        means,
        width=bar_width,
        color=bar_colors,
        edgecolor="none",
        zorder=1,
    )

    # 2) Crisp white horizontal gridlines across bars (at every 0.1, matching original)
    for y_g in np.arange(0.1, 0.7, 0.1):
        ax.axhline(y_g, color="#FFFFFF", linewidth=1.35, zorder=2)

    # 3) Jittered individual signal unit scatter points
    n_pts = 200
    dot_colors = (
        [colors["task_dot"]] * 10
        + [colors["data_dot"]] * 2
        + [colors["hybrid_dot"]]
    )
    target_pt = None
    for i in range(len(models)):
        sigma_lo = 0.185 if i < 12 else 0.195
        sigma_hi = 0.175 if i < 9 else (0.188 if i in (9, 10, 11) else 0.125)
        dx, ys = _generate_model_points(
            rng,
            means[i],
            n_pts,
            low_clips[i],
            high_clips[i],
            sigma_lo,
            sigma_hi,
        )
        # Ensure representative top-left dot in column 2 (IncptnRN-V2) for annotation arrow
        if i == 2:
            ys[0] = 0.742
            dx[0] = -0.18
            target_pt = (x_pos[i] + dx[0], ys[0])
        alpha_i = 0.30 if i < 10 else (0.33 if i < 12 else 0.31)
        ax.scatter(
            x_pos[i] + dx,
            ys,
            s=15.5,
            color=dot_colors[i],
            alpha=alpha_i,
            edgecolors="none",
            linewidths=0.0,
            zorder=3,
        )

    # 4) Mean horizontal cap lines
    line_colors = (
        [colors["task_line"]] * 10
        + [colors["data_line"]] * 2
        + [colors["hybrid_line"]]
    )
    half_w = bar_width * 0.502
    for i in range(len(models)):
        ax.plot(
            [x_pos[i] - half_w, x_pos[i] + half_w],
            [means[i], means[i]],
            color=line_colors[i],
            linewidth=3.4,
            solid_capstyle="butt",
            zorder=4,
        )

    # 5) Annotation for a single signal unit (domain-desensitized from "One V4 neuron")
    ax.text(
        0.48,
        0.905,
        "单个信号\n单元",
        fontsize=11.8,
        color="#231F20",
        ha="left",
        va="center",
        linespacing=1.18,
        zorder=5,
    )
    arrow_end = (target_pt[0] - 0.11, target_pt[1] + 0.008) if target_pt else (1.72, 0.748)
    arrow = FancyArrowPatch(
        (1.22, 0.828),
        arrow_end,
        connectionstyle="arc3,rad=0.36",
        arrowstyle="-|>,head_length=5.0,head_width=3.2",
        color="#6E7072",
        linewidth=1.55,
        zorder=5,
    )
    ax.add_patch(arrow)

    # 6) Significance brackets (clip_on=False to stay cleanly above scatter)
    def _draw_sig_bracket(x1, x2, y_bot, y_top, label, is_text=False):
        brk_c = "#333333"
        ax.plot(
            [x1, x1, x2, x2],
            [y_bot, y_top, y_top, y_bot],
            color=brk_c,
            linewidth=1.25,
            solid_capstyle="butt",
            clip_on=False,
            zorder=5,
        )
        xm = 0.5 * (x1 + x2)
        if is_text:
            ax.text(
                xm,
                y_top,
                label,
                fontsize=9.2,
                color="#231F20",
                ha="center",
                va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.8),
                clip_on=False,
                zorder=6,
            )
        else:
            ax.text(
                xm,
                y_top - 0.005,
                label,
                fontsize=12.5,
                color="#231F20",
                ha="center",
                va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2),
                clip_on=False,
                zorder=6,
            )

    # Outer bracket: RN50-robust (9) vs 集成模型(本文) (12)
    _draw_sig_bracket(9.0, 12.0, 0.850, 0.952, "*", is_text=False)
    # Inner left bracket: RN50-robust (9) vs 集成模型 (11)
    _draw_sig_bracket(9.20, 10.85, 0.850, 0.908, "不显著", is_text=True)
    # Inner right bracket: 集成模型 (11) vs 集成模型(本文) (12)
    _draw_sig_bracket(11.15, 11.88, 0.850, 0.908, "*", is_text=False)

    # 7) Top category brackets & Chinese headers (above y=1.0)
    # Task driven (0..9)
    y_b_task = 1.000
    y_tick_bot = 0.980
    y_stem_top = 1.088
    y_label = 1.112
    ax.plot(
        [0.0, 0.0, 9.0, 9.0],
        [y_tick_bot, y_b_task, y_b_task, y_tick_bot],
        color=colors["task_brk"],
        linewidth=1.45,
        clip_on=False,
        zorder=5,
    )
    ax.plot(
        [3.85, 3.85],
        [y_b_task, y_stem_top - 0.004],
        color=colors["task_brk"],
        linewidth=1.45,
        clip_on=False,
        zorder=5,
    )
    ax.text(
        3.85,
        y_label,
        "任务驱动",
        fontsize=12.2,
        color="#1F1F1F",
        ha="center",
        va="bottom",
        clip_on=False,
    )

    # Data driven (10..11) with stepped elbow
    ax.plot(
        [10.0, 10.0, 11.0, 11.0],
        [y_tick_bot, y_b_task, y_b_task, y_tick_bot],
        color=colors["data_brk"],
        linewidth=1.45,
        clip_on=False,
        zorder=5,
    )
    ax.plot(
        [10.5, 10.5, 9.05, 9.05],
        [y_b_task, 1.052, 1.052, y_stem_top - 0.004],
        color=colors["data_brk"],
        linewidth=1.45,
        clip_on=False,
        zorder=5,
    )
    ax.text(
        9.05,
        y_label,
        "数据驱动",
        fontsize=12.2,
        color="#1F1F1F",
        ha="center",
        va="bottom",
        clip_on=False,
    )

    # Hybrid (12) with stepped elbow
    ax.plot(
        [12.0, 12.0, 11.70, 11.70],
        [y_tick_bot, 1.052, 1.052, y_stem_top - 0.004],
        color=colors["hybrid_brk"],
        linewidth=1.45,
        clip_on=False,
        zorder=5,
    )
    ax.text(
        11.70,
        y_label,
        "混合驱动",
        fontsize=12.2,
        color="#1F1F1F",
        ha="center",
        va="bottom",
        clip_on=False,
    )

    # 8) Axes styling & ticks
    ax.set_xlim(-0.62, 12.62)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"], fontsize=11.5, color="#231F20")

    ax.set_xticks(x_pos)
    ax.set_xticklabels(
        models,
        rotation=90,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=9.8,
        color="#1A1A1A",
    )
    ax.tick_params(axis="x", length=0, pad=6.5)
    ax.tick_params(axis="y", length=4.5, width=0.95, color="#3A3A3A", pad=5.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_color("#3A3A3A")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_bounds(0.0, 1.0)

    # Keep consistent tight-bbox aspect ratio with generous balanced margins
    fig.canvas.draw()
    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
