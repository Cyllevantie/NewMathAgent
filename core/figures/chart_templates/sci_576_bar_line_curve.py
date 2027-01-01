import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(hex_color, target="#FFFFFF", alpha=0.35):
    c1 = np.array(mcolors.to_rgb(hex_color))
    c2 = np.array(mcolors.to_rgb(target))
    out = np.clip((1.0 - alpha) * c1 + alpha * c2, 0.0, 1.0)
    return mcolors.to_hex(out)


def _build_colors():
    default_colors = {
        "All-Off": "#FE2A27",
        "Reference": "#010101",
        "All-Full": "#4CAE41",
        "Bio-Off": "#39877A",
        "Bio-100": "#053855",
        "Bio-150": "#4E8099",
        "Bio-Max": "#CDDAE2",
        "ESP-Off": "#CEAF20",
        "ESP-Full": "#FDE03C",
        "ESP-Full+AR": "#FCEE96",
        "NonCO2-Off": "#743E73",
        "NonCO2-Full": "#A870A4",
    }

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 3)[:8]
        return {
            "All-Off": pal[0],
            "Reference": "#1C2331",
            "All-Full": pal[1],
            "Bio-Off": pal[2],
            "Bio-100": pal[3],
            "Bio-150": _blend_hex(pal[3], "#FFFFFF", 0.35),
            "Bio-Max": _blend_hex(pal[3], "#FFFFFF", 0.68),
            "ESP-Off": pal[4],
            "ESP-Full": _blend_hex(pal[4], "#FFFFFF", 0.30),
            "ESP-Full+AR": _blend_hex(pal[4], "#FFFFFF", 0.62),
            "NonCO2-Off": pal[5],
            "NonCO2-Full": _blend_hex(pal[5], "#FFFFFF", 0.42),
        }

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return {
            "All-Off": mcolors.to_hex(cm(0.92)),
            "Reference": "#1A1A1A",
            "All-Full": mcolors.to_hex(cm(0.10)),
            "Bio-Off": mcolors.to_hex(cm(0.28)),
            "Bio-100": mcolors.to_hex(cm(0.42)),
            "Bio-150": mcolors.to_hex(cm(0.54)),
            "Bio-Max": mcolors.to_hex(cm(0.66)),
            "ESP-Off": mcolors.to_hex(cm(0.76)),
            "ESP-Full": mcolors.to_hex(cm(0.84)),
            "ESP-Full+AR": mcolors.to_hex(cm(0.96)),
            "NonCO2-Off": mcolors.to_hex(cm(0.20)),
            "NonCO2-Full": mcolors.to_hex(cm(0.48)),
        }

    return default_colors


def _build_panel_bg():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        return _blend_hex(pal[1], "#FFFFFF", 0.90), _blend_hex(pal[0], "#FFFFFF", 0.90)
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_hex = mcolors.to_hex(cm(0.50))
        return _blend_hex(c_hex, "#FFFFFF", 0.90), _blend_hex(c_hex, "#FFFFFF", 0.88)
    return "#EBECEC", "#EAEAEA"


def _setup_curve_ax(ax, bg_color, show_left=True, show_right=False, xlim=(1.44, 2.78), xticks=None, ylim=(10, 440)):
    ax.set_facecolor(bg_color)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    if xticks is None:
        xticks = [1.5, 1.7, 1.9, 2.1, 2.3, 2.5]
    ax.set_xticks(xticks)
    ax.set_xticklabels([f"{v:.1f}" for v in xticks], fontsize=9.8, color="#111111")
    ax.tick_params(axis="x", direction="out", length=3.8, width=0.85, color="#222222", pad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.85)

    ax.spines["left"].set_visible(show_left)
    if show_left:
        ax.spines["left"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.85)
        ax.tick_params(axis="y", direction="out", length=3.8, width=0.85, color="#222222", pad=4)
    else:
        ax.set_yticks([])
        ax.tick_params(axis="y", length=0)

    ax.spines["right"].set_visible(show_right)
    if show_right:
        ax.spines["right"].set_color("#222222")
        ax.spines["right"].set_linewidth(0.85)

    ax.set_xlabel("峰值温升 (°C)", fontsize=10.8, color="#111111", labelpad=5)


