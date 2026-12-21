import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Deterministic synthetic data — 城市微电网储能优化与碳排对比
# ----------------------------------------------------------------------------
np.random.seed(20240517)

# Configure fonts (Chinese + Latin fallback)
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'PingFang SC', 'Heiti TC',
    'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0

PALETTE = get_palette('auto')
C_MAIN = PALETTE[0]   # PDP / 储能调度
C_ICE  = PALETTE[1]   # ICE 个体条件曲线
C_ALT  = PALETTE[2]   # 对比情景
C_ACC  = PALETTE[3]   # 强调 / 标注
C_GRID = PALETTE[4]   # 辅助

SPINE_C = '#334155'

fig = plt.figure(figsize=(7.2, 4.35), dpi=160, facecolor='white')

gs = gridspec.GridSpec(
    1, 2, width_ratios=[1.08, 1.0], wspace=0.30,
    left=0.085, right=0.955, top=0.86, bottom=0.135
)

# ============================================================================
# PANEL (a): 电价信号 —— ICE + PDP 偏依赖
# ============================================================================
ax_a = fig.add_subplot(gs[0])

x_grid = np.linspace(0.18, 1.05, 240)      # 归一化分时电价
x_pivot = 0.52
price_min = 46.0                           # 最低日碳排 (kg CO2)

dL = np.maximum(x_pivot - x_grid, 0.0)
dR = np.maximum(x_grid - x_pivot, 0.0)

# PDP: 平滑、略微不对称的偏依赖
pdp_left  = price_min + 26.0 * dL + 34.0 * dL ** 1.8
pdp_right = price_min + 20.0 * dR + 52.0 * dR ** 1.55 + 18.0 * dR ** 2.4
w = 1.0 / (1.0 + np.exp(-(x_grid - x_pivot) / 0.045))
y_pdp = (1.0 - w) * pdp_left + w * pdp_right
y_pdp += 0.35 * np.sin((x_grid - x_pivot) * 22.0)

# ICE: 个体条件曲线在右分支剧烈发散
delta_ice = 40.0 * dR ** 2.05
y_ice = y_pdp.copy()
y_ice[x_grid > x_pivot] = y_pdp[x_grid > x_pivot] + delta_ice[x_grid > x_pivot]
near = np.abs(x_grid - x_pivot) < 0.06
y_ice[near] = y_pdp[near]

# 淡色 ICE 束
n_bundle = 42
for _ in range(n_bundle):
    off   = np.random.normal(0.0, 1.6)
    cl    = np.random.normal(0.0, 2.2)
    cr    = np.random.normal(9.0, 11.0)
    wv    = np.random.normal(0.0, 0.9)
    curve = (
        y_pdp + off
        + cl * dL ** 1.1
        + cr * dR ** 1.45
        + wv * np.sin((x_grid - x_pivot) * 17.0 + np.random.uniform(0, 6.3))
    )
    curve = np.maximum(curve, price_min - 3.0 + 4.0 * np.abs(x_grid - x_pivot))
    ax_a.plot(x_grid, curve, color=C_ICE, alpha=0.20, lw=0.75, zorder=2)

# 主曲线
ax_a.plot(x_grid, y_ice, color=C_ICE,  lw=2.25, zorder=4, label='ICE')
ax_a.plot(x_grid, y_pdp, color=C_MAIN, lw=2.35, zorder=5, label='PDP')

ax_a.scatter([x_pivot], [price_min], s=44, facecolor='white',
             edgecolor=C_MAIN, lw=1.6, zorder=7)

# 右侧曲线标注
ax_a.text(1.075, float(np.interp(1.02, x_grid, y_ice)), 'ICE',
          color=C_ICE, fontsize=9.5, va='center', ha='left', clip_on=False)
ax_a.text(1.075, float(np.interp(1.02, x_grid, y_pdp)), 'PDP',
          color=C_MAIN, fontsize=9.5, va='center', ha='left', clip_on=False)

# 轴与排布
ax_a.set_xlim(0.15, 1.06)
ax_a.set_ylim(40, 195)
ax_a.set_xticks([0.2, 0.4, 0.6, 0.8, 1.0])
ax_a.set_yticks([50, 80, 110, 140, 170])
ax_a.set_xlabel('归一化分时电价 $p/p_{0}$', fontsize=9.5, labelpad=4)
ax_a.set_ylabel('日碳排强度 (kg CO$_2$·MWh$^{-1}$)', fontsize=9.5, labelpad=5)

ax_a.spines['top'].set_visible(False)
ax_a.spines['right'].set_visible(False)
for s in ('left', 'bottom'):
    ax_a.spines[s].set_color(SPINE_C)
    ax_a.spines[s].set_linewidth(0.8)
ax_a.tick_params(axis='both', labelsize=8.5, length=3, color=SPINE_C, width=0.7)
ax_a.grid(True, ls='--', lw=0.55, color=C_GRID, alpha=0.28)
ax_a.set_axisbelow(True)

ax_a.text(0.0, 1.025, '(a) 电价信号偏依赖',
          transform=ax_a.transAxes, fontsize=10.0, fontweight='semibold',
          va='bottom', ha='left', color='#1e293b')

