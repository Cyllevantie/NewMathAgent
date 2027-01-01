import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch
from matplotlib.path import Path as MplPath
from matplotlib import patches as mpatches
import numpy as np
from scipy.interpolate import make_interp_spline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _get_colors():
    default_classes = {
        "input": "#009AF9",
        "columnar": "#E26F46",
        "inter": "#3DA44D",
        "xtang": "#C271D2",
        "xlocal": "#AC8D18",
    }
    default_paths = {
        "I16": "#2F66B8",
        "I78": "#93C5FA",
        "G": "#D64BB4",
        "C": "#DE851F",
        "GF": "#178C36",
        "F1": "#E22929",
        "B": "#7B3FE4",
        "K": "#22A6C8",
        "KY": "#47C647",
        "Y": "#D9C318",
        "F2": "#C24628",
        "F3": "#CC2222",
        "F4": "#E03A2E",
        "F5": "#E88484",
        "Fp": "#1D98A4",
        "Ga": "#C97518",
        "D": "#E2BC1E",
        "P": "#48B54A",
        "S_dark": "#00A2D8",
        "S_light": "#3CD0F0",
        "H": "#D12626",
        "Hp_light": "#9152E8",
        "Hp_dark": "#9E1AD4",
        "BHt": "#D9B81A",
        "HBa": "#D88218",
        "PDt": "#0097A7",
        "Gt": "#9F47D6",
        "HHt": "#D91E26",
        "HBt": "#52BE54",
        "U1": "#1F6AD6",
    }
    if not _is_recolor_mode():
        return default_classes, default_paths, "#159AE8", "#0A96F5"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        pal_5 = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
        pal_12 = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 12)]
    else:
        raw_pal = list(get_palette("auto"))
        if len(raw_pal) < 5:
            raw_pal = (raw_pal * 5)[:5]
        pal_5 = [matplotlib.colors.to_hex(c) for c in raw_pal[:5]]
        pal_12 = [matplotlib.colors.to_hex(c) for c in (raw_pal * 3)[:12]]

    classes = {
        "input": pal_5[0],
        "columnar": pal_5[1],
        "inter": pal_5[2],
        "xtang": pal_5[3],
        "xlocal": pal_5[4],
    }
    keys = list(default_paths.keys())
    paths = {k: pal_12[i % len(pal_12)] for i, k in enumerate(keys)}
    return classes, paths, pal_5[1], pal_5[0]


# Smooth closed spline helper
def _smooth_closed(pts, n=180):
    pts = np.asarray(pts, dtype=float)
    pts_c = np.vstack([pts, pts[0]])
    t = np.zeros(len(pts_c))
    t[1:] = np.cumsum(np.linalg.norm(np.diff(pts_c, axis=0), axis=1))
    t /= t[-1]
    t_new = np.linspace(0, 1, n, endpoint=False)
    spl_x = make_interp_spline(t, pts_c[:, 0], k=3, bc_type="periodic")
    spl_y = make_interp_spline(t, pts_c[:, 1], k=3, bc_type="periodic")
    return spl_x(t_new), spl_y(t_new)


def _smooth_open(pts, n=60):
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 3:
        t = np.linspace(0, 1, n)
        return (
            pts[0, 0] + (pts[-1, 0] - pts[0, 0]) * t,
            pts[0, 1] + (pts[-1, 1] - pts[0, 1]) * t,
        )
    t = np.zeros(len(pts))
    t[1:] = np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))
    if t[-1] == 0:
        return pts[:, 0], pts[:, 1]
    t /= t[-1]
    k = min(3, len(pts) - 1)
    t_new = np.linspace(0, 1, n)
    spl_x = make_interp_spline(t, pts[:, 0], k=k)
    spl_y = make_interp_spline(t, pts[:, 1], k=k)
    return spl_x(t_new), spl_y(t_new)


# Canonical compartment contours (shared identically across panels a, b, c)
_LOBE_TOP = [
    (0.11, 0.77),
    (0.18, 0.85),
    (0.32, 0.92),
    (0.50, 0.955),
    (0.68, 0.935),
    (0.81, 0.86),
    (0.84, 0.78),
    (0.76, 0.73),
    (0.60, 0.745),
    (0.42, 0.740),
    (0.24, 0.710),
    (0.13, 0.715),
]

_LOBE_MID = [
    (0.06, 0.50),
    (0.10, 0.61),
    (0.22, 0.675),
    (0.40, 0.710),
    (0.60, 0.715),
    (0.78, 0.685),
    (0.90, 0.605),
    (0.93, 0.495),
    (0.84, 0.400),
    (0.68, 0.375),
    (0.49, 0.370),
    (0.30, 0.365),
    (0.14, 0.355),
    (0.08, 0.415),
]

_LOBE_BOT_L = [
    (0.17, 0.25),
    (0.19, 0.315),
    (0.32, 0.340),
    (0.445, 0.325),
    (0.460, 0.25),
    (0.445, 0.14),
    (0.430, 0.055),
    (0.34, 0.032),
    (0.25, 0.085),
    (0.19, 0.17),
]

_LOBE_BOT_R = [
    (0.485, 0.24),
    (0.495, 0.315),
    (0.585, 0.340),
    (0.71, 0.320),
    (0.775, 0.260),
    (0.725, 0.175),
    (0.635, 0.105),
    (0.535, 0.062),
    (0.488, 0.115),
]


_PANEL_ASPECT = 1.243


