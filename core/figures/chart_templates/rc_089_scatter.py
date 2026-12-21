import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')
np.random.seed(2025)

# ---------------- Synthetic data ----------------
# Two scheduling policies evaluated on the same set of jobs:
# x-axis: baseline (heuristic) makespan deviation  [%]
# y-axis: proposed (RL) makespan deviation         [%]
n_jobs = 96
base_dev = np.random.normal(4.0, 3.2, n_jobs)
rl_dev = base_dev * 0.62 + np.random.normal(0.4, 1.4, n_jobs)
base_dev = np.clip(base_dev, -6.0, 14.0)
rl_dev = np.clip(rl_dev, -6.0, 14.0)
diff = rl_dev - base_dev  # along perpendicular to diagonal

# ---------------- Layout ----------------
fig = plt.figure(figsize=(7.0, 4.6), facecolor='white')
fig.patch.set_facecolor('#FFFFFF')

ax = fig.add_axes([0.10, 0.14, 0.60, 0.78])
ax.set_facecolor('#FFFFFF')

lim_lo, lim_hi = -6.5, 14.5
ax.set_xlim(lim_lo, lim_hi)
ax.set_ylim(lim_lo, lim_hi)
ax.set_aspect('equal')

# Spines
for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color('#334155')
    ax.spines[side].set_linewidth(0.8)

ax.tick_params(axis='both', which='both', length=3.5, width=0.8,
               colors='#334155', labelsize=9, direction='out', pad=4)

# Grid
ax.set_axisbelow(True)
ax.grid(True, linestyle=(0, (3, 3)), linewidth=0.6,
        color='#94A3B8', alpha=0.28)

# Reference lines
zero_ref = 1.5
ax.axhline(zero_ref, color='#64748B', linestyle=(0, (4, 3)),
           linewidth=0.9, zorder=1)
ax.axvline(zero_ref, color='#64748B', linestyle=(0, (4, 3)),
           linewidth=0.9, zorder=1)
ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], color='#64748B',
        linestyle=(0, (5, 3)), linewidth=0.9, zorder=1)

# Scatter: cohort split (high-priority jobs vs. normal)
mask_hi = np.random.rand(n_jobs) > 0.78
ax.scatter(base_dev[~mask_hi], rl_dev[~mask_hi],
           marker='o', s=34, facecolors='none',
           edgecolors=PALETTE[0], linewidths=1.1, zorder=3,
           label='常规批次作业')
ax.scatter(base_dev[mask_hi], rl_dev[mask_hi],
           marker='^', s=44, facecolors=PALETTE[1],
           edgecolors=PALETTE[1], linewidths=1.0, zorder=3,
           label='高优先级插单')

# Axis labels
ax.set_xlabel('启发式基准 — 完工时间偏差 (%)', fontsize=10.5,
              color='#1E293B', labelpad=7)
ax.set_ylabel('强化学习策略 — 完工时间偏差 (%)', fontsize=10.5,
              color='#1E293B', labelpad=7)

# Frameless legend
leg = ax.legend(loc='upper left', frameon=False, fontsize=8.5,
                handletextpad=0.4, borderaxespad=0.4, labelspacing=0.35)
for txt in leg.get_texts():
    txt.set_color('#1E293B')

# ---------------- Rotated difference histogram ----------------
# Positioned in lower-right corner, rotated along the diagonal
inset = fig.add_axes([0.63, 0.08, 0.34, 0.42])
inset.set_facecolor('#FFFFFF')
inset.axis('off')

# Inset coordinate frame: x' along diagonal (1,1)/√2, y' perpendicular (−1,1)/√2
theta = np.radians(45.0)
R = np.array([[np.cos(theta), -np.sin(theta)],
              [np.sin(theta),  np.cos(theta)]])

# Histogram of differences
bins = np.linspace(-9.0, 4.0, 15)
counts, edges = np.histogram(diff, bins=bins)
centers = 0.5 * (edges[:-1] + edges[1:])
widths = edges[1:] - edges[:-1]
max_c = counts.max() if counts.max() > 0 else 1

