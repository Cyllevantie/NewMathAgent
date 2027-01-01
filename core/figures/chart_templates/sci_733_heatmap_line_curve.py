# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, Polygon, Rectangle, FancyArrowPatch, Ellipse
import numpy as np
from scipy.interpolate import make_interp_spline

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


def _sample_colors(pal, n):
    if len(pal) >= n:
        return [pal[i] for i in range(n)]
    rgb = np.array([mcolors.to_rgb(c) for c in pal])
    xs_old = np.linspace(0, 1, len(rgb))
    xs_new = np.linspace(0, 1, n)
    out = []
    for x in xs_new:
        r = float(np.interp(x, xs_old, rgb[:, 0]))
        g = float(np.interp(x, xs_old, rgb[:, 1]))
        b = float(np.interp(x, xs_old, rgb[:, 2]))
        out.append(mcolors.to_hex((r, g, b)))
    return out


def _build_colors():
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = _sample_colors(pal, 7)
        xrd_colors = _sample_colors(pal, 7)
        c_br = pal[0]
        c_ocn = pal[1] if len(pal) > 1 else pal[0]
        c_accent = pal[2 % len(pal)]
        c_sphere = pal[0]
        c_i_edge = pal[0]
        c_i_fill_l = mcolors.to_rgba(pal[0], 0.30)
        c_i_fill_r = mcolors.to_rgba(pal[1 % len(pal)], 0.32)
        c_j_edge = pal[1 % len(pal)]
        c_j_fill = mcolors.to_rgba(pal[1 % len(pal)], 0.32)
        if cmap_name:
            giwaxs_cmap = plt.get_cmap(cmap_name)
        else:
            dark_c = tuple(max(0.0, v * 0.22) for v in mcolors.to_rgb(pal[0]))
            mid_c = mcolors.to_rgb(pal[len(pal) // 2])
            hi_c = tuple(min(1.0, v * 0.35 + 0.65) for v in mcolors.to_rgb(pal[-1]))
            giwaxs_cmap = mcolors.LinearSegmentedColormap.from_list(
                "pal_giwaxs", [dark_c, mcolors.to_rgb(pal[0]), mid_c, hi_c]
            )
    else:
        xrd_colors = [
            "#0F1D3A",  # 50% Br
            "#113B74",  # +1%
            "#2B7BB9",  # +3%
            "#64BDB5",  # +5%
            "#DFC06C",  # +10%
            "#B38725",  # +15%
            "#EA9B2E",  # +20%
        ]
        c_br = "#DEC06B"
        c_ocn = "#1F78B4"
        c_accent = "#46B8B0"
        c_sphere = "#18335E"
        c_i_edge = "#B88A16"
        c_i_fill_l = "#E3EAA8"
        c_i_fill_r = "#B8D3EE"
        c_j_edge = "#1B4F8A"
        c_j_fill = "#B8D3EE"
        if cmap_name:
            giwaxs_cmap = plt.get_cmap(cmap_name)
        else:
            giwaxs_cmap = mcolors.LinearSegmentedColormap.from_list(
                "ref_giwaxs",
                [
                    (0.00, "#0A1B36"),
                    (0.16, "#14406B"),
                    (0.34, "#2779A6"),
                    (0.54, "#5BB5B5"),
                    (0.72, "#9AD0BC"),
                    (0.87, "#D3E4B5"),
                    (1.00, "#F6F2C2"),
                ],
            )

    return {
        "xrd": xrd_colors,
        "br": c_br,
        "ocn": c_ocn,
        "accent": c_accent,
        "sphere": c_sphere,
        "i_edge": c_i_edge,
        "i_fill_l": c_i_fill_l,
        "i_fill_r": c_i_fill_r,
        "j_edge": c_j_edge,
        "j_fill": c_j_fill,
        "cmap": giwaxs_cmap,
        "has_discrete": has_discrete,
    }


def _draw_glossy_sphere(ax, cx, cy, r, base_rgb, dark_rgb=None, hi_rgb=(1, 1, 1), zorder=10, edge_lw=0.0):
    base_rgb = np.array(mcolors.to_rgb(base_rgb))
    if dark_rgb is None:
        dark_rgb = base_rgb * 0.28
    else:
        dark_rgb = np.array(mcolors.to_rgb(dark_rgb))
    hi_rgb = np.array(hi_rgb)

    layers = 9
    for k in range(layers):
        t = k / (layers - 1)
        rr = r * (1.0 - 0.78 * t)
        ox = -r * 0.24 * t
        oy = r * 0.26 * t
        if t < 0.55:
            u = t / 0.55
            col = dark_rgb * (1 - u) + base_rgb * u
        else:
            u = (t - 0.55) / 0.45
            col = base_rgb * (1 - u) + hi_rgb * (0.85 * u)
        ec = tuple(dark_rgb * 0.85) if (k == 0 and edge_lw > 0) else "none"
        ax.add_patch(
            Circle(
                (cx + ox, cy + oy),
                rr,
                facecolor=tuple(np.clip(col, 0, 1)),
                edgecolor=ec,
                linewidth=edge_lw if k == 0 else 0,
                zorder=zorder + k * 0.01,
            )
        )


def _panel_a(fig, colors):
    ax = fig.add_axes([0.062, 0.728, 0.280, 0.238])
    labels = [
        r"$\mathrm{I^-}$",
        r"$\mathrm{Br^-}$",
        r"$\mathrm{Cl^-}$",
        r"$\mathrm{OCN^-}$",
        r"$\mathrm{SCN^-}$",
        r"$\mathrm{BF_4^-}$",
        r"$\mathrm{PF_6^-}$",
        r"$\mathrm{BCl_4^-}$",
        r"$\mathrm{C_6H_6S^-}$",
    ]
    radii = np.array([0.220, 0.197, 0.181, 0.197, 0.217, 0.220, 0.259, 0.290, 0.379])
    xs = np.arange(1, len(labels) + 1)

    for x, y in zip(xs, radii):
        ax.plot([x, x], [0.15, y], color="#8E949E", linestyle="--", linewidth=0.85, zorder=1)

    edge_col = colors["sphere"] if not colors["has_discrete"] else colors["ocn"]
    ax.plot(
        xs, radii, linestyle="none", marker="D", markersize=5.2,
        markerfacecolor="#FFFFFF", markeredgecolor=edge_col, markeredgewidth=1.25, zorder=3
    )

    y_offsets = [0.0085, 0.0085, 0.0085, 0.0085, 0.0095, 0.0095, 0.0095, 0.0095, 0.0095]
    x_offsets = [0.0, 0.0, 0.0, 0.0, -0.10, 0.16, 0.0, 0.0, -0.05]
    for x, y, lbl, dx, dy in zip(xs, radii, labels, x_offsets, y_offsets):
        ax.text(x + dx, y + dy, lbl, ha="center", va="bottom", fontsize=9.8, color="#111111")

    ax.set_xlim(0.45, 9.55)
    ax.set_ylim(0.15, 0.405)
    ax.set_xticks([])
    ax.set_yticks([0.15, 0.20, 0.25, 0.30, 0.35, 0.40])
    ax.set_yticklabels(["0.15", "0.20", "0.25", "0.30", "0.35", "0.40"], fontsize=9.5)
    ax.set_ylabel("离子半径 (nm)", fontsize=10.2, labelpad=6)
    ax.set_xlabel("卤素与拟卤素", fontsize=10.2, labelpad=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="y", width=0.85, length=3.5)

    fig.text(0.008, 0.968, "a", fontsize=13.5, fontweight="bold", va="top", ha="left")


def _panel_b(fig, colors):
    ax = fig.add_axes([0.445, 0.728, 0.270, 0.238])

    # Tolerance factor curve matching reference shape
    r_curve = np.linspace(0.180, 0.340, 200)
    t_curve = (0.207 + 0.138) / (np.sqrt(2.0) * (r_curve + 0.138))
    # Gentle scale tuning so curve passes cleanly through the plotted points
    pts_r = np.array([0.197, 0.206, 0.207, 0.218, 0.219, 0.220, 0.236, 0.256, 0.299])
    pts_t = np.array([1.008, 1.001, 1.000, 0.9915, 0.9905, 0.9895, 0.975, 0.962, 0.936])
    # Fit smooth quadratic through points
    coef = np.polyfit(pts_r, pts_t, 2)
    t_curve = np.polyval(coef, r_curve)

    ax.plot(r_curve, t_curve, color="#6C737F", linestyle="--", linewidth=0.95, zorder=1)

    sph_base = colors["sphere"] if not colors["has_discrete"] else colors["ocn"]
    for rx, ty in zip(pts_r, pts_t):
        _draw_glossy_sphere_data(ax, rx, ty, radius_pt=3.2, base_color=sph_base, zorder=4)

    # Labels for larger ions
    ax.text(0.238, 0.978, r"$\mathrm{PF_6^-}$", fontsize=9.5, ha="left", va="bottom", color="#111111")
    ax.text(0.260, 0.965, r"$\mathrm{BCl_4^-}$", fontsize=9.5, ha="left", va="bottom", color="#111111")
    ax.text(0.300, 0.939, r"$\mathrm{C_6H_6S^-}$", fontsize=9.5, ha="left", va="bottom", color="#111111")

    # Zoom box (teal)
    z_col = colors["accent"]
    rect = Rectangle((0.189, 0.985), 0.039, 0.029, fill=False, edgecolor=z_col, linewidth=1.05, zorder=3)
    ax.add_patch(rect)

    # Arrow from zoom box to inset
    arrow = FancyArrowPatch(
        (0.228, 1.000), (0.285, 1.014),
        arrowstyle="-|>,head_length=5,head_width=3",
        color=z_col, linewidth=1.05, mutation_scale=1.0, zorder=3
    )
    ax.add_patch(arrow)

    ax.set_xlim(0.149, 0.415)
    ax.set_ylim(0.920, 1.041)
    ax.set_xticks([0.15, 0.20, 0.25, 0.30, 0.35, 0.40])
    ax.set_xticklabels(["0.15", "0.20", "0.25", "0.30", "0.35", "0.40"], fontsize=9.3)
    ax.set_yticks([0.92, 0.94, 0.96, 0.98, 1.00, 1.02, 1.04])
    ax.set_yticklabels(["0.92", "0.94", "0.96", "0.98", "1.00", "1.02", "1.04"], fontsize=9.3)
    ax.set_xlabel("有效半径 (nm)", fontsize=10.2, labelpad=6)
    ax.set_ylabel("容忍因子", fontsize=10.2, labelpad=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(width=0.85, length=3.5)

    # Inset axis
    ax_in = fig.add_axes([0.606, 0.842, 0.110, 0.120])
    r_in = np.linspace(0.1955, 0.2275, 120)
    ax_in.plot(r_in, np.polyval(coef, r_in), color="#5C636F", linestyle="--", linewidth=0.9, zorder=1)
    for rx, ty in zip(pts_r[:6], pts_t[:6]):
        _draw_glossy_sphere_data(ax_in, rx, ty, radius_pt=2.9, base_color=sph_base, zorder=4)

    ax_in.text(0.1992, 1.0086, r"$\mathrm{Cl^-}$", fontsize=8.0, ha="left", va="bottom", color="#111111")
    ax_in.text(0.2066, 1.0018, r"$\mathrm{Br^-}$", fontsize=8.0, ha="left", va="bottom", color="#111111")
    ax_in.text(0.2102, 0.9985, r"$\mathrm{OCN^-}$", fontsize=7.8, ha="left", va="bottom", color="#111111")
    ax_in.text(0.2180, 0.9942, r"$\mathrm{SCN^-}$", fontsize=7.7, ha="left", va="bottom", color="#111111")
    ax_in.text(0.2212, 0.9908, r"$\mathrm{BF_4^-}$", fontsize=7.6, ha="left", va="center", color="#111111")
    ax_in.text(0.2218, 0.9866, r"$\mathrm{I^-}$", fontsize=7.9, ha="left", va="center", color="#111111")

    ax_in.set_xlim(0.1955, 0.2295)
    ax_in.set_ylim(0.984, 1.013)
    ax_in.set_xticks([0.20, 0.21, 0.22])
    ax_in.set_xticklabels(["0.20", "0.21", "0.22"], fontsize=7.8)
    ax_in.set_yticks([0.99, 1.00, 1.01])
    ax_in.set_yticklabels(["0.99", "1.00", "1.01"], fontsize=7.8)
    ax_in.set_xlabel("有效半径 (nm)", fontsize=8.3, labelpad=1.5)
    ax_in.set_ylabel("容忍因子", fontsize=8.3, labelpad=1.5)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.75)
    ax_in.spines["bottom"].set_linewidth(0.75)
    ax_in.tick_params(width=0.75, length=2.8, pad=2)

    fig.text(0.365, 0.968, "b", fontsize=13.5, fontweight="bold", va="top", ha="left")


def _draw_glossy_sphere_data(ax, x, y, radius_pt=3.2, base_color="#18335E", zorder=4):
    """Draw a shiny metallic sphere marker using layered scatter dots."""
    base = np.array(mcolors.to_rgb(base_color))
    dark = base * 0.30
    hi = np.clip(base * 0.45 + 0.55, 0, 1)
    # Base shadow circle
    ax.plot(x, y, marker="o", markersize=radius_pt * 2.0, color=tuple(dark),
            markeredgecolor=tuple(dark * 0.7), markeredgewidth=0.4, zorder=zorder)
    # Mid tone shifted slightly upper-left via transform offset
    ax.annotate(
        "", xy=(x, y), xytext=(-0.6, 0.6), textcoords="offset points",
        arrowprops=None, zorder=zorder
    )
    ax.plot(x, y, marker="o", markersize=radius_pt * 1.45, color=tuple(base),
            markeredgewidth=0, zorder=zorder + 0.1)
    # Tiny specular dot using offset marker trick
    import matplotlib.transforms as mtrans
    off = mtrans.ScaledTranslation(-0.9 / 72.0, 0.9 / 72.0, ax.figure.dpi_scale_trans)
    ax.plot(x, y, marker="o", markersize=radius_pt * 0.65, color=tuple(hi),
            markeredgewidth=0, transform=ax.transData + off, zorder=zorder + 0.2)


def _draw_ocn_molecule(ax, cx, cy, angle_deg=35.0, scale=1.0, zorder=15):
    ang = np.deg2rad(angle_deg)
    d = 0.085 * scale
    # Translucent pink/lavender halo shell
    shell = Ellipse(
        (cx, cy), width=0.33 * scale, height=0.25 * scale, angle=angle_deg,
        facecolor="#E5BFD8", edgecolor="#C48AB4", linewidth=0.65, alpha=0.48, zorder=zorder
    )
    ax.add_patch(shell)
    # Three collinear atoms: O (orange-brown), C (blue-steel), N (light blue)
    dx, dy = d * np.cos(ang), d * np.sin(ang)
    ax.plot([cx - dx, cx + dx], [cy - dy, cy + dy], color="#5A555C", linewidth=1.6 * scale, zorder=zorder + 0.1)
    _draw_glossy_sphere(ax, cx - dx, cy - dy, 0.056 * scale, "#D97A3E", "#7A3410", (1, 0.92, 0.85), zorder=zorder + 0.2)
    _draw_glossy_sphere(ax, cx, cy, 0.052 * scale, "#6A8296", "#253442", (0.9, 0.95, 1), zorder=zorder + 0.3)
    _draw_glossy_sphere(ax, cx + dx, cy + dy, 0.056 * scale, "#4B86C4", "#183C66", (0.85, 0.95, 1), zorder=zorder + 0.4)


def _panel_c(fig, colors):
    ax = fig.add_axes([0.742, 0.692, 0.242, 0.295])
    ax.set_aspect("equal")
    ax.axis("off")

    # 3x3 grid of corner-sharing octahedra
    h = 0.48  # half-width of each octahedron
    for col in range(3):
        for row in range(3):
            cx, cy = float(col), float(row)
            top = (cx, cy + h)
            right = (cx + h, cy)
            bot = (cx, cy - h)
            left = (cx - h, cy)
            # Slightly offset apex for realistic VESTA 3D tilt
            apex = (cx + 0.04, cy + 0.05)

            f_tl = Polygon([left, top, apex], closed=True, facecolor="#9A9395", edgecolor="#7E777A", lw=0.35, zorder=2)
            f_tr = Polygon([top, right, apex], closed=True, facecolor="#8C8587", edgecolor="#766F72", lw=0.35, zorder=2)
            f_bl = Polygon([left, apex, bot], closed=True, facecolor="#B9B2B4", edgecolor="#968F91", lw=0.35, zorder=2)
            f_br = Polygon([apex, right, bot], closed=True, facecolor="#A49D9F", edgecolor="#847D80", lw=0.35, zorder=2)
            for p in (f_tl, f_tr, f_bl, f_br):
                ax.add_patch(p)

    # Large dark A-site spheres (FA/Cs/MA) inside the 4 cavities
    a_base = "#25303F" if not colors["has_discrete"] else colors["sphere"]
    for cx in (0.5, 1.5):
        for cy in (0.5, 1.5):
            _draw_glossy_sphere(ax, cx, cy, 0.162, a_base, "#0A1019", (0.85, 0.90, 0.95), zorder=1.5)

    # Collect unique octahedral vertices
    verts = set()
    for col in range(3):
        for row in range(3):
            verts.add((round(col + 0.5, 1), float(row)))
            verts.add((round(col - 0.5, 1), float(row)))
            verts.add((float(col), round(row + 0.5, 1)))
            verts.add((float(col), round(row - 0.5, 1)))

    # Positions replaced with OCN molecules (matching panel c)
    ocn_sites = {
        (1.5, 2.0): 38.0,
        (0.5, 1.0): 32.0,
        (2.0, -0.5): -32.0,
    }
    x_base = "#5A337B" if not colors["has_discrete"] else colors["ocn"]
    x_dark = "#1C0A2E" if not colors["has_discrete"] else tuple(max(0.0, v * 0.35) for v in mcolors.to_rgb(x_base))
    for vx, vy in sorted(verts):
        if (vx, vy) in ocn_sites:
            _draw_ocn_molecule(ax, vx, vy, angle_deg=ocn_sites[(vx, vy)], scale=1.16, zorder=12)
        else:
            _draw_glossy_sphere(ax, vx, vy, 0.102, x_base, x_dark, (0.93, 0.85, 0.98), zorder=8)

    # Legend at bottom of panel c
    leg_y = -0.88
    _draw_glossy_sphere(ax, -0.45, leg_y, 0.112, a_base, "#0A1019", (0.85, 0.90, 0.95), zorder=10)
    ax.text(-0.29, leg_y, "FA/Cs/MA", fontsize=9.0, va="center", ha="left", color="#111111")

    _draw_glossy_sphere(ax, 0.72, leg_y, 0.082, x_base, x_dark, (0.93, 0.85, 0.98), zorder=10)
    ax.text(0.85, leg_y, "I/Br", fontsize=9.0, va="center", ha="left", color="#111111")

    _draw_ocn_molecule(ax, 1.48, leg_y, angle_deg=0.0, scale=0.76, zorder=12)
    ax.text(1.68, leg_y, "OCN", fontsize=9.0, va="center", ha="left", color="#111111")

    ax.set_xlim(-0.70, 2.70)
    ax.set_ylim(-1.08, 2.70)

    fig.text(0.735, 0.968, "c", fontsize=13.5, fontweight="bold", va="top", ha="left")


def _pseudo_voigt(x, x0, fwhm, amp, eta=0.35):
    sigma = fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
    gamma = fwhm / 2.0
    g = np.exp(-0.5 * ((x - x0) / sigma) ** 2)
    l = 1.0 / (1.0 + ((x - x0) / gamma) ** 2)
    return amp * ((1 - eta) * g + eta * l)


def _draw_xrd_panel(fig, x0, width, curves_spec, colors, panel_lbl):
    y0, height = 0.392, 0.258
    gap = 0.009
    w_left = width * 0.44
    w_right = width - w_left - gap

    ax_l = fig.add_axes([x0, y0, w_left, height])
    ax_r = fig.add_axes([x0 + w_left + gap, y0, w_right, height])

    xl = np.linspace(14.1, 15.80, 400)
    xr = np.linspace(28.85, 31.10, 400)

    for i, spec in enumerate(curves_spec):
        offset = i * 1.0
        col = colors["xrd"][i]
        yl = np.full_like(xl, offset)
        yr = np.full_like(xr, offset)

        for pk in spec["peaks_l"]:
            yl += _pseudo_voigt(xl, pk[0], pk[1], pk[2], pk[3])
        for pk in spec["peaks_r"]:
            yr += _pseudo_voigt(xr, pk[0], pk[1], pk[2], pk[3])

        ax_l.plot(xl, yl, color=col, linewidth=1.22, zorder=3 + i * 0.1)
        ax_r.plot(xr, yr, color=col, linewidth=1.22, zorder=3 + i * 0.1)

        # Curve label on the right sub-panel
        ax_r.text(
            31.02, offset + 0.12, spec["label"],
            ha="right", va="bottom", fontsize=9.0, color="#111111"
        )

    for ax in (ax_l, ax_r):
        ax.set_ylim(-0.18, 7.15)
        ax.set_yticks([])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.tick_params(axis="x", width=0.85, length=3.2, labelsize=9.2)

    ax_l.set_xlim(14.1, 15.80)
    ax_l.set_xticks([14.2, 14.8, 15.4])
    ax_l.spines["left"].set_linewidth(0.85)
    ax_l.set_ylabel("衍射强度 (a.u.)", fontsize=10.2, labelpad=6)

    ax_r.set_xlim(28.85, 31.10)
    ax_r.set_xticks([29.4, 30.0, 30.6])
    ax_r.spines["left"].set_visible(False)

    # Diagonal break slashes on bottom spine
    d = 0.025
    kwargs = dict(transform=ax_l.transAxes, color="#111111", clip_on=False, linewidth=0.9)
    ax_l.plot((1 - d * 0.6, 1 + d * 0.6), (-d * 1.1, d * 1.1), **kwargs)
    kwargs.update(transform=ax_r.transAxes)
    ax_r.plot((-d * 0.5, d * 0.5), (-d * 1.1, d * 1.1), **kwargs)

    # Shared x-axis label centered across both halves
    fig.text(x0 + width * 0.52, y0 - 0.044, r"$2\theta\ (°)$", ha="center", va="top", fontsize=10.2)
    fig.text(x0 - 0.026, y0 + height + 0.022, panel_lbl, fontsize=13.5, fontweight="bold", va="top", ha="left")


def _panel_d(fig, colors):
    specs = [
        {"label": "50% Br", "peaks_l": [(14.70, 0.145, 0.86, 0.25)], "peaks_r": [(29.36, 0.22, 0.28, 0.25)]},
        {"label": "+1% Br", "peaks_l": [(14.72, 0.140, 0.88, 0.25)], "peaks_r": [(29.40, 0.22, 0.28, 0.25)]},
        {"label": "+3% Br", "peaks_l": [(14.74, 0.138, 0.85, 0.25)], "peaks_r": [(29.46, 0.21, 0.28, 0.25)]},
        {"label": "+5% Br", "peaks_l": [(14.77, 0.136, 0.78, 0.25)], "peaks_r": [(29.53, 0.21, 0.26, 0.25)]},
        {"label": "+10% Br", "peaks_l": [(14.82, 0.132, 0.84, 0.22)], "peaks_r": [(29.66, 0.20, 0.26, 0.22)]},
        {"label": "+15% Br", "peaks_l": [(14.88, 0.128, 0.86, 0.22)], "peaks_r": [(29.81, 0.19, 0.26, 0.22)]},
        {"label": "+20% Br", "peaks_l": [(14.94, 0.125, 0.90, 0.20)], "peaks_r": [(29.96, 0.19, 0.27, 0.20)]},
    ]
    _draw_xrd_panel(fig, 0.030, 0.298, specs, colors, "d")


def _panel_e(fig, colors):
    specs = [
        {"label": "50% Br", "peaks_l": [(14.70, 0.145, 0.85, 0.25)], "peaks_r": [(29.36, 0.22, 0.27, 0.25)]},
        {"label": "+1% OCN", "peaks_l": [(14.73, 0.150, 0.84, 0.25)], "peaks_r": [(29.41, 0.22, 0.27, 0.25)]},
        {"label": "+3% OCN", "peaks_l": [(14.75, 0.152, 0.82, 0.25)], "peaks_r": [(29.48, 0.21, 0.26, 0.25)]},
        {"label": "+5% OCN", "peaks_l": [(14.80, 0.160, 0.86, 0.25)], "peaks_r": [(29.59, 0.22, 0.27, 0.25)]},
        {"label": "+10% OCN", "peaks_l": [(14.95, 0.178, 0.82, 0.28), (14.76, 0.22, 0.08, 0.3)],
         "peaks_r": [(29.92, 0.24, 0.25, 0.28)]},
        {"label": "+15% OCN", "peaks_l": [(15.09, 0.175, 0.72, 0.25), (14.92, 0.26, 0.12, 0.3)],
         "peaks_r": [(30.18, 0.25, 0.23, 0.28), (29.88, 0.35, 0.08, 0.3)]},
        {"label": "+20% OCN", "peaks_l": [(14.93, 0.28, 0.72, 0.30), (15.16, 0.22, 0.36, 0.25), (14.55, 0.45, 0.10, 0.35)],
         "peaks_r": [(30.20, 0.34, 0.25, 0.25), (29.88, 0.42, 0.16, 0.30), (29.45, 0.45, 0.06, 0.3)]},
    ]
    _draw_xrd_panel(fig, 0.355, 0.295, specs, colors, "e")


def _panel_f(fig, colors):
    ax1 = fig.add_axes([0.706, 0.392, 0.238, 0.258])
    ax2 = ax1.twinx()

    x = np.array([0, 1, 3, 5, 10, 15, 20], dtype=float)
    # Lattice constant (left y, solid lines)
    lat_br = np.array([6.086, 6.080, 6.065, 6.052, 6.024, 5.993, 5.958])
    lat_ocn = np.array([6.086, 6.080, 6.059, 6.038, 5.987, 5.934, 5.880])
    # Second branch curving up from ~15% to 20% (exact match to original)
    x_branch = np.array([15.0, 16.5, 18.0, 20.0])
    lat_branch = np.array([5.934, 5.928, 5.946, 5.980])
    xb_s = np.linspace(15.0, 20.0, 80)
    yb_s = make_interp_spline(x_branch, lat_branch, k=2)(xb_s)

    # Bandgap (right y, dashed lines)
    bg_br = np.array([1.878, 1.888, 1.904, 1.922, 1.958, 1.992, 2.028])
    bg_ocn = np.array([1.878, 1.886, 1.902, 1.926, 1.980, 2.126, 2.156])
    x_s = np.linspace(0, 20, 200)
    bg_ocn_s = make_interp_spline(x, bg_ocn, k=2)(x_s)
    bg_ocn_s = np.clip(bg_ocn_s, 1.87, 2.168)

    c_br = colors["br"]
    c_ocn = colors["ocn"]
    br_edge = tuple(max(0.0, v * 0.72) for v in mcolors.to_rgb(c_br))
    ocn_edge = tuple(max(0.0, v * 0.72) for v in mcolors.to_rgb(c_ocn))

    l1, = ax1.plot(x, lat_br, color=c_br, lw=1.25, marker="o", markersize=4.2,
                   markerfacecolor=c_br, markeredgecolor=br_edge, markeredgewidth=0.5, label="Br", zorder=4)
    l2, = ax1.plot(x, lat_ocn, color=c_ocn, lw=1.25, marker="o", markersize=4.2,
                   markerfacecolor=c_ocn, markeredgecolor=ocn_edge, markeredgewidth=0.5, label="OCN", zorder=4)
    ax1.plot(xb_s, yb_s, color=c_ocn, lw=1.25, zorder=3)

    ax2.plot(x, bg_br, color=c_br, lw=1.15, linestyle="--", zorder=2)
    ax2.plot(x, bg_br, color=c_br, linestyle="none", marker="o", markersize=4.2,
             markerfacecolor=c_br, markeredgecolor=br_edge, markeredgewidth=0.5, zorder=3)
    ax2.plot(x_s, bg_ocn_s, color=c_ocn, lw=1.15, linestyle="--", zorder=2)
    ax2.plot(x, bg_ocn, color=c_ocn, linestyle="none", marker="o", markersize=4.2,
             markerfacecolor=c_ocn, markeredgecolor=ocn_edge, markeredgewidth=0.5, zorder=3)

    ax1.set_xlim(-1.0, 21.0)
    ax1.set_xticks([0, 5, 10, 15, 20])
    ax1.set_ylim(5.845, 6.105)
    ax1.set_yticks([5.85, 5.90, 5.95, 6.00, 6.05, 6.10])
    ax1.set_yticklabels(["5.85", "5.90", "5.95", "6.00", "6.05", "6.10"], fontsize=9.2)
    ax1.set_xlabel("比例 (%)", fontsize=10.2, labelpad=6)
    ax1.set_ylabel("— 晶格常数 (Å)", fontsize=10.2, labelpad=6)
    ax1.tick_params(axis="x", width=0.85, length=3.2, labelsize=9.2)
    ax1.tick_params(axis="y", width=0.85, length=3.2)

    ax2.set_ylim(1.80, 2.20)
    ax2.set_yticks([1.8, 1.9, 2.0, 2.1, 2.2])
    ax2.set_yticklabels(["1.8", "1.9", "2.0", "2.1", "2.2"], fontsize=9.2)
    ax2.set_ylabel("--- 带隙 (eV)", fontsize=10.2, labelpad=6)
    ax2.tick_params(axis="y", width=0.85, length=3.2)

    for sp in ("top", "left", "bottom", "right"):
        ax1.spines[sp].set_linewidth(0.85)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)
    ax2.spines["right"].set_linewidth(0.85)

    ax1.legend(
        handles=[l1, l2], labels=["Br", "OCN"],
        loc="upper center", bbox_to_anchor=(0.48, 0.99),
        ncol=2, frameon=False, handlelength=1.4, columnspacing=1.2,
        handletextpad=0.45, fontsize=9.6
    )

    fig.text(0.678, 0.672, "f", fontsize=13.5, fontweight="bold", va="top", ha="left")


def _synth_giwaxs(seed, is_ocn=False):
    rng = np.random.default_rng(seed)
    nq_r, nq_z = 360, 420
    qr = np.linspace(0.0, 2.05, nq_r)
    qz = np.linspace(0.0, 2.55, nq_z)
    QR, QZ = np.meshgrid(qr, qz)
    Q = np.sqrt(QR ** 2 + QZ ** 2)
    chi = np.arctan2(QR, QZ + 1e-6)  # 0 at qz axis, pi/2 at qr axis

    # Smooth background decaying radially
    if not is_ocn:
        bg = 2.06 + 0.42 * np.exp(-Q / 1.65) - 0.12 * (QR / 2.05) ** 1.3
        bg += 0.12 * np.exp(-((Q - 0.12) / 0.18) ** 2)
    else:
        bg = 2.16 + 0.44 * np.exp(-Q / 1.85) - 0.08 * (QR / 2.05) ** 1.3
        bg += 0.16 * np.exp(-((Q - 0.15) / 0.22) ** 2)
        # Subtle lower-q diffuse ring + bottom horizon band
        bg += 0.14 * np.exp(-((Q - 0.56) / 0.11) ** 2)
        bg += 0.16 * np.exp(-((QZ - 0.05) / 0.07) ** 2) * np.exp(-((QR - 0.9) / 1.1) ** 2)

    img = bg.copy()

    # Diffraction rings (q0, width, amp, aniso_power)
    if not is_ocn:
        rings = [
            (1.01, 0.025, 0.96, 0.45),
            (1.43, 0.025, 0.34, 0.30),
            (1.75, 0.025, 0.22, 0.25),
            (2.01, 0.032, 0.80, 0.50),
            (2.25, 0.032, 0.46, 0.35),
            (2.48, 0.032, 0.54, 0.40),
            (2.67, 0.034, 0.42, 0.30),
            (2.85, 0.034, 0.30, 0.25),
        ]
    else:
        rings = [
            (1.01, 0.026, 0.98, 0.12),
            (1.43, 0.026, 0.36, 0.08),
            (1.75, 0.026, 0.26, 0.08),
            (2.01, 0.034, 0.86, 0.15),
            (2.25, 0.034, 0.56, 0.10),
            (2.48, 0.034, 0.62, 0.10),
            (2.67, 0.036, 0.48, 0.08),
            (2.85, 0.036, 0.36, 0.06),
        ]

    for q0, w, amp, aniso in rings:
        ring_rad = np.exp(-0.5 * ((Q - q0) / w) ** 2)
        if not is_ocn:
            # Preferential orientation slightly enhancing near mid-low chi and subtle ripples
            orient = (1.0 - aniso) + aniso * (0.58 + 0.42 * np.cos(2.0 * (chi - 0.18)) ** 2)
        else:
            orient = (1.0 - aniso) + aniso * (0.78 + 0.22 * np.cos(2.0 * chi) ** 2)
        img += amp * ring_rad * orient

    # Subtle vertical streak near qr ~ 0.15 and soft beamstop glow near origin
    img += 0.28 * np.exp(-((QR - 0.02) / 0.08) ** 2 - ((QZ - 0.16) / 0.22) ** 2)
    # Fine detector noise for realism
    img += rng.normal(0.0, 0.018, size=img.shape)

    img = np.clip(img, 1.80, 3.00)

    # Missing wedge (left black region)
    wedge_edge = 0.015 + 0.10 * QZ + 0.032 * QZ ** 2
    missing_wedge = QR < wedge_edge

    # Upper-right cutoff outside detector angle (white background)
    outer_cut = (Q > 2.96) | ((QR + 1.05 * QZ) > 4.20)

    return qr, qz, img, missing_wedge, outer_cut


def _draw_giwaxs_panel(fig, x0, title, is_ocn, colors, panel_lbl):
    y0, w, h = 0.062, 0.162, 0.246
    ax = fig.add_axes([x0, y0, w, h])
    cax = fig.add_axes([x0 + w + 0.008, y0, 0.012, h])

    qr, qz, img, missing_wedge, outer_cut = _synth_giwaxs(
        seed=202 if is_ocn else 101, is_ocn=is_ocn
    )
    cmap = colors["cmap"]
    rgba = cmap((img - 1.80) / (3.00 - 1.80))
    # Black missing wedge
    rgba[missing_wedge] = [0.0, 0.0, 0.0, 1.0]
    # Pure white outside top-right detector edge
    rgba[outer_cut] = [1.0, 1.0, 1.0, 1.0]

    ax.imshow(
        rgba, origin="lower", extent=[qr[0], qr[-1], qz[0], qz[-1]],
        aspect="auto", interpolation="bilinear"
    )
    ax.set_xlim(0.0, 2.05)
    ax.set_ylim(0.0, 2.55)
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticklabels(["0", "0.5", "1.0", "1.5", "2.0"], fontsize=9.2)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0", "2.5"], fontsize=9.2)
    ax.set_xlabel(r"$q_r\ (\mathrm{\AA^{-1}})$", fontsize=10.2, labelpad=5)
    ax.set_ylabel(r"$q_z\ (\mathrm{\AA^{-1}})$", fontsize=10.2, labelpad=4)
    ax.set_title(title, loc="right", fontsize=10.2, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
    ax.tick_params(width=0.85, length=3.2)

    norm = mcolors.Normalize(vmin=1.8, vmax=3.0)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.set_ticks([1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0])
    cb.ax.set_yticklabels(["1.8", "2.0", "2.2", "2.4", "2.6", "2.8", "3.0"], fontsize=9.0)
    cb.set_label("log[强度 (a.u.)]", fontsize=10.0, labelpad=6)
    cb.outline.set_linewidth(0.8)
    cb.ax.tick_params(width=0.8, length=2.8, pad=2)

    fig.text(x0 - 0.042, y0 + h + 0.024, panel_lbl, fontsize=13.5, fontweight="bold", va="top", ha="left")


def _panel_i(fig, colors):
    ax = fig.add_axes([0.616, 0.062, 0.158, 0.246])
    rng = np.random.default_rng(303)

    # Smooth profile over chi
    chi_l = np.linspace(-88, -16, 120)
    chi_r = np.linspace(-16, 52, 120)

    def profile_i(c):
        p_l = 0.44 * np.exp(-0.5 * ((c + 46.0) / 22.0) ** 2)
        p_r = 0.45 * np.exp(-0.5 * ((c - 47.0) / 20.0) ** 2)
        return 0.295 + p_l + p_r

    yl = profile_i(chi_l)
    yr = profile_i(chi_r)

    # Scatter data with gap inside dotted box [-31, -17]
    sc_l = np.linspace(-86, -32, 62)
    sc_r = np.linspace(-16, 50, 74)
    sc_yl = profile_i(sc_l) + rng.normal(0.0, 0.042, len(sc_l))
    sc_yr = profile_i(sc_r) + rng.normal(0.0, 0.032, len(sc_r))
    # Slight upward lift on peak tails to resemble raw data points
    sc_yl = np.clip(sc_yl, 0.30, 0.85)
    sc_yr = np.clip(sc_yr, 0.30, 0.85)

    iso_h = 0.295
    # Fills
    ax.fill_between(chi_l, iso_h, yl, color=colors["i_fill_l"], alpha=0.68, zorder=1)
    ax.fill_between(chi_r, iso_h, yr, color=colors["i_fill_r"], alpha=0.68, zorder=1)
    # Gray isotropic base
    ax.axhspan(0.0, iso_h, facecolor="#C4CCCF", edgecolor="none", zorder=2)

    # Trend line
    ax.plot(chi_l, yl, color=colors["i_edge"], lw=1.05, alpha=0.85, zorder=3)
    ax.plot(chi_r, yr, color=colors["i_edge"], lw=1.05, alpha=0.85, zorder=3)

    # Open circle markers
    ax.scatter(sc_l, sc_yl, s=11, facecolors="#FFFFFF", edgecolors=colors["i_edge"], linewidths=0.85, zorder=4)
    ax.scatter(sc_r, sc_yr, s=11, facecolors="#FFFFFF", edgecolors=colors["i_edge"], linewidths=0.85, zorder=4)

    # Dotted missing-wedge box
    box = Rectangle((-31.5, iso_h), 15.0, 0.43, fill=False, edgecolor="#333333",
                    linestyle=":", linewidth=0.9, zorder=5)
    ax.add_patch(box)

    ax.text(-18.0, 0.145, "各向同性取向", ha="center", va="center", fontsize=10.2, color="#111111", zorder=6)

    ax.set_xlim(-88, 52)
    ax.set_ylim(0.0, 1.02)
    ax.set_xticks([-80, -60, -40, -20, 0, 20, 40])
    ax.set_xticklabels(["−80", "−60", "−40", "−20", "0", "20", "40"], fontsize=9.0, rotation=48, ha="right", rotation_mode="anchor")
    ax.set_yticks([])
    ax.set_xlabel(r"$\chi\ (°)$", fontsize=10.2, labelpad=3)
    ax.set_ylabel("强度 (a.u.)", fontsize=10.2, labelpad=6)
    ax.set_title("无 OCN", loc="right", fontsize=10.2, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
    ax.tick_params(axis="x", width=0.85, length=3.2)

    fig.text(0.586, 0.332, "i", fontsize=13.5, fontweight="bold", va="top", ha="left")


def _panel_j(fig, colors):
    ax = fig.add_axes([0.836, 0.062, 0.158, 0.246])
    rng = np.random.default_rng(404)

    chi_all = np.linspace(-88, 52, 200)

    def profile_j(c):
        return 0.56 + 0.19 * np.exp(-0.5 * ((c - 4.0) / 22.0) ** 2) - 0.04 * np.exp(-0.5 * ((c + 65.0) / 18.0) ** 2)

    y_all = profile_j(chi_all)
    sc_l = np.linspace(-86, -32, 68)
    sc_r = np.linspace(-16, 50, 74)
    sc_yl = np.clip(profile_j(sc_l) + rng.normal(0.0, 0.048, len(sc_l)), 0.48, 0.85)
    sc_yr = np.clip(profile_j(sc_r) + rng.normal(0.0, 0.048, len(sc_r)), 0.48, 0.86)

    iso_h = 0.465
    ax.fill_between(chi_all, iso_h, y_all, color=colors["j_fill"], alpha=0.68, zorder=1)
    ax.axhspan(0.0, iso_h, facecolor="#C4CCCF", edgecolor="none", zorder=2)

    ax.plot(chi_all, y_all, color=colors["j_edge"], lw=1.05, alpha=0.72, zorder=3)
    ax.scatter(sc_l, sc_yl, s=11, facecolors="#FFFFFF", edgecolors=colors["j_edge"], linewidths=0.85, zorder=4)
    ax.scatter(sc_r, sc_yr, s=11, facecolors="#FFFFFF", edgecolors=colors["j_edge"], linewidths=0.85, zorder=4)

    box = Rectangle((-31.5, iso_h), 15.0, 0.37, fill=False, edgecolor="#333333",
                    linestyle=":", linewidth=0.9, zorder=5)
    ax.add_patch(box)

    ax.text(-18.0, 0.225, "各向同性取向", ha="center", va="center", fontsize=10.2, color="#111111", zorder=6)

    ax.set_xlim(-88, 52)
    ax.set_ylim(0.0, 1.02)
    ax.set_xticks([-80, -60, -40, -20, 0, 20, 40])
    ax.set_xticklabels(["−80", "−60", "−40", "−20", "0", "20", "40"], fontsize=9.0, rotation=48, ha="right", rotation_mode="anchor")
    ax.set_yticks([])
    ax.set_xlabel(r"$\chi\ (°)$", fontsize=10.2, labelpad=3)
    ax.set_ylabel("强度 (a.u.)", fontsize=10.2, labelpad=6)
    ax.set_title("5% OCN", loc="right", fontsize=10.2, pad=5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
    ax.tick_params(axis="x", width=0.85, length=3.2)

    fig.text(0.805, 0.332, "j", fontsize=13.5, fontweight="bold", va="top", ha="left")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio 2122 / 1695 = 1.2519
    fig = plt.figure(figsize=(12.52, 10.0), facecolor="#FFFFFF")
    colors = _build_colors()

    _panel_a(fig, colors)
    _panel_b(fig, colors)
    _panel_c(fig, colors)
    _panel_d(fig, colors)
    _panel_e(fig, colors)
    _panel_f(fig, colors)
    _draw_giwaxs_panel(fig, 0.050, "无 OCN", False, colors, "g")
    _draw_giwaxs_panel(fig, 0.340, "5% OCN", True, colors, "h")
    _panel_i(fig, colors)
    _panel_j(fig, colors)

    # Invisible corner anchors to lock exact figure aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
