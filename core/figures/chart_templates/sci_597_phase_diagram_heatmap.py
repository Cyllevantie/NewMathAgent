import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.path import Path as MplPath
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _get_theme():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
    else:
        pal = None

    if cmap_name:
        cmap_main = plt.get_cmap(cmap_name).copy()
        cmap_zoom = plt.get_cmap(cmap_name).copy()
    else:
        # Exact Nature Fig. 1 inferno-inspired colormap with creamy-yellow top end
        stops = [
            (0.00, "#020105"),
            (0.14, "#1C0C42"),
            (0.30, "#4F126B"),
            (0.46, "#83216A"),
            (0.60, "#B73754"),
            (0.74, "#E15C2F"),
            (0.86, "#F79622"),
            (0.95, "#FCDA56"),
            (1.00, "#FCF59A"),
        ]
        cmap_main = mcolors.LinearSegmentedColormap.from_list("nma_inferno", stops, N=512)
        stops_zoom = [
            (0.00, "#020105"),
            (0.12, "#1A0A3E"),
            (0.28, "#4E126C"),
            (0.46, "#8C2569"),
            (0.62, "#C43E4B"),
            (0.76, "#EB6A27"),
            (0.88, "#F8AD2C"),
            (0.96, "#FCE468"),
            (1.00, "#FCF6A2"),
        ]
        cmap_zoom = mcolors.LinearSegmentedColormap.from_list("nma_inferno_z", stops_zoom, N=512)

    cmap_main.set_bad("#FFFFFF")
    cmap_zoom.set_bad("#FFFFFF")
    # Over-range white masking for d4 saturated spots
    cmap_d4 = cmap_main.copy()
    cmap_d4.set_over("#FFFFFF")
    cmap_d4.set_bad("#FFFFFF")

    colors = {
        "atom_core": pal[0] if pal else "#2F6696",
        "atom_top": pal[1] if pal else "#7CB7DC",
        "atom_light": pal[2] if pal else "#C7E2F4",
        "bond": pal[0] if pal else "#295A85",
        "moire": pal[1] if pal else "#216FA6",
        "band_up": pal[0] if pal else "#9F70A1",
        "band_dn": pal[1] if pal else "#3D7DB9",
        "plate_top": "#CFD3D7",
        "plate_side": "#A9AEB5",
        "plate_edge": "#7E838B",
        "cmap_main": cmap_main,
        "cmap_zoom": cmap_zoom,
        "cmap_d4": cmap_d4,
        "is_recolored": bool(use_pal or cmap_name),
    }
    return colors


