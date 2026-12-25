import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# -----------------------------------------------------------------------------
# Geometry helpers: exact hyperplane arrangement inside [-1, 1]^2
# -----------------------------------------------------------------------------
def _clip_polygon_halfplane(poly, nx, ny, c, keep_ge=True, eps=1e-12):
    """Clip a convex polygon (list of (x, y)) to nx*x + ny*y + c >= 0 (or <= 0)."""
    if len(poly) < 3:
        return []
    sign = 1.0 if keep_ge else -1.0
    out = []
    n = len(poly)
    for i in range(n):
        p1 = poly[i]
        p2 = poly[(i + 1) % n]
        d1 = sign * (nx * p1[0] + ny * p1[1] + c)
        d2 = sign * (nx * p2[0] + ny * p2[1] + c)
        in1 = d1 >= -eps
        in2 = d2 >= -eps
        if in1 and in2:
            out.append(p2)
        elif in1 and not in2:
            denom = d1 - d2
            if abs(denom) > 1e-15:
                t = d1 / denom
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        elif not in1 and in2:
            denom = d1 - d2
            if abs(denom) > 1e-15:
                t = d1 / denom
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            out.append(p2)
    # Remove consecutive duplicates
    cleaned = []
    for p in out:
        if not cleaned or (abs(p[0] - cleaned[-1][0]) > 1e-9 or abs(p[1] - cleaned[-1][1]) > 1e-9):
            cleaned.append(p)
    if len(cleaned) >= 2 and (abs(cleaned[0][0] - cleaned[-1][0]) < 1e-9 and abs(cleaned[0][1] - cleaned[-1][1]) < 1e-9):
        cleaned.pop()
    return cleaned if len(cleaned) >= 3 else []


def _poly_area_centroid(poly):
    n = len(poly)
    a2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(a2) < 1e-12:
        pts = np.asarray(poly)
        return 0.0, float(pts[:, 0].mean()), float(pts[:, 1].mean())
    return 0.5 * abs(a2), cx / (3.0 * a2), cy / (3.0 * a2)


def _build_arrangement(lines):
    """Split [-1, 1]^2 by lines [(nx, ny, c), ...]. Returns (polys, signs, edges)."""
    square = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    cells = [(square, ())]
    for nx, ny, c in lines:
        new_cells = []
        for poly, sgn in cells:
            pos = _clip_polygon_halfplane(poly, nx, ny, c, keep_ge=True)
            if pos and _poly_area_centroid(pos)[0] > 1e-5:
                new_cells.append((pos, sgn + (1,)))
            neg = _clip_polygon_halfplane(poly, nx, ny, c, keep_ge=False)
            if neg and _poly_area_centroid(neg)[0] > 1e-5:
                new_cells.append((neg, sgn + (0,)))
        cells = new_cells

    polys = [c[0] for c in cells]
    signs = [c[1] for c in cells]

    # Exact dual adjacency: two cells are adjacent iff their sign vectors differ in exactly 1 bit
    # AND they share an edge segment of positive length.
    n = len(polys)
    sign_arr = np.asarray(signs, dtype=np.int8)
    edges = []
    for i in range(n):
        for j in range(i + 1, n):
            diff = np.nonzero(sign_arr[i] != sign_arr[j])[0]
            if len(diff) != 1:
                continue
            k = int(diff[0])
            nx, ny, c = lines[k]
            # Project vertices lying on line k onto its tangent direction
            tx, ty = -ny, nx
            t_i = [tx * p[0] + ty * p[1] for p in polys[i] if abs(nx * p[0] + ny * p[1] + c) < 1e-4]
            t_j = [tx * p[0] + ty * p[1] for p in polys[j] if abs(nx * p[0] + ny * p[1] + c) < 1e-4]
            if len(t_i) >= 2 and len(t_j) >= 2:
                lo = max(min(t_i), min(t_j))
                hi = min(max(t_i), max(t_j))
                if hi - lo > 1e-4:
                    edges.append((i, j))
    return polys, signs, edges


