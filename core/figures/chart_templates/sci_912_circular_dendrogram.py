# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Wedge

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


def _hex_to_rgb(hex_color):
    s = hex_color.lstrip("#")
    return tuple(int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    r, g, b = [max(0, min(255, int(round(c * 255.0)))) for c in rgb[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def _blend_with_white(color, weight):
    rgb = matplotlib.colors.to_rgb(color)
    out = tuple(weight * c + (1.0 - weight) for c in rgb)
    return _rgb_to_hex(out)


def _blend_with_dark(color, weight=0.55):
    rgb = matplotlib.colors.to_rgb(color)
    out = tuple(weight * c + (1.0 - weight) * 0.15 for c in rgb)
    return _rgb_to_hex(out)


def _resolve_theme_colors():
    """Return exact original colors by default; respond strongly to recolor env hooks."""
    default = {
        "clade1_bg": "#CFDEE1",
        "clade1_hi": "#358CCC",
        "clade2_bg": "#F1C9C8",
        "clade2_hi": "#F25144",
        "clade3_bg": "#C2C3C4",
        "branch": "#141414",
        "node_dot": "#0B0B0B",
        "guide": "#4A5440",
        "text": "#111111",
        "hi_text": "#FFFFFF",
        "scale": "#4D4D4D",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c1 = _rgb_to_hex(cmap(0.18))
        c2 = _rgb_to_hex(cmap(0.55))
        c3 = _rgb_to_hex(cmap(0.84))
        return {
            **default,
            "clade1_bg": _blend_with_white(c1, 0.36),
            "clade1_hi": c1,
            "clade2_bg": _blend_with_white(c2, 0.36),
            "clade2_hi": c2,
            "clade3_bg": _blend_with_white(c3, 0.36),
            "guide": _blend_with_dark(c1, 0.45),
        }

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c1, c2, c3 = pal[0], pal[1], pal[2]
        return {
            **default,
            "clade1_bg": _blend_with_white(c1, 0.36),
            "clade1_hi": c1,
            "clade2_bg": _blend_with_white(c2, 0.36),
            "clade2_hi": c2,
            "clade3_bg": _blend_with_white(c3, 0.36),
            "guide": _blend_with_dark(c3, 0.45),
        }

    return default


def _build_balanced_tree(leaf_indices, leaf_angles, r_root, r_tip_min, r_tip_max, rng,
                         dot_prob=0.58, depth=0):
    """Build a realistic recursive cladogram node:
    dict(angle, radius, children, leaf_idx, has_dot).
    """
    n = len(leaf_indices)
    if n == 1:
        idx = leaf_indices[0]
        r_tip = float(rng.uniform(r_tip_min, r_tip_max))
        return {
            "angle": float(leaf_angles[idx]),
            "radius": r_tip,
            "children": [],
            "leaf_idx": idx,
            "has_dot": False,
        }

    if n == 2:
        split = 1
    else:
        # Favor slightly asymmetric splits for natural phylogenetic topology
        lo = max(1, int(round(n * 0.22)))
        hi = min(n - 1, int(round(n * 0.78)))
        if hi <= lo:
            split = n // 2
        else:
            split = int(rng.integers(lo, hi + 1))

    left_ids = leaf_indices[:split]
    right_ids = leaf_indices[split:]

    # Internal node radial progression
    span_r = max(0.025, (r_tip_min - r_root))
    frac = 0.24 + 0.36 * rng.random() if depth == 0 else 0.18 + 0.40 * rng.random()
    r_next_min = min(r_tip_min - 0.015, r_root + span_r * frac)
    if r_next_min <= r_root + 0.012:
        r_next_min = r_root + 0.012

    left_child = _build_balanced_tree(
        left_ids, leaf_angles, r_next_min, r_tip_min, r_tip_max, rng, dot_prob, depth + 1
    )
    right_child = _build_balanced_tree(
        right_ids, leaf_angles, r_next_min, r_tip_min, r_tip_max, rng, dot_prob, depth + 1
    )

    child_min_r = min(left_child["radius"], right_child["radius"])
    # Place current node slightly inside its nearest child
    r_node = min(r_root + rng.uniform(0.012, max(0.022, (child_min_r - r_root) * 0.65)),
                 child_min_r - 0.010)
    if r_node < r_root:
        r_node = r_root

    a_node = 0.5 * (left_child["angle"] + right_child["angle"])
    has_dot = (rng.random() < dot_prob) or (n <= 3 and rng.random() < 0.75)
    return {
        "angle": float(a_node),
        "radius": float(r_node),
        "children": [left_child, right_child],
        "leaf_idx": None,
        "has_dot": has_dot,
    }


def _build_ladder_tree(leaf_indices, leaf_angles, r_start, r_end, r_tip_vals, rng,
                       from_left=True, dot_prob=0.62):
    """Build a cascading comb/ladder-style subtree matching distinctive clades."""
    n = len(leaf_indices)
    if n == 1:
        idx = leaf_indices[0]
        return {
            "angle": float(leaf_angles[idx]),
            "radius": float(r_tip_vals[idx]),
            "children": [],
            "leaf_idx": idx,
            "has_dot": False,
        }

    # Occasionally create a small sister pair to look natural rather than rigid
    if n >= 4 and rng.random() < 0.35:
        pair_size = 2
        if from_left:
            head_ids = leaf_indices[:pair_size]
            tail_ids = leaf_indices[pair_size:]
        else:
            head_ids = leaf_indices[-pair_size:]
            tail_ids = leaf_indices[:-pair_size]
        r_mid = r_start + (r_end - r_start) * 0.25
        c_head = _build_balanced_tree(
            head_ids, leaf_angles, r_mid,
            min(r_tip_vals[i] for i in head_ids) - 0.005,
            max(r_tip_vals[i] for i in head_ids) + 0.005,
            rng, dot_prob=dot_prob, depth=2,
        )
        c_tail = _build_ladder_tree(
            tail_ids, leaf_angles, r_mid, r_end, r_tip_vals, rng,
            from_left=from_left, dot_prob=dot_prob,
        )
    else:
        if from_left:
            head_id = [leaf_indices[0]]
            tail_ids = leaf_indices[1:]
        else:
            head_id = [leaf_indices[-1]]
            tail_ids = leaf_indices[:-1]
        r_step = r_start + (r_end - r_start) / max(n, 2)
        c_head = {
            "angle": float(leaf_angles[head_id[0]]),
            "radius": float(r_tip_vals[head_id[0]]),
            "children": [],
            "leaf_idx": head_id[0],
            "has_dot": False,
        }
        c_tail = _build_ladder_tree(
            tail_ids, leaf_angles, r_step, r_end, r_tip_vals, rng,
            from_left=from_left, dot_prob=dot_prob,
        )

    r_node = min(r_start, c_head["radius"] - 0.012, c_tail["radius"] - 0.012)
    r_node = max(0.06, r_node)
    children = [c_head, c_tail] if from_left else [c_tail, c_head]
    a_node = 0.5 * (children[0]["angle"] + children[1]["angle"])
    return {
        "angle": float(a_node),
        "radius": float(r_node),
        "children": children,
        "leaf_idx": None,
        "has_dot": (rng.random() < dot_prob),
    }


def _collect_leaves(node, out):
    if node["leaf_idx"] is not None:
        out[node["leaf_idx"]] = node["radius"]
    else:
        for ch in node["children"]:
            _collect_leaves(ch, out)


def _draw_arc(ax, radius, deg1, deg2, color, lw=0.72, zorder=4):
    if abs(deg2 - deg1) < 1e-4:
        return
    a0, a1 = (deg1, deg2) if deg1 <= deg2 else (deg2, deg1)
    n_pts = max(12, int(abs(a1 - a0) * 1.6))
    th = np.deg2rad(np.linspace(a0, a1, n_pts))
    ax.plot(radius * np.cos(th), radius * np.sin(th), color=color, lw=lw,
            solid_capstyle="round", zorder=zorder)


def _draw_radial(ax, deg, r1, r2, color, lw=0.72, ls="-", zorder=4):
    th = np.deg2rad(deg)
    ax.plot([r1 * np.cos(th), r2 * np.cos(th)], [r1 * np.sin(th), r2 * np.sin(th)],
            color=color, lw=lw, linestyle=ls, solid_capstyle="round", zorder=zorder)


def _draw_tree(ax, node, branch_color, dot_color, lw=0.72, ms=2.1, zorder=4):
    if not node["children"]:
        return
    child_angles = [ch["angle"] for ch in node["children"]]
    _draw_arc(ax, node["radius"], min(child_angles), max(child_angles),
              branch_color, lw=lw, zorder=zorder)
    for ch in node["children"]:
        _draw_radial(ax, ch["angle"], node["radius"], ch["radius"],
                     branch_color, lw=lw, zorder=zorder)
        _draw_tree(ax, ch, branch_color, dot_color, lw=lw, ms=ms, zorder=zorder)
    if node["has_dot"]:
        th = np.deg2rad(node["angle"])
        ax.plot(node["radius"] * np.cos(th), node["radius"] * np.sin(th),
                marker="o", markersize=ms, color=dot_color, markeredgewidth=0, zorder=zorder + 2)


def _make_desensitized_labels(count, prefixes, seed):
    rng = np.random.default_rng(seed)
    labels = []
    for i in range(count):
        pfx = prefixes[i % len(prefixes)]
        num = int(rng.integers(100, 999))
        ver = 1 if rng.random() < 0.92 else 2
        labels.append(f"{pfx}{num}.{ver}")
    return labels


def _render_label(ax, angle_deg, r_anchor, text, color, fontsize=5.8,
                  fontweight="normal", zorder=6):
    # Normalize angle to (-180, 180]
    ang = ((angle_deg + 180.0) % 360.0) - 180.0
    th = np.deg2rad(angle_deg)
    x = r_anchor * np.cos(th)
    y = r_anchor * np.sin(th)
    if -90.0 < ang <= 90.0:
        ha = "right"
        rot = ang
    else:
        ha = "left"
        rot = ang - 180.0
    ax.text(
        x, y, text,
        color=color,
        fontsize=fontsize,
        fontweight=fontweight,
        ha=ha,
        va="center",
        rotation=rot,
        rotation_mode="anchor",
        zorder=zorder,
    )


def _estimate_label_inner_radius(text, r_anchor, is_bold=False):
    """Estimate radial start position of an outer-aligned label for dotted guide line."""
    width = 0.0
    for ch in text:
        if ord(ch) > 127:
            width += 0.0145 if not is_bold else 0.0185
        else:
            width += 0.0080 if not is_bold else 0.0102
    return max(0.68, r_anchor - width - 0.012)


def _build_full_tree(rng):
    """Construct exact 3-clade circular topology matching lib1_11567_p01.png."""
    # Clade III: 23 leaves, counter-clockwise 68.8° -> 146.8°
    n3 = 23
    ang3 = np.linspace(68.8, 146.8, n3)
    # Branch tips vary: rightmost longer, cascading ladder toward left
    tips3 = np.array([
        0.48, 0.50, 0.44, 0.54, 0.56, 0.55,
        0.49, 0.47, 0.51, 0.48, 0.53, 0.52,
        0.46, 0.49, 0.52, 0.50, 0.48, 0.44,
        0.42, 0.41, 0.40, 0.39, 0.36,
    ]) + rng.uniform(-0.018, 0.018, n3)
    tips3 = np.clip(tips3, 0.32, 0.60)

    c3_a = _build_balanced_tree([0, 1], ang3, 0.14, 0.43, 0.52, rng, dot_prob=0.65)
    c3_b = _build_balanced_tree([2, 3, 4, 5], ang3, 0.21, 0.43, 0.57, rng, dot_prob=0.65)
    c3_c = _build_balanced_tree(list(range(6, 14)), ang3, 0.19, 0.38, 0.54, rng, dot_prob=0.58)
    c3_d = _build_ladder_tree(list(range(14, 23)), ang3, 0.26, 0.47, tips3, rng,
                              from_left=False, dot_prob=0.72)
    c3_mid = {
        "angle": 0.5 * (c3_b["angle"] + c3_c["angle"]),
        "radius": 0.135,
        "children": [c3_b, c3_c],
        "leaf_idx": None,
        "has_dot": True,
    }
    c3_left = {
        "angle": 0.5 * (c3_mid["angle"] + c3_d["angle"]),
        "radius": 0.105,
        "children": [c3_mid, c3_d],
        "leaf_idx": None,
        "has_dot": False,
    }
    root_c3 = {
        "angle": 0.5 * (c3_a["angle"] + c3_left["angle"]),
        "radius": 0.075,
        "children": [c3_a, c3_left],
        "leaf_idx": None,
        "has_dot": False,
    }

    # Clade II: 22 leaves, counter-clockwise -8.2° -> 64.8°
    n2 = 22
    ang2 = np.linspace(-8.2, 64.8, n2)
    tips2 = np.array([
        0.44, 0.45, 0.43, 0.46, 0.47, 0.44,
        0.42, 0.43, 0.44, 0.43, 0.42, 0.41,
        0.42, 0.44, 0.45, 0.44, 0.43, 0.42,
        0.41, 0.42, 0.41, 0.40,
    ]) + rng.uniform(-0.012, 0.012, n2)
    tips2 = np.clip(tips2, 0.39, 0.49)

    c2_low = _build_balanced_tree(list(range(0, 6)), ang2, 0.34, 0.41, 0.47, rng, dot_prob=0.68)
    c2_mid = _build_ladder_tree(list(range(6, 17)), ang2, 0.33, 0.41, tips2, rng,
                                from_left=True, dot_prob=0.64)
    c2_high = _build_balanced_tree(list(range(17, 22)), ang2, 0.33, 0.395, 0.44, rng, dot_prob=0.66)
    c2_upper = {
        "angle": 0.5 * (c2_mid["angle"] + c2_high["angle"]),
        "radius": 0.255,
        "children": [c2_mid, c2_high],
        "leaf_idx": None,
        "has_dot": False,
    }
    root_c2 = {
        "angle": 0.5 * (c2_low["angle"] + c2_upper["angle"]),
        "radius": 0.195,
        "children": [c2_low, c2_upper],
        "leaf_idx": None,
        "has_dot": False,
    }

    # Clade I: 54 leaves, counter-clockwise 160.2° -> 347.2°
    n1 = 54
    ang1 = np.linspace(160.2, 347.2, n1)
    tips1 = rng.uniform(0.41, 0.53, n1)
    # Keep highlighted strips starting neatly behind realistic branch tips
    tips1[2] = 0.46    # key-1A (Xte1B pos)
    tips1[24] = 0.45   # key-1B (AarB pos)
    tips1[33] = 0.44   # key-1C (PpnB pos)

    c1_s1 = _build_balanced_tree(list(range(0, 7)), ang1, 0.35, 0.43, 0.51, rng, dot_prob=0.66)
    c1_s2 = _build_balanced_tree(list(range(7, 17)), ang1, 0.31, 0.41, 0.51, rng, dot_prob=0.62)
    c1_s3 = _build_balanced_tree(list(range(17, 26)), ang1, 0.32, 0.42, 0.52, rng, dot_prob=0.65)
    c1_s4 = _build_balanced_tree(list(range(26, 36)), ang1, 0.33, 0.41, 0.49, rng, dot_prob=0.66)
    c1_s5 = _build_balanced_tree(list(range(36, 46)), ang1, 0.32, 0.41, 0.51, rng, dot_prob=0.60)
    c1_s6 = _build_balanced_tree(list(range(46, 54)), ang1, 0.33, 0.41, 0.48, rng, dot_prob=0.62)

    c1_g1 = {
        "angle": 0.5 * (c1_s1["angle"] + c1_s2["angle"]),
        "radius": 0.255,
        "children": [c1_s1, c1_s2],
        "leaf_idx": None,
        "has_dot": True,
    }
    c1_g2 = {
        "angle": 0.5 * (c1_s3["angle"] + c1_s4["angle"]),
        "radius": 0.245,
        "children": [c1_s3, c1_s4],
        "leaf_idx": None,
        "has_dot": False,
    }
    c1_g3 = {
        "angle": 0.5 * (c1_s5["angle"] + c1_s6["angle"]),
        "radius": 0.255,
        "children": [c1_s5, c1_s6],
        "leaf_idx": None,
        "has_dot": True,
    }
    c1_right = {
        "angle": 0.5 * (c1_g2["angle"] + c1_g3["angle"]),
        "radius": 0.195,
        "children": [c1_g2, c1_g3],
        "leaf_idx": None,
        "has_dot": False,
    }
    root_c1 = {
        "angle": 0.5 * (c1_g1["angle"] + c1_right["angle"]),
        "radius": 0.145,
        "children": [c1_g1, c1_right],
        "leaf_idx": None,
        "has_dot": False,
    }

    # Combine Clade I & II into right-side backbone trunk
    right_trunk = {
        "angle": 0.5 * (root_c2["angle"] + (root_c1["angle"] - 360.0)),
        "radius": 0.088,
        "children": [root_c2, {**root_c1, "angle": root_c1["angle"] - 360.0}],
        "leaf_idx": None,
        "has_dot": False,
    }

    # Short central stub at root pointing slightly down-right (~-72°)
    return {
        "ang1": ang1, "ang2": ang2, "ang3": ang3,
        "root_c1": root_c1, "root_c2": root_c2, "root_c3": root_c3,
        "right_trunk": right_trunk,
    }


def make_figure(out_png: Path):
    theme = _resolve_theme_colors()
    rng = np.random.default_rng(20261226)
    tree = _build_full_tree(rng)

    fig = plt.figure(figsize=(7.6, 7.55), facecolor="#FFFFFF")
    ax = fig.add_axes([0.015, 0.015, 0.97, 0.97])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-1.06, 1.06)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Invisible near-white corner anchors lock the exact 1.007 aspect ratio under tight bbox
    ax.plot([-1.055, 1.055], [-1.048, 1.048], linestyle="none",
            marker=".", markersize=0.2, color="#FFFFFE", zorder=0)

    r_outer = 1.00
    r_text = 0.980

    # Clade sector wedges (inner radius differences faithfully match original)
    w_c3 = Wedge((0, 0), r_outer, 67.2, 148.4, width=r_outer - 0.055,
                 facecolor=theme["clade3_bg"], edgecolor="none", zorder=1)
    w_c2 = Wedge((0, 0), r_outer, -9.8, 66.4, width=r_outer - 0.375,
                 facecolor=theme["clade2_bg"], edgecolor="none", zorder=1)
    w_c1 = Wedge((0, 0), r_outer, 158.6, 348.8, width=r_outer - 0.375,
                 facecolor=theme["clade1_bg"], edgecolor="none", zorder=1)
    ax.add_patch(w_c3)
    ax.add_patch(w_c2)
    ax.add_patch(w_c1)

    # Collect exact terminal tip radii for guide lines & highlight wedges
    leaf_r1, leaf_r2, leaf_r3 = {}, {}, {}
    _collect_leaves(tree["root_c1"], leaf_r1)
    _collect_leaves(tree["root_c2"], leaf_r2)
    _collect_leaves(tree["root_c3"], leaf_r3)

    # Highlighted focal node indices (matching original positions 1:1)
    hi_c1 = {2: "关键1A", 24: "关键1B", 33: "关键1C"}
    hi_c2 = {1: "关键2B", 20: "关键2A"}

    # Draw highlighted wedges BEFORE tree lines/labels
    wedge_half_w1 = 1.72
    for idx, _lbl in hi_c1.items():
        ang = float(tree["ang1"][idx])
        r_start = max(0.385, leaf_r1[idx] - 0.028)
        ax.add_patch(Wedge((0, 0), r_outer, ang - wedge_half_w1, ang + wedge_half_w1,
                           width=r_outer - r_start, facecolor=theme["clade1_hi"],
                           edgecolor="none", zorder=2))

    wedge_half_w2 = 1.72
    for idx, _lbl in hi_c2.items():
        ang = float(tree["ang2"][idx])
        r_start = max(0.380, leaf_r2[idx] - 0.022)
        ax.add_patch(Wedge((0, 0), r_outer, ang - wedge_half_w2, ang + wedge_half_w2,
                           width=r_outer - r_start, facecolor=theme["clade2_hi"],
                           edgecolor="none", zorder=2))

    # Draw inner tree backbones & central root stub
    bc = theme["branch"]
    dc = theme["node_dot"]
    _draw_tree(ax, tree["root_c3"], bc, dc, lw=0.72, ms=2.1, zorder=4)
    _draw_tree(ax, tree["root_c2"], bc, dc, lw=0.72, ms=2.1, zorder=4)
    _draw_tree(ax, tree["root_c1"], bc, dc, lw=0.72, ms=2.1, zorder=4)

    # Connect Clade I and Clade II via deep right trunk
    a_c2 = tree["root_c2"]["angle"]
    a_c1_wrap = tree["root_c1"]["angle"] - 360.0
    _draw_arc(ax, 0.090, a_c1_wrap, a_c2, bc, lw=0.78, zorder=4)
    _draw_radial(ax, a_c2, 0.090, tree["root_c2"]["radius"], bc, lw=0.78, zorder=4)
    _draw_radial(ax, a_c1_wrap, 0.090, tree["root_c1"]["radius"], bc, lw=0.78, zorder=4)

    # Root arc connecting Clade III and right trunk, plus short root stem
    a_c3 = tree["root_c3"]["angle"]
    a_rt = 0.5 * (a_c1_wrap + a_c2)
    _draw_arc(ax, 0.052, a_rt, a_c3, bc, lw=0.80, zorder=4)
    _draw_radial(ax, a_c3, 0.052, tree["root_c3"]["radius"], bc, lw=0.80, zorder=4)
    _draw_radial(ax, a_rt, 0.052, 0.090, bc, lw=0.80, zorder=4)
    _draw_radial(ax, -72.0, 0.00, 0.052, bc, lw=0.82, zorder=4)

    # Draw terminal dots right on leaf tips where highlighted or random cluster leaves
    for ang_arr, leaf_r, hi_map in (
        (tree["ang1"], leaf_r1, hi_c1),
        (tree["ang2"], leaf_r2, hi_c2),
        (tree["ang3"], leaf_r3, {}),
    ):
        for idx, r_tip in leaf_r.items():
            if idx in hi_map:
                th = np.deg2rad(float(ang_arr[idx]))
                ax.plot(r_tip * np.cos(th), r_tip * np.sin(th), marker="o",
                        markersize=2.3, color=dc, markeredgewidth=0, zorder=6)

    # Build desensitized Chinese-localized leaf labels (compact for crisp radial spacing)
    prefixes_1 = ("样", "信", "模", "单", "序", "节")
    prefixes_2 = ("参", "指", "通", "状", "记", "特")
    prefixes_3 = ("区", "层", "分", "编", "基", "元")

    labels_1 = _make_desensitized_labels(len(tree["ang1"]), prefixes_1, seed=101)
    labels_2 = _make_desensitized_labels(len(tree["ang2"]), prefixes_2, seed=202)
    labels_3 = _make_desensitized_labels(len(tree["ang3"]), prefixes_3, seed=303)

    # Render dotted guide lines + outer-aligned labels
    for ang_arr, leaf_r, labels, hi_map in (
        (tree["ang1"], leaf_r1, labels_1, hi_c1),
        (tree["ang2"], leaf_r2, labels_2, hi_c2),
        (tree["ang3"], leaf_r3, labels_3, {}),
    ):
        for idx, deg in enumerate(ang_arr):
            is_hi = idx in hi_map
            text = hi_map[idx] if is_hi else labels[idx]
            r_tip = leaf_r[idx]
            r_guide_end = _estimate_label_inner_radius(text, r_text, is_bold=is_hi)
            if r_guide_end > r_tip + 0.008:
                _draw_radial(
                    ax, float(deg), r_tip, r_guide_end,
                    color=theme["hi_text"] if is_hi else theme["guide"],
                    lw=0.60 if is_hi else 0.52,
                    ls=(0, (1.4, 2.1)),
                    zorder=3 if not is_hi else 4,
                )
            _render_label(
                ax, float(deg), r_text, text,
                color=theme["hi_text"] if is_hi else theme["text"],
                fontsize=5.2 if is_hi else 4.6,
                fontweight="bold" if is_hi else "normal",
                zorder=7 if is_hi else 6,
            )

    # Clade titles
    ax.text(-0.84, 0.70, "簇群 III", fontsize=15.0, fontweight="bold",
            color=theme["text"], ha="center", va="center", zorder=8)
    ax.text(0.85, 0.67, "簇群 II", fontsize=15.0, fontweight="bold",
            color=theme["text"], ha="center", va="center", zorder=8)
    ax.text(-0.82, -0.74, "簇群 I", fontsize=15.0, fontweight="bold",
            color=theme["text"], ha="center", va="center", zorder=8)

    # Panel label 'a'
    ax.text(-1.01, 0.965, "a", fontsize=20.0, fontweight="bold",
            color="#000000", ha="left", va="center", zorder=8)

    # Scale bar: "树标尺: 1"
    ax.text(-0.91, 0.90, "树标尺: 1", fontsize=9.8, color=theme["scale"],
            ha="left", va="center", zorder=8)
    sb_x0, sb_x1, sb_y = -0.63, -0.35, 0.90
    ax.plot([sb_x0, sb_x1], [sb_y, sb_y], color=theme["scale"], lw=1.15, zorder=8)
    ax.plot([sb_x0, sb_x0], [sb_y - 0.011, sb_y + 0.011], color=theme["scale"], lw=1.15, zorder=8)
    ax.plot([sb_x1, sb_x1], [sb_y - 0.011, sb_y + 0.011], color=theme["scale"], lw=1.15, zorder=8)
    sb_xm = 0.5 * (sb_x0 + sb_x1)
    ax.plot([sb_xm, sb_xm], [sb_y, sb_y + 0.006], color=theme["scale"], lw=1.0, zorder=8)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
