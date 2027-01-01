# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Arc, Polygon, Rectangle, Wedge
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
    """Return 10 clade colors (legend order: top->bottom) and 4 class colors."""
    # Exact reference palette (Asgard, Thor, Hermod, Sifar, Wukong, Heimdall, Odin, Jord, Baldr, Loki)
    default_clades = [
        "#704720",  # 基准主簇 (357-359)
        "#701C45",  # 谱系簇 A (297.5-357)
        "#C57C14",  # 谱系簇 B (283.5-297.5)
        "#8977B6",  # 谱系簇 C (279-283.5)
        "#18517B",  # 谱系簇 D (276.5-279)
        "#BB1070",  # 谱系簇 E (210-276.5)
        "#8AC324",  # 谱系簇 F (205.5-210)
        "#70A1CE",  # 谱系簇 G (201-205.5)
        "#437D89",  # 谱系簇 H (198-201)
        "#9CBFDE",  # 谱系簇 I (90-198)
    ]
    default_classes = [
        "#3A87C4",  # 一级分组
        "#5E3894",  # 二级分组
        "#C81475",  # 三级分组
        "#C97E14",  # 四级分组
    ]
    default_star = "#E13530"

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        clade_colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 10)]
        class_colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.18, 0.85, 4)]
        star_color = matplotlib.colors.to_hex(cmap(0.95))
        return clade_colors, class_colors, star_color

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if not pal:
            pal = default_clades
        clade_colors = [pal[i % len(pal)] for i in range(10)]
        class_colors = [pal[(i * 2 + 1) % len(pal)] for i in range(4)]
        star_color = pal[0]
        return clade_colors, class_colors, star_color

    return default_clades, default_classes, default_star


def _build_gradient_wedges_rgba(wedges_spec, clade_colors, size=1200, extent=1.0, r_outer=0.950):
    """Render silky-smooth radial+angular gradient wedges matching the Nature reference."""
    xs = np.linspace(-extent, extent, size)
    ys = np.linspace(-extent, extent, size)
    xx, yy = np.meshgrid(xs, ys)
    rr = np.sqrt(xx * xx + yy * yy)
    ang = (np.rad2deg(np.arctan2(yy, xx)) + 360.0) % 360.0

    img = np.ones((size, size, 4), dtype=np.float32)
    img[:, :, 3] = 0.0  # transparent outside wedges

    for a0, a1, cidx, r_in, peak_pos, edge_soft, strength in wedges_spec:
        mask = (ang >= a0) & (ang < a1) & (rr >= r_in) & (rr <= r_outer)
        if not np.any(mask):
            continue
        rgb = np.array(to_rgb(clade_colors[cidx]), dtype=np.float32)
        t_r = np.clip((rr[mask] - r_in) / max(r_outer - r_in, 1e-6), 0.0, 1.0)
        # Smooth radial fade from center white to vivid outer edge
        rad_fade = np.power(t_r, 1.15) * strength

        span = max(a1 - a0, 1e-6)
        if edge_soft > 0.0 and span > 15.0:
            t_a = (ang[mask] - a0) / span
            # Soft brightness modulation like the original figure (slightly deeper off-edge)
            ang_mod = 1.0 - edge_soft * np.power(np.abs(t_a - peak_pos) / max(peak_pos, 1.0 - peak_pos), 1.6)
            alpha = np.clip(rad_fade * ang_mod, 0.0, 1.0)
        else:
            alpha = np.clip(rad_fade, 0.0, 1.0)

        # Premix over white for crisp publication look
        blended = 1.0 - (1.0 - rgb[None, :]) * alpha[:, None]
        img[mask, :3] = blended
        img[mask, 3] = 1.0

    return img


