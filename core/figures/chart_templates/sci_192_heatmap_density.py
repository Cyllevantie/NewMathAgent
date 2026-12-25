import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial.distance import cdist

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_3d_fold(n_pts: int, rng: np.random.Generator, variant: int = 0) -> np.ndarray:
    """Synthesize a compact globular 3D fold with fine strands, turns, and helices."""
    t = np.linspace(0.0, 1.0, n_pts)
    if variant == 0:
        # Compact multi-strand meander curve creating organic anti-diagonal contacts
        x = 5.6 * np.sin(2.0 * np.pi * 2.75 * t + 0.3) + 1.8 * np.cos(2.0 * np.pi * 5.2 * t)
        y = 5.4 * np.cos(2.0 * np.pi * 1.95 * t - 0.2) + 1.7 * np.sin(2.0 * np.pi * 4.8 * t)
        z = 4.6 * np.sin(2.0 * np.pi * 3.15 * t + 1.1) + 1.5 * np.cos(2.0 * np.pi * 6.5 * t)
    else:
        x = 5.5 * np.cos(2.0 * np.pi * 2.45 * t + 0.6) + 1.9 * np.sin(2.0 * np.pi * 5.6 * t)
        y = 5.2 * np.sin(2.0 * np.pi * 2.85 * t - 0.4) + 1.6 * np.cos(2.0 * np.pi * 4.9 * t)
        z = 4.9 * np.cos(2.0 * np.pi * 1.85 * t + 0.8) + 1.7 * np.sin(2.0 * np.pi * 6.1 * t)
    arr = np.column_stack([x, y, z]) + rng.normal(0.0, 0.42, size=(n_pts, 3))
    arr -= arr.mean(axis=0, keepdims=True)
    return arr


