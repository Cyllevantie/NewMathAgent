# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _blend(color, target, amount):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    tgt = np.array(mcolors.to_rgb(target), dtype=float)
    return tuple(np.clip((1.0 - amount) * rgb + amount * tgt, 0.0, 1.0))


def _resolve_colors():
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_discrete:
        pal = list(get_palette("auto"))
        if not pal:
            pal = ["#215DA3", "#F05A24", "#D92C33"]
        c_blue = pal[0]
        c_orange = pal[1] if len(pal) > 1 else _blend(c_blue, "#FFFFFF", 0.45)
        c_red = pal[2] if len(pal) > 2 else c_orange
        c_red_edge = _blend(c_red, "#FFFFFF", 0.35)
        c_film_top = _blend(c_blue, "#1E293B", 0.32)
        c_film_left = _blend(c_blue, "#1E293B", 0.18)
        c_film_right = _blend(c_blue, "#FFFFFF", 0.18)
        c_sub_left = "#A1A6AD"
        c_sub_right = "#C6C8CD"
        c_sample_txt = c_blue
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_blue = cm(0.22)
        c_orange = cm(0.68)
        c_red = cm(0.88)
        c_red_edge = _blend(c_red, "#FFFFFF", 0.35)
        c_film_top = cm(0.16)
        c_film_left = cm(0.25)
        c_film_right = cm(0.38)
        c_sub_left = "#A1A6AD"
        c_sub_right = "#C6C8CD"
        c_sample_txt = cm(0.22)
    else:
        c_blue = "#0B54A4"
        c_orange = "#F05A24"
        c_red = "#D92C33"
        c_red_edge = "#E89087"
        c_film_top = "#496487"
        c_film_left = "#3E6696"
        c_film_right = "#5F88BB"
        c_sub_left = "#A1A6AD"
        c_sub_right = "#C6C8CD"
        c_sample_txt = "#175CA7"

    return {
        "blue": c_blue,
        "orange": c_orange,
        "red": c_red,
        "red_edge": c_red_edge,
        "film_top": c_film_top,
        "film_left": c_film_left,
        "film_right": c_film_right,
        "sub_left": c_sub_left,
        "sub_right": c_sub_right,
        "sample_txt": c_sample_txt,
        "dash_gray": "#7B7F86",
        "ink": "#181A1F",
    }


def _style_open_axes(ax, x_in=True, y_in=True, lw=0.8):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.spines["left"].set_color("#181A1F")
    ax.spines["bottom"].set_color("#181A1F")
    ax.tick_params(axis="x", direction="in" if x_in else "out", length=3.8, width=lw, colors="#181A1F", pad=4)
    ax.tick_params(axis="y", direction="in" if y_in else "out", length=3.8, width=lw, colors="#181A1F", pad=4)


def _draw_film_substrate_inset(fig, rect, colors):
    ax = fig.add_axes(rect)
    ax.set_xlim(-0.2, 8.6)
    ax.set_ylim(0.0, 4.7)
    ax.set_aspect("equal")
    ax.axis("off")

    # Isometric block coordinates matching the reference slab aspect
    b0 = np.array([2.25, 0.35])
    dx_l = np.array([-2.05, 1.02])
    dx_r = np.array([5.80, 0.92])
    h_sub = np.array([0.0, 1.48])
    h_film = np.array([0.0, 0.50])

    bl = b0 + dx_l
    br = b0 + dx_r
    m0 = b0 + h_sub
    ml = bl + h_sub
    mr = br + h_sub
    t0 = m0 + h_film
    tl = ml + h_film
    tr = mr + h_film
    tb = tl + dx_r

    faces = [
        ([bl, b0, m0, ml], colors["sub_left"]),
        ([b0, br, mr, m0], colors["sub_right"]),
        ([ml, m0, t0, tl], colors["film_left"]),
        ([m0, mr, tr, t0], colors["film_right"]),
        ([tl, t0, tr, tb], colors["film_top"]),
    ]
    for verts, fc in faces:
        poly = mpatches.Polygon(verts, closed=True, facecolor=fc, edgecolor=fc, linewidth=0.35, antialiased=True)
        ax.add_patch(poly)

    # Subtle edge highlight along the front interface and ridges for crispness
    ax.plot([ml[0], m0[0], mr[0]], [ml[1], m0[1], mr[1]], color="#FFFFFF", alpha=0.12, lw=0.6)

    top_center = (tl + t0 + tr + tb) / 4.0
    sub_center = (b0 + br + mr + m0) / 4.0
    ax.text(
        top_center[0] - 0.15,
        top_center[1] + 0.03,
        "薄膜层",
        ha="center",
        va="center",
        fontsize=11.0,
        color="#FFFFFF",
        rotation=9.0,
    )
    ax.text(
        sub_center[0] - 0.05,
        sub_center[1] + 0.02,
        "基底",
        ha="center",
        va="center",
        fontsize=11.0,
        color=colors["ink"],
        rotation=9.0,
    )


