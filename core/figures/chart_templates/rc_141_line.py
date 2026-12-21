import numpy as np
import matplotlib.pyplot as plt
from scipy.ndimage import gaussian_filter1d

from core.figures.plot_utils import get_palette, get_colormap

# ============================================================
# 全局样式与动态配色接口
# ============================================================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.major.width'] = 0.8
plt.rcParams['ytick.major.width'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

# ============================================================
# 原创科研数据合成：城市微电网储能优化与多场景碳排放响应
# 分面结构：4类微网典型负荷区（商业区、居民区、高新区、工业区）
# 指标：碳排放强度相对比值 (C/C_ref)，含每个子图的细粒度高频波动与 SEM 误差带
# 时序机制：t < 0 为高碳排基准期；t = 0 启动多端储能协同调度与负荷削峰填谷
# ============================================================
t = np.linspace(-10.0, 20.0, 211)
n_runs = 36

configs = [
    {
        'name': '商业区',
        'high': 1.26,
        'low': 0.93,
        'drop_t': 1.45,
        'drop_w': 2.15,
        'post_osc_amp': 0.008,
        'post_osc_w': 2.4,
        'bump_amp': 0.000,
        'bump_t': 9.0,
        'bump_w': 2.0,
        'base_sd': 0.020,
        'noise_sd': 0.024,
        'jitter_sd': 0.010,
        'smooth_sigma': 1.1,
        'sem_scale': 4.2,
        'ticks': [0.9, 1.2],
        'tick_labels': ['0.9', '1.2'],
        'ylim': (0.84, 1.36),
    },
    {
        'name': '居民区',
        'high': 1.40,
        'low': 1.09,
        'drop_t': 1.35,
        'drop_w': 2.10,
        'post_osc_amp': 0.006,
        'post_osc_w': 2.2,
        'bump_amp': 0.000,
        'bump_t': 9.0,
        'bump_w': 2.0,
        'base_sd': 0.020,
        'noise_sd': 0.023,
        'jitter_sd': 0.009,
        'smooth_sigma': 1.1,
        'sem_scale': 4.0,
        'ticks': [1.1, 1.4],
        'tick_labels': ['1.1', '1.4'],
        'ylim': (1.00, 1.52),
    },
    {
        'name': '高新区',
        'high': 1.00,
        'low': 0.71,
        'drop_t': 1.40,
        'drop_w': 2.05,
        'post_osc_amp': 0.005,
        'post_osc_w': 2.0,
        'bump_amp': 0.000,
        'bump_t': 9.0,
        'bump_w': 2.0,
        'base_sd': 0.018,
        'noise_sd': 0.021,
        'jitter_sd': 0.008,
        'smooth_sigma': 1.1,
        'sem_scale': 4.0,
        'ticks': [0.75, 1.00],
        'tick_labels': ['0.75', '1.00'],
        'ylim': (0.62, 1.08),
    },
    {
        'name': '工业区',
        'high': 1.66,
        'low': 1.19,
        'drop_t': 1.25,
        'drop_w': 1.85,
        'post_osc_amp': 0.012,
        'post_osc_w': 2.1,
        'bump_amp': 0.075,
        'bump_t': 8.6,
        'bump_w': 2.2,
        'base_sd': 0.022,
        'noise_sd': 0.025,
        'jitter_sd': 0.010,
        'smooth_sigma': 1.1,
        'sem_scale': 4.3,
        'ticks': [1.2, 1.6, 2.0],
        'tick_labels': ['1.2', '1.6', '2.0'],
        'ylim': (1.04, 2.02),
    },
]

# ============================================================
# 画布与 GridSpec 版式配置
# ============================================================
fig = plt.figure(figsize=(15.2, 3.65), facecolor='#FFFFFF')
gs = fig.add_gridspec(
    nrows=1,
    ncols=4,
    left=0.078,
    right=0.985,
    bottom=0.215,
    top=0.905,
    wspace=0.44,
)

axes = [fig.add_subplot(gs[0, i]) for i in range(4)]

# ============================================================
# 逐面板绘制：高频细粒度均值轨迹 + 双层 SEM 误差带
# ============================================================
for idx, (ax, cfg) in enumerate(zip(axes, configs)):
    # 依次循环取用主系列调色板
    color = PALETTE[idx % len(PALETTE)]

    # 储能启动后的 S 型降碳响应曲线（在 t=0 附近平滑过渡）
    drop = 1.0 / (1.0 + np.exp(-(t - cfg['drop_t']) / cfg['drop_w']))
    mean_base = cfg['high'] - (cfg['high'] - cfg['low']) * drop

    # 启动前的高位微幅起伏
    pre_mask = 1.0 / (1.0 + np.exp((t - 0.5) / 1.2))
    mean_base += cfg['post_osc_amp'] * 0.75 * np.sin(0.55 * (t + 10.0)) * pre_mask

    # 调度稳态后的细粒度周期震荡
    post_mask = 1.0 / (1.0 + np.exp(-(t - 2.0) / 1.2))
    mean_base += cfg['post_osc_amp'] * np.cos(0.62 * (t - 1.5)) * post_mask

    # 工业区低位后的次级微幅回升（复现双峰过渡细节）
    if cfg['bump_amp'] > 0:
        mean_base += cfg['bump_amp'] * np.exp(
            -0.5 * ((t - cfg['bump_t']) / cfg['bump_w']) ** 2
        )

    # 蒙特卡洛样本轨迹：高频细粒度噪声 + 低频漂移
    traces = np.zeros((n_runs, len(t)))
    for r in range(n_runs):
        run_offset = np.random.normal(0.0, cfg['base_sd'])
        raw_noise = np.random.normal(0.0, cfg['noise_sd'], len(t))
        smooth_noise = gaussian_filter1d(raw_noise, sigma=cfg['smooth_sigma'])
        fine_jitter = np.random.normal(0.0, cfg['jitter_sd'], len(t))
        traces[r] = mean_base + run_offset + smooth_noise + fine_jitter

    mean_curve = traces.mean(axis=0)
    sem_curve = traces.std(axis=0, ddof=1) / np.sqrt(n_runs)

    # 放大 SEM 视觉标准差以呈现清晰的阴影误差带（双层半透明增强层次）
    band_outer_up = mean_curve + cfg['sem_scale'] * 1.35 * sem_curve
    band_outer_lo = mean_curve - cfg['sem_scale'] * 1.35 * sem_curve
    band_inner_up = mean_curve + cfg['sem_scale'] * sem_curve
    band_inner_lo = mean_curve - cfg['sem_scale'] * sem_curve

    ax.fill_between(
        t,
        band_outer_lo,
        band_outer_up,
        color=color,
        alpha=0.13,
        linewidth=0,
        edgecolor='none',
        zorder=1,
    )
    ax.fill_between(
        t,
        band_inner_lo,
        band_inner_up,
        color=color,
        alpha=0.26,
        linewidth=0,
        edgecolor='none',
        zorder=2,
    )

    # 均值主曲线
    line, = ax.plot(
        t,
        mean_curve,
        color=color,
        lw=1.15,
        alpha=0.94,
        solid_capstyle='round',
        zorder=3,
    )

    # 坐标轴与脊线样式
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#333333')
    ax.spines['bottom'].set_color('#333333')

    ax.set_xlim(-14.0, 24.0)
    ax.set_xticks([-10, 0, 10, 20])
    ax.set_xticklabels(['-10', '0', '10', '20'], fontsize=9.5, color='#333333')

    ax.set_ylim(cfg['ylim'])
    ax.set_yticks(cfg['ticks'])
    ax.set_yticklabels(cfg['tick_labels'], fontsize=9.5, color='#333333')

    ax.tick_params(
        axis='both',
        direction='out',
        length=3.8,
        width=0.8,
        colors='#333333',
        pad=3.0,
    )

    # 全部子面板保留横轴时间标签
    ax.set_xlabel('时间 (s)', fontsize=10.5, color='#222222', labelpad=4.5)

    # 仅最左侧子面板显示纵轴指标名称
    if idx == 0:
        ax.set_ylabel('碳排强度比值 (C/C_ref)', fontsize=10.5, color='#222222', labelpad=6.0)

    # 顶部安全区图例（短线 + 场景名称，零重叠）
    ax.legend(
        [line],
        [cfg['name']],
        loc='upper center',
        bbox_to_anchor=(0.50, 1.01),
        frameon=False,
        fontsize=10.5,
        handlelength=1.25,
        handletextpad=0.45,
        borderaxespad=0.0,
        labelcolor='#222222',
    )

# ============================================================
# 输出高分辨率图像
# ============================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)