def _plot_curve(ax, pts, color, label=None, lw=1.85, ms=5.8, mew=1.1, zorder=4):
    xs, ys = zip(*pts)
    ax.plot(
        xs,
        ys,
        color=color,
        linewidth=lw,
        marker="+",
        markersize=ms,
        markeredgewidth=mew,
        label=label,
        zorder=zorder,
        solid_capstyle="round",
    )


def _draw_waterfall_inset(fig, parent_pos, title, bars, ref_all_off, ref_all_full, colors):
    """Draw white-boxed inset waterfall bar chart in upper-right corner of panels c, d, e.

    bars: list of dicts with keys:
      - label: str
      - base: float
      - height: float (signed; positive goes up, negative goes down)
      - color_key: str
      - delta_text: str (optional, e.g. '+40', '-58')
      - is_ref: bool (solid bar from 0 to height)
      - arrow_dir: 'up', 'down', or None
      - label_dx: float (optional x nudge for delta label)
      - label_dy: float (optional y nudge for delta label)
    """
    px, py, pw, ph = parent_pos
    # Outer white box inside panel
    bx = px + pw * 0.352
    by = py + ph * 0.345
    bw = pw * 0.625
    bh = ph * 0.630

    bg_ax = fig.add_axes([bx, by, bw, bh], zorder=8)
    bg_ax.set_facecolor("#FFFFFF")
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    for sp in bg_ax.spines.values():
        sp.set_visible(False)

    # Inner bar axes inside white box (generous padding for y ticks, title, and rotated x labels)
    n_bars = len(bars)
    left_pad = 0.215
    right_pad = 0.038
    top_pad = 0.115
    bot_pad = 0.305 if n_bars >= 4 else 0.315

    iax = fig.add_axes(
        [
            bx + bw * left_pad,
            by + bh * bot_pad,
            bw * (1.0 - left_pad - right_pad),
            bh * (1.0 - top_pad - bot_pad),
        ],
        zorder=9,
    )
    iax.set_facecolor("#FFFFFF")
    iax.spines["top"].set_visible(False)
    iax.spines["right"].set_visible(False)
    iax.spines["left"].set_color("#222222")
    iax.spines["left"].set_linewidth(0.75)
    iax.spines["bottom"].set_color("#222222")
    iax.spines["bottom"].set_linewidth(0.75)

    xs = np.arange(n_bars, dtype=float)
    bar_w = 0.78 if n_bars >= 4 else 0.72
    if n_bars == 3:
        xs = np.array([0.0, 1.0, 2.0])
    elif n_bars == 4:
        xs = np.array([0.0, 1.0, 2.0, 3.0])
    elif n_bars == 5:
        xs = np.array([0.0, 1.0, 2.0, 3.0, 4.0])

    # Connector line at Reference top (240)
    ref_val = 240.0
    iax.plot(
        [xs[0] - bar_w / 2.0, xs[-1] + bar_w / 2.0],
        [ref_val, ref_val],
        color="#111111",
        linewidth=0.75,
        zorder=2,
    )

    for i, b in enumerate(bars):
        x = xs[i]
        base = b["base"]
        h = b["height"]
        col = colors[b["color_key"]]
        if b.get("is_ref", False):
            iax.bar(x, h, bottom=0.0, width=bar_w, color=col, edgecolor="none", zorder=3)
        else:
            y0 = min(base, base + h)
            ah = abs(h)
            if ah < 4.0:
                # Very small bar: draw crisp thin strip
                iax.bar(x, max(ah, 2.2), bottom=y0, width=bar_w, color=col, edgecolor="#222222", linewidth=0.35, zorder=3)
            else:
                iax.bar(x, ah, bottom=y0, width=bar_w, color=col, edgecolor="none", zorder=3)
                # Horizontal cap line at bar endpoint
                iax.plot(
                    [x - bar_w / 2.0, x + bar_w / 2.0],
                    [base + h, base + h],
                    color="#111111",
                    linewidth=0.7,
                    zorder=4,
                )

            # Small vertical arrow inside or across the step
            adir = b.get("arrow_dir")
            if adir == "up":
                if ah >= 18:
                    iax.annotate(
                        "",
                        xy=(x, base + h - 2.0),
                        xytext=(x, base + 3.0),
                        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=6.5, shrinkA=0, shrinkB=0),
                        zorder=5,
                    )
                else:
                    iax.plot([x], [base + h + 4.0], marker="^", color="#111111", markersize=2.6, zorder=5)
            elif adir == "down":
                if ah >= 18:
                    iax.annotate(
                        "",
                        xy=(x, base + h + 2.0),
                        xytext=(x, base - 3.0),
                        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=6.5, shrinkA=0, shrinkB=0),
                        zorder=5,
                    )
                else:
                    iax.plot([x], [base + h - 4.0], marker="v", color="#111111", markersize=2.6, zorder=5)

            # Delta label positioned cleanly above the bar top
            dt = b.get("delta_text")
            if dt:
                top_y = max(base, base + h)
                dx = b.get("label_dx", 0.0)
                dy = b.get("label_dy", 11.0)
                iax.text(
                    x + dx,
                    top_y + dy,
                    dt,
                    ha="center",
                    va="bottom",
                    fontsize=7.6,
                    color="#111111",
                    zorder=6,
                )

    # Side connector lines for sequential waterfall steps
    for i in range(n_bars - 1):
        b_cur = bars[i]
        b_nxt = bars[i + 1]
        if not b_cur.get("is_ref", False) and not b_nxt.get("is_ref", False):
            end_y = b_cur["base"] + b_cur["height"]
            iax.plot(
                [xs[i] + bar_w / 2.0, xs[i + 1] - bar_w / 2.0],
                [end_y, end_y],
                color="#111111",
                linewidth=0.65,
                zorder=4,
            )

    # Far-right reference bars: All-Off (red) and All-Full (green)
    ref_x0 = xs[-1] + 1.02 if n_bars >= 4 else xs[-1] + 0.92
    sw = 0.25 if n_bars >= 5 else (0.23 if n_bars == 4 else 0.20)
    iax.bar(ref_x0, ref_all_off, bottom=0.0, width=sw, color=colors["All-Off"], edgecolor="none", zorder=3)
    iax.bar(ref_x0 + sw * 1.08, ref_all_full, bottom=0.0, width=sw, color=colors["All-Full"], edgecolor="none", zorder=3)

    iax.set_xlim(-0.62, ref_x0 + sw * 2.15)
    iax.set_ylim(0, 440)
    iax.set_yticks([0, 100, 200, 300, 400])
    iax.set_yticklabels(["0", "100", "200", "300", "400"], fontsize=7.9, color="#111111")
    iax.tick_params(axis="y", direction="out", length=2.8, width=0.75, color="#222222", pad=2.5)

    iax.set_xticks(xs)
    iax.set_xticklabels([b["label"] for b in bars], rotation=90, ha="center", va="top", fontsize=7.6, color="#111111")
    iax.tick_params(axis="x", direction="out", length=2.8, width=0.75, color="#222222", pad=2.5)

    iax.set_title("1.7 °C", fontsize=9.0, color="#111111", pad=4)


