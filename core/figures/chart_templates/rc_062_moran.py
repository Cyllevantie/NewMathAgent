import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# ==============================================================================
# 0. 原生动态配色接口与全局版式配置
# ==============================================================================
from core.figures.plot_utils import get_palette, get_colormap

PALETTE = get_palette('auto')
CMAP = get_colormap()

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#222222'
plt.rcParams['axes.linewidth'] = 0.8

np.random.seed(42)

# 提取主色系（确保离散分组严格取自 PALETTE[0..5]）
COL_POS = PALETTE[0]      # 正相关显著 (LISA P < 0.05 正相关) / 观测值线
COL_NEG = PALETTE[1]      # 负相关显著 (LISA P < 0.05 负相关)
COL_HH = PALETTE[0]       # HH 象限角标
COL_LL = PALETTE[1]       # LL 象限角标
COL_LH = PALETTE[4]       # LH 象限角标
COL_HL = PALETTE[2]       # HL 象限角标
COL_NS = '#7A7A7A'        # 不显著中性灰
COL_FIT = '#1F1F1F'       # 拟合线
COL_BAND = '#D9D9D9'      # 置换 95% 置信带
COL_BAR = '#C6C6C6'       # 置换检验直方图
COL_OBS = COL_POS         # 观测值参考线（与正相关显著主色保持一致）

# ==============================================================================
# 1. 合成原创科研数据：城市微电网储能优化与碳排对比 (空间滞后 Moran's I)
#    严格保证四象限数量逻辑与显著性颜色映射一致：
#    HH = 16 (正相关显著), LH = 6 (负相关显著), LL = 12 (负相关显著), HL = 0
# ==============================================================================
n_hh = 16
n_ll = 12
n_lh = 6
n_hl = 0
n_ns = 30

# (1) HH 象限 (16个，正相关显著，位于第一象限 z>0, Wz>0)
z_hh = np.array([0.32, 0.48, 0.65, 0.82, 0.95, 1.18, 1.05, 0.58, 0.74, 1.32,
                 0.42, 0.88, 1.12, 1.45, 0.68, 1.25])
wz_hh = np.array([1.12, 0.68, 0.94, 0.62, 0.86, 0.76, 0.54, 0.42, 0.36, 0.90,
                  1.08, 0.60, 0.98, 0.84, 0.28, 0.72])

# (2) LL 象限 (12个，负相关显著，位于第三象限 z<0, Wz<0)
z_ll = np.array([-2.95, -1.65, -1.22, -0.95, -1.05, -1.15, -0.72, -0.85,
                 -1.38, -1.62, -1.12, -0.92])
wz_ll = np.array([-1.28, -1.32, -1.28, -0.78, -0.78, -1.42, -1.18, -1.22,
                  -1.12, -1.85, -1.35, -1.25])

# (3) LH 象限 (6个，负相关显著，位于第二象限 z<0, Wz>0)
z_lh = np.array([-0.62, -0.45, -0.28, -0.18, -0.35, -0.52])
wz_lh = np.array([0.66, 0.52, 0.71, 0.58, 0.65, 0.68])

# (4) 不显著点 (30个，空心灰圈，分布在零点附近及过渡区)
z_ns_pos = np.array([0.22, 0.35, 0.55, 0.42, 0.28, 0.72, 0.85, 0.15, 0.48, 0.32,
                     0.62, 0.18, 0.78, 0.25, 0.52])
wz_ns_pos = np.array([0.22, -0.08, 0.32, -0.12, 0.14, 0.26, 0.38, 0.08, -0.16, 0.18,
                      -0.05, 0.12, 0.28, -0.18, 0.15])
z_ns_neg = np.array([-0.12, -0.22, -0.32, -0.42, -0.25, -0.38, -0.18, -0.55,
                     -0.28, -0.15, -0.35, -0.45, -0.22, -0.30, -0.48])
wz_ns_neg = np.array([-0.22, 0.05, -0.15, -0.38, 0.12, -0.02, -0.28, -0.35,
                      0.08, -0.14, -0.25, -0.08, -0.18, -0.32, 0.02])

z_ns = np.concatenate([z_ns_pos, z_ns_neg])
wz_ns = np.concatenate([wz_ns_pos, wz_ns_neg])

# 严格校验四象限统计数
assert len(z_hh) == 16 and len(z_ll) == 12 and len(z_lh) == 6 and len(z_hh[wz_hh <= 0]) == 0

# 显著性正相关（HH）与负相关（LL + LH）分组索引
z_pos_sig, wz_pos_sig = z_hh, wz_hh
z_neg_sig = np.concatenate([z_ll, z_lh])
wz_neg_sig = np.concatenate([wz_ll, wz_lh])

z_all = np.concatenate([z_hh, z_ll, z_lh, z_ns])
wz_all = np.concatenate([wz_hh, wz_ll, wz_lh, wz_ns])