ax_a.legend(frameon=False, fontsize=8.6, loc='upper left',
            handlelength=1.6, borderpad=0.2, labelspacing=0.35)

# ============================================================================
# PANEL (b): 储能容量规划 —— 情景对比 ICE + PDP
# ============================================================================
ax_b = fig.add_subplot(gs[1])

cap = np.linspace(0.5, 16.0, 200)          # 储能配置容量 (MWh)
u = (cap - cap[0]) / (cap[-1] - cap[0])

ax_b.axhline(0.0, color=SPINE_C, ls='--', lw=0.75, alpha=0.55, zorder=1)

# --- 情景 A：灵活调度 (大量淡色束) ---
for _ in range(46):
    amp = float(np.clip(np.random.gamma(2.1, 3.4), 1.0, 19.0))
    pw  = np.random.uniform(0.85, 1.40)
    st  = np.random.uniform(-0.4, 0.9)
    wig = (0.55 * np.sin(6.5 * np.pi * u + np.random.uniform(0, 6))
           + 0.32 * np.sin(17.0 * np.pi * u + np.random.uniform(0, 6))) * u
    ax_b.plot(cap, st + amp * u ** pw + wig, color=C_ALT, alpha=0.15, lw=0.72, zorder=2)

# --- 情景 B：PDP 参考基线 (青色束) ---
for _ in range(22):
    amp = np.random.uniform(0.6, 5.4)
    pw  = np.random.uniform(0.75, 1.30)
    st  = np.random.uniform(-0.3, 0.6)
    wig = 0.24 * np.sin(8.0 * np.pi * u + np.random.uniform(0, 6))
    ax_b.plot(cap, st + amp * u ** pw + wig, color=C_ICE, alpha=0.18, lw=0.70, zorder=2)

# --- 情景 C：保守基线 (近零) ---
for _ in range(24):
    endv = float(np.clip(np.random.normal(0.5, 1.0), -2.0, 2.8))
    y = 0.12 + (endv - 0.12) * u ** 0.9 + 0.20 * np.sin(10.0 * np.pi * u + np.random.uniform(0, 6))
    ax_b.plot(cap, y, color=C_GRID, alpha=0.20, lw=0.70, zorder=2)

# --- 主曲线 ---
y_alt = (
    0.45
    + 13.8 * u ** 1.10
    + 0.42 * np.sin(8.0 * np.pi * u)
    + 0.26 * np.sin(19.0 * np.pi * u + 0.6)
    + 0.16 * np.sin(33.0 * np.pi * u)
)
y_alt[0] = 0.35

y_pdp_b = 0.30 + 4.10 * u ** 0.86 + 0.20 * np.sin(6.0 * np.pi * u)
y_cons  = 0.08 + 0.48 * u + 0.20 * np.sin(6.5 * np.pi * u) - 0.11 * np.cos(13.0 * np.pi * u)

ax_b.plot(cap, y_pdp_b, color=C_MAIN, ls=(0, (4.2, 2.2)), lw=2.15, zorder=5)
ax_b.plot(cap, y_cons,  color=C_GRID, lw=2.15, zorder=5)
ax_b.plot(cap, y_alt,   color=C_ALT,  lw=2.30, zorder=6)

# 右侧情景标注
x_lbl = cap[-1] + 0.35
ax_b.text(x_lbl, float(np.interp(cap[-1], cap, y_alt)),   '灵活调度',
          color=C_ALT, fontsize=9.0, va='center', ha='left', clip_on=False)
ax_b.text(x_lbl, float(np.interp(cap[-1], cap, y_pdp_b)), 'PDP 参考',
          color=C_MAIN, fontsize=9.0, va='center', ha='left', clip_on=False)
ax_b.text(x_lbl, float(np.interp(cap[-1], cap, y_cons)),  '保守基线',
          color=C_GRID, fontsize=9.0, va='center', ha='left', clip_on=False)

ax_b.set_xlim(0.3, 16.4)
ax_b.set_ylim(-3.2, 19.5)
ax_b.set_xticks([0, 4, 8, 12, 16])
ax_b.set_yticks([-2, 2, 6, 10, 14, 18])
ax_b.set_xlabel('储能配置容量 $E_{\\mathrm{cap}}$ (MWh)', fontsize=9.5, labelpad=4)
ax_b.set_ylabel('碳排边际削减量 $\\Delta C$ (kg CO$_2$·MWh$^{-1}$)',
                fontsize=9.5, labelpad=5)

ax_b.spines['top'].set_visible(False)
ax_b.spines['right'].set_visible(False)
for s in ('left', 'bottom'):
    ax_b.spines[s].set_color(SPINE_C)
    ax_b.spines[s].set_linewidth(0.8)
ax_b.tick_params(axis='both', labelsize=8.5, length=3, color=SPINE_C, width=0.7)
ax_b.grid(True, ls='--', lw=0.55, color=C_GRID, alpha=0.28)
ax_b.set_axisbelow(True)

ax_b.text(0.0, 1.025, '(b) 储能容量规划情景',
          transform=ax_b.transAxes, fontsize=10.0, fontweight='semibold',
          va='bottom', ha='left', color='#1e293b')

# ----------------------------------------------------------------------------
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')