# -*- coding: utf-8 -*-
"""
双工况高维流形降维（UMAP）多簇群散点结构对照图
复刻自 Cell 顶刊双条件 UMAP 聚类图（通用脱敏中文版）
支持通过环境变量 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.patches import Circle, FancyBboxPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 原图精确采样的 22 个状态簇群配色
CLUSTER_KEYS = [
    "C0_blue",
    "C1_paneth",
    "C2_isth",
    "C3_secP",
    "C4_goblet",
    "C5_ee",
    "C6_micro",
    "C7_bot1",
    "C8_bot2",
    "C9_bot3",
    "C10_mid1",
    "C11_mid2",
    "C12_mid3",
    "C13_mid4",
    "C14_mid5",
    "C15_mt1",
    "C16_mt2",
    "C17_mt3",
    "C18_mt4",
    "C19_mt5",
    "C20_top1",
    "C21_top2",
]

DEFAULT_HEX = {
    "C0_blue": "#325A9C",
    "C1_paneth": "#1BBE4E",
    "C2_isth": "#DDA0FD",
    "C3_secP": "#B00DA1",
    "C4_goblet": "#F8A19F",
    "C5_ee": "#FBE426",
    "C6_micro": "#FA0086",
    "C7_bot1": "#FEAF16",
    "C8_bot2": "#90AE1C",
    "C9_bot3": "#85660C",
    "C10_mid1": "#F6222E",
    "C11_mid2": "#3283FE",
    "C12_mid3": "#B10068",
    "C13_mid4": "#1BFFCE",
    "C14_mid5": "#1C8356",
    "C15_mt1": "#E3E1E4",
    "C16_mt2": "#16FF32",
    "C17_mt3": "#2DD9FF",
    "C18_mt4": "#AA0DFE",
    "C19_mt5": "#C4451C",
    "C20_top1": "#5A5156",
    "C21_top2": "#FF00FA",
}

DEFAULT_PILLS = ("#868686", "#65A630")


def _resolve_colors():
    """默认严格还原原图 22 色；仅在换色环境变量非空时切换为新色板。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not (pal_env or custom_env or cmap_env):
        return dict(DEFAULT_HEX), DEFAULT_PILLS

    base_pal = list(get_palette("auto"))
    n_tot = len(CLUSTER_KEYS)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, n_tot)]
        # 打散相邻序号避免大簇同色
        perm = [(i * 7) % n_tot for i in range(n_tot)]
        color_map = {k: cols[perm[i]] for i, k in enumerate(CLUSTER_KEYS)}
        pill_colors = (to_hex(cmap(0.28)), to_hex(cmap(0.76)))
    else:
        if len(base_pal) < 4:
            base_pal = base_pal + ["#4E79A7", "#E15759", "#76B7B2", "#F28E2B"]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", base_pal, N=256)
        cols = [to_hex(cmap(v)) for v in np.linspace(0.02, 0.98, n_tot)]
        # 前几个主簇直接取离散主色以获得高辨识度
        color_map = {}
        for i, k in enumerate(CLUSTER_KEYS):
            if i < len(base_pal):
                color_map[k] = base_pal[i]
            else:
                color_map[k] = cols[(i * 5) % n_tot]
        pill_colors = (base_pal[0], base_pal[min(2, len(base_pal) - 1)])

    return color_map, pill_colors


