"""1:1 Replicated Scientific Figure: d00010
Multi-strategy optimization waterfall plot with group threshold lines, status tip markers,
and stepped dashed callout arrows (Nature Medicine style).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Return exact Nature Medicine sampled palette by default, or live NewMathAgent theme via env."""
    use_env_palette = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_env_palette:
        pal = get_palette("auto")
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        return {
            "grp_pos": pal[0],
            "grp_neg": pal[1],
            "dot_es": pal[2],
            "dot_st": pal[3] if len(pal) > 3 else "#E5A122",
            "dot_dg": pal[0],
            "ref_line": "#1F2937",
            "ink": "#111111",
        }
    return {
        "grp_pos": "#E12435",   # sampled primary crimson
        "grp_neg": "#314289",   # sampled deep royal navy
        "dot_es": "#136F3A",    # crisp emerald green (significant improvement)
        "dot_st": "#F3A712",    # warm amber gold (stable)
        "dot_dg": "#E12435",    # vivid crimson (regression / degradation)
        "ref_line": "#1A1A1A",
        "ink": "#111111",
    }


def _build_waterfall_data() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Construct ~100 sorted bars faithfully reproducing the original waterfall silhouette."""
    # Positive tail -> plateau -> gentle negative slope -> steep -100% drop (99 bars total)
    pos_vals = [
        70.0, 45.0, 44.5, 33.5, 32.0, 30.0, 29.5, 26.0, 22.0, 19.0,
        18.2, 17.5, 16.5, 15.8, 15.5, 14.2, 12.0, 9.5, 8.8, 7.2,
        6.0, 5.2, 4.8, 1.5,
    ]
    zero_vals = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    neg_vals = [
        -0.5, -1.0, -1.5, -2.2, -3.5, -3.8, -4.0, -4.2, -5.0, -6.5,
        -7.2, -8.5, -9.2, -9.8, -10.0, -10.2, -10.4, -10.6, -10.8, -11.0,
        -11.2, -11.8, -12.8, -13.2, -13.8, -14.8, -15.2, -15.8, -16.2, -17.0,
        -18.8, -20.8, -21.6, -22.2, -22.8, -24.0, -24.8, -25.0, -25.4, -27.0,
        -28.0, -29.0, -30.2, -31.2, -32.8, -33.2, -33.6, -34.0, -34.5, -37.2,
        -38.5, -40.8, -44.2, -48.5, -51.2, -52.5, -53.2, -62.5, -64.2, -68.2,
        -69.8, -72.0, -75.0, -79.5, -80.5, -83.2, -84.0, -100.0, -100.0, -100.0,
    ]
    values = np.array(pos_vals + zero_vals + neg_vals, dtype=float)
    n = len(values)

    # Group assignment matching original's visually balanced red/blue rhythm
    # (1 = red / high index >= 260, 0 = blue / low index < 260)
    rng = np.random.default_rng(42)
    groups = np.zeros(n, dtype=int)
    pos_pat = [1, 1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0]
    for i, g in enumerate(pos_pat):
        groups[i] = g
    for i in range(len(pos_vals), n - 3):
        groups[i] = int(rng.random() < 0.50)

    # Anchor exact memorable bar runs from original
    # Right tail: red, red, blue, blue, blue (at -100%)
    tail_override = {
        38: 0, 39: 1, 40: 1, 41: 0, 42: 1, 43: 1, 44: 1, 45: 1, 46: 1,
        89: 1, 90: 1, 91: 0, 92: 1, 93: 1,
        94: 0, 95: 0, 96: 1, 97: 1, 98: 0, 99: 0, 100: 0,
    }
    for k, v in tail_override.items():
        if k < n:
            groups[k] = v

    # Ensure last 3 (-100%) are all navy blue, preceding 2 are red, preceding 2 are navy blue
    groups[-3:] = [0, 0, 0]
    groups[-5:-3] = [1, 1]
    groups[-7:-5] = [0, 0]
    groups[-10:-7] = [1, 1, 1]
    groups[-12:-10] = [0, 0]
    groups[-15:-12] = [1, 1, 1]
    # Leftmost highlighted callout bar (index 14, ~+15.5%) is red
    groups[14] = 1
    # Right highlighted callout bar (index -7, ~-80.5%) is blue
    groups[-7] = 0

    # Status dot classification ('dg'=red, 'st'=amber, 'es'=green)
    # Matching exact distribution in original Nature Medicine waterfall plot
    status: list[str] = []
    for i, val in enumerate(values):
        if i <= 8:
            status.append("dg")  # top positive bars
        elif i == 14:
            status.append("dg")  # arrow-highlighted threshold case
        elif val > -30.0:
            # 0% plateau red/orange transition + mostly stable (amber) with isolated regression (red) cases
            if i in (24, 25, 26, 27, 28, 39, 40, 41, 46):
                status.append("dg")
            else:
                status.append("st")
        elif val > -37.0:
            # transition zone near -30% to -37%: amber then green
            if i <= 71:
                status.append("st")
            else:
                status.append("es")
        else:
            # deep reduction zone: green, with 2 amber exceptions around -64% to -69%
            if i in (87, 88, 89):
                status.append("st")
            else:
                status.append("es")

    return values, groups, status


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    values, groups, status = _build_waterfall_data()
    n = len(values)
    x = np.arange(n)

    # Exact original aspect ratio: 1839 / 851 = 2.161
    fig = plt.figure(figsize=(11.2, 5.18), facecolor="#FFFFFF")

    # Main waterfall axes leaves clean breathing room for legend above and stepped callouts below
    ax = fig.add_axes([0.095, 0.255, 0.865, 0.605])
    ax.set_facecolor("#FFFFFF")

    # Only left spine visible (pure Nature Medicine minimalism)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_color(colors["ink"])
    ax.spines["left"].set_linewidth(1.1)

    bar_colors = [colors["grp_pos"] if g == 1 else colors["grp_neg"] for g in groups]
    ax.bar(x, values, width=0.84, color=bar_colors, edgecolor="none", linewidth=0.0, zorder=2)

    # Horizontal dashed reference thresholds at +20% and -30% (drawn on top of bars like original)
    ax.plot([-0.7, n - 0.15], [20.0, 20.0], linestyle=(0, (4.2, 3.2)), color=colors["ref_line"], lw=1.25, zorder=3)
    ax.plot([-0.7, n - 0.15], [-30.0, -30.0], linestyle=(0, (4.2, 3.2)), color=colors["ref_line"], lw=1.25, zorder=3)

    # Status marker dots right at each bar tip
    dot_color_map = {
        "es": colors["dot_es"],
        "st": colors["dot_st"],
        "dg": colors["dot_dg"],
    }
    for i, (val, st) in enumerate(zip(values, status)):
        if val > 0.5:
            dy = val + 5.0
        elif val < -0.5:
            dy = val - 5.2
        else:
            dy = 0.0
        ax.scatter([x[i]], [dy], s=14.5, color=dot_color_map[st], edgecolor="none", zorder=5, clip_on=False)

    # Axis limits & ticks
    ax.set_xlim(-1.1, n + 0.2)
    ax.set_ylim(-112.0, 82.0)
    ax.set_xticks([])
    ax.set_yticks([-100, -80, -60, -40, -20, 0, 20, 40, 60, 80])
    ax.set_yticklabels(["−100", "−80", "−60", "−40", "−20", "0", "20", "40", "60", "80"],
                       fontsize=10.5, color=colors["ink"])
    ax.tick_params(axis="y", length=4.2, width=1.0, pad=5.0, colors=colors["ink"])
    ax.set_ylabel("相对基线最佳变化率 (%)", fontsize=12.0, labelpad=10.0, color=colors["ink"])

    # Panel letter (bold lowercase 'c' matching Nature Medicine)
    fig.text(0.036, 0.905, "c", fontsize=17.5, fontweight="bold", ha="left", va="center", color=colors["ink"])

    # Single-row horizontal legend centered above plot
    legend_handles = [
        mpatches.Patch(facecolor=colors["grp_pos"], edgecolor="none", label="高响应组：指标 ≥ 260"),
        mpatches.Patch(facecolor=colors["grp_neg"], edgecolor="none", label="低响应组：指标 < 260"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["dot_es"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=5.8, label="显效"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["dot_st"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=5.8, label="稳定"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["dot_dg"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=5.8, label="恶化"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.515, 0.910),
        ncol=5,
        frameon=False,
        fontsize=10.8,
        handlelength=1.1,
        handleheight=1.1,
        handletextpad=0.45,
        columnspacing=1.55,
    )

    # Convert selected bar x-coordinates into figure coords for crisp stepped dashed callout arrows
    def _data_to_fig(dx: float, dy: float) -> tuple[float, float]:
        disp = ax.transData.transform((dx, dy))
        return tuple(fig.transFigure.inverted().transform(disp))

    # Overlay full-figure transparent annotation axis for crisp arrows & labels
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.axis("off")

    # 1) Left short downward solid arrow right above bar 14 (+15.5%)
    lx_top, ly_tip = _data_to_fig(14.0, 26.5)
    lx_top2, ly_start = _data_to_fig(14.0, 39.5)
    ov.add_patch(FancyArrowPatch((lx_top2, ly_start), (lx_top, ly_tip),
                                 arrowstyle="-|>,head_length=5.0,head_width=3.2",
                                 color=colors["ink"], lw=1.45, mutation_scale=1.0))

    # 2) Left stepped dashed callout arrow descending from bar 14 (y=0) -> right -> down
    x_l0, y_l0 = _data_to_fig(14.0, 0.0)
    x_l1, y_l1 = _data_to_fig(24.5, -128.0)
    y_bot_arrow = 0.072
    ov.plot([x_l0, x_l0, x_l1], [y_l0, y_l1, y_l1],
            linestyle=(0, (3.2, 2.5)), color=colors["ink"], lw=1.65)
    ov.add_patch(FancyArrowPatch((x_l1, y_l1), (x_l1, y_bot_arrow),
                                 arrowstyle="-|>,head_length=5.8,head_width=3.5",
                                 linestyle=(0, (3.2, 2.5)), color=colors["ink"], lw=1.65, mutation_scale=1.0))
    ov.text(x_l1, 0.045, "典型样本甲（临界上升）", fontsize=8.8, ha="center", va="center", color="#374151")

    # 3) Right stepped dashed double-headed callout arrow: down at bar 72 <-> up under bar -7 (-80.5%)
    idx_r_bar = n - 7
    idx_r_drop = n - 27
    x_r_up, y_r_up = _data_to_fig(idx_r_bar, -89.5)
    x_r_dn, _ = _data_to_fig(idx_r_drop, 0.0)
    y_r_mid = y_l1

    # horizontal dashed spine
    ov.plot([x_r_dn, x_r_up], [y_r_mid, y_r_mid],
            linestyle=(0, (3.2, 2.5)), color=colors["ink"], lw=1.65)
    # downward arrowhead on left end
    ov.add_patch(FancyArrowPatch((x_r_dn, y_r_mid), (x_r_dn, y_bot_arrow),
                                 arrowstyle="-|>,head_length=5.8,head_width=3.5",
                                 linestyle=(0, (3.2, 2.5)), color=colors["ink"], lw=1.65, mutation_scale=1.0))
    # upward arrowhead on right end pointing beneath blue bar
    ov.add_patch(FancyArrowPatch((x_r_up, y_r_mid), (x_r_up, y_r_up),
                                 arrowstyle="-|>,head_length=5.8,head_width=3.5",
                                 linestyle=(0, (3.2, 2.5)), color=colors["ink"], lw=1.65, mutation_scale=1.0))
    ov.text(x_r_dn, 0.045, "典型样本乙（显著收敛）", fontsize=8.8, ha="center", va="center", color="#374151")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00010.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
