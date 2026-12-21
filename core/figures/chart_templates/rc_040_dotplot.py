import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize, LinearSegmentedColormap

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Fonts
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'Noto Sans SC', 'Source Han Sans SC',
    'PingFang SC', 'Heiti SC', 'Microsoft YaHei', 'SimHei',
    'WenQuanYi Micro Hei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

# ----------------------------------------------------------------------------
# Live palette
# ----------------------------------------------------------------------------
PALETTE = get_palette('auto')

def _hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

# Sequential colormap built from PALETTE[0] -> white blend
_c1 = _hex_to_rgb(PALETTE[0])
_c0 = (1.0, 1.0, 1.0)
_c2 = _hex_to_rgb(PALETTE[1])
CMAP = LinearSegmentedColormap.from_list(
    'palette_seq', [_c0, _c1, _c2], N=256
)

# ----------------------------------------------------------------------------
# Synthetic data: 光伏风电出力预测模型多指标评测
# ----------------------------------------------------------------------------
np.random.seed(20240611)

# X axis: evaluation metrics / forecast horizons
metric_cols = [
    'MAPE\n日前', 'MAPE\n日内', 'RMSE\n日前', 'RMSE\n日内', 'MAE\n日前',
    'MAE\n日内', 'nRMSE', 'R²', 'Skill', 'Bias', 'PeakErr', 'RampErr'
]
n_cols = len(metric_cols)

# Y axis: models grouped into three blank-row-separated families
model_groups = [
    ('统计基线', ['持久化', 'ARIMA', '季节朴素']),
    ('机器学习', ['SVR', '随机森林', 'XGBoost', 'LightGBM', 'CatBoost']),
    ('深度学习', ['LSTM', 'GRU', 'TCN', 'Transformer', 'PatchTST', 'N-BEATS'])
]

model_labels = []
group_blank_after = set()
_y_cursor = 0.0
for gi, (gname, members) in enumerate(model_groups):
    for m in members:
        model_labels.append(m)
        _y_cursor -= 1.0
    if gi < len(model_groups) - 1:
        _y_cursor -= 1.0
        group_blank_after.add(len(model_labels) - 1)

n_rows = len(model_labels)
row_ys = np.zeros(n_rows)
_cur = 0.0
for r in range(n_rows):
    row_ys[r] = _cur
    _cur -= 1.0
    if r in group_blank_after:
        _cur -= 1.0

# Coverage (% of test windows where metric valid) and normalized score
coverage = np.full((n_rows, n_cols), 18.0)
score = np.full((n_rows, n_cols), 0.0)

rng = np.random.default_rng(20240611)
for r in range(n_rows):
    for c in range(n_cols):
        base_cov = rng.uniform(25.0, 95.0)
        base_score = rng.uniform(0.15, 1.0)
        if r >= 8:
            base_cov = min(98.0, base_cov + 12.0)
            base_score = min(1.0, base_score + 0.15)
        coverage[r, c] = base_cov
        score[r, c] = base_score

# Sparse mask: keep ~55% cells above threshold, rest default tiny
for r in range(n_rows):
    for c in range(n_cols):
        if rng.random() < 0.42:
            coverage[r, c] = 18.0
            score[r, c] = 0.0

# Emphasize a few strong cells deterministically
strong = {
    (11, 7): 96, (11, 8): 92, (10, 7): 90, (9, 8): 88,
    (7, 7): 85, (6, 8): 82, (4, 7): 80, (12, 8): 78,
    (13, 7): 76, (2, 7): 70, (1, 8): 68, (0, 7): 62
}
for (r, c), cov in strong.items():
    coverage[r, c] = cov
    score[r, c] = min(1.0, cov / 100.0 + 0.05)

# ----------------------------------------------------------------------------
# Figure
# ----------------------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.6), dpi=150, facecolor='white')
ax = fig.add_axes([0.17, 0.20, 0.66, 0.72])

norm = Normalize(vmin=0.0, vmax=1.0)
sizes = ((coverage / 100.0) ** 1.3) * 190.0

xs = np.tile(np.arange(n_cols), n_rows)
ys = np.repeat(row_ys, n_cols)

sc = ax.scatter(
    xs, ys,
    s=sizes.ravel(),
    c=score.ravel(),
    cmap=CMAP, norm=norm,
    edgecolors='#334155', linewidths=0.4,
    zorder=3
)

# Spines
ax.spines['left'].set_visible(True)
ax.spines['left'].set_color('#334155')
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_visible(True)
ax.spines['bottom'].set_color('#334155')
ax.spines['bottom'].set_linewidth(0.8)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# Limits
y_top = row_ys[0] + 0.8
y_bot = row_ys[-1] - 0.8
ax.set_xlim(-0.6, n_cols - 0.4)
ax.set_ylim(y_bot, y_top)

# Grid
ax.set_axisbelow(True)
ax.grid(True, linestyle='--', linewidth=0.5, color='#94A3B8', alpha=0.28)

# Y ticks
ax.set_yticks(row_ys)
ax.set_yticklabels(model_labels, fontsize=9.0, color='#334155')
ax.tick_params(axis='y', which='major', length=3.0, width=0.8,
               color='#334155', pad=4)

# X ticks
ax.set_xticks(np.arange(n_cols))
ax.set_xticklabels(metric_cols, rotation=0, fontsize=8.5, color='#334155')
ax.tick_params(axis='x', which='major', length=3.0, width=0.8,
               color='#334155', pad=5)

# Colorbar
cax = fig.add_axes([0.87, 0.54, 0.030, 0.30])
cbar = fig.colorbar(sc, cax=cax, orientation='vertical')
cbar.set_ticks([0.0, 0.5, 1.0])
cbar.ax.set_yticklabels(['0.0', '0.5', '1.0'], fontsize=8.5, color='#334155')
cbar.ax.tick_params(length=0, pad=3)
cbar.outline.set_edgecolor('#94A3B8')
cbar.outline.set_linewidth(0.5)
cax.text(-0.25, 1.06, '标准化\n精度', transform=cax.transAxes,
         ha='center', va='bottom', fontsize=9.0, color='#334155',
         linespacing=1.15)

# Size legend (frameless, no box)
lax = fig.add_axes([0.80, 0.13, 0.18, 0.30])
lax.set_xlim(0, 1)
lax.set_ylim(0, 1)
lax.axis('off')

lax.text(0.45, 0.98, '窗口覆盖率', ha='center', va='top',
         fontsize=9.0, color='#334155')

legend_pcts = [20, 40, 60, 80, 100]
legend_ys = np.linspace(0.78, 0.10, len(legend_pcts))
for p, ly in zip(legend_pcts, legend_ys):
    s_val = ((p / 100.0) ** 1.3) * 190.0
    lax.scatter([0.22], [ly], s=s_val, facecolors='white',
                edgecolors='#334155', linewidths=0.7, clip_on=False)
    lax.text(0.50, ly, f'{p}%', ha='left', va='center',
             fontsize=8.5, color='#334155')

# Subtle group separators (dashed horizontal rules in blank rows)
for r in range(n_rows - 1):
    if r in group_blank_after:
        y_sep = 0.5 * (row_ys[r] + row_ys[r + 1])
        ax.axhline(y_sep, color='#CBD5E1', linestyle='--',
                   linewidth=0.6, alpha=0.55, zorder=1)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')