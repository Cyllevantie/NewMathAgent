# -*- coding: utf-8 -*-
"""d00977: 超大型多维度调控模块聚类热图复合矩阵 (1:1 纯代码复刻, 脱敏中文化)"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """解析默认原图配色与动态换色钩子。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    discrete_recolor = bool(pal_env or custom_env)

    # 原图精确配色 (含 prompt 提取主色 #584081 #D89C73 #1B254D #B13D37 #E2E3DD #70818E #BBBAB0 #4C2845)
    orig_class = [
        "#2A9D3A",  # C1 主兴奋簇 (green)
        "#99C98E",  # C2 协同抑制簇 (olive-sage)
        "#B13D37",  # C3 支撑调控簇 (crimson)
        "#D89C73",  # C4 传导包覆簇 (peach-tan)
        "#9E5B37",  # C5 过渡前体簇 (warm brown)
        "#BE9CB7",  # C6 响应监测簇 (plum-lavender)
        "#EAB8CA",  # C7 边界通道簇 (soft rose)
    ]
    orig_region = [
        "#EFEA7A",  # R1
        "#E5CE52",  # R2
        "#D2A538",  # R3
        "#C4753A",  # R4
        "#6D7DA5",  # R5
        "#70818E",  # R6
    ]
    orig_mod_accent = ["#239B38", "#239B38", "#239B38", "#7DA349", "#B13D37", "#B87EB0"]

    cmap_a = LinearSegmentedColormap.from_list(
        "orig_a", ["#4B236E", "#584081", "#3B528B", "#21918C", "#5EC962", "#FDE725"]
    )
    cmap_b = LinearSegmentedColormap.from_list(
        "orig_b", ["#1B254D", "#223363", "#40587A", "#8B8A68", "#D9C35C", "#FCF28C"]
    )
    cmap_c = LinearSegmentedColormap.from_list(
        "orig_c", ["#0D081B", "#4C2845", "#8B226A", "#CF4446", "#F78133", "#FCFFA4"]
    )
    cmap_d = LinearSegmentedColormap.from_list(
        "orig_d", ["#FFFFFF", "#F8F3E8", "#F4D391", "#E68E4E", "#B13D37", "#6B0E16"]
    )
    cmap_umap = LinearSegmentedColormap.from_list(
        "orig_umap", ["#2F0A50", "#461E6D", "#584081", "#22918C", "#6DD154", "#FDE725"]
    )

    if discrete_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * 4)[:10]
        class_colors = [pal[i % len(pal)] for i in range(7)]
        region_colors = [pal[(i + 2) % len(pal)] for i in range(6)]
        mod_accents = [pal[0], pal[0], pal[1 % len(pal)], pal[2 % len(pal)], pal[3 % len(pal)], pal[4 % len(pal)]]
        # 仅在未指定连续色图时也从离散色板构造显著区分的连续色图，确保 theme_recolor_diff >= 0.15
        if not cmap_env:
            c0, c1, c2, c3 = pal[0], pal[1 % len(pal)], pal[2 % len(pal)], pal[3 % len(pal)]
            cmap_a = LinearSegmentedColormap.from_list("pal_a", [c0, c1, "#F4F6F8", c2])
            cmap_b = LinearSegmentedColormap.from_list("pal_b", [c1, c2, "#FAFAFA", c3])
            cmap_c = LinearSegmentedColormap.from_list("pal_c", [c2, c0, "#FFF9EE", c1])
            cmap_d = LinearSegmentedColormap.from_list("pal_d", ["#FFFFFF", c3, c1, c0])
            cmap_umap = LinearSegmentedColormap.from_list("pal_umap", [c0, c2, c1, c3])
    else:
        class_colors = orig_class
        region_colors = orig_region
        mod_accents = orig_mod_accent

    if cmap_env:
        user_cmap = plt.get_cmap(cmap_env)
        cmap_a = user_cmap
        cmap_b = user_cmap
        cmap_c = user_cmap
        cmap_d = user_cmap
        cmap_umap = user_cmap

    return {
        "class_colors": class_colors,
        "region_colors": region_colors,
        "mod_accents": mod_accents,
        "cmap_a": cmap_a,
        "cmap_b": cmap_b,
        "cmap_c": cmap_c,
        "cmap_d": cmap_d,
        "cmap_umap": cmap_umap,
        "recolor": discrete_recolor or bool(cmap_env),
    }


def _gen_cell_embedding(rng):
    """生成类似多簇真实流形的样本嵌入二维点云及簇标签。"""
    # (cx, cy, sx, sy, angle_deg, n_pts, cluster_id)
    lobes = [
        (-0.52, 0.56, 0.19, 0.15, 22, 520, 1),    # 左上主瓣 A
        (-0.62, 0.30, 0.16, 0.18, -18, 460, 2),   # 左中主瓣 B
        (-0.34, 0.16, 0.18, 0.11, 15, 360, 3),    # 中左桥瓣
        (-0.50, -0.22, 0.24, 0.14, 12, 480, 4),   # 左下瓣 (模块34高亮区)
        (-0.08, -0.30, 0.13, 0.10, -25, 280, 5),  # 下中左瓣 (模块37高亮区)
        (0.24, -0.44, 0.11, 0.08, -12, 190, 6),   # 下中右弧 (模块40高亮区)
        (-0.06, 0.42, 0.13, 0.19, -8, 360, 7),    # 中上竖瓣
        (-0.14, 0.72, 0.09, 0.08, 35, 170, 8),    # 顶hook尖角
        (0.28, 0.56, 0.11, 0.11, -30, 260, 9),    # 中右瓣 (模块91高亮区)
        (0.22, 0.28, 0.12, 0.14, 18, 250, 10),    # 中心右瓣
        (0.62, 0.34, 0.15, 0.16, 32, 340, 11),    # 右上孤岛 (模块97高亮区 Ast-like)
        (0.60, -0.14, 0.17, 0.13, -10, 360, 12),  # 右下孤岛 (模块105高亮区 Mic-like)
        (0.18, -0.05, 0.13, 0.09, 8, 210, 13),    # 中心小桥
        (0.84, 0.08, 0.07, 0.06, 0, 95, 14),      # 右缘微簇
        (-0.22, 0.00, 0.10, 0.08, -22, 150, 15),
    ]
    xs, ys, cids = [], [], []
    for cx, cy, sx, sy, ang, n, cid in lobes:
        u = rng.normal(0, 1, n)
        v = rng.normal(0, 1, n)
        # 适度扭曲使其更具流形有机感
        r = np.sqrt(u**2 + v**2)
        mask = r < 2.4
        u, v = u[mask] * sx, v[mask] * sy
        v += 0.12 * sx * np.sin(u / max(sx, 1e-3) * 1.4)
        th = np.deg2rad(ang)
        x = cx + u * np.cos(th) - v * np.sin(th)
        y = cy + u * np.sin(th) + v * np.cos(th)
        xs.append(x)
        ys.append(y)
        cids.append(np.full(len(x), cid, dtype=int))
    # 少量细长轨迹尾巴增强真实感
    t = np.linspace(0, 1, 140)
    xs.append(-0.08 + 0.14 * t + rng.normal(0, 0.015, len(t)))
    ys.append(0.62 + 0.24 * np.sin(t * 2.2) + rng.normal(0, 0.015, len(t)))
    cids.append(np.full(len(t), 8, dtype=int))

    t2 = np.linspace(0, 1, 110)
    xs.append(0.32 + 0.22 * t2 + rng.normal(0, 0.014, len(t2)))
    ys.append(0.68 - 0.12 * t2**1.5 + rng.normal(0, 0.014, len(t2)))
    cids.append(np.full(len(t2), 9, dtype=int))

    return np.concatenate(xs), np.concatenate(ys), np.concatenate(cids)


