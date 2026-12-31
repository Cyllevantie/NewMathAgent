# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D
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
    """Return color palette dictionary honoring NMA_FIG_* environment overrides."""
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_hi1 = matplotlib.colors.to_hex(cmap(0.78))
        c_hi2 = matplotlib.colors.to_hex(cmap(0.95))
        c_star = matplotlib.colors.to_hex(cmap(0.22))
        c_bar_dark = matplotlib.colors.to_hex(cmap(0.32))
        c_bar_light = matplotlib.colors.to_hex(cmap(0.62))
        c_band_in = matplotlib.colors.to_hex(cmap(0.45))
        c_band_out = matplotlib.colors.to_hex(cmap(0.18))
        c_branch = "#232323"
    elif has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        c_hi1 = pal[0]
        c_hi2 = pal[1]
        c_star = pal[2 % len(pal)]
        c_bar_dark = pal[3 % len(pal)]
        # Lighten c_bar_light cleanly for alternating contrast
        rgb_dl = np.array(matplotlib.colors.to_rgb(pal[4 % len(pal)]))
        c_bar_light = matplotlib.colors.to_hex(np.clip(rgb_dl * 0.55 + 0.45, 0, 1))
        rgb_b = np.array(matplotlib.colors.to_rgb(pal[0]))
        c_band_out = pal[0]
        c_band_in = matplotlib.colors.to_hex(np.clip(rgb_b * 0.50 + 0.50, 0, 1))
        c_branch = "#222222"
    else:
        c_hi1 = "#F2B52C"       # amber (lineage/node with rearrangements)
        c_hi2 = "#EE5B24"       # vermilion (complex rearrangements)
        c_star = "#8A47A1"      # purple asterisk (ancient fusion event)
        c_bar_dark = "#646464"  # dark gray bars
        c_bar_light = "#B0B0B0" # light gray bars
        c_band_in = "#B9A3CC"   # light purple outer-inner band
        c_band_out = "#8563A6"  # dark purple far-right band
        c_branch = "#222222"

    return {
        "branch": c_branch,
        "hi1": c_hi1,
        "hi2": c_hi2,
        "star": c_star,
        "bar_dark": c_bar_dark,
        "bar_light": c_bar_light,
        "band_in": c_band_in,
        "band_out": c_band_out,
        "label_dark": "#4A4A4A",
        "label_light": "#8E8E8E",
        "text": "#1E1E1E",
    }


# Bottom-to-top group definitions:
# (name, side, shade, n_rows, supergroup, metric_b_mean, metric_c_mean, metric_c_std)
# side: "left" (panel b right margin, light) or "right" (panel c interior, dark)
_GROUPS = [
    ("子簇 P1", "left",  "light", 2,  "大类 P", 30.0, 480,  110),
    ("子簇 O1", "right", "dark",  3,  "大类 O", 30.0, 510,  130),
    ("子簇 N1", "left",  "light", 3,  "大类 N", 30.8, 430,  90),
    ("子簇 N2", "right", "dark",  3,  "大类 N", 30.6, 520,  160),
    ("子簇 M1", "left",  "light", 9,  "大类 M", 28.4, 590,  130),
    ("子簇 L1", "right", "dark",  3,  "大类 L", 30.5, 490,  90),
    ("子簇 K1", "left",  "light", 4,  "大类 K", 30.1, 470,  110),
    ("子簇 J1", "right", "dark",  3,  "大类 J", 30.5, 450,  100),
    ("子簇 I1", "left",  "light", 3,  "大类 I", 30.4, 420,  90),
    ("子簇 H1", "right", "dark",  3,  "大类 H", 30.6, 560,  140),
    ("子簇 G2", "left",  "light", 3,  "大类 G", 30.3, 470,  95),
    ("子簇 G1", "right", "dark",  3,  "大类 G", 30.8, 440,  95),
    ("子簇 F5", "left",  "light", 4,  "大类 F", 30.1, 360,  75),
    ("子簇 F4", "right", "dark",  6,  "大类 F", 29.8, 430,  95),
    ("子簇 F3", "left",  "light", 11, "大类 F", 29.0, 380,  75),
    ("子簇 F2", "right", "dark",  21, "大类 F", 25.2, 460,  90),
    ("子簇 F1", "left",  "light", 22, "大类 F", 30.2, 430,  80),
    ("子簇 E2", "right", "dark",  6,  "大类 E", 30.6, 540,  130),
    ("子簇 E1", "left",  "light", 8,  "大类 E", 30.4, 510,  125),
    ("子簇 D1", "right", "dark",  3,  "大类 D", 30.5, 440,  95),
    ("子簇 C2", "left",  "light", 3,  "大类 C", 30.1, 460,  100),
    ("子簇 C3", "right", "dark",  3,  "大类 C", 30.5, 470,  105),
    ("子簇 C1", "left",  "light", 8,  "大类 C", 29.4, 480,  100),
    ("子簇 B1", "right", "dark",  18, "大类 B", 30.2, 520,  120),
    ("子簇 A4", "left",  "light", 6,  "大类 A", 30.5, 620,  160),
    ("子簇 A3", "right", "dark",  5,  "大类 A", 30.4, 440,  95),
    ("子簇 A2", "left",  "light", 13, "大类 A", 29.6, 610,  190),
    ("子簇 A1", "right", "dark",  44, "大类 A", 31.0, 615,  140),
]


