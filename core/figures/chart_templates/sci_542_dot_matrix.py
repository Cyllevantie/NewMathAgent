import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 17 簇群/模块（脱敏中文化）
COL_LABELS = [
    "C8 高响应簇 (特征组 A)",
    "C5 高响应簇 (特征组 B)",
    "C34 低响应簇 (特征组 C)",
    "C21 低响应簇 (特征组 D)",
    "C31 核心枢纽区",
    "C25 调控单元甲",
    "C18 基础响应单元",
    "C36 协同单元甲",
    "C28 协同单元乙",
    "C15 通道模块 A",
    "C40 转换模块 B",
    "C29 边界传输模块",
    "C26 储能与负载模块",
    "C9 表层接口模块",
    "C38 感应接口模块",
    "C17 动态低响应区",
    "C41 稳定低响应区",
]

# 51 观测指标（自上而下，脱敏中文化）
ROW_LABELS = [
    r"状态波动指标 (文献$^{50}$)",
    "敏感性系数 (队列 A)",
    "高阶配置指数 (队列 A)",
    "累计运行周期 (队列 A)",
    "外部扰动状态 (队列 A)",
    "时序偏好特征 (队列 A)",
    r"离散偏差指标 (文献$^{48}$)",
    r"注意分配指数 (文献$^{49}$)",
    "综合负载指数 (队列 A)",
    "并发子任务数 (队列 A)",
    r"平均存活时长 (文献$^{52}$)",
    r"极端耐久度 (文献$^{55}$)",
    r"脆弱度评分 (文献$^{54}$)",
    "初始阈值周期 (队列 A)",
    "衰减切换周期 (队列 A)",
    "稳态失衡指标 (队列 A)",
    r"长程漂移指标 (文献$^{60}$)",
    "一级单元计数 (队列 A)",
    "二级单元计数 (队列 A)",
    "二级分布宽度 (队列 A)",
    "平均单元容积 (队列 A)",
    "高频散射计数 (队列 A)",
    "平均负载密度 (队列 A)",
    "三级单元计数 (队列 A)",
    "平均缓冲容积 (队列 A)",
    "缓冲分布宽度 (队列 A)",
    "缓冲节点计数 (队列 A)",
    "核心调度计数 (队列 A)",
    "形态比校正指标 (联合集)",
    "形态比校正指标 (队列 A)",
    "总响应节点数 (队列 A)",
    "表层异常指标 (队列 A)",
    "局部干扰指数 (队列 A)",
    "通道阻塞指标 (队列 A)",
    "输入输出异常 (队列 A)",
    "低活跃度指标 (队列 A)",
    "自激振荡指标 (队列 A)",
    "自激振荡指标(稳健) (队列 A)",
    r"主干拥塞指数 (文献$^{58}$)",
    r"主干拥塞指数 (文献$^{57}$)",
    r"节律失稳指标 (文献$^{56}$)",
    "传输异常综合 (队列 A)",
    "峰值通道压力 (队列 A)",
    "谷值通道压力 (队列 A)",
    "最大吞吐容量 (队列 A)",
    "动态吞吐比值 (队列 A)",
    "结构刚度评分 (队列 A)",
    "纵向尺度指标 (队列 A)",
    "表层退化类型 IV (队列 A)",
    "表层退化类型 I (队列 A)",
    "基准能耗速率 (队列 A)",
]

# 精确采样的原图色带节点（z=0 -> z=6+）
_COLORBAR_STOPS_RGB = np.array([
    [254, 243, 239],
    [253, 225, 213],
    [253, 198, 177],
    [253, 168, 139],
    [252, 135, 102],
    [251, 103, 73],
    [240, 65, 46],
    [215, 36, 32],
    [185, 18, 25],
    [150, 10, 19],
    [102, 0, 13],
], dtype=float) / 255.0