def _gen_feature_embedding(rng):
    """生成辐射状雪花/星云特征嵌入二维点云。"""
    n_arms = 17
    angles = np.linspace(0, 2 * np.pi, n_arms, endpoint=False) + rng.uniform(-0.11, 0.11, n_arms)
    lengths = rng.uniform(0.50, 0.92, n_arms)
    # 强化几个标志性长臂对应原图特征嵌入
    lengths[2] = 0.96   # 上方
    lengths[4] = 0.88   # 左上
    lengths[8] = 0.94   # 左下
    lengths[11] = 0.86  # 下方
    lengths[14] = 0.92  # 右上
    lengths[16] = 0.95  # 右侧

    xs, ys, arm_ids, rads = [], [], [], []
    # 核心晕散
    nc = 900
    rc = rng.beta(1.5, 2.8, nc) * 0.42
    tc = rng.uniform(0, 2 * np.pi, nc)
    xs.append(rc * np.cos(tc))
    ys.append(rc * np.sin(tc))
    arm_ids.append(np.full(nc, -1, dtype=int))
    rads.append(rc)

    for k, (ang, ln) in enumerate(zip(angles, lengths)):
        na = int(rng.integers(240, 390))
        t = rng.beta(1.25, 1.35, na)
        dist = 0.06 + t * ln
        bend = rng.uniform(-0.22, 0.22) * (t**1.6)
        spread = (0.045 + 0.065 * np.sin(t * np.pi)) * rng.normal(0, 1, na)
        a = ang + bend
        x = dist * np.cos(a) - spread * np.sin(a)
        y = dist * np.sin(a) + spread * np.cos(a)
        xs.append(x)
        ys.append(y)
        arm_ids.append(np.full(na, k, dtype=int))
        rads.append(dist)

    return np.concatenate(xs), np.concatenate(ys), np.concatenate(arm_ids), np.concatenate(rads)


def _draw_contour_ring(ax, x, y, mask, color="#1D2230", lw=0.95):
    """为高亮子簇绘制简洁的虚线轮廓框。"""
    pts_x, pts_y = x[mask], y[mask]
    if len(pts_x) < 12:
        return
    cx, cy = np.mean(pts_x), np.mean(pts_y)
    ang = np.arctan2(pts_y - cy, pts_x - cx)
    bins = np.linspace(-np.pi, np.pi, 22)
    rx, ry = [], []
    for i in range(len(bins) - 1):
        sub = (ang >= bins[i]) & (ang < bins[i + 1])
        if np.any(sub):
            rr = np.hypot(pts_x[sub] - cx, pts_y[sub] - cy)
            q = np.percentile(rr, 90) * 1.12
            mid = 0.5 * (bins[i] + bins[i + 1])
            rx.append(cx + q * np.cos(mid))
            ry.append(cy + q * np.sin(mid))
    if len(rx) >= 6:
        rx.append(rx[0])
        ry.append(ry[0])
        ax.plot(rx, ry, ls=(0, (2.2, 1.8)), lw=lw, color=color, zorder=8)


