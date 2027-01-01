import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.cluster.hierarchy import dendrogram

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_data() -> np.ndarray:
    """57 x 6 z-score matrix ordered to match reference bidirectional clustering."""
    rows = [
        [-1.33, -0.58, -0.95, 0.64, 1.08, 1.02],
        [-0.75, -0.83, -1.13, 0.31, 0.91, 1.32],
        [-0.92, -0.50, -1.29, 0.32, 0.96, 1.26],
        [-1.33, -0.67, -0.94, 0.92, 0.97, 1.02],
        [-0.83, -0.83, -0.92, 1.59, 0.91, -0.06],
        [-0.83, -0.92, -1.25, 0.99, 0.93, 0.80],
        [0.83, 0.25, 1.60, -0.69, -0.92, -0.90],
        [0.92, 0.33, 1.50, -1.28, -0.52, -0.66],
        [0.00, 1.58, 1.03, -0.79, -0.65, -0.90],
        [0.58, 0.25, 1.75, -0.96, -0.80, -0.72],
        [0.50, 1.17, 1.18, -1.04, -0.84, -0.84],
        [0.92, 1.33, 0.71, -0.75, -0.89, -1.02],
        [0.67, 0.92, 1.25, -1.42, -0.52, -0.66],
        [1.17, 0.42, 1.17, -1.26, -0.42, -0.78],
        [1.42, 0.67, 0.61, -1.31, -0.98, -0.18],
        [1.00, 0.16, 1.50, -1.28, -0.83, -0.36],
        [1.50, 0.33, 0.93, -1.05, -0.52, -0.90],
        [1.17, 0.00, 1.43, -0.87, -0.72, -0.90],
        [1.17, 0.33, 1.17, -1.38, -0.65, -0.42],
        [0.58, 0.50, 1.58, -1.13, -0.55, -0.78],
        [0.00, 1.79, 0.90, -0.86, -0.83, -0.69],
        [0.75, 1.33, 0.87, -0.80, -1.10, -1.06],
        [1.42, 0.25, 1.10, -1.14, -0.62, -0.78],
        [1.33, 1.00, 0.53, -0.94, -0.75, -1.02],
        [1.33, 0.92, 0.61, -1.24, -1.05, -0.42],
        [0.16, 1.66, 0.78, -0.86, -0.67, -0.96],
        [-0.67, -0.67, -1.12, 0.38, 0.54, 1.44],
        [-0.92, -0.92, -0.93, 1.23, 1.28, 0.06],
        [-1.42, -0.67, -0.85, 1.18, 0.79, 0.66],
        [0.67, 0.75, 1.34, -1.28, -0.53, -0.72],
        [0.42, 1.00, 1.26, -1.12, -0.52, -0.90],
        [1.25, 0.83, 0.86, -0.94, -1.06, -0.72],
        [0.33, 1.58, 0.94, -1.00, -0.98, -0.66],
        [0.67, 1.66, 0.29, -1.06, -0.57, -0.84],
        [1.17, 0.67, 1.01, -1.41, -0.80, -0.48],
        [1.58, 0.00, 1.10, -1.15, -0.62, -0.54],
        [0.50, -0.09, 1.93, -0.56, -0.92, -0.66],
        [0.75, 1.50, 0.61, -1.22, -0.98, -0.42],
        [0.25, 0.50, 1.83, -1.06, -0.87, -0.48],
        [-1.00, -0.92, -1.12, 0.72, 1.12, 1.05],
        [-0.92, -0.92, -1.04, 0.35, 1.12, 1.30],
        [-0.75, -0.83, -1.26, 1.25, 0.77, 0.67],
        [-1.17, -0.83, -1.03, 0.74, 1.17, 0.91],
        [0.25, 1.66, 0.87, -0.74, -1.12, -0.66],
        [-0.09, 1.66, 1.11, -0.96, -0.79, -0.66],
        [-0.25, 1.84, 0.78, -0.93, -0.59, -0.66],
        [0.92, 0.25, 1.50, -1.05, -0.52, -0.90],
        [0.16, 1.66, 0.87, -0.80, -1.05, -0.66],
        [1.00, 0.92, 1.01, -1.33, -0.79, -0.66],
        [0.09, 1.75, 0.86, -1.00, -0.93, -0.48],
        [0.58, 1.25, 0.88, -0.33, -1.00, -1.20],
        [0.58, 1.50, 0.78, -0.94, -1.05, -0.66],
        [-0.71, -0.98, -1.09, 0.70, 0.69, 1.15],
        [-0.83, -1.08, -1.10, 1.13, 0.93, 0.72],
        [1.50, 0.42, 0.85, -1.23, -0.65, -0.66],
        [0.92, 1.08, 0.95, -0.65, -1.13, -0.96],
        [-1.42, -0.75, -0.63, 0.58, 1.13, 0.96],
    ]
    return np.array(rows, dtype=float)


