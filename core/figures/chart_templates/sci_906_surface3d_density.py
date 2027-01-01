# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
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


def _resolve_colors_and_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#0A2EF0", "#F01212", "#742FE9", "#EA9807", "#9A278C"]
        c_blue = pal[0]
        c_red = pal[1]
        c_hex = pal[2]
        c_arrow = pal[1]
        c_quad_l = pal[1]
        c_quad_r = pal[3] if len(pal) > 3 else pal[0]
    else:
        c_blue = "#0829F5"
        c_red = "#F01414"
        c_hex = "#E600B8"
        c_arrow = "#EE1C1C"
        c_quad_l = "#F08080"
        c_quad_r = "#7BC97B"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        # Build a distinct colormap from recolor palette so theme recolor is clearly visible
        p = get_palette("auto")
        stops = ["#FFFFFF"] + list(p[:4])
        if len(stops) < 4:
            stops.append(p[-1])
        cmap = LinearSegmentedColormap.from_list("nma_recolor", stops, N=256)
    else:
        stops = [
            (0.00, "#FFFFFF"),
            (0.06, "#F7F2FC"),
            (0.16, "#CFB2F6"),
            (0.32, "#742FE9"),
            (0.48, "#9A278C"),
            (0.65, "#D52F23"),
            (0.83, "#EA9807"),
            (1.00, "#FFE91E"),
        ]
        cmap = LinearSegmentedColormap.from_list("nature_arpes", stops, N=256)

    return {
        "blue": c_blue,
        "red": c_red,
        "hex": c_hex,
        "arrow": c_arrow,
        "quad_l": c_quad_l,
        "quad_r": c_quad_r,
        "cmap": cmap,
    }


def _project_3d(u, v, w):
    """Weak-perspective projection from normalized (k_x, k_y, E) to 2D display coords."""
    # u = k_x / 0.48 in [-1, 1] (back is +1, front is -1)
    # v = k_y / 0.50 in [-1, 1] (left is -1, right is +1)
    # w = (E + 1.0) / 1.05
    d0 = 6.2
    depth = d0 + 0.58 * u - 0.14 * v
    persp = d0 / depth
    x = (0.94 * v - 0.23 * u) * persp
    y = (1.68 * w + 0.28 * u + 0.08 * v) * persp
    return x, y


