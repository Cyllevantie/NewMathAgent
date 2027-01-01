import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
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


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _get_colors():
    # Default reference palette (exact match to d08903.jpg)
    default = {
        "ni": "#348FD1",         # bright blue (NI)
        "hp": "#EE7874",         # coral/salmon (H.p. -> 工况A)
        "sv": "#A2389E",         # magenta/purple (S.v. -> 工况B)
        "ni_im": "#2C358E",      # dark navy/indigo (NI Immune -> 基准已校准)
        "cdc1": "#297BB9",       # steel blue (类型1)
        "cdc2": "#1D9B74",       # teal green (类型2)
        "k1": "#F28B20",         # orange (亚群1)
        "k2": "#A369B8",         # violet (亚群2)
        "k3": "#225B9B",         # deep blue (亚群3)
        "k4": "#179A52",         # emerald (亚群4)
        "gate_y": "#C92D2D",     # red gate / Foxp3+ -> 指标Y+
        "gate_x": "#0F8F8D",     # teal gate / GATA3+ -> 指标X+
        "bar_fill": "#FFFFFF",
        "ribbon_1": "#4E8DBE",
        "ribbon_2": "#35A383",
        "contour_cmap": None,
        "bg_tint": "#FFFFFF",
        "panel_accent": "#111111",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_mode = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [matplotlib.colors.to_hex(cmap(v)) for v in (0.15, 0.35, 0.55, 0.75, 0.90, 0.25, 0.65, 0.85)]
        default.update({
            "ni": vals[0],
            "hp": vals[2],
            "sv": vals[3],
            "ni_im": vals[4],
            "cdc1": vals[1],
            "cdc2": vals[3],
            "k1": vals[0],
            "k2": vals[2],
            "k3": vals[4],
            "k4": vals[3],
            "gate_y": vals[4],
            "gate_x": vals[1],
            "ribbon_1": vals[1],
            "ribbon_2": vals[3],
            "contour_cmap": cmap,
            "panel_accent": vals[4],
        })
    elif pal_mode:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        default.update({
            "ni": pal[0],
            "hp": pal[1],
            "sv": pal[2],
            "ni_im": pal[3],
            "cdc1": pal[0],
            "cdc2": pal[1],
            "k1": pal[2],
            "k2": pal[3],
            "k3": pal[4],
            "k4": pal[5],
            "gate_y": pal[1],
            "gate_x": pal[0],
            "ribbon_1": pal[0],
            "ribbon_2": pal[1],
            "panel_accent": pal[3],
        })
    return default


def _draw_node_icon(ax, cx, cy, scale=1.0, color="#1A1A1A"):
    """Draw a sleek stylized hardware/unit silhouette (domain-desensitized)."""
    # Main chassis body
    body = FancyBboxPatch(
        (cx - 0.085 * scale, cy - 0.085 * scale),
        0.17 * scale,
        0.13 * scale,
        boxstyle="round,pad=0.01,rounding_size=0.03",
        facecolor=color,
        edgecolor=color,
        linewidth=0.8,
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.add_patch(body)
    # Top sensor dome
    dome = patches.Wedge(
        (cx + 0.025 * scale, cy + 0.045 * scale),
        0.048 * scale,
        0,
        180,
        facecolor=color,
        edgecolor=color,
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.add_patch(dome)
    # Small indicator lights on body
    for dx in (-0.045, -0.012, 0.021):
        dot = Circle(
            (cx + dx * scale, cy - 0.02 * scale),
            0.012 * scale,
            facecolor="#FFFFFF",
            edgecolor="none",
            transform=ax.transAxes,
            clip_on=False,
            zorder=5,
        )
        ax.add_patch(dot)
    # Antenna / signal line left
    ax.plot(
        [cx - 0.085 * scale, cx - 0.13 * scale],
        [cy + 0.01 * scale, cy + 0.075 * scale],
        color=color,
        lw=1.3,
        solid_capstyle="round",
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.add_patch(
        Circle(
            (cx - 0.13 * scale, cy + 0.078 * scale),
            0.013 * scale,
            facecolor=color,
            edgecolor="none",
            transform=ax.transAxes,
            clip_on=False,
        )
    )
    # Base feet
    for dx in (-0.055, 0.055):
        ax.add_patch(
            Rectangle(
                (cx + dx * scale - 0.018 * scale, cy - 0.115 * scale),
                0.036 * scale,
                0.025 * scale,
                facecolor=color,
                edgecolor="none",
                transform=ax.transAxes,
                clip_on=False,
            )
        )


def _draw_bracket(ax, x1, x2, y, text, h=0.0, lw=0.9, fs=7.8, color="#111111", y_text_pad=0.012):
    """Draw a clean horizontal significance bracket with optional short vertical ticks."""
    if h > 0:
        ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color=color, lw=lw, clip_on=False)
    else:
        ax.plot([x1, x2], [y, y], color=color, lw=lw, clip_on=False)
    xm = 0.5 * (x1 + x2)
    is_star = "*" in text
    ax.text(
        xm,
        y + (y_text_pad * (0.2 if is_star else 0.7)),
        text,
        ha="center",
        va="bottom",
        fontsize=fs + (1.2 if is_star else -0.6),
        fontweight="bold" if is_star else "normal",
        color=color,
        clip_on=False,
    )


def _panel_letter(fig, x, y, letter):
    fig.text(x, y, letter, fontsize=12.8, fontweight="bold", ha="left", va="top", color="#000000")


def _clean_spines(ax, left=True, bottom=True, right=False, top=False, lw=1.0):
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    ax.spines["right"].set_visible(right)
    ax.spines["top"].set_visible(top)
    for s in ("left", "bottom"):
        ax.spines[s].set_linewidth(lw)
        ax.spines[s].set_color("#111111")
    ax.tick_params(direction="out", length=3.2, width=0.9, color="#111111", pad=2.5)


def _draw_timeline_a(fig, colors):
    ax = fig.add_axes([0.025, 0.870, 0.435, 0.115])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Hardware node icon
    _draw_node_icon(ax, 0.135, 0.36, scale=0.68, color=colors["panel_accent"])
    ax.text(0.11, 0.08, "平台: 基准型", ha="center", va="center", fontsize=8.0, color="#111111")

    # Timeline horizontal bar with arrow
    y_line = 0.25
    ax.annotate(
        "",
        xy=(0.915, y_line),
        xytext=(0.245, y_line),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.25),
    )

    events = [
        (0.275, "-5", "工况A 或 工况B\n加载触发"),
        (0.455, "0", "注入 序列P\n响应单元"),
        (0.610, "1", "输入S"),
        (0.730, "2", "输入S"),
        (0.855, "3", "终端\n采集检测"),
    ]
    for x, day, label in events:
        ax.annotate(
            "",
            xy=(x, y_line + 0.02),
            xytext=(x, y_line + 0.29),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#111111", lw=1.15),
        )
        ax.text(x, y_line + 0.34, label, ha="center", va="bottom", fontsize=7.6, linespacing=1.18, color="#111111")
        ax.text(x, y_line - 0.15, day, ha="center", va="center", fontsize=8.0, color="#111111")

    ax.text(0.925, y_line - 0.15, "天", ha="left", va="center", fontsize=8.0, color="#111111")


def _draw_timeline_d(fig, colors):
    ax = fig.add_axes([0.485, 0.870, 0.495, 0.115])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _draw_node_icon(ax, 0.125, 0.36, scale=0.68, color=colors["panel_accent"])
    ax.text(0.11, 0.08, "基准型", ha="center", va="center", fontsize=8.0, color="#111111")

    y_line = 0.25
    ax.annotate(
        "",
        xy=(0.935, y_line),
        xytext=(0.240, y_line),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.25),
    )

    events = [
        (0.265, "-6", "工况A 或 工况B\n加载触发"),
        (0.350, "0", ""),
        (0.395, "1", ""),
        (0.455, "6", ""),
        (0.505, "7", ""),
        (0.595, "8", ""),
        (0.655, "15", ""),
        (0.715, "22", ""),
        (0.775, "29", ""),
        (0.875, "36", "压力响应\n指标1、指标2"),
    ]
    for x, day, label in events:
        ax.annotate(
            "",
            xy=(x, y_line + 0.02),
            xytext=(x, y_line + 0.29),
            arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22", color="#111111", lw=1.10),
        )
        if label:
            ax.text(x, y_line + 0.34, label, ha="center", va="bottom", fontsize=7.6, linespacing=1.18, color="#111111")
        ax.text(x, y_line - 0.15, day, ha="center", va="center", fontsize=7.6, color="#111111")

    # Group labels above twin/quad arrow clusters
    ax.text(0.372, y_line + 0.34, "输入S", ha="center", va="bottom", fontsize=7.6, color="#111111")
    ax.text(0.480, y_line + 0.34, "A / B\n卸载清除", ha="center", va="bottom", fontsize=7.5, linespacing=1.15, color="#111111")
    ax.text(0.685, y_line + 0.34, "持续 输入S+T", ha="center", va="bottom", fontsize=7.6, color="#111111")
    ax.text(0.942, y_line - 0.15, "天", ha="left", va="center", fontsize=8.0, color="#111111")


def _draw_grouped_bar_dot(ax, data, y_max, y_ticks, ylabel, colors, brackets, show_legend=False):
    """Draw panels B and C (4 regions x 3 groups)."""
    regions = ["D", "J", "I", "C"]
    group_keys = ["ni", "hp", "sv"]
    offsets = [-0.25, 0.0, 0.25]
    width = 0.21
    rng = np.random.default_rng(42)

    for i, reg in enumerate(regions):
        for g_idx, gkey in enumerate(group_keys):
            vals = np.asarray(data[reg][gkey], dtype=float)
            cx = i + offsets[g_idx]
            mean_v = float(np.mean(vals))
            sd_v = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
            ax.bar(
                cx,
                mean_v,
                width=width,
                facecolor=colors["bar_fill"],
                edgecolor="#111111",
                linewidth=0.85,
                zorder=2,
            )
            ax.errorbar(
                cx,
                mean_v,
                yerr=sd_v,
                fmt="none",
                ecolor="#111111",
                elinewidth=0.85,
                capsize=2.6,
                capthick=0.85,
                zorder=3,
            )
            jitter = rng.uniform(-0.055, 0.055, size=len(vals))
            ax.scatter(
                cx + jitter,
                vals,
                s=22,
                facecolor=colors[gkey],
                edgecolor="#111111",
                linewidth=0.55,
                zorder=4,
            )

    for x1, x2, y, txt in brackets:
        _draw_bracket(ax, x1, x2, y, txt, h=0.0, lw=0.85, fs=7.8, y_text_pad=y_max * 0.008)

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(0, y_max)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(regions, fontsize=8.4)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=8.0)
    ax.set_ylabel(ylabel, fontsize=8.2, labelpad=3)
    ax.set_xlabel("监测节点组", fontsize=8.2, labelpad=2.5)
    _clean_spines(ax)

    if show_legend:
        handles = [
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["ni"],
                   markeredgecolor="#111111", markeredgewidth=0.6, markersize=5.8, label="基准"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["hp"],
                   markeredgecolor="#111111", markeredgewidth=0.6, markersize=5.8, label="工况A"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["sv"],
                   markeredgecolor="#111111", markeredgewidth=0.6, markersize=5.8, label="工况B"),
        ]
        ax.legend(
            handles=handles,
            loc="upper right",
            bbox_to_anchor=(1.04, 1.07),
            frameon=False,
            fontsize=8.0,
            handletextpad=0.25,
            labelspacing=0.32,
            borderaxespad=0.0,
        )