# Scale into inset units
base_half = 0.62
h_scale = 0.55
for c, w, k in zip(centers, widths, counts):
    if k == 0:
        continue
    xc = c / 6.5 * base_half
    ws = (w / 6.5) * base_half
    hs = (k / max_c) * h_scale
    corners_rot = np.array([
        [xc - ws / 2, 0.0],
        [xc + ws / 2, 0.0],
        [xc + ws / 2, hs],
        [xc - ws / 2, hs],
    ])
    corners = corners_rot @ R.T
    # Highlight the dominant "near-zero" difference bin
    if abs(c) < 0.8:
        fc, ec = PALETTE[1], PALETTE[1]
        alpha_f = 0.85
    else:
        fc, ec = PALETTE[0], PALETTE[0]
        alpha_f = 0.75
    poly = patches.Polygon(corners, closed=True, facecolor=fc,
                           edgecolor=ec, linewidth=0.7,
                           alpha=alpha_f, zorder=4)
    inset.add_patch(poly)

# Base axis line
pL = np.array([-base_half, 0.0]) @ R.T
pR = np.array([ base_half, 0.0]) @ R.T
inset.plot([pL[0], pR[0]], [pL[1], pR[1]],
           color='#334155', linewidth=1.0, zorder=5)

# Difference-axis ticks (along the diagonal base)
for val, lbl in [(-6, '−6'), (-3, '−3'), (0, '0'), (3, '3')]:
    xc = val / 6.5 * base_half
    pt = np.array([xc, 0.0]) @ R.T
    tv = np.array([0.0, -1.0]) @ R.T * 0.05
    inset.plot([pt[0] - tv[0], pt[0] + tv[0]],
               [pt[1] - tv[1], pt[1] + tv[1]],
               color='#334155', linewidth=0.8, zorder=5)
    lp = pt + np.array([0.0, -1.0]) @ R.T * 0.13
    inset.text(lp[0], lp[1], lbl, fontsize=8.0, color='#1E293B',
               rotation=45, ha='center', va='center', zorder=6)

# Frequency axis (perpendicular, going up-left)
fq0 = np.array([-base_half - 0.04, 0.0]) @ R.T
fq1 = np.array([-base_half - 0.04, h_scale + 0.05]) @ R.T
inset.plot([fq0[0], fq1[0]], [fq0[1], fq1[1]],
           color='#334155', linewidth=0.9, zorder=5)
for frac, lbl in [(0.0, '0'), (1.0, str(int(max_c)))]:
    pt = np.array([-base_half - 0.04, frac * h_scale]) @ R.T
    tv = np.array([1.0, 0.0]) @ R.T * 0.05
    inset.plot([pt[0] - tv[0], pt[0] + tv[0]],
               [pt[1] - tv[1], pt[1] + tv[1]],
               color='#334155', linewidth=0.8, zorder=5)
    lp = pt + np.array([1.0, 0.0]) @ R.T * 0.12
    inset.text(lp[0], lp[1], lbl, fontsize=8.0, color='#1E293B',
               rotation=45, ha='center', va='center', zorder=6)

# Inset descriptive label
lbl_pos = np.array([0.0, h_scale + 0.16]) @ R.T
inset.text(lbl_pos[0], lbl_pos[1], 'Δ 完工时间偏差分布 (%)',
           fontsize=8.2, color='#1E293B', rotation=45,
           ha='center', va='center', zorder=6)

inset.set_xlim(-1.35, 1.35)
inset.set_ylim(-1.25, 1.55)
inset.set_aspect('equal')

# Small annotation for median shift near the population (top-right of main axes)
med_diff = float(np.median(diff))
ax.text(0.98, 0.04, f'Δ中位数 = {med_diff:+.2f} %',
        transform=ax.transAxes, fontsize=8.5, color='#334155',
        ha='right', va='bottom')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')