def _make_contact_matrix(n1: int = 94, n2: int = 98) -> np.ndarray:
    rng = np.random.default_rng(202604)
    c1 = _build_3d_fold(n1, rng, variant=0)
    c2 = _build_3d_fold(n2, rng, variant=1)

    def _build_rich_block(coords: np.ndarray, scale: float, seed_ribbons) -> np.ndarray:
        m = coords.shape[0]
        d = cdist(coords, coords) * scale
        yy, xx = np.indices((m, m))
        seq_dist = np.abs(xx - yy)

        # Fine residue-level stripe modulation (characteristic of real structural contact maps)
        row_mod = gaussian_filter(rng.normal(0.0, 1.0, size=m), sigma=0.75) * 1.85
        stripe = 0.5 * (row_mod[:, None] + row_mod[None, :])
        # Crisp multi-scale speckled texture (no large blurry blobs)
        tex_fine = gaussian_filter(rng.normal(0.0, 1.0, size=(m, m)), sigma=0.55) * 3.1
        tex_mid = gaussian_filter(rng.normal(0.0, 1.0, size=(m, m)), sigma=1.4) * 3.6
        tex = 0.5 * (tex_fine + tex_fine.T) + 0.5 * (tex_mid + tex_mid.T)

        # Combine into natural dense teal/olive/blue contact matrix
        b = d * 1.02 + stripe + tex

        # Crisp thin secondary-structure ribbons (anti-diagonal & parallel lines)
        for cx, cy, half_len, angle_sign, strength, half_w in seed_ribbons:
            if angle_sign < 0:
                dist_line = np.abs((xx + yy) - (cx + cy)) / np.sqrt(2.0)
                along = np.abs((xx - yy) - (cx - cy)) / np.sqrt(2.0)
            else:
                dist_line = np.abs((xx - yy) - (cx - cy)) / np.sqrt(2.0)
                along = np.abs((xx + yy) - (cx + cy)) / np.sqrt(2.0)
            # Break ribbon into organic beaded contacts like real residue pairs
            bead = 0.5 * (1.0 + np.sin(along * 0.72 + rng.uniform(0, 6.28)))
            ribbon_val = strength + 3.6 * (dist_line / half_w) ** 1.3 + 2.4 * bead
            mask = (along < half_len) & (dist_line < half_w)
            b[mask] = np.minimum(b[mask], ribbon_val[mask])

        # Scatter crisp orange/amber hot-spots along contact ridges (matches reference dot clusters)
        hot_cand = (b < 11.2) & (seq_dist >= 5) & (rng.random((m, m)) < 0.14)
        hot_cand = hot_cand | hot_cand.T
        b[hot_cand] = np.minimum(b[hot_cand], rng.uniform(4.2, 7.6, size=hot_cand.sum()))

        # Tight diagonal backbone (vivid red center, thin orange edge, quick falloff)
        diag_jitter = gaussian_filter(rng.normal(0.0, 0.55, size=(m, m)), sigma=0.4)
        diag_jitter = 0.5 * (diag_jitter + diag_jitter.T)
        diag_profile = 0.5 + 1.55 * seq_dist + diag_jitter
        near_diag = seq_dist <= 3
        b[near_diag] = np.minimum(b[near_diag], np.clip(diag_profile[near_diag], 0.25, 7.8))
        # Ensure sharp red main diagonal
        b[seq_dist == 0] = 0.35
        b[seq_dist == 1] = np.clip(1.6 + rng.normal(0.0, 0.45, size=(seq_dist == 1).sum()), 0.7, 2.8)

        # Symmetrize and create crisp cobalt-blue pockets where distance is large
        b = 0.5 * (b + b.T)
        b = np.where(b > 17.8, b + (b - 17.8) * 1.65, b)
        # Keep fine isolated blue/teal holes inside the matrix
        b = np.where(seq_dist > 10, np.clip(b, 4.0, 24.0), b)
        return np.clip(b, 0.25, 24.0)

    b1 = _build_rich_block(
        c1,
        1.62,
        [
            (28, 30, 24, -1, 4.8, 1.8),
            (56, 54, 22, -1, 5.2, 1.7),
            (24, 68, 18, -1, 6.2, 1.8),
            (66, 26, 17, -1, 6.0, 1.7),
            (46, 14, 16, 1, 5.8, 1.6),
            (18, 48, 15, 1, 6.2, 1.7),
            (74, 72, 12, -1, 5.0, 1.6),
            (16, 18, 11, -1, 5.2, 1.6),
        ],
    )
    b2 = _build_rich_block(
        c2,
        1.58,
        [
            (32, 34, 22, -1, 4.9, 1.8),
            (58, 56, 24, -1, 5.1, 1.8),
            (22, 72, 18, -1, 6.0, 1.7),
            (70, 28, 19, -1, 5.8, 1.7),
            (48, 18, 16, 1, 5.8, 1.6),
            (20, 50, 14, 1, 6.1, 1.7),
            (80, 76, 13, -1, 4.8, 1.6),
            (18, 16, 12, -1, 5.3, 1.6),
        ],
    )

    # Subtle realistic variation between Predicted (upper) and Experiment (lower) triangles
    n1_noise = gaussian_filter(rng.normal(0.0, 0.95, size=(n1, n1)), sigma=0.45)
    n2_noise = gaussian_filter(rng.normal(0.0, 0.95, size=(n2, n2)), sigma=0.45)

    n_total = n1 + n2
    mat = np.full((n_total, n_total), 23.6, dtype=float)

    # Lower-left block (Block 1)
    b1_pred = np.clip(b1 + 0.65 * n1_noise, 0.25, 24.0)
    b1_exp = np.clip(b1 - 0.65 * n1_noise.T, 0.25, 24.0)
    iu1, il1 = np.triu_indices(n1), np.tril_indices(n1, -1)
    sub1 = np.empty((n1, n1))
    sub1[iu1] = b1_pred[iu1]
    sub1[il1] = b1_exp[il1]
    np.fill_diagonal(sub1, 0.35)
    mat[:n1, :n1] = sub1

    # Upper-right block (Block 2)
    b2_pred = np.clip(b2 + 0.65 * n2_noise, 0.25, 24.0)
    b2_exp = np.clip(b2 - 0.65 * n2_noise.T, 0.25, 24.0)
    iu2, il2 = np.triu_indices(n2), np.tril_indices(n2, -1)
    sub2 = np.empty((n2, n2))
    sub2[iu2] = b2_pred[iu2]
    sub2[il2] = b2_exp[il2]
    np.fill_diagonal(sub2, 0.35)
    mat[n1:, n1:] = sub2

    # Upper-left quadrant (Predicted cross-block): solid deep cobalt blue
    mat[n1:, :n1] = 23.6

    # Lower-right quadrant (Experiment cross-block): crisp lattice of horizontal/vertical weak contact bands
    r_act = np.zeros(n1)
    c_act = np.zeros(n2)
    # Place realistic active row/col segments matching sparse inter-block grid pattern
    for s, e, amp in [(6, 22, 0.8), (34, 48, 0.95), (56, 78, 0.85), (82, 91, 0.65)]:
        r_act[s:e] = amp * (0.65 + 0.35 * np.abs(rng.normal(0.5, 0.4, size=e - s)))
    for s, e, amp in [(8, 28, 0.9), (38, 56, 0.85), (72, 94, 0.95)]:
        c_act[s:e] = amp * (0.65 + 0.35 * np.abs(rng.normal(0.5, 0.4, size=e - s)))
    r_act = gaussian_filter(r_act, sigma=1.1)
    c_act = gaussian_filter(c_act, sigma=1.1)
    grid_strength = np.outer(r_act, c_act)
    cross_tex = gaussian_filter(rng.normal(0.0, 1.0, size=(n1, n2)), sigma=0.55)
    cross_vals = 23.8 - 17.0 * grid_strength + 4.4 * cross_tex
    # Keep mostly solid cobalt with sharp pixelated sage/olive/amber/teal flecks along grid intersections
    cross_sparse = np.where(cross_vals < 16.8, np.clip(cross_vals, 7.6, 19.2), 23.6)
    # A few crisp amber specks in the densest cross patches
    amber_dots = (grid_strength > 0.45) & (rng.random((n1, n2)) < 0.06)
    cross_sparse[amber_dots] = rng.uniform(5.8, 8.2, size=amber_dots.sum())
    # Keep top-left area of Experiment quadrant clean cobalt around the white "实测结果" label
    cross_sparse[50:82, 10:42] = np.where(
        cross_sparse[50:82, 10:42] < 20.0,
        np.maximum(cross_sparse[50:82, 10:42], 14.5),
        23.6,
    )
    mat[:n1, n1:] = cross_sparse

    return mat


