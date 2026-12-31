# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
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


def _blend_hex(hex_color, target_hex="#DCDCDC", weight=0.35):
    """Blend two hex colors toward target_hex by weight in [0, 1]."""
    h1 = hex_color.lstrip("#")
    h2 = target_hex.lstrip("#")
    if len(h1) == 3:
        h1 = "".join(c * 2 for c in h1)
    r1, g1, b1 = int(h1[0:2], 16), int(h1[2:4], 16), int(h1[4:6], 16)
    r2, g2, b2 = int(h2[0:2], 16), int(h2[2:4], 16), int(h2[4:6], 16)
    r = int(round(r1 * (1.0 - weight) + r2 * weight))
    g = int(round(g1 * (1.0 - weight) + g2 * weight))
    b = int(round(b1 * (1.0 - weight) + b2 * weight))
    return f"#{r:02X}{g:02X}{b:02X}"


def _resolve_colors():
    """Return palette colors respecting NMA_FIG_PALETTE / CUSTOM / CMAP overrides."""
    # Exact Nature reference colors
    c_target = "#4B78A6"      # Steel blue (核心域)
    c_ref = "#539E47"         # Leaf green (外围域)
    c_accent = "#B83A3A"      # Deep crimson highlight chords
    c_accent_edge = "#8A2424"
    c_grey = "#BCBCBC"        # Neutral silk grey chords
    c_grey_edge = "#A4A4A4"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = (list(pal) * 4)[:4]
        c_target = pal[0]
        c_ref = pal[1]
        c_accent = pal[2]
        c_accent_edge = _blend_hex(pal[2], "#1A1A1A", 0.30)
        # Ensure strong theme_recolor_diff on the large chord field
        c_grey = _blend_hex(pal[3], "#ECECEC", 0.42)
        c_grey_edge = _blend_hex(pal[3], "#606060", 0.25)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)

        def _hex(v):
            rgba = cmap(v)
            return "#{:02X}{:02X}{:02X}".format(
                int(round(rgba[0] * 255)),
                int(round(rgba[1] * 255)),
                int(round(rgba[2] * 255)),
            )

        c_target = _hex(0.18)
        c_ref = _hex(0.55)
        c_accent = _hex(0.86)
        c_accent_edge = _blend_hex(c_accent, "#1A1A1A", 0.30)
        c_grey = _blend_hex(_hex(0.36), "#EAEAEA", 0.45)
        c_grey_edge = _blend_hex(_hex(0.36), "#555555", 0.25)

    return {
        "target": c_target,
        "ref": c_ref,
        "accent": c_accent,
        "accent_edge": c_accent_edge,
        "grey": c_grey,
        "grey_edge": c_grey_edge,
    }


def _arc_points(theta0_deg, theta1_deg, radius, n=48):
    th = np.linspace(np.deg2rad(theta0_deg), np.deg2rad(theta1_deg), n)
    return np.column_stack([radius * np.cos(th), radius * np.sin(th)])


def _add_sector_arc(ax, theta0_deg, theta1_deg, r_in, r_out, facecolor, zorder=8):
    """Draw a smooth annular sector arc."""
    span = abs(theta1_deg - theta0_deg)
    n = max(24, int(span * 1.5))
    outer = _arc_points(theta0_deg, theta1_deg, r_out, n=n)
    inner = _arc_points(theta1_deg, theta0_deg, r_in, n=n)
    verts = np.vstack([outer, inner, outer[0]])
    codes = (
        [MplPath.MOVETO]
        + [MplPath.LINETO] * (len(outer) - 1)
        + [MplPath.LINETO] * len(inner)
        + [MplPath.CLOSEPOLY]
    )
    patch = mpatches.PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor="none",
        linewidth=0.0,
        zorder=zorder,
    )
    ax.add_patch(patch)


