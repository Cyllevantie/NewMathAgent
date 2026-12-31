import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse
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


def resolve_colors():
    default_colors = [
        "#1f77b4",  # 基准
        "#ff7f0e",  # 方案A
        "#2ca02c",  # 方案B
        "#d62728",  # 混合
        "#9467bd",  # 方案C
        "#8c564b",  # 方案D
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) < len(default_colors):
            pal = (pal * ((len(default_colors) // max(len(pal), 1)) + 1))
        return pal[: len(default_colors)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.1, 0.9, 6)]
    return default_colors


def draw_cov_ellipse(ax, pts, color, n_std=2.3, face_alpha=0.18, edge_alpha=0.32, lw=1.0, zorder=1):
    pts = np.asarray(pts, dtype=float)
    mean = pts.mean(axis=0)
    cov = np.cov(pts, rowvar=False)
    evals, evecs = np.linalg.eigh(cov)
    order = np.argsort(evals)[::-1]
    evals = np.maximum(evals[order], 1e-6)
    evecs = evecs[:, order]
    angle = np.degrees(np.arctan2(evecs[1, 0], evecs[0, 0]))
    width = 2.0 * n_std * np.sqrt(evals[0])
    height = 2.0 * n_std * np.sqrt(evals[1])
    ellipse = Ellipse(
        xy=mean,
        width=width,
        height=height,
        angle=angle,
        facecolor=matplotlib.colors.to_rgba(color, face_alpha),
        edgecolor=matplotlib.colors.to_rgba(color, edge_alpha),
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(ellipse)
    return ellipse


def main():
    colors = resolve_colors()
    groups = ["基准", "方案A", "方案B", "混合", "方案C", "方案D"]

    # t0 (baseline, open circles) coordinates approximated 1:1 from reference panel
    t0_data = {
        "基准": np.array([
            [-118, -94],
            [-57, -90],
            [61, -80],
            [122, -19],
            [106, -12],
        ]),
        "方案A": np.array([
            [-170, -41],
            [-107, -90],
            [-33, -104],
            [3, -82],
            [99, -18],
        ]),
        "方案B": np.array([
            [-181, -24],
            [-80, -82],
            [-8, -109],
            [10, -78],
            [35, -75],
            [22, -43],
        ]),
        "混合": np.array([
            [100, -54],
            [102, -47],
            [131, -2],
            [153, 3],
            [158, 5],
            [159, -9],
        ]),
        "方案C": np.array([
            [-163, -66],
            [-135, -105],
            [44, -88],
            [77, -71],
            [92, -37],
        ]),
        "方案D": np.array([
            [-173, -55],
            [-157, -45],
            [33, -97],
            [113, -53],
            [154, 21],
            [162, 66],
        ]),
    }

    # t4 (follow-up, filled circles) coordinates approximated 1:1 from reference panel
    t4_data = {
        "基准": np.array([
            [-42, -68],
            [61, -18],
            [76, 6],
            [106, 12],
            [131, 65],
        ]),
        "方案A": np.array([
            [-181, 32],
            [-169, 68],
            [-145, 65],
            [-166, 88],
            [-170, 92],
        ]),
        "方案B": np.array([
            [-38, -36],
            [61, -12],
            [61, 3],
            [78, 6],
            [123, 12],
            [135, 56],
            [149, 42],
        ]),
        "混合": np.array([
            [-141, 67],
            [-112, 116],
            [-50, 37],
            [-32, 87],
            [41, 211],
        ]),
        "方案C": np.array([
            [104, 5],
            [108, 11],
            [121, 51],
            [117, 127],
            [150, 132],
        ]),
        "方案D": np.array([
            [-132, 131],
            [-132, 121],
            [-121, 140],
            [-66, 133],
            [-106, 70],
            [-22, 31],
        ]),
    }

    # Per-group ellipse scales matched to reference visual envelopes (~95% CI style)
    ellipse_nstd = {
        "基准": 1.85,
        "方案A": 2.15,
        "方案B": 2.18,
        "混合": 1.92,
        "方案C": 1.92,
        "方案D": 2.08,
    }

    fig = plt.figure(figsize=(6.0, 5.975), facecolor="#FFFFFF")
    ax = fig.add_axes([0.21, 0.16, 0.485, 0.695])
    ax.set_facecolor("#FFFFFF")

    # Baseline pooled ellipse (gray)
    all_t0 = np.vstack([t0_data[g] for g in groups])
    base_ellipse_color = "#8d8d93"
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        base_ellipse_color = colors[0]
    draw_cov_ellipse(
        ax,
        all_t0,
        color=base_ellipse_color,
        n_std=2.05,
        face_alpha=0.19,
        edge_alpha=0.35,
        lw=1.1,
        zorder=1,
    )

    # Group t4 ellipses (drawn beneath points for crisp readability)
    ellipse_order = ["混合", "方案D", "方案A", "方案C", "基准", "方案B"]
    color_map = dict(zip(groups, colors))
    for g in ellipse_order:
        draw_cov_ellipse(
            ax,
            t4_data[g],
            color=color_map[g],
            n_std=ellipse_nstd[g],
            face_alpha=0.21,
            edge_alpha=0.35,
            lw=1.1,
            zorder=2,
        )

    # Plot t0 open circles
    for g, c in zip(groups, colors):
        pts = t0_data[g]
        ax.scatter(
            pts[:, 0],
            pts[:, 1],
            s=28,
            facecolors="none",
            edgecolors=c,
            linewidths=1.6,
            zorder=4,
        )

    # Plot t4 filled circles
    for g, c in zip(groups, colors):
        pts = t4_data[g]
        ax.scatter(
            pts[:, 0],
            pts[:, 1],
            s=32,
            facecolors=c,
            edgecolors=c,
            linewidths=0.5,
            zorder=5,
        )

    # Limits, ticks, spines
    ax.set_xlim(-225, 245)
    ax.set_ylim(-145, 245)
    ax.set_xticks([-200, 0, 200])
    ax.set_yticks([-100, -50, 0, 50, 100, 150, 200])
    ax.tick_params(axis="both", which="major", labelsize=11.0, length=3.8, width=0.85, pad=4.5, color="#222222")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.85)

    ax.set_xlabel("主坐标1 (44.27%)", fontsize=13.2, labelpad=7, color="#111111")
    ax.set_ylabel("主坐标2 (18.99%)", fontsize=13.2, labelpad=7, color="#111111")
    ax.set_title("模式 A", fontsize=14.2, pad=10, color="#111111")

    # Panel label (top-left bold letter matching original style)
    fig.text(0.06, 0.905, "f", fontsize=19, fontweight="bold", color="#000000", ha="left", va="center")

    # Legend (12 items, no frame, right of axes)
    handles = []
    for g, c in zip(groups, colors):
        handles.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                label=f"{g} ($t_0$)",
                markerfacecolor="none",
                markeredgecolor=c,
                markeredgewidth=1.7,
                markersize=5.2,
            )
        )
    for g, c in zip(groups, colors):
        handles.append(
            Line2D(
                [0],
                [0],
                marker="o",
                color="none",
                label=f"{g} ($t_4$)",
                markerfacecolor=c,
                markeredgecolor=c,
                markeredgewidth=0.5,
                markersize=5.5,
            )
        )

    ax.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(1.03, 0.97),
        frameon=False,
        fontsize=10.6,
        handletextpad=0.35,
        labelspacing=0.44,
        borderaxespad=0.0,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.30, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
