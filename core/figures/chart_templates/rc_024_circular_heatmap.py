import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from matplotlib.projections.polar import PolarAxes
from matplotlib.projections import register_projection
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------
# Custom polar projection (circular heatmap canvas)
# ---------------------------------------------------------------
class _CircHeat(PolarAxes):
    name = "circ_heat_wake"
    RESOLUTION = 1
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

register_projection(_CircHeat)

np.random.seed(20240617)

CMAP = get_colormap()
PALETTE = get_palette("auto")

# =============================================================
# 1. Synthetic domain data —— 海上风电场尾流损失与发电增益
#    Rows = 5 种尾流控制策略, Sectors = 5 类风况/机组工况
# =============================================================
strategy_labels = ["基准偏航", "协同偏航", "尾流转向", "动态限功", "混合调度"]

sector_defs = [
    ("低风速区",  0,  68,  ["W11", "W13", "W17", "W19", "W23", "W25", "W29", "W31", "W33"]),
    ("中风速区", 78, 138,  ["W11", "W17", "W19", "W25", "W31"]),
    ("高风速区", 148, 206, ["W11", "W13", "W17", "W19", "W23", "W25", "W29", "W31", "W33", "W35", "W37"]),
    ("湍流区",   216, 280, ["W13", "W17", "W23", "W29", "W31", "W33", "W35", "W37", "W41", "W43", "W47", "W49", "W51"]),
    ("阵风区",   290, 352, ["W11", "W19", "W25", "W31", "W37", "W41", "W43", "W47", "W49", "W51", "W53", "W55"]),
]

NUM_STRAT = len(strategy_labels)
R_INNER, R_OUTER = 0.34, 0.92
DR = (R_OUTER - R_INNER) / NUM_STRAT
R_CLIM = 0.015  # radial lip for polar pcolormesh

# Pre-compute synthetic wake-loss / gain matrix (unit: 归一化尾流损失 %)
sector_data = []
for _, _, _, wakes in sector_defs:
    n = len(wakes)
    base = np.random.normal(0.0, 0.55, size=(NUM_STRAT, n))
    for r in range(NUM_STRAT):
        for c in range(n):
            if (c + 2 * r) % 5 == 0:
                base[r, c] += np.random.choice([-1.2, 1.1])
            if np.random.rand() < 0.06:
                base[r, c] = np.random.choice([-2.0, 1.9])
    sector_data.append(base)

# =============================================================
# 2. Figure & main circular heatmap
# =============================================================
fig = plt.figure(figsize=(7.2, 6.4), dpi=180, facecolor="white")
ax = fig.add_axes([0.06, 0.06, 0.88, 0.88], projection="circ_heat_wake")
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_ylim(0, 1)
ax.axis("off")

# --- helper: draw one radial ring of cells as a single polar pcolormesh ---
def draw_sector_ring(theta_edges, r0, r1, vals):
    R = np.vstack([np.full(theta_edges.size, r0),
                   np.full(theta_edges.size, r1)])
    T = np.vstack([theta_edges, theta_edges])
    C = np.broadcast_to(vals, (1, theta_edges.size - 1))
    ax.pcolormesh(T, R, C, cmap=CMAP, shading="flat",
                  edgecolors="none", linewidth=0.0, zorder=1)

# --- draw all sectors ---
for s_idx, (s_name, a0_deg, a1_deg, wakes) in enumerate(sector_defs):
    a0, a1 = np.deg2rad(a0_deg), np.deg2rad(a1_deg)
    n_w = len(wakes)
    step = (a1 - a0) / n_w
    edges = np.linspace(a0, a1, n_w + 1)

    for r in range(NUM_STRAT):
        r0 = R_INNER + r * DR
        r1 = r0 + DR - 0.004
        draw_sector_ring(edges, r0 - R_CLIM * 0.3, r1 + R_CLIM * 0.3,
                         sector_data[s_idx][r, :])

    # sector spur (outer arc marker)
    spur_r = R_OUTER + 0.055
    th = np.linspace(a0 + 0.01, a1 - 0.01, 120)
    ax.fill_between(th, spur_r - 0.014, spur_r + 0.014,
                    color=PALETTE[s_idx % len(PALETTE)],
                    edgecolor="#334155", linewidth=0.5, zorder=6)
    mid = 0.5 * (a0 + a1)
    rot = np.rad2deg(mid)
    if 90 < rot < 270:
        rot -= 180
    ax.text(mid, spur_r, s_name, ha="center", va="center",
            fontsize=9.0, fontweight="bold", color="#1e293b",
            rotation=rot, rotation_mode="anchor", zorder=7)

    # wake-generator tick labels around the outside
    lab_r = R_OUTER + 0.115
    for c, w in enumerate(wakes):
        tm = a0 + (c + 0.5) * step
        rot_w = np.rad2deg(tm)
        if 90 < rot_w < 270:
            rot_w -= 180
        ax.text(tm, lab_r, w, ha="center", va="center",
                fontsize=6.6, color="#475569",
                rotation=rot_w, rotation_mode="anchor")