def _build_cladogram(rng, y_lo, y_hi, x_root, x_tip_target, state_mode="none",
                     highlight_frac=0.0, complex_frac=0.0, depth_bias=0.0):
    """Generate a realistic binary tree spanning leaves [y_lo, y_hi] (integer indices)."""
    nodes = {}  # id -> dict
    edges = []  # (parent_id, child_id, x0, x1, y0, y1, state)
    marked_nodes = []  # (x, y, state)
    counter = [0]

    def new_id():
        cid = counter[0]
        counter[0] += 1
        return cid

    def build_rec(ys, x_start, x_end, force_state=None):
        nid = new_id()
        if len(ys) == 1:
            y = float(ys[0])
            st = force_state if force_state is not None else 0
            nodes[nid] = {"x": x_end, "y": y, "leaf": True, "state": st}
            return nid

        # Choose split point roughly balanced with mild asymmetry
        n = len(ys)
        if n <= 3:
            split = 1 if rng.random() < 0.55 else n - 1
        else:
            frac = np.clip(rng.normal(0.47, 0.16), 0.22, 0.78)
            split = int(round(n * frac))
            split = max(1, min(n - 1, split))

        ys_l = ys[:split]
        ys_r = ys[split:]

        span = max(0.012, x_end - x_start)
        if depth_bias > 0:
            step = span * rng.uniform(0.18, 0.44)
        else:
            step = span * rng.uniform(0.12, 0.38)
        x_here = x_start + step
        if x_here >= x_end - 0.015:
            x_here = x_start + 0.35 * span

        st_self = force_state if force_state is not None else 0
        st_l = st_self
        st_r = st_self

        if state_mode != "none" and st_self == 0:
            r = rng.random()
            if r < complex_frac and len(ys) <= 10:
                st_l = 2 if rng.random() < 0.65 else 0
                st_r = 2 if rng.random() < 0.45 else st_l
                if st_l == 2 or st_r == 2:
                    marked_nodes.append((nid, 2))
            elif r < highlight_frac and len(ys) <= 16:
                st_branch = 1
                if rng.random() < 0.55:
                    st_l = st_branch
                if rng.random() < 0.55:
                    st_r = st_branch
                if st_l == 1 and st_r == 1 and len(ys) >= 3 and rng.random() < 0.45:
                    marked_nodes.append((nid, 1))

        # Subtle individual branch-length variation for leaves
        x_end_l = x_end + rng.uniform(-0.025, 0.028) if len(ys_l) == 1 else x_end
        x_end_r = x_end + rng.uniform(-0.025, 0.028) if len(ys_r) == 1 else x_end

        cl = build_rec(ys_l, x_here, x_end_l, force_state=st_l)
        cr = build_rec(ys_r, x_here, x_end_r, force_state=st_r)

        y_l = nodes[cl]["y"]
        y_r = nodes[cr]["y"]
        y_mid = 0.5 * (y_l + y_r)
        nodes[nid] = {"x": x_here, "y": y_mid, "leaf": False, "state": st_self}

        # Horizontal edge from parent vertical bar to child node
        # Vertical edges from mid to each child y
        edges.append((nid, cl, x_here, nodes[cl]["x"], y_l, y_l, st_l))
        edges.append((nid, cr, x_here, nodes[cr]["x"], y_r, y_r, st_r))
        edges.append((nid, cl, x_here, x_here, y_mid, y_l, max(st_self, st_l if st_l == st_r else 0)))
        edges.append((nid, cr, x_here, x_here, y_mid, y_r, max(st_self, st_l if st_l == st_r else 0)))

        return nid

    ys = np.arange(y_lo, y_hi + 1)
    root_id = build_rec(ys, x_root, x_tip_target)
    return root_id, nodes, edges, marked_nodes


