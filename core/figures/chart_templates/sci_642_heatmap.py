# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle, FancyArrowPatch
from matplotlib.ticker import StrMethodFormatter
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


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cus = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_cus or env_cmap)

    if not recolor:
        cmap = plt.get_cmap("viridis")
        return {
            "recolor": False,
            "cmap": cmap,
            "electrode_top": "#F2E93F",
            "electrode_front": "#D6CE28",
            "electrode_side": "#C4BC22",
            "substrate_front": "#4D1759",
            "substrate_side": "#3C1147",
            "domain_ab": "#5AB3A0",
            "domain_ba": "#4DA3C6",
            "lattice_ab_bg": "#D9F0EB",
            "lattice_ba_bg": "#D4ECF5",
            "lattice_layer1": "#4B3B78",
            "lattice_layer2": "#1D6B67",
            "curve_colors": ["#48186A", "#3B528B", "#5DC863", "#E8DC2A"],
            "trace_pos": "#C7621B",
            "trace_neg": "#E8D5EB",
            "arrow_pos": "#C72A32",
            "arrow_neg": "#2D5EA8",
            "pad_gold": "#D4C648",
            "pad_bg": "#15585E",
        }

    pal = list(get_palette("auto"))
    while len(pal) < 8:
        pal.extend(pal)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = LinearSegmentedColormap.from_list("nma_custom_seq", pal[:6], N=256)

    return {
        "recolor": True,
        "cmap": cmap,
        "electrode_top": pal[3],
        "electrode_front": pal[2],
        "electrode_side": pal[4],
        "substrate_front": pal[0],
        "substrate_side": pal[0],
        "domain_ab": pal[1],
        "domain_ba": pal[5],
        "lattice_ab_bg": "#E8ECEF",
        "lattice_ba_bg": "#E3E9ED",
        "lattice_layer1": pal[0],
        "lattice_layer2": pal[1],
        "curve_colors": [cmap(0.08), cmap(0.32), cmap(0.68), cmap(0.95)],
        "trace_pos": pal[6],
        "trace_neg": "#F4EBF7",
        "arrow_pos": pal[6],
        "arrow_neg": pal[1],
        "pad_gold": pal[3],
        "pad_bg": pal[0],
    }


def _draw_hex_lattice(ax, center, radius, bg_color, c1, c2, shift_vec, clip_lw=0.9):
    cx, cy = center
    circ = Circle((cx, cy), radius, facecolor=bg_color, edgecolor="#111111", linewidth=clip_lw, zorder=10)
    ax.add_patch(circ)

    # Generate hexagonal lattice vectors
    a = radius * 0.255
    a1 = np.array([a, 0.0])
    a2 = np.array([0.5 * a, 0.5 * np.sqrt(3) * a])
    bond = a / np.sqrt(3)
    deltas = np.array([
        [0.0, bond],
        [0.5 * a, -0.5 * bond],
        [-0.5 * a, -0.5 * bond],
    ])

    for layer_idx, (shift, col, lw, alpha, z) in enumerate([
        (np.array([0.0, 0.0]), c1, 0.95, 0.72, 11),
        (np.array(shift_vec) * a, c2, 0.90, 0.90, 12),
    ]):
        for i in range(-5, 6):
            for j in range(-5, 6):
                p = np.array([cx, cy]) + i * a1 + j * a2 + shift
                if np.hypot(p[0] - cx, p[1] - cy) > radius + a:
                    continue
                for d in deltas:
                    q = p + d
                    line = Line2D([p[0], q[0]], [p[1], q[1]], color=col, linewidth=lw, alpha=alpha, zorder=z)
                    line.set_clip_path(circ)
                    ax.add_line(line)

    # Crisp outer rim on top
    rim = Circle((cx, cy), radius, facecolor="none", edgecolor="#111111", linewidth=clip_lw, zorder=13)
    ax.add_patch(rim)


