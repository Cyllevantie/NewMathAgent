import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.ticker import ScalarFormatter
from scipy.stats import gaussian_kde

# 原生配色接口（含回退机制，保证脚本自包含可运行）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#2f598f', '#5c8dc2', '#f4a582',
        '#d6604d', '#9e1b24', '#6baed6'
    ]
    CMAP = plt.get_cmap('coolwarm')

# ------------------------------------------------------------------
# 全局出版级样式设定
# ------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.major.width'] = 0.75
plt.rcParams['ytick.major.width'] = 0.75
plt.rcParams['xtick.minor.width'] = 0.55
plt.rcParams['ytick.minor.width'] = 0.55
plt.rcParams['xtick.major.size'] = 4.0
plt.rcParams['ytick.major.size'] = 4.0
plt.rcParams['xtick.minor.size'] = 2.4
plt.rcParams['ytick.minor.size'] = 2.4
plt.rcParams['axes.labelsize'] = 10.0
plt.rcParams['xtick.labelsize'] = 8.8
plt.rcParams['ytick.labelsize'] = 8.8
plt.rcParams['legend.fontsize'] = 8.5

rng = np.random.default_rng(42)

# ------------------------------------------------------------------
# 原创科研题材数据合成：流域水库防洪与生态流量评估
# ------------------------------------------------------------------

x_cluster1 = rng.beta(2.2, 4.8, 26) * 1.15
x_cluster2 = 1.45 + rng.beta(3.2, 3.8, 42) * 0.85
x_tail = rng.uniform(2.25, 2.88, 7)
x_data = np.concatenate([x_cluster1, x_cluster2, x_tail])
x_data = np.clip(x_data, 0.02, 2.92)

anchor_x = np.array([0.05, 0.18, 0.35, 0.52, 0.68, 1.18, 1.45,
                     1.82, 1.96, 2.08, 2.26, 2.38, 2.69, 2.85])
anchor_y = np.array([24.0, 33.0, 52.0, 31.0, 103.0, 78.0, 83.0,
                     42.0, 25.0, 45.0, 86.0, 51.0, 126.0, 92.0])
n_anchor = len(anchor_x)
n_rand = len(x_data) - n_anchor
x_data = np.concatenate([x_data[:n_rand], anchor_x])

y_base = np.where(
    x_data < 1.0,
    rng.lognormal(mean=np.log(46), sigma=0.34, size=len(x_data)),
    np.where(
        x_data < 2.1,
        rng.lognormal(mean=np.log(63), sigma=0.30, size=len(x_data)),
        rng.lognormal(mean=np.log(72), sigma=0.36, size=len(x_data))
    )
)
mid_idx = np.where((x_data > 1.1) & (x_data < 1.8))[0]
y_base[mid_idx[:5]] = [88, 95, 105, 112, 84]
high_idx = np.argsort(y_base)[-9:]
y_base[high_idx] = [118, 126, 135, 142, 155, 168, 176, 185, 108]
low_idx = np.argsort(y_base)[:5]
y_base[low_idx] = [23.5, 25.2, 28.5, 29.8, 31.5]

y_data = np.clip(y_base, 21.5, 195.0)
y_data[-n_anchor:] = anchor_y

xerr = rng.uniform(0.065, 0.20, size=len(x_data))
yerr = y_data * rng.uniform(0.12, 0.27, size=len(x_data))
yerr = np.minimum(yerr, y_data - 10.0)

color_idx = np.zeros(len(x_data), dtype=int)
for i in range(len(x_data)):
    r = rng.random()
    if r < 0.34:
        color_idx[i] = rng.choice([0, 1, 2, 3])
    elif r < 0.72:
        color_idx[i] = rng.choice([4, 5, 6])
    elif r < 0.90:
        color_idx[i] = rng.choice([5, 6, 7])
    elif r < 0.97:
        color_idx[i] = rng.choice([7, 8])
    else:
        color_idx[i] = 9

shape_idx = np.zeros(len(x_data), dtype=int)
for i in range(len(x_data)):
    if y_data[i] > 100:
        shape_idx[i] = rng.choice([1, 2, 2])
    elif y_data[i] < 36:
        shape_idx[i] = rng.choice([0, 1])
    else:
        shape_idx[i] = rng.choice([0, 0, 1, 2])

legend_safe_mask = (x_data > 2.25) & (y_data > 132)
y_data[legend_safe_mask] = 118.0
yerr[legend_safe_mask] = y_data[legend_safe_mask] * 0.18
shape_idx[legend_safe_mask] = 1
color_idx[legend_safe_mask] = 7

shape_idx[-1] = 0
shape_idx[-2] = 1
color_idx[-2] = 8
shape_idx[-3] = 0
shape_idx[-4] = 1
color_idx[-4] = 6
shape_idx[0] = 1
shape_idx[1] = 2
color_idx[1] = 0

class_colors = [
    '#2f598f', '#447eb8', '#6fa3d2', '#a7c8e4', '#f3c6b3',
    '#ef9b7e', '#e46e55', '#cf3c31', '#991d25', '#bdbdbd',
]
class_labels = [
    '源头区', '上游区', '中游区', '下游区', '湖泊区',
    '湿地区', '河口区', '城镇区', '暴雨区', '未知'
]
cmap_disc = ListedColormap(class_colors)
norm_disc = BoundaryNorm(np.arange(-0.5, 10.5, 1.0), cmap_disc.N)

fig = plt.figure(figsize=(7.6, 8.9), facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    2, 2,
    height_ratios=[0.43, 1.0],
    width_ratios=[1.0, 0.042],
    wspace=0.055,
    hspace=0.045,
    left=0.125,
    right=0.855,
    top=0.955,
    bottom=0.085
)

