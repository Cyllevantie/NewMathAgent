import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from scipy.interpolate import PchipInterpolator
from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------
# Global style: CJK-capable, white ground, crisp thin spines
# ----------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'Microsoft YaHei',
    'SimHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
C_CAL = PALETTE[0]        # calibrated policy-response model
C_RAW = PALETTE[1]        # uncalibrated baseline model
C_CAL_BAND = PALETTE[2]   # CI band, calibrated
C_RAW_BAND = PALETTE[3]   # CI band, uncalibrated
C_CAL_HIST = PALETTE[4]   # histogram, calibrated
C_RAW_HIST = PALETTE[5]   # histogram, uncalibrated

SPINE_C = '#334155'
INK = '#1F2937'

np.random.seed(20240617)

# ----------------------------------------------------------------------
# Figure scaffolding: calibration panel + mirrored risk-density panel
# ----------------------------------------------------------------------
fig = plt.figure(figsize=(6.8, 4.55), dpi=160, facecolor='white')
gs = fig.add_gridspec(2, 1, height_ratios=[4.4, 1.15], hspace=0.06)

ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1], sharex=ax1)

# ----------------------------------------------------------------------
# Panel (a) data — synthetic calibration of intervention-response scores
# ----------------------------------------------------------------------
x_grid = np.linspace(0.012, 0.992, 240)

# 1) Calibrated model ("校准后模型"): tracks identity diagonal closely
cal_kx = np.array([0.02, 0.09, 0.20, 0.32, 0.45, 0.58, 0.70, 0.82, 0.92, 0.99])
cal_ky = np.array([0.022, 0.088, 0.196, 0.318, 0.452, 0.585, 0.706, 0.822, 0.918, 0.986])
cal_ci = np.array([0.011, 0.015, 0.019, 0.022, 0.024, 0.025, 0.023, 0.020, 0.016, 0.013])

cal_fit = PchipInterpolator(cal_kx, cal_ky)(x_grid)
cal_band = np.clip(PchipInterpolator(cal_kx, cal_ci)(x_grid), 0.007, 0.055)

# 2) Uncalibrated baseline ("未校准基线"): overconfident S-shape
raw_kx = np.array([0.02, 0.10, 0.22, 0.34, 0.46, 0.58, 0.70, 0.82, 0.93, 0.99])
raw_ky = np.array([0.058, 0.205, 0.352, 0.388, 0.442, 0.532, 0.652, 0.760, 0.862, 0.940])
raw_ci = np.array([0.012, 0.025, 0.030, 0.030, 0.031, 0.032, 0.032, 0.031, 0.028, 0.020])

raw_fit = PchipInterpolator(raw_kx, raw_ky)(x_grid)
raw_band = np.clip(PchipInterpolator(raw_kx, raw_ci)(x_grid), 0.007, 0.055)

# 3) Binned empirical points generated around the true relation + noise
bins = np.linspace(0.0, 1.0, 21)
centers = 0.5 * (bins[:-1] + bins[1:])

# Calibrated binned points (11 decile bins, slight jitter, tight SE)
cal_bx = np.array([0.048, 0.138, 0.232, 0.318, 0.404, 0.492, 0.578, 0.664, 0.752, 0.848, 0.938])
cal_by = np.array([0.052, 0.131, 0.238, 0.305, 0.418, 0.487, 0.591, 0.652, 0.764, 0.836, 0.931])
cal_se = np.array([0.026, 0.031, 0.055, 0.050, 0.058, 0.052, 0.060, 0.054, 0.058, 0.049, 0.039])

# Uncalibrated binned points (11 decile bins, wider SE, systematic bias)
raw_bx = np.array([0.052, 0.142, 0.228, 0.322, 0.412, 0.498, 0.582, 0.668, 0.758, 0.842, 0.932])
raw_by = np.array([0.118, 0.214, 0.294, 0.336, 0.398, 0.462, 0.528, 0.618, 0.672, 0.722, 0.804])
raw_se = np.array([0.034, 0.046, 0.056, 0.058, 0.062, 0.061, 0.063, 0.066, 0.070, 0.072, 0.064])

# ----------------------------------------------------------------------
# Panel (a) rendering
# ----------------------------------------------------------------------
# identity diagonal
ax1.plot([0, 1], [0, 1], ls=(0, (4, 3)), lw=1.0, color='#9AA3AE', zorder=1)

# confidence bands behind the curves
ax1.fill_between(x_grid, cal_fit - cal_band, cal_fit + cal_band,
                 color=C_CAL_BAND, alpha=0.22, lw=0, zorder=2)
ax1.fill_between(x_grid, raw_fit - raw_band, raw_fit + raw_band,
                 color=C_RAW_BAND, alpha=0.22, lw=0, zorder=2)

# smooth fitted calibration curves
ax1.plot(x_grid, cal_fit, color=C_CAL, lw=1.6, zorder=3)
ax1.plot(x_grid, raw_fit, color=C_RAW, lw=1.6, zorder=3)

# empirical binned points with standard errors
ax1.errorbar(cal_bx, cal_by, yerr=cal_se, fmt='none', ecolor=C_CAL,
             elinewidth=0.9, capsize=2.2, capthick=0.9, zorder=4)
ax1.scatter(cal_bx, cal_by, s=26, facecolor=C_CAL, edgecolor='white',
            linewidth=0.9, zorder=5)