# --- ring index labels ("Strategy") on the left (west) ---
label_theta = np.deg2rad(352)
for r in range(NUM_STRAT):
    rr = R_INNER + (r + 0.5) * DR
    ax.text(label_theta, rr, strategy_labels[r],
            ha="right", va="center", fontsize=7.6, color="#1e293b")
    ax.plot([label_theta - 0.015, label_theta - 0.005], [rr, rr],
            color="#94a3b8", linewidth=0.6, zorder=8)

# thin separation circles
for rad in (R_INNER, R_OUTER):
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(th, np.full_like(th, rad), color="#334155",
            linewidth=0.8, zorder=9)

# =============================================================
# 3. Inner UpSet core (intersection card)
# =============================================================
ax_u = fig.add_axes([0.395, 0.395, 0.21, 0.21], facecolor="none")
ax_u.set_xlim(0, 10)
ax_u.set_ylim(0, 10)
ax_u.axis("off")

# 5 intersection columns
n_int = 5
col_x = np.linspace(1.6, 8.4, n_int)
inter_counts = np.array([31, 22, 15, 9, 4])

# --- top: intersection-count bars ---
bar_max_h = 2.6
base_y = 6.2
for x, c in zip(col_x, inter_counts):
    h = bar_max_h * c / inter_counts.max()
    ax_u.add_patch(patches.Rectangle(
        (x - 0.30, base_y), 0.60, h,
        facecolor="#64748b", edgecolor="none", zorder=3))
ax_u.plot([1.15, 1.15], [base_y, base_y + bar_max_h],
          color="#334155", linewidth=0.7)
for frac, lab in ((0.0, "0"), (0.5, "15"), (1.0, "31")):
    yv = base_y + frac * bar_max_h
    ax_u.plot([1.15, 1.28], [yv, yv], color="#334155", linewidth=0.6)
    ax_u.text(1.05, yv, lab, ha="right", va="center",
              fontsize=6.0, color="#475569")
ax_u.text(0.55, base_y + bar_max_h * 0.5, "交集样本数",
          ha="center", va="center", fontsize=6.6, color="#1e293b",
          rotation=90)

# --- bottom: incidence matrix ---
row_y = np.linspace(5.0, 0.6, 5)          # 5 sectors
row_names = [d[0] for d in sector_defs]
col_conn = [
    [0, 1], [1, 2], [2, 3], [3, 4], [0, 4],
]

for cx in col_x:
    ax_u.plot([cx, cx], [row_y.min(), row_y.max()],
              color="#e2e8f0", linewidth=0.55, zorder=1)
for ry in row_y:
    ax_u.plot([col_x.min(), col_x.max()], [ry, ry],
              color="#e2e8f0", linewidth=0.55, zorder=1)

for ci, conn in enumerate(col_conn):
    x = col_x[ci]
    ys = [row_y[i] for i in conn]
    ax_u.plot([x, x], [min(ys), max(ys)],
              color="#334155", linewidth=1.4, zorder=3)
    for ri, ry in enumerate(row_y):
        filled = ri in conn
        ax_u.plot(x, ry, marker="o", markersize=4.4,
                  markerfacecolor="#334155" if filled else "white",
                  markeredgecolor="#334155", markeredgewidth=0.7,
                  zorder=4 if filled else 2)

for ri, rn in enumerate(row_names):
    ax_u.text(col_x.max() + 0.35, row_y[ri], rn,
              ha="left", va="center", fontsize=6.6, color="#1e293b")

# =============================================================
# 4. Frameless colorbar + legend (white ground)
# =============================================================
cax = fig.add_axes([0.935, 0.30, 0.016, 0.28], facecolor="white")
norm = Normalize(vmin=-2.0, vmax=2.0)
cb = fig.colorbar(ScalarMappable(norm=norm, cmap=CMAP), cax=cax)
cb.set_label("归一化尾流损失  (%)", fontsize=7.5, color="#1e293b")
cb.ax.tick_params(labelsize=6.5, colors="#475569", width=0.6, length=2)
cb.outline.set_edgecolor("#334155")
cb.outline.set_linewidth(0.7)

handles = [plt.Line2D([], [], color=PALETTE[i % len(PALETTE)],
                      linewidth=2.0, label=d[0])
           for i, d in enumerate(sector_defs)]
leg = fig.legend(handles=handles, loc="lower center",
                 bbox_to_anchor=(0.50, 0.005), ncol=5,
                 frameon=False, fontsize=7.4,
                 handlelength=1.4, columnspacing=1.4)
for txt in leg.get_texts():
    txt.set_color("#1e293b")

fig.savefig("out.svg", bbox_inches="tight", facecolor="white")