def _draw_panel_a(fig, theme, rng):
    ax = fig.add_axes([0.008, 0.555, 0.305, 0.405])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Isometric projection helper: (x along channel width, y along channel length, z up)
    # Shifted up and scaled so full purple substrate block sits cleanly with bottom margin
    def iso(x, y, z):
        u = 0.445 + 0.072 * x - 0.070 * y
        v = 0.165 + 0.044 * x + 0.046 * y + 0.072 * z
        return (u, v)

    def poly(pts_3d, fc, ec="#1A1A1A", lw=0.75, zorder=2, alpha=1.0):
        pts_2d = [iso(*p) for p in pts_3d]
        p = Polygon(pts_2d, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder, alpha=alpha)
        ax.add_patch(p)
        return p

    # Coordinates
    # x: -2.2..2.2 (electrode-to-electrode direction), y: -2.7..2.7 (along domain wall / junction width)
    x_min, x_max = -2.35, 2.35
    y_min, y_max = -2.9, 2.9
    z_sub0, z_sub1 = 0.0, 0.95
    z_buf1 = 1.22
    z_sheet = 1.38
    z_el = 2.02

    # Purple substrate block
    poly([(x_min, y_min, z_sub0), (x_max, y_min, z_sub0), (x_max, y_min, z_sub1), (x_min, y_min, z_sub1)],
         theme["substrate_front"], lw=0.7, zorder=2)
    poly([(x_min, y_min, z_sub0), (x_min, y_max, z_sub0), (x_min, y_max, z_sub1), (x_min, y_min, z_sub1)],
         theme["substrate_side"], lw=0.7, zorder=2)

    # Thin insulating spacer layer (light gray/white)
    poly([(x_min, y_min, z_sub1), (x_max, y_min, z_sub1), (x_max, y_min, z_buf1), (x_min, y_min, z_buf1)],
         "#CED3D6", lw=0.6, zorder=3)
    poly([(x_min, y_min, z_sub1), (x_min, y_max, z_sub1), (x_min, y_max, z_buf1), (x_min, y_min, z_buf1)],
         "#E4E8EB", lw=0.6, zorder=3)
    poly([(x_min, y_min, z_buf1), (x_max, y_min, z_buf1), (x_max, y_max, z_buf1), (x_min, y_max, z_buf1)],
         "#EDF1F3", lw=0.5, zorder=3)

    # Bilayer channel sheet divided along y = 0.05 into AB (front/left, y < 0.05) and BA (back/right, y > 0.05)
    y_mid = 0.15
    cx_min, cx_max = -2.05, 2.05
    # AB domain (teal-green, front half)
    poly([(cx_min, y_min + 0.15, z_sheet), (cx_max, y_min + 0.15, z_sheet),
          (cx_max, y_mid, z_sheet), (cx_min, y_mid, z_sheet)],
         theme["domain_ab"], ec="#1E4B44", lw=0.6, zorder=4, alpha=0.92)
    # BA domain (sky-blue, back half)
    poly([(cx_min, y_mid, z_sheet), (cx_max, y_mid, z_sheet),
          (cx_max, y_max - 0.15, z_sheet), (cx_min, y_max - 0.15, z_sheet)],
         theme["domain_ba"], ec="#1E4960", lw=0.6, zorder=4, alpha=0.92)
    # Faint front thickness edge of channel sheet
    poly([(cx_min, y_min + 0.15, z_buf1), (cx_max, y_min + 0.15, z_buf1),
          (cx_max, y_min + 0.15, z_sheet), (cx_min, y_min + 0.15, z_sheet)],
         "#3E8E81", ec="#1A1A1A", lw=0.5, zorder=4)
    # Faint white translucent top encapsulation rim
    poly([(cx_min - 0.18, y_min + 0.05, z_sheet + 0.13), (cx_max + 0.18, y_min + 0.05, z_sheet + 0.13),
          (cx_max + 0.18, y_max - 0.05, z_sheet + 0.13), (cx_min - 0.18, y_max - 0.05, z_sheet + 0.13)],
         "#FFFFFF", ec="#8A99A1", lw=0.55, zorder=4.2, alpha=0.20)

    # Opposing red/blue edge arrows along domain wall y = y_mid
    p_dw_l = iso(-0.88, y_mid + 0.06, z_sheet + 0.03)
    p_dw_r = iso(0.95, y_mid + 0.06, z_sheet + 0.03)
    p_dw_l2 = iso(-0.92, y_mid - 0.06, z_sheet + 0.03)
    p_dw_r2 = iso(0.88, y_mid - 0.06, z_sheet + 0.03)
    ax.add_patch(FancyArrowPatch(p_dw_r, p_dw_l, arrowstyle="-|>,head_length=3.5,head_width=2.0",
                                 color=theme["arrow_pos"], linewidth=1.25, zorder=6))
    ax.add_patch(FancyArrowPatch(p_dw_l2, p_dw_r2, arrowstyle="-|>,head_length=3.5,head_width=2.0",
                                 color=theme["arrow_neg"], linewidth=1.25, zorder=6))

    # Double-headed L arrow inside AB domain
    p_l1 = iso(-0.22, -1.92, z_sheet + 0.05)
    p_l2 = iso(-0.22, -0.32, z_sheet + 0.05)
    ax.add_patch(FancyArrowPatch(p_l1, p_l2, arrowstyle="<|-|>,head_length=3.0,head_width=1.8",
                                 color="#111111", linewidth=1.0, zorder=6))
    p_lt = iso(-0.56, -1.25, z_sheet + 0.05)
    ax.text(p_lt[0], p_lt[1], "$L$", fontsize=9.2, color="#111111",
            ha="center", va="center", zorder=7)

    # Left/Back gold electrode (x: -2.35..-0.95)
    ex1 = -0.95
    poly([(x_min, y_min, z_buf1), (ex1, y_min, z_buf1), (ex1, y_min, z_el), (x_min, y_min, z_el)],
         theme["electrode_front"], lw=0.7, zorder=5)
    poly([(x_min, y_min, z_buf1), (x_min, y_max, z_buf1), (x_min, y_max, z_el), (x_min, y_min, z_el)],
         theme["electrode_side"], lw=0.7, zorder=5)
    poly([(x_min, y_min, z_el), (ex1, y_min, z_el), (ex1, y_max, z_el), (x_min, y_max, z_el)],
         theme["electrode_top"], lw=0.75, zorder=5.5)

    # Right/Front gold electrode (x: 0.95..2.35)
    ex2 = 0.95
    poly([(ex2, y_min, z_buf1), (x_max, y_min, z_buf1), (x_max, y_min, z_el), (ex2, y_min, z_el)],
         theme["electrode_front"], lw=0.7, zorder=7)
    poly([(ex2, y_min, z_buf1), (ex2, y_max, z_buf1), (ex2, y_max, z_el), (ex2, y_min, z_el)],
         theme["electrode_side"], lw=0.7, zorder=7)
    poly([(ex2, y_min, z_el), (x_max, y_min, z_el), (x_max, y_max, z_el), (ex2, y_max, z_el)],
         theme["electrode_top"], lw=0.75, zorder=7.5)

    # Vertical B arrow on the far left
    ax.add_patch(FancyArrowPatch((0.036, 0.315), (0.036, 0.475),
                                 arrowstyle="-|>,head_length=4.0,head_width=2.2",
                                 color="#111111", linewidth=1.15, zorder=8))
    ax.text(0.036, 0.512, "$B$", fontsize=10.0, ha="center", va="center", color="#111111")

    # Zoom-in lattice circle: AB (top-left)
    ab_center = (0.185, 0.775)
    ab_r = 0.142
    _draw_hex_lattice(ax, ab_center, ab_r, theme["lattice_ab_bg"],
                      theme["lattice_layer1"], theme["lattice_layer2"],
                      shift_vec=(0.0, 0.577))
    ax.text(ab_center[0], ab_center[1] - ab_r - 0.048, "AB", fontsize=9.5,
            ha="center", va="center", color="#111111")
    # Pointer line from AB circle to AB domain
    p_ab_target = iso(-0.08, -0.68, z_sheet + 0.06)
    ax.plot([ab_center[0] + 0.040, p_ab_target[0]], [ab_center[1] - ab_r - 0.092, p_ab_target[1]],
            color="#222222", linewidth=0.75, zorder=9)

    # Zoom-in lattice circle: BA (middle-right)
    ba_center = (0.840, 0.535)
    ba_r = 0.140
    _draw_hex_lattice(ax, ba_center, ba_r, theme["lattice_ba_bg"],
                      theme["lattice_layer1"], theme["lattice_layer2"],
                      shift_vec=(0.0, -0.577))
    ax.text(ba_center[0], ba_center[1] - ba_r - 0.048, "BA", fontsize=9.5,
            ha="center", va="center", color="#111111")
    # Pointer line from BA circle to BA domain
    p_ba_target = iso(0.18, 1.05, z_sheet + 0.06)
    ax.plot([ba_center[0] - ba_r * 0.96, p_ba_target[0]], [ba_center[1] - ba_r * 0.28, p_ba_target[1]],
            color="#222222", linewidth=0.75, zorder=9)

    # Optical micrograph inset at top-right of panel a
    ins_x0, ins_y0, ins_w, ins_h = 0.435, 0.725, 0.545, 0.255
    ins_ax = fig.add_axes([
        0.008 + ins_x0 * 0.305,
        0.555 + ins_y0 * 0.405,
        ins_w * 0.305,
        ins_h * 0.405,
    ])
    h_px, w_px = 96, 196
    img = np.zeros((h_px, w_px, 3), dtype=float)
    # Dark teal background
    c_bg = np.array(matplotlib.colors.to_rgb(theme["pad_bg"]))
    c_pad = np.array(matplotlib.colors.to_rgb(theme["pad_gold"]))
    img[:, :] = c_bg[None, None, :]

    # Three gold pads with top/bottom thin leads and narrow junction gaps
    pad_xs = [(0, 56), (65, 131), (140, 196)]
    for x0, x1 in pad_xs:
        img[13:81, x0:x1] = c_pad
        xm = (x0 + x1) // 2
        img[0:15, xm - 8:xm + 8] = c_pad
        img[79:96, xm - 8:xm + 8] = c_pad
        # Subtle bevel shadow on edges
        img[13:81, x0:x0 + 2] *= 0.80
        img[13:81, x1 - 2:x1] *= 0.80
        img[13:15, x0:x1] *= 0.82
        img[79:81, x0:x1] *= 0.82

    # Fine granular surface noise mimicking deposited gold film
    noise = rng.normal(0.0, 0.042, size=(h_px, w_px, 1))
    img = np.clip(img + noise, 0.0, 1.0)
    # Few bright specks
    specks = rng.uniform(0, 1, size=(h_px, w_px)) > 0.992
    img[specks] = np.clip(img[specks] + 0.18, 0.0, 1.0)

    ins_ax.imshow(img, aspect="auto", interpolation="bilinear")
    # Crisp black scale bar on right pad
    ins_ax.plot([144, 185], [71, 71], color="#111111", linewidth=1.8)
    ins_ax.set_xticks([])
    ins_ax.set_yticks([])
    for sp in ins_ax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.8)