def _draw_panel_e(fig, colors):
    ax = fig.add_axes([0.548, 0.708, 0.158, 0.132])

    # Time points & survival-like normal retention curves
    x_flat = np.array([0, 8, 16, 24, 32, 40, 48])
    y_flat = np.array([100, 100, 100, 100, 100, 100, 100])

    # Sv + OVA (工况B + 输入S)
    x_sv = np.array([0, 10, 16, 20, 22, 24, 24.1])
    y_sv = np.array([100, 100, 80, 40, 0, 0, 0])
    # NI Immune (基准已校准)
    x_im = np.array([0, 10, 16, 19, 21.5, 24, 25])
    y_im = np.array([100, 100, 80, 60, 20, 0, 0])

    ax.plot(x_flat, y_flat, color="#111111", lw=1.0, zorder=2)
    ax.plot(x_flat, y_flat, marker="o", ms=4.2, ls="none", mfc=colors["ni"], mec="#111111", mew=0.55, zorder=5, label="基准 + 输入S")
    ax.plot(x_flat + 0.4, y_flat, marker="s", ms=3.9, ls="none", mfc=colors["hp"], mec="#111111", mew=0.55, zorder=4, label="工况A + 输入S")

    # Step drops with error bars matching reference visual rhythm
    sv_pts_x = np.array([10, 16, 20, 22.5, 24.5])
    sv_pts_y = np.array([100, 80, 40, 20, 0])
    sv_err = np.array([0, 15, 22, 18, 0])
    ax.plot(sv_pts_x, sv_pts_y, color="#111111", lw=1.0, zorder=2)
    ax.errorbar(sv_pts_x, sv_pts_y, yerr=sv_err, fmt="none", ecolor="#111111", elinewidth=0.7, capsize=2.0, capthick=0.7, zorder=2)
    ax.plot(sv_pts_x, sv_pts_y, marker="v", ms=4.5, ls="none", mfc=colors["sv"], mec="#111111", mew=0.55, zorder=5, label="工况B + 输入S")

    im_pts_x = np.array([10, 16, 20.5, 23, 25.0])
    im_pts_y = np.array([100, 80, 60, 20, 0])
    im_err = np.array([0, 14, 24, 18, 0])
    ax.plot(im_pts_x, im_pts_y, color="#111111", lw=1.0, zorder=2)
    ax.errorbar(im_pts_x, im_pts_y, yerr=im_err, fmt="none", ecolor="#111111", elinewidth=0.7, capsize=2.0, capthick=0.7, zorder=2)
    ax.plot(im_pts_x, im_pts_y, marker="d", ms=4.2, ls="none", mfc=colors["ni_im"], mec="#111111", mew=0.55, zorder=4, label="基准已校准")

    ax.set_xlim(0, 50)
    ax.set_ylim(0, 108)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_xticklabels(["0", "10", "20", "30", "40", "50"], fontsize=7.8)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.8)
    ax.set_ylabel("正常保持率 (%)", fontsize=8.2, labelpad=2.5)
    ax.set_xlabel("触发后时间 (分钟)", fontsize=8.1, labelpad=2.5)
    _clean_spines(ax)

    ax.legend(
        loc="center right",
        bbox_to_anchor=(1.06, 0.56),
        frameon=False,
        fontsize=7.0,
        handletextpad=0.35,
        labelspacing=0.32,
        borderaxespad=0.0,
    )


