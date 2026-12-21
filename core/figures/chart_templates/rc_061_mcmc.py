import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette

# ---- Global style ---------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'SimHei', 'WenQuanYi Micro Hei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'

PALETTE = get_palette('auto')

# ---- Deterministic synthetic MCMC data -----------------------------------
rng = np.random.default_rng(20240617)
N_ITER = 2600
BURN = 900
t = np.arange(N_ITER)


def _chain(mean, sigma, init, tau_decay, phi):
    ar = np.zeros(N_ITER)
    eps = rng.normal(0.0, sigma * np.sqrt(1.0 - phi ** 2), N_ITER)
    for k in range(1, N_ITER):
        ar[k] = phi * ar[k - 1] + eps[k]
    transient = (init - mean) * np.exp(-t / tau_decay)
    return mean + 0.6 * ar + 0.4 * rng.normal(0, sigma, N_ITER) + transient


# Parameter A: 储能调度权重 (dispatch weighting factor)
chain_a = np.array([_chain(0.418, 0.021, 0.512, 55.0, 0.62 + 0.03 * i) for i in range(4)])
# Parameter B: 碳排强度系数 (emission intensity coefficient, tCO2/MWh)
chain_b = np.array([_chain(0.0725, 0.0048, 0.0940, 70.0, 0.68 + 0.025 * i) for i in range(4)])

# ---- KDE posterior densities --------------------------------------------
grid_a = np.linspace(0.34, 0.50, 320)
dens_a = gaussian_kde(chain_a.ravel())(grid_a)

grid_b = np.linspace(0.055, 0.092, 320)
dens_b = gaussian_kde(chain_b.ravel())(grid_b)

# ---- Autocorrelation (per chain) -----------------------------------------
lags = np.arange(0, 46)


def _acf(tau, phase):
    c = np.exp(-lags / tau)
    c += 0.02 * np.sin(lags * 0.5 + phase) * np.exp(-lags / 20.0)
    c[0] = 1.0
    return np.clip(c, -0.08, 1.0)


acf_a = [_acf(3.0 + 0.4 * i, 0.3 * i) for i in range(4)]
acf_b = [_acf(5.0 + 0.6 * i, 0.4 * i) for i in range(4)]

# ---- Figure / layout ------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.4), dpi=150, facecolor='white')

gs_trace = fig.add_gridspec(2, 1, left=0.085, right=0.470, top=0.935, bottom=0.115, hspace=0.32)
gs_dens = fig.add_gridspec(2, 1, left=0.505, right=0.640, top=0.935, bottom=0.115, hspace=0.32)
gs_acf = fig.add_gridspec(2, 1, left=0.680, right=0.975, top=0.935, bottom=0.115, hspace=0.32)

ax_t1 = fig.add_subplot(gs_trace[0, 0])
ax_t2 = fig.add_subplot(gs_trace[1, 0], sharex=ax_t1)
ax_d1 = fig.add_subplot(gs_dens[0, 0])
ax_d2 = fig.add_subplot(gs_dens[1, 0])
ax_a1 = fig.add_subplot(gs_acf[0, 0])
ax_a2 = fig.add_subplot(gs_acf[1, 0])

TICKFS = 8.6
LABFS = 9.4
COL_A = PALETTE[0]
COL_B = PALETTE[1]
COL_C = PALETTE[2]
COL_D = PALETTE[3]


def _style(ax, hide_right=True):
    ax.spines['top'].set_visible(False)
    if hide_right:
        ax.spines['right'].set_visible(False)
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.tick_params(axis='both', labelsize=TICKFS, length=3.0, width=0.75, color='#334155')
    ax.grid(True, linestyle='--', linewidth=0.55, alpha=0.28, color='#94A3B8')
    ax.set_axisbelow(True)


