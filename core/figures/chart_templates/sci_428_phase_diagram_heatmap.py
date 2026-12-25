import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np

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
        pink = pal[0]
        blue = pal[1]
        purple_sphere = pal[2] if len(pal) > 2 else pal[0]
        orange_sphere = pal[3] if len(pal) > 3 else pal[1]
        dash_accent = pal[0]
    else:
        pink = "#F385A2"
        blue = "#8B9AF7"
        purple_sphere = "#7E10C2"
        orange_sphere = "#E6910A"
        dash_accent = "#E01CC4"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        # Reference royal-blue -> periwinkle -> white -> salmon -> crimson -> maroon colormap
        stops = [
            (0.00, "#1A328E"),
            (0.14, "#1F3FAB"),
            (0.28, "#2D51CF"),
            (0.42, "#5879E6"),
            (0.52, "#ABB9F4"),
            (0.58, "#F2EFF2"),
            (0.66, "#F7CFC0"),
            (0.76, "#EB825E"),
            (0.86, "#CF3519"),
            (0.94, "#950E06"),
            (1.00, "#5B0502"),
        ]
        cmap = LinearSegmentedColormap.from_list("d00428_rxx", stops, N=512)

    return {
        "pink": pink,
        "blue": blue,
        "purple_sphere": purple_sphere,
        "orange_sphere": orange_sphere,
        "dash_accent": dash_accent,
        "cmap": cmap,
    }


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _draw_glossy_sphere(ax, cx, cy, r, base_hex, zorder=5, edge_alpha=0.25):
    base = _hex_to_rgb(base_hex)
    dark = np.clip(base * 0.42, 0.0, 1.0)
    mid_bright = np.clip(base * 1.18 + 0.08, 0.0, 1.0)
    spec = np.clip(base * 0.35 + 0.65, 0.0, 1.0)

    # Slight dark rim base
    ax.add_patch(
        patches.Circle((cx, cy), r, facecolor=dark, edgecolor=dark, lw=0.4, alpha=1.0, zorder=zorder)
    )
    # Layered radial shading approximating 3D Lambertian + specular highlight
    n_layers = 16
    for i in range(n_layers):
        t = i / (n_layers - 1)  # 0 (outer) -> 1 (highlight center)
        ri = r * (0.985 * (1.0 - t) + 0.14 * t)
        ox = cx - r * 0.28 * t
        oy = cy + r * 0.30 * t
        if t < 0.55:
            u = t / 0.55
            col = dark * (1 - u) + base * u
        elif t < 0.85:
            u = (t - 0.55) / 0.30
            col = base * (1 - u) + mid_bright * u
        else:
            u = (t - 0.85) / 0.15
            col = mid_bright * (1 - u) + spec * u
        ax.add_patch(
            patches.Circle((ox, oy), ri, facecolor=col, edgecolor="none", zorder=zorder + 0.01 * i)
        )


def _draw_lattice(ax, colors):
    ax.set_xlim(-1.42, 1.42)
    ax.set_ylim(-1.42, 1.62)
    ax.set_aspect("equal")
    ax.axis("off")

    # Outer hexagon (alternating purple and orange large atoms)
    r_outer = 0.98
    outer_angles_deg = [90, 150, 210, 270, 330, 30]
    outer_pts = [
        (r_outer * np.cos(np.deg2rad(a)), r_outer * np.sin(np.deg2rad(a)))
        for a in outer_angles_deg
    ]

    # Thick gray bonds for outer layer
    for i in range(6):
        x0, y0 = outer_pts[i]
        x1, y1 = outer_pts[(i + 1) % 6]
        ax.plot([x0, x1], [y0, y1], color="#A8A8A8", lw=7.0, solid_capstyle="round", zorder=1.0)
        ax.plot([x0, x1], [y0, y1], color="#CFCFCF", lw=3.8, solid_capstyle="round", zorder=1.1)

    # Outer spheres
    for i, (px, py) in enumerate(outer_pts):
        col = colors["purple_sphere"] if i % 2 == 0 else colors["orange_sphere"]
        _draw_glossy_sphere(ax, px, py, 0.30, col, zorder=2.0 + 0.05 * i)

    # Inner twisted black hexagon (rotated ~26 deg CCW)
    r_inner = 0.67
    twist_deg = 26.0
    inner_angles_deg = [a + twist_deg for a in [90, 150, 210, 270, 330, 30]]
    inner_pts = [
        (r_inner * np.cos(np.deg2rad(a)), r_inner * np.sin(np.deg2rad(a)) - 0.02)
        for a in inner_angles_deg
    ]

    # Black bonds for inner ring
    for i in range(6):
        x0, y0 = inner_pts[i]
        x1, y1 = inner_pts[(i + 1) % 6]
        ax.plot([x0, x1], [y0, y1], color="#181818", lw=4.3, solid_capstyle="round", zorder=4.0)
        ax.plot([x0, x1], [y0, y1], color="#3A3A3A", lw=1.4, solid_capstyle="round", zorder=4.1)

    # Inner glossy black spheres
    for i, (px, py) in enumerate(inner_pts):
        _draw_glossy_sphere(ax, px, py, 0.145, "#262626", zorder=5.0 + 0.02 * i)

    # Dashed orientation lines (vertical magenta + tilted gray/black)
    def _draw_outlined_dashes(angle_deg, inner_col, outer_col, length=1.54, n_dash=6):
        rad = np.deg2rad(angle_deg)
        dx, dy = np.cos(rad), np.sin(rad)
        t_starts = np.linspace(0.02, length - 0.16, n_dash)
        dash_len = (t_starts[1] - t_starts[0]) * 0.56
        for t0 in t_starts:
            t1 = t0 + dash_len
            xs = [t0 * dx, t1 * dx]
            ys = [t0 * dy, t1 * dy]
            ax.plot(xs, ys, color=outer_col, lw=4.6, solid_capstyle="round", zorder=7.0)
            ax.plot(xs, ys, color=inner_col, lw=2.3, solid_capstyle="round", zorder=7.1)

    _draw_outlined_dashes(90.0, colors["dash_accent"], "#2A0A2A", length=1.54, n_dash=6)
    _draw_outlined_dashes(90.0 + twist_deg, "#D6D6D6", "#141414", length=1.54, n_dash=6)


