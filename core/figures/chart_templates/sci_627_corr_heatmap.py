import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# Exact 13-cluster proportions & colors measured from the reference figure (sum = 413)
CLUSTER_SIZES = [102, 61, 49, 36, 31, 29, 21, 22, 6, 27, 15, 6, 8]
DEFAULT_CLUSTER_COLORS = [
    "#D4202A",  # M1
    "#24326B",  # M2
    "#258843",  # M3
    "#862C8B",  # M4
    "#F07E29",  # M5
    "#F9E101",  # M6
    "#869DCF",  # M7
    "#BE6CAC",  # M8
    "#D9A868",  # M9
    "#8FD3E0",  # M10
    "#87C762",  # M11
    "#F37C7D",  # M12
    "#9682BC",  # M13
]

# Domain-desensitized Chinese labels for the 13 core modules
CLUSTER_LABELS = [
    "M1, 周期同步",
    "M2, 能量转换",
    "M3, 协同装配",
    "M4, 应力响应",
    "M5, 反馈调节",
    "M6, 特征识别",
    "M7, 稳态演进",
    "M8, 受限运行",
    "M9, 基线状态",
    "M10, 状态迁移",
    "M11, 界面输出",
    "M12, 介质缓冲",
    "M13, 异常容错",
]


def _resolve_colors_and_cmap():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        base = get_palette("auto")
        if len(base) >= len(DEFAULT_CLUSTER_COLORS):
            cluster_colors = list(base[: len(DEFAULT_CLUSTER_COLORS)])
        else:
            # Interpolate smoothly to preserve 13 distinct colors in recolor mode
            rgb = np.array([mcolors.to_rgb(c) for c in base])
            xs_in = np.linspace(0.0, 1.0, len(rgb))
            xs_out = np.linspace(0.0, 1.0, len(DEFAULT_CLUSTER_COLORS))
            cluster_colors = [
                mcolors.to_hex(
                    (
                        np.interp(x, xs_in, rgb[:, 0]),
                        np.interp(x, xs_in, rgb[:, 1]),
                        np.interp(x, xs_in, rgb[:, 2]),
                    )
                )
                for x in xs_out
            ]
    else:
        cluster_colors = list(DEFAULT_CLUSTER_COLORS)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "nature_jaccard_blue",
            [
                (0.00, "#FFFFFF"),
                (0.09, "#F6F8FC"),
                (0.22, "#D2E0F1"),
                (0.38, "#93B1D8"),
                (0.56, "#4D79AE"),
                (0.75, "#1E4472"),
                (0.90, "#0F223A"),
                (1.00, "#080D15"),
            ],
            N=512,
        )
    return cluster_colors, cmap


def _hierarchical_profile(rng, size, n_bands, base, amp):
    """Build a crisp 1D striped affinity profile resembling hierarchically clustered items."""
    raw = rng.normal(base, amp * 0.55, size=size)
    # Multi-scale piecewise-constant sub-cluster structure
    cuts = sorted(rng.choice(np.arange(1, size), size=min(n_bands, max(1, size - 1)), replace=False))
    bounds = [0] + list(cuts) + [size]
    step = np.zeros(size)
    for a, b in zip(bounds[:-1], bounds[1:]):
        step[a:b] = rng.normal(base, amp)
    # Fine high-frequency striping
    fine = rng.normal(0.0, amp * 0.35, size=size)
    prof = 0.52 * step + 0.28 * raw + 0.20 * fine
    return np.clip(prof, 0.05, 0.96)


