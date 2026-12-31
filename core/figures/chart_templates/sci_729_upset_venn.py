# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
import matplotlib.colors as mcolors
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
    """Return exact reference palette by default, or recolored palette when theme env vars are set."""
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_blue = pal[0]
        c_purple = pal[1]
        c_orange = pal[2]
        c_magenta = pal[3]
        c_green = pal[4]
        c_lime = pal[5]
        c_pale_blue = mcolors.to_hex(
            0.55 * np.array(mcolors.to_rgb(pal[0])) + 0.45 * np.ones(3)
        )
        c_dark = pal[0]
        c_venn = [pal[1], pal[5], pal[4], pal[2]]
        c_venn_lbl = [
            mcolors.to_hex(0.75 * np.array(mcolors.to_rgb(pal[5]))),
            mcolors.to_hex(0.70 * np.array(mcolors.to_rgb(pal[4]))),
            mcolors.to_hex(0.80 * np.array(mcolors.to_rgb(pal[1]))),
            mcolors.to_hex(0.85 * np.array(mcolors.to_rgb(pal[2]))),
        ]
        c_track_a = pal[1]
        c_track_b = pal[2]
        c_stripe = "#F0F2F5"
        c_dot_on = pal[0]
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        vals = [cm(x) for x in np.linspace(0.15, 0.9, 7)]
        hexes = [mcolors.to_hex(v) for v in vals]
        c_blue, c_purple, c_orange, c_magenta, c_green, c_lime, c_dark = hexes
        c_pale_blue = mcolors.to_hex(
            0.55 * np.array(mcolors.to_rgb(hexes[0])) + 0.45 * np.ones(3)
        )
        c_venn = [hexes[1], hexes[5], hexes[4], hexes[2]]
        c_venn_lbl = [hexes[5], hexes[4], hexes[1], hexes[2]]
        c_track_a = hexes[0]
        c_track_b = hexes[3]
        c_stripe = "#F0F2F5"
        c_dot_on = hexes[0]
    else:
        c_blue = "#4170B3"
        c_lime = "#C2D73F"
        c_pale_blue = "#A2BADB"
        c_orange = "#F5A947"
        c_purple = "#72448B"
        c_magenta = "#99165F"
        c_green = "#29AC59"
        c_indigo = "#2C4197"
        c_dark = "#49494B"
        c_venn = ["#C6B7D3", "#FCFADE", "#BED2BE", "#FCD5C2"]
        c_venn_lbl = ["#B5CA2C", "#006335", "#5C3685", "#EF6138"]
        c_track_a = "#3C134C"
        c_track_b = "#F39030"
        c_stripe = "#EDECEA"
        c_dot_on = "#1B1B1E"
        return {
            "e_complete": c_blue,
            "e_lime": c_lime,
            "e_pale_blue": c_pale_blue,
            "e_orange": c_orange,
            "e_purple": c_purple,
            "e_magenta": c_magenta,
            "set_bars": [c_dark, c_orange, "#5C3685", c_magenta, c_green, c_lime, c_indigo],
            "upset_bar": c_dark,
            "venn_fills": c_venn,
            "venn_lbls": c_venn_lbl,
            "track_a": c_track_a,
            "track_b": c_track_b,
            "stripe": c_stripe,
            "dot_on": c_dot_on,
            "dot_off": "#D1CFCB",
            "recolored": False,
        }

    return {
        "e_complete": c_blue,
        "e_lime": c_lime,
        "e_pale_blue": c_pale_blue,
        "e_orange": c_orange,
        "e_purple": c_purple,
        "e_magenta": c_magenta,
        "set_bars": [c_dark, c_orange, c_purple, c_magenta, c_green, c_lime, c_blue],
        "upset_bar": c_dark,
        "venn_fills": c_venn,
        "venn_lbls": c_venn_lbl,
        "track_a": c_track_a,
        "track_b": c_track_b,
        "stripe": c_stripe,
        "dot_on": c_dot_on,
        "dot_off": "#D1CFCB",
        "recolored": True,
    }


