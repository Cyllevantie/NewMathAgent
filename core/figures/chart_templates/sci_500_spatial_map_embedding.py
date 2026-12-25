import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color palette & colormap configuration (with automatic recolor hooks)
# ---------------------------------------------------------------------------
DEFAULT_CLUSTER_COLORS = [
    "#4A494C",  # 0  - dark charcoal gray
    "#AD8B80",  # 1  - dusty rose-taupe
    "#0A6295",  # 2  - deep cerulean blue
    "#B6935A",  # 3  - warm ochre-tan
    "#03A59C",  # 4  - bright teal / cyan
    "#FAD03B",  # 5  - golden yellow
    "#8E1519",  # 6  - dark maroon / burgundy
    "#7E7C7B",  # 7  - medium slate gray
    "#4F8CB5",  # 8  - steel sky blue
    "#4D7EA0",  # 9  - muted slate blue
    "#CE2836",  # 10 - bright crimson red
    "#8EC2D4",  # 11 - pale icy blue
    "#513384",  # 12 - deep violet purple
    "#2E5583",  # 13 - dark navy blue
    "#F38D28",  # 14 - vibrant orange
    "#18181A",  # 15 - near-black
]

# Edge colors for the small white number boxes (subtle contrast tuning)
DEFAULT_BOX_EDGES = [
    "#4A494C", "#AD8B80", "#0A6295", "#B6935A",
    "#03A59C", "#E0B320", "#8E1519", "#7E7C7B",
    "#4F8CB5", "#4D7EA0", "#CE2836", "#5D9DB4",
    "#513384", "#2E5583", "#E07B1A", "#18181A",
]

# Reference-matched magma-like continuous colormap with deep indigo-blue low end
DEFAULT_EXPR_CMAP = LinearSegmentedColormap.from_list(
    "ref_indigo_magma",
    [
        (0.00, "#100B24"),
        (0.08, "#29276C"),
        (0.22, "#353585"),
        (0.36, "#4C358C"),
        (0.50, "#9A347B"),
        (0.65, "#D95163"),
        (0.80, "#F58A4A"),
        (0.92, "#FDC269"),
        (1.00, "#FCF3A6"),
    ],
)


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_palette:
        pal = get_palette("auto")
        cluster_colors = [pal[i % len(pal)] for i in range(16)]
        box_edges = cluster_colors
    else:
        cluster_colors = list(DEFAULT_CLUSTER_COLORS)
        box_edges = list(DEFAULT_BOX_EDGES)

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        expr_cmap = plt.get_cmap(cmap_name)
    else:
        expr_cmap = DEFAULT_EXPR_CMAP
    return cluster_colors, box_edges, expr_cmap


# ---------------------------------------------------------------------------
# Synthetic 16-cluster UMAP manifold mirroring the exact reference silhouette
# ---------------------------------------------------------------------------
def _sample_blob(rng, n, cx, cy, sx, sy, angle_deg=0.0, clip_box=None):
    pts = rng.normal(0.0, 1.0, size=(n, 2))
    pts[:, 0] *= sx
    pts[:, 1] *= sy
    if angle_deg != 0.0:
        th = np.deg2rad(angle_deg)
        c, s = np.cos(th), np.sin(th)
        R = np.array([[c, -s], [s, c]])
        pts = pts @ R.T
    pts[:, 0] += cx
    pts[:, 1] += cy
    if clip_box is not None:
        x0, x1, y0, y1 = clip_box
        pts[:, 0] = np.clip(pts[:, 0], x0, x1)
        pts[:, 1] = np.clip(pts[:, 1], y0, y1)
    return pts


def _sample_uniform_ellipse(rng, n, cx, cy, rx, ry, angle_deg=0.0, edge_fuzz=0.14):
    u = np.sqrt(rng.uniform(0.0, 1.0, size=n))
    t = rng.uniform(0.0, 2.0 * np.pi, size=n)
    r = u + rng.normal(0.0, edge_fuzz, size=n)
    x = rx * r * np.cos(t)
    y = ry * r * np.sin(t)
    if angle_deg != 0.0:
        th = np.deg2rad(angle_deg)
        c, s = np.cos(th), np.sin(th)
        xr = c * x - s * y
        yr = s * x + c * y
        x, y = xr, yr
    return np.column_stack([x + cx, y + cy])


