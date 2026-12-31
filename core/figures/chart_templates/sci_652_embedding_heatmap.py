# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb):
    r, g, b = np.clip(np.round(rgb * 255.0), 0, 255).astype(int)
    return f"#{r:02X}{g:02X}{b:02X}"


def _build_palettes():
    """Return colors for dataset (3 cols), stage (5 steps), and type (3 classes)."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        ds_mo = [_rgb_to_hex(np.array(cmap(v)[:3])) for v in np.linspace(0.12, 0.88, 4)]
        ds_hu = [_rgb_to_hex(np.array(cmap(v)[:3])) for v in np.linspace(0.15, 0.85, 3)]
        ds_org = [_rgb_to_hex(np.array(cmap(v)[:3])) for v in np.linspace(0.06, 0.94, 10)]
        stages = [_rgb_to_hex(np.array(cmap(v)[:3])) for v in np.linspace(0.10, 0.90, 5)]
        types = [_rgb_to_hex(np.array(cmap(v)[:3])) for v in [0.18, 0.52, 0.86]]
        return (ds_mo, ds_hu, ds_org), stages, types

    if recolor_pal or custom_cols:
        base = get_palette("auto")
        if len(base) < 3:
            base = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD", "#17BECF"]
        def _pick(k, offset=0):
            return [base[(i + offset) % len(base)] for i in range(k)]
        def _interp(k):
            rgbs = [_hex_to_rgb(c) for c in base[:max(3, min(len(base), 6))]]
            xs = np.linspace(0.0, 1.0, len(rgbs))
            out = []
            for t in np.linspace(0.0, 1.0, k):
                c = np.array([np.interp(t, xs, [r[ch] for r in rgbs]) for ch in range(3)])
                out.append(_rgb_to_hex(c))
            return out
        ds_mo = _pick(4, 0)
        ds_hu = _pick(3, 1)
        ds_org = _interp(10)
        stages = _interp(5)
        types = _pick(3, 2)
        return (ds_mo, ds_hu, ds_org), stages, types

    # Exact reference palette (Nature UMAP matrix)
    ds_mo = ["#EE6F68", "#7CAE00", "#11C1C6", "#9D80DC"]
    ds_hu = ["#EE6C65", "#2DB84A", "#5D9CFF"]
    ds_org = [
        "#F2726A", "#DA8B20", "#B5A108",  # C1, C2, C3
        "#7CAE00", "#14BB68", "#12BDC5",  # D1, D2, D3
        "#25A5F7", "#8B8BFF", "#BA75F0",  # D4, D5, D6
        "#F058BD",                        # D7
    ]
    stages = ["#D56A72", "#EEBE92", "#C7A034", "#98A03C", "#666EB5"]
    types = ["#EBC85B", "#66BFB7", "#7B4CC2"]  # 基态, 过渡, 终态
    return (ds_mo, ds_hu, ds_org), stages, types


def _sample_ribbon(rng, ctrl_pts, n_pts, width_start, width_end, jitter_scale=1.0,
                   curve_bias=0.0, t_range=(0.0, 1.0)):
    """Sample dense points along a smooth quadratic/cubic Bezier-like spline ribbon."""
    ctrl = np.asarray(ctrl_pts, dtype=float)
    ts_fine = np.linspace(0.0, 1.0, 200)
    # Catmull-Rom / piecewise smooth interpolation via numpy polynomial fit or cosine interp
    idx = np.linspace(0.0, 1.0, len(ctrl))
    cx = np.interp(ts_fine, idx, ctrl[:, 0])
    cy = np.interp(ts_fine, idx, ctrl[:, 1])
    # Smooth centerline with Gaussian kernel
    k = 15
    ker = np.exp(-0.5 * ((np.arange(k) - k // 2) / 3.5) ** 2)
    ker /= ker.sum()
    cx = np.convolve(np.pad(cx, k // 2, mode="edge"), ker, mode="valid")
    cy = np.convolve(np.pad(cy, k // 2, mode="edge"), ker, mode="valid")

    t = rng.uniform(t_range[0], t_range[1], size=n_pts)
    if curve_bias != 0.0:
        t = np.clip(t ** (1.0 + curve_bias), 0.0, 1.0)
    px = np.interp(t, ts_fine, cx)
    py = np.interp(t, ts_fine, cy)

    # Tangent -> normal
    dx = np.gradient(cx)
    dy = np.gradient(cy)
    ln = np.hypot(dx, dy) + 1e-8
    nx = np.interp(t, ts_fine, -dy / ln)
    ny = np.interp(t, ts_fine, dx / ln)

    w = width_start + (width_end - width_start) * t
    # Slightly truncated-bell cross section for crisp organic UMAP edges
    off = rng.normal(0.0, 0.56, size=n_pts)
    off = np.clip(off, -1.65, 1.65)
    # Add gentle density edge fluff
    edge_fuzz = rng.normal(0.0, 0.008 * jitter_scale, size=(n_pts, 2))
    x = px + nx * off * w + edge_fuzz[:, 0]
    y = py + ny * off * w + edge_fuzz[:, 1]
    return x, y, t, off


def _sample_lobe(rng, cx, cy, rx, ry, angle_deg, n_pts, edge_sharp=0.62):
    ang = np.deg2rad(angle_deg)
    u = rng.normal(0.0, edge_sharp, size=n_pts)
    v = rng.normal(0.0, edge_sharp, size=n_pts)
    r = np.hypot(u, v)
    mask = r > 1.75
    while np.any(mask):
        u[mask] = rng.normal(0.0, edge_sharp, size=mask.sum())
        v[mask] = rng.normal(0.0, edge_sharp, size=mask.sum())
        r = np.hypot(u, v)
        mask = r > 1.75
    lx = u * rx
    ly = v * ry
    x = cx + lx * np.cos(ang) - ly * np.sin(ang)
    y = cy + lx * np.sin(ang) + ly * np.cos(ang)
    return x, y


def _generate_col_mo(rng):
    """Column 0: Inverted U / arch manifold matching Mo."""
    xs, ys, stages, types, datasets = [], [], [], [], []

    # 1. Lower-left lobe (RG / 基态): stages 0 & 1 dominant
    x, y = _sample_lobe(rng, 0.255, 0.265, 0.125, 0.175, -8, 4200, edge_sharp=0.62)
    s_prob = np.clip((x - 0.12) / 0.28 * 1.15 + (y - 0.10) / 0.36 * 0.65, 0.0, 1.0)
    st = np.where(s_prob + rng.normal(0, 0.22, len(x)) < 0.45, 0,
         np.where(s_prob + rng.normal(0, 0.22, len(x)) < 0.78, 1, 2))
    # Small fraction of early green/orange speckles in left edge
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.30, 0.24, 0.28, 0.18])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # Secondary lower-left inner rim of RG (more stage 1, 2)
    x, y, t, off = _sample_ribbon(
        rng, [(0.16, 0.20), (0.28, 0.32), (0.36, 0.43), (0.35, 0.50)], 2200, 0.055, 0.050
    )
    st = np.where(t + 0.18 * off + rng.normal(0, 0.22, len(x)) < 0.35, 0,
         np.where(t + 0.18 * off + rng.normal(0, 0.22, len(x)) < 0.70, 1,
         np.where(t < 0.88, 2, 3)))
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.24, 0.24, 0.32, 0.20])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # Left flank curl wing (near x=0.14, y=0.40..0.52)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.14, 0.36), (0.14, 0.45), (0.22, 0.53), (0.30, 0.59)], 1200, 0.042, 0.055
    )
    st = np.where(t + rng.normal(0, 0.25, len(x)) < 0.38, 1, np.where(t < 0.75, 2, 3))
    tp = np.where(y < 0.44, 0, 1)
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.20, 0.22, 0.38, 0.20])
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # 2. Ascending bridge (IP / 过渡): curves up to narrow arch apex
    x, y, t, off = _sample_ribbon(
        rng, [(0.26, 0.47), (0.27, 0.62), (0.30, 0.79), (0.36, 0.86), (0.44, 0.79)],
        3800, 0.072, 0.068
    )
    st = np.where(t + 0.15 * off + rng.normal(0, 0.22, len(x)) < 0.28, 1,
         np.where(t + rng.normal(0, 0.25, len(x)) < 0.60, 2,
         np.where(t + rng.normal(0, 0.25, len(x)) < 0.82, 3, 4)))
    tp = np.where((x > 0.39) & (y < 0.80) | (x > 0.42), 2, 1)
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.19, 0.21, 0.36, 0.24])
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # Delicate upper peak wisp
    x, y = _sample_lobe(rng, 0.32, 0.89, 0.052, 0.045, -20, 650, edge_sharp=0.65)
    st = rng.choice([0, 1, 2, 3, 4], size=len(x), p=[0.22, 0.18, 0.22, 0.20, 0.18])
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.25, 0.22, 0.33, 0.20])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.ones(len(x), dtype=int)); datasets.append(ds)

    # 3. Main right descending arm (N / 终态): broad, curved hollow arch
    x, y, t, off = _sample_ribbon(
        rng, [(0.42, 0.78), (0.55, 0.74), (0.67, 0.60), (0.74, 0.40), (0.76, 0.20), (0.73, 0.11)],
        10500, 0.075, 0.110
    )
    # In the reference, inner (left) side of right arm is rich indigo (stage 4),
    # outer (right) side is olive/gold (stages 2-3), and tip tapers softly.
    score = 0.75 * (-off) + 0.50 * t + rng.normal(0, 0.38, len(x))
    st = np.where(score > 0.42, 4,
         np.where(score > -0.02, 3,
         np.where(score > -0.46, 2, 1)))
    # Dataset subtle spatial variation along right arm
    ds_p = np.where(off > 0.25, 2, 0)
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.18, 0.21, 0.38, 0.23])
    # Slightly enrich teal on outer right flank
    outer_swap = (off > 0.35) & (rng.random(len(x)) < 0.28)
    ds = np.where(outer_swap, 2, ds)
    inner_swap = (off < -0.35) & (rng.random(len(x)) < 0.22)
    ds = np.where(inner_swap, 3, ds)
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Extra lower-right bulb thickness
    x, y = _sample_lobe(rng, 0.745, 0.20, 0.102, 0.100, -20, 2600, edge_sharp=0.60)
    jx = x + rng.normal(0, 0.035, len(x))
    st = np.where(jx - 0.74 < -0.02, 4,
         np.where(jx - 0.74 < 0.04, 3, 2))
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.17, 0.18, 0.39, 0.26])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Small upper-right inner branch curve
    x, y, t, _ = _sample_ribbon(
        rng, [(0.45, 0.71), (0.56, 0.56), (0.61, 0.36), (0.63, 0.20)], 2200, 0.042, 0.048
    )
    st = np.where(t + rng.normal(0, 0.25, len(x)) < 0.25, 2,
         np.where(t + rng.normal(0, 0.25, len(x)) < 0.52, 3, 4))
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.14, 0.20, 0.36, 0.30])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Fine outer right edge wisps (coral/peach/cyan specks)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.74, 0.56), (0.83, 0.42), (0.87, 0.24), (0.84, 0.12)], 1200, 0.032, 0.038
    )
    st = rng.choice([1, 2, 3, 4], size=len(x), p=[0.18, 0.38, 0.32, 0.12])
    ds = rng.choice([0, 1, 2, 3], size=len(x), p=[0.28, 0.18, 0.36, 0.18])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    x = np.concatenate(xs); y = np.concatenate(ys)
    st = np.concatenate(stages); tp = np.concatenate(types); ds = np.concatenate(datasets)
    # Keep strictly inside [0.05, 0.95]
    ok = (x > 0.04) & (x < 0.96) & (y > 0.04) & (y < 0.96)
    return x[ok], y[ok], ds[ok], st[ok], tp[ok]


def _generate_col_hu(rng):
    """Column 1: Swirling brain/comma manifold matching Hu."""
    xs, ys, stages, types, datasets = [], [], [], [], []

    # 1. Left lobe upper (IP / 过渡 & early RG)
    x, y, t, off = _sample_ribbon(
        rng, [(0.19, 0.73), (0.23, 0.62), (0.27, 0.49), (0.30, 0.39)], 2900, 0.072, 0.056
    )
    # Top edge of left lobe has rose red (stage 0) & olive/green dataset contrast
    st = np.where((y + rng.normal(0, 0.03, len(x)) > 0.56) & (x < 0.25) & (rng.random(len(x)) < 0.68), 0,
         np.where((y + rng.normal(0, 0.03, len(x)) < 0.44) & (rng.random(len(x)) < 0.42), 1, 3))
    tp = np.where(y + rng.normal(0, 0.025, len(x)) > 0.58, 1, 0)
    ds = np.where((x < 0.22) & (y > 0.50) & (rng.random(len(x)) < 0.65), 0,
         rng.choice([0, 1, 2], size=len(x), p=[0.42, 0.34, 0.24]))
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # Lower-left RG rounded body with pale peach bottom ribbon
    x, y = _sample_lobe(rng, 0.21, 0.41, 0.092, 0.108, 12, 3200, edge_sharp=0.62)
    yj = y + rng.normal(0, 0.025, len(x))
    st = np.where(yj < 0.35, np.where(rng.random(len(x)) < 0.72, 1, 2),
         np.where(rng.random(len(x)) < 0.55, 3, np.where(rng.random(len(x)) < 0.5, 2, 0)))
    ds = rng.choice([0, 1, 2], size=len(x), p=[0.32, 0.42, 0.26])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # Far-left small outer fringe
    x, y, t, _ = _sample_ribbon(
        rng, [(0.11, 0.54), (0.12, 0.43), (0.18, 0.33), (0.30, 0.32)], 1150, 0.028, 0.034
    )
    st = np.where(t < 0.35, 3, np.where(t < 0.72, 2, 1))
    ds = np.where(rng.random(len(x)) < 0.55, 0, rng.choice([1, 2], size=len(x)))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # 2. Upper-left crown bridge (IP / 过渡)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.26, 0.74), (0.38, 0.85), (0.50, 0.87), (0.60, 0.83)], 2600, 0.056, 0.062
    )
    st = np.where(t < 0.35, 2, np.where(t < 0.65, 3, 2))
    tp = np.where(x + rng.normal(0, 0.02, len(x)) < 0.48, 1, 2)
    ds = np.where(t < 0.45, rng.choice([0, 1, 2], size=len(x), p=[0.28, 0.26, 0.46]),
                  rng.choice([0, 1, 2], size=len(x), p=[0.42, 0.22, 0.36]))
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # 3. Main swirling upper-right arch (N / 终态) - mustard gold band over indigo core
    x, y, t, off = _sample_ribbon(
        rng, [(0.44, 0.82), (0.62, 0.84), (0.76, 0.75), (0.83, 0.56), (0.78, 0.38)],
        5500, 0.072, 0.084
    )
    st = np.where(off + rng.normal(0, 0.12, len(x)) > 0.15, 2,
         np.where(off > -0.35, np.where(rng.random(len(x)) < 0.65, 2, 3), 4))
    ds = np.where((t > 0.25) & (t < 0.72) & (off < 0.05),
                  rng.choice([0, 2], size=len(x), p=[0.52, 0.48]),
                  rng.choice([0, 1, 2], size=len(x), p=[0.28, 0.24, 0.48]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 4. Central diagonal indigo ribbon (stage 4, N / 终态)
    x, y, t, off = _sample_ribbon(
        rng, [(0.42, 0.67), (0.55, 0.62), (0.68, 0.56), (0.77, 0.48)], 4200, 0.070, 0.066
    )
    st = np.where(rng.random(len(x)) < 0.74, 4, np.where(rng.random(len(x)) < 0.6, 3, 2))
    ds = np.where(off < -0.15,
                  rng.choice([0, 1, 2], size=len(x), p=[0.46, 0.16, 0.38]),
                  rng.choice([0, 1, 2], size=len(x), p=[0.24, 0.18, 0.58]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 5. Vibrant rose-red comma ribbon curving up through lower-center (stage 0!)
    x, y, t, off = _sample_ribbon(
        rng, [(0.47, 0.19), (0.55, 0.31), (0.60, 0.43), (0.56, 0.52)], 3200, 0.058, 0.054
    )
    st = np.where(rng.random(len(x)) < 0.80, 0, np.where(rng.random(len(x)) < 0.5, 1, 3))
    ds = np.where(rng.random(len(x)) < 0.68, 0, rng.choice([1, 2], size=len(x), p=[0.45, 0.55]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 6. Lower-right crescent wrapping in soft peach (stage 1!)
    x, y, t, off = _sample_ribbon(
        rng, [(0.62, 0.14), (0.74, 0.21), (0.83, 0.31), (0.87, 0.40)], 2800, 0.048, 0.040
    )
    st = np.where(rng.random(len(x)) < 0.78, 1, np.where(rng.random(len(x)) < 0.6, 2, 0))
    ds = np.where(rng.random(len(x)) < 0.46, 0, rng.choice([1, 2], size=len(x), p=[0.52, 0.48]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 7. Middle olive/green pocket separating rose comma and right edge
    x, y, t, _ = _sample_ribbon(
        rng, [(0.62, 0.49), (0.69, 0.41), (0.76, 0.33), (0.82, 0.29)], 2600, 0.055, 0.058
    )
    st = np.where(rng.random(len(x)) < 0.68, 3, np.where(rng.random(len(x)) < 0.55, 2, 1))
    ds = np.where(rng.random(len(x)) < 0.48, 2, rng.choice([0, 1], size=len(x), p=[0.42, 0.58]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 8. Bottom hook tail curling left (stage 4 + 3, N / 终态)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.68, 0.16), (0.60, 0.10), (0.50, 0.09), (0.43, 0.14)], 1800, 0.042, 0.032
    )
    st = np.where(t < 0.52, 4, np.where(rng.random(len(x)) < 0.65, 3, 2))
    ds = np.where(rng.random(len(x)) < 0.52, 0, rng.choice([1, 2], size=len(x), p=[0.55, 0.45]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # 9. Inner cleft bridge between left lobe and main body (olive + red specs)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.34, 0.46), (0.39, 0.56), (0.45, 0.62), (0.50, 0.44)], 1900, 0.042, 0.048
    )
    st = rng.choice([0, 2, 3, 4], size=len(x), p=[0.24, 0.24, 0.36, 0.16])
    tp = np.where(x < 0.40, np.where(y > 0.56, 1, 0), 2)
    ds = rng.choice([0, 1, 2], size=len(x), p=[0.40, 0.34, 0.26])
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    x = np.concatenate(xs); y = np.concatenate(ys)
    st = np.concatenate(stages); tp = np.concatenate(types); ds = np.concatenate(datasets)
    ok = (x > 0.04) & (x < 0.96) & (y > 0.04) & (y < 0.96)
    return x[ok], y[ok], ds[ok], st[ok], tp[ok]


def _generate_col_org(rng):
    """Column 2: Horizontal cloud + detached lower crescent island matching Org_H."""
    xs, ys, stages, types, datasets = [], [], [], [], []

    # 1. Detached bottom crescent island (RG / 基态, Stage 1-2 rose red, Dataset mostly D7 magenta)
    x, y, t, off = _sample_ribbon(
        rng, [(0.59, 0.065), (0.66, 0.085), (0.70, 0.16), (0.675, 0.245), (0.62, 0.28)],
        1950, 0.032, 0.025
    )
    st = np.where(t < 0.65, np.where(rng.random(len(x)) < 0.85, 0, 1),
         np.where(rng.random(len(x)) < 0.55, 0, 2))
    ds = np.where(rng.random(len(x)) < 0.68, 9,
         np.where(rng.random(len(x)) < 0.55, 8, rng.choice([0, 1, 2], size=len(x))))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # 2. Far-left magenta horn (RG / 基态, Dataset D7)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.11, 0.60), (0.145, 0.68), (0.19, 0.72), (0.24, 0.67)], 1200, 0.032, 0.038
    )
    st = np.where(rng.random(len(x)) < 0.68, 1, rng.choice([0, 2, 4], size=len(x), p=[0.4, 0.35, 0.25]))
    ds = np.where(rng.random(len(x)) < 0.72, 9, rng.choice([7, 8, 0], size=len(x)))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # 3. Lower-left wing (RG / 基态, Dataset purple D5/D6 at bottom, soft peach D2/D3 above)
    x, y, t, off = _sample_ribbon(
        rng, [(0.13, 0.42), (0.26, 0.44), (0.40, 0.48), (0.50, 0.52)], 3900, 0.072, 0.078
    )
    st = np.where((x < 0.31) & (y > 0.48), 1,
         np.where((x < 0.38) & (rng.random(len(x)) < 0.58), 4,
         np.where(rng.random(len(x)) < 0.52, 2, 3)))
    ds = np.where(y < 0.43,
                  rng.choice([6, 7, 8], size=len(x), p=[0.18, 0.58, 0.24]),
                  rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8], size=len(x),
                             p=[0.10, 0.14, 0.10, 0.08, 0.08, 0.08, 0.12, 0.18, 0.12]))
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # Subtle bottom-left olive/brown tail lobe
    x, y = _sample_lobe(rng, 0.24, 0.36, 0.068, 0.042, 8, 950, edge_sharp=0.60)
    st = np.where(rng.random(len(x)) < 0.58, 4, 2)
    ds = rng.choice([7, 8, 2, 1], size=len(x), p=[0.42, 0.28, 0.18, 0.12])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # 4. Small upper-left olive spur (around x=0.29, y=0.72)
    x, y = _sample_lobe(rng, 0.285, 0.72, 0.036, 0.045, -18, 520, edge_sharp=0.62)
    st = rng.choice([0, 1, 2, 3], size=len(x), p=[0.18, 0.32, 0.32, 0.18])
    ds = rng.choice([2, 1, 9], size=len(x), p=[0.52, 0.32, 0.16])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.zeros(len(x), dtype=int)); datasets.append(ds)

    # 5. Upper-center bridge (IP / 过渡)
    x, y, t, off = _sample_ribbon(
        rng, [(0.38, 0.62), (0.45, 0.73), (0.52, 0.80), (0.56, 0.84)], 2800, 0.068, 0.062
    )
    st = np.where(t < 0.35, rng.choice([1, 2, 4], size=len(x), p=[0.35, 0.30, 0.35]),
                  rng.choice([0, 1, 2, 3, 4], size=len(x), p=[0.16, 0.16, 0.26, 0.20, 0.22]))
    tp = np.where((x < 0.555) & (y > 0.52), 1, 2)
    ds = rng.choice(np.arange(10), size=len(x),
                    p=[0.14, 0.10, 0.08, 0.10, 0.09, 0.12, 0.10, 0.08, 0.08, 0.11])
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # Lower IP bridge between RG and N
    x, y = _sample_lobe(rng, 0.45, 0.52, 0.075, 0.082, 12, 1500, edge_sharp=0.60)
    st = rng.choice([0, 1, 2, 3, 4], size=len(x), p=[0.12, 0.14, 0.30, 0.22, 0.22])
    tp = np.where(x + 0.3 * (y - 0.5) < 0.49, 1, 0)
    ds = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], size=len(x),
                    p=[0.10, 0.12, 0.18, 0.10, 0.08, 0.09, 0.08, 0.09, 0.08, 0.08])
    xs.append(x); ys.append(y); stages.append(st); types.append(tp); datasets.append(ds)

    # 6. Main right / upper-right rounded mass (N / 终态)
    x, y, t, off = _sample_ribbon(
        rng, [(0.55, 0.80), (0.68, 0.82), (0.80, 0.72), (0.86, 0.55), (0.78, 0.42)],
        7400, 0.092, 0.085
    )
    xj = x + rng.normal(0, 0.032, len(x))
    yj = y + rng.normal(0, 0.032, len(x))
    st = np.where((xj > 0.79) & (yj < 0.63) & (yj > 0.48), np.where(rng.random(len(x)) < 0.58, 1, 2),
         np.where((yj > 0.72) & (rng.random(len(x)) < 0.42), 0,
         np.where(off + rng.normal(0, 0.16, len(x)) < -0.25,
                  rng.choice([3, 4], size=len(x), p=[0.42, 0.58]),
                  rng.choice([0, 2, 3, 4], size=len(x), p=[0.18, 0.32, 0.26, 0.24]))))
    # Add colorful dataset diversity (notice magenta D7 puff on right mid flank)
    ds = rng.choice(np.arange(10), size=len(x),
                    p=[0.14, 0.08, 0.07, 0.10, 0.11, 0.12, 0.12, 0.08, 0.06, 0.12])
    mag_mask = (xj > 0.78) & (yj > 0.56) & (yj < 0.72) & (rng.random(len(x)) < 0.48)
    ds = np.where(mag_mask, 9, ds)
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Interior fill of upper-right N cluster
    x, y = _sample_lobe(rng, 0.69, 0.69, 0.115, 0.098, -10, 3200, edge_sharp=0.62)
    st = rng.choice([0, 1, 2, 3, 4], size=len(x), p=[0.18, 0.12, 0.26, 0.20, 0.24])
    ds = rng.choice(np.arange(10), size=len(x),
                    p=[0.15, 0.07, 0.06, 0.10, 0.10, 0.12, 0.14, 0.08, 0.06, 0.12])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Lower-right curved tip (N / 终态)
    x, y, t, _ = _sample_ribbon(
        rng, [(0.62, 0.50), (0.72, 0.44), (0.81, 0.39)], 1600, 0.050, 0.036
    )
    st = rng.choice([2, 3, 4], size=len(x), p=[0.35, 0.35, 0.30])
    ds = rng.choice([0, 3, 4, 5, 6, 9], size=len(x), p=[0.16, 0.16, 0.16, 0.18, 0.18, 0.16])
    xs.append(x); ys.append(y); stages.append(st); types.append(np.full(len(x), 2, dtype=int)); datasets.append(ds)

    # Keep small horizontal hollow cleft inside left-center (near x=0.35..0.52, y=0.60)
    x = np.concatenate(xs); y = np.concatenate(ys)
    st = np.concatenate(stages); tp = np.concatenate(types); ds = np.concatenate(datasets)
    # Carve slight realistic notch between left wing and upper-center
    cleft = ((x - 0.32) / 0.07) ** 2 + ((y - 0.57) / 0.035) ** 2 < 1.0
    keep_cleft = rng.random(len(x)) < 0.25
    ok = (~cleft | keep_cleft) & (x > 0.04) & (x < 0.96) & (y > 0.04) & (y < 0.96)
    return x[ok], y[ok], ds[ok], st[ok], tp[ok]


def _scatter_cloud(ax, x, y, color_indices, palette, rng, s=0.95, alpha=0.88):
    # Shuffle order so overlapping classes mix organically
    order = rng.permutation(len(x))
    pal_rgb = np.array([_hex_to_rgb(c) for c in palette], dtype=float)
    cols = pal_rgb[np.asarray(color_indices, dtype=int)[order]]
    ax.scatter(
        x[order], y[order],
        c=cols, s=s, marker="o",
        edgecolors="none", linewidths=0,
        alpha=alpha, rasterized=True,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250412)
    (ds_mo_pal, ds_hu_pal, ds_org_pal), stage_pal, type_pal = _build_palettes()

    # Generate the 3 column manifolds once (shared across rows!)
    mo_x, mo_y, mo_ds, mo_st, mo_tp = _generate_col_mo(rng)
    hu_x, hu_y, hu_ds, hu_st, hu_tp = _generate_col_hu(rng)
    og_x, og_y, og_ds, og_st, og_tp = _generate_col_org(rng)

    # Exact reference aspect ratio: 2078 / 1849 = 1.12385
    fig_w, fig_h = 8.66, 7.705
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Panel geometry (tuned to match reference proportions pixel-for-pixel)
    left = 0.106
    right = 0.964
    bottom = 0.080
    top = 0.914
    gx = 0.050
    gy = 0.015
    pw = (right - left - 2 * gx) / 3.0
    ph = (top - bottom - 2 * gy) / 3.0

    col_titles = ["模态 A", "模态 B", r"复合体$_{\mathrm{H}}$"]
    row_titles = ["数据集", "时期", "类别"]

    data_cols = [
        (mo_x, mo_y, mo_ds, mo_st, mo_tp, ds_mo_pal),
        (hu_x, hu_y, hu_ds, hu_st, hu_tp, ds_hu_pal),
        (og_x, og_y, og_ds, og_st, og_tp, ds_org_pal),
    ]

    axes = [[None for _ in range(3)] for _ in range(3)]
    for r in range(3):
        for c in range(3):
            x0 = left + c * (pw + gx)
            y0 = top - (r + 1) * ph - r * gy
            ax = fig.add_axes([x0, y0, pw, ph])
            axes[r][c] = ax

            cx, cy, cds, cst, ctp, ds_pal = data_cols[c]
            if r == 0:
                _scatter_cloud(ax, cx, cy, cds, ds_pal, rng, s=0.80, alpha=0.88)
            elif r == 1:
                _scatter_cloud(ax, cx, cy, cst, stage_pal, rng, s=0.80, alpha=0.88)
            else:
                _scatter_cloud(ax, cx, cy, ctp, type_pal, rng, s=0.82, alpha=0.92)

            ax.set_xlim(0.0, 1.0)
            ax.set_ylim(0.0, 1.0)
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_linewidth(0.85)
                sp.set_edgecolor("#111111")

    # Panel label 'b' at top-left
    fig.text(0.036, 0.946, "b", fontsize=20, fontweight="bold", ha="left", va="center", color="#000000")

    # Column headers
    for c, ttl in enumerate(col_titles):
        cx_fig = left + c * (pw + gx) + pw * 0.5
        fig.text(cx_fig, top + 0.029, ttl, fontsize=15.5, ha="center", va="center", color="#000000")

    # Row headers (rotated 90°)
    for r, rttl in enumerate(row_titles):
        cy_fig = top - (r + 0.5) * ph - r * gy
        fig.text(0.075, cy_fig, rttl, fontsize=14.5, rotation=90, ha="center", va="center", color="#000000")

    # ── Row 0: Inline color-coded Dataset legends ──
    txt_halo = [pe.withStroke(linewidth=1.8, foreground="#FFFFFF", alpha=0.90)]
    # Col 0 (模态 A): top-right stacked
    ax00 = axes[0][0]
    mo_labels = [("甲1", ds_mo_pal[0]), ("甲2", ds_mo_pal[1]), ("甲3", ds_mo_pal[2]), ("甲4", ds_mo_pal[3])]
    for i, (txt, col) in enumerate(mo_labels):
        ax00.text(0.96, 0.93 - i * 0.092, txt, color=col, fontsize=11.0,
                  fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)

    # Col 1 (模态 B): bottom-left stacked
    ax01 = axes[0][1]
    hu_labels = [("乙1", ds_hu_pal[0]), ("乙2", ds_hu_pal[1]), ("乙3", ds_hu_pal[2])]
    for i, (txt, col) in enumerate(hu_labels):
        ax01.text(0.04, 0.25 - i * 0.092, txt, color=col, fontsize=11.0,
                  fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)

    # Col 2 (复合体 H): bottom row with bracketed group "丁20"
    ax02 = axes[0][2]
    # Header bar over cols 1..3 (丁1..丁7)
    ax02.text(0.61, 0.355, "丁20", color="#111111", fontsize=10.5, ha="center", va="center",
              path_effects=txt_halo, zorder=10)
    ax02.plot([0.28, 0.94], [0.305, 0.305], color="#111111", lw=1.0, clip_on=False, zorder=10)

    org_grid = [
        # (x, y, label, color_idx)
        (0.04, 0.240, "丙1", 0), (0.04, 0.145, "丙2", 1), (0.04, 0.052, "丙3", 2),
        (0.28, 0.240, "丁1", 3), (0.28, 0.145, "丁2", 4), (0.28, 0.052, "丁3", 5),
        (0.49, 0.240, "丁4", 6), (0.49, 0.145, "丁5", 7), (0.49, 0.052, "丁6", 8),
        (0.79, 0.240, "丁7", 9),
    ]
    for lx, ly, txt, cidx in org_grid:
        ax02.text(lx, ly, txt, color=ds_org_pal[cidx], fontsize=10.5,
                  fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)

    # ── Row 1: Inline color-coded Stage legends ──
    # Col 0 (模态 A)
    ax10 = axes[1][0]
    ax10.text(0.04, 0.935, "期", color="#111111", fontsize=12.0, ha="left", va="center")
    ax10.text(0.84, 0.930, "12", color=stage_pal[0], fontsize=10.8, fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)
    ax10.text(0.96, 0.930, "13", color=stage_pal[1], fontsize=10.8, fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)
    ax10.text(0.84, 0.840, "14", color=stage_pal[2], fontsize=10.8, fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)
    ax10.text(0.96, 0.840, "15", color=stage_pal[3], fontsize=10.8, fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)
    ax10.text(0.96, 0.750, "16–17", color=stage_pal[4], fontsize=10.8, fontweight="bold", ha="right", va="center", path_effects=txt_halo, zorder=10)

    # Col 1 (模态 B)
    ax11 = axes[1][1]
    ax11.text(0.04, 0.935, "周", color="#111111", fontsize=12.0, ha="left", va="center")
    ax11.text(0.04, 0.235, "12", color=stage_pal[0], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax11.text(0.18, 0.235, "15–16", color=stage_pal[1], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax11.text(0.04, 0.145, "17–18", color=stage_pal[2], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax11.text(0.04, 0.055, "20–21", color=stage_pal[3], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax11.text(0.30, 0.055, "23–24", color=stage_pal[4], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)

    # Col 2 (复合体 H)
    ax12 = axes[1][2]
    ax12.text(0.04, 0.935, "月", color="#111111", fontsize=12.0, ha="left", va="center")
    ax12.text(0.04, 0.235, "1–2", color=stage_pal[0], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax12.text(0.22, 0.235, "2–3", color=stage_pal[1], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax12.text(0.04, 0.145, "3", color=stage_pal[2], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax12.text(0.14, 0.145, "3.5–5", color=stage_pal[3], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)
    ax12.text(0.04, 0.055, "6–7", color=stage_pal[4], fontsize=10.5, fontweight="bold", ha="left", va="center", path_effects=txt_halo, zorder=10)

    # ── Row 2: Direct cluster labels inside the 3 manifolds ──
    halo = [pe.withStroke(linewidth=2.0, foreground="#FFFFFF", alpha=0.80)]
    label_specs = [
        (axes[2][0], [(0.30, 0.72, "过渡"), (0.26, 0.30, "基态"), (0.72, 0.22, "终态")]),
        (axes[2][1], [(0.26, 0.72, "过渡"), (0.22, 0.42, "基态"), (0.58, 0.25, "终态")]),
        (axes[2][2], [(0.45, 0.69, "过渡"), (0.31, 0.43, "基态"), (0.79, 0.56, "终态")]),
    ]
    for ax, specs in label_specs:
        for tx, ty, tstr in specs:
            ax.text(tx, ty, tstr, fontsize=11.5, fontweight="normal", color="#000000",
                    ha="center", va="center", path_effects=halo, zorder=10)

    # ── Bottom-left UMAP1 / UMAP2 directional arrows (outside axes[2][0]) ──
    # Horizontal arrow along bottom of col 0
    arr_x = FancyArrowPatch(
        (left, bottom - 0.014), (left + 0.055, bottom - 0.014),
        transform=fig.transFigure, arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#000000", linewidth=1.2, mutation_scale=1.3,
    )
    arr_y = FancyArrowPatch(
        (left - 0.012, bottom), (left - 0.012, bottom + 0.062),
        transform=fig.transFigure, arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#000000", linewidth=1.2, mutation_scale=1.3,
    )
    fig.add_artist(arr_x)
    fig.add_artist(arr_y)

    fig.text(left + 0.036, bottom - 0.044, "UMAP1", fontsize=13.5, ha="center", va="center", color="#000000")
    fig.text(left - 0.038, bottom + 0.042, "UMAP2", fontsize=13.5, rotation=90, ha="center", va="center", color="#000000")

    # Invisible corner anchors to lock exact figure aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
