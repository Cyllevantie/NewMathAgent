import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter1d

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


def _make_colors():
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_recolor:
        pal = get_palette("auto")
        if len(pal) < 7:
            pal = (list(pal) * 4)[:7]
        loop_colors = [pal[i % len(pal)] for i in range(5)]
        cut_colors = [pal[i % len(pal)] for i in range(7)]
        inset_color = pal[1 % len(pal)]
    else:
        loop_colors = ["#0B1A7A", "#0A64B8", "#0A9C9C", "#08AE6B", "#05C458"]
        cut_colors = [
            "#0B1A7A",
            "#0A75CC",
            "#4A78E8",
            "#7D1970",
            "#B81B4C",
            "#E22A22",
            "#F55E87",
        ]
        inset_color = "#E31A1C"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        # Exact Nature cyan -> blue -> black -> dark red -> orange -> yellow
        stops = [
            (0.00, "#00E5FF"),
            (0.14, "#0058FF"),
            (0.30, "#0000A6"),
            (0.45, "#02021C"),
            (0.50, "#000000"),
            (0.56, "#4A0000"),
            (0.68, "#C90D00"),
            (0.84, "#FF6900"),
            (1.00, "#FFEA00"),
        ]
        cmap = LinearSegmentedColormap.from_list("nature_kappa", stops, N=512)

    return loop_colors, cut_colors, inset_color, cmap


def _hysteresis_loop(
    b_vals, hc_up, hc_dn, amp, slope=0.0, width=0.25, noise=0.0, rng=None, barkhausen=None
):
    """Return forward (up) and backward (down) sweeps for a rectangular Hall loop."""
    up = amp * np.tanh((b_vals - hc_up) / width) + slope * b_vals
    dn = amp * np.tanh((b_vals - hc_dn) / width) + slope * b_vals
    # Negate so negative B_z gives +amp and positive B_z gives -amp (matching ref a, b)
    up = -up
    dn = -dn
    if barkhausen is not None:
        # Optional subtle intermediate step on transition
        b0, w0, delta = barkhausen
        up += delta * (0.5 * (1.0 + np.tanh((b_vals - b0) / w0)))
        dn -= delta * (0.5 * (1.0 + np.tanh((b_vals - (b0 - 0.8)) / w0)))
    if noise > 0 and rng is not None:
        up += rng.normal(0.0, noise, size=b_vals.size)
        dn += rng.normal(0.0, noise, size=b_vals.size)
    return up, dn


