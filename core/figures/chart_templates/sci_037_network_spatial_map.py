# -*- coding: utf-8 -*-
"""Replication of Nature Methods interaction-linked UMAP network plot (d00037)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover
    get_palette = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Return exact original palette by default, or switch cleanly when NMA env vars are set."""
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal.extend(pal)
        return {
            "main_trunk": pal[0],
            "transition": pal[1],
            "core_state": pal[2],
            "aggregate": pal[3],
            "anchor": pal[4],
            "edge": pal[5],
            "hub": pal[6 % len(pal)],
            "cluster_b": pal[7 % len(pal)],
            "cluster_a": pal[8 % len(pal)],
            "bridge": pal[9 % len(pal)],
            "inset_gray": "#B8BDC2",
            "link_gray": "#B0B7BF",
            "stroke": "#222222",
        }
    return {
        "main_trunk": "#F5973D",   # Bright luminous tangerine (Enterocyte)
        "transition": "#A57567",   # Warm dusty mauve-brown (TA/TA-like)
        "core_state": "#BEC26C",   # Bright olive yellow-green (Core state)
        "aggregate": "#B363EC",    # Vivid orchid purple (Goblet)
        "anchor": "#E34E52",       # Bright coral crimson (Paneth)
        "edge": "#ADC4E5",         # Soft periwinkle steel blue (EEC)
        "hub": "#4A9CCE",          # Cerulean blue (Macrophage)
        "cluster_b": "#6BBB92",    # Mint sage green (B)
        "cluster_a": "#E79CA0",    # Soft rose pink (T)
        "bridge": "#DC8AB9",       # Orchid magenta pink (Tuft)
        "inset_gray": "#BABABA",   # Neutral light gray cloud inside inset
        "link_gray": "#BEBEBE",    # Delicate silk-gray links
        "stroke": "#2B2B2B",       # Thin crisp dark node rim
    }


def _sample_blob(
    rng: np.random.Generator,
    components: list[tuple[float, float, float, float, float, int]],
) -> np.ndarray:
    """Sample a sculpted organic cluster from rotated elliptical Gaussians.

    Each tuple is (cx, cy, sx, sy, angle_deg, n_points).
    """
    parts = []
    for cx, cy, sx, sy, angle_deg, n in components:
        th = np.deg2rad(angle_deg)
        cos_t, sin_t = np.cos(th), np.sin(th)
        u = rng.normal(0.0, 1.0, size=n)
        v = rng.normal(0.0, 1.0, size=n)
        r = np.hypot(u, v)
        # Mildly pull extreme outliers inward to yield crisp cell-atlas silhouettes
        scale = np.where(r > 2.25, 2.25 + 0.25 * (r - 2.25), r) / np.maximum(r, 1e-8)
        u *= scale * sx
        v *= scale * sy
        x = cx + cos_t * u - sin_t * v
        y = cy + sin_t * u + cos_t * v
        parts.append(np.column_stack([x, y]))
    return np.vstack(parts)


def _sample_ring_scatter(
    rng: np.random.Generator,
    pts_all: np.ndarray,
    center: tuple[float, float],
    n_keep: int,
) -> np.ndarray:
    """Select mostly outer-edge nodes from a cloud to serve as realistic bridge anchors."""
    d = np.hypot(pts_all[:, 0] - center[0], pts_all[:, 1] - center[1])
    w = (d - d.min() + 0.25) ** 1.4
    w /= w.sum()
    idx = rng.choice(len(pts_all), size=min(n_keep, len(pts_all)), replace=True, p=w)
    return pts_all[idx]