# 154 个气泡的精确坐标与采样值: (row, col, radius_px, r, g, b)
_RAW_BUBBLES = [
    (0, 0, 10.49, 253, 150, 119), (0, 1, 10.69, 253, 148, 118),
    (0, 2, 9.80, 245, 85, 61), (0, 3, 14.30, 122, 5, 14),
    (0, 15, 11.30, 244, 79, 57),
    (1, 0, 10.76, 251, 132, 100), (1, 1, 10.60, 252, 147, 117),
    (1, 2, 7.74, 252, 146, 114), (1, 3, 12.91, 184, 19, 25),
    (1, 10, 7.20, 250, 134, 101), (1, 15, 9.71, 251, 141, 108),
    (2, 0, 9.79, 254, 156, 124), (2, 1, 9.74, 252, 165, 137),
    (2, 2, 9.10, 243, 74, 53), (2, 3, 13.15, 106, 0, 12),
    (2, 15, 10.34, 248, 90, 65), (2, 16, 7.27, 252, 119, 89),
    (3, 1, 10.48, 253, 146, 114), (3, 2, 7.94, 252, 139, 107),
    (3, 3, 13.30, 102, 0, 13), (3, 15, 10.03, 252, 104, 74),
    (4, 1, 11.03, 251, 130, 99), (4, 3, 13.01, 197, 22, 27),
    (4, 15, 10.39, 251, 114, 82),
    (5, 2, 9.11, 246, 86, 62), (5, 3, 11.66, 226, 45, 38),
    (5, 10, 7.94, 252, 119, 88), (5, 15, 11.04, 247, 92, 64),
    (5, 16, 6.89, 252, 165, 137),
    (6, 2, 9.29, 237, 57, 43), (6, 3, 14.30, 151, 12, 19),
    (6, 8, 8.27, 252, 159, 128), (6, 15, 10.22, 248, 94, 66),
    (6, 16, 6.48, 252, 167, 138),
    (7, 2, 7.78, 252, 158, 128), (7, 3, 12.22, 249, 95, 67),
    (7, 15, 10.20, 251, 118, 87),
    (8, 2, 8.21, 251, 111, 78), (8, 3, 10.09, 240, 65, 48),
    (8, 15, 10.51, 239, 59, 44),
    (9, 2, 8.57, 251, 134, 102), (9, 3, 11.90, 248, 94, 66),
    (10, 2, 7.84, 252, 168, 140), (10, 3, 11.99, 249, 101, 71),
    (10, 10, 7.96, 253, 155, 126),
    (11, 1, 15.60, 251, 108, 76), (11, 4, 12.37, 252, 129, 96),
    (11, 12, 14.40, 252, 165, 137),
    (12, 0, 12.55, 251, 108, 76), (12, 2, 8.72, 252, 120, 88),
    (12, 3, 9.15, 253, 169, 141), (12, 16, 8.00, 252, 146, 114),
    (13, 3, 9.87, 251, 141, 108), (13, 15, 12.03, 245, 83, 60),
    (14, 15, 12.91, 251, 141, 108), (14, 16, 12.62, 252, 123, 91),
    (15, 10, 8.57, 252, 151, 121), (15, 15, 10.09, 251, 164, 136),
    (16, 5, 14.40, 251, 121, 89),
    (17, 5, 10.93, 251, 141, 108), (17, 6, 14.20, 216, 36, 35),
    (17, 7, 13.58, 214, 34, 33), (17, 8, 12.89, 239, 59, 44),
    (18, 5, 12.26, 251, 141, 108), (18, 6, 11.60, 251, 141, 108),
    (18, 9, 9.98, 252, 169, 139), (18, 15, 12.95, 252, 104, 74),
    (18, 16, 8.08, 252, 170, 142),
    (19, 6, 11.37, 251, 156, 126),
    (20, 5, 11.24, 252, 161, 132), (20, 6, 11.89, 252, 143, 112),
    (20, 7, 9.27, 251, 159, 128), (20, 15, 10.33, 252, 167, 138),
    (20, 16, 8.90, 253, 152, 122),
    (21, 5, 12.90, 247, 96, 67), (21, 8, 9.51, 251, 164, 136),
    (21, 15, 9.79, 252, 152, 120), (21, 16, 7.82, 253, 169, 141),
    (22, 5, 13.66, 252, 123, 91), (22, 6, 13.55, 246, 88, 61),
    (22, 9, 11.89, 251, 164, 134), (22, 15, 11.45, 252, 143, 112),
    (23, 5, 15.20, 236, 56, 42), (23, 6, 14.60, 216, 36, 35),
    (23, 7, 13.42, 229, 48, 39), (23, 8, 12.46, 247, 89, 64),
    (24, 5, 11.71, 253, 150, 119), (24, 6, 14.80, 191, 20, 26),
    (24, 8, 11.26, 251, 136, 105),
    (25, 5, 12.02, 251, 141, 108), (25, 6, 15.50, 210, 32, 32),
    (25, 11, 10.34, 251, 166, 137),
    (26, 5, 11.66, 253, 150, 119), (26, 6, 17.50, 168, 15, 20),
    (27, 5, 20.80, 158, 13, 20), (27, 6, 17.60, 204, 25, 29),
    (28, 5, 10.73, 252, 163, 133), (28, 12, 12.73, 209, 31, 31),
    (28, 15, 13.69, 251, 116, 84),
    (29, 5, 11.21, 251, 156, 126), (29, 12, 12.05, 246, 86, 62),
    (29, 15, 14.20, 251, 134, 101),
    (30, 5, 15.40, 179, 18, 24), (30, 6, 15.80, 168, 15, 20),
    (30, 7, 9.72, 251, 130, 99), (30, 11, 9.41, 253, 151, 120),
    (30, 15, 9.32, 253, 150, 119),
    (31, 6, 13.74, 252, 159, 128), (31, 7, 13.74, 251, 126, 94),
    (32, 6, 12.78, 251, 121, 89), (32, 7, 11.78, 251, 111, 78),
    (33, 7, 11.55, 251, 126, 94), (33, 8, 10.57, 251, 114, 82),
    (34, 7, 11.20, 251, 130, 99), (34, 8, 9.90, 251, 134, 101),
    (35, 7, 13.80, 243, 77, 55), (35, 8, 13.73, 247, 92, 64),
    (36, 7, 15.00, 229, 48, 39), (36, 8, 13.83, 248, 90, 65),
    (37, 7, 13.68, 251, 121, 89),
    (38, 6, 13.12, 251, 156, 126),
    (39, 6, 11.52, 253, 154, 123), (39, 11, 11.91, 252, 125, 93),
    (40, 11, 12.60, 251, 164, 136),
    (41, 8, 8.50, 251, 166, 137), (41, 11, 10.52, 251, 122, 90),
    (41, 15, 10.69, 251, 136, 105),
    (42, 8, 8.99, 252, 149, 118), (42, 11, 11.62, 226, 45, 38),
    (42, 12, 8.61, 252, 171, 142), (42, 15, 10.82, 251, 141, 108),
    (43, 6, 9.72, 253, 170, 140), (43, 11, 10.81, 243, 74, 53),
    (43, 15, 10.98, 251, 116, 84),
    (44, 11, 9.42, 251, 116, 84), (44, 12, 10.69, 247, 92, 64),
    (44, 15, 10.75, 251, 103, 73),
    (45, 11, 8.88, 253, 154, 123), (45, 12, 12.84, 229, 51, 39),
    (45, 14, 7.09, 252, 165, 137), (45, 15, 10.90, 246, 88, 61),
    (46, 11, 10.48, 251, 144, 112), (46, 12, 13.30, 240, 63, 47),
    (46, 15, 9.67, 253, 150, 119),
    (47, 12, 12.10, 217, 38, 34), (47, 15, 11.26, 245, 83, 58),
    (47, 16, 8.08, 250, 138, 105),
    (48, 12, 12.02, 252, 145, 113), (48, 13, 14.60, 247, 92, 64),
    (49, 12, 14.00, 249, 100, 70), (49, 13, 14.00, 251, 122, 90),
    (49, 15, 10.87, 253, 169, 141),
    (50, 12, 9.20, 251, 141, 108), (50, 15, 11.18, 221, 42, 37),
]


