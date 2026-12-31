# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import to_rgb, to_hex
import numpy as np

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


def _blend(hex_color, target_hex="#FFFFFF", weight=0.55):
    c1 = np.array(to_rgb(hex_color))
    c2 = np.array(to_rgb(target_hex))
    return to_hex(np.clip(c1 * (1.0 - weight) + c2 * weight, 0.0, 1.0))


def _resolve_colors():
    # Default exact palette sampled from source figure
    default_1s = ["#DE191C", "#42A043", "#2A74B2", "#8B469B"]
    default_2s = ["#F0999C", "#9BD497", "#9BBFD9", "#C5A1D1"]
    default_edge = ["#DE191C", "#42A043", "#2A74B2", "#8B469B"]
    bg_lavender = "#DAD9FE"
    bg_quint = "#989899"
    bg_phantom = "#CCCBCF"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c1s = [to_hex(cmap(v)) for v in (0.12, 0.38, 0.64, 0.88)]
        c2s = [_blend(c, "#FFFFFF", 0.50) for c in c1s]
        cedge = c1s[:]
        bg_lavender = _blend(to_hex(cmap(0.22)), "#FFFFFF", 0.78)
        bg_quint = _blend(to_hex(cmap(0.75)), "#9A9A9A", 0.65)
        bg_phantom = _blend(to_hex(cmap(0.50)), "#CCCCCC", 0.70)
        return c1s, c2s, cedge, bg_lavender, bg_quint, bg_phantom

    if pal_name or custom_cols:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c1s = [to_hex(to_rgb(c)) for c in pal[:4]]
        c2s = [_blend(c, "#FFFFFF", 0.50) for c in c1s]
        cedge = c1s[:]
        bg_lavender = _blend(c1s[0], "#FFFFFF", 0.80)
        bg_quint = _blend(c1s[2], "#989899", 0.68)
        bg_phantom = _blend(c1s[1], "#CCCBCF", 0.74)
        return c1s, c2s, cedge, bg_lavender, bg_quint, bg_phantom

    return default_1s, default_2s, default_edge, bg_lavender, bg_quint, bg_phantom


def _eval_posterior_r2(W0, Wa, x0, y0, ux_end, uy_end, s_perp, s_para_neg=1.0, s_para_pos=1.0, bend=0.0, taper=0.0):
    """
    Evaluate an effective Mahalanobis-squared distance r^2 on (W0, Wa) grid.
    The contour levels for 68% and 95% CL are r^2 = 2.2957 and r^2 = 6.1801,
    so the caller specifies the 2-sigma (r = sqrt(6.1801)) semi-axis vector
    (ux_end, uy_end) pointing from peak (x0, y0) toward bottom-right (+u),
    and the 2-sigma perpendicular half-width s_perp (in isotropic normalized units).
    """
    R95 = np.sqrt(6.1801)
    # Work in aspect-scaled data coordinates matching the panel visual geometry
    dx_scale = 1.53
    dy_scale = 5.00

    x = (W0 - x0) / dx_scale
    y = (Wa - y0) / dy_scale
    vx = ux_end / dx_scale
    vy = uy_end / dy_scale
    L = np.hypot(vx, vy)
    eu_x, eu_y = vx / L, vy / L
    # Perpendicular unit vector (pointing up-right)
    ev_x, ev_y = -eu_y, eu_x

    u = x * eu_x + y * eu_y
    v = x * ev_x + y * ev_y

    # Normalized u coordinate relative to half-length L
    un = u / L
    # Smooth blend around un=0 to eliminate any crease
    w_pos = 0.5 * (1.0 + np.tanh(un / 0.35))
    su = L * ((1.0 - w_pos) * s_para_neg + w_pos * s_para_pos)

    # Subtle banana curvature and width taper along major axis
    v_eff = v - bend * (un ** 2) * L
    sv = s_perp * (1.0 + taper * np.tanh(un / 0.65))

    r_norm = np.sqrt((u / su) ** 2 + (v_eff / sv) ** 2)
    return (r_norm * R95) ** 2


def _draw_contours(ax, W0, Wa, specs, c1s, c2s, cedge):
    lvl_95 = 6.1801
    lvl_68 = 2.2957
    # Draw order: Red (0) -> Green (1) -> Blue (2) -> Purple (3)
    alphas_2s = [0.78, 0.72, 0.74, 0.76]
    alphas_1s = [0.92, 0.88, 0.88, 0.90]
    edge_alphas = [0.90, 0.92, 0.92, 0.92]
    edge_lws = [0.95, 0.90, 0.90, 0.90]

    for idx, sp in enumerate(specs):
        r2 = _eval_posterior_r2(W0, Wa, **sp)
        z_base = 2 + idx * 3
        # 2-sigma filled region (between 68% and 95% + under 68% cleanly)
        ax.contourf(
            W0, Wa, r2,
            levels=[0.0, lvl_95],
            colors=[c2s[idx]],
            alpha=alphas_2s[idx],
            zorder=z_base,
        )
        # 1-sigma filled inner region
        ax.contourf(
            W0, Wa, r2,
            levels=[0.0, lvl_68],
            colors=[c1s[idx]],
            alpha=alphas_1s[idx],
            zorder=z_base + 1,
        )
        # Crisp 2-sigma outline
        ax.contour(
            W0, Wa, r2,
            levels=[lvl_95],
            colors=[cedge[idx]],
            linewidths=edge_lws[idx],
            alpha=edge_alphas[idx],
            zorder=z_base + 2,
        )


