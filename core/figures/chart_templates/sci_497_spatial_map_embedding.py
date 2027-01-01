"""Standalone 1:1 pure-code replication of multi-panel UMAP subclass annotation (d00497).

Chinese-localized and domain-desensitized into generic system/zone/cluster terminology.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Rectangle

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


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _build_recolor_list(n: int) -> list[str]:
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom:
        base = list(get_palette("auto"))
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [to_hex(cmap(v)) for v in np.linspace(0.08, 0.94, max(n, 2))]
    else:
        return []
    if not base:
        cmap = plt.get_cmap("viridis")
        return [to_hex(cmap(v)) for v in np.linspace(0.08, 0.94, max(n, 2))]
    out = []
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        for i in range(n):
            c1 = np.array(to_rgb(base[i % len(base)]))
            c2 = np.array(to_rgb(cmap(0.10 + 0.82 * (i / max(n - 1, 1)))))
            out.append(to_hex(np.clip(0.55 * c1 + 0.45 * c2, 0.0, 1.0)))
    else:
        for i in range(n):
            out.append(base[i % len(base)])
    return out


def _darken(hex_color: str, factor: float = 0.78) -> str:
    r, g, b = to_rgb(hex_color)
    return to_hex((r * factor, g * factor, b * factor))


def _blob(
    rng: np.random.Generator,
    n: int,
    cx: float,
    cy: float,
    sx: float,
    sy: float,
    angle_deg: float = 0.0,
    skew_x: float = 0.0,
    skew_y: float = 0.0,
    warp_amp: float = 0.0,
    warp_freq: float = 2.5,
    warp_phase: float = 0.0,
    ring: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate an organic 2D cluster cloud with optional curvature and texture."""
    angles = rng.uniform(0.0, 2.0 * np.pi, size=n)
    radii = np.sqrt(rng.beta(1.55, 2.35, size=n)) * (1.0 + 0.14 * rng.standard_normal(n))
    radii = np.clip(radii, 0.0, 1.55)
    if ring > 0.0:
        radii = (1.0 - ring) * radii + ring * (0.72 + 0.25 * rng.standard_normal(n))
    x0 = radii * np.cos(angles) * sx
    y0 = radii * np.sin(angles) * sy
    if skew_x != 0.0:
        x0 = x0 + skew_x * (y0 ** 2)
    if skew_y != 0.0:
        y0 = y0 + skew_y * (x0 ** 2)
    if warp_amp != 0.0:
        y0 = y0 + warp_amp * np.sin(warp_freq * x0 / max(sx, 1e-4) + warp_phase)
        x0 = x0 + 0.55 * warp_amp * np.cos(warp_freq * y0 / max(sy, 1e-4) - warp_phase)
    theta = np.deg2rad(angle_deg)
    ct, st = np.cos(theta), np.sin(theta)
    x = cx + ct * x0 - st * y0
    y = cy + st * x0 + ct * y0
    return x, y


