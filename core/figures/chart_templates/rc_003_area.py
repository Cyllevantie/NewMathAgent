import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

np.random.seed(7)

PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Synthetic data: 流域水库防洪与生态流量评估
# Monthly composition of outflow / storage allocation across
# 5 water-use components over 12 hydrological years (144 months).
# ---------------------------------------------------------------
months = np.linspace(0, 143, 600)  # fine grid for smooth streamgraph

def smooth_wave(t, base, amp1, f1, p1, amp2, f2, p2):
    return base + amp1 * np.sin(t * f1 + p1) + amp2 * np.cos(t * f2 + p2)

# Total stream thickness (in 10^8 m^3 per month, scaled for display)
total_flow = (
    42.0
    + 9.0 * np.sin(months * 0.085 + 0.4)
    + 6.5 * np.cos(months * 0.19 - 0.9)
    + 3.2 * np.sin(months * 0.42 + 1.7)
    + 1.8 * np.cos(months * 0.71 + 0.2)
)
total_flow = np.clip(total_flow, 18, None)

# Components (bottom -> top)
# 1. 生态基流保障 (ecological baseflow)
c_eco = (
    total_flow * 0.24
    + 4.5 * np.sin(months * 0.11 + 0.6)
    + 2.2 * np.cos(months * 0.33 - 0.4)
)
# 2. 防洪调度泄量 (flood-control release)
c_flood = (
    total_flow * 0.30
    + 5.8 * np.sin(months * 0.075 - 0.3)
    + 3.0 * np.cos(months * 0.27 + 1.1)
    + 1.5 * np.sin(months * 0.58)
)
# 3. 农业灌溉供水 (agricultural irrigation)
c_irrig = (
    total_flow * 0.21
    + 3.6 * np.sin(months * 0.16 + 1.3)
    + 1.8 * np.cos(months * 0.49 - 0.2)
)
# 4. 城镇生活供水 (urban domestic supply)
c_urban = (
    total_flow * 0.13
    + 2.1 * np.sin(months * 0.21 + 2.0)
    + 1.2 * np.cos(months * 0.61 + 0.5)
)
# 5. 库区蒸渗损失 (reservoir evaporation & seepage)
c_evap = total_flow - (c_eco + c_flood + c_irrig + c_urban)

layers = [c_eco, c_flood, c_irrig, c_urban, c_evap]
layer_names = [
    "生态基流保障",
    "防洪调度泄量",
    "农业灌溉供水",
    "城镇生活供水",
    "库区蒸渗损失",
]
colors = [PALETTE[i] for i in range(5)]

# Stacked bounds centred around zero
cumulative = [np.zeros_like(months)]
for s in layers:
    cumulative.append(cumulative[-1] + s)
total_series = cumulative[-1]
offset = total_series / 2.0
bounds = [c - offset for c in cumulative]

# ---------------------------------------------------------------
# Figure
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=150)
fig.patch.set_facecolor("#FFFFFF")
ax.set_facecolor("#FFFFFF")

# Subtle dashed grid behind data
ax.grid(True, axis="y", linestyle="--", linewidth=0.5, color="#CBD5E1", alpha=0.28)
ax.set_axisbelow(True)

# Streamgraph bands
for i in range(5):
    ax.fill_between(
        months,
        bounds[i],
        bounds[i + 1],
        color=colors[i],
        edgecolor="#FFFFFF",
        linewidth=0.9,
        alpha=0.92,
        zorder=2 + i,
        label=layer_names[i],
    )

# Crisp white separators between bands
for i in range(1, 5):
    ax.plot(months, bounds[i], color="#FFFFFF", linewidth=1.2, zorder=12)

# In-band labels at well-chosen anchor months
anchor_months = [24, 66, 36, 96, 120]
for i, (am, name) in enumerate(zip(anchor_months, layer_names)):
    idx = int(np.argmin(np.abs(months - am)))
    y_mid = 0.5 * (bounds[i][idx] + bounds[i + 1][idx])
    # Only label if band is thick enough to read
    band_thick = bounds[i + 1][idx] - bounds[i][idx]
    if band_thick > 2.2:
        ax.text(
            months[idx],
            y_mid,
            name,
            ha="center",
            va="center",
            fontsize=8.0,
            color="#1E293B",
            zorder=20,
            clip_on=False,
        )

# Axes styling
ax.set_xlim(0, 143)
ymax = np.max(np.abs(bounds[0])) * 1.15
ax.set_ylim(-ymax, ymax)

ax.set_xticks([0, 24, 48, 72, 96, 120, 143])
ax.set_xticklabels(["0", "2", "4", "6", "8", "10", "12"], fontsize=8.5, color="#475569")
ax.set_xlabel("运行年限（水文年）", fontsize=9.5, color="#334155", labelpad=6)

# Symmetric y-ticks without absolute vertical scale clutter -> hide y-axis numbers
ax.set_yticks([])

for spine in ["top", "right", "left"]:
    ax.spines[spine].set_visible(False)
ax.spines["bottom"].set_color("#334155")
ax.spines["bottom"].set_linewidth(0.8)

ax.tick_params(axis="x", length=3.5, width=0.8, color="#334155", pad=4)

# Frameless legend
leg = ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, 1.10),
    ncol=3,
    frameon=False,
    fontsize=8.2,
    handlelength=1.4,
    handletextpad=0.5,
    columnspacing=1.0,
    labelcolor="#334155",
)
for text in leg.get_texts():
    text.set_color("#334155")

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')