"""1:1 replicated split-violin distribution figure (d00050).

Desensitized general-purpose academic template:
  "四维核心指标分半小提琴与分布对比面板"
Supports real-time NewMathAgent palette switching via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Rectangle
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None  # type: ignore[assignment]


plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> tuple[str, str]:
    """Return (left_color, right_color), honoring NewMathAgent live palette overrides."""
    has_override = bool(
        str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    if has_override and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 2:
                return str(pal[0]), str(pal[1])
        except Exception:
            pass
    # Original sampled exact HEX colors from lib1_10414_m07.png
    return "#7155A2", "#959699"


def _build_mixture(
    rng: np.random.Generator,
    components: list[tuple[float, float, float]],
    n_samples: int = 4200,
) -> np.ndarray:
    """Sample a 1D Gaussian mixture: list of (weight, mean, std)."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_samples, weights)
    parts = [
        rng.normal(loc=mean, scale=std, size=int(cnt))
        for cnt, (_, mean, std) in zip(counts, components)
        if cnt > 0
    ]
    return np.concatenate(parts)


def _eval_split_kde(
    left_samples: np.ndarray,
    right_samples: np.ndarray,
    y_min: float,
    y_max: float,
    bw_left: float,
    bw_right: float,
    max_width: float = 0.385,
    n_grid: int = 520,
    left_gain: float = 1.0,
    right_gain: float = 1.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Evaluate smooth KDE density profiles with crisp needle endpoints."""
    y_grid = np.linspace(y_min, y_max, n_grid)
    kde_l = gaussian_kde(left_samples, bw_method=bw_left)
    kde_r = gaussian_kde(right_samples, bw_method=bw_right)
    dl = kde_l(y_grid) * left_gain
    dr = kde_r(y_grid) * right_gain

    # Delicate endpoint taper so upper/lower tails terminate as sharp needles
    taper = np.ones_like(y_grid)
    edge_n = 22
    taper[:edge_n] = np.linspace(0.0, 1.0, edge_n) ** 1.45
    taper[-edge_n:] = np.linspace(1.0, 0.0, edge_n) ** 1.45
    dl *= taper
    dr *= taper

    peak = max(float(dl.max()), float(dr.max()), 1e-12)
    dl = (dl / peak) * max_width
    dr = (dr / peak) * max_width
    return y_grid, dl, dr


def _generate_features(seed: int = 2026050) -> list[dict[str, object]]:
    """Generate four dual-cluster distributions matching original silhouettes in biexp space.

    Biexponential / symlog tick mapping on visual y in [0, 1]:
      -10^3 -> 0.130
       10^2 -> 0.310
       10^3 -> 0.480
       10^4 -> 0.760
       10^5 -> 1.000
    """
    rng = np.random.default_rng(seed)
    return [
        {
            "label": "特征 F1\n(通道 A)",
            "left": _build_mixture(
                rng,
                [
                    (0.56, 0.565, 0.068),
                    (0.24, 0.660, 0.066),
                    (0.14, 0.460, 0.056),
                    (0.035, 0.755, 0.048),
                    (0.025, 0.280, 0.110),
                ],
            ),
            "right": _build_mixture(
                rng,
                [
                    (0.54, 0.345, 0.045),
                    (0.22, 0.435, 0.070),
                    (0.11, 0.545, 0.075),
                    (0.06, 0.220, 0.075),
                    (0.04, 0.675, 0.060),
                    (0.03, 0.110, 0.055),
                ],
            ),
            "y_min": 0.035,
            "y_max": 0.850,
            "bw_l": 0.20,
            "bw_r": 0.17,
            "left_gain": 0.99,
            "right_gain": 1.02,
            "iqr": (0.315, 0.382, 0.515),
        },
        {
            "label": "特征 F2\n(通道 B)",
            "left": _build_mixture(
                rng,
                [
                    (0.70, 0.730, 0.036),
                    (0.13, 0.785, 0.042),
                    (0.09, 0.650, 0.045),
                    (0.04, 0.500, 0.090),
                    (0.04, 0.260, 0.120),
                ],
            ),
            "right": _build_mixture(
                rng,
                [
                    (0.46, 0.695, 0.068),
                    (0.25, 0.575, 0.072),
                    (0.12, 0.780, 0.055),
                    (0.08, 0.440, 0.072),
                    (0.05, 0.290, 0.090),
                    (0.04, 0.145, 0.080),
                ],
            ),
            "y_min": 0.035,
            "y_max": 0.905,
            "bw_l": 0.16,
            "bw_r": 0.19,
            "left_gain": 1.00,
            "right_gain": 0.66,
            "iqr": (0.525, 0.660, 0.738),
        },
        {
            "label": "特征 F3\n(通道 C)",
            "left": _build_mixture(
                rng,
                [
                    (0.55, 0.650, 0.064),
                    (0.22, 0.560, 0.055),
                    (0.16, 0.745, 0.056),
                    (0.045, 0.435, 0.058),
                    (0.025, 0.290, 0.065),
                ],
            ),
            "right": _build_mixture(
                rng,
                [
                    (0.44, 0.430, 0.068),
                    (0.26, 0.555, 0.088),
                    (0.12, 0.350, 0.042),
                    (0.11, 0.680, 0.082),
                    (0.045, 0.790, 0.058),
                    (0.025, 0.240, 0.048),
                ],
            ),
            "y_min": 0.165,
            "y_max": 0.955,
            "bw_l": 0.21,
            "bw_r": 0.19,
            "left_gain": 1.00,
            "right_gain": 0.86,
            "iqr": (0.375, 0.488, 0.642),
        },
        {
            "label": "特征 F4\n(通道 D)",
            "left": _build_mixture(
                rng,
                [
                    (0.45, 0.520, 0.072),
                    (0.25, 0.425, 0.052),
                    (0.20, 0.645, 0.074),
                    (0.06, 0.770, 0.065),
                    (0.04, 0.315, 0.050),
                ],
            ),
            "right": _build_mixture(
                rng,
                [
                    (0.64, 0.348, 0.028),
                    (0.14, 0.430, 0.056),
                    (0.10, 0.560, 0.090),
                    (0.065, 0.715, 0.085),
                    (0.055, 0.275, 0.040),
                ],
            ),
            "y_min": 0.165,
            "y_max": 0.952,
            "bw_l": 0.20,
            "bw_r": 0.14,
            "left_gain": 0.64,
            "right_gain": 1.00,
            "iqr": (0.312, 0.372, 0.470),
        },
    ]


def build_figure() -> plt.Figure:
    c_left, c_right = _resolve_colors()
    outline_color = "#6E6E72"
    box_color = "#68686C"
    spine_color = "#1F1F1F"
    text_color = "#1A1A1A"

    # Exact aspect ratio matching 917 x 660 (1.3894)
    fig = plt.figure(figsize=(7.22, 5.20), facecolor="#FFFFFF")
    ax = fig.add_axes([0.198, 0.180, 0.768, 0.748])
    ax.set_facecolor("#FFFFFF")

    features = _generate_features()
    x_positions = np.arange(len(features), dtype=float)

    for xi, feat in zip(x_positions, features):
        y_grid, dl, dr = _eval_split_kde(
            feat["left"],  # type: ignore[arg-type]
            feat["right"],  # type: ignore[arg-type]
            y_min=float(feat["y_min"]),  # type: ignore[arg-type]
            y_max=float(feat["y_max"]),  # type: ignore[arg-type]
            bw_left=float(feat["bw_l"]),  # type: ignore[arg-type]
            bw_right=float(feat["bw_r"]),  # type: ignore[arg-type]
            max_width=0.39,
            n_grid=540,
            left_gain=float(feat["left_gain"]),  # type: ignore[arg-type]
            right_gain=float(feat["right_gain"]),  # type: ignore[arg-type]
        )

        # Left half violin (Cluster 1)
        ax.fill_betweenx(
            y_grid,
            xi - dl,
            xi,
            facecolor=c_left,
            edgecolor=outline_color,
            linewidth=1.42,
            zorder=2,
            joinstyle="round",
        )
        # Right half violin (Other clusters)
        ax.fill_betweenx(
            y_grid,
            xi,
            xi + dr,
            facecolor=c_right,
            edgecolor=outline_color,
            linewidth=1.42,
            zorder=2,
            joinstyle="round",
        )

        # Crisp dividing center spine
        ax.plot(
            [xi, xi],
            [float(y_grid[0]), float(y_grid[-1])],
            color=outline_color,
            linewidth=1.18,
            solid_capstyle="round",
            zorder=3,
        )

        # Combined inner IQR rectangle + white median dot
        q25, q50, q75 = feat["iqr"]  # type: ignore[misc]
        box_half_w = 0.032
        iqr_rect = Rectangle(
            (xi - box_half_w, q25),
            2.0 * box_half_w,
            q75 - q25,
            facecolor=box_color,
            edgecolor=box_color,
            linewidth=0.5,
            zorder=4,
        )
        ax.add_patch(iqr_rect)
        ax.scatter(
            [xi],
            [q50],
            s=11.5,
            facecolor="#FFFFFF",
            edgecolor="none",
            zorder=5,
        )

    # Axes limits and biexponential-spaced ticks
    ax.set_xlim(-0.50, 3.55)
    ax.set_ylim(-0.005, 1.005)

    ax.set_yticks([0.130, 0.310, 0.480, 0.760, 1.000])
    ax.set_yticklabels(
        [r"$-10^{3}$", r"$10^{2}$", r"$10^{3}$", r"$10^{4}$", r"$10^{5}$"],
        fontsize=14.2,
        color=text_color,
    )
    ax.set_ylabel("响应强度 (a.u.)", fontsize=15.5, color=text_color, labelpad=11)

    ax.set_xticks(x_positions)
    ax.set_xticklabels(
        [str(f["label"]) for f in features],
        fontsize=13.2,
        color=text_color,
        linespacing=1.24,
    )

    # Minimalist thick spines (left and bottom only)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["left"].set_linewidth(1.85)
    ax.spines["bottom"].set_color(spine_color)
    ax.spines["bottom"].set_linewidth(1.85)

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=7.0,
        width=1.85,
        color=spine_color,
        pad=6,
    )
    ax.minorticks_off()

    # Horizontal legend aligned cleanly with the upper tick mark
    legend_handles = [
        Patch(facecolor=c_left, edgecolor=outline_color, linewidth=1.10, label="聚类 1"),
        Patch(facecolor=c_right, edgecolor=outline_color, linewidth=1.10, label="其他聚类"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.44, 1.032),
        ncol=2,
        frameon=False,
        handlelength=1.95,
        handleheight=0.86,
        handletextpad=0.65,
        columnspacing=1.35,
        fontsize=13.8,
    )
    for txt in leg.get_texts():
        txt.set_color(text_color)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00050.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    # Save exact canvas ratio with comfortable white margins matching the original
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
