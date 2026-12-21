import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
from scipy import stats
from core.figures.plot_utils import get_palette, get_colormap

# =====================================================================
# 1. 全局随机种子与出版级版式配置
# =====================================================================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.major.width'] = 0.9
plt.rcParams['ytick.major.width'] = 0.9

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 从 PALETTE[0..5] 取算法主色
COLORS = [PALETTE[i] for i in range(5)]

# =====================================================================
# 2. 原创科研合成数据：高速铁路客流预测与准点率诊断
# =====================================================================
n_instances = 100  # 100个高铁客流-准点诊断场景

algo_names = ['本文方法', 'IPM', 'SQP', 'ALM', 'GA']
solve_rates = [1.00, 0.98, 0.92, 0.85, 0.72]
n_solved = [int(round(r * n_instances)) for r in solve_rates]

# 构造各算法在每个场景下的相对性能比率 r_{s,i} = t_{s,i} / min_s t_{s,i}
# 确保最小值恒为 1.0，且在对数空间内呈现清晰的阶梯分布与梯度
raw_times = np.full((len(algo_names), n_instances), np.inf)

# 基础实例耗时基准（对数正态，模拟不同客流断面的计算复杂度）
base_time = np.exp(np.random.normal(0.0, 0.45, n_instances))
base_time = np.clip(base_time, 0.6, 6.0)

scale_factors = [1.0, 1.12, 1.38, 1.95, 2.85]
spread_factors = [0.0, 0.18, 0.28, 0.36, 0.48]

for i in range(len(algo_names)):
    ns = n_solved[i]
    if i == 0:
        # 本文方法在所有场景中均达到最优或接近最优（基准耗时）
        times = base_time.copy()
    else:
        noise = np.random.lognormal(0.0, spread_factors[i], ns)
        times = base_time[:ns] * scale_factors[i] * noise
    raw_times[i, :ns] = times

# 归一化计算性能比率矩阵：r_{s,i} = t_{s,i} / min_s t_{s,i}
min_times = np.nanmin(raw_times, axis=0)
perf_ratio_matrix = raw_times / min_times[None, :]

# 确保每个实例至少有 1.0 的性能比率，且对本文方法进行平滑校准以匹配目标100%优势
perf_ratio_matrix[0, :] = np.maximum(1.0, perf_ratio_matrix[0, :] * 0.72)
# 对后续算法应用平滑上移，保证阶梯曲线具有清晰层级
for i in range(1, len(algo_names)):
    perf_ratio_matrix[i, :n_solved[i]] = np.clip(
        perf_ratio_matrix[i, :n_solved[i]] * (1.0 + 0.22 * i),
        1.0, 30.0
    )

# =====================================================================
# 3. 创建画布与双面板网格布局
# =====================================================================
fig = plt.figure(figsize=(13.8, 5.8), facecolor='#FFFFFF')
gs = GridSpec(
    1, 2, figure=fig,
    width_ratios=[1.22, 1.0],
    wspace=0.30,
    left=0.065, right=0.975, bottom=0.14, top=0.88
)

ax1 = fig.add_subplot(gs[0])
ax2 = fig.add_subplot(gs[1])
ax1.set_facecolor('#FFFFFF')
ax2.set_facecolor('#FFFFFF')

# =====================================================================
# 4. 左子面板 (a)：Dolan-Moré 性能剖面阶梯曲线
# =====================================================================
tau_max = 32.0
taus = np.logspace(0, np.log10(tau_max), 600)
linestyles = ['-', '-', '--', '-.', ':']
linewidths = [2.6, 2.2, 2.0, 1.8, 1.8]

# 2倍以内浅色背景带
ax1.axvspan(1.0, 2.0, color='#EEF4F8', alpha=0.85, zorder=0)
ax1.text(1.42, 1.02, '2 倍以内', ha='center', va='bottom',
         fontsize=9.5, color='0.35')

end_labels = []
for i in range(len(algo_names)):
    finite_ratios = perf_ratio_matrix[i][np.isfinite(perf_ratio_matrix[i])]
    rho = np.array([np.sum(finite_ratios <= tau) / n_instances for tau in taus])

    # 构造严格的阶梯曲线数据点
    step_x, step_y = [1.0], [rho[0]]
    for k in range(1, len(taus)):
        if rho[k] > step_y[-1]:
            step_x.extend([taus[k], taus[k]])
            step_y.extend([step_y[-1], rho[k]])
    step_x.append(tau_max)
    step_y.append(rho[-1])

    ax1.plot(
        step_x, step_y,
        color=COLORS[i], linestyle=linestyles[i],
        linewidth=linewidths[i],
        zorder=5 - i
    )
    # 曲线右侧端点标记与标签
    final_y = rho[-1]
    ax1.scatter([tau_max * 1.03], [final_y], color=COLORS[i],
                s=28, zorder=8 - i, clip_on=False)
    end_labels.append((final_y, i, f'{algo_names[i]} {int(round(final_y*100))}%'))

# 若端点过于接近则微调纵向显示位置，避免文字重叠
end_labels.sort(key=lambda x: x[0], reverse=True)
placed_y = []
for y_val, idx, txt in end_labels:
    if not placed_y:
        y_pos = y_val
    else:
        y_pos = min(y_val, placed_y[-1] - 0.055)
    placed_y.append(y_pos)
    ax1.text(
        tau_max * 1.06, y_pos, txt,
        color=COLORS[idx], fontsize=10.5, fontweight='bold' if idx == 0 else 'normal',
        va='center', ha='left', clip_on=False
    )

