# -*- coding: utf-8 -*-
"""1:1 replication of log-scale violin+jitter scatter plot with exact P-value brackets (d00070, Nat Chem Biol style).

All biological terms are generalized to concise Chinese systems/engineering modeling terms.
Supports live theme recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette  # noqa: E402

# Default colors sampled directly from lib1_11957_m03.png
_ORIG_SPECS = [
    ("#9FD7FB", "#5089A8", "#4D7994"),  # Sky blue
    ("#4EA24E", "#235E23", "#205420"),  # Forest green
    ("#A1EAA1", "#5B9F5B", "#4B864B"),  # Mint green
    ("#DBDBDB", "#888888", "#656565"),  # Soft neutral gray
]


def _setup_rc() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def _blend(hex_c: str, target_rgb: tuple[float, float, float], alpha: float) -> str:
    r, g, b = mcolors.to_rgb(hex_c)
    nr = r * (1.0 - alpha) + target_rgb[0] * alpha
    ng = g * (1.0 - alpha) + target_rgb[1] * alpha
    nb = b * (1.0 - alpha) + target_rgb[2] * alpha
    return mcolors.to_hex((nr, ng, nb))


def _resolve_violin_specs() -> list[tuple[str, str, str]]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        specs = []
        for i in range(4):
            base = pal[i % len(pal)]
            fill_c = _blend(base, (1.0, 1.0, 1.0), 0.35)
            edge_c = _blend(base, (0.08, 0.10, 0.12), 0.32)
            dot_c = _blend(base, (0.05, 0.06, 0.08), 0.42)
            specs.append((fill_c, edge_c, dot_c))
        return specs
    return list(_ORIG_SPECS)


def _draw_prism_violin(
    ax: plt.Axes,
    x_pos: float,
    log_vals: np.ndarray,
    jitter: np.ndarray,
    fill_c: str,
    edge_c: str,
    dot_c: str,
    half_width: float = 0.29,
    bw_factor: float = 0.66,
) -> float:
    """Draw a GraphPad Prism-style truncated KDE violin on log10 y-axis, return top y (log10)."""
    ymin, ymax = float(np.min(log_vals)), float(np.max(log_vals))
    grid = np.linspace(ymin, ymax, 240)
    kde = gaussian_kde(log_vals, bw_method=bw_factor)
    dens = kde(grid)
    dens = dens / (float(np.max(dens)) + 1e-12) * half_width

    y_grid = 10.0 ** grid
    ax.fill_betweenx(
        y_grid,
        x_pos - dens,
        x_pos + dens,
        facecolor=fill_c,
        edgecolor="none",
        zorder=2,
    )
    # Left and right curved outlines + crisp flat min/max caps
    ax.plot(x_pos - dens, y_grid, color=edge_c, lw=1.25, solid_capstyle="round", zorder=3)
    ax.plot(x_pos + dens, y_grid, color=edge_c, lw=1.25, solid_capstyle="round", zorder=3)
    ax.plot([x_pos - dens[0], x_pos + dens[0]], [y_grid[0], y_grid[0]], color=edge_c, lw=1.25, zorder=3)
    ax.plot([x_pos - dens[-1], x_pos + dens[-1]], [y_grid[-1], y_grid[-1]], color=edge_c, lw=1.25, zorder=3)

    # Solid arithmetic mean bar (matching original Nat Chem Biol log-axis plotting convention)
    bar_log = float(np.log10(np.mean(10.0 ** log_vals)))
    bar_hw = float(np.interp(bar_log, grid, dens))
    ax.plot(
        [x_pos - bar_hw, x_pos + bar_hw],
        [10.0 ** bar_log, 10.0 ** bar_log],
        color=edge_c,
        lw=1.75,
        solid_capstyle="butt",
        zorder=4,
    )

    # Individual semi-transparent scatter points inside violin width
    ax.scatter(
        x_pos + jitter,
        10.0 ** log_vals,
        s=46,
        color=dot_c,
        edgecolors="none",
        alpha=0.72,
        zorder=5,
    )
    return ymax


def _draw_group_brackets(
    ax: plt.Axes,
    x_positions: list[float],
    y_tops_log: list[float],
    p_labels: list[str],
    y_levels_log: tuple[float, float, float],
) -> None:
    """Draw nested Nat Chem Biol style P-value brackets sharing a continuous left vertical stem."""
    x0 = x_positions[0]
    y_left_start = y_tops_log[0] + 0.56
    y_top_bar = y_levels_log[2]
    lw = 0.85
    c = "#1A1A1A"

    # Single continuous vertical stem on left column (from gap above violin 1 to highest bracket)
    ax.plot([x0, x0], [10.0 ** y_left_start, 10.0 ** y_top_bar], color=c, lw=lw, clip_on=False, zorder=6)

    # Three nested horizontal bars connecting x0 -> x1, x2, x3
    for i, (lvl_log, p_text) in enumerate(zip(y_levels_log, p_labels), start=1):
        xi = x_positions[i]
        yi_start = y_tops_log[i] + 0.52
        y_bar = 10.0 ** lvl_log
        ax.plot([x0, xi], [y_bar, y_bar], color=c, lw=lw, clip_on=False, zorder=6)
        ax.plot([xi, xi], [10.0 ** yi_start, y_bar], color=c, lw=lw, clip_on=False, zorder=6)

        # Position text cleanly above the horizontal bar (matching original Nat Chem Biol alignment)
        if i == 1:
            tx = x0 + 0.08
            ha = "left"
        elif i == 2:
            tx = x0 + 0.22
            ha = "left"
        else:
            tx = 0.5 * (x0 + xi)
            ha = "center"

        ax.text(
            tx,
            10.0 ** (lvl_log + 0.09),
            rf"$P = {p_text}$",
            ha=ha,
            va="bottom",
            fontsize=10.8,
            color="#111111",
            clip_on=False,
            zorder=7,
            bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none", alpha=0.88),
        )


def main() -> None:
    _setup_rc()
    specs = _resolve_violin_specs()

    # Exact synthetic log10 observations matching the 8 Prism-style violins (6 pts each)
    groups = [
        # Phase 2 (left of dashed divider)
        (1.0, np.array([7.76, 8.16, 8.34, 8.50, 8.58, 8.94]), np.array([0.04, -0.05, 0.03, -0.04, 0.05, -0.03])),
        (2.0, np.array([6.80, 7.80, 7.88, 8.18, 8.26, 8.30]), np.array([0.05, -0.04, -0.02, 0.04, 0.08, -0.05])),
        (3.0, np.array([7.78, 7.81, 8.15, 8.42, 8.48, 8.76]), np.array([-0.06, 0.05, -0.04, 0.05, -0.03, 0.04])),
        (4.0, np.array([5.82, 5.92, 6.26, 6.38, 6.76, 7.32]), np.array([0.10, -0.06, 0.05, 0.02, -0.04, -0.08])),
        # Phase 4 (right of dashed divider)
        (5.0, np.array([8.94, 9.33, 10.30, 10.48, 10.52, 10.90]), np.array([-0.05, -0.04, -0.02, 0.06, -0.06, 0.04])),
        (6.0, np.array([7.90, 7.91, 8.06, 8.36, 9.36, 9.40]), np.array([-0.06, 0.08, 0.03, -0.04, -0.07, 0.05])),
        (7.0, np.array([8.76, 9.10, 9.66, 9.76, 9.88, 10.30]), np.array([0.05, 0.04, -0.06, 0.04, 0.06, -0.08])),
        (8.0, np.array([6.86, 7.82, 7.84, 8.35, 8.46, 8.50]), np.array([0.04, 0.06, -0.05, 0.05, 0.04, -0.06])),
    ]

    # Exact aspect matching 805x761 (ar=1.0578)
    fig, ax = plt.subplots(figsize=(6.35, 6.00), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.175, right=0.96, bottom=0.145, top=0.69)

    ax.set_yscale("log")
    y_tops = []
    for idx, (xp, lvals, jit) in enumerate(groups):
        fill_c, edge_c, dot_c = specs[idx % 4]
        bw = 0.58 if idx in (0, 2, 4, 6) else 0.62
        ymax = _draw_prism_violin(
            ax,
            xp,
            lvals,
            jit,
            fill_c=fill_c,
            edge_c=edge_c,
            dot_c=dot_c,
            half_width=0.285,
            bw_factor=bw,
        )
        y_tops.append(ymax)

    # Vertical dashed divider separating phase 2 and phase 4
    ax.axvline(4.5, color="#86898C", linestyle=(0, (4.2, 3.2)), linewidth=1.25, zorder=1)

    # Nested exact P-value brackets above both phase groups
    _draw_group_brackets(
        ax,
        x_positions=[1.0, 2.0, 3.0, 4.0],
        y_tops_log=y_tops[:4],
        p_labels=["0.2238", "0.7667", "0.0363"],
        y_levels_log=(11.75, 12.50, 13.25),
    )
    _draw_group_brackets(
        ax,
        x_positions=[5.0, 6.0, 7.0, 8.0],
        y_tops_log=y_tops[4:],
        p_labels=["0.0167", "0.0713", "0.0138"],
        y_levels_log=(11.75, 12.50, 13.25),
    )

    # Axis limits, ticks, and clean Nat Chem Biol spines
    ax.set_xlim(0.22, 8.78)
    ax.set_ylim(10.0 ** 5.0, 10.0 ** 11.0)
    ax.set_yticks([10.0 ** p for p in range(5, 12)])
    ax.set_yticklabels([rf"$10^{{{p}}}$" for p in range(5, 12)], fontsize=11.0, color="#1A1A1A")
    ax.minorticks_off()

    ax.set_xticks([2.5, 6.5])
    ax.set_xticklabels(["2", "4"], fontsize=11.5, color="#1A1A1A")

    ax.set_ylabel("状态累积量 (a.u.)", fontsize=12.2, color="#111111", labelpad=8)
    ax.set_xlabel("演化阶段 (周期)", fontsize=12.2, color="#111111", labelpad=9)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, color="#222222", pad=5)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00070.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