def build_similarity_matrix(sizes, seed=202604):
    """Synthesize a realistic symmetric Jaccard-like clustered similarity matrix matching the reference."""
    rng = np.random.default_rng(seed)
    n = sum(sizes)
    mat = np.zeros((n, n), dtype=float)
    edges = np.cumsum([0] + sizes)

    # Per-block visual affinity profiles matched carefully to reference image density
    # (mean, spread, num_subbands, subblock_boosts)
    block_cfg = [
        (0.36, 0.14, 12),  # M1: medium-light steel blue plaid, pale gap ~35%
        (0.60, 0.17, 9),   # M2: darkest strong navy block
        (0.46, 0.18, 8),   # M3: pale edge + crisp dark inner core
        (0.40, 0.14, 7),   # M4: moderate light-medium blue
        (0.36, 0.13, 6),   # M5: moderate blue
        (0.40, 0.14, 6),   # M6: moderate blue
        (0.35, 0.13, 5),   # M7: light-medium blue
        (0.38, 0.14, 5),   # M8: light-medium blue
        (0.52, 0.14, 2),   # M9: tiny darkish 6x6 block
        (0.11, 0.06, 5),   # M10: characteristically sparse/pale block
        (0.32, 0.12, 4),   # M11: light-medium blue
        (0.48, 0.13, 2),   # M12: tiny crisp block
        (0.46, 0.14, 2),   # M13: tiny crisp block
    ]

    for idx, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        sz = b - a
        base, amp, nb = block_cfg[idx]
        p = _hierarchical_profile(rng, sz, nb, base, amp)

        if idx == 0:
            # M1 distinctive sub-structure: pale vertical/horizontal gap around 0.28-0.38, balanced medium blue
            s1, s2 = int(sz * 0.27), int(sz * 0.37)
            p[s1:s2] *= 0.45
            p[int(sz * 0.04) : int(sz * 0.13)] *= 1.12
            p[int(sz * 0.50) : int(sz * 0.88)] += 0.05
            p = np.clip(p, 0.08, 0.72)
        elif idx == 1:
            # M2 distinctive dark navy cross-bands and dense lower-right sub-cluster
            p[int(sz * 0.22) : int(sz * 0.36)] += 0.13
            p[int(sz * 0.56) : int(sz * 0.95)] += 0.10
            p[int(sz * 0.0) : int(sz * 0.15)] -= 0.08
            p = np.clip(p, 0.20, 0.90)
        elif idx == 2:
            # M3 pale top/left strip with dark crisp center-right rectangle
            p[: int(sz * 0.25)] *= 0.55
            p[int(sz * 0.38) : int(sz * 0.88)] += 0.16
            p = np.clip(p, 0.10, 0.90)
        elif idx == 9:
            # M10 mostly very white with a couple faint hairline wisps
            p[:] = np.clip(rng.uniform(0.01, 0.08, size=sz), 0.0, 0.15)
            p[int(sz * 0.3) : int(sz * 0.42)] += 0.09
            p[int(sz * 0.72) : int(sz * 0.82)] += 0.10

        outer = np.outer(p, p)
        block = outer / max(float(np.mean(outer)), 1e-6) * base
        # Add fine element-wise noise + stronger near-diagonal cohesion
        noise = rng.normal(0.0, amp * 0.22, size=(sz, sz))
        block = 0.78 * block + 0.22 * (0.5 * (p[:, None] + p[None, :])) + noise

        # Subtle internal sub-block reinforcement
        if idx == 0:
            sub_a, sub_b = int(sz * 0.42), sz
            block[sub_a:sub_b, sub_a:sub_b] += 0.03
            sub_c, sub_d = 0, int(sz * 0.27)
            block[sub_c:sub_d, sub_c:sub_d] += 0.04
            block = np.clip(block, 0.0, 0.74)
        elif idx == 1:
            sub_a, sub_b = int(sz * 0.38), sz
            block[sub_a:sub_b, sub_a:sub_b] += 0.08
        elif idx == 2:
            sub_a, sub_b = int(sz * 0.34), int(sz * 0.94)
            block[sub_a:sub_b, sub_a:sub_b] += 0.13
            # crisp pale border on left/top of inner dark square
            block[: int(sz * 0.16), : int(sz * 0.16)] *= 0.85

        # Gentle distance-from-diagonal affinity decay inside larger blocks
        if sz >= 16:
            d = np.abs(np.arange(sz)[:, None] - np.arange(sz)[None, :]) / float(sz)
            block += 0.10 * np.exp(-d * 6.5)

        block = 0.5 * (block + block.T)
        mat[a:b, a:b] = np.clip(block, 0.0, 0.96)

    # Very subtle off-diagonal cross-talk streaks matching the reference
    def _add_crosstalk(i, j, strength, density=0.35):
        ai, bi = edges[i], edges[i + 1]
        aj, bj = edges[j], edges[j + 1]
        si, sj = bi - ai, bj - aj
        pi = np.clip(rng.normal(0.5, 0.35, size=si), 0.0, 1.0)
        pj = np.clip(rng.normal(0.5, 0.35, size=sj), 0.0, 1.0)
        mask_i = rng.random(si) < density
        mask_j = rng.random(sj) < density
        pi = pi * (0.25 + 0.75 * mask_i)
        pj = pj * (0.25 + 0.75 * mask_j)
        patch = strength * np.outer(pi, pj) + rng.normal(0.0, strength * 0.18, size=(si, sj))
        patch = np.clip(patch, 0.0, 0.30)
        mat[ai:bi, aj:bj] = np.maximum(mat[ai:bi, aj:bj], patch)
        mat[aj:bj, ai:bi] = np.maximum(mat[aj:bj, ai:bi], patch.T)

    # Prominent faint off-diagonal patches visible in original:
    # M1 vs M7/M8 (horizontal band near bottom-left & vertical band near top-right)
    _add_crosstalk(0, 6, 0.30, density=0.65)
    _add_crosstalk(0, 7, 0.26, density=0.58)
    _add_crosstalk(0, 8, 0.19, density=0.55)
    # Very faint diffuse haze between M1 and M4/M5/M6/M10
    _add_crosstalk(0, 3, 0.15, density=0.52)
    _add_crosstalk(0, 4, 0.12, density=0.42)
    _add_crosstalk(0, 5, 0.11, density=0.42)
    _add_crosstalk(0, 9, 0.13, density=0.40)
    # Faint sparse streaks involving M2, M3, M4 with later clusters
    _add_crosstalk(1, 3, 0.13, density=0.40)
    _add_crosstalk(1, 9, 0.11, density=0.35)
    _add_crosstalk(1, 10, 0.11, density=0.35)
    _add_crosstalk(2, 4, 0.10, density=0.35)
    _add_crosstalk(2, 10, 0.10, density=0.30)
    _add_crosstalk(3, 9, 0.10, density=0.30)
    _add_crosstalk(4, 10, 0.08, density=0.30)
    _add_crosstalk(5, 9, 0.10, density=0.30)

    # Ultra-light background stipple (keeps background crisp near-white like Nature)
    bg_noise = rng.normal(0.0, 0.008, size=(n, n))
    bg_noise = 0.5 * (bg_noise + bg_noise.T)
    zero_mask = mat < 0.02
    mat[zero_mask] = np.clip(bg_noise[zero_mask], 0.0, 0.025)

    # Enforce symmetry and crisp dark diagonal
    mat = 0.5 * (mat + mat.T)
    np.fill_diagonal(mat, 1.0)
    return np.clip(mat, 0.0, 1.0)


