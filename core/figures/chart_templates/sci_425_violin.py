import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_left = "#7878E0"
    default_right = "#E77979"
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(0.22), cmap(0.78)
    return default_left, default_right


def _sample_mixture(rng, components, n=1200, clip_bounds=None):
    """Draw deterministic samples from a Gaussian mixture: [(weight, mean, std), ...]."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n, weights)
    parts = [
        rng.normal(loc=m, scale=s, size=cnt)
        for (_, m, s), cnt in zip(components, counts)
        if cnt > 0
    ]
    data = np.concatenate(parts)
    if clip_bounds is not None:
        data = np.clip(data, clip_bounds[0], clip_bounds[1])
    return data


def _kde_half_profile(data, bw_method=0.30, n_grid=400, cut=0.8):
    """Return (y_grid, density_norm) for a sharp-tipped violin half-profile."""
    kde = gaussian_kde(data, bw_method=bw_method)
    d_min, d_max = float(np.min(data)), float(np.max(data))
    std_est = float(np.std(data))
    lo = d_min - cut * std_est * 0.28
    hi = d_max + cut * std_est * 0.28
    y_grid = np.linspace(lo, hi, n_grid)
    dens = kde(y_grid)
    # Taper tips smoothly to 0 so the needle closes cleanly at endpoints
    taper = np.ones_like(y_grid)
    k = 12
    taper[:k] = np.linspace(0.0, 1.0, k)
    taper[-k:] = np.linspace(1.0, 0.0, k)
    dens = dens * taper
    peak = float(np.max(dens))
    if peak > 0:
        dens = dens / peak
    return y_grid, dens


def _build_datasets():
    """Construct 9 paired indicator distributions matching the reference shapes."""
    rng = np.random.default_rng(425)

    # (label, left_components, left_clip, left_bw, left_width,
    #         right_components, right_clip, right_bw, right_width)
    specs = [
        (
            "通道A1",
            [(0.52, -0.10, 0.24), (0.24, -0.52, 0.28), (0.17, 0.30, 0.32), (0.04, -1.25, 0.35), (0.03, 1.25, 0.38)],
            (-2.15, 2.20), 0.28, 0.42,
            [(0.48, 0.55, 0.30), (0.26, 0.25, 0.26), (0.18, 0.98, 0.32), (0.05, -0.45, 0.30), (0.03, 1.65, 0.28)],
            (-1.20, 2.20), 0.30, 0.38,
        ),
        (
            "通道A2",
            [(0.50, -0.18, 0.22), (0.25, -0.48, 0.28), (0.18, 0.16, 0.26), (0.04, -1.05, 0.32), (0.03, 1.15, 0.38)],
            (-1.80, 2.05), 0.29, 0.41,
            [(0.46, 0.46, 0.28), (0.24, 0.10, 0.26), (0.22, 0.92, 0.34), (0.05, -0.55, 0.28), (0.03, 1.75, 0.36)],
            (-1.25, 2.60), 0.30, 0.39,
        ),
        (
            "通道A3",
            [(0.46, -0.52, 0.24), (0.34, 0.22, 0.28), (0.12, -0.12, 0.18), (0.04, -1.05, 0.26), (0.04, 0.98, 0.34)],
            (-1.60, 1.85), 0.28, 0.41,
            [(0.46, 0.45, 0.30), (0.22, -0.25, 0.30), (0.20, 0.98, 0.32), (0.06, -0.82, 0.32), (0.04, 1.80, 0.40), (0.02, 2.75, 0.38)],
            (-1.70, 3.60), 0.29, 0.41,
        ),
        (
            "模块B1",
            [(0.38, -0.46, 0.26), (0.32, 0.05, 0.30), (0.18, 0.55, 0.32), (0.06, -0.95, 0.28), (0.04, 1.25, 0.38), (0.02, 1.75, 0.25)],
            (-1.65, 2.25), 0.30, 0.40,
            [(0.40, 0.65, 0.34), (0.30, -0.55, 0.28), (0.18, 0.08, 0.28), (0.06, 1.32, 0.34), (0.04, -1.10, 0.28), (0.02, 2.15, 0.32)],
            (-1.80, 2.85), 0.29, 0.40,
        ),
        (
            "模块B2",
            [(0.46, -0.28, 0.24), (0.26, 0.58, 0.30), (0.16, 0.12, 0.24), (0.06, -0.78, 0.26), (0.04, 1.22, 0.34), (0.02, 1.72, 0.25)],
            (-1.50, 2.20), 0.28, 0.40,
            [(0.36, -0.18, 0.28), (0.36, 0.62, 0.32), (0.16, 0.22, 0.24), (0.06, -0.95, 0.34), (0.04, 1.35, 0.34), (0.02, 2.05, 0.28)],
            (-2.05, 2.65), 0.30, 0.39,
        ),
        (
            "模块B3",
            [(0.52, -0.02, 0.28), (0.24, -0.46, 0.26), (0.18, 0.48, 0.26), (0.03, -1.02, 0.28), (0.03, 1.15, 0.30)],
            (-1.65, 1.85), 0.30, 0.40,
            [(0.48, 0.16, 0.30), (0.26, 0.58, 0.28), (0.18, -0.35, 0.26), (0.04, -0.82, 0.24), (0.04, 1.28, 0.34)],
            (-1.35, 2.05), 0.30, 0.38,
        ),
        (
            "模块B4",
            [(0.42, 0.16, 0.20), (0.34, -0.50, 0.22), (0.14, 0.65, 0.26), (0.05, -0.95, 0.26), (0.03, 1.25, 0.30), (0.02, 1.65, 0.24)],
            (-1.60, 2.10), 0.27, 0.40,
            [(0.46, 0.14, 0.30), (0.24, 0.62, 0.30), (0.20, -0.40, 0.28), (0.05, -0.88, 0.24), (0.03, 1.48, 0.38), (0.02, 2.38, 0.38)],
            (-1.35, 3.20), 0.29, 0.40,
        ),
        (
            "状态C1",
            [(0.44, 0.30, 0.26), (0.26, -0.18, 0.26), (0.16, -0.68, 0.28), (0.08, 0.78, 0.26), (0.03, -1.38, 0.34), (0.03, 1.42, 0.36)],
            (-2.20, 2.30), 0.29, 0.40,
            [(0.38, 0.18, 0.28), (0.28, -0.78, 0.30), (0.16, -0.22, 0.28), (0.10, 0.72, 0.30), (0.04, -1.45, 0.32), (0.02, 1.80, 0.44), (0.02, 3.10, 0.42)],
            (-2.25, 4.10), 0.29, 0.39,
        ),
        (
            "状态C2",
            [(0.42, 0.66, 0.28), (0.32, -0.35, 0.30), (0.14, 0.14, 0.26), (0.06, -0.92, 0.30), (0.03, -1.60, 0.34), (0.03, 1.32, 0.28)],
            (-2.40, 2.00), 0.29, 0.41,
            [(0.36, 0.72, 0.26), (0.34, -0.68, 0.32), (0.18, -0.02, 0.28), (0.06, -1.45, 0.34), (0.04, 1.28, 0.28), (0.02, -2.55, 0.38)],
            (-3.45, 2.05), 0.28, 0.42,
        ),
    ]

    datasets = []
    for label, lc, lclip, lbw, lw, rc, rclip, rbw, rw in specs:
        ldata = _sample_mixture(rng, lc, n=1600, clip_bounds=lclip)
        rdata = _sample_mixture(rng, rc, n=1600, clip_bounds=rclip)
        datasets.append({
            "label": label,
            "left": ldata,
            "left_bw": lbw,
            "left_w": lw,
            "right": rdata,
            "right_bw": rbw,
            "right_w": rw,
        })
    return datasets


def _draw_quartile_lines(ax, x0, side, y_grid, dens, max_w, data, color="#3A3A3A"):
    """Draw Q1 (short dash), median (long dash), Q3 (short dash) clipped inside half-violin."""
    q25, q50, q75 = np.percentile(data, [25, 50, 75])
    styles = [
        (q25, (0, (3.2, 1.8)), 0.90),
        (q50, (0, (6.5, 2.2)), 1.00),
        (q75, (0, (3.2, 1.8)), 0.90),
    ]
    for q_val, ls, lw in styles:
        w = float(np.interp(q_val, y_grid, dens)) * max_w
        if w <= 1e-4:
            continue
        x_end = x0 - w if side == "left" else x0 + w
        ax.plot([x0, x_end], [q_val, q_val], color=color, linestyle=ls, linewidth=lw, zorder=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    left_color, right_color = _resolve_colors()
    edge_color = "#727272"
    quart_color = "#3A3A3A"
    sep_color = "#7A7A7A"

    datasets = _build_datasets()
    n = len(datasets)
    xs = np.arange(n, dtype=float)

    # Reference is 1183x558 (aspect ratio = 2.12)
    fig, ax = plt.subplots(figsize=(9.5, 4.48), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Draw split half-violins
    for x0, item in zip(xs, datasets):
        # Left half: 常态组
        ly, ld = _kde_half_profile(item["left"], bw_method=item["left_bw"], n_grid=420, cut=0.75)
        ax.fill_betweenx(
            ly, x0 - ld * item["left_w"], x0,
            facecolor=left_color, edgecolor=edge_color, linewidth=0.60, zorder=3,
        )
        _draw_quartile_lines(ax, x0, "left", ly, ld, item["left_w"], item["left"], color=quart_color)

        # Right half: 异常组
        ry, rd = _kde_half_profile(item["right"], bw_method=item["right_bw"], n_grid=420, cut=0.75)
        ax.fill_betweenx(
            ry, x0, x0 + rd * item["right_w"],
            facecolor=right_color, edgecolor=edge_color, linewidth=0.60, zorder=3,
        )
        _draw_quartile_lines(ax, x0, "right", ry, rd, item["right_w"], item["right"], color=quart_color)

        # Clean central spine line spanning combined extent
        y_lo = min(float(ly[0]), float(ry[0]))
        y_hi = max(float(ly[-1]), float(ry[-1]))
        ax.plot([x0, x0], [y_lo, y_hi], color=edge_color, linewidth=0.55, zorder=3.5)

    # Vertical dashed group dividers: 3 | 4 | 2
    for gx in (2.5, 6.5):
        ax.axvline(gx, color=sep_color, linestyle=(0, (4.2, 3.0)), linewidth=1.05, zorder=2)

    # Axes styling
    ax.set_xlim(-0.55, n - 0.45)
    ax.set_ylim(-3.80, 4.35)
    ax.set_xticks(xs)
    ax.set_xticklabels([d["label"] for d in datasets], fontsize=12.0, color="#111111")
    ax.set_yticks([-2, 0, 2])
    ax.set_yticklabels(["−2", "0", "2"], fontsize=12.0, color="#111111")
    ax.set_ylabel("平均归一化强度", fontsize=13.0, color="#111111", labelpad=9)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.9, colors="#111111", pad=5)

    # Legend with square swatches at top-left
    legend_handles = [
        Patch(facecolor=left_color, edgecolor="#5F5F5F", linewidth=0.7, label="常态组"),
        Patch(facecolor=right_color, edgecolor="#5F5F5F", linewidth=0.7, label="异常组"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.010, 0.975),
        frameon=False,
        fontsize=12.0,
        handlelength=1.15,
        handleheight=1.15,
        labelspacing=0.45,
        handletextpad=0.65,
    )

    # Layout tuning to match reference breathing room, label alignment, and ~2.12 aspect ratio
    fig.subplots_adjust(left=0.125, right=0.975, top=0.895, bottom=0.145)
    fig.text(0.036, 0.915, "c", fontsize=18.0, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.20, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
