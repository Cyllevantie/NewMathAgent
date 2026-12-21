import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter1d
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------
# Deterministic synthetic dataset: Li-ion battery cycling
#     Capacity retention & thermal runaway onset temperature
# ---------------------------------------------------------------
np.random.seed(20240617)

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'WenQuanYi Micro Hei', 'PingFang SC', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

# Cycle axis -----------------------------------------------------
cycles = np.linspace(0, 1200, 360)

# --- Group A: 高镍正极 (Ni-rich NCM811) -------------------------
t_a = np.array([0, 60, 140, 230, 320, 420, 520, 610, 700, 790,
                870, 950, 1030, 1100, 1150, 1200])
y_a = np.array([100.0, 99.4, 98.1, 96.3, 94.6, 91.8, 88.2, 84.5, 80.1,
                74.8, 68.9, 62.0, 53.6, 44.2, 36.5, 28.0])
mean_a = np.interp(cycles, t_a, y_a)
mean_a += gaussian_filter1d(np.random.normal(0, 0.85, cycles.size), sigma=2.6)

# --- Group B: 磷酸铁锂 (LFP) ------------------------------------
t_b = np.array([0, 90, 190, 300, 410, 520, 630, 740, 840, 930,
                1010, 1080, 1140, 1200])
y_b = np.array([100.0, 99.7, 99.1, 98.2, 97.0, 95.6, 93.8, 91.4, 88.6,
                85.0, 80.8, 76.0, 70.5, 63.2])
mean_b = np.interp(cycles, t_b, y_b)
mean_b += gaussian_filter1d(np.random.normal(0, 0.80, cycles.size), sigma=2.6)

# --- Group C: 钛酸锂 (LTO) -------------------------------------
t_c = np.array([0, 150, 320, 500, 680, 850, 1000, 1120, 1200])
y_c = np.array([100.0, 99.8, 99.3, 98.4, 97.1, 95.0, 92.0, 88.4, 84.9])
mean_c = np.interp(cycles, t_c, y_c)
mean_c += gaussian_filter1d(np.random.normal(0, 0.70, cycles.size), sigma=2.6)

# SEM bands (grow modestly with cycling) -------------------------
def sem_band(base, growth, cycles, rng_scale, lo, hi):
    s = base + growth * (cycles / cycles.max())
    s = s + 0.25 * gaussian_filter1d(
        np.random.normal(0, rng_scale, cycles.size), sigma=5)
    return np.clip(s, lo, hi)

sem_a = sem_band(0.55, 1.45, cycles, 0.30, 0.40, 2.30)
sem_b = sem_band(0.45, 1.15, cycles, 0.26, 0.32, 1.95)
sem_c = sem_band(0.40, 0.95, cycles, 0.22, 0.30, 1.70)

# ---------------------------------------------------------------
# Figure
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.9, 4.35), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')
ax.set_axisbelow(True)

series = [
    (cycles, mean_a, sem_a, PALETTE[0], '高镍 NCM811'),
    (cycles, mean_b, sem_b, PALETTE[1], '磷酸铁锂 LFP'),
    (cycles, mean_c, sem_c, PALETTE[2], '钛酸锂 LTO'),
]

for i, (x, mu, se, col, _label) in enumerate(series):
    ax.fill_between(
        x, mu - se, mu + se,
        color=col, alpha=0.20, edgecolor='none',
        linewidth=0.0, zorder=2 + i
    )
    ax.plot(x, mu, color=col, linewidth=1.75,
            solid_capstyle='round', zorder=6 + i)

# Subtle grid ----------------------------------------------------
ax.grid(True, which='major', axis='both',
        linestyle=(0, (3.2, 3.2)), linewidth=0.65,
        color='#9AA5B1', alpha=0.28, zorder=0)

# Reference lines (EOL 80% capacity threshold) -------------------
ax.axhline(80.0, color='#64748B', linestyle=(0, (5.5, 4.0)),
           linewidth=1.05, zorder=4)
ax.annotate('EOL 80% 阈值', xy=(1195, 80.6),
            ha='right', va='bottom',
            fontsize=8.6, color='#475569')

# Spines ---------------------------------------------------------
for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_linewidth(0.8)
    ax.spines[side].set_color('#334155')
ax.spines['bottom'].set_bounds(0, 1200)
ax.spines['left'].set_bounds(25, 102)

# Ticks ----------------------------------------------------------
ax.set_xlim(0, 1200)
ax.set_ylim(25, 102)
ax.set_xticks(np.arange(0, 1201, 200))
ax.set_yticks(np.arange(30, 101, 10))
ax.tick_params(axis='both', which='major',
               direction='out', length=2.8, width=0.8,
               colors='#334155', labelsize=9.2, pad=3.5)

# Axis labels ----------------------------------------------------
ax.set_xlabel('循环圈数 (cycles)', fontsize=10.2, color='#0F172A', labelpad=7)
ax.set_ylabel('容量保持率 (%)', fontsize=10.2, color='#0F172A', labelpad=6)

# Legend ---------------------------------------------------------
handles = [
    Patch(facecolor=PALETTE[0], edgecolor=PALETTE[0],
          alpha=0.55, linewidth=0.8, label='高镍 NCM811'),
    Patch(facecolor=PALETTE[1], edgecolor=PALETTE[1],
          alpha=0.55, linewidth=0.8, label='磷酸铁锂 LFP'),
    Patch(facecolor=PALETTE[2], edgecolor=PALETTE[2],
          alpha=0.55, linewidth=0.8, label='钛酸锂 LTO'),
    Line2D([0], [0], color='#64748B', linestyle=(0, (5.5, 4.0)),
           linewidth=1.05, label='EOL 80% 阈值'),
]
leg = ax.legend(
    handles=handles,
    loc='lower left',
    bbox_to_anchor=(0.015, 0.02),
    frameon=False,
    fontsize=8.9,
    handlelength=1.75,
    handleheight=0.85,
    labelspacing=0.42,
    handletextpad=0.62,
    borderaxespad=0.2
)
for text in leg.get_texts():
    text.set_color('#1E293B')

# Error-band note -------------------------------------------------
ax.annotate('阴影：±SEM (n = 5)', xy=(0.985, 0.965),
            xycoords='axes fraction',
            ha='right', va='top',
            fontsize=8.4, color='#64748B')

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')