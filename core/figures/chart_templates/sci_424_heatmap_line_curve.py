import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Ellipse, Polygon, FancyBboxPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["xtick.major.width"] = 0.7
plt.rcParams["ytick.major.width"] = 0.7
plt.rcParams["xtick.major.size"] = 3.0
plt.rcParams["ytick.major.size"] = 3.0
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"


def _is_recolor_mode():
    return bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())


def _get_colors():
    if _is_recolor_mode():
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        return {
            "blue": pal[0],
            "red": pal[1],
            "orange": pal[2],
            "purple": pal[3],
            "dark": "#222222",
            "blue_fill": pal[0],
            "red_fill": pal[1],
            "atom_s": pal[2],
            "atom_cl": pal[3],
            "atom_c": pal[4],
            "atom_n": pal[5],
            "lobe_pos": pal[2],
            "lobe_neg": pal[0],
            "hm_low": pal[0],
            "hm_mid": "#F4F4F4",
            "hm_high": pal[1],
        }
    return {
        "blue": "#1A70DE",
        "red": "#DE2621",
        "orange": "#F5961A",
        "purple": "#7E349D",
        "dark": "#2C2C2C",
        "blue_fill": "#5E99EB",
        "red_fill": "#F0706C",
        "atom_s": "#F7F052",
        "atom_cl": "#46C83A",
        "atom_c": "#8B6343",
        "atom_n": "#B8C6DF",
        "lobe_pos": "#F5DF3D",
        "lobe_neg": "#34D6E0",
        "hm_low": "#558EE3",
        "hm_mid": "#FFFFFF",
        "hm_high": "#F16767",
    }


def _get_heatmap_cmap(colors):
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    return LinearSegmentedColormap.from_list(
        "raman_bwr",
        ["#4E88E0", "#6297E5", "#9EC0EE", "#F8F8FA", "#F9A5A3", "#EE615E"],
        N=256,
    )


def _gauss(x, mu, sigma, amp=1.0):
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _lorentz(x, mu, gamma, amp=1.0):
    return amp / (1.0 + ((x - mu) / gamma) ** 2)


def _voigt_approx(x, mu, sigma, amp=1.0, eta=0.35):
    return (1 - eta) * _gauss(x, mu, sigma, amp) + eta * _lorentz(x, mu, sigma * 1.15, amp)


def _panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")


def _draw_ball_stick_cluster(ax, cx, cy, scale=1.0, n_cl=0, has_dca=False, colors=None,
                             rows=4, cols=6, tilt=0.38):
    """Draw a clean miniature 3D-projected graphene lattice + adsorbed SCl_x (+ DCA-) cluster."""
    dx = 0.085 * scale
    dy = 0.042 * scale
    c_c = colors["atom_c"]
    c_s = colors["atom_s"]
    c_cl = colors["atom_cl"]
    c_n = colors["atom_n"]

    # Build hexagonal carbon sheet
    nodes = {}
    for r in range(rows):
        for c in range(cols):
            ox = (c - (cols - 1) / 2.0) * dx + (r - (rows - 1) / 2.0) * (dx * tilt)
            oy = (r - (rows - 1) / 2.0) * dy
            nodes[(r, c)] = (cx + ox, cy + oy)

    # Bonds
    for (r, c), (x0, y0) in nodes.items():
        for nr, nc in [(r, c + 1), (r + 1, c)]:
            if (nr, nc) in nodes:
                x1, y1 = nodes[(nr, nc)]
                ax.plot([x0, x1], [y0, y1], color="#6C4B32", lw=0.65 * scale, zorder=3)
        if r + 1 < rows and c - 1 >= 0 and (r + c) % 2 == 0:
            x1, y1 = nodes[(r + 1, c - 1)]
            ax.plot([x0, x1], [y0, y1], color="#6C4B32", lw=0.55 * scale, zorder=3)

    # Carbon atoms
    for (r, c), (x0, y0) in nodes.items():
        ax.add_patch(Circle((x0, y0), 0.017 * scale, facecolor=c_c, edgecolor="#3F2B1D",
                            lw=0.3, zorder=4))

    # Optional DCA- ligand lying slightly above the graphene sheet
    s_y = cy + 0.145 * scale
    s_x = cx + 0.01 * scale
    if has_dca:
        # N - C - N - C - N zig-zag chain
        dca_pts = [
            (cx - 0.13 * scale, cy + 0.08 * scale, c_n, 0.022),
            (cx - 0.07 * scale, cy + 0.11 * scale, c_c, 0.021),
            (cx - 0.01 * scale, cy + 0.085 * scale, c_n, 0.023),
            (cx + 0.06 * scale, cy + 0.115 * scale, c_c, 0.021),
            (cx + 0.13 * scale, cy + 0.085 * scale, c_n, 0.022),
        ]
        for i in range(len(dca_pts) - 1):
            ax.plot([dca_pts[i][0], dca_pts[i + 1][0]],
                    [dca_pts[i][1], dca_pts[i + 1][1]],
                    color="#555555", lw=0.8 * scale, zorder=5)
        for px, py, col, rad in dca_pts:
            ax.add_patch(Circle((px, py), rad * scale, facecolor=col, edgecolor="#333333",
                                lw=0.35, zorder=6))
        s_y = cy + 0.215 * scale

    # S atom + Cl atoms
    cl_configs = {
        0: [],
        1: [(0.085, 0.045)],
        2: [(-0.08, 0.055), (0.085, 0.045)],
        3: [(-0.09, 0.04), (0.09, 0.045), (0.0, 0.105)],
        4: [(-0.095, 0.045), (0.095, 0.045), (-0.045, 0.11), (0.055, 0.105)],
    }
    for ox, oy in cl_configs.get(n_cl, []):
        cl_x = s_x + ox * scale
        cl_y = s_y + oy * scale
        ax.plot([s_x, cl_x], [s_y, cl_y], color="#444444", lw=0.85 * scale, zorder=6)
        ax.add_patch(Circle((cl_x, cl_y), 0.028 * scale, facecolor=c_cl, edgecolor="#22661D",
                            lw=0.35, zorder=7))
    # Central S atom
    ax.add_patch(Circle((s_x, s_y), 0.032 * scale, facecolor=c_s, edgecolor="#8C800F",
                        lw=0.4, zorder=8))


