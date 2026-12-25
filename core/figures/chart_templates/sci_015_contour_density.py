# -*- coding: utf-8 -*-
"""1:1 Replicated Nature Figure (d00015): 二维参数空间核密度等高线对比图.

Original reference: lib1_00964_m08.png (781 x 510, aspect ratio 1.531)
Track: data (Python / Matplotlib / SciPy)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# Chinese typography & math text settings
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> tuple[str, str]:
    """Use exact original sampled colors by default; switch via NMA env vars."""
    default_high = "#E92C8E"  # Magenta: 新增特征模态
    default_low = "#10A75E"   # Emerald green: 基态 / 对照模态

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        c_high = pal[0]
        c_low = pal[2] if len(pal) > 2 else (pal[1] if len(pal) > 1 else default_low)
        return c_high, c_low
    return default_high, default_low


def _gauss2d(
    xx: np.ndarray,
    yy: np.ndarray,
    mx: float,
    my: float,
    sx: float,
    sy: float,
    rho: float = 0.0,
    amp: float = 1.0,
) -> np.ndarray:
    """Evaluate a rotated 2D Gaussian component."""
    dx = (xx - mx) / sx
    dy = (yy - my) / sy
    denom = 1.0 - rho * rho
    z = (dx * dx - 2.0 * rho * dx * dy + dy * dy) / (2.0 * denom)
    return amp * np.exp(-z)


def _build_density_fields(
    x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize smooth bivariate KDE density surfaces matching the original contours."""
    xx, yy = np.meshgrid(x, y)

    # Left panel — upper diagonal kidney/banana mode (magenta)
    # Outermost spans x in [3, 25.2], y in [-47.2, -5.5]
    z_magenta = (
        _gauss2d(xx, yy, 11.8, -19.2, 4.4, 5.2, rho=-0.78, amp=0.98)
        + _gauss2d(xx, yy, 6.7, -11.5, 2.5, 3.8, rho=-0.52, amp=0.56)
        + _gauss2d(xx, yy, 16.2, -24.0, 3.0, 4.8, rho=-0.70, amp=0.66)
        + _gauss2d(xx, yy, 19.6, -32.5, 3.8, 7.8, rho=-0.25, amp=0.33)
        + _gauss2d(xx, yy, 20.4, -40.5, 2.9, 4.8, rho=0.15, amp=0.14)
        + _gauss2d(xx, yy, 18.8, -21.0, 3.6, 5.6, rho=-0.40, amp=0.22)
    )
    z_magenta = np.clip(z_magenta, 0.0, None)

    # Left panel — lower-left flattened dome with prominent right shoulder (solid green)
    # Single unimodal core with smooth rightward shoulder extending to x=22.2
    z_green_left = (
        _gauss2d(xx, yy, 4.0, -69.2, 3.8, 4.6, rho=0.05, amp=1.18)
        + _gauss2d(xx, yy, 6.2, -63.0, 5.2, 6.8, rho=-0.06, amp=0.40)
        + _gauss2d(xx, yy, 13.8, -61.8, 4.8, 4.8, rho=0.08, amp=0.19)
        + _gauss2d(xx, yy, 18.5, -57.0, 2.6, 4.8, rho=-0.16, amp=0.21)
        + _gauss2d(xx, yy, 19.8, -61.8, 2.3, 2.8, rho=-0.25, amp=0.15)
    )
    z_green_left *= 0.5 * (1.0 + np.tanh((yy + 72.5) / 0.65)) * 0.35 + 0.65
    z_green_left = np.clip(z_green_left, 0.0, None)

    # Right panel — narrower, taller peaked lower-left mode (dashed green)
    # Outermost peaks at y=-49.8 near x=2.6, slopes down-right to toe at (14.2, -70)
    z_green_right = (
        _gauss2d(xx, yy, 3.4, -70.6, 1.6, 5.8, rho=-0.06, amp=1.16)
        + _gauss2d(xx, yy, 3.1, -63.0, 1.7, 5.6, rho=-0.10, amp=0.58)
        + _gauss2d(xx, yy, 2.6, -56.2, 2.2, 4.9, rho=-0.18, amp=0.26)
        + _gauss2d(xx, yy, 6.0, -66.2, 3.4, 6.0, rho=-0.42, amp=0.30)
        + _gauss2d(xx, yy, 10.6, -68.8, 2.8, 4.2, rho=-0.46, amp=0.24)
        + _gauss2d(xx, yy, 9.2, -59.0, 2.2, 4.2, rho=-0.30, amp=0.14)
    )
    z_green_right = np.clip(z_green_right, 0.0, None)

    return z_magenta, z_green_left, z_green_right