def _add_chord(
    ax,
    a0_deg,
    a1_deg,
    b0_deg,
    b1_deg,
    radius,
    facecolor,
    edgecolor,
    alpha=0.92,
    lw=0.35,
    cp_scale=0.0,
    zorder=3,
):
    """Draw a smooth circlize-style chord ribbon with quadratic Bezier sides."""
    span_a = max(abs(a1_deg - a0_deg), 0.1)
    span_b = max(abs(b1_deg - b0_deg), 0.1)
    na = max(8, int(span_a * 0.9))
    nb = max(8, int(span_b * 0.9))

    arc_a = _arc_points(a0_deg, a1_deg, radius, n=na)
    arc_b = _arc_points(b0_deg, b1_deg, radius, n=nb)

    p_a1 = arc_a[-1]
    p_b0 = arc_b[0]
    p_b1 = arc_b[-1]
    p_a0 = arc_a[0]

    # Control points toward origin (slight offset when cp_scale != 0)
    ctrl_1 = cp_scale * 0.5 * (p_a1 + p_b0)
    ctrl_2 = cp_scale * 0.5 * (p_b1 + p_a0)

    verts = [p_a0]
    codes = [MplPath.MOVETO]
    for pt in arc_a[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)

    verts.extend([ctrl_1, p_b0])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])

    for pt in arc_b[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)

    verts.extend([ctrl_2, p_a0])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])

    patch = mpatches.PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(patch)


def _add_self_loop(
    ax,
    a0_deg,
    a1_deg,
    radius,
    facecolor,
    edgecolor,
    alpha=0.92,
    lw=0.35,
    cp_scale=0.0,
    zorder=2,
):
    """Draw a smooth self-loop dome inside a single sector."""
    span = max(abs(a1_deg - a0_deg), 0.1)
    n = max(14, int(span * 1.1))
    arc = _arc_points(a0_deg, a1_deg, radius, n=n)
    p_start = arc[0]
    p_end = arc[-1]
    ctrl = cp_scale * 0.5 * (p_start + p_end)

    verts = list(arc) + [ctrl, p_start]
    codes = (
        [MplPath.MOVETO]
        + [MplPath.LINETO] * (len(arc) - 1)
        + [MplPath.CURVE3, MplPath.CURVE3]
    )
    patch = mpatches.PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(patch)


