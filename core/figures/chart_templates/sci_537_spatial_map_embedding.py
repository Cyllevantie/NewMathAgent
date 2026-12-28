# -*- coding: utf-8 -*-
"""High-density annotated UMAP scatter plot (d00537) — 1:1 pure-code replication.

Localized to Chinese and fully domain-desensitized into generic system/manifold terminology.
Standalone script: numpy + matplotlib only (plus optional plot_utils theme hook).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
ORIG_COLORS = {
    "a_pc": "#59AA72",
    "a_mz": "#02954C",
    "a_pp": "#109C52",
    "b_aux": "#C5A862",
    "c1_nk": "#716DA6",
    "c1_top": "#726EA5",
    "c2_cd8": "#974923",
    "c3_cd4": "#CC5741",
    "c4_mait": "#0A9191",
    "iso_c": "#F48C3C",
    "d1_kup": "#4AB0A1",
    "d2_sam": "#E2A1BA",
    "d3_stab": "#D35188",
    "d3_tip": "#F28936",
    "d4_mono": "#9A4867",
    "e1_prolif": "#9B6094",
    "e2_sig": "#E1869D",
    "e3_pulse": "#7FBBE0",
    "e4_trig": "#55C0E6",
    "f1_resp": "#4678B8",
    "f2_resp": "#3672B6",
    "g1_det": "#8D7FB6",
    "g2_src": "#35A464",
    "g3_out": "#5B3987",
    "h1_fast": "#4E60AC",
    "h2_cond": "#6F7EB8",
    "h3_agg": "#A372A0",
    "i1_sup": "#6EB08D",
    "i2_net": "#5FA881",
    "i3_iface": "#5679A2",
    "i4_reg": "#EA5C78",
    "j1_scar": "#7EA55A",
    "j2_lsec": "#D7DF48",
    "j3_lym": "#96C656",
    "j4_art": "#9D9A52",
    "j5_ven": "#82B256",
}

# Darker/more legible label tints where dot color is very light
ORIG_LABEL_COLORS = {
    "a_pc": "#58A670",
    "a_mz": "#028B46",
    "a_pp": "#1D9B56",
    "b_aux": "#B5994E",
    "c1_nk": "#6B67A1",
    "c2_cd8": "#934721",
    "c3_cd4": "#C4513B",
    "c4_mait": "#0A8A8A",
    "iso_c": "#EC8232",
    "d1_kup": "#3AA193",
    "d2_sam": "#C47093",
    "d3_stab": "#C9437D",
    "d4_mono": "#91415F",
    "e1_prolif": "#894E82",
    "e2_sig": "#D25E7A",
    "e3_pulse": "#C86F85",
    "e4_trig": "#35A2C9",
    "f1_resp": "#4173B3",
    "f2_resp": "#1F6BA8",
    "g1_det": "#6A5F94",
    "g2_src": "#199446",
    "g3_out": "#553380",
    "h1_fast": "#43539C",
    "h2_cond": "#5968A3",
    "h3_agg": "#885B8E",
    "i1_sup": "#4E9A70",
    "i2_net": "#3C9162",
    "i3_iface": "#3E6B99",
    "i4_reg": "#E04E6C",
    "j1_scar": "#5C8941",
    "j2_lsec": "#C3CB2E",
    "j3_lym": "#74AD48",
    "j4_art": "#8A8741",
    "j5_ven": "#6EA346",
}


def resolve_colors():
    """Return (dot_colors, label_colors) honoring NMA_FIG_PALETTE / NMA_FIG_CMAP."""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not use_pal and not cmap_name:
        return dict(ORIG_COLORS), dict(ORIG_LABEL_COLORS)

    keys = list(ORIG_COLORS.keys())
    n = len(keys)
    dot_c = {}
    lbl_c = {}
    if use_pal:
        pal = list(get_palette("auto"))
        if not pal:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            for i, k in enumerate(keys):
                if i % 2 == 0:
                    c = pal[(i // 2) % len(pal)]
                else:
                    rgba = cmap(0.08 + 0.84 * (i / max(1, n - 1)))
                    c = matplotlib.colors.to_hex(rgba)
                dot_c[k] = c
                lbl_c[k] = c
        else:
            for i, k in enumerate(keys):
                c = pal[i % len(pal)]
                dot_c[k] = c
                lbl_c[k] = c
    else:
        cmap = plt.get_cmap(cmap_name)
        for i, k in enumerate(keys):
            rgba = cmap(0.05 + 0.90 * (i / max(1, n - 1)))
            c = matplotlib.colors.to_hex(rgba)
            dot_c[k] = c
            lbl_c[k] = c
    return dot_c, lbl_c


# ---------------------------------------------------------------------------
# Parametric UMAP manifold synthesis helpers
# ---------------------------------------------------------------------------
def blob(rng, cx, cy, sx, sy, n, angle_deg=0.0, power=1.0, skew_x=0.0, skew_y=0.0):
    """Generate an organic elliptical density cloud with optional soft power radial falloff."""
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    if power != 1.0:
        r = np.hypot(u, v) + 1e-9
        r_new = (r ** power) / (r ** (power - 1.0) if power > 1.0 else 1.0)
        scale = np.where(r > 0, (r ** power) / r, 1.0) * (0.85 if power > 1.0 else 1.0)
        u *= scale
        v *= scale
    u = u + skew_x * (v ** 2 - 1.0) * 0.25
    v = v + skew_y * (u ** 2 - 1.0) * 0.25
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    x = cx + (u * sx * ct - v * sy * st)
    y = cy + (u * sx * st + v * sy * ct)
    return x, y


def uniform_oval(rng, cx, cy, rx, ry, n, angle_deg=0.0, edge_soft=0.18):
    """Generate a densely filled UMAP lobe with crisp organic edge and soft scatter halo."""
    theta = rng.uniform(0.0, 2.0 * np.pi, n)
    rad = np.sqrt(rng.uniform(0.0, 1.0, n))
    rad += rng.normal(0.0, edge_soft, n) * (0.25 + 0.75 * rad)
    rad = np.clip(rad, 0.0, 1.45)
    u = rad * rx * np.cos(theta)
    v = rad * ry * np.sin(theta)
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    return cx + (u * ct - v * st), cy + (u * st + v * ct)


def curve_ribbon(rng, pts, widths, n, jitter_along=0.015):
    """Sample dense points along a piecewise spline-like polyline ribbon."""
    pts = np.asarray(pts, dtype=float)
    widths = np.asarray(widths, dtype=float)
    # Catmull-Rom / linear densified arc parameterization
    segs = np.diff(pts, axis=0)
    lens = np.hypot(segs[:, 0], segs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    total = cum[-1]
    t = rng.uniform(0.0, total, n)
    idx = np.clip(np.searchsorted(cum, t, side="right") - 1, 0, len(segs) - 1)
    frac = (t - cum[idx]) / np.maximum(lens[idx], 1e-9)
    bx = pts[idx, 0] + frac * segs[idx, 0]
    by = pts[idx, 1] + frac * segs[idx, 1]
    nx = -segs[idx, 1] / np.maximum(lens[idx], 1e-9)
    ny = segs[idx, 0] / np.maximum(lens[idx], 1e-9)
    w = widths[idx] + frac * (widths[idx + 1] - widths[idx])
    off = rng.normal(0.0, 1.0, n) * w
    along = rng.normal(0.0, 1.0, n) * jitter_along
    tx = segs[idx, 0] / np.maximum(lens[idx], 1e-9)
    ty = segs[idx, 1] / np.maximum(lens[idx], 1e-9)
    return bx + nx * off + tx * along, by + ny * off + ty * along


def crescent(rng, cx, cy, R, ang0, ang1, width, n):
    """Sample points along a circular arc/crescent."""
    ang = rng.uniform(np.deg2rad(ang0), np.deg2rad(ang1), n)
    # Taper width softly at ends
    norm = (ang - np.deg2rad(ang0)) / max(1e-9, np.deg2rad(ang1 - ang0))
    taper = np.sin(np.pi * np.clip(norm, 0.0, 1.0)) ** 0.45
    rr = R + rng.normal(0.0, width, n) * (0.35 + 0.65 * taper)
    return cx + rr * np.cos(ang), cy + rr * np.sin(ang)


def synthesize_clusters(seed=20260537):
    """Synthesize all UMAP point clouds matching the reference topology 1:1."""
    rng = np.random.default_rng(seed)
    layers = []  # list of (x, y, color_key, size, alpha, zorder)

    def add(x, y, key, s=0.42, alpha=0.85, z=3):
        layers.append((x, y, key, s, alpha, z))

    # ------------------------------------------------------------------
    # 1. Left spindle: 主簇 A (PC / MZ / PP) + faint trail + 辅簇 B
    # ------------------------------------------------------------------
    # PP lower-left wing
    x, y = curve_ribbon(rng, [(0.195, 0.515), (0.225, 0.56), (0.255, 0.61)], [0.011, 0.016, 0.014], 4800, 0.008)
    add(x, y, "a_pp", s=0.45, alpha=0.85, z=3)
    # MZ dense central spindle
    x, y = curve_ribbon(rng, [(0.21, 0.535), (0.245, 0.595), (0.275, 0.655), (0.288, 0.705)], [0.012, 0.020, 0.015, 0.006], 9500, 0.008)
    add(x, y, "a_mz", s=0.45, alpha=0.88, z=4)
    # Tiny sharp right spur at (0.30, 0.625)
    x, y = curve_ribbon(rng, [(0.272, 0.626), (0.298, 0.624), (0.318, 0.625)], [0.008, 0.003, 0.0012], 550, 0.004)
    add(x, y, "a_mz", s=0.40, alpha=0.88, z=4)
    # PC upper tip
    x, y = curve_ribbon(rng, [(0.276, 0.675), (0.289, 0.718), (0.296, 0.752)], [0.010, 0.0065, 0.0022], 2400, 0.006)
    add(x, y, "a_pc", s=0.42, alpha=0.86, z=4)
    # Soft outer halo around spindle
    x, y = blob(rng, 0.25, 0.615, 0.018, 0.055, 1100, angle_deg=-26)
    add(x, y, "a_pp", s=0.35, alpha=0.45, z=2)
    # Thin sparse connecting bridge down toward 辅簇 B
    x, y = curve_ribbon(rng, [(0.228, 0.51), (0.212, 0.47), (0.218, 0.435)], [0.006, 0.004, 0.005], 260, 0.006)
    add(x, y, "b_aux", s=0.45, alpha=0.70, z=2)
    x, y = curve_ribbon(rng, [(0.236, 0.505), (0.228, 0.46), (0.245, 0.43)], [0.005, 0.0035, 0.004], 180, 0.005)
    add(x, y, "a_pp", s=0.40, alpha=0.55, z=2)

    # 辅簇 B (bowl/U-shape gold cluster)
    x, y = uniform_oval(rng, 0.232, 0.392, 0.025, 0.016, 1800, angle_deg=6, edge_soft=0.22)
    add(x, y, "b_aux", s=0.48, alpha=0.88, z=3)
    x, y = curve_ribbon(rng, [(0.194, 0.425), (0.212, 0.398), (0.235, 0.388), (0.264, 0.402), (0.278, 0.428)], [0.0045, 0.010, 0.012, 0.009, 0.004], 1700, 0.006)
    add(x, y, "b_aux", s=0.46, alpha=0.86, z=4)
    x, y = blob(rng, 0.235, 0.376, 0.018, 0.011, 520, angle_deg=-5)
    add(x, y, "b_aux", s=0.45, alpha=0.75, z=3)
    # Two small upward wisps
    x, y = curve_ribbon(rng, [(0.192, 0.428), (0.205, 0.458)], [0.0028, 0.0015], 120, 0.003)
    add(x, y, "b_aux", s=0.42, alpha=0.75, z=3)
    x, y = curve_ribbon(rng, [(0.268, 0.422), (0.272, 0.448)], [0.003, 0.0015], 110, 0.003)
    add(x, y, "b_aux", s=0.42, alpha=0.72, z=3)

    # ------------------------------------------------------------------
    # 2. Top-right giant manifold: 核心簇 1 (slate-purple), 2 (brown), 3 (brick-red), 4 (teal)
    # ------------------------------------------------------------------
    # 核心簇 1 left round lobe
    x, y = uniform_oval(rng, 0.486, 0.726, 0.052, 0.054, 15500, angle_deg=12, edge_soft=0.14)
    add(x, y, "c1_nk", s=0.52, alpha=0.88, z=4)
    # Soft outer spray on bottom-right edge of lobe
    x, y = blob(rng, 0.50, 0.695, 0.036, 0.032, 2200, angle_deg=-25)
    add(x, y, "c1_nk", s=0.40, alpha=0.45, z=2)
    # 核心簇 1 sweeping upper bridge / dome
    x, y = curve_ribbon(
        rng,
        [(0.528, 0.768), (0.578, 0.808), (0.620, 0.832), (0.646, 0.818)],
        [0.022, 0.024, 0.024, 0.017],
        13000,
        0.012,
    )
    add(x, y, "c1_top", s=0.52, alpha=0.88, z=4)
    # Transition halo between purple top and brown right flank
    x, y = uniform_oval(rng, 0.585, 0.765, 0.048, 0.035, 3800, angle_deg=25, edge_soft=0.22)
    add(x, y, "c1_top", s=0.42, alpha=0.58, z=3)

    # 核心簇 2 giant sienna-brown core sweeping from upper peak down through belly
    x, y = curve_ribbon(
        rng,
        [(0.642, 0.822), (0.666, 0.772), (0.674, 0.715), (0.652, 0.655), (0.642, 0.605), (0.668, 0.555)],
        [0.016, 0.028, 0.033, 0.038, 0.034, 0.028],
        24000,
        0.012,
    )
    add(x, y, "c2_cd8", s=0.54, alpha=0.88, z=5)
    # Extra lush belly on 核心簇 2
    x, y = uniform_oval(rng, 0.638, 0.648, 0.056, 0.050, 15000, angle_deg=-22, edge_soft=0.15)
    add(x, y, "c2_cd8", s=0.52, alpha=0.87, z=5)
    # Intermingled purple/brown transition dots in upper middle
    x, y = blob(rng, 0.615, 0.742, 0.028, 0.028, 2200, angle_deg=20)
    add(x, y, "c2_cd8", s=0.40, alpha=0.55, z=6)
    x, y = blob(rng, 0.610, 0.785, 0.024, 0.022, 1800, angle_deg=-10)
    add(x, y, "c1_top", s=0.42, alpha=0.55, z=6)

    # 核心簇 3 brick-red lower-right sweeping wing
    x, y = uniform_oval(rng, 0.706, 0.502, 0.058, 0.044, 15500, angle_deg=-18, edge_soft=0.14)
    add(x, y, "c3_cd4", s=0.54, alpha=0.88, z=5)
    x, y = curve_ribbon(
        rng,
        [(0.665, 0.578), (0.688, 0.538), (0.718, 0.495)],
        [0.028, 0.032, 0.030],
        8500,
        0.012,
    )
    add(x, y, "c3_cd4", s=0.52, alpha=0.88, z=5)
    # Sparse dusty dots extending upward from red along outer right edge
    x, y = blob(rng, 0.692, 0.625, 0.016, 0.042, 1200, angle_deg=12)
    add(x, y, "c3_cd4", s=0.40, alpha=0.52, z=6)

    # 边缘簇 4 deep cyan-teal lower-left lobe
    x, y = uniform_oval(rng, 0.585, 0.495, 0.048, 0.035, 11500, angle_deg=14, edge_soft=0.14)
    add(x, y, "c4_mait", s=0.52, alpha=0.88, z=5)
    x, y = curve_ribbon(rng, [(0.542, 0.492), (0.585, 0.505), (0.635, 0.525)], [0.022, 0.025, 0.018], 5200, 0.010)
    add(x, y, "c4_mait", s=0.48, alpha=0.84, z=5)
    # Intermingled teal / brown / red stipple seam
    x, y = blob(rng, 0.628, 0.515, 0.024, 0.026, 2800, angle_deg=20)
    add(x, y, "c4_mait", s=0.42, alpha=0.62, z=6)
    x, y = blob(rng, 0.636, 0.505, 0.024, 0.022, 2400, angle_deg=-15)
    add(x, y, "c3_cd4", s=0.40, alpha=0.55, z=6)
    # Slight sparse teal haze left toward brown upper bridge
    x, y = blob(rng, 0.595, 0.565, 0.020, 0.022, 750, angle_deg=-30)
    add(x, y, "c2_cd8", s=0.38, alpha=0.40, z=4)
    x, y = blob(rng, 0.580, 0.545, 0.018, 0.018, 520, angle_deg=-25)
    add(x, y, "c4_mait", s=0.38, alpha=0.48, z=4)

    # ------------------------------------------------------------------
    # 3. Isolated orange cluster: 孤立簇 C
    # ------------------------------------------------------------------
    x, y = uniform_oval(rng, 0.400, 0.522, 0.012, 0.010, 850, angle_deg=-20, edge_soft=0.25)
    add(x, y, "iso_c", s=0.50, alpha=0.90, z=5)
    x, y = curve_ribbon(rng, [(0.384, 0.526), (0.398, 0.531), (0.414, 0.520)], [0.004, 0.006, 0.003], 320, 0.004)
    add(x, y, "iso_c", s=0.45, alpha=0.85, z=5)

    # ------------------------------------------------------------------
    # 4. Left-bottom crescent complex: 过渡簇 D1/D2/D3 + orange tip + 驻留簇 D4
    # ------------------------------------------------------------------
    # D1 thick curved teal boomerang
    x, y = curve_ribbon(
        rng,
        [(0.435, 0.414), (0.392, 0.407), (0.354, 0.386), (0.335, 0.348), (0.332, 0.312)],
        [0.007, 0.013, 0.015, 0.011, 0.006],
        6800,
        0.008,
    )
    add(x, y, "d1_kup", s=0.48, alpha=0.88, z=5)
    # Soft inner spray
    x, y = blob(rng, 0.365, 0.355, 0.020, 0.025, 1300, angle_deg=25)
    add(x, y, "d1_kup", s=0.38, alpha=0.48, z=3)

    # D2 soft pink saddle inside boomerang
    x, y = curve_ribbon(
        rng,
        [(0.408, 0.378), (0.392, 0.356), (0.384, 0.326)],
        [0.014, 0.016, 0.013],
        2800,
        0.008,
    )
    add(x, y, "d2_sam", s=0.45, alpha=0.82, z=4)
    # D3 magenta lower-middle sweep
    x, y = curve_ribbon(
        rng,
        [(0.400, 0.348), (0.412, 0.318), (0.422, 0.285)],
        [0.016, 0.019, 0.014],
        4600,
        0.008,
    )
    add(x, y, "d3_stab", s=0.48, alpha=0.86, z=5)
    x, y = blob(rng, 0.435, 0.315, 0.015, 0.022, 1100, angle_deg=-20)
    add(x, y, "d3_stab", s=0.40, alpha=0.58, z=5)
    # Orange downward cone at bottom-left of D3
    x, y = curve_ribbon(
        rng,
        [(0.405, 0.292), (0.407, 0.262), (0.408, 0.232)],
        [0.012, 0.009, 0.003],
        1950,
        0.006,
    )
    add(x, y, "d3_tip", s=0.48, alpha=0.88, z=6)
    x, y = blob(rng, 0.414, 0.278, 0.012, 0.018, 650, angle_deg=15)
    add(x, y, "d3_tip", s=0.42, alpha=0.60, z=5)

    # D4 plum-burgundy dense main lobe (with upper-left ear)
    x, y = uniform_oval(rng, 0.495, 0.315, 0.044, 0.036, 9800, angle_deg=18, edge_soft=0.14)
    add(x, y, "d4_mono", s=0.52, alpha=0.89, z=5)
    x, y = uniform_oval(rng, 0.468, 0.362, 0.020, 0.024, 3400, angle_deg=-15, edge_soft=0.16)
    add(x, y, "d4_mono", s=0.48, alpha=0.88, z=5)
    x, y = curve_ribbon(rng, [(0.432, 0.315), (0.468, 0.318), (0.515, 0.305), (0.556, 0.292)], [0.014, 0.020, 0.022, 0.008], 3500, 0.008)
    add(x, y, "d4_mono", s=0.48, alpha=0.86, z=5)
    # Soft magenta-plum overlap bridge
    x, y = blob(rng, 0.452, 0.322, 0.018, 0.016, 1200, angle_deg=5)
    add(x, y, "d3_stab", s=0.40, alpha=0.55, z=6)

    # ------------------------------------------------------------------
    # 5. Spiky mauve starburst: 高活簇 E1
    # ------------------------------------------------------------------
    x, y = uniform_oval(rng, 0.628, 0.342, 0.012, 0.009, 900, angle_deg=0, edge_soft=0.28)
    add(x, y, "e1_prolif", s=0.44, alpha=0.85, z=5)
    tendrils = [
        [(0.626, 0.348), (0.618, 0.382), (0.614, 0.415)],
        [(0.622, 0.347), (0.602, 0.376), (0.592, 0.398)],
        [(0.618, 0.344), (0.588, 0.352), (0.562, 0.346)],
        [(0.620, 0.341), (0.596, 0.326), (0.578, 0.320)],
        [(0.630, 0.348), (0.636, 0.376), (0.642, 0.398)],
        [(0.634, 0.345), (0.656, 0.354), (0.672, 0.358)],
        [(0.632, 0.342), (0.648, 0.328)],
        [(0.622, 0.352), (0.612, 0.395)],
        [(0.625, 0.352), (0.625, 0.392)],
    ]
    for td in tendrils:
        ws = np.linspace(0.0032, 0.0009, len(td))
        x, y = curve_ribbon(rng, td, ws, 165, 0.0035)
        add(x, y, "e1_prolif", s=0.40, alpha=0.78, z=4)

    # ------------------------------------------------------------------
    # 6. Small satellite clusters (E2..E4, G1..G3, H1..H3)
    # ------------------------------------------------------------------
    # 信号簇 E2 (rose)
    x, y = uniform_oval(rng, 0.670, 0.374, 0.006, 0.005, 160, edge_soft=0.25)
    add(x, y, "e2_sig", s=0.48, alpha=0.88, z=6)
    # 脉冲簇 E3 (sky blue)
    x, y = uniform_oval(rng, 0.668, 0.358, 0.0055, 0.005, 180, edge_soft=0.25)
    add(x, y, "e3_pulse", s=0.48, alpha=0.88, z=6)
    # 触发簇 E4 (cyan-blue)
    x, y = uniform_oval(rng, 0.679, 0.350, 0.005, 0.005, 220, edge_soft=0.22)
    add(x, y, "e4_trig", s=0.48, alpha=0.90, z=6)
    # 检波簇 G1 (lavender)
    x, y = uniform_oval(rng, 0.630, 0.318, 0.008, 0.005, 140, edge_soft=0.35)
    add(x, y, "g1_det", s=0.48, alpha=0.85, z=6)
    # 源点簇 G2 (emerald)
    x, y = uniform_oval(rng, 0.678, 0.328, 0.007, 0.006, 220, edge_soft=0.25)
    add(x, y, "g2_src", s=0.50, alpha=0.90, z=6)
    # 输出簇 G3 (deep royal purple compact circle)
    x, y = uniform_oval(rng, 0.726, 0.338, 0.012, 0.011, 1350, edge_soft=0.16)
    add(x, y, "g3_out", s=0.52, alpha=0.92, z=6)
    # Tiny faint bridge toward F1/F2
    x, y = curve_ribbon(rng, [(0.742, 0.336), (0.772, 0.338), (0.798, 0.340)], [0.003, 0.002, 0.003], 95, 0.004)
    add(x, y, "g3_out", s=0.40, alpha=0.55, z=4)
    # 快响簇 H1 (indigo loose arc)
    x, y = curve_ribbon(rng, [(0.578, 0.300), (0.602, 0.292), (0.625, 0.288)], [0.004, 0.0045, 0.003], 130, 0.004)
    add(x, y, "h1_fast", s=0.52, alpha=0.88, z=6)
    # 传导簇 H2 (slate blue tiny scatter)
    x, y = uniform_oval(rng, 0.616, 0.281, 0.009, 0.005, 85, edge_soft=0.35)
    add(x, y, "h2_cond", s=0.50, alpha=0.82, z=6)
    # 聚合簇 H3 (muted violet)
    x, y = uniform_oval(rng, 0.718, 0.312, 0.006, 0.005, 110, edge_soft=0.28)
    add(x, y, "h3_agg", s=0.48, alpha=0.86, z=6)

    # ------------------------------------------------------------------
    # 7. Far-right compact blue island: 响应簇 F1 / F2
    # ------------------------------------------------------------------
    x, y = uniform_oval(rng, 0.835, 0.344, 0.030, 0.025, 5800, angle_deg=-8, edge_soft=0.14)
    add(x, y, "f1_resp", s=0.52, alpha=0.88, z=5)
    x, y = uniform_oval(rng, 0.842, 0.330, 0.026, 0.018, 3600, angle_deg=12, edge_soft=0.16)
    add(x, y, "f2_resp", s=0.50, alpha=0.86, z=5)
    # Left tapering tail
    x, y = curve_ribbon(rng, [(0.808, 0.340), (0.790, 0.335), (0.775, 0.332)], [0.008, 0.004, 0.002], 220, 0.004)
    add(x, y, "f1_resp", s=0.44, alpha=0.72, z=4)

    # ------------------------------------------------------------------
    # 8. Bottom-right diagonal strip: 支撑簇 I1, 网架簇 I2, 界面簇 I3, 调控簇 I4
    # ------------------------------------------------------------------
    x, y = uniform_oval(rng, 0.678, 0.256, 0.013, 0.010, 680, angle_deg=15, edge_soft=0.20)
    add(x, y, "i1_sup", s=0.48, alpha=0.88, z=5)
    x, y = uniform_oval(rng, 0.692, 0.252, 0.011, 0.009, 540, angle_deg=-15, edge_soft=0.20)
    add(x, y, "i2_net", s=0.48, alpha=0.86, z=5)
    x, y = uniform_oval(rng, 0.715, 0.246, 0.009, 0.006, 260, angle_deg=-25, edge_soft=0.24)
    add(x, y, "i3_iface", s=0.48, alpha=0.85, z=5)
    x, y = curve_ribbon(
        rng,
        [(0.706, 0.246), (0.730, 0.228), (0.758, 0.208)],
        [0.006, 0.009, 0.004],
        1950,
        0.005,
    )
    add(x, y, "i4_reg", s=0.48, alpha=0.90, z=6)
    # Soft coral scatter flanking tail
    x, y = blob(rng, 0.738, 0.222, 0.012, 0.008, 320, angle_deg=-35)
    add(x, y, "i4_reg", s=0.40, alpha=0.55, z=5)

    # ------------------------------------------------------------------
    # 9. Bottom green-yellow kidney manifold: 底簇 J1..J5
    # ------------------------------------------------------------------
    # J2 bright chartreuse left lobe
    x, y = uniform_oval(rng, 0.514, 0.156, 0.025, 0.022, 4200, angle_deg=18, edge_soft=0.14)
    add(x, y, "j2_lsec", s=0.50, alpha=0.88, z=5)
    # J1 upper-center olive hump
    x, y = uniform_oval(rng, 0.574, 0.186, 0.032, 0.022, 5200, angle_deg=14, edge_soft=0.15)
    add(x, y, "j1_scar", s=0.50, alpha=0.86, z=4)
    # J4 upper-right warm olive-ochre bulge
    x, y = uniform_oval(rng, 0.630, 0.194, 0.024, 0.017, 3600, angle_deg=-10, edge_soft=0.15)
    add(x, y, "j4_art", s=0.50, alpha=0.88, z=5)
    # J5 lower-right fresh green body
    x, y = uniform_oval(rng, 0.584, 0.146, 0.036, 0.024, 6200, angle_deg=-18, edge_soft=0.15)
    add(x, y, "j5_ven", s=0.50, alpha=0.87, z=5)
    # J3 lower-middle lime-green rim
    x, y = uniform_oval(rng, 0.556, 0.130, 0.028, 0.019, 3200, angle_deg=10, edge_soft=0.18)
    add(x, y, "j3_lym", s=0.46, alpha=0.78, z=4)
    # Soft blending scatter inside bottom manifold
    x, y = blob(rng, 0.548, 0.165, 0.022, 0.016, 1200, angle_deg=15)
    add(x, y, "j2_lsec", s=0.42, alpha=0.45, z=6)
    x, y = blob(rng, 0.606, 0.185, 0.020, 0.014, 1100, angle_deg=-8)
    add(x, y, "j4_art", s=0.42, alpha=0.45, z=6)
    x, y = blob(rng, 0.598, 0.138, 0.018, 0.014, 950, angle_deg=-25)
    add(x, y, "j3_lym", s=0.42, alpha=0.52, z=6)

    return layers


# ---------------------------------------------------------------------------
# Plot assembly
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    dot_colors, lbl_colors = resolve_colors()

    fig = plt.figure(figsize=(8.71, 8.09), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Scatter all synthesized manifold layers
    layers = synthesize_clusters()
    for x, y, key, s, alpha, z in layers:
        ax.scatter(
            x,
            y,
            c=dot_colors[key],
            s=s,
            alpha=alpha,
            linewidths=0.0,
            edgecolors="none",
            rasterized=False,
            zorder=z,
        )

    # Panel letter & main title (matching reference composition 1:1)
    ax.text(
        0.050,
        0.938,
        "e",
        fontsize=20,
        fontweight="bold",
        color="#181818",
        ha="left",
        va="center",
        zorder=20,
    )
    ax.text(
        0.465,
        0.888,
        "功能簇群（二级）",
        fontsize=17.5,
        fontweight="normal",
        color="#181818",
        ha="center",
        va="center",
        zorder=20,
    )

    # Bottom-left orthogonal UMAP axis indicator arrows
    ox, oy = 0.160, 0.095
    arrow_kw = dict(
        arrowstyle="-|>,head_length=0.55,head_width=0.32",
        color="#181818",
        linewidth=1.5,
        shrinkA=0,
        shrinkB=0,
        zorder=15,
    )
    ax.add_patch(FancyArrowPatch((ox - 0.008, oy), (ox + 0.098, oy), **arrow_kw))
    ax.add_patch(FancyArrowPatch((ox, oy - 0.008), (ox, oy + 0.105), **arrow_kw))
    ax.text(
        ox + 0.044,
        oy - 0.017,
        "UMAP 1",
        fontsize=11.0,
        color="#181818",
        ha="center",
        va="top",
        zorder=15,
    )
    ax.text(
        ox - 0.017,
        oy + 0.046,
        "UMAP 2",
        fontsize=11.0,
        color="#181818",
        ha="right",
        va="center",
        rotation=90,
        zorder=15,
    )

    # Annotations: (text, x, y, color_key, ha, va, fontsize, optional_leader_target)
    # Carefully spaced so zero text bounding boxes overlap while staying visually pinned to each cluster.
    labels = [
        # Left spindle + bowl
        ("主簇 A（近核）", 0.285, 0.782, "a_pc", "center", "center", 10.2, None),
        ("主簇 A（中区）", 0.155, 0.665, "a_mz", "center", "center", 10.2, None),
        ("主簇 A（外缘）", 0.130, 0.568, "a_pp", "center", "center", 10.2, None),
        ("辅簇 B", 0.232, 0.340, "b_aux", "center", "center", 10.2, None),
        # Top-right giant manifold
        ("核心簇 1", 0.472, 0.818, "c1_nk", "center", "center", 10.8, None),
        ("核心簇 2", 0.742, 0.708, "c2_cd8", "left", "center", 10.8, None),
        ("核心簇 3", 0.768, 0.562, "c3_cd4", "left", "center", 10.8, None),
        ("边缘簇 4", 0.515, 0.546, "c4_mait", "right", "center", 10.6, None),
        # Isolated orange
        ("孤立簇 C", 0.400, 0.486, "iso_c", "center", "center", 9.8, None),
        # Lower-left crescent complex
        ("过渡簇 D1", 0.352, 0.436, "d1_kup", "center", "center", 9.8, None),
        ("过渡簇 D2", 0.440, 0.420, "d2_sam", "left", "center", 9.0, (0.405, 0.370)),
        ("过渡簇 D3", 0.295, 0.290, "d3_stab", "center", "center", 9.6, None),
        ("驻留簇 D4", 0.496, 0.244, "d4_mono", "center", "center", 9.8, None),
        # Starburst + satellite micro-clusters (placed cleanly in open white pockets with fine leaders)
        ("高活簇 E1", 0.578, 0.428, "e1_prolif", "center", "center", 9.2, None),
        ("信号簇 E2", 0.680, 0.426, "e2_sig", "center", "center", 8.8, (0.670, 0.382)),
        ("脉冲簇 E3", 0.744, 0.412, "e3_pulse", "left", "center", 8.4, (0.672, 0.362)),
        ("触发簇 E4", 0.750, 0.378, "e4_trig", "left", "center", 8.4, (0.684, 0.352)),
        # Right compact blue island
        ("响应簇 F1", 0.875, 0.394, "f1_resp", "center", "center", 9.6, None),
        ("响应簇 F2", 0.882, 0.292, "f2_resp", "center", "center", 9.6, None),
        # Middle-right tiny clusters
        ("检波簇 G1", 0.556, 0.318, "g1_det", "left", "center", 8.1, (0.622, 0.319)),
        ("源点簇 G2", 0.675, 0.302, "g2_src", "center", "center", 8.1, (0.678, 0.323)),
        ("输出簇 G3", 0.766, 0.296, "g3_out", "center", "center", 8.3, (0.735, 0.333)),
        ("快响簇 H1", 0.556, 0.272, "h1_fast", "left", "center", 8.1, (0.588, 0.292)),
        ("传导簇 H2", 0.616, 0.246, "h2_cond", "center", "center", 8.1, (0.616, 0.276)),
        ("聚合簇 H3", 0.766, 0.268, "h3_agg", "center", "center", 8.1, (0.722, 0.308)),
        # Bottom-right diagonal strip
        ("支撑簇 I1", 0.660, 0.224, "i1_sup", "right", "center", 8.1, (0.674, 0.250)),
        ("网架簇 I2", 0.694, 0.208, "i2_net", "center", "center", 8.1, (0.692, 0.244)),
        ("界面簇 I3", 0.768, 0.244, "i3_iface", "left", "center", 8.3, (0.722, 0.246)),
        ("调控簇 I4", 0.786, 0.198, "i4_reg", "left", "center", 8.8, (0.758, 0.208)),
        # Bottom green-yellow manifold
        ("底簇 J1", 0.525, 0.218, "j1_scar", "center", "center", 9.6, None),
        ("底簇 J2", 0.435, 0.145, "j2_lsec", "center", "center", 9.6, None),
        ("底簇 J3", 0.500, 0.088, "j3_lym", "center", "center", 9.6, None),
        ("底簇 J4", 0.692, 0.165, "j4_art", "center", "center", 9.6, None),
        ("底簇 J5", 0.665, 0.105, "j5_ven", "center", "center", 9.6, None),
    ]

    halo = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF", alpha=0.92)]
    for txt, tx, ty, key, ha, va, fs, target in labels:
        col = lbl_colors[key]
        if target is not None:
            ax.plot(
                [tx, target[0]],
                [ty, target[1]],
                color=col,
                linewidth=0.6,
                alpha=0.68,
                zorder=15,
            )
        ax.text(
            tx,
            ty,
            txt,
            fontsize=fs,
            color=col,
            ha=ha,
            va=va,
            path_effects=halo,
            zorder=20,
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
