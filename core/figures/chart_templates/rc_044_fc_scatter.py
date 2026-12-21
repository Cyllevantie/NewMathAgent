import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

# =============================================================================
# Reproducible synthetic dataset: Li-ion battery cycling lifetime & thermal
# stability descriptor modeling (dual-campaign fold-change comparison).
# =============================================================================
np.random.seed(20240517)

plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei',
    'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

# -------------------------------------------------------------------------
# Group 1 — Concurrent promotion (保寿命增稳, 双重正向)  [PALETTE[0]]
# -------------------------------------------------------------------------
g_both_up = np.random.multivariate_normal(
    mean=[1.62, 1.78],
    cov=[[0.30, 0.22], [0.22, 0.28]],
    size=280
)
m = ((g_both_up[:, 0] > 0.30) & (g_both_up[:, 0] < 2.95) &
     (g_both_up[:, 1] > 0.30) & (g_both_up[:, 1] < 3.45))
both_up = g_both_up[m][:170]
both_up = np.vstack([
    both_up,
    np.array([
        [2.58, 4.92],   # 特征位点 A — 最长循环
        [2.96, 2.74],   # 特征位点 B
        [2.42, 2.10],
        [1.08, 3.62],
        [2.22, 3.05],
    ])
])

# -------------------------------------------------------------------------
# Group 2 — Single-side promotion (单侧正向)          [PALETTE[1]]
# -------------------------------------------------------------------------
s_up_a = np.random.multivariate_normal(mean=[0.42, 1.02],
                                       cov=[[0.22, 0.07], [0.07, 0.26]], size=140)
s_up_b = np.random.multivariate_normal(mean=[-0.18, 0.52],
                                       cov=[[0.10, 0.03], [0.03, 0.12]], size=60)
single_up = np.vstack([s_up_a, s_up_b])
m2 = ((single_up[:, 0] > -0.80) & (single_up[:, 0] < 2.00) &
      (single_up[:, 1] > 0.12) & (single_up[:, 1] < 2.85) &
      (((single_up[:, 0] - 1.65) ** 2 / 0.80 +
        (single_up[:, 1] - 1.80) ** 2 / 0.80) > 0.85))
single_up = single_up[m2][:110]
single_up = np.vstack([single_up,
                       np.array([[0.15, 2.62], [-0.32, 1.95],
                                 [1.72, 0.95], [0.08, 2.18]])])

# -------------------------------------------------------------------------
# Group 3 — Concurrent suppression (失稳衰减, 双重负向)  [PALETTE[2]]
# -------------------------------------------------------------------------
g_both_dn = np.random.multivariate_normal(
    mean=[-1.48, -1.66],
    cov=[[0.28, 0.22], [0.22, 0.30]],
    size=270
)
m3 = ((g_both_dn[:, 0] > -2.80) & (g_both_dn[:, 0] < -0.22) &
      (g_both_dn[:, 1] > -3.15) & (g_both_dn[:, 1] < -0.22))
both_dn = g_both_dn[m3][:180]
both_dn = np.vstack([
    both_dn,
    np.array([
        [-2.52, -3.25],
        [-2.10, -3.95],
        [-2.74, -4.42],  # 特征位点 C
        [-2.30, -4.68],  # 特征位点 D
        [-2.46, -2.72],
    ])
])

# -------------------------------------------------------------------------
# Group 4 — Single-side suppression (单侧负向)        [PALETTE[3]]
# -------------------------------------------------------------------------
s_dn_a = np.random.multivariate_normal(mean=[-0.60, -1.25],
                                       cov=[[0.18, 0.05], [0.05, 0.24]], size=95)
s_dn_b = np.random.multivariate_normal(mean=[0.22, -0.80],
                                       cov=[[0.15, 0.02], [0.02, 0.18]], size=75)
s_dn_c = np.random.multivariate_normal(mean=[-0.88, -0.32],
                                       cov=[[0.10, 0.02], [0.02, 0.10]], size=45)
single_dn = np.vstack([s_dn_a, s_dn_b, s_dn_c])
m4 = ((single_dn[:, 0] > -2.00) & (single_dn[:, 0] < 1.05) &
      (single_dn[:, 1] > -2.95) & (single_dn[:, 1] < -0.05) &
      (((single_dn[:, 0] + 1.48) ** 2 / 0.80 +
        (single_dn[:, 1] + 1.66) ** 2 / 0.80) > 0.80))
single_dn = single_dn[m4][:105]

# -------------------------------------------------------------------------
# Group 5 — Not significant (无显著变化)             [PALETTE[4]]
# -------------------------------------------------------------------------
ns_raw = np.random.multivariate_normal(mean=[-0.04, -0.04],
                                       cov=[[0.18, 0.09], [0.09, 0.18]], size=240)
m5 = ((np.abs(ns_raw[:, 0]) < 1.18) & (np.abs(ns_raw[:, 1]) < 1.18) &
      (np.abs(ns_raw[:, 0] + ns_raw[:, 1]) < 1.50))
not_sig = ns_raw[m5][:150]

