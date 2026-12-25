# -*- coding: utf-8 -*-
"""1:1 Replicated Nature Figure (d00021): 多工况系统增长演化曲线与定制分组图例.

Original reference: lib1_01335_p04.png (panel d, 669 x 634, aspect ratio 1.055)
Track: data (Python / Matplotlib / NumPy)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


def _blend_hex(color: str, target: str, alpha: float) -> str:
    """Linearly blend two colors in RGB space and return a HEX string."""
    c1 = np.array(mcolors.to_rgb(color), dtype=float)
    c2 = np.array(mcolors.to_rgb(target), dtype=float)
    rgb = np.clip((1.0 - alpha) * c1 + alpha * c2, 0.0, 1.0)
    return mcolors.to_hex(rgb)


def _resolve_colors() -> dict[str, object]:
    """Default to exact original emerald-green + grayscale palette; switch via NMA env vars."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        base = pal[2] if len(pal) > 2 else pal[0]
        alt = pal[0]
        wt_colors = [
            _blend_hex(base, "#FFFFFF", 0.34),
            base,
            _blend_hex(base, "#0D1B1E", 0.58),
        ]
        mut_colors = [
            _blend_hex(alt, "#FFFFFF", 0.52),
            _blend_hex(alt, "#FFFFFF", 0.22),
            _blend_hex(alt, "#111111", 0.62),
        ]
        return {
            "wt": wt_colors,
            "mut": mut_colors,
            "blk_a": base,
            "blk_b": _blend_hex(base, "#FFFFFF", 0.45),
        }

    # Exact visual & sampled emerald-green gradient + neutral gray gradient from original
    return {
        "wt": ["#05E390", "#09B873", "#134A34"],       # 基准组: 亮翠绿 → 翡翠绿 → 深松绿
        "mut": ["#B8BCBA", "#969B99", "#101211"],      # 扰动组: 浅银灰 → 中石板灰 → 墨黑
        "blk_a": "#09B873",
        "blk_b": "#7BD5B1",
    }


