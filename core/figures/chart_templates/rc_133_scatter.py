import numpy as np
import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory
from scipy import stats

# 原生动态配色与字体配置
from core.figures.plot_utils import get_palette, get_colormap

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 固定随机种子以保证完全可复现
np.random.seed(42)


def main():
    # 若 get_palette 返回长度不足，提供高保真科研淡雅色系回退兜底
    def pick_color(idx):
        if PALETTE is not None and len(PALETTE) > idx:
            c = PALETTE[idx]
            if isinstance(c, (list, tuple, np.ndarray)) and len(c) >= 3 and not isinstance(c[0], str):
                return c
            if isinstance(c, str):
                return c
        fallback = [
            '#7EB0B5',  # 青黛
            '#8C9CC6',  # 雾霭蓝
            '#E3A58A',  # 暖杏橙
            '#B69EC8',  # 浅紫罗兰
            '#DF8E99',  # 柔绯红
            '#ECD07E',  # 琥珀黄
        ]
        return fallback[idx % len(fallback)]

    group_colors = [pick_color(i) for i in range(6)]
    color_top_arrow = '#8B7DB8'   # 增强方向紫
    color_bot_arrow = '#6A8DB5'   # 削弱方向蓝
    text_dark = '#1F1F1F'
    text_sub = '#4A4A4A'

    # ==========================================
    # 1. 合成原创科研数据：智能制造车间多目标调度性能
    # ==========================================
    # 6类典型调度策略组：0:自适应重排 1:并行装配 2:瓶颈缓冲 3:柔性换模 4:能耗约束 5:预防维护
    n_total = 42
    x_base = np.linspace(-82, 78, n_total)
    x_base += np.random.normal(0, 3.8, size=n_total)
    x_base = np.clip(x_base, -84, 82)

    true_slope = 0.00485
    true_intercept = 0.008
    y_base = true_slope * x_base + true_intercept + np.random.normal(0, 0.028, size=n_total)

    # 替换/固定关键代表性特征点以匹配高保真象限分布与标签对应
    anchor_points = [
        # (x, y, group_idx)
        (79.2, 0.398, 4),    # M15 自适应重排 (右上粉红)
        (74.5, 0.376, 1),    # M26 并行装配 (右上蓝灰)
        (43.0, 0.172, 2),    # M32 优先级队列
        (35.5, 0.148, 0),    # M06 能耗约束
        (-84.0, -0.448, 3),  # M14 瓶颈缓冲 (左下绯红)
        (-79.0, -0.418, 5),  # M79 鲁棒重调度 (左下紫罗兰)
    ]
    for idx, (ax_x, ax_y, _) in enumerate(anchor_points):
        x_base[idx] = ax_x
        y_base[idx] = ax_y

    # 分配分组编号
    group_ids = np.array([i % 6 for i in range(n_total)])
    for idx, (_, _, g_id) in enumerate(anchor_points):
        group_ids[idx] = g_id

    # 线性回归与 95% 置信带计算
    reg = stats.linregress(x_base, y_base)
    slope, intercept, r_val, p_val, std_err = reg
    x_fit = np.linspace(-86, 86, 240)
    y_fit = slope * x_fit + intercept

    n_obs = len(x_base)
    x_mean = np.mean(x_base)
    sxx = np.sum((x_base - x_mean) ** 2)
    y_pred_pts = slope * x_base + intercept
    residual_sum_sq = np.sum((y_base - y_pred_pts) ** 2)
    s_sq = residual_sum_sq / (n_obs - 2)
    ci_band = 1.96 * np.sqrt(s_sq * (1.0 / n_obs + (x_fit - x_mean) ** 2 / sxx))

    # ==========================================
    # 2. 创建画布与版式结构
    # ==========================================
    fig = plt.figure(figsize=(9.4, 7.6), facecolor='#FFFFFF')
    ax = fig.add_axes([0.25, 0.22, 0.67, 0.71])
    ax.set_facecolor('#FFFFFF')

    # 设置坐标轴范围
    x_min, x_max = -92, 92
    y_min, y_max = -0.52, 0.50
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    # 零点参考虚线
    ax.axvline(0, color='#7F7F7F', linestyle=(0, (5, 4)), linewidth=0.95, alpha=0.85, zorder=1)
    ax.axhline(0, color='#7F7F7F', linestyle=(0, (5, 4)), linewidth=0.95, alpha=0.85, zorder=1)

    # 绘制 95% 置信阴影带与回归主线
    ax.fill_between(
        x_fit,
        y_fit - ci_band,
        y_fit + ci_band,
        color='#C9C9C9',
        alpha=0.55,
        linewidth=0,
        zorder=2,
    )
    ax.plot(x_fit, y_fit, color='#141414', linewidth=1.85, zorder=4)

    # 绘制散点
    for g_idx in range(6):
        mask = group_ids == g_idx
        ax.scatter(
            x_base[mask],
            y_base[mask],
            s=54,
            color=group_colors[g_idx],
            alpha=0.88,
            edgecolors='#FFFFFF',
            linewidths=0.65,
            zorder=5,
        )

    # ==========================================
    # 3. 统计检验注释与代表性点标签（零重叠布局）
    # ==========================================
    # 科学计数法格式化 P 值
    exp_p = int(np.floor(np.log10(p_val)))
    mant_p = p_val / (10 ** exp_p)
    stat_text = f"r = {r_val:.2f}\nP = {mant_p:.1f}×10$^{{{exp_p}}}$"
    ax.text(
        -83.5,
        0.435,
        stat_text,
        fontsize=11,
        color=text_dark,
        ha='left',
        va='top',
        linespacing=1.35,
        zorder=8,
    )

    # 内联带色点标签辅助函数
    def add_bullet_label(x_dot, y_dot, text_str, color):
        ax.scatter(
            [x_dot],
            [y_dot],
            s=34,
            color=color,
            alpha=0.92,
            edgecolors='#FFFFFF',
            linewidths=0.5,
            zorder=9,
        )
        ax.text(
            x_dot + 3.2,
            y_dot,
            text_str,
            fontsize=10.2,
            color=text_dark,
            ha='left',
            va='center',
            zorder=9,
        )

    # 右上高响应区标签组
    add_bullet_label(24.0, 0.420, "M15 自适应重排", group_colors[4])
    add_bullet_label(24.0, 0.368, "M26 并行装配", group_colors[1])

    # 右中高响应次区标签组
    add_bullet_label(12.0, 0.275, "M32 优先级队列", group_colors[2])
    add_bullet_label(12.0, 0.223, "M06 能耗约束", group_colors[0])

    # 左下低响应区标签组（置于回归带安全下方空白区）
    add_bullet_label(-74.5, -0.405, "M14 瓶颈缓冲", group_colors[3])
    add_bullet_label(-74.5, -0.462, "M79 鲁棒重调度", group_colors[5])

    # ==========================================
    # 4. 双侧分段方向箭头与多层级外置坐标注释
    # ==========================================
    # (A) 左侧纵向分段箭头（以 y=0 为界）
    trans_yarrow = blended_transform_factory(ax.transAxes, ax.transData)
    x_arrow_y = -0.145

    # 上半段：响应增强
    ax.annotate(
        "",
        xy=(x_arrow_y, 0.475),
        xytext=(x_arrow_y, 0.012),
        xycoords=trans_yarrow,
        textcoords=trans_yarrow,
        arrowprops=dict(
            arrowstyle='-|>,head_length=0.75,head_width=0.35',
            color=color_top_arrow,
            lw=1.6,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=10,
    )
    # 下半段：响应削弱
    ax.annotate(
        "",
        xy=(x_arrow_y, -0.485),
        xytext=(x_arrow_y, -0.012),
        xycoords=trans_yarrow,
        textcoords=trans_yarrow,
        arrowprops=dict(
            arrowstyle='-|>,head_length=0.75,head_width=0.35',
            color=color_bot_arrow,
            lw=1.6,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=10,
    )
    # 零点处分隔短横线
    ax.plot(
        [x_arrow_y - 0.012, x_arrow_y + 0.012],
        [0.0, 0.0],
        transform=trans_yarrow,
        color='#5A5A5A',
        lw=1.1,
        clip_on=False,
    )

    # 纵向箭头说明文字
    ax.text(
        x_arrow_y - 0.028,
        0.245,
        "增加更多",
        transform=trans_yarrow,
        fontsize=10.8,
        color=text_sub,
        rotation=90,
        ha='center',
        va='center',
        clip_on=False,
    )
    ax.text(
        x_arrow_y - 0.028,
        -0.245,
        "减少更多",
        transform=trans_yarrow,
        fontsize=10.8,
        color=text_sub,
        rotation=90,
        ha='center',
        va='center',
        clip_on=False,
    )

    # 最左侧纵轴总标题
    ax.text(
        -0.355,
        0.0,
        "调度响应指数 T1",
        transform=ax.transAxes,
        fontsize=13.0,
        color=text_dark,
        rotation=90,
        ha='center',
        va='center',
        clip_on=False,
    )

    # (B) 底部横向分段箭头（以 x=0 为界）
    trans_xarrow = blended_transform_factory(ax.transData, ax.transAxes)
    y_arrow_x = -0.125

    # 左半段：常规富集
    ax.annotate(
        "",
        xy=(-88.0, y_arrow_x),
        xytext=(-1.8, y_arrow_x),
        xycoords=trans_xarrow,
        textcoords=trans_xarrow,
        arrowprops=dict(
            arrowstyle='-|>,head_length=0.75,head_width=0.35',
            color=color_bot_arrow,
            lw=1.6,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=10,
    )
    # 右半段：高负荷/瓶颈富集
    ax.annotate(
        "",
        xy=(88.0, y_arrow_x),
        xytext=(1.8, y_arrow_x),
        xycoords=trans_xarrow,
        textcoords=trans_xarrow,
        arrowprops=dict(
            arrowstyle='-|>,head_length=0.75,head_width=0.35',
            color=color_top_arrow,
            lw=1.6,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=10,
    )
    # 零点处分隔短竖线
    ax.plot(
        [0.0, 0.0],
        [y_arrow_x - 0.015, y_arrow_x + 0.015],
        transform=trans_xarrow,
        color='#5A5A5A',
        lw=1.1,
        clip_on=False,
    )

    # 横向箭头说明文字
    ax.text(
        -44.5,
        y_arrow_x - 0.062,
        "标准工况富集",
        transform=trans_xarrow,
        fontsize=10.8,
        color=text_sub,
        ha='center',
        va='center',
        clip_on=False,
    )
    ax.text(
        44.5,
        y_arrow_x - 0.062,
        "高负荷/多瓶颈富集",
        transform=trans_xarrow,
        fontsize=10.8,
        color=text_sub,
        ha='center',
        va='center',
        clip_on=False,
    )

    # 底部横轴总标题
    ax.text(
        0.5,
        -0.245,
        "调度工况复杂度综合指标 C",
        transform=ax.transAxes,
        fontsize=13.0,
        color=text_dark,
        ha='center',
        va='center',
        clip_on=False,
    )

    # 主刻度与边框样式
    ax.set_xticks([-80, -40, 0, 40, 80])
    ax.set_yticks([-0.4, -0.2, 0.0, 0.2, 0.4])
    ax.tick_params(axis='both', which='major', labelsize=10.2, colors=text_dark, length=4.5, width=0.9)

    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)
    for spine in ['left', 'bottom']:
        ax.spines[spine].set_color('#333333')
        ax.spines[spine].set_linewidth(1.0)

    # 输出并保存
    plt.show()
    return fig


if __name__ == "__main__":
    main()