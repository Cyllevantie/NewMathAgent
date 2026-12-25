# -*- coding: utf-8 -*-
"""
d00210 | One Earth Fig. 2 1:1 复刻
双面板美国大陆六边形热力分布图（48州 + DC，双边框六边形徽章样式）
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import RegularPolygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 49 个单元（美国大陆 48 州 + DC）的尖顶六边形网格坐标: (简称, 行号, 倍列号)
HEX_GRID = [
    ("ME", 0, 20),
    ("VT", 1, 19), ("NH", 1, 21),
    ("WA", 2, 2), ("MT", 2, 4), ("ND", 2, 6), ("MN", 2, 8), ("WI", 2, 10),
    ("MI", 2, 14), ("NY", 2, 18), ("MA", 2, 20), ("RI", 2, 22),
    ("ID", 3, 3), ("WY", 3, 5), ("SD", 3, 7), ("IA", 3, 9), ("IL", 3, 11),
    ("IN", 3, 13), ("OH", 3, 15), ("PA", 3, 17), ("NJ", 3, 19), ("CT", 3, 21),
    ("OR", 4, 2), ("NV", 4, 4), ("CO", 4, 6), ("NE", 4, 8), ("MO", 4, 10),
    ("KY", 4, 12), ("WV", 4, 14), ("VA", 4, 16), ("MD", 4, 18), ("DE", 4, 20),
    ("CA", 5, 3), ("UT", 5, 5), ("NM", 5, 7), ("KS", 5, 9), ("AR", 5, 11),
    ("TN", 5, 13), ("NC", 5, 15), ("SC", 5, 17), ("DC", 5, 19),
    ("AZ", 6, 6), ("OK", 6, 8), ("LA", 6, 10), ("MS", 6, 12), ("AL", 6, 14),
    ("GA", 6, 16),
    ("TX", 7, 9), ("FL", 7, 15),
]

# 面板 A: CO2 排放量绝对变化 (MtCO2/年, 取值 0 到 -150)
DATA_A = {
    "ME": -1.5, "VT": -7.8, "NH": -7.2,
    "WA": -30.6, "MT": -16.2, "ND": -36.6, "MN": -36.6, "WI": -43.8,
    "MI": -39.0, "NY": -46.2, "MA": -16.2, "RI": -5.4,
    "ID": -5.4, "WY": -49.2, "SD": -13.2, "IA": -46.8, "IL": -72.6,
    "IN": -69.6, "OH": -71.4, "PA": -82.2, "NJ": -30.0, "CT": -10.8,
    "OR": -10.2, "NV": -10.8, "CO": -34.8, "NE": -38.4, "MO": -74.4,
    "KY": -61.2, "WV": -65.4, "VA": -22.8, "MD": -20.4, "DE": -7.2,
    "CA": -121.8, "UT": -36.6, "NM": -25.2, "KS": -30.0, "AR": -30.0,
    "TN": -27.6, "NC": -40.8, "SC": -25.8, "DC": -1.0,
    "AZ": -26.4, "OK": -25.8, "LA": -24.6, "MS": -16.8, "AL": -46.8,
    "GA": -33.0,
    "TX": -148.8, "FL": -52.8,
}

# 面板 B: 2030 年 PM2.5 负荷指标绝对变化 (当量/年, 取值 0 到 -800)
DATA_B = {
    "ME": -12, "VT": -18, "NH": -22,
    "WA": -155, "MT": -24, "ND": -34, "MN": -115, "WI": -145,
    "MI": -245, "NY": -650, "MA": -140, "RI": -28,
    "ID": -25, "WY": -26, "SD": -26, "IA": -102, "IL": -375,
    "IN": -275, "OH": -445, "PA": -605, "NJ": -345, "CT": -68,
    "OR": -52, "NV": -32, "CO": -88, "NE": -62, "MO": -215,
    "KY": -182, "WV": -140, "VA": -285, "MD": -242, "DE": -36,
    "CA": -782, "UT": -42, "NM": -32, "KS": -82, "AR": -80,
    "TN": -132, "NC": -312, "SC": -86, "DC": -26,
    "AZ": -72, "OK": -96, "LA": -88, "MS": -64, "AL": -122,
    "GA": -152,
    "TX": -505, "FL": -142,
}


def build_colormaps():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not env_pal and not env_custom and not env_cmap:
        # 严格还原原图采样色阶
        cmap_a = LinearSegmentedColormap.from_list(
            "oe_green",
            [
                (0.00, "#FFFFFF"),
                (0.10, "#E8F3E5"),
                (0.20, "#D4E8CD"),
                (0.30, "#BFDBB5"),
                (0.40, "#AAD09D"),
                (0.50, "#94C584"),
                (0.60, "#80BA6E"),
                (0.70, "#68AE58"),
                (0.80, "#50A240"),
                (0.90, "#359728"),
                (1.00, "#1E8C14"),
            ],
        )
        cmap_b = LinearSegmentedColormap.from_list(
            "oe_blue",
            [
                (0.00, "#FFFFFF"),
                (0.10, "#E1E5F0"),
                (0.20, "#CCD1E4"),
                (0.30, "#B7C1DA"),
                (0.40, "#A3AECC"),
                (0.50, "#8E9CC1"),
                (0.60, "#798CB7"),
                (0.70, "#637BAB"),
                (0.80, "#4B6B9E"),
                (0.90, "#315B95"),
                (1.00, "#1A4B8A"),
            ],
        )
        return cmap_a, cmap_b, False

    pal = get_palette("auto")
    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        cmap_a = base_cmap.reversed() if env_cmap.lower() in {"viridis", "plasma", "magma", "inferno", "cividis"} else base_cmap
    else:
        cmap_a = LinearSegmentedColormap.from_list("pal_a", ["#FFF7F3", pal[0]])

    c_low = pal[2] if len(pal) > 2 else pal[0]
    c_mid = pal[1] if len(pal) > 1 else "#8E9CC1"
    c_hi = pal[0] if len(pal) > 0 else "#315B95"
    cmap_b = LinearSegmentedColormap.from_list("pal_b", [c_low, c_mid, c_hi])
    return cmap_a, cmap_b, True


def draw_hex_map(ax, data, cmap, vmin, vmax, recolor=False):
    """绘制双边框尖顶六边形网格地图（vmin=0 为浅端，vmax 为负值深端）。"""
    R_step = 1.0
    dx = np.sqrt(3.0) * R_step
    r_out = 0.968
    r_band = 0.922
    r_in = 0.595
    edge_col = "#363636"

    # 先确定 y 轴翻转方向（row 0 在最顶）
    xs, ys = [], []
    for code, row, col in HEX_GRID:
        cx = (col - 1) * (dx / 2.0)
        cy = (7 - row) * 1.5 * R_step
        xs.append(cx)
        ys.append(cy)

        val = float(data[code])
        t = float(np.clip((vmin - val) / (vmin - vmax), 0.0, 1.0))
        color = cmap(t)

        # 1. 最外层细边框六边形（白底，形成极细双线外框）
        hex_outer = RegularPolygon(
            (cx, cy),
            numVertices=6,
            radius=r_out,
            orientation=0.0,
            facecolor="#FFFFFF",
            edgecolor=edge_col,
            linewidth=0.58,
            zorder=1,
        )
        ax.add_patch(hex_outer)

        # 2. 中间彩色填充六边形（形成饱满宽色环）
        hex_band = RegularPolygon(
            (cx, cy),
            numVertices=6,
            radius=r_band,
            orientation=0.0,
            facecolor=color,
            edgecolor="none",
            linewidth=0.0,
            zorder=2,
        )
        ax.add_patch(hex_band)

        # 3. 内层白底六边形（细边框保证可读性）
        hex_inner = RegularPolygon(
            (cx, cy),
            numVertices=6,
            radius=r_in,
            orientation=0.0,
            facecolor="#FFFFFF",
            edgecolor=edge_col,
            linewidth=0.55,
            zorder=3,
        )
        ax.add_patch(hex_inner)

        # 4. 州/区域双字母简称
        ax.text(
            cx,
            cy,
            code,
            ha="center",
            va="center",
            fontsize=8.3,
            fontweight="normal",
            color="#111111",
            zorder=4,
        )

    pad_x = dx * 0.56
    pad_y = R_step * 1.06
    ax.set_xlim(min(xs) - pad_x, max(xs) + pad_x)
    ax.set_ylim(min(ys) - pad_y, max(ys) + pad_y)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_colorbar(cax, cmap, vmin, vmax, ticks, title):
    """无边框极简竖直色条，顶部为 0，底部为最深负值。"""
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    cax.imshow(grad, aspect="auto", cmap=cmap, origin="upper", extent=[0, 1, vmax, vmin])
    cax.set_xticks([])
    cax.set_yticks(ticks)
    cax.set_yticklabels([f"{t:d}" for t in ticks], fontsize=10.2, color="#111111")
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=0, pad=5)
    for spine in cax.spines.values():
        spine.set_visible(False)
    cax.set_title(title, fontsize=11.6, color="#111111", pad=10, loc="center")


def main():
    cmap_a, cmap_b, recolor = build_colormaps()

    # 目标纵横比 3371 / 1015 = 3.321
    fig = plt.figure(figsize=(13.28, 4.00), facecolor="#FFFFFF")

    # 左侧面板 A: 地图 + 色条
    ax_a = fig.add_axes([0.004, 0.008, 0.392, 0.835])
    draw_hex_map(ax_a, DATA_A, cmap_a, vmin=0.0, vmax=-150.0, recolor=recolor)

    cax_a = fig.add_axes([0.412, 0.282, 0.016, 0.268])
    draw_colorbar(cax_a, cmap_a, vmin=0.0, vmax=-150.0, ticks=[0, -50, -100, -150], title=r"MtCO$_2$/年")

    # 右侧面板 B: 地图 + 色条
    ax_b = fig.add_axes([0.512, 0.008, 0.392, 0.835])
    draw_hex_map(ax_b, DATA_B, cmap_b, vmin=0.0, vmax=-800.0, recolor=recolor)

    cax_b = fig.add_axes([0.922, 0.282, 0.016, 0.268])
    draw_colorbar(cax_b, cmap_b, vmin=0.0, vmax=-800.0, ticks=[0, -200, -400, -600, -800], title="负荷当量/年")

    # 面板 A 标题与副标题（置于左上方大片留白区）
    fig.text(0.008, 0.960, "A", fontsize=16.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.031, 0.960, "清洁能源政策的气候效益", fontsize=15.5, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(
        0.008,
        0.858,
        "CO$_2$ 排放量绝对变化：\n“全面推进”情景相较于基准情景",
        fontsize=11.1,
        color="#1A1A1A",
        va="top",
        ha="left",
        linespacing=1.42,
    )

    # 面板 B 标题与副标题（去生物医学/临床词，转为通用环境负荷术语）
    fig.text(0.516, 0.960, "B", fontsize=16.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.539, 0.960, "清洁能源政策的环境效益", fontsize=15.5, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(
        0.516,
        0.858,
        "2030 年 PM$_{2.5}$ 负荷指标绝对变化：\n“全面推进”情景相较于基准情景",
        fontsize=11.1,
        color="#1A1A1A",
        va="top",
        ha="left",
        linespacing=1.42,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