ax_top = fig.add_subplot(gs[0, 0])
ax_bot = fig.add_subplot(gs[1, 0], sharex=ax_top)
cax = fig.add_subplot(gs[1, 1])

# ------------------------------------------------------------------
# 面板 (a)：边际直方图 + KDE
# ------------------------------------------------------------------
bins = np.arange(0.0, 3.01, 0.15)
counts, bin_edges, patches = ax_top.hist(
    x_data,
    bins=bins,
    color='#ecc1ba',
    edgecolor='#ffffff',
    linewidth=0.65,
    zorder=2
)

ax_top.set_xlim(0.0, 3.0)
ax_top.set_ylim(0.0, 7.6)
ax_top.set_yticks([0, 2, 4, 6])
ax_top.set_xticklabels([])
ax_top.tick_params(axis='x', which='both', labelbottom=False)
ax_top.set_ylabel('频数', labelpad=6)

# KDE 曲线（右轴）
kde = gaussian_kde(x_data, bw_method=0.28)
xs_kde = np.linspace(0.0, 3.0, 400)
kde_vals = kde(xs_kde)
ax_top_r = ax_top.twinx()
ax_top_r.plot(xs_kde, kde_vals, color='#2f598f', linewidth=1.4, zorder=4)
ax_top_r.fill_between(xs_kde, kde_vals, color='#2f598f', alpha=0.10, zorder=1)
ax_top_r.set_ylim(0.0, kde_vals.max() * 1.25)
ax_top_r.set_yticks([])
ax_top_r.spines['right'].set_visible(False)
ax_top_r.spines['top'].set_visible(False)
ax_top_r.spines['left'].set_visible(False)

ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.tick_params(axis='y', direction='in', pad=3)

# ------------------------------------------------------------------
# 面板 (b)：主散点图（对数纵轴）
# ------------------------------------------------------------------
markers = {0: 'o', 1: 's', 2: 'D'}
sizes = {0: 46, 1: 52, 2: 58}

for i in range(len(x_data)):
    ax_bot.errorbar(
        x_data[i], y_data[i],
        xerr=xerr[i], yerr=yerr[i],
        fmt='none',
        ecolor='#9a9a9a',
        elinewidth=0.55,
        capsize=1.6,
        capthick=0.55,
        alpha=0.55,
        zorder=2
    )

for s_code in [0, 1, 2]:
    mask = shape_idx == s_code
    if np.any(mask):
        ax_bot.scatter(
            x_data[mask], y_data[mask],
            c=[class_colors[c] for c in color_idx[mask]],
            marker=markers[s_code],
            s=sizes[s_code],
            edgecolors='#4a4a4a',
            linewidths=0.45,
            alpha=0.92,
            zorder=3
        )

ax_bot.set_yscale('log')
ax_bot.set_xlim(0.0, 3.0)
ax_bot.set_ylim(18.0, 230.0)
ax_bot.set_yticks([20, 30, 50, 80, 120, 180])
ax_bot.yaxis.set_major_formatter(ScalarFormatter())
ax_bot.yaxis.set_minor_formatter(ScalarFormatter())
ax_bot.set_xlabel('水库运行年限（十年）', labelpad=6)
ax_bot.set_ylabel('入库洪峰削减模数 (m³/s)', labelpad=6)
ax_bot.grid(True, which='major', linestyle='--', linewidth=0.4,
            color='#cfcfcf', alpha=0.7, zorder=0)
ax_bot.grid(True, which='minor', linestyle=':', linewidth=0.3,
            color='#e0e0e0', alpha=0.5, zorder=0)
ax_bot.spines['top'].set_visible(False)
ax_bot.spines['right'].set_visible(False)
ax_bot.tick_params(axis='both', direction='in', pad=3)

# ------------------------------------------------------------------
# 右侧离散色标
# ------------------------------------------------------------------
cb = plt.colorbar(
    plt.cm.ScalarMappable(norm=norm_disc, cmap=cmap_disc),
    cax=cax,
    orientation='vertical',
    ticks=np.arange(10)
)
cb.set_label('水文生态分区', labelpad=8)
cb.ax.set_yticklabels(class_labels, fontsize=7.5)
cb.outline.set_linewidth(0.6)
cb.ax.tick_params(width=0.5, length=2.5)

# ------------------------------------------------------------------
# 图例：库容等级（形状）
# ------------------------------------------------------------------
shape_handles = [
    Line2D([0], [0], marker='o', color='none', markerfacecolor='#cccccc',
           markeredgecolor='#4a4a4a', markersize=7, label='<1 亿m³'),
    Line2D([0], [0], marker='s', color='none', markerfacecolor='#cccccc',
           markeredgecolor='#4a4a4a', markersize=7, label='1–10 亿m³'),
    Line2D([0], [0], marker='D', color='none', markerfacecolor='#cccccc',
           markeredgecolor='#4a4a4a', markersize=7, label='>10 亿m³'),
]
leg = ax_bot.legend(
    handles=shape_handles,
    title='库容等级',
    loc='upper right',
    frameon=True,
    framealpha=0.92,
    edgecolor='#b0b0b0',
    borderpad=0.5,
    handletextpad=0.4,
    labelspacing=0.35,
    fontsize=8.0,
    title_fontsize=8.5
)
leg.get_frame().set_linewidth(0.6)

# 面板标注
ax_top.text(-0.10, 1.02, '(a)', transform=ax_top.transAxes,
            fontsize=11, fontweight='bold', va='bottom', ha='left')
ax_bot.text(-0.10, 1.01, '(b)', transform=ax_bot.transAxes,
            fontsize=11, fontweight='bold', va='bottom', ha='left')

plt.savefig('rc_131_scatter_r0.png', dpi=300, bbox_inches='tight')
plt.show()