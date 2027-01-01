# -*- coding: utf-8 -*-
"""1:1 publication-grade Matplotlib replication of d00268 (Nat Chem Fig. 3):
Potential-energy profile with 3D ball-and-stick node complexes, reaction-state
scheme, kinetic absorbance traces, 2D relief spectral map, and 3D spectral surface.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.colors import LightSource
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Wedge
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color & theme handling (exact original defaults + dynamic recolor hooks)
# ---------------------------------------------------------------------------
def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env)

    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            base = list(pal)
            while len(pal) < 8:
                pal.extend(base)
        c_red = pal[0]
        c_blue = pal[1]
        c_green = pal[2]
        c_emerald = pal[3]
        c_teal = pal[4]
        c_yellow = pal[5]
        c_olive = pal[6]
        c_violet = pal[7]
        c_orange = pal[0]
        c_pink = pal[5]
    else:
        c_red = "#C8342F"
        c_blue = "#1C4DB2"
        c_green = "#228B3B"
        c_emerald = "#0D9B68"
        c_teal = "#19CAB0"
        c_yellow = "#DBD90C"
        c_olive = "#799409"
        c_violet = "#9B74C4"
        c_orange = "#E87A1E"
        c_pink = "#E7A5AE"

    if cmap_env:
        spec_cmap = plt.get_cmap(cmap_env)
    elif recolor:
        spec_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolored_spec",
            ["#1D2B3A", c_teal, c_emerald, c_blue, c_olive, c_yellow, c_orange, c_red],
            N=256,
        )
    else:
        spec_cmap = mcolors.LinearSegmentedColormap.from_list(
            "natchem_spec",
            [
                (0.00, "#232C2D"),
                (0.09, "#0E6F6C"),
                (0.16, "#19CAB0"),
                (0.28, "#0FA88A"),
                (0.40, "#0D9B68"),
                (0.54, "#1B7119"),
                (0.68, "#799409"),
                (0.81, "#DBD90C"),
                (0.91, "#F29C14"),
                (1.00, "#E42419"),
            ],
            N=256,
        )

    return dict(
        recolor=recolor,
        red=c_red,
        blue=c_blue,
        green=c_green,
        emerald=c_emerald,
        teal=c_teal,
        yellow=c_yellow,
        olive=c_olive,
        forest="#1B7119" if not recolor else c_emerald,
        violet=c_violet,
        orange=c_orange,
        pink=c_pink,
        salmon="#D9655E" if not recolor else c_red,
        carbon="#E4E5E3",
        gray_mid="#BBC0BC",
        gray_dark="#908D88",
        cmap=spec_cmap,
    )


# ---------------------------------------------------------------------------
# Realistic FTIR-like 2D spectral surface dataset shared by Panels d and e
# ---------------------------------------------------------------------------
def build_spectral_data():
    wn = np.linspace(1540.0, 920.0, 260)  # descending wavenumber (left -> right)
    t = np.linspace(0.0, 100.0, 190)      # time in minutes (0 -> 100)
    WN, T = np.meshgrid(wn, t)

    def g_peak(center, sigma):
        return np.exp(-0.5 * ((WN - center) / sigma) ** 2)

    def sig(t0, k=1.4):
        return 1.0 / (1.0 + np.exp(-k * (T - t0)))

    # Time-phase envelopes matching Panel c kinetic traces
    p1 = 1.0 - sig(15.2, 2.2)                                         # Initial species 1i
    p2 = sig(15.2, 2.2) * (1.0 - sig(31.8, 2.4))                      # Complex 87
    p3_on = sig(31.8, 2.4)
    inter = p3_on * (
        0.95 * np.exp(-(np.maximum(T - 33.2, 0.0)) / 5.6) * sig(32.8, 3.0)
        + 0.14
    )
    prod = p3_on * (1.0 - np.exp(-np.maximum(T - 31.8, 0.0) / 15.5))
    bor_rem = p3_on * (0.16 + 0.84 * np.exp(-np.maximum(T - 31.8, 0.0) / 10.5))

    # Sharp transient surge during reagent B injection (around t=32-37 min)
    surge = np.exp(-0.5 * ((T - 34.4) / 2.6) ** 2)
    add_a_dip = np.exp(-0.5 * ((T - 16.0) / 1.4) ** 2)

    # Static background ridge structure across wavenumber
    Z = np.zeros_like(WN)

    # Phase 1: Initial species (short glowing yellow-green bands at bottom of Panel d)
    Z += p1 * (
        0.056 * g_peak(1406, 12.0)
        + 0.088 * g_peak(1322, 11.0)
        + 0.048 * g_peak(1224, 11.0)
        + 0.036 * g_peak(1152, 12.0)
        + 0.025 * g_peak(1485, 11.0)
        - 0.012 * g_peak(1082, 10.0)
    )

    # Phase 2: Complex 87 (boronate) window (t = 15..32) — cyan shelf with subtle ripples
    Z += p2 * (
        0.024 * g_peak(1485, 12.0)
        + 0.038 * g_peak(1404, 12.0)
        + 0.035 * g_peak(1320, 10.0)
        + 0.030 * g_peak(1242, 11.0)
        + 0.068 * g_peak(1152, 12.0)
        + 0.095 * g_peak(1118, 13.0)
        + 0.055 * g_peak(1008, 11.0)
        - 0.020 * g_peak(1062, 6.5)
        - 0.025 * g_peak(1090, 6.0)
    )

    # Phase 2->3 horizontal shelf ripples matching the iconic lower band in Panel d
    shelf = 0.013 * np.exp(-0.5 * ((T - 23.0) / 4.2) ** 2) * (0.4 + 0.6 * np.sin((WN - 950) / 22.0))
    Z += shelf
    Z += 0.011 * np.exp(-0.5 * ((T - 14.5) / 1.2) ** 2) * np.cos((WN - 1020) / 18.0)

    # Phase 3: Persistent parallel sculpted ridges (t = 32..100) — vivid emerald to yellow
    ridge_base = p3_on * (0.45 + 0.55 * prod + 0.18 * bor_rem)
    Z += ridge_base * (
        0.052 * g_peak(1494, 12.0)
        + 0.036 * g_peak(1462, 10.0)
        + 0.072 * g_peak(1430, 11.0)
        + 0.092 * g_peak(1394, 13.0)
        + 0.068 * g_peak(1352, 10.0)
        + 0.088 * g_peak(1320, 11.0)      # Target product
        + 0.048 * g_peak(1284, 9.5)
        + 0.092 * g_peak(1240, 12.0)
        + 0.068 * g_peak(1195, 9.5)       # Intermediate base ridge
        + 0.088 * g_peak(1148, 15.0)      # Broad tall chartreuse-yellow ridge
        + 0.082 * g_peak(1118, 13.0)
        + 0.052 * g_peak(1022, 10.0)
        + 0.078 * g_peak(1002, 11.0)      # Boronate ridge
        + 0.062 * g_peak(958, 12.0)
    )

    # Tall sharp Intermediate peak (1195 cm^-1) & intense hot red-orange flare (~1122 cm^-1)
    Z += inter * (
        0.062 * g_peak(1195, 8.5)
        + 0.028 * g_peak(1152, 10.5)
        + 0.038 * g_peak(1008, 10.0)
    )
    Z += surge * (
        0.068 * g_peak(1122, 13.0)
        + 0.052 * g_peak(1195, 8.0)
        + 0.028 * g_peak(1058, 8.5)
        - 0.042 * g_peak(1086, 6.8)       # Authentic dark negative trough visible in 3D view
    )
    # Sharp cyan-blue slit near 1054 cm^-1
    Z -= 0.034 * p3_on * g_peak(1054, 5.2)
    Z -= 0.014 * add_a_dip * g_peak(1320, 12.0)

    # Fine realistic texture variation along time (subtle measurement ripples)
    rng = np.random.default_rng(42)
    fine_noise = rng.normal(0.0, 0.0011, size=Z.shape)
    time_ripple = 0.0022 * np.sin(0.37 * T) * g_peak(1148, 35.0)
    Z += fine_noise + time_ripple

    # Clamp gently for crisp visual contrast matching original (a.u. range ~ -0.025..0.155)
    Z = np.clip(Z, -0.026, 0.162)
    return wn, t, WN, T, Z


# ---------------------------------------------------------------------------
# 3D ball-and-stick renderer (CYLview-inspired shaded spheres & depth sorting)
# ---------------------------------------------------------------------------
def _tint(hex_color, factor):
    r, g, b = mcolors.to_rgb(hex_color)
    if factor >= 1.0:
        f = min(factor - 1.0, 1.0)
        return (r + (1 - r) * f, g + (1 - g) * f, b + (1 - b) * f)
    return (r * factor, g * factor, b * factor)


def _draw_shaded_sphere(ax, x, y, radius, color, alpha=1.0, zorder=10, edge="#1A1A1A", lw=0.75):
    """Draw a glossy 3D-shaded sphere using layered circles."""
    # Main body
    ax.add_patch(
        Circle((x, y), radius, facecolor=color, edgecolor=edge, linewidth=lw, alpha=alpha, zorder=zorder)
    )
    # Lower-right subtle shadow crescent
    ax.add_patch(
        Circle(
            (x + 0.10 * radius, y - 0.10 * radius),
            0.80 * radius,
            facecolor=_tint(color, 0.78),
            edgecolor="none",
            alpha=0.32 * alpha,
            zorder=zorder + 0.1,
        )
    )
    # Upper-left mid highlight
    ax.add_patch(
        Circle(
            (x - 0.22 * radius, y + 0.24 * radius),
            0.52 * radius,
            facecolor=_tint(color, 1.42),
            edgecolor="none",
            alpha=0.60 * alpha,
            zorder=zorder + 0.2,
        )
    )
    # Crisp specular glint
    ax.add_patch(
        Circle(
            (x - 0.31 * radius, y + 0.34 * radius),
            0.22 * radius,
            facecolor="#FFFFFF",
            edgecolor="none",
            alpha=0.78 * alpha,
            zorder=zorder + 0.3,
        )
    )


def _draw_3d_complex(ax, cx, cy, scale, atoms, bonds, palette, extra_annotations=None, zbase=20):
    """
    atoms: dict[id -> (dx, dy, dz, kind, r_scale)]
    bonds: list[(id1, id2, style)] where style in {'solid', 'dash_k', 'dash_b', 'dash_r', 'faint'}
    """
    atom_colors = {
        "C": palette["carbon"],
        "C_dark": "#B7BCBA",
        "O": palette["salmon"],
        "N": "#6A82CF" if not palette["recolor"] else palette["blue"],
        "P": palette["orange"],
        "B": palette["pink"],
        "M": palette["violet"],
        "H": "#F7F8F7",
    }
    radii = {
        "C": 0.0094,
        "C_dark": 0.0092,
        "O": 0.0090,
        "N": 0.0095,
        "P": 0.0114,
        "B": 0.0098,
        "M": 0.0112,
        "H": 0.0052,
    }

    def proj(aid):
        dx, dy, dz, kind, rs = atoms[aid]
        px = cx + (dx + 0.14 * dz) * scale
        py = cy + (dy + 0.10 * dz) * scale
        return px, py, dz, kind, rs

    # Sort bonds by average z (back -> front)
    bond_items = []
    for a1, a2, style in bonds:
        x1, y1, z1, _, _ = proj(a1)
        x2, y2, z2, _, _ = proj(a2)
        bond_items.append(((z1 + z2) * 0.5, x1, y1, x2, y2, style))
    bond_items.sort(key=lambda item: item[0])

    for z_avg, x1, y1, x2, y2, style in bond_items:
        alpha = float(np.clip(0.82 + 0.18 * (z_avg / 1.5), 0.28, 1.0))
        if style == "faint":
            alpha = 0.25
        zord = zbase + z_avg * 2.0
        if style == "solid":
            ax.plot([x1, x2], [y1, y2], color="#1E1E1E", lw=2.3, solid_capstyle="round", alpha=alpha, zorder=zord)
            ax.plot([x1, x2], [y1, y2], color="#D6D8D6", lw=0.85, solid_capstyle="round", alpha=alpha * 0.75, zorder=zord + 0.05)
        elif style == "faint":
            ax.plot([x1, x2], [y1, y2], color="#666A68", lw=1.6, solid_capstyle="round", alpha=alpha, zorder=zord)
        elif style == "dash_k":
            ax.plot([x1, x2], [y1, y2], color="#232323", lw=1.7, ls=(0, (2.2, 1.6)), alpha=0.88, zorder=zord + 0.2)
        elif style == "dash_b":
            ax.plot([x1, x2], [y1, y2], color="#4D66B8" if not palette["recolor"] else palette["blue"],
                    lw=2.1, ls=(0, (2.0, 1.5)), alpha=0.95, zorder=zord + 0.3)
        elif style == "dash_r":
            ax.plot([x1, x2], [y1, y2], color="#D45750" if not palette["recolor"] else palette["red"],
                    lw=2.0, ls=(0, (2.0, 1.5)), alpha=0.95, zorder=zord + 0.3)

    # Sort atoms by z
    atom_items = []
    for aid in atoms:
        px, py, dz, kind, rs = proj(aid)
        atom_items.append((dz, px, py, kind, rs))
    atom_items.sort(key=lambda item: item[0])

    for dz, px, py, kind, rs in atom_items:
        alpha = float(np.clip(0.86 + 0.20 * (dz / 1.5), 0.28, 1.0))
        if kind == "H" and dz < -0.5:
            alpha = min(alpha, 0.42)
        edge_col = "#1D1D1D" if alpha > 0.55 else "#7D807E"
        _draw_shaded_sphere(
            ax, px, py, radii[kind] * rs * (scale / 0.14),
            atom_colors[kind], alpha=alpha, zorder=zbase + dz * 2.0 + 0.5,
            edge=edge_col, lw=0.72 if alpha > 0.55 else 0.45
        )

    if extra_annotations:
        for fn in extra_annotations:
            fn(ax, proj)


def _ring_atoms(prefix, cx, cy, cz, r, n, tilt_y=0.9, z_amp=0.35, rot=0.0, kind="C", rs=0.92):
    atoms = {}
    bonds = []
    for i in range(n):
        ang = rot + 2.0 * np.pi * i / n
        ax_ = cx + r * np.cos(ang)
        ay_ = cy + r * np.sin(ang) * tilt_y
        az_ = cz + z_amp * np.sin(ang + 0.4)
        aid = f"{prefix}{i}"
        atoms[aid] = (ax_, ay_, az_, kind, rs)
    for i in range(n):
        bonds.append((f"{prefix}{i}", f"{prefix}{(i + 1) % n}", "solid" if cz >= -0.4 else "faint"))
    return atoms, bonds


def build_ts1_complex():
    atoms = {
        "M": (0.14, 0.14, 0.20, "M", 1.00),
        "P": (-0.11, 0.34, 0.35, "P", 1.02),
        "O_p": (0.04, 0.28, 0.15, "O", 0.96),
        "O_n": (-0.08, 0.14, 0.42, "O", 0.96),
        "N": (-0.06, -0.04, 0.55, "N", 1.02),
        "H_n1": (-0.14, -0.08, 0.62, "H", 0.95),
        "H_n2": (-0.01, -0.10, 0.72, "H", 0.92),
        "B": (0.20, -0.08, 0.35, "B", 1.02),
        "O_b1": (0.35, 0.04, 0.25, "O", 0.98),
        "O_b2": (0.30, -0.22, 0.45, "O", 0.98),
        "C_pin1": (0.50, -0.03, 0.32, "C", 0.96),
        "C_pin2": (0.48, -0.18, 0.40, "C", 0.96),
        "Me1": (0.64, 0.06, 0.20, "C", 0.92),
        "Me2": (0.58, 0.09, 0.52, "C", 0.92),
        "Me3": (0.56, -0.32, 0.58, "C", 0.92),
        "Me4": (0.62, -0.26, 0.18, "C", 0.92),
        "C_bme": (0.14, -0.03, 0.04, "C", 0.95),
        # Migrating alkenyl unit below
        "C_a": (0.06, -0.26, 0.32, "C", 1.00),
        "C_b": (-0.05, -0.35, 0.14, "C", 0.98),
        "C_g": (-0.18, -0.32, -0.04, "C", 0.96),
        "C_m1": (0.05, -0.49, 0.02, "C", 0.92),
        "C_m2": (-0.28, -0.44, -0.18, "C", 0.92),
    }
    bonds = [
        ("P", "O_p", "solid"), ("P", "O_n", "solid"), ("O_n", "N", "solid"),
        ("N", "H_n1", "solid"), ("N", "H_n2", "solid"),
        ("O_p", "M", "dash_k"), ("M", "O_b1", "dash_k"),
        ("B", "O_b1", "solid"), ("B", "O_b2", "solid"),
        ("O_b1", "C_pin1", "solid"), ("O_b2", "C_pin2", "solid"),
        ("C_pin1", "C_pin2", "solid"),
        ("C_pin1", "Me1", "solid"), ("C_pin1", "Me2", "solid"),
        ("C_pin2", "Me3", "solid"), ("C_pin2", "Me4", "solid"),
        ("B", "C_bme", "solid"), ("B", "C_a", "solid"),
        ("C_a", "C_b", "solid"), ("C_b", "C_g", "solid"),
        ("C_b", "C_m1", "solid"), ("C_g", "C_m2", "solid"),
        # TS1 forming/breaking bonds
        ("N", "C_a", "dash_b"), ("N", "C_b", "dash_b"), ("O_n", "C_a", "dash_r"),
    ]
    # Two phenyl rings on P
    r1a, r1b = _ring_atoms("pa", -0.26, 0.62, 0.25, 0.22, 6, tilt_y=0.92, z_amp=0.25, rot=0.2)
    r2a, r2b = _ring_atoms("pb", -0.44, 0.20, 0.15, 0.22, 6, tilt_y=0.80, z_amp=0.35, rot=0.5)
    # Background THF ring on M
    r3a, r3b = _ring_atoms("th", 0.20, 0.36, -0.70, 0.19, 5, tilt_y=0.72, z_amp=0.18, rot=0.3)
    for d in (r1a, r2a, r3a):
        atoms.update(d)
    bonds.extend(r1b + r2b + r3b)
    bonds.extend([("P", "pa4", "solid"), ("P", "pb0", "solid"), ("M", "th2", "dash_k")])
    # Faint back phenyl ring on P
    r4a, r4b = _ring_atoms("pc", -0.28, -0.02, -0.82, 0.20, 6, tilt_y=0.75, z_amp=0.22, rot=0.1)
    atoms.update(r4a)
    bonds.extend(r4b)
    return atoms, bonds


def build_ts2_complex():
    atoms = {
        "M": (0.14, 0.34, 0.25, "M", 1.02),
        "O_thf": (0.04, 0.56, 0.12, "O", 0.96),
        "P": (-0.28, 0.14, 0.42, "P", 1.04),
        "O_p": (-0.16, 0.25, 0.15, "O", 0.96),
        "O_n": (-0.14, 0.34, 0.55, "O", 0.96),
        "N": (-0.19, 0.14, 0.68, "N", 1.02),
        "B": (0.28, 0.02, 0.35, "B", 1.00),
        "O_b1": (0.34, 0.22, 0.26, "O", 0.98),
        "O_b2": (0.40, -0.10, 0.44, "O", 0.98),
        "C_pin1": (0.56, 0.15, 0.22, "C", 0.96),
        "C_pin2": (0.60, -0.02, 0.36, "C", 0.96),
        "Me1": (0.72, 0.24, 0.12, "C", 0.92),
        "Me2": (0.68, 0.22, 0.52, "C", 0.92),
        "Me3": (0.76, -0.10, 0.46, "C", 0.92),
        "Me4": (0.72, -0.12, 0.08, "C", 0.92),
        "C_a": (-0.04, -0.08, 0.36, "C", 1.00),
        "C_b": (0.08, -0.15, 0.18, "C", 0.98),
        "C_g": (0.14, -0.32, 0.02, "C", 0.96),
        "C_m": (-0.10, -0.25, 0.52, "C", 0.92),
    }
    bonds = [
        ("M", "O_thf", "dash_k"), ("M", "O_p", "dash_k"), ("M", "O_b1", "dash_k"),
        ("P", "O_p", "solid"), ("P", "N", "solid"), ("O_n", "N", "solid"),
        ("B", "O_b1", "solid"), ("B", "O_b2", "solid"),
        ("O_b1", "C_pin1", "solid"), ("O_b2", "C_pin2", "solid"),
        ("C_pin1", "C_pin2", "solid"),
        ("C_pin1", "Me1", "solid"), ("C_pin1", "Me2", "solid"),
        ("C_pin2", "Me3", "solid"), ("C_pin2", "Me4", "solid"),
        ("B", "C_a", "solid"), ("B", "C_b", "solid"),
        ("C_a", "C_b", "solid"), ("C_b", "C_g", "solid"), ("C_a", "C_m", "solid"),
        ("N", "C_a", "dash_b"), ("N", "C_b", "dash_b"), ("O_p", "C_b", "dash_r"),
    ]
    r1a, r1b = _ring_atoms("qa", -0.50, -0.16, 0.35, 0.24, 6, tilt_y=0.86, z_amp=0.25, rot=0.35)
    r2a, r2b = _ring_atoms("qb", -0.18, 0.72, -0.05, 0.19, 5, tilt_y=0.85, z_amp=0.22, rot=0.1)
    r3a, r3b = _ring_atoms("qc", 0.24, 0.58, -0.68, 0.18, 5, tilt_y=0.72, z_amp=0.20, rot=0.4)
    for d in (r1a, r2a, r3a):
        atoms.update(d)
    bonds.extend(r1b + r2b + r3b)
    bonds.extend([("P", "qa1", "solid"), ("O_thf", "qb4", "solid"), ("M", "qc2", "dash_k")])
    return atoms, bonds


def build_s2_complex():
    atoms = {
        "M": (-0.02, 0.18, 0.25, "M", 1.00),
        "O_thf": (-0.05, 0.44, 0.10, "O", 0.96),
        "P": (-0.18, -0.26, 0.42, "P", 1.02),
        "O_p": (-0.08, -0.08, 0.24, "O", 0.96),
        "O_n": (-0.34, -0.24, 0.56, "O", 0.96),
        "N": (-0.50, -0.32, 0.65, "N", 1.00),
        "H_n": (-0.54, -0.46, 0.70, "H", 0.92),
        "B": (0.28, 0.04, 0.34, "B", 1.00),
        "O_b1": (0.26, 0.26, 0.22, "O", 0.96),
        "O_b2": (0.46, 0.10, 0.44, "O", 0.96),
        "C_pin1": (0.46, 0.34, 0.20, "C", 0.96),
        "C_pin2": (0.60, 0.22, 0.34, "C", 0.96),
        "Me1": (0.50, 0.52, 0.06, "C", 0.92),
        "Me2": (0.60, 0.42, 0.50, "C", 0.92),
        "Me3": (0.76, 0.12, 0.42, "C", 0.92),
        "Me4": (0.74, 0.16, 0.05, "C", 0.92),
        "C_a": (0.22, -0.14, 0.26, "C", 0.98),
        "C_b": (0.36, -0.22, 0.12, "C", 0.96),
        "C_g": (0.04, -0.18, 0.14, "C", 0.94),
    }
    bonds = [
        ("M", "O_thf", "dash_k"), ("M", "O_p", "dash_k"), ("M", "O_b1", "dash_k"),
        ("P", "O_p", "solid"), ("P", "O_n", "solid"), ("O_n", "N", "solid"), ("N", "H_n", "solid"),
        ("B", "O_b1", "solid"), ("B", "O_b2", "solid"),
        ("O_b1", "C_pin1", "solid"), ("O_b2", "C_pin2", "solid"),
        ("C_pin1", "C_pin2", "solid"),
        ("C_pin1", "Me1", "solid"), ("C_pin1", "Me2", "solid"),
        ("C_pin2", "Me3", "solid"), ("C_pin2", "Me4", "solid"),
        ("B", "C_a", "solid"), ("C_a", "C_b", "solid"), ("C_a", "C_g", "solid"),
    ]
    r1a, r1b = _ring_atoms("sa", -0.24, -0.58, 0.25, 0.22, 6, tilt_y=0.78, z_amp=0.25, rot=0.2)
    r2a, r2b = _ring_atoms("sb", -0.38, 0.18, 0.10, 0.20, 6, tilt_y=0.80, z_amp=0.22, rot=0.5)
    r3a, r3b = _ring_atoms("sc", 0.02, 0.56, -0.60, 0.18, 5, tilt_y=0.72, z_amp=0.20, rot=0.3)
    for d in (r1a, r2a, r3a):
        atoms.update(d)
    bonds.extend(r1b + r2b + r3b)
    bonds.extend([("P", "sa1", "solid"), ("M", "sc2", "dash_k"), ("O_thf", "sc3", "faint")])
    return atoms, bonds


def build_s3_complex():
    atoms = {
        "M": (0.04, 0.02, 0.26, "M", 1.00),
        "P": (-0.12, 0.34, 0.38, "P", 1.02),
        "O_p": (-0.02, 0.20, 0.18, "O", 0.96),
        "B": (0.28, -0.10, 0.32, "B", 1.00),
        "O_b1": (0.36, 0.10, 0.22, "O", 0.96),
        "O_b2": (0.44, -0.22, 0.44, "O", 0.96),
        "C_pin1": (0.58, 0.04, 0.22, "C", 0.96),
        "C_pin2": (0.62, -0.14, 0.36, "C", 0.96),
        "Me1": (0.72, 0.12, 0.10, "C", 0.92),
        "Me2": (0.70, 0.12, 0.48, "C", 0.92),
        "Me3": (0.78, -0.22, 0.46, "C", 0.92),
        "Me4": (0.76, -0.22, 0.08, "C", 0.92),
        "N": (-0.04, -0.34, 0.56, "N", 0.98),
        "C_a": (0.14, -0.38, 0.40, "C", 0.96),
        "C_b": (0.28, -0.44, 0.26, "C", 0.94),
        "C_m": (0.06, -0.54, 0.22, "C", 0.92),
    }
    bonds = [
        ("M", "O_p", "dash_k"), ("M", "O_b1", "dash_k"), ("P", "O_p", "solid"),
        ("B", "O_b1", "solid"), ("B", "O_b2", "solid"),
        ("O_b1", "C_pin1", "solid"), ("O_b2", "C_pin2", "solid"),
        ("C_pin1", "C_pin2", "solid"),
        ("C_pin1", "Me1", "solid"), ("C_pin1", "Me2", "solid"),
        ("C_pin2", "Me3", "solid"), ("C_pin2", "Me4", "solid"),
        ("B", "C_a", "solid"), ("N", "C_a", "solid"), ("N", "C_b", "solid"),
        ("C_a", "C_b", "solid"), ("C_a", "C_m", "solid"),
    ]
    r1a, r1b = _ring_atoms("ta", -0.46, 0.52, 0.20, 0.22, 6, tilt_y=0.78, z_amp=0.25, rot=0.2)
    r2a, r2b = _ring_atoms("tb", 0.06, 0.62, 0.12, 0.22, 6, tilt_y=0.76, z_amp=0.22, rot=0.4)
    r3a, r3b = _ring_atoms("tc", 0.16, 0.24, -0.68, 0.18, 5, tilt_y=0.72, z_amp=0.18, rot=0.3)
    for d in (r1a, r2a, r3a):
        atoms.update(d)
    bonds.extend(r1b + r2b + r3b)
    bonds.extend([("P", "ta1", "solid"), ("P", "tb4", "solid"), ("M", "tc2", "dash_k")])
    return atoms, bonds


# ---------------------------------------------------------------------------
# Crisp 2D skeletal chemical diagram helpers (Panels a & b)
# ---------------------------------------------------------------------------
def _draw_pin_group(ax, x_b, y_b, scale, green_col, side="right", fontsize=6.4, lw=1.05):
    """Draw a clean 5-membered dioxaborolane (Bpin) substituent anchored at B."""
    sgn = 1.0 if side == "right" else -1.0
    o1 = (x_b + sgn * 0.017 * scale, y_b + 0.016 * scale)
    o2 = (x_b + sgn * 0.017 * scale, y_b - 0.016 * scale)
    c1 = (x_b + sgn * 0.036 * scale, y_b + 0.010 * scale)
    c2 = (x_b + sgn * 0.036 * scale, y_b - 0.010 * scale)

    ax.plot([x_b, o1[0]], [y_b, o1[1]], color=green_col, lw=lw, zorder=15)
    ax.plot([x_b, o2[0]], [y_b, o2[1]], color=green_col, lw=lw, zorder=15)
    ax.plot([o1[0], c1[0]], [o1[1], c1[1]], color=green_col, lw=lw, zorder=15)
    ax.plot([o2[0], c2[0]], [o2[1], c2[1]], color=green_col, lw=lw, zorder=15)
    ax.plot([c1[0], c2[0]], [c1[1], c2[1]], color=green_col, lw=lw, zorder=15)

    # Me branches
    m1 = (c1[0] + sgn * 0.008 * scale, c1[1] + 0.017 * scale)
    m2 = (c1[0] + sgn * 0.018 * scale, c1[1] + 0.006 * scale)
    m3 = (c2[0] + sgn * 0.008 * scale, c2[1] - 0.017 * scale)
    m4 = (c2[0] + sgn * 0.018 * scale, c2[1] - 0.006 * scale)
    for ca, ma in ((c1, m1), (c1, m2), (c2, m3), (c2, m4)):
        ax.plot([ca[0], ma[0]], [ca[1], ma[1]], color=green_col, lw=lw * 0.9, zorder=15)

    # Text labels
    ax.text(o1[0], o1[1], "O", color=green_col, fontsize=fontsize, ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"), zorder=16)
    ax.text(o2[0], o2[1], "O", color=green_col, fontsize=fontsize, ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"), zorder=16)
    ax.text(m1[0], m1[1] + 0.003 * scale, "Me", color=green_col, fontsize=fontsize * 0.85,
            ha="center", va="bottom", zorder=16)
    ax.text(m2[0] + sgn * 0.003 * scale, m2[1], "Me", color=green_col, fontsize=fontsize * 0.85,
            ha="left" if sgn > 0 else "right", va="center", zorder=16)
    ax.text(m3[0], m3[1] - 0.003 * scale, "Me", color=green_col, fontsize=fontsize * 0.85,
            ha="center", va="top", zorder=16)
    ax.text(m4[0] + sgn * 0.003 * scale, m4[1], "Me", color=green_col, fontsize=fontsize * 0.85,
            ha="left" if sgn > 0 else "right", va="center", zorder=16)


def _draw_cyclohexene(ax, cx, cy, r, lw=1.1, double_bond=True, color="#1D1D1D"):
    pts = []
    for i in range(6):
        ang = np.pi / 2 + i * np.pi / 3
        pts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))
    for i in range(6):
        p1, p2 = pts[i], pts[(i + 1) % 6]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, solid_capstyle="round", zorder=15)
    if double_bond:
        # inner parallel bond on top-right edge (pts[0] -> pts[5])
        p1, p2 = pts[0], pts[5]
        v1 = (cx + 0.80 * (p1[0] - cx), cy + 0.80 * (p1[1] - cy))
        v2 = (cx + 0.80 * (p2[0] - cx), cy + 0.80 * (p2[1] - cy))
        ax.plot([v1[0], v2[0]], [v1[1], v2[1]], color=color, lw=lw * 0.9, solid_capstyle="round", zorder=15)
    return pts


# ---------------------------------------------------------------------------
# Panel Builders
# ---------------------------------------------------------------------------
def draw_panel_a(fig, pal):
    ax = fig.add_axes([0.055, 0.455, 0.935, 0.515])
    ax.set_facecolor("none")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-102, 18)

    # Energy profile coordinates
    # States: S1(0), S2(-5.0), TS1(12.2), S3(-60.2), TS2(-40.6), P(-92.6)
    segs = [
        ("S1", 0.045, 0.095, 0.0, "0"),
        ("S2", 0.215, 0.265, -5.0, "−5.0"),
        ("TS1", 0.415, 0.465, 12.2, "12.2"),
        ("S3", 0.578, 0.628, -60.2, "−60.2"),
        ("TS2", 0.728, 0.778, -40.6, "−40.6"),
        ("P", 0.880, 0.930, -92.6, "−92.6"),
    ]

    # Smooth spline-like energy path between plateaus
    def smooth_connect(x0, y0, x1, y1, n=50):
        xs = np.linspace(x0, x1, n)
        u = (xs - x0) / (x1 - x0)
        ys = y0 + (y1 - y0) * (3 * u ** 2 - 2 * u ** 3)
        return xs, ys

    path_color = "#111111" if not pal["recolor"] else pal["blue"]
    for i in range(len(segs) - 1):
        _, _, x1, y1, _ = segs[i]
        _, x2, _, y2, _ = segs[i + 1]
        xs, ys = smooth_connect(x1, y1, x2, y2, 60)
        ax.plot(xs, ys, color=path_color, lw=1.65, solid_capstyle="round", zorder=5)

    for label, x0, x1, y0, val_txt in segs:
        ax.plot([x0, x1], [y0, y0], color="#0E0E0E", lw=2.8, solid_capstyle="butt", zorder=6)
        xm = 0.5 * (x0 + x1)
        ax.text(xm, y0 + 2.2, label, fontsize=8.4, fontweight="bold", ha="center", va="bottom", color="#111111", zorder=7)
        ax.text(xm, y0 - 2.3, val_txt, fontsize=8.0, ha="center", va="top", color="#111111", zorder=7)

    # Curved reagent entry arrow near S1->S2
    arr_entry = FancyArrowPatch(
        (0.112, -13.5), (0.148, -1.8),
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>,head_length=3.5,head_width=2.0",
        lw=1.0, color="#1A1A1A", zorder=6,
    )
    ax.add_patch(arr_entry)
    ax.text(0.112, -14.8, "试剂 B", fontsize=7.8, fontweight="bold", ha="center", va="top", color="#111111")

    # Left y-axis styling (matches original: only left spine, ticks 0, -20, -40, -60, -80)
    ax.set_yticks([0, -20, -40, -60, -80])
    ax.set_yticklabels(["0", "−20", "−40", "−60", "−80"], fontsize=8.6, color="#111111")
    ax.set_xticks([])
    ax.set_ylabel(r"相对势能 $\Delta G_{\mathrm{rel}}$ (kcal mol$^{-1}$)", fontsize=9.8, labelpad=6, color="#111111")
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.tick_params(axis="y", length=3.5, width=0.85, color="#1A1A1A", pad=4)

    # Overlay axes in figure-aspect-preserving coordinates [0..1] x [0..1] for crisp circular spheres
    # Use a dedicated transparent axes matching panel a exact bbox with equal aspect
    box = ax.get_position()
    fig_w, fig_h = fig.get_size_inches()
    asp = (box.height * fig_h) / (box.width * fig_w)
    ax_mol = fig.add_axes([box.x0, box.y0, box.width, box.height])
    ax_mol.set_facecolor("none")
    ax_mol.set_xlim(0.0, 1.0)
    ax_mol.set_ylim(0.0, asp)
    ax_mol.axis("off")

    # 3D complexes placed cleanly in empty regions with zero overlap
    ts1_atoms, ts1_bonds = build_ts1_complex()
    _draw_3d_complex(ax_mol, 0.392, 0.342 * asp / 0.53, 0.130, ts1_atoms, ts1_bonds, pal)
    ax_mol.text(0.318, 0.292 * asp / 0.53, "TS1", fontsize=8.4, fontweight="bold", ha="center", va="center")
    # Bond-distance callouts for TS1
    ax_mol.plot([0.392, 0.368], [0.304 * asp / 0.53, 0.246 * asp / 0.53], color=pal["red"], lw=0.75, zorder=35)
    ax_mol.plot([0.402, 0.432], [0.302 * asp / 0.53, 0.264 * asp / 0.53], color=pal["red"], lw=0.75, zorder=35)
    ax_mol.text(0.364, 0.236 * asp / 0.53, "2.16 Å", fontsize=7.6, ha="center", va="top", color="#111111")
    ax_mol.text(0.438, 0.254 * asp / 0.53, "2.48 Å", fontsize=7.6, ha="center", va="top", color="#111111")

    ts2_atoms, ts2_bonds = build_ts2_complex()
    _draw_3d_complex(ax_mol, 0.678, 0.422 * asp / 0.53, 0.130, ts2_atoms, ts2_bonds, pal)
    ax_mol.text(0.818, 0.415 * asp / 0.53, "TS2", fontsize=8.4, fontweight="bold", ha="left", va="center")
    ax_mol.plot([0.658, 0.635], [0.382 * asp / 0.53, 0.326 * asp / 0.53], color=pal["red"], lw=0.75, zorder=35)
    ax_mol.plot([0.680, 0.674], [0.382 * asp / 0.53, 0.308 * asp / 0.53], color=pal["red"], lw=0.75, zorder=35)
    ax_mol.text(0.632, 0.316 * asp / 0.53, "2.20 Å", fontsize=7.6, ha="center", va="top", color="#111111")
    ax_mol.text(0.676, 0.298 * asp / 0.53, "2.38 Å", fontsize=7.6, ha="center", va="top", color="#111111")

    s2_atoms, s2_bonds = build_s2_complex()
    _draw_3d_complex(ax_mol, 0.195, 0.118 * asp / 0.53, 0.120, s2_atoms, s2_bonds, pal)

    s3_atoms, s3_bonds = build_s3_complex()
    _draw_3d_complex(ax_mol, 0.742, 0.105 * asp / 0.53, 0.120, s3_atoms, s3_bonds, pal)

    # Equivalence symbols ≡ between 3D ball-and-stick and 2D formulas
    for ex, ey in ((0.292, 0.102), (0.654, 0.098)):
        yy = ey * asp / 0.53
        for dy in (-0.006, 0.0, 0.006):
            ax_mol.plot([ex - 0.014, ex + 0.014], [yy + dy, yy + dy], color="#222222", lw=0.95)

    # Compact 2D skeletal structures inside Panel a (S1, S2, S3, P)
    green_c = pal["green"]
    red_c = pal["red"]
    blue_c = pal["blue"]

    # S1 (far left)
    sx, sy = 0.085, 0.285 * asp / 0.53
    ax_mol.text(sx - 0.014, sy + 0.042, r"$\mathrm{M^+}$", fontsize=7.4, ha="center", va="center")
    ax_mol.text(sx, sy, "B", fontsize=7.6, fontweight="bold", ha="center", va="center")
    ax_mol.text(sx + 0.008, sy + 0.008, "−", fontsize=6.8, ha="left", va="bottom")
    _draw_pin_group(ax_mol, sx + 0.008, sy, 0.85, green_c, side="right", fontsize=5.8, lw=0.95)
    # red methyl wedge below
    ax_mol.plot([sx, sx], [sy - 0.008, sy - 0.032], color=red_c, lw=1.1)
    ax_mol.text(sx, sy - 0.037, "Me", color=red_c, fontsize=6.1, ha="center", va="top")
    # vinyl chain left
    ax_mol.plot([sx - 0.007, sx - 0.025, sx - 0.042], [sy - 0.004, sy - 0.015, sy - 0.004], color="#1A1A1A", lw=1.0)
    ax_mol.plot([sx - 0.025, sx - 0.025], [sy - 0.015, sy - 0.034], color="#1A1A1A", lw=0.95)
    ax_mol.text(sx - 0.025, sy - 0.038, "Me", fontsize=5.8, ha="center", va="top")
    ax_mol.text(sx - 0.045, sy - 0.002, "Me", fontsize=5.8, ha="right", va="center")
    ax_mol.text(sx + 0.002, sy - 0.068, "S1", fontsize=8.4, fontweight="bold", ha="center", va="top")

    # S2 2D formula (bottom center-left)
    s2x, s2y = 0.388, 0.092 * asp / 0.53
    ax_mol.text(s2x, s2y, "B", fontsize=7.5, fontweight="bold", ha="center", va="center")
    _draw_pin_group(ax_mol, s2x + 0.008, s2y, 0.80, green_c, side="right", fontsize=5.6, lw=0.95)
    ax_mol.plot([s2x, s2x], [s2y - 0.008, s2y - 0.028], color=red_c, lw=1.05)
    ax_mol.text(s2x, s2y - 0.033, "Me", color=red_c, fontsize=5.8, ha="center", va="top")
    ax_mol.plot([s2x - 0.007, s2x - 0.024, s2x - 0.038], [s2y - 0.004, s2y - 0.016, s2y - 0.004], color="#1A1A1A", lw=0.95)
    ax_mol.text(s2x - 0.040, s2y - 0.002, "Me", fontsize=5.6, ha="right", va="center")
    ax_mol.text(s2x - 0.014, s2y + 0.033, r"$\mathrm{M^+}$", fontsize=6.9, ha="center", va="center")
    ax_mol.text(s2x - 0.024, s2y + 0.062, r"$\mathrm{L_2P(=O)O}$", fontsize=6.0, ha="center", va="bottom", color="#222222")
    ax_mol.plot([s2x - 0.022, s2x - 0.016], [s2y + 0.058, s2y + 0.042], color="#333333", lw=0.75, ls=(0, (1.5, 1.2)))
    ax_mol.text(s2x - 0.058, s2y + 0.052, r"$\mathrm{NH_2}$", fontsize=5.8, ha="right", va="center", color=blue_c)
    ax_mol.plot([s2x - 0.055, s2x - 0.044], [s2y + 0.054, s2y + 0.061], color="#333333", lw=0.8)
    ax_mol.text(s2x - 0.066, s2y - 0.055, "S2", fontsize=8.4, fontweight="bold", ha="center", va="top")

    # S3 2D formula (bottom center-right)
    s3x, s3y = 0.576, 0.100 * asp / 0.53
    ax_mol.text(s3x, s3y, "B", fontsize=7.5, fontweight="bold", ha="center", va="center")
    _draw_pin_group(ax_mol, s3x + 0.008, s3y, 0.78, green_c, side="right", fontsize=5.6, lw=0.95)
    ax_mol.plot([s3x, s3x], [s3y - 0.008, s3y - 0.026], color=red_c, lw=1.05)
    ax_mol.text(s3x, s3y - 0.031, "Me", color=red_c, fontsize=5.7, ha="center", va="top")
    ax_mol.plot([s3x - 0.007, s3x - 0.024], [s3y - 0.003, s3y - 0.015], color="#1A1A1A", lw=0.95)
    # small 3-membered ring (N-C-C)
    ax_mol.plot([s3x - 0.024, s3x - 0.038, s3x - 0.024], [s3y - 0.015, s3y - 0.028, s3y - 0.038], color="#1A1A1A", lw=0.95)
    ax_mol.text(s3x - 0.044, s3y - 0.029, r"$\mathrm{H_2N^+}$", color=blue_c, fontsize=5.6, ha="right", va="center")
    ax_mol.text(s3x - 0.014, s3y + 0.031, r"$\mathrm{M^+}$", fontsize=6.9, ha="center", va="center")
    ax_mol.text(s3x - 0.034, s3y + 0.056, r"$\mathrm{L_2PO_2^-}$", fontsize=5.9, ha="center", va="bottom", color="#222222")
    ax_mol.plot([s3x - 0.028, s3x - 0.018], [s3y + 0.052, s3y + 0.039], color="#333333", lw=0.75, ls=(0, (1.5, 1.2)))
    ax_mol.text(s3x + 0.068, s3y - 0.052, "S3", fontsize=8.4, fontweight="bold", ha="center", va="top")

    # P 2D formula (far right above P bar)
    px, py = 0.892, 0.165 * asp / 0.53
    ax_mol.text(px + 0.012, py + 0.068, r"$\mathrm{L_2PO_2M}$", fontsize=7.6, ha="center", va="bottom", color="#111111")
    ax_mol.text(px + 0.012, py + 0.052, "+", fontsize=8.0, ha="center", va="center", color="#111111")
    ax_mol.text(px, py, "B", fontsize=7.4, fontweight="bold", ha="center", va="center")
    _draw_pin_group(ax_mol, px + 0.008, py, 0.78, green_c, side="right", fontsize=5.4, lw=0.95)
    ax_mol.plot([px, px], [py - 0.008, py - 0.028], color=red_c, lw=1.05)
    ax_mol.text(px, py - 0.033, "Me", color=red_c, fontsize=5.6, ha="center", va="top")
    ax_mol.plot([px - 0.007, px - 0.024, px - 0.038], [py - 0.002, py - 0.014, py - 0.002], color="#1A1A1A", lw=0.95)
    ax_mol.plot([px - 0.024, px - 0.024], [py - 0.014, py + 0.010], color="#1A1A1A", lw=0.95)
    ax_mol.text(px - 0.024, py + 0.014, r"$\mathrm{NH_2}$", color=blue_c, fontsize=5.9, ha="center", va="bottom")
    ax_mol.text(px - 0.041, py, "Me", fontsize=5.5, ha="right", va="center")

    fig.text(0.012, 0.968, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def draw_panel_b(fig, pal):
    ax = fig.add_axes([0.02, 0.322, 0.96, 0.132])
    ax.set_facecolor("none")
    fig_w, fig_h = fig.get_size_inches()
    asp = (0.132 * fig_h) / (0.96 * fig_w)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, asp)
    ax.axis("off")

    yc = 0.48 * asp
    r = 0.024
    green_c = pal["green"]
    red_c = pal["red"]
    blue_c = pal["blue"]

    # Species 1i
    x1 = 0.12
    p1 = _draw_cyclohexene(ax, x1, yc, r, lw=1.15, double_bond=True)
    ax.plot([p1[5][0], p1[5][0] + 0.014], [p1[5][1], p1[5][1] + 0.010], color=green_c, lw=1.1)
    ax.text(p1[5][0] + 0.016, p1[5][1] + 0.012, "Bpin", color=green_c, fontsize=7.6, ha="left", va="center")
    ax.text(x1, yc - r - 0.010, "(1.0 eq.)", fontsize=7.4, ha="center", va="top", color="#222222")
    ax.text(x1, yc - r - 0.027, "1i", fontsize=8.0, fontweight="bold", ha="center", va="top")
    ax.text(x1, yc - r - 0.044, r"1,320 cm$^{-1}$", fontsize=7.8, color=red_c, ha="center", va="top")
    ax.plot([x1 - 0.028, x1 + 0.028], [yc - r - 0.059, yc - r - 0.059], color=red_c, lw=1.15)

    # Arrow 1
    ax.annotate("", xy=(0.352, yc), xytext=(0.200, yc),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#1A1A1A", lw=1.0))
    ax.text(0.276, yc + 0.020, "试剂 A (1.0 eq.)", fontsize=7.6, ha="center", va="bottom", color=red_c)
    ax.scatter([0.276], [yc], s=32, color=green_c, zorder=20)
    ax.text(0.276, yc - 0.016, "0 ℃, 15 min", fontsize=7.4, ha="center", va="top", color="#1A1A1A")

    # Complex 87 in square brackets
    x2 = 0.400
    p2 = _draw_cyclohexene(ax, x2, yc - 0.008, r * 0.94, lw=1.05, double_bond=True)
    bx2, by2 = p2[5][0] + 0.018, p2[5][1] + 0.014
    ax.plot([p2[5][0], bx2 - 0.005], [p2[5][1], by2 - 0.004], color="#1A1A1A", lw=1.0)
    ax.text(bx2, by2, "B", fontsize=7.6, fontweight="bold", ha="center", va="center")
    ax.text(bx2 + 0.006, by2 + 0.006, "−", fontsize=6.6, ha="left", va="bottom")
    ax.plot([bx2, bx2], [by2 + 0.008, by2 + 0.023], color=red_c, lw=1.05)
    ax.text(bx2, by2 + 0.026, "Ph", color=red_c, fontsize=7.2, ha="center", va="bottom")
    _draw_pin_group(ax, bx2 + 0.006, by2, 0.72, green_c, side="right", fontsize=5.2, lw=0.92)
    ax.text(x2 - 0.022, yc + 0.042, r"$\mathrm{M^+}$", fontsize=7.8, ha="center", va="center")
    # Brackets
    for sgn, xbr in ((-1, x2 - 0.038), (1, x2 + 0.095)):
        ax.plot([xbr - sgn * 0.006, xbr, xbr, xbr - sgn * 0.006],
                [yc - 0.034, yc - 0.034, yc + 0.053, yc + 0.053], color="#1A1A1A", lw=1.0)
    ax.text(x2 + 0.026, yc - r - 0.020, "87", fontsize=8.0, fontweight="bold", ha="center", va="top")
    ax.text(x2 + 0.026, yc - r - 0.036, r"1,008 cm$^{-1}$", fontsize=7.6, color=blue_c, ha="center", va="top")
    ax.plot([x2 - 0.002, x2 + 0.054], [yc - r - 0.050, yc - r - 0.050], color=blue_c, lw=1.15)

    # Arrow 2
    ax.annotate("", xy=(0.598, yc), xytext=(0.506, yc),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#1A1A1A", lw=1.0))
    ax.text(0.552, yc + 0.018, "试剂 B\n(1.05 eq.)", fontsize=7.3, ha="center", va="bottom", color="#1A1A1A")
    ax.scatter([0.552], [yc], s=32, color=blue_c, zorder=20)
    ax.text(0.552, yc - 0.014, "THF, 0 ℃,\n1.5 h", fontsize=7.1, ha="center", va="top", color="#1A1A1A")

    # Intermediate 88 in square brackets
    x3 = 0.646
    p3 = _draw_cyclohexene(ax, x3, yc - 0.008, r * 0.94, lw=1.05, double_bond=False)
    # 3-membered aziridinium fused ring on edge (0,5)
    ax.plot([p3[0][0], p3[0][0] + 0.012], [p3[0][1], p3[0][1] + 0.005], color=blue_c, lw=1.0)
    ax.plot([p3[5][0], p3[0][0] + 0.012], [p3[5][1], p3[0][1] + 0.005], color=blue_c, lw=1.0)
    ax.text(p3[0][0] + 0.012, p3[0][1] + 0.009, r"$\mathrm{H_2N^+}$", color=blue_c, fontsize=6.0, ha="center", va="bottom")
    bx3, by3 = p3[5][0] + 0.018, p3[5][1] + 0.014
    ax.plot([p3[5][0], bx3 - 0.005], [p3[5][1], by3 - 0.004], color="#1A1A1A", lw=1.0)
    ax.text(bx3, by3, "B", fontsize=7.6, fontweight="bold", ha="center", va="center")
    ax.plot([bx3, bx3], [by3 + 0.008, by3 + 0.023], color=red_c, lw=1.05)
    ax.text(bx3, by3 + 0.026, "Ph", color=red_c, fontsize=7.2, ha="center", va="bottom")
    _draw_pin_group(ax, bx3 + 0.006, by3, 0.72, green_c, side="right", fontsize=5.2, lw=0.92)
    for sgn, xbr in ((-1, x3 - 0.036), (1, x3 + 0.095)):
        ax.plot([xbr - sgn * 0.006, xbr, xbr, xbr - sgn * 0.006],
                [yc - 0.034, yc - 0.034, yc + 0.053, yc + 0.053], color="#1A1A1A", lw=1.0)
    ax.text(x3 + 0.028, yc - r - 0.020, "88", fontsize=8.0, fontweight="bold", ha="center", va="top")
    ax.text(x3 + 0.028, yc - r - 0.036, r"1,195 cm$^{-1}$", fontsize=7.6, color=green_c, ha="center", va="top")
    ax.plot([x3 + 0.000, x3 + 0.056], [yc - r - 0.050, yc - r - 0.050], color=green_c, lw=1.15)

    # Arrow 3
    ax.annotate("", xy=(0.826, yc), xytext=(0.752, yc),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#1A1A1A", lw=1.0))

    # Product 89
    x4 = 0.874
    p4 = _draw_cyclohexene(ax, x4, yc - 0.005, r, lw=1.15, double_bond=False)
    ax.plot([p4[0][0], p4[0][0] - 0.012], [p4[0][1], p4[0][1] + 0.015], color="#1A1A1A", lw=1.8)
    ax.text(p4[0][0] - 0.014, p4[0][1] + 0.018, r"$\mathrm{H_2N}$", color=blue_c, fontsize=7.4, ha="right", va="bottom")
    ax.plot([p4[5][0], p4[5][0] + 0.003], [p4[5][1], p4[5][1] + 0.019], color=red_c, lw=1.05)
    ax.text(p4[5][0] + 0.003, p4[5][1] + 0.022, "Ph", color=red_c, fontsize=7.4, ha="center", va="bottom")
    ax.plot([p4[5][0], p4[5][0] + 0.017], [p4[5][1], p4[5][1] + 0.003], color=green_c, lw=1.1)
    ax.text(p4[5][0] + 0.020, p4[5][1] + 0.003, "Bpin", color=green_c, fontsize=7.6, ha="left", va="center")
    ax.text(x4, yc - r - 0.020, "89", fontsize=8.0, fontweight="bold", ha="center", va="top")
    ax.text(x4, yc - r - 0.036, r"1,320 cm$^{-1}$", fontsize=7.6, color=red_c, ha="center", va="top")
    ax.plot([x4 - 0.028, x4 + 0.028], [yc - r - 0.050, yc - r - 0.050], color=red_c, lw=1.15)

    fig.text(0.012, 0.456, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def draw_panel_c(fig, pal):
    ax = fig.add_axes([0.055, 0.072, 0.258, 0.200])
    t = np.linspace(0.0, 102.0, 600)

    def step(t0, w=0.55):
        return 1.0 / (1.0 + np.exp(-(t - t0) / w))

    # Red trace: product/starting band 1,320 cm^-1
    y_red = (
        0.04 * (1 - step(2.0, 0.3))
        + 0.96 * step(2.0, 0.35) * (1 - step(15.8, 0.32))
        + 0.03 * step(15.8, 0.32) * (1 - step(31.8, 0.35))
        + step(31.8, 0.42) * (0.28 + 0.45 * (1.0 - np.exp(-np.maximum(t - 31.8, 0.0) / 14.5)))
    )
    # Subtle realistic fluctuation
    y_red += 0.004 * np.sin(0.8 * t) * step(2.5, 0.4) * (1 - step(15.5, 0.3))
    y_red = np.clip(y_red, 0.0, 1.002)

    # Blue trace: boronate complex 1,008 cm^-1
    y_blue = (
        0.035 * (1 - step(15.8, 0.3))
        + 0.96 * step(15.8, 0.35) * (1 - step(31.8, 0.32))
        + step(31.8, 0.40) * (0.14 + 0.35 * np.exp(-np.maximum(t - 31.8, 0.0) / 11.2))
    )
    y_blue += 0.004 * np.cos(0.9 * t) * step(16.5, 0.4) * (1 - step(31.2, 0.3))
    y_blue = np.clip(y_blue, 0.0, 1.002)

    # Green trace: intermediate 1,195 cm^-1
    y_green = (
        0.055 * np.exp(-t / 3.0)
        + 0.02 * (1 - step(31.8, 0.35))
        + step(31.8, 0.35) * (
            0.175 + 0.85 * np.exp(-np.maximum(t - 33.4, 0.0) / 5.4)
            * (1.0 / (1.0 + np.exp(-(t - 32.2) / 0.35)))
        )
    )
    y_green = np.clip(y_green, 0.0, 1.005)
    # Sharp peak normalization to 100%
    y_green = y_green / np.max(y_green)

    # Subtle reference lines at 0% and 100%
    ax.axhline(0.0, color="#B0B4B0", lw=0.75, zorder=1)
    ax.axhline(1.0, color="#D8DBD8", lw=0.65, ls="--", zorder=1)

    ax.plot(t, y_red, color=pal["red"], lw=1.25, zorder=4)
    ax.plot(t, y_blue, color=pal["blue"], lw=1.25, zorder=5)
    ax.plot(t, y_green, color=pal["green"], lw=1.15, zorder=6)

    ax.set_xlim(0, 102)
    ax.set_ylim(-0.02, 1.06)
    ax.set_xticks([30, 60, 90])
    ax.set_xticklabels(["30", "60", "90"], fontsize=8.0, color="#111111")
    ax.set_yticks([0.0, 1.0])
    ax.set_yticklabels(["0%", "100%"], fontsize=8.0, color="#111111")
    ax.set_xlabel("时间 (min)", fontsize=8.8, labelpad=3, color="#111111")
    ax.set_ylabel("归一化吸光度", fontsize=8.8, labelpad=2, color="#111111")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(length=3.0, width=0.75, pad=3)

    # Addition callout arrows beneath x-axis
    ax.annotate("", xy=(15.8, -0.02), xytext=(15.8, -0.17),
                annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#1A1A1A", lw=0.85))
    ax.text(10.5, -0.20, "加入\n试剂 A", fontsize=7.6, ha="center", va="top", transform=ax.get_xaxis_transform())

    ax.annotate("", xy=(31.8, -0.02), xytext=(31.8, -0.17),
                annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#1A1A1A", lw=0.85))
    ax.text(36.8, -0.20, "加入\n试剂 B", fontsize=7.6, ha="center", va="top", transform=ax.get_xaxis_transform())

    fig.text(0.012, 0.282, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def draw_panel_d(fig, pal, wn, t, Z):
    ax = fig.add_axes([0.345, 0.068, 0.278, 0.178])
    ls = LightSource(azdeg=290, altdeg=38)
    norm = mcolors.Normalize(vmin=-0.022, vmax=0.148)
    rgb = ls.shade(
        Z,
        cmap=pal["cmap"],
        norm=norm,
        vert_exag=26.0,
        blend_mode="soft",
        dx=1.0,
        dy=1.0,
    )
    ax.imshow(
        rgb,
        origin="lower",
        extent=[wn[0], wn[-1], t[0], t[-1]],
        aspect="auto",
        interpolation="bilinear",
    )
    ax.set_xlim(1535, 925)  # reversed wavenumber axis
    ax.set_ylim(0, 100)
    ax.set_xticks([1500, 1400, 1300, 1200, 1100, 1000])
    ax.set_xticklabels(["1,500", "1,400", "1,300", "1,200", "1,100", "1,000"], fontsize=7.8, color="#111111")
    ax.set_yticks([])
    ax.set_xlabel(r"波数 (cm$^{-1}$)", fontsize=8.8, labelpad=3, color="#111111")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="x", length=3.0, width=0.75, pad=3)

    # Top band callouts matching reference positions (well below Panel b)
    annotations = [
        (1320, "目标产物", pal["red"]),
        (1195, "中间体", pal["green"]),
        (1008, "络合组分", pal["blue"]),
    ]
    for x_wn, txt, col in annotations:
        ax.annotate(
            "",
            xy=(x_wn, 100.0),
            xytext=(x_wn, 109.0),
            annotation_clip=False,
            arrowprops=dict(arrowstyle="-|>,head_length=0.30,head_width=0.17", color="#1A1A1A", lw=0.85),
        )
        ax.text(
            x_wn,
            111.5,
            txt,
            color=col,
            fontsize=8.0,
            fontweight="bold",
            ha="center",
            va="bottom",
            clip_on=False,
        )

    fig.text(0.328, 0.282, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def draw_panel_e(fig, pal, wn, t, WN, T, Z):
    ax = fig.add_axes([0.620, 0.032, 0.372, 0.258], projection="3d")
    ax.set_facecolor("none")

    ls = LightSource(azdeg=295, altdeg=40)
    norm = mcolors.Normalize(vmin=-0.022, vmax=0.148)
    facecolors = ls.shade(
        Z,
        cmap=pal["cmap"],
        norm=norm,
        vert_exag=22.0,
        blend_mode="soft",
        dx=1.0,
        dy=1.0,
    )

    ax.plot_surface(
        WN,
        T,
        Z,
        facecolors=facecolors,
        rstride=2,
        cstride=2,
        linewidth=0.0,
        antialiased=True,
        shade=False,
    )

    ax.set_xlim(1545, 920)
    ax.set_ylim(0, 100)
    ax.set_zlim(-0.036, 0.168)
    ax.view_init(elev=36, azim=-68)
    ax.set_box_aspect((1.28, 0.96, 0.62))

    # Clean white panes & subtle edges
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("none")
        axis.line.set_color("#333333")
        axis.line.set_linewidth(0.75)
    ax.grid(False)

    ax.set_xticks([1500, 1400, 1300, 1200, 1100, 1000])
    ax.set_xticklabels(["1,500", "1,400", "1,300", "1,200", "1,100", "1,000"], fontsize=7.0, rotation=-12)
    ax.set_yticks([30, 60, 90])
    ax.set_yticklabels(["30", "60", "90"], fontsize=7.0)
    ax.set_zticks([0.0, 0.1])
    ax.set_zticklabels(["0", "0.1"], fontsize=7.2)

    ax.tick_params(axis="x", pad=-2, length=2.5, width=0.65)
    ax.tick_params(axis="y", pad=-2, length=2.5, width=0.65)
    ax.tick_params(axis="z", pad=0, length=2.5, width=0.65)

    ax.set_xlabel(r"波数 (cm$^{-1}$)", fontsize=8.4, labelpad=3)
    ax.set_ylabel("时间 (min)", fontsize=8.4, labelpad=2)
    ax.set_zlabel("a.u.", fontsize=8.0, labelpad=-3)

    # Shared vertical label "时间 (min)" on the left flank matching reference
    fig.text(0.638, 0.172, "时间 (min)", fontsize=8.4, rotation=90, ha="center", va="center", color="#111111")

    # Green "中间体" annotation pointing to the sharp transient peak in 3D view
    fig.text(0.842, 0.256, "中间体", color=pal["green"], fontsize=8.2, fontweight="bold", ha="center", va="bottom")
    arr = FancyArrowPatch(
        (0.842, 0.252),
        (0.822, 0.186),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=3.5,head_width=2.0",
        lw=0.85,
        color="#1A1A1A",
        zorder=30,
    )
    fig.add_artist(arr)

    fig.text(0.626, 0.282, "e", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_theme()
    wn, t, WN, T, Z = build_spectral_data()

    # Exact reference aspect ratio: 2140 x 2080 (ar = 1.0288)
    fig = plt.figure(figsize=(11.2, 10.88), facecolor="#FFFFFF")

    draw_panel_a(fig, pal)
    draw_panel_b(fig, pal)
    draw_panel_c(fig, pal)
    draw_panel_d(fig, pal, wn, t, Z)
    draw_panel_e(fig, pal, wn, t, WN, T, Z)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