def build_figure():
    rng = np.random.default_rng(851)
    colors = _resolve_colors()

    # Exact reference aspect ratio: 1695 / 1370 = 1.2372
    fig = plt.figure(figsize=(8.66, 7.0), dpi=240, facecolor="#FFFFFF")

    # Invisible white corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    fig.text(0.004, 0.004, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.996, 0.996, ".", color="#FFFFFF", fontsize=1)

    # =========================================================================
    # Panel b: Main resistivity-vs-temperature curve
    # =========================================================================
    ax_b = fig.add_axes([0.110, 0.112, 0.835, 0.800])
    _style_open_axes(ax_b, x_in=True, y_in=False, lw=0.85)

    t_anchors = np.array([
        1.5, 4.0, 7.0, 8.8, 9.6, 10.5, 12.0, 14.0, 16.0, 18.0,
        20.0, 22.5, 25.5, 28.5, 32.0, 36.0, 40.0, 45.0, 50.0, 56.0,
        64.0, 75.0, 88.0, 100.0, 115.0, 130.0, 145.0, 160.0, 175.0, 190.0, 200.0
    ])
    r_anchors = np.array([
        0.0, 0.0, 0.2, 1.0, 5.0, 16.0, 42.0, 72.0, 96.0, 112.0,
        134.0, 178.0, 228.0, 265.0, 294.0, 314.0, 326.0, 335.0, 342.0, 348.0,
        355.0, 365.0, 377.0, 390.0, 409.0, 430.0, 453.0, 478.0, 504.0, 532.0, 551.0
    ])
    t_main = np.linspace(1.5, 200.0, 600)
    r_main = PchipInterpolator(t_anchors, r_anchors)(t_main)
    r_main = np.clip(r_main, 0.0, None)
    ax_b.plot(t_main, r_main, color=colors["blue"], linewidth=3.0, solid_capstyle="round", zorder=3)

    ax_b.set_xlim(0.0, 200.0)
    ax_b.set_ylim(0.0, 600.0)
    xticks_b = np.arange(0, 201, 20)
    ax_b.set_xticks(xticks_b)
    ax_b.set_yticks(np.arange(0, 601, 100))
    # Taller inward ticks at 0, 100, 200 to match reference
    for tick, val in zip(ax_b.xaxis.get_major_ticks(), xticks_b):
        if val in (0, 100, 200):
            tick.tick1line.set_markersize(6.5)
        else:
            tick.tick1line.set_markersize(3.8)
    ax_b.tick_params(axis="both", labelsize=11.0)
    ax_b.set_xlabel(r"温度 $T$ (K)", fontsize=11.5, labelpad=6, color=colors["ink"])
    ax_b.set_ylabel(r"电阻率 ($\Omega\,\mathrm{sq}^{-1}$)", fontsize=11.5, labelpad=8, color=colors["ink"])

    # Panel b label
    fig.text(0.042, 0.935, "b", fontsize=14.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    # Sample annotation in upper-right clear area
    ax_b.text(
        93.0, 530.0,
        "三层复合薄膜 / 异质基底",
        fontsize=11.8,
        color=colors["sample_txt"],
        ha="left",
        va="center",
    )

    # =========================================================================
    # 3D Film / Substrate schematic inset
    # =========================================================================
    _draw_film_substrate_inset(fig, [0.625, 0.515, 0.285, 0.172], colors)

    # =========================================================================
    # Panel c: Normalized resistance onset inset (top-left)
    # =========================================================================
    ax_c = fig.add_axes([0.198, 0.654, 0.266, 0.242])
    _style_open_axes(ax_c, x_in=True, y_in=True, lw=0.75)
    ax_c.set_facecolor("none")

    t_c = np.linspace(34.5, 60.0, 240)
    # Dashed reference limit line
    r_lim = 0.943 + (t_c - 34.5) * (1.000 - 0.943) / (60.0 - 34.5)
    ax_c.plot(t_c, r_lim, linestyle="--", dashes=(2.5, 2.0), linewidth=1.25, color=colors["dash_gray"], zorder=2)

    # 14 T curve: stays close to limit above 46 K, slightly above at 42-48 K, drops below ~40 K
    t14_pts = np.array([34.9, 36.0, 38.0, 40.0, 42.5, 45.0, 48.0, 52.0, 56.0, 60.0])
    r14_pts = np.array([0.9295, 0.9362, 0.9465, 0.9554, 0.9628, 0.9682, 0.9742, 0.9825, 0.9912, 1.0000])
    t14_fine = np.linspace(34.9, 60.0, 260)
    r14_fine = PchipInterpolator(t14_pts, r14_pts)(t14_fine)
    ax_c.plot(t14_fine, r14_fine, color=colors["orange"], linewidth=2.15, zorder=4)

    # 0 T curve: merges with 14 T above ~50 K, falls below below 48 K
    t0_pts = np.array([38.5, 39.5, 41.0, 43.0, 45.0, 47.5, 50.0, 54.0, 57.0, 60.0])
    r0_pts = np.array([0.9295, 0.9362, 0.9450, 0.9548, 0.9636, 0.9718, 0.9781, 0.9866, 0.9933, 1.0000])
    t0_fine = np.linspace(38.5, 60.0, 260)
    r0_fine = PchipInterpolator(t0_pts, r0_pts)(t0_fine)
    ax_c.plot(t0_fine, r0_fine, color=colors["blue"], linewidth=2.15, zorder=3)

    ax_c.set_xlim(32.5, 60.0)
    ax_c.set_ylim(0.93, 1.00)
    ax_c.set_xticks([40, 50, 60])
    ax_c.set_yticks([0.93, 1.00])
    ax_c.set_yticklabels(["0.93", "1.00"])
    ax_c.tick_params(axis="both", labelsize=10.0)
    ax_c.set_xlabel(r"温度 $T$ (K)", fontsize=10.5, labelpad=3, color=colors["ink"])
    ax_c.set_ylabel(r"$R/R\,(60\,\mathrm{K})$", fontsize=10.5, labelpad=-8, color=colors["ink"])

    # Annotations inside panel c
    ax_c.text(43.2, 0.987, r"起始点 $T_{\mathrm{C}} = 45\,\mathrm{K}$", fontsize=10.0, color=colors["ink"], ha="center", va="center")
    ax_c.annotate(
        "",
        xy=(45.0, 0.969),
        xytext=(45.0, 0.982),
        arrowprops=dict(arrowstyle="-|>", color=colors["ink"], lw=1.6, mutation_scale=11),
    )
    ax_c.text(38.9, 0.968, "理论\n极限", fontsize=9.8, color=colors["dash_gray"], ha="center", va="center", linespacing=1.15)
    ax_c.annotate(
        "",
        xy=(39.9, 0.9565),
        xytext=(39.9, 0.9635),
        arrowprops=dict(arrowstyle="-|>", color=colors["dash_gray"], lw=1.1, mutation_scale=8.5),
    )
    ax_c.text(34.7, 0.950, "14 T", fontsize=10.0, color=colors["orange"], ha="center", va="center")
    ax_c.text(43.6, 0.945, "0 T", fontsize=10.0, color=colors["blue"], ha="center", va="center")

    fig.text(0.141, 0.892, "c", fontsize=13.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    # =========================================================================
    # Panel d: R vs T^2 inset (middle upper)
    # =========================================================================
    ax_d = fig.add_axes([0.348, 0.386, 0.240, 0.146])
    _style_open_axes(ax_d, x_in=True, y_in=True, lw=0.75)
    ax_d.set_facecolor("none")

    x_d_line = np.linspace(0.0, 2.25, 100)
    y_d_line = 0.326 + 0.063 * x_d_line
    ax_d.plot(x_d_line, y_d_line, linestyle="--", dashes=(2.2, 1.8), linewidth=1.1, color=colors["dash_gray"], zorder=2)

    x_d_pts = np.array([0.11, 0.125, 0.15, 0.19, 0.26, 0.40, 0.80, 1.50, 2.25])
    y_d_pts = np.array([0.300, 0.314, 0.326, 0.335, 0.342, 0.351, 0.376, 0.421, 0.468])
    x_d_fine = np.linspace(0.11, 2.25, 220)
    y_d_fine = PchipInterpolator(x_d_pts, y_d_pts)(x_d_fine)
    ax_d.plot(x_d_fine, y_d_fine, color=colors["blue"], linewidth=2.3, zorder=3)

    ax_d.set_xlim(0.0, 2.25)
    ax_d.set_ylim(0.30, 0.50)
    ax_d.set_xticks([0, 1, 2])
    ax_d.set_yticks([0.3, 0.4, 0.5])
    ax_d.tick_params(axis="both", labelsize=10.0)
    ax_d.set_xlabel(r"$T^2\;(10^4\,\mathrm{K}^2)$", fontsize=10.2, labelpad=3, color=colors["ink"])
    ax_d.set_ylabel(r"$R\;(\Omega\,\mathrm{sq}^{-1})$", fontsize=10.2, labelpad=3, color=colors["ink"])
    ax_d.text(1.66, 0.358, r"$R \approx T^2$", fontsize=10.5, color=colors["ink"], ha="center", va="center")

    fig.text(0.292, 0.526, "d", fontsize=13.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    # =========================================================================
    # Panel e: Low-temperature R(T) tail inset (middle lower)
    # =========================================================================
    ax_e = fig.add_axes([0.348, 0.179, 0.238, 0.153])
    _style_open_axes(ax_e, x_in=True, y_in=True, lw=0.75)
    ax_e.set_facecolor("none")

    t_e_anchors = np.array([1.5, 4.0, 6.5, 7.8, 8.5, 9.0, 9.4, 9.8, 10.2, 10.6, 11.0, 11.4])
    r_e_anchors = np.array([0.0, 0.0, 0.05, 0.25, 0.60, 1.15, 2.25, 4.10, 6.90, 11.10, 15.80, 20.10])
    t_e = np.linspace(1.5, 11.4, 150)
    r_e_base = PchipInterpolator(t_e_anchors, r_e_anchors)(t_e)
    noise_amp = 0.04 + 0.032 * np.clip(r_e_base, 0.0, 20.0)
    r_e = np.clip(r_e_base + rng.normal(0.0, noise_amp, size=t_e.size), -0.05, 20.4)
    # Smooth step-like thick trace matching reference scatter-curve look
    ax_e.plot(t_e, r_e, color=colors["blue"], linewidth=2.8, solid_capstyle="round", zorder=3)
    ax_e.scatter(t_e, r_e, s=18, color=colors["blue"], edgecolors="none", zorder=4)

    ax_e.set_xlim(0.0, 12.0)
    ax_e.set_ylim(-0.35, 20.5)
    ax_e.set_xticks([0, 5, 10])
    ax_e.set_yticks([0, 10, 20])
    ax_e.tick_params(axis="both", labelsize=10.0)
    ax_e.set_xlabel(r"温度 $T$ (K)", fontsize=10.2, labelpad=3, color=colors["ink"])
    ax_e.set_ylabel(r"$R\;(\Omega\,\mathrm{sq}^{-1})$", fontsize=10.2, labelpad=4, color=colors["ink"])

    fig.text(0.292, 0.326, "e", fontsize=13.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    # =========================================================================
    # Panel f: Scaling derivative inset (bottom right)
    # =========================================================================
    ax_f = fig.add_axes([0.650, 0.179, 0.252, 0.295])
    _style_open_axes(ax_f, x_in=True, y_in=True, lw=0.75)
    ax_f.set_facecolor("none")

    t_f_pts = np.linspace(8.5, 17.0, 145)
    f_anchors_x = np.array([8.5, 8.9, 9.5, 10.2, 11.0, 11.8, 12.8, 14.0, 15.2, 16.2, 17.0])
    f_anchors_y = np.array([0.96, 0.84, 0.83, 0.96, 1.24, 1.56, 2.04, 2.66, 3.28, 3.80, 4.22])
    y_f_base = PchipInterpolator(f_anchors_x, f_anchors_y)(t_f_pts)
    y_f_noise = rng.normal(0.0, 0.055 + 0.008 * (t_f_pts - 8.5), size=t_f_pts.size)
    y_f = np.clip(y_f_base + y_f_noise, 0.55, 4.48)
    # Slight upward scatter peak near 16.8 K matching reference
    y_f[-8:] += np.array([0.08, -0.05, 0.15, 0.18, 0.06, -0.04, 0.12, 0.04])

    # Linear fit dashed line extrapolating to (9.0, 0)
    t_fit = np.linspace(9.0, 17.0, 50)
    y_fit = 0.525 * (t_fit - 9.0)
    ax_f.plot(t_fit, y_fit, linestyle="--", dashes=(2.2, 1.8), linewidth=1.25, color=colors["ink"], zorder=4)

    # First marker open circle just like the reference image
    ax_f.scatter(t_f_pts[1:], y_f[1:], s=25, color=colors["red"], edgecolors=colors["red"], linewidths=0.25, zorder=3)
    ax_f.scatter([t_f_pts[0]], [1.03], s=25, facecolors="#FFFFFF", edgecolors=colors["red"], linewidths=1.0, zorder=5)

    ax_f.set_xlim(8.3, 17.2)
    ax_f.set_ylim(0.0, 5.0)
    ax_f.set_xticks([10, 12, 14, 16])
    ax_f.set_yticks([0, 1, 2, 3, 4, 5])
    ax_f.tick_params(axis="both", labelsize=10.0)
    ax_f.set_xlabel(r"温度 $T$ (K)", fontsize=10.2, labelpad=3, color=colors["ink"])
    ax_f.set_ylabel(r"$(\mathrm{d}\ln R/\mathrm{d}T)^{-2/3}$", fontsize=10.2, labelpad=4, color=colors["ink"])

    ax_f.text(8.62, 2.28, r"转变点 $T_{\mathrm{B}} = 9\,\mathrm{K}$", fontsize=9.8, color=colors["ink"], ha="left", va="center")
    ax_f.annotate(
        "",
        xy=(9.12, 0.28),
        xytext=(9.12, 1.98),
        arrowprops=dict(arrowstyle="-|>", color=colors["ink"], lw=1.2, mutation_scale=10),
    )

    fig.text(0.613, 0.471, "f", fontsize=13.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
