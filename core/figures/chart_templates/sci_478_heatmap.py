# -*- coding: utf-8 -*-
"""1:1 复刻: 交错磁性晶体能带与布里渊区图 (d00478, Nature style)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import (
    FancyArrowPatch,
    Polygon,
    Rectangle,
    Circle,
)
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _get_colors_and_cmap():
    recolor = _is_recolor_mode()
    if os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        # 精确采样自参考图的红-白-蓝发散色图
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "altermag_rwb",
            [
                (0.00, "#10163B"),
                (0.12, "#212C62"),
                (0.30, "#1E56A6"),
                (0.43, "#7FA7D8"),
                (0.50, "#FEFBFA"),
                (0.57, "#F09090"),
                (0.70, "#EE2D2D"),
                (0.88, "#961A1D"),
                (1.00, "#550709"),
            ],
        )

    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = get_palette("auto")
        c_mn = pal[3] if len(pal) > 3 else pal[0]
        c_oct_b = pal[0]
        c_oct_a = pal[1] if len(pal) > 1 else pal[0]
        c_bz_plane = pal[2] if len(pal) > 2 else pal[0]
        c_curve_pos = cmap(0.86)
        c_curve_neg = cmap(0.16)
        c_bz_pos = cmap(0.82)
        c_bz_neg = cmap(0.20)
        c_band_dark = pal[4] if len(pal) > 4 else "#27262E"
        c_te_dark = "#182430"
        c_te_light = "#8CA2AA"
    else:
        c_mn = "#8D288F"
        c_oct_b = "#FAC7C8"
        c_oct_a = "#C9C9E5"
        c_bz_plane = "#77727B"
        c_curve_pos = "#DC2424"
        c_curve_neg = "#1D56AC"
        c_bz_pos = "#DC2626"
        c_bz_neg = "#1E4EB5"
        c_band_dark = "#27262E"
        c_te_dark = "#0F0F14"
        c_te_light = "#969A9D"

    return {
        "recolor": recolor,
        "cmap": cmap,
        "mn": c_mn,
        "oct_b": c_oct_b,
        "oct_a": c_oct_a,
        "bz_plane": c_bz_plane,
        "pos": c_curve_pos,
        "neg": c_curve_neg,
        "bz_pos": c_bz_pos,
        "bz_neg": c_bz_neg,
        "band_dark": c_band_dark,
        "te_dark": c_te_dark,
        "te_light": c_te_light,
    }


def _make_sphere_rgba(hex_color, size=96, light_dir=(-0.38, 0.42, 0.82), shininess=28.0, spec_strength=0.68, rim=0.14):
    """生成带 Phong 光照与抗锯齿边缘的 3D 球体 RGBA 图像。"""
    base = np.array(mcolors.to_rgb(hex_color), dtype=float)
    lin = np.linspace(-1.0, 1.0, size)
    yy, xx = np.meshgrid(lin[::-1], lin, indexing="ij")
    r2 = xx * xx + yy * yy
    r = np.sqrt(r2)
    alpha = np.clip((1.0 - r) / (2.5 / size), 0.0, 1.0)
    zz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

    L = np.array(light_dir, dtype=float)
    L /= np.linalg.norm(L)
    ndotl = np.clip(xx * L[0] + yy * L[1] + zz * L[2], 0.0, 1.0)

    # 半角向量 H (视线 V = (0, 0, 1))
    H = L + np.array([0.0, 0.0, 1.0])
    H /= np.linalg.norm(H)
    ndoth = np.clip(xx * H[0] + yy * H[1] + zz * H[2], 0.0, 1.0)
    spec = spec_strength * (ndoth ** shininess)

    # 边缘微压暗增强球体感
    ambient = 0.24
    diffuse = 0.82 * ndotl
    fresnel_dark = 1.0 - rim * ((1.0 - zz) ** 2.2)

    rgb = base[None, None, :] * ((ambient + diffuse) * fresnel_dark)[:, :, None] + spec[:, :, None]
    rgb = np.clip(rgb, 0.0, 1.0)

    # 黑色球体稍微保留清晰暗灰轮廓高光
    rgba = np.zeros((size, size, 4), dtype=float)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def _draw_sphere(ax, cx, cy, radius, rgba, zorder=10):
    ax.imshow(
        rgba,
        extent=[cx - radius, cx + radius, cy - radius, cy + radius],
        origin="upper",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_colored_line(ax, x, y, s, cmap, lw=1.45, alpha=0.95, zorder=3):
    """使用 LineCollection 按自旋期望值 s in [-1, 1] 渐变着色曲线。"""
    pts = np.array([x, y]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    s_mid = 0.5 * (s[:-1] + s[1:])
    norm = mcolors.Normalize(vmin=-1.0, vmax=1.0)
    lc = LineCollection(segs, cmap=cmap, norm=norm, linewidths=lw, alpha=alpha, capstyle="round", zorder=zorder)
    lc.set_array(s_mid)
    ax.add_collection(lc)


def _proj_3d(pts, azim_deg=-26.0, elev_deg=24.0):
    """简洁正交 3D 投影: z 向上, 返回 (u, v, depth)。"""
    az = np.deg2rad(azim_deg)
    el = np.deg2rad(elev_deg)
    x, y, z = pts[..., 0], pts[..., 1], pts[..., 2]
    # 绕 z 轴旋转 azim，再绕水平轴仰视 elev
    xr = x * np.cos(az) - y * np.sin(az)
    yr = x * np.sin(az) + y * np.cos(az)
    u = xr
    v = yr * np.sin(el) + z * np.cos(el)
    depth = -yr * np.cos(el) + z * np.sin(el)
    return u, v, depth


def _draw_hex_bz_a(ax, pal):
    """绘制面板 a 下方带三个竖直节面及水平节面的六棱柱布里渊区。"""
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.26, 1.24)
    ax.set_aspect("equal")
    ax.axis("off")

    R = 1.05
    H = 0.80
    # 顶/底六边形顶点 (左/右顶点对应 -K / K)
    angles = np.deg2rad([0, 60, 120, 180, 240, 300])
    top = np.column_stack([R * np.cos(angles), R * np.sin(angles), np.full(6, H)])
    bot = np.column_stack([R * np.cos(angles), R * np.sin(angles), np.full(6, -H)])
    mid = np.column_stack([R * np.cos(angles), R * np.sin(angles), np.zeros(6)])

    az, el = 0.0, 23.0

    def P(arr):
        u, v, d = _proj_3d(arr, azim_deg=az, elev_deg=el)
        return np.column_stack([u, v]), d

    top2, _ = P(top)
    bot2, _ = P(bot)
    mid2, _ = P(mid)

    # 先画背面底棱与外轮廓极浅填充
    shell_color = "#EAEBEB" if not pal["recolor"] else mcolors.to_hex(pal["bz_plane"])
    shell_alpha = 0.42 if not pal["recolor"] else 0.14
    edge_color = "#D0CAD3" if not pal["recolor"] else "#9E98A4"

    # 背面三个侧面
    back_faces = [(0, 1), (1, 2), (2, 3)]
    for i, j in back_faces:
        poly = np.array([bot2[i], bot2[j], top2[j], top2[i]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.75, alpha=shell_alpha, zorder=1))

    # 三个竖直节面 (穿过对角顶点 0-3, 1-4, 2-5) — 形成标志性的交叉灰面
    plane_col = pal["bz_plane"]
    for i, j, alp in [(0, 3, 0.28), (1, 4, 0.34), (2, 5, 0.34)]:
        poly = np.array([bot2[i], bot2[j], top2[j], top2[i]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=plane_col, edgecolor="none", alpha=alp, zorder=2))

    # 水平节面 (k_z = 0)
    ax.add_patch(Polygon(mid2, closed=True, facecolor=plane_col, edgecolor="none", alpha=0.30, zorder=3))

    # 前面三个侧面 (半透明外罩)
    front_faces = [(3, 4), (4, 5), (5, 0)]
    for i, j in front_faces:
        poly = np.array([bot2[i], bot2[j], top2[j], top2[i]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.75, alpha=0.22, zorder=4))

    # 顶面
    ax.add_patch(Polygon(top2, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.8, alpha=0.25, zorder=5))

    # -K -- Gamma -- K 粗黑线
    p_mK, _ = P(np.array([[-R, 0.0, 0.0]]))
    p_pK, _ = P(np.array([[R, 0.0, 0.0]]))
    p_G, _ = P(np.array([[0.0, 0.0, 0.0]]))
    ax.plot([p_mK[0, 0], p_pK[0, 0]], [p_mK[0, 1], p_pK[0, 1]], color="#1F1F24", lw=1.6, zorder=6)

    ax.text(p_mK[0, 0] - 0.06, p_mK[0, 1], r"$-\mathbf{K}$", fontsize=10.5, ha="right", va="center", color="#1A1A1F", zorder=7)
    ax.text(p_pK[0, 0] + 0.06, p_pK[0, 1], r"$\mathbf{K}$", fontsize=10.5, ha="left", va="center", color="#1A1A1F", zorder=7)
    ax.text(p_G[0, 0], p_G[0, 1] - 0.14, r"$\Gamma$", fontsize=11.0, ha="center", va="top", color="#1A1A1F", zorder=7)


def _draw_hex_bz_b(ax, pal):
    """绘制面板 b 下方带红/蓝反号竖直截面的六棱柱布里渊区。"""
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.26, 1.24)
    ax.set_aspect("equal")
    ax.axis("off")

    R = 1.05
    H = 0.80
    # 旋转角度使 -M -> M 截面呈微微倾斜的透视感
    angles = np.deg2rad([0, 60, 120, 180, 240, 300])
    top = np.column_stack([R * np.cos(angles), R * np.sin(angles), np.full(6, H)])
    bot = np.column_stack([R * np.cos(angles), R * np.sin(angles), np.full(6, -H)])

    az, el = -24.0, 23.0

    def P(arr):
        u, v, d = _proj_3d(arr, azim_deg=az, elev_deg=el)
        return np.column_stack([u, v]), d

    top2, _ = P(top)
    bot2, _ = P(bot)

    shell_color = "#EAEBEB" if not pal["recolor"] else "#E2E4E8"
    edge_color = "#D0CAD3"

    # 背面侧面
    for i, j in [(0, 1), (1, 2), (2, 3)]:
        poly = np.array([bot2[i], bot2[j], top2[j], top2[i]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.75, alpha=0.42, zorder=1))

    # M 点位于相对两面的中点 (法向角 30° -> 在 az=-24° 视角下向右上倾斜)
    m_dir = np.array([np.cos(np.deg2rad(30.0)), np.sin(np.deg2rad(30.0)), 0.0])
    m_dist = R * np.cos(np.deg2rad(30.0))
    kz_band = 0.37  # k_z = +-0.35 A^-1 对应水平截面带

    p_mM = -m_dist * m_dir
    p_pM = +m_dist * m_dir
    p_G = np.zeros(3)

    # 平面四象限: 上左蓝 / 上右红 / 下左红 / 下右蓝 (与参考图 1:1 符号分布一致)
    quads = [
        (np.array([p_mM, p_G, p_G + [0, 0, kz_band], p_mM + [0, 0, kz_band]]), pal["bz_neg"], 0.40),
        (np.array([p_G, p_pM, p_pM + [0, 0, kz_band], p_G + [0, 0, kz_band]]), pal["bz_pos"], 0.40),
        (np.array([p_mM - [0, 0, kz_band], p_G - [0, 0, kz_band], p_G, p_mM]), pal["bz_pos"], 0.36),
        (np.array([p_G - [0, 0, kz_band], p_pM - [0, 0, kz_band], p_pM, p_G]), pal["bz_neg"], 0.36),
    ]
    for q3, col, alp in quads:
        q2, _ = P(q3)
        ax.add_patch(Polygon(q2, closed=True, facecolor=col, edgecolor="none", alpha=alp, zorder=2.5))

    # 前面侧面半透明覆盖
    for i, j in [(3, 4), (4, 5), (5, 0)]:
        poly = np.array([bot2[i], bot2[j], top2[j], top2[i]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.75, alpha=0.22, zorder=4))

    ax.add_patch(Polygon(top2, closed=True, facecolor=shell_color, edgecolor=edge_color, lw=0.8, alpha=0.24, zorder=5))

    # -M -- Gamma -- M (k_z = 0, 黑线)
    pm, _ = P(np.array([p_mM, p_pM, p_G]))
    ax.plot([pm[0, 0], pm[1, 0]], [pm[0, 1], pm[1, 1]], color="#1B1B20", lw=1.65, zorder=6)

    # -Mbar -- Gammabar -- Mbar (k_z = +0.35, 蓝/红分段细线)
    pb_l, _ = P(np.array([p_mM + [0, 0, kz_band], p_G + [0, 0, kz_band]]))
    pb_r, _ = P(np.array([p_G + [0, 0, kz_band], p_pM + [0, 0, kz_band]]))
    ax.plot(pb_l[:, 0], pb_l[:, 1], color=pal["bz_neg"], lw=1.45, alpha=0.88, zorder=6)
    ax.plot(pb_r[:, 0], pb_r[:, 1], color=pal["bz_pos"], lw=1.45, alpha=0.88, zorder=6)

    # 标注
    ax.text(pm[0, 0] - 0.05, pm[0, 1] - 0.04, r"$-\mathbf{M}$", fontsize=10.2, ha="right", va="top", color="#1A1A1F", zorder=7)
    ax.text(pm[1, 0] + 0.06, pm[1, 1] + 0.01, r"$\mathbf{M}$", fontsize=10.2, ha="left", va="center", color="#1A1A1F", zorder=7)
    ax.text(pm[2, 0] + 0.01, pm[2, 1] - 0.14, r"$\Gamma$", fontsize=10.5, ha="center", va="top", color="#1A1A1F", zorder=7)

    ax.text(pb_l[0, 0] - 0.05, pb_l[0, 1] + 0.04, r"$-\bar{\mathbf{M}}$", fontsize=10.2, ha="right", va="center", color="#1A1A1F", zorder=7)
    ax.text(pb_r[1, 0] + 0.04, pb_r[1, 1] + 0.08, r"$\bar{\mathbf{M}}$", fontsize=10.2, ha="center", va="bottom", color="#1A1A1F", zorder=7)
    ax.text(pb_l[1, 0] - 0.02, pb_l[1, 1] + 0.07, r"$\bar{\Gamma}$", fontsize=10.5, ha="center", va="bottom", color="#1A1A1F", zorder=7)


def _draw_k_triad(ax):
    """面板 a 与 b 下方布里渊区之间的三维动量坐标轴 (k_x, k_y, k_z)。"""
    ax.set_xlim(-0.35, 1.30)
    ax.set_ylim(-0.35, 1.35)
    ax.set_aspect("equal")
    ax.axis("off")

    origin = (0.10, 0.12)
    kw = dict(arrowstyle="-|>", mutation_scale=9.5, lw=1.15, color="#1D1D22", shrinkA=0, shrinkB=0)
    ax.add_patch(FancyArrowPatch(origin, (0.10, 0.96), **kw))
    ax.add_patch(FancyArrowPatch(origin, (0.90, 0.12), **kw))
    ax.add_patch(FancyArrowPatch(origin, (0.34, 0.62), **kw))

    ax.text(0.10, 1.03, r"$k_z$", fontsize=11.0, ha="center", va="bottom", color="#1A1A1F")
    ax.text(0.95, 0.12, r"$k_x$", fontsize=11.0, ha="left", va="center", color="#1A1A1F")
    ax.text(0.39, 0.60, r"$k_y$", fontsize=11.0, ha="left", va="center", color="#1A1A1F")


def _draw_crystal_arrow(ax, x0, y0, dx, dy, color="#111116", lw=3.0, head_w=0.145, head_l=0.16, zorder=18):
    """绘制晶体结构中的短粗磁矩箭头。"""
    ux = dx / max(np.hypot(dx, dy), 1e-9)
    uy = dy / max(np.hypot(dx, dy), 1e-9)
    px, py = -uy, ux
    x_shaft_end = x0 + dx - ux * head_l
    y_shaft_end = y0 + dy - uy * head_l
    sw = lw * 0.017
    verts = [
        (x0 + px * sw, y0 + py * sw),
        (x_shaft_end + px * sw, y_shaft_end + py * sw),
        (x_shaft_end + px * (head_w * 0.5), y_shaft_end + py * (head_w * 0.5)),
        (x0 + dx, y0 + dy),
        (x_shaft_end - px * (head_w * 0.5), y_shaft_end - py * (head_w * 0.5)),
        (x_shaft_end - px * sw, y_shaft_end - py * sw),
        (x0 - px * sw, y0 - py * sw),
    ]
    ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=zorder))


def _draw_panel_c(ax, pal):
    """绘制 MnTe 晶体结构侧视图 (沿 x 轴看, z 向上, y 向左)。"""
    ax.set_xlim(-2.05, 1.85)
    ax.set_ylim(-0.35, 3.35)
    ax.set_aspect("equal")
    ax.axis("off")

    rgba_mn = _make_sphere_rgba(pal["mn"], size=96, light_dir=(-0.38, 0.45, 0.81), shininess=26, spec_strength=0.72)
    rgba_blk = _make_sphere_rgba(pal["te_dark"], size=96, light_dir=(-0.32, 0.48, 0.81), shininess=38, spec_strength=0.80, rim=0.05)
    rgba_gry = _make_sphere_rgba(pal["te_light"], size=96, light_dir=(-0.35, 0.45, 0.82), shininess=22, spec_strength=0.68, rim=0.18)

    r_mn = 0.155
    r_te = 0.150

    # 3 列 x 4 行 Mn 原子坐标 (晶格常数归一化: 间距 dx=1.02, dy=0.95)
    cols = [-1.02, 0.0, 1.02]
    rows_z = [0.0, 0.95, 1.90, 2.85]
    # 磁矩方向: 底行向左, 第三行(A)向右, 第二行(B)向左, 顶行向右
    row_dir = [-1.0, +1.0, -1.0, +1.0]

    # 八面体 A (蓝, z 在 0.475..1.425) 与 八面体 B (红, z 在 1.425..2.375) 顶点
    z_bot = 0.475
    z_mid = 1.425
    z_top = 2.375
    # 略带倾角投影 (与参考图几何 1:1 吻合)
    te_bot_l = (-0.61, z_bot)
    te_bot_r = (+0.39, z_bot)
    te_mid_l = (-0.43, z_mid)
    te_mid_r = (+0.62, z_mid)
    te_top_l = (-0.61, z_top)
    te_top_r = (+0.39, z_top)

    # 先画八面体 A 与 B 半透明色面 (位于 Mn 球后面/周围)
    poly_a = [te_bot_l, te_bot_r, te_mid_r, te_mid_l]
    poly_b = [te_mid_l, te_mid_r, te_top_r, te_top_l]
    ax.add_patch(Polygon(poly_a, closed=True, facecolor=pal["oct_a"], edgecolor="none", alpha=0.86, zorder=3))
    ax.add_patch(Polygon(poly_b, closed=True, facecolor=pal["oct_b"], edgecolor="none", alpha=0.88, zorder=3))

    # 八面体 A 内部背棱 (黑)
    ax.plot([te_mid_l[0], te_bot_r[0]], [te_mid_l[1], te_bot_r[1]], color="#1B1B20", lw=1.7, zorder=4.5)

    # 绘制所有 12 个 Mn 原子及自旋箭头
    for ri, z in enumerate(rows_z):
        sgn = row_dir[ri]
        for ci, x in enumerate(cols):
            # 位于 A/B 内部的 Mn 稍微放在色面与前棱之间
            if ci == 1 and ri in (1, 2):
                z_s = 7.5 if ri == 2 else 7.5
            else:
                z_s = 8.0
            _draw_sphere(ax, x, z, r_mn, rgba_mn, zorder=z_s)
            # 磁矩短粗箭头
            ax_len = 0.39
            if sgn > 0:
                ax_x0 = x - 0.02
                arrow_col = "#141418"
                if ci == 1 and ri == 1:
                    arrow_col = "#1D1B3B" if not pal["recolor"] else "#111116"
                _draw_crystal_arrow(ax, ax_x0, z, ax_len, 0.0, color=arrow_col, lw=2.35, head_w=0.165, head_l=0.155, zorder=z_s + 4)
            else:
                ax_x0 = x + 0.02
                _draw_crystal_arrow(ax, ax_x0, z, -ax_len, 0.0, color="#141418", lw=2.35, head_w=0.165, head_l=0.155, zorder=z_s + 4)

    # 绘制八面体外轮廓棱 (A/B 侧边与上下边)
    # 黑色外边: 顶边、底边、左侧边
    for p1, p2, col, lw, zo in [
        (te_bot_l, te_bot_r, "#18181D", 1.85, 13),
        (te_bot_l, te_mid_l, "#18181D", 1.85, 13),
        (te_bot_r, te_mid_r, "#18181D", 1.85, 13),
        (te_mid_l, te_mid_r, "#7A7D80", 2.1, 13.2),
        (te_mid_l, te_top_l, "#18181D", 1.85, 13),
        (te_mid_r, te_top_r, "#18181D", 1.85, 13),
        (te_top_l, te_top_r, "#18181D", 1.85, 13),
        # B 前棱: 中左银 -> 顶右黑 (参考图显著对角棱)
        (te_mid_l, te_top_r, "#18181D", 1.85, 14),
    ]:
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, lw=lw, solid_capstyle="round", zorder=zo)

    # 绘制 6 个 Te 球体 (在棱之上)
    for pt in (te_bot_l, te_bot_r, te_top_l, te_top_r):
        _draw_sphere(ax, pt[0], pt[1], r_te, rgba_blk, zorder=15)
    for pt in (te_mid_l, te_mid_r):
        _draw_sphere(ax, pt[0], pt[1], r_te, rgba_gry, zorder=15)

    # 晶胞黑框 (左缘穿过中间列 Mn, 右缘穿过右列 Mn, 上下穿过第 1/3 行 Mn)
    uc_rect = Rectangle(
        (0.0, 0.95), 1.02, 1.90,
        fill=False, edgecolor="#141418", linewidth=1.35, zorder=17,
    )
    ax.add_patch(uc_rect)

    # 八面体标签 A / B (清晰避开中心紫色 Mn 球体)
    ax.text(-0.26, 0.87, "A", fontsize=11.5, fontweight="normal", ha="center", va="center", color="#18181D", zorder=20)
    ax.text(-0.26, 2.13, "B", fontsize=11.5, fontweight="normal", ha="center", va="center", color="#18181D", zorder=20)

    # 左下坐标系: z 向上, y 向左, x 垂直纸面向外 (圆圈带点)
    ox, oy = -1.32, 0.56
    arr_kw = dict(arrowstyle="-|>", mutation_scale=8.5, lw=1.05, color="#1B1B20", shrinkA=0, shrinkB=0)
    ax.add_patch(FancyArrowPatch((ox, oy), (ox, oy + 0.55), **arr_kw, zorder=18))
    ax.add_patch(FancyArrowPatch((ox, oy), (ox - 0.52, oy), **arr_kw, zorder=18))
    ax.add_patch(Circle((ox, oy), 0.048, facecolor="#FFFFFF", edgecolor="#1B1B20", lw=1.0, zorder=19))
    ax.add_patch(Circle((ox, oy), 0.015, facecolor="#1B1B20", edgecolor="none", zorder=20))
    ax.text(ox, oy + 0.62, r"$z$", fontsize=11.0, ha="center", va="bottom", color="#1A1A1F")
    ax.text(ox - 0.58, oy, r"$y$", fontsize=11.0, ha="right", va="center", color="#1A1A1F")
    ax.text(ox + 0.09, oy - 0.05, r"$x$", fontsize=11.0, ha="left", va="center", color="#1A1A1F")


def _draw_panel_c_legend(ax, pal):
    """面板 c 右侧原子图例 (Mn / Te 黑 / Te 灰)。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    rgba_mn = _make_sphere_rgba(pal["mn"], size=96, light_dir=(-0.38, 0.45, 0.81), shininess=26, spec_strength=0.72)
    rgba_blk = _make_sphere_rgba(pal["te_dark"], size=96, light_dir=(-0.32, 0.48, 0.81), shininess=38, spec_strength=0.80, rim=0.05)
    rgba_gry = _make_sphere_rgba(pal["te_light"], size=96, light_dir=(-0.35, 0.45, 0.82), shininess=22, spec_strength=0.68, rim=0.18)

    items = [
        (0.84, rgba_mn, "Mn"),
        (0.54, rgba_blk, "Te"),
        (0.24, rgba_gry, "Te"),
    ]
    for y, rgba, label in items:
        _draw_sphere(ax, 0.25, y, 0.135, rgba, zorder=5)
        ax.text(0.49, y, label, fontsize=11.8, ha="left", va="center", color="#1A1A1F")


