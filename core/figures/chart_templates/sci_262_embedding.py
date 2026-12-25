# -*- coding: utf-8 -*-
"""高密多阶段 UMAP 聚类图 (Nat Cell Biol 风格 1:1 纯代码复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

STAGE_LABELS = [
    "T3.5", "T4.5", "T4.75", "T5.0",
    "T5.25", "T5.5", "T6.5", "T6.75",
    "T7.0", "T7.25", "T7.5", "T7.75",
    "T8.0", "T8.25", "T8.5", "T8.75",
]

# 原图 16 阶段精确渐变色板（深红 -> 红 -> 橙 -> 暖黄 -> 浅绿 -> 青绿 -> 天蓝 -> 深钴蓝）
ORIGINAL_COLORS = [
    "#8E000A",  # T3.5
    "#C80D2B",  # T4.5
    "#E71D26",  # T4.75
    "#F05128",  # T5.0
    "#F5762C",  # T5.25
    "#FA9D45",  # T5.5
    "#FCD772",  # T6.5
    "#FBE393",  # T6.75
    "#BCE0BA",  # T7.0
    "#7CC8B9",  # T7.25
    "#35ACBF",  # T7.5
    "#3395CA",  # T7.75
    "#5396CE",  # T8.0
    "#3A78BF",  # T8.25
    "#2866B0",  # T8.5
    "#1C559F",  # T8.75
]


def _resolve_stage_colors():
    """默认严格使用原图配色；检测到主题换色环境变量时平滑切换 16 阶色板。"""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, len(STAGE_LABELS))]
    if pal_name or custom_cols:
        base = list(get_palette("auto"))
        if len(base) < 2:
            base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        cmap = LinearSegmentedColormap.from_list("nma_stage", base, N=256)
        return [to_hex(cmap(v)) for v in np.linspace(0.02, 0.98, len(STAGE_LABELS))]
    return list(ORIGINAL_COLORS)


def _sample_blob(rng, n, cx, cy, sx, sy, angle=0.0, clip_box=None):
    """采样旋转二维高斯团簇。"""
    pts = rng.normal(0.0, 1.0, size=(n, 2))
    x = pts[:, 0] * sx
    y = pts[:, 1] * sy
    if angle != 0.0:
        ca, sa = np.cos(angle), np.sin(angle)
        xr = ca * x - sa * y
        yr = sa * x + ca * y
        x, y = xr, yr
    x += cx
    y += cy
    if clip_box is not None:
        xmin, xmax, ymin, ymax = clip_box
        mask = (x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax)
        x, y = x[mask], y[mask]
    return x, y


def _sample_poly_fill(rng, verts, n, jitter=0.008, hole_fn=None):
    """在任意多边形内做均匀随机填充并可选地镂空/稀疏化特定区域。"""
    verts = np.asarray(verts, dtype=float)
    xmin, ymin = verts.min(axis=0)
    xmax, ymax = verts.max(axis=0)
    out_x, out_y = [], []
    need = n
    nv = len(verts)
    vx, vy = verts[:, 0], verts[:, 1]
    while need > 0:
        batch = max(need * 3, 2000)
        px = rng.uniform(xmin, xmax, batch)
        py = rng.uniform(ymin, ymax, batch)
        inside = np.zeros(batch, dtype=bool)
        j = nv - 1
        for i in range(nv):
            cond = ((vy[i] > py) != (vy[j] > py)) & (
                px < (vx[j] - vx[i]) * (py - vy[i]) / ((vy[j] - vy[i]) + 1e-12) + vx[i]
            )
            inside ^= cond
            j = i
        px, py = px[inside], py[inside]
        if hole_fn is not None and len(px) > 0:
            keep_prob = hole_fn(px, py)
            keep_mask = rng.random(len(px)) < keep_prob
            px, py = px[keep_mask], py[keep_mask]
        if len(px) == 0:
            break
        take = min(need, len(px))
        out_x.append(px[:take] + rng.normal(0.0, jitter, take))
        out_y.append(py[:take] + rng.normal(0.0, jitter, take))
        need -= take
    return np.concatenate(out_x), np.concatenate(out_y)


def _generate_cloud(seed=20250412):
    """生成 1:1 复刻高密多阶段 UMAP 拓扑流形与稀疏过渡桥。"""
    rng = np.random.default_rng(seed)
    xs_all, ys_all, cs_all = [], [], []

    def add(x, y, stage_idx):
        xs_all.append(np.asarray(x, dtype=float))
        ys_all.append(np.asarray(y, dtype=float))
        cs_all.append(np.full(len(x), stage_idx, dtype=int))

    # ── 0: T3.5 源起簇 (左上孤立紧实小方块簇) ──
    poly_t35 = [
        (0.044, 0.652), (0.086, 0.655), (0.092, 0.640),
        (0.088, 0.608), (0.068, 0.603), (0.048, 0.614), (0.043, 0.634),
    ]
    x, y = _sample_poly_fill(rng, poly_t35, 950, jitter=0.0014)
    add(x, y, 0)
    x, y = _sample_blob(rng, 220, 0.067, 0.630, 0.011, 0.010)
    add(x, y, 0)
    x, y = _sample_blob(rng, 25, 0.066, 0.660, 0.016, 0.004)
    add(x, y, 0)

    # ── 1: T4.5 基准态 (左中斜向小簇 + 右侧极细弧状虚线散点) ──
    x, y = _sample_blob(rng, 280, 0.128, 0.398, 0.013, 0.0042, angle=0.58)
    add(x, y, 1)
    x, y = _sample_blob(rng, 55, 0.148, 0.422, 0.0020, 0.010, angle=-0.12)
    add(x, y, 1)
    # 右侧细弱点链 (x: 0.28 -> 0.37)
    t_arc = rng.uniform(0.0, 1.0, 48)
    ax = 0.286 + 0.084 * t_arc + rng.normal(0.0, 0.0022, 48)
    ay = 0.434 - 0.040 * (t_arc ** 0.85) + rng.normal(0.0, 0.0026, 48)
    add(ax, ay, 1)
    # 极淡黄细线 (原图 E4.5 右侧 y≈0.39)
    t_ys = rng.uniform(0.0, 1.0, 28)
    add(0.205 + 0.030 * t_ys + rng.normal(0.0, 0.0012, 28),
        0.415 - 0.048 * t_ys + rng.normal(0.0, 0.0012, 28), 6)

    # ── 2: T4.75 就绪态 (左下角紧实新月船形) ──
    poly_t475 = [
        (0.228, 0.204), (0.260, 0.184), (0.296, 0.193), (0.336, 0.192),
        (0.352, 0.181), (0.328, 0.165), (0.275, 0.164), (0.238, 0.178),
    ]
    x, y = _sample_poly_fill(rng, poly_t475, 1100, jitter=0.0016)
    add(x, y, 2)
    x, y = _sample_blob(rng, 95, 0.284, 0.226, 0.0048, 0.009, angle=0.35)
    add(x, y, 2)
    x, y = _sample_blob(rng, 60, 0.242, 0.200, 0.010, 0.0028, angle=-0.2)
    add(x, y, 2)
    # 少量散入主干下沿的红点
    x, y = _sample_blob(rng, 160, 0.405, 0.172, 0.032, 0.009)
    add(x, y, 2)

    # ── 3–5: T5.0–T5.5 成型过渡态 (左中圆顶垂直橙色主瓣) ──
    poly_t5 = [
        (0.382, 0.448), (0.408, 0.474), (0.436, 0.464), (0.448, 0.422),
        (0.456, 0.365), (0.478, 0.312), (0.486, 0.245), (0.472, 0.178),
        (0.432, 0.158), (0.386, 0.164), (0.362, 0.188), (0.386, 0.245),
        (0.398, 0.312), (0.384, 0.385),
    ]
    def _orange_hole(px, py):
        p = np.ones_like(px)
        p = np.where((px > 0.445) & (py > 0.27), 0.42, p)
        return p

    x5, y5 = _sample_poly_fill(rng, poly_t5, 7600, jitter=0.0020, hole_fn=_orange_hole)
    score_o = (y5 - 0.165) / 0.29 - 0.42 * (x5 - 0.395) + rng.normal(0.0, 0.095, len(x5))
    add(x5[score_o < 0.22], y5[score_o < 0.22], 3)
    add(x5[(score_o >= 0.22) & (score_o < 0.45)], y5[(score_o >= 0.22) & (score_o < 0.45)], 4)
    add(x5[score_o >= 0.45], y5[score_o >= 0.45], 5)
    # 橙瓣左下小舌尖与底部浓橙红区
    x, y = _sample_blob(rng, 220, 0.332, 0.214, 0.022, 0.006, angle=-0.10)
    add(x, y, 5)
    x, y = _sample_blob(rng, 320, 0.432, 0.186, 0.026, 0.015)
    add(x, y, 3)
    # 向右过渡的稀疏橙色飞点
    x, y = _sample_blob(rng, 380, 0.490, 0.315, 0.032, 0.048)
    add(x, y, 5)
    x, y = _sample_blob(rng, 190, 0.680, 0.275, 0.042, 0.035)
    add(x, y, 4)

    # ── 6–7: T6.5–T6.75 暖黄过渡斑块 ──
    # 右上腰际鲜明黄岛（右湾下方）
    poly_y_top = [
        (0.648, 0.460), (0.695, 0.482), (0.742, 0.462), (0.740, 0.402),
        (0.702, 0.365), (0.658, 0.376), (0.635, 0.415),
    ]
    x, y = _sample_poly_fill(rng, poly_y_top, 1400, jitter=0.0022)
    add(x, y, 6)
    x, y = _sample_blob(rng, 450, 0.690, 0.422, 0.025, 0.024)
    add(x, y, 7)
    # 下中部黄色底托
    poly_y_bot = [
        (0.518, 0.268), (0.578, 0.262), (0.608, 0.205), (0.588, 0.155),
        (0.535, 0.158), (0.512, 0.212),
    ]
    x, y = _sample_poly_fill(rng, poly_y_bot, 900, jitter=0.0024)
    add(x, y, 6)
    x, y = _sample_blob(rng, 220, 0.478, 0.338, 0.026, 0.042)
    add(x, y, 6)
    x, y = _sample_blob(rng, 200, 0.620, 0.238, 0.036, 0.032)
    add(x, y, 7)

    # ── 8–9: T7.0–T7.25 预激态 (右下浅绿与海沫青绿主翼) ──
    poly_right_lobe = [
        (0.528, 0.278), (0.602, 0.286), (0.668, 0.328), (0.715, 0.405),
        (0.738, 0.495), (0.778, 0.548), (0.808, 0.522), (0.818, 0.425),
        (0.820, 0.315), (0.806, 0.215), (0.768, 0.184), (0.712, 0.180),
        (0.652, 0.172), (0.594, 0.168), (0.540, 0.198),
    ]
    def _green_hole(px, py):
        p = np.where(px < 0.675, 0.46, 0.99)
        dist_y = ((px - 0.688) / 0.052) ** 2 + ((py - 0.420) / 0.045) ** 2
        p = np.where(dist_y < 1.0, 0.18, p)
        return p

    xg, yg = _sample_poly_fill(rng, poly_right_lobe, 9200, jitter=0.0018, hole_fn=_green_hole)
    is_outer = (xg + 0.075 * (yg - 0.35)) > 0.742 + rng.normal(0.0, 0.006, len(xg))
    is_sparse_seafoam = (xg < 0.675) & (rng.random(len(xg)) < 0.38)
    add(xg[~(is_outer | is_sparse_seafoam)], yg[~(is_outer | is_sparse_seafoam)], 8)
    add(xg[is_outer | is_sparse_seafoam], yg[is_outer | is_sparse_seafoam], 9)

    # 强化最右外翼尖端的海沫青绿实心感
    poly_tip_g = [
        (0.745, 0.500), (0.782, 0.548), (0.808, 0.515), (0.818, 0.388),
        (0.808, 0.248), (0.758, 0.248), (0.746, 0.382),
    ]
    xt, yt = _sample_poly_fill(rng, poly_tip_g, 4200, jitter=0.0015)
    add(xt, yt, 9)

    # 强化浅薄荷绿中右锐利竖带
    poly_mint = [
        (0.685, 0.238), (0.744, 0.242), (0.748, 0.415), (0.722, 0.478),
        (0.696, 0.382), (0.680, 0.302),
    ]
    xm, ym = _sample_poly_fill(rng, poly_mint, 2800, jitter=0.0016)
    add(xm, ym, 8)

    # ── 10: T7.5 青绿中央收窄颈部流形与左上肩翼 ──
    poly_neck = [
        (0.498, 0.275), (0.552, 0.295), (0.608, 0.355), (0.630, 0.455),
        (0.618, 0.555), (0.602, 0.655), (0.575, 0.745), (0.520, 0.808),
        (0.455, 0.836), (0.415, 0.816), (0.432, 0.752), (0.486, 0.682),
        (0.515, 0.590), (0.524, 0.495), (0.508, 0.375),
    ]
    def _neck_hole(px, py):
        d1 = ((px - 0.570) / 0.038) ** 2 + ((py - 0.415) / 0.052) ** 2
        d2 = ((px - 0.548) / 0.032) ** 2 + ((py - 0.315) / 0.030) ** 2
        p = np.where((d1 < 1.0) | (d2 < 1.0), 0.22, 0.86)
        p = np.where((py > 0.67) & (px < 0.535), 0.96, p)
        return p

    xc, yc = _sample_poly_fill(rng, poly_neck, 6800, jitter=0.0018, hole_fn=_neck_hole)
    is_shoulder_sea = (yc > 0.75) & (xc < 0.478) & (rng.random(len(xc)) < 0.72)
    add(xc[~is_shoulder_sea], yc[~is_shoulder_sea], 10)
    add(xc[is_shoulder_sea], yc[is_shoulder_sea], 9)
    # 稀疏点桥
    x, y = _sample_blob(rng, 260, 0.562, 0.262, 0.048, 0.048)
    add(x, y, 10)
    x, y = _sample_blob(rng, 180, 0.642, 0.485, 0.032, 0.030)
    add(x, y, 10)

    # ── 11–15: T7.75–T8.75 高层稳态区 (收紧右侧形成清晰白湾 + 无接缝平滑渐变) ──
    poly_cap = [
        (0.412, 0.946), (0.452, 0.952), (0.502, 0.918), (0.558, 0.914),
        (0.614, 0.948), (0.672, 0.960), (0.718, 0.940), (0.740, 0.892),
        (0.758, 0.838), (0.770, 0.778), (0.768, 0.708), (0.742, 0.665),
        (0.752, 0.625), (0.728, 0.588), (0.675, 0.578), (0.618, 0.572),
        (0.568, 0.615), (0.542, 0.682), (0.492, 0.732), (0.428, 0.782),
        (0.410, 0.862),
    ]
    def _cap_hole(px, py):
        # 复刻原图顶部偏左有机稀疏白窗（扰动边界，避免规则圆洞）
        ang = np.arctan2(py - 0.828, px - 0.548)
        warp = 1.0 + 0.24 * np.sin(3.0 * ang + 0.8) + 0.16 * np.cos(5.0 * ang - 0.4)
        d_win = (((px - 0.548) / 0.046) ** 2 + ((py - 0.828) / 0.056) ** 2) * warp
        p = np.where(d_win < 1.0, 0.26, 0.99)
        p = np.where(d_win < 0.45, 0.14, p)
        p = np.where((px < 0.535) & (py < 0.775), 0.52, p)
        return p

    xb, yb = _sample_poly_fill(rng, poly_cap, 21000, jitter=0.0015, hole_fn=_cap_hole)

    # 完全平滑的弧形连续渐变（无任何直角矩形边界！）
    dist_top_left = np.sqrt(((xb - 0.440) / 0.068) ** 2 + ((yb - 0.935) / 0.040) ** 2)
    dist_dome = np.sqrt(((xb - 0.668) / 0.115) ** 2 + ((yb - 0.890) / 0.105) ** 2)
    grad = (
        1.52 * (xb - 0.455)
        + 1.05 * (yb - 0.615)
        + rng.normal(0.0, 0.065, len(xb))
    )
    # 平滑地把左上山脊和右上大穹顶推向深钴蓝，过渡自然柔和
    dome_boost = np.clip(1.05 - dist_dome, 0.0, 1.0) * 0.42
    ridge_boost = np.clip(1.05 - dist_top_left, 0.0, 1.0) * 0.55
    score_b = grad + dome_boost + ridge_boost

    stage_b = np.full(len(xb), 12, dtype=int)
    stage_b[score_b < 0.16] = 9
    stage_b[(score_b >= 0.16) & (score_b < 0.31)] = 10
    stage_b[(score_b >= 0.31) & (score_b < 0.47)] = 11
    stage_b[(score_b >= 0.47) & (score_b < 0.61)] = 12
    stage_b[(score_b >= 0.61) & (score_b < 0.75)] = 13
    stage_b[(score_b >= 0.75) & (score_b < 0.89)] = 14
    stage_b[score_b >= 0.89] = 15

    # 右下外沿小瓣补充皇家蓝 (14)
    xr, yr = _sample_blob(rng, 580, 0.722, 0.630, 0.022, 0.028)
    add(xr, yr, 14)

    for s in [9, 10, 11, 12, 13, 14, 15]:
        m = stage_b == s
        if m.any():
            add(xb[m], yb[m], s)

    # 左上角窄帽尖柔和深钴蓝收口
    xtl, ytl = _sample_blob(rng, 320, 0.440, 0.935, 0.018, 0.009, angle=-0.20)
    add(xtl, ytl, 15)
    # 右上大穹顶丝滑饱满边缘（收紧外散点，留出右上标注白区）
    xtr, ytr = _sample_blob(rng, 980, 0.664, 0.896, 0.041, 0.032, angle=-0.10)
    add(xtr, ytr, 15)

    # 下部少量蓝色飞点渗入中央桥与右翼交界（原图特征）
    xn, yn = _sample_blob(rng, 160, 0.612, 0.495, 0.038, 0.055)
    add(xn, yn, 11)
    xn2, yn2 = _sample_blob(rng, 130, 0.642, 0.340, 0.032, 0.045)
    add(xn2, yn2, 11)

    return (
        np.concatenate(xs_all),
        np.concatenate(ys_all),
        np.concatenate(cs_all),
    )


def build_figure(out_png):
    colors = _resolve_stage_colors()
    xs, ys, cs = _generate_cloud()

    # 保持与原图 670x573 (ar=1.169) 几乎一致的画布与内框比例
    fig = plt.figure(figsize=(6.70, 5.73), facecolor="#FFFFFF")
    ax = fig.add_axes([0.106, 0.073, 0.830, 0.824])
    ax.set_facecolor("#FFFFFF")

    # 绘制顺序：按原图视觉层次，将高密小簇与关键边界置于上层
    draw_order = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 5, 4, 3, 2, 1, 0]
    size_map = {0: 2.2, 1: 2.0, 2: 1.9}
    for s in draw_order:
        m = cs == s
        if not m.any():
            continue
        ax.scatter(
            xs[m], ys[m],
            s=size_map.get(s, 1.65),
            c=colors[s],
            linewidths=0,
            edgecolors="none",
            alpha=0.96,
            rasterized=True,
            zorder=2 + (draw_order.index(s) * 0.05),
        )

    # 左下角 L 型 UMAP 坐标轴箭头
    ox, oy = 0.058, 0.085
    ax.annotate(
        "", xy=(ox, 0.188), xytext=(ox, oy - 0.005),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.6, mutation_scale=11),
        zorder=10,
    )
    ax.annotate(
        "", xy=(0.142, oy), xytext=(ox - 0.005, oy),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.6, mutation_scale=11),
        zorder=10,
    )
    ax.text(
        ox - 0.025, 0.158, "UMAP1",
        rotation=90, ha="center", va="center",
        fontsize=11.0, color="#1A1A1A", zorder=10,
    )
    ax.text(
        0.120, oy - 0.042, "UMAP2",
        ha="center", va="center",
        fontsize=11.0, color="#1A1A1A", zorder=10,
    )

    # 簇群中文化脱敏标注
    label_kw = dict(fontsize=11.4, color="#111111", linespacing=1.18, zorder=12)
    ax.text(0.142, 0.720, "T3.5\n源起簇", ha="center", va="center", **label_kw)
    ax.text(0.095, 0.490, "T4.5\n基准态", ha="center", va="center", **label_kw)
    ax.text(0.268, 0.075, "T4.75\n就绪态", ha="center", va="center", **label_kw)
    ax.text(0.455, 0.075, "T5.0–T5.5\n成型过渡态", ha="center", va="center", **label_kw)
    ax.text(0.692, 0.075, "T6.5–T7.5\n预激态", ha="center", va="center", **label_kw)
    ax.text(0.876, 0.900, "T6.5–T8.5\n高层稳态区", ha="center", va="center", **label_kw)

    # 右侧 16 阶竖排圆点图例（严格置于框内右侧留白区）
    ys_leg = np.linspace(0.718, 0.056, len(STAGE_LABELS))
    x_dot = 0.868
    x_txt = 0.888
    for idx, (yl, lab) in enumerate(zip(ys_leg, STAGE_LABELS)):
        ax.scatter(
            [x_dot], [yl],
            s=36, c=colors[idx],
            edgecolors="none", zorder=12,
        )
        ax.text(
            x_txt, yl, lab,
            ha="left", va="center",
            fontsize=10.6, color="#1A1A1A", zorder=12,
        )

    # 四周细黑实线边框，无刻度
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(1.0)

    # 左上角子图标识
    fig.text(
        0.056, 0.928, "g",
        fontsize=21, fontweight="bold",
        ha="left", va="center", color="#000000",
    )

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
