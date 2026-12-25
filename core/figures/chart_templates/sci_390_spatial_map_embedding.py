import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, Rectangle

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


# 默认严格复刻参考图 10 簇精确配色与对应文字柔和深色
_REF_COLORS = [
    "#1F78B4",  # 0: 核心控制域 (blue)
    "#D964BC",  # 1: 边缘迁徙域 (pink)
    "#13BED0",  # 2: 表层包覆域 (cyan)
    "#FF7D0D",  # 3: 内层稳态域 (orange)
    "#9C9C9C",  # 4: 轴向基准簇 (gray)
    "#8C564A",  # 5: 基质连接域 (brown)
    "#9468BD",  # 6: 侧翼响应域 (purple)
    "#CFCE5A",  # 7: 旁轴协同域 (olive)
    "#2B9E29",  # 8: 输运网络簇 (green)
    "#D62626",  # 9: 中间过渡域 (red)
]

_REF_TEXT_COLORS = [
    "#5C6C79",
    "#946885",
    "#64898D",
    "#AB7A64",
    "#808080",
    "#726566",
    "#70667B",
    "#8E906B",
    "#5E7862",
    "#8B5D61",
]

# 脱敏且准确中文化的高层簇群标签
_CLUSTER_LABELS = [
    "核心控制域",
    "边缘迁徙域",
    "表层包覆域",
    "内层稳态域",
    "轴向基准簇",
    "基质连接域",
    "侧翼响应域",
    "旁轴协同域",
    "输运网络簇",
    "中间过渡域",
]


def _darken_hex(hex_color, factor=0.58, desat=0.45):
    rgb = np.array(mcolors.to_rgb(hex_color))
    gray = np.mean(rgb)
    rgb = rgb * (1.0 - desat) + gray * desat
    rgb = rgb * factor + 0.14 * (1.0 - factor)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_theme:
        pal = list(get_palette("auto"))
        if not pal:
            pal = _REF_COLORS
        # 补齐或循环至 10 色，确保多簇区分清晰
        cols = [pal[i % len(pal)] for i in range(10)]
        tcols = [_darken_hex(c) for c in cols]
        return cols, tcols
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name and not use_theme:
        # 仅当显式指定换色时允许用连续色图重映射
        return _REF_COLORS, _REF_TEXT_COLORS
    return _REF_COLORS, _REF_TEXT_COLORS


def _sample_blob(rng, cx, cy, sx, sy, n, angle_deg=0.0, tail=0.0, sharp=True):
    """采样旋转椭圆点云；sharp=True 使用有界紧致分布以形成锐利 UMAP 簇边界。"""
    if sharp:
        # 混合均匀圆盘与轻微高斯抖动，消除“喷雾光晕”感
        ang = rng.uniform(0.0, 2.0 * np.pi, n)
        u = rng.beta(1.35, 1.8, n)
        r = np.sqrt(u) * 1.35
        g = np.column_stack([np.cos(ang) * r, np.sin(ang) * r])
        g += rng.normal(0.0, 0.18, (n, 2))
    else:
        g = rng.normal(0.0, 1.0, (n, 2))
    if tail > 0 and not sharp:
        scale = 1.0 + tail * (rng.random(n) ** 3.2)
        g *= scale[:, None]
    g[:, 0] *= sx
    g[:, 1] *= sy
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    x = cx + c * g[:, 0] - s * g[:, 1]
    y = cy + s * g[:, 0] + c * g[:, 1]
    return np.column_stack([x, y])


