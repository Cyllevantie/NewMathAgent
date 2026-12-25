# -*- coding: utf-8 -*-
"""1:1 复刻: d00507 三角染色质热图边界与小提琴图（脱敏中文化独立脚本）"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.stats import gaussian_kde
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_dist_cmap():
    """红-白-蓝发散距离色图，白色中心略偏向 0.62 μm 以贴合原图。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    colors = [
        (0.00, "#4A0000"),
        (0.11, "#8B0000"),
        (0.22, "#C82020"),
        (0.32, "#E86A60"),
        (0.41, "#F7C7C3"),
        (0.45, "#F9F7F8"),
        (0.56, "#CBD0F2"),
        (0.68, "#7B82DC"),
        (0.80, "#3D42C4"),
        (0.92, "#14169A"),
        (1.00, "#05065E"),
    ]
    return LinearSegmentedColormap.from_list("dist_rwb", colors, N=256)


def _make_diff_cmap():
    """橙-白-紫发散差值色图（对应原图 -0.25 ~ 0.25）。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    colors = [
        (0.00, "#8C3B00"),
        (0.18, "#D47218"),
        (0.34, "#F2B66D"),
        (0.46, "#F7E5CC"),
        (0.50, "#F8F7FA"),
        (0.56, "#E2DCED"),
        (0.70, "#A99BCC"),
        (0.85, "#6E55A0"),
        (1.00, "#3E1F6B"),
    ]
    return LinearSegmentedColormap.from_list("diff_puor", colors, N=256)


def _make_boundary_cmap():
    """边界强度连续色图（橙红 -> 黄 -> 绿 -> 青 -> 蓝 -> 深紫）。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    colors = [
        (0.00, "#F25C2A"),
        (0.18, "#F8C22E"),
        (0.36, "#7AE64F"),
        (0.55, "#22D0B8"),
        (0.75, "#2C6FD6"),
        (1.00, "#472172"),
    ]
    return LinearSegmentedColormap.from_list("bstr_rainbow", colors, N=256)


def _build_distance_matrix(n, rng, domains, nan_idx=None, outliers=None, noise_scale=0.055):
    """合成具有局部紧凑域特征的对称空间距离矩阵（0 ~ 1.5 μm）。"""
    idx = np.arange(n)
    d = np.abs(idx[:, None] - idx[None, :]).astype(float)
    # 基础聚合物距离标度
    mat = 0.04 + 0.19 * (d ** 0.57)
    # 施加远距离饱和效应，突出深蓝角区
    mat = np.clip(mat + 0.015 * np.maximum(d - 6, 0), 0.0, 1.48)

    # 局部域内距离压缩（红色三角块），域间距离轻微拉远
    for s, e, strength in domains:
        mask_in = (idx[:, None] >= s) & (idx[:, None] <= e) & (idx[None, :] >= s) & (idx[None, :] <= e)
        mat[mask_in] -= strength * np.exp(-d[mask_in] / 12.0)
        # 边界外侧稍微增加距离（更蓝）
        mask_out1 = (idx[:, None] >= s) & (idx[:, None] <= e) & ((idx[None, :] < s - 1) | (idx[None, :] > e + 1))
        mask_out2 = mask_out1.T
        mat[mask_out1 | mask_out2] += 0.11 * (strength / 0.25)

    # 添加带轻微空间相关性的对称噪声
    raw_noise = rng.normal(0.0, noise_scale, size=(n, n))
    raw_noise = 0.5 * (raw_noise + raw_noise.T)
    smooth_noise = gaussian_filter(raw_noise, sigma=0.7) * 0.65 + raw_noise * 0.55
    mat = mat + smooth_noise

    # 对角线严格贴近 0（深红）
    np.fill_diagonal(mat, rng.uniform(0.0, 0.03, size=n))
    for k in range(1, 2):
        val = np.clip(0.14 + rng.normal(0, 0.025, size=n - k), 0.06, 0.26)
        mat[np.arange(n - k), np.arange(k, n)] = val
        mat[np.arange(k, n), np.arange(n - k)] = val

    # 可选局部异常深蓝像素点
    if outliers:
        for r, c, v in outliers:
            if 0 <= r < n and 0 <= c < n:
                mat[r, c] = v
                mat[c, r] = v

    mat = np.clip(mat, 0.0, 1.5)
    mat = 0.5 * (mat + mat.T)

    if nan_idx is not None:
        mat[nan_idx, :] = np.nan
        mat[:, nan_idx] = np.nan
    return mat


