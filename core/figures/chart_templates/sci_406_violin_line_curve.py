"""1:1 replication of Nature Fig. 1 (d00406): Cratonization timescale, K2O/Na2O half-violins,
sediment sample curves, cratonic mantle age distribution, and craton tectonic event schematic.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.ticker import FuncFormatter
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or recolored palette under theme env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * 3)[:7]
        return {
            "orange": pal[0],
            "teal": pal[1],
            "green_area": pal[2],
            "red_line": pal[3],
            "black_line": "#1A1A1A",
            "pink": pal[4],
            "ht_green": pal[5],
            "ttg_blue": pal[1],
            "clastic_brown": pal[6],
            "area_edge": "#4A4A4A",
            "ink": "#1C1C1C",
            "bracket": "#4A4A4A",
        }
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "orange": matplotlib.colors.to_hex(cmap(0.82)),
            "teal": matplotlib.colors.to_hex(cmap(0.22)),
            "green_area": matplotlib.colors.to_hex(cmap(0.62)),
            "red_line": matplotlib.colors.to_hex(cmap(0.92)),
            "black_line": "#1A1A1A",
            "pink": matplotlib.colors.to_hex(cmap(0.75)),
            "ht_green": matplotlib.colors.to_hex(cmap(0.32)),
            "ttg_blue": matplotlib.colors.to_hex(cmap(0.15)),
            "clastic_brown": matplotlib.colors.to_hex(cmap(0.50)),
            "area_edge": "#4A4A4A",
            "ink": "#1C1C1C",
            "bracket": "#4A4A4A",
        }
    return {
        "orange": "#F7931F",
        "teal": "#53858A",
        "green_area": "#C6E09F",
        "red_line": "#EC3235",
        "black_line": "#1A1A1A",
        "pink": "#F9B6B2",
        "ht_green": "#28743B",
        "ttg_blue": "#4C8FCC",
        "clastic_brown": "#C3996B",
        "area_edge": "#777777",
        "ink": "#1C1C1C",
        "bracket": "#555555",
    }


def _gauss(y, mu, sigma, amp=1.0):
    return amp * np.exp(-0.5 * ((y - mu) / sigma) ** 2)


def _generate_half_violin(age, y):
    """Synthesize realistic geological K2O/Na2O density curve at given age (Ma)."""
    rng = np.random.default_rng(1000 + age)
    if age == 0:
        d = _gauss(y, 0.28, 0.085, 2.35) + _gauss(y, 0.45, 0.14, 0.25)
        d += _gauss(y, 0.85, 0.14, 0.18) + _gauss(y, 1.05, 0.10, 0.05)
        d *= np.clip(1.0 - (y - 0.95) / 0.32, 0.0, 1.0)
        return np.clip(d, 0.0, None)
    if age == 4000:
        d = _gauss(y, 0.39, 0.12, 1.70) + _gauss(y, 0.60, 0.14, 0.35)
        d += _gauss(y, 0.92, 0.11, 0.38) + _gauss(y, 1.18, 0.08, 0.22)
        d *= np.clip(1.0 - (y - 1.25) / 0.15, 0.0, 1.0)
        return np.clip(d, 0.0, None)

    t = age / 4000.0
    # Lower-mode shift (higher in Phanerozoic, lower in Archean)
    mu_low = 0.72 - 0.42 * np.clip((t - 0.12) / 0.75, 0.0, 1.0) ** 1.15
    mu_low += rng.uniform(-0.06, 0.06)
    sig_low = 0.15 + 0.04 * np.sin(t * 9.0) + rng.uniform(-0.02, 0.025)
    amp_low = 0.40 + 0.18 * np.exp(-((t - 0.05) / 0.12) ** 2)
    amp_low += 0.30 * np.exp(-((t - 0.86) / 0.16) ** 2)
    amp_low += 0.12 * np.exp(-((t - 0.65) / 0.12) ** 2)
    amp_low += rng.uniform(-0.06, 0.08)

    # Secondary sub-peak around 0.2-0.55 for Archean realism
    mu_low2 = rng.uniform(0.18, 0.55)
    amp_low2 = rng.uniform(0.08, 0.28) * (0.55 + 0.55 * t)

    # Upper potassic mode around 1.05 - 1.95
    mu_mid = 1.10 + 0.22 * np.sin(t * 4.5) + rng.uniform(-0.10, 0.14)
    sig_mid = rng.uniform(0.17, 0.26)
    env_high = np.clip(1.02 - 0.84 * np.clip((t - 0.58) / 0.42, 0.0, 1.0) ** 1.15, 0.16, 1.0)
    amp_mid = env_high * (0.48 + rng.uniform(-0.08, 0.14))

    # High tail peaks (around 1.8 - 2.6), especially prominent in 1000-2200 Ma
    mu_hi = rng.uniform(1.68, 2.15)
    sig_hi = rng.uniform(0.14, 0.24)
    amp_hi = env_high * rng.uniform(0.10, 0.34) * (1.0 + 0.42 * np.exp(-((t - 0.40) / 0.18) ** 2))

    # Sparse narrow high-ratio bump above 2.3
    mu_top = rng.uniform(2.30, 2.75)
    sig_top = rng.uniform(0.07, 0.12)
    amp_top = rng.uniform(0.03, 0.14) * env_high

    d = (
        _gauss(y, mu_low, sig_low, amp_low)
        + _gauss(y, mu_low2, 0.10, amp_low2)
        + _gauss(y, mu_mid, sig_mid, amp_mid)
        + _gauss(y, mu_hi, sig_hi, amp_hi)
        + _gauss(y, mu_top, sig_top, amp_top)
    )

    if 100 <= age <= 500:
        d += _gauss(y, 0.78, 0.16, 0.16) + _gauss(y, 1.02, 0.16, 0.15)
    elif 1100 <= age <= 1900:
        d += _gauss(y, 1.38 + rng.uniform(-0.1, 0.1), 0.19, 0.16)
        d += _gauss(y, 1.95 + rng.uniform(-0.1, 0.1), 0.17, 0.12)
    elif 2300 <= age <= 2900:
        d *= 0.80
        d += _gauss(y, rng.uniform(0.28, 0.55), 0.13, rng.uniform(0.18, 0.36))
    elif 3300 <= age <= 3900:
        d = np.where(y > 1.0, d * 0.52, d)
        d += _gauss(y, rng.uniform(0.30, 0.48), 0.12, rng.uniform(0.35, 0.62))

    taper_bot = np.clip(y / 0.06, 0.0, 1.0)
    taper_top = np.clip((3.0 - y) / 0.12, 0.0, 1.0)
    return np.clip(d * taper_bot * taper_top, 0.0, None)


def _draw_pluton_icon(ax, cx, cy, w, h, facecolor, tilt=0.0, seed=0):
    """Draw a smooth mushroom/goblet-shaped pluton icon with subtle stipple dots."""
    # Exact clean polygon silhouette sampled around a Nature-style pluton mushroom profile
    ctrl = np.array([
        (-0.48, 0.22),
        (-0.50, 0.36),
        (-0.40, 0.48),
        (-0.22, 0.54),
        (0.00, 0.56),
        (0.22, 0.54),
        (0.40, 0.48),
        (0.50, 0.36),
        (0.48, 0.22),
        (0.36, 0.10),
        (0.22, -0.02),
        (0.13, -0.18),
        (0.08, -0.36),
        (0.02, -0.52),
        (-0.04, -0.52),
        (-0.10, -0.36),
        (-0.15, -0.18),
        (-0.24, -0.02),
        (-0.37, 0.10),
    ])
    # Smooth closed spline interpolation via periodic quadratic averaging
    pts_s = ctrl.copy()
    for _ in range(2):
        n = len(pts_s)
        nxt = np.zeros((n * 2, 2))
        for i in range(n):
            p0 = pts_s[i]
            p1 = pts_s[(i + 1) % n]
            nxt[2 * i] = 0.75 * p0 + 0.25 * p1
            nxt[2 * i + 1] = 0.25 * p0 + 0.75 * p1
        pts_s = nxt

    ang = np.deg2rad(tilt)
    c, s = np.cos(ang), np.sin(ang)
    rot = np.column_stack([pts_s[:, 0] * c - pts_s[:, 1] * s,
                           pts_s[:, 0] * s + pts_s[:, 1] * c])
    pts = np.column_stack([cx + rot[:, 0] * w, cy + rot[:, 1] * h])
    patch = patches.Polygon(
        pts, closed=True,
        facecolor=facecolor,
        edgecolor="#1F1F1F",
        linewidth=0.62,
        joinstyle="round",
        zorder=5,
    )
    ax.add_patch(patch)

    # Subtle internal white stipple dots mimicking crystalline granite texture
    rng = np.random.default_rng(seed)
    dx = rng.uniform(-0.30, 0.30, 9)
    dy = rng.uniform(0.14, 0.42, 9)
    rx = dx * c - dy * s
    ry = dx * s + dy * c
    ax.scatter(
        cx + rx * w, cy + ry * h,
        s=1.0, c="#FFFFFF", alpha=0.72, linewidths=0, zorder=6,
    )


def _draw_ht_icon(ax, cx, cy, w, h, facecolor):
    """Draw compact HT metamorphism pillow ellipse with subtle diagonal hatch."""
    el = patches.Ellipse(
        (cx, cy), w, h,
        facecolor=facecolor,
        edgecolor="#1F1F1F",
        linewidth=0.60,
        hatch="////",
        zorder=3,
    )
    ax.add_patch(el)


def _draw_clastic_icon(ax, cx, cy, w, h, facecolor):
    """Draw flattened sedimentary basin lens with subtle horizontal bedding lines."""
    el = patches.Ellipse(
        (cx, cy), w, h,
        facecolor=facecolor,
        edgecolor="#1F1F1F",
        linewidth=0.62,
        zorder=7,
    )
    ax.add_patch(el)
    for dy_f, x_f in [(-0.18, 0.30), (0.05, 0.38), (0.24, 0.24)]:
        ax.plot(
            [cx - w * x_f, cx + w * x_f],
            [cy + h * dy_f, cy + h * dy_f],
            color="#3D2C1B", lw=0.45, ls=(0, (2.2, 1.6)), alpha=0.75, zorder=8,
        )


def _add_craton_row(ax, y_mid, label, spec, colors, row_idx):
    """Draw one craton row using exact data-x (Ma) coordinates and normalized row y."""
    # Scale factors tuned to match Nature's crisp proportions in data-x (0..4180) vs y (0..9.2)
    pw = 158.0   # pluton width in Ma
    ph = 0.78    # pluton height in row units
    ax.text(
        2295, y_mid + 0.02, label,
        ha="right", va="center", fontsize=8.8, color=colors["ink"], zorder=10,
    )

    for idx, (x0, kind, tilt) in enumerate(spec):
        seed = row_idx * 100 + idx
        if kind == "ht":
            _draw_ht_icon(ax, x0, y_mid - 0.22, 118.0, 0.46, colors["ht_green"])
        elif kind == "clastic":
            _draw_clastic_icon(ax, x0, y_mid + 0.26, 162.0, 0.34, colors["clastic_brown"])
        elif kind == "pink":
            _draw_pluton_icon(ax, x0, y_mid + 0.02, pw, ph, colors["pink"], tilt=tilt, seed=seed)
        elif kind == "orange":
            _draw_pluton_icon(ax, x0, y_mid + 0.02, pw, ph, colors["orange"], tilt=tilt, seed=seed)
        elif kind == "blue":
            _draw_pluton_icon(ax, x0, y_mid + 0.02, pw, ph, colors["ttg_blue"], tilt=tilt, seed=seed)


def _build_step_curves():
    """Return digitized (age_ma, count) step curves for all sediments and fine-grained clastics."""
    black_pts = [
        (195, 25500), (210, 22000), (235, 19500), (270, 16500), (300, 18500),
        (335, 20000), (365, 21500), (400, 25000), (435, 23000), (470, 22500),
        (515, 20500), (545, 21500), (575, 16500), (610, 14500), (645, 12800),
        (680, 9200), (710, 5600), (735, 4200), (760, 2900), (795, 1950),
        (830, 1300), (860, 1100), (895, 1150), (930, 1020), (965, 860),
        (995, 650), (1020, 410), (1040, 320), (1065, 480), (1095, 430),
        (1120, 680), (1160, 660), (1195, 610), (1225, 520), (1255, 420),
        (1285, 360), (1315, 310), (1335, 540), (1365, 620), (1395, 720),
        (1425, 760), (1460, 920), (1485, 1650), (1515, 1780), (1550, 1900),
        (1585, 1750), (1620, 1620), (1655, 1150), (1685, 880), (1715, 480),
        (1745, 260), (1775, 310), (1815, 340), (1850, 220), (1880, 260),
        (1910, 310), (1945, 240), (1980, 150), (2015, 240), (2060, 230),
        (2100, 190), (2150, 260), (2200, 160), (2245, 230), (2300, 240),
        (2345, 85), (2425, 52), (2450, 6), (2470, 36), (2515, 34),
        (2545, 54), (2590, 74), (2635, 125), (2675, 260), (2715, 325),
        (2775, 330), (2825, 310), (2875, 210), (2910, 62), (2945, 48),
        (2965, 64), (2995, 34), (3035, 32), (3070, 25), (3135, 14),
        (3185, 7), (3220, 1), (3255, 16), (3390, 16), (3405, 40),
        (3440, 24), (3590, 24), (3595, 1), (4150, 1),
    ]
    red_pts = [
        (195, 5600), (210, 3400), (240, 3250), (265, 3550), (295, 4100),
        (335, 5400), (365, 7100), (395, 8400), (430, 8800), (465, 9100),
        (510, 9900), (545, 9200), (580, 6800), (610, 6100), (645, 4600),
        (680, 3100), (710, 2100), (740, 1450), (775, 1250), (810, 1080),
        (845, 720), (885, 640), (925, 620), (960, 490), (995, 430),
        (1015, 290), (1030, 110), (1048, 220), (1075, 210), (1105, 350),
        (1145, 370), (1185, 350), (1220, 290), (1255, 240), (1290, 175),
        (1308, 12), (1330, 56), (1355, 105), (1385, 215), (1415, 245),
        (1450, 315), (1485, 395), (1515, 475), (1550, 510), (1585, 420),
        (1615, 265), (1650, 290), (1685, 195), (1715, 245), (1750, 220),
        (1785, 250), (1825, 235), (1860, 175), (1895, 165), (1925, 210),
        (1955, 145), (1990, 82), (2035, 80), (2075, 64), (2100, 12),
        (2125, 2), (2155, 165), (2195, 155), (2245, 215), (2300, 220),
        (2345, 45), (2425, 30), (2448, 4), (2468, 2), (2505, 1),
        (2525, 3), (2550, 8), (2590, 22), (2635, 45), (2675, 195),
        (2715, 265), (2775, 260), (2825, 245), (2870, 130), (2910, 32),
        (2945, 24), (2970, 30), (3000, 25), (3045, 28), (3085, 24),
        (3135, 14), (3185, 7), (3220, 1), (3255, 8), (3390, 8),
        (3405, 32), (3440, 24), (3590, 24), (3595, 1), (3800, 1),
        (3805, 30), (3995, 30),
    ]
    bx, by = zip(*black_pts)
    rx, ry = zip(*red_pts)
    return np.array(bx), np.array(by), np.array(rx), np.array(ry)


def _build_mantle_curve():
    """Return smooth cratonic mantle age distribution curve (log10-interpolated)."""
    anchors = np.array([
        (0, 1.25),
        (250, 1.65),
        (500, 2.55),
        (750, 3.10),
        (1000, 6.80),
        (1250, 16.5),
        (1450, 29.0),
        (1650, 24.5),
        (1850, 62.0),
        (2020, 125.0),
        (2180, 96.0),
        (2350, 220.0),
        (2500, 560.0),
        (2610, 840.0),
        (2710, 580.0),
        (2850, 140.0),
        (3000, 13.5),
        (3180, 2.8),
        (3380, 1.35),
        (3650, 1.15),
        (3900, 1.02),
        (4150, 1.0),
    ])
    ax_k = anchors[:, 0]
    ly_k = np.log10(anchors[:, 1])
    interp = PchipInterpolator(ax_k, ly_k)
    x_fine = np.linspace(0, 4150, 420)
    y_fine = 10.0 ** interp(x_fine)
    return x_fine, y_fine


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio matching reference 1610x1327 (1.213) after tight bbox crop
    fig = plt.figure(figsize=(10.55, 8.24), facecolor="#FFFFFF")

    # Panel a: K2O/Na2O half-violins across 0..4000 Ma
    ax_a = fig.add_axes([0.072, 0.728, 0.880, 0.228])
    ax_a.set_facecolor("none")

    y_grid = np.linspace(0.0, 3.0, 240)
    ages = np.arange(0, 4100, 100)
    scale_x = 104.0  # horizontal width scaling in Ma

    for age in ages:
        dens = _generate_half_violin(int(age), y_grid)
        x_curve = age + dens * scale_x
        # Vertical baseline
        ax_a.plot([age, age], [0.0, 3.0], color="#222222", lw=0.72, zorder=2)

        # Lower fill (y <= 1.0) in teal
        mask_lo = y_grid <= 1.0
        y_lo = y_grid[mask_lo]
        x_lo = x_curve[mask_lo]
        if y_lo[-1] < 1.0:
            x_at_1 = float(np.interp(1.0, y_grid, x_curve))
            y_lo = np.append(y_lo, 1.0)
            x_lo = np.append(x_lo, x_at_1)
        ax_a.fill_betweenx(
            y_lo, age, x_lo,
            color=colors["teal"], edgecolor="none", zorder=3,
        )

        # Upper fill (y >= 1.0) in orange
        mask_hi = y_grid >= 1.0
        y_hi = y_grid[mask_hi]
        x_hi = x_curve[mask_hi]
        if y_hi[0] > 1.0:
            x_at_1 = float(np.interp(1.0, y_grid, x_curve))
            y_hi = np.insert(y_hi, 0, 1.0)
            x_hi = np.insert(x_hi, 0, x_at_1)
        ax_a.fill_betweenx(
            y_hi, age, x_hi,
            color=colors["orange"], edgecolor="none", zorder=3,
        )

        # Crisp dark outer contour only where density > tiny threshold
        active = dens > 0.008
        if active.any():
            idx0 = int(np.argmax(active))
            idx1 = len(active) - 1 - int(np.argmax(active[::-1]))
            ys_c = y_grid[idx0:idx1 + 1]
            xs_c = x_curve[idx0:idx1 + 1]
            ax_a.plot(xs_c, ys_c, color="#1F1F1F", lw=0.65, zorder=4)

    # Cratonization period bracket above panel a
    bx0, bx1 = 2345, 3010
    by_bot, by_top = 3.09, 3.22
    ax_a.plot(
        [bx0, bx0, bx1, bx1], [by_bot, by_top, by_top, by_bot],
        color=colors["bracket"], lw=0.85, clip_on=False, zorder=5,
    )
    ax_a.text(
        0.5 * (bx0 + bx1), 3.29, "克拉通化期",
        ha="center", va="bottom", fontsize=10.0, color=colors["ink"], clip_on=False,
    )

    ax_a.set_xlim(0, 4180)
    ax_a.set_ylim(0, 3.0)
    ax_a.set_xticks([0, 1000, 2000, 3000, 4000])
    ax_a.set_xticklabels(["0", "1,000", "2,000", "3,000", "4,000"], fontsize=9.8)
    ax_a.set_yticks([0, 1, 2, 3])
    ax_a.set_yticklabels(["0", "1", "2", "3"], fontsize=9.8)
    ax_a.set_xlabel("年龄 (Ma)", fontsize=10.5, labelpad=6, color=colors["ink"])
    ax_a.set_ylabel(r"$\mathrm{K_2O/Na_2O}$", fontsize=10.8, labelpad=7, color=colors["ink"])
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.tick_params(axis="both", length=4.5, width=0.8, color="#1F1F1F", pad=5)

    # Panel b: Sediment sample step curves + cratonic mantle age distribution
    ax_b = fig.add_axes([0.072, 0.068, 0.880, 0.296])
    ax_b.set_facecolor("none")

    gx, gy = _build_mantle_curve()
    ax_b.fill_between(
        gx, 1.0, gy,
        color=colors["green_area"], edgecolor="none", zorder=1,
    )
    ax_b.plot(gx, gy, color=colors["area_edge"], lw=1.05, zorder=2)

    bx, by, rx, ry = _build_step_curves()
    ax_b.step(bx, by, where="post", color=colors["black_line"], lw=1.1, zorder=3)
    ax_b.step(rx, ry, where="post", color=colors["red_line"], lw=1.1, zorder=4)

    ax_b.text(
        1660, 5.2, "克拉通地幔\n年龄分布",
        ha="center", va="center", fontsize=9.8, color=colors["ink"],
        linespacing=1.25, zorder=5,
    )

    # Inline legend matching reference top-left of panel b
    leg_x0, leg_x1 = 60, 260
    ax_b.plot([leg_x0, leg_x1], [86000, 86000], color=colors["black_line"], lw=1.25, clip_on=False)
    ax_b.text(leg_x1 + 55, 86000, "全部沉积岩", va="center", ha="left", fontsize=9.6, color=colors["ink"], clip_on=False)
    ax_b.plot([leg_x0, leg_x1], [41000, 41000], color=colors["red_line"], lw=1.25, clip_on=False)
    ax_b.text(leg_x1 + 55, 41000, "细粒碎屑岩", va="center", ha="left", fontsize=9.6, color=colors["ink"], clip_on=False)

    ax_b.set_yscale("log")
    ax_b.set_xlim(0, 4180)
    ax_b.set_ylim(1.0, 32000.0)
    ax_b.set_xticks([0, 1000, 2000, 3000, 4000])
    ax_b.set_xticklabels(["0", "1,000", "2,000", "3,000", "4,000"], fontsize=9.8)
    ax_b.set_yticks([1, 10, 100, 1000, 10000])
    ax_b.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}" if v >= 1 else ""))
    ax_b.tick_params(axis="y", which="minor", left=False)
    ax_b.tick_params(axis="both", length=4.5, width=0.8, color="#1F1F1F", pad=5, labelsize=9.8)
    ax_b.set_xlabel("年龄 (Ma)", fontsize=10.5, labelpad=6, color=colors["ink"])
    ax_b.set_ylabel("沉积岩样本量", fontsize=10.5, labelpad=6, color=colors["ink"])
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)

    # Craton schematic overlay aligned on exact same x-axis (0..4180 Ma)
    ax_s = fig.add_axes([0.072, 0.298, 0.880, 0.342])
    ax_s.set_facecolor("none")
    ax_s.set_xlim(0, 4180)
    ax_s.set_ylim(0, 9.2)
    ax_s.axis("off")

    cratons = [
        ("斯拉夫省", [
            (2610, "ht", 0), (2595, "pink", 12), (2630, "orange", -8),
            (2710, "blue", -10), (2825, "blue", 6), (2960, "blue", -6),
            (3105, "blue", 8), (3280, "blue", -5), (3410, "blue", 7),
            (3550, "blue", -6), (3770, "blue", 4),
            (2730, "clastic", 0),
        ]),
        ("苏必利尔省", [
            (2700, "ht", 0), (2610, "pink", 10), (2665, "orange", -8),
            (2785, "blue", -6), (2880, "blue", 8),
            (2790, "clastic", 0),
        ]),
        ("亚马孙克拉通", [
            (2865, "ht", 0), (2785, "pink", 10), (2845, "orange", -8),
            (2935, "blue", -6), (3055, "blue", 6),
        ]),
        ("皮尔巴拉克拉通", [
            (2880, "ht", 0), (2810, "pink", 12), (2885, "orange", -8),
            (3005, "blue", -6), (3135, "blue", 7), (3275, "blue", -5),
            (3030, "clastic", 0),
        ]),
        ("卡累利阿克拉通", [
            (2720, "ht", 0), (2665, "pink", 12), (2735, "orange", -6),
            (2845, "blue", -8), (2955, "blue", 6), (3055, "blue", -6),
            (2785, "clastic", 0),
        ]),
        ("卡普瓦尔克拉通", [
            (2915, "ht", 0), (2815, "orange", 10), (2880, "orange", -8),
            (3000, "blue", -6), (3105, "blue", 8), (3220, "blue", -6),
            (3330, "blue", 6), (3435, "blue", -4),
            (3000, "clastic", 0),
        ]),
        ("达瓦尔克拉通", [
            (2485, "ht", 0), (2475, "orange", 8), (2515, "pink", -10),
            (2635, "blue", -6), (2745, "blue", 6), (2850, "blue", -6),
            (2945, "blue", 5),
            (2635, "clastic", 0),
        ]),
        ("华北克拉通", [
            (2515, "ht", 0), (2415, "pink", 12), (2485, "orange", -8),
            (2595, "blue", -6), (2695, "blue", 7), (2795, "blue", -6),
            (2890, "blue", 6),
            (2605, "clastic", 0),
        ]),
    ]

    row_ys = np.linspace(8.20, 0.55, len(cratons))
    for i, (label, spec) in enumerate(cratons):
        _add_craton_row(ax_s, row_ys[i], label, spec, colors, i)

    # Schematic legend placed cleanly on the right side
    leg_items = [
        ("pink", "过铝质花岗岩"),
        ("orange", "富钾花岗岩"),
        ("ht_green", "高温变质作用"),
        ("ttg_blue", "TTG 岩套"),
        ("clastic_brown", "碎屑沉积作用"),
    ]
    ly_start = 5.65
    ly_step = 0.88
    lx_dot = 3625
    for j, (ckey, ltext) in enumerate(leg_items):
        ly = ly_start - j * ly_step
        ax_s.scatter(
            [lx_dot], [ly],
            s=62, facecolor=colors[ckey], edgecolor="#1F1F1F", linewidth=0.7, zorder=10,
            clip_on=False,
        )
        ax_s.text(
            lx_dot + 85, ly, ltext,
            ha="left", va="center", fontsize=9.6, color=colors["ink"], clip_on=False,
        )

    # Panel labels "a" and "b" (bold lowercase Nature style)
    fig.text(0.008, 0.968, "a", fontsize=14.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.628, "b", fontsize=14.0, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