def _draw_compartments(ax, serpentine=False, show_names=False):
    for poly in (_LOBE_TOP, _LOBE_MID, _LOBE_BOT_L, _LOBE_BOT_R):
        xs, ys = _smooth_closed(poly)
        ax.plot(np.append(xs, xs[0]), np.append(ys, ys[0]), color="#0E0E0E", lw=2.3, zorder=3)
    if serpentine:
        for dy in (0.018, -0.024):
            pts = [(0.115, 0.505 + dy), (0.31, 0.545 + dy), (0.55, 0.565 + dy), (0.76, 0.550 + dy), (0.905, 0.515 + dy)]
            xs, ys = _smooth_open(pts, 70)
            ax.plot(xs, ys, color="#222222", lw=0.95, ls=(0, (3.2, 3.0)), zorder=2)
        ax.text(
            0.47,
            0.592,
            "蛇形过渡带",
            fontsize=6.8,
            ha="center",
            va="center",
            rotation=5.0,
            color="#1A1A1A",
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.7, alpha=0.90),
            zorder=10,
        )
        ax.text(0.922, 0.492, "Z7", fontsize=7.6, ha="left", va="center", color="#1A1A1A", fontweight="medium", zorder=4)
    if show_names:
        ax.text(0.51, 0.875, "浅层", fontsize=8.0, ha="center", va="center", color="#1A1A1A")
        ax.text(0.84, 0.615, "中层", fontsize=8.0, ha="center", va="center", color="#1A1A1A")
        ax.text(0.245, 0.285, "深层A", fontsize=7.5, ha="center", va="center", color="#1A1A1A")
        ax.text(0.60, 0.292, "深层B", fontsize=7.5, ha="center", va="center", color="#1A1A1A")


def _draw_node(ax, x, y, text, color, r=0.046, fs=6.8, lw=1.6):
    circ = Ellipse((x, y), 2 * r, 2 * r / _PANEL_ASPECT, facecolor="#FFFFFF", edgecolor=color, lw=lw, zorder=12)
    ax.add_patch(circ)
    ax.text(x, y, text, fontsize=fs, ha="center", va="center", color="#111111", zorder=13)


def _draw_line(ax, pts, color, lw=1.8, z=6):
    xs, ys = _smooth_open(pts, 50)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=z)


def _draw_axon(ax, x, y, color, direction="down", scale=1.0, n_branch=3, z=7):
    s = 0.022 * scale
    ang_map = {"down": -np.pi / 2, "up": np.pi / 2, "left": np.pi, "right": 0.0}
    a0 = ang_map[direction] if isinstance(direction, str) else np.deg2rad(direction)
    spread = np.linspace(-0.78, 0.78, n_branch) if n_branch > 1 else [0.0]
    for da in spread:
        a = a0 + da
        x2, y2 = x + s * np.cos(a), y + s * np.sin(a)
        ax.plot([x, x2], [y, y2], color=color, lw=1.1, zorder=z)
        ax.scatter([x2], [y2], s=10 * scale, color=color, edgecolors="none", zorder=z + 1)


def _draw_dend(ax, x, y, color, direction="up", scale=1.0, n_branch=3, z=7):
    s = 0.020 * scale
    ang_map = {"down": -np.pi / 2, "up": np.pi / 2, "left": np.pi, "right": 0.0}
    a0 = ang_map[direction] if isinstance(direction, str) else np.deg2rad(direction)
    spread = np.linspace(-0.85, 0.85, n_branch) if n_branch > 1 else [0.0]
    for da in spread:
        a = a0 + da
        xm, ym = x + 0.55 * s * np.cos(a), y + 0.55 * s * np.sin(a)
        ax.plot([x, xm], [y, ym], color=color, lw=1.0, zorder=z)
        for sub in (-0.42, 0.42):
            a2 = a + sub
            x2, y2 = xm + 0.65 * s * np.cos(a2), ym + 0.65 * s * np.sin(a2)
            ax.plot([xm, x2], [ym, y2], color=color, lw=0.85, zorder=z)


def _draw_basket(ax, x, y, color, r=0.0085, z=8):
    ax.add_patch(Ellipse((x, y), 2 * r, 2 * r / _PANEL_ASPECT, facecolor="#FFFFFF", edgecolor=color, lw=1.15, zorder=z))


def _draw_mixed_comb(ax, pts, color, side=1, spacing=0.028, tick_len=0.015, dots=True, z=7):
    xs, ys = _smooth_open(pts, 80)
    ax.plot(xs, ys, color=color, lw=1.4, zorder=z)
    dist = np.zeros(len(xs))
    dist[1:] = np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))
    n_ticks = max(3, int(dist[-1] / spacing))
    for k in range(1, n_ticks):
        d = k * dist[-1] / n_ticks
        i = np.searchsorted(dist, d)
        i = min(max(i, 1), len(xs) - 2)
        tx, ty = xs[i + 1] - xs[i - 1], ys[i + 1] - ys[i - 1]
        norm = np.hypot(tx, ty) + 1e-9
        nx, ny = -ty / norm * side, tx / norm * side
        px, py = xs[i] + nx * tick_len, ys[i] + ny * tick_len
        ax.plot([xs[i], px], [ys[i], py], color=color, lw=0.85, zorder=z)
        if dots and (k % 2 == 0):
            ax.scatter([px], [py], s=4.5, color=color, edgecolors="none", zorder=z + 1)


