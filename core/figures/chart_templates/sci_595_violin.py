# -*- coding: utf-8 -*-
"""
Multi-indicator horizontal stacked violin plot (Nature style, 1:1 replication).
Domain-desensitized & Chinese-localized standalone script.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Original reference 11-column palette (sampled from reference image)
DEFAULT_COLORS = [
    "#D51F26",  # col 0: crimson red
    "#272E6A",  # col 1: deep navy
    "#208A42",  # col 2: emerald green
    "#89288F",  # col 3: rich purple
    "#F47D2B",  # col 4: vivid orange
    "#FEE500",  # col 5: bright yellow
    "#8A9FD1",  # col 6: periwinkle blue
    "#C06CAB",  # col 7: orchid magenta
    "#D8A767",  # col 8: warm ochre tan
    "#90D5E4",  # col 9: sky cyan
    "#89C75F",  # col 10: lime green
]

# Row labels ordered from bottom (index 0) to top (index 10)
CLUSTER_LABELS = [
    "基底簇群",
    "稳态/调控簇",
    "传输通道层",
    "内界响应层",
    "分流缓冲层",
    "核心聚合簇",
    "协同/交互簇",
    "分支簇群 B",
    "高载簇群 P",
    "瞬态触发簇",
    "支撑网络簇",
]

# Column labels ordered from left (index 0) to right (index 10)
METRIC_LABELS = [
    "基线系数",
    "稳态增益",
    "通量权重",
    "界面阻抗",
    "分流衰减",
    "聚合峰度",
    "耦合频宽",
    "分支熵值",
    "载波幅值",
    "触发斜率",
    "拓扑连通",
]


def _resolve_colors(n: int) -> list:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= n:
            return pal[:n]
        return [pal[i % len(pal)] for i in range(n)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]
    return DEFAULT_COLORS[:n]


def _make_violin_curve(
    rng: np.random.Generator,
    components: list,
    x_min: float = 0.0,
    x_max: float = 1.0,
    n_grid: int = 320,
    bw: float = 0.22,
    max_half_h: float = 0.42,
    tail_end: float = 0.0,
):
    """Build (x, half_height) arrays representing a horizontal violin via KDE."""
    samples = []
    for weight, mean, std in components:
        k = max(8, int(round(weight * 900)))
        samples.append(rng.normal(mean, std, size=k))
    data = np.concatenate(samples)
    data = np.clip(data, x_min, x_max)

    lo = max(0.0, data.min() - 0.04)
    hi = min(1.0, max(data.max() + 0.04, tail_end))
    x = np.linspace(lo, hi, n_grid)
    kde = gaussian_kde(data, bw_method=bw)
    y = kde(x)

    # Taper gently to zero at the very ends so the polygon closes cleanly
    y[0] = 0.0
    y[-1] = 0.0
    ymax = y.max()
    if ymax > 0:
        y = (y / ymax) * max_half_h
    return x, y


def _make_comb_curve(
    rng: np.random.Generator,
    peaks: list,
    x_grid_end: float = 1.0,
    n_grid: int = 420,
    max_half_h: float = 0.36,
):
    """Create a quantized multi-spike horizontal violin curve (e.g., col 5, row 5)."""
    x = np.linspace(0.0, x_grid_end, n_grid)
    y = np.zeros_like(x)
    for center, width, amp in peaks:
        y += amp * np.exp(-0.5 * ((x - center) / width) ** 2)
    ymax = y.max()
    if ymax > 0:
        y = (y / ymax) * max_half_h
    y[0] = 0.0
    y[-1] = 0.0
    return x, y


def main():
    rng = np.random.default_rng(20250595)
    n_rows = len(CLUSTER_LABELS)
    n_cols = len(METRIC_LABELS)
    colors = _resolve_colors(n_cols)

    # Sparse baseline tail lengths for every (row, col) cell, matching reference silhouette
    # Rows: 0 (bottom) to 10 (top)
    tail_lengths = {
        0: [0.92, 0.85, 0.80, 0.88, 0.86, 0.72, 0.68, 0.56, 0.54, 0.56, 0.65],
        1: [0.76, 0.90, 0.75, 0.65, 0.80, 0.75, 0.62, 0.28, 0.38, 0.50, 0.52],
        2: [0.85, 0.72, 0.92, 0.72, 0.52, 0.66, 0.66, 0.58, 0.38, 0.74, 0.56],
        3: [0.74, 0.72, 0.86, 1.00, 0.22, 0.82, 0.56, 0.28, 0.52, 0.64, 0.28],
        4: [0.62, 0.62, 0.72, 0.38, 1.00, 0.56, 0.22, 0.25, 0.16, 0.24, 0.00],
        5: [0.78, 0.80, 0.42, 0.72, 0.56, 1.00, 0.66, 0.75, 0.45, 0.44, 0.42],
        6: [0.84, 0.70, 0.66, 0.66, 0.38, 0.86, 1.00, 0.70, 0.55, 0.60, 0.18],
        7: [0.86, 0.72, 0.46, 0.32, 0.00, 0.56, 0.66, 1.00, 0.46, 0.00, 0.00],
        8: [0.64, 0.16, 0.58, 0.32, 0.00, 0.65, 0.36, 0.48, 1.00, 0.24, 0.00],
        9: [0.72, 0.22, 0.56, 0.52, 0.42, 0.50, 0.74, 0.00, 0.14, 1.00, 0.00],
        10: [0.70, 0.65, 0.74, 0.46, 0.20, 0.72, 0.30, 0.58, 0.18, 0.00, 0.98],
    }

    # Explicit violin shapes: (row, col) -> (kind, params)
    # Shapes closely replicate the reference figure's exact profiles & ripples.
    violin_specs = {
        # Col 0: crimson red
        (0, 0): (
            "kde",
            dict(
                components=[
                    (0.10, 0.14, 0.045),
                    (0.32, 0.45, 0.11),
                    (0.58, 0.64, 0.10),
                    (0.12, 0.78, 0.055),
                ],
                x_min=0.02,
                x_max=0.92,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        (4, 0): (
            "kde",
            dict(
                components=[(0.78, 0.05, 0.022), (0.22, 0.14, 0.032)],
                x_min=0.0,
                x_max=0.28,
                bw=0.26,
                max_half_h=0.17,
            ),
        ),
        (9, 0): (
            "kde",
            dict(
                components=[
                    (0.48, 0.06, 0.04),
                    (0.24, 0.16, 0.06),
                    (0.14, 0.36, 0.08),
                    (0.14, 0.62, 0.065),
                ],
                x_min=0.0,
                x_max=0.76,
                bw=0.24,
                max_half_h=0.37,
            ),
        ),
        (10, 0): (
            "kde",
            dict(
                components=[(0.65, 0.05, 0.025), (0.35, 0.14, 0.032)],
                x_min=0.0,
                x_max=0.28,
                bw=0.26,
                max_half_h=0.21,
            ),
        ),
        # Col 1: deep navy
        (1, 1): (
            "kde",
            dict(
                components=[
                    (0.10, 0.25, 0.07),
                    (0.30, 0.50, 0.11),
                    (0.60, 0.69, 0.085),
                ],
                x_min=0.10,
                x_max=0.88,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        # Col 2: emerald green
        (2, 2): (
            "comb",
            dict(
                peaks=[
                    (0.06, 0.025, 0.10),
                    (0.14, 0.028, 0.22),
                    (0.24, 0.030, 0.30),
                    (0.34, 0.032, 0.42),
                    (0.45, 0.052, 0.72),
                    (0.57, 0.075, 1.00),
                    (0.69, 0.058, 0.62),
                    (0.79, 0.036, 0.16),
                ],
                x_grid_end=0.90,
                max_half_h=0.41,
            ),
        ),
        (3, 2): (
            "kde",
            dict(
                components=[
                    (0.22, 0.20, 0.075),
                    (0.32, 0.42, 0.10),
                    (0.46, 0.56, 0.095),
                ],
                x_min=0.02,
                x_max=0.85,
                bw=0.24,
                max_half_h=0.40,
            ),
        ),
        (4, 2): (
            "kde",
            dict(
                components=[
                    (0.48, 0.06, 0.04),
                    (0.28, 0.20, 0.07),
                    (0.16, 0.38, 0.08),
                    (0.08, 0.54, 0.05),
                ],
                x_min=0.0,
                x_max=0.68,
                bw=0.26,
                max_half_h=0.35,
            ),
        ),
        (9, 2): (
            "kde",
            dict(
                components=[(0.62, 0.05, 0.028), (0.38, 0.16, 0.048)],
                x_min=0.0,
                x_max=0.32,
                bw=0.27,
                max_half_h=0.26,
            ),
        ),
        (10, 2): (
            "kde",
            dict(
                components=[(0.58, 0.04, 0.022), (0.42, 0.14, 0.038)],
                x_min=0.0,
                x_max=0.26,
                bw=0.25,
                max_half_h=0.19,
            ),
        ),
        # Col 3: rich purple
        (3, 3): (
            "kde",
            dict(
                components=[
                    (0.24, 0.20, 0.075),
                    (0.46, 0.48, 0.105),
                    (0.22, 0.67, 0.085),
                    (0.08, 0.84, 0.045),
                ],
                x_min=0.02,
                x_max=0.96,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        # Col 4: vivid orange
        (4, 4): (
            "kde",
            dict(
                components=[
                    (0.20, 0.20, 0.08),
                    (0.18, 0.42, 0.09),
                    (0.46, 0.69, 0.11),
                    (0.16, 0.83, 0.06),
                ],
                x_min=0.02,
                x_max=1.00,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        # Col 5: bright yellow (iconic multi-spike quantized distribution)
        (5, 5): (
            "comb",
            dict(
                peaks=[
                    (0.03, 0.011, 0.76),
                    (0.11, 0.009, 0.18),
                    (0.18, 0.012, 0.98),
                    (0.25, 0.011, 0.42),
                    (0.32, 0.013, 0.92),
                    (0.39, 0.012, 0.72),
                    (0.46, 0.013, 0.62),
                    (0.53, 0.013, 0.36),
                    (0.61, 0.014, 0.24),
                    (0.69, 0.014, 0.16),
                ],
                x_grid_end=0.80,
                max_half_h=0.40,
            ),
        ),
        # Col 6: periwinkle blue
        (6, 6): (
            "kde",
            dict(
                components=[
                    (0.38, 0.04, 0.026),
                    (0.16, 0.24, 0.085),
                    (0.34, 0.56, 0.115),
                    (0.12, 0.78, 0.075),
                ],
                x_min=0.0,
                x_max=0.98,
                bw=0.25,
                max_half_h=0.31,
            ),
        ),
        # Col 7: orchid magenta
        (7, 7): (
            "kde",
            dict(
                components=[
                    (0.14, 0.09, 0.042),
                    (0.22, 0.36, 0.095),
                    (0.42, 0.62, 0.105),
                    (0.22, 0.80, 0.080),
                ],
                x_min=0.0,
                x_max=0.98,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        # Col 8: warm ochre tan
        (7, 8): (
            "comb",
            dict(
                peaks=[
                    (0.03, 0.014, 0.96),
                    (0.09, 0.016, 0.22),
                    (0.16, 0.018, 0.16),
                    (0.24, 0.016, 0.12),
                    (0.33, 0.015, 0.08),
                ],
                x_grid_end=0.42,
                max_half_h=0.24,
            ),
        ),
        (8, 8): (
            "kde",
            dict(
                components=[
                    (0.14, 0.14, 0.055),
                    (0.44, 0.41, 0.10),
                    (0.14, 0.60, 0.06),
                    (0.28, 0.78, 0.095),
                ],
                x_min=0.02,
                x_max=0.98,
                bw=0.22,
                max_half_h=0.40,
            ),
        ),
        # Col 9: sky cyan
        (9, 9): (
            "kde",
            dict(
                components=[
                    (0.16, 0.10, 0.045),
                    (0.20, 0.36, 0.10),
                    (0.36, 0.65, 0.115),
                    (0.28, 0.84, 0.080),
                ],
                x_min=0.0,
                x_max=1.00,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
        # Col 10: lime green
        (10, 10): (
            "kde",
            dict(
                components=[
                    (0.18, 0.34, 0.08),
                    (0.56, 0.59, 0.105),
                    (0.26, 0.76, 0.075),
                ],
                x_min=0.14,
                x_max=0.96,
                bw=0.22,
                max_half_h=0.41,
            ),
        ),
    }

    fig, axes = plt.subplots(
        1,
        n_cols,
        figsize=(7.68, 6.15),
        sharey=True,
        gridspec_kw={"wspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.232, right=0.952, bottom=0.205, top=0.835, wspace=0.0)

    for c_idx, ax in enumerate(axes):
        ax.set_facecolor("#FFFFFF")
        color = colors[c_idx]

        # Draw each row from bottom (0) to top (10)
        for r_idx in range(n_rows):
            tlen = tail_lengths[r_idx][c_idx]
            if tlen > 0.0:
                ax.plot(
                    [0.0, tlen],
                    [r_idx, r_idx],
                    color="#000000",
                    linewidth=0.88,
                    solid_capstyle="butt",
                    zorder=2,
                )
                # Subtle micro-ticks for sparse discrete observations on flat lines
                if (r_idx, c_idx) not in violin_specs and tlen > 0.25:
                    n_ticks = int(rng.integers(1, 3))
                    txs = rng.uniform(0.08, tlen * 0.55, size=n_ticks)
                    for tx in txs:
                        th = rng.uniform(0.018, 0.048)
                        ax.plot(
                            [tx, tx],
                            [r_idx - th, r_idx + th],
                            color="#000000",
                            linewidth=0.75,
                            zorder=3,
                        )

            spec = violin_specs.get((r_idx, c_idx))
            if spec is not None:
                kind, params = spec
                if kind == "kde":
                    xs, ys = _make_violin_curve(rng, **params)
                else:
                    xs, ys = _make_comb_curve(rng, **params)

                # Fill slightly clipped to [0, 1] inside each column
                ax.fill_between(
                    xs,
                    r_idx - ys,
                    r_idx + ys,
                    facecolor=color,
                    edgecolor="none",
                    zorder=4,
                    clip_on=True,
                )
                edge_lw = 0.65 if (r_idx, c_idx) == (5, 5) else 0.85
                ax.plot(xs, r_idx + ys, color="#000000", linewidth=edge_lw, zorder=5, clip_on=True)
                ax.plot(xs, r_idx - ys, color="#000000", linewidth=edge_lw, zorder=5, clip_on=True)

        # Styling spines & ticks
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(-0.55, n_rows - 0.45)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_color("#000000")
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_visible(True)
        ax.spines["bottom"].set_color("#000000")
        ax.spines["bottom"].set_linewidth(0.95)

        ax.set_xticks([])
        ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
        ax.set_xlabel(
            METRIC_LABELS[c_idx],
            rotation=90,
            va="top",
            ha="center",
            fontsize=11.2,
            color="#000000",
            labelpad=7,
        )

        if c_idx == 0:
            ax.set_yticks(range(n_rows))
            ax.set_yticklabels(CLUSTER_LABELS, fontsize=11.2, color="#000000")
            ax.tick_params(
                axis="y",
                which="both",
                left=True,
                right=False,
                length=4.0,
                width=0.9,
                color="#000000",
                direction="out",
                pad=7,
            )
        else:
            ax.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)

    # Top title centered over the 11-column panel grid
    grid_cx = (0.232 + 0.952) / 2.0
    fig.text(
        grid_cx,
        0.860,
        "信号强度",
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#000000",
    )

    # Panel identifier matching Nature style
    fig.text(
        0.055,
        0.922,
        "c",
        ha="left",
        va="top",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.30)
    plt.close(fig)


if __name__ == "__main__":
    main()
