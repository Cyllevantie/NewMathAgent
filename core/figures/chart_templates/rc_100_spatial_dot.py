import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap

# 原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# 固定随机种子保证完全可复现
np.random.seed(42)

# 获取原生动态配色与色图
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 字体与全局出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'

# ==========================================
# 1. 流域水库防洪与生态流量评估数据构造
# ==========================================
# 18 个水文-生态评估单元
units = [
    '上池 A', '上池 B', '上池 C', '上池 D',
    '水体调蓄区', '深水取水口', '湿地滩涂区',
    '支流汇口 B', '支流汇口 A', '生态涵养区',
    '库湾缓流区', '消落带北区', '消落带南区',
    '过渡滞洪区', '回水淹没区', '感潮河段',
    '下游浅滩', '坝下泄水区'
]
n_units = len(units)

# 9 个调度响应指标 (G1-G9)
indicators = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'G8', 'G9']
n_ind = len(indicators)

# --- (a) 信号得分：流量保障与邻近度的相关系数 ---
corr_wild = np.array([
    -0.25, -0.12, 0.28, 0.15, 0.26,
    0.02, -0.08, -0.24, -0.30, -0.04,
    -0.21, -0.16, -0.26, -0.22, -0.19,
    -0.27, -0.28, -0.18
])
corr_opt = np.array([
    -0.16, 0.02, 0.31, 0.22, 0.29,
    0.11, 0.05, -0.15, -0.22, 0.06,
    -0.08, -0.04, -0.14, -0.10, -0.06,
    -0.16, -0.17, -0.09
])
err_wild = np.full(n_units, 0.018)
err_opt = np.full(n_units, 0.015)

# --- (b) 气泡矩阵：保障比例(大小)与平均表达(颜色) ---
sizes = np.random.uniform(18, 68, (n_units, n_ind))
for i in range(n_units):
    for j in range(n_ind):
        if (i + j) % 4 == 0:
            sizes[i, j] = np.clip(sizes[i, j] * 1.3, 22, 76)
        if i == 3 and j in [0, 3, 5]:
            sizes[i, j] = np.clip(sizes[i, j] * 1.28, 28, 78)

expr = np.random.uniform(0.15, 1.85, (n_units, n_ind))
high_pts = [
    (3, 0), (5, 3), (6, 3), (8, 2), (9, 3),
    (9, 4), (10, 3), (11, 2), (11, 4), (13, 3),
    (14, 2), (14, 3), (15, 0), (15, 1), (16, 2),
    (16, 3), (17, 2), (17, 4)
]
for (r, c) in high_pts:
    expr[r, c] = np.random.uniform(1.75, 2.35)
low_pts = [(0, 5), (2, 6), (4, 7), (7, 8), (12, 6), (15, 7)]
for (r, c) in low_pts:
    expr[r, c] = np.random.uniform(0.05, 0.32)

# --- (c) 邻近指标：KS 统计量堆叠条形图 ---
# 蓝：更远；橙：更近；灰：相近
ks_far = np.array([
    0.015, 0.010, 0.012, 0.145, 0.055,
    0.030, 0.040, 0.150, 0.008, 0.025,
    0.060, 0.085, 0.045, 0.135, 0.115,
    0.048, 0.095, 0.075
])
ks_near = np.array([
    0.045, 0.012, 0.050, 0.055, 0.115,
    0.035, 0.025, 0.010, 0.025, 0.055,
    0.010, 0.062, 0.085, 0.065, 0.095,
    0.078, 0.185, 0.078
])
ks_sim = np.array([
    0.012, 0.010, 0.008, 0.060, 0.018,
    0.168, 0.025, 0.012, 0.010, 0.020,
    0.015, 0.032, 0.040, 0.032, 0.045,
    0.025, 0.030, 0.018
])

# ==========================================
# 2. 画布与 GridSpec 精确布局（充分留白防止重叠）
# ==========================================
fig = plt.figure(figsize=(15.0, 10.2), dpi=200, facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    1, 3,
    width_ratios=[1.30, 1.40, 0.85],
    wspace=0.08,
    left=0.11, right=0.97, top=0.88, bottom=0.22
)

ax_a = fig.add_subplot(gs[0])
ax_b = fig.add_subplot(gs[1])
ax_c = fig.add_subplot(gs[2])

y_pos = np.arange(n_units)

# 统一 Y 轴坐标与网格线
for ax in [ax_a, ax_b, ax_c]:
    ax.set_facecolor('#FFFFFF')
    ax.set_ylim(n_units - 0.35, -0.65)
    ax.set_yticks(y_pos)
    ax.tick_params(axis='y', length=0, labelsize=10.5, pad=6)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    for y in y_pos:
        ax.axhline(y, color='#ECECEC', linewidth=0.6, zorder=0)