def _generate_subtree(rng, a0, a1, r_base, n_leaves, depth_bias=0.0, r_min_tip=0.30, r_max_tip=0.64,
                      n_major=3, boost_prob=0.14):
    """Build a realistic non-ultrametric phylogenetic tree inside angular span [a0, a1]."""
    angles = np.linspace(a0, a1, n_leaves)
    # Add slight organic clustering jitter while keeping strict monotonic order
    if n_leaves > 4:
        step = (a1 - a0) / (n_leaves - 1)
        jitter = rng.uniform(-0.28 * step, 0.28 * step, size=n_leaves)
        jitter[0] = 0.0
        jitter[-1] = 0.0
        angles = np.sort(np.clip(angles + jitter, a0, a1))

    # Build hierarchical binary tree by recursive splitting with clustered major clades
    edges_radial = []  # (angle, r0, r1)
    edges_arc = []     # (r, a_start, a_end)
    boot_nodes = []    # (angle, r)
    leaves = []        # (angle, r_tip)

    def _split(idx0, idx1, r_curr, level):
        count = idx1 - idx0 + 1
        if count == 1:
            ang = float(angles[idx0])
            # Realistic variable terminal branch length
            tip_len = rng.uniform(0.03, 0.14) + depth_bias * rng.uniform(0.0, 0.05)
            r_tip = float(np.clip(r_curr + tip_len, r_min_tip, r_max_tip))
            edges_radial.append((ang, r_curr, r_tip))
            leaves.append((ang, r_tip))
            return ang

        # Choose split point slightly unbalanced for authentic ML phylogeny
        if count <= 3:
            mid = idx0 + count // 2 - 1
        else:
            frac = rng.uniform(0.28, 0.72)
            mid = idx0 + int(np.clip(round((count - 1) * frac), 0, count - 2))

        # Branch progression to next internal node
        span_frac = count / max(n_leaves, 1)
        if level == 0:
            dr = rng.uniform(0.025, 0.065)
        elif level <= 2:
            dr = rng.uniform(0.025, 0.085) * (0.75 + 0.35 * (1.0 - span_frac))
        else:
            dr = rng.uniform(0.015, 0.055)

        r_next_l = min(r_curr + dr * rng.uniform(0.65, 1.30), r_max_tip - 0.035)
        r_next_r = min(r_curr + dr * rng.uniform(0.65, 1.30), r_max_tip - 0.035)
        if r_next_l <= r_curr:
            r_next_l = r_curr + 0.012
        if r_next_r <= r_curr:
            r_next_r = r_curr + 0.012

        al = _split(idx0, mid, r_next_l, level + 1)
        ar = _split(mid + 1, idx1, r_next_r, level + 1)

        # Draw parent stems from r_curr to children
        edges_radial.append((al, r_curr, r_next_l))
        edges_radial.append((ar, r_curr, r_next_r))
        edges_arc.append((r_curr, min(al, ar), max(al, ar)))

        parent_a = 0.5 * (al + ar)
        if level <= 5 and rng.random() < boost_prob:
            boot_nodes.append((parent_a, r_curr))
        return parent_a

    # Split top-level into n_major subclades for crisp botanical silhouette
    if n_leaves >= n_major * 3 and n_major >= 2:
        cuts = [0]
        raw_cuts = np.sort(rng.choice(np.arange(2, n_leaves - 2), size=n_major - 1, replace=False))
        cuts.extend(int(c) for c in raw_cuts)
        cuts.append(n_leaves)
        sub_anchors = []
        for k in range(n_major):
            i0, i1 = cuts[k], cuts[k + 1] - 1
            r_sub = r_base + rng.uniform(0.04, 0.14)
            pa = _split(i0, i1, r_sub, 1)
            edges_radial.append((pa, r_base, r_sub))
            sub_anchors.append(pa)
            if rng.random() < 0.58:
                boot_nodes.append((pa, r_sub))
        edges_arc.append((r_base, min(sub_anchors), max(sub_anchors)))
        root_a = 0.5 * (min(sub_anchors) + max(sub_anchors))
    else:
        root_a = _split(0, n_leaves - 1, r_base, 0)

    return root_a, edges_radial, edges_arc, boot_nodes, leaves


def _draw_arc_line(ax, r, a0, a1, color="#141414", lw=0.62, alpha=1.0, zorder=5):
    if a1 - a0 < 1e-4:
        return
    n_pts = max(8, int((a1 - a0) * 1.4))
    th = np.deg2rad(np.linspace(a0, a1, n_pts))
    ax.plot(r * np.cos(th), r * np.sin(th), color=color, lw=lw, alpha=alpha, solid_capstyle="round", zorder=zorder)