def _build_top_heatmap(ne, d_grid, blur_sigma=0.0, rng=None, is_6k=False):
    """Synthetic inverse compressibility map kappa(n_e, D) for panels c (30 mK) & e (6 K)."""
    NE, D = np.meshgrid(ne, d_grid)
    # Smooth background: golden-orange lower-left transitioning to deep red-orange upper-left
    bg = 148.0 - 72.0 * (D / 0.92) - 22.0 * (np.abs(NE) / 0.80)
    # Subtle horizontal ripple/step near D=0.08
    bg += 8.0 * np.exp(-((D - 0.085) / 0.014) ** 2) * np.sin(2.0 * np.pi * NE * 6.0)
    bg += 10.0 * np.exp(-((D - 0.04) / 0.03) ** 2)

    # Sharp bright yellow edge near n_e = 0 (charge neutrality / band edge)
    edge_pos = -0.008 - 0.012 * D
    z = bg + 195.0 * np.exp(-((NE - edge_pos) / 0.017) ** 2)

    # Main cyan-blue negative valley fanning from (0, 0.0) toward (-0.15, 0.92)
    c_main = -0.032 - 0.125 * D - 0.018 * D**2
    w_main = 0.018 + 0.042 * D
    depth_main = -275.0 * (0.28 + 0.88 * np.clip(D / 0.65, 0.0, 1.0))
    if is_6k:
        depth_main *= 0.82
        w_main *= 1.25
    z += depth_main * np.exp(-((NE - c_main) / w_main) ** 2)

    # Secondary sharp dark-maroon/black rays fanning outward
    if not is_6k:
        rays = [
            # (intercept, slope, quad, width0, width1, amp)
            (-0.025, -0.220, -0.02, 0.010, 0.022, -135.0),
            (-0.022, -0.355, -0.03, 0.011, 0.030, -95.0),
            (-0.018, -0.520, -0.03, 0.012, 0.036, -65.0),
            (-0.012, -0.680, -0.02, 0.014, 0.042, -45.0),
            (-0.010, -0.840, 0.00, 0.016, 0.048, -28.0),
        ]
        # Weak positive orange ridges between dark trenches
        ridges = [
            (-0.024, -0.285, -0.02, 0.014, 0.024, 34.0),
            (-0.020, -0.435, -0.02, 0.015, 0.028, 22.0),
        ]
    else:
        rays = [
            (-0.028, -0.230, -0.02, 0.024, 0.048, -108.0),
            (-0.024, -0.390, -0.02, 0.030, 0.065, -45.0),
            (-0.020, -0.580, 0.00, 0.036, 0.075, -20.0),
        ]
        ridges = []

    for x0, s1, s2, w0, w1, amp in rays:
        xc = x0 + s1 * D + s2 * D**2
        wc = w0 + w1 * D
        fade = np.clip((D - 0.03) / 0.14, 0.0, 1.0)
        z += amp * fade * np.exp(-((NE - xc) / wc) ** 2)

    for x0, s1, s2, w0, w1, amp in ridges:
        xc = x0 + s1 * D + s2 * D**2
        wc = w0 + w1 * D
        fade = np.clip((D - 0.05) / 0.18, 0.0, 1.0)
        z += amp * fade * np.exp(-((NE - xc) / wc) ** 2)

    # Extra crisp cyan core along the very narrow pocket near marker 'a' (-0.12, 0.60)
    if not is_6k:
        c_pocket = -0.040 - 0.142 * D
        z -= 90.0 * np.exp(-((NE - c_pocket) / 0.013) ** 2) * np.exp(
            -((D - 0.58) / 0.25) ** 2
        )

    # Crisp dark transition right next to yellow edge at low D
    c_edge_dark = -0.030 - 0.028 * D
    z -= 85.0 * np.exp(-((NE - c_edge_dark) / 0.014) ** 2) * np.exp(-((D - 0.12) / 0.22) ** 2)

    if blur_sigma > 0:
        z = gaussian_filter1d(z, sigma=blur_sigma, axis=1)

    if rng is not None:
        z += rng.normal(0.0, 3.2 if not is_6k else 2.2, size=z.shape)

    return np.clip(z, -200.0, 200.0)


