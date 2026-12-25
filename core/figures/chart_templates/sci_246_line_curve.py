import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Rectangle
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


def _resolve_colors():
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        pot_color = pal[0]
        dep_color = pal[1]
        conn_color = pal[0]
        conn_alpha = 0.55
    else:
        pot_color = "#7D946B"
        dep_color = "#946B7D"
        conn_color = "#B2BEAA"
        conn_alpha = 0.90

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        use_cmap = True
    else:
        cmap = None
        use_cmap = False

    return pot_color, dep_color, conn_color, conn_alpha, cmap, use_cmap


def _draw_square_pulses(
    ax,
    x_start,
    step_w,
    high_w,
    y_base,
    y_amp,
    color,
    dots_x_gap,
    lw=1.45,
):
    """Draw 3 square pulses + ellipsis + 1 square pulse.

    For positive pulses: y_amp > 0. For negative pulses: y_amp < 0.
    Returns key x-coordinates for annotation arrows.
    """
    xs = [x_start, x_start + step_w * 0.45]
    ys = [y_base, y_base]
    cur_x = xs[-1]

    pulse_edges = []
    for _ in range(3):
        x0 = cur_x
        x1 = x0 + high_w
        xs.extend([x0, x1, x1])
        ys.extend([y_base + y_amp, y_base + y_amp, y_base])
        pulse_edges.append((x0, x1))
        cur_x = x1 + step_w
        xs.append(cur_x)
        ys.append(y_base)

    # First segment before ellipsis
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter", zorder=4)

    # Ellipsis dots
    dots_x0 = cur_x + dots_x_gap * 0.15
    dots_x1 = cur_x + dots_x_gap * 0.85
    dx_dots = np.linspace(dots_x0, dots_x1, 3)
    ax.plot(dx_dots, np.full(3, y_base + y_amp * 0.52), ls="none", marker="o", ms=1.35, color=color, zorder=4)

    # Fourth pulse after ellipsis
    p4_start = cur_x + dots_x_gap
    x4_0 = p4_start + step_w * 0.32
    x4_1 = x4_0 + high_w
    x4_end = x4_1 + step_w * 0.55
    ax.plot(
        [p4_start, x4_0, x4_0, x4_1, x4_1, x4_end],
        [y_base, y_base, y_base + y_amp, y_base + y_amp, y_base, y_base],
        color=color,
        lw=lw,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        zorder=4,
    )
    pulse_edges.append((x4_0, x4_1))
    return pulse_edges, x4_end


def _draw_width_arrows(ax, x_left, x_right, y_level, arrow_len=1450.0):
    kw = dict(
        arrowstyle="-|>,head_length=0.42,head_width=0.22",
        color="#111111",
        lw=1.15,
        mutation_scale=9.5,
        shrinkA=0,
        shrinkB=0,
    )
    ax.annotate("", xy=(x_left, y_level), xytext=(x_left - arrow_len, y_level), arrowprops=kw, zorder=5)
    ax.annotate("", xy=(x_right, y_level), xytext=(x_right + arrow_len, y_level), arrowprops=kw, zorder=5)


def _draw_height_arrows(ax, x_pos, y_low, y_high, arrow_len=0.33):
    kw = dict(
        arrowstyle="-|>,head_length=0.42,head_width=0.22",
        color="#111111",
        lw=1.15,
        mutation_scale=9.5,
        shrinkA=0,
        shrinkB=0,
    )
    ax.annotate("", xy=(x_pos, y_low), xytext=(x_pos, y_low - arrow_len), arrowprops=kw, zorder=5)
    ax.annotate("", xy=(x_pos, y_high), xytext=(x_pos, y_high + arrow_len), arrowprops=kw, zorder=5)


