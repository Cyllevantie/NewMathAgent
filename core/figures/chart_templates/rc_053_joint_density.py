import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_colormap, get_palette

# -------------------------------------------------------------------------
# 0. Determinism, fonts, and live color integration
# -------------------------------------------------------------------------
np.random.seed(20240617)

plt.rcParams["font.sans-serif"] = [
    "DejaVu Sans", "Arial Unicode MS", "SimHei", "WenQuanYi Micro Hei"
]
plt.rcParams["axes.unicode_minus"] = False

CMAP = get_colormap()
PALETTE = get_palette("auto")

# Accent colours (drawn from the live palette, with safe fallbacks)
C_MAKESPAN = PALETTE[0] if len(PALETTE) > 0 else "#2563eb"
C_ENERGY   = PALETTE[1] if len(PALETTE) > 1 else "#dc2626"
C_QUALITY  = PALETTE[2] if len(PALETTE) > 2 else "#059669"
C_REF      = "#334155"

# -------------------------------------------------------------------------
# 1. Synthetic data: manufacturing workshop multi-objective scheduling
#    x = 完工时间偏差 (Makespan deviation, normalised)
#    y = 综合能耗偏差 (Energy deviation, normalised)
#    Density models the achievable region of the Pareto front.
# -------------------------------------------------------------------------
n_core = 1650
u = np.random.normal(0.48, 0.17, n_core)
u = np.clip(u, -0.02, 0.94)
v = np.random.normal(0.0, 0.095, n_core) + 0.06 * (u - 0.48)

x_core = u + v * 0.80 + np.random.normal(0, 0.028, n_core)
y_core = u - v * 0.80 + np.random.normal(0, 0.028, n_core)

n_sat = 300
u2 = np.random.normal(0.20, 0.11, n_sat)
v2 = np.random.normal(-0.02, 0.11, n_sat)
x_sat = np.clip(u2 + v2 * 0.75, -0.10, 0.42)
y_sat = np.clip(u2 - v2 * 0.75, -0.12, 0.38)

x_all = np.concatenate([x_core, x_sat])
y_all = np.concatenate([y_core, y_sat])

# -------------------------------------------------------------------------
# 2. 2D KDE on fine grid -> smooth density surface
# -------------------------------------------------------------------------
gx = np.linspace(-0.28, 0.98, 230)
gy = np.linspace(-0.28, 0.98, 230)
XX, YY = np.meshgrid(gx, gy)

kde = gaussian_kde(np.vstack([x_all, y_all]), bw_method=0.18)
ZZ = kde(np.vstack([XX.ravel(), YY.ravel()])).reshape(XX.shape)

ZZ = ZZ / ZZ.max() * 4.40
ZZ[ZZ < 0.28] = np.nan

# -------------------------------------------------------------------------
# 3. Figure & axes (top-journal white-ground aesthetics)
# -------------------------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.6), dpi=150, facecolor="white")
ax = fig.add_axes([0.11, 0.13, 0.70, 0.82])
ax.set_facecolor("white")

# Subtle grid behind data
ax.grid(True, linestyle="--", linewidth=0.5, color="#94a3b8", alpha=0.28)
ax.set_axisbelow(True)

# -------------------------------------------------------------------------
# 4. Filled contours + thin contour lines (gradient shaded by level)
# -------------------------------------------------------------------------
fill_levels = np.linspace(0.28, 4.38, 24)
cf = ax.contourf(
    XX, YY, ZZ,
    levels=fill_levels,
    cmap=CMAP,
    vmin=0.28, vmax=4.40,
    zorder=2,
)

line_levels = np.linspace(0.28, 4.30, 18)
ax.contour(
    XX, YY, ZZ,
    levels=line_levels,
    colors="#1e293b",
    linewidths=0.45,
    alpha=0.55,
    zorder=3,
)

# Faint background scheduling solutions
ax.scatter(
    x_all, y_all,
    s=3.2, color="#94a3b8", alpha=0.32,
    edgecolors="none", zorder=1,
)

# -------------------------------------------------------------------------
# 5. Reference decision lines (dashed, drawn in accent colours)
# -------------------------------------------------------------------------
# Ideal trade-off line (equal deviation)
ax.plot(
    [-0.28, 0.98], [-0.28, 0.98],
    color=C_REF, linestyle="--", linewidth=1.05, alpha=0.80, zorder=4,
)

# Energy-priority boundary
ax.plot(
    [-0.28, 0.92], [0.08, 0.98],
    color=C_ENERGY, linestyle="--", linewidth=1.0, alpha=0.80, zorder=4,
)

# Makespan-priority boundary
ax.plot(
    [0.06, 0.92], [-0.28, 0.55],
    color=C_MAKESPAN, linestyle="--", linewidth=1.0, alpha=0.80, zorder=4,
)

# -------------------------------------------------------------------------
# 6. Highlighted Pareto-optimal scheduling solutions
# -------------------------------------------------------------------------
# Makespan-optimised cluster (lower-right, below diagonal)
mk_pts = [
    (0.88, 0.34),
    (0.82, 0.33),
    (0.73, 0.32),
    (0.84, 0.27),
    (0.73, 0.26),
    (0.68, 0.27),
    (0.68, 0.11),
    (0.72, 0.05),
    (0.60, -0.12),
]

# Energy-optimised cluster (upper-left, above diagonal)
en_pts = [
    (0.10, 0.96),
    (0.23, 0.89),
    (0.20, 0.86),
    (0.18, 0.80),
    (0.22, 0.80),
    (0.26, 0.78),
    (-0.01, 0.68),
    (0.14, 0.72),
    (0.25, 0.62),
]

