# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


THRESHOLD_Y = -np.log10(0.005)  # ~2.30103


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _rgb_to_hex(rgb: np.ndarray) -> str:
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))


def _resolve_colors():
    """Return (neg_color, pos_color, nonsig_color, thr_color)."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            neg_c = pal[0]
            pos_c = pal[1]
            # Pick a distinct third muted/darker color for non-sig points so recolor is clear
            if len(pal) >= 3:
                nonsig_rgb = _hex_to_rgb(pal[2]) * 0.42
                nonsig_c = _rgb_to_hex(nonsig_rgb)
            else:
                nonsig_c = "#2B2B33"
            return neg_c, pos_c, nonsig_c, "#504D52"
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        neg_c = matplotlib.colors.to_hex(cmap(0.18))
        pos_c = matplotlib.colors.to_hex(cmap(0.84))
        nonsig_rgb = np.array(cmap(0.50)[:3]) * 0.35
        nonsig_c = _rgb_to_hex(nonsig_rgb)
        return neg_c, pos_c, nonsig_c, "#504D52"

    # Exact reference palette (Nature Aging multi-subset volcano matrix)
    return "#577BAC", "#B10B0B", "#090707", "#504D52"


def _fmt_ticks(values, dec=2):
    out = []
    for v in values:
        if abs(v) < 1e-12:
            out.append("0")
        else:
            out.append(f"{v:.{dec}f}")
    return out


def _gen_funnel_side(rng, n_core, n_tail, x_scale, y_max, sign=1.0,
                     power=1.25, spread=0.38, y_floor=THRESHOLD_Y,
                     outlier_pts=None, extra_flat=None):
    """Generate realistic volcano wing (effect size, -log10(p_adj)) without flat clip walls."""
    xs_list, ys_list = [], []
    if n_core > 0:
        u = rng.beta(1.5, 3.0, size=n_core)
        mag = u * x_scale
        y_base = y_floor + (y_max - y_floor) * (u ** power)
        y_noise = rng.beta(1.4, 2.5, size=n_core)
        ys = y_floor + (y_base - y_floor) * (0.14 + 1.08 * y_noise)
        mag = mag * (0.68 + 0.52 * rng.random(n_core) * (1.0 - 0.30 * u))
        keep = ys <= y_max * 1.02
        xs_list.append(sign * mag[keep])
        ys_list.append(np.maximum(ys[keep], y_floor + 0.02))

    if n_tail > 0:
        u = rng.beta(1.8, 2.4, size=n_tail)
        mag = u * x_scale * (0.62 + spread * rng.standard_normal(n_tail) * 0.42)
        mag = np.abs(mag)
        ys = y_floor + (y_max - y_floor) * (rng.beta(1.2, 2.4, size=n_tail)) * (0.28 + 0.80 * u)
        keep = (mag >= 0.002 * x_scale) & (mag <= x_scale * 1.25) & (ys <= y_max * 1.03)
        xs_list.append(sign * mag[keep])
        ys_list.append(np.maximum(ys[keep], y_floor + 0.02))

    if extra_flat is not None:
        nf, fx_min, fx_max, fy_max = extra_flat
        fx = sign * rng.uniform(fx_min, fx_max, size=nf)
        fy = y_floor + rng.exponential(scale=fy_max * 0.28, size=nf)
        keep = fy <= fy_max
        xs_list.append(fx[keep])
        ys_list.append(fy[keep])

    if outlier_pts is not None:
        ox, oy = zip(*outlier_pts)
        xs_list.append(np.array(ox, dtype=float))
        ys_list.append(np.array(oy, dtype=float))

    if not xs_list:
        return np.empty(0), np.empty(0)
    return np.concatenate(xs_list), np.concatenate(ys_list)


def _gen_plume(rng, n, x_center, x_sigma, y_scale, y_max, sign=1.0,
               y_floor=THRESHOLD_Y, taper=0.0):
    """Organic exponential/normal plume with NO hard clip boundaries."""
    ys = y_floor + rng.exponential(scale=y_scale, size=n)
    keep_y = ys < y_max
    ys = ys[keep_y]
    frac = (ys - y_floor) / max(y_max - y_floor, 1e-9)
    sig = x_sigma * np.maximum(1.0 - taper * frac, 0.25)
    xs = rng.normal(loc=x_center, scale=sig, size=len(ys))
    keep_x = xs > 0.002 * max(x_center + x_sigma, 1e-6)
    return sign * xs[keep_x], ys[keep_x]


def _gen_nonsig(rng, n, x_left, x_right, y_max=THRESHOLD_Y, skew=0.0,
                center_notch=False, slope_bias=0.0):
    """Organic non-significant scatter bed (never a clipped rectangle)."""
    x_span = x_right - x_left
    x_mid = 0.5 * (x_left + x_right) + skew
    # Sample x organically from normal and drop outliers naturally instead of clipping
    xs = rng.normal(loc=x_mid, scale=x_span * 0.22, size=int(n * 1.15))
    keep = (xs >= x_left) & (xs <= x_right)
    xs = xs[keep][:n]
    m = len(xs)
    norm_abs = np.abs(xs - x_mid) / max(0.5 * x_span, 1e-9)

    if center_notch:
        # Subtle V-notch around x=0 mimicking real p-value/effect-size relationship
        cap = np.clip(0.32 + 1.95 * (norm_abs ** 0.78), 0.32, y_max - 0.02)
        ys = rng.beta(1.0, 1.85, size=m) * cap
        mask_c = norm_abs < 0.22
        ys[mask_c] *= rng.uniform(0.25, 0.72, size=mask_c.sum())
    elif slope_bias != 0.0:
        norm_x = (xs - x_left) / max(x_span, 1e-9)
        cap = (y_max - 0.03) * np.clip(0.18 + 0.96 * (norm_x ** 1.15), 0.15, 1.0)
        # Drop height gently toward extreme tails
        cap *= np.clip(1.05 - 0.55 * (norm_abs ** 2.4), 0.25, 1.0)
        ys = rng.beta(1.05, 1.75, size=m) * cap
    else:
        # Bell-shaped vertical envelope: dense near y=0, tapering gently toward threshold & edges
        edge_env = np.clip(1.06 - 0.72 * (norm_abs ** 2.0), 0.20, 1.0)
        cap = (y_max - 0.03) * edge_env
        ys = rng.beta(1.0, 2.1, size=m) * cap
    return xs, np.clip(ys, 0.01, y_max - 0.02)


def _build_panel_specs(rng):
    specs = []

    # 1. 模块 A (orig Adipose) — slim tall right crimson plume, flat left tail
    lx, ly = _gen_funnel_side(
        rng, n_core=1400, n_tail=160, x_scale=0.19, y_max=20, sign=-1.0,
        power=1.1, extra_flat=(65, 0.18, 0.58, 7.0),
        outlier_pts=[(-0.74, 4), (-0.54, 42), (-0.34, 45), (-0.29, 28), (-0.26, 36),
                     (-0.22, 46), (-0.19, 32), (-0.17, 29), (-0.15, 24), (-0.12, 31)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=2100, n_tail=360, x_scale=0.22, y_max=165, sign=1.0,
        power=1.55, spread=0.40,
        outlier_pts=[(0.19, 215), (0.21, 248), (0.22, 265), (0.25, 275), (0.27, 226),
                     (0.26, 178), (0.29, 145), (0.28, 122), (0.31, 95), (0.32, 62),
                     (0.30, 38), (0.28, 250), (0.24, 298)]
    )
    cx, cy = _gen_plume(rng, 1050, x_center=0.095, x_sigma=0.042, y_scale=46.0,
                        y_max=235, sign=1.0, taper=0.35)
    sw_x, sw_y = _gen_plume(rng, 420, x_center=0.15, x_sigma=0.055, y_scale=24.0,
                            y_max=135, sign=1.0, taper=0.2)
    rx = np.concatenate([rx, cx, sw_x])
    ry = np.concatenate([ry, cy, sw_y])
    nx, ny = _gen_nonsig(rng, 900, -0.32, 0.30)
    specs.append(dict(
        title="模块 A", box="9 组数据\n1,433 个样本\n13,868 个显著特征",
        xlim=(-0.82, 0.36), xticks=[-0.75, -0.50, -0.25, 0, 0.25], xdec=2,
        ylim=(-14, 318), yticks=[0, 100, 200, 300], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=3.0, s_ns=2.2
    ))

    # 2. 模块 B (orig Brain) — tall tapered crimson volcano (no boxy clip walls)
    lx, ly = _gen_funnel_side(
        rng, n_core=3000, n_tail=360, x_scale=0.15, y_max=92, sign=-1.0,
        power=1.30, spread=0.40,
        outlier_pts=[(-0.14, 152), (-0.12, 165), (-0.11, 140), (-0.10, 125),
                     (-0.09, 118), (-0.16, 110), (-0.19, 78), (-0.21, 56), (-0.23, 35)]
    )
    bl_cx, bl_cy = _gen_plume(rng, 1400, x_center=0.052, x_sigma=0.028, y_scale=22.0,
                              y_max=135, sign=-1.0, taper=0.42)
    lx = np.concatenate([lx, bl_cx])
    ly = np.concatenate([ly, bl_cy])

    rx, ry = _gen_funnel_side(
        rng, n_core=5600, n_tail=1000, x_scale=0.16, y_max=280, sign=1.0,
        power=1.25, spread=0.42,
        outlier_pts=[(0.11, 292), (0.09, 285), (0.14, 268), (0.16, 224), (0.19, 155),
                     (0.21, 92), (0.22, 65), (0.24, 34), (0.20, 22), (0.18, 250)]
    )
    br_px, br_py = _gen_plume(rng, 3200, x_center=0.072, x_sigma=0.036, y_scale=62.0,
                              y_max=298, sign=1.0, taper=0.45)
    rx = np.concatenate([rx, br_px])
    ry = np.concatenate([ry, br_py])
    nx, ny = _gen_nonsig(rng, 1000, -0.21, 0.20)
    specs.append(dict(
        title="模块 B", box="40 组数据\n7,451 个样本\n182,513 个显著特征",
        xlim=(-0.34, 0.26), xticks=[-0.3, -0.2, -0.1, 0, 0.1, 0.2], xdec=1,
        ylim=(-14, 318), yticks=[0, 100, 200, 300], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=2.8, s_ns=2.2
    ))

    # 3. 模块 C (orig Skin) — wide medium dome
    lx, ly = _gen_funnel_side(
        rng, n_core=3600, n_tail=450, x_scale=0.33, y_max=56, sign=-1.0,
        power=0.85, spread=0.35,
        outlier_pts=[(-0.31, 61), (-0.28, 52), (-0.36, 44), (-0.38, 28)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=5500, n_tail=850, x_scale=0.42, y_max=115, sign=1.0,
        power=0.95, spread=0.38,
        outlier_pts=[(0.26, 124), (0.31, 118), (0.37, 122), (0.42, 96),
                     (0.47, 74), (0.52, 52), (0.56, 26), (0.61, 18)]
    )
    nx, ny = _gen_nonsig(rng, 900, -0.26, 0.26)
    specs.append(dict(
        title="模块 C", box="6 组数据\n668 个样本\n69,816 个显著特征",
        xlim=(-0.44, 0.65), xticks=[-0.2, 0, 0.2, 0.4, 0.6], xdec=1,
        ylim=(-14, 318), yticks=[0, 100, 200, 300], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=3.0, s_ns=2.2
    ))

    # 4. 模块 D (orig Lung) — flat wide symmetric base + right diagonal plume
    lx, ly = _gen_funnel_side(
        rng, n_core=4200, n_tail=480, x_scale=0.36, y_max=48, sign=-1.0,
        power=0.80, spread=0.35,
        outlier_pts=[(-0.46, 24), (-0.42, 34), (-0.33, 56), (-0.28, 63), (-0.24, 52)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=4400, n_tail=650, x_scale=0.35, y_max=68, sign=1.0,
        power=1.05, spread=0.36,
        outlier_pts=[(0.27, 86), (0.31, 98), (0.35, 114), (0.38, 128), (0.41, 104),
                     (0.45, 76), (0.48, 45), (0.33, 72), (0.29, 91)]
    )
    # Sparse diagonal upward spray on right
    sp_u = rng.beta(1.5, 2.0, size=180)
    sp_x = 0.14 + 0.28 * sp_u
    sp_y = 20 + 82 * sp_u + rng.normal(0, 12, size=180)
    rx = np.concatenate([rx, sp_x])
    ry = np.concatenate([ry, np.clip(sp_y, THRESHOLD_Y + 0.1, 126)])
    nx, ny = _gen_nonsig(rng, 1000, -0.34, 0.34)
    specs.append(dict(
        title="模块 D", box="8 组数据\n1,129 个样本\n85,285 个显著特征",
        xlim=(-0.56, 0.56), xticks=[-0.50, -0.25, 0, 0.25, 0.50], xdec=2,
        ylim=(-14, 318), yticks=[0, 100, 200, 300], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=3.0, s_ns=2.2
    ))

    # 5. 模块 E (orig Muscle) — LEFT-tall volcano! (organic tapered plume)
    lx, ly = _gen_funnel_side(
        rng, n_core=4200, n_tail=620, x_scale=0.24, y_max=66, sign=-1.0,
        power=0.90, spread=0.40,
        outlier_pts=[(-0.11, 74), (-0.13, 76), (-0.15, 70), (-0.18, 63), (-0.24, 52),
                     (-0.29, 39), (-0.36, 28), (-0.41, 18), (-0.44, 10)]
    )
    bl_px, bl_py = _gen_plume(rng, 1300, x_center=0.075, x_sigma=0.036, y_scale=18.0,
                              y_max=72, sign=-1.0, taper=0.42)
    lx = np.concatenate([lx, bl_px])
    ly = np.concatenate([ly, bl_py])
    rx, ry = _gen_funnel_side(
        rng, n_core=2800, n_tail=340, x_scale=0.22, y_max=44, sign=1.0,
        power=1.05, spread=0.40,
        outlier_pts=[(0.12, 54), (0.14, 49), (0.18, 41), (0.24, 28), (0.29, 17), (0.32, 9)]
    )
    nx, ny = _gen_nonsig(rng, 1100, -0.22, 0.22)
    specs.append(dict(
        title="模块 E", box="23 组数据\n1,568 个样本\n73,800 个显著特征",
        xlim=(-0.48, 0.37), xticks=[-0.4, -0.2, 0, 0.2], xdec=1,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=2.8, s_ns=2.2
    ))

    # 6. 模块 F (orig Liver) — massive right-skewed volcano (organic taper)
    lx, ly = _gen_funnel_side(
        rng, n_core=3800, n_tail=560, x_scale=0.56, y_max=34, sign=-1.0,
        power=0.80, spread=0.38,
        outlier_pts=[(-0.68, 12), (-0.61, 18), (-0.42, 37), (-0.31, 41), (-0.25, 39)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=6000, n_tail=900, x_scale=0.58, y_max=66, sign=1.0,
        power=0.92, spread=0.38,
        outlier_pts=[(0.21, 74), (0.26, 71), (0.34, 65), (0.43, 56), (0.51, 45),
                     (0.57, 31), (0.63, 21), (0.66, 13)]
    )
    lv_px, lv_py = _gen_plume(rng, 1900, x_center=0.17, x_sigma=0.075, y_scale=17.0,
                              y_max=70, sign=1.0, taper=0.38)
    rx = np.concatenate([rx, lv_px])
    ry = np.concatenate([ry, lv_py])
    nx, ny = _gen_nonsig(rng, 1000, -0.35, 0.35)
    specs.append(dict(
        title="模块 F", box="10 组数据\n549 个样本\n98,268 个显著特征",
        xlim=(-0.76, 0.72), xticks=[-0.4, 0, 0.4], xdec=1,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=2.8, s_ns=2.2
    ))

    # 7. 模块 G (orig Colon) — huge dense tilted right volcano
    lx, ly = _gen_funnel_side(
        rng, n_core=2800, n_tail=280, x_scale=0.34, y_max=24, sign=-1.0,
        power=0.88, spread=0.32,
        outlier_pts=[(-0.37, 22), (-0.33, 26), (-0.28, 25)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=7000, n_tail=1100, x_scale=0.64, y_max=58, sign=1.0,
        power=0.95, spread=0.32,
        outlier_pts=[(0.39, 64), (0.44, 62), (0.50, 56), (0.56, 48), (0.61, 38), (0.67, 22)]
    )
    co_px = rng.normal(0.32, 0.13, size=1500)
    co_px = np.clip(co_px, 0.005, 0.62)
    co_py = THRESHOLD_Y + rng.beta(1.2, 1.8, size=1500) * 48
    rx = np.concatenate([rx, co_px])
    ry = np.concatenate([ry, co_py])
    nx, ny = _gen_nonsig(rng, 950, -0.30, 0.30)
    specs.append(dict(
        title="模块 G", box="6 组数据\n1,058 个样本\n41,815 个显著特征",
        xlim=(-0.60, 0.74), xticks=[-0.50, -0.25, 0, 0.25, 0.50], xdec=2,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=3.0, s_ns=2.2
    ))

    # 8. 模块 H (orig Cervix) — medium sparse volcano
    lx, ly = _gen_funnel_side(
        rng, n_core=1800, n_tail=240, x_scale=0.29, y_max=22, sign=-1.0,
        power=1.0, spread=0.35,
        outlier_pts=[(-0.43, 30), (-0.31, 21), (-0.25, 24)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=2400, n_tail=420, x_scale=0.31, y_max=40, sign=1.0,
        power=1.15, spread=0.36,
        outlier_pts=[(0.19, 43), (0.24, 41), (0.27, 36), (0.31, 28), (0.33, 19)]
    )
    nx, ny = _gen_nonsig(rng, 1000, -0.30, 0.30)
    specs.append(dict(
        title="模块 H", box="5 组数据\n758 个样本\n19,299 个显著特征",
        xlim=(-0.48, 0.42), xticks=[-0.4, -0.2, 0, 0.2, 0.4], xdec=1,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=3.4, s_ns=2.4
    ))

    # 9. 模块 I (orig Buccal) — sparse small volcano with tall right outlier
    lx, ly = _gen_funnel_side(
        rng, n_core=420, n_tail=70, x_scale=0.25, y_max=15, sign=-1.0,
        power=1.05, spread=0.32,
        outlier_pts=[(-0.44, 19), (-0.31, 14), (-0.21, 17)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=650, n_tail=110, x_scale=0.22, y_max=26, sign=1.0,
        power=1.25, spread=0.35,
        outlier_pts=[(0.26, 44), (0.24, 38), (0.21, 31), (0.19, 25), (0.28, 22)]
    )
    nx, ny = _gen_nonsig(rng, 1100, -0.30, 0.42)
    specs.append(dict(
        title="模块 I", box="5 组数据\n636 个样本\n1,807 个显著特征",
        xlim=(-0.48, 0.80), xticks=[-0.25, 0, 0.25, 0.50, 0.75], xdec=2,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=4.2, s_ns=2.6
    ))

    # 10. 模块 J (orig Breast) — sparse low-left, moderate right
    lx, ly = _gen_funnel_side(
        rng, n_core=360, n_tail=40, x_scale=0.24, y_max=8.5, sign=-1.0,
        power=1.05, spread=0.30,
        outlier_pts=[(-0.22, 10), (-0.19, 7.5)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=780, n_tail=140, x_scale=0.25, y_max=28, sign=1.0,
        power=1.18, spread=0.35,
        outlier_pts=[(0.19, 36), (0.25, 34), (0.22, 29), (0.28, 23), (0.30, 14)]
    )
    nx, ny = _gen_nonsig(rng, 1100, -0.26, 0.26)
    specs.append(dict(
        title="模块 J", box="4 组数据\n277 个样本\n1,645 个显著特征",
        xlim=(-0.30, 0.34), xticks=[-0.2, 0, 0.2], xdec=1,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=4.2, s_ns=2.6
    ))

    # 11. 模块 K (orig Kidney) — compact center + dramatic wide outliers
    lx, ly = _gen_funnel_side(
        rng, n_core=260, n_tail=35, x_scale=0.45, y_max=10, sign=-1.0,
        power=1.1, spread=0.30,
        outlier_pts=[(-1.55, 8.5), (-1.15, 6.2), (-0.82, 4.5), (-0.64, 11.0),
                     (-0.48, 8.8), (-0.52, 4.8)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=360, n_tail=65, x_scale=0.58, y_max=14, sign=1.0,
        power=1.2, spread=0.35,
        outlier_pts=[(0.94, 31.5), (1.01, 26.5), (1.12, 19.5), (0.86, 17.5),
                     (0.75, 13.5), (0.68, 10.5), (0.42, 21.0), (0.51, 15.0)]
    )
    nx, ny = _gen_nonsig(rng, 700, -0.45, 0.55)
    specs.append(dict(
        title="模块 K", box="3 组数据\n142 个样本\n827 个显著特征",
        xlim=(-1.72, 1.22), xticks=[-1.5, -1.0, -0.5, 0, 0.5, 1.0], xdec=1,
        ylim=(-4, 84), yticks=[0, 20, 40, 60, 80], ydec=0,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=4.5, s_ns=2.8
    ))

    # 12. 模块 L (orig Pancreas) — y max 10, big black base, red cap, tiny blue scatter
    lx, ly = _gen_funnel_side(
        rng, n_core=0, n_tail=0, x_scale=0.25, y_max=4.0, sign=-1.0,
        outlier_pts=[(-0.34, 2.55), (-0.28, 2.75), (-0.24, 2.48), (-0.22, 2.65),
                     (-0.19, 2.52), (-0.17, 2.88), (-0.16, 2.40), (-0.14, 2.70),
                     (-0.12, 2.44), (-0.11, 2.95), (-0.09, 2.56), (-0.08, 2.42),
                     (-0.07, 2.81), (-0.06, 2.50), (-0.05, 2.38), (-0.04, 2.62),
                     (-0.02, 2.92), (-0.01, 2.48), (-0.15, 3.12), (-0.08, 3.18),
                     (-0.21, 2.36), (-0.13, 2.39), (-0.03, 2.41)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=360, n_tail=90, x_scale=0.31, y_max=5.9, sign=1.0,
        power=1.05, spread=0.38,
        outlier_pts=[(0.19, 6.2), (0.24, 5.8), (0.31, 6.1), (0.28, 5.1), (0.16, 5.5)]
    )
    nx, ny = _gen_nonsig(rng, 1750, -0.34, 0.34, y_max=THRESHOLD_Y)
    specs.append(dict(
        title="模块 L", box="2 组数据\n73 个样本\n534 个显著特征",
        xlim=(-0.44, 0.36), xticks=[-0.4, -0.2, 0, 0.2], xdec=1,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=5.0, s_ns=3.8
    ))

    # 13. 模块 M (orig Heart) — y max 10, black base, vertical sparse red spray
    lx, ly = _gen_funnel_side(
        rng, n_core=0, n_tail=0, x_scale=0.1, y_max=3.2, sign=-1.0,
        outlier_pts=[(-0.08, 2.45), (-0.06, 2.65), (-0.04, 2.95), (-0.02, 2.40),
                     (-0.01, 2.75), (-0.03, 2.55), (-0.07, 2.38)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=95, n_tail=22, x_scale=0.13, y_max=6.8, sign=1.0,
        power=0.95, spread=0.40,
        outlier_pts=[(0.09, 7.95), (0.11, 6.95), (0.13, 6.2), (0.07, 6.5), (0.05, 5.8)]
    )
    nx, ny = _gen_nonsig(rng, 1450, -0.25, 0.22, y_max=THRESHOLD_Y)
    specs.append(dict(
        title="模块 M", box="4 组数据\n149 个样本\n127 个显著特征",
        xlim=(-0.27, 0.29), xticks=[-0.2, 0, 0.2], xdec=1,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=5.8, s_ns=3.8
    ))

    # 14. 模块 N (orig Retina) — tiny effect scale (±0.002) with subtle V-notch
    lx, ly = _gen_funnel_side(
        rng, n_core=0, n_tail=0, x_scale=0.0015, y_max=4.2, sign=-1.0,
        outlier_pts=[(-0.00155, 2.42), (-0.00142, 3.85), (-0.00125, 3.12),
                     (-0.00110, 2.65), (-0.00095, 3.45), (-0.00080, 2.95),
                     (-0.00065, 2.52), (-0.00050, 3.22), (-0.00038, 2.82),
                     (-0.00028, 2.45), (-0.00072, 2.38), (-0.00088, 2.60)]
    )
    rx, ry = _gen_funnel_side(
        rng, n_core=36, n_tail=10, x_scale=0.0018, y_max=3.8, sign=1.0,
        power=1.0, spread=0.35,
        outlier_pts=[(0.00145, 4.72), (0.00118, 3.78), (0.00162, 3.15), (0.00098, 3.42)]
    )
    nx, ny = _gen_nonsig(rng, 1600, -0.0019, 0.0018, y_max=THRESHOLD_Y, center_notch=True)
    specs.append(dict(
        title="模块 N", box="11 组数据\n1,654 个样本\n15,896 个显著特征",
        xlim=(-0.0022, 0.0033), xticks=[-0.002, 0, 0.002], xdec=3,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=5.8, s_ns=3.8
    ))

    # 15. 模块 O (orig Rectum) — asymmetric right-sloped black base, 7 red dots
    lx, ly = np.empty(0), np.empty(0)
    rx = np.array([0.0019, 0.0023, 0.0026, 0.0029, 0.0032, 0.0024, 0.0028])
    ry = np.array([2.42, 2.58, 3.38, 2.72, 2.48, 2.36, 2.86])
    nx, ny = _gen_nonsig(rng, 1200, -0.0046, 0.0049, y_max=THRESHOLD_Y, skew=0.0014, slope_bias=0.85)
    specs.append(dict(
        title="模块 O", box="1 组数据\n81 个样本\n7 个显著特征",
        xlim=(-0.0124, 0.0068), xticks=[-0.010, -0.005, 0, 0.005], xdec=3,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
        lx=lx, ly=ly, rx=rx, ry=ry, nx=nx, ny=ny, s_sig=8.0, s_ns=3.8
    ))

    # 16. 模块 P (orig Stomach) — empty panel with centered callout box
    specs.append(dict(
        title="模块 P", empty_box="仅 20 个样本\n无显著特征\n($p_{\\mathrm{adj}} < 0.005$)",
        xlim=(-0.52, 0.52), xticks=[-0.50, -0.25, 0, 0.25, 0.50], xdec=2,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
    ))

    # 17. 模块 Q (orig Prostate) — empty panel with centered callout box
    specs.append(dict(
        title="模块 Q", empty_box="178 个样本\n无显著特征\n($p_{\\mathrm{adj}} < 0.005$)",
        xlim=(-0.52, 0.52), xticks=[-0.50, -0.25, 0, 0.25, 0.50], xdec=2,
        ylim=(-0.5, 10.4), yticks=[0, 2.5, 5.0, 7.5, 10.0], ydec=1,
    ))

    return specs


def main():
    rng = np.random.default_rng(20260401)
    neg_color, pos_color, nonsig_color, thr_color = _resolve_colors()
    specs = _build_panel_specs(rng)

    fig, axes = plt.subplots(4, 5, figsize=(13.63, 10.0), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.058, right=0.986, top=0.958, bottom=0.058,
                        wspace=0.41, hspace=0.50)

    axes_flat = axes.ravel()

    for idx, ax in enumerate(axes_flat):
        if idx >= len(specs):
            ax.axis("off")
            continue

        sp = specs[idx]
        ax.set_facecolor("#FFFFFF")

        if "empty_box" in sp:
            ax.text(
                0.5, 0.54, sp["empty_box"],
                transform=ax.transAxes,
                ha="center", va="center",
                fontsize=8.3, linespacing=1.35, color="#111111",
                bbox=dict(boxstyle="round,pad=0.55,rounding_size=0.22",
                          facecolor="#FFFFFF", edgecolor="#2E2E2E", linewidth=0.75)
            )
        else:
            # Horizontal significance threshold line behind points
            ax.axhline(THRESHOLD_Y, color=thr_color, linestyle=(0, (4, 3)),
                       linewidth=0.75, zorder=2)

            # Plot non-significant points first (black), then blue & red wings
            if len(sp["nx"]) > 0:
                ax.scatter(sp["nx"], sp["ny"], s=sp["s_ns"], color=nonsig_color,
                           alpha=0.88, edgecolors="none", linewidths=0, zorder=3)
            if len(sp["lx"]) > 0:
                ax.scatter(sp["lx"], sp["ly"], s=sp["s_sig"], color=neg_color,
                           alpha=0.86, edgecolors="none", linewidths=0, zorder=4)
            if len(sp["rx"]) > 0:
                ax.scatter(sp["rx"], sp["ry"], s=sp["s_sig"], color=pos_color,
                           alpha=0.86, edgecolors="none", linewidths=0, zorder=5)

            # Top-left summary stats box
            ax.text(
                0.045, 0.945, sp["box"],
                transform=ax.transAxes,
                ha="left", va="top",
                fontsize=6.9, linespacing=1.32, color="#111111",
                bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.20",
                          facecolor="#FFFFFF", edgecolor="#2E2E2E", linewidth=0.70),
                zorder=6
            )

        ax.set_xlim(*sp["xlim"])
        ax.set_ylim(*sp["ylim"])

        ax.set_xticks(sp["xticks"])
        ax.set_xticklabels(_fmt_ticks(sp["xticks"], sp["xdec"]), fontsize=7.6, color="#111111")
        ax.set_yticks(sp["yticks"])
        ax.set_yticklabels(_fmt_ticks(sp["yticks"], sp["ydec"]), fontsize=7.6, color="#111111")

        ax.tick_params(axis="both", which="major", direction="out",
                       length=2.8, width=0.7, color="#1F1F1F", pad=2.5)

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#1F1F1F")
            spine.set_linewidth(0.75)

        ax.set_title(sp["title"], fontsize=9.6, color="#111111", pad=5.0)
        ax.set_xlabel("效应量 ($\\log_2$ 倍数变化)", fontsize=8.0, color="#111111", labelpad=3.0)
        ax.set_ylabel("$-\\log_{10}(p_{\\mathrm{adj}})$", fontsize=8.0, color="#111111", labelpad=2.0)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
