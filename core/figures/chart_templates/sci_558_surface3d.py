# -*- coding: utf-8 -*-
"""3D 山地流域水文径流剖面立体图（纯代码 Matplotlib 1:1 复刻，支持动态换色主题）"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.patheffects as mpe
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np
from matplotlib.path import Path as MplPath

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_elev_cmap():
    stops = [
        (0.00, "#d4f7e5"),  # 极浅薄荷绿（出口谷底）
        (0.11, "#d9f2b4"),  # 浅黄绿
        (0.24, "#b2d476"),  # 嫩草绿
        (0.37, "#6c9e47"),  # 中绿
        (0.49, "#4d7d36"),  # 深林绿
        (0.60, "#879a38"),  # 橄榄黄绿
        (0.70, "#d2af37"),  # 赭黄/金黄
        (0.80, "#b4531c"),  # 铁锈橙红
        (0.90, "#7c230c"),  # 栗红
        (1.00, "#3b1509"),  # 深褐黑
    ]
    return mcolors.LinearSegmentedColormap.from_list("watershed_elev", stops, N=512)


def _get_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_on = bool(pal_env or custom_env or cmap_env)

    if cmap_env:
        elev_cmap = plt.get_cmap(cmap_env)
    else:
        elev_cmap = _build_default_elev_cmap()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        arrow_main = pal[0]
        pin_color = pal[1]
        stream_color = pal[2]
        droplet_color = pal[1]
        snow_color = pal[3]
        quick_text_color = pal[4]
        sub_text_color = pal[5]
        # 计算箭头高光和阴影色
        rgb_a = np.array(mcolors.to_rgb(arrow_main))
        arrow_dark = tuple(np.clip(rgb_a * 0.68, 0, 1))
        arrow_hi = tuple(np.clip(rgb_a * 0.62 + 0.38, 0, 1))
        rgb_s = np.array(mcolors.to_rgb(stream_color))
        stream_text_color = tuple(np.clip(rgb_s * 0.45 + 0.55, 0, 1))
        soil_top_color = "#433128"
        rock_base_rgb = np.array([0.46, 0.49, 0.53])
    else:
        arrow_main = "#dc3e28"
        arrow_dark = "#9e2414"
        arrow_hi = "#f67860"
        pin_color = "#1f4fb8"
        stream_color = "#a9ccf4"
        stream_text_color = "#b8d7fc"
        droplet_color = "#549de3"
        snow_color = "#86bde8"
        quick_text_color = "#ffea2c"
        sub_text_color = "#ffea2c"
        soil_top_color = "#453023"
        rock_base_rgb = np.array([0.48, 0.50, 0.50])

    return {
        "recolor_on": recolor_on,
        "elev_cmap": elev_cmap,
        "arrow_main": arrow_main,
        "arrow_dark": arrow_dark,
        "arrow_hi": arrow_hi,
        "pin_color": pin_color,
        "stream_color": stream_color,
        "stream_text_color": stream_text_color,
        "droplet_color": droplet_color,
        "snow_color": snow_color,
        "quick_text_color": quick_text_color,
        "sub_text_color": sub_text_color,
        "soil_top_color": soil_top_color,
        "rock_base_rgb": rock_base_rgb,
    }


def _fbm_noise(x, y, seed=42):
    """确定性平滑伪随机地形细节扰动（纯 numpy）。"""
    rng = np.random.default_rng(seed)
    val = np.zeros_like(x, dtype=float)
    amp = 1.0
    freq = 1.0
    for _ in range(4):
        p1, p2, p3 = rng.uniform(0, 2 * np.pi, 3)
        ang = rng.uniform(0, np.pi)
        xr = x * np.cos(ang) - y * np.sin(ang)
        yr = x * np.sin(ang) + y * np.cos(ang)
        val += amp * (np.sin(freq * xr + p1) * np.cos(freq * yr + p2) + 0.5 * np.sin(freq * (xr + yr) + p3))
        amp *= 0.48
        freq *= 2.07
    return val / 2.2


def _polyline_resample(pts, n_seg=40):
    pts = np.asarray(pts, dtype=float)
    segs = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(segs)])
    s_new = np.linspace(0.0, s[-1], n_seg)
    return np.column_stack([np.interp(s_new, s, pts[:, 0]), np.interp(s_new, s, pts[:, 1])])


def _build_watershed_boundary():
    """返回流域顶面在归一化画布坐标系 [0,1]x[0,1] 中的精确外轮廓（逆时针）及各分段索引。"""
    # 后缘山脊（右->左，低于顶部降水图标留出充裕白边）
    back_ridge = [
        (0.785, 0.798),
        (0.752, 0.806),
        (0.708, 0.794),
        (0.662, 0.781),
        (0.610, 0.768),
        (0.562, 0.753),
        (0.515, 0.739),
        (0.472, 0.732),
        (0.440, 0.718),
    ]
    # 左侧坡缘（后->前）
    left_edge = [
        (0.440, 0.718),
        (0.418, 0.678),
        (0.402, 0.635),
        (0.382, 0.594),
        (0.366, 0.556),
        (0.352, 0.520),
        (0.335, 0.490),
        (0.292, 0.464),
        (0.268, 0.436),
        (0.218, 0.406),
        (0.184, 0.366),
    ]
    # 前左剖面顶缘（左->底出口）
    front_left = [
        (0.184, 0.366),
        (0.218, 0.346),
        (0.258, 0.326),
        (0.296, 0.305),
        (0.328, 0.282),
        (0.360, 0.258),
        (0.390, 0.238),
        (0.416, 0.218),
        (0.440, 0.202),
    ]
    # 前右剖面顶缘（底出口->右肩折点->右上角）
    front_right_wall = [
        (0.440, 0.202),
        (0.470, 0.218),
        (0.502, 0.256),
        (0.532, 0.295),
        (0.562, 0.334),
        (0.590, 0.376),
        (0.628, 0.416),
        (0.662, 0.456),
        (0.698, 0.492),
        (0.742, 0.525),
        (0.778, 0.558),
        (0.802, 0.596),
    ]
    front_right_upper = [
        (0.802, 0.596),
        (0.808, 0.648),
        (0.806, 0.700),
        (0.805, 0.750),
        (0.785, 0.798),
    ]

    br = _polyline_resample(back_ridge, 26)
    le = _polyline_resample(left_edge, 28)
    fl = _polyline_resample(front_left, 24)
    fr_w = _polyline_resample(front_right_wall, 32)
    fr_u = _polyline_resample(front_right_upper, 14)

    poly = np.vstack([br[:-1], le[:-1], fl[:-1], fr_w[:-1], fr_u[:-1]])
    return poly, fl, fr_w


def _dist_to_polyline(px, py, line):
    """计算点集到折线的最短距离。"""
    line = np.asarray(line, dtype=float)
    dmin = np.full_like(px, np.inf, dtype=float)
    for i in range(len(line) - 1):
        ax, ay = line[i]
        bx, by = line[i + 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy + 1e-12
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / l2, 0.0, 1.0)
        cx = ax + t * dx
        cy = ay + t * dy
        d = np.hypot(px - cx, py - cy)
        dmin = np.minimum(dmin, d)
    return dmin


def _elevation_field(x, y):
    """合成流域高程场（归一化 0~1，对应 1590~1650 m）。"""
    # 沿西南-东北主河谷轴线从出口向后缘陡升
    # 主河道折线
    main_stream = np.array([
        [0.440, 0.205],
        [0.447, 0.258],
        [0.449, 0.312],
        [0.456, 0.372],
        [0.470, 0.428],
        [0.484, 0.475],
        [0.514, 0.516],
        [0.538, 0.556],
        [0.566, 0.608],
        [0.598, 0.654],
    ])
    # 沿主轴的纵向投影 (从左下出口到右上山顶)
    s_long = np.clip(((x - 0.42) * 0.40 + (y - 0.20) * 0.92) / 0.64, 0.0, 1.08)

    # 基础高程：下半部清新嫩绿，中部和右肩大面积金黄-赭橙过渡，顶部深栗红褐
    base = 0.08 + 0.58 * (np.clip(s_long, 0, 1.15) ** 1.08)
    # 顶部高山区陡峭隆起（呈现浓厚深褐红）
    headwall = 0.40 * (1.0 / (1.0 + np.exp(-(y - 0.625) * 18.0)))
    # 左上斜坡柔和抬升（保持草绿色为主）
    left_ridge = 0.08 * np.exp(-((x - 0.29) ** 2 / 0.040 + (y - 0.41) ** 2 / 0.040))
    # 右侧山肩显著温暖隆起（呈现大片金黄-橙黄，托衬浅层快流）
    right_shoulder = 0.24 * np.exp(-((x - 0.73) ** 2 / 0.032 + (y - 0.56) ** 2 / 0.038))
    # 左前坡压低呈现明朗嫩绿
    front_left_low = -0.14 * np.exp(-((x - 0.25) ** 2 / 0.032 + (y - 0.34) ** 2 / 0.028))

    # 河谷下切
    d_val = _dist_to_polyline(x, y, main_stream)
    valley_cut = -0.11 * np.exp(-(d_val / 0.115) ** 1.6)
    # 下游出口非常低平（极浅薄荷绿）
    outlet_flat = -0.15 * np.exp(-((x - 0.44) ** 2 / 0.018 + (y - 0.24) ** 2 / 0.025))

    noise = 0.014 * _fbm_noise(x * 16.0, y * 16.0, seed=17)
    elev = base + headwall + left_ridge + right_shoulder + front_left_low + valley_cut + outlet_flat + noise
    return np.clip(elev, 0.01, 0.99)


def _draw_stratified_wall(ax, top_pts, bot_pts, wall_side, theme, seed=101):
    """绘制具有表土层、风化过渡层与节理裂隙基岩层的立体剖面壁。"""
    rng = np.random.default_rng(seed)
    n = len(top_pts)
    x_t, y_t = top_pts[:, 0], top_pts[:, 1]
    x_b, y_b = bot_pts[:, 0], bot_pts[:, 1]

    # 轻微扰动地层界线（让表土层厚薄自然起伏）
    s = np.linspace(0, 1, n)
    w1 = 0.012 * np.sin(s * 17.0 + seed) + 0.008 * np.cos(s * 31.0)
    soil_frac = np.clip(0.155 + 0.025 * np.sin(s * 11.0 + 1.2) + w1 * 0.6, 0.11, 0.22)
    regolith_frac = np.clip(soil_frac + 0.115 + 0.025 * np.cos(s * 15.0 + 0.7), 0.24, 0.36)

    # 整体剖面明暗（左壁略暖亮，右壁略冷暗富立体感）
    base_rgb = theme["rock_base_rgb"].copy()
    if wall_side == "left":
        shade_soil = np.array(mcolors.to_rgb(theme["soil_top_color"])) * 0.95
        shade_reg = np.array([0.52, 0.50, 0.48]) if not theme["recolor_on"] else base_rgb * 1.10
        shade_rock_top = np.array([0.57, 0.58, 0.59]) if not theme["recolor_on"] else base_rgb * 1.05
        shade_rock_bot = np.array([0.33, 0.35, 0.37]) if not theme["recolor_on"] else base_rgb * 0.68
        light_dir = 1.0
    else:
        shade_soil = np.array(mcolors.to_rgb(theme["soil_top_color"])) * 0.80
        shade_reg = np.array([0.45, 0.44, 0.43]) if not theme["recolor_on"] else base_rgb * 0.96
        shade_rock_top = np.array([0.47, 0.49, 0.50]) if not theme["recolor_on"] else base_rgb * 0.90
        shade_rock_bot = np.array([0.27, 0.29, 0.31]) if not theme["recolor_on"] else base_rgb * 0.58
        light_dir = -1.0

    y_soil = y_t - soil_frac * (y_t - y_b)
    y_reg = y_t - regolith_frac * (y_t - y_b)

    # 分层多边形渲染（沿纵向细分小条带以制造岩体起伏明暗）
    for i in range(n - 1):
        # 水平变化亮度
        slope = (y_t[i + 1] - y_t[i]) / (x_t[i + 1] - x_t[i] + 1e-6)
        facet = np.clip(0.92 + 0.08 * np.sin(i * 1.7 + seed) + 0.04 * light_dir * slope, 0.72, 1.16)

        # 1) 表土层（深褐腐殖土）
        p_soil = [
            (x_t[i], y_t[i]),
            (x_t[i + 1], y_t[i + 1]),
            (x_t[i + 1], y_soil[i + 1]),
            (x_t[i], y_soil[i]),
        ]
        c_soil = np.clip(shade_soil * (facet * rng.uniform(0.86, 1.14)), 0, 1)
        ax.add_patch(mpatches.Polygon(p_soil, closed=True, facecolor=c_soil, edgecolor=c_soil, lw=0.4, zorder=4))

        # 2) 过渡风化层（灰褐色碎屑岩）
        p_reg = [
            (x_t[i], y_soil[i]),
            (x_t[i + 1], y_soil[i + 1]),
            (x_t[i + 1], y_reg[i + 1]),
            (x_t[i], y_reg[i]),
        ]
        c_reg = np.clip(shade_reg * (facet * rng.uniform(0.85, 1.12)), 0, 1)
        ax.add_patch(mpatches.Polygon(p_reg, closed=True, facecolor=c_reg, edgecolor=c_reg, lw=0.4, zorder=4))

        # 3) 基岩层（纵向再分 6 层做出深浅渐变与层理纹理）
        n_sub = 6
        for j in range(n_sub):
            f0 = j / n_sub
            f1 = (j + 1) / n_sub
            ya0 = y_reg[i] - f0 * (y_reg[i] - y_b[i])
            ya1 = y_reg[i] - f1 * (y_reg[i] - y_b[i])
            yb0 = y_reg[i + 1] - f0 * (y_reg[i + 1] - y_b[i + 1])
            yb1 = y_reg[i + 1] - f1 * (y_reg[i + 1] - y_b[i + 1])
            # 沿深度和横向添加岩石斑驳质感
            t_mid = 0.5 * (f0 + f1)
            band = 1.0 + 0.09 * np.sin(t_mid * 18.0 + i * 0.4 + seed)
            base_c = shade_rock_top * (1.0 - t_mid) + shade_rock_bot * t_mid
            # 右壁右下角局部提亮模拟岩石立体折面
            if wall_side == "right" and 0.35 < s[i] < 0.78:
                base_c = base_c * (1.06 + 0.08 * np.sin((s[i] - 0.35) * np.pi / 0.43))
            c_rock = np.clip(base_c * facet * band * rng.uniform(0.88, 1.10), 0, 1)
            p_r = [(x_t[i], ya0), (x_t[i + 1], yb0), (x_t[i + 1], yb1), (x_t[i], ya1)]
            ax.add_patch(mpatches.Polygon(p_r, closed=True, facecolor=c_rock, edgecolor=c_rock, lw=0.35, zorder=4))

    # 绘制精细层理阴影与表土底界锯齿暗线
    ax.plot(x_t, y_soil, color="#1f150e", lw=1.1, alpha=0.82, zorder=5)
    ax.plot(x_t, y_reg, color="#252728", lw=0.85, alpha=0.62, zorder=5)

    # 在基岩区域绘制真实感岩石节理、斜向裂缝与碎块暗影
    wall_poly = np.vstack([top_pts, bot_pts[::-1]])
    clip_patch = mpatches.Polygon(wall_poly, closed=True, transform=ax.transData, visible=False)
    ax.add_patch(clip_patch)

    # 表土层小砾石/根须斑点
    n_peb = 140 if wall_side == "left" else 170
    idx_p = rng.integers(0, n - 1, n_peb)
    tf = rng.uniform(0.0, 1.0, n_peb)
    px = x_t[idx_p] * (1 - tf) + x_t[idx_p + 1] * tf
    yt_p = y_t[idx_p] * (1 - tf) + y_t[idx_p + 1] * tf
    ys_p = y_soil[idx_p] * (1 - tf) + y_soil[idx_p + 1] * tf
    py = ys_p + rng.uniform(0.08, 0.94, n_peb) * (yt_p - ys_p)
    pc = rng.choice(["#231710", "#614533", "#312218"], size=n_peb)
    for k in range(n_peb):
        ax.plot(px[k], py[k], marker="o", ms=rng.uniform(0.6, 1.7), color=pc[k], alpha=0.55, zorder=5)

    # 水平岩层纹理线（柔和自然）
    for frac in [0.46, 0.60, 0.74, 0.87]:
        yl = y_t - frac * (y_t - y_b) + rng.normal(0, 0.0022, n)
        ax.plot(x_t, yl, color="#1c1f21", lw=rng.uniform(0.30, 0.65), alpha=0.22, zorder=5)

    # 粗犷自然裂缝网络（右壁更显著，呼应"地下潜流"渗入裂隙的物理意义）
    n_cracks = 16 if wall_side == "left" else 30
    for c_idx in range(n_cracks):
        i0 = rng.integers(1, n - 2)
        cx, cy = x_t[i0], y_soil[i0] - rng.uniform(0.02, 0.45) * (y_soil[i0] - y_b[i0])
        pts_c = [(cx, cy)]
        steps = rng.integers(4, 9)
        dx_dir = rng.uniform(-0.006, 0.006)
        dy_dir = -rng.uniform(0.011, 0.022)
        for _ in range(steps):
            cx += dx_dir + rng.normal(0, 0.0055)
            cy += dy_dir + rng.normal(0, 0.004)
            pts_c.append((cx, cy))
        pts_c = np.array(pts_c)
        lw_c = rng.uniform(0.6, 1.8) if (wall_side == "right" and c_idx < 10) else rng.uniform(0.45, 1.05)
        alpha_c = rng.uniform(0.48, 0.84) if (wall_side == "right" and c_idx < 10) else rng.uniform(0.28, 0.56)
        line_c, = ax.plot(pts_c[:, 0], pts_c[:, 1], color="#17191a", lw=lw_c, alpha=alpha_c,
                          solid_capstyle="round", zorder=5)
        line_c.set_clip_path(clip_patch)
        # 偶发分叉细裂纹
        if len(pts_c) > 4 and rng.random() < 0.65:
            bp = pts_c[rng.integers(1, len(pts_c) - 2)]
            b_pts = np.array([
                bp,
                bp + np.array([rng.uniform(-0.020, 0.020), rng.uniform(-0.018, -0.004)]),
                bp + np.array([rng.uniform(-0.032, 0.032), rng.uniform(-0.036, -0.010)]),
            ])
            bl, = ax.plot(b_pts[:, 0], b_pts[:, 1], color="#1a1c1d", lw=lw_c * 0.65, alpha=alpha_c * 0.82, zorder=5)
            bl.set_clip_path(clip_patch)

    # 右壁额外增加几条显著的主干黑裂缝（位于地下潜流箭头入口附近）
    if wall_side == "right":
        major_cracks = [
            [(0.638, 0.410), (0.646, 0.378), (0.632, 0.345), (0.620, 0.308)],
            [(0.676, 0.448), (0.665, 0.415), (0.674, 0.376), (0.656, 0.338), (0.648, 0.305)],
            [(0.704, 0.476), (0.720, 0.440), (0.712, 0.400), (0.734, 0.366), (0.726, 0.335)],
            [(0.742, 0.495), (0.758, 0.460), (0.748, 0.422), (0.766, 0.392)],
            [(0.772, 0.515), (0.785, 0.478), (0.775, 0.442)],
            [(0.590, 0.352), (0.604, 0.315), (0.596, 0.275)],
        ]
        for mc in major_cracks:
            mc_arr = np.array(mc)
            ml, = ax.plot(mc_arr[:, 0], mc_arr[:, 1], color="#121415", lw=1.75, alpha=0.84, zorder=5)
            ml.set_clip_path(clip_patch)

    # 剖面底部和顶缘细描边增强立体锐度
    ax.plot(x_b, y_b, color="#262829", lw=0.95, alpha=0.85, zorder=6)
    ax.plot(x_t, y_t, color="#2c1d13", lw=0.85, alpha=0.72, zorder=6)


def _draw_top_terrain(ax, poly, theme):
    """在流域外轮廓内生成三角剖分 TIN 地形表面并进行真实感光照渲染。"""
    rng = np.random.default_rng(2026)
    path_poly = MplPath(poly)

    # 在外接框内生成抖动网格内点，形成自然低多边形 GIS 质感
    xs_g = np.linspace(0.18, 0.81, 34)
    ys_g = np.linspace(0.20, 0.87, 36)
    gx, gy = np.meshgrid(xs_g, ys_g)
    gx = gx.ravel() + rng.uniform(-0.0055, 0.0055, gx.size)
    gy = gy.ravel() + rng.uniform(-0.0055, 0.0055, gy.size)
    pts_in = np.column_stack([gx, gy])
    mask_in = path_poly.contains_points(pts_in, radius=-0.004)
    pts_in = pts_in[mask_in]

    # 合并外轮廓顶点确保严丝合缝贴合剖面顶缘
    all_pts = np.vstack([poly, pts_in])
    tri = mtri.Triangulation(all_pts[:, 0], all_pts[:, 1])

    # 剔除中心位于多边形外的三角形
    xc = all_pts[tri.triangles, 0].mean(axis=1)
    yc = all_pts[tri.triangles, 1].mean(axis=1)
    inside = path_poly.contains_points(np.column_stack([xc, yc]), radius=0.0005)
    tri.set_mask(~inside)

    valid_tris = tri.triangles[inside]
    px, py = all_pts[:, 0], all_pts[:, 1]
    elev = _elevation_field(px, py)

    # 每个三角面计算高程均值 + 真实 3D 法向山体阴影 (Hillshade)
    light = np.array([-0.52, 0.44, 0.73])
    light = light / np.linalg.norm(light)
    cmap = theme["elev_cmap"]

    tri_elev = elev[valid_tris].mean(axis=1)
    # 计算每个三角面法向量
    z_scale = 0.25
    v0 = np.column_stack([px[valid_tris[:, 0]], py[valid_tris[:, 0]], elev[valid_tris[:, 0]] * z_scale])
    v1 = np.column_stack([px[valid_tris[:, 1]], py[valid_tris[:, 1]], elev[valid_tris[:, 1]] * z_scale])
    v2 = np.column_stack([px[valid_tris[:, 2]], py[valid_tris[:, 2]], elev[valid_tris[:, 2]] * z_scale])
    normals = np.cross(v1 - v0, v2 - v0)
    # 确保法向朝上 (+z)
    flip = normals[:, 2] < 0
    normals[flip] *= -1.0
    norms = np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
    normals = normals / norms

    lambert = np.clip(normals @ light, 0.0, 1.0)
    shade = 0.72 + 0.36 * lambert  # 温和自然阴影对比
    # 为下谷地增添细微清晰的 GIS 三角面片质感（避免过强斑驳）
    facet_jit = 1.0 + 0.018 * rng.standard_normal(len(valid_tris)) * (1.10 - tri_elev)
    shade = np.clip(shade * facet_jit, 0.66, 1.15)

    base_rgba = cmap(np.clip(tri_elev, 0.0, 1.0))[:, :3]
    shaded_rgb = np.clip(base_rgba * shade[:, None], 0.0, 1.0)

    # 一次性渲染面片集合提高画质与速度
    from matplotlib.collections import PolyCollection

    verts = all_pts[valid_tris]
    coll = PolyCollection(verts, facecolors=shaded_rgb, edgecolors=shaded_rgb, linewidths=0.22, antialiased=True, zorder=3)
    ax.add_collection(coll)


def _draw_stream_network(ax, theme):
    """绘制流域中央 Y 形分叉浅蓝溪流网络。"""
    main_ch = [
        (0.440, 0.205, 3.0),
        (0.448, 0.242, 2.8),
        (0.451, 0.285, 2.6),
        (0.448, 0.328, 2.4),
        (0.454, 0.372, 2.2),
        (0.464, 0.404, 2.0),
        (0.474, 0.436, 1.85),
        (0.486, 0.465, 1.75),
        (0.514, 0.502, 1.55),
        (0.532, 0.540, 1.40),
        (0.556, 0.578, 1.20),
        (0.582, 0.625, 0.95),
        (0.606, 0.668, 0.72),
    ]
    trib_upper_left = [
        (0.556, 0.578),
        (0.546, 0.604),
        (0.541, 0.628),
        (0.537, 0.648),
    ]
    trib_upper_right = [
        (0.592, 0.644),
        (0.622, 0.678),
        (0.648, 0.710),
        (0.668, 0.742),
    ]
    trib_mid_right = [
        (0.520, 0.514),
        (0.548, 0.542),
        (0.575, 0.568),
        (0.600, 0.590),
    ]
    trib_tiny_l = [
        (0.512, 0.502),
        (0.498, 0.524),
        (0.488, 0.545),
    ]
    trib_tiny_l2 = [
        (0.454, 0.372),
        (0.440, 0.398),
    ]

    sc = theme["stream_color"]
    rgb_s = np.array(mcolors.to_rgb(sc))
    sc_edge = tuple(np.clip(rgb_s * 0.72, 0, 1))
    sc_core = tuple(np.clip(rgb_s * 0.45 + 0.55, 0, 1))

    # 主干变宽绘制
    for i in range(len(main_ch) - 1):
        x0, y0, w0 = main_ch[i]
        x1, y1, w1 = main_ch[i + 1]
        wm = 0.5 * (w0 + w1)
        ax.plot([x0, x1], [y0, y1], color=sc_edge, lw=wm + 1.1, solid_capstyle="round", alpha=0.75, zorder=7)
        ax.plot([x0, x1], [y0, y1], color=sc, lw=wm, solid_capstyle="round", zorder=8)
        ax.plot([x0, x1], [y0, y1], color=sc_core, lw=max(0.45, wm * 0.42), solid_capstyle="round", alpha=0.9, zorder=8.2)

    # 支流
    for branch, w in [(trib_upper_left, 1.05), (trib_upper_right, 1.15), (trib_mid_right, 0.95),
                      (trib_tiny_l, 0.75), (trib_tiny_l2, 0.65)]:
        pts = np.array(branch)
        ax.plot(pts[:, 0], pts[:, 1], color=sc_edge, lw=w + 0.7, solid_capstyle="round", alpha=0.65, zorder=7)
        ax.plot(pts[:, 0], pts[:, 1], color=sc, lw=w, solid_capstyle="round", zorder=8)


def _draw_geophone_pins(ax, theme):
    """沿横向观测剖面绘制蓝色立体图钉式检波器阵列。"""
    left_wing = np.linspace(0, 1, 6)
    lx = 0.352 + left_wing * (0.458 - 0.352)
    ly = 0.518 - left_wing * (0.518 - 0.432) - 0.010 * np.sin(left_wing * np.pi)

    right_wing = np.linspace(0, 1, 7)
    rx = 0.486 + right_wing * (0.625 - 0.486)
    ry = 0.434 + right_wing * (0.484 - 0.434) + 0.006 * np.sin(right_wing * np.pi)

    xs = np.concatenate([lx, rx])
    ys = np.concatenate([ly, ry])

    pin_c = theme["pin_color"]
    rgb_p = np.array(mcolors.to_rgb(pin_c))
    pin_hi = tuple(np.clip(rgb_p * 0.52 + 0.48, 0, 1))
    pin_dk = tuple(np.clip(rgb_p * 0.58, 0, 1))

    for x, y in zip(xs, ys):
        # 地面接触小阴影
        ax.add_patch(mpatches.Ellipse((x - 0.003, y - 0.002), 0.009, 0.004, angle=-18,
                                      facecolor="#1a2414", alpha=0.35, edgecolor="none", zorder=8.8))
        # 金属插针
        ax.plot([x, x + 0.0022], [y, y + 0.010], color="#2a3548", lw=0.95, zorder=9)
        # 图钉底座圆环
        ax.add_patch(mpatches.Ellipse((x + 0.0026, y + 0.0105), 0.0082, 0.0044,
                                      facecolor=pin_dk, edgecolor="#14234a", lw=0.35, zorder=9.1))
        # 颈部圆柱
        ax.plot([x + 0.0026, x + 0.0038], [y + 0.0105, y + 0.0165], color=pin_c, lw=2.3, solid_capstyle="round", zorder=9.2)
        # 图钉顶部扁帽
        ax.add_patch(mpatches.Ellipse((x + 0.0042, y + 0.0172), 0.0092, 0.0048,
                                      facecolor=pin_hi, edgecolor=pin_dk, lw=0.45, zorder=9.3))


def _draw_droplet_and_snowflake(ax, theme):
    """在右上角绘制降水图标：左侧光泽水滴 + 右侧六角冰晶雪花。"""
    # --- 1. 光滑水滴 (center roughly x=0.810, y=0.840) ---
    dc = theme["droplet_color"]
    rgb_d = np.array(mcolors.to_rgb(dc))
    d_dk = tuple(np.clip(rgb_d * 0.62, 0, 1))
    d_lt = tuple(np.clip(rgb_d * 0.42 + 0.58, 0, 1))

    t = np.linspace(0, 2 * np.pi, 80)
    # 经典水滴参数方程
    dx = 0.019 * np.sin(t) * (0.98 - 0.36 * np.cos(t))
    dy = 0.029 * (-np.cos(t))
    # 尖端上移收尖
    top_m = np.cos(t) < 0
    dx[top_m] *= (1.0 - 0.25 * (-np.cos(t[top_m])) ** 1.3)
    cx, cy = 0.808, 0.840
    ax.add_patch(mpatches.Polygon(np.column_stack([cx + dx, cy + dy]), closed=True,
                                  facecolor=dc, edgecolor=d_dk, lw=1.05, zorder=10))
    # 内层高光渐变模拟
    ax.add_patch(mpatches.Polygon(np.column_stack([cx + dx * 0.72 + 0.002, cy + dy * 0.68 - 0.004]),
                                  closed=True, facecolor=d_lt, edgecolor="none", alpha=0.48, zorder=10.2))
    # 左上白高光弧点
    ax.add_patch(mpatches.Ellipse((cx - 0.0065, cy - 0.007), 0.0052, 0.011, angle=-22,
                                  facecolor="#ffffff", alpha=0.78, edgecolor="none", zorder=10.4))
    ax.add_patch(mpatches.Circle((cx - 0.0085, cy - 0.016), 0.0020, facecolor="#ffffff", alpha=0.65, zorder=10.4))

    # --- 2. 精致六重对称雪花 (center roughly x=0.866, y=0.840) ---
    sc = theme["snow_color"]
    rgb_s = np.array(mcolors.to_rgb(sc))
    s_dk = tuple(np.clip(rgb_s * 0.70, 0, 1))
    sx, sy = 0.868, 0.840
    r_main = 0.0285
    for k in range(6):
        ang = k * np.pi / 3.0 + np.pi / 6.0
        ux, uy = np.cos(ang), np.sin(ang)
        px, py = -uy, ux
        # 主轴
        ax.plot([sx, sx + r_main * ux], [sy, sy + r_main * uy], color=s_dk, lw=2.3, solid_capstyle="round", zorder=9.9)
        ax.plot([sx, sx + r_main * ux], [sy, sy + r_main * uy], color=sc, lw=1.45, solid_capstyle="round", zorder=10.1)
        # 两级V形侧枝
        for f_r, f_l in [(0.42, 0.0115), (0.72, 0.0095)]:
            bx, by = sx + r_main * f_r * ux, sy + r_main * f_r * uy
            for sgn in (-1, 1):
                ang2 = ang + sgn * np.pi / 3.2
                ex, ey = bx + f_l * np.cos(ang2), by + f_l * np.sin(ang2)
                ax.plot([bx, ex], [by, ey], color=s_dk, lw=1.65, solid_capstyle="round", zorder=9.9)
                ax.plot([bx, ex], [by, ey], color=sc, lw=0.95, solid_capstyle="round", zorder=10.1)
        # 末梢小菱点
        ax.plot(sx + r_main * ux, sy + r_main * uy, marker="o", ms=1.8, color="#e6f4ff",
                markeredgecolor=s_dk, markeredgewidth=0.35, zorder=10.2)
    # 中心小六边形环
    hex_t = np.linspace(0, 2 * np.pi, 7)
    ax.plot(sx + 0.0055 * np.cos(hex_t), sy + 0.0055 * np.sin(hex_t), color=s_dk, lw=1.1, zorder=10.2)
    ax.fill(sx + 0.0040 * np.cos(hex_t), sy + 0.0040 * np.sin(hex_t), color="#eef8ff", edgecolor="none", zorder=10.3)


def _draw_curved_branch_arrow(ax, centerline, w_start, w_end, head_len, head_w, theme, zorder=11):
    """绘制光滑渐细且带高光与暗边的立体弧形箭头。"""
    pts = np.asarray(centerline, dtype=float)
    # 用 Catmull-Rom / 二次平滑加密曲线点
    n_dense = 60
    s_orig = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    s_dense = np.linspace(0, s_orig[-1], n_dense)
    cx = np.interp(s_dense, s_orig, pts[:, 0])
    cy = np.interp(s_dense, s_orig, pts[:, 1])
    # 平滑滤波
    kern = np.array([0.15, 0.70, 0.15])
    for _ in range(6):
        cx[1:-1] = np.convolve(cx, kern, mode="valid")
        cy[1:-1] = np.convolve(cy, kern, mode="valid")

    # 减去箭头头部长度形成箭杆
    s_full = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(cx), np.diff(cy)))])
    cut_s = max(0.0, s_full[-1] - head_len)
    shaft_mask = s_full <= cut_s
    sx, sy = cx[shaft_mask], cy[shaft_mask]
    # 精确插入切点
    if len(sx) < 2:
        return
    dx = np.gradient(sx)
    dy = np.gradient(sy)
    dnorm = np.hypot(dx, dy) + 1e-12
    nx, ny = -dy / dnorm, dx / dnorm

    ws = np.linspace(w_start, w_end, len(sx))
    left = np.column_stack([sx + nx * ws, sy + ny * ws])
    right = np.column_stack([sx - nx * ws, sy - ny * ws])

    # 箭头三角形
    tip = np.array([cx[-1], cy[-1]])
    base_pt = np.array([sx[-1], sy[-1]])
    tvec = tip - base_pt
    tn = np.linalg.norm(tvec) + 1e-12
    tx, ty = tvec / tn
    hnx, hny = -ty, tx
    head_l = base_pt + np.array([hnx, hny]) * head_w
    head_r = base_pt - np.array([hnx, hny]) * head_w
    head_mid_l = base_pt + np.array([tx, ty]) * (head_len * 0.14) + np.array([hnx, hny]) * (w_end * 0.95)
    head_mid_r = base_pt + np.array([tx, ty]) * (head_len * 0.14) - np.array([hnx, hny]) * (w_end * 0.95)

    poly = np.vstack([left, head_mid_l, head_l, tip, head_r, head_mid_r, right[::-1]])
    ax.add_patch(mpatches.Polygon(poly, closed=True, facecolor=theme["arrow_main"],
                                  edgecolor=theme["arrow_dark"], lw=0.9, joinstyle="round", zorder=zorder))
    # 内部高光条带形成圆润 3D 管感
    hi_l = np.column_stack([sx + nx * ws * 0.42, sy + ny * ws * 0.42])
    hi_r = np.column_stack([sx - nx * ws * 0.08, sy - ny * ws * 0.08])
    hi_poly = np.vstack([hi_l, hi_r[::-1]])
    ax.add_patch(mpatches.Polygon(hi_poly, closed=True, facecolor=theme["arrow_hi"],
                                  edgecolor="none", alpha=0.52, zorder=zorder + 0.1))


def _draw_precipitation_arrows(ax, theme):
    """绘制从降水图标下方分叉为三股的立体红色径流箭头（地表快流/浅层土壤/地下潜流）。"""
    # 分支 1（上）：进入右侧坡面浅层快流区
    b1 = [
        (0.840, 0.798),
        (0.838, 0.715),
        (0.832, 0.640),
        (0.812, 0.592),
        (0.774, 0.562),
        (0.712, 0.546),
    ]
    # 分支 2（中）：进入右剖面表土层
    b2 = [
        (0.840, 0.785),
        (0.838, 0.695),
        (0.832, 0.618),
        (0.816, 0.558),
        (0.784, 0.520),
        (0.742, 0.496),
        (0.706, 0.482),
    ]
    # 分支 3（下）：深入基岩裂缝区（地下潜流）
    b3 = [
        (0.840, 0.775),
        (0.838, 0.672),
        (0.834, 0.578),
        (0.826, 0.498),
        (0.808, 0.436),
        (0.776, 0.402),
        (0.728, 0.386),
        (0.692, 0.380),
    ]

    # 先画主干上端宽口无缝衔接
    _draw_curved_branch_arrow(ax, b3, w_start=0.0115, w_end=0.0068, head_len=0.044, head_w=0.022, theme=theme, zorder=10.6)
    _draw_curved_branch_arrow(ax, b2, w_start=0.0112, w_end=0.0066, head_len=0.040, head_w=0.021, theme=theme, zorder=10.8)
    _draw_curved_branch_arrow(ax, b1, w_start=0.0128, w_end=0.0074, head_len=0.044, head_w=0.023, theme=theme, zorder=11.0)
    # 遮盖主干顶端分叉拼缝，形成一体成型立体感
    trunk = np.array([
        (0.8255, 0.802),
        (0.8545, 0.802),
        (0.8475, 0.675),
        (0.8280, 0.675),
    ])
    ax.add_patch(mpatches.Polygon(trunk, closed=True, facecolor=theme["arrow_main"], edgecolor="none", zorder=11.1))
    trunk_hi = np.array([
        (0.835, 0.799),
        (0.846, 0.799),
        (0.841, 0.680),
        (0.833, 0.680),
    ])
    ax.add_patch(mpatches.Polygon(trunk_hi, closed=True, facecolor=theme["arrow_hi"], edgecolor="none", alpha=0.45, zorder=11.2))
    ax.plot([0.8255, 0.8280], [0.802, 0.675], color=theme["arrow_dark"], lw=0.85, zorder=11.3)
    ax.plot([0.8545, 0.8475], [0.802, 0.675], color=theme["arrow_dark"], lw=0.85, zorder=11.3)
    ax.plot([0.8255, 0.8545], [0.802, 0.802], color=theme["arrow_dark"], lw=0.85, zorder=11.3)


def _draw_elevation_colorbar(ax, theme):
    """左上角高程渐变色条与刻度标签。"""
    x0, y0, w, h = 0.098, 0.695, 0.038, 0.168
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    ax.imshow(
        grad,
        extent=[x0, x0 + w, y0, y0 + h],
        origin="lower",
        aspect="auto",
        cmap=theme["elev_cmap"],
        interpolation="bilinear",
        zorder=10,
    )
    ax.add_patch(mpatches.Rectangle((x0, y0), w, h, facecolor="none", edgecolor="#9aa0a3", lw=0.65, zorder=10.2))
    ax.text(x0 + w * 0.95, y0 + h + 0.020, "高程", fontsize=15.5, fontweight="bold",
            color="#0d0d0d", ha="center", va="bottom", zorder=11)
    ax.text(x0 + w + 0.012, y0 + h - 0.022, "1650 m", fontsize=14.0, color="#1a1a1a",
            ha="left", va="center", zorder=11)
    ax.text(x0 + w + 0.012, y0 + 0.022, "1590 m", fontsize=14.0, color="#1a1a1a",
            ha="left", va="center", zorder=11)


def _draw_scale_bar(ax):
    """右下角黑白分段比例尺（0, 0.05, 0.1, 0.2 英里）。"""
    x0, y0, total_w, h = 0.515, 0.054, 0.298, 0.0125
    segs = [
        (0.00, 0.25, "#0d0d0d"),
        (0.25, 0.50, "#ffffff"),
        (0.50, 0.75, "#0d0d0d"),
        (0.75, 1.00, "#ffffff"),
    ]
    for f0, f1, fc in segs:
        ax.add_patch(mpatches.Rectangle((x0 + f0 * total_w, y0), (f1 - f0) * total_w, h,
                                        facecolor=fc, edgecolor="#0d0d0d", lw=0.9, zorder=10))
    ticks = [(0.00, "0"), (0.25, "0.05"), (0.50, "0.1"), (1.00, "0.2")]
    for frac, lbl in ticks:
        ax.text(x0 + frac * total_w, y0 + h + 0.009, lbl, fontsize=11.0, color="#121212",
                ha="center", va="bottom", zorder=11)
    ax.text(x0 + total_w + 0.010, y0 + h * 0.40, "英里", fontsize=11.5, color="#121212",
            ha="left", va="center", zorder=11)


def build_figure():
    theme = _get_theme()

    # 精确保持参考图 833x786 的纵横比 (AR = 1.0598)
    fig = plt.figure(figsize=(8.33, 7.86), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    ax.set_facecolor("#FFFFFF")

    # 1) 流域几何外轮廓
    poly, fl_top, fr_top = _build_watershed_boundary()

    # 构造前左剖面与前右剖面底缘（自然起伏的底部岩石边界）
    s_l = np.linspace(0, 1, len(fl_top))
    fl_depth = 0.125 - 0.048 * s_l + 0.006 * np.sin(s_l * 13.0)
    # 出口底端与右壁底端严密拼接
    fl_bot = np.column_stack([fl_top[:, 0] + 0.008 * (1 - s_l), fl_top[:, 1] - fl_depth])
    fl_bot[-1] = np.array([0.440, 0.128])

    # 右壁完整覆盖底出口至右折肩 (0.802, 0.596) 的陡直剖面，托衬地下潜流与箭头
    s_r = np.linspace(0, 1, len(fr_top))
    fr_depth = 0.074 + 0.140 * (s_r ** 0.75) - 0.016 * (s_r ** 3) + 0.008 * np.sin(s_r * 11.0)
    fr_bot = np.column_stack([fr_top[:, 0] - 0.008 * (s_r ** 1.2), fr_top[:, 1] - fr_depth])
    fr_bot[0] = fl_bot[-1]

    # 2) 先画地形底阴影增加悬浮感
    shadow_poly = np.vstack([
        fl_bot + np.array([-0.002, -0.005]),
        fr_bot[1:] + np.array([0.005, -0.006]),
    ])
    ax.plot(shadow_poly[:, 0], shadow_poly[:, 1], color="#cfd4d6", lw=3.8, alpha=0.35, zorder=1)

    # 3) 绘制前后两侧地层剖面壁
    _draw_stratified_wall(ax, fl_top, fl_bot, wall_side="left", theme=theme, seed=101)
    _draw_stratified_wall(ax, fr_top, fr_bot, wall_side="right", theme=theme, seed=207)

    # 4) 绘制顶面 3D TIN 高程地形
    _draw_top_terrain(ax, poly, theme)

    # 5) 绘制流域浅蓝 Y 型溪流网络
    _draw_stream_network(ax, theme)

    # 6) 绘制检波器蓝图钉阵列
    _draw_geophone_pins(ax, theme)

    # 7) 绘制顶部标注：面板号 B、高程色条、降水图标与三股红箭头、比例尺
    ax.text(0.055, 0.928, "B", fontsize=17.5, fontweight="bold", color="#0c0c0c", ha="center", va="center", zorder=12)
    _draw_elevation_colorbar(ax, theme)
    ax.text(0.840, 0.916, "降水", fontsize=15.5, fontweight="bold", color="#0c0c0c", ha="center", va="bottom", zorder=12)
    _draw_droplet_and_snowflake(ax, theme)
    _draw_precipitation_arrows(ax, theme)
    _draw_scale_bar(ax)

    # 8) 关键水文术语中文标注（带细腻描边确保顶刊级可读性）
    dark_halo = [mpe.withStroke(linewidth=1.8, foreground="#241008", alpha=0.52)]
    rock_halo = [mpe.withStroke(linewidth=2.0, foreground="#1e1e1e", alpha=0.58)]
    soft_light_halo = [mpe.withStroke(linewidth=1.8, foreground="#cde69e", alpha=0.45)]

    ax.text(
        0.562,
        0.692,
        "溪流径流",
        fontsize=16.0,
        fontweight="bold",
        color=theme["stream_text_color"],
        ha="center",
        va="center",
        path_effects=dark_halo,
        zorder=13,
    )

    ax.text(
        0.720,
        0.608,
        "浅层快流",
        fontsize=15.0,
        fontweight="bold",
        color=theme["quick_text_color"],
        rotation=26,
        ha="center",
        va="center",
        path_effects=dark_halo,
        zorder=13,
    )

    ax.text(
        0.678,
        0.415,
        "地下潜流",
        fontsize=14.8,
        fontweight="bold",
        color=theme["sub_text_color"],
        rotation=33,
        ha="center",
        va="center",
        path_effects=rock_halo,
        zorder=13,
    )

    ax.text(
        0.340,
        0.432,
        "检波器",
        fontsize=15.2,
        fontweight="bold",
        color="#0e120a",
        ha="center",
        va="center",
        path_effects=soft_light_halo,
        zorder=13,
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
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