def _draw_charge_density_scene(ax, is_nadca, colors):
    ax.set_xlim(-1.1, 1.1)
    ax.set_ylim(-0.55, 0.72)
    ax.axis("off")

    c_c = colors["atom_c"]
    c_s = colors["atom_s"]
    c_n = colors["atom_n"]
    c_pos = colors["lobe_pos"]
    c_neg = colors["lobe_neg"]

    # Horizontal graphene sheet (side view)
    xs = np.linspace(-0.98, 0.98, 13)
    ax.plot([-1.02, 1.02], [-0.08, -0.08], color="#6C4B32", lw=2.0, zorder=2)
    for i, x0 in enumerate(xs):
        ax.add_patch(Circle((x0, -0.08), 0.036, facecolor=c_c, edgecolor="#3F2B1D", lw=0.4, zorder=3))
        if i % 2 == 1 and i < len(xs) - 1:
            ax.add_patch(Circle((x0 + 0.015, -0.10), 0.025, facecolor="#A17A58", edgecolor="#3F2B1D",
                                lw=0.3, zorder=2.5))

    if is_nadca:
        # Electron depletion (cyan) lobes
        neg_lobes = [
            (-0.18, 0.14, 0.24, 0.28, -20, 0.72),
            (0.18, 0.10, 0.25, 0.26, 25, 0.68),
            (0.02, -0.14, 0.34, 0.14, 0, 0.55),
            (-0.24, -0.08, 0.18, 0.12, 10, 0.52),
            (0.28, -0.08, 0.18, 0.12, -10, 0.50),
            (-0.08, 0.36, 0.20, 0.18, -30, 0.62),
        ]
        for cx, cy, w, h, ang, alp in neg_lobes:
            ax.add_patch(Ellipse((cx, cy), w, h, angle=ang, facecolor=c_neg,
                                 edgecolor="#1A8A96", lw=0.45, alpha=alp, zorder=4))
            ax.add_patch(Ellipse((cx - 0.02 * w, cy + 0.04 * h), w * 0.55, h * 0.55, angle=ang,
                                 facecolor="#C8FCFF", edgecolor="none", alpha=alp * 0.45, zorder=4.2))

        # Electron accumulation (yellow) lobes
        pos_lobes = [
            (0.05, 0.28, 0.34, 0.30, 18, 0.78),
            (-0.15, 0.27, 0.24, 0.22, -15, 0.72),
            (0.24, 0.22, 0.20, 0.22, 22, 0.70),
            (-0.02, 0.06, 0.28, 0.20, 5, 0.74),
            (0.16, 0.42, 0.16, 0.14, -20, 0.65),
        ]
        for cx, cy, w, h, ang, alp in pos_lobes:
            ax.add_patch(Ellipse((cx, cy), w, h, angle=ang, facecolor=c_pos,
                                 edgecolor="#B5A016", lw=0.45, alpha=alp, zorder=5))
            ax.add_patch(Ellipse((cx - 0.03 * w, cy + 0.06 * h), w * 0.52, h * 0.48, angle=ang,
                                 facecolor="#FFF9A6", edgecolor="none", alpha=alp * 0.55, zorder=5.2))

        # DCA- + S* atoms slightly visible inside
        dca_chain = [(-0.22, 0.18, c_n), (-0.10, 0.26, c_c), (0.04, 0.20, c_n),
                     (0.16, 0.26, c_c), (0.28, 0.17, c_n)]
        for i in range(len(dca_chain) - 1):
            ax.plot([dca_chain[i][0], dca_chain[i + 1][0]],
                    [dca_chain[i][1], dca_chain[i + 1][1]], color="#444444", lw=1.0, zorder=5.5)
        for px, py, col in dca_chain:
            ax.add_patch(Circle((px, py), 0.042, facecolor=col, edgecolor="#333333",
                                lw=0.4, alpha=0.85, zorder=5.8))
        ax.add_patch(Circle((0.03, 0.36), 0.055, facecolor=c_s, edgecolor="#8C800F",
                            lw=0.5, alpha=0.9, zorder=6))
        ax.text(0.0, 0.63, "NaDCA 电解液", ha="center", va="center", fontsize=8.8)
        ax.text(0.0, -0.34, r"$\mathrm{DCA^- + S^*}$", ha="center", va="center", fontsize=8.3)
    else:
        # Simpler NaCl + S* charge density
        neg_lobes = [
            (0.0, -0.14, 0.46, 0.16, 0, 0.68),
            (-0.24, -0.04, 0.20, 0.16, 15, 0.58),
            (0.24, -0.04, 0.20, 0.16, -15, 0.58),
            (0.0, 0.04, 0.22, 0.14, 0, 0.65),
        ]
        for cx, cy, w, h, ang, alp in neg_lobes:
            ax.add_patch(Ellipse((cx, cy), w, h, angle=ang, facecolor=c_neg,
                                 edgecolor="#1A8A96", lw=0.45, alpha=alp, zorder=4))
            ax.add_patch(Ellipse((cx, cy + 0.02 * h), w * 0.5, h * 0.5, angle=ang,
                                 facecolor="#C8FCFF", edgecolor="none", alpha=alp * 0.45, zorder=4.2))

        pos_lobes = [
            (0.0, 0.19, 0.38, 0.26, 0, 0.80),
            (-0.14, 0.20, 0.18, 0.20, 20, 0.72),
            (0.14, 0.20, 0.18, 0.20, -20, 0.72),
            (0.0, 0.05, 0.28, 0.16, 0, 0.72),
        ]
        for cx, cy, w, h, ang, alp in pos_lobes:
            ax.add_patch(Ellipse((cx, cy), w, h, angle=ang, facecolor=c_pos,
                                 edgecolor="#B5A016", lw=0.45, alpha=alp, zorder=5))
            ax.add_patch(Ellipse((cx, cy + 0.05 * h), w * 0.52, h * 0.48, angle=ang,
                                 facecolor="#FFF9A6", edgecolor="none", alpha=alp * 0.55, zorder=5.2))
        ax.add_patch(Circle((0.0, 0.18), 0.055, facecolor=c_s, edgecolor="#8C800F",
                            lw=0.5, alpha=0.85, zorder=6))
        ax.text(0.0, 0.55, "NaCl 电解液", ha="center", va="center", fontsize=8.8)
        ax.text(0.0, -0.34, r"$\mathrm{S^*}$", ha="center", va="center", fontsize=8.3)


