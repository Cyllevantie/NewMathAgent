#!/usr/bin/env python3
"""1:1 replicated multi-panel figure: d00100.

Desensitized as:
  Panel A: Multi-region sequence feature segment waterfall area plot (log y-axis).
  Panel B: Complementary CDF (survival) curves of nearest-neighbor sharing cutoff
           with bootstrap replicate curves and order-level reference lines.

Supports live NewMathAgent recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np

# Ensure NewMathAgent plot_utils can be imported when present
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette  # type: ignore
except Exception:
    def get_palette(name: str = "auto"):  # fallback
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]


# --- Global typography (Chinese-ready, zero warnings) ---
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    h = hx.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _darken(hx: str, factor: float = 0.16) -> tuple[float, float, float]:
    rgb = _hex_to_rgb(hx)
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    """Return default sampled colors from 10309_cell_Fig2.jpg unless NMA palette override is set."""
    use_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_override:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        panel_a_colors = [pal[0], pal[1], pal[2], pal[3], pal[4], "#B2B4B6", "#B2B4B6", "#B2B4B6"]
        panel_b_colors = {
            "ref_a": pal[4],
            "ref_b": pal[2],
            "ref_c": pal[0],
            "ref_d": "#1F2933",
            "main": pal[3],
        }
        streak_legend_color = _darken(pal[0], 0.25)
    else:
        # Exact colors sampled from 10309_cell_Fig2.jpg
        panel_a_colors = [
            "#2E9B3C",  # Forest green (Group 1)
            "#EC721C",  # Amber orange (Group 2)
            "#CE1F44",  # Crimson red (Group 3)
            "#26B9DF",  # Electric cyan (Group 4)
            "#F6DC1A",  # Vivid yellow (Group 5)
            "#B0B2B3",  # Neutral gray (Ref I)
            "#B0B2B3",  # Neutral gray (Ref II)
            "#B0B2B3",  # Neutral gray (Ref III)
        ]
        panel_b_colors = {
            "ref_a": "#E09F18",  # Amber gold
            "ref_b": "#18B88E",  # Teal green
            "ref_c": "#A62C75",  # Magenta / plum
            "ref_d": "#141414",  # Near-black
            "main": "#4A79B0",   # Steel blue
        }
        streak_legend_color = "#2C2C2C"
    return panel_a_colors, panel_b_colors, streak_legend_color


def _synth_waterfall_group(
    rng: np.random.Generator,
    n_samples: int,
    y_max: float,
    y_min: float,
    curvature: float,
    long_prob_left: float,
    long_prob_right: float,
    long_height_scale: float,
    is_ref: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Synthesize sorted total sequence lengths and dark long-segment (>8) heights."""
    t = np.linspace(0.0, 1.0, n_samples)

    if not is_ref:
        # Exact normalized Cell silhouette: at t=0 -> 1.0 (reaches full y_max!),
        # sharp left tail spike, fuller convex mid-body shoulder, clean taper to y_min.
        shape = (
            0.16 * np.exp(-t * 25.0)
            + 0.14 * np.exp(-t * 6.2)
            + 0.70 * (1.0 - t ** 1.38)
        )
        log_y = np.log10(y_min) + (np.log10(y_max) - np.log10(y_min)) * shape
    else:
        # Reference cohorts: sharp left spike, quick drop, smooth fuller taper to ~2.2
        shape = (
            0.24 * np.exp(-t * 24.0)
            + 0.28 * np.exp(-t * 5.8)
            + 0.48 * (1.0 - t ** 1.12)
        )
        log_y = np.log10(y_min) + (np.log10(y_max) - np.log10(y_min)) * shape

    # Slight empirical noise before re-sorting descending
    log_y += rng.normal(0.0, 0.015, size=n_samples)
    log_y = np.sort(log_y)[::-1]
    y_total = np.clip(10.0 ** log_y, y_min, y_max)

    # Long segments (>8 units) shown as dense vertical dark streaks rising from y=1
    # Probability and fraction are highest on left (large total length) and decay rightwards
    p_long = long_prob_right + (long_prob_left - long_prob_right) * np.exp(-t * (4.6 if is_ref else 2.6))
    has_long = rng.random(n_samples) < p_long

    frac = rng.beta(1.6, 1.4, size=n_samples) * long_height_scale * np.clip(1.18 - 0.85 * t, 0.12, 1.0)
    # Near left tail, many long segments span nearly full height
    frac = np.where(t < 0.14, np.clip(frac * 1.28 + 0.25, 0.0, 0.96), frac)
    y_long = np.where(has_long, np.clip(y_total * frac, 1.0, y_total * 0.96), 1.0)
    # Guarantee visible streaks only when long height meaningfully exceeds baseline
    y_long = np.where(y_long > 1.35, y_long, 1.0)
    return y_total, y_long


