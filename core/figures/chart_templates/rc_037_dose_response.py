import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')
np.random.seed(7)

# ----------------------------------------------------------------------
# Synthetic data: urban microgrid storage dispatch vs. carbon reduction
#   x = storage dispatch power (MW)
#   y = net carbon reduction (tCO2 / day)
# Two operating regimes: "基准调度" (baseline) and "协同优化" (coordinated)
# ----------------------------------------------------------------------

def four_pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1.0 + (ec50 / x) ** hill)


# Baseline regime: higher EC50 (needs much more power to bend the curve)
x_base = np.array([0.35, 0.55, 0.90, 1.50, 2.40, 3.80, 6.00, 9.50, 15.0, 24.0])
y_base = np.array([0.42, 0.68, 1.05, 1.72, 2.65, 3.98, 5.62, 7.35, 8.80, 9.55])
y_base += np.random.normal(0.0, 0.14, size=y_base.size)

# Coordinated regime: lower EC50, faster saturation
x_coop = np.array([0.18, 0.30, 0.50, 0.85, 1.40, 2.30, 3.70, 5.80, 9.20, 15.0, 23.0])
y_coop = np.array([2.10, 2.85, 3.85, 5.10, 6.35, 7.45, 8.30, 8.90, 9.35, 9.62, 9.78])
y_coop += np.random.normal(0.0, 0.12, size=y_coop.size)

# Fits -----------------------------------------------------------------
p0_base = [0.4, 10.0, 3.5, 1.1]
bounds_base = ([0.0, 6.0, 0.5, 0.4], [2.0, 13.0, 12.0, 3.0])
popt_base, _ = curve_fit(four_pl, x_base, y_base, p0=p0_base,
                         bounds=bounds_base, maxfev=20000)

p0_coop = [1.5, 10.2, 0.8, 1.2]
bounds_coop = ([0.5, 7.0, 0.2, 0.4], [4.0, 13.0, 4.0, 3.0])
popt_coop, _ = curve_fit(four_pl, x_coop, y_coop, p0=p0_coop,
                         bounds=bounds_coop, maxfev=20000)

x_grid = np.logspace(np.log10(0.12), np.log10(30.0), 300)
y_fit_base = four_pl(x_grid, *popt_base)
y_fit_coop = four_pl(x_grid, *popt_coop)

# ----------------------------------------------------------------------
# Figure
# ----------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

ax.set_axisbelow(True)
ax.grid(True, which='major', linestyle='--', linewidth=0.55,
        color='#94A3B8', alpha=0.28)

# Smooth 4PL trend curves
ax.plot(x_grid, y_fit_base, color=PALETTE[0], linewidth=1.9, zorder=2,
        solid_capstyle='round')
ax.plot(x_grid, y_fit_coop, color=PALETTE[1], linewidth=1.9, zorder=2,
        solid_capstyle='round')

# Scatter points
ax.plot(x_base, y_base, 's', color=PALETTE[0], markersize=6.2,
        markeredgecolor='#1E293B', markeredgewidth=0.65, zorder=4,
        label=f"基准调度  (EC$_{{50}}$ = {popt_base[2]:.2f} MW)")
ax.plot(x_coop, y_coop, 'o', color=PALETTE[1], markersize=6.5,
        markeredgecolor='#1E293B', markeredgewidth=0.65, zorder=4,
        label=f"协同优化  (EC$_{{50}}$ = {popt_coop[2]:.2f} MW)")

# ----------------------------------------------------------------
ax.set_xscale('log')
ax.set_xlim(0.12, 30.0)
ax.set_ylim(0.0, 11.2)

ax.set_xticks([0.1, 0.3, 1.0, 3.0, 10.0, 30.0])
ax.set_xticklabels(['0.1', '0.3', '1', '3', '10', '30'])
ax.set_yticks([0, 2, 4, 6, 8, 10])
ax.set_yticklabels(['0', '2', '4', '6', '8', '10'])

ax.tick_params(axis='both', which='major', labelsize=9.5,
               length=4.0, width=0.8, color='#334155',
               labelcolor='#1E293B', direction='out')
ax.tick_params(axis='both', which='minor', length=0)
ax.minorticks_off()

ax.set_xlabel('储能调度功率 (MW) – log$_{10}$ 标度', fontsize=10.5,
              color='#0F172A', labelpad=7)
ax.set_ylabel('日净碳减排量 (tCO$_2$·d$^{-1}$)', fontsize=10.5,
              color='#0F172A', labelpad=7)

# Spines -------------------------------------------------------------
for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color('#334155')
    ax.spines[side].set_linewidth(0.8)

# Legend (frameless) --------------------------------------------------
handles, labels = ax.get_legend_handles_labels()
ax.legend([handles[0], handles[1]], [labels[0], labels[1]],
          loc='upper left', frameon=False, fontsize=9.2,
          handlelength=1.8, labelspacing=0.55,
          borderaxespad=0.55, title='微电网运行模式',
          title_fontsize=9.4)

# Annotate half-max plateau guides subtly ------------------------------
half_base = popt_base[0] + 0.5 * (popt_base[1] - popt_base[0])
half_coop = popt_coop[0] + 0.5 * (popt_coop[1] - popt_coop[0])

ax.hlines(half_base, 0.12, popt_base[2], colors=PALETTE[0],
          linestyles=':', linewidth=0.75, alpha=0.55, zorder=1)
ax.hlines(half_coop, 0.12, popt_coop[2], colors=PALETTE[1],
          linestyles=':', linewidth=0.75, alpha=0.55, zorder=1)

ax.vlines(popt_base[2], 0, half_base, colors=PALETTE[0],
          linestyles=':', linewidth=0.75, alpha=0.55, zorder=1)
ax.vlines(popt_coop[2], 0, half_coop, colors=PALETTE[1],
          linestyles=':', linewidth=0.75, alpha=0.55, zorder=1)

ax.text(popt_base[2] * 1.12, half_base + 0.35,
        f"EC$_{{50}}$ = {popt_base[2]:.2f} MW",
        fontsize=8.0, color=PALETTE[0], va='bottom')
ax.text(popt_coop[2] * 1.15, half_coop + 0.35,
        f"EC$_{{50}}$ = {popt_coop[2]:.2f} MW",
        fontsize=8.0, color=PALETTE[1], va='bottom')

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')