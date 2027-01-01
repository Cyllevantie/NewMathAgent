# -*- coding: utf-8 -*-
"""d00019: 二维空间密度分布热图与边际统计分布复合图 (1:1 replication of lib1_02736_p10.png)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MultipleLocator
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette

# 中文字体与数学排版
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 10


def _resolve_colors_and_cmap():
    """默认 100% 忠实原图墨青-电青-纯白光谱与三组小提琴配色，支持 NMA 环境变量实时换色。"""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        violin_colors = [pal[0], pal[1], pal[2]]
        bar_color = pal[3] if len(pal) > 3 else pal[0]
    else:
        # 忠实原图：灰 / 蓝紫 / 珊瑚砖红，直方图纯黑
        violin_colors = ["#8A8A8A", "#5B64EE", "#D96662"]
        bar_color = "#000000"

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            cmap = get_colormap()
    else:
        # 原图色条精确取色：0(纯黑)->5(极暗墨青)->10(深碧青)->15(翠青)->20(电光青)->25(浅亮青)->30(冰青)->35(纯白)
        stops = [
            (0.000, "#000000"),
            (0.143, "#042C2C"),
            (0.286, "#046A6A"),
            (0.429, "#03AEAE"),
            (0.571, "#00EDED"),
            (0.714, "#6EF7F7"),
            (0.857, "#CBFBFB"),
            (1.000, "#FFFFFF"),
        ]
        cmap = LinearSegmentedColormap.from_list("ink_cyan_white", stops, N=256)

    cmap = cmap.copy()
    cmap.set_bad(color="#FFFFFF", alpha=0.0)
    return violin_colors, bar_color, cmap


def _build_dome_mask(n_rows=21, n_cols=44):
    """按原图切片轮廓构建 1:1 穹顶阶梯像素掩码（row 0 为底，row 20 为顶）。"""
    mask = np.zeros((n_rows, n_cols), dtype=bool)
    row_spans = {
        20: [(21, 23)],
        19: [(18, 27)],
        18: [(13, 31)],
        17: [(11, 33)],
        16: [(8, 36)],
        15: [(6, 37)],
        14: [(4, 39)],
        13: [(3, 40)],
        12: [(2, 41)],
        11: [(0, 42)],
        10: [(0, 42)],
        9: [(0, 42)],
        8: [(0, 42)],
        7: [(1, 42)],
        6: [(2, 42)],
        5: [(2, 42)],
        4: [(2, 42)],
        3: [(2, 43)],
        2: [(2, 44)],
        1: [(2, 42)],
        0: [(3, 31), (33, 34)],
    }
    for r, spans in row_spans.items():
        for c0, c1 in spans:
            mask[r, c0:c1] = True
    # 细微修剪右下角与左下角台阶以贴合原图不规则边缘
    mask[1, 3] = False
    mask[1, 31] = True
    mask[7, 41] = True
    mask[20, 21] = True
    mask[20, 22] = True
    return mask


def _generate_data(rng):
    """生成高保真空间密度热图、边际直方图及三组小提琴统计数据。"""
    n_rows, n_cols = 21, 44
    mask = _build_dome_mask(n_rows, n_cols)

    # 基础空间场：模拟拱形截面中偏左下的饱和碧青高密环带 + 外缘微暗衰减
    yy, xx = np.mgrid[0:n_rows, 0:n_cols]
    band_left = 6.2 * np.exp(-((xx - 13.5) ** 2 / 86.0 + (yy - 8.5) ** 2 / 28.0))
    band_mid = 5.1 * np.exp(-((xx - 22.5) ** 2 / 120.0 + (yy - 7.0) ** 2 / 24.0))
    band_right = 4.4 * np.exp(-((xx - 31.8) ** 2 / 72.0 + (yy - 6.0) ** 2 / 20.0))
    dome_upper = 2.8 * np.exp(-((xx - 18.0) ** 2 / 55.0 + (yy - 13.8) ** 2 / 18.0))
    edge_dark = -2.6 * np.clip(((xx - 21.0) / 22.5) ** 2 + ((yy - 6.5) / 14.5) ** 2 - 0.62, 0.0, 1.3)

    smooth_field = gaussian_filter(rng.normal(0.0, 1.9, size=(n_rows, n_cols)), sigma=1.15)
    fine_noise = rng.normal(0.0, 3.1, size=(n_rows, n_cols))

    raw = 7.4 + band_left + band_mid + band_right + dome_upper + edge_dark + 1.2 * smooth_field + fine_noise
    raw = np.clip(raw, 1.2, 21.6)

    # 适度点缀暗墨青低格与饱和电青亮格，再现原图层次丰富但不过曝、不发黑的质感
    low_idx = rng.random((n_rows, n_cols)) < 0.042
    raw[low_idx] = rng.uniform(0.0, 2.2, size=np.sum(low_idx))
    mid_hi_idx = (rng.random((n_rows, n_cols)) < 0.080) & (raw > 9.5)
    raw[mid_hi_idx] = np.clip(raw[mid_hi_idx] + rng.uniform(3.2, 6.4, size=np.sum(mid_hi_idx)), 0.0, 22.8)

    # 顶部两格和少量散落极亮白格（>32），精确呼应原图视觉锚点
    raw[20, 21:23] = rng.uniform(0.1, 1.4, size=2)
    bright_spots = [(14, 30), (12, 38), (8, 9), (3, 24), (2, 6)]
    for r, c in bright_spots:
        if mask[r, c]:
            raw[r, c] = rng.uniform(33.4, 35.0)
    # 少量边缘暗点
    dark_spots = [(1, 10), (1, 29), (0, 33), (12, 39), (16, 31), (10, 41)]
    for r, c in dark_spots:
        if mask[r, c]:
            raw[r, c] = rng.uniform(0.0, 0.9)
    # 右下角亮青尖端
    if mask[2, 43]:
        raw[2, 43] = 21.5

    heatmap = np.where(mask, raw, np.nan)

    # 右上直方图：x=0..20 整数分箱，微右偏单峰（峰值在 x=9 处 ~12.0%）
    hist_x = np.arange(0, 21)
    hist_pct = np.array([
        0.7, 1.2, 1.8, 4.2, 4.5,
        7.3, 8.9, 9.3, 10.4, 12.0,
        8.6, 8.9, 5.5, 5.6, 2.7,
        2.2, 0.8, 0.6, 0.9, 0.2, 0.5,
    ], dtype=float)

    # 左下三组小提琴样本（分布形态贴合原图）
    g1 = np.array([7.55, 7.62, 8.05, 8.55, 9.10, 9.25, 9.85, 10.22, 10.35, 10.48, 10.75, 11.02, 11.20, 11.42, 11.48, 11.55])
    g2 = np.array([5.70, 7.05, 8.60, 8.85, 9.02, 9.35, 9.52, 9.75, 9.95, 10.18, 10.65, 10.95, 11.25, 11.68, 12.55, 12.78])
    g3 = np.array([4.80, 6.20, 6.85, 7.08, 7.35, 7.55, 7.62, 7.80, 7.98, 8.32, 8.55, 8.75, 9.05, 9.40, 9.65, 10.85])

    return heatmap, hist_x, hist_pct, [g1, g2, g3]


def _draw_sig_bracket(ax, x1, x2, y, h, text="**", lw=1.0, fontsize=13):
    """绘制简洁出版级显著性括号。"""
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#1A1A1A", lw=lw, solid_capstyle="butt", clip_on=False)
    ax.text((x1 + x2) / 2.0, y + 0.12, text, ha="center", va="bottom", fontsize=fontsize, color="#1A1A1A", fontweight="bold")


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00019.png")
    rng = np.random.default_rng(202619)
    violin_colors, bar_color, cmap = _resolve_colors_and_cmap()
    heatmap, hist_x, hist_pct, groups = _generate_data(rng)

    # 画布精确匹配原图 855x572 (纵横比 1.495)
    fig = plt.figure(figsize=(8.55, 5.72), dpi=240, facecolor="#FFFFFF")

    # 隐藏锚点文字，防止 bbox_inches="tight" 过度裁边破坏原图留白与纵横比
    fig.text(0.008, 0.985, " ", fontsize=1)
    fig.text(0.992, 0.015, " ", fontsize=1)

    # 左上角面板标识 d（忠实原图排版）
    fig.text(0.044, 0.922, "d", fontsize=20, fontweight="bold", ha="left", va="top", color="#000000")

    # ==========================================================
    # 1. 右上：边际分布直方图
    # ==========================================================
    ax_hist = fig.add_axes([0.370, 0.706, 0.556, 0.148])
    ax_hist.bar(hist_x, hist_pct, width=0.66, color=bar_color, edgecolor="none", align="center", zorder=3)
    ax_hist.set_xlim(-0.7, 20.8)
    ax_hist.set_ylim(0, 15.0)
    ax_hist.xaxis.set_major_locator(MultipleLocator(5))
    ax_hist.yaxis.set_major_locator(MultipleLocator(5))
    ax_hist.set_ylabel("占比 (%)", fontsize=12.5, labelpad=7, color="#111111")
    ax_hist.set_xlabel(r"空间密度 ($\times 10^6$ 单位/网格)", fontsize=12.5, labelpad=9, color="#111111")

    ax_hist.spines["top"].set_visible(False)
    ax_hist.spines["right"].set_visible(False)
    ax_hist.spines["left"].set_linewidth(0.95)
    ax_hist.spines["bottom"].set_linewidth(0.95)
    ax_hist.spines["left"].set_color("#111111")
    ax_hist.spines["bottom"].set_color("#111111")
    ax_hist.tick_params(axis="both", which="major", direction="out", length=8.5, width=0.95, labelsize=12, colors="#111111", pad=4)

    # ==========================================================
    # 2. 左下：三组小提琴图 + 抖动散点 + 显著性括号
    # ==========================================================
    from scipy.stats import gaussian_kde

    ax_vio = fig.add_axes([0.148, 0.105, 0.138, 0.545])
    positions = [1.0, 2.0, 3.0]
    labels = ["外区", "过渡", "内区"]

    for idx, (vals, col) in enumerate(zip(groups, violin_colors)):
        pos = positions[idx]
        kde = gaussian_kde(vals, bw_method=0.45)
        y_lo = float(np.min(vals)) - 0.18
        y_hi = float(np.max(vals)) + 0.18
        ys = np.linspace(y_lo, y_hi, 180)
        dens = kde(ys)
        # 端头轻柔收拢到 0，避免生硬平切
        taper = np.sin(np.pi * (ys - y_lo) / (y_hi - y_lo)) ** 0.35
        dens = dens * taper
        half_w = dens / np.max(dens) * 0.36

        ax_vio.fill_betweenx(ys, pos - half_w, pos + half_w, facecolor=col, edgecolor="none", alpha=0.28, zorder=2)
        ax_vio.plot(pos - half_w, ys, color=col, lw=1.05, alpha=0.75, zorder=2.5)
        ax_vio.plot(pos + half_w, ys, color=col, lw=1.05, alpha=0.75, zorder=2.5)

        # 中位线（贴合小提琴内部宽度）
        med = float(np.median(vals))
        hw_med = float(np.interp(med, ys, half_w))
        ax_vio.plot([pos - hw_med + 0.015, pos + hw_med - 0.015], [med, med], color=col, lw=1.5, alpha=0.95, zorder=3.5)

        # 抖动散点（半透明圆点 + 清晰同色描边）
        jitter = rng.uniform(-0.20, 0.20, size=len(vals))
        # 确保散点大致落在琴体轮廓附近
        pt_hw = np.interp(vals, ys, half_w)
        jitter = np.clip(jitter, -np.maximum(pt_hw, 0.06) * 0.92, np.maximum(pt_hw, 0.06) * 0.92)
        ax_vio.scatter(
            np.full_like(vals, pos) + jitter,
            vals,
            s=19,
            facecolors=col,
            edgecolors=col,
            alpha=0.45,
            linewidths=0.9,
            zorder=4,
        )

    ax_vio.set_xlim(0.30, 3.65)
    ax_vio.set_ylim(0.0, 17.0)
    ax_vio.set_xticks(positions)
    ax_vio.set_xticklabels(labels, fontsize=11.5, color="#111111")
    ax_vio.yaxis.set_major_locator(MultipleLocator(5))
    ax_vio.set_ylabel(r"空间密度 ($\times 10^6$ 单位/网格)", fontsize=12.5, labelpad=8, color="#111111")

    # 忠实原图：仅保留左侧纵轴，隐藏下/上/右轴线及 x 轴刻度短线
    ax_vio.spines["top"].set_visible(False)
    ax_vio.spines["right"].set_visible(False)
    ax_vio.spines["bottom"].set_visible(False)
    ax_vio.spines["left"].set_linewidth(0.95)
    ax_vio.spines["left"].set_color("#111111")
    ax_vio.tick_params(axis="x", which="both", length=0, pad=1)
    ax_vio.tick_params(axis="y", which="major", direction="out", length=8.5, width=0.95, labelsize=12, colors="#111111", pad=4)

    # 显著性括号：1-3 与 2-3 两组 **
    _draw_sig_bracket(ax_vio, 1.0, 3.0, 15.65, 0.42, "**", lw=1.0, fontsize=13.5)
    _draw_sig_bracket(ax_vio, 2.0, 3.0, 14.10, 0.42, "**", lw=1.0, fontsize=13.5)

    # ==========================================================
    # 3. 右下：二维不规则切片空间密度热图
    # ==========================================================
    ax_hm = fig.add_axes([0.302, 0.072, 0.573, 0.432])
    im = ax_hm.imshow(
        heatmap,
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=35.0,
        interpolation="nearest",
        aspect="auto",
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # ==========================================================
    # 4. 右侧：独立竖向色条（顶边略高于热图顶格，底边位于热图下 1/3）
    # ==========================================================
    cax = fig.add_axes([0.892, 0.194, 0.0175, 0.330])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([5, 10, 15, 20, 25, 30, 35])
    cb.ax.tick_params(axis="y", direction="out", length=5.5, width=0.9, labelsize=11.5, colors="#111111", pad=4)
    cb.outline.set_linewidth(0.95)
    cb.outline.set_edgecolor("#111111")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
