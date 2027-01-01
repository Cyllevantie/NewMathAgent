import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgba
import matplotlib.ticker as ticker

# 动态配色接口（若模块不存在则回退到默认配色）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#A6CEE3', '#FCCDE5', '#FDBF6F', '#B3DE69', '#BC80BD', '#80B1D3']
    CMAP = 'viridis'

# 固定随机种子
np.random.seed(42)

# 全局中文字体与出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'


def _luminance(color):
    """将任意颜色解析为 RGB 后计算平均亮度，避免直接对字符串求均值引发 dtype 报错。"""
    r, g, b, _ = to_rgba(color)
    return (r + g + b) / 3.0


# ============================================================
# 1. 原创科研数据构造（海上风电场尾流损失与发电增益）
# ============================================================
# 左图映射结构：负向指标（尾流损失指数OD600形式，左Y轴）+ 正向指标（发电增益，右Y轴）
categories = ["对照"] + [f"tst{i:02d}" for i in range(1, 15)]
x = np.arange(len(categories))
n_categories = len(categories)
n_replicates = 4

# 左Y轴数据（嵌套前景宽柱/主柱）：尾流损失指数（基准对照 ~0.80，实验工况 0.88~1.72）
nested_means = np.array([
    0.80, 1.58, 1.18, 1.74, 1.56, 0.88, 1.72, 1.60,
    1.55, 0.88, 1.16, 1.18, 1.73, 1.44, 1.62
])
nested_stds = np.array([
    0.045, 0.050, 0.040, 0.035, 0.045, 0.030, 0.045, 0.040,
    0.040, 0.035, 0.045, 0.035, 0.040, 0.040, 0.035
])

# 右Y轴数据（内嵌浅橙窄柱，物理高度映射 105~153 kW）
gain_means = np.array([
    115.0, 125.0, 120.0, 138.0, 115.5, 143.0, 133.5, 141.0,
    127.5, 151.0, 140.5, 138.5, 130.5, 128.5, 115.5
])
gain_stds = np.array([
    2.0, 2.4, 2.2, 2.8, 2.1, 3.0, 2.6, 2.9,
    2.4, 3.1, 2.7, 2.5, 2.6, 2.4, 2.2
])

# 生成每个组别的独立样本散点
nested_reps = np.zeros((n_categories, n_replicates))
gain_reps = np.zeros((n_categories, n_replicates))
for i in range(n_categories):
    nested_reps[i] = nested_means[i] + np.random.normal(0, nested_stds[i] * 0.42, n_replicates)
    gain_reps[i] = gain_means[i] + np.random.normal(0, gain_stds[i] * 0.42, n_replicates)

nested_mean = nested_reps.mean(axis=1)
nested_sem = nested_reps.std(axis=1, ddof=1) / np.sqrt(n_replicates)
gain_mean = gain_reps.mean(axis=1)
gain_sem = gain_reps.std(axis=1, ddof=1) / np.sqrt(n_replicates)

# ============================================================
# 2. 画布与双Y轴嵌套柱形图结构（外层浅蓝宽柱 + 内嵌浅橙窄柱）
# ============================================================
fig, ax1 = plt.subplots(figsize=(15.5, 6.8), dpi=200)
ax2 = ax1.twinx()

# 确保前景内嵌窄柱（ax2）与散点层级高于背景宽柱（ax1）
ax2.set_zorder(ax1.get_zorder() + 1)
ax2.patch.set_visible(False)

# 严格取自 PALETTE[0..5] 的配色
candidates = PALETTE[:6] if len(PALETTE) >= 6 else PALETTE
light_candidates = [c for c in candidates if _luminance(c) >= 0.62]
warm_candidates = [c for c in candidates if 0.50 <= _luminance(c) < 0.85]

bg_base = light_candidates[0] if len(light_candidates) >= 1 else PALETTE[0]
nested_base = PALETTE[2] if len(PALETTE) >= 3 else '#F4C29F'
if _luminance(nested_base) > 0.85 or _luminance(nested_base) < 0.45:
    # 选取暖色调或高可读浅橙/浅粉槽位
    nested_base = PALETTE[1] if len(PALETTE) >= 2 else '#F4C29F'

# 外层宽柱：浅蓝填充；内嵌窄柱：浅橙填充
bg_face = to_rgba('#A6CEE3' if _luminance(bg_base) < 0.55 else bg_base, 0.82)
nested_face = to_rgba('#F4C29F' if _luminance(nested_base) > 0.88 else nested_base, 0.85)
edge_color = '#333333'

# 外层宽柱（左Y轴：尾流损失指数，宽柱 0.68，全高 ~2.7）
width_bg = 0.68
ax1.bar(
    x, nested_mean,
    width=width_bg,
    color=bg_face,
    edgecolor=edge_color,
    linewidth=0.85,
    zorder=2,
    label='尾流损失指数'
)

