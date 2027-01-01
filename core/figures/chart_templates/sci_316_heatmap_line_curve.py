import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path as MplPath
from matplotlib.colors import to_rgb, LinearSegmentedColormap
from matplotlib.transforms import Affine2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"


def _blend_white(color_hex, t):
    r, g, b = to_rgb(color_hex)
    return (r * (1 - t) + t, g * (1 - t) + t, b * (1 - t))


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if recolor:
        if pal_env or custom_env:
            base_pal = list(get_palette("auto"))
            while len(base_pal) < 12:
                base_pal.extend(base_pal)
        else:
            cm_tmp = plt.get_cmap(cmap_env)
            base_pal = [matplotlib.colors.to_hex(cm_tmp(v)) for v in np.linspace(0.08, 0.92, 12)]

        cmap_g = plt.get_cmap(cmap_env) if cmap_env else LinearSegmentedColormap.from_list("pal_g", base_pal[:8])
        c = {
            "teal": base_pal[0],
            "red": base_pal[3],
            "indigo": base_pal[2],
            "green": base_pal[4],
            "gold": base_pal[1],
            "gold_light": _blend_white(base_pal[1], 0.45),
            "lightblue": _blend_white(base_pal[6], 0.25),
            "lightgreen": _blend_white(base_pal[5], 0.35),
            "gray": base_pal[8],
            "dark": base_pal[3],
            "fixture": base_pal[7],
            "mask": base_pal[8],
            "chamber_bg": _blend_white(base_pal[1], 0.85),
            "shade_bg": _blend_white(base_pal[0], 0.84),
            "shade_edge": _blend_white(base_pal[0], 0.35),
            "chuck": _blend_white(base_pal[5], 0.55),
            "leak": "#99A2AD",
            "series_g": [matplotlib.colors.to_hex(cmap_g(v)) for v in np.linspace(0.05, 0.95, 11)],
            "cmap_plume": cmap_g,
            "recolor": True,
        }
    else:
        c = {
            "teal": "#239696",
            "red": "#E61B19",
            "indigo": "#3D3C9A",
            "green": "#1E8F24",
            "gold": "#F0B44A",
            "gold_light": "#FCE097",
            "lightblue": "#96C7DE",
            "lightgreen": "#C3DFAD",
            "gray": "#8E9094",
            "dark": "#2A3131",
            "fixture": "#444E5D",
            "mask": "#595D63",
            "chamber_bg": "#FDF5E8",
            "shade_bg": "#E7F4F6",
            "shade_edge": "#97C6CD",
            "chuck": "#D8DCDE",
            "leak": "#BFC4C8",
            "series_g": [
                "#555555", "#E23A2E", "#2865D8", "#2B9E55", "#9B62D2",
                "#C59E22", "#22B5C4", "#8C5446", "#8B8A2B", "#E86E22", "#5585C6",
            ],
            "cmap_plume": None,
            "recolor": False,
        }
    return c


def _draw_gradient_polygon(ax, poly_pts, color_hex, p_start, p_end, alpha_start=0.72, alpha_end=0.05, res=160, cmap=None):
    poly = np.asarray(poly_pts, dtype=float)
    xmin, ymin = poly.min(axis=0)
    xmax, ymax = poly.max(axis=0)
    xs = np.linspace(xmin, xmax, res)
    ys = np.linspace(ymin, ymax, res)
    X, Y = np.meshgrid(xs, ys)

    p0 = np.asarray(p_start, dtype=float)
    p1 = np.asarray(p_end, dtype=float)
    v = p1 - p0
    vlen2 = max(np.dot(v, v), 1e-9)
    t = np.clip(((X - p0[0]) * v[0] + (Y - p0[1]) * v[1]) / vlen2, 0.0, 1.0)

    rgba = np.zeros((res, res, 4), dtype=float)
    if cmap is not None:
        rgba = cmap(0.15 + 0.75 * t)
    else:
        r, g, b = to_rgb(color_hex)
        rgba[..., 0] = r
        rgba[..., 1] = g
        rgba[..., 2] = b
    rgba[..., 3] = alpha_start * (1.0 - t) + alpha_end * t

    patch = patches.Polygon(poly, closed=True, facecolor="none", edgecolor="none")
    ax.add_patch(patch)
    im = ax.imshow(
        rgba,
        extent=[xmin, xmax, ymin, ymax],
        origin="lower",
        aspect="auto",
        zorder=2,
        interpolation="bilinear",
    )
    im.set_clip_path(patch)


