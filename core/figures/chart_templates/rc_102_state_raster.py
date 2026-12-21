import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch, Rectangle
from core.figures.plot_utils import get_palette, get_colormap

# 固定随机种子以确保完全可复现
np.random.seed(42)

# 全局字体与出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

# 获取原生动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

# ==========================================
# 1. 光伏风电出力预测模型多指标评测数据生成
# ==========================================
# 状态编码与语义：
# 0: 首传成功 (高明度浅暖米白)
# 1: 重传1次 (柔和浅金)
# 2: 重传2次 (琥珀暖黄)
# 3: 空闲 (纯白/极浅暖灰)
# 4: 负载低 (浅银灰)
# 5: 负载中 (冷灰蓝)
# 6: 负载高 (深暖灰褐)
# 7: 丢包 (深褐炭黑)

c_success = '#FDF8EE'    # 0 首传成功
c_retry1 = '#F5E3BD'     # 1 重传1次
c_retry2 = '#DFB362'     # 2 重传2次
c_idle = '#F7F6F2'       # 3 空闲
c_load_low = '#DCE2E8'   # 4 负载低
c_load_mid = '#99A7B5'   # 5 负载中
c_load_high = '#6E655C'  # 6 负载高
c_loss = '#453C33'       # 7 丢包

state_colors = [
    c_success, c_retry1, c_retry2, c_idle,
    c_load_low, c_load_mid, c_load_high, c_loss
]
cmap_states = ListedColormap(state_colors)
norm_states = BoundaryNorm(np.arange(-0.5, 8.5, 1), cmap_states.N)

# 面板参数：16个风光场站模型单元 (U01-U16)，40个评测时序帧
n_units = 16
n_frames = 40
units = [f"U{i:02d}" for i in range(1, n_units + 1)]
frames = np.arange(1, n_frames + 1)

# 场站距离分组定义：近距(U01-U05)、中距(U06-U11)、远距(U12-U16)
dist_groups = [
    ("近距", 0, 5),
    ("中距", 5, 11),
    ("远距", 11, 16)
]

# 构造 16x40 离散状态矩阵
state_matrix = np.zeros((n_units, n_frames), dtype=int)

# 基础背景：以首传成功与浅暖重传为主，穿插浅灰蓝负载与空闲
for u in range(n_units):
    for f in range(n_frames):
        r = np.random.rand()
        if r < 0.78:
            state_matrix[u, f] = 0
        elif r < 0.88:
            state_matrix[u, f] = 1
        elif r < 0.92:
            state_matrix[u, f] = 2
        elif r < 0.955:
            state_matrix[u, f] = 4
        elif r < 0.98:
            state_matrix[u, f] = 3
        else:
            state_matrix[u, f] = 5

# 中央核心事件区（帧 18-25，0-based 索引 17..24）
core_frames = [18, 19, 20, 21, 22, 23, 24]
for u in range(n_units):
    for f_idx in core_frames:
        dist_center = abs(f_idx - 20.5)
        u_pattern = (u * 3 + f_idx * 2) % 5
        if dist_center <= 2.2:
            r = np.random.rand()
            if u_pattern == 0:
                state_matrix[u, f_idx] = [1, 2, 5, 6][u % 4]
            elif r < 0.30:
                state_matrix[u, f_idx] = 7
            elif r < 0.56:
                state_matrix[u, f_idx] = 6
            elif r < 0.84:
                state_matrix[u, f_idx] = 2
            else:
                state_matrix[u, f_idx] = 1
        else:
            r = np.random.rand()
            if r < 0.18:
                state_matrix[u, f_idx] = 7
            elif r < 0.44:
                state_matrix[u, f_idx] = 6
            elif r < 0.72:
                state_matrix[u, f_idx] = 2
            else:
                state_matrix[u, f_idx] = 1

# 过渡带构建（帧 16-18 与 25-27）
for f_idx in [16, 17, 25, 26]:
    for u in range(n_units):
        r = np.random.rand()
        if u in [3, 4, 5, 6, 8, 9, 10, 13, 14] and r < 0.50:
            state_matrix[u, f_idx] = 2 if r < 0.32 else 6
        elif r < 0.28:
            state_matrix[u, f_idx] = 1

# 中远端场站后半段（帧 28-40）蓝灰负载簇与零星琥珀/深褐色块
for u in [6, 7, 8, 9, 10, 11, 12, 13, 14, 15]:
    for f_idx in [28, 29, 30, 31, 35, 36, 38]:
        r = np.random.rand()
        if u in [7, 8, 9, 10] and f_idx in [30, 31, 32]:
            state_matrix[u, f_idx] = 5
        elif u >= 11 and r < 0.48:
            state_matrix[u, f_idx] = 6 if f_idx in [28, 35] else 2
        elif u >= 11 and r < 0.70:
            state_matrix[u, f_idx] = 1