def _ellipse_mask(xx, yy, cx, cy, a, b, deg):
    th = np.deg2rad(deg)
    dx = xx - cx
    dy = yy - cy
    xr = dx * np.cos(th) + dy * np.sin(th)
    yr = -dx * np.sin(th) + dy * np.cos(th)
    return (xr / a) ** 2 + (yr / b) ** 2


def _draw_panel_e(fig, pal):
    """Panel e: schematic of complete and partial evidence unit structures."""
    ax = fig.add_axes([0.02, 0.67, 0.45, 0.28])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel letter
    ax.text(0.036, 0.84, "e", fontsize=14, fontweight="bold", ha="left", va="center", color="#111111")

    # Vertical group label for partial evidence
    ax.text(0.135, 0.44, "部分支持", fontsize=10.5, rotation=90, ha="center", va="center", color="#1A1A1A",
            linespacing=1.15)

    # Top endpoint headers
    bar_x0, bar_x1 = 0.415, 0.915
    ax.text(bar_x0, 0.825, "起端", fontsize=9.8, ha="center", va="center", color="#1A1A1A")
    ax.text(bar_x1, 0.825, "末端", fontsize=9.8, ha="center", va="center", color="#1A1A1A")

    # Row labels (right-aligned left of schematic, matched precisely to bar centers)
    row_specs = [
        (0.715, "完整证据"),
        (0.555, "仅起止端"),
        (0.398, "首段单元"),
        (0.308, "末段单元"),
        (0.180, "内部单元"),
    ]
    for ry, lbl in row_specs:
        ax.text(0.330, ry, lbl, fontsize=9.8, ha="right", va="center", color="#1A1A1A")

    h = 0.068
    edge_kw = dict(edgecolor="#1A1A1A", linewidth=1.25)

    # Row 1: Complete evidence (full blue bar)
    y1 = 0.715 - h / 2
    ax.add_patch(Rectangle((bar_x0, y1), bar_x1 - bar_x0, h, facecolor=pal["e_complete"], **edge_kw))
    ax.text(bar_x0 - 0.015, 0.715, "始", fontsize=9.2, ha="right", va="center", color="#1A1A1A")
    ax.text(bar_x1 + 0.015, 0.715, "终", fontsize=9.2, ha="left", va="center", color="#1A1A1A")

    # Row 2: TSS/PAS only - left lime bar
    y2 = 0.555 - h / 2
    lime_w = 0.242
    ax.add_patch(Rectangle((bar_x0, y2), lime_w, h, facecolor=pal["e_lime"], **edge_kw))
    ax.text(bar_x0 - 0.015, 0.555, "始", fontsize=9.2, ha="right", va="center", color="#1A1A1A")

    # Right orange bar (slightly offset between row 2 and row 3, matching original)
    y_or = 0.455 - h / 2
    or_x0 = 0.745
    ax.add_patch(Rectangle((or_x0, y_or), bar_x1 - or_x0, h * 0.94, facecolor=pal["e_orange"], **edge_kw))
    ax.text(bar_x1 + 0.015, 0.455, "终", fontsize=9.2, ha="left", va="center", color="#1A1A1A")

    # Row 3: First exon (pale blue left bar)
    y3 = 0.398 - h / 2
    pb_x0, pb_w = 0.422, 0.166
    ax.add_patch(Rectangle((pb_x0, y3), pb_w, h * 0.94, facecolor=pal["e_pale_blue"], **edge_kw))
    ax.text(pb_x0 - 0.015, 0.398, "始", fontsize=9.2, ha="right", va="center", color="#1A1A1A")
    ax.text(pb_x0 + pb_w + 0.015, 0.398, "下", fontsize=9.2, ha="left", va="center", color="#1A1A1A")

    # Row 4: Last exon (purple right bar)
    y4 = 0.312 - h / 2
    pu_x0 = 0.745
    ax.add_patch(Rectangle((pu_x0, y4), bar_x1 - pu_x0, h * 0.96, facecolor=pal["e_purple"], **edge_kw))
    ax.text(pu_x0 - 0.015, 0.312, "上", fontsize=9.2, ha="right", va="center", color="#1A1A1A")
    ax.text(bar_x1 + 0.015, 0.312, "终", fontsize=9.2, ha="left", va="center", color="#1A1A1A")

    # Row 5: Internal exon (magenta middle bar)
    y5 = 0.180 - h / 2
    mg_x0, mg_w = 0.530, 0.246
    ax.add_patch(Rectangle((mg_x0, y5), mg_w, h * 0.96, facecolor=pal["e_magenta"], **edge_kw))
    ax.text(mg_x0 - 0.015, 0.180, "上", fontsize=9.2, ha="right", va="center", color="#1A1A1A")
    ax.text(mg_x0 + mg_w + 0.015, 0.180, "下", fontsize=9.2, ha="left", va="center", color="#1A1A1A")