def _make_slice_field(kx, ky, energy, rng):
    """Synthesize realistic 2D constant-energy momentum intensity slice."""
    K_X, K_Y = np.meshgrid(kx, ky, indexing="ij")
    noise = gaussian_filter(rng.normal(0.0, 1.0, K_X.shape), sigma=2.6)
    noise = (noise - noise.min()) / (noise.max() - noise.min() + 1e-12)
    fine = gaussian_filter(rng.normal(0.0, 1.0, K_X.shape), sigma=1.1)
    fine = (fine - fine.min()) / (fine.max() - fine.min() + 1e-12)
    bg = 0.03 + 0.13 * (noise ** 1.7) * (0.65 + 0.35 * fine)

    if energy >= -0.1:
        # Tight bright Dirac point at (0, 0)
        sig = np.exp(-(K_X ** 2 / 0.0045 + K_Y ** 2 / 0.0072))
        val = 0.96 * sig + bg * 0.85
    elif energy >= -0.6:
        # Slightly broadened elliptical spot
        r2 = (K_X / 0.075) ** 2 + (K_Y / 0.115) ** 2
        sig = np.exp(-r2)
        halo = 0.24 * np.exp(-((K_X / 0.19) ** 2 + (K_Y / 0.24) ** 2))
        val = 0.94 * sig + halo + bg * 0.95
    elif energy >= -1.1:
        # Crescent Dirac ring warped slightly toward negative k_x (front)
        r = np.sqrt((K_X + 0.008) ** 2 + (K_Y / 1.15) ** 2)
        ring = np.exp(-((r - 0.105) / 0.048) ** 2)
        theta = np.arctan2(K_X + 0.008, K_Y)
        # Bright on front arc (-pi/2) with soft wing to +k_y
        amp = 0.25 + 0.78 * np.exp(-((theta + 1.48) / 1.15) ** 2)
        val = amp * ring + 0.14 * np.exp(-((K_X - 0.01) ** 2 + (K_Y - 0.14) ** 2) / 0.012) + bg
    elif energy >= -1.6:
        # Larger crescent arc with asymmetric bright lobe curving right
        r = np.sqrt((K_X + 0.012) ** 2 + (K_Y / 1.28) ** 2)
        ring = np.exp(-((r - 0.175) / 0.052) ** 2)
        theta = np.arctan2(K_X + 0.012, K_Y)
        amp = 0.16 + 0.82 * np.exp(-((theta + 1.42) / 1.05) ** 2)
        lobe_r = 0.58 * np.exp(-(((K_X + 0.055) / 0.065) ** 2 + ((K_Y - 0.195) / 0.085) ** 2))
        lobe_l = 0.30 * np.exp(-(((K_X + 0.03) / 0.06) ** 2 + ((K_Y + 0.19) / 0.08) ** 2))
        val = amp * ring + lobe_r + lobe_l + bg * 1.05
    else:
        # Bottom slice (E = -2.0 eV): wide ring + left-front intensity + back wing
        r = np.sqrt((K_X + 0.01) ** 2 + (K_Y / 1.35) ** 2)
        ring = np.exp(-((r - 0.265) / 0.060) ** 2)
        theta = np.arctan2(K_X + 0.01, K_Y)
        amp = (
            0.22
            + 0.72 * np.exp(-((theta + 1.35) / 0.85) ** 2)
            + 0.48 * np.exp(-((theta - 1.55) / 0.90) ** 2)
            + 0.35 * np.exp(-((theta + 2.55) / 0.55) ** 2)
        )
        front_edge = 0.32 * np.exp(-(((K_X + 0.36) / 0.075) ** 2 + ((K_Y + 0.34) / 0.14) ** 2))
        val = 0.86 * amp * ring + front_edge + bg * 1.15

    # Soft fade near slice edges so slices sit cleanly on white background
    edge_mask = np.clip((1.0 - (np.abs(kx)[:, None] / 0.48) ** 10), 0.0, 1.0)
    val = np.clip(val * (0.85 + 0.15 * edge_mask), 0.0, 1.0)
    return val


