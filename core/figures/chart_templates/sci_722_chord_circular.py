# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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


def _resolve_colors():
    """Return outer score colors (VH, H, L, VL) and ribbon colors (green, blue, orange)."""
    orig_outer = {
        "VH": "#0052D4",
        "H": "#64C9F3",
        "L": "#FFDB13",
        "VL": "#FF7C44",
    }
    orig_ribbon = {
        "G": "#2CA02E",
        "B": "#1F75B2",
        "O": "#F67815",
    }

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [0.15, 0.38, 0.65, 0.90]
        outer = {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(["VH", "H", "L", "VL"], vals)}
        ribbon = {
            "G": matplotlib.colors.to_hex(cmap(0.28)),
            "B": matplotlib.colors.to_hex(cmap(0.62)),
            "O": matplotlib.colors.to_hex(cmap(0.86)),
        }
        return outer, ribbon

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * 3)[:7]
        outer = {"VH": pal[0], "H": pal[1], "L": pal[2], "VL": pal[3]}
        ribbon = {"G": pal[4], "B": pal[0], "O": pal[5]}
        return outer, ribbon

    return orig_outer, orig_ribbon


def _build_score_array(length, runs, seed):
    """Build deterministic residue/node-level discrete level sequence matching reference texture."""
    rng = np.random.default_rng(seed)
    arr = np.full(length, "VH", dtype="<U2")
    for s, e, lvl in runs:
        si = max(0, int(round(s)))
        ei = min(length, int(round(e)))
        if ei > si:
            arr[si:ei] = lvl
    # Add realistic fine single-unit variation inside VH/H regions matching original fine stripes
    for i in range(length):
        if arr[i] == "VH" and rng.random() < 0.14:
            arr[i] = "H"
        elif arr[i] == "H" and rng.random() < 0.18:
            arr[i] = "VH"
    return arr


def _make_wedge_poly(theta1_deg, theta2_deg, r_in, r_out, n_pts=48):
    """Return closed polygon vertices for an annular sector from theta1_deg to theta2_deg."""
    t_out = np.radians(np.linspace(theta1_deg, theta2_deg, n_pts))
    t_in = np.radians(np.linspace(theta2_deg, theta1_deg, n_pts))
    xs = np.concatenate([r_out * np.cos(t_out), r_in * np.cos(t_in)])
    ys = np.concatenate([r_out * np.sin(t_out), r_in * np.sin(t_in)])
    return np.column_stack([xs, ys])


def _make_ribbon_path(a1_deg, a2_deg, b1_deg, b2_deg, r, ctrl_scale=0.0):
    """Return smooth quadratic Bezier ribbon Path between two arcs on radius r."""
    n_arc = 28
    t_a = np.radians(np.linspace(a1_deg, a2_deg, n_arc))
    t_b = np.radians(np.linspace(b1_deg, b2_deg, n_arc))

    pa = np.column_stack([r * np.cos(t_a), r * np.sin(t_a)])
    pb = np.column_stack([r * np.cos(t_b), r * np.sin(t_b)])

    # Control points pulled toward center (0, 0) for classic Circos ribbon geometry
    mid_a2_b1 = 0.5 * (pa[-1] + pb[0]) * ctrl_scale
    mid_b2_a1 = 0.5 * (pb[-1] + pa[0]) * ctrl_scale

    verts = [pa[0]]
    codes = [MplPath.MOVETO]

    for pt in pa[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)

    verts.extend([mid_a2_b1, pb[0]])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])

    for pt in pb[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)

    verts.extend([mid_b2_a1, pa[0]])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])

    verts.append(pa[0])
    codes.append(MplPath.CLOSEPOLY)

    return MplPath(verts, codes)


