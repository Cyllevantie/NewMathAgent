# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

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


def _blend_with_white(hex_color, white_frac=0.52):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple((1.0 - white_frac) * rgb + white_frac * 1.0)


def _get_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E8B57", "#D95F02", "#7570B3", "#E7298A"]
        c_neg = pal[0]
        c_pos = pal[1]
        c_scat1 = pal[0]
        c_scat2 = pal[1]
        c_wall_lo = pal[2]
        c_wall_hi = _blend_with_white(pal[3], 0.65)
        cmap_a = plt.get_cmap(env_cmap) if env_cmap else mcolors.LinearSegmentedColormap.from_list(
            "recol_div", [c_neg, "#F4F4F6", c_pos], N=256
        )
        cmap_b_bg = mcolors.LinearSegmentedColormap.from_list(
            "recol_bg",
            [_blend_with_white(c_neg, 0.50), "#EFEFF2", _blend_with_white(c_pos, 0.50)],
            N=256,
        )
        cmap_w = plt.get_cmap(env_cmap) if env_cmap else mcolors.LinearSegmentedColormap.from_list(
            "recol_w", [c_wall_lo, _blend_with_white(c_wall_lo, 0.35), c_wall_hi], N=256
        )
        c_fit = pal[2]
    elif env_cmap:
        cmap_env = plt.get_cmap(env_cmap)
        cmap_a = cmap_env
        cmap_b_bg = mcolors.LinearSegmentedColormap.from_list(
            "env_bg",
            [_blend_with_white(cmap_env(0.15), 0.45), "#F0F0F2", _blend_with_white(cmap_env(0.85), 0.45)],
            N=256,
        )
        cmap_w = cmap_env
        c_scat1 = mcolors.to_hex(cmap_env(0.20))
        c_scat2 = mcolors.to_hex(cmap_env(0.80))
        c_fit = mcolors.to_hex(cmap_env(0.10))
    else:
        # Exact reference colors from Nature Materials Fig. 2
        cmap_a = mcolors.LinearSegmentedColormap.from_list(
            "phase_div",
            [
                (0.00, "#354A9E"),
                (0.25, "#425BA5"),
                (0.45, "#5469B0"),
                (0.49, "#DFE3EF"),
                (0.50, "#F5F5F7"),
                (0.51, "#F3DFE1"),
                (0.55, "#E33744"),
                (0.75, "#DF2937"),
                (1.00, "#C91F2E"),
            ],
            N=256,
        )
        cmap_b_bg = mcolors.LinearSegmentedColormap.from_list(
            "phase_bg",
            [
                (0.00, "#A7ADD3"),
                (0.46, "#B2B7D7"),
                (0.50, "#ECECEF"),
                (0.54, "#F5B3A5"),
                (1.00, "#F1A999"),
            ],
            N=256,
        )
        cmap_w = mcolors.LinearSegmentedColormap.from_list(
            "width_yg",
            [
                (0.00, "#0A4A24"),
                (0.22, "#197238"),
                (0.48, "#4DA356"),
                (0.74, "#ACD383"),
                (0.90, "#DFEAAA"),
                (1.00, "#F5F6CB"),
            ],
            N=256,
        )
        c_scat1 = "#6692CB"
        c_scat2 = "#F19953"
        c_fit = "#1A1A1A"

    return cmap_a, cmap_b_bg, cmap_w, c_scat1, c_scat2, c_fit


