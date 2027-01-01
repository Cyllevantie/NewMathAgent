# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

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
    """Return exact reference clade colors or recolored palette when env overrides are set."""
    default_map = {
        "wine": "#8A1F53",
        "sand": "#D4C162",
        "green": "#0C7931",
        "skyblue": "#7CC5E6",
        "indigo": "#311F8B",
        "rose": "#CC6D7E",
        "trunk": "#000000",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.08, 0.92, 6)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in vals]
        trunk_hex = matplotlib.colors.to_hex(cmap(0.22))
        return {
            "wine": cols[0],
            "sand": cols[1],
            "green": cols[2],
            "skyblue": cols[3],
            "indigo": cols[4],
            "rose": cols[5],
            "trunk": trunk_hex,
        }

    if pal_name or custom_raw:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        return {
            "wine": pal[0],
            "sand": pal[1],
            "green": pal[2],
            "skyblue": pal[3],
            "indigo": pal[4],
            "rose": pal[5],
            "trunk": pal[0],
        }

    return default_map


def _build_node(color, radius, children=None):
    return {"color": color, "r": float(radius), "children": list(children or [])}


def _leaf(color, radius=1.0):
    return _build_node(color, radius, [])


def _make_random_clade(rng, color, n_leaves, r_root, r_tip=1.0, spread=0.06, leaf_jitter=0.0):
    """Build a realistic bifurcating dendrogram subtree with controlled depth."""
    if n_leaves <= 1:
        tip = r_tip - (rng.uniform(0.0, leaf_jitter) if leaf_jitter > 0 else 0.0)
        return _leaf(color, tip)
    if n_leaves == 2:
        t1 = r_tip - (rng.uniform(0.0, leaf_jitter) if leaf_jitter > 0 else 0.0)
        t2 = r_tip - (rng.uniform(0.0, leaf_jitter) if leaf_jitter > 0 else 0.0)
        return _build_node(color, r_root, [_leaf(color, t1), _leaf(color, t2)])

    # Natural unbalanced splits look authentic to Cell Systems hierarchical trees
    if n_leaves <= 4:
        k = int(rng.integers(1, n_leaves))
    else:
        k = int(np.clip(rng.normal(n_leaves * 0.48, n_leaves * 0.16), 1, n_leaves - 1))

    def next_r(sub_n):
        if sub_n == 1:
            return r_tip
        frac = 0.25 + 0.55 * (1.0 - sub_n / float(n_leaves))
        val = r_root + (r_tip - r_root) * np.clip(frac + rng.normal(0.0, spread), 0.12, 0.88)
        return float(np.clip(val, r_root + 0.035, r_tip - 0.035))

    left = _make_random_clade(rng, color, k, next_r(k), r_tip, spread, leaf_jitter)
    right = _make_random_clade(rng, color, n_leaves - k, next_r(n_leaves - k), r_tip, spread, leaf_jitter)
    return _build_node(color, r_root, [left, right])


