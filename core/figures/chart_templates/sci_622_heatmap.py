# -*- coding: utf-8 -*-
"""Replication of d00622: Triple quantum dot device schematic, tunneling/pairing
mechanisms, and 2D charge stability conductance maps (Nature Nanotechnology Fig. 1).
Chinese-localized, standalone pure-code Matplotlib implementation.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    Polygon,
    Rectangle,
    Wedge,
)
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return palette dictionary supporting NMA theme-recolor environment hooks."""
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") or os.environ.get("NMA_FIG_CUSTOM_COLORS", "")).strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        colors = {
            "circle": pal[0],
            "circle_faint": pal[0],
            "electrode": pal[1],
            "electrode_edge": pal[2],
            "barrier": pal[3],
            "arrow": pal[4],
            "electron": pal[5],
            "wire_top": pal[0],
            "wire_mid": pal[2],
            "wire_dark": pal[4],
            "gate_top": pal[5],
            "gate_side": pal[6],
            "gate_front": pal[7],
            "sc_top": pal[3],
            "sc_front": pal[4],
            "substrate": "#DDE1E4",
            "dielectric": "#ECEFF1",
            "text_green": pal[0],
        }
    else:
        colors = {
            "circle": "#6D855F",
            "circle_faint": "#BAC7B2",
            "electrode": "#D9CE66",
            "electrode_edge": "#C2B64E",
            "barrier": "#C1D3DB",
            "arrow": "#344654",
            "electron": "#7E4B4B",
            "wire_top": "#A8C0A2",
            "wire_mid": "#8FA98A",
            "wire_dark": "#748E70",
            "gate_top": "#AE7E7E",
            "gate_side": "#8E5E5F",
            "gate_front": "#714849",
            "sc_top": "#6D8996",
            "sc_front": "#4D6976",
            "substrate": "#787878",
            "dielectric": "#E6E6E6",
            "text_green": "#7D9570",
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        stops = [
            (0.00, "#FFFFFF"),
            (0.11, "#FFFBF4"),
            (0.24, "#FDE8C7"),
            (0.39, "#F6BE7C"),
            (0.55, "#EA844A"),
            (0.71, "#CA4B41"),
            (0.86, "#862D50"),
            (1.00, "#3F162F"),
        ]
        cmap = mcolors.LinearSegmentedColormap.from_list("qd_warm_plum", stops, N=256)

    return colors, cmap


def _true_circle(ax, xy, r, **kwargs):
    """Draw a geometrically round circle in data coordinates regardless of axes aspect."""
    fig = ax.figure
    pos = ax.get_position()
    fw, fh = fig.get_size_inches()
    dx = ax.get_xlim()[1] - ax.get_xlim()[0]
    dy = ax.get_ylim()[1] - ax.get_ylim()[0]
    aspect_xy = ((pos.width * fw) / dx) / ((pos.height * fh) / dy)
    return Ellipse(xy, width=2.0 * r, height=2.0 * r * aspect_xy, **kwargs)


def _draw_ground(ax, x, y, scale=1.0, lw=1.0, color="#1A1A1A", zorder=10):
    """Draw a standard three-bar electrical ground symbol hanging below (x, y)."""
    w1, w2, w3 = 0.032 * scale, 0.021 * scale, 0.010 * scale
    dy = 0.017 * scale
    ax.plot([x - w1, x + w1], [y, y], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    ax.plot([x - w2, x + w2], [y - dy, y - dy], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    ax.plot([x - w3, x + w3], [y - 2 * dy, y - 2 * dy], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)


def _draw_panel_a(ax, C):
    """Render panel a: 3D-perspective triple-QD nanowire device schematic and circuit."""
    ax.set_xlim(-0.045, 1.07)
    ax.set_ylim(-0.03, 1.02)
    ax.axis("off")

    # Simple orthographic-perspective projection (x along wire, y depth into screen, z up)
    def P(u, v, w):
        x = 0.08 + 0.84 * u + 0.24 * v - 0.07 * u * v
        y = 0.45 + 0.42 * v + 0.56 * w - 0.04 * (u - 0.5) * v
        return (x, y)

    def poly3(pts3, fc, ec="none", lw=0.4, alpha=1.0, zorder=2):
        pts2 = [P(*p) for p in pts3]
        ax.add_patch(Polygon(pts2, closed=True, facecolor=fc, edgecolor=ec, lw=lw, alpha=alpha, zorder=zorder))

    # 1. Background grey substrate slab + back recessed grooves
    poly3([(-0.02, 0.06, -0.02), (0.98, 0.06, -0.02), (0.98, 1.06, -0.02), (-0.02, 1.06, -0.02)],
          fc="#A5A5A5", ec="#7A7A7A", lw=0.4, zorder=1)
    poly3([(0.05, 0.22, -0.015), (0.92, 0.22, -0.015), (0.92, 1.03, -0.015), (0.05, 1.03, -0.015)],
          fc="#7E7E7E", ec="none", zorder=1.2)
    # Recessed ridge bars inside substrate
    for u0 in np.linspace(0.08, 0.82, 8):
        poly3([(u0, 0.24, -0.008), (u0 + 0.06, 0.24, -0.008), (u0 + 0.06, 1.01, -0.008), (u0, 1.01, -0.008)],
              fc="#8E8E8E", ec="#6B6B6B", lw=0.35, zorder=1.3)
    # Subtle side bevels of substrate
    poly3([(-0.02, 0.06, -0.09), (0.98, 0.06, -0.09), (0.98, 0.06, -0.02), (-0.02, 0.06, -0.02)],
          fc="#929292", ec="#686868", lw=0.35, zorder=1.1)
    poly3([(0.98, 0.06, -0.09), (0.98, 1.06, -0.09), (0.98, 1.06, -0.02), (0.98, 0.06, -0.02)],
          fc="#B8B8B8", ec="#686868", lw=0.35, zorder=1.1)

    # 2. Nine bottom finger gates (angled front-to-back)
    n_gates = 9
    gate_us = np.linspace(0.09, 0.89, n_gates)
    gw = 0.048
    g_v0, g_v1 = -0.10, 0.68
    g_z0, g_z1 = -0.02, 0.08
    for i, ug in enumerate(gate_us):
        # Top face
        poly3([(ug, g_v0, g_z1), (ug + gw, g_v0, g_z1), (ug + gw, g_v1, g_z1), (ug, g_v1, g_z1)],
              fc=C["gate_top"], ec="#5E3A3B", lw=0.35, zorder=2.2)
        # Front face
        poly3([(ug, g_v0, g_z0), (ug + gw, g_v0, g_z0), (ug + gw, g_v0, g_z1), (ug, g_v0, g_z1)],
              fc=C["gate_front"], ec="#4F3031", lw=0.35, zorder=2.3)
        # Right visible side face
        poly3([(ug + gw, g_v0, g_z0), (ug + gw, g_v1, g_z0), (ug + gw, g_v1, g_z1), (ug + gw, g_v0, g_z1)],
              fc=C["gate_side"], ec="#4F3031", lw=0.3, zorder=2.1)

    # 3. Thin translucent dielectric sheet above the finger gates
    poly3([(-0.01, 0.09, 0.092), (0.99, 0.09, 0.092), (0.99, 0.60, 0.092), (-0.01, 0.60, 0.092)],
          fc=C["dielectric"], ec="#C5C8CA", lw=0.4, alpha=0.80, zorder=3.0)
    # Soft front edge of dielectric
    poly3([(-0.01, 0.09, 0.075), (0.99, 0.09, 0.075), (0.99, 0.09, 0.092), (-0.01, 0.09, 0.092)],
          fc="#CCCCCC", ec="#B5B5B5", lw=0.3, alpha=0.90, zorder=3.1)

    # 4. Hexagonal semiconductor nanowire running left to right (3 visible facets)
    nw_u0, nw_u1 = 0.04, 0.96
    # cross-section vertices (v, z)
    v_c, z_c = 0.36, 0.19
    dv, dz = 0.075, 0.068
    facets = [
        ((v_c - dv, z_c + dz * 0.2), (v_c - dv * 0.35, z_c + dz), C["wire_top"]),      # top-front facet
        ((v_c - dv * 0.35, z_c + dz), (v_c + dv * 0.75, z_c + dz * 0.8), C["wire_top"]), # upper flat facet
        ((v_c - dv, z_c + dz * 0.2), (v_c - dv * 0.6, z_c - dz * 0.75), C["wire_mid"]),  # front facet
        ((v_c - dv * 0.6, z_c - dz * 0.75), (v_c + dv * 0.55, z_c - dz * 0.75), C["wire_dark"]), # bottom facet
    ]
    for (va, za), (vb, zb), fcol in facets:
        poly3([(nw_u0, va, za), (nw_u1, va, za), (nw_u1, vb, zb), (nw_u0, vb, zb)],
              fc=fcol, ec="#627C60", lw=0.3, alpha=0.96, zorder=4.0)

    # Faint dashed sinusoidal standing-wave mode along the nanowire
    u_wave = np.linspace(0.08, 0.91, 220)
    v_wave = np.full_like(u_wave, v_c - 0.04)
    z_wave = z_c + 0.032 + 0.060 * np.sin(2.0 * np.pi * (u_wave - 0.08) / 0.275)
    wx, wy = zip(*[P(u, v, z) for u, v, z in zip(u_wave, v_wave, z_wave)])
    ax.plot(wx, wy, color="#FFFFFF", lw=1.0, linestyle=(0, (3, 2.2)), alpha=0.82, zorder=4.6)

    # 5. Two bluish-slate superconducting strips wrapping over the nanowire and dropping down
    for u_sc in [0.275, 0.595]:
        sw = 0.068
        # sloping strip coming toward front-bottom (on top of dielectric)
        poly3([(u_sc, 0.00, 0.098), (u_sc + sw, 0.00, 0.098), (u_sc + sw, v_c - dv, 0.145), (u_sc, v_c - dv, 0.145)],
              fc=C["sc_front"], ec="#3E5661", lw=0.4, alpha=0.84, zorder=4.7)
        # front vertical wrap on nanowire
        poly3([(u_sc, v_c - dv, 0.145), (u_sc + sw, v_c - dv, 0.145), (u_sc + sw, v_c - dv * 0.35, z_c + dz + 0.015), (u_sc, v_c - dv * 0.35, z_c + dz + 0.015)],
              fc=C["sc_front"], ec="#3E5661", lw=0.35, alpha=0.86, zorder=4.8)
        # top flat wrap on nanowire
        poly3([(u_sc, v_c - dv * 0.35, z_c + dz + 0.015), (u_sc + sw, v_c - dv * 0.35, z_c + dz + 0.015),
               (u_sc + sw, v_c + dv * 0.78, z_c + dz * 0.8 + 0.015), (u_sc, v_c + dv * 0.78, z_c + dz * 0.8 + 0.015)],
              fc=C["sc_top"], ec="#3E5661", lw=0.35, alpha=0.86, zorder=4.9)

    # 6. Left and right pale-gold contact electrodes
    for u0, u1, show_left in [(-0.02, 0.075, False), (0.915, 1.015, True)]:
        cv0, cv1 = 0.17, 0.56
        cz0, cz1 = 0.09, 0.33
        # Top
        poly3([(u0, cv0, cz1), (u1, cv0, cz1), (u1, cv1, cz1), (u0, cv1, cz1)],
              fc="#E2D67B", ec="#AEA14A", lw=0.45, zorder=5.2)
        # Front
        poly3([(u0, cv0, cz0), (u1, cv0, cz0), (u1, cv0, cz1), (u0, cv0, cz1)],
              fc=C["electrode"], ec="#A09441", lw=0.45, zorder=5.3)
        # Inner/outer side
        if show_left:
            poly3([(u0, cv0, cz0), (u0, cv1, cz0), (u0, cv1, cz1), (u0, cv0, cz1)],
                  fc="#C3B65B", ec="#9A8E3D", lw=0.45, zorder=5.1)
        else:
            poly3([(u1, cv0, cz0), (u1, cv1, cz0), (u1, cv1, cz1), (u1, cv0, cz1)],
                  fc="#C3B65B", ec="#9A8E3D", lw=0.45, zorder=5.1)

    # Crisp localized labels directly on device components
    p_sc = P(0.629, 0.14, 0.125)
    ax.text(p_sc[0], p_sc[1], "超导", fontsize=6.6, color="#FFFFFF",
            fontweight="bold", ha="center", va="center", zorder=6.0)
    p_nw = P(0.805, 0.34, 0.21)
    ax.text(p_nw[0], p_nw[1], "通道", fontsize=6.8, color="#FFFFFF",
            fontweight="bold", ha="center", va="center", zorder=6.0)
    p_au = P(0.968, 0.24, 0.21)
    ax.text(p_au[0], p_au[1], "电极", fontsize=6.8, color="#FFFFFF",
            fontweight="bold", ha="center", va="center", zorder=6.0)

    # 7. Left measurement circuit (I_L ammeter + op-amp + V_L source)
    p_l_elec = P(-0.01, 0.36, 0.25)
    ax.plot([p_l_elec[0], 0.075, 0.075], [p_l_elec[1], p_l_elec[1], 0.62], color="#1A1A1A", lw=1.0, zorder=8)
    # Op-amp triangle pointing left
    tri_l = Polygon([(0.100, 0.645), (0.100, 0.505), (0.048, 0.575)], closed=True,
                    facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9)
    ax.add_patch(tri_l)
    ax.plot([0.075, 0.100], [0.62, 0.62], color="#1A1A1A", lw=1.0, zorder=8)
    # Ammeter box I_L
    ax.plot([0.048, 0.025], [0.575, 0.575], color="#1A1A1A", lw=1.0, zorder=8)
    ax.add_patch(Rectangle((-0.036, 0.495), 0.078, 0.160, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9.5))
    ax.add_patch(Wedge((0.003, 0.562), 0.036, 35, 145, width=0.003, facecolor="#1A1A1A", edgecolor="none", zorder=10))
    ax.plot([0.003, 0.024], [0.570, 0.618], color="#1A1A1A", lw=1.0, zorder=10)
    ax.text(0.003, 0.532, r"$I_{\mathrm{L}}$", fontsize=8.0, ha="center", va="center", zorder=10)
    # Voltage source V_L (true circle)
    ax.plot([0.100, 0.118, 0.118], [0.535, 0.535, 0.455], color="#1A1A1A", lw=1.0, zorder=8)
    ax.add_patch(_true_circle(ax, (0.118, 0.365), 0.044, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9.5))
    ax.text(0.118, 0.365, r"$V_{\mathrm{L}}$", fontsize=7.8, ha="center", va="center", zorder=10)
    ax.plot([0.118, 0.118], [0.278, 0.228], color="#1A1A1A", lw=1.0, zorder=8)
    _draw_ground(ax, 0.118, 0.228, scale=0.80, lw=0.95)

    # 8. Right measurement circuit (op-amp + cleanly separated I_R ammeter + V_R source)
    p_r_elec = P(0.99, 0.23, 0.14)
    ax.plot([p_r_elec[0], 0.995, 0.995, 0.892], [p_r_elec[1], p_r_elec[1], 0.435, 0.435], color="#1A1A1A", lw=1.0, zorder=8)
    # Op-amp triangle pointing right (placed cleanly to left of meter box)
    tri_r = Polygon([(0.892, 0.460), (0.892, 0.320), (0.946, 0.390)], closed=True,
                    facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9)
    ax.add_patch(tri_r)
    ax.plot([0.946, 0.972], [0.390, 0.390], color="#1A1A1A", lw=1.0, zorder=8)
    # Meter box I_R cleanly separated to the right of op-amp tip
    ax.add_patch(Rectangle((0.972, 0.310), 0.078, 0.160, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9.5))
    ax.add_patch(Wedge((1.011, 0.378), 0.036, 35, 145, width=0.003, facecolor="#1A1A1A", edgecolor="none", zorder=10))
    ax.plot([1.011, 1.032], [0.386, 0.432], color="#1A1A1A", lw=1.0, zorder=10)
    ax.text(1.011, 0.347, r"$I_{\mathrm{R}}$", fontsize=8.0, ha="center", va="center", zorder=10)
    # Voltage source V_R (true circle)
    ax.plot([0.892, 0.876, 0.876], [0.352, 0.352, 0.275], color="#1A1A1A", lw=1.0, zorder=8)
    ax.add_patch(_true_circle(ax, (0.876, 0.188), 0.044, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9.5))
    ax.text(0.876, 0.188, r"$V_{\mathrm{R}}$", fontsize=7.8, ha="center", va="center", zorder=10)
    ax.plot([0.876, 0.876], [0.102, 0.056], color="#1A1A1A", lw=1.0, zorder=8)
    _draw_ground(ax, 0.876, 0.056, scale=0.80, lw=0.95)

    # 9. Five circular gate voltage sources along the bottom (true geometric circles!)
    gate_specs = [
        (gate_us[1] + gw * 0.5, 0.232, 0.255, r"$V_{\mathrm{QD1}}$"),
        (gate_us[2] + gw * 0.5, 0.350, 0.182, r"$V_{\mathrm{H1}}$"),
        (gate_us[3] + gw * 0.5, 0.468, 0.232, r"$V_{\mathrm{QD2}}$"),
        (gate_us[4] + gw * 0.5, 0.588, 0.175, r"$V_{\mathrm{H2}}$"),
        (gate_us[6] + gw * 0.5, 0.722, 0.165, r"$V_{\mathrm{QD3}}$"),
    ]
    for ug, cx, cy, lbl in gate_specs:
        pg = P(ug, g_v0 + 0.01, g_z0 + 0.01)
        ax.plot([pg[0], cx, cx], [pg[1], pg[1] - 0.025, cy + 0.086], color="#1A1A1A", lw=0.95, zorder=7)
        ax.add_patch(_true_circle(ax, (cx, cy), 0.046, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.0, zorder=9.5))
        ax.text(cx, cy, lbl, fontsize=6.6, ha="center", va="center", zorder=10)
        ax.plot([cx, cx], [cy - 0.086, cy - 0.132], color="#1A1A1A", lw=0.95, zorder=7)
        _draw_ground(ax, cx, cy - 0.132, scale=0.78, lw=0.95)

    # Ground leads on two superconducting strips
    for u_sc in [0.275 + 0.034, 0.595 + 0.034]:
        ps = P(u_sc, 0.02, 0.095)
        ax.plot([ps[0], ps[0]], [ps[1], ps[1] - 0.068], color="#1A1A1A", lw=0.9, zorder=7)
        _draw_ground(ax, ps[0], ps[1] - 0.068, scale=0.70, lw=0.9)

    ax.text(-0.032, 0.985, "a", fontsize=11.5, fontweight="bold", ha="left", va="top")


def _draw_panel_b(ax, C):
    """Render panel b: Elastic co-tunnelling (ECT) schematic."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.01, 0.96, "b", fontsize=11.5, fontweight="bold", ha="left", va="top")
    ax.text(0.50, 0.955, "弹性共隧穿\n(ECT)", fontsize=9.8, ha="center", va="top", linespacing=1.18)

    # Central barrier slab + ground
    bx, bw, by, bh = 0.38, 0.24, 0.22, 0.43
    ax.add_patch(Rectangle((bx, by), bw, bh, facecolor=C["barrier"], edgecolor="none", zorder=1))
    ax.plot([0.50, 0.50], [by, 0.09], color="#1A1A1A", lw=1.1, zorder=2)
    _draw_ground(ax, 0.50, 0.09, scale=2.2, lw=1.05)

    # Left & right quantum dot true dashed circles
    r = 0.162
    cl = (0.195, 0.415)
    cr = (0.805, 0.415)
    for cxy in (cl, cr):
        ax.add_patch(_true_circle(ax, cxy, r, facecolor="none", edgecolor=C["circle"],
                                  lw=1.75, linestyle=(0, (4.0, 2.5)), zorder=3))
    ax.text(cl[0], 0.175, r"$\mathrm{QD}_n$", fontsize=8.8, color=C["text_green"], ha="center", va="center")
    ax.text(cr[0], 0.175, r"$\mathrm{QD}_{n+1}$", fontsize=8.8, color=C["text_green"], ha="center", va="center")

    # Single electron dot on left
    ax.scatter([cl[0]], [cl[1]], s=36, color=C["electron"], zorder=5)
    ax.text(cl[0] - 0.022, cl[1] + 0.070, r"$\mathrm{e}^-$", fontsize=8.5, color=C["electron"], ha="center", va="center")

    # Curved hopping arrow arching over barrier
    arrow = FancyArrowPatch(
        (cl[0] + 0.015, cl[1] + 0.025),
        (cr[0] - 0.015, cr[1] + 0.04),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=5,head_width=3",
        color=C["arrow"],
        lw=1.35,
        zorder=6,
    )
    ax.add_patch(arrow)
    ax.text(0.50, 0.545, r"$t_n$", fontsize=9.8, color="#1A1A1A", ha="center", va="center")


def _draw_panel_c(ax, C):
    """Render panel c: Crossed Andreev reflection (CAR) schematic."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.01, 0.96, "c", fontsize=11.5, fontweight="bold", ha="left", va="top")
    ax.text(0.50, 0.955, "交叉安德烈夫\n反射 (CAR)", fontsize=9.8, ha="center", va="top", linespacing=1.18)

    # Central barrier slab + ground
    bx, bw, by, bh = 0.38, 0.24, 0.22, 0.43
    ax.add_patch(Rectangle((bx, by), bw, bh, facecolor=C["barrier"], edgecolor="none", zorder=1))
    ax.plot([0.50, 0.50], [by, 0.09], color="#1A1A1A", lw=1.1, zorder=2)
    _draw_ground(ax, 0.50, 0.09, scale=2.2, lw=1.05)

    # Left & right quantum dot true dashed circles
    r = 0.162
    cl = (0.195, 0.415)
    cr = (0.805, 0.415)
    for cxy in (cl, cr):
        ax.add_patch(_true_circle(ax, cxy, r, facecolor="none", edgecolor=C["circle"],
                                  lw=1.75, linestyle=(0, (4.0, 2.5)), zorder=3))
        ax.scatter([cxy[0]], [cxy[1]], s=36, color=C["electron"], zorder=5)
        ax.text(cxy[0] - 0.01, cxy[1] + 0.070, r"$\mathrm{e}^-$", fontsize=8.5, color=C["electron"], ha="center", va="center")

    # Curved double-headed pairing arrow under the electrons
    arrow = FancyArrowPatch(
        (cl[0] + 0.025, cl[1] - 0.04),
        (cr[0] - 0.025, cr[1] - 0.04),
        connectionstyle="arc3,rad=0.36",
        arrowstyle="<|-|>,head_length=4.5,head_width=2.8",
        color=C["arrow"],
        lw=1.35,
        zorder=6,
    )
    ax.add_patch(arrow)
    ax.text(0.50, 0.350, r"$\Delta_n$", fontsize=9.8, color="#1A1A1A", ha="center", va="center")


def _draw_spin_arrows(ax, cx, cy, r, color):
    """Draw paired vertical arrows above (up) and below (down) a quantum dot circle."""
    ax.annotate("", xy=(cx, cy + r + 0.25), xytext=(cx, cy + r + 0.03),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color=color, lw=1.25))
    ax.annotate("", xy=(cx, cy - r - 0.25), xytext=(cx, cy - r - 0.03),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color=color, lw=1.25))


def _draw_lead(ax, x, y, side, color):
    """Draw a gold D-shaped source/drain electrode on the left or right."""
    if side == "left":
        patch = Wedge((x, y), 0.16, -90, 90, facecolor=color, edgecolor="none", zorder=2)
    else:
        patch = Wedge((x, y), 0.16, 90, 270, facecolor=color, edgecolor="none", zorder=2)
    ax.add_patch(patch)


def _draw_coupling_arcs(ax, c1, c2, r, t_lbl=None, d_lbl=None, color="#1A1A1A", alpha=1.0):
    """Draw upper (t) and lower (Delta) dashed coupling arcs between two dots."""
    x1, y1 = c1
    x2, y2 = c2
    ang = np.arctan2(y2 - y1, x2 - x1)
    dx, dy = np.cos(ang), np.sin(ang)
    nx, ny = -dy, dx
    p1_u = (x1 + r * 0.72 * dx + r * 0.62 * nx, y1 + r * 0.72 * dy + r * 0.62 * ny)
    p2_u = (x2 - r * 0.72 * dx + r * 0.62 * nx, y2 - r * 0.72 * dy + r * 0.62 * ny)
    p1_l = (x1 + r * 0.72 * dx - r * 0.62 * nx, y1 + r * 0.72 * dy - r * 0.62 * ny)
    p2_l = (x2 - r * 0.72 * dx - r * 0.62 * nx, y2 - r * 0.72 * dy - r * 0.62 * ny)

    for (pa, pb), rad in [((p1_u, p2_u), 0.36), ((p1_l, p2_l), -0.36)]:
        arc = FancyArrowPatch(pa, pb, connectionstyle=f"arc3,rad={rad}",
                              arrowstyle="-", color=color, lw=0.95,
                              linestyle=(0, (3.0, 2.0)), alpha=alpha, zorder=2)
        ax.add_patch(arc)

    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    if t_lbl:
        ax.text(mx + 0.01 * nx, my + (r + 0.09) * ny, t_lbl, fontsize=9.0,
                ha="center", va="center", color="#1A1A1A", zorder=5)
    if d_lbl:
        ax.text(mx - 0.01 * nx, my - (r + 0.11) * ny, d_lbl, fontsize=9.0,
                ha="center", va="center", color="#1A1A1A", zorder=5)


def _draw_top_schematic_d(ax, C):
    ax.set_xlim(-0.22, 1.24)
    ax.set_ylim(-0.08, 1.00)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    r = 0.140
    c1, c2, c3 = (0.24, 0.43), (0.64, 0.43), (0.98, 0.72)
    _draw_lead(ax, -0.14, 0.43, "left", C["electrode"])
    ax.plot([0.02, c1[0] - r], [0.43, 0.43], color="#1A1A1A", lw=1.0, linestyle=(0, (2.5, 2.0)), zorder=1)
    for cxy in (c1, c2):
        ax.add_patch(Circle(cxy, r, facecolor="none", edgecolor=C["circle"], lw=1.8, linestyle=(0, (3.8, 2.2)), zorder=3))
        _draw_spin_arrows(ax, cxy[0], cxy[1], r, C["arrow"])
    ax.add_patch(Circle(c3, r * 0.96, facecolor="none", edgecolor=C["circle_faint"], lw=1.5, linestyle=(0, (3.8, 2.2)), alpha=0.65, zorder=2))
    _draw_coupling_arcs(ax, c1, c2, r, r"$t_1$", r"$\Delta_1$", color="#1A1A1A", alpha=1.0)
    _draw_coupling_arcs(ax, c2, c3, r * 0.98, None, None, color="#8A968A", alpha=0.45)


def _draw_top_schematic_e(ax, C):
    ax.set_xlim(-0.24, 1.22)
    ax.set_ylim(-0.08, 1.00)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    r = 0.140
    c1, c2, c3 = (0.02, 0.72), (0.36, 0.43), (0.76, 0.43)
    _draw_lead(ax, 1.14, 0.43, "right", C["electrode"])
    ax.plot([c3[0] + r, 0.98], [0.43, 0.43], color="#1A1A1A", lw=1.0, linestyle=(0, (2.5, 2.0)), zorder=1)
    ax.add_patch(Circle(c1, r * 0.96, facecolor="none", edgecolor=C["circle_faint"], lw=1.5, linestyle=(0, (3.8, 2.2)), alpha=0.65, zorder=2))
    for cxy in (c2, c3):
        ax.add_patch(Circle(cxy, r, facecolor="none", edgecolor=C["circle"], lw=1.8, linestyle=(0, (3.8, 2.2)), zorder=3))
        _draw_spin_arrows(ax, cxy[0], cxy[1], r, C["arrow"])
    _draw_coupling_arcs(ax, c1, c2, r * 0.98, None, None, color="#8A968A", alpha=0.45)
    _draw_coupling_arcs(ax, c2, c3, r, r"$t_2$", r"$\Delta_2$", color="#1A1A1A", alpha=1.0)


def _draw_top_schematic_f(ax, C):
    ax.set_xlim(-0.18, 1.28)
    ax.set_ylim(-0.08, 1.00)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    r = 0.132
    c1, c2, c3 = (0.06, 0.43), (0.43, 0.49), (0.79, 0.43)
    _draw_lead(ax, 1.16, 0.43, "right", C["electrode"])
    ax.plot([c3[0] + r, 1.00], [0.43, 0.43], color="#1A1A1A", lw=1.0, linestyle=(0, (2.5, 2.0)), zorder=1)
    for cxy, spin in [(c1, True), (c2, False), (c3, True)]:
        ax.add_patch(Circle(cxy, r, facecolor="none", edgecolor=C["circle"], lw=1.75, linestyle=(0, (3.8, 2.2)), zorder=3))
        if spin:
            _draw_spin_arrows(ax, cxy[0], cxy[1], r, C["arrow"])
    _draw_coupling_arcs(ax, c1, c2, r, r"$t_1$", r"$\Delta_1$", color="#1A1A1A", alpha=1.0)
    _draw_coupling_arcs(ax, c2, c3, r, r"$t_2$", r"$\Delta_2$", color="#1A1A1A", alpha=1.0)


def _build_stability_map(
    x_lim, y_lim,
    xv1, xv2, yh1, yh2,
    v_w1, v_w2, h_w1, h_w2,
    v_amp1, v_amp2, h_amp1, h_amp2,
    cap_shifts, anti_gaps,
    vmax, seed=0, jitter=0.0, n_pix=220,
    v_tilt=(0.0, 0.0), h_tilt=(0.0, 0.0),
    seg_boost=None,
):
    """Synthesize a realistic charge stability conductance map with honeycomb
    capacitive shifts, hyperbolic avoided crossings, and subtle scan noise."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(x_lim[0], x_lim[1], n_pix)
    ys = np.linspace(y_lim[0], y_lim[1], n_pix)
    X, Y = np.meshgrid(xs, ys)

    # Normalize coordinates to [0, 1] inside plot window for clean coupling math
    Xn = (X - x_lim[0]) / (x_lim[1] - x_lim[0])
    Yn = (Y - y_lim[0]) / (y_lim[1] - y_lim[0])

    x1 = (xv1 - x_lim[0]) / (x_lim[1] - x_lim[0])
    x2 = (xv2 - x_lim[0]) / (x_lim[1] - x_lim[0])
    y1 = (yh1 - y_lim[0]) / (y_lim[1] - y_lim[0])
    y2 = (yh2 - y_lim[0]) / (y_lim[1] - y_lim[0])

    # Small row-wise horizontal experimental scan jitter
    if jitter > 0.0:
        row_j = np.zeros(n_pix)
        for i in range(1, n_pix):
            row_j[i] = 0.72 * row_j[i - 1] + rng.normal(0.0, jitter)
        Xn = Xn + row_j[:, None]

    # Smooth capacitive step functions across each crossing
    s_y1 = 0.5 * (1.0 + np.tanh((Yn - y1) / 0.032))
    s_y2 = 0.5 * (1.0 + np.tanh((Yn - y2) / 0.032))
    s_x1 = 0.5 * (1.0 + np.tanh((Xn - x1) / 0.032))
    s_x2 = 0.5 * (1.0 + np.tanh((Xn - x2) / 0.032))

    sx1, sx2, sy1, sy2 = cap_shifts
    xv1_eff = x1 + sx1 * s_y1 + 0.45 * sx1 * s_y2 + v_tilt[0] * (Yn - 0.5)
    xv2_eff = x2 + sx2 * s_y1 + 0.55 * sx2 * s_y2 + v_tilt[1] * (Yn - 0.5)
    yh1_eff = y1 + sy1 * s_x1 + 0.55 * sy1 * s_x2 + h_tilt[0] * (Xn - 0.5)
    yh2_eff = y2 + sy2 * s_x1 + 0.65 * sy2 * s_x2 + h_tilt[1] * (Xn - 0.5)

    # Signed distances to the two vertical and two horizontal transitions
    dv1 = Xn - xv1_eff
    dv2 = Xn - xv2_eff
    dh1 = Yn - yh1_eff
    dh2 = Yn - yh2_eff

    # Apply local avoided crossings at all 4 intersections (ll, lr, ul, ur)
    def lor(d, w):
        return 1.0 / (1.0 + (d / w) ** 2) ** 1.15

    # Local curved resonance distortion around each crossing
    def ac_field(dv, dh, gap, wv, wh, av, ah):
        if gap <= 0:
            return av * lor(dv, wv) + ah * lor(dh, wh)
        # Hybridized branch eigenvalues of 2-level crossing
        d_plus = 0.5 * (dv + dh + np.sqrt((dv - dh) ** 2 + gap ** 2))
        d_minus = 0.5 * (dv + dh - np.sqrt((dv - dh) ** 2 + gap ** 2))
        # Blend only near intersection using soft Gaussian envelope
        r2 = (dv / 0.14) ** 2 + (dh / 0.14) ** 2
        blend = np.exp(-r2)
        g_loc = 0.85 * (av + ah) * 0.5 * (lor(d_plus, np.hypot(wv, wh) * 0.68) + lor(d_minus, np.hypot(wv, wh) * 0.68))
        return blend * g_loc

    # Base lines with slight amplitude modulation across charge sectors
    g_v1 = v_amp1 * (0.78 + 0.25 * (1.0 - s_y2)) * lor(dv1, v_w1)
    g_v2 = v_amp2 * (0.95 + 0.16 * s_y1) * lor(dv2, v_w2)
    g_h1 = h_amp1 * (0.70 + 0.35 * s_x1) * lor(dh1, h_w1)
    g_h2 = h_amp2 * (0.55 + 0.55 * s_x2) * lor(dh2, h_w2)

    G = np.maximum.reduce([g_v1, g_v2, g_h1, g_h2]) + 0.22 * (g_v1 + g_v2 + g_h1 + g_h2)

    # Add avoided-crossing hybridization ridges & corner rounding
    g_ll, g_lr, g_ul, g_ur = anti_gaps
    G += 0.36 * ac_field(dv1, dh1, g_ll, v_w1, h_w1, v_amp1, h_amp1)
    G += 0.42 * ac_field(dv2, dh1, g_lr, v_w2, h_w1, v_amp2, h_amp1)
    G += 0.32 * ac_field(dv1, dh2, g_ul, v_w1, h_w2, v_amp1, h_amp2)
    G += 0.44 * ac_field(dv2, dh2, g_ur, v_w2, h_w2, v_amp2, h_amp2)

    # Optional sector-specific darkening/fading to match exact experimental contrast
    if seg_boost is not None:
        G = G * seg_boost(Xn, Yn, s_x1, s_x2, s_y1, s_y2)

    # Broad faint thermal tail along the dominant vertical resonance + fine scan noise
    G += 0.045 * vmax * np.exp(-0.5 * (dv2 / 0.055) ** 2)
    G += rng.normal(0.0, 0.008 * vmax, size=G.shape)
    # Tiny horizontal row-bias stripe mimicking lock-in measurement drift
    row_drift = rng.normal(0.0, 0.011 * vmax, size=(n_pix, 1))
    G += row_drift

    # Subtle cream glow baseline
    G = np.clip(G, 0.0, vmax * 1.02)
    return G


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C, cmap = _resolve_theme()

    # Exact aspect ratio matching 1814 x 632 (AR = 2.8703)
    fig = plt.figure(figsize=(12.0, 4.18), facecolor="#FFFFFF")

    # Left column: panel a (top), panel b & c (bottom)
    ax_a = fig.add_axes([0.006, 0.470, 0.340, 0.505])
    ax_b = fig.add_axes([0.006, 0.025, 0.162, 0.415])
    ax_c = fig.add_axes([0.178, 0.025, 0.168, 0.415])
    _draw_panel_a(ax_a, C)
    _draw_panel_b(ax_b, C)
    _draw_panel_c(ax_c, C)

    # Right columns exact square heatmaps aligned to reference pixel grid
    hm_y0, hm_h = 0.155, 0.448
    cols = [
        ("d", 0.410, 0.156),
        ("e", 0.581, 0.156),
        ("f", 0.818, 0.156),
    ]

    # Top dot-chain schematics (wider bounds so zero clipping on electrodes/faint dots)
    ax_sd = fig.add_axes([0.394, 0.708, 0.184, 0.275])
    ax_se = fig.add_axes([0.567, 0.708, 0.184, 0.275])
    ax_sf = fig.add_axes([0.804, 0.708, 0.184, 0.275])
    _draw_top_schematic_d(ax_sd, C)
    _draw_top_schematic_e(ax_se, C)
    _draw_top_schematic_f(ax_sf, C)

    # Horizontal colorbars with conductance labels on the left & ticks above
    cb_specs = [
        (0.479, 0.630, 0.087, 0.027, 0.275, [0.1, 0.2], ["0.1", "0.2"], r"$g_{\mathrm{LL}}\left(\frac{2e^2}{h}\right)$", 0.442),
        (0.650, 0.630, 0.087, 0.027, 0.105, [0.04, 0.08], ["0.04", "0.08"], r"$g_{\mathrm{RR}}\left(\frac{2e^2}{h}\right)$", 0.612),
        (0.887, 0.630, 0.087, 0.027, 0.075, [0.03, 0.06], ["0.03", "0.06"], r"$g_{\mathrm{RR}}\left(\frac{2e^2}{h}\right)$", 0.849),
    ]
    for cx, cy, cw, ch, vmax, cticks, clbls, g_lbl, gx in cb_specs:
        ax_cb = fig.add_axes([cx, cy, cw, ch])
        grad = np.linspace(0, vmax, 256)[None, :]
        ax_cb.imshow(grad, aspect="auto", cmap=cmap, vmin=0, vmax=vmax, extent=[0, vmax, 0, 1])
        ax_cb.set_yticks([])
        ax_cb.xaxis.tick_top()
        ax_cb.set_xticks(cticks)
        ax_cb.set_xticklabels(clbls, fontsize=8.3)
        ax_cb.tick_params(axis="x", which="major", direction="out", length=2.8, width=0.8, pad=2.0)
        for sp in ax_cb.spines.values():
            sp.set_linewidth(0.8)
            sp.set_color("#1A1A1A")
        fig.text(gx, cy + 0.020, g_lbl, fontsize=9.8, ha="center", va="center")

    # ---- Panel d heatmap ----
    ax_d = fig.add_axes([cols[0][1], hm_y0, cols[0][2], hm_h])
    xd_lim, yd_lim = (0.386, 0.405), (0.240, 0.265)
    def boost_d(xn, yn, sx1, sx2, sy1, sy2):
        # Match faint left segment of upper line and extra dark middle-right vertical curve
        b = np.ones_like(xn)
        b *= 0.80 + 0.28 * (1.0 - np.exp(-((xn - 0.72) / 0.14) ** 2) * (1.0 - yn))
        b *= 0.58 + 0.52 * sy1 + 0.10 * (1.0 - sy1) * sx2
        return np.where(yn > 0.72, 0.62 + 0.48 * sx2, b)
    Gd = _build_stability_map(
        xd_lim, yd_lim,
        xv1=0.3915, xv2=0.3996, yh1=0.2446, yh2=0.2602,
        v_w1=0.015, v_w2=0.020, h_w1=0.018, h_w2=0.016,
        v_amp1=0.14, v_amp2=0.22, h_amp1=0.11, h_amp2=0.095,
        cap_shifts=(0.042, 0.048, -0.025, 0.018),
        anti_gaps=(0.055, 0.068, 0.048, 0.072),
        vmax=0.275, seed=11, jitter=0.0004, n_pix=250,
        v_tilt=(0.01, 0.03), h_tilt=(0.0, 0.015),
        seg_boost=boost_d,
    )
    ax_d.imshow(Gd, origin="lower", extent=[xd_lim[0], xd_lim[1], yd_lim[0], yd_lim[1]],
                cmap=cmap, vmin=0.0, vmax=0.275, aspect="auto", interpolation="bilinear")
    ax_d.set_xticks([0.39, 0.40])
    ax_d.set_yticks([0.24, 0.25, 0.26])
    ax_d.set_xlabel(r"$V_{\mathrm{QD1}}\ (\mathrm{V})$", fontsize=9.8, labelpad=3.5)
    ax_d.set_ylabel(r"$V_{\mathrm{QD2}}\ (\mathrm{V})$", fontsize=9.8, labelpad=3.5)
    ax_d.tick_params(labelsize=8.6, direction="out", length=3.2, width=0.85, pad=3.0)
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.85)
    ax_d.text(0.065, 0.94, "d", transform=ax_d.transAxes, fontsize=11.0, fontweight="bold", ha="left", va="top")
    for txt, px, py in [
        (r"$|120\rangle$", 0.3955, 0.2626), (r"$|220\rangle$", 0.4030, 0.2626),
        (r"$|010\rangle$", 0.3886, 0.2520), (r"$|110\rangle$", 0.3957, 0.2520), (r"$|210\rangle$", 0.4030, 0.2520),
        (r"$|000\rangle$", 0.3886, 0.2421), (r"$|100\rangle$", 0.3957, 0.2421), (r"$|200\rangle$", 0.4030, 0.2421),
    ]:
        ax_d.text(px, py, txt, fontsize=8.8, ha="center", va="center", color="#1A1A1A")

    # ---- Panel e heatmap ----
    ax_e = fig.add_axes([cols[1][1], hm_y0, cols[1][2], hm_h])
    xe_lim, ye_lim = (0.222, 0.243), (0.240, 0.265)
    Ge = _build_stability_map(
        xe_lim, ye_lim,
        xv1=0.2286, xv2=0.2361, yh1=0.2446, yh2=0.2600,
        v_w1=0.025, v_w2=0.028, h_w1=0.026, h_w2=0.024,
        v_amp1=0.048, v_amp2=0.088, h_amp1=0.042, h_amp2=0.045,
        cap_shifts=(0.030, 0.044, -0.028, -0.020),
        anti_gaps=(0.070, 0.082, 0.068, 0.080),
        vmax=0.105, seed=23, jitter=0.0009, n_pix=250,
        v_tilt=(0.00, -0.035), h_tilt=(-0.01, -0.015),
    )
    ax_e.imshow(Ge, origin="lower", extent=[xe_lim[0], xe_lim[1], ye_lim[0], ye_lim[1]],
                cmap=cmap, vmin=0.0, vmax=0.105, aspect="auto", interpolation="bilinear")
    ax_e.set_xticks([0.23, 0.24])
    ax_e.set_yticks([0.24, 0.25, 0.26])
    ax_e.set_yticklabels([])
    ax_e.set_xlabel(r"$V_{\mathrm{QD3}}\ (\mathrm{V})$", fontsize=9.8, labelpad=3.5)
    ax_e.tick_params(labelsize=8.6, direction="out", length=3.2, width=0.85, pad=3.0)
    for sp in ax_e.spines.values():
        sp.set_linewidth(0.85)
    ax_e.text(0.065, 0.94, "e", transform=ax_e.transAxes, fontsize=11.0, fontweight="bold", ha="left", va="top")
    for txt, px, py in [
        (r"$|021\rangle$", 0.2325, 0.2626), (r"$|022\rangle$", 0.2403, 0.2626),
        (r"$|010\rangle$", 0.2251, 0.2520), (r"$|011\rangle$", 0.2325, 0.2520), (r"$|012\rangle$", 0.2403, 0.2520),
        (r"$|000\rangle$", 0.2251, 0.2421), (r"$|001\rangle$", 0.2325, 0.2421), (r"$|002\rangle$", 0.2403, 0.2421),
    ]:
        ax_e.text(px, py, txt, fontsize=8.8, ha="center", va="center", color="#1A1A1A")

    # ---- Panel f heatmap ----
    ax_f = fig.add_axes([cols[2][1], hm_y0, cols[2][2], hm_h])
    xf_lim, yf_lim = (0.222, 0.243), (0.386, 0.405)
    Gf = _build_stability_map(
        xf_lim, yf_lim,
        xv1=0.2286, xv2=0.2361, yh1=0.3914, yh2=0.4000,
        v_w1=0.025, v_w2=0.026, h_w1=0.022, h_w2=0.019,
        v_amp1=0.036, v_amp2=0.062, h_amp1=0.026, h_amp2=0.018,
        cap_shifts=(0.012, 0.040, -0.008, -0.006),
        anti_gaps=(0.058, 0.072, 0.042, 0.060),
        vmax=0.075, seed=37, jitter=0.0010, n_pix=250,
        v_tilt=(0.00, 0.010), h_tilt=(0.0, 0.0),
    )
    ax_f.imshow(Gf, origin="lower", extent=[xf_lim[0], xf_lim[1], yf_lim[0], yf_lim[1]],
                cmap=cmap, vmin=0.0, vmax=0.075, aspect="auto", interpolation="bilinear")
    ax_f.set_xticks([0.23, 0.24])
    ax_f.set_yticks([0.39, 0.40])
    ax_f.set_xlabel(r"$V_{\mathrm{QD3}}\ (\mathrm{V})$", fontsize=9.8, labelpad=3.5)
    ax_f.set_ylabel(r"$V_{\mathrm{QD1}}\ (\mathrm{V})$", fontsize=9.8, labelpad=3.5)
    ax_f.tick_params(labelsize=8.6, direction="out", length=3.2, width=0.85, pad=3.0)
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.85)
    ax_f.text(0.065, 0.94, "f", transform=ax_f.transAxes, fontsize=11.0, fontweight="bold", ha="left", va="top")
    for txt, px, py in [
        (r"$|211\rangle$", 0.2325, 0.4027), (r"$|212\rangle$", 0.2403, 0.4027),
        (r"$|110\rangle$", 0.2251, 0.3958), (r"$|111\rangle$", 0.2325, 0.3958), (r"$|112\rangle$", 0.2403, 0.3958),
        (r"$|010\rangle$", 0.2251, 0.3883), (r"$|011\rangle$", 0.2325, 0.3883), (r"$|012\rangle$", 0.2403, 0.3883),
    ]:
        ax_f.text(px, py, txt, fontsize=8.8, ha="center", va="center", color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
