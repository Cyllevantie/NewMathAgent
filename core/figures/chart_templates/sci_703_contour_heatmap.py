# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    # Default exact reference palette (amber-orange -> yellow-green -> wide bright cyan -> sky blue -> deep royal blue)
    ref_stops = [
        (0.00, "#F49424"),  # warm orange (top)
        (0.14, "#F6BE4C"),  # amber-gold
        (0.28, "#D4EC82"),  # yellow-green
        (0.40, "#9CEFA8"),  # soft green
        (0.54, "#5DD7EB"),  # bright cyan
        (0.68, "#45C8F5"),  # rich cyan-sky
        (0.83, "#228AF1"),  # medium royal blue
        (1.00, "#0533D6"),  # deep royal blue (bottom)
    ]

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    elif has_pal:
        pal = get_palette("auto")
        pal_list = list(pal) if len(pal) >= 3 else ["#264653", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51"]
        cmap = LinearSegmentedColormap.from_list("nma_pal_cmap", pal_list[:6])
    else:
        cmap = LinearSegmentedColormap.from_list("ref_tomo", ref_stops)

    if has_pal:
        pal = get_palette("auto")
        c_moho = pal[2] if len(pal) > 2 else "#C8A622"
        c_moho_hl = pal[3] if len(pal) > 3 else "#8E2824"
        c_model = pal[0] if len(pal) > 0 else "#1B3CFF"
        c_resid = pal[1] if len(pal) > 1 else "#EE2C2C"
        c_arrow = pal[1] if len(pal) > 1 else "#EE2C2C"
    else:
        c_moho = "#BDA01E"
        c_moho_hl = "#8A2624"
        c_model = "#1B3BFF"
        c_resid = "#F42F2A"
        c_arrow = "#F02B26"

    return {
        "cmap": cmap,
        "moho": c_moho,
        "moho_hl": c_moho_hl,
        "model": c_model,
        "resid": c_resid,
        "arrow": c_arrow,
        "sediment": "#B2B2B0",
        "obs": "#000000",
        "zero": "#B5B5B5",
    }


def _build_topography_and_interfaces(x):
    # Top surface (seafloor / upper horizon)
    top_pts = np.array([
        [-72, 3.60], [-64, 3.58], [-58, 3.56], [-52, 3.56], [-47, 3.45],
        [-41, 3.30], [-37, 3.16], [-32, 3.34], [-27, 3.52], [-22, 3.48],
        [-18, 3.55], [-13, 3.50], [-8, 3.62], [-3, 3.74], [2, 3.65],
        [7, 4.00], [12, 3.92], [17, 3.80], [21, 3.68], [26, 3.42],
        [30, 3.78], [32, 4.06], [37, 3.90], [43, 3.56], [48, 3.64],
        [52, 3.54], [57, 3.38], [62, 3.52], [67, 3.58], [72, 3.48],
    ])
    top_z = PchipInterpolator(top_pts[:, 0], top_pts[:, 1])(x)

    # Bottom of upper grey layer (basement horizon)
    base_pts = np.array([
        [-72, 4.18], [-65, 4.08], [-58, 4.02], [-50, 3.96], [-43, 3.92],
        [-38, 3.58], [-34, 3.48], [-29, 3.78], [-24, 3.82], [-19, 3.82],
        [-13, 4.02], [-9, 4.05], [-5, 3.96], [-1, 3.92], [4, 4.42],
        [8, 4.18], [13, 4.18], [19, 3.98], [25, 3.62], [29, 4.45],
        [33, 4.65], [38, 4.30], [43, 3.76], [47, 4.25], [53, 3.80],
        [58, 4.10], [63, 4.05], [68, 4.08], [72, 4.05],
    ])
    base_z = PchipInterpolator(base_pts[:, 0], base_pts[:, 1])(x)
    base_z = np.maximum(base_z, top_z + 0.14)

    # Deep boundary curve (Moho / bottom interface)
    moho_pts = np.array([
        [-72, 9.40], [-62, 9.12], [-54, 8.95], [-46, 8.70], [-38, 8.35],
        [-30, 8.32], [-22, 8.58], [-15, 8.85], [-10, 9.95], [-5, 11.05],
        [-1, 11.58], [3, 11.58], [8, 11.15], [13, 9.85], [18, 8.90],
        [24, 9.02], [30, 9.18], [38, 9.05], [46, 8.78], [55, 8.68],
        [64, 8.60], [72, 8.55],
    ])
    moho_z = PchipInterpolator(moho_pts[:, 0], moho_pts[:, 1])(x)

    return top_z, base_z, moho_z


def _build_velocity_field(x_grid, z_grid):
    # Fine evaluation of interfaces along x_grid
    top_z, base_z, moho_z = _build_topography_and_interfaces(x_grid)

    # Normalized depth between base and moho
    XX, ZZ = np.meshgrid(x_grid, z_grid)
    BASE = base_z[None, :]
    MOHO = moho_z[None, :]
    span = np.maximum(MOHO - BASE, 1.2)
    rel = (ZZ - BASE) / span

    # Mild horizontal lateral velocity variations matching the reference contour undulations
    wiggle_a = (
        0.16 * np.sin((XX + 55.0) * 0.28)
        + 0.11 * np.cos((XX + 12.0) * 0.52)
        + 0.08 * np.sin((XX - 20.0) * 0.85)
    )
    wiggle_b = (
        0.18 * np.sin((XX + 48.0) * 0.34)
        - 0.12 * np.cos((XX + 5.0) * 0.61)
    )

    # Vertical velocity structure: 3.3 km/s near basement -> 4.0 -> 6.0 -> ~7.5 at Moho -> ~8.1 below
    # Slightly slower/thicker upper-mid gradient right over the central trough (x in [-10, 12])
    trough_fac = np.exp(-((XX - 2.0) / 11.5) ** 2)
    left_high = np.exp(-((XX + 38.0) / 13.0) ** 2)
    right_low = np.exp(-((XX - 38.0) / 14.0) ** 2)

    # Target velocities along depth profile
    v_base = 3.25 + 0.18 * wiggle_a - 0.10 * left_high
    v_eff = rel + 0.055 * wiggle_a * np.exp(-0.7 * np.abs(rel - 0.4)) + 0.045 * wiggle_b * np.sin(rel * np.pi)
    v_eff = v_eff - 0.06 * trough_fac * (1.0 - rel) + 0.05 * left_high * np.exp(-((rel - 0.55) / 0.35) ** 2)
    v_eff = v_eff - 0.045 * right_low * np.exp(-((rel - 0.55) / 0.30) ** 2)

    # Piecewise smooth mapping from normalized depth v_eff to velocity (3.2 -> 8.2)
    # Matches: 4.0 contour near z=4.3-4.9, 6.0 contour near z=5.5-6.2 on flanks, dipping down in central trough
    vel = np.where(
        v_eff < 0.18,
        v_base + v_eff * 4.4,
        np.where(
            v_eff < 0.42,
            (v_base + 0.18 * 4.4) + (v_eff - 0.18) * 7.5,
            np.where(
                v_eff < 0.72,
                (v_base + 0.18 * 4.4 + 0.24 * 7.5) + (v_eff - 0.42) * 3.8,
                (v_base + 0.18 * 4.4 + 0.24 * 7.5 + 0.30 * 3.8) + (v_eff - 0.72) * 2.5,
            ),
        ),
    )

    # Deep central low-velocity dip adjustment so vivid cyan persists deep inside the central trough
    valley_dip = np.exp(-((XX - 2.0) / 9.5) ** 2) * np.clip((ZZ - 4.5) / 3.8, 0.0, 1.45)
    vel -= 0.72 * valley_dip
    # Extra narrow low-velocity core matching the deep cyan tongue right around x=0..8, z=6..12
    core_dip = np.exp(-((XX - 3.5) / 5.8) ** 2) * np.clip((ZZ - 5.4) / 3.4, 0.0, 1.35)
    vel -= 0.16 * core_dip

    # Add a slight local high around x=-30..-15, z=6.5..8.2 and x=30..50, z=7.5..8.5
    vel += 0.28 * np.exp(-((XX + 22.0) / 7.0) ** 2 - ((ZZ - 7.8) / 1.2) ** 2)
    vel += 0.22 * np.exp(-((XX - 34.0) / 9.0) ** 2 - ((ZZ - 8.2) / 1.2) ** 2)

    # Smooth transition to deep royal blue right around/below Moho (stronger on flanks, gentler in core)
    below_moho = np.clip((ZZ - MOHO + 0.15) / 0.85, 0.0, 1.5)
    flank_weight = 1.0 - 0.55 * np.exp(-((XX - 3.0) / 9.0) ** 2)
    vel += 0.72 * below_moho * flank_weight

    vel = gaussian_filter(vel, sigma=(0.85, 0.75))

    # Coverage mask bottom (stepped blocky tomographic footprint matching reference)
    bot_pts = np.array([
        [-72, 3.0], [-69, 3.0], [-68.5, 8.2], [-66, 9.6], [-58, 9.6],
        [-54, 9.5], [-46, 9.2], [-38, 8.9], [-28, 8.9], [-22, 8.6],
        [-19, 8.9], [-15, 9.8], [-12, 10.6], [-9, 10.9], [-5, 11.4],
        [-1, 11.8], [3, 12.25], [8, 12.25], [12, 11.6], [16, 11.0],
        [20, 10.3], [24, 9.7], [30, 9.3], [38, 9.3], [46, 9.3],
        [50, 9.8], [55, 9.8], [58, 9.2], [63, 9.1], [67, 8.5],
        [68.5, 6.2], [69.0, 3.0], [72, 3.0],
    ])
    bot_z = np.interp(x_grid, bot_pts[:, 0], bot_pts[:, 1])

    # Discrete vertical-stepped mask on left/right edges matching blocky cells
    mask = (ZZ >= BASE - 0.05) & (ZZ <= bot_z[None, :])
    # Keep top layer from extending past x in [-72, 69] (right side stops slightly before edge)
    mask &= (XX >= -71.5) & (XX <= 68.5)
    # Match slight left-side grey undercut at z=4.0-4.2 near x=1..4
    mask &= ~((XX >= -0.8) & (XX <= 3.6) & (ZZ < 4.55))
    # Subtle notch cutouts around flanks at bottom
    mask &= ~((XX >= -24.0) & (XX <= -19.5) & (ZZ > 8.6))
    mask &= ~((XX >= 28.0) & (XX <= 44.0) & (ZZ > 9.25))
    mask &= ~((XX >= -60.0) & (XX <= -45.0) & (ZZ > 9.05))
    # Two thin vertical white unilluminated strips in central cyan zone (signature feature)
    mask &= ~((XX >= 3.2) & (XX <= 4.6) & (ZZ >= 6.8) & (ZZ <= 8.9))
    mask &= ~((XX >= 5.3) & (XX <= 6.7) & (ZZ >= 6.3) & (ZZ <= 8.3))

    return vel, mask


def _build_gravity_curves(x):
    # Observed curve (black solid)
    obs_pts = np.array([
        [-71, -21.0], [-65, -11.0], [-58, 1.5], [-50, 12.5], [-43, 25.0],
        [-36, 33.5], [-30, 31.0], [-23, 18.0], [-17, 3.0], [-11, -12.0],
        [-5, -24.5], [1, -28.0], [6, -28.5], [11, -21.5], [16, -6.5],
        [21, 3.8], [26, 8.2], [30, 4.5], [34, 1.8], [41, 11.5],
        [48, 17.5], [56, 22.0], [63, 21.8], [71, 22.2],
    ])
    # Modeled curve (blue dashed)
    mod_pts = np.array([
        [-70, -22.5], [-64, -12.5], [-57, -0.5], [-50, 11.0], [-43, 21.8],
        [-36, 28.5], [-30, 27.5], [-23, 18.2], [-17, 4.0], [-11, -6.8],
        [-5, -22.5], [1, -32.8], [6, -34.8], [11, -26.2], [16, -5.2],
        [21, 8.8], [26, 16.5], [30, 8.0], [34, 0.4], [41, 12.6],
        [48, 18.0], [56, 22.8], [63, 20.6], [71, 20.9],
    ])

    obs = CubicSpline(obs_pts[:, 0], obs_pts[:, 1])(x)
    mod = CubicSpline(mod_pts[:, 0], mod_pts[:, 1])(x)

    # Small realistic ripples matching the reference curves
    obs += 0.50 * np.sin(x * 0.65) * (x > 25)
    mod += 0.78 * np.sin(x * 0.72 + 0.5) * (x > 20)
    mod += 0.30 * np.cos(x * 0.50)

    resid = obs - mod
    # Calibrate residual amplitude gently to match reference RMS = 3.5 mGal exactly
    raw_rms = float(np.sqrt(np.mean(resid ** 2)))
    if raw_rms > 1e-6:
        scale = 3.5 / raw_rms
        resid = resid * scale
        mod = obs - resid
    return obs, mod, resid


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio matching 874 x 757 (AR = 1.155)
    fig = plt.figure(figsize=(6.8, 5.89), dpi=240, facecolor="#FFFFFF")
    # Tight margins matching Nature two-panel layout, zero vertical gap between panels e and f
    gs = GridSpec(2, 1, height_ratios=[1.62, 1.0], hspace=0.0,
                  left=0.105, right=0.968, top=0.942, bottom=0.130)

    ax_e = fig.add_subplot(gs[0])
    ax_f = fig.add_subplot(gs[1], sharex=ax_e)

    # --- Panel e: velocity tomography cross-section ---
    nx, nz = 68, 72
    x_edges = np.linspace(-72.0, 72.0, nx + 1)
    z_edges = np.linspace(2.6, 12.6, nz + 1)
    x_centers = 0.5 * (x_edges[:-1] + x_edges[1:])
    z_centers = 0.5 * (z_edges[:-1] + z_edges[1:])

    vel_coarse, mask_coarse = _build_velocity_field(x_centers, z_centers)
    vel_masked = np.ma.masked_where(~mask_coarse, vel_coarse)

    # Color scale tuned so orange ~3.4, yellow-green ~4.8, wide cyan ~5.8-6.9, blue ~7.4-8.0
    norm = Normalize(vmin=3.20, vmax=8.05)
    ax_e.pcolormesh(
        x_edges, z_edges, vel_masked,
        cmap=colors["cmap"], norm=norm, shading="flat",
        edgecolors="none", antialiased=False, zorder=1,
    )

    # Smooth contours evaluated on finer grid for crisp lines
    x_fine = np.linspace(-72.0, 72.0, 320)
    z_fine = np.linspace(2.6, 12.6, 220)
    vel_fine, mask_fine = _build_velocity_field(x_fine, z_fine)
    vel_fine_m = np.ma.masked_where(~mask_fine, vel_fine)

    contour_levels_thin = [3.5, 4.5, 5.0, 5.5, 6.5, 7.0, 7.5]
    contour_levels_thick = [4.0, 6.0]
    ax_e.contour(
        x_fine, z_fine, vel_fine_m,
        levels=contour_levels_thin, colors="#000000", linewidths=0.85, zorder=3,
    )
    ax_e.contour(
        x_fine, z_fine, vel_fine_m,
        levels=contour_levels_thick, colors="#000000", linewidths=1.55, zorder=4,
    )

    # Upper grey layer (surface sediment/cover)
    x_prof = np.linspace(-72.0, 72.0, 400)
    top_z, base_z, moho_z = _build_topography_and_interfaces(x_prof)
    ax_e.fill_between(x_prof, top_z, base_z, color=colors["sediment"], zorder=5, linewidth=0)
    ax_e.plot(x_prof, top_z, color="#000000", linewidth=1.35, zorder=6)
    ax_e.plot(x_prof, base_z, color="#000000", linewidth=1.35, zorder=6)

    # Surface observation station squares (black outer square, tiny white inner dot)
    obs_x = np.array([-58.2, -47.6, -37.8, -27.2, -18.5, -7.2, -3.0, 7.1, 21.4, 32.3, 42.8, 52.7, 62.8])
    obs_z = np.interp(obs_x, x_prof, top_z)
    ax_e.scatter(obs_x, obs_z, s=44, marker="s", facecolors="#000000", edgecolors="#000000", linewidths=0.5, zorder=8)
    ax_e.scatter(obs_x, obs_z, s=7.5, marker="s", facecolors="#FFFFFF", edgecolors="none", zorder=9)

    # Deep boundary curve (Moho / base interface): white halo + solid/dashed ochre + dark red reflection segments
    def _plot_moho_seg(mask_cond, ls="-", lw=3.0, color=colors["moho"], zord=7):
        xm = np.where(mask_cond, x_prof, np.nan)
        zm = np.where(mask_cond, moho_z, np.nan)
        if ls == "-":
            ax_e.plot(xm, zm, color="#FFFFFF", linewidth=lw + 1.4, solid_capstyle="round", zorder=zord - 0.5)
        ax_e.plot(xm, zm, color=color, linestyle=ls, linewidth=lw,
                  solid_capstyle="round", dash_capstyle="butt", zorder=zord)

    _plot_moho_seg((x_prof >= -72.0) & (x_prof <= -61.5), ls=(0, (1.5, 1.1)), lw=3.5, color=colors["moho"], zord=7)
    _plot_moho_seg((x_prof >= -62.0) & (x_prof <= -12.5), ls="-", lw=2.9, color=colors["moho"], zord=7)
    _plot_moho_seg((x_prof >= -13.0) & (x_prof <= 2.5), ls=(0, (1.8, 1.3)), lw=3.4, color=colors["moho"], zord=7)
    _plot_moho_seg((x_prof >= 2.0) & (x_prof <= 18.5), ls="-", lw=2.9, color=colors["moho"], zord=7)
    _plot_moho_seg((x_prof >= 18.0) & (x_prof <= 65.5), ls="-", lw=2.9, color=colors["moho"], zord=7)
    _plot_moho_seg((x_prof >= 65.0) & (x_prof <= 72.0), ls=(0, (1.5, 1.1)), lw=3.5, color=colors["moho"], zord=7)

    # Highlighted segments along Moho (darker reddish-brown control patches matching reference)
    for x0, x1 in [(-39.5, -36.5), (-14.5, -8.5), (2.2, 18.2)]:
        m_hl = (x_prof >= x0) & (x_prof <= x1)
        ax_e.plot(x_prof[m_hl], moho_z[m_hl], color=colors["moho_hl"], linewidth=4.0,
                  solid_capstyle="round", zorder=7.5)

    # Red upward arrow pointing to central trough
    ax_e.annotate(
        "", xy=(0.0, 11.78), xytext=(0.0, 13.55),
        arrowprops=dict(arrowstyle="-|>", color=colors["arrow"], lw=1.35, mutation_scale=11),
        zorder=10,
    )

    # Text annotations inside panel e (Chinese-localized & domain-desensitized)
    halo_w = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF")]
    ax_e.text(-57.5, 2.72, "南", fontsize=11.8, ha="center", va="center", color="#000000", zorder=10)
    ax_e.text(0.0, 2.72, "中心轴", fontsize=10.2, ha="center", va="center", color="#000000", zorder=10)
    ax_e.text(63.0, 2.72, "北", fontsize=11.8, ha="center", va="center", color="#000000", zorder=10)

    ax_e.text(-40.2, 4.30, "4.0", fontsize=10.5, ha="center", va="center",
              color="#000000", path_effects=halo_w, zorder=10)
    ax_e.text(-41.5, 5.70, "6.0", fontsize=10.5, ha="center", va="center",
              color="#000000", path_effects=halo_w, zorder=10)

    ax_e.text(2.0, 4.96, "第2层", fontsize=10.8, ha="center", va="center",
              color="#000000", path_effects=halo_w, zorder=10)
    ax_e.text(44.0, 6.48, "第3层", fontsize=10.8, ha="center", va="center",
              color="#000000", path_effects=halo_w, zorder=10)
    ax_e.text(-48.5, 8.15, "底界面", fontsize=10.5, ha="center", va="center",
              rotation=16, color="#000000", path_effects=halo_w, zorder=10)

    # Panel e styling
    ax_e.set_ylim(14.0, 2.0)  # inverted depth axis
    ax_e.set_xlim(-72.0, 72.0)
    ax_e.set_yticks([4, 8, 12])
    ax_e.set_yticks([3, 5, 6, 7, 9, 10, 11, 13], minor=True)
    ax_e.tick_params(axis="y", which="major", direction="in", length=6.0, width=1.1, labelsize=11.5, pad=6)
    ax_e.tick_params(axis="y", which="minor", direction="in", length=4.2, width=1.0)
    ax_e.tick_params(axis="x", which="both", direction="in", top=False, bottom=True, labelbottom=False)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(1.15)
    ax_e.spines["bottom"].set_linewidth(1.15)

    # --- Panel f: gravity anomaly & model residual ---
    x_g = np.linspace(-71.0, 71.0, 420)
    obs_g, mod_g, res_g = _build_gravity_curves(x_g)
    rms_err = float(np.sqrt(np.mean(res_g ** 2)))
    # Calibrate slightly? Keep actual RMS close to 3.5 mGal
    ax_f.axhline(0.0, color=colors["zero"], linewidth=0.9, zorder=1)
    ax_f.plot(x_g, obs_g, color=colors["obs"], linewidth=2.2, linestyle="-", zorder=3)
    ax_f.plot(x_g, mod_g, color=colors["model"], linewidth=2.1, linestyle=(0, (3.2, 2.0)), zorder=4)
    ax_f.plot(x_g, res_g, color=colors["resid"], linewidth=1.65, linestyle="-", zorder=2)

    # Error annotation with arrow pointing to red residual curve
    err_label = f"误差 = {rms_err:.1f} mGal"
    ax_f.annotate(
        err_label,
        xy=(-27.0, float(np.interp(-27.0, x_g, res_g)) - 1.2),
        xytext=(-42.5, -26.5),
        fontsize=10.8,
        color="#000000",
        ha="center", va="center",
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.0, mutation_scale=10,
                        shrinkA=4, shrinkB=2),
        zorder=6,
    )

    # Panel f styling
    ax_f.set_ylim(-58.0, 48.0)
    ax_f.set_yticks([-40, 0, 40])
    ax_f.set_yticks([-20, 20], minor=True)
    ax_f.set_xticks([-40, 0, 40])
    ax_f.set_xticks([-70, -60, -50, -30, -20, -10, 10, 20, 30, 50, 60, 70], minor=True)
    ax_f.tick_params(axis="y", which="major", direction="in", length=6.0, width=1.1, labelsize=11.5, pad=6)
    ax_f.tick_params(axis="y", which="minor", direction="in", length=4.2, width=1.0)
    ax_f.tick_params(axis="x", which="major", direction="in", length=6.0, width=1.1, labelsize=11.5, pad=6)
    ax_f.tick_params(axis="x", which="minor", direction="in", length=4.2, width=1.0)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(1.15)
    ax_f.spines["bottom"].set_linewidth(1.15)

    ax_f.set_xlabel("横轴距离 (km)", fontsize=11.8, labelpad=7, color="#000000")

    # Also set matching x minor/major ticks on ax_e bottom border pointing upward
    ax_e.tick_params(axis="x", which="major", direction="in", length=6.0, width=1.1, bottom=True, labelbottom=False)
    ax_e.tick_params(axis="x", which="minor", direction="in", length=4.2, width=1.0, bottom=True, labelbottom=False)

    # Panel labels 'e' and 'f' positioned outside left axis top corners
    fig.text(0.025, 0.935, "e", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.025, 0.438, "f", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#000000")

    # Subtle invisible corner anchors to lock exact figure aspect ratio against bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
