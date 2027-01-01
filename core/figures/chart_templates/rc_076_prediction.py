import numpy as np
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
from matplotlib.gridspec import GridSpec
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------
# 0. Setup
# ---------------------------------------------------------
np.random.seed(20240617)

plt.rcParams['font.sans-serif'] = [
    'DejaVu Sans', 'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei',
    'Arial Unicode MS', 'PingFang SC', 'WenQuanYi Micro Hei'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
C_TRAIN = PALETTE[0]
C_TEST = PALETTE[1]
C_CAL = PALETTE[2]
C_OUT = PALETTE[3]
C_ID = PALETTE[4]

# ---------------------------------------------------------
# 1. Synthetic Data: 光伏风电出力预测 (MW, normalized capacity factor)
# ---------------------------------------------------------
n_tr, n_te = 150, 72

x_tr = np.clip(np.concatenate([
    np.random.uniform(10, 95, n_tr - 35),
    np.random.normal(70, 14, 35)
]), 5, 100)

x_te = np.clip(np.concatenate([
    np.random.uniform(8, 98, n_te - 20),
    np.random.normal(74, 12, 20)
]), 4, 100)

slope, intercept = 0.94, 3.5

y_tr = slope * x_tr + intercept + np.random.normal(0, 5.2, n_tr)
y_te = slope * x_te + intercept + np.random.normal(0, 5.4, n_te)

# Inject ~9 tail residuals in test set (extreme ramp events)
res_te_tmp = y_te - x_te
tail_idx = np.argsort(np.abs(res_te_tmp))[-9:]
tail_specs = [
    (42, -13.0), (58, 11.5), (66, 10.0), (72, -12.5),
    (76, 13.8), (80, 9.5), (84, -11.0), (88, 12.8), (92, -10.5)
]
for i, (xv, rv) in zip(tail_idx, tail_specs):
    x_te[i] = xv + np.random.uniform(-0.8, 0.8)
    y_te[i] = x_te[i] + rv

# Recompute & define interval bounds
res_tr = y_tr - x_tr
res_te = y_te - x_te
low_b, high_b = -8.5, 6.5
out_mask = (res_te < low_b) | (res_te > high_b)

# Ensure exactly 9 outside
if np.sum(out_mask) != 9:
    order = np.argsort(res_te)
    # Push 4 lowest below low_b
    for k in order[:4]:
        x_te[k] = np.random.uniform(35, 60)
        y_te[k] = x_te[k] - np.random.uniform(9.5, 12.5)
    # Push 5 highest above high_b
    for k in order[-5:]:
        x_te[k] = np.random.uniform(70, 92)
        y_te[k] = x_te[k] + np.random.uniform(8.0, 13.0)
    res_te = y_te - x_te
    out_mask = (res_te < low_b) | (res_te > high_b)

# Calibration curve for reference lines
x_line = np.linspace(3, 105, 240)
y_1to1 = x_line
y_cal = slope * x_line + intercept
band_inner, band_outer = 4.4, 9.0

# Metrics (transparent, computed)
def _metrics(yt, yp):
    r = yt - yp
    rmse = float(np.sqrt(np.mean(r**2)))
    mae = float(np.mean(np.abs(r)))
    r2 = 1.0 - np.sum(r**2) / np.sum((yt - yt.mean())**2)
    return r2, rmse, mae

r2_tr, rmse_tr, mae_tr = _metrics(x_tr, y_tr)
r2_te, rmse_te, mae_te = _metrics(x_te, y_te)

# ---------------------------------------------------------
# 2. Figure & GridSpec
# ---------------------------------------------------------
fig = plt.figure(figsize=(7.0, 6.4), facecolor='white')
gs = GridSpec(
    2, 2, figure=fig,
    width_ratios=[1.0, 0.20],
    height_ratios=[2.40, 1.0],
    wspace=0.05, hspace=0.15
)

ax_main = fig.add_subplot(gs[0, 0])
ax_res = fig.add_subplot(gs[1, 0], sharex=ax_main)
ax_hist = fig.add_subplot(gs[1, 1], sharey=ax_res)

# ---------------------------------------------------------
# 3. Main Panel: Predicted vs Actual
# ---------------------------------------------------------
ax_main.set_axisbelow(True)
ax_main.grid(True, linestyle='--', linewidth=0.55, alpha=0.28, color='#8a94a6')

ax_main.fill_between(x_line, y_cal - band_outer, y_cal + band_outer,
                     color=C_CAL, alpha=0.10, zorder=1, edgecolor='none')
ax_main.fill_between(x_line, y_cal - band_inner, y_cal + band_inner,
                     color=C_CAL, alpha=0.18, zorder=1.4, edgecolor='none')

ax_main.plot(x_line, y_1to1, linestyle='--', linewidth=1.1, color='#334155', zorder=2)
ax_main.plot(x_line, y_cal, linestyle='-', linewidth=1.7, color=C_CAL, zorder=3)

ax_main.scatter(x_tr, y_tr, s=24, facecolors='white', edgecolors=C_TRAIN,
                linewidths=0.95, alpha=0.95, zorder=4)
ax_main.scatter(x_te, y_te, s=22, facecolors=C_TEST, edgecolors=C_TEST,
                linewidths=0.7, alpha=0.88, zorder=5)
ax_main.scatter(x_te[out_mask], y_te[out_mask], s=88, facecolors='none',
                edgecolors=C_OUT, linewidths=1.2, zorder=6)

ax_main.text(
    0.035, 0.965,
    f"测试集  R² = {r2_te:.3f}\n           RMSE = {rmse_te:.2f} MW\n           MAE  = {mae_te:.2f} MW",
    transform=ax_main.transAxes, fontsize=9.2, color='#1e293b',
    va='top', ha='left', linespacing=1.35
)

ax_main.set_xlim(0, 108)
ax_main.set_ylim(0, 108)
ax_main.set_ylabel('预测出力  (MW)', fontsize=10.5, labelpad=6, color='#1e293b')
ax_main.set_yticks([20, 40, 60, 80, 100])
ax_main.tick_params(axis='y', labelsize=8.8, length=3.2, pad=3, colors='#334155')
ax_main.tick_params(axis='x', labelbottom=False, length=0)
for sp in ('top', 'right'):
    ax_main.spines[sp].set_visible(False)
for sp in ('left', 'bottom'):
    ax_main.spines[sp].set_color('#334155')
    ax_main.spines[sp].set_linewidth(0.8)

# ---------------------------------------------------------
# 4. Bottom-Left: Residual vs Actual
# ---------------------------------------------------------
ax_res.set_axisbelow(True)
ax_res.grid(True, linestyle='--', linewidth=0.55, alpha=0.28, color='#8a94a6')

ax_res.axhspan(low_b, high_b, color=C_CAL, alpha=0.10, zorder=1, edgecolor='none')
ax_res.axhspan(-3.0, 3.0, color=C_CAL, alpha=0.18, zorder=1.4, edgecolor='none')
ax_res.axhline(0, linestyle='--', linewidth=1.0, color='#334155', zorder=2)

ax_res.scatter(x_tr, res_tr, s=22, facecolors='white', edgecolors=C_TRAIN,
               linewidths=0.9, alpha=0.95, zorder=4)
ax_res.scatter(x_te, res_te, s=20, facecolors=C_TEST, edgecolors=C_TEST,
               linewidths=0.7, alpha=0.88, zorder=5)
ax_res.scatter(x_te[out_mask], res_te[out_mask], s=78, facecolors='none',
               edgecolors=C_OUT, linewidths=1.2, zorder=6)

ax_res.set_ylim(-17, 17)
ax_res.set_yticks([-10, 0, 10])
ax_res.set_xticks([20, 40, 60, 80, 100])
ax_res.set_ylabel('残差  (MW)', fontsize=10.5, labelpad=6, color='#1e293b')
ax_res.set_xlabel('实际出力  (MW)', fontsize=10.5, labelpad=6, color='#1e293b')
ax_res.tick_params(axis='both', labelsize=8.8, length=3.2, pad=3, colors='#334155')
for sp in ('top', 'right'):
    ax_res.spines[sp].set_visible(False)
for sp in ('left', 'bottom'):
    ax_res.spines[sp].set_color('#334155')
    ax_res.spines[sp].set_linewidth(0.8)

# ---------------------------------------------------------
# 5. Bottom-Right: Marginal Residual Histogram
# ---------------------------------------------------------
bins = np.linspace(-16, 16, 19)
ax_hist.set_axisbelow(True)
ax_hist.axhspan(low_b, high_b, color=C_CAL, alpha=0.10, zorder=1, edgecolor='none')
ax_hist.axhspan(-3.0, 3.0, color=C_CAL, alpha=0.18, zorder=1.4, edgecolor='none')
ax_hist.axhline(0, linestyle='--', linewidth=1.0, color='#334155', zorder=2)

ax_hist.hist(res_tr, bins=bins, orientation='horizontal',
             color=C_TRAIN, alpha=0.35, edgecolor=C_TRAIN,
             linewidth=0.9, histtype='stepfilled', zorder=3)
ax_hist.hist(res_tr, bins=bins, orientation='horizontal',
             color='none', edgecolor=C_TRAIN,
             linewidth=0.9, histtype='step', zorder=3.4)
ax_hist.hist(res_te, bins=bins, orientation='horizontal',
             color=C_TEST, alpha=0.40, edgecolor=C_TEST,
             linewidth=1.0, histtype='stepfilled', zorder=4)
ax_hist.hist(res_te, bins=bins, orientation='horizontal',
             color='none', edgecolor=C_TEST,
             linewidth=1.0, histtype='step', zorder=4.4)

ax_hist.text(1.05, high_b, '+6.5', transform=ax_hist.get_yaxis_transform(),
             fontsize=6.8, color='#475569', va='center', ha='left')
ax_hist.text(1.05, low_b, '−8.5', transform=ax_hist.get_yaxis_transform(),
             fontsize=6.8, color='#475569', va='center', ha='left')

ax_hist.set_xlabel('频数', fontsize=9.5, labelpad=5, color='#1e293b')
ax_hist.tick_params(axis='x', labelsize=8.2, length=3, pad=3, colors='#334155')
ax_hist.tick_params(axis='y', labelleft=False, length=0)
for sp in ('top', 'right', 'left'):
    ax_hist.spines[sp].set_visible(False)
ax_hist.spines['bottom'].set_color('#334155')
ax_hist.spines['bottom'].set_linewidth(0.8)

# ---------------------------------------------------------
# 6. Legend (single, frameless, placed above main panel)
# ---------------------------------------------------------
handles = [
    mlines.Line2D([], [], marker='o', linestyle='none', markersize=6,
                  markerfacecolor='white', markeredgecolor=C_TRAIN,
                  markeredgewidth=1.0, label='训练集样本'),
    mlines.Line2D([], [], marker='o', linestyle='none', markersize=6,
                  markerfacecolor=C_TEST, markeredgecolor=C_TEST,
                  markeredgewidth=0.8, label='测试集样本'),
    mlines.Line2D([], [], linestyle='-', linewidth=1.6, color=C_CAL,
                  label='校准回归线 / 预测带'),
    mlines.Line2D([], [], linestyle='--', linewidth=1.1, color='#334155',
                  label='理想 1:1 参考'),
    mlines.Line2D([], [], marker='o', linestyle='none', markersize=8,
                  markerfacecolor='none', markeredgecolor=C_OUT,
                  markeredgewidth=1.2, label='极端尾部事件 (|残差| 越界)'),
]
ax_main.legend(
    handles=handles, loc='lower right', frameon=False,
    fontsize=7.8, handlelength=1.9, labelspacing=0.35,
    borderaxespad=0.4, ncol=1, labelcolor='#1e293b'
)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')