# ---- Trace plots ----------------------------------------------------------
def trace_panel(ax, chains, ylim, yticks, ylabel, show_x, is_top):
    ax.axvspan(0, BURN, color='#E2E8F0', alpha=0.65, lw=0, zorder=0)
    ax.axvline(BURN, color='#64748B', lw=0.8, ls='--', alpha=0.85, zorder=1)
    cols = [COL_A, COL_B, COL_C, COL_D]
    for j in range(chains.shape[0]):
        ax.plot(t, chains[j], color=cols[j], lw=0.55, alpha=0.78, zorder=2,
                label=f'链 {j + 1}')
    ax.set_xlim(0, N_ITER)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_xticks(np.arange(0, N_ITER + 1, 650))
    ax.set_ylabel(ylabel, fontsize=LABFS, labelpad=5)
    if show_x:
        ax.set_xlabel('迭代步数', fontsize=LABFS, labelpad=4)
    else:
        ax.set_xticklabels([])
    _style(ax)
    if is_top:
        ax.text(BURN * 0.5, ylim[1] * 0.965, '预热期', ha='center', va='top',
                fontsize=8.2, color='#475569')
        ax.text(BURN + (N_ITER - BURN) * 0.5, ylim[1] * 0.965, '采样期',
                ha='center', va='top', fontsize=8.2, color='#475569')


trace_panel(ax_t1, chain_a, (0.32, 0.56), [0.35, 0.40, 0.45, 0.50, 0.55],
            r'调度权重 $w_d$ (-)', show_x=False, is_top=True)
trace_panel(ax_t2, chain_b, (0.050, 0.098), [0.055, 0.065, 0.075, 0.085, 0.095],
            r'碳排强度 $\eta_c$ (tCO$_2$/MWh)', show_x=True, is_top=False)


# ---- Density panels -------------------------------------------------------
def density_panel(ax, grid, dens, color, mean_val, q_lo, q_hi, show_x, rhat):
    ax.fill_betweenx(grid, 0, dens, color=color, alpha=0.35, lw=0, zorder=2)
    ax.plot(dens, grid, color=color, lw=1.25, alpha=0.95, zorder=3)
    ax.axhline(mean_val, color='#1F2937', lw=1.0, ls='-', zorder=4)
    ax.axhline(q_lo, color='#64748B', lw=0.7, ls=':', zorder=3, alpha=0.85)
    ax.axhline(q_hi, color='#64748B', lw=0.7, ls=':', zorder=3, alpha=0.85)
    ax.plot([0.0], [mean_val], marker='D', ms=4.6,
            color='#1F2937', zorder=5, clip_on=False)
    ax.set_xlim(0, dens.max() * 1.15)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.tick_params(axis='x', length=0)
    if show_x:
        ax.set_xlabel('后验密度', fontsize=LABFS, labelpad=4)
    ax.text(0.94, 0.94, rhat, transform=ax.transAxes, ha='right', va='top',
            fontsize=8.4, color='#334155')


density_panel(ax_d1, grid_a, dens_a, COL_A, 0.418, 0.404, 0.433,
              show_x=False, rhat=r'$\hat{R}=1.003$')
density_panel(ax_d2, grid_b, dens_b, COL_B, 0.0725, 0.0693, 0.0758,
              show_x=True, rhat=r'$\hat{R}=1.002$')


# ---- ACF panels -----------------------------------------------------------
def acf_panel(ax, curves, show_x, ess):
    ax.axhline(0.0, color='#64748B', lw=0.75, ls='--', alpha=0.8, zorder=1)
    cols = [COL_A, COL_B, COL_C, COL_D]
    for j, c in enumerate(curves):
        ax.plot(lags, c, color=cols[j], lw=1.05, alpha=0.88, zorder=2)
    ax.set_xlim(-1, 46)
    ax.set_ylim(-0.12, 1.06)
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_xticks([0, 15, 30, 45])
    ax.set_ylabel('自相关系数', fontsize=LABFS, labelpad=4)
    if show_x:
        ax.set_xlabel('滞后阶数', fontsize=LABFS, labelpad=4)
    else:
        ax.set_xticklabels([])
    _style(ax)
    ax.text(0.94, 0.94, ess, transform=ax.transAxes, ha='right', va='top',
            fontsize=8.4, color='#334155')


acf_panel(ax_a1, acf_a, show_x=False, ess='ESS = 1 286')
acf_panel(ax_a2, acf_b, show_x=True, ess='ESS = 964')

# ---- Legend (frameless) ---------------------------------------------------
handles = [plt.Line2D([], [], color=c, lw=1.4) for c in [COL_A, COL_B, COL_C, COL_D]]
fig.legend(handles, ['链 1', '链 2', '链 3', '链 4'],
           loc='lower center', ncol=4, frameon=False,
           bbox_to_anchor=(0.50, -0.005), fontsize=8.6,
           handlelength=1.6, columnspacing=1.8)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')