def _draw_panel_a(ax, style, rng):
    ax.set_axis_off()
    u_min, u_max = -1.0, 1.0
    v_min, v_max = -1.0, 1.0
    e_levels = [-2.0, -1.5, -1.0, -0.5, 0.0]
    w_box_min = (-2.0 + 1.0) / 1.05
    w_box_max = (0.30 + 1.0) / 1.05

    # Light gray bounding box back edges (drawn behind slices)
    edge_c = "#CFCFCF"
    back_edges = [
        ((u_max, v_min, w_box_min), (u_max, v_max, w_box_min)),
        ((u_max, v_min, w_box_max), (u_max, v_max, w_box_max)),
        ((u_max, v_min, w_box_min), (u_max, v_min, w_box_max)),
        ((u_max, v_max, w_box_min), (u_max, v_max, w_box_max)),
        ((u_min, v_max, w_box_min), (u_max, v_max, w_box_min)),
        ((u_min, v_max, w_box_max), (u_max, v_max, w_box_max)),
        ((u_min, v_max, w_box_min), (u_min, v_max, w_box_max)),
    ]
    for (u0, v0, w0), (u1, v1, w1) in back_edges:
        px0, py0 = _project_3d(u0, v0, w0)
        px1, py1 = _project_3d(u1, v1, w1)
        ax.plot([px0, px1], [py0, py1], color=edge_c, lw=0.85, zorder=1)

    # Render 5 constant-energy slices from bottom to top
    kx = np.linspace(-0.43, 0.43, 58)
    ky = np.linspace(-0.48, 0.48, 64)
    U, V = np.meshgrid(kx / 0.48, ky / 0.50, indexing="ij")

    for idx, energy in enumerate(e_levels):
        w = (energy + 1.0) / 1.05
        val = _make_slice_field(kx, ky, energy, rng)
        px, py = _project_3d(U, V, np.full_like(U, w))

        # Slight translucent white plane backing for crisp slice silhouette
        zbase = 10 + idx * 10
        corners_u = [u_min, u_max, u_max, u_min]
        corners_v = [v_min, v_min, v_max, v_max]
        cx, cy = _project_3d(np.array(corners_u), np.array(corners_v), np.full(4, w))
        ax.fill(cx, cy, color="#FFFFFF", alpha=0.88, edgecolor="none", zorder=zbase)

        ax.pcolormesh(
            px,
            py,
            val,
            cmap=style["cmap"],
            vmin=0.0,
            vmax=0.98,
            shading="gouraud",
            rasterized=True,
            zorder=zbase + 1,
        )

        # Double parallel integration strip lines along k_y near k_x = 0
        # Dark outer portions fading to lighter gray across the center peak
        v_segs = np.linspace(-0.96, 0.96, 48)
        for u_off in (-0.065, 0.055):
            for s in range(len(v_segs) - 1):
                vm = 0.5 * (v_segs[s] + v_segs[s + 1])
                fade = np.exp(-(vm / 0.14) ** 2)
                gray = int(20 + 185 * fade)
                col = f"#{gray:02X}{gray:02X}{gray:02X}"
                lx0, ly0 = _project_3d(u_off, v_segs[s], w + 0.004)
                lx1, ly1 = _project_3d(u_off, v_segs[s + 1], w + 0.004)
                ax.plot([lx0, lx1], [ly0, ly1], color=col, lw=1.45, solid_capstyle="butt", zorder=zbase + 3)

        # Bottom slice has the dashed gray chevron boundary line
        if idx == 0:
            bu = np.array([-0.52, 0.42, -0.78])
            bv = np.array([-0.96, -0.05, 0.96])
            bx, by = _project_3d(bu, bv, np.full_like(bu, w + 0.008))
            ax.plot(bx, by, color="#787878", ls="--", lw=1.45, dash_capstyle="butt", zorder=zbase + 4)

    # Front / outer axis box edges (clean thin black on bottom/left axes, gray on rest)
    front_gray_edges = [
        ((u_min, v_min, w_box_max), (u_max, v_min, w_box_max)),
        ((u_min, v_min, w_box_max), (u_min, v_max, w_box_max)),
    ]
    for (u0, v0, w0), (u1, v1, w1) in front_gray_edges:
        px0, py0 = _project_3d(u0, v0, w0)
        px1, py1 = _project_3d(u1, v1, w1)
        ax.plot([px0, px1], [py0, py1], color=edge_c, lw=0.85, zorder=80)

    # Solid dark primary 3D axes: vertical energy, front-left k_x, front-right k_y
    axis_lines = [
        ((u_max, v_min, w_box_min), (u_max, v_min, w_box_max)),  # E axis (back-left vertical)
        ((u_min, v_min, w_box_min), (u_max, v_min, w_box_min)),  # k_x axis (bottom-left)
        ((u_min, v_min, w_box_min), (u_min, v_max, w_box_min)),  # k_y axis (bottom-front)
    ]
    for (u0, v0, w0), (u1, v1, w1) in axis_lines:
        px0, py0 = _project_3d(u0, v0, w0)
        px1, py1 = _project_3d(u1, v1, w1)
        ax.plot([px0, px1], [py0, py1], color="#222222", lw=0.95, zorder=82)

    # Energy ticks & labels along vertical axis (u_max, v_min)
    for e_val, e_lbl in [(0.0, "0"), (-0.5, "−0.5"), (-1.0, "−1.0"), (-1.5, "−1.5")]:
        w = (e_val + 1.0) / 1.05
        tx0, ty0 = _project_3d(u_max, v_min, w)
        ax.plot([tx0 - 0.045, tx0], [ty0, ty0], color="#222222", lw=0.9, zorder=83)
        ax.text(tx0 - 0.075, ty0, e_lbl, ha="right", va="center", fontsize=8.2, color="#111111")

    # Energy axis title
    ex_m, ey_m = _project_3d(u_max, v_min, (-0.78 + 1.0) / 1.05)
    ax.text(
        ex_m - 0.34,
        ey_m,
        r"相对能量 $E - E_0$ (eV)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=8.8,
        color="#111111",
    )

    # k_x ticks & labels along (u, v_min, w_box_min)
    for k_val, k_lbl in [(0.4, "0.4"), (0.0, "0"), (-0.4, "−0.4")]:
        uu = k_val / 0.48
        tx0, ty0 = _project_3d(uu, v_min, w_box_min)
        ax.plot([tx0 - 0.045, tx0], [ty0 - 0.015, ty0], color="#222222", lw=0.9, zorder=83)
        ax.text(tx0 - 0.075, ty0 - 0.025, k_lbl, ha="right", va="center", fontsize=8.0, color="#111111")

    kx_m, ky_m = _project_3d(0.0, v_min, w_box_min)
    ax.text(
        kx_m - 0.35,
        ky_m - 0.16,
        "横向波矢\n" + r"$k_x - k_0$ ($\mathrm{\AA}^{-1}$)",
        ha="center",
        va="center",
        fontsize=8.3,
        color="#111111",
        linespacing=1.18,
    )

    # k_y ticks & labels along (u_min, v, w_box_min)
    for k_val, k_lbl in [(-0.4, "−0.4"), (0.0, "0"), (0.4, "0.4")]:
        vv = k_val / 0.50
        tx0, ty0 = _project_3d(u_min, vv, w_box_min)
        ax.plot([tx0, tx0 + 0.012], [ty0 - 0.055, ty0], color="#222222", lw=0.9, zorder=83)
        ax.text(tx0 + 0.018, ty0 - 0.095, k_lbl, ha="center", va="top", fontsize=8.0, color="#111111")

    ky_mx, ky_my = _project_3d(u_min, 0.0, w_box_min)
    ax.text(
        ky_mx + 0.03,
        ky_my - 0.33,
        r"波矢 $k_y$ ($\mathrm{\AA}^{-1}$)",
        ha="center",
        va="top",
        fontsize=8.6,
        color="#111111",
    )

    # Top schematic above the stack: red double-headed arrow E_exc + magenta hexagon BZ
    w_top = w_box_max + 0.10
    ax0, ay0 = _project_3d(-0.08, -0.78, w_top)
    ax1, ay1 = _project_3d(-0.08, -0.34, w_top)
    arrow = FancyArrowPatch(
        (ax0, ay0),
        (ax1, ay1),
        arrowstyle="<->,head_width=2.8,head_length=3.3",
        color=style["arrow"],
        lw=1.7,
        zorder=90,
    )
    ax.add_patch(arrow)
    ax.text(
        0.5 * (ax0 + ax1),
        0.5 * (ay0 + ay1) + 0.13,
        r"$\mathbf{E}_{\mathrm{exc}}$",
        ha="center",
        va="bottom",
        fontsize=9.2,
        color="#111111",
        zorder=91,
    )

    # Magenta hexagon (tilted in 3D plane above stack)
    ang = np.deg2rad(np.arange(0, 360, 60) + 8)
    hu = 0.05 + 0.36 * np.sin(ang)
    hv = 0.14 + 0.25 * np.cos(ang)
    hx, hy = _project_3d(hu, hv, np.full_like(hu, w_top + 0.10))
    hex_patch = Polygon(
        np.column_stack([hx, hy]),
        closed=True,
        fill=False,
        edgecolor=style["hex"],
        lw=1.8,
        zorder=90,
    )
    ax.add_patch(hex_patch)

    # Small black zoom-box parallelogram perched on top edge of hexagon
    zu = np.array([0.33, 0.56, 0.56, 0.33])
    zv = np.array([-0.03, -0.03, 0.15, 0.15])
    zx, zy = _project_3d(zu, zv, np.full(4, w_top + 0.13))
    zoom_patch = Polygon(
        np.column_stack([zx, zy]),
        closed=True,
        fill=False,
        edgecolor="#222222",
        lw=0.95,
        zorder=91,
    )
    ax.add_patch(zoom_patch)

    ax.set_xlim(-1.58, 1.38)
    ax.set_ylim(-2.45, 2.72)


