import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 1. 全局出版级样式与原生动态配色接口
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'
plt.rcParams['text.color'] = '#111111'

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 离散分组主色严格取自 PALETTE[0..2]
COL_HIGH = PALETTE[0]   # 高剂量组
COL_LOW  = PALETTE[1]   # 低剂量组
COL_CTRL = PALETTE[2]   # 对照组

np.random.seed(42)

# ==========================================
# 2. 原创科研场景与生存数据构建
# 场景：智能制造车间多目标调度性能（高剂量组=自适应协同调度 / 低剂量组=启发式规则调度 / 对照组=传统固定排程）
# ==========================================
time_grid = np.linspace(0, 60, 301)


def make_clean_step_km(t, median_target, end_val=0.17, init_n=90, seed=10):
    """生成符合顶刊形态的阶梯生存曲线、95% CI 置信带与删失标记点"""
    lo_k, hi_k = 0.4, 4.5
    for _ in range(45):
        mid_k = 0.5 * (lo_k + hi_k)
        scale_m = median_target / (np.log(2) ** (1.0 / mid_k))
        val_60 = np.exp(-((60.0 / scale_m) ** mid_k))
        if val_60 > end_val:
            lo_k = mid_k
        else:
            hi_k = mid_k
    kappa = 0.5 * (lo_k + hi_k)
    scale_final = median_target / (np.log(2) ** (1.0 / kappa))

    # 阶梯采样
    step_pts = np.linspace(0, 60, 61)
    raw_s = np.exp(-((step_pts / scale_final) ** kappa))
    idx_map = np.searchsorted(step_pts, t, side='right') - 1
    idx_map = np.clip(idx_map, 0, len(step_pts) - 1)
    s_val = raw_s[idx_map].copy()
    s_val[0] = 1.0

    # Greenwood 近似方差与 95% CI
    var_log = (1.0 - s_val) / (np.maximum(init_n * s_val, 1.2)) * 0.65
    se_log = np.sqrt(var_log)
    ci_up = np.power(np.maximum(s_val, 1e-4), np.exp(-1.96 * se_log))
    ci_lo = np.power(np.maximum(s_val, 1e-4), np.exp(+1.96 * se_log))
    ci_up = np.clip(ci_up, 0.0, 1.0)
    ci_lo = np.clip(ci_lo, 0.0, 1.0)
    ci_up[0] = 1.0
    ci_lo[0] = 1.0

    # 沿曲线分布生成删失竖线标记
    rng = np.random.default_rng(seed)
    n_cens = 16
    c_times = np.sort(rng.uniform(4.0, 58.0, size=n_cens))
    cens_pts = []
    for ct in c_times:
        ci = min(np.searchsorted(t, ct), len(t) - 1)
        if 0.015 < s_val[ci] < 0.985:
            cens_pts.append((ct, s_val[ci]))
    return s_val, ci_lo, ci_up, cens_pts


# 对照组（绿色）：中位 ~15.2 月，60 月终点 ~0.015
s_ctrl, lo_ctrl, hi_ctrl, cens_ctrl = make_clean_step_km(
    time_grid, median_target=15.2, end_val=0.015, init_n=90, seed=101
)
# 低剂量组（橙色）：中位 ~25.0 月，60 月终点 ~0.12
s_low, lo_low, hi_low, cens_low = make_clean_step_km(
    time_grid, median_target=25.0, end_val=0.12, init_n=90, seed=102
)
# 高剂量组（蓝色）：中位 ~35.8 月，60 月终点 ~0.17
s_high, lo_high, hi_high, cens_high = make_clean_step_km(
    time_grid, median_target=35.8, end_val=0.17, init_n=90, seed=103
)

# 中位生存时间点
t_med_ctrl = 15.2
t_med_low  = 25.0
t_med_high = 35.8

# 风险人数表数据（严格对齐 0, 12, 24, 36, 48, 60 月）
eval_times = [0, 12, 24, 36, 48, 60]
risk_ctrl = [90, 50, 18, 6, 1, 0]
risk_low  = [90, 63, 42, 21, 15, 6]
risk_high = [90, 79, 57, 39, 24, 7]

# 事件/例数统计（独立列展示，杜绝拼接重叠）
events_ctrl = "82/90"
events_low  = "72/90"
events_high = "65/90"

# 统计检验标注文本
logrank_p_str = r"Log-rank P = $4.2 \times 10^{-12}$ **"
hr_high_str = "0.30 (0.22–0.43)\n" + r"P = $9.1 \times 10^{-12}$ **"
hr_low_str  = "0.46 (0.33–0.64)\n" + r"P = $3.7 \times 10^{-6}$ **"
hr_ctrl_str = "参照"

# ==========================================
# 3. 精细版式与 GridSpec 布局（留足安全区，零重叠）
# ==========================================
fig = plt.figure(figsize=(12.6, 7.6), dpi=200, facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    2, 1,
    height_ratios=[4.2, 1.45],
    hspace=0.28,
    left=0.085, right=0.76, top=0.91, bottom=0.08
)

ax_main = fig.add_subplot(gs[0])
ax_risk = fig.add_subplot(gs[1])

# ==========================================
# 4. 绘制主图：阶梯曲线 + 半透明 95% CI + 删失竖线
# ==========================================
def plot_km_group(ax, t, surv, ci_lo, ci_up, cens_pts, color, zorder=3):
    ax.fill_between(t, ci_lo, ci_up, color=color, alpha=0.16, linewidth=0, zorder=zorder - 1)
    ax.fill_between(t, ci_lo, surv, color=color, alpha=0.08, linewidth=0, zorder=zorder - 1)
    ax.step(t, surv, where='post', color=color, linewidth=2.3, zorder=zorder)
    for tc, sc in cens_pts:
        ax.plot(
            [tc, tc], [max(sc - 0.025, 0.005), min(sc + 0.025, 0.995)],
            color=color, linewidth=0.85, alpha=0.65, zorder=zorder + 1
        )


