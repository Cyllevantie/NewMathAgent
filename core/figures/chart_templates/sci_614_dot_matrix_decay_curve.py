import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_white(hex_color: str, alpha: float) -> str:
    """Blend a color toward white so background panels remain soft under theme recolor."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    blended = rgb * alpha + (1.0 - alpha)
    return mcolors.to_hex(blended)


def _get_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_hi = pal[0]
        c_lo = pal[1]
        c_mid = pal[2]
        c_bar_nr = pal[3]
        c_bar_r = pal[0]
        c_dot_lo = pal[2]
        c_dot_hi = pal[4]
        c_arrow_main = pal[0]
        c_arrow_sub = pal[1]
        c_label_hi = pal[0]
        c_bg_peach = _blend_white(pal[0], 0.16)
        c_bg_blue = _blend_white(pal[2], 0.22)
        c_km_hi = pal[0]
        c_km_lo = pal[2]
    else:
        c_hi = "#99000D"
        c_lo = "#377BB3"
        c_mid = "#2EA7E0"
        c_bar_nr = "#FDB462"
        c_bar_r = "#E7298A"
        c_dot_lo = "#87CEEB"
        c_dot_hi = "#FF0000"
        c_arrow_main = "#EA5514"
        c_arrow_sub = "#377BB3"
        c_label_hi = "#E60012"
        c_bg_peach = "#FBE2D1"
        c_bg_blue = "#C9E8F7"
        c_km_hi = "#DC050C"
        c_km_lo = "#55A8E0"

    if cmap_name:
        hm_cmap = plt.get_cmap(cmap_name)
        hm_use_exact = False
    else:
        if use_pal:
            hm_cmap = mcolors.LinearSegmentedColormap.from_list(
                "pal_seq", [_blend_white(c_hi, 0.14), _blend_white(c_hi, 0.50), c_hi]
            )
            hm_use_exact = False
        else:
            hm_cmap = mcolors.LinearSegmentedColormap.from_list(
                "orig_reds",
                ["#FEE5D9", "#FEDBCC", "#FDC9B3", "#FCB99F", "#F34D36", "#F24934", "#B91017", "#99000D"],
            )
            hm_use_exact = True

    return {
        "c_bar_nr": c_bar_nr,
        "c_bar_r": c_bar_r,
        "c_dot_lo": c_dot_lo,
        "c_dot_hi": c_dot_hi,
        "c_arrow_main": c_arrow_main,
        "c_arrow_sub": c_arrow_sub,
        "c_label_hi": c_label_hi,
        "c_bg_peach": c_bg_peach,
        "c_bg_blue": c_bg_blue,
        "c_km_hi": c_km_hi,
        "c_km_lo": c_km_lo,
        "hm_cmap": hm_cmap,
        "hm_use_exact": hm_use_exact,
        "use_pal": use_pal,
    }


def _draw_cycle_dart(ax, cx, cy, angle_rad, length, width, main_col, sub_col, reverse=False):
    """Draw a dual-tone chevron dart arrow tangent to the cycle ellipse."""
    if reverse:
        angle_rad = angle_rad + np.pi
    ux, uy = np.cos(angle_rad), np.sin(angle_rad)
    nx, ny = -uy, ux

    # Main orange chevron arrowhead pointing forward
    tip = (cx + ux * length * 0.58, cy + uy * length * 0.58)
    wing_l = (cx - ux * length * 0.28 + nx * width * 0.58, cy - uy * length * 0.28 + ny * width * 0.58)
    wing_r = (cx - ux * length * 0.28 - nx * width * 0.58, cy - uy * length * 0.28 - ny * width * 0.58)
    notch = (cx - ux * length * 0.04, cy - uy * length * 0.04)
    poly_main = Polygon(
        [tip, wing_l, notch, wing_r],
        closed=True,
        facecolor=main_col,
        edgecolor="#222222",
        linewidth=0.45,
        zorder=5,
    )
    ax.add_patch(poly_main)

    # Secondary blue tail chevron behind/overlapping slightly
    tail_tip = (cx + ux * length * 0.14, cy + uy * length * 0.14)
    tail_l = (cx - ux * length * 0.68 + nx * width * 0.42, cy - uy * length * 0.68 + ny * width * 0.42)
    tail_r = (cx - ux * length * 0.68 - nx * width * 0.42, cy - uy * length * 0.68 - ny * width * 0.42)
    tail_notch = (cx - ux * length * 0.42, cy - uy * length * 0.42)
    poly_sub = Polygon(
        [tail_tip, tail_l, tail_notch, tail_r],
        closed=True,
        facecolor=sub_col,
        edgecolor="#222222",
        linewidth=0.35,
        zorder=4,
    )
    ax.add_patch(poly_sub)


def _ellipse_point_and_tangent(ecx, ecy, rx, ry, theta_deg):
    """Return point (x, y) and clockwise tangent angle (rad) on an ellipse."""
    t = np.deg2rad(theta_deg)
    x = ecx + rx * np.cos(t)
    y = ecy + ry * np.sin(t)
    # Clockwise direction is decreasing theta -> derivative (-rx*(-sin t), ry*(-cos t)) = (rx*sin t, -ry*cos t)
    dx = rx * np.sin(t)
    dy = -ry * np.cos(t)
    ang = np.arctan2(dy, dx)
    return x, y, ang


def _build_km_data():
    """Construct realistic step curves matching panel e of the reference."""
    # Red curve (三模块高值, n=43)
    t_hi = np.array([
        0, 2, 3, 4, 5, 6, 7, 9, 10, 14, 15, 17, 19, 21, 22, 24, 26, 28,
        32, 35, 39, 43, 47, 52, 58, 60, 66, 70, 76, 84, 92, 98, 105
    ], dtype=float)
    s_hi = np.array([
        100, 95.3, 93.0, 88.4, 83.7, 76.7, 72.1, 69.8, 69.8, 67.4, 67.4,
        65.0, 62.6, 57.6, 55.1, 52.6, 50.1, 48.2, 48.2, 48.2, 48.2, 48.2,
        48.2, 48.2, 48.2, 39.8, 39.8, 39.8, 39.8, 39.8, 39.8, 39.8, 39.8
    ], dtype=float)
    censor_hi = np.array([
        3.5, 6.2, 8.1, 11.2, 12.6, 15.8, 18.0, 20.5, 23.0, 27.2, 29.0,
        32.5, 36.2, 40.5, 44.0, 48.0, 51.5, 55.2, 67.5, 69.2, 82.0, 93.5, 104.0
    ], dtype=float)

    # Blue curve (其余组, n=111)
    t_lo = np.array([
        0, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 12, 13.5, 15,
        17, 19, 21, 24, 27, 30, 34, 37, 41, 45, 50, 54, 62, 69, 76, 85, 95, 106
    ], dtype=float)
    s_lo = np.array([
        100, 96.4, 92.8, 88.3, 82.9, 76.6, 68.5, 63.1, 58.6, 54.1, 48.6, 46.8,
        45.0, 43.2, 40.5, 38.7, 37.8, 36.0, 33.3, 30.6, 28.8, 27.0, 25.2, 25.2,
        25.2, 22.8, 22.8, 19.6, 19.6, 19.6, 19.6, 19.6
    ], dtype=float)
    censor_lo = np.array([
        4.0, 6.8, 8.8, 11.4, 14.2, 16.5, 18.8, 21.8, 25.2, 28.5, 31.4,
        35.0, 38.2, 41.5, 44.2, 47.0, 49.5, 52.8, 56.0, 61.5, 66.0, 72.0,
        79.0, 86.0, 91.0, 97.0, 102.0
    ], dtype=float)

    def interp_step(tc, ts, tq):
        idx = np.searchsorted(ts, tq, side="right") - 1
        idx = np.clip(idx, 0, len(tc) - 1)
        return tc[idx]

    return (
        t_hi, s_hi, censor_hi, interp_step(s_hi, t_hi, censor_hi),
        t_lo, s_lo, censor_lo, interp_step(s_lo, t_lo, censor_lo),
    )


def main():
    pal = _get_colors()

    fig = plt.figure(figsize=(10.4, 7.98), facecolor="#FFFFFF")

    # Panel c: full-height left column (pure figure canvas in normalized coords)
    ax_c = fig.add_axes([0.02, 0.04, 0.60, 0.92])
    ax_c.set_xlim(0.0, 0.62)
    ax_c.set_ylim(0.0, 0.95)
    ax_c.axis("off")

    # Panel labels c, d, e
    fig.text(0.047, 0.920, "c", fontsize=19, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.652, 0.920, "d", fontsize=19, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.652, 0.495, "e", fontsize=19, fontweight="bold", va="top", ha="left", color="#000000")

    # ------------------------------------------------------------------
    # Panel c (top): Cycle diagram
    # ------------------------------------------------------------------
    ecx, ecy = 0.305, 0.728
    rx, ry = 0.232, 0.162

    cycle_ell = Ellipse(
        (ecx, ecy), width=2 * rx, height=2 * ry,
        fill=False, edgecolor="#999999", linewidth=2.2, zorder=1
    )
    ax_c.add_patch(cycle_ell)

    ax_c.text(ecx, ecy + 0.002, "主环路/耦合流程", fontsize=12.5, fontweight="normal",
              ha="center", va="center", color="#111111")

    # 8 state nodes around the ellipse
    nodes = [
        (117, "输入态 A", (0.195, 0.880)),
        (60,  "聚合态 B", (0.432, 0.875)),
        (24,  "转换态 C", (0.520, 0.784)),
        (-28, "中间态 D", (0.496, 0.658)),
        (-90, "枢纽态 E", (0.305, 0.578)),
        (-154,"稳定态 F", (0.114, 0.646)),
        (175, "过渡态 G", (0.072, 0.728)),
        (150, "回流态 H", (0.080, 0.812)),
    ]
    for _, label, (nx, ny) in nodes:
        bw = 0.118 if len(label) >= 5 else 0.108
        bh = 0.036
        rect = FancyBboxPatch(
            (nx - bw / 2, ny - bh / 2), bw, bh,
            boxstyle="round,pad=0.002,rounding_size=0.002",
            facecolor="#FFFFFF", edgecolor="#C7BF9D", linewidth=1.15, zorder=3
        )
        ax_c.add_patch(rect)
        ax_c.text(nx, ny - 0.001, label, fontsize=10.2, ha="center", va="center", color="#111111", zorder=4)

    # 8 transition darts & module labels (clockwise)
    transitions = [
        (88,  "M1", (0.000,-0.028), False, False),   # top: M1
        (43,  "M2", (0.043, 0.006), False, False),   # top-right: M2
        (-4,  "M3", (0.040,-0.001), False, False),   # right: M3
        (-56, "M4", (0.042,-0.010), False, False),   # bottom-right: M4
        (-123,"M5", (0.020, 0.026), False, True),    # bottom-left: M5 (paired dart)
        (-166,"M6", (0.044, 0.004), False, False),   # left-lower: M6
        (165, "M7", (0.044,-0.005), False, False),   # left-mid: M7
        (134, "M8", (0.038,-0.014), False, False),   # left-upper: M8
    ]
    for theta, mlabel, (dx, dy), rev, is_double in transitions:
        if is_double:
            # Draw paired darts along the arc like the reversible step in original
            x1, y1, ang1 = _ellipse_point_and_tangent(ecx, ecy, rx, ry, theta + 7)
            x2, y2, ang2 = _ellipse_point_and_tangent(ecx, ecy, rx, ry, theta - 7)
            _draw_cycle_dart(ax_c, x1, y1, ang1, 0.031, 0.022, pal["c_arrow_main"], pal["c_arrow_sub"], reverse=True)
            _draw_cycle_dart(ax_c, x2, y2, ang2, 0.031, 0.022, pal["c_arrow_main"], pal["c_arrow_sub"], reverse=False)
            xm, ym, _ = _ellipse_point_and_tangent(ecx, ecy, rx, ry, theta)
            ax_c.text(xm + dx, ym + dy, mlabel, fontsize=10.5, fontweight="bold",
                      ha="center", va="center", color=pal["c_label_hi"], zorder=6)
        else:
            xp, yp, ang = _ellipse_point_and_tangent(ecx, ecy, rx, ry, theta)
            _draw_cycle_dart(ax_c, xp, yp, ang, 0.035, 0.024, pal["c_arrow_main"], pal["c_arrow_sub"], reverse=rev)
            ax_c.text(xp + dx, yp + dy, mlabel, fontsize=10.5, fontweight="bold",
                      ha="center", va="center", color=pal["c_label_hi"], zorder=6)

    # ------------------------------------------------------------------
    # Panel c (middle): Pale peach heatmap panel
    # ------------------------------------------------------------------
    box_x0, box_w = 0.029, 0.575
    peach_y0, peach_h = 0.312, 0.228
    peach_rect = Rectangle(
        (box_x0, peach_y0), box_w, peach_h,
        facecolor=pal["c_bg_peach"], edgecolor="#BCBCBC", linewidth=0.9, zorder=1
    )
    ax_c.add_patch(peach_rect)

    ax_c.text(box_x0 + box_w * 0.44, peach_y0 + peach_h - 0.031,
              "达标组与未达标组对比", fontsize=12.8, ha="center", va="center", color="#111111", zorder=3)

    mod_labels = ["M5", "M4", "M6", "M2", "M1", "M3", "M7", "M8"]
    mod_is_red = [True, True, True, False, False, False, False, False]
    hm_vals = [1.00, 0.90, 0.72, 0.70, 0.48, 0.42, 0.36, 0.30]
    hm_exact_cols = ["#99000D", "#B91017", "#F24934", "#F34D36", "#FCB99F", "#FDC9B3", "#FEDBCC", "#FEE5D9"]
    hm_stars = ["**", "**", "*", "**", "**", "不显著", "不显著", "不显著"]

    cell_w = 0.060
    cell_h = 0.064
    hm_x0 = box_x0 + 0.005
    hm_y0 = peach_y0 + 0.106
    norm_hm = mcolors.Normalize(vmin=0.25, vmax=1.00)

    for i in range(8):
        cx0 = hm_x0 + i * cell_w
        if pal["hm_use_exact"]:
            fc = hm_exact_cols[i]
        else:
            fc = pal["hm_cmap"](norm_hm(hm_vals[i]))
        cell = Rectangle(
            (cx0, hm_y0), cell_w, cell_h,
            facecolor=fc, edgecolor="#FFFFFF", linewidth=1.2, zorder=3
        )
        ax_c.add_patch(cell)

        star_txt = hm_stars[i]
        if star_txt.startswith("*"):
            ax_c.text(cx0 + cell_w / 2, hm_y0 + cell_h / 2 - 0.004, star_txt,
                      fontsize=13.5, fontweight="bold", ha="center", va="center", color="#000000", zorder=4)
        else:
            # Determine contrast color for non-significant label under theme recolor
            rgb = mcolors.to_rgb(fc)
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            tcol = "#FFFFFF" if lum < 0.45 else "#111111"
            ax_c.text(cx0 + cell_w / 2, hm_y0 + cell_h / 2, star_txt,
                      fontsize=8.2, ha="center", va="center", color=tcol, zorder=4)

        # Short white tick below each cell
        ax_c.plot([cx0 + cell_w / 2, cx0 + cell_w / 2], [hm_y0 - 0.010, hm_y0],
                  color="#FFFFFF", linewidth=1.1, zorder=4)

        # Module label underneath (horizontal, crisp)
        lbl_col = pal["c_label_hi"] if mod_is_red[i] else "#111111"
        ax_c.text(cx0 + cell_w / 2, hm_y0 - 0.044, mod_labels[i],
                  fontsize=11.0, fontweight="bold" if mod_is_red[i] else "normal",
                  ha="center", va="center", color=lbl_col, zorder=4)

    # Vertical colorbar inside right side of peach panel
    cb_x0 = hm_x0 + 8 * cell_w + 0.019
    cb_w = 0.019
    cb_y0 = peach_y0 + 0.058
    cb_h = 0.125
    n_grad = 120
    grad_vals = np.linspace(0.25, 1.00, n_grad)
    dy_g = cb_h / n_grad
    for g_idx, gv in enumerate(grad_vals):
        gcol = pal["hm_cmap"](norm_hm(gv))
        ax_c.add_patch(Rectangle(
            (cb_x0, cb_y0 + g_idx * dy_g), cb_w, dy_g + 0.0005,
            facecolor=gcol, edgecolor="none", zorder=3
        ))
    ax_c.add_patch(Rectangle(
        (cb_x0, cb_y0), cb_w, cb_h,
        facecolor="none", edgecolor="#FFFFFF", linewidth=0.9, zorder=4
    ))
    ax_c.text(cb_x0 + cb_w * 0.55, cb_y0 + cb_h + 0.023, r"$\log_2$比值",
              fontsize=10.2, ha="center", va="center", color="#111111", zorder=4)

    for tv in [0.25, 0.50, 0.75, 1.00]:
        ty = cb_y0 + (tv - 0.25) / 0.75 * cb_h
        ax_c.plot([cb_x0, cb_x0 + cb_w * 0.26], [ty, ty], color="#FFFFFF", linewidth=0.9, zorder=5)
        ax_c.text(cb_x0 + cb_w + 0.006, ty, f"{tv:.2f}", fontsize=9.2, ha="left", va="center", color="#111111", zorder=4)

    # ------------------------------------------------------------------
    # Panel c (bottom): Pale blue dot plot panel
    # ------------------------------------------------------------------
    blue_y0, blue_h = 0.068, 0.224
    blue_rect = Rectangle(
        (box_x0, blue_y0), box_w, blue_h,
        facecolor=pal["c_bg_blue"], edgecolor="#BCBCBC", linewidth=0.9, zorder=1
    )
    ax_c.add_patch(blue_rect)

    # Dot radii (in data coords -> account for aspect ratio of ax_c!)
    # ax_c physical size in inches: (0.60*10.4, 0.92*7.98) = (6.24, 7.3416)
    # data span: (0.62, 0.95) -> px_per_unit_x = 6.24/0.62 = 10.0645, px_per_unit_y = 7.3416/0.95 = 7.7280
    # So use scatter with exact point-area sizes to guarantee perfectly circular dots!
    dot_y = blue_y0 + 0.180
    dot_sizes = [350, 450, 315, 370, 370, 360, 295, 295]
    dot_edge = ["#000000", "#000000", "#000000", "#000000", "#000000", "none", "#000000", "none"]
    dot_fill = [
        pal["c_dot_lo"], pal["c_dot_lo"], pal["c_dot_lo"], pal["c_dot_lo"],
        pal["c_dot_lo"], pal["c_dot_lo"], pal["c_dot_lo"], pal["c_dot_hi"],
    ]

    for i in range(8):
        dx_c = hm_x0 + (i + 0.5) * cell_w
        lw_d = 1.45 if dot_edge[i] != "none" else 0.0
        ax_c.scatter([dx_c], [dot_y], s=dot_sizes[i], c=[dot_fill[i]],
                     edgecolors=dot_edge[i], linewidths=lw_d, zorder=4)
        lbl_col = pal["c_label_hi"] if mod_is_red[i] else "#111111"
        ax_c.text(dx_c, dot_y - 0.056, mod_labels[i],
                  fontsize=11.0, fontweight="bold" if mod_is_red[i] else "normal",
                  ha="center", va="center", color=lbl_col, zorder=4)

    # Right legend inside blue panel (综合留存 / 风险比)
    leg_x = hm_x0 + 8 * cell_w + 0.036
    ax_c.text(leg_x, dot_y - 0.002, "综合\n留存", fontsize=10.8, ha="center", va="center",
              color="#111111", linespacing=1.18, zorder=4)
    ax_c.scatter([leg_x - 0.031], [blue_y0 + 0.095], s=62, c=[pal["c_dot_lo"]], edgecolors="none", zorder=4)
    ax_c.text(leg_x - 0.017, blue_y0 + 0.095, "风险比 < 1", fontsize=9.8, ha="left", va="center", color="#111111", zorder=4)
    ax_c.scatter([leg_x - 0.031], [blue_y0 + 0.036], s=62, c=[pal["c_dot_hi"]], edgecolors="none", zorder=4)
    ax_c.text(leg_x - 0.017, blue_y0 + 0.036, "风险比 > 1", fontsize=9.8, ha="left", va="center", color="#111111", zorder=4)

    # Bottom FDR size legend inside blue panel
    ax_c.text(box_x0 + 0.075, blue_y0 + 0.037, "校正显著度", fontsize=10.8, ha="center", va="center", color="#111111", zorder=4)
    fdr_items = [(0.205, 165, "1"), (0.282, 305, "0.05"), (0.378, 430, "0.01")]
    for fx, fs, flbl in fdr_items:
        ax_c.scatter([fx], [blue_y0 + 0.037], s=fs, c=["#000000"], edgecolors="none", zorder=4)
        ax_c.text(fx + 0.022, blue_y0 + 0.037, flbl, fontsize=10.4, ha="left", va="center", color="#111111", zorder=4)

    # ------------------------------------------------------------------
    # Panel d (top-right): Stacked bar chart
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.725, 0.548, 0.228, 0.312])
    r_counts = np.array([25.0, 40.0])
    nr_counts = np.array([12.0, 57.0])
    totals = r_counts + nr_counts
    r_pct = r_counts / totals * 100.0
    nr_pct = nr_counts / totals * 100.0

    xs = np.array([0.0, 0.85])
    bar_w = 0.68
    ax_d.bar(xs, r_pct, width=bar_w, color=pal["c_bar_r"], edgecolor="none", label="达标", zorder=3)
    ax_d.bar(xs, nr_pct, width=bar_w, bottom=r_pct, color=pal["c_bar_nr"], edgecolor="none", label="未达标", zorder=3)

    # Bold white count labels inside bars
    for i in range(2):
        ax_d.text(xs[i], r_pct[i] / 2.0, f"{int(r_counts[i])}",
                  fontsize=13.0, fontweight="bold", ha="center", va="center", color="#FFFFFF", zorder=4)
        ax_d.text(xs[i], r_pct[i] + nr_pct[i] / 2.0, f"{int(nr_counts[i])}",
                  fontsize=13.0, fontweight="bold", ha="center", va="center", color="#FFFFFF", zorder=4)

    # P-value above bars
    ax_d.text(xs.mean(), 102.5, r"$P = 0.011$", fontsize=10.5, ha="center", va="bottom", color="#111111")

    # Legend above plot (未达标 left, 达标 right — matching NR / R order)
    handles, labels = ax_d.get_legend_handles_labels()
    ax_d.legend(
        [handles[1], handles[0]], [labels[1], labels[0]],
        loc="lower center", bbox_to_anchor=(0.48, 1.07), ncol=2,
        frameon=False, handlelength=1.1, handleheight=1.1,
        handletextpad=0.45, columnspacing=1.3, fontsize=11.5
    )

    ax_d.set_xlim(-0.52, 1.37)
    ax_d.set_ylim(-2, 105)
    ax_d.set_xticks(xs)
    ax_d.set_xticklabels(["三模块高值", "其余组"], fontsize=11.2, color="#111111")
    ax_d.tick_params(axis="x", length=0, pad=7)
    ax_d.set_yticks([0, 25, 50, 75, 100])
    ax_d.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=10.2, color="#111111")
    ax_d.set_ylabel("占比 (%)", fontsize=12.0, labelpad=6, color="#111111")
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.9)
    ax_d.spines["bottom"].set_linewidth(0.9)
    ax_d.spines["left"].set_bounds(0, 100)

    # ------------------------------------------------------------------
    # Panel e (bottom-right): Kaplan-Meier step curve + risk table
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.725, 0.214, 0.228, 0.256])
    t_hi, s_hi, c_hi, cy_hi, t_lo, s_lo, c_lo, cy_lo = _build_km_data()

    ax_e.step(t_lo, s_lo, where="post", color=pal["c_km_lo"], linewidth=2.1, zorder=3)
    ax_e.step(t_hi, s_hi, where="post", color=pal["c_km_hi"], linewidth=2.1, zorder=4)

    # Censor ticks (+) along both curves
    ax_e.plot(c_lo, cy_lo, linestyle="none", marker="+", markersize=4.5,
              markeredgewidth=0.9, color=pal["c_km_lo"], zorder=4)
    ax_e.plot(c_hi, cy_hi, linestyle="none", marker="+", markersize=4.5,
              markeredgewidth=0.9, color=pal["c_km_hi"], zorder=5)

    ax_e.set_xlim(-8, 108)
    ax_e.set_ylim(-2, 104)
    ax_e.set_yticks([0, 25, 50, 75, 100])
    ax_e.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=10.2, color="#111111")
    ax_e.set_ylabel("留存率 (%)", fontsize=12.0, labelpad=6, color="#111111")
    ax_e.set_xticks([])
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["bottom"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.9)
    ax_e.spines["left"].set_bounds(0, 100)

    # Internal legend matching original thick horizontal bar swatches
    ax_e.plot([10, 17], [94, 94], color=pal["c_km_hi"], linewidth=4.2, solid_capstyle="butt", zorder=6)
    ax_e.text(20, 94, "三模块高值", fontsize=10.5, ha="left", va="center", color="#111111", zorder=6)
    ax_e.plot([10, 17], [81, 81], color=pal["c_km_lo"], linewidth=4.2, solid_capstyle="butt", zorder=6)
    ax_e.text(20, 81, "其余组", fontsize=10.5, ha="left", va="center", color="#111111", zorder=6)

    # Log-rank annotation
    ax_e.text(2.0, 16, "对数秩检验，\n" + r"$P = 0.018$",
              fontsize=9.8, ha="left", va="center", color="#111111", linespacing=1.35)

    # Risk table axis cleanly aligned below ax_e
    ax_r = fig.add_axes([0.725, 0.130, 0.228, 0.064])
    ax_r.set_xlim(-8, 108)
    ax_r.set_ylim(-0.6, 1.6)
    risk_x = [0, 25, 50, 75, 100]
    risk_hi = ["43", "16", "7", "3", "1"]
    risk_lo = ["111", "27", "9", "4", "3"]

    for rx_v, rh, rl in zip(risk_x, risk_hi, risk_lo):
        ax_r.text(rx_v, 1.0, rh, fontsize=10.0, ha="center", va="center", color="#111111")
        ax_r.text(rx_v, 0.0, rl, fontsize=10.0, ha="center", va="center", color="#111111")

    # Thick colored bar indicators just left of the risk table spine
    ax_r.plot([-26, -13], [1.0, 1.0], color=pal["c_km_hi"], linewidth=4.2,
              solid_capstyle="butt", clip_on=False)
    ax_r.plot([-26, -13], [0.0, 0.0], color=pal["c_km_lo"], linewidth=4.2,
              solid_capstyle="butt", clip_on=False)

    ax_r.set_xticks(risk_x)
    ax_r.set_xticklabels([str(v) for v in risk_x], fontsize=10.2, color="#111111")
    ax_r.tick_params(axis="x", length=0, pad=6)
    ax_r.set_yticks([0.0, 1.0])
    ax_r.set_yticklabels(["", ""])
    ax_r.tick_params(axis="y", length=3.5, width=0.9)
    ax_r.set_xlabel("时间 (月)", fontsize=12.0, labelpad=6, color="#111111")
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    ax_r.spines["left"].set_linewidth(0.9)
    ax_r.spines["bottom"].set_linewidth(0.9)
    ax_r.spines["left"].set_bounds(-0.6, 1.6)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
