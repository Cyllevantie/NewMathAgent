import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette, get_colormap

# =========================================================
# 全局样式与字体配置
# =========================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['mathtext.fontset'] = 'dejavusans'

PALETTE = get_palette('auto')
CMAP = get_colormap()
np.random.seed(42)

# 主系列色彩取自 PALETTE[0..5]
color_A = PALETTE[0]
color_B = PALETTE[2] if len(PALETTE) > 2 else PALETTE[1 % len(PALETTE)]

# =========================================================
# 原创合成科研数据：智能制造车间多目标调度性能
# 指标：效能提升比 IR (95% CI)，参照基线 = 1.0
# 严格对齐目标参考图的 19 行层级结构（总体 + 18 个核心工艺单元）
# =========================================================
# 字段: (工艺单元, 工单数, A_IR, A_low, A_high, P_A, B_IR, B_low, B_high, P_B)
data = [
    ("总体产线", 31290, 1.12, 1.02, 1.23, r"$9.74\times 10^{-18}$ **", 1.07, 0.94, 1.22, r"$2.24\times 10^{-7}$ **"),
    ("冲压单元",  1120, 2.65, 2.05, 3.42, r"$3.66\times 10^{-39}$ **", 1.52, 1.26, 1.83, r"$1.00\times 10^{-25}$ **"),
    ("焊装单元",  1079, 1.36, 1.16, 1.59, r"$8.03\times 10^{-8}$ **",  1.24, 1.10, 1.40, r"$4.14\times 10^{-5}$ **"),
    ("涂装单元",   752, 1.44, 1.19, 1.74, r"$1.73\times 10^{-5}$ **",  1.19, 1.01, 1.40, r"$7.32\times 10^{-5}$ **"),
    ("总装单元",   155, 2.16, 1.48, 3.15, r"$1.09\times 10^{-3}$ **",  1.11, 0.74, 1.66, "0.248"),
    ("电池模组",   183, 1.56, 1.06, 2.30, r"$5.82\times 10^{-3}$ **",  1.01, 0.72, 1.42, "0.114"),
    ("电驱装配",   540, 1.31, 1.06, 1.62, r"$1.31\times 10^{-6}$ **",  0.89, 0.68, 1.16, "0.074"),
    ("精密机加",   460, 1.15, 0.92, 1.44, "0.105",                     1.36, 1.01, 1.83, "0.033 *"),
    ("压铸车间",   927, 1.56, 1.25, 1.95, r"$2.39\times 10^{-10}$ **", 1.06, 0.86, 1.30, r"$6.05\times 10^{-5}$ **"),
    ("注塑成型",  2948, 0.92, 0.82, 1.04, r"$7.00\times 10^{-5}$ **",  1.19, 1.03, 1.37, r"$2.37\times 10^{-6}$ **"),
    ("表面处理",   942, 1.46, 1.15, 1.85, r"$1.72\times 10^{-4}$ **",  1.16, 0.82, 1.64, "0.595"),
    ("物流AGV",    872, 1.55, 1.19, 2.02, r"$8.52\times 10^{-4}$ **",  0.92, 0.68, 1.25, "0.022 *"),
    ("立体仓储",  2863, 1.18, 1.05, 1.33, "0.058",                     1.02, 0.85, 1.22, "0.945"),
    ("质检工位",  6901, 1.12, 1.02, 1.23, "0.018 *",                   0.94, 0.82, 1.08, r"$3.57\times 10^{-4}$ **"),
    ("包装码垛",   676, 1.02, 0.78, 1.33, "0.918",                     1.00, 0.72, 1.39, "0.683"),
    ("数控车削",  1535, 1.05, 0.85, 1.30, "0.691",                     1.05, 0.80, 1.38, "0.778"),
    ("柔性夹具",  1433, 1.32, 1.08, 1.62, r"$3.14\times 10^{-3}$ **",  1.08, 0.85, 1.37, "0.768"),
    ("协作机器",   337, 1.25, 0.92, 1.70, "0.132",                     0.95, 0.68, 1.33, "0.245"),
    ("视觉分拣",  8207, 0.95, 0.86, 1.05, r"$6.50\times 10^{-7}$ **",  0.98, 0.85, 1.13, r"$7.22\times 10^{-10}$ **"),
]

n_rows = len(data)

# =========================================================
# 画布与主森林图区域设置（纯白背景，留足外安全区与列间距）
# =========================================================
fig = plt.figure(figsize=(13.8, 11.2), facecolor='white')
# 显式坐标轴区域：左侧 25% 给工艺单元与工单数，中间 39% 给森林图，右侧 36% 给 P 值列
ax = fig.add_axes([0.25, 0.16, 0.39, 0.77])
ax.set_facecolor('white')

# Y 轴从上到下排列
y_pos = np.arange(n_rows, dtype=float)
y_offset = 0.16  # 双策略上下微错位，避免标记遮挡