def _build_col_linkage() -> np.ndarray:
    """Linkage matrix for the 6 columns split into two balanced 3-column groups."""
    return np.array(
        [
            [1, 2, 0.46, 2],
            [4, 5, 0.50, 2],
            [0, 6, 0.73, 3],
            [3, 7, 0.76, 3],
            [8, 9, 1.00, 6],
        ],
        dtype=float,
    )


def _build_row_linkage(n_rows: int) -> np.ndarray:
    """Construct a valid hierarchical linkage matrix matching the reference leaf order (0..56)."""
    merges = []
    next_id = n_rows

    def merge(a: int, b: int, dist: float, count: int) -> int:
        nonlocal next_id
        merges.append([float(a), float(b), float(dist), float(count)])
        nid = next_id
        next_id += 1
        return nid

    def build_chain(leaves: list[int], base_d: float, step_d: float) -> tuple[int, int]:
        # Build nested right-to-left style balanced subclusters with authentic tight steps
        if len(leaves) == 1:
            return leaves[0], 1
        if len(leaves) == 2:
            return merge(leaves[0], leaves[1], base_d, 2), 2
        if len(leaves) == 3:
            c1, n1 = build_chain(leaves[:2], base_d, step_d)
            return merge(c1, leaves[2], base_d + step_d, n1 + 1), n1 + 1
        mid = len(leaves) // 2
        c1, n1 = build_chain(leaves[:mid], base_d, step_d * 0.7)
        c2, n2 = build_chain(leaves[mid:], base_d + step_d * 0.25, step_d * 0.7)
        d = base_d + step_d * (0.9 + 0.12 * len(leaves))
        return merge(c1, c2, d, n1 + n2), n1 + n2

    # Reference visual clusters (from top leaf 0 to bottom leaf 56)
    g_top, n_top = build_chain(list(range(0, 6)), 0.025, 0.015)
    g_mid_a1, n_ma1 = build_chain(list(range(6, 10)), 0.025, 0.018)
    g_mid_a2, n_ma2 = build_chain(list(range(10, 17)), 0.018, 0.014)
    g_mid_a3, n_ma3 = build_chain(list(range(17, 26)), 0.018, 0.013)
    g_a23 = merge(g_mid_a2, g_mid_a3, 0.068, n_ma2 + n_ma3)
    n_a23 = n_ma2 + n_ma3

    g_b1, n_b1 = build_chain(list(range(26, 29)), 0.022, 0.014)
    g_b2, n_b2 = build_chain(list(range(29, 39)), 0.016, 0.012)
    g_b3, n_b3 = build_chain(list(range(39, 43)), 0.020, 0.014)
    g_b4, n_b4 = build_chain(list(range(43, 52)), 0.018, 0.012)

    g_low1 = merge(g_b1, g_b2, 0.072, n_b1 + n_b2)
    n_low1 = n_b1 + n_b2
    g_low2 = merge(g_b3, g_b4, 0.068, n_b3 + n_b4)
    n_low2 = n_b3 + n_b4
    g_low_main = merge(g_low1, g_low2, 0.115, n_low1 + n_low2)
    n_low_main = n_low1 + n_low2

    g_core_mid = merge(g_a23, g_low_main, 0.185, n_a23 + n_low_main)
    n_core_mid = n_a23 + n_low_main

    g_top_a1 = merge(g_top, g_mid_a1, 0.135, n_top + n_ma1)
    n_top_a1 = n_top + n_ma1

    g_main = merge(g_top_a1, g_core_mid, 0.305, n_top_a1 + n_core_mid)
    n_main = n_top_a1 + n_core_mid

    # Bottom 3 outgroup blocks forming the classic staircase trunk
    g_o1, n_o1 = build_chain([52, 53], 0.035, 0.015)
    g_o2, n_o2 = build_chain([54, 55], 0.045, 0.015)

    g_with_o1 = merge(g_main, g_o1, 0.455, n_main + n_o1)
    n_with_o1 = n_main + n_o1
    g_with_o2 = merge(g_with_o1, g_o2, 0.665, n_with_o1 + n_o2)
    n_with_o2 = n_with_o1 + n_o2

    g_root = merge(g_with_o2, 56, 0.995, n_with_o2 + 1)
    _ = g_root

    # Ensure strictly non-decreasing merge distances required by scipy dendrogram
    arr = np.array(merges, dtype=float)
    # Build proper topological post-order heights strictly respecting child < parent
    depths = {}
    for i in range(n_rows):
        depths[i] = 0.0
    for idx in range(len(arr)):
        a, b = int(arr[idx, 0]), int(arr[idx, 1])
        min_parent = max(depths[a], depths[b]) + 0.008
        if arr[idx, 2] < min_parent:
            arr[idx, 2] = min_parent
        depths[n_rows + idx] = arr[idx, 2]

    # Normalize maximum height to 1.0
    arr[:, 2] = arr[:, 2] / arr[:, 2].max()
    # Reorder by distance? No, dendrogram accepts monotonic if we sort only independent merges carefully.
    # SciPy only requires Z[:, 2] monotonic non-decreasing across rows.
    # Perform topological sort ordered by merge distance.
    n_merges = len(arr)
    children = {n_rows + i: (int(arr[i, 0]), int(arr[i, 1])) for i in range(n_merges)}
    dist_map = {n_rows + i: arr[i, 2] for i in range(n_merges)}
    count_map = {i: 1 for i in range(n_rows)}
    for i in range(n_merges):
        count_map[n_rows + i] = int(arr[i, 3])

    ready = []
    done = set(range(n_rows))
    pending = set(children.keys())

    def is_ready(nid: int) -> bool:
        a, b = children[nid]
        return a in done and b in done

    for nid in list(pending):
        if is_ready(nid):
            ready.append(nid)
            pending.remove(nid)

    sorted_rows = []
    id_remap = {i: i for i in range(n_rows)}
    curr_next = n_rows
    while ready:
        ready.sort(key=lambda x: (dist_map[x], x))
        nid = ready.pop(0)
        a, b = children[nid]
        d = dist_map[nid]
        if sorted_rows and d < sorted_rows[-1][2]:
            d = sorted_rows[-1][2]
        sorted_rows.append([float(id_remap[a]), float(id_remap[b]), float(d), float(count_map[nid])])
        id_remap[nid] = curr_next
        curr_next += 1
        done.add(nid)
        for p in list(pending):
            if is_ready(p):
                ready.append(p)
                pending.remove(p)

    return np.array(sorted_rows, dtype=float)


