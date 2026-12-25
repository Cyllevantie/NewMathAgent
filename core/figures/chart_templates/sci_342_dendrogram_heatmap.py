import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_luminance(color_hex: str) -> float:
    c = color_hex.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16) / 255.0, int(c[2:4], 16) / 255.0, int(c[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _build_default_cmap() -> LinearSegmentedColormap:
    stops = [
        (0.00, "#FDFBD0"),
        (0.14, "#E9F3C4"),
        (0.28, "#C7E6BE"),
        (0.42, "#87CEC0"),
        (0.56, "#4BB2C2"),
        (0.70, "#3186BA"),
        (0.84, "#2B56A3"),
        (1.00, "#23308D"),
    ]
    return LinearSegmentedColormap.from_list("nma_ylgnbu_exact", stops, N=256)


def _generate_matrix(seed: int = 342) -> np.ndarray:
    rng = np.random.default_rng(seed)
    # Row counts for 9 diagonal blocks (clusters ordered as 5, 3, 1, 9, 8, 7, 2, 6, 4)
    block_sizes = [20, 11, 22, 19, 15, 16, 15, 13, 13]
    n_rows = sum(block_sizes)
    n_cols = 9

    # Realistic cross-cluster background correlation structure matching reference visual texture
    # Columns: 0='5', 1='3', 2='1', 3='9', 4='8', 5='7', 6='2', 7='6', 8='4'
    bg_affinity = np.array(
        [
            # to:  5     3     1     9     8     7     2     6     4
            [0.95, 0.44, 0.34, 0.14, 0.28, 0.24, 0.10, 0.30, 0.26],  # block 5
            [0.32, 0.95, 0.56, 0.16, 0.22, 0.26, 0.14, 0.22, 0.24],  # block 3
            [0.24, 0.48, 0.95, 0.08, 0.12, 0.18, 0.12, 0.09, 0.15],  # block 1
            [0.10, 0.08, 0.10, 0.96, 0.14, 0.10, 0.06, 0.08, 0.09],  # block 9
            [0.16, 0.14, 0.10, 0.12, 0.95, 0.16, 0.10, 0.14, 0.16],  # block 8
            [0.14, 0.12, 0.08, 0.10, 0.24, 0.95, 0.36, 0.32, 0.28],  # block 7
            [0.22, 0.18, 0.18, 0.08, 0.26, 0.42, 0.95, 0.52, 0.48],  # block 2
            [0.14, 0.16, 0.10, 0.10, 0.24, 0.34, 0.56, 0.95, 0.62],  # block 6
            [0.16, 0.14, 0.12, 0.08, 0.26, 0.32, 0.46, 0.58, 0.95],  # block 4
        ]
    )

    mat = np.zeros((n_rows, n_cols), dtype=float)
    r0 = 0
    for b_idx, sz in enumerate(block_sizes):
        r1 = r0 + sz
        base = np.broadcast_to(bg_affinity[b_idx], (sz, n_cols)).copy()
        noise = rng.normal(0.0, 0.16, size=(sz, n_cols))
        # Sparse horizontal co-activation streaks across non-peak columns
        streak_mask = rng.random((sz, n_cols)) < 0.11
        noise[streak_mask] += rng.uniform(0.18, 0.42, size=streak_mask.sum())
        # Quiet rows stay sharper around their peak column
        quiet_mask = (rng.random((sz, n_cols)) < 0.18) & (np.arange(n_cols)[None, :] != b_idx)
        noise[quiet_mask] -= rng.uniform(0.12, 0.26, size=quiet_mask.sum())

        block = np.clip(base + noise, 0.0, 1.0)
        # Keep the diagonal peak column strongly dark blue with mild realistic jitter
        peak_vals = rng.uniform(0.88, 1.00, size=sz)
        block[:, b_idx] = peak_vals

        # Subtle cross-column spillover at block transitions (matches reference)
        if b_idx == 0:
            block[0:10, 0] = rng.uniform(0.92, 1.00, size=10)
            block[10:15, 2] = np.clip(block[10:15, 2] + 0.18, 0.0, 0.85)
        elif b_idx == 1:
            block[0:4, 2] = np.clip(block[0:4, 2] + 0.20, 0.0, 0.85)
        elif b_idx == 3:
            # Occasional high row in cluster 8 adjacent to block 9
            block[2:4, 4] = rng.uniform(0.68, 0.88, size=2)
            # Keep background in block 9 cleanly pale yellow
            other = [c for c in range(n_cols) if c != 3]
            block[:, other] = np.clip(block[:, other] * 0.62, 0.0, 0.55)
        elif b_idx == 4:
            block[-2:, 5:9] = np.clip(block[-2:, 5:9] + 0.35, 0.0, 0.90)
        elif b_idx == 6:
            block[:, 5] = np.clip(block[:, 5] + 0.12, 0.0, 0.92)
        elif b_idx == 7:
            block[:, 8] = np.clip(block[:, 8] + 0.12, 0.0, 0.95)

        # Row-wise min-max normalization like scaled response heatmaps
        rmin = block.min(axis=1, keepdims=True)
        rmax = block.max(axis=1, keepdims=True)
        block = (block - rmin) / np.maximum(rmax - rmin, 1e-6)
        mat[r0:r1] = block
        r0 = r1

    # Add a few crisp isolated cross-block horizontal marker bands for organic authenticity
    for r_idx, c_idx, val in [
        (24, 3, 0.72),
        (35, 0, 0.64),
        (46, 8, 0.68),
        (51, 3, 0.74),
        (71, 4, 0.78),
        (86, 5, 0.82),
        (109, 2, 0.76),
        (118, 4, 0.70),
        (127, 0, 0.82),
        (132, 3, 0.84),
        (141, 1, 0.74),
    ]:
        mat[r_idx, c_idx] = val

    return mat


def _draw_dendrogram(ax) -> None:
    """Draw exact hierarchical clustering dendrogram matching reference topology."""
    ax.set_xlim(0, 9)
    ax.set_ylim(0.0, 1.08)
    ax.axis("off")

    def link(x1: float, y1: float, x2: float, y2: float, h: float) -> tuple[float, float]:
        ax.plot([x1, x1, x2, x2], [y1, h, h, y2], color="#222222", lw=1.05, solid_capstyle="butt", clip_on=False)
        return (x1 + x2) / 2.0, h

    # Leaf centers correspond to columns 0..8 -> clusters 5, 3, 1, 9, 8, 7, 2, 6, 4
    # Left subtree: (5, (3, 1))
    m31, h31 = link(1.5, 0.0, 2.5, 0.0, 0.19)
    m531, h531 = link(0.5, 0.0, m31, h31, 0.41)

    # Right subtree: (9, (8, (7, (2, (6, 4)))))
    m64, h64 = link(7.5, 0.0, 8.5, 0.0, 0.05)
    m264, h264 = link(6.5, 0.0, m64, h64, 0.10)
    m7264, h7264 = link(5.5, 0.0, m264, h264, 0.18)
    m8_r, h8_r = link(4.5, 0.0, m7264, h7264, 0.62)
    m9_r, h9_r = link(3.5, 0.0, m8_r, h8_r, 0.93)

    # Root join
    link(m531, h531, m9_r, h9_r, 1.00)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )

    recolor_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_box_colors = [
        "#F8D480",  # 5
        "#7CC8A2",  # 3
        "#A1D171",  # 1
        "#1A7637",  # 9
        "#4CA5AC",  # 8
        "#5E4F9F",  # 7
        "#C86778",  # 2
        "#A44694",  # 6
        "#AA97CE",  # 4
    ]
    if recolor_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 9:
            pal = (pal * ((9 // max(len(pal), 1)) + 1))[:9]
        box_colors = pal[:9]
    else:
        box_colors = default_box_colors

    cmap = plt.get_cmap(recolor_cmap) if recolor_cmap else _build_default_cmap()

    fig = plt.figure(figsize=(4.82, 6.61), facecolor="#FFFFFF")

    # Exact proportional axes layout matched to reference (482x661, ar=0.729)
    hm_left, hm_width = 0.110, 0.527
    hm_bottom, hm_height = 0.102, 0.692
    box_bottom, box_height = 0.802, 0.036
    dend_bottom, dend_height = 0.840, 0.078

    ax_dend = fig.add_axes([hm_left, dend_bottom, hm_width, dend_height])
    ax_box = fig.add_axes([hm_left, box_bottom, hm_width, box_height])
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])
    ax_cb = fig.add_axes([hm_left + 0.033, 0.065, 0.240, 0.025])

    # 1. Dendrogram
    _draw_dendrogram(ax_dend)

    # 2. Cluster color strip with labels
    cluster_labels = ["5", "3", "1", "9", "8", "7", "2", "6", "4"]
    ax_box.set_xlim(0, 9)
    ax_box.set_ylim(0, 1)
    ax_box.axis("off")
    for idx, (lbl, col) in enumerate(zip(cluster_labels, box_colors)):
        rect = Rectangle(
            (idx, 0),
            1.0,
            1.0,
            facecolor=col,
            edgecolor="#111111",
            linewidth=1.05,
            clip_on=False,
        )
        ax_box.add_patch(rect)
        lum = _hex_luminance(col) if isinstance(col, str) and col.startswith("#") else 0.6
        txt_col = "#FFFFFF" if (recolor_palette and lum < 0.35) else "#111111"
        ax_box.text(
            idx + 0.5,
            0.48,
            lbl,
            ha="center",
            va="center",
            fontsize=11.5,
            fontweight="normal",
            color=txt_col,
        )

    # 3. Heatmap
    data = _generate_matrix(seed=342)
    im = ax_hm.imshow(
        data,
        aspect="auto",
        interpolation="nearest",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
    )
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for spine in ax_hm.spines.values():
        spine.set_visible(False)

    # Right-side desensitized Chinese metric ticks (aligned to exact reference relative positions)
    n_rows = data.shape[0]
    markers = [
        (0.107, "稳态偏移"),
        (0.214, "通道增益"),
        (0.272, "梯度特征"),
        (0.321, "脉冲响应"),
        (0.456, "相位耦合"),
        (0.569, "带宽裕度"),
        (0.669, "瞬态速率"),
        (0.768, "收敛基线"),
    ]
    for rel_y, label in markers:
        row_y = rel_y * (n_rows - 1)
        ax_hm.plot(
            [8.55, 9.38],
            [row_y, row_y],
            color="#222222",
            lw=0.95,
            clip_on=False,
        )
        ax_hm.text(
            9.62,
            row_y,
            label,
            ha="left",
            va="center",
            fontsize=11.0,
            color="#111111",
            clip_on=False,
        )

    # 4. Horizontal colorbar at bottom-left
    cb = fig.colorbar(im, cax=ax_cb, orientation="horizontal")
    cb.outline.set_visible(False)
    cb.set_ticks([])
    ax_cb.text(-0.04, 0.45, "0", transform=ax_cb.transAxes, ha="right", va="center", fontsize=11.0, color="#111111")
    ax_cb.text(1.04, 0.45, "1 归一化响应", transform=ax_cb.transAxes, ha="left", va="center", fontsize=11.0, color="#111111")

    # 5. Panel letter 'j' top-left
    fig.text(
        0.078,
        0.922,
        "j",
        ha="left",
        va="center",
        fontsize=19,
        fontweight="bold",
        color="#000000",
    )

    # Keep subtle clean bottom/top/right breathing room matching original aspect ratio
    fig.text(0.955, 0.962, " ", fontsize=1)
    fig.text(0.035, 0.030, " ", fontsize=1)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