def _rgb_to_z(rgb: np.ndarray, lut: np.ndarray, z_vals: np.ndarray) -> float:
    """将采样 RGB 映射到色带对应的连续 z 值 (0..6.5)。"""
    dists = np.sum((lut - rgb[None, :]) ** 2, axis=1)
    return float(z_vals[int(np.argmin(dists))])


def _build_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "natgen_reds", _COLORBAR_STOPS_RGB, N=512
        )

    if recolor:
        pal = get_palette("auto")
        box_colors = (pal[0], pal[1], pal[2])
        legend_dot_color = pal[3] if len(pal) > 3 else "#222222"
    else:
        box_colors = ("#7494DE", "#F44E19", "#6F1D78")
        legend_dot_color = "#000000"

    return cmap, box_colors, legend_dot_color, bool(env_cmap or recolor)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, box_colors, legend_dot_color, _ = _build_theme()

    # 构建高密度 LUT 反查 z 值
    t_stops = np.linspace(0.0, 1.0, len(_COLORBAR_STOPS_RGB))
    t_lut = np.linspace(0.0, 1.0, 1024)
    lut_rgb = np.column_stack([
        np.interp(t_lut, t_stops, _COLORBAR_STOPS_RGB[:, k]) for k in range(3)
    ])
    z_lut = t_lut * 6.5

    rows = np.array([b[0] for b in _RAW_BUBBLES], dtype=float)
    cols = np.array([b[1] for b in _RAW_BUBBLES], dtype=float)
    rads = np.array([b[2] for b in _RAW_BUBBLES], dtype=float)
    z_vals = np.array([
        _rgb_to_z(np.array(b[3:6], dtype=float) / 255.0, lut_rgb, z_lut)
        for b in _RAW_BUBBLES
    ], dtype=float)

    norm = Normalize(vmin=0.0, vmax=6.5)

    # 匹配原图 1825 x 2119 (AR = 0.8613)
    fig_w, fig_h = 9.125, 10.595
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 主矩阵区域（严格对照原图网格比例）
    ax = fig.add_axes([0.278, 0.190, 0.598, 0.788], facecolor="#FFFFFF")
    n_rows = len(ROW_LABELS)
    n_cols = len(COL_LABELS)

    # 细灰网格线（精确对齐每个行列中心）
    for c in range(n_cols):
        ax.axvline(c, color="#DFDFE0", linewidth=0.75, zorder=1)
    for r in range(n_rows):
        ax.axhline(r, color="#DFDFE0", linewidth=0.75, zorder=1)

    # 气泡大小转换（参考图: 1825px 宽对应 9.125in => 1in=200px => 1px=0.36pt）
    px_to_pt = 72.0 / 200.0
    r_pts = rads * px_to_pt * 1.09
    sizes = np.pi * (r_pts ** 2)

    bubble_colors = cmap(norm(z_vals))
    ax.scatter(
        cols,
        rows,
        s=sizes,
        c=bubble_colors,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
    )

    # 三组功能区块高亮框（蓝/橙红/紫）
    boxes = [
        # (col_start, row_start, width, height, color)
        (-0.52, -0.58, 4.04, 14.12, box_colors[0]),   # 蓝色框: rows 0..13, cols 0..3
        (4.48, 15.42, 4.04, 28.18, box_colors[1]),    # 橙红框: rows 16..43, cols 5..8
        (10.48, 38.45, 1.04, 8.10, box_colors[2]),    # 紫色框: rows 39..46, col 11
    ]
    for x0, y0, w, h, col in boxes:
        rect = mpatches.Rectangle(
            (x0, y0), w, h,
            fill=False,
            edgecolor=col,
            linewidth=2.1,
            joinstyle="miter",
            zorder=4,
            clip_on=False,
        )
        ax.add_patch(rect)

    # 坐标范围与方向（行 0 在顶部）
    ax.set_xlim(-0.55, n_cols - 0.45)
    ax.set_ylim(n_rows - 0.45, -0.55)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(
        COL_LABELS,
        rotation=90,
        ha="center",
        va="top",
        fontsize=7.8,
        color="#111111",
    )
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(ROW_LABELS, fontsize=8.0, color="#111111")

    ax.tick_params(axis="x", which="both", length=0, pad=5)
    ax.tick_params(axis="y", which="both", length=0, pad=5)

    for spine in ax.spines.values():
        spine.set_visible(False)

    # Y 轴总标题（竖排居中置于最左侧）
    fig.text(
        0.026,
        0.584,
        "多维度观测指标",
        rotation=90,
        ha="center",
        va="center",
        fontsize=10.5,
        color="#111111",
    )

    # 右侧图例 1：贡献度占比（气泡大小图例）
    ax_leg_size = fig.add_axes([0.888, 0.592, 0.105, 0.130], facecolor="none")
    ax_leg_size.set_xlim(0, 1)
    ax_leg_size.set_ylim(0, 1)
    ax_leg_size.axis("off")

    ax_leg_size.text(
        0.02, 0.96, "贡献度占比",
        ha="left", va="top",
        fontsize=9.8, color="#111111", linespacing=1.2,
    )

    leg_vals = [0.1, 0.2, 0.3]
    leg_rads_px = [9.2, 13.0, 15.9]
    leg_ys = [0.64, 0.44, 0.19]
    for val, r_px, yy in zip(leg_vals, leg_rads_px, leg_ys):
        s_leg = np.pi * ((r_px * px_to_pt * 1.09) ** 2)
        ax_leg_size.scatter(
            [0.24], [yy],
            s=s_leg,
            c=legend_dot_color,
            edgecolors="none",
            zorder=3,
            clip_on=False,
        )
        ax_leg_size.text(
            0.52, yy, f"{val:.1f}",
            ha="left", va="center",
            fontsize=8.6, color="#111111",
        )

    # 右侧图例 2：富集评分 z 值（连续色条）
    fig.text(
        0.891, 0.546,
        "富集评分\nz 值",
        ha="left", va="bottom",
        fontsize=9.8, color="#111111", linespacing=1.18,
    )
    cax = fig.add_axes([0.896, 0.440, 0.022, 0.096])
    sm = ScalarMappable(norm=Normalize(vmin=0.0, vmax=6.0), cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0, 2, 4, 6])
    cb.ax.set_yticklabels(["0", "2", "4", "6"], fontsize=8.4, color="#111111")
    cb.ax.tick_params(length=2.8, width=0.6, color="#333333", pad=3)
    cb.outline.set_visible(False)

    # 精确固定画布留白，保持 1:1 纵横比（AR=0.8613）与边缘呼吸感
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
