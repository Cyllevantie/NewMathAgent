import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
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


def _resolve_colors_6() -> tuple[list[str], bool]:
    base_6 = ["#5D9BD6", "#91C3E6", "#BDD7EE", "#A5A5A5", "#FFE699", "#FFC000"]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [mcolors.to_hex(cmap(v)) for v in np.linspace(0.10, 0.90, 6)], True
    has_custom = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_custom:
        pal = get_palette("auto")
        if pal:
            return [mcolors.to_hex(pal[i % len(pal)]) for i in range(6)], True
    return base_6, False


def _text_color(hex_color: str, is_recolored: bool) -> str:
    if not is_recolored:
        return "#111111"
    r, g, b = mcolors.to_rgb(hex_color)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#FFFFFF" if lum < 0.30 else "#111111"


def main() -> None:
    colors_6, is_recolored = _resolve_colors_6()
    colors_5 = [colors_6[0], colors_6[2], colors_6[3], colors_6[4], colors_6[5]]

    row_labels = ["开始介入", "不变-是", "波动状态", "不变-否", "停止介入", "总计"]
    # Exact vertical spacing matching reference: pitch = 1.0, extra gap above Total
    y_pos = np.array([6.0, 5.0, 4.0, 3.0, 2.0, 0.0], dtype=float)
    bar_h = 0.70

    panels = [
        {
            "tag": "a",
            "box": [0.160, 0.873, 0.790, 0.119],
            "xlabel": r"冬季稳态保温比例 (%) (Cramer's $V$ = 0.246; $P$ < 0.001)",
            "colors": colors_5,
            "legend": ["转为偏冷", "不变-偏冷", "波动状态", "不变-达标", "转为达标"],
            "legend_rows": 1,
            "legend_colspacing": 2.0,
            "legend_gap_fig": 0.045,
            "data": np.array([
                [3, 66, 5, 7, 20],
                [4, 56, 5, 11, 24],
                [8, 28, 13, 25, 27],
                [3, 12, 6, 47, 33],
                [8, 26, 6, 32, 28],
                [5, 28, 7, 32, 29],
            ], dtype=float),
        },
        {
            "tag": "b",
            "box": [0.160, 0.674, 0.790, 0.127],
            "xlabel": r"降载节能启停比例 (%) (Cramer's $V$ = 0.169; $P$ < 0.001)",
            "colors": colors_6,
            "legend": [
                "开始/增加频次",
                "不变-无备选方案",
                "不变-经常/有时",
                "波动状态",
                "不变-从不/极少",
                "停止/降低频次",
            ],
            "legend_rows": 2,
            "legend_colspacing": 2.3,
            "legend_gap_fig": 0.044,
            "data": np.array([
                [5, 2, 16, 30, 10, 37],
                [5, 2, 11, 32, 11, 39],
                [9, 2, 28, 27, 9, 26],
                [9, 10, 29, 15, 20, 17],
                [8, 6, 26, 16, 18, 26],
                [8, 6, 24, 20, 16, 26],
            ], dtype=float),
        },
        {
            "tag": "c",
            "box": [0.160, 0.460, 0.790, 0.124],
            "xlabel": r"账单逾期比例 (%) (Cramer's $V$ = 0.187; $P$ < 0.001)",
            "colors": colors_5,
            "legend": ["开始/增加频次", "不变-是", "波动状态", "不变-否", "停止/降低频次"],
            "legend_rows": 1,
            "legend_colspacing": 1.9,
            "legend_gap_fig": 0.045,
            "data": np.array([
                [4, 19, 14, 23, 40],
                [4, 14, 27, 15, 40],
                [8, 9, 18, 46, 19],
                [6, 5, 9, 56, 24],
                [6, 4, 11, 57, 22],
                [6, 8, 14, 46, 27],
            ], dtype=float),
        },
        {
            "tag": "d",
            "box": [0.160, 0.264, 0.790, 0.126],
            "xlabel": r"运行异常或损耗比例 (%) (Cramer's $V$ = 0.112; $P$ < 0.001)",
            "colors": colors_5,
            "legend": ["异常增加", "不变-轻至重度异常", "波动状态", "不变-无异常", "异常降低"],
            "legend_rows": 1,
            "legend_colspacing": 1.85,
            "legend_gap_fig": 0.045,
            "data": np.array([
                [8, 21, 14, 20, 38],
                [12, 18, 13, 17, 40],
                [14, 31, 15, 15, 26],
                [16, 21, 18, 21, 24],
                [8, 37, 17, 17, 21],
                [13, 24, 16, 19, 28],
            ], dtype=float),
        },
        {
            "tag": "e",
            "box": [0.160, 0.064, 0.790, 0.129],
            "xlabel": r"系统波动风险比例 (%) (Cramer's $V$ = 0.012; $P$ < 0.001)",
            "colors": colors_5,
            "legend": ["风险升高", "不变-轻至重度风险", "波动状态", "不变-无风险", "状态改善"],
            "legend_rows": 1,
            "legend_colspacing": 1.85,
            "legend_gap_fig": 0.045,
            "data": np.array([
                [4, 6, 22, 27, 41],
                [7, 6, 15, 33, 39],
                [9, 11, 17, 39, 24],
                [9, 9, 13, 48, 20],
                [8, 15, 17, 36, 24],
                [8, 10, 16, 40, 26],
            ], dtype=float),
        },
    ]

    fig = plt.figure(figsize=(7.02, 11.22), facecolor="#FFFFFF")

    for p in panels:
        x0, y0, w, h = p["box"]
        ax = fig.add_axes([x0, y0, w, h])
        ax.set_facecolor("#FFFFFF")

        data = p["data"]
        colors = p["colors"]
        row_sums = data.sum(axis=1, keepdims=True)
        widths = data / row_sums * 100.0

        lefts = np.zeros(len(y_pos), dtype=float)
        for j in range(data.shape[1]):
            vals = data[:, j]
            ws = widths[:, j]
            c = colors[j]
            tc = _text_color(c, is_recolored)
            ax.barh(
                y_pos,
                ws,
                left=lefts,
                height=bar_h,
                color=c,
                edgecolor="none",
                linewidth=0.0,
            )
            for i in range(len(y_pos)):
                val_int = int(round(vals[i]))
                cx = lefts[i] + ws[i] * 0.5
                cy = y_pos[i]
                if val_int <= 2:
                    fs = 5.2
                elif val_int <= 3:
                    fs = 6.2
                elif val_int <= 4:
                    fs = 6.8
                else:
                    fs = 7.4
                ax.text(
                    cx,
                    cy,
                    f"{val_int}%",
                    ha="center",
                    va="center",
                    fontsize=fs,
                    color=tc,
                    fontweight="normal",
                    clip_on=False,
                )
            lefts += ws

        ax.set_xlim(0.0, 100.0)
        ax.set_ylim(-0.48, 6.40)
        ax.set_xticks(np.arange(0, 101, 10))
        ax.set_xticklabels([str(x) for x in range(0, 101, 10)], fontsize=7.6, color="#111111")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(row_labels, fontsize=8.0, color="#111111")

        ax.set_ylabel("资源支持状态", fontsize=8.2, color="#111111", labelpad=5.0)
        ax.set_xlabel(p["xlabel"], fontsize=8.2, color="#111111", labelpad=3.2)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#222222")
        ax.spines["bottom"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["left"].set_bounds(-0.48, 6.35)
        ax.spines["bottom"].set_bounds(0.0, 100.0)

        ax.tick_params(axis="x", length=3.0, width=0.75, color="#222222", pad=2.2)
        ax.tick_params(axis="y", length=3.0, width=0.75, color="#222222", pad=3.2)

        # Panel letter tag aligned at far left near top of panel
        fig.text(
            0.012,
            y0 + h + 0.002,
            p["tag"],
            fontsize=11.5,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="top",
        )

        # Legend cleanly spaced below xlabel (uniform figure-fraction offset)
        legend_anchor_y = -p["legend_gap_fig"] / h
        handles = [
            Patch(facecolor=colors[k], edgecolor="none", label=p["legend"][k])
            for k in range(len(colors))
        ]
        if p["legend_rows"] == 1:
            ax.legend(
                handles=handles,
                loc="upper center",
                bbox_to_anchor=(0.50, legend_anchor_y),
                ncol=len(handles),
                frameon=False,
                fontsize=7.3,
                handlelength=0.95,
                handleheight=0.90,
                handletextpad=0.38,
                columnspacing=p["legend_colspacing"],
                borderaxespad=0.0,
                borderpad=0.0,
            )
        else:
            # Two-row legend with row-major order:
            # Row 1: 0, 1, 2; Row 2: 3, 4, 5
            # Matplotlib fills columns top-to-bottom: [0, 3, 1, 4, 2, 5]
            row_major_handles = [
                handles[0], handles[3],
                handles[1], handles[4],
                handles[2], handles[5],
            ]
            ax.legend(
                handles=row_major_handles,
                loc="upper center",
                bbox_to_anchor=(0.50, legend_anchor_y),
                ncol=3,
                frameon=False,
                fontsize=7.3,
                handlelength=0.95,
                handleheight=0.90,
                handletextpad=0.38,
                columnspacing=p["legend_colspacing"],
                labelspacing=0.45,
                borderaxespad=0.0,
                borderpad=0.0,
            )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