def _build_bottom_heatmap(ne, d_grid, blur_sigma=0.0, rng=None, is_6k=False):
    """Synthetic inverse compressibility map kappa(n_e, D) for panels d (30 mK) & f (6 K)."""
    NE, D = np.meshgrid(ne, d_grid)

    # Base dark maroon/black noisy background with subtle radial dark-blue regions
    bg = 4.0 + 10.0 * np.exp(-((NE + 1.15) / 0.90) ** 2) * np.clip(D / 0.50, 0.2, 1.0)
    # Dark blue broad background lobe at lower-left/middle
    c_blue_low = -1.22 + 0.85 * D
    bg -= 16.0 * np.exp(-((NE - c_blue_low) / 0.34) ** 2) * np.exp(-((D - 0.14) / 0.19) ** 2)
    # Deep red patch near bottom-left corner
    bg += 10.0 * np.exp(-((NE + 1.75) / 0.45) ** 2) * np.exp(-((D - 0.10) / 0.18) ** 2)

    # Bright yellow edge near n_e = 0
    edge_pos = -0.020 - 0.020 * D
    z = bg + 52.0 * np.exp(-((NE - edge_pos) / 0.048) ** 2)

    # Upper-right blue region (D > 0.26, n_e > -0.52)
    mask_ur = 0.5 * (1.0 + np.tanh((D - 0.24) / 0.055)) * 0.5 * (
        1.0 + np.tanh((NE + 0.58 + 0.35 * (D - 0.35)) / 0.09)
    )
    z -= (24.0 if not is_6k else 16.0) * mask_ur

    # Bright yellow-orange-red ridge cutting across upper-right (contains marker 'b' at (-0.48, 0.42))
    c_ridge1 = -0.35 - 1.15 * (D - 0.30)
    w_ridge1 = 0.055 if not is_6k else 0.090
    f_ridge1 = 0.5 * (1.0 + np.tanh((D - 0.29) / 0.028))
    z += (56.0 if not is_6k else 32.0) * f_ridge1 * np.exp(-((NE - c_ridge1) / w_ridge1) ** 2)

    # Sharp cyan-blue valley just left of ridge 1, extending into hooked pocket down to D=0.17
    c_val1 = -0.60 - 1.05 * (D - 0.28)
    f_val1 = 0.5 * (1.0 + np.tanh((D - 0.17) / 0.032))
    w_val1 = 0.052 if not is_6k else 0.092
    z -= (38.0 if not is_6k else 20.0) * f_val1 * np.exp(-((NE - c_val1) / w_val1) ** 2)

    # Sharp narrow cyan wedge pointing down to (-0.66, 0.16)
    if not is_6k:
        c_wedge = -0.66 + 1.15 * (D - 0.17)
        f_wedge = np.exp(-((D - 0.24) / 0.075) ** 2)
        z -= 32.0 * f_wedge * np.exp(-((NE - c_wedge) / 0.030) ** 2)

    # Prominent broad orange-yellow diagonal fan band on mid-left
    c_ridge2 = -0.78 - 1.48 * (D - 0.22)
    f_ridge2 = 0.5 * (1.0 + np.tanh((D - 0.18) / 0.055))
    w_ridge2 = 0.110 if not is_6k else 0.155
    z += (34.0 if not is_6k else 24.0) * f_ridge2 * np.exp(-((NE - c_ridge2) / w_ridge2) ** 2)

    # Dark blue/black band to the left of ridge 2
    c_val2 = -1.16 - 1.55 * (D - 0.22)
    f_val2 = 0.5 * (1.0 + np.tanh((D - 0.16) / 0.065))
    w_val2 = 0.115 if not is_6k else 0.160
    z -= (22.0 if not is_6k else 16.0) * f_val2 * np.exp(-((NE - c_val2) / w_val2) ** 2)

    # Subtle red-orange band near far top-left
    c_ridge3 = -1.48 - 1.20 * (D - 0.28)
    f_ridge3 = 0.5 * (1.0 + np.tanh((D - 0.24) / 0.06))
    z += (14.0 if not is_6k else 10.0) * f_ridge3 * np.exp(-((NE - c_ridge3) / 0.12) ** 2)

    # Faint narrow vertical-ish dark line inside upper-right blue region
    if not is_6k:
        c_fine = -0.28 - 0.12 * D
        z -= 12.0 * np.exp(-((NE - c_fine) / 0.025) ** 2) * mask_ur

    if blur_sigma > 0:
        z = gaussian_filter1d(z, sigma=blur_sigma, axis=1)

    if rng is not None:
        # Authentic experimental noise texture matching Nature Fig 1d/f
        noise_amp = 6.8 if not is_6k else 5.8
        z += rng.normal(0.0, noise_amp, size=z.shape)

    return np.clip(z, -40.0, 40.0)


def _style_clean_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(direction="in", length=3.2, width=0.75, top=False, right=False, labelsize=8.2)


