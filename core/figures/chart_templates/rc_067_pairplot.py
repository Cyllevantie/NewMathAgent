import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from scipy.stats import gaussian_kde
from scipy.ndimage import gaussian_filter

from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------
# Deterministic seed
# ---------------------------------------------------------------
np.random.seed(20240517)

# CJK-safe fonts
plt.rcParams['font.sans-serif'] = [
    'DejaVu Sans', 'Arial', 'SimHei', 'WenQuanYi Micro Hei',
    'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC'
]
plt.rcParams['axes.unicode_minus'] = False

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Domain variables: high-speed railway operations diagnostics
# ---------------------------------------------------------------
var_labels = [
    '日均客流\n(万人)',
    '列车\n发车密度',
    '平均\n旅行速度',
    '区间\n准点率',
    '高峰时段\n拥挤度',
    '设备\n故障指数',
    '天气\n干扰因子'
]

# Correlation-like structure between operating indicators
# (target: moderate positive relations, one negative)
corr = np.array([
    [ 1.00,  0.71,  0.55,  0.48,  0.62, -0.21, -0.33],
    [ 0.71,  1.00,  0.60,  0.54,  0.58, -0.18, -0.29],
    [ 0.55,  0.60,  1.00,  0.66,  0.41, -0.25, -0.37],
    [ 0.48,  0.54,  0.66,  1.00,  0.35, -0.31, -0.44],
    [ 0.62,  0.58,  0.41,  0.35,  1.00, -0.12, -0.22],
    [-0.21, -0.18, -0.25, -0.31, -0.12,  1.00,  0.49],
    [-0.33, -0.29, -0.37, -0.44, -0.22,  0.49,  1.00]
])

# Synthetic multivariate sample
n_samples = 480
means = np.array([1.18, 1.24, 1.26, 1.30, 1.12, 1.05, 1.00])
stds  = np.array([0.42, 0.38, 0.36, 0.34, 0.44, 0.40, 0.38])

cov = np.outer(stds, stds) * corr
raw = np.random.multivariate_normal(means, cov, size=n_samples)
data = np.asarray(raw, dtype=float)
data = np.clip(data, -0.15, 3.05)

# ---------------------------------------------------------------
# Mono-gradient colormaps
# ---------------------------------------------------------------
# Correlation tiles: light -> deep slate teal (monochrome gradient)
corr_stops = [
    (0.00, '#f4f8f8'),
    (0.20, '#d6ecec'),
    (0.38, '#a8d5d5'),
    (0.55, '#7ab6b6'),
    (0.72, '#4c8f8f'),
    (0.88, '#246262'),
    (1.00, '#0b3b3b')
]
corr_cmap = LinearSegmentedColormap.from_list('corr_teal', corr_stops, N=256)

# Density panels: white -> teal gradient
density_stops = [
    (0.00, '#ffffff'),
    (0.14, '#eaf4f4'),
    (0.30, '#c6e4e4'),
    (0.48, '#93cdcd'),
    (0.66, '#5aadad'),
    (0.84, '#2a7e7e'),
    (1.00, '#083f3f')
]
density_cmap = LinearSegmentedColormap.from_list('density_teal', density_stops, N=256)

# ---------------------------------------------------------------
# Figure / GridSpec
# ---------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 7.0), dpi=160, facecolor='white')

left, right, bottom, top = 0.085, 0.86, 0.10, 0.97
wspace, hspace = 0.06, 0.06

gs = fig.add_gridspec(
    7, 7,
    left=left, right=right, bottom=bottom, top=top,
    wspace=wspace, hspace=hspace
)

grid_res = 36

