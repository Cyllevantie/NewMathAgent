import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import (
    Arc,
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)
import matplotlib.patheffects as pe
import numpy as np
from scipy.ndimage import gaussian_filter1d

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
    if env_cmap:
        cm_base = plt.get_cmap(env_cmap)
        return cm_base, cm_base, True

    # Coupling matrices: deep blue -> royal blue -> cyan -> bright teal-green
    cmap_fc = LinearSegmentedColormap.from_list(
        "fc_ref",
        [
            (0.00, "#1732E8"),
            (0.28, "#175AE6"),
            (0.55, "#119AD8"),
            (0.80, "#13C2A6"),
            (1.00, "#24DC76"),
        ],
    )
    # 13x13 similarity matrix: blue-indigo -> bright blue -> cyan -> green -> olive -> gold -> yellow
    cmap_id = LinearSegmentedColormap.from_list(
        "id_ref",
        [
            (0.00, "#3D3AE3"),
            (0.18, "#355BE6"),
            (0.36, "#2D8BE0"),
            (0.52, "#32B5BA"),
            (0.66, "#7BC553"),
            (0.80, "#E3B82D"),
            (0.92, "#F6C826"),
            (1.00, "#FCF01E"),
        ],
    )
    return cmap_fc, cmap_id, False


def _get_discrete_colors():
    has_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_theme:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        return pal, True
    # Reference-faithful colors
    return [
        "#3099D1", "#E68A2E", "#4BAE4F", "#C84B4B",
        "#7E5FA6", "#8C6D46", "#B6B83A", "#5BA8A0",
    ], False


def _generate_fc_pair(seed=42, n=128):
    rng = np.random.default_rng(seed)
    # Realistic modular block sizes matching visual diagonal blocks
    blocks = [18, 28, 16, 22, 18, 26]
    assert sum(blocks) == n
    group = np.zeros(n, dtype=int)
    pos = 0
    for g, b in enumerate(blocks):
        group[pos:pos + b] = g
        pos += b

    base = rng.normal(-0.08, 0.10, (n, n))
    base = 0.5 * (base + base.T)

    # Strong within-module and patterned cross-module coupling
    block_mat = np.array([
        [0.42, 0.12, -0.04, 0.08, 0.02, -0.05],
        [0.12, 0.48, 0.08, 0.14, 0.05, 0.02],
        [-0.04, 0.08, 0.40, 0.06, 0.12, 0.04],
        [0.08, 0.14, 0.06, 0.46, 0.18, 0.10],
        [0.02, 0.05, 0.12, 0.18, 0.44, 0.14],
        [-0.05, 0.02, 0.04, 0.10, 0.14, 0.40],
    ])
    for i in range(n):
        for j in range(n):
            base[i, j] += block_mat[group[i], group[j]]

    # Fine-grained node hubness / striping characteristic of dense correlation matrices
    node_gain = rng.normal(0.0, 0.11, n)
    # Emphasize subtle sub-stripes in each block
    fine_mod = rng.normal(0.0, 0.07, n)
    for g in range(len(blocks)):
        idx = np.where(group == g)[0]
        sub_stripe = rng.normal(0.0, 0.09, len(idx))
        base[np.ix_(idx, idx)] += (sub_stripe[:, None] + sub_stripe[None, :]) * 0.65

    base += node_gain[:, None] + node_gain[None, :]
    base += 0.5 * (fine_mod[:, None] * fine_mod[None, :])

    # Add sub-community blocks inside block 1 and block 3
    sub1 = slice(18, 30)
    sub2 = slice(62, 74)
    base[sub1, sub1] += 0.15
    base[sub2, sub2] += 0.14

    n1 = rng.normal(0.0, 0.09, (n, n))
    n1 = 0.5 * (n1 + n1.T)
    n2 = rng.normal(0.0, 0.09, (n, n))
    n2 = 0.5 * (n2 + n2.T)

    fc1 = np.clip(base + n1, -0.5, 0.72)
    fc2 = np.clip(base + n2 + 0.03, -0.5, 0.72)
    np.fill_diagonal(fc1, 0.70)
    np.fill_diagonal(fc2, 0.70)
    return fc1, fc2


