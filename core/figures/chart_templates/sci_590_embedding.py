# -*- coding: utf-8 -*-
"""d00590: 432,919 个观测样本高密度二维嵌入聚类分布图（纯代码 1:1 复刻）。"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


def _resolve_colors():
    """默认严格还原原图配色；支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 换色。"""
    default_hex = {
        "teal": "#0A7C83",
        "teal_dark": "#064E56",
        "teal_light": "#138C91",
        "pink": "#FA5C7C",
        "pink_soft": "#F96F8C",
        "sand": "#E6D293",
        "sand_light": "#ECD9A0",
        "mint": "#52E0A2",
        "sage": "#96D295",
        "orange": "#E28308",
        "orange_deep": "#D07104",
        "brown": "#BC7246",
        "mauve": "#C37499",
    }
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not has_pal and not cmap_name:
        return default_hex

    keys = list(default_hex.keys())
    if has_pal:
        raw = list(get_palette("auto"))
        if len(raw) < 4:
            raw = list(plt.get_cmap("tab10").colors)
        # 确保前几个主聚类色差异最大化，避免近似色映射
        idx_map = {
            "teal": 0,
            "teal_dark": 0,
            "teal_light": 1,
            "pink": 2,
            "pink_soft": 2,
            "sand": 3,
            "sand_light": 3,
            "mint": 4,
            "sage": 5,
            "orange": 6,
            "orange_deep": 6,
            "brown": 7,
            "mauve": 8,
        }
        out = {}
        for k in keys:
            c = raw[idx_map[k] % len(raw)]
            out[k] = matplotlib.colors.to_hex(c)
        return out

    cmap = plt.get_cmap(cmap_name)
    vals = np.linspace(0.08, 0.94, len(keys))
    return {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(keys, vals)}


def _sample_blob(rng, n, cx, cy, sx, sy, angle=0.0, wobble=0.16, tail=0.10,
                 phase=0.0, core_power=0.46):
    """生成具有 UMAP 有机锯齿边缘和紧实内核的二维点簇。"""
    n = int(n)
    if n <= 0:
        return np.empty(0, dtype=np.float32), np.empty(0, dtype=np.float32)

    n_tail = int(n * tail)
    n_core = n - n_tail

    # 主核：均匀填充圆盘 + 低频傅里叶径向扰动，形成饱和紧实轮廓
    theta_c = rng.uniform(0.0, 2.0 * np.pi, n_core)
    u_c = rng.random(n_core)
    r_c = (u_c ** core_power) * rng.normal(1.0, 0.06, n_core)
    r_c = np.clip(r_c, 0.0, 1.18)
    mod_c = (
        1.0
        + wobble * np.cos(2.0 * theta_c + phase)
        + wobble * 0.65 * np.sin(3.0 * theta_c - 1.3 * phase)
        + wobble * 0.35 * np.cos(5.0 * theta_c + 2.1 * phase)
    )
    lx_c = r_c * mod_c * np.cos(theta_c) * sx
    ly_c = r_c * mod_c * np.sin(theta_c) * sy

    # 轻度羽化尾部：紧贴边界的细碎毛刺，避免大范围灰白雾晕
    if n_tail > 0:
        theta_t = rng.uniform(0.0, 2.0 * np.pi, n_tail)
        r_t = 0.82 + rng.exponential(0.18, n_tail)
        r_t = np.clip(r_t, 0.0, 1.75)
        mod_t = (
            1.0
            + wobble * np.cos(2.0 * theta_t + phase)
            + wobble * 0.65 * np.sin(3.0 * theta_t - 1.3 * phase)
        )
        lx_t = r_t * mod_t * np.cos(theta_t) * sx
        ly_t = r_t * mod_t * np.sin(theta_t) * sy
        lx = np.concatenate([lx_c, lx_t])
        ly = np.concatenate([ly_c, ly_t])
    else:
        lx, ly = lx_c, ly_c

    ca, sa = np.cos(angle), np.sin(angle)
    x = cx + lx * ca - ly * sa
    y = cy + lx * sa + ly * ca
    return x.astype(np.float32), y.astype(np.float32)


def _sample_ridge(rng, n, x0, y0, x1, y1, width, bend=0.0, wobble=0.14):
    """沿微弯弧线生成条带状/新月状点簇。"""
    n = int(n)
    t = rng.beta(1.2, 1.2, n)
    dx, dy = x1 - x0, y1 - y0
    L = float(np.hypot(dx, dy)) + 1e-9
    nx, ny = -dy / L, dx / L
    # 弧线弯曲 + 端部收窄
    arch = bend * np.sin(np.pi * t)
    taper = 0.55 + 0.55 * np.sin(np.pi * t)
    lateral = rng.normal(0.0, width, n) * taper
    lateral += wobble * width * np.sin(9.0 * t + 0.7)
    x = x0 + dx * t + nx * (arch + lateral) + rng.normal(0.0, width * 0.16, n)
    y = y0 + dy * t + ny * (arch + lateral) + rng.normal(0.0, width * 0.16, n)
    return x.astype(np.float32), y.astype(np.float32)


def _thin_holes(rng, x, y, holes):
    """按概率在内部挖出柔化白斑空洞，避免生硬圆孔。"""
    keep = np.ones(len(x), dtype=bool)
    for hx, hy, rx, ry, strength in holes:
        d2 = ((x - hx) / rx) ** 2 + ((y - hy) / ry) ** 2
        inside = d2 < 2.2
        if np.any(inside):
            drop_prob = strength * np.exp(-1.15 * d2[inside])
            keep[inside] &= rng.random(np.count_nonzero(inside)) > drop_prob
    return x[keep], y[keep]


def _build_umap_cloud(seed=20250590):
    """程序化生成 432,919 个二维嵌入样本点及其语义簇标签。"""
    rng = np.random.default_rng(seed)

    xs_list, ys_list, cs_list = [], [], []

    def add(x, y, label):
        xs_list.append(x)
        ys_list.append(y)
        cs_list.append(np.full(len(x), label, dtype="<U12"))

    # ---------- 1. 右上巨大青绿主大陆 (teal) ----------
    teal_specs = [
        (36000, 0.625, 0.585, 0.085, 0.056, 0.12, 0.16, 0.16, 0.4),
        (26000, 0.540, 0.585, 0.068, 0.048, -0.18, 0.18, 0.18, 1.3),
        (24000, 0.720, 0.580, 0.068, 0.050, -0.22, 0.17, 0.15, 2.2),
        (16000, 0.785, 0.545, 0.050, 0.036, 0.18, 0.20, 0.18, 0.9),
        (14000, 0.735, 0.492, 0.048, 0.032, -0.28, 0.20, 0.18, 2.9),
        (11000, 0.575, 0.530, 0.060, 0.035, 0.25, 0.19, 0.22, 1.8),
        (7500, 0.665, 0.515, 0.048, 0.034, -0.10, 0.18, 0.20, 3.4),
        (5500, 0.830, 0.542, 0.025, 0.015, 0.05, 0.22, 0.16, 0.5),
        (4500, 0.490, 0.562, 0.032, 0.028, 0.40, 0.20, 0.24, 2.1),
        (4000, 0.782, 0.478, 0.026, 0.018, -0.20, 0.22, 0.18, 1.1),
        (3500, 0.630, 0.625, 0.052, 0.026, 0.05, 0.18, 0.16, 2.7),
    ]
    tx, ty = [], []
    for sp in teal_specs:
        px, py = _sample_blob(rng, *sp)
        tx.append(px)
        ty.append(py)
    tx = np.concatenate(tx)
    ty = np.concatenate(ty)
    # 内部自然白斑缝隙（提高半径与强度以抵抗 s=0.95 饱和圆点回填，精准还原青绿大陆右侧留白缺口）
    teal_holes = [
        (0.714, 0.556, 0.026, 0.021, 1.00),
        (0.745, 0.520, 0.018, 0.014, 0.99),
        (0.648, 0.590, 0.015, 0.012, 0.96),
    ]
    tx, ty = _thin_holes(rng, tx, ty, teal_holes)
    # 平滑椭圆概率渐变过渡为深青暗斑（消除矩形硬边界）
    dark_dist2 = ((tx - 0.692) / 0.055) ** 2 + ((ty - 0.462) / 0.036) ** 2
    dark_prob = 0.78 * np.exp(-0.95 * dark_dist2)
    tc = np.where(
        rng.random(len(tx)) < dark_prob,
        "teal_dark",
        np.where(rng.random(len(tx)) < 0.14, "teal_light", "teal"),
    )
    xs_list.append(tx)
    ys_list.append(ty)
    cs_list.append(tc.astype("<U12"))

    # 深青边界散点与核心暗斑
    px, py = _sample_blob(rng, 4200, 0.695, 0.456, 0.030, 0.021, -0.3, 0.22, 0.26, 0.8)
    add(px, py, "teal_dark")
    # 混入主大陆边际及内部稀疏青绿微斑
    add(*_sample_blob(rng, 1800, 0.625, 0.465, 0.075, 0.028, -0.1, 0.20, 0.45, 1.5), "teal")
    add(*_sample_blob(rng, 900, 0.535, 0.455, 0.038, 0.022, 0.2, 0.20, 0.50, 2.2), "teal_dark")
    add(*_sample_blob(rng, 450, 0.525, 0.415, 0.006, 0.005, 0.0, 0.15, 0.20, 0.2), "teal_dark")
    add(*_sample_blob(rng, 380, 0.742, 0.345, 0.011, 0.009, 0.3, 0.20, 0.25, 1.9), "teal_dark")
    add(*_sample_blob(rng, 320, 0.718, 0.390, 0.016, 0.011, -0.3, 0.20, 0.30, 2.6), "teal")

    # ---------- 2. 顶部珊瑚粉主拱与外环卫星岛 (pink) ----------
    pink_blobs = [
        # 主拱形
        (13500, 0.435, 0.668, 0.056, 0.027, 0.30, 0.18, 0.24, 0.3),
        (11500, 0.525, 0.692, 0.052, 0.025, 0.05, 0.19, 0.24, 1.4),
        (5000, 0.370, 0.648, 0.036, 0.022, 0.35, 0.20, 0.30, 2.5),
        # 顶部独立卫星簇
        (3600, 0.442, 0.753, 0.021, 0.024, 0.30, 0.16, 0.10, 0.6),
        (4400, 0.388, 0.720, 0.028, 0.019, 0.28, 0.20, 0.10, 1.7),
        (5600, 0.556, 0.745, 0.031, 0.024, -0.25, 0.16, 0.10, 2.8),
        (3500, 0.656, 0.715, 0.025, 0.018, 0.22, 0.18, 0.10, 0.9),
        (950, 0.730, 0.691, 0.016, 0.007, -0.10, 0.20, 0.12, 1.2),
        (350, 0.785, 0.668, 0.008, 0.006, 0.10, 0.18, 0.12, 2.0),
        # 右缘零星粉点
        (1400, 0.885, 0.502, 0.017, 0.013, 0.18, 0.18, 0.14, 0.4),
        # 左侧外环粉岛
        (2600, 0.255, 0.692, 0.022, 0.014, 0.05, 0.16, 0.10, 0.5),
        (2400, 0.198, 0.630, 0.018, 0.015, -0.35, 0.18, 0.10, 1.8),
        (1900, 0.158, 0.554, 0.018, 0.014, 0.25, 0.20, 0.12, 2.4),
        (4600, 0.158, 0.494, 0.024, 0.020, 0.15, 0.16, 0.10, 1.0),
        (2900, 0.134, 0.440, 0.022, 0.017, 0.40, 0.18, 0.14, 2.9),
        (3200, 0.185, 0.312, 0.024, 0.016, 0.12, 0.16, 0.10, 0.7),
        # 底缘粉边
        (1400, 0.578, 0.182, 0.024, 0.010, 0.20, 0.20, 0.16, 1.5),
        (950, 0.292, 0.212, 0.018, 0.010, -0.35, 0.20, 0.16, 2.2),
        # 左上过渡散点
        (2600, 0.292, 0.618, 0.022, 0.017, 0.20, 0.20, 0.18, 0.8),
        (1300, 0.342, 0.605, 0.019, 0.014, 0.00, 0.18, 0.20, 1.9),
    ]
    for sp in pink_blobs:
        px, py = _sample_blob(rng, *sp)
        pc = np.where(rng.random(len(px)) < 0.12, "pink_soft", "pink")
        xs_list.append(px)
        ys_list.append(py)
        cs_list.append(pc.astype("<U12"))

    # ---------- 3. 右侧标志性淡沙黄竖岛 (sand) ----------
    add(*_sample_ridge(rng, 7500, 0.838, 0.460, 0.868, 0.372, 0.017, bend=-0.016, wobble=0.18), "sand_light")
    add(*_sample_blob(rng, 5200, 0.882, 0.392, 0.028, 0.017, -0.25, 0.22, 0.18, 0.9), "sand")
    add(*_sample_blob(rng, 3600, 0.822, 0.352, 0.028, 0.021, 0.45, 0.22, 0.22, 2.1), "sand_light")
    add(*_sample_blob(rng, 1600, 0.785, 0.318, 0.021, 0.013, 0.30, 0.20, 0.24, 1.3), "sand")
    # 下右独立淡黄小星斑
    add(*_sample_blob(rng, 2100, 0.735, 0.266, 0.020, 0.015, 0.25, 0.25, 0.22, 0.4), "sand")

    # ---------- 4. 棕褐色 (brown) 与藕紫 (mauve) 独立斑块 ----------
    add(*_sample_blob(rng, 4600, 0.388, 0.538, 0.028, 0.024, 0.35, 0.18, 0.22, 0.7), "brown")
    add(*_sample_blob(rng, 4200, 0.382, 0.278, 0.027, 0.022, -0.15, 0.18, 0.22, 1.9), "brown")
    add(*_sample_blob(rng, 700, 0.232, 0.308, 0.012, 0.009, 0.30, 0.20, 0.25, 2.5), "brown")
    add(*_sample_blob(rng, 2500, 0.354, 0.585, 0.024, 0.015, 0.10, 0.19, 0.24, 1.1), "mauve")
    add(*_sample_blob(rng, 2300, 0.296, 0.300, 0.026, 0.015, 0.25, 0.18, 0.22, 2.3), "mauve")
    add(*_sample_blob(rng, 1100, 0.588, 0.672, 0.016, 0.012, -0.10, 0.20, 0.24, 0.5), "mauve")

    # ---------- 5. 中下巨大混合主大陆 (orange + sand + mint + sage 细密交织) ----------
    mix_x, mix_y, mix_c = [], [], []

    def add_mix(n, cx, cy, sx, sy, angle, weights, wobble=0.17, tail=0.11, phase=0.0):
        px, py = _sample_blob(rng, n, cx, cy, sx, sy, angle, wobble, tail, phase, core_power=0.45)
        labels = ["orange", "orange_deep", "sand", "sand_light", "mint", "sage"]
        w = np.asarray(weights, dtype=float)
        w = w / w.sum()
        cc = rng.choice(labels, size=len(px), p=w)
        mix_x.append(px)
        mix_y.append(py)
        mix_c.append(cc.astype("<U12"))

    # 权重顺序: [orange, orange_deep, sand, sand_light, mint, sage]
    # 左侧与左下主躯干（饱和橙沙为主，增强与薄荷绿区块的鲜明对比）
    add_mix(22000, 0.295, 0.405, 0.068, 0.070, 0.12, [0.46, 0.18, 0.20, 0.06, 0.05, 0.05], 0.17, 0.10, 0.4)
    add_mix(16000, 0.315, 0.482, 0.058, 0.044, -0.15, [0.12, 0.04, 0.16, 0.06, 0.38, 0.24], 0.18, 0.12, 1.5)
    add_mix(14000, 0.262, 0.455, 0.042, 0.040, 0.25, [0.38, 0.14, 0.18, 0.06, 0.14, 0.10], 0.18, 0.12, 2.2)
    add_mix(14000, 0.295, 0.345, 0.055, 0.038, -0.25, [0.50, 0.20, 0.18, 0.04, 0.04, 0.04], 0.18, 0.11, 0.9)

    # 中部核心宽阔区（四色高对比度交织彩点）
    add_mix(30000, 0.445, 0.438, 0.095, 0.068, 0.06, [0.14, 0.04, 0.30, 0.12, 0.22, 0.18], 0.16, 0.10, 1.1)
    add_mix(24000, 0.505, 0.495, 0.082, 0.045, 0.10, [0.10, 0.03, 0.18, 0.07, 0.38, 0.24], 0.17, 0.12, 2.7)
    add_mix(18000, 0.388, 0.365, 0.068, 0.052, -0.10, [0.28, 0.08, 0.32, 0.10, 0.10, 0.12], 0.17, 0.10, 3.1)

    # 中央偏下强烈橙色竖向汇聚带
    add_mix(18000, 0.455, 0.315, 0.046, 0.054, 0.08, [0.60, 0.26, 0.08, 0.02, 0.02, 0.02], 0.18, 0.11, 0.6)
    add_mix(11000, 0.482, 0.398, 0.036, 0.044, -0.12, [0.54, 0.22, 0.14, 0.04, 0.03, 0.03], 0.18, 0.12, 1.8)

    # 青绿大陆下方横亘的橙沙脊
    add_mix(11000, 0.618, 0.452, 0.060, 0.024, -0.08, [0.54, 0.22, 0.14, 0.04, 0.03, 0.03], 0.16, 0.12, 2.4)

    # 中右与右下显著薄荷绿半岛
    add_mix(24000, 0.605, 0.345, 0.072, 0.058, -0.15, [0.04, 0.01, 0.10, 0.05, 0.54, 0.26], 0.17, 0.11, 0.3)
    add_mix(12000, 0.545, 0.390, 0.055, 0.042, 0.20, [0.08, 0.02, 0.16, 0.06, 0.42, 0.26], 0.18, 0.12, 1.6)
    add_mix(8500, 0.665, 0.312, 0.038, 0.032, 0.30, [0.03, 0.01, 0.10, 0.04, 0.56, 0.26], 0.20, 0.13, 2.8)

    # 右侧独立薄荷绿弯岛（靠近淡沙黄竖岛）
    add_mix(7800, 0.748, 0.365, 0.034, 0.042, 0.25, [0.03, 0.01, 0.12, 0.06, 0.52, 0.26], 0.20, 0.13, 1.2)

    # 左上夹缝混合小簇
    add_mix(4500, 0.278, 0.555, 0.028, 0.026, 0.30, [0.30, 0.10, 0.24, 0.06, 0.18, 0.12], 0.20, 0.13, 0.7)
    add_mix(2200, 0.222, 0.545, 0.016, 0.018, -0.20, [0.28, 0.08, 0.26, 0.06, 0.18, 0.14], 0.20, 0.15, 1.9)

    # 底部 3 个独立混合卫星岛
    add_mix(5800, 0.292, 0.236, 0.033, 0.024, -0.28, [0.40, 0.14, 0.22, 0.08, 0.08, 0.08], 0.20, 0.14, 0.5)
    add_mix(9200, 0.452, 0.226, 0.042, 0.032, 0.10, [0.34, 0.12, 0.26, 0.08, 0.10, 0.10], 0.20, 0.14, 1.4)
    add_mix(10500, 0.582, 0.222, 0.046, 0.034, -0.18, [0.22, 0.06, 0.28, 0.10, 0.18, 0.16], 0.20, 0.14, 2.6)
    # 最底部小簇的左侧橙边缘与右侧青绿小缺口
    add_mix(2400, 0.422, 0.208, 0.020, 0.018, 0.35, [0.62, 0.26, 0.08, 0.02, 0.01, 0.01], 0.20, 0.14, 3.0)
    add(*_sample_blob(rng, 1300, 0.625, 0.204, 0.014, 0.013, 0.20, 0.18, 0.12, 0.8), "teal")
    # 中央偏右微小橙沙卫星
    add_mix(1400, 0.772, 0.436, 0.018, 0.011, -0.10, [0.34, 0.12, 0.30, 0.08, 0.08, 0.08], 0.20, 0.14, 1.7)
    # 最左侧粉岛内缘混入少许绿沙点
    add_mix(1500, 0.145, 0.425, 0.018, 0.014, 0.25, [0.30, 0.10, 0.26, 0.08, 0.14, 0.12], 0.20, 0.14, 2.9)

    mx = np.concatenate(mix_x)
    my = np.concatenate(mix_y)
    mc = np.concatenate(mix_c)
    # 中央主体微弱内部稀疏点，增加呼吸感
    mid_holes = [
        (0.515, 0.415, 0.012, 0.010, 0.45),
        (0.410, 0.478, 0.014, 0.011, 0.38),
        (0.628, 0.322, 0.015, 0.012, 0.40),
    ]
    keep = np.ones(len(mx), dtype=bool)
    for hx, hy, rx, ry, st in mid_holes:
        d2 = ((mx - hx) / rx) ** 2 + ((my - hy) / ry) ** 2
        inside = d2 < 2.0
        if np.any(inside):
            keep[inside] &= rng.random(np.count_nonzero(inside)) > st * np.exp(-1.2 * d2[inside])
    mx, my, mc = mx[keep], my[keep], mc[keep]

    xs_list.append(mx)
    ys_list.append(my)
    cs_list.append(mc)

    x_all = np.concatenate(xs_list)
    y_all = np.concatenate(ys_list)
    c_all = np.concatenate(cs_list)

    # 限制在原图点云有效视窗内，避免孤立飞点破坏留白构图
    valid = (x_all >= 0.09) & (x_all <= 0.925) & (y_all >= 0.165) & (y_all <= 0.785)
    x_all, y_all, c_all = x_all[valid], y_all[valid], c_all[valid]

    # 精确对齐 432,919 个样本点
    target_n = 432919
    if len(x_all) >= target_n:
        sel = rng.choice(len(x_all), size=target_n, replace=False)
        x_all, y_all, c_all = x_all[sel], y_all[sel], c_all[sel]
    else:
        extra = target_n - len(x_all)
        sel = rng.choice(len(x_all), size=extra, replace=True)
        x_all = np.concatenate([x_all, x_all[sel] + rng.normal(0.0, 0.0018, extra).astype(np.float32)])
        y_all = np.concatenate([y_all, y_all[sel] + rng.normal(0.0, 0.0018, extra).astype(np.float32)])
        c_all = np.concatenate([c_all, c_all[sel]])

    # 全局随机打散绘制顺序，使各簇边界和内部呈真实 UMAP 混排质感
    perm = rng.permutation(target_n)
    return x_all[perm], y_all[perm], c_all[perm]


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_dict = _resolve_colors()
    x, y, labels = _build_umap_cloud(seed=20250590)

    # 映射标签到 RGB 浮点数组，零逐点 Python 循环开销
    unique_labels = list(cmap_dict.keys())
    lut = np.array([matplotlib.colors.to_rgb(cmap_dict[k]) for k in unique_labels], dtype=np.float32)
    idx = np.zeros(len(labels), dtype=np.int32)
    for i, k in enumerate(unique_labels):
        idx[labels == k] = i
    colors = lut[idx]

    # 画布纵横比严格对齐原图 503 x 650 (AR = 0.7738)
    fig = plt.figure(figsize=(5.03, 6.50), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # 白色锚点确保 bbox_inches="tight" 严格保留原图外留白比例
    ax.scatter([0.001, 0.999], [0.001, 0.999], s=0.5, c="#FFFFFF", edgecolors="none", zorder=0)

    # 432,919 高密度散点渲染（饱和不透明圆点 + rasterized 保证锐利度与轻量化）
    ax.scatter(
        x,
        y,
        s=0.95,
        c=colors,
        marker="o",
        linewidths=0.0,
        edgecolors="none",
        alpha=1.0,
        rasterized=True,
        zorder=2,
    )

    # 左上角子图标号 f（加粗无衬线体）
    ax.text(
        0.094,
        0.916,
        "f",
        fontsize=27,
        fontweight="bold",
        color="#000000",
        ha="center",
        va="center",
        zorder=5,
    )

    # 底部居中样本总量标注（中文化与通用术语脱敏）
    ax.text(
        0.500,
        0.082,
        "432,919 个样本",
        fontsize=18.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
        zorder=5,
    )

    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.0,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