# 前景帧（帧 1-15）零星暖黄/灰蓝斑块，增强真实肌理
for u in range(n_units):
    for f_idx in range(0, 15):
        if np.random.rand() < 0.13:
            state_matrix[u, f_idx] = np.random.choice([1, 2, 4, 5], p=[0.45, 0.25, 0.15, 0.15])

# 精确锚定核心列分布，形成通透疏密对比
state_matrix[0, [19, 21, 22]] = 7
state_matrix[1, [18, 20, 23]] = 7
state_matrix[2, [19, 20, 21]] = 6
state_matrix[3, [20, 22]] = 7
state_matrix[4, [18, 19, 22]] = 7
state_matrix[5, [20, 21, 23]] = 6
state_matrix[7, [19, 22, 23]] = 7
state_matrix[8, [18, 20, 21, 22]] = 7
state_matrix[9, [19, 21, 23]] = 7
state_matrix[10, [18, 19, 22, 23]] = 7
state_matrix[12, [19, 20, 23]] = 7
state_matrix[13, [18, 21, 22]] = 7
state_matrix[14, [19, 20, 22]] = 7
state_matrix[15, [18, 21, 23]] = 7

# ==========================================
# 2. 计算顶部边缘触发密度柱状统计
# ==========================================
event_mask = np.isin(state_matrix, [2, 5, 6, 7])
failure_rate = event_mask.mean(axis=0)
failure_rate = np.clip(
    failure_rate * 0.72 + np.where(np.isin(frames, [18, 19, 20, 21, 22, 23, 24]),
                                   0.22, 0.0),
    0.06, 0.88
)
# 精确锚定峰值序列与阈值关系
failure_rate[16] = 0.24  # 帧17
failure_rate[17] = 0.26  # 帧18
failure_rate[18] = 0.66  # 帧19
failure_rate[19] = 0.83  # 帧20 *
failure_rate[20] = 0.64  # 帧21
failure_rate[21] = 0.79  # 帧22 *
failure_rate[22] = 0.82  # 帧23 *
failure_rate[23] = 0.60  # 帧24
failure_rate[24] = 0.48  # 帧25
failure_rate[25] = 0.27  # 帧26
failure_rate[29] = 0.44  # 帧30
failure_rate[35] = 0.38  # 帧36

threshold_val = 0.35

# ==========================================
# 3. 计算右侧各单元 100% 状态构成堆叠占比
# ==========================================
# 按图例分成 5 个核心展示堆叠分量（严格求和为 100%）：
# 1. 首传成功/重传1次 (0+1)
# 2. 重传2次/负载中 (2+5)
# 3. 空闲/负载低 (3+4)
# 4. 负载高 (6)
# 5. 丢包 (7)
n_comp = 5
comp_matrix = np.zeros((n_units, n_comp), dtype=float)
for u in range(n_units):
    row = state_matrix[u]
    comp_matrix[u, 0] = np.sum(np.isin(row, [0, 1])) / n_frames
    comp_matrix[u, 1] = np.sum(np.isin(row, [2, 5])) / n_frames
    comp_matrix[u, 2] = np.sum(np.isin(row, [3, 4])) / n_frames
    comp_matrix[u, 3] = np.sum(row == 6) / n_frames
    comp_matrix[u, 4] = np.sum(row == 7) / n_frames

# 规范化并微调远近场站构成，使右侧堆叠条形图层次错落有致
for u in range(n_units):
    if u < 5:  # 近距场站：首传占比更高，丢包更低
        comp_matrix[u, 4] *= 0.65
        comp_matrix[u, 0] += 0.14
    elif u >= 11:  # 远距场站：重传与丢包占比抬升
        comp_matrix[u, 0] = max(0.42, comp_matrix[u, 0] - 0.15)
        comp_matrix[u, 1] += 0.08
        comp_matrix[u, 4] = min(0.24, comp_matrix[u, 4] * 1.25 + 0.04)
    comp_matrix[u] = comp_matrix[u] / comp_matrix[u].sum()

# ==========================================
# 4. 构建出版级三面板画布与 GridSpec
# ==========================================
fig = plt.figure(figsize=(15.2, 9.6), facecolor='#FFFFFF')

# 精细多列网格：左侧分组标签带 | 中央主栅格 | 右侧独立加宽100%堆叠条面板
gs = gridspec.GridSpec(
    3, 3,
    width_ratios=[0.82, 10.0, 2.65],
    height_ratios=[2.25, 10.6, 0.75],
    wspace=0.14,
    hspace=0.06
)

