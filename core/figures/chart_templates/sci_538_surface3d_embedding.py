# -*- coding: utf-8 -*-
"""1:1 复刻 d00538：三维状态流形与演化轨迹图（中文化与术语脱敏版）。"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _darken(h, factor=0.82):
    rgb = np.clip(_hex_to_rgb(h) * factor, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))


def _resolve_theme():
    """默认严格使用原图色板；设置换色环境变量时显著切换离散色与连续色图。"""
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") or "").strip()
    cust_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS", "") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP", "") or "").strip()
    recolor = bool(pal_env or cust_env)

    # 原图精准配色（由参考图采样）
    nodes = {
        "pro": "#272D83",      # 前源态 P
        "csc": "#8BB6D8",      # 源态 S
        "rev": "#BF1516",      # 回溯态 R
        "ta": "#F19CC3",       # 过渡态 T
        "er": "#9E4694",       # 应激态 U
        "early": "#81C6AA",    # 初级态 E
        "late": "#195E28",     # 终末态 L
        "goblet": "#E5A100",   # 支态 G/D
    }
    label_3d = {
        "pro": "#242B7E",
        "csc": "#4F609D",
        "rev": "#C11717",
        "ta": "#E88EB6",
        "er": "#9B4491",
        "early": "#5AA97A",
        "late": "#1E6631",
        "goblet": "#E3A104",
    }
    traj = {
        "t1": "#F2B6D4",   # 轨迹 1（淡粉）
        "t2": "#78665C",   # 轨迹 2（棕灰）
        "t3": "#DC4B1F",   # 轨迹 3（朱橙）
        "t4": "#008B3C",   # 轨迹 4（翠绿）
        "vel": "#F6DF68",  # 演化速度（明黄箭头）
    }

    if recolor:
        p = list(get_palette("auto"))
        while len(p) < 10:
            p = p + p
        keys = ["pro", "csc", "rev", "ta", "er", "early", "late", "goblet"]
        for i, k in enumerate(keys):
            nodes[k] = p[i % len(p)]
            label_3d[k] = _darken(p[i % len(p)], 0.85)
        traj["t1"] = p[3 % len(p)]
        traj["t2"] = p[0 % len(p)]
        traj["t3"] = p[1 % len(p)]
        traj["t4"] = p[2 % len(p)]
        traj["vel"] = p[5 % len(p)]

    surf_cmap = plt.get_cmap(cmap_env) if cmap_env else None
    return nodes, label_3d, traj, surf_cmap, recolor


def _gauss(u, v, u0, v0, su, sv, angle=0.0):
    du = u - u0
    dv = v - v0
    if angle != 0.0:
        ca, sa = np.cos(angle), np.sin(angle)
        ru = ca * du + sa * dv
        rv = -sa * du + ca * dv
    else:
        ru, rv = du, dv
    return np.exp(-0.5 * ((ru / su) ** 2 + (rv / sv) ** 2))


def _sigmoid(x, k=16.0):
    return 1.0 / (1.0 + np.exp(-np.clip(k * x, -30, 30)))


def _height_field(u, v):
    """雕塑感 3D 状态势能地形（平缓阶梯块体：后高台地、中斜峡谷、右陡台墙、前低洼盆地）。"""
    # 基础阶梯斜坡：整体高度平缓优雅，复刻原图低矮雕塑石膏块比例
    z = 0.14 + 0.18 * _sigmoid(v - 0.56, k=9.0) + 0.06 * v

    # 后右上高平台（前源态 P 所在地）
    z += 0.12 * _sigmoid(v - 0.62, k=11.0) * _sigmoid(u - 0.30, k=8.0)

    # 右后方陡升台地与悬壁（原图标志性右侧垂直厚壁）
    z += 0.17 * _sigmoid(u - 0.72, k=13.0) * _sigmoid(v - 0.28, k=10.0)

    # 左侧中部缓阶梯凸起（过渡态左侧外坡，不耸立成高山）
    z += 0.07 * _gauss(u, v, 0.24, 0.64, 0.18, 0.16, angle=-0.3)

    # 源态 S 与回溯态 R 之间的中央脊梁
    z += 0.06 * _gauss(u, v, 0.52, 0.68, 0.14, 0.11, angle=-0.2)

    # 主分化峡谷：从源态 (0.50, 0.66) 经 过渡态 (0.37, 0.50) 下冲至 初级态 (0.28, 0.34) 和 终末态 (0.40, 0.14)
    canyon = (
        0.11 * _gauss(u, v, 0.43, 0.56, 0.10, 0.15, angle=0.52)
        + 0.14 * _gauss(u, v, 0.31, 0.40, 0.11, 0.16, angle=0.35)
        + 0.11 * _gauss(u, v, 0.29, 0.24, 0.11, 0.13, angle=-0.25)
        + 0.09 * _gauss(u, v, 0.41, 0.12, 0.13, 0.10, angle=-0.35)
    )
    z -= canyon

    # 回溯态 R 的浅凹盆地（位于中央偏右高处）
    z -= 0.08 * _gauss(u, v, 0.63, 0.55, 0.11, 0.10, angle=0.1)

    # 应激态 U 的弯曲低槽（位于回溯态下方、右侧中低阶台）
    z -= 0.07 * _gauss(u, v, 0.58, 0.37, 0.14, 0.08, angle=-0.18)
    z -= 0.05 * _gauss(u, v, 0.72, 0.34, 0.11, 0.08, angle=-0.2)

    # 前右侧微倾斜平台（支态 G/D 所在路径）
    z -= 0.05 * _gauss(u, v, 0.56, 0.20, 0.15, 0.11, angle=-0.35)
    z += 0.06 * _gauss(u, v, 0.80, 0.20, 0.14, 0.12, angle=0.1)

    # 后侧边沿微起伏，增强雕塑感
    z += 0.03 * _gauss(u, v, 0.66, 0.88, 0.14, 0.09)
    z -= 0.04 * _gauss(u, v, 0.18, 0.80, 0.16, 0.14)

    return np.clip(z, 0.06, 0.50)


class _Camera:
    """自定义透视相机：零 z-fighting、精准立体块投影与光照。"""
    def __init__(self, eye, target, scale=1.0, cx=0.5, cy=0.5):
        self.eye = np.asarray(eye, dtype=float)
        self.target = np.asarray(target, dtype=float)
        fwd = self.target - self.eye
        self.fwd = fwd / np.linalg.norm(fwd)
        world_up = np.array([0.0, 0.0, 1.0])
        right = np.cross(self.fwd, world_up)
        self.right = right / np.linalg.norm(right)
        self.up = np.cross(self.right, self.fwd)
        self.d = np.linalg.norm(fwd)
        self.scale = scale
        self.cx = cx
        self.cy = cy

    def project(self, pts):
        """pts: (..., 3) -> sx, sy, depth"""
        rel = pts - self.eye
        depth = np.sum(rel * self.fwd, axis=-1)
        x_cam = np.sum(rel * self.right, axis=-1)
        y_cam = np.sum(rel * self.up, axis=-1)
        factor = self.d / np.maximum(depth, 0.1) * self.scale
        return self.cx + x_cam * factor, self.cy + y_cam * factor, depth


def _render_panel_a(fig, nodes, label_3d, traj, surf_cmap):
    # Panel A 外框与背景渐变（精准对齐原图 x: 0.247..0.835, y: 0.499..0.991）
    bx0, by0, bw, bh = 0.247, 0.499, 0.588, 0.492
    ax = fig.add_axes([bx0, by0, bw, bh])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # 影棚柔和四向背景渐变
    gh, gw = 180, 180
    yy, xx = np.mgrid[0:gh, 0:gw] / float(gh - 1)
    c_tl = _hex_to_rgb("#FCFCFE")
    c_tr = _hex_to_rgb("#E7E5E6")
    c_bl = _hex_to_rgb("#F1F1F1")
    c_br = _hex_to_rgb("#E4E2E3")
    bg = (
        (1 - yy)[..., None] * ((1 - xx)[..., None] * c_tl + xx[..., None] * c_tr)
        + yy[..., None] * ((1 - xx)[..., None] * c_bl + xx[..., None] * c_br)
    )
    if surf_cmap is not None:
        # 换色模式下轻柔呼应背景冷灰，突出彩色曲面
        bg = np.clip(bg * 0.96 + 0.04, 0.0, 1.0)
    ax.imshow(bg, origin="upper", extent=[0, 1, 0, 1], aspect="auto", zorder=0)

    for sp in ax.spines.values():
        sp.set_edgecolor("#333333")
        sp.set_linewidth(1.15)
        sp.set_zorder(20)

    # 透视相机（缩放与视角精准匹配原图：整个雕塑块居中，四周留出充裕洁净影棚留白）
    cam = _Camera(
        eye=(-1.18, -2.18, 1.78),
        target=(0.50, 0.48, 0.22),
        scale=0.50,
        cx=0.505,
        cy=0.395,
    )

    # 软投影地面阴影
    shadow_pts = np.array([
        [-0.03, -0.03, 0.0],
        [1.04, -0.03, 0.0],
        [1.06, 1.01, 0.0],
        [-0.02, 1.01, 0.0],
    ])
    shx, shy, _ = cam.project(shadow_pts)
    ax.fill(shx, shy - 0.010, color="#C8C6C5", alpha=0.28, linewidth=0, zorder=1)
    shadow_pts2 = np.array([
        [0.01, -0.01, 0.0],
        [1.01, -0.01, 0.0],
        [1.02, 0.99, 0.0],
        [0.01, 0.99, 0.0],
    ])
    shx2, shy2, _ = cam.project(shadow_pts2)
    ax.fill(shx2, shy2 - 0.005, color="#ADABA9", alpha=0.22, linewidth=0, zorder=1.2)

    # 构建地形网格
    n = 58
    us = np.linspace(0.0, 1.0, n)
    vs = np.linspace(0.0, 1.0, n)
    U, V = np.meshgrid(us, vs)
    Z = _height_field(U, V)
    verts_3d = np.stack([U, V, Z], axis=-1)
    sx, sy, depth = cam.project(verts_3d)

    # 主光与柔和补光（模拟原图明亮浅白石膏影棚漫射，杜绝死黑阴影）
    light1 = np.array([-0.42, -0.48, 0.77])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([0.62, -0.52, 0.59])
    light2 /= np.linalg.norm(light2)

    polys = []
    fcolors = []
    ecolors = []
    depths = []

    def _shade_color(normal, z_val, is_wall=False, wall_tint=1.0):
        d1 = max(0.0, float(np.dot(normal, light1)))
        d2 = max(0.0, float(np.dot(normal, light2)))
        lum = 0.64 + 0.28 * d1 + 0.14 * d2
        lum = np.clip(lum, 0.56, 0.99)
        if surf_cmap is not None:
            t = np.clip((z_val - 0.06) / 0.44, 0.0, 1.0)
            base = np.array(surf_cmap(t)[:3])
            rgb = base * (0.42 + 0.68 * lum) * wall_tint
        else:
            # 明亮温润石膏浅灰白（精准复刻原图质感）
            base = np.array([0.945, 0.940, 0.935]) if not is_wall else np.array([0.875, 0.870, 0.866])
            ao = 0.90 + 0.10 * np.clip((z_val - 0.06) / 0.44, 0.0, 1.0)
            rgb = base * lum * ao * wall_tint
        return tuple(np.clip(rgb, 0.0, 1.0))

    # 顶面 quads
    for i in range(n - 1):
        for j in range(n - 1):
            p00 = verts_3d[i, j]
            p10 = verts_3d[i, j + 1]
            p11 = verts_3d[i + 1, j + 1]
            p01 = verts_3d[i + 1, j]
            nrm = np.cross(p10 - p00, p01 - p00)
            nl = np.linalg.norm(nrm)
            nrm = nrm / nl if nl > 1e-12 else np.array([0.0, 0.0, 1.0])
            if nrm[2] < 0:
                nrm = -nrm
            zc = 0.25 * (p00[2] + p10[2] + p11[2] + p01[2])
            fc = _shade_color(nrm, zc, is_wall=False)
            poly = [
                (sx[i, j], sy[i, j]),
                (sx[i, j + 1], sy[i, j + 1]),
                (sx[i + 1, j + 1], sy[i + 1, j + 1]),
                (sx[i + 1, j], sy[i + 1, j]),
            ]
            polys.append(poly)
            fcolors.append(fc)
            ecolors.append(fc)
            depths.append(0.25 * (depth[i, j] + depth[i, j + 1] + depth[i + 1, j + 1] + depth[i + 1, j]))

    # 垂直侧壁裙边（front-right: v=0, front-left: u=0, right: u=1, back: v=1）
    def _add_wall_strip(pts_top, wall_nrm, wall_tint=0.95):
        m = len(pts_top)
        pts_bot = pts_top.copy()
        pts_bot[:, 2] = 0.0
        tx, ty, td = cam.project(pts_top)
        bx, by, bd = cam.project(pts_bot)
        for k in range(m - 1):
            zc = 0.5 * (pts_top[k, 2] + pts_top[k + 1, 2]) * 0.65
            fc = _shade_color(wall_nrm, zc, is_wall=True, wall_tint=wall_tint)
            poly = [(tx[k], ty[k]), (tx[k + 1], ty[k + 1]), (bx[k + 1], by[k + 1]), (bx[k], by[k])]
            polys.append(poly)
            fcolors.append(fc)
            ecolors.append(fc)
            depths.append(0.25 * (td[k] + td[k + 1] + bd[k + 1] + bd[k]) - 0.002)

    _add_wall_strip(verts_3d[0, :, :], np.array([0.0, -1.0, 0.0]), wall_tint=0.98)     # front-right (v=0)
    _add_wall_strip(verts_3d[:, 0, :], np.array([-1.0, 0.0, 0.0]), wall_tint=1.02)     # front-left (u=0)
    _add_wall_strip(verts_3d[:, -1, :], np.array([1.0, 0.0, 0.0]), wall_tint=0.92)     # far-right (u=1)
    _add_wall_strip(verts_3d[-1, :, :], np.array([0.0, 1.0, 0.0]), wall_tint=0.90)     # back (v=1)

    order = np.argsort(depths)[::-1]  # 远到近画家算法
    pc = PolyCollection(
        [polys[k] for k in order],
        facecolors=[fcolors[k] for k in order],
        edgecolors=[ecolors[k] for k in order],
        linewidths=0.30,
        antialiased=True,
        zorder=2,
    )
    pc.set_clip_on(True)
    pc.set_clip_path(ax.patch)
    ax.add_collection(pc)

    # 细腻网格线（每 2 格一条，贴合原图石膏刻线风格）
    grid_color = "#787878" if surf_cmap is None else "#222222"
    grid_alpha = 0.36 if surf_cmap is None else 0.28
    for idx in range(0, n, 2):
        ax.plot(sx[idx, :], sy[idx, :], color=grid_color, lw=0.36, alpha=grid_alpha, zorder=3)
        ax.plot(sx[:, idx], sy[:, idx], color=grid_color, lw=0.36, alpha=grid_alpha, zorder=3)

    # 块体轮廓轻描边
    for strip in [
        verts_3d[0, :, :],
        verts_3d[:, 0, :],
        verts_3d[:, -1, :],
    ]:
        px, py, _ = cam.project(strip)
        ax.plot(px, py, color="#8C8C8C", lw=0.45, alpha=0.45, zorder=3.2)

    # 沿 3D 流形生成散点云（每簇模拟状态样本分布）
    rng = np.random.default_rng(42)

    def _proj_uv(u_arr, v_arr, z_off=0.006):
        z_arr = _height_field(u_arr, v_arr) + z_off
        p3 = np.stack([u_arr, v_arr, z_arr], axis=-1)
        px, py, _ = cam.project(p3)
        return px, py

    def _scatter_along(ctrl_pts, n_pts, spread_u, spread_v, color, size=4.2, alpha=0.92):
        ctrl = np.asarray(ctrl_pts, dtype=float)
        ts = rng.uniform(0.0, 1.0, n_pts)
        # 线性分段插值 + 高斯扰动
        seg = np.linspace(0.0, 1.0, len(ctrl))
        uu = np.interp(ts, seg, ctrl[:, 0]) + rng.normal(0, spread_u, n_pts)
        vv = np.interp(ts, seg, ctrl[:, 1]) + rng.normal(0, spread_v, n_pts)
        uu = np.clip(uu, 0.04, 0.96)
        vv = np.clip(vv, 0.04, 0.96)
        px, py = _proj_uv(uu, vv, z_off=0.007)
        ax.scatter(px, py, s=size, c=color, alpha=alpha, edgecolors="none", zorder=4.5)

    # 各状态点云分布
    _scatter_along([(0.66, 0.85), (0.77, 0.83)], 38, 0.022, 0.014, nodes["pro"], size=3.4)
    _scatter_along([(0.49, 0.67), (0.56, 0.66)], 26, 0.019, 0.016, nodes["csc"], size=3.0)
    _scatter_along([(0.54, 0.56), (0.64, 0.58), (0.67, 0.50)], 65, 0.028, 0.022, nodes["rev"], size=3.0)
    _scatter_along([(0.48, 0.62), (0.39, 0.51), (0.32, 0.42)], 85, 0.020, 0.022, nodes["ta"], size=2.8)
    _scatter_along([(0.46, 0.58), (0.38, 0.48), (0.33, 0.39)], 45, 0.016, 0.018, nodes["rev"], size=2.5, alpha=0.72)
    _scatter_along([(0.49, 0.38), (0.60, 0.37), (0.70, 0.34)], 72, 0.026, 0.016, nodes["er"], size=3.2)
    _scatter_along([(0.34, 0.43), (0.29, 0.34), (0.28, 0.27)], 95, 0.024, 0.024, nodes["early"], size=3.0)
    _scatter_along([(0.29, 0.26), (0.35, 0.17), (0.46, 0.11)], 75, 0.018, 0.016, nodes["late"], size=2.8)
    _scatter_along([(0.31, 0.30), (0.42, 0.24), (0.57, 0.16)], 48, 0.020, 0.016, nodes["goblet"], size=2.8)

    # 4 条 3D 主轨迹（严格贴合曲面）
    def _draw_traj(ctrl_pts, color, lw=2.8, z_off=0.012):
        ctrl = np.asarray(ctrl_pts, dtype=float)
        t_fine = np.linspace(0.0, 1.0, 80)
        t_ctrl = np.linspace(0.0, 1.0, len(ctrl))
        uu = np.interp(t_fine, t_ctrl, ctrl[:, 0])
        vv = np.interp(t_fine, t_ctrl, ctrl[:, 1])
        px, py = _proj_uv(uu, vv, z_off=z_off)
        ax.plot(px, py, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=6)

    # 轨迹 1（淡粉）：源态 S -> 前源态 P
    t1_pts = [(0.50, 0.67), (0.59, 0.76), (0.68, 0.84)]
    _draw_traj(t1_pts, traj["t1"], lw=3.0)

    # 轨迹 2（棕灰）：源态 S -> 过渡态 T -> 初级态 E -> 终末态 L
    t2_pts = [(0.50, 0.67), (0.42, 0.56), (0.34, 0.43), (0.29, 0.31), (0.38, 0.13)]
    _draw_traj(t2_pts, traj["t2"], lw=2.8)

    # 轨迹 3（朱橙）：初级态 E -> 支态 G/D
    t3_pts = [(0.29, 0.31), (0.42, 0.25), (0.59, 0.17), (0.68, 0.13)]
    _draw_traj(t3_pts, traj["t3"], lw=3.0)

    # 轨迹 4（翠绿）：源态 S -> 回溯态 R -> 应激态 U
    t4_pts = [(0.50, 0.67), (0.52, 0.55), (0.56, 0.40), (0.71, 0.35)]
    _draw_traj(t4_pts, traj["t4"], lw=2.9)

    # 演化速度黄色箭头（贴合流形方向）
    vel_arrows = [
        ((0.63, 0.77), (0.57, 0.71)),   # proCSC -> CSC
        ((0.50, 0.60), (0.45, 0.53)),   # CSC -> TA
        ((0.39, 0.50), (0.34, 0.43)),   # TA down
        ((0.58, 0.57), (0.52, 0.52)),   # revCSC -> canyon/ER
        ((0.58, 0.37), (0.66, 0.35)),   # ER stress right
        ((0.29, 0.31), (0.28, 0.23)),   # Early -> Late
        ((0.33, 0.22), (0.40, 0.17)),   # toward Late
        ((0.38, 0.27), (0.47, 0.23)),   # toward Goblet
    ]
    for (u1, v1), (u2, v2) in vel_arrows:
        x1, y1 = _proj_uv(np.array(u1), np.array(v1), z_off=0.018)
        x2, y2 = _proj_uv(np.array(u2), np.array(v2), z_off=0.018)
        arr = FancyArrowPatch(
            (float(x1), float(y1)),
            (float(x2), float(y2)),
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            color=traj["vel"],
            linewidth=1.9,
            zorder=7,
            mutation_scale=1.0,
        )
        ax.add_patch(arr)

    # 外部 3D 状态标注 + 灰色引导线（全在 figure 坐标中绘制，确保绝对不越界不重叠）
    def _to_fig(u, v, z_off=0.012):
        px, py = _proj_uv(np.array(u), np.array(v), z_off=z_off)
        return bx0 + float(px) * bw, by0 + float(py) * bh

    f_overlay = fig.add_axes([0, 0, 1, 1], frameon=False)
    f_overlay.set_xlim(0, 1)
    f_overlay.set_ylim(0, 1)
    f_overlay.set_xticks([])
    f_overlay.set_yticks([])

    labels_cfg = [
        ("pro", "前源态 P", (0.71, 0.84), (0.670, 0.946), "center"),
        ("csc", "源态 S", (0.50, 0.67), (0.415, 0.916), "center"),
        ("rev", "回溯态 R", (0.61, 0.56), (0.742, 0.880), "center"),
        ("ta", "过渡态 T", (0.41, 0.53), (0.320, 0.804), "center"),
        ("er", "应激态 U", (0.63, 0.36), (0.754, 0.604), "center"),
        ("early", "初级态 E", (0.30, 0.33), (0.354, 0.566), "center"),
        ("late", "终末态 L", (0.39, 0.13), (0.478, 0.532), "center"),
        ("goblet", "支态 G/D", (0.56, 0.18), (0.658, 0.532), "center"),
    ]
    for key, text, uv_tgt, (lx, ly), ha in labels_cfg:
        tx, ty = _to_fig(uv_tgt[0], uv_tgt[1], z_off=0.014)
        # 引导线端点微微留白，不压文字
        dy = -0.020 if ly > ty else 0.021
        dx = -0.016 if lx > tx + 0.04 else (0.016 if lx < tx - 0.04 else 0.0)
        sx_l = lx + dx
        sy_l = ly + dy
        f_overlay.plot([tx, sx_l], [ty, sy_l], color="#7E7E7E", lw=1.35, solid_capstyle="round", zorder=12)
        f_overlay.text(
            lx, ly, text,
            color=label_3d[key],
            fontsize=11.6,
            fontweight="bold",
            ha=ha, va="center",
            zorder=15,
        )

    # Panel A 左下角图例
    leg_items = [
        ("轨迹 1", traj["t1"], "line"),
        ("轨迹 2", traj["t2"], "line"),
        ("轨迹 3", traj["t3"], "line"),
        ("轨迹 4", traj["t4"], "line"),
        ("演化速度", traj["vel"], "arrow"),
    ]
    ly_start = 0.642
    ly_step = 0.027
    for idx, (lbl, col, kind) in enumerate(leg_items):
        yy = ly_start - idx * ly_step
        f_overlay.text(0.148, yy, lbl, fontsize=10.5, color="#1A1A1A", ha="right", va="center")
        if kind == "line":
            f_overlay.plot([0.160, 0.222], [yy, yy], color=col, lw=2.8, solid_capstyle="round")
        else:
            arr = FancyArrowPatch(
                (0.160, yy), (0.224, yy),
                arrowstyle="-|>,head_length=5.5,head_width=3.2",
                color=col, linewidth=2.0, mutation_scale=1.0, zorder=15,
            )
            f_overlay.add_patch(arr)

    return f_overlay


def _draw_node(ax, x, y, color, r_x=0.021, r_y=None):
    if r_y is None:
        r_y = r_x * 0.850
    # fig 坐标画圆：因 AR=0.850，y 半径需乘以 0.850 才能呈正圆
    from matplotlib.patches import Ellipse
    el = Ellipse((x, y), width=2 * r_x, height=2 * r_y, facecolor=color,
                 edgecolor="#1D1D1D", linewidth=0.95, zorder=10)
    ax.add_patch(el)


def _render_lower_panels(ax, nodes, traj):
    # 两条纵向虚线分隔 B / C / D（严格对齐参考图 0.3586 和 0.7220）
    for xd in (0.3586, 0.7220):
        ax.plot([xd, xd], [0.012, 0.476], color="#B8B8B8", lw=1.1, linestyle=(0, (5, 5)), zorder=2)

    # 面板字母标注 A / B / C / D
    ax.text(0.012, 0.986, "A", fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")
    ax.text(0.012, 0.472, "B", fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")
    ax.text(0.370, 0.472, "C", fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")
    ax.text(0.732, 0.472, "D", fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")

    # 面板标题
    ax.text(0.184, 0.456, "伪时序", fontsize=12.5, color="#111111", ha="center", va="center")
    ax.text(0.540, 0.456, "演化速度", fontsize=12.5, color="#111111", ha="center", va="center")
    ax.text(0.862, 0.456, "势能", fontsize=12.5, color="#111111", ha="center", va="center")

    # ---------------- Panel B：伪时序拓扑图 ----------------
    pos_b = {
        "csc": (0.214, 0.402),
        "ta": (0.132, 0.320),
        "pro": (0.214, 0.320),
        "rev": (0.298, 0.320),
        "early": (0.084, 0.236),
        "goblet": (0.194, 0.236),
        "er": (0.298, 0.236),
        "late": (0.084, 0.154),
    }

    # 边（含轨迹 2 与 3 平行共线细节）
    edges_b = [
        ("csc", "pro", traj["t1"], 3.0, (0.0, 0.0)),
        ("csc", "ta", traj["t2"], 3.0, (-0.004, 0.002)),
        ("csc", "ta", traj["t3"], 2.3, (0.004, -0.002)),
        ("csc", "rev", traj["t4"], 3.0, (0.0, 0.0)),
        ("ta", "early", traj["t2"], 3.0, (0.0, 0.0)),
        ("ta", "goblet", traj["t3"], 3.0, (0.0, 0.0)),
        ("early", "late", traj["t2"], 3.0, (0.0, 0.0)),
        ("rev", "er", traj["t4"], 3.0, (0.0, 0.0)),
    ]
    for u, v, col, lw, (ox, oy) in edges_b:
        x1, y1 = pos_b[u]
        x2, y2 = pos_b[v]
        ax.plot([x1 + ox, x2 + ox], [y1 + oy, y2 + oy], color=col, lw=lw, solid_capstyle="round", zorder=5)

    for k, (x, y) in pos_b.items():
        _draw_node(ax, x, y, nodes[k], r_x=0.0185)

    # Panel B 标签与伪时序数值（拉宽横距，充裕留白零挤压）
    ax.text(0.186, 0.411, "源态 S", fontsize=9.6, color="#1A1A1A", ha="right", va="center")
    ax.text(0.174, 0.391, "0", fontsize=10.0, fontweight="bold", color="#111111", ha="right", va="center")

    ax.text(0.106, 0.326, "过渡态 T", fontsize=9.4, color="#1A1A1A", ha="right", va="center")
    ax.text(0.102, 0.305, "0.33", fontsize=9.6, fontweight="bold", color=traj["t2"], ha="right", va="center")
    ax.text(0.173, 0.320, "0.5", fontsize=9.0, fontweight="bold", color=traj["t3"], ha="center", va="center")

    ax.text(0.214, 0.289, "前源态 P", fontsize=9.4, color="#1A1A1A", ha="center", va="center")
    ax.text(0.246, 0.320, "1", fontsize=9.4, fontweight="bold", color=_darken(traj["t1"], 0.85), ha="center", va="center")

    ax.text(0.321, 0.329, "回溯态 R", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    ax.text(0.322, 0.307, "0.5", fontsize=9.5, fontweight="bold", color=traj["t4"], ha="left", va="center")

    ax.text(0.058, 0.242, "初级态 E", fontsize=9.4, color="#1A1A1A", ha="right", va="center")
    ax.text(0.056, 0.220, "0.67", fontsize=9.6, fontweight="bold", color=traj["t2"], ha="right", va="center")

    ax.text(0.194, 0.201, "支态 G/D", fontsize=9.4, color="#1A1A1A", ha="center", va="center")
    ax.text(0.194, 0.179, "1", fontsize=9.8, fontweight="bold", color=traj["t3"], ha="center", va="center")

    ax.text(0.298, 0.201, "应激态 U", fontsize=9.4, color="#1A1A1A", ha="center", va="center")
    ax.text(0.298, 0.179, "1", fontsize=9.8, fontweight="bold", color=traj["t4"], ha="center", va="center")

    ax.text(0.084, 0.119, "终末态 L", fontsize=9.4, color="#1A1A1A", ha="center", va="center")
    ax.text(0.084, 0.097, "1", fontsize=9.8, fontweight="bold", color=traj["t2"], ha="center", va="center")

    # ---------------- Panel C：演化速度有向树 ----------------
    pos_c = {
        "pro": (0.568, 0.402),
        "csc": (0.496, 0.320),
        "rev": (0.640, 0.320),
        "ta": (0.496, 0.236),
        "er": (0.640, 0.236),
        "early": (0.448, 0.154),
        "goblet": (0.546, 0.154),
        "late": (0.448, 0.078),
    }

    def _arrow_node(u, v, shrink_a=21, shrink_b=21):
        arr = FancyArrowPatch(
            pos_c[u], pos_c[v],
            arrowstyle="-|>,head_length=5.5,head_width=3.6",
            color="#111111", linewidth=1.35,
            shrinkA=shrink_a, shrinkB=shrink_b,
            zorder=5,
        )
        ax.add_patch(arr)

    _arrow_node("pro", "csc", 19, 19)
    _arrow_node("pro", "rev", 19, 19)
    _arrow_node("csc", "ta", 19, 19)
    _arrow_node("rev", "er", 19, 19)
    _arrow_node("ta", "early", 19, 19)
    _arrow_node("ta", "goblet", 19, 19)
    _arrow_node("early", "late", 19, 19)

    for k, (x, y) in pos_c.items():
        _draw_node(ax, x, y, nodes[k], r_x=0.020)

    ax.text(0.540, 0.402, "前源态 P", fontsize=9.8, color="#1A1A1A", ha="right", va="center")
    ax.text(0.468, 0.320, "源态 S", fontsize=9.8, color="#1A1A1A", ha="right", va="center")
    ax.text(0.668, 0.320, "回溯态 R", fontsize=9.8, color="#1A1A1A", ha="left", va="center")
    ax.text(0.468, 0.236, "过渡态 T", fontsize=9.8, color="#1A1A1A", ha="right", va="center")
    ax.text(0.668, 0.236, "应激态 U", fontsize=9.8, color="#1A1A1A", ha="left", va="center")
    ax.text(0.420, 0.154, "初级态 E", fontsize=9.8, color="#1A1A1A", ha="right", va="center")
    ax.text(0.574, 0.154, "支态 G/D", fontsize=9.8, color="#1A1A1A", ha="left", va="center")
    ax.text(0.420, 0.078, "终末态 L", fontsize=9.8, color="#1A1A1A", ha="right", va="center")

    # ---------------- Panel D：势能排序 ----------------
    ax_x = 0.786
    y_top, y_bot = 0.406, 0.078
    ax.plot([ax_x, ax_x], [y_bot, y_top], color="#222222", lw=0.95, zorder=4)
    ax.plot([ax_x - 0.014, ax_x + 0.014], [y_top, y_top], color="#222222", lw=0.95, zorder=4)
    ax.plot([ax_x - 0.014, ax_x + 0.014], [y_bot, y_bot], color="#222222", lw=0.95, zorder=4)
    ax.text(ax_x - 0.022, y_top, "最大", fontsize=10.5, color="#1A1A1A", ha="right", va="center")
    ax.text(ax_x - 0.022, y_bot, "0", fontsize=10.5, color="#1A1A1A", ha="right", va="center")

    pot_stack = [
        ("pro", "前源态 P", 0.402),
        ("csc", "源态 S", 0.348),
        ("rev", "回溯态 R", 0.294),
        ("ta", "过渡态 T", 0.240),
        ("er", "应激态 U", 0.186),
        ("early", "初级态 E", 0.132),
    ]
    for k, lbl, py in pot_stack:
        _draw_node(ax, 0.870, py, nodes[k], r_x=0.020)
        ax.text(0.908, py, lbl, fontsize=10.0, color="#1A1A1A", ha="left", va="center")

    # 底部 0 势能两态并列
    _draw_node(ax, 0.834, y_bot, nodes["late"], r_x=0.020)
    ax.text(0.834, y_bot - 0.036, "终末态 L", fontsize=9.8, color="#1A1A1A", ha="center", va="center")
    _draw_node(ax, 0.916, y_bot, nodes["goblet"], r_x=0.020)
    ax.text(0.916, y_bot - 0.036, "支态 G/D", fontsize=9.8, color="#1A1A1A", ha="center", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    nodes, label_3d, traj, surf_cmap, _ = _resolve_theme()

    # 精准纵横比 8.5 / 10.0 = 0.850（对齐原图 2766x3253）
    fig = plt.figure(figsize=(8.5, 10.0), facecolor="#FFFFFF")
    # 铺满画布的微边白色锚框，防止 tight 裁剪改变纵横比
    anchor = fig.add_axes([0, 0, 1, 1], frameon=False)
    anchor.set_xlim(0, 1)
    anchor.set_ylim(0, 1)
    anchor.set_xticks([])
    anchor.set_yticks([])
    anchor.add_patch(Rectangle((0, 0), 1, 1, facecolor="#FFFFFF", edgecolor="none", zorder=-5))

    f_overlay = _render_panel_a(fig, nodes, label_3d, traj, surf_cmap)
    _render_lower_panels(f_overlay, nodes, traj)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
