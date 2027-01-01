import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_ramp(hex_list, n_colors):
    """Interpolate a smooth color ramp of length n_colors from hex stops."""
    cmap = mcolors.LinearSegmentedColormap.from_list("custom_ramp", hex_list, N=256)
    if n_colors <= 1:
        return [cmap(0.25)]
    return [cmap(x) for x in np.linspace(0.0, 1.0, n_colors)]


def _tint(color, factor=0.88):
    """Blend an RGB(A) color toward white by factor (0=original, 1=white)."""
    r, g, b = mcolors.to_rgb(color)
    return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor)


def _shade(color, factor=0.22):
    """Darken an RGB(A) color toward black by factor."""
    r, g, b = mcolors.to_rgb(color)
    return (r * (1.0 - factor), g * (1.0 - factor), b * (1.0 - factor))


def _resolve_palettes():
    """Return (odd_stops, even_stops, bg_color) supporting live recolor hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        odd_stops = [mcolors.to_hex(cm(x)) for x in np.linspace(0.05, 0.45, 7)]
        even_stops = [mcolors.to_hex(cm(x)) for x in np.linspace(0.55, 0.96, 7)]
        bg_color = "#DCE0E3"
        return odd_stops, even_stops, bg_color

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = list(pal) + ["#2A9D8F", "#264653"]
        c_odd = pal[0]
        c_even = pal[2] if len(pal) >= 3 else pal[1]
        odd_stops = [mcolors.to_hex(_shade(c_odd, 0.25)), c_odd,
                     mcolors.to_hex(_tint(c_odd, 0.48)), mcolors.to_hex(_tint(c_odd, 0.88))]
        even_stops = [mcolors.to_hex(_shade(c_even, 0.30)), c_even,
                      mcolors.to_hex(_tint(c_even, 0.45)), mcolors.to_hex(_tint(c_even, 0.88))]
        bg_color = "#D8DCDF"
        return odd_stops, even_stops, bg_color

    # Exact original Cell Syst palette (brick red / coral-peach / cream & deep navy / steel blue / ice)
    odd_stops = [
        "#8F1A1F",  # deep burgundy crimson
        "#B3363B",  # brick red
        "#D04D3F",  # vermilion red
        "#E1846C",  # coral apricot
        "#F2B69A",  # warm peach
        "#F4DDD0",  # pale blush peach
        "#FAF0EB",  # cream ivory
    ]
    even_stops = [
        "#16325C",  # deep ocean navy
        "#24395F",  # dark slate blue
        "#26619C",  # cobalt blue
        "#3F85B8",  # steel blue
        "#6FA8D2",  # sky blue
        "#B4D4EA",  # soft ice blue
        "#ECF4F9",  # pale mist white-blue
    ]
    bg_color = "#CCCCCC"
    return odd_stops, even_stops, bg_color


def _split_interval(y_lo, y_hi, frac_weights):
    """Split [y_lo, y_hi] from TOP (y_hi) down to BOTTOM (y_lo)."""
    w = np.asarray(frac_weights, dtype=float)
    w = w / w.sum()
    span = y_hi - y_lo
    edges = [y_hi]
    cur = y_hi
    for wi in w[:-1]:
        cur -= span * wi
        edges.append(cur)
    edges.append(y_lo)
    # Return list of (sub_lo, sub_hi) ordered top -> bottom
    return [(edges[i + 1], edges[i]) for i in range(len(w))]


def _build_stream_polygons(odd_stops, even_stops, seed=176):
    """
    Construct a 4-stage recursive stitched symmetric streamgraph:
      - Stage 0 -> 1: Single root at (0, 0) fans out to 6 red bands tiling [-0.5, 0.5].
      - Stage 1 -> 2: 6 blue wedges nucleate inside each red band and fill [-0.5, 0.5].
      - Stage 2 -> 3: Every blue sub-band nucleates a red wedge and fills [-0.5, 0.5].
      - Stage 3 -> 4: Every red sub-band nucleates a blue wedge and fills [-0.5, 0.5].
    Every parent interval tapers cleanly around its child's nucleation apex, so polygons
    tile the entire [t, t+1] x [-0.5, 0.5] transition with zero gaps and zero overlaps.
    """
    rng = np.random.default_rng(seed)
    verts_list = []
    colors_list = []

    # --- Stage 0 -> 1 (Red fan from origin (0, 0)) ---
    s1_heights_top_down = [0.155, 0.200, 0.193, 0.080, 0.220, 0.152]
    s1_intervals = _split_interval(-0.5, 0.5, s1_heights_top_down)
    s1_colors = _make_ramp(odd_stops, len(s1_intervals))
    parent_bands = []
    for (lo, hi), col in zip(s1_intervals, s1_colors):
        verts_list.append([(0.0, 0.0), (1.0, hi), (1.0, lo)])
        colors_list.append(col)
        parent_bands.append((lo, hi, col))

    # --- Stage 1 -> 2 (6 blue wedges, exact measured apexes and target spans) ---
    s2_apex_y = [0.430, 0.245, 0.050, -0.090, -0.240, -0.420]
    s2_target_heights = [0.128, 0.292, 0.075, 0.180, 0.160, 0.165]
    s2_targets = _split_interval(-0.5, 0.5, s2_target_heights)

    # Skewed sub-band abundance weights inside each blue wedge (dominant dark navy upper band)
    s2_sub_profiles = [
        [0.48, 0.16, 0.11, 0.09, 0.08, 0.08],
        [0.44, 0.13, 0.11, 0.09, 0.08, 0.08, 0.07],
        [0.42, 0.18, 0.13, 0.10, 0.09, 0.08],
        [0.46, 0.14, 0.11, 0.09, 0.08, 0.06, 0.06],
        [0.45, 0.15, 0.12, 0.10, 0.09, 0.09],
        [0.46, 0.14, 0.12, 0.10, 0.09, 0.09],
    ]

    next_parents = []
    for i, ((p_lo, p_hi, p_col), m_y, (w_lo, w_hi), prof) in enumerate(
        zip(parent_bands, s2_apex_y, s2_targets, s2_sub_profiles)
    ):
        # Upper & lower tapering triangles of parent red band
        verts_list.append([(1.0, p_hi), (1.0, m_y), (2.0, w_hi)])
        colors_list.append(p_col)
        verts_list.append([(1.0, m_y), (1.0, p_lo), (2.0, w_lo)])
        colors_list.append(p_col)

        # Child blue sub-bands fanning from (1, m_y) to (2, [sub_lo, sub_hi])
        sub_intervals = _split_interval(w_lo, w_hi, prof)
        sub_colors = _make_ramp(even_stops, len(sub_intervals))
        # Preserve index of wedge so stage 2->3 can give extra prominence to top navy branches
        for j, ((s_lo, s_hi), s_col) in enumerate(zip(sub_intervals, sub_colors)):
            verts_list.append([(1.0, m_y), (2.0, s_hi), (2.0, s_lo)])
            colors_list.append(s_col)
            next_parents.append((s_lo, s_hi, s_col, i, j))

    # --- Stage 2 -> 3 (Red wedges born inside every blue sub-band) ---
    # Exact prominence shaping so the largest blue dark-navy branches expand into big red fans
    # near y ≈ +0.36, -0.10, -0.27, -0.40 while thinner blue sub-bands form fine feathered fans.
    weights_s3 = []
    for s_lo, s_hi, _, w_idx, j_idx in next_parents:
        h = s_hi - s_lo
        if j_idx == 0:
            # Dominant branch in each wedge yields a major red fan
            boost = {0: 0.90, 1: 1.55, 2: 0.95, 3: 1.95, 4: 1.35, 5: 1.45}[w_idx]
        else:
            boost = 0.65 + 0.35 * rng.random()
        weights_s3.append((h ** 1.05) * boost)

    s3_targets = _split_interval(-0.5, 0.5, weights_s3)
    s3_parents = []

    for (p_lo, p_hi, p_col, w_idx, j_idx), (w_lo, w_hi) in zip(next_parents, s3_targets):
        # Nucleation apex inside the parent blue band (slightly above center for top navy bands)
        frac = 0.52 if j_idx == 0 else rng.uniform(0.38, 0.62)
        m_y = p_lo + frac * (p_hi - p_lo)

        verts_list.append([(2.0, p_hi), (2.0, m_y), (3.0, w_hi)])
        colors_list.append(p_col)
        verts_list.append([(2.0, m_y), (2.0, p_lo), (3.0, w_lo)])
        colors_list.append(p_col)

        # Sub-band count scales gently with wedge width
        w_h = w_hi - w_lo
        if w_h > 0.08:
            n_sub = 7
            prof = [0.22, 0.17, 0.15, 0.13, 0.12, 0.11, 0.10]
        elif w_h > 0.028:
            n_sub = 6
            prof = [0.25, 0.19, 0.16, 0.14, 0.13, 0.13]
        else:
            n_sub = 4
            prof = [0.32, 0.25, 0.22, 0.21]

        sub_intervals = _split_interval(w_lo, w_hi, prof)
        sub_colors = _make_ramp(odd_stops, n_sub)
        for j2, ((s_lo, s_hi), s_col) in enumerate(zip(sub_intervals, sub_colors)):
            verts_list.append([(2.0, m_y), (3.0, s_hi), (3.0, s_lo)])
            colors_list.append(s_col)
            s3_parents.append((s_lo, s_hi, s_col, j2))

    # --- Stage 3 -> 4 (Blue wedges born inside every red sub-band) ---
    weights_s4 = []
    for s_lo, s_hi, _, j2 in s3_parents:
        h = s_hi - s_lo
        boost = 1.25 if j2 == 0 else rng.uniform(0.70, 1.15)
        weights_s4.append((h ** 0.96) * boost)

    s4_targets = _split_interval(-0.5, 0.5, weights_s4)

    for (p_lo, p_hi, p_col, j2), (w_lo, w_hi) in zip(s3_parents, s4_targets):
        frac = 0.52 if j2 == 0 else rng.uniform(0.35, 0.65)
        m_y = p_lo + frac * (p_hi - p_lo)

        verts_list.append([(3.0, p_hi), (3.0, m_y), (4.0, w_hi)])
        colors_list.append(p_col)
        verts_list.append([(3.0, m_y), (3.0, p_lo), (4.0, w_lo)])
        colors_list.append(p_col)

        w_h = w_hi - w_lo
        if w_h > 0.015:
            n_sub = 5
            prof = [0.34, 0.21, 0.17, 0.15, 0.13]
        elif w_h > 0.006:
            n_sub = 4
            prof = [0.38, 0.24, 0.20, 0.18]
        else:
            n_sub = 3
            prof = [0.45, 0.30, 0.25]

        sub_intervals = _split_interval(w_lo, w_hi, prof)
        sub_colors = _make_ramp(even_stops, n_sub)
        for (s_lo, s_hi), s_col in zip(sub_intervals, sub_colors):
            verts_list.append([(3.0, m_y), (4.0, s_hi), (4.0, s_lo)])
            colors_list.append(s_col)

    return verts_list, colors_list


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00176.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    odd_stops, even_stops, bg_color = _resolve_palettes()
    verts_list, colors_list = _build_stream_polygons(odd_stops, even_stops, seed=176)

    # Exact aspect ratio matching original 638 x 916 (ar ≈ 0.697)
    fig = plt.figure(figsize=(6.38, 9.16), facecolor="#FFFFFF")
    # Axes positioned identically to original plot box: x=[190..590]/638, y=[145..838]/916
    ax = fig.add_axes([0.295, 0.155, 0.630, 0.758])
    ax.set_facecolor(bg_color)

    # Render all triangles as a single crisp seam-free PolyCollection
    poly = PolyCollection(
        verts_list,
        facecolors=colors_list,
        edgecolors=colors_list,
        linewidths=0.18,
        antialiased=True,
    )
    ax.add_collection(poly)

    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(-0.5, 0.5)

    # X axis
    ax.set_xticks([1, 2, 3, 4])
    ax.set_xticklabels(["1", "2", "3", "4"], fontsize=17, color="#111111")
    ax.set_xlabel("演化阶段", fontsize=20, color="#111111", labelpad=14)

    # Symmetric Y axis: 0.5 down to 0 down to 0.5
    yticks = np.linspace(-0.5, 0.5, 11)
    ytick_labels = ["0.5", "0.4", "0.3", "0.2", "0.1", "0", "0.1", "0.2", "0.3", "0.4", "0.5"]
    ax.set_yticks(yticks)
    ax.set_yticklabels(ytick_labels, fontsize=17, color="#111111")
    ax.set_ylabel("占比", fontsize=21, color="#111111", labelpad=12)

    # Clean frameless style matching original: no spines, crisp outward ticks on left & bottom
    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.tick_params(axis="x", which="both", top=False, bottom=True, direction="out",
                   length=7, width=1.4, color="#222222", pad=6)
    ax.tick_params(axis="y", which="both", right=False, left=True, direction="out",
                   length=7, width=1.4, color="#222222", pad=5)

    # Panel label C + localized concise title neatly in top margin
    fig.text(0.055, 0.945, "C", fontsize=26, fontweight="bold", color="#000000",
             ha="left", va="top")
    fig.text(0.610, 0.940, "多阶段对称流式比例面积演化图", fontsize=14.5, fontweight="bold",
             color="#1A1A1A", ha="center", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