def _draw_scatter_median(ax, groups, y_max, y_ticks, ylabel, colors, brackets):
    """Draw panels F and G (4 groups with distinct markers and median bars)."""
    markers = ["o", "s", "v", "d"]
    gkeys = ["ni", "hp", "sv", "ni_im"]
    rng = np.random.default_rng(77)

    for i, gkey in enumerate(gkeys):
        vals = np.asarray(groups[gkey], dtype=float)
        xs = i + rng.uniform(-0.18, 0.18, size=len(vals))
        med = float(np.median(vals))
        ax.plot([i - 0.28, i + 0.28], [med, med], color="#111111", lw=1.05, zorder=3)
        ax.scatter(
            xs,
            vals,
            marker=markers[i],
            s=24,
            facecolor=colors[gkey],
            edgecolor="#111111",
            linewidth=0.55,
            zorder=4,
        )

    for x1, x2, y, txt in brackets:
        _draw_bracket(ax, x1, x2, y, txt, h=0.0, lw=0.85, fs=7.6, y_text_pad=y_max * 0.01)

    ax.set_xlim(-0.55, 3.55)
    ax.set_ylim(-y_max * 0.02, y_max)
    ax.set_xticks([])
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=7.8)
    ax.set_ylabel(ylabel, fontsize=8.1, labelpad=2.5)
    _clean_spines(ax, left=True, bottom=False)


def _draw_stacked_alluvial(ax, title, pct_total_c2, pct_bio_c2, colors, show_legend=False):
    """Draw panels H, I, J stacked bar charts with connecting polygon ribbon."""
    w = 0.62
    x0, x1 = 0.0, 1.0
    # Left bar (总计)
    ax.bar(x0, pct_total_c2, width=w, color=colors["cdc2"], edgecolor="#111111", linewidth=0.75, zorder=3)
    ax.bar(x0, 100 - pct_total_c2, bottom=pct_total_c2, width=w, color=colors["cdc1"], edgecolor="#111111", linewidth=0.75, zorder=3)
    # Right bar (标记+)
    ax.bar(x1, pct_bio_c2, width=w, color=colors["cdc2"], edgecolor="#111111", linewidth=0.75, zorder=3)
    ax.bar(x1, 100 - pct_bio_c2, bottom=pct_bio_c2, width=w, color=colors["cdc1"], edgecolor="#111111", linewidth=0.75, zorder=3)

    # Connecting translucent ribbons
    xl = x0 + w * 0.5
    xr = x1 - w * 0.5
    poly_c2 = Polygon(
        [(xl, 0), (xr, 0), (xr, pct_bio_c2), (xl, pct_total_c2)],
        closed=True,
        facecolor=colors["ribbon_2"],
        edgecolor="none",
        alpha=0.42,
        zorder=2,
    )
    poly_c1 = Polygon(
        [(xl, pct_total_c2), (xr, pct_bio_c2), (xr, 100), (xl, 100)],
        closed=True,
        facecolor=colors["ribbon_1"],
        edgecolor="none",
        alpha=0.42,
        zorder=2,
    )
    ax.add_patch(poly_c2)
    ax.add_patch(poly_c1)

    ax.set_xlim(-0.5, 1.5)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["总计", "标记$^{+}$"], fontsize=8.0)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=7.8)
    ax.set_ylabel("迁移节点占比 (%)", fontsize=8.1, labelpad=2.5)
    ax.set_title(title, fontsize=8.8, pad=4, color="#111111")
    _clean_spines(ax)

    if show_legend:
        handles = [
            patches.Patch(facecolor=colors["cdc1"], edgecolor="#111111", lw=0.65, label="类型1"),
            patches.Patch(facecolor=colors["cdc2"], edgecolor="#111111", lw=0.65, label="类型2"),
        ]
        ax.legend(
            handles=handles,
            loc="upper left",
            bbox_to_anchor=(1.04, 1.00),
            frameon=False,
            fontsize=8.0,
            handlelength=1.0,
            handleheight=1.0,
            handletextpad=0.4,
            labelspacing=0.35,
            borderaxespad=0.0,
        )