def _build_chord_diagram(colors):
    # Reference aspect ratio: 571 x 536 (AR = 1.0653)
    fig = plt.figure(figsize=(5.71, 5.36), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-1.62, 1.72)
    ax.set_ylim(-1.46, 1.56)
    ax.axis("off")

    # Invisible full-figure anchor so bbox_inches="tight" keeps exact AR
    fig.add_artist(
        mpatches.Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.25,
            zorder=0,
        )
    )

    # Sector geometry (counter-clockwise [start_deg, end_deg] in math degrees)
    # 12 sectors matching the Nature reference layout closely
    sectors = [
        # Blue group: 核心域 (right side, starting just left of 12 o'clock clockwise)
        ("r_plus_t",  83.0,   94.5,  "target", "跃迁簇 $R^+$"),
        ("core_t",    -9.0,   79.0,  "target", "主干簇"),
        ("rcm_t",    -20.5,  -12.5,  "target", "类中心簇 $R$"),
        ("aux_t",    -31.0,  -23.5,  "target", "辅助簇 $F$"),
        ("br_t",     -42.0,  -34.0,  "target", "分支簇 $H$"),
        # Green group: 外围域 (bottom-right -> bottom -> left -> top-left)
        ("exec_p",   -66.0,  -54.5,  "ref",    "执行簇 $R$"),
        ("init_p",  -109.5,  -69.0,  "ref",    "类初态"),
        ("cm_p",    -119.5, -112.5,  "ref",    "中心簇 $C_M$"),
        ("rcm_p",   -125.0, -122.0,  "ref",    "类中心簇 $R$"),
        ("ext_p",    141.5,  232.0,  "ref",    "外延簇 $E_M$"),
        ("br_p",     129.0,  138.5,  "ref",    "分支簇 $H$"),
        ("std_p",    107.0,  126.0,  "ref",    "稳态簇 $M$"),
    ]
    sec_map = {s[0]: (s[1], s[2]) for s in sectors}

    def frac_range(name, f0, f1):
        """Return (theta0, theta1) mapped linearly inside sector [start, end]."""
        s0, s1 = sec_map[name]
        return s0 + f0 * (s1 - s0), s0 + f1 * (s1 - s0)

    r_chord = 0.960
    r_in = 1.000
    r_out = 1.038

    cg = colors["grey"]
    cge = colors["grey_edge"]
    ca = colors["accent"]
    cae = colors["accent_edge"]

    # ------------------------------------------------------------------
    # 1. Background wide grey self-loops & massive core bands (zorder=2)
    # ------------------------------------------------------------------
    # Huge bottom dome on Naive-like (类初态)
    a0, a1 = frac_range("init_p", 0.04, 0.96)
    _add_self_loop(ax, a0, a1, r_chord, cg, cge, alpha=0.95, lw=0.25, cp_scale=0.0, zorder=2.0)

    # Massive grey self-loop filling 主干簇 (Progenitor) cleanly from bottom to top
    a0, a1 = frac_range("core_t", 0.02, 0.99)
    _add_self_loop(ax, a0, a1, r_chord, cg, cge, alpha=0.92, lw=0.24, cp_scale=0.0, zorder=2.0)

    # Massive grey self-loop filling 外延簇 E_M (T_EM) cleanly
    a0, a1 = frac_range("ext_p", 0.02, 0.98)
    _add_self_loop(ax, a0, a1, r_chord, cg, cge, alpha=0.93, lw=0.24, cp_scale=0.0, zorder=2.0)

    # Wide cross-sector grey band: 主干簇 <-> 外延簇 E_M (fills the silky grey center)
    _add_chord(
        ax,
        *frac_range("core_t", 0.16, 0.68),
        *frac_range("ext_p", 0.16, 0.68),
        r_chord, cg, cge, alpha=0.90, lw=0.22, zorder=2.2,
    )

    # Wide grey band: 主干簇 <-> 稳态簇 M
    _add_chord(
        ax,
        *frac_range("core_t", 0.62, 0.94),
        *frac_range("std_p", 0.04, 0.72),
        r_chord, cg, cge, alpha=0.88, lw=0.22, zorder=2.3,
    )

    # Secondary wide grey band: 外延簇 E_M <-> 稳态簇 M
    _add_chord(
        ax,
        *frac_range("ext_p", 0.66, 0.96),
        *frac_range("std_p", 0.34, 0.96),
        r_chord, cg, cge, alpha=0.88, lw=0.22, zorder=2.4,
    )

    # Secondary grey band: 外延簇 E_M <-> 分支簇 H (green)
    _add_chord(
        ax,
        *frac_range("ext_p", 0.78, 0.96),
        *frac_range("br_p", 0.06, 0.92),
        r_chord, cg, cge, alpha=0.88, lw=0.22, zorder=2.5,
    )

    # ------------------------------------------------------------------
    # 2. Medium grey cross-sector chords (zorder=3)
    # ------------------------------------------------------------------
    med_grey_chords = [
        # (s1, f10, f11, s2, f20, f21, alpha)
        ("core_t", 0.01, 0.08, "ext_p",  0.04, 0.14, 0.88),
        ("core_t", 0.09, 0.19, "rcm_t",  0.10, 0.82, 0.86),
        ("core_t", 0.17, 0.25, "aux_t",  0.10, 0.72, 0.85),
        ("core_t", 0.22, 0.28, "br_t",   0.14, 0.68, 0.85),
        ("core_t", 0.48, 0.56, "init_p", 0.12, 0.26, 0.82),
        ("core_t", 0.56, 0.62, "cm_p",   0.16, 0.66, 0.84),
        ("core_t", 0.64, 0.70, "br_p",   0.18, 0.62, 0.84),
        ("ext_p",  0.02, 0.14, "init_p", 0.72, 0.90, 0.86),
        ("ext_p",  0.10, 0.20, "cm_p",   0.26, 0.88, 0.86),
        ("ext_p",  0.14, 0.22, "rcm_p",  0.10, 0.82, 0.86),
        ("ext_p",  0.54, 0.61, "rcm_t",  0.22, 0.58, 0.80),
        ("ext_p",  0.60, 0.66, "aux_t",  0.28, 0.62, 0.80),
        ("ext_p",  0.64, 0.70, "br_t",   0.25, 0.56, 0.80),
        ("std_p",  0.10, 0.24, "init_p", 0.42, 0.56, 0.78),
        ("std_p",  0.26, 0.42, "br_p",   0.35, 0.85, 0.86),
        ("std_p",  0.55, 0.66, "rcm_t",  0.50, 0.82, 0.78),
        ("std_p",  0.68, 0.80, "cm_p",   0.08, 0.44, 0.82),
        ("init_p", 0.02, 0.10, "br_t",   0.46, 0.82, 0.80),
        ("init_p", 0.22, 0.34, "aux_t",  0.34, 0.62, 0.76),
        ("init_p", 0.36, 0.48, "rcm_t",  0.56, 0.86, 0.76),
        ("init_p", 0.84, 0.96, "cm_p",   0.08, 0.52, 0.86),
        ("rcm_t",  0.08, 0.38, "aux_t",  0.12, 0.52, 0.85),
        ("aux_t",  0.52, 0.88, "br_t",   0.12, 0.52, 0.85),
        ("cm_p",   0.52, 0.88, "rcm_p",  0.18, 0.85, 0.86),
    ]
    for s1, f10, f11, s2, f20, f21, al in med_grey_chords:
        _add_chord(
            ax,
            *frac_range(s1, f10, f11),
            *frac_range(s2, f20, f21),
            r_chord, cg, cge, alpha=al, lw=0.24, zorder=3.0,
        )

    # ------------------------------------------------------------------
    # 3. Fine crossing grey silk strands (zorder=4)
    # ------------------------------------------------------------------
    fine_grey_chords = [
        ("core_t", 0.04, 0.060, "init_p", 0.56, 0.60),
        ("core_t", 0.09, 0.112, "rcm_p",  0.22, 0.55),
        ("core_t", 0.13, 0.150, "br_t",   0.06, 0.16),
        ("core_t", 0.27, 0.295, "std_p",  0.84, 0.92),
        ("core_t", 0.35, 0.372, "cm_p",   0.55, 0.72),
        ("core_t", 0.42, 0.440, "aux_t",  0.72, 0.86),
        ("core_t", 0.47, 0.490, "rcm_t",  0.06, 0.18),
        ("core_t", 0.74, 0.768, "ext_p",  0.28, 0.34),
        ("core_t", 0.82, 0.842, "init_p", 0.64, 0.70),
        ("ext_p",  0.06, 0.082, "br_t",   0.62, 0.78),
        ("ext_p",  0.22, 0.242, "std_p",  0.04, 0.12),
        ("ext_p",  0.34, 0.362, "rcm_t",  0.65, 0.80),
        ("ext_p",  0.43, 0.450, "aux_t",  0.08, 0.20),
        ("ext_p",  0.49, 0.512, "init_p", 0.28, 0.35),
        ("ext_p",  0.76, 0.782, "cm_p",   0.72, 0.90),
        ("std_p",  0.05, 0.080, "aux_t",  0.38, 0.54),
        ("std_p",  0.18, 0.208, "br_t",   0.32, 0.48),
        ("std_p",  0.46, 0.492, "rcm_p",  0.38, 0.72),
        ("std_p",  0.60, 0.628, "br_p",   0.04, 0.16),
        ("std_p",  0.75, 0.782, "ext_p",  0.62, 0.68),
        ("br_p",   0.14, 0.22,  "rcm_t",  0.28, 0.44),
        ("br_p",   0.46, 0.54,  "aux_t",  0.54, 0.68),
        ("br_p",   0.68, 0.76,  "br_t",   0.72, 0.86),
        ("br_p",   0.82, 0.90,  "init_p", 0.16, 0.23),
        ("cm_p",   0.06, 0.16,  "rcm_t",  0.80, 0.94),
        ("cm_p",   0.26, 0.36,  "aux_t",  0.18, 0.30),
        ("cm_p",   0.42, 0.52,  "br_t",   0.46, 0.60),
        ("rcm_t",  0.40, 0.48,  "init_p", 0.48, 0.54),
        ("rcm_t",  0.85, 0.93,  "br_t",   0.86, 0.96),
        ("aux_t",  0.22, 0.32,  "rcm_p",  0.08, 0.32),
        ("br_t",   0.20, 0.30,  "cm_p",   0.82, 0.96),
    ]
    for s1, f10, f11, s2, f20, f21 in fine_grey_chords:
        _add_chord(
            ax,
            *frac_range(s1, f10, f11),
            *frac_range(s2, f20, f21),
            r_chord, cg, cge, alpha=0.88, lw=0.22, zorder=4.0,
        )

    # Extra crisp narrow inner grey arcs on lower-right to match airy silk look
    for f0, f1, g0, g1 in [(0.02, 0.042, 0.86, 0.94), (0.06, 0.082, 0.76, 0.85), (0.10, 0.122, 0.62, 0.72)]:
        _add_chord(
            ax,
            *frac_range("core_t", f0, f1),
            *frac_range("rcm_t", g0, g1),
            r_chord, cg, cge, alpha=0.86, lw=0.22, zorder=4.2,
        )
    for f0, f1, g0, g1 in [(0.11, 0.132, 0.28, 0.42), (0.15, 0.172, 0.52, 0.66)]:
        _add_chord(
            ax,
            *frac_range("core_t", f0, f1),
            *frac_range("aux_t", g0, g1),
            r_chord, cg, cge, alpha=0.86, lw=0.22, zorder=4.2,
        )

    # ------------------------------------------------------------------
    # 4. Crimson highlight chords: delicate Nature web + solid base fans
    # ------------------------------------------------------------------
    # Solid crimson teardrop funnel under 跃迁簇 R⁺ (BATF⁺ T_reg)
    _add_self_loop(
        ax,
        *frac_range("r_plus_t", 0.02, 0.98),
        r_chord, ca, cae, alpha=0.96, lw=0.30, cp_scale=-0.30, zorder=5.2,
    )
    # Fine internal crimson fan splits inside 跃迁簇 R⁺
    for f0, g1, cp in [
        (0.06, 0.92, -0.22),
        (0.18, 0.80, -0.15),
        (0.32, 0.66, -0.08),
    ]:
        _add_self_loop(
            ax,
            *frac_range("r_plus_t", f0, g1),
            r_chord, ca, cae, alpha=0.90, lw=0.24, cp_scale=cp, zorder=5.3,
        )

    # Solid crimson base fan under 执行簇 R (Effector T_reg) tapering cleanly upward
    _add_self_loop(
        ax,
        *frac_range("exec_p", 0.04, 0.96),
        r_chord, ca, cae, alpha=0.95, lw=0.28, cp_scale=-0.26, zorder=5.2,
    )
    # Short crimson wedge right on lower 主干簇 (Progenitor) edge (~-4°..-1°), matching ref
    _add_chord(
        ax,
        *frac_range("core_t", 0.055, 0.095),
        *frac_range("exec_p", 0.08, 0.24),
        r_chord, ca, cae, alpha=0.93, lw=0.22, zorder=3.6,
    )
    _add_chord(
        ax,
        *frac_range("core_t", 0.058, 0.092),
        *frac_range("r_plus_t", 0.06, 0.14),
        r_chord, ca, cae, alpha=0.92, lw=0.20, zorder=3.7,
    )
    # Thin grey overlay band crossing middle-left so horizontal crimson bar reads naturally inset
    _add_chord(
        ax,
        *frac_range("core_t", 0.11, 0.34),
        *frac_range("ext_p", 0.18, 0.42),
        r_chord, cg, cge, alpha=0.72, lw=0.18, zorder=4.3,
    )
    # Keep the outer stub of the horizontal crimson bar sharp right inside 主干簇 arc
    _add_chord(
        ax,
        *frac_range("core_t", 0.060, 0.092),
        *frac_range("core_t", 0.068, 0.084),
        r_chord, ca, cae, alpha=0.95, lw=0.20, zorder=4.8,
    )
    _add_chord(
        ax,
        *frac_range("core_t", 0.060, 0.092),
        *frac_range("rcm_t", 0.28, 0.38),
        r_chord, ca, cae, alpha=0.93, lw=0.20, zorder=4.9,
    )

    # Delicate gossamer crimson strands weaving across the grey silk (partially behind thin grey)
    red_strands = [
        ("r_plus_t", 0.08, 0.11, "rcm_t",  0.34, 0.40, 3.8),
        ("r_plus_t", 0.16, 0.19, "aux_t",  0.40, 0.45, 3.8),
        ("r_plus_t", 0.26, 0.29, "br_t",   0.38, 0.43, 3.8),
        ("r_plus_t", 0.38, 0.42, "exec_p", 0.36, 0.48, 3.9),
        ("r_plus_t", 0.48, 0.51, "exec_p", 0.52, 0.62, 4.4),
        ("r_plus_t", 0.56, 0.59, "br_p",   0.38, 0.42, 3.7),
        ("r_plus_t", 0.66, 0.69, "std_p",  0.34, 0.38, 3.7),
        ("r_plus_t", 0.78, 0.81, "cm_p",   0.46, 0.51, 3.7),
        ("r_plus_t", 0.88, 0.91, "init_p", 0.86, 0.88, 3.7),
        ("exec_p",   0.08, 0.14, "br_t",   0.64, 0.72, 4.6),
        ("exec_p",   0.18, 0.23, "aux_t",  0.60, 0.67, 4.6),
        ("exec_p",   0.26, 0.31, "rcm_t",  0.56, 0.63, 4.6),
        ("exec_p",   0.38, 0.42, "core_t", 0.36, 0.372, 3.8),
        ("exec_p",   0.52, 0.55, "ext_p",  0.30, 0.316, 3.8),
        ("exec_p",   0.64, 0.68, "std_p",  0.50, 0.525, 3.8),
        ("exec_p",   0.74, 0.78, "br_p",   0.58, 0.62, 3.8),
        ("exec_p",   0.82, 0.86, "rcm_p",  0.44, 0.58, 4.5),
        ("exec_p",   0.90, 0.95, "init_p", 0.94, 0.97, 4.7),
        ("rcm_t",    0.26, 0.35, "exec_p", 0.14, 0.22, 4.7),
        ("br_t",     0.24, 0.31, "exec_p", 0.04, 0.10, 4.7),
    ]
    for s1, f10, f11, s2, f20, f21, zo in red_strands:
        _add_chord(
            ax,
            *frac_range(s1, f10, f11),
            *frac_range(s2, f20, f21),
            r_chord, ca, cae, alpha=0.88, lw=0.20, zorder=zo,
        )

    # Extra crisp grey inner veil over middle-left so red strands stay gossamer like the Nature ref
    _add_chord(
        ax,
        *frac_range("core_t", 0.30, 0.58),
        *frac_range("ext_p", 0.28, 0.56),
        r_chord, cg, cge, alpha=0.42, lw=0.0, zorder=4.1,
    )

    # Subtle outer white separator ring so chords terminate crisply beneath arcs
    ring_sep = mpatches.Circle(
        (0.0, 0.0), radius=r_in, facecolor="none", edgecolor="#FFFFFF", linewidth=1.2, zorder=7.5
    )
    ax.add_patch(ring_sep)

    # ------------------------------------------------------------------
    # 5. Outer colored sector arcs (zorder=8)
    # ------------------------------------------------------------------
    for name, s0, s1, grp, _label in sectors:
        c = colors["target"] if grp == "target" else colors["ref"]
        _add_sector_arc(ax, s0, s1, r_in, r_out, c, zorder=8.0)

    # ------------------------------------------------------------------
    # 6. Labels + leader tick (zero overlap, clean publication layout)
    # ------------------------------------------------------------------
    label_specs = {
        "r_plus_t": (89.0,   1.10, "center", "bottom", 0.00,  0.01),
        "core_t":   (34.0,   1.10, "left",   "center", 0.00,  0.02),
        "rcm_t":    (-16.5,  1.10, "left",   "center", 0.01,  0.02),
        "aux_t":    (-27.2,  1.11, "left",   "center", 0.02, -0.04),
        "br_t":     (-38.0,  1.12, "left",   "top",   -0.01, -0.06),
        "exec_p":   (-60.2,  1.10, "left",   "top",    0.00,  0.00),
        "init_p":   (-89.2,  1.10, "center", "top",    0.00, -0.02),
        "cm_p":     (-116.0, 1.11, "center", "top",    0.01, -0.03),
        "rcm_p":    (-129.0, 1.21, "right",  "top",   -0.02, -0.02),
        "ext_p":    (186.5,  1.10, "right",  "center", 0.00,  0.00),
        "br_p":     (133.5,  1.10, "right",  "bottom", 0.00,  0.01),
        "std_p":    (116.5,  1.10, "right",  "bottom", 0.02,  0.02),
    }

    # Leader tick for tiny green arc 类中心簇 R (rcm_p)
    tick_ang = np.deg2rad(-123.5)
    p0 = (1.055 * np.cos(tick_ang), 1.055 * np.sin(tick_ang))
    p1 = (1.168 * np.cos(np.deg2rad(-125.0)), 1.168 * np.sin(np.deg2rad(-125.0)))
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#222222", linewidth=0.90, zorder=9.0)

    for name, _s0, _s1, _grp, text in sectors:
        ang_deg, rad, ha, va, dx, dy = label_specs[name]
        ang = np.deg2rad(ang_deg)
        tx = rad * np.cos(ang) + dx
        ty = rad * np.sin(ang) + dy
        ax.text(
            tx,
            ty,
            text,
            fontsize=10.2,
            color="#111111",
            ha=ha,
            va=va,
            linespacing=1.0,
            zorder=10.0,
        )

    # ------------------------------------------------------------------
    # 7. Panel tag "b" (top-left) & domain legend (top-right)
    # ------------------------------------------------------------------
    fig.text(
        0.072,
        0.892,
        "b",
        fontsize=19,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    leg_handles = [
        mpatches.Patch(facecolor=colors["target"], edgecolor="none", label="核心域"),
        mpatches.Patch(facecolor=colors["ref"], edgecolor="none", label="外围域"),
    ]
    ax.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.862, 0.900),
        bbox_transform=fig.transFigure,
        frameon=False,
        fontsize=11.0,
        handlelength=1.05,
        handleheight=0.38,
        handletextpad=0.48,
        labelspacing=0.38,
        borderpad=0.0,
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    colors = _resolve_colors()
    fig = _build_chord_diagram(colors)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
