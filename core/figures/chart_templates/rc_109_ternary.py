import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MultipleLocator
from core.figures.plot_utils import get_palette

# -----------------------------
# Global Style & Palette
# -----------------------------
plt.rcParams['font.sans-serif'] = ['SimHei', 'Noto Sans CJK SC', 'Microsoft YaHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')

# -----------------------------
# Synthetic Data: Urban Microgrid Storage Dispatch Composition
# -----------------------------
np.random.seed(2027)
n_samples = 150

# Compositional shares (%): [储能放电, 电网购电, 分布式光伏]
# Base centered around balanced dispatch with strong storage reliance
alphas = np.array([4.2, 3.0, 2.6])
raw = np.random.dirichlet(alphas, size=n_samples)
shares = raw * 100.0

# Continuous covariate: 碳排放强度 (kgCO2/kWh), lower when storage-discharge share is high
carbon = (0.92 - 0.0042 * shares[:, 0] + 0.0031 * shares[:, 1]
          + 0.0024 * shares[:, 2] + np.random.normal(0, 0.055, size=n_samples))
carbon = np.clip(carbon, 0.28, 1.12)

# Binary grouping: high vs low carbon regime relative to median
high_carbon = carbon > np.median(carbon)

# -----------------------------
# Ternary Geometry Helpers
# -----------------------------
SQRT3_2 = np.sqrt(3) / 2.0


def ternary_to_xy(s_discharge, s_grid, s_pv):
    """Map compositional percentages to 2D Cartesian (equilateral triangle)."""
    total = s_discharge + s_grid + s_pv
    f_dis = s_discharge / total
    f_grid = s_grid / total
    f_pv = s_pv / total
    x = -0.5 * f_grid + 0.5 * f_pv
    y = SQRT3_2 * f_dis
    return x, y


def draw_ternary_axes(ax, panel_label):
    """Draw ternary grid, edges, ticks, axis arrows & labels."""
    v_top = (0.0, SQRT3_2)      # 储能放电 = 100%
    v_left = (-0.5, 0.0)        # 电网购电 = 100%
    v_right = (0.5, 0.0)        # 分布式光伏 = 100%

    # Internal grid lines (subtle, behind data)
    for k in (20, 40, 60, 80):
        f = k / 100.0
        # Constant 储能放电 (horizontal)
        x1, y1 = ternary_to_xy(k, 100 - k, 0)
        x2, y2 = ternary_to_xy(k, 0, 100 - k)
        ax.plot([x1, x2], [y1, y2], color='#94a3b8', linestyle=(0, (4, 3)),
                linewidth=0.6, alpha=0.28, zorder=1)
        # Constant 电网购电 (parallel to right edge)
        x1, y1 = ternary_to_xy(100 - k, k, 0)
        x2, y2 = ternary_to_xy(0, k, 100 - k)
        ax.plot([x1, x2], [y1, y2], color='#94a3b8', linestyle=(0, (4, 3)),
                linewidth=0.6, alpha=0.28, zorder=1)
        # Constant 分布式光伏 (parallel to left edge)
        x1, y1 = ternary_to_xy(0, 100 - k, k)
        x2, y2 = ternary_to_xy(100 - k, 0, k)
        ax.plot([x1, x2], [y1, y2], color='#94a3b8', linestyle=(0, (4, 3)),
                linewidth=0.6, alpha=0.28, zorder=1)

    # Outer triangle edges
    ax.plot([v_top[0], v_right[0]], [v_top[1], v_right[1]],
            color='#334155', lw=1.0, zorder=3)
    ax.plot([v_top[0], v_left[0]], [v_top[1], v_left[1]],
            color='#334155', lw=1.0, zorder=3)
    ax.plot([v_left[0], v_right[0]], [v_left[1], v_right[1]],
            color='#334155', lw=1.0, zorder=3)

    # ---- Ticks & numeric labels ----
    # Right edge (储能放电, values increase bottom → top)
    for k in (20, 40, 60, 80):
        f = k / 100.0
        x, y = 0.5 * (1 - f), SQRT3_2 * f
        ax.plot([x, x + 0.022], [y, y], color='#475569', lw=0.8, zorder=3)
        ax.text(x + 0.032, y, f'{k}', fontsize=8.2, color='#475569',
                ha='left', va='center')

    # Left edge (电网购电, values increase top → bottom-left)
    for k in (20, 40, 60, 80):
        f = k / 100.0
        x, y = -0.5 * f, SQRT3_2 * (1 - f)
        ax.plot([x, x - 0.015], [y, y - 0.014], color='#475569', lw=0.8, zorder=3)
        ax.text(x - 0.028, y - 0.028, f'{k}', fontsize=8.2, color='#475569',
                ha='right', va='top', rotation=60)

    # Bottom edge (分布式光伏, values increase left → right)
    for k in (20, 40, 60, 80):
        f = k / 100.0
        x, y = -0.5 + f, 0.0
        ax.plot([x, x + 0.011], [y, y - 0.020], color='#475569', lw=0.8, zorder=3)
        ax.text(x - 0.010, y - 0.028, f'{k}', fontsize=8.2, color='#475569',
                ha='right', va='top', rotation=60)

    # ---- Axis titles & direction arrows ----
    # 储能放电 (right edge, arrow points up-left)
    ax.annotate('', xy=(0.32, 0.80), xytext=(0.78, 0.26),
                arrowprops=dict(arrowstyle='->', color='#334155', lw=1.0,
                                mutation_scale=10))
    ax.text(0.62, 0.60, '储能放电 (%)', color='#1e293b', fontsize=9.5,
            fontweight='bold', rotation=60, ha='center', va='center')

    # 电网购电 (left edge, arrow points down-left)
    ax.annotate('', xy=(-0.78, 0.28), xytext=(-0.32, 0.80),
                arrowprops=dict(arrowstyle='->', color='#334155', lw=1.0,
                                mutation_scale=10))
    ax.text(-0.64, 0.58, '电网购电 (%)', color='#1e293b', fontsize=9.5,
            fontweight='bold', rotation=60, ha='center', va='center')

    # 分布式光伏 (bottom edge, arrow points right)
    ax.annotate('', xy=(0.20, -0.17), xytext=(-0.20, -0.17),
                arrowprops=dict(arrowstyle='->', color='#334155', lw=1.0,
                                mutation_scale=10))
    ax.text(0.0, -0.26, '分布式光伏 (%)', color='#1e293b', fontsize=9.5,
            fontweight='bold', ha='center', va='center')

    # Panel label (left-aligned bold)
    ax.text(-0.70, 0.96, panel_label, fontsize=10.5, color='#0f172a',
            fontweight='bold', ha='left', va='bottom')

    ax.set_xlim(-0.92, 0.88)
    ax.set_ylim(-0.34, 1.06)
    ax.set_aspect('equal')
    ax.axis('off')


