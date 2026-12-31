# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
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


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#2B6CB0", "#E04B35"]
        c_ref = pal[1] if len(pal) > 1 else "#5B7FA6"
        c_alt = pal[0]
        c_band = pal[1] if len(pal) > 1 else "#5B7FA6"
        c_edge = pal[1] if len(pal) > 1 else "#3B5978"
        c_label_ref = pal[1] if len(pal) > 1 else "#5B7FA6"
        c_label_alt = pal[0]
        return c_ref, c_alt, c_band, c_edge, c_label_ref, c_label_alt, 0.42
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_ref = matplotlib.colors.to_hex(cmap(0.28))
        c_alt = matplotlib.colors.to_hex(cmap(0.78))
        c_band = matplotlib.colors.to_hex(cmap(0.25))
        c_edge = matplotlib.colors.to_hex(cmap(0.18))
        return c_ref, c_alt, c_band, c_edge, c_ref, c_alt, 0.40
    # Default exact reference palette (from swatches)
    return "#989695", "#E04B35", "#C3C0BF", "#727272", "#989695", "#E04B35", 0.58


def _build_series():
    """Generate realistic dual-curve profiles matching the structural topology."""
    rng = np.random.default_rng(641)

    # Control points for reference series (gray curve: positions 704..974)
    ref_ctrl_x = np.array([
        704, 707, 710, 713, 716, 719, 722, 725, 728, 731,
        734, 737, 740, 743, 746, 749, 752, 755, 758, 761,
        764, 767, 770, 773, 776, 779, 782, 785, 788, 791,
        794, 797, 800, 803, 806, 809, 812, 815, 818, 821,
        824, 827, 830, 833, 836, 839, 842, 845, 848, 851,
        854, 857, 860, 863, 866, 869, 872, 875, 878, 881,
        884, 887, 890, 893, 896, 899, 902, 905, 908, 911,
        914, 917, 920, 923, 926, 929, 932, 935, 938, 941,
        944, 947, 950, 953, 956, 959, 962, 965, 968, 971, 974,
    ], dtype=float)
    ref_ctrl_y = np.array([
        5.15, 3.60, 4.10, 3.25, 2.35, 2.95, 3.15, 3.00, 3.55, 5.75,
        5.10, 5.55, 7.20, 5.95, 5.15, 3.45, 1.95, 1.75, 2.55, 4.85,
        5.35, 5.58, 5.65, 5.45, 5.20, 7.35, 6.85, 3.55, 2.95, 2.05,
        2.30, 3.85, 4.22, 4.30, 4.32, 4.05, 4.48, 6.35, 8.20, 6.65,
        8.65, 8.40, 5.95, 5.88, 5.96, 5.85, 8.05, 6.60, 7.15, 7.25,
        5.45, 2.75, 1.95, 2.05, 2.10, 2.25, 3.35, 2.05, 1.95, 2.48,
        3.35, 5.65, 6.05, 6.90, 6.85, 5.75, 9.05, 8.65, 7.40, 5.50,
        3.05, 2.78, 2.95, 3.25, 6.90, 4.78, 4.88, 4.55, 4.92, 6.08,
        6.35, 6.50, 6.65, 3.10, 2.25, 4.40, 4.95, 4.60, 5.28, 5.72, 5.68,
    ], dtype=float)

    x_ref = np.arange(704.0, 974.5, 1.0)
    interp_ref = PchipInterpolator(ref_ctrl_x, ref_ctrl_y)
    y_ref = interp_ref(x_ref) + rng.normal(0, 0.24, size=x_ref.size)

    # Add signature sharp excursions seen in reference
    spike_map = {
        818: 9.7, 821: 6.1, 824: 9.1, 827: 9.2, 842: 8.3,
        741: 7.7, 781: 8.2, 790: 1.5, 862: 1.4, 875: 1.5,
        901: 9.5, 902: 9.8, 903: 9.0, 926: 7.8, 953: 1.45,
        954: 2.05, 956: 3.85,
    }
    for k, v in spike_map.items():
        idx = int(k - x_ref[0])
        if 0 <= idx < y_ref.size:
            y_ref[idx] = v

    # Smooth base width for gray uncertainty envelope (wider near sharp valleys)
    dy_dx = np.abs(np.gradient(y_ref))
    y_ref_err = np.clip(0.35 + 0.28 * dy_dx + rng.uniform(0.05, 0.35, size=x_ref.size), 0.22, 1.65)
    # Emphasize wide envelopes around specific regions matching reference
    band_boost = (
        0.55 * np.exp(-0.5 * ((x_ref - 730.0) / 3.0) ** 2)
        + 0.70 * np.exp(-0.5 * ((x_ref - 743.0) / 3.2) ** 2)
        + 0.85 * np.exp(-0.5 * ((x_ref - 754.0) / 4.2) ** 2)
        + 0.65 * np.exp(-0.5 * ((x_ref - 781.0) / 3.0) ** 2)
        + 0.75 * np.exp(-0.5 * ((x_ref - 822.0) / 5.5) ** 2)
        + 0.55 * np.exp(-0.5 * ((x_ref - 842.0) / 3.0) ** 2)
        + 1.55 * np.exp(-0.5 * ((x_ref - 902.5) / 3.6) ** 2)
        + 0.45 * np.exp(-0.5 * ((x_ref - 926.0) / 2.2) ** 2)
    )
    y_ref_err_lo = y_ref_err + band_boost * 0.85
    y_ref_err_hi = y_ref_err + band_boost * 0.75
    y_ref_upper = np.clip(y_ref - y_ref_err_lo, 0.35, 10.6)
    y_ref_lower = np.clip(y_ref + y_ref_err_hi, 0.55, 10.95)

    # Secondary curve (red markers + error bars): two contiguous segments with gap [789, 814]
    alt_seg1_x = np.array([
        704, 707, 710, 713, 716, 719, 722, 725, 728, 731,
        734, 737, 740, 743, 746, 749, 752, 755, 758, 761,
        764, 767, 770, 773, 776, 779, 782, 785, 788,
    ], dtype=float)
    alt_seg1_y = np.array([
        4.22, 4.08, 4.24, 2.95, 1.88, 1.98, 2.38, 3.92, 4.28, 3.55,
        3.78, 4.38, 5.85, 6.28, 2.02, 2.22, 2.86, 2.96, 2.55, 2.60,
        3.18, 4.30, 4.90, 5.88, 6.18, 5.34, 5.32, 5.45, 5.22,
    ], dtype=float)

    alt_seg2_x = np.array([
        815, 818, 821, 824, 827, 830, 833, 836, 839, 842,
        845, 848, 851, 854, 857, 860, 863, 869, 872, 875,
        878, 881, 884, 887, 890, 893, 896, 899, 902, 905,
        908, 911, 914, 917, 920, 923, 926, 929, 932, 935,
        938, 941, 947, 950, 953, 956, 959, 962, 965, 968,
        971, 974,
    ], dtype=float)
    alt_seg2_y = np.array([
        7.32, 7.12, 7.75, 7.78, 7.20, 6.72, 7.00, 7.28, 6.88, 7.12,
        6.42, 6.60, 6.15, 6.02, 5.68, 2.68, 1.52, 1.05, 2.52, 2.60,
        2.65, 4.48, 4.72, 5.32, 6.42, 5.86, 5.82, 7.30, 6.95, 6.58,
        4.88, 4.44, 3.74, 3.75, 2.86, 5.72, 6.08, 3.78, 3.72, 3.62,
        3.58, 4.36, 6.02, 8.48, 7.05, 4.16, 4.56, 6.26, 6.88, 6.96,
        5.08, 5.04,
    ], dtype=float)

    def _expand_alt(ctrl_x, ctrl_y, start_x, end_x, extra_pts=None):
        xs = np.arange(start_x, end_x + 0.1, 1.0)
        ys = PchipInterpolator(ctrl_x, ctrl_y)(xs) + rng.normal(0, 0.36, size=xs.size)
        if extra_pts:
            for k, v in extra_pts.items():
                idx = int(k - start_x)
                if 0 <= idx < ys.size:
                    ys[idx] = v
        # Keep realistic spread around peaks/valleys
        errs = np.clip(0.28 + 0.42 * np.abs(rng.normal(0.65, 0.55, size=xs.size)), 0.18, 1.65)
        return xs, np.clip(ys, 0.55, 9.6), errs

    x1, y1, e1 = _expand_alt(
        alt_seg1_x, alt_seg1_y, 705.0, 787.0,
        extra_pts={717: 1.55, 722: 2.05, 743: 6.92, 747: 1.65, 777: 6.45, 786: 4.52},
    )
    x2, y2, e2 = _expand_alt(
        alt_seg2_x, alt_seg2_y, 816.0, 974.0,
        extra_pts={821: 8.32, 859: 2.65, 862: 1.50, 870: 1.08, 882: 5.12,
                   899: 8.45, 920: 2.55, 925: 6.08, 949: 9.25, 950: 8.15,
                   951: 8.35, 965: 7.55, 966: 6.65},
    )
    # Remove the tiny gap at 865..867 just like original
    keep_m = ~((x2 >= 864.5) & (x2 <= 867.5))
    x2, y2, e2 = x2[keep_m], y2[keep_m], e2[keep_m]
    # Remove tiny gap at 943..945 just like original
    keep_m2 = ~((x2 >= 942.5) & (x2 <= 945.5))
    x2, y2, e2 = x2[keep_m2], y2[keep_m2], e2[keep_m2]

    # Larger error bars in high-variance pockets matching original visual weight
    hi_var_mask1 = ((x1 >= 714) & (x1 <= 723)) | ((x1 >= 746) & (x1 <= 760))
    e1 = np.where(hi_var_mask1, e1 * 1.45, e1 * 0.85)
    hi_var_mask2 = (
        ((x2 >= 818) & (x2 <= 854))
        | ((x2 >= 888) & (x2 <= 901))
        | ((x2 >= 918) & (x2 <= 926))
        | ((x2 >= 948) & (x2 <= 969))
    )
    e2 = np.where(hi_var_mask2, e2 * 1.25, e2 * 0.72)

    return x_ref, y_ref, y_ref_upper, y_ref_lower, np.concatenate([x1, x2]), np.concatenate([y1, y2]), np.concatenate([e1, e2])