def _build_reference_tree():
    """
    Construct a deterministic circular hierarchical clustering tree (~152 leaves)
    matching the exact angular distribution, color groups, nested inner backbone
    arcs, and upper-left calligraphic indentation of the reference figure.
    """
    rng = np.random.default_rng(781028)

    # Leaves are ordered counter-clockwise starting from angle 90 deg (12 o'clock) -> ...
    # We'll lay out angles CCW from theta_start = 89.0 deg through 449.0 deg.
    # Clade order around the circle going CCW (starting just left of 12 o'clock):
    #   [90..153 deg]  : Big indigo clade with deep inner arc & subtle notch near 126..148 deg
    #   [153..169 deg] : Sand clade (with tiny wine hint)
    #   [169..190 deg] : Long rays: sand / indigo / skyblue / sand / indigo / skyblue
    #   [190..213 deg] : Sand + dusty rose clades (lower-left)
    #   [213..225 deg] : Long parallel wine rays
    #   [225..266 deg] : Lush dense sand clade (bottom-left)
    #   [266..278 deg] : Wine small clade + skyblue twig (right at 6 o'clock)
    #   [278..304 deg] : Wine, sand, indigo, wine branched clades (bottom-right)
    #   [304..315 deg] : Skyblue small clade (around 5 o'clock)
    #   [315..330 deg] : Wine branched clade + green rays (lower-right)
    #   [330..356 deg] : Wine, rose, skyblue, green, wine, indigo (right-lower)
    #   [356..388 deg] : Sand, rose clade, green, wine, sand (3 o'clock to 2 o'clock)
    #   [388..410 deg] : Green, indigo pair, green, sand (upper-right)
    #   [410..441 deg] : Tall wine rays, skyblue ray, green ray (1 o'clock)
    #   [441..449 deg] : Sand small clade just right of 12 o'clock

    # 1. Indigo clade (top-left, 90..153 deg) with prominent inner arc and T-notch
    indigo_upper = _build_node(
        "indigo",
        0.78,
        [
            _make_random_clade(rng, "indigo", 5, 0.87, r_tip=1.00, spread=0.05),
            _make_random_clade(rng, "indigo", 5, 0.86, r_tip=1.00, spread=0.05),
            _make_random_clade(rng, "indigo", 4, 0.88, r_tip=0.99, spread=0.05),
        ],
    )
    indigo_mid = _build_node(
        "indigo",
        0.77,
        [
            _make_random_clade(rng, "indigo", 4, 0.86, r_tip=0.98, spread=0.04),
            _make_random_clade(rng, "indigo", 3, 0.84, r_tip=0.95, spread=0.04),
        ],
    )
    indigo_lower = _build_node(
        "indigo",
        0.64,
        [
            _make_random_clade(rng, "indigo", 3, 0.78, r_tip=0.92, spread=0.05),
            _make_random_clade(rng, "indigo", 4, 0.81, r_tip=0.99, spread=0.05),
        ],
    )
    # Main indigo subtree (note: slight radius dip on leaves near 125-146 deg done in layout)
    clade_indigo_main = _build_node("indigo", 0.56, [indigo_upper, indigo_mid, indigo_lower])

    # 2. Left sand clade just below indigo (153..169 deg)
    clade_left_sand = _build_node(
        "trunk",
        0.44,
        [
            _build_node("sand", 0.62, [
                _leaf("wine", 0.99),
                _build_node("sand", 0.72, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            ]),
            _make_random_clade(rng, "sand", 3, 0.60, r_tip=1.00),
        ],
    )

    clade_top_left_super = _build_node("trunk", 0.34, [clade_indigo_main, clade_left_sand])

    # 3. 9 o'clock rays (sand, indigo, skyblue, sand, indigo, rose)
    clade_9oc_upper = _build_node(
        "trunk",
        0.31,
        [
            _leaf("sand", 1.0),
            _leaf("indigo", 1.0),
            _leaf("sand", 1.0),
            _leaf("sand", 1.0),
        ],
    )
    clade_9oc_mid = _build_node(
        "trunk",
        0.58,
        [
            _build_node("skyblue", 0.66, [
                _leaf("skyblue", 1.0),
                _leaf("skyblue", 1.0),
            ]),
            _build_node("indigo", 0.80, [_leaf("indigo", 1.0), _leaf("indigo", 1.0)]),
        ],
    )
    clade_9oc_sand = _build_node(
        "sand",
        0.50,
        [
            _make_random_clade(rng, "sand", 4, 0.72, r_tip=1.0),
            _build_node("rose", 0.72, [
                _leaf("rose", 1.0),
                _build_node("rose", 0.90, [_leaf("rose", 1.0), _leaf("rose", 1.0)]),
            ]),
        ],
    )
    clade_9oc = _build_node(
        "trunk",
        0.24,
        [
            clade_9oc_upper,
            _build_node("trunk", 0.42, [
                clade_9oc_mid,
                _build_node("trunk", 0.48, [
                    clade_9oc_sand,
                    _make_random_clade(rng, "sand", 3, 0.66, r_tip=1.0),
                ]),
            ]),
        ],
    )

    # 4. Lower-left long wine rays + big lush bottom-left sand clade
    clade_ll_wine = _build_node(
        "wine",
        0.36,
        [
            _build_node("wine", 0.44, [_leaf("wine", 1.0), _leaf("wine", 1.0)]),
            _build_node("wine", 0.48, [_leaf("wine", 1.0), _leaf("wine", 1.0)]),
            _leaf("wine", 1.0),
        ],
    )
    clade_ll_sand = _build_node(
        "sand",
        0.39,
        [
            _build_node("sand", 0.49, [
                _make_random_clade(rng, "sand", 4, 0.62, r_tip=1.0),
                _make_random_clade(rng, "sand", 5, 0.58, r_tip=1.0),
            ]),
            _build_node("sand", 0.51, [
                _make_random_clade(rng, "sand", 5, 0.65, r_tip=1.0),
                _make_random_clade(rng, "sand", 6, 0.63, r_tip=1.0),
            ]),
            _make_random_clade(rng, "sand", 4, 0.68, r_tip=1.0),
        ],
    )
    clade_ll = _build_node("trunk", 0.27, [clade_ll_wine, clade_ll_sand])

    # 5. Bottom (6 o'clock) wine + skyblue + sand + indigo + wine
    clade_bot_center = _build_node(
        "trunk",
        0.36,
        [
            _build_node("wine", 0.58, [
                _make_random_clade(rng, "wine", 3, 0.80, r_tip=1.0),
                _make_random_clade(rng, "wine", 3, 0.83, r_tip=1.0),
            ]),
            _leaf("skyblue", 1.0),
        ],
    )
    clade_bot_right_a = _build_node(
        "trunk",
        0.39,
        [
            _build_node("sand", 0.52, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            _leaf("indigo", 1.0),
            _build_node("sand", 0.60, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            _make_random_clade(rng, "wine", 5, 0.54, r_tip=1.0),
            _make_random_clade(rng, "wine", 4, 0.61, r_tip=1.0),
        ],
    )
    clade_bot_right_b = _build_node(
        "trunk",
        0.35,
        [
            _build_node("skyblue", 0.66, [
                _leaf("skyblue", 1.0),
                _make_random_clade(rng, "skyblue", 4, 0.78, r_tip=1.0),
            ]),
            _build_node("trunk", 0.48, [
                _build_node("green", 0.56, [_leaf("green", 1.0), _leaf("green", 1.0)]),
                _leaf("green", 1.0),
            ]),
            _build_node("wine", 0.49, [
                _make_random_clade(rng, "wine", 4, 0.74, r_tip=1.0),
                _make_random_clade(rng, "wine", 3, 0.72, r_tip=1.0),
            ]),
        ],
    )
    clade_bottom = _build_node(
        "trunk",
        0.22,
        [
            clade_bot_center,
            _build_node("trunk", 0.31, [clade_bot_right_a, clade_bot_right_b]),
        ],
    )

    # 6. Lower-right (3:30 to 4:30)
    clade_lr = _build_node(
        "trunk",
        0.28,
        [
            _build_node("wine", 0.41, [_leaf("wine", 1.0), _leaf("green", 1.0)]),
            _build_node("trunk", 0.38, [
                _build_node("rose", 0.52, [_leaf("rose", 1.0), _leaf("wine", 1.0)]),
                _build_node("wine", 0.49, [_leaf("wine", 1.0), _leaf("wine", 1.0)]),
            ]),
            _build_node("trunk", 0.43, [
                _build_node("skyblue", 0.62, [_leaf("skyblue", 1.0), _leaf("skyblue", 1.0)]),
                _build_node("green", 0.56, [_leaf("green", 1.0), _leaf("wine", 1.0)]),
            ]),
        ],
    )

    # 7. Right (2:00 to 3:30): sand, indigo, wine, rose clade, green, sand
    clade_right = _build_node(
        "trunk",
        0.34,
        [
            _build_node("trunk", 0.47, [
                _leaf("indigo", 1.0),
                _build_node("sand", 0.64, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            ]),
            _build_node("trunk", 0.45, [
                _build_node("wine", 0.56, [_leaf("wine", 1.0), _leaf("wine", 1.0)]),
                _build_node("green", 0.58, [_leaf("green", 1.0), _leaf("green", 1.0)]),
                _build_node("rose", 0.54, [
                    _make_random_clade(rng, "rose", 4, 0.72, r_tip=1.0),
                    _leaf("rose", 1.0),
                ]),
                _build_node("sand", 0.56, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            ]),
        ],
    )

    # 8. Upper-right (1:00 to 2:00): indigo, green, sand, green rays, wine cluster
    clade_ur = _build_node(
        "trunk",
        0.26,
        [
            _build_node("trunk", 0.44, [
                _leaf("wine", 1.0),
                _build_node("indigo", 0.52, [_leaf("indigo", 1.0), _leaf("indigo", 1.0)]),
                _leaf("sand", 1.0),
                _build_node("green", 0.50, [
                    _leaf("green", 1.0),
                    _build_node("green", 0.68, [_leaf("green", 1.0), _leaf("green", 1.0)]),
                ]),
                _leaf("sand", 1.0),
            ]),
            _build_node("wine", 0.36, [
                _make_random_clade(rng, "wine", 4, 0.48, r_tip=1.0),
                _make_random_clade(rng, "wine", 4, 0.51, r_tip=1.0),
                _build_node("wine", 0.44, [_leaf("wine", 1.0), _leaf("wine", 1.0)]),
                _leaf("skyblue", 1.0),
                _make_random_clade(rng, "wine", 3, 0.54, r_tip=1.0),
            ]),
        ],
    )

    # 9. Top (12:00 to 12:30): green + small sand clade
    clade_top = _build_node(
        "trunk",
        0.31,
        [
            _leaf("green", 1.0),
            _build_node("sand", 0.48, [
                _leaf("sand", 1.0),
                _build_node("sand", 0.74, [_leaf("sand", 1.0), _leaf("sand", 1.0)]),
            ]),
        ],
    )

    # Combine into the full rooted tree with nested concentric inner black arcs
    sub_east = _build_node("trunk", 0.16, [clade_lr, clade_right, clade_ur, clade_top])
    sub_south = _build_node("trunk", 0.13, [clade_ll, clade_bottom, sub_east])
    sub_west = _build_node("trunk", 0.11, [clade_9oc, sub_south])
    root = _build_node("trunk", 0.085, [clade_top_left_super, sub_west])
    return root


def _assign_angles(node, leaves):
    if not node["children"]:
        leaves.append(node)
    else:
        for ch in node["children"]:
            _assign_angles(ch, leaves)


def _compute_geometry(node):
    if not node["children"]:
        return node["theta"]
    child_thetas = [_compute_geometry(ch) for ch in node["children"]]
    node["theta"] = 0.5 * (min(child_thetas) + max(child_thetas))
    node["theta_min"] = min(child_thetas)
    node["theta_max"] = max(child_thetas)
    return node["theta"]


def _collect_segments(node, parent_r, cx, cy, R, palette, segs, colors, widths, is_root=False):
    th = np.deg2rad(node["theta"])
    r_node = node["r"] * R
    col = palette.get(node["color"], palette["trunk"])
    lw = 1.65 if node["color"] != "trunk" else 1.80

    # Radial stem from parent radius to this node radius
    if not is_root:
        rp = parent_r * R
        x0, y0 = cx + rp * np.cos(th), cy + rp * np.sin(th)
        x1, y1 = cx + r_node * np.cos(th), cy + r_node * np.sin(th)
        segs.append([(x0, y0), (x1, y1)])
        colors.append(col)
        widths.append(lw)

    # Circular arc spanning children at this node's radius
    if node["children"]:
        tmin = node["theta_min"]
        tmax = node["theta_max"]
        n_pts = max(8, int(np.ceil((tmax - tmin) / 0.45)))
        ang = np.deg2rad(np.linspace(tmin, tmax, n_pts))
        xs = cx + r_node * np.cos(ang)
        ys = cy + r_node * np.sin(ang)
        arc_pts = np.column_stack([xs, ys])
        # Use trunk color for arcs uniting different child colors
        child_cols = {ch["color"] for ch in node["children"]}
        arc_color_key = node["color"] if (len(child_cols) == 1 and node["color"] in child_cols) else node["color"]
        segs.append(arc_pts)
        colors.append(palette.get(arc_color_key, palette["trunk"]))
        widths.append(1.80 if arc_color_key == "trunk" else 1.70)

        for ch in node["children"]:
            _collect_segments(ch, node["r"], cx, cy, R, palette, segs, colors, widths, is_root=False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    W, H = 967.0, 916.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Invisible corner anchors lock exact canvas aspect ratio under bbox_inches="tight"
    ax.plot([0.5, W - 0.5], [0.5, H - 0.5], linestyle="none", marker="o", markersize=0.5, color="#FFFFFF", alpha=0.01)

    palette = _resolve_colors()

    # Exact tree center and outer radius matching reference (in bottom-up plot coordinates)
    cx, cy = 522.0, 442.5
    R = 400.0

    root = _build_reference_tree()
    leaves = []
    _assign_angles(root, leaves)

    # Slight natural opening near 138 deg matching the original's upper-left contour
    angles = np.linspace(90.5, 447.5, len(leaves))
    for lf, ang in zip(leaves, angles):
        lf["theta"] = float(ang)
        if lf["color"] == "indigo" and 122.0 <= ang <= 152.0:
            dip = np.exp(-((ang - 137.0) / 10.5) ** 2)
            lf["r"] = float(min(lf["r"], 0.995 - 0.055 * dip))

    _compute_geometry(root)

    segs = []
    cols = []
    lws = []
    _collect_segments(root, 0.0, cx, cy, R, palette, segs, cols, lws, is_root=True)

    # Classic diagonal root stub pointing from the center (cx, cy) to the inner ring at ~135 deg
    r_stub = root["r"] * R
    th_stub = np.deg2rad(135.0)
    segs.append([(cx, cy), (cx + r_stub * np.cos(th_stub), cy + r_stub * np.sin(th_stub))])
    cols.append(palette["trunk"])
    lws.append(2.05)

    # Ensure root arc sweeps cleanly from the stub around the bottom to the rightmost backbone
    root_th_min = root["theta_min"]
    if 135.0 < root_th_min:
        ang_bridge = np.deg2rad(np.linspace(135.0, root_th_min, 20))
        segs.append(np.column_stack([cx + r_stub * np.cos(ang_bridge), cy + r_stub * np.sin(ang_bridge)]))
        cols.append(palette["trunk"])
        lws.append(2.05)
    # Match the original's fuller bottom-right inner ring contour
    ang_inner = np.deg2rad(np.linspace(root_th_min, 315.0, 28))
    segs.append(np.column_stack([cx + r_stub * np.cos(ang_inner), cy + r_stub * np.sin(ang_inner)]))
    cols.append(palette["trunk"])
    lws.append(2.05)

    lc = LineCollection(segs, colors=cols, linewidths=lws, capstyle="butt", joinstyle="round", antialiased=True)
    ax.add_collection(lc)

    # Labels (domain-desensitized & localized cleanly)
    # 1. Panel letter 'F' (top-left)
    ax.text(
        56.0, 852.0, "F",
        fontsize=44, fontweight="bold", color="#000000",
        ha="center", va="center", family="sans-serif",
    )

    # 2. Calligraphic tree symbol T (upper-left corner framing the indigo clade)
    txt_t = ax.text(
        204.0, 766.0, r"$\mathcal{T}$",
        fontsize=88, fontweight="bold", color="#000000",
        ha="center", va="center",
    )
    txt_t.set_path_effects([pe.withStroke(linewidth=4.2, foreground="#000000")])

    # 3. Left vertical group label (original: CP28 -> localized: 簇群28)
    ax.text(
        72.0, 476.0, "簇群28",
        fontsize=26, fontweight="normal", color="#000000",
        ha="center", va="center", rotation=90,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