def _relu_network_lines():
    """Return 9 normalized lines forming an exact 30-region ReLU polyhedral complex
    with degree distribution {2: 7, 3: 11, 4: 9, 5: 3} (average degree 3.27).
    """
    # Base geometry visually traced from panel (b) of the reference figure:
    # large pink top-left, red-orange top-right, blue lower-left, purple bottom-center,
    # orange bottom-right, cyan left wedge, magenta/pink center-right triangle A,
    # orange B/C, purple E.
    raw = [
        # (theta_deg, offset)  -> nx = cos(t), ny = sin(t), c = -offset
        (10, -0.02),    # steep line separating pink top-left from orange C/B
        (104, 0.08),    # gentle line across middle (pink bottom boundary)
        (122, 0.24),    # steeper line creating cyan wedge on left
        (-74, -0.02),   # cyan lower edge / diagonal
        (24, -0.34),    # right steep line bounding A from D
        (-36, -0.22),   # diagonal crossing upper-right / bottom-right
        (66, -0.18),    # bottom-center fold
        (-16, -0.46),   # steep lower-right separating purple & orange
        (158, 0.36),    # secondary diagonal slice for rich central facets
    ]
    base = np.array(raw, dtype=float)

    def make_lines(params):
        out = []
        for th, off in params:
            rad = np.deg2rad(th)
            out.append((float(np.cos(rad)), float(np.sin(rad)), float(-off)))
        return out

    # Search deterministically around base for exact (n=30, deg={2:7,3:11,4:9,5:3})
    target = {2: 7, 3: 11, 4: 9, 5: 3}
    rng = np.random.default_rng(2026)
    best_lines = make_lines(base)
    best_score = 1e9
    for step in range(2400):
        scale_th = 16.0 if step < 1200 else 8.0
        scale_off = 0.28 if step < 1200 else 0.14
        cand_p = base.copy()
        cand_p[:, 0] += rng.normal(0.0, scale_th, size=len(base))
        cand_p[:, 1] = np.clip(cand_p[:, 1] + rng.normal(0.0, scale_off, size=len(base)), -0.78, 0.78)
        cand_lines = make_lines(cand_p)
        polys, _, edges = _build_arrangement(cand_lines)
        n = len(polys)
        if n == 0:
            continue
        deg = np.zeros(n, dtype=int)
        for u, v in edges:
            deg[u] += 1
            deg[v] += 1
        counts = {int(k): int((deg == k).sum()) for k in np.unique(deg)}
        areas = np.array([_poly_area_centroid(p)[0] for p in polys])
        min_area = float(areas.min())
        max_area = float(areas.max())
        # Check corner visual balance: top-left & top-right regions should be substantial
        if n == 30 and counts == target and min_area >= 0.008 and max_area >= 0.30:
            return cand_lines
        score = 35.0 * abs(n - 30)
        for k in set(target.keys()) | set(counts.keys()):
            score += 6.0 * abs(counts.get(k, 0) - target.get(k, 0))
        if min_area < 0.008:
            score += 260.0 * (0.008 - min_area)
        if max_area < 0.28:
            score += 25.0 * (0.28 - max_area)
        if score < best_score:
            best_score = score
            best_lines = cand_lines
    return best_lines


def _build_relu_surface_fn(lines):
    """Build a continuous 1-hidden-layer ReLU network f(x1, x2) sharing the exact
    polyhedral complex boundaries, shaped as an open upward bowl tilted cleanly
    toward the viewer (matching panel (a) silhouette).
    """
    # Gentle weights around 0.40 create crisp readable facets with wide bowl perspective;
    # one slight negative weight adds a natural inner fold.
    weights = np.array([0.48, 0.52, 0.38, 0.42, 0.55, 0.36, -0.26, 0.44, 0.34], dtype=float)

    def f(x, y):
        # Tilt gently upward toward (-x, +y) so the entire colorful interior faces the camera
        z = -0.32 * x + 0.38 * y + 0.28
        for (nx, ny, c), w in zip(lines, weights):
            z = z + w * np.maximum(0.0, nx * x + ny * y + c)
        return z

    return f


