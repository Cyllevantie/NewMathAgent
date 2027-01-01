# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, FancyBboxPatch, Polygon, Circle, FancyArrowPatch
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


def _hex_blend(c1, c2, t):
    a = np.array(to_rgba(c1)[:3])
    b = np.array(to_rgba(c2)[:3])
    rgb = np.clip((1.0 - t) * a + t * b, 0.0, 1.0)
    return tuple(rgb)


def _get_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Default faithful reference colors (from reference swatches & sampled pixels)
    c_top = "#DF7A26"
    c_bot = "#519CC7"
    slab_top = "#C7DEE5"
    slab_front = "#9BBCC7"
    slab_side = "#AECAD4"
    gate_top = "#7E9FB0"
    gate_side = "#5F7E8F"
    layer_a = "#B86652"
    layer_b = "#9E513F"
    sensor_col = "#6CC36B"
    sensor_edge = "#4B9F4A"
    laser_col = "#C82032"
    beam_col = "#E87A7F"

    ref_ramp = [
        (0.00, "#1B0B3B"),
        (0.20, "#4D3361"),
        (0.42, "#9F3D66"),
        (0.66, "#E3683A"),
        (0.86, "#F8B632"),
        (1.00, "#FCE26B"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_phase", ref_ramp, N=256)

    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c_top = pal[0]
            c_bot = pal[1]
        if len(pal) >= 3:
            sensor_col = _hex_blend(pal[2], "#FFFFFF", 0.18)
            sensor_edge = pal[2]
            layer_a = _hex_blend(pal[0], "#333333", 0.10)
            layer_b = _hex_blend(pal[0], "#111111", 0.25)
            slab_top = _hex_blend(pal[1], "#EEF4F7", 0.65)
            slab_front = _hex_blend(pal[1], "#C8D6DE", 0.45)
            slab_side = _hex_blend(pal[1], "#D8E4EA", 0.55)
            gate_top = _hex_blend(pal[1], "#607080", 0.25)
            gate_side = _hex_blend(pal[1], "#405060", 0.35)
        if not has_cmap and len(pal) >= 4:
            cmap = LinearSegmentedColormap.from_list(
                "pal_phase",
                [
                    (0.00, _hex_blend(pal[3], "#0E1018", 0.55)),
                    (0.30, pal[3]),
                    (0.55, pal[2]),
                    (0.78, pal[0]),
                    (1.00, _hex_blend(pal[0], "#FFFFFF", 0.55)),
                ],
                N=256,
            )

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        if not has_pal:
            c_top = matplotlib.colors.to_hex(cmap(0.76))
            c_bot = matplotlib.colors.to_hex(cmap(0.24))

    return {
        "c_top": c_top,
        "c_bot": c_bot,
        "slab_top": slab_top,
        "slab_front": slab_front,
        "slab_side": slab_side,
        "gate_top": gate_top,
        "gate_side": gate_side,
        "layer_a": layer_a,
        "layer_b": layer_b,
        "sensor_col": sensor_col,
        "sensor_edge": sensor_edge,
        "laser_col": laser_col,
        "beam_col": beam_col,
        "cmap": cmap,
    }


def _draw_slab(ax, pts, depth, top_col, front_col, side_col, edge_col="#6F8C96", alpha=0.88, lw=0.45, z=1):
    """Draw a 3D isometric slab given 4 top-face vertices in order [FL, FR, BR, BL]."""
    p = np.asarray(pts, dtype=float)
    d = np.array([0.0, -depth])
    p_bot = p + d
    # Front face (FL -> FR -> FR_b -> FL_b)
    front = Polygon([p[0], p[1], p_bot[1], p_bot[0]], closed=True,
                    facecolor=front_col, edgecolor=edge_col, lw=lw, alpha=alpha, zorder=z)
    # Right side face (FR -> BR -> BR_b -> FR_b)
    side = Polygon([p[1], p[2], p_bot[2], p_bot[1]], closed=True,
                   facecolor=side_col, edgecolor=edge_col, lw=lw, alpha=alpha, zorder=z)
    # Top face
    top = Polygon(p, closed=True, facecolor=top_col, edgecolor=edge_col, lw=lw, alpha=alpha, zorder=z + 0.1)
    ax.add_patch(front)
    ax.add_patch(side)
    ax.add_patch(top)


def _draw_panel_a(ax, cols):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel label (aligned at top with b and c)
    ax.text(0.008, 0.968, "a", fontsize=12.0, fontweight="bold", va="top", ha="left", color="#111111")

    # 1. Supercontinuum laser box (宽谱激光源)
    laser_box = patches.Rectangle((0.032, 0.870), 0.315, 0.072,
                                  facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=10)
    ax.add_patch(laser_box)
    ax.text(0.1895, 0.906, "宽谱激光源", fontsize=8.4, ha="center", va="center", color="#111111", zorder=11)

    # Smooth red optical fiber curve down to emitter head
    verts = [
        (0.347, 0.910),
        (0.455, 0.935),
        (0.460, 0.815),
        (0.352, 0.778),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    fiber = PathPatch(MplPath(verts, codes), facecolor="none", edgecolor=cols["laser_col"], lw=1.6, zorder=9)
    ax.add_patch(fiber)

    # Emitter head (tiny tilted red rectangle)
    emitter = Polygon([(0.340, 0.785), (0.356, 0.788), (0.360, 0.768), (0.344, 0.765)],
                      closed=True, facecolor=cols["laser_col"], edgecolor="#7B101C", lw=0.4, zorder=10)
    ax.add_patch(emitter)

    # Soft tapered translucent laser beam reaching tip-sample spot
    spot_x, spot_y = 0.458, 0.422
    for w_scale, alp in [(1.55, 0.14), (1.05, 0.22), (0.58, 0.30)]:
        hw = 0.018 * w_scale
        beam = Polygon([
            (0.350 - hw * 0.25, 0.766),
            (0.356 + hw * 0.25, 0.768),
            (spot_x + hw, spot_y - 0.004),
            (spot_x - hw, spot_y + 0.004),
        ], closed=True, facecolor=cols["beam_col"], edgecolor="none", alpha=alp, zorder=6.2)
        ax.add_patch(beam)

    # 2. Exploded 3D Layered Device Stack
    # Lower thick dielectric slab (基底介质)
    base_pts = [(0.295, 0.088), (0.815, 0.225), (0.680, 0.375), (0.165, 0.238)]
    _draw_slab(ax, base_pts, depth=0.058,
               top_col=cols["slab_top"], front_col=cols["slab_front"], side_col=cols["slab_side"],
               edge_col="#698691", alpha=0.92, lw=0.45, z=1.0)

    # Back-gate conductive sheet (底栅电极) on right half of lower slab
    gate_pts = [(0.455, 0.132), (0.765, 0.215), (0.665, 0.320), (0.355, 0.238)]
    _draw_slab(ax, gate_pts, depth=0.010,
               top_col=cols["gate_top"], front_col=cols["gate_side"], side_col=cols["gate_side"],
               edge_col="#4C6878", alpha=0.90, lw=0.35, z=1.8)

    # Lower contact leads (dark gray bars)
    def _bar(p_list, col="#5C6166", z=2.2):
        _draw_slab(ax, p_list, depth=0.010, top_col=col, front_col="#3F4347",
                   side_col="#4B5054", edge_col="#323538", alpha=0.96, lw=0.35, z=z)

    # Lower left & right electrode fingers + horizontal bar
    _bar([(0.295, 0.212), (0.340, 0.224), (0.435, 0.162), (0.390, 0.150)], z=2.2)
    _bar([(0.470, 0.295), (0.502, 0.304), (0.598, 0.225), (0.566, 0.216)], z=2.2)
    # Long right-going lead from back gate
    _bar([(0.555, 0.215), (0.815, 0.200), (0.812, 0.222), (0.552, 0.236)], col="#4F5459", z=2.3)

    # Twisted bilayer modulation layer (双层调制层) resting cleanly on lower slab
    ml1 = np.array([(0.402, 0.212), (0.556, 0.252), (0.494, 0.322), (0.340, 0.282)])
    ml2 = np.array([(0.392, 0.220), (0.546, 0.246), (0.504, 0.320), (0.350, 0.294)])
    ax.add_patch(Polygon(ml1, closed=True, facecolor=cols["layer_a"], edgecolor="#7E3F31", lw=0.45, alpha=0.68, zorder=2.6))
    ax.add_patch(Polygon(ml2, closed=True, facecolor=cols["layer_b"], edgecolor="#6F3528", lw=0.45, alpha=0.58, zorder=2.7))
    # Subtle moiré lines inside bilayer
    for t in np.linspace(0.15, 0.85, 6):
        pa = (1 - t) * ml1[0] + t * ml1[3]
        pb = (1 - t) * ml1[1] + t * ml1[2]
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#732F21", lw=0.35, alpha=0.38, zorder=2.8)
        pc = (1 - t) * ml2[0] + t * ml2[1]
        pd = (1 - t) * ml2[3] + t * ml2[2]
        ax.plot([pc[0], pd[0]], [pc[1], pd[1]], color="#642619", lw=0.35, alpha=0.38, zorder=2.8)

    # Right lead touching lower slab contact
    _bar([(0.545, 0.230), (0.635, 0.256), (0.620, 0.272), (0.530, 0.246)], col="#555A5E", z=2.9)
    _bar([(0.580, 0.308), (0.672, 0.334), (0.658, 0.348), (0.566, 0.322)], col="#555A5E", z=2.9)

    # Upper thinner floating dielectric slab (透明隔离层)
    up_pts = [(0.270, 0.312), (0.768, 0.440), (0.655, 0.560), (0.158, 0.432)]
    _draw_slab(ax, up_pts, depth=0.015,
               top_col=cols["slab_top"], front_col=cols["slab_front"], side_col=cols["slab_side"],
               edge_col="#6D8C96", alpha=0.52, lw=0.42, z=3.5)

    # Upper contact electrodes (接触电极)
    _bar([(0.290, 0.425), (0.378, 0.448), (0.365, 0.464), (0.277, 0.440)], z=4.0)
    _bar([(0.348, 0.378), (0.455, 0.405), (0.438, 0.424), (0.332, 0.397)], z=4.1)
    _bar([(0.442, 0.468), (0.558, 0.498), (0.543, 0.514), (0.426, 0.484)], z=4.1)
    _bar([(0.478, 0.426), (0.592, 0.455), (0.576, 0.472), (0.462, 0.442)], z=4.1)

    # Upper green monolayer sensing sheet (单层传感层)
    sens_pts = np.array([(0.352, 0.468), (0.562, 0.362), (0.628, 0.395), (0.418, 0.502)])
    ax.add_patch(Polygon(sens_pts, closed=True, facecolor=cols["sensor_col"],
                         edgecolor=cols["sensor_edge"], lw=0.55, alpha=0.68, zorder=4.6))

    # Glowing excitation spot right beneath probe tip on green sensing sheet
    for r, col_s, alp in [(0.044, "#F27A4E", 0.34), (0.027, "#F8B632", 0.50), (0.013, "#FFF2A6", 0.76)]:
        glow = patches.Ellipse((spot_x, spot_y + 0.016), width=r * 1.9, height=r * 0.9,
                               angle=-22, facecolor=col_s, edgecolor="none", alpha=alp, zorder=4.9)
        ax.add_patch(glow)

    # Sharp metallic conical probe tip hovering over the glowing spot
    tip_poly = Polygon([(0.436, 0.618), (0.478, 0.618), (spot_x + 0.001, spot_y + 0.018)],
                       closed=True, facecolor="#4B4F54", edgecolor="#1E2022", lw=0.55, zorder=7.5)
    ax.add_patch(tip_poly)
    tip_cap = Polygon([(0.434, 0.618), (0.480, 0.618), (0.480, 0.630), (0.434, 0.630)],
                      closed=True, facecolor="#323538", edgecolor="#1E2022", lw=0.45, zorder=7.6)
    ax.add_patch(tip_cap)

    # 3. Microwave Readout Circuit (top-right of Panel a)
    # Stem from probe tip up to Z-match box
    ax.plot([0.457, 0.457], [0.630, 0.708], color="#1A1A1A", lw=1.0, zorder=8)
    ax.plot([0.457, 0.482], [0.708, 0.708], color="#1A1A1A", lw=1.0, zorder=8)

    # Z-match box (阻抗匹配)
    zbox = patches.Rectangle((0.482, 0.678), 0.140, 0.060, facecolor="#FFFFFF",
                             edgecolor="#1A1A1A", lw=0.95, zorder=9)
    ax.add_patch(zbox)
    ax.text(0.552, 0.708, "阻抗匹配", fontsize=8.0, ha="center", va="center", color="#111111", zorder=10)

    # Line to directional coupler (定向耦合器)
    ax.plot([0.622, 0.660], [0.708, 0.708], color="#1A1A1A", lw=1.0, zorder=8)
    dc = patches.Rectangle((0.660, 0.678), 0.095, 0.060, facecolor="#FFFFFF",
                           edgecolor="#1A1A1A", lw=0.95, zorder=9)
    ax.add_patch(dc)
    # Internal coupler curved arc
    t_arc = np.linspace(0, np.pi, 30)
    ax.plot(0.7075 + 0.028 * np.cos(t_arc), 0.720 - 0.024 * np.sin(t_arc), color="#1A1A1A", lw=0.85, zorder=10)
    ax.plot([0.660, 0.755], [0.720, 0.720], color="#1A1A1A", lw=0.75, zorder=10)
    ax.text(0.7075, 0.658, "定向耦合器", fontsize=7.4, ha="center", va="top", color="#111111")

    # Line from coupler up to amplifier triangle (低噪放大)
    ax.plot([0.678, 0.678], [0.738, 0.778], color="#1A1A1A", lw=1.0, zorder=8)
    amp = Polygon([(0.654, 0.778), (0.702, 0.778), (0.678, 0.838)],
                  closed=True, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.95, zorder=9)
    ax.add_patch(amp)
    ax.text(0.644, 0.808, "低噪放大", fontsize=7.5, ha="right", va="center", color="#111111")

    # Line from amplifier to mixer (×)
    ax.plot([0.678, 0.678, 0.730], [0.838, 0.892, 0.892], color="#1A1A1A", lw=1.0, zorder=8)
    # Microwave source circle (~)
    osc_c = (0.785, 0.790)
    osc = Circle(osc_c, radius=0.032, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.95, zorder=9)
    ax.add_patch(osc)
    tx = np.linspace(-0.017, 0.017, 40)
    ax.plot(osc_c[0] + tx, osc_c[1] + 0.010 * np.sin(tx / 0.017 * np.pi), color="#1A1A1A", lw=0.9, zorder=10)
    ax.text(0.830, 0.788, "微波源", fontsize=7.5, ha="left", va="center", color="#111111")

    # Connect coupler right side up to oscillator, and oscillator up to mixer
    ax.plot([0.755, 0.785, 0.785], [0.708, 0.708, 0.758], color="#1A1A1A", lw=1.0, zorder=8)
    ax.plot([0.785, 0.785, 0.768], [0.822, 0.862, 0.862], color="#1A1A1A", lw=1.0, zorder=8)
    ax.plot([0.768, 0.768], [0.862, 0.865], color="#1A1A1A", lw=1.0, zorder=8)

    # Mixer circle (×)
    mix_c = (0.760, 0.892)
    mix = Circle(mix_c, radius=0.030, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.95, zorder=9)
    ax.add_patch(mix)
    r_x = 0.020
    ax.plot([mix_c[0] - r_x, mix_c[0] + r_x], [mix_c[1] - r_x, mix_c[1] + r_x], color="#1A1A1A", lw=0.9, zorder=10)
    ax.plot([mix_c[0] - r_x, mix_c[0] + r_x], [mix_c[1] + r_x, mix_c[1] - r_x], color="#1A1A1A", lw=0.9, zorder=10)

    # Two output arrows: 实部信号 / 虚部信号
    ax.annotate("", xy=(0.840, 0.918), xytext=(0.788, 0.903),
                arrowprops=dict(arrowstyle="->", lw=0.95, color="#1A1A1A", shrinkA=0, shrinkB=0), zorder=8)
    ax.annotate("", xy=(0.840, 0.866), xytext=(0.788, 0.881),
                arrowprops=dict(arrowstyle="->", lw=0.95, color="#1A1A1A", shrinkA=0, shrinkB=0), zorder=8)
    ax.text(0.848, 0.922, "实部信号", fontsize=7.6, ha="left", va="center", color="#111111")
    ax.text(0.848, 0.866, "虚部信号", fontsize=7.6, ha="left", va="center", color="#111111")

    # 4. Bias voltage wiring (V_tg, V_bg, ground)
    # Upper gate wire from top right electrode
    ax.plot([0.556, 0.900], [0.460, 0.460], color="#1A1A1A", lw=1.05, zorder=5)
    # Vertical battery symbol for V_tg
    ax.plot([0.900, 0.900], [0.460, 0.390], color="#1A1A1A", lw=1.05, zorder=5)
    ax.plot([0.876, 0.924], [0.390, 0.390], color="#1A1A1A", lw=1.1, zorder=6)  # long plate
    ax.plot([0.888, 0.912], [0.376, 0.376], color="#1A1A1A", lw=2.3, zorder=6)  # short thick plate
    ax.plot([0.900, 0.900], [0.376, 0.320], color="#1A1A1A", lw=1.05, zorder=5)
    ax.text(0.866, 0.415, r"$V_{\mathrm{tg}}$", fontsize=8.0, ha="right", va="center", color="#111111")

    # Lower gate wire from bottom right lead
    ax.plot([0.812, 0.900], [0.212, 0.212], color="#1A1A1A", lw=1.05, zorder=5)
    ax.plot([0.900, 0.900], [0.212, 0.240], color="#1A1A1A", lw=1.05, zorder=5)
    # Second battery symbol for V_bg
    ax.plot([0.876, 0.924], [0.256, 0.256], color="#1A1A1A", lw=1.1, zorder=6)
    ax.plot([0.888, 0.912], [0.242, 0.242], color="#1A1A1A", lw=2.3, zorder=6)
    ax.plot([0.900, 0.900], [0.256, 0.320], color="#1A1A1A", lw=1.05, zorder=5)
    ax.text(0.870, 0.278, r"$V_{\mathrm{bg}}$", fontsize=8.0, ha="right", va="center", color="#111111")

    # Common rail to right & ground symbol
    ax.plot([0.900, 0.960, 0.960], [0.320, 0.320, 0.165], color="#1A1A1A", lw=1.05, zorder=5)
    ax.plot([0.935, 0.985], [0.165, 0.165], color="#1A1A1A", lw=1.15, zorder=5)
    ax.plot([0.944, 0.976], [0.148, 0.148], color="#1A1A1A", lw=1.10, zorder=5)
    ax.plot([0.953, 0.967], [0.131, 0.131], color="#1A1A1A", lw=1.05, zorder=5)
    # Tie lower contact lead right side to common wire
    ax.plot([0.658, 0.960], [0.328, 0.328], color="#1A1A1A", lw=0.9, zorder=4.2)

    # 5. Clean Chinese device labels with fine leader lines
    ax.annotate("单层传感层", xy=(0.455, 0.456), xytext=(0.248, 0.568),
                fontsize=7.9, ha="right", va="center", color="#111111",
                arrowprops=dict(arrowstyle="-", lw=0.75, color="#222222", shrinkA=2, shrinkB=1), zorder=11)
    ax.text(0.245, 0.422, "接触电极", fontsize=7.8, ha="right", va="center", color="#111111")
    ax.annotate("双层调制层", xy=(0.455, 0.252), xytext=(0.355, 0.125),
                fontsize=7.6, ha="center", va="center", color="#111111",
                arrowprops=dict(arrowstyle="-", lw=0.65, color="#333333", shrinkA=2, shrinkB=1), zorder=11)
    ax.text(0.685, 0.160, "底栅电极", fontsize=7.6, ha="center", va="center", color="#111111")
    ax.text(0.195, 0.088, "基底介质", fontsize=7.8, ha="center", va="center", color="#111111")


def _synthesize_phase_map():
    """Generate high-resolution diamond-shaped microwave impedance phase diagram."""
    rng = np.random.default_rng(42)
    nx, ny = 420, 360
    xs = np.linspace(-5.65, -0.82, nx)
    ys = np.linspace(-268.0, 232.0, ny)
    X, Y = np.meshgrid(xs, ys)

    # Diamond polygon (clipped lightly at left edge x=-5.65, touching top/bottom spines)
    poly = np.array([
        [-5.68, 66.0],
        [-4.06, 231.0],
        [-1.24, -36.0],
        [-3.08, -267.0],
        [-5.68, -14.0],
    ])
    path = MplPath(poly)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    inside = path.contains_points(pts).reshape(ny, nx)

    # Base smooth diagonal gradient: bright yellow-orange on left, deep plum-indigo on right
    diag_coord = (X + 4.0) * 0.56 - (Y / 380.0) * 0.24
    val = 0.84 - 0.34 * np.tanh(diag_coord * 1.45) - 0.22 * np.clip((X + 3.4) / 1.9, -0.6, 1.3)

    # Left bright plateau (yellow)
    val += 0.15 * np.exp(-((X + 5.15) ** 2) / 0.55 - ((Y + 25.0) ** 2) / 18000.0)

    # Broad dark band along upper-right edge (ν > -0.6)
    ur_dist = ((X + 2.45) * 0.72 + (Y - 75.0) / 310.0)
    val -= 0.36 * (1.0 / (1.0 + np.exp(-5.0 * (ur_dist - 0.10))))

    # Bright orange curved halo around nu = -1 and wrapping toward -2/3
    halo = np.exp(-((X + 3.58) ** 2) / 0.18 - ((Y + 12.0) ** 2) / 10000.0)
    val += 0.18 * halo
    # Warm triangular orange peninsula extending toward x = -2.6 around Y = -18
    peninsula = np.exp(-((X + 2.95) ** 2) / 0.32 - ((Y + 20.0) ** 2) / 3800.0)
    val += 0.22 * peninsula

    # Main correlated insulating state at nu = -1 (n~ ≈ -4.04)
    x_c1 = -4.04 + 0.00025 * Y
    # Upper dark diamond pocket
    val -= 0.50 * np.exp(-((X - x_c1) / 0.24) ** 2 - ((Y - 122.0) / 50.0) ** 2)
    # Central dark diamond/lozenge
    d_c = np.abs(X - x_c1) / 0.27 + np.abs(Y + 10.0) / 64.0
    val -= 0.58 * np.exp(-(d_c ** 2.1) * 1.10)
    # Lower dark lobe
    val -= 0.46 * np.exp(-((X - (x_c1 + 0.05)) / 0.22) ** 2 - ((Y + 115.0) / 48.0) ** 2)
    # Top corner dark tip
    val -= 0.52 * np.exp(-((X + 4.06) / 0.18) ** 2 - ((Y - 216.0) / 24.0) ** 2)
    # Pinched bright orange waist between pockets
    val += 0.19 * np.exp(-((X - x_c1) / 0.30) ** 2 - ((Y - 56.0) / 20.0) ** 2)
    val += 0.18 * np.exp(-((X - x_c1) / 0.28) ** 2 - ((Y + 68.0) / 18.0) ** 2)

    # Fractional state at nu = -2/3 (n~ ≈ -3.11)
    d_23 = np.abs(X + 3.11) / 0.095 + np.abs(Y + 6.0) / 36.0
    val -= 0.50 * np.exp(-(d_23 ** 1.9) * 1.05)

    # Fractional state at nu = -3/5 (n~ ≈ -2.93)
    d_35 = np.abs(X + 2.93) / 0.062 + np.abs(Y - 2.0) / 25.0
    val -= 0.26 * np.exp(-(d_35 ** 1.9) * 1.15)

    # Subtle diagonal stripe texture along dual-gate sweep direction
    stripes = 0.028 * np.sin((X * 26.0 + Y * 0.09)) + 0.018 * np.sin((X * 65.0 - Y * 0.04))
    # Subtle horizontal scan-line jitter noise
    row_noise = rng.normal(0.0, 0.022, size=(ny, 1))
    fine_noise = rng.normal(0.0, 0.018, size=(ny, nx))
    val = np.clip(val + stripes + row_noise + fine_noise, 0.02, 0.99)

    data = np.ma.masked_where(~inside, val)
    return xs, ys, data


def _draw_panel_b(fig, ax, cols):
    xs, ys, data = _synthesize_phase_map()
    im = ax.pcolormesh(xs, ys, data, cmap=cols["cmap"], vmin=0.06, vmax=0.95,
                       shading="auto", rasterized=True)

    ax.set_xlim(-5.65, -0.82)
    ax.set_ylim(-268.0, 232.0)
    ax.set_xticks([-5, -4, -3, -2, -1])
    ax.set_yticks([-200, -100, 0, 100, 200])
    ax.tick_params(axis="both", which="both", direction="in", length=4.2, width=0.9,
                   labelsize=8.3, pad=3.5, top=False, right=False)
    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_linewidth(0.9)
        ax.spines[sp].set_color("#1A1A1A")

    ax.set_xlabel(r"$\tilde{n}\ (10^{12}\ \mathrm{cm}^{-2})$", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"$\tilde{D}/\varepsilon_0\ (\mathrm{mV\ nm}^{-1})$", fontsize=8.8, labelpad=3.0)

    # Secondary top x-axis: filling factor ν (aligned so ν=-1 -> n~=-4.0, ν=0 -> n~=-1.5)
    def _n_to_nu(n):
        return (n + 1.50) / 2.50

    def _nu_to_n(nu):
        return 2.50 * nu - 1.50

    ax_top = ax.secondary_xaxis("top", functions=(_n_to_nu, _nu_to_n))
    ax_top.set_xticks([-1.5, -1.0, -0.5, 0.0])
    ax_top.set_xticklabels(["−1.5", "−1.0", "−0.5", "0"])
    ax_top.tick_params(axis="x", direction="in", length=4.2, width=0.9, labelsize=8.3, pad=3.5)
    ax_top.set_xlabel(r"$\nu$", fontsize=9.2, labelpad=4.0)

    # Vertical dashed guide lines for ν = -2/3 and -3/5
    x_23 = -3.11
    x_35 = -2.93
    ax.plot([x_23, x_23], [22, 224], ls="--", color="#111111", lw=0.95, zorder=5)
    ax.plot([x_35, x_35], [22, 162], ls="--", color="#111111", lw=0.95, zorder=5)
    ax.text(x_23 - 0.03, 212, "−2/3", fontsize=7.6, ha="center", va="bottom",
            bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
            zorder=6, clip_on=False)
    ax.text(x_35 + 0.06, 174, "−3/5", fontsize=7.6, ha="center", va="bottom",
            bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
            zorder=6)

    # Temperature label inside bottom-left
    ax.text(-5.42, -236, "1.5 K", fontsize=8.4, ha="left", va="bottom", color="#111111")

    # Compact floating colorbar at top-right inside white region of panel b
    pos = ax.get_position()
    cax = fig.add_axes([pos.x0 + pos.width * 0.875, pos.y0 + pos.height * 0.822,
                        pos.width * 0.032, pos.height * 0.095])
    cb = fig.colorbar(im, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([])
    cax.text(0.5, 1.15, "最大", transform=cax.transAxes, ha="center", va="bottom", fontsize=7.3, color="#111111")
    cax.text(0.5, -0.18, "最小", transform=cax.transAxes, ha="center", va="top", fontsize=7.3, color="#111111")

    # Panel label (aligned horizontally with a and c)
    fig.text(pos.x0 - 0.022, 0.945, "b", fontsize=12.0, fontweight="bold", ha="left", va="top", color="#111111")


def _lorentz(x, x0, g):
    return (g ** 2) / ((x - x0) ** 2 + g ** 2)


def _draw_panel_c(fig, ax_top, ax_bot, cols):
    rng = np.random.default_rng(7)
    nu = np.linspace(-1.24, -0.34, 420)

    # Top curve (1.5 K) - orange
    y1 = (0.85
          + 0.05 * np.exp(-((nu + 0.82) / 0.14) ** 2)
          - 0.09 * np.clip((nu + 0.55) / 0.35, 0.0, 1.0)
          - 0.78 * _lorentz(nu, -1.00, 0.068)
          - 0.56 * _lorentz(nu, -0.667, 0.016)
          - 0.13 * _lorentz(nu, -0.600, 0.011))
    # Subtle realistic measurement noise
    y1 += rng.normal(0.0, 0.008, size=nu.size)
    y1 += 0.022 * _lorentz(nu, -0.667, 0.004) * rng.normal(0.0, 1.0, size=nu.size)
    # Mild upward tail near -1.24
    y1 += 0.04 * np.exp(-((nu + 1.24) / 0.08) ** 2)

    # Bottom curve (500 mK) - steel blue
    y2 = (0.84
          + 0.04 * np.exp(-((nu + 0.81) / 0.12) ** 2)
          - 0.11 * np.clip((nu + 0.52) / 0.25, 0.0, 1.0)
          - 0.80 * _lorentz(nu, -1.00, 0.082)
          - 0.54 * _lorentz(nu, -0.667, 0.018)
          - 0.10 * _lorentz(nu, -0.600, 0.010)
          - 0.035 * _lorentz(nu, -0.578, 0.008)
          - 0.025 * _lorentz(nu, -0.495, 0.012))
    # Slight rolloff at far right edge
    y2 -= 0.16 * (1.0 / (1.0 + np.exp(-(nu + 0.365) * 85.0)))
    y2 += rng.normal(0.0, 0.005, size=nu.size)

    ax_top.plot(nu, y1, color=cols["c_top"], lw=1.35, zorder=4)
    ax_bot.plot(nu, y2, color=cols["c_bot"], lw=1.35, zorder=4)

    for ax, tlabel in ((ax_top, "1.5 K"), (ax_bot, "500 mK")):
        ax.set_xlim(-1.24, -0.34)
        ax.set_ylim(-0.02, 1.02)
        ax.set_yticks([])
        ax.set_xticks([-1.2, -1.0, -0.8, -0.6, -0.4])
        ax.tick_params(axis="x", direction="in", length=4.2, width=0.9, labelsize=8.3, pad=3.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")
        ax.set_ylabel("阻抗虚部 (a.u.)", fontsize=8.5, labelpad=4.5)
        ax.text(-1.21, 0.07, tlabel, fontsize=8.3, ha="left", va="bottom", color="#111111")

    ax_top.set_xticklabels([])
    ax_bot.set_xticklabels(["−1.2", "−1.0", "−0.8", "−0.6", "−0.4"])
    ax_bot.set_xlabel(r"$\nu$", fontsize=9.2, labelpad=3.5)

    # Vertical dashed guide lines spanning both subplots (ν = -1, -2/3, -3/5)
    for xv, lab, xtxt, ha_mode in [
        (-1.00, r"$\nu = -1$", -1.00, "center"),
        (-0.667, "−2/3", -0.664, "right"),
        (-0.600, "−3/5", -0.604, "left"),
    ]:
        ax_top.axvline(xv, ymin=0.0, ymax=1.03, ls="--", color="#8A8A8A", lw=0.85, alpha=0.85, clip_on=False, zorder=2)
        ax_bot.axvline(xv, ymin=0.0, ymax=1.18, ls="--", color="#8A8A8A", lw=0.85, alpha=0.85, clip_on=False, zorder=2)
        ax_top.text(xtxt, 1.07, lab, fontsize=8.1, ha=ha_mode, va="bottom", color="#111111",
                    transform=ax_top.get_xaxis_transform())

    # Two shorter dashed lines only in bottom subplot (weak fractional features)
    for xv in (-0.578, -0.495):
        ax_bot.plot([xv, xv], [0.42, 0.85], ls="--", color="#8A8A8A", lw=0.85, alpha=0.82, zorder=2)

    # Panel label (aligned horizontally with a and b)
    pos = ax_top.get_position()
    fig.text(pos.x0 - 0.024, 0.945, "c", fontsize=12.0, fontweight="bold", ha="left", va="top", color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cols = _get_colors()
    fig = plt.figure(figsize=(12.62, 4.00), facecolor="#FFFFFF")

    # Tiny invisible corner anchors to lock exact aspect ratio (2111x669 -> AR=3.155)
    fig.text(0.001, 0.001, ".", fontsize=1, color="#FFFFFF", alpha=0.001)
    fig.text(0.999, 0.999, ".", fontsize=1, color="#FFFFFF", alpha=0.001)

    ax_a = fig.add_axes([0.006, 0.025, 0.390, 0.950])
    ax_b = fig.add_axes([0.435, 0.135, 0.282, 0.725])
    ax_c_top = fig.add_axes([0.758, 0.535, 0.236, 0.325])
    ax_c_bot = fig.add_axes([0.758, 0.135, 0.236, 0.340])

    _draw_panel_a(ax_a, cols)
    _draw_panel_b(fig, ax_b, cols)
    _draw_panel_c(fig, ax_c_top, ax_c_bot, cols)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