def _generate_phase_field(n=480, seed=42):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[-1.0:1.0:n * 1j, -1.0:1.0:n * 1j]
    rr = np.sqrt(xx ** 2 + yy ** 2)
    mask = rr <= 0.992

    # Spinodal-like labyrinthine two-phase field via smooth band-pass filtered noise
    raw = rng.standard_normal((n, n))
    band = gaussian_filter(raw, sigma=11.5, mode="reflect") - 0.86 * gaussian_filter(
        raw, sigma=29.0, mode="reflect"
    )
    band = (band - band[mask].mean()) / band[mask].std()

    # Smooth sub-pixel domain warping (no jagged integer snapping)
    wx = gaussian_filter(rng.standard_normal((n, n)), sigma=24.0, mode="reflect")
    wy = gaussian_filter(rng.standard_normal((n, n)), sigma=24.0, mode="reflect")
    wx = 14.0 * wx / (wx.std() + 1e-12)
    wy = 14.0 * wy / (wy.std() + 1e-12)
    gy, gx = np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float), indexing="ij")
    field = map_coordinates(band, [gy + wy, gx + wx], order=3, mode="reflect")
    field = gaussian_filter(field, sigma=2.2, mode="reflect")
    field = (field - field[mask].mean()) / field[mask].std()

    # Slight bias so red domains occupy ~53% area like the reference
    field = field + 0.08

    # Gentle organic mottled interior amplitude modulation (soft, not harsh dark blotches)
    mottle_coarse = gaussian_filter(rng.standard_normal((n, n)), sigma=5.5, mode="reflect")
    mottle_coarse /= mottle_coarse.std() + 1e-12
    mottle_fine = gaussian_filter(rng.standard_normal((n, n)), sigma=2.2, mode="reflect")
    mottle_fine /= mottle_fine.std() + 1e-12
    interior_mod = 1.0 + 0.075 * mottle_coarse + 0.045 * mottle_fine

    # Smooth flat-ish domain plateaus with sharp white contour at zero crossing
    phi = np.tanh(field * 5.2) * 58.0 * interior_mod
    phi = np.clip(phi, -80.0, 80.0)

    # Correlated boundary width field w (nm), correlation length ~42 nm (~0.038 in [-1, 1])
    w_raw = gaussian_filter(rng.standard_normal((n, n)), sigma=5.2, mode="reflect")
    w_raw = (w_raw - w_raw[mask].mean()) / w_raw[mask].std()
    w_fine = rng.standard_normal((n, n)) * 0.40
    w_field = np.clip(14.6 + 2.50 * w_raw + 0.85 * w_fine, 7.8, 22.0)

    # Extract domain wall scatter points using zero-level contour paths
    fig_tmp = plt.figure(figsize=(1, 1))
    ax_tmp = fig_tmp.add_axes([0, 0, 1, 1])
    cs = ax_tmp.contour(xx, yy, field, levels=[0.0])
    pts_x, pts_y = [], []
    for seg in cs.allsegs[0]:
        if len(seg) < 6:
            continue
        diffs = np.diff(seg, axis=0)
        ds = np.hypot(diffs[:, 0], diffs[:, 1])
        s = np.concatenate([[0.0], np.cumsum(ds)])
        total = s[-1]
        if total < 0.03:
            continue
        step = 0.029
        s_new = np.arange(0.0, total, step)
        if len(s_new) == 0:
            continue
        xn = np.interp(s_new, s, seg[:, 0])
        yn = np.interp(s_new, s, seg[:, 1])
        keep = np.hypot(xn, yn) <= 0.975
        pts_x.append(xn[keep])
        pts_y.append(yn[keep])
    plt.close(fig_tmp)

    bx = np.concatenate(pts_x)
    by = np.concatenate(pts_y)
    ix_b = np.clip(np.round((bx + 1.0) * 0.5 * (n - 1)).astype(int), 0, n - 1)
    iy_b = np.clip(np.round((by + 1.0) * 0.5 * (n - 1)).astype(int), 0, n - 1)
    bw = np.clip(w_field[iy_b, ix_b] + rng.normal(0.0, 0.90, size=bx.shape), 7.8, 22.0)

    phi_masked = np.where(mask, phi, np.nan)
    field_masked = np.where(mask, field, np.nan)
    return xx, yy, phi_masked, field_masked, mask, bx, by, bw


