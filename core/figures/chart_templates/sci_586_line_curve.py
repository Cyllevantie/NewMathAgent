# -*- coding: utf-8 -*-
"""d00586: 带内插图的多色输出特性曲线 (Nature 1:1 pure-code replication)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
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

# Original 11 curve colors sampled from reference (V_GS from -25 to +25 V)
ORIG_COLORS = {
    -25: "#954C98",
    -20: "#654497",
    -15: "#38469A",
    -10: "#2150A1",
    -5: "#33A2DC",
    0: "#73C3AD",
    5: "#ABCF56",
    10: "#F4E026",
    15: "#F39F14",
    20: "#EA5C19",
    25: "#E62918",
}

VGS_LIST = [-25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25]


def _resolve_colors(vgs_list):
    """Return color dict matching reference by default, or themed palette when requested."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = [ORIG_COLORS[v] for v in vgs_list]
        return {v: pal[i % len(pal)] for i, v in enumerate(vgs_list)}

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.05, 0.95, len(vgs_list))
        return {v: cmap(vals[i]) for i, v in enumerate(vgs_list)}

    return dict(ORIG_COLORS)


def _generate_curves():
    """Generate physically consistent output curves with subtle realistic ripple."""
    rng = np.random.default_rng(2026)
    v_ds = np.linspace(-1.0, 1.0, 41)  # step 0.05 V

    # Positive (+1.0 V) and negative (-1.0 V) endpoint currents (uA / um)
    pos_end = {
        -25: 0.01,
        -20: 0.02,
        -15: 0.04,
        -10: 0.28,
        -5: 1.65,
        0: 3.90,
        5: 6.50,
        10: 9.00,
        15: 11.80,
        20: 14.50,
        25: 17.05,
    }
    neg_end = {
        -25: -0.01,
        -20: -0.02,
        -15: -0.05,
        -10: -0.66,
        -5: -2.48,
        0: -4.78,
        5: -7.30,
        10: -10.00,
        15: -12.95,
        20: -15.55,
        25: -18.50,
    }
    # Slight sublinear curvature on positive side matching reference output curves
    pos_quad = {
        -25: 0.0,
        -20: 0.0,
        -15: 0.0,
        -10: 0.0,
        -5: 0.04,
        0: 0.05,
        5: 0.07,
        10: 0.08,
        15: 0.09,
        20: 0.10,
        25: 0.11,
    }

    curves = {}
    for vgs in VGS_LIST:
        y = np.zeros_like(v_ds)
        pos_mask = v_ds > 0
        neg_mask = v_ds < 0

        vp = v_ds[pos_mask]
        b = pos_quad[vgs]
        yp = pos_end[vgs] * ((1.0 + b) * vp - b * vp**2)

        vn = -v_ds[neg_mask]
        # Nearly linear on negative branch with tiny downward slope increase
        yn = neg_end[vgs] * (0.96 * vn + 0.04 * vn**2)

        if vgs >= -10:
            amp = 0.045 + 0.0018 * max(vgs, 0)
            rip_p = np.convolve(rng.normal(0, amp, yp.size + 2), [0.25, 0.5, 0.25], mode="valid")
            rip_n = np.convolve(rng.normal(0, amp, yn.size + 2), [0.25, 0.5, 0.25], mode="valid")
            # Scale jitter down smoothly near zero so origin remains clean
            yp = yp + rip_p * np.clip(vp / 0.25, 0.0, 1.0)
            yn = yn + rip_n * np.clip(vn / 0.25, 0.0, 1.0)

        y[pos_mask] = yp
        y[neg_mask] = yn
        curves[vgs] = y

    return v_ds, curves


