import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    is_recolor = bool(env_cmap or env_pal or env_custom)

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        cmap_top = base_cmap
        cmap_bot = base_cmap.reversed()
    elif is_recolor:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#F4F4E0", "#4A90A4", "#2C548D", "#C13C34"]
        cmap_top = LinearSegmentedColormap.from_list("recolor_top", ["#FAF7E8"] + list(pal[:4]), N=256)
        rev_pal = list(pal[-4:]) if len(pal) >= 4 else list(pal[::-1])
        cmap_bot = LinearSegmentedColormap.from_list("recolor_bot", ["#FAF7E8"] + rev_pal, N=256)
    else:
        # Exact colors sampled from reference colorbars (6 evenly spaced stops)
        top_colors = [
            "#FAF7D4",
            "#D3E6AF",
            "#70C8BC",
            "#2397C0",
            "#244F9E",
            "#1F2557",
        ]
        bot_colors = [
            "#FAF8C8",
            "#FCDD82",
            "#F9A64A",
            "#F25C37",
            "#D32026",
            "#831329",
        ]
        cmap_top = LinearSegmentedColormap.from_list("ref_coupling", top_colors, N=256)
        cmap_bot = LinearSegmentedColormap.from_list("ref_similarity", bot_colors, N=256)

    return cmap_top, cmap_bot, is_recolor


def _build_strip_colors(block_sizes, rng, is_recolor):
    if is_recolor:
        base_pal = list(get_palette("auto"))
        if len(base_pal) < 6:
            base_pal = base_pal + ["#5AAEBE", "#E86F42", "#BAC5B6", "#C13C34", "#2C548D", "#E6A764"]
    else:
        # Reference annotation bar palette (muted categorical Nature tones)
        base_pal = [
            "#5AAEBE", "#3B9AB2", "#2C548D", "#78B7C5",
            "#81B29A", "#77A876", "#BAC5B6", "#9EC87A",
            "#E6A764", "#E86F42", "#C13C34", "#D8827B",
            "#C97BA8", "#B276B2", "#9D6CA8", "#8C6BB1",
            "#909185", "#7B848C", "#A8A295", "#6E92A8",
        ]

    # Create clustered runs inside each block to mirror authentic sub-cluster strips
    colors = []
    n_pal = len(base_pal)
    cursor = 0
    for b_idx, b_len in enumerate(block_sizes):
        rem = b_len
        while rem > 0:
            run_len = int(rng.choice([1, 1, 2, 2, 3, 4], p=[0.22, 0.22, 0.24, 0.14, 0.12, 0.06]))
            run_len = min(run_len, rem)
            # Bias hue slightly by block position so strip has natural regional bands
            idx = (cursor + b_idx * 3 + int(rng.integers(0, n_pal))) % n_pal
            col = base_pal[idx]
            colors.extend([col] * run_len)
            rem -= run_len
            cursor += 1
    return colors