def _generate_scatter_data(seed=123):
    rng = np.random.default_rng(seed)

    # Underlying true width distribution (slightly right-skewed around 14.5 nm)
    n1 = 2300
    w_true1 = 8.0 + rng.gamma(shape=7.5, scale=0.92, size=n1)
    tail1 = rng.choice(n1, size=140, replace=False)
    w_true1[tail1] += rng.uniform(1.8, 6.2, size=140)
    sigma1 = 1.5
    e1_a = rng.normal(0.0, sigma1, size=n1)
    e1_b = rng.normal(0.0, sigma1, size=n1)
    # Subtle broader scatter for a small outlier subset matching faint blue dots in ref
    out1 = rng.choice(n1, size=120, replace=False)
    e1_a[out1] *= 1.9
    e1_b[out1] *= 1.9
    w1_a = w_true1 + e1_a
    w1_b = w_true1 + e1_b
    dw1 = (w1_b - w1_a) / np.sqrt(2.0)

    n2 = 1950
    w_true2 = 8.8 + rng.gamma(shape=8.6, scale=0.74, size=n2)
    tail2 = rng.choice(n2, size=70, replace=False)
    w_true2[tail2] += rng.uniform(2.5, 6.8, size=70)
    sigma2 = 0.8
    e2_a = rng.normal(0.0, sigma2, size=n2)
    e2_b = rng.normal(0.0, sigma2, size=n2)
    w2_a = w_true2 + e2_a
    w2_b = w_true2 + e2_b
    dw2 = (w2_b - w2_a) / np.sqrt(2.0)

    m1 = (w1_a > 7.5) & (w1_a < 26.8) & (w1_b > 7.5) & (w1_b < 26.8)
    m2 = (w2_a > 7.5) & (w2_a < 26.8) & (w2_b > 7.5) & (w2_b < 26.8)
    return (w1_a[m1], w1_b[m1], dw1[m1]), (w2_a[m2], w2_b[m2], dw2[m2])


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_a, cmap_b_bg, cmap_w, c_scat1, c_scat2, c_fit = _get_colors()
    xx, yy, phi, field_masked, mask, bx, by, bw = _generate_phase_field(n=480, seed=42)
    (w1_a, w1_b, dw1), (w2_a, w2_b, dw2) = _generate_scatter_data(seed=123)

    # Target aspect ratio of reference: 1748 / 1411 = 1.2388
    fig_w, fig_h = 10.5, 10.5 / 1.2388
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas corner dots to lock exact aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.999, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.999, 0.001, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    # Ensure exact circular axes proportions: width_frac * fig_w == height_frac * fig_h
    circ_w = 0.398
    circ_h = circ_w * (fig_w / fig_h)

    # -------------------- Panel a --------------------
    ax_a = fig.add_axes([0.036, 0.502, circ_w, circ_h])
    ax_a.set_facecolor("#FFFFFF")
    im_a = ax_a.imshow(
        phi,
        origin="lower",
        extent=[-1.0, 1.0, -1.0, 1.0],
        cmap=cmap_a,
        vmin=-80.0,
        vmax=80.0,
        interpolation="bilinear",
    )
    # Crisp thin white zero-contour separating domains
    ax_a.contour(xx, yy, field_masked, levels=[0.0], colors="#F4F4F7", linewidths=1.35, zorder=3)
    # Soft circular border anti-aliasing ring
    theta = np.linspace(0, 2 * np.pi, 360)
    ax_a.plot(0.993 * np.cos(theta), 0.993 * np.sin(theta), color="#FFFFFF", lw=1.6, zorder=4)
    ax_a.set_xlim(-1.01, 1.01)
    ax_a.set_ylim(-1.01, 1.01)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    # Colorbar for panel a
    cax_a = fig.add_axes([0.442, 0.580, 0.0115, 0.328])
    cbar_a = fig.colorbar(im_a, cax=cax_a)
    cbar_a.set_ticks([-80, 0, 80])
    cbar_a.ax.tick_params(labelsize=9.5, length=2.5, width=0.7, pad=3, color="#333333")
    cbar_a.outline.set_linewidth(0.7)
    cbar_a.outline.set_edgecolor("#333333")
    cbar_a.set_label(r"$\phi_{\mathrm{L}} - \phi_{\mathrm{R}}$ (mrad)", fontsize=11.0, rotation=270, labelpad=14)

    # Scale bar below bottom-right of panel a
    ax_sb = fig.add_axes([0.336, 0.502, 0.095, 0.055])
    ax_sb.set_xlim(0, 1)
    ax_sb.set_ylim(0, 1)
    ax_sb.axis("off")
    ax_sb.plot([0.04, 0.96], [0.70, 0.70], color="#1A1A1A", lw=3.6, solid_capstyle="butt")
    ax_sb.text(0.50, 0.24, "500 nm", ha="center", va="center", fontsize=10.0, color="#1A1A1A")

    # -------------------- Panel b --------------------
    ax_b = fig.add_axes([0.520, 0.502, circ_w, circ_h])
    ax_b.set_facecolor("#FFFFFF")
    ax_b.imshow(
        phi,
        origin="lower",
        extent=[-1.0, 1.0, -1.0, 1.0],
        cmap=cmap_b_bg,
        vmin=-80.0,
        vmax=80.0,
        interpolation="bilinear",
    )
    sc_b = ax_b.scatter(
        bx,
        by,
        c=bw,
        cmap=cmap_w,
        vmin=7.8,
        vmax=22.0,
        s=7.2,
        alpha=0.92,
        edgecolors="none",
        linewidths=0,
        zorder=3,
    )
    ax_b.plot(0.993 * np.cos(theta), 0.993 * np.sin(theta), color="#FFFFFF", lw=1.6, zorder=4)
    ax_b.set_xlim(-1.01, 1.01)
    ax_b.set_ylim(-1.01, 1.01)
    ax_b.set_aspect("equal")
    ax_b.axis("off")

    # Colorbar for panel b
    cax_b = fig.add_axes([0.927, 0.580, 0.0115, 0.328])
    cbar_b = fig.colorbar(sc_b, cax=cax_b)
    cbar_b.set_ticks([10, 15, 20])
    cbar_b.ax.tick_params(labelsize=9.5, length=2.5, width=0.7, pad=3, color="#333333")
    cbar_b.outline.set_linewidth(0.7)
    cbar_b.outline.set_edgecolor("#333333")
    cbar_b.set_label(r"$w$ (nm)", fontsize=11.0, rotation=270, labelpad=14)

    # -------------------- Panel c --------------------
    ax_c = fig.add_axes([0.058, 0.068, 0.365, 0.412])
    ax_c.scatter(
        w1_a, w1_b, s=16, color=c_scat1, alpha=0.22, edgecolors="none", rasterized=True, zorder=2
    )
    ax_c.scatter(
        w2_a, w2_b, s=16, color=c_scat2, alpha=0.19, edgecolors="none", rasterized=True, zorder=3
    )

    ax_c.set_xlim(7.0, 27.0)
    ax_c.set_ylim(7.0, 27.0)
    ax_c.set_xticks([10, 15, 20, 25])
    ax_c.set_yticks([10, 15, 20, 25])
    ax_c.tick_params(axis="both", labelsize=9.5, length=3.5, width=0.75, color="#333333", pad=4)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#333333")
    ax_c.set_xlabel(r"$w^{(1)}$ (nm)", fontsize=10.8, labelpad=5)
    ax_c.set_ylabel(r"$w^{(2)}$ (nm)", fontsize=10.8, labelpad=5)

    # Opposing arrows illustrating sigma_delta_w perpendicular to the diagonal
    ax_c.annotate(
        "",
        xy=(10.50, 11.20),
        xytext=(9.30, 12.40),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.15, mutation_scale=11),
        zorder=5,
    )
    ax_c.annotate(
        "",
        xy=(11.90, 9.80),
        xytext=(13.10, 8.60),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.15, mutation_scale=11),
        zorder=5,
    )
    ax_c.text(13.20, 8.45, r"$\sigma_{\delta w}$", fontsize=10.2, ha="left", va="top", color="#111111")

    # Legend at lower-right of scatter plot
    leg_c_handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.4, markerfacecolor=c_scat1,
               markeredgecolor="none", alpha=0.45, label=r"19 分钟, $\sigma_{\delta w} = 1.5$ nm"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.4, markerfacecolor=c_scat2,
               markeredgecolor="none", alpha=0.50, label=r"95 分钟, $\sigma_{\delta w} = 0.8$ nm"),
    ]
    ax_c.legend(
        handles=leg_c_handles,
        loc="lower right",
        bbox_to_anchor=(0.99, 0.015),
        frameon=False,
        fontsize=9.6,
        handletextpad=0.35,
        labelspacing=0.45,
    )

    # Inset histogram of delta w inside top-left of panel c
    ax_in = ax_c.inset_axes([0.130, 0.590, 0.220, 0.390])
    bins_dw = np.linspace(-8.2, 8.2, 34)
    ax_in.hist(dw1, bins=bins_dw, color=c_scat1, alpha=0.72, edgecolor="none", zorder=2)
    ax_in.hist(dw2, bins=bins_dw, color=c_scat2, alpha=0.72, edgecolor="none", zorder=3)
    ax_in.set_xlim(-8.5, 8.5)
    ax_in.set_xticks([-5, 0, 5])
    ax_in.set_yticks([])
    ax_in.tick_params(axis="x", labelsize=8.0, length=2.5, width=0.65, color="#333333", pad=2)
    for sp in ax_in.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#333333")
    ax_in.set_xlabel(r"$\delta w$ (nm)", fontsize=9.2, labelpad=2)
    ax_in.set_ylabel("频数", fontsize=9.2, labelpad=3)

    # Right marginal histogram
    ax_h = fig.add_axes([0.428, 0.068, 0.114, 0.412])
    bins_w = np.linspace(7.0, 27.0, 24)
    ax_h.hist(w1_b, bins=bins_w, orientation="horizontal", color=c_scat1, alpha=0.72, edgecolor="none", label="19 分钟")
    ax_h.hist(w2_b, bins=bins_w, orientation="horizontal", color=c_scat2, alpha=0.68, edgecolor="none", label="95 分钟")
    ax_h.set_ylim(7.0, 27.0)
    ax_h.set_xticks([0])
    ax_h.set_yticks([])
    ax_h.set_xlim(left=0)
    ax_h.tick_params(axis="x", labelsize=9.5, length=3.0, width=0.75, color="#333333", pad=4)
    for sp in ax_h.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#333333")
    ax_h.set_xlabel("频数", fontsize=10.8, labelpad=5)
    ax_h.legend(
        loc="upper left",
        bbox_to_anchor=(0.06, 0.985),
        frameon=False,
        fontsize=9.8,
        handlelength=0.9,
        handleheight=0.9,
        handletextpad=0.45,
        labelspacing=0.45,
    )

    # -------------------- Panel d --------------------
    ax_d = fig.add_axes([0.664, 0.068, 0.324, 0.412])
    r_data = np.array([0.0, 17.5, 32.5, 47.5, 62.5, 77.5, 92.5, 108.0, 123.0, 138.0, 153.0])
    c_data = np.array([1.00, 0.66, 0.38, 0.405, 0.25, 0.09, 0.035, 0.008, -0.012, 0.020, -0.006])
    r_fit = np.linspace(0.0, 160.0, 300)
    c_fit_y = np.exp(-r_fit / 41.5)

    ax_d.plot(r_fit, c_fit_y, color=c_fit, linestyle=(0, (4.2, 3.8)), linewidth=1.15, zorder=2)
    ax_d.scatter(
        r_data,
        c_data,
        s=30,
        facecolors="#FFFFFF",
        edgecolors=c_fit,
        linewidths=1.2,
        zorder=3,
        clip_on=False,
    )

    ax_d.set_xlim(0.0, 160.0)
    ax_d.set_ylim(-0.10, 1.00)
    ax_d.set_xticks([0, 50, 100, 150])
    ax_d.set_yticks([0.0, 0.5, 1.0])
    ax_d.set_yticklabels(["0", "0.5", "1.0"])
    ax_d.tick_params(axis="both", labelsize=9.5, length=3.5, width=0.75, color="#333333", pad=4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.75)
    ax_d.spines["bottom"].set_linewidth(0.75)
    ax_d.spines["left"].set_color("#333333")
    ax_d.spines["bottom"].set_color("#333333")
    ax_d.set_xlabel(r"$|\mathbf{r}_i - \mathbf{r}_j|$ (nm)", fontsize=10.8, labelpad=5)
    # Render two y-label lines separately to avoid CJK + mathtext rotation overlap
    ax_d.text(
        -0.195, 0.50,
        r"$\langle(w(\mathbf{r}_i)-\bar{w})(w(\mathbf{r}_j)-\bar{w})\rangle$",
        transform=ax_d.transAxes,
        rotation=90,
        ha="center",
        va="center",
        fontsize=10.2,
        color="#111111",
    )
    ax_d.text(
        -0.128, 0.50,
        "(归一化)",
        transform=ax_d.transAxes,
        rotation=90,
        ha="center",
        va="center",
        fontsize=9.8,
        color="#111111",
    )

    # -------------------- Panel Labels --------------------
    fig.text(0.008, 0.985, "a", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.503, 0.985, "b", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.492, "c", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.576, 0.492, "d", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
