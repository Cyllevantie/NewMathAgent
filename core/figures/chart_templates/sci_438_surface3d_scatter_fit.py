"""
1:1 复刻模板 d00438：3D 器件性能代际对比散点图
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    Polygon,
    Rectangle,
    RegularPolygon,
    Wedge,
    PathPatch,
)
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 配色与主题换色钩子
# ---------------------------------------------------------------------------
def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    if has_pal:
        pal = get_palette("auto")
        # 确保与原图蓝/金/红明显区分
        c_blue = pal[2] if len(pal) > 2 else pal[0]
        c_gold = pal[1] if len(pal) > 1 else pal[0]
        c_red = pal[0]
        # 若某色与默认过于接近则顺延
        if _rgb_dist(c_blue, "#476BCA") < 0.25 and len(pal) > 3:
            c_blue = pal[3]
        if _rgb_dist(c_red, "#D93419") < 0.25 and len(pal) > 3:
            c_red = pal[3]
        if _rgb_dist(c_gold, "#E0B035") < 0.25 and len(pal) > 4:
            c_gold = pal[4]
        return c_blue, c_gold, c_red
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return mcolors.to_hex(cmap(0.20)), mcolors.to_hex(cmap(0.65)), mcolors.to_hex(cmap(0.92))
    # 默认严格还原原图配色
    return "#476BCA", "#D9A92C", "#D63118"


def _rgb_dist(hex_a, hex_b):
    a = np.array(mcolors.to_rgb(hex_a))
    b = np.array(mcolors.to_rgb(hex_b))
    return float(np.linalg.norm(a - b))


def _shade(hex_col, factor):
    """factor > 1 提亮（向白插值），factor < 1 压暗（向黑插值）。"""
    rgb = np.array(mcolors.to_rgb(hex_col))
    if factor >= 1.0:
        t = min(factor - 1.0, 1.0)
        return tuple(np.clip(rgb + (1.0 - rgb) * t, 0.0, 1.0))
    return tuple(np.clip(rgb * max(factor, 0.0), 0.0, 1.0))


# ---------------------------------------------------------------------------
# 3D 透视投影（基于 7 个实测盒角点的 DLT 最小二乘求解）
# ---------------------------------------------------------------------------
def _fit_dlt_projection():
    # u = V_DD / 90, v = Density / 5, w = log10(I / I_min) / log10(I_max / I_min)
    pts_3d = np.array([
        [0.0, 0.0, 0.0],  # FB: front-bottom
        [1.0, 0.0, 0.0],  # LB: left-bottom
        [0.0, 1.0, 0.0],  # RB: right-bottom
        [1.0, 1.0, 0.0],  # BB: back-bottom
        [1.0, 0.0, 1.0],  # LT: left-top
        [0.0, 1.0, 1.0],  # RT: right-top
        [1.0, 1.0, 1.0],  # BT: back-top
    ], dtype=float)
    pts_2d = np.array([
        [750.0, 836.0],   # FB
        [331.0, 646.0],   # LB
        [1091.0, 656.0],  # RB
        [692.0, 515.0],   # BB
        [308.0, 130.0],   # LT
        [1130.0, 107.0],  # RT
        [695.0, 58.0],    # BT
    ], dtype=float)

    # 归一化以提高 SVD 数值稳定性
    mean_2d = pts_2d.mean(axis=0)
    scale_2d = np.std(pts_2d)
    q = (pts_2d - mean_2d) / scale_2d

    rows = []
    for (u, v, w), (x, y) in zip(pts_3d, q):
        rows.append([u, v, w, 1, 0, 0, 0, 0, -x * u, -x * v, -x * w, -x])
        rows.append([0, 0, 0, 0, u, v, w, 1, -y * u, -y * v, -y * w, -y])
    A = np.asarray(rows, dtype=float)
    _, _, vt = np.linalg.svd(A)
    P_norm = vt[-1].reshape(3, 4)

    T_inv = np.array([
        [scale_2d, 0.0, mean_2d[0]],
        [0.0, scale_2d, mean_2d[1]],
        [0.0, 0.0, 1.0],
    ])
    return T_inv @ P_norm


def _project(P, u, v, w):
    vec = np.array([u, v, w, 1.0], dtype=float)
    res = P @ vec
    return float(res[0] / res[2]), float(res[1] / res[2])


def _val_to_w(val, i_min=0.048, i_max=480.0):
    return (np.log10(val) - np.log10(i_min)) / (np.log10(i_max) - np.log10(i_min))


# ---------------------------------------------------------------------------
# 定制半填充 / 实心 / 空心散点绘制器
# ---------------------------------------------------------------------------
def _clip_polygon_half_plane(verts, axis, thresh, keep_le=True):
    """Sutherland-Hodgman 半平面多边形精确裁剪（零 matplotlib clip_path 伪影）。"""
    if len(verts) == 0:
        return []
    out = []
    n = len(verts)
    for i in range(n):
        p1 = verts[i]
        p2 = verts[(i + 1) % n]
        v1 = p1[axis] - thresh
        v2 = p2[axis] - thresh
        in1 = (v1 <= 0) if keep_le else (v1 >= 0)
        in2 = (v2 <= 0) if keep_le else (v2 >= 0)
        if in1 and in2:
            out.append(p2)
        elif in1 and not in2:
            t = v1 / (v1 - v2) if abs(v1 - v2) > 1e-12 else 0.0
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        elif not in1 and in2:
            t = v1 / (v1 - v2) if abs(v1 - v2) > 1e-12 else 0.0
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            out.append(p2)
    return out


def _draw_poly_half(ax, verts, clip_side, color, lw=1.2, zorder=8):
    """用精确几何裁剪绘制半填充（top/bottom/left/right）、全填充或空心标记。"""
    verts = [(float(x), float(y)) for x, y in verts]
    if clip_side == "full":
        ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor=color, linewidth=lw * 0.7, zorder=zorder))
        return
    if clip_side == "empty":
        ax.add_patch(Polygon(verts, closed=True, facecolor="#FFFFFF", edgecolor=color, linewidth=lw, zorder=zorder))
        return

    # 白色底
    ax.add_patch(Polygon(verts, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=zorder))

    # 使用包围盒中心作为水平/垂直分界（对正三角形/正方形/菱形/正六边形均严格美观）
    xs = [p[0] for p in verts]
    ys = [p[1] for p in verts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))

    if clip_side == "top":
        sub = _clip_polygon_half_plane(verts, 1, cy, keep_le=True)
    elif clip_side == "bottom":
        sub = _clip_polygon_half_plane(verts, 1, cy, keep_le=False)
    elif clip_side == "left":
        sub = _clip_polygon_half_plane(verts, 0, cx, keep_le=True)
    elif clip_side == "right":
        sub = _clip_polygon_half_plane(verts, 0, cx, keep_le=False)
    else:
        sub = []

    if len(sub) >= 3:
        ax.add_patch(Polygon(sub, closed=True, facecolor=color, edgecolor="none", zorder=zorder + 0.05))

    # 锐利彩色外轮廓
    ax.add_patch(Polygon(verts, closed=True, facecolor="none", edgecolor=color, linewidth=lw, zorder=zorder + 0.1))


def _draw_blue_marker(ax, cx, cy, kind, size, color, lw=1.15, zorder=8):
    r = size
    if kind.startswith("circle_"):
        mode = kind.split("_", 1)[1]
        if mode == "full":
            ax.add_patch(Circle((cx, cy), r, facecolor=color, edgecolor=color, linewidth=lw * 0.7, zorder=zorder))
        else:
            ax.add_patch(Circle((cx, cy), r, facecolor="#FFFFFF", edgecolor=color, linewidth=lw, zorder=zorder))
            # y 轴向下：theta=180..360 为上半圆，0..180 为下半圆，90..270 为左半圆，-90..90 为右半圆
            angles = {
                "top": (180, 360),
                "bottom": (0, 180),
                "left": (90, 270),
                "right": (-90, 90),
            }[mode]
            ax.add_patch(Wedge((cx, cy), r, angles[0], angles[1], facecolor=color, edgecolor="none", zorder=zorder + 0.05))
            ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=color, linewidth=lw, zorder=zorder + 0.1))
        return

    if kind.startswith("up_"):
        mode = kind.split("_", 1)[1]
        verts = [(cx, cy - r * 1.15), (cx - r * 1.12, cy + r * 0.78), (cx + r * 1.12, cy + r * 0.78)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("down_"):
        mode = kind.split("_", 1)[1]
        verts = [(cx, cy + r * 1.15), (cx - r * 1.12, cy - r * 0.78), (cx + r * 1.12, cy - r * 0.78)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("left_"):
        mode = kind.split("_", 1)[1]
        verts = [(cx - r * 1.12, cy), (cx + r * 0.85, cy - r * 1.05), (cx + r * 0.85, cy + r * 1.05)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("right_"):
        mode = kind.split("_", 1)[1]
        verts = [(cx + r * 1.12, cy), (cx - r * 0.85, cy - r * 1.05), (cx - r * 0.85, cy + r * 1.05)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("square_"):
        mode = kind.split("_", 1)[1]
        s = r * 0.90
        verts = [(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("diamond_"):
        mode = kind.split("_", 1)[1]
        d = r * 1.15
        verts = [(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("pent_"):
        mode = kind.split("_", 1)[1]
        angs = np.deg2rad(np.arange(5) * 72 - 90)
        verts = [(cx + r * 1.15 * np.cos(a), cy + r * 1.15 * np.sin(a)) for a in angs]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("hex_"):
        mode = kind.split("_", 1)[1]
        angs = np.deg2rad(np.arange(6) * 60 + 30)
        verts = [(cx + r * 1.15 * np.cos(a), cy + r * 1.15 * np.sin(a)) for a in angs]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)
    elif kind.startswith("hexflat_"):
        mode = kind.split("_", 1)[1]
        angs = np.deg2rad(np.arange(6) * 60)
        verts = [(cx + r * 1.15 * np.cos(a), cy + r * 1.15 * np.sin(a)) for a in angs]
        _draw_poly_half(ax, verts, mode, color, lw=lw, zorder=zorder)


# ---------------------------------------------------------------------------
# 3D 质感高亮标志物：立方体 / 三棱锥 / 光泽球体 / 立体五角星
# ---------------------------------------------------------------------------
def _draw_3d_cube(ax, cx, cy, s, base_color, zorder=12):
    top = [
        (cx, cy - s * 1.05),
        (cx + s * 1.05, cy - s * 0.55),
        (cx + s * 0.05, cy - s * 0.05),
        (cx - s * 1.00, cy - s * 0.55),
    ]
    left = [
        (cx - s * 1.00, cy - s * 0.55),
        (cx + s * 0.05, cy - s * 0.05),
        (cx + s * 0.05, cy + s * 1.05),
        (cx - s * 1.00, cy + s * 0.55),
    ]
    right = [
        (cx + s * 0.05, cy - s * 0.05),
        (cx + s * 1.05, cy - s * 0.55),
        (cx + s * 1.05, cy + s * 0.55),
        (cx + s * 0.05, cy + s * 1.05),
    ]
    ax.add_patch(Polygon(top, closed=True, facecolor=_shade(base_color, 1.38), edgecolor=_shade(base_color, 0.85), lw=0.4, zorder=zorder))
    ax.add_patch(Polygon(left, closed=True, facecolor=_shade(base_color, 0.92), edgecolor=_shade(base_color, 0.65), lw=0.4, zorder=zorder))
    ax.add_patch(Polygon(right, closed=True, facecolor=_shade(base_color, 0.58), edgecolor=_shade(base_color, 0.50), lw=0.4, zorder=zorder))


def _draw_3d_pyramid(ax, cx, cy, s, base_color, zorder=12):
    apex = (cx + s * 0.05, cy - s * 1.15)
    left_pt = (cx - s * 1.05, cy + s * 0.65)
    mid_pt = (cx + s * 0.12, cy + s * 0.95)
    right_pt = (cx + s * 1.05, cy + s * 0.55)
    ax.add_patch(Polygon([apex, left_pt, mid_pt], closed=True, facecolor=_shade(base_color, 1.28), edgecolor=_shade(base_color, 0.72), lw=0.4, zorder=zorder))
    ax.add_patch(Polygon([apex, mid_pt, right_pt], closed=True, facecolor=_shade(base_color, 0.62), edgecolor=_shade(base_color, 0.48), lw=0.4, zorder=zorder))


def _draw_3d_sphere(ax, cx, cy, r, base_color, zorder=12):
    n = 28
    # 由暗到亮同心偏心圆模拟镜面球体光照
    for i in range(n):
        t = i / (n - 1)
        ri = r * (1.0 - 0.86 * t)
        ox = cx - r * 0.30 * t
        oy = cy - r * 0.30 * t
        if t < 0.55:
            col = _shade(base_color, 0.55 + 0.90 * (t / 0.55))
        else:
            col = _shade(base_color, 1.45 + 0.48 * ((t - 0.55) / 0.45))
        ax.add_patch(Circle((ox, oy), ri, facecolor=col, edgecolor="none", zorder=zorder + i * 0.001))
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=_shade(base_color, 0.65), lw=0.4, zorder=zorder + 0.1))


def _draw_3d_star(ax, cx, cy, r_outer, base_color, zorder=13):
    r_inner = r_outer * 0.40
    angs = np.deg2rad(np.arange(10) * 36 - 90)
    radii = [r_outer if i % 2 == 0 else r_inner for i in range(10)]
    pts = [(cx + rad * np.cos(a), cy + rad * np.sin(a)) for rad, a in zip(radii, angs)]
    # 用中心点拆分 10 个刻面制造 3D 立体金属星芒效果
    c_pt = (cx, cy)
    facet_tones = [1.38, 0.86, 1.26, 0.80, 1.15, 0.72, 1.05, 0.70, 1.46, 0.90]
    for i in range(10):
        p1 = pts[i]
        p2 = pts[(i + 1) % 10]
        ax.add_patch(
            Polygon(
                [c_pt, p1, p2],
                closed=True,
                facecolor=_shade(base_color, facet_tones[i]),
                edgecolor=_shade(base_color, 0.62),
                lw=0.25,
                zorder=zorder,
            )
        )
    ax.add_patch(Polygon(pts, closed=True, facecolor="none", edgecolor=_shade(base_color, 0.55), lw=0.65, zorder=zorder + 0.1))


def _draw_dotted_drop(ax, x0, y0, x1, y1, color, spacing=9.5, radius=2.7, zorder=4):
    """垂直圆点虚线（垂直投影落至底面）。"""
    dist = np.hypot(x1 - x0, y1 - y0)
    n = max(int(dist / spacing), 2)
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    ax.scatter(xs, ys, s=radius ** 2 * 2.2, color=color, edgecolors="none", zorder=zorder)


# ---------------------------------------------------------------------------
# 主绘图流程
# ---------------------------------------------------------------------------
def main():
    c_blue, c_gold, c_red = _resolve_colors()
    c_spine = "#232323"
    c_grid = "#DCDCDC"
    c_text = "#161616"

    W, H = 1255.0, 914.0
    fig = plt.figure(figsize=(W / 120.0, H / 120.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)  # y 向下与原图像素坐标一致
    ax.set_axis_off()

    P = _fit_dlt_projection()

    # 1. 盒体网格线（先画浅灰底面和两面背墙网格）
    def seg(p0, p1, color=c_grid, lw=0.75, zorder=1):
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color, lw=lw, solid_capstyle="round", zorder=zorder)

    # 水平网格线（对数主刻度 0.1, 1, 10, 100）
    major_i = [0.1, 1.0, 10.0, 100.0]
    for val in major_i:
        wv = _val_to_w(val)
        seg(_project(P, 1, 0, wv), _project(P, 1, 1, wv))
        seg(_project(P, 1, 1, wv), _project(P, 0, 1, wv))

    # V_DD 主网格线（0, 30, 60, 90）
    for vdd in [30.0, 60.0]:
        u = vdd / 90.0
        seg(_project(P, u, 0, 0), _project(P, u, 1, 0))  # 底面
        seg(_project(P, u, 1, 0), _project(P, u, 1, 1))  # 右背墙

    # Density 主网格线（1, 2, 3, 4）
    for den in [1.0, 2.0, 3.0, 4.0]:
        v = den / 5.0
        seg(_project(P, 0, v, 0), _project(P, 1, v, 0))  # 底面
        seg(_project(P, 1, v, 0), _project(P, 1, v, 1))  # 左背墙

    # 2. 盒体 9 条可见外框边
    edges = [
        ((1, 0, 1), (1, 1, 1)),  # LT-BT
        ((1, 1, 1), (0, 1, 1)),  # BT-RT
        ((1, 0, 0), (1, 0, 1)),  # LB-LT
        ((1, 1, 0), (1, 1, 1)),  # BB-BT
        ((0, 1, 0), (0, 1, 1)),  # RB-RT
        ((1, 0, 0), (0, 0, 0)),  # LB-FB
        ((0, 0, 0), (0, 1, 0)),  # FB-RB
        ((1, 0, 0), (1, 1, 0)),  # LB-BB
        ((1, 1, 0), (0, 1, 0)),  # BB-RB
    ]
    for a, b in edges:
        seg(_project(P, *a), _project(P, *b), color=c_spine, lw=1.05, zorder=2.5)

    # 3. 刻度线与刻度文字
    # 3a) 左纵轴 I_on/W（对数主/次刻度）
    minor_i = []
    for base in [0.01, 0.1, 1.0, 10.0, 100.0]:
        for k in range(2, 10):
            v = base * k
            if 0.048 <= v <= 480.0:
                minor_i.append(v)
    for val in minor_i:
        wv = _val_to_w(val)
        px, py = _project(P, 1, 0, wv)
        seg((px, py), (px - 6.0, py + 0.8), color=c_spine, lw=0.75, zorder=3)
    for val, txt in [(0.1, "0.1"), (1.0, "1"), (10.0, "10"), (100.0, "100")]:
        wv = _val_to_w(val)
        px, py = _project(P, 1, 0, wv)
        seg((px, py), (px - 11.5, py + 1.5), color=c_spine, lw=1.05, zorder=3)
        ax.text(
            px - 18.0, py + 1.5, txt,
            ha="right", va="center", fontsize=22, color=c_text, rotation=9, zorder=5,
        )

    # 3b) V_DD 左下边（90, 60, 30, 0；次刻度 75, 45, 15）
    for vdd in [15.0, 45.0, 75.0]:
        u = vdd / 90.0
        px, py = _project(P, u, 0, 0)
        seg((px, py), (px - 5.5, py + 4.0), color=c_spine, lw=0.8, zorder=3)
    for vdd in [90, 60, 30, 0]:
        u = vdd / 90.0
        px, py = _project(P, u, 0, 0)
        seg((px, py), (px - 10.5, py + 7.5), color=c_spine, lw=1.05, zorder=3)
        ax.text(
            px - 6.0, py + 8.0, str(vdd),
            ha="right", va="top", fontsize=15.5, color=c_text, rotation=48, zorder=5,
        )

    # 3c) Density 右下边（0, 1, 2, 3, 4, 5；次刻度 0.5..4.5）
    for den in [0.5, 1.5, 2.5, 3.5, 4.5]:
        v = den / 5.0
        px, py = _project(P, 0, v, 0)
        seg((px, py), (px + 5.5, py + 4.0), color=c_spine, lw=0.8, zorder=3)
    for den in [0, 1, 2, 3, 4, 5]:
        v = den / 5.0
        px, py = _project(P, 0, v, 0)
        seg((px, py), (px + 10.0, py + 7.0), color=c_spine, lw=1.05, zorder=3)
        dx_off = 9.0
        dy_off = 6.5
        ax.text(
            px + dx_off, py + dy_off, str(den),
            ha="left", va="top", fontsize=15.5, color=c_text, rotation=-50, zorder=5,
        )

    # 4. 垂直到地面的圆点虚线（置于蓝色对比散点之后层，保持前后遮挡一致）
    drops = [
        (617.7, 470.0, 621.0, 775.0, c_gold),   # 第1代
        (750.2, 518.0, 749.6, 823.0, c_gold),   # 第2代
        (899.9, 374.0, 893.5, 646.0, c_gold),   # 第3代
        (1100.5, 344.0, 1086.5, 646.0, c_red),  # 本研究
    ]
    for x0, y0, x1, y1, col in drops:
        _draw_dotted_drop(ax, x0, y0, x1, y1, col, spacing=9.8, radius=2.6, zorder=4)

    # 5. 对比基准蓝色散点（1:1 复刻位置、形状与半填充方向）
    blue_markers = [
        # (cx, cy, kind, size)
        (391.3, 235.9, "circle_top", 11.2),
        (397.2, 424.5, "circle_right", 11.2),
        (399.4, 479.0, "up_top", 12.2),
        (401.4, 522.0, "up_right", 12.2),
        (478.1, 285.1, "circle_right", 11.2),
        (478.5, 332.9, "circle_top", 11.4),
        (481.2, 455.5, "up_full", 12.5),
        (481.6, 474.5, "up_top", 12.2),
        (481.8, 493.5, "left_empty", 11.4),
        (483.5, 548.0, "down_full", 12.0),
        (528.9, 659.9, "square_right", 11.0),
        (566.2, 217.7, "pent_full", 12.2),
        (570.0, 470.4, "diamond_top", 12.0),
        (570.0, 504.0, "diamond_full", 11.8),
        (616.8, 483.2, "diamond_right", 12.0),
        (617.6, 620.9, "hex_right", 11.5),
        (713.7, 509.8, "right_full", 12.0),
        (733.5, 577.1, "circle_full", 11.5),
        (757.1, 141.6, "hexflat_full", 12.8),
        (745.7, 191.6, "up_right", 12.2),
        (753.0, 699.3, "left_full", 12.0),
        (747.8, 778.3, "square_top", 11.0),
    ]
    for cx, cy, kind, sz in blue_markers:
        _draw_blue_marker(ax, cx, cy, kind, sz, c_blue, lw=1.25, zorder=8)

    # 6. 四类高亮代际标志物（3D 立方体 / 三棱锥 / 光泽球体 / 立体五角星）
    _draw_3d_cube(ax, 617.7, 456.3, 14.2, c_gold, zorder=12)
    _draw_3d_pyramid(ax, 750.2, 503.8, 15.0, c_gold, zorder=12)
    _draw_3d_sphere(ax, 899.9, 361.9, 13.0, c_gold, zorder=12)
    _draw_3d_star(ax, 1101.2, 321.3, 27.5, c_red, zorder=13)

    # 7. 中文高亮标注文字（位置与原图严格 1:1 对齐且零重叠）
    ax.text(606.0, 411.0, "第1代", ha="center", va="center", fontsize=24, fontweight="bold", color=c_gold, zorder=15)
    ax.text(756.0, 464.0, "第2代", ha="center", va="center", fontsize=24, fontweight="bold", color=c_gold, zorder=15)
    ax.text(899.0, 322.0, "第3代", ha="center", va="center", fontsize=24, fontweight="bold", color=c_gold, zorder=15)
    ax.text(1010.0, 266.0, "本研究", ha="center", va="center", fontsize=25, fontweight="bold", color=c_red, zorder=15)

    # 8. 三轴中文标题与面板标识 B
    ax.text(
        175.0, 410.0,
        r"导通电流 $I_{\mathrm{on}}/W$ (nA/$\mu$m)",
        ha="center", va="center", fontsize=25, color=c_text, rotation=90, zorder=10,
    )
    ax.text(
        395.0, 850.0,
        r"供电电压 $V_{\mathrm{DD}}$ (V)",
        ha="center", va="center", fontsize=18.5, color=c_text, rotation=-24, zorder=10,
    )
    ax.text(
        1092.0, 844.0,
        r"器件密度 ($10^4\ \mathrm{cm}^{-2}$)",
        ha="center", va="center", fontsize=18, color=c_text, rotation=27, zorder=10,
    )
    ax.text(
        72.0, 84.0, "B",
        ha="center", va="center", fontsize=38, fontweight="bold", color="#000000", zorder=15,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