def _sample_gmm(rng, components, n_total, jitter=0.0, r_clip=1.95):
    """按 (weight, mx, my, s1, s2, angle_deg) 采样二维旋转高斯混合点云，并柔化尾部毛刺。"""
    weights = np.array([c[0] for c in components], dtype=float)
    weights = weights / weights.sum()
    counts = rng.multinomial(n_total, weights)
    pts = []
    for (w, mx, my, s1, s2, ang), cnt in zip(components, counts):
        if cnt <= 0:
            continue
        th = np.deg2rad(ang)
        c, s = np.cos(th), np.sin(th)
        z = rng.normal(size=(cnt, 2))
        if r_clip is not None:
            # 拒绝采样（不堆叠边界硬壳），保留真实柔和的 UMAP 高密边缘
            r = np.hypot(z[:, 0], z[:, 1])
            over = r > r_clip
            iters = 0
            while np.any(over) and iters < 6:
                z[over] = rng.normal(size=(int(over.sum()), 2))
                r = np.hypot(z[:, 0], z[:, 1])
                over = r > r_clip
                iters += 1
            if np.any(over):
                scale = (r_clip * rng.uniform(0.55, 0.98, size=int(over.sum()))) / (r[over] + 1e-9)
                z[over, 0] *= scale
                z[over, 1] *= scale
        z[:, 0] *= s1
        z[:, 1] *= s2
        rot = np.array([[c, -s], [s, c]])
        xy = z @ rot.T + np.array([mx, my])
        if jitter > 0:
            xy += rng.normal(scale=jitter, size=xy.shape)
        pts.append(xy)
    return np.vstack(pts) if pts else np.empty((0, 2))


def _sample_band(rng, p0, p1, n, width_n=0.008, bulge=0.0, taper=1.0):
    """沿二次弯曲路径采样带状点云（用于桥接细丝与分支轨迹）。"""
    t = rng.uniform(0.0, 1.0, size=n)
    t = np.clip(t + rng.normal(0, 0.02, size=n), 0.0, 1.0)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / L, dx / L
    # 沿曲线法向偏移
    w = width_n * (1.0 + (taper - 1.0) * (1.0 - np.abs(2 * t - 1)))
    off = rng.normal(0.0, w, size=n) + bulge * 4.0 * t * (1.0 - t)
    x = p0[0] + dx * t + nx * off
    y = p0[1] + dy * t + ny * off
    return np.column_stack([x, y])


def _sample_arc(rng, cx, cy, r_mid, th0_deg, th1_deg, n, r_std=0.03):
    """沿圆弧采样点云（用于形成平滑拱形主轨迹外缘与内缘）。"""
    th = np.deg2rad(rng.uniform(th0_deg, th1_deg, size=n))
    r = r_mid + rng.normal(0.0, r_std, size=n)
    return np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th)])


