import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from core.figures.plot_utils import get_palette

# --- Fonts: CJK-safe sans-serif stack ---
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei',
    'WenQuanYi Zen Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

# --- Palette (live integration) ---
PALETTE = get_palette('auto')

# --- Deterministic RNG ---
rng = np.random.default_rng(2024)

# --- Synthetic hyperparameter sensitivity data ---
# Domain: 港口集装箱装卸效率与拥堵分布 (Port container handling efficiency & congestion)
configs = [
    {
        'tag': '(a) 岸桥台数',
        'xlabel': '并发岸桥数量 (台)',
        'xticks': ['4', '6', '8', '10', '12'],
        'mean': np.array([38.6, 44.2, 49.7, 48.1, 43.4]),
        'std':  np.array([1.85, 1.30, 0.95, 1.15, 1.60]),
        'opt_band': (1.55, 2.55),
        'peak_i': 2,
        'peak_txt': '49.7',
        'color': PALETTE[0],
        'show_y': True,
    },
    {
        'tag': '(b) 集卡到达间隔',
        'xlabel': '到达间隔 (分钟, 对数刻度)',
        'xticks': ['1.0', '2.0', '4.0', '8.0', '16.0'],
        'mean': np.array([41.3, 46.8, 50.1, 49.4, 45.9]),
        'std':  np.array([1.70, 1.20, 0.85, 1.05, 1.45]),
        'opt_band': (1.60, 2.50),
        'peak_i': 2,
        'peak_txt': '50.1',
        'color': PALETTE[1],
        'show_y': False,
    },
    {
        'tag': '(c) 堆场缓冲容量',
        'xlabel': '缓冲容量 (标准箱 TEU, ×10³)',
        'xticks': ['0.5', '1.0', '2.0', '4.0', '8.0'],
        'mean': np.array([40.5, 45.6, 49.3, 49.0, 46.2]),
        'std':  np.array([1.55, 1.25, 0.90, 1.00, 1.35]),
        'opt_band': (1.55, 2.60),
        'peak_i': 2,
        'peak_txt': '49.3',
        'color': PALETTE[2],
        'show_y': True,
    },
    {
        'tag': '(d) 拥堵惩罚权重',
        'xlabel': '拥堵权重系数',
        'xticks': ['0.05', '0.10', '0.20', '0.40', '0.80'],
        'mean': np.array([42.0, 47.1, 49.6, 48.3, 44.7]),
        'std':  np.array([1.65, 1.10, 0.88, 1.05, 1.50]),
        'opt_band': (1.60, 2.45),
        'peak_i': 2,
        'peak_txt': '49.6',
        'color': PALETTE[3],
        'show_y': False,
    },
]

# --- Figure & axes ---
fig, axes = plt.subplots(2, 2, figsize=(7.0, 4.5))
axes = axes.ravel()

for ax, cfg in zip(axes, configs):
    x = np.arange(5)
    y = cfg['mean']
    err = cfg['std']
    c = cfg['color']

    # Optimal region shading (light, behind data)
    ax.axvspan(cfg['opt_band'][0], cfg['opt_band'][1],
               color=c, alpha=0.09, lw=0, zorder=0)

    # Replicate trial scatter (small, translucent)
    for xi, yi, ei in zip(x, y, err):
        reps = np.clip(rng.normal(yi, ei * 0.40, 5), yi - 1.15 * ei, yi + 1.15 * ei)
        ax.scatter(np.full(5, xi), reps, s=9, color=c, alpha=0.32,
                   edgecolors='none', zorder=2)

    # Error bars
    ax.errorbar(x, y, yerr=err, fmt='none',
                ecolor=c, elinewidth=1.1, capsize=2.8, capthick=1.1,
                alpha=0.85, zorder=3)

    # Trend line + markers
    ax.plot(x, y, '-', color=c, linewidth=1.7, zorder=4)
    ax.plot(x, y, 'o', color='white', markersize=6.8,
            markerfacecolor=c, markeredgecolor='#1f2937',
            markeredgewidth=0.9, zorder=5)

    # Peak annotation (subtle arrow, no KPI box)
    pi = cfg['peak_i']
    ax.annotate(
        cfg['peak_txt'],
        xy=(x[pi], y[pi] + err[pi] + 0.15),
        xytext=(x[pi], y[pi] + err[pi] + 2.4),
        ha='center', va='bottom', fontsize=9.2, color='#1f2937',
        arrowprops=dict(arrowstyle='-', lw=0.7, color='#64748b'),
        zorder=6,
    )

    # Panel label (top-left, bold, left aligned)
    ax.text(-0.02, 1.02, cfg['tag'], transform=ax.transAxes,
            ha='left', va='bottom', fontsize=9.8, fontweight='bold',
            color='#1f2937')

    # Limits & ticks
    ax.set_xlim(-0.40, 4.40)
    ax.set_ylim(36.5, 54.5)
    ax.set_xticks(x)
    ax.set_xticklabels(cfg['xticks'], fontsize=8.8, color='#334155')
    ax.set_yticks([38, 42, 46, 50, 54])
    ax.yaxis.set_major_formatter(FormatStrFormatter('%d'))
    if cfg['show_y']:
        ax.tick_params(axis='y', labelsize=8.8, labelcolor='#334155')
        ax.set_ylabel('装卸效率 (TEU/h)', fontsize=9.4, color='#1f2937', labelpad=4)
    else:
        ax.set_yticklabels([])

    ax.set_xlabel(cfg['xlabel'], fontsize=9.4, color='#1f2937', labelpad=4)

    # Subtle grid (dashed, behind data)
    ax.grid(True, which='major', linestyle='--', linewidth=0.55,
            color='#94a3b8', alpha=0.30, zorder=0)
    ax.set_axisbelow(True)

    # Spines & ticks — top-journal style
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color('#334155')
        ax.spines[sp].set_linewidth(0.8)
    ax.tick_params(axis='both', which='major', direction='out',
                   length=3.0, width=0.8, color='#334155', pad=3)

# Shared frameless legend indicating shaded optimal region
from matplotlib.patches import Patch
legend_handles = [
    Patch(facecolor=PALETTE[0], alpha=0.15, edgecolor='none',
          label='推荐超参数区间'),
]
fig.legend(handles=legend_handles, loc='lower center', ncol=1,
           frameon=False, fontsize=9.0,
           bbox_to_anchor=(0.5, -0.015))

plt.subplots_adjust(left=0.09, right=0.98, bottom=0.15, top=0.93,
                    wspace=0.16, hspace=0.42)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')