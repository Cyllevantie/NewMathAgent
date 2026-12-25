# -*- coding: utf-8 -*-
"""d00012: 高维特征降维嵌入簇群与跨簇耦合关系网络图（1:1 复刻 Nat Methods UMAP 互作网络图）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, Rectangle
import matplotlib.patheffects as pe

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# ── 全局出版级中文排版设置 ──────────────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认 100% 忠实原图精确取色，环境变量触发实时换色。"""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        return {
            "c1": pal[0],
            "c2": pal[1],
            "c3": pal[2],
            "c4": pal[3],
            "c5": pal[4],
            "c6": pal[5],
            "c7": pal[6],
            "c8": pal[7],
            "edge": "#BCBEC2",
            "outlier": [pal[0], pal[2], pal[4]],
        }
    return {
        "c1": "#F78928",   # 亮橙（主簇 C1）
        "c2": "#8C6358",   # 暖棕（过渡簇 C2）
        "c3": "#A7B356",   # 橄榄黄绿（核心簇 C3）
        "c4": "#AA54EB",   # 紫罗兰（簇 C4）
        "c5": "#D64950",   # 珊瑚红（簇 C5）
        "c6": "#A3BCD6",   # 雾蓝（簇 C6）
        "c7": "#7DC680",   # 草绿（卫星簇 C7）
        "c8": "#EA82BC",   # 粉红（卫星簇 C8）
        "edge": "#C8C8C4", # 纤细浅灰连线网
        "outlier": ["#1F77B4", "#F4A455", "#C0392B"],
    }


def _gen_c1_manifold(rng: np.random.Generator) -> np.ndarray:
    """生成原图极具辨识度的镰刀/问号形主簇 C1 点云（左翼疏朗有呼吸感，右腰与尖尾实心饱满）。"""
    # 左上翼弧线 (0.35, 0.78) -> (0.55, 0.79)
    n_wing = 460
    t = rng.beta(1.4, 1.3, size=n_wing)
    wx = 0.355 + 0.195 * t
    wy = 0.765 + 0.032 * np.sin(np.pi * t) - 0.020 * ((1.0 - t) ** 1.4)
    pts_wing = np.column_stack([
        wx + rng.normal(0.0, 0.019, size=n_wing),
        wy + rng.normal(0.0, 0.030, size=n_wing),
    ])

    # 左下疏朗弯带 (0.40..0.54, 0.67..0.75)
    n_sparse = 150
    s_x = rng.uniform(0.41, 0.56, size=n_sparse)
    s_y = 0.71 + 0.03 * np.sin(10.0 * s_x) + rng.normal(0.0, 0.024, size=n_sparse)
    pts_sparse = np.column_stack([s_x, s_y])

    # 右上核心密集团块
    n_head = 760
    pts_head = np.column_stack([
        rng.normal(0.578, 0.028, size=n_head),
        rng.normal(0.735, 0.044, size=n_head),
    ])

    # 右腰与下垂尖尾（紧密饱满连成实心橙色流形）
    n_tail = 880
    v = rng.beta(1.3, 1.15, size=n_tail)
    tx = 0.602 + 0.012 * np.sin(np.pi * v) + rng.normal(0.0, 0.018 * (0.55 + 0.65 * v), size=n_tail)
    ty = 0.488 + 0.195 * v + rng.normal(0.0, 0.012, size=n_tail)
    pts_tail = np.column_stack([tx, ty])

    # 右侧小凸耳（还原原图标志性轮廓）
    n_ear = 160
    pts_ear = np.column_stack([
        rng.normal(0.642, 0.016, size=n_ear),
        rng.normal(0.565, 0.016, size=n_ear),
    ])

    pts = np.vstack([pts_wing, pts_sparse, pts_head, pts_tail, pts_ear])
    pts[:, 0] = np.clip(pts[:, 0], 0.33, 0.688)
    pts[:, 1] = np.clip(pts[:, 1], 0.472, 0.835)
    return pts