# 精确拟合后的两工况簇群参数表 (权重, mx, my, s1, s2, angle_deg)
# 坐标系: x in [0, 1], y in [0, 1]（底向顶递增，严格对齐原图宽高比）
SPEC_LEFT = {
    "C0_blue": (
        1650,
        [(0.62, 0.088, 0.365, 0.039, 0.027, 170), (0.38, 0.044, 0.456, 0.036, 0.017, 86)],
    ),
    "C1_paneth": (
        95,
        [(0.68, 0.296, 0.262, 0.014, 0.005, -149), (0.32, 0.560, 0.675, 0.055, 0.028, 100)],
    ),
    "C2_isth": (
        2350,
        [(0.82, 0.125, 0.542, 0.068, 0.026, 75), (0.18, 0.088, 0.478, 0.032, 0.022, 68)],
    ),
    "C3_secP": (
        340,
        [(0.18, 0.590, 0.605, 0.095, 0.045, 130)],
    ),
    "C4_goblet": (
        1350,
        [(0.86, 0.395, 0.062, 0.044, 0.015, 177), (0.14, 0.432, 0.088, 0.018, 0.012, 130)],
    ),
    "C5_ee": (
        95,
        [(1.0, 0.070, 0.184, 0.040, 0.004, 71)],
    ),
    "C6_micro": (
        65,
        [(0.86, 0.399, 0.448, 0.009, 0.006, 71), (0.14, 0.340, 0.460, 0.014, 0.008, 150)],
    ),
    "C7_bot1": (
        2150,
        [(0.52, 0.382, 0.728, 0.040, 0.021, 137), (0.48, 0.312, 0.788, 0.050, 0.019, -155)],
    ),
    "C8_bot2": (
        2550,
        [(0.62, 0.222, 0.686, 0.045, 0.027, 63), (0.38, 0.252, 0.806, 0.046, 0.018, 48)],
    ),
    "C9_bot3": (
        580,
        [(1.0, 0.268, 0.722, 0.062, 0.017, -148)],
    ),
    "C10_mid1": (
        3450,
        [
            (0.50, 0.686, 0.742, 0.050, 0.033, 153),
            (0.32, 0.598, 0.810, 0.036, 0.028, 166),
            (0.18, 0.658, 0.665, 0.075, 0.026, 136),
        ],
    ),
    "C11_mid2": (
        2850,
        [
            (0.38, 0.395, 0.888, 0.050, 0.020, -152),
            (0.34, 0.510, 0.892, 0.040, 0.026, 178),
            (0.28, 0.456, 0.838, 0.036, 0.032, -157),
        ],
    ),
    "C12_mid3": (
        2250,
        [(0.51, 0.498, 0.758, 0.046, 0.026, 170), (0.49, 0.518, 0.682, 0.045, 0.028, 171)],
    ),
    "C13_mid4": (
        2550,
        [(0.70, 0.674, 0.870, 0.068, 0.021, 148), (0.30, 0.528, 0.946, 0.056, 0.011, 170)],
    ),
    "C14_mid5": (
        420,
        [(0.72, 0.662, 0.712, 0.058, 0.040, 129), (0.28, 0.818, 0.480, 0.042, 0.028, 70)],
    ),
    "C15_mt1": (
        4200,
        [
            (0.68, 0.674, 0.512, 0.095, 0.046, 152),
            (0.32, 0.625, 0.578, 0.088, 0.054, 148),
        ],
    ),
    "C16_mt2": (
        1350,
        [(0.78, 0.548, 0.480, 0.058, 0.021, 107), (0.22, 0.546, 0.640, 0.085, 0.020, 62)],
    ),
    "C17_mt3": (
        2200,
        [(0.66, 0.812, 0.625, 0.048, 0.032, 65), (0.34, 0.786, 0.742, 0.086, 0.020, 141)],
    ),
    "C18_mt4": (
        780,
        [(0.74, 0.695, 0.580, 0.068, 0.026, 134), (0.26, 0.728, 0.618, 0.090, 0.040, 90)],
    ),
    "C19_mt5": (
        820,
        [
            (0.36, 0.646, 0.720, 0.058, 0.042, 125),
            (0.34, 0.562, 0.628, 0.058, 0.028, 130),
            (0.30, 0.598, 0.488, 0.028, 0.015, 162),
        ],
    ),
    "C20_top1": (
        3600,
        [(0.86, 0.884, 0.472, 0.062, 0.036, 82), (0.14, 0.866, 0.422, 0.042, 0.032, 65)],
    ),
    "C21_top2": (
        2950,
        [(0.52, 0.674, 0.356, 0.044, 0.032, 149), (0.48, 0.788, 0.340, 0.045, 0.030, 173)],
    ),
}