def _build_insulation_curves(x_coords):
    """生成与原图三条隔离度曲线形态 1:1 对应的平滑折线数据。"""
    # C1: 18.6 处达峰 +0.38，19.45 穿过 0，20.2 处谷值 -0.35，末尾 -0.15
    c1_pts = np.array([
        [18.30, -0.16], [18.42, 0.08], [18.55, 0.27], [18.68, 0.39], [18.80, 0.30],
        [18.92, 0.26], [19.05, 0.23], [19.18, 0.16], [19.30, 0.10], [19.42, 0.00],
        [19.55, -0.18], [19.68, -0.22], [19.80, -0.33], [19.92, -0.28], [20.05, -0.25],
        [20.18, -0.35], [20.30, -0.24], [20.42, -0.17], [20.52, -0.20], [20.62, -0.14],
    ])
    # C2: 18.3 低位 -0.52，缓慢升至 19.2 -0.26，20.1 过 0，随后急剧跃升冲顶
    c2_pts = np.array([
        [18.28, -0.52], [18.40, -0.41], [18.52, -0.44], [18.64, -0.43], [18.76, -0.28],
        [18.88, -0.20], [19.00, -0.21], [19.12, -0.27], [19.25, -0.18], [19.38, -0.11],
        [19.50, -0.13], [19.62, -0.17], [19.74, -0.13], [19.86, -0.09], [19.98, -0.04],
        [20.08, 0.04], [20.18, 0.20], [20.26, 0.56],
    ])
    # C3: 18.55 谷值 -0.43，18.7 处回弹再探底，19.1 过 0，19.5 峰 +0.12，20.25 峰 +0.25
    c3_pts = np.array([
        [18.28, -0.16], [18.40, -0.35], [18.52, -0.43], [18.64, -0.27], [18.76, -0.34],
        [18.88, -0.32], [19.00, -0.12], [19.12, 0.01], [19.24, 0.12], [19.36, 0.10],
        [19.48, 0.08], [19.60, 0.06], [19.72, 0.08], [19.84, 0.17], [19.96, 0.24],
        [20.08, 0.22], [20.20, 0.21], [20.32, 0.17], [20.44, 0.09],
    ])
    return c1_pts, c2_pts, c3_pts


def _build_diff_matrix(n, rng):
    """合成差值热图矩阵（-0.25 ~ 0.25 μm），右下角存在明显负差值橙色块。"""
    mat = rng.normal(0.0, 0.052, size=(n, n))
    # 轻微紫/橙块状相关
    mat = 0.5 * (mat + mat.T)
    blob = gaussian_filter(mat, sigma=1.1) * 0.55
    mat = mat * 0.65 + blob

    # 若干散在强橙色像素（模拟原图局部特征）
    for _ in range(18):
        r, c = rng.integers(0, n, size=2)
        if abs(r - c) >= 2:
            val = rng.uniform(-0.18, -0.09)
            mat[r, c] = val
            mat[c, r] = val

    # 左上及中部轻微偏紫
    idx = np.arange(n)
    mid_mask = (idx[:, None] >= 4) & (idx[:, None] <= 19) & (idx[None, :] >= 4) & (idx[None, :] <= 19)
    mat[mid_mask] += 0.018

    # 右下角 (20.0 ~ 20.8) 显著橙棕色负差值聚块
    br_mask = (idx[:, None] >= 21) & (idx[None, :] >= 21)
    mat[br_mask] -= rng.uniform(0.05, 0.16, size=mat[br_mask].shape)
    mat[br_mask] += rng.normal(0.0, 0.025, size=mat[br_mask].shape)

    # 保持对称与对角线置零（白）
    mat = 0.5 * (mat + mat.T)
    np.fill_diagonal(mat, 0.0)
    return np.clip(mat, -0.25, 0.25)