def _gen_c2_c3_manifold(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """生成斜椭圆豆荚形过渡簇 C2（暖棕，右上）与核心簇 C3（橄榄黄绿，左下）。"""
    n_total = 1120
    s = rng.beta(1.45, 1.35, size=n_total)  # 0=左下(C3), 1=右上(C2)
    base_x = 0.460 + 0.128 * s
    base_y = 0.312 + 0.168 * s
    width = 0.025 * (0.55 + 0.72 * np.sin(np.pi * s))
    perp_x = -0.78 * rng.normal(0.0, width)
    perp_y = 0.62 * rng.normal(0.0, width)
    pts = np.column_stack([base_x + perp_x, base_y + perp_y])

    p_c2 = 1.0 / (1.0 + np.exp(-10.5 * (s - 0.43)))
    is_c2 = rng.uniform(0.0, 1.0, size=n_total) < p_c2
    pts_c2 = pts[is_c2]
    pts_c3 = pts[~is_c2]

    # 右侧极少量离散暖棕点
    sp_c2 = np.column_stack([
        rng.normal(0.566, 0.016, size=18),
        rng.normal(0.326, 0.024, size=18),
    ])
    pts_c2 = np.vstack([pts_c2, sp_c2])
    return pts_c2, pts_c3


def _gen_c4_manifold(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """生成下方紫罗兰簇 C4（修长葫芦梨形，顶部混杂少量暖棕过渡点）。"""
    n_bot = 440
    pts_bot = np.column_stack([
        rng.normal(0.470, 0.014, size=n_bot),
        rng.normal(0.145, 0.020, size=n_bot),
    ])
    n_top = 240
    pts_top = np.column_stack([
        rng.normal(0.478, 0.010, size=n_top),
        rng.normal(0.205, 0.022, size=n_top),
    ])
    pts_c4 = np.vstack([pts_bot, pts_top])
    pts_mix = np.column_stack([
        rng.normal(0.480, 0.008, size=22),
        rng.normal(0.228, 0.011, size=22),
    ])
    return pts_c4, pts_mix


def _draw_outlined_cluster(ax, pts, color, size_inner=18.5, outline_pad=10.5, zbase=3.0):
    """顶刊双层外描边画法：底层黑轮廓融合相邻点，上层纯色无黑噪点，复现 Nat Methods 实心流形质感。"""
    ax.scatter(
        pts[:, 0], pts[:, 1],
        s=size_inner + outline_pad, color="#1F1F1F", edgecolors="none",
        zorder=zbase,
    )
    ax.scatter(
        pts[:, 0], pts[:, 1],
        s=size_inner, color=color, edgecolors="none",
        zorder=zbase + 0.15,
    )


def _build_intercluster_edges(rng, c1, c2, c3, c4, c5, c6, c7, c8):
    """构建纤细轻柔的跨簇浅灰连线网（主干清晰、左侧轻若薄纱）。"""
    main_segs, faint_segs = [], []

    def _connect(a, b, k, target):
        ia = rng.integers(0, len(a), size=k)
        ib = rng.integers(0, len(b), size=k)
        for p, q in zip(a[ia], b[ib]):
            target.append([(p[0], p[1]), (q[0], q[1])])

    # 核心主干束：C1 <-> C2 / C3 & C2/C3 <-> C4（紫簇上方标志性紧凑灰桥）
    _connect(c1, c2, 110, main_segs)
    _connect(c1, c3, 105, main_segs)
    _connect(c3, c4, 165, main_segs)
    _connect(c2, c4, 110, main_segs)

    # 左侧优雅长程薄纱连线与弱耦合束
    _connect(c1, c7, 12, faint_segs)
    _connect(c1, c8, 18, faint_segs)
    _connect(c3, c7, 8, faint_segs)
    _connect(c3, c8, 10, faint_segs)
    _connect(c3, c5, 16, faint_segs)
    _connect(c4, c5, 20, faint_segs)
    _connect(c3, c6, 22, faint_segs)
    _connect(c1, c6, 10, faint_segs)
    return main_segs, faint_segs


def _draw_zoom_inset(ax, rng, colors):
    """绘制左下角虚线放大框：高密银灰茧状耦合网居中 + 橄榄黄绿节点环绕边缘。"""
    bx, by, bw, bh = 0.115, 0.132, 0.172, 0.205
    rect = Rectangle(
        (bx, by), bw, bh,
        facecolor="#FFFFFF", edgecolor="#C7C7C3",
        linestyle=(0, (4.0, 3.0)), linewidth=1.15, zorder=2,
    )
    ax.add_patch(rect)

    ax.text(
        bx + bw * 0.5, by + bh + 0.018, "核心簇 C3",
        fontsize=10.8, ha="center", va="bottom", color="#1A1A1A", zorder=6,
    )

    n_pts = 460
    u = rng.beta(1.5, 1.5, size=n_pts)
    cx = bx + bw * (0.14 + 0.72 * u)
    cy = by + bh * (0.38 + 0.36 * u)
    angle = np.deg2rad(28.0)
    r_perp = rng.normal(0.0, 0.018 * (0.65 + 0.65 * np.sin(np.pi * u)))
    px = np.clip(cx - np.sin(angle) * r_perp, bx + 0.008, bx + bw - 0.008)
    py = np.clip(py_raw := cy + np.cos(angle) * r_perp, by + 0.012, by + bh - 0.012)
    pts = np.column_stack([px, py])

    # 识别外圈散点与内核散点（让灰网覆盖内核，绿点点缀外缘，完美复现原图茧状质感！）
    d_center = np.hypot((px - (bx + bw * 0.48)) / 0.062, (py - (by + bh * 0.56)) / 0.044)
    is_outer = d_center > 0.72

    # 内部高密银灰网
    k_edges = 1350
    ia = rng.integers(0, n_pts, size=k_edges)
    ib = rng.integers(0, n_pts, size=k_edges)
    zoom_segs = []
    for i, j in zip(ia, ib):
        d = np.hypot(pts[i, 0] - pts[j, 0], pts[i, 1] - pts[j, 1])
        if 0.010 < d < 0.112:
            zoom_segs.append([(pts[i, 0], pts[i, 1]), (pts[j, 0], pts[j, 1])])

    # 底层绿点
    ax.scatter(pts[~is_outer, 0], pts[~is_outer, 1], s=5.0, color=colors["c3"], edgecolors="none", alpha=0.82, zorder=3.2)
    # 丝绒银灰密网盖住内核
    ax.add_collection(
        LineCollection(zoom_segs, colors="#C2C3C0", linewidths=0.38, alpha=0.52, zorder=3.8)
    )
    # 外缘清晰橄榄黄绿节点
    ax.scatter(pts[is_outer, 0], pts[is_outer, 1], s=6.2, color=colors["c3"], edgecolors="none", alpha=0.95, zorder=4.4)
    # 框内底部极少量孤立微点
    sp_x = rng.uniform(bx + 0.048, bx + 0.132, size=8)
    sp_y = rng.uniform(by + 0.018, by + 0.065, size=8)
    ax.scatter(sp_x, sp_y, s=5.2, color=colors["c3"], edgecolors="none", alpha=0.90, zorder=4.4)


def _draw_umap_axes_arrows(ax):
    """左下角绘制精致的 UMAP1 / UMAP2 正交指示箭头。"""
    ox, oy = 0.072, 0.095
    L_x, L_y = 0.088, 0.112
    ax.add_patch(FancyArrowPatch(
        (ox, oy), (ox + L_x, oy),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#7C7D80", lw=1.0, zorder=5,
    ))
    ax.add_patch(FancyArrowPatch(
        (ox, oy), (ox, oy + L_y),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#7C7D80", lw=1.0, zorder=5,
    ))
    ax.text(ox + L_x * 0.50, oy - 0.016, "UMAP1", fontsize=9.8, ha="center", va="top", color="#7C7D80")
    ax.text(ox - 0.016, oy + L_y * 0.50, "UMAP2", fontsize=9.8, ha="right", va="center", rotation=90, color="#7C7D80")


def main():
    colors = _resolve_colors()
    rng = np.random.default_rng(202512)

    # 原图 1023 x 761 -> aspect = 1.344
    fig = plt.figure(figsize=(8.06, 6.00), facecolor="#FFFFFF")
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # ── 1. 合成全部 8 个特征流形簇群 ─────────────────────────────────────────
    c1 = _gen_c1_manifold(rng)
    c2, c3 = _gen_c2_c3_manifold(rng)
    c4, c4_mix = _gen_c4_manifold(rng)

    c5 = np.vstack([
        np.column_stack([rng.normal(0.398, 0.0075, size=18), rng.normal(0.146, 0.011, size=18)]),
        np.column_stack([rng.normal(0.428, 0.0038, size=7), rng.normal(0.175, 0.012, size=7)]),
    ])
    c6 = np.vstack([
        np.column_stack([rng.normal(0.352, 0.0055, size=8), rng.normal(0.252, 0.0055, size=8)]),
        np.column_stack([rng.normal(0.388, 0.0045, size=6), rng.normal(0.262, 0.0048, size=6)]),
    ])
    c7 = np.array([
        [0.132, 0.482], [0.139, 0.478], [0.141, 0.489],
        [0.137, 0.469], [0.170, 0.506],
    ])
    c8 = np.array([
        [0.200, 0.470], [0.207, 0.462], [0.214, 0.456],
        [0.210, 0.478], [0.218, 0.468],
    ])

    # ── 2. 绘制纤细轻柔的跨簇浅灰连线网（主干清晰、左侧轻盈薄纱）──────────────
    main_segs, faint_segs = _build_intercluster_edges(rng, c1, c2, c3, c4, c5, c6, c7, c8)
    ax.add_collection(
        LineCollection(faint_segs, colors=colors["edge"], linewidths=0.30, alpha=0.22, zorder=1.0)
    )
    ax.add_collection(
        LineCollection(main_segs, colors=colors["edge"], linewidths=0.34, alpha=0.28, zorder=1.2)
    )

    # ── 3. 绘制双层外描边纯色实心特征流形（复现 Nat Methods 标志质感）──────────
    _draw_outlined_cluster(ax, c1, colors["c1"], size_inner=19.5, outline_pad=11.0, zbase=3.0)
    c1_mix = np.column_stack([
        rng.normal(0.584, 0.014, size=24),
        rng.normal(0.495, 0.013, size=24),
    ])
    _draw_outlined_cluster(ax, c1_mix, colors["c2"], size_inner=15.0, outline_pad=8.5, zbase=3.4)

    _draw_outlined_cluster(ax, c3, colors["c3"], size_inner=17.5, outline_pad=9.5, zbase=3.8)
    _draw_outlined_cluster(ax, c2, colors["c2"], size_inner=17.5, outline_pad=9.5, zbase=4.2)
    _draw_outlined_cluster(ax, c4, colors["c4"], size_inner=17.5, outline_pad=9.5, zbase=4.6)
    _draw_outlined_cluster(ax, c4_mix, colors["c2"], size_inner=14.0, outline_pad=8.0, zbase=4.9)
    _draw_outlined_cluster(ax, c5, colors["c5"], size_inner=18.5, outline_pad=10.0, zbase=5.2)
    _draw_outlined_cluster(ax, c6, colors["c6"], size_inner=18.5, outline_pad=10.0, zbase=5.2)

    _draw_outlined_cluster(ax, c7[:4], colors["c7"], size_inner=20.0, outline_pad=11.0, zbase=5.2)
    _draw_outlined_cluster(ax, c7[4:], colors["c8"], size_inner=20.0, outline_pad=11.0, zbase=5.2)
    _draw_outlined_cluster(ax, c8[:3], colors["c8"], size_inner=20.0, outline_pad=11.0, zbase=5.2)
    _draw_outlined_cluster(ax, c8[3:], "#4DB396", size_inner=20.0, outline_pad=11.0, zbase=5.2)

    # ── 4. 簇群标签（清爽白光晕，零压线）────────────────────────────────────
    halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.88)]

    ax.text(0.515, 0.735, "主簇 C1", fontsize=11.5, ha="center", va="center",
            color="#111111", path_effects=halo, zorder=8)
    ax.text(0.548, 0.402, "过渡簇 C2", fontsize=10.5, ha="center", va="center",
            color="#111111", path_effects=halo, zorder=8)
    ax.text(0.478, 0.335, "核心簇 C3", fontsize=10.2, ha="center", va="center",
            color="#111111", path_effects=halo, zorder=8)
    ax.text(0.516, 0.145, "簇 C4", fontsize=10.8, ha="left", va="center", color="#111111", zorder=8)
    ax.text(0.378, 0.145, "簇 C5", fontsize=10.8, ha="right", va="center", color="#111111", zorder=8)
    ax.text(0.368, 0.222, "簇 C6", fontsize=10.8, ha="center", va="top", color="#111111", zorder=8)
    ax.text(0.150, 0.476, "C7", fontsize=10.5, ha="left", va="center", color="#111111", zorder=8)
    ax.text(0.214, 0.440, "C8", fontsize=10.5, ha="center", va="top", color="#111111", zorder=8)

    # ── 5. 左下角虚线放大框（核心簇 C3 局部耦合网）──────────────────────────
    _draw_zoom_inset(ax, rng, colors)

    # ── 6. 右侧竖直虚线分隔与极少数远端离群微点 ──────────────────────────────
    ax.plot([0.785, 0.785], [0.145, 0.768], linestyle=(0, (4.5, 3.8)), color="#8C8D90", lw=1.05, zorder=2)

    out_pts_b = np.array([[0.868, 0.485], [0.875, 0.477], [0.905, 0.495], [0.946, 0.464], [0.950, 0.450], [0.942, 0.452]])
    out_pts_o = np.array([[0.880, 0.482]])
    out_pts_r = np.array([[0.943, 0.455]])
    ax.scatter(out_pts_b[:, 0], out_pts_b[:, 1], s=10.0, marker="s", color=colors["outlier"][0], edgecolors="none", zorder=5)
    ax.scatter(out_pts_o[:, 0], out_pts_o[:, 1], s=10.0, marker="s", color=colors["outlier"][1], edgecolors="none", zorder=5)
    ax.scatter(out_pts_r[:, 0], out_pts_r[:, 1], s=10.0, marker="s", color=colors["outlier"][2], edgecolors="none", zorder=5)

    # ── 7. 顶部总标题、子图徽章与左下角 UMAP 指示箭头 ────────────────────────
    ax.text(0.455, 0.902, "簇群类别（$n = 6,412$）", fontsize=13.5, ha="center", va="center", color="#111111", zorder=8)
    ax.text(0.042, 0.922, "b", fontsize=19.5, fontweight="bold", ha="left", va="center", color="#000000", zorder=8)
    _draw_umap_axes_arrows(ax)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00012.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
