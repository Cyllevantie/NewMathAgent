import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_colormap, get_palette

# -------------------------------------------------------------------------
# Global style
# -------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "SimHei", "Microsoft YaHei", "Noto Sans CJK SC",
    "WenQuanYi Micro Hei", "Arial Unicode MS", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

np.random.seed(20240617)

CMAP = get_colormap()
PALETTE = get_palette("auto")

SPINE_COLOR = "#334155"
TEXT_COLOR = "#1e293b"

# -------------------------------------------------------------------------
# Synthetic data: basin reservoir cascade, monthly flood-ecology index
# -------------------------------------------------------------------------
months = ["1月", "2月", "3月", "4月", "5月", "6月",
          "7月", "8月", "9月", "10月", "11月", "12月"]

reservoirs = [
    "龙尾溪", "松涛库", "青弋坝", "白沙湖", "枫林堰",
    "雁栖池", "云鹤库", "碧溪闸", "石泉湖", "翠屏坝",
]

n_res, n_mon = len(reservoirs), len(months)
m_idx = np.arange(n_mon)
base = 0.55 + 0.35 * np.sin(2 * np.pi * (m_idx - 2.0) / 12.0)

field = np.empty((n_res, n_mon))
for r in range(n_res):
    phase_shift = 0.06 * r
    gain = 1.0 - 0.035 * r
    field[r] = gain * (base * (1 + 0.09 * np.sin(2 * np.pi * (m_idx - phase_shift) / 12.0))
                       + 0.05 * np.cos(4 * np.pi * m_idx / 12.0))
field += np.random.normal(0.0, 0.028, size=field.shape)
field = np.clip(field, 0.05, 1.0)

# Basin-wide median & interquartile envelope
basin_med = np.median(field, axis=0)
basin_q25 = np.percentile(field, 25, axis=0)
basin_q75 = np.percentile(field, 75, axis=0)

# Annual integrated anomaly per reservoir (for right-hand marginal strip)
res_mean = field.mean(axis=1)
res_anom = res_mean - res_mean.mean()

# -------------------------------------------------------------------------
# Layout (no figure-level title)
# -------------------------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.3), facecolor="#FFFFFF")

ax_top = fig.add_axes([0.115, 0.775, 0.645, 0.155])
ax_heat = fig.add_axes([0.115, 0.235, 0.645, 0.505])
ax_side = fig.add_axes([0.775, 0.235, 0.095, 0.505])
ax_cbar = fig.add_axes([0.115, 0.135, 0.300, 0.022])

# -------------------------------------------------------------------------
# 1. Top marginal: basin median with interquartile band
# -------------------------------------------------------------------------
x = np.arange(n_mon) + 0.5

ax_top.fill_between(
    x, basin_q25, basin_q75,
    color=PALETTE[1], alpha=0.22, linewidth=0, zorder=1,
)
ax_top.plot(
    x, basin_med,
    color=PALETTE[1], linewidth=1.6, zorder=3,
    marker="o", markersize=4.4,
    markerfacecolor="#FFFFFF", markeredgecolor=PALETTE[1], markeredgewidth=1.2,
)

ax_top.set_xlim(0, n_mon)
ax_top.set_ylim(0.05, 1.05)
ax_top.set_xticks([])
ax_top.set_yticks([0.25, 0.55, 0.85])
ax_top.set_ylabel("洪枯指数", fontsize=9, color=TEXT_COLOR, labelpad=3)
ax_top.tick_params(axis="y", labelsize=8.5, colors=TEXT_COLOR, length=3, pad=2)
ax_top.grid(axis="y", linestyle="--", linewidth=0.5, color=TEXT_COLOR, alpha=0.28)
ax_top.set_axisbelow(True)
ax_top.spines["top"].set_visible(False)
ax_top.spines["right"].set_visible(False)
ax_top.spines["bottom"].set_visible(False)
ax_top.spines["left"].set_color(SPINE_COLOR)
ax_top.spines["left"].set_linewidth(0.8)