def generate_umap_data(seed=42):
    rng = np.random.default_rng(seed)
    xs, ys, labels = [], [], []

    def add(pts, lab):
        xs.append(pts[:, 0])
        ys.append(pts[:, 1])
        labels.append(np.full(len(pts), lab, dtype=int))

    # Cluster 1: upper-left dusty rose-taupe wing (full rounded upper-left shoulder)
    add(_sample_uniform_ellipse(rng, 2900, -4.15, 2.35, 2.25, 1.60, -18, 0.11), 1)
    add(_sample_uniform_ellipse(rng, 1400, -2.55, 3.35, 1.55, 0.95, -6, 0.10), 1)
    add(_sample_uniform_ellipse(rng, 1100, -5.25, 1.85, 1.05, 1.25, 14, 0.10), 1)
    add(_sample_uniform_ellipse(rng, 600, -5.35, 3.25, 0.85, 0.72, -12, 0.09), 1)

    # Cluster 7: left vertical flank below 1
    add(_sample_uniform_ellipse(rng, 1250, -4.85, -0.35, 0.82, 1.38, 12, 0.09), 7)
    add(_sample_blob(rng, 420, -4.4, -1.0, 0.52, 0.68, 15), 7)

    # Cluster 3: lower-left warm tan/ochre lobe
    add(_sample_uniform_ellipse(rng, 3000, -2.85, -1.85, 2.02, 1.58, 22, 0.10), 3)
    add(_sample_uniform_ellipse(rng, 1200, -1.85, -2.95, 1.08, 0.98, -15, 0.09), 3)
    add(_sample_blob(rng, 700, -3.7, -0.8, 0.68, 0.68, 0), 3)

    # Cluster 0: huge dark charcoal upper-center dome
    add(_sample_uniform_ellipse(rng, 4600, -0.1, 1.85, 2.40, 1.88, 8, 0.10), 0)
    add(_sample_uniform_ellipse(rng, 2100, -1.35, 1.25, 1.60, 1.45, -15, 0.10), 0)
    add(_sample_uniform_ellipse(rng, 1400, 0.85, 2.55, 1.45, 1.15, 15, 0.09), 0)

    # Cluster 4: bright teal core nestled between 0, 2, 11, 8
    add(_sample_uniform_ellipse(rng, 2800, 0.95, -0.15, 1.70, 1.08, 12, 0.10), 4)
    add(_sample_uniform_ellipse(rng, 1250, 0.15, -0.75, 1.22, 0.88, -10, 0.10), 4)
    add(_sample_blob(rng, 650, 2.1, -0.5, 0.72, 0.58, 15), 4)

    # Cluster 2: broad cerulean blue upper-right lobe
    add(_sample_uniform_ellipse(rng, 4800, 3.05, 1.25, 2.30, 1.78, -22, 0.10), 2)
    add(_sample_uniform_ellipse(rng, 2200, 4.35, 0.55, 1.38, 1.28, -35, 0.10), 2)
    add(_sample_uniform_ellipse(rng, 1400, 2.25, 2.45, 1.38, 0.98, -18, 0.09), 2)

    # Cluster 9: slim steel-blue boundary strip on right flank of 2
    add(_sample_uniform_ellipse(rng, 900, 4.95, -0.35, 0.68, 0.98, -18, 0.10), 9)
    add(_sample_blob(rng, 420, 4.75, 0.35, 0.45, 0.60, -12), 9)

    # Cluster 5: golden yellow beak/wingtip protruding right
    add(_sample_uniform_ellipse(rng, 2100, 6.25, -1.35, 1.38, 0.90, -28, 0.10), 5)
    add(_sample_uniform_ellipse(rng, 850, 5.45, -1.55, 0.88, 0.74, 15, 0.09), 5)
    add(_sample_blob(rng, 400, 7.05, -0.95, 0.48, 0.38, 10), 5)

    # Cluster 14: small detached orange island upper-right of 5
    add(_sample_uniform_ellipse(rng, 420, 9.05, 0.22, 0.54, 0.31, 32, 0.11), 14)
    add(_sample_blob(rng, 140, 9.38, 0.46, 0.24, 0.16, 25), 14)

    # Cluster 11: pale icy blue zone below 4 and left of 8
    add(_sample_uniform_ellipse(rng, 1400, 0.15, -1.85, 1.18, 0.65, -6, 0.10), 11)
    add(_sample_blob(rng, 550, -0.45, -2.15, 0.68, 0.45, 10), 11)

    # Cluster 8: medium steel blue bottom-center bridge
    add(_sample_uniform_ellipse(rng, 1750, 1.65, -2.75, 1.28, 0.80, 6, 0.10), 8)
    add(_sample_blob(rng, 700, 0.85, -3.15, 0.75, 0.48, -10), 8)

    # Cluster 13: dark navy lobe lower-right of 8, below 2
    add(_sample_uniform_ellipse(rng, 1350, 3.35, -2.05, 1.08, 0.78, 28, 0.10), 13)
    add(_sample_uniform_ellipse(rng, 600, 3.95, -1.25, 0.78, 0.60, -15, 0.10), 13)
    add(_sample_blob(rng, 420, 2.75, -1.75, 0.60, 0.44, 10), 13)

    # Cluster 15: tiny dense black knot at inner lower-left edge
    add(_sample_uniform_ellipse(rng, 620, -1.55, -1.65, 0.46, 0.60, -15, 0.11), 15)
    add(_sample_blob(rng, 220, -1.25, -1.05, 0.28, 0.34, 8), 15)

    # Lower curving tail / neck (clusters 12 -> 10 -> 6)
    add(_sample_uniform_ellipse(rng, 850, 1.35, -4.75, 0.54, 0.80, -22, 0.10), 12)
    add(_sample_blob(rng, 300, 1.65, -4.15, 0.40, 0.38, -15), 12)

    add(_sample_uniform_ellipse(rng, 880, 2.22, -5.28, 0.50, 0.74, 24, 0.10), 10)
    add(_sample_uniform_ellipse(rng, 680, 1.45, -6.45, 0.48, 0.80, -22, 0.10), 10)
    add(_sample_blob(rng, 320, 1.95, -4.65, 0.42, 0.34, 12), 10)

    add(_sample_uniform_ellipse(rng, 1250, 0.58, -7.85, 0.70, 0.86, -18, 0.10), 6)
    add(_sample_uniform_ellipse(rng, 680, 0.18, -8.65, 0.56, 0.50, 12, 0.10), 6)
    add(_sample_blob(rng, 360, 0.98, -7.05, 0.44, 0.44, -25), 6)

    # Light organic scatter bridge between 0/1/3/2 edges for smooth realistic silhouette
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    lab = np.concatenate(labels)

    # Subtle nonlinear organic warp so boundaries feel like true UMAP manifold
    wx = 0.22 * np.sin(0.45 * y + 0.3) - 0.14 * np.cos(0.35 * x)
    wy = 0.18 * np.cos(0.42 * x - 0.2) + 0.10 * np.sin(0.38 * y)
    # Apply gentle warp mostly inside the main body so tail/island stay sharp
    body_mask = (y > -4.2) & (x < 7.8)
    x = np.where(body_mask, x + wx, x)
    y = np.where(body_mask, y + wy, y)

    # Keep small crisp pocket in the tail between 12 and 10 (as seen in reference)
    hole_dist = ((x - 1.60) / 0.36) ** 2 + ((y + 5.75) / 0.42) ** 2
    keep = hole_dist > 0.72
    x, y, lab = x[keep], y[keep], lab[keep]

    # Small random permutation for natural intermixing in the top cluster UMAP
    perm = rng.permutation(len(x))
    return x[perm], y[perm], lab[perm]