ax_a.set_yticklabels(units, fontweight='normal')
ax_b.set_yticklabels([])
ax_c.set_yticklabels([])

# 配色体系定义（绑定原生 CMAP / PALETTE 并保持高阶出版质感）
col_black = '#141414'
col_blue = '#2E7EBB'
col_dot_edge = '#543A28'
col_far = '#5B9BD5'
col_near = '#ED7D31'
col_sim = '#A5A5A5'

# 气泡表达连续色图（绑定 CMAP 色系渐变）
if isinstance(CMAP, LinearSegmentedColormap):
    base_colors = [CMAP(v) for v in np.linspace(0.05, 0.95, 6)]
    dot_cmap = LinearSegmentedColormap.from_list('expr_cmap_bound', base_colors)
else:
    dot_cmap = LinearSegmentedColormap.from_list(
        'expr_cmap',
        ['#F7F7F2', '#FCE7B2', '#F7B963', '#E37A35', '#B03020', '#630A0A']
    )

# 背景淡灰区域（面板 a 与 b）
ax_a.add_patch(
    plt.Rectangle((-0.34, -0.65), 0.80, n_units + 0.3, transform=ax_a.transData,
                  color='#FAFAFA', zorder=-1, clip_on=True)
)
ax_b.add_patch(
    plt.Rectangle((-0.5, -0.65), n_ind, n_units + 0.3, transform=ax_b.transData,
                  color='#FAFAFA', zorder=-1, clip_on=True)
)

# ==========================================
# 3. 面板 (a): 信号得分（主均值 + 误差棒点图）
# ==========================================
ax_a.hlines(
    y_pos, corr_wild - err_wild, corr_wild + err_wild,
    color='#555555', linewidth=1.15, alpha=0.85, zorder=2
)
ax_a.hlines(
    y_pos + 0.18, corr_opt - err_opt, corr_opt + err_opt,
    color='#7BB2D9', linewidth=0.95, alpha=0.80, zorder=2
)

ax_a.scatter(
    corr_wild, y_pos, s=26, color=col_black,
    edgecolors='white', linewidths=0.45, zorder=3
)
ax_a.scatter(
    corr_opt, y_pos + 0.18, s=24, color=col_blue,
    edgecolors='white', linewidths=0.45, zorder=3
)

ax_a.set_xlim(-0.34, 0.46)
ax_a.set_xticks([-0.2, 0.0, 0.2, 0.4])
ax_a.set_xticklabels(['-0.2', '0.0', '0.2', '0.4'], fontsize=10)
ax_a.set_xlabel('流量保障与邻近度的相关系数', fontsize=11, labelpad=8)

# 面板角标 (a)
ax_a.text(
    -0.32, 1.045, '(a) 信号得分',
    transform=ax_a.transAxes, fontsize=13, fontweight='bold',
    ha='left', va='bottom', color='#111111'
)

# ==========================================
# 4. 面板 (b): 水库调度指标气泡矩阵（大小+颜色双编码）
# ==========================================
x_b = np.arange(n_ind)

for i in range(n_units):
    for j in range(n_ind):
        s_val = sizes[i, j]
        c_val = np.clip(expr[i, j] / 2.4, 0.0, 1.0)
        ax_b.scatter(
            x_b[j], i, s=s_val,
            c=[dot_cmap(c_val)],
            edgecolors=col_dot_edge,
            linewidths=0.75,
            alpha=0.95,
            zorder=3
        )

# 分组竖向虚线（第 3 列后分隔）
ax_b.axvline(2.5, color='#CCCCCC', linestyle='--', linewidth=1.0, zorder=1)

ax_b.set_xlim(-0.55, n_ind - 0.45)
ax_b.set_xticks(x_b)
ax_b.set_xticklabels(indicators, fontsize=10)
ax_b.set_xlabel('调度响应与生态指标', fontsize=11, labelpad=8)
ax_b.spines['left'].set_visible(False)
ax_b.tick_params(axis='y', length=0)

# 顶部双分组标签
ax_b.text(
    0.18, 1.015, '基流泄放', transform=ax_b.transAxes,
    fontsize=11, fontweight='bold', ha='center', va='bottom', color='#333333'
)
ax_b.text(
    0.78, 1.015, '生态维持', transform=ax_b.transAxes,
    fontsize=11, fontweight='bold', ha='center', va='bottom', color='#333333'
)
ax_b.plot([0.03, 0.33], [1.005, 1.005], transform=ax_b.transAxes, color='#222222', lw=1.1, clip_on=False)
ax_b.plot([0.40, 0.98], [1.005, 1.005], transform=ax_b.transAxes, color='#222222', lw=1.1, clip_on=False)

# 面板角标 (b)
ax_b.text(
    -0.12, 1.045, '(b) 生态指标响应',
    transform=ax_b.transAxes, fontsize=13, fontweight='bold',
    ha='left', va='bottom', color='#111111'
)