def _sample_ribbon(rng, pts, n, width_start=0.006, width_end=0.006, warp=0.002):
    """沿折线/曲线样条生成边缘紧致、宽窄变化的纤维带点云。"""
    pts = np.asarray(pts, dtype=float)
    diffs = np.diff(pts, axis=0)
    segs = np.linalg.norm(diffs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(segs)])
    total = cum[-1]
    u = rng.random(n) * total
    idx = np.clip(np.searchsorted(cum, u, side="right") - 1, 0, len(segs) - 1)
    local = (u - cum[idx]) / np.maximum(segs[idx], 1e-8)
    base = pts[idx] + local[:, None] * diffs[idx]
    tang = diffs[idx] / np.maximum(segs[idx][:, None], 1e-8)
    norm = np.column_stack([-tang[:, 1], tang[:, 0]])
    frac = u / max(total, 1e-8)
    w = width_start + (width_end - width_start) * frac
    # 截断高斯 + 轻微高频皱褶，形成锐利纤维边
    off = np.clip(rng.normal(0.0, 0.72, n), -1.45, 1.45) * w
    wave = (np.sin(frac * np.pi * 5.2 + 0.7) + 0.35 * np.sin(frac * np.pi * 13.0)) * warp
    xy = base + (off + wave)[:, None] * norm
    xy += rng.normal(0.0, 0.0008, xy.shape)
    return xy


def _sample_bezier(rng, pts, n, sigma_x=0.004, sigma_y=0.004, t_pow=1.0, jitter_along=0.0008):
    """沿 N 阶贝塞尔曲线采样锐利边缘与自然褶皱的点云。"""
    pts = np.asarray(pts, dtype=float)
    m = len(pts) - 1
    t = rng.random(n) ** t_pow
    from math import comb

    xy = np.zeros((n, 2), dtype=float)
    for k in range(m + 1):
        coef = comb(m, k) * (t**k) * ((1.0 - t) ** (m - k))
        xy += coef[:, None] * pts[k]
    xy[:, 0] += np.clip(rng.normal(0.0, sigma_x * 0.8, n), -sigma_x * 1.5, sigma_x * 1.5)
    xy[:, 1] += np.clip(rng.normal(0.0, sigma_y * 0.8, n), -sigma_y * 1.5, sigma_y * 1.5)
    if jitter_along > 0:
        ang = rng.uniform(0.0, 2.0 * np.pi, n)
        rad = np.minimum(rng.exponential(jitter_along, n), jitter_along * 2.2)
        xy[:, 0] += np.cos(ang) * rad
        xy[:, 1] += np.sin(ang) * rad
    return xy


def _sample_ring_arc(rng, cx, cy, rx, ry, a0, a1, n, thickness=0.007):
    """采样中空弧环流形。"""
    ang = np.deg2rad(rng.uniform(a0, a1, n))
    rad = 1.0 + rng.normal(0.0, thickness / max((rx + ry) * 0.5, 1e-4), n)
    x = cx + np.cos(ang) * rx * rad
    y = cy + np.sin(ang) * ry * rad
    return np.column_stack([x, y])