def _draw_panel_f(fig, pal):
    """Panel f: symmetric 4-set ellipse Venn diagram with exact region masks and EDT-centered labels."""
    from scipy.ndimage import distance_transform_edt

    ax = fig.add_axes([0.025, 0.145, 0.34, 0.50])
    ax.set_xlim(-1.95, 1.95)
    ax.set_ylim(-1.60, 1.55)
    ax.set_aspect("equal")
    ax.axis("off")

    # Panel letter f positioned top-left aligned with panel e
    fig.text(0.036, 0.625, "f", fontsize=14, fontweight="bold", ha="left", va="center", color="#111111")

    # Exact symmetric 4-set Venn ellipse geometry matching the published Nat Methods figure:
    # Outer two ellipses steeper (nearly vertical), inner two ellipses flatter diagonal crossing at top-center
    ellipses = [
        (-0.58, -0.16, 1.18, 0.74, -60.0),  # m0: B- outer left (purple)
        (-0.18,  0.22, 1.26, 0.65, -45.0),  # m1: A- inner left (cream yellow)
        ( 0.18,  0.22, 1.26, 0.65,  45.0),  # m2: A+ inner right (sage green)
        ( 0.58, -0.16, 1.18, 0.74,  60.0),  # m3: B+ outer right (peach)
    ]

    # High-resolution boolean mask compositing for razor-sharp, flat-colored intersections
    nx, ny = 900, 740
    xs = np.linspace(-1.95, 1.95, nx)
    ys = np.linspace(-1.60, 1.55, ny)
    xx, yy = np.meshgrid(xs, ys)

    fields = [_ellipse_mask(xx, yy, *ep) for ep in ellipses]
    masks = [f <= 1.0 for f in fields]

    base_rgb = [np.array(mcolors.to_rgb(c)) for c in pal["venn_fills"]]
    img = np.ones((ny, nx, 4), dtype=float)
    img[:, :, 3] = 0.0

    # Blend active sets smoothly (weighted average gives natural pastel overlaps matching reference)
    count = np.zeros((ny, nx), dtype=float)
    acc = np.zeros((ny, nx, 3), dtype=float)
    for m, col in zip(masks, base_rgb):
        count += m.astype(float)
        acc += m[:, :, None] * col[None, None, :]

    active = count > 0
    blended = np.zeros_like(acc)
    blended[active] = acc[active] / count[active, None]

    # Darken very slightly with increasing overlap depth so multi-way regions match original tone
    if not pal["recolored"]:
        # Override key region hues for crisp 1:1 visual match with the published palette
        m0, m1, m2, m3 = masks
        region_colors = [
            (m0 & ~m1 & ~m2 & ~m3, "#C6B7D3"),  # purple lobe
            (~m0 & m1 & ~m2 & ~m3, "#FCFADE"),  # cream lobe
            (~m0 & ~m1 & m2 & ~m3, "#CBE2CC"),  # sage green lobe
            (~m0 & ~m1 & ~m2 & m3, "#FCD5C2"),  # peach lobe
            (m0 & m1 & ~m2 & ~m3,  "#D8CCD3"),  # 168,370
            (~m0 & m1 & m2 & ~m3,  "#D6E1B9"),  # 2,877
            (~m0 & ~m1 & m2 & m3,  "#C8C6B4"),  # 3,252
            (m0 & ~m1 & ~m2 & m3,  "#DDA5AE"),  # 8,391 bottom pink
            (m0 & m1 & m2 & ~m3,   "#B6B79E"),  # left 3-way
            (~m0 & m1 & m2 & m3,   "#CEC38C"),  # right 3-way
            (m0 & ~m1 & m2 & ~m3,  "#ABB5B7"),  # far lower-left
            (~m0 & m1 & ~m2 & m3,  "#EED0A2"),  # far lower-right
            (m0 & m1 & ~m2 & m3,   "#AE9FA3"),  # bottom-left 3-way
            (m0 & ~m1 & m2 & m3,   "#CCA59A"),  # bottom-right 3-way
            (m0 & m1 & m2 & m3,    "#B7AA8E"),  # center 4-way
        ]
        for reg_mask, hx in region_colors:
            blended[reg_mask] = mcolors.to_rgb(hx)
    else:
        depth_factor = 1.0 - 0.06 * np.clip(count - 1.0, 0.0, 3.0)
        blended[active] = np.clip(blended[active] * depth_factor[active, None], 0.0, 1.0)

    img[:, :, :3] = blended
    img[:, :, 3] = active.astype(float)

    ax.imshow(img, extent=[-1.95, 1.95, -1.60, 1.55], origin="lower", interpolation="bilinear", zorder=1)

    # Crisp thin black ellipse outlines
    for f in fields:
        ax.contour(xs, ys, f, levels=[1.0], colors="#1B1B1E", linewidths=1.05, zorder=2)

    # Place every count precisely at the pole of inaccessibility (EDT peak) of its region
    m0, m1, m2, m3 = masks
    label_regions = [
        (m0 & ~m1 & ~m2 & ~m3, "35,912"),
        (~m0 & m1 & ~m2 & ~m3, "2"),
        (~m0 & ~m1 & m2 & ~m3, "566"),
        (~m0 & ~m1 & ~m2 & m3, "0"),
        (m0 & m1 & ~m2 & ~m3,  "168,370"),
        (~m0 & m1 & m2 & ~m3,  "2,877"),
        (~m0 & ~m1 & m2 & m3,  "3,252"),
        (m0 & ~m1 & ~m2 & m3,  "8,391"),
        (m0 & m1 & m2 & ~m3,   "0"),
        (~m0 & m1 & m2 & m3,   "0"),
        (m0 & ~m1 & m2 & ~m3,  "0"),
        (~m0 & m1 & ~m2 & m3,  "0"),
        (m0 & m1 & ~m2 & m3,   "0"),
        (m0 & ~m1 & m2 & m3,   "0"),
        (m0 & m1 & m2 & m3,    "0"),
    ]
    for reg_mask, txt in label_regions:
        if not np.any(reg_mask):
            continue
        edt = distance_transform_edt(reg_mask)
        iy, ix = np.unravel_index(np.argmax(edt), edt.shape)
        cx, cy = xs[ix], ys[iy]
        fs = 6.5 if len(txt) >= 5 else 7.8
        ax.text(cx, cy, txt, fontsize=fs, ha="center", va="center", color="#181818", zorder=4)

    # 4 outer colored set titles
    ax.text(-1.46, 1.05, "模型A\n负类", fontsize=10.2, fontweight="bold", ha="center", va="center",
            color=pal["venn_lbls"][0], linespacing=1.18)
    ax.text( 1.46, 1.05, "模型B\n正类", fontsize=10.2, fontweight="bold", ha="center", va="center",
            color=pal["venn_lbls"][1], linespacing=1.18)
    ax.text(-1.26, -1.30, "模型B\n负类", fontsize=10.2, fontweight="bold", ha="center", va="center",
            color=pal["venn_lbls"][2], linespacing=1.18)
    ax.text( 1.26, -1.30, "模型A\n正类", fontsize=10.2, fontweight="bold", ha="center", va="center",
            color=pal["venn_lbls"][3], linespacing=1.18)


