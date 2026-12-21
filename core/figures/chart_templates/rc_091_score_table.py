import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import matplotlib.gridspec as gridspec

# 动态配色接口（优先调用 core.figures.plot_utils，同时保留柔和淡雅色系回退）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#4A7BA6',  # 0: 柔和钢蓝
        '#5B9BD5',  # 1: 淡海蓝
        '#72A98F',  # 2: 灰调鼠尾草绿
        '#D98A4E',  # 3: 暖沙橘
        '#8C7B8B',  # 4: 莫兰迪灰紫
        '#8E8E8E',  # 5: 中性暖灰
    ]
    CMAP = LinearSegmentedColormap.from_list('custom_soft', ['#EAF3FB', '#4A7BA6'])

# 全局出版级字体与画布配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
np.random.seed(42)

# ==============================================================================
# 1. 原创科研数据构造：海上风电场尾流损失与发电增益基准评测 (16种方法)
# ==============================================================================
# 字段：(排名, 方法名称, 输出形式, 特征策略, 缩放符号, 综合评分)
methods = [
    (1,  "变分尾流编码",     "图",   "全部", "+", 7.8),
    (2,  "随机森林代理",     "嵌入", "H/VG", "-", 6.5),
    (3,  "稀疏尾流编码",     "嵌入", "H/VG", "+", 7.1),
    (4,  "对比湍流学习",     "矩阵", "全部", "-", 6.2),
    (5,  "涡度谱核图",       "图",   "H/VG", "-", 7.6),
    (6,  "自监督尾流场",     "矩阵", "全部", "+", 8.4),
    (7,  "流向对齐流形",     "矩阵", "H/VG", "+", 7.9),
    (8,  "迁移风廓线学习",   "矩阵", "H/VG", "-", 6.8),
    (9,  "未融合尾流基准",   "矩阵", "全部", "-", 5.9),
    (10, "主成分尾流模态",   "矩阵", "H/VG", "-", 6.0),
    (11, "典型相关涡核",     "嵌入", "H/VG", "+", 5.8),
    (12, "核心对齐尾流",     "嵌入", "H/VG", "+", 6.4),
    (13, "批次航迹校正",     "图",   "H/VG", "+", 7.0),
    (14, "互邻近涡度场",     "矩阵", "H/VG", "-", 6.8),
    (15, "谱聚类尾流团",     "图",   "全部", "-", 8.5),
    (16, "线性混合尾流场",   "矩阵", "全部", "+", 8.8),
]
N_ROWS = len(methods)

# 严格还原经典分块矩阵热图结构：5 + 5 + 3 + 2 = 15 主数据列
# 分组1: 准确性 (5列)
# 分组2: 模拟 (5列)
# 分组3: 易用性 (3列)
# 分组4: 可扩展 (2列)
group_specs = [
    ("准确性", 0, 5, ['#DCEAF7', '#C7DFF2', '#B0D1EB', '#96C0E2', '#7BAFD8', '#5E9AC8', '#3E7FB2']),
    ("模拟",   5, 10, ['#CFE6DC', '#B5D7C7', '#98C6B1', '#7BB29A', '#5D9C81', '#3F8367']),
    ("易用性", 10, 13, ['#F6E2CF', '#EECDA9', '#E5B780', '#DBA05A', '#CF8939']),
    ("可扩展", 13, 15, ['#DCDCDC', '#C4C4C4', '#A8A8A8', '#8A8A8A', '#6B6B6B']),
]

col_names = [
    "偏航", "增益", "密度", "免疫风", "免疫尾",
    "模拟1", "模拟2", "涡度", "近尾流", "远尾流",
    "软件包", "文档", "时间",
    "内存", "阵列"
]
N_HEAT_COLS = len(col_names)