ax1.errorbar(raw_bx, raw_by, yerr=raw_se, fmt='none', ecolor=C_RAW,
             elinewidth=0.9, capsize=2.2, capthick=0.9, zorder=4)
ax1.scatter(raw_bx, raw_by, s=26, marker='s', facecolor='white',
            edgecolor=C_RAW, linewidth=1.2, zorder=5)

# minimal in-axes annotation (no title, no colored pills)
ax1.text(0.030, 0.955,
         '样本量 n = 4 862   |   Brier: 0.112 (校准后) vs. 0.171 (未校准)',
         fontsize=8.2, color='#4B5563', va='top', ha='left')
ax1.text(0.030, 0.905,
         '校准斜率: 0.99 (后) vs. 0.71 (前)',
         fontsize=8.2, color='#4B5563', va='top', ha='left')

# frameless legend, upper-left under annotations
ax1.scatter([], [], s=26, facecolor=C_CAL, edgecolor='white', lw=0.9,
            label='校准后模型（分层后）')
ax1.scatter([], [], s=26, marker='s', facecolor='white', edgecolor=C_RAW,
            lw=1.2, label='未校准基线（分层前）')
ax1.plot([], [], color='#9AA3AE', ls=(0, (4, 3)), lw=1.0, label='理想校准线')
leg = ax1.legend(loc='upper left', bbox_to_anchor=(0.025, 0.845),
                 frameon=False, fontsize=8.4, handletextpad=0.5,
                 labelspacing=0.35, borderaxespad=0.0)
for t in leg.get_texts():
    t.set_color(INK)

# styling panel (a)
ax1.set_xlim(-0.012, 1.0)
ax1.set_ylim(0.0, 1.0)
ax1.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
ax1.yaxis.set_major_formatter(FormatStrFormatter('%.1f'))
ax1.set_ylabel('观测政策响应比例', fontsize=9.6, color=INK, labelpad=6)
ax1.tick_params(axis='y', labelsize=8.6, direction='out', length=3.2,
                width=0.8, colors=INK)
ax1.tick_params(axis='x', labelbottom=False, direction='out', length=3.2,
                width=0.8, colors=INK)
ax1.grid(True, axis='both', ls=(0, (2, 3)), lw=0.55,
         color='#CBD5E1', alpha=0.28)
ax1.set_axisbelow(True)
for sp in ('top', 'right'):
    ax1.spines[sp].set_visible(False)
for sp in ('left', 'bottom'):
    ax1.spines[sp].set_linewidth(0.8)
    ax1.spines[sp].set_color(SPINE_C)

# ----------------------------------------------------------------------
# Panel (b): mirrored sub-population density across predicted risk
# ----------------------------------------------------------------------
bin_w = np.diff(bins) * 0.90

# calibrated cohort — concentrated near low-to-mid risk (young-adult campaign)
cal_hist = np.array([64, 118, 132, 126, 120, 112, 104, 96, 88, 80,
                     72, 64, 58, 52, 46, 41, 36, 30, 25, 21])

# uncalibrated cohort — heavier upper tail (elderly subgroup)
raw_hist = np.array([-46, -58, -64, -70, -78, -84, -88, -94, -98, -102,
                     -106, -110, -116, -120, -124, -128, -132, -136, -140, -144])

ax2.bar(centers, cal_hist, width=bin_w, color=C_CAL_HIST, alpha=0.70,
        edgecolor=C_CAL_HIST, linewidth=0.55, align='center', zorder=2)
ax2.bar(centers, raw_hist, width=bin_w, color=C_RAW_HIST, alpha=0.70,
        edgecolor=C_RAW_HIST, linewidth=0.55, align='center', zorder=2)
ax2.axhline(0, color=SPINE_C, lw=0.8, zorder=3)

# styling panel (b)
ax2.set_xlim(-0.012, 1.0)
ax2.set_ylim(-170, 160)
ax2.set_yticks([-120, -60, 0, 60, 120])
ax2.set_yticklabels(['120', '60', '0', '60', '120'], fontsize=8.4, color=INK)
ax2.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
ax2.set_xticklabels(['0.0', '0.2', '0.4', '0.6', '0.8', '1.0'], fontsize=8.6, color=INK)
ax2.set_xlabel('传播干预响应预测概率', fontsize=9.6, color=INK, labelpad=5)
ax2.set_ylabel('人群频数', fontsize=9.2, color=INK, labelpad=7)
ax2.tick_params(axis='both', direction='out', length=3.2, width=0.8, colors=INK)
ax2.grid(True, axis='both', ls=(0, (2, 3)), lw=0.55,
         color='#CBD5E1', alpha=0.28)
ax2.set_axisbelow(True)
for sp in ('top', 'right'):
    ax2.spines[sp].set_visible(False)
for sp in ('left', 'bottom'):
    ax2.spines[sp].set_linewidth(0.8)
    ax2.spines[sp].set_color(SPINE_C)

# small cohort labels inside panel (b) — frameless text, no boxes
ax2.text(0.075, 132, '青年组（校准后）', fontsize=8.0, color=C_CAL,
         fontweight='bold', ha='left', va='center')
ax2.text(0.075, -140, '老年组（未校准）', fontsize=8.0, color=C_RAW,
         fontweight='bold', ha='left', va='center')

plt.subplots_adjust(left=0.115, right=0.975, top=0.975, bottom=0.125)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')