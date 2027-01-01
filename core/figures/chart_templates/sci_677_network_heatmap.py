# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter1d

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


def _blend_with_white(color, frac_white: float):
    r, g, b = mcolors.to_rgb(color)
    return (
        r + (1.0 - r) * frac_white,
        g + (1.0 - g) * frac_white,
        b + (1.0 - b) * frac_white,
    )


def _darken(color, factor: float):
    r, g, b = mcolors.to_rgb(color)
    return (r * factor, g * factor, b * factor)


def _resolve_colormap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        return plt.get_cmap(env_cmap)
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) == 1:
            pal = [pal[0], _darken(pal[0], 0.6)]
        c0 = _blend_with_white(pal[0], 0.72)
        c1 = _blend_with_white(pal[0], 0.30)
        c2 = mcolors.to_rgb(pal[0])
        c3 = mcolors.to_rgb(pal[1 % len(pal)])
        c4 = _darken(pal[min(2, len(pal) - 1)], 0.45)
        return LinearSegmentedColormap.from_list(
            "d00677_themed",
            [(0.00, c0), (0.20, c1), (0.42, c2), (0.72, c3), (1.00, c4)],
        )

    # Exact peach -> coral -> crimson palette matched to reference swatches
    return LinearSegmentedColormap.from_list(
        "d00677_ref",
        [
            (0.00, "#FCEBE2"),
            (0.11, "#F2D3C4"),
            (0.25, "#EF9B84"),
            (0.50, "#EC6953"),
            (0.75, "#E0222E"),
            (1.00, "#8B0D1C"),
        ],
    )


def _build_interaction_matrix(bounds: np.ndarray, n_bins: int = 520, seed: int = 20260760) -> np.ndarray:
    rng = np.random.default_rng(seed)
    max_val = float(bounds[-1])
    pos = (np.arange(n_bins) + 0.5) / n_bins * max_val
    cid = np.clip(np.searchsorted(bounds, pos, side="right") - 1, 0, len(bounds) - 2)

    # Subtle coverage / accessibility modulation across loci (creates realistic plaid streaks)
    raw_cov = rng.normal(0.0, 1.0, size=n_bins)
    cov = 1.0 + 0.08 * gaussian_filter1d(raw_cov, sigma=2.2) + 0.055 * raw_cov

    # Low-signal masked / attenuation lines reminiscent of real interaction maps
    dropout_locs = [0.11, 0.29, 0.50, 0.72, 0.94, 1.08, 1.35, 1.51, 1.66, 1.80, 1.93, 2.15, 2.34]
    for loc in dropout_locs:
        idx = int(np.argmin(np.abs(pos - loc)))
        w = int(rng.choice([1, 2]))
        cov[max(0, idx - w + 1) : min(n_bins, idx + w)] *= rng.uniform(0.68, 0.82)

    # Slight extra bright/dim broad streaks
    broad = gaussian_filter1d(rng.normal(0.0, 1.0, size=n_bins), sigma=9.0)
    cov *= (1.0 + 0.055 * broad)
    cov = np.clip(cov, 0.52, 1.32)
    cov_mat = np.outer(cov, cov)

    # Off-diagonal background matrix (log10 interaction frequency)
    idx_grid = np.arange(n_bins)
    dist = np.abs(idx_grid[:, None] - idx_grid[None, :])
    bg_noise = rng.normal(0.0, 0.130, size=(n_bins, n_bins))
    bg_noise = 0.5 * (bg_noise + bg_noise.T)
    bg = 0.42 * cov_mat + 0.045 * np.exp(-dist / 110.0) + bg_noise

    mat = np.clip(bg, 0.05, 1.25)

    # Diagonal block structure for all 19 coupled clusters
    n_clusters = len(bounds) - 1
    for k in range(n_clusters):
        mask = cid == k
        idxs = np.where(mask)[0]
        if idxs.size == 0:
            continue
        i0, i1 = idxs[0], idxs[-1] + 1
        m = i1 - i0
        sub_d = np.abs(np.arange(m)[:, None] - np.arange(m)[None, :]).astype(float)

        # Compartment-like subtle checkerboard modulation inside larger blocks
        if m >= 12:
            comp_raw = gaussian_filter1d(rng.normal(0.0, 1.0, size=m), sigma=max(2.0, m / 9.0))
            comp_field = np.tanh(comp_raw * 2.0)
            comp_mod = 0.060 * np.outer(comp_field, comp_field)
        else:
            comp_mod = 0.0

        # Intra-cluster baseline + sharp diagonal power-law decay (soft salmon -> coral ridge)
        block_gain = rng.uniform(0.95, 1.05)
        intra_floor = (0.69 + 0.04 * (k / n_clusters)) * block_gain
        diag_decay = 1.38 * (sub_d + 1.25) ** (-0.56)
        sub_noise = rng.normal(0.0, 0.095, size=(m, m))
        sub_noise = 0.5 * (sub_noise + sub_noise.T)

        sub_cov = np.clip(cov_mat[i0:i1, i0:i1], 0.65, 1.25)
        block = (intra_floor + diag_decay + comp_mod) * (0.76 + 0.24 * sub_cov) + sub_noise

        # Slight edge tapering so block borders blend cleanly against background
        block = np.clip(block, 0.25, 2.95)
        mat[i0:i1, i0:i1] = block

    # Ensure exact symmetry and final dynamic range [0, 4]
    mat = 0.5 * (mat + mat.T)
    return np.clip(mat, 0.0, 4.0)