def _draw_background(ax, xlim, ylim, bg_lavender, bg_quint, bg_phantom):
    x0, x1 = xlim
    y0, y1 = ylim

    # Dividing line: w0 + wa = -1 => wa = -1 - w0
    # At x = -1: wa = 0
    # Top-left: w0 <= -1, wa >= -1 - w0 (Quintom A / lavender)
    poly_qa = [
        (x0, -1.0 - x0),
        (-1.0, 0.0),
        (-1.0, y1),
        (x0, y1),
    ]
    # Top-right: w0 >= -1, wa >= -1 - w0 (Quintessence / medium gray)
    poly_q = [
        (-1.0, 0.0),
        (x1, -1.0 - x1),
        (x1, y1),
        (-1.0, y1),
    ]
    # Bottom-left: w0 <= -1, wa <= -1 - w0 (Phantom / light gray)
    poly_p = [
        (x0, y0),
        (-1.0, y0),
        (-1.0, 0.0),
        (x0, -1.0 - x0),
    ]
    # Bottom-right: w0 >= -1, wa <= -1 - w0 (Quintom B / lavender)
    poly_qb = [
        (-1.0, y0),
        (x1, y0),
        (x1, -1.0 - x1),
        (-1.0, 0.0),
    ]

    ax.add_patch(mpatches.Polygon(poly_qa, closed=True, facecolor=bg_lavender, edgecolor="none", zorder=0))
    ax.add_patch(mpatches.Polygon(poly_q, closed=True, facecolor=bg_quint, edgecolor="none", zorder=0))
    ax.add_patch(mpatches.Polygon(poly_p, closed=True, facecolor=bg_phantom, edgecolor="none", zorder=0))
    ax.add_patch(mpatches.Polygon(poly_qb, closed=True, facecolor=bg_lavender, edgecolor="none", zorder=0))

    # Dashed boundary lines drawn ABOVE contours just like the source figure
    ax.plot([-1.0, -1.0], [y0, y1], color="#111111", linestyle=(0, (4.2, 2.6)), linewidth=1.20, zorder=15)
    ax.plot([x0, x1], [-1.0 - x0, -1.0 - x1], color="#111111", linestyle=(0, (4.2, 2.6)), linewidth=1.20, zorder=15)

    # Region annotations (Chinese cosmology terms matching source corners)
    txt_kw = dict(fontsize=11.4, color="#111111", zorder=16)
    ax.text(-1.355, 1.63, "跨界区 A", ha="left", va="top", **txt_kw)
    ax.text(0.100, 1.63, "精质区", ha="right", va="top", **txt_kw)
    ax.text(-1.345, -2.50, "幽灵区", ha="left", va="bottom", **txt_kw)
    ax.text(0.100, -2.50, "跨界区 B", ha="right", va="bottom", **txt_kw)


def _add_panel_legend(ax, labels, c1s):
    handles = [
        mpatches.Patch(facecolor=c1s[0], edgecolor="none", label=labels[0]),  # col1 row1: Red
        mpatches.Patch(facecolor=c1s[2], edgecolor="none", label=labels[2]),  # col1 row2: Blue
        mpatches.Patch(facecolor=c1s[1], edgecolor="none", label=labels[1]),  # col2 row1: Green
        mpatches.Patch(facecolor=c1s[3], edgecolor="none", label=labels[3]),  # col2 row2: Purple
    ]
    leg = ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.05, 1.045),
        ncol=2,
        frameon=False,
        fontsize=11.4,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.50,
        columnspacing=1.20,
        labelspacing=0.68,
        borderaxespad=0.0,
    )
    for text in leg.get_texts():
        text.set_color("#111111")


