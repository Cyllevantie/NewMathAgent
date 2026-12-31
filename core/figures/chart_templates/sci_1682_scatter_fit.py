import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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
plt.rcParams["mathtext.default"] = "regular"


def _blend(color, target, frac):
    c = np.array(mcolors.to_rgb(color), dtype=float)
    t = np.array(mcolors.to_rgb(target), dtype=float)
    return tuple(np.clip((1.0 - frac) * c + frac * t, 0.0, 1.0))


def _resolve_group_colors():
    """Return (bar_colors, dot_fills, dot_edges) for all 28 bars."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        b_base = [cmap(0.20)[:3], cmap(0.35)[:3], cmap(0.50)[:3], cmap(0.68)[:3]]
        b_bar = [_blend(c, "#FFFFFF", f) for c, f in zip(b_base, [0.05, 0.22, 0.40, 0.62])]
        b_dot = [_blend(c, "#000000", 0.28) for c in b_base]
        b_edge = [_blend(c, "#000000", 0.45) for c in b_base]

        r_base = cmap(0.82)[:3]
        r_bar = [_blend(r_base, "#FFFFFF", 0.0), _blend(r_base, "#FFFFFF", 0.28)]
        r_dot = [_blend(r_base, "#000000", 0.22), _blend(r_base, "#000000", 0.06)]
        r_edge = [_blend(r_base, "#000000", 0.40), _blend(r_base, "#000000", 0.20)]

        g_base = cmap(0.10)[:3]
        g_bar = [_blend(g_base, "#FFFFFF", 0.15), _blend(g_base, "#FFFFFF", 0.48)]
        g_dot = [_blend(g_base, "#000000", 0.20), _blend(g_base, "#FFFFFF", 0.25)]
        g_edge = [_blend(g_base, "#000000", 0.35), _blend(g_base, "#000000", 0.10)]
    elif has_pal:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else "#E05A5A"
        c2 = pal[2] if len(pal) > 2 else "#7A869A"
        b_bar = [
            _blend(c0, "#FFFFFF", 0.10),
            _blend(c0, "#FFFFFF", 0.32),
            _blend(c0, "#FFFFFF", 0.50),
            _blend(c0, "#FFFFFF", 0.72),
        ]
        b_dot = [
            _blend(c0, "#000000", 0.28),
            _blend(c0, "#000000", 0.10),
            _blend(c0, "#FFFFFF", 0.14),
            _blend(c0, "#FFFFFF", 0.42),
        ]
        b_edge = [
            _blend(c0, "#000000", 0.42),
            _blend(c0, "#000000", 0.24),
            _blend(c0, "#000000", 0.05),
            _blend(c0, "#FFFFFF", 0.22),
        ]
        r_bar = [_blend(c1, "#FFFFFF", 0.05), _blend(c1, "#FFFFFF", 0.36)]
        r_dot = [_blend(c1, "#000000", 0.20), _blend(c1, "#FFFFFF", 0.10)]
        r_edge = [_blend(c1, "#000000", 0.38), _blend(c1, "#000000", 0.08)]

        g_bar = [_blend(c2, "#FFFFFF", 0.22), _blend(c2, "#FFFFFF", 0.55)]
        g_dot = [_blend(c2, "#000000", 0.15), _blend(c2, "#FFFFFF", 0.32)]
        g_edge = [_blend(c2, "#000000", 0.30), _blend(c2, "#FFFFFF", 0.12)]
    else:
        # Exact reference colors sampled from Nat Nanotechnol d09238
        b_bar = ["#83A9D2", "#A1C9E3", "#B5D7EB", "#DCECF5"]
        b_dot = ["#2C6BB0", "#4A90C4", "#6BA8D5", "#B6D6EC"]
        b_edge = ["#1F5494", "#3776AA", "#4F8EC0", "#9BC4E2"]

        r_bar = ["#FB7A7A", "#FFA0A0"]
        r_dot = ["#EB3F3F", "#FC6F6F"]
        r_edge = ["#D12D2D", "#EA5454"]

        g_bar = ["#AFAFAF", "#DBDBDB"]
        g_dot = ["#868686", "#C8C8C8"]
        g_edge = ["#6E6E6E", "#B3B3B3"]

    bar_colors, dot_fills, dot_edges = [], [], []
    # 18 candidate bars (4-shade cycle)
    for i in range(18):
        k = i % 4
        bar_colors.append(b_bar[k])
        dot_fills.append(b_dot[k])
        dot_edges.append(b_edge[k])
    # 2 alternate series bars (2-shade coral cycle)
    for i in range(2):
        bar_colors.append(r_bar[i])
        dot_fills.append(r_dot[i])
        dot_edges.append(r_edge[i])
    # 8 benchmark reference bars (2-shade gray cycle)
    for i in range(8):
        k = i % 2
        bar_colors.append(g_bar[k])
        dot_fills.append(g_dot[k])
        dot_edges.append(g_edge[k])

    return bar_colors, dot_fills, dot_edges


def build_figure():
    labels = [
        "E2", "E3", "E4", "E6", "E7", "E8", "E9", "E12", "E15",
        "E18", "E20", "E24", "E49", "E52", "E62", "E64", "E78", "E85",
        "A1", "A13",
        "基准1", "S-102", "R-0315", "基准等量", "M4-C8", "K-E12", "C-200", "商用对照",
    ]

    # Replicate measurements (n=3 per group), digitized accurately from reference
    replicates = np.array([
        [4.9e7, 7.1e7, 7.3e7],    # E2
        [5.8e7, 6.7e7, 8.8e7],    # E3
        [4.5e7, 6.5e7, 9.1e7],    # E4
        [4.5e7, 5.7e7, 7.2e7],    # E6
        [3.2e7, 4.7e7, 5.9e7],    # E7
        [2.45e7, 2.55e7, 3.25e7], # E8
        [3.5e7, 3.7e7, 4.6e7],    # E9
        [5.8e7, 6.6e7, 7.5e7],    # E12
        [3.45e7, 3.65e7, 3.85e7], # E15
        [2.5e7, 2.6e7, 2.8e7],    # E18
        [3.9e7, 4.4e7, 4.7e7],    # E20
        [3.5e7, 3.6e7, 3.9e7],    # E24
        [1.15e7, 1.45e7, 2.0e7],  # E49
        [2.4e7, 2.7e7, 3.35e7],   # E52
        [4.5e7, 6.1e7, 8.2e7],    # E62
        [5.5e7, 5.7e7, 5.9e7],    # E64
        [4.45e7, 4.65e7, 5.0e7],  # E78
        [3.9e7, 4.7e7, 5.6e7],    # E85
        [1.92e7, 2.20e7, 2.48e7], # A1
        [8.8e6, 9.4e6, 1.03e7],   # A13
        [1.08e7, 1.24e7, 1.40e7], # 基准1
        [1.50e7, 1.60e7, 1.72e7], # S-102
        [8.5e6, 9.2e6, 1.07e7],   # R-0315
        [1.85e7, 2.10e7, 2.70e7], # 基准等量
        [1.18e7, 1.32e7, 1.55e7], # M4-C8
        [3.8e7, 4.2e7, 4.6e7],    # K-E12
        [4.1e7, 4.6e7, 5.1e7],    # C-200
        [1.80e6, 2.02e6, 2.50e6], # 商用对照
    ], dtype=float)

    means = replicates.mean(axis=1)
    sds = replicates.std(axis=1, ddof=1)
    x = np.arange(len(labels), dtype=float)

    bar_colors, dot_fills, dot_edges = _resolve_group_colors()

    fig = plt.figure(figsize=(7.2, 5.76), facecolor="#FFFFFF")
    # Tuned axes box to match original visual proportions and <= 3% AR difference after tight crop
    ax = fig.add_axes([0.228, 0.215, 0.706, 0.505])
    ax.set_facecolor("#FFFFFF")

    # Bars
    ax.bar(
        x,
        means,
        width=0.715,
        bottom=1e5,
        color=bar_colors,
        edgecolor="none",
        zorder=2,
    )

    # Reference threshold dashed line (approx 1.24e7, matching baseline 基准1)
    ref_level = 1.24e7
    ax.plot(
        [-0.70, 27.70],
        [ref_level, ref_level],
        color="#111111",
        linestyle=(0, (5.8, 3.8)),
        linewidth=1.55,
        zorder=3,
    )

    # Error bars and replicate scatter points
    rng = np.random.default_rng(2026)
    jitter_patterns = np.array([
        [-0.14, 0.04, 0.12],
        [0.08, -0.10, 0.04],
        [-0.08, 0.12, -0.02],
        [0.10, -0.06, -0.12],
    ])
    for i in range(len(labels)):
        low_err = min(sds[i], means[i] - 1.05e5)
        ax.errorbar(
            x[i],
            means[i],
            yerr=[[low_err], [sds[i]]],
            fmt="none",
            ecolor=dot_edges[i],
            elinewidth=0.95,
            capsize=2.6,
            capthick=0.95,
            zorder=3.5,
        )
        base_j = jitter_patterns[i % len(jitter_patterns)]
        jx = x[i] + base_j + rng.uniform(-0.04, 0.04, size=3)
        jy = replicates[i]
        rgba_fill = (*mcolors.to_rgb(dot_fills[i]), 0.72)
        ax.scatter(
            jx,
            jy,
            s=30,
            facecolors=[rgba_fill] * 3,
            edgecolors=dot_edges[i],
            linewidths=0.75,
            zorder=4,
        )

    # Log scale formatting
    ax.set_yscale("log")
    ax.set_ylim(1e5, 1.60e8)
    ax.set_xlim(-0.72, 27.72)

    ax.set_yticks([1e5, 1e6, 1e7, 1e8])
    ax.set_yticklabels(
        [r"$10^{5}$", r"$10^{6}$", r"$10^{7}$", r"$10^{8}$"],
        fontsize=12.5,
        color="#111111",
    )
    ax.yaxis.set_minor_locator(mticker.NullLocator())

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=10.0, color="#111111")

    # Clean publication spines (exact top bound at 10^8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["left"].set_bounds(1e5, 1e8)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["bottom"].set_bounds(-0.72, 27.72)

    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=1.05, pad=5, colors="#111111")
    ax.tick_params(axis="y", which="minor", length=0)
    ax.tick_params(axis="x", which="major", length=0, pad=5)

    # Two-line Chinese desensitized Y-axis label
    fig.text(
        0.118,
        0.460,
        "归一化信号响应幅值\n单位载荷输出 ($\\mathrm{a.u.\\cdot mg^{-1}}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.6,
        linespacing=1.32,
        color="#111111",
    )

    # Panel label 'e' and two-line Chinese declarative title
    fig.text(
        0.072,
        0.922,
        "e",
        fontsize=19.5,
        fontweight="bold",
        ha="left",
        va="top",
        color="#000000",
    )
    fig.text(
        0.118,
        0.918,
        "新型复合单元在目标测试节点\n实现高效稳定的信号输出",
        fontsize=13.8,
        ha="left",
        va="top",
        linespacing=1.32,
        color="#111111",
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
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.35, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