# 为每个主列定义左/右双态小格的秩次矩阵 (1~16)
rank_lr = np.zeros((N_ROWS, N_HEAT_COLS, 2), dtype=float)
acc_ranks = [
    [(4, 11), (12, 15), (5, 13), (3, 9),  (8, 14)],
    [(6, 13), (3, 8),   (4, 10), (2, 7),  (5, 11)],
    [(5, 12), (4, 9),   (6, 11), (3, 8),  (7, 13)],
    [(3, 8),  (2, 7),   (5, 10), (4, 9),  (2, 6)],
    [(2, 7),  (5, 11),  (3, 8),  (1, 6),  (4, 10)],
    [(4, 10), (6, 12),  (4, 9),  (3, 8),  (6, 12)],
    [(2, 6),  (1, 5),   (3, 8),  (2, 7),  (4, 9)],
    [(3, 8),  (4, 9),   (5, 10), (3, 9),  (5, 11)],
    [(5, 11), (4, 9),   (6, 12), (5, 10), (3, 8)],
    [(3, 9),  (2, 8),   (4, 10), (6, 11), (4, 9)],
    [(6, 12), (5, 11),  (7, 13), (4, 10), (6, 12)],
    [(4, 9),  (3, 8),   (5, 10), (5, 11), (7, 13)],
    [(1, 5),  (1, 4),   (2, 6),  (2, 7),  (3, 8)],
    [(2, 6),  (2, 5),   (3, 7),  (1, 5),  (2, 7)],
    [(3, 8),  (2, 7),   (4, 9),  (4, 9),  (5, 10)],
    [(1, 4),  (1, 3),   (2, 5),  (1, 4),  (2, 6)],
]
sim_ranks = [
    [(8, 14), (4, 10),  (6, 12), (9, 15), (5, 11)],
    [(3, 8),  (7, 12),  (4, 9),  (2, 7),  (6, 11)],
    [(10, 15),(5, 11),  (8, 13), (4, 9),  (7, 12)],
    [(6, 11), (3, 9),   (5, 10), (7, 12), (3, 8)],
    [(2, 7),  (6, 11),  (3, 8),  (5, 10), (4, 9)],
    [(7, 12), (4, 10),  (6, 12), (8, 14), (5, 11)],
    [(4, 9),  (2, 8),   (5, 11), (6, 12), (3, 9)],
    [(5, 10), (6, 11),  (4, 10), (3, 8),  (7, 13)],
    [(3, 8),  (5, 10),  (2, 7),  (4, 9),  (6, 11)],
    [(4, 10), (3, 9),   (5, 11), (7, 13), (4, 10)],
    [(9, 14), (7, 13),  (8, 14), (5, 11), (8, 13)],
    [(6, 12), (5, 11),  (7, 13), (6, 12), (5, 10)],
    [(2, 6),  (3, 8),   (4, 9),  (2, 7),  (3, 8)],
    [(3, 7),  (1, 6),   (2, 7),  (3, 8),  (4, 9)],
    [(4, 9),  (4, 10),  (3, 8),  (5, 10), (2, 7)],
    [(1, 5),  (2, 6),   (1, 5),  (1, 6),  (2, 7)],
]
use_ranks = [
    [(11, 15), (8, 13),  (6, 12)],
    [(4, 9),   (7, 12),  (2, 7)],
    [(9, 14),  (10, 15), (4, 10)],
    [(5, 10),  (4, 9),   (6, 11)],
    [(3, 8),   (6, 11),  (5, 10)],
    [(6, 12),  (8, 13),  (7, 12)],
    [(2, 7),   (5, 10),  (8, 13)],
    [(7, 13),  (9, 14),  (6, 12)],
    [(5, 11),  (11, 16), (3, 8)],
    [(8, 14),  (6, 12),  (5, 10)],
    [(6, 11),  (3, 9),   (8, 13)],
    [(4, 10),  (7, 12),  (7, 12)],
    [(1, 6),   (8, 13),  (4, 9)],
    [(8, 13),  (4, 10),  (5, 11)],
    [(7, 12),  (6, 11),  (3, 8)],
    [(3, 8),   (5, 10),  (2, 7)],
]
ext_ranks = [
    [(9, 14),  (7, 12)],
    [(3, 8),   (5, 10)],
    [(8, 13),  (6, 11)],
    [(4, 9),   (8, 13)],
    [(6, 11),  (3, 8)],
    [(10, 15), (6, 12)],
    [(5, 10),  (7, 13)],
    [(7, 12),  (4, 9)],
    [(2, 7),   (9, 14)],
    [(6, 11),  (8, 14)],
    [(8, 13),  (5, 11)],
    [(4, 9),   (6, 11)],
    [(3, 8),   (4, 10)],
    [(5, 11),  (2, 7)],
    [(6, 12),  (5, 10)],
    [(2, 6),   (3, 8)],
]
rank_lr[:, 0:5, :]   = np.array(acc_ranks, dtype=float)
rank_lr[:, 5:10, :]  = np.array(sim_ranks, dtype=float)
rank_lr[:, 10:13, :] = np.array(use_ranks, dtype=float)
rank_lr[:, 13:15, :] = np.array(ext_ranks, dtype=float)

