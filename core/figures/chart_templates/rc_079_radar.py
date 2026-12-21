import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Patch
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 全局字体与出版级样式配置
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ==========================================
# 原创科研数据构造：港口集装箱装卸效率与拥堵分布
# ==========================================
# 5个核心维度（正上方起顺时针：上、右上、右下、左下、左上）
dims = [
    '产量',
    '能耗',
    '成本',
    '质量',
    '效率',
]

# 各维度独立刻度区间文本
dim_lims = [
    '0–120',
    '0–60',
    '0–40',
    '0–100',
    '0–80',
]

# 归一化五边形网格环与径向轴密位
angles = np.linspace(np.pi / 2, np.pi / 2 - 2 * np.pi, 5, endpoint=False)
angles_closed = np.concatenate([angles, [angles[0]]])

# 8个港口子面板的归一化多边形顶点值 (0.55~0.95 展现饱满紧凑的五边形特征)
raw_ratios = np.array([
    [0.58, 0.62, 0.56, 0.66, 0.60],  # (a) A1 蓝
    [0.94, 0.68, 0.74, 0.82, 0.90],  # (b) A2 橙
    [0.96, 0.58, 0.64, 0.66, 0.82],  # (c) A3 绿
    [0.90, 0.56, 0.62, 0.68, 0.88],  # (d) A4 浅蓝/紫
    [0.94, 0.72, 0.78, 0.80, 0.96],  # (e) B1 红
    [0.90, 0.76, 0.72, 0.86, 0.78],  # (f) B2 金黄
    [0.76, 0.52, 0.60, 0.64, 0.90],  # (g) B3 青蓝
    [0.82, 0.68, 0.66, 0.74, 0.88],  # (h) B4 翠绿
])

panel_titles = [
    '(a) 枢纽港 A1',
    '(b) 枢纽港 A2',
    '(c) 枢纽港 A3',
    '(d) 枢纽港 A4',
    '(e) 支线港 B1',
    '(f) 支线港 B2',
    '(g) 支线港 B3',
    '(h) 支线港 B4',
]

# 主系列色彩严格取自 PALETTE[0..5]
base_colors = [
    PALETTE[0 % len(PALETTE)],
    PALETTE[1 % len(PALETTE)],
    PALETTE[2 % len(PALETTE)],
    PALETTE[3 % len(PALETTE)],
    PALETTE[4 % len(PALETTE)],
    PALETTE[5 % len(PALETTE)],
    PALETTE[0 % len(PALETTE)],
    PALETTE[2 % len(PALETTE)],
]

# ==========================================
# 创建画布与 2×4 GridSpec 网格（显式留足宽高间距与外边距）
# ==========================================
fig = plt.figure(figsize=(20.0, 10.8), facecolor='#FFFFFF')
gs = GridSpec(
    2, 4,
    figure=fig,
    left=0.065,
    right=0.935,
    top=0.875,
    bottom=0.115,
    wspace=0.55,
    hspace=0.48,
)

# 5个极轴外侧标签相对坐标偏移（正上、右上、右下、左下、左上）
label_offsets = [
    (0.0, 0.20),      # 上: 产量
    (0.22, 0.10),     # 右上: 能耗
    (0.22, -0.13),    # 右下: 成本
    (-0.22, -0.13),   # 左下: 质量
    (-0.22, 0.10),    # 左上: 效率
]
label_aligns = [
    ('center', 'bottom'),
    ('left', 'bottom'),
    ('left', 'top'),
    ('right', 'top'),
    ('right', 'bottom'),
]

for idx in range(8):
    row = idx // 4
    col = idx % 4

    # 独立极坐标面板，纯白背景
    ax = fig.add_subplot(gs[row, col], polar=True)
    ax.set_facecolor('#FFFFFF')

    # 隐藏默认极坐标杂线，自定义五边形嵌套网格
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles), labels=[''] * 5)
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels([''] * 5)
    ax.grid(False)
    ax.spines['polar'].set_visible(False)

    # 绘制五边形同心网格环与5条径向主轴
    for r_ring in [0.2, 0.4, 0.6, 0.8, 1.0]:
        ax.plot(
            angles_closed,
            np.full_like(angles_closed, r_ring),
            color='#CBD5E1',
            linewidth=0.75,
            linestyle='-',
            zorder=1,
        )

    for ang in angles:
        ax.plot([ang, ang], [0, 1.0], color='#CBD5E1', linewidth=0.75, zorder=1)

    # 当前港口各维度半径
    ratios = raw_ratios[idx]
    radii_closed = np.concatenate([ratios, [ratios[0]]])
    color = base_colors[idx]

    # 绘制五边形雷达填充区与折线轮廓
    ax.fill(angles_closed, radii_closed, color=color, alpha=0.26, zorder=3)
    ax.plot(angles_closed, radii_closed, color=color, linewidth=2.0, zorder=4)
    ax.scatter(angles, ratios, color=color, s=26, edgecolor='#FFFFFF', linewidth=0.9, zorder=5)

    # 简洁角标标题（无单面板大标题）
    ax.set_title(panel_titles[idx], fontsize=10.8, fontweight='bold', color='#1F2937', pad=18)

    # 极轴外侧维度名与独立量程刻度标签
    for d_i, (dim_name, lim_text) in enumerate(zip(dims, dim_lims)):
        dx, dy = label_offsets[d_i]
        ha, va = label_aligns[d_i]
        ax.text(
            dx, dy,
            f"{dim_name}\n{lim_text}",
            transform=ax.transAxes,
            ha=ha, va=va,
            fontsize=8.8,
            color='#1F2937',
            linespacing=1.12,
            zorder=10,
        )

# ==========================================
# 底部居中公共图例（画布外安全区，零重叠）
# ==========================================
legend_handles = [
    Patch(
        facecolor=base_colors[i],
        edgecolor=base_colors[i],
        alpha=0.65,
        label=panel_titles[i],
    )
    for i in range(8)
]

fig.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 0.012),
    ncol=8,
    frameon=False,
    fontsize=9.5,
    handlelength=1.4,
    handleheight=0.9,
    columnspacing=1.2,
    handletextpad=0.45,
)

fig.subplots_adjust(left=0.065, right=0.935, top=0.875, bottom=0.115)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")