def build_figure(out_png: Path):
    colors = _get_colors()
    hm_cmap = _get_heatmap_cmap(colors)

    fig = plt.figure(figsize=(11.1, 10.0), dpi=240, facecolor="#FFFFFF")

    # Panel labels (Nature lowercase bold)
    _panel_label(fig, 0.008, 0.992, "a")
    _panel_label(fig, 0.370, 0.992, "b")
    _panel_label(fig, 0.008, 0.618, "c")
    _panel_label(fig, 0.290, 0.618, "d")
    _panel_label(fig, 0.578, 0.618, "e")
    _panel_label(fig, 0.798, 0.618, "f")
    _panel_label(fig, 0.008, 0.285, "g")
    _panel_label(fig, 0.290, 0.285, "h")

    # =========================================================================
    # PANEL a: S K-edge XANES spectra
    # =========================================================================
    ax_a = fig.add_axes([0.045, 0.700, 0.275, 0.275])
    E = np.linspace(2465, 2490, 600)

    def xanes_step(e, e0=2473.5, w=2.0, amp=0.14):
        return amp * 0.5 * (1.0 + np.tanh((e - e0) / w))

    # Top 3 curves (shifted +0.34)
    y_chg800 = (0.34 + xanes_step(E, 2475.0, 2.3, 0.16)
                + _voigt_approx(E, 2472.5, 0.72, 0.11, 0.3)
                + _voigt_approx(E, 2474.1, 0.55, 0.09, 0.3)
                + _voigt_approx(E, 2475.6, 0.62, 0.18, 0.3)
                + _voigt_approx(E, 2478.3, 0.58, 0.56, 0.35)
                + _gauss(E, 2482.6, 0.95, 0.18)
                + _gauss(E, 2486.0, 1.5, 0.02))
    y_chg400 = (0.34 + xanes_step(E, 2474.2, 2.5, 0.15)
                + _voigt_approx(E, 2472.5, 0.70, 0.14, 0.3)
                + _voigt_approx(E, 2474.1, 0.60, 0.06, 0.3)
                + _voigt_approx(E, 2475.6, 0.65, 0.09, 0.3)
                + _voigt_approx(E, 2478.3, 0.62, 0.25, 0.35)
                + _gauss(E, 2482.4, 1.05, 0.06))
    y_dis = (0.34 + xanes_step(E, 2473.8, 2.6, 0.15)
             + _voigt_approx(E, 2472.5, 0.70, 0.17, 0.3)
             + _voigt_approx(E, 2474.1, 0.60, 0.04, 0.3)
             + _voigt_approx(E, 2475.6, 0.68, 0.06, 0.3)
             + _voigt_approx(E, 2478.3, 0.68, 0.14, 0.35)
             + _gauss(E, 2482.2, 1.0, 0.03))

    # Bottom reference curves (baseline ~0.07)
    y_s = (0.07 + _voigt_approx(E, 2472.5, 0.95, 0.12, 0.35)
           + _gauss(E, 2474.8, 1.2, 0.03)
           + _gauss(E, 2480.0, 2.2, 0.015))
    y_na2so3 = (0.07 + _voigt_approx(E, 2478.3, 0.65, 0.15, 0.3)
                + _gauss(E, 2481.3, 1.1, 0.05)
                + _gauss(E, 2483.0, 1.2, 0.035))

    ax_a.plot(E, y_chg800, color=colors["red"], lw=1.15, label=r"充电 800 $\mathrm{mAh\,g^{-1}}$")
    ax_a.plot(E, y_chg400, color=colors["dark"], lw=1.15, label=r"充电 400 $\mathrm{mAh\,g^{-1}}$")
    ax_a.plot(E, y_dis, color=colors["blue"], lw=1.15, label="完全放电")
    ax_a.plot(E, y_s, color=colors["orange"], lw=1.15)
    ax_a.plot(E, y_na2so3, color=colors["purple"], lw=1.15)

    # Vertical dashed guide lines & valence labels
    for xe, y_top, y_lbl, lbl in [
        (2472.5, 0.61, 0.64, r"$\mathrm{S^0}$"),
        (2474.1, 0.56, 0.60, r"$\mathrm{S^{1+}}$"),
        (2475.6, 0.69, 0.73, r"$\mathrm{S^{2+}}$"),
        (2478.3, 1.05, 1.09, r"$\mathrm{S^{4+}}$"),
    ]:
        ax_a.plot([xe, xe], [0.07, y_top], color="#444444", ls=(0, (5, 4)), lw=0.8)
        ax_a.text(xe, y_lbl, lbl, ha="center", va="bottom", fontsize=8.0, color="#111111")

    ax_a.legend(loc="upper left", frameon=False, fontsize=7.6, handlelength=1.4,
                labelspacing=0.3, borderaxespad=0.3)
    # Bottom reference legend
    ax_a.plot([2470.1, 2471.0], [0.005, 0.005], color=colors["orange"], lw=1.3)
    ax_a.text(2471.3, 0.005, "S", fontsize=8.0, va="center", ha="left")
    ax_a.plot([2475.3, 2476.2], [0.005, 0.005], color=colors["purple"], lw=1.3)
    ax_a.text(2476.5, 0.005, r"$\mathrm{Na_2SO_3}$", fontsize=8.0, va="center", ha="left")

    ax_a.text(2489.0, 0.98, r"S $K$ 边", ha="right", va="center", fontsize=8.5)
    ax_a.set_xlim(2465, 2490)
    ax_a.set_ylim(-0.08, 1.22)
    ax_a.set_xticks([2465, 2470, 2475, 2480, 2485, 2490])
    ax_a.set_xticklabels(["2,465", "2,470", "2,475", "2,480", "2,485", "2,490"], fontsize=7.8)
    ax_a.set_yticks([])
    ax_a.set_xlabel("光子能量 (eV)", fontsize=8.8, labelpad=4)
    ax_a.set_ylabel("归一化吸收强度 (a.u.)", fontsize=8.8, labelpad=5)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)

    # =========================================================================
    # PANEL b: Voltage-capacity curve + Operando Raman heatmap
    # =========================================================================
    ax_bv = fig.add_axes([0.408, 0.700, 0.098, 0.275])
    # Charge: y 0 -> 800
    yc = np.linspace(0, 800, 200)
    vc = 3.80 + 0.12 * (yc / 800) ** 0.55 + 0.16 * (yc / 800) ** 1.4
    vc[:12] = np.linspace(3.55, vc[12], 12)
    # Plateau transition at 800
    yt = np.full(25, 800.0)
    vt = np.linspace(vc[-1], 3.77, 25)
    # Discharge: y 800 -> 1600
    yd = np.linspace(800, 1600, 250)
    t = (yd - 800) / 800.0
    vd = 3.77 - 0.18 * t ** 0.7 - 0.14 * np.exp(-((1.0 - t) / 0.10) ** 2)
    vd[-18:] = np.linspace(vd[-18], 2.0, 18)

    ax_bv.plot(vc, yc, color="#111111", lw=1.15)
    ax_bv.plot(vt, yt, color="#111111", lw=1.15)
    ax_bv.plot(vd, yd, color="#111111", lw=1.15)
    ax_bv.axhline(800, color="#777777", ls=(0, (4, 3)), lw=0.75)

    ax_bv.text(3.85, 340, "充电", rotation=90, ha="center", va="center", fontsize=8.0)
    ax_bv.text(3.25, 1180, "放电", rotation=90, ha="center", va="center", fontsize=8.0)

    ax_bv.set_xlim(2.0, 4.2)
    ax_bv.set_ylim(0, 1600)
    ax_bv.set_xticks([2, 3, 4])
    ax_bv.set_xticklabels(["2", "3", "4"], fontsize=7.8)
    ax_bv.set_yticks([0, 400, 800, 1200])
    ax_bv.set_yticklabels(["0", "400", "800", "1,200"], fontsize=7.8)
    ax_bv.set_xlabel("电压 (V)", fontsize=8.8, labelpad=4)
    ax_bv.set_ylabel(r"容量 ($\mathrm{mAh\,g^{-1}}$)", fontsize=8.8, labelpad=3)

    # Heatmap
    ax_bh = fig.add_axes([0.532, 0.700, 0.450, 0.275])
    rs = np.linspace(105, 350, 320)
    cap = np.linspace(0, 1600, 260)
    RS, CAP = np.meshgrid(rs, cap)

    Z = np.zeros_like(RS)
    # Peak 1 around 154 cm^-1 (lower: 0..320, upper: 1280..1600, tilted slightly)
    center1 = 154.0 + 0.004 * (CAP - 200)
    env1_bot = np.exp(-((np.abs(CAP - 60)) / 195.0) ** 2.6)
    env1_top = np.exp(-((np.abs(CAP - 1540)) / 215.0) ** 2.4)
    Z += (env1_bot * 1.15 + env1_top * 0.95) * np.exp(-((RS - center1) / 6.2) ** 2)
    # Slight broadening halo near bottom of 154
    Z += 0.28 * np.exp(-((CAP - 120) / 180.0) ** 2) * np.exp(-((RS - 153.0) / 11.0) ** 2)

    # Peak 2 around 218 cm^-1 (lower: 0..380, upper: 1260..1600, tiny shoulder ~212)
    center2 = 218.0 + 0.002 * (CAP - 200)
    env2_bot = np.exp(-((np.abs(CAP - 75)) / 235.0) ** 2.6)
    env2_top = np.exp(-((np.abs(CAP - 1540)) / 215.0) ** 2.4)
    Z += (env2_bot * 1.12 + env2_top * 0.90) * np.exp(-((RS - center2) / 5.5) ** 2)
    Z += 0.45 * np.exp(-((CAP - 130) / 160.0) ** 2) * np.exp(-((RS - 211.0) / 4.2) ** 2)
    Z += 0.22 * np.exp(-((CAP - 130) / 220.0) ** 2) * np.exp(-((RS - 218.0) / 10.0) ** 2)

    # Peak 3: SCl4 around 287 cm^-1 centered at capacity ~800
    Z += 0.95 * np.exp(-((CAP - 795) / 120.0) ** 2) * np.exp(-((RS - 287.0) / 6.8) ** 2)
    Z += 0.25 * np.exp(-((CAP - 795) / 160.0) ** 2) * np.exp(-((RS - 287.0) / 12.0) ** 2)

    Z = np.clip(Z, 0.0, 1.0)

    ax_bh.imshow(Z, origin="lower", aspect="auto",
                 extent=[rs[0], rs[-1], cap[0], cap[-1]],
                 cmap=hm_cmap, vmin=0.0, vmax=1.0, interpolation="bilinear")
    ax_bh.set_yticks([])
    ax_bh.set_xticks([120, 180, 240, 300])
    ax_bh.set_xticklabels(["120", "180", "240", "300"], fontsize=7.8)
    ax_bh.set_xlabel(r"拉曼位移 ($\mathrm{cm^{-1}}$)", fontsize=8.8, labelpad=4)

    ax_bh.text(158, 690, "S", color="#FFFFFF", fontsize=8.5, ha="center", va="center", fontweight="bold")
    ax_bh.text(217, 670, "S", color="#FFFFFF", fontsize=8.5, ha="center", va="center", fontweight="bold")
    ax_bh.text(287, 1085, r"$\mathrm{SCl_4}$", color="#FFFFFF", fontsize=8.5, ha="center", va="center", fontweight="bold")

    # Inset colorbar on right inside heatmap
    cax = fig.add_axes([0.946, 0.742, 0.011, 0.125])
    cb_grad = np.linspace(0, 1, 256).reshape(-1, 1)
    cax.imshow(cb_grad, origin="lower", aspect="auto", cmap=hm_cmap, vmin=0, vmax=1)
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.6)
    ax_bh.text(333.4, 1005, "高", color="#FFFFFF", fontsize=8.0, ha="center", va="bottom")
    ax_bh.text(333.4, 200, "低", color="#FFFFFF", fontsize=8.0, ha="center", va="top")

    # =========================================================================
    # PANEL c: Voltage curves (NaCl vs NaDCA) + 3 Raman spectra
    # =========================================================================
    ax_cv = fig.add_axes([0.045, 0.365, 0.085, 0.215])
    q_c = np.linspace(0, 800, 150)
    v_nacl = 4.18 + 0.23 * (1.0 - np.exp(-q_c / 210.0)) - 0.018 * (q_c / 800.0) ** 2
    v_nacl[:5] = np.linspace(3.70, v_nacl[5], 5)
    v_nadca = 3.90 + 0.145 * (q_c / 800.0) ** 0.55
    v_nadca[:4] = np.linspace(3.70, v_nadca[4], 4)

    ax_cv.plot(q_c, v_nacl, color=colors["blue"], lw=1.2)
    ax_cv.plot(q_c, v_nadca, color=colors["red"], lw=1.2)
    ax_cv.text(65, 4.46, "NaCl\n电解液", fontsize=7.6, color="#111111", va="bottom")
    ax_cv.text(65, 4.12, "NaDCA\n电解液", fontsize=7.6, color="#111111", va="bottom")

    ax_cv.set_xlim(0, 810)
    ax_cv.set_ylim(3.7, 4.6)
    ax_cv.set_xticks([0, 400, 800])
    ax_cv.set_xticklabels(["0", "400", "800"], fontsize=7.5)
    ax_cv.set_yticks([3.8, 4.0, 4.2, 4.4, 4.6])
    ax_cv.set_yticklabels(["3.8", "4.0", "4.2", "4.4", "4.6"], fontsize=7.5)
    ax_cv.set_xlabel(r"容量 ($\mathrm{mAh\,g^{-1}}$)", fontsize=8.2, labelpad=4)
    ax_cv.set_ylabel("电压 (V)", fontsize=8.8, labelpad=4)
    ax_cv.spines["right"].set_visible(False)

    ax_cv_top = ax_cv.twiny()
    ax_cv_top.set_xlim(0, 2.025)
    ax_cv_top.set_xticks([0, 1, 2])
    ax_cv_top.set_xticklabels(["0", "1", "2"], fontsize=7.5)
    ax_cv_top.set_xlabel(r"面容量 ($\mathrm{mAh\,cm^{-2}}$)", fontsize=8.2, labelpad=5)
    ax_cv_top.spines["right"].set_visible(False)
    ax_cv_top.spines["bottom"].set_visible(False)

    # 3 stacked Raman spectra
    ax_cr = fig.add_axes([0.148, 0.365, 0.118, 0.215])
    rs_c = np.linspace(110, 330, 300)
    rng = np.random.default_rng(42)
    noise = lambda s: rng.normal(0, s, rs_c.shape)

    r_top = 2.05 + _voigt_approx(rs_c, 160, 3.0, 0.50, 0.3) + _voigt_approx(rs_c, 222, 2.6, 0.72, 0.3) + noise(0.004)
    r_mid = 1.05 + _voigt_approx(rs_c, 286, 4.2, 0.16, 0.3) + noise(0.006)
    r_bot = 0.08 + _voigt_approx(rs_c, 155, 3.2, 0.58, 0.3) + _voigt_approx(rs_c, 222, 3.0, 0.65, 0.3) + _gauss(rs_c, 250, 5.0, 0.05) + noise(0.005)

    ax_cr.plot(rs_c, r_top, color=colors["blue"], lw=1.05)
    ax_cr.plot(rs_c, r_mid, color=colors["red"], lw=1.05)
    ax_cr.plot(rs_c, r_bot, color=colors["dark"], lw=1.05)

    ax_cr.text(192, 2.75, "S", fontsize=8.2, ha="center", va="center")
    ax_cr.plot([183, 163], [2.72, 2.57], color="#444444", lw=0.6)
    ax_cr.plot([201, 218], [2.72, 2.65], color="#444444", lw=0.6)
    ax_cr.text(286, 1.38, r"$\mathrm{SCl_4}$", fontsize=8.0, ha="center", va="center")
    ax_cr.text(282, 0.35, "原始样品", fontsize=7.6, ha="center", va="center")

    ax_cr.set_xlim(105, 335)
    ax_cr.set_ylim(-0.08, 3.0)
    ax_cr.set_xticks([160, 240, 320])
    ax_cr.set_xticklabels(["160", "240", "320"], fontsize=7.5)
    ax_cr.set_yticks([])
    ax_cr.set_xlabel(r"拉曼位移 ($\mathrm{cm^{-1}}$)", fontsize=8.2, labelpad=4)
    for sp in ["top", "right", "left"]:
        ax_cr.spines[sp].set_visible(False)

    # =========================================================================
    # PANEL d: S 2p XPS spectra
    # =========================================================================
    ax_d = fig.add_axes([0.320, 0.365, 0.218, 0.215])
    be = np.linspace(158.0, 174.0, 320)
    be_pts = np.linspace(158.2, 173.8, 72)

    def xps_spectrum(x, a_s0, a_s4, offset, noise_scale=0.0):
        p_s0_a = _voigt_approx(x, 163.2, 0.62, a_s0, 0.25)
        p_s0_b = _voigt_approx(x, 164.4, 0.65, a_s0 * 0.52, 0.25)
        p_s4_a = _voigt_approx(x, 168.5, 0.78, a_s4, 0.28)
        p_s4_b = _voigt_approx(x, 169.7, 0.80, a_s4 * 0.52, 0.28)
        base = offset + 0.03 * (x - 158.0) / 16.0
        env = base + p_s0_a + p_s0_b + p_s4_a + p_s4_b
        if noise_scale > 0:
            env = env + rng.normal(0, noise_scale, x.shape)
        return base, env, (p_s0_a, p_s0_b), (p_s4_a, p_s4_b)

    specs_d = [
        (0.08, 0.90, 0.03, "初始制备"),
        (1.18, 0.42, 0.40, "充电态"),
        (2.26, 0.62, 0.14, "放电态"),
    ]
    for off, a0, a4, lbl in specs_d:
        base, env, (s0a, s0b), (s4a, s4b) = xps_spectrum(be, a0, a4, off, 0.0)
        _, pts_y, _, _ = xps_spectrum(be_pts, a0, a4, off, 0.018)
        ax_d.fill_between(be, base, base + s0a, color=colors["blue_fill"], alpha=0.58, lw=0)
        ax_d.fill_between(be, base, base + s0b, color=colors["blue_fill"], alpha=0.58, lw=0)
        ax_d.plot(be, base + s0a, color=colors["blue"], lw=0.65)
        ax_d.plot(be, base + s0b, color=colors["blue"], lw=0.65)

        if a4 > 0.06:
            ax_d.fill_between(be, base, base + s4a, color=colors["red_fill"], alpha=0.55, lw=0)
            ax_d.fill_between(be, base, base + s4b, color=colors["red_fill"], alpha=0.55, lw=0)
            ax_d.plot(be, base + s4a, color=colors["red"], lw=0.65)
            ax_d.plot(be, base + s4b, color=colors["red"], lw=0.65)

        ax_d.plot(be, env, color="#3A3A3A", lw=0.85, zorder=4)
        ax_d.plot(be, base, color="#4A4A4A", lw=0.5, zorder=3)
        ax_d.scatter(be_pts, pts_y, s=8.5, facecolor="none", edgecolor="#6E6E6E", lw=0.55, zorder=5)
        ax_d.text(173.6, off + 0.56, lbl, ha="left", va="center", fontsize=8.0, color="#111111")

    ax_d.plot([168.5, 168.5], [0.10, 2.62], color="#444444", ls=(0, (4, 3)), lw=0.75, zorder=6)
    ax_d.plot([163.2, 163.2], [0.10, 3.04], color="#444444", ls=(0, (4, 3)), lw=0.75, zorder=6)
    ax_d.text(168.5, 2.66, r"$\mathrm{S^{4+}}$", ha="center", va="bottom", fontsize=8.0)
    ax_d.text(163.2, 3.08, r"$\mathrm{S^0}$", ha="center", va="bottom", fontsize=8.0)
    ax_d.text(158.3, 2.82, "S 2p", ha="right", va="center", fontsize=8.5)

    ax_d.set_xlim(174.0, 158.0)
    ax_d.set_ylim(-0.08, 3.38)
    ax_d.set_xticks([174, 171, 168, 165, 162, 159])
    ax_d.set_xticklabels(["174", "171", "168", "165", "162", "159"], fontsize=7.5)
    ax_d.set_yticks([])
    ax_d.set_xlabel("结合能 (eV)", fontsize=8.8, labelpad=4)
    for sp in ["top", "right", "left"]:
        ax_d.spines[sp].set_visible(False)

    # =========================================================================
    # PANEL e: 5 stacked LC-MS chromatograms
    # =========================================================================
    e_left, e_bot, e_w, e_h_total = 0.612, 0.365, 0.148, 0.215
    e_gap = 0.008
    e_sub_h = (e_h_total - 4 * e_gap) / 5.0
    t_lc = np.linspace(6.78, 7.62, 320)

    def lc_peak(t, t0=7.19, amp=1.8):
        # Asymmetric sharp-right-drop chromatographic peak
        rise = np.exp(-((t - t0) / 0.042) ** 2) * (t <= t0)
        fall = np.exp(-((t - t0) / 0.009) ** 2) * (t > t0)
        noise_p = 1.0 + 0.06 * np.sin(220 * t) * np.exp(-((t - 7.16) / 0.04) ** 2)
        return np.clip(amp * (rise + fall) * noise_p, 0, None)

    e_specs = [
        ("原始样品", colors["blue"], 0.015),
        ("第10次充电", colors["red"], 1.80),
        ("第10次放电", colors["blue"], 0.22),
        ("第100次充电", colors["red"], 1.82),
        ("第100次放电", colors["blue"], 0.025),
    ]
    for i, (lbl, col, amp) in enumerate(e_specs):
        ax_e = fig.add_axes([e_left, e_bot + i * (e_sub_h + e_gap), e_w, e_sub_h])
        y = lc_peak(t_lc, 7.19, amp)
        ax_e.plot(t_lc, y, color=col, lw=1.0)
        ax_e.set_xlim(6.8, 7.6)
        ax_e.set_ylim(-0.15, 2.25)
        ax_e.set_yticks([0, 2])
        ax_e.set_yticklabels(["0", "2"], fontsize=7.2)
        ax_e.spines["top"].set_visible(False)
        ax_e.spines["right"].set_visible(False)
        if i == 0:
            ax_e.set_xticks([6.8, 7.0, 7.2, 7.4, 7.6])
            ax_e.set_xticklabels(["6.8", "7.0", "7.2", "7.4", "7.6"], fontsize=7.5)
            ax_e.set_xlabel("时间 (min)", fontsize=8.8, labelpad=4)
        else:
            ax_e.set_xticks([6.8, 7.0, 7.2, 7.4, 7.6])
            ax_e.set_xticklabels([])
        ax_e.text(7.58, 1.38, lbl, ha="right", va="center", fontsize=7.2, color="#111111")
        if i == 4:
            ax_e.text(6.80, 2.42, r"$\times 10^7$", ha="left", va="bottom", fontsize=7.2)
        if i == 2:
            ax_e.set_ylabel("强度 (cps)", fontsize=8.8, labelpad=6)

    # =========================================================================
    # PANEL f: 4 stacked mass spectra (m/z = 136.8781)
    # =========================================================================
    f_left, f_bot, f_w, f_h_total = 0.832, 0.365, 0.150, 0.215
    f_gap = 0.010
    f_sub_h = (f_h_total - 3 * f_gap) / 4.0
    f_specs = [
        (colors["red"], 1.72),
        (colors["blue"], 0.26),
        (colors["red"], 1.92),
        (colors["blue"], 0.14),
    ]
    mz0 = 136.8781
    for i, (col, amp) in enumerate(f_specs):
        ax_f = fig.add_axes([f_left, f_bot + i * (f_sub_h + f_gap), f_w, f_sub_h])
        ax_f.plot([136.5, 137.22], [0, 0], color="#444444", lw=0.6)
        ax_f.plot([mz0, mz0], [0, amp], color=col, lw=1.2)
        ax_f.set_xlim(136.5, 137.22)
        ax_f.set_ylim(-0.15, 2.25)
        ax_f.set_yticks([0, 2])
        ax_f.set_yticklabels(["0", "2"], fontsize=7.2)
        ax_f.spines["top"].set_visible(False)
        ax_f.spines["right"].set_visible(False)
        if i == 0:
            ax_f.set_xticks([136.6, 136.8, 137.0, 137.2])
            ax_f.set_xticklabels(["136.6", "136.8", "137.0", "137.2"], fontsize=7.3)
            ax_f.set_xlabel(r"$m/z$", fontsize=8.8, labelpad=4)
        else:
            ax_f.set_xticks([136.6, 136.8, 137.0, 137.2])
            ax_f.set_xticklabels([])
        if i == 3:
            ax_f.text(136.50, 2.42, r"$\times 10^7$", ha="left", va="bottom", fontsize=7.2)
        if i == 2:
            ax_f.text(136.90, 1.85, r"$m/z = 136.8781$", ha="left", va="center", fontsize=7.4)
            # Draw SCl3+ Lewis structure on the left
            sx, sy = 136.70, 1.15
            ax_f.plot([sx - 0.08, sx - 0.025], [sy + 0.35, sy + 0.08], color="#222222", lw=0.8)
            ax_f.plot([sx + 0.025, sx + 0.08], [sy + 0.08, sy + 0.35], color="#222222", lw=0.8)
            ax_f.plot([sx, sx], [sy - 0.15, sy - 0.65], color="#222222", lw=0.8)
            ax_f.text(sx, sy + 0.02, r"$\mathrm{S^+}$", ha="center", va="center", fontsize=7.3)
            ax_f.text(sx - 0.11, sy + 0.45, "Cl", ha="center", va="center", fontsize=7.0)
            ax_f.text(sx + 0.11, sy + 0.45, "Cl", ha="center", va="center", fontsize=7.0)
            ax_f.text(sx, sy - 0.85, "Cl", ha="center", va="center", fontsize=7.0)
    fig.text(0.800, 0.472, "强度 (cps)", rotation=90, ha="center", va="center", fontsize=8.8)

    # =========================================================================
    # PANEL g: Charge density difference schematics
    # =========================================================================
    ax_g1 = fig.add_axes([0.042, 0.145, 0.220, 0.125])
    _draw_charge_density_scene(ax_g1, is_nadca=True, colors=colors)
    ax_g2 = fig.add_axes([0.042, 0.015, 0.220, 0.125])
    _draw_charge_density_scene(ax_g2, is_nadca=False, colors=colors)

    # =========================================================================
    # PANEL h: Gibbs free energy reaction pathway
    # =========================================================================
    ax_h = fig.add_axes([0.330, 0.042, 0.652, 0.232])

    steps_x = np.arange(6)
    e_nacl = [0.0, -0.85, 1.05, 3.03, 7.44, 11.12]
    e_nadca = [0.0, -1.08, 0.66, 2.18, 5.84, 9.17]
    d_nacl = ["-0.85", "1.90", "1.98", "4.41", "3.68"]
    d_nadca = ["-1.08", "1.74", "1.52", "3.66", "3.33"]
    lbl_nacl = ["S", r"$\mathrm{S^*}$", r"$\mathrm{SCl^*}$", r"$\mathrm{SCl_2^*}$",
                r"$\mathrm{SCl_3^*}$", r"$\mathrm{SCl_4^*}$"]
    lbl_nadca = ["", r"$\mathrm{DCA^- + S^*}$", r"$\mathrm{DCA^- + SCl^*}$",
                 r"$\mathrm{DCA^- + SCl_2^*}$", r"$\mathrm{DCA^- + SCl_3^*}$",
                 r"$\mathrm{DCA^- + SCl_4^*}$"]

    bar_hw = 0.34
    for i in range(6):
        # Horizontal state bars
        ax_h.plot([steps_x[i] - bar_hw, steps_x[i] + bar_hw], [e_nacl[i], e_nacl[i]],
                  color=colors["blue"], lw=1.7, zorder=4)
        ax_h.plot([steps_x[i] - bar_hw, steps_x[i] + bar_hw], [e_nadca[i], e_nadca[i]],
                  color=colors["red"], lw=1.7, zorder=4)
        # Dashed connectors
        if i < 5:
            ax_h.plot([steps_x[i] + bar_hw, steps_x[i + 1] - bar_hw], [e_nacl[i], e_nacl[i + 1]],
                      color=colors["blue"], ls=(0, (3, 2.5)), lw=0.9, zorder=3)
            ax_h.plot([steps_x[i] + bar_hw, steps_x[i + 1] - bar_hw], [e_nadca[i], e_nadca[i + 1]],
                      color=colors["red"], ls=(0, (3, 2.5)), lw=0.9, zorder=3)

    # Energy difference numbers in the gaps (placed with generous clearance)
    gap_cfg = [
        (0.5, 0.9, -2.1),
        (1.5, 1.35, -1.75),
        (2.5, 3.05, 0.15),
        (3.5, 6.25, 3.05),
        (4.5, 10.25, 6.75),
    ]
    for i, (xm, y_hi, y_lo) in enumerate(gap_cfg):
        ax_h.text(xm, y_hi, d_nacl[i], ha="center", va="center", fontsize=7.6, color="#111111")
        ax_h.text(xm, y_lo, d_nadca[i], ha="center", va="center", fontsize=7.6, color="#111111")

    # Step chemical state labels
    ax_h.text(0.0, -1.9, "S", ha="center", va="center", fontsize=8.0)
    for i in range(1, 6):
        ax_h.text(steps_x[i], e_nacl[i] + 1.05, lbl_nacl[i], ha="center", va="center", fontsize=7.6)
        ax_h.text(steps_x[i], e_nadca[i] - 1.35, lbl_nadca[i], ha="center", va="center", fontsize=7.6)

    # Legend top-left
    ax_h.plot([-0.30, -0.04], [16.5, 16.5], color=colors["blue"], lw=1.6)
    ax_h.text(0.05, 16.5, "NaCl 电解液", va="center", ha="left", fontsize=8.0)
    ax_h.plot([-0.30, -0.04], [13.0, 13.0], color=colors["red"], lw=1.6)
    ax_h.text(0.05, 13.0, "NaDCA 电解液", va="center", ha="left", fontsize=8.0)

    # Atom legend bottom-left
    leg_atoms = [("S", colors["atom_s"], "#8C800F"),
                 ("Cl", colors["atom_cl"], "#22661D"),
                 ("C", colors["atom_c"], "#3F2B1D"),
                 ("N", colors["atom_n"], "#4A5A78")]
    ax_aleg = fig.add_axes([0.336, 0.048, 0.122, 0.022], zorder=12)
    ax_aleg.set_xlim(0, 4.35); ax_aleg.set_ylim(-0.5, 0.5); ax_aleg.set_aspect("equal"); ax_aleg.axis("off")
    for idx, (aname, acol, aedge) in enumerate(leg_atoms):
        ax_aleg.add_patch(Circle((idx * 1.08 + 0.16, 0.0), 0.15, facecolor=acol, edgecolor=aedge, lw=0.45))
        ax_aleg.text(idx * 1.08 + 0.39, 0.0, aname, va="center", ha="left", fontsize=7.6)

    ax_h.set_xlim(-0.50, 5.45)
    ax_h.set_ylim(-12.2, 19.6)
    ax_h.set_xticks([])
    ax_h.set_yticks([-12, -6, 0, 6, 12, 18])
    ax_h.set_yticklabels(["−12", "−6", "0", "6", "12", "18"], fontsize=7.8)
    ax_h.set_xlabel("反应路径", fontsize=8.8, labelpad=6)
    ax_h.set_ylabel("吉布斯自由能 (eV)", fontsize=8.8, labelpad=4)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)

    # Draw miniature ball-and-stick models using explicit figure-fraction mapping
    # from finalized ax_h limits so insets stay strictly inside the panel bounds.
    h_pos = ax_h.get_position()
    hx0, hx1 = ax_h.get_xlim()
    hy0, hy1 = ax_h.get_ylim()

    def _data_to_fig(data_x, data_y):
        fx = h_pos.x0 + (data_x - hx0) / (hx1 - hx0) * h_pos.width
        fy = h_pos.y0 + (data_y - hy0) / (hy1 - hy0) * h_pos.height
        return fx, fy

    def add_cluster_inset(data_x, data_y, w_in, h_in, n_cl, has_dca):
        fx, fy = _data_to_fig(data_x, data_y)
        ix = fx - w_in / 2.0
        iy = fy - h_in / 2.0
        iax = fig.add_axes([ix, iy, w_in, h_in], zorder=10)
        iax.set_xlim(-0.34, 0.34)
        iax.set_ylim(-0.18, 0.38)
        iax.set_aspect("equal")
        iax.axis("off")
        _draw_ball_stick_cluster(iax, 0.0, -0.02, scale=1.0, n_cl=n_cl, has_dca=has_dca, colors=colors)

    # Lone S atom above step 0
    s0_fx, s0_fy = _data_to_fig(0.0, 1.85)
    ax_s0 = fig.add_axes([s0_fx - 0.013, s0_fy - 0.013, 0.026, 0.026], zorder=10)
    ax_s0.set_xlim(-1, 1); ax_s0.set_ylim(-1, 1); ax_s0.set_aspect("equal"); ax_s0.axis("off")
    ax_s0.add_patch(Circle((0, 0), 0.30, facecolor=colors["atom_s"], edgecolor="#8C800F", lw=0.45))

    # Above bars (NaCl: S*, SCl*, SCl2*, SCl3*, SCl4*)
    for i in range(1, 6):
        add_cluster_inset(steps_x[i], e_nacl[i] + 5.10, 0.064, 0.052, n_cl=i - 1, has_dca=False)
    # Below bars (NaDCA: DCA- + S*, ..., DCA- + SCl4*)
    for i in range(1, 6):
        add_cluster_inset(steps_x[i], e_nadca[i] - 5.95, 0.068, 0.056, n_cl=i - 1, has_dca=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