def _draw_break_mark(ax, x, y, dx=0.011, dy=3.4, bg="#FFFFFF", lw=1.0):
    """Draw a double-slash axis/branch break mark across a horizontal segment."""
    ax.plot([x - dx * 0.55, x + dx * 0.55], [y, y], color=bg, linewidth=lw + 2.4, zorder=6)
    slant = dx * 0.55
    for off in (-dx * 0.42, dx * 0.42):
        ax.plot([x + off - slant * 0.55, x + off + slant * 0.55],
                [y - dy, y + dy], color="#222222", linewidth=0.95, zorder=7, solid_capstyle="round")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20260758)

    # Compute row ranges for each group
    group_meta = []
    cur = 0
    for name, side, shade, nrows, sg, mb, mc, sc in _GROUPS:
        group_meta.append({
            "name": name,
            "side": side,
            "shade": shade,
            "y0": cur,
            "y1": cur + nrows - 1,
            "ymid": cur + 0.5 * (nrows - 1),
            "nrows": nrows,
            "sg": sg,
            "mb": mb,
            "mc": mc,
            "sc": sc,
        })
        cur += nrows
    n_total = cur  # ~219 leaves

    # Build bar data matching the visual profile and key outliers in original figure
    vals_b = np.zeros(n_total)
    vals_c = np.zeros(n_total)
    bar_colors = []
    for g in group_meta:
        y0, y1 = g["y0"], g["y1"]
        n = g["nrows"]
        # Chromosomal / base unit count (panel b) mostly tightly clustered around 28-31
        if g["name"] == "子簇 F2":  # Lycaenidae: lower baseline ~24-26 plus prominent spikes
            v = rng.normal(24.8, 1.3, size=n)
            v = np.clip(v, 22, 28)
            v[-2] = 45.0
            v[-1] = 90.0
        elif g["name"] == "子簇 F3":  # Pieridae: one spike ~48
            v = rng.normal(29.0, 2.2, size=n)
            v = np.clip(v, 22, 33)
            v[3] = 48.0
        elif g["name"] == "子簇 B1":  # Geometridae: one sharp spike ~67
            v = rng.normal(30.4, 2.1, size=n)
            v = np.clip(v, 20, 32)
            v[4] = 67.5
        elif g["name"] == "子簇 F1":  # Nymphalidae: very tight ~30
            v = rng.normal(30.4, 0.9, size=n)
            v = np.clip(v, 27, 32)
        elif g["name"] == "子簇 M1":  # Tortricidae: mostly ~28
            v = rng.normal(28.5, 1.2, size=n)
            v = np.clip(v, 26, 31)
        elif g["name"] == "子簇 P1":  # Micropterigidae: slight tail
            v = np.array([31.0, 44.0]) if n == 2 else rng.normal(31, 1.2, n)
        else:
            v = rng.normal(g["mb"], 1.1, size=n)
            v = np.clip(v, 21, 33)
        vals_b[y0:y1 + 1] = v

        # System scale / genome size (panel c)
        vc = rng.normal(g["mc"], g["sc"], size=n)
        vc = np.clip(vc, 240, 1180)
        if g["name"] == "子簇 A2":  # Erebidae: iconic ~2270 outlier bar
            vc[n // 2 - 2] = 2275.0
            vc[n // 2 + 2] = 1110.0
        elif g["name"] == "子簇 A1":  # Noctuidae: several bars near 1000-1320 (clear of label at ymid)
            vc[5] = 1090.0
            vc[34] = 1310.0
            vc[38] = 980.0
            vc[41] = 1010.0
        elif g["name"] == "子簇 A4":  # Notodontidae: spike ~920
            vc[2] = 925.0
        elif g["name"] == "子簇 B1":  # Geometridae: modest spikes ~780
            vc[2] = 780.0
            vc[12] = 770.0
        elif g["name"] == "子簇 E2":  # Pyralidae (keep spike off mid label)
            vc[0] = 810.0
        elif g["name"] == "子簇 M1":  # Tortricidae
            vc[4] = 840.0
        elif g["name"] == "子簇 N2":  # Ypsolophidae
            vc[0] = 830.0
        vals_c[y0:y1 + 1] = vc

        col = colors["bar_dark"] if g["shade"] == "dark" else colors["bar_light"]
        bar_colors.extend([col] * n)

    # Helper to look up group range
    gmap = {g["name"]: g for g in group_meta}

    # Exact figure size matching source AR=2168/1469=1.476
    fig = plt.figure(figsize=(11.808, 8.0), facecolor="#FFFFFF")

    # Anchor corners in white so bbox_inches="tight" locks exact AR=1.476
    fig.text(0.001, 0.001, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.999, 0.999, ".", color="#FFFFFF", fontsize=1)

    y_bottom_fig = 0.068
    y_height_fig = 0.922

    # Panel axes
    ax_a = fig.add_axes([0.002, y_bottom_fig, 0.495, y_height_fig])
    ax_b = fig.add_axes([0.498, y_bottom_fig, 0.184, y_height_fig])
    ax_c = fig.add_axes([0.682, y_bottom_fig, 0.168, y_height_fig])
    ax_r = fig.add_axes([0.848, y_bottom_fig, 0.152, y_height_fig])

    for ax in (ax_a, ax_b, ax_c, ax_r):
        ax.set_ylim(-1.5, n_total + 0.5)
        ax.set_facecolor("none")

    # =========================================================================
    # PANEL A: Phylogenetic tree
    # =========================================================================
    ax_a.set_xlim(0.0, 1.00)
    ax_a.axis("off")

    # Define nested clade blocks (bottom to top) with distinct branch lengths & highlight density
    # matching the visual silhouette of the original figure:
    # - very bottom row (y=0): long yellow-orange outgroup branch
    # - y=1: single black outgroup branch
    # - lower clades (y=2..36): Tortricidae..Gelechioidea, medium width, lots of amber branches
    # - Papilionoidea (y=37..80): Lycaenidae shoots WAY right (0.975), vermilion highlights!
    # - Pyraloidea/Drepanoidea/Bombycoidea (y=81..114): moderate width, Bombycoidea amber
    # - Geometridae (y=115..132): extends far right (0.975), amber + 1 vermilion node
    # - Noctuoidea (y=133..n_total-1): Notodontidae/Nolidae/Erebidae moderate; Noctuidae dense black!
    def draw_subtree(y0, y1, x_start, x_end, st_mode="hi", hf=0.45, cf=0.0,
                     root_state=0, extra_nodes=None, tip_spread=0.025):
        rid, nds, edgs, mnds = _build_cladogram(
            rng, y0, y1, x_start, x_end,
            state_mode=st_mode, highlight_frac=hf, complex_frac=cf
        )
        # Apply gentle extra tip jitter for realistic phylogram appearance
        edge_list = []
        for pid, cid, x0, x1, ey0, ey1, st in edgs:
            edge_list.append((x0, x1, ey0, ey1, st))

        # Draw normal edges first, then amber, then vermilion so highlights sit cleanly on top
        for layer, col, lw in ((0, colors["branch"], 0.68),
                               (1, colors["hi1"], 0.96),
                               (2, colors["hi2"], 1.05)):
            for x0, x1, ey0, ey1, st in edge_list:
                if st == layer:
                    ax_a.plot([x0, x1], [ey0, ey1], color=col, linewidth=lw,
                              solid_capstyle="butt", zorder=2 + layer)

        # Tiny black dots at leaf tips
        tip_x = [d["x"] for d in nds.values() if d["leaf"]]
        tip_y = [d["y"] for d in nds.values() if d["leaf"]]
        ax_a.scatter(tip_x, tip_y, s=1.6, color="#1A1A1A", linewidths=0, zorder=6)

        # Internal node circles anchored exactly on real branching vertices
        for mnid, mst in mnds:
            mx = nds[mnid]["x"]
            my = nds[mnid]["y"]
            if mst == 1:
                ax_a.scatter([mx], [my], s=26, facecolor=colors["hi1"],
                             edgecolor="#1E1E1E", linewidths=0.55, zorder=8)
            elif mst == 2:
                ax_a.scatter([mx], [my], s=28, facecolor=colors["hi2"],
                             edgecolor="#1E1E1E", linewidths=0.55, zorder=8)

        return nds[rid]["x"], nds[rid]["y"], root_state

    # Build major clades recursively positioned along a crisp backbone
    # 1. Bottom outgroup (row 0, long amber branch with break)
    ax_a.plot([0.000, 0.395], [0.0, 0.0], color=colors["hi1"], linewidth=1.15, zorder=3)
    ax_a.scatter([0.395], [0.0], s=1.8, color="#1A1A1A", linewidths=0, zorder=6)

    # Row 1: basal split joining at x=0.000..0.132 (with break)
    ax_a.plot([0.000, 0.132], [7.8, 7.8], color=colors["branch"], linewidth=0.72, zorder=2)

    # Lower clade: P1..G1 (rows 1..38)
    r_p, ry_p, _ = draw_subtree(1, 3, 0.24, 0.77, "hi", hf=0.75, cf=0.0)
    r_m, ry_m, _ = draw_subtree(4, 19, 0.44, 0.77, "hi", hf=0.72, cf=0.0)
    r_k, ry_k, _ = draw_subtree(20, 29, 0.41, 0.80, "hi", hf=0.62, cf=0.0)
    r_g, ry_g, _ = draw_subtree(30, 38, 0.34, 0.86, "hi", hf=0.70, cf=0.0)

    # Backbone connecting clades cleanly
    def connect_pair(x_join, x1, y1, x2, y2, st1=0, st2=0, st_v=0):
        col_v = {0: colors["branch"], 1: colors["hi1"], 2: colors["hi2"]}[st_v]
        col_1 = {0: colors["branch"], 1: colors["hi1"], 2: colors["hi2"]}[st1]
        col_2 = {0: colors["branch"], 1: colors["hi1"], 2: colors["hi2"]}[st2]
        lw_v = 0.70 if st_v == 0 else 0.96
        ax_a.plot([x_join, x_join], [y1, y2], color=col_v, linewidth=lw_v, zorder=2 + st_v)
        ax_a.plot([x_join, x1], [y1, y1], color=col_1, linewidth=0.70 if st1 == 0 else 0.96, zorder=2 + st1)
        ax_a.plot([x_join, x2], [y2, y2], color=col_2, linewidth=0.70 if st2 == 0 else 0.96, zorder=2 + st2)
        return x_join, 0.5 * (y1 + y2)

    # Connect lower clades
    x_mk, y_mk = connect_pair(0.325, r_m, ry_m, r_k, ry_k)
    x_mkg, y_mkg = connect_pair(0.285, x_mk, y_mk, r_g, ry_g)
    x_low, y_low = connect_pair(0.230, r_p, ry_p, x_mkg, y_mkg)

    # Papilionoidea (rows 39..86) — Lycaenidae extends very far right with vermilion highlights
    r_f54, ry_f54, _ = draw_subtree(39, 48, 0.43, 0.96, "hi", hf=0.68, cf=0.28)
    r_f3, ry_f3, _ = draw_subtree(49, 60, 0.58, 0.975, "hi", hf=0.72, cf=0.25)
    r_f2, ry_f2, _ = draw_subtree(61, 74, 0.52, 0.85, "hi", hf=0.72, cf=0.06)
    r_f1, ry_f1, _ = draw_subtree(75, 86, 0.48, 0.86, "hi", hf=0.24, cf=0.0)

    x_pap1, y_pap1 = connect_pair(0.422, r_f54, ry_f54, r_f3, ry_f3)
    x_pap2, y_pap2 = connect_pair(0.478, r_f2, ry_f2, r_f1, ry_f1)
    x_pap, y_pap = connect_pair(0.392, x_pap1, y_pap1, x_pap2, y_pap2)

    # Pyraloidea + Drepanoidea + Bombycoidea (rows 87..116)
    r_pyr, ry_pyr, _ = draw_subtree(87, 100, 0.44, 0.78, "hi", hf=0.35, cf=0.0)
    r_bom, ry_bom, _ = draw_subtree(101, 116, 0.46, 0.82, "hi", hf=0.66, cf=0.0)
    x_mid, y_mid = connect_pair(0.362, r_pyr, ry_pyr, r_bom, ry_bom)

    # Geometridae (rows 117..134) — protrudes far right with amber & vermilion nodes
    r_geo, ry_geo, _ = draw_subtree(117, 134, 0.50, 0.97, "hi", hf=0.62, cf=0.22)

    # Noctuoidea lower (rows 135..164): Notodontidae + Nolidae + Erebidae
    r_ere, ry_ere, _ = draw_subtree(135, 164, 0.46, 0.84, "hi", hf=0.36, cf=0.0)

    # Noctuidae (rows 165..n_total-1): dense almost purely black tree!
    r_noc, ry_noc, _ = draw_subtree(165, n_total - 1, 0.50, 0.77, "hi", hf=0.05, cf=0.0)

    # Connect upper clades cleanly along the backbone
    x_noc_all, y_noc_all = connect_pair(0.422, r_ere, ry_ere, r_noc, ry_noc)
    x_gn, y_gn = connect_pair(0.390, r_geo, ry_geo, x_noc_all, y_noc_all)
    x_up, y_up = connect_pair(0.342, x_mid, y_mid, x_gn, y_gn)
    x_main, y_main = connect_pair(0.312, x_pap, y_pap, x_up, y_up)
    x_crown, y_crown = connect_pair(0.228, x_low, y_low, x_main, y_main)

    # Join crown stem back to root stem at x=0.132 (matching original lower-left silhouette)
    ax_a.plot([0.132, 0.132], [1.5, y_crown], color=colors["branch"], linewidth=0.72, zorder=2)
    ax_a.plot([0.132, x_crown], [y_crown, y_crown], color=colors["branch"], linewidth=0.72, zorder=2)
    ax_a.plot([0.132, 0.74], [1.5, 1.5], color=colors["hi1"], linewidth=1.0, zorder=3)
    ax_a.scatter([0.74], [1.5], s=1.6, color="#1A1A1A", linewidths=0, zorder=6)

    # Root break marks (//) on both bottom segments
    _draw_break_mark(ax_a, 0.068, 0.0, dx=0.018, dy=3.4)
    _draw_break_mark(ax_a, 0.072, 7.8, dx=0.018, dy=3.4)

    # Purple asterisk ("Ancient fusion event") right at basal main node
    ax_a.text(0.122, 6.9, "*", fontsize=28, color=colors["star"], fontweight="bold",
              ha="center", va="center", zorder=10, family="DejaVu Sans")

    # Scale bar at bottom of panel a
    sb_x0, sb_x1, sb_y = 0.435, 0.678, -6.2
    ax_a.plot([sb_x0, sb_x1], [sb_y, sb_y], color="#1E1E1E", linewidth=1.25, clip_on=False)
    ax_a.text(0.5 * (sb_x0 + sb_x1), sb_y + 1.8, "0.1", fontsize=9.2, color="#1E1E1E",
              ha="center", va="bottom", clip_on=False)

    # Legend in upper-left of panel a
    leg_x0 = 0.055
    leg_x1 = 0.145
    leg_tx = 0.165
    leg_ys = [207.5, 199.5, 191.0, 182.5, 173.8]
    leg_texts = [
        "发生重构的分支",
        "存在复杂重构的分支",
        "存在重构的内部节点",
        "存在复杂重构的内部节点",
        "早期节点合并事件",
    ]
    ax_a.plot([leg_x0, leg_x1], [leg_ys[0], leg_ys[0]], color=colors["hi1"],
              linewidth=4.6, solid_capstyle="round", zorder=9)
    ax_a.plot([leg_x0, leg_x1], [leg_ys[1], leg_ys[1]], color=colors["hi2"],
              linewidth=4.6, solid_capstyle="round", zorder=9)
    ax_a.scatter([0.5 * (leg_x0 + leg_x1)], [leg_ys[2]], s=115, facecolor=colors["hi1"],
                 edgecolor="#1E1E1E", linewidths=0.75, zorder=9)
    ax_a.scatter([0.5 * (leg_x0 + leg_x1)], [leg_ys[3]], s=115, facecolor=colors["hi2"],
                 edgecolor="#1E1E1E", linewidths=0.75, zorder=9)
    ax_a.text(0.5 * (leg_x0 + leg_x1), leg_ys[4] - 2.1, "*", fontsize=29,
              color=colors["star"], fontweight="bold", ha="center", va="center",
              zorder=10, family="DejaVu Sans")
    for ly, ltxt in zip(leg_ys, leg_texts):
        ax_a.text(leg_tx, ly, ltxt, fontsize=8.8, color="#1E1E1E",
                  ha="left", va="center", zorder=9)

    # Panel label a
    fig.text(0.004, 0.985, "a", fontsize=12.5, fontweight="bold", color="#111111",
             ha="left", va="top")

    # =========================================================================
    # PANEL B: Base unit count horizontal bars + left-side light labels
    # =========================================================================
    ys_all = np.arange(n_total)
    ax_b.barh(ys_all, vals_b, height=0.72, color=bar_colors, edgecolor="none", linewidth=0)
    ax_b.set_xlim(-3, 107)
    ax_b.set_xticks([0, 25, 50, 75])
    ax_b.set_xticklabels(["0", "25", "50", "75"], fontsize=8.8, color="#222222")
    ax_b.set_yticks([])
    ax_b.set_xlabel("基础单元数 ($n$)", fontsize=9.8, color="#1E1E1E", labelpad=6)

    for sp in ("top", "right", "left"):
        ax_b.spines[sp].set_visible(False)
    ax_b.spines["bottom"].set_visible(False)
    ax_b.tick_params(axis="x", length=3.2, width=0.8, color="#555555", pad=3)

    # Left-side labels (light gray, right-aligned near right edge of panel b)
    left_label_y_override = {
        "子簇 P1": 0.5,
        "子簇 N1": 5.3,
        "子簇 M1": 13.0,
        "子簇 K1": 24.5,
        "子簇 I1": 31.8,
        "子簇 G2": 38.8,
        "子簇 F5": 43.8,
    }
    for g in group_meta:
        if g["side"] == "left":
            yy = left_label_y_override.get(g["name"], g["ymid"])
            ax_b.text(102.5, yy, g["name"], fontsize=6.4, color=colors["label_light"],
                      ha="right", va="center", zorder=6)

    # Panel label b
    fig.text(0.486, 0.985, "b", fontsize=12.5, fontweight="bold", color="#111111",
             ha="left", va="top")

    # =========================================================================
    # PANEL C: System scale horizontal bars + right-side dark labels
    # =========================================================================
    ax_c.barh(ys_all, vals_c, height=0.72, color=bar_colors, edgecolor="none", linewidth=0)
    ax_c.set_xlim(-60, 2380)
    ax_c.set_xticks([0, 500, 1000, 1500, 2000])
    ax_c.set_xticklabels(["0", "500", "1,000", "1,500", "2,000"], fontsize=8.8, color="#222222")
    ax_c.set_yticks([])
    ax_c.set_xlabel("系统规模 (MB)", fontsize=9.8, color="#1E1E1E", labelpad=6)

    for sp in ("top", "right", "left", "bottom"):
        ax_c.spines[sp].set_visible(False)
    ax_c.tick_params(axis="x", length=3.2, width=0.8, color="#555555", pad=3)

    # Right-side labels (dark gray, left-aligned inside panel c)
    right_label_y_override = {
        "子簇 O1": 2.4,
        "子簇 N2": 7.4,
        "子簇 L1": 18.8,
        "子簇 J1": 27.6,
        "子簇 H1": 34.4,
        "子簇 G1": 40.2,
    }
    for g in group_meta:
        if g["side"] == "right":
            yy = right_label_y_override.get(g["name"], g["ymid"])
            lx = 1140 if g["name"] == "子簇 A1" else 985
            ax_c.text(lx, yy, g["name"], fontsize=6.4, color=colors["label_dark"],
                      ha="left", va="center", zorder=6)

    # Panel label c
    fig.text(0.665, 0.985, "c", fontsize=12.5, fontweight="bold", color="#111111",
             ha="left", va="top")

    # =========================================================================
    # PANEL R: Supergroup vertical brackets + labels + two purple domain bands
    # =========================================================================
    ax_r.set_xlim(0.0, 1.0)
    ax_r.axis("off")

    # Compute y spans for each supergroup
    sg_order = []
    sg_spans = {}
    for g in group_meta:
        sg = g["sg"]
        if sg not in sg_spans:
            sg_order.append(sg)
            sg_spans[sg] = [g["y0"], g["y1"]]
        else:
            sg_spans[sg][0] = min(sg_spans[sg][0], g["y0"])
            sg_spans[sg][1] = max(sg_spans[sg][1], g["y1"])

    # Carefully spaced label y positions (strictly bottom-to-top, generous gap to avoid overlap)
    sg_label_y = {}
    for sg in sg_order:
        y0, y1 = sg_spans[sg]
        sg_label_y[sg] = 0.5 * (y0 + y1)

    # Enforce minimum vertical separation of 3.8 rows (~0.017 of fig height ~ 10 pt)
    min_gap = 3.8
    prev_y = -10.0
    for sg in sg_order:
        cur_y = sg_label_y[sg]
        if cur_y < prev_y + min_gap:
            cur_y = prev_y + min_gap
        sg_label_y[sg] = cur_y
        prev_y = cur_y

    for sg in sg_order:
        y0, y1 = sg_spans[sg]
        ax_r.plot([0.032, 0.032], [y0 - 0.15, y1 + 0.15],
                  color="#222222", linewidth=1.1, solid_capstyle="butt")
        ax_r.text(0.085, sg_label_y[sg], sg, fontsize=6.4, color="#222222",
                  ha="left", va="center")

    # Vertical purple bands on far right: inner ("核心子域") and outer ("主系统域")
    # Inner light purple band spans from Tortricidae/Cossoidea bottom (~y=10) to top
    # Outer dark purple band spans from Tineoidea bottom (~y=2) to top
    y_in_lo = float(sg_spans["大类 M"][0]) - 0.3
    y_out_lo = float(sg_spans["大类 O"][0]) - 0.3
    y_top = float(n_total - 0.5)

    rect_in = patches.Rectangle((0.680, y_in_lo), 0.160, y_top - y_in_lo,
                                facecolor=colors["band_in"], edgecolor="none", zorder=2)
    rect_out = patches.Rectangle((0.840, y_out_lo), 0.160, y_top - y_out_lo,
                                 facecolor=colors["band_out"], edgecolor="none", zorder=2)
    ax_r.add_patch(rect_in)
    ax_r.add_patch(rect_out)

    # Stacked vertical Chinese domain labels positioned near bottom of bands like original
    ax_r.text(0.760, y_in_lo + 14.0, "核\n心\n子\n域", fontsize=9.0, color="#1D1D1D",
              ha="center", va="center", linespacing=1.18, zorder=4)
    ax_r.text(0.920, y_out_lo + 15.0, "主\n系\n统\n域", fontsize=9.0, color="#1D1D1D",
              ha="center", va="center", linespacing=1.18, zorder=4)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
