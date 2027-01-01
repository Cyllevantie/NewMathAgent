import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D
from matplotlib.ticker import LogLocator, LogFormatterMathtext

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_custom:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "cobalt": pal[1],
            "purple": pal[0],
            "idr_ink": "#181818",
            "box_face": pal[3],
            "box_edge": "#333333",
            "median": "#1F1F1F",
            "dot_face": pal[4],
            "dot_edge": "none",
            "ref_line": "#141414",
            "bg": "#FFFFFF",
            "ink": "#111111",
        }
    return {
        "cobalt": "#2D67B1",
        "purple": "#78287B",
        "idr_ink": "#111111",
        "box_face": "#818081",
        "box_edge": "#4E4E4E",
        "median": "#444444",
        "dot_face": "#F5BCC9",
        "dot_edge": "none",
        "ref_line": "#111111",
        "bg": "#FFFFFF",
        "ink": "#111111",
    }


def _draw_helical_waveguide(fig_ax, cx, cy, scale_x=1.0, scale_y=1.0,
                            col_core="#2D67B1", col_coil="#78287B",
                            col_tail="#111111", arrows=None):
    """
    在给定 figure-fraction 坐标系 (fig_ax) 内绘制精巧的 3D 螺旋波导/耦合链路示意图：
    左右黑色引出线 + 中间 4 段交错螺旋丝带（紫-蓝-紫-紫），带深黑描边与层次遮挡。
    arrows: list of (target_type, color), target_type in {'core', 'coil_left', 'coil_right', 'tail_left', 'tail_right'}
    """
    # 局部坐标：x in [-1.06, 1.06], y in [-0.24, 0.25]
    def tx(x, y):
        return cx + x * scale_x, cy + y * scale_y

    lw_outline = 1.45

    # 左右引出尾端线（模拟自由边界输入/输出端）
    x_lt, y_lt = zip(*[tx(-1.05, -0.24), tx(-0.80, 0.03), tx(-0.68, 0.14)])
    fig_ax.add_line(Line2D(x_lt, y_lt, color=col_tail, lw=1.65, solid_capstyle="round", zorder=3))

    x_rt, y_rt = zip(*[tx(0.68, 0.08), tx(0.84, 0.17), tx(1.04, 0.26)])
    fig_ax.add_line(Line2D(x_rt, y_rt, color=col_tail, lw=1.65, solid_capstyle="round", zorder=3))

    # 4 个螺环中心 x 位置与颜色（更饱满、略扁圆润）
    rings = [
        (-0.56, col_coil),  # 第1环：左侧耦合段
        (-0.20, col_core),  # 第2环：核心段（钴蓝）
        (0.16, col_coil),   # 第3环：耦合段
        (0.52, col_coil),   # 第4环：右侧耦合段
    ]

    def darken(hex_color, factor=0.58):
        r, g, b = mpl.colors.to_rgb(hex_color)
        return (r * factor, g * factor, b * factor)

    # 先绘背景暗面连接段（压低亮度体现纵深缠绕）
    for idx, (rx, color) in enumerate(rings):
        bg_col = darken(color, 0.54)
        if idx < 3:
            pts_back = [
                tx(rx + 0.01, 0.17),
                tx(rx + 0.20, 0.17),
                tx(rx + 0.30, -0.16),
                tx(rx + 0.11, -0.16),
            ]
            fig_ax.add_patch(Polygon(pts_back, closed=True, facecolor=bg_col,
                                     edgecolor="#0D0D0D", lw=lw_outline * 0.85,
                                     joinstyle="round", zorder=4))
        else:
            pts_end = [
                tx(rx + 0.00, 0.16),
                tx(rx + 0.17, 0.14),
                tx(rx + 0.22, -0.07),
                tx(rx + 0.06, -0.10),
            ]
            fig_ax.add_patch(Polygon(pts_end, closed=True, facecolor=bg_col,
                                     edgecolor="#0D0D0D", lw=lw_outline * 0.85,
                                     joinstyle="round", zorder=4))

    # 第一环左侧起头小弯钩
    rx0, c0 = rings[0]
    pts_start = [
        tx(rx0 - 0.18, -0.11),
        tx(rx0 - 0.05, 0.17),
        tx(rx0 + 0.09, 0.17),
        tx(rx0 - 0.03, -0.12),
    ]
    fig_ax.add_patch(Polygon(pts_start, closed=True, facecolor=darken(c0, 0.78),
                             edgecolor="#0D0D0D", lw=lw_outline * 0.85,
                             joinstyle="round", zorder=5))

    # 再绘前景主亮面宽丝带（饱满圆角，露出鲜明钴蓝与深紫色面）
    for idx, (rx, color) in enumerate(rings):
        if idx == 0:
            poly_pts = [
                tx(rx - 0.19, -0.11),
                tx(rx - 0.14, 0.13),
                tx(rx - 0.01, 0.18),
                tx(rx + 0.09, 0.14),
                tx(rx + 0.01, -0.15),
                tx(rx - 0.13, -0.16),
            ]
        else:
            poly_pts = [
                tx(rx - 0.16, -0.13),
                tx(rx - 0.03, 0.17),
                tx(rx + 0.10, 0.18),
                tx(rx + 0.18, 0.13),
                tx(rx + 0.07, -0.15),
                tx(rx - 0.07, -0.17),
            ]
        fig_ax.add_patch(Polygon(poly_pts, closed=True, facecolor=color,
                                 edgecolor="#0D0D0D", lw=lw_outline * 0.9,
                                 joinstyle="round", zorder=6 + idx))

    # 高光微带增强立体圆柱感
    for idx, (rx, color) in enumerate(rings):
        r, g, b = mpl.colors.to_rgb(color)
        hi = (min(1.0, r * 1.22 + 0.06), min(1.0, g * 1.22 + 0.06), min(1.0, b * 1.22 + 0.06))
        if idx > 0:
            pts_hi = [
                tx(rx - 0.08, -0.02),
                tx(rx + 0.01, 0.13),
                tx(rx + 0.08, 0.13),
                tx(rx - 0.01, -0.02),
            ]
            fig_ax.add_patch(Polygon(pts_hi, closed=True, facecolor=hi, edgecolor="none",
                                     alpha=0.28, zorder=10))

    # 向上标注指示箭头（间距紧致贴合原图）
    target_map = {
        "core": (-0.17, -0.22),
        "coil_left": (-0.54, -0.22),
        "coil_right": (0.49, -0.22),
        "tail_left": (-0.86, -0.28),
        "tail_right": (0.93, 0.04),
    }
    if arrows:
        for tkey, acol in arrows:
            ax_x, ax_y = target_map[tkey]
            y_start = ax_y - 0.32
            x0, y0 = tx(ax_x, y_start)
            x1, y1 = tx(ax_x, ax_y)
            fig_ax.annotate(
                "",
                xy=(x1, y1),
                xytext=(x0, y0),
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.42,head_width=0.25",
                    color=acol,
                    lw=1.65,
                    shrinkA=0,
                    shrinkB=0,
                ),
                zorder=15,
            )


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    c = resolve_colors()

    fig = plt.figure(figsize=(4.73, 4.95), facecolor=c["bg"])

    # 精确匹配原图留白比例：左侧较宽放 Y 轴标签与 10^4，上方留白放面板标签 d，下方留白放结构示意图与总标题
    ax = fig.add_axes([0.32, 0.335, 0.565, 0.485], facecolor=c["bg"])

    # 合成多工况异常节点偏差数据（1:1 复刻原图 3 组对数分布形态、箱体位置与散点簇密度）
    rng = np.random.default_rng(42)

    # 核心段 (Motif): 3 个点，箱体很宽，Q1~3450, Med~4300, Q3~20000, range [2650, 35500]
    data_core = np.array([2650.0, 4280.0, 35200.0])

    # 耦合段 (Helix): 6 个点，Q1~1250, Med~2500, Q3~5400, range [1120, 21000]
    data_coil = np.array([1120.0, 1185.0, 1460.0, 3420.0, 5950.0, 20800.0])

    # 边界端 (IDR): 13 个点紧密聚集在 980~1420，外加 1 个离散高点 3020
    data_edge = np.array([
        980.0, 1060.0, 1095.0, 1130.0, 1155.0, 1190.0,
        1225.0, 1255.0, 1280.0, 1320.0, 1355.0, 1390.0,
        1420.0, 3020.0
    ])

    all_data = [data_core, data_coil, data_edge]
    positions = [0, 1, 2]

    # 先画水平虚线参考基线（与原图一样略微高于 10^3，贯穿全宽）
    ref_y = 1160.0
    ax.plot([-0.46, 2.52], [ref_y, ref_y], linestyle=(0, (3.2, 3.0)),
            color=c["ref_line"], lw=1.45, zorder=2, clip_on=False)

    # 绘制箱线图（whis=(0,100) 让须端精确对齐最小/最大观测值，匹配原图风格）
    bp = ax.boxplot(
        all_data,
        positions=positions,
        widths=0.60,
        patch_artist=True,
        whis=(0, 100),
        showfliers=False,
        zorder=3,
        boxprops=dict(facecolor=c["box_face"], edgecolor=c["box_edge"], linewidth=1.15),
        medianprops=dict(color=c["median"], linewidth=1.25),
        whiskerprops=dict(color=c["box_edge"], linewidth=1.05),
        capprops=dict(color=c["box_edge"], linewidth=1.05),
    )

    # 叠加柔和浅粉实心散点（略带受控水平抖动，精准复刻原图点位与层次）
    jitters = [
        np.array([-0.04, 0.04, 0.00]),
        np.array([-0.06, -0.02, 0.02, 0.03, -0.03, 0.10]),
        np.array([0.00, -0.03, -0.08, 0.06, 0.04, -0.07, 0.08,
                  -0.01, -0.05, 0.07, -0.06, 0.05, -0.02, 0.01]),
    ]
    for pos, vals, jit in zip(positions, all_data, jitters):
        ax.scatter(
            pos + jit, vals,
            s=52,
            color=c["dot_face"],
            edgecolors=c["dot_edge"],
            linewidths=0.0,
            zorder=5,
            clip_on=False,
        )

    # 坐标轴与刻度设置
    ax.set_yscale("log")
    ax.set_xlim(-0.48, 2.38)
    ax.set_ylim(820, 54000)

    ax.yaxis.set_major_locator(LogLocator(base=10.0, numticks=4))
    ax.yaxis.set_major_formatter(LogFormatterMathtext(base=10.0))
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax.set_yticks([1e3, 1e4])
    ax.set_yticklabels([r"$10^3$", r"$10^4$"], fontsize=13.5, color=c["ink"])

    ax.set_xticks(positions)
    ax.set_xticklabels(["核心段", "耦合段", "边界端"], fontsize=12.6, fontweight="normal")
    tick_colors = [c["cobalt"], c["purple"], c["idr_ink"]]
    for lbl, col in zip(ax.get_xticklabels(), tick_colors):
        lbl.set_color(col)

    ax.tick_params(axis="y", which="major", direction="out", length=7.5, width=1.1, pad=5, color=c["ink"])
    ax.tick_params(axis="y", which="minor", direction="out", length=4.0, width=0.9, color=c["ink"])
    ax.tick_params(axis="x", which="major", direction="out", length=7.0, width=1.05, pad=9, color=c["ink"])
    ax.tick_params(axis="x", which="minor", bottom=False)

    # 仅保留左下边框，精确复刻 Nature 极简风
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.spines["left"].set_color(c["ink"])
    ax.spines["bottom"].set_color(c["ink"])
    # 底边框只画到最后一个箱体略右，右侧留给基线箭头区域
    ax.spines["bottom"].set_bounds(-0.48, 2.33)

    # Y 轴标题（脱敏为通用数理建模术语，字长紧凑匹配原图 "KIX K_d (nM)"）
    ax.set_ylabel(r"响应偏差 $E_d$ (a.u.)", fontsize=14.0, color=c["ink"], labelpad=10)

    # 右侧竖向箭头与直立竖排中文标注 "更\n强"
    ax.annotate(
        "",
        xy=(2.32, 3250),
        xytext=(2.32, 6000),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.25",
            color=c["ink"],
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        zorder=6,
    )
    ax.text(
        2.32, 7100, "更\n强",
        rotation=0,
        ha="center", va="bottom",
        fontsize=12.4,
        linespacing=1.18,
        color=c["ink"],
        clip_on=False,
    )

    # 左上角超粗面板编号 d
    fig.text(0.09, 0.878, "d", fontsize=25, fontweight="bold",
             color="#000000", ha="left", va="center",
             fontfamily="DejaVu Sans")

    # 在整个 figure 之上铺一层透明坐标轴，精准放置 3 个螺旋波导结构示意图标与总标题
    overlay = fig.add_axes([0, 0, 1, 1], frameon=False, zorder=10)
    overlay.set_xlim(0, 1)
    overlay.set_ylim(0, 1)
    overlay.axis("off")

    # 计算 3 个 x 刻度对应的 figure-fraction x 坐标
    fig.canvas.draw()
    x_fig_coords = []
    for p in positions:
        disp_pt = ax.transData.transform((p, 1000.0))
        fig_pt = fig.transFigure.inverted().transform(disp_pt)
        x_fig_coords.append(fig_pt[0])

    icon_y = 0.212
    sx, sy = 0.088, 0.094

    # 第 1 个图标：核心段 -> 蓝色箭头指中间钴蓝段
    _draw_helical_waveguide(
        overlay, x_fig_coords[0], icon_y, scale_x=sx, scale_y=sy,
        col_core=c["cobalt"], col_coil=c["purple"], col_tail=c["idr_ink"],
        arrows=[("core", c["cobalt"])]
    )
    # 第 2 个图标：耦合段 -> 两个紫色箭头指左右紫段
    _draw_helical_waveguide(
        overlay, x_fig_coords[1], icon_y, scale_x=sx, scale_y=sy,
        col_core=c["cobalt"], col_coil=c["purple"], col_tail=c["idr_ink"],
        arrows=[("coil_left", c["purple"]), ("coil_right", c["purple"])]
    )
    # 第 3 个图标：边界端 -> 两个黑色箭头指左右尾端线
    _draw_helical_waveguide(
        overlay, x_fig_coords[2], icon_y, scale_x=sx, scale_y=sy,
        col_core=c["cobalt"], col_coil=c["purple"], col_tail=c["idr_ink"],
        arrows=[("tail_left", c["idr_ink"]), ("tail_right", c["idr_ink"])]
    )

    # X 轴底部总标题（居中对齐 3 个组）
    overlay.text(
        x_fig_coords[1], 0.092, "异常节点位置",
        ha="center", va="center",
        fontsize=14.6,
        color=c["ink"],
    )

    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor=c["bg"])
    plt.close(fig)


if __name__ == "__main__":
    main()