def _draw_panel_b(fig, theme, rng):
    ax = fig.add_axes([0.362, 0.575, 0.232, 0.382])

    b_vals = np.linspace(-20.0, 40.0, 480)
    i_vals = np.linspace(-3.5, 3.5, 420)
    B, I = np.meshgrid(b_vals, i_vals)

    # Multi-mode Fraunhofer-like envelope representing edge + bulk supercurrent interference
    b_norm = B / 1.85
    # Central peak + rich sidelobes extending across -20..40 mT
    sinc_env = np.abs(np.sinc(b_norm))
    edge_beat = 0.075 * np.abs(np.cos(np.pi * B / 4.2 + 0.15)) + 0.065 * np.abs(np.sin(np.pi * B / 2.9))
    env = 2.48 * (0.86 * sinc_env + 0.14 * sinc_env ** 0.55)
    # Keep realistic decaying sidelobes out to 40 mT
    tail = (0.34 / (1.0 + (np.abs(B) / 5.5) ** 1.15)) * (0.45 + 0.55 * np.abs(np.sin(np.pi * B / 1.95)))
    ic_pos = np.maximum(env, tail + edge_beat * np.exp(-np.abs(B) / 38.0))
    # Slight smooth modulation matching reference lobes
    ic_pos = np.where(np.abs(B) < 1.85, np.maximum(ic_pos, 2.48 * np.abs(np.sinc(B / 1.85))), ic_pos)
    ic_pos = gaussian_filter1d(ic_pos, sigma=1.1, axis=1)
    ic_1d = ic_pos[0, :]
    # Slight asymmetry on very negative side and faint wiggles
    ic_1d = np.clip(ic_1d + 0.015 * np.sin(B[0, :] * 1.3), 0.04, 2.52)
    ic_grid = ic_1d[None, :]

    # Differential resistance field dV/dI (0..100 Ohm)
    absI = np.abs(I)
    # Sharp transition at |I| = Ic(B)
    trans = 0.5 * (1.0 + np.tanh((absI - ic_grid) / (0.045 + 0.025 * np.exp(-np.abs(B) / 8.0))))
    # Bright coherence ridges right around |I| = Ic(B) and higher harmonic fringes
    ridge = 34.0 * np.exp(-((absI - ic_grid * 1.03) / 0.10) ** 2) * (0.35 + 0.65 * np.exp(-np.abs(B) / 14.0))
    # Sub-gap vertical interference streaks radiating from zeros of sinc
    osc_rad = 15.0 * (np.cos(np.pi * B / 1.85) ** 2) * np.exp(-absI / 0.72) * np.exp(-np.abs(B) / 14.0)
    # Fine higher-order diagonal/fanning fringes in the normal state
    fan = 12.0 * (0.5 + 0.5 * np.cos(2.0 * np.pi * B / 3.7)) * np.exp(-absI / 1.15) * np.exp(-np.abs(B) / 16.0)
    # Base normal-state resistance ~31 Ohm with gentle vertical gradient
    z = 32.0 * trans + ridge + osc_rad + fan
    z += 6.0 * (1.0 - np.exp(-absI / 1.2)) * (0.2 + 0.8 * (np.abs(B) < 3.0))
    # Subtle experimental speckle
    z += rng.normal(0.0, 1.3, size=z.shape)
    z = np.clip(z, 0.0, 100.0)

    # Apply stepped cross-shaped measurement mask (NaN -> pure white)
    mask = np.zeros_like(z, dtype=bool)
    mask |= (np.abs(B) <= 2.6) & (np.abs(I) <= 3.5)
    mask |= (np.abs(B) <= 10.6) & (np.abs(I) <= 1.42)
    mask |= (np.abs(I) <= 0.68)
    z_masked = np.where(mask, z, np.nan)

    cmap = theme["cmap"].copy()
    cmap.set_bad(color="white")
    im = ax.pcolormesh(b_vals, i_vals, z_masked, cmap=cmap, vmin=0, vmax=100,
                       shading="auto", rasterized=True)

    # Overlaid white Ic(B) curve
    ax.plot(b_vals, ic_1d, color="#FFFFFF", linewidth=1.15, zorder=5)

    ax.set_xlim(-20, 40)
    ax.set_ylim(-3.5, 3.5)
    ax.set_xticks([-20, -10, 0, 10, 20, 30, 40])
    ax.set_yticks([-3, -2, -1, 0, 1, 2, 3])
    ax.set_xlabel("$B$ (mT)", fontsize=9.5, labelpad=4)
    ax.set_ylabel(r"$I_{\mathrm{dc}}\ (\mu\mathrm{A})$", fontsize=9.5, labelpad=4)
    ax.tick_params(direction="out", length=3.8, width=0.8, labelsize=8.8,
                   top=True, right=True, labeltop=False, labelright=False)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # Inset horizontal colorbar in upper-right white region
    cax = fig.add_axes([0.456, 0.912, 0.125, 0.015])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([0, 50, 100])
    cb.ax.tick_params(labelsize=8.2, length=2.8, width=0.7, pad=2, direction="inout")
    cb.outline.set_linewidth(0.7)
    cb.outline.set_edgecolor("#111111")
    cax.set_xlabel(r"$\mathrm{d}V/\mathrm{d}I\ (\Omega)$", fontsize=8.8, labelpad=3)


