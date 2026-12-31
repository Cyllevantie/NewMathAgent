# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Biexponential (arcsinh) transform matching classic dual-channel contour plot
# ---------------------------------------------------------------------------
_COFACTOR = 450.0
_TMIN = np.arcsinh(-1550.0 / _COFACTOR)   # ~ -1.946 -> 0.0 in axes coords
_TMAX = np.arcsinh(260000.0 / _COFACTOR)  # ~  7.053 -> 1.0 in axes coords


def _val_to_norm(val):
    t = np.arcsinh(np.asarray(val, dtype=float) / _COFACTOR)
    return (t - _TMIN) / (_TMAX - _TMIN)


def _resolve_colors():
    """Return exact source palette by default, or dynamically recolor when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolored = bool(pal_env or custom_env or cmap_env)

    # Exact source colors
    colors = {
        "gate_b": "#6A1B78",       # Purple box & B+ 态
        "gate_dp": "#F38F33",      # Orange box & 双高
        "gate_a": "#1B7A43",       # Green box & A+ 态
        "title_ctrl": "#1A1B7E",   # Deep navy
        "title_treat": "#E5191A",  # Vivid red
        "contour": "#262626",      # Dark charcoal contour rings
        "outlier": "#1A1A1A",      # Outlier dots
        "recolored": False,
        "cmap": None,
    }

    if not recolored:
        return colors

    colors["recolored"] = True
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        colors["gate_b"] = pal[0]
        colors["gate_dp"] = pal[1]
        colors["gate_a"] = pal[2]
        colors["title_ctrl"] = pal[0]
        colors["title_treat"] = pal[3] if len(pal) > 3 else pal[1]
        colors["contour"] = pal[4] if len(pal) > 4 else pal[0]
        colors["outlier"] = pal[0]
        if cmap_env:
            colors["cmap"] = plt.get_cmap(cmap_env)
        else:
            from matplotlib.colors import LinearSegmentedColormap
            colors["cmap"] = LinearSegmentedColormap.from_list(
                "nma_recolor", ["#FFFFFF", pal[2], pal[0]]
            )
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        colors["cmap"] = cmap
        colors["gate_b"] = cmap(0.20)
        colors["gate_dp"] = cmap(0.55)
        colors["gate_a"] = cmap(0.85)
        colors["title_ctrl"] = cmap(0.20)
        colors["title_treat"] = cmap(0.82)
        colors["contour"] = cmap(0.75)
        colors["outlier"] = cmap(0.65)

    return colors


def _build_tick_positions():
    major_vals = [0, 1e3, 1e4, 1e5]
    major_pos = _val_to_norm(major_vals)
    major_labels = ["0", r"$10^3$", r"$10^4$", r"$10^5$"]

    minor_vals = []
    # Negative tail ticks (compact cluster below 0)
    minor_vals.extend(np.arange(-1000, 0, 100))
    # Positive decade ticks
    minor_vals.extend(np.arange(100, 1000, 100))
    minor_vals.extend(np.arange(2000, 10000, 1000))
    minor_vals.extend(np.arange(20000, 100000, 10000))
    minor_vals.extend([200000])
    minor_pos = _val_to_norm(minor_vals)
    minor_pos = minor_pos[(minor_pos > 0.005) & (minor_pos < 0.995)]
    return major_pos, major_labels, minor_pos


def _sample_mixture(rng, components, n_total):
    """Sample 2D points from a weighted Gaussian mixture [(weight, mean, cov), ...]."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    pts = []
    for cnt, (_, mu, cov) in zip(counts, components):
        if cnt > 0:
            pts.append(rng.multivariate_normal(mu, cov, size=cnt))
    return np.vstack(pts)