def build_figure(out_png: Path):
    pot_color, dep_color, conn_color, conn_alpha, cmap, use_cmap = _resolve_colors()

    fig = plt.figure(figsize=(4.96, 6.47), facecolor="#FFFFFF")

    # Main axis positioned to mirror reference proportions (ar=0.767)
    ax = fig.add_axes([0.197, 0.158, 0.640, 0.562])
    ax.set_facecolor("none")
    ax.set_zorder(2)

    # Synthetic conductance trajectory: 16,500 potentiation + 16,500 depression pulses
    n_half = 16500
    x_pot = np.linspace(0, n_half, 600)
    x_dep = np.linspace(n_half, 2 * n_half, 600)
    y_peak = 5.915
    # Very slight realistic nonlinearity, virtually straight like the reference
    y_pot = y_peak * (x_pot / n_half) ** 0.992
    y_dep = y_peak * (1.0 - (x_dep - n_half) / n_half) ** 1.004

    ax.plot(x_pot, y_pot, color=pot_color, lw=4.15, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax.plot(x_dep, y_dep, color=dep_color, lw=4.15, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    # Zoom box on the potentiation slope around x=9,316
    box_x0, box_w = 8150, 2950
    box_y0, box_h = 3.12, 0.44
    rect = Rectangle(
        (box_x0, box_y0),
        box_w,
        box_h,
        fill=False,
        edgecolor=pot_color,
        lw=1.35,
        zorder=5,
    )
    ax.add_patch(rect)

    # Main axis formatting
    ax.set_xlim(-950, 35500)
    ax.set_ylim(0.0, 6.18)
    ax.set_xticks([0, 16500, 33000])
    ax.set_xticklabels(["0", "16,500", "33,000"], fontsize=13.2, color="#000000")
    ax.set_yticks([1, 4])
    ax.set_yticklabels(["1", "4"], fontsize=13.2, color="#000000")
    ax.tick_params(axis="both", direction="out", length=4.8, width=1.45, pad=4.5, colors="#000000")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.set_xlabel("脉冲数量", fontsize=14.0, color="#000000", labelpad=8)
    ax.set_ylabel("电导 ($\\mathrm{S} \\times 10^{-3}$)", fontsize=14.0, color="#000000", labelpad=6)

    # Writing pulses schematic inside the triangle
    ax.text(15200, 1.56, "写入脉冲", ha="center", va="center", fontsize=12.6, color="#000000", zorder=5)

    # Positive pulses (potentiation)
    pos_edges, pos_end = _draw_square_pulses(
        ax,
        x_start=2350,
        step_w=1050,
        high_w=1350,
        y_base=0.44,
        y_amp=0.36,
        color=pot_color,
        dots_x_gap=1650,
        lw=1.45,
    )
    _draw_width_arrows(ax, pos_edges[1][0], pos_edges[1][1], y_level=0.95, arrow_len=1250)
    _draw_height_arrows(ax, pos_end + 600, y_low=0.42, y_high=0.82, arrow_len=0.25)
    ax.text(
        10100,
        1.21,
        "80 ns  900 mV",
        ha="center",
        va="center",
        fontsize=11.4,
        color=pot_color,
        zorder=5,
    )

    # Negative pulses (depression)
    neg_edges, neg_end = _draw_square_pulses(
        ax,
        x_start=16800,
        step_w=1050,
        high_w=1350,
        y_base=0.80,
        y_amp=-0.36,
        color=dep_color,
        dots_x_gap=1650,
        lw=1.45,
    )
    _draw_width_arrows(ax, neg_edges[1][0], neg_edges[1][1], y_level=0.33, arrow_len=1250)
    _draw_height_arrows(ax, neg_end + 650, y_low=0.42, y_high=0.82, arrow_len=0.25)
    ax.text(
        23300,
        1.11,
        "–750 mV",
        ha="center",
        va="center",
        fontsize=11.4,
        color=dep_color,
        zorder=5,
    )
    ax.text(
        0.5 * (neg_edges[1][0] + neg_edges[1][1]),
        0.13,
        "65 ns",
        ha="center",
        va="center",
        fontsize=11.4,
        color=dep_color,
        zorder=5,
    )

    # Legend at upper left
    legend_handles = [
        Line2D([0], [0], color=pot_color, lw=3.8, solid_capstyle="round", label="增强阶段"),
        Line2D([0], [0], color=dep_color, lw=3.8, solid_capstyle="round", label="抑制阶段"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(-0.22, 1.27),
        frameon=False,
        handlelength=1.9,
        handletextpad=0.55,
        labelspacing=0.45,
        fontsize=13.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#000000")

    # Panel label 'b'
    fig.text(0.175, 0.895, "b", fontsize=22, fontweight="bold", color="#000000", va="center", ha="left")

    # Inset axis at upper right showing 55 overlapping cycles in microsiemens
    ax_in = fig.add_axes([0.635, 0.610, 0.278, 0.302])
    ax_in.set_facecolor("#FFFFFF")
    ax_in.set_zorder(3)

    rng = np.random.default_rng(20260417)
    x_in = np.array([9314.0, 9315.0, 9316.0, 9317.0, 9318.0])
    # Base mean curve matching reference values (3,341.06 -> 3,342.29 uS)
    y_mean = np.array([3341.07, 3341.34, 3341.65, 3341.99, 3342.29])
    n_cycles = 55

    tab10 = plt.get_cmap("tab10")
    for i in range(n_cycles):
        offset = rng.normal(0.0, 0.018)
        drift = rng.normal(0.0, 0.008) * (x_in - 9316.0)
        noise = rng.normal(0.0, 0.016, size=x_in.shape)
        y_cyc = y_mean + offset + drift + noise
        if use_cmap:
            c = cmap(0.05 + 0.90 * (i / max(1, n_cycles - 1)))
        else:
            c = tab10(i % 10)
        ax_in.plot(
            x_in,
            y_cyc,
            color=c,
            lw=0.72,
            alpha=0.88,
            marker="o",
            ms=2.3,
            mfc="none",
            mew=0.58,
            zorder=3,
        )

    ax_in.set_xlim(9314.0, 9318.0)
    ax_in.set_ylim(3340.92, 3342.42)
    ax_in.set_yticks([3341.5, 3342.0])
    ax_in.set_yticklabels(["3,341.5", "3,342.0"], fontsize=11.4, color="#000000")
    ax_in.set_xticks([9316, 9318])
    ax_in.set_xticklabels(["9,316", "9,318"], fontsize=11.4, color="#000000", rotation=32, ha="right", rotation_mode="anchor")
    ax_in.tick_params(axis="y", direction="out", length=4.2, width=1.25, pad=3.2, colors=pot_color)
    ax_in.tick_params(axis="x", direction="out", length=4.2, width=1.25, pad=3.8, colors=pot_color)
    for lbl in list(ax_in.get_yticklabels()) + list(ax_in.get_xticklabels()):
        lbl.set_color("#000000")
        lbl.set_bbox(dict(facecolor="#FFFFFF", edgecolor="none", pad=0.75))
        lbl.set_zorder(6)

    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(1.5)
    ax_in.spines["bottom"].set_linewidth(1.5)
    ax_in.spines["left"].set_color(pot_color)
    ax_in.spines["bottom"].set_color(pot_color)

    # Unit label inside upper-left corner of inset
    ax_in.text(
        0.055,
        0.875,
        "$\\mu\\mathrm{S}$",
        transform=ax_in.transAxes,
        fontsize=12.0,
        color="#000000",
        ha="left",
        va="top",
        zorder=5,
    )

    # Dashed zoom connector lines from zoom box right corners to inset corners
    con_top = ConnectionPatch(
        xyA=(box_x0 + box_w, box_y0 + box_h),
        coordsA=ax.transData,
        xyB=(9314.0, 3342.42),
        coordsB=ax_in.transData,
        linestyle=(0, (3.2, 2.0)),
        linewidth=1.35,
        color=conn_color,
        alpha=conn_alpha,
        zorder=0.5,
    )
    con_bot = ConnectionPatch(
        xyA=(box_x0 + box_w, box_y0),
        coordsA=ax.transData,
        xyB=(9318.0, 3340.92),
        coordsB=ax_in.transData,
        linestyle=(0, (3.2, 2.0)),
        linewidth=1.35,
        color=conn_color,
        alpha=conn_alpha,
        zorder=0.5,
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "d00246.png")
    )
    build_figure(out_path)
