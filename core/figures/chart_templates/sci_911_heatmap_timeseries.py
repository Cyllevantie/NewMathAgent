# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _resolve_theme():
    """Return exact source colors by default; switch when theme env hooks are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor_discrete = bool(env_pal or env_custom)

    if recolor_discrete:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal = pal + pal
        band_rgb = np.array(mcolors.to_rgb(pal[0]))
        band_color = mcolors.to_hex(0.45 * band_rgb + 0.55 * np.ones(3))
        line_color = pal[1]
        scatter_color = pal[2]
        legend_dot_color = pal[2]
        spec_cmap = plt.get_cmap(env_cmap) if env_cmap else mcolors.LinearSegmentedColormap.from_list(
            "custom_spec", [pal[1], pal[2], pal[0], "#F5F0B0"]
        )
    else:
        band_color = "#F9CEA4"
        line_color = "#000000"
        scatter_color = "#9E9D9D"
        legend_dot_color = "#A9A7A7"
        spec_cmap = plt.get_cmap(env_cmap) if env_cmap else plt.get_cmap("viridis")

    return {
        "band_color": band_color,
        "line_color": line_color,
        "scatter_color": scatter_color,
        "legend_dot_color": legend_dot_color,
        "spec_cmap": spec_cmap,
    }


def _gen_day_series(rng, day, mean_fn, spread_scale=1.0, n_bouts=14, pts_per_bout=(150, 260), window=45):
    """Generate realistic clustered high-density scatter points and their true moving average."""
    x_list = []
    y_list = []

    bout_centers = np.linspace(day + 0.365, day + 0.795, n_bouts)
    bout_centers += rng.uniform(-0.008, 0.008, size=n_bouts)
    bout_centers = np.clip(bout_centers, day + 0.355, day + 0.805)

    for bc in bout_centers:
        n_pts = int(rng.integers(pts_per_bout[0], pts_per_bout[1]))
        half_w = rng.uniform(0.012, 0.022)
        xs = rng.uniform(bc - half_w, bc + half_w, size=n_pts)
        base_mu = mean_fn(xs - day)
        bout_shift = rng.normal(0.0, 0.14 * spread_scale)
        # Right-skewed distribution matching sparse high-value tail and smooth tapered bottom
        eps = rng.normal(0.0, 0.42 * spread_scale, size=n_pts)
        tail = rng.exponential(0.30 * spread_scale, size=n_pts) * (rng.random(n_pts) < 0.34)
        spike = rng.uniform(0.55, 1.45, size=n_pts) * (rng.random(n_pts) < 0.032) * spread_scale
        ys = base_mu + bout_shift + eps + tail + spike
        # Smooth soft lower taper instead of hard flat clipping
        low_mask = ys < 0.55
        if np.any(low_mask):
            ys[low_mask] = 0.55 - 0.25 * np.tanh((0.55 - ys[low_mask]) / 0.45) + rng.normal(0.0, 0.04, size=int(np.sum(low_mask)))
        ys = np.clip(ys, 0.22, 4.42)
        x_list.append(xs)
        y_list.append(ys)

    xs_all = np.concatenate(x_list)
    ys_all = np.concatenate(y_list)
    order = np.argsort(xs_all)
    xs_all = xs_all[order]
    ys_all = ys_all[order]

    # Moving average with small local kernel for crisp Nature-like high-frequency fluctuations
    kernel = np.ones(window, dtype=float) / window
    ma_x = np.convolve(xs_all, kernel, mode="valid")
    ma_y = np.convolve(ys_all, kernel, mode="valid")
    return xs_all, ys_all, ma_x, ma_y


def _add_ridge(img, x, y, x0, x1, y0, y1, width, amp, wave_amp=0.0, wave_freq=18.0, phase=0.0, mod_rng=None):
    """Draw a smooth frequency-modulated harmonic ridge onto a spectrogram canvas."""
    mask_x = (x >= x0) & (x <= x1)
    if not np.any(mask_x):
        return
    t = np.zeros_like(x)
    t[mask_x] = (x[mask_x] - x0) / max(x1 - x0, 1e-6)
    yc = y0 + (y1 - y0) * t + wave_amp * np.sin(wave_freq * t + phase)
    env = np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 0.55
    if mod_rng is not None:
        knots = mod_rng.uniform(0.35, 1.25, size=7)
        tk = np.linspace(0.0, 1.0, len(knots))
        env *= np.interp(t, tk, knots)
    profile = np.exp(-0.5 * ((y - yc) / width) ** 2)
    img += amp * mask_x * env * profile


def _make_spectrogram(kind, seed):
    """Synthesize a clean 2D time-frequency spectrogram array matching each stage."""
    rng = np.random.default_rng(seed)
    ny, nx = 96, 96
    xv = np.linspace(0.0, 1.0, nx)
    yv = np.linspace(0.0, 1.0, ny)
    x, y = np.meshgrid(xv, yv)
    img = np.zeros((ny, nx), dtype=float)

    if kind == "before":
        # Low-frequency bright burst on bottom-left
        _add_ridge(img, x, y, 0.08, 0.34, 0.16, 0.13, 0.022, 0.85, 0.012, 16, 0.4, rng)
        _add_ridge(img, x, y, 0.18, 0.42, 0.11, 0.10, 0.018, 0.42, 0.008, 12, 1.1, rng)
        # Early vertical/harmonic wisps
        for yy in np.linspace(0.28, 0.88, 7):
            _add_ridge(img, x, y, 0.24, 0.38, yy, yy + 0.02, 0.014, rng.uniform(0.18, 0.40), 0.006, 14, rng.uniform(0, 6))
        # Mid horizontal rippled harmonics
        for yy, amp in [(0.31, 0.48), (0.39, 0.56), (0.48, 0.45), (0.56, 0.36), (0.64, 0.26)]:
            _add_ridge(img, x, y, 0.22, 0.84, yy, yy + rng.uniform(-0.04, 0.04), 0.016, amp, 0.015, 22, rng.uniform(0, 6), rng)
        # Right-side stacked bright harmonics
        for yy, dy, amp in [(0.26, 0.05, 0.42), (0.36, 0.08, 0.62), (0.48, 0.06, 0.72), (0.59, 0.05, 0.68), (0.71, 0.04, 0.50), (0.82, 0.03, 0.32)]:
            _add_ridge(img, x, y, 0.66, 0.99, yy, yy + dy, 0.018, amp, 0.014, 18, rng.uniform(0, 6), rng)
        img += 0.025 * rng.uniform(0.0, 1.0, size=img.shape)

    elif kind == "cno":
        # Sparser motif with small bottom-left spot and right diagonal cluster
        _add_ridge(img, x, y, 0.14, 0.36, 0.14, 0.13, 0.018, 0.52, 0.006, 10, 0.2, rng)
        _add_ridge(img, x, y, 0.60, 0.74, 0.12, 0.11, 0.015, 0.22, 0.0, 10, 0.0)
        # Sparse diagonal descending sweeps in right half
        for x0, x1, y0, y1, amp in [
            (0.45, 0.82, 0.53, 0.36, 0.48),
            (0.56, 0.88, 0.62, 0.44, 0.56),
            (0.62, 0.88, 0.74, 0.56, 0.52),
            (0.66, 0.86, 0.85, 0.71, 0.46),
        ]:
            _add_ridge(img, x, y, x0, x1, y0, y1, 0.015, amp, 0.016, 20, rng.uniform(0, 6), rng)
        # Stacked faint horizontal bursts on right
        for yy in np.linspace(0.32, 0.88, 8):
            _add_ridge(img, x, y, 0.64, 0.86, yy, yy + 0.02, 0.013, rng.uniform(0.24, 0.52), 0.010, 26, rng.uniform(0, 6), rng)
        img += 0.02 * rng.uniform(0.0, 1.0, size=img.shape)

    elif kind == "after":
        # Clear converging diagonal harmonic bands with bright green-yellow core
        _add_ridge(img, x, y, 0.14, 0.30, 0.15, 0.12, 0.016, 0.24, 0.006, 12, 0.3, rng)
        for x0, x1, y0, y1, amp in [
            (0.22, 0.58, 0.34, 0.24, 0.38),
            (0.32, 0.76, 0.44, 0.25, 0.68),
            (0.46, 0.90, 0.48, 0.29, 0.82),
            (0.56, 0.96, 0.56, 0.37, 0.88),
            (0.60, 0.95, 0.65, 0.47, 0.54),
            (0.66, 0.91, 0.75, 0.60, 0.36),
        ]:
            _add_ridge(img, x, y, x0, x1, y0, y1, 0.017, amp, 0.012, 18, rng.uniform(0, 6), rng)
        img += 0.018 * rng.uniform(0.0, 1.0, size=img.shape)

    else:  # "tutor" / reference template
        # Compact low-freq anchor at bottom-left
        _add_ridge(img, x, y, 0.08, 0.29, 0.12, 0.08, 0.020, 0.78, 0.008, 14, 0.5, rng)
        _add_ridge(img, x, y, 0.18, 0.34, 0.19, 0.15, 0.016, 0.26, 0.005, 10, 0.0)
        # Clean diagonal mid sweeps
        for x0, x1, y0, y1, amp in [
            (0.26, 0.66, 0.35, 0.22, 0.52),
            (0.38, 0.74, 0.42, 0.26, 0.58),
            (0.48, 0.80, 0.50, 0.34, 0.48),
        ]:
            _add_ridge(img, x, y, x0, x1, y0, y1, 0.015, amp, 0.010, 16, rng.uniform(0, 6), rng)
        # Neat stacked reference harmonics in right column
        for yy, amp in [
            (0.24, 0.42), (0.31, 0.56), (0.39, 0.58), (0.47, 0.64),
            (0.55, 0.58), (0.63, 0.68), (0.71, 0.62), (0.79, 0.54), (0.87, 0.38),
        ]:
            _add_ridge(img, x, y, 0.50, 0.80, yy, yy + 0.025, 0.013, amp, 0.010, 22, rng.uniform(0, 6), rng)
        img += 0.015 * rng.uniform(0.0, 1.0, size=img.shape)

    # Smooth and enhance contrast on dark background
    img = gaussian_filter(img, sigma=0.9)
    img = np.clip((img - 0.035) / max(img.max() - 0.035, 1e-6), 0.0, 1.0) ** 1.05
    return img


def main():
    theme = _resolve_theme()
    rng = np.random.default_rng(20260911)

    # Exact aspect ratio matching 547x668 (AR=0.819)
    fig = plt.figure(figsize=(5.47, 6.68), facecolor="#FFFFFF")

    # Invisible corner anchors to lock bounding box exactly when saving with bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    # Panel label
    fig.text(0.068, 0.916, "e", fontsize=22, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Main scatter + moving average axes
    ax = fig.add_axes([0.198, 0.170, 0.516, 0.630])
    ax.set_facecolor("none")

    # Shaded intervention interval (x=67 to 68)
    ax.axvspan(67.0, 68.0, ymin=0.0, ymax=1.0, color=theme["band_color"], alpha=0.92, zorder=0, lw=0)
    ax.text(
        67.5, 5.14, "介入",
        ha="center", va="bottom", fontsize=13.5, fontweight="normal", color="#000000"
    )

    # Trend functions (offset t = x - day in [0.35, 0.81])
    day_configs = [
        (65, lambda t: 1.72 + 0.18 * np.sin(8.0 * (t - 0.35)) + 0.12 * (t - 0.55), 0.95, 14, (140, 220), 42),
        (66, lambda t: 2.08 + 0.42 * np.exp(-((t - 0.48) / 0.075) ** 2) - 0.48 * np.clip((t - 0.54) / 0.25, 0, 1), 1.08, 15, (150, 240), 40),
        (67, lambda t: 1.38 + 0.12 * np.cos(10.0 * (t - 0.36)) - 0.08 * (t - 0.55), 0.88, 15, (160, 240), 42),
        (68, lambda t: 1.40 + 0.14 * np.sin(9.0 * (t - 0.35)) + 0.06 * (t - 0.55), 0.92, 15, (160, 250), 42),
        (69, lambda t: 1.24 + 0.34 * ((t - 0.35) / 0.45), 0.88, 14, (150, 230), 42),
    ]

    for day, mean_fn, spread, n_bouts, ppb, win in day_configs:
        xs, ys, ma_x, ma_y = _gen_day_series(
            rng, day, mean_fn, spread_scale=spread, n_bouts=n_bouts, pts_per_bout=ppb, window=win
        )
        ax.scatter(
            xs, ys,
            s=4.8, c=theme["scatter_color"], alpha=0.28, edgecolors="none",
            linewidths=0.0, rasterized=True, zorder=2
        )
        ax.plot(
            ma_x, ma_y,
            color=theme["line_color"], lw=2.15, solid_capstyle="round", solid_joinstyle="round", zorder=4
        )

    # Axes limits, ticks, spines
    ax.set_xlim(65.0, 70.0)
    ax.set_ylim(0.0, 5.0)
    ax.set_xticks([65, 66, 67, 68, 69, 70])
    ax.set_xticklabels(["", "66", "", "68", "", "70"], fontsize=14, color="#000000")
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=14, color="#000000")

    ax.tick_params(axis="both", which="major", direction="in", length=7.0, width=1.0, pad=5, colors="#000000")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.set_xlabel("运行周期 (天)", fontsize=14, color="#000000", labelpad=8)
    ax.set_ylabel("与基准距离 (a.u.)", fontsize=14, color="#000000", labelpad=7)

    # Clean borderless legend in upper-left
    legend_handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=7.5,
               markerfacecolor=theme["legend_dot_color"], markeredgecolor="none", label="全部"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=7.5,
               markerfacecolor=theme["line_color"], markeredgecolor="none", label="滑动均值"),
    ]
    ax.legend(
        handles=legend_handles, loc="upper left", bbox_to_anchor=(0.015, 0.995),
        frameon=False, fontsize=12.0, handletextpad=0.35, labelspacing=0.45, borderpad=0.1,
        handlelength=1.0
    )

    # Right column: 4 spectrogram thumbnails
    spec_items = [
        ("before", "干预前", 0.699, 101),
        ("cno",    "介入期", 0.499, 202),
        ("after",  "干预后", 0.299, 303),
        ("tutor",  "基准模板", 0.099, 404),
    ]
    spec_left = 0.762
    spec_width = 0.166
    spec_height = 0.135

    for kind, label, bottom, seed in spec_items:
        ax_s = fig.add_axes([spec_left, bottom, spec_width, spec_height])
        arr = _make_spectrogram(kind, seed)
        ax_s.imshow(
            arr, origin="lower", aspect="auto", cmap=theme["spec_cmap"],
            vmin=0.0, vmax=1.0, interpolation="bilinear"
        )
        ax_s.set_xticks([])
        ax_s.set_yticks([])
        for sp in ax_s.spines.values():
            sp.set_visible(False)
        ax_s.set_title(label, fontsize=13, color="#000000", pad=4)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
