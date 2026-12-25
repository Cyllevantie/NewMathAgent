import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, Polygon

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        # Ensure at least 6 distinct colors by cycling if needed
        c = [pal[i % len(pal)] for i in range(6)]
        colors = {
            "raster_1": c[0],
            "raster_2": c[1],
            "psd_1": c[0],
            "psd_2": c[1],
            "mod_0": c[2],
            "mod_1": c[3],
            "mod_2": c[1],
            "mod_3": c[0],
            "hist": c[4],
            "node": c[0],
            "traj_1": c[0],
            "traj_2": c[1],
        }
    else:
        colors = {
            "raster_1": "#0B4B85",
            "raster_2": "#D81B78",
            "psd_1": "#2673A5",
            "psd_2": "#DA78B2",
            "mod_0": "#1B2564",
            "mod_1": "#6D328A",
            "mod_2": "#DF8DC4",
            "mod_3": "#1E7F97",
            "hist": "#CDB48C",
            "node": "#3A8FA5",
            "traj_1": "#3B7CA5",
            "traj_2": "#DF8DC4",
        }

    if cmap_env:
        heat_cmap = plt.get_cmap(cmap_env)
        rate_cmap = plt.get_cmap(cmap_env)
    else:
        heat_cmap = plt.get_cmap("magma")
        rate_cmap = plt.get_cmap("jet")

    return colors, heat_cmap, rate_cmap


def _make_hex_grid_map(size=64, k=2.0, angle_deg=12.0, phase=(0.0, 0.0), smooth=True):
    """Generate a synthetic periodic hexagonal spatial response map."""
    y, x = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    ang = np.deg2rad(angle_deg)
    val = np.zeros_like(x)
    for m in range(3):
        theta = ang + m * np.pi / 3.0
        kx = np.cos(theta) * k * np.pi
        ky = np.sin(theta) * k * np.pi
        val += np.cos(kx * (x - phase[0]) + ky * (y - phase[1]))
    val = (val + 1.5) / 4.5
    val = np.clip(val, 0.0, 1.0) ** 1.35
    if not smooth:
        val = np.clip(val, 0.0, 1.0)
    return val


def _make_irregular_rate_map(rng, n_peaks=7, size=56, sigma=0.12):
    """Generate a realistic irregular 2D spatial rate map with distinct Gaussian peaks."""
    y, x = np.mgrid[0:1:complex(size), 0:1:complex(size)]
    field = np.full((size, size), 0.18) + rng.uniform(-0.04, 0.05, size=(size, size))
    # Light smooth background ripple
    for _ in range(3):
        bx, by = rng.uniform(0.1, 0.9, 2)
        field += 0.12 * np.exp(-(((x - bx) ** 2) + ((y - by) ** 2)) / (2 * 0.25**2))
    # Place well-spread peaks
    placed = []
    for _ in range(n_peaks * 4):
        if len(placed) >= n_peaks:
            break
        cx, cy = rng.uniform(0.08, 0.92), rng.uniform(0.08, 0.92)
        if all((cx - px) ** 2 + (cy - py) ** 2 > 0.20**2 for px, py in placed):
            placed.append((cx, cy))
    for cx, cy in placed:
        amp = rng.uniform(0.60, 1.0)
        sx = sigma * rng.uniform(0.75, 1.20)
        sy = sigma * rng.uniform(0.75, 1.20)
        field += amp * np.exp(-(((x - cx) ** 2) / (2 * sx**2) + ((y - cy) ** 2) / (2 * sy**2)))
    field = (field - field.min()) / (field.max() - field.min() + 1e-9)
    return np.clip(field, 0.0, 1.0)


def _generate_raster_segments(rng, n_trials=165, track_len=320.0, density=1.0, bands=None):
    """Generate horizontal raster tick segments representing 1D event positions per round."""
    xs = []
    ys = []
    for t in range(n_trials):
        n_events = rng.poisson(int(11 * density))
        for _ in range(n_events):
            if bands is not None and rng.random() < 0.72:
                center = rng.choice(bands)
                pos = rng.normal(center, 28.0)
            else:
                pos = rng.uniform(4.0, track_len - 4.0)
            if 0.0 <= pos <= track_len:
                seg = rng.uniform(9.0, 26.0)
                xs.append((max(0.0, pos - seg / 2.0), min(track_len, pos + seg / 2.0)))
                ys.append(t)
    return xs, ys


def _generate_psd_curve(rng, freqs, peaks, peak_heights, noise_scale=8.0, base_level=3.0):
    """Generate a PSD curve with sharp spectral peaks and realistic background ripples."""
    y = np.full_like(freqs, base_level)
    # Smooth colored background fluctuations
    for _ in range(28):
        f0 = rng.uniform(0.08, 2.7)
        w = rng.uniform(0.025, 0.085)
        a = rng.uniform(0.2, 1.0) * noise_scale * np.exp(-0.75 * max(0.0, f0 - 0.5))
        y += a * np.exp(-0.5 * ((freqs - f0) / w) ** 2)
    # Sharp peaks
    for pf, ph in zip(peaks, peak_heights):
        y += ph * np.exp(-0.5 * ((freqs - pf) / 0.017) ** 2)
    y += rng.normal(0.0, 0.8, size=freqs.shape)
    return np.clip(y, 0.2, None)


def _style_clean_axes(ax, show_left=True, show_bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(show_left)
    ax.spines["bottom"].set_visible(show_bottom)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(direction="out", length=3.0, width=0.9, labelsize=8.5, pad=2.5)


def main():
    rng = np.random.default_rng(20260382)
    colors, heat_cmap, rate_cmap = _resolve_colors()

    fig = plt.figure(figsize=(11.2, 7.94), facecolor="#FFFFFF")

    # =========================================================================
    # Panels a & b: 4 stacked rows (raster events + PSD curves + 2D insets)
    # =========================================================================
    row_bottoms = [0.788, 0.598, 0.408, 0.218]
    row_h = 0.150
    ax_a_left, ax_a_w = 0.060, 0.080
    ax_b_left, ax_b_w = 0.205, 0.175

    freqs = np.linspace(0.0, 3.0, 420)
    row_specs = [
        {
            "raster_col": colors["raster_1"],
            "psd_col": colors["psd_1"],
            "peaks": [0.22, 1.78, 2.00],
            "heights": [132.0, 114.0, 88.0],
            "yticks_b": [0, 50, 100],
            "ylim_b": (0, 152),
            "noise": 16.0,
            "bands": [60.0, 145.0, 235.0],
            "show_phi": True,
            "n_peaks_map": 9,
            "sigma_map": 0.095,
        },
        {
            "raster_col": colors["raster_1"],
            "psd_col": colors["psd_1"],
            "peaks": [0.22, 1.78, 2.00],
            "heights": [104.0, 86.0, 112.0],
            "yticks_b": [0, 50, 100],
            "ylim_b": (0, 128),
            "noise": 15.0,
            "bands": [70.0, 150.0, 225.0],
            "show_phi": False,
            "n_peaks_map": 8,
            "sigma_map": 0.105,
        },
        {
            "raster_col": colors["raster_2"],
            "psd_col": colors["psd_2"],
            "peaks": [0.22, 1.00, 1.22],
            "heights": [168.0, 126.0, 102.0],
            "yticks_b": [0, 50, 100, 150],
            "ylim_b": (0, 188),
            "noise": 20.0,
            "bands": [85.0, 195.0],
            "show_phi": False,
            "n_peaks_map": 6,
            "sigma_map": 0.125,
        },
        {
            "raster_col": colors["raster_2"],
            "psd_col": colors["psd_2"],
            "peaks": [0.22, 1.00, 1.22],
            "heights": [88.0, 136.0, 94.0],
            "yticks_b": [0, 50, 100],
            "ylim_b": (0, 152),
            "noise": 22.0,
            "bands": [95.0, 205.0],
            "show_phi": False,
            "n_peaks_map": 6,
            "sigma_map": 0.125,
        },
    ]

    for idx, spec in enumerate(row_specs):
        rb = row_bottoms[idx]

        # Panel a raster subplot
        ax_a = fig.add_axes([ax_a_left, rb, ax_a_w, row_h])
        segs_x, segs_y = _generate_raster_segments(
            rng, n_trials=165, track_len=320.0, density=0.95 if idx < 2 else 0.72, bands=spec["bands"]
        )
        for (x0, x1), yv in zip(segs_x, segs_y):
            ax_a.plot([x0, x1], [yv, yv], color=spec["raster_col"], lw=0.42, solid_capstyle="butt")
        ax_a.set_xlim(0, 320)
        ax_a.set_ylim(-3, 170)
        ax_a.set_yticks([0, 100])
        ax_a.set_xticks([0, 320])
        ax_a.set_ylabel("轮次编号", fontsize=9.0, labelpad=2.0)
        ax_a.tick_params(direction="out", length=2.6, width=0.85, labelsize=8.0, pad=1.8)
        for sp in ax_a.spines.values():
            sp.set_linewidth(0.9)
        if idx == 3:
            ax_a.set_xlabel("位置 (cm)", fontsize=9.0, labelpad=2.0)

        # Panel b PSD subplot
        ax_b = fig.add_axes([ax_b_left, rb, ax_b_w, row_h])
        y_psd = _generate_psd_curve(rng, freqs, spec["peaks"], spec["heights"], noise_scale=spec["noise"])
        for pf in spec["peaks"]:
            ax_b.axvline(pf, color="#1A1A1A", ls="--", lw=1.05, zorder=1)
        ax_b.plot(freqs, y_psd, color=spec["psd_col"], lw=1.35, zorder=3)
        ax_b.set_xlim(0, 3.05)
        ax_b.set_ylim(*spec["ylim_b"])
        ax_b.set_yticks(spec["yticks_b"])
        ax_b.set_xticks([0, 1, 2, 3])
        ax_b.set_ylabel("谱密度", fontsize=9.0, labelpad=2.0)
        _style_clean_axes(ax_b)
        ax_b.tick_params(labelsize=8.0)

        if spec["show_phi"]:
            for pf, lbl in zip(spec["peaks"], [r"$\phi_1^i$", r"$\phi_2^i$", r"$\phi_3^i$"]):
                dx = 0.0 if lbl != r"$\phi_2^i$" else -0.05
                if lbl == r"$\phi_3^i$":
                    dx = 0.05
                ax_b.text(
                    pf + dx,
                    1.04,
                    lbl,
                    transform=ax_b.get_xaxis_transform(),
                    ha="center",
                    va="bottom",
                    fontsize=9.2,
                    color="#111111",
                )

        if idx == 3:
            ax_b.set_xlabel(r"频率 ($\mathrm{m}^{-1}$)", fontsize=9.0, labelpad=2.0)

        # Inset 2D spatial rate map inside Panel b (upper-right)
        ax_in = ax_b.inset_axes([0.755, 0.56, 0.215, 0.37])
        rmap = _make_irregular_rate_map(rng, n_peaks=spec["n_peaks_map"], sigma=spec["sigma_map"])
        ax_in.imshow(rmap, cmap=rate_cmap, origin="lower", aspect="auto", interpolation="bilinear")
        ax_in.set_xticks([])
        ax_in.set_yticks([])
        for sp in ax_in.spines.values():
            sp.set_edgecolor("#444444")
            sp.set_linewidth(0.5)

    # =========================================================================
    # Panel c: Tall PSD Heatmap (123 channels x frequency 0..2.0)
    # =========================================================================
    ax_c_left, ax_c_bottom, ax_c_w, ax_c_h = 0.468, 0.362, 0.128, 0.588
    ax_c = fig.add_axes([ax_c_left, ax_c_bottom, ax_c_w, ax_c_h])

    n_units = 123
    n_fbins = 56
    f_heat = np.linspace(0.0, 2.0, n_fbins)
    mat = rng.uniform(0.01, 0.09, size=(n_units, n_fbins))

    # 4 module boundaries: [0, 23), [23, 45), [45, 82), [82, 123)
    mod_bounds = [0, 23, 45, 82, 123]
    mod_ridges = [
        # (ridge_freq_list, strength_list, width_list)
        ([0.24, 0.47, 0.50], [0.24, 0.36, 0.28], [0.055, 0.035, 0.04]),
        ([0.25, 0.48, 0.65, 1.00], [0.16, 0.34, 0.26, 0.28], [0.05, 0.06, 0.06, 0.04]),
        ([0.51, 0.60, 0.98], [0.36, 0.24, 0.26], [0.075, 0.06, 0.04]),
        ([0.54, 0.85, 0.95, 1.24, 1.62], [0.14, 0.32, 0.26, 0.22, 0.20], [0.06, 0.06, 0.04, 0.05, 0.06]),
    ]

    for m in range(4):
        r0, r1 = mod_bounds[m], mod_bounds[m + 1]
        r_freqs, r_amps, r_wids = mod_ridges[m]
        for row in range(r0, r1):
            jitter = rng.normal(0.0, 0.018)
            row_noise = rng.exponential(0.032, size=n_fbins)
            mat[row] += row_noise
            for rf, ra, rw in zip(r_freqs, r_amps, r_wids):
                amp = ra * rng.uniform(0.35, 1.35)
                center = rf + jitter * rng.uniform(0.5, 1.5)
                mat[row] += amp * np.exp(-0.5 * ((f_heat - center) / rw) ** 2)
            # Slight suppression at very low frequency
            mat[row, :3] *= 0.25
            # Sparse high frequency speckling
            if m == 3 and rng.random() < 0.7:
                mat[row, 40:] += rng.exponential(0.04, size=n_fbins - 40)
            elif m < 2:
                mat[row, 34:] *= 0.45

    mat = np.clip(mat, 0.0, 0.48)
    im_c = ax_c.imshow(
        mat,
        aspect="auto",
        origin="lower",
        extent=[0.0, 2.0, 0.0, n_units],
        cmap=heat_cmap,
        vmin=0.0,
        vmax=0.45,
        interpolation="nearest",
    )

    for b_line in mod_bounds[1:-1]:
        ax_c.axhline(b_line, color="#CCCCCC", ls="--", lw=0.75, alpha=0.85)

    ax_c.set_xlim(0.0, 2.0)
    ax_c.set_ylim(0.0, n_units)
    ax_c.set_xticks([0, 1, 2])
    ax_c.set_yticks([0, 20, 40, 60, 80, 100, 120])
    ax_c.set_xlabel(r"频率 ($\mathrm{m}^{-1}$)", fontsize=9.0, labelpad=2.5)
    ax_c.set_ylabel("通道编号", fontsize=9.0, labelpad=3.0)
    ax_c.tick_params(direction="out", length=2.8, width=0.9, labelsize=8.5, pad=2.0)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.95)

    # Module color strip right next to Panel c
    ax_strip = fig.add_axes([ax_c_left + ax_c_w + 0.006, ax_c_bottom, 0.0085, ax_c_h])
    mod_cols = [colors["mod_0"], colors["mod_1"], colors["mod_2"], colors["mod_3"]]
    for m in range(4):
        y0, y1 = mod_bounds[m], mod_bounds[m + 1]
        gap = 0.7 if m > 0 else 0.0
        rect = mpatches.Rectangle((0.0, y0 + gap), 1.0, (y1 - y0) - gap - 0.5, facecolor=mod_cols[m], edgecolor="none")
        ax_strip.add_patch(rect)
    ax_strip.set_xlim(0, 1)
    ax_strip.set_ylim(0, n_units)
    ax_strip.axis("off")

    # Colorbar for Panel c (upper-right next to top module)
    ax_cb = fig.add_axes([0.618, 0.848, 0.010, 0.095])
    cb = fig.colorbar(im_c, cax=ax_cb)
    cb.set_ticks([0.0, 0.2, 0.4])
    cb.set_ticklabels(["0", "0.2", "0.4"])
    cb.ax.tick_params(labelsize=8.0, length=2.2, pad=2.0)
    cb.set_label("谱密度", fontsize=8.8, labelpad=4.0)
    cb.outline.set_linewidth(0.75)

    # 4 small periodic hexagonal pattern insets aligned with the 4 modules
    inset_freqs = [1.55, 2.25, 3.15, 4.40]
    inset_centers = [0.415, 0.525, 0.665, 0.790]
    inset_w = 0.041
    inset_h = inset_w * (11.2 / 7.94)  # square in physical inches
    for m in range(4):
        yc = inset_centers[m]
        ax_m = fig.add_axes([0.618, yc - inset_h / 2.0, inset_w, inset_h])
        pat = _make_hex_grid_map(size=60, k=inset_freqs[m], angle_deg=8.0 + m * 6.0)
        ax_m.imshow(pat, cmap=rate_cmap, origin="lower", interpolation="bilinear")
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_edgecolor("#444444")
            sp.set_linewidth(0.55)

    # =========================================================================
    # Panel d: Scale ratio histogram below Panel c
    # =========================================================================
    ax_d = fig.add_axes([0.468, 0.218, 0.178, 0.078])
    bin_edges = np.array([1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0])
    counts = np.array([4, 18, 27, 3, 23, 12, 0, 0, 0, 11])
    centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    ax_d.bar(
        centers,
        counts,
        width=0.19,
        color=colors["hist"],
        edgecolor="#FFFFFF",
        linewidth=0.6,
        zorder=2,
    )
    for xv in [np.sqrt(2.0), 2.0, 2.0 * np.sqrt(2.0)]:
        ax_d.axvline(xv, color="#111111", ls="--", lw=1.15, zorder=3)
    ax_d.set_xlim(0.92, 3.08)
    ax_d.set_ylim(0, 34)
    ax_d.set_xticks([1.0, 1.5, 2.0, 2.5, 3.0])
    ax_d.set_yticks([0, 25])
    ax_d.set_xlabel("尺度比", fontsize=9.0, labelpad=2.0)
    ax_d.set_ylabel("频数", fontsize=9.0, labelpad=3.0)
    _style_clean_axes(ax_d)
    ax_d.tick_params(labelsize=8.2)

    # =========================================================================
    # Panel e: Rhombic lattice diagram with two highlighted nodes & projections
    # =========================================================================
    ax_e = fig.add_axes([0.688, 0.692, 0.296, 0.286])
    ax_e.set_aspect("equal")
    ax_e.axis("off")

    n_cols, n_rows = 8, 8
    dx = 0.88
    vx, vy = 0.44, 0.74
    radius = 0.30

    def lattice_pt(c, r):
        return np.array([c * dx + r * vx, r * vy])

    hi_i = (2, 5)  # upper-left highlighted node
    hi_j = (5, 2)  # lower-right highlighted node

    # Draw projection lines FIRST (behind circles)
    for (ci, ri), tag in [(hi_i, "i"), (hi_j, "j")]:
        p = lattice_pt(ci, ri)
        # phi_1: straight downward
        p1_end = np.array([p[0], -0.68])
        ax_e.plot([p[0], p1_end[0]], [p[1], p1_end[1]], color=colors["node"], ls="--", lw=1.25, zorder=1)
        ax_e.text(p1_end[0], p1_end[1] - 0.14, rf"$\phi_1^{tag}$", ha="center", va="top", fontsize=9.8)

        # phi_2: up-left (-30 deg from horizontal -> (-cos30, sin30))
        d2 = np.array([-0.866, 0.50])
        L2 = 2.65 if tag == "i" else 4.95
        p2_end = p + d2 * L2
        ax_e.plot([p[0], p2_end[0]], [p[1], p2_end[1]], color=colors["node"], ls="--", lw=1.25, zorder=1)
        ax_e.text(p2_end[0] - 0.08, p2_end[1] + 0.06, rf"$\phi_2^{tag}$", ha="right", va="bottom", fontsize=9.8)

        # phi_3: up-right (+30 deg from horizontal -> (cos30, sin30))
        d3 = np.array([0.866, 0.50])
        L3 = 3.65 if tag == "i" else 4.95
        p3_end = p + d3 * L3
        ax_e.plot([p[0], p3_end[0]], [p[1], p3_end[1]], color=colors["node"], ls="--", lw=1.25, zorder=1)
        ax_e.text(p3_end[0] + 0.08, p3_end[1] + 0.05, rf"$\phi_3^{tag}$", ha="left", va="bottom", fontsize=9.8)

    # Draw lattice circles
    for r in range(n_rows):
        for c in range(n_cols):
            pt = lattice_pt(c, r)
            is_hi = (c, r) in (hi_i, hi_j)
            fc = colors["node"] if is_hi else "#FFFFFF"
            ec = "#111111"
            lw = 1.0 if is_hi else 0.72
            circ = mpatches.Circle((pt[0], pt[1]), radius=radius, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3)
            ax_e.add_patch(circ)

    ax_e.set_xlim(-0.85, 10.75)
    ax_e.set_ylim(-1.25, 6.72)

    # =========================================================================
    # Panel g: Revolutions / Phase trajectory plot with rhombus inset
    # =========================================================================
    ax_g = fig.add_axes([0.742, 0.468, 0.238, 0.194])

    t = np.linspace(0.0, 1.0, 220)
    # Smooth piecewise-like trajectory matching reference (slow rise, sharp bump around x=200-250, flat finish)
    x1 = np.concatenate(
        [
            np.linspace(0, 185, 75),
            np.linspace(185, 255, 55),
            np.linspace(255, 488, 90),
        ]
    )
    y1 = np.concatenate(
        [
            np.linspace(0, 102, 75) + 4.5 * np.sin(np.linspace(0, 2.5 * np.pi, 75)),
            102 + 150 * (1.0 / (1.0 + np.exp(-np.linspace(-3.8, 3.8, 55)))),
            np.linspace(252, 298, 90) + 5.0 * np.sin(np.linspace(0, 1.8 * np.pi, 90)),
        ]
    )
    y1 += rng.normal(0.0, 1.3, size=x1.shape)
    y1[0] = 0.0
    x1 = np.clip(x1, 0, 500)

    x2 = x1 + 6.0 * np.sin(np.linspace(0, 3.0 * np.pi, len(x1))) + rng.normal(0.0, 1.1, size=x1.shape)
    y2 = y1 - 8.5 + 3.0 * np.cos(np.linspace(0, 4.0 * np.pi, len(x1))) + rng.normal(0.0, 1.1, size=x1.shape)
    x2[0], y2[0] = 0.0, 0.0
    x2[-1], y2[-1] = 496.0, 286.0

    # Target trajectory (straight black line with arrow)
    ax_g.annotate(
        "",
        xy=(492, 206),
        xytext=(0, 0),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.35, mutation_scale=11),
        zorder=2,
    )
    ax_g.plot(x1, y1, color=colors["traj_1"], lw=1.75, label="模块 1", zorder=4)
    ax_g.plot(x2, y2, color=colors["traj_2"], lw=1.75, label="模块 2", zorder=3)
    # Arrowheads at ends of trajectories
    ax_g.annotate(
        "",
        xy=(x1[-1] + 10, y1[-1] + 3),
        xytext=(x1[-4], y1[-4]),
        arrowprops=dict(arrowstyle="-|>", color=colors["traj_1"], lw=1.5, mutation_scale=10),
        zorder=4,
    )
    ax_g.annotate(
        "",
        xy=(x2[-1] + 10, y2[-1] + 2),
        xytext=(x2[-4], y2[-4]),
        arrowprops=dict(arrowstyle="-|>", color=colors["traj_2"], lw=1.5, mutation_scale=10),
        zorder=3,
    )
    ax_g.scatter([0], [0], s=14, color="#111111", zorder=5)

    # Rhombus inset inside Panel g (left middle)
    rx, ry = 42.0, 118.0
    rw, rh, rskew = 72.0, 76.0, 34.0
    rhomb = Polygon(
        [(rx, ry), (rx + rw, ry), (rx + rw + rskew, ry + rh), (rx + rskew, ry + rh)],
        closed=True,
        facecolor="none",
        edgecolor="#222222",
        lw=0.85,
        zorder=4,
    )
    ax_g.add_patch(rhomb)
    dot_x, dot_y = rx + rw * 0.52 + rskew * 0.5, ry + rh * 0.52
    ax_g.plot([dot_x, dot_x], [ry, dot_y], color="#B22222", ls="--", lw=0.75, zorder=4)
    ax_g.plot([rx + rskew * 0.52, dot_x], [dot_y, dot_y], color="#B22222", ls="--", lw=0.75, zorder=4)
    ax_g.scatter([dot_x], [dot_y], s=12, color="#B22222", zorder=5)
    ax_g.text(dot_x, ry - 9, r"$\theta_1$", ha="center", va="top", fontsize=8.3)
    ax_g.text(rx + rskew * 0.35 - 5, dot_y, r"$\theta_2$", ha="right", va="center", fontsize=8.3)

    ax_g.text(365, 224, "波峰轨迹", ha="center", va="center", fontsize=8.3, color="#111111")
    ax_g.text(432, 134, "目标轨迹", ha="center", va="center", fontsize=8.3, color="#111111")

    ax_g.set_xlim(-18, 520)
    ax_g.set_ylim(-12, 326)
    ax_g.set_xticks([0, 100, 200, 300, 400, 500])
    ax_g.set_yticks([100, 200, 300])
    ax_g.set_xlabel(r"$\theta_1$ 圈数", fontsize=9.0, labelpad=2.0)
    ax_g.set_ylabel(r"$\theta_2$ 圈数", fontsize=9.0, labelpad=2.5)
    ax_g.legend(loc="upper left", frameon=False, fontsize=8.2, handlelength=1.4, borderaxespad=0.25, labelspacing=0.25)
    _style_clean_axes(ax_g)
    ax_g.tick_params(labelsize=8.2)

    # =========================================================================
    # Panel h: |Delta theta|^2 vs Distance
    # =========================================================================
    ax_h = fig.add_axes([0.742, 0.218, 0.084, 0.150])
    dist_h = np.array([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], dtype=float)
    val_h = np.array([22.0, 36.5, 44.5, 52.0, 60.5, 71.0, 79.5, 86.0, 92.5, 98.5])
    err_h = np.array([2.5, 3.0, 3.2, 3.6, 3.8, 4.4, 4.8, 5.2, 5.5, 5.8])

    slope, intercept = np.polyfit(dist_h, val_h, 1)
    xfit = np.linspace(0, 104, 50)
    ax_h.plot(xfit, slope * xfit + intercept, color="#222222", ls=":", lw=1.05, zorder=1)
    ax_h.errorbar(
        dist_h,
        val_h,
        yerr=err_h,
        fmt="o",
        color="#111111",
        ecolor="#111111",
        markersize=3.2,
        elinewidth=0.9,
        capsize=1.6,
        zorder=3,
    )
    ax_h.set_xlim(-4, 108)
    ax_h.set_ylim(10, 114)
    ax_h.set_xticks([0, 50, 100])
    ax_h.set_yticks([20, 40, 60, 80, 100])
    ax_h.set_xlabel("距离 (m)", fontsize=9.0, labelpad=2.0)
    ax_h.set_ylabel(r"$|\Delta\theta|^2$ ($\mathrm{deg}^2$/m)", fontsize=8.8, labelpad=2.0)
    _style_clean_axes(ax_h)
    ax_h.tick_params(labelsize=8.0)

    # =========================================================================
    # Panel i: Scale drift (%) vs Distance
    # =========================================================================
    ax_i = fig.add_axes([0.896, 0.218, 0.084, 0.150])
    dist_i = np.array([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], dtype=float)
    val_i = np.array([0.48, 1.18, 1.85, 2.32, 2.68, 2.95, 3.22, 3.40, 3.55, 3.68])
    err_i = np.array([0.15, 0.18, 0.21, 0.24, 0.27, 0.30, 0.31, 0.33, 0.34, 0.36])

    ax_i.errorbar(
        dist_i,
        val_i,
        yerr=err_i,
        fmt="o",
        color="#111111",
        ecolor="#111111",
        markersize=3.2,
        elinewidth=0.9,
        capsize=1.6,
        zorder=3,
    )
    ax_i.set_xlim(0, 108)
    ax_i.set_ylim(-0.2, 10.6)
    ax_i.set_xticks([25, 50, 75, 100])
    ax_i.set_yticks([0, 2, 4, 6, 8, 10])
    ax_i.set_xlabel("距离 (m)", fontsize=9.0, labelpad=2.0)
    ax_i.set_ylabel("尺度漂移 (%)", fontsize=8.8, labelpad=2.5)
    _style_clean_axes(ax_i)
    ax_i.tick_params(labelsize=8.0)

    # =========================================================================
    # Panel f: Bottom strip of 33 tilted parallelogram torus activity maps
    # =========================================================================
    ax_f = fig.add_axes([0.024, 0.038, 0.960, 0.112])
    ax_f.axis("off")

    n_tiles = 33
    grid_n = 10
    tile_w = 0.91
    tile_h = 0.96
    tile_skew = 0.22
    stride = 1.0

    norm_f = Normalize(vmin=0.0, vmax=1.0)
    yy, xx = np.mgrid[0:grid_n, 0:grid_n]
    ux = (xx + 0.5) / grid_n
    uy = (yy + 0.5) / grid_n

    for k in range(n_tiles):
        # Organic periodic torus drift of activity bump across frames
        cx = (0.15 + k * 0.19 + 0.11 * np.sin(k * 0.55)) % 1.0
        cy = (0.50 + 0.34 * np.sin(k * 0.42 + 0.3) + 0.12 * np.cos(k * 0.85)) % 1.0

        dx_t = np.minimum(np.abs(ux - cx), 1.0 - np.abs(ux - cx))
        dy_t = np.minimum(np.abs(uy - cy), 1.0 - np.abs(uy - cy))
        sx = rng.uniform(0.18, 0.24)
        sy = rng.uniform(0.20, 0.28)
        bump = np.exp(-((dx_t**2) / (2 * sx**2) + (dy_t**2) / (2 * sy**2)))

        # Subtle secondary spot + structured low-level background
        c2x, c2y = (cx + rng.uniform(0.35, 0.65)) % 1.0, (cy + rng.uniform(0.30, 0.70)) % 1.0
        d2x = np.minimum(np.abs(ux - c2x), 1.0 - np.abs(ux - c2x))
        d2y = np.minimum(np.abs(uy - c2y), 1.0 - np.abs(uy - c2y))
        halo = 0.28 * np.exp(-((d2x**2) / (2 * 0.22**2) + (d2y**2) / (2 * 0.24**2)))
        noise_t = rng.uniform(0.02, 0.18, size=(grid_n, grid_n))
        tile = 0.86 * bump + halo + noise_t
        tile = np.clip(tile, 0.03, 1.0)

        x_off = k * stride
        gi, gj = np.mgrid[0 : grid_n + 1, 0 : grid_n + 1]
        fx = gj / grid_n
        fy = gi / grid_n
        px = x_off + fx * tile_w + fy * tile_skew
        py = fy * tile_h
        ax_f.pcolormesh(px, py, tile, cmap=heat_cmap, norm=norm_f, shading="flat", edgecolors="none")

    # Small dashed indicator lines and labels on leftmost tile
    ax_f.plot([-0.26, 0.45], [0.48, 0.48], color="#111111", ls=":", lw=0.95)
    ax_f.text(-0.32, 0.48, r"$\theta_2$", ha="right", va="center", fontsize=8.8)
    ax_f.plot([0.52, 0.52], [-0.22, 0.48], color="#111111", ls=":", lw=0.95)
    ax_f.text(0.52, -0.30, r"$\theta_1$", ha="center", va="top", fontsize=8.8)

    ax_f.set_xlim(-0.82, n_tiles * stride + 0.16)
    ax_f.set_ylim(-0.56, 1.04)

    # =========================================================================
    # Panel letters (bold lowercase, Nature style)
    # =========================================================================
    panel_labels = [
        ("a", 0.014, 0.962),
        ("b", 0.158, 0.962),
        ("c", 0.415, 0.962),
        ("d", 0.415, 0.305),
        ("e", 0.688, 0.962),
        ("f", 0.014, 0.148),
        ("g", 0.688, 0.666),
        ("h", 0.688, 0.378),
        ("i", 0.842, 0.378),
    ]
    for txt, lx, ly in panel_labels:
        fig.text(lx, ly, txt, fontsize=13.0, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
