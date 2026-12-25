import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colormap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        stops = ["#F5F5F7", pal[min(2, len(pal) - 1)], pal[min(1, len(pal) - 1)], pal[0]]
        return LinearSegmentedColormap.from_list("custom_theme_seq", stops, N=256)

    orig_stops = [
        (0.00, "#F0EFF7"),
        (0.14, "#D7D6E8"),
        (0.28, "#C0BDDA"),
        (0.45, "#9F99CA"),
        (0.64, "#8172B8"),
        (0.82, "#6544A1"),
        (0.93, "#52288E"),
        (1.00, "#3D0F74"),
    ]
    return LinearSegmentedColormap.from_list("orig_identity_purples", orig_stops, N=256)


def _build_left_matrix(rng):
    """Build 96x96 symmetric pairwise identity matrix in [95.0, 100.0]."""
    n = 96
    # Use a compact set of dominant structural modules so long crossing diagonal
    # ribbons emerge naturally across the entire triangle, matching Cell reference.
    subtype = np.zeros(n, dtype=int)
    # Left small groups (0..18): dense woven stripes
    subtype[0:18] = [0, 1, 0, 2, 0, 1, 2, 0, 1, 0, 2, 0, 1, 0, 0, 2, 1, 0]
    # Group 12 (18..44): alternating mosaic on left, rich dark checkerboard on right
    subtype[18:32] = [0, 1, 0, 0, 1, 2, 0, 1, 0, 2, 0, 0, 1, 0]
    subtype[32:44] = [0, 3, 0, 3, 0, 3, 0, 3, 0, 3, 0, 3]
    # Group 13 (44..62): long shared consensus ribbons spanning 12-13-15
    subtype[44:62] = [0, 0, 1, 0, 0, 0, 1, 0, 2, 0, 0, 1, 0, 0, 2, 1, 0, 1]
    # Group 15 (62..80): cohesive high-identity dark-purple triangle
    subtype[62:80] = [0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
    # Right small groups (80..96)
    subtype[80:96] = [1, 0, 0, 1, 0, 0, 2, 0, 1, 0, 2, 1, 0, 1, 2, 1]

    # Secondary module (creates intersecting diagonal lavender/purple bands)
    sec = rng.choice([0, 1, 2], size=n, p=[0.52, 0.30, 0.18])
    sec[22:34] = [0, 0, 1, 0, 0, 0, 2, 0, 0, 1, 0, 0]
    sec[44:56] = [0, 0, 0, 0, 1, 0, 0, 0, 0, 2, 0, 0]
    sec[64:79] = 0

    # Latent continuous similarity profile
    feat = rng.normal(0.0, 0.65, size=(n, 5))
    feat += np.array([0.85, 0.40, -0.30, 0.25, 0.20])
    feat[65:79] += np.array([0.9, 0.5, -0.2, 0.3, 0.2])
    feat[44:56] += np.array([0.65, 0.35, -0.15, 0.25, 0.1])

    # Rich baseline centered in medium lavender-purple
    mat = np.full((n, n), 97.30, dtype=float)
    mat += np.where(subtype[:, None] == subtype[None, :], 0.85, -0.42)
    mat += np.where(sec[:, None] == sec[None, :], 0.55, -0.28)

    norms = np.linalg.norm(feat, axis=1, keepdims=True) + 1e-8
    cos_sim = (feat @ feat.T) / (norms @ norms.T)
    mat += 0.52 * (cos_sim - 0.35)

    # Strong element-level divergence/consensus producing crisp long diagonal ribbons
    elem_bias = rng.uniform(-0.75, 0.72, size=n)
    # Prominent dark consensus streaks running diagonally across the whole matrix
    for idx in [5, 11, 16, 23, 25, 29, 34, 38, 45, 47, 48, 50, 51, 55, 65, 68, 71, 72, 74, 76, 77, 82, 85]:
        elem_bias[idx] = rng.uniform(0.65, 1.05)
    # Crisp thin pale divider streaks (matching reference pale diagonal lanes)
    for idx in [7, 14, 21, 31, 41, 43, 52, 59, 60, 62, 79, 80, 89, 93, 95]:
        elem_bias[idx] = rng.uniform(-1.35, -0.92)
    mat += 0.58 * (elem_bias[:, None] + elem_bias[None, :])

    # Reference landmark 1: wide crisp dark-purple checkerboard in right half of group 12 (32..44)
    idx_ck = np.arange(32, 44)
    ii, jj = np.meshgrid(idx_ck, idx_ck, indexing="ij")
    ck_pat = np.where((ii + jj) % 2 == 0, 99.65, 96.25) + rng.normal(0.0, 0.18, size=(12, 12))
    mat[np.ix_(idx_ck, idx_ck)] = ck_pat

    # Reference landmark 2: fine textured checkerboard in left half of group 12 (22..32)
    idx_l12 = np.arange(22, 32)
    il, jl = np.meshgrid(idx_l12, idx_l12, indexing="ij")
    l12_pat = np.where((il + jl) % 2 == 0, 98.10, 96.65) + rng.normal(0.0, 0.25, size=(10, 10))
    mat[np.ix_(idx_l12, idx_l12)] = 0.35 * mat[np.ix_(idx_l12, idx_l12)] + 0.65 * l12_pat

    # Reference landmark 3: bold sweeping dark diagonal highway from 12 through 13 into 15
    for i in range(18, 46):
        for j in range(44, 66):
            if i in (25, 26, 29, 30, 36, 44) or j in (47, 48, 50, 51, 55):
                mat[i, j] += 0.68
            if i in (31, 42, 43) or j in (52, 59, 60):
                mat[i, j] -= 0.45

    # Reference landmark 4: deep purple cohesive bottom triangle inside group 15 (64..79)
    idx_15 = np.arange(64, 79)
    sub15 = mat[np.ix_(idx_15, idx_15)]
    ck15 = ((np.arange(15)[:, None] + np.arange(15)[None, :]) % 2) * 0.48
    mat[np.ix_(idx_15, idx_15)] = 0.28 * sub15 + 0.72 * (99.45 - ck15) + rng.normal(0.0, 0.22, (15, 15))

    # Reference landmark 5: strong parallel dark ribbons connecting 15 toward 16..20
    for i in range(64, 79):
        for j in range(80, 92):
            if j in (81, 82, 84, 85, 87, 88):
                mat[i, j] += 0.85
            elif j in (80, 89, 91):
                mat[i, j] -= 0.38

    # Subtle paler apex and outer corner falloff matching reference
    apex_mask = (np.arange(n)[:, None] < 20) & (np.arange(n)[None, :] > 76)
    mat = np.where(apex_mask, mat - 0.35, mat)
    corner_r = (np.arange(n)[:, None] > 86) & (np.arange(n)[None, :] > 86)
    mat = np.where(corner_r, mat - 0.72, mat)

    noise = rng.normal(0.0, 0.24, size=(n, n))
    mat = 0.5 * (mat + mat.T) + 0.5 * (noise + noise.T)
    np.fill_diagonal(mat, 100.0)
    return np.clip(mat, 95.0, 100.0)


def _build_right_matrix(rng):
    """Build 58x58 symmetric pairwise identity matrix in [85.0, 100.0]."""
    # Groups: 3(7), 6(12), 8(10), 11(7), 13(7), 15(15) -> total 58
    n = 58
    mat = np.full((n, n), 88.8, dtype=float)
    mat += rng.normal(0.0, 0.35, size=(n, n))

    g3 = slice(0, 7)
    g6 = slice(7, 19)
    g8 = slice(19, 29)
    g11 = slice(29, 36)
    g13 = slice(36, 43)
    g15 = slice(43, 58)

    # Diagonal blocks
    # 3: very dark uniform purple
    mat[g3, g3] = rng.normal(99.3, 0.40, size=(7, 7))

    # 6: crisp iconic alternating checkerboard
    i6, j6 = np.meshgrid(np.arange(12), np.arange(12), indexing="ij")
    mat[g6, g6] = np.where((i6 + j6) % 2 == 0, 99.6, 89.8) + rng.normal(0.0, 0.50, size=(12, 12))

    # 8: medium-dark textured block
    i8, j8 = np.meshgrid(np.arange(10), np.arange(10), indexing="ij")
    b8 = 95.8 + 2.3 * ((i8 + j8) % 2 == 0) + 1.0 * ((i8 < 3) & (j8 < 3))
    b8[5:9, 2:7] -= 1.0
    mat[g8, g8] = b8 + rng.normal(0.0, 0.70, size=(10, 10))

    # 11: medium-rich purple block
    i11, j11 = np.meshgrid(np.arange(7), np.arange(7), indexing="ij")
    mat[g11, g11] = 95.5 + 1.4 * ((i11 + j11) % 2 == 0) + rng.normal(0.0, 0.55, size=(7, 7))

    # 13: dark uniform purple block
    mat[g13, g13] = rng.normal(99.1, 0.45, size=(7, 7))

    # 15: rich medium-purple mosaic block
    i15, j15 = np.meshgrid(np.arange(15), np.arange(15), indexing="ij")
    b15 = 94.8 + 1.9 * ((i15 % 3 == j15 % 3).astype(float)) + 0.95 * (((i15 + j15) % 2 == 0).astype(float))
    b15[1:5, 7:12] += 1.15
    b15[8:13, 1:5] -= 0.6
    mat[g15, g15] = b15 + rng.normal(0.0, 0.60, size=(15, 15))

    # Off-diagonal blocks matching exact reference shading
    i68, j68 = np.meshgrid(np.arange(12), np.arange(10), indexing="ij")
    mat[g6, g8] = 92.6 + 1.15 * ((i68 + j68) % 2 == 0) + rng.normal(0.0, 0.45, size=(12, 10))

    i1315, j1315 = np.meshgrid(np.arange(7), np.arange(15), indexing="ij")
    mat[g13, g15] = 93.0 + 1.05 * ((i1315 + j1315) % 2 == 0) + rng.normal(0.0, 0.42, size=(7, 15))

    # (3, 13..15[:9]): characteristic medium-lavender band near bottom-left edge
    mat[g3, slice(36, 52)] = 92.2 + rng.normal(0.0, 0.36, size=(7, 16))
    mat[g3, slice(52, 58)] = 89.2 + rng.normal(0.0, 0.30, size=(7, 6))

    # Delicate woven grid texture in the pale interior diamond
    for block_r, block_c in [(g3, g6), (g3, g8), (g3, g11), (g6, g11), (g6, g13), (g6, g15),
                             (g8, g11), (g8, g13), (g8, g15), (g11, g13), (g11, g15)]:
        sub = mat[block_r, block_c]
        nr, nc = sub.shape
        ir, ic = np.meshgrid(np.arange(nr), np.arange(nc), indexing="ij")
        row_tint = rng.normal(0.0, 0.25, size=(nr, 1))
        col_tint = rng.normal(0.0, 0.25, size=(1, nc))
        mat[block_r, block_c] = (
            88.9 + 0.48 * ((ir % 2) ^ (ic % 2)) + row_tint + col_tint + rng.normal(0.0, 0.24, size=(nr, nc))
        )

    iu = np.triu_indices(n, k=1)
    mat[(iu[1], iu[0])] = mat[iu]
    np.fill_diagonal(mat, 100.0)
    return np.clip(mat, 85.0, 100.0)


def _add_upright_triangle_heatmap(ax, mat, x_left, y_base, width, cmap, vmin, vmax):
    """Draw upper-triangle pairwise matrix pointing UP from base line y_base."""
    n = mat.shape[0]
    d = width / n
    norm = Normalize(vmin=vmin, vmax=vmax)
    verts = []
    colors = []
    for i in range(n):
        for j in range(i, n):
            cx = x_left + (i + j + 1.0) * 0.5 * d
            cy = y_base + (j - i) * 0.5 * d
            if i == j:
                poly = [
                    (cx - 0.5 * d, y_base),
                    (cx + 0.5 * d, y_base),
                    (cx, y_base + 0.5 * d),
                ]
            else:
                poly = [
                    (cx, cy - 0.5 * d),
                    (cx + 0.5 * d, cy),
                    (cx, cy + 0.5 * d),
                    (cx - 0.5 * d, cy),
                ]
            verts.append(poly)
            colors.append(cmap(norm(mat[i, j])))

    pc = PolyCollection(verts, facecolors=colors, edgecolors=colors, antialiased=True, linewidth=0.30)
    pc.set_zorder(2)
    ax.add_collection(pc)
    return d


def _add_inverted_triangle_heatmap(ax, mat, x_left, y_top, width, cmap, vmin, vmax):
    """Draw upper-triangle pairwise matrix pointing DOWN from top line y_top."""
    n = mat.shape[0]
    d = width / n
    norm = Normalize(vmin=vmin, vmax=vmax)
    verts = []
    colors = []
    for i in range(n):
        for j in range(i, n):
            cx = x_left + (i + j + 1.0) * 0.5 * d
            cy = y_top - (j - i) * 0.5 * d
            if i == j:
                poly = [
                    (cx - 0.5 * d, y_top),
                    (cx + 0.5 * d, y_top),
                    (cx, y_top - 0.5 * d),
                ]
            else:
                poly = [
                    (cx, cy + 0.5 * d),
                    (cx + 0.5 * d, cy),
                    (cx, cy - 0.5 * d),
                    (cx - 0.5 * d, cy),
                ]
            verts.append(poly)
            colors.append(cmap(norm(mat[i, j])))

    pc = PolyCollection(verts, facecolors=colors, edgecolors=colors, antialiased=True, linewidth=0.35)
    pc.set_zorder(2)
    ax.add_collection(pc)
    return d


def _draw_horizontal_colorbar(fig, ax, rect_data, cmap, vmin, vmax, label_left, label_right, title_text,
                              w_ref=1477.0, h_ref=665.0):
    """Draw a clean horizontal colorbar in data-coordinate rectangle (x0, y0, width, height)."""
    x0, y0, w, h = rect_data
    cb_ax = fig.add_axes([x0 / w_ref, y0 / h_ref, w / w_ref, h / h_ref])
    grad = np.linspace(0.0, 1.0, 256)[None, :]
    cb_ax.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, extent=[0, 1, 0, 1])
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_visible(False)

    # Labels below colorbar ends
    ax.text(x0, y0 - 8, label_left, ha="center", va="top", fontsize=9.8, color="#111111")
    ax.text(x0 + w, y0 - 8, label_right, ha="center", va="top", fontsize=9.8, color="#111111")
    # Title above colorbar
    ax.text(x0 + 0.5 * w, y0 + h + 11, title_text, ha="center", va="bottom",
            fontsize=10.2, color="#111111", linespacing=1.22)


