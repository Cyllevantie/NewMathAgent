import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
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


def _resolve_colors(default_colors):
    n = len(default_colors)
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    if has_pal:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return [cmap(v) for v in np.linspace(0.12, 0.88, n)]
    return list(default_colors)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 7 个脱敏通用子网/功能域名称与原图精确主色
    labels = ["输入域", "执行域", "定向域", "响应域", "稳态域", "控制域", "基线域"]
    default_colors = [
        "#791287",  # 输入域
        "#4682B4",  # 执行域
        "#00760E",  # 定向域
        "#C33AFA",  # 响应域
        "#DCF8A4",  # 稳态域
        "#E69522",  # 控制域
        "#CD3E44",  # 基线域
    ]
    colors = _resolve_colors(default_colors)

    # 左右配对柱均值（按原图像素标尺 1:1 提取）
    means_left = np.array([0.1600, 0.1534, 0.1785, 0.1581, 0.1690, 0.1720, 0.1812])
    means_right = np.array([0.1575, 0.1506, 0.1724, 0.1544, 0.1596, 0.1663, 0.1765])

    # 显著性标注（组索引: 星号）
    sig_map = {
        2: "**",
        3: "*",
        4: "***",
        5: "**",
        6: "*",
    }

    # 为每组生成与原图分布形态一致且样本均值严格对齐柱高的合成观测点
    rng = np.random.default_rng(20250917)
    n_pts = 56
    stds_left = np.array([0.0062, 0.0046, 0.0062, 0.0052, 0.0076, 0.0056, 0.0062])
    stds_right = np.array([0.0060, 0.0048, 0.0062, 0.0055, 0.0074, 0.0058, 0.0064])
    lo_left = np.array([0.146, 0.143, 0.162, 0.145, 0.151, 0.157, 0.166])
    hi_left = np.array([0.179, 0.164, 0.190, 0.167, 0.190, 0.182, 0.190])
    lo_right = np.array([0.143, 0.140, 0.156, 0.141, 0.144, 0.153, 0.159])
    hi_right = np.array([0.175, 0.166, 0.184, 0.167, 0.181, 0.180, 0.188])

    def _sample_points(mu, sd, lo, hi, count):
        vals = rng.normal(mu, sd, size=count)
        vals = np.clip(vals, lo, hi)
        # 迭代微调使样本均值贴合柱高
        for _ in range(3):
            vals = np.clip(vals + (mu - vals.mean()), lo, hi)
        return vals

    def _sample_jitter(count, half_width=0.088):
        # 略微集中于柱中心，并含少量外扩抖动，复现原图蜂群观感
        j = rng.uniform(-half_width * 0.72, half_width * 0.72, size=count)
        extra = rng.normal(0.0, half_width * 0.25, size=count)
        return np.clip(j + extra, -half_width, half_width)

    # 创建与原图 998x475 (AR=2.101) 精确匹配的画布
    fig, ax = plt.subplots(figsize=(9.98, 4.75), dpi=100)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.154, right=0.957, bottom=0.196, top=0.886)

    x = np.arange(len(labels), dtype=float)
    bar_w = 0.358
    y_base = 0.1347

    for i in range(len(labels)):
        xl = x[i] - bar_w / 2.0
        xr = x[i] + bar_w / 2.0
        c = colors[i]

        # 左柱：高饱和实体填充 + 黑色细边
        ax.bar(
            xl,
            means_left[i] - y_base,
            width=bar_w,
            bottom=y_base,
            color=c,
            edgecolor="#141414",
            linewidth=1.1,
            zorder=2,
        )
        # 右柱：50% 半透明填充 + 同等半透明描边
        ax.bar(
            xr,
            means_right[i] - y_base,
            width=bar_w,
            bottom=y_base,
            color=c,
            edgecolor="#141414",
            linewidth=1.05,
            alpha=0.50,
            zorder=2,
        )

        # 叠加空心散点（复现原图细腻灰度圆环）
        yl = _sample_points(means_left[i], stds_left[i], lo_left[i], hi_left[i], n_pts)
        yr = _sample_points(means_right[i], stds_right[i], lo_right[i], hi_right[i], n_pts)
        jl = _sample_jitter(n_pts, half_width=0.095)
        jr = _sample_jitter(n_pts, half_width=0.095)

        ax.scatter(
            xl + jl,
            yl,
            s=30,
            facecolors="none",
            edgecolors="#262626",
            linewidths=0.72,
            alpha=0.45,
            zorder=3,
        )
        ax.scatter(
            xr + jr,
            yr,
            s=30,
            facecolors="none",
            edgecolors="#262626",
            linewidths=0.72,
            alpha=0.45,
            zorder=3,
        )

        # 显著性括号与星号
        if i in sig_map:
            stars = sig_map[i]
            top_bar = max(means_left[i], means_right[i])
            y_br = top_bar + 0.00145
            tick_h = 0.00055
            ax.plot(
                [xl, xl, xr, xr],
                [y_br - tick_h, y_br, y_br, y_br - tick_h],
                color="#141414",
                linewidth=1.25,
                solid_capstyle="butt",
                zorder=5,
            )
            ax.text(
                x[i],
                y_br + 0.00035,
                stars,
                ha="center",
                va="bottom",
                fontsize=15.0,
                fontweight="bold",
                color="#111111",
                path_effects=[pe.withStroke(linewidth=1.6, foreground="#FFFFFF", alpha=0.85)],
                zorder=6,
            )

    # 坐标轴与刻度设置
    ax.set_xlim(-0.69, 6.69)
    ax.set_ylim(y_base, 0.1915)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=13.5, color="#141414")
    yticks = [0.14, 0.15, 0.16, 0.17, 0.18, 0.19]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{v:.2f}" for v in yticks], fontsize=13.5, color="#141414")

    ax.set_ylabel("平均耦合强度", fontsize=16.0, color="#141414", labelpad=12)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(axis="both", which="major", direction="out", length=7.5, width=1.0, colors="#222222", pad=6)

    # 左上角面板标识
    fig.text(
        0.042,
        0.922,
        "e",
        fontsize=25,
        fontweight="heavy",
        color="#000000",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