def _draw_half_violin(ax, x_pos, data, color, side_width=0.34, box_width=0.11):
    """在 ax 上绘制右侧半小提琴 + 居中白色箱线图。"""
    y_min = max(0.0, np.min(data) - 0.03)
    y_max = min(1.18, np.max(data) + 0.04)
    grid = np.linspace(y_min, y_max, 220)
    kde = gaussian_kde(data, bw_method=0.33)
    dens = kde(grid)
    dens = dens / dens.max() * side_width

    # 右半侧填充与黑色轮廓
    ax.fill_betweenx(grid, x_pos, x_pos + dens, facecolor=color, edgecolor="#1F1F1F", linewidth=0.85, zorder=2)

    # 箱线统计量
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    whisk_low = np.min(data[data >= q1 - 1.5 * iqr])
    whisk_high = np.max(data[data <= q3 + 1.5 * iqr])

    # 须线（无端帽）
    ax.plot([x_pos, x_pos], [whisk_low, whisk_high], color="#1A1A1A", linewidth=0.9, zorder=3)
    # 白色矩形盒体
    rect = mpatches.Rectangle(
        (x_pos - box_width / 2.0, q1),
        box_width,
        q3 - q1,
        facecolor="#FFFFFF",
        edgecolor="#1A1A1A",
        linewidth=0.9,
        zorder=4,
    )
    ax.add_patch(rect)
    # 中位线
    ax.plot(
        [x_pos - box_width / 2.0, x_pos + box_width / 2.0],
        [med, med],
        color="#1A1A1A",
        linewidth=1.2,
        zorder=5,
    )
    return med


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202607)
    n_bins = 29
    nan_idx = 10  # 对应约 19.0 位置

    # 配色与主题换色钩子
    use_custom_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    if use_custom_pal:
        pal = get_palette("auto")
        bar_color = pal[0]
        curve_color = pal[0]
        violin_colors = [pal[1 % len(pal)], pal[2 % len(pal)], pal[3 % len(pal)]]
        ref_line_color = pal[0]
    else:
        bar_color = "#8E1B3A"
        curve_color = "#8E1B3A"
        violin_colors = ["#5CAAD8", "#D792A4", "#BBD4A2"]
        ref_line_color = "#E04040"

    dist_cmap = _make_dist_cmap()
    dist_cmap.set_bad(color="#8A8A8A")
    diff_cmap = _make_diff_cmap()
    bstr_cmap = _make_boundary_cmap()

    # 构建数据
    mat_c1 = _build_distance_matrix(
        n_bins, rng,
        domains=[(1, 13, 0.34), (14, 20, 0.10), (22, 28, 0.08)],
        nan_idx=nan_idx,
        noise_scale=0.055,
    )
    mat_c2 = _build_distance_matrix(
        n_bins, rng,
        domains=[(0, 9, 0.10), (11, 15, 0.16), (17, 28, 0.35)],
        nan_idx=nan_idx,
        noise_scale=0.055,
    )
    mat_c3 = _build_distance_matrix(
        n_bins, rng,
        domains=[(0, 9, 0.07), (11, 20, 0.18), (19, 28, 0.24)],
        nan_idx=nan_idx,
        noise_scale=0.055,
    )
    # 群体中位距离矩阵（面板 b，更平滑，无 NaN 十字遮罩，有对称深蓝离群点）
    mat_pop = _build_distance_matrix(
        n_bins, rng,
        domains=[(0, 12, 0.17), (13, 22, 0.14), (21, 28, 0.23)],
        nan_idx=None,
        outliers=[(10, 25, 1.38), (24, 11, 1.26), (23, 11, 1.15), (27, 11, 1.08), (10, 22, 1.02)],
        noise_scale=0.036,
    )
    mat_diff = _build_diff_matrix(n_bins, rng)

    # 隔离度曲线与三角边界强度标记
    c1_pts, c2_pts, c3_pts = _build_insulation_curves(None)
    markers_info = [
        (20.16, 0.25, 0.26),   # C1 橙红
        (19.22, 0.25, 0.24),   # C2 红橙
        (18.74, 0.39, 0.31),   # C3 黄橙
    ]

    # 小提琴数据（与原图 n、分布、中位数及峰形高度匹配）
    wt_data = np.clip(rng.normal(0.59, 0.145, 973) + 0.025 * rng.normal(size=973) ** 2, 0.20, 1.06)
    muta_data = np.clip(rng.normal(0.62, 0.155, 913) + 0.030 * rng.normal(size=913) ** 2, 0.20, 1.08)
    mutb_data = np.clip(rng.normal(0.635, 0.150, 225) + 0.025 * rng.normal(size=225) ** 2, 0.22, 1.06)
    # 微调三组分布使回转半径均值与中位数精准吻合原图虚线（≈0.59）
    wt_data = wt_data - (np.median(wt_data) - 0.590)
    muta_data = muta_data - (np.median(muta_data) - 0.618)
    mutb_data = mutb_data - (np.median(mutb_data) - 0.632)
    wt_data = np.clip(wt_data, 0.18, 1.08)
    muta_data = np.clip(muta_data, 0.18, 1.09)
    mutb_data = np.clip(mutb_data, 0.20, 1.07)

    # 坐标刻度映射（18.0 ~ 20.8）
    coord_min, coord_max = 18.0, 20.8
    tick_vals = [18.0, 18.5, 19.0, 19.7, 20.2, 20.8]
    tick_labels = ["18.0", "18.5", "19.0", "19.7", "20.2", "20.8"]
    # 矩阵像素索引位置（0..n_bins-1）映射
    hm_ticks = [(v - coord_min) / (coord_max - coord_min) * (n_bins - 1) for v in tick_vals]

    # 画布设置（严格匹配参考图宽高比 1.618）
    fig = plt.figure(figsize=(11.3, 7.0), facecolor="#FFFFFF")
    fig_ar = 11.3 / 7.0

    # 面板 a 尺寸
    hw = 0.176
    hh = hw * fig_ar  # 0.284
    hy = 0.614
    ix_h = 0.168
    iy = hy - 0.015 - ix_h  # 0.431
    xs = [0.068, 0.312, 0.556]
    titles_a = ["C1 11.3%", "C2 11.4%", "C3 15.6%"]
    mats_a = [mat_c1, mat_c2, mat_c3]
    curves_a = [c1_pts, c2_pts, c3_pts]

    # 左侧竖向色条 + 状态标签
    bar_ax = fig.add_axes([0.021, hy + 0.012, 0.006, hh - 0.024])
    bar_ax.set_facecolor(bar_color)
    for sp in bar_ax.spines.values():
        sp.set_visible(False)
    bar_ax.set_xticks([])
    bar_ax.set_yticks([])
    fig.text(0.010, hy + hh / 2.0, "状态A(−)", fontsize=10.5, ha="center", va="center", rotation=90, color="#111111")

    # 绘制顶部总标题与面板字母
    fig.text(0.004, 0.962, "a", fontsize=14, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(xs[1] + hw / 2.0, 0.960, "簇群", fontsize=11.5, ha="center", va="center", color="#111111")

    dist_norm = Normalize(vmin=0.0, vmax=1.5)
    bstr_norm = Normalize(vmin=0.2, vmax=1.0)
    diff_norm = Normalize(vmin=-0.25, vmax=0.25)

    for i in range(3):
        # 热图
        ax_h = fig.add_axes([xs[i], hy, hw, hh])
        ax_h.imshow(
            mats_a[i],
            cmap=dist_cmap,
            norm=dist_norm,
            interpolation="nearest",
            origin="upper",
            aspect="auto",
        )
        ax_h.set_title(titles_a[i], fontsize=10.8, pad=6, color="#111111")
        ax_h.set_yticks(hm_ticks)
        ax_h.set_yticklabels(tick_labels, fontsize=8.8, color="#111111")
        ax_h.set_xticks(hm_ticks)
        ax_h.set_xticklabels([])
        ax_h.tick_params(axis="y", length=3, width=0.7, pad=3, color="#222222")
        ax_h.tick_params(axis="x", length=0)
        for sp in ax_h.spines.values():
            sp.set_linewidth(0.8)
            sp.set_color("#222222")

        # 隔离度折线图
        ax_l = fig.add_axes([xs[i], iy, hw, ix_h])
        ax_l.grid(True, axis="both", color="#E6E6E6", linewidth=0.6, zorder=0)
        ax_l.axhline(0.0, color="#222222", linewidth=0.85, zorder=1)
        pts = curves_a[i]
        ax_l.plot(pts[:, 0], pts[:, 1], color=curve_color, linewidth=1.25, zorder=3)
        mx, my, mval = markers_info[i]
        ax_l.scatter(
            [mx], [my],
            marker="v",
            s=62,
            c=[mval],
            cmap=bstr_cmap,
            norm=bstr_norm,
            edgecolors="#4D2618",
            linewidths=0.65,
            zorder=5,
        )
        ax_l.set_xlim(coord_min, coord_max)
        ax_l.set_ylim(-0.55, 0.55)
        ax_l.set_xticks(tick_vals)
        ax_l.set_xticklabels(tick_labels, fontsize=8.6, color="#111111")
        ax_l.set_yticks([-0.5, 0.0, 0.5])
        ax_l.set_yticklabels(["−0.5", "0", "0.5"], fontsize=8.8, color="#111111")
        ax_l.set_ylabel("隔离度", fontsize=10.0, labelpad=2, color="#111111")
        ax_l.tick_params(axis="both", length=3, width=0.7, pad=3, color="#222222")
        for sp in ax_l.spines.values():
            sp.set_linewidth(0.8)
            sp.set_color("#222222")

    # 面板 a 右侧两个水平色条
    cb1_ax = fig.add_axes([0.758, 0.728, 0.188, 0.025])
    cb1 = plt.colorbar(
        plt.cm.ScalarMappable(norm=dist_norm, cmap=dist_cmap),
        cax=cb1_ax,
        orientation="horizontal",
    )
    cb1.set_ticks([0.0, 0.5, 1.0, 1.5])
    cb1.set_ticklabels(["0", "0.5", "1.0", "1.5"])
    cb1.ax.tick_params(labelsize=8.8, length=2.5, width=0.7, pad=2, color="#222222")
    cb1.outline.set_linewidth(0.8)
    cb1.outline.set_edgecolor("#222222")
    cb1_ax.set_title("中位空间距离 (μm)", fontsize=10.2, pad=7, color="#111111")

    # NaN / 缺失灰块图例
    nan_ax = fig.add_axes([0.952, 0.728, 0.014, 0.025])
    nan_ax.set_facecolor("#8A8A8A")
    nan_ax.set_xticks([])
    nan_ax.set_yticks([])
    for sp in nan_ax.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")
    fig.text(0.970, 0.740, "缺失", fontsize=8.8, ha="left", va="center", color="#111111")

    cb2_ax = fig.add_axes([0.758, 0.578, 0.194, 0.025])
    cb2 = plt.colorbar(
        plt.cm.ScalarMappable(norm=bstr_norm, cmap=bstr_cmap),
        cax=cb2_ax,
        orientation="horizontal",
    )
    cb2.set_ticks([0.2, 0.4, 0.6, 0.8, 1.0])
    cb2.set_ticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"])
    cb2.ax.tick_params(labelsize=8.8, length=2.5, width=0.7, pad=2, color="#222222")
    cb2.outline.set_linewidth(0.8)
    cb2.outline.set_edgecolor("#222222")
    cb2_ax.set_title(r"$\nabla$ 边界强度", fontsize=10.2, pad=7, color="#111111")

    # ── 第二行：面板 b, c, d ─────────────────────────────────────────────
    by = 0.056
    bh = hh  # 0.284
    bw = hw  # 0.176

    # 面板 b
    fig.text(0.004, by + bh + 0.036, "b", fontsize=14, fontweight="bold", ha="left", va="center", color="#000000")
    ax_b = fig.add_axes([0.054, by, bw, bh])
    ax_b.imshow(
        mat_pop,
        cmap=dist_cmap,
        norm=dist_norm,
        interpolation="nearest",
        origin="upper",
        aspect="auto",
    )
    ax_b.set_title("状态A(−)", fontsize=10.8, pad=8, color="#111111")
    ax_b.set_yticks(hm_ticks)
    ax_b.set_yticklabels(tick_labels, fontsize=8.8, color="#111111")
    ax_b.set_xticks(hm_ticks)
    ax_b.set_xticklabels([])
    ax_b.tick_params(axis="y", length=3, width=0.7, pad=3, color="#222222")
    ax_b.tick_params(axis="x", length=3, width=0.7, color="#222222")
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    cb_b_ax = fig.add_axes([0.054 + bw + 0.010, by, 0.0105, bh])
    cb_b = plt.colorbar(
        plt.cm.ScalarMappable(norm=dist_norm, cmap=dist_cmap),
        cax=cb_b_ax,
        orientation="vertical",
    )
    cb_b.set_ticks([0.0, 0.5, 1.0, 1.5])
    cb_b.set_ticklabels(["0", "0.5", "1", "1.5"])
    cb_b.ax.tick_params(labelsize=8.8, length=2.5, width=0.7, pad=2, color="#222222")
    cb_b.outline.set_linewidth(0.8)
    cb_b.outline.set_edgecolor("#222222")
    cb_b.set_label("中位空间距离 (μm)", fontsize=10.0, rotation=-90, labelpad=14, color="#111111")
    fig.text(0.054 + bw, by - 0.025, "$n = 4,078$", fontsize=9.2, ha="right", va="center", color="#111111")

    # 面板 c
    cx = 0.390
    fig.text(cx - 0.048, by + bh + 0.036, "c", fontsize=14, fontweight="bold", ha="left", va="center", color="#000000")
    ax_c = fig.add_axes([cx, by, bw, bh])
    ax_c.imshow(
        mat_diff,
        cmap=diff_cmap,
        norm=diff_norm,
        interpolation="nearest",
        origin="upper",
        aspect="auto",
    )
    ax_c.set_title("状态A(−) − 基准组", fontsize=10.8, pad=8, color="#111111")
    ax_c.set_yticks(hm_ticks)
    ax_c.set_yticklabels(tick_labels, fontsize=8.8, color="#111111")
    ax_c.set_xticks(hm_ticks)
    ax_c.set_xticklabels([])
    ax_c.tick_params(axis="y", length=3, width=0.7, pad=3, color="#222222")
    ax_c.tick_params(axis="x", length=3, width=0.7, color="#222222")
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    cb_c_ax = fig.add_axes([cx + bw + 0.010, by, 0.0105, bh])
    cb_c = plt.colorbar(
        plt.cm.ScalarMappable(norm=diff_norm, cmap=diff_cmap),
        cax=cb_c_ax,
        orientation="vertical",
    )
    cb_c.set_ticks([-0.25, -0.15, -0.05, 0.05, 0.15, 0.25])
    cb_c.set_ticklabels(["−0.25", "−0.15", "−0.05", "0.05", "0.15", "0.25"])
    cb_c.ax.tick_params(labelsize=8.6, length=2.5, width=0.7, pad=2, color="#222222")
    cb_c.outline.set_linewidth(0.8)
    cb_c.outline.set_edgecolor("#222222")
    cb_c.set_label("空间距离差值 (μm)", fontsize=10.0, rotation=-90, labelpad=14, color="#111111")

    # 面板 d：半小提琴 + 箱线图
    dx = 0.735
    dw = 0.232
    fig.text(dx - 0.050, by + bh + 0.036, "d", fontsize=14, fontweight="bold", ha="left", va="center", color="#000000")
    ax_d = fig.add_axes([dx, by, dw, bh])

    # 参考虚线（置于小提琴后方）
    wt_med = np.median(wt_data)
    ax_d.axhline(wt_med, color=ref_line_color, linestyle=(0, (4.5, 3.8)), linewidth=1.1, zorder=1)

    groups_data = [wt_data, muta_data, mutb_data]
    group_labels = ["基准组", "状态A(−)", "状态B(−)"]
    sample_ns = ["$n = 973$", "$n = 913$", "$n = 225$"]
    x_positions = [1.0, 2.0, 3.0]

    for idx_g, (xp, gdata, gcol, ntxt) in enumerate(zip(x_positions, groups_data, violin_colors, sample_ns)):
        _draw_half_violin(ax_d, xp, gdata, gcol, side_width=0.35, box_width=0.12)
        ax_d.text(xp + 0.05, 0.075, ntxt, fontsize=8.5, ha="center", va="center", color="#111111")

    # 显著性括号与 P 值标签（留足纵向间距确保零重叠）
    # 底层左括号：基准组 vs 状态A(−)
    ax_d.plot([1.0, 2.0], [1.10, 1.10], color="#1A1A1A", linewidth=0.75)
    ax_d.text(1.5, 1.118, r"$P = 7.276 \times 10^{-8}$", fontsize=8.0, ha="center", va="bottom", color="#111111")
    # 底层右括号：状态A(−) vs 状态B(−)
    ax_d.plot([2.06, 3.0], [1.10, 1.10], color="#1A1A1A", linewidth=0.75)
    ax_d.text(2.53, 1.118, r"$P = 0.429$", fontsize=8.0, ha="center", va="bottom", color="#111111")
    # 顶层总括号：基准组 vs 状态B(−)
    ax_d.plot([1.0, 3.0], [1.225, 1.225], color="#1A1A1A", linewidth=0.75)
    ax_d.text(2.0, 1.242, r"$P = 1.047 \times 10^{-5}$", fontsize=8.2, ha="center", va="bottom", color="#111111")

    ax_d.set_xlim(0.42, 3.60)
    ax_d.set_ylim(0.0, 1.32)
    ax_d.set_xticks(x_positions)
    ax_d.set_xticklabels(group_labels, fontsize=9.8, color="#111111")
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    ax_d.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1", "1.2"], fontsize=8.9, color="#111111")
    ax_d.set_ylabel("回转半径", fontsize=10.2, labelpad=4, color="#111111")
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)
    ax_d.tick_params(axis="both", length=3.5, width=0.8, pad=4, color="#222222")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
