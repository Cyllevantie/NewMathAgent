# -*- coding: utf-8 -*-
"""1:1 replicated figure script for d00468:
二维异步相关光谱与边缘谱图 (localized Chinese & domain-desensitized).
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_blend(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _draw_gradient_arrow(ax, x0, y0, x1, y1, color_dark, color_light="#F2F6FA",
                         lw=4.2, head_len=0.055, head_half_w=0.022,
                         transform=None, zorder=5):
    """Draw a smooth fading gradient shaft with a crisp triangular arrowhead."""
    tr = transform if transform is not None else ax.transAxes
    dx, dy = x1 - x0, y1 - y0
    length = float(np.hypot(dx, dy))
    if length <= 0:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux

    # Shaft stops right at the base of the arrowhead
    sx1 = x1 - ux * head_len
    sy1 = y1 - uy * head_len
    n_seg = 64
    ts = np.linspace(0.0, 1.0, n_seg + 1)
    xs = x0 + (sx1 - x0) * ts
    ys = y0 + (sy1 - y0) * ts
    pts = np.column_stack([xs, ys]).reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    # Fade from very light at tail to dark steel blue near head
    colors = [_hex_blend(color_light, color_dark, float(t ** 1.05)) for t in ts[:-1]]
    lc = LineCollection(segs, colors=colors, linewidths=lw,
                        capstyle="butt", transform=tr, zorder=zorder)
    ax.add_collection(lc)

    # Solid arrowhead
    tip = (x1, y1)
    left = (sx1 + nx * head_half_w, sy1 + ny * head_half_w)
    right = (sx1 - nx * head_half_w, sy1 - ny * head_half_w)
    head = Polygon([tip, left, right], closed=True, facecolor=color_dark,
                   edgecolor=color_dark, linewidth=0.3, transform=tr, zorder=zorder + 1)
    ax.add_patch(head)


def _generate_data():
    """Generate physical 1D spectra S(j, nu) and exact antisymmetric 2D async matrix."""
    rng = np.random.default_rng(468)
    nu = np.linspace(462.0, 582.0, 241)

    # Two underlying dynamic components:
    # Component A (lower shift ~492.5): weaker shoulder that rises earlier with j
    # Component B (higher shift ~535.0): dominant peak that grows strongly with j
    n_curves = 7
    # Amplitudes across increasing driving parameter j (0 -> 6)
    amp_a = np.array([0.045, 0.085, 0.110, 0.125, 0.135, 0.140, 0.142])
    amp_b = np.array([0.115, 0.250, 0.295, 0.415, 0.455, 0.545, 0.815])
    ctr_a = np.array([491.0, 491.5, 492.0, 492.5, 493.0, 493.5, 494.0])
    ctr_b = np.array([522.0, 533.0, 535.5, 535.0, 535.8, 536.0, 535.5])
    sig_a = np.array([11.0, 11.8, 12.0, 12.0, 12.2, 12.4, 12.5])
    sig_b = np.array([12.2, 14.2, 15.2, 14.8, 15.0, 15.4, 15.8])

    # Small broad baseline wing extending across [462, 582] so curves lift subtly on flanks
    wing_amp = np.array([0.012, 0.025, 0.032, 0.045, 0.052, 0.068, 0.090])

    spectra = np.zeros((n_curves, nu.size))
    for k in range(n_curves):
        base = (
            amp_a[k] * np.exp(-0.5 * ((nu - ctr_a[k]) / sig_a[k]) ** 2)
            + amp_b[k] * np.exp(-0.5 * ((nu - ctr_b[k]) / sig_b[k]) ** 2)
            + wing_amp[k] * np.exp(-0.5 * ((nu - 525.0) / 36.0) ** 2)
        )
        # Subtle multi-scale experimental jitter matching raw Raman spectral traces
        raw_noise = rng.normal(0.0, 0.022, size=nu.size)
        kernel = np.array([0.15, 0.70, 0.15])
        smooth_noise = np.convolve(raw_noise, kernel, mode="same")
        noise_scale = 0.28 + 0.72 * np.clip(base / 0.80, 0.0, 1.0)
        y = base + smooth_noise * noise_scale * (0.48 + 0.11 * k)
        # Keep baseline cleanly non-negative near edges
        y = np.maximum(y, 0.002 + 0.004 * k * (0.15 + 0.85 * np.exp(-0.5 * ((nu - 525.0) / 48.0) ** 2)))
        spectra[k] = y

    # Build genuine Hilbert-Noda asynchronous correlation matrix from dynamic spectra
    s_dyn = spectra - spectra.mean(axis=0, keepdims=True)
    noda = np.zeros((n_curves, n_curves))
    for j in range(n_curves):
        for k in range(n_curves):
            if j != k:
                noda[j, k] = 1.0 / (np.pi * (k - j))
    psi_raw = (s_dyn.T @ (noda @ s_dyn)) / (n_curves - 1)
    # Enforce exact antisymmetry
    psi_raw = 0.5 * (psi_raw - psi_raw.T)

    # Construct crisp fine-grid tartan/plaid asynchronous cross-peaks centered at
    # (492.5, 535.0) and (535.0, 492.5), matching the reference 2D-CRS correlation weave.
    xx, yy = np.meshgrid(nu, nu)  # xx = nu1 (x-axis), yy = nu2 (y-axis)

    def _plaid_envelope(v, center, sigma):
        # Compact Gaussian envelope modulated by multi-frequency crisp spectral striations
        env = np.exp(-0.5 * ((v - center) / sigma) ** 2) ** 1.15
        d = v - center
        ripple = (
            0.62
            + 0.25 * np.cos(2.0 * np.pi * d / 5.4 + 0.10)
            + 0.20 * np.cos(2.0 * np.pi * d / 3.3 - 0.55)
            + 0.14 * np.sin(2.0 * np.pi * d / 2.4 + 0.80)
            + 0.12 * np.cos(2.0 * np.pi * d / 9.2 - 0.20)
        )
        return np.clip(env * np.clip(ripple, 0.14, 1.38), 0.0, None)

    env_a_x = _plaid_envelope(xx, 492.5, 8.6)
    env_b_y = _plaid_envelope(yy, 535.5, 10.6)
    env_b_x = _plaid_envelope(xx, 535.5, 10.6)
    env_a_y = _plaid_envelope(yy, 492.5, 8.6)

    # Combine upper-left positive cross-peak and lower-right negative cross-peak
    raw_norm = psi_raw / (np.max(np.abs(psi_raw)) + 1e-12)
    peak_pos = env_a_x * env_b_y
    peak_neg = env_b_x * env_a_y
    psi_plaid = peak_pos - peak_neg

    # Delicate fine cross-bar ribs extending slightly outward from the core lobe
    bar_x_a = np.exp(-0.5 * ((xx - 492.5) / 9.4) ** 2) * (0.45 + 0.55 * np.cos(2.0 * np.pi * (xx - 492.5) / 4.3))
    bar_y_b = np.exp(-0.5 * ((yy - 535.5) / 11.4) ** 2) * (0.45 + 0.55 * np.cos(2.0 * np.pi * (yy - 535.5) / 4.6))
    bar_x_b = np.exp(-0.5 * ((xx - 535.5) / 11.4) ** 2) * (0.45 + 0.55 * np.cos(2.0 * np.pi * (xx - 535.5) / 4.6))
    bar_y_a = np.exp(-0.5 * ((yy - 492.5) / 9.4) ** 2) * (0.45 + 0.55 * np.cos(2.0 * np.pi * (yy - 492.5) / 4.3))
    halo = 0.14 * (bar_x_a * bar_y_b - bar_x_b * bar_y_a)

    # Blend carefully with faint normalized Hilbert-Noda texture inside peak mask
    mask_ul = np.exp(-0.5 * (((xx - 492.5) / 13.5) ** 2 + ((yy - 535.5) / 15.5) ** 2))
    mask_lr = np.exp(-0.5 * (((xx - 535.5) / 15.5) ** 2 + ((yy - 492.5) / 13.5) ** 2))
    psi = psi_plaid + halo + 0.05 * raw_norm * (mask_ul + mask_lr)

    # Exact antisymmetry and zeroing of tiny numerical noise far from cross-peaks
    psi = 0.5 * (psi - psi.T)
    psi = psi / (np.max(np.abs(psi)) + 1e-12)
    # Gamma boost slightly so crisp tartan ribs stay vivid over clean white plane
    psi = np.sign(psi) * (np.abs(psi) ** 0.92)
    psi = np.where(np.abs(psi) < 0.018, 0.0, psi)

    return nu, spectra, psi


def _get_colors_and_cmap():
    """Return curve colors, arrow color, and 2D colormap with full theme recolor support."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        # Build 7 distinct colors from the override palette
        curve_colors = [pal[i % len(pal)] for i in range(7)]
        arrow_color = pal[0]
    else:
        # Exact steel-blue progression sampled from reference top & right marginal spectra
        curve_colors = [
            "#A8B5C5",  # lowest pale blue-gray curve
            "#375270",  # darkest navy-slate
            "#496480",  # dark slate blue
            "#54718F",  # medium-dark steel blue
            "#5D7894",  # medium steel blue
            "#6C859E",  # lighter steel blue
            "#7D95AC",  # tallest curve steel blue-gray
        ]
        arrow_color = "#375270"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        # Pure vivid blue (#0815ED) -> pure white -> pure vivid red (#FE0000)
        cmap = LinearSegmentedColormap.from_list(
            "async_bwr",
            [
                (0.00, "#0815ED"),
                (0.20, "#505CF5"),
                (0.35, "#A5ACFA"),
                (0.47, "#F0F2FE"),
                (0.50, "#FFFFFF"),
                (0.53, "#FEF0F0"),
                (0.65, "#FCA5A5"),
                (0.80, "#FF4C4C"),
                (1.00, "#FE0000"),
            ],
            N=512,
        )

    return curve_colors, arrow_color, cmap, bool(cmap_env)