def _sample_random_filaments(rng, anchors, n_per=180, step=0.0042, spread=0.0022, angle_bias=None):
    """从锚点出发生成自然分叉的 UMAP 细丝。"""
    out = []
    for k, (ax, ay, ang0) in enumerate(anchors):
        steps = max(20, n_per // 3)
        ang = ang0
        xs, ys = [ax], [ay]
        for _ in range(steps):
            ang += rng.normal(0.0, 0.34)
            if angle_bias is not None:
                ang = 0.92 * ang + 0.08 * angle_bias
            xs.append(xs[-1] + np.cos(ang) * step)
            ys.append(ys[-1] + np.sin(ang) * step)
        path = np.column_stack([xs, ys])
        out.append(_sample_ribbon(rng, path, n_per, spread, spread * 0.55, warp=0.0012))
    return np.vstack(out)


def _generate_umap_clouds(seed=202604):
    rng = np.random.default_rng(seed)
    clusters = {i: [] for i in range(10)}

    # ==========================================================
    # 0: 核心控制域 (Blue) — 中央大型大陆 + 左上环头 + 右上翼 + 右侧分枝树 + 右下长刺
    # ==========================================================
    c0 = clusters[0]
    # 主核心肾形致密区 (x=0.50..0.64, y=0.41..0.63) — 锐利轮廓与内部纹理脊
    c0.append(_sample_blob(rng, 0.560, 0.525, 0.036, 0.056, 8200, angle_deg=-10))
    c0.append(_sample_blob(rng, 0.542, 0.568, 0.030, 0.025, 3600, angle_deg=24))
    c0.append(_sample_blob(rng, 0.578, 0.456, 0.026, 0.034, 3800, angle_deg=18))
    c0.append(_sample_blob(rng, 0.522, 0.488, 0.017, 0.030, 2100, angle_deg=-25))
    c0.append(_sample_ribbon(rng, [(0.506, 0.545), (0.548, 0.595), (0.618, 0.602), (0.635, 0.542)], 2600, 0.011, 0.009, 0.0025))
    c0.append(_sample_ribbon(rng, [(0.535, 0.432), (0.565, 0.418), (0.596, 0.435), (0.614, 0.508)], 1800, 0.009, 0.008, 0.002))
    # 核心下方细爪
    c0.append(_sample_ribbon(rng, [(0.556, 0.448), (0.532, 0.398), (0.518, 0.378)], 460, 0.0045, 0.0018, 0.001))
    c0.append(_sample_ribbon(rng, [(0.585, 0.432), (0.576, 0.396), (0.595, 0.415)], 360, 0.004, 0.002, 0.001))
    # 左侧孤立蓝小斑块
    c0.append(_sample_blob(rng, 0.494, 0.414, 0.008, 0.004, 210, angle_deg=-8))
    # 左上镂空头环 (x=0.42..0.55, y=0.59..0.72) — 锐利丝带与留白空洞
    c0.append(_sample_ring_arc(rng, 0.485, 0.668, 0.040, 0.045, 55, 215, 1150, thickness=0.0032))
    c0.append(_sample_ring_arc(rng, 0.468, 0.625, 0.036, 0.025, 115, 310, 950, thickness=0.0028))
    c0.append(_sample_ribbon(rng, [(0.430, 0.610), (0.456, 0.654), (0.498, 0.642), (0.525, 0.602)], 1200, 0.006, 0.008, 0.0015))
    c0.append(_sample_ribbon(rng, [(0.478, 0.715), (0.516, 0.696), (0.545, 0.645)], 780, 0.0045, 0.006, 0.0015))
    c0.append(_sample_ribbon(rng, [(0.492, 0.625), (0.470, 0.698), (0.512, 0.712)], 520, 0.003, 0.0025, 0.001))
    c0.append(_sample_blob(rng, 0.362, 0.606, 0.0022, 0.0018, 28, angle_deg=-35))
    # 上方右上宽拱翼 (x=0.59..0.78, y=0.49..0.64) — 保留清晰内部涡眼
    c0.append(_sample_ribbon(rng, [(0.592, 0.628), (0.648, 0.620), (0.718, 0.598), (0.768, 0.576)], 3300, 0.008, 0.012, 0.0022))
    c0.append(_sample_blob(rng, 0.728, 0.572, 0.036, 0.022, 3400, angle_deg=-14))
    c0.append(_sample_ring_arc(rng, 0.708, 0.562, 0.052, 0.028, -145, 45, 1100, thickness=0.0032))
    c0.append(_sample_ribbon(rng, [(0.618, 0.572), (0.665, 0.535), (0.712, 0.520), (0.755, 0.535)], 1450, 0.006, 0.005, 0.0016))
    c0.append(_sample_ribbon(rng, [(0.642, 0.525), (0.698, 0.502), (0.745, 0.512)], 680, 0.0035, 0.0032, 0.0014))
    # 右上横条卫星 (x=0.73..0.80, y=0.675..0.695)
    c0.append(_sample_ribbon(rng, [(0.738, 0.680), (0.768, 0.684), (0.798, 0.681)], 480, 0.0034, 0.0024, 0.0008))
    # 右侧分枝树状网 (x=0.74..0.87, y=0.40..0.57) — 清晰分枝与通透白隙
    branches = [
        [(0.762, 0.558), (0.798, 0.536), (0.832, 0.552), (0.848, 0.542)],
        [(0.772, 0.540), (0.818, 0.518), (0.842, 0.495), (0.858, 0.468)],
        [(0.785, 0.515), (0.810, 0.482), (0.835, 0.442), (0.850, 0.422)],
        [(0.768, 0.495), (0.795, 0.462), (0.815, 0.425), (0.822, 0.402)],
        [(0.752, 0.478), (0.788, 0.438), (0.805, 0.410)],
        [(0.790, 0.542), (0.804, 0.496), (0.778, 0.452), (0.815, 0.458)],
        [(0.818, 0.525), (0.838, 0.515), (0.828, 0.465), (0.842, 0.438)],
    ]
    for br in branches:
        c0.append(_sample_ribbon(rng, br, 340, 0.0022, 0.0014, 0.001))
    c0.append(_sample_random_filaments(rng, [
        (0.775, 0.550, -0.35), (0.805, 0.522, -0.95), (0.828, 0.502, -0.60),
        (0.798, 0.468, -1.25), (0.768, 0.442, -0.50),
    ], n_per=140, step=0.0044, spread=0.0012))
    # 右下分离长梭 (x=0.79..0.88, y=0.21..0.38)
    c0.append(_sample_ribbon(rng, [(0.802, 0.372), (0.812, 0.335), (0.826, 0.295), (0.838, 0.270)], 850, 0.0055, 0.0020, 0.001))
    c0.append(_sample_blob(rng, 0.809, 0.332, 0.007, 0.019, 440, angle_deg=14))
    c0.append(_sample_ribbon(rng, [(0.802, 0.275), (0.825, 0.252), (0.855, 0.236), (0.878, 0.218)], 410, 0.0028, 0.0014, 0.0008))
    c0.append(_sample_blob(rng, 0.462, 0.592, 0.012, 0.008, 120, angle_deg=15))

    # ==========================================================
    # 2: 表层包覆域 (Cyan) — 左翅与右柱之间保留清晰锐利 V 型白湾！
    # ==========================================================
    c2 = clusters[2]
    # 右侧主竖拱柱 (x=0.67..0.77, y=0.72..0.91)
    c2.append(_sample_blob(rng, 0.724, 0.824, 0.022, 0.044, 4600, angle_deg=-6))
    c2.append(_sample_blob(rng, 0.752, 0.875, 0.020, 0.015, 1900, angle_deg=24))
    c2.append(_sample_blob(rng, 0.696, 0.896, 0.018, 0.014, 1300, angle_deg=-22))
    c2.append(_sample_blob(rng, 0.696, 0.744, 0.024, 0.018, 2200, angle_deg=20))
    c2.append(_sample_ribbon(rng, [(0.686, 0.905), (0.715, 0.878), (0.720, 0.800), (0.698, 0.735)], 2100, 0.010, 0.011, 0.002))
    c2.append(_sample_ribbon(rng, [(0.668, 0.888), (0.710, 0.896), (0.758, 0.872), (0.748, 0.825)], 1250, 0.006, 0.007, 0.0015))
    # 左侧独立三角翅瓣 (x=0.55..0.625, y=0.775..0.885) — 与右柱留出干净峡湾
    c2.append(_sample_ribbon(rng, [(0.553, 0.785), (0.576, 0.848), (0.585, 0.878), (0.622, 0.822)], 1850, 0.0085, 0.0075, 0.0018))
    c2.append(_sample_blob(rng, 0.580, 0.826, 0.016, 0.020, 1550, angle_deg=18))
    c2.append(_sample_ribbon(rng, [(0.555, 0.786), (0.588, 0.798), (0.626, 0.806)], 680, 0.0042, 0.0030, 0.001))
    # 仅保留纤细顶部弧桥与下缘斜丝
    c2.append(_sample_ribbon(rng, [(0.588, 0.876), (0.634, 0.884), (0.678, 0.896)], 290, 0.0022, 0.0030, 0.0008))
    c2.append(_sample_ribbon(rng, [(0.622, 0.818), (0.652, 0.788), (0.682, 0.766)], 320, 0.0024, 0.0035, 0.0008))
    c2.append(_sample_blob(rng, 0.685, 0.708, 0.016, 0.014, 480, angle_deg=-25))
    c2.append(_sample_blob(rng, 0.634, 0.714, 0.004, 0.0025, 50, angle_deg=-35))
    c2.append(_sample_blob(rng, 0.678, 0.675, 0.010, 0.007, 110, angle_deg=20))
    c2.append(_sample_blob(rng, 0.501, 0.422, 0.0035, 0.0025, 32, angle_deg=10))

    # ==========================================================
    # 3: 内层稳态域 (Orange) — 两处锐利斜块
    # ==========================================================
    c3 = clusters[3]
    c3.append(_sample_ribbon(rng, [(0.626, 0.734), (0.642, 0.746), (0.658, 0.758)], 620, 0.0058, 0.0042, 0.0008))
    c3.append(_sample_blob(rng, 0.642, 0.746, 0.008, 0.005, 240, angle_deg=34))
    c3.append(_sample_ribbon(rng, [(0.672, 0.424), (0.688, 0.398), (0.706, 0.372)], 680, 0.0048, 0.0032, 0.001))
    c3.append(_sample_blob(rng, 0.688, 0.394, 0.0065, 0.0075, 220, angle_deg=-38))
    c3.append(_sample_blob(rng, 0.676, 0.702, 0.005, 0.005, 45, angle_deg=-20))
    c3.append(_sample_blob(rng, 0.502, 0.806, 0.0025, 0.0018, 16, angle_deg=30))

    # ==========================================================
    # 4: 轴向基准簇 (Gray) — 标志性左侧细长锐利彗星尾
    # ==========================================================
    c4 = clusters[4]
    c4.append(_sample_blob(rng, 0.289, 0.517, 0.0078, 0.0052, 380, angle_deg=24))
    c4.append(_sample_ribbon(rng, [(0.288, 0.516), (0.338, 0.541), (0.392, 0.564), (0.456, 0.585)], 980, 0.0042, 0.0012, 0.001))
    c4.append(_sample_blob(rng, 0.348, 0.543, 0.014, 0.0028, 160, angle_deg=24))
    c4.append(_sample_blob(rng, 0.672, 0.665, 0.006, 0.0035, 45, angle_deg=10))

    # ==========================================================
    # 7: 旁轴协同域 (Olive) — 锐利通透的双钩新月 + 中左斜桥
    # ==========================================================
    c7 = clusters[7]
    c7.append(_sample_bezier(rng, [(0.376, 0.388), (0.338, 0.315), (0.402, 0.228), (0.478, 0.275)], 3100, 0.0072, 0.0062, jitter_along=0.0012))
    c7.append(_sample_blob(rng, 0.365, 0.332, 0.014, 0.022, 1300, angle_deg=20))
    c7.append(_sample_bezier(rng, [(0.452, 0.238), (0.422, 0.348), (0.458, 0.448), (0.518, 0.428)], 2600, 0.0058, 0.0055, jitter_along=0.0010))
    c7.append(_sample_bezier(rng, [(0.495, 0.415), (0.472, 0.378), (0.488, 0.295), (0.506, 0.222)], 1850, 0.0062, 0.0062, jitter_along=0.0010))
    c7.append(_sample_blob(rng, 0.494, 0.245, 0.012, 0.022, 1350, angle_deg=12))
    c7.append(_sample_ribbon(rng, [(0.402, 0.278), (0.442, 0.258), (0.472, 0.228)], 720, 0.0045, 0.0060, 0.001))
    c7.append(_sample_ribbon(rng, [(0.406, 0.522), (0.432, 0.556), (0.458, 0.592)], 620, 0.0032, 0.0016, 0.0008))

    # ==========================================================
    # 8: 输运网络簇 (Green) — 左侧斑团 + 右侧锐利镂空三角回旋镖
    # ==========================================================
    c8 = clusters[8]
    c8.append(_sample_blob(rng, 0.403, 0.448, 0.014, 0.018, 1450, angle_deg=-25))
    c8.append(_sample_blob(rng, 0.391, 0.436, 0.0085, 0.0095, 520, angle_deg=35))
    c8.append(_sample_blob(rng, 0.382, 0.402, 0.005, 0.003, 85, angle_deg=-30))
    # 远右尖锐三角回旋镖 (x=0.865..0.958, y=0.295..0.382)
    c8.append(_sample_ribbon(rng, [(0.878, 0.320), (0.916, 0.300), (0.954, 0.306)], 1100, 0.0048, 0.0045, 0.0012))
    c8.append(_sample_ribbon(rng, [(0.954, 0.306), (0.946, 0.336), (0.935, 0.362)], 620, 0.0042, 0.0022, 0.001))
    c8.append(_sample_ribbon(rng, [(0.878, 0.320), (0.868, 0.352), (0.882, 0.376), (0.912, 0.348)], 820, 0.0034, 0.0024, 0.001))
    c8.append(_sample_ribbon(rng, [(0.875, 0.328), (0.915, 0.336), (0.944, 0.336)], 360, 0.0020, 0.0020, 0.0008))

    # ==========================================================
    # 5: 基质连接域 (Brown) — 锐利锯齿珊瑚礁团 + 右上细弧 + 右下垂丝
    # ==========================================================
    c5 = clusters[5]
    c5.append(_sample_blob(rng, 0.618, 0.232, 0.044, 0.038, 9200, angle_deg=-10))
    c5.append(_sample_blob(rng, 0.658, 0.218, 0.030, 0.025, 4200, angle_deg=22))
    c5.append(_sample_blob(rng, 0.562, 0.222, 0.024, 0.022, 2900, angle_deg=-30))
    # 上方双角突触
    c5.append(_sample_ribbon(rng, [(0.558, 0.258), (0.532, 0.295), (0.514, 0.316)], 820, 0.007, 0.0032, 0.0014))
    c5.append(_sample_ribbon(rng, [(0.590, 0.258), (0.566, 0.296), (0.554, 0.326)], 860, 0.007, 0.0034, 0.0014))
    c5.append(_sample_ribbon(rng, [(0.625, 0.268), (0.635, 0.312), (0.654, 0.328)], 580, 0.0055, 0.003, 0.001))
    # 左下粗腿
    c5.append(_sample_ribbon(rng, [(0.562, 0.205), (0.515, 0.172), (0.482, 0.142)], 1750, 0.011, 0.0065, 0.002))
    c5.append(_sample_blob(rng, 0.518, 0.182, 0.021, 0.010, 1250, angle_deg=32))
    # 右下细长触须
    c5.append(_sample_ribbon(rng, [(0.632, 0.180), (0.668, 0.140), (0.698, 0.105)], 1250, 0.006, 0.0022, 0.0012))
    c5.append(_sample_ribbon(rng, [(0.642, 0.202), (0.688, 0.175), (0.708, 0.155)], 660, 0.0045, 0.002, 0.001))
    # 右侧孤立细竖片
    c5.append(_sample_ribbon(rng, [(0.722, 0.142), (0.726, 0.122), (0.728, 0.104)], 110, 0.0014, 0.0012, 0.0004))
    # 蓝色右翼上方棕色弯弧
    c5.append(_sample_bezier(rng, [(0.712, 0.652), (0.752, 0.658), (0.790, 0.640), (0.806, 0.625)], 820, 0.0030, 0.0028, jitter_along=0.0006))

    # ==========================================================
    # 6: 侧翼响应域 (Purple) — 棕团正下方锐利云团 + 左下外沿镶边
    # ==========================================================
    c6 = clusters[6]
    c6.append(_sample_blob(rng, 0.632, 0.105, 0.036, 0.026, 4200, angle_deg=-5))
    c6.append(_sample_blob(rng, 0.608, 0.148, 0.020, 0.016, 1750, angle_deg=18))
    c6.append(_sample_ribbon(rng, [(0.592, 0.068), (0.632, 0.062), (0.674, 0.060)], 1150, 0.006, 0.0055, 0.0015))
    c6.append(_sample_ribbon(rng, [(0.625, 0.145), (0.662, 0.178), (0.692, 0.212)], 720, 0.0045, 0.0022, 0.001))
    c6.append(_sample_bezier(rng, [(0.415, 0.268), (0.435, 0.238), (0.462, 0.215), (0.482, 0.205)], 720, 0.0034, 0.0030, jitter_along=0.0006))
    c6.append(_sample_blob(rng, 0.562, 0.168, 0.013, 0.010, 420, angle_deg=-30))

    # ==========================================================
    # 1: 边缘迁徙域 (Pink) — 棕团右上蝶形簇 + 蓝核底部细弧
    # ==========================================================
    c1 = clusters[1]
    c1.append(_sample_blob(rng, 0.728, 0.306, 0.014, 0.012, 1050, angle_deg=35))
    c1.append(_sample_ribbon(rng, [(0.686, 0.268), (0.718, 0.302), (0.752, 0.342)], 680, 0.0048, 0.0032, 0.001))
    c1.append(_sample_ribbon(rng, [(0.706, 0.322), (0.736, 0.296), (0.760, 0.278)], 500, 0.0038, 0.0028, 0.0008))
    c1.append(_sample_ribbon(rng, [(0.558, 0.360), (0.565, 0.388), (0.576, 0.408)], 310, 0.0034, 0.0022, 0.0008))
    c1.append(_sample_blob(rng, 0.478, 0.618, 0.0035, 0.0025, 35))
    c1.append(_sample_blob(rng, 0.672, 0.672, 0.007, 0.004, 55))

    # ==========================================================
    # 9: 中间过渡域 (Red) — 右下契形岛 + 右侧斜刺 + 顶部零星点
    # ==========================================================
    c9 = clusters[9]
    c9.append(_sample_blob(rng, 0.802, 0.122, 0.013, 0.023, 1850, angle_deg=22))
    c9.append(_sample_ribbon(rng, [(0.785, 0.165), (0.802, 0.118), (0.822, 0.074)], 880, 0.0058, 0.0048, 0.0012))
    c9.append(_sample_ribbon(rng, [(0.862, 0.392), (0.888, 0.422), (0.912, 0.452)], 920, 0.0048, 0.0020, 0.0012))
    c9.append(_sample_blob(rng, 0.892, 0.428, 0.007, 0.010, 340, angle_deg=-38))
    c9.append(_sample_blob(rng, 0.678, 0.668, 0.008, 0.0035, 95, angle_deg=5))
    c9.append(_sample_blob(rng, 0.545, 0.885, 0.002, 0.002, 16))

    # 合并并裁剪到安全绘图域 [0.275..0.968, 0.052..0.928]
    all_xy = []
    all_lbl = []
    for cid in range(10):
        arr = np.vstack(clusters[cid])
        # 确保不侵犯左侧图例和底部 L 轴文字
        keep = (
            (arr[:, 0] >= 0.274)
            & (arr[:, 0] <= 0.966)
            & (arr[:, 1] >= 0.052)
            & (arr[:, 1] <= 0.930)
            & ~((arr[:, 0] < 0.365) & (arr[:, 1] > 0.24) & (arr[:, 1] < 0.48) & (cid != 4) & (cid != 7))
        )
        arr = arr[keep]
        all_xy.append(arr)
        all_lbl.append(np.full(len(arr), cid, dtype=int))

    xy = np.vstack(all_xy)
    lbl = np.concatenate(all_lbl)
    # 全局随机打乱绘制顺序，确保交界处自然融合
    perm = rng.permutation(len(lbl))
    return xy[perm], lbl[perm]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 严格复刻参考图宽高比 1856 x 1424 (ar=1.3034)
    fig_w, fig_h = 1856.0 / 240.0, 1424.0 / 240.0
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 隐形全画幅锚点确保 bbox_inches="tight" 保持精确 1:1 构图与纵横比
    ax.add_patch(
        Rectangle(
            (0.002, 0.002),
            0.996,
            0.996,
            fill=False,
            edgecolor="#FFFFFF",
            linewidth=0.2,
            alpha=0.01,
        )
    )

    dot_colors, text_colors = _resolve_colors()

    # 1. 高密 UMAP 散点云（散点色略微沉稳，还原原图出版级栅格叠印质感）
    xy, lbl = _generate_umap_clouds(seed=202604)
    scatter_palette = [_darken_hex(c, factor=0.86, desat=0.14) for c in dot_colors]
    point_colors = np.array(scatter_palette)[lbl]
    ax.scatter(
        xy[:, 0],
        xy[:, 1],
        c=point_colors,
        s=0.46,
        marker="o",
        linewidths=0.0,
        alpha=0.92,
        rasterized=True,
        zorder=2,
    )

    # 2. 面板编号 C 与标题
    ax.text(
        0.041,
        0.928,
        "C",
        fontsize=17.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
        zorder=5,
    )
    ax.text(
        0.098,
        0.903,
        "高层簇群注释",
        fontsize=15.0,
        fontweight="normal",
        color="#151515",
        ha="left",
        va="center",
        zorder=5,
    )

    # 3. 左侧 10 项图例（圆点精确对齐参考图 y 坐标）
    legend_y_top = [
        0.2953,
        0.3445,
        0.3947,
        0.4414,
        0.4930,
        0.5425,
        0.5916,
        0.6415,
        0.6910,
        0.7423,
    ]
    cx_dot = 0.0671
    tx_label = 0.0970
    # 椭圆修正确保圆点在非正方形画布上呈正圆
    r_y = 0.0155
    r_x = r_y * (fig_h / fig_w)
    for idx, yt in enumerate(legend_y_top):
        yc = 1.0 - yt
        dot = Ellipse(
            (cx_dot, yc),
            width=r_x * 2.0,
            height=r_y * 2.0,
            facecolor=dot_colors[idx],
            edgecolor="none",
            zorder=6,
        )
        ax.add_patch(dot)
        ax.text(
            tx_label,
            yc,
            _CLUSTER_LABELS[idx],
            fontsize=13.2,
            fontweight="normal",
            color=text_colors[idx],
            ha="left",
            va="center",
            zorder=6,
        )

    # 4. 左下角 UMAP L 型参考坐标轴
    ax_x0 = 0.2769
    ax_x1 = 0.3987
    ax_y0 = 1.0 - 0.9452  # 0.0548
    ax_y1 = 1.0 - 0.7837  # 0.2163
    ax.plot(
        [ax_x0, ax_x0, ax_x1],
        [ax_y1, ax_y0, ax_y0],
        color="#222222",
        linewidth=0.95,
        solid_capstyle="projecting",
        zorder=5,
    )
    ax.text(
        0.343,
        0.075,
        "UMAP 1",
        fontsize=10.2,
        color="#1C1C1C",
        ha="center",
        va="center",
        zorder=5,
    )
    ax.text(
        0.295,
        0.145,
        "UMAP 2",
        fontsize=10.2,
        color="#1C1C1C",
        ha="center",
        va="center",
        rotation=90,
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
