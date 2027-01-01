# -*- coding: utf-8 -*-
"""
d08942: 六联降维特征分布对比散点图（3×2 网格，稀疏子集 vs 全量样本，中文脱敏版）
纯 Python / NumPy / SciPy / Matplotlib 实现，零外部数据文件依赖。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np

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


def _blend(hex_a, hex_b, t):
    ra, ga, ba = to_rgb(hex_a)
    rb, gb, bb = to_rgb(hex_b)
    return (ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t)


def _build_color_config():
    """默认严格还原原图灰-粉-正红配色；换色环境变量非空时显著切换色系。"""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        bg_color = cm(0.18)
        fg_cmap = LinearSegmentedColormap.from_list(
            "recolor_cmap", [cm(0.28), cm(0.56), cm(0.80), cm(0.98)], N=256
        )
        return bg_color, fg_cmap

    if pal_name or custom_colors:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728"]
        bg_color = _blend(pal[1], "#C8CFD8", 0.35)
        c_mid = _blend(pal[0], "#FFFFFF", 0.32)
        c_hi = pal[0]
        c_peak = _blend(pal[2] if len(pal) > 2 else pal[0], "#111111", 0.12)
        fg_cmap = LinearSegmentedColormap.from_list(
            "recolor_pal", [bg_color, c_mid, c_hi, c_peak], N=256
        )
        return bg_color, fg_cmap

    # 原图精确视觉色系：中性浅灰底点 + 浅粉珊瑚过渡 + 鲜亮正红高响应点
    bg_color = "#ABABAC"
    fg_cmap = LinearSegmentedColormap.from_list(
        "orig_feature_red",
        ["#C9B7B5", "#E3A9A1", "#E5726B", "#E23426", "#D91E14"],
        N=256,
    )
    return bg_color, fg_cmap


def _smooth_polygon_contains(pts, poly):
    """向量化射线法判断点是否在多边形内部。"""
    x = pts[:, 0]
    y = pts[:, 1]
    inside = np.zeros(len(pts), dtype=bool)
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        cond = ((yi > y) != (yj > y)) & (
            x < (xj - xi) * (y - yi) / (np.where((yj - yi) == 0, 1e-12, (yj - yi))) + xi
        )
        inside ^= cond
        j = i
    return inside


def _generate_manifold(seed=42089):
    """
    构造与原图 1:1 几何一致的二维嵌入流形点云：
    - 主体斜向左下的圆润梯形轮廓
    - 顶部微凸小峰 + 右上方独立小触角簇
    - 右侧中部外凸圆瓣
    - 中下部偏右显著白色空腔/凹湾
    - 右下角向内卷曲的细颈尾瓣
    并返回全量点坐标以及左列稀疏子集索引。
    """
    rng = np.random.default_rng(seed)

    # 主轮廓多边形（归一化到 [0, 1] x [0, 1]）
    outer_poly = np.array([
        [0.09, 0.25], [0.10, 0.36], [0.14, 0.49], [0.21, 0.62],
        [0.25, 0.72], [0.30, 0.84], [0.37, 0.87], [0.47, 0.86],
        [0.57, 0.87], [0.64, 0.90], [0.71, 0.86], [0.75, 0.76],
        [0.77, 0.66], [0.85, 0.59], [0.87, 0.52], [0.83, 0.43],
        [0.75, 0.37], [0.70, 0.31], [0.74, 0.24], [0.73, 0.14],
        [0.65, 0.08], [0.54, 0.09], [0.45, 0.14], [0.39, 0.19],
        [0.29, 0.15], [0.18, 0.15], [0.12, 0.19],
    ])

    # 各亚群高斯核中心与分布权重（复刻原图真实疏密肌理）
    centers = [
        # (cx, cy, sx, sy, rot_deg, n_pts)
        (0.24, 0.30, 0.090, 0.085, 22, 420),   # 左下密集群
        (0.32, 0.24, 0.080, 0.068, -10, 260),  # 下左-中过渡
        (0.18, 0.22, 0.062, 0.052, 18, 175),   # 左下尖角
        (0.31, 0.45, 0.085, 0.085, 15, 240),   # 中左连接区
        (0.37, 0.72, 0.095, 0.090, 12, 310),   # 左上肩部
        (0.55, 0.77, 0.105, 0.072, -6, 360),   # 顶部主平台
        (0.66, 0.79, 0.068, 0.060, 20, 210),   # 右上隆起
        (0.52, 0.58, 0.090, 0.075, -14, 270),  # 中央桥接区
        (0.71, 0.54, 0.082, 0.075, -18, 340),  # 右侧主圆瓣
        (0.78, 0.52, 0.052, 0.048, -10, 140),  # 右侧外凸边
        (0.63, 0.42, 0.055, 0.046, 25, 110),   # 空腔右侧弧
        (0.45, 0.27, 0.055, 0.065, -20, 130),  # 空腔左下弧
        (0.60, 0.14, 0.082, 0.046, 10, 195),   # 右下尾瓣主体
        (0.69, 0.21, 0.042, 0.048, 8, 95),     # 尾瓣上翘端
        (0.50, 0.14, 0.052, 0.036, -15, 90),   # 底部细桥
        (0.24, 0.62, 0.052, 0.072, 24, 130),   # 左中斜边
    ]

    clouds = []
    for cx, cy, sx, sy, rot_deg, n in centers:
        th = np.deg2rad(rot_deg)
        raw = rng.normal(0.0, 1.0, size=(n, 2))
        raw[:, 0] *= sx
        raw[:, 1] *= sy
        c, s = np.cos(th), np.sin(th)
        rot = np.array([[c, -s], [s, c]])
        clouds.append(raw @ rot.T + np.array([cx, cy]))

    pts = np.vstack(clouds)

    # 裁剪至主外轮廓内
    keep = _smooth_polygon_contains(pts, outer_poly)
    pts = pts[keep]

    # 雕琢特征性白色空腔（中下偏右椭圆空湾）+ 右下凹口 + 底部微缺口
    hole1 = ((pts[:, 0] - 0.565) / 0.088) ** 2 + ((pts[:, 1] - 0.365) / 0.078) ** 2
    hole2 = ((pts[:, 0] - 0.505) / 0.065) ** 2 + ((pts[:, 1] - 0.275) / 0.058) ** 2
    notch_r = ((pts[:, 0] - 0.785) / 0.075) ** 2 + ((pts[:, 1] - 0.310) / 0.062) ** 2
    # 空腔边缘以低概率保留极少数散点，更接近真实 UMAP 流形
    p_drop1 = np.where(hole1 < 0.75, 0.99, np.where(hole1 < 1.12, 0.72, 0.0))
    p_drop2 = np.where(hole2 < 0.70, 0.96, np.where(hole2 < 1.08, 0.55, 0.0))
    p_drop3 = np.where(notch_r < 0.85, 0.92, 0.0)
    p_drop = np.maximum.reduce([p_drop1, p_drop2, p_drop3])
    # 中央偏左上略微稀疏的微小间隙
    gap_top = ((pts[:, 0] - 0.45) / 0.050) ** 2 + ((pts[:, 1] - 0.65) / 0.042) ** 2
    p_drop = np.maximum(p_drop, np.where(gap_top < 0.80, 0.45, 0.0))
    pts = pts[rng.random(len(pts)) > p_drop]

    # 添加右上角标志性独立小触角簇 + 极细桥接点
    sat = rng.normal([0.865, 0.785], [0.018, 0.015], size=(24, 2))
    sat_tip = rng.normal([0.892, 0.822], [0.012, 0.011], size=(9, 2))
    bridge = rng.normal([0.805, 0.708], [0.020, 0.020], size=(8, 2))
    # 添加极少数左侧边缘外飘点
    edge_left = rng.normal([0.078, 0.285], [0.018, 0.032], size=(8, 2))
    pts = np.vstack([pts, sat, sat_tip, bridge, edge_left])

    # 左列稀疏子集：保留右侧、顶部、尾瓣较高比例，显著压低左下密集群密度
    x, y = pts[:, 0], pts[:, 1]
    keep_prob = np.full(len(pts), 0.16)
    # 上半区略高
    keep_prob += 0.045 * np.clip((y - 0.45) / 0.35, 0.0, 1.0)
    # 右侧圆瓣和右中区较高
    keep_prob += 0.11 * np.exp(-(((x - 0.72) / 0.12) ** 2 + ((y - 0.52) / 0.14) ** 2))
    # 右下尾瓣略保留
    keep_prob += 0.10 * np.exp(-(((x - 0.62) / 0.10) ** 2 + ((y - 0.16) / 0.09) ** 2))
    # 右上触角保留一部分
    keep_prob += 0.24 * (x > 0.83) * (y > 0.73)
    # 左下主高密区明显稀疏
    low_left = np.exp(-(((x - 0.24) / 0.18) ** 2 + ((y - 0.30) / 0.18) ** 2))
    keep_prob -= 0.115 * low_left
    keep_prob = np.clip(keep_prob, 0.03, 0.55)

    left_mask = rng.random(len(pts)) < keep_prob
    left_idx = np.flatnonzero(left_mask)

    # 调整整体坐标，为四边留出与原图一致的优雅留白
    xmin, xmax = pts[:, 0].min(), pts[:, 0].max()
    ymin, ymax = pts[:, 1].min(), pts[:, 1].max()
    pts_norm = np.empty_like(pts)
    pts_norm[:, 0] = 0.080 + 0.810 * (pts[:, 0] - xmin) / (xmax - xmin)
    pts_norm[:, 1] = 0.082 + 0.812 * (pts[:, 1] - ymin) / (ymax - ymin)
    return pts_norm, left_idx


def _generate_signal(pts, row_idx, is_left, seed):
    """
    生成三行特征指标在全量与稀疏子集上的响应强度分布（0 表示未激活灰点，(0,1] 映射为珊瑚-正红）：
    - row 0 (信号特征 1)：左下与中左广泛激活，右上/右侧中带稀疏散点，顶部少量散点
    - row 1 (信号特征 2)：高度聚焦于左下斜带区域，右中及顶部几乎全灰
    - row 2 (信号特征 3)：左下高强度宽带 + 右中边缘与底部尾瓣明显次级簇群
    """
    rng = np.random.default_rng(seed)
    x, y = pts[:, 0], pts[:, 1]
    n = len(pts)

    g_ll = np.exp(-(((x - 0.25) / 0.16) ** 2 + ((y - 0.30) / 0.16) ** 2))
    g_ll_low = np.exp(-(((x - 0.27) / 0.16) ** 2 + ((y - 0.24) / 0.13) ** 2))
    g_ll_wide = np.exp(-(((x - 0.29) / 0.19) ** 2 + ((y - 0.33) / 0.18) ** 2))
    g_mid = np.exp(-(((x - 0.44) / 0.16) ** 2 + ((y - 0.50) / 0.16) ** 2))
    g_right = np.exp(-(((x - 0.72) / 0.12) ** 2 + ((y - 0.46) / 0.14) ** 2))
    g_r_edge = np.exp(-(((x - 0.74) / 0.09) ** 2 + ((y - 0.37) / 0.10) ** 2))
    g_bot = np.exp(-(((x - 0.53) / 0.12) ** 2 + ((y - 0.12) / 0.06) ** 2))
    g_top = np.exp(-(((x - 0.54) / 0.24) ** 2 + ((y - 0.74) / 0.14) ** 2))

    if row_idx == 0:  # 信号特征 1
        prob = 0.065 + 0.36 * g_ll + 0.16 * g_mid + 0.22 * g_right + 0.11 * g_top + 0.07 * g_bot
        if is_left:
            prob = 0.015 + 0.24 * g_ll_low + 0.10 * g_right + 0.025 * g_mid
        amp_base = 0.38 + 0.44 * g_ll + 0.20 * g_right
    elif row_idx == 1:  # 信号特征 2
        prob = 0.010 + 0.68 * g_ll_low + 0.14 * g_ll + 0.075 * g_r_edge + 0.03 * g_bot
        prob *= np.where(y > 0.60, 0.18, 1.0)
        if is_left:
            prob = 0.003 + 0.54 * np.exp(-(((x - 0.26) / 0.17) ** 2 + ((y - 0.24) / 0.10) ** 2))
            prob += 0.022 * g_right
        amp_base = 0.46 + 0.50 * g_ll_low + 0.12 * g_ll
    else:  # 信号特征 3
        prob = 0.014 + 0.72 * g_ll_wide + 0.30 * g_r_edge + 0.18 * g_right + 0.24 * g_bot
        prob *= np.where(y > 0.63, 0.18, 1.0)
        if is_left:
            prob = 0.006 + 0.14 * g_ll_low + 0.36 * g_r_edge + 0.08 * g_mid
            prob *= np.where(y > 0.65, 0.15, 1.0)
        amp_base = 0.44 + 0.52 * g_ll_wide + 0.28 * g_r_edge + 0.18 * g_bot

    prob = np.clip(prob, 0.0, 0.86)
    active = rng.random(n) < prob
    vals = np.zeros(n, dtype=float)
    n_act = int(active.sum())
    if n_act > 0:
        noise = rng.beta(1.8, 1.6, size=n_act)
        raw = 0.55 * amp_base[active] + 0.45 * noise
        vals[active] = np.clip(raw, 0.16, 1.0)
    return vals


def build_figure():
    bg_color, fg_cmap = _build_color_config()
    pts_full, left_idx = _generate_manifold(seed=42089)
    pts_left = pts_full[left_idx]

    # 画布纵横比严格贴合原图 882x1133 (AR = 0.7785)
    fig = plt.figure(figsize=(7.42, 9.25), facecolor="#FFFFFF")

    # 3x2 显式子图坐标，确保每幅子图近似正方形且间距紧凑匀称
    col_x = [0.122, 0.518]
    col_w = 0.376
    row_y = [0.668, 0.360, 0.052]  # 由上至下
    row_h = 0.286

    row_labels = ["信号特征 1", "信号特征 2", "信号特征 3"]
    spine_lw = 2.0
    marker_size = 5.0

    for r in range(3):
        vals_full = _generate_signal(pts_full, r, is_left=False, seed=1100 + r * 37)
        vals_left = _generate_signal(pts_left, r, is_left=True, seed=2200 + r * 41)

        for c in range(2):
            ax = fig.add_axes([col_x[c], row_y[r], col_w, row_h])
            ax.set_facecolor("#FFFFFF")

            xy = pts_left if c == 0 else pts_full
            vals = vals_left if c == 0 else vals_full

            # 底层未激活点
            mask0 = vals <= 0
            ax.scatter(
                xy[mask0, 0], xy[mask0, 1],
                s=marker_size, color=bg_color,
                edgecolors="none", linewidths=0,
                alpha=0.95, zorder=1, rasterized=False,
            )

            # 上层激活点按强度升序绘制，保证高响应点清晰置顶
            mask_pos = ~mask0
            if np.any(mask_pos):
                xy_p = xy[mask_pos]
                v_p = vals[mask_pos]
                order = np.argsort(v_p)
                ax.scatter(
                    xy_p[order, 0], xy_p[order, 1],
                    s=marker_size, c=v_p[order],
                    cmap=fg_cmap, vmin=0.0, vmax=1.0,
                    edgecolors="none", linewidths=0,
                    alpha=0.96, zorder=2, rasterized=False,
                )

            ax.set_xlim(0.0, 1.0)
            ax.set_ylim(0.0, 1.0)
            ax.set_xticks([])
            ax.set_yticks([])

            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_linewidth(spine_lw)
            ax.spines["bottom"].set_linewidth(spine_lw)
            ax.spines["left"].set_color("#000000")
            ax.spines["bottom"].set_color("#000000")

        # 左侧行特征标签（垂直居中于每行左列外侧）
        fig.text(
            0.068, row_y[r] + row_h * 0.50,
            row_labels[r],
            rotation=90, va="center", ha="center",
            fontsize=20.5, color="#111111", fontweight="normal",
        )

    # 右侧纵轴标签（与原图 1:1 一致：位于第一行右列外侧，自上而下阅读）
    fig.text(
        0.942, row_y[0] + row_h * 0.50,
        "嵌入维度 2",
        rotation=270, va="center", ha="center",
        fontsize=20.5, color="#111111", fontweight="normal",
    )

    # 底部横轴标签（水平居中跨双列）
    fig.text(
        0.508, 0.020,
        "嵌入维度 1",
        va="center", ha="center",
        fontsize=20.5, color="#111111", fontweight="normal",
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
    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.14,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