# =========================================================
# 绘制置信区间误差棒与菱形标记
# =========================================================
for i, row in enumerate(data):
    unit, count, a_ir, a_low, a_high, p_a, b_ir, b_low, b_high, p_b = row

    # 策略 A：实心菱形 + 深色误差线（绘于 y + y_offset）
    a_err_low = max(a_ir - a_low, 1e-4)
    a_err_high = max(a_high - a_ir, 1e-4)
    ax.errorbar(
        a_ir, y_pos[i] + y_offset,
        xerr=[[a_err_low], [a_err_high]],
        fmt='D', markersize=6.0,
        color=color_A, ecolor=color_A,
        elinewidth=1.75, capsize=0,
        markerfacecolor=color_A, markeredgecolor=color_A,
        markeredgewidth=1.1, zorder=3
    )

    # 策略 B：空心菱形 + 对比色误差线（绘于 y - y_offset）
    b_err_low = max(b_ir - b_low, 1e-4)
    b_err_high = max(b_high - b_ir, 1e-4)
    ax.errorbar(
        b_ir, y_pos[i] - y_offset,
        xerr=[[b_err_low], [b_err_high]],
        fmt='D', markersize=6.0,
        color=color_B, ecolor=color_B,
        elinewidth=1.40, capsize=0,
        markerfacecolor='white', markeredgecolor=color_B,
        markeredgewidth=1.55, zorder=4
    )

# =========================================================
# 坐标轴与参考线设置
# =========================================================
ax.set_xscale('log')
ax.set_xlim(0.46, 3.85)
ax.axvline(1.0, color='#222222', linestyle='--', linewidth=1.1, zorder=1)

ax.set_xticks([1, 2, 3])
ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
ax.xaxis.set_minor_locator(ticker.NullLocator())

ax.set_ylim(n_rows - 0.35, -1.95)

# 仅保留底部轴线，去除上/左/右冗余框线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_visible(False)
ax.spines['bottom'].set_visible(True)
ax.spines['bottom'].set_linewidth(0.95)
ax.spines['bottom'].set_color('#222222')

ax.tick_params(axis='y', left=False, right=False, labelleft=False)
ax.tick_params(axis='x', bottom=True, top=False, length=4.5, width=0.95, pad=5, labelsize=11.0)

ax.set_xlabel("效能提升比 IR (95% CI)", fontsize=12.0, labelpad=8, color='#111111')

# =========================================================
# 表格列文本排版（通过混合轴坐标确保绝对行对齐与零重叠）
# =========================================================
x_col_unit = -0.285   # 工艺单元名称（左对齐）
x_col_count = -0.045  # 工单数（右对齐）
x_col_pa = 1.060      # P_A 列（左对齐）
x_col_pb = 1.485      # P_B 列（左对齐，加大列间距避免与P_A贴近）

# 表头
header_y = -0.82
ax.text(x_col_unit, header_y, "工艺单元", transform=ax.get_yaxis_transform(),
        fontsize=11.5, fontweight='bold', ha='left', va='center', color='#111111')
ax.text(x_col_count, header_y, "工单数", transform=ax.get_yaxis_transform(),
        fontsize=11.5, fontweight='bold', ha='right', va='center', color='#111111')
ax.text(x_col_pa, header_y, "P (策略A)", transform=ax.get_yaxis_transform(),
        fontsize=11.5, fontweight='bold', ha='left', va='center', color='#111111')
ax.text(x_col_pb, header_y, "P (策略B)", transform=ax.get_yaxis_transform(),
        fontsize=11.5, fontweight='bold', ha='left', va='center', color='#111111')

# 数据行
for i, row in enumerate(data):
    unit, count, a_ir, a_low, a_high, p_a, b_ir, b_low, b_high, p_b = row
    y = y_pos[i]

    ax.text(x_col_unit, y, unit, transform=ax.get_yaxis_transform(),
            fontsize=11.0, ha='left', va='center', color='#111111')
    ax.text(x_col_count, y, f"{count:,}", transform=ax.get_yaxis_transform(),
            fontsize=11.0, ha='right', va='center', color='#111111')
    ax.text(x_col_pa, y, p_a, transform=ax.get_yaxis_transform(),
            fontsize=11.0, ha='left', va='center', color='#111111')
    ax.text(x_col_pb, y, p_b, transform=ax.get_yaxis_transform(),
            fontsize=11.0, ha='left', va='center', color='#111111')

# 表头分隔线
ax.axhline(-0.42, color='#222222', linewidth=0.85, clip_on=False, zorder=2)

# =========================================================
# 参照组与显著性说明（完整保留参考图底部说明）
# =========================================================
ax.text(x_col_unit - 0.06, -1.55, "参照组：策略基线（120 万工单）",
        transform=ax.get_yaxis_transform(),
        fontsize=10.8, ha='left', va='center', color='#111111')
ax.text(x_col_unit - 0.06, -1.88, "注：* 表示 P < 0.05；** 表示 P < 0.001",
        transform=ax.get_yaxis_transform(),
        fontsize=10.0, ha='left', va='center', color='#444444')

# =========================================================
# 图例（置于画布底部安全区）
# =========================================================
legend_handles = [
    Line2D([0], [0], marker='D', color='w', label='策略 A（强化学习调度）',
           markerfacecolor=color_A, markeredgecolor=color_A, markersize=7.2),
    Line2D([0], [0], marker='D', color='w', label='策略 B（启发式协同）',
           markerfacecolor='white', markeredgecolor=color_B, markeredgewidth=1.6, markersize=7.2),
]
ax.legend(handles=legend_handles, loc='upper center', bbox_to_anchor=(0.58, -0.105),
          ncol=2, frameon=False, fontsize=11.2, handletextpad=0.5, columnspacing=2.4)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()