def _draw_crucible(ax, cx, cy, w, h, angle_deg, body_color, label, num_text, text_color="white"):
    trans = Affine2D().rotate_deg_around(cx, cy, angle_deg) + ax.transData
    # Body rectangle with slightly rounded bottom
    body = patches.FancyBboxPatch(
        (cx - w / 2, cy - h / 2),
        w,
        h,
        boxstyle="round,pad=0.0,rounding_size=0.025",
        facecolor=body_color,
        edgecolor="#1D2020",
        linewidth=1.3,
        zorder=6,
    )
    body.set_transform(trans)
    ax.add_patch(body)

    # Bottom ellipse for subtle 3D cylinder feel
    r, g, b = to_rgb(body_color)
    dark_col = (r * 0.78, g * 0.78, b * 0.78)
    bot_ell = patches.Ellipse(
        (cx, cy - h / 2 + 0.012),
        width=w * 0.96,
        height=0.045,
        facecolor=body_color,
        edgecolor="#1D2020",
        linewidth=1.2,
        zorder=5.9,
    )
    bot_ell.set_transform(trans)
    ax.add_patch(bot_ell)

    # Top rim ellipse
    rim = patches.Ellipse(
        (cx, cy + h / 2),
        width=w * 1.0,
        height=0.068,
        facecolor=dark_col,
        edgecolor="#1D2020",
        linewidth=1.3,
        zorder=7,
    )
    rim.set_transform(trans)
    ax.add_patch(rim)

    # Label inside crucible
    txt = ax.text(
        cx,
        cy - 0.018,
        label,
        ha="center",
        va="center",
        fontsize=8.3,
        fontweight="bold",
        color=text_color,
        rotation=angle_deg,
        zorder=8,
    )

    # Number circle above mouth
    rad = np.deg2rad(angle_deg)
    nx = cx - np.sin(rad) * (h / 2 + 0.072)
    ny = cy + np.cos(rad) * (h / 2 + 0.072)
    circ = patches.Circle((nx, ny), radius=0.036, facecolor="#FFFFFF", edgecolor="#1D2020", linewidth=1.1, zorder=8)
    ax.add_patch(circ)
    ax.text(nx, ny - 0.001, num_text, ha="center", va="center", fontsize=7.6, fontweight="bold", color="#1D2020", zorder=9)