def _circular_graph_layout(n, edges, centroids, labeled_map):
    """Compute a clean, overlap-free circular-like graph layout inspired by panel (c).
    Initializes nodes using normalized region centroids, runs repulsive+spring relaxation
    inside a soft circular disk, and pins no overlaps.
    """
    pts = np.asarray(centroids, dtype=float)
    # Center & scale slightly into unit disk
    pts = pts - pts.mean(axis=0)
    r_max = np.linalg.norm(pts, axis=1).max()
    pos = pts / (r_max + 1e-9) * 0.88

    # Degree-based radial bias: lower-degree nodes slightly toward outer ring
    deg = np.zeros(n, dtype=float)
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    deg_norm = (deg - deg.min()) / (deg.max() - deg.min() + 1e-9)

    adj_set = set((min(u, v), max(u, v)) for u, v in edges)
    # Kamada-Kawai-inspired spring + strong minimum-distance repulsion
    ideal_len = 0.40
    min_dist = 0.27
    for it in range(520):
        step_size = 0.085 * (1.0 - 0.80 * it / 520.0)
        forces = np.zeros_like(pos)
        for i in range(n):
            for j in range(i + 1, n):
                delta = pos[j] - pos[i]
                dist = float(np.hypot(delta[0], delta[1])) + 1e-9
                ux, uy = delta[0] / dist, delta[1] / dist
                if (i, j) in adj_set:
                    # Spring attraction/repulsion to ideal edge length
                    f = 0.65 * (dist - ideal_len)
                    forces[i, 0] += f * ux
                    forces[i, 1] += f * uy
                    forces[j, 0] -= f * ux
                    forces[j, 1] -= f * uy
                # Non-overlapping short-range repulsion
                if dist < min_dist * 1.45:
                    rep = 0.045 / (dist * dist + 0.012)
                    if dist < min_dist:
                        rep += 0.90 * (min_dist - dist)
                    forces[i, 0] -= rep * ux
                    forces[i, 1] -= rep * uy
                    forces[j, 0] += rep * ux
                    forces[j, 1] += rep * uy
                else:
                    rep = 0.008 / (dist * dist + 0.05)
                    forces[i, 0] -= rep * ux
                    forces[i, 1] -= rep * uy
                    forces[j, 0] += rep * ux
                    forces[j, 1] += rep * uy

        # Gentle pull toward organic circle (outer ring for lower degree)
        for i in range(n):
            r = float(np.hypot(pos[i, 0], pos[i, 1])) + 1e-9
            target_r = 0.90 - 0.42 * deg_norm[i]
            radial_f = 0.16 * (target_r - r)
            forces[i, 0] += radial_f * pos[i, 0] / r
            forces[i, 1] += radial_f * pos[i, 1] / r
            # Soft boundary wall
            if r > 0.96:
                forces[i] -= 1.5 * (r - 0.96) * pos[i] / r

        # Weak anchor to preserve spatial correspondence with panel (b)
        anchor_pos = pts / (r_max + 1e-9) * 0.80
        if it < 260:
            forces += 0.24 * (anchor_pos - pos)

        # Normalize max step
        fnorm = np.linalg.norm(forces, axis=1, keepdims=True)
        forces = np.where(fnorm > 1.0, forces / (fnorm + 1e-9), forces)
        pos += step_size * forces

    # Final exact overlap resolution pass
    for _ in range(120):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                delta = pos[j] - pos[i]
                dist = float(np.hypot(delta[0], delta[1])) + 1e-9
                if dist < min_dist:
                    push = 0.52 * (min_dist - dist)
                    ux, uy = delta[0] / dist, delta[1] / dist
                    pos[i, 0] -= push * ux
                    pos[i, 1] -= push * uy
                    pos[j, 0] += push * ux
                    pos[j, 1] += push * uy
                    moved = True
        if not moved:
            break

    # Rescale cleanly to fit [-0.95, 0.95]
    pos = pos - 0.5 * (pos.min(axis=0) + pos.max(axis=0))
    span = max(float(pos[:, 0].max() - pos[:, 0].min()), float(pos[:, 1].max() - pos[:, 1].min()))
    pos = pos / (0.5 * span + 1e-9) * 0.90
    return pos


def _pick_labeled_regions(centroids, areas):
    """Select 5 visually well-spaced regions to label A, B, C, D, E matching panel (b):
    A (upper-mid-right), B (center-left), C (top-mid), D (top-right large), E (center-below A).
    """
    pts = np.asarray(centroids, dtype=float)
    ar = np.asarray(areas, dtype=float)
    targets = {
        "D": (0.64, 0.56),
        "C": (0.12, 0.82),
        "A": (0.34, 0.20),
        "B": (-0.08, 0.04),
        "E": (0.28, -0.28),
    }
    used = set()
    chosen = {}
    for label, (tx, ty) in targets.items():
        best_i = None
        best_d = 1e9
        for i in range(len(pts)):
            if i in used:
                continue
            d = float(np.hypot(pts[i, 0] - tx, pts[i, 1] - ty))
            # Enforce comfortable visual spacing between labeled centroids
            min_sep = min((float(np.hypot(pts[i, 0] - pts[u, 0], pts[i, 1] - pts[u, 1])) for u in used), default=1.0)
            sep_pen = 0.0 if min_sep > 0.26 else 2.2 * (0.26 - min_sep)
            area_pen = 0.0 if ar[i] > 0.042 else 0.55 * (0.042 - ar[i]) / 0.042
            if d + sep_pen + area_pen < best_d:
                best_d = d + sep_pen + area_pen
                best_i = i
        chosen[best_i] = label
        used.add(best_i)
    return chosen


