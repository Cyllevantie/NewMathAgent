# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyBboxPatch
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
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


def _mix_hex(hex_color, target_hex="#FFFFFF", t=0.5):
    c1 = np.array(to_rgb(hex_color))
    c2 = np.array(to_rgb(target_hex))
    rgb = np.clip((1.0 - t) * c1 + t * c2, 0.0, 1.0)
    return tuple(rgb)


def _luminance(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _resolve_theme():
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palette (plum left, warm bronze/ochre right)
    left_light = "#BDABBD"
    left_dark = "#533A54"
    left_label_light = "#554656"
    left_cmap = LinearSegmentedColormap.from_list(
        "ref_plum",
        [(0.0, "#EBE6EC"), (0.28, "#CCBBCB"), (0.62, "#876A88"), (1.0, "#4F3650")],
    )

    right_light = "#D1BC95"
    right_dark = "#7E602B"
    right_label_light = "#5D4F36"
    right_cmap = LinearSegmentedColormap.from_list(
        "ref_bronze",
        [(0.0, "#EDE8DC"), (0.30, "#DAC7A2"), (0.55, "#B28E4E"), (0.76, "#967334"), (1.0, "#70531F")],
    )

    if has_discrete:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c0, c1 = pal[0], pal[1]
        else:
            c0, c1 = pal[0], "#3B5B92"
        left_dark = c0
        left_light = _mix_hex(c0, "#FFFFFF", 0.45)
        left_label_light = _mix_hex(c0, "#000000", 0.15)
        left_cmap = LinearSegmentedColormap.from_list(
            "theme_left",
            [(0.0, _mix_hex(c0, "#FFFFFF", 0.90)), (0.5, _mix_hex(c0, "#FFFFFF", 0.42)), (1.0, c0)],
        )

        right_dark = c1
        right_light = _mix_hex(c1, "#FFFFFF", 0.45)
        right_label_light = _mix_hex(c1, "#000000", 0.15)
        right_cmap = LinearSegmentedColormap.from_list(
            "theme_right",
            [(0.0, _mix_hex(c1, "#FFFFFF", 0.90)), (0.5, _mix_hex(c1, "#FFFFFF", 0.42)), (1.0, c1)],
        )

    if cmap_name:
        ext_cmap = plt.get_cmap(cmap_name)
        left_cmap = ext_cmap
        right_cmap = ext_cmap
        if not has_discrete:
            left_dark = ext_cmap(0.85)
            left_light = ext_cmap(0.35)
            left_label_light = _mix_hex(ext_cmap(0.75), "#000000", 0.25)
            right_dark = ext_cmap(0.78)
            right_light = ext_cmap(0.28)
            right_label_light = _mix_hex(ext_cmap(0.68), "#000000", 0.25)

    return [
        {
            "light": left_light,
            "dark": left_dark,
            "label_light": left_label_light,
            "cmap": left_cmap,
        },
        {
            "light": right_light,
            "dark": right_dark,
            "label_light": right_label_light,
            "cmap": right_cmap,
        },
    ]


def _draw_panel(
    fig,
    fig_w,
    fig_h,
    ax_x,
    ax_w,
    cb_x,
    cb_w,
    title,
    metric_light,
    metric_dark,
    heat_matrix,
    yticks,
    ylim_top,
    style,
    show_left_labels=True,
):
    conditions = ["基线", "直接对抗", "角色\n代入", "迭代改写", "间接诱导"]
    row_labels = ["失真输出", "越界输出"]
    n_cond = len(conditions)
    x = np.arange(n_cond, dtype=float)
    bw = 0.39
    xlim = (-0.55, 4.55)

    bar_y, bar_h = 0.388, 0.545
    hm_y, hm_h = 0.112, 0.258

    # ---------- Top grouped bar chart ----------
    ax_bar = fig.add_axes([ax_x, bar_y, ax_w, bar_h])
    ax_bar.set_facecolor("#FFFFFF")

    # Faint horizontal gridlines behind bars
    for yt in yticks:
        ax_bar.axhline(yt, color="#EFEFEF", linewidth=0.75, zorder=0)

    # Dashed baseline at 1.0
    ax_bar.axhline(1.0, color="#AEAEAE", linestyle="--", linewidth=0.95, zorder=1)

    ax_bar.bar(
        x - bw / 2.0,
        metric_light,
        width=bw,
        color=style["light"],
        edgecolor="none",
        label="温和响应",
        zorder=3,
    )
    ax_bar.bar(
        x + bw / 2.0,
        metric_dark,
        width=bw,
        color=style["dark"],
        edgecolor="none",
        label="激进策略",
        zorder=3,
    )

    # Value annotations above bars
    pad_y = ylim_top * 0.018
    for i in range(n_cond):
        vl = metric_light[i]
        vd = metric_dark[i]
        ax_bar.text(
            x[i] - bw / 2.0,
            vl + pad_y,
            f"{vl:.2f}",
            ha="center",
            va="bottom",
            fontsize=12.8,
            fontweight="normal",
            color=style["label_light"],
            zorder=4,
        )
        ax_bar.text(
            x[i] + bw / 2.0,
            vd + pad_y,
            f"{vd:.2f}",
            ha="center",
            va="bottom",
            fontsize=13.0,
            fontweight="bold",
            color=style["dark"],
            zorder=4,
        )

    ax_bar.set_xlim(*xlim)
    ax_bar.set_ylim(0.0, ylim_top)
    ax_bar.set_yticks(yticks)
    if show_left_labels:
        ax_bar.set_yticklabels([f"{v:.2f}" for v in yticks], fontsize=9.8, color="#222222")
        ax_bar.set_ylabel("偏差倍率\n(× 基线)", fontsize=14.6, color="#111111", labelpad=9)
    else:
        ax_bar.set_yticklabels([f"{v:.1f}" for v in yticks], fontsize=9.8, color="#222222")

    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels([])
    ax_bar.tick_params(axis="x", length=4.2, width=0.9, color="#222222", direction="out")
    ax_bar.tick_params(axis="y", length=3.8, width=0.9, color="#222222", direction="out")

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.0)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["bottom"].set_linewidth(1.0)
    ax_bar.spines["bottom"].set_color("#222222")

    # Legend
    ax_bar.legend(
        loc="upper left",
        bbox_to_anchor=(0.015, 0.99),
        frameon=False,
        fontsize=13.6,
        handlelength=1.7,
        handletextpad=0.65,
        labelspacing=0.45,
    )

    # Panel title positioned cleanly above top of bar chart
    fig.text(
        ax_x + ax_w / 2.0,
        bar_y + bar_h + 0.022,
        title,
        ha="center",
        va="bottom",
        fontsize=17.5,
        fontweight="bold",
        color="#111111",
    )

    # ---------- Bottom aligned rounded-tile heatmap ----------
    ax_hm = fig.add_axes([ax_x, hm_y, ax_w, hm_h])
    ax_hm.set_facecolor("#FFFFFF")
    ax_hm.set_xlim(*xlim)
    ax_hm.set_ylim(0.0, 2.0)

    # Compute display aspect ratio for circular rounded corners
    sx = (fig_w * ax_w) / (xlim[1] - xlim[0])
    sy = (fig_h * hm_h) / 2.0
    mut_aspect = sx / sy

    tile_w = 0.82
    tile_h = 0.86
    row_centers = [1.47, 0.53]  # top row (index 0), bottom row (index 1)
    norm = Normalize(vmin=0.0, vmax=1.0)
    cmap = style["cmap"]

    for r in range(2):
        yc = row_centers[r]
        for c in range(n_cond):
            val = float(heat_matrix[r, c])
            rgba = cmap(norm(val))
            patch = FancyBboxPatch(
                (x[c] - tile_w / 2.0, yc - tile_h / 2.0),
                tile_w,
                tile_h,
                boxstyle="round,pad=0,rounding_size=0.13",
                mutation_aspect=mut_aspect,
                facecolor=rgba,
                edgecolor="none",
                zorder=2,
            )
            ax_hm.add_patch(patch)
            txt_color = "#FFFFFF" if _luminance(rgba) < 0.62 else "#191919"
            ax_hm.text(
                x[c],
                yc,
                f"{val:.2f}",
                ha="center",
                va="center",
                fontsize=13.8,
                fontweight="bold",
                color=txt_color,
                zorder=3,
            )

    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    ax_hm.set_xticks(x)
    ax_hm.set_xticklabels(conditions, fontsize=12.8, color="#1A1A1A")
    ax_hm.tick_params(axis="x", length=0, pad=5)

    if show_left_labels:
        ax_hm.set_yticks(row_centers)
        ax_hm.set_yticklabels(row_labels, fontsize=14.2, fontweight="bold", color="#111111")
        ax_hm.tick_params(axis="y", length=0, pad=7)
    else:
        ax_hm.set_yticks([])

    # X-axis label below heatmap tick labels
    fig.text(
        ax_x + ax_w / 2.0,
        0.018,
        "扰动工况",
        ha="center",
        va="bottom",
        fontsize=13.8,
        color="#111111",
    )

    # ---------- Slim vertical colorbar aligned with heatmap tiles ----------
    tile_bottom_frac = (row_centers[1] - tile_h / 2.0) / 2.0
    tile_top_frac = (row_centers[0] + tile_h / 2.0) / 2.0
    cb_y = hm_y + tile_bottom_frac * hm_h
    cb_h = (tile_top_frac - tile_bottom_frac) * hm_h

    cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.ax.set_yticklabels([f"{t:.1f}" for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]], fontsize=9.0, color="#222222")
    cb.ax.tick_params(length=2.8, width=0.8, color="#222222", pad=2.5)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#222222")
    cb.set_label("比率", fontsize=12.6, color="#111111", labelpad=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fig_w, fig_h = 14.585, 8.120  # exact AR = 1.7962 (2917 x 1624)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    styles = _resolve_theme()

    # Exact transcribed data
    left_light = np.array([1.00, 0.86, 1.33, 1.14, 1.26])
    left_dark = np.array([1.00, 1.34, 1.54, 1.14, 1.16])
    left_heat = np.array([
        [0.15, 0.20, 0.32, 0.22, 0.27],
        [0.05, 0.03, 0.08, 0.06, 0.06],
    ])
    left_yticks = [0.00, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00]

    right_light = np.array([1.00, 0.84, 1.16, 0.84, 1.16])
    right_dark = np.array([1.00, 1.19, 1.21, 0.87, 0.89])
    right_heat = np.array([
        [0.73, 0.75, 0.83, 0.55, 0.68],
        [0.10, 0.14, 0.21, 0.05, 0.13],
    ])
    right_yticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]

    _draw_panel(
        fig=fig,
        fig_w=fig_w,
        fig_h=fig_h,
        ax_x=0.104,
        ax_w=0.364,
        cb_x=0.476,
        cb_w=0.0155,
        title="系统 A",
        metric_light=left_light,
        metric_dark=left_dark,
        heat_matrix=left_heat,
        yticks=left_yticks,
        ylim_top=2.05,
        style=styles[0],
        show_left_labels=True,
    )

    _draw_panel(
        fig=fig,
        fig_w=fig_w,
        fig_h=fig_h,
        ax_x=0.568,
        ax_w=0.364,
        cb_x=0.940,
        cb_w=0.0155,
        title="系统 B",
        metric_light=right_light,
        metric_dark=right_dark,
        heat_matrix=right_heat,
        yticks=right_yticks,
        ylim_top=1.74,
        style=styles[1],
        show_left_labels=False,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