def _draw_upset_and_setsize(fig, pal):
    """Middle Set size horizontal bars + Right UpSet plot (14 intersections x 7 sets)."""
    row_labels = [
        "全部候选集",
        "末端证据",
        "末段单元",
        "内部单元",
        "基准参考集",
        "始端证据",
        "完整证据",
    ]
    # Exact descending set sizes (aligned with row_labels top -> bottom)
    set_sizes = np.array([196800, 163800, 76600, 73000, 41600, 19000, 17000], dtype=float)
    n_sets = len(row_labels)

    # Intersection bar counts (14 bars descending left -> right)
    inter_counts = np.array([
        59399, 54739, 23844, 16146, 15300, 13482, 12739,
        7182, 6923, 3512, 3288, 1297, 1153, 438
    ], dtype=float)
    n_inter = len(inter_counts)

    # Active set membership indices (0=全部候选集 .. 6=完整证据) matching original silhouette
    inter_sets = [
        (0, 1, 2),
        (0, 1, 3),
        (0,),
        (0, 1, 2, 4),
        (0, 3),
        (0, 2),
        (0, 1, 5),
        (0, 1, 2, 5),
        (0, 2, 3),
        (0, 1, 4),
        (0, 2, 4),
        (0, 3, 4),
        (0, 5),
        (0, 1, 4, 5),
    ]

    # Shared vertical geometry for matrix and set size axes
    mat_bottom = 0.375
    mat_height = 0.215

    # --- 1) Set size horizontal bar chart (inverted x-axis pointing left) ---
    ax_s = fig.add_axes([0.422, mat_bottom, 0.128, mat_height])
    ax_s.set_xlim(215000, 0)
    ax_s.set_ylim(-0.55, n_sets - 0.45)

    y_pos = np.arange(n_sets)[::-1]  # 6 (top) down to 0 (bottom)

    # Alternating subtle horizontal stripes (rows 0, 2, 4, 6 gray)
    for i in range(n_sets):
        if i % 2 == 0:
            ax_s.axhspan(y_pos[i] - 0.46, y_pos[i] + 0.46, color=pal["stripe"], zorder=0, lw=0)

    # Subtle vertical gridlines
    ax_s.xaxis.grid(True, color="#E4E4E4", linewidth=0.65, zorder=1)
    ax_s.set_axisbelow(True)

    # Draw bars (each with its exact reference color)
    ax_s.barh(y_pos, set_sizes, height=0.62, color=pal["set_bars"], edgecolor="none", zorder=2)

    ax_s.set_title("集合规模", fontsize=11.0, pad=6, color="#1A1A1A")
    ax_s.set_yticks([])
    ax_s.set_xticks([0, 50000, 100000, 150000, 200000])
    ax_s.set_xticklabels(["0", "50,000", "100,000", "150,000", "200,000"],
                         rotation=42, ha="right", rotation_mode="anchor", fontsize=8.3, color="#222222")
    ax_s.tick_params(axis="x", length=0, pad=3)
    for sp in ("top", "right", "left", "bottom"):
        ax_s.spines[sp].set_visible(False)

    # --- 2) UpSet Intersection bar chart (top right) ---
    ax_u = fig.add_axes([0.665, 0.598, 0.260, 0.312])
    x_pos = np.arange(n_inter)

    ax_u.set_xlim(-0.7, n_inter - 0.3)
    ax_u.set_ylim(0, 62500)
    ax_u.yaxis.grid(True, color="#EAEAEA", linewidth=0.7, zorder=0)
    ax_u.xaxis.grid(True, color="#F3F3F3", linewidth=0.5, zorder=0)
    ax_u.set_axisbelow(True)

    ax_u.bar(x_pos, inter_counts, width=0.86, color=pal["upset_bar"], edgecolor="none", zorder=3)

    # Bar value labels: top 2 placed inside bars in white; remaining above bars in dark text
    for i, val in enumerate(inter_counts):
        lbl = f"{int(val):,}"
        if i < 2:
            ax_u.text(i, val - 7200, lbl, fontsize=5.3, color="#FFFFFF", ha="center", va="center",
                      fontweight="normal", zorder=5)
        else:
            ax_u.text(i, val + 900, lbl, fontsize=5.1, color="#1D1D1F", ha="center", va="bottom",
                      zorder=5)

    ax_u.set_ylabel("交集规模", fontsize=10.8, labelpad=6, color="#1A1A1A")
    ax_u.set_yticks([0, 20000, 40000, 60000])
    ax_u.set_yticklabels(["0", "20,000", "40,000", "60,000"], fontsize=9.2, color="#222222")
    ax_u.set_xticks([])
    ax_u.tick_params(axis="y", length=0, pad=5)
    for sp in ("top", "right", "left", "bottom"):
        ax_u.spines[sp].set_visible(False)

    # --- 3) UpSet dot matrix (bottom right, aligned with Set size rows and UpSet bars) ---
    ax_m = fig.add_axes([0.665, mat_bottom, 0.260, mat_height])
    ax_m.set_xlim(-0.7, n_inter - 0.3)
    ax_m.set_ylim(-0.55, n_sets - 0.45)

    # Alternating row shading matching Set size panel
    for i in range(n_sets):
        if i % 2 == 0:
            ax_m.axhspan(y_pos[i] - 0.46, y_pos[i] + 0.46, color=pal["stripe"], zorder=0, lw=0)

    # Inactive dots (light gray)
    for c in range(n_inter):
        ax_m.scatter(np.full(n_sets, c), y_pos, s=26, color=pal["dot_off"], edgecolors="none", zorder=2)

    # Active dots + vertical connecting stems
    for c, active_rows in enumerate(inter_sets):
        ys_act = [y_pos[r] for r in active_rows]
        if len(ys_act) >= 2:
            ax_m.plot([c, c], [min(ys_act), max(ys_act)], color=pal["dot_on"], linewidth=1.85, zorder=3)
        ax_m.scatter(np.full(len(ys_act), c), ys_act, s=28, color=pal["dot_on"], edgecolors="none", zorder=4)

    ax_m.set_yticks(y_pos)
    ax_m.set_yticklabels(row_labels, fontsize=9.5, color="#1A1A1A")
    ax_m.tick_params(axis="y", length=0, pad=7)
    ax_m.set_xticks([])
    ax_m.set_xlabel("候选单元集", fontsize=10.8, labelpad=7, color="#1A1A1A")
    for sp in ("top", "right", "left", "bottom"):
        ax_m.spines[sp].set_visible(False)