def _draw_panel_a(ax, c):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Outer bell-jar chamber path
    verts = [
        (0.09, 0.06),
        (0.91, 0.06),
        (0.91, 0.71),
        (0.91, 0.90),
        (0.75, 0.96),
        (0.50, 0.96),
        (0.25, 0.96),
        (0.09, 0.90),
        (0.09, 0.71),
        (0.09, 0.06),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    chamber = patches.PathPatch(
        MplPath(verts, codes),
        facecolor=c["chamber_bg"],
        edgecolor="#111111",
        linewidth=1.8,
        zorder=0,
    )
    ax.add_patch(chamber)

    # Top vertical shaft
    shaft = patches.Rectangle((0.46, 0.82), 0.08, 0.19, facecolor=c["chuck"], edgecolor="#111111", linewidth=1.4, zorder=4)
    ax.add_patch(shaft)

    # Overlapping evaporation plumes (smooth gradients)
    left_plume = [(0.11, 0.18), (0.31, 0.13), (0.61, 0.72), (0.37, 0.74)]
    mid_plume = [(0.36, 0.15), (0.64, 0.15), (0.62, 0.73), (0.38, 0.73)]
    right_plume = [(0.69, 0.13), (0.89, 0.18), (0.63, 0.74), (0.39, 0.72)]

    _draw_gradient_polygon(
        ax, left_plume, c["teal"], (0.21, 0.16), (0.49, 0.73),
        alpha_start=0.58, alpha_end=0.14, cmap=c["cmap_plume"]
    )
    _draw_gradient_polygon(
        ax, mid_plume, c["red"], (0.50, 0.16), (0.50, 0.73),
        alpha_start=0.52, alpha_end=0.12, cmap=c["cmap_plume"]
    )
    _draw_gradient_polygon(
        ax, right_plume, c["indigo"], (0.79, 0.16), (0.51, 0.73),
        alpha_start=0.54, alpha_end=0.14, cmap=c["cmap_plume"]
    )

    # Dashed envelopes matching original clean rounded-cone look (stay inside chamber walls)
    env_left = patches.Polygon(
        [(0.102, 0.21), (0.31, 0.085), (0.62, 0.74), (0.34, 0.76)],
        closed=True, fill=False, edgecolor=c["teal"], linestyle=(0, (4, 2.2)), linewidth=1.6, zorder=4
    )
    env_mid = patches.FancyBboxPatch(
        (0.35, 0.095), 0.30, 0.655,
        boxstyle="round,pad=0.0,rounding_size=0.05",
        fill=False, edgecolor=c["red"], linestyle=(0, (4, 2.2)), linewidth=1.6, zorder=4
    )
    env_right = patches.Polygon(
        [(0.69, 0.085), (0.898, 0.21), (0.66, 0.76), (0.38, 0.74)],
        closed=True, fill=False, edgecolor=c["indigo"], linestyle=(0, (4, 2.2)), linewidth=1.6, zorder=4
    )
    ax.add_patch(env_left)
    ax.add_patch(env_mid)
    ax.add_patch(env_right)

    # Substrate holder chuck (top metallic ellipses + collar)
    holder_body = patches.Rectangle((0.34, 0.775), 0.32, 0.036, facecolor=c["chuck"], edgecolor="#111111", linewidth=1.3, zorder=6)
    ax.add_patch(holder_body)
    holder_top = patches.Ellipse((0.50, 0.812), 0.32, 0.05, facecolor="#E8ECEE", edgecolor="#111111", linewidth=1.4, zorder=7)
    ax.add_patch(holder_top)
    holder_bot = patches.Ellipse((0.50, 0.775), 0.32, 0.044, facecolor="#B9BFC3", edgecolor="#111111", linewidth=1.2, zorder=5)
    ax.add_patch(holder_bot)
    inner_plate = patches.Rectangle((0.39, 0.742), 0.22, 0.025, facecolor="#C7CDD1", edgecolor="#111111", linewidth=1.1, zorder=5.2)
    ax.add_patch(inner_plate)
    wafer = patches.Rectangle((0.405, 0.715), 0.19, 0.031, facecolor=c["lightblue"], edgecolor="#6F9EB6", linewidth=0.9, zorder=5.1)
    ax.add_patch(wafer)

    # Three 3D crucibles
    _draw_crucible(ax, 0.21, 0.20, 0.20, 0.145, 22, c["teal"], r"$\mathrm{PbCl_2}$", "1", text_color="#111111")
    _draw_crucible(ax, 0.50, 0.175, 0.20, 0.145, 0, c["red"], r"$\mathrm{SnI_2}$", "2", text_color="#FFFFFF")
    _draw_crucible(ax, 0.79, 0.20, 0.20, 0.145, -22, c["indigo"], r"$\mathrm{CsI}$", "3", text_color="#FFFFFF")

    # Small inner highlight arcs inside plumes near substrate
    arc_line = patches.Polygon(
        [(0.405, 0.715), (0.595, 0.715), (0.595, 0.746), (0.405, 0.746)],
        closed=True, facecolor=c["lightblue"], edgecolor="none", alpha=0.65, zorder=5.15
    )
    ax.add_patch(arc_line)


def _draw_panel_b(ax, c):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Heater block base
    ax.add_patch(patches.Rectangle((0.06, 0.11), 0.88, 0.095, facecolor=c["dark"], edgecolor="none", zorder=2))
    ax.add_patch(patches.Rectangle((0.06, 0.205), 0.88, 0.032, facecolor=c["red"], edgecolor="none", zorder=2))

    # Centered layered film stack
    x0, w = 0.31, 0.50
    layers = [
        (0.237, 0.035, c["gray"]),        # Si++
        (0.272, 0.112, c["lightblue"]),   # SiO2
        (0.384, 0.032, c["teal"]),        # PbCl2
        (0.416, 0.065, c["red"]),         # SnI2
        (0.481, 0.072, c["indigo"]),      # CsI
    ]
    for y0, h, col in layers:
        ax.add_patch(patches.Rectangle((x0, y0), w, h, facecolor=col, edgecolor="none", zorder=3))

    # Dotted callout lines + labels on the left
    callouts = [
        (0.517, r"$\mathrm{CsI}$"),
        (0.448, r"$\mathrm{SnI_2}$"),
        (0.400, r"$\mathrm{PbCl_2}$"),
    ]
    for yy, txt in callouts:
        ax.plot([0.14, 0.295], [yy, yy], linestyle=(0, (1.4, 2.0)), color="#8C9094", linewidth=1.35, zorder=2)
        ax.text(0.125, yy, txt, ha="right", va="center", fontsize=8.8, color="#1D2020")

    ax.text(0.50, 0.048, "后退火处理", ha="center", va="center", fontsize=9.2, color="#1D2020")


def _draw_panel_c(ax, c):
    ax.set_xlim(0.0, 1.07)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Top evaporation source fixture
    fixture_poly = [
        (0.24, 0.99), (0.76, 0.99), (0.76, 0.90),
        (0.84, 0.90), (0.84, 0.87), (0.69, 0.87),
        (0.69, 0.92), (0.62, 0.92), (0.60, 0.83),
        (0.56, 0.83), (0.56, 0.92), (0.44, 0.92),
        (0.44, 0.83), (0.40, 0.83), (0.38, 0.92),
        (0.31, 0.92), (0.31, 0.87), (0.16, 0.87),
        (0.16, 0.90), (0.24, 0.90),
    ]
    ax.add_patch(patches.Polygon(fixture_poly, closed=True, facecolor=c["fixture"], edgecolor="none", zorder=5))

    # Central gold source bead
    source_box = patches.FancyBboxPatch(
        (0.455, 0.842), 0.09, 0.072,
        boxstyle="round,pad=0.0,rounding_size=0.015",
        facecolor=c["gold"], edgecolor="none", zorder=6
    )
    ax.add_patch(source_box)
    ax.add_patch(patches.Ellipse((0.50, 0.875), 0.055, 0.032, facecolor=c["gold_light"], edgecolor="none", zorder=6.2))

    # Tapered smooth deposition vapor beam
    beam_poly = [(0.455, 0.842), (0.545, 0.842), (0.70, 0.42), (0.30, 0.42)]
    _draw_gradient_polygon(
        ax, beam_poly, c["gold"], (0.50, 0.842), (0.50, 0.42),
        alpha_start=0.68, alpha_end=0.04, cmap=c["cmap_plume"]
    )

    # Shadow mask with two openings
    mask_segs = [(0.11, 0.25), (0.43, 0.14), (0.64, 0.25)]
    for mx, mw in mask_segs:
        ax.add_patch(patches.Rectangle((mx, 0.398), mw, 0.016, facecolor=c["mask"], edgecolor="none", zorder=5))
    ax.text(0.90, 0.42, "掩膜版", ha="left", va="center", fontsize=8.3, color="#1D2020")

    # Au electrodes on top of film
    for ax_x in (0.33, 0.56):
        ax.add_patch(patches.Rectangle((ax_x, 0.312), 0.11, 0.052, facecolor=c["gold"], edgecolor="none", zorder=4))
        ax.text(ax_x + 0.055, 0.338, "Au", ha="center", va="center", fontsize=8.0, color="#1D2020", zorder=5)

    # Layered device stack
    ax.add_patch(patches.Rectangle((0.20, 0.252), 0.60, 0.060, facecolor=c["lightgreen"], edgecolor="none", zorder=3))
    ax.add_patch(patches.Rectangle((0.20, 0.167), 0.60, 0.085, facecolor=c["lightblue"], edgecolor="none", zorder=3))
    ax.add_patch(patches.Rectangle((0.20, 0.105), 0.60, 0.062, facecolor=c["gray"], edgecolor="none", zorder=3))

    ax.text(0.50, 0.282, r"$\mathrm{CsSnI_3}$ 基薄膜", ha="center", va="center", fontsize=8.1, color="#1D2020", zorder=4)
    ax.text(0.50, 0.210, r"$\mathrm{SiO_2}$", ha="center", va="center", fontsize=8.4, color="#1D2020", zorder=4)
    ax.text(0.50, 0.136, r"$\mathrm{Si^{++}}$", ha="center", va="center", fontsize=8.4, color="#1D2020", zorder=4)

    ax.text(0.50, 0.048, "Au 电极沉积", ha="center", va="center", fontsize=9.2, color="#1D2020")


def _draw_panel_d(ax, c):
    # Shaded region (without PbCl2)
    ax.axvspan(3.5, 11.4, facecolor=c["shade_bg"], edgecolor="none", zorder=0)
    ax.axvline(11.4, color=c["shade_edge"], linestyle=(0, (1.5, 2.2)), linewidth=1.0, zorder=1)
    ax.text(7.9, 24.5, r"不含 $\mathrm{PbCl_2}$ 的导体", rotation=90, ha="center", va="center", fontsize=8.0, color="#1D2020", zorder=2)

    # Bar data for mobility (left y-axis)
    bar_x = np.array([20.0, 25.0])
    bar_h = np.array([33.3, 14.4])
    ax.bar(bar_x, bar_h, width=3.3, color=c["teal"], edgecolor="#111111", linewidth=0.75, zorder=3, label=r"$\mu_{\mathrm{FE}}$")

    # Individual scatter measurements at bar tops
    rng = np.random.default_rng(316)
    pts20 = np.array([31.9, 32.2, 32.4, 32.8, 33.1, 33.3, 33.6, 33.9, 34.4, 34.8, 35.1])
    pts25 = np.array([13.2, 13.5, 13.7, 13.9, 14.1, 14.3, 14.6, 14.9, 15.2, 15.5, 15.9])
    ax.scatter(np.full_like(pts20, 20.0) + rng.uniform(-0.18, 0.18, len(pts20)), pts20,
               s=20, facecolor="#111111", edgecolor="none", zorder=5)
    ax.scatter(np.full_like(pts25, 25.0) + rng.uniform(-0.18, 0.18, len(pts25)), pts25,
               s=20, facecolor="#111111", edgecolor="none", zorder=5)

    # Left axis formatting
    ax.set_xlim(3.5, 31.0)
    ax.set_ylim(0, 50)
    ax.set_xticks([10, 20, 25])
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel(r"$\mathrm{PbCl_2}$ 比例 (at.%)", fontsize=9.0, labelpad=4)
    ax.set_ylabel(r"$\mu_{\mathrm{FE}}$ ($\mathrm{cm^2\ V^{-1}\ s^{-1}}$)", fontsize=9.0, color=c["teal"], labelpad=3)
    ax.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.8)

    # Subtle axis break symbol on bottom spine between 3.5 and 10
    bx = 7.45
    ax.plot([bx - 0.35, bx + 0.35], [0, 0], color="#FFFFFF", linewidth=2.6, zorder=6, clip_on=False)
    for dx in (-0.28, 0.18):
        ax.plot([bx + dx - 0.22, bx + dx + 0.22], [-1.05, 1.05], color="#111111", linewidth=0.9, zorder=7, clip_on=False)

    # Right axis for Ion/Ioff
    ax2 = ax.twinx()
    rx = np.array([10.0, 20.0, 25.0])
    ry_log = np.array([2.55, 8.48, 7.86])
    ry_err_low = np.array([2.55 - 1.92, 8.48 - 7.98, 7.86 - 7.42])
    ry_err_high = np.array([2.98 - 2.55, 8.76 - 8.48, 8.18 - 7.86])
    y_vals = 10.0 ** ry_log
    y_err = np.vstack([y_vals - 10.0 ** (ry_log - ry_err_low), 10.0 ** (ry_log + ry_err_high) - y_vals])

    ax2.set_yscale("log")
    ax2.set_ylim(10**1, 10**11)
    ax2.set_yticks([10**1, 10**3, 10**5, 10**7, 10**9, 10**11])
    ax2.set_ylabel(r"$I_{\mathrm{on}}/I_{\mathrm{off}}$", fontsize=8.8, color=c["red"], rotation=-90, labelpad=7)
    ax2.tick_params(axis="y", labelsize=8.0, length=3.2, width=0.8)

    ax2.plot(rx, y_vals, color="#111111", linewidth=0.85, zorder=6)
    ax2.errorbar(rx, y_vals, yerr=y_err, fmt="o", color=c["red"], markerfacecolor=c["red"],
                 markeredgecolor="#111111", markeredgewidth=0.75, markersize=7.2,
                 ecolor="#111111", elinewidth=0.85, capsize=0, zorder=7, label=r"$I_{\mathrm{on}}/I_{\mathrm{off}}$")

    # Top legends matching reference layout
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1, l1, loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=8.0, handlelength=2.1)
    ax2.legend(h2, l2, loc="upper right", bbox_to_anchor=(0.95, 0.99), frameon=False, fontsize=8.0, handlelength=2.4)

    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_linewidth(0.85)
        ax2.spines[sp].set_linewidth(0.85)