def _synthesize_curves(t: np.ndarray) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Synthesize smooth deterministic growth/evolution trajectories with realistic SE bars."""
    rng = np.random.default_rng(42)

    def _jitter(scale: float) -> np.ndarray:
        # Tiny smooth micro-fluctuation mimicking experimental plate-reader readings
        raw = rng.normal(0.0, scale, size=t.shape)
        kernel = np.array([0.25, 0.5, 0.25])
        return np.convolve(raw, kernel, mode="same")

    # Helper sigmoids
    def _sig(x: np.ndarray, x0: float, k: float) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-k * (x - x0)))

    # 1. 基准组 · 载荷 0: steady nearly-linear acceleration from 0.20 to 0.615
    y_wt0 = (
        0.198
        + 0.112 * t
        - 0.020 * np.exp(-((t - 0.10) / 0.28) ** 2)
        + 0.015 * np.sin(0.85 * t) * _sig(t, 0.5, 3.0)
        + 0.008 * np.exp(-((t - 0.72) / 0.25) ** 2)
        + _jitter(0.0022)
    )
    y_wt0 = y_wt0 - (y_wt0[0] - 0.200)
    # Match exact endpoints (~0.615 at t=4.0)
    y_wt0 = 0.200 + (y_wt0 - 0.200) * (0.415 / (y_wt0[-1] - 0.200))
    se_wt0 = 0.004 + 0.0068 * t + 0.001 * np.sin(2.5 * t) ** 2

    # 2. 扰动组 · 载荷 0: tracks closely just below 基准组·载荷 0 (0.192 to 0.586)
    y_mut0 = (
        0.192
        + 0.106 * t
        - 0.018 * np.exp(-((t - 0.10) / 0.28) ** 2)
        + 0.012 * np.sin(0.80 * t) * _sig(t, 0.55, 3.0)
        + 0.006 * np.exp(-((t - 0.75) / 0.26) ** 2)
        + _jitter(0.0020)
    )
    y_mut0 = 0.192 + (y_mut0 - y_mut0[0]) * (0.394 / (y_mut0[-1] - y_mut0[0]))
    se_mut0 = 0.0035 + 0.0062 * t + 0.0008 * np.cos(2.1 * t) ** 2

    # 3. 基准组 · 载荷 0.5: early rise then smooth sub-linear slowdown (0.192 to 0.412)
    y_wt05 = (
        0.192
        + 0.245 * (1.0 - np.exp(-0.56 * t))
        - 0.015 * np.exp(-((t - 0.08) / 0.24) ** 2)
        + 0.010 * np.exp(-((t - 0.72) / 0.30) ** 2)
        + _jitter(0.0018)
    )
    y_wt05 = 0.192 + (y_wt05 - y_wt05[0]) * (0.220 / (y_wt05[-1] - y_wt05[0]))
    se_wt05 = 0.003 + 0.0022 * t + 0.0032 * _sig(t, 2.2, 1.8) * (t - 1.2).clip(0) * 0.65

    # 4. 扰动组 · 载荷 0.5: rises to plateau ~0.298 (t=1.0..1.75), then collapses sharply to ~0.188
    rise_05 = 0.119 * _sig(t, 0.44, 5.8)
    drop_05 = 0.116 * _sig(t, 2.08, 6.2)
    slow_tail = -0.006 * (t - 2.35).clip(0)
    y_mut05 = 0.190 + rise_05 - drop_05 + slow_tail + _jitter(0.0014)
    y_mut05 = y_mut05 - (y_mut05[0] - 0.191)
    se_mut05 = 0.0032 + 0.0020 * np.exp(-((t - 1.45) / 0.85) ** 2) + 0.0032 * _sig(t, 3.3, 2.5)

    # 5. 基准组 · 载荷 5: small early peak ~0.214 (t=0.72), slow decay to 0.170
    bump_5 = 0.029 * np.exp(-((t - 0.72) / 0.38) ** 2)
    decay_5 = -0.021 * _sig(t, 1.32, 2.3) - 0.0035 * (t - 2.0).clip(0)
    y_wt5 = 0.192 + bump_5 + decay_5 + _jitter(0.0009)
    y_wt5 = y_wt5 - (y_wt5[0] - 0.192)
    se_wt5 = 0.0022 + 0.0018 * np.exp(-((t - 0.72) / 0.35) ** 2)

    # 6. 扰动组 · 载荷 5: brief peak ~0.216 (t=0.72), abrupt drop to 0.123, slight uptick to 0.128
    rise_m5 = 0.027 * _sig(t, 0.34, 7.6)
    drop_m5 = 0.097 * _sig(t, 0.99, 7.4)
    uptick_m5 = 0.0065 * (t - 2.2).clip(0) ** 1.15
    y_mut5 = 0.192 + rise_m5 - drop_m5 + uptick_m5 + _jitter(0.0011)
    y_mut5 = y_mut5 - (y_mut5[0] - 0.192)
    se_mut5 = (
        0.0028
        + 0.0052 * np.exp(-((t - 1.00) / 0.15) ** 2)
        + 0.0044 * _sig(t, 2.9, 2.2)
    )

    return {
        "wt0": (y_wt0, se_wt0),
        "mut0": (y_mut0, se_mut0),
        "wt05": (y_wt05, se_wt05),
        "mut05": (y_mut05, se_mut05),
        "wt5": (y_wt5, se_wt5),
        "mut5": (y_mut5, se_mut5),
    }


def _draw_double_chevron(
    ax: plt.Axes,
    x0: float,
    y_center: float,
    h: float,
    w1: float,
    w2: float,
    tip: float,
    gap: float,
    color_a: str,
    color_b: str,
    stripe: bool = False,
) -> None:
    """Draw a clean Nature-style two-module chevron schematic icon."""
    yb = y_center - h * 0.5
    yt = y_center + h * 0.5

    # Module A (left chevron pentagon)
    poly_a = mpatches.Polygon(
        [
            (x0, yb),
            (x0 + w1, yb),
            (x0 + w1 + tip, y_center),
            (x0 + w1, yt),
            (x0, yt),
        ],
        closed=True,
        facecolor=color_a,
        edgecolor="none",
    )
    ax.add_patch(poly_a)

    # Perturbation dark vertical bar inside Module A
    if stripe:
        sx = x0 + w1 * 0.24
        sw = w1 * 0.14
        rect = mpatches.Rectangle(
            (sx, yb),
            sw,
            h,
            facecolor="#252928",
            edgecolor="none",
            zorder=4,
        )
        ax.add_patch(rect)

    # Module B (right chevron pentagon)
    x1 = x0 + w1 + tip + gap
    poly_b = mpatches.Polygon(
        [
            (x1, yb),
            (x1 + w2, yb),
            (x1 + w2 + tip, y_center),
            (x1 + w2, yt),
            (x1, yt),
        ],
        closed=True,
        facecolor=color_b,
        edgecolor="none",
    )
    ax.add_patch(poly_b)


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    wt_c: list[str] = colors["wt"]  # type: ignore[assignment]
    mut_c: list[str] = colors["mut"]  # type: ignore[assignment]
    blk_a: str = colors["blk_a"]  # type: ignore[assignment]
    blk_b: str = colors["blk_b"]  # type: ignore[assignment]
    ink = "#111111"

    # Match original 669 x 634 px aspect ratio (1.055) after tight bbox crop
    fig = plt.figure(figsize=(5.98, 5.20), facecolor="#FFFFFF")

    # Main data axes (lower ~63% of figure, generous left/bottom margins)
    ax = fig.add_axes([0.185, 0.138, 0.745, 0.548])

    # Custom matrix legend header axes (above main axes)
    ax_leg = fig.add_axes([0.055, 0.708, 0.885, 0.200])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    # --- Panel letter ---
    fig.text(
        0.042,
        0.928,
        "d",
        ha="left",
        va="center",
        fontsize=19,
        fontweight="bold",
        color=ink,
    )

    # --- Custom Matrix Legend ---
    # Title centered above schematic icons
    ax_leg.text(
        0.088,
        0.86,
        "双模块构型",
        ha="center",
        va="center",
        fontsize=12.0,
        color=ink,
    )

    row_y = [0.51, 0.16]
    row_labels = ["基准组", "扰动组"]
    col_x = [0.47, 0.68, 0.89]
    col_labels = ["载荷 0", "载荷 0.5", "载荷 5"]

    # Draw double-chevron icons + row labels
    for r_idx, yc in enumerate(row_y):
        _draw_double_chevron(
            ax_leg,
            x0=0.015,
            y_center=yc,
            h=0.225,
            w1=0.072,
            w2=0.036,
            tip=0.025,
            gap=0.008,
            color_a=blk_a,
            color_b=blk_b,
            stripe=(r_idx == 1),
        )
        ax_leg.text(
            0.258,
            yc,
            row_labels[r_idx],
            ha="center",
            va="center",
            fontsize=11.8,
            color=ink,
        )

    # Draw column headers and horizontal line swatches
    swatch_half = 0.056
    for c_idx, cx in enumerate(col_x):
        ax_leg.text(
            cx,
            0.86,
            col_labels[c_idx],
            ha="center",
            va="center",
            fontsize=11.8,
            color=ink,
        )
        ax_leg.plot(
            [cx - swatch_half, cx + swatch_half],
            [row_y[0], row_y[0]],
            color=wt_c[c_idx],
            lw=2.6,
            solid_capstyle="butt",
        )
        ax_leg.plot(
            [cx - swatch_half, cx + swatch_half],
            [row_y[1], row_y[1]],
            color=mut_c[c_idx],
            lw=2.6,
            solid_capstyle="butt",
        )

    # --- Plot Time-Series Curves with Error Bars ---
    t = np.linspace(0.0, 4.0, 51)
    series = _synthesize_curves(t)

    # Drawing order so bright curves & dark crash curve read crisply just like original
    plot_specs = [
        ("wt0", wt_c[0], 1.95, 3),
        ("mut0", mut_c[0], 1.85, 4),
        ("wt05", wt_c[1], 1.95, 5),
        ("mut05", mut_c[1], 1.95, 6),
        ("wt5", wt_c[2], 1.95, 7),
        ("mut5", mut_c[2], 1.95, 8),
    ]

    for key, col, lw, zo in plot_specs:
        y, se = series[key]
        ax.errorbar(
            t,
            y,
            yerr=se,
            color=col,
            lw=lw,
            elinewidth=0.95,
            capsize=2.4,
            capthick=0.90,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=zo,
        )

    # Axes styling matching original Nature clean minimalism
    ax.set_xlim(0.0, 4.08)
    ax.set_ylim(0.0, 0.70)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6"])

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=1.1,
        colors=ink,
        labelsize=12.5,
        pad=6,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(ink)
    ax.spines["bottom"].set_color(ink)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)

    ax.set_xlabel("时间 (h)", fontsize=13.2, color=ink, labelpad=8)
    ax.set_ylabel("响应强度 $I_{600}$", fontsize=13.2, color=ink, labelpad=10)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00021.png"
    )
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
