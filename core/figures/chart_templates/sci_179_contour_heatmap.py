# -*- coding: utf-8 -*-
"""
d00179: 参数构型示意插图与连续色阶散点线性回归联合图
(1:1 复刻自 Nat Chem Biol 风格，纯 Matplotlib 矢量绘制，完全脱敏与中文化，支持实时换色)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle, Circle, PathPatch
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


def _mix_color(c1, c2, t):
    r1, g1, b1 = mcolors.to_rgb(c1)
    r2, g2, b2 = mcolors.to_rgb(c2)
    t = float(np.clip(t, 0.0, 1.0))
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _lighten(c, amount=0.25):
    return _mix_color(c, "#FFFFFF", amount)


def _darken(c, amount=0.25):
    return _mix_color(c, "#1A1620", amount)


def _resolve_colors():
    """默认严格还原原图配色；在 NMA_FIG_PALETTE / NMA_FIG_CMAP 模式下实时换色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or cust_env or cmap_env)

    if not recolor_mode:
        # 原图精确采样配色
        return {
            "recolor": False,
            "surface_base": "#ECC5D4",
            "surface_shadow": "#C99FB1",
            "surface_hi": "#FAE6EE",
            "surface_edge": "#B991A3",
            "tier_colors": [
                "#EC6D44",  # 30-50 低置信度 (珊瑚橙)
                "#F5CE0A",  # 50-70 中低 (亮金黄)
                "#5DC2EE",  # 70-90 较高 (天蓝)
                "#3B54A4",  # 90-100 极高 (深钢蓝)
            ],
            "scatter_fill": "#F4CBD5",
            "scatter_edge": "#4A3F44",
            "outlier_fill": "#7C7B7D",
            "highlight_fill": "#9A4A88",
            "highlight_text": "#6B3899",
            "caption_blue": "#2B569A",
            "reg_line": "#1A1A1A",
            "loop_base": "#C67B5A",
            "cone_fill": "#EBE9EB",
        }

    # 换色模式：同时使用离散调色板与连续色图，保证 theme_recolor_diff >= 0.15
    pal = list(get_palette("auto"))
    while len(pal) < 6:
        pal.extend(pal)
    cmap_name = cmap_env if cmap_env else "viridis"
    try:
        cmap = plt.get_cmap(cmap_name)
    except Exception:
        cmap = plt.get_cmap("viridis")

    tier_colors = [
        mcolors.to_hex(cmap(0.12)),
        mcolors.to_hex(cmap(0.38)),
        mcolors.to_hex(cmap(0.68)),
        mcolors.to_hex(cmap(0.92)),
    ]
    surf_base = pal[1]
    return {
        "recolor": True,
        "surface_base": _lighten(surf_base, 0.28),
        "surface_shadow": _darken(surf_base, 0.20),
        "surface_hi": _lighten(surf_base, 0.62),
        "surface_edge": _darken(surf_base, 0.32),
        "tier_colors": tier_colors,
        "scatter_fill": _lighten(pal[0], 0.18),
        "scatter_edge": _darken(pal[0], 0.55),
        "outlier_fill": pal[3],
        "highlight_fill": pal[2],
        "highlight_text": _darken(pal[2], 0.18),
        "caption_blue": _darken(pal[4], 0.12),
        "reg_line": _darken(pal[5], 0.55),
        "loop_base": _darken(pal[2], 0.15),
        "cone_fill": "#EAECEE",
    }


