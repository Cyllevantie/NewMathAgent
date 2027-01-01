# -*- coding: utf-8 -*-
"""1:1 复刻模板 d00369：聚类热图与四联富集条形复合面板（Science 风格）。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格使用原图取色；环境变量注入时自动切换顶刊色板与连续色图。"""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # 原图精确采样色（条带略深、柱体略亮）
    strip_default = ["#6B99D4", "#2F308D", "#B89BCB", "#00AAD6"]
    bar_default = ["#76ABDD", "#3F49A0", "#C8AED5", "#0AB8DD"]

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + strip_default[len(pal):]
        strip_colors = [pal[i] for i in range(4)]
        bar_colors = [pal[i] for i in range(4)]
    else:
        strip_colors = strip_default
        bar_colors = bar_default

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        # 原图经典紫-黑-黄（-1.25 -> 0 -> +1.25）
        cmap = LinearSegmentedColormap.from_list(
            "science_purple_black_yellow",
            [
                (0.00, "#761B78"),
                (0.22, "#5E1E63"),
                (0.45, "#19101A"),
                (0.50, "#060807"),
                (0.58, "#221E0A"),
                (0.78, "#C6B018"),
                (1.00, "#E6CF0D"),
            ],
            N=256,
        )
    return strip_colors, bar_colors, cmap