def _draw_panel_a(ax, p):
    ax.set_xlim(-0.02, 0.98)
    ax.set_ylim(0.0, 1.03)
    ax.set_aspect(_PANEL_ASPECT)
    ax.axis("off")
    _draw_compartments(ax, serpentine=False, show_names=True)

    # I1-6 (receptor, top right-center)
    _draw_line(ax, [(0.615, 0.99), (0.615, 0.785)], p["I16"], lw=1.9, z=8)
    for yy in (0.91, 0.87, 0.83, 0.79):
        ax.scatter([0.615], [yy], s=18, color=p["I16"], zorder=9)
    ax.text(0.615, 1.002, "I1–6", fontsize=7.0, ha="center", va="bottom", color="#111111")

    # I7-8 (receptor penetrating into middle layer)
    _draw_line(ax, [(0.885, 0.94), (0.76, 0.78), (0.695, 0.65), (0.695, 0.56)], p["I78"], lw=1.9, z=8)
    ax.scatter([0.695, 0.695], [0.60, 0.56], s=18, color=p["I78"], zorder=9)
    ax.text(0.895, 0.955, "I7–8", fontsize=7.0, ha="center", va="bottom", color="#111111")

    # G (L) magenta
    _draw_line(ax, [(0.19, 0.83), (0.31, 0.74), (0.36, 0.675), (0.36, 0.625)], p["G"], lw=1.8)
    _draw_dend(ax, 0.255, 0.78, p["G"], direction=70, scale=0.95, n_branch=3)
    _draw_axon(ax, 0.36, 0.625, p["G"], direction="down", scale=1.0, n_branch=3)
    _draw_node(ax, 0.175, 0.845, "G", p["G"], r=0.041)

    # C orange (ascending from deep to lamina)
    _draw_line(ax, [(0.165, 0.32), (0.195, 0.385), (0.33, 0.44), (0.415, 0.56), (0.415, 0.715), (0.375, 0.795)], p["C"], lw=1.7)
    _draw_axon(ax, 0.375, 0.795, p["C"], direction=110, scale=0.9, n_branch=3)
    _draw_axon(ax, 0.415, 0.67, p["C"], direction="up", scale=0.85, n_branch=2)
    _draw_node(ax, 0.155, 0.305, "C", p["C"], r=0.040)

    # GF (Lawf) green
    _draw_line(ax, [(0.06, 0.71), (0.19, 0.625), (0.28, 0.69), (0.38, 0.82)], p["GF"], lw=1.8)
    _draw_axon(ax, 0.38, 0.82, p["GF"], direction=100, scale=0.95, n_branch=3)
    _draw_dend(ax, 0.24, 0.66, p["GF"], direction=-100, scale=0.9, n_branch=3)
    _draw_node(ax, 0.052, 0.73, "GF", p["GF"], r=0.043, fs=6.4)

    # F1 (T1) red basket ending in Lamina
    _draw_line(ax, [(0.19, 0.745), (0.32, 0.715), (0.40, 0.77), (0.455, 0.84)], p["F1"], lw=1.55)
    _draw_basket(ax, 0.445, 0.85, p["F1"], r=0.0085)
    _draw_basket(ax, 0.470, 0.842, p["F1"], r=0.0085)
    _draw_dend(ax, 0.325, 0.715, p["F1"], direction=-90, scale=0.85, n_branch=3)
    _draw_node(ax, 0.175, 0.75, "F1", p["F1"], r=0.041, fs=6.6)

    # B (Mi) purple
    _draw_line(ax, [(0.115, 0.63), (0.20, 0.56), (0.215, 0.475)], p["B"], lw=1.7)
    _draw_dend(ax, 0.205, 0.58, p["B"], direction="up", scale=0.95, n_branch=3)
    _draw_axon(ax, 0.215, 0.475, p["B"], direction="down", scale=1.0, n_branch=3)
    _draw_node(ax, 0.095, 0.648, "B", p["B"], r=0.040)

    # K (Tm) cyan (spans middle to deep A)
    _draw_line(ax, [(0.555, 0.76), (0.555, 0.44), (0.49, 0.375), (0.435, 0.25)], p["K"], lw=1.75)
    _draw_dend(ax, 0.555, 0.65, p["K"], direction="down", scale=0.95, n_branch=3)
    _draw_axon(ax, 0.435, 0.25, p["K"], direction=-130, scale=0.95, n_branch=3)
    _draw_node(ax, 0.555, 0.79, "K", p["K"], r=0.041)

    # KY (TmY) bright green (spans middle to deep A and B)
    _draw_line(ax, [(0.745, 0.75), (0.60, 0.65), (0.495, 0.53), (0.495, 0.365)], p["KY"], lw=1.65)
    _draw_line(ax, [(0.495, 0.365), (0.43, 0.22)], p["KY"], lw=1.55)
    _draw_line(ax, [(0.495, 0.365), (0.555, 0.23)], p["KY"], lw=1.55)
    _draw_axon(ax, 0.43, 0.22, p["KY"], direction=-145, scale=0.85, n_branch=2)
    _draw_axon(ax, 0.555, 0.23, p["KY"], direction=-45, scale=0.85, n_branch=2)
    _draw_node(ax, 0.765, 0.775, "KY", p["KY"], r=0.042, fs=6.5)

    # F2 (T2), F3 (T3), F4 (T4)
    _draw_line(ax, [(0.785, 0.355), (0.66, 0.34), (0.47, 0.335), (0.375, 0.25)], p["F2"], lw=1.65)
    _draw_axon(ax, 0.375, 0.25, p["F2"], direction=-140, scale=0.9, n_branch=3)
    _draw_node(ax, 0.815, 0.355, "F2", p["F2"], r=0.041, fs=6.4)

    _draw_line(ax, [(0.815, 0.275), (0.69, 0.31), (0.46, 0.32), (0.39, 0.20)], p["F3"], lw=1.65)
    _draw_axon(ax, 0.39, 0.20, p["F3"], direction=-140, scale=0.85, n_branch=2)
    _draw_node(ax, 0.835, 0.275, "F3", p["F3"], r=0.041, fs=6.4)

    _draw_line(ax, [(0.76, 0.20), (0.65, 0.29), (0.585, 0.24)], p["F4"], lw=1.65)
    _draw_axon(ax, 0.585, 0.24, p["F4"], direction=-90, scale=0.85, n_branch=2)
    _draw_node(ax, 0.78, 0.195, "F4", p["F4"], r=0.041, fs=6.4)

    # Y yellow
    _draw_line(ax, [(0.625, 0.155), (0.495, 0.155), (0.375, 0.155)], p["Y"], lw=1.7)
    _draw_axon(ax, 0.375, 0.155, p["Y"], direction="left", scale=0.9, n_branch=3)
    _draw_axon(ax, 0.54, 0.155, p["Y"], direction="up", scale=0.8, n_branch=2)
    _draw_node(ax, 0.655, 0.155, "Y", p["Y"], r=0.041)

    # F5 (T5) salmon
    _draw_line(ax, [(0.665, 0.095), (0.51, 0.10), (0.385, 0.10)], p["F5"], lw=1.7)
    _draw_dend(ax, 0.385, 0.10, p["F5"], direction="left", scale=0.95, n_branch=3)
    _draw_axon(ax, 0.545, 0.10, p["F5"], direction="down", scale=0.8, n_branch=2)
    _draw_node(ax, 0.69, 0.095, "F5", p["F5"], r=0.041, fs=6.4)

    # Fp (Tlp) teal
    _draw_line(ax, [(0.56, 0.048), (0.48, 0.07), (0.39, 0.075)], p["Fp"], lw=1.65)
    _draw_axon(ax, 0.39, 0.075, p["Fp"], direction="left", scale=0.8, n_branch=2)
    _draw_node(ax, 0.59, 0.042, "Fp", p["Fp"], r=0.041, fs=6.4)

    ax.text(0.00, 0.99, "a", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_panel_b(ax, p):
    ax.set_xlim(-0.02, 0.98)
    ax.set_ylim(0.0, 1.03)
    ax.set_aspect(_PANEL_ASPECT)
    ax.axis("off")
    _draw_compartments(ax, serpentine=True, show_names=False)

    # Ga (Lai) amber -> lamina
    _draw_line(ax, [(0.11, 0.65), (0.35, 0.72), (0.58, 0.775), (0.68, 0.875)], p["Ga"], lw=1.9)
    _draw_dend(ax, 0.61, 0.805, p["Ga"], direction=45, scale=1.0, n_branch=3)
    _draw_axon(ax, 0.68, 0.875, p["Ga"], direction=50, scale=0.95, n_branch=3)
    _draw_node(ax, 0.095, 0.64, "Ga", p["Ga"], r=0.042, fs=6.5)

    # D (Dm) yellow -> upper medulla wide comb
    _draw_line(ax, [(0.875, 0.715), (0.67, 0.70), (0.635, 0.635)], p["D"], lw=1.9)
    _draw_mixed_comb(ax, [(0.525, 0.63), (0.64, 0.638), (0.76, 0.625)], p["D"], side=-1, spacing=0.022, tick_len=0.015)
    _draw_node(ax, 0.905, 0.715, "D", p["D"], r=0.042)

    # S (Sm) cyan / teal inside serpentine band
    _draw_line(ax, [(0.055, 0.50), (0.125, 0.525)], p["S_dark"], lw=1.8)
    _draw_mixed_comb(ax, [(0.125, 0.525), (0.36, 0.56), (0.67, 0.57)], p["S_dark"], side=-1, spacing=0.032, tick_len=0.015)
    _draw_node(ax, 0.045, 0.50, "S", p["S_dark"], r=0.041)

    _draw_line(ax, [(0.078, 0.39), (0.125, 0.495)], p["S_light"], lw=1.8)
    _draw_mixed_comb(ax, [(0.125, 0.495), (0.35, 0.53), (0.63, 0.545)], p["S_light"], side=1, spacing=0.030, tick_len=0.014)
    _draw_node(ax, 0.072, 0.382, "S", p["S_light"], r=0.041)

    # P (Pm) green -> lower medulla arbor
    _draw_line(ax, [(0.105, 0.305), (0.25, 0.35), (0.37, 0.39), (0.37, 0.46)], p["P"], lw=1.9)
    for dx in (-0.06, -0.02, 0.02, 0.06):
        _draw_dend(ax, 0.37 + dx, 0.435, p["P"], direction="up", scale=1.05, n_branch=3)
    ax.plot([0.29, 0.45], [0.435, 0.435], color=p["P"], lw=1.4, zorder=7)
    _draw_node(ax, 0.095, 0.295, "P", p["P"], r=0.042)

    # H (Li) red -> deep A branching
    _draw_line(ax, [(0.155, 0.165), (0.25, 0.165), (0.295, 0.21), (0.34, 0.265)], p["H"], lw=1.9)
    for tx, ty, dr in [(0.265, 0.13, -110), (0.30, 0.175, -75), (0.335, 0.225, -45), (0.315, 0.265, 60), (0.285, 0.225, 130)]:
        _draw_dend(ax, tx, ty, p["H"], direction=dr, scale=1.0, n_branch=3)
    _draw_node(ax, 0.135, 0.165, "H", p["H"], r=0.042)

    # Hp (LPi) purple & magenta -> deep B
    _draw_line(ax, [(0.74, 0.225), (0.65, 0.225), (0.585, 0.245), (0.54, 0.28)], p["Hp_light"], lw=1.85)
    for tx, ty, dr in [(0.59, 0.275, 110), (0.555, 0.225, 160), (0.60, 0.195, -90)]:
        _draw_dend(ax, tx, ty, p["Hp_light"], direction=dr, scale=0.95, n_branch=3)
    _draw_node(ax, 0.77, 0.225, "Hp", p["Hp_light"], r=0.043, fs=6.4)

    _draw_line(ax, [(0.455, 0.045), (0.52, 0.085), (0.575, 0.15), (0.615, 0.20)], p["Hp_dark"], lw=1.85)
    for tx, ty, dr in [(0.56, 0.14, 135), (0.595, 0.175, 70), (0.625, 0.205, 45)]:
        _draw_axon(ax, tx, ty, p["Hp_dark"], direction=dr, scale=0.85, n_branch=2)
    _draw_node(ax, 0.43, 0.042, "Hp", p["Hp_dark"], r=0.043, fs=6.4)

    ax.text(0.00, 0.99, "b", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_panel_c(ax, p):
    ax.set_xlim(-0.02, 1.236)
    ax.set_ylim(0.0, 1.03)
    ax.set_aspect(_PANEL_ASPECT)
    ax.axis("off")
    _draw_compartments(ax, serpentine=True, show_names=False)

    # BHt (MLt) gold -> upper medulla & deep A
    _draw_line(ax, [(0.065, 0.67), (0.18, 0.665), (0.31, 0.675), (0.355, 0.615)], p["BHt"], lw=1.85)
    _draw_dend(ax, 0.355, 0.615, p["BHt"], direction="down", scale=1.0, n_branch=3)
    _draw_line(ax, [(0.065, 0.67), (0.04, 0.56), (0.075, 0.40), (0.18, 0.28), (0.285, 0.175)], p["BHt"], lw=1.85)
    _draw_axon(ax, 0.285, 0.175, p["BHt"], direction=-40, scale=0.95, n_branch=3)
    _draw_node(ax, 0.055, 0.67, "BHt", p["BHt"], r=0.046, fs=5.8)

    # HBa (LMa) orange -> wide medulla + deep A
    _draw_line(ax, [(0.035, 0.57), (0.065, 0.44), (0.135, 0.345), (0.36, 0.365), (0.48, 0.34), (0.415, 0.24)], p["HBa"], lw=1.85)
    _draw_dend(ax, 0.415, 0.24, p["HBa"], direction="down", scale=0.95, n_branch=3)
    _draw_axon(ax, 0.455, 0.405, p["HBa"], direction="up", scale=0.9, n_branch=3)
    _draw_node(ax, 0.025, 0.575, "HBa", p["HBa"], r=0.046, fs=5.8)

    # PDt teal -> long curving serpentine band crossing whole medulla
    _draw_line(ax, [(0.045, 0.46), (0.10, 0.50), (0.18, 0.59), (0.33, 0.69), (0.58, 0.71), (0.83, 0.66), (0.915, 0.555)], p["PDt"], lw=1.85)
    _draw_mixed_comb(ax, [(0.16, 0.57), (0.38, 0.695), (0.68, 0.695), (0.86, 0.62)], p["PDt"], side=-1, spacing=0.045, tick_len=0.017)
    _draw_line(ax, [(0.06, 0.46), (0.18, 0.475), (0.44, 0.52), (0.72, 0.52), (0.89, 0.48)], p["PDt"], lw=1.6)
    _draw_mixed_comb(ax, [(0.18, 0.475), (0.45, 0.515), (0.74, 0.515), (0.88, 0.48)], p["PDt"], side=-1, spacing=0.048, tick_len=0.015)
    _draw_node(ax, 0.032, 0.465, "PDt", p["PDt"], r=0.045, fs=5.8)

    # Gt (Lat) purple -> long ribbon around lamina top + serpentine layer
    lam_pts = [(0.055, 0.36), (0.04, 0.54), (0.08, 0.665), (0.18, 0.74), (0.28, 0.90), (0.50, 0.962), (0.74, 0.91), (0.85, 0.80), (0.73, 0.725), (0.44, 0.725)]
    _draw_mixed_comb(ax, lam_pts, p["Gt"], side=1, spacing=0.048, tick_len=0.009)
    _draw_line(ax, [(0.06, 0.365), (0.17, 0.46), (0.42, 0.535), (0.70, 0.545)], p["Gt"], lw=1.75)
    _draw_node(ax, 0.038, 0.365, "Gt", p["Gt"], r=0.044, fs=6.4)

    # HHt (LLPt) red -> spans deep A & deep B bottom edge
    _draw_line(ax, [(0.245, 0.065), (0.31, 0.125), (0.42, 0.05), (0.53, 0.085), (0.555, 0.22)], p["HHt"], lw=1.85)
    _draw_dend(ax, 0.295, 0.135, p["HHt"], direction=65, scale=0.95, n_branch=3)
    _draw_axon(ax, 0.555, 0.22, p["HHt"], direction="up", scale=0.9, n_branch=2)
    _draw_node(ax, 0.23, 0.052, "HHt", p["HHt"], r=0.046, fs=5.8)

    # HBt (LMt) green -> spans medulla to deep A bottom
    _draw_line(ax, [(0.39, 0.042), (0.42, 0.08), (0.28, 0.17), (0.16, 0.305), (0.145, 0.415)], p["HBt"], lw=1.8)
    _draw_axon(ax, 0.145, 0.415, p["HBt"], direction="up", scale=0.9, n_branch=2)
    _draw_node(ax, 0.39, 0.032, "HBt", p["HBt"], r=0.046, fs=5.8)

    # U1 (Am1) royal blue -> spans medulla, deep A, deep B
    _draw_line(ax, [(0.495, 0.045), (0.545, 0.095), (0.565, 0.24), (0.515, 0.365), (0.465, 0.415)], p["U1"], lw=1.9)
    _draw_dend(ax, 0.465, 0.40, p["U1"], direction="up", scale=1.1, n_branch=3)
    _draw_dend(ax, 0.42, 0.355, p["U1"], direction=145, scale=0.95, n_branch=3)
    _draw_axon(ax, 0.585, 0.295, p["U1"], direction=45, scale=0.9, n_branch=2)
    _draw_node(ax, 0.495, 0.032, "U1", p["U1"], r=0.044, fs=6.4)

    # Orientation compass cross (前/后/内/外)
    cx, cy, cl = 1.07, 0.37, 0.055
    d = cl / np.sqrt(2)
    ax.annotate("", xy=(cx - d, cy + d), xytext=(cx + d, cy - d), arrowprops=dict(arrowstyle="<->", color="#111111", lw=1.1))
    ax.annotate("", xy=(cx + d, cy + d), xytext=(cx - d, cy - d), arrowprops=dict(arrowstyle="<->", color="#111111", lw=1.1))
    ax.text(cx - d - 0.015, cy + d + 0.015, "前", fontsize=7.6, ha="center", va="center", color="#111111")
    ax.text(cx + d + 0.015, cy + d + 0.015, "外", fontsize=7.6, ha="center", va="center", color="#111111")
    ax.text(cx - d - 0.015, cy - d - 0.015, "内", fontsize=7.6, ha="center", va="center", color="#111111")
    ax.text(cx + d + 0.015, cy - d - 0.015, "后", fontsize=7.6, ha="center", va="center", color="#111111")

    # Terminal style legend
    lx0, lx1 = 0.94, 1.04
    leg_items = [
        (0.245, "输出端", "axon"),
        (0.180, "输入端", "dend"),
        (0.115, "混合端", "mixed"),
        (0.050, "环状末端", "basket"),
    ]
    for ly, lbl, kind in leg_items:
        ax.plot([lx0, lx1], [ly, ly], color="#111111", lw=1.4)
        if kind == "axon":
            _draw_axon(ax, lx1 - 0.032, ly, "#111111", direction="right", scale=1.25, n_branch=3)
        elif kind == "dend":
            _draw_dend(ax, lx1 - 0.032, ly, "#111111", direction="right", scale=1.35, n_branch=3)
        elif kind == "mixed":
            for sx in (lx0 + 0.025, lx0 + 0.055, lx0 + 0.085):
                ax.plot([sx, sx], [ly, ly + 0.018], color="#111111", lw=1.0)
                if sx != lx0 + 0.055:
                    ax.scatter([sx], [ly + 0.018], s=8, color="#111111", zorder=9)
            ax.plot([lx0 + 0.04, lx0 + 0.04], [ly, ly - 0.017], color="#111111", lw=1.0)
            ax.scatter([lx0 + 0.04], [ly - 0.017], s=8, color="#111111", zorder=9)
        elif kind == "basket":
            ax.plot([lx1 - 0.028, lx1 + 0.002], [ly, ly + 0.020], color="#111111", lw=1.1)
            ax.plot([lx1 - 0.028, lx1 + 0.002], [ly, ly - 0.020], color="#111111", lw=1.1)
            _draw_basket(ax, lx1 + 0.004, ly + 0.020, "#111111", r=0.009)
            _draw_basket(ax, lx1 + 0.004, ly - 0.020, "#111111", r=0.009)
            _draw_basket(ax, lx1 + 0.006, ly, "#111111", r=0.009)
        ax.text(1.078, ly, lbl, fontsize=7.6, ha="left", va="center", color="#111111")

    ax.text(0.00, 0.99, "c", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_panel_d(fig, line_color):
    cols = [
        (
            [
                "F2a", "K3", "F4c", "F3", "B1", "G2", "G1", "G5", "F4d", "K1",
                "B9", "C3", "K2", "F5c", "B4", "F5b", "K9", "F4b", "K20", "F5a",
                "C2", "F1", "G3", "F4a", "K4", "F5d", "F2", "G4", "I7", "I8",
                "K21", "D2", "KY5a", "K27", "D3p", "B15", "D3q", "B2", "K5f", "KY3",
                "K25", "B13", "D3v", "K5c", "Y3", "D10", "K5e", "K7", "Ga", "K5b",
                "KY10", "K5a", "KY4", "B10", "D15", "D8b", "S02", "KY9q*",
            ],
            np.linspace(875, 192, 58) + np.sin(np.linspace(0, 12, 58)) * 12,
            (165, 920),
            [200, 300, 400, 500, 600, 700, 800],
            0.095,
        ),
        (
            [
                "KY14", "D8a", "KY11", "K16", "K5d", "KY9q", "GF2", "KY31", "S07", "GF1",
                "S01", "KY20", "K36", "KY15", "D9", "B14", "K8a", "P01", "K37", "D12",
                "Y12", "S03", "P03", "H06", "H10", "P02", "H05", "H01", "S09", "Y1",
                "S08", "S06", "Y4", "KY16", "K32", "P05", "S04", "S05", "S12", "Y11",
                "Fp1", "D11", "K35", "K8b", "P08", "K33", "Hp09", "BHt3", "K31", "S15",
                "Hp07", "Hp04", "Fp4", "H02", "BHt2", "Hp02", "D20",
            ],
            np.linspace(188, 46, 57),
            (40, 195),
            [60, 80, 100, 120, 140, 160, 180],
            0.232,
        ),
        (
            [
                "H03", "H17", "BHt4", "BHt1", "D16", "S10", "Hp05", "P04", "D4", "P09",
                "K34", "D1", "BHt5", "HHt", "S16", "HBa5", "HBa4", "H13", "H11", "D6",
                "BHt6", "Fp14", "S32", "S20", "HBa1", "Fp5", "S19", "Hp11", "HBt2", "H09",
                "P06", "D18", "P10", "BHt7", "D13", "S22", "HBt1", "DdRA1", "S23", "S21",
                "H08", "Hp08", "H12", "Hp10", "S13", "HBt4", "HBa2", "S14", "HBt3", "HBa3",
                "S18", "H16", "Hp06", "P11", "P07", "H15", "H04",
            ],
            np.linspace(45, 16, 57),
            (14, 48),
            [20, 25, 30, 35, 40, 45],
            0.376,
        ),
        (
            [
                "Hp01", "H18", "BHt8", "D14", "H14", "S31", "S30", "DdRA2", "H21", "D19",
                "S26", "H07", "S25", "H22", "S27", "Hp03", "S43", "S34", "S17", "PDt",
                "H24", "Gt", "S29", "S24", "S11", "H26", "D17", "S36", "S35", "S33",
                "S28", "H20", "S40", "S38", "P14", "P12", "H28", "H27", "H25", "H19",
                "Hp14", "S42", "S41", "S39", "S37", "P13", "H33", "H32", "H31", "H30",
                "H29", "H23", "Hp15", "Hp13", "Hp12", "CH1", "U1",
            ],
            np.linspace(15, 1, 57),
            (0.5, 16),
            [3, 6, 9, 12, 15],
            0.520,
        ),
    ]

    for idx, (labels, vals, xlim, xticks, x0) in enumerate(cols):
        # Strictly monotone descending values with slight realistic plateaus
        if idx == 0:
            v_sorted = np.sort(np.array([
                875, 865, 855, 845, 830, 820, 810, 800, 795, 790,
                785, 780, 775, 770, 765, 760, 755, 750, 745, 740,
                730, 725, 720, 715, 710, 705, 695, 685, 650, 645,
                630, 610, 580, 560, 540, 515, 495, 470, 450, 425,
                405, 385, 365, 345, 330, 315, 300, 288, 276, 265,
                252, 240, 230, 220, 212, 205, 198, 192,
            ]))[::-1]
        elif idx == 1:
            v_sorted = np.round(np.geomspace(188, 46, len(labels)))
        elif idx == 2:
            v_sorted = np.round(np.linspace(45, 16, len(labels)))
        else:
            v_sorted = np.round(np.linspace(15.2, 1.0, len(labels)))

        ax = fig.add_axes([x0, 0.052, 0.078, 0.532])
        y = np.arange(len(labels))[::-1]
        ax.step(v_sorted, y, where="mid", color=line_color, lw=1.25, zorder=4)
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.8, len(labels) - 0.2)
        ax.set_xticks(xticks)
        ax.set_xticklabels([str(t) for t in xticks], fontsize=5.6, rotation=90, ha="center", va="top")
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=5.0, color="#1A1A1A")
        ax.tick_params(axis="y", length=2.0, pad=2.0, width=0.55)
        ax.tick_params(axis="x", length=2.2, pad=2.0, width=0.6)
        ax.grid(axis="both", color="#E5E7EB", lw=0.45, zorder=1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.65)
        ax.spines["bottom"].set_linewidth(0.65)
        ax.set_xlabel("单元数", fontsize=7.6, labelpad=2.5)
        if idx == 0:
            ax.text(-0.98, 1.022, "d", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="bottom", color="#111111")


def _draw_panel_e(fig, cls_c):
    cats = ["跨层局部", "跨层切向", "中间类", "柱状类", "输入类"]
    cols_c = [cls_c["xlocal"], cls_c["xtang"], cls_c["inter"], cls_c["columnar"], cls_c["input"]]
    datasets = [
        ([2, 5, 6, 13, 2], (0, 15.8), [0, 5, 10, 15], "族数", 0.695),
        ([7, 15, 127, 77, 8], (0, 142), [0, 50, 100], "亚型数", 0.790),
        ([0.02, 0.06, 0.73, 3.21, 0.50], (0, 3.65), [0, 1, 2, 3], r"单元数 ($\times 10^4$)", 0.885),
    ]
    y = np.arange(len(cats))
    for i, (vals, xlim, xticks, xlabel, x0) in enumerate(datasets):
        ax = fig.add_axes([x0, 0.520, 0.076, 0.066])
        ax.barh(y, vals, height=0.72, color=cols_c, edgecolor="#1F1F1F", lw=0.65, zorder=3)
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.6, 4.6)
        ax.set_xticks(xticks)
        ax.set_xticklabels([str(t) for t in xticks], fontsize=6.6)
        ax.set_yticks(y)
        if i == 0:
            ax.set_yticklabels(cats, fontsize=7.0, color="#111111")
            ax.text(-0.92, 1.08, "e", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="bottom", color="#111111")
        else:
            ax.set_yticklabels([])
        ax.tick_params(axis="both", length=2.2, pad=2.0, width=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.7)
        ax.spines["bottom"].set_linewidth(0.7)
        ax.set_xlabel(xlabel, fontsize=7.4, labelpad=1.8)