ax1.set_xscale('log')
ax1.set_xlim(1.0, tau_max)
ax1.set_ylim(0.0, 1.08)
ax1.set_xlabel(r'性能比率 $\tau$ (对数刻度)', fontsize=11, labelpad=6)
ax1.set_ylabel(r'解决比例 $\rho(\tau)$', fontsize=11, labelpad=6)

ax1.xaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16, 32]))
ax1.xaxis.set_major_formatter(FixedFormatter(['1', '2', '4', '8', '16', '32']))
ax1.xaxis.set_minor_formatter(NullFormatter())

ax1.set_yticks(np.linspace(0.0, 1.0, 6))
ax1.tick_params(axis='both', labelsize=9.5, length=4)
ax1.grid(True, which='major', linestyle='--', alpha=0.35, linewidth=0.7)
ax1.set_axisbelow(True)

# 子图角标 (a)
ax1.text(-0.09, 1.03, '(a)', transform=ax1.transAxes,
         fontsize=12, fontweight='bold', va='bottom', ha='left')

# =====================================================================
# 5. 右子面板 (b)：各算法相对运行时间散点 + 均值/中位横线 + 显著性标注
# =====================================================================
# 构造相对耗时倍数分布（对数正态分布，均在 1.0 附近及以上，体现相对运行缓冲耗时）
rng = np.random.default_rng(42)
n_pts = 28
rel_times_list = []

mu_logs = [0.05, 0.30, 0.52, 0.78]
sigma_logs = [0.22, 0.35, 0.38, 0.42]

for j in range(4):
    # 基础散点分布（相对耗时倍数）
    pts = np.exp(rng.normal(mu_logs[j], sigma_logs[j], n_pts))
    pts = np.clip(pts, 0.55, 24.0)
    pts.sort()
    rel_times_list.append(pts)

x_positions = [1, 2, 3, 4]
jit_offsets = [-0.18, 0.18, -0.16, 0.16]

# 绘制散点与均值横线
delays_means = []
for j, (x_pos, pts, j_off) in enumerate(zip(x_positions, rel_times_list, jit_offsets)):
    c = COLORS[j + 1]
    # 抖动散点
    jitter = rng.uniform(-0.14, 0.14, size=len(pts))
    ax2.scatter(
        np.full_like(pts, x_pos) + jitter,
        pts,
        color=c, alpha=0.62, s=22,
        edgecolors='none', zorder=3
    )
    # 均值与中位数横线
    mean_val = np.mean(pts)
    med_val = np.median(pts)
    delays_means.append(mean_val)

    # 误差范围竖线（均值 ± 标准差，限制在对数坐标有效范围内）
    std_val = np.std(pts)
    low_err = max(0.55, mean_val - std_val)
    high_err = mean_val + std_val
    ax2.plot([x_pos + j_off * 0.0, x_pos + j_off * 0.0], [low_err, high_err],
             color=c, linewidth=1.6, alpha=0.85, zorder=4)
    # 均值横线（黑色加粗短横）
    ax2.plot([x_pos - 0.22, x_pos + 0.22], [mean_val, mean_val],
             color='black', linewidth=2.2, zorder=6)

# 参考基准水平虚线 (y=1)
ax2.axhline(1.0, color='0.4', linestyle='--', linewidth=1.0, zorder=1)

# 顶部显著性标注（留足 ylim 顶部 25% 空间）
y_max_log = 25.0
ax2.set_yscale('log')
ax2.set_ylim(0.11, 28.0)
ax2.set_xlim(0.45, 4.55)

sig_specs = [
    (1, 2, 6.8, '***'),
    (2, 3, 10.2, '***'),
    (3, 4, 14.5, '**'),
    (2, 4, 19.5, 'ns'),
]
for x1, x2, y_br, txt in sig_specs:
    ax2.plot([x1, x1, x2, x2], [y_br * 0.90, y_br, y_br, y_br * 0.90],
             color='0.25', linewidth=1.0, zorder=5)
    ax2.text((x1 + x2) * 0.5, y_br * 1.04, txt,
             ha='center', va='bottom', fontsize=9.5, fontweight='bold', color='0.15')

# 对数坐标轴与刻度设置
ax2.yaxis.set_major_locator(FixedLocator([0.125, 0.25, 0.5, 1, 2, 4, 8, 16]))
ax2.yaxis.set_major_formatter(FixedFormatter(['0.125', '0.25', '0.5', '1', '2', '4', '8', '16']))
ax2.yaxis.set_minor_formatter(NullFormatter())

ax2.set_xticks(x_positions)
ax2.set_xticklabels(['IPM', 'SQP', 'ALM', 'GA'], fontsize=10.5)
ax2.tick_params(axis='y', labelsize=9.5, length=4)
ax2.tick_params(axis='x', length=0, pad=6)

ax2.set_ylabel('相对本文的耗时 (倍)', fontsize=11, labelpad=6)
ax2.grid(True, axis='y', which='major', linestyle='--', alpha=0.35, linewidth=0.7)
ax2.set_axisbelow(True)

# 子图角标 (b)
ax2.text(-0.09, 1.03, '(b)', transform=ax2.transAxes,
         fontsize=12, fontweight='bold', va='bottom', ha='left')

# =====================================================================
# 6. 输出保存
# =====================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()