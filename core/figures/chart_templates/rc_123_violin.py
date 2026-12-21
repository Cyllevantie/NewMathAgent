import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局参数与出版级配置 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#4A4A4A'
plt.rcParams['axes.linewidth'] = 1.0

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 主系列色彩严格取自 PALETTE[0..5]（蓝/黄对向配色）
COLOR_CTRL = PALETTE[0]
COLOR_TRT = PALETTE[1]


# ==================== 原创合成数据生成 ====================
def generate_railway_diagnostics_data():
    """
    生成高速铁路客流预测与准点率诊断合成数据：
    包含三个运行检核周（第1周、第2周、第3周）的对照组与处理组指标样本。
    """
    # 第1周：常规运行检核期（两组差异不显著 ns）
    wk1_ctrl = np.random.normal(loc=49.5, scale=5.8, size=95)
    wk1_trt = np.random.normal(loc=50.4, scale=5.9, size=95)

    # 第2周：动态重联调度优化期（处理组显著提升 ***）
    wk2_ctrl = np.random.normal(loc=49.8, scale=5.8, size=95)
    wk2_trt = np.random.normal(loc=54.2, scale=5.4, size=95)

    # 第3周：全自动准点诊断增强期（处理组高度显著提升 ***）
    wk3_ctrl = np.random.normal(loc=50.1, scale=6.0, size=95)
    wk3_trt = np.random.normal(loc=55.9, scale=5.1, size=95)

    # 物理边界平滑截断
    ctrl_list = [np.clip(d, 34.0, 67.5) for d in [wk1_ctrl, wk2_ctrl, wk3_ctrl]]
    trt_list = [np.clip(d, 35.0, 70.0) for d in [wk1_trt, wk2_trt, wk3_trt]]

    return ctrl_list, trt_list


# ==================== 对向半小提琴 + 独立并列箱线/散点绘制 ====================
def draw_combined_group(ax, ctrl_data, trt_data, x_center,
                        color_ctrl, color_trt,
                        violin_half_width=0.44,
                        box_shift=0.26, box_width=0.135,
                        cap_width=0.085, sweep_scale=0.052,
                        alpha_fill=0.42, lw_edge=1.45,
                        point_size=4.5, zorder=1):
    """
    严格还原《分组对向半小提琴》完整统计层级与版式：
    1. 左侧为对照组独立半小提琴（向右鼓出，居于箱体左侧）；
    2. 中间并列对照组箱线/散点与处理组箱线/散点（独立完整统计层级）；
    3. 右侧为处理组独立半小提琴（向左鼓出，居于箱体右侧）；
    """
    y_low = min(np.min(ctrl_data), np.min(trt_data)) - 4.0
    y_high = max(np.max(ctrl_data), np.max(trt_data)) + 4.0
    y_grid = np.linspace(y_low, y_high, 360)

    # 对照组半小提琴基线（位于左侧）
    x_v_ctrl = x_center - 0.46
    kde_ctrl = gaussian_kde(ctrl_data, bw_method=0.36)
    dens_ctrl = kde_ctrl(y_grid)
    dens_ctrl = dens_ctrl / np.max(dens_ctrl) * violin_half_width
    x_ctrl_curve = x_v_ctrl + dens_ctrl

    # 处理组半小提琴基线（位于右侧）
    x_v_trt = x_center + 0.46
    kde_trt = gaussian_kde(trt_data, bw_method=0.36)
    dens_trt = kde_trt(y_grid)
    dens_trt = dens_trt / np.max(dens_trt) * violin_half_width
    x_trt_curve = x_v_trt - dens_trt

    # 绘制对照组左半小提琴
    ax.fill_betweenx(
        y_grid, x_v_ctrl, x_ctrl_curve,
        facecolor=color_ctrl, alpha=alpha_fill,
        edgecolor='none', zorder=zorder
    )
    ax.plot(
        x_ctrl_curve, y_grid,
        color=color_ctrl, linewidth=lw_edge, alpha=0.95, zorder=zorder + 0.4
    )

    # 绘制处理组右半小提琴
    ax.fill_betweenx(
        y_grid, x_v_trt, x_trt_curve,
        facecolor=color_trt, alpha=alpha_fill * 0.95,
        edgecolor='none', zorder=zorder
    )
    ax.plot(
        x_trt_curve, y_grid,
        color=color_trt, linewidth=lw_edge, alpha=0.95, zorder=zorder + 0.4
    )

    # 独立并列箱线图与离散抖动散点（对照组在左，处理组在右）
    def _draw_box_and_points(data, x_pos, color):
        q1, med, q3 = np.percentile(data, [25, 50, 75])
        iqr = q3 - q1
        whis_low = max(np.min(data), q1 - 1.5 * iqr)
        whis_high = min(np.max(data), q3 + 1.5 * iqr)

        # 箱体（浅色填充 + 同色边框）
        rect = Rectangle(
            (x_pos - box_width / 2.0, q1),
            box_width, q3 - q1,
            facecolor=color, alpha=0.38,
            edgecolor=color, linewidth=1.25, zorder=zorder + 2.0
        )
        ax.add_patch(rect)

        # 中位线
        ax.plot(
            [x_pos - box_width / 2.0, x_pos + box_width / 2.0],
            [med, med],
            color='#1A1A1A', linewidth=1.75, zorder=zorder + 2.8
        )

        # 上下须线与端帽
        ax.plot(
            [x_pos, x_pos], [whis_low, q1],
            color=color, linewidth=1.15, alpha=0.9, zorder=zorder + 2.2
        )
        ax.plot(
            [x_pos, x_pos], [q3, whis_high],
            color=color, linewidth=1.15, alpha=0.9, zorder=zorder + 2.2
        )
        ax.plot(
            [x_pos - cap_width / 2.0, x_pos + cap_width / 2.0],
            [whis_low, whis_low],
            color=color, linewidth=1.15, alpha=0.9, zorder=zorder + 2.2
        )
        ax.plot(
            [x_pos - cap_width / 2.0, x_pos + cap_width / 2.0],
            [whis_high, whis_high],
            color=color, linewidth=1.15, alpha=0.9, zorder=zorder + 2.2
        )

        # 离散水平扫掠抖动散点
        jitter = np.random.uniform(-sweep_scale, sweep_scale, size=len(data))
        ax.scatter(
            x_pos + jitter, data,
            s=point_size, color=color, alpha=0.55,
            edgecolors='none', zorder=zorder + 1.6
        )

    _draw_box_and_points(ctrl_data, x_center - box_shift, color_ctrl)
    _draw_box_and_points(trt_data, x_center + box_shift, color_trt)


