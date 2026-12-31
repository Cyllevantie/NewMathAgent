# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist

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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 11:
            pal = (pal * ((11 // len(pal)) + 1))[:11]
        c_sys_a = pal[0]
        c_sys_b = pal[1]
        c_conserved = pal[2]
        c_divergent = pal[0]
        c_bar_c = pal[3 % len(pal)]
        c_pos = pal[0]
        c_neg = pal[1]
        c_dir_cons = matplotlib.colors.to_hex(
            np.clip(0.35 * np.array(matplotlib.colors.to_rgb(c_conserved)) + 0.65, 0, 1)
        )
        c_dir_div = matplotlib.colors.to_hex(
            np.clip(0.35 * np.array(matplotlib.colors.to_rgb(c_divergent)) + 0.65, 0, 1)
        )
        cluster_colors = [pal[i % len(pal)] for i in range(13)]
        annot_colors = [
            matplotlib.colors.to_hex(
                np.clip(0.45 * np.array(matplotlib.colors.to_rgb(pal[i % len(pal)])) + 0.55, 0, 1)
            )
            for i in range(10)
        ]
    else:
        c_sys_a = "#E94D35"       # 系统A 珊瑚红
        c_sys_b = "#3EB2CE"       # 系统B 湖青蓝
        c_conserved = "#0B9B85"   # 一致 翠绿
        c_divergent = "#EA4E35"   # 分异 朱红
        c_bar_c = "#F6B3AC"       # 面板c 浅珊瑚粉
        c_pos = "#B2211D"         # 面板e 正向深红
        c_neg = "#4679AE"         # 面板e 负向钢蓝
        c_dir_cons = "#C2E6D1"    # 方向条 一致 浅薄荷
        c_dir_div = "#FAD5B5"     # 方向条 分异 浅杏橙
        cluster_colors = [
            "#F09494",  # 0: 簇1 (PT - salmon pink)
            "#4A78CC",  # 1: 簇2 (DCT - medium blue)
            "#FF6BB5",  # 2: 簇3 (TAL - bright pink)
            "#7B68EE",  # 3: 簇4 (CNT - slate purple)
            "#4B3F9E",  # 4: 簇5 (IC - deep indigo)
            "#C62828",  # 5: 簇6 (PC - crimson red)
            "#9A6340",  # 6: 簇7 (EC - warm brown)
            "#88A825",  # 7: 簇8 (FIB - olive green)
            "#D88A24",  # 8: 簇9c (T - amber orange)
            "#7E3B9E",  # 9: 簇9a (Myeloid - purple)
            "#4EA655",  # 10: 簇9b (B - leaf green)
            "#A83862",  # 11: 簇0 (POD - magenta-wine)
            "#9E486B",  # 12: 簇3b (DTL - plum)
        ]
        annot_colors = [
            "#DDD0E8",  # 浅丁香
            "#CDEAC8",  # 浅青绿
            "#F8D2E1",  # 浅樱粉
            "#FCF2BD",  # 浅鹅黄
            "#FCE1BB",  # 浅杏黄
            "#C9DCEE",  # 浅天蓝
            "#F7CECA",  # 浅粉橙
            "#D5E3EB",  # 浅灰蓝
            "#E6DFC5",  # 浅米褐
            "#D2E8E2",  # 浅雾青
        ]

    if cmap_env:
        heat_cmap = plt.get_cmap(cmap_env)
    elif has_pal:
        pal = get_palette("auto")
        heat_cmap = LinearSegmentedColormap.from_list(
            "custom_div", [pal[1], "#F5F5F5", pal[0]], N=256
        )
    else:
        heat_cmap = LinearSegmentedColormap.from_list(
            "nat_div",
            ["#2C73B1", "#5FA1CA", "#B7D6E8", "#F4F1EE", "#F2CEBE", "#E28B72", "#C94836"],
            N=256,
        )

    return {
        "sys_a": c_sys_a,
        "sys_b": c_sys_b,
        "conserved": c_conserved,
        "divergent": c_divergent,
        "bar_c": c_bar_c,
        "pos": c_pos,
        "neg": c_neg,
        "dir_cons": c_dir_cons,
        "dir_div": c_dir_div,
        "cluster_colors": cluster_colors,
        "annot_colors": annot_colors,
        "heat_cmap": heat_cmap,
    }


def _draw_sys_a_icon(ax, x0, y0, w, h, facecolor, edgecolor="#111111", lw=1.1):
    """抽象立式信标/节点柱图标（对应系统A，非生物几何符号）"""
    # 顶部信号节点圆环
    top = mpatches.Circle(
        (x0 + 0.50 * w, y0 + 0.82 * h),
        radius=0.17 * w * 1.1,
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=10,
    )
    ax.add_patch(top)
    # 立柱主体与双支脚底座
    body = mpatches.FancyBboxPatch(
        (x0 + 0.27 * w, y0 + 0.28 * h), 0.46 * w, 0.40 * h,
        boxstyle=f"round,pad=0.0,rounding_size={0.12 * w:.4f}",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=9,
    )
    ax.add_patch(body)
    base = mpatches.Polygon(
        [
            (x0 + 0.22 * w, y0 + 0.06 * h),
            (x0 + 0.78 * w, y0 + 0.06 * h),
            (x0 + 0.66 * w, y0 + 0.28 * h),
            (x0 + 0.34 * w, y0 + 0.28 * h),
        ],
        closed=True, facecolor=facecolor, edgecolor=edgecolor,
        linewidth=lw, joinstyle="round", zorder=8.8,
    )
    ax.add_patch(base)
    # 内部指示孔（仅彩色主图显示）
    if facecolor != "#141414":
        core = mpatches.Circle(
            (x0 + 0.50 * w, y0 + 0.49 * h),
            radius=0.075 * w,
            facecolor="#FFFFFF", edgecolor=edgecolor, linewidth=lw * 0.75, zorder=11,
        )
        ax.add_patch(core)


def _draw_sys_b_icon(ax, x0, y0, w, h, facecolor, edgecolor="#111111", lw=1.1):
    """抽象卧式流线传感舱/信号模块图标（对应系统B，非生物几何符号）"""
    # 右侧输出连接线
    tx = np.linspace(x0 + 0.72 * w, x0 + 0.96 * w, 24)
    t = np.linspace(0, 1, 24)
    ty = y0 + (0.45 + 0.14 * np.sin(t * 2.0 * np.pi)) * h
    ax.plot(tx, ty, color=edgecolor, linewidth=lw * 1.9, solid_capstyle="round", zorder=8)
    ax.plot(tx, ty, color=facecolor, linewidth=lw * 0.65, solid_capstyle="round", zorder=8.5)
    # 卧式圆角舱体
    hull = mpatches.FancyBboxPatch(
        (x0 + 0.08 * w, y0 + 0.20 * h), 0.66 * w, 0.52 * h,
        boxstyle=f"round,pad=0.0,rounding_size={0.08 * w:.4f}",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=9,
    )
    ax.add_patch(hull)
    # 底部双导轨滑轮
    for px in (0.24, 0.58):
        wheel = mpatches.Circle(
            (x0 + px * w, y0 + 0.16 * h),
            radius=0.065 * w,
            facecolor=facecolor, edgecolor=edgecolor, linewidth=lw * 0.9, zorder=10,
        )
        ax.add_patch(wheel)
    if facecolor != "#141414":
        win = mpatches.FancyBboxPatch(
            (x0 + 0.20 * w, y0 + 0.36 * h), 0.40 * w, 0.20 * h,
            boxstyle=f"round,pad=0.0,rounding_size={0.04 * w:.4f}",
            facecolor="#FFFFFF", edgecolor=edgecolor, linewidth=lw * 0.75, zorder=11,
        )
        ax.add_patch(win)


def _generate_umap_clusters(rng):
    """生成13个聚类的高密二维流形嵌入点，精确复刻原图空间几何分布。"""
    # (cx, cy, n_a, n_b, cov_a, cov_b, rot_deg, cid, label, lx, ly)
    specs = [
        # 簇1 (大型右下肾形簇: 系统B偏左上，系统A偏右下包裹)
        (0.69, 0.27, 450, 500, (0.040, 0.072), (0.040, 0.068), -22, 0, "簇1", 0.818, 0.415),
        # 簇2 (左下弯弧左上段)
        (0.175, 0.235, 115, 90, (0.022, 0.018), (0.020, 0.015), -28, 1, "簇2", 0.098, 0.302),
        # 簇3 (左侧中部饱满垂直水滴簇)
        (0.285, 0.620, 340, 180, (0.032, 0.048), (0.022, 0.036), -12, 2, "簇3", 0.398, 0.620),
        # 簇4 (左下弯弧中段)
        (0.255, 0.160, 110, 90, (0.025, 0.018), (0.022, 0.015), -30, 3, "簇4", 0.328, 0.232),
        # 簇5 (左下弯弧底左段)
        (0.220, 0.108, 90, 60, (0.020, 0.018), (0.018, 0.014), 10, 4, "簇5", 0.155, 0.035),
        # 簇6 (左下弯弧右下段)
        (0.358, 0.098, 135, 95, (0.022, 0.026), (0.018, 0.022), 18, 5, "簇6", 0.452, 0.098),
        # 簇7 (中右偏上紧凑簇)
        (0.875, 0.648, 100, 115, (0.019, 0.025), (0.022, 0.021), 15, 6, "簇7", 0.875, 0.728),
        # 簇8 (上左紧凑簇)
        (0.455, 0.862, 60, 48, (0.022, 0.016), (0.016, 0.014), 10, 7, "簇8", 0.448, 0.928),
        # 簇9c (上中偏右斜长簇)
        (0.645, 0.692, 195, 58, (0.022, 0.048), (0.012, 0.025), -24, 8, "簇9c", 0.745, 0.678),
        # 簇9a (顶部中央垂直细长簇)
        (0.598, 0.892, 90, 68, (0.014, 0.028), (0.012, 0.022), 8, 9, "簇9a", 0.688, 0.946),
        # 簇9b (中上偏左小簇)
        (0.530, 0.742, 44, 14, (0.008, 0.018), (0.006, 0.010), 12, 10, "簇9b", 0.455, 0.752),
        # 簇0 (最左微型孤点簇)
        (0.036, 0.520, 24, 12, (0.007, 0.007), (0.005, 0.005), 0, 11, "簇0", 0.040, 0.466),
        # 簇3b (簇3下方细小尾点)
        (0.355, 0.472, 24, 18, (0.008, 0.014), (0.006, 0.010), 20, 12, "簇3b", 0.432, 0.446),
    ]

    pts_a, cids_a = [], []
    pts_b, cids_b = [], []
    labels = []

    for cx, cy, na, nb, (sxa, sya), (sxb, syb), rot, cid, lbl, lx, ly in specs:
        th = np.deg2rad(rot)
        R = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])

        if cid == 0:
            # 簇1特殊弯月分瓣形态（完全复刻原图PT）
            t_b = rng.normal(0, 1, (nb, 2))
            t_b[:, 0] *= sxb
            t_b[:, 1] *= syb
            xy_b = (t_b @ R.T) + np.array([cx - 0.025, cy + 0.020])
            # 下方突出小叶
            sub_b = rng.normal([cx - 0.005, cy - 0.115], [0.022, 0.030], (nb // 4, 2))
            xy_b = np.vstack([xy_b, sub_b])

            # 系统A偏右下弧形包络
            ang = rng.uniform(-0.82 * np.pi, 0.46 * np.pi, na)
            rad = rng.normal(0.088, 0.017, na)
            xy_a = np.column_stack([
                cx + 0.010 + 0.72 * rad * np.cos(ang),
                cy - 0.030 + 1.28 * rad * np.sin(ang),
            ])
            # 右上小团
            sub_a = rng.normal([cx + 0.068, cy + 0.085], [0.018, 0.022], (na // 6, 2))
            sub_a2 = rng.normal([cx + 0.012, cy - 0.145], [0.020, 0.025], (na // 5, 2))
            xy_a = np.vstack([xy_a, sub_a, sub_a2])
        elif cid == 2:
            # 簇3: 红色外环包青蓝内芯
            t_a = rng.normal(0, 1, (na, 2))
            r_a = np.sqrt(t_a[:, 0] ** 2 + t_a[:, 1] ** 2) + 1e-6
            shell = rng.normal(1.05, 0.34, na)
            xy_a = np.column_stack([t_a[:, 0] / r_a * shell * sxa, t_a[:, 1] / r_a * shell * sya]) @ R.T + [cx, cy]
            t_b = rng.normal(0, 1, (nb, 2)) * np.array([sxb, syb])
            xy_b = t_b @ R.T + [cx + 0.008, cy + 0.002]
        elif cid == 1:
            # 簇2: 略微弧形
            u_a = rng.normal(0, 1, (na, 2)) * [sxa, sya]
            u_b = rng.normal(0, 1, (nb, 2)) * [sxb, syb]
            xy_a = u_a @ R.T + [cx - 0.005, cy - 0.005]
            xy_b = u_b @ R.T + [cx + 0.006, cy + 0.008]
        elif cid == 4:
            # 簇5: 微偏
            xy_a = rng.normal([cx - 0.006, cy - 0.005], [sxa, sya], (na, 2))
            xy_b = rng.normal([cx + 0.008, cy + 0.007], [sxb, syb], (nb, 2))
        elif cid == 6:
            # 簇7: 青蓝左上，红右下
            xy_a = rng.normal([cx + 0.011, cy - 0.010], [sxa, sya], (na, 2)) @ R.T
            xy_a = rng.normal(0, 1, (na, 2)) * [sxa, sya] @ R.T + [cx + 0.012, cy - 0.010]
            xy_b = rng.normal(0, 1, (nb, 2)) * [sxb, syb] @ R.T + [cx - 0.010, cy + 0.012]
        elif cid == 8:
            # 簇9c: 顶部微弯 + 下方细尾
            t_a = rng.normal(0, 1, (na, 2)) * [sxa, sya]
            t_a[:, 0] += 0.25 * (t_a[:, 1] ** 2) * 18
            xy_a = t_a @ R.T + [cx, cy]
            xy_b = rng.normal(0, 1, (nb, 2)) * [sxb, syb] @ R.T + [cx + 0.008, cy + 0.005]
        elif cid == 9:
            # 簇9a: 红偏右，青偏左
            xy_a = rng.normal(0, 1, (na, 2)) * [sxa, sya] @ R.T + [cx + 0.006, cy]
            xy_b = rng.normal(0, 1, (nb, 2)) * [sxb, syb] @ R.T + [cx - 0.008, cy + 0.008]
        else:
            xy_a = rng.normal(0, 1, (na, 2)) * [sxa, sya] @ R.T + [cx, cy]
            xy_b = rng.normal(0, 1, (nb, 2)) * [sxb, syb] @ R.T + [cx, cy]

        pts_a.append(xy_a)
        cids_a.append(np.full(len(xy_a), cid, dtype=int))
        pts_b.append(xy_b)
        cids_b.append(np.full(len(xy_b), cid, dtype=int))
        labels.append((lx, ly, lbl))

    # 少量真实离群散点增添自然感
    out_a = np.array([
        [0.43, 0.27], [0.58, 0.04], [0.82, 0.56], [0.10, 0.34], [0.33, 0.36],
    ])
    out_b = np.array([
        [0.57, 0.05], [0.51, 0.16], [0.40, 0.38], [0.62, 0.18],
    ])
    pts_a.append(out_a)
    cids_a.append(np.array([5, 0, 6, 1, 2]))
    pts_b.append(out_b)
    cids_b.append(np.array([0, 0, 2, 0]))

    return (
        np.vstack(pts_a), np.concatenate(cids_a),
        np.vstack(pts_b), np.concatenate(cids_b),
        labels,
    )


def _generate_heatmap_data(rng):
    """生成带真实层级聚类树与一致/分异条纹结构的高密双系统热图矩阵。"""
    # (n_rows, target_col_a, val_a, target_col_b, val_b, dir_is_div, annot_idx)
    blocks = [
        (52, 5, -1.78, 5, -1.08, False, 0),   # 簇6 蓝块 (顶)
        (56, 7, -1.88, 7, -1.58, False, 1),   # 簇8 蓝块
        (54, 6, -1.82, 6, -0.78, False, 2),   # 簇7 蓝块
        (46, 0, -1.72, 0, -1.58, False, 3),   # 簇1 蓝块
        (34, 8, -1.75, 8, -1.48, False, 4),   # 簇9 蓝块
        (11, 2,  1.68, 2,  1.15, True,  5),   # 簇3 红条 (分异/高)
        (10, 5,  1.72, 5,  1.35, True,  6),   # 簇6 红条
        (14, 0,  1.88, 0,  1.28, True,  2),   # 簇1 红条
        (54, 2, -1.70, 2, -1.32, False, 5),   # 簇3 蓝块
        (40, 8,  1.48, 8,  1.08, True,  3),   # 簇9 暖红块
        (58, 4, -1.88, 4, -1.58, False, 4),   # 簇5 蓝块
        (54, 1, -1.68, 1, -1.38, False, 5),   # 簇2 蓝块
        (20, 7,  1.38, 7,  0.88, True,  1),   # 簇8 浅暖条
        (14, 6,  1.28, 6,  0.88, True,  6),   # 簇7 浅暖条
    ]

    mat_a_list, mat_b_list, dir_list, ann_list = [], [], [], []
    for n, ca, va, cb, vb, is_div, aidx in blocks:
        # 温和暖色背景基线 + 随机细纹，复刻原图淡橘米底色
        ba = rng.normal(0.28, 0.24, (n, 9))
        bb = rng.normal(0.26, 0.30, (n, 9))
        # 加入行内轻微共变与块特征
        row_shift_a = rng.normal(0, 0.14, (n, 1))
        row_shift_b = rng.normal(0, 0.16, (n, 1))
        ba += row_shift_a
        bb += row_shift_b
        ba[:, ca] += va + rng.normal(0, 0.28, n)
        bb[:, cb] += vb + rng.normal(0, 0.36, n)
        # 在系统B加少量非目标列弱信号，增添真实跨系统差异
        if not is_div:
            bb[:, (ca + 1) % 9] += rng.normal(-0.08, 0.22, n)
        # 穿插极少量单行红色亮点
        if n > 25 and ca in (5, 7, 6):
            sp = rng.choice(n, size=1, replace=False)
            ba[sp, (ca + 2) % 9] += 1.25
            bb[sp, (ca + 2) % 9] += 0.95

        mat_a_list.append(ba)
        mat_b_list.append(bb)
        dir_list.append(np.full(n, 1 if is_div else 0, dtype=int))
        ann_list.append(np.full(n, aidx, dtype=int))

    mat_a = np.vstack(mat_a_list)
    mat_b = np.vstack(mat_b_list)
    dirs = np.concatenate(dir_list)
    anns = np.concatenate(ann_list)

    # 基于真实层级聚类（拼接A/B并加入轻微结构锚定）生成紧凑自然的树状图
    feat = np.hstack([mat_a, 0.5 * mat_b])
    Z = linkage(pdist(feat, metric="euclidean"), method="ward")
    ddata = dendrogram(Z, no_plot=True)
    order = np.array(ddata["leaves"])

    return mat_a[order], mat_b[order], dirs[order], anns[order], Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202604)
    col = _resolve_colors()

    # 原图 1825x1374 (AR = 1.3282)
    fig = plt.figure(figsize=(13.28, 10.0), facecolor="#FFFFFF")

    # 隐形对角锚点锁死纵横比（防止 bbox_inches="tight" 裁白导致 AR 漂移）
    fig.patches.extend([
        mpatches.Rectangle((0.0, 0.0), 0.001, 0.001, facecolor="#FEFEFE", edgecolor="none",
                           transform=fig.transFigure, zorder=0),
        mpatches.Rectangle((0.999, 0.999), 0.001, 0.001, facecolor="#FEFEFE", edgecolor="none",
                           transform=fig.transFigure, zorder=0),
    ])

    # ------------------------------------------------------------------
    # 面板 a：主 UMAP 双系统叠加散点 + 右侧两幅分系统簇群着色小图
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.008, 0.548, 0.312, 0.415])
    pts_a, cids_a, pts_b, cids_b, umap_labels = _generate_umap_clusters(rng)

    # 先打底系统A，再交叉绘制部分系统B使两域自然交织（与原图视觉层次一致）
    n_a, n_b = len(pts_a), len(pts_b)
    idx_a = rng.permutation(n_a)
    idx_b = rng.permutation(n_b)
    ax_a.scatter(pts_a[idx_a[:n_a // 2], 0], pts_a[idx_a[:n_a // 2], 1],
                 s=8.2, c=col["sys_a"], edgecolors="none", alpha=0.94, rasterized=False, zorder=2)
    ax_a.scatter(pts_b[idx_b[:n_b // 2], 0], pts_b[idx_b[:n_b // 2], 1],
                 s=8.2, c=col["sys_b"], edgecolors="none", alpha=0.94, rasterized=False, zorder=3)
    ax_a.scatter(pts_a[idx_a[n_a // 2:], 0], pts_a[idx_a[n_a // 2:], 1],
                 s=8.2, c=col["sys_a"], edgecolors="none", alpha=0.94, rasterized=False, zorder=4)
    ax_a.scatter(pts_b[idx_b[n_b // 2:], 0], pts_b[idx_b[n_b // 2:], 1],
                 s=8.2, c=col["sys_b"], edgecolors="none", alpha=0.94, rasterized=False, zorder=5)

    # 左上角双系统抽象几何图标（无边框纯图标，复刻原图构图重量与位置）
    _draw_sys_a_icon(ax_a, 0.042, 0.795, 0.105, 0.145, facecolor=col["sys_a"], edgecolor="#111111", lw=1.05)
    _draw_sys_b_icon(ax_a, 0.158, 0.798, 0.195, 0.120, facecolor=col["sys_b"], edgecolor="#111111", lw=1.05)

    # 簇标签（精准避让散点，无 medium 字重告警）
    for lx, ly, lbl in umap_labels:
        ax_a.text(lx, ly, lbl, fontsize=10.2, color="#111111",
                  ha="center", va="center", zorder=8)

    ax_a.set_xlim(-0.02, 1.00)
    ax_a.set_ylim(-0.02, 1.01)
    ax_a.axis("off")

    # 右侧两幅带细黑框的分系统着色小图（系统A在上，系统B在下）
    cc = np.array(col["cluster_colors"])
    ax_a_top = fig.add_axes([0.330, 0.764, 0.155, 0.198])
    ax_a_top.scatter(pts_a[:, 0], pts_a[:, 1], s=5.5, c=cc[cids_a], edgecolors="none", alpha=0.95)
    _draw_sys_a_icon(ax_a_top, 0.032, 0.742, 0.165, 0.215, facecolor="#141414", edgecolor="#141414", lw=0.4)
    ax_a_top.set_xlim(-0.06, 1.05)
    ax_a_top.set_ylim(-0.05, 1.05)
    ax_a_top.set_xticks([])
    ax_a_top.set_yticks([])
    for sp in ax_a_top.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    ax_a_bot = fig.add_axes([0.330, 0.548, 0.155, 0.198])
    ax_a_bot.scatter(pts_b[:, 0], pts_b[:, 1], s=5.5, c=cc[cids_b], edgecolors="none", alpha=0.95)
    _draw_sys_b_icon(ax_a_bot, 0.028, 0.755, 0.285, 0.185, facecolor="#141414", edgecolor="#141414", lw=0.4)
    ax_a_bot.set_xlim(-0.06, 1.05)
    ax_a_bot.set_ylim(-0.05, 1.05)
    ax_a_bot.set_xticks([])
    ax_a_bot.set_yticks([])
    for sp in ax_a_bot.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    # ------------------------------------------------------------------
    # 面板 b：左侧层级聚类树 + 方向条 + 簇类条 + 双系统高密热图 + 色条
    # ------------------------------------------------------------------
    mat_a, mat_b, dirs, anns, Z = _generate_heatmap_data(rng)
    y_bot, h_hm = 0.558, 0.402

    # 聚类树
    ax_dend = fig.add_axes([0.506, y_bot, 0.057, h_hm])
    dendrogram(
        Z, orientation="left", no_labels=True, ax=ax_dend,
        color_threshold=0, above_threshold_color="#111111",
    )
    for ln in ax_dend.collections:
        ln.set_linewidth(0.62)
    ax_dend.invert_yaxis()
    ax_dend.axis("off")

    # 方向条 (一致 / 分异)
    ax_dir = fig.add_axes([0.564, y_bot, 0.014, h_hm])
    dir_cmap = ListedColormap([col["dir_cons"], col["dir_div"]])
    ax_dir.imshow(dirs[:, None], aspect="auto", cmap=dir_cmap, interpolation="nearest", vmin=0, vmax=1)
    ax_dir.set_xticks([0])
    ax_dir.set_xticklabels(["方向"], rotation=90, fontsize=9.8, color="#111111")
    ax_dir.set_yticks([])
    ax_dir.tick_params(axis="x", length=0, pad=5)
    for sp in ax_dir.spines.values():
        sp.set_visible(False)

    # 簇类条 (特征归属模块配色)
    ax_ann = fig.add_axes([0.579, y_bot, 0.014, h_hm])
    ann_cmap = ListedColormap(col["annot_colors"])
    ax_ann.imshow(anns[:, None], aspect="auto", cmap=ann_cmap, interpolation="nearest",
                  vmin=0, vmax=len(col["annot_colors"]) - 1)
    ax_ann.set_xticks([0])
    ax_ann.set_xticklabels(["特征簇"], rotation=90, fontsize=9.8, color="#111111")
    ax_ann.set_yticks([])
    ax_ann.tick_params(axis="x", length=0, pad=5)
    for sp in ax_ann.spines.values():
        sp.set_visible(False)

    col_labels = [f"簇{i}" for i in range(1, 10)]

    # 热图 A (系统A)
    ax_hma = fig.add_axes([0.596, y_bot, 0.163, h_hm])
    im = ax_hma.imshow(mat_a, aspect="auto", cmap=col["heat_cmap"], vmin=-2.2, vmax=2.2, interpolation="nearest")
    ax_hma.set_title("系统A", fontsize=11.5, pad=6, color="#111111")
    ax_hma.set_xticks(range(9))
    ax_hma.set_xticklabels(col_labels, rotation=90, fontsize=9.5, color="#111111")
    ax_hma.set_yticks([])
    ax_hma.tick_params(axis="x", length=0, pad=4)
    for sp in ax_hma.spines.values():
        sp.set_visible(False)

    # 热图 B (系统B)
    ax_hmb = fig.add_axes([0.766, y_bot, 0.171, h_hm])
    ax_hmb.imshow(mat_b, aspect="auto", cmap=col["heat_cmap"], vmin=-2.2, vmax=2.2, interpolation="nearest")
    ax_hmb.set_title("系统B", fontsize=11.5, pad=6, color="#111111")
    ax_hmb.set_xticks(range(9))
    ax_hmb.set_xticklabels(col_labels, rotation=90, fontsize=9.5, color="#111111")
    ax_hmb.set_yticks([])
    ax_hmb.tick_params(axis="x", length=0, pad=4)
    for sp in ax_hmb.spines.values():
        sp.set_visible(False)

    # 色条（置于右侧上半段，复刻原图精简比例）
    ax_cb = fig.add_axes([0.943, 0.802, 0.011, 0.158])
    cb = fig.colorbar(im, cax=ax_cb)
    cb.outline.set_visible(False)
    cb.set_ticks([-2, 0, 2])
    cb.set_ticklabels(["-2", "0", "2"])
    cb.ax.tick_params(labelsize=9.5, length=2.5, width=0.7, pad=3, color="#222222")
    cb.set_label("标准化响应值", rotation=270, labelpad=13, fontsize=10.2, color="#111111")

    # ------------------------------------------------------------------
    # 面板 c：柱状图（可映射系统A特征占比）
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.056, 0.118, 0.200, 0.270])
    c_cats = ["近端/中段", "远端/汇聚", "基质层", "传输层", "调节层"]
    c_vals = [38.3, 53.2, 54.7, 51.5, 48.6]
    xc = np.arange(len(c_cats))
    bars_c = ax_c.bar(xc, c_vals, width=0.72, color=col["bar_c"], edgecolor="#222222", linewidth=0.85, zorder=3)
    for b, v in zip(bars_c, c_vals):
        ax_c.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%",
                  ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#111111")
    ax_c.set_xticks(xc)
    ax_c.set_xticklabels(c_cats, rotation=40, ha="right", fontsize=9.5, color="#111111")
    ax_c.set_ylim(0, 69)
    ax_c.set_yticks([0, 20, 40, 60])
    ax_c.set_yticklabels(["0", "20", "40", "60"], fontsize=9.5, color="#111111")
    ax_c.set_ylabel("可映射系统A特征 (%)", fontsize=10.8, labelpad=6, color="#111111")
    ax_c.set_xlabel("簇群大类", fontsize=10.8, labelpad=7, color="#111111")
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.tick_params(axis="both", length=3.5, width=0.8, color="#222222")

    # ------------------------------------------------------------------
    # 面板 d：100% 堆叠柱状图（一致 vs 分异 比例）
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.348, 0.118, 0.184, 0.270])
    cons_pct = np.array([29.0, 22.5, 21.5, 17.5, 23.5, 20.5, 39.0, 38.0, 34.5])
    div_pct = 100.0 - cons_pct
    xd = np.arange(len(col_labels))
    ax_d.bar(xd, cons_pct, width=0.72, color=col["conserved"], edgecolor="#111111", linewidth=0.75, label="一致", zorder=3)
    ax_d.bar(xd, div_pct, bottom=cons_pct, width=0.72, color=col["divergent"], edgecolor="#111111", linewidth=0.75, label="分异", zorder=3)
    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(col_labels, rotation=45, ha="right", fontsize=9.5, color="#111111")
    ax_d.set_ylim(0, 102)
    ax_d.set_yticks([0, 25, 50, 75, 100])
    ax_d.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9.5, color="#111111")
    ax_d.set_ylabel("差异特征占比", fontsize=10.8, labelpad=6, color="#111111")
    ax_d.set_xlabel("系统A 簇群类型", fontsize=10.8, labelpad=7, color="#111111")
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)
    ax_d.tick_params(axis="both", length=3.5, width=0.8, color="#222222")

    # 倒序图例：分异在上，一致在下
    handles_d, labels_d = ax_d.get_legend_handles_labels()
    leg_d = ax_d.legend(
        handles_d[::-1], labels_d[::-1],
        title="特征类型", loc="center left", bbox_to_anchor=(1.03, 0.56),
        frameon=False, handlelength=1.05, handleheight=1.05, fontsize=9.8,
        title_fontsize=10.2, labelspacing=0.65,
    )
    leg_d._legend_box.align = "left"

    # ------------------------------------------------------------------
    # 面板 e：水平双向柱状图（分异 / 一致 倍数变化）
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.758, 0.118, 0.180, 0.285])
    e_labels = [
        "域间空白", "静默区段", "增幅节点", "间隔区段",
        "主体区段", "持续传导", "活跃起始", "首段核心", "强抑制区",
    ]
    e_vals = np.array([-0.46, -0.11, -0.055, 0.045, 0.12, 0.14, 0.47, 0.64, 0.67])
    e_colors = [col["pos"] if v >= 0 else col["neg"] for v in e_vals]
    ye = np.arange(len(e_labels))

    ax_e.barh(ye, e_vals, height=0.82, color=e_colors, edgecolor="none", zorder=3)
    ax_e.set_yticks(ye)
    ax_e.set_yticklabels(e_labels, fontsize=9.8, color="#111111")
    ax_e.set_xlim(-0.52, 0.72)
    ax_e.set_ylim(-0.68, 8.68)
    ax_e.set_xticks([-0.50, -0.25, 0.0, 0.25, 0.50])
    ax_e.set_xticklabels(["-0.50", "-0.25", "0", "0.25", "0.50"], fontsize=9.5, color="#111111")
    ax_e.set_xlabel("倍数变化", fontsize=10.8, labelpad=7, color="#111111")
    ax_e.tick_params(axis="both", length=3.5, width=0.8, color="#222222")
    for sp in ax_e.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    # 顶框外双侧标注：分异 / 一致
    ax_e.text(-0.27, 8.95, "分异", ha="center", va="bottom", fontsize=11.0, color="#111111")
    ax_e.text(0.49, 8.95, "一致", ha="center", va="bottom", fontsize=11.0, color="#111111")

    # ------------------------------------------------------------------
    # 全局子图序号 a, b, c, d, e
    # ------------------------------------------------------------------
    fig.text(0.008, 0.972, "a", fontsize=16.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.506, 0.972, "b", fontsize=16.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.008, 0.442, "c", fontsize=16.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.308, 0.442, "d", fontsize=16.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.642, 0.442, "e", fontsize=16.5, fontweight="bold", ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
