import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

np.random.seed(2024)

# ==========================================
# 1. Generate synthetic forecast-evaluation data
# ==========================================
# Main cloud: forecast error vs. horizon (many points, dense near origin)
n_main = 420
x_main = np.abs(np.random.normal(1.4, 0.9, n_main)) + 0.05
y_main = np.abs(np.random.normal(2.2, 1.3, n_main)) + 0.05

# Three evaluation groups distinguished by model family
# Group A (PALETTE[0]) : short-horizon, tight cloud
mask_a = x_main < 3.0
# Group B (PALETTE[1]) : mid-horizon
mask_b = (x_main >= 3.0) & (x_main < 8.0)
# Group C (PALETTE[2]) : long-horizon outliers
mask_c = x_main >= 8.0

x_a, y_a = x_main[mask_a], y_main[mask_a]
x_b, y_b = x_main[mask_b], y_main[mask_b]
x_c, y_c = x_main[mask_c], y_main[mask_c]

# Add a few far outlier points for group C
x_far = np.array([88, 92, 97, 79, 84, 21, 34, 44, 55, 66])
y_far = np.array([62, 71, 68, 55, 60, 38, 45, 52, 58, 63])
x_c = np.concatenate([x_c, x_far])
y_c = np.concatenate([y_c, y_far])

# Zoom region: lower-left corner (main dense cloud)
mask_zoom = (x_main < 6.5) & (y_main < 12.5)
x_z = x_main[mask_zoom]
y_z = y_main[mask_zoom]

# Hand-picked labeled points inside zoom region for annotation
labeled = np.array([
    [0.45, 8.9, 0],
    [0.70, 2.4, 0],
    [1.05, 10.8, 1],
    [1.20, 4.6, 1],
    [1.65, 7.3, 0],
    [1.85, 1.9, 1],
    [2.25, 9.6, 0],
    [2.55, 5.1, 1],
    [2.85, 11.4, 1],
    [3.20, 3.8, 0],
    [3.55, 8.2, 0],
    [3.90, 6.0, 1],
    [4.25, 10.1, 0],
    [4.55, 2.8, 1],
    [4.95, 7.7, 0],
    [5.30, 11.9, 1],
    [5.65, 4.3, 0],
    [5.95, 8.8, 1],
])
lx, ly, lgrp = labeled[:, 0], labeled[:, 1], labeled[:, 2].astype(int)

# ==========================================
# 2. Figure layout
# ==========================================
fig = plt.figure(figsize=(7.2, 4.6), facecolor='white')

# Top overview axes (upper-right placement)
ax_top = fig.add_axes([0.50, 0.58, 0.44, 0.36])
# Bottom zoom axes (lower-left, larger)
ax_bot = fig.add_axes([0.10, 0.11, 0.78, 0.50])
# Overlay axes for connecting lines
overlay = fig.add_axes([0, 0, 1, 1], frameon=False, zorder=0)
overlay.set_xlim(0, 1)
overlay.set_ylim(0, 1)
overlay.axis('off')

# ==========================================
# 3. Top overview scatter
# ==========================================
ax_top.scatter(x_a, y_a, s=11, color=PALETTE[0], alpha=0.85,
               edgecolors='none', zorder=3, label='短时域预测 (0–3 h)')
ax_top.scatter(x_b, y_b, s=11, color=PALETTE[1], alpha=0.85,
               edgecolors='none', zorder=3, label='中时域预测 (3–8 h)')
ax_top.scatter(x_c, y_c, s=11, color=PALETTE[2], alpha=0.85,
               edgecolors='none', zorder=3, label='长时域预测 (≥8 h)')

ax_top.set_xlim(-4, 105)
ax_top.set_ylim(-4, 82)
ax_top.set_xticks([0, 25, 50, 75, 100])
ax_top.set_yticks([0, 20, 40, 60, 80])

ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.spines['left'].set_color('#334155')
ax_top.spines['bottom'].set_color('#334155')
ax_top.spines['left'].set_linewidth(0.8)
ax_top.spines['bottom'].set_linewidth(0.8)
ax_top.tick_params(axis='both', which='major', labelsize=8.5,
                   length=3, pad=2, colors='#334155')
ax_top.grid(True, linestyle='--', linewidth=0.5, alpha=0.28, color='#94a3b8')
ax_top.set_axisbelow(True)

ax_top.set_xlabel('功率预测误差 RMSE (MW)', fontsize=9.5, labelpad=4, color='#1e293b')
ax_top.set_ylabel('风速预测误差 (m/s)', fontsize=9.5, labelpad=3, color='#1e293b')

# Legend (frameless)
ax_top.legend(loc='upper right', frameon=False, fontsize=7.5,
              handletextpad=0.4, borderaxespad=0.3, labelspacing=0.4,
              markerscale=1.4)

