import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle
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


def _resolve_theme():
    """Return default reference colors or theme-recolored palette when env vars are set."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors from original Nature Structural & Molecular Biology figure
    bar_colors = ["#0071BD", "#D95218", "#EDB11F", "#7E2E8D", "#78AC30", "#4EBEEE"]
    cond_strip_colors = ["#0272BC", "#A31430", "#78AC30"]
    sphere_bases = [
        ("#2F79C6", "#5FA3E8", "#C8E4FF"),  # blue
        ("#D14943", "#F07B75", "#FFD5D2"),  # red
        ("#70AA36", "#A4DB6C", "#E2F7C9"),  # green
    ]
    green_box = "#00B050"
    ref_cyan = "#26B5E8"
    pval_red = "#D62728"
    nan_color = "#8E8E8E"
    box_face = "#FFFFFF"

    cmap_signed = mcolors.LinearSegmentedColormap.from_list(
        "orig_orange_white_green",
        [(0.0, "#CC6601"), (0.5, "#FFFFFF"), (1.0, "#006600")],
    )
    cmap_dist = mcolors.LinearSegmentedColormap.from_list(
        "orig_dist_rwb",
        [
            (0.00, "#750000"),
            (0.11, "#AA0A0A"),
            (0.24, "#D14B4B"),
            (0.36, "#F0B8B8"),
            (0.45, "#FFFFFF"),
            (0.54, "#DCE0FA"),
            (0.68, "#5F66DB"),
            (0.84, "#0610B2"),
            (1.00, "#00005E"),
        ],
    )

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        bar_colors = pal[:6]
        cond_strip_colors = [pal[0], pal[1], pal[2]]
        sphere_bases = []
        for idx in range(3):
            c = mcolors.to_rgb(pal[idx])
            dark = tuple(max(0.0, v * 0.72) for v in c)
            light = tuple(min(1.0, v * 0.45 + 0.55) for v in c)
            sphere_bases.append((dark, c, light))
        green_box = pal[2]
        ref_cyan = pal[0]
        pval_red = pal[1]
        box_face = mcolors.to_hex(tuple(min(1.0, v * 0.18 + 0.82) for v in mcolors.to_rgb(pal[0])))

    if cmap_name:
        cmap_signed = plt.get_cmap(cmap_name)
        cmap_dist = plt.get_cmap(cmap_name)

    cmap_dist = cmap_dist.copy()
    cmap_dist.set_bad(color=nan_color)

    return {
        "has_pal": has_pal,
        "bar_colors": bar_colors,
        "cond_strip_colors": cond_strip_colors,
        "sphere_bases": sphere_bases,
        "green_box": green_box,
        "ref_cyan": ref_cyan,
        "pval_red": pval_red,
        "nan_color": nan_color,
        "box_face": box_face,
        "cmap_signed": cmap_signed,
        "cmap_dist": cmap_dist,
    }


def _draw_sphere(ax, x, y, r, colors, zorder=5):
    dark, mid, light = colors
    # Outer shading circle
    ax.add_patch(
        plt.Circle((x, y), r, facecolor=dark, edgecolor="#222222", linewidth=0.35, zorder=zorder)
    )
    # Midtone offset slightly toward upper-left
    ax.add_patch(
        plt.Circle(
            (x - r * 0.10, y + r * 0.10),
            r * 0.78,
            facecolor=mid,
            edgecolor="none",
            zorder=zorder + 0.1,
        )
    )
    # Specular highlight
    ax.add_patch(
        plt.Circle(
            (x - r * 0.28, y + r * 0.28),
            r * 0.30,
            facecolor=light,
            edgecolor="none",
            alpha=0.92,
            zorder=zorder + 0.2,
        )
    )


def _draw_panel_a(fig, theme):
    ax = fig.add_axes([0.025, 0.775, 0.260, 0.200])
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    sb = theme["sphere_bases"]
    r = 0.031

    # Top labels
    top_labels = [("基准态", 0.16, 0.96), ("扰动态A", 0.49, 0.96), ("扰动态B", 0.82, 0.96)]
    for txt, lx, ly in top_labels:
        ax.text(lx, ly, txt, fontsize=8.0, ha="center", va="center", color="#111111")

    # Top 3 sphere clusters (6 spheres each, hex-ish pack)
    group_centers = [0.16, 0.49, 0.82]
    offsets6 = [(-0.072, 0.045), (-0.015, 0.055), (0.042, 0.045), (-0.055, -0.022), (0.010, -0.028), (0.068, -0.012)]
    for g_idx, cx in enumerate(group_centers):
        for dx, dy in offsets6:
            _draw_sphere(ax, cx + dx, 0.840 + dy, r, sb[g_idx])

    # Converging bracket lines into mixed pool
    ax.plot([0.16, 0.16, 0.82, 0.82], [0.765, 0.735, 0.735, 0.765], color="#222222", lw=0.85)
    ax.plot([0.49, 0.49], [0.765, 0.700], color="#222222", lw=0.85)
    ax.annotate(
        "",
        xy=(0.49, 0.678),
        xytext=(0.49, 0.715),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.85, mutation_scale=7),
    )

    # Mixed pool of spheres
    rng = np.random.default_rng(11)
    mix_pts = [
        (0.32, 0.615, 0), (0.40, 0.635, 2), (0.48, 0.612, 1), (0.56, 0.640, 0), (0.64, 0.610, 2),
        (0.28, 0.545, 2), (0.37, 0.560, 1), (0.45, 0.538, 0), (0.53, 0.562, 2), (0.61, 0.548, 1), (0.69, 0.558, 0),
        (0.33, 0.485, 1), (0.42, 0.480, 2), (0.51, 0.488, 1), (0.59, 0.482, 0), (0.67, 0.492, 2),
    ]
    for mx, my, c_idx in mix_pts:
        _draw_sphere(ax, mx + rng.uniform(-0.008, 0.008), my + rng.uniform(-0.008, 0.008), r, sb[c_idx])

    # Arrow down with label "聚类"
    ax.annotate(
        "",
        xy=(0.47, 0.375),
        xytext=(0.47, 0.448),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.95, mutation_scale=8),
    )
    ax.text(0.505, 0.415, "聚类", fontsize=8.5, ha="left", va="center", color="#111111")

    # L-shaped clustering space frame (matching original left+bottom axes)
    ax.plot([0.165, 0.165, 0.855], [0.360, 0.140, 0.140], color="#111111", lw=1.05, zorder=2)

    # 3 oval clusters with mixed spheres inside
    oval1 = Ellipse((0.325, 0.285), 0.23, 0.145, facecolor="#FFFFFF", edgecolor="#222222", lw=0.75, zorder=3)
    oval2 = Ellipse((0.635, 0.295), 0.25, 0.155, facecolor="#FFFFFF", edgecolor="#222222", lw=0.75, zorder=3)
    oval3 = Ellipse((0.465, 0.195), 0.20, 0.115, facecolor="#FFFFFF", edgecolor="#222222", lw=0.75, zorder=3)
    for ov in (oval1, oval2, oval3):
        ax.add_patch(ov)

    ov_spheres = [
        # oval 1 (mostly red/blue)
        (0.265, 0.305, 1), (0.335, 0.312, 1), (0.390, 0.282, 0), (0.292, 0.255, 0), (0.352, 0.250, 2),
        # oval 2 (mostly blue/green)
        (0.575, 0.322, 0), (0.648, 0.330, 0), (0.710, 0.298, 2), (0.605, 0.262, 0), (0.678, 0.252, 2),
        # oval 3 (mixed small)
        (0.415, 0.205, 2), (0.470, 0.220, 1), (0.515, 0.188, 1), (0.452, 0.168, 2),
    ]
    for sx, sy, c_idx in ov_spheres:
        _draw_sphere(ax, sx, sy, r * 0.90, sb[c_idx], zorder=4.5)

    # Bottom 3 diverging arrows to separated groups
    for tx in (0.19, 0.49, 0.79):
        ax.annotate(
            "",
            xy=(tx, 0.088),
            xytext=(0.49, 0.138),
            arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.80, mutation_scale=7),
        )

    bot_offsets = [(-0.042, 0.008), (0.015, 0.015), (0.048, -0.025), (-0.012, -0.032)]
    for g_idx, cx in enumerate((0.19, 0.49, 0.79)):
        for dx, dy in bot_offsets:
            _draw_sphere(ax, cx + dx, 0.045 + dy, r * 0.92, sb[g_idx])


def _draw_panel_b(fig, theme):
    # Horizontal stacked bar chart: cluster proportions per condition (exact counts from Fig 4d)
    counts = np.array(
        [
            [847, 205, 148, 212, 262, 14],  # 基准态 (sum 1688)
            [672, 251, 199, 353, 195, 18],  # 扰动态A (sum 1688)
            [718, 473, 290, 36, 118, 53],   # 扰动态B (sum 1688)
        ],
        dtype=float,
    )
    pct = counts / counts.sum(axis=1, keepdims=True) * 100.0
    row_labels = ["基准态", "扰动态A", "扰动态B"]
    colors = theme["bar_colors"]

    ax = fig.add_axes([0.382, 0.840, 0.228, 0.086])
    y_pos = np.array([2.0, 1.0, 0.0])  # top to bottom
    left = np.zeros(3)
    for k in range(6):
        ax.barh(
            y_pos,
            pct[:, k],
            left=left,
            height=0.72,
            color=colors[k],
            edgecolor="#111111",
            linewidth=0.70,
            label=str(k + 1),
        )
        left += pct[:, k]

    ax.set_xlim(0, 100)
    ax.set_ylim(-0.55, 2.55)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(row_labels, fontsize=8.0, color="#111111")
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"], fontsize=7.6, color="#111111")
    ax.tick_params(axis="x", length=2.5, width=0.7, pad=2.5)
    ax.tick_params(axis="y", length=0, pad=4.0)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.7)
    ax.spines["bottom"].set_color("#222222")

    # Legend in 2 rows x 3 cols above panel b (row-major order: 1 2 3 / 4 5 6)
    order = [0, 3, 1, 4, 2, 5]
    handles = [
        mpatches.Patch(facecolor=colors[k], edgecolor="#111111", linewidth=0.6, label=str(k + 1))
        for k in order
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.48, 1.06),
        ncol=3,
        frameon=False,
        fontsize=7.8,
        handlelength=1.1,
        handleheight=0.85,
        columnspacing=1.8,
        labelspacing=0.45,
        handletextpad=0.5,
    )


def _draw_panel_c(fig, theme):
    vals = np.array(
        [
            [-8.4, 0.0, -2.2, 9.3, 2.8, 0.0],
            [-5.1, 29.5, 12.3, -29.7, -14.1, 5.7],
        ],
        dtype=float,
    )
    txt_vals = [
        ["−8.4", "0", "−2.2", "9.3", "2.8", "0"],
        ["−5.1", "29.5", "12.3", "−29.7", "−14.1", "5.7"],
    ]
    norm = mcolors.Normalize(vmin=-6.0, vmax=6.0)
    cmap = theme["cmap_signed"]

    ax = fig.add_axes([0.748, 0.853, 0.238, 0.068])
    ax.imshow(vals, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")

    # Cell border grid
    for i in range(3):
        ax.axhline(i - 0.5, color="#222222", lw=0.65)
    for j in range(7):
        ax.axvline(j - 0.5, color="#222222", lw=0.65)

    for i in range(2):
        for j in range(6):
            v = vals[i, j]
            rgba = cmap(norm(np.clip(v, -6.0, 6.0)))
            lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            tcol = "#FFFFFF" if lum < 0.42 else "#111111"
            ax.text(j, i, txt_vals[i][j], ha="center", va="center", fontsize=6.9, color=tcol)

    ax.set_xticks(np.arange(6))
    ax.set_xticklabels([f"C{k}" for k in range(1, 7)], fontsize=7.6, color="#111111")
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["扰动态A", "扰动态B"], fontsize=7.8, color="#111111")
    ax.tick_params(length=0, pad=3.5)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_color("#222222")

    # Mini horizontal colorbar below right of Panel c
    cax = fig.add_axes([0.876, 0.818, 0.110, 0.009])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-6, -4, -2, 0, 2, 4, 6])
    cb.set_ticklabels(["−6", "−4", "−2", "0", "2", "4", "6"])
    cb.ax.tick_params(labelsize=6.6, length=1.8, width=0.55, pad=1.8)
    cb.outline.set_linewidth(0.55)
    fig.text(
        0.931,
        0.793,
        "有符号 $-\\log_{10}$\n(FDR 对比基准)",
        fontsize=6.8,
        ha="center",
        va="top",
        color="#111111",
        linespacing=1.18,
    )


def _synth_distance_matrix(cluster_idx, cond_idx, n_samples):
    """Synthesize realistic 28x28 symmetric spatial distance matrix matching Fig 4d cluster topologies."""
    rng = np.random.default_rng(1000 + cond_idx * 37 + cluster_idx * 13)
    N = 28
    idx = np.arange(N)
    dist = np.abs(idx[:, None] - idx[None, :]).astype(float)

    # Calibrated polymer distance rising smoothly with separation (center ~0.68 = white/pale blue)
    ii, jj = np.meshgrid(idx, idx, indexing="ij")
    in_d1 = (ii < 16) & (jj < 16)
    in_d2 = (ii >= 16) & (jj >= 16)
    off_block = ((ii < 16) & (jj >= 16)) | ((ii >= 16) & (jj < 16))
    diag_boost = np.exp(-dist / 1.9)

    # Base curve: 0.08 on diag -> ~0.48 at sep=5 -> ~0.68 at sep=11 -> ~0.88 at sep=20
    M = 0.22 + 0.14 * (dist ** 0.52)

    if cluster_idx == 0:
        # Cluster 1: broad soft-red/pink diagonal & blocks, white-lavender far corners (very bright & warm)
        M = 0.26 + 0.125 * (dist ** 0.50)
        M[in_d1] -= 0.13
        M[in_d2] -= 0.12
        M[off_block] += 0.01
        if cond_idx == 1:
            M[in_d1] += 0.02
            M[off_block] += 0.08
        elif cond_idx == 2:
            M[in_d1] -= 0.03
            M[off_block] += 0.12
    elif cluster_idx == 1:
        # Cluster 2: open/mottled blue-white throughout, crisp narrow diagonal, mild sub-domain bottom-right
        M = 0.34 + 0.155 * (dist ** 0.50)
        M[in_d1] += 0.08
        sub_br = (ii >= 19) & (jj >= 19)
        M[sub_br] -= 0.16
        M[off_block] += 0.09
        if cond_idx == 1:
            M[in_d1] += 0.06
            M[off_block] += 0.05
        elif cond_idx == 2:
            M[in_d2] -= 0.03
            M[off_block] -= 0.02
    elif cluster_idx == 2:
        # Cluster 3: compact warm-red 区段Ⅰ (black box), open mottled-blue 区段Ⅱ and off-diagonal corners
        M = 0.30 + 0.155 * (dist ** 0.50)
        M[in_d1] -= 0.24
        M[in_d2] += 0.07
        M[off_block] += 0.12
        if cond_idx == 0:
            M[in_d1] -= 0.02
        elif cond_idx == 1:
            M[in_d1] -= 0.02
            M[off_block] += 0.05
        elif cond_idx == 2:
            M[in_d1] -= 0.04
            M[in_d2] += 0.06
    elif cluster_idx == 3:
        # Cluster 4: open mottled-blue 区段Ⅰ, compact red 区段Ⅱ (green box), blue off-diagonal corners
        M = 0.30 + 0.155 * (dist ** 0.50)
        M[in_d1] += 0.09
        M[in_d2] -= 0.26
        M[off_block] += 0.12
        if cond_idx == 2:
            M[in_d2] -= 0.04
            M[off_block] += 0.06
    else:
        # Cluster 5: tight red diagonal ribbon, pale white-pink interiors with blue far corners
        M = 0.28 + 0.135 * (dist ** 0.50)
        M[in_d1] += 0.02
        M[in_d2] -= 0.01
        mid_off = ((ii < 13) & (jj >= 15)) | ((ii >= 15) & (jj < 13))
        M[mid_off] += 0.09
        far_corner = ((ii < 7) & (jj >= 21)) | ((ii >= 21) & (jj < 7))
        M[far_corner] -= 0.12
        if cond_idx == 2:
            M[in_d1] += 0.05
            M[off_block] += 0.08

    # Tight crimson diagonal ridge
    M = M - 0.22 * diag_boost

    # Multi-scale symmetric chromatin-like patch + pixel speckle noise
    raw = rng.normal(0.0, 1.0, (N, N))
    raw = 0.5 * (raw + raw.T)
    pad = np.pad(raw, 1, mode="edge")
    smooth = (
        pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:]
        + pad[1:-1, :-2] + pad[1:-1, 1:-1] + pad[1:-1, 2:]
        + pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]
    ) / 9.0

    # Subtle row/col variation matching real imaging brightness streaks
    stripe = rng.normal(0.0, 0.045, N)
    stripe_mat = stripe[:, None] + stripe[None, :]

    # Stronger texture in smaller clusters (e.g., n=36 is visibly speckled!)
    noise_amp = 0.145 * np.sqrt(185.0 / max(n_samples, 30))
    M = M + noise_amp * (0.62 * raw + 0.38 * smooth) + 0.55 * stripe_mat
    # Keep diagonal consistently dark red (with slight jitter)
    diag_vals = np.clip(0.05 + rng.uniform(0.0, 0.08, N), 0.02, 0.16)
    np.fill_diagonal(M, diag_vals)
    M = np.clip(M, 0.0, 1.46)

    # NaN cross in Row 1 (扰动态A), Cluster 1 at index 10 (tick 19.0)
    if cond_idx == 1 and cluster_idx == 0:
        M[10, :] = np.nan
        M[:, 10] = np.nan

    return M


def _draw_panel_d(fig, theme):
    counts_grid = [
        [847, 205, 148, 212, 262],
        [672, 251, 199, 353, 195],
        [718, 473, 290, 36, 118],
    ]
    cond_labels = ["基准态\n$n = 1{,}688$", "扰动态A\n$n = 1{,}688$", "扰动态B\n$n = 1{,}688$"]
    y_tick_pos = [0, 5, 10, 16, 21, 27]
    y_tick_lab = ["18.0", "18.5", "19.0", "19.7", "20.2", "20.8"]

    # Square axes dimensions for figsize (10.0, 14.16)
    fig_ar = 14.16 / 10.0  # H / W
    w = 0.150
    h = w / fig_ar  # exact 1:1 square
    gap_x = 0.0375
    gap_y = 0.0235
    x0 = 0.086
    y_top_row = 0.634

    for r in range(3):
        yb = y_top_row - r * (h + gap_y)
        # Left vertical condition color strip
        strip = Rectangle(
            (0.038, yb),
            0.0065,
            h,
            facecolor=theme["cond_strip_colors"][r],
            edgecolor="none",
            transform=fig.transFigure,
            clip_on=False,
        )
        fig.add_artist(strip)
        fig.text(
            0.020,
            yb + h * 0.5,
            cond_labels[r],
            rotation=90,
            ha="center",
            va="center",
            fontsize=7.8,
            color="#111111",
            linespacing=1.18,
        )

        for c in range(5):
            xl = x0 + c * (w + gap_x)
            ax = fig.add_axes([xl, yb, w, h])
            n_val = counts_grid[r][c]
            M = _synth_distance_matrix(c, r, n_val)
            ax.imshow(
                M,
                cmap=theme["cmap_dist"],
                vmin=0.0,
                vmax=1.5,
                aspect="equal",
                interpolation="nearest",
                origin="upper",
            )

            # Column title on top row
            if r == 0:
                ax.text(
                    0.5,
                    1.155,
                    f"簇群 {c + 1}",
                    transform=ax.transAxes,
                    ha="center",
                    va="bottom",
                    fontsize=8.3,
                    color="#111111",
                )
            # Sample size annotation right-aligned above each heatmap
            ax.text(
                1.0,
                1.028,
                f"$n = {n_val}$",
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=6.9,
                color="#111111",
            )

            # Highlight domain boxes: Cluster 3 -> 区段Ⅰ (black), Cluster 4 -> 区段Ⅱ (green)
            if c == 2:
                rect = Rectangle(
                    (-0.42, -0.42), 16.0, 16.0, facecolor="none", edgecolor="#000000", linewidth=1.85, zorder=5
                )
                ax.add_patch(rect)
            elif c == 3:
                rect = Rectangle(
                    (15.58, 15.58),
                    11.84,
                    11.84,
                    facecolor="none",
                    edgecolor=theme["green_box"],
                    linewidth=1.85,
                    zorder=5,
                )
                ax.add_patch(rect)

            ax.set_yticks(y_tick_pos)
            ax.set_yticklabels(y_tick_lab, fontsize=6.4, color="#111111")
            ax.set_xticks([])
            ax.tick_params(axis="y", length=1.8, width=0.55, pad=2.0)
            for sp in ax.spines.values():
                sp.set_linewidth(0.55)
                sp.set_color("#333333")

    # Legend + Colorbar strip directly under Panel d
    # Black & green legend boxes
    fig.add_artist(
        Rectangle((0.602, 0.340), 0.0115, 0.0082, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.4, transform=fig.transFigure)
    )
    fig.text(0.618, 0.344, "区段Ⅰ", fontsize=7.6, va="center", ha="left", color="#111111")

    fig.add_artist(
        Rectangle(
            (0.665, 0.340),
            0.0115,
            0.0082,
            facecolor="#FFFFFF",
            edgecolor=theme["green_box"],
            linewidth=1.4,
            transform=fig.transFigure,
        )
    )
    fig.text(0.681, 0.344, "区段Ⅱ", fontsize=7.6, va="center", ha="left", color="#111111")

    # Colorbar
    cax = fig.add_axes([0.735, 0.340, 0.205, 0.0095])
    sm = plt.cm.ScalarMappable(cmap=theme["cmap_dist"], norm=mcolors.Normalize(vmin=0.0, vmax=1.5))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([0.0, 0.5, 1.0, 1.5])
    cb.set_ticklabels(["0", "0.5", "1.0", "1.5"])
    cb.ax.tick_params(labelsize=6.8, length=2.0, width=0.6, pad=2.0)
    cb.outline.set_linewidth(0.55)
    fig.text(0.8375, 0.354, "中位空间距离 (μm)", fontsize=7.8, ha="center", va="bottom", color="#111111")

    # NaN swatch
    fig.add_artist(
        Rectangle(
            (0.948, 0.340),
            0.010,
            0.0082,
            facecolor=theme["nan_color"],
            edgecolor="#444444",
            linewidth=0.5,
            transform=fig.transFigure,
        )
    )
    fig.text(0.962, 0.344, "缺失", fontsize=7.3, va="center", ha="left", color="#111111")


def _draw_styled_boxplot(ax, data_list, labels, theme, ylim, yticks, ylabel, notch=True, rot=36):
    bp = ax.boxplot(
        data_list,
        notch=notch,
        widths=0.46,
        patch_artist=True,
        showfliers=True,
        medianprops=dict(color="#111111", linewidth=1.25),
        whiskerprops=dict(color="#222222", linewidth=0.80, linestyle="-"),
        capprops=dict(color="#222222", linewidth=0.80),
        boxprops=dict(facecolor=theme["box_face"], edgecolor="#111111", linewidth=0.85),
        flierprops=dict(marker="o", markersize=1.4, markerfacecolor="#222222", markeredgecolor="none", alpha=0.72),
    )
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=7.2, length=2.5, width=0.65, pad=2.5)
    ax.set_xticks(np.arange(1, len(labels) + 1))
    ax.set_xticklabels(labels, fontsize=7.0, rotation=rot, ha="right", rotation_mode="anchor", color="#111111")
    ax.tick_params(axis="x", length=2.5, width=0.65, pad=2.0)
    ax.set_ylabel(ylabel, fontsize=7.6, color="#111111", labelpad=4.0)
    ax.grid(True, axis="both", color="#E6E6E6", linewidth=0.55, zorder=0)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_color("#888888")
        ax.spines[sp].set_linewidth(0.55)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#222222")
        ax.spines[sp].set_linewidth(0.75)
    return bp


def _draw_sig_brackets(ax, p_outer, p_left, p_right):
    # Draw above top spine in axes fraction coords (x in data, y in transAxes)
    trans = ax.get_xaxis_transform()
    # Left inner bracket (1 to 1.94)
    ax.plot([1.0, 1.94], [1.035, 1.035], color="#222222", lw=0.7, transform=trans, clip_on=False)
    ax.text(1.43, 1.048, p_left, ha="center", va="bottom", fontsize=5.35, color="#111111", transform=trans, clip_on=False)
    # Right inner bracket (2.06 to 3)
    ax.plot([2.06, 3.0], [1.035, 1.035], color="#222222", lw=0.7, transform=trans, clip_on=False)
    ax.text(2.57, 1.048, p_right, ha="center", va="bottom", fontsize=5.35, color="#111111", transform=trans, clip_on=False)
    # Outer bracket (1 to 3)
    ax.plot([1.0, 3.0], [1.148, 1.148], color="#222222", lw=0.7, transform=trans, clip_on=False)
    ax.text(2.0, 1.162, p_outer, ha="center", va="bottom", fontsize=5.6, color="#111111", transform=trans, clip_on=False)


def _draw_summary_table(fig, bbox, title, rows):
    ax = fig.add_axes(bbox)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    col_edges = [0.0, 0.21, 0.473, 0.736, 1.0]
    row_edges = [0.0, 0.215, 0.430, 0.645, 1.0]  # bottom -> top (last row is tall header)

    # Borders
    for y in row_edges:
        ax.plot([0, 1], [y, y], color="#333333", lw=0.65)
    for x in col_edges:
        ax.plot([x, x], [0, 1], color="#333333", lw=0.65)

    headers = [title, "基准态 vs\n扰动态A", "基准态 vs\n扰动态B", "扰动态B vs\n扰动态A"]
    yc_hdr = 0.5 * (row_edges[3] + row_edges[4])
    for j, htxt in enumerate(headers):
        xc = 0.5 * (col_edges[j] + col_edges[j + 1])
        ax.text(xc, yc_hdr, htxt, ha="center", va="center", fontsize=6.7, color="#111111", linespacing=1.22)

    for i, rdata in enumerate(rows):
        yc = 0.5 * (row_edges[2 - i] + row_edges[3 - i])
        for j, cell in enumerate(rdata):
            xc = 0.5 * (col_edges[j] + col_edges[j + 1])
            ax.text(xc, yc, cell, ha="center", va="center", fontsize=6.9, color="#111111")


def _synth_box_data(rng, n, med, q1, q3, lo_clip, hi_clip, extra_outliers=None):
    """Generate sample matching target median, Q1, Q3 cleanly."""
    # Piecewise normal around median matching asymmetric IQR
    half = n // 2
    s_lo = (med - q1) / 0.6745
    s_hi = (q3 - med) / 0.6745
    lo = med - np.abs(rng.normal(0, s_lo, half))
    hi = med + np.abs(rng.normal(0, s_hi, n - half))
    vals = np.clip(np.concatenate([lo, hi]), lo_clip, hi_clip)
    if extra_outliers is not None:
        vals = np.concatenate([vals, np.array(extra_outliers, dtype=float)])
    return vals


def _draw_bottom_panels(fig, theme):
    rng = np.random.default_rng(42)

    # ---- Panel e: 区段Ⅰ median distance ----
    e_data = [
        _synth_box_data(rng, 180, 0.591, 0.580, 0.600, 0.556, 0.625, [0.548]),
        _synth_box_data(rng, 180, 0.625, 0.612, 0.635, 0.592, 0.656, [0.579, 0.660]),
        _synth_box_data(rng, 180, 0.617, 0.608, 0.624, 0.587, 0.644, [0.574]),
    ]
    ax_e = fig.add_axes([0.102, 0.214, 0.152, 0.090])
    _draw_styled_boxplot(
        ax_e,
        e_data,
        ["基准态", "扰动态A", "扰动态B"],
        theme,
        ylim=(0.50, 0.70),
        yticks=[0.50, 0.54, 0.58, 0.62, 0.66, 0.70],
        ylabel="区段Ⅰ 中位距离 (μm)",
        rot=38,
    )
    ax_e.axhline(np.median(e_data[0]), color=theme["ref_cyan"], linestyle="--", linewidth=0.95, zorder=1)
    _draw_sig_brackets(ax_e, r"$P = 2.31 \times 10^{-22}$", r"$P = 1.07 \times 10^{-25}$", r"$P = 0.00549$")

    # ---- Panel f: 区段Ⅰ Rank-sum test P value ----
    f_b1 = np.concatenate([rng.uniform(0.001, 0.040, 80), rng.uniform(0.040, 0.205, 42), rng.uniform(0.205, 0.42, 22), rng.uniform(0.45, 0.85, 8)])
    f_b2 = np.concatenate([rng.uniform(0.001, 0.045, 80), rng.uniform(0.045, 0.215, 42), rng.uniform(0.215, 0.41, 22), rng.uniform(0.46, 0.64, 6)])
    f_b3 = np.concatenate([rng.uniform(0.02, 0.255, 40), rng.uniform(0.255, 0.451, 40), rng.uniform(0.451, 0.750, 40), rng.uniform(0.750, 0.99, 40)])
    f_data = [f_b1, f_b2, f_b3]
    ax_f = fig.add_axes([0.354, 0.214, 0.152, 0.090])
    _draw_styled_boxplot(
        ax_f,
        f_data,
        ["基准态 vs\n扰动态A", "基准态 vs\n扰动态B", "扰动态B vs\n扰动态A"],
        theme,
        ylim=(-0.02, 1.02),
        yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        ylabel="秩和检验 (P 值)",
        rot=36,
    )
    ax_f.axhline(0.05, color=theme["pval_red"], linestyle="--", linewidth=0.90, zorder=1)
    ax_f.text(1.025, 0.05, "P = 0.05", transform=ax_f.get_yaxis_transform(), fontsize=6.4, color=theme["pval_red"], va="center", ha="left")

    # ---- Table 1 (区段Ⅰ) ----
    _draw_summary_table(
        fig,
        [0.560, 0.218, 0.425, 0.086],
        "区段Ⅰ",
        [
            ["均值", "0.134", "0.126", "0.489"],
            ["中位数", "0.040", "0.045", "0.451"],
            ["显著性", "56%", "51%", "5%"],
        ],
    )

    # ---- Panel g: 区段Ⅱ median distance ----
    g_data = [
        _synth_box_data(rng, 180, 0.582, 0.573, 0.591, 0.555, 0.614, [0.530]),
        _synth_box_data(rng, 180, 0.602, 0.592, 0.612, 0.570, 0.642, [0.555]),
        _synth_box_data(rng, 180, 0.643, 0.633, 0.654, 0.610, 0.674),
    ]
    ax_g = fig.add_axes([0.102, 0.054, 0.152, 0.090])
    _draw_styled_boxplot(
        ax_g,
        g_data,
        ["基准态", "扰动态A", "扰动态B"],
        theme,
        ylim=(0.50, 0.70),
        yticks=[0.50, 0.54, 0.58, 0.62, 0.66, 0.70],
        ylabel="区段Ⅱ 中位距离 (μm)",
        rot=38,
    )
    ax_g.axhline(np.median(g_data[0]), color=theme["ref_cyan"], linestyle="--", linewidth=0.95, zorder=1)
    _draw_sig_brackets(ax_g, r"$P = 1.19 \times 10^{-27}$", r"$P = 2.62 \times 10^{-17}$", r"$P = 2.7 \times 10^{-33}$")

    # ---- Panel h: 区段Ⅱ Rank-sum test P value ----
    h_b1 = np.concatenate([rng.uniform(0.002, 0.060, 40), rng.uniform(0.060, 0.201, 40), rng.uniform(0.201, 0.415, 40), rng.uniform(0.415, 0.92, 36), [0.99]])
    h_b2 = np.concatenate([rng.uniform(0.0, 0.0005, 110), rng.uniform(0.0005, 0.004, 30), rng.uniform(0.005, 0.056, 12)])
    h_b3 = np.concatenate([rng.uniform(0.0, 0.003, 50), rng.uniform(0.003, 0.012, 40), rng.uniform(0.012, 0.055, 36), rng.uniform(0.06, 0.14, 18), rng.uniform(0.18, 0.99, 12)])
    h_data = [h_b1, h_b2, h_b3]
    ax_h = fig.add_axes([0.354, 0.054, 0.152, 0.090])
    _draw_styled_boxplot(
        ax_h,
        h_data,
        ["基准态 vs\n扰动态A", "基准态 vs\n扰动态B", "扰动态B vs\n扰动态A"],
        theme,
        ylim=(-0.02, 1.02),
        yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        ylabel="秩和检验 (P 值)",
        rot=36,
    )
    ax_h.axhline(0.05, color=theme["pval_red"], linestyle="--", linewidth=0.90, zorder=1)
    ax_h.text(1.025, 0.05, "P = 0.05", transform=ax_h.get_yaxis_transform(), fontsize=6.4, color=theme["pval_red"], va="center", ha="left")

    # ---- Table 2 (区段Ⅱ) ----
    _draw_summary_table(
        fig,
        [0.560, 0.058, 0.425, 0.086],
        "区段Ⅱ",
        [
            ["均值", "0.276", "0.006", "0.082"],
            ["中位数", "0.201", "0.000", "0.010"],
            ["显著性", "23%", "95%", "71%"],
        ],
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    fig = plt.figure(figsize=(10.0, 14.16), facecolor="#FFFFFF")

    _draw_panel_a(fig, theme)
    _draw_panel_b(fig, theme)
    _draw_panel_c(fig, theme)
    _draw_panel_d(fig, theme)
    _draw_bottom_panels(fig, theme)

    # Lowercase bold Nature panel labels
    labels = [
        ("a", 0.012, 0.976),
        ("b", 0.298, 0.954),
        ("c", 0.662, 0.954),
        ("d", 0.012, 0.764),
        ("e", 0.012, 0.322),
        ("f", 0.285, 0.322),
        ("g", 0.012, 0.162),
        ("h", 0.285, 0.162),
    ]
    for txt, lx, ly in labels:
        fig.text(lx, ly, txt, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