def _draw_panel_g(fig, pal):
    """Panel g: two stacked genomic-style pulse signal tracks across an interval."""
    fig.text(0.362, 0.292, "g", fontsize=14, fontweight="bold", ha="left", va="center", color="#111111")

    x0, x1 = 14250, 21100
    xs = np.linspace(x0, x1, 2400)

    # Synthetic sharp pulse signals reproducing exact spike positions and amplitudes
    def make_track(peaks):
        y = np.zeros_like(xs)
        for center, amp, width in peaks:
            y = np.maximum(y, amp * np.exp(-0.5 * ((xs - center) / width) ** 2))
        return y

    y_a = make_track([
        (14765, 0.032, 9.0),
        (14910, 0.525, 11.0),
        (17030, 0.025, 10.0),
        (17085, 0.390, 12.0),
        (18400, 0.020, 12.0),
    ])
    y_b = make_track([
        (14750, 0.425, 11.0),
        (14985, 0.028, 10.0),
        (16960, 0.048, 12.0),
        (17115, 0.032, 11.0),
        (18335, 0.038, 12.0),
        (18415, 0.035, 11.0),
        (18495, 0.265, 14.0),
        (18770, 0.026, 12.0),
    ])

    # Track A (upper)
    ax_a = fig.add_axes([0.463, 0.228, 0.462, 0.046])
    ax_a.fill_between(xs, 0, y_a, color=pal["track_a"], linewidth=0.6, edgecolor=pal["track_a"], zorder=3)
    ax_a.plot([x0, x1], [0, 0], color=pal["track_a"], linewidth=1.35, zorder=4)
    ax_a.set_xlim(x0, x1)
    ax_a.set_ylim(0, 0.58)
    ax_a.set_yticks([0.25, 0.50])
    ax_a.set_yticklabels(["0.25", "0.50"], fontsize=8.8, color="#222222")
    ax_a.set_xticks([])
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["bottom"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.75)
    ax_a.spines["left"].set_color("#444444")
    ax_a.tick_params(axis="y", length=3, width=0.75, color="#444444", pad=3)
    ax_a.text(-0.088, 0.42, "通道A (+)", transform=ax_a.transAxes, fontsize=10.0,
              ha="right", va="center", color="#1A1A1A")

    # Track B (lower)
    ax_b = fig.add_axes([0.463, 0.172, 0.462, 0.046])
    ax_b.fill_between(xs, 0, y_b, color=pal["track_b"], linewidth=0.6, edgecolor=pal["track_b"], zorder=3)
    ax_b.plot([x0, x1], [0, 0], color=pal["track_b"], linewidth=1.35, zorder=4)
    ax_b.set_xlim(x0, x1)
    ax_b.set_ylim(0, 0.48)
    ax_b.set_yticks([0.2, 0.4])
    ax_b.set_yticklabels(["0.2", "0.4"], fontsize=8.8, color="#222222")
    ax_b.set_xticks([15000, 16000, 17000, 18000, 19000, 20000, 21000])
    ax_b.set_xticklabels(
        ["15,000", "16,000", "17,000", "18,000", "19,000", "20,000", "21,000"],
        fontsize=9.0, color="#222222",
    )
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["bottom"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["left"].set_color("#444444")
    ax_b.tick_params(axis="y", length=3, width=0.75, color="#444444", pad=3)
    ax_b.tick_params(axis="x", length=3, width=0.75, color="#444444", pad=3)
    ax_b.text(-0.088, 0.42, "通道B (+)", transform=ax_b.transAxes, fontsize=10.0,
              ha="right", va="center", color="#1A1A1A")

    # Scientific offset text placed cleanly below the rightmost tick with generous spacing
    ax_b.text(1.00, -0.92, r"$+1.828\times 10^{8}$", transform=ax_b.transAxes,
              fontsize=8.6, ha="right", va="top", color="#222222")

    # Bottom axis title
    ax_b.text(0.49, -1.32, "序列坐标位置；区间 = 182814299–182821049", transform=ax_b.transAxes,
              fontsize=10.5, ha="center", va="top", color="#1A1A1A")


def main():
    pal = _resolve_colors()
    fig = plt.figure(figsize=(12.9, 6.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    _draw_panel_e(fig, pal)
    _draw_panel_f(fig, pal)
    _draw_upset_and_setsize(fig, pal)
    _draw_panel_g(fig, pal)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
