import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference colors by default; switch when theme env vars are set."""
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        return {
            "pos": pal[0],
            "neg": pal[1],
            "node": pal[2],
            "hub": pal[3],
            "grey": pal[4],
            "blue_star": pal[1],
            "recolor": True,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "pos": cmap(0.85),
            "neg": cmap(0.20),
            "node": cmap(0.68),
            "hub": cmap(0.10),
            "grey": cmap(0.45),
            "blue_star": cmap(0.32),
            "recolor": True,
        }

    # Exact Nature reference palette (aligned with provided swatches)
    return {
        "pos": "#A2212B",       # Significant positive correlation (deep crimson)
        "neg": "#29528A",       # Significant negative correlation (deep steel blue)
        "node": "#EC7540",      # Peripheral subnetwork nodes (warm orange swatch)
        "hub": "#7D231A",       # Central hub node (deep maroon close to #7D3B33)
        "grey": "#8C8D97",      # Not recapitulated (cool medium grey swatch)
        "blue_star": "#47698E", # Upper-right starburst slate blue
        "recolor": False,
    }


def _add_starburst(
    segs_pos,
    segs_neg,
    segs_grey,
    segs_bstar,
    cx,
    cy,
    n_spokes,
    r_min,
    r_max,
    rng,
    p_pos=0.04,
    p_neg=0.14,
    p_bstar=0.0,
    angle_span=(0.0, 2 * np.pi),
):
    angles = np.linspace(angle_span[0], angle_span[1], n_spokes, endpoint=False)
    angles += rng.normal(0.0, (angle_span[1] - angle_span[0]) / (n_spokes * 4.5), n_spokes)
    radii = rng.uniform(r_min, r_max, n_spokes)
    # Give occasional longer whiskers
    whisker_mask = rng.random(n_spokes) < 0.08
    radii[whisker_mask] *= rng.uniform(1.12, 1.32, np.sum(whisker_mask))

    for ang, r in zip(angles, radii):
        ex = cx + r * np.cos(ang)
        ey = cy + r * np.sin(ang)
        seg = [(cx, cy), (ex, ey)]
        u = rng.random()
        if u < p_pos:
            segs_pos.append(seg)
        elif u < p_pos + p_neg:
            segs_neg.append(seg)
        elif u < p_pos + p_neg + p_bstar:
            segs_bstar.append(seg)
        else:
            segs_grey.append(seg)


def _draw_main_network(ax, colors, rng):
    """Build dense multi-hub hairball matching reference silhouette and edge density."""
    segs_pos, segs_neg, segs_grey, segs_bstar = [], [], [], []
    segs_pos_dash, segs_neg_dash = [], []

    # 1. Major starburst hubs (exact coordinates in 1096x908 space, y=0 bottom)
    hubs = [
        # Huge upper-right dandelion hub (prominent slate-blue radial cluster)
        (512, 622, 230, 32, 108, 0.00, 0.24, 0.42),
        # Top-center grey starburst
        (392, 725, 92, 18, 48, 0.01, 0.06, 0.08),
        # Upper-left-mid small starburst
        (329, 678, 56, 12, 34, 0.01, 0.10, 0.06),
        # Far-left starburst
        (202, 478, 95, 16, 52, 0.01, 0.12, 0.08),
        # Bottom-left starburst
        (350, 355, 68, 14, 46, 0.02, 0.18, 0.05),
        # Bottom-center-right small starburst
        (404, 348, 46, 10, 32, 0.02, 0.14, 0.04),
        # Upper-right peripheral cluster
        (456, 578, 52, 14, 44, 0.04, 0.16, 0.08),
        # Mid-left core cluster
        (338, 502, 65, 16, 54, 0.08, 0.16, 0.06),
        # Central-top core cluster
        (395, 535, 85, 18, 66, 0.18, 0.20, 0.05),
        # Lower-right core cluster (around hub 2)
        (452, 456, 92, 16, 60, 0.22, 0.20, 0.06),
        # Upper-left core cluster (around hub 1)
        (358, 544, 78, 14, 52, 0.14, 0.24, 0.06),
        # Mid-lower dense cluster
        (366, 434, 76, 15, 56, 0.08, 0.22, 0.06),
        # Rightward spur cluster
        (534, 534, 38, 10, 34, 0.02, 0.28, 0.10),
        # Bottom sparse root cluster
        (405, 290, 34, 12, 42, 0.22, 0.14, 0.02),
    ]
    for cx, cy, n_sp, r0, r1, p_pos, p_neg, p_bs in hubs:
        _add_starburst(
            segs_pos, segs_neg, segs_grey, segs_bstar,
            cx, cy, n_sp, r0, r1, rng,
            p_pos=p_pos, p_neg=p_neg, p_bstar=p_bs,
        )

    # Extra crisp directional spokes inside the huge upper-right starburst
    cx, cy = 512, 622
    for _ in range(95):
        ang = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(55, 126)
        seg = [(cx, cy), (cx + r * np.cos(ang), cy + r * np.sin(ang))]
        u = rng.random()
        if u < 0.45:
            segs_bstar.append(seg)
        elif u < 0.72:
            segs_neg.append(seg)
        else:
            segs_grey.append(seg)

    # 2. Dense internal mesh connecting core nodes (creates authentic hairball texture)
    n_core = 340
    # Mixture of Gaussian clouds centered in the main network body
    centers = np.array([
        [365, 525],
        [405, 495],
        [445, 465],
        [362, 442],
        [395, 570],
        [325, 495],
        [478, 535],
        [385, 470],
        [420, 525],
    ])
    comp = rng.integers(0, len(centers), size=n_core)
    pts = centers[comp] + rng.normal(0.0, 26.0, size=(n_core, 2))
    # Anchor the two highlighted hub coordinates
    pts[0] = [358.0, 544.0]
    pts[1] = [452.0, 456.0]

    # Connect nearby pairs + selective long-range chords for fine woven hairball
    for i in range(n_core):
        dists = np.hypot(pts[:, 0] - pts[i, 0], pts[:, 1] - pts[i, 1])
        dists[i] = np.inf
        k = int(rng.integers(5, 11))
        nbrs = np.argpartition(dists, k)[:k]
        for j in nbrs:
            if j <= i or dists[j] > 105:
                continue
            seg = [(pts[i, 0], pts[i, 1]), (pts[j, 0], pts[j, 1])]
            u = rng.random()
            if u < 0.13:
                if rng.random() < 0.25:
                    segs_pos_dash.append(seg)
                else:
                    segs_pos.append(seg)
            elif u < 0.34:
                if rng.random() < 0.25:
                    segs_neg_dash.append(seg)
                else:
                    segs_neg.append(seg)
            else:
                segs_grey.append(seg)

    # Extra bridges connecting outer starbursts into the core hairball
    bridges = [
        ((512, 622), (395, 535)),
        ((512, 622), (456, 578)),
        ((512, 622), (392, 725)),
        ((512, 622), (452, 456)),
        ((512, 622), (534, 534)),
        ((392, 725), (329, 678)),
        ((392, 725), (395, 570)),
        ((329, 678), (358, 544)),
        ((202, 478), (338, 502)),
        ((202, 478), (350, 355)),
        ((202, 478), (358, 544)),
        ((350, 355), (366, 434)),
        ((350, 355), (404, 348)),
        ((404, 348), (452, 456)),
        ((405, 290), (350, 355)),
        ((405, 290), (452, 456)),
        ((534, 534), (452, 456)),
        ((358, 544), (452, 456)),
    ]
    for (x1, y1), (x2, y2) in bridges:
        for _ in range(int(rng.integers(3, 7))):
            jx1, jy1 = rng.normal(0, 8), rng.normal(0, 8)
            jx2, jy2 = rng.normal(0, 8), rng.normal(0, 8)
            seg = [(x1 + jx1, y1 + jy1), (x2 + jx2, y2 + jy2)]
            u = rng.random()
            if u < 0.14:
                segs_pos.append(seg)
            elif u < 0.42:
                segs_neg.append(seg)
            else:
                segs_grey.append(seg)

    # 3. Outer delicate filament chains (mimicking top-right, right, left, bottom tails)
    filaments = [
        # Top-right long sweeping curve from starburst toward top edge
        [(440, 742), (480, 765), (518, 795), (542, 742), (578, 718), (605, 675), (632, 622)],
        [(512, 622), (568, 742), (618, 770)],
        # Right meandering tendrils
        [(525, 570), (572, 548), (608, 522), (638, 495)],
        [(495, 520), (558, 502), (595, 478), (612, 442)],
        # Lower-left long descending blue-grey tail
        [(338, 462), (288, 412), (262, 368), (292, 326)],
        [(202, 478), (242, 422), (275, 445)],
        # Bottom tangled thin tails
        [(378, 320), (382, 268), (402, 224), (425, 255), (448, 225)],
        [(395, 340), (412, 275), (432, 232), (452, 265), (470, 290)],
        [(412, 335), (442, 312), (465, 285), (478, 252)],
        [(395, 410), (378, 360), (372, 295), (390, 240)],
        # Left upper arc
        [(329, 678), (305, 632), (318, 595), (345, 580)],
        [(392, 725), (372, 765), (385, 795)],
        [(392, 725), (435, 775), (462, 720)],
    ]
    for chain in filaments:
        for (x1, y1), (x2, y2) in zip(chain[:-1], chain[1:]):
            seg = [(x1, y1), (x2, y2)]
            u = rng.random()
            if u < 0.12 and y1 < 330:
                segs_pos.append(seg)
            elif u < 0.38:
                segs_neg.append(seg)
            else:
                segs_grey.append(seg)
            # Tiny side twigs
            if rng.random() < 0.55:
                mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
                ang = rng.uniform(0, 2 * np.pi)
                ln = rng.uniform(8, 22)
                segs_grey.append([(mx, my), (mx + ln * np.cos(ang), my + ln * np.sin(ang))])

    # 4. Disconnected miniature components (top-left corner, y~700..775)
    small_segs = [
        # Row 1: Y-shape
        [(98, 754), (118, 754)], [(118, 754), (124, 771)],
        [(118, 754), (129, 745)], [(118, 754), (105, 744)],
        # Bowtie / hourglass
        [(147, 768), (164, 774)], [(164, 774), (153, 758)],
        [(153, 758), (167, 754)], [(167, 754), (147, 768)],
        # Small double diagonals
        [(172, 773), (189, 760)], [(179, 761), (195, 748)],
        # Diagonal pair
        [(207, 772), (226, 758)], [(226, 758), (242, 746)],
        # Top-right tiny chain
        [(256, 773), (275, 766)], [(275, 766), (291, 758)],
        # Row 2: 4 vertical segments + 1 tiny flat dash
        [(97, 701), (97, 720)],
        [(112, 701), (112, 720)],
        [(127, 701), (127, 720)],
        [(143, 701), (143, 720)],
        [(157, 713), (171, 716)],
    ]
    # Render edge collections (layered bottom-to-top for fine Nature hairball texture)
    ax.add_collection(
        LineCollection(small_segs, colors=colors["grey"], linewidths=0.72, alpha=0.88, zorder=2)
    )
    ax.add_collection(
        LineCollection(segs_grey, colors=colors["grey"], linewidths=0.38, alpha=0.62, zorder=1)
    )
    ax.add_collection(
        LineCollection(segs_bstar, colors=colors["blue_star"], linewidths=0.44, alpha=0.68, zorder=2)
    )
    ax.add_collection(
        LineCollection(segs_neg, colors=colors["neg"], linewidths=0.44, alpha=0.68, zorder=3)
    )
    ax.add_collection(
        LineCollection(segs_pos, colors=colors["pos"], linewidths=0.46, alpha=0.70, zorder=4)
    )
    ax.add_collection(
        LineCollection(
            segs_neg_dash, colors=colors["neg"], linewidths=0.44,
            linestyles=(0, (3, 2)), alpha=0.68, zorder=4,
        )
    )
    ax.add_collection(
        LineCollection(
            segs_pos_dash, colors=colors["pos"], linewidths=0.46,
            linestyles=(0, (3, 2)), alpha=0.70, zorder=5,
        )
    )

    # Highlighted tiny anchor circles on the two zoomed hubs
    for hx, hy in [(358.0, 544.0), (452.0, 456.0)]:
        ax.add_patch(
            Circle((hx, hy), radius=4.8, facecolor="none", edgecolor="#2A2A2A", linewidth=1.0, zorder=8)
        )


def _draw_top_zoom(ax, colors):
    """Top circular inset: sparser radial subnetwork (core state S) with 15 crisp labels."""
    cx, cy, R = 867.0, 684.0, 183.0
    hx, hy = 864.0, 692.0

    # Background circle with crisp black rim
    ax.add_patch(Circle((cx, cy), R, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.15, zorder=10))

    # 28 surrounding nodes in two staggered concentric rings, leaving generous rim padding for labels
    # Format: (angle_deg, radius, sign: +1 pos / -1 neg, dashed: bool, label_or_None, label_r, ha, va)
    nodes = [
        (95,   112, +1, False, "模块A1", 128, "center", "bottom"),
        (78,   112, +1, False, None,     0,   "center", "center"),
        (61,   112, -1, False, "模块A2", 128, "left",   "bottom"),
        (41,   110, +1, False, "模块B1", 124, "left",   "bottom"),
        (22,   108, +1, False, "模块B2", 122, "left",   "center"),
        (2,    108, +1, False, "通道C1", 122, "left",   "center"),
        (-16,  106, +1, False, "通道C2", 120, "left",   "top"),
        (-36,  108, -1, False, None,     0,   "center", "center"),
        (-52,  98,  -1, False, "单元D1", 114, "left",   "top"),
        (-80,  108, +1, False, "单元D2", 122, "center", "top"),
        (-102, 110, +1, True,  None,     0,   "center", "center"),
        (-124, 108, +1, False, "支路E1", 122, "right",  "top"),
        (-146, 108, -1, False, "支路E2", 122, "right",  "top"),
        (-168, 108, +1, False, "节点F1", 122, "right",  "center"),
        (171,  108, -1, False, "节点F2", 122, "right",  "center"),
        (151,  106, -1, False, "接口G1", 120, "right",  "bottom"),
        (132,  104, +1, False, "接口G2", 118, "right",  "bottom"),
        (113,  108, -1, False, "回路H1", 122, "right",  "bottom"),
        # Inner ring nodes (closer to hub, no labels)
        (106,  72,  -1, False, None, 0, "center", "center"),
        (86,   76,  +1, False, None, 0, "center", "center"),
        (54,   68,  +1, False, None, 0, "center", "center"),
        (16,   68,  -1, False, None, 0, "center", "center"),
        (-28,  74,  +1, False, None, 0, "center", "center"),
        (-66,  76,  +1, False, None, 0, "center", "center"),
        (-95,  78,  +1, True,  None, 0, "center", "center"),
        (-138, 72,  -1, False, None, 0, "center", "center"),
        (140,  66,  -1, False, None, 0, "center", "center"),
        (-176, 72,  +1, False, None, 0, "center", "center"),
    ]

    # Subtle radial tint only during theme recolor mode when cmap is specified
    if os.environ.get("NMA_FIG_CMAP", "").strip() and colors["recolor"]:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        ax.add_patch(Circle((cx, cy), R - 1, facecolor=cmap(0.92), alpha=0.22, edgecolor="none", zorder=10.2))

    # Draw edges first
    for ang_deg, rad, sign, dashed, *_ in nodes:
        ang = np.deg2rad(ang_deg)
        nx = hx + rad * np.cos(ang)
        ny = hy + rad * np.sin(ang)
        ec = colors["pos"] if sign > 0 else colors["neg"]
        ls = (0, (3.2, 2.2)) if dashed else "solid"
        ax.plot([hx, nx], [hy, ny], color=ec, linewidth=1.35, linestyle=ls, zorder=11, solid_capstyle="round")

    # Draw peripheral orange nodes and well-spaced labels strictly inside circle rim
    for ang_deg, rad, _s, _d, lbl, lr, ha, va in nodes:
        ang = np.deg2rad(ang_deg)
        nx = hx + rad * np.cos(ang)
        ny = hy + rad * np.sin(ang)
        ax.add_patch(Circle((nx, ny), radius=8.2, facecolor=colors["node"], edgecolor="none", zorder=12))
        if lbl is not None:
            lx = hx + lr * np.cos(ang)
            ly = hy + lr * np.sin(ang)
            ax.text(lx, ly, lbl, fontsize=9.0, color="#1F1F1F", ha=ha, va=va, zorder=14)

    # Central dark maroon hub
    ax.add_patch(Circle((hx, hy), radius=14.8, facecolor=colors["hub"], edgecolor="none", zorder=13))

    # Bottom title inside top circle (clear vertical separation from 单元D2)
    ax.text(cx, cy - R + 19, "核心态 S", fontsize=11.0, color="#1A1A1A", ha="center", va="center", zorder=14)

    return cx, cy, R


def _draw_bottom_zoom(ax, colors, rng):
    """Bottom circular inset: dense radial subnetwork (core state N+) with 14 crisp labels."""
    cx, cy, R = 867.0, 304.0, 183.0
    hx, hy = 867.0, 316.0

    ax.add_patch(Circle((cx, cy), R, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.15, zorder=10))

    if os.environ.get("NMA_FIG_CMAP", "").strip() and colors["recolor"]:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        ax.add_patch(Circle((cx, cy), R - 1, facecolor=cmap(0.15), alpha=0.18, edgecolor="none", zorder=10.2))

    # Three staggered dense rings (58 nodes total, compact enough for generous rim label padding)
    ring_specs = [
        (16, 46, 58),
        (22, 70, 84),
        (20, 94, 108),
    ]
    node_pts = []
    for count, r_lo, r_hi in ring_specs:
        base_angles = np.linspace(0, 360, count, endpoint=False)
        base_angles += rng.uniform(-5.5, 5.5, count)
        for ang_deg in base_angles:
            rad = rng.uniform(r_lo, r_hi)
            sign = 1 if rng.random() < 0.56 else -1
            dashed = rng.random() < 0.22
            node_pts.append((ang_deg, rad, sign, dashed))

    # Edges
    for ang_deg, rad, sign, dashed in node_pts:
        ang = np.deg2rad(ang_deg)
        nx = hx + rad * np.cos(ang)
        ny = hy + rad * np.sin(ang)
        ec = colors["pos"] if sign > 0 else colors["neg"]
        ls = (0, (2.8, 2.0)) if dashed else "solid"
        ax.plot([hx, nx], [hy, ny], color=ec, linewidth=1.05, linestyle=ls, zorder=11, solid_capstyle="round")

    # Nodes
    for ang_deg, rad, _s, _d in node_pts:
        ang = np.deg2rad(ang_deg)
        nx = hx + rad * np.cos(ang)
        ny = hy + rad * np.sin(ang)
        ax.add_patch(Circle((nx, ny), radius=5.6, facecolor=colors["node"], edgecolor="none", zorder=12))

    # Central dark maroon hub
    ax.add_patch(Circle((hx, hy), radius=14.8, facecolor=colors["hub"], edgecolor="none", zorder=13))

    # 14 well-spaced perimeter labels positioned strictly inside the circle rim
    label_specs = [
        (106, 122, "模块J1", "center", "bottom"),
        (78,  122, "模块J2", "center", "bottom"),
        (50,  120, "模块K1", "left",   "bottom"),
        (25,  118, "通道L1", "left",   "center"),
        (2,   118, "通道L2", "left",   "center"),
        (-20, 118, "单元M1", "left",   "top"),
        (-44, 118, "单元M2", "left",   "top"),
        (-74, 120, "支路N1", "center", "top"),
        (-104, 120, "支路N2", "center", "top"),
        (-132, 118, "节点P1", "right",  "top"),
        (-154, 118, "节点P2", "right",  "top"),
        (-176, 118, "接口Q1", "right",  "center"),
        (158,  118, "回路R1", "right",  "center"),
        (132,  120, "回路R2", "right",  "bottom"),
    ]
    for ang_deg, lr, lbl, ha, va in label_specs:
        ang = np.deg2rad(ang_deg)
        lx = hx + lr * np.cos(ang)
        ly = hy + lr * np.sin(ang)
        ax.text(lx, ly, lbl, fontsize=8.4, color="#1F1F1F", ha=ha, va=va, zorder=14)

    # Bottom title inside bottom circle (mathtext N+ avoids missing superscript glyph)
    ax.text(cx, cy - R + 19, r"核心态 $\mathrm{N}^{+}$", fontsize=11.0, color="#1A1A1A", ha="center", va="center", zorder=14)

    return cx, cy, R


def _draw_legend(ax, colors):
    """Bottom-left crisp Nature-style line legend matching exact reference layout."""
    # Row 1: Line styles (condition A solid / condition B dashed)
    y1 = 172.0
    ax.plot([138, 198], [y1, y1], color="#1A1A1A", linewidth=2.4, linestyle="solid", solid_capstyle="butt", zorder=15)
    ax.text(208, y1, "工况 A 相关性", fontsize=12.6, color="#1A1A1A", ha="left", va="center", zorder=15)

    ax.plot([392, 452], [y1, y1], color="#1A1A1A", linewidth=2.4, linestyle=(0, (3.2, 2.2)), solid_capstyle="butt", zorder=15)
    ax.text(462, y1, "工况 B 相关性", fontsize=12.6, color="#1A1A1A", ha="left", va="center", zorder=15)

    # Rows 2–4: Edge color definitions
    rows = [
        (128.0, colors["pos"],  "基准关联：复现为显著正相关"),
        (88.0,  colors["neg"],  "基准关联：复现为显著负相关"),
        (48.0,  colors["grey"], "基准关联：未复现"),
    ]
    for yr, col, label in rows:
        ax.plot([48, 108], [yr, yr], color=col, linewidth=2.7, solid_capstyle="butt", zorder=15)
        ax.text(120, yr, label, fontsize=12.6, color="#1A1A1A", ha="left", va="center", zorder=15)


def build_figure():
    W, H = 1096.0, 908.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Invisible full-canvas anchor keeps exact 1096:908 aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0, 0), W, H, facecolor="none", edgecolor="#FFFFFF", linewidth=0.5, zorder=0))

    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Panel label 'd'
    ax.text(45.0, 816.0, "d", fontsize=22, fontweight="bold", color="#111111", ha="left", va="top", zorder=20)

    # Main dense network & small disconnected components
    _draw_main_network(ax, colors, rng)

    # Callout arrows pointing into the main network (desensitized Chinese labels)
    ax.annotate(
        "补充子图 1m",
        xy=(393.0, 598.0),
        xytext=(314.0, 632.0),
        ha="right",
        va="center",
        fontsize=11.5,
        color="#1A1A1A",
        arrowprops=dict(arrowstyle="->", color="#1A1A1A", lw=1.15, shrinkA=4, shrinkB=2),
        zorder=20,
    )
    ax.annotate(
        "补充子图 1n",
        xy=(321.0, 436.0),
        xytext=(244.0, 436.0),
        ha="right",
        va="center",
        fontsize=11.5,
        color="#1A1A1A",
        arrowprops=dict(arrowstyle="->", color="#1A1A1A", lw=1.15, shrinkA=4, shrinkB=2),
        zorder=20,
    )

    # Two zoomed circular subnetworks
    c1x, c1y, r1 = _draw_top_zoom(ax, colors)
    c2x, c2y, r2 = _draw_bottom_zoom(ax, colors, rng)

    # Leader lines connecting highlighted core nodes to circular inset perimeters
    for (hx, hy), (cx, cy, rr) in [((358.0, 544.0), (c1x, c1y, r1)), ((452.0, 456.0), (c2x, c2y, r2))]:
        dx, dy = cx - hx, cy - hy
        dist = np.hypot(dx, dy)
        ex = cx - rr * (dx / dist)
        ey = cy - rr * (dy / dist)
        ax.plot([hx, ex], [hy, ey], color="#222222", linewidth=0.95, zorder=9)

    # Bottom-left legend
    _draw_legend(ax, colors)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00254.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