def _synth_ccdf_from_anchors(
    rng: np.random.Generator,
    x_grid: np.ndarray,
    anchors_x: list[float],
    anchors_y: list[float],
    n_emp: int = 380,
    jitter: float = 0.025,
) -> tuple[np.ndarray, np.ndarray]:
    """Build a realistic slightly stepped empirical complementary CDF curve."""
    lx_anc = np.log10(anchors_x)
    ly_anc = np.array(anchors_y, dtype=float)
    lx_grid = np.log10(x_grid)

    smooth_y = np.interp(lx_grid, lx_anc, ly_anc)
    # Convert smooth survival function to empirical samples for authentic jagged Cell look
    u = np.sort(rng.uniform(0.0, 100.0, size=n_emp))
    # Map uniform quantiles inversely through survival curve (decreasing)
    order = np.argsort(smooth_y)
    emp_lx = np.interp(u, smooth_y[order], lx_grid[order])
    emp_lx += rng.normal(0.0, jitter, size=n_emp)
    emp_lx = np.sort(emp_lx)

    # Evaluate empirical CCDF on x_grid
    idx = np.searchsorted(emp_lx, lx_grid, side="right")
    y_emp = 100.0 * (1.0 - idx / float(n_emp))
    return x_grid, y_emp


def build_figure(out_path: str) -> None:
    rng = np.random.default_rng(20261224)
    panel_a_colors, panel_b_colors, streak_legend_color = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 10.08), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # PANEL A: Multi-region sequence feature waterfall plot
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.072, 0.668, 0.912, 0.278])
    ax_a.set_facecolor("#FFFFFF")

    groups = [
        # (name, width_units, n_bars, y_max, y_min, curvature, p_left, p_right, h_scale, is_ref)
        ("区域 A\n主队列",   14.8, 360, 990.0, 2.1, 1.15, 0.94, 0.05, 0.78, False),
        ("区域 B\n主队列",   11.6, 280, 460.0, 2.0, 1.25, 0.90, 0.04, 0.74, False),
        ("区域 C\n主队列",    9.8, 240, 355.0, 1.9, 1.28, 0.88, 0.03, 0.70, False),
        ("区域 D\n主队列",   10.2, 245, 310.0, 1.9, 1.24, 0.86, 0.03, 0.68, False),
        ("区域 E\n主队列",    7.8, 195, 260.0, 1.8, 1.32, 0.84, 0.03, 0.72, False),
        ("基准 I\n参照集",    7.2, 155, 255.0, 2.2, 1.55, 0.52, 0.01, 0.58, True),
        ("基准 II\n参照集",   7.2, 155, 118.0, 2.2, 1.60, 0.44, 0.01, 0.56, True),
        ("基准 III\n参照集",  7.2, 155, 215.0, 2.2, 1.58, 0.48, 0.01, 0.58, True),
    ]
    gaps = [2.1, 1.7, 1.7, 1.7, 2.0, 5.6, 5.6, 0.0]

    # Draw subtle horizontal gridlines behind bars
    for gy in (1.0, 10.0, 100.0, 1000.0):
        ax_a.axhline(gy, color="#ECECEC", linewidth=0.75, zorder=0)

    x_cursor = 0.0
    tick_centers = []
    tick_labels = []

    for i, (label, width, n_bars, y_max, y_min, curv, pl, pr, h_scale, is_ref) in enumerate(groups):
        color = panel_a_colors[i]
        dark_color = _darken(color, 0.14) if not is_ref else "#3D3E3F"

        y_total, y_long = _synth_waterfall_group(
            rng, n_bars, y_max, y_min, curv, pl, pr, h_scale, is_ref=is_ref
        )
        xs = np.linspace(x_cursor, x_cursor + width, n_bars)

        # Bright area/bars for total sequence length from y=1 up to y_total
        ax_a.fill_between(xs, 1.0, y_total, color=color, linewidth=0.0, zorder=2, step="mid")

        # Dense dark vertical streaks representing long segments (>8 units)
        mask = y_long > 1.35
        if np.any(mask):
            ax_a.vlines(
                xs[mask], 1.0, y_long[mask],
                colors=dark_color, linewidth=0.58, alpha=0.80, zorder=3
            )

        tick_centers.append(x_cursor + width * 0.50)
        tick_labels.append(label)

        x_cursor += width + gaps[i]

    # Log10 y-axis matching original 1, 10, 100, 1000 (hide minor ticks!)
    ax_a.set_yscale("log")
    ax_a.set_ylim(0.98, 1280.0)
    ax_a.set_xlim(-0.6, x_cursor + 0.8)
    ax_a.set_yticks([1, 10, 100, 1000])
    ax_a.set_yticklabels(["1", "10", "100", "1000"], fontsize=10.5, color="#222222")
    ax_a.tick_params(axis="y", which="both", length=0, pad=6)
    ax_a.tick_params(axis="x", length=0, pad=7)
    ax_a.set_xticks(tick_centers)
    ax_a.set_xticklabels(tick_labels, fontsize=9.9, color="#181818", linespacing=1.22)
    ax_a.set_ylabel("累积同构区段总长 (单位)", fontsize=12.0, color="#111111", labelpad=8)

    # Clean frameless spines (exact match to Cell Panel A)
    for spine in ("top", "right", "left", "bottom"):
        ax_a.spines[spine].set_visible(False)

    # Panel A bottom-center legend: "同构区段长度 [■] > 8 单位"
    fig.text(
        0.535, 0.586, "同构区段长度",
        ha="right", va="center", fontsize=12.2, color="#111111"
    )
    sq_patch = mpatches.Rectangle(
        (0.544, 0.5785), 0.0145, 0.0145,
        transform=fig.transFigure,
        facecolor=streak_legend_color, edgecolor="#111111", linewidth=0.8
    )
    fig.patches.append(sq_patch)
    fig.text(
        0.564, 0.586, "> 8 单位",
        ha="left", va="center", fontsize=10.8, color="#222222"
    )

    # ------------------------------------------------------------------
    # PANEL B: Empirical CCDF curves with bootstrap replicates
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.072, 0.064, 0.783, 0.456])
    ax_b.set_facecolor("#FFFFFF")

    ax_b.set_xscale("log")
    ax_b.set_xlim(2.2, 2950.0)
    ax_b.set_ylim(-3.5, 105.0)

    # Subtle interior gridlines matching original
    for y_g in (0, 25, 50, 75, 100):
        ax_b.axhline(y_g, color="#E9E9E9", linewidth=0.75, zorder=0)
    for x_g in (10, 100, 1000):
        ax_b.axvline(x_g, color="#E9E9E9", linewidth=0.75, zorder=0)

    # Vertical dashed order/degree reference lines
    ref_lines = [
        (3.30,  "5阶关联"),
        (13.3,  "4阶关联"),
        (53.1,  "3阶关联"),
        (212.5, "2阶关联"),
        (850.0, "1阶关联"),
    ]
    for rx, rlabel in ref_lines:
        ax_b.plot(
            [rx, rx], [0.0, 99.0],
            color="#A8A8A8", linestyle=(0, (5, 4.2)), linewidth=1.35, zorder=1
        )
        ax_b.text(
            rx, 100.8, rlabel,
            ha="center", va="bottom", fontsize=9.8, color="#666666"
        )

    # Log-spaced x grid for empirical CCDFs
    x_grid = np.logspace(np.log10(2.4), np.log10(2950.0), 650)

    # 1) Main cohort (blue) + 5 bootstrap dotted curves shifted slightly left
    main_anchors_x = [2.4, 18.0, 25.0, 32.0, 42.0, 56.0, 78.0, 110.0, 175.0, 300.0, 550.0, 950.0, 1700.0, 2950.0]
    main_anchors_y = [100.0, 100.0, 99.6, 93.0, 72.0, 49.0, 34.0, 24.0, 16.0, 10.5, 4.8, 1.8, 0.2, 0.0]

    for b_idx in range(5):
        shift = 0.65 + 0.025 * b_idx
        bx_anc = [x * shift for x in main_anchors_x]
        by_anc = [max(0.0, y - (0.3 * (4 - b_idx) if 5 < y < 95 else 0.0)) for y in main_anchors_y]
        # Bootstrap tails decay slightly faster than full sample
        by_anc = [y * (0.70 if x > 90 else 1.0) for x, y in zip(main_anchors_x, by_anc)]
        bx, by = _synth_ccdf_from_anchors(rng, x_grid, bx_anc, by_anc, n_emp=360, jitter=0.014)
        ax_b.plot(
            bx, by,
            color=panel_b_colors["main"],
            linestyle=(0, (1.2, 2.2)),
            linewidth=1.05,
            alpha=0.88,
            zorder=3,
        )

    # Solid main cohort curve
    mx, my = _synth_ccdf_from_anchors(rng, x_grid, main_anchors_x, main_anchors_y, n_emp=520, jitter=0.014)
    ax_b.plot(mx, my, color=panel_b_colors["main"], linewidth=1.85, zorder=5)

    # 2) Reference Group A (amber gold): drops earliest, long shoulder crossing above others
    ra_x = [2.4, 5.5, 8.2, 10.5, 13.0, 17.0, 26.0, 42.0, 72.0, 130.0, 240.0, 480.0, 950.0, 1600.0, 2950.0]
    ra_y = [100.0, 99.6, 95.0, 82.0, 56.0, 41.0, 29.0, 21.0, 13.0, 7.2, 4.0, 1.5, 0.3, 0.0, 0.0]
    x_ra, y_ra = _synth_ccdf_from_anchors(rng, x_grid, ra_x, ra_y, n_emp=360, jitter=0.020)
    ax_b.plot(x_ra, y_ra, color=panel_b_colors["ref_a"], linewidth=1.85, zorder=4)

    # 3) Reference Group B (teal): drops steeply around 15-25, long low tail past 1800
    rb_x = [2.4, 9.2, 12.0, 15.5, 19.0, 24.0, 32.0, 50.0, 95.0, 220.0, 520.0, 1250.0, 1900.0, 2950.0]
    rb_y = [100.0, 99.5, 92.0, 72.0, 40.0, 22.0, 12.0, 8.5, 5.8, 3.6, 2.2, 1.5, 0.0, 0.0]
    x_rb, y_rb = _synth_ccdf_from_anchors(rng, x_grid, rb_x, rb_y, n_emp=360, jitter=0.018)
    ax_b.plot(x_rb, y_rb, color=panel_b_colors["ref_b"], linewidth=1.85, zorder=4)

    # 4) Reference Group C (magenta/plum): drops latest among refs, ends earliest (~380)
    rc_x = [2.4, 10.0, 13.5, 17.5, 22.5, 29.0, 38.0, 52.0, 88.0, 170.0, 290.0, 420.0, 2950.0]
    rc_y = [100.0, 99.6, 94.0, 74.0, 48.0, 27.0, 15.0, 8.0, 5.8, 3.4, 0.7, 0.0, 0.0]
    x_rc, y_rc = _synth_ccdf_from_anchors(rng, x_grid, rc_x, rc_y, n_emp=360, jitter=0.018)
    ax_b.plot(x_rc, y_rc, color=panel_b_colors["ref_c"], linewidth=1.85, zorder=4)

    # 5) Reference Group D (near-black): tracks between B and C
    rd_x = [2.4, 9.5, 12.5, 16.0, 20.5, 27.0, 39.0, 62.0, 105.0, 200.0, 420.0, 780.0, 1300.0, 2950.0]
    rd_y = [100.0, 99.6, 94.0, 77.0, 50.0, 28.0, 18.0, 11.0, 6.8, 5.2, 2.2, 0.6, 0.0, 0.0]
    x_rd, y_rd = _synth_ccdf_from_anchors(rng, x_grid, rd_x, rd_y, n_emp=380, jitter=0.018)
    ax_b.plot(x_rd, y_rd, color=panel_b_colors["ref_d"], linewidth=1.85, zorder=5)

    # Axes styling
    ax_b.set_xticks([10, 100, 1000])
    ax_b.set_xticklabels(["10", "100", "1000"], fontsize=10.8, color="#222222")
    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=10.8, color="#222222")
    ax_b.tick_params(axis="both", which="major", direction="out", length=4, width=0.8, color="#BBBBBB", pad=5)
    ax_b.tick_params(axis="x", which="minor", length=0)

    ax_b.set_xlabel("最近邻共享特征阈值 (单位)", fontsize=12.4, color="#111111", labelpad=8)
    ax_b.set_ylabel("样本占比 (%)", fontsize=12.4, color="#111111", labelpad=8)

    for spine in ("top", "right", "left", "bottom"):
        ax_b.spines[spine].set_color("#C4C4C4")
        ax_b.spines[spine].set_linewidth(0.95)

    # Panel B right-side legends (two stacked clean groups matching original Cell layout)
    style_handles = [
        Line2D([0], [0], color="#1A1A1A", lw=1.4, linestyle=(0, (1.2, 2.0)), label="重采样区间"),
        Line2D([0], [0], color="#1A1A1A", lw=1.7, linestyle="-", label="全量样本"),
    ]
    leg_style = ax_b.legend(
        handles=style_handles,
        loc="center left",
        bbox_to_anchor=(1.02, 0.70),
        frameon=False,
        fontsize=10.6,
        handlelength=1.2,
        handletextpad=0.6,
        labelspacing=0.45,
    )
    ax_b.add_artist(leg_style)

    color_handles = [
        Line2D([0], [0], color=panel_b_colors["ref_a"], lw=2.0, label="参照组 A"),
        Line2D([0], [0], color=panel_b_colors["ref_b"], lw=2.0, label="参照组 B"),
        Line2D([0], [0], color=panel_b_colors["ref_c"], lw=2.0, label="参照组 C"),
        Line2D([0], [0], color=panel_b_colors["ref_d"], lw=2.0, label="参照组 D"),
        Line2D([0], [0], color=panel_b_colors["main"],  lw=2.0, label="主队列"),
    ]
    ax_b.legend(
        handles=color_handles,
        loc="center left",
        bbox_to_anchor=(1.02, 0.44),
        frameon=False,
        fontsize=10.6,
        handlelength=1.1,
        handletextpad=0.6,
        labelspacing=0.45,
    )

    # ------------------------------------------------------------------
    # Panel Letters A & B (Cell style bold sans-serif)
    # ------------------------------------------------------------------
    fig.text(0.012, 0.990, "A", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.012, 0.556, "B", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.10)
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    build_figure(out_path)


if __name__ == "__main__":
    main()