def _resolve_theme():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_pos = cmap(0.88)
        c_neg = cmap(0.12)
        return cmap, c_pos, c_neg
    if env_pal or env_custom:
        pal = get_palette("auto")
        c_neg = pal[0]
        c_pos = pal[1] if len(pal) > 1 else "#D62728"
        cmap = LinearSegmentedColormap.from_list("custom_div", [c_neg, "#FFFFFF", c_pos], N=256)
        return cmap, c_pos, c_neg

    # Exact default reference colors: pure blue -> white -> pure red
    cmap = LinearSegmentedColormap.from_list("ref_bwr", ["#0000FF", "#FFFFFF", "#FF0000"], N=256)
    return cmap, "#FF0000", "#0000FF"


def main() -> None:
    data = _build_data()
    n_rows, n_cols = data.shape
    cmap, c_high, c_low = _resolve_theme()

    # Exact 743 x 519 aspect ratio (ar = 1.4316) with native whitespace preserved
    fig = plt.figure(figsize=(7.43, 5.19), facecolor="#FFFFFF")
    ax_canvas = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_canvas.set_xlim(0, 1)
    ax_canvas.set_ylim(0, 1)
    ax_canvas.axis("off")
    ax_canvas.add_patch(
        plt.Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=0.2)
    )

    # Layout coordinates mapped tightly from reference measurements
    hm_left, hm_bottom, hm_width, hm_height = 0.357, 0.091, 0.498, 0.678

    # Heatmap axis
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    ax_hm.imshow(
        data,
        aspect="auto",
        cmap=cmap,
        vmin=-2.0,
        vmax=2.0,
        interpolation="nearest",
        origin="upper",
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # Bottom group underlines (two crisp black bars under left 3 and right 3 columns)
    ax_bar = fig.add_axes([hm_left, hm_bottom - 0.020, hm_width, 0.015])
    ax_bar.set_xlim(0, n_cols)
    ax_bar.set_ylim(0, 1)
    ax_bar.axis("off")
    ax_bar.plot([0.04, 2.94], [0.55, 0.55], color="#000000", linewidth=2.0, solid_capstyle="butt")
    ax_bar.plot([3.06, 5.96], [0.55, 0.55], color="#000000", linewidth=2.0, solid_capstyle="butt")

    # Top column dendrogram
    Z_col = _build_col_linkage()
    ax_top = fig.add_axes([hm_left, hm_bottom + hm_height + 0.011, hm_width, 0.125])
    dendrogram(
        Z_col,
        ax=ax_top,
        orientation="top",
        color_threshold=0,
        above_threshold_color="#1A1A1A",
        no_labels=True,
    )
    ax_top.set_xlim(0, n_cols * 10)
    ax_top.set_ylim(0, 1.04)
    ax_top.axis("off")
    for coll in ax_top.collections:
        coll.set_linewidth(0.75)

    # Left row dendrogram
    Z_row = _build_row_linkage(n_rows)
    ax_left = fig.add_axes([0.132, hm_bottom, hm_left - 0.132 - 0.005, hm_height])
    dendrogram(
        Z_row,
        ax=ax_left,
        orientation="left",
        color_threshold=0,
        above_threshold_color="#1A1A1A",
        no_labels=True,
    )
    # Reverse y so leaf 0 aligns with heatmap top row (row 0)
    ax_left.set_ylim(n_rows * 10, 0)
    ax_left.set_xlim(1.04, 0)
    ax_left.axis("off")
    for coll in ax_left.collections:
        coll.set_linewidth(0.65)

    # Wait: scipy orientation='left' orders leaves 0 at bottom (y=5) to 56 at top (y=565).
    # Setting ylim(n_rows*10, 0) flips leaf 0 to top!

    # Right-side callout annotations (desensitized concise labels with original geometry & colors)
    ax_ann = fig.add_axes([hm_left + hm_width, hm_bottom, 0.985 - (hm_left + hm_width), hm_height])
    ax_ann.set_xlim(0, 1)
    ax_ann.set_ylim(n_rows, 0)
    ax_ann.axis("off")

    # (row_anchor, text_y, label, color)
    annotations = [
        (3.4, 3.4, "变量 R2", c_high),
        (22.4, 22.4, "变量 B1", c_low),
        (40.4, 37.1, "变量 P3", c_high),
        (40.4, 40.4, "变量 D1", c_high),
        (40.4, 43.9, "变量 P2", c_high),
    ]
    for r_y, t_y, text, col in annotations:
        ax_ann.plot([0.04, 0.18], [r_y, t_y], color=col, linewidth=1.2, solid_capstyle="round")
        ax_ann.text(
            0.21,
            t_y,
            text,
            color=col,
            fontsize=10.5,
            fontstyle="italic",
            va="center",
            ha="left",
        )

    # Colorbar on upper left
    cb_left, cb_bottom, cb_width, cb_height = 0.133, 0.574, 0.025, 0.188
    ax_cb = fig.add_axes([cb_left, cb_bottom, cb_width, cb_height])
    grad = np.linspace(2.0, -2.0, 256).reshape(256, 1)
    ax_cb.imshow(grad, aspect="auto", cmap=cmap, vmin=-2.0, vmax=2.0, extent=[0, 1, -2.0, 2.0])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([-2, -1, 0, 1, 2])
    ax_cb.yaxis.tick_right()
    ax_cb.set_yticklabels(["−2", "−1", "0", "1", "2"], fontsize=11.5, color="#000000")
    ax_cb.tick_params(axis="y", length=0, pad=5)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    # Thin subtle white inward tick marks on colorbar edges matching reference
    for tv in [-2, -1, 0, 1, 2]:
        edge_y = tv
        if tv == 2:
            edge_y = 1.94
        elif tv == -2:
            edge_y = -1.94
        ax_cb.plot([0.0, 0.20], [edge_y, edge_y], color="#FFFFFF", linewidth=0.9, alpha=0.85)
        ax_cb.plot([0.80, 1.0], [edge_y, edge_y], color="#FFFFFF", linewidth=0.9, alpha=0.85)

    # Colorbar title
    fig.text(
        cb_left + cb_width * 0.72,
        cb_bottom + cb_height + 0.018,
        "$z$ 分数",
        fontsize=10.5,
        ha="center",
        va="bottom",
        color="#000000",
    )

    # Top-left panel label "a"
    fig.text(0.056, 0.900, "a", fontsize=19, fontweight="bold", ha="left", va="center", color="#000000")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