def _draw_panel_a(ax, th):
    """3D isometric dual-gated twisted bilayer device schematic."""
    ax.set_xlim(-1.42, 1.38)
    ax.set_ylim(-1.12, 1.12)
    ax.set_aspect("equal")
    ax.axis("off")

    def iso(u, v, w):
        return 0.72 * u + 0.56 * v, -0.52 * u + 0.44 * v + 1.00 * w

    def draw_plate(w_bot, w_top, u0=-1.04, u1=1.04, v0=-0.46, v1=0.46, zord=2):
        # Top face
        top = np.array([iso(u0, v0, w_top), iso(u1, v0, w_top), iso(u1, v1, w_top), iso(u0, v1, w_top)])
        # Front-left face (u = u0)
        fl = np.array([iso(u0, v0, w_bot), iso(u0, v1, w_bot), iso(u0, v1, w_top), iso(u0, v0, w_top)])
        # Front-right face (v = v0)
        fr = np.array([iso(u0, v0, w_bot), iso(u1, v0, w_bot), iso(u1, v0, w_top), iso(u0, v0, w_top)])
        # Back-right face (u = u1)
        br = np.array([iso(u1, v0, w_bot), iso(u1, v1, w_bot), iso(u1, v1, w_top), iso(u1, v0, w_top)])

        ax.add_patch(mpatches.Polygon(fl, closed=True, facecolor="#9DA2A9", edgecolor="#6F747C", lw=0.45, zorder=zord))
        ax.add_patch(mpatches.Polygon(fr, closed=True, facecolor="#AEB3B9", edgecolor="#6F747C", lw=0.45, zorder=zord))
        ax.add_patch(mpatches.Polygon(br, closed=True, facecolor="#92979E", edgecolor="#6F747C", lw=0.45, zorder=zord))
        ax.add_patch(mpatches.Polygon(top, closed=True, facecolor=th["plate_top"], edgecolor="#7E838B", lw=0.45, zorder=zord + 0.1))

    # Bottom gate plate
    draw_plate(-0.74, -0.60, zord=1)

    # Bilayer atomic crystal (depth-sorted)
    atoms = []
    # Two trilayers stacked vertically (chalcogen - metal - chalcogen)
    nu, nv = 22, 7
    us = np.linspace(-1.12, 1.12, nu)
    vs = np.linspace(-0.27, 0.27, nv)
    bond_segs = []
    for layer_idx, w_base in enumerate((-0.075, 0.075)):
        du_shift = 0.032 if layer_idx == 1 else 0.0
        dv_shift = 0.022 if layer_idx == 1 else 0.0
        for iu, u0 in enumerate(us):
            for iv, v0 in enumerate(vs):
                u = u0 + du_shift + (0.042 if (iv % 2 == 1) else 0.0)
                v = v0 + dv_shift
                ang = 0.045 if layer_idx == 1 else -0.045
                ut = u * np.cos(ang) - v * np.sin(ang)
                vt = u * np.sin(ang) + v * np.cos(ang)
                if abs(ut) > 1.14 or abs(vt) > 0.30:
                    continue
                pm = iso(ut, vt, w_base)
                atoms.append((vt - 0.02 * ut, pm[0], pm[1], 0.036, th["atom_core"], True))
                for dw, col, is_hi in ((0.058, th["atom_top"], True), (-0.058, th["atom_light"], False)):
                    uc = ut + 0.038
                    vc = vt + 0.025
                    pc = iso(uc, vc, w_base + dw)
                    atoms.append((vc - 0.02 * uc + 0.002, pc[0], pc[1], 0.029, col, is_hi))
                    bond_segs.append([(pm[0], pm[1]), (pc[0], pc[1])])

    # Draw bonds behind/within layers
    ax.add_collection(LineCollection(bond_segs, colors=th["bond"], linewidths=0.35, alpha=0.55, zorder=2.4))

    # Depth-sort atoms: larger v is further back -> draw first
    atoms.sort(key=lambda t: (-t[0], t[2]))
    for idx, (_, x, y, r, col, is_hi) in enumerate(atoms):
        z = 2.5 + idx * 1e-4
        c = mpatches.Circle((x, y), radius=r, facecolor=col, edgecolor="#1E3F5E", linewidth=0.22, zorder=z)
        ax.add_patch(c)
        if is_hi:
            h = mpatches.Circle((x - r * 0.28, y + r * 0.28), radius=r * 0.30, facecolor="#FFFFFF", edgecolor="none", alpha=0.62, zorder=z + 1e-5)
            ax.add_patch(h)

    # Top gate plate
    draw_plate(0.60, 0.74, zord=5)

    # Labels on plates (tilted along u axis ~ -35 deg)
    p_top_lbl = iso(0.62, -0.04, 0.745)
    ax.text(p_top_lbl[0], p_top_lbl[1], "石墨电极", fontsize=6.8, color="#2C2F33",
            rotation=37.5, ha="center", va="center", zorder=8)
    p_bot_lbl = iso(0.70, -0.18, -0.605)
    ax.text(p_bot_lbl[0], p_bot_lbl[1], "石墨电极", fontsize=6.8, color="#2C2F33",
            rotation=37.5, ha="center", va="center", zorder=8)
    # Bilayer label
    p_mat = iso(1.16, 0.28, 0.04)
    ax.text(p_mat[0] + 0.05, p_mat[1] - 0.02, "转角双层膜", fontsize=6.6, color="#1D1F22",
            ha="left", va="center", zorder=8)

    # Top-left voltage sources V_TG and V_BG
    line_kw = dict(color="#1A1A1A", lw=0.85, zorder=9, solid_capstyle="round")
    # Common wire to bilayer left edge
    p_mid_l = iso(-1.05, 0.05, 0.0)
    p_top_l = iso(-0.88, -0.18, 0.67)
    p_bot_l = iso(-0.92, -0.22, -0.67)
    # Common node at left
    cx = -1.16
    # V_TG loop
    ax.plot([p_top_l[0], -1.04, -1.04, cx], [p_top_l[1], p_top_l[1] + 0.14, 0.77, 0.77], **line_kw)
    ax.plot([cx, cx], [0.77, 0.63], **line_kw)
    # battery symbol V_TG (long top, short bottom)
    ax.plot([cx - 0.075, cx + 0.075], [0.63, 0.63], color="#1A1A1A", lw=0.85, zorder=9)
    ax.plot([cx - 0.038, cx + 0.038], [0.57, 0.57], color="#1A1A1A", lw=1.25, zorder=9)
    ax.plot([cx, cx, -1.04], [0.57, 0.34, 0.34], **line_kw)
    ax.text(cx - 0.095, 0.61, r"$V_{\mathrm{TG}}$", fontsize=7.0, ha="right", va="center", zorder=10)

    # V_BG loop
    ax.plot([cx, cx], [0.34, 0.28], **line_kw)
    ax.plot([cx - 0.075, cx + 0.075], [0.28, 0.28], color="#1A1A1A", lw=0.85, zorder=9)
    ax.plot([cx - 0.038, cx + 0.038], [0.22, 0.22], color="#1A1A1A", lw=1.25, zorder=9)
    ax.plot([cx, cx, p_bot_l[0]], [0.22, -0.10, p_bot_l[1] + 0.24], **line_kw)
    ax.plot([-1.04, p_mid_l[0]], [0.34, p_mid_l[1] + 0.06], **line_kw)
    ax.add_patch(mpatches.Circle((p_mid_l[0], p_mid_l[1] + 0.06), 0.025, facecolor="#1A1A1A", zorder=10))
    ax.add_patch(mpatches.Circle((cx, 0.34), 0.018, facecolor="#1A1A1A", zorder=10))
    ax.text(cx - 0.095, 0.26, r"$V_{\mathrm{BG}}$", fontsize=7.0, ha="right", va="center", zorder=10)

    # Ground symbol on left
    ax.plot([-1.04, -1.04], [0.34, 0.25], **line_kw)
    # Voltmeter V on front-left side of crystal
    p_v1 = iso(-0.42, -0.28, -0.02)
    p_v2 = iso(0.10, -0.28, -0.02)
    vx, vy = -0.92, -0.58
    ax.add_patch(mpatches.Circle((vx, vy), 0.115, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.85, zorder=9))
    ax.text(vx, vy - 0.005, "V", fontsize=7.2, ha="center", va="center", zorder=10)
    ax.plot([p_v1[0], vx + 0.055], [p_v1[1], vy + 0.10], **line_kw)
    ax.plot([p_v2[0], vx + 0.105], [p_v2[1], vy - 0.05], **line_kw)
    ax.add_patch(mpatches.Circle(p_v1, 0.026, facecolor="#1A1A1A", zorder=10))
    ax.add_patch(mpatches.Circle(p_v2, 0.026, facecolor="#1A1A1A", zorder=10))

    # AC current source ~ on bottom-right side
    p_ac = iso(0.84, -0.28, -0.02)
    ax_c, ay_c = 0.80, -0.66
    ax.plot([p_ac[0], ax_c, ax_c], [p_ac[1], p_ac[1] - 0.08, ay_c + 0.115], **line_kw)
    ax.add_patch(mpatches.Circle(p_ac, 0.026, facecolor="#1A1A1A", zorder=10))
    ax.add_patch(mpatches.Circle((ax_c, ay_c), 0.115, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.85, zorder=9))
    ts = np.linspace(-0.068, 0.068, 40)
    ax.plot(ax_c + ts, ay_c + 0.026 * np.sin(ts / 0.068 * np.pi), color="#1A1A1A", lw=0.85, zorder=10)
    # Tail wire + ground
    ax.plot([ax_c, ax_c + 0.24, ax_c + 0.24], [ay_c - 0.115, ay_c - 0.115, ay_c - 0.20], **line_kw)
    ax.plot([ax_c + 0.18, ax_c + 0.30], [ay_c - 0.20, ay_c - 0.20], color="#1A1A1A", lw=0.85, zorder=9)
    ax.plot([ax_c + 0.205, ax_c + 0.275], [ay_c - 0.235, ay_c - 0.235], color="#1A1A1A", lw=0.85, zorder=9)
    ax.plot([ax_c + 0.225, ax_c + 0.255], [ay_c - 0.27, ay_c - 0.27], color="#1A1A1A", lw=0.85, zorder=9)