plot_km_group(ax_main, time_grid, s_ctrl, lo_ctrl, hi_ctrl, cens_ctrl, COL_CTRL, zorder=2)
plot_km_group(ax_main, time_grid, s_low,  lo_low,  hi_low,  cens_low,  COL_LOW,  zorder=3)
plot_km_group(ax_main, time_grid, s_high, lo_high, hi_high, cens_high, COL_HIGH, zorder=4)

# 中位生存期辅助虚线（50% 水平线 + 3 条垂直虚线 + 空心圆点）
ax_main.axhline(0.50, color='#666666', linestyle='--', linewidth=1.0, dashes=(4, 3), zorder=1)

for t_m, col in [
    (t_med_ctrl, COL_CTRL),
    (t_med_low,  COL_LOW),
    (t_med_high, COL_HIGH),
]:
    ax_main.plot(
        [t_m, t_m], [0.0, 0.50],
        color=col, linestyle='--', linewidth=1.0, dashes=(4, 3), alpha=0.85, zorder=1
    )
    ax_main.scatter(
        [t_m], [0.50], s=38, facecolor='#FFFFFF', edgecolor=col, linewidth=1.7, zorder=6
    )

# 主图坐标轴与刻度设置
ax_main.set_xlim(-0.8, 61.0)
ax_main.set_ylim(-0.01, 1.04)
ax_main.set_xticks(eval_times)
ax_main.set_xticklabels([str(v) for v in eval_times], fontsize=10.5)
ax_main.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
ax_main.set_yticklabels(['0.00', '0.25', '0.50', '0.75', '1.00'], fontsize=10.5)
ax_main.set_ylabel('生存概率', fontsize=12, labelpad=8)
ax_main.set_xlabel('随访时间 (月)', fontsize=12, labelpad=6)

# 去除上右框线，留足顶部空间
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)
ax_main.tick_params(axis='both', direction='out', length=4.5, width=0.9)

# 顶部 Log-rank P 标注
ax_main.text(
    1.0, 1.01, logrank_p_str,
    transform=ax_main.transAxes,
    ha='center', va='bottom', fontsize=11.5
)

# ==========================================
# 5. 右侧 HR (95% CI) 独立安全区标注（画布外，彻底避免遮挡曲线）
# ==========================================
ax_hr = fig.add_axes([0.775, 0.46, 0.21, 0.38])
ax_hr.set_facecolor('#FFFFFF')
ax_hr.set_xlim(0, 1)
ax_hr.set_ylim(0, 1)
ax_hr.axis('off')

# 表头
ax_hr.text(0.08, 0.93, "HR (95% CI)", fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

# 高剂量组 HR
ax_hr.plot([0.04, 0.04], [0.62, 0.80], color=COL_HIGH, linewidth=3.0, solid_capstyle='butt')
ax_hr.text(0.11, 0.78, "0.30 (0.22–0.43)", fontsize=10.0, ha='left', va='center', color='#111111')
ax_hr.text(0.11, 0.64, r"P = $9.1 \times 10^{-12}$ **", fontsize=9.5, ha='left', va='center', color='#333333')

# 低剂量组 HR
ax_hr.plot([0.04, 0.04], [0.34, 0.52], color=COL_LOW, linewidth=3.0, solid_capstyle='butt')
ax_hr.text(0.11, 0.50, "0.46 (0.33–0.64)", fontsize=10.0, ha='left', va='center', color='#111111')
ax_hr.text(0.11, 0.36, r"P = $3.7 \times 10^{-6}$ **", fontsize=9.5, ha='left', va='center', color='#333333')

# 对照组参照
ax_hr.plot([0.04, 0.04], [0.09, 0.23], color=COL_CTRL, linewidth=3.0, solid_capstyle='butt')
ax_hr.text(0.11, 0.16, "参照", fontsize=10.0, ha='left', va='center', color='#111111')

# ==========================================
# 6. 下方严格对齐的「风险人数表 (Number at Risk)」与「事件/例数」
# ==========================================
ax_risk.set_xlim(-0.8, 61.0)
ax_risk.set_ylim(-0.2, 3.5)
ax_risk.axis('off')

# 表头
ax_risk.text(-2.2, 3.25, "风险人数", fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')
ax_risk.text(63.2, 3.25, "事件/例数", fontsize=10.5, fontweight='bold', ha='left', va='center', color='#111111')

# 三组风险表行（从上到下或从下到上严格与色条对齐，留足行距）
row_specs = [
    (2.35, "高剂量组", COL_HIGH, risk_high, events_high),
    (1.25, "低剂量组", COL_LOW,  risk_low,  events_low),
    (0.15, "对照组",   COL_CTRL, risk_ctrl, events_ctrl),
]

for y_pos, label, col, risk_vals, ev_str in row_specs:
    # 左侧分组标签（位于轴外左侧，右对齐无重叠）
    ax_risk.text(
        -2.2, y_pos, label,
        color=col, fontsize=10.5, fontweight='bold',
        ha='left', va='center'
    )
    # 对应随访时间点的人数
    for t_val, n_val in zip(eval_times, risk_vals):
        ax_risk.text(
            t_val, y_pos, str(n_val),
            color=col, fontsize=10.2,
            ha='center', va='center'
        )
    # 右侧独立列展示事件/例数（与风险表拉开水平距离）
    ax_risk.text(
        63.2, y_pos, ev_str,
        color=col, fontsize=10.2,
        ha='left', va='center'
    )

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")