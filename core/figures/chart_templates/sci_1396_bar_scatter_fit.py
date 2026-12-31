import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _mix_color(color_hex: str, target_hex: str, weight: float) -> str:
    c1 = np.array(mcolors.to_rgb(color_hex))
    c2 = np.array(mcolors.to_rgb(target_hex))
    mixed = np.clip((1.0 - weight) * c1 + weight * c2, 0.0, 1.0)
    return mcolors.to_hex(mixed)


def _resolve_colors(n_main: int, n_ref: int):
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        main_cycle = [pal[i % min(4, len(pal))] for i in range(4)]
        main_fills = [main_cycle[i % 4] for i in range(n_main)]
        main_accents = [_mix_color(c, "#1A1A1A", 0.35) for c in main_fills]

        ref_base_0 = pal[4 % len(pal)]
        ref_base_1 = _mix_color(pal[5 % len(pal)], "#FFFFFF", 0.32)
        ref_fills = [ref_base_0 if i % 2 == 0 else ref_base_1 for i in range(n_ref)]
        ref_accents = [_mix_color(c, "#222222", 0.32) for c in ref_fills]
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        main_vals = np.linspace(0.28, 0.85, n_main)
        main_fills = [mcolors.to_hex(cmap(v)) for v in main_vals]
        main_accents = [_mix_color(c, "#111111", 0.35) for c in main_fills]
        ref_fills = [mcolors.to_hex(cmap(0.15 if i % 2 == 0 else 0.06)) for i in range(n_ref)]
        ref_accents = [_mix_color(c, "#111111", 0.32) for c in ref_fills]
    else:
        # Exact reference 4-blue cycle & 2-gray alternating cycle
        blue_fills = ["#83A9D2", "#A1C9E3", "#B5D7EB", "#DCECF5"]
        blue_accents = ["#3D73AE", "#5895C6", "#74ADCF", "#B2D1E6"]
        gray_fills = ["#B8B8B8", "#DFDFDF"]
        gray_accents = ["#8A8A8A", "#C4C4C4"]

        main_fills = [blue_fills[i % 4] for i in range(n_main)]
        main_accents = [blue_accents[i % 4] for i in range(n_main)]
        ref_fills = [gray_fills[i % 2] for i in range(n_ref)]
        ref_accents = [gray_accents[i % 2] for i in range(n_ref)]

    return main_fills + ref_fills, main_accents + ref_accents


def build_figure():
    labels_main = [
        "E2", "E3", "E4", "E6", "E7", "E8", "E9", "E12", "E15",
        "E18", "E20", "E24", "E49", "E52", "E62", "E64", "E78", "E85",
    ]
    labels_ref = [
        "基准1", "基准2", "基准3", "基准4", "对照1", "对照2", "对照3", "常规组",
    ]
    labels = labels_main + labels_ref

    # Replicate measurements (n=4 per category) closely reproducing reference means, SDs, and dot spread
    data = np.array([
        [50.0, 52.8, 54.6, 55.4],  # E2
        [78.5, 79.4, 80.2, 85.1],  # E3
        [63.2, 70.8, 75.0, 77.2],  # E4
        [73.8, 74.2, 74.9, 75.8],  # E6
        [72.6, 73.5, 75.8, 81.9],  # E7
        [73.1, 73.9, 74.8, 76.2],  # E8
        [73.0, 77.6, 79.2, 85.2],  # E9
        [72.9, 74.1, 77.8, 79.0],  # E12
        [41.0, 51.6, 56.8, 59.8],  # E15
        [22.4, 24.8, 26.6, 27.9],  # E18
        [77.8, 81.5, 83.2, 86.8],  # E20
        [32.2, 41.0, 44.8, 49.6],  # E24
        [63.6, 63.9, 64.2, 67.9],  # E49
        [76.8, 77.6, 78.9, 80.2],  # E52
        [80.8, 82.0, 83.8, 85.9],  # E62
        [82.0, 84.1, 86.5, 88.8],  # E64
        [73.9, 75.6, 79.8, 80.5],  # E78
        [34.2, 37.8, 40.6, 44.9],  # E85
        [56.2, 56.8, 57.1, 58.1],  # 基准1 (Dlin)
        [81.9, 83.4, 84.9, 86.4],  # 基准2 (SM102)
        [55.6, 56.8, 58.6, 65.0],  # 基准3 (ALC-O315)
        [60.0, 61.1, 63.5, 72.2],  # 基准4 (Dlin eq)
        [64.4, 71.0, 75.4, 76.2],  # 对照1 (4A3-SC8)
        [71.8, 72.5, 73.6, 74.9],  # 对照2 (cKK-E12)
        [64.0, 69.5, 71.2, 72.1],  # 对照3 (C12-200)
        [21.4, 22.3, 23.8, 31.2],  # 常规组 (Lipo3000)
    ])

    means = data.mean(axis=1)
    sds = data.std(axis=1, ddof=1)
    x = np.arange(len(labels))
    bar_fills, accent_colors = _resolve_colors(len(labels_main), len(labels_ref))

    # Tightened vertical layout avoiding dead whitespace between title and plot
    fig = plt.figure(figsize=(7.52, 5.10), facecolor="#FFFFFF")
    ax = fig.add_axes([0.155, 0.215, 0.790, 0.560])
    ax.set_facecolor("#FFFFFF")

    # Bars
    ax.bar(
        x,
        means,
        width=0.72,
        color=bar_fills,
        edgecolor="none",
        zorder=2,
    )

    # Error bars & individual replicate points (deterministic jitter matching original spread)
    rng = np.random.default_rng(202604)
    offsets = np.array([-0.17, -0.06, 0.08, 0.17])
    for i in range(len(labels)):
        ec = accent_colors[i]
        ax.errorbar(
            x[i],
            means[i],
            yerr=sds[i],
            fmt="none",
            ecolor=ec,
            elinewidth=1.25,
            capsize=3.0,
            capthick=1.15,
            zorder=3,
        )
        # Mild shuffle per bar so highest/lowest values don't march monotonically
        perm = rng.permutation(4)
        jx = x[i] + offsets[perm] + rng.uniform(-0.04, 0.04, size=4)
        ax.scatter(
            jx,
            data[i],
            s=27,
            facecolor=ec,
            edgecolor=_mix_color(ec, "#1E1E1E", 0.14),
            linewidths=0.45,
            alpha=0.72,
            zorder=4,
        )

    # Axis limits & ticks
    ax.set_xlim(-0.78, len(labels) - 0.22)
    ax.set_ylim(0, 100)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=90, fontsize=10.5, color="#1A1A1A", ha="center", va="top")
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=11.8, color="#1A1A1A")

    # Y-axis label
    ax.set_ylabel("有效响应率 (%)", fontsize=13.2, color="#1A1A1A", labelpad=8)

    # Spines & ticks styling (clean Nature Nanotechnology look)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.tick_params(axis="y", direction="out", length=4.5, width=1.1, color="#1A1A1A", pad=4)
    ax.tick_params(axis="x", direction="out", length=3.8, width=1.0, color="#1A1A1A", pad=4)

    # Panel letter & 2-line descriptive Chinese title positioned cleanly above axes
    fig.text(
        0.045,
        0.955,
        "g",
        fontsize=23,
        fontweight="bold",
        color="#000000",
        va="top",
        ha="left",
    )
    fig.text(
        0.105,
        0.948,
        "候选配方体系在基准工况下的\n高效传输响应率对比",
        fontsize=15.5,
        color="#111111",
        va="top",
        ha="left",
        linespacing=1.32,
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
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
