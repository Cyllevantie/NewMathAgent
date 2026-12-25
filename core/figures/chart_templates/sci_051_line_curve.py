# -*- coding: utf-8 -*-
"""1:1 replication of Nature figure lib1_04410_p06 (d00051):
双联双纵轴器件长期稳定性与效率衰减对比曲线。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.ticker import FixedLocator, MultipleLocator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette


def _setup_rcparams() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["font.size"] = 12


def _resolve_colors() -> tuple[str, str, str, str, str]:
    """Return (c_red, c_green, c_orange, c_blue, c_badge).
    Defaults strictly to exact colors sampled from original figure.
    Switches dynamically when NMA_FIG_PALETTE or NMA_FIG_CUSTOM_COLORS is set.
    """
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        # Guarantee 4 distinct colors
        while len(pal) < 4:
            pal.extend(pal)
        return pal[0], pal[2], pal[4 % len(pal)], pal[3 % len(pal)], pal[3 % len(pal)]
    return "#E31A1C", "#B2DF8A", "#FDBF6F", "#1F78B4", "#2A7DCA"


def _smooth_noise(rng: np.random.Generator, n: int, scale: float, win: int = 9) -> np.ndarray:
    raw = rng.normal(0.0, 1.0, size=n + win)
    kernel = np.hanning(win + 2)[1:-1]
    kernel /= kernel.sum()
    smoothed = np.convolve(raw, kernel, mode="valid")[:n]
    # Add tiny slow drift ripple matching real MPP tracker micro-oscillation
    t_norm = np.linspace(0.0, 1.0, n)
    ripple = (
        0.35 * np.sin(2.0 * np.pi * 6.5 * t_norm + 0.4)
        + 0.22 * np.sin(2.0 * np.pi * 14.0 * t_norm + 1.3)
        + 0.15 * np.sin(2.0 * np.pi * 23.0 * t_norm + 2.1)
    )
    return scale * (0.55 * smoothed + 0.45 * ripple)


def _generate_data() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20260441)
    t = np.linspace(0.0, 300.0, 601)

    # Top-left: Steady-state efficiency η_s (%) — starts ~11.4%, rapid rise to ~22.1%, plateaus at 22.97%
    eff_base = (
        22.97
        - 10.65 * np.exp(-t / 2.6)
        - 0.92 * np.exp(-t / 62.0)
    )
    # Subtle realistic tracker step near t=20 s
    eff_step = -0.18 * (1.0 / (1.0 + np.exp((t - 18.0) / 1.8))) * (1.0 - np.exp(-t / 3.0))
    eff_noise = _smooth_noise(rng, len(t), 0.12, win=11) * (0.25 + 0.75 * np.clip(t / 25.0, 0.0, 1.0))
    eff = np.clip(eff_base + eff_step + eff_noise, 10.5, 23.4)
    eff[0] = 11.4

    # Top-right: Maximum output power P_max (W) — starts ~3.0 W, rapid rise to ~5.95 W
    pmax_base = (
        5.96
        - 2.68 * np.exp(-t / 2.6)
        - 0.25 * np.exp(-t / 58.0)
    )
    pmax_step = -0.05 * (1.0 / (1.0 + np.exp((t - 18.0) / 1.8))) * (1.0 - np.exp(-t / 3.0))
    pmax_noise = _smooth_noise(rng, len(t), 0.030, win=11) * (0.25 + 0.75 * np.clip(t / 25.0, 0.0, 1.0))
    pmax = np.clip(pmax_base + pmax_step + pmax_noise, 2.7, 6.2)
    pmax[0] = 3.02

    # Bottom-left (inverted): V_mpp (V) — starts ~7.45 V, subtle transient shoulder near t=12 s, settles at ~7.72 V
    vmpp_base = 7.72 - 0.19 * np.exp(-t / 32.0) - 0.18 * np.exp(-((t - 11.0) / 6.5) ** 2) * (1.0 - np.exp(-t / 2.5))
    vmpp_step = -0.11 * (1.0 / (1.0 + np.exp((t - 20.0) / 1.5))) * (1.0 - np.exp(-t / 4.0))
    vmpp_noise = _smooth_noise(rng, len(t), 0.075, win=11) * (0.3 + 0.7 * np.clip(t / 20.0, 0.0, 1.0))
    vmpp = np.clip(vmpp_base + vmpp_step + vmpp_noise, 7.0, 8.2)
    vmpp[0] = 7.46

    # Bottom-right (inverted): I_mpp (mA) — starts ~39 mA, rapid rise to ~82.5 mA
    impp_base = (
        82.6
        - 41.8 * np.exp(-t / 2.7)
        - 1.1 * np.exp(-t / 65.0)
    )
    impp_bump = 0.72 * np.exp(-((t - 18.0) / 3.0) ** 2)
    impp_noise = _smooth_noise(rng, len(t), 0.58, win=11) * (0.25 + 0.75 * np.clip(t / 20.0, 0.0, 1.0))
    impp = np.clip(impp_base + impp_bump + impp_noise, 36.0, 85.0)
    impp[0] = 39.0

    return t, eff, pmax, vmpp, impp


def _draw_device_badge(ax: plt.Axes, color: str) -> None:
    """Draw a crisp chamfered-octagon standard cell emblem matching the original top-right icon."""
    # Coordinates in data space of ax_top (x: 0..380, y: 0..32)
    x0, x1 = 332.0, 373.0
    y0, y1 = 17.8, 30.2
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    dx_c = 4.6
    dy_c = 1.65

    # Outer subtle chamfered octagon
    oct_pts = [
        (x0 + dx_c, y1), (x1 - dx_c, y1),
        (x1, y1 - dy_c), (x1, y0 + dy_c),
        (x1 - dx_c, y0), (x0 + dx_c, y0),
        (x0, y0 + dy_c), (x0, y1 - dy_c),
    ]
    ax.add_patch(Polygon(oct_pts, closed=True, facecolor=color, edgecolor="#6C8EB5", linewidth=0.8, zorder=5))

    # Subtle wafer grid lines (silver busbars & thin fingers)
    for xf in (x0 + 8.5, x1 - 8.5):
        ax.plot([xf, xf], [y0 + 0.25, y1 - 0.25], color="#DCEBFF", linewidth=1.2, zorder=6)
    for yf in (y0 + 2.5, y0 + 5.0, y0 + 7.5, y0 + 10.0):
        ax.plot([x0 + 1.0, x1 - 1.0], [yf, yf], color="#A9CCF0", linewidth=0.45, alpha=0.75, zorder=5.5)

    # White tilted diamond center
    dw = 14.5
    dh = 5.45
    diamond_pts = [(cx, cy + dh), (cx + dw, cy), (cx, cy - dh), (cx - dw, cy)]
    ax.add_patch(Polygon(diamond_pts, closed=True, facecolor="#FFFFFF", edgecolor="#1E3A5F", linewidth=0.7, zorder=7))

    # Crisp emblem text inside diamond
    ax.text(
        cx, cy, "标定",
        ha="center", va="center",
        fontsize=7.6, fontweight="bold", color="#1E293B",
        zorder=8,
    )


def _draw_axis_swatch(ax: plt.Axes, x_ax: float, y_ax: float, h_ax: float, color: str) -> None:
    """Draw a crisp short vertical color bar swatch aligned with rotated y-axis label."""
    ax.plot(
        [x_ax, x_ax], [y_ax - h_ax / 2.0, y_ax + h_ax / 2.0],
        color=color, linewidth=2.6, solid_capstyle="butt",
        transform=ax.transAxes, clip_on=False, zorder=10,
    )


def build_figure() -> plt.Figure:
    _setup_rcparams()
    c_red, c_green, c_orange, c_blue, c_badge = _resolve_colors()
    t, eff, pmax, vmpp, impp = _generate_data()

    # Exact aspect ratio 1129 / 622 = 1.815
    fig = plt.figure(figsize=(8.6, 4.74), facecolor="#FFFFFF")

    # Exact relative plot box matching original with balanced breathing margin
    left = 0.148
    width = 0.696
    bot_y = 0.178
    panel_h = 0.348
    ax_bot = fig.add_axes([left, bot_y, width, panel_h], facecolor="#FFFFFF")
    ax_top = fig.add_axes([left, bot_y + panel_h, width, panel_h], sharex=ax_bot, facecolor="#FFFFFF")

    ax_top_r = ax_top.twinx()
    ax_bot_r = ax_bot.twinx()

    # --- Plot curves (thick crisp solid traces matching original) ---
    lw_main = 5.4
    ax_top.plot(t, eff, color=c_red, linewidth=lw_main, solid_capstyle="butt", solid_joinstyle="round", zorder=3)
    ax_top_r.plot(t, pmax, color=c_green, linewidth=lw_main, solid_capstyle="butt", solid_joinstyle="round", zorder=2)

    ax_bot.plot(t, vmpp, color=c_orange, linewidth=lw_main, solid_capstyle="butt", solid_joinstyle="round", zorder=2)
    ax_bot_r.plot(t, impp, color=c_blue, linewidth=lw_main, solid_capstyle="butt", solid_joinstyle="round", zorder=3)

    # --- Axis limits ---
    ax_top.set_xlim(0, 380)
    ax_top.set_ylim(0, 32)
    ax_top_r.set_ylim(0, 14.2)

    ax_bot.set_xlim(0, 380)
    ax_bot.set_ylim(10.7, 0)      # Inverted left axis
    ax_bot_r.set_ylim(92.0, 0)    # Inverted right axis

    # --- Ticks & locators ---
    ax_top.yaxis.set_major_locator(FixedLocator([0, 8, 16, 24]))
    ax_top.yaxis.set_minor_locator(FixedLocator([4, 12, 20, 28]))
    ax_top_r.yaxis.set_major_locator(FixedLocator([0, 5, 10]))
    ax_top_r.yaxis.set_minor_locator(FixedLocator([2.5, 7.5, 12.5]))

    ax_bot.yaxis.set_major_locator(FixedLocator([3, 6, 9]))
    ax_bot.yaxis.set_minor_locator(FixedLocator([1.5, 4.5, 7.5, 10.5]))
    ax_bot_r.yaxis.set_major_locator(FixedLocator([30, 60, 90]))
    ax_bot_r.yaxis.set_minor_locator(FixedLocator([15, 45, 75]))

    ax_bot.xaxis.set_major_locator(FixedLocator([0, 50, 100, 150, 200, 250, 300, 350]))
    ax_bot.xaxis.set_minor_locator(MultipleLocator(25))

    # --- Spine & tick styling ---
    spine_lw = 1.05
    for ax in (ax_top, ax_top_r, ax_bot, ax_bot_r):
        for sp in ax.spines.values():
            sp.set_linewidth(spine_lw)
            sp.set_color("#111111")

    # Hide duplicate ticks on shared middle axis
    ax_top.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_top_r.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_bot.tick_params(axis="x", which="major", direction="out", length=5.0, width=1.05, pad=6, labelsize=12.5, top=False)
    ax_bot.tick_params(axis="x", which="minor", direction="out", length=2.8, width=0.9, top=False)

    # Y ticks strictly outward
    for ax_l in (ax_top, ax_bot):
        ax_l.tick_params(axis="y", which="major", direction="out", length=5.0, width=1.05, pad=5.5, labelsize=12.5, right=False)
        ax_l.tick_params(axis="y", which="minor", direction="out", length=2.8, width=0.9, right=False)
    for ax_r in (ax_top_r, ax_bot_r):
        ax_r.tick_params(axis="y", which="major", direction="out", length=5.0, width=1.05, pad=5.5, labelsize=12.5, left=False)
        ax_r.tick_params(axis="y", which="minor", direction="out", length=2.8, width=0.9, left=False)

    # Remove redundant top/bottom spines where panels kiss cleanly
    ax_top.spines["bottom"].set_linewidth(spine_lw)
    ax_top_r.spines["bottom"].set_linewidth(spine_lw)
    ax_bot.spines["top"].set_visible(False)
    ax_bot_r.spines["top"].set_visible(False)

    # --- Axis labels with crisp matching vertical color bar swatches ---
    ax_bot.set_xlabel("时间 (s)", fontsize=13.5, labelpad=8, color="#111111")

    # Top-left label + red swatch (vertically centered inside top panel)
    _draw_axis_swatch(ax_top, -0.132, 0.125, 0.115, c_red)
    ax_top.text(
        -0.132, 0.225, "稳态效率 (%)",
        rotation=90, ha="center", va="bottom",
        fontsize=12.0, color="#111111", transform=ax_top.transAxes,
    )

    # Top-right label + green swatch
    _draw_axis_swatch(ax_top_r, 1.132, 0.215, 0.115, c_green)
    ax_top_r.text(
        1.132, 0.315, r"$P_{\mathrm{max}}$ (W)",
        rotation=90, ha="center", va="bottom",
        fontsize=13.0, color="#111111", transform=ax_top_r.transAxes,
    )

    # Bottom-left label + orange swatch
    _draw_axis_swatch(ax_bot, -0.132, 0.205, 0.115, c_orange)
    ax_bot.text(
        -0.132, 0.305, r"$V_{\mathrm{mpp}}$ (V)",
        rotation=90, ha="center", va="bottom",
        fontsize=13.0, color="#111111", transform=ax_bot.transAxes,
    )

    # Bottom-right label + blue swatch
    _draw_axis_swatch(ax_bot_r, 1.132, 0.180, 0.115, c_blue)
    ax_bot_r.text(
        1.132, 0.280, r"$I_{\mathrm{mpp}}$ (mA)",
        rotation=90, ha="center", va="bottom",
        fontsize=13.0, color="#111111", transform=ax_bot_r.transAxes,
    )

    # --- In-panel annotations ---
    ax_top.text(
        175.0, 27.4, "稳态标定: 22.97%",
        ha="center", va="center",
        fontsize=13.0, color="#111111",
    )

    # Top-right standard cell schematic badge
    _draw_device_badge(ax_top, c_badge)

    # Panel label top-left (balanced margin matching original)
    fig.text(
        0.044, 0.892, "a",
        fontsize=18, fontweight="bold", ha="left", va="center", color="#111111",
    )

    # Keep exact full canvas aspect ratio without cropping whitespace asymmetrically
    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00051.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