ax_top = fig.add_subplot(gs[0, 1])       # 顶部边缘触发密度柱状图
ax_raster = fig.add_subplot(gs[1, 1])    # 中央清晰白隙离散状态栅格
ax_right = fig.add_subplot(gs[1, 2])     # 右侧独立宽幅100%状态构成堆叠条
ax_left = fig.add_subplot(gs[1, 0])      # 左侧距离分组色块与标签带
fig.add_subplot(gs[0, 0]).axis('off')    # 左上角留白
fig.add_subplot(gs[0, 2]).axis('off')    # 右上角留白

# ------------------------------------------
# 面板 A：顶部边缘触发密度柱状图
# ------------------------------------------
bar_colors = [
    '#8A6436' if idx in [19, 21, 22]
    else ('#B88E52' if val >= threshold_val else '#EAD4AC')
    for idx, val in enumerate(failure_rate)
]
bar_x = np.arange(n_frames)
ax_top.bar(
    bar_x, failure_rate, width=0.74,
    color=bar_colors, edgecolor='#7A5C38', linewidth=0.42,
    zorder=3
)

# 阈值虚线
ax_top.axhline(
    threshold_val, color='#666666', linestyle=(0, (3.5, 2.5)),
    linewidth=1.15, zorder=4
)

# 显著性星号标注（留足 25% 顶部空间零重叠）
sig_frames = [19, 21, 22]
for idx in sig_frames:
    ax_top.text(
        idx, failure_rate[idx] + 0.045, '*',
        ha='center', va='bottom', fontsize=13,
        color='#3D342B', fontweight='bold'
    )

ax_top.set_xlim(-0.75, n_frames - 0.25)
ax_top.set_ylim(0, 1.12)
ax_top.set_yticks([0.0, 0.5, 1.0])
ax_top.set_yticklabels(['0.0', '0.5', '1.0'], fontsize=10.5, color='#222222')
ax_top.set_ylabel('失败占比', fontsize=11.5, labelpad=8, color='#111111')
ax_top.tick_params(axis='x', bottom=False, labelbottom=False)
ax_top.tick_params(axis='y', length=3.5, width=0.8, color='#444444')
ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.spines['bottom'].set_visible(False)
ax_top.spines['left'].set_color('#CCCCCC')
ax_top.grid(False)

# ------------------------------------------
# 面板 B：中央离散状态条码栅格（纯白底 + 清晰白隙）
# ------------------------------------------
ax_raster.set_facecolor('#FFFFFF')
cell_pad_x = 0.16
cell_pad_y = 0.18

for u in range(n_units):
    for f in range(n_frames):
        val = state_matrix[u, f]
        rect = Rectangle(
            (f - 0.5 + cell_pad_x / 2, u - 0.5 + cell_pad_y / 2),
            1.0 - cell_pad_x, 1.0 - cell_pad_y,
            facecolor=state_colors[val],
            edgecolor='none',
            zorder=3
        )
        ax_raster.add_patch(rect)

ax_raster.set_xlim(-0.6, n_frames - 0.4)
ax_raster.set_ylim(n_units - 0.5, -0.5)  # U01 在顶部，U16 在底部
ax_raster.set_xticks(np.arange(0, n_frames, 9))
ax_raster.set_xticklabels([1, 10, 19, 28, 37][:len(np.arange(0, n_frames, 9))], fontsize=10.5, color='#222222')
ax_raster.set_xlabel('帧序号', fontsize=11.5, labelpad=8, color='#111111')

ax_raster.set_yticks(np.arange(n_units))
ax_raster.set_yticklabels(units, fontsize=9.8, color='#222222')
ax_raster.tick_params(axis='y', length=0, pad=6)
ax_raster.tick_params(axis='x', length=3.5, width=0.8, color='#444444', pad=5)

for spine in ['top', 'right', 'left']:
    ax_raster.spines[spine].set_visible(False)
ax_raster.spines['bottom'].set_color('#CCCCCC')

# 在分组边界处绘制浅灰分隔线，保持清晰层次
for _, g_start, g_end in dist_groups:
    if g_start > 0:
        ax_raster.axhline(g_start - 0.5, color='#D8D8D8', linestyle='-', linewidth=0.9, zorder=5)

# ------------------------------------------
# 面板 C：左侧距离分组标签带与色块（补齐完整色块与文字）
# ------------------------------------------
ax_left.set_facecolor('#FFFFFF')
ax_left.set_xlim(0, 1)
ax_left.set_ylim(n_units - 0.5, -0.5)