def _log_map(vals):
    """Map [0, 1, 10, 100] smoothly to display coords [0, 1, 2, 3]."""
    v = np.asarray(vals, dtype=float)
    out = np.empty_like(v)
    low = v < 1.0
    out[low] = np.clip(v[low], 0.0, 1.0)
    out[~low] = 1.0 + np.log10(np.clip(v[~low], 1.0, 150.0))
    return out


def _draw_panel_k(fig, colors):
    ax = fig.add_axes([0.598, 0.515, 0.162, 0.120])

    groups = {
        "ni": [
            np.array([2.5, 3.2, 4.1, 5.2, 6.4, 7.5]),
            np.array([3.0, 4.5, 7.5, 9.8, 12.2, 14.5]),
            np.array([16.0, 22.0, 28.0, 34.0, 42.0]),
            np.array([20.0, 26.0, 36.0, 44.0, 52.0]),
        ],
        "sv": [
            np.array([0.15, 0.35, 0.55, 0.72, 0.85]),
            np.array([0.08, 0.12, 0.25, 0.42, 0.48]),
            np.array([0.9, 1.4, 1.9, 2.5, 3.1, 4.0]),
            np.array([48.0, 56.0, 62.0, 68.0, 72.0]),
        ],
    }
    sub_colors = [colors["k1"], colors["k2"], colors["k3"], colors["k4"]]
    offsets = [-0.30, -0.10, 0.10, 0.30]
    rng = np.random.default_rng(101)

    for g_idx, gkey in enumerate(["ni", "sv"]):
        for s_idx in range(4):
            raw = groups[gkey][s_idx]
            mapped = _log_map(raw)
            cx = g_idx * 1.15 + offsets[s_idx]
            mean_v = float(np.mean(mapped))
            sd_v = float(np.std(mapped, ddof=1))
            ax.bar(
                cx,
                mean_v,
                width=0.16,
                facecolor=colors["bar_fill"],
                edgecolor="#111111",
                linewidth=0.75,
                zorder=2,
            )
            ax.errorbar(
                cx,
                mean_v,
                yerr=sd_v,
                fmt="none",
                ecolor="#111111",
                elinewidth=0.75,
                capsize=2.0,
                capthick=0.75,
                zorder=3,
            )
            jit = rng.uniform(-0.045, 0.045, size=len(mapped))
            ax.scatter(
                cx + jit,
                mapped,
                s=18,
                facecolor="none",
                edgecolor=sub_colors[s_idx],
                linewidth=1.05,
                zorder=4,
            )

    ax.set_xlim(-0.52, 1.67)
    ax.set_ylim(0, 3.12)
    ax.set_xticks([0.0, 1.15])
    ax.set_xticklabels(["基准", "工况B"], fontsize=8.1)
    ax.set_yticks([0.0, 1.0, 2.0, 3.0])
    ax.set_yticklabels(["0", "1", "10", "100"], fontsize=7.8)
    ax.set_ylabel("接入单元 (log10 %)", fontsize=8.1, labelpad=2.5)
    ax.set_title("近邻标记 4–6 h（输入S后）", fontsize=8.7, pad=5, color="#111111")
    _clean_spines(ax)

    # Minor log-like ticks between 1-10 and 10-100
    minor_pos = []
    for base in (1.0, 2.0):
        for k in range(2, 10):
            minor_pos.append(base + np.log10(k))
    ax.set_yticks(minor_pos, minor=True)
    ax.tick_params(axis="y", which="minor", length=1.8, width=0.6, color="#444444")

    labels = [
        "亚群1（类簇1）",
        "亚群2（簇群2）",
        "亚群3（类型1）",
        "亚群4（类型2）",
    ]
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none",
               markeredgecolor=sub_colors[i], markeredgewidth=1.2, markersize=5.6, label=labels[i])
        for i in range(4)
    ]
    ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(1.04, 0.50),
        frameon=False,
        fontsize=7.6,
        handletextpad=0.35,
        labelspacing=0.65,
        borderaxespad=0.0,
    )