def build_figure():
    colors = _resolve_colors(VGS_LIST)
    v_ds, curves = _generate_curves()

    fig, ax = plt.subplots(figsize=(5.5, 5.91), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.185, right=0.935, bottom=0.145, top=0.925)
    ax.set_facecolor("#FFFFFF")

    # Plot main output curves
    for vgs in VGS_LIST:
        ax.plot(
            v_ds,
            curves[vgs],
            color=colors[vgs],
            linewidth=2.0,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=2 + (vgs + 25) * 0.05,
        )

    # Axes styling (Nature clean open top/right)
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(-20, 20)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax.set_xticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=10.5, color="#111111")
    ax.xaxis.set_minor_locator(ticker.FixedLocator([-0.75, -0.25, 0.25, 0.75]))

    ax.set_yticks([-20, -10, 0, 10, 20])
    ax.set_yticklabels(["−20", "−10", "0", "10", "20"], fontsize=10.5, color="#111111")
    ax.yaxis.set_minor_locator(ticker.FixedLocator([-15, -5, 5, 15]))

    ax.tick_params(axis="both", which="major", direction="out", length=4.8, width=0.9, pad=5, color="#1A1A1A")
    ax.tick_params(axis="both", which="minor", direction="out", length=2.6, width=0.8, color="#1A1A1A")

    ax.set_xlabel(r"偏置电压 $V_{\mathrm{DS}}$ (V)", fontsize=11.5, labelpad=7, color="#111111")
    ax.set_ylabel(r"输出电流 $I_{\mathrm{DS}}$ ($\mu\mathrm{A}\,\mu\mathrm{m}^{-1}$)", fontsize=11.5, labelpad=6, color="#111111")

    # Panel label "b"
    fig.text(
        0.055,
        0.952,
        "b",
        fontsize=15.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    # Custom two-column legend matching exact Nature layout in upper-left whitespace
    left_vgs = [-25, -20, -15, -10, -5, 0]
    right_vgs = [25, 20, 15, 10, 5]

    x_hdr = 0.055
    y_hdr = 0.928
    ax.text(
        x_hdr,
        y_hdr,
        r"控制电压 $V_{\mathrm{GS}}$ (V)",
        transform=ax.transAxes,
        fontsize=10.0,
        color="#111111",
        ha="left",
        va="center",
    )

    y_start = 0.865
    y_step = 0.064
    line_len = 0.102
    text_gap = 0.022

    # Left column: -25 to 0
    for i, vgs in enumerate(left_vgs):
        y_pos = y_start - i * y_step
        ax.plot(
            [x_hdr, x_hdr + line_len],
            [y_pos, y_pos],
            transform=ax.transAxes,
            color=colors[vgs],
            linewidth=1.85,
            solid_capstyle="butt",
            clip_on=False,
        )
        lbl = f"−{abs(vgs)}" if vgs < 0 else "0"
        ax.text(
            x_hdr + line_len + text_gap,
            y_pos,
            lbl,
            transform=ax.transAxes,
            fontsize=10.2,
            color="#111111",
            ha="left",
            va="center",
        )

    # Right column: +25 to +5
    x_right_col = 0.295
    for i, vgs in enumerate(right_vgs):
        y_pos = y_start - i * y_step
        ax.plot(
            [x_right_col, x_right_col + line_len],
            [y_pos, y_pos],
            transform=ax.transAxes,
            color=colors[vgs],
            linewidth=1.85,
            solid_capstyle="butt",
            clip_on=False,
        )
        ax.text(
            x_right_col + line_len + text_gap,
            y_pos,
            f"+{vgs}",
            transform=ax.transAxes,
            fontsize=10.2,
            color="#111111",
            ha="left",
            va="center",
        )

    # Inset log-log plot in lower-right area
    ax_in = ax.inset_axes([0.556, 0.072, 0.394, 0.410])
    ax_in.set_facecolor("#FFFFFF")

    inset_vgs = [25, 20, 15, 10]
    pos_idx = v_ds > 0.001
    v_pos = v_ds[pos_idx]

    # Plot positive-branch points cleanly in log-log space
    for vgs in inset_vgs:
        # Use smooth power-law fit consistent with the main curves for crisp markers
        y_pos = curves[vgs][pos_idx]
        ax_in.loglog(
            v_pos,
            y_pos,
            linestyle="-",
            linewidth=1.55,
            color=colors[vgs],
            marker="o",
            markersize=2.9,
            markerfacecolor="#FFFFFF",
            markeredgecolor=colors[vgs],
            markeredgewidth=0.9,
            zorder=4 - inset_vgs.index(vgs) * 0.1,
        )

    ax_in.set_xlim(0.030, 2.25)
    ax_in.set_ylim(0.27, 30.0)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.85)
    ax_in.spines["bottom"].set_linewidth(0.85)
    ax_in.spines["left"].set_color("#1A1A1A")
    ax_in.spines["bottom"].set_color("#1A1A1A")

    ax_in.set_xticks([0.1, 1.0])
    ax_in.set_xticklabels([r"$10^{-1}$", r"$10^{0}$"], fontsize=9.8, color="#111111")
    ax_in.xaxis.set_minor_locator(ticker.LogLocator(base=10.0, subs=np.arange(2, 10), numticks=20))
    ax_in.xaxis.set_minor_formatter(ticker.NullFormatter())

    ax_in.set_yticks([1.0, 10.0])
    ax_in.set_yticklabels(["1", "10"], fontsize=9.8, color="#111111")
    ax_in.yaxis.set_minor_locator(ticker.LogLocator(base=10.0, subs=np.arange(2, 10), numticks=20))
    ax_in.yaxis.set_minor_formatter(ticker.NullFormatter())

    ax_in.tick_params(axis="both", which="major", direction="out", length=4.0, width=0.85, pad=3.5, color="#1A1A1A")
    ax_in.tick_params(axis="both", which="minor", direction="out", length=2.1, width=0.7, color="#1A1A1A")

    # Inset power-law formula text
    ax_in.text(
        0.10,
        0.86,
        r"$I_{\mathrm{DS}} = V_{\mathrm{DS}}^{\alpha}$" + "\n" + r"$\alpha \approx 1.00$",
        transform=ax_in.transAxes,
        fontsize=9.6,
        color="#111111",
        ha="left",
        va="top",
        linespacing=1.35,
    )

    # Inset custom legend (bottom-right)
    in_x = 0.595
    in_hdr_y = 0.425
    ax_in.text(
        in_x - 0.015,
        in_hdr_y,
        "控制电压 (V)",
        transform=ax_in.transAxes,
        fontsize=8.4,
        color="#111111",
        ha="left",
        va="center",
    )

    in_y0 = 0.335
    in_dy = 0.092
    in_llen = 0.160
    for idx, vgs in enumerate(inset_vgs):
        yp = in_y0 - idx * in_dy
        ax_in.plot(
            [in_x, in_x + in_llen],
            [yp, yp],
            transform=ax_in.transAxes,
            color=colors[vgs],
            linewidth=1.55,
            clip_on=False,
        )
        ax_in.plot(
            [in_x + in_llen * 0.5],
            [yp],
            transform=ax_in.transAxes,
            marker="o",
            markersize=2.8,
            markerfacecolor="#FFFFFF",
            markeredgecolor=colors[vgs],
            markeredgewidth=0.9,
            linestyle="none",
            clip_on=False,
        )
        ax_in.text(
            in_x + in_llen + 0.045,
            yp,
            f"{vgs}",
            transform=ax_in.transAxes,
            fontsize=9.4,
            color="#111111",
            ha="left",
            va="center",
        )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