def _band_curves_K(kx):
    # Centered arch mimicking trigonal-warped bilayer valence band with Ising SOC splitting
    # Slight momentum-dependent shift so blue sits slightly right of pink on the right slope
    u = kx + 0.0108
    up = u + 0.00025
    ub = u - 0.00065

    def _profile(uu):
        return (
            -7.52
            - 3.92 * (uu / 0.0298) ** 4
            - 0.20 * (uu / 0.0298) ** 2
            + 1.18 * np.exp(-((uu + 0.0132) / 0.0092) ** 2)
            + 0.22 * np.exp(-((uu - 0.0098) / 0.0095) ** 2)
        )

    split = 0.20 * np.clip(1.0 - 0.55 * (u / 0.032) ** 2, 0.25, 1.0)
    return _profile(up) + split, _profile(ub) - split


def _synthesize_landau_fan(nx=720, ny=420):
    x = np.linspace(-8.0, -1.0, nx)
    b = np.linspace(0.006, 1.0, ny)
    X, B = np.meshgrid(x, b)
    absX = -X

    # Smooth zero-field resistance background:
    # Royal blue on left (-8..-3.5), pale periwinkle/white transition around -2.3,
    # warm salmon-coral dome at (-1.4.. -1.0, 0..0.3), deep maroon only right at x ~ -1.0
    r_bg = (
        0.10
        + 0.08 * np.exp(-((absX - 3.6) / 2.6) ** 2) * (1.0 - 0.35 * B)
        + 0.44 * np.exp(-((absX - 1.25) / 1.18) ** 2) * np.exp(-((B - 0.06) / 0.38) ** 2)
        + 0.32 * np.exp(-((absX - 0.88) / 0.36) ** 2) * np.exp(-((B - 0.04) / 0.42) ** 2)
        + 0.25 * np.exp(-((absX - 1.48) / 0.92) ** 2) * np.exp(-((B - 0.44) / 0.46) ** 2)
    )
    # Gently lift background slightly upward in B on left half so cobalt rays stand out cleanly
    r_bg += 0.05 * np.clip((B - 0.15) / 0.85, 0.0, 1.0) * np.exp(-((absX - 5.0) / 4.0) ** 2)

    # Two Ising-spin-split Landau fans (|lambda_I| ~ 0.4 meV) radiating from x ~ 0, B ~ 0
    # Period matched to reference (~3.3-3.6 rays per unit density at B = 1.0 T)
    d_base = 0.295
    delta_n = 0.085 + 0.012 * absX
    inv_b = 1.0 / (B + 0.014)

    # Smooth Dingle damping so oscillations grow naturally with B
    damp1 = np.exp(-0.20 / (B + 0.055))
    damp2 = np.exp(-0.42 / (B + 0.065))

    n_eff = np.maximum(absX - 0.04, 0.0)
    phi1 = 2.0 * np.pi * (n_eff + delta_n) / d_base * inv_b
    phi2 = 2.0 * np.pi * (n_eff - delta_n) / d_base * inv_b
    # Secondary weaker fan giving diagonal orange/white/blue diamond breaks on the right
    phi_sec = 2.0 * np.pi * (n_eff + 0.06) / (d_base * 0.84) * inv_b + 0.70

    # Smooth main SdH oscillation + gentle 2nd harmonic + crossing beat on right
    osc_main = 0.55 * np.cos(phi1) + 0.45 * np.cos(phi2)
    osc_h2 = 0.26 * (damp2 / (damp1 + 1e-6)) * 0.5 * (np.cos(2.0 * phi1) + np.cos(2.0 * phi2))
    right_weight = np.exp(-((absX - 1.40) / 1.15) ** 2) * np.clip((B - 0.22) / 0.50, 0.0, 1.0)
    osc_cross = 0.36 * np.cos(phi_sec) * right_weight

    # Gentle broad ray modulation across the full field range (matches bright/dark blue sectors)
    broad_mod = 0.095 * damp1 * np.cos(2.0 * np.pi * (absX - 0.12) / 0.92 * inv_b)

    # Amplitude envelope: soft royal-blue/periwinkle rays on left, crisp orange/white/blue fingers on right
    amp_left = 0.175 * (0.50 + 0.50 * np.exp(-((absX - 3.8) / 3.8) ** 2))
    amp_right = 0.34 * np.exp(-((absX - 1.45) / 1.18) ** 2) * np.clip((B - 0.05) / 0.42, 0.0, 1.0)
    # Keep clear visible rays sweeping across the bottom-right salmon dome
    dome_rays = 0.085 * np.exp(-((absX - 1.45) / 0.85) ** 2) * np.exp(-((B - 0.14) / 0.18) ** 2)
    amp = damp1 * (amp_left + amp_right) + dome_rays

    # Moderate sharpness (smooth rays, avoiding overly spiky hairlines)
    raw_osc = osc_main + 0.42 * osc_h2 + osc_cross
    sharpness = 0.55 + 0.85 * right_weight
    shaped_osc = np.tanh(raw_osc * sharpness) / np.tanh(sharpness)

    r_xx = r_bg + amp * shaped_osc + broad_mod

    # Subtle broken orange-red island accents in upper-right quantum Hall regime
    qhe_env = np.exp(-((absX - 1.42) / 0.72) ** 2) * np.clip((B - 0.32) / 0.45, 0.0, 1.0)
    r_xx += 0.16 * qhe_env * (osc_main ** 2) * np.sign(osc_main)

    # Deep navy quantum Hall pocket right along the far-right top edge (x ~ -1.0, B > 0.6)
    edge_mask = np.clip((absX - 1.03) / 0.28, 0.0, 1.0)
    edge_osc = np.cos(2.0 * np.pi * (absX + 0.06) / 0.30 * inv_b)
    r_xx = r_xx - 0.30 * (1.0 - edge_mask) * np.clip((B - 0.58) / 0.32, 0.0, 1.0) * (0.55 + 0.45 * edge_osc)

    # Tiny deterministic experimental grain
    rng = np.random.default_rng(428)
    r_xx += rng.normal(0.0, 0.003, size=r_xx.shape)
    r_xx = np.clip(r_xx, 0.0, 1.0)
    return x, b, r_xx


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio 885 / 746 = 1.186
    fig = plt.figure(figsize=(8.85, 7.46), facecolor="#FFFFFF")

    # Panel labels (bold lowercase matching Nature style)
    fig.text(0.044, 0.905, "d", fontsize=17, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.044, 0.532, "g", fontsize=17, fontweight="bold", color="#000000", ha="left", va="bottom")

    # 1. Top-left crystal lattice schematic
    ax_lat = fig.add_axes([0.042, 0.646, 0.228, 0.268])
    _draw_lattice(ax_lat, colors)

    # 2. Top-right K and K' band structure plots (broken x-axis sharing y-axis)
    ax_k = fig.add_axes([0.382, 0.674, 0.212, 0.218])
    ax_kp = fig.add_axes([0.622, 0.674, 0.212, 0.218])

    kx_k = np.linspace(-0.048, 0.024, 400)
    ek_pink, ek_blue = _band_curves_K(kx_k)
    ax_k.plot(kx_k, ek_pink, color=colors["pink"], lw=2.3, solid_capstyle="round", zorder=3)
    ax_k.plot(kx_k, ek_blue, color=colors["blue"], lw=2.3, solid_capstyle="round", zorder=2.8)
    ax_k.axhline(-8.65, xmin=0.05, xmax=0.98, color="#111111", lw=1.05, ls=(0, (3.2, 2.4)), zorder=1.5)

    kx_kp = -kx_k[::-1]
    ekp_blue = ek_pink[::-1]
    ekp_pink = ek_blue[::-1]
    ax_kp.plot(kx_kp, ekp_blue, color=colors["blue"], lw=2.3, solid_capstyle="round", zorder=3)
    ax_kp.plot(kx_kp, ekp_pink, color=colors["pink"], lw=2.3, solid_capstyle="round", zorder=2.8)
    ax_kp.axhline(-8.65, xmin=0.02, xmax=0.95, color="#111111", lw=1.05, ls=(0, (3.2, 2.4)), zorder=1.5)

    # Style K subplot
    ax_k.set_xlim(-0.050, 0.025)
    ax_k.set_ylim(-11.4, -5.4)
    ax_k.set_xticks([-0.05, 0.0])
    ax_k.set_xticklabels(["−0.05", "0"], fontsize=13.5)
    ax_k.set_yticks([-10, -6])
    ax_k.set_yticklabels(["−10", "−6"], fontsize=13.5)
    ax_k.tick_params(axis="both", length=4.5, width=1.1, pad=5)
    ax_k.spines["top"].set_visible(False)
    ax_k.spines["right"].set_visible(False)
    ax_k.spines["left"].set_linewidth(1.1)
    ax_k.spines["bottom"].set_linewidth(1.1)
    ax_k.set_ylabel("能量 (meV)", fontsize=14, labelpad=8)
    ax_k.text(-0.011, -9.95, "K", fontsize=14.5, ha="center", va="center", color="#111111")

    # Style K' subplot
    ax_kp.set_xlim(-0.025, 0.050)
    ax_kp.set_ylim(-11.4, -5.4)
    ax_kp.set_xticks([0.0, 0.05])
    ax_kp.set_xticklabels(["0", "0.05"], fontsize=13.5)
    ax_kp.set_yticks([])
    ax_kp.tick_params(axis="x", length=4.5, width=1.1, pad=5)
    ax_kp.spines["top"].set_visible(False)
    ax_kp.spines["right"].set_visible(False)
    ax_kp.spines["left"].set_visible(False)
    ax_kp.spines["bottom"].set_linewidth(1.1)
    ax_kp.text(0.011, -9.95, r"K$'$", fontsize=14.5, ha="center", va="center", color="#111111")

    # Shared x-axis label centered beneath K and K'
    fig.text(0.608, 0.608, r"$k_x$ ($\mathrm{a}^{-1}$)", fontsize=14.5, ha="center", va="center", color="#000000")

    # 3. Bottom panel g: 2D magnetic field vs density resistance Landau fan heatmap
    ax_hm = fig.add_axes([0.165, 0.104, 0.692, 0.425])
    x_hm, b_hm, r_xx = _synthesize_landau_fan(nx=720, ny=420)

    im = ax_hm.imshow(
        r_xx,
        origin="lower",
        aspect="auto",
        extent=[x_hm[0], x_hm[-1], b_hm[0], b_hm[-1]],
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )

    ax_hm.set_xlim(-8.0, -1.0)
    ax_hm.set_ylim(0.0, 1.0)
    ax_hm.set_xticks([-8, -7, -6, -5, -4, -3, -2, -1])
    ax_hm.set_xticklabels(["−8", "−7", "−6", "−5", "−4", "−3", "−2", "−1"], fontsize=13.5)
    ax_hm.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_hm.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=13.5)
    ax_hm.tick_params(axis="both", length=4.5, width=1.1, pad=5)
    for sp in ax_hm.spines.values():
        sp.set_linewidth(1.1)
        sp.set_color("#111111")

    ax_hm.set_ylabel(r"垂直磁场 $B_\perp$ (T)", fontsize=14, labelpad=6)
    ax_hm.text(
        -7.82,
        0.935,
        r"$|\lambda_{\mathrm{I}}| \approx 0.4\ \mathrm{meV}$",
        color="#FFFFFF",
        fontsize=14,
        ha="left",
        va="top",
        zorder=6,
    )

    # Floating colorbar on right of heatmap matching reference proportions & non-overlapping label
    cax = fig.add_axes([0.873, 0.285, 0.027, 0.228])
    cbar = fig.colorbar(im, cax=cax)
    cbar.outline.set_linewidth(1.0)
    cbar.outline.set_edgecolor("#111111")
    cbar.set_ticks([0.28, 0.96])
    cbar.set_ticklabels(["0", "1"])
    cbar.ax.tick_params(labelsize=13.5, length=3.8, width=1.0, pad=4)
    # Place colorbar label with generous horizontal clearance from tick labels
    fig.text(
        0.964,
        0.262,
        r"纵向电阻 $R_{xx}$ (k$\Omega$)",
        fontsize=13.5,
        rotation=90,
        ha="center",
        va="center",
        color="#000000",
    )

    # Save with exact bounding canvas preserving aspect ratio
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