def _make_dirac_panel(ky, energy, mode, rng):
    """Synthesize pixelated experimental E-k Dirac cone snapshots for panel b."""
    K, E = np.meshgrid(ky, energy)
    slope = 7.9  # eV * Angstrom

    d_pos = np.abs(E - slope * K)
    d_neg = np.abs(E + slope * K)

    if mode == "before":  # t = -70 fs: symmetric lower Dirac cone
        lower_l = np.exp(-((E + slope * K) / 0.29) ** 2) * (E < 0.12)
        lower_r = np.exp(-((E - slope * K) / 0.29) ** 2) * (E < 0.12)
        apex = 0.78 * np.exp(-(K / 0.055) ** 2 - ((E + 0.18) / 0.32) ** 2)
        upper_puff = 0.28 * np.exp(-(K / 0.055) ** 2 - ((E - 0.35) / 0.28) ** 2)
        # Slightly brighter lower-right and lower-left ridges
        lower_boost = 0.26 * (lower_l + lower_r) * np.clip((-E + 0.1) / 1.8, 0.0, 1.0)
        val = 0.76 * np.maximum(lower_l, lower_r) + lower_boost + 0.38 * apex + upper_puff
        # Soft fade near bottom edges
        val *= np.clip(1.0 - 0.18 * (np.abs(K) / 0.33) ** 4, 0.0, 1.0)

    elif mode == "peak":  # t = -13.6 fs: shifted upward along +k_y branch + side lobe
        # Main continuous tilted band from (-0.25, -2.2) to (+0.18, +1.35)
        band = np.exp(-((E - (slope * K - 0.16)) / 0.30) ** 2)
        band_env = np.exp(-((K + 0.02) / 0.26) ** 2) * np.clip(1.0 - np.maximum(E - 1.15, 0.0) / 0.5, 0.0, 1.0)
        # Strong hot spot near Dirac point shifted down slightly
        hot = 0.65 * np.exp(-((K + 0.01) / 0.055) ** 2 - ((E + 0.36) / 0.26) ** 2)
        # Detached lower-right distorted branch
        lobe_mid = 0.46 * np.exp(-((K - 0.13) / 0.068) ** 2 - ((E + 1.28) / 0.32) ** 2)
        lobe_low = 0.34 * np.exp(-((K - 0.22) / 0.055) ** 2 - ((E + 2.08) / 0.45) ** 2)
        # Faint upper-left ghost
        ghost = 0.12 * np.exp(-((E + slope * K + 0.2) / 0.25) ** 2) * (E > -0.2) * (E < 0.8)
        val = 0.82 * band * band_env + hot + lobe_mid + lobe_low + ghost

    else:  # t = 6.3 fs: populated upper-left branch + strong lower cone
        lower_l = 0.92 * np.exp(-((E - (slope * K - 0.10)) / 0.30) ** 2) * (E < 0.20)
        lower_r = 0.82 * np.exp(-((E + (slope * K - 0.06)) / 0.31) ** 2) * (E < 0.25)
        upper_l = 0.56 * np.exp(-((E + (slope * K + 0.18)) / 0.28) ** 2) * np.clip(1.0 - (E - 1.0) / 0.45, 0.0, 1.0) * (E > -0.25)
        upper_r = 0.24 * np.exp(-((E - (slope * K + 0.12)) / 0.24) ** 2) * (E > 0.0) * (E < 0.9)
        apex = 0.45 * np.exp(-((K + 0.01) / 0.055) ** 2 - ((E - 0.02) / 0.30) ** 2)
        val = np.maximum.reduce([lower_l, lower_r, upper_l, upper_r]) + 0.28 * apex

    # Authentic detector granularity & faint background speckles
    raw_noise = rng.normal(0.0, 0.055, K.shape)
    smooth_noise = gaussian_filter(rng.normal(0.0, 1.0, K.shape), sigma=1.4)
    val = val + raw_noise * (0.28 + 0.72 * np.clip(val, 0.0, 1.0)) + 0.03 * np.maximum(smooth_noise, 0.0)
    # Zero out tiny background below threshold so white background stays clean
    val = np.where(val < 0.085, 0.0, np.clip((val - 0.05) / 0.95, 0.0, 1.0))
    return val