def _make_links(
    rng: np.random.Generator,
    src: np.ndarray,
    dst: np.ndarray,
    n_links: int,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    i = rng.integers(0, len(src), size=n_links)
    j = rng.integers(0, len(dst), size=n_links)
    return [((src[a, 0], src[a, 1]), (dst[b, 0], dst[b, 1])) for a, b in zip(i, j)]


def _build_clusters(rng: np.random.Generator) -> dict[str, np.ndarray]:
    # Main upper-right trunk cluster (tilted broad canopy tapering into a lower-right beak + neck)
    main_trunk = _sample_blob(
        rng,
        [
            # Upper crown (flat-ish jagged plateau)
            (72.0, 74.8, 4.8, 2.6, -6.0, 820),
            (66.0, 74.2, 3.2, 2.3, 10.0, 480),
            (78.4, 72.6, 3.3, 2.7, -24.0, 480),
            # Left flared nose
            (59.0, 69.0, 3.2, 2.1, -26.0, 390),
            (55.4, 69.2, 1.5, 1.1, 15.0, 120),
            # Dense broad body sloping down-right (fuller waist matching original)
            (67.2, 67.6, 5.2, 3.7, -22.0, 1250),
            (74.2, 62.6, 5.6, 3.9, -34.0, 1300),
            (77.4, 57.0, 4.8, 3.6, -24.0, 960),
            (82.0, 59.5, 2.6, 2.2, 36.0, 310),
            (83.2, 54.0, 2.6, 2.1, -18.0, 280),
            # Lower neck & right horizontal beak
            (80.2, 50.6, 3.2, 2.2, -16.0, 400),
            (83.6, 47.2, 2.6, 2.0, -10.0, 300),
            (89.6, 47.6, 2.9, 1.1, -4.0, 200),
            (94.2, 47.6, 1.2, 0.75, 0.0, 55),
            # Stem reaching down toward transition cluster
            (83.0, 43.2, 1.2, 1.9, -12.0, 110),
            # Subtle stray islets near right edge of main crown
            (83.5, 68.5, 1.2, 0.9, 20.0, 60),
            (62.2, 61.5, 1.8, 1.4, -15.0, 130),
        ],
    )
    # Trim extreme outlier right/top to retain sharp editorial boundary
    main_trunk = main_trunk[
        (main_trunk[:, 0] > 51.0)
        & (main_trunk[:, 0] < 97.2)
        & (main_trunk[:, 1] > 39.8)
        & (main_trunk[:, 1] < 81.2)
    ]

    # Combined lower-right bean: left heavily olive (core_state), right mostly brown (transition)
    lower_bean = _sample_blob(
        rng,
        [
            (68.2, 30.8, 3.8, 3.3, 18.0, 1150),
            (74.8, 31.8, 4.4, 3.8, 8.0, 1250),
            (81.5, 31.2, 4.1, 3.7, -14.0, 1200),
            (77.5, 25.8, 4.2, 2.1, 4.0, 580),
            (84.2, 28.0, 2.6, 2.6, -20.0, 440),
            (82.4, 37.8, 2.2, 2.2, -16.0, 320),
            (82.8, 40.5, 1.1, 1.5, -18.0, 110),
            (71.5, 36.2, 2.6, 2.0, 10.0, 300),
            (64.5, 27.2, 1.9, 1.7, 25.0, 210),
        ],
    )
    lower_bean = lower_bean[
        (lower_bean[:, 0] > 60.0)
        & (lower_bean[:, 0] < 90.2)
        & (lower_bean[:, 1] > 21.8)
        & (lower_bean[:, 1] < 43.2)
    ]
    # Probabilistic spatial mixing along x (smoothly interleaved just like original!)
    t_mix = np.clip((lower_bean[:, 0] - 65.0) / 15.0, 0.0, 1.0)
    # Olive dominates on the left/upper-left, fades organically across middle into brown
    y_bias = np.clip((lower_bean[:, 1] - 25.0) / 13.0, 0.0, 1.0) * 0.22
    p_core = np.clip(0.84 * (1.0 - t_mix) ** 1.15 + y_bias - 0.14, 0.03, 0.88)
    # Also suppress olive inside the connecting upper neck
    neck_mask = lower_bean[:, 1] > 38.0
    p_core[neck_mask] *= 0.25
    is_core = rng.random(len(lower_bean)) < p_core
    core_state = lower_bean[is_core]
    transition = lower_bean[~is_core]

    # Small slender horizontal bar (EEC -> Edge group)
    edge = _sample_blob(
        rng,
        [
            (52.8, 22.4, 1.35, 0.55, 14.0, 115),
            (55.4, 23.0, 1.4, 0.50, 12.0, 105),
            (57.8, 23.6, 0.9, 0.42, 15.0, 55),
        ],
    )

    # Wedge-shaped Paneth -> Anchor group (bottom-left of bottom pair)
    anchor = _sample_blob(
        rng,
        [
            (61.0, 11.2, 1.35, 0.95, 18.0, 220),
            (62.5, 13.2, 1.15, 1.2, 32.0, 200),
            (63.9, 15.8, 0.85, 1.05, 22.0, 110),
            (60.2, 10.1, 0.75, 0.55, 10.0, 80),
            (63.2, 11.4, 0.85, 0.75, 5.0, 90),
        ],
    )

    # Lumpy vertical teardrop Goblet -> Aggregate group
    aggregate = _sample_blob(
        rng,
        [
            (68.2, 8.8, 1.55, 1.45, -8.0, 260),
            (68.5, 12.2, 1.35, 1.35, 12.0, 230),
            (69.2, 15.6, 1.15, 1.25, -14.0, 195),
            (67.2, 10.5, 0.9, 1.1, 16.0, 95),
            (70.5, 13.8, 0.85, 0.95, -22.0, 85),
            (69.0, 17.8, 0.8, 0.7, 5.0, 65),
        ],
    )

    # Left isolated island (4 distinct sub-clusters)
    cluster_a = _sample_blob(
        rng,
        [
            (23.8, 45.6, 0.75, 0.65, -20.0, 85),
            (25.0, 44.8, 0.55, 0.50, 10.0, 45),
        ],
    )
    cluster_b = _sample_blob(
        rng,
        [
            (26.6, 46.2, 0.95, 0.65, 22.0, 110),
            (28.0, 47.0, 0.65, 0.45, 30.0, 55),
        ],
    )
    hub = _sample_blob(
        rng,
        [
            (26.4, 43.6, 1.1, 0.78, 8.0, 145),
            (28.2, 44.8, 0.65, 0.75, -15.0, 65),
            (25.4, 42.9, 0.6, 0.45, 0.0, 55),
        ],
    )
    bridge = _sample_blob(
        rng,
        [
            (31.2, 42.8, 0.9, 0.35, -34.0, 38),
            (33.2, 41.5, 0.75, 0.28, -32.0, 26),
            (34.6, 40.8, 0.35, 0.20, -20.0, 10),
        ],
    )

    # Inset zoomed-in tilted elliptical cloud inside dashed box [20.0, 43.5] x [6.8, 30.0]
    inset_core = _sample_blob(
        rng,
        [
            (31.4, 18.0, 3.7, 1.85, 22.0, 3800),
            (30.1, 17.2, 2.4, 1.55, 14.0, 1300),
            (33.2, 19.0, 2.3, 1.25, 28.0, 950),
        ],
    )
    # Trim strictly inside box
    inset_core = inset_core[
        (inset_core[:, 0] > 23.2)
        & (inset_core[:, 0] < 40.8)
        & (inset_core[:, 1] > 12.2)
        & (inset_core[:, 1] < 24.8)
    ]
    # Compute rotated elliptical radius so soft gray fills ~92% of the cloud interior!
    th_in = np.deg2rad(-22.0)
    dx_in = inset_core[:, 0] - 31.4
    dy_in = inset_core[:, 1] - 18.0
    u_in = np.cos(th_in) * dx_in - np.sin(th_in) * dy_in
    v_in = np.sin(th_in) * dx_in + np.cos(th_in) * dy_in
    r_ell = np.hypot(u_in / 4.2, v_in / 2.25)
    # Match original: delicate scattered olive rim instead of a thick olive ring
    rim_mask = (r_ell > 1.78) | (
        (r_ell > 1.38) & (rng.random(len(inset_core)) < 0.09)
    )
    # Keep a subtle fringe along lower-left curve matching original
    lower_left_fringe = (dx_in < -1.8) & (dy_in < -0.5) & (r_ell > 1.18) & (rng.random(len(inset_core)) < 0.25)
    rim_mask = rim_mask | lower_left_fringe
    inset_olive_rim = inset_core[rim_mask]
    inset_gray = inset_core[~rim_mask]
    # Delicate upper-right sparse olive dusting (matching original)
    spray = _sample_blob(rng, [(37.4, 20.9, 1.9, 1.15, 25.0, 42)])
    spray = spray[(spray[:, 0] > 34.2) & (spray[:, 0] < 41.4) & (spray[:, 1] < 24.8)]
    # Small lower olive tip (iconic delicate downward triangle web lines!)
    hanging = np.vstack(
        [
            rng.normal([30.2, 12.2], [0.85, 0.85], size=(9, 2)),
            np.array([[29.8, 10.1], [30.7, 10.7], [32.3, 12.9], [28.6, 13.4]]),
        ]
    )
    inset_olive = np.vstack([inset_olive_rim, spray, hanging])

    return {
        "main_trunk": main_trunk,
        "transition": transition,
        "core_state": core_state,
        "edge": edge,
        "anchor": anchor,
        "aggregate": aggregate,
        "cluster_a": cluster_a,
        "cluster_b": cluster_b,
        "hub": hub,
        "bridge": bridge,
        "inset_gray": inset_gray,
        "inset_olive": inset_olive,
        "hanging": hanging,
    }


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(20250337)
    colors = _resolve_colors()
    clusters = _build_clusters(rng)

    fig = plt.figure(figsize=(8.07, 7.27), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 90.09)
    ax.set_aspect("equal")
    ax.axis("off")

    # ------------------------------------------------------------------
    # 1. Delicate gray interaction links (drawn cleanly behind clusters)
    # ------------------------------------------------------------------
    left_island = np.vstack(
        [clusters["cluster_a"], clusters["cluster_b"], clusters["hub"], clusters["bridge"]]
    )
    trunk_left = clusters["main_trunk"][clusters["main_trunk"][:, 0] < 74.0]
    trunk_bottom = clusters["main_trunk"][clusters["main_trunk"][:, 1] < 57.0]
    trunk_right_lower = clusters["main_trunk"][
        (clusters["main_trunk"][:, 0] > 78.0) & (clusters["main_trunk"][:, 1] < 55.0)
    ]
    lower_all = np.vstack([clusters["core_state"], clusters["transition"]])
    lower_left = lower_all[lower_all[:, 0] < 74.0]
    lower_right_top = lower_all[(lower_all[:, 0] > 79.0) & (lower_all[:, 1] > 30.0)]
    lower_bottom = lower_all[lower_all[:, 1] < 29.0]

    segs_soft = []
    segs_mid = []
    # Main iconic fan from left island to upper-right trunk
    segs_soft.extend(_make_links(rng, left_island, trunk_left, 230))
    # Dense fan from left island across center to core/transition cluster
    segs_mid.extend(_make_links(rng, left_island, lower_left, 290))
    # Sparser fan from left island down to edge/anchor/aggregate
    segs_soft.extend(_make_links(rng, left_island, clusters["edge"], 42))
    segs_soft.extend(_make_links(rng, left_island, clusters["anchor"], 24))
    segs_soft.extend(_make_links(rng, left_island, clusters["aggregate"], 22))
    # Vertical bridge from trunk lower edge to core/transition & edge
    segs_soft.extend(_make_links(rng, trunk_bottom, lower_all, 180))
    segs_soft.extend(_make_links(rng, trunk_left, clusters["edge"], 65))
    # Graceful sweeping right-side bridge from trunk beak/neck to transition right edge
    segs_mid.extend(_make_links(rng, trunk_right_lower, lower_right_top, 175))
    # Bottom links from core/transition to edge, anchor, aggregate
    segs_soft.extend(_make_links(rng, lower_left, clusters["edge"], 65))
    segs_mid.extend(_make_links(rng, lower_bottom, clusters["anchor"], 70))
    segs_mid.extend(_make_links(rng, lower_bottom, clusters["aggregate"], 85))
    # Inter-pair delicate ties
    segs_soft.extend(_make_links(rng, clusters["anchor"], clusters["aggregate"], 28))
    segs_soft.extend(_make_links(rng, clusters["edge"], clusters["anchor"], 14))

    ax.add_collection(
        LineCollection(
            segs_soft,
            colors=colors["link_gray"],
            linewidths=0.28,
            alpha=0.14,
            zorder=1,
            capstyle="round",
        )
    )
    ax.add_collection(
        LineCollection(
            segs_mid,
            colors=colors["link_gray"],
            linewidths=0.30,
            alpha=0.20,
            zorder=1,
            capstyle="round",
        )
    )

    # ------------------------------------------------------------------
    # 2. Main clusters with luminous interiors & crisp thin dark rims
    # ------------------------------------------------------------------
    stroke_kw = dict(edgecolors=colors["stroke"], linewidths=0.22, rasterized=False)

    # Draw main trunk (bright luminous orange)
    mt = clusters["main_trunk"]
    ax.scatter(mt[:, 0], mt[:, 1], s=13.0, c=colors["main_trunk"], zorder=3, **stroke_kw)
    # Faint sprinkle of accent dots matching subtle overlap inside huge clusters
    spr_idx = rng.choice(len(mt), size=48, replace=False)
    ax.scatter(
        mt[spr_idx, 0],
        mt[spr_idx, 1],
        s=10.0,
        c=colors["transition"],
        alpha=0.72,
        zorder=3.2,
        edgecolors=colors["stroke"],
        linewidths=0.18,
    )

    # Draw mixed core + transition bean in shuffled order so mixing reads completely organic!
    lb_xy = np.vstack([clusters["transition"], clusters["core_state"]])
    lb_col = np.array(
        [colors["transition"]] * len(clusters["transition"])
        + [colors["core_state"]] * len(clusters["core_state"])
    )
    perm = rng.permutation(len(lb_xy))
    lb_xy = lb_xy[perm]
    lb_col = lb_col[perm]
    ax.scatter(lb_xy[:, 0], lb_xy[:, 1], s=12.0, c=lb_col, zorder=3, **stroke_kw)

    # Small bottom & left clusters
    for name, sz in [
        ("edge", 13.5),
        ("anchor", 12.8),
        ("aggregate", 12.8),
        ("cluster_a", 14.0),
        ("cluster_b", 14.0),
        ("hub", 14.5),
        ("bridge", 12.5),
    ]:
        pts = clusters[name]
        ax.scatter(pts[:, 0], pts[:, 1], s=sz, c=colors[name], zorder=3.5, **stroke_kw)

    # ------------------------------------------------------------------
    # 3. Bottom-left dashed inset box (Core state sub-network)
    # ------------------------------------------------------------------
    box = patches.Rectangle(
        (20.0, 6.8),
        23.5,
        23.2,
        fill=True,
        facecolor="#FFFFFF",
        edgecolor="#CDCDCD",
        linewidth=1.6,
        linestyle=(0, (3.8, 2.8)),
        zorder=2,
    )
    ax.add_patch(box)

    # Internal inset network lines (including the signature downward spiderweb!)
    inset_anchor = _sample_ring_scatter(rng, clusters["inset_gray"], (31.4, 18.0), 180)
    inset_segs = _make_links(rng, inset_anchor, clusters["inset_olive"], 120)
    inset_segs.extend(
        _make_links(
            rng,
            clusters["inset_gray"][clusters["inset_gray"][:, 1] < 17.5],
            clusters["hanging"],
            80,
        )
    )
    ax.add_collection(
        LineCollection(
            inset_segs,
            colors="#B4B4B4",
            linewidths=0.35,
            alpha=0.48,
            zorder=2.4,
            capstyle="round",
        )
    )
    # Gray interior cloud (dense, smooth, luminous light gray)
    ig = clusters["inset_gray"]
    ax.scatter(ig[:, 0], ig[:, 1], s=2.8, c=colors["inset_gray"], alpha=0.92, linewidths=0, zorder=2.8)
    # Delicate olive rim specks + hanging tip points
    io = clusters["inset_olive"]
    ax.scatter(
        io[:, 0],
        io[:, 1],
        s=2.2,
        c=colors["core_state"],
        edgecolors="#7C8244",
        linewidths=0.10,
        zorder=3.2,
    )

    # ------------------------------------------------------------------
    # 4. Crisp UMAP axis arrows (bottom-left outside dashed box)
    # ------------------------------------------------------------------
    arrow_color = "#777777"
    ax.annotate(
        "",
        xy=(25.5, 5.1),
        xytext=(16.1, 5.1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.28",
            color=arrow_color,
            lw=1.3,
        ),
        zorder=5,
    )
    ax.annotate(
        "",
        xy=(16.1, 14.5),
        xytext=(16.1, 5.1),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.28",
            color=arrow_color,
            lw=1.3,
        ),
        zorder=5,
    )
    ax.text(
        20.8,
        2.5,
        "UMAP1",
        ha="center",
        va="center",
        fontsize=12.8,
        color=arrow_color,
        zorder=5,
    )
    ax.text(
        13.5,
        9.8,
        "UMAP2",
        ha="center",
        va="center",
        rotation=90,
        fontsize=12.8,
        color=arrow_color,
        zorder=5,
    )

    # ------------------------------------------------------------------
    # 5. Editorial typography & clean Chinese desanitized cluster labels
    # ------------------------------------------------------------------
    # Panel letter "a"
    ax.text(
        5.0,
        84.8,
        "a",
        ha="left",
        va="center",
        fontsize=20,
        fontweight="bold",
        color="#111111",
        zorder=6,
    )
    # Main title
    ax.text(
        59.5,
        84.4,
        "节点类型 ($n = 18{,}986$)",
        ha="center",
        va="center",
        fontsize=15.0,
        color="#161616",
        zorder=6,
    )

    # Subtle smooth halo for labels sitting directly over dense stippled clusters
    halo_trunk = [pe.withStroke(linewidth=3.0, foreground=colors["main_trunk"], alpha=0.82)]
    halo_core = [pe.withStroke(linewidth=3.2, foreground="#F0F1DC", alpha=0.80)]
    halo_trans = [pe.withStroke(linewidth=3.2, foreground="#EEE1DC", alpha=0.78)]

    ax.text(
        72.6,
        66.2,
        "主干节点群",
        ha="center",
        va="center",
        fontsize=12.8,
        color="#111111",
        path_effects=halo_trunk,
        zorder=6,
    )
    ax.text(
        69.8,
        32.5,
        "核心态群",
        ha="center",
        va="center",
        fontsize=12.2,
        color="#111111",
        path_effects=halo_core,
        zorder=6,
    )
    ax.text(
        82.0,
        27.6,
        "过渡态群",
        ha="center",
        va="center",
        fontsize=12.2,
        color="#111111",
        path_effects=halo_trans,
        zorder=6,
    )

    # Labels in clean white space
    ax.text(54.8, 19.2, "边缘群", ha="center", va="center", fontsize=12.4, color="#161616", zorder=6)
    ax.text(59.6, 7.1, "锚点群", ha="center", va="center", fontsize=12.4, color="#161616", zorder=6)
    ax.text(76.8, 9.6, "聚合群", ha="center", va="center", fontsize=12.4, color="#161616", zorder=6)

    # Left island labels
    ax.text(23.1, 48.6, "簇A", ha="center", va="center", fontsize=12.2, color="#161616", zorder=6)
    ax.text(29.8, 49.6, "簇B", ha="center", va="center", fontsize=12.2, color="#161616", zorder=6)
    ax.text(26.3, 39.2, "中枢簇", ha="center", va="center", fontsize=12.2, color="#161616", zorder=6)
    ax.text(37.2, 43.7, "桥接簇", ha="center", va="center", fontsize=12.2, color="#161616", zorder=6)

    # Inset title
    ax.text(
        31.75,
        32.7,
        "核心态子群",
        ha="center",
        va="center",
        fontsize=13.8,
        color="#161616",
        zorder=6,
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00037.png"
    )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