# 内嵌窄柱（右Y轴：发电增益，窄柱 0.24 嵌套于宽柱正中，居中贴合）
width_nested = 0.24
ax2.bar(
    x, gain_mean,
    width=width_nested,
    color=nested_face,
    edgecolor=edge_color,
    linewidth=0.85,
    zorder=4,
    label='发电增益'
)

# ============================================================
# 3. 误差棒与个体散点叠加（双层嵌套柱均带散点）
# ============================================================
# 外层宽柱误差棒（左Y轴）
ax1.errorbar(
    x, nested_mean, yerr=nested_sem,
    fmt='none',
    ecolor='#2B2B2B',
    elinewidth=0.9,
    capsize=2.0,
    capthick=0.9,
    zorder=5
)

# 内嵌窄柱误差棒（右Y轴）
ax2.errorbar(
    x, gain_mean, yerr=gain_sem,
    fmt='none',
    ecolor='#1F1F1F',
    elinewidth=0.9,
    capsize=2.0,
    capthick=0.9,
    zorder=6
)

# 外层宽柱散点（左Y轴，分布在宽柱顶部两侧）
jitter_bg = np.array([-0.22, -0.10, 0.10, 0.22])
for i in range(n_categories):
    ax1.scatter(
        x[i] + jitter_bg,
        nested_reps[i],
        s=15,
        color='#1A1A1A',
        edgecolors='none',
        zorder=5
    )

# 内嵌窄柱散点（右Y轴，紧贴窄柱顶部两侧）
jitter_nested = np.array([-0.045, -0.015, 0.015, 0.045])
for i in range(n_categories):
    ax2.scatter(
        x[i] + jitter_nested,
        gain_reps[i],
        s=15,
        color='#1A1A1A',
        edgecolors='none',
        zorder=7
    )

# ============================================================
# 4. 双轴范围与顶部显著性星号标注（预留 >25% 顶部空间）
# ============================================================
ax1.set_ylim(0, 3.22)
ax2.set_ylim(0, 188)

star_y_left = 3.03
for i in range(1, n_categories):
    ax1.text(
        x[i], star_y_left, '*',
        ha='center', va='center',
        fontsize=15,
        fontweight='bold',
        color='#1F1F1F',
        zorder=10
    )

# ============================================================
# 5. 坐标轴、刻度与双轴颜色层次
# ============================================================
ax1.set_xlim(-0.65, n_categories - 0.35)
ax1.set_xticks(x)
ax1.set_xticklabels(categories, rotation=45, ha='right', fontsize=10.5, color='#333333')
ax1.tick_params(axis='x', length=0, pad=6)

# 左侧Y轴（蓝灰轴色）
left_color = '#4A7C9B'
ax1.set_ylabel('尾流损失指数 (无量纲)', color=left_color, fontsize=12.0, fontweight='bold', labelpad=12)
ax1.set_yticks(np.arange(0.0, 3.1, 0.5))
ax1.tick_params(axis='y', colors=left_color, labelsize=10.5, length=3.5, width=1.0)
ax1.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.1f'))
ax1.spines['left'].set_color(left_color)
ax1.spines['left'].set_linewidth(1.1)
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

# 右侧Y轴（暖橙轴色）
right_color = '#D1843A'
ax2.set_ylabel('发电增益 (kW)', color=right_color, fontsize=12.0, fontweight='bold', labelpad=14)
ax2.set_yticks(np.arange(0, 176, 25))
ax2.tick_params(axis='y', colors=right_color, labelsize=10.5, length=3.5, width=1.0)
ax2.spines['right'].set_color(right_color)
ax2.spines['right'].set_linewidth(1.1)
ax2.spines['top'].set_visible(False)
ax2.spines['left'].set_visible(False)
ax2.spines['bottom'].set_visible(False)

# 底部轴脊线
ax1.spines['bottom'].set_color('#555555')
ax1.spines['bottom'].set_linewidth(1.1)

# 纯白无网格出版风格
ax1.grid(False)
ax2.grid(False)

# ============================================================
# 6. 顶部安全区图例（含 * p<0.05 统计注释）
# ============================================================
legend_handles = [
    Line2D([0], [0], marker='$*$', color='none', markerfacecolor='#1F1F1F',
           markeredgecolor='#1F1F1F', markersize=12, label='p<0.05'),
    Patch(facecolor=bg_face, edgecolor=edge_color, linewidth=0.85, label='尾流损失指数'),
    Patch(facecolor=nested_face, edgecolor=edge_color, linewidth=0.85, label='发电增益')
]

ax1.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.5, 1.10),
    ncol=3,
    frameon=False,
    fontsize=11.5,
    handlelength=1.6,
    handletextpad=0.5,
    columnspacing=2.0
)

# 显式留足四周安全边距，防止轴标题与刻度重叠或裁切
fig.subplots_adjust(left=0.085, right=0.905, top=0.85, bottom=0.18)

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()