def main():
    colors = _build_colors()
    panel_bg, legend_bg = _build_panel_bg()

    # Exact GHG price curves (2040, US$/tCO2 vs peak GSAT °C)
    ghg_all_off = [
        (1.688, 424), (1.718, 353), (1.785, 300), (1.855, 205),
        (2.008, 126), (2.075, 91), (2.165, 71), (2.355, 53), (2.685, 25),
    ]
    ghg_ref = [
        (1.655, 424), (1.675, 353), (1.686, 298), (1.710, 205),
        (1.815, 125), (1.890, 90), (1.985, 70), (2.195, 52), (2.580, 25),
    ]
    ghg_all_full = [
        (1.612, 424), (1.622, 353), (1.630, 299), (1.658, 205),
        (1.699, 125), (1.730, 91), (1.845, 70), (2.105, 52), (2.540, 25),
    ]

    # Panel c: Bioenergy
    ghg_bio_off = [
        (1.658, 424), (1.676, 353), (1.695, 299), (1.732, 205),
        (1.855, 125), (1.945, 91), (2.065, 70), (2.295, 52), (2.630, 25),
    ]
    ghg_bio_100 = [
        (1.646, 424), (1.657, 353), (1.668, 299), (1.689, 205),
        (1.748, 125), (1.825, 91), (1.958, 70), (2.172, 52), (2.565, 25),
    ]
    ghg_bio_150 = [
        (1.638, 424), (1.648, 353), (1.659, 299), (1.686, 205),
        (1.742, 125), (1.812, 91), (1.944, 70), (2.164, 52), (2.559, 25),
    ]
    ghg_bio_max = [
        (1.628, 424), (1.638, 353), (1.648, 299), (1.681, 205),
        (1.734, 125), (1.800, 91), (1.928, 70), (2.154, 52), (2.554, 25),
    ]

    # Panel d: Protection and restoration
    ghg_esp_off = [
        (1.662, 424), (1.679, 353), (1.693, 299), (1.726, 205),
        (1.835, 125), (1.912, 91), (2.012, 70), (2.215, 52), (2.592, 25),
    ]
    ghg_esp_full = [
        (1.638, 424), (1.650, 353), (1.662, 299), (1.692, 205),
        (1.765, 125), (1.842, 91), (1.938, 70), (2.155, 52), (2.555, 25),
    ]
    ghg_esp_ar = [
        (1.622, 424), (1.633, 353), (1.644, 299), (1.675, 205),
        (1.740, 125), (1.805, 91), (1.910, 70), (2.130, 52), (2.548, 25),
    ]

    # Panel e: Non-CO2 mitigation
    ghg_nco2_off = [
        (1.675, 424), (1.695, 353), (1.716, 299), (1.765, 205),
        (1.908, 125), (1.995, 91), (2.095, 70), (2.295, 52), (2.635, 25),
    ]
    ghg_nco2_full = [
        (1.640, 424), (1.652, 353), (1.664, 299), (1.698, 205),
        (1.778, 125), (1.840, 91), (1.950, 70), (2.165, 52), (2.565, 25),
    ]

    # Panel b: Absolute consumption loss (trillion US$ vs peak GSAT °C)
    loss_all_off = [
        (1.688, 72.0), (1.718, 58.2), (1.785, 49.0), (1.855, 39.5),
        (2.008, 22.8), (2.075, 16.5), (2.165, 11.4), (2.355, 6.7), (2.685, 2.5),
    ]
    loss_ref = [
        (1.655, 59.5), (1.675, 49.0), (1.686, 41.0), (1.710, 31.0),
        (1.815, 20.6), (1.890, 14.8), (1.985, 10.6), (2.195, 5.2), (2.580, 0.2),
    ]
    loss_all_full = [
        (1.612, 55.5), (1.622, 48.2), (1.630, 42.3), (1.658, 32.0),
        (1.699, 24.3), (1.730, 17.5), (1.845, 11.0), (2.105, 5.2), (2.540, 0.1),
    ]

    # Labels (Chinese-localized & domain-desensitized; mathtext CO$_2$ avoids missing YaHei subscript glyph)
    lbl = {
        "All-Off": "全关情景",
        "Reference": "基准情景",
        "All-Full": "全开情景",
        "Bio-Off": "生物能-关",
        "Bio-100": "生物能-100",
        "Bio-150": "生物能-150",
        "Bio-Max": "生物能-最大",
        "ESP-Off": "保护修复-关",
        "ESP-Full": "保护修复-全",
        "ESP-Full+AR": "保护修复-增汇",
        "NonCO2-Off": "非CO$_2$-关",
        "NonCO2-Full": "非CO$_2$-全",
    }

    # Exact aspect ratio matching reference 1802x1749 (AR = 1.0303)
    fig = plt.figure(figsize=(10.30, 10.00), dpi=240, facecolor="#FFFFFF")

    # ── Panel positions ─────────────────────────────────────────────
    pos_a = [0.068, 0.605, 0.376, 0.365]
    pos_b = [0.576, 0.605, 0.356, 0.365]
    pos_c = [0.068, 0.145, 0.278, 0.335]
    pos_d = [0.366, 0.145, 0.278, 0.335]
    pos_e = [0.664, 0.145, 0.278, 0.335]

    # ── Panel a ─────────────────────────────────────────────────────
    ax_a = fig.add_axes(pos_a)
    _setup_curve_ax(ax_a, panel_bg, show_left=True, show_right=False, ylim=(10, 440))
    ax_a.set_yticks([100, 200, 300, 400])
    ax_a.set_yticklabels(["100", "200", "300", "400"], fontsize=9.8, color="#111111")
    ax_a.set_ylabel("2040年碳价 (美元/吨CO$_2$)", fontsize=10.8, color="#111111", labelpad=6)

    _plot_curve(ax_a, ghg_all_off, colors["All-Off"], label=lbl["All-Off"], zorder=4)
    _plot_curve(ax_a, ghg_ref, colors["Reference"], label=lbl["Reference"], zorder=5)
    _plot_curve(ax_a, ghg_all_full, colors["All-Full"], label=lbl["All-Full"], zorder=4)

    # Thick vertical arrow at 1.7 °C (124 -> 398)
    ax_a.annotate(
        "",
        xy=(1.70, 398),
        xytext=(1.70, 124),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.62", lw=3.8, color="#010101", shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax_a.text(
        2.19,
        214,
        "+222% 至 398 美元/吨CO$_2$",
        ha="center",
        va="center",
        fontsize=9.6,
        color="#111111",
        bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.22", facecolor="#FFFFFF", edgecolor="#222222", linewidth=0.95),
        zorder=7,
    )

    leg_a = ax_a.legend(
        title="综合策略组合",
        loc="upper right",
        bbox_to_anchor=(0.88, 0.90),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=1.0,
        fontsize=9.6,
        title_fontsize=10.5,
        handlelength=1.8,
        labelspacing=0.45,
        borderpad=0.72,
    )
    leg_a._legend_box.align = "left"

    # ── Panel b ─────────────────────────────────────────────────────
    ax_b = fig.add_axes(pos_b)
    _setup_curve_ax(ax_b, panel_bg, show_left=True, show_right=False, ylim=(-3.5, 76.0))
    ax_b.set_yticks([0, 20, 40, 60])
    ax_b.set_yticklabels(["0", "20", "40", "60"], fontsize=9.8, color="#111111")
    ax_b.set_ylabel("绝对消费损失 (万亿美元)", fontsize=10.8, color="#111111", labelpad=6)

    ax_b_r = ax_b.twinx()
    ax_b_r.set_ylim(-3.5 / 18.8, 76.0 / 18.8)
    ax_b_r.set_yticks([0, 1, 2, 3])
    ax_b_r.set_yticklabels(["0", "1", "2", "3"], fontsize=9.8, color="#111111")
    ax_b_r.tick_params(axis="y", direction="out", length=3.8, width=0.85, color="#222222", pad=4)
    ax_b_r.spines["top"].set_visible(False)
    ax_b_r.spines["left"].set_visible(False)
    ax_b_r.spines["bottom"].set_visible(False)
    ax_b_r.spines["right"].set_visible(True)
    ax_b_r.spines["right"].set_color("#222222")
    ax_b_r.spines["right"].set_linewidth(0.85)
    ax_b_r.set_ylabel("相对消费损失 (%)", fontsize=10.8, color="#111111", labelpad=14, rotation=270, va="bottom")

    _plot_curve(ax_b, loss_all_off, colors["All-Off"], label=lbl["All-Off"], zorder=4)
    _plot_curve(ax_b, loss_ref, colors["Reference"], label=lbl["Reference"], zorder=5)
    _plot_curve(ax_b, loss_all_full, colors["All-Full"], label=lbl["All-Full"], zorder=4)
    # Distinct 'x' marker at the right tail of Reference near 0
    ax_b.plot([2.580], [0.2], marker="x", color="#010101", markersize=6.2, markeredgewidth=1.25, zorder=6)

    # Thick vertical arrow at 1.7 °C (24.2 -> 67.0)
    ax_b.annotate(
        "",
        xy=(1.70, 67.0),
        xytext=(1.70, 24.2),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.62", lw=3.8, color="#010101", shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax_b.text(
        2.19,
        40.8,
        "+177% 至 67 万亿美元",
        ha="center",
        va="center",
        fontsize=9.6,
        color="#111111",
        bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.22", facecolor="#FFFFFF", edgecolor="#222222", linewidth=0.95),
        zorder=7,
    )

    leg_b = ax_b.legend(
        title="综合策略组合",
        loc="upper right",
        bbox_to_anchor=(0.86, 0.90),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=1.0,
        fontsize=9.6,
        title_fontsize=10.5,
        handlelength=1.8,
        labelspacing=0.45,
        borderpad=0.72,
    )
    leg_b._legend_box.align = "left"

    # ── Panel c: Bioenergy ──────────────────────────────────────────
    bot_xlim = (1.55, 2.77)
    bot_xticks = [1.7, 1.9, 2.1, 2.3, 2.5]
    ax_c = fig.add_axes(pos_c)
    _setup_curve_ax(ax_c, panel_bg, show_left=True, show_right=False, xlim=bot_xlim, xticks=bot_xticks, ylim=(10, 440))
    ax_c.set_yticks([100, 200, 300, 400])
    ax_c.set_yticklabels(["100", "200", "300", "400"], fontsize=9.8, color="#111111")
    ax_c.set_ylabel("2040年碳价 (美元/吨CO$_2$)", fontsize=10.8, color="#111111", labelpad=6)
    ax_c.set_title("生物能源利用", fontsize=11.4, color="#111111", pad=12)
    ax_c.axvline(1.7, color="#A8AAAA", linestyle=(0, (4.5, 3.0)), linewidth=1.25, zorder=1)

    _plot_curve(ax_c, ghg_all_off, colors["All-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=3)
    _plot_curve(ax_c, ghg_bio_off, colors["Bio-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_c, ghg_bio_max, colors["Bio-Max"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_c, ghg_bio_150, colors["Bio-150"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_c, ghg_bio_100, colors["Bio-100"], lw=1.7, ms=5.0, mew=1.0, zorder=5)
    _plot_curve(ax_c, ghg_ref, colors["Reference"], lw=1.75, ms=5.2, mew=1.05, zorder=6)
    _plot_curve(ax_c, ghg_all_full, colors["All-Full"], lw=1.7, ms=5.0, mew=1.0, zorder=5)

    bars_c = [
        {"label": "生物能-关", "base": 240, "height": 40, "color_key": "Bio-Off", "delta_text": "+40", "arrow_dir": "up"},
        {"label": "基准情景", "base": 0, "height": 240, "color_key": "Reference", "is_ref": True},
        {"label": "生物能-100", "base": 240, "height": -58, "color_key": "Bio-100", "delta_text": "-58", "arrow_dir": "down"},
        {"label": "生物能-150", "base": 182, "height": 1, "color_key": "Bio-150", "delta_text": "+1", "arrow_dir": "up", "label_dx": -0.04, "label_dy": 14},
        {"label": "生物能-最大", "base": 183, "height": -3, "color_key": "Bio-Max", "delta_text": "-3", "arrow_dir": "down", "label_dx": 0.08, "label_dy": 14},
    ]
    _draw_waterfall_inset(fig, pos_c, "1.7 °C", bars_c, 398, 124, colors)

    # ── Panel d: Protection and restoration ─────────────────────────
    ax_d = fig.add_axes(pos_d)
    _setup_curve_ax(ax_d, panel_bg, show_left=False, show_right=False, xlim=bot_xlim, xticks=bot_xticks, ylim=(10, 440))
    ax_d.set_title("自然保护与修复", fontsize=11.4, color="#111111", pad=12)
    ax_d.axvline(1.7, color="#A8AAAA", linestyle=(0, (4.5, 3.0)), linewidth=1.25, zorder=1)

    _plot_curve(ax_d, ghg_all_off, colors["All-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=3)
    _plot_curve(ax_d, ghg_esp_off, colors["ESP-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_d, ghg_esp_full, colors["ESP-Full"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_d, ghg_esp_ar, colors["ESP-Full+AR"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_d, ghg_ref, colors["Reference"], lw=1.75, ms=5.2, mew=1.05, zorder=6)
    _plot_curve(ax_d, ghg_all_full, colors["All-Full"], lw=1.7, ms=5.0, mew=1.0, zorder=5)

    bars_d = [
        {"label": "保护修复-关", "base": 240, "height": 33, "color_key": "ESP-Off", "delta_text": "+33", "arrow_dir": "up"},
        {"label": "基准情景", "base": 0, "height": 240, "color_key": "Reference", "is_ref": True},
        {"label": "保护修复-全", "base": 240, "height": -57, "color_key": "ESP-Full", "delta_text": "-57", "arrow_dir": "down"},
        {"label": "保护修复-增汇", "base": 183, "height": -22, "color_key": "ESP-Full+AR", "delta_text": "-22", "arrow_dir": "down"},
    ]
    _draw_waterfall_inset(fig, pos_d, "1.7 °C", bars_d, 398, 124, colors)

    # ── Panel e: Non-CO2 mitigation ─────────────────────────────────
    ax_e = fig.add_axes(pos_e)
    _setup_curve_ax(ax_e, panel_bg, show_left=False, show_right=False, xlim=bot_xlim, xticks=bot_xticks, ylim=(10, 440))
    ax_e.set_title("非CO$_2$减排", fontsize=11.4, color="#111111", pad=12)
    ax_e.axvline(1.7, color="#A8AAAA", linestyle=(0, (4.5, 3.0)), linewidth=1.25, zorder=1)

    _plot_curve(ax_e, ghg_all_off, colors["All-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=3)
    _plot_curve(ax_e, ghg_nco2_off, colors["NonCO2-Off"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_e, ghg_nco2_full, colors["NonCO2-Full"], lw=1.7, ms=5.0, mew=1.0, zorder=4)
    _plot_curve(ax_e, ghg_ref, colors["Reference"], lw=1.75, ms=5.2, mew=1.05, zorder=6)
    _plot_curve(ax_e, ghg_all_full, colors["All-Full"], lw=1.7, ms=5.0, mew=1.0, zorder=5)

    bars_e = [
        {"label": "非CO$_2$-关", "base": 240, "height": 97, "color_key": "NonCO2-Off", "delta_text": "+97", "arrow_dir": "up"},
        {"label": "基准情景", "base": 0, "height": 240, "color_key": "Reference", "is_ref": True},
        {"label": "非CO$_2$-全", "base": 240, "height": -41, "color_key": "NonCO2-Full", "delta_text": "-41", "arrow_dir": "down"},
    ]
    _draw_waterfall_inset(fig, pos_e, "1.7 °C", bars_e, 398, 124, colors)

    # ── Panel letters a–e ───────────────────────────────────────────
    fig.text(0.015, 0.978, "a", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.515, 0.978, "b", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.015, 0.515, "c", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.352, 0.515, "d", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.650, 0.515, "e", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")

    # ── Bottom shared legend strip (2 rows x 6 cols) ────────────────
    leg_ax = fig.add_axes([0.088, 0.012, 0.854, 0.068])
    leg_ax.set_facecolor(legend_bg)
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])
    for sp in leg_ax.spines.values():
        sp.set_visible(False)

    leg_items = [
        # (col_x, row_y, key)
        (0.018, 0.72, "All-Off"),
        (0.018, 0.27, "Reference"),
        (0.172, 0.72, "All-Full"),
        (0.172, 0.27, "Bio-Off"),
        (0.326, 0.72, "Bio-100"),
        (0.326, 0.27, "Bio-150"),
        (0.484, 0.72, "Bio-Max"),
        (0.484, 0.27, "ESP-Off"),
        (0.650, 0.72, "ESP-Full"),
        (0.650, 0.27, "ESP-Full+AR"),
        (0.832, 0.72, "NonCO2-Off"),
        (0.832, 0.27, "NonCO2-Full"),
    ]
    for lx, ly, key in leg_items:
        leg_ax.plot([lx, lx + 0.036], [ly, ly], color=colors[key], linewidth=2.1, solid_capstyle="butt")
        leg_ax.text(lx + 0.046, ly, lbl[key], ha="left", va="center", fontsize=9.1, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