def generate_signal_values(x, y, lab, seed=123):
    rng = np.random.default_rng(seed)
    n = len(x)

    # Signal 1 (mirrors CD3D mRNA): rich mottled indigo/magenta/orange across body & tail,
    # distinctly cooler indigo-blue in wingtip (5) and detached island (14),
    # bright orange hotspot near lower-right edge (x=4.4, y=-1.85)
    s1 = rng.choice(
        [0.18, 0.95, 1.65, 2.25],
        size=n,
        p=[0.22, 0.24, 0.28, 0.26],
    ) + rng.normal(0.0, 0.28, size=n)
    # Slightly richer purple-magenta on outer upper-left edge
    ul_mask = (x < -2.2) & (y > 1.2)
    s1[ul_mask] -= rng.uniform(0.0, 0.55, size=ul_mask.sum())
    # Distinctly low in cluster 5 (yellow lobe) and island 14
    low_s1 = np.isin(lab, [5, 14])
    s1[low_s1] = rng.uniform(0.05, 0.52, size=low_s1.sum())
    # Small warm flare at lower border of 2/5 (x=4.35, y=-1.85)
    hot_s1 = np.exp(-(((x - 4.35) / 1.15) ** 2 + ((y + 1.85) / 0.72) ** 2))
    s1 += 1.05 * hot_s1 * (lab != 14) * (rng.random(n) < 0.85)
    # Keep bottom tail mottled (deep indigo/purple mixed with orange, NOT solid yellow)
    tail_m = np.isin(lab, [6, 10, 12])
    s1[tail_m] = rng.choice(
        [0.18, 0.75, 1.55, 2.15],
        size=tail_m.sum(),
        p=[0.30, 0.22, 0.24, 0.24],
    ) + rng.normal(0.0, 0.22, size=tail_m.sum())
    s1 = np.clip(s1, 0.0, 3.0)

    # Signal 2 (mirrors CD8A mRNA): deep saturated royal-indigo base everywhere,
    # crisp mottled magenta/orange/yellow speckles in clusters 2, 4, 8, 11, 13
    # and a crisp narrow streak along the top-left rim of cluster 1
    s2 = rng.uniform(0.05, 0.28, size=n)
    m_c2 = (lab == 2) & (rng.random(n) < 0.34)
    s2[m_c2] = rng.uniform(1.05, 2.65, size=m_c2.sum())
    m_c4 = (lab == 4) & (rng.random(n) < 0.26)
    s2[m_c4] = rng.uniform(0.95, 2.35, size=m_c4.sum())
    m_c8 = np.isin(lab, [8, 11, 13]) & (rng.random(n) < 0.48)
    s2[m_c8] = rng.uniform(1.15, 2.85, size=m_c8.sum())
    # Organic speckled lower-center orange-yellow patch (no hard glowing circle)
    p_hot_a = 0.72 * np.exp(-(((x - 1.85) / 1.30) ** 2 + ((y + 2.25) / 0.90) ** 2))
    m_hot_a = rng.random(n) < p_hot_a
    s2[m_hot_a] = np.maximum(s2[m_hot_a], rng.uniform(1.35, 2.88, size=m_hot_a.sum()))
    # Crisp thin upper-left rim streak on cluster 1
    p_hot_b = 0.65 * np.exp(-(((x + 2.95) / 1.55) ** 2 + ((y - 3.45) / 0.45) ** 2))
    m_hot_b = rng.random(n) < p_hot_b
    s2[m_hot_b] = np.maximum(s2[m_hot_b], rng.uniform(1.15, 2.45, size=m_hot_b.sum()))
    # Very sparse speckles in 0, 1, 6, 9, 10
    sp_s2 = np.isin(lab, [0, 1, 6, 9, 10]) & (rng.random(n) < 0.045)
    s2[sp_s2] = rng.uniform(0.95, 2.35, size=sp_s2.sum())
    s2 = np.clip(s2, 0.0, 3.0)

    # Signal 3 (mirrors GZMK mRNA): deep royal-indigo base everywhere,
    # organic feathered golden-yellow crescent along outer upper-right edge of 2 & 9
    # (NO razor diagonal line!), plus smaller mottled orange patch at (2.1, -2.1)
    s3 = rng.uniform(0.05, 0.28, size=n)
    # Smooth diagonal-radial probability profile so yellow feathers gently into cluster 2
    diag_score = 1.0 / (1.0 + np.exp(-1.55 * (x + 0.85 * y - 4.55)))
    env_a = np.exp(-(((x - 4.85) / 1.65) ** 2 + ((y - 0.95) / 1.55) ** 2))
    p_arc = 0.92 * diag_score * env_a * np.isin(lab, [2, 9, 4, 5])
    m_arc = rng.random(n) < p_arc
    s3[m_arc] = np.maximum(s3[m_arc], rng.uniform(1.65, 2.98, size=m_arc.sum()))
    # Secondary soft feather of orange-magenta speckles drifting inward into cluster 2
    p_in = 0.45 * np.exp(-(((x - 3.65) / 1.75) ** 2 + ((y - 1.15) / 1.55) ** 2)) * (lab == 2)
    m_in = rng.random(n) < p_in
    s3[m_in] = np.maximum(s3[m_in], rng.uniform(0.95, 2.45, size=m_in.sum()))
    # Lower-center mottled orange hotspot at edge of 8/13
    p_hot_b = 0.72 * np.exp(-(((x - 2.10) / 1.05) ** 2 + ((y + 2.10) / 0.72) ** 2))
    m_hot_b = rng.random(n) < p_hot_b
    s3[m_hot_b] = np.maximum(s3[m_hot_b], rng.uniform(1.25, 2.68, size=m_hot_b.sum()))
    # Sparse magenta-orange speckles in 2, 4, 6, 8, 13
    sp_s3 = np.isin(lab, [2, 4, 6, 8, 13]) & (rng.random(n) < 0.04)
    s3[sp_s3] = rng.uniform(0.95, 2.45, size=sp_s3.sum())
    s3 = np.clip(s3, 0.0, 3.0)

    return [s1, s2, s3]


