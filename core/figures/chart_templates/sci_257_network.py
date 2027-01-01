import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb: np.ndarray) -> str:
    c = np.clip(np.round(rgb * 255.0), 0, 255).astype(int)
    return f"#{c[0]:02X}{c[1]:02X}{c[2]:02X}"


def _tint(hex_color: str, factor: float = 0.62) -> str:
    rgb = _hex_to_rgb(hex_color)
    return _rgb_to_hex(rgb * (1.0 - factor) + np.ones(3) * factor)


def _shade(hex_color: str, factor: float = 0.35) -> str:
    rgb = _hex_to_rgb(hex_color)
    return _rgb_to_hex(rgb * (1.0 - factor))


def _resolve_colors():
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = has_discrete or bool(cmap_name)

    if not recolor:
        return {
            "recolor": False,
            "hub": {
                "hbc_a": "#DD9028",
                "hbc_b": "#F4D8B3",
                "ctb_b": "#C5E4F6",
                "ctb_a": "#5AB4E6",
                "bulk": "#828282",
                "stb_a": "#019E73",
                "stb_b": "#A7DDCF",
            },
            "highlight": {
                "hbc": "#DD9028",
                "ctb": "#5AB4E6",
                "stb": "#019E73",
            },
            "leaf_default": "#0A0A0A",
            "leaf_edge": "#FFFFFF",
            "edge_color": "#969696",
            "edge_alpha": 0.86,
            "edge_lw": 0.72,
            "hub_edge": "#FFFFFF",
            "label_color": "#111111",
        }

    if has_discrete:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.append("#666666")
        c_hbc, c_ctb, c_stb, c_bulk = pal[0], pal[1], pal[2], pal[3]
    else:
        cmap = plt.get_cmap(cmap_name)
        c_hbc = _rgb_to_hex(np.array(cmap(0.15)[:3]))
        c_ctb = _rgb_to_hex(np.array(cmap(0.45)[:3]))
        c_stb = _rgb_to_hex(np.array(cmap(0.75)[:3]))
        c_bulk = _rgb_to_hex(np.array(cmap(0.92)[:3]))

    return {
        "recolor": True,
        "hub": {
            "hbc_a": c_hbc,
            "hbc_b": _tint(c_hbc, 0.52),
            "ctb_b": _tint(c_ctb, 0.52),
            "ctb_a": c_ctb,
            "bulk": c_bulk,
            "stb_a": c_stb,
            "stb_b": _tint(c_stb, 0.52),
        },
        "highlight": {
            "hbc": c_hbc,
            "ctb": c_ctb,
            "stb": c_stb,
        },
        "leaf_default": _shade(c_bulk, 0.15),
        "leaf_edge": "#FFFFFF",
        "edge_color": _tint(c_ctb, 0.35),
        "edge_alpha": 0.80,
        "edge_lw": 0.78,
        "hub_edge": "#FFFFFF",
        "label_color": "#111111",
    }


def _gen_fan_nodes(cx, cy, bands, rng, jitter_r=1.6, jitter_a=0.025):
    """Generate staggered concentric arc bands of leaf nodes around (cx, cy).
    Each band is (deg_start, deg_end, count, radius).
    """
    pts = []
    for d0, d1, n, rad in bands:
        angles = np.linspace(np.deg2rad(d0), np.deg2rad(d1), n)
        for a in angles:
            aa = a + rng.uniform(-jitter_a, jitter_a)
            rr = rad + rng.uniform(-jitter_r, jitter_r)
            pts.append((cx + rr * np.cos(aa), cy + rr * np.sin(aa)))
    return pts


def _gen_cluster_nodes(cx, cy, offsets, jitter=0.0, rng=None):
    pts = []
    for dx, dy in offsets:
        if rng is not None and jitter > 0:
            dx += rng.uniform(-jitter, jitter)
            dy += rng.uniform(-jitter, jitter)
        pts.append((cx + dx, cy + dy))
    return pts