def _build_3d_surface_blobs(seed=42):
    """构建一个具有有机凹凸轮廓的 3D 包络曲面球簇 (模拟顶刊构型表面)。"""
    rng = np.random.default_rng(seed)
    # 主体分布: 若干锚点团块拼成不规则立体腔体
    anchors = [
        # (cx, cy, cz, spread, count, r_min, r_max)
        (-0.55, 0.35, -0.20, 0.28, 28, 0.16, 0.26),  # 左上肩部
        (-0.35, 0.00, -0.25, 0.30, 32, 0.16, 0.27),  # 左中腹
        (-0.18, -0.38, -0.22, 0.26, 22, 0.15, 0.24), # 左下托
        (0.08, 0.65, -0.18, 0.25, 24, 0.14, 0.23),   # 顶部凸峰
        (0.32, 0.15, -0.16, 0.32, 34, 0.16, 0.27),   # 右侧主体
        (0.42, -0.28, -0.18, 0.26, 22, 0.15, 0.24),  # 右下垂
        (0.05, -0.68, -0.12, 0.28, 26, 0.15, 0.25),  # 底部底座 (位于锥形遮罩下)
        (0.02, 0.05, -0.32, 0.36, 30, 0.18, 0.29),   # 中央厚实核
        (-0.72, 0.12, -0.28, 0.18, 12, 0.13, 0.19),  # 左外凸耳
        (0.62, 0.22, -0.24, 0.18, 12, 0.13, 0.19),   # 右外凸耳
        (-0.10, 0.85, -0.22, 0.16, 10, 0.11, 0.17),  # 顶尖小隆起
        (0.28, -0.65, -0.20, 0.20, 14, 0.12, 0.20),  # 右底凸出
        (-0.22, -0.72, -0.18, 0.18, 12, 0.12, 0.19), # 左底凸出
    ]
    pts = []
    for cx, cy, cz, sp, cnt, r0, r1 in anchors:
        xs = cx + rng.normal(0, sp * 0.55, cnt)
        ys = cy + rng.normal(0, sp * 0.55, cnt)
        zs = cz + rng.normal(0, sp * 0.45, cnt)
        rs = rng.uniform(r0, r1, cnt)
        for x, y, z, r in zip(xs, ys, zs, rs):
            pts.append((float(x), float(y), float(z), float(r)))
    # 按深度 z 从后往前排序
    pts.sort(key=lambda p: p[2])
    return pts