def main():
    rng = np.random.default_rng(42)
    cmap = _resolve_colormap()

    w_ref, h_ref = 1477.0, 665.0
    fig = plt.figure(figsize=(10.0, 10.0 * h_ref / w_ref), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, w_ref)
    ax.set_ylim(0.0, h_ref)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible tiny white corner anchors to preserve exact 1477:665 aspect ratio under tight save
    ax.plot([4.0, w_ref - 4.0], [4.0, h_ref - 4.0], alpha=0.0, lw=0.0)

    # Header: bold panel letter + centered Chinese desensitized title + thin horizontal rule
    ax.text(82.0, 578.0, "H", ha="center", va="center", fontsize=25.0, fontweight="bold", color="#000000")
    ax.text(770.0, 570.0, "间隔模块：高一致性复合重复单元", ha="center", va="center",
            fontsize=18.5, color="#000000")
    ax.plot([126.0, 1413.0], [535.0, 535.0], color="#111111", lw=0.85, solid_capstyle="butt")

    # Shared triangle geometry (identical 45-45-90 triangles, interlocking with 70 px gap)
    tri_w = 771.0
    left_x0 = 149.0
    y_base = 112.0       # bottom edge of left triangle (553 px from top -> 665-553=112)
    right_x0 = 605.0
    y_top = y_base + 0.5 * tri_w  # 497.5 px (167.5 px from top)

    # 1) Left upright triangular heatmap (95 - 100)
    mat_left = _build_left_matrix(rng)
    d_left = _add_upright_triangle_heatmap(ax, mat_left, left_x0, y_base, tri_w, cmap, 95.0, 100.0)

    # Left bottom baseline ticks & staggered two-row group labels
    left_groups = [
        ("2",  2, 0), ("3",  2, 1), ("4",  2, 0), ("6",  2, 1), ("7",  2, 0),
        ("8",  2, 1), ("9",  2, 0), ("10", 2, 1), ("11", 2, 0),
        ("12", 26, 0), ("13", 18, 0), ("15", 18, 0),
        ("16", 6, 0), ("17", 2, 1), ("18", 2, 0), ("19", 2, 1), ("20", 4, 0),
    ]
    cursor = 0
    tick_positions = [left_x0]
    for label, count, tier in left_groups:
        start_x = left_x0 + cursor * d_left
        end_x = left_x0 + (cursor + count) * d_left
        mid_x = 0.5 * (start_x + end_x)
        cursor += count
        tick_positions.append(end_x)
        y_lbl = y_base - 12.0 if tier == 0 else y_base - 38.0
        ax.text(mid_x, y_lbl, label, ha="center", va="top", fontsize=9.8, color="#111111")

    for tx in tick_positions:
        ax.plot([tx, tx], [y_base, y_base - 7.5], color="#222222", lw=0.75, solid_capstyle="butt")

    # Left colorbar & title (in upper-left whitespace)
    _draw_horizontal_colorbar(
        fig, ax,
        rect_data=(163.0, 355.0, 132.0, 21.0),
        cmap=cmap, vmin=95.0, vmax=100.0,
        label_left="95", label_right="100",
        title_text="边缘间隔单元\n成对一致性",
        w_ref=w_ref, h_ref=h_ref,
    )

    # 2) Right inverted triangular heatmap (85 - 100)
    mat_right = _build_right_matrix(rng)
    d_right = _add_inverted_triangle_heatmap(ax, mat_right, right_x0, y_top, tri_w, cmap, 85.0, 100.0)

    # Right top ticks & labels
    right_groups = [
        ("3", 7), ("6", 12), ("8", 10), ("11", 7), ("13", 7), ("15", 15),
    ]
    cursor = 0
    r_ticks = [right_x0]
    for label, count in right_groups:
        start_x = right_x0 + cursor * d_right
        end_x = right_x0 + (cursor + count) * d_right
        mid_x = 0.5 * (start_x + end_x)
        cursor += count
        r_ticks.append(end_x)
        ax.text(mid_x, y_top + 11.0, label, ha="center", va="bottom", fontsize=10.5, color="#111111")

    for tx in r_ticks:
        ax.plot([tx, tx], [y_top, y_top + 8.5], color="#222222", lw=0.75, solid_capstyle="butt")

    # Right colorbar & title (in lower-right whitespace)
    _draw_horizontal_colorbar(
        fig, ax,
        rect_data=(1183.0, 168.0, 141.0, 22.0),
        cmap=cmap, vmin=85.0, vmax=100.0,
        label_left="85", label_right="100",
        title_text="内部间隔单元\n成对一致性",
        w_ref=w_ref, h_ref=h_ref,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.01, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