def _draw_panel_c(fig, theme, rng):
    ax = fig.add_axes([0.662, 0.575, 0.282, 0.382])

    x = np.linspace(-60.0, 60.0, 360)
    ax_x = np.abs(x)

    # Synthetic realistic differential resistance curves matching 3T, 4T, 5T, 6T
    specs = [
        # (label, color, baseline, dip_width, peak_pos, peak_amp, zero_val, shoulder_amp, shoulder_pos)
        ("3 T", theme["curve_colors"][0], 415.0, 11.5, 17.5, 295.0, 4.0, -52.0, 33.0),
        ("4 T", theme["curve_colors"][1], 568.0, 11.8, 17.2, 425.0, 4.0, -78.0, 31.0),
        ("5 T", theme["curve_colors"][2], 680.0, 9.2, 12.2, 315.0, 42.0, -32.0, 26.0),
        ("6 T", theme["curve_colors"][3], 995.0, 6.2, 8.1, 200.0, 225.0, 32.0, 24.0),
    ]

    for label, col, base, dw, pp, pamp, zv, sh_amp, sh_pos in specs:
        # Smooth V/U-shaped superconducting gap opening
        gap = 1.0 - np.exp(-((ax_x / dw) ** 3.2))
        # Coherence peaks right outside gap edge
        peaks = pamp * np.exp(-((ax_x - pp) / 3.9) ** 2)
        # Secondary shallow dips / shoulders
        shoulder = sh_amp * np.exp(-((ax_x - sh_pos) / 9.5) ** 2)
        # Very gentle outer oscillation
        outer = 18.0 * np.sin(ax_x / 5.5) * np.exp(-((ax_x - 42.0) / 22.0) ** 2)
        y = zv + (base - zv) * gap + peaks + shoulder + outer
        # Correlated high-frequency noise matching real lock-in measurements
        n_raw = rng.normal(0.0, 7.5, size=x.shape)
        y += gaussian_filter1d(n_raw, sigma=0.8) + rng.normal(0.0, 3.0, size=x.shape)
        # Mild asymmetry like real data
        y += 0.16 * x * (1.0 - np.exp(-ax_x / 20.0)) * 0.25
        y = np.clip(y, 0.0, 1185.0)
        ax.plot(x, y, color=col, linewidth=1.35, label=label, zorder=3)

    ax.set_xlim(-60, 60)
    ax.set_ylim(0, 1200)
    ax.set_xticks([-50, -25, 0, 25, 50])
    ax.set_yticks([0, 200, 400, 600, 800, 1000, 1200])
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set_xlabel(r"$I_{\mathrm{dc}}$ (nA)", fontsize=9.5, labelpad=4)
    ax.set_ylabel(r"$\mathrm{d}V/\mathrm{d}I\ (\Omega)$", fontsize=9.5, labelpad=4)
    ax.tick_params(direction="out", length=3.8, width=0.8, labelsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)

    # Legend in reverse order (6 T at top down to 3 T) placed outside upper-right
    handles, labels = ax.get_legend_handles_labels()
    leg = ax.legend(handles[::-1], labels[::-1],
                    loc="upper left", bbox_to_anchor=(1.01, 1.01),
                    frameon=False, handlelength=1.2, handletextpad=0.45,
                    labelspacing=0.42, fontsize=9.0)
    for line in leg.get_lines():
        line.set_linewidth(1.5)