def _draw_star(ax, cx, cy, r_out, r_in, color, zorder=20):
    angles = np.deg2rad(np.arange(90, 450, 36))
    radii = np.array([r_out if i % 2 == 0 else r_in for i in range(10)])
    pts = np.column_stack([cx + radii * np.cos(angles), cy + radii * np.sin(angles)])
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor=color, lw=0.4, zorder=zorder))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250674)
    clade_colors, class_colors, star_color = _resolve_colors()

    # Exact canvas matching reference AR = 2167 / 2128 = 1.0183
    fig = plt.figure(figsize=(9.165, 9.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(-1.028, 1.045)
    ax.set_ylim(-1.018, 1.018)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible white corner anchors so bbox_inches="tight" locks exact aspect ratio
    ax.plot([-1.026, 1.042], [-1.016, 1.016], color="#FFFFFF", marker=".", markersize=0.5, lw=0, alpha=0.02)

    r_ring_in = 0.946
    r_ring_out = 0.976
    r_label_outer = 0.934

    # ------------------------------------------------------------------
    # 1. Background radial-gradient clade wedges (exact angles from ref)
    # ------------------------------------------------------------------
    # Tuple: (a0, a1, color_idx, r_in, peak_pos, edge_soft, strength)
    wedges_spec = [
        (90.0,  198.0, 9, 0.17, 0.48, 0.25, 0.90),  # 谱系簇 I (light blue)
        (198.0, 201.0, 8, 0.13, 0.50, 0.00, 0.94),  # 谱系簇 H (teal)
        (201.0, 205.5, 7, 0.13, 0.50, 0.00, 0.92),  # 谱系簇 G (sky)
        (205.5, 210.0, 6, 0.13, 0.50, 0.00, 0.95),  # 谱系簇 F (lime)
        (210.0, 276.5, 5, 0.12, 0.36, 0.18, 0.94),  # 谱系簇 E (magenta)
        (276.5, 279.0, 4, 0.13, 0.50, 0.00, 0.94),  # 谱系簇 D (deep steel blue)
        (279.0, 283.5, 3, 0.13, 0.50, 0.00, 0.92),  # 谱系簇 C (lavender)
        (283.5, 297.5, 2, 0.12, 0.50, 0.06, 0.92),  # 谱系簇 B (amber)
        (297.5, 357.2, 1, 0.11, 0.62, 0.18, 0.96),  # 谱系簇 A (burgundy)
        (357.2, 359.3, 0, 0.08, 0.50, 0.00, 0.95),  # 基准主簇 / 外群 (brown)
    ]

    bg_rgba = _build_gradient_wedges_rgba(wedges_spec, clade_colors, size=1100, extent=1.0, r_outer=r_ring_in)
    ax.imshow(bg_rgba, extent=[-1.0, 1.0, -1.0, 1.0], origin="lower", interpolation="bilinear", zorder=1)

    # Crisp thin outer quadrant boundary lines (at 90° and 359.3°)
    ax.plot([0.0, 0.0], [0.16, r_ring_in], color="#94A8BE", lw=0.65, zorder=2)
    a_end = np.deg2rad(359.3)
    ax.plot([0.08 * np.cos(a_end), r_ring_in * np.cos(a_end)],
            [0.08 * np.sin(a_end), r_ring_in * np.sin(a_end)], color="#5D4632", lw=0.6, zorder=2)

    # Subtle colored internal clade arcs (matching Nature reference center details)
    _draw_arc_line(ax, 0.125, 212.0, 275.0, color=clade_colors[5], lw=0.55, zorder=3)
    _draw_arc_line(ax, 0.145, 284.0, 297.0, color=clade_colors[2], lw=0.55, zorder=3)
    _draw_arc_line(ax, 0.170, 96.0, 195.0, color="#6A89AA", lw=0.45, alpha=0.55, zorder=3)

    # ------------------------------------------------------------------
    # 2. Generate realistic circular phylogenetic tree per clade
    # ------------------------------------------------------------------
    # (a0, a1, r_base, n_leaves, depth_bias, r_min, r_max, n_major, boost_prob, label_specs)
    clade_defs = [
        # 谱系簇 I (90 - 198): lush sweeping blue clade with white inner crescent
        (91.0, 197.0, 0.34, 148, 0.12, 0.42, 0.65, 6, 0.12),
        # 谱系簇 H (198.2 - 200.8)
        (198.3, 200.7, 0.25, 11, 0.05, 0.36, 0.49, 2, 0.18),
        # 谱系簇 G (201.3 - 205.2)
        (201.4, 205.1, 0.24, 14, 0.04, 0.35, 0.49, 2, 0.18),
        # 谱系簇 F (205.8 - 209.6)
        (205.9, 209.5, 0.22, 13, 0.02, 0.32, 0.43, 2, 0.20),
        # 谱系簇 E (210.4 - 276.0): sweeping magenta clade
        (210.5, 275.9, 0.20, 88, 0.08, 0.32, 0.62, 5, 0.17),
        # 谱系簇 D (276.8 - 278.8)
        (276.9, 278.7, 0.22, 8, 0.00, 0.30, 0.40, 1, 0.22),
        # 谱系簇 C (279.3 - 283.2)
        (279.4, 283.1, 0.24, 12, 0.02, 0.33, 0.48, 2, 0.18),
        # 谱系簇 B (283.8 - 297.2)
        (283.9, 297.1, 0.22, 29, 0.05, 0.32, 0.54, 3, 0.16),
        # 谱系簇 A (297.8 - 356.5): rich burgundy clade
        (297.9, 356.4, 0.23, 76, 0.08, 0.32, 0.60, 5, 0.16),
        # 基准主簇 / 外群 (357.4 - 359.1)
        (357.4, 359.1, 0.08, 8, -0.04, 0.16, 0.37, 1, 0.10),
    ]

    all_leaves = []  # (clade_idx, angle, r_tip)
    root_anchors = []
    boot_all = []

    for ci, (a0, a1, r_base, n_leaves, db, rmin, rmax, nmaj, bprob) in enumerate(clade_defs):
        ra, er, ea, bn, lvs = _generate_subtree(rng, a0, a1, r_base, n_leaves, db, rmin, rmax, nmaj, bprob)
        root_anchors.append((ci, ra, r_base))

        # Draw internal branches
        for ang, r0, r1 in er:
            rad = np.deg2rad(ang)
            ax.plot([r0 * np.cos(rad), r1 * np.cos(rad)],
                    [r0 * np.sin(rad), r1 * np.sin(rad)],
                    color="#151515", lw=0.48, solid_capstyle="round", zorder=5)
        for r, aa0, aa1 in ea:
            _draw_arc_line(ax, r, aa0, aa1, color="#151515", lw=0.48, zorder=5)
        boot_all.extend(bn)
        for ang, rtip in lvs:
            all_leaves.append((ci, ang, rtip))

    # Connect main clade roots along an organic backbone near the center
    # Backbone nodes (inward hierarchy resembling reference)
    # Outgroup (ci=9) joins main root near r=0.055
    ingroup_specs = [(ci, ra, rb) for (ci, ra, rb) in root_anchors if ci < 9]
    backbone_r = [0.165, 0.135, 0.125, 0.115, 0.095, 0.115, 0.120, 0.110, 0.115]
    prev_r = 0.055
    # Group 1: Thor+Hermod+Sifar+Wukong (ci 8, 7, 6, 5)
    g1_a = [ra for ci, ra, _ in root_anchors if ci in (5, 6, 7, 8)]
    g1_r = 0.105
    _draw_arc_line(ax, g1_r, min(g1_a), max(g1_a), color="#151515", lw=0.72, zorder=6)
    for ci, ra, rb in root_anchors:
        if ci in (5, 6, 7, 8):
            rad = np.deg2rad(ra)
            ax.plot([g1_r * np.cos(rad), rb * np.cos(rad)],
                    [g1_r * np.sin(rad), rb * np.sin(rad)], color="#151515", lw=0.68, zorder=6)

    # Group 2: Heimdall (ci 4)
    _, a_h, r_h = root_anchors[4]
    # Group 3: Odin+Jord+Baldr+Loki (ci 3, 2, 1, 0)
    g3_a = [ra for ci, ra, _ in root_anchors if ci in (0, 1, 2, 3)]
    g3_r = 0.135
    _draw_arc_line(ax, g3_r, min(g3_a), max(g3_a), color="#151515", lw=0.72, zorder=6)
    for ci, ra, rb in root_anchors:
        if ci in (0, 1, 2, 3):
            rad = np.deg2rad(ra)
            ax.plot([g3_r * np.cos(rad), rb * np.cos(rad)],
                    [g3_r * np.sin(rad), rb * np.sin(rad)], color="#151515", lw=0.68, zorder=6)

    # Connect Group 2 & Group 3 at r=0.095
    a_g3 = 0.5 * (min(g3_a) + max(g3_a))
    _draw_arc_line(ax, 0.095, min(a_g3, a_h), max(a_g3, a_h), color="#151515", lw=0.75, zorder=6)
    for ang, r_end in [(a_g3, g3_r), (a_h, r_h)]:
        rad = np.deg2rad(ang)
        ax.plot([0.095 * np.cos(rad), r_end * np.cos(rad)],
                [0.095 * np.sin(rad), r_end * np.sin(rad)], color="#151515", lw=0.72, zorder=6)

    # Connect (G2+G3) and G1 at r=0.068
    a_g23 = 0.5 * (a_g3 + a_h)
    a_g1 = 0.5 * (min(g1_a) + max(g1_a))
    _draw_arc_line(ax, 0.068, min(a_g23, a_g1), max(a_g23, a_g1), color="#151515", lw=0.78, zorder=6)
    for ang, r_end in [(a_g23, 0.095), (a_g1, g1_r)]:
        rad = np.deg2rad(ang)
        ax.plot([0.068 * np.cos(rad), r_end * np.cos(rad)],
                [0.068 * np.sin(rad), r_end * np.sin(rad)], color="#151515", lw=0.74, zorder=6)

    # Connect Outgroup (ci 9) at r=0.045
    _, a_out, r_out_base = root_anchors[9]
    a_ing = 0.5 * (a_g23 + a_g1)
    _draw_arc_line(ax, 0.045, min(a_ing, a_out), max(a_ing, a_out), color="#151515", lw=0.80, zorder=6)
    for ang, r_end in [(a_ing, 0.068), (a_out, r_out_base)]:
        rad = np.deg2rad(ang)
        ax.plot([0.045 * np.cos(rad), r_end * np.cos(rad)],
                [0.045 * np.sin(rad), r_end * np.sin(rad)], color="#151515", lw=0.78, zorder=6)

    # Bootstrap black dots on key internal nodes
    boot_all.extend([(a_g3, g3_r), (a_g1, g1_r), (a_g23, 0.095), (a_ing, 0.068)])
    bx = [r * np.cos(np.deg2rad(a)) for a, r in boot_all]
    by = [r * np.sin(np.deg2rad(a)) for a, r in boot_all]
    ax.scatter(bx, by, s=6.5, color="#0C0C0C", edgecolors="none", zorder=12)

    # ------------------------------------------------------------------
    # 3. Curated labeled tips with dashed extension lines (desensitized)
    # ------------------------------------------------------------------
    # Crisp neutral node IDs aligned flush inside outer ring; slight organic radial stagger
    # on dense 45-degree arcs guarantees zero axis-aligned bbox overlap while keeping density.
    label_defs = [
        # Loki / 谱系簇 I (90 - 198)
        (91.0,  "H3B.177", False), (93.0,  "S1S.179", False), (95.1,  "S1M.434", False),
        (97.2,  "S2S.393", False), (99.4,  "S2S.252", False), (101.6, "H2M.194", False),
        (104.0, "S2S.179", False), (106.4, "H3M.118", False),
        (110.2, "H3B.172", False), (112.8, "Q1B.7",   False), (115.6, "S1M.92",  False),
        (118.8, "S1B.234", False), (122.2, "S2M.350", False), (125.7, "S3M.289", False),
        (129.3, "S1B.338", False), (133.1, "S1S.191", False), (137.0, "S2S.368", False),
        (140.9, "S2S.349", False), (144.8, "T2M.35",  False), (148.8, "S1M.375", False),
        (152.9, "S1M.447", False),
        (157.0, "N1B.467", False), (160.2, "S1S.12",  False),
        (163.2, "S2S.391", False), (165.8, "H3B.4",   False), (168.4, "S1B.205", False),
        (170.8, "S1M.51",  False), (173.1, "T3M.153", False), (175.3, "S2S.411", False),
        (177.4, "Q1B.325", False),
        # Highlighted reference nodes (red + star!)
        (181.2, "REF_008000775", True),
        (183.4, "REF_025839675", True),
        # Lower Loki
        (188.6, "S1B.272", False), (191.0, "S2S.48",  False), (193.4, "S1B.286", False),
        (196.2, "S2M.331", False),
        # Odin / 谱系簇 F
        (206.0, "H2M.176", False), (208.0, "H2M.186", False), (210.0, "S1B.307", False),
        # Heimdall / 谱系簇 E
        (216.2, "Q1B.68",  False),
        (249.0, "N2S.375", False), (251.4, "S3S.51",  False), (253.8, "H2S.126", False),
        (256.2, "S1B.294", False), (258.8, "S2M.341", False),
        (263.1, "S1B.236", False), (265.2, "S1B.157", False), (267.3, "T2S.58",  False),
        (269.4, "Q1M.408", False), (271.5, "H3B.183", False), (273.6, "S1B.293", False),
        (275.7, "Q1B.228", False),
        # Wukong + Sifar
        (277.8, "S3M.326", False), (279.9, "S1M.310", False), (282.0, "S1M.13",  False),
        # Hermod / 谱系簇 B
        (284.2, "S1B.399", False), (286.4, "S1B.168", False),
        (288.8, "S3M.366", False), (291.3, "S3M.347", False), (293.9, "H2M.135", False),
        (296.5, "S2M.163", False),
        # Thor / 谱系簇 A
        (299.2, "S2M.271", False), (302.1, "T2M.154", False), (305.2, "H3S.115", False),
        (308.5, "H2M.193", False), (311.9, "H2S.122", False),
        (315.5, "N1B.239", False), (319.1, "N1B.521", False), (322.8, "Q1B.38",  False),
        (326.5, "S3S.281", False), (330.2, "N2S.65",  False), (333.8, "T2M.38",  False),
        (337.3, "T2M.152", False), (340.9, "T1M.7",   False),
        (344.2, "N1B.220", False), (347.2, "N1B.495", False),
        (350.0, "N2S.410", False), (352.8, "T1S.150", False), (355.6, "N1B.475", False),
    ]
    label_defs.sort(key=lambda x: x[0])

    # Pre-index leaves by angle for snapping dashed lines cleanly to real tree tips
    leaf_angles = np.array([a for _, a, _ in all_leaves])
    leaf_radii = np.array([r for _, _, r in all_leaves])

    placed_texts = []
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    def _bbox_overlaps(bb, others, pad=0.5):
        for ob in others:
            if (bb.x0 - pad < ob.x1 and bb.x1 + pad > ob.x0 and
                bb.y0 - pad < ob.y1 and bb.y1 + pad > ob.y0):
                return True
        return False

    for ang, text, is_red in label_defs:
        idx = int(np.argmin(np.abs(leaf_angles - ang)))
        r_tip = float(leaf_radii[idx]) if abs(leaf_angles[idx] - ang) < 2.5 else 0.48
        rad = np.deg2rad(ang)

        if 90.0 <= ang < 270.0:
            rot = ang - 180.0
            ha = "left"
        else:
            rot = ang
            ha = "right"

        # Prefer outer ring halo; if diagonal AABB collides, nudge inward cleanly
        r_try_list = [r_label_outer] if is_red else [r_label_outer, r_label_outer - 0.088, r_label_outer - 0.165, r_label_outer - 0.24]
        chosen_r = None
        chosen_txt = None
        for r_cand in r_try_list:
            if r_cand < r_tip + 0.09:
                continue
            lx = r_cand * np.cos(rad)
            ly = r_cand * np.sin(rad)
            t = ax.text(
                lx, ly, text,
                fontsize=4.7 if not is_red else 5.0,
                fontfamily="DejaVu Sans",
                color=star_color if is_red else "#1B1B1B",
                fontweight="bold" if is_red else "normal",
                rotation=rot,
                rotation_mode="anchor",
                ha=ha, va="center",
                zorder=11,
            )
            bb = t.get_window_extent(renderer=renderer)
            if not _bbox_overlaps(bb, placed_texts, pad=1.2):
                placed_texts.append(bb)
                chosen_r = r_cand
                chosen_txt = t
                break
            t.remove()

        if chosen_txt is not None and chosen_r is not None:
            char_len = 0.0102 * len(text) + 0.012
            r_dash_end = max(r_tip + 0.008, chosen_r - char_len)
            dash_color = star_color if is_red else "#2A2A2A"
            ax.plot([r_tip * np.cos(rad), r_dash_end * np.cos(rad)],
                    [r_tip * np.sin(rad), r_dash_end * np.sin(rad)],
                    color=dash_color, lw=0.48, linestyle=(0, (4.2, 2.8)), zorder=8)

    # Red star marker outside outer ring next to REF_008000775 / REF_025839675
    star_ang = np.deg2rad(182.2)
    _draw_star(ax, 1.006 * np.cos(star_ang), 1.006 * np.sin(star_ang),
               r_out=0.023, r_in=0.0095, color=star_color, zorder=20)

    # ------------------------------------------------------------------
    # 4. Outer classification ring ("新增节点") with colored tick blocks
    # ------------------------------------------------------------------
    # Draw crisp double border arc from 90° to 360°
    _draw_arc_line(ax, r_ring_in, 90.0, 359.3, color="#1D1D1D", lw=0.80, zorder=14)
    _draw_arc_line(ax, r_ring_out, 90.0, 359.3, color="#1D1D1D", lw=0.80, zorder=14)
    # End caps at 90° and 359.3°
    for cap_a in (90.0, 359.3):
        rad = np.deg2rad(cap_a)
        ax.plot([r_ring_in * np.cos(rad), r_ring_out * np.cos(rad)],
                [r_ring_in * np.sin(rad), r_ring_out * np.sin(rad)],
                color="#1D1D1D", lw=0.80, zorder=14)

    # Exact-feeling distribution of classification blocks around the outer ring
    # tuple: (a0, a1, class_idx) -> 0:一级(blue), 1:二级(purple), 2:三级(magenta), 3:四级(amber)
    ring_blocks = [
        (91.5, 93.2, 3), (95.4, 97.1, 3), (99.4, 101.2, 2), (103.8, 105.6, 3),
        (108.5, 111.0, 3), (114.2, 116.5, 3), (118.2, 120.2, 3), (122.4, 124.2, 2),
        (127.0, 129.0, 3), (131.5, 134.8, 3), (136.5, 138.2, 3), (141.0, 143.0, 3),
        (145.6, 147.5, 3), (150.2, 152.2, 3), (156.2, 159.4, 3), (161.4, 163.5, 3),
        (165.8, 167.8, 3), (170.0, 171.8, 3), (174.2, 176.2, 3), (189.2, 191.5, 3),
        (193.2, 194.8, 2), (195.8, 197.4, 3),
        # Odin blue block!
        (206.4, 209.6, 0),
        # Heimdall purple/magenta/amber mix
        (215.6, 217.4, 3), (248.4, 250.6, 3), (251.8, 253.6, 3), (256.8, 260.4, 2),
        (262.4, 266.8, 2), (267.8, 269.6, 2), (270.8, 272.6, 2), (274.2, 275.8, 2),
        # Wukong / Sifar / Hermod
        (277.2, 279.2, 1), (280.6, 282.5, 2), (283.6, 285.4, 1), (286.6, 288.2, 3),
        (289.4, 291.6, 3), (292.6, 294.4, 3), (295.4, 297.2, 3),
        # Thor rich amber & magenta ticks matching reference rhythm
        (298.6, 300.6, 3), (301.8, 303.6, 2), (304.8, 306.8, 3), (308.0, 310.0, 3),
        (311.4, 313.6, 3), (315.4, 317.8, 2), (319.4, 321.6, 3), (322.8, 324.8, 3),
        (326.0, 328.4, 3), (330.0, 331.8, 2), (333.2, 335.2, 3), (336.4, 338.8, 3),
        (340.4, 342.4, 3), (344.2, 346.4, 3), (348.6, 350.8, 2), (353.0, 355.4, 3),
    ]
    for a0, a1, ci in ring_blocks:
        w = Wedge(
            (0.0, 0.0), r_ring_out, a0, a1, width=(r_ring_out - r_ring_in),
            facecolor=class_colors[ci], edgecolor="#1D1D1D", lw=0.45, zorder=15
        )
        ax.add_patch(w)

    # Outer right labels: "外群参考" and "新增节点"
    ax.text(0.892, 0.008, "外群参考", fontsize=8.0, color="#222222", ha="center", va="bottom", zorder=18)
    ax.text(0.996, 0.145, "新增节点", fontsize=9.0, color="#222222",
            rotation=-81.0, rotation_mode="anchor", ha="left", va="center", zorder=18)

    # ------------------------------------------------------------------
    # 5. Upper-right quadrant legends (exact layout matching reference)
    # ------------------------------------------------------------------
    clade_labels = [
        "基准主簇",
        "谱系簇 A",
        "谱系簇 B",
        "谱系簇 C",
        "谱系簇 D",
        "谱系簇 E",
        "谱系簇 F",
        "谱系簇 G",
        "谱系簇 H",
        "谱系簇 I",
    ]
    ax.text(0.088, 0.905, "着色区间", fontsize=11.0, color="#1D1D1D", ha="left", va="bottom", zorder=18)

    box_w, box_h = 0.056, 0.058
    y_top = 0.818
    dy = 0.0835
    x_clade = 0.088
    for i, (lab, col) in enumerate(zip(clade_labels, clade_colors)):
        yy = y_top - i * dy
        rect = Rectangle((x_clade, yy), box_w, box_h, facecolor=col, edgecolor="#1F1F1F", lw=0.85, zorder=18)
        ax.add_patch(rect)
        ax.text(x_clade + box_w + 0.028, yy + box_h * 0.5, lab,
                fontsize=9.4, color="#1E1E1E", ha="left", va="center", zorder=18)

    # Right column: 新增节点层级
    class_labels = ["一级分组", "二级分组", "三级分组", "四级分组"]
    x_class = 0.555
    ax.text(x_class, 0.905, "新增节点层级", fontsize=11.0, color="#1D1D1D", ha="left", va="bottom", zorder=18)
    for i, (lab, col) in enumerate(zip(class_labels, class_colors)):
        yy = y_top - i * dy
        rect = Rectangle((x_class, yy), box_w, box_h, facecolor=col, edgecolor="#1F1F1F", lw=0.85, zorder=18)
        ax.add_patch(rect)
        ax.text(x_class + box_w + 0.028, yy + box_h * 0.5, lab,
                fontsize=9.4, color="#1E1E1E", ha="left", va="center", zorder=18)

    # Support dot + scale bar below classification legend
    y_sup = 0.145
    ax.scatter([x_class + 0.024], [y_sup], s=88, color="#0C0C0C", edgecolors="none", zorder=18)
    ax.text(x_class + 0.062, y_sup, "置信度 ≥ 95", fontsize=9.8, color="#1E1E1E",
            ha="left", va="center", zorder=18)

    # Scale bar: exact width = 0.1 data units in the tree radial coordinate!
    y_sc = 0.088
    sx0 = x_class - 0.012
    sx1 = sx0 + 0.10
    ax.plot([sx0, sx1], [y_sc, y_sc], color="#1E1E1E", lw=1.0, zorder=18)
    ax.plot([sx0, sx0], [y_sc - 0.010, y_sc + 0.010], color="#1E1E1E", lw=1.0, zorder=18)
    ax.plot([sx1, sx1], [y_sc - 0.010, y_sc + 0.010], color="#1E1E1E", lw=1.0, zorder=18)
    ax.text(sx1 + 0.022, y_sc, "分支标尺: 0.1", fontsize=9.8, color="#1E1E1E",
            ha="left", va="center", zorder=18)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