def _style_box_axes(ax):
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.75)
    ax.tick_params(direction="in", length=3.0, width=0.75, top=False, right=False, labelsize=8.2)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260405)
    loop_colors, cut_colors, inset_color, cmap = _make_colors()

    fig = plt.figure(figsize=(11.6, 7.0), facecolor="#FFFFFF")

    # Precise figure-normalized axes coordinates matching reference 2134x1287 (ar=1.658)
    ax_a = fig.add_axes([0.068, 0.568, 0.194, 0.378])
    ax_b = fig.add_axes([0.068, 0.088, 0.194, 0.378])

    ax_c = fig.add_axes([0.336, 0.568, 0.166, 0.378])
    ax_d = fig.add_axes([0.336, 0.088, 0.166, 0.378])

    ax_e = fig.add_axes([0.520, 0.568, 0.166, 0.378])
    ax_f = fig.add_axes([0.520, 0.088, 0.166, 0.378])

    cax_e = fig.add_axes([0.694, 0.778, 0.015, 0.168])
    cax_f = fig.add_axes([0.694, 0.298, 0.015, 0.168])

    ax_g = fig.add_axes([0.824, 0.568, 0.158, 0.378])
    ax_h = fig.add_axes([0.824, 0.088, 0.158, 0.378])

    # ==================== Panel a: Hysteresis loops (low T) ====================
    b_a = np.linspace(-15.0, 15.0, 320)
    loops_a = [
        # (offset, hc_up, hc_dn, amp, slope, width, noise, label, y_lbl)
        (0.0, 10.2, -10.4, 37.0, -0.45, 0.22, 2.2, "0.02 K", 56.0),
        (150.0, 7.6, -7.8, 36.0, -0.35, 0.22, 2.0, "0.10 K", 206.0),
        (300.0, 3.0, -3.1, 35.0, -0.25, 0.24, 1.9, "0.30 K", 356.0),
        (450.0, 0.5, -0.3, 30.0, -0.18, 0.28, 1.8, "0.50 K", 500.0),
        (600.0, 0.0, 0.0, 0.0, -0.15, 0.35, 2.0, "1.00 K", 626.0),
    ]
    for i, (off, hcu, hcd, amp, slp, wid, nse, lbl, ylbl) in enumerate(loops_a):
        up, dn = _hysteresis_loop(b_a, hcu, hcd, amp, slope=slp, width=wid, noise=nse, rng=rng)
        c = loop_colors[i]
        ax_a.plot(b_a, up + off, color=c, lw=1.05, solid_capstyle="round")
        ax_a.plot(b_a, dn + off, color=c, lw=1.05, solid_capstyle="round")
        ax_a.text(-11.4, ylbl, lbl, fontsize=8.0, color="#111111", va="bottom", ha="left")

    ax_a.set_xlim(-15.0, 15.0)
    ax_a.set_ylim(-95.0, 980.0)
    ax_a.set_xticks([-10, 0, 10])
    ax_a.set_yticks([0, 300, 600])
    ax_a.set_xlabel(r"外场 $B_z$ (mT)", fontsize=8.8, labelpad=3)
    ax_a.set_ylabel(r"横向电阻 $R_{xy}$ (k$\Omega$)", fontsize=8.8, labelpad=3)
    _style_clean_axes(ax_a)

    # Inset for panel a
    ins_a = ax_a.inset_axes([0.52, 0.785, 0.44, 0.20])
    t_a = np.array([0.02, 0.10, 0.30, 0.50, 0.70, 1.00])
    r_a = np.array([65.5, 65.0, 63.0, 60.0, 36.0, 0.0])
    ins_a.plot(
        t_a,
        r_a,
        color=inset_color,
        lw=1.1,
        marker="s",
        ms=3.4,
        mfc="none",
        mec=inset_color,
        mew=0.95,
    )
    ins_a.set_xlim(-0.04, 1.08)
    ins_a.set_ylim(-4.0, 76.0)
    ins_a.set_xticks([0.0, 0.5, 1.0])
    ins_a.set_yticks([0, 60])
    ins_a.set_xlabel(r"温度 $T$ (K)", fontsize=7.5, labelpad=1.5)
    ins_a.set_ylabel(r"$\Delta R_{\mathrm{AH}}$ ($\Omega$)", fontsize=7.5, labelpad=1.5)
    _style_box_axes(ins_a)
    ins_a.tick_params(labelsize=7.1, length=2.2)

    # ==================== Panel b: Hysteresis loops (higher T) ====================
    b_b = np.linspace(-20.0, 20.0, 320)
    loops_b = [
        (0.14, 4.6, -8.5, 0.044, -0.00050, 0.25, 0.0017, "1.5 K", 0.072, None),
        (0.315, 2.2, -5.2, 0.036, -0.00045, 0.28, 0.0017, "1.7 K", 0.255, None),
        (0.49, -1.6, -2.5, 0.025, -0.00040, 0.24, 0.0018, "1.9 K", 0.435, (-1.9, 0.14, -0.014)),
        (0.665, -2.1, -2.5, 0.014, -0.00038, 0.85, 0.0018, "2.3 K", 0.618, None),
        (0.84, 0.0, 0.0, 0.0, -0.00062, 0.80, 0.0019, "3.0 K", 0.790, None),
    ]
    for i, (off, hcu, hcd, amp, slp, wid, nse, lbl, ylbl, bark) in enumerate(loops_b):
        up, dn = _hysteresis_loop(
            b_b, hcu, hcd, amp, slope=slp, width=wid, noise=nse, rng=rng, barkhausen=bark
        )
        c = loop_colors[i]
        ax_b.plot(b_b, up + off, color=c, lw=1.05, solid_capstyle="round")
        ax_b.plot(b_b, dn + off, color=c, lw=1.05, solid_capstyle="round")
        ax_b.text(-19.8, ylbl, lbl, fontsize=8.0, color="#111111", va="top", ha="left")

    ax_b.set_xlim(-27.0, 27.0)
    ax_b.set_ylim(-0.06, 1.36)
    ax_b.set_xticks([-20, 0, 20])
    ax_b.set_yticks([0.0, 0.5, 1.0])
    ax_b.set_xlabel(r"外场 $B_z$ (mT)", fontsize=8.8, labelpad=3)
    ax_b.set_ylabel(r"横向电阻 $R_{xy}$ (k$\Omega$)", fontsize=8.8, labelpad=3)
    _style_clean_axes(ax_b)

    # Inset for panel b
    ins_b = ax_b.inset_axes([0.52, 0.795, 0.44, 0.195])
    t_b = np.array([1.55, 1.70, 1.85, 2.00, 2.15, 2.30, 2.48, 2.68, 2.95, 3.25])
    r_b = np.array([103.0, 88.0, 68.0, 50.0, 36.0, 24.0, 12.0, 4.0, 0.5, 0.0])
    ins_b.plot(
        t_b,
        r_b,
        color=inset_color,
        lw=1.1,
        marker="s",
        ms=3.2,
        mfc="none",
        mec=inset_color,
        mew=0.95,
    )
    ins_b.set_xlim(0.70, 3.45)
    ins_b.set_ylim(-6.0, 118.0)
    ins_b.set_xticks([1.0, 2.0, 3.0])
    ins_b.set_yticks([0, 80])
    ins_b.set_xlabel(r"温度 $T$ (K)", fontsize=7.5, labelpad=1.5)
    ins_b.set_ylabel(r"$\Delta R_{\mathrm{AH}}$ ($\Omega$)", fontsize=7.5, labelpad=1.5)
    _style_box_axes(ins_b)
    ins_b.tick_params(labelsize=7.1, length=2.2)

    # ==================== Panels c & e: Top heatmaps (30 mK & 6 K) ====================
    ne_top = np.linspace(-0.80, 0.00, 320)
    d_top = np.linspace(-0.03, 0.92, 260)

    z_c = _build_top_heatmap(ne_top, d_top, blur_sigma=0.6, rng=rng, is_6k=False)
    z_e = _build_top_heatmap(ne_top, d_top, blur_sigma=2.0, rng=rng, is_6k=True)

    im_c = ax_c.imshow(
        z_c,
        extent=[ne_top[0], ne_top[-1], d_top[0], d_top[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-200.0,
        vmax=200.0,
        interpolation="bilinear",
    )
    ax_c.axhline(0.80, color="#FFFFFF", ls="--", lw=1.05, alpha=0.95)
    ax_c.plot(-0.122, 0.60, marker="x", color="#FFFFFF", ms=6.0, mew=1.8, linestyle="none")
    ax_c.text(-0.155, 0.60, "a", color="#FFFFFF", fontsize=8.8, fontweight="bold", ha="right", va="center")
    ax_c.text(-0.06, 0.035, "30 mK", color="#111111", fontsize=8.5, ha="right", va="bottom")
    ax_c.set_xticks([-0.6, -0.3, 0.0])
    ax_c.set_xticklabels(["-0.6", "-0.3", "0"])
    ax_c.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_c.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    ax_c.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    ax_c.set_ylabel(r"调控场 $D$ (V nm$^{-1}$)", fontsize=8.6, labelpad=3)
    _style_box_axes(ax_c)

    im_e = ax_e.imshow(
        z_e,
        extent=[ne_top[0], ne_top[-1], d_top[0], d_top[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-200.0,
        vmax=200.0,
        interpolation="bilinear",
    )
    ax_e.axhline(0.80, color="#FFFFFF", ls="--", lw=1.05, alpha=0.95)
    ax_e.text(-0.06, 0.035, "6 K", color="#111111", fontsize=8.5, ha="right", va="bottom")
    ax_e.set_xticks([-0.6, -0.3, 0.0])
    ax_e.set_xticklabels(["-0.6", "-0.3", "0"])
    ax_e.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_e.set_yticklabels([])
    ax_e.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    _style_box_axes(ax_e)

    cbar_e = fig.colorbar(im_e, cax=cax_e)
    cbar_e.set_ticks([-200, 200])
    cbar_e.set_ticklabels(["-200", "200"])
    cbar_e.ax.tick_params(labelsize=8.0, length=2.4, width=0.7)
    cbar_e.outline.set_linewidth(0.75)
    cbar_e.set_label(r"压缩率 $\kappa$ (eV A$_{\mathrm{uc}}$)", fontsize=8.4, labelpad=-8)

    # ==================== Panels d & f: Bottom heatmaps (30 mK & 6 K) ====================
    ne_bot = np.linspace(-1.98, 0.00, 340)
    d_bot = np.linspace(0.00, 0.51, 240)

    z_d = _build_bottom_heatmap(ne_bot, d_bot, blur_sigma=0.35, rng=rng, is_6k=False)
    z_f = _build_bottom_heatmap(ne_bot, d_bot, blur_sigma=1.6, rng=rng, is_6k=True)

    im_d = ax_d.imshow(
        z_d,
        extent=[ne_bot[0], ne_bot[-1], d_bot[0], d_bot[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-40.0,
        vmax=40.0,
        interpolation="nearest",
    )
    ax_d.axhline(0.35, color="#FFFFFF", ls="--", lw=1.05, alpha=0.95)
    ax_d.plot(-0.48, 0.42, marker="x", color="#FFFFFF", ms=6.0, mew=1.8, linestyle="none")
    ax_d.text(-0.56, 0.425, "b", color="#FFFFFF", fontsize=8.8, fontweight="bold", ha="right", va="center")
    ax_d.text(-0.18, 0.02, "30 mK", color="#FFFFFF", fontsize=8.5, ha="right", va="bottom")
    ax_d.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_d.set_xticklabels(["-1.5", "-1.0", "-0.5", "0"])
    ax_d.set_yticks([0.0, 0.2, 0.4])
    ax_d.set_yticklabels(["0", "0.2", "0.4"])
    ax_d.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    ax_d.set_ylabel(r"调控场 $D$ (V nm$^{-1}$)", fontsize=8.6, labelpad=3)
    _style_box_axes(ax_d)

    im_f = ax_f.imshow(
        z_f,
        extent=[ne_bot[0], ne_bot[-1], d_bot[0], d_bot[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=-40.0,
        vmax=40.0,
        interpolation="nearest",
    )
    ax_f.axhline(0.35, color="#FFFFFF", ls="--", lw=1.05, alpha=0.95)
    ax_f.text(-0.18, 0.02, "6 K", color="#FFFFFF", fontsize=8.5, ha="right", va="bottom")
    ax_f.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_f.set_xticklabels(["-1.5", "-1.0", "-0.5", "0"])
    ax_f.set_yticks([0.0, 0.2, 0.4])
    ax_f.set_yticklabels([])
    ax_f.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    _style_box_axes(ax_f)

    cbar_f = fig.colorbar(im_f, cax=cax_f)
    cbar_f.set_ticks([-40, 40])
    cbar_f.set_ticklabels(["-40", "40"])
    cbar_f.ax.tick_params(labelsize=8.0, length=2.4, width=0.7)
    cbar_f.outline.set_linewidth(0.75)
    cbar_f.set_label(r"压缩率 $\kappa$ (eV A$_{\mathrm{uc}}$)", fontsize=8.4, labelpad=-3)

    # ==================== Panel g: Line cuts along D = 0.80 ====================
    ne_g = np.linspace(-0.80, -0.004, 300)
    base_g = (
        18.0
        + 10.0 * np.exp(-((ne_g + 0.42) / 0.20) ** 2)
        + 420.0 * np.exp(ne_g / 0.022)
    )
    cuts_g = [
        # (offset, dip1_amp, dip1_x, dip1_w, dip2_amp, dip2_x, dip2_w, peak_amp, peak_x, peak_w, label, y_lbl)
        (0.0, -230.0, -0.152, 0.011, -52.0, -0.34, 0.020, 62.0, -0.188, 0.032, "30 mK", -52.0),
        (225.0, -145.0, -0.175, 0.020, -110.0, -0.32, 0.032, 85.0, -0.195, 0.048, "2 K", 160.0),
        (445.0, -78.0, -0.190, 0.032, -62.0, -0.35, 0.048, 52.0, -0.195, 0.062, "10 K", 385.0),
        (615.0, -45.0, -0.380, 0.080, -22.0, -0.14, 0.036, 40.0, -0.198, 0.065, "20 K", 558.0),
        (770.0, -24.0, -0.440, 0.110, -8.0, -0.14, 0.045, 22.0, -0.200, 0.075, "30 K", 720.0),
        (920.0, -12.0, -0.500, 0.130, 0.0, -0.15, 0.050, 12.0, -0.220, 0.085, "40 K", 870.0),
        (1070.0, -6.0, -0.560, 0.150, 0.0, -0.15, 0.050, 6.0, -0.240, 0.095, "50 K", 1018.0),
    ]
    for i, (off, d1a, d1x, d1w, d2a, d2x, d2w, pa, px, pw, lbl, ylbl) in enumerate(cuts_g):
        y = (
            off
            + base_g * (0.95 + 0.06 * i)
            + 95.0 * (i / 6.0) * (ne_g + 0.80)
            + d1a * np.exp(-((ne_g - d1x) / d1w) ** 2)
            + d2a * np.exp(-((ne_g - d2x) / d2w) ** 2)
            + pa * np.exp(-((ne_g - px) / pw) ** 2)
        )
        # Sharp secondary shoulder wiggle on the 30 mK trace near -0.13
        if i == 0:
            y += 46.0 * np.exp(-((ne_g + 0.125) / 0.008) ** 2)
            y -= 85.0 * np.exp(-((ne_g + 0.045) / 0.016) ** 2)
        # Smooth upward tilt for higher T traces near left side
        if i >= 3:
            y += (i - 2) * 18.0 * np.exp(-((ne_g + 0.15) / 0.16) ** 2)
        y += rng.normal(0.0, 2.2, size=ne_g.size)
        ax_g.plot(ne_g, y, color=cut_colors[i], lw=1.05)
        ax_g.text(-0.76, ylbl, lbl, fontsize=7.9, color="#111111", va="top", ha="left")

    ax_g.set_xlim(-0.80, 0.00)
    ax_g.set_ylim(-370.0, 1380.0)
    ax_g.set_xticks([-0.6, -0.3, 0.0])
    ax_g.set_xticklabels(["-0.6", "-0.3", "0"])
    ax_g.set_yticks([0, 500, 1000])
    ax_g.set_yticklabels(["0", "500", "1,000"])
    ax_g.set_yticks([-250, 250, 750, 1250], minor=True)
    ax_g.tick_params(axis="y", which="minor", direction="in", length=2.0, width=0.65)
    ax_g.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    ax_g.set_ylabel(r"压缩率 $\kappa$ (eV A$_{\mathrm{uc}}$)", fontsize=8.6, labelpad=3)
    _style_clean_axes(ax_g)

    # ==================== Panel h: Line cuts along D = 0.35 ====================
    ne_h = np.linspace(-1.68, -0.005, 320)
    cuts_h = [
        # (offset, dip_amp, dip_x, dip_w, bump_amp, bump_x, bump_w, noise, label, y_lbl)
        (0.0, -24.0, -0.455, 0.018, 22.0, -0.415, 0.024, 0.9, "100 mK", -10.5),
        (50.0, -19.0, -0.74, 0.068, 17.0, -1.03, 0.14, 1.2, "3 K", 38.0),
        (100.0, -18.0, -0.75, 0.095, 19.0, -1.08, 0.16, 1.5, "5 K", 88.0),
        (155.0, -16.0, -0.76, 0.125, 12.0, -1.10, 0.18, 2.0, "10 K", 142.0),
        (205.0, -12.0, -0.79, 0.140, 8.0, -1.12, 0.19, 2.4, "15 K", 192.0),
        (255.0, -7.0, -0.82, 0.160, 5.0, -1.15, 0.22, 2.6, "23 K", 242.0),
        (305.0, -4.0, -0.85, 0.180, 3.0, -1.18, 0.24, 2.9, "30 K", 292.0),
    ]
    for i, (off, da, dx, dw, ba, bx, bw, nse, lbl, ylbl) in enumerate(cuts_h):
        edge_rise = (82.0 if i <= 2 else 68.0 - 4.0 * i) * np.exp(ne_h / 0.055)
        y = (
            off
            + 3.0
            + da * np.exp(-((ne_h - dx) / dw) ** 2)
            + ba * np.exp(-((ne_h - bx) / bw) ** 2)
            + edge_rise
        )
        if i == 0:
            # Fine double structure matching 100 mK cut
            y += 10.0 * np.exp(-((ne_h + 1.12) / 0.12) ** 2)
            y -= 13.0 * np.exp(-((ne_h + 0.80) / 0.032) ** 2)
            y -= 10.0 * np.exp(-((ne_h + 0.31) / 0.045) ** 2)
            y += 7.0 * np.exp(-((ne_h + 0.56) / 0.045) ** 2)
        elif i == 1:
            y -= 12.0 * np.exp(-((ne_h + 0.32) / 0.065) ** 2)
            y += 9.0 * np.exp(-((ne_h + 0.45) / 0.085) ** 2)
        elif i == 2:
            y -= 7.0 * np.exp(-((ne_h + 0.30) / 0.075) ** 2)
            y += 7.0 * np.exp(-((ne_h + 0.48) / 0.095) ** 2)
        y += rng.normal(0.0, nse, size=ne_h.size)
        ax_h.plot(ne_h, y, color=cut_colors[i], lw=1.02)
        ax_h.text(-1.60, ylbl, lbl, fontsize=7.9, color="#111111", va="top", ha="left")

    ax_h.set_xlim(-1.68, 0.00)
    ax_h.set_ylim(-25.0, 345.0)
    ax_h.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_h.set_xticklabels(["-1.5", "-1.0", "-0.5", "0"])
    ax_h.set_yticks([0, 100, 200, 300])
    ax_h.set_yticklabels(["0", "100", "200", "300"])
    ax_h.set_yticks([50, 150, 250], minor=True)
    ax_h.tick_params(axis="y", which="minor", direction="in", length=2.0, width=0.65)
    ax_h.set_xlabel(r"载流子密度 $n_{\mathrm{e}}$ ($10^{12}$ cm$^{-2}$)", fontsize=8.6, labelpad=3)
    ax_h.set_ylabel(r"压缩率 $\kappa$ (eV A$_{\mathrm{uc}}$)", fontsize=8.6, labelpad=3)
    _style_clean_axes(ax_h)

    # ==================== Bold panel letters (a - h) ====================
    panel_labels = [
        (0.015, 0.960, "a"),
        (0.015, 0.478, "b"),
        (0.285, 0.960, "c"),
        (0.285, 0.478, "d"),
        (0.506, 0.960, "e"),
        (0.506, 0.478, "f"),
        (0.768, 0.960, "g"),
        (0.768, 0.478, "h"),
    ]
    for px, py, ch in panel_labels:
        fig.text(px, py, ch, fontsize=12.0, fontweight="bold", color="#000000", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