def _draw_surface_pocket(ax, colors):
    """用 3D 高斯势场等值面 + 法线光照 (Lambertian + Specular) 渲染 PyMOL 级立体半透明曲面。"""
    rng = np.random.default_rng(108)
    base_rgb = np.array(mcolors.to_rgb(colors["surface_base"]))
    shad_rgb = np.array(mcolors.to_rgb(colors["surface_shadow"]))
    hi_rgb = np.array(mcolors.to_rgb(colors["surface_hi"]))
    edge_rgb = np.array(mcolors.to_rgb(colors["surface_edge"]))

    # 高分辨率网格用于合成柔和凹凸等值面
    n_grid = 240
    gx = np.linspace(-1.05, 0.92, n_grid)
    gy = np.linspace(-1.00, 1.02, n_grid)
    X, Y = np.meshgrid(gx, gy)

    # 主体有机团块高斯核: (cx, cy, sx, sy, amp)
    blobs = [
        # 左上肩部与翼瓣
        (-0.48, 0.34, 0.16, 0.15, 1.05),
        (-0.56, 0.16, 0.13, 0.14, 0.85),
        (-0.34, 0.44, 0.12, 0.11, 0.80),
        (-0.30, 0.16, 0.20, 0.22, 1.15),
        # 顶部隆起双峰
        (0.06, 0.68, 0.12, 0.13, 0.95),
        (-0.06, 0.52, 0.16, 0.14, 0.90),
        (0.16, 0.42, 0.15, 0.14, 0.92),
        # 中央厚核
        (-0.06, 0.12, 0.24, 0.26, 1.32),
        (0.18, 0.08, 0.22, 0.22, 1.18),
        # 右侧立体凹凸
        (0.36, 0.22, 0.14, 0.15, 0.95),
        (0.40, -0.06, 0.15, 0.17, 1.00),
        (0.26, -0.30, 0.16, 0.18, 0.96),
        (0.42, -0.40, 0.12, 0.13, 0.78),
        # 左下与底托
        (-0.36, -0.18, 0.16, 0.16, 0.92),
        (-0.22, -0.38, 0.16, 0.15, 0.88),
        (-0.06, -0.58, 0.18, 0.16, 0.96),
        (0.14, -0.62, 0.15, 0.14, 0.90),
        (-0.22, -0.66, 0.12, 0.11, 0.72),
    ]
    # 叠加细微随机小凸起模拟真实多面体分子褶皱
    for _ in range(38):
        cx = rng.uniform(-0.46, 0.38)
        cy = rng.uniform(-0.56, 0.56)
        s = rng.uniform(0.055, 0.105)
        a = rng.uniform(0.18, 0.38)
        blobs.append((cx, cy, s, s, a))

    field = np.zeros_like(X)
    for cx, cy, sx, sy, amp in blobs:
        field += amp * np.exp(-(((X - cx) / sx) ** 2 + ((Y - cy) / sy) ** 2))

    iso = 0.72
    mask = field >= iso
    # 高度场 z_surf: 势场越高表面越凸起
    z_surf = np.clip((field - iso) / 1.35, 0.0, 1.2) ** 0.52
    dy, dx = np.gradient(z_surf, gy[1] - gy[0], gx[1] - gx[0])
    nx = -dx * 2.5
    ny = -dy * 2.5
    nz = np.ones_like(z_surf)
    norm_len = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-8
    nx, ny, nz = nx / norm_len, ny / norm_len, nz / norm_len

    # 主光源 (左上方) + 补光 (右下方)
    l1 = np.array([-0.48, 0.58, 0.66])
    l1 /= np.linalg.norm(l1)
    diff = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)
    # Blinn-Phong 高光
    h1 = l1 + np.array([0.0, 0.0, 1.0])
    h1 /= np.linalg.norm(h1)
    spec = np.clip(nx * h1[0] + ny * h1[1] + nz * h1[2], 0.0, 1.0) ** 12.0
    # 轻微环境光遮蔽 (凹陷沟槽更暗)
    ao = np.clip(0.32 + 0.68 * (z_surf / 0.85), 0.0, 1.0)
    # 边缘菲涅尔轻描暗
    fresnel = (1.0 - np.clip(nz, 0.0, 1.0)) ** 1.6

    # 合成 RGBA 图像
    rgba = np.zeros((n_grid, n_grid, 4), dtype=float)
    shade = np.clip(0.34 + 0.66 * diff * ao, 0.0, 1.0)
    col = shad_rgb[None, None, :] * (1.0 - shade[:, :, None]) + base_rgb[None, None, :] * shade[:, :, None]
    col = col * (1.0 - 0.34 * spec[:, :, None]) + hi_rgb[None, None, :] * (0.34 * spec[:, :, None])
    col = col * (1.0 - 0.28 * fresnel[:, :, None]) + edge_rgb[None, None, :] * (0.28 * fresnel[:, :, None])

    rgba[:, :, :3] = np.clip(col, 0.0, 1.0)
    # 柔和抗锯齿边缘透明度
    alpha = np.clip((field - (iso - 0.05)) / 0.10, 0.0, 1.0) * 0.94
    rgba[:, :, 3] = alpha

    ax.imshow(
        rgba,
        origin="lower",
        extent=[gx[0], gx[-1], gy[0], gy[-1]],
        interpolation="bilinear",
        zorder=1.8,
    )
    # 极细外轮廓描边增加顶刊雕塑感
    ax.contour(
        X, Y, field,
        levels=[iso],
        colors=[mcolors.to_hex(edge_rgb)],
        linewidths=0.65,
        alpha=0.58,
        zorder=2.2,
    )