def _build_heatmap_matrix(seed=202604):
    """合成与原图聚类结构、子重复列条纹与对比度高度一致的 417x12 矩阵。"""
    rng = np.random.default_rng(seed)
    n_cols = 12  # 4 组工况 × 3 个平行样本

    def _rows_from_profile(n_rows, profile, noise=0.42, row_amp=0.35, spike_prob=0.18):
        base = np.tile(np.asarray(profile, dtype=float), (n_rows, 1))
        # 每行随机强度缩放 + 独立高频噪声，营造真实组学条纹肌理
        scale = rng.normal(1.0, row_amp, size=(n_rows, 1))
        scale = np.clip(scale, 0.35, 1.65)
        mat = base * scale + rng.normal(0.0, noise, size=(n_rows, n_cols))
        # 少量随机高亮/低谷行增强层次
        mask = rng.random((n_rows, n_cols)) < spike_prob
        mat[mask] += rng.normal(0.0, 0.52, size=int(mask.sum()))
        return mat

    # 簇群 A（144 行）：基准(-)左上高亮，扰动(-)第 3 组强高亮，(+)两组整体偏紫低值
    a_top = _rows_from_profile(
        18, [0.40, 0.85, 0.80, -0.55, -0.60, -0.50, 0.65, 0.72, 0.22, -0.55, -0.68, -0.62],
        noise=0.56, row_amp=0.35, spike_prob=0.22,
    )
    a_mid1 = _rows_from_profile(
        24, [0.68, 0.78, 0.85, -0.72, -0.68, -0.62, 0.30, 0.35, 0.12, -0.72, -0.68, -0.58],
        noise=0.54, row_amp=0.36, spike_prob=0.22,
    )
    a_mid2 = _rows_from_profile(
        24, [-0.15, -0.10, 0.12, -0.78, -0.70, -0.60, 0.92, 1.02, 0.72, -0.78, -0.72, -0.62],
        noise=0.52, row_amp=0.32, spike_prob=0.20,
    )
    a_mid3 = _rows_from_profile(
        48, [-0.22, -0.26, -0.08, -0.65, -0.66, -0.56, 1.08, 1.05, 0.78, -0.80, -0.74, -0.62],
        noise=0.50, row_amp=0.30, spike_prob=0.20,
    )
    a_bot = _rows_from_profile(
        30, [0.58, 0.64, 0.10, -0.55, -0.62, -0.52, 0.92, 0.74, 0.12, -0.80, -0.84, -0.72],
        noise=0.54, row_amp=0.35, spike_prob=0.22,
    )
    cl_a = np.vstack([a_top, a_mid1, a_mid2, a_mid3, a_bot])

    # 簇群 B（105 行）：基准(+)第 2 组强高亮且随行向右侧偏移，扰动(-)/(+)整体强紫低值
    b_top = _rows_from_profile(
        28, [0.12, -0.12, 0.22, 0.85, 1.02, 0.62, -0.88, -0.82, -0.68, -0.75, -0.68, -0.52],
        noise=0.54, row_amp=0.34, spike_prob=0.22,
    )
    b_mid = _rows_from_profile(
        42, [-0.08, -0.16, 0.28, 0.76, 1.12, 1.02, -0.84, -0.90, -0.80, -0.78, -0.64, -0.32],
        noise=0.52, row_amp=0.32, spike_prob=0.22,
    )
    b_bot = _rows_from_profile(
        35, [-0.10, 0.08, 0.48, 0.72, 1.00, 1.08, -0.82, -0.88, -0.84, -0.72, -0.74, -0.55],
        noise=0.54, row_amp=0.34, spike_prob=0.22,
    )
    cl_b = np.vstack([b_top, b_mid, b_bot])

    # 簇群 C（80 行）：扰动(+)第 4 组强高亮，其余三组整体偏暗紫
    c_top = _rows_from_profile(
        30, [-0.42, -0.38, -0.30, -0.48, -0.38, -0.22, -0.45, -0.54, -0.28, 0.92, 1.02, 0.76],
        noise=0.56, row_amp=0.36, spike_prob=0.22,
    )
    c_mid = _rows_from_profile(
        25, [-0.30, -0.44, -0.36, -0.42, -0.32, -0.20, -0.52, -0.48, -0.38, 0.74, 1.05, 0.98],
        noise=0.56, row_amp=0.36, spike_prob=0.22,
    )
    c_bot = _rows_from_profile(
        25, [-0.38, -0.32, -0.40, -0.50, -0.42, -0.16, -0.48, -0.45, -0.32, 0.58, 1.00, 1.08],
        noise=0.56, row_amp=0.36, spike_prob=0.22,
    )
    cl_c = np.vstack([c_top, c_mid, c_bot])

    # 簇群 D（88 行）：前半段基准(+)高亮，后半段第 3 组最右列出现鲜明黄色竖带
    d_top = _rows_from_profile(
        48, [0.08, -0.06, 0.22, 0.82, 0.96, 0.84, -0.74, -0.78, -0.58, -0.84, -0.80, -0.68],
        noise=0.54, row_amp=0.34, spike_prob=0.22,
    )
    d_bot = _rows_from_profile(
        40, [-0.14, -0.20, -0.08, -0.30, -0.32, -0.24, -0.68, -0.58, 1.18, -0.84, -0.78, -0.68],
        noise=0.46, row_amp=0.28, spike_prob=0.18,
    )
    cl_d = np.vstack([d_top, d_bot])

    # 在各簇内做轻微层级排序混合，避免生硬切块感
    def _gentle_shuffle(block, jitter=0.35):
        order = np.argsort(np.arange(len(block)) / max(len(block), 1) + rng.normal(0, jitter, len(block)))
        return block[order]

    full = np.vstack([
        _gentle_shuffle(cl_a, 0.12),
        _gentle_shuffle(cl_b, 0.18),
        _gentle_shuffle(cl_c, 0.22),
        _gentle_shuffle(cl_d, 0.14),
    ])
    # 行内 z-score 标准化后裁剪至 [-1.25, 1.25]
    full = full - full.mean(axis=1, keepdims=True)
    std = full.std(axis=1, keepdims=True)
    std[std < 1e-6] = 1.0
    full = (full / std) * 0.82
    full = np.clip(full, -1.25, 1.25)
    counts = [len(cl_a), len(cl_b), len(cl_c), len(cl_d)]
    return full, counts


