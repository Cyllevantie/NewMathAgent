# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import to_rgb, to_hex
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch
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


def _mix_hex(hex_a, hex_b, t):
    ra, ga, ba = to_rgb(hex_a)
    rb, gb, bb = to_rgb(hex_b)
    return to_hex((ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t))


def _darken(hex_c, factor=0.45):
    r, g, b = to_rgb(hex_c)
    return to_hex((r * factor, g * factor, b * factor))


def _get_theme_colors():
    """Return exact Science original colors by default; recolor cleanly when env vars set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "accent": "#C73242",        # crimson red lineages / labels / legend
            "accent_soft": "#D97580",
            "branch": "#1F1F21",        # near-black outer tree lines
            "branch_stem": "#1A1A1C",
            "badge_bg": "#1A1A1C",
            "badge_fg": "#FFFFFF",
            "halo_rgb": to_rgb("#BDBBBC"),
            "halo_alpha": 0.85,
            "inner_main": "#6F6E70",    # highlighted right sector of inner tree
            "inner_rest": "#B0AFB1",    # remaining sectors of inner tree
            "inner_label": "#18181A",
            "inset_bg_l": "#0A0B0A",
            "inset_bg_r": "#0A0B0A",
            "inset_base_l": "#58662E",
            "inset_mid_l": "#999D55",
            "inset_hi_l": "#D8D6A4",
            "inset_edge_l": "#9E9B95",
            "inset_base_r": "#4D4B3E",
            "inset_mid_r": "#8A7C58",
            "inset_hi_r": "#C9B785",
            "label_dark": "#18181A",
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_accent = to_hex(cmap(0.18)[:3])
        c_branch_src = to_hex(cmap(0.78)[:3])
        c_halo = to_hex(cmap(0.55)[:3])
        c_inner_m = to_hex(cmap(0.28)[:3])
        c_inner_r = to_hex(cmap(0.68)[:3])
        c_inset_a = to_hex(cmap(0.35)[:3])
        c_inset_b = to_hex(cmap(0.72)[:3])
    else:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#2E86AB", "#F18F01", "#6C5B7B"]
        c_accent = pal[0]
        c_branch_src = pal[1]
        c_halo = pal[2] if len(pal) > 2 else pal[1]
        c_inner_m = pal[0]
        c_inner_r = pal[1]
        c_inset_a = pal[1]
        c_inset_b = pal[2] if len(pal) > 2 else pal[0]

    return {
        "recolor": True,
        "accent": c_accent,
        "accent_soft": _mix_hex(c_accent, "#FFFFFF", 0.35),
        "branch": _darken(c_branch_src, 0.55),
        "branch_stem": _darken(c_branch_src, 0.45),
        "badge_bg": _darken(c_accent, 0.65),
        "badge_fg": "#FFFFFF",
        "halo_rgb": to_rgb(_mix_hex(c_halo, "#FFFFFF", 0.20)),
        "halo_alpha": 0.90,
        "inner_main": _darken(c_inner_m, 0.80),
        "inner_rest": _mix_hex(c_inner_r, "#FFFFFF", 0.35),
        "inner_label": _darken(c_branch_src, 0.35),
        "inset_bg_l": _darken(c_inset_a, 0.22),
        "inset_bg_r": _darken(c_inset_b, 0.22),
        "inset_base_l": _darken(c_inset_a, 0.65),
        "inset_mid_l": c_inset_a,
        "inset_hi_l": _mix_hex(c_inset_a, "#FFFFFF", 0.55),
        "inset_edge_l": _mix_hex(c_inset_a, "#FFFFFF", 0.70),
        "inset_base_r": _darken(c_inset_b, 0.65),
        "inset_mid_r": c_inset_b,
        "inset_hi_r": _mix_hex(c_inset_b, "#FFFFFF", 0.55),
        "label_dark": _darken(c_branch_src, 0.35),
    }


def _polar(cx, cy, r, deg):
    rad = np.deg2rad(deg)
    return cx + r * np.cos(rad), cy + r * np.sin(rad)


def _arc_points(cx, cy, r, deg1, deg2, step=0.6):
    if deg1 > deg2:
        deg1, deg2 = deg2, deg1
    n = max(6, int(np.ceil((deg2 - deg1) / step)) + 1)
    th = np.deg2rad(np.linspace(deg1, deg2, n))
    return np.column_stack([cx + r * np.cos(th), cy + r * np.sin(th)])


def _build_recursive_clade(rng, leaf_angles, r_min, r_max, depth_bias=0.58,
                           jitter=0.12, max_split=2):
    """Build a realistic binary phylogenetic subtree over sorted leaf_angles.
    Returns (node_angle, node_r, segments_list, leaf_info_list).
    Each segment: (kind, pts) where kind is 'arc' or 'rad'.
    Node dict returned for optional red-branch tracing.
    """
    n = len(leaf_angles)
    if n == 1:
        ang = float(leaf_angles[0])
        return {"ang": ang, "r": r_max, "children": [], "leaves": [ang]}

    # Choose split point (slightly irregular like real phylogenies)
    if n == 2:
        k = 1
    elif n <= 5:
        k = int(rng.integers(1, n))
    else:
        lo = max(1, int(n * 0.22))
        hi = min(n - 1, int(n * 0.78))
        k = int(rng.integers(lo, hi + 1))

    left_ang = leaf_angles[:k]
    right_ang = leaf_angles[k:]

    # Determine child node minimum start radius (deeper splits closer to r_min)
    span = r_max - r_min
    # Use log-like depth progression so tips branch richly near r_max
    t_left = 1.0 - (len(left_ang) / max(n, 2)) ** depth_bias
    t_right = 1.0 - (len(right_ang) / max(n, 2)) ** depth_bias

    r_split = r_min + span * np.clip(rng.uniform(0.06, 0.24) + (0.05 if n <= 4 else 0.0), 0.04, 0.45)
    r_left_min = r_split + (r_max - r_split) * np.clip(0.18 + 0.38 * t_left + rng.uniform(-jitter, jitter), 0.12, 0.78)
    r_right_min = r_split + (r_max - r_split) * np.clip(0.18 + 0.38 * t_right + rng.uniform(-jitter, jitter), 0.12, 0.78)

    if len(left_ang) == 1:
        r_left_min = r_max
    if len(right_ang) == 1:
        r_right_min = r_max

    c_left = _build_recursive_clade(rng, left_ang, r_left_min, r_max, depth_bias, jitter)
    c_right = _build_recursive_clade(rng, right_ang, r_right_min, r_max, depth_bias, jitter)

    ang_mid = 0.5 * (c_left["ang"] + c_right["ang"])
    return {
        "ang": ang_mid,
        "r": r_split,
        "children": [c_left, c_right],
        "leaves": c_left["leaves"] + c_right["leaves"],
    }


def _collect_segments(node, cx, cy, normal_segs, red_segs, red_leaves,
                      force_red=False, mark_ancestor_leaves=None, root_r=None):
    """Traverse tree dict and collect (pts) segments in pixel coords."""
    if mark_ancestor_leaves is None:
        mark_ancestor_leaves = set()

    if root_r is not None and node["r"] > root_r:
        p0 = _polar(cx, cy, root_r, node["ang"])
        p1 = _polar(cx, cy, node["r"], node["ang"])
        if force_red:
            red_segs.append(np.array([p0, p1]))
        else:
            normal_segs.append(np.array([p0, p1]))

    children = node["children"]
    if not children:
        return

    c_angs = [c["ang"] for c in children]
    arc_pts = _arc_points(cx, cy, node["r"], min(c_angs), max(c_angs), step=0.5)
    # Color arc red if ALL leaves are red or specifically flagged
    all_red = all(l in red_leaves for l in node["leaves"])
    if force_red or all_red:
        red_segs.append(arc_pts)
    else:
        normal_segs.append(arc_pts)

    for c in children:
        c_all_red = all(l in red_leaves for l in c["leaves"])
        c_has_anc_red = any(l in mark_ancestor_leaves for l in c["leaves"])
        seg = np.array([_polar(cx, cy, node["r"], c["ang"]), _polar(cx, cy, c["r"], c["ang"])])
        is_seg_red = force_red or c_all_red or (len(c["leaves"]) == 1 and c["leaves"][0] in red_leaves)
        if is_seg_red:
            red_segs.append(seg)
        else:
            normal_segs.append(seg)
        _collect_segments(
            c, cx, cy, normal_segs, red_segs, red_leaves,
            force_red=(force_red or c_all_red),
            mark_ancestor_leaves=mark_ancestor_leaves,
        )


def _draw_radial_halo(ax, cx, cy, r_inner, r_outer, halo_rgb, halo_alpha, zorder=1):
    """Draw smooth soft radial gray/tinted halo outside the inner circular tree."""
    n_grid = 280
    xs = np.linspace(cx - r_outer, cx + r_outer, n_grid)
    ys = np.linspace(cy - r_outer, cy + r_outer, n_grid)
    X, Y = np.meshgrid(xs, ys)
    R = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)

    img = np.zeros((n_grid, n_grid, 4), dtype=float)
    img[:, :, 0] = halo_rgb[0]
    img[:, :, 1] = halo_rgb[1]
    img[:, :, 2] = halo_rgb[2]

    # Soft peak right near r_inner, fading smoothly to 0 at r_outer
    # Inside r_inner stay mostly white with tiny subtle tint right inside the rim
    alpha = np.zeros_like(R)
    outer_mask = (R >= r_inner * 0.94) & (R <= r_outer)
    t_out = np.clip((R[outer_mask] - r_inner * 0.94) / (r_outer - r_inner * 0.94), 0.0, 1.0)
    alpha[outer_mask] = halo_alpha * ((1.0 - t_out) ** 1.65)
    # Very gentle inner bevel right along r_inner edge
    inner_mask = (R >= r_inner * 0.80) & (R < r_inner * 0.94)
    t_in = np.clip((R[inner_mask] - r_inner * 0.80) / (r_inner * 0.14), 0.0, 1.0)
    alpha[inner_mask] = halo_alpha * 0.25 * (t_in ** 1.2)
    img[:, :, 3] = alpha

    ax.imshow(
        img,
        extent=[cx - r_outer, cx + r_outer, cy - r_outer, cy + r_outer],
        origin="lower",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_inner_circle_tree(ax, cx, cy, r_in, colors, rng):
    """Draw the dense full 360-degree inner reference tree inside the halo."""
    # Clean white disk background inside inner circle
    ax.add_patch(Circle((cx, cy), r_in * 1.01, facecolor="#FFFFFF", edgecolor="none", zorder=2))

    # Define clade sectors covering 360 deg (counter-clockwise from 0=+x)
    # Right side (核心簇 L): -66 to +78 deg -> darker emphasized shade
    sectors = [
        # (ang_start, ang_end, n_leaves, r_start_frac, is_main)
        (-66, 76, 130, 0.24, True),     # 核心簇 L (right large sector)
        (80, 92, 8, 0.22, False),       # 簇群 C
        (95, 103, 6, 0.22, False),      # 簇群 B
        (106, 120, 11, 0.22, False),    # 簇群 A
        (124, 156, 36, 0.21, False),    # 主簇 G
        (159, 179, 18, 0.23, False),    # 子簇 B1
        (182, 232, 48, 0.24, False),    # 主簇 P
        (236, 274, 32, 0.23, False),    # 子簇 D
        (277, 283, 5, 0.25, False),     # 分支 V
        (286, 292, 5, 0.25, False),     # 分支 T
    ]

    main_segs = []
    rest_segs = []
    root_connectors = []

    for a0, a1, n_leaves, r_frac, is_main in sectors:
        ang_arr = np.linspace(a0, a1, n_leaves)
        ang_arr = ang_arr + rng.uniform(-0.20, 0.20, size=n_leaves)
        ang_arr = np.sort(np.clip(ang_arr, a0, a1))
        r_tip = r_in * (0.988 if is_main else 0.968)
        tree = _build_recursive_clade(rng, ang_arr, r_in * r_frac, r_tip, depth_bias=0.60, jitter=0.12)
        ns, rs = [], []
        _collect_segments(tree, cx, cy, ns, rs, set())
        if is_main:
            main_segs.extend(ns)
        else:
            rest_segs.extend(ns)
        root_connectors.append(np.array([_polar(cx, cy, r_in * 0.14, tree["ang"]), _polar(cx, cy, tree["r"], tree["ang"])]))

    ax.add_collection(LineCollection(rest_segs, colors=colors["inner_rest"], linewidths=0.58, alpha=0.95, zorder=3))
    ax.add_collection(LineCollection(main_segs, colors=colors["inner_main"], linewidths=0.68, alpha=0.97, zorder=3.5))
    ax.add_collection(LineCollection(root_connectors, colors=colors["inner_rest"], linewidths=0.62, alpha=0.92, zorder=3))
    ax.plot([cx - 8, cx + 10], [cy + 4, cy + 4], color=colors["inner_main"], lw=0.85, zorder=4)
    ax.plot([cx + 1, cx + 1], [cy - 3, cy + 12], color=colors["inner_main"], lw=0.85, zorder=4)
    ax.add_patch(Circle((cx, cy), r_in * 0.15, facecolor="none", edgecolor=colors["inner_rest"], lw=0.62, zorder=3))

    arc_core = _arc_points(cx, cy, r_in * 1.00, -66, 76, step=1.0)
    ax.plot(arc_core[:, 0], arc_core[:, 1], color=colors["inner_main"], lw=0.9, alpha=0.62, zorder=4)


def _draw_inner_labels(ax, cx, cy, r_in, colors):
    """Draw Chinese desensitized clade labels and leader lines around the inner halo."""
    in_labels = [
        (134, r_in * 1.15, "主簇 G", 10.6, "center", "center", "bold"),
        (168, r_in * 1.24, "子簇 B1", 10.3, "right", "center", "normal"),
        (206, r_in * 1.16, "主簇 P", 10.8, "right", "center", "bold"),
        (258, r_in * 1.22, "子簇 D", 10.3, "center", "top", "normal"),
        (-2,  r_in * 1.12, "核心簇 L", 10.8, "left", "center", "bold"),
    ]
    for ang, r_lbl, txt, fsz, ha, va, fw in in_labels:
        x, y = _polar(cx, cy, r_lbl, ang)
        ax.text(
            x, y, txt,
            fontsize=fsz, color=colors["inner_label"], ha=ha, va=va, fontweight=fw,
            bbox=dict(boxstyle="round,pad=0.16", facecolor="#FFFFFF", edgecolor="none", alpha=0.72),
            zorder=8,
        )

    leaders = [
        (113, r_in * 1.01, 113, r_in * 1.50, -10, 4,  "簇群 A", "right", "center"),
        (98,  r_in * 1.01, 98,  r_in * 1.58, -4,  8,  "簇群 B", "center", "bottom"),
        (85,  r_in * 1.01, 85,  r_in * 1.48, 12,  8,  "簇群 C", "left", "center"),
        (280, r_in * 1.02, 280, r_in * 1.54, -2, -12, "分支 V", "center", "top"),
        (290, r_in * 1.02, 290, r_in * 1.38, 22, -6,  "分支 T", "left", "center"),
    ]
    for a0, r0, a1, r1, dx, dy, txt, ha, va in leaders:
        p0 = _polar(cx, cy, r0, a0)
        p1 = _polar(cx, cy, r1, a1)
        p2 = (p1[0] + dx, p1[1] + dy)
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=colors["label_dark"], lw=0.85, zorder=7)
        if abs(dx) > 10:
            ax.plot([p1[0], p2[0] - (3 if dx > 0 else -3)], [p1[1], p2[1]], color=colors["label_dark"], lw=0.85, zorder=7)
        ax.text(p2[0], p2[1], txt, fontsize=10.3, color=colors["inner_label"], ha=ha, va=va, zorder=8)


def _draw_badge(ax, x, y, num, colors, r=10.8):
    """Draw a crisp filled circular numbered badge matching Science style."""
    ax.add_patch(Circle((x, y), r, facecolor=colors["badge_bg"], edgecolor="none", zorder=11))
    ax.text(
        x, y - 0.5, str(num),
        fontsize=8.2, fontweight="bold", color=colors["badge_fg"],
        ha="center", va="center", zorder=12,
    )


def _draw_prickle_insets(ax, colors):
    """Draw pure-code top-right morphology comparison inset boxes."""
    # Coordinates in pixel space (y bottom-up, H=1671)
    # Reference Box1: x=[600,736], y_top=[148,259] -> y=[1412, 1523]
    # Reference Box2: x=[748,848], y_top=[148,259] -> y=[1412, 1523]
    # We enlarge slightly horizontally for clean Chinese caption balance
    x1, w1 = 594, 138
    x2, w2 = 746, 126
    y_bot, h_img, h_cap = 1396, 118, 36
    y_cap = y_bot - h_cap

    # Title centered over both boxes
    ax.text(
        0.5 * (x1 + x2 + w2), y_bot + h_img + 26,
        "分支特征类型",
        fontsize=15.0, fontweight="bold", color=colors["label_dark"],
        ha="center", va="bottom", zorder=10,
    )

    # ---- Left Inset: Broad-base tapered protrusion ----
    ax.add_patch(Rectangle((x1, y_cap), w1, h_img + h_cap, facecolor=colors["inset_bg_l"], edgecolor="#111111", lw=1.0, zorder=8))
    # Subtle dark olive base floor
    base_y = y_bot + 16
    ax.add_patch(Polygon(
        [(x1, y_bot), (x1 + w1, y_bot), (x1 + w1, base_y + 4), (x1 + 92, base_y + 10), (x1 + 40, base_y + 8), (x1, base_y + 1)],
        closed=True, facecolor=colors["inset_base_l"], edgecolor="none", zorder=8.2,
    ))
    # Broad curved conical protrusion shape with layered shading
    outer_pts = np.array([
        [x1 + 14, base_y + 3],
        [x1 + 32, base_y + 12],
        [x1 + 46, base_y + 28],
        [x1 + 52, base_y + 44],
        [x1 + 49, base_y + 58],
        [x1 + 43, base_y + 66],
        [x1 + 56, base_y + 57],
        [x1 + 69, base_y + 44],
        [x1 + 83, base_y + 28],
        [x1 + 100, base_y + 16],
        [x1 + 124, base_y + 8],
        [x1 + 132, base_y + 5],
        [x1 + 132, y_bot + 2],
        [x1 + 14, y_bot + 2],
    ])
    ax.add_patch(Polygon(outer_pts, closed=True, facecolor=colors["inset_mid_l"], edgecolor=colors["inset_edge_l"], lw=0.6, zorder=8.5))
    # Inner lighter highlight ridge
    mid_pts = np.array([
        [x1 + 34, base_y + 11],
        [x1 + 49, base_y + 29],
        [x1 + 54, base_y + 46],
        [x1 + 46, base_y + 63],
        [x1 + 58, base_y + 52],
        [x1 + 74, base_y + 34],
        [x1 + 96, base_y + 17],
        [x1 + 110, base_y + 8],
    ])
    ax.add_patch(Polygon(mid_pts, closed=True, facecolor=colors["inset_hi_l"], edgecolor="none", alpha=0.72, zorder=8.6))
    # Dashed silhouette contour just like original mask overlay
    ax.plot(outer_pts[:12, 0], outer_pts[:12, 1], color="#D6D4D0", lw=0.65, ls=(0, (3, 2.5)), alpha=0.75, zorder=8.8)
    # Crisp white scale bar "1 cm"
    sb1_y = y_bot + h_img - 22
    ax.plot([x1 + w1 * 0.56, x1 + w1 * 0.90], [sb1_y, sb1_y], color="#FFFFFF", lw=2.3, solid_capstyle="butt", zorder=9.2)
    ax.text(x1 + w1 * 0.73, sb1_y + 6, "1 cm", fontsize=9.8, fontweight="bold", color="#FFFFFF", ha="center", va="bottom", zorder=9.2)
    # Caption inside black bottom strip
    ax.add_patch(Rectangle((x1, y_cap), w1, h_cap, facecolor="#0B0C0C", edgecolor="none", zorder=9.0))
    ax.text(x1 + w1 * 0.5, y_cap + h_cap * 0.52, "宽基型", fontsize=12.0, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=9.5)

    # ---- Right Inset: Needle-like slender spike ----
    ax.add_patch(Rectangle((x2, y_cap), w2, h_img + h_cap, facecolor=colors["inset_bg_r"], edgecolor="#111111", lw=1.0, zorder=8))
    # Slight olive/dark base mound
    ax.add_patch(Polygon(
        [(x2, y_bot), (x2 + w2, y_bot), (x2 + w2, base_y + 2), (x2 + 68, base_y + 8), (x2 + 30, base_y + 3), (x2, y_bot + 10)],
        closed=True, facecolor=colors["inset_base_r"], edgecolor="none", zorder=8.2,
    ))
    # Tall slender needle tilted slightly left
    needle_pts = np.array([
        [x2 + 64, base_y + 4],
        [x2 + 57, base_y + 30],
        [x2 + 49, base_y + 60],
        [x2 + 43, base_y + 88],
        [x2 + 45, base_y + 89],
        [x2 + 54, base_y + 62],
        [x2 + 64, base_y + 31],
        [x2 + 73, base_y + 5],
    ])
    ax.add_patch(Polygon(needle_pts, closed=True, facecolor=colors["inset_mid_r"], edgecolor="none", zorder=8.5))
    # Highlight stripe along needle center
    needle_hi = np.array([
        [x2 + 66, base_y + 6],
        [x2 + 58, base_y + 34],
        [x2 + 49, base_y + 66],
        [x2 + 44, base_y + 88],
        [x2 + 47, base_y + 67],
        [x2 + 56, base_y + 35],
        [x2 + 68, base_y + 8],
    ])
    ax.add_patch(Polygon(needle_hi, closed=True, facecolor=colors["inset_hi_r"], edgecolor="none", alpha=0.80, zorder=8.6))
    # Dashed silhouette contour
    ax.plot([x2 + 12, x2 + 64, x2 + 43, x2 + 74, x2 + w2 - 6],
            [base_y + 3, base_y + 6, base_y + 89, base_y + 6, base_y + 3],
            color="#D6D4D0", lw=0.6, ls=(0, (3, 2.5)), alpha=0.70, zorder=8.8)
    # Crisp white scale bar "1 cm"
    sb2_y = y_bot + h_img - 22
    ax.plot([x2 + w2 * 0.50, x2 + w2 * 0.88], [sb2_y, sb2_y], color="#FFFFFF", lw=2.3, solid_capstyle="butt", zorder=9.2)
    ax.text(x2 + w2 * 0.69, sb2_y + 6, "1 cm", fontsize=9.8, fontweight="bold", color="#FFFFFF", ha="center", va="bottom", zorder=9.2)
    # Caption inside black bottom strip
    ax.add_patch(Rectangle((x2, y_cap), w2, h_cap, facecolor="#0B0C0C", edgecolor="none", zorder=9.0))
    ax.text(x2 + w2 * 0.5, y_cap + h_cap * 0.52, "细针型", fontsize=12.0, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=9.5)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    W, H = 1010.0, 1671.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Tiny invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.scatter([1.0, W - 1.0], [1.0, H - 1.0], s=0.1, color="#FFFFFF", alpha=0.01, zorder=0)

    colors = _get_theme_colors()
    rng = np.random.default_rng(793)

    # ---- Geometry centers ----
    cx_in, cy_in, r_in = 285.0, 742.0, 140.0
    cx_out, cy_out, R_out = 90.0, 845.0, 638.0

    # ---- 1. Inner Halo + Inner Full Circular Tree + Inner Labels ----
    _draw_radial_halo(ax, cx_in, cy_in, r_in, r_in + 82.0, colors["halo_rgb"], min(0.92, colors["halo_alpha"] + 0.06), zorder=1)
    _draw_inner_circle_tree(ax, cx_in, cy_in, r_in, colors, rng)
    _draw_inner_labels(ax, cx_in, cy_in, r_in, colors)

    # ---- 2. Outer Semicircular Phylogenetic Tree ----
    clades_spec = [
        # Top-most sister clade (A1..A5 red long stems)
        ("C0",  74.5,  83.5, 11, 206.0, [2, 3, 5, 6, 8]),
        # Upper clade (B1..B4, badges 1 & 2)
        ("C1",  57.5,  72.0, 26, 260.0, [16, 18, 22]),
        # Upper-right large fan (C1, C2 badges 10 & 9)
        ("C2",  16.0,  56.0, 74, 314.0, [16]),
        # Right-upper short clade (D1)
        ("C3",   7.2,  15.0, 16, 378.0, [3]),
        # Dense central clade (E1..E9, badges 11 & 12, dense red cluster)
        ("C4", -14.8,   6.0, 52, 412.0, [12, 17, 19, 20, 21, 22, 23, 24, 25, 27, 29, 31, 32]),
        # Lower-mid clade (F1..F6, badges 3, 4, 7, 8, 5, 6)
        ("C5", -37.2, -16.0, 44, 410.0, [14, 17, 18, 25, 34, 36]),
        # Lower-right clade (G1..G4)
        ("C6", -59.0, -38.8, 36, 384.0, [12, 27]),
        # Bottom clade (H1..H6, badges 13 & 14, plus J1)
        ("C7", -81.5, -60.2, 38, 348.0, [2, 18, 19, 20, 21, 22, 24]),
    ]

    normal_segs = []
    red_segs = []
    all_clade_nodes = []
    clade_leaf_angles = {}

    for cname, a0, a1, n_leaves, r_base, red_idx in clades_spec:
        ang_arr = np.linspace(a0, a1, n_leaves)
        step = (a1 - a0) / max(n_leaves - 1, 1)
        ang_arr = ang_arr + rng.uniform(-0.16 * step, 0.16 * step, size=n_leaves)
        ang_arr = np.sort(np.clip(ang_arr, a0, a1))
        red_set = {float(ang_arr[i]) for i in red_idx if 0 <= i < n_leaves}
        tree = _build_recursive_clade(rng, ang_arr, r_base, R_out, depth_bias=0.64, jitter=0.10)
        if cname == "C0":
            c0_red_leaves = sorted(red_set)
            _collect_segments(tree, cx_out, cy_out, normal_segs, red_segs, red_set)
            for la in c0_red_leaves:
                red_segs.append(np.array([_polar(cx_out, cy_out, 196.0, la), _polar(cx_out, cy_out, R_out, la)]))
        else:
            _collect_segments(tree, cx_out, cy_out, normal_segs, red_segs, red_set)
        all_clade_nodes.append((cname, tree, r_base, a0, a1))
        clade_leaf_angles[cname] = (ang_arr, red_idx)

    # ---- Backbone connectors wrapping cleanly around the inner circle moat ----
    root_r = 186.0
    root_ang = 68.5
    p_rt = _polar(cx_out, cy_out, root_r - 12, root_ang)
    p_rt2 = _polar(cx_out, cy_out, root_r + 12, root_ang)
    ax.plot([p_rt[0], p_rt2[0]], [p_rt[1], p_rt2[1]], color=colors["branch_stem"], lw=1.7, zorder=7)

    prev_ang = root_ang
    prev_r = root_r
    backbone_radii = {1: 224.0, 2: 262.0, 3: 320.0, 4: 382.0, 5: 392.0, 6: 372.0, 7: 340.0}
    for i, (cname, node, r_base, a0, a1) in enumerate(all_clade_nodes):
        c_ang = node["ang"]
        c_r = node["r"]
        if i == 0:
            normal_segs.append(_arc_points(cx_out, cy_out, 196.0, min(root_ang, c_ang), max(root_ang, c_ang)))
            normal_segs.append(np.array([_polar(cx_out, cy_out, 196.0, c_ang), _polar(cx_out, cy_out, c_r, c_ang)]))
            prev_ang = root_ang
            prev_r = 212.0
            normal_segs.append(np.array([_polar(cx_out, cy_out, root_r, root_ang), _polar(cx_out, cy_out, prev_r, root_ang)]))
        else:
            arc_r = backbone_radii[i]
            if abs(arc_r - prev_r) > 1.0:
                normal_segs.append(np.array([_polar(cx_out, cy_out, prev_r, prev_ang), _polar(cx_out, cy_out, arc_r, prev_ang)]))
            arc_pts = _arc_points(cx_out, cy_out, arc_r, min(prev_ang, c_ang), max(prev_ang, c_ang), step=0.5)
            d_in = np.sqrt((arc_pts[:, 0] - cx_in) ** 2 + (arc_pts[:, 1] - cy_in) ** 2)
            min_clear = r_in + 46.0
            if np.any(d_in < min_clear):
                mask = d_in < min_clear
                vx = arc_pts[mask, 0] - cx_in
                vy = arc_pts[mask, 1] - cy_in
                arc_pts[mask, 0] = cx_in + vx / d_in[mask] * min_clear
                arc_pts[mask, 1] = cy_in + vy / d_in[mask] * min_clear
            normal_segs.append(arc_pts)
            normal_segs.append(np.array([_polar(cx_out, cy_out, arc_r, c_ang), _polar(cx_out, cy_out, c_r, c_ang)]))
            prev_ang = c_ang
            prev_r = arc_r

    # Long dramatic red stems matching reference visual punch
    c1_angs, _ = clade_leaf_angles["C1"]
    for ri in [16, 18, 22]:
        red_segs.append(np.array([_polar(cx_out, cy_out, 536.0, float(c1_angs[ri])), _polar(cx_out, cy_out, R_out, float(c1_angs[ri]))]))
    c2_angs, _ = clade_leaf_angles["C2"]
    red_segs.append(np.array([_polar(cx_out, cy_out, 455.0, float(c2_angs[16])), _polar(cx_out, cy_out, R_out, float(c2_angs[16]))]))
    c3_angs, _ = clade_leaf_angles["C3"]
    red_segs.append(np.array([_polar(cx_out, cy_out, 558.0, float(c3_angs[3])), _polar(cx_out, cy_out, R_out, float(c3_angs[3]))]))
    c4_angs, _ = clade_leaf_angles["C4"]
    for ri in [17, 19, 20, 21, 22, 23, 24, 25, 27, 29]:
        r_from = 530.0 if ri in (20, 21, 22, 23, 24) else 562.0
        red_segs.append(np.array([_polar(cx_out, cy_out, r_from, float(c4_angs[ri])), _polar(cx_out, cy_out, R_out, float(c4_angs[ri]))]))
    c5_angs, _ = clade_leaf_angles["C5"]
    for ri in [14, 17, 18, 25, 34, 36]:
        r_from = 548.0 if ri in (14, 25, 36) else 576.0
        red_segs.append(np.array([_polar(cx_out, cy_out, r_from, float(c5_angs[ri])), _polar(cx_out, cy_out, R_out, float(c5_angs[ri]))]))
    c6_angs, _ = clade_leaf_angles["C6"]
    red_segs.append(np.array([_polar(cx_out, cy_out, 478.0, float(c6_angs[27])), _polar(cx_out, cy_out, R_out, float(c6_angs[27]))]))
    red_segs.append(np.array([_polar(cx_out, cy_out, 540.0, float(c6_angs[12])), _polar(cx_out, cy_out, R_out, float(c6_angs[12]))]))
    c7_angs, _ = clade_leaf_angles["C7"]
    for ri in [2, 18, 19, 20, 21, 22, 24]:
        red_segs.append(np.array([_polar(cx_out, cy_out, 526.0, float(c7_angs[ri])), _polar(cx_out, cy_out, R_out, float(c7_angs[ri]))]))

    # Render tree LineCollections (crisp black, subtle white underlay + bold crimson red on top)
    ax.add_collection(LineCollection(normal_segs, colors=colors["branch"], linewidths=1.02, capstyle="round", joinstyle="round", zorder=5))
    ax.add_collection(LineCollection(red_segs, colors="#FFFFFF", linewidths=2.9, capstyle="round", joinstyle="round", alpha=0.82, zorder=5.6))
    ax.add_collection(LineCollection(red_segs, colors=colors["accent"], linewidths=1.95, capstyle="round", joinstyle="round", zorder=6))

    # ---- 3. Outer Tree Tip Labels & Numbered Badges (1..14) ----
    def _tip_label(ang, text, is_red=False, dr=9.0, fsz=8.8):
        x, y = _polar(cx_out, cy_out, R_out + dr, ang)
        ax.text(
            x, y, text,
            fontsize=fsz, color=(colors["accent"] if is_red else colors["label_dark"]),
            rotation=ang, rotation_mode="anchor", ha="left", va="center", zorder=9,
        )

    def _tip_badge(ang, num, dr=76.0, connector_start=48.0, bracket_span=None):
        if bracket_span is not None:
            a_lo, a_hi = bracket_span
            r_b = R_out + connector_start
            arc_b = _arc_points(cx_out, cy_out, r_b, a_lo, a_hi, step=0.5)
            ax.plot(arc_b[:, 0], arc_b[:, 1], color=colors["label_dark"], lw=1.1, zorder=9)
            for ae in (a_lo, a_hi):
                p0 = _polar(cx_out, cy_out, r_b - 8, ae)
                p1 = _polar(cx_out, cy_out, r_b, ae)
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=colors["label_dark"], lw=1.1, zorder=9)
            a_mid = 0.5 * (a_lo + a_hi)
            p_start = _polar(cx_out, cy_out, r_b, a_mid)
            p_end = _polar(cx_out, cy_out, R_out + dr - 12, a_mid)
            ax.plot([p_start[0], p_end[0]], [p_start[1], p_end[1]], color=colors["label_dark"], lw=1.1, zorder=9)
        elif connector_start < dr - 10:
            p_start = _polar(cx_out, cy_out, R_out + connector_start, ang)
            p_end = _polar(cx_out, cy_out, R_out + dr - 12, ang)
            ax.plot([p_start[0], p_end[0]], [p_start[1], p_end[1]], color=colors["label_dark"], lw=1.1, zorder=9)
        bx, by = _polar(cx_out, cy_out, R_out + dr, ang)
        _draw_badge(ax, bx, by, num, colors, r=10.6)

    # C0: Top 5 red labels (wide clean spacing >= 2.2 deg, zero overlap)
    c0_labels = [
        (83.6, "系A1", True),
        (81.4, "系A2", True),
        (79.2, "系A3", True),
        (77.0, "系A4", True),
        (74.8, "系A5", True),
    ]
    for ang, txt, is_r in c0_labels:
        _tip_label(ang, txt, is_r, dr=9, fsz=8.8)

    # C1: Upper red/black group + badges 1, 2
    c1_labels = [
        (70.5, "系B1", True),
        (68.2, "系B2", True),
        (65.8, "系B3", False),
        (63.4, "系B4", True),
    ]
    for ang, txt, is_r in c1_labels:
        _tip_label(ang, txt, is_r, dr=9, fsz=8.8)
    _tip_badge(65.8, 1, dr=78, connector_start=48)
    _tip_badge(69.3, 2, dr=104, connector_start=64, bracket_span=(68.1, 70.6))

    # C2: Upper-mid right (10, 9)
    _tip_label(28.0, "样本 C01", True, dr=9, fsz=9.5)
    _tip_badge(28.0, 10, dr=98, connector_start=68)
    _tip_label(23.5, "样本 C02", False, dr=9, fsz=9.5)
    _tip_badge(23.5, 9, dr=98, connector_start=68)

    # C3: D01
    _tip_label(9.8, "样本 D01", True, dr=9, fsz=9.4)

    # C4: Central cluster (11, 12, tight red cluster, clean vertical step 2.3 deg)
    _tip_label(3.8,   "样本 E01", False, dr=9, fsz=8.8)
    _tip_badge(4.8, 11, dr=138, connector_start=106, bracket_span=(3.3, 6.2))
    _tip_label(1.4,   "样本 E02", False, dr=9, fsz=8.8)
    _tip_label(-0.9,  "样本 E03", True,  dr=9, fsz=8.8)
    _tip_label(-3.2,  "样本 E04", True,  dr=9, fsz=8.8)
    _tip_label(-5.5,  "样本 E05", True,  dr=9, fsz=8.8)
    _tip_badge(-5.5, 12, dr=104, connector_start=72)
    _tip_label(-7.8,  "样本 E06", True,  dr=9, fsz=8.8)
    _tip_label(-10.1, "样本 E07", True,  dr=9, fsz=8.8)
    _tip_label(-12.4, "样本 E08", True,  dr=9, fsz=8.8)
    _tip_label(-14.7, "样本 E09", False, dr=9, fsz=8.8)

    # C5: Lower-mid (F01..F06, badges 4, 3, 7, 8, 5, 6)
    _tip_label(-16.9, "样本 F01", True, dr=9, fsz=8.8)
    _tip_label(-19.8, "样本 F02", True, dr=9, fsz=8.8)
    _tip_label(-22.8, "样本 F03", True, dr=9, fsz=8.8)
    _tip_badge(-19.8, 4, dr=122, connector_start=88, bracket_span=(-20.6, -18.9))
    _tip_badge(-22.8, 3, dr=108, connector_start=74)
    _tip_label(-27.0, "样本 F04", True, dr=9, fsz=9.0)
    _tip_badge(-27.0, 7, dr=108, connector_start=76, bracket_span=(-27.8, -26.2))
    _tip_badge(-29.2, 8, dr=114, connector_start=114)
    _tip_label(-32.2, "样本 F05", True, dr=9, fsz=8.8)
    _tip_label(-35.4, "样本 F06", True, dr=9, fsz=8.8)
    _tip_badge(-35.4, 5, dr=104, connector_start=72)
    _tip_badge(-37.6, 6, dr=110, connector_start=110)

    # C6: Lower-right
    _tip_label(-41.2, "样本 G01", True,  dr=9, fsz=9.2)
    _tip_label(-46.8, "样本 G02", False, dr=9, fsz=9.2)
    _tip_label(-52.5, "样本 G03", True,  dr=9, fsz=9.2)
    _tip_label(-57.8, "样本 G04", False, dr=9, fsz=9.2)

    # C7: Bottom cluster (H1..H6, badges 13, 14, plus J1)
    c7_labels = [
        (-60.4, "系H1", True),
        (-62.9, "系H2", True),
        (-65.4, "系H3", True),
        (-67.9, "系H4", True),
        (-70.4, "系H5", False),
        (-72.9, "系H6", True),
        (-80.8, "系J1", True),
    ]
    for ang, txt, is_r in c7_labels:
        _tip_label(ang, txt, is_r, dr=9, fsz=8.8)
    _tip_badge(-70.4, 13, dr=80, connector_start=50)
    _tip_badge(-72.9, 14, dr=80, connector_start=50)

    # ---- 4. Root Node Callout & Lower-Left Legend ----
    p_call = _polar(cx_out, cy_out, root_r - 16, root_ang)
    ax.text(
        p_call[0] - 18, p_call[1] + 2,
        "特征涌现\n~6 周期",
        fontsize=10.8, fontweight="normal", color=colors["label_dark"],
        ha="right", va="center", linespacing=1.24, zorder=10,
    )

    # Legend box (lower left, generous breathing room)
    leg_x, leg_y, leg_s = 104.0, 472.0, 19.0
    ax.add_patch(Rectangle((leg_x, leg_y), leg_s, leg_s, facecolor=colors["accent"], edgecolor="#1E1E1E", lw=0.85, zorder=10))
    ax.text(
        leg_x + leg_s + 11.0, leg_y + leg_s * 0.5,
        "特征退化或\n受抑制",
        fontsize=10.8, color=colors["label_dark"], ha="left", va="center", linespacing=1.22, zorder=10,
    )

    # ---- 5. Top-Right Morphology Type Inset Panel ----
    _draw_prickle_insets(ax, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