def _transfer_curve(vgs, v_th=18.0, ss=0.95, i_on=3.6e-3, i_off=2.5e-12):
    # Smooth realistic p-type TFT transfer curve (log space transition)
    s = 1.0 / (1.0 + np.exp((vgs - v_th) / ss))
    on_part = i_on * np.power(np.clip((22.0 - vgs) / 62.0, 0.0, 1.4), 1.65)
    # Smooth subthreshold exponential
    sub_exp = i_on * 0.018 * np.exp(-(vgs - (v_th - 8.0)) / (ss * 1.15))
    curr = np.minimum(np.maximum(on_part, 1e-13), sub_exp)
    curr = np.where(vgs < v_th - 10.0, on_part * 0.85 + sub_exp * 0.15, curr)
    # Combine with realistic off-floor
    smooth = 1.0 / (1.0 + np.exp((vgs - (v_th - 4.5)) / 2.2))
    val = smooth * on_part + (1.0 - smooth) * np.minimum(on_part, sub_exp)
    # Floor around vgs = 23 V with gentle rise at high positive bias (GIDL)
    gidl = 8e-11 * np.exp(np.clip((vgs - 33.0) / 5.5, -20.0, 2.5))
    return np.maximum(val, i_off) + gidl * (vgs > 22.0)