# 为每个场站行绘制左侧小方块标记与分组大色块
for u in range(n_units):
    row_bg = '#EFECE6' if u % 2 == 0 else '#F7F5F0'
    ax_left.add_patch(Rectangle((0.05, u - 0.40), 0.90, 0.80, facecolor=row_bg, edgecolor='none', zorder=1))
    # 左侧小状态指示块（呼应每个单元近距/中距/远距属性）
    if u < 5:
        dot_c = '#B8B0A4'
    elif u < 11:
        dot_c = '#7F8994'
    else:
        dot_c = '#5A524A'
    ax_left.add_patch(Rectangle((0.14, u - 0.28), 0.22, 0.56, facecolor=dot_c, edgecolor='none', zorder=3))

# 绘制“近距 / 中距 / 远距”纵向实心分组条与文字标签
group_bar_colors = ['#A7A29B', '#8A929A', '#5F5A55']
for idx, (g_label, g_start, g_end) in enumerate(dist_groups):
    y_top = g_start - 0.36
    height = (g_end - g_start) - 0.28
    # 右侧紧贴纵轴的竖向分组色块带
    ax_left.add_patch(
        Rectangle(
            (0.80, y_top), 0.20, height,
            facecolor=group_bar_colors[idx],
            edgecolor='none',
            zorder=4
        )
    )
    # 分组文字标签居中排版
    y_mid = 0.5 * (g_start + g_end) - 0.5
    ax_left.text(
        0.44, y_mid, g_label,
        ha='center', va='center',
        fontsize=11.0, fontweight='bold',
        color='#222222', zorder=5
    )

ax_left.axis('off')

# ------------------------------------------
# 面板 D：右侧各单元 100% 状态构成堆叠水平条目
# ------------------------------------------
ax_right.set_facecolor('#FFFFFF')

# 5 个堆叠构成分段配色（与离散栅格色系严格呼应）
comp_colors = [
    c_success,   # 首传成功/重传1次 (浅暖米白)
    c_retry2,    # 重传2次/负载中 (琥珀暖黄)
    c_load_low,  # 空闲/负载低 (浅银灰)
    c_load_high, # 负载高 (深暖灰褐)
    c_loss       # 丢包 (深褐炭黑)
]

bar_height = 0.56
for u in range(n_units):
    left_val = 0.0
    for c_idx in range(n_comp):
        w = comp_matrix[u, c_idx]
        if w > 0:
            ax_right.barh(
                u, w, left=left_val, height=bar_height,
                color=comp_colors[c_idx],
                edgecolor='#FFFFFF', linewidth=0.45,
                zorder=3
            )
            left_val += w

ax_right.set_xlim(0, 100)
ax_right.set_ylim(n_units - 0.5, -0.5)
ax_right.set_xticks([0, 50, 100])
ax_right.set_xticklabels(['0', '50%', '100%'], fontsize=10.2, color='#222222')
ax_right.set_xlabel('状态构成', fontsize=11.5, labelpad=8, color='#111111')
ax_right.set_yticks([])
ax_right.tick_params(axis='x', length=3.5, width=0.8, color='#444444', pad=5)

for spine in ['top', 'right', 'left']:
    ax_right.spines[spine].set_visible(False)
ax_right.spines['bottom'].set_color('#CCCCCC')
ax_right.grid(axis='x', linestyle=':', color='#E0E0E0', linewidth=0.6, zorder=0)

# ------------------------------------------
# 全局底部图例（画布外安全区，单行对齐零重叠）
# ------------------------------------------
legend_handles = [
    Patch(facecolor=c_success, edgecolor='#D8CFC0', linewidth=0.5, label='首传成功'),
    Patch(facecolor=c_retry1, edgecolor='#D8C398', linewidth=0.5, label='重传 1 次'),
    Patch(facecolor=c_retry2, edgecolor='#C89E4A', linewidth=0.5, label='重传 2 次'),
    Patch(facecolor=c_idle, edgecolor='#DCDAD4', linewidth=0.5, label='空闲'),
    Patch(facecolor=c_load_low, edgecolor='#C4CBD2', linewidth=0.5, label='负载低'),
    Patch(facecolor=c_load_mid, edgecolor='#7E8D9C', linewidth=0.5, label='负载中'),
    Patch(facecolor=c_load_high, edgecolor='#5A524A', linewidth=0.5, label='负载高'),
    Patch(facecolor=c_loss, edgecolor='#352D25', linewidth=0.5, label='丢包'),
]

fig.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.52, 0.012),
    ncol=8,
    frameon=False,
    fontsize=10.0,
    handlelength=1.35,
    handleheight=0.85,
    columnspacing=1.4,
    handletextpad=0.45
)

# 调整画布留白，为底部图例与左侧分组标签预留充足安全区
fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.10)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")