def _generate_similarity_matrix(seed=17, m=13):
    rng = np.random.default_rng(seed)
    # Target diagonal values matching reference visual brightness (yellow/orange/green mix)
    # and exact mean=0.67, std=0.06
    diag_raw = np.array([
        0.74, 0.63, 0.71, 0.70, 0.72, 0.60, 0.72,
        0.63, 0.72, 0.59, 0.64, 0.65, 0.66,
    ])
    diag_raw = (diag_raw - diag_raw.mean()) / diag_raw.std() * 0.056 + 0.67

    # Off-diagonal block structure with slight subject-level baseline variation
    # so IOthers boxplot whiskers span ~0.22–0.32 naturally like the reference
    subj_bias = rng.normal(0.0, 0.024, m)
    off = rng.normal(0.255, 0.030, (m, m))
    off = 0.5 * (off + off.T)
    off += subj_bias[:, None] + subj_bias[None, :]
    # Subtle higher-similarity neighborhood around indices 1-4 and 4-8
    off[0:3, 1:4] += 0.028
    off[4:7, 0:4] += 0.022
    off[3:7, 3:7] += 0.020
    off[8:11, 6:10] += 0.015
    off[10:13, 0:3] -= 0.018
    off += rng.normal(0.0, 0.018, (m, m))
    off = np.clip(off, 0.15, 0.40)

    mat = off.copy()
    np.fill_diagonal(mat, diag_raw)

    # Ensure 100% row-wise & col-wise identification accuracy
    iself = np.diag(mat).copy()
    iothers_row = np.array([np.mean(np.delete(mat[i, :], i)) for i in range(m)])
    iothers_col = np.array([np.mean(np.delete(mat[:, j], j)) for j in range(m)])
    iothers = 0.5 * (iothers_row + iothers_col)
    # Shift off-diagonals slightly so mean(iself) - mean(iothers) ≈ 0.40
    target_other_mean = np.mean(iself) - 0.40
    shift = target_other_mean - np.mean(iothers)
    for i in range(m):
        for j in range(m):
            if i != j:
                mat[i, j] = np.clip(mat[i, j] + shift, 0.15, 0.42)
    iothers_row = np.array([np.mean(np.delete(mat[i, :], i)) for i in range(m)])
    iothers_col = np.array([np.mean(np.delete(mat[:, j], j)) for j in range(m)])
    iothers = 0.5 * (iothers_row + iothers_col)
    return mat, iself, iothers


def _draw_silhouette(ax, cx, cy, scale=1.0, color="#141414"):
    """Draw a clean stylized head-and-shoulders profile silhouette."""
    head_r = 0.070 * scale
    head = Circle((cx, cy + 0.088 * scale), head_r, facecolor=color, edgecolor="none", zorder=4)
    ax.add_patch(head)

    # Hair/contour flare slight curves on left/right of head bottom for natural look
    t_vals = np.linspace(0, np.pi, 32)
    shoulder_x = cx + 0.115 * scale * np.cos(t_vals)
    shoulder_y = cy - 0.095 * scale + 0.090 * scale * np.sin(t_vals) ** 0.72
    poly_pts = np.vstack([
        [cx - 0.115 * scale, cy - 0.095 * scale],
        np.column_stack([shoulder_x[::-1], shoulder_y[::-1]]),
        [cx + 0.115 * scale, cy - 0.095 * scale],
    ])
    body = Polygon(poly_pts, closed=True, facecolor=color, edgecolor="none", zorder=3)
    ax.add_patch(body)

    # Subtle collar V notch in white
    collar = Polygon(
        [
            (cx - 0.024 * scale, cy - 0.002 * scale),
            (cx + 0.024 * scale, cy - 0.002 * scale),
            (cx, cy - 0.048 * scale),
        ],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        zorder=5,
    )
    ax.add_patch(collar)