def _draw_panel_f(fig, cls_c):
    # (label, types, units_k, color_key, is_bold)
    rows = [
        ("BHHa", 1, 0.02, "xlocal", False),
        ("HBa", 6, 0.18, "xlocal", True),
        ("PDt", 1, 0.02, "xtang", True),
        ("HHt", 1, 0.03, "xtang", True),
        ("HBt", 4, 0.16, "xtang", True),
        ("BHt", 8, 0.42, "xtang", True),
        ("Gt", 1, 0.02, "xtang", False),
        ("Hp", 15, 0.45, "inter", False),
        ("H", 33, 0.90, "inter", False),
        ("S", 43, 1.65, "inter", True),
        ("P", 12, 0.65, "inter", False),
        ("D", 23, 3.40, "inter", False),
        ("Ga", 1, 0.25, "inter", False),
        ("Fp", 4, 0.30, "columnar", False),
        ("F5", 4, 3.15, "columnar", False),
        ("F4", 4, 3.25, "columnar", False),
        ("F3", 1, 0.85, "columnar", False),
        ("F2", 2, 1.75, "columnar", False),
        ("Y", 5, 0.65, "columnar", False),
        ("KY", 12, 2.75, "columnar", False),
        ("K", 26, 8.95, "columnar", False),
        ("B", 9, 3.70, "columnar", False),
        ("F1", 1, 0.80, "columnar", False),
        ("GF", 2, 0.50, "columnar", False),
        ("C", 2, 1.60, "columnar", False),
        ("G", 5, 3.85, "columnar", False),
        ("I7–8", 2, 1.48, "input", False),
        ("I1–6", 6, 3.55, "input", False),
    ]
    labels = [r[0] for r in rows]
    types = [r[1] for r in rows]
    units = [r[2] for r in rows]
    colors = [cls_c[r[3]] for r in rows]
    bolds = [r[4] for r in rows]
    y = np.arange(len(rows))

    ax1 = fig.add_axes([0.676, 0.160, 0.134, 0.312])
    ax1.barh(y, types, height=0.72, color=colors, edgecolor="#1F1F1F", lw=0.6)
    ax1.set_xlim(0, 46)
    ax1.set_ylim(-0.6, len(rows) - 0.4)
    ax1.set_xticks([0, 10, 20, 30, 40])
    ax1.set_xticklabels(["0", "10", "20", "30", "40"], fontsize=6.8)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=6.6, color="#111111")
    for tick, is_b in zip(ax1.get_yticklabels(), bolds):
        if is_b:
            tick.set_fontweight("bold")
    ax1.tick_params(axis="both", length=2.2, pad=2.0, width=0.6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.7)
    ax1.spines["bottom"].set_linewidth(0.7)
    ax1.set_xlabel("亚型数量", fontsize=7.6, labelpad=2.0)
    ax1.set_ylabel("类型族", fontsize=7.8, labelpad=2.0)
    ax1.text(-0.42, 1.022, "f", transform=ax1.transAxes, fontsize=13, fontweight="bold", ha="left", va="bottom", color="#111111")

    ax2 = fig.add_axes([0.836, 0.160, 0.134, 0.312])
    ax2.barh(y, units, height=0.72, color=colors, edgecolor="#1F1F1F", lw=0.6)
    ax2.set_xlim(0, 9.6)
    ax2.set_ylim(-0.6, len(rows) - 0.4)
    ax2.set_xticks([0, 2, 4, 6, 8])
    ax2.set_xticklabels(["0", "2", "4", "6", "8"], fontsize=6.8)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.tick_params(axis="both", length=2.2, pad=2.0, width=0.6)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_linewidth(0.7)
    ax2.spines["bottom"].set_linewidth(0.7)
    ax2.set_xlabel(r"单元数量 ($\times 10^3$)", fontsize=7.6, labelpad=2.0)