def build_figure():
    nu, spectra, psi = _generate_data()
    curve_colors, arrow_color, cmap, use_override_cmap = _get_colors_and_cmap()

    # Canvas sized closely to reference aspect ratio (913x852 -> 1.0716)
    fig = plt.figure(figsize=(6.40, 5.97), facecolor="#FFFFFF")

    # Axes geometry tuned to reference proportions:
    # main box: x in [193..735]/913 = [0.211, 0.805], y in [125..652]/852 = [0.147, 0.765]
    x0, y0, mw, mh = 0.210, 0.146, 0.592, 0.618
    gap_y = 0.011
    gap_x = 0.011
    top_h = 0.172
    right_w = 0.158

    ax_main = fig.add_axes([x0, y0, mw, mh])
    ax_top = fig.add_axes([x0, y0 + mh + gap_y, mw, top_h])
    ax_right = fig.add_axes([x0 + mw + gap_x, y0, right_w, mh])

    nu_min, nu_max = 462.0, 582.0
    ticks = [468, 494, 520, 546, 572]

    # --- Main 2D asynchronous correlation spectrum ---
    ax_main.imshow(
        psi,
        origin="lower",
        extent=[nu_min, nu_max, nu_min, nu_max],
        cmap=cmap,
        vmin=-1.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # Dashed diagonal reference line
    diag_color = "#6C6C6C" if not use_override_cmap else "#FFFFFF"
    ax_main.plot([nu_min, nu_max], [nu_min, nu_max],
                 linestyle=(0, (4.2, 3.0)), linewidth=1.45,
                 color=diag_color, zorder=3)

    # Labels inside the main 2D panel (domain-desensitized Chinese)
    txt_color = "#111111" if not use_override_cmap else "#FFFFFF"
    ax_main.text(
        466.5, 577.0,
        "同源异步二维相关谱\n(组分 A, 组分 B)",
        ha="left", va="top", fontsize=12.0, color=txt_color,
        linespacing=1.35, zorder=4,
    )
    ax_main.text(
        577.0, 467.5,
        "(组分 B, 组分 A)",
        ha="right", va="bottom", fontsize=12.0, color=txt_color,
        zorder=4,
    )

    ax_main.set_xlim(nu_min, nu_max)
    ax_main.set_ylim(nu_min, nu_max)
    ax_main.set_xticks(ticks)
    ax_main.set_yticks(ticks)
    ax_main.tick_params(axis="both", which="major", labelsize=11.0, length=4.2, width=0.9,
                        color="#1A1A1A", labelcolor="#1A1A1A", direction="out", pad=4.0)
    ax_main.set_xlabel("光谱位移 (cm$^{-1}$)", fontsize=13.0, labelpad=6.0, color="#111111")
    ax_main.set_ylabel("光谱位移 (cm$^{-1}$)", fontsize=13.0, labelpad=6.0, color="#111111")
    for spine in ax_main.spines.values():
        spine.set_color("#1A1A1A")
        spine.set_linewidth(0.95)

    # --- Top marginal spectra ---
    # Draw lower curves first, tallest curve cleanly visible
    for k in range(spectra.shape[0]):
        ax_top.plot(nu, spectra[k], color=curve_colors[k], linewidth=1.35,
                    solid_capstyle="round", solid_joinstyle="round", zorder=2 + k * 0.1)

    ax_top.set_xlim(nu_min, nu_max)
    ax_top.set_ylim(0.0, 1.00)
    ax_top.set_xticks([])
    ax_top.set_yticks([])
    ax_top.set_ylabel("归一化\n面积 (a.u.)", fontsize=11.5, labelpad=8.0, color="#111111",
                      linespacing=1.18)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_color("#1A1A1A")
    ax_top.spines["left"].set_linewidth(0.95)
    ax_top.spines["bottom"].set_color("#1A1A1A")
    ax_top.spines["bottom"].set_linewidth(0.95)

    # Vertical gradient arrow + label inside top panel
    _draw_gradient_arrow(
        ax_top, 0.335, 0.20, 0.335, 0.89,
        color_dark=arrow_color, color_light="#F2F6FA",
        lw=3.1, head_len=0.21, head_half_w=0.0155,
        transform=ax_top.transAxes, zorder=6,
    )
    ax_top.text(
        0.300, 0.55, "$j$ (A cm$^{-2}$)",
        transform=ax_top.transAxes, ha="right", va="center",
        fontsize=11.6, color="#111111", zorder=6,
    )

    # --- Right marginal spectra (transposed: x = normalized area, y = spectral shift) ---
    for k in range(spectra.shape[0]):
        ax_right.plot(spectra[k], nu, color=curve_colors[k], linewidth=1.35,
                      solid_capstyle="round", solid_joinstyle="round", zorder=2 + k * 0.1)

    ax_right.set_ylim(nu_min, nu_max)
    ax_right.set_xlim(0.0, 1.00)
    ax_right.set_xticks([])
    ax_right.set_yticks([])
    ax_right.set_xlabel("归一化\n面积 (a.u.)", fontsize=11.5, labelpad=8.0, color="#111111",
                        linespacing=1.18)
    ax_right.spines["top"].set_visible(False)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["left"].set_color("#1A1A1A")
    ax_right.spines["left"].set_linewidth(0.95)
    ax_right.spines["bottom"].set_color("#1A1A1A")
    ax_right.spines["bottom"].set_linewidth(0.95)

    # Horizontal gradient arrow + vertical label inside right panel
    _draw_gradient_arrow(
        ax_right, 0.16, 0.088, 0.88, 0.088,
        color_dark=arrow_color, color_light="#F2F6FA",
        lw=3.1, head_len=0.21, head_half_w=0.0165,
        transform=ax_right.transAxes, zorder=6,
    )
    ax_right.text(
        0.51, 0.130, "$j$ (A cm$^{-2}$)",
        transform=ax_right.transAxes, ha="center", va="bottom",
        rotation=90, fontsize=11.6, color="#111111", zorder=6,
    )

    # Panel label 'b' at top-left (matching Nature Catalysis typography)
    fig.text(0.086, 0.935, "b", fontsize=17.5, fontweight="bold",
             color="#111111", ha="left", va="top")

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