def _get_colors():
    """Return (region_palette_list_of_10, bar_color) honoring theme recolor hooks."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_custom:
        base_pal = list(get_palette("auto"))
        if recolor_cmap:
            cm = plt.get_cmap(recolor_cmap)
            extra = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 10)]
            pal = [base_pal[i % len(base_pal)] if i < len(base_pal) else extra[i % 10] for i in range(10)]
        else:
            pal = [base_pal[i % len(base_pal)] for i in range(10)]
        # Make sure colors across panels are vivid and clearly distinct from default
        bar_color = pal[0]
        return pal, bar_color

    if recolor_cmap:
        cm = plt.get_cmap(recolor_cmap)
        pal = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.06, 0.94, 10)]
        return pal, pal[2]

    # Exact sampled vibrant palette from reference image (ICLR figure 1)
    default_pal = [
        "#FE6691",  # vivid pink (large top-left region)
        "#626DF9",  # indigo blue
        "#EE533A",  # coral red-orange (D)
        "#AB62F8",  # vibrant purple (E / lower-center)
        "#FEA059",  # warm orange (B / C / lower-right)
        "#18D2F1",  # bright cyan
        "#FD96FC",  # magenta-pink (A)
        "#01CC95",  # emerald green
        "#FCCA52",  # golden yellow
        "#B1DC81",  # lime green
    ]
    bar_color = "#626DFA"
    return default_pal, bar_color


def _assign_region_colors(n, edges, centroids, labeled_map, pal):
    """Assign colors to regions using greedy graph coloring with visual anchors
    so adjacent regions almost never share a color and big regions match reference colors.
    """
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)

    colors = [-1] * n
    pts = np.asarray(centroids, dtype=float)
    inv_label = {v: k for k, v in labeled_map.items()}

    # Anchor hero regions to match panel (b) look:
    # A -> magenta (#FD96FC idx 6), B/C -> orange (#FEA059 idx 4),
    # D -> red-orange (#EE533A idx 2), E -> purple (#AB62F8 idx 3)
    if "A" in inv_label:
        colors[inv_label["A"]] = 6
    if "D" in inv_label:
        colors[inv_label["D"]] = 2
    if "E" in inv_label:
        colors[inv_label["E"]] = 3
    if "C" in inv_label:
        colors[inv_label["C"]] = 4
    if "B" in inv_label and all(colors[nb] != 4 for nb in adj[inv_label["B"]]):
        colors[inv_label["B"]] = 4

    # Anchor top-left corner region to vivid pink (idx 0), lower-left to blue (idx 1),
    # mid-left to cyan (idx 5)
    tl = int(np.argmax(-pts[:, 0] + pts[:, 1]))
    if colors[tl] == -1:
        colors[tl] = 0
    bl = int(np.argmax(-pts[:, 0] - pts[:, 1]))
    if colors[bl] == -1:
        colors[bl] = 1
    ml = int(np.argmax(-pts[:, 0] - 0.35 * np.abs(pts[:, 1] + 0.2)))
    if colors[ml] == -1 and all(colors[nb] != 5 for nb in adj[ml]):
        colors[ml] = 5

    # Greedy DSATUR-like fill for remaining regions
    order = sorted(range(n), key=lambda i: (-len(adj[i]), i))
    usage = np.zeros(len(pal), dtype=int)
    for c in colors:
        if c >= 0:
            usage[c] += 1

    for i in order:
        if colors[i] != -1:
            continue
        forbidden = {colors[nb] for nb in adj[i] if colors[nb] >= 0}
        avail = [c for c in range(len(pal)) if c not in forbidden]
        if avail:
            # Prefer balanced use across the 10-color palette (slightly favoring first 6 vibrant colors)
            best_c = min(avail, key=lambda c: (usage[c] + (0.45 if c >= 7 else 0.0), c))
        else:
            best_c = int(np.argmin(usage))
        colors[i] = best_c
        usage[best_c] += 1

    return [pal[c] for c in colors]


def _text_color_for_bg(hex_color):
    r, g, b = to_rgb(hex_color)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return "#111111" if lum > 0.38 else "#FFFFFF"


def build_figure():
    lines = _relu_network_lines()
    polys, _, edges = _build_arrangement(lines)
    n = len(polys)
    areas = []
    centroids = []
    for p in polys:
        a, cx, cy = _poly_area_centroid(p)
        areas.append(a)
        centroids.append((cx, cy))

    labeled_map = _pick_labeled_regions(centroids, areas)
    pal, bar_color = _get_colors()
    region_colors = _assign_region_colors(n, edges, centroids, labeled_map, pal)

    # Compute exact dual degrees
    deg = np.zeros(n, dtype=int)
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    deg_vals = sorted(int(k) for k in np.unique(deg))
    deg_counts = [int((deg == k).sum()) for k in deg_vals]
    avg_deg = float(deg.mean())

    f_relu = _build_relu_surface_fn(lines)

    # Figure with exact reference aspect ratio 1501 / 474 = 3.167
    fig = plt.figure(figsize=(12.6, 3.98), facecolor="#FFFFFF")

    # Manual precise panel positions [left, bottom, width, height]
    ax_a = fig.add_axes([0.026, 0.135, 0.258, 0.815], projection="3d", facecolor="#FFFFFF")
    ax_b = fig.add_axes([0.314, 0.195, 0.190, 0.625], facecolor="#FFFFFF")
    ax_c = fig.add_axes([0.526, 0.155, 0.218, 0.695], facecolor="#FFFFFF")
    ax_d = fig.add_axes([0.812, 0.205, 0.168, 0.635], facecolor="#FFFFFF")

    # -------------------------------------------------------------------------
    # Panel (a): 3D ReLU Network Output surface partitioned by polyhedral complex
    # -------------------------------------------------------------------------
    faces_3d = []
    z_min, z_max = 1e9, -1e9
    for poly in polys:
        verts = []
        for x, y in poly:
            z = float(f_relu(x, y))
            verts.append((x, y, z))
            z_min = min(z_min, z)
            z_max = max(z_max, z)
        faces_3d.append(verts)

    # Build collection matching panel (b) exact region colors
    col3d = Poly3DCollection(
        faces_3d,
        facecolors=region_colors,
        edgecolors="none",
        linewidths=0.0,
        alpha=0.99,
        zsort="average",
        antialiased=True,
    )
    ax_a.add_collection3d(col3d)

    # Clean light-gray grid panes matching reference high-angle faceted bowl view
    ax_a.set_xlim(-1.02, 1.02)
    ax_a.set_ylim(-1.02, 1.02)
    z_pad = 0.22 * (z_max - z_min + 1e-9)
    ax_a.set_zlim(z_min - 0.95 * z_pad, z_max + 0.18 * z_pad)
    ax_a.view_init(elev=52, azim=-46)
    ax_a.set_box_aspect((1.0, 1.0, 0.68))

    for axis in (ax_a.xaxis, ax_a.yaxis, ax_a.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("#EDEDED")
        axis.line.set_color("#E0E0E0")
        axis.line.set_linewidth(0.55)
        axis._axinfo["grid"]["color"] = "#E2E2E2"
        axis._axinfo["grid"]["linewidth"] = 0.55
        axis._axinfo["grid"]["linestyle"] = "-"
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.0

    ax_a.set_xticks(np.linspace(-1.0, 1.0, 6))
    ax_a.set_yticks(np.linspace(-1.0, 1.0, 6))
    ax_a.set_zticks([])
    ax_a.set_xticklabels([])
    ax_a.set_yticklabels([])
    ax_a.set_zticklabels([])

    # Custom cleanly positioned 3D axis labels (strictly outside surface silhouette)
    ax_a.text2D(0.26, 0.135, r"$x_1$", transform=ax_a.transAxes, fontsize=15, ha="center", va="center", color="#111111")
    ax_a.text2D(0.74, 0.135, r"$x_2$", transform=ax_a.transAxes, fontsize=15, ha="center", va="center", color="#111111")
    ax_a.text2D(0.015, 0.49, r"$f(x_1, x_2)$", transform=ax_a.transAxes, fontsize=15,
                rotation=90, ha="center", va="center", color="#111111")

    # -------------------------------------------------------------------------
    # Panel (b): 2D Polyhedral Complex
    # -------------------------------------------------------------------------
    col2d = PolyCollection(
        polys,
        facecolors=region_colors,
        edgecolors="none",
        linewidths=0.0,
        antialiased=True,
    )
    ax_b.add_collection(col2d)
    ax_b.set_xlim(-1.0, 1.0)
    ax_b.set_ylim(-1.0, 1.0)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    # Region labels A, B, C, D, E
    for idx, label in labeled_map.items():
        cx, cy = centroids[idx]
        ax_b.text(
            cx, cy, label,
            fontsize=9.5,
            fontweight="bold",
            ha="center",
            va="center",
            color=_text_color_for_bg(region_colors[idx]),
            zorder=5,
        )

    ax_b.text(0.50, -0.075, r"$x_1$", transform=ax_b.transAxes, fontsize=13.5, ha="center", va="top", color="#111111")
    ax_b.text(-0.075, 0.50, r"$x_2$", transform=ax_b.transAxes, fontsize=13.5, ha="right", va="center", color="#111111")

    # -------------------------------------------------------------------------
    # Panel (c): Connectivity Graph (exact dual of polyhedral complex)
    # -------------------------------------------------------------------------
    gpos = _circular_graph_layout(n, edges, centroids, labeled_map)
    for u, v in edges:
        ax_c.plot(
            [gpos[u, 0], gpos[v, 0]],
            [gpos[u, 1], gpos[v, 1]],
            color="#111111",
            linewidth=1.35,
            solid_capstyle="round",
            zorder=1,
        )

    # Nodes with crisp thick black borders matching exact region colors
    ax_c.scatter(
        gpos[:, 0],
        gpos[:, 1],
        s=185,
        c=region_colors,
        edgecolors="#111111",
        linewidths=1.55,
        zorder=3,
    )
    for idx, label in labeled_map.items():
        ax_c.text(
            gpos[idx, 0],
            gpos[idx, 1],
            label,
            fontsize=8.8,
            fontweight="bold",
            ha="center",
            va="center",
            color=_text_color_for_bg(region_colors[idx]),
            zorder=5,
        )

    ax_c.set_xlim(-1.08, 1.08)
    ax_c.set_ylim(-1.08, 1.08)
    ax_c.set_aspect("equal", adjustable="box")
    ax_c.axis("off")

    # -------------------------------------------------------------------------
    # Panel (d): Degree Distribution bar chart
    # -------------------------------------------------------------------------
    x_bars = np.asarray(deg_vals, dtype=float)
    y_bars = np.asarray(deg_counts, dtype=float)
    ax_d.bar(
        x_bars,
        y_bars,
        width=0.72,
        color=bar_color,
        edgecolor="none",
        zorder=3,
    )
    y_top = max(float(y_bars.max()), 11.0)
    ax_d.plot(
        [avg_deg, avg_deg],
        [0.0, y_top * 1.04],
        color="#111111",
        linestyle="--",
        linewidth=2.0,
        zorder=4,
    )
    ax_d.text(
        avg_deg,
        y_top * 1.09,
        f"均值：{avg_deg:.2f}",
        fontsize=13.2,
        ha="center",
        va="bottom",
        color="#111111",
    )

    ax_d.set_xlim(x_bars.min() - 0.58, x_bars.max() + 0.58)
    ax_d.set_ylim(0.0, y_top * 1.14)
    ax_d.set_xticks(deg_vals)
    ax_d.set_yticks(list(range(0, 11, 2)))
    ax_d.tick_params(axis="both", which="both", length=0, labelsize=12.5, pad=5, colors="#111111")
    ax_d.yaxis.grid(True, color="#F0F0F0", linewidth=0.8, zorder=0)
    ax_d.set_axisbelow(True)
    ax_d.set_ylabel("区域数量", fontsize=13.8, labelpad=6, color="#111111")
    for sp in ("top", "right", "left", "bottom"):
        ax_d.spines[sp].set_visible(False)

    # -------------------------------------------------------------------------
    # Aligned panel captions along the bottom
    # -------------------------------------------------------------------------
    cap_y = 0.048
    fig.text(0.155, cap_y, "(a) ReLU 网络输出", fontsize=12.5, ha="center", va="center", color="#111111")
    fig.text(0.409, cap_y, "(b) 多面体复形", fontsize=12.5, ha="center", va="center", color="#111111")
    fig.text(0.635, cap_y, "(c) 连通图", fontsize=12.5, ha="center", va="center", color="#111111")
    fig.text(0.896, cap_y, "(d) 度分布", fontsize=12.5, ha="center", va="center", color="#111111")

    return fig, {"n_regions": n, "n_edges": len(edges), "deg_dist": dict(zip(deg_vals, deg_counts)), "avg_deg": avg_deg}


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig, meta = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)
    print(f"SAVED {out_png} | {meta}")


if __name__ == "__main__":
    main()