def _draw_panel_b(ax, th):
    """Moiré lattice pattern from two twisted triangular lattices clipped to rotated squares."""
    ax.set_xlim(-1.08, 1.00)
    ax.set_ylim(-1.02, 1.02)
    ax.set_aspect("equal")
    ax.axis("off")

    a = 0.039
    half = 0.84
    angles = (-2.6, 2.9)  # 5.5 deg twist -> crisp hexagonal moiré pattern

    def tri_pts(theta_deg):
        rad = np.deg2rad(theta_deg)
        c, s = np.cos(rad), np.sin(rad)
        # Generate triangular grid in square [-half, half]^2
        i_max = int(np.ceil(half * 1.4 / a)) + 2
        j_max = int(np.ceil(half * 1.4 / (a * np.sqrt(3) / 2))) + 2
        ii, jj = np.meshgrid(np.arange(-i_max, i_max + 1), np.arange(-j_max, j_max + 1))
        x0 = a * (ii + 0.5 * (jj % 2))
        y0 = a * (np.sqrt(3) / 2.0) * jj
        m = (np.abs(x0) <= half) & (np.abs(y0) <= half)
        x0, y0 = x0[m], y0[m]
        xr = x0 * c - y0 * s
        yr = x0 * s + y0 * c
        # Square corners
        sq = np.array([[-half, -half], [half, -half], [half, half], [-half, half]])
        sqr = np.column_stack([sq[:, 0] * c - sq[:, 1] * s, sq[:, 0] * s + sq[:, 1] * c])
        return xr, yr, sqr

    for ang in angles:
        xr, yr, sqr = tri_pts(ang)
        ax.scatter(xr, yr, s=0.72, c=th["moire"], edgecolors="none", alpha=0.80, zorder=2, rasterized=True)
        ax.add_patch(mpatches.Polygon(sqr, closed=True, facecolor="none", edgecolor=th["moire"], lw=0.72, zorder=3))

    # Two black moiré lattice vector arrows
    ox, oy = -0.22, -0.44
    ax.annotate("", xy=(ox + 0.44, oy + 0.54), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8.5), zorder=5)
    ax.annotate("", xy=(ox + 0.62, oy - 0.04), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.95, mutation_scale=8.5), zorder=5)

    # Bottom-left angle θ indicator
    rad1, rad2 = np.deg2rad(angles[0]), np.deg2rad(angles[1])
    y_bot1 = -half * np.cos(rad1) + half * np.sin(rad1)
    y_bot2 = -half * np.cos(rad2) + half * np.sin(rad2)
    ax.plot([-1.00, -0.82], [y_bot1, y_bot1], color="#1A1A1A", lw=0.55, zorder=4)
    ax.plot([-1.00, -0.82], [y_bot2, y_bot2], color="#1A1A1A", lw=0.55, zorder=4)
    ax.annotate("", xy=(-0.95, y_bot1), xytext=(-0.95, y_bot1 + 0.14),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.6, mutation_scale=5.5), zorder=5)
    ax.annotate("", xy=(-0.95, y_bot2), xytext=(-0.95, y_bot2 - 0.14),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.6, mutation_scale=5.5), zorder=5)
    ax.text(-1.05, 0.5 * (y_bot1 + y_bot2), r"$\theta$", fontsize=7.8, ha="right", va="center", color="#1A1A1A")