def _generate_synthetic_matrices(block_sizes, seed=42):
    rng = np.random.default_rng(seed)
    n = sum(block_sizes)
    bounds = [0]
    for s in block_sizes:
        bounds.append(bounds[-1] + s)

    # Assign sub-group ids inside each block (3-5 sub-clusters per block)
    sub_id = np.zeros(n, dtype=int)
    block_id = np.zeros(n, dtype=int)
    cur_sub = 0
    for b_idx, (s, e) in enumerate(zip(bounds[:-1], bounds[1:])):
        block_id[s:e] = b_idx
        pos = s
        while pos < e:
            span = int(rng.integers(1, 4))
            end_p = min(pos + span, e)
            sub_id[pos:end_p] = cur_sub
            cur_sub += 1
            pos = end_p

    # 1) Top matrix: clonal coupling, log10(normalized counts) in [0, 3.45]
    # Base pale cream with subtle scattered faint green speckles like reference
    coupling = rng.gamma(shape=0.65, scale=0.14, size=(n, n))
    coupling = 0.5 * (coupling + coupling.T)
    coupling = np.clip(coupling, 0.0, 0.50)
    # Keep most off-diagonal cells pale cream, ~22% faintly tinted
    quiet_mask = rng.random((n, n)) < 0.72
    quiet_mask = quiet_mask & quiet_mask.T
    coupling[quiet_mask] *= 0.28

    # Strong within-block coupling reaching all the way up to each block apex
    for b_idx, (s, e) in enumerate(zip(bounds[:-1], bounds[1:])):
        bl = e - s
        ii, jj = np.indices((bl, bl))
        dist = np.abs(ii - jj)
        # Broader decay so green/teal spans the full height of each black triangle
        decay = 10.5 if b_idx < 4 else 6.8
        base_strength = 1.45 if b_idx in (0, 1, 2, 3) else 1.25
        diag_boost = base_strength * np.exp(-dist / decay)
        noise = rng.gamma(shape=1.45, scale=0.55, size=(bl, bl))
        noise = 0.5 * (noise + noise.T)
        local = 0.30 * diag_boost + 0.72 * diag_boost * noise

        # Sharp blue/indigo hot pockets mirroring reference block patterns
        hot_specs = {
            0: [(11, 20, 1.85, 5.2), (8, 16, 0.85, 6.5), (0, 7, 0.65, 5.5)],   # CTX: vivid blue lower-right
            1: [(10, 19, 1.65, 5.5), (6, 14, 0.78, 6.5), (0, 6, 0.55, 4.5)],   # HIP: strong lower-right + mid
            2: [(2, 11, 1.35, 5.8), (11, 19, 1.05, 5.2), (5, 13, 0.70, 7.0)],  # STR: balanced lower-left & mid
            3: [(10, 21, 1.45, 5.8), (3, 10, 0.75, 5.8), (14, 21, 0.90, 4.0)], # TH: vivid lower-right + upper teal
            4: [(1, 8, 1.15, 4.5), (4, 11, 0.75, 4.8)],                        # OB: cyan/teal left-mid
        }
        for hs, he, amp, hdec in hot_specs.get(b_idx, []):
            hs_c, he_c = max(0, hs), min(bl, he)
            if he_c > hs_c:
                patch = amp * np.exp(-dist[hs_c:he_c, hs_c:he_c] / hdec)
                p_noise = rng.uniform(0.45, 1.45, size=patch.shape)
                p_noise = 0.5 * (p_noise + p_noise.T)
                local[hs_c:he_c, hs_c:he_c] += patch * p_noise

        # Distinct sub-cluster triangles reaching midway inside each block
        sub_local = sub_id[s:e]
        same_sub = sub_local[:, None] == sub_local[None, :]
        local[same_sub] += rng.uniform(0.35, 0.95, size=local[same_sub].shape)

        # Keep ~18% of upper cells inside blocks lighter cream for authentic sparsity
        inner_sparse = (dist > 3) & (rng.random((bl, bl)) < 0.24)
        inner_sparse = inner_sparse & inner_sparse.T
        local[inner_sparse] *= 0.35

        local = 0.5 * (local + local.T)
        coupling[s:e, s:e] = np.maximum(coupling[s:e, s:e], local)

    # Prominent off-diagonal cross-block teal/green streaks matching reference silhouette
    cross_patches = [
        (8, 19, 20, 33, 0.58, 1.15),   # CTX-HIP notable diagonal teal band
        (13, 20, 22, 30, 0.65, 1.30),  # CTX-HIP lower intense patch
        (1, 10, 25, 34, 0.42, 0.78),   # CTX-HIP faint upper cluster
        (24, 37, 40, 53, 0.48, 0.92),  # HIP-STR subtle diagonal cluster
        (43, 55, 59, 73, 0.46, 0.88),  # STR-TH green-teal cluster
        (64, 77, 79, 88, 0.48, 0.90),  # TH-OB subtle cluster
        (5, 16, 44, 56, 0.32, 0.75),   # CTX-STR faint upper cluster
        (20, 32, 60, 74, 0.34, 0.78),  # HIP-TH faint upper cluster
        (12, 24, 48, 60, 0.28, 0.65),  # near-apex sparse green streak
    ]
    for r0, r1, c0, c1, prob, amp in cross_patches:
        sub_m = rng.random((r1 - r0, c1 - c0)) < prob
        vals = rng.gamma(shape=1.8, scale=0.45, size=(r1 - r0, c1 - c0)) * amp
        block = coupling[r0:r1, c0:c1]
        block[sub_m] = np.maximum(block[sub_m], vals[sub_m])
        coupling[r0:r1, c0:c1] = block
        coupling[c0:c1, r0:r1] = block.T

    # Scattered subtle green/sage cross-region speckles across the entire diamond
    speck = rng.random((n, n)) < 0.08
    speck = np.triu(speck, 1)
    s_vals = rng.uniform(0.32, 0.88, size=(n, n))
    coupling[speck] = np.maximum(coupling[speck], s_vals[speck])
    coupling = 0.5 * (coupling + coupling.T)
    coupling = np.clip(coupling, 0.0, 3.35)
    np.fill_diagonal(coupling, np.nan)

    # 2) Bottom matrix: high-contrast plaid feature-spectrum similarity -(cosine distance)
    # Zero-centered archetypes produce authentic full-range yellow -> orange -> crimson contrast
    n_arch = 11
    n_feat = 24
    archetypes = rng.normal(0.0, 1.0, size=(n_arch, n_feat))
    sub_arch = rng.integers(0, n_arch, size=cur_sub)
    block_vecs = rng.normal(0.0, 0.32, size=(len(block_sizes), n_feat))
    features = np.zeros((n, n_feat))
    for i in range(n):
        a_main = sub_arch[sub_id[i]]
        a_sec = rng.integers(0, n_arch)
        w_sec = rng.uniform(0.10, 0.38)
        w_blk = rng.uniform(0.12, 0.36)
        features[i] = (
            1.25 * archetypes[a_main]
            + w_sec * archetypes[a_sec]
            + w_blk * block_vecs[block_id[i]]
            + rng.normal(0.0, 0.48, size=n_feat)
        )

    norms = np.linalg.norm(features, axis=1, keepdims=True) + 1e-8
    unit = features / norms
    cos_sim = unit @ unit.T

    # Add crisp row/column plaid modulation matching reference light-yellow & dark-red bands
    row_mod = rng.normal(0.0, 0.24, size=n)
    raw = cos_sim + 0.48 * (row_mod[:, None] + row_mod[None, :])
    # Mild diagonal-block similarity boost while keeping vivid cross-region red/yellow patches
    for s, e in zip(bounds[:-1], bounds[1:]):
        raw[s:e, s:e] += 0.08
    raw = 0.5 * (raw + raw.T)

    # Map strictly upper-triangular distribution precisely onto [-2.58, -0.94]
    # with ~40% yellow (-2.55 to -2.02), ~40% orange (-2.02 to -1.52), ~20% crimson/burgundy (-1.52 to -0.94)
    iu, ju = np.triu_indices(n, k=1)
    vals_u = raw[iu, ju]
    z = (vals_u - np.mean(vals_u)) / (np.std(vals_u) + 1e-8)
    # Non-linear gentle stretch keeps rich pale yellow AND crisp localized dark burgundy clusters
    mapped = -1.94 + 0.38 * z + 0.045 * np.tanh(z - 0.8)
    mapped = np.clip(mapped, -2.58, -0.94)
    sim = np.full((n, n), np.nan)
    sim[iu, ju] = mapped
    sim[ju, iu] = mapped

    return coupling, sim, bounds, rng