def _build_realistic_transfer(v_fwd, shift=0.0, noise_seed=1, i_min=2e-12):
    rng = np.random.default_rng(noise_seed)
    v = v_fwd - shift
    # Piece-wise smooth log10 current curve matched closely to Nat Electron Fig 1e
    log_on = np.log10(3.6e-3) - 0.016 * (v + 40.0) - 0.00018 * np.clip(v + 40.0, 0, None) ** 2.02
    # Sharp drop starting around v = 4 V -> 22 V
    drop = 0.08 * np.clip(v - 2.0, 0, None) ** 1.72
    log_i = log_on - drop
    log_i = np.clip(log_i, np.log10(i_min), -2.4)
    # After minimum (~22 V), bounce gently to ~1e-10..3e-11
    post = v > 22.0
    if np.any(post):
        vp = v[post] - 22.0
        bump = -10.9 + 0.55 * np.sin(vp * 0.22) - 0.025 * (vp - 10.0) ** 2 * 0.1 + 0.03 * vp
        log_i[post] = np.clip(bump + rng.normal(0, 0.14, np.sum(post)), -11.5, -9.7)
    # Tiny measurement ripple near bottom transition
    near_bot = (v > 18.0) & (v <= 24.0)
    log_i[near_bot] += rng.normal(0, 0.16, np.sum(near_bot))
    return 10.0 ** log_i