def _draw_octahedron_top(ax, cx, cy, R, front_is_silver, face_color, mn_rgba, te_blk_rgba, te_gry_rgba, arrow_dir, label_text, pal):
    """绘制面板 d 中的单个八面体俯视图 (A 或 B)。"""
    # 六个顶点: 相隔 60°, 前三角与后三角交错 60°
    if front_is_silver:
        # A: 银灰三角在前 (顶点在 0°=+y右, 120°=左上, 240°=左下)
        ang_front = np.deg2rad([0, 120, 240])
        ang_back = np.deg2rad([60, 180, 300])
        rgba_front, rgba_back = te_gry_rgba, te_blk_rgba
        edge_front_fill = "#DADCDD" if not pal["recolor"] else "#C8D6DC"
        edge_front_out = "#202026"
        edge_back_col = "#18181E"
    else:
        # B: 黑色三角在前 (顶点在 60°=右上, 180°=左, 300°=右下)
        ang_front = np.deg2rad([60, 180, 300])
        ang_back = np.deg2rad([0, 120, 240])
        rgba_front, rgba_back = te_blk_rgba, te_gry_rgba
        edge_front_fill = "#18181E"
        edge_front_out = "#0F0F14"
        edge_back_col = "#6E7074"

    pts_f = np.column_stack([cx + R * np.cos(ang_front), cy + R * np.sin(ang_front)])
    pts_b = np.column_stack([cx + R * np.cos(ang_back), cy + R * np.sin(ang_back)])

    # 顺序排列成六边形外轮廓填充半透明底色
    ang_hex = np.deg2rad([0, 60, 120, 180, 240, 300])
    pts_hex = np.column_stack([cx + R * np.cos(ang_hex), cy + R * np.sin(ang_hex)])
    ax.add_patch(Polygon(pts_hex, closed=True, facecolor=face_color, edgecolor="none", alpha=0.88, zorder=2))

    # 外围 6 条侧棱
    for i in range(6):
        p1, p2 = pts_hex[i], pts_hex[(i + 1) % 6]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#1B1B22", lw=1.15, zorder=3)

    # 后三角面棱
    for i in range(3):
        p1, p2 = pts_b[i], pts_b[(i + 1) % 3]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=edge_back_col, lw=2.1, zorder=3.5)

    # 后层 3 个 Te 球体
    r_te = R * 0.225
    for p in pts_b:
        _draw_sphere(ax, p[0], p[1], r_te, rgba_back, zorder=4.5)

    # 中心 Mn 球体 + 灰色磁矩箭头 (透过半透明色面显得柔雅)
    r_mn = R * 0.225
    _draw_sphere(ax, cx, cy, r_mn, mn_rgba, zorder=5.2)
    # 淡化一层八面体色面模拟透明盖板
    ax.add_patch(Polygon(pts_f, closed=True, facecolor=face_color, edgecolor="none", alpha=0.22, zorder=6.0))
    # 灰/深灰磁矩箭头 (A 向右, B 向左)
    ax_len = R * 0.56 * arrow_dir
    _draw_crystal_arrow(ax, cx, cy, ax_len, 0.0, color="#6D6B73" if not pal["recolor"] else "#4B4E58", lw=2.4, head_w=R * 0.21, head_l=R * 0.22, zorder=6.5)

    # 前三角粗棱 (双线描边体现立体圆棒质感)
    for i in range(3):
        p1, p2 = pts_f[i], pts_f[(i + 1) % 3]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=edge_front_out, lw=3.5, solid_capstyle="round", zorder=7.0)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=edge_front_fill, lw=1.6, solid_capstyle="round", zorder=7.2)

    # 前层 3 个 Te 球体
    for p in pts_f:
        _draw_sphere(ax, p[0], p[1], r_te, rgba_front, zorder=8.0)

    ax.text(cx, cy - R * 1.24, label_text, fontsize=11.5, ha="center", va="top", color="#1A1A1F")