# -----------------------------
# Figure Construction
# -----------------------------
fig = plt.figure(figsize=(7.3, 4.25), facecolor='#FFFFFF')
ax1 = fig.add_axes([0.025, 0.04, 0.455, 0.90])
ax2 = fig.add_axes([0.505, 0.04, 0.455, 0.90])

x, y = ternary_to_xy(shares[:, 0], shares[:, 1], shares[:, 2])

# ===========================================================
# Panel (a): Discrete grouping — 低碳运行组 / 高碳运行组
# ===========================================================
draw_ternary_axes(ax1, '(a) 碳排分组')

color_low = PALETTE[0]
color_high = PALETTE[1]

ax1.scatter(x[~high_carbon], y[~high_carbon], s=26, marker='o',
            facecolor=color_low, edgecolor='#1e293b', linewidth=0.5,
            alpha=0.82, zorder=4, label='低碳运行组')
ax1.scatter(x[high_carbon], y[high_carbon], s=24, marker='s',
            facecolor=color_high, edgecolor='#1e293b', linewidth=0.5,
            alpha=0.82, zorder=4, label='高碳运行组')

leg_a = ax1.legend(loc='upper right', bbox_to_anchor=(0.98, 0.96),
                   frameon=False, fontsize=8.8, handletextpad=0.5,
                   borderaxespad=0.3, labelspacing=0.7)
for txt in leg_a.get_texts():
    txt.set_color('#1e293b')

# ===========================================================
# Panel (b): Continuous covariate — 碳排放强度
# ===========================================================
draw_ternary_axes(ax2, '(b) 碳排放强度')

cmap = LinearSegmentedColormap.from_list(
    'carbon_seq',
    [PALETTE[2], '#f1f5f9', PALETTE[1]])
norm = plt.Normalize(vmin=0.30, vmax=1.10)

ax2.scatter(x, y, s=26, marker='o', c=carbon, cmap=cmap, norm=norm,
            edgecolor='#475569', linewidth=0.4, alpha=0.90, zorder=4)

# Colorbar (frameless, thin, right side)
cax = fig.add_axes([0.872, 0.58, 0.015, 0.28])
cb = plt.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap),
                  cax=cax, orientation='vertical')
cb.outline.set_visible(False)
cb.set_ticks([0.4, 0.6, 0.8, 1.0])
cb.ax.tick_params(labelsize=8.2, length=0, pad=3, colors='#334155')
cb.ax.yaxis.set_major_locator(MultipleLocator(0.2))
cax.set_title('kgCO$_2$/kWh', fontsize=8.6, pad=5, color='#1e293b')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')