# ---------------------------------------------------------------------------
# Cluster box label anchor positions (carefully tuned to avoid all overlap)
# ---------------------------------------------------------------------------
LABEL_POSITIONS = {
    0: (-0.05, 1.95),
    1: (-4.70, 2.00),
    2: (2.85, 0.95),
    3: (-3.45, -2.05),
    4: (1.05, 0.05),
    5: (6.35, -1.65),
    6: (0.45, -8.05),
    7: (-5.05, -0.55),
    8: (1.75, -2.95),
    9: (4.85, -0.45),
    10: (2.35, -5.65),
    11: (-0.15, -1.75),
    12: (0.45, -5.45),
    13: (3.35, -1.85),
    14: (8.55, 0.92),
    15: (-1.85, -2.65),
}

# Domain-desensitized Chinese legend labels preserving Nature typography
LEGEND_ITEMS = [
    r"0 - $S_A^+\,C_4^+$ 稳态簇",
    r"1 - 初始基态簇",
    r"2 - $M_K^+\,R_7^-\,C_8^+$ 响应簇",
    r"3 - $C_4^+$ 调控亚簇",
    r"4 - $M_K^+\,R_7^+\,C_8^+$ 过渡簇",
    r"5 - 高频游离簇",
    r"6 - $P_{67}^+$ 活跃演化簇",
    r"7 - $X_{13}^+$ 枢纽耦合簇",
    r"8 - $M_K^+\,M_B^+\,C_8^+$ 协同簇",
    r"9 - $\gamma\delta$ 边界簇",
    r"10 - $F_N$ 特征型基质簇",
    r"11 - $M_B^+\,C_8^+$ 强激活簇",
    r"12 - 弥散基质簇",
    r"13 - $F_N$ 特征型 $C_8^+$ 簇",
    r"14 - 孤立边缘簇",
    r"15 - 基准核簇",
]