def build_figure() -> plt.Figure:
    c_high, c_low = _resolve_colors()
    ink = "#111111"

    # Aspect ratio 1.531 matching original 781 x 510 px
    fig = plt.figure(figsize=(6.51, 4.25), facecolor="#FFFFFF")

    left_w = 0.326
    ax_h = 0.562
    bottom_y = 0.215
    ax1 = fig.add_axes([0.168, bottom_y, left_w, ax_h])
    ax2 = fig.add_axes([0.606, bottom_y, left_w, ax_h])

    x = np.linspace(0.0, 30.0, 420)
    y = np.linspace(-73.0, 0.0, 420)
    xx, yy = np.meshgrid(x, y)
    z_mag, z_gr_l, z_gr_r = _build_density_fields(x, y)

    # 4 nested contour levels per density distribution (unfilled crisp rings)
    levels_mag = [0.165, 0.39, 0.65, 0.90]
    levels_gr_l = [0.18, 0.45, 0.72, 0.98]
    levels_gr_r = [0.19, 0.43, 0.68, 0.94]

    # Left subplot contours
    ax1.contour(
        xx, yy, z_mag,
        levels=levels_mag,
        colors=[c_high],
        linewidths=2.45,
        antialiased=True,
    )
    ax1.contour(
        xx, yy, z_gr_l,
        levels=levels_gr_l,
        colors=[c_low],
        linewidths=2.45,
        antialiased=True,
    )

    # Right subplot contours (dashed green, crisp Nature dash rhythm)
    cs_r = ax2.contour(
        xx, yy, z_gr_r,
        levels=levels_gr_r,
        colors=[c_low],
        linewidths=2.15,
        linestyles=[(0, (2.4, 1.3))],
        antialiased=True,
    )
    for col in cs_r.collections if hasattr(cs_r, "collections") else []:
        col.set_capstyle("round")

    # Configure shared axes appearance
    for idx, ax in enumerate((ax1, ax2)):
        ax.set_xlim(0.0, 30.0)
        ax.set_ylim(-73.0, 0.0)
        ax.set_xticks([0, 10, 20, 30])
        ax.set_yticks([0, -20, -40, -60])
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.5,
            width=0.95,
            colors=ink,
            labelsize=12.0,
            pad=5,
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(ink)
        ax.spines["bottom"].set_color(ink)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        if idx == 1:
            ax.set_yticklabels([])

    # Left y-axis label
    ax1.set_ylabel("最大幅值 (dB)", fontsize=12.8, color=ink, labelpad=10)

    # Shared x-axis label centered across both subplots
    x_center = 0.5 * (ax1.get_position().x0 + ax2.get_position().x1)
    fig.text(
        x_center,
        0.082,
        "瞬时频率 (Hz)",
        ha="center",
        va="center",
        fontsize=12.8,
        color=ink,
    )

    # Panel letter (top-left)
    fig.text(
        0.055,
        0.885,
        "e",
        ha="left",
        va="center",
        fontsize=18,
        fontweight="bold",
        color=ink,
    )

    # Right-opening bracket beside the magenta mode + 3-line Chinese label
    bx = 28.4
    tick_in = 26.2
    tick_out = 30.3
    y_top, y_bot = -2.2, -50.2
    y_mid = 0.5 * (y_top + y_bot)

    ax1.plot(
        [tick_in, bx, bx, tick_in],
        [y_top, y_top, y_bot, y_bot],
        color=ink,
        lw=1.1,
        clip_on=False,
        solid_capstyle="butt",
        solid_joinstyle="miter",
    )
    ax1.plot(
        [bx, tick_out],
        [y_mid, y_mid],
        color=ink,
        lw=1.1,
        clip_on=False,
        solid_capstyle="butt",
    )

    # 3-line label neatly aligned to the bracket tick inside the gap
    ax1_pos = ax1.get_position()
    ax2_pos = ax2.get_position()
    mid_fig_y = ax1_pos.y0 + ((y_mid - (-73.0)) / 73.0) * ax1_pos.height
    mid_fig_x = 0.5 * (ax1_pos.x1 + ax2_pos.x0) - 0.004

    fig.text(
        mid_fig_x,
        mid_fig_y,
        "新增\n特征\n模态",
        ha="center",
        va="center",
        fontsize=11.8,
        color=ink,
        linespacing=1.32,
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00015.png"
    )
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