def _build_diamond_collection(matrix, n, y_offset, sign, cmap, norm, edge_color, edge_lw):
    """Build rotated 45-degree diamond PolyCollection for strictly upper-triangular cells (i < j)."""
    # Coordinate mapping: cell (i, j) has center x = (i + j + 1) / 2, y = y_offset + sign * (j - i) / 2
    # Diamond vertices relative to center: (0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0)
    iu, ju = np.triu_indices(n, k=1)
    vals = matrix[iu, ju]
    cx = 0.5 * (iu + ju + 1.0)
    cy = y_offset + sign * 0.5 * (ju - iu)

    # Half-step vectors along x and y for exact edge-to-edge tiling
    hx = 0.5
    hy = 0.5
    verts = np.empty((len(iu), 4, 2), dtype=float)
    verts[:, 0, 0] = cx
    verts[:, 0, 1] = cy - hy
    verts[:, 1, 0] = cx + hx
    verts[:, 1, 1] = cy
    verts[:, 2, 0] = cx
    verts[:, 2, 1] = cy + hy
    verts[:, 3, 0] = cx - hx
    verts[:, 3, 1] = cy

    face_colors = cmap(norm(vals))
    poly = PolyCollection(
        verts,
        facecolors=face_colors,
        edgecolors=edge_color,
        linewidths=edge_lw,
        antialiased=True,
        zorder=2,
    )
    return poly