# 线性拟合与置信带
slope, intercept = np.polyfit(z_all, wz_all, 1)
target_I = 0.619
intercept = np.mean(wz_all) - target_I * np.mean(z_all)

z_grid = np.linspace(-3.25, 2.15, 200)
y_fit = intercept + target_I * z_grid
band_half_width = 0.14 + 0.145 * np.abs(z_grid - np.mean(z_all))
upper_band = y_fit + band_half_width * (1.12 - 0.04 * z_grid)
lower_band = y_fit - band_half_width * (0.92 + 0.05 * z_grid)

# 蒙特卡洛 999 次置换检验分布
np.random.seed(42)
perm_stats = np.random.normal(loc=-0.01, scale=0.115, size=999)
perm_stats = np.clip(perm_stats, -0.35, 0.31)

obs_I = target_I
obs_z = 5.58
obs_p = 0.001

# ==============================================================================
# 2. 画布与 GridSpec 精确布局 (双面板 + 顶部安全图例区)
# ==============================================================================
fig = plt.figure(figsize=(11.8, 6.6), facecolor='#FFFFFF', dpi=200)
gs = gridspec.GridSpec(
    1, 2,
    width_ratios=[3.15, 1.0],
    wspace=0.08,
    left=0.075, right=0.915, bottom=0.125, top=0.785
)

ax_a = fig.add_subplot(gs[0, 0])
ax_b = fig.add_subplot(gs[0, 1], sharey=ax_a)

# ==============================================================================
# 3. 面板 (a)：Moran's I 散点图
# ==============================================================================
# 3.1 置换 95% 置信带 + 零基准线 + 象限分割虚线
ax_a.fill_between(
    z_grid, lower_band, upper_band,
    color=COL_BAND, alpha=0.58, edgecolor='none', zorder=1
)
ax_a.axhline(0.0, color='#777777', linestyle='--', linewidth=0.85, zorder=2)
ax_a.axvline(0.0, color='#777777', linestyle='--', linewidth=0.85, zorder=2)

# 3.2 拟合斜率线
ax_a.plot(z_grid, y_fit, color=COL_FIT, linewidth=1.8, zorder=4)

# 3.3 散点：不显著(空心灰)、正相关显著(HH, 蓝/主色0)、负相关显著(LH+LL, 橙红/主色1)
s_size = 46
ax_a.scatter(
    z_ns, wz_ns, s=s_size, facecolors='#FFFFFF',
    edgecolors=COL_NS, linewidths=1.15, zorder=3
)
ax_a.scatter(
    z_pos_sig, wz_pos_sig, s=s_size + 6, facecolors=COL_POS,
    edgecolors='#163A5F', linewidths=0.85, alpha=0.88, zorder=5
)
ax_a.scatter(
    z_neg_sig, wz_neg_sig, s=s_size + 6, facecolors=COL_NEG,
    edgecolors='#7A3410', linewidths=0.85, alpha=0.88, zorder=5
)

# 3.4 四象限角标统计 (LH 6, HH 16, LL 12, HL 0) — 与数据严格一致
quad_font_left = dict(fontsize=12, fontweight='bold', ha='left', va='top')
quad_font_right = dict(fontsize=12, fontweight='bold', ha='right', va='top')
ax_a.text(-3.30, 1.38, 'LH 6', color=COL_NEG, **quad_font_left)
ax_a.text(1.68, 1.38, 'HH 16', color=COL_POS, **quad_font_right)

quad_bot_left = dict(fontsize=12, fontweight='bold', ha='left', va='bottom')
quad_bot_right = dict(fontsize=12, fontweight='bold', ha='right', va='bottom')
ax_a.text(-3.30, -2.30, 'LL 12', color=COL_NEG, **quad_bot_left)
ax_a.text(1.68, -2.30, 'HL 0', color=COL_HL, **quad_bot_right)

# 3.5 典型样本中文标签
ax_a.text(0.85, 1.13, '福建', fontsize=10.5, color='#1A1A1A', ha='center', va='bottom')
ax_a.text(1.50, 0.85, '浙江', fontsize=10.5, color='#1A1A1A', ha='left', va='bottom')
ax_a.text(1.48, 0.36, '安徽', fontsize=10.5, color='#1A1A1A', ha='left', va='center')
ax_a.text(-1.02, -0.50, '甘肃', fontsize=10.5, color='#1A1A1A', ha='right', va='top')
ax_a.text(-2.50, -1.05, '西藏', fontsize=10.5, color='#1A1A1A', ha='right', va='center')
ax_a.text(-1.15, -1.12, '云南', fontsize=10.5, color='#1A1A1A', ha='left', va='top')
ax_a.text(-1.35, -1.55, '青海', fontsize=10.5, color='#1A1A1A', ha='left', va='top')
ax_a.text(-1.40, -1.98, '新疆', fontsize=10.5, color='#1A1A1A', ha='left', va='center')