SPEC_RIGHT = {
    "C0_blue": (
        1850,
        [(0.64, 0.086, 0.372, 0.041, 0.028, 168), (0.36, 0.046, 0.462, 0.038, 0.018, 86)],
    ),
    "C1_paneth": (
        130,
        [(0.58, 0.296, 0.266, 0.016, 0.005, -140), (0.42, 0.576, 0.640, 0.072, 0.036, 98)],
    ),
    "C2_isth": (
        2450,
        [(0.80, 0.128, 0.550, 0.070, 0.027, 80), (0.20, 0.092, 0.485, 0.034, 0.024, 70)],
    ),
    "C3_secP": (
        420,
        [(0.20, 0.610, 0.630, 0.090, 0.048, 142)],
    ),
    "C4_goblet": (
        1650,
        [(0.86, 0.388, 0.068, 0.047, 0.017, 170), (0.14, 0.424, 0.096, 0.020, 0.013, 128)],
    ),
    "C5_ee": (
        115,
        [(1.0, 0.068, 0.188, 0.040, 0.005, 72)],
    ),
    "C6_micro": (
        85,
        [(0.84, 0.394, 0.450, 0.010, 0.007, 152), (0.16, 0.338, 0.464, 0.016, 0.008, 145)],
    ),
    "C7_bot1": (
        2050,
        [(0.52, 0.382, 0.728, 0.041, 0.022, 126), (0.48, 0.304, 0.790, 0.048, 0.018, -156)],
    ),
    "C8_bot2": (
        2750,
        [(0.61, 0.220, 0.692, 0.046, 0.031, 74), (0.39, 0.252, 0.818, 0.052, 0.017, -140)],
    ),
    "C9_bot3": (
        640,
        [(1.0, 0.274, 0.734, 0.062, 0.017, -148)],
    ),
    "C10_mid1": (
        3450,
        [
            (0.52, 0.672, 0.738, 0.049, 0.038, -163),
            (0.36, 0.598, 0.814, 0.038, 0.030, 170),
            (0.12, 0.718, 0.630, 0.078, 0.036, 159),
        ],
    ),
    "C11_mid2": (
        3050,
        [
            (0.58, 0.472, 0.870, 0.046, 0.031, -144),
            (0.36, 0.392, 0.896, 0.046, 0.019, -150),
            (0.06, 0.456, 0.772, 0.078, 0.048, 164),
        ],
    ),
    "C12_mid3": (
        2550,
        [(0.54, 0.494, 0.758, 0.047, 0.028, 174), (0.46, 0.508, 0.676, 0.040, 0.030, -172)],
    ),
    "C13_mid4": (
        2550,
        [(0.60, 0.574, 0.928, 0.072, 0.017, 158), (0.40, 0.706, 0.860, 0.050, 0.019, 134)],
    ),
    "C14_mid5": (
        360,
        [(0.74, 0.625, 0.702, 0.082, 0.045, 152), (0.26, 0.808, 0.482, 0.034, 0.018, 118)],
    ),
    "C15_mt1": (
        4100,
        [
            (0.70, 0.684, 0.512, 0.095, 0.046, 153),
            (0.30, 0.622, 0.572, 0.088, 0.054, 150),
        ],
    ),
    "C16_mt2": (
        2150,
        [
            (0.45, 0.516, 0.538, 0.038, 0.028, 106),
            (0.38, 0.556, 0.436, 0.046, 0.021, 136),
            (0.17, 0.539, 0.654, 0.088, 0.040, 54),
        ],
    ),
    "C17_mt3": (
        2050,
        [(0.86, 0.806, 0.655, 0.060, 0.030, 98), (0.14, 0.778, 0.740, 0.065, 0.022, 136)],
    ),
    "C18_mt4": (
        980,
        [(0.66, 0.708, 0.670, 0.072, 0.050, 53), (0.34, 0.752, 0.554, 0.076, 0.042, 57)],
    ),
    "C19_mt5": (
        850,
        [
            (0.50, 0.610, 0.674, 0.068, 0.052, 56),
            (0.28, 0.598, 0.484, 0.028, 0.016, -170),
            (0.22, 0.632, 0.786, 0.046, 0.038, 120),
        ],
    ),
    "C20_top1": (
        3550,
        [(0.86, 0.880, 0.476, 0.063, 0.036, 83), (0.14, 0.862, 0.425, 0.042, 0.032, 65)],
    ),
    "C21_top2": (
        2800,
        [(0.54, 0.674, 0.358, 0.045, 0.036, 150), (0.46, 0.788, 0.340, 0.045, 0.027, 177)],
    ),
}