# =============================================================================
# Figure
# =============================================================================
fig, ax = plt.subplots(figsize=(7.0, 5.6))
ax.set_facecolor('#FFFFFF')
fig.patch.set_facecolor('#FFFFFF')
ax.set_box_aspect(1)

# Reference axes & parity line
ax.axhline(0, color='#475569', lw=0.9, zorder=1)
ax.axvline(0, color='#475569', lw=0.9, zorder=1)
ax.plot([-6.5, 6.5], [-6.5, 6.5], ls='--', lw=0.9,
        color='#64748B', dashes=(4, 3), zorder=1)

# Subtle background grid
ax.grid(True, ls='--', lw=0.5, color='#CBD5E1', alpha=0.28, zorder=0)
ax.set_axisbelow(True)

# Scatter layers (logical z-order)
ax.scatter(not_sig[:, 0], not_sig[:, 1],
           s=22, facecolor='#F1F5F9', edgecolor='#94A3B8',
           linewidth=0.5, alpha=0.90,
           label='无显著变化', zorder=2)
ax.scatter(single_up[:, 0], single_up[:, 1],
           s=36, facecolor=PALETTE[1], edgecolor=PALETTE[1],
           linewidth=0.4, alpha=0.70,
           label='单侧正向（寿命或热稳）', zorder=3)
ax.scatter(single_dn[:, 0], single_dn[:, 1],
           s=36, facecolor=PALETTE[3], edgecolor=PALETTE[3],
           linewidth=0.4, alpha=0.70,
           label='单侧负向（寿命或热稳）', zorder=3)
ax.scatter(both_up[:, 0], both_up[:, 1],
           s=38, facecolor=PALETTE[0], edgecolor=PALETTE[0],
           linewidth=0.4, alpha=0.92,
           label='双重正向（增寿增稳）', zorder=4)
ax.scatter(both_dn[:, 0], both_dn[:, 1],
           s=38, facecolor=PALETTE[2], edgecolor=PALETTE[2],
           linewidth=0.4, alpha=0.92,
           label='双重负向（减寿失稳）', zorder=4)

# -------------------------------------------------------------------------
# Feature annotations (thin leader lines, minimalist typography)
# -------------------------------------------------------------------------
ann_kw = dict(fontsize=8.5, color='#1E293B', ha='left', va='center')
arr_kw = dict(arrowstyle='-', color='#94A3B8', lw=0.6,
              shrinkA=2, shrinkB=2)

ax.text(2.65, 5.32, '位点 A', **ann_kw)

ax.annotate('位点 B', xy=(2.96, 2.74), xytext=(3.75, 3.72),
            **ann_kw, arrowprops=arr_kw)
ax.annotate('位点 E', xy=(2.42, 2.10), xytext=(3.55, 2.55),
            **ann_kw, arrowprops=arr_kw)
ax.annotate('位点 F', xy=(1.08, 3.62), xytext=(0.90, 4.62),
            **ann_kw, arrowprops=arr_kw)

ax.annotate('位点 C', xy=(-2.74, -4.42), xytext=(-4.30, -5.20),
            **ann_kw, arrowprops=arr_kw)
ax.annotate('位点 D', xy=(-2.30, -4.68), xytext=(-1.85, -5.22),
            **ann_kw, arrowprops=arr_kw)
ax.annotate('位点 G', xy=(-2.52, -3.25), xytext=(-4.28, -3.55),
            **ann_kw, arrowprops=arr_kw)
ax.annotate('位点 H', xy=(-2.46, -2.72), xytext=(-4.20, -2.42),
            **ann_kw, arrowprops=arr_kw)

# -------------------------------------------------------------------------
# Axes styling
# -------------------------------------------------------------------------
ax.set_xlim(-6.0, 6.0)
ax.set_ylim(-6.0, 6.0)
ax.set_xticks(np.arange(-6, 7, 2))
ax.set_yticks(np.arange(-6, 7, 2))

ax.set_xlabel('工况 A：常温循环 vs 基准 (log$_2$FC)', fontsize=10,
              color='#1E293B', labelpad=6)
ax.set_ylabel('工况 B：高温存储 vs 基准 (log$_2$FC)', fontsize=10,
              color='#1E293B', labelpad=6)

ax.tick_params(axis='both', which='major', direction='in',
               length=3.5, width=0.7, colors='#334155',
               labelsize=9, pad=4)
for sp_name, sp in ax.spines.items():
    sp.set_visible(True if sp_name in ('left', 'bottom') else False)
    sp.set_edgecolor('#334155')
    sp.set_linewidth(0.8)

# Frameless legend, ordered by biological priority
handles, labels = ax.get_legend_handles_labels()
order = [3, 0, 2, 1, 4]
leg = ax.legend(
    [handles[i] for i in order], [labels[i] for i in order],
    loc='lower right', bbox_to_anchor=(0.985, 0.015),
    frameon=False, fontsize=8.5, handletextpad=0.25,
    labelspacing=0.45, markerscale=1.10, borderaxespad=0.0
)
for txt in leg.get_texts():
    txt.set_color('#1E293B')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')
plt.close(fig)