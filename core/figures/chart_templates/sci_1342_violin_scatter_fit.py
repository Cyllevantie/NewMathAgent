# -*- coding: utf-8 -*-
"""
d08884: 多工况观测占比分面小提琴散点图 (Sina / Violin-Jitter Plot)
1:1 复刻自 Nature Cancer 风格多组分布对比图，已完成中文脱敏。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color: str, factor: float = 0.72) -> tuple:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (r * factor, g * factor, b * factor)


def _tint(hex_color: str, white_mix: float = 0.88) -> tuple:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (
        r * (1.0 - white_mix) + white_mix,
        g * (1.0 - white_mix) + white_mix,
        b * (1.0 - white_mix) + white_mix,
    )


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    if _is_recolor_mode():
        pal = get_palette("auto")
        while len(pal) < 4:
            pal = list(pal) + list(pal)
        dot_colors = [pal[0], pal[1], pal[2]]
        violin_colors = [pal[0], pal[1], pal[2]]
        violin_alphas = [0.46, 0.44, 0.44]
        line_colors = [_darken(c, 0.68) for c in dot_colors]
        band_color = _tint(pal[3], 0.84)
        return dot_colors, violin_colors, violin_alphas, line_colors, band_color

    # 原图精确配色（probe 实测 + 视觉校准）
    dot_colors = ["#D5D5D5", "#FA3740", "#22577A"]
    violin_colors = ["#CBCBCB", "#F73F48", "#205679"]
    violin_alphas = [0.56, 0.46, 0.46]
    line_colors = ["#9E9E9E", "#CC1B24", "#153D58"]
    band_color = "#FDEBCC"
    return dot_colors, violin_colors, violin_alphas, line_colors, band_color


def _sample_mixture(rng: np.random.Generator, specs, n_clip=(0.0, 1.0)) -> np.ndarray:
    """按多个高斯/均匀/Beta 成分混合采样并严格裁剪到目标范围 [lo, hi]。"""
    parts = []
    for kind, params in specs:
        if kind == "n":
            mu, sd, k = params
            parts.append(np.clip(rng.normal(mu, sd, k), n_clip[0], n_clip[1]))
        elif kind == "u":
            lo, hi, k = params
            parts.append(rng.uniform(lo, hi, k))
        elif kind == "b":
            a, b, k = params
            parts.append(np.clip(rng.beta(a, b, k), n_clip[0], n_clip[1]))
        elif kind == "pts":
            parts.append(np.asarray(params, dtype=float))
    return np.clip(np.concatenate(parts), 0.0, 1.0)


def _build_dataset():
    """构造与原图 12 组 × 3 簇群分布密度、样本量与极值高度一致的合成观测数据。"""
    rng = np.random.default_rng(20260418)

    # 每组顺序: [簇群 A (灰), 簇群 B (红), 典型特征簇 (蓝)]
    # 每个条目为 (clip_range, specs) 以防止随机长尾破坏原图轮廓
    raw_specs = {
        "工况A": [
            ((0.0, 0.36), [("b", (1.0, 5.2, 58)), ("u", (0.0, 0.04, 14)), ("pts", [0.35, 0.38, 0.40])]),
            ((0.0, 0.92), [("n", (0.48, 0.22, 62)), ("u", (0.0, 0.92, 22)), ("pts", [0.0, 0.01, 0.87, 0.88, 1.0, 1.0])]),
            ((0.0, 0.95), [("n", (0.36, 0.22, 68)), ("u", (0.0, 0.95, 24)), ("pts", [0.0, 0.0, 0.94, 0.98, 1.0])]),
        ],
        "工况B": [
            ((0.0, 0.14), [("u", (0.0, 0.09, 8)), ("pts", [0.14])]),
            ((0.0, 1.0), [("pts", [0.07, 0.11, 0.15, 0.26, 0.33, 0.34, 0.59, 0.65, 0.66])]),
            ((0.0, 1.0), [("pts", [0.20, 0.40, 0.62, 0.64, 0.66, 0.67, 0.68, 0.80, 0.86, 0.87])]),
        ],
        "工况C": [
            ((0.0, 1.0), [("pts", [0.01, 0.04, 0.05, 0.06, 0.07, 0.09, 0.17, 0.21])]),
            ((0.0, 1.0), [("pts", [0.08, 0.09, 0.10, 0.16, 0.26, 0.29, 0.30, 0.31, 0.45, 0.51])]),
            ((0.0, 1.0), [("pts", [0.28, 0.49, 0.53, 0.64, 0.65, 0.82, 0.83, 0.90])]),
        ],
        "工况D": [
            ((0.0, 0.22), [("b", (1.2, 4.5, 22)), ("pts", [0.0, 0.22, 0.23])]),
            ((0.0, 0.27), [("n", (0.19, 0.045, 22)), ("pts", [0.0, 0.02, 0.07, 0.29])]),
            ((0.62, 0.92), [("n", (0.77, 0.055, 20)), ("pts", [0.48, 0.59, 0.62, 0.88, 0.90, 0.98, 1.0])]),
        ],
        "工况E": [
            ((0.0, 1.0), [("pts", [0.03, 0.06, 0.09, 0.13, 0.15, 0.16, 0.19])]),
            ((0.0, 1.0), [("pts", [0.16, 0.20, 0.37, 0.39, 0.45, 0.46, 0.47])]),
            ((0.0, 1.0), [("pts", [0.34, 0.39, 0.44, 0.47, 0.56, 0.69, 0.70, 0.82])]),
        ],
        "工况F": [
            ((0.0, 0.25), [("b", (0.9, 5.2, 30)), ("u", (0.0, 0.05, 8)), ("pts", [0.37, 0.55, 0.69])]),
            ((0.0, 0.26), [("b", (1.4, 6.2, 34)), ("pts", [0.27, 0.30, 0.32, 0.34, 0.38, 0.41])]),
            ((0.38, 0.96), [("n", (0.83, 0.09, 26)), ("u", (0.38, 0.74, 14)), ("pts", [0.09, 0.12, 0.28, 0.98])]),
        ],
        "工况G": [
            ((0.0, 0.42), [("b", (1.15, 4.2, 66)), ("u", (0.0, 0.06, 10)), ("pts", [0.45, 0.49, 0.55, 0.58])]),
            ((0.0, 0.76), [("n", (0.28, 0.18, 60)), ("u", (0.02, 0.75, 22)), ("pts", [0.80, 0.88])]),
            ((0.04, 0.94), [("n", (0.72, 0.19, 56)), ("u", (0.04, 0.56, 30)), ("pts", [0.0, 0.01, 0.96])]),
        ],
        "工况H": [
            ((0.0, 1.0), [("pts", [0.13, 0.15, 0.20, 0.22, 0.28, 0.29])]),
            ((0.0, 1.0), [("pts", [0.31, 0.56, 0.58, 0.61, 0.62, 0.64, 0.66, 0.68])]),
            ((0.0, 1.0), [("pts", [0.02, 0.05, 0.08, 0.16, 0.18, 0.30, 0.56])]),
        ],
        "工况I": [
            ((0.0, 1.0), [("pts", [0.01, 0.08, 0.14, 0.17, 0.19, 0.26, 0.28])]),
            ((0.0, 1.0), [("pts", [0.05, 0.11, 0.19, 0.23, 0.29, 0.32, 0.39, 0.58, 0.61, 0.66])]),
            ((0.0, 1.0), [("pts", [0.14, 0.22, 0.44, 0.49, 0.51, 0.52, 0.88, 0.90])]),
        ],
        "工况J": [
            ((0.0, 0.28), [("b", (1.2, 5.0, 32)), ("u", (0.0, 0.04, 6)), ("pts", [0.27, 0.29, 0.42])]),
            ((0.04, 0.56), [("n", (0.31, 0.13, 42)), ("pts", [0.0, 0.01, 0.09, 0.57, 0.59, 0.70])]),
            ((0.28, 0.95), [("n", (0.72, 0.15, 36)), ("u", (0.28, 0.58, 12)), ("pts", [0.04, 0.97, 1.0])]),
        ],
        "工况K": [
            ((0.0, 0.09), [("b", (0.9, 6.0, 12)), ("pts", [0.0, 0.0, 0.01, 0.05, 0.08, 0.20])]),
            ((0.0, 1.0), [("pts", [0.03, 0.04, 0.05, 0.06, 0.14, 0.22, 0.23, 0.25, 0.26, 0.40, 0.46, 0.49, 0.55, 0.87])]),
            ((0.0, 1.0), [("pts", [0.13, 0.30, 0.41, 0.50, 0.54, 0.68, 0.75, 0.76, 0.83, 0.87, 0.94, 0.95, 0.97])]),
        ],
        "工况L": [
            ((0.0, 1.0), [("pts", [0.03, 0.04, 0.05])]),
            ((0.0, 1.0), [("pts", [0.13, 0.16, 0.17, 0.18])]),
            ((0.0, 1.0), [("pts", [0.76, 0.79, 0.80, 0.84])]),
        ],
    }

    labels = list(raw_specs.keys())
    data = {lbl: [_sample_mixture(rng, s, n_clip=cr) for cr, s in raw_specs[lbl]] for lbl in labels}
    return labels, data, rng


def _sina_offsets(y_vals: np.ndarray, kde_fn, max_d: float, half_w: float,
                  rng: np.random.Generator) -> np.ndarray:
    """在局部 KDE 轮廓宽度内生成均匀分散、自然避免堆叠的 sina 水平偏移。"""
    n = len(y_vals)
    if n <= 1:
        return np.zeros(n)
    order = np.argsort(y_vals)
    y_sorted = y_vals[order]
    offsets = np.zeros(n)
    placed_x = []
    placed_y = []

    y_tol = 0.036
    x_min_gap = 0.048

    for idx_pos, orig_idx in enumerate(order):
        yv = y_sorted[idx_pos]
        local_w = float(kde_fn([yv])[0]) / max_d * half_w if max_d > 0 else half_w
        local_w = max(local_w * 0.86, half_w * 0.24)
        if n <= 5:
            local_w = half_w * 0.52

        # 候选位置中选最不与近邻重合的水平坐标
        n_cand = 19
        cands = np.linspace(-local_w, local_w, n_cand)
        cands = cands + rng.uniform(-local_w * 0.06, local_w * 0.06, size=n_cand)
        cands = np.clip(cands, -local_w, local_w)

        if not placed_y:
            chosen = cands[n_cand // 2]
        else:
            py = np.asarray(placed_y)
            px = np.asarray(placed_x)
            near = np.abs(py - yv) < y_tol
            if not np.any(near):
                chosen = rng.uniform(-local_w * 0.45, local_w * 0.45)
            else:
                ny = py[near]
                nx = px[near]
                # 计算每个候选点到已有近邻点的加权最小距离
                dx = (cands[:, None] - nx[None, :]) / x_min_gap
                dy = (yv - ny[None, :]) / y_tol
                dist2 = dx * dx + dy * dy
                min_d = np.min(dist2, axis=1)
                # 轻微偏好居中，避免全部挤在边缘
                center_bias = 0.04 * (cands / (local_w + 1e-9)) ** 2
                chosen = cands[int(np.argmax(min_d - center_bias))]

        offsets[orig_idx] = chosen
        placed_x.append(chosen)
        placed_y.append(yv)
    return offsets


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d08884.png")
    )

    labels, data, rng = _build_dataset()
    dot_colors, violin_colors, violin_alphas, line_colors, band_color = _get_colors()
    legend_names = ["簇群 A", "簇群 B", "典型特征簇"]

    # 调整画布尺寸与留白，使 tight 裁剪后的宽高比 1:1 精准贴合原图 1747x593 (AR=2.946)
    fig = plt.figure(figsize=(11.65, 4.55), facecolor="#FFFFFF")
    ax = fig.add_axes([0.088, 0.145, 0.892, 0.555], facecolor="#FFFFFF")

    n_groups = len(labels)
    group_spacing = 1.0
    sub_offsets = [-0.265, 0.0, 0.265]
    max_half_w = 0.118

    # 1. 交替背景色带（第 0, 2, 4, 6, 8, 10 组）
    band_w = 0.88
    for gi in range(n_groups):
        if gi % 2 == 0:
            rect = mpatches.Rectangle(
                (gi * group_spacing - band_w / 2.0, 0.0),
                band_w,
                1.0,
                facecolor=band_color,
                edgecolor="none",
                zorder=0,
            )
            ax.add_patch(rect)

    # 2. 绘制各组各簇群的小提琴密度 + 分位线 + 散点
    for gi, lbl in enumerate(labels):
        cx_group = gi * group_spacing
        for si in range(3):
            vals = data[lbl][si]
            xc = cx_group + sub_offsets[si]
            n_pts = len(vals)
            vmin, vmax = float(np.min(vals)), float(np.max(vals))
            span = max(vmax - vmin, 1e-4)

            if n_pts >= 3 and span > 0.015:
                # 稍微收紧带宽以呈现原图的精细双峰/葫芦形轮廓
                bw_factor = 0.42 if n_pts >= 30 else (0.50 if n_pts >= 10 else 0.58)
                kde = gaussian_kde(vals, bw_method=bw_factor)
                y_grid = np.linspace(max(0.0, vmin - 0.004), min(1.0, vmax + 0.004), 160)
                d_grid = kde(y_grid)
                max_d = float(np.max(d_grid))
                w_scale = max_half_w * (0.98 if n_pts >= 25 else (0.90 if n_pts >= 7 else 0.72))
                w_grid = (d_grid / max_d) * w_scale

                ax.fill_betweenx(
                    y_grid,
                    xc - w_grid,
                    xc + w_grid,
                    facecolor=violin_colors[si],
                    alpha=violin_alphas[si],
                    edgecolor="none",
                    linewidth=0.0,
                    zorder=2,
                )

                # 四分位线与中位线（裁剪在对应高度的轮廓宽度内）
                q25, q50, q75 = np.percentile(vals, [25, 50, 75])
                for qv, lw in ((q25, 0.85), (q50, 1.35), (q75, 0.85)):
                    qw = float(kde([qv])[0]) / max_d * w_scale
                    if qw > 0.008:
                        ax.plot(
                            [xc - qw, xc + qw],
                            [qv, qv],
                            color=line_colors[si],
                            linewidth=lw,
                            solid_capstyle="butt",
                            zorder=3,
                        )

                dx = _sina_offsets(vals, kde, max_d, w_scale, rng)
            else:
                dx = np.linspace(-0.04, 0.04, n_pts) if n_pts > 1 else np.zeros(n_pts)

            ax.scatter(
                xc + dx,
                vals,
                s=25.0,
                facecolor=dot_colors[si],
                edgecolor="#1A1A1A",
                linewidths=0.68,
                zorder=4,
                clip_on=False,
            )

    # 3. 坐标轴范围、刻度与框线
    ax.set_xlim(-0.56, n_groups - 0.44)
    ax.set_ylim(0.0, 1.0)

    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=11.0, color="#111111")
    ax.set_ylabel("观测占比", fontsize=12.5, color="#111111", labelpad=9)

    ax.set_xticks(np.arange(n_groups) * group_spacing)
    ax.set_xticklabels(labels, fontsize=10.8, color="#111111")

    ax.tick_params(axis="y", direction="out", length=6.5, width=0.85, color="#222222", pad=6)
    ax.tick_params(axis="x", direction="out", length=4.5, width=0.85, color="#222222", pad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#222222")

    # 4. 顶部面板标号、标题与图例（与原图 1:1 对齐）
    fig.text(
        0.042, 0.905, "b",
        fontsize=16.5, fontweight="bold", color="#000000",
        va="top", ha="left",
    )
    fig.text(
        0.095, 0.818, "主系统多工况样本",
        fontsize=13.5, fontweight="normal", color="#111111",
        va="center", ha="left",
    )

    legend_handles = [
        mpatches.Patch(
            facecolor=dot_colors[i],
            edgecolor="#1A1A1A",
            linewidth=0.88,
            label=legend_names[i],
        )
        for i in range(3)
    ]
    fig.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(0.335, 0.818),
        ncol=3,
        frameon=False,
        fontsize=12.6,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.55,
        columnspacing=1.60,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