# 单态缺席/未缩放特殊小格掩码
blank_right_mask = np.zeros((N_ROWS, N_HEAT_COLS), dtype=bool)
blank_right_mask[:, 0] = True
blank_right_mask[:, 1] = True
blank_right_mask[0:2, 2] = True
blank_right_mask[1:4, 4] = True
blank_right_mask[0, 10] = True
blank_right_mask[4:6, 11] = True
blank_right_mask[:, 13] = True

# 精确标注单元内部数字
inline_numbers = {
    (0, 1, 1): "1", (0, 6, 0): "2", (0, 11, 1): "3",
    (1, 0, 0): "2", (1, 2, 1): "3", (1, 5, 0): "1", (1, 6, 0): "2", (1, 10, 0): "1", (1, 13, 1): "1",
    (2, 11, 0): "3",
    (3, 0, 0): "1", (3, 5, 0): "2", (3, 6, 1): "3", (3, 10, 0): "1", (3, 11, 1): "2", (3, 12, 1): "3",
    (4, 0, 0): "2", (4, 5, 0): "3", (4, 10, 1): "2",
    (5, 13, 0): "2",
    (6, 0, 0): "3", (6, 1, 1): "1", (6, 11, 1): "2",
    (7, 5, 0): "2", (7, 10, 0): "3", (7, 14, 0): "2",
    (8, 11, 1): "2",
    (9, 6, 0): "1", (9, 12, 1): "1",
    (10, 14, 1): "3", (11, 10, 1): "3",
    (12, 13, 0): "2", (13, 5, 0): "3",
    (14, 10, 1): "3",
}

group_cmaps = []
for _, _, _, hex_list in group_specs:
    cmap = LinearSegmentedColormap.from_list('soft_block', hex_list, N=256)
    group_cmaps.append(cmap)

# ==============================================================================
# 2. 画布与 GridSpec 空间排布
# ==============================================================================
fig = plt.figure(figsize=(17.5, 10.2), facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    1, 2,
    width_ratios=[25.0, 1.25],
    wspace=0.04,
    left=0.018, right=0.982, top=0.91, bottom=0.075
)

ax = fig.add_subplot(gs[0, 0])
ax_cbar = fig.add_subplot(gs[0, 1])
ax.set_facecolor('#FFFFFF')
ax_cbar.set_facecolor('#FFFFFF')

y_top_header = N_ROWS + 2.55
y_group_header = N_ROWS + 1.72
y_col_header = N_ROWS + 0.95

x_cols = {
    'rank':   0.35,
    'method': 2.20,
    'output': 4.35,
    'feat':   5.30,
    'scale':  6.20,
}
x_heat_left = 7.10
sub_w = 0.415
main_w = sub_w * 2
x_score_left = 21.25
score_max_w = 3.15

# ==============================================================================
# 3. 顶部三级表头绘制
# ==============================================================================
def draw_header_box(x0, x1, y0, y1, text, bg_color, fontsize=10.5, weight='bold', text_color='#222222'):
    rect = Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=bg_color, edgecolor='none', zorder=2)
    ax.add_patch(rect)
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, text, ha='center', va='center',
            fontsize=fontsize, fontweight=weight, color=text_color, zorder=3)

y_bar_bot = N_ROWS + 2.02
y_bar_top = N_ROWS + 2.52

