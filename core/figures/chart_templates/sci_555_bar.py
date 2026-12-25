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

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_recolor_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_recolor_pal:
        pal = get_palette("auto")
        bar_color = pal[0]
        highlight_color = pal[1] if len(pal) > 1 and str(pal[1]).lower() != str(pal[0]).lower() else "#C52B43"
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        bar_color = cm(0.68)
        highlight_color = cm(0.18)
    else:
        bar_color = "#3A5DA6"
        highlight_color = "#C52B43"
    return bar_color, highlight_color


def _make_replicates(means, spread_offsets, jitter_seed):
    """Construct 4 replicate values per row whose exact mean equals `means[i]`."""
    rng = np.random.default_rng(jitter_seed)
    n = len(means)
    reps = np.zeros((n, 4), dtype=float)
    y_jit = np.zeros((n, 4), dtype=float)
    for i, (m, offs) in enumerate(zip(means, spread_offsets)):
        o = np.array(offs, dtype=float)
        o = o - o.mean()
        reps[i] = m + o
        # Keep dots comfortably inside the bar height without piling directly on top
        base_j = np.array([-0.19, -0.06, 0.08, 0.21])
        rng.shuffle(base_j)
        y_jit[i] = base_j + rng.uniform(-0.04, 0.04, size=4)
    return reps, y_jit


