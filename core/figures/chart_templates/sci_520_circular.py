# -*- coding: utf-8 -*-
"""d00520: 环形系统进化树与外圈多维属性注释图（纯代码复刻，中文脱敏版）."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or recolor cleanly under env hooks."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_pal or env_custom or env_cmap:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = list(pal) * 3
        cmap = plt.get_cmap(env_cmap) if env_cmap else None
        def _c(idx, t):
            if env_pal or env_custom:
                return pal[idx % len(pal)]
            return matplotlib.colors.to_hex(cmap(t))
        return {
            "yellow": _c(3, 0.88),
            "blue": _c(1, 0.25),
            "dark": _c(4, 0.12),
            "lgrey": _c(5, 0.62),
            "white": "#FFFFFF",
            "tan": _c(6, 0.52),
            "red": _c(0, 0.72),
            "pink_dot": _c(2, 0.80),
            "red_dot": _c(0, 0.95),
            "brown_dia": _c(7, 0.38),
            "branch": _c(4, 0.22),
            "text_red": _c(0, 0.75),
            "text_pink": _c(2, 0.68),
        }
    return {
        "yellow": "#F7E470",
        "blue": "#649CF5",
        "dark": "#4D4F52",
        "lgrey": "#C9CBCE",
        "white": "#FFFFFF",
        "tan": "#C2B59B",
        "red": "#E06057",
        "pink_dot": "#F2A7A5",
        "red_dot": "#E62E25",
        "brown_dia": "#BA8C62",
        "branch": "#59595C",
        "text_red": "#D9382E",
        "text_pink": "#E07D7B",
    }


def _build_clade_tree(rng, theta0, theta1, r_start, r_target, n_leaves, depth,
                      max_depth, segs, leaves, root_jitter=0.012, step_bias=0.52):
    """Recursively build a realistic polar-rectangular phylogenetic clade."""
    if n_leaves <= 1 or depth >= max_depth:
        th = 0.5 * (theta0 + theta1)
        r_leaf = np.clip(r_target + rng.normal(0.0, 0.018), r_start + 0.015, 0.72)
        segs.append([(r_start * np.cos(th), r_start * np.sin(th)),
                     (r_leaf * np.cos(th), r_leaf * np.sin(th))])
        leaves.append((th, r_leaf))
        return th

    # Determine 2 or occasionally 3 children
    n_ch = 2 if (n_leaves < 6 or rng.random() < 0.80) else 3
    # Split leaf counts proportionally with slight organic asymmetry
    weights = rng.dirichlet(np.full(n_ch, 1.8 if depth < 2 else 1.3))
    counts = np.maximum(1, np.floor(weights * n_leaves).astype(int))
    diff = n_leaves - counts.sum()
    while diff > 0:
        counts[rng.integers(0, n_ch)] += 1
        diff -= 1
    while diff < 0:
        idx = np.argmax(counts)
        if counts[idx] > 1:
            counts[idx] -= 1
            diff += 1
        else:
            break

    # Angular sub-intervals
    span = theta1 - theta0
    fracs = counts / float(counts.sum())
    edges = np.concatenate(([theta0], theta0 + np.cumsum(fracs) * span))

    # Branch radius progression
    rem = max(0.02, r_target - r_start)
    if depth == 0:
        r_split = r_start + rem * rng.uniform(0.18, 0.34)
    else:
        r_split = r_start + rem * np.clip(rng.normal(step_bias, 0.14), 0.12, 0.72)
    r_split = min(r_split, r_target - 0.01)

    child_thetas = []
    for k in range(n_ch):
        t0, t1 = edges[k], edges[k + 1]
        # Per-subtree radial variation creates organic stepped look
        sub_target = np.clip(
            r_target + rng.normal(0.0, 0.048 if depth <= 2 else 0.028),
            r_split + 0.025,
            0.70,
        )
        # Recursively build child; draw radial stem from r_split to child's next node
        c_th = _build_clade_tree(
            rng, t0, t1, r_split + rng.uniform(0.0, root_jitter),
            sub_target, int(counts[k]), depth + 1, max_depth,
            segs, leaves, root_jitter=root_jitter * 0.75, step_bias=step_bias,
        )
        # Connect tiny stem if jitter pushed start outward
        child_thetas.append(c_th)

    # Connect internal arc across children at r_split
    a_min, a_max = min(child_thetas), max(child_thetas)
    if a_max - a_min > 1e-4:
        n_arc = max(4, int(np.ceil(np.rad2deg(a_max - a_min) * 1.4)))
        ang = np.linspace(a_min, a_max, n_arc)
        arc_pts = np.column_stack([r_split * np.cos(ang), r_split * np.sin(ang)])
        for j in range(len(arc_pts) - 1):
            segs.append([arc_pts[j], arc_pts[j + 1]])

    # Connect parent stem at mean child angle from r_start to r_split
    p_th = 0.5 * (a_min + a_max)
    segs.append([(r_start * np.cos(p_th), r_start * np.sin(p_th)),
                 (r_split * np.cos(p_th), r_split * np.sin(p_th))])
    return p_th


def _generate_tree(seed=20260520):
    """Build a circular phylogram matching the lobe silhouette of reference d00520."""
    rng = np.random.default_rng(seed)
    segs = []
    leaves = []

    # Exact angular span: gap at [147 deg, 160 deg] => tree spans 160 -> 507 deg (347 deg)
    # Each tuple: (deg_start, deg_end, r_root, r_target, n_leaves, max_depth, step_bias)
    clades = [
        # Lower-left delicate lobe (with 重点节点 F)
        (160.5, 194.0, 0.05, 0.48, 76, 7, 0.42),
        # Lower-left sweeping lobe (with 节点 P / G)
        (194.0, 240.0, 0.06, 0.52, 126, 8, 0.40),
        # Bottom lobe (with pink dots & 1 long outlier branch)
        (240.0, 286.0, 0.05, 0.49, 114, 7, 0.43),
        # Lower-right major fan lobe (with pink dots & 节点 Y)
        (286.0, 336.0, 0.05, 0.53, 142, 8, 0.42),
        # Right compact lobe (leaves clean white breathing space)
        (336.0, 382.0, 0.04, 0.34, 92, 6, 0.48),
        # Upper-right major dual lobes (with 基线节点 B diamond & long ray)
        (382.0, 434.0, 0.05, 0.48, 136, 8, 0.44),
        # Top twin stems
        (434.0, 466.0, 0.05, 0.44, 72, 6, 0.50),
        # Upper-left tight long stem bundle (with 基线节点 A diamond)
        (466.0, 507.0, 0.05, 0.44, 98, 7, 0.54),
    ]

    backbone_angles = []
    backbone_radii = []
    for d0, d1, r0, rt, nl, md, sb in clades:
        t0, t1 = np.deg2rad(d0), np.deg2rad(d1)
        p_th = _build_clade_tree(
            rng, t0, t1, r0, rt, nl, 0, md, segs, leaves,
            root_jitter=0.008, step_bias=sb,
        )
        backbone_angles.append(p_th)
        backbone_radii.append(r0)

    # Connect clade trunks tightly to center root (no visible hollow circle)
    for ang, r0 in zip(backbone_angles, backbone_radii):
        segs.append([(0.0, 0.0), (r0 * np.cos(ang), r0 * np.sin(ang))])

    # Add signature long outlier rays seen in the reference image
    for deg, r_a, r_b in [
        (37.5, 0.24, 0.68),    # upper-right long single ray
        (256.5, 0.22, 0.72),   # bottom long single ray
        (134.0, 0.16, 0.56),   # upper-left parallel ray
        (136.2, 0.16, 0.53),
    ]:
        th = np.deg2rad(deg)
        segs.append([(r_a * np.cos(th), r_a * np.sin(th)),
                     (r_b * np.cos(th), r_b * np.sin(th))])

    # Sort leaves by angle (counter-clockwise 160 -> 507 deg)
    leaves_sorted = sorted(leaves, key=lambda x: x[0])
    return np.array(segs, dtype=float), leaves_sorted


def _sector_quads(angles_rad, r_in, r_out, pad_rad=0.0):
    """Create list of 4-vertex annular sector polygons for fast PolyCollection."""
    quads = []
    n = len(angles_rad) - 1
    for i in range(n):
        a0 = angles_rad[i] + pad_rad
        a1 = angles_rad[i + 1] - pad_rad
        if a1 <= a0:
            a0, a1 = angles_rad[i], angles_rad[i + 1]
        quads.append([
            (r_in * np.cos(a0), r_in * np.sin(a0)),
            (r_out * np.cos(a0), r_out * np.sin(a0)),
            (r_out * np.cos(a1), r_out * np.sin(a1)),
            (r_in * np.cos(a1), r_in * np.sin(a1)),
        ])
    return quads


def _sample_ring_states(n_bins, seed=99):
    """Generate angular state arrays matching the exact sector distributions of reference d00520."""
    rng = np.random.default_rng(seed)
    degs = np.linspace(160.2, 506.8, n_bins)  # mod 360 maps 360..506.8 -> 0..146.8

    inner = np.empty(n_bins, dtype=object)    # 'tan' | 'red'
    outer1 = np.empty(n_bins, dtype=object)   # 'dark' | 'lgrey' | 'white'
    outer2 = np.empty(n_bins, dtype=object)   # 'yellow' | 'lgrey' | 'white'
    outer3 = np.empty(n_bins, dtype=object)   # 'blue' | 'lgrey' | 'white'

    for i, d in enumerate(degs):
        dm = d % 360.0
        # --- Inner ring (核心位点状态) ---
        if 160.0 <= d <= 308.0:
            inner[i] = "red"
        elif 308.0 < d <= 325.0:
            inner[i] = "tan" if rng.random() < 0.72 else "red"
        elif 325.0 < d <= 426.0:
            # Mostly tan with a few crisp narrow red stripes
            in_stripe = (
                (334.0 < d < 335.6) or (351.0 < d < 352.6) or
                (371.0 < d < 372.4) or (392.0 < d < 393.5) or
                (412.0 < d < 414.2) or (419.5 < d < 424.5)
            )
            inner[i] = "red" if in_stripe else "tan"
        elif 426.0 < d <= 442.0:
            inner[i] = "red"
        elif 442.0 < d <= 452.0:
            inner[i] = "tan"
        elif 452.0 < d <= 458.5:
            inner[i] = "red"
        elif 458.5 < d <= 488.0:
            inner[i] = "red" if (468.0 < d < 485.0 and rng.random() < 0.94) else "tan"
        else:
            # 488..507 (upper-left near gap): mostly tan with small red ticks
            inner[i] = "red" if (rng.random() < 0.14) else "tan"

        # --- Outer ring 1: dark / lgrey / white (规则库关联) ---
        if 160.0 <= d <= 262.0:
            r = rng.random()
            outer1[i] = "lgrey" if r < 0.80 else ("white" if r < 0.96 else "dark")
        elif 262.0 < d <= 278.0:
            r = rng.random()
            outer1[i] = "dark" if r < 0.56 else ("lgrey" if r < 0.86 else "white")
        elif 278.0 < d <= 303.0:
            r = rng.random()
            outer1[i] = "lgrey" if r < 0.82 else ("white" if r < 0.94 else "dark")
        elif 303.0 < d <= 326.0:
            r = rng.random()
            outer1[i] = "dark" if r < 0.42 else ("lgrey" if r < 0.78 else "white")
        else:
            # Right, top, upper-left: dense dark grey radial barcode
            r = rng.random()
            if r < 0.60:
                outer1[i] = "dark"
            elif r < 0.82:
                outer1[i] = "lgrey"
            else:
                outer1[i] = "white"

        # --- Outer ring 2: yellow / lgrey / white (协同模块关联) ---
        if 160.0 <= d <= 260.0:
            r = rng.random()
            outer2[i] = "yellow" if r < 0.58 else ("white" if r < 0.86 else "lgrey")
        elif 260.0 < d <= 276.0:
            r = rng.random()
            outer2[i] = "lgrey" if r < 0.58 else ("white" if r < 0.88 else "yellow")
        elif 276.0 < d <= 303.0:
            r = rng.random()
            outer2[i] = "yellow" if r < 0.68 else ("white" if r < 0.88 else "lgrey")
        else:
            # Sparse yellow ticks on upper side
            if ((62.0 < dm < 63.3) or (91.0 < dm < 92.2) or (112.0 < dm < 113.1) or
                    (312.0 < dm < 313.2) or (rng.random() < 0.012)):
                outer2[i] = "yellow"
            else:
                outer2[i] = "lgrey" if rng.random() < 0.66 else "white"

        # --- Outer ring 3: blue / lgrey / white (状态因子关联) ---
        if 160.0 <= d <= 258.0:
            r = rng.random()
            outer3[i] = "blue" if r < 0.72 else "white"
        elif 258.0 < d <= 274.0:
            r = rng.random()
            outer3[i] = "blue" if r < 0.62 else ("white" if r < 0.85 else "lgrey")
        elif 274.0 < d <= 298.0:
            r = rng.random()
            outer3[i] = "blue" if r < 0.68 else "white"
        else:
            if ((58.5 < dm < 60.0) or (102.0 < dm < 103.3) or (rng.random() < 0.004)):
                outer3[i] = "blue"
            else:
                outer3[i] = "lgrey" if rng.random() < 0.52 else "white"

    return inner, outer1, outer2, outer3


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    ar = 1169.0 / 861.0  # 1.35772

    fig = plt.figure(figsize=(11.69, 8.61), dpi=100, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, ar)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Tree center and outer ring scale matching reference bbox
    cx, cy = 0.526, 0.502
    R_out = 0.436

    # Subtle outer white anchor (guarantees exact bounding aspect ratio)
    ax.add_patch(Rectangle((0.0, 0.0), ar, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # 1. Generate and draw circular phylogenetic tree (shifted to (cx, cy))
    segs_raw, _leaves = _generate_tree(seed=20260520)
    # Slightly scale tree radius inside inner ring (r <= 0.802 * R_out)
    t_scale = R_out * 0.99
    segs = segs_raw * t_scale
    segs[:, :, 0] += cx
    segs[:, :, 1] += cy
    lc = LineCollection(segs, colors=colors["branch"], linewidths=0.72,
                        capstyle="round", joinstyle="round", zorder=2)
    ax.add_collection(lc)

    # 2. Concentric annotation rings (820 thin radial wedges)
    n_bins = 820
    angles_rad = np.deg2rad(np.linspace(160.2, 506.8, n_bins + 1))
    inner_s, out1_s, out2_s, out3_s = _sample_ring_states(n_bins, seed=99)

    ring_specs = [
        (0.808 * R_out, 0.854 * R_out, inner_s, 0.0),
        (0.858 * R_out, 0.903 * R_out, out1_s, 0.00025),
        (0.906 * R_out, 0.951 * R_out, out2_s, 0.00025),
        (0.954 * R_out, 1.000 * R_out, out3_s, 0.00025),
    ]

    for r_in, r_out, states, pad in ring_specs:
        quads = _sector_quads(angles_rad, r_in, r_out, pad_rad=pad)
        q_arr = np.asarray(quads, dtype=float)
        q_arr[:, :, 0] += cx
        q_arr[:, :, 1] += cy
        fcs = [colors[s] for s in states]
        pc = PolyCollection(q_arr, facecolors=fcs, edgecolors="none", antialiased=True, zorder=3)
        ax.add_collection(pc)

    # 3. Highlighted node markers (diamonds + pink/red circles) matching exact reference layout
    # Two tan/brown diamonds (baseline reference nodes)
    diamonds = [
        (137.5, 0.438, "基线节点 A", (-0.058, 0.068), "center"),
        (54.0, 0.365, "基线节点 B", (0.048, 0.122), "center"),
    ]
    for deg, rf, label, (dx, dy), ha in diamonds:
        th = np.deg2rad(deg)
        mx = cx + rf * R_out * np.cos(th)
        my = cy + rf * R_out * np.sin(th)
        ax.scatter([mx], [my], s=118, marker="D", facecolor=colors["brown_dia"],
                   edgecolor="#181818", linewidth=1.45, zorder=6)
        ax.text(mx + dx, my + dy, label, fontsize=12.5, fontweight="normal",
                color="#1E1E1E", ha=ha, va="bottom", zorder=7,
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.4, alpha=0.92))

    # Key pink circle markers (exact distribution around lower-left, bottom, lower-right)
    pink_nodes = [
        (165.0, 0.545),
        (168.5, 0.575),
        (172.0, 0.520),
        (182.0, 0.520),
        (196.5, 0.530),
        (202.0, 0.495),
        (207.5, 0.468),
        (218.5, 0.515),
        (237.0, 0.505),
        (250.5, 0.472),
        (259.0, 0.548),
        (277.0, 0.482),
        (289.0, 0.488),
        (294.0, 0.415),
        (303.5, 0.415),
    ]
    pxs = [cx + rf * R_out * np.cos(np.deg2rad(deg)) for deg, rf in pink_nodes]
    pys = [cy + rf * R_out * np.sin(np.deg2rad(deg)) for deg, rf in pink_nodes]
    ax.scatter(pxs, pys, s=78, marker="o", facecolor=colors["pink_dot"],
               edgecolor="#141414", linewidth=1.45, zorder=6)

    # Single bright red circle marker (节点 F)
    f_th = np.deg2rad(177.5)
    fx = cx + 0.495 * R_out * np.cos(f_th)
    fy = cy + 0.495 * R_out * np.sin(f_th)
    ax.scatter([fx], [fy], s=84, marker="o", facecolor=colors["red_dot"],
               edgecolor="#141414", linewidth=1.55, zorder=7)

    # Leader lines and concise Chinese callout labels (all cleanly inside white interior)
    callouts = [
        (fx, fy, fx - 0.036, fy + 0.008, "节点 F", colors["text_red"], "right", "center"),
        (pxs[5], pys[5], pxs[5] - 0.022, pys[5] - 0.034, "节点 P", colors["text_pink"], "right", "top"),
        (pxs[7], pys[7], pxs[7] - 0.022, pys[7] - 0.036, "节点 G", colors["text_pink"], "right", "top"),
        (pxs[12], pys[12], pxs[12] + 0.028, pys[12] - 0.048, "节点 Y", colors["text_pink"], "left", "top"),
    ]
    for x0, y0, x1, y1, txt, col, ha, va in callouts:
        ax.plot([x0, x1], [y0, y1], color=col, linewidth=1.35, zorder=5)
        ax.text(x1 + (-0.005 if ha == "right" else 0.005), y1, txt,
                fontsize=11.5, fontweight="normal", color=col, ha=ha, va=va, zorder=7)

    # 4. Panel tag "b" (clean Nature bold lowercase at top-left, matching reference)
    ax.text(0.056, 0.916, "b", fontsize=22, fontweight="bold", color="#1A1A1A",
            ha="left", va="center", zorder=8)

    # 5. Right-side legend (right-aligned text + crisp bordered square swatches)
    lx_box = 1.272
    box_s = 0.026
    lx_txt = lx_box - 0.016

    # Group 1: 外圈属性
    ax.text(lx_box + box_s, 0.818, "外圈属性", fontsize=14.5, fontweight="normal",
            color="#1A1A1A", ha="right", va="center")
    outer_items = [
        (0.764, "协同模块关联", colors["yellow"], "#1A1A1A"),
        (0.712, "状态因子关联", colors["blue"], "#1A1A1A"),
        (0.660, "规则库关联", colors["dark"], "#1A1A1A"),
        (0.608, "无上述关联", colors["lgrey"], "#1A1A1A"),
        (0.556, "记录信息缺失", colors["white"], "#1A1A1A"),
    ]
    for y_pos, label, fc, ec in outer_items:
        ax.add_patch(Rectangle((lx_box, y_pos - box_s / 2), box_s, box_s,
                               facecolor=fc, edgecolor=ec, linewidth=1.25, zorder=6))
        ax.text(lx_txt, y_pos, label, fontsize=13.0, color="#1F1F1F",
                ha="right", va="center")

    # Group 2: 内圈状态
    ax.text(lx_box + box_s, 0.422, "内圈状态", fontsize=14.5, fontweight="normal",
            color="#1A1A1A", ha="right", va="center")
    inner_items = [
        (0.368, "核心位点完整", colors["tan"], "#1A1A1A"),
        (0.314, "核心位点受损", colors["red"], "#1A1A1A"),
    ]
    for y_pos, label, fc, ec in inner_items:
        ax.add_patch(Rectangle((lx_box, y_pos - box_s / 2), box_s, box_s,
                               facecolor=fc, edgecolor=ec, linewidth=1.25, zorder=6))
        ax.text(lx_txt, y_pos, label, fontsize=13.0, color="#1F1F1F",
                ha="right", va="center")

    # Scale bar below legend: |———| labeled 比例尺: 1
    sb_y = 0.228
    sb_x1 = lx_box + box_s
    sb_len = 0.068
    sb_x0 = sb_x1 - sb_len
    ax.plot([sb_x0, sb_x1], [sb_y, sb_y], color="#303030", linewidth=1.4)
    ax.plot([sb_x0, sb_x0], [sb_y - 0.008, sb_y + 0.008], color="#303030", linewidth=1.4)
    ax.plot([sb_x1, sb_x1], [sb_y - 0.008, sb_y + 0.008], color="#303030", linewidth=1.4)
    ax.text(sb_x0 - 0.014, sb_y, "比例尺: 1", fontsize=13.0, color="#1F1F1F",
            ha="right", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