# -------------------------------------------------------------------------
# 2. Central spatiotemporal heatmap
# -------------------------------------------------------------------------
norm = Normalize(vmin=0.0, vmax=1.0)

ax_heat.pcolormesh(
    np.arange(n_mon + 1), np.arange(n_res + 1),
    field, cmap=CMAP, norm=norm,
    shading="flat", linewidth=0.6, edgecolors="#FFFFFF",
)

ax_heat.set_xlim(0, n_mon)
ax_heat.set_ylim(n_res, 0)
ax_heat.set_xticks(np.arange(n_mon) + 0.5)
ax_heat.set_xticklabels(months, fontsize=8.5, color=TEXT_COLOR)
ax_heat.set_yticks(np.arange(n_res) + 0.5)
ax_heat.set_yticklabels(reservoirs, fontsize=8.5, color=TEXT_COLOR)
ax_heat.tick_params(axis="both", length=0, pad=3)
ax_heat.grid(False)
for s in ax_heat.spines.values():
    s.set_color(SPINE_COLOR)
    s.set_linewidth(0.8)

# -------------------------------------------------------------------------
# 3. Right marginal: per-reservoir anomaly strip
# -------------------------------------------------------------------------
y = np.arange(n_res) + 0.5
bar_colors = [PALETTE[0] if v >= 0 else PALETTE[2] for v in res_anom]

ax_side.barh(
    y, res_anom, height=0.72,
    color=bar_colors, edgecolor="none", alpha=0.90, zorder=3,
)
ax_side.axvline(0.0, color=SPINE_COLOR, linewidth=0.7, zorder=4)

ax_side.set_xlim(-0.20, 0.20)
ax_side.set_ylim(n_res, 0)
ax_side.set_yticks([])
ax_side.set_xticks([-0.15, 0.0, 0.15])
ax_side.set_xlabel("年均距平", fontsize=8.5, color=TEXT_COLOR, labelpad=2)
ax_side.tick_params(axis="x", labelsize=8, colors=TEXT_COLOR, length=3, pad=2)
ax_side.grid(False)
ax_side.spines["top"].set_visible(False)
ax_side.spines["left"].set_visible(False)
ax_side.spines["right"].set_color(SPINE_COLOR)
ax_side.spines["right"].set_linewidth(0.8)
ax_side.spines["bottom"].set_color(SPINE_COLOR)
ax_side.spines["bottom"].set_linewidth(0.8)

# -------------------------------------------------------------------------
# 4. Colorbar (frameless)
# -------------------------------------------------------------------------
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=ax_cbar, orientation="horizontal")
cbar.set_ticks([0.0, 0.25, 0.5, 0.75, 1.0])
cbar.ax.tick_params(labelsize=8, colors=TEXT_COLOR, length=2.5, pad=2)
cbar.outline.set_visible(False)
cbar.set_label("归一化洪枯指数 (-)", fontsize=8.5, color=TEXT_COLOR, labelpad=2)

# -------------------------------------------------------------------------
# 5. Frameless legend
# -------------------------------------------------------------------------
legend_handles = [
    Line2D([0], [0], color=PALETTE[1], lw=1.6, marker="o",
           markersize=4.4, markerfacecolor="#FFFFFF",
           markeredgecolor=PALETTE[1], label="流域中位数"),
    Line2D([0], [0], color=PALETTE[1], lw=5.0, alpha=0.25, label="四分位区间"),
    Line2D([0], [0], color=PALETTE[0], lw=5.0, label="正距平"),
    Line2D([0], [0], color=PALETTE[2], lw=5.0, label="负距平"),
]
leg = ax_top.legend(
    handles=legend_handles, loc="lower right",
    bbox_to_anchor=(1.005, 1.02), ncol=4,
    frameon=False, fontsize=7.8, handlelength=1.6,
    columnspacing=1.0, handletextpad=0.5, borderaxespad=0.0,
)
for txt in leg.get_texts():
    txt.set_color(TEXT_COLOR)

# -------------------------------------------------------------------------
# Save
# -------------------------------------------------------------------------
fig.savefig("out.svg", bbox_inches="tight", facecolor="white")