def main():
    outer_colors, ribbon_colors = _resolve_colors()

    # Exact canvas aspect ratio matching reference image (1215 x 1422, AR = 0.8544)
    fig_w, fig_h = 6.075, 7.110
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock bbox_inches="tight" aspect ratio precisely
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, lw=0.0)

    # Panel label F (top-left, bold)
    ax_bg.text(
        0.042, 0.968, "F",
        fontsize=21, fontweight="bold", color="#0A0A0A",
        ha="left", va="top", family="DejaVu Sans",
    )

    # Title (localized & desensitized)
    ax_bg.text(
        0.50, 0.935, "环状和弦关联图",
        fontsize=16, fontweight="bold", color="#0A0A0A",
        ha="center", va="center",
    )

    # Legend row directly beneath title
    legend_items = [
        ("VH", "极高"),
        ("H", "较高"),
        ("L", "较低"),
        ("VL", "极低"),
    ]
    legend_xs = [0.138, 0.376, 0.598, 0.778]
    leg_y = 0.876
    sw_w = 0.032
    sw_h = sw_w * (fig_w / fig_h)  # exact visual square
    for (key, label), lx in zip(legend_items, legend_xs):
        rect = patches.Rectangle(
            (lx, leg_y - sw_h / 2.0), sw_w, sw_h,
            facecolor=outer_colors[key], edgecolor="none",
            transform=ax_bg.transAxes,
        )
        ax_bg.add_patch(rect)
        ax_bg.text(
            lx + sw_w + 0.016, leg_y, label,
            fontsize=13.5, color="#111111",
            ha="left", va="center",
        )

    # Main polar-like Cartesian axes completely inside [0, 1] to preserve exact AR
    cx_fig = 0.506
    cy_fig = 0.436
    ax_half_h = 0.418
    ax_half_w = ax_half_h * (fig_h / fig_w)
    ax = fig.add_axes([cx_fig - ax_half_w, cy_fig - ax_half_h, 2 * ax_half_w, 2 * ax_half_h])
    ax.set_aspect("equal")
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.28, 1.28)
    ax.axis("off")

    # Module definitions (clockwise from top, exact proportional angles matching reference)
    deg_per_unit = 0.587
    modules = {
        "M1": {
            "name": "模块 1",
            "len": 186,
            "start": 87.5,
            "label_pos": 76.0,
            "ticks": [0, 100],
            "runs": [
                (0, 13, "VL"),
                (13, 17, "L"),
                (17, 30, "VH"),
                (30, 32, "H"),
                (32, 34, "L"),
                (34, 42, "VH"),
                (42, 46, "H"),
                (46, 61, "VH"),
                (61, 66, "H"),
                (66, 70, "VH"),
                (70, 75, "H"),
                (75, 92, "H"),
                (92, 117, "VH"),
                (117, 132, "H"),
                (132, 148, "VH"),
                (148, 150, "L"),
                (150, 152, "H"),
                (152, 154, "L"),
                (154, 186, "VH"),
            ],
            "seed": 101,
            "blocks": [
                (42.0, 44.5, "B"),
                (88.0, 95.5, "B"),
                (122.5, 124.2, "B"),
                (160.5, 168.5, "B"),
                (169.3, 171.2, "O"),
                (172.0, 176.8, "B"),
                (178.0, 182.5, "W"),
            ],
            "dividers": [42.0, 44.5, 88.0, 95.5, 122.5, 124.2, 160.5, 168.5, 169.3, 171.2, 172.0, 176.8, 178.0, 182.5],
        },
        "M2": {
            "name": "模块 2",
            "len": 268,
            "start": -28.5,
            "label_pos": 135.0,
            "ticks": [0, 100, 200],
            "runs": [
                (0, 32, "VL"),
                (32, 35, "L"),
                (35, 62, "VH"),
                (62, 66, "H"),
                (66, 88, "VH"),
                (88, 95, "VH"),
                (95, 105, "H"),
                (105, 114, "L"),
                (114, 120, "H"),
                (120, 142, "VH"),
                (142, 149, "H"),
                (149, 159, "VH"),
                (159, 177, "H"),
                (177, 185, "L"),
                (185, 206, "VL"),
                (206, 214, "L"),
                (214, 243, "H"),
                (243, 246, "L"),
                (246, 262, "H"),
                (262, 265, "L"),
                (265, 268, "VL"),
            ],
            "seed": 202,
            "blocks": [
                (17.5, 23.5, "B"),
                (26.5, 34.0, "G"),
                (55.5, 57.8, "G"),
                (74.0, 81.8, "G"),
                (125.0, 129.0, "B"),
                (131.0, 135.0, "G"),
                (135.0, 138.2, "B"),
                (140.0, 145.0, "G"),
                (145.0, 149.2, "B"),
            ],
            "dividers": [17.5, 23.5, 26.5, 34.0, 48.0, 55.5, 57.8, 66.0, 74.0, 81.8, 99.0, 112.0,
                         125.0, 129.0, 131.0, 135.0, 138.2, 140.0, 145.0, 149.2, 152.5, 176.0],
        },
        "M3": {
            "name": "模块 3",
            "len": 124,
            "start": 167.4,
            "label_pos": 59.0,
            "ticks": [0, 100],
            "runs": [
                (0, 4, "VL"),
                (4, 7, "L"),
                (7, 15, "H"),
                (15, 57, "VH"),
                (57, 62, "H"),
                (62, 85, "VH"),
                (85, 116, "VH"),
                (116, 120, "H"),
                (120, 123, "L"),
                (123, 124, "VL"),
            ],
            "seed": 303,
            "blocks": [
                (5.0, 11.2, "G"),
                (84.5, 95.0, "G"),
                (96.0, 98.0, "G"),
                (102.0, 104.2, "O"),
                (113.0, 120.2, "G"),
            ],
            "dividers": [5.0, 11.2, 41.0, 62.5, 84.5, 95.0, 96.0, 98.0, 99.5, 102.0, 104.2, 106.0, 109.5, 113.0, 120.2],
        },
    }

    def unit_to_deg(mod_key, pos):
        return modules[mod_key]["start"] - pos * deg_per_unit

    # Track radii (scaled to fill reference circle proportions cleanly inside [0, 1])
    r_outer_out = 1.078
    r_outer_in = 1.017
    r_inner_out = 0.980
    r_inner_in = 0.896

    # 1. Draw ribbons first (behind inner track borders for ultra-clean junctions)
    ribbons = [
        # Green ribbons (M3 <-> M2)
        ("M3", 5.2, 11.0, "M2", 74.2, 80.6, "G", 0.46),
        ("M3", 84.7, 94.8, "M2", 74.4, 81.6, "G", 0.50),
        ("M3", 85.2, 91.5, "M2", 131.2, 134.8, "G", 0.40),
        ("M3", 86.2, 93.8, "M2", 140.2, 144.8, "G", 0.42),
        ("M3", 89.0, 93.5, "M2", 55.7, 57.6, "G", 0.42),
        ("M3", 96.2, 97.9, "M2", 140.8, 143.8, "G", 0.34),
        ("M3", 113.2, 119.9, "M2", 26.7, 33.8, "G", 0.48),
        ("M3", 114.2, 117.5, "M2", 132.0, 134.2, "G", 0.28),
        ("M3", 117.0, 119.2, "M2", 77.5, 79.8, "G", 0.24),
        ("M3", 85.0, 86.2, "M2", 145.6, 146.8, "G", 0.18),
        ("M3", 62.6, 63.3, "M2", 141.5, 142.2, "G", 0.18),

        # Blue ribbons (M1 <-> M2)
        ("M1", 42.2, 44.3, "M2", 135.2, 138.0, "B", 0.42),
        ("M1", 42.6, 44.0, "M2", 17.8, 22.8, "B", 0.40),
        ("M1", 88.2, 95.2, "M2", 145.2, 149.0, "B", 0.40),
        ("M1", 89.0, 93.5, "M2", 135.5, 138.0, "B", 0.32),
        ("M1", 122.7, 124.0, "M2", 146.0, 148.2, "B", 0.46),
        ("M1", 160.8, 167.8, "M2", 135.2, 138.0, "B", 0.40),
        ("M1", 161.6, 166.8, "M2", 145.4, 148.8, "B", 0.36),
        ("M1", 172.2, 176.5, "M2", 125.2, 128.8, "B", 0.40),
        ("M1", 164.5, 167.5, "M2", 126.0, 128.0, "B", 0.26),
        ("M1", 172.5, 174.5, "M2", 146.5, 148.5, "B", 0.22),
        ("M1", 162.5, 164.2, "M2", 18.2, 20.5, "B", 0.20),
        ("M1", 42.8, 43.8, "M2", 126.2, 127.8, "B", 0.22),

        # Orange ribbons (M3 <-> M1)
        ("M3", 102.2, 104.0, "M1", 169.4, 171.1, "O", 0.42),
        ("M3", 99.6, 100.8, "M1", 169.7, 170.8, "O", 0.28),
        ("M3", 105.8, 107.0, "M1", 167.5, 168.8, "O", 0.25),
        ("M3", 109.2, 110.2, "M1", 168.2, 169.2, "O", 0.20),
    ]

    for m_a, a1, a2, m_b, b1, b2, ckey, alpha in ribbons:
        t_a1 = unit_to_deg(m_a, a1)
        t_a2 = unit_to_deg(m_a, a2)
        t_b1 = unit_to_deg(m_b, b1)
        t_b2 = unit_to_deg(m_b, b2)
        path = _make_ribbon_path(t_a1, t_a2, t_b1, t_b2, r_inner_in, ctrl_scale=0.0)
        patch = patches.PathPatch(
            path,
            facecolor=ribbon_colors[ckey],
            edgecolor="none",
            alpha=alpha,
            zorder=2,
        )
        ax.add_patch(patch)

    # 2. Draw outer confidence track & inner interaction track for each module
    for mkey, info in modules.items():
        L = info["len"]
        scores = _build_score_array(L, info["runs"], info["seed"])

        # Outer colored unit wedges (coalesce tiny edge hairlines for crisp publication look)
        for i in range(L):
            t1 = unit_to_deg(mkey, i)
            t2 = unit_to_deg(mkey, i + 1)
            col = outer_colors[str(scores[i])]
            poly = _make_wedge_poly(t1, t2, r_outer_in, r_outer_out, n_pts=4)
            ax.add_patch(
                patches.Polygon(
                    poly, closed=True,
                    facecolor=col, edgecolor="#334155",
                    linewidth=0.08, zorder=4,
                )
            )

        # Crisp outer track frame
        t_start = unit_to_deg(mkey, 0)
        t_end = unit_to_deg(mkey, L)
        outer_frame = _make_wedge_poly(t_start, t_end, r_outer_in, r_outer_out, n_pts=96)
        ax.add_patch(
            patches.Polygon(
                outer_frame, closed=True,
                facecolor="none", edgecolor="#1A1A1A",
                linewidth=0.78, zorder=5,
            )
        )

        # Inner track white base with crisp black frame
        inner_base = _make_wedge_poly(t_start, t_end, r_inner_in, r_inner_out, n_pts=96)
        ax.add_patch(
            patches.Polygon(
                inner_base, closed=True,
                facecolor="#FFFFFF", edgecolor="#1A1A1A",
                linewidth=0.80, zorder=4,
            )
        )

        # Inner track highlighted colored blocks
        for b1, b2, ckey in info["blocks"]:
            bt1 = unit_to_deg(mkey, b1)
            bt2 = unit_to_deg(mkey, b2)
            bcol = "#FFFFFF" if ckey == "W" else ribbon_colors[ckey]
            bpoly = _make_wedge_poly(bt1, bt2, r_inner_in, r_inner_out, n_pts=14)
            ax.add_patch(
                patches.Polygon(
                    bpoly, closed=True,
                    facecolor=bcol, edgecolor="#1A1A1A",
                    linewidth=0.75, zorder=5,
                )
            )

        # Hairline internal divider lines inside the inner track
        for dpos in info["dividers"]:
            ang = np.radians(unit_to_deg(mkey, dpos))
            ax.plot(
                [r_inner_in * np.cos(ang), r_inner_out * np.cos(ang)],
                [r_inner_in * np.sin(ang), r_inner_out * np.sin(ang)],
                color="#1A1A1A", linewidth=0.58, zorder=6,
            )

        # Outer scale tick marks & numeric labels (0, 100, 200)
        for tk in info["ticks"]:
            ang_deg = unit_to_deg(mkey, tk)
            ang = np.radians(ang_deg)
            ax.plot(
                [r_outer_out * np.cos(ang), (r_outer_out + 0.022) * np.cos(ang)],
                [r_outer_out * np.sin(ang), (r_outer_out + 0.022) * np.sin(ang)],
                color="#1A1A1A", linewidth=0.80, zorder=6,
            )
            # Normalize angle to (-180, 180]
            norm_ang = ((ang_deg + 180.0) % 360.0) - 180.0
            if norm_ang >= 0:
                rot = norm_ang - 90.0
            else:
                rot = norm_ang + 90.0
            r_txt = r_outer_out + 0.056
            ax.text(
                r_txt * np.cos(ang), r_txt * np.sin(ang), str(tk),
                fontsize=9.2, color="#111111",
                ha="center", va="center",
                rotation=rot, rotation_mode="anchor", zorder=7,
            )

        # Module name label outside the outer track
        lbl_ang_deg = unit_to_deg(mkey, info["label_pos"])
        lbl_ang = np.radians(lbl_ang_deg)
        norm_lbl = ((lbl_ang_deg + 180.0) % 360.0) - 180.0
        lbl_rot = norm_lbl - 90.0 if norm_lbl >= 0 else norm_lbl + 90.0
        r_lbl = r_outer_out + 0.155
        ax.text(
            r_lbl * np.cos(lbl_ang), r_lbl * np.sin(lbl_ang), info["name"],
            fontsize=15.5, color="#0F0F0F", fontweight="normal",
            ha="center", va="center",
            rotation=lbl_rot, rotation_mode="anchor", zorder=7,
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