def _draw_panel_d(ax, pal):
    """绘制面板 d: A/B 八面体俯视图及 60° 旋转箭头。"""
    ax.set_xlim(-2.65, 2.65)
    ax.set_ylim(-1.68, 1.62)
    ax.set_aspect("equal")
    ax.axis("off")

    rgba_mn = _make_sphere_rgba(pal["mn"], size=96, light_dir=(-0.35, 0.45, 0.82), shininess=26, spec_strength=0.72)
    rgba_blk = _make_sphere_rgba(pal["te_dark"], size=96, light_dir=(-0.32, 0.48, 0.81), shininess=38, spec_strength=0.82, rim=0.05)
    rgba_gry = _make_sphere_rgba(pal["te_light"], size=96, light_dir=(-0.35, 0.45, 0.82), shininess=22, spec_strength=0.68, rim=0.18)

    _draw_octahedron_top(ax, -1.28, -0.02, 0.88, True, pal["oct_a"], rgba_mn, rgba_blk, rgba_gry, +1.0, "A", pal)
    _draw_octahedron_top(ax, +1.28, -0.02, 0.88, False, pal["oct_b"], rgba_mn, rgba_blk, rgba_gry, -1.0, "B", pal)

    # 顶部中间坐标系: z 垂直纸面向外, y 向右, x 向下
    ox, oy = -0.16, 1.18
    arr_kw = dict(arrowstyle="-|>", mutation_scale=8.5, lw=1.05, color="#1B1B20", shrinkA=0, shrinkB=0)
    ax.add_patch(FancyArrowPatch((ox, oy), (ox + 0.68, oy), **arr_kw, zorder=10))
    ax.add_patch(FancyArrowPatch((ox, oy), (ox, oy - 0.64), **arr_kw, zorder=10))
    ax.add_patch(Circle((ox, oy), 0.062, facecolor="#FFFFFF", edgecolor="#1B1B20", lw=1.0, zorder=11))
    ax.add_patch(Circle((ox, oy), 0.019, facecolor="#1B1B20", edgecolor="none", zorder=12))
    ax.text(ox + 0.75, oy, r"$y$", fontsize=11.0, ha="left", va="center", color="#1A1A1F")
    ax.text(ox, oy - 0.71, r"$x$", fontsize=11.0, ha="center", va="top", color="#1A1A1F")
    ax.text(ox - 0.14, oy + 0.02, r"$z$", fontsize=11.0, ha="right", va="center", color="#1A1A1F")

    # 下方弯曲箭头 (A -> B 对称操作示意)
    curve_arr = FancyArrowPatch(
        (-0.56, -1.25), (+0.58, -1.16),
        connectionstyle="arc3,rad=0.46",
        arrowstyle="-|>",
        mutation_scale=11.0,
        lw=1.15,
        color="#1A1A1F",
        zorder=10,
    )
    ax.add_patch(curve_arr)


