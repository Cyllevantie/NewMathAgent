import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'PingFang SC', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

rng = np.random.default_rng(20240711)

# ---------------------------------------------------------------
# Synthetic training-curve data: heterogeneous fleet dispatch
# (cost + time-sensitivity trade-off, training iterations)
# ---------------------------------------------------------------
iters = np.arange(0, 2401, 20)
n = len(iters)

# Three heterogeneous fleet configurations (heavy / mixed / light)
configs = [
    ("重载异构 80%", PALETTE[0], 0.78, 0.42, 0.017),
    ("混编异构 50%", PALETTE[1], 0.72, 0.36, 0.021),
    ("轻载异构 20%", PALETTE[2], 0.66, 0.30, 0.026),
]

fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(7.2, 4.3))

# ---------- Panel (a): composite dispatch cost (training curve) ----------
ax_a.set_facecolor('#FFFFFF')
ax_a.grid(True, linestyle='--', linewidth=0.5, alpha=0.28, color='#94A3B8')
ax_a.set_axisbelow(True)
for side in ('top', 'right'):
    ax_a.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax_a.spines[side].set_linewidth(0.8)
    ax_a.spines[side].set_color('#334155')

for label, color, floor, drop, rate in configs:
    base = floor + drop * np.exp(-rate * iters)
    noise = rng.normal(0.0, 0.006 + 0.008 * np.exp(-rate * iters * 0.4), n)
    curve = base + noise
    curve = np.maximum(curve, 0.0)
    # smooth envelope for readability
    kernel = np.ones(5) / 5.0
    curve = np.convolve(curve, kernel, mode='same')
    ax_a.plot(iters, curve, color=color, linewidth=1.6, label=label, alpha=0.95)
    ax_a.fill_between(iters, curve - 0.015, curve + 0.015, color=color, alpha=0.08, linewidth=0)

ax_a.set_xlabel("训练迭代次数", fontsize=9.2, color='#1E293B')
ax_a.set_ylabel("归一化调度成本", fontsize=9.2, color='#1E293B')
ax_a.set_title("(a) 综合调度成本收敛", fontsize=9.6, fontweight='bold', loc='left', color='#0F172A')
ax_a.tick_params(axis='both', labelsize=8.4, colors='#334155')
ax_a.legend(fontsize=8.2, frameon=False, loc='upper right', labelcolor='#1E293B')

# ---------- Panel (b): time-sensitivity sensitivity (val curve) ----------
ax_b.set_facecolor('#FFFFFF')
ax_b.grid(True, linestyle='--', linewidth=0.5, alpha=0.28, color='#94A3B8')
ax_b.set_axisbelow(True)
for side in ('top', 'right'):
    ax_b.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax_b.spines[side].set_linewidth(0.8)
    ax_b.spines[side].set_color('#334155')

for label, color, floor, drop, rate in configs:
    # time sensitivity metric decays faster then plateaus
    base = 0.25 + (floor - 0.25) * np.exp(-(rate * 0.9) * iters)
    wiggle = rng.normal(0.0, 0.004 + 0.012 * np.exp(-rate * iters * 0.5), n)
    curve = base + wiggle
    kernel = np.ones(5) / 5.0
    curve = np.convolve(curve, kernel, mode='same')
    ax_b.plot(iters, curve, color=color, linewidth=1.6, label=label, alpha=0.95)
    ax_b.fill_between(iters, curve - 0.012, curve + 0.012, color=color, alpha=0.08, linewidth=0)

ax_b.set_xlabel("训练迭代次数", fontsize=9.2, color='#1E293B')
ax_b.set_ylabel("时效灵敏度指数", fontsize=9.2, color='#1E293B')
ax_b.set_title("(b) 时效灵敏度响应", fontsize=9.6, fontweight='bold', loc='left', color='#0F172A')
ax_b.tick_params(axis='both', labelsize=8.4, colors='#334155')
ax_b.legend(fontsize=8.2, frameon=False, loc='upper right', labelcolor='#1E293B')

fig.tight_layout(pad=1.4)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')