for r in range(7):
    for c in range(7):
        ax = fig.add_subplot(gs[r, c])
        ax.set_facecolor('#FFFFFF')

        # ---------- Diagonal: variable labels ----------
        if r == c:
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.text(
                0.5, 0.5, var_labels[r],
                ha='center', va='center',
                fontsize=9.2, fontweight='bold',
                color='#1f2937', linespacing=1.15
            )
            continue

        # ---------- Upper triangle: correlation tiles ----------
        if r < c:
            val = float(corr[r, c])
            vmin, vmax = -0.50, 0.75
            frac = np.clip((val - vmin) / (vmax - vmin), 0.0, 1.0)
            fill = corr_cmap(frac)
            ax.add_patch(Rectangle((0, 0), 1, 1,
                                   facecolor=fill, edgecolor='none',
                                   transform=ax.transAxes))
            for spine in ax.spines.values():
                spine.set_visible(True)
                spine.set_color('#334155')
                spine.set_linewidth(0.8)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)

            txt_color = 'white' if frac > 0.62 else '#0f172a'
            ax.text(
                0.5, 0.5, f'{val:.2f}',
                ha='center', va='center',
                fontsize=9.6, fontweight='bold', color=txt_color
            )
            continue

        # ---------- Lower triangle: 2D density + sparse speckles ----------
        x = data[:, c]
        y = data[:, r]

        # Common limits chosen from data quantiles for consistent look
        xlim = (float(np.min(x) - 0.15), float(np.max(x) + 0.15))
        ylim = (float(np.min(y) - 0.15), float(np.max(y) + 0.15))

        gx = np.linspace(xlim[0], xlim[1], grid_res)
        gy = np.linspace(ylim[0], ylim[1], grid_res)
        XX, YY = np.meshgrid(gx, gy)
        positions = np.vstack([XX.ravel(), YY.ravel()])

        # Subsample for speed
        sub_idx = np.random.choice(len(x), size=min(400, len(x)), replace=False)
        kde = gaussian_kde(np.vstack([x[sub_idx], y[sub_idx]]))
        Z = kde(positions).reshape(grid_res, grid_res)
        Z = gaussian_filter(Z, sigma=0.85)

        Z_norm = Z / (np.max(Z) + 1e-12)
        Z_plot = np.clip(Z_norm ** 0.75, 0.0, 1.0)

        # Soft mask to pure white for very low density
        mask_thresh = 0.04
        Z_plot = np.where(
            Z_plot < mask_thresh, 0.0,
            (Z_plot - mask_thresh) / (1.0 - mask_thresh)
        )

        ax.contourf(
            XX,
            YY,
            Z_plot,
            levels=np.linspace(0.05, 1.0, 10),
            cmap=density_cmap,
            antialiased=True,
            zorder=1,
        )
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)

        # Peripheral speckles to hint at underlying sample
        H, xedges, yedges = np.histogram2d(
            x, y, bins=grid_res, range=[xlim, ylim]
        )
        H_smooth = gaussian_filter(H, sigma=1.0)
        ix = np.clip(np.digitize(x, xedges[:-1]) - 1, 0, grid_res - 1)
        iy = np.clip(np.digitize(y, yedges[:-1]) - 1, 0, grid_res - 1)
        pt_density = H_smooth[ix, iy]
        pt_density = pt_density / (np.max(pt_density) + 1e-12)

        outer_mask = pt_density < 0.16
        sparse_mask = np.random.rand(len(x)) < 0.045
        speckle_mask = outer_mask | sparse_mask

        if np.any(speckle_mask):
            ax.scatter(
                x[speckle_mask], y[speckle_mask],
                s=2.0, color='#3b8a8a', alpha=0.32,
                edgecolors='none', linewidths=0, zorder=2
            )

        # Crisp thin frame
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color('#334155')
            spine.set_linewidth(0.8)

        # ---- Outer ticks only ----
        if c == 0:
            ymin_t, ymax_t = ylim
            yticks = np.linspace(ymin_t + 0.4, ymax_t - 0.4, 3)
            ax.set_yticks(yticks)
            ax.set_yticklabels([f'{v:.1f}' for v in yticks],
                               fontsize=7.8, color='#334155')
            ax.tick_params(axis='y', direction='out',
                           length=2.2, width=0.7, pad=1.5,
                           colors='#334155')
        else:
            ax.set_yticks([])

        if r == 6:
            xmin_t, xmax_t = xlim
            xticks = np.linspace(xmin_t + 0.4, xmax_t - 0.4, 3)
            ax.set_xticks(xticks)
            ax.set_xticklabels([f'{v:.1f}' for v in xticks],
                               fontsize=7.8, color='#334155')
            ax.tick_params(axis='x', direction='out',
                           length=2.2, width=0.7, pad=1.8,
                           colors='#334155')
        else:
            ax.set_xticks([])

# ---------------------------------------------------------------
# Colorbar for correlation tiles
# ---------------------------------------------------------------
cbar_ax = fig.add_axes([0.885, 0.42, 0.028, 0.50])
norm_corr = plt.Normalize(vmin=-0.50, vmax=0.75)
sm = plt.cm.ScalarMappable(norm=norm_corr, cmap=corr_cmap)
sm.set_array([])
cb = fig.colorbar(sm, cax=cbar_ax, orientation='vertical')
cb.set_ticks([-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.75])
cb.set_ticklabels(['-0.40', '-0.20', '0.00', '0.20', '0.40', '0.60', '0.75'])
cb.ax.tick_params(labelsize=8.4, length=2.2, width=0.7, colors='#334155')
cb.outline.set_edgecolor('#334155')
cb.outline.set_linewidth(0.8)
cb.set_label('秩相关系数  ρ', fontsize=9.0, color='#1f2937', labelpad=8)

# ---------------------------------------------------------------
# Colorbar for density panels
# ---------------------------------------------------------------
den_ax = fig.add_axes([0.885, 0.10, 0.028, 0.24])
norm_den = plt.Normalize(vmin=0.0, vmax=1.0)
sm2 = plt.cm.ScalarMappable(norm=norm_den, cmap=density_cmap)
sm2.set_array([])
cb2 = fig.colorbar(sm2, cax=den_ax, orientation='vertical')
cb2.set_ticks([0.0, 0.25, 0.5, 0.75, 1.0])
cb2.set_ticklabels(['低', '', '中', '', '高'])
cb2.ax.tick_params(labelsize=8.4, length=0, width=0.7, colors='#334155')
cb2.outline.set_edgecolor('#334155')
cb2.outline.set_linewidth(0.8)
cb2.set_label('核密度等级', fontsize=8.6, color='#1f2937', labelpad=6)

# ---------------------------------------------------------------
# Subtle caption (frameless, no title)
# ---------------------------------------------------------------
fig.text(
    0.085, 0.028,
    '高速铁路客流预测与准点率诊断 · 散点矩阵与核密度（单色渐变）',
    fontsize=8.2, color='#475569', ha='left', va='center'
)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')