def _draw_network_manifold(fig, bounds, colors, themed=False):
    """Draw translucent 3D-like layered network manifold with concentric arc motif."""
    ax = fig.add_axes(bounds)
    ax.set_xlim(-1.1, 1.35)
    ax.set_ylim(-1.1, 1.25)
    ax.set_aspect("equal")
    ax.axis("off")

    # Concentric fingerprint-like ridge arcs offset to upper-right (grey, subtle)
    arc_color = "#B8B8B8" if not themed else colors[0]
    for idx in range(11):
        r = 0.22 + idx * 0.072
        theta_s = -25 + (idx % 3) * 14
        theta_e = 140 - (idx % 4) * 12
        if idx % 2 == 0:
            arc1 = Arc(
                (0.32, 0.28), r * 1.65, r * 2.05, angle=-22,
                theta1=theta_s, theta2=theta_e,
                color=arc_color, linewidth=1.15, alpha=0.45, zorder=1,
            )
            ax.add_patch(arc1)
        else:
            arc1 = Arc(
                (0.30, 0.26), r * 1.60, r * 1.98, angle=-22,
                theta1=-15, theta2=95,
                color=arc_color, linewidth=1.0, alpha=0.38, zorder=1,
            )
            arc2 = Arc(
                (0.30, 0.26), r * 1.60, r * 1.98, angle=-22,
                theta1=108, theta2=155,
                color=arc_color, linewidth=1.0, alpha=0.35, zorder=1,
            )
            ax.add_patch(arc1)
            ax.add_patch(arc2)

    # Outer translucent manifold lobes (left & right symmetric clusters)
    shell_fill = "#A6A8AB" if not themed else "#B8C4CC"
    shell_edge = "#7E8286" if not themed else colors[1]
    left_lobe = Ellipse(
        (-0.27, -0.04), 0.72, 1.38, angle=4,
        facecolor=shell_fill, edgecolor=shell_edge, linewidth=0.9, alpha=0.58, zorder=2,
    )
    right_lobe = Ellipse(
        (0.25, -0.04), 0.72, 1.38, angle=-4,
        facecolor=shell_fill, edgecolor=shell_edge, linewidth=0.9, alpha=0.58, zorder=2,
    )
    ax.add_patch(left_lobe)
    ax.add_patch(right_lobe)

    # Subtle internal layered contour curves for 3D depth
    for dx, w, h, alpha_v in [(-0.29, 0.56, 1.15, 0.35), (0.27, 0.56, 1.15, 0.35)]:
        ax.add_patch(Ellipse(
            (dx, 0.02), w, h, facecolor="#C8CACC", edgecolor="#8F9396",
            linewidth=0.6, alpha=alpha_v, zorder=3,
        ))
    # Inner vertical sulcus-like fold shadows
    for xs in [-0.46, -0.34, -0.18, 0.16, 0.32, 0.44]:
        ys = np.linspace(-0.56, 0.52, 40)
        wave = 0.06 * np.sin(ys * 7.5 + xs * 6.0)
        ax.plot(xs + wave, ys, color="#6B6E72", linewidth=1.1, alpha=0.45, zorder=3)
    for y0 in [-0.36, -0.12, 0.12, 0.34]:
        xs = np.linspace(-0.54, -0.06, 25)
        ax.plot(xs, y0 + 0.045 * np.sin(xs * 11.0), color="#75797D", linewidth=0.85, alpha=0.38, zorder=3)
        xs2 = np.linspace(0.06, 0.52, 25)
        ax.plot(xs2, y0 + 0.045 * np.sin(xs2 * 11.0), color="#75797D", linewidth=0.85, alpha=0.38, zorder=3)

    # Embedded graph nodes and edges (colored spheres for visual fidelity)
    rng = np.random.default_rng(101)
    nodes = [
        (-0.48, 0.22, 0.055, colors[1]),
        (-0.34, 0.46, 0.045, colors[1]),
        (-0.14, 0.52, 0.050, colors[1]),
        (-0.42, 0.06, 0.072, colors[1]),
        (-0.22, -0.18, 0.048, colors[0]),
        (-0.40, -0.44, 0.052, colors[0]),
        (-0.14, -0.56, 0.058, colors[0]),
        (0.14, 0.48, 0.050, colors[2]),
        (0.38, 0.32, 0.046, colors[1]),
        (0.24, 0.12, 0.054, colors[2]),
        (0.42, -0.08, 0.048, colors[3]),
        (0.18, -0.28, 0.052, colors[0]),
        (0.34, -0.48, 0.048, colors[0]),
        (-0.02, 0.18, 0.042, colors[2]),
        (0.01, -0.12, 0.042, colors[3]),
    ]
    edges = [
        (0, 3), (1, 2), (2, 7), (3, 4), (4, 5), (4, 6), (3, 13),
        (13, 9), (9, 8), (9, 10), (14, 4), (14, 11), (11, 12),
        (7, 8), (6, 11), (0, 1), (10, 12),
    ]
    for i, j in edges:
        x1, y1 = nodes[i][0], nodes[i][1]
        x2, y2 = nodes[j][0], nodes[j][1]
        ec = "#2C3E50" if (i + j) % 2 == 0 else colors[2]
        ax.plot([x1, x2], [y1, y2], color=ec, linewidth=0.95, alpha=0.65, zorder=4)

    for nx, ny, nr, nc in nodes:
        ax.add_patch(Circle((nx, ny), nr, facecolor=nc, edgecolor="#333333", linewidth=0.5, zorder=5))
        ax.add_patch(Circle((nx - nr * 0.28, ny + nr * 0.28), nr * 0.28, facecolor="#FFFFFF", alpha=0.65, zorder=6))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_fc, cmap_id, is_cmap_themed = _build_colormaps()
    pal, is_pal_themed = _get_discrete_colors()

    # Exact aspect ratio 1312 / 1099 = 1.1938
    fig = plt.figure(figsize=(10.5, 8.795), facecolor="#FFFFFF")

    # ── Data synthesis ──
    fc1, fc2 = _generate_fc_pair(seed=42, n=128)
    sim_mat, iself_vals, iothers_vals = _generate_similarity_matrix(seed=17, m=13)

    # ── Panel a: two dense coupling matrices ──
    # Square check: width=0.204, height = 0.204 * 1.1938 = 0.2435
    ax_fc1 = fig.add_axes([0.056, 0.312, 0.204, 0.244])
    ax_fc2 = fig.add_axes([0.286, 0.312, 0.204, 0.244])

    im1 = ax_fc1.imshow(fc1, cmap=cmap_fc, vmin=-0.5, vmax=0.7, aspect="equal", interpolation="nearest")
    im2 = ax_fc2.imshow(fc2, cmap=cmap_fc, vmin=-0.5, vmax=0.7, aspect="equal", interpolation="nearest")

    for ax_fc, ttl in [(ax_fc1, "耦合矩阵 (测试)"), (ax_fc2, "耦合矩阵 (重测)")]:
        ax_fc.set_title(ttl, fontsize=13.0, pad=7, color="#111111")
        ax_fc.set_xticks([])
        ax_fc.set_yticks([])
        ax_fc.set_ylabel("节点", fontsize=11.0, labelpad=3, color="#111111")
        ax_fc.set_xlabel("节点", fontsize=11.0, labelpad=3, color="#111111")
        for sp in ax_fc.spines.values():
            sp.set_visible(False)

    # Panel label a
    fig.text(0.030, 0.608, "a", fontsize=18, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Subtle grey trapezoidal projection polygons from colorbars down to time-series halves
    poly_left = Polygon(
        [(0.056, 0.264), (0.260, 0.264), (0.273, 0.214), (0.105, 0.214)],
        closed=True, transform=fig.transFigure, facecolor="#EBEBEB", edgecolor="none",
        alpha=0.90, zorder=0,
    )
    poly_right = Polygon(
        [(0.286, 0.264), (0.490, 0.264), (0.441, 0.214), (0.273, 0.214)],
        closed=True, transform=fig.transFigure, facecolor="#EBEBEB", edgecolor="none",
        alpha=0.90, zorder=0,
    )
    fig.patches.extend([poly_left, poly_right])

    # Colorbars under each coupling matrix (drawn on top of trapezoids with crisp text)
    ax_cb1 = fig.add_axes([0.056, 0.264, 0.204, 0.019], zorder=5)
    ax_cb2 = fig.add_axes([0.286, 0.264, 0.204, 0.019], zorder=5)
    for ax_cb, im_obj in [(ax_cb1, im1), (ax_cb2, im2)]:
        cb = fig.colorbar(im_obj, cax=ax_cb, orientation="horizontal")
        cb.outline.set_visible(False)
        cb.set_ticks([])
        cb.ax.text(0.0, -0.45, "−0.5", transform=cb.ax.transAxes,
                   ha="left", va="top", fontsize=10.2, color="#111111", clip_on=False)
        cb.ax.text(1.0, -0.45, "0.7", transform=cb.ax.transAxes,
                   ha="right", va="top", fontsize=10.2, color="#111111", clip_on=False)
        cb.ax.text(0.5, -0.95, "相关系数 ($r$)", transform=cb.ax.transAxes,
                   ha="center", va="top", fontsize=10.8, color="#111111", clip_on=False)

    # ── Panel a bottom: multi-channel time series ──
    ax_sig = fig.add_axes([0.105, 0.116, 0.336, 0.098], zorder=4)
    rng_ts = np.random.default_rng(77)
    t = np.linspace(0, 100, 340)
    n_traces = 56
    for k in range(n_traces):
        raw = rng_ts.normal(0, 1.0, len(t))
        smooth = gaussian_filter1d(raw, sigma=0.95)
        smooth = smooth / (np.std(smooth) + 1e-9) * rng_ts.uniform(0.28, 0.50)
        if is_pal_themed:
            col = pal[k % len(pal)]
        else:
            if k % 5 == 0:
                col = "#C84B4B"
            elif k % 5 == 1:
                col = "#2E8BC0"
            elif k % 5 == 2:
                col = "#3E9F4A"
            elif k % 5 == 3:
                col = "#D49B2A"
            else:
                col = "#84589E"
        ax_sig.plot(t, smooth, color=col, linewidth=0.58, alpha=0.86)

    ax_sig.axvline(50, color="#111111", linestyle="--", linewidth=1.35, zorder=5)
    ax_sig.set_xlim(0, 100)
    ax_sig.set_ylim(-1.42, 1.42)
    ax_sig.set_xticks([0, 50, 100])
    ax_sig.set_xticklabels(["0", "50", "100"], fontsize=11, color="#111111")
    ax_sig.set_yticks([])
    ax_sig.set_ylabel("时序信号", fontsize=11.5, labelpad=6, color="#111111")
    ax_sig.set_xlabel("时间 (采样进度 %)", fontsize=12, labelpad=6, color="#111111")
    ax_sig.tick_params(axis="x", length=0, pad=5)
    for sp in ax_sig.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    # ── Middle schematic: manifold + fingerprint-like ridge arcs + arrows ──
    _draw_network_manifold(fig, [0.508, 0.294, 0.132, 0.165], pal, themed=(is_pal_themed or is_cmap_themed))

    arr_left = FancyArrowPatch(
        (0.494, 0.376), (0.520, 0.376),
        transform=fig.transFigure, arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#111111", linewidth=1.35, mutation_scale=1.0, zorder=10,
    )
    arr_right = FancyArrowPatch(
        (0.610, 0.376), (0.644, 0.376),
        transform=fig.transFigure, arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color="#111111", linewidth=1.35, mutation_scale=1.0, zorder=10,
    )
    fig.patches.extend([arr_left, arr_right])

    # ── Panel b label ──
    fig.text(0.422, 0.935, "b", fontsize=18, fontweight="bold", color="#000000", ha="left", va="bottom")

    # ── Panel b top-left: stylized silhouette comparison legend ──
    ax_ico = fig.add_axes([0.398, 0.614, 0.168, 0.312])
    ax_ico.set_xlim(0.0, 1.0)
    ax_ico.set_ylim(0.0, 1.0)
    ax_ico.axis("off")

    c_dark = "#111111" if not is_pal_themed else pal[0]
    c_light = "#B0B0B0" if not is_pal_themed else pal[1]

    icon_rows = [
        (0.840, r"自相似$_{(s)}$", c_dark, c_dark),
        (0.498, r"互相似$_{(s)}$ 测试", c_dark, c_light),
        (0.156, r"互相似$_{(s)}$ 重测", c_light, c_dark),
    ]
    for ry, label_txt, col_l, col_r in icon_rows:
        ax_ico.text(0.50, ry + 0.100, label_txt, ha="center", va="bottom",
                    fontsize=9.6, style="italic", color="#111111")
        _draw_silhouette(ax_ico, 0.36, ry - 0.002, scale=0.56, color=col_l)
        _draw_silhouette(ax_ico, 0.64, ry - 0.016, scale=0.56, color=col_r)
        ax_ico.text(0.36, ry - 0.064, "测试", ha="center", va="top", fontsize=8.8, color="#222222")
        ax_ico.text(0.64, ry - 0.078, "重测", ha="center", va="top", fontsize=8.8, color="#222222")

    # ── Panel b top-right: 13x13 similarity matrix ──
    # Square check: width=0.260, height = 0.260 * 1.1938 = 0.310
    ax_id = fig.add_axes([0.678, 0.452, 0.260, 0.310])
    im_id = ax_id.imshow(
        sim_mat, cmap=cmap_id, vmin=0.17, vmax=0.76, aspect="equal", interpolation="nearest"
    )
    ax_id.set_xticks([])
    ax_id.set_yticks([])
    ax_id.set_xlabel("测试", fontsize=12.5, labelpad=8, color="#111111")
    ax_id.set_ylabel("重测", fontsize=12.5, labelpad=8, color="#111111")
    for sp in ax_id.spines.values():
        sp.set_visible(False)

    # Title summary stats block centered above matrix
    summary_text = (
        "基准组 A\n"
        "自相似 = 0.67 ± 0.06\n"
        "区分度 = 0.40****\n"
        "识别率 = 100%****"
    )
    ax_id.text(
        0.50, 1.04, summary_text, transform=ax_id.transAxes,
        ha="center", va="bottom", fontsize=12.0, linespacing=1.42, color="#111111",
    )

    # Markers along row 0 and col 0 inside the matrix
    m_size = sim_mat.shape[0]
    row_line_col = "#151515"
    ax_id.plot(np.arange(1, m_size), np.zeros(m_size - 1), color=row_line_col, linewidth=0.9, zorder=3)
    ax_id.scatter(
        np.arange(1, m_size), np.zeros(m_size - 1),
        s=18, facecolors="none", edgecolors="#111111", linewidths=1.15, zorder=4,
    )
    ax_id.scatter(
        np.zeros(m_size - 1), np.arange(1, m_size),
        s=18, facecolors="none", edgecolors="#111111", linewidths=1.15, zorder=4,
    )
    # Highlighted cell (0,0) red ring
    red_ring_col = "#E83024" if not is_pal_themed else pal[2]
    ax_id.scatter([0], [0], s=26, facecolors="none", edgecolors=red_ring_col, linewidths=1.6, zorder=5)

    # Clean non-overlapping callout annotations to the left of matrix
    # (Separate text + arrow so bbox overlap check measures actual text glyphs only)
    ax_id.text(-1.55, -2.55, r"互相似$_{(s)}$", ha="right", va="center",
               fontsize=9.6, color="#111111", clip_on=False)
    ax_id.annotate(
        "", xy=(0.72, -0.08), xytext=(-1.42, -2.40),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color="#111111", lw=1.0),
        annotation_clip=False,
    )
    ax_id.text(-2.25, -1.28, "重测", ha="right", va="center",
               fontsize=9.2, color="#111111", clip_on=False)

    ax_id.text(-1.55, 0.0, r"自相似$_{(s)}$", ha="right", va="center",
               fontsize=9.6, color="#111111", clip_on=False)
    ax_id.annotate(
        "", xy=(-0.32, 0.0), xytext=(-1.42, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color="#111111", lw=1.0),
        annotation_clip=False,
    )

    ax_id.text(-1.55, 1.38, r"互相似$_{(s)}$", ha="right", va="center",
               fontsize=9.6, color="#111111", clip_on=False)
    ax_id.annotate(
        "", xy=(-0.32, 1.0), xytext=(-1.42, 1.32),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color="#111111", lw=1.0),
        annotation_clip=False,
    )
    ax_id.text(-2.25, 2.68, "测试", ha="right", va="center",
               fontsize=9.2, color="#111111", clip_on=False)

    # Vertical colorbar right of 13x13 matrix
    ax_id_cb = fig.add_axes([0.946, 0.452, 0.015, 0.310])
    cb_id = fig.colorbar(im_id, cax=ax_id_cb, orientation="vertical")
    cb_id.outline.set_linewidth(0.6)
    cb_id.outline.set_edgecolor("#444444")
    cb_id.set_ticks([0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    cb_id.set_ticklabels([])
    cb_id.ax.tick_params(direction="in", length=2.8, width=0.6, color="#333333", right=True, left=False)

    # ── Panel b bottom-right: paired boxplot ──
    ax_box = fig.add_axes([0.698, 0.112, 0.232, 0.258])

    x0, x1 = 0.0, 1.0
    line_col = "#C8C8C8" if not is_pal_themed else pal[0]
    dot_col = "#BDBDBD" if not is_pal_themed else pal[1]
    box_edge = "#111111"

    # Paired connecting lines and scatter points
    for i in range(len(iself_vals)):
        ax_box.plot([x0, x1], [iself_vals[i], iothers_vals[i]], color=line_col, linewidth=1.1, zorder=2)
    ax_box.scatter(np.full_like(iself_vals, x0), iself_vals, s=16, color=dot_col, edgecolor="none", zorder=4)
    ax_box.scatter(np.full_like(iothers_vals, x1), iothers_vals, s=16, color=dot_col, edgecolor="none", zorder=4)

    # Unfilled black boxplots overlaid
    bp = ax_box.boxplot(
        [iself_vals, iothers_vals],
        positions=[x0, x1],
        widths=0.36,
        patch_artist=True,
        showfliers=False,
        zorder=3,
        medianprops=dict(color=box_edge, linewidth=1.7),
        boxprops=dict(facecolor="none", edgecolor=box_edge, linewidth=0.95),
        whiskerprops=dict(color=box_edge, linewidth=0.85),
        capprops=dict(color=box_edge, linewidth=0.85),
    )
    for patch in bp["boxes"]:
        patch.set_facecolor("none")

    ax_box.text(0.5, 0.81, "****", ha="center", va="center", fontsize=14, fontweight="bold", color="#000000")

    ax_box.set_xlim(-0.55, 1.55)
    ax_box.set_ylim(0.16, 1.02)
    ax_box.set_xticks([x0, x1])
    ax_box.set_xticklabels(["自相似", "互相似"], fontsize=12, color="#111111")
    ax_box.set_yticks([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax_box.set_yticklabels(["0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "1.0"],
                           fontsize=10.5, color="#111111")
    ax_box.set_ylabel("识别相关度 ($r$)", fontsize=12, labelpad=6, color="#111111")
    ax_box.tick_params(axis="x", length=0, pad=8)
    ax_box.tick_params(axis="y", direction="in", length=3.0, width=0.75, color="#222222")
    ax_box.spines["top"].set_visible(False)
    ax_box.spines["right"].set_visible(False)
    ax_box.spines["left"].set_linewidth(0.85)
    ax_box.spines["bottom"].set_linewidth(0.85)
    ax_box.spines["left"].set_color("#222222")
    ax_box.spines["bottom"].set_color("#222222")

    # Invisible border anchor to preserve exact canvas proportions under bbox_inches="tight"
    fig.text(0.005, 0.005, " ", fontsize=1)
    fig.text(0.995, 0.995, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
