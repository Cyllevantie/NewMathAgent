import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _plot_case_marker(ax, x, y, case_idx, edge_color, size=9.2, lw=1.45,
                      face_color="#FFFFFF", zorder=6, transform=None, clip_on=True):
    """Draw one of the 6 exact hollow/crosshair custom case markers."""
    kw = dict(linestyle="none", zorder=zorder, clip_on=clip_on)
    if transform is not None:
        kw["transform"] = transform

    if case_idx == 1:
        # Square with internal cross (windowpane)
        ax.plot(x, y, marker="s", markersize=size, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
        ax.plot(x, y, marker="+", markersize=size * 0.96, markerfacecolor="none",
                markeredgecolor=edge_color, markeredgewidth=lw * 0.85,
                zorder=zorder + 0.1, linestyle="none", clip_on=clip_on,
                **({"transform": transform} if transform is not None else {}))
    elif case_idx == 2:
        # Hollow square
        ax.plot(x, y, marker="s", markersize=size, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
    elif case_idx == 3:
        # Hollow diamond
        ax.plot(x, y, marker="D", markersize=size * 0.92, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
    elif case_idx == 4:
        # Hollow downward triangle
        ax.plot(x, y, marker="v", markersize=size * 1.05, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
    elif case_idx == 5:
        # Hollow upward triangle
        ax.plot(x, y, marker="^", markersize=size * 1.05, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
    elif case_idx == 6:
        # Circle with internal cross (crosshair)
        ax.plot(x, y, marker="o", markersize=size * 1.04, markerfacecolor=face_color,
                markeredgecolor=edge_color, markeredgewidth=lw, **kw)
        ax.plot(x, y, marker="+", markersize=size * 0.96, markerfacecolor="none",
                markeredgecolor=edge_color, markeredgewidth=lw * 0.85,
                zorder=zorder + 0.1, linestyle="none", clip_on=clip_on,
                **({"transform": transform} if transform is not None else {}))


def _draw_panel(ax, con_y, naive_y, aso_y, y_max, y_ticks,
                con_x_jit, naive_x_jit, aso_x_jit,
                box_color, edge_color, median_color, ink_color,
                sig_left, sig_right, sig_top, case_marker_edge,
                show_outliers=True, whisker_max_override=None,
                ylabel_x=-0.20):
    # X-axis limits and clean Cell-style spines
    ax.set_xlim(-0.52, 2.52)
    y_top_lim = y_max * 1.245
    ax.set_ylim(0, y_top_lim)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(ink_color)
    ax.spines["left"].set_linewidth(1.9)
    ax.spines["left"].set_bounds(0, y_max)
    ax.spines["bottom"].set_color(ink_color)
    ax.spines["bottom"].set_linewidth(1.9)
    ax.spines["bottom"].set_bounds(-0.52, 2.52)

    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=11.5, color=ink_color)
    ax.tick_params(axis="y", which="major", length=5.0, width=1.6, color=ink_color, pad=5)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["基准", "未干预", "调控组"], fontsize=12.0, color=ink_color)
    ax.tick_params(axis="x", which="major", length=0, pad=6)

    ax.set_ylabel("特征响应幅值 (A.U.)", fontsize=13.5, color=ink_color, labelpad=8)
    # Center y-label specifically on [0, y_max] instead of [0, y_top_lim]
    y_label_pos = 0.5 * y_max / y_top_lim
    ax.yaxis.set_label_coords(ylabel_x, y_label_pos)

    # Boxplot geometry (exact quartile computation from plotted data)
    box_w = 0.56
    for xpos, vals, draw_box in [(1.0, naive_y, True), (2.0, aso_y, True)]:
        arr = np.asarray(vals, dtype=float)
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        iqr = q3 - q1
        if whisker_max_override is not None and xpos == 1.0:
            whi_hi = whisker_max_override
        else:
            hi_cands = arr[arr <= q3 + 1.5 * iqr]
            whi_hi = float(hi_cands.max()) if hi_cands.size else float(q3)
        lo_cands = arr[arr >= q1 - 1.5 * iqr]
        whi_lo = float(lo_cands.min()) if lo_cands.size else float(q1)

        if draw_box:
            # Whiskers (no horizontal caps, authentic Cell style)
            ax.plot([xpos, xpos], [whi_lo, q1], color=edge_color, lw=1.7, zorder=2)
            ax.plot([xpos, xpos], [q3, whi_hi], color=edge_color, lw=1.7, zorder=2)
            # Filled box
            rect = Rectangle(
                (xpos - box_w / 2.0, q1),
                box_w,
                q3 - q1,
                facecolor=box_color,
                edgecolor=edge_color,
                linewidth=1.8,
                zorder=3,
            )
            ax.add_patch(rect)
            # Thick horizontal median bar
            ax.plot([xpos - box_w / 2.0, xpos + box_w / 2.0], [med, med],
                    color=median_color, lw=3.0, solid_capstyle="butt", zorder=4)

    # Baseline group (Con / 基准): flat near 0, subtle tiny box line + scatter circles
    con_arr = np.asarray(con_y, dtype=float)
    q1c, medc, q3c = np.percentile(con_arr, [25, 50, 75])
    ax.plot([-box_w / 2.0, box_w / 2.0], [medc, medc], color=median_color, lw=2.2, zorder=3)
    ax.scatter(
        np.zeros_like(con_arr) + con_x_jit,
        con_arr,
        s=52,
        facecolor="#FFFFFF",
        edgecolor=edge_color,
        linewidths=1.35,
        zorder=5,
        clip_on=False,
    )

    # Naive group (未干预): white circles with gray outline
    naive_arr = np.asarray(naive_y, dtype=float)
    ax.scatter(
        np.ones_like(naive_arr) + naive_x_jit,
        naive_arr,
        s=56,
        facecolor="#FFFFFF",
        edgecolor=edge_color,
        linewidths=1.35,
        zorder=5,
        clip_on=False,
    )

    # ASO group (调控组): 6 custom markers matching legend #1–#6
    for idx, (xj, yv) in enumerate(zip(aso_x_jit, aso_y), start=1):
        _plot_case_marker(
            ax,
            2.0 + xj,
            yv,
            case_idx=idx,
            edge_color=case_marker_edge,
            size=9.1,
            lw=1.45,
            face_color="#FFFFFF",
            zorder=6,
            clip_on=False,
        )

    # Under-axis grouping bracket for 未干预 & 调控组 -> 异常工况
    trans = ax.get_xaxis_transform()
    ax.plot([0.62, 2.38], [-0.118, -0.118], color=ink_color, lw=1.8,
            transform=trans, clip_on=False, solid_capstyle="butt")
    ax.text(1.5, -0.145, "异常工况", ha="center", va="top",
            fontsize=12.5, color=ink_color, transform=trans, clip_on=False)

    # Significance brackets above y_max (flat horizontal bars, no vertical ticks)
    y_br_lo = y_max * 1.072
    y_br_hi = y_max * 1.186
    ax.plot([0.0, 0.94], [y_br_lo, y_br_lo], color=ink_color, lw=1.9,
            solid_capstyle="butt", clip_on=False)
    ax.plot([1.06, 2.0], [y_br_lo, y_br_lo], color=ink_color, lw=1.9,
            solid_capstyle="butt", clip_on=False)
    ax.plot([0.0, 2.0], [y_br_hi, y_br_hi], color=ink_color, lw=1.9,
            solid_capstyle="butt", clip_on=False)

    # Labels above brackets (adjust baseline slightly for 'ns' vs asterisks)
    def _sig_text(x_pos, y_bar, label):
        if label == "ns":
            ax.text(x_pos, y_bar + y_max * 0.018, label, ha="center", va="bottom",
                    fontsize=12.5, color=ink_color, clip_on=False)
        else:
            ax.text(x_pos, y_bar - y_max * 0.008, label, ha="center", va="bottom",
                    fontsize=15.0, fontweight="bold", color=ink_color, clip_on=False)

    _sig_text(0.47, y_br_lo, sig_left)
    _sig_text(1.53, y_br_lo, sig_right)
    _sig_text(1.00, y_br_hi, sig_top)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hook
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_palette:
        pal = get_palette("auto")
        color_a = pal[0]
        color_b = pal[1] if len(pal) > 1 else "#3C5488"
        edge_gray = pal[2] if len(pal) > 2 else "#2F4858"
        median_gray = pal[3] if len(pal) > 3 else "#1B2A41"
        case_edge = edge_gray
        legend_bg = "#F2F4F8"
        legend_border = pal[0]
        ink_color = "#1F242B"
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        color_a = cm(0.28)
        color_b = cm(0.72)
        edge_gray = cm(0.12)
        median_gray = cm(0.05)
        case_edge = edge_gray
        legend_bg = "#F2F4F8"
        legend_border = cm(0.45)
        ink_color = "#1F242B"
    else:
        # Exact reference palette from swatches
        color_a = "#D9AF77"       # warm sand/amber
        color_b = "#9FA49E"       # muted sage gray-green
        edge_gray = "#73716F"     # box/whisker/marker outline
        median_gray = "#6A6866"   # slightly darker thick median bar
        case_edge = "#73716F"
        legend_bg = "#F7F7F7"
        legend_border = "#A8A8A8"
        ink_color = "#232222"

    # Match reference aspect ratio 1199 x 979 = 1.225
    fig = plt.figure(figsize=(7.35, 6.0), facecolor="#FFFFFF")

    # Panel letter E (top-left)
    fig.text(0.048, 0.946, "E", fontsize=24, fontweight="bold",
             color=ink_color, ha="left", va="top")

    # Axes geometry: exact balanced dual layout with room for banners & bottom legend
    ax1 = fig.add_axes([0.160, 0.348, 0.285, 0.502])
    ax2 = fig.add_axes([0.635, 0.348, 0.285, 0.502])

    # Top colored banner strips aligned cleanly above each panel
    banner_y = 0.878
    banner_h = 0.062
    for ax_ref, b_col, b_title in [
        (ax1, color_a, "主干通道"),
        (ax2, color_b, "控制终端"),
    ]:
        pos = ax_ref.get_position()
        bx = pos.x0 - 0.008
        bw = pos.width + 0.016
        banner_patch = Rectangle(
            (bx, banner_y), bw, banner_h,
            facecolor=b_col, edgecolor="none",
            transform=fig.transFigure, zorder=2
        )
        fig.patches.append(banner_patch)
        if isinstance(b_col, str):
            txt_col = "#FFFFFF" if _luminance(b_col) < 0.42 else ink_color
        else:
            lum = 0.2126 * b_col[0] + 0.7152 * b_col[1] + 0.0722 * b_col[2]
            txt_col = "#FFFFFF" if lum < 0.42 else ink_color
        fig.text(bx + bw / 2.0, banner_y + banner_h / 2.0, b_title,
                 ha="center", va="center", fontsize=14.0,
                 color=txt_col, fontweight="medium")

    # --- Panel 1 Data: 主干通道 (0..90) ---
    con_a = np.array([0.3, 0.4, 0.6, 0.7, 0.9, 1.1, 1.4, 1.6, 1.9, 2.5, 3.0, 4.4])
    con_a_x = np.array([-0.24, 0.14, 0.26, -0.04, 0.06, -0.18, -0.21, -0.08, 0.21, -0.12, 0.12, 0.10])

    # 21 points giving Q1≈10.2, med≈18.0, Q3≈43.0, whiskers 0.8..58.0
    naive_a = np.array([
        0.8, 4.8, 8.8, 9.6, 10.0, 10.4, 11.2, 12.6, 15.0, 17.4,
        18.2, 19.6, 33.2, 38.0, 40.4, 43.0, 44.2, 48.0, 51.4, 55.2, 58.0
    ])
    naive_a_x = np.array([
        0.04, -0.10, -0.02, 0.19, 0.26, 0.08, -0.24, -0.20, -0.17, 0.09,
        -0.25, -0.07, 0.08, -0.05, 0.06, -0.18, -0.23, 0.10, -0.22, -0.08, 0.18
    ])

    # 6 custom cases (#1..#6) giving Q1≈20.4, med≈28.8, Q3≈45.4
    aso_a = np.array([36.0, 15.5, 48.5, 49.2, 21.5, 20.0])
    aso_a_x = np.array([-0.10, 0.22, 0.11, -0.14, -0.22, 0.17])

    _draw_panel(
        ax1, con_a, naive_a, aso_a,
        y_max=90.0, y_ticks=[0, 30, 60, 90],
        con_x_jit=con_a_x, naive_x_jit=naive_a_x, aso_x_jit=aso_a_x,
        box_color=color_a, edge_color=edge_gray, median_color=median_gray,
        ink_color=ink_color, sig_left="***", sig_right="ns", sig_top="***",
        case_marker_edge=case_edge, ylabel_x=-0.195,
    )

    # --- Panel 2 Data: 控制终端 (0..2400) ---
    con_b = np.array([4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 22])
    con_b_x = np.array([-0.24, -0.14, -0.06, 0.04, 0.14, 0.24, -0.19, -0.09, 0.01, 0.11, 0.21, 0.08])

    # 24 points giving Q1≈45, med≈195, Q3≈625, whisker top≈1110, 2 outliers at 1840 & 1995
    naive_b = np.array([
        12, 18, 22, 28, 34, 42, 52, 68, 92, 118,
        142, 175, 215, 385, 415, 445, 468, 610, 632, 650,
        765, 785, 1110, 1840, 1995
    ])
    naive_b_x = np.array([
        -0.18, 0.08, 0.24, -0.08, 0.02, -0.22, 0.14, -0.14, 0.20, 0.06,
        -0.02, 0.10, -0.10, 0.22, -0.16, 0.00, 0.15, 0.24, -0.05, -0.21,
        0.10, -0.12, 0.04, -0.15, 0.13
    ])

    # 6 custom cases (#1..#6) giving Q1≈518, med≈933, Q3≈1156
    aso_b = np.array([22, 875, 1370, 995, 400, 1210])
    aso_b_x = np.array([-0.04, -0.16, 0.16, 0.12, 0.15, -0.14])

    _draw_panel(
        ax2, con_b, naive_b, aso_b,
        y_max=2400.0, y_ticks=[0, 800, 1600, 2400],
        con_x_jit=con_b_x, naive_x_jit=naive_b_x, aso_x_jit=aso_b_x,
        box_color=color_b, edge_color=edge_gray, median_color=median_gray,
        ink_color=ink_color, sig_left="****", sig_right="ns", sig_top="****",
        case_marker_edge=case_edge, whisker_max_override=1110.0,
        ylabel_x=-0.275,
    )

    # --- Bottom Dashed Legend Box ---
    leg_ax = fig.add_axes([0.045, 0.040, 0.775, 0.165])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")

    bg_patch = Rectangle(
        (0.008, 0.03), 0.984, 0.94,
        facecolor=legend_bg,
        edgecolor=legend_border,
        linewidth=1.35,
        linestyle=(0, (2.2, 2.2)),
        zorder=0,
    )
    leg_ax.add_patch(bg_patch)

    # Header "调控样本" with crisp underline
    hdr_x = 0.032
    hdr_y = 0.765
    leg_ax.text(hdr_x, hdr_y, "调控样本", fontsize=13.2, color=ink_color,
                ha="left", va="center", zorder=2)
    leg_ax.plot([hdr_x, hdr_x + 0.128], [hdr_y - 0.115, hdr_y - 0.115],
                color=ink_color, lw=1.3, solid_capstyle="butt", zorder=2)

    # 3 columns x 2 rows matching reference layout exactly
    items = [
        (1, 0.044, 0.48, "#1 (17天)"),
        (2, 0.044, 0.21, "#2 (27天)"),
        (3, 0.352, 0.48, "#3 (92天)"),
        (4, 0.352, 0.21, "#4 (292天)"),
        (5, 0.678, 0.48, "#5 (294天)"),
        (6, 0.678, 0.21, "#6 (455天)"),
    ]
    for c_idx, mx, my, label_txt in items:
        _plot_case_marker(
            leg_ax, mx, my, case_idx=c_idx,
            edge_color=case_edge, size=9.2, lw=1.45,
            face_color="#FFFFFF", zorder=3,
        )
        leg_ax.text(mx + 0.026, my - 0.006, label_txt,
                    fontsize=12.6, color=ink_color,
                    ha="left", va="center", zorder=3)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