def build_figure(out_png: Path):
    strip_colors, bar_colors, cmap = _resolve_colors()
    mat, counts = _build_heatmap_matrix()
    n_rows, n_cols = mat.shape

    # 原图宽高比 838 / 1436 = 0.5836；紧裁切补偿微扩画布宽至 6.12
    fig = plt.figure(figsize=(6.12, 10.0), facecolor="#FFFFFF")

    # ─── 左侧面板 D：簇群色条 + 高密热图 + 顶部双层分组 + 底部色标 ───
    hm_left = 0.145
    hm_right = 0.415
    hm_width = hm_right - hm_left
    hm_bottom = 0.072
    hm_top = 0.896
    hm_height = hm_top - hm_bottom

    strip_width = 0.017
    strip_left = hm_left - strip_width

    # 面板标签 D / E
    fig.text(0.068, 0.946, "D", fontsize=11.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.428, 0.946, "E", fontsize=11.5, fontweight="bold", color="#111111", ha="left", va="center")

    # 簇群色条
    ax_strip = fig.add_axes([strip_left, hm_bottom, strip_width, hm_height])
    ax_strip.set_xlim(0, 1)
    ax_strip.set_ylim(n_rows, 0)
    ax_strip.axis("off")

    cluster_names = ["簇群 A", "簇群 B", "簇群 C", "簇群 D"]
    y_cursor = 0
    for idx, cnt in enumerate(counts):
        ax_strip.add_patch(
            plt.Rectangle((0, y_cursor), 1.0, cnt, facecolor=strip_colors[idx], edgecolor="none")
        )
        y_mid = y_cursor + cnt / 2.0
        y_frac = hm_top - (y_mid / n_rows) * hm_height
        fig.text(
            strip_left - 0.012,
            y_frac,
            cluster_names[idx],
            rotation=90,
            fontsize=10.8,
            color="#111111",
            ha="right",
            va="center",
        )
        y_cursor += cnt

    # 热图主体
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    ax_hm.imshow(
        mat,
        aspect="auto",
        cmap=cmap,
        vmin=-1.25,
        vmax=1.25,
        interpolation="nearest",
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.45)
        sp.set_edgecolor("#444444")

    # 顶部双层条件表头（完全脱敏，通用系统/工况术语）
    sub_y = hm_top + 0.016
    grp_y = hm_top + 0.044
    line_grp_y = hm_top + 0.032
    line_sub_y = hm_top + 0.006

    # 左侧激励标签
    fig.text(strip_left - 0.008, sub_y, "激励", fontsize=9.8, color="#111111", ha="right", va="center")

    # 上层两大组
    g1_cx = hm_left + hm_width * 0.25
    g2_cx = hm_left + hm_width * 0.75
    fig.text(g1_cx, grp_y, r"$M^{+/+}$", fontsize=11.0, color="#111111", ha="center", va="center")
    fig.text(g2_cx, grp_y, r"$M^{-/-}$", fontsize=11.0, color="#111111", ha="center", va="center")

    # 顶层水平分组线
    gap = hm_width * 0.025
    for x0, x1 in [
        (hm_left + gap * 0.2, hm_left + hm_width * 0.5 - gap * 0.6),
        (hm_left + hm_width * 0.5 + gap * 0.6, hm_right - gap * 0.2),
    ]:
        fig.add_artist(Line2D([x0, x1], [line_grp_y, line_grp_y], transform=fig.transFigure, color="#111111", lw=0.85))

    # 下层 4 个亚组符号与短线
    sub_labels = ["−", "+", "−", "+"]
    for i, sym in enumerate(sub_labels):
        x0 = hm_left + (i * 0.25) * hm_width + gap * 0.4
        x1 = hm_left + ((i + 1) * 0.25) * hm_width - gap * 0.4
        cx = 0.5 * (x0 + x1)
        fig.text(cx, sub_y, sym, fontsize=10.5, color="#111111", ha="center", va="center")
        fig.add_artist(Line2D([x0, x1], [line_sub_y, line_sub_y], transform=fig.transFigure, color="#111111", lw=0.85))

    # 底部水平色标（左 1.25 黄 -> 中 0 黑 -> 右 -1.25 紫，与原图严格一致）
    cb_left = hm_left + hm_width * 0.165
    cb_width = hm_width * 0.635
    cb_bottom = 0.0565
    cb_height = 0.0082
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_width, cb_height])
    grad = np.linspace(1.0, 0.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    fig.text(cb_left - 0.008, cb_bottom + cb_height / 2, "1.25", fontsize=9.8, color="#111111", ha="right", va="center")
    fig.text(cb_left + cb_width + 0.008, cb_bottom + cb_height / 2, "-1.25", fontsize=9.8, color="#111111", ha="left", va="center")
    fig.text(cb_left + cb_width / 2, cb_bottom - 0.0155, "z 分值", fontsize=9.8, color="#111111", ha="center", va="center")

    # ─── 右侧面板 E：四联水平富集条形图 ───
    # 全部条目术语已脱敏为通用系统/信号/工况/模块术语
    panel_data = [
        (
            "簇群 A",
            [
                "核心响应通路 α\n经由调控网络 β",
                "外部扰动\n负向响应",
                "界面状态\n协同迁移",
                "增益信号\n正向调控",
                "稳态校验通道",
            ],
            [4.65, 3.15, 3.15, 2.65, 2.20],
        ),
        (
            "簇群 B",
            [
                "稳态储备\n平衡机制",
                "核心模块 C1\n信号传导",
                "早期刺激\n应答通道",
                "基础负荷\n转化过程",
                "结构重构过程",
            ],
            [11.20, 3.10, 1.40, 1.25, 1.20],
        ),
        (
            "簇群 C",
            [
                "主控靶点集合",
                "阶段二至终态\n校验门控",
                "低供能工况",
                "对称调度架构",
                "核心模块 C1\n信号传导",
            ],
            [6.55, 5.95, 0.48, 0.30, 0.26],
        ),
        (
            "簇群 D",
            [
                "干扰抑制 α\n响应机制",
                "干扰抑制 γ\n响应机制",
                "异常构象\n应激响应",
                "核心响应通路 α\n经由调控网络 β",
                "核心模块 C1\n信号传导",
            ],
            [8.05, 7.15, 2.08, 2.02, 1.55],
        ),
    ]

    bar_left = 0.618
    bar_width = 0.312
    # 与原图四条水平轴基线严格对应（自上而下）
    bar_bottoms = [0.742, 0.525, 0.308, 0.088]
    bar_height = 0.158

    for idx, (title, labels, values) in enumerate(panel_data):
        ax = fig.add_axes([bar_left, bar_bottoms[idx], bar_width, bar_height])
        y_pos = np.arange(len(labels))[::-1]

        # 显著性阈值虚线：-log10(0.05) ≈ 1.30
        ax.axvline(1.30, color="#111111", linestyle=(0, (1.4, 2.8)), linewidth=1.1, zorder=1)

        ax.barh(
            y_pos,
            values,
            height=0.60,
            color=bar_colors[idx],
            edgecolor="#111111",
            linewidth=0.68,
            zorder=2,
        )

        ax.set_title(title, fontsize=11.0, color="#111111", pad=5.5)
        ax.set_xlim(0, 15.0)
        ax.set_xticks([0, 5, 10, 15])
        ax.set_xticklabels(["0", "5", "10", "15"], fontsize=9.5, color="#111111")
        ax.set_ylim(-0.62, len(labels) - 0.35)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=7.8, color="#111111", linespacing=1.08)

        ax.tick_params(axis="x", which="major", direction="out", length=3.5, width=0.8, pad=2.5)
        ax.tick_params(axis="y", which="major", direction="out", length=3.5, width=0.8, pad=3.5)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["bottom"].set_color("#111111")

        if idx == 3:
            ax.set_xlabel(r"$-\log_{10}$(校正 $p$ 值)", fontsize=10.5, color="#111111", labelpad=5.0)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 留少量白边以保持画布宽高比与原图几乎 1:1
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
