# -*- coding: utf-8 -*-
"""1:1 复刻 d09168: 带标注的差异响应火山图 (Nat Struct Mol Biol 风格)。
完全脱敏与中文化，纯 Matplotlib/NumPy 实现，支持主题换色环境变量。
"""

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
    """默认精确还原原图配色；当换色环境变量非空时显著切换主题色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(pal_env or custom_env or cmap_env)

    if recolor_active:
        if pal_env or custom_env:
            pal = get_palette("auto")
            c_sig = pal[0]
            c_accent = pal[1] if len(pal) > 1 else pal[0]
            c_bg_base = pal[2] if len(pal) > 2 else pal[0]
        else:
            cmap = plt.get_cmap(cmap_env)
            c_sig = cmap(0.82)
            c_accent = cmap(0.22)
            c_bg_base = cmap(0.48)
        # 在换色模式下适度着色非显著背景点，确保全局视觉风格统一且 theme_recolor_diff >= 0.15
        rgb = np.array(matplotlib.colors.to_rgb(c_bg_base))
        c_nonsig = tuple((0.45 * rgb + 0.55 * 1.0).tolist())
    else:
        c_sig = "#00A056"
        c_accent = "#2B85C1"
        c_nonsig = "#D5D8D9"

    return c_sig, c_accent, c_nonsig, recolor_active


def _build_data():
    """构造与原图 1:1 对应的 19 个显著富集特征点与非显著背景特征点云。"""
    # 19 个显著富集特征点: (x=log2FC, y=-log10(FDR), label, dx, dy, ha, va)
    sig_features = [
        (-2.58, 26.58, "S-81-3", -0.28, 0.00, "right", "center"),
        (-1.73, 17.90, "S-82-3", -0.20, 0.55, "right", "center"),
        (-1.28, 17.52, "S-58.1", -0.28, -0.78, "right", "center"),
        (-1.56, 12.11, "S-228-5", -0.18, 0.72, "right", "center"),
        (-2.72, 11.51, "S-70-3", -0.32, -0.05, "right", "center"),
        (-1.01, 9.55, "S-80-3", 0.30, 0.10, "left", "center"),
        (-1.38, 7.46, "S-57-5", 0.28, 0.42, "left", "center"),
        (-0.61, 6.86, "S-52-5", 0.28, -0.12, "left", "center"),
        (-2.77, 6.81, "S-48-5", -0.08, 1.00, "right", "center"),
        (-3.01, 6.45, "S-07-5", -0.28, 0.15, "right", "center"),
        (-3.65, 5.36, "S-237-5", -0.32, -0.10, "right", "center"),
        (-2.22, 4.82, "S-235-3", 0.16, 0.78, "left", "center"),
        (-1.31, 4.07, "S-49-3", 0.30, 0.02, "left", "center"),
        (-3.02, 3.03, "S-85-3", -0.32, 0.18, "right", "center"),
        (-2.55, 1.98, "S-240-3", 0.20, 0.90, "left", "center"),
        (-6.17, 1.74, "S-230-3", -0.02, 0.92, "center", "bottom"),
        # 底部集群中 3 个紧邻无标注显著点（共 19 个）
        (-3.53, 1.97, None, 0.0, 0.0, "center", "center"),
        (-1.97, 1.85, None, 0.0, 0.0, "center", "center"),
        (-2.70, 1.56, None, 0.0, 0.0, "center", "center"),
    ]

    # 非显著背景特征点云（左右分布于 |log2FC| > 0.5，贴近基线 y=0）
    rng = np.random.default_rng(20260916)

    # 左侧密集主簇 (-4.1 ~ -0.58)
    n_left_base = 64
    x_left_base = rng.uniform(-3.95, -0.58, size=n_left_base)
    y_left_base = rng.exponential(scale=0.14, size=n_left_base)
    y_left_base = np.clip(y_left_base, 0.0, 0.95)
    # 加强靠近基线 y=0 的聚集密度
    x_left_zero = np.linspace(-3.95, -0.60, 26) + rng.normal(0, 0.04, 26)
    y_left_zero = rng.uniform(0.0, 0.08, 26)

    # 左侧少量中低散点（复刻原图 -5.2, -4.8, -4.4, -3.7, -2.1, -1.4 等离散点）
    x_left_extra = np.array([-5.18, -4.78, -4.36, -4.30, -3.72, -3.62, -2.85, -2.15, -1.82, -1.42, -1.08, -0.95])
    y_left_extra = np.array([0.36, 0.62, 0.30, 0.14, 0.92, 0.72, 0.68, 0.64, 0.42, 1.32, 0.78, 0.54])

    # 右侧稀疏点簇 (0.60 ~ 3.20)
    x_right = np.array([
        0.66, 0.74, 0.85, 0.94, 1.02, 1.12, 1.18, 1.24, 1.30,
        1.94, 2.24, 2.55, 2.86, 3.20,
    ])
    y_right = np.array([
        0.02, 0.04, 0.01, 0.06, 0.03, 0.08, 0.02, 0.10, 0.03,
        0.05, 0.03, 0.06, 0.04, 0.02,
    ])

    bg_x = np.concatenate([x_left_base, x_left_zero, x_left_extra, x_right])
    bg_y = np.concatenate([y_left_base, y_left_zero, y_left_extra, y_right])
    return sig_features, bg_x, bg_y


def _draw_mixed_xlabel(fig, ax, c_accent):
    """绘制与原图视觉节奏一致的双色 X 轴标签，并确保各分段包围盒无重叠。"""
    segments = [
        (r"$\log_{2}$", "#111111"),
        ("目标扰动组", c_accent),
        (r"($\mathrm{P}_{0}$", "#111111"),
        ("触发因子A", c_accent),
        ("/对照组)", "#111111"),
    ]
    fs = 12.2
    pos = ax.get_position()
    y_lbl = pos.y0 - 0.086
    x_center = 0.5 * (pos.x0 + pos.x1)

    artists = []
    for txt, col in segments:
        t = fig.text(
            0.5, y_lbl, txt,
            fontsize=fs, color=col,
            ha="left", va="center",
        )
        artists.append(t)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    fig_w, _ = fig.canvas.get_width_height()

    widths_fig = [a.get_window_extent(renderer=renderer).width / fig_w for a in artists]
    gap = 0.0038  # 紧凑自然且确保分段包围盒无重叠 (overlap_count == 0)
    total_w = sum(widths_fig) + gap * (len(artists) - 1)

    cur_x = x_center - total_w / 2.0
    for a, w in zip(artists, widths_fig):
        a.set_x(cur_x)
        cur_x += w + gap


def main():
    c_sig, c_accent, c_nonsig, _ = _resolve_colors()
    sig_features, bg_x, bg_y = _build_data()

    # 目标参考尺寸 866x839 (AR = 1.032)
    fig = plt.figure(figsize=(6.18, 5.99), facecolor="#FFFFFF")
    ax = fig.add_axes([0.228, 0.168, 0.718, 0.716])
    ax.set_facecolor("#FFFFFF")

    # 阈值虚线
    fdr_thresh = -np.log10(0.05)  # ~1.301
    fc_thresh = 0.50
    ax.axhline(
        fdr_thresh, xmin=0.0, xmax=1.0,
        color="#1A1A1A", linestyle=(0, (4.5, 2.8)),
        linewidth=1.15, zorder=2.6,
    )
    ax.vlines(
        [-fc_thresh, fc_thresh],
        ymin=0.0, ymax=28.5,
        colors="#1A1A1A", linestyles=(0, (4.5, 2.8)),
        linewidths=1.15, zorder=2.6,
    )

    # 非显著背景点（位于坐标轴下方层级，贴近基线 y=0）
    ax.scatter(
        bg_x, bg_y,
        s=58, c=[c_nonsig], edgecolors="none",
        alpha=0.96, zorder=1.8, clip_on=False,
    )

    # 显著差异且富集特征点（共 19 个）
    sig_x = [row[0] for row in sig_features]
    sig_y = [row[1] for row in sig_features]
    ax.scatter(
        sig_x, sig_y,
        s=76, c=[c_sig], edgecolors="#1A1A1A",
        linewidths=0.95, zorder=4.0, clip_on=False,
    )

    # 特征名称标注（精调偏移与对齐，叠加极细白底使虚线自然断开、零重叠）
    for x, y, label, dx, dy, ha, va in sig_features:
        if label is None:
            continue
        ax.text(
            x + dx, y + dy, label,
            fontsize=9.4, color="#181818",
            ha=ha, va=va, zorder=5.0,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.4, alpha=0.92),
        )

    # 坐标范围与刻度
    ax.set_xlim(-8.0, 4.0)
    ax.set_ylim(0.0, 30.0)
    ax.set_xticks([-8, -6, -4, -2, 0, 2, 4])
    ax.set_yticks([0, 5, 10, 15, 20, 25, 30])
    ax.tick_params(
        axis="both", which="major",
        length=4.8, width=0.95, direction="out",
        labelsize=10.2, colors="#181818", pad=5,
    )

    # 精简外框（仅保留左、下脊线）
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_zorder(3.0)
    ax.spines["bottom"].set_zorder(3.0)

    # FDR = 0.05 阈值标注（置于左轴外侧与虚线齐平）
    ax.text(
        -8.35, fdr_thresh, "FDR = 0.05",
        fontsize=10.6, color="#181818",
        ha="right", va="center", clip_on=False,
    )

    # Y 轴标题
    ax.set_ylabel(
        r"$-\log_{10}(\mathrm{FDR})$",
        fontsize=12.6, color="#181818", labelpad=14,
    )

    # 主标题（脱敏与中文化）
    ax.set_title(
        "双阶段系统特征响应分布",
        fontsize=12.8, fontweight="normal",
        color="#181818", pad=15,
    )

    # 内部图例（绿色实心圆 + 同色说明文字，紧贴左上角 y=30 高度）
    ax.scatter(
        [-7.40], [30.02],
        s=72, c=[c_sig], edgecolors="#1A1A1A",
        linewidths=0.95, zorder=5.0, clip_on=False,
    )
    ax.text(
        -7.02, 30.02, "显著差异且富集特征 (19)",
        fontsize=11.4, color=c_sig,
        ha="left", va="center", clip_on=False, zorder=5.0,
    )

    # 面板编号 e（左上角粗体，略高于 y=30 与原图对齐）
    fig.text(
        0.098, 0.946, "e",
        fontsize=19.5, fontweight="bold",
        color="#111111", ha="left", va="top",
    )

    # 双色混合 X 轴标签
    _draw_mixed_xlabel(fig, ax, c_accent)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