# Balanced / quality-optimal cluster (top-right)
ba_pts = [
    (0.84, 0.95),
    (0.88, 0.89),
    (0.89, 0.84),
]

# Connecting guide segments inside clusters
ax.plot([0.84, 0.88, 0.89], [0.95, 0.89, 0.84],
        color=C_QUALITY, lw=1.0, alpha=0.70, zorder=5)
ax.plot([0.20, 0.23, 0.26], [0.86, 0.89, 0.78],
        color=C_MAKESPAN, lw=0.85, alpha=0.62, zorder=5)
ax.plot([0.84, 0.84], [0.27, 0.54], color=C_ENERGY, lw=0.9, alpha=0.70, zorder=5)
ax.plot([0.64, 0.84], [0.33, 0.33], color=C_ENERGY, lw=0.9, alpha=0.70, zorder=5)

for pts, col in [(ba_pts, C_QUALITY), (mk_pts, C_MAKESPAN), (en_pts, C_ENERGY)]:
    xs, ys = zip(*pts)
    ax.scatter(
        xs, ys, s=34, color=col,
        edgecolors="white", linewidths=0.45,
        alpha=0.92, zorder=6,
    )

# -------------------------------------------------------------------------
# 7. Annotated representative scheduling schemes
# -------------------------------------------------------------------------
halo = [pe.withStroke(linewidth=2.2, foreground="white", alpha=0.78)]

en_labels = [
    ("S-01", (0.035, 0.925)),
    ("S-04", (0.175, 0.905)),
    ("S-07", (0.085, 0.790)),
    ("S-11", (0.265, 0.790)),
    ("S-15", (-0.055, 0.655)),
    ("S-19", (0.115, 0.650)),
    ("S-23", (0.215, 0.575)),
]
mk_labels = [
    ("M-02", (0.795, 0.375)),
    ("M-05", (0.645, 0.335)),
    ("M-09", (0.545, 0.285)),
    ("M-13", (0.755, 0.205)),
    ("M-17", (0.690, 0.040)),
    ("M-21", (0.735, -0.030)),
    ("M-25", (0.615, -0.145)),
]
ba_labels = [
    ("Q-03", (0.785, 0.885)),
    ("Q-06", (0.840, 0.755)),
]

for txt, (lx, ly) in en_labels:
    ax.text(lx, ly, txt, fontsize=9.5, color=C_MAKESPAN,
            weight="medium", ha="left", va="center",
            path_effects=halo, zorder=7)

for txt, (lx, ly) in mk_labels:
    ax.text(lx, ly, txt, fontsize=9.5, color=C_ENERGY,
            weight="medium", ha="right", va="center",
            path_effects=halo, zorder=7)

for txt, (lx, ly) in ba_labels:
    ax.text(lx, ly, txt, fontsize=9.5, color=C_QUALITY,
            weight="medium", ha="right", va="center",
            path_effects=halo, zorder=7)

# -------------------------------------------------------------------------
# 8. Axes styling: crisp thin dark spines, no top/right
# -------------------------------------------------------------------------
ax.set_xlim(-0.28, 0.98)
ax.set_ylim(-0.28, 0.98)

tick_vals = [-0.2, 0.0, 0.2, 0.4, 0.6, 0.8]
ax.set_xticks(tick_vals)
ax.set_yticks(tick_vals)
ax.set_xticklabels([f"{v:.1f}" for v in tick_vals], fontsize=9, color="#334155")
ax.set_yticklabels([f"{v:.1f}" for v in tick_vals], fontsize=9, color="#334155")

ax.set_xlabel("完工时间偏差 (归一化)", fontsize=10, color="#1e293b", labelpad=6)
ax.set_ylabel("综合能耗偏差 (归一化)", fontsize=10, color="#1e293b", labelpad=6)

ax.tick_params(axis="both", which="major", length=3.5, width=0.8,
               color="#334155", pad=4)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_linewidth(0.8)
    ax.spines[side].set_color("#334155")

# -------------------------------------------------------------------------
# 9. Colorbar (density level) + frameless legend
# -------------------------------------------------------------------------
cax = fig.add_axes([0.855, 0.55, 0.018, 0.38])
sm = ScalarMappable(norm=Normalize(vmin=0.28, vmax=4.40), cmap=CMAP)
sm.set_array([])
cb = fig.colorbar(sm, cax=cax)
cb.set_label("调度解密度", fontsize=8.5, color="#1e293b", labelpad=6)
cb.ax.tick_params(labelsize=7.5, colors="#334155", width=0.6, length=2.5)
cb.outline.set_linewidth(0.6)
cb.outline.set_edgecolor("#334155")

legend_handles = [
    plt.Line2D([0], [0], marker="o", color="none",
               label="均衡调度解 (Q)",
               markerfacecolor=C_QUALITY, markeredgecolor="white",
               markersize=7.5, markeredgewidth=0.6),
    plt.Line2D([0], [0], marker="o", color="none",
               label="能耗优先解 (E)",
               markerfacecolor=C_MAKESPAN, markeredgecolor="white",
               markersize=7.5, markeredgewidth=0.6),
    plt.Line2D([0], [0], marker="o", color="none",
               label="工期优先解 (M)",
               markerfacecolor=C_ENERGY, markeredgecolor="white",
               markersize=7.5, markeredgewidth=0.6),
]
leg = ax.legend(
    handles=legend_handles,
    loc="lower left",
    bbox_to_anchor=(0.0, 1.01),
    ncol=3,
    frameon=False,
    fontsize=8.5,
    handletextpad=0.35,
    columnspacing=1.2,
    labelspacing=0.35,
)

# -------------------------------------------------------------------------
# 10. Save
# -------------------------------------------------------------------------
fig.savefig("out.svg", bbox_inches="tight", facecolor="white")