def _generate_condition_cloud(seed, spec, is_right=False):
    """生成单工况全套 22 簇散点数据，含细长分支桥、外拱平滑过渡与内部自然混杂。"""
    rng = np.random.default_rng(seed)
    all_x, all_y, all_k = [], [], []

    def add_pts(key, xy):
        if len(xy) == 0:
            return
        # 严格限制在合法绘图区域内
        mask = (xy[:, 0] >= 0.0) & (xy[:, 0] <= 1.0) & (xy[:, 1] >= 0.0) & (xy[:, 1] <= 1.0)
        xy = xy[mask]
        all_x.append(xy[:, 0])
        all_y.append(xy[:, 1])
        all_k.extend([key] * len(xy))

    # 1. GMM 主体采样（柔和拒绝采样截断，呈现自然饱满的 UMAP 高密边缘）
    for key in CLUSTER_KEYS:
        n_tot, comps = spec[key]
        clip_r = 2.00 if key in ("C20_top1", "C21_top2", "C13_mid4", "C4_goblet", "C0_blue", "C17_mt3") else 2.25
        xy = _sample_gmm(rng, comps, n_tot, jitter=0.0028, r_clip=clip_r)
        add_pts(key, xy)

    # 2. 精确添加标志性细长几何桥与平滑拱形外缘
    # (a) Secretory P 品紫斜桥：连接深蓝基底右下角到浅粉末端岛左侧
    bridge_n = 300 if not is_right else 360
    add_pts("C3_secP", _sample_band(rng, (0.125, 0.315), (0.315, 0.130), bridge_n, width_n=0.0033))
    # 少许品紫散点延续到浅粉顶端
    add_pts("C3_secP", _sample_band(rng, (0.310, 0.132), (0.352, 0.104), 50, width_n=0.0052))

    # (b) Enteroendocrine 亮黄细条（左下角孤立斜枝）
    add_pts("C5_ee", _sample_band(rng, (0.042, 0.128), (0.092, 0.250), 90, width_n=0.0032))
    add_pts("C1_paneth", _sample_band(rng, (0.056, 0.145), (0.070, 0.175), 14, width_n=0.0026))

    # (c) 亮青外拱上缘 + 天蓝右外缘（塑造顶刊级平滑饱满的流形外轮廓）
    add_pts("C13_mid4", _sample_arc(rng, 0.56, 0.72, 0.228, 52, 108, 480, r_std=0.012))
    add_pts("C17_mt3", _sample_arc(rng, 0.62, 0.58, 0.246, -18, 45, 420, r_std=0.014))

    # (d) 橄榄绿与浅紫之间的平滑左肩过渡
    add_pts("C8_bot2", _sample_band(rng, (0.145, 0.635), (0.255, 0.805), 460, width_n=0.019, bulge=-0.022))
    add_pts("C2_isth", _sample_band(rng, (0.068, 0.445), (0.165, 0.635), 350, width_n=0.017, bulge=-0.012))

    # (e) 深蓝基地底部微微鼓包
    add_pts("C0_blue", _sample_arc(rng, 0.095, 0.390, 0.042, 155, 290, 290, r_std=0.012))

    # (f) 底部电紫外弧与浅灰内凹平滑过渡
    add_pts("C21_top2", _sample_band(rng, (0.610, 0.340), (0.835, 0.335), 430, width_n=0.017, bulge=-0.024))
    add_pts("C20_top1", _sample_band(rng, (0.860, 0.365), (0.908, 0.545), 420, width_n=0.022, bulge=0.026))

    # (g) 浅绿左侧内弧（贴合浅灰左缘，原图非常有辨识度）
    g_n = 460 if not is_right else 680
    add_pts("C16_mt2", _sample_band(rng, (0.502, 0.562), (0.578, 0.368), g_n, width_n=0.014, bulge=-0.015))

    # (h) 主团中央离散杂散微点（还原真实 UMAP 的自然边界混合）
    for key, n_sp in [("C12_mid3", 130), ("C10_mid1", 160), ("C18_mt4", 120), ("C19_mt5", 95), ("C14_mid5", 95), ("C11_mid2", 120)]:
        # 在主团核心区域小范围散播
        xy = rng.normal(loc=[0.60, 0.62], scale=[0.10, 0.10], size=(n_sp, 2))
        add_pts(key, xy)

    # (i) 少量左上/左下极稀疏离群点
    add_pts("C2_isth", rng.normal(loc=[0.11, 0.65], scale=[0.020, 0.028], size=(24, 2)))
    add_pts("C0_blue", rng.normal(loc=[0.04, 0.52], scale=[0.015, 0.018], size=(22, 2)))

    xs = np.concatenate(all_x)
    ys = np.concatenate(all_y)
    ks = np.array(all_k)

    # 分层 + 局部打乱：先铺底部/背景浅灰，再随机打乱全部前景点云以呈现真实重叠渗透
    bg_mask = ks == "C15_mt1"
    fg_idx = np.where(~bg_mask)[0]
    bg_idx = np.where(bg_mask)[0]
    rng.shuffle(bg_idx)
    rng.shuffle(fg_idx)

    # 为避免极少量浅灰压死高亮簇，先绘 70% 浅灰，再绘打乱的其余点（含 30% 浅灰）
    cut = int(len(bg_idx) * 0.68)
    mix_idx = np.concatenate([fg_idx, bg_idx[cut:]])
    rng.shuffle(mix_idx)
    order = np.concatenate([bg_idx[:cut], mix_idx])
    return xs[order], ys[order], ks[order]