def main():
    bounds = np.array([
        0.00, 0.22, 0.44, 0.63, 0.82, 0.99, 1.15, 1.30, 1.44, 1.58,
        1.73, 1.86, 1.99, 2.11, 2.21, 2.31, 2.40, 2.48, 2.55, 2.58,
    ])
    max_val = float(bounds[-1])

    mat = _build_interaction_matrix(bounds, n_bins=520, seed=20260760)
    cmap = _resolve_colormap()

    # Exact reference aspect ratio: 1068 x 1093 (AR = 0.9771)
    fig = plt.figure(figsize=(7.20, 7.37), facecolor="#FFFFFF")

    # Main heatmap axes matched to reference bbox: x=[0.154, 0.897], y=[0.116, 0.925]
    ax = fig.add_axes([0.154, 0.116, 0.743, 0.809])
    im = ax.imshow(
        mat,
        origin="lower",
        extent=[0.0, max_val, 0.0, max_val],
        cmap=cmap,
        vmin=0.0,
        vmax=4.0,
        aspect="auto",
        interpolation="nearest",
        zorder=1,
    )

    # Dashed bounding boxes around each diagonal cluster block
    for i in range(len(bounds) - 1):
        b0 = float(bounds[i])
        b1 = float(bounds[i + 1])
        size = b1 - b0
        dash = (0, (3.2, 2.3)) if size >= 0.07 else (0, (2.2, 1.8))
        rect = Rectangle(
            (b0, b0),
            size,
            size,
            fill=False,
            edgecolor="#35302E",
            linewidth=0.75,
            linestyle=dash,
            clip_on=False,
            zorder=5,
        )
        ax.add_patch(rect)

    # Hide spines to match the clean borderless contact map style
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Axis ticks (without default labels so tight tail ticks never collide)
    ax.set_xlim(0.0, max_val)
    ax.set_ylim(0.0, max_val)
    ax.set_xticks(bounds)
    ax.set_yticks(bounds)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.2,
        width=0.8,
        color="#333333",
        top=False,
        right=False,
    )

    # Custom Y tick labels (evenly separate tight top trio 2.48 / 2.55 / 2.58)
    y_label_pos = bounds.copy()
    y_label_pos[-3] = 2.476
    y_label_pos[-2] = 2.560
    y_label_pos[-1] = 2.644
    for val, y_pos in zip(bounds, y_label_pos):
        label = "0" if val == 0.0 else f"{val:.2f}"
        ax.text(
            -0.055,
            y_pos,
            label,
            ha="right",
            va="center",
            fontsize=9.8,
            color="#1A1A1A",
            clip_on=False,
        )

    # Custom X tick labels ("1" .. "19", aligned to cluster right boundaries;
    # smoothly space the crowded right tail 15..19 to avoid any overlap)
    x_label_pos = bounds[1:].copy()
    tail_offsets = {
        15: 2.300,
        16: 2.392,
        17: 2.482,
        18: 2.572,
        19: 2.662,
    }
    for idx in range(1, 20):
        xpos = tail_offsets.get(idx, float(x_label_pos[idx - 1]))
        ax.text(
            xpos,
            -0.055,
            str(idx),
            ha="center",
            va="top",
            fontsize=9.6,
            color="#1A1A1A",
            clip_on=False,
        )

    # Axis titles (Chinese-localized & domain-desensitized)
    fig.text(
        0.054,
        0.520,
        r"累计区间尺度 ($\times 10^{9}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.5,
        color="#1A1A1A",
    )
    fig.text(
        0.525,
        0.042,
        "耦合簇群编号",
        ha="center",
        va="center",
        fontsize=12.5,
        color="#1A1A1A",
    )

    # Top-left bold panel label
    fig.text(
        0.048,
        0.952,
        "d",
        ha="left",
        va="top",
        fontsize=18.5,
        fontweight="bold",
        color="#111111",
    )

    # Vertical colorbar positioned tightly at bottom-right margin
    cax = fig.add_axes([0.909, 0.119, 0.021, 0.182])
    cb = fig.colorbar(im, cax=cax, orientation="vertical")
    cb.set_ticks([0, 1, 2, 3, 4])
    cb.set_ticklabels(["0", "1", "2", "3", "4"])
    cb.outline.set_edgecolor("#3A3533")
    cb.outline.set_linewidth(0.75)
    cax.tick_params(
        axis="y",
        direction="in",
        length=2.8,
        width=0.75,
        color="#3A3533",
        pad=5.5,
        labelsize=10.5,
        right=True,
        left=False,
    )
    for t in cax.get_yticklabels():
        t.set_color("#1A1A1A")

    # Colorbar vertical title directly above the bar (reading top-to-bottom)
    fig.text(
        0.920,
        0.312,
        r"$\log_{10}$(交互频次)",
        rotation=-90,
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#1A1A1A",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