def _generate_panel_data(panel_kind, seed):
    """Generate realistic synthetic dual-channel density fields + outlier dots in [0, 1]^2."""
    rng = np.random.default_rng(seed)

    if panel_kind == "ctrl":
        # Left panel: 35.3% B+ sleek vertical oval, 50.9% A+ blob with soft rounded shoulder into DP
        comps = [
            # B+ cluster (purple box)
            (0.355, [0.220, 0.665], [[0.025**2, 0.0], [0.0, 0.058**2]]),
            (0.035, [0.222, 0.725], [[0.021**2, 0.0], [0.0, 0.034**2]]),
            # A+ main cluster (green box)
            (0.420, [0.725, 0.365], [[0.046**2, -0.0004], [-0.0004, 0.052**2]]),
            (0.095, [0.760, 0.405], [[0.036**2, 0.0003], [0.0003, 0.040**2]]),
            (0.060, [0.692, 0.315], [[0.038**2, 0.0], [0.0, 0.034**2]]),
            # Subtle shoulder lobe reaching up-left into DP (orange box)
            (0.035, [0.640, 0.545], [[0.042**2, -0.0006], [-0.0006, 0.054**2]]),
        ]
        # Manual sparse outlier dots matching source distribution
        extra_outliers = np.vstack([
            rng.uniform([0.43, 0.50], [0.76, 0.84], size=(34, 2)),
            rng.uniform([0.43, 0.24], [0.60, 0.43], size=(12, 2)),
            rng.uniform([0.14, 0.52], [0.33, 0.84], size=(12, 2)),
            rng.uniform([0.33, 0.47], [0.42, 0.72], size=(6, 2)),
        ])
    else:
        # Right panel: 53.4% B+ taller vertical oval, 38.6% DP plump horizontal oval, 8% sparse A+ dots
        comps = [
            # B+ cluster (purple box)
            (0.460, [0.220, 0.665], [[0.030**2, 0.0], [0.0, 0.065**2]]),
            (0.055, [0.225, 0.735], [[0.025**2, 0.0], [0.0, 0.038**2]]),
            # Bridge whisper between B+ and DP right near x=0.37-0.42
            (0.018, [0.378, 0.676], [[0.038**2, 0.0], [0.0, 0.026**2]]),
            # DP main horizontal cluster (orange box)
            (0.365, [0.545, 0.680], [[0.048**2, 0.0003], [0.0003, 0.040**2]]),
            # Gentle rightward tail of DP oval
            (0.075, [0.640, 0.665], [[0.040**2, -0.0002], [-0.0002, 0.026**2]]),
        ]
        # Sparse outlier dots (especially representing the 8% A+ green gate)
        extra_outliers = np.vstack([
            rng.uniform([0.43, 0.19], [0.87, 0.42], size=(28, 2)),
            rng.uniform([0.43, 0.50], [0.83, 0.87], size=(16, 2)),
            rng.uniform([0.13, 0.50], [0.35, 0.87], size=(15, 2)),
            rng.uniform([0.36, 0.52], [0.46, 0.82], size=(7, 2)),
        ])

    pts = _sample_mixture(rng, comps, 4200)
    # Clip gently inside plot domain
    mask = (pts[:, 0] > 0.03) & (pts[:, 0] < 0.97) & (pts[:, 1] > 0.05) & (pts[:, 1] < 0.96)
    pts = pts[mask]

    # Smooth KDE on a fine grid for publication-crisp FlowJo-like contours
    grid_n = 180
    gx = np.linspace(0.0, 1.0, grid_n)
    gy = np.linspace(0.0, 1.0, grid_n)
    XX, YY = np.meshgrid(gx, gy)
    kde = gaussian_kde(pts.T, bw_method=0.17 if panel_kind == "ctrl" else 0.165)
    ZZ = kde(np.vstack([XX.ravel(), YY.ravel()])).reshape(XX.shape)
    ZZ = ZZ / ZZ.max()

    # Exact contour levels: outermost ~0.045, ~8 crisp concentric rings
    if panel_kind == "ctrl":
        levels = np.array([0.045, 0.10, 0.18, 0.28, 0.40, 0.54, 0.68, 0.83])
        # Tune local rounded bump at DP shoulder cleanly so it forms the exact connected lobe
        lobe = 0.072 * np.exp(-(((XX - 0.635) / 0.055) ** 2 + ((YY - 0.568) / 0.064) ** 2))
        ZZ = np.maximum(ZZ, lobe)
        ZZ = ZZ / ZZ.max()
    else:
        levels = np.array([0.050, 0.115, 0.20, 0.31, 0.44, 0.58, 0.72, 0.86])
        # Gentle rightward beak on DP cluster matching source right panel
        tail = 0.072 * np.exp(-(((XX - 0.675) / 0.050) ** 2 + ((YY - 0.658) / 0.032) ** 2))
        ZZ = np.maximum(ZZ, tail)
        ZZ = ZZ / ZZ.max()

    # Keep only outlier dots strictly outside the outermost contour
    ix = np.clip((extra_outliers[:, 0] * (grid_n - 1)).astype(int), 0, grid_n - 1)
    iy = np.clip((extra_outliers[:, 1] * (grid_n - 1)).astype(int), 0, grid_n - 1)
    out_mask = ZZ[iy, ix] < levels[0] * 0.92
    outliers = extra_outliers[out_mask]

    return XX, YY, ZZ, levels, outliers


