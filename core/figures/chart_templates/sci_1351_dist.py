import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def rounded_rect_verts(x0, y0, x1, y1, r_px_frac, box_w_in, box_h_in, xlim, ylim,
                       round_bl=True, round_br=True, round_tr=True, round_tl=True, n_arc=20):
    """Build polygon vertices with truly circular rounded corners in display space."""
    dx = xlim[1] - xlim[0]
    dy = ylim[1] - ylim[0]
    # Convert physical radius (in inches) to data-space rx, ry
    r_in = r_px_frac
    rx = r_in * dx / box_w_in
    ry = r_in * dy / box_h_in
    rx = min(rx, (x1 - x0) * 0.49)
    ry = min(ry, (y1 - y0) * 0.49)

    pts = []
    # Bottom-left
    if round_bl:
        th = np.linspace(np.pi, 1.5 * np.pi, n_arc)
        pts.extend(zip(x0 + rx + rx * np.cos(th), y0 + ry + ry * np.sin(th)))
    else:
        pts.append((x0, y0))
    # Bottom-right
    if round_br:
        th = np.linspace(1.5 * np.pi, 2.0 * np.pi, n_arc)
        pts.extend(zip(x1 - rx + rx * np.cos(th), y0 + ry + ry * np.sin(th)))
    else:
        pts.append((x1, y0))
    # Top-right
    if round_tr:
        th = np.linspace(0.0, 0.5 * np.pi, n_arc)
        pts.extend(zip(x1 - rx + rx * np.cos(th), y1 - ry + ry * np.sin(th)))
    else:
        pts.append((x1, y1))
    # Top-left
    if round_tl:
        th = np.linspace(0.5 * np.pi, np.pi, n_arc)
        pts.extend(zip(x0 + rx + rx * np.cos(th), y1 - ry + ry * np.sin(th)))
    else:
        pts.append((x0, y1))
    return pts