def main():
    cluster_colors, cmap = _resolve_colors_and_cmap()
    mat = build_similarity_matrix(CLUSTER_SIZES, seed=202604)
    n = mat.shape[0]
    edges = np.cumsum([0] + CLUSTER_SIZES)

    # Exact reference canvas proportions (769 x 569 -> 7.69 x 5.69 in)
    fig = plt.figure(figsize=(7.69, 5.69), facecolor="#FFFFFF")

    # Main square heatmap axes: x=[90, 502]/769, y=[64, 476]/569 (measured from bottom)
    hm_x, hm_y, hm_w, hm_h = 0.1170, 0.1125, 0.5358, 0.7241
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])
    ax_hm.imshow(
        mat,
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="nearest",
        origin="upper",
    )

    # Black outline boxes around each diagonal block
    for a, b in zip(edges[:-1], edges[1:]):
        rect = mpatches.Rectangle(
            (a - 0.5, a - 0.5),
            b - a,
            b - a,
            linewidth=1.15,
            edgecolor="#111111",
            facecolor="none",
            zorder=4,
        )
        ax_hm.add_patch(rect)

    ax_hm.set_xlim(-0.5, n - 0.5)
    ax_hm.set_ylim(n - 0.5, -0.5)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for spine in ax_hm.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.30)
        spine.set_edgecolor("#111111")
        spine.set_zorder(6)

    # Top annotation color bar (sits tightly above heatmap)
    top_gap = 0.0055
    top_h = 0.0300
    ax_top = fig.add_axes([hm_x, hm_y + hm_h + top_gap, hm_w, top_h])
    for (a, b), col in zip(zip(edges[:-1], edges[1:]), cluster_colors):
        ax_top.add_patch(
            mpatches.Rectangle((a, 0.0), b - a, 1.0, facecolor=col, edgecolor="none")
        )
    ax_top.set_xlim(0, n)
    ax_top.set_ylim(0, 1)
    ax_top.axis("off")

    # Right annotation color bar (sits slightly right of heatmap)
    right_gap = 0.0110
    right_w = 0.0220
    ax_right = fig.add_axes([hm_x + hm_w + right_gap, hm_y, right_w, hm_h])
    for (a, b), col in zip(zip(edges[:-1], edges[1:]), cluster_colors):
        # Inverted y-axis so M1 is at the top matching heatmap origin="upper"
        ax_right.add_patch(
            mpatches.Rectangle((0.0, n - b), 1.0, b - a, facecolor=col, edgecolor="none")
        )
    ax_right.set_xlim(0, 1)
    ax_right.set_ylim(0, n)
    ax_right.axis("off")

    # Full-figure overlay axes for crisp panel label, title, connector elbows, and right-side labels
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])

    # Panel label 'a' (bold sans-serif top-left, Nature style)
    ax_ov.text(
        0.052,
        0.920,
        "a",
        fontsize=19,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Legend column title aligned above right-side labels
    x_text = 0.742
    ax_ov.text(
        x_text + 0.012,
        0.920,
        "核心模块",
        fontsize=13.0,
        fontweight="normal",
        color="#111111",
        ha="left",
        va="center",
    )

    # Compute exact bar segment vertical midpoints in figure coordinates
    bar_right_x = hm_x + hm_w + right_gap + right_w
    line_start_x = bar_right_x + 0.0075
    line_elbow_x = x_text - 0.0115
    line_end_x = x_text - 0.0055

    # Evenly spaced vertical label positions from top of bar slightly inset to bottom
    label_ys = np.linspace(hm_y + hm_h - 0.018, hm_y + 0.018, len(CLUSTER_SIZES))

    for idx, ((a, b), col, lbl, ly) in enumerate(
        zip(zip(edges[:-1], edges[1:]), cluster_colors, CLUSTER_LABELS, label_ys)
    ):
        mid_norm = 1.0 - 0.5 * (a + b) / float(n)
        by = hm_y + mid_norm * hm_h
        # Clean non-crossing elbow polyline: diagonal from bar side to label y, tiny horizontal tick
        ax_ov.plot(
            [line_start_x, line_elbow_x, line_end_x],
            [by, ly, ly],
            color=col,
            linewidth=1.75,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3,
        )
        ax_ov.text(
            x_text,
            ly,
            lbl,
            fontsize=11.0,
            color="#111111",
            ha="left",
            va="center",
        )

    # Bottom horizontal colorbar (matching reference position & proportion)
    cb_x, cb_y, cb_w, cb_h = 0.415, 0.072, 0.130, 0.025
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0.0, 1.0, 256)[None, :]
    ax_cb.imshow(grad, cmap=cmap, aspect="auto", vmin=0.0, vmax=1.0)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for spine in ax_cb.spines.values():
        spine.set_visible(False)

    # Colorbar title and endpoint labels (clean spacing, zero overlap)
    cb_mid_y = cb_y + 0.5 * cb_h
    ax_ov.text(
        cb_x - 0.036,
        cb_mid_y,
        "杰卡德指数",
        fontsize=11.8,
        color="#111111",
        ha="right",
        va="center",
    )
    ax_ov.text(
        cb_x - 0.008,
        cb_mid_y,
        "0",
        fontsize=11.5,
        color="#111111",
        ha="right",
        va="center",
    )
    ax_ov.text(
        cb_x + cb_w + 0.008,
        cb_mid_y,
        "1",
        fontsize=11.5,
        color="#111111",
        ha="left",
        va="center",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