def build_figure():
    color_map, pill_colors = _resolve_colors()

    fig = plt.figure(figsize=(14.42, 10.30), facecolor="#FFFFFF")

    # 顶角标号 A 与居中主标题
    fig.text(
        0.042,
        0.920,
        "A",
        fontsize=38,
        fontweight="bold",
        color="#0D0D0D",
        va="center",
        ha="left",
    )
    fig.text(
        0.505,
        0.920,
        "双工况高维流形降维（UMAP）多簇群散点结构对照图",
        fontsize=23.5,
        fontweight="bold",
        color="#111111",
        va="center",
        ha="center",
    )

    # 三列顶刊级图例（文字右对齐，右侧单圆点或多圆点横向并排）
    ax_leg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    dot_r_x = 0.0076
    # 修正椭圆纵横比使圆点在 14.42x10.30 画布上为正圆
    aspect_fig = 14.42 / 10.30
    dot_r_y = dot_r_x * aspect_fig
    step_x = 0.0172

    def draw_dot(cx, cy, hx):
        # Ellipse 以保持正圆视觉
        from matplotlib.patches import Ellipse

        e = Ellipse(
            (cx, cy),
            width=2 * dot_r_x,
            height=2 * dot_r_y,
            facecolor=hx,
            edgecolor="none",
            zorder=5,
        )
        ax_leg.add_patch(e)

    legend_rows_y = [0.818, 0.775, 0.732, 0.689]

    col1 = [
        ("基准核心簇", ["C0_blue"]),
        ("稳态支持簇", ["C1_paneth"]),
        ("过渡先导簇", ["C2_isth"]),
    ]
    col2 = [
        ("分支源头簇", ["C3_secP"]),
        ("末端分支簇", ["C4_goblet"]),
        ("稀疏脉冲簇", ["C5_ee"]),
        ("离散微簇", ["C6_micro"]),
    ]
    col3 = [
        ("低阶稳态簇组", ["C7_bot1", "C8_bot2", "C9_bot3"]),
        ("中阶演化簇组", ["C10_mid1", "C11_mid2", "C12_mid3", "C13_mid4", "C14_mid5"]),
        ("中高阶演化簇组", ["C15_mt1", "C16_mt2", "C17_mt3", "C18_mt4", "C19_mt5"]),
        ("高阶终端簇组", ["C20_top1", "C21_top2"]),
    ]

    leg_fs = 15.8
    # 左列
    for i, (label, keys) in enumerate(col1):
        ry = legend_rows_y[i]
        ax_leg.text(0.320, ry, label, fontsize=leg_fs, color="#181818", va="center", ha="right")
        for j, k in enumerate(keys):
            draw_dot(0.338 + j * step_x, ry, color_map[k])

    # 中列
    for i, (label, keys) in enumerate(col2):
        ry = legend_rows_y[i]
        ax_leg.text(0.528, ry, label, fontsize=leg_fs, color="#181818", va="center", ha="right")
        for j, k in enumerate(keys):
            draw_dot(0.546 + j * step_x, ry, color_map[k])

    # 右列
    for i, (label, keys) in enumerate(col3):
        ry = legend_rows_y[i]
        ax_leg.text(0.758, ry, label, fontsize=leg_fs, color="#181818", va="center", ha="right")
        for j, k in enumerate(keys):
            draw_dot(0.776 + j * step_x, ry, color_map[k])

    # 左右 UMAP 散点子图
    ax_l = fig.add_axes([0.128, 0.128, 0.404, 0.532], frameon=False)
    ax_r = fig.add_axes([0.548, 0.128, 0.404, 0.532], frameon=False)

    for ax, seed, spec, is_right in [
        (ax_l, 202501, SPEC_LEFT, False),
        (ax_r, 202502, SPEC_RIGHT, True),
    ]:
        xs, ys, ks = _generate_condition_cloud(seed, spec, is_right=is_right)
        cs = [color_map[k] for k in ks]
        ax.scatter(
            xs,
            ys,
            c=cs,
            s=10.5,
            marker="o",
            edgecolors="none",
            linewidths=0,
            alpha=0.96,
            rasterized=False,
        )
        ax.set_xlim(-0.02, 1.01)
        ax.set_ylim(0.0, 1.02)
        ax.set_xticks([])
        ax.set_yticks([])

    # 左下角 L 形箭头坐标轴 (UMAP1 / UMAP2)
    ox, oy = 0.118, 0.098
    alen_x = 0.066
    alen_y = alen_x * aspect_fig
    ax_leg.annotate(
        "",
        xy=(ox + alen_x, oy),
        xytext=(ox, oy),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.7, mutation_scale=12),
    )
    ax_leg.annotate(
        "",
        xy=(ox, oy + alen_y),
        xytext=(ox, oy),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.7, mutation_scale=12),
    )
    ax_leg.text(
        ox + alen_x * 0.48,
        oy - 0.029,
        "UMAP1",
        fontsize=15.5,
        color="#111111",
        ha="center",
        va="center",
    )
    ax_leg.text(
        ox - 0.021,
        oy + alen_y * 0.48,
        "UMAP2",
        fontsize=15.5,
        color="#111111",
        ha="center",
        va="center",
        rotation=90,
    )

    # 底部正圆角胶囊标签（工况甲 / 工况乙）— 用两正圆 + 矩形避免宽高比拉扁圆角
    from matplotlib.patches import Ellipse, Rectangle

    pill_w, pill_h = 0.180, 0.044
    cap_ry = pill_h / 2
    cap_rx = cap_ry / aspect_fig
    mid_w = pill_w - 2 * cap_rx
    py0 = 0.062
    for cx, label, pcol in [
        (0.335, "工况甲（基准）", pill_colors[0]),
        (0.752, "工况乙（激励）", pill_colors[1]),
    ]:
        ax_leg.add_patch(
            Rectangle(
                (cx - mid_w / 2, py0),
                mid_w,
                pill_h,
                facecolor=pcol,
                edgecolor="none",
                zorder=4,
            )
        )
        ax_leg.add_patch(
            Ellipse(
                (cx - mid_w / 2, py0 + cap_ry),
                width=2 * cap_rx,
                height=pill_h,
                facecolor=pcol,
                edgecolor="none",
                zorder=4,
            )
        )
        ax_leg.add_patch(
            Ellipse(
                (cx + mid_w / 2, py0 + cap_ry),
                width=2 * cap_rx,
                height=pill_h,
                facecolor=pcol,
                edgecolor="none",
                zorder=4,
            )
        )
        ax_leg.text(
            cx,
            py0 + cap_ry,
            label,
            fontsize=16.5,
            fontweight="normal",
            color="#FFFFFF",
            ha="center",
            va="center",
            zorder=5,
        )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00152.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