def _draw_panel_e(ax, c):
    # CsSnI3 reference (nearly flat conductor)
    v_ref = np.linspace(-40, 40, 80)
    i_ref = 7.8e-3 * (10.0 ** (-0.0042 * (v_ref + 40.0)))
    ax.plot(v_ref, i_ref, color=c["red"], linewidth=1.6, zorder=4)
    ax.text(28, 1.35e-2, r"$\mathrm{CsSnI_3}$", ha="center", va="bottom", fontsize=8.4, color=c["red"])

    # Dual sweep PbCl2 20 at%
    v_fwd = np.linspace(-40, 40, 85)
    v_rev = np.linspace(40, -40, 85)
    i_fwd = _build_realistic_transfer(v_fwd, shift=1.8, noise_seed=12, i_min=1.2e-12)
    i_rev = _build_realistic_transfer(v_rev, shift=-2.6, noise_seed=24, i_min=1.6e-12)
    # Slight dip at bottom for reverse sweep
    dip_idx = np.argmin(np.abs(v_fwd - 24.0))
    i_fwd[dip_idx] = 1.1e-12

    ax.plot(v_fwd, i_fwd, color="#111111", linewidth=0.55, zorder=5)
    ax.plot(v_rev, i_rev, color="#111111", linewidth=0.55, zorder=5)
    ax.scatter(v_fwd, i_fwd, s=24, facecolor=c["teal"], edgecolor="#111111", linewidth=0.55, zorder=6)
    ax.scatter(v_rev, i_rev, s=24, facecolor=c["teal"], edgecolor="#111111", linewidth=0.55, zorder=6)

    # Leakage current IG dashed trace
    rng = np.random.default_rng(77)
    v_g = np.linspace(-40, 40, 120)
    log_ig = -10.9 + 0.55 * rng.normal(0, 1.0, len(v_g))
    log_ig[v_g > 20] = -9.95 + 0.12 * rng.normal(0, 1.0, np.sum(v_g > 20))
    log_ig = np.clip(log_ig, -12.3, -9.2)
    ax.plot(v_g, 10.0 ** log_ig, color=c["leak"], linestyle=(0, (2.0, 1.5)), linewidth=0.85, zorder=2)

    # IG label + arrow
    ax.annotate(
        r"$I_{\mathrm{G}}$",
        xy=(-27, 4.0e-12),
        xytext=(-42, 4.5e-12),
        ha="left",
        va="center",
        fontsize=7.8,
        color="#666A6E",
        arrowprops=dict(arrowstyle="->", color="#1D2020", lw=0.8, shrinkA=1, shrinkB=1),
        zorder=7,
    )

    # Sweep direction arrows
    ax.annotate("", xy=(12.2, 4.5e-7), xytext=(16.0, 1.5e-8),
                arrowprops=dict(arrowstyle="->", color=c["teal"], lw=1.25), zorder=8)
    ax.annotate("", xy=(26.6, 1.4e-6), xytext=(24.8, 3.5e-8),
                arrowprops=dict(arrowstyle="->", color=c["teal"], lw=1.25), zorder=8)

    # Metrics text block (well clear of curve)
    ax.text(
        -44.0, 1.15e-7,
        r"$\mu_{\mathrm{FE}}$=33.8 $\mathrm{cm^2\ V^{-1}\ s^{-1}}$" + "\n"
        + r"$I_{\mathrm{on}}/I_{\mathrm{off}}$=$8.2\times 10^8$" + "\n"
        + r"亚阈值摆幅=0.5 $\mathrm{V\ dec^{-1}}$",
        ha="left", va="center", fontsize=6.6, color="#1D2020", linespacing=1.55, zorder=8
    )

    # PbCl2 20 at% teal label
    ax.text(32.0, 3.6e-4, r"$\mathrm{PbCl_2}$" + "\n20 at%", ha="center", va="center",
            fontsize=8.0, color=c["teal"], linespacing=1.25)

    ax.set_yscale("log")
    ax.set_xlim(-47, 47)
    ax.set_ylim(10**-12.5, 10**-1.2)
    ax.set_xticks([-40, -20, 0, 20, 40])
    ax.set_yticks([10**-12, 10**-10, 10**-8, 10**-6, 10**-4, 10**-2])
    ax.set_xlabel(r"$V_{\mathrm{GS}}$ (V)", fontsize=9.0, labelpad=4)
    ax.set_ylabel(r"$|I_{\mathrm{DS}}|$ (A)", fontsize=9.0, labelpad=3)
    ax.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def _draw_panel_f(ax, c):
    vds = np.linspace(0, -50, 120)
    # 7 curves corresponding to VGS = 10, 0, -10, -20, -30, -40, -50 V
    params = [
        (0.015, 10.0, 0.0002),
        (0.105, 13.0, 0.0006),
        (0.56,  16.0, 0.0028),
        (1.06,  21.0, 0.0066),
        (1.56,  26.0, 0.0108),
        (2.05,  32.0, 0.0152),
        (2.50,  38.0, 0.0195),
    ]
    # Scale slightly for crisp match to reference (-0.13, -0.71, -1.35, -2.01, -2.66, -3.28, -3.80 mA)
    targets = [-0.015, -0.14, -0.71, -1.36, -2.02, -2.66, -3.28, -3.80]
    shapes = [
        (0.000, 12.0, 0.001),
        (0.120, 14.0, 0.0005),
        (0.570, 16.5, 0.0028),
        (1.040, 21.0, 0.0064),
        (1.520, 26.5, 0.0100),
        (1.960, 32.0, 0.0140),
        (2.380, 38.0, 0.0180),
        (2.740, 44.0, 0.0212),
    ]
    x = np.abs(vds)
    for target, (a, vk, lam) in zip(targets[1:], shapes[1:]):
        raw = a * np.tanh(x / vk) + lam * x
        raw *= abs(target) / raw[-1]
        ax.plot(vds, -raw, color=c["teal"], linewidth=1.65, zorder=4)

    # Smooth curved downward sweep arrow across curves
    ax.annotate(
        "",
        xy=(-28.5, -2.88),
        xytext=(-45.2, -0.10),
        arrowprops=dict(
            arrowstyle="->,head_width=0.22,head_length=0.35",
            color="#1D2020",
            lw=0.95,
            connectionstyle="arc3,rad=0.22",
        ),
        zorder=6,
    )

    ax.text(-25.0, -4.12, r"10 至 $-$50 V, $\Delta V_{\mathrm{GS}} = -$10 V",
            ha="center", va="center", fontsize=8.0, color="#1D2020")

    ax.set_xlim(-55, 5)
    ax.set_ylim(-4.45, 0.15)
    ax.set_xticks([-50, -40, -30, -20, -10, 0])
    ax.set_yticks([-4, -3, -2, -1, 0])
    ax.set_xlabel(r"$V_{\mathrm{DS}}$ (V)", fontsize=9.0, labelpad=4)
    ax.set_ylabel(r"$|I_{\mathrm{DS}}|$ (mA)", fontsize=9.0, labelpad=2)
    ax.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def _draw_panel_g(ax, c):
    v = np.linspace(-40, 40, 120)
    labels = [
        "第 1 次", "第 10 次", "第 20 次", "第 30 次", "第 40 次",
        "第 50 次", "第 60 次", "第 70 次", "第 80 次", "第 90 次", "第 100 次",
    ]
    shifts = np.linspace(-0.8, 1.3, len(labels))
    for i, (lab, sh) in enumerate(zip(labels, shifts)):
        curr = _build_realistic_transfer(v, shift=sh, noise_seed=100 + i * 7, i_min=1.0e-12)
        # Keep the 11 curves ultra-tight like the original
        if i > 0:
            v_off = sh * 0.65
            curr = _build_realistic_transfer(v - v_off, shift=0.2, noise_seed=200 + i, i_min=1.2e-12)
        # Add clean sharp dip around 19-22 V
        log_c = np.log10(curr)
        if i == 0:
            base_log = log_c.copy()
        else:
            log_c = 0.72 * base_log + 0.28 * log_c + (i - 5) * 0.025
        # Subtle high-bias tail rise around 36..40 V matching reference
        tail = v > 32.0
        log_c[tail] = -10.8 + 0.14 * (v[tail] - 32.0) + np.sin(i * 0.9) * 0.18
        ax.plot(v, 10.0 ** np.clip(log_c, -12.3, -2.35), color=c["series_g"][i], linewidth=1.35, label=lab, zorder=3 + i * 0.05)

    ax.set_yscale("log")
    ax.set_xlim(-47, 47)
    ax.set_ylim(10**-12.4, 10**-1.5)
    ax.set_xticks([-40, -20, 0, 20, 40])
    ax.set_yticks([10**-12, 10**-11, 10**-10, 10**-9, 10**-8, 10**-7, 10**-6, 10**-5, 10**-4, 10**-3, 10**-2])
    ax.set_xlabel(r"$V_{\mathrm{GS}}$ (V)", fontsize=9.0, labelpad=4)
    ax.set_ylabel(r"$|I_{\mathrm{DS}}|$ (A)", fontsize=9.0, labelpad=3)
    ax.tick_params(axis="both", labelsize=7.9, length=3.2, width=0.8)

    leg = ax.legend(
        title="测量轮次",
        loc="lower left",
        bbox_to_anchor=(0.01, 0.015),
        frameon=False,
        fontsize=6.8,
        title_fontsize=7.3,
        handlelength=1.6,
        labelspacing=0.22,
        borderaxespad=0.25,
    )
    leg._legend_box.align = "left"

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def _draw_panel_h(ax, c):
    t = np.array([
        0, 50, 100, 150, 200, 300, 400, 500, 600, 700, 800, 900, 1000,
        1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800, 1900, 2000
    ], dtype=float)
    y_pb = np.array([
        1.00, 0.83, 0.77, 0.75, 0.73, 0.70, 0.68, 0.66, 0.645, 0.635, 0.62,
        0.605, 0.592, 0.585, 0.576, 0.568, 0.562, 0.556, 0.550, 0.544, 0.538, 0.535, 0.530
    ])
    y_cs = np.array([
        1.00, 0.67, 0.49, 0.45, 0.415, 0.382, 0.358, 0.312, 0.285, 0.270, 0.258,
        0.248, 0.245, 0.236, 0.228, 0.214, 0.208, 0.204, 0.201, 0.199, 0.196, 0.193, 0.190
    ])
    # Match exact marker cadence (slightly fewer early points like ref)
    idx_pb = np.array([0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22])
    idx_cs = np.array([0, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22])

    # Tiny vertical jitter bars matching original subtle noise ticks on CsSnI3
    rng = np.random.default_rng(31)
    y_cs_err = np.zeros_like(t)
    y_cs_err[idx_cs[1:8]] = rng.uniform(0.015, 0.032, 7)

    ax.plot(t[idx_pb], y_pb[idx_pb], color=c["teal"], linewidth=1.45, zorder=4)
    ax.scatter(t[idx_pb], y_pb[idx_pb], s=32, facecolor=c["teal"], edgecolor="#111111", linewidth=0.55,
               zorder=5, label=r"$\mathrm{PbCl_2}$")

    ax.errorbar(t[idx_cs], y_cs[idx_cs], yerr=y_cs_err[idx_cs], color=c["dark"], linewidth=1.35,
                elinewidth=0.75, capsize=0, zorder=3)
    ax.scatter(t[idx_cs], y_cs[idx_cs], s=30, facecolor=c["dark"], edgecolor="#111111", linewidth=0.55,
               zorder=4, label=r"$\mathrm{CsSnI_3}$")

    # Legend with line + marker matching reference
    handles = [
        plt.Line2D([0], [0], color=c["teal"], lw=1.4, marker="o", markersize=5.8,
                   markerfacecolor=c["teal"], markeredgecolor="#111111", markeredgewidth=0.55),
        plt.Line2D([0], [0], color=c["dark"], lw=1.35, marker="o", markersize=5.6,
                   markerfacecolor=c["dark"], markeredgecolor="#111111", markeredgewidth=0.55),
    ]
    ax.legend(handles, [r"$\mathrm{PbCl_2}$", r"$\mathrm{CsSnI_3}$"],
              loc="upper right", bbox_to_anchor=(0.97, 0.99), frameon=False, fontsize=8.3,
              handlelength=2.2, labelspacing=0.65)

    ax.text(65, 0.055, r"$V_{\mathrm{DS}} = V_{\mathrm{GS}} = -$40 V", ha="left", va="center", fontsize=8.2, color="#1D2020")

    ax.set_xlim(-160, 2180)
    ax.set_ylim(0.0, 1.06)
    ax.set_xticks([0, 1000, 2000])
    ax.set_xticklabels(["0", "1,000", "2,000"])
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel("偏置应力时间 (s)", fontsize=9.0, labelpad=4)
    ax.set_ylabel("归一化漏极电流", fontsize=9.0, labelpad=4)
    ax.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def _draw_panel_i(ax, c):
    # Benchmark scatter data
    ax.scatter([10**5.70], [0.9], marker="s", s=46, facecolor=c["red"], edgecolor="#111111", linewidth=0.7,
               label=r"$\mathrm{Sn^{2+}}$", zorder=5)
    ax.scatter([10**5.12], [3.5], marker="s", s=46, facecolor=c["indigo"], edgecolor="#111111", linewidth=0.7,
               label=r"$\mathrm{Pb^{2+}}$", zorder=5)
    ax.scatter([10**5.12], [23.6], marker="s", s=46, facecolor=c["green"], edgecolor="#111111", linewidth=0.7,
               label=r"$\mathrm{Mn^{2+}}$", zorder=5)
    ax.scatter([10**8.88], [33.8], marker="*", s=185, facecolor=c["red"], edgecolor="#111111", linewidth=0.8, zorder=6)

    ax.text(10**8.88, 37.8, "本研究", ha="center", va="bottom", fontsize=8.5, color="#1D2020", zorder=7)

    ax.set_xscale("log")
    ax.set_xlim(10**2.9, 10**10.8)
    ax.set_ylim(-5, 50)
    ax.set_xticks([10**4, 10**6, 10**8, 10**10])
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel(r"$I_{\mathrm{on}}/I_{\mathrm{off}}$", fontsize=9.0, labelpad=4)
    ax.set_ylabel(r"$\mu_{\mathrm{FE}}$ ($\mathrm{cm^2\ V^{-1}\ s^{-1}}$)", fontsize=9.0, labelpad=3)
    ax.tick_params(axis="both", labelsize=8.0, length=3.2, width=0.8)

    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=8.2,
              handletextpad=0.35, labelspacing=0.45)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def main():
    c = _resolve_colors()
    fig = plt.figure(figsize=(9.0, 10.44), facecolor="#FFFFFF")

    # Explicit Nature Electronics 3x3 layout matching 1789x2076 aspect (0.862)
    ax_a = fig.add_axes([0.032, 0.705, 0.285, 0.275])
    ax_b = fig.add_axes([0.365, 0.705, 0.295, 0.275])
    ax_c = fig.add_axes([0.700, 0.705, 0.282, 0.275])

    ax_d = fig.add_axes([0.064, 0.390, 0.220, 0.272])
    ax_e = fig.add_axes([0.436, 0.390, 0.220, 0.272])
    ax_f = fig.add_axes([0.742, 0.390, 0.228, 0.272])

    ax_g = fig.add_axes([0.068, 0.060, 0.220, 0.268])
    ax_h = fig.add_axes([0.436, 0.060, 0.220, 0.268])
    ax_i = fig.add_axes([0.742, 0.060, 0.228, 0.268])

    _draw_panel_a(ax_a, c)
    _draw_panel_b(ax_b, c)
    _draw_panel_c(ax_c, c)
    _draw_panel_d(ax_d, c)
    _draw_panel_e(ax_e, c)
    _draw_panel_f(ax_f, c)
    _draw_panel_g(ax_g, c)
    _draw_panel_h(ax_h, c)
    _draw_panel_i(ax_i, c)

    # Panel letters a–i in Nature bold lowercase style
    letters = [
        ("a", 0.014, 0.972), ("b", 0.352, 0.972), ("c", 0.688, 0.972),
        ("d", 0.014, 0.668), ("e", 0.368, 0.668), ("f", 0.688, 0.668),
        ("g", 0.014, 0.335), ("h", 0.368, 0.335), ("i", 0.688, 0.335),
    ]
    for ch, lx, ly in letters:
        fig.text(lx, ly, ch, fontsize=11.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