# 左侧“方法”顶层条
draw_header_box(0.10, 6.75, y_bar_bot, y_bar_top, "方法", '#E4E4E4', fontsize=11)
# 右侧四个分组顶层条
x_acc_s,  x_acc_e  = x_heat_left, x_heat_left + 5 * main_w
x_sim_s,  x_sim_e  = x_heat_left + 5 * main_w, x_heat_left + 10 * main_w
x_use_s,  x_use_e  = x_heat_left + 10 * main_w, x_heat_left + 13 * main_w
x_ext_s,  x_ext_e  = x_heat_left + 13 * main_w, x_heat_left + 15 * main_w

draw_header_box(x_acc_s, x_acc_e, y_bar_bot, y_bar_top, "准确性", '#E4E4E4', fontsize=11)
draw_header_box(x_sim_s, x_sim_e, y_bar_bot, y_bar_top, "模拟", '#E4E4E4', fontsize=11)
draw_header_box(x_use_s, x_use_e, y_bar_bot, y_bar_top, "易用性", '#E4E4E4', fontsize=11)
draw_header_box(x_ext_s, x_ext_e, y_bar_bot, y_bar_top, "可扩展", '#E4E4E4', fontsize=11)

# 综合评分右上方表头
draw_header_box(x_score_left, x_score_left + score_max_w, y_bar_bot, y_bar_top,
                "综合评分", '#E4E4E4', fontsize=11)

# 底层列名
for c_idx, cname in enumerate(col_names):
    cx = x_heat_left + c_idx * main_w + main_w / 2
    ax.text(cx, y_col_header, cname, ha='center', va='center',
            fontsize=8.5, fontweight='bold', color='#333333', zorder=3)

# 左侧底层方法列名
ax.text(x_cols['rank'],   y_col_header, "排名", ha='center', va='center', fontsize=9, fontweight='bold', color='#333333')
ax.text(x_cols['method'], y_col_header, "方法", ha='center', va='center', fontsize=9, fontweight='bold', color='#333333')
ax.text(x_cols['output'], y_col_header, "输出", ha='center', va='center', fontsize=9, fontweight='bold', color='#333333')
ax.text(x_cols['feat'],   y_col_header, "特征", ha='center', va='center', fontsize=9, fontweight='bold', color='#333333')
ax.text(x_cols['scale'],  y_col_header, "缩放", ha='center', va='center', fontsize=9, fontweight='bold', color='#333333')

# 分组间竖直分隔白线
for g_idx, (gname, gs_col, ge_col, _) in enumerate(group_specs):
    if g_idx > 0:
        x_sep = x_heat_left + gs_col * main_w
        ax.plot([x_sep, x_sep], [-0.5, y_bar_top + 0.05], color='#FFFFFF', lw=2.5, zorder=5)

# ==============================================================================
# 4. 绘制每一行的数据（方法名 + 热图双态小格 + 综合评分条）
# ==============================================================================
def rank_to_color(rank_val, cmap):
    # rank 1..16 -> 归一化 0..1 (rank 1 最深, 16 最浅)
    norm = 1.0 - (rank_val - 1.0) / 15.0
    norm = np.clip(norm, 0.0, 1.0)
    return cmap(norm)

row_h = 0.86
cell_h = row_h * 0.86