def _draw_panel_c(ax, th):
    """Band structure schematic: D=0 (left) and D>0 layer-spin locking (right)."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # --- Left half: D = 0 ---
    x_l = np.linspace(0.05, 0.45, 360)
    c1, c2 = 0.172, 0.338
    # Unhybridized dashed gray parabolas
    e1 = 0.83 - 24.5 * (x_l - c1) ** 2
    e2 = 0.83 - 24.5 * (x_l - c2) ** 2
    m1 = e1 >= 0.23
    m2 = e2 >= 0.23
    ax.plot(x_l[m1], e1[m1], linestyle="--", color="#777777", lw=1.05, dashes=(3.5, 2.2), zorder=2)
    ax.plot(x_l[m2], e2[m2], linestyle="--", color="#777777", lw=1.05, dashes=(3.5, 2.2), zorder=2)

    # Hybridized split bands (subtle double-peak offset for k↑ and k'↓)
    gap = 0.048
    eb_up = 0.5 * (e1 + e2) + np.sqrt((0.5 * (e1 - e2)) ** 2 + gap ** 2) + 0.028
    eb_dn = 0.5 * (e1 + e2) + np.sqrt((0.5 * (e1 - e2)) ** 2 + gap ** 2) - 0.008
    eb_up = np.where(eb_up >= 0.23, eb_up, np.nan)
    eb_dn = np.where(eb_dn >= 0.23, eb_dn, np.nan)
    ax.plot(x_l, eb_up, color=th["band_up"], lw=1.35, zorder=4)
    ax.plot(x_l + 0.006, eb_dn, color=th["band_dn"], lw=1.35, zorder=3)

    # Bandwidth arrow W
    ax.annotate("", xy=(0.025, 0.865), xytext=(0.025, 0.23),
                arrowprops=dict(arrowstyle="<->", color="#1A1A1A", lw=0.8, mutation_scale=7))
    ax.text(0.012, 0.55, r"$W$", fontsize=7.6, ha="right", va="center", color="#1A1A1A")

    # Δk ∝ θ arrow
    ax.annotate("", xy=(c2, 0.905), xytext=(c1, 0.905),
                arrowprops=dict(arrowstyle="<->", color="#1A1A1A", lw=0.8, mutation_scale=7))
    ax.text(0.5 * (c1 + c2), 0.942, r"$\Delta k \propto \theta$", fontsize=7.4, ha="center", va="bottom", color="#1A1A1A")

    ax.text(c1, 0.06, r"$k+$", fontsize=7.4, ha="center", va="center", color="#1A1A1A")
    ax.text(c2, 0.06, r"$k-$", fontsize=7.4, ha="center", va="center", color="#1A1A1A")

    # Mini legend between left and right
    ax.plot([0.455, 0.492], [0.855, 0.855], color=th["band_up"], lw=1.35)
    ax.text(0.502, 0.855, r"$k\uparrow$", fontsize=7.4, ha="left", va="center", color="#1A1A1A")
    ax.plot([0.455, 0.492], [0.755, 0.755], color=th["band_dn"], lw=1.35)
    ax.text(0.502, 0.755, r"$k'\downarrow$", fontsize=7.4, ha="left", va="center", color="#1A1A1A")

    # --- Right half: D > 0 ---
    x_r = np.linspace(0.55, 0.97, 420)
    r1, r2 = 0.675, 0.845

    def locked_curve(x, x_hi, x_lo):
        # Silky-smooth rounded bell arches matching Nature Fig. 1c
        g_hi = 0.865 * np.exp(-((x - x_hi) / 0.098) ** 2)
        g_lo = 0.455 * np.exp(-((x - x_lo) / 0.088) ** 2)
        # Smooth log-sum-exp blend so peaks & crossing are completely rounded
        tau = 0.065
        m = np.maximum(g_hi, g_lo)
        return m + tau * np.log(np.exp((g_hi - m) / tau) + np.exp((g_lo - m) / tau)) - tau * np.log(2.0) * 0.45

    y_up = locked_curve(x_r, r1, r2)
    y_dn = locked_curve(x_r, r2, r1)
    m_r1 = y_up >= 0.23
    m_r2 = y_dn >= 0.23
    ax.plot(x_r[m_r1], y_up[m_r1], color=th["band_up"], lw=1.35, zorder=3)
    ax.plot(x_r[m_r2], y_dn[m_r2], color=th["band_dn"], lw=1.35, zorder=4)

    ax.text(0.5 * (r1 + r2), 0.955, r"$D > 0$", fontsize=7.8, ha="center", va="center", color="#1A1A1A")
    ax.text(r1, 0.69, "上层", fontsize=6.8, ha="center", va="center", color="#1A1A1A")
    ax.text(r2, 0.69, "上层", fontsize=6.8, ha="center", va="center", color="#1A1A1A")
    ax.text(r1, 0.31, "下层", fontsize=6.8, ha="center", va="center", color="#1A1A1A")
    ax.text(r2, 0.31, "下层", fontsize=6.8, ha="center", va="center", color="#1A1A1A")
    ax.text(r1, 0.06, r"$k+$", fontsize=7.4, ha="center", va="center", color="#1A1A1A")
    ax.text(r2, 0.06, r"$k-$", fontsize=7.4, ha="center", va="center", color="#1A1A1A")


def _poly_mask(X, Y, vertices):
    path = MplPath(vertices)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    return path.contains_points(pts).reshape(X.shape)


def _gen_d1(nx=360, ny=340):
    n = np.linspace(-12.8, -4.6, nx)
    d = np.linspace(-0.72, 0.85, ny)
    N, D = np.meshgrid(n, d)
    poly = [(-12.8, 0.14), (-12.8, 0.42), (-9.1, 0.82), (-4.6, 0.35), (-4.6, -0.65)]
    mask = _poly_mask(N, D, poly)

    rng = np.random.default_rng(101)
    # Warm plum-violet smooth background matching Nature Fig. 1d1
    R = 142.0 + 22.0 * np.exp(-((N + 8.6) / 3.8) ** 2) + 14.0 * (D - 0.1)
    # Subtle diagonal LP ridges
    R += 20.0 * np.exp(-((D - (-0.11 * (N + 8.6) + 0.25)) / 0.18) ** 2)
    # Faint curved VHS band
    vhs_n = -8.2 + 1.8 * D ** 2
    R += 22.0 * np.exp(-((N - vhs_n) / 0.42) ** 2)
    # Crisp dark superconducting pocket at (-8.7, 0.49)
    dn = (N + 8.68) * np.cos(-0.55) + (D - 0.49) * np.sin(-0.55)
    dd = -(N + 8.68) * np.sin(-0.55) + (D - 0.49) * np.cos(-0.55)
    dip = np.exp(-((dn / 0.40) ** 2 + (dd / 0.065) ** 2))
    R -= 160.0 * dip
    # Faint warm halo above-left of dip
    R += 68.0 * np.exp(-(((N + 9.20) / 0.42) ** 2 + ((D - 0.55) / 0.085) ** 2))
    R += gaussian_filter(rng.normal(0, 2.2, R.shape), sigma=1.0)
    R = np.clip(R, 0, 400)
    R[~mask] = np.nan
    return n, d, R


def _gen_d2(nx=360, ny=340):
    n = np.linspace(-11.3, -3.5, nx)
    d = np.linspace(-0.72, 0.85, ny)
    N, D = np.meshgrid(n, d)
    poly = [(-11.3, 0.10), (-7.9, 0.78), (-3.5, -0.09), (-6.9, -0.68)]
    mask = _poly_mask(N, D, poly)

    rng = np.random.default_rng(102)
    logR = 1.98 + 0.08 * np.exp(-((N + 7.5) / 2.2) ** 2) - 0.08 * (D ** 2)
    # Faint curved VHS arc
    vhs_n = -6.7 + 2.6 * D ** 2
    logR += 0.07 * np.exp(-((N - vhs_n) / 0.32) ** 2)

    for sgn in (1.0, -1.0):
        # Asymmetric tilted dark pocket + bright golden flame peak
        dc = sgn * 0.365
        nc = -7.48
        # Upper pocket slopes down-right (-); lower slopes up-right (+)
        ang = -sgn * 0.42
        un = (N - nc) * np.cos(ang) + (D - dc) * np.sin(ang)
        vd = -(N - nc) * np.sin(ang) + (D - dc) * np.cos(ang)
        # Bright golden resistance flame slightly outward & left
        logR += 1.05 * np.exp(-(((N + 7.66) / 0.30) ** 2 + ((D - sgn * 0.44) / 0.085) ** 2))
        logR += 0.52 * np.exp(-(((N + 7.95) / 0.50) ** 2 + ((D - sgn * 0.47) / 0.13) ** 2))
        # Compact dark crescent dip (no overlap at D=0)
        dip = np.exp(-((un / 0.28) ** 2 + (vd / 0.044) ** 2))
        logR -= 1.48 * dip
        notch = np.exp(-(((N + 7.22) / 0.16) ** 2 + ((D - sgn * 0.335) / 0.032) ** 2))
        logR -= 0.68 * notch

    logR += gaussian_filter(rng.normal(0, 0.018, logR.shape), sigma=0.9)
    R = 10.0 ** np.clip(logR, 0.9, 3.08)
    for sgn in (1.0, -1.0):
        hole = ((N + 7.42) / 0.068) ** 2 + ((D - sgn * 0.365) / 0.015) ** 2 < 1.0
        R[hole] = np.nan
    R[~mask] = np.nan
    return n, d, R


def _gen_d3(nx=360, ny=340):
    n = np.linspace(-8.2, -2.4, nx)
    d = np.linspace(-0.72, 0.85, ny)
    N, D = np.meshgrid(n, d)
    poly = [(-6.90, -0.27), (-6.90, 0.25), (-5.65, 0.44), (-2.4, 0.13), (-2.4, -0.25), (-4.18, -0.49)]
    mask = _poly_mask(N, D, poly)

    rng = np.random.default_rng(103)
    logR = 2.08 + 0.10 * np.exp(-((N + 5.6) / 1.5) ** 2)
    logR += 0.04 * np.tanh(D * 14.0)

    for sgn in (1.0, -1.0):
        # Twin glowing golden-yellow domes around (-5.75, ±0.22)
        lobe = np.exp(-(((N + 5.68) / 0.52) ** 2 + ((D - sgn * 0.215) / 0.115) ** 2))
        lobe2 = np.exp(-(((N + 6.02) / 0.34) ** 2 + ((D - sgn * 0.23) / 0.095) ** 2))
        logR += 1.25 * lobe + 0.55 * lobe2
        # Compact dark crescent wedge along the inner edge (separate top & bottom!)
        ang = -sgn * 0.24
        un = (N + 5.62) * np.cos(ang) + (D - sgn * 0.148) * np.sin(ang)
        vd = -(N + 5.62) * np.sin(ang) + (D - sgn * 0.148) * np.cos(ang)
        dip = np.exp(-((un / 0.26) ** 2 + (vd / 0.028) ** 2))
        logR -= 1.65 * dip

    # Diagonal dark streak at bottom-right
    streak = D - (0.140 * (N + 4.35) - 0.43)
    taper = 0.5 * (1.0 + np.tanh((N + 4.55) * 6.0))
    logR -= 0.92 * np.exp(-(streak / 0.036) ** 2) * taper
    logR -= 0.48 * np.exp(-((streak + 0.055) / 0.024) ** 2) * taper

    logR += gaussian_filter(rng.normal(0, 0.018, logR.shape), sigma=0.8)
    R = 10.0 ** np.clip(logR, 1.0, 3.38)
    R[~mask] = np.nan
    return n, d, R


def _gen_d4(nx=360, ny=340):
    n = np.linspace(-7.3, -2.4, nx)
    d = np.linspace(-0.72, 0.85, ny)
    N, D = np.meshgrid(n, d)
    poly = [(-7.3, -0.32), (-7.3, 0.29), (-4.75, 0.50), (-2.4, 0.22), (-2.4, -0.33), (-5.20, -0.58)]
    mask = _poly_mask(N, D, poly)

    rng = np.random.default_rng(104)
    logR = 2.38 + 0.12 * np.exp(-((N + 4.8) / 1.8) ** 2) + 0.05 * np.cos(D * 8.0)

    noise_j = gaussian_filter(rng.normal(0, 1.0, N.shape), sigma=2.4)
    for sgn in (1.0, -1.0):
        # Huge bright saturated domes extending right from n=-5.2 to -3.6
        dome = np.exp(-(((N + 4.65) / 0.78) ** 2 + ((D - sgn * 0.175) / 0.125) ** 2))
        dome_r = np.exp(-(((N + 4.02) / 0.56) ** 2 + ((D - sgn * 0.165) / 0.095) ** 2))
        logR += 1.65 * dome + 0.90 * dome_r
        # Very sharp jagged white-saturated pocket at left side of each dome
        core = np.exp(-(((N + 5.00) / 0.30) ** 2 + ((D - sgn * 0.185) / 0.128) ** 2)) + 0.28 * noise_j
        logR += 1.75 * np.clip(core, 0, 1.6)
        # Sharp dark dip notch right on the edge of the pocket
        notch = np.exp(-(((N + 4.92) / 0.26) ** 2 + ((D - sgn * 0.092) / 0.020) ** 2))
        logR -= 1.35 * notch

    logR += gaussian_filter(rng.normal(0, 0.025, logR.shape), sigma=0.7)
    R = 10.0 ** np.clip(logR, 1.35, 4.65)
    R[~mask] = np.nan
    return n, d, R


def _gen_e1(nx=320, ny=260):
    """Zoom-in of θ=5.0°: warm orange bg, dark boomerang pocket, yellow upper-left wedge."""
    n = np.linspace(-10.2, -7.4, nx)
    d = np.linspace(0.35, 0.65, ny)
    N, D = np.meshgrid(n, d)
    rng = np.random.default_rng(201)

    R = 212.0 - 14.0 * (N + 8.8) ** 2 * 0.30 + 14.0 * (D - 0.50) * 2.5
    # Upper-left bright yellow wedge inside the curve (smooth boundary)
    w1 = 0.5 * (1.0 + np.tanh(((D - 0.508) + 0.155 * (N + 8.82)) * 28.0))
    w2 = 0.5 * (1.0 + np.tanh((-N - 8.86 + 0.60 * (D - 0.52)) * 12.0))
    w3 = 0.5 * (1.0 + np.tanh((N + 9.65 - 2.2 * (0.65 - D)) * 6.0))
    wedge_f = gaussian_filter(w1 * w2 * w3, sigma=3.5)
    streak = 0.5 + 0.5 * np.sin((N * 14.0 + D * 42.0))
    R += (98.0 + 20.0 * streak) * wedge_f

    # Dark curved boomerang pocket (smoothly tapered, no vertical artifact)
    t = np.clip((N + 9.75) / 1.30, 0.0, 1.0)
    curve_lo = 0.562 - 0.142 * t + 0.015 * np.sin(np.pi * t)
    d_lo = (D - curve_lo)
    w_lo = 0.016 + 0.032 * (t ** 1.05)
    end_taper = np.exp(-((N + 9.00) / 0.62) ** 6)
    pocket1 = np.exp(-((d_lo / w_lo) ** 2)) * end_taper
    # Rounded right-side tip closing into a smooth dark V
    pocket2 = np.exp(-(((N + 8.62) / 0.28) ** 2 + ((D - 0.468) / 0.056) ** 2))
    # Subtle inner upper prong
    prong = np.exp(-(((N + 8.72 + 1.1 * (D - 0.48)) / 0.14) ** 2 + ((D - 0.515) / 0.036) ** 2))
    pocket = gaussian_filter(np.clip(np.maximum.reduce([pocket1, pocket2, prong * 0.85]), 0.0, 1.0), sigma=1.6)
    R = R * (1.0 - 0.96 * pocket)

    R += rng.normal(0, 3.0, R.shape)
    R += 4.0 * gaussian_filter(rng.normal(0, 1.0, (1, nx)), sigma=1.2)
    return n, d, np.clip(R, 0, 320)


def _gen_e2(nx=320, ny=260):
    """Zoom-in of θ=4.8° (note inverted D axis: top=-0.45, bottom=-0.25)."""
    n = np.linspace(-8.6, -6.5, nx)
    d = np.linspace(-0.48, -0.22, ny)  # plotted inverted so -0.48 is top
    N, D = np.meshgrid(n, d)
    rng = np.random.default_rng(202)

    R = 104.0 + 16.0 * np.exp(-((N + 7.5) / 0.90) ** 2) - 8.0 * (D + 0.35) * 4.0
    # Warm orange-yellow plume in top-left corner
    plume = np.exp(-(((N + 8.05) / 0.55) ** 2 + ((D + 0.445) / 0.075) ** 2))
    R += 68.0 * plume

    # Smooth bright pale-yellow triangle nestled cleanly in upper-left of dark U
    edge_n = gaussian_filter(rng.normal(0, 1.0, N.shape), sigma=1.6)
    s_bot = 0.5 * (1.0 + np.tanh((-D - 0.355 - 0.145 * (N + 7.45)) * 42.0))
    s_right = 0.5 * (1.0 + np.tanh((-N - 7.44 + 1.45 * (D + 0.38)) * 28.0))
    s_left = 0.5 * (1.0 + np.tanh((N + 8.06 + 3.4 * (-0.39 - D) + 0.055 * edge_n) * 18.0))
    tri_soft = gaussian_filter(s_bot * s_right * s_left, sigma=1.8)
    R = R * (1.0 - tri_soft) + 178.0 * tri_soft

    # Dark curved boomerang pocket wrapping cleanly around bottom-right of yellow wedge
    t = np.clip((N + 8.28) / 1.15, 0.0, 1.0)
    c_bot = -0.410 + 0.125 * (t ** 0.92)
    w_b = 0.015 + 0.032 * (t ** 1.05)
    taper = np.exp(-((N + 7.66) / 0.58) ** 6)
    p1 = np.exp(-(((D - c_bot) / w_b) ** 2)) * taper
    p2 = np.exp(-(((N + 7.22) / 0.25) ** 2 + ((D + 0.320) / 0.050) ** 2))
    p3 = np.exp(-(((N + 7.36) / 0.13) ** 2 + ((D + 0.382) / 0.044) ** 2))
    # Keep yellow notch bright inside upper-left cup
    pocket = gaussian_filter(np.clip(np.maximum.reduce([p1, p2, p3 * 0.90]), 0.0, 1.0), sigma=1.6)
    pocket = pocket * (1.0 - 0.85 * tri_soft)
    R = R * (1.0 - 0.97 * pocket)

    R += rng.normal(0, 4.0, R.shape)
    return n, d, np.clip(R, 0, 178)


def _gen_e3(nx=320, ny=260):
    """Zoom-in of θ=4.2°: white diagonal cut at bottom-left, dark pocket, vast yellow top."""
    n = np.linspace(-6.4, -4.8, nx)
    d = np.linspace(0.06, 0.20, ny)
    N, D = np.meshgrid(n, d)
    rng = np.random.default_rng(203)

    cut_line = 0.130 - 0.072 * (N + 6.40)
    mask = D >= cut_line

    dist = D - cut_line
    R = 325.0 - 110.0 * np.exp(-((dist - 0.015) / 0.025) ** 2)
    R -= 75.0 * np.exp(-(((N + 6.22) / 0.26) ** 2 + ((D - 0.135) / 0.032) ** 2))
    R -= 55.0 * np.exp(-(((N + 5.02) / 0.24) ** 2 + ((D - 0.085) / 0.028) ** 2))

    # Smoothly tapered dark curved pocket right above the diagonal cut
    t = np.clip((N + 6.02) / 0.82, 0.0, 1.0)
    pc = 0.160 - 0.056 * t - 0.008 * np.sin(np.pi * t)
    pw = 0.0085 + 0.0125 * np.sin(np.pi * t * 0.85)
    taper = np.exp(-((N + 5.58) / 0.38) ** 4)
    pocket = np.exp(-(((D - pc) / pw) ** 2)) * taper
    R = R * (1.0 - 0.96 * pocket)

    R += rng.normal(0, 3.0, R.shape)
    R = np.clip(R, 0, 325)
    R[~mask] = np.nan
    return n, d, R


def _gen_e4(nx=320, ny=260):
    """Zoom-in of θ=3.8°: purple striated bottom-left, jagged black staircase edge, yellow top."""
    n = np.linspace(-5.2, -4.5, nx)
    d = np.linspace(0.035, 0.080, ny)
    N, D = np.meshgrid(n, d)
    rng = np.random.default_rng(204)

    # Zero-warning power computation using np.maximum(..., 0.0)
    left_arm = 0.0555 + 0.025 * (np.maximum(-4.82 - n, 0.0) / 0.30) ** 1.15
    right_arm = 0.0555 + 0.0135 * (np.maximum(n + 4.82, 0.0) / 0.15) ** 1.35
    base = np.where(n < -4.82, left_arm, right_arm)
    base = np.where(n > -4.665, 0.054 - 0.020 * ((n + 4.665) / 0.16), base)
    jaggy = gaussian_filter(rng.normal(0, 0.0014, nx), sigma=0.7)
    EDGE = (base + jaggy)[None, :]

    grad = np.clip((N + 5.18) / 0.66, 0.0, 1.0)
    R = 215.0 + 340.0 * (grad ** 1.85)
    stri = 26.0 * gaussian_filter(rng.normal(0, 1.0, (1, nx)), sigma=0.8) + 11.0 * np.sin(N * 210.0)
    R += stri * (1.0 - 0.35 * grad)

    band_w = 0.0038 + 0.0015 * np.sin((N + 5.0) * 18.0)
    dark_band = (D >= EDGE - band_w) & (D <= EDGE + 0.0015) & (N > -5.13) & (N < -4.66)
    R[dark_band] = 8.0 + rng.uniform(0, 18.0, dark_band.sum())

    above = D > EDGE + 0.0012
    right_ramp = np.clip((D - (EDGE - 0.002)) / 0.005, 0.0, 1.0)
    R = np.where(above, 645.0, R)
    R = np.where((N >= -4.66) & (D > EDGE - 0.006), R * (1.0 - right_ramp) + 645.0 * right_ramp, R)
    R += rng.normal(0, 4.5, R.shape) * (~above)
    return n, d, np.clip(R, 0, 650)


def _add_inset_cbar(parent_ax, mappable, bounds, ticks, tick_labels, title=r"$R\ (\Omega)$",
                    title_pad=2.5, tick_pad=1.5, fontsize=6.4, title_pos="top", tick_side="top", bg_box=False):
    cax = parent_ax.inset_axes(bounds)
    if bg_box:
        # Subtle white backing frame for legibility over dark heatmap edges
        pad_p = mpatches.FancyBboxPatch(
            (-0.12, -0.5), 1.24, 3.0, transform=cax.transAxes,
            boxstyle="round,pad=0.02,rounding_size=0.05",
            facecolor="none", edgecolor="none", zorder=0,
        )
        cax.add_patch(pad_p)
    cb = plt.colorbar(mappable, cax=cax, orientation="horizontal")
    cb.set_ticks(ticks)
    cb.set_ticklabels(tick_labels)
    cb.outline.set_linewidth(0.5)
    cb.outline.set_edgecolor("#222222")
    cax.tick_params(axis="x", which="both", length=1.8, width=0.5, pad=tick_pad,
                    labelsize=fontsize, colors="#1A1A1A",
                    top=(tick_side == "top"), bottom=(tick_side == "bottom"),
                    labeltop=(tick_side == "top"), labelbottom=(tick_side == "bottom"))
    cax.minorticks_off()
    cax.set_title(title, fontsize=fontsize + 0.5, pad=title_pad, color="#1A1A1A")
    return cb


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00597.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    th = _get_theme()

    # Exact aspect ratio matching 2160 x 1719 (AR = 1.2565)
    fig = plt.figure(figsize=(10.0, 7.96), facecolor="#FFFFFF")

    # ── Top Row: Panels a, b, c ───────────────────────────────────────────────
    ax_a = fig.add_axes([0.012, 0.722, 0.302, 0.256])
    ax_b = fig.add_axes([0.342, 0.735, 0.194, 0.244])
    ax_c = fig.add_axes([0.578, 0.742, 0.408, 0.222])
    _draw_panel_a(ax_a, th)
    _draw_panel_b(ax_b, th)
    _draw_panel_c(ax_c, th)

    # Panel labels (Nature bold lowercase)
    lbl_kw = dict(fontsize=10.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.008, 0.985, "a", **lbl_kw)
    fig.text(0.326, 0.985, "b", **lbl_kw)
    fig.text(0.566, 0.985, "c", **lbl_kw)
    fig.text(0.008, 0.706, "d", **lbl_kw)
    fig.text(0.008, 0.322, "e", **lbl_kw)

    # ── Middle Row: Panel d (4 multi-angle phase diagrams) ────────────────────
    x_positions = [0.056, 0.304, 0.552, 0.800]
    w_d, h_d, y_d = 0.180, 0.264, 0.382

    d_configs = [
        dict(gen=_gen_d1, theta=r"$\theta = 5.0^\circ$", xticks=[-12, -10, -8, -6],
             nu_pos=-8.65, norm=mcolors.Normalize(vmin=0, vmax=400), cmap=th["cmap_main"],
             cb_bounds=[0.045, 0.052, 0.255, 0.032], cb_ticks=[0, 400], cb_lbls=["0", "400"]),
        dict(gen=_gen_d2, theta=r"$\theta = 4.8^\circ$", xticks=[-10, -8, -6, -4],
             nu_pos=-7.45, norm=mcolors.LogNorm(vmin=15, vmax=1200), cmap=th["cmap_main"],
             cb_bounds=[0.045, 0.052, 0.255, 0.032], cb_ticks=[100], cb_lbls=[r"$10^2$"]),
        dict(gen=_gen_d3, theta=r"$\theta = 4.2^\circ$", xticks=[-8, -6, -4],
             nu_pos=-5.60, norm=mcolors.LogNorm(vmin=20, vmax=2500), cmap=th["cmap_main"],
             cb_bounds=[0.045, 0.052, 0.255, 0.032], cb_ticks=[100, 1000], cb_lbls=[r"$10^2$", r"$10^3$"]),
        dict(gen=_gen_d4, theta=r"$\theta = 3.8^\circ$", xticks=[-6, -4],
             nu_pos=-4.85, norm=mcolors.LogNorm(vmin=30, vmax=18000), cmap=th["cmap_d4"],
             cb_bounds=[0.680, 0.052, 0.255, 0.032], cb_ticks=[100, 10000], cb_lbls=[r"$10^2$", r"$10^4$"]),
    ]

    for i, cfg in enumerate(d_configs):
        ax = fig.add_axes([x_positions[i], y_d, w_d, h_d])
        n, d, R = cfg["gen"]()
        im = ax.pcolormesh(n, d, R, cmap=cfg["cmap"], norm=cfg["norm"], shading="auto", rasterized=True)
        ax.set_xlim(n[0], n[-1])
        ax.set_ylim(-0.72, 0.85)
        ax.set_xticks(cfg["xticks"])
        ax.set_yticks([-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8])
        ax.set_yticklabels(["−0.6", "−0.4", "−0.2", "0", "0.2", "0.4", "0.6", "0.8"])
        ax.tick_params(axis="both", labelsize=6.8, length=2.4, width=0.6, pad=2.5, direction="out")
        ax.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=7.6, labelpad=2.5)
        ax.set_ylabel(r"$D\ (\mathrm{V\ nm^{-1}})$", fontsize=7.6, labelpad=1.5)
        for sp in ax.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#1A1A1A")

        # Top ν axis with tick at -1
        axt = ax.twiny()
        axt.set_xlim(n[0], n[-1])
        axt.set_xticks([cfg["nu_pos"]])
        axt.set_xticklabels(["−1"])
        axt.tick_params(axis="x", labelsize=6.8, length=2.4, width=0.6, pad=2.0)
        axt.set_xlabel(r"$\nu$", fontsize=7.6, labelpad=4.0)
        for sp in axt.spines.values():
            sp.set_visible(False)

        # Angle label inside top-right
        ax.text(0.95, 0.94, cfg["theta"], transform=ax.transAxes,
                fontsize=7.2, ha="right", va="top", color="#1A1A1A")

        # Inset colorbar
        _add_inset_cbar(ax, im, cfg["cb_bounds"], cfg["cb_ticks"], cfg["cb_lbls"],
                        title=r"$R\ (\Omega)$", title_pad=10.5, tick_pad=1.2, fontsize=6.2, tick_side="top")

        # Annotations specific to d1 (kept 100% inside the plum polygon with crisp contrast)
        if i == 0:
            rect = mpatches.Rectangle((-10.2, 0.35), 2.7, 0.30, fill=False,
                                      edgecolor="#FFFFFF", linestyle="--", linewidth=0.9, zorder=5)
            ax.add_patch(rect)
            ax.plot([-7.45, -7.05], [0.09, 0.09], color="#FFFFFF", lw=0.75, zorder=5)
            ax.text(-7.52, 0.09, "鞍点", fontsize=6.5, color="#FFFFFF", ha="right", va="center", zorder=6)
            ax.plot([-6.32, -5.98], [0.36, 0.42], color="#FFFFFF", lw=0.75, zorder=5)
            ax.text(-6.36, 0.36, "相界", fontsize=6.5, color="#FFFFFF", ha="right", va="center", zorder=6)
            ax.plot([-5.82, -5.45], [-0.45, -0.51], color="#FFFFFF", lw=0.75, zorder=5)
            ax.text(-5.86, -0.44, "相界", fontsize=6.5, color="#FFFFFF", ha="right", va="center", zorder=6)

    # ── Bottom Row: Panel e (4 zoomed-in resistance pockets) ──────────────────
    w_e, h_e, y_e = 0.180, 0.194, 0.062

    e_configs = [
        dict(gen=_gen_e1, xticks=[-10, -9, -8], yticks=[0.4, 0.5, 0.6],
             yticklabels=["0.4", "0.5", "0.6"], invert_y=False,
             nu_ticks=[-9.65, -8.38], nu_lbls=["−1.2", "−1.0"],
             norm=mcolors.Normalize(vmin=0, vmax=320), cb_ticks=[0, 200], cb_lbls=["0", "200"]),
        dict(gen=_gen_e2, xticks=[-8, -7], yticks=[-0.45, -0.35, -0.25],
             yticklabels=["−0.45", "−0.35", "−0.25"], invert_y=True,
             nu_ticks=[-7.45], nu_lbls=["−1.0"],
             norm=mcolors.Normalize(vmin=0, vmax=178), cb_ticks=[0, 150], cb_lbls=["0", "150"]),
        dict(gen=_gen_e3, xticks=[-6.0, -5.5, -5.0], yticks=[0.08, 0.12, 0.16, 0.20],
             yticklabels=["0.08", "0.12", "0.16", "0.20"], invert_y=False,
             nu_ticks=[-5.50], nu_lbls=["−1.0"],
             norm=mcolors.Normalize(vmin=0, vmax=325), cb_ticks=[0, 300], cb_lbls=["0", "300"]),
        dict(gen=_gen_e4, xticks=[-5.1, -4.9, -4.7, -4.5], yticks=[0.04, 0.06, 0.08],
             yticklabels=["0.04", "0.06", "0.08"], invert_y=False,
             nu_ticks=[-4.86], nu_lbls=["−1.0"],
             norm=mcolors.Normalize(vmin=0, vmax=650), cb_ticks=[0, 600], cb_lbls=["0", "600"]),
    ]

    for i, cfg in enumerate(e_configs):
        ax = fig.add_axes([x_positions[i], y_e, w_e, h_e])
        n, d, R = cfg["gen"]()
        im = ax.pcolormesh(n, d, R, cmap=th["cmap_zoom"], norm=cfg["norm"], shading="auto", rasterized=True)
        ax.set_xlim(n[0], n[-1])
        if cfg["invert_y"]:
            ax.set_ylim(d[-1], d[0])
        else:
            ax.set_ylim(d[0], d[-1])
        ax.set_xticks(cfg["xticks"])
        ax.set_yticks(cfg["yticks"])
        ax.set_yticklabels(cfg["yticklabels"])
        ax.tick_params(axis="both", labelsize=6.8, length=2.4, width=0.6, pad=2.5)
        ax.set_xlabel(r"$n\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=7.6, labelpad=2.5)
        ax.set_ylabel(r"$D\ (\mathrm{V\ nm^{-1}})$", fontsize=7.6, labelpad=1.5)
        for sp in ax.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#1A1A1A")

        # Top ν axis with ticks kept cleanly left of colorbar
        axt = ax.twiny()
        axt.set_xlim(n[0], n[-1])
        axt.set_xticks(cfg["nu_ticks"])
        axt.set_xticklabels(cfg["nu_lbls"])
        axt.tick_params(axis="x", labelsize=6.6, length=2.4, width=0.6, pad=1.8)
        axt.set_xlabel(r"$\nu$", fontsize=7.6, labelpad=4.5)
        for sp in axt.spines.values():
            sp.set_visible(False)

        # Compact colorbar positioned cleanly ABOVE the top-right corner with wide gap from ν ticks
        cax = fig.add_axes([x_positions[i] + w_e * 0.72, y_e + h_e + 0.025, w_e * 0.28, 0.0085])
        cb = plt.colorbar(im, cax=cax, orientation="horizontal")
        cb.set_ticks(cfg["cb_ticks"])
        cb.set_ticklabels(cfg["cb_lbls"])
        cb.outline.set_linewidth(0.5)
        cb.outline.set_edgecolor("#222222")
        cax.tick_params(axis="x", which="both", length=1.8, width=0.5, pad=1.3,
                        labelsize=6.2, top=True, bottom=False, labeltop=True, labelbottom=False)
        cax.minorticks_off()
        cax.set_title(r"$R\ (\Omega)$", fontsize=6.6, pad=8.5, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