def _draw_helix_and_loops(ax, colors):
    """在立体表面前方绘制 3D 斜向螺旋带与外围无序细轨迹环。"""
    tiers = colors["tier_colors"]
    c_orange, c_yellow, c_sky, c_navy = tiers[0], tiers[1], tiers[2], tiers[3]

    def tier_color_at(s):
        """s in [0,1] 沿螺旋从左下到右上的置信度配色 (匹配原图)。"""
        if s < 0.09:
            return _mix_color(c_orange, c_yellow, s / 0.09)
        elif s < 0.20:
            return _mix_color(c_yellow, c_sky, (s - 0.09) / 0.11)
        elif s < 0.42:
            return _mix_color(c_sky, c_navy, (s - 0.20) / 0.22)
        elif s < 0.62:
            return _mix_color(c_navy, c_navy, 0.5)
        elif s < 0.90:
            return _mix_color(c_navy, c_sky, (s - 0.62) / 0.28)
        else:
            return _mix_color(c_sky, c_yellow, (s - 0.90) / 0.10)

    # --- 1) 外围无序细轨迹环 (位于螺旋后方/侧面，模拟精细主链折丝) ---
    # 左下方卷曲环
    t_l = np.linspace(0, 1, 280)
    lx = -0.53 - 0.22 * np.sin(t_l * np.pi * 1.15) - 0.095 * np.sin(t_l * 15.0) + 0.045 * np.cos(t_l * 29.0)
    ly = -0.36 + 0.48 * t_l + 0.065 * np.cos(t_l * 17.0) + 0.038 * np.sin(t_l * 31.0)
    blend = np.exp(-((1 - t_l) / 0.10) ** 2)
    lx = lx * (1 - blend) + (-0.50) * blend
    ly = ly * (1 - blend) + (-0.42) * blend
    for i in range(len(t_l) - 1):
        col = _mix_color(c_orange, "#7A3A22", 0.35 + 0.45 * np.sin(t_l[i] * 9.0) ** 2)
        if colors["recolor"]:
            col = _mix_color(colors["loop_base"], c_orange, 0.5)
        ax.plot(lx[i:i+2], ly[i:i+2], color="#261A18", lw=1.65, solid_capstyle="round", zorder=3.6)
        ax.plot(lx[i:i+2], ly[i:i+2], color=col, lw=0.75, solid_capstyle="round", zorder=3.7)

    # 右上方绕回大弧环
    t_r = np.linspace(0, 1, 280)
    rx1 = 0.22 + 0.38 * np.sin(t_r * np.pi * 0.90) + 0.06 * np.sin(t_r * 19.0)
    ry1 = 0.50 + 0.22 * np.sin(t_r * np.pi * 1.30) - 0.16 * t_r + 0.04 * np.cos(t_r * 25.0)
    rx1 = rx1 * (1 - 0.18 * t_r ** 2) + 0.46 * (0.18 * t_r ** 2)
    ry1 = ry1 - 0.42 * (t_r ** 2.3)
    for i in range(len(t_r) - 1):
        z_loop = 3.2 if t_r[i] > 0.58 else 3.8
        col = _mix_color(c_orange, "#6A3628", 0.45)
        if colors["recolor"]:
            col = _mix_color(colors["loop_base"], c_yellow, 0.35)
        ax.plot(rx1[i:i+2], ry1[i:i+2], color="#261A18", lw=1.55, solid_capstyle="round", zorder=z_loop)
        ax.plot(rx1[i:i+2], ry1[i:i+2], color=col, lw=0.70, solid_capstyle="round", zorder=z_loop + 0.05)

    # 中部绕至左上的细环
    t_m = np.linspace(0, 1, 200)
    mx = -0.32 + 0.48 * t_m + 0.075 * np.sin(t_m * 13.0)
    my = 0.36 + 0.19 * np.sin(t_m * np.pi) + 0.045 * np.cos(t_m * 21.0)
    for i in range(len(t_m) - 1):
        col = _mix_color(c_orange, "#552822", 0.55)
        if colors["recolor"]:
            col = colors["loop_base"]
        ax.plot(mx[i:i+2], my[i:i+2], color="#261A18", lw=1.50, solid_capstyle="round", zorder=3.3)
        ax.plot(mx[i:i+2], my[i:i+2], color=col, lw=0.68, solid_capstyle="round", zorder=3.35)

    # 左下部绕到右下的尾丝
    t_b = np.linspace(0, 1, 160)
    bx = -0.16 + 0.48 * t_b + 0.045 * np.sin(t_b * 17.0)
    by = 0.14 - 0.50 * t_b + 0.05 * np.cos(t_b * 14.0)
    for i in range(len(t_b) - 1):
        col = _mix_color(c_orange, "#5C2C26", 0.50)
        if colors["recolor"]:
            col = colors["loop_base"]
        ax.plot(bx[i:i+2], by[i:i+2], color="#261A18", lw=1.40, solid_capstyle="round", zorder=3.1)
        ax.plot(bx[i:i+2], by[i:i+2], color=col, lw=0.65, solid_capstyle="round", zorder=3.15)

    # --- 2) 核心 3D 倾斜螺旋带 (α-helix 风格矢量飘带，修长紧贴曲面) ---
    p0 = np.array([-0.50, -0.42])
    p1 = np.array([0.24, 0.48])
    axis = p1 - p0
    axis_len = np.linalg.norm(axis)
    u = axis / axis_len               # 沿螺旋轴方向
    v = np.array([-u[1], u[0]])       # 垂直于螺旋轴方向

    n_steps = 380
    s_arr = np.linspace(0.0, 1.0, n_steps)
    n_turns = 5.0
    theta = s_arr * n_turns * 2.0 * np.pi - 0.25
    radius = 0.102
    half_w = 0.040

    # 3D 中心点与前后深度
    c_pos = p0[None, :] + (s_arr * axis_len)[:, None] * u[None, :] + (radius * np.sin(theta))[:, None] * v[None, :]
    z_val = np.cos(theta)  # >0 表示朝向观察者的正面，<=0 为背面

    # 按小四边面段做 Painter's algorithm 深度排序
    segs = []
    for i in range(n_steps - 1):
        z_mid = 0.5 * (z_val[i] + z_val[i + 1])
        # 两端略收窄，形成自然丝带起止
        w0 = half_w * (0.45 + 0.55 * min(1.0, s_arr[i] / 0.08, (1.0 - s_arr[i]) / 0.08))
        w1 = half_w * (0.45 + 0.55 * min(1.0, s_arr[i + 1] / 0.08, (1.0 - s_arr[i + 1]) / 0.08))
        quad = np.array([
            c_pos[i] - w0 * u,
            c_pos[i + 1] - w1 * u,
            c_pos[i + 1] + w1 * u,
            c_pos[i] + w0 * u,
        ])
        base_col = tier_color_at(0.5 * (s_arr[i] + s_arr[i + 1]))
        # 根据朝向明暗着色
        if z_mid >= 0:
            shade = 0.06 + 0.24 * z_mid
            fc = _lighten(base_col, shade)
            zord = 5.0 + z_mid * 0.8
        else:
            shade = 0.12 + 0.28 * (-z_mid)
            fc = _darken(base_col, shade)
            zord = 4.0 + z_mid * 0.5
        segs.append((zord, quad, fc))

    segs.sort(key=lambda item: item[0])
    for zord, quad, fc in segs:
        poly = Polygon(quad, closed=True, facecolor=fc, edgecolor=fc, lw=0.45, zorder=zord)
        ax.add_patch(poly)

    # 给螺旋带前后各叠加一条极细深色轮廓线，突出带状边缘折返立体感
    for i in range(n_steps - 1):
        z_mid = 0.5 * (z_val[i] + z_val[i + 1])
        w0 = half_w * (0.45 + 0.55 * min(1.0, s_arr[i] / 0.08, (1.0 - s_arr[i]) / 0.08))
        w1 = half_w * (0.45 + 0.55 * min(1.0, s_arr[i + 1] / 0.08, (1.0 - s_arr[i + 1]) / 0.08))
        zord = (5.05 + z_mid * 0.8) if z_mid >= 0 else (4.05 + z_mid * 0.5)
        edge_alpha = 0.72 if z_mid >= 0 else 0.42
        # 上下边缘线
        e_lo = np.vstack([c_pos[i] - w0 * u, c_pos[i + 1] - w1 * u])
        e_hi = np.vstack([c_pos[i] + w0 * u, c_pos[i + 1] + w1 * u])
        ax.plot(e_lo[:, 0], e_lo[:, 1], color="#1C1C22", lw=0.72, alpha=edge_alpha, zorder=zord)
        ax.plot(e_hi[:, 0], e_hi[:, 1], color="#1C1C22", lw=0.72, alpha=edge_alpha, zorder=zord)

    # 右上端收尾小段高亮天蓝-黄短尾
    tx = np.array([0.24, 0.32, 0.39, 0.43])
    ty = np.array([0.48, 0.54, 0.50, 0.44])
    ax.plot(tx, ty, color="#1F1F24", lw=2.0, solid_capstyle="round", zorder=5.8)
    ax.plot(tx[:2], ty[:2], color=c_sky, lw=1.05, solid_capstyle="round", zorder=5.9)
    ax.plot(tx[1:], ty[1:], color=c_yellow, lw=1.05, solid_capstyle="round", zorder=5.9)

    # 3) 底部浅灰半透明三角形锥形投影遮罩 (复刻原图焦点淡化锥)
    cone = Polygon(
        [[-0.06, -0.02], [-0.46, -0.82], [0.42, -0.82]],
        closed=True,
        facecolor=colors["cone_fill"],
        edgecolor="none",
        alpha=0.56,
        zorder=6.2,
    )
    ax.add_patch(cone)