def _build_default_cmap() -> LinearSegmentedColormap:
    """Match the crisp stepped red-orange-olive-teal-cobalt palette of the reference figure."""
    stops = [
        (0.000, "#DF2217"),
        (0.075, "#E94A19"),
        (0.155, "#F27419"),
        (0.255, "#DF8B2B"),
        (0.295, "#D99A34"),
        (0.318, "#A6BC7F"),  # crisp orange-to-olive step near value ~7.6
        (0.415, "#8EA786"),
        (0.515, "#749894"),
        (0.630, "#60869B"),
        (0.760, "#466FA4"),
        (0.905, "#3E67A0"),
        (0.922, "#15489C"),  # crisp slate-to-cobalt band near value ~22
        (1.000, "#15489C"),
    ]
    return LinearSegmentedColormap.from_list("ref_contact_map", stops, N=256)


def _make_coverage_profile(n_total: int = 192) -> np.ndarray:
    rng = np.random.default_rng(77)
    x = np.arange(1, n_total + 1, dtype=float)
    left_ramp = np.clip((x - 1.5) / 18.0, 0.0, 1.0) ** 0.72
    right_ramp = np.clip((n_total - 5.5 - x) / 19.0, 0.0, 1.0) ** 0.78
    base = 2580.0 * left_ramp * right_ramp
    bumps = gaussian_filter(rng.normal(0.0, 120.0, size=n_total), sigma=5.5) * left_ramp * right_ramp
    profile = np.clip(base + bumps, 0.0, 2950.0)
    # Slight smooth peak around x=133 matching the arrow tip near 3,053
    profile += 120.0 * np.exp(-((x - 134.0) / 14.0) ** 2)
    profile[x > n_total - 7] = profile[x > n_total - 7] * np.clip((n_total - 3 - x[x > n_total - 7]) / 4.0, 0.0, 1.0)
    profile[x < 4] = 0.0
    return profile


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = _build_default_cmap()

    if pal_env:
        pal = get_palette("auto")
        marg_color = pal[1] if len(pal) > 1 else pal[0]
        arrow_color = pal[0]
        label_color = "#FFFFFF"
    else:
        marg_color = "#C9CBCF"
        arrow_color = "#4B5D73"
        label_color = "#FFFFFF"

    n1, n2 = 94, 98
    n_total = n1 + n2
    mat = _make_contact_matrix(n1=n1, n2=n2)
    cov = _make_coverage_profile(n_total=n_total)
    xs = np.arange(1, n_total + 1, dtype=float)

    # Exact aspect matching reference (744 x 756, ar = 0.984)
    fig = plt.figure(figsize=(6.35, 6.26), facecolor="#FFFFFF")

    # Axes positions matched tightly to reference geometry
    hm_left, hm_bottom, hm_w, hm_h = 0.238, 0.138, 0.614, 0.614
    ax_hm = fig.add_axes([hm_left, hm_bottom, hm_w, hm_h])
    ax_top = fig.add_axes([hm_left, hm_bottom + hm_h + 0.001, hm_w, 0.144])
    ax_cb = fig.add_axes([hm_left + hm_w + 0.011, hm_bottom, 0.020, hm_h])

    # Heatmap
    im = ax_hm.imshow(
        mat,
        origin="lower",
        extent=[0.5, n_total + 0.5, 0.5, n_total + 0.5],
        vmin=0.0,
        vmax=24.0,
        cmap=cmap,
        interpolation="nearest",
        aspect="auto",
    )

    # Thick black domain dividing lines
    split_x = n1 + 0.5
    split_y = n1 + 4.5  # matches reference where horizontal divider sits slightly below 100
    ax_hm.axvline(split_x, color="#000000", linewidth=2.6, zorder=5)
    ax_hm.axhline(split_y, color="#000000", linewidth=2.6, zorder=5)

    # Heatmap ticks and labels
    ax_hm.set_xlim(0.5, n_total + 0.5)
    ax_hm.set_ylim(0.5, n_total + 0.5)
    ax_hm.set_xticks([50, 100, 150])
    ax_hm.set_yticks([50, 100, 150])
    ax_hm.set_xticklabels(["50", "100", "150"], fontsize=11.5, color="#111111")
    ax_hm.set_yticklabels(["50", "100", "150"], fontsize=11.5, color="#111111")
    ax_hm.tick_params(axis="both", direction="out", length=4.5, width=0.8, color="#111111", pad=5)
    for sp in ax_hm.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    ax_hm.set_xlabel("节点索引", fontsize=12.5, labelpad=7, color="#111111")
    ax_hm.set_ylabel("节点索引", fontsize=12.5, labelpad=10, color="#111111")

    # Secondary left title ("模型预测", desensitized from AlphaFold2)
    fig.text(
        0.086,
        hm_bottom + hm_h * 0.52,
        "模型预测",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.6,
        color="#111111",
    )

    # In-heatmap annotations
    ax_hm.text(
        72,
        121,
        "预测结果",
        color=label_color,
        fontsize=12.0,
        rotation=45,
        ha="center",
        va="center",
        zorder=6,
    )
    ax_hm.text(
        134,
        61,
        "实测结果",
        color=label_color,
        fontsize=12.0,
        rotation=45,
        ha="center",
        va="center",
        zorder=6,
    )
    ax_hm.text(
        65,
        89,
        "区域 1",
        color=label_color,
        fontsize=11.0,
        ha="center",
        va="center",
        zorder=6,
    )
    ax_hm.text(
        142,
        179,
        "区域 2",
        color=label_color,
        fontsize=11.0,
        ha="center",
        va="center",
        zorder=6,
    )

    # Marginal coverage plot
    ax_top.fill_between(xs, 0.0, cov, color=marg_color, alpha=1.0, linewidth=0.0, zorder=2)
    ax_top.plot(xs, cov, color=marg_color, linewidth=0.6, zorder=2)
    # Continuous vertical black dividing line extending above 14,000
    ax_top.plot([split_x, split_x], [0.0, 15800.0], color="#000000", linewidth=2.6, clip_on=False, zorder=5)

    ax_top.set_xlim(0.5, n_total + 0.5)
    ax_top.set_ylim(0.0, 14000.0)
    ax_top.set_xticks([])
    ax_top.set_yticks([0, 14000])
    ax_top.set_yticklabels(["0", "14,000"], rotation=90, va="center", ha="right", fontsize=11.2, color="#111111")
    ax_top.tick_params(axis="y", direction="out", length=4.5, width=0.8, color="#111111", pad=6)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.85)
    ax_top.spines["left"].set_color("#111111")
    ax_top.spines["bottom"].set_linewidth(0.85)
    ax_top.spines["bottom"].set_color("#111111")

    # Italic n label rotated 90 deg left of marginal axis
    fig.text(
        0.132,
        hm_bottom + hm_h + 0.072,
        "$n$",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.5,
        color="#111111",
    )

    # Sample count callout (straight vertical arrow matching reference)
    ax_top.annotate(
        "3,053 条样本",
        xy=(136.0, 2650.0),
        xytext=(136.0, 10800.0),
        ha="center",
        va="center",
        fontsize=11.5,
        color="#111111",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.28",
            color=arrow_color,
            lw=1.7,
            shrinkA=4,
            shrinkB=0,
        ),
        zorder=6,
    )

    # Colorbar
    cb = fig.colorbar(im, cax=ax_cb, orientation="vertical")
    cb.set_ticks([5, 10, 15, 20])
    cb.ax.set_yticklabels(["5", "10", "15", "20"], fontsize=11.2, color="#111111")
    cb.ax.tick_params(direction="out", length=4.0, width=0.8, color="#111111", pad=4)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#111111")

    # Panel tag
    fig.text(0.080, 0.892, "h", fontsize=22, fontweight="bold", ha="left", va="bottom", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