def _streak(
    rng: np.random.Generator,
    n: int,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    width: float = 0.012,
    bend: float = 0.0,
    taper: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate a curved tendril/streak between two points."""
    t = rng.beta(1.15, 1.15, size=n)
    dx, dy = x1 - x0, y1 - y0
    length = max(np.hypot(dx, dy), 1e-6)
    nx, ny = -dy / length, dx / length
    w_scale = (0.35 + 0.95 * np.sin(np.pi * t)) if taper else 1.0
    offset = bend * np.sin(np.pi * t) + rng.normal(0.0, width, size=n) * w_scale
    x = x0 + t * dx + offset * nx
    y = y0 + t * dy + offset * ny
    return x, y


def _generate_manifold(seed: int = 202604):
    """Build the shared synthetic UMAP manifold used by panels B, C, and D."""
    rng = np.random.default_rng(seed)

    xs, ys, sub_ids, broad_ids, sizes = [], [], [], [], []

    def add(x, y, sid, bid, sz=1.55):
        xs.append(x)
        ys.append(y)
        sub_ids.append(np.full(len(x), sid, dtype=np.int32))
        broad_ids.append(np.full(len(x), bid, dtype=np.int32))
        sizes.append(np.full(len(x), sz, dtype=np.float32))

    # Subclass IDs (0..26) & Broad class IDs (0..10)
    # Broad classes:
    # 0: 大类甲·簇A (purple)    1: 大类乙·核心 (steel blue)   2: 边缘支路 (crimson)
    # 3: 支撑态簇 (gold)       4: 响应态簇 (mint)           5: 远端簇乙 (teal)
    # 6: 过渡簇甲 (peach-tan)  7: 混合态簇 (blue-green)     8: 调制态簇 (aqua)
    # 9: 大类丙·簇B (terracotta) 10: 大类丁·簇C (salmon)    11: 远端簇甲 (warm peach)

    # 0: 主簇 A-01 (STR D2 SPN) - top-left large kidney blob
    x1, y1 = _blob(rng, 5200, 0.215, 0.785, 0.145, 0.105, -8.0, skew_y=-1.2, warp_amp=0.014, warp_phase=0.4)
    x2, y2 = _blob(rng, 3400, 0.125, 0.755, 0.088, 0.095, 22.0, skew_x=0.8)
    x3, y3 = _blob(rng, 2600, 0.305, 0.775, 0.085, 0.072, -25.0, warp_amp=0.010, warp_phase=1.2)
    x4, y4 = _streak(rng, 520, 0.085, 0.680, 0.210, 0.625, width=0.018, bend=-0.022)
    x5, y5 = _blob(rng, 680, 0.195, 0.655, 0.095, 0.045, 8.0)
    x6, y6 = _streak(rng, 200, 0.340, 0.700, 0.440, 0.655, width=0.020, bend=-0.010)
    add(np.concatenate([x1, x2, x3, x4, x5, x6]), np.concatenate([y1, y2, y3, y4, y5, y6]), 0, 0, 1.55)

    # 1: 主簇 A-02 (STR D1 SPN) - mid-left large violet blob
    x1, y1 = _blob(rng, 5100, 0.175, 0.365, 0.132, 0.118, 12.0, warp_amp=0.016, warp_phase=2.1)
    x2, y2 = _blob(rng, 2900, 0.095, 0.425, 0.078, 0.082, -20.0, skew_x=-0.9)
    x3, y3 = _blob(rng, 2500, 0.255, 0.315, 0.088, 0.088, 18.0, skew_y=0.9)
    x4, y4 = _blob(rng, 1100, 0.295, 0.465, 0.062, 0.048, -14.0)
    x5, y5 = _streak(rng, 450, 0.140, 0.500, 0.180, 0.555, width=0.020, bend=0.012)
    add(np.concatenate([x1, x2, x3, x4, x5]), np.concatenate([y1, y2, y3, y4, y5]), 1, 0, 1.55)

    # 2: 主簇 A-03 (STR Eccentric SPN) - coral wedge right of D1
    x1, y1 = _blob(rng, 2700, 0.415, 0.340, 0.064, 0.092, -16.0, skew_x=0.8, warp_amp=0.010, warp_phase=0.8)
    x2, y2 = _streak(rng, 780, 0.365, 0.260, 0.485, 0.440, width=0.020, bend=-0.012)
    x3, y3 = _blob(rng, 580, 0.395, 0.255, 0.045, 0.042, 10.0)
    add(np.concatenate([x1, x2, x3]), np.concatenate([y1, y2, y3]), 2, 0, 1.50)

    # 3: 核心簇 B-01 (Oligodendrocyte) - tall teal mountain top center
    x1, y1 = _blob(rng, 5200, 0.642, 0.720, 0.088, 0.105, -6.0, warp_amp=0.010, warp_phase=0.3)
    x2, y2 = _blob(rng, 3300, 0.662, 0.855, 0.056, 0.095, -14.0, skew_x=-1.4)
    x3, y3 = _streak(rng, 950, 0.678, 0.900, 0.688, 0.990, width=0.024, bend=0.010)
    x4, y4 = _blob(rng, 1600, 0.592, 0.670, 0.052, 0.065, 22.0)
    x5, y5 = _blob(rng, 780, 0.695, 0.640, 0.042, 0.036, -15.0)
    # Sparse bridge dots to the left
    x6, y6 = _streak(rng, 85, 0.460, 0.665, 0.560, 0.675, width=0.020, bend=0.008)
    add(np.concatenate([x1, x2, x3, x4, x5, x6]), np.concatenate([y1, y2, y3, y4, y5, y6]), 3, 1, 1.48)

    # 4: 前体簇 B-02 (OPC) - compact cyan teardrop
    x1, y1 = _blob(rng, 1300, 0.785, 0.648, 0.034, 0.042, 12.0, skew_x=-1.2)
    x2, y2 = _streak(rng, 220, 0.775, 0.680, 0.768, 0.720, width=0.009, bend=-0.005)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 4, 1, 1.50)

    # 5: 外缘簇 C-01 (VLMC) - orange vertical streak
    x1, y1 = _streak(rng, 210, 0.855, 0.635, 0.848, 0.772, width=0.008, bend=-0.012)
    x2, y2 = _blob(rng, 110, 0.858, 0.735, 0.014, 0.028, 10.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 5, 2, 1.55)

    # 6: 内衬簇 C-02 (Endo) - yellow-gold vertical streak
    x1, y1 = _streak(rng, 160, 0.835, 0.625, 0.838, 0.722, width=0.007, bend=0.009)
    add(x1, y1, 6, 2, 1.55)

    # 7: 包络簇 C-03 (Pericyte) - pink diagonal streak
    x1, y1 = _streak(rng, 180, 0.885, 0.685, 0.942, 0.775, width=0.007, bend=-0.014)
    x2, y2 = _blob(rng, 85, 0.918, 0.735, 0.014, 0.018, -32.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 7, 2, 1.55)

    # 8: 张力簇 C-04 (SMC) - reddish-brown thin streak
    x1, y1 = _streak(rng, 120, 0.875, 0.640, 0.905, 0.715, width=0.006, bend=0.008)
    add(x1, y1, 8, 2, 1.55)

    # 9: 支撑簇 C-05 (Astrocyte) - pale coral wispy horizontal band
    x1, y1 = _blob(rng, 420, 0.895, 0.612, 0.055, 0.018, 4.0, warp_amp=0.006, warp_phase=0.5)
    x2, y2 = _streak(rng, 210, 0.825, 0.608, 0.965, 0.620, width=0.010, bend=-0.008)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 9, 3, 1.48)

    # 10: 巡检簇 D-01 (Microglia) - soft lavender cloud
    x1, y1 = _blob(rng, 480, 0.848, 0.505, 0.045, 0.036, -12.0)
    x2, y2 = _blob(rng, 140, 0.892, 0.525, 0.025, 0.018, 20.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 10, 4, 1.48)

    # 11: 哨兵簇 D-02 (Lymphocyte) - small sky blue wing
    x1, y1 = _streak(rng, 130, 0.915, 0.495, 0.985, 0.478, width=0.007, bend=0.006)
    add(x1, y1, 11, 4, 1.55)

    # 12: 离散簇 F-01 (OT Granule) - small brown crescent
    x1, y1 = _streak(rng, 120, 0.355, 0.460, 0.405, 0.525, width=0.011, bend=-0.014)
    x2, y2 = _blob(rng, 60, 0.382, 0.505, 0.016, 0.018, 15.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 12, 0, 1.60)

    # 13: 边界簇 F-02 (OB MEIS2) - tiny royal blue cluster
    x1, y1 = _blob(rng, 85, 0.425, 0.505, 0.014, 0.018, -22.0)
    add(x1, y1, 13, 0, 1.60)

    # 14: 过渡簇 F-03 (STR RSPO2) - lilac wispy arc
    x1, y1 = _streak(rng, 160, 0.505, 0.435, 0.595, 0.415, width=0.016, bend=0.018)
    x2, y2 = _blob(rng, 110, 0.555, 0.422, 0.028, 0.024, 15.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 14, 6, 1.50)

    # 15: 枢纽簇 F-04 (ONECUT1) - olive-lime + purple core of hub
    x1, y1 = _blob(rng, 420, 0.655, 0.415, 0.036, 0.038, -8.0)
    x2, y2 = _streak(rng, 180, 0.635, 0.455, 0.675, 0.365, width=0.014, bend=0.012)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 15, 7, 1.48)

    # 16: 驱动簇 E-01 (Cholinergic) - blue-indigo hub upper right
    x1, y1 = _blob(rng, 320, 0.720, 0.455, 0.032, 0.028, 32.0)
    x2, y2 = _streak(rng, 130, 0.680, 0.415, 0.745, 0.478, width=0.012, bend=-0.010)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 16, 7, 1.48)

    # 17: 子簇 S-01（活跃） (CN LHX8 GABA) - bright orange-red spoke in hub
    x1, y1 = _streak(rng, 280, 0.625, 0.375, 0.672, 0.255, width=0.012, bend=0.016)
    x2, y2 = _blob(rng, 130, 0.648, 0.315, 0.020, 0.025, -18.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 17, 9, 1.50)

    # 18: 子簇 S-02（混合） (CN GABA-Glut) - dark forest green hub spokes
    x1, y1 = _streak(rng, 260, 0.610, 0.395, 0.715, 0.365, width=0.013, bend=-0.014)
    x2, y2 = _blob(rng, 140, 0.685, 0.382, 0.028, 0.024, 15.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 18, 7, 1.48)

    # 19: 子簇 S-03（中间） (IP PAX7) - warm yellow wisps in hub
    x1, y1 = _streak(rng, 210, 0.595, 0.345, 0.678, 0.335, width=0.011, bend=0.012)
    x2, y2 = _blob(rng, 90, 0.615, 0.355, 0.018, 0.020, 20.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 19, 6, 1.50)

    # 20: 子簇 S-04（调制） (M Dopa) - aqua mint wisps lower hub
    x1, y1 = _streak(rng, 210, 0.625, 0.295, 0.695, 0.245, width=0.011, bend=-0.010)
    x2, y2 = _blob(rng, 100, 0.665, 0.265, 0.018, 0.018, 12.0)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 20, 8, 1.50)

    # 21: 远端簇 G-03 (F GABA) - steel blue hub tail going down-right
    x1, y1 = _streak(rng, 320, 0.665, 0.335, 0.742, 0.205, width=0.011, bend=-0.012)
    x2, y2 = _blob(rng, 260, 0.595, 0.388, 0.042, 0.036, 12.0)
    x3, y3 = _streak(rng, 220, 0.555, 0.335, 0.640, 0.395, width=0.016, bend=0.014)
    add(np.concatenate([x1, x2, x3]), np.concatenate([y1, y2, y3]), 21, 7, 1.48)

    # Extra purple/blue central hub bridge to enrich starburst density
    xh, yh = _blob(rng, 420, 0.645, 0.395, 0.052, 0.045, 8.0)
    add(xh, yh, 27, 7, 1.45)

    # 22: 远端簇 G-01 (F Glut) - lower-right olive + sage double oval
    x1, y1 = _blob(rng, 680, 0.818, 0.315, 0.058, 0.034, 10.0, warp_amp=0.008, warp_phase=1.0)
    x2, y2 = _streak(rng, 160, 0.725, 0.355, 0.810, 0.325, width=0.010, bend=-0.012)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 22, 5, 1.52)

    # 22b (sid 28): sage-mint cap of F Glut
    x1, y1 = _blob(rng, 360, 0.905, 0.348, 0.040, 0.025, 12.0)
    add(x1, y1, 28, 5, 1.52)

    # 23: 远端簇 G-02 (F M Glut) - small lime-yellow cluster below F Glut
    x1, y1 = _blob(rng, 190, 0.905, 0.235, 0.026, 0.018, -10.0)
    add(x1, y1, 23, 5, 1.55)

    # 24: 分支簇 H-01 (CN VIP) - bright emerald vertical tear-drop
    x1, y1 = _blob(rng, 290, 0.688, 0.205, 0.024, 0.030, -14.0)
    x2, y2 = _streak(rng, 120, 0.665, 0.255, 0.695, 0.175, width=0.009, bend=0.007)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 24, 10, 1.55)

    # 25: 分支簇 H-02 (CN LAMP5-CXCL14) - warm tan oval
    x1, y1 = _blob(rng, 310, 0.625, 0.205, 0.028, 0.024, 10.0)
    add(x1, y1, 25, 10, 1.55)

    # 26: 分支簇 H-03 (CN LAMP5-LHX6) - orange-brown patch
    x1, y1 = _blob(rng, 210, 0.568, 0.195, 0.022, 0.018, -12.0)
    x2, y2 = _streak(rng, 90, 0.590, 0.245, 0.555, 0.175, width=0.008, bend=-0.006)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 26, 9, 1.55)

    # 29: 分支簇 H-04 (CN ST18) - olive kidney blob bottom left
    x1, y1 = _blob(rng, 720, 0.515, 0.135, 0.048, 0.038, 18.0, warp_amp=0.007, warp_phase=0.6)
    x2, y2 = _streak(rng, 160, 0.525, 0.165, 0.565, 0.235, width=0.010, bend=-0.010)
    add(np.concatenate([x1, x2]), np.concatenate([y1, y2]), 29, 9, 1.55)

    # 30: 细支簇 H-05 (CN MEIS2) - lime streak left of lower hub
    x1, y1 = _streak(rng, 150, 0.515, 0.245, 0.575, 0.305, width=0.008, bend=0.008)
    add(x1, y1, 30, 10, 1.55)

    # 31: 细支簇 H-06 (STR SST-CHODL) - small peach/grey streak
    x1, y1 = _streak(rng, 110, 0.495, 0.205, 0.545, 0.255, width=0.007, bend=-0.007)
    add(x1, y1, 31, 10, 1.55)

    # 32: 独立簇 I-01 (FM GATA3 GABA) - bottom vivid violet blob
    x1, y1 = _blob(rng, 440, 0.688, 0.048, 0.048, 0.028, 12.0, warp_amp=0.006, warp_phase=1.8)
    add(x1, y1, 32, 11, 1.55)

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    sid_all = np.concatenate(sub_ids)
    bid_all = np.concatenate(broad_ids)
    sz_all = np.concatenate(sizes)

    # Subtle global micro-jitter + shuffle draw order for natural mixing
    perm = rng.permutation(len(x_all))
    x_all = x_all[perm]
    y_all = y_all[perm]
    sid_all = sid_all[perm]
    bid_all = bid_all[perm]
    sz_all = sz_all[perm]

    # Generate Panel B regional zone assignments (0..8) with realistic spatial gradients
    # 0: 分区 A1 (#F6857F peach)  1: 分区 A2 (#AC4642 maroon-rose)  2: 分区 A3 (#430301 dark brown-red)
    # 3: 分区 B1 (#F88F34 orange) 4: 分区 B2 (#6CBB46 light green)  5: 分区 B3 (#007500 dark green)
    # 6: 分区 C1 (#FF2501 red)    7: 分区 C2 (#0B4E9C navy)         8: 分区 C3 (#6B97C4 steel blue)
    n = len(x_all)
    logits = np.zeros((n, 9), dtype=np.float64)
    # Base moderate prior
    logits[:, :] = -0.35

    # STR D2 SPN (sid==0): top edge maroon, center peach/orange, right side blue
    m = sid_all == 0
    logits[m, 0] += 1.65 * np.exp(-((x_all[m] - 0.14) ** 2 + (y_all[m] - 0.72) ** 2) / 0.015)
    logits[m, 1] += 1.45 * np.exp(-((x_all[m] - 0.17) ** 2 + (y_all[m] - 0.85) ** 2) / 0.009)
    logits[m, 2] += 2.25 * np.exp(-((x_all[m] - 0.21) ** 2 + (y_all[m] - 0.89) ** 2) / 0.004)
    logits[m, 3] += 1.85 * np.exp(-((x_all[m] - 0.13) ** 2 + (y_all[m] - 0.80) ** 2) / 0.014)
    logits[m, 7] += 1.95 * np.exp(-((x_all[m] - 0.34) ** 2 + (y_all[m] - 0.79) ** 2) / 0.009)
    logits[m, 8] += 1.65 * np.exp(-((x_all[m] - 0.30) ** 2 + (y_all[m] - 0.71) ** 2) / 0.010)
    logits[m, 4] += 0.90 * np.exp(-((x_all[m] - 0.25) ** 2 + (y_all[m] - 0.67) ** 2) / 0.008)

    # STR D1 SPN (sid==1): peach/orange interior, dark maroon left tip, navy/green bottom
    m = sid_all == 1
    logits[m, 0] += 1.95 * np.exp(-((x_all[m] - 0.19) ** 2 + (y_all[m] - 0.42) ** 2) / 0.016)
    logits[m, 3] += 1.75 * np.exp(-((x_all[m] - 0.12) ** 2 + (y_all[m] - 0.34) ** 2) / 0.012)
    logits[m, 2] += 2.15 * np.exp(-((x_all[m] - 0.05) ** 2 + (y_all[m] - 0.42) ** 2) / 0.005)
    logits[m, 1] += 1.35 * np.exp(-((x_all[m] - 0.09) ** 2 + (y_all[m] - 0.32) ** 2) / 0.008)
    logits[m, 7] += 2.10 * np.exp(-((x_all[m] - 0.18) ** 2 + (y_all[m] - 0.25) ** 2) / 0.008)
    logits[m, 8] += 1.55 * np.exp(-((x_all[m] - 0.27) ** 2 + (y_all[m] - 0.30) ** 2) / 0.010)
    logits[m, 5] += 1.35 * np.exp(-((x_all[m] - 0.26) ** 2 + (y_all[m] - 0.24) ** 2) / 0.007)

    # STR Eccentric SPN (sid==2): blue/navy + orange + green mix
    m = sid_all == 2
    logits[m, 7] += 1.60
    logits[m, 8] += 1.35
    logits[m, 3] += 1.25
    logits[m, 4] += 1.15
    logits[m, 0] += 0.90

    # Oligo / OPC (sid in 3,4): rich mixed tapestry of peach, orange, brown, blue, green
    m = np.isin(sid_all, [3, 4])
    logits[m, 0] += 1.45
    logits[m, 1] += 1.20
    logits[m, 3] += 1.50
    logits[m, 4] += 0.95
    logits[m, 5] += 0.95
    logits[m, 7] += 1.25
    logits[m, 8] += 1.35
    logits[m, 6] += 0.85

    # Vascular + Astro + Immune (sid 5..11): red, orange, green, navy mix
    m = (sid_all >= 5) & (sid_all <= 11)
    logits[m, 6] += 1.75
    logits[m, 3] += 1.35
    logits[m, 5] += 1.25
    logits[m, 7] += 1.15
    logits[m, 1] += 0.95

    # Central hub + lower clusters (sid >= 12): vivid red (MGM1), green, blue, orange
    m = sid_all >= 12
    logits[m, 6] += 1.95
    logits[m, 4] += 1.30
    logits[m, 5] += 1.35
    logits[m, 7] += 1.20
    logits[m, 8] += 1.25
    logits[m, 3] += 1.10
    logits[m, 0] += 0.70

    # Extra bright red focus in hub core and bottom cluster
    m = np.isin(sid_all, [17, 19, 20, 29, 32])
    logits[m, 6] += 0.95

    noise = rng.gumbel(0.0, 0.48, size=logits.shape)
    reg_all = np.argmax(logits + noise, axis=1).astype(np.int32)

    return x_all, y_all, reg_all, bid_all, sid_all, sz_all


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    recolor = _is_recolor_mode()

    # Exact colors sampled from reference image
    region_names = [
        "分区 A1", "分区 A2", "分区 A3", "分区 B1", "分区 B2",
        "分区 B3", "分区 C1", "分区 C2", "分区 C3",
    ]
    region_colors_default = [
        "#F6857F", "#AC4642", "#430301", "#F88F34", "#6CBB46",
        "#007500", "#FF2501", "#0B4E9C", "#6B97C4",
    ]

    broad_colors_default = [
        "#8706D4",  # 0 大类甲·簇A
        "#6E9AC6",  # 1 大类乙·核心
        "#C82020",  # 2 边缘支路
        "#DAC660",  # 3 支撑态簇
        "#9CD5B8",  # 4 响应态簇
        "#3E9E98",  # 5 远端簇乙
        "#F2B88C",  # 6 过渡簇甲
        "#6EA8CE",  # 7 混合态簇
        "#55C4AC",  # 8 调制态簇
        "#D4603C",  # 9 大类丙·簇B
        "#EE9E84",  # 10 大类丁·簇C
        "#F7BE8B",  # 11 远端簇甲
    ]

    sub_colors_default = {
        0: "#9A1896",   # STR D2 SPN
        1: "#CE75FF",   # STR D1 SPN
        2: "#FF7575",   # STR Eccentric SPN
        3: "#2F7A99",   # Oligodendrocyte
        4: "#5DC2CD",   # OPC
        5: "#FF7F06",   # VLMC
        6: "#D9BE43",   # Endo
        7: "#D35B9B",   # Pericyte
        8: "#A64B58",   # SMC
        9: "#F8A6A2",   # Astrocyte
        10: "#D5D7FE",  # Microglia
        11: "#81C1F5",  # Lymphocyte
        12: "#AB7738",  # OT Granule
        13: "#5C6DF8",  # OB MEIS2
        14: "#CFA8D8",  # STR RSPO2
        15: "#8FB052",  # ONECUT1
        16: "#7094E0",  # Cholinergic
        17: "#F7380B",  # CN LHX8 GABA
        18: "#417743",  # CN GABA-Glut
        19: "#FED579",  # IP PAX7
        20: "#77EFC9",  # M Dopa
        21: "#7DA4E2",  # F GABA
        22: "#697912",  # F Glut (olive)
        23: "#DCE856",  # F M Glut
        24: "#1DC06B",  # CN VIP
        25: "#E6B773",  # CN LAMP5-CXCL14
        26: "#E29157",  # CN LAMP5-LHX6
        27: "#9B7CE8",  # hub violet core
        28: "#69BFA1",  # F Glut (sage cap)
        29: "#758322",  # CN ST18
        30: "#C5E856",  # CN MEIS2
        31: "#929498",  # STR SST-CHODL
        32: "#7F3AFF",  # FM GATA3 GABA
    }

    if recolor:
        r_cols = _build_recolor_list(len(region_colors_default))
        b_cols = _build_recolor_list(len(broad_colors_default))
        s_list = _build_recolor_list(len(sub_colors_default))
        s_cols = {k: s_list[i % len(s_list)] for i, k in enumerate(sorted(sub_colors_default))}
    else:
        r_cols = region_colors_default
        b_cols = broad_colors_default
        s_cols = sub_colors_default

    x, y, reg, broad, sub, sz = _generate_manifold()

    # Exact aspect ratio of reference (1759 x 2025, AR = 0.86864)
    fig = plt.figure(figsize=(8.80, 10.13), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel B (top-left)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.042, 0.596, 0.452, 0.335])
    ax_b.set_facecolor("#FFFFFF")
    reg_color_arr = np.array(r_cols)[reg]
    ax_b.scatter(x, y, c=reg_color_arr, s=sz * 0.85, marker="o", edgecolors="none", alpha=0.94, rasterized=True)
    ax_b.set_xlim(-0.02, 1.05)
    ax_b.set_ylim(-0.02, 1.03)
    ax_b.axis("off")

    # Panel B label
    fig.text(0.064, 0.935, "B", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="center")

    # Panel B legend box (top-right inside B, 2 columns matching original)
    leg_x0, leg_y0, leg_w, leg_h = 0.70, 0.805, 0.345, 0.210
    leg_box = Rectangle(
        (leg_x0, leg_y0), leg_w, leg_h,
        transform=ax_b.transAxes,
        facecolor="#FFFFFF",
        edgecolor="#CCCCCC",
        linewidth=0.75,
        zorder=10,
        alpha=0.97,
    )
    ax_b.add_patch(leg_box)
    for i in range(9):
        col = i // 5
        row = i % 5
        tx = leg_x0 + 0.022 + col * 0.172
        ty = leg_y0 + leg_h - 0.026 - row * 0.039
        swatch = Rectangle(
            (tx, ty - 0.015), 0.038, 0.026,
            transform=ax_b.transAxes,
            facecolor=r_cols[i],
            edgecolor="none",
            zorder=11,
        )
        ax_b.add_patch(swatch)
        txt_col = r_cols[i] if i not in (0, 3) else _darken(r_cols[i], 0.80)
        ax_b.text(
            tx + 0.047, ty - 0.002, region_names[i],
            transform=ax_b.transAxes,
            fontsize=7.0,
            fontweight="bold",
            color=txt_col,
            ha="left",
            va="center",
            zorder=12,
        )

    # ------------------------------------------------------------------
    # Panel C (top-right)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.506, 0.596, 0.452, 0.335])
    ax_c.set_facecolor("#FFFFFF")
    broad_color_arr = np.array(b_cols)[broad]
    ax_c.scatter(x, y, c=broad_color_arr, s=sz * 0.85, marker="o", edgecolors="none", alpha=0.94, rasterized=True)
    ax_c.set_xlim(-0.02, 1.05)
    ax_c.set_ylim(-0.02, 1.03)
    ax_c.axis("off")

    fig.text(0.528, 0.935, "C", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="center")

    # Panel C annotations (clean pill boxes & colored text, zero overlap)
    def c_pill(u, v, txt, bg_col, fg="#FFFFFF", fs=6.4):
        ax_c.text(
            u, v, txt,
            fontsize=fs, fontweight="bold", color=fg,
            ha="center", va="center", zorder=12,
            bbox=dict(boxstyle="round,pad=0.18", facecolor=bg_col, edgecolor="#FFFFFF", linewidth=0.55, alpha=0.93),
        )

    def c_txt(u, v, txt, fg, fs=6.2, ha="center"):
        ax_c.text(
            u, v, txt,
            fontsize=fs, fontweight="bold", color=fg,
            ha=ha, va="center", zorder=12,
            path_effects=[pe.withStroke(linewidth=1.6, foreground="#FFFFFF")],
        )

    c_pill(0.180, 0.388, "大类甲·簇A", b_cols[0], "#FFFFFF", 6.5)
    c_pill(0.642, 0.770, "大类乙·核心", b_cols[1], "#FFFFFF", 6.5)
    c_txt(0.895, 0.830, "边缘支路", _darken(b_cols[2], 0.92), 6.2)
    c_pill(0.925, 0.618, "支撑态簇", _darken(b_cols[3], 0.88), "#FFFFFF", 6.0)
    c_pill(0.865, 0.495, "响应态簇", _darken(b_cols[4], 0.82), "#FFFFFF", 6.0)
    c_txt(0.495, 0.505, "过渡簇甲", _darken(b_cols[6], 0.72), 6.0)
    c_txt(0.700, 0.515, "混合态簇", _darken(b_cols[7], 0.86), 6.0)
    c_txt(0.895, 0.390, "远端簇乙", _darken(b_cols[5], 0.85), 6.0)
    c_txt(0.768, 0.195, "调制态簇", _darken(b_cols[8], 0.78), 5.9)
    c_txt(0.390, 0.165, "大类丙·簇B", _darken(b_cols[9], 0.88), 6.1)
    c_txt(0.735, 0.115, "大类丁·簇C", _darken(b_cols[10], 0.82), 6.0)
    c_pill(0.690, 0.042, "远端簇甲", _darken(b_cols[11], 0.94), "#FFFFFF", 6.0)

    # ------------------------------------------------------------------
    # Panel D (bottom full width, larger detailed subclass map)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.058, 0.022, 0.885, 0.556])
    ax_d.set_facecolor("#FFFFFF")
    sub_palette_vec = np.array([s_cols[i] for i in range(max(s_cols) + 1)])
    sub_color_arr = sub_palette_vec[sub]
    ax_d.scatter(x, y, c=sub_color_arr, s=sz * 2.05, marker="o", edgecolors="none", alpha=0.94, rasterized=True)
    ax_d.set_xlim(-0.04, 1.12)
    ax_d.set_ylim(-0.03, 1.03)
    ax_d.axis("off")

    fig.text(0.064, 0.562, "D", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.262, 0.558, "子簇分类", fontsize=24.5, fontweight="normal", color="#000000", ha="left", va="center")

    # Top-right 4-item legend in Panel D (matching exact layout & style)
    d_leg = [
        ("子簇 S-01（活跃）", s_cols[17], _darken(s_cols[17], 0.92)),
        ("子簇 S-02（混合）", s_cols[18], _darken(s_cols[18], 0.96)),
        ("子簇 S-03（中间）", s_cols[19], _darken(s_cols[19], 0.78)),
        ("子簇 S-04（调制）", s_cols[20], _darken(s_cols[20], 0.72)),
    ]
    for idx, (label, swatch_c, text_c) in enumerate(d_leg):
        ly = 0.962 - idx * 0.037
        lx = 0.722
        rect = Rectangle(
            (lx, ly - 0.012), 0.026, 0.024,
            transform=ax_d.transAxes,
            facecolor=swatch_c,
            edgecolor="none",
            zorder=11,
        )
        ax_d.add_patch(rect)
        ax_d.text(
            lx + 0.035, ly, label,
            transform=ax_d.transAxes,
            fontsize=10.2,
            fontweight="bold",
            color=text_c,
            ha="left",
            va="center",
            zorder=12,
        )

    # Helper functions for Panel D labels
    def d_box(u, v, txt, bg_col, fs=9.8, edge_col="#FFFFFF", alpha=0.84, pad=0.22):
        ax_d.text(
            u, v, txt,
            fontsize=fs, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", zorder=14,
            bbox=dict(boxstyle=f"round,pad={pad}", facecolor=bg_col, edgecolor=edge_col, linewidth=0.85, alpha=alpha),
        )

    def d_lbl(u, v, txt, col, fs=9.3, ha="center", arrow_to=None, weight="bold"):
        kw = dict(
            fontsize=fs, fontweight=weight, color=col,
            ha=ha, va="center", zorder=14,
            path_effects=[pe.withStroke(linewidth=2.3, foreground="#FFFFFF")],
        )
        if arrow_to is not None:
            ax_d.annotate(
                txt, xy=arrow_to, xytext=(u, v),
                arrowprops=dict(arrowstyle="-", color="#222222", lw=0.72, shrinkA=2, shrinkB=2),
                **kw,
            )
        else:
            ax_d.text(u, v, txt, **kw)

    # Major boxed subclass labels
    d_box(0.215, 0.785, "主簇 A-01", s_cols[0], fs=10.2)
    d_box(0.175, 0.375, "主簇 A-02", s_cols[1], fs=10.2)
    d_box(0.415, 0.340, "主簇 A-03", s_cols[2], fs=9.5)
    d_box(0.642, 0.715, "核心簇 B-01", s_cols[3], fs=9.8)
    d_box(0.942, 0.612, "支撑簇 C-05", _darken(s_cols[9], 0.96), fs=9.3)
    d_box(0.690, 0.045, "独立簇 I-01", s_cols[32], fs=9.6, alpha=0.92)

    # Vascular & glial / immune labels (spaced cleanly on right)
    d_lbl(0.778, 0.722, "前体簇 B-02", _darken(s_cols[4], 0.78), fs=8.8, ha="center")
    d_lbl(0.845, 0.798, "外缘簇 C-01", _darken(s_cols[5], 0.90), fs=9.1)
    d_lbl(0.830, 0.762, "内衬簇 C-02", _darken(s_cols[6], 0.80), fs=8.8, ha="right")
    d_lbl(0.968, 0.778, "包络簇 C-03", _darken(s_cols[7], 0.90), fs=9.1, ha="left")
    d_lbl(0.938, 0.688, "张力簇 C-04", _darken(s_cols[8], 0.88), fs=9.0, ha="left")
    d_lbl(0.875, 0.542, "巡检簇 D-01", "#222222", fs=9.0, weight="normal")
    d_lbl(0.995, 0.448, "哨兵簇 D-02", _darken(s_cols[11], 0.82), fs=9.0, ha="left", arrow_to=(0.945, 0.488))

    # Upper-left & center hub small cluster labels (well separated with thin leaders)
    d_lbl(0.320, 0.562, "离散簇 F-01", _darken(s_cols[12], 0.85), fs=8.8, arrow_to=(0.378, 0.505))
    d_lbl(0.445, 0.568, "边界簇 F-02", _darken(s_cols[13], 0.82), fs=8.8, arrow_to=(0.425, 0.518))
    d_lbl(0.518, 0.502, "过渡簇 F-03", _darken(s_cols[14], 0.75), fs=8.8, arrow_to=(0.558, 0.428))
    d_lbl(0.648, 0.538, "枢纽簇 F-04", "#5950A8", fs=8.8, arrow_to=(0.656, 0.440))
    d_lbl(0.795, 0.402, "驱动簇 E-01", "#1A1A1A", fs=8.9, ha="left", arrow_to=(0.728, 0.450), weight="normal")

    # Right & bottom branch cluster labels (generous spacing, zero collisions)
    d_lbl(0.962, 0.305, "远端簇 G-01", _darken(s_cols[28], 0.76), fs=9.2, ha="left")
    d_lbl(0.968, 0.195, "远端簇 G-02", _darken(s_cols[23], 0.72), fs=9.0, ha="center")
    d_lbl(0.765, 0.168, "远端簇 G-03", _darken(s_cols[21], 0.80), fs=9.0, ha="left", arrow_to=(0.728, 0.225))
    d_lbl(0.702, 0.118, "分支簇 H-01", _darken(s_cols[24], 0.84), fs=8.9, ha="left")
    d_lbl(0.625, 0.118, "分支簇 H-02", _darken(s_cols[25], 0.78), fs=8.7, ha="center")
    d_lbl(0.435, 0.105, "分支簇 H-03", _darken(s_cols[26], 0.84), fs=8.7, ha="right", arrow_to=(0.556, 0.185))
    d_lbl(0.525, 0.042, "分支簇 H-04", _darken(s_cols[29], 0.88), fs=9.2)
    d_lbl(0.352, 0.258, "细支簇 H-05", "#222222", fs=8.6, ha="right", arrow_to=(0.525, 0.268), weight="normal")
    d_lbl(0.352, 0.192, "细支簇 H-06", "#C87A6A", fs=8.6, ha="right", arrow_to=(0.510, 0.218))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