# Dashed zoom indicator rectangle around lower-left cloud
zoom_x0, zoom_y0, zoom_w, zoom_h = -1, -1, 7.5, 13.5
zoom_rect = Rectangle((zoom_x0, zoom_y0), zoom_w, zoom_h,
                      linewidth=1.0, edgecolor='#475569',
                      facecolor='none', linestyle=(0, (3, 2)), zorder=4)
ax_top.add_patch(zoom_rect)

# ==========================================
# 4. Bottom zoomed scatter
# ==========================================
ax_bot.scatter(x_z[x_z < 3.0], y_z[x_z < 3.0], s=38,
               color=PALETTE[0], alpha=0.88, edgecolors='white',
               linewidths=0.3, zorder=3)
mask_zb = (x_z >= 3.0) & (x_z < 8.0)
ax_bot.scatter(x_z[mask_zb], y_z[mask_zb], s=38,
               color=PALETTE[1], alpha=0.88, edgecolors='white',
               linewidths=0.3, zorder=3)

ax_bot.set_xlim(-0.3, 6.8)
ax_bot.set_ylim(-0.3, 13.2)
ax_bot.set_xticks(np.arange(0, 7, 1))
ax_bot.set_yticks(np.arange(0, 14, 2))

ax_bot.spines['top'].set_visible(False)
ax_bot.spines['right'].set_visible(False)
ax_bot.spines['left'].set_color('#334155')
ax_bot.spines['bottom'].set_color('#334155')
ax_bot.spines['left'].set_linewidth(0.8)
ax_bot.spines['bottom'].set_linewidth(0.8)
ax_bot.tick_params(axis='both', which='major', labelsize=8.5,
                   length=3, pad=2, colors='#334155')
ax_bot.grid(True, linestyle='--', linewidth=0.5, alpha=0.28, color='#94a3b8')
ax_bot.set_axisbelow(True)

ax_bot.set_xlabel('功率预测误差 RMSE (MW) — 局部放大', fontsize=9.5,
                  labelpad=4, color='#1e293b')
ax_bot.set_ylabel('风速预测误差 (m/s) — 局部放大', fontsize=9.5,
                  labelpad=3, color='#1e293b')

# Annotate key events with leader lines
event_names = [
    '台风登陆', '云团遮挡', '阵风突变', '负荷骤升', '机组脱网',
    '机组启停', '沙尘过境', '雷暴扰动', '逆温层结', '锋面切入',
    '塔影效应', '尾流干涉', '爬坡事件', '阴晴切换', '湍流增强',
    '气压骤变', '寒潮侵袭', '设备检修',
]
# Hand-tuned text offsets
offsets = [
    (-0.35, 9.5), (0.30, 1.2), (1.05, 12.0), (0.85, 5.4),
    (1.20, 8.9), (1.95, 0.8), (1.90, 11.1), (2.75, 4.2),
    (2.35, 12.3), (3.55, 2.9), (3.15, 9.5), (4.10, 6.9),
    (4.75, 11.5), (4.05, 2.0), (5.45, 8.9), (4.85, 12.8),
    (6.05, 3.5), (5.85, 9.8),
]

for i, (px, py, grp) in enumerate(zip(lx, ly, lgrp)):
    tx, ty = offsets[i]
    ax_bot.annotate(
        event_names[i],
        xy=(px, py), xytext=(tx, ty),
        fontsize=7.5, color='#1e293b',
        ha='center', va='center',
        arrowprops=dict(arrowstyle='-', color='#64748b',
                        linewidth=0.6, shrinkA=1, shrinkB=1),
        zorder=5,
    )

# Mark labeled points distinctly
ax_bot.scatter(lx, ly, s=52, facecolors='none',
               edgecolors='#0f172a', linewidths=0.8, zorder=4)

# ==========================================
# 5. Dashed connecting lines
# ==========================================
# Corners of zoom rect (data -> figure coords)
ll_data = (zoom_x0, zoom_y0)
lr_data = (zoom_x0 + zoom_w, zoom_y0)

ll_fig = fig.transFigure.inverted().transform(ax_top.transData.transform(ll_data))
lr_fig = fig.transFigure.inverted().transform(ax_top.transData.transform(lr_data))

# Top corners of bottom axes
bot_tl_data = (-0.3, 13.2)
bot_tr_data = (6.8, 13.2)
bot_tl_fig = fig.transFigure.inverted().transform(ax_bot.transData.transform(bot_tl_data))
bot_tr_fig = fig.transFigure.inverted().transform(ax_bot.transData.transform(bot_tr_data))

overlay.plot([ll_fig[0], bot_tl_fig[0]], [ll_fig[1], bot_tl_fig[1]],
             color='#475569', linestyle=(0, (3, 2)), linewidth=0.9,
             transform=overlay.transAxes, zorder=1)
overlay.plot([lr_fig[0], bot_tr_fig[0]], [lr_fig[1], bot_tr_fig[1]],
             color='#475569', linestyle=(0, (3, 2)), linewidth=0.9,
             transform=overlay.transAxes, zorder=1)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')