def main():
    pal = _get_colors_and_cmap()
    cmap = pal["cmap"]

    # 精确匹配参考图 1617x965 纵横比 (AR = 1.6756)
    fig = plt.figure(figsize=(10.5, 6.266), facecolor="#FFFFFF")

    # ============================================================
    # 面板 a: 弱交错磁性 (k_z = 0)
    # ============================================================
    ax_a_top = fig.add_axes([0.044, 0.674, 0.184, 0.258])
    ax_a_bot = fig.add_axes([0.044, 0.382, 0.184, 0.278])

    k = np.linspace(-1.0, 1.0, 400)

    # a top: 关闭 SOC (三支黑色能带, 留出充裕上方与下方标注空间)
    e_a1 = 0.720 + 0.095 * np.sin(np.pi * np.abs(k) / 1.04) ** 2 - 0.090 * (k**4)
    e_a2 = 0.565 - 0.135 * (k**2) - 0.015 * (k**4)
    e_a3 = 0.565 - 3.15 * (k**2)

    ax_a_top.plot(k, e_a1, color=pal["band_dark"], lw=1.25, zorder=3)
    ax_a_top.plot(k, e_a2, color=pal["band_dark"], lw=1.25, zorder=3)
    ax_a_top.plot(k, e_a3, color=pal["band_dark"], lw=1.25, zorder=3)

    ax_a_top.set_xlim(-1.0, 1.0)
    ax_a_top.set_ylim(0.0, 1.05)
    ax_a_top.set_xticks([])
    ax_a_top.set_yticks([0.44, 0.70])
    ax_a_top.set_yticklabels([])
    ax_a_top.tick_params(axis="y", direction="out", length=3.2, width=0.9, color="#1A1A1F")
    ax_a_top.spines["top"].set_visible(False)
    ax_a_top.spines["right"].set_visible(False)
    ax_a_top.spines["left"].set_linewidth(0.95)
    ax_a_top.spines["bottom"].set_linewidth(0.95)
    ax_a_top.spines["left"].set_color("#1A1A1F")
    ax_a_top.spines["bottom"].set_color("#1A1A1F")
    ax_a_top.text(-0.92, 0.94, r"$k_z = 0$", fontsize=9.8, ha="left", va="center", color="#1A1A1F")
    ax_a_top.text(0.0, 0.06, "关闭SOC", fontsize=9.0, ha="center", va="bottom", color="#1A1A1F")

    # a bottom: 开启 SOC (按 <S_z> 着色, 鲜明红蓝 + 中心柔和淡化)
    ea_b1 = 0.815 + 0.095 * np.sin(np.pi * np.abs(k) / 1.03) ** 2 - 0.19 * (k**4)
    sa_b1 = 0.30 * (0.25 + 0.75 * np.sin(np.pi * np.abs(k) * 0.82)) * np.exp(-0.22 * k**2)
    ea_b2 = 0.810 - 0.235 * (k**2) - 0.035 * (k**4)
    sa_b2 = -0.44 * (0.55 + 0.45 * np.sin(np.pi * np.abs(k) * 0.95)) * (1.0 - 0.20 * k**2)
    ea_b3 = 0.675 - 3.85 * (k**2)
    sa_b3 = 0.62 * np.exp(-1.1 * k**2) - 0.06
    ea_b4 = 0.668 - 4.55 * (k**2)
    sa_b4 = np.clip(-0.56 * np.exp(-3.5 * k**2) + 0.20 * (1.0 - np.exp(-7.0 * k**2)), -0.62, 0.38)
    ea_b5 = 0.655 - 2.95 * (k**2)
    sa_b5 = 0.30 * np.exp(-1.0 * k**2)
    ea_b6 = 0.080 - 2.4 * (k**2)
    sa_b6 = 0.14 * np.ones_like(k)
    ea_b7 = 0.11 - 14.0 * ((np.abs(k) - 0.23) ** 2)
    sa_b7 = 0.15 * np.ones_like(k)

    _draw_colored_line(ax_a_bot, k, ea_b1, sa_b1, cmap, lw=1.28, alpha=0.86)
    _draw_colored_line(ax_a_bot, k, ea_b2, sa_b2, cmap, lw=1.28, alpha=0.86)
    _draw_colored_line(ax_a_bot, k, ea_b5, sa_b5, cmap, lw=1.15, alpha=0.62)
    _draw_colored_line(ax_a_bot, k, ea_b4, sa_b4, cmap, lw=1.32, alpha=0.92)
    _draw_colored_line(ax_a_bot, k, ea_b3, sa_b3, cmap, lw=1.42, alpha=0.96, zorder=4)
    _draw_colored_line(ax_a_bot, k, ea_b6, sa_b6, cmap, lw=0.95, alpha=0.35)
    _draw_colored_line(ax_a_bot, k, ea_b7, sa_b7, cmap, lw=0.95, alpha=0.35)

    ax_a_bot.set_xlim(-1.0, 1.0)
    ax_a_bot.set_ylim(0.0, 1.05)
    ax_a_bot.set_xticks([])
    ax_a_bot.set_yticks([0.36, 0.72])
    ax_a_bot.set_yticklabels([])
    ax_a_bot.tick_params(axis="y", direction="out", length=3.2, width=0.9, color="#1A1A1F")
    ax_a_bot.spines["top"].set_visible(False)
    ax_a_bot.spines["right"].set_visible(False)
    ax_a_bot.spines["left"].set_linewidth(0.95)
    ax_a_bot.spines["bottom"].set_linewidth(0.95)
    ax_a_bot.spines["left"].set_color("#1A1A1F")
    ax_a_bot.spines["bottom"].set_color("#1A1A1F")
    ax_a_bot.text(-0.92, 0.94, r"$\langle S_z \rangle$", fontsize=10.2, ha="left", va="center", color="#1A1A1F")
    ax_a_bot.text(0.0, 0.14, "开启SOC", fontsize=8.8, ha="center", va="bottom", color="#1A1A1F")
    ax_a_bot.set_xlabel(r"$-\mathbf{K} \leftarrow \Gamma \rightarrow \mathbf{K}$", fontsize=10.5, labelpad=4, color="#1A1A1F")

    # 共享纵轴标题
    fig.text(0.015, 0.655, "能量", fontsize=11.5, rotation=90, ha="center", va="center", color="#1A1A1F")

    # 500 meV 双向箭头 (放在 a top 右侧)
    ax_scale = fig.add_axes([0.236, 0.674, 0.085, 0.258])
    ax_scale.set_xlim(0.0, 1.0)
    ax_scale.set_ylim(0.0, 1.05)
    ax_scale.axis("off")
    ax_scale.add_patch(
        FancyArrowPatch(
            (0.11, 0.16), (0.11, 0.89),
            arrowstyle="<|-|>",
            mutation_scale=8.5,
            lw=1.05,
            color="#1A1A1F",
            shrinkA=0, shrinkB=0,
        )
    )
    ax_scale.text(0.24, 0.525, "500 meV", fontsize=9.6, ha="left", va="center", color="#1A1A1F")

    # 色标 (位于面板 a 与 b 中间，label 与 0 刻度拉开充裕间距)
    ax_cb = fig.add_axes([0.240, 0.415, 0.011, 0.282])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=mcolors.Normalize(vmin=-1.0, vmax=1.0))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=ax_cb)
    cb.set_ticks([-1, 0, 1])
    cb.ax.set_yticklabels(["−1", "0", "1"], fontsize=9.8)
    cb.ax.tick_params(direction="out", length=2.8, width=0.85, color="#1A1A1F", pad=2.5)
    cb.outline.set_linewidth(0.9)
    cb.outline.set_edgecolor("#1A1A1F")
    fig.text(0.278, 0.562, r"$\langle S_i \rangle \left(\frac{\hbar}{2}\right)$", fontsize=10.2, ha="left", va="center", color="#1A1A1F")

    # ============================================================
    # 面板 b: 强交错磁性 (k_z = 0.35 A^-1)
    # ============================================================
    ax_b_top = fig.add_axes([0.354, 0.674, 0.184, 0.258])
    ax_b_bot = fig.add_axes([0.354, 0.382, 0.184, 0.278])

    # b top: 关闭 SOC (精确 2 蓝 + 2 红 = 4 支交错自旋劈裂纯色带)
    eb_blue1 = 0.815 - 0.56 * (k + 0.19) ** 2 - 0.12 * (k + 0.19) ** 4
    eb_blue2 = 0.790 - 4.05 * (k + 0.06) ** 2 + 1.65 * (k + 0.06) ** 4
    eb_red1 = eb_blue1[::-1]
    eb_red2 = eb_blue2[::-1]

    for arr in (eb_blue1, eb_blue2):
        ax_b_top.plot(k, arr, color=pal["neg"], lw=1.40, zorder=3)
    for arr in (eb_red1, eb_red2):
        ax_b_top.plot(k, arr, color=pal["pos"], lw=1.40, zorder=3.1)

    ax_b_top.set_xlim(-1.0, 1.0)
    ax_b_top.set_ylim(0.0, 1.05)
    ax_b_top.set_xticks([])
    ax_b_top.set_yticks([0.46, 0.72])
    ax_b_top.set_yticklabels([])
    ax_b_top.tick_params(axis="y", direction="out", length=3.2, width=0.9, color="#1A1A1F")
    ax_b_top.spines["top"].set_visible(False)
    ax_b_top.spines["right"].set_visible(False)
    ax_b_top.spines["left"].set_linewidth(0.95)
    ax_b_top.spines["bottom"].set_linewidth(0.95)
    ax_b_top.spines["left"].set_color("#1A1A1F")
    ax_b_top.spines["bottom"].set_color("#1A1A1F")
    ax_b_top.text(-0.92, 0.94, r"$k_z = 0.35\ \mathrm{\AA}^{-1}$", fontsize=9.6, ha="left", va="center", color="#1A1A1F")
    ax_b_top.text(0.0, 0.06, "关闭SOC", fontsize=9.0, ha="center", va="bottom", color="#1A1A1F")

    # b bottom: 开启 SOC (精确 2 对劈裂能带, 靠近 Gamma 处 <S_y> -> 0 柔和淡出, 鲜明红蓝)
    s_amp = 0.58
    eb_top_b = 0.855 - 0.54 * (k + 0.16) ** 2 - 0.10 * (k + 0.16) ** 4
    eb_top_r = eb_top_b[::-1]
    eb_mid_b = 0.695 - 0.76 * (k + 0.09) ** 2
    eb_mid_r = eb_mid_b[::-1]
    eb_in_b = 0.665 - 3.65 * (k + 0.04) ** 2
    eb_in_r = eb_in_b[::-1]

    _draw_colored_line(ax_b_bot, k, eb_top_b, -s_amp * (1.0 - np.exp(-10.0 * (k + 0.02) ** 2)), cmap, lw=1.35, alpha=0.92)
    _draw_colored_line(ax_b_bot, k, eb_top_r, +s_amp * (1.0 - np.exp(-10.0 * (k - 0.02) ** 2)), cmap, lw=1.35, alpha=0.92)
    _draw_colored_line(ax_b_bot, k, eb_mid_b, -s_amp * (1.0 - np.exp(-8.5 * k**2)), cmap, lw=1.32, alpha=0.92)
    _draw_colored_line(ax_b_bot, k, eb_mid_r, +s_amp * (1.0 - np.exp(-8.5 * k**2)), cmap, lw=1.32, alpha=0.92)
    _draw_colored_line(ax_b_bot, k, eb_in_b, -s_amp * (1.0 - np.exp(-9.5 * k**2)), cmap, lw=1.35, alpha=0.95)
    _draw_colored_line(ax_b_bot, k, eb_in_r, +s_amp * (1.0 - np.exp(-9.5 * k**2)), cmap, lw=1.35, alpha=0.95)

    ax_b_bot.set_xlim(-1.0, 1.0)
    ax_b_bot.set_ylim(0.0, 1.05)
    ax_b_bot.set_xticks([])
    ax_b_bot.set_yticks([0.36, 0.72])
    ax_b_bot.set_yticklabels([])
    ax_b_bot.tick_params(axis="y", direction="out", length=3.2, width=0.9, color="#1A1A1F")
    ax_b_bot.spines["top"].set_visible(False)
    ax_b_bot.spines["right"].set_visible(False)
    ax_b_bot.spines["left"].set_linewidth(0.95)
    ax_b_bot.spines["bottom"].set_linewidth(0.95)
    ax_b_bot.spines["left"].set_color("#1A1A1F")
    ax_b_bot.spines["bottom"].set_color("#1A1A1F")
    ax_b_bot.text(-0.92, 0.94, r"$\langle S_y \rangle$", fontsize=10.2, ha="left", va="center", color="#1A1A1F")
    ax_b_bot.text(0.0, 0.06, "开启SOC", fontsize=9.0, ha="center", va="bottom", color="#1A1A1F")
    ax_b_bot.set_xlabel(r"$-\bar{\mathbf{M}} \leftarrow \bar{\Gamma} \rightarrow \bar{\mathbf{M}}$", fontsize=10.5, labelpad=4, color="#1A1A1F")

    # ============================================================
    # 下方布里渊区与动量坐标系
    # ============================================================
    ax_bz_a = fig.add_axes([0.022, 0.012, 0.224, 0.315])
    _draw_hex_bz_a(ax_bz_a, pal)

    ax_ktriad = fig.add_axes([0.266, 0.080, 0.072, 0.165])
    _draw_k_triad(ax_ktriad)

    ax_bz_b = fig.add_axes([0.336, 0.012, 0.224, 0.315])
    _draw_hex_bz_b(ax_bz_b, pal)

    # ============================================================
    # 面板 c: 晶体结构侧视图 + 原子图例
    # ============================================================
    ax_c = fig.add_axes([0.562, 0.372, 0.342, 0.578])
    _draw_panel_c(ax_c, pal)

    ax_c_leg = fig.add_axes([0.896, 0.678, 0.094, 0.268])
    _draw_panel_c_legend(ax_c_leg, pal)

    # ============================================================
    # 面板 d: 八面体俯视图 A & B
    # ============================================================
    ax_d = fig.add_axes([0.596, 0.018, 0.365, 0.300])
    _draw_panel_d(ax_d, pal)

    # ============================================================
    # 面板标题与编号 (a, b, c, d)
    # ============================================================
    fig.text(0.010, 0.960, "a", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111116")
    fig.text(0.136, 0.960, "弱交错磁性", fontsize=12.2, ha="center", va="center", color="#111116")

    fig.text(0.320, 0.960, "b", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111116")
    fig.text(0.446, 0.960, "强交错磁性", fontsize=12.2, ha="center", va="center", color="#111116")

    fig.text(0.588, 0.960, "c", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111116")
    fig.text(0.588, 0.320, "d", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111116")

    # 保存输出
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