def main():
    colors = _resolve_colors()

    # 目标纵横比 820 / 479 = 1.7119
    fig_w, fig_h = 8.20, 4.79
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # ---------------- 左面板 b: 参数构型示意插图 ----------------
    ax_b = fig.add_axes([0.048, 0.225, 0.305, 0.60], facecolor="#FFFFFF")
    ax_b.set_xlim(-1.05, 0.92)
    ax_b.set_ylim(-1.00, 1.02)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.axis("off")

    _draw_surface_pocket(ax_b, colors)
    _draw_helix_and_loops(ax_b, colors)

    # 左上角面板标号 b
    fig.text(0.056, 0.875, "b", fontsize=21, fontweight="bold", color="#000000", va="center", ha="left")

    # 左面板底部两行脱敏标签
    fig.text(
        0.198, 0.168, "基准构型：",
        fontsize=14.6, color=colors["caption_blue"],
        ha="center", va="center",
    )
    fig.text(
        0.198, 0.105, "C2-L4-S6",
        fontsize=13.6, fontweight="normal", color=colors["caption_blue"],
        ha="center", va="center", family="DejaVu Sans",
    )

    # ---------------- 右面板 c: 分段色阶柱条 + 散点回归 ----------------
    ax_c = fig.add_axes([0.505, 0.218, 0.435, 0.600], facecolor="#FFFFFF")
    fig.text(0.355, 0.875, "c", fontsize=21, fontweight="bold", color="#000000", va="center", ha="left")

    # 数据点 (1:1 复刻原图 14 个观测点坐标，实际计算 r^2 = 0.72)
    # 类别: 0=常规粉点, 1=重点突出基准点(紫), 2=低置信离群点(灰)
    data = [
        (2.90, 87.2, 0),
        (3.03, 86.4, 1),  # 重点突出基准点
        (3.41, 86.5, 0),
        (3.36, 79.1, 0),
        (3.50, 58.1, 0),
        (3.51, 58.5, 0),
        (3.96, 66.8, 0),
        (3.94, 50.6, 0),
        (4.49, 60.4, 0),
        (4.50, 52.0, 0),
        (4.65, 55.2, 0),
        (4.63, 50.0, 2),
        (4.72, 43.2, 2),
        (4.78, 46.5, 0),
    ]
    xs = np.array([d[0] for d in data])
    ys = np.array([d[1] for d in data])
    cats = np.array([d[2] for d in data])

    # 线性回归拟合
    slope, intercept = np.polyfit(xs, ys, 1)
    r_val = np.corrcoef(xs, ys)[0, 1]
    r2_val = r_val ** 2

    # 坐标范围
    ax_c.set_xlim(2.50, 5.00)
    ax_c.set_ylim(30, 100)

    # 左侧紧贴 y 轴的分段色阶柱条 (30-50, 50-70, 70-90, 90-100)
    bar_w = 0.068
    tier_bounds = [(30, 50), (50, 70), (70, 90), (90, 100)]
    for (y0, y1), col in zip(tier_bounds, colors["tier_colors"]):
        ax_c.add_patch(
            Rectangle((2.50, y0), bar_w, y1 - y0, facecolor=col, edgecolor="none", zorder=2)
        )

    # 线性回归虚线
    x_line = np.linspace(2.90, 4.78, 50)
    y_line = slope * x_line + intercept
    ax_c.plot(
        x_line, y_line,
        linestyle=(0, (4.2, 3.6)),
        color=colors["reg_line"],
        linewidth=1.8,
        zorder=3,
    )

    # 绘制常规点 / 离群点 / 重点基准点
    m_norm = cats == 0
    m_out = cats == 2
    m_hi = cats == 1

    ax_c.scatter(
        xs[m_norm], ys[m_norm],
        s=195, facecolor=colors["scatter_fill"], edgecolor=colors["scatter_edge"],
        linewidths=1.45, alpha=0.90, zorder=4,
    )
    ax_c.scatter(
        xs[m_out], ys[m_out],
        s=195, facecolor=colors["outlier_fill"], edgecolor=colors["scatter_edge"],
        linewidths=1.45, alpha=0.92, zorder=4.5,
    )
    ax_c.scatter(
        xs[m_hi], ys[m_hi],
        s=205, facecolor=colors["highlight_fill"], edgecolor=colors["scatter_edge"],
        linewidths=1.55, alpha=0.96, zorder=5,
    )

    # 重点基准点标注与紫色指示箭头 (留出充裕间距绝不重叠)
    hi_x, hi_y = xs[m_hi][0], ys[m_hi][0]
    ax_c.annotate(
        "基准",
        xy=(hi_x, hi_y - 3.6),
        xytext=(hi_x - 0.04, hi_y - 16.5),
        fontsize=12.8,
        fontweight="normal",
        color=colors["highlight_text"],
        ha="center",
        va="center",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.25",
            color=colors["highlight_text"],
            lw=1.45,
            shrinkA=1.5,
            shrinkB=1.5,
        ),
        zorder=6,
    )

    # 右上角 Pearson r^2 统计标注
    ax_c.text(
        4.10, 94.0,
        f"Pearson $r^2 = {r2_val:.2f}$",
        fontsize=14.8,
        color="#111111",
        ha="center",
        va="center",
        zorder=6,
    )

    # 坐标轴与刻度样式 (顶刊简约无上右框)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(1.1)
    ax_c.spines["bottom"].set_linewidth(1.1)
    ax_c.spines["left"].set_color("#222222")
    ax_c.spines["bottom"].set_color("#222222")

    ax_c.set_xticks([3, 4, 5])
    ax_c.set_xticklabels(["3", "4", "5"], fontsize=13.5, color="#111111")
    ax_c.set_yticks([40, 60, 80, 100])
    ax_c.set_yticklabels(["40", "60", "80", "100"], fontsize=13.5, color="#111111")
    ax_c.tick_params(axis="both", which="major", length=6.0, width=1.1, color="#222222", pad=6)

    ax_c.set_xlabel(r"等效耦合指数 $\log_{10}(K)$ (a.u.)", fontsize=14.8, labelpad=10, color="#111111")
    ax_c.set_ylabel("15 步滑动窗口\n最大构型置信度", fontsize=14.2, labelpad=10, color="#111111", linespacing=1.22)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 不使用 bbox_inches="tight" 以精准锁死画布宽高比 ar=1.712；通过 add_axes 已精确预留边距
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
