import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from scipy.interpolate import PchipInterpolator
from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Style configuration
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'PingFang SC', 'Heiti SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(20240517)

PALETTE = get_palette('auto')

# ----------------------------------------------------------------------------
# Synthetic scientific data: heterogeneous fleet delivery
# Sensitivity of total cost & on-time rate to demand volatility (σ)
# ----------------------------------------------------------------------------
sigma_pts = np.arange(0.0, 1.05, 0.10)          # demand volatility index

# Three fleet strategies: (diesel-only), (hybrid mix), (full EV)
cost_diesel = np.array([1.00, 1.03, 1.09, 1.17, 1.28, 1.42, 1.60, 1.83, 2.11, 2.45, 2.86])
cost_hybrid = np.array([1.00, 1.02, 1.06, 1.12, 1.20, 1.31, 1.45, 1.62, 1.83, 2.08, 2.38])
cost_ev     = np.array([1.00, 1.01, 1.04, 1.09, 1.16, 1.25, 1.37, 1.52, 1.70, 1.92, 2.18])

# On-time delivery rate (%) — damped by volatility
ontime_diesel = np.array([99.2, 98.5, 97.1, 95.0, 92.2, 88.6, 84.1, 78.7, 72.4, 65.1, 57.0])
ontime_hybrid = np.array([99.4, 98.9, 97.9, 96.3, 94.0, 91.1, 87.5, 83.2, 78.1, 72.2, 65.3])
ontime_ev     = np.array([99.5, 99.2, 98.6, 97.5, 95.9, 93.8, 91.1, 87.8, 83.9, 79.3, 74.0])

# ----------------------------------------------------------------------------
# Figure & axes
# ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

X_MIN, X_MAX = 0.0, 1.02
Y_MIN, Y_MAX = 0.0, 3.05

def add_peak_glow(ax, cx, cy, sx, sy, hex_color, max_alpha=0.20):
    nx, ny = 220, 220
    xg = np.linspace(X_MIN, X_MAX, nx)
    yg = np.linspace(Y_MIN, Y_MAX, ny)
    X, Y = np.meshgrid(xg, yg)
    g1 = np.exp(-0.5 * (((X - cx) / sx) ** 2 + ((Y - cy) / sy) ** 2))
    g2 = np.exp(-0.5 * (((X - cx) / (sx * 0.55)) ** 2 + ((Y - cy) / (sy * 0.55)) ** 2))
    inten = np.clip(0.65 * g1 + 0.35 * g2, 0.0, 1.0)
    r, g, b = to_rgb(hex_color)
    rgba = np.zeros((ny, nx, 4), dtype=float)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = max_alpha * inten
    ax.imshow(rgba, extent=[X_MIN, X_MAX, Y_MIN, Y_MAX],
              origin='lower', aspect='auto',
              interpolation='bicubic', zorder=1)

# Soft aura around each terminal peak (highlighting right-tail divergence)
add_peak_glow(ax, cx=1.00, cy=2.86, sx=0.06, sy=0.30, hex_color=PALETTE[0], max_alpha=0.22)
add_peak_glow(ax, cx=0.90, cy=2.38, sx=0.06, sy=0.26, hex_color=PALETTE[1], max_alpha=0.18)
add_peak_glow(ax, cx=0.85, cy=2.18, sx=0.06, sy=0.24, hex_color=PALETTE[2], max_alpha=0.16)

# Smooth monotone splines
xs = np.linspace(sigma_pts[0], sigma_pts[-1], 500)
curves = [
    (PchipInterpolator(sigma_pts, cost_diesel)(xs), cost_diesel, PALETTE[0], '柴油车队 · 成本'),
    (PchipInterpolator(sigma_pts, cost_hybrid)(xs), cost_hybrid, PALETTE[1], '混动车队 · 成本'),
    (PchipInterpolator(sigma_pts, cost_ev)(xs),     cost_ev,     PALETTE[2], '纯电车队 · 成本'),
]

for y_smooth, y_pts, col, lbl in curves:
    ax.plot(xs, y_smooth, color=col, linewidth=2.0, zorder=3, label=lbl)
    ax.plot(sigma_pts, y_pts, linestyle='none', marker='o',
            markersize=5.6, markerfacecolor='white',
            markeredgecolor=col, markeredgewidth=1.6, zorder=4)

# ----------------------------------------------------------------------------
# Axes styling
# ----------------------------------------------------------------------------
spine_color = '#334155'
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color(spine_color)
ax.spines['bottom'].set_color(spine_color)
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)
ax.spines['left'].set_bounds(Y_MIN, Y_MAX)
ax.spines['bottom'].set_bounds(X_MIN, X_MAX)

ax.set_xlim(X_MIN, X_MAX)
ax.set_ylim(Y_MIN, Y_MAX)

ax.set_xticks(np.arange(0.0, 1.01, 0.2))
ax.set_xticklabels([f'{v:.1f}' for v in np.arange(0.0, 1.01, 0.2)])
ax.set_yticks(np.arange(0.0, 3.01, 0.5))

ax.tick_params(axis='both', which='both', length=3, width=0.7,
               color=spine_color, pad=5, labelsize=9, labelcolor='#334155')

ax.set_xlabel('需求波动指数 σ（无量纲）', fontsize=10, color='#1e293b', labelpad=7)
ax.set_ylabel('归一化配送总成本（基准=1.0）', fontsize=10, color='#1e293b', labelpad=7)

ax.grid(True, which='major', linestyle='--', linewidth=0.55,
        color='#94a3b8', alpha=0.28, zorder=0)
ax.set_axisbelow(True)

# Frameless legend
leg = ax.legend(loc='upper left', frameon=False, numpoints=1,
                handlelength=1.9, labelspacing=0.5,
                borderaxespad=0.4, fontsize=9.2)
for t in leg.get_texts():
    t.set_color('#1e293b')

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')