def main():
    c_ref, c_alt, c_band, c_edge, c_lbl_ref, c_lbl_alt, band_alpha = _resolve_colors()
    ink = "#211F20"

    # Match reference aspect ratio 2334 / 1273 = 1.8335
    fig = plt.figure(figsize=(11.0, 6.0), facecolor="#FFFFFF")

    # Invisible white corner anchors lock tight-bbox aspect ratio to exact 11:6
    fig.patches.extend([
        mpatches.Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none"),
        mpatches.Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none"),
    ])

    # Main data axes carefully matching reference margins
    ax = fig.add_axes([0.094, 0.165, 0.843, 0.580])
    ax.set_facecolor("#FFFFFF")

    x_ref, y_ref, y_upper, y_lower, x_alt, y_alt, e_alt = _build_series()

    # Dotted baseline at y=0 (stops slightly before 975 to leave breathing room for arrow)
    ax.plot([700, 956.0], [0, 0], linestyle=(0, (0.9, 2.0)), color=ink, linewidth=2.5, zorder=1)

    # Reference curve (gray shaded band + dashed envelopes + solid line + markers)
    ax.fill_between(x_ref, y_upper, y_lower, color=c_band, alpha=band_alpha, linewidth=0, zorder=2)
    ax.plot(x_ref, y_upper, linestyle=(0, (4.2, 2.4)), color=c_edge, linewidth=1.35, alpha=0.92, zorder=3)
    ax.plot(x_ref, y_lower, linestyle=(0, (4.2, 2.4)), color=c_edge, linewidth=1.35, alpha=0.92, zorder=3)
    ax.plot(x_ref, y_ref, color=c_ref, linewidth=2.2, zorder=4)
    ax.scatter(x_ref[::1], y_ref[::1], s=48, color=c_ref, edgecolors=c_ref, linewidths=0.25, zorder=5)

    # Secondary curve (red error bars + crisp circular markers)
    ax.errorbar(
        x_alt, y_alt, yerr=e_alt,
        fmt="o", color=c_alt, ecolor=c_alt,
        markersize=8.1, markerfacecolor=c_alt, markeredgecolor=c_alt, markeredgewidth=0.25,
        elinewidth=1.25, capsize=3.2, capthick=1.1,
        zorder=6,
    )

    # Axes limits, inverted y-axis (0 at top, 10 near bottom)
    ax.set_xlim(700, 975)
    ax.set_ylim(11.1, -1.0)
    ax.set_xticks([700, 800, 900, 975])
    ax.set_yticks([0, 5, 10])
    ax.tick_params(axis="both", which="major", labelsize=16.5, colors=ink, width=3.0, length=7.0, pad=6)
    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_fontweight("bold")

    # Thick L-shaped spines only
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(ink)
    ax.spines["bottom"].set_color(ink)
    ax.spines["left"].set_linewidth(3.6)
    ax.spines["bottom"].set_linewidth(3.6)

    ax.set_xlabel("序列位置编号", fontsize=19.0, fontweight="bold", color=ink, labelpad=10)
    ax.set_ylabel(r"稳定裕度 $\Delta E_{\mathrm{open}}$ (a.u.)", fontsize=19.0, fontweight="bold", color=ink, labelpad=10)

    # Boxed legend in bottom-left matching reference
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_ref, markeredgecolor=c_ref,
               markersize=9.5, label="基准模型 A"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_alt, markeredgecolor=c_alt,
               markersize=9.5, label="对照模型 B"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.015, 0.045),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor=ink,
        fancybox=False,
        framealpha=1.0,
        borderpad=0.68,
        labelspacing=0.65,
        handletextpad=0.45,
        fontsize=14.2,
    )
    leg.get_frame().set_linewidth(3.0)
    for txt in leg.get_texts():
        txt.set_fontweight("bold")
        txt.set_color(ink)

    # Right-side double-headed vertical arrow ("较低" / "约束强度" / "较高")
    arrow_x = 977.0
    ax.annotate(
        "",
        xy=(arrow_x, 0.78),
        xytext=(arrow_x, 9.85),
        arrowprops=dict(arrowstyle="<|-|>,head_width=0.62,head_length=0.92", color=ink, lw=4.0),
        clip_on=False,
        annotation_clip=False,
    )
    ax.text(arrow_x, 0.18, "较低", ha="center", va="bottom", fontsize=13.0, fontweight="bold",
            fontstyle="italic", color=ink, clip_on=False)
    ax.text(arrow_x, 10.42, "较高", ha="center", va="top", fontsize=13.0, fontweight="bold",
            fontstyle="italic", color=ink, clip_on=False)
    ax.text(arrow_x + 6.4, 5.25, "约束强度", ha="center", va="center", rotation=-90,
            fontsize=13.5, fontweight="bold", color=ink, clip_on=False)

    # Dedicated structural segment track axes positioned cleanly above main plot
    ax_trk = fig.add_axes([0.094, 0.752, 0.843, 0.092])
    ax_trk.set_xlim(700, 975)
    ax_trk.set_ylim(0, 1)
    ax_trk.axis("off")

    # Backbone horizontal line
    y_line = 0.45
    ax_trk.plot([700.0, 978.8], [y_line, y_line], color=ink, linewidth=3.0, solid_capstyle="butt", clip_on=False)

    # 15 module blocks matching exact pixel intervals in data coordinates
    blocks = [
        (701.5, 710.5, "B1"),
        (718.7, 729.9, "B2"),
        (736.1, 744.9, "B3"),
        (752.7, 761.0, "C1"),
        (768.1, 774.9, "B4"),
        (776.3, 783.2, "B5"),
        (796.6, 808.5, "C2"),
        (812.4, 832.5, "C3"),
        (846.2, 849.5, "B6"),
        (853.8, 857.0, "B7"),
        (876.2, 882.9, "C4"),
        (887.3, 908.6, "C5"),
        (922.9, 928.6, "C6"),
        (937.7, 947.7, "C7"),
        (954.0, 975.3, "C8"),
    ]
    blk_h = 0.28
    for x0, x1, name in blocks:
        rect = mpatches.Rectangle(
            (x0, y_line - blk_h / 2), x1 - x0, blk_h,
            facecolor=ink, edgecolor=ink, linewidth=0.5, clip_on=False, zorder=3,
        )
        ax_trk.add_patch(rect)
        # Slightly nudge B4/B5 and B6/B7 labels so they never crowd each other
        cx = 0.5 * (x0 + x1)
        if name == "B4":
            cx -= 1.0
        elif name == "B5":
            cx += 1.0
        elif name == "B6":
            cx -= 0.9
        elif name == "B7":
            cx += 0.9
        ax_trk.text(cx, y_line + blk_h / 2 + 0.08, name, ha="center", va="bottom",
                    fontsize=12.0, fontweight="bold", color=ink, clip_on=False)

    # Lower functional zone annotations cleanly below track & above dotted y=0 line
    sub_labels = [
        (713.5, 0.21, "G区", "italic"),
        (740.5, 0.21, "V段", "italic"),
        (756.9, 0.21, "C段", "normal"),
        (845.0, 0.21, "H段", "italic"),
        (857.5, 0.21, "D段", "italic"),
        (869.8, 0.02, "A区", "italic"),
    ]
    for sx, sy, text, style in sub_labels:
        ax_trk.text(sx, sy, text, ha="center", va="top", fontsize=11.5,
                    fontweight="bold", fontstyle=style, color=ink, clip_on=False)

    # Top panel label & dual state headings
    fig.text(0.036, 0.818, "C", fontsize=22, fontweight="bold", color=ink, ha="left", va="center")
    fig.text(0.268, 0.910, "准静态", fontsize=27, fontweight="bold", fontstyle="italic",
             color=c_lbl_alt, ha="center", va="center")
    fig.text(0.652, 0.910, "静态", fontsize=27, fontweight="bold", fontstyle="italic",
             color=c_lbl_ref, ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
