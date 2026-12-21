import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

from core.figures.plot_utils import get_colormap, get_palette

# ----------------------------------------------------------------------
# Font configuration (Chinese-safe fallback)
# ----------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

# ----------------------------------------------------------------------
# Deterministic RNG and shared palette / colormap
# ----------------------------------------------------------------------
RNG = np.random.default_rng(20240517)
CMAP = get_colormap()
PALETTE = get_palette('auto')


def sd(scale):
    """Broadcast a scale to a 2x2 diagonal covariance matrix (FIX)."""
    s = np.asarray(scale, dtype=float).reshape(2)
    return np.diag(s)


def sample_cluster(center, scale, n_points, n_sub=4, spread=0.62, halo_frac=0.03):
    """Generate a synthetic UMAP-like point cloud given a 2-D center and scale.
    Uses explicit per-component covariance matrices so broadcasting is safe.
    """
    center = np.asarray(center, dtype=float).reshape(2)
    scale = np.asarray(scale, dtype=float).reshape(2)

    weights = RNG.dirichlet(np.ones(n_sub) * 3.2)
    n_points = max(140, n_points // 8)
    counts = RNG.multinomial(n_points, weights)

    parts = []
    for k in counts:
        if k <= 0:
            continue
        offset = RNG.normal(0.0, spread, size=2) * scale
        cov = sd(scale * RNG.uniform(0.72, 1.22, size=2))
        parts.append(RNG.multivariate_normal(center + offset, cov, size=int(k)))

    # Sparse diffuse halo
    n_halo = int(n_points * halo_frac)
    if n_halo > 0:
        halo_cov = sd(scale * 1.9)
        parts.append(RNG.multivariate_normal(center, halo_cov, size=n_halo))

    if not parts:
        return np.zeros((0, 2))
    return np.vstack(parts)


# ----------------------------------------------------------------------
# Domain: 公共卫生传播干预政策效应分析
# 10 public-health policy / messaging "cell-like" clusters in a UMAP
# embedding space, each carrying an associated intervention intensity.
# ----------------------------------------------------------------------
# (label, center, scale, n_points, intensity, label_offset, bg_hex, edge_hex)
CLUSTERS = [
    ("电视广播宣教",   (  7.8,   0.4), (2.35, 2.45), 18500, 0.92, ( 7.6,   0.2), "#c6d9e6", "#3f6786"),
    ("社媒信息推送",   (  3.1,   4.6), (1.15, 0.90),  2600, 0.78, ( 3.0,   4.4), "#cfe3ef", "#4a738f"),
    ("社区网格动员",   ( -1.4,   5.4), (1.05, 0.82),  2100, 0.71, (-1.5,   5.6), "#c8e2d4", "#43785c"),
    ("流动宣传车",     ( -6.2,   4.2), (1.20, 1.00),  2900, 0.63, (-6.3,   4.1), "#f0d9c1", "#8a6038"),
    ("入户随访干预",   ( -9.4,   1.6), (1.05, 0.80),  1900, 0.55, (-9.5,   1.45),"#d9cfe8", "#5f4a80"),
    ("学校健康教育",   ( -7.9,  -1.2), (1.10, 0.78),  2000, 0.47, (-8.0,  -1.35),"#f1dfc0", "#8a6f36"),
    ("企业防控告知",   ( -3.6,  -1.6), (1.15, 0.80),  2200, 0.39, (-3.7,  -1.75),"#c9dbe9", "#4b6b84"),
    ("重点人群筛查",   ( -9.9,  -4.4), (1.20, 0.72),  1700, 0.31, (-10.1, -4.55),"#dcd0e6", "#5d4a7c"),
    ("公共交通提示",   ( -5.6,  -5.2), (1.05, 0.70),  1600, 0.23, (-5.7,  -5.35),"#efd6c9", "#8a5f45"),
    ("边境口岸检疫",   ( -1.6,  -5.6), (0.95, 0.66),  1400, 0.15, (-1.7,  -5.75),"#cde2e9", "#4b7382"),
]

# Global extent of the synthetic embedding
X_LIM = (-16.0, 15.2)
Y_LIM = (-9.6, 9.4)

# ----------------------------------------------------------------------
# Figure setup — pure white background, no in-figure title
# ----------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 4.55), dpi=160)
fig.patch.set_facecolor("#FFFFFF")
ax.set_facecolor("#FFFFFF")

# Background dashed grid
ax.set_axisbelow(True)
ax.grid(True, linestyle="--", linewidth=0.55, color="#94a3b8", alpha=0.28)

# ----------------------------------------------------------------------
# Layer 1 — dense point clouds colored by intervention intensity
# ----------------------------------------------------------------------
norm = Normalize(vmin=0.0, vmax=1.0)

for label, center, scale, n_pts, intensity, _off, _bg, _edge in CLUSTERS:
    pts = sample_cluster(center, scale, n_pts)
    if pts.size == 0:
        continue
    # Encode intensity continuously through CMAP
    ax.scatter(
        pts[:, 0], pts[:, 1],
        s=5.8 if n_pts > 5000 else 6.8,
        c=np.full(pts.shape[0], intensity),
        cmap=CMAP,
        norm=norm,
        alpha=0.58 if n_pts > 5000 else 0.68,
        edgecolors="none",
        rasterized=True,
        zorder=2,
    )

# ----------------------------------------------------------------------
# Layer 2 — boxed cluster labels (frameless-look, tinted by cluster)
# ----------------------------------------------------------------------
for label, center, scale, _n_pts, intensity, offset, bg_hex, edge_hex in CLUSTERS:
    lx, ly = offset
    ax.text(
        lx, ly, label,
        fontsize=8.6, color="#1f2937",
        ha="center", va="center",
        zorder=12,
        bbox=dict(
            boxstyle="round,pad=0.30,rounding_size=0.16",
            facecolor=bg_hex,
            edgecolor=edge_hex,
            linewidth=0.9,
            alpha=0.88,
        ),
    )

# ----------------------------------------------------------------------
# Colorbar for intervention intensity
# ----------------------------------------------------------------------
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.018, aspect=26)
cbar.set_label("干预强度指数 (0–1)", fontsize=8.4, color="#1f2937", labelpad=6)
cbar.ax.tick_params(labelsize=7.4, colors="#334155", length=2.5, width=0.6)
cbar.outline.set_linewidth(0.7)
cbar.outline.set_edgecolor("#334155")
cbar.ax.set_yticks([0.1, 0.4, 0.7, 1.0])

# ----------------------------------------------------------------------
# Axis styling
# ----------------------------------------------------------------------
ax.set_xlim(*X_LIM)
ax.set_ylim(*Y_LIM)
ax.set_xticks([-14, -10, -6, -2, 2, 6, 10, 14])
ax.set_yticks([-8, -4, 0, 4, 8])

ax.set_xlabel("UMAP 维度 1", fontsize=9.6, color="#1f2937", labelpad=4)
ax.set_ylabel("UMAP 维度 2", fontsize=9.6, color="#1f2937", labelpad=4)

ax.tick_params(axis="both", which="major", labelsize=8.0,
               colors="#334155", length=3, width=0.7)

# Crisp, thin spines; hide top/right
for side in ("left", "bottom"):
    ax.spines[side].set_visible(True)
    ax.spines[side].set_linewidth(0.8)
    ax.spines[side].set_color("#334155")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Subtle accent frame: lighten grid behind labels
ax.set_zorder(1)

# Compact frameless annotation legend for the encoding
ax.text(
    0.985, 0.975, "点密度 ∝ 传播覆盖面\n颜色 → 干预强度",
    transform=ax.transAxes, ha="right", va="top",
    fontsize=7.6, color="#334155", linespacing=1.35,
    zorder=15,
)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')