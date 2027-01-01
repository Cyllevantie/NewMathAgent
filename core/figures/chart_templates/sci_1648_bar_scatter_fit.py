import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal or has_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.22), cmap(0.78)
    return "#606060", "#FF8080"


def _draw_pair_group(ax, x_center, ctrl_vals, test_vals, c_ctrl, c_test,
                     bar_w=0.22, offset=0.18, dot_size=15, line_lw=0.85,
                     edge_c="#1A1A1A", bar_lw=0.85):
    x_l = x_center - offset
    x_r = x_center + offset
    m_l = float(np.mean(ctrl_vals))
    m_r = float(np.mean(test_vals))

    ax.bar(
        x_l, m_l, width=bar_w, color=c_ctrl, edgecolor=edge_c,
        linewidth=bar_lw, zorder=2, align="center",
    )
    ax.bar(
        x_r, m_r, width=bar_w, color=c_test, edgecolor=edge_c,
        linewidth=bar_lw, zorder=2, align="center",
    )

    for v_l, v_r in zip(ctrl_vals, test_vals):
        ax.plot(
            [x_l, x_r], [v_l, v_r],
            color="#0A0A0A", linewidth=line_lw, zorder=3,
            clip_on=False, solid_capstyle="round",
        )

    ax.scatter(
        np.full_like(ctrl_vals, x_l, dtype=float), ctrl_vals,
        s=dot_size, color="#000000", edgecolors="none", zorder=4, clip_on=False,
    )
    ax.scatter(
        np.full_like(test_vals, x_r, dtype=float), test_vals,
        s=dot_size, color="#000000", edgecolors="none", zorder=4, clip_on=False,
    )


def _draw_sig_bracket(ax, x_center, y_line, text="****", offset=0.18):
    ax.plot(
        [x_center - offset, x_center + offset], [y_line, y_line],
        color="#111111", linewidth=0.9, clip_on=False, zorder=5,
        solid_capstyle="butt",
    )
    ax.text(
        x_center, y_line + 0.002, text,
        ha="center", va="bottom", fontsize=12.5, fontweight="normal",
        color="#000000", clip_on=False, zorder=5,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_ctrl, c_test = _resolve_colors()

    # Paired benchmark observations across three generic operating regimes (n=13 pairs each)
    # Regime 1: 高载态 (mean ctrl ~0.715, mean test ~0.493, p < 1e-4)
    hi_ctrl = np.array([1.000, 0.790, 0.785, 0.750, 0.742, 0.718, 0.708,
                        0.672, 0.665, 0.658, 0.618, 0.608, 0.602])
    hi_test = np.array([0.488, 0.756, 0.562, 0.680, 0.448, 0.578, 0.460,
                        0.418, 0.535, 0.440, 0.352, 0.388, 0.320])

    # Regime 2: 平稳态 (mean ctrl ~0.264, mean test ~0.462, p < 1e-4)
    st_ctrl = np.array([0.000, 0.192, 0.205, 0.242, 0.250, 0.262, 0.305,
                        0.312, 0.335, 0.342, 0.365, 0.382, 0.248])
    st_test = np.array([0.432, 0.240, 0.292, 0.402, 0.525, 0.630, 0.568,
                        0.408, 0.532, 0.398, 0.488, 0.648, 0.442])

    # Regime 3: 瞬态 (right axis 0–0.08; mean ctrl ~0.014, mean test ~0.029)
    tr_ctrl = np.array([0.000, 0.002, 0.001, 0.010, 0.011, 0.014, 0.016,
                        0.019, 0.021, 0.029, 0.031, 0.008, 0.020])
    tr_test = np.array([0.050, 0.054, 0.002, 0.039, 0.028, 0.045, 0.016,
                        0.029, 0.030, 0.026, 0.028, 0.005, 0.027])

    fig = plt.figure(figsize=(4.18, 4.75), facecolor="#FFFFFF")

    # Pixel-matched dual-panel coordinates tuned to original AR (~0.829)
    bottom = 0.242
    height = 0.595
    ax1 = fig.add_axes([0.240, bottom, 0.295, height])
    ax2 = fig.add_axes([0.595, bottom, 0.153, height])

    bar_w = 0.215
    offset = 0.185

    # Left panel (2 regimes)
    _draw_pair_group(ax1, 0.0, hi_ctrl, hi_test, c_ctrl, c_test,
                     bar_w=bar_w, offset=offset, dot_size=14, line_lw=0.80)
    _draw_pair_group(ax1, 1.0, st_ctrl, st_test, c_ctrl, c_test,
                     bar_w=bar_w, offset=offset, dot_size=14, line_lw=0.80)
    _draw_sig_bracket(ax1, 0.0, 1.045, text="****", offset=offset)
    _draw_sig_bracket(ax1, 1.0, 0.710, text="****", offset=offset)

    ax1.set_xlim(-0.44, 1.44)
    ax1.set_ylim(0.0, 1.00)
    ax1.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax1.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=13.5, color="#000000")
    ax1.set_xticks([0.0, 1.0])
    ax1.set_xticklabels(
        ["高载态", "平稳态"],
        fontsize=13.0, color="#000000", rotation=45, ha="right", rotation_mode="anchor",
    )
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(1.05)
    ax1.spines["bottom"].set_linewidth(1.05)
    ax1.spines["left"].set_color("#111111")
    ax1.spines["bottom"].set_color("#111111")
    ax1.tick_params(axis="y", direction="out", length=6.5, width=1.05, pad=5, colors="#111111")
    ax1.tick_params(axis="x", direction="out", length=6.5, width=1.05, pad=5, colors="#111111")
    ax1.set_facecolor("#FFFFFF")

    # Right panel (1 regime, scaled 0–0.08)
    _draw_pair_group(ax2, 0.0, tr_ctrl, tr_test, c_ctrl, c_test,
                     bar_w=bar_w, offset=offset, dot_size=14, line_lw=0.80)

    ax2.set_xlim(-0.48, 0.48)
    ax2.set_ylim(0.0, 0.08)
    ax2.yaxis.tick_right()
    ax2.set_yticks([0.0, 0.02, 0.04, 0.06, 0.08])
    ax2.set_yticklabels(["0", "0.02", "0.04", "0.06", "0.08"], fontsize=13.5, color="#000000")
    ax2.set_xticks([0.0])
    ax2.set_xticklabels(
        ["瞬态"],
        fontsize=13.0, color="#000000", rotation=45, ha="right", rotation_mode="anchor",
    )
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_linewidth(1.05)
    ax2.spines["bottom"].set_linewidth(1.05)
    ax2.spines["right"].set_color("#111111")
    ax2.spines["bottom"].set_color("#111111")
    ax2.tick_params(axis="y", direction="out", length=6.5, width=1.05, pad=5, colors="#111111")
    ax2.tick_params(axis="x", direction="out", length=6.5, width=1.05, pad=5, colors="#111111")
    ax2.set_facecolor("#FFFFFF")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