# 3.6 坐标轴范围、刻度与标签
ax_a.set_xlim(-3.45, 1.85)
ax_a.set_ylim(-2.40, 1.45)
ax_a.set_xticks([-3, -2, -1, 0, 1, 2])
ax_a.set_yticks([-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0])
ax_a.tick_params(axis='both', which='major', labelsize=10, direction='in', length=4, width=0.8, pad=5)
ax_a.set_xlabel('标准化变量 z', fontsize=11.5, labelpad=7, color='#111111')
ax_a.set_ylabel('空间滞后 Wz', fontsize=11.5, labelpad=7, color='#111111')

ax_a.spines['top'].set_visible(False)
ax_a.spines['right'].set_visible(False)

# 左上面板角标 (a)
ax_a.text(-0.095, 1.055, '(a)', transform=ax_a.transAxes, fontsize=13, fontweight='bold', va='top', ha='left')

# ==============================================================================
# 4. 面板 (b)：蒙特卡洛 999 次置换检验直方图 + 观测值线 + I/z/P 标注
# ==============================================================================
bins = np.linspace(-0.42, 0.38, 26)
counts, bin_edges = np.histogram(perm_stats, bins=bins)
bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
bar_height = (bin_edges[1] - bin_edges[0]) * 0.88

ax_b.barh(
    bin_centers, counts, height=bar_height,
    color=COL_BAR, edgecolor='#EBEBEB', linewidth=0.4, alpha=0.92, zorder=3
)

# 观测值水平线（严格对齐共享 y 轴）
ax_b.axhline(obs_I, color=COL_OBS, linewidth=2.2, linestyle='-', zorder=5)

ax_b.set_xlim(0, 112)
ax_b.set_xticks([0, 50, 100])
ax_b.set_xticklabels(['0', '50', '100'], fontsize=10)
ax_b.set_xlabel('频数', fontsize=11.5, labelpad=7, color='#111111')
ax_b.tick_params(axis='x', which='major', direction='in', length=4, width=0.8, pad=5)
ax_b.tick_params(axis='y', left=False, labelleft=False)

ax_b.yaxis.tick_right()
ax_b.yaxis.set_label_position('right')
ax_b.set_yticks([-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6])
ax_b.tick_params(axis='y', which='major', right=True, labelright=True, labelsize=10, direction='in', length=4, width=0.8, pad=4)
ax_b.set_ylabel("Moran's I (999次置换)", fontsize=11.5, labelpad=10, color='#111111')

ax_b.spines['top'].set_visible(False)
ax_b.spines['left'].set_visible(False)
ax_b.spines['bottom'].set_visible(True)
ax_b.spines['right'].set_visible(True)

# 统计检验核心指标标注框
stats_text = (
    f"I = {obs_I:.3f}\n"
    f"z = {obs_z:.2f}\n"
    f"P = {obs_p:.3f}"
)
ax_b.text(
    0.58, 0.04, stats_text,
    transform=ax_b.transAxes,
    fontsize=10.5, color='#111111',
    ha='left', va='bottom',
    bbox=dict(boxstyle='round,pad=0.4', facecolor='#FFFFFF',
              edgecolor='#CCCCCC', linewidth=0.7, alpha=0.92),
    zorder=6
)

# 右上角面板角标 (b)
ax_b.text(1.05, 1.055, '(b)', transform=ax_b.transAxes, fontsize=13, fontweight='bold', va='top', ha='right')

# ==============================================================================
# 5. 顶部统一图例 (置于画布外顶部安全区，间距疏朗无拥挤)
# ==============================================================================
legend_handles = [
    Line2D([0], [0], marker='o', color='none', markerfacecolor=COL_POS,
           markeredgecolor='#163A5F', markeredgewidth=0.85, markersize=7.5,
           label='LISA P < 0.05 (正相关)'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor=COL_NEG,
           markeredgecolor='#7A3410', markeredgewidth=0.85, markersize=7.5,
           label='LISA P < 0.05 (负相关)'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='#FFFFFF',
           markeredgecolor=COL_NS, markeredgewidth=1.15, markersize=7.0,
           label='不显著'),
    Patch(facecolor=COL_BAND, alpha=0.58, edgecolor='none', label='置换 95% 范围'),
    Line2D([0], [0], color=COL_FIT, linewidth=1.8, label="斜率 = Moran's I"),
    Line2D([0], [0], color=COL_OBS, linewidth=2.2, label='观测值 I'),
]

fig.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.50, 0.955),
    ncol=6,
    frameon=False,
    fontsize=9.8,
    handletextpad=0.5,
    columnspacing=1.15,
    borderaxespad=0.0
)

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")