for r in range(N_ROWS):
    y_center = N_ROWS - r - 0.5
    rank, name, output, feat, scale_sign, score = methods[r]

    # 行背景交替极浅底
    if r % 2 == 1:
        bg = Rectangle((0.10, y_center - row_h / 2), 24.15, row_h,
                       facecolor='#FAFAFA', edgecolor='none', zorder=0)
        ax.add_patch(bg)

    # 排名
    ax.text(x_cols['rank'], y_center, str(rank), ha='center', va='center',
            fontsize=9.5, fontweight='bold', color='#444444')

    # 方法名
    ax.text(x_cols['method'], y_center, name, ha='center', va='center',
            fontsize=9.3, color='#222222')

    # 输出形式
    ax.text(x_cols['output'], y_center, output, ha='center', va='center',
            fontsize=8.8, color='#333333')

    # 特征策略
    ax.text(x_cols['feat'], y_center, feat, ha='center', va='center',
            fontsize=8.8, color='#333333')

    # 缩放符号
    ax.text(x_cols['scale'], y_center, scale_sign, ha='center', va='center',
            fontsize=9.5, fontweight='bold', color='#333333')

    # 热图 15 主列 × 2 子格
    for c in range(N_HEAT_COLS):
        cmap = None
        for gname, gs_col, ge_col, _ in group_specs:
            if gs_col <= c < ge_col:
                cmap = group_cmaps[group_specs.index((gname, gs_col, ge_col, _))]
                break
        x_main = x_heat_left + c * main_w

        # 左子格 (-)
        lv = rank_lr[r, c, 0]
        if lv > 0:
            color_l = rank_to_color(lv, cmap)
            rect_l = Rectangle((x_main + 0.015, y_center - cell_h / 2),
                               sub_w - 0.03, cell_h,
                               facecolor=color_l, edgecolor='none', zorder=2)
            ax.add_patch(rect_l)

        # 右子格 (+)
        if not blank_right_mask[r, c]:
            rv = rank_lr[r, c, 1]
            if rv > 0:
                color_r = rank_to_color(rv, cmap)
                rect_r = Rectangle((x_main + sub_w + 0.015, y_center - cell_h / 2),
                                   sub_w - 0.03, cell_h,
                                   facecolor=color_r, edgecolor='none', zorder=2)
                ax.add_patch(rect_r)

        # 内联数字标注
        for (rr, cc, side), txt in inline_numbers.items():
            if rr == r and cc == c:
                x_txt = x_main + (sub_w / 2 if side == 0 else sub_w + sub_w / 2)
                # 深色底用白字，浅色底用深字
                lv_side = rank_lr[r, c, side]
                text_color = '#FFFFFF' if lv_side <= 6 else '#222222'
                ax.text(x_txt, y_center, txt, ha='center', va='center',
                        fontsize=7.5, fontweight='bold', color=text_color, zorder=4)

    # 综合评分条
    bar_len = (score / 10.0) * score_max_w
    bar_y = y_center - cell_h / 2
    bar_color = PALETTE[0] if r % 2 == 0 else PALETTE[1]
    rect_bar = Rectangle((x_score_left, bar_y), bar_len, cell_h,
                         facecolor=bar_color, edgecolor='none', alpha=0.85, zorder=2)
    ax.add_patch(rect_bar)
    ax.text(x_score_left + bar_len + 0.08, y_center, f"{score:.1f}",
            ha='left', va='center', fontsize=8.5, color='#333333', zorder=3)

# 坐标轴范围与清除
ax.set_xlim(-0.2, 25.2)
ax.set_ylim(-0.5, N_ROWS + 2.75)
ax.axis('off')

# ==============================================================================
# 5. 右侧色条 (colorbar)
# ==============================================================================
overall_cmap = LinearSegmentedColormap.from_list(
    'overall_soft', ['#E8F1F8', '#B7D3E8', '#8BB6D4', '#5E97BE', '#3E7BA3', '#2A5C7E'], N=256)

grad = np.linspace(0, 1, 256).reshape(-1, 1)
ax_cbar.imshow(grad, aspect='auto', cmap=overall_cmap, origin='lower',
               extent=[0, 1, 0, 1])
ax_cbar.set_xticks([])
ax_cbar.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
ax_cbar.set_yticklabels(['16', '12', '8', '4', '1'], fontsize=8.5, color='#444444')
ax_cbar.set_ylabel('秩次（1 最深）', fontsize=9.5, color='#333333', labelpad=8)
for spine in ax_cbar.spines.values():
    spine.set_visible(False)
ax_cbar.tick_params(length=0, pad=3)

# 顶部主标题
fig.text(0.5, 0.965, "海上风电场尾流损失与发电增益基准评测（16 种方法分块矩阵排名）",
         ha='center', va='center', fontsize=15, fontweight='bold', color='#1A1A1A')

plt.savefig('score_table_rc091.png', dpi=200, facecolor='#FFFFFF')
plt.show()