def _draw_panel_b(fig, style, rng):
    modes = [
        ("before", r"$t = -70\ \mathrm{fs}$"),
        ("peak", r"$t = -13.6\ \mathrm{fs}$"),
        ("after", r"$t = 6.3\ \mathrm{fs}$"),
    ]
    ky = np.linspace(-0.33, 0.33, 44)
    energy = np.linspace(-2.4, 1.8, 48)
    k_line = np.linspace(-0.33, 0.33, 100)
    slope = 7.9

    x_starts = [0.392, 0.588, 0.784]
    width = 0.180
    bottom = 0.515
    height = 0.382

    for idx, (mode, label) in enumerate(modes):
        ax = fig.add_axes([x_starts[idx], bottom, width, height])
        data = _make_dirac_panel(ky, energy, mode, rng)
        ax.imshow(
            data,
            extent=[ky[0], ky[-1], energy[0], energy[-1]],
            origin="lower",
            aspect="auto",
            cmap=style["cmap"],
            vmin=0.0,
            vmax=0.98,
            interpolation="nearest",
            zorder=1,
        )

        # Crisp gray reference X-lines
        ax.plot(k_line, slope * k_line, color="#737373", lw=1.25, zorder=3)
        ax.plot(k_line, -slope * k_line, color="#737373", lw=1.25, zorder=3)

        ax.set_xlim(-0.33, 0.33)
        ax.set_ylim(-2.4, 1.8)
        ax.set_xticks([-0.2, 0.0, 0.2])
        ax.set_xticklabels(["−0.2", "0", "0.2"], fontsize=8.3)
        ax.set_yticks([-2, -1, 0, 1])
        ax.tick_params(direction="in", top=True, right=True, length=3.2, width=0.75, pad=3.0)

        if idx == 0:
            ax.set_yticklabels(["−2", "−1", "0", "1"], fontsize=8.3)
            ax.set_ylabel(r"相对能量 $E - E_0$ (eV)", fontsize=9.0, labelpad=3.0)
        else:
            ax.set_yticklabels([])

        ax.set_xlabel(r"波矢 $k_y$ ($\mathrm{\AA}^{-1}$)", fontsize=9.0, labelpad=3.0)
        ax.text(
            0.0,
            1.36,
            label,
            ha="center",
            va="center",
            fontsize=9.0,
            color="#111111",
            zorder=5,
        )
        for sp in ax.spines.values():
            sp.set_color("#222222")
            sp.set_linewidth(0.85)

    # Horizontal colorbar above the rightmost panel b subplot
    cax = fig.add_axes([0.784, 0.922, 0.180, 0.022])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=style["cmap"], vmin=0.0, vmax=1.0, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.75)

    fig.text(0.784, 0.950, "最小", ha="left", va="bottom", fontsize=8.4, color="#111111")
    fig.text(0.964, 0.950, "最大", ha="right", va="bottom", fontsize=8.4, color="#111111")
    fig.text(0.874, 0.962, r"$C_{\mathrm{2D}}$", ha="center", va="bottom", fontsize=9.5, color="#111111")