def build_figure():
    bar_color, highlight_color = _resolve_colors()
    dot_color = "#0A0A0A"
    err_color = "#1F1F1F"
    spine_color = "#222222"
    ref_line_color = "#8E9094"

    # 25 desensitized Chinese system/module labels (top to bottom)
    labels = [
        "单元 A13",
        "单元 A02",
        "通道 R1A",
        "节点 B04",
        "通道 C03",
        "单元 D01",
        "通道 H36",
        "节点 F02",
        "目标因子",
        "节点 G01",
        "节点 G02",
        "通道 K03",
        "单元 M30",
        "单元 M14",
        "节点 P03",
        "通道 P08",
        "节点 R01",
        "节点 R02",
        "通道 S03",
        "通道 S04",
        "单元 S01",
        "单元 S02",
        "节点 T05",
        "单元 T06",
        "通道 T01",
    ]
    highlight_idx = 8

    # Measured exact bar values from reference image scaling
    left_means = np.array([
        0.871, 0.814, 0.748, 0.476, 0.738,
        0.719, 0.800, 0.805, 0.557, 0.805,
        0.762, 0.829, 0.710, 0.729, 0.800,
        0.833, 0.719, 0.805, 0.862, 0.795,
        0.614, 0.619, 0.776, 0.762, 0.710,
    ])
    left_offsets = [
        [-0.13, -0.02, 0.05, 0.14],   # A13
        [-0.12, -0.05, 0.06, 0.11],   # A02
        [-0.12, -0.04, 0.07, 0.09],   # R1A
        [-0.09, -0.07, 0.07, 0.09],   # B04
        [-0.13, -0.13, 0.04, 0.22],   # C03 (high outlier ~0.96)
        [-0.10, -0.06, 0.08, 0.08],   # D01
        [-0.09, -0.04, 0.03, 0.10],   # H36
        [-0.10, -0.09, 0.03, 0.16],   # F02 (high outlier ~0.96)
        [-0.07, -0.01, 0.02, 0.06],   # 目标因子
        [-0.12, -0.03, 0.07, 0.08],   # G01
        [-0.13, -0.08, 0.10, 0.11],   # G02
        [-0.09, -0.01, 0.04, 0.09],   # K03
        [-0.23, -0.08, 0.09, 0.22],   # M30 (wide spread)
        [-0.04, -0.03, 0.03, 0.04],   # M14 (tight)
        [-0.08, 0.00, 0.01, 0.06],    # P03
        [-0.15, -0.04, 0.02, 0.17],   # P08 (high outlier ~1.00)
        [-0.09, -0.07, 0.08, 0.08],   # R01
        [-0.09, -0.04, 0.05, 0.11],   # R02
        [-0.07, -0.04, 0.04, 0.07],   # S03
        [-0.06, -0.05, 0.04, 0.08],   # S04
        [-0.07, -0.01, 0.02, 0.05],   # S01
        [-0.04, -0.02, 0.02, 0.04],   # S02
        [-0.04, -0.03, 0.02, 0.05],   # T05
        [-0.07, -0.02, 0.04, 0.06],   # T06
        [-0.05, -0.02, 0.01, 0.06],   # T01
    ]

    right_means = np.array([
        62.4, 57.6, 50.4, 21.5, 44.2,
        42.0, 64.1, 53.7,  5.5, 50.1,
        50.4, 61.1, 28.3, 42.0, 51.7,
        52.7, 42.6, 51.7, 53.3, 58.9,
        30.2, 29.6, 60.8, 43.3, 32.8,
    ])
    right_offsets = [
        [-7.5, -3.2, 2.8, 7.9],       # A13
        [-7.8, -4.3, 3.2, 8.9],       # A02
        [-4.5, -3.1, -2.5, 10.1],     # R1A
        [-12.2, -7.2, 6.4, 13.0],     # B04
        [-2.8, -1.5, 1.6, 2.7],       # C03
        [-6.8, -5.0, -1.5, 13.3],     # D01
        [-7.0, -3.5, 2.5, 8.0],       # H36
        [-9.0, -3.5, 4.5, 8.0],       # F02
        [-1.3, -0.8, 0.6, 1.5],       # 目标因子
        [-10.8, -4.0, 0.1, 14.7],     # G01
        [-8.0, -6.5, 2.6, 11.9],      # G02
        [-2.5, -0.8, 0.6, 2.7],       # K03
        [-17.5, -8.5, 11.2, 14.8],    # M30 (wide spread)
        [-6.5, -1.0, 1.8, 3.7],       # M14
        [-4.0, -3.0, 1.8, 6.2],       # P03
        [-11.0, -5.0, 7.5, 9.5],      # P08
        [-7.0, -5.5, 1.2, 11.3],      # R01
        [-7.5, -3.2, 0.8, 10.9],      # R02
        [-3.0, -1.8, 1.8, 3.0],       # S03
        [-5.8, -2.5, -0.5, 9.8],      # S04
        [-6.5, -1.2, 3.5, 4.2],       # S01
        [-2.8, -1.5, 1.2, 3.1],       # S02
        [-9.0, -5.5, -0.5, 15.0],     # T05 (high outlier ~76)
        [-4.0, -1.5, 1.5, 3.8],       # T06
        [-7.5, -3.5, -0.8, 11.8],     # T01
    ]

    left_reps, left_yjit = _make_replicates(left_means, left_offsets, jitter_seed=2026)
    right_reps, right_yjit = _make_replicates(right_means, right_offsets, jitter_seed=5051)

    left_sem = left_reps.std(axis=1, ddof=1) / np.sqrt(left_reps.shape[1])
    right_sem = right_reps.std(axis=1, ddof=1) / np.sqrt(right_reps.shape[1])

    y_pos = np.arange(len(labels), dtype=float)

    # Match reference image aspect ratio (848 x 875 -> 0.969)
    fig = plt.figure(figsize=(6.8, 7.02), facecolor="#FFFFFF")

    # Explicit panel rectangles mirroring exact reference coordinates
    ax_left = fig.add_axes([0.180, 0.165, 0.308, 0.705])
    ax_right = fig.add_axes([0.646, 0.165, 0.306, 0.705])

    panels = [
        {
            "ax": ax_left,
            "means": left_means,
            "reps": left_reps,
            "yjit": left_yjit,
            "sem": left_sem,
            "ref_x": 1.0,
            "xlim": (0.0, 1.24),
            "xticks": [0.0, 0.4, 0.8, 1.2],
            "xtick_labels": ["0", "0.4", "0.8", "1.2"],
            "xlabel": "目标通道相对响应强度\n(归一化均值)",
            "cap_size": 2.8,
        },
        {
            "ax": ax_right,
            "means": right_means,
            "reps": right_reps,
            "yjit": right_yjit,
            "sem": right_sem,
            "ref_x": 68.5,
            "xlim": (0.0, 84.0),
            "xticks": [20.0, 40.0, 60.0, 80.0],
            "xtick_labels": ["20", "40", "60", "80"],
            "xlabel": "高响应样本占比 (%)",
            "cap_size": 2.8,
        },
    ]

    for p in panels:
        ax = p["ax"]
        ax.set_facecolor("#FFFFFF")

        # Dashed reference baseline (behind bars/dots, extending slightly above top bar)
        ax.plot(
            [p["ref_x"], p["ref_x"]],
            [-0.90, 24.85],
            linestyle=(0, (6.0, 3.8)),
            linewidth=1.15,
            color=ref_line_color,
            zorder=1,
            clip_on=False,
        )
        ax.text(
            p["ref_x"],
            -1.18,
            "对照基准",
            ha="center",
            va="bottom",
            fontsize=10.5,
            color="#111111",
            fontweight="normal",
            clip_on=False,
        )

        # Horizontal bars
        ax.barh(
            y_pos,
            p["means"],
            height=0.86,
            color=bar_color,
            edgecolor="none",
            zorder=2,
        )

        # SEM error bars
        ax.errorbar(
            p["means"],
            y_pos,
            xerr=p["sem"],
            fmt="none",
            ecolor=err_color,
            elinewidth=0.90,
            capsize=p["cap_size"],
            capthick=0.90,
            zorder=3,
        )

        # Individual replicate scatter points
        for i in range(len(labels)):
            ax.scatter(
                p["reps"][i],
                np.full(4, y_pos[i]) + p["yjit"][i],
                s=13.5,
                color=dot_color,
                edgecolors="none",
                linewidths=0.0,
                zorder=4,
            )

        # Axes limits and orientation (row 0 at top)
        ax.set_xlim(*p["xlim"])
        ax.set_ylim(24.92, -0.78)

        # Y-axis labels
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=9.8, color="#151515")
        ax.tick_params(axis="y", which="both", length=0, pad=6.5)

        # Highlight target row label in crimson red (matching FOXP3 emphasis)
        y_texts = ax.get_yticklabels()
        y_texts[highlight_idx].set_color(highlight_color)
        y_texts[highlight_idx].set_fontweight("bold")

        # X-axis ticks & label
        ax.set_xticks(p["xticks"])
        ax.set_xticklabels(p["xtick_labels"], fontsize=10.2, color="#151515")
        ax.tick_params(axis="x", which="major", direction="out", length=5.2, width=0.9, color=spine_color, pad=5.0)
        ax.set_xlabel(p["xlabel"], fontsize=10.6, color="#151515", labelpad=8.0, linespacing=1.35)

        # Spines (keep left and bottom only)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(spine_color)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_color(spine_color)
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["left"].set_zorder(5)
        ax.spines["bottom"].set_zorder(5)

    # Panel identifier 'f' matching top-left placement
    fig.text(0.042, 0.946, "f", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="top")

    # Invisible corner anchors to stabilize tight bounding box and match 848x875 aspect ratio
    fig.text(0.008, 0.008, " ", fontsize=1)
    fig.text(0.992, 0.992, " ", fontsize=1)

    return fig


def main():
    fig = build_figure()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