def _minus_formatter(val, _pos):
    if abs(val) < 1e-9:
        return "0"
    if val < 0:
        return f"$-${abs(val):.1f}"
    return f"{val:.1f}"


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    block_sizes = [20, 19, 19, 21, 11]  # Total N = 90, exact reference proportions
    block_labels = ["域 A", "域 B", "域 C", "域 D", "域 E"]
    n = sum(block_sizes)

    cmap_top, cmap_bot, is_recolor = _build_colormaps()
    coupling, sim, bounds, rng = _generate_synthetic_matrices(block_sizes, seed=2025)
    strip_colors = _build_strip_colors(block_sizes, rng, is_recolor)

    # Exact aspect ratio 875 x 966 (0.9058)
    fig = plt.figure(figsize=(8.75, 9.66), facecolor="#FFFFFF")

    # Main axis holding both mirrored triangles + center colored strips + region labels
    # Geometry mirrors reference pixel bounds: strip x=[57, 782]/875, total y=[112, 922]/966
    # Use data coordinates x in [0, n], y in [-45.5 - gap_half, 45.5 + gap_half] with equal aspect
    gap_half = 4.2        # half of center label band height in cell units (matches ~63px/8px ≈ 7.9 -> 4.0)
    strip_h = 0.92        # height of thin categorical color strip in cell units (~7.5px)
    y_top_base = gap_half + strip_h
    y_bot_base = -(gap_half + strip_h)

    # Compute exact axis position so 1 data unit is square
    ax_left = 0.062
    ax_width = 0.832
    ax_bottom = 0.042
    ax_height = 0.848
    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, float(n))
    y_max_data = y_top_base + 0.5 * n + 0.4
    ax.set_ylim(-y_max_data, y_max_data)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    norm_top = Normalize(vmin=0.0, vmax=3.45)
    norm_bot = Normalize(vmin=-2.60, vmax=-0.92)

    # Delicate gridlines on top triangle; borderless tightly-packed tiles on bottom triangle
    top_edge = "#E3E1C8" if not is_recolor else "#DCE0E3"
    poly_top = _build_diamond_collection(coupling, n, y_top_base, +1.0, cmap_top, norm_top, top_edge, 0.28)
    poly_bot = _build_diamond_collection(sim, n, y_bot_base, -1.0, cmap_bot, norm_bot, "face", 0.05)
    ax.add_collection(poly_top)
    ax.add_collection(poly_bot)

    # Draw thin categorical annotation strips directly bordering each triangle base
    for i, col in enumerate(strip_colors):
        ax.add_patch(Rectangle((i, gap_half), 1.02, strip_h, facecolor=col, edgecolor="none", zorder=4))
        ax.add_patch(Rectangle((i, -(gap_half + strip_h)), 1.02, strip_h, facecolor=col, edgecolor="none", zorder=4))

    # Draw crisp white horizontal hairline separating strip from gap? (already clean white)
    # Draw crisp black inverted-V (top) and V (bottom) block borders enclosing each diagonal block
    for s, e in zip(bounds[:-1], bounds[1:]):
        mid = 0.5 * (s + e)
        half = 0.5 * (e - s)
        # Top triangle block border
        ax.plot(
            [s, mid, e],
            [y_top_base, y_top_base + half, y_top_base],
            color="#111111",
            linewidth=1.15,
            solid_joinstyle="miter",
            solid_capstyle="butt",
            zorder=6,
        )
        # Bottom triangle block border
        ax.plot(
            [s, mid, e],
            [y_bot_base, y_bot_base - half, y_bot_base],
            color="#111111",
            linewidth=1.15,
            solid_joinstyle="miter",
            solid_capstyle="butt",
            zorder=6,
        )

    # Center 5 subsystem labels
    for lbl, s, e in zip(block_labels, bounds[:-1], bounds[1:]):
        cx = 0.5 * (s + e)
        ax.text(
            cx,
            0.0,
            lbl,
            ha="center",
            va="center",
            fontsize=14.0,
            color="#1A1A1A",
            fontweight="normal",
            zorder=7,
        )

    # Panel label & section titles in figure coordinates for exact placement
    fig.text(0.048, 0.950, "c", fontsize=22, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.062, 0.808, "同源耦合强度", fontsize=14.0, color="#1A1A1A", ha="left", va="center")
    fig.text(0.062, 0.168, "特征谱\n相似度", fontsize=14.0, color="#1A1A1A", ha="left", va="center", linespacing=1.35)

    # Top colorbar (log10 normalized counts)
    cax_top = fig.add_axes([0.822, 0.580, 0.023, 0.298])
    sm_top = plt.cm.ScalarMappable(cmap=cmap_top, norm=norm_top)
    sm_top.set_array([])
    cb_top = fig.colorbar(sm_top, cax=cax_top, orientation="vertical")
    cb_top.outline.set_visible(False)
    top_ticks = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
    cb_top.locator = FixedLocator(top_ticks)
    cb_top.update_ticks()
    cax_top.tick_params(axis="y", length=3.8, width=0.9, pad=4, labelsize=12.5, color="#1A1A1A", labelcolor="#1A1A1A")
    cax_top.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"])
    cb_top.set_label(r"$\log_{10}$(归一化计数)", fontsize=13.5, color="#1A1A1A", labelpad=10)

    # Bottom colorbar (-(cosine distance))
    cax_bot = fig.add_axes([0.822, 0.095, 0.023, 0.246])
    sm_bot = plt.cm.ScalarMappable(cmap=cmap_bot, norm=norm_bot)
    sm_bot.set_array([])
    cb_bot = fig.colorbar(sm_bot, cax=cax_bot, orientation="vertical")
    cb_bot.outline.set_visible(False)
    bot_ticks = [-2.5, -2.0, -1.5, -1.0]
    cb_bot.locator = FixedLocator(bot_ticks)
    cb_bot.formatter = FuncFormatter(_minus_formatter)
    cb_bot.update_ticks()
    cax_bot.tick_params(axis="y", length=3.8, width=0.9, pad=4, labelsize=12.5, color="#1A1A1A", labelcolor="#1A1A1A")
    cb_bot.set_label("$-$(余弦距离)", fontsize=13.5, color="#1A1A1A", labelpad=10)

    # Invisible corner anchors ensure bbox_inches="tight" preserves exact 0.906 aspect & outer whitespace
    fig.text(0.015, 0.975, " ", fontsize=1)
    fig.text(0.985, 0.015, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