def _draw_panel_c(fig, style, rng):
    ax_l = fig.add_axes([0.392, 0.088, 0.572, 0.342])
    ax_r = ax_l.twinx()

    # Discrete experimental-like time points (~3.5 fs spacing)
    t_env = np.linspace(-76, 250, 160)
    # Ragged pulse-envelope background matching the broad skewed envelope in panel c
    env_smooth = (
        1.08 * np.exp(-((t_env - 32.0) / 86.0) ** 2) * (t_env >= -45)
        + 0.35 * np.exp(-((t_env + 18.0) / 34.0) ** 2)
    )
    # Skew slower decay on right tail
    tail = np.where(t_env > 32.0, np.exp(-((t_env - 32.0) / 145.0) ** 1.65), 1.0)
    env = np.where(
        t_env > 32.0,
        1.08 * tail + 0.04 * np.sin(t_env / 9.0),
        1.08 * np.exp(-((t_env - 32.0) / 62.0) ** 2),
    )
    env = np.clip(env + rng.normal(0.0, 0.025, t_env.shape) * (env > 0.08), 0.0, 1.24)
    env[t_env < -66] *= np.clip((t_env[t_env < -66] + 76) / 10.0, 0.0, 1.0)
    # Ensure slight realistic drop at very end
    env = np.clip(env, 0.0, 1.25)

    ax_l.fill_between(t_env, 0.0, env, color="#E4E4E4", zorder=1)
    ax_l.plot(t_env, env, color="#BDBDBD", lw=0.75, zorder=2)
    ax_l.axhline(0.0, color="#CCCCCC", lw=0.7, zorder=2)

    # Oscillating electric field (red, right axis) and current density (blue, left axis)
    t_pts = np.linspace(-76, 250, 96)
    omega = 2.0 * np.pi / 32.5  # ~32.5 fs optical cycle

    # Carrier envelope peaks near t = 0 fs with slow beating tail
    e_env = (
        1.62 * np.exp(-((t_pts - 2.0) / 62.0) ** 2)
        + 0.42 * np.exp(-((t_pts - 98.0) / 68.0) ** 2)
        + 0.24 * np.exp(-((t_pts - 200.0) / 70.0) ** 2)
    )
    # Align phase so red crosses ~0 near t=6.3 fs falling, peaks near t=-1.8 fs, min near t=-17 fs
    phi_e = omega * (t_pts + 1.8)
    e_field = e_env * np.cos(phi_e) + rng.normal(0.0, 0.045, t_pts.shape)
    # Add subtle realistic modulation around t = 150-250
    e_field *= 1.0 + 0.16 * np.sin(t_pts / 26.0)
    # Fade near -76 fs
    start_ramp = np.clip((t_pts + 76.0) / 28.0, 0.05, 1.0) ** 0.9
    e_field *= start_ramp

    # Current density (blue, lags red by ~7.5 fs)
    j_env = (
        1.20 * np.exp(-((t_pts - 10.0) / 62.0) ** 2)
        + 0.36 * np.exp(-((t_pts - 104.0) / 65.0) ** 2)
        + 0.18 * np.exp(-((t_pts - 202.0) / 68.0) ** 2)
    )
    phi_j = omega * (t_pts - 5.6)
    j_curr = j_env * np.cos(phi_j) + rng.normal(0.0, 0.032, t_pts.shape)
    j_curr *= 1.0 + 0.14 * np.cos(t_pts / 28.0)
    j_curr *= np.clip((t_pts + 76.0) / 26.0, 0.04, 1.0) ** 0.9

    # Plot red (electric field) on right axis and blue (current density) on left axis
    ax_r.plot(
        t_pts,
        e_field,
        color=style["red"],
        lw=1.7,
        marker="o",
        ms=4.5,
        mfc=style["red"],
        mec=style["red"],
        zorder=4,
    )
    ax_l.plot(
        t_pts,
        j_curr,
        color=style["blue"],
        lw=1.7,
        marker="o",
        ms=4.5,
        mfc=style["blue"],
        mec=style["blue"],
        zorder=5,
    )

    # Vertical dashed black lines indicating the 3 snapshot times in panel b
    for t_snap in (-70.0, -13.6, 6.3):
        ax_l.axvline(t_snap, color="#111111", ls="--", lw=1.1, zorder=6)

    ax_l.set_xlim(-78, 252)
    ax_l.set_ylim(-1.42, 1.50)
    ax_r.set_ylim(-2.05, 2.15)

    ax_l.set_xticks([-50, 0, 50, 100, 150, 200, 250])
    ax_l.set_xticklabels(["−50", "0", "50", "100", "150", "200", "250"], fontsize=8.4)
    ax_l.set_yticks([-1, 0, 1])
    ax_l.set_yticklabels(["−1", "0", "1"], fontsize=8.4)
    ax_r.set_yticks([-2, -1, 0, 1, 2])
    ax_r.set_yticklabels(["−2", "−1", "0", "1", "2"], fontsize=8.4)

    ax_l.tick_params(direction="in", top=True, bottom=True, left=True, length=3.5, width=0.8, pad=3.0)
    ax_r.tick_params(direction="in", right=True, length=3.5, width=0.8, pad=3.0)
    ax_l.set_xlabel("延迟时间 (fs)", fontsize=9.2, labelpad=3.5)

    # Color-coded axis labels with small vertical color swatch bars (matching Nature style)
    fig.text(
        0.359,
        0.258,
        "电流密度（归一化）",
        rotation=90,
        ha="center",
        va="center",
        fontsize=8.9,
        color="#111111",
    )
    fig.lines.append(
        plt.Line2D([0.359, 0.359], [0.105, 0.130], transform=fig.transFigure, color=style["blue"], lw=2.0)
    )

    fig.text(
        0.990,
        0.228,
        r"电场强度 ($\mathrm{MV\ cm^{-1}}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=8.8,
        color="#111111",
    )
    fig.lines.append(
        plt.Line2D([0.990, 0.990], [0.095, 0.120], transform=fig.transFigure, color=style["red"], lw=2.0)
    )

    for sp in ax_l.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)
    for sp in ax_r.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    # Inset in top-right of panel c: raw Dirac cone with red/green upper quadrants
    in_ax = fig.add_axes([0.822, 0.275, 0.112, 0.145])
    ik = np.linspace(-0.33, 0.33, 46)
    ie = np.linspace(-2.2, 1.8, 42)
    IK, IE = np.meshgrid(ik, ie)
    raw_cone = (
        0.68 * np.exp(-((IE + 7.2 * IK) / 0.36) ** 2) * (IE < 0.15)
        + 0.68 * np.exp(-((IE - 7.2 * IK) / 0.36) ** 2) * (IE < 0.15)
        + 0.22 * np.exp(-((IE - 7.2 * IK) / 0.45) ** 2) * (IE >= 0.0)
        + 0.22 * np.exp(-((IE + 7.2 * IK) / 0.45) ** 2) * (IE >= 0.0)
    )
    # Dense raw lower-half signal
    low_fill = 0.26 * np.exp(-((IK / 0.24) ** 2)) * (IE < -0.25) * (0.6 + 0.4 * rng.random(IK.shape))
    raw_img = np.clip(raw_cone * (0.55 + 0.65 * rng.random(IK.shape)) + low_fill + 0.18 * rng.random(IK.shape) * (IE < 0.0), 0.0, 1.0)
    raw_img = np.where(IE > 0.0, np.clip(raw_img * 0.62, 0.0, 1.0), raw_img)

    in_ax.imshow(
        raw_img,
        extent=[-0.33, 0.33, -2.2, 1.8],
        origin="lower",
        aspect="auto",
        cmap=style["cmap"],
        vmin=0.0,
        vmax=0.98,
        interpolation="nearest",
        zorder=1,
    )
    # Translucent upper-left (red) and upper-right (green) integration quadrants
    in_ax.add_patch(
        Rectangle((-0.33, 0.0), 0.33, 1.8, facecolor=style["quad_l"], alpha=0.52, edgecolor="none", zorder=2)
    )
    in_ax.add_patch(
        Rectangle((0.0, 0.0), 0.33, 1.8, facecolor=style["quad_r"], alpha=0.52, edgecolor="none", zorder=2)
    )
    in_ax.set_xticks([])
    in_ax.set_yticks([])
    for sp in in_ax.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    # Small vertical colorbar to the left of the inset
    in_cax = fig.add_axes([0.808, 0.275, 0.0085, 0.145])
    in_grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    in_cax.imshow(in_grad, origin="lower", aspect="auto", cmap=style["cmap"], vmin=0.0, vmax=1.0)
    in_cax.set_xticks([])
    in_cax.set_yticks([])
    for sp in in_cax.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.7)

    fig.text(
        0.799,
        0.3475,
        "原始值",
        rotation=90,
        ha="center",
        va="center",
        fontsize=7.6,
        color="#111111",
    )
    fig.text(
        0.942,
        0.3475,
        r"$E - E_0$ (eV)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=7.1,
        color="#111111",
    )


def build_figure(out_png: Path):
    rng = np.random.default_rng(202506)
    style = _resolve_colors_and_cmap()

    # Exact aspect ratio of source image: 2166 / 1175 = 1.8434
    fig = plt.figure(figsize=(11.8, 6.401), facecolor="#FFFFFF")

    # Invisible corner anchors to lock output aspect ratio under bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-1)
    bg_ax.set_axis_off()
    bg_ax.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)

    # Panel a (left full height)
    ax_a = fig.add_axes([0.012, 0.025, 0.342, 0.940], facecolor="none")
    _draw_panel_a(ax_a, style, rng)

    # Panel b (top right 3 snapshots + colorbar)
    _draw_panel_b(fig, style, rng)

    # Panel c (bottom right time-series + inset)
    _draw_panel_c(fig, style, rng)

    # Bold lowercase Nature-style panel labels
    fig.text(0.012, 0.972, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.354, 0.972, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.354, 0.460, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