# ==========================================
# 5. 面板 (c): 邻近指标（水平堆叠条形图）
# ==========================================
bar_h = 0.56

# 堆叠绘制（更远、更近、相近）
left_near = ks_far
left_sim = ks_far + ks_near

ax_c.barh(
    y_pos, ks_far, height=bar_h, left=0.0,
    color=col_far, edgecolor='none', alpha=0.92, zorder=3
)
ax_c.barh(
    y_pos, ks_near, height=bar_h, left=left_near,
    color=col_near, edgecolor='none', alpha=0.92, zorder=3
)
ax_c.barh(
    y_pos, ks_sim, height=bar_h, left=left_sim,
    color=col_sim, edgecolor='none', alpha=0.92, zorder=3
)

ax_c.set_xlim(0.0, 0.22)
ax_c.set_xticks([0.0, 0.1, 0.2])
ax_c.set_xticklabels(['0.0', '0.1', '0.2'], fontsize=10)
ax_c.set_xlabel('KS 统计量', fontsize=11, labelpad=8)
ax_c.spines['left'].set_visible(False)
ax_c.tick_params(axis='y', length=0)

# 面板角标 (c)
ax_c.text(
    -0.16, 1.045, '(c) 邻近变化',
    transform=ax_c.transAxes, fontsize=13, fontweight='bold',
    ha='left', va='bottom', color='#111111'
)

# ==========================================
# 6. 底部整洁复合图例区（独立安全留白，零重叠）
# ==========================================
# 6.1 左下角连续色标：平均表达
cax = fig.add_axes([0.11, 0.075, 0.125, 0.020], facecolor='#FFFFFF')
norm_cb = plt.Normalize(vmin=0.0, vmax=2.4)
cb = plt.colorbar(
    plt.cm.ScalarMappable(norm=norm_cb, cmap=dot_cmap),
    cax=cax, orientation='horizontal'
)
cb.outline.set_visible(False)
cb.set_ticks([0.0, 1.0, 2.0])
cb.set_ticklabels(['0', '1', '2'], fontsize=9.5)
cax.tick_params(length=2, pad=2, colors='#222222')
fig.text(0.11, 0.042, '平均表达', fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

# 6.2 中左图例：调度情景（野生型 / 最优型）
leg_x1 = 0.305
fig.text(leg_x1, 0.095, '调度情景', fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

h_wild = Line2D([0], [0], marker='o', color='none', markerfacecolor=col_black,
                markeredgecolor='none', markersize=7, label='基准情景')
h_opt = Line2D([0], [0], marker='o', color='none', markerfacecolor=col_blue,
               markeredgecolor='none', markersize=7, label='优化调度')

leg1 = fig.legend(
    handles=[h_wild, h_opt],
    loc='lower left', bbox_to_anchor=(leg_x1 - 0.005, 0.042),
     frameon=False, fontsize=10, ncol=2,
    handletextpad=0.4, columnspacing=1.0, borderaxespad=0.0
)

# 6.3 中间图例：调度保障比例（气泡尺寸）
leg_x2 = 0.460
fig.text(leg_x2, 0.095, '保障比例', fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

size_handles = [
    plt.scatter([], [], s=22, facecolors='#F7F7F2', edgecolors=col_dot_edge, linewidths=0.8, label='10%'),
    plt.scatter([], [], s=48, facecolors='#F7F7F2', edgecolors=col_dot_edge, linewidths=0.8, label='40%'),
    plt.scatter([], [], s=82, facecolors='#F7F7F2', edgecolors=col_dot_edge, linewidths=0.8, label='70%')
]
leg2 = fig.legend(
    handles=size_handles,
    loc='lower left', bbox_to_anchor=(leg_x2 - 0.005, 0.038),
    frameon=False, fontsize=10, ncol=3,
    handletextpad=0.4, columnspacing=1.0, borderaxespad=0.0
)

# 6.4 右侧图例：邻近分类（更远 / 更近 / 相近）
leg_x3 = 0.655
fig.text(leg_x3, 0.095, '邻近类别', fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

bar_handles = [
    plt.Rectangle((0, 0), 1, 1, facecolor=col_far, edgecolor='none', label='更远'),
    plt.Rectangle((0, 0), 1, 1, facecolor=col_near, edgecolor='none', label='更近'),
    plt.Rectangle((0, 0), 1, 1, facecolor=col_sim, edgecolor='none', label='相近')
]
leg3 = fig.legend(
    handles=bar_handles,
    loc='lower left', bbox_to_anchor=(leg_x3 - 0.005, 0.038),
    frameon=False, fontsize=10, ncol=3,
    handlelength=1.2, handletextpad=0.4, columnspacing=1.0, borderaxespad=0.0
)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")