def _draw_panel(ax, panel_kind, colors, show_y_labels=True, seed=42):
    XX, YY, ZZ, levels, outliers = _generate_panel_data(panel_kind, seed)

    # In recolor mode, add clean semi-transparent density fill so theme_recolor_diff is unmistakable
    if colors["recolored"] and colors["cmap"] is not None:
        fill_levels = np.concatenate([levels, [1.02]])
        ax.contourf(XX, YY, ZZ, levels=fill_levels, cmap=colors["cmap"], alpha=0.58, zorder=1)
        ax.contour(XX, YY, ZZ, levels=levels, cmap=colors["cmap"], linewidths=0.85, zorder=2)
    else:
        ax.contour(XX, YY, ZZ, levels=levels, colors=[colors["contour"]], linewidths=0.72, zorder=2)

    # Crisp outlier square dots
    if len(outliers) > 0:
        ax.scatter(
            outliers[:, 0], outliers[:, 1],
            s=1.2, marker="s", color=colors["outlier"],
            edgecolors="none", alpha=0.88, zorder=3,
        )

    # Gate box coordinates (identical across both panels)
    lw_box = 2.25
    # Purple box: B+ 态
    rect_b = Rectangle(
        (0.015, 0.435), 0.375, 0.550,
        fill=False, edgecolor=colors["gate_b"], linewidth=lw_box,
        joinstyle="miter", zorder=5,
    )
    # Orange box: 双高
    rect_dp = Rectangle(
        (0.410, 0.468), 0.575, 0.517,
        fill=False, edgecolor=colors["gate_dp"], linewidth=lw_box,
        joinstyle="miter", zorder=5,
    )
    # Green box: A+ 态
    rect_a = Rectangle(
        (0.410, 0.145), 0.575, 0.290,
        fill=False, edgecolor=colors["gate_a"], linewidth=lw_box,
        joinstyle="miter", zorder=5,
    )
    for r in (rect_b, rect_dp, rect_a):
        ax.add_patch(r)

    # Percentages & gate labels (Chinese localization & domain desensitization)
    if panel_kind == "ctrl":
        pct_b, pct_dp, pct_a = "35.3%", "13%", "50.9%"
        title_txt, title_col = "对照状态", colors["title_ctrl"]
    else:
        pct_b, pct_dp, pct_a = "53.4%", "38.6%", "8%"
        title_txt, title_col = "干预状态", colors["title_treat"]

    ax.text(0.035, 0.958, pct_b, ha="left", va="top", fontsize=13.5, color="#111111", zorder=6)
    ax.text(0.432, 0.958, pct_dp, ha="left", va="top", fontsize=13.5, color="#111111", zorder=6)
    ax.text(0.432, 0.172, pct_a, ha="left", va="bottom", fontsize=13.5, color="#111111", zorder=6)

    ax.text(0.202, 0.402, "B+ 态", ha="center", va="top", fontsize=12.6, color=colors["gate_b"], zorder=6)
    ax.text(0.960, 0.955, "双高", ha="right", va="top", fontsize=12.6, color=colors["gate_dp"], zorder=6)
    ax.text(0.697, 0.118, "A+ 态", ha="center", va="top", fontsize=12.6, color=colors["gate_a"], zorder=6)

    # Subplot title
    ax.text(
        0.5, 1.026, title_txt,
        transform=ax.transAxes, ha="center", va="bottom",
        fontsize=16.0, fontweight="bold", color=title_col,
    )

    # Limits, ticks, and spines
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)

    major_pos, major_labels, minor_pos = _build_tick_positions()
    ax.set_xticks(major_pos)
    ax.set_xticks(minor_pos, minor=True)
    ax.set_yticks(major_pos)
    ax.set_yticks(minor_pos, minor=True)

    if show_y_labels:
        ax.set_xticklabels(major_labels, fontsize=10.5, color="#111111")
        ax.set_yticklabels(major_labels, fontsize=10.5, color="#111111")
    else:
        ax.set_xticklabels([])
        ax.set_yticklabels([])

    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=1.1, pad=3.2, color="#111111")
    ax.tick_params(axis="both", which="minor", direction="out", length=3.0, width=0.85, color="#111111")

    for spine in ax.spines.values():
        spine.set_linewidth(1.0)
        spine.set_color("#111111")
    ax.set_facecolor("#FFFFFF")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio of source (1114 x 687 -> AR = 1.622)
    fig = plt.figure(figsize=(7.30, 4.50), dpi=240, facecolor="#FFFFFF")
    colors = _resolve_colors()

    # Invisible full-canvas anchor frame to lock exact aspect ratio under bbox_inches="tight"
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    anchor_ax.axis("off")
    anchor_ax.add_patch(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  facecolor="none", edgecolor="#FFFFFF", linewidth=0.5)
    )

    # Two square-ish side-by-side contour panels matching source proportions
    # Left panel: x=[0.145, 0.540], y=[0.160, 0.813] (2.88" x 2.94" = nearly exact square!)
    # Right panel: x=[0.572, 0.967], y=[0.160, 0.813] (gap = 0.032, exact match!)
    ax_left = fig.add_axes([0.145, 0.160, 0.395, 0.653])
    ax_right = fig.add_axes([0.572, 0.160, 0.395, 0.653])

    _draw_panel(ax_left, "ctrl", colors, show_y_labels=True, seed=202401)
    _draw_panel(ax_right, "treat", colors, show_y_labels=False, seed=202402)

    # Panel letter "B"
    fig.text(
        0.032, 0.955, "B",
        ha="left", va="top", fontsize=22.5, fontweight="bold", color="#111111",
    )

    # Top centered super-title (desensitized from "Gated on BAMs")
    fig.text(
        0.556, 0.958, "目标簇群门控",
        ha="center", va="top", fontsize=17.5, color="#111111",
    )

    # Left Y-axis label (desensitized from "MHCII-BV650")
    fig.text(
        0.072, 0.486, "信号通道 B",
        ha="center", va="center", rotation=90, fontsize=15.8, color="#111111",
    )

    # Shared bottom X-axis label (desensitized from "CD163-PE")
    fig.text(
        0.556, 0.050, "信号通道 A",
        ha="center", va="center", fontsize=15.8, color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