def build_figure():
    W, H = 799.0, 548.0
    rng = np.random.default_rng(20257)
    colors = _resolve_colors()

    # Exact hub positions measured from reference (y flipped upward)
    hubs = {
        "hbc_a": (136.0, 395.0, 20.0, "模态A-簇1", (194.0, 410.0)),
        "hbc_b": (135.0, 218.0, 20.0, "模态B-簇1", (134.0, 250.0)),
        "ctb_b": (387.0, 394.0, 20.0, "模态B-簇2", (387.0, 355.0)),
        "ctb_a": (648.0, 382.0, 20.0, "模态A-簇2", (628.0, 415.0)),
        "bulk":  (353.0, 261.0, 20.0, "全局聚合",  (345.0, 296.0)),
        "stb_a": (518.0, 174.0, 20.0, "模态A-簇3", (515.0, 207.0)),
        "stb_b": (668.0, 229.0, 20.0, "模态B-簇3", (662.0, 263.0)),
    }

    # Leaf fans around each hub: (deg_start, deg_end, count, radius)
    fan_specs = {
        "hbc_a": [
            (24, 326, 44, 62.0),
            (68, 286, 35, 68.0),
            (116, 250, 16, 73.5),
        ],
        "hbc_b": [
            (142, 296, 25, 62.0),
            (150, 292, 24, 68.0),
            (162, 280, 18, 74.0),
            (182, 262, 8, 79.5),
        ],
        "ctb_b": [
            (-16, 216, 35, 60.5),
            (-10, 208, 32, 66.5),
            (18, 178, 19, 72.5),
        ],
        "ctb_a": [
            (-76, 102, 27, 62.0),
            (-68, 96, 25, 68.0),
            (-54, 82, 19, 74.0),
            (-36, 56, 8, 79.5),
        ],
        "bulk": [
            (196, 388, 27, 56.0),
            (204, 330, 19, 62.0),
            (218, 312, 14, 68.0),
        ],
        "stb_a": [
            (226, 322, 19, 64.0),
            (228, 320, 19, 70.0),
            (234, 316, 17, 76.0),
            (244, 304, 12, 81.5),
        ],
        "stb_b": [
            (-92, 32, 21, 62.5),
            (-86, 26, 20, 68.5),
            (-76, 18, 17, 74.5),
            (-56, 4, 9, 80.0),
        ],
    }

    # Generate fan nodes and edges; track colored highlight indices
    fan_highlights = {
        "hbc_a": [(102.0, 68.0, "hbc")],
        "hbc_b": [(252.0, 62.0, "hbc")],
        "ctb_b": [(18.0, 60.5, "ctb"), (2.0, 66.5, "ctb")],
        "ctb_a": [(14.0, 74.0, "ctb")],
    }

    all_edges = []       # ((x1, y1), (x2, y2), hub_key)
    all_nodes = []       # (x, y, fill_hex, is_highlight, hub_key)

    for hk, (hx, hy, _, _, _) in hubs.items():
        pts = _gen_fan_nodes(hx, hy, fan_specs[hk], rng, jitter_r=1.0, jitter_a=0.016)
        for px, py in pts:
            all_edges.append(((hx, hy), (px, py), hk))
            nc = colors["hub"][hk] if colors["recolor"] else colors["leaf_default"]
            all_nodes.append((px, py, nc, False, hk))
        # Add colored highlight dots on outer/inner fans
        for deg, rad, hgrp in fan_highlights.get(hk, []):
            a = np.deg2rad(deg)
            px = hx + rad * np.cos(a)
            py = hy + rad * np.sin(a)
            all_edges.append(((hx, hy), (px, py), hk))
            all_nodes.append((px, py, colors["highlight"][hgrp], True, hk))

    # Dense bridge clusters shared between hubs
    # Each entry: (center_x, center_y, list of (dx, dy, highlight_group_or_None), connected_hubs)
    bridge_clusters = [
        # HBC_A <-> HBC_B (vertical-ish tilted bridge on left)
        (
            118.0, 307.0,
            [
                (-11, 6, None), (-6, 3, None), (-1, 1, None), (4, -2, None), (9, -5, None),
                (-8, 10, None), (-3, 7, "hbc"), (2, 4, None), (7, 0, "hbc"), (11, -3, "hbc"),
                (-4, -1, None), (1, -5, None),
            ],
            ["hbc_a", "hbc_b"],
        ),
        # CTB_B <-> CTB_A (top-right tilted bridge)
        (
            534.0, 439.0,
            [
                (-7, -7, None), (-3, -3, None), (1, 1, None), (5, 5, None), (8, 9, None),
                (-5, -1, None), (0, 6, None), (3, -3, None), (-2, 4, None), (6, 1, None),
                (-8, -11, None), (9, 4, None),
            ],
            ["ctb_b", "ctb_a"],
        ),
        # BULK <-> STB_B (middle-right upper bridge)
        (
            533.0, 282.0,
            [
                (-5, -6, None), (-1, -2, None), (3, 2, None), (7, 6, None),
                (-3, 1, None), (1, 6, None), (5, -2, None), (-6, -1, None), (2, -5, None),
            ],
            ["bulk", "stb_b"],
        ),
        # BULK <-> STB_A <-> STB_B (3-way bridge right-middle-lower)
        (
            530.0, 240.0,
            [
                (-8, -3, None), (-3, 1, None), (2, 5, None), (7, 9, "stb"),
                (-5, 4, None), (0, -3, None), (4, 1, None), (6, -4, None),
                (-7, -8, "stb"), (-2, -7, None), (2, -8, None), (-10, 1, "stb"),
            ],
            ["bulk", "stb_a", "stb_b"],
        ),
        # STB_A <-> STB_B (lower-right diagonal bridge)
        (
            608.0, 198.0,
            [
                (-8, 8, None), (-4, 4, None), (0, 0, None), (4, -4, None), (8, -8, None),
                (-5, 10, None), (2, 3, None), (-1, -5, None), (5, -10, "stb"),
            ],
            ["stb_a", "stb_b"],
        ),
        # BULK <-> STB_A (small lower-middle bridge)
        (
            416.0, 190.0,
            [
                (-7, -3, None), (-2, -2, None), (4, 2, None), (6, -2, None), (0, 4, "stb"),
            ],
            ["bulk", "stb_a"],
        ),
    ]

    for cx, cy, pts, hks in bridge_clusters:
        for dx, dy, hgrp in pts:
            px, py = cx + dx, cy + dy
            for hk in hks:
                hx, hy, _, _, _ = hubs[hk]
                all_edges.append(((hx, hy), (px, py), hk))
            if hgrp is not None:
                all_nodes.append((px, py, colors["highlight"][hgrp], True, hks[0]))
            else:
                nc = _shade(colors["hub"][hks[0]], 0.22) if colors["recolor"] else colors["leaf_default"]
                all_nodes.append((px, py, nc, False, hks[0]))

    # Sparse central shared nodes matching the exact network topology
    sparse_nodes = [
        (239.0, 391.0, None,  ["hbc_a", "ctb_b"]),
        (260.0, 344.0, None,  ["hbc_a", "bulk", "ctb_b"]),
        (364.0, 330.0, None,  ["ctb_b", "bulk"]),
        (402.0, 319.0, "ctb", ["ctb_b", "bulk", "ctb_a"]),
        (380.0, 304.0, None,  ["ctb_b", "bulk"]),
        (486.0, 314.0, None,  ["bulk", "ctb_a"]),
        (488.0, 308.0, None,  ["bulk", "ctb_a"]),
        (582.0, 326.0, None,  ["bulk", "ctb_a", "stb_a", "stb_b"]),
        (585.0, 331.0, "stb", ["ctb_a", "stb_a", "stb_b"]),
        (295.0, 290.0, None,  ["hbc_a", "bulk"]),
        (238.0, 274.0, None,  ["hbc_a", "bulk"]),
        (174.0, 274.0, None,  ["hbc_a", "hbc_b", "bulk"]),
        (249.0, 232.0, None,  ["hbc_b", "bulk"]),
    ]

    for px, py, hgrp, hks in sparse_nodes:
        for hk in hks:
            hx, hy, _, _, _ = hubs[hk]
            all_edges.append(((hx, hy), (px, py), hk))
        if hgrp is not None:
            all_nodes.append((px, py, colors["highlight"][hgrp], True, hks[0]))
        else:
            nc = _shade(colors["hub"][hks[0]], 0.25) if colors["recolor"] else colors["leaf_default"]
            all_nodes.append((px, py, nc, False, hks[0]))

    # Build figure with exact pixel-matched coordinate aspect
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Anchor full exact bounds so bbox_inches="tight" preserves 799:548 aspect ratio
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # 1. Draw all edges
    if colors["recolor"]:
        for (x1, y1), (x2, y2), hk in all_edges:
            ec = _tint(colors["hub"][hk], 0.35)
            ax.plot([x1, x2], [y1, y2], color=ec, lw=colors["edge_lw"], alpha=colors["edge_alpha"], solid_capstyle="round", zorder=1)
    else:
        for (x1, y1), (x2, y2), _ in all_edges:
            ax.plot([x1, x2], [y1, y2], color=colors["edge_color"], lw=colors["edge_lw"], alpha=colors["edge_alpha"], solid_capstyle="round", zorder=1)

    # 2. Draw standard leaf/bridge nodes
    std_nodes = [n for n in all_nodes if not n[3]]
    if std_nodes:
        xs = np.array([n[0] for n in std_nodes])
        ys = np.array([n[1] for n in std_nodes])
        cs = [n[2] for n in std_nodes]
        ax.scatter(
            xs, ys,
            s=33.0,
            c=cs,
            edgecolors=colors["leaf_edge"],
            linewidths=0.32,
            zorder=3,
        )

    # 3. Draw colored highlight nodes
    hi_nodes = [n for n in all_nodes if n[3]]
    if hi_nodes:
        xs = np.array([n[0] for n in hi_nodes])
        ys = np.array([n[1] for n in hi_nodes])
        cs = [n[2] for n in hi_nodes]
        ax.scatter(
            xs, ys,
            s=36.0,
            c=cs,
            edgecolors="#111111",
            linewidths=0.72,
            zorder=3.6,
        )

    # 4. Draw 7 hub circles with crisp white border halo
    for hk, (hx, hy, rad, _, _) in hubs.items():
        ax.add_patch(
            Circle(
                (hx, hy), rad,
                facecolor=colors["hub"][hk],
                edgecolor=colors["hub_edge"],
                linewidth=1.6,
                zorder=4,
            )
        )

    # 5. Draw hub labels with crisp white halo stroke
    halo = [pe.withStroke(linewidth=3.2, foreground="#FFFFFF")]
    for hk, (_, _, _, label, (lx, ly)) in hubs.items():
        txt = ax.text(
            lx, ly, label,
            ha="center", va="center",
            fontsize=13.5,
            fontweight="normal",
            color=colors["label_color"],
            zorder=5,
        )
        txt.set_path_effects(halo)

    # 6. Panel label "g" (omit stray "i" cropped from next subplot in reference)
    ax.text(
        48.0, 492.0, "g",
        ha="center", va="center",
        fontsize=21.0,
        fontweight="bold",
        color="#000000",
        zorder=5,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