# ==================== 主绘图流程 ====================
def main():
    ctrl_data, trt_data = generate_railway_diagnostics_data()

    # 加大画布尺寸，保证比例舒展与零文字重叠
    fig, ax = plt.subplots(figsize=(10.6, 6.4), dpi=200, facecolor='#FFFFFF')
    ax.set_facecolor('#FFFFFF')

    # 显式控制四周留白
    fig.subplots_adjust(left=0.095, right=0.975, top=0.93, bottom=0.11)

    # 三个周次中心位置，间距留足避免半小提琴与箱体触碰
    group_positions = [1.0, 2.25, 3.50]
    group_labels = ['第1周', '第2周', '第3周']
    sig_labels = ['ns', '***', '***']

    for idx, x_center in enumerate(group_positions):
        c_data = ctrl_data[idx]
        t_data = trt_data[idx]

        # 绘制完整“半小提琴 + 独立箱线/散点”组合结构
        draw_combined_group(
            ax, c_data, t_data, x_center=x_center,
            color_ctrl=COLOR_CTRL, color_trt=COLOR_TRT,
            violin_half_width=0.42,
            box_shift=0.25, box_width=0.135,
            cap_width=0.085, sweep_scale=0.052,
            alpha_fill=0.42, lw_edge=1.45,
            point_size=4.5, zorder=1
        )

        # 顶部显著性标注（在 25% 顶部安全留白区内）
        ax.text(
            x_center, 72.2, sig_labels[idx],
            ha='center', va='bottom',
            fontsize=12.5, fontweight='normal', color='#111111', zorder=6
        )

    # ==================== 坐标轴与出版级细节精修 ====================
    ax.set_xlim(0.15, 4.35)
    ax.set_ylim(28.0, 81.0)

    ax.set_xticks(group_positions)
    ax.set_xticklabels(group_labels, fontsize=12.0, color='#333333')
    ax.set_yticks([30, 40, 50, 60, 70, 80])
    ax.set_yticklabels([30, 40, 50, 60, 70, 80], fontsize=11.5, color='#333333')

    ax.set_ylabel('指标值 (单位)', fontsize=13.0, color='#222222', labelpad=10)

    # 去除上右框线，纯白背景
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#555555')
    ax.spines['bottom'].set_color('#555555')
    ax.spines['left'].set_linewidth(1.0)
    ax.spines['bottom'].set_linewidth(1.0)

    ax.tick_params(
        axis='both', which='major', direction='out',
        length=4.5, width=1.0, colors='#444444', pad=6
    )

    # 图例置于左上角安全空白区（完全避开半小提琴顶部曲线）
    legend_handles = [
        Patch(facecolor=COLOR_CTRL, edgecolor=COLOR_CTRL,
              alpha=0.55, linewidth=1.1, label='对照组'),
        Patch(facecolor=COLOR_TRT, edgecolor=COLOR_TRT,
              alpha=0.55, linewidth=1.1, label='处理组')
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc='upper left',
        bbox_to_anchor=(0.012, 0.985),
        frameon=True,
        facecolor='#FFFFFF',
        edgecolor='#CCCCCC',
        framealpha=0.96,
        fontsize=11.0,
        borderpad=0.55,
        handlelength=1.8,
        handleheight=1.0,
        labelspacing=0.45
    )
    leg.get_frame().set_linewidth(0.8)

    # 保存出版级图像
    fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()