def _draw_flow_subplot(ax, ul_txt, lr_txt, colors, seed, ul_strength=0.15, lr_strength=0.15,
                       main_center=(22, 22), main_spread=(5.5, 5.5),
                       show_xlabel=False, show_ylabel=False, show_xticks=False, show_yticks=False):
    """Draw a publication-grade flow-cytometry contour + outlier dot plot with red/teal gates."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 100, 120)
    y = np.linspace(0, 100, 120)
    X, Y = np.meshgrid(x, y)

    mx, my = main_center
    sx, sy = main_spread
    Z = np.exp(-0.5 * (((X - mx) / sx) ** 2 + ((Y - my) / sy) ** 2))

    # Optional secondary lobe for higher UL/LR percentage
    if ul_strength > 0.25:
        uy = 44 + 14 * min(ul_strength, 1.0)
        ux = mx + rng.uniform(-1.8, 1.8)
        Z += (0.28 + 0.32 * min(ul_strength, 1.0)) * np.exp(-0.5 * (((X - ux) / 4.8) ** 2 + ((Y - uy) / 9.2) ** 2))
    if lr_strength > 0.25:
        lx = 46 + 13 * min(lr_strength, 1.0)
        ly = my + rng.uniform(-1.4, 1.4)
        Z += (0.25 + 0.28 * min(lr_strength, 1.0)) * np.exp(-0.5 * (((X - lx) / 8.2) ** 2 + ((Y - ly) / 5.0) ** 2))

    levels = [0.08, 0.14, 0.22, 0.33, 0.46, 0.61, 0.76, 0.90]
    cmap = colors.get("contour_cmap")
    if cmap is not None:
        ax.contourf(X, Y, Z, levels=levels + [1.2], cmap=cmap, alpha=0.22, zorder=1)
        ax.contour(X, Y, Z, levels=levels, cmap=cmap, linewidths=0.72, zorder=2)
    else:
        ax.contourf(X, Y, Z, levels=levels + [1.2], colors=["#EAEAEA", "#DCDCDC", "#CECECE", "#BFBFBF", "#B0B0B0", "#A0A0A0", "#909090", "#808080"], alpha=0.20, zorder=1)
        ax.contour(X, Y, Z, levels=levels, colors=["#222222"], linewidths=0.62, zorder=2)

    # Outlier black scatter dots matching density of gates
    n_ul = int(12 + 95 * ul_strength)
    n_lr = int(8 + 75 * lr_strength)
    n_bg = 35
    dot_color = colors["panel_accent"] if _is_recolor_mode() else "#111111"

    ux_d = rng.normal(mx + 0.5, sx * 0.75, n_ul)
    uy_d = rng.uniform(my + 8, min(92, my + 48 + 20 * ul_strength), n_ul)
    lx_d = rng.uniform(mx + 8, min(92, mx + 46 + 18 * lr_strength), n_lr)
    ly_d = rng.normal(my + 0.5, sy * 0.75, n_lr)
    bx_d = rng.normal(mx + 4, 8.5, n_bg)
    by_d = rng.normal(my + 4, 8.5, n_bg)

    ax.scatter(
        np.concatenate([ux_d, lx_d, bx_d]),
        np.concatenate([uy_d, ly_d, by_d]),
        s=1.8,
        c=dot_color,
        edgecolors="none",
        alpha=0.88,
        zorder=3,
    )

    # Gate boundary boxes (Red = top-left Y+, Teal = bottom-right X+)
    gate_x = 34.0
    gate_y = 35.0
    ax.add_patch(Rectangle((0.8, gate_y), gate_x - 0.8, 98.4 - gate_y, fill=False, edgecolor=colors["gate_y"], lw=1.05, zorder=4))
    ax.add_patch(Rectangle((gate_x, 0.8), 98.4 - gate_x, gate_y - 0.8, fill=False, edgecolor=colors["gate_x"], lw=1.05, zorder=4))

    # Corner percentage labels with subtle white halo for crisp readability
    _halo = dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.78)
    ax.text(3.8, 94.8, ul_txt, ha="left", va="top", fontsize=7.6, color="#111111", bbox=_halo, zorder=6)
    ax.text(94.8, 3.8, lr_txt, ha="right", va="bottom", fontsize=7.6, color="#111111", bbox=_halo, zorder=6)

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ticks = [16, 36, 61, 86]
    tick_labels = ["0", "$10^{3}$", "$10^{4}$", "$10^{5}$"]
    ax.set_xticks(ticks if show_xticks else [])
    ax.set_xticklabels(tick_labels if show_xticks else [], fontsize=7.2)
    ax.set_yticks(ticks if show_yticks else [])
    ax.set_yticklabels(tick_labels if show_yticks else [], fontsize=7.2)
    ax.tick_params(direction="out", length=2.4, width=0.8, pad=1.8)
    _clean_spines(ax, left=True, bottom=True, right=False, top=False, lw=0.85)


def _draw_flow_block(fig, x0, y0, block_title, col_labels, row_labels, specs, colors, base_seed):
    """Draw a 2x2 grid of flow contour plots with headers, side labels, and axis arrows."""
    w, h = 0.105, 0.082
    gx, gy = 0.012, 0.008

    # Block title centered above columns
    fig.text(x0 + w + gx * 0.5, y0 + 2 * h + gy + 0.021, block_title, ha="center", va="bottom", fontsize=8.3, color="#111111")

    for c_idx in range(2):
        cx = x0 + c_idx * (w + gx)
        fig.text(cx + w * 0.5, y0 + 2 * h + gy + 0.005, col_labels[c_idx], ha="center", va="bottom", fontsize=7.6, color="#111111")

    for r_idx in range(2):
        ry = y0 + (1 - r_idx) * (h + gy)
        # Right-side row bracket bar & label
        rx_bar = x0 + 2 * w + gx + 0.003
        fig.add_artist(Line2D([rx_bar, rx_bar], [ry + 0.004, ry + h - 0.004], color="#111111", lw=0.9, transform=fig.transFigure))
        fig.text(rx_bar + 0.005, ry + h * 0.5, row_labels[r_idx], ha="left", va="center", fontsize=7.7, color="#111111")

        for c_idx in range(2):
            cx = x0 + c_idx * (w + gx)
            ax = fig.add_axes([cx, ry, w, h])
            sp = specs[r_idx][c_idx]
            _draw_flow_subplot(
                ax,
                ul_txt=sp[0],
                lr_txt=sp[1],
                colors=colors,
                seed=base_seed + r_idx * 10 + c_idx,
                ul_strength=sp[2],
                lr_strength=sp[3],
                main_center=sp[4],
                main_spread=sp[5],
                show_xticks=(r_idx == 1),
                show_yticks=(c_idx == 0),
            )

    # Outer arrowed axes labels (指标Y left, 指标X bottom — inline with arrow matching reference)
    y_arrow_x = x0 - 0.036
    fig.text(y_arrow_x, y0 + 0.002, "指标Y", ha="center", va="bottom", rotation=90, fontsize=8.0, color="#111111")
    fig.add_artist(FancyArrowPatch((y_arrow_x, y0 + 0.044), (y_arrow_x, y0 + 2 * h + gy + 0.012),
                                   arrowstyle="-|>,head_length=4.5,head_width=2.6", lw=0.95, color="#111111",
                                   transform=fig.transFigure))

    x_arrow_y = y0 - 0.025
    fig.text(x0 + 0.004, x_arrow_y, "指标X", ha="left", va="center", fontsize=8.0, color="#111111")
    fig.add_artist(FancyArrowPatch((x0 + 0.046, x_arrow_y), (x0 + 2 * w + gx + 0.014, x_arrow_y),
                                   arrowstyle="-|>,head_length=4.5,head_width=2.6", lw=0.95, color="#111111",
                                   transform=fig.transFigure))


def _draw_mo_panel(fig, rect, vals_dict, y_max, y_ticks, ylabel, bottom_label, brackets, colors, seed):
    """Draw panels M and O (3 groups x 2 marker states x 2 indicators)."""
    ax = fig.add_axes(rect)
    rng = np.random.default_rng(seed)

    # x positions: 3 groups separated slightly, each has (- Red, - Teal, + Red, + Teal)
    positions = [
        0.00, 0.34, 0.72, 1.06,   # NI
        1.52, 1.86, 2.24, 2.58,   # Hp
        3.04, 3.38, 3.76, 4.10,   # Sv
    ]
    keys = [
        ("ni", "-", "y"), ("ni", "-", "x"), ("ni", "+", "y"), ("ni", "+", "x"),
        ("hp", "-", "y"), ("hp", "-", "x"), ("hp", "+", "y"), ("hp", "+", "x"),
        ("sv", "-", "y"), ("sv", "-", "x"), ("sv", "+", "y"), ("sv", "+", "x"),
    ]
    bar_w = 0.27

    for pos, (grp, sign, ind) in zip(positions, keys):
        vals = np.asarray(vals_dict[(grp, sign, ind)], dtype=float)
        mean_v = float(np.mean(vals))
        sd_v = float(np.std(vals, ddof=1))
        col = colors["gate_y"] if ind == "y" else colors["gate_x"]
        mfc = col if sign == "+" else "#FFFFFF"
        ax.bar(pos, mean_v, width=bar_w, facecolor=colors["bar_fill"], edgecolor="#111111", linewidth=0.72, zorder=2)
        ax.errorbar(pos, mean_v, yerr=sd_v, fmt="none", ecolor="#111111", elinewidth=0.72, capsize=2.0, capthick=0.72, zorder=3)
        jit = rng.uniform(-0.075, 0.075, size=len(vals))
        ax.scatter(pos + jit, vals, s=16, facecolor=mfc, edgecolor=col, linewidth=0.9, zorder=4)

    for x1, x2, y, txt in brackets:
        _draw_bracket(ax, x1, x2, y, txt, h=0.0, lw=0.80, fs=7.4, y_text_pad=y_max * 0.008)

    ax.set_xlim(-0.30, 4.40)
    ax.set_ylim(0, y_max)
    ax.set_xticks([])
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=7.8)
    ax.set_ylabel(ylabel, fontsize=8.0, labelpad=2.5)
    _clean_spines(ax)

    # Custom multi-tier x labels underneath
    ax.text(-0.22, -y_max * 0.075, "标记:", ha="right", va="center", fontsize=7.6, color="#111111")
    for cx, sym in [(0.17, "−"), (0.89, "+"), (1.69, "−"), (2.41, "+"), (3.21, "−"), (3.93, "+")]:
        ax.text(cx, -y_max * 0.075, sym, ha="center", va="center", fontsize=8.2, color="#111111")
    for cx, lbl in [(0.53, "基准"), (2.05, "工况A"), (3.57, "工况B")]:
        ax.plot([cx - 0.56, cx + 0.56], [-y_max * 0.125, -y_max * 0.125], color="#111111", lw=0.8, clip_on=False)
        ax.text(cx, -y_max * 0.185, lbl, ha="center", va="center", fontsize=7.8, color="#111111")
    ax.text(2.05, -y_max * 0.275, bottom_label, ha="center", va="center", fontsize=8.1, color="#111111")

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor=colors["gate_y"],
               markeredgewidth=1.1, markersize=5.2, label="指标Y$^{+}$"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor=colors["gate_x"],
               markeredgewidth=1.1, markersize=5.2, label="指标X$^{+}$"),
    ]
    ax.legend(
        handles=handles,
        loc="upper right",
        bbox_to_anchor=(1.02, 0.86),
        frameon=False,
        fontsize=7.8,
        handletextpad=0.28,
        labelspacing=0.45,
        borderaxespad=0.0,
    )


def build_figure(out_png: Path):
    colors = _get_colors()
    # Exact reference aspect ratio: 1200 / 1292 = 0.9288
    fig = plt.figure(figsize=(12.0, 12.92), facecolor="#FFFFFF")

    # Panel letters (A–O) positioned cleanly matching original Science layout
    _panel_letter(fig, 0.008, 0.988, "A")
    _panel_letter(fig, 0.008, 0.858, "B")
    _panel_letter(fig, 0.268, 0.858, "C")
    _panel_letter(fig, 0.485, 0.988, "D")
    _panel_letter(fig, 0.488, 0.858, "E")
    _panel_letter(fig, 0.718, 0.858, "F")
    _panel_letter(fig, 0.855, 0.858, "G")
    _panel_letter(fig, 0.008, 0.648, "H")
    _panel_letter(fig, 0.168, 0.648, "I")
    _panel_letter(fig, 0.322, 0.648, "J")
    _panel_letter(fig, 0.538, 0.648, "K")
    _panel_letter(fig, 0.008, 0.486, "L")
    _panel_letter(fig, 0.692, 0.486, "M")
    _panel_letter(fig, 0.008, 0.236, "N")
    _panel_letter(fig, 0.692, 0.236, "O")

    # Row 1: Timelines A & D
    _draw_timeline_a(fig, colors)
    _draw_timeline_d(fig, colors)

    # Row 2: Panels B, C, E, F, G
    data_b = {
        "D": {"ni": [0.18, 0.28, 0.35, 0.42, 0.55, 0.72], "hp": [2.2, 3.8, 5.2, 5.8, 6.4, 7.2, 7.6], "sv": [1.6, 3.4, 5.2, 5.8, 6.2, 7.8]},
        "J": {"ni": [0.10, 0.15, 0.20, 0.25, 0.32], "hp": [2.8, 3.4, 4.2, 5.8, 6.5, 7.2, 7.5], "sv": [2.6, 3.1, 3.5, 4.0, 4.4]},
        "I": {"ni": [0.12, 0.18, 0.28, 0.38, 0.58], "hp": [1.4, 1.9, 2.3, 3.0, 3.4, 4.3, 5.1], "sv": [0.22, 0.30, 0.40, 0.52, 0.68]},
        "C": {"ni": [0.05, 0.10, 0.15, 0.20, 0.28], "hp": [0.55, 0.80, 1.00, 1.15, 1.30, 1.45, 1.60], "sv": [0.10, 0.15, 0.20, 0.26, 0.35]},
    }
    brackets_b = [
        (-0.25, 0.00, 11.4, "****"),
        (-0.25, 0.25, 13.5, "****"),
        (0.75, 1.00, 9.6, "****"),
        (0.75, 1.25, 11.5, "****"),
        (1.75, 2.00, 6.9, "****"),
        (1.75, 2.25, 8.6, "****"),
        (2.75, 3.00, 2.8, "****"),
    ]
    ax_b = fig.add_axes([0.072, 0.708, 0.180, 0.132])
    _draw_grouped_bar_dot(ax_b, data_b, 15.0, [0, 5, 10, 15], "双阳性占比 (%)\n(相对总有效通道)", colors, brackets_b, show_legend=False)

    data_c = {
        "D": {"ni": [4.6, 7.6, 8.2, 9.0, 10.2, 11.5], "hp": [4.5, 7.5, 8.4, 9.0, 11.0, 11.8], "sv": [1.8, 3.4, 4.2, 4.8, 5.0, 6.1, 7.2]},
        "J": {"ni": [3.6, 4.8, 5.0, 5.4, 6.2, 6.9], "hp": [4.2, 5.8, 6.5, 7.2, 8.0, 9.1], "sv": [2.4, 4.0, 5.2, 6.0, 6.4, 7.8]},
        "I": {"ni": [4.8, 5.2, 6.4, 7.4, 8.2, 11.6], "hp": [5.4, 6.4, 7.5, 8.0, 8.4, 10.4], "sv": [1.2, 2.8, 3.6, 4.2, 6.2, 6.6]},
        "C": {"ni": [0.4, 1.2, 2.4, 3.2, 4.2], "hp": [1.8, 2.4, 3.2, 3.8, 6.2], "sv": [0.4, 0.8, 1.1, 1.3, 1.8]},
    }
    brackets_c = [
        (0.00, 0.25, 14.3, "***"),
        (-0.25, 0.25, 16.5, "****"),
        (2.00, 2.25, 12.2, "*"),
    ]
    ax_c = fig.add_axes([0.308, 0.708, 0.174, 0.132])
    _draw_grouped_bar_dot(ax_c, data_c, 20.0, [0, 5, 10, 15, 20], "双阳性占比 (%)\n(相对 序列P 通道)", colors, brackets_c, show_legend=True)

    _draw_panel_e(fig, colors)

    data_f = {
        "ni": [0.2, 0.4, 0.6, 0.8, 1.1, 7.6, 8.4],
        "hp": [0.2, 0.4, 0.6, 1.0, 1.2, 5.0, 46.5, 48.2],
        "sv": [9.5, 11.8, 15.2, 18.0, 20.5, 42.0, 52.0],
        "ni_im": [28.0, 32.0, 38.5, 42.0, 51.5],
    }
    ax_f = fig.add_axes([0.768, 0.708, 0.080, 0.132])
    _draw_scatter_median(
        ax_f, data_f, 65.0, [0, 20, 40, 60],
        "指标1 响应值 ($\\mu$g/mL)", colors,
        [(0, 1, 56.0, "ns"), (0, 2, 61.5, "*"), (2, 3, 56.0, "ns")],
    )

    data_g = {
        "ni": [4, 8, 12, 18, 22, 32, 38],
        "hp": [25, 40, 48, 62, 74, 130, 182, 212],
        "sv": [80, 92, 118, 138, 158, 232, 268],
        "ni_im": [84, 96, 108, 115, 250],
    }
    ax_g = fig.add_axes([0.902, 0.708, 0.080, 0.132])
    _draw_scatter_median(
        ax_g, data_g, 355.0, [0, 100, 200, 300],
        "指标2 响应值 (ng/mL)", colors,
        [(0, 1, 282.0, "ns"), (0, 2, 306.0, "**"), (0, 3, 330.0, "*")],
    )

    # Row 3: Panels H, I, J, K
    ax_h = fig.add_axes([0.072, 0.515, 0.084, 0.118])
    _draw_stacked_alluvial(ax_h, "基准", 34, 60, colors, show_legend=False)
    ax_i = fig.add_axes([0.226, 0.515, 0.084, 0.118])
    _draw_stacked_alluvial(ax_i, "工况A", 52, 85, colors, show_legend=False)
    ax_j = fig.add_axes([0.380, 0.515, 0.084, 0.118])
    _draw_stacked_alluvial(ax_j, "工况B", 81, 96, colors, show_legend=True)
    _draw_panel_k(fig, colors)

    # Row 4: Panel L (2 blocks) + Panel M
    specs_l_left = [
        [("1.43", "0.75", 0.18, 0.12, (22, 21), (5.2, 5.2)), ("8.32", "2.11", 0.55, 0.22, (20, 22), (5.8, 5.6))],
        [("1.53", "2.99", 0.20, 0.28, (23, 22), (5.4, 5.4)), ("2.06", "1.20", 0.25, 0.18, (21, 21), (5.4, 5.4))],
    ]
    specs_l_right = [
        [("1.38", "0.64", 0.18, 0.12, (22, 20), (5.5, 5.5)), ("14.5", "0.82", 0.78, 0.14, (20, 21), (5.8, 5.6))],
        [("0.028", "1.12", 0.04, 0.18, (21, 19), (5.2, 5.2)), ("1.39", "0.061", 0.18, 0.04, (20, 20), (5.2, 5.2))],
    ]
    _draw_flow_block(fig, 0.078, 0.294, "序列P", ["标记$^{-}$ 节点", "标记$^{+}$ 节点"], ["基准", "工况A"], specs_l_left, colors, 200)
    _draw_flow_block(fig, 0.415, 0.294, "序列P", ["标记$^{-}$ 节点", "标记$^{+}$ 节点"], ["基准", "工况B"], specs_l_right, colors, 300)

    vals_m = {
        ("ni", "-", "y"): [0.4, 0.8, 1.4, 2.0, 2.8],
        ("ni", "-", "x"): [0.2, 0.5, 0.7, 0.9, 1.2],
        ("ni", "+", "y"): [2.6, 5.5, 8.2, 9.8, 14.5, 21.8],
        ("ni", "+", "x"): [0.4, 0.8, 1.0, 1.2, 1.5],
        ("hp", "-", "y"): [0.2, 0.6, 1.0, 1.4, 1.8],
        ("hp", "-", "x"): [0.3, 0.6, 0.8, 1.1, 1.3],
        ("hp", "+", "y"): [0.5, 1.0, 1.4, 2.0, 2.8],
        ("hp", "+", "x"): [0.2, 0.4, 0.6, 0.8, 1.1],
        ("sv", "-", "y"): [0.1, 0.15, 0.2, 0.3, 0.4],
        ("sv", "-", "x"): [0.6, 1.4, 2.0, 2.8, 3.6],
        ("sv", "+", "y"): [0.2, 0.6, 0.9, 1.2, 1.5],
        ("sv", "+", "x"): [0.4, 1.1, 1.8, 3.4, 4.4],
    }
    brackets_m = [
        (0.00, 0.72, 19.6, "****"),
        (0.72, 1.52, 20.8, "****"),
        (0.72, 2.24, 22.1, "****"),
        (0.72, 3.04, 23.4, "****"),
        (0.72, 3.76, 24.7, "****"),
    ]
    _draw_mo_panel(
        fig, [0.754, 0.300, 0.215, 0.145], vals_m, 27.5, [0, 5, 10, 15, 20, 25],
        "占 序列P 细分单元比例 (%)", "序列P 激励信号", brackets_m, colors, 400,
    )

    # Row 5: Panel N (2 blocks) + Panel O
    specs_n_left = [
        [("1.39", "0", 0.22, 0.02, (23, 21), (5.5, 5.5)), ("12.0", "0.46", 0.72, 0.09, (21, 22), (5.8, 5.6))],
        [("0.56", "15.6", 0.10, 0.80, (23, 20), (5.5, 5.5)), ("10.4", "0.50", 0.65, 0.10, (20, 22), (5.6, 5.6))],
    ]
    specs_n_right = [
        [("2.21", "0.12", 0.26, 0.04, (22, 21), (5.5, 5.5)), ("13.5", "0.42", 0.76, 0.09, (20, 22), (5.8, 5.6))],
        [("0.12", "21.2", 0.04, 0.90, (22, 19), (5.6, 5.6)), ("1.02", "0", 0.14, 0.02, (20, 20), (5.2, 5.2))],
    ]
    _draw_flow_block(fig, 0.078, 0.042, "序列Q", ["标记$^{-}$ 节点", "标记$^{+}$ 节点"], ["基准", "工况A"], specs_n_left, colors, 500)
    _draw_flow_block(fig, 0.415, 0.042, "序列Q", ["标记$^{-}$ 节点", "标记$^{+}$ 节点"], ["基准", "工况B"], specs_n_right, colors, 600)

    vals_o = {
        ("ni", "-", "y"): [1.8, 3.2, 4.6, 6.2, 7.6],
        ("ni", "-", "x"): [0.2, 0.5, 0.8, 1.1, 1.4],
        ("ni", "+", "y"): [6.8, 8.2, 10.5, 13.8, 18.2, 25.6, 27.2],
        ("ni", "+", "x"): [0.4, 0.9, 1.6, 2.2, 3.4],
        ("hp", "-", "y"): [0.8, 1.6, 2.5, 3.4, 4.8],
        ("hp", "-", "x"): [3.2, 6.5, 10.2, 14.5, 17.8],
        ("hp", "+", "y"): [1.4, 3.8, 6.2, 11.4, 15.8, 17.2],
        ("hp", "+", "x"): [0.2, 0.6, 1.1, 1.6, 2.4],
        ("sv", "-", "y"): [0.4, 0.9, 1.5, 2.2, 3.0],
        ("sv", "-", "x"): [4.8, 7.6, 11.2, 15.4, 21.0],
        ("sv", "+", "y"): [0.6, 1.8, 3.4, 5.2, 6.8],
        ("sv", "+", "x"): [0.3, 0.9, 1.6, 2.5, 3.7],
    }
    brackets_o = [
        (0.00, 0.72, 31.0, "*"),
        (0.72, 1.52, 33.8, "ns"),
        (0.72, 2.24, 36.8, "**"),
        (0.72, 3.04, 39.8, "****"),
        (0.72, 3.76, 42.8, "***"),
        (3.38, 4.10, 26.5, "**"),
    ]
    _draw_mo_panel(
        fig, [0.754, 0.050, 0.215, 0.145], vals_o, 47.5, [0, 10, 20, 30, 40],
        "占 序列Q 细分单元比例 (%)", "序列Q 激励信号", brackets_o, colors, 700,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