def main():
    recolor_env = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_env:
        pal = get_palette("auto")
        # Ensure strong visual change across the whole canvas for theme recolor mode
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_ald = pal[0]
        c_pvd = pal[1]
        c_cvd = pal[2]
        c_star = pal[3]
        c_ref_blue = pal[0]
        c_ref_green = pal[1]
        c_ref_orange = pal[2]
        c_hatch = pal[4]
        ald_alpha = 0.72
        pvd_alpha = 0.72
        cvd_alpha = 0.72
        hatch_alpha = 0.22
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_ald = cmap(0.18)
        c_pvd = cmap(0.45)
        c_cvd = cmap(0.72)
        c_star = cmap(0.92)
        c_ref_blue = cmap(0.20)
        c_ref_green = cmap(0.48)
        c_ref_orange = cmap(0.78)
        c_hatch = cmap(0.55)
        ald_alpha = 0.72
        pvd_alpha = 0.72
        cvd_alpha = 0.72
        hatch_alpha = 0.22
    else:
        # Exact reference palette from d08894.png
        c_ald = "#DDF2FB"
        c_pvd = "#E3EED9"
        c_cvd = "#FCE1D6"
        c_star = "#EC1C24"
        c_ref_blue = "#2A779C"
        c_ref_green = "#6DA639"
        c_ref_orange = "#E86C24"
        c_hatch = "#000000"
        ald_alpha = 1.0
        pvd_alpha = 1.0
        cvd_alpha = 1.0
        hatch_alpha = 0.095

    fig_w, fig_h = 6.20, 5.97
    ax_rect = [0.168, 0.145, 0.742, 0.562]
    box_w_in = fig_w * ax_rect[2]
    box_h_in = fig_h * ax_rect[3]
    xlim = (0.0, 1200.0)
    ylim = (0.0, 100.0)

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes(ax_rect, facecolor="#FFFFFF")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # --- 1. Shaded process regions ---
    # ALD pill: x=10..440, y=88.8..99.5
    ald_verts = rounded_rect_verts(
        10, 88.8, 440, 99.5, 0.18, box_w_in, box_h_in, xlim, ylim
    )
    ax.add_patch(Polygon(ald_verts, closed=True, facecolor=c_ald, edgecolor="none",
                         alpha=ald_alpha, zorder=1))

    # PVD rounded box: x=100..650, y=0..60
    pvd_verts = rounded_rect_verts(
        100, 0, 650, 60, 0.17, box_w_in, box_h_in, xlim, ylim
    )
    ax.add_patch(Polygon(pvd_verts, closed=True, facecolor=c_pvd, edgecolor="none",
                         alpha=pvd_alpha, zorder=1))

    # CVD rounded box: x=700..1200 (flat right edge against right spine), y=50..97
    cvd_verts = rounded_rect_verts(
        700, 50, 1200, 97, 0.17, box_w_in, box_h_in, xlim, ylim,
        round_bl=True, round_br=False, round_tr=False, round_tl=True
    )
    ax.add_patch(Polygon(cvd_verts, closed=True, facecolor=c_cvd, edgecolor="none",
                         alpha=cvd_alpha, zorder=1))

    # --- 2. Translucent diagonal stripe overlay for BEOL limit (x >= 450) ---
    # Draw stripes at exact 45 deg in display coordinates, clipped to [450, 1200] x [0, 100]
    clip_rect = Rectangle((450, 0), 750, 100, transform=ax.transData)
    # In physical inches: height = box_h_in, width of [450..1200] = box_w_in * 750 / 1200
    # Convert 45 deg physical slope: dy/dx = (100/box_h_in) / (1200/box_w_in)
    slope = (box_w_in / 1200.0) / (box_h_in / 100.0)
    # For stripe y = slope * (x - x_int), bottom at y=0 => x = x_int, top at y=100 => x = x_int + 100/slope
    # Stripe spacing matched to reference (~55 data-x units) and width (~20 data-x units)
    pitch = 56.0
    width = 19.5
    top_dx = 100.0 / slope
    x_starts = np.arange(450.0 - top_dx - pitch, 1200.0 + pitch, pitch)
    for xs in x_starts:
        poly = Polygon(
            [
                (xs, 0.0),
                (xs + width, 0.0),
                (xs + width + top_dx, 100.0),
                (xs + top_dx, 100.0),
            ],
            closed=True,
            facecolor=c_hatch,
            edgecolor="none",
            alpha=hatch_alpha,
            zorder=2,
        )
        poly.set_clip_path(clip_rect)
        ax.add_patch(poly)

    # --- 3. Region text labels (Chinese-localized) ---
    text_color = "#111111"
    ax.text(32, 94.1, "原子层沉积 (ALD)", fontsize=9.0, fontweight="medium",
            color=text_color, ha="left", va="center", zorder=4)
    ax.text(130, 55.5, "物理气相沉积\n(PVD)", fontsize=10.5, fontweight="medium",
            color=text_color, ha="left", va="top", linespacing=1.22, zorder=4)
    ax.text(738, 92.2, "化学气相沉积\n(CVD)", fontsize=10.5, fontweight="medium",
            color=text_color, ha="left", va="top", linespacing=1.22, zorder=4)

    # Vertical BEOL limit label sitting right on the left edge of the hatched zone
    ax.text(444, 50.0, "后道工艺极限 (BEOL)", fontsize=9.8, fontweight="medium",
            color=text_color, ha="right", va="center", rotation=90, zorder=4)

    # --- 4. Red star ("本研究") ---
    ax.plot(
        [350.0], [94.6],
        marker="*", markersize=21, markerfacecolor=c_star,
        markeredgecolor="none", linestyle="none", zorder=5, clip_on=False
    )
    ax.text(350.0, 86.2, "本研究", fontsize=11.0, fontweight="medium",
            color=text_color, ha="center", va="top", zorder=5)

    # --- 5. Top reference ticks and angled labels ---
    refs = [
        (150.0, "文献 [37]", c_ref_blue),
        (450.0, "文献 [14,38]", c_ref_blue),
        (650.0, "文献 [39]", c_ref_green),
        (700.0, "文献 [40]", c_ref_orange),
        (800.0, "文献 [41]", c_ref_orange),
        (850.0, "文献 [41,42]", c_ref_orange),
        (1000.0, "文献 [44]", c_ref_orange),
        (1050.0, "文献 [45]", c_ref_orange),
    ]
    for rx, label, col in refs:
        ax.plot([rx, rx], [100.0, 102.6], color="#222222", linewidth=0.95,
                clip_on=False, zorder=6)
        ax.text(
            rx, 104.2, label,
            fontsize=7.6, color=col, fontweight="medium",
            rotation=90, rotation_mode="anchor",
            ha="left", va="center", clip_on=False, zorder=6,
        )

    # --- 6. Axes ticks, labels, and spines ---
    ax.set_xticks([0, 200, 400, 600, 800, 1000, 1200])
    ax.set_xticklabels(["0", "200", "400", "600", "800", "1,000", "1,200"])
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%d"))

    ax.tick_params(axis="x", direction="in", top=False, bottom=True,
                   length=5.0, width=0.95, pad=6, labelsize=10.5, colors="#111111")
    ax.tick_params(axis="y", direction="in", left=True, right=False,
                   length=5.0, width=0.95, pad=6, labelsize=10.5, colors="#111111")

    ax.set_xlabel("温度 (°C)", fontsize=12.0, labelpad=8, color="#111111")
    ax.set_ylabel("台阶覆盖率 (%)", fontsize=12.0, labelpad=8, color="#111111")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)
        spine.set_zorder(7)

    # Panel label 'c' matching top-left corner of reference
    fig.text(0.052, 0.835, "c", fontsize=19, fontweight="bold",
             color="#000000", ha="left", va="top")

    # Invisible spacer at bottom so tight bbox preserves reference AR ~ 1.039
    fig.text(0.052, 0.02, " ", fontsize=8, color="#FFFFFF")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