SIGNAL_TITLES = [
    r"$S_A$ 特征信号",
    r"$C_8$ 特征信号",
    r"$M_K$ 特征信号",
]


def _style_l_spines(ax, linewidth=0.9):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(linewidth)
    ax.spines["bottom"].set_linewidth(linewidth)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")


def build_figure():
    cluster_colors, box_edges, expr_cmap = _resolve_colors()
    x, y, lab = generate_umap_data(seed=42)
    signals = generate_signal_values(x, y, lab, seed=123)

    # Exact aspect ratio of reference image: 1293 / 901 = 1.4351
    fig = plt.figure(figsize=(10.0, 6.968), facecolor="#FFFFFF")

    # Panel label 'h'
    fig.text(0.036, 0.935, "h", fontsize=17, fontweight="bold", va="top", ha="left", color="#111111")

    # ------------------------------------------------------------------
    # Top-left: main cluster UMAP plot
    # ------------------------------------------------------------------
    ax_top = fig.add_axes([0.092, 0.514, 0.332, 0.395])
    ax_top.set_facecolor("#FFFFFF")

    point_colors = np.array([cluster_colors[c] for c in lab])
    ax_top.scatter(x, y, c=point_colors, s=1.45, alpha=1.0, linewidths=0, edgecolors="none", rasterized=False)

    # Boxed numeric cluster labels
    for cid in range(16):
        lx, ly = LABEL_POSITIONS[cid]
        ax_top.text(
            lx, ly, str(cid),
            fontsize=8.6,
            fontweight="normal",
            ha="center", va="center",
            color="#111111",
            zorder=10,
            bbox=dict(
                boxstyle="square,pad=0.18",
                facecolor="#FFFFFF",
                edgecolor=box_edges[cid],
                linewidth=0.85,
                alpha=0.98,
            ),
        )

    ax_top.set_xlim(-6.8, 10.4)
    ax_top.set_ylim(-9.6, 5.1)
    ax_top.set_xticks([])
    ax_top.set_yticks([])
    ax_top.set_xlabel("UMAP1", fontsize=11.0, labelpad=6, color="#111111")
    ax_top.set_ylabel("UMAP2", fontsize=11.0, labelpad=6, color="#111111")
    _style_l_spines(ax_top, linewidth=0.95)

    # ------------------------------------------------------------------
    # Top-right: clean two-column text legend (0-8 | 9-15)
    # ------------------------------------------------------------------
    col1_x = 0.434
    col2_x = 0.678
    top_y = 0.876
    row_step = 0.0365

    for idx in range(9):
        fig.text(
            col1_x, top_y - idx * row_step,
            LEGEND_ITEMS[idx],
            fontsize=10.7,
            ha="left", va="center",
            color="#151515",
        )
    for idx in range(9, 16):
        fig.text(
            col2_x, top_y - (idx - 9) * row_step,
            LEGEND_ITEMS[idx],
            fontsize=10.7,
            ha="left", va="center",
            color="#151515",
        )

    # ------------------------------------------------------------------
    # Bottom row: 3 continuous signal UMAP plots + horizontal colorbar
    # ------------------------------------------------------------------
    bottom_lefts = [0.104, 0.378, 0.652]
    bottom_y = 0.132
    bottom_w = 0.194
    bottom_h = 0.272

    sc_last = None
    for idx, (bx, vals, title) in enumerate(zip(bottom_lefts, signals, SIGNAL_TITLES)):
        ax_b = fig.add_axes([bx, bottom_y, bottom_w, bottom_h])
        ax_b.set_facecolor("#FFFFFF")

        # Sort slightly so stronger signals remain crisp while keeping natural mottled overlap
        order = np.argsort(vals * 0.48 + np.random.default_rng(70 + idx).uniform(0, 1.8, size=len(vals)))
        sc_last = ax_b.scatter(
            x[order], y[order],
            c=vals[order],
            cmap=expr_cmap,
            vmin=0.0, vmax=3.0,
            s=1.25,
            alpha=1.0,
            linewidths=0,
            edgecolors="none",
            rasterized=False,
        )

        ax_b.set_title(title, fontsize=11.0, pad=8, color="#111111")
        ax_b.set_xlim(-6.8, 10.6)
        ax_b.set_ylim(-9.6, 5.2)
        ax_b.set_xticks([-5, 0, 5, 10])
        ax_b.set_yticks([-5, 0, 5])
        ax_b.tick_params(axis="both", labelsize=9.6, length=3.5, width=0.85, color="#222222", pad=4)
        ax_b.set_xlabel("UMAP1", fontsize=10.5, labelpad=6, color="#111111")
        ax_b.set_ylabel("UMAP2", fontsize=10.5, labelpad=5, color="#111111")
        _style_l_spines(ax_b, linewidth=0.9)

    # Bottom-right horizontal colorbar (matching exact compact position & style)
    cax = fig.add_axes([0.866, 0.228, 0.072, 0.028])
    cb = fig.colorbar(sc_last, cax=cax, orientation="horizontal")
    cb.outline.set_visible(False)
    cb.set_ticks([0, 1, 2, 3])
    cb.ax.tick_params(axis="x", length=0, pad=3, labelsize=9.6, colors="#111111")
    cb.ax.set_xticklabels(["0", "1", "2", "3"])
    fig.text(
        0.866, 0.192,
        "归一化\n特征强度",
        fontsize=9.9,
        ha="left", va="top",
        linespacing=1.28,
        color="#111111",
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