def _draw_panel_d(fig, theme, rng):
    ax = fig.add_axes([0.056, 0.088, 0.888, 0.376])

    b_vals = np.linspace(0.0, 7.0, 680)
    i_vals = np.linspace(-70.0, 70.0, 280)
    B, I = np.meshgrid(b_vals, i_vals)
    absI = np.abs(I)

    # Background normal-state dV/dI gradually rising with B (0 -> 7 T)
    # Calibrated closely to reference:
    # 0-1T: ~75, 1-2T: ~125, 2-3T: ~190, 3-4.5T: ~280-320, 4.5-6.2T: ~340-405, 6.2-7T: ~495+
    base_b = (
        62.0
        + 46.0 * b_vals
        + 2.8 * (b_vals ** 1.65)
        + 32.0 * (0.5 * (1.0 + np.tanh((b_vals - 2.95) / 0.18)))
        - 24.0 * np.exp(-((b_vals - 4.20) / 0.28) ** 2)
        + 22.0 * np.exp(-((b_vals - 5.15) / 0.55) ** 2)
        + 128.0 * (0.5 * (1.0 + np.tanh((b_vals - 6.32) / 0.22)))
    )
    # Gentle Landau-level / Shubnikov-de Haas style vertical striations
    nu_approx = 94.8 / np.maximum(b_vals, 0.25)
    sdh = (
        18.0 * np.sin(2.0 * np.pi * nu_approx / 4.0) * (0.5 + 0.5 * np.tanh((b_vals - 2.1) / 0.6))
        + 14.0 * np.cos(2.0 * np.pi * b_vals * 5.2) * np.exp(-((b_vals - 3.6) / 2.0) ** 2)
    )
    # Rapid vertical interference fringes at low field (0 < B < 2 T)
    low_b_osc = (
        (40.0 * np.exp(-b_vals / 0.55) + 18.0 * np.exp(-b_vals / 1.8))
        * (0.45 + 0.55 * np.sin(2.0 * np.pi * b_vals * 18.5 + 0.5 * np.sin(b_vals * 7.0)))
    )
    base_b_grid = (base_b + sdh)[None, :]

    # Central dark-purple superconducting pocket width along B
    gap_w = (
        6.5
        + 3.0 * np.exp(-((b_vals - 3.55) / 0.45) ** 2)
        + 2.2 * np.exp(-((b_vals - 5.05) / 0.55) ** 2)
        - 3.8 * (0.5 * (1.0 + np.tanh((b_vals - 6.15) / 0.45)))
        + 1.6 * np.sin(b_vals * 9.0) * np.exp(-b_vals / 1.8)
    )
    gap_w = np.clip(gap_w, 2.2, 13.0)
    # Make low-B dark stripe slightly spiky/ragged
    low_gap_noise = gaussian_filter1d(rng.normal(0.0, 2.2, size=b_vals.shape), sigma=1.1) * np.exp(-b_vals / 1.2)
    gap_w = np.clip(gap_w + low_gap_noise, 1.8, 16.0)
    gap_w_grid = gap_w[None, :]

    # Smooth transition across superconducting gap edge
    edge_soft = 2.6 + 1.4 * np.exp(-b_vals / 1.5)
    trans = 0.5 * (1.0 + np.tanh((absI - gap_w_grid) / edge_soft[None, :]))

    # Bright coherence peak ridges around I_dc ≈ ±16..18 nA (shifting closer to ±10 nA above 5.6 T)
    peak_y = 17.5 - 5.5 * (0.5 * (1.0 + np.tanh((b_vals - 5.65) / 0.45)))
    peak_amp = (
        185.0 * np.exp(-((b_vals - 3.58) / 0.52) ** 2)
        + 155.0 * np.exp(-((b_vals - 5.05) / 0.72) ** 2)
        + 95.0 * np.exp(-((b_vals - 2.65) / 0.45) ** 2)
        + 120.0 * np.exp(-((b_vals - 5.95) / 0.48) ** 2)
    )
    # Slight vertical streaks modulating the ridges
    ridge_mod = 0.86 + 0.20 * np.sin(b_vals * 17.0) + 0.13 * np.cos(b_vals * 31.0)
    ridges = (peak_amp * ridge_mod)[None, :] * np.exp(-((absI - peak_y[None, :]) / 4.2) ** 2)

    # Combine field
    z = base_b_grid * trans + ridges
    # Add low-B rapid vertical streaks radiating out from zero bias
    z += low_b_osc[None, :] * np.exp(-absI / 34.0) * (0.35 + 0.65 * trans)
    # Fine vertical column jitter (characteristic of stepped-B sweeps)
    col_noise = rng.normal(0.0, 14.0, size=b_vals.shape) * (0.45 + 0.65 * np.exp(-b_vals / 2.2))
    z += col_noise[None, :] * (0.3 + 0.7 * trans)
    # Mild pixel noise
    z += rng.normal(0.0, 5.5, size=z.shape)
    z = np.clip(z, 0.0, 520.0)

    # Slight vertical dark spike strip right at B ≈ 0
    z[:, b_vals < 0.04] *= 0.25

    # Stepped white measurement range mask along B
    mask = np.zeros_like(z, dtype=bool)
    mask |= (b_vals[None, :] < 2.06) & (absI <= 70.0)
    mask |= (b_vals[None, :] >= 2.06) & (b_vals[None, :] < 4.46) & (absI <= 56.5)
    mask |= (b_vals[None, :] >= 4.46) & (b_vals[None, :] <= 7.0) & (absI <= 28.2)
    # Tiny rounded corner step around B = 4.46 matching reference
    mask &= ~((b_vals[None, :] >= 4.42) & (b_vals[None, :] < 4.46) & (absI > 53.5))
    z_masked = np.where(mask, z, np.nan)

    cmap = theme["cmap"].copy()
    cmap.set_bad(color="white")
    im = ax.pcolormesh(b_vals, i_vals, z_masked, cmap=cmap, vmin=0, vmax=500,
                       shading="auto", rasterized=True)

    # Horizontal dashed white line at I_dc = 0
    ax.axhline(0.0, color="#FFFFFF", linestyle=(0, (6, 4)), linewidth=0.95, alpha=0.88, zorder=4)

    # Overlaid positive switching trace (orange) B ≈ 0.05..6.38 T
    bp = b_vals[(b_vals >= 0.05) & (b_vals <= 6.38)]
    p_base = (
        18.0
        + 15.0 * np.exp(-bp / 0.85)
        + 2.8 * np.exp(-((bp - 3.45) / 0.50) ** 2)
        - 4.2 * np.exp(-((bp - 4.18) / 0.22) ** 2)
        - 6.5 * np.clip((bp - 5.55) / 0.85, 0.0, 1.0)
    )
    p_spikes = (
        np.abs(rng.normal(0.0, 1.0, size=bp.shape))
        * (26.0 * np.exp(-bp / 0.68) + 8.5 * np.exp(-bp / 2.1) + 2.0)
    )
    p_jit = rng.normal(0.0, 1.4, size=bp.shape) * (0.65 + 0.55 * np.exp(-bp / 1.5))
    ip_trace = np.clip(p_base + p_spikes * 0.68 + p_jit - 3.0 * np.exp(-bp / 0.9), 4.0, 68.5)
    # Add occasional tall needle spikes for B < 1.6 T
    needle_mask = (bp < 1.55) & (rng.uniform(0, 1, size=bp.shape) > 0.94)
    ip_trace[needle_mask] = np.clip(ip_trace[needle_mask] + rng.uniform(10.0, 24.0, size=needle_mask.sum()), 10.0, 69.0)
    ax.plot(bp, ip_trace, color=theme["trace_pos"], linewidth=0.85, alpha=0.92, zorder=5)

    # Overlaid negative switching/retrapping trace (light pink/lavender) B ≈ 0.05..4.88 T
    bn = b_vals[(b_vals >= 0.05) & (b_vals <= 4.88)]
    n_base = (
        -2.2
        - 8.0 * np.exp(-bn / 0.45)
        - 6.2 * np.exp(-((bn - 3.55) / 0.48) ** 2)
        - 3.5 * np.exp(-((bn - 4.58) / 0.22) ** 2)
    )
    n_spikes = -np.abs(rng.normal(0.0, 1.0, size=bn.shape)) * (
        28.0 * np.exp(-bn / 0.38) + 4.8 * np.exp(-bn / 1.8) + 1.5
    )
    n_jit = rng.normal(0.0, 1.1, size=bn.shape)
    in_trace = np.clip(n_base + n_spikes * 0.72 + n_jit, -68.0, 0.0)
    ax.plot(bn, in_trace, color=theme["trace_neg"], linewidth=0.82, alpha=0.92, zorder=5)

    # Annotation: white arrow & 2r_c <= L
    ax.add_patch(FancyArrowPatch((2.10, -34.0), (2.56, -34.0),
                                 arrowstyle="-|>,head_length=3.0,head_width=1.8",
                                 color="#FFFFFF", linewidth=1.0, zorder=6))
    ax.text(2.31, -43.5, r"$2r_{\mathrm{c}} \leq L$", color="#FFFFFF", fontsize=9.0,
            ha="center", va="center", zorder=6)

    ax.set_xlim(0.0, 7.0)
    ax.set_ylim(-70.0, 70.0)
    ax.set_xticks([0, 1, 2, 3, 4, 5, 6, 7])
    ax.set_yticks([-60, -30, 0, 30, 60])
    ax.set_xlabel("磁场 $B$ (T)", fontsize=9.8, labelpad=6)
    ax.set_ylabel(r"$I_{\mathrm{dc}}$ (nA)", fontsize=9.8, labelpad=5)
    ax.tick_params(direction="out", length=4.0, width=0.85, labelsize=9.0,
                   right=True, labelright=False, top=False, labeltop=False)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # Secondary top axis for Landau-level filling factor ν = 94.8 / B
    ax_top = ax.twiny()
    ax_top.set_xlim(ax.get_xlim())
    nu_ticks = [40, 36, 32, 28, 24, 20, 16]
    b_ticks_top = [94.8 / nu for nu in nu_ticks]
    ax_top.set_xticks(b_ticks_top)
    ax_top.set_xticklabels([str(nu) for nu in nu_ticks])
    ax_top.tick_params(direction="out", length=4.0, width=0.85, labelsize=9.0, pad=3)
    ax_top.spines["bottom"].set_visible(False)
    ax_top.spines["left"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["top"].set_linewidth(0.85)
    ax_top.spines["top"].set_color("#111111")
    ax_top.text(0.0, 1.07, r"朗道能级填充因子 $\nu$", transform=ax_top.transAxes,
                fontsize=9.8, ha="left", va="bottom", color="#111111")

    # Inset horizontal colorbar inside upper-right white cutout of panel d
    cax_d = fig.add_axes([0.812, 0.422, 0.118, 0.015])
    cb_d = fig.colorbar(im, cax=cax_d, orientation="horizontal")
    cb_d.set_ticks([0, 200, 400])
    cb_d.ax.tick_params(labelsize=8.5, length=3.0, width=0.75, pad=2.5, direction="inout")
    cb_d.outline.set_linewidth(0.75)
    cb_d.outline.set_edgecolor("#111111")
    fig.text(0.804, 0.429, r"$\mathrm{d}V/\mathrm{d}I\ (\Omega)$", fontsize=9.0,
             ha="right", va="center", color="#111111")


def main():
    rng = np.random.default_rng(42)
    theme = _resolve_theme()

    # Exact reference aspect ratio: 1927 / 1309 = 1.4721
    fig = plt.figure(figsize=(11.0, 7.472), facecolor="#FFFFFF")

    _draw_panel_a(fig, theme, rng)
    _draw_panel_b(fig, theme, rng)
    _draw_panel_c(fig, theme, rng)
    _draw_panel_d(fig, theme, rng)

    # Panel labels (Nature bold lowercase)
    fig.text(0.010, 0.968, "a", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.320, 0.968, "b", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.606, 0.968, "c", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.010, 0.480, "d", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # Invisible corner anchors to lock exact figure bounding box & aspect ratio (1.472)
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