def main():
    c1s, c2s, cedge, bg_lavender, bg_quint, bg_phantom = _resolve_colors()

    # Exact aspect ratio of source (1491 x 831 -> AR = 1.794)
    fig = plt.figure(figsize=(10.765, 6.00), facecolor="#FFFFFF")

    # Manual axes placement so both panels are square and match source margins 1:1
    panel_h = 0.768
    panel_w = panel_h * (6.00 / 10.765)  # square box! ~0.4280
    bottom = 0.088
    left_a = 0.056
    left_b = 0.568

    ax_a = fig.add_axes([left_a, bottom, panel_w, panel_h])
    ax_b = fig.add_axes([left_b, bottom, panel_w, panel_h])

    xlim = (-1.38, 0.15)
    ylim = (-3.00, 2.00)

    # Dense grid for razor-smooth contour curves
    w0_vec = np.linspace(xlim[0] - 0.04, xlim[1] + 0.04, 420)
    wa_vec = np.linspace(ylim[0] - 0.04, ylim[1] + 0.04, 420)
    W0, Wa = np.meshgrid(w0_vec, wa_vec)

    # Panel a: DR1 dataset contours
    # Order: 0=Red (base), 1=Green (+P+), 2=Blue (+U3), 3=Purple (+D5)
    specs_a = [
        # Red (DR1): long wide banana from (-1.37, 1.12) down through bottom edge around (-0.28..0.13, -3.00)
        # 1-sigma peak pulled toward lower-right around (-0.31, -2.14)
        dict(x0=-0.32, y0=-2.10, ux_end=0.46, uy_end=-1.45, s_perp=0.064, s_para_neg=2.24, s_para_pos=0.95, bend=-0.014, taper=-0.10),
        # Green (DR1 + P+): steep tight contour from (-1.04, 0.52) to (-0.70, -1.35)
        dict(x0=-0.87, y0=-0.42, ux_end=0.17, uy_end=-0.94, s_perp=0.030, s_para_neg=1.00, s_para_pos=1.00, bend=-0.007, taper=0.0),
        # Blue (DR1 + U3): medium contour from (-0.95, 0.16) to (-0.39, -2.47)
        dict(x0=-0.67, y0=-1.14, ux_end=0.275, uy_end=-1.28, s_perp=0.041, s_para_neg=1.00, s_para_pos=1.00, bend=-0.010, taper=0.06),
        # Purple (DR1 + D5): compact contour from (-0.94, 0.12) to (-0.55, -2.02)
        dict(x0=-0.745, y0=-0.95, ux_end=0.195, uy_end=-1.06, s_perp=0.035, s_para_neg=1.00, s_para_pos=1.00, bend=-0.008, taper=0.04),
    ]

    # Panel b: DR2 dataset contours (noticeably tighter)
    specs_b = [
        # Red (DR2): narrower banana from (-1.12, 0.48) down past (-0.01, -3.00); 1-sigma closes near (-0.07, -2.85)
        dict(x0=-0.36, y0=-1.82, ux_end=0.42, uy_end=-1.32, s_perp=0.041, s_para_neg=1.76, s_para_pos=0.98, bend=-0.010, taper=-0.06),
        # Green (DR2 + P+): tight contour from (-1.02, 0.34) to (-0.75, -0.98)
        dict(x0=-0.885, y0=-0.32, ux_end=0.135, uy_end=-0.66, s_perp=0.025, s_para_neg=1.00, s_para_pos=1.00, bend=-0.006, taper=0.0),
        # Blue (DR2 + U3): medium-tight contour from (-0.95, 0.08) to (-0.47, -1.80)
        dict(x0=-0.71, y0=-0.86, ux_end=0.24, uy_end=-0.93, s_perp=0.034, s_para_neg=1.00, s_para_pos=1.00, bend=-0.008, taper=0.04),
        # Purple (DR2 + D5): tight contour from (-0.94, 0.06) to (-0.64, -1.35)
        dict(x0=-0.79, y0=-0.65, ux_end=0.15, uy_end=-0.71, s_perp=0.029, s_para_neg=1.00, s_para_pos=1.00, bend=-0.007, taper=0.03),
    ]

    legends_a = ["基准集 1", "基准集 1 + 组合集 P+", "基准集 1 + 组合集 U3", "基准集 1 + 组合集 D5"]
    legends_b = ["基准集 2", "基准集 2 + 组合集 P+", "基准集 2 + 组合集 U3", "基准集 2 + 组合集 D5"]

    for ax, specs, leg_labels, plabel in (
        (ax_a, specs_a, legends_a, "a"),
        (ax_b, specs_b, legends_b, "b"),
    ):
        _draw_background(ax, xlim, ylim, bg_lavender, bg_quint, bg_phantom)
        _draw_contours(ax, W0, Wa, specs, c1s, c2s, cedge)
        _add_panel_legend(ax, leg_labels, c1s)

        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xticks([-1.0, -0.5, 0.0])
        ax.set_xticklabels(["−1.0", "−0.5", "0"], fontsize=10.8, color="#111111")
        ax.set_yticks([-2, -1, 0, 1])
        ax.set_yticklabels(["−2", "−1", "0", "1"], fontsize=10.8, color="#111111")
        ax.tick_params(axis="both", which="major", direction="in", length=4.2, width=0.85,
                       top=False, right=False, pad=5)

        ax.set_xlabel(r"$w_0$", fontsize=12.8, labelpad=6, color="#111111")
        ax.set_ylabel(r"$w_a$", fontsize=12.8, labelpad=5, color="#111111")

        for spine in ax.spines.values():
            spine.set_color("#222222")
            spine.set_linewidth(0.85)
            spine.set_zorder(20)

        # Panel letter outside top-left
        fig.text(
            ax.get_position().x0 - 0.052,
            0.985,
            plabel,
            fontsize=17.5,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="top",
        )

    # Invisible tiny white anchors to preserve exact 1491x831 canvas aspect ratio under bbox_inches="tight"
    fig.add_artist(plt.Line2D([0.001, 0.999], [0.001, 0.999], linestyle="None",
                              marker=".", markersize=0.5, color="#FFFFFF", transform=fig.transFigure))

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