def _build_matrices(rng, n_mod=123, n_rows=98):
    """构造 123 模块的结构化多组学矩阵 A/B/C 与注释。"""
    # 类别块边界 (含最左 1 个共享模块)
    # [0, 1): 共享; [1, 46): C1; [46, 89): C2; [89, 95): C3; [95, 101): C4; [101, 107): C5; [107, 115): C6; [115, 123): C7
    class_edges = [1, 46, 89, 95, 101, 107, 115, 123]
    class_names = ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]

    # 行分布 (总 98 行)
    row_edges = [0, 38, 72, 77, 81, 85, 92, 98]
    row_class = np.zeros(n_rows, dtype=int)
    row_subclass = np.zeros(n_rows, dtype=int)
    row_subtype = np.zeros(n_rows, dtype=int)
    row_region = np.zeros(n_rows, dtype=int)
    for ci in range(7):
        r0, r1 = row_edges[ci], row_edges[ci + 1]
        row_class[r0:r1] = ci
        n_sub = max(2, (r1 - r0) // 4)
        row_subclass[r0:r1] = ci * 10 + np.linspace(0, n_sub - 0.01, r1 - r0).astype(int)
        row_subtype[r0:r1] = ci * 20 + np.arange(r1 - r0)
        row_region[r0:r1] = np.arange(r1 - r0) % 6

    col_class = np.zeros(n_mod, dtype=int)
    col_subclass = np.zeros(n_mod, dtype=int)
    col_subtype = np.zeros(n_mod, dtype=int)
    col_class[0] = -1  # 共享模块
    for ci in range(7):
        c0, c1 = class_edges[ci], class_edges[ci + 1]
        col_class[c0:c1] = ci
        n_sub = max(2, (c1 - c0) // 5)
        col_subclass[c0:c1] = ci * 10 + np.linspace(0, n_sub - 0.01, c1 - c0).astype(int)
        col_subtype[c0:c1] = ci * 20 + np.arange(c1 - c0)

    # 矩阵 A: 调控模块活跃度 [0, 1]
    mat_a = rng.uniform(0.02, 0.09, (n_rows, n_mod))
    # 共享模块在第 0 列整体高活跃
    mat_a[:, 0] = rng.uniform(0.50, 0.72, n_rows)
    # 块内共活跃底色 + 锐利主对角带
    for ci in range(7):
        r0, r1 = row_edges[ci], row_edges[ci + 1]
        c0, c1 = class_edges[ci], class_edges[ci + 1]
        if ci == 0:
            # C1 内部蓝绿宽共活跃背景
            base = rng.uniform(0.18, 0.34, (r1 - r0, c1 - c0))
            col_mod = rng.uniform(0.85, 1.25, (1, c1 - c0))
            mat_a[r0:r1, c0:c1] = np.clip(base * col_mod, 0, 0.55)
            # C2 对 C1 列微弱交叉
            mat_a[row_edges[1]:row_edges[2], c0:c1] += rng.uniform(0.06, 0.16, (row_edges[2] - row_edges[1], c1 - c0))
        elif ci == 1:
            mat_a[r0:r1, c0:c1] = rng.uniform(0.15, 0.28, (r1 - r0, c1 - c0))
            mat_a[row_edges[0]:row_edges[1], c0:c1] += rng.uniform(0.03, 0.10, (row_edges[1] - row_edges[0], c1 - c0))
        else:
            mat_a[r0:r1, c0:c1] = rng.uniform(0.28, 0.52, (r1 - r0, c1 - c0))

        # 对角高亮轨迹 (更饱满有机)
        nr, nc = r1 - r0, c1 - c0
        for r in range(nr):
            c_center = int(round(r * (nc - 1) / max(1, nr - 1)))
            for dc in range(-3, 4):
                c = c_center + dc
                if 0 <= c < nc:
                    boost = 0.72 * np.exp(-(dc**2) / 2.2) + rng.uniform(-0.08, 0.14)
                    mat_a[r0 + r, c0 + c] = np.clip(mat_a[r0 + r, c0 + c] + boost, 0, 1.0)
    # 少量随机竖条（区域共有模块）与散点星光
    for col in [4, 5, 11, 12, 18, 19, 25, 26, 33, 40, 41, 52, 58, 61, 70, 76, 79, 91, 98, 104, 111, 119]:
        mat_a[:, col] = np.clip(mat_a[:, col] + rng.uniform(0.10, 0.28, n_rows), 0, 1.0)
    mat_a = np.clip(0.80 * mat_a + 0.20 * gaussian_filter(mat_a, sigma=(0.8, 0.6)), 0, 1.0)

    # 矩阵 B: 探针指标活跃度 [0, 3] (深蓝背景, 丰满黄白对角块 + 稀疏横线)
    mat_b = rng.uniform(0.05, 0.36, (n_rows, n_mod))
    mat_b[:, 0] = rng.uniform(1.0, 2.2, n_rows)
    for ci in range(7):
        r0, r1 = row_edges[ci], row_edges[ci + 1]
        c0, c1 = class_edges[ci], class_edges[ci + 1]
        nr, nc = r1 - r0, c1 - c0
        if ci in (0, 1):
            mat_b[r0:r1, c0:c1] += rng.uniform(0.12, 0.78, (nr, nc))
        else:
            mat_b[r0:r1, c0:c1] += rng.uniform(0.95, 1.95, (nr, nc))
        for r in range(nr):
            cc = int(round(r * (nc - 1) / max(1, nr - 1)))
            for dc in range(-4, 5):
                c = cc + dc
                if 0 <= c < nc:
                    mat_b[r0 + r, c0 + c] += (2.15 * np.exp(-(dc**2) / 3.8)) * rng.uniform(0.62, 1.22)
    # 稀疏亮横线与跨块特征斑点
    for r in rng.choice(n_rows, 22, replace=False):
        cols = rng.choice(n_mod, rng.integers(8, 22), replace=False)
        mat_b[r, cols] += rng.uniform(0.75, 1.55, len(cols))
    for _ in range(180):
        rr, cc = rng.integers(0, n_rows), rng.integers(0, n_mod)
        mat_b[rr, cc] += rng.uniform(0.6, 1.6)
    mat_b = np.clip(0.74 * mat_b + 0.26 * gaussian_filter(mat_b, sigma=(0.8, 0.85)), 0, 3.0)

    # 矩阵 C: 通道响应强度 [0, 3] (黑紫背景, 炽热橙黄对角块 + 散点条纹)
    mat_c = rng.uniform(0.0, 0.24, (n_rows, n_mod))
    mat_c[:, 0] = rng.uniform(1.1, 2.4, n_rows)
    for ci in range(7):
        r0, r1 = row_edges[ci], row_edges[ci + 1]
        c0, c1 = class_edges[ci], class_edges[ci + 1]
        nr, nc = r1 - r0, c1 - c0
        if ci == 0:
            mat_c[r0:r1, c0:c1] += rng.exponential(0.42, (nr, nc))
        elif ci == 1:
            mat_c[r0:r1, c0:c1] += rng.exponential(0.38, (nr, nc))
        else:
            mat_c[r0:r1, c0:c1] += rng.uniform(1.25, 2.55, (nr, nc))
        for r in range(nr):
            cc = int(round(r * (nc - 1) / max(1, nr - 1)))
            for dc in range(-4, 5):
                c = cc + dc
                if 0 <= c < nc:
                    mat_c[r0 + r, c0 + c] += (2.55 * np.exp(-(dc**2) / 3.4)) * rng.uniform(0.58, 1.28)
    # 类似原图 C1/C2 若干垂直橙紫条纹与离散热点
    for col in [2, 6, 8, 15, 22, 27, 31, 38, 43, 52, 63, 74, 81]:
        r_hi = row_edges[1] if col < 46 else row_edges[2]
        r_lo = 0 if col < 46 else row_edges[1]
        mat_c[r_lo:r_hi, col] += rng.uniform(0.55, 1.45, r_hi - r_lo)
    for _ in range(240):
        rr, cc = rng.integers(0, n_rows), rng.integers(0, n_mod)
        mat_c[rr, cc] += rng.uniform(0.65, 1.85)
    mat_c = np.clip(0.76 * mat_c + 0.24 * gaussian_filter(mat_c, sigma=(0.6, 0.65)), 0, 3.0)

    # 123 个模块的特征数量 (视觉上呈现左低中稳右渐高的平滑分布 + 少量峰值)
    x_idx = np.linspace(0, 1, n_mod)
    counts = 8000 + 28000 * np.exp(-((x_idx - 0.34) / 0.26) ** 2) + 18000 * np.exp(-((x_idx - 0.78) / 0.20) ** 2)
    counts += rng.uniform(1500, 14000, n_mod)
    counts[0] = 3500
    counts[33] = 103285
    counts[36] = 25821
    counts[39] = 12456
    counts[90] = 113416
    counts[96] = 21119
    counts[104] = 27147

    # 矩阵 D: 多维度工况富集矩阵 (26 行 x 60 亚型列)
    d_cols = 60
    d_rows = 26
    d_edges = [0, 22, 40, 44, 48, 51, 55, 60]  # C1=22, C2=18, C3=4, C4=4, C5=3, C6=4, C7=5
    mat_d = rng.uniform(0.0, 0.85, (d_rows, d_cols))
    # 顶部 0..8 行: C1/C2 强富集, C3/C4/C5 中度橙色
    for r in range(9):
        mat_d[r, 0:40] = rng.uniform(7.5, 16.5, 40) - 0.35 * r
        mat_d[r, 40:44] = rng.uniform(2.5, 7.2, 4)
        mat_d[r, 44:48] = rng.uniform(2.0, 6.2, 4)
        mat_d[r, 48:51] = rng.uniform(4.2, 10.5, 3)
        mat_d[r, 51:60] = rng.uniform(0.0, 1.3, 9)
    # 强化第 0..3 行最深红
    mat_d[0:4, 0:22] = np.clip(mat_d[0:4, 0:22] + rng.uniform(1.8, 3.8, (4, 22)), 0, 17.5)
    # 第 9..12 行: 渐变稀疏带
    for r in range(9, 13):
        mat_d[r, 0:40] = rng.uniform(1.8, 6.5, 40) * (1.0 - 0.18 * (r - 9))
        mat_d[r, 40:51] = rng.uniform(0.6, 4.2, 11)
        mat_d[r, 51:60] = rng.uniform(0.0, 0.9, 9)
    # 第 13 行: C6 显著鲜红簇 (对应监测计数特征)
    mat_d[13, 51:55] = rng.uniform(11.0, 15.8, 4)
    mat_d[13, 40:51] = rng.uniform(0.5, 2.8, 11)
    # 第 15..16 行: C3 柔和橙黄条
    mat_d[15:17, 40:44] = rng.uniform(3.2, 6.8, (2, 4))
    mat_d[15:17, 48:51] = rng.uniform(1.5, 4.2, (2, 3))
    # 第 18..19 行: C1/C2 淡橙横带
    mat_d[18:20, 0:40] = rng.uniform(2.2, 6.2, (2, 40))
    mat_d[18:20, 44:51] = rng.uniform(1.2, 3.8, (2, 7))
    # 第 21..22 行: C6 橙红块
    mat_d[21:23, 51:55] = rng.uniform(6.0, 10.8, (2, 4))
    mat_d[21:23, 44:48] = rng.uniform(1.8, 4.8, (2, 4))
    # 第 23..25 行: C6 底部显著条带 (基准退化检验 A/B/C)
    mat_d[23:26, 51:55] = rng.uniform(7.5, 13.5, (3, 4))
    mat_d[23:26, 0:40] = rng.uniform(0.2, 2.0, (3, 40))
    mat_d[23:26, 40:48] = rng.uniform(0.8, 3.2, (3, 8))
    mat_d = np.clip(mat_d, 0, 17.5)

    return {
        "class_edges": class_edges,
        "row_edges": row_edges,
        "class_names": class_names,
        "row_class": row_class,
        "row_subclass": row_subclass,
        "row_subtype": row_subtype,
        "row_region": row_region,
        "col_class": col_class,
        "col_subclass": col_subclass,
        "col_subtype": col_subtype,
        "mat_a": mat_a,
        "mat_b": mat_b,
        "mat_c": mat_c,
        "counts": counts,
        "mat_d": mat_d,
        "d_edges": d_edges,
    }


def _color_from_int(ids, base_colors, rng_shift=0.0):
    """由整型编号生成带轻微明度变化的 RGB 颜色数组。"""
    rgb_base = np.array([matplotlib.colors.to_rgb(c) for c in base_colors])
    out = np.zeros((len(ids), 3))
    for i, val in enumerate(ids):
        if val < 0:
            out[i] = [0.46, 0.44, 0.50]
        else:
            c = rgb_base[val % len(rgb_base)]
            # 按编号确定性微调明度
            delta = (((val * 37) % 11) - 5) * 0.032 + rng_shift
            out[i] = np.clip(c + delta, 0.05, 0.96)
    return out


def _draw_side_annot(ax, row_class, row_subclass, row_subtype, row_region, class_colors, region_colors, add_headers=False):
    """绘制热图左侧 4 列注释条 (类别 / 子类 / 亚型 / 区域)。"""
    n_rows = len(row_class)
    strip = np.zeros((n_rows, 4, 3))
    strip[:, 0, :] = _color_from_int(row_class, class_colors, 0.0)
    strip[:, 1, :] = _color_from_int(row_subclass, class_colors + region_colors, 0.02)
    strip[:, 2, :] = _color_from_int(row_subtype, region_colors + class_colors, -0.02)
    strip[:, 3, :] = _color_from_int(row_region, region_colors, 0.0)
    ax.imshow(strip, aspect="auto", interpolation="nearest", origin="upper")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    for xsep in (0.5, 1.5, 2.5):
        ax.axvline(xsep, color="white", lw=0.45)
    if add_headers:
        labels = ["类别", "子类", "亚型", "区域"]
        for idx, lab in enumerate(labels):
            ax.text(
                idx, -1.8, lab, rotation=90, ha="center", va="bottom",
                fontsize=5.5, color="#222222", transform=ax.transData, clip_on=False,
            )


def _draw_class_boxes(ax, row_edges, col_edges, class_names, label_y_offset=0.5, fontsize=7.6):
    """在热图 A/B/C 上绘制 7 个白框块边界及白色类别标注。"""
    for ci in range(7):
        r0, r1 = row_edges[ci], row_edges[ci + 1]
        c0, c1 = col_edges[ci], col_edges[ci + 1]
        rect = patches.Rectangle(
            (c0 - 0.5, r0 - 0.5), c1 - c0, r1 - r0,
            linewidth=1.25, edgecolor="#FFFFFF", facecolor="none", zorder=5,
        )
        ax.add_patch(rect)
        # 与原图一致，标注位于白框左上角外侧/内侧清晰位置
        if ci == 0:
            ax.text(c0 + 0.8, r0 + 1.0, class_names[ci], color="#FFFFFF", fontsize=fontsize,
                    fontweight="bold", va="top", ha="left", zorder=6)
        elif ci == 1:
            ax.text(c0 + 1.2, r0 + 1.0, class_names[ci], color="#FFFFFF", fontsize=fontsize,
                    fontweight="bold", va="top", ha="left", zorder=6)
        elif ci == 6:
            ax.text(c0 + 0.4, r0 - 1.4, class_names[ci], color="#FFFFFF", fontsize=fontsize - 0.5,
                    fontweight="bold", va="bottom", ha="left", zorder=6)
        else:
            ax.text(c0 + 0.2, r0 - 1.1, class_names[ci], color="#FFFFFF", fontsize=fontsize - 0.4,
                    fontweight="bold", va="bottom", ha="left", zorder=6)


def _draw_matrix_schematic(ax, title, row_lab, col_lab, accent="#B8BCC0"):
    """绘制右上角微型矩阵降维示意图。"""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    rect = patches.Rectangle((0.18, 0.16), 0.72, 0.62, facecolor="#F5F6F7", edgecolor="#555A60", lw=0.9)
    ax.add_patch(rect)
    for g in np.linspace(0.18, 0.90, 7):
        ax.plot([g, g], [0.16, 0.78], color="#CFD3D6", lw=0.45)
    for g in np.linspace(0.16, 0.78, 6):
        ax.plot([0.18, 0.90], [g, g], color="#CFD3D6", lw=0.45)
    # 少量高亮单元格增强示意感
    for gx, gy in [(0.30, 0.56), (0.42, 0.46), (0.54, 0.36), (0.66, 0.26)]:
        ax.add_patch(patches.Rectangle((gx, gy), 0.12, 0.10, facecolor=accent, edgecolor="none", alpha=0.55))
    ax.text(0.54, 0.85, title, ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#222222")
    ax.text(0.11, 0.47, row_lab, ha="center", va="center", rotation=90, fontsize=6.4, color="#333333")
    ax.text(0.54, 0.08, col_lab, ha="center", va="top", fontsize=6.4, color="#333333")


def build_figure(out_png: Path):
    rng = np.random.default_rng(20261226)
    theme = _resolve_theme()
    class_colors = theme["class_colors"]
    region_colors = theme["region_colors"]
    mod_accents = theme["mod_accents"]
    cmap_a = theme["cmap_a"]
    cmap_b = theme["cmap_b"]
    cmap_c = theme["cmap_c"]
    cmap_d = theme["cmap_d"]
    cmap_umap = theme["cmap_umap"]

    data = _build_matrices(rng, n_mod=123, n_rows=98)
    cx, cy, cids = _gen_cell_embedding(rng)
    fx, fy, f_arms, f_rads = _gen_feature_embedding(rng)

    # 1370x2100 => AR = 0.65238
    fig = plt.figure(figsize=(11.5, 17.625), facecolor="#FFFFFF")
    # 隐藏全幅背景锚点锁死纵横比，防止 bbox_inches="tight" 裁边偏差
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.axis("off")
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0, lw=0)
    ax_anchor.add_patch(patches.Rectangle((0.0, 0.0), 0.002, 0.002, facecolor="#FFFFFF", edgecolor="none"))
    ax_anchor.add_patch(patches.Rectangle((0.998, 0.998), 0.002, 0.002, facecolor="#FFFFFF", edgecolor="none"))

    # 主对齐横向坐标 (统一 A/B/C/D)
    x_strip = 0.032
    w_strip = 0.034
    x_main = 0.068
    w_main = 0.802

    # ---------- 顶部总标题 ----------
    fig.text(0.008, 0.986, "A", fontsize=15.0, fontweight="bold", va="center", ha="left", color="#111111")
    fig.text(
        0.028, 0.986,
        "整合 1,010,153 项候选调控元件、123 个模块、指标活跃度、响应强度与风险因子解析",
        fontsize=11.4, fontweight="bold", va="center", ha="left", color="#1A1A1A",
    )

    # ---------- Panel A Row 1 & Row 2: 6 对样本嵌入与特征嵌入 ----------
    mod_meta = [
        {"name": "模块-34", "col_idx": 33, "cid": 4,  "clab": "C1-T3 簇",  "cpos": (-0.06, -0.34), "arms": [8, 9],   "cnt": "103,285\n项特征", "tpos": (-0.42, -0.62)},
        {"name": "模块-37", "col_idx": 36, "cid": 5,  "clab": "C1-P1 簇",  "cpos": (0.28, -0.26),  "arms": [10, 11], "cnt": "25,821\n项特征",  "tpos": (-0.54, -0.62)},
        {"name": "模块-40", "col_idx": 39, "cid": 6,  "clab": "C1-G2 簇",  "cpos": (0.48, -0.18),  "arms": [11, 12], "cnt": "12,456\n项特征",  "tpos": (-0.36, -0.58)},
        {"name": "模块-91", "col_idx": 90, "cid": 9,  "clab": "C2-M2 簇",  "cpos": (0.04, -0.34),  "arms": [4, 5],   "cnt": "113,416\n项特征", "tpos": (-0.50, 0.42)},
        {"name": "模块-97", "col_idx": 96, "cid": 11, "clab": "C3 类别",   "cpos": (0.64, 0.64),   "arms": [14],     "cnt": "21,119\n项特征",  "tpos": (0.56, 0.56)},
        {"name": "模块-105","col_idx": 104,"cid": 12, "clab": "C6 类别",   "cpos": (0.14, 0.06),   "arms": [16],     "cnt": "27,147\n项特征",  "tpos": (0.66, -0.34)},
    ]

    emb_w = 0.123
    emb_gap = 0.0095
    emb_x0 = x_main + 0.002
    y_row1, h_emb = 0.870, 0.088
    y_row2 = 0.778

    fig.text(0.015, y_row1 + h_emb / 2, "样本嵌入\n(模块活跃度)", rotation=90, ha="center", va="center", fontsize=8.0, color="#222222")
    fig.text(0.015, y_row2 + h_emb / 2, "特征嵌入\n(模块内要素)", rotation=90, ha="center", va="center", fontsize=8.0, color="#222222")

    emb_centers_x = []
    for k, mm in enumerate(mod_meta):
        ex = emb_x0 + k * (emb_w + emb_gap)
        emb_centers_x.append(ex + emb_w * 0.5)
        accent = mod_accents[k]

        # 模块标题
        fig.text(ex + emb_w * 0.5, y_row1 + h_emb + 0.009, mm["name"],
                 ha="center", va="center", fontsize=8.8, fontweight="bold", color=accent)

        # Row 1: 样本嵌入 (模块活跃度)
        ax1 = fig.add_axes([ex, y_row1, emb_w, h_emb])
        ax1.set_facecolor("#FFFFFF")
        vals = rng.uniform(0.0, 0.11, len(cx))
        hi = cids == mm["cid"]
        vals[hi] = np.clip(rng.uniform(0.68, 1.0, np.sum(hi)), 0, 1)
        # 邻近簇少量中等响应
        if k in (0, 1, 2):
            vals[(cids == 3) | (cids == 4)] = np.maximum(vals[(cids == 3) | (cids == 4)], rng.uniform(0.18, 0.42, np.sum((cids == 3) | (cids == 4))))
        elif k == 3:
            vals[cids == 10] = np.maximum(vals[cids == 10], rng.uniform(0.20, 0.40, np.sum(cids == 10)))

        order = np.argsort(vals)
        ax1.scatter(cx[order], cy[order], c=vals[order], cmap=cmap_umap, vmin=0, vmax=1,
                    s=3.2, linewidths=0, edgecolors="none", alpha=0.96, rasterized=True)
        _draw_contour_ring(ax1, cx, cy, hi, color="#1F2433", lw=0.85)
        tx, ty = mm["cpos"]
        ax1.text(tx, ty, mm["clab"], fontsize=6.5, fontweight="bold", color=accent,
                 ha="center", va="center", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.72))
        ax1.set_xlim(-0.98, 0.98)
        ax1.set_ylim(-0.78, 0.98)
        ax1.axis("off")

        # Row 2: 特征嵌入 (模块内元素高亮)
        ax2 = fig.add_axes([ex, y_row2, emb_w, h_emb])
        ax2.set_facecolor("#FFFFFF")
        # 淡灰星云背景 (#E2E3DD / #BBBAB0)
        bg_tone = 0.74 + 0.16 * np.clip(f_rads, 0, 1)
        bg_colors = np.stack([bg_tone, bg_tone + 0.004, bg_tone - 0.012], axis=1)
        ax2.scatter(fx, fy, c=bg_colors, s=2.6, linewidths=0, edgecolors="none", alpha=0.56, rasterized=True)

        fhi = np.isin(f_arms, mm["arms"]) & (f_rads > 0.22)
        if np.any(fhi):
            f_cmap = LinearSegmentedColormap.from_list(f"f_{k}", ["#E2E4DD", accent])
            f_val = np.clip((f_rads[fhi] - 0.20) / 0.70, 0.20, 1.0)
            forder = np.argsort(f_val)
            ax2.scatter(fx[fhi][forder], fy[fhi][forder], c=f_val[forder], cmap=f_cmap, vmin=0, vmax=1,
                        s=3.6, linewidths=0, edgecolors="none", alpha=0.92, rasterized=True)
        # 标注数字
        atx, aty = mm["tpos"]
        ax2.text(atx, aty, mm["cnt"], fontsize=6.4, fontweight="bold", color=accent,
                 ha="center", va="center", linespacing=1.08,
                 bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.55))
        ax2.set_xlim(-1.05, 1.05)
        ax2.set_ylim(-1.05, 1.05)
        ax2.axis("off")

    # 右上矩阵降维示意图
    ax_s1 = fig.add_axes([0.892, y_row1 + 0.006, 0.095, h_emb - 0.006])
    _draw_matrix_schematic(ax_s1, "特征矩阵", "样本", "特征", accent=class_colors[0])
    ax_s2 = fig.add_axes([0.892, y_row2 + 0.006, 0.095, h_emb - 0.006])
    _draw_matrix_schematic(ax_s2, "转置特征矩阵", "特征", "样本", accent=class_colors[2])

    # 示意图与 Row 1/2 之间的箭头与“降维”标签
    ax_arr = fig.add_axes([0.858, y_row2, 0.042, y_row1 + h_emb - y_row2])
    ax_arr.set_xlim(0, 1)
    ax_arr.set_ylim(0, 1)
    ax_arr.axis("off")
    ax_arr.annotate("", xy=(0.12, 0.78), xytext=(0.86, 0.78),
                    arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.0, mutation_scale=8))
    ax_arr.annotate("", xy=(0.12, 0.24), xytext=(0.86, 0.24),
                    arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.0, mutation_scale=8))
    ax_arr.annotate("", xy=(0.56, 0.61), xytext=(0.56, 0.76),
                    arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.8, mutation_scale=7))
    ax_arr.annotate("", xy=(0.56, 0.41), xytext=(0.56, 0.26),
                    arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.8, mutation_scale=7))
    ax_arr.text(0.56, 0.51, "降维", ha="center", va="center", rotation=90, fontsize=6.6, color="#222222")

    # ---------- 123 模块特征数丝带条 + 向上曲线箭头 ----------
    y_rib = 0.733
    h_rib = 0.025
    ax_rib = fig.add_axes([x_main, y_rib, w_main, h_rib])
    n_mod = 123
    class_edges = data["class_edges"]
    counts = data["counts"]
    max_c = float(np.max(counts))

    # 绘制 123 个倾斜丝带柱体，复刻原图标志性波浪拱形特征数分布
    top_x_edges = np.linspace(0.0, 1.0, n_mod + 1)
    # 轻微向中心聚集的顶部丝带效果
    for i in range(n_mod):
        c_cls = data["col_class"][i]
        fc = "#78757E" if c_cls < 0 else class_colors[c_cls]
        # 丝带顶部按计数平滑形成曲线高度
        h_val = 0.28 + 0.68 * (counts[i] / max_c) ** 0.72
        x0_b, x1_b = i / n_mod, (i + 1) / n_mod
        # 顶部带轻微弧度斜切
        x0_t = 0.02 + 0.96 * top_x_edges[i]
        x1_t = 0.02 + 0.96 * top_x_edges[i + 1]
        poly = patches.Polygon(
            [(x0_b, 0.0), (x1_b, 0.0), (x1_t, h_val), (x0_t, h_val)],
            closed=True, facecolor=fc, edgecolor="#2A2A2A", lw=0.35, alpha=0.88,
        )
        ax_rib.add_patch(poly)
    ax_rib.set_xlim(0, 1)
    ax_rib.set_ylim(0, 1.08)
    ax_rib.axis("off")

    fig.text(x_main + w_main + 0.008, y_rib + h_rib * 0.72, "各模块特征数", fontsize=7.0, va="center", ha="left", color="#222222")
    fig.text(x_main + w_main + 0.008, y_rib + h_rib * 0.18, "123 个调控模块", fontsize=7.0, va="center", ha="left", color="#222222")

    # 6 条弯曲连接箭头 (单段平滑曲线直指 Row 2 嵌入底部，无折角)
    ax_conn = fig.add_axes([0.0, y_rib - 0.002, 1.0, y_row2 - y_rib + 0.012], zorder=6)
    ax_conn.set_xlim(0, 1)
    ax_conn.set_ylim(0, 1)
    ax_conn.axis("off")
    for k, mm in enumerate(mod_meta):
        x_start = x_main + (mm["col_idx"] + 0.5) / n_mod * w_main
        x_end = emb_centers_x[k]
        ax_conn.scatter([x_start], [0.06], s=14, color="#151515", zorder=10)
        verts = [
            (x_start, 0.08),
            (x_start, 0.48),
            (x_end, 0.46),
            (x_end, 0.90),
        ]
        codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
        ax_conn.add_patch(patches.PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="#1E1E1E", lw=0.85))
        ax_conn.annotate(
            "", xy=(x_end, 0.95), xytext=(x_end, 0.88),
            arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=0.85, mutation_scale=7),
        )

    # ---------- 主热图 A: 调控模块活跃度 ----------
    y_a, h_a = 0.562, 0.170
    ax_sa = fig.add_axes([x_strip, y_a, w_strip, h_a])
    _draw_side_annot(ax_sa, data["row_class"], data["row_subclass"], data["row_subtype"], data["row_region"],
                     class_colors, region_colors, add_headers=True)

    ax_a = fig.add_axes([x_main, y_a, w_main, h_a])
    im_a = ax_a.imshow(data["mat_a"], aspect="auto", cmap=cmap_a, vmin=0, vmax=1.0, interpolation="nearest")
    _draw_class_boxes(ax_a, data["row_edges"], class_edges, data["class_names"], fontsize=7.6)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_visible(False)
    fig.text(0.015, y_a + h_a / 2, "调控模块活跃度", rotation=90, ha="center", va="center", fontsize=8.4, color="#222222")

    # A 右侧图例组: colorbar + 区域 + 类别
    cax_a = fig.add_axes([0.892, y_a + 0.125, 0.011, 0.041])
    cb_a = fig.colorbar(im_a, cax=cax_a)
    cb_a.set_ticks([0.05, 0.95])
    cb_a.set_ticklabels(["低", "高"])
    cb_a.ax.tick_params(labelsize=6.6, length=0, pad=2)
    cb_a.outline.set_linewidth(0.5)
    fig.text(0.922, y_a + 0.145, "调控模块\n活跃度", fontsize=6.6, va="center", ha="left", color="#222222", linespacing=1.15)

    # 区域色块图例
    ax_lg = fig.add_axes([0.885, y_a + 0.002, 0.105, 0.118])
    ax_lg.set_xlim(0, 1)
    ax_lg.set_ylim(0, 1)
    ax_lg.axis("off")
    ax_lg.text(0.02, 0.72, "区域", rotation=90, ha="center", va="center", fontsize=6.6, color="#222222")
    for idx, rc in enumerate(region_colors):
        yy = 0.89 - idx * 0.068
        ax_lg.add_patch(patches.Rectangle((0.12, yy), 0.11, 0.056, facecolor=rc, edgecolor="none"))
        ax_lg.text(0.28, yy + 0.028, f"R{idx + 1} 区域", fontsize=6.3, va="center", ha="left", color="#222222")

    ax_lg.text(0.02, 0.24, "类别", rotation=90, ha="center", va="center", fontsize=6.6, color="#222222")
    for idx, cc in enumerate(class_colors):
        yy = 0.43 - idx * 0.068
        ax_lg.add_patch(patches.Rectangle((0.12, yy), 0.11, 0.056, facecolor=cc, edgecolor="none"))
        ax_lg.text(0.28, yy + 0.028, f"C{idx + 1} 类别", fontsize=6.3, va="center", ha="left", color="#222222")

    # ---------- A 下方 2 行模块关联类型注释条 ----------
    y_bot, h_bot = 0.543, 0.015
    ax_bot = fig.add_axes([x_main, y_bot, w_main, h_bot])
    bot_strip = np.zeros((2, n_mod, 3))
    bot_strip[0, :, :] = _color_from_int(data["col_subtype"], class_colors + region_colors, 0.0)
    bot_strip[1, :, :] = _color_from_int(data["col_subclass"], class_colors, 0.0)
    ax_bot.imshow(bot_strip, aspect="auto", interpolation="nearest")
    ax_bot.axhline(0.5, color="white", lw=0.6)
    ax_bot.set_xticks([])
    ax_bot.set_yticks([])
    for sp in ax_bot.spines.values():
        sp.set_visible(False)
    fig.text(x_strip + w_strip * 0.5, y_bot + h_bot * 0.5, "模块关联\n类别", fontsize=5.8, ha="center", va="center", color="#222222", linespacing=1.05)
    fig.text(x_main + w_main + 0.008, y_bot + h_bot * 0.74, "模块亚型", fontsize=6.5, va="center", ha="left", color="#222222")
    fig.text(x_main + w_main + 0.008, y_bot + h_bot * 0.25, "模块子类", fontsize=6.5, va="center", ha="left", color="#222222")

    # ---------- Panel B: 探针指标活跃度 ----------
    y_b, h_b = 0.415, 0.116
    fig.text(0.008, y_b + h_b + 0.007, "B", fontsize=14.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_sb = fig.add_axes([x_strip, y_b, w_strip, h_b])
    _draw_side_annot(ax_sb, data["row_class"], data["row_subclass"], data["row_subtype"], data["row_region"],
                     class_colors, region_colors)
    ax_b = fig.add_axes([x_main, y_b, w_main, h_b])
    im_b = ax_b.imshow(data["mat_b"], aspect="auto", cmap=cmap_b, vmin=0, vmax=3.0, interpolation="nearest")
    _draw_class_boxes(ax_b, data["row_edges"], class_edges, data["class_names"], fontsize=7.4)
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_visible(False)
    fig.text(0.015, y_b + h_b / 2, "探针指标活跃度", rotation=90, ha="center", va="center", fontsize=8.4, color="#222222")

    cax_b = fig.add_axes([0.892, y_b + 0.036, 0.011, 0.044])
    cb_b = fig.colorbar(im_b, cax=cax_b)
    cb_b.set_ticks([0, 3])
    cb_b.ax.tick_params(labelsize=6.8, length=2, pad=2)
    cb_b.outline.set_linewidth(0.5)
    fig.text(0.922, y_b + 0.058, "探针活跃度", fontsize=6.8, va="center", ha="left", color="#222222")

    # ---------- Panel C: 通道响应强度 ----------
    y_c, h_c = 0.289, 0.116
    fig.text(0.008, y_c + h_c + 0.007, "C", fontsize=14.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_sc = fig.add_axes([x_strip, y_c, w_strip, h_c])
    _draw_side_annot(ax_sc, data["row_class"], data["row_subclass"], data["row_subtype"], data["row_region"],
                     class_colors, region_colors)
    ax_c = fig.add_axes([x_main, y_c, w_main, h_c])
    im_c = ax_c.imshow(data["mat_c"], aspect="auto", cmap=cmap_c, vmin=0, vmax=3.0, interpolation="nearest")
    _draw_class_boxes(ax_c, data["row_edges"], class_edges, data["class_names"], fontsize=7.4)
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(False)
    fig.text(0.015, y_c + h_c / 2, "通道响应强度", rotation=90, ha="center", va="center", fontsize=8.4, color="#222222")

    cax_c = fig.add_axes([0.892, y_c + 0.036, 0.011, 0.044])
    cb_c = fig.colorbar(im_c, cax=cax_c)
    cb_c.set_ticks([0, 3])
    cb_c.ax.tick_params(labelsize=6.8, length=2, pad=2)
    cb_c.outline.set_linewidth(0.5)
    fig.text(0.922, y_c + 0.058, "响应强度", fontsize=6.8, va="center", ha="left", color="#222222")

    # C 下方横向模块分组括号
    ax_br = fig.add_axes([x_main, 0.268, w_main, 0.018])
    ax_br.set_xlim(0, n_mod)
    ax_br.set_ylim(0, 1)
    ax_br.axis("off")
    groups = [
        (1, 46, "C1 组模块"),
        (46, 89, "C2 组模块"),
        (89, 115, "C3-C6 组模块"),
        (115, 123, "C7 模块"),
    ]
    ax_br.annotate("", xy=(0.5, 0.96), xytext=(0.5, 0.42),
                   arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.7, mutation_scale=6))
    ax_br.text(0.5, 0.14, "共享", ha="center", va="center", fontsize=6.4, color="#222222")
    for g0, g1, glab in groups:
        ax_br.plot([g0 + 0.6, g1 - 0.6], [0.68, 0.68], color="#222222", lw=0.85)
        ax_br.plot([g0 + 0.6, g0 + 0.6], [0.68, 0.92], color="#222222", lw=0.75)
        ax_br.plot([g1 - 0.6, g1 - 0.6], [0.68, 0.92], color="#222222", lw=0.75)
        ax_br.text(0.5 * (g0 + g1), 0.18, glab, ha="center", va="center", fontsize=6.8, color="#222222")

    # ---------- Panel D: 多维度工况特征富集分析矩阵 ----------
    y_d, h_d = 0.098, 0.158
    fig.text(0.008, y_d + h_d + 0.008, "D", fontsize=14.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax_d = fig.add_axes([x_main, y_d, w_main, h_d])
    mat_d = data["mat_d"]
    im_d = ax_d.imshow(mat_d, aspect="auto", cmap=cmap_d, vmin=0, vmax=16.5, interpolation="nearest")
    n_dr, n_dc = mat_d.shape

    # 细网格线包围每个单元格 (复刻原图 D 表格质感)
    for r in range(n_dr + 1):
        ax_d.axhline(r - 0.5, color="#8D8D89", lw=0.38, zorder=3)
    for c in range(n_dc + 1):
        ax_d.axvline(c - 0.5, color="#8D8D89", lw=0.38, zorder=3)
    # 类别间加粗黑线分隔
    for edge in data["d_edges"][1:-1]:
        ax_d.axvline(edge - 0.5, color="#1D1D1D", lw=1.25, zorder=4)
    for sp in ax_d.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#2A2A2A")
        sp.set_linewidth(0.9)

    row_labels_d = [
        "综合性能指数", "稳健性评分", "波动敏感度", "周期稳定性", "漂移系数",
        "噪声容限", "时延偏移", "收敛速率", "负载阈值", "峰值损耗",
        "频谱离散度", "异常检出率", "瞬态响应", "耦合强度", "阻尼系数",
        "边界容差", "通道串扰", "谐波畸变", "动态余量", "能耗效率",
        "温升梯度", "残差偏度", "离散偏移", "退化基准 A", "退化基准 B", "退化基准 C",
    ]
    ax_d.set_yticks(np.arange(n_dr))
    ax_d.set_yticklabels(row_labels_d, fontsize=6.6, color="#1F1F1F")
    ax_d.yaxis.tick_right()
    ax_d.tick_params(axis="y", which="both", length=4.5, width=0.55, color="#333333", pad=3)

    # 底部 60 个脱敏亚型标签，按类别着色
    d_edges = data["d_edges"]
    col_labels_d = []
    col_text_colors = []
    for ci in range(7):
        cnt = d_edges[ci + 1] - d_edges[ci]
        for j in range(cnt):
            col_labels_d.append(f"S{ci + 1}-{j + 1:02d} 簇")
            # 确保白底上浅色类别文本可读性
            col_text_colors.append(class_colors[ci])
    ax_d.set_xticks(np.arange(n_dc))
    ax_d.set_xticklabels(col_labels_d, rotation=90, fontsize=6.0, ha="center", va="top")
    ax_d.tick_params(axis="x", which="both", length=2.2, width=0.45, color="#555555", pad=2)
    for tick_lab, tc in zip(ax_d.get_xticklabels(), col_text_colors):
        rgb = matplotlib.colors.to_rgb(tc)
        # 若颜色太亮则略微压暗以提升印刷对比度
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        if lum > 0.72:
            rgb = tuple(max(0.0, v * 0.74) for v in rgb)
        tick_lab.set_color(rgb)

    fig.text(
        0.024, y_d + h_d / 2,
        "多维度工况特征富集度\n与响应模式关联检验",
        rotation=90, ha="center", va="center", fontsize=8.4, color="#222222", linespacing=1.18,
    )

    # D 右下角 colorbar (-log10(p) 富集显著性)
    cax_d = fig.add_axes([0.892, 0.022, 0.012, 0.044])
    cb_d = fig.colorbar(im_d, cax=cax_d)
    cb_d.set_ticks([0, 5, 10, 15])
    cb_d.ax.yaxis.set_ticks_position("left")
    cb_d.ax.tick_params(labelsize=6.6, length=2, pad=2)
    cb_d.outline.set_linewidth(0.55)
    fig.text(0.870, 0.044, "$-\\log_{10}(p)$\n富集显著性", fontsize=6.6, ha="right", va="center", color="#222222", linespacing=1.15)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)