def _draw_panel_g(fig, hist_color):
    ax = fig.add_axes([0.695, 0.044, 0.258, 0.068])
    counts = np.array([
        16, 0, 0, 9, 5, 0, 5, 5, 2, 2,
        8, 4, 11, 17, 12, 10, 13, 10, 10, 12,
        4, 9, 11, 9, 2, 4, 5, 4, 25, 5,
    ])
    edges = np.logspace(0, np.log10(1100), len(counts) + 1)
    widths = np.diff(edges)
    ax.bar(edges[:-1], counts, width=widths, align="edge", color=hist_color, edgecolor="#1F1F1F", lw=0.55)
    ax.set_xscale("log")
    ax.set_xlim(0.75, 1600)
    ax.set_ylim(0, 27.5)
    ax.set_xticks([1, 10, 100, 1000])
    ax.set_xticklabels(["1", "10", "100", "1,000"], fontsize=6.8)
    ax.set_yticks([0, 10, 20])
    ax.set_yticklabels(["0", "10", "20"], fontsize=6.8)
    ax.tick_params(axis="x", which="minor", bottom=False)
    ax.tick_params(axis="both", length=2.2, pad=2.0, width=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.7)
    ax.spines["bottom"].set_linewidth(0.7)
    ax.set_xlabel("单元数", fontsize=7.6, labelpad=1.8)
    ax.set_ylabel("亚型数", fontsize=7.6, labelpad=2.5)
    ax.text(-0.26, 1.04, "g", transform=ax.transAxes, fontsize=13, fontweight="bold", ha="left", va="bottom", color="#111111")


def main():
    cls_c, path_c, d_color, g_color = _get_colors()
    fig = plt.figure(figsize=(10.24, 10.0), facecolor="#FFFFFF")

    ax_a = fig.add_axes([0.004, 0.602, 0.296, 0.388])
    ax_b = fig.add_axes([0.312, 0.602, 0.296, 0.388])
    ax_c = fig.add_axes([0.622, 0.602, 0.372, 0.388])

    _draw_panel_a(ax_a, path_c)
    _draw_panel_b(ax_b, path_c)
    _draw_panel_c(ax_c, path_c)

    _draw_panel_d(fig, d_color)
    _draw_panel_e(fig, cls_c)
    _draw_panel_f(fig, cls_c)
    _draw_panel_g(fig, g_color)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
