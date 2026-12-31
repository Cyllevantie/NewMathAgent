import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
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


def _resolve_colors():
    use_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_palette:
        pal = list(get_palette("auto"))
        while len(pal) < 5:
            pal.extend(pal)
        return {
            "left": [pal[0], pal[1], pal[2]],
            "human": pal[3],
            "auto": pal[4],
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "left": [cmap(0.75), cmap(0.50), cmap(0.25)],
            "human": cmap(0.85),
            "auto": cmap(0.20),
        }
    return {
        "left": ["#8DB3D7", "#B3CAE5", "#DCE8F5"],
        "human": "#F59279",
        "auto": "#6894B7",
    }


def main():
    colors = _resolve_colors()

    fig = plt.figure(figsize=(6.30, 3.65), facecolor="#FFFFFF")

    # 精确复刻原图三面板相对位置与宽度比例
    # 左面板: 较宽的分组柱状图; 中/右面板: 较窄的双柱对比图
    ax1 = fig.add_axes([0.072, 0.145, 0.388, 0.655])
    ax2 = fig.add_axes([0.558, 0.145, 0.174, 0.672])
    ax3 = fig.add_axes([0.802, 0.145, 0.174, 0.672])

    # ---------- 左面板: 分组成功率柱状图 ----------
    groups = ["立柱构建", "复合合成"]
    levels = ["简单", "中等", "困难"]
    vals = np.array([
        [0.60, 0.45, 0.10],
        [0.80, 0.30, 0.10],
    ])

    x = np.arange(len(groups))
    bar_w = 0.25
    offsets = [-0.275, 0.0, 0.275]

    for j, (label, off, c) in enumerate(zip(levels, offsets, colors["left"])):
        rects = ax1.bar(
            x + off,
            vals[:, j],
            width=bar_w,
            color=c,
            edgecolor="none",
            label=label,
            zorder=3,
        )
        for rect in rects:
            h = rect.get_height()
            ax1.text(
                rect.get_x() + rect.get_width() / 2.0,
                h + 0.018,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=9.0,
                color="#1A1A1A",
            )

    ax1.set_title("基准策略-L", fontsize=10.8, pad=6, color="#111111")
    ax1.set_xticks(x)
    ax1.set_xticklabels(groups, fontsize=9.5, color="#111111")
    ax1.set_yticks(np.linspace(0.0, 1.0, 6))
    ax1.set_yticklabels([f"{t:.1f}" for t in np.linspace(0.0, 1.0, 6)], fontsize=9.0, color="#111111")
    ax1.set_ylim(0.0, 1.12)
    ax1.set_xlim(-0.52, 1.52)

    leg = ax1.legend(
        loc="upper left",
        bbox_to_anchor=(0.015, 0.985),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#CCCCCC",
        framealpha=1.0,
        fontsize=8.8,
        handlelength=1.6,
        handleheight=0.85,
        labelspacing=0.32,
        borderpad=0.45,
        borderaxespad=0.3,
    )
    leg.get_frame().set_linewidth(0.7)

    # ---------- 面板标号 e ----------
    fig.text(
        0.493,
        0.862,
        "e",
        fontsize=16.0,
        fontweight="bold",
        color="#111111",
        ha="center",
        va="center",
    )

    # ---------- 中面板: 成本对比 ----------
    cats = ["人工", "自动"]
    cx = np.arange(len(cats))
    pair_colors = [colors["human"], colors["auto"]]

    cost_vals = [8.0, 1.0]
    ax2.bar(cx, cost_vals, width=0.56, color=pair_colors, edgecolor="none", zorder=3)
    ax2.set_title("成本对比", fontsize=9.8, pad=5, color="#111111")
    ax2.set_ylabel("成本（美元）", fontsize=9.6, labelpad=3, color="#111111")
    ax2.set_xticks(cx)
    ax2.set_xticklabels(cats, fontsize=9.2, color="#111111")
    ax2.set_yticks([0, 2, 4, 6, 8, 10])
    ax2.set_yticklabels(["0", "2", "4", "6", "8", "10"], fontsize=7.2, color="#111111")
    ax2.set_ylim(0, 10)
    ax2.set_xlim(-0.55, 1.55)

    # ---------- 右面板: 耗时对比 ----------
    time_vals = [60.0, 12.8]
    ax3.bar(cx, time_vals, width=0.56, color=pair_colors, edgecolor="none", zorder=3)
    ax3.set_title("耗时对比", fontsize=9.8, pad=5, color="#111111")
    ax3.set_ylabel("耗时（分钟）", fontsize=9.6, labelpad=2, color="#111111")
    ax3.set_xticks(cx)
    ax3.set_xticklabels(cats, fontsize=9.2, color="#111111")
    ax3.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
    ax3.set_yticklabels(["0", "10", "20", "30", "40", "50", "60", "70"], fontsize=7.2, color="#111111")
    ax3.set_ylim(0, 70)
    ax3.set_xlim(-0.55, 1.55)

    # 统一三面板边框与刻度样式
    for ax in (ax1, ax2, ax3):
        ax.set_facecolor("#FFFFFF")
        ax.tick_params(axis="both", which="major", direction="out", length=2.8, width=0.75, color="#1A1A1A", pad=2.5)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.75)
            spine.set_color("#1A1A1A")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
