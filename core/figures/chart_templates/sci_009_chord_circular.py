"""1:1 像素级复刻模板 d00009 —— 双环形和弦关联图与柱状统计面板 (Nat Cardiovasc Res Fig.3 同构).

依赖: numpy, scipy, matplotlib, PIL, core.figures.plot_utils
默认配色严格采样自原图（柔和薄荷绿/米金/淡粉/灰蓝 + 极简黑白柱状），
支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import PathPatch, Rectangle, Wedge
from matplotlib.path import Path as MplPath
import numpy as np

# ---------------------------------------------------------------------------
# NewMathAgent 实时换色兼容接入
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name: str = "auto", n: int | None = None):
        base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        return base[:n] if n else base

    def get_colormap(name: str = "viridis"):
        return plt.get_cmap(name)

# ---------------------------------------------------------------------------
# 字体与排版全局设置
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _tint_hex(hex_col: str, factor: float) -> str:
    rgb = np.array(mcolors.to_rgb(hex_col), dtype=float)
    if factor >= 0:
        rgb = rgb + (1.0 - rgb) * min(factor, 1.0)
    else:
        rgb = rgb * max(0.0, 1.0 + factor)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_theme():
    use_dynamic = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if not use_dynamic:
        # 严格采样自原图 11506_nature-cardiovascula_Fig3.png
        path_colors = [
            "#83CFC2",  # 1 薄荷青
            "#CEDE8A",  # 2 浅柠檬绿
            "#DCD8D0",  # 3 浅暖灰米
            "#C9A3B8",  # 4 藕粉灰紫
            "#DE827B",  # 5 浅珊瑚红
            "#8DA9C8",  # 6 雾钢蓝
            "#CBA46E",  # 7 暖沙驼金
            "#D8CD5E",  # 8 柔和芥黄
            "#B6D67B",  # 9 嫩苔绿
            "#F5C0D2",  # 10 柔樱粉
        ]
        mod_colors = [
            "#A8A6A7", "#B8B6B7", "#C8C6C6", "#D69E76", "#E0B680",
            "#E2CA98", "#EAC868", "#F0D24D", "#E6CA44", "#B6CF5E",
            "#97BE56", "#83C8BE", "#B6D8CE", "#D4B896", "#C898C6",
            "#A89AD2", "#9A84C4", "#8A7AB0", "#7E789E", "#6F7896",
            "#B08670", "#9E7866", "#8DA66C", "#78B27A",
        ]
        hub_color = "#98D7CC"
        hub_nodes = [
            "#A5A4A5", "#DFC6A2", "#E8CB78", "#ECCE4F", "#B6CD50",
            "#C4AC8E", "#CC8EC0", "#9BA0D2", "#D29B84", "#C88E72",
            "#90D3C6",
        ]
        bar_solid = "#0B0B0B"
        bar_edge = "#111111"
        bar_white = "#FFFFFF"
    else:
        pal = list(get_palette("auto") or [])
        if len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        path_colors = [
            _tint_hex(pal[i % len(pal)], 0.16 if i % 2 == 0 else -0.04)
            for i in range(10)
        ]
        mod_colors = [
            _tint_hex(pal[i % len(pal)], 0.12 if (i // len(pal)) % 2 == 0 else -0.10)
            for i in range(24)
        ]
        hub_color = _tint_hex(pal[0], 0.18)
        hub_nodes = [
            _tint_hex(pal[i % len(pal)], 0.10 if i % 2 == 0 else -0.06)
            for i in range(11)
        ]
        bar_solid = pal[3 % len(pal)]
        bar_edge = "#1E293B"
        bar_white = "#FFFFFF"
    return path_colors, mod_colors, hub_color, hub_nodes, bar_solid, bar_edge, bar_white


# ---------------------------------------------------------------------------
# 贝塞尔和弦弧带几何绘制函数
# ---------------------------------------------------------------------------
def _polar(r: float, deg: float) -> tuple[float, float]:
    rad = np.deg2rad(deg)
    return float(r * np.cos(rad)), float(r * np.sin(rad))


def _arc_points(r: float, a0: float, a1: float, n: int = 18) -> list[tuple[float, float]]:
    angs = np.linspace(a0, a1, n)
    return [_polar(r, float(a)) for a in angs]


def _draw_ribbon(
    ax,
    r: float,
    a0: float, a1: float,
    b0: float, b1: float,
    color: str,
    alpha: float = 0.56,
    edgecolor: str = "none",
    lw: float = 0.0,
    pull: float = 0.12,
):
    """在圆周 [a0, a1] 与 [b0, b1] 之间绘制顺滑二次贝塞尔弧带。"""
    arc_a = _arc_points(r, a0, a1, n=12)
    arc_b = _arc_points(r, b0, b1, n=12)
    p_a0, p_a1 = arc_a[0], arc_a[-1]
    p_b0, p_b1 = arc_b[0], arc_b[-1]

    # 控制点略微靠近圆心形成柔和收腰
    c1 = (pull * (p_a1[0] + p_b0[0]) * 0.5, pull * (p_a1[1] + p_b0[1]) * 0.5)
    c2 = (pull * (p_b1[0] + p_a0[0]) * 0.5, pull * (p_b1[1] + p_a0[1]) * 0.5)

    verts = [arc_a[0]]
    codes = [MplPath.MOVETO]
    for pt in arc_a[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)
    verts.extend([c1, p_b0])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
    for pt in arc_b[1:]:
        verts.append(pt)
        codes.append(MplPath.LINETO)
    verts.extend([c2, p_a0])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
    verts.append(p_a0)
    codes.append(MplPath.CLOSEPOLY)

    patch = PathPatch(
        MplPath(verts, codes),
        facecolor=color,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=2,
    )
    ax.add_patch(patch)


def _place_radial_label(ax, r: float, deg: float, text: str, fontsize: float = 8.0, color: str = "#111111"):
    """按圆周角度优雅放置放射状标签，左半圆自动翻转 180° 避免倒立。"""
    ang_norm = deg % 360.0
    x, y = _polar(r, deg)
    if 90.0 < ang_norm < 270.0:
        rot = deg - 180.0
        ha = "right"
    else:
        rot = deg
        ha = "left"
    ax.text(
        x, y, text,
        rotation=rot,
        rotation_mode="anchor",
        ha=ha,
        va="center",
        fontsize=fontsize,
        color=color,
        linespacing=1.08,
    )


# ---------------------------------------------------------------------------
# 主绘图函数
# ---------------------------------------------------------------------------
def build_figure() -> plt.Figure:
    path_colors, mod_colors, hub_color, hub_nodes, bar_solid, bar_edge, bar_white = _resolve_theme()

    # 精确匹配原图 2163 × 2079 纵横比 (1.0404)
    fig = plt.figure(figsize=(10.40, 10.00), facecolor="#FFFFFF")

    # =======================================================================
    # PANEL a —— 左上双侧多子系统交互和弦图
    # =======================================================================
    axA = fig.add_axes([0.005, 0.468, 0.494, 0.525])
    axA.set_aspect("equal")
    axA.set_xlim(-1.50, 1.54)
    axA.set_ylim(-1.48, 1.48)
    axA.axis("off")
    axA.text(-1.46, 1.42, "a", fontsize=17.5, fontweight="bold", color="#111111", va="top")

    r_out = 1.035
    r_in = 0.965
    r_rib = 0.945

    # 右半圈：10 个功能子系统（按原图顺时针从 82° 到 -88°）
    pathways = [
        ("单元激活\n调控",   4.0, path_colors[0]),
        ("外部扰动\n防御",   4.0, path_colors[1]),
        ("能量输运\n调节",   2.2, path_colors[2]),
        ("动态迁移\n调控",   3.2, path_colors[3]),
        ("同步耦合\n机制",   2.8, path_colors[4]),
        ("局部稳态\n定位",   2.3, path_colors[5]),
        ("核心节点\n激活",   1.8, path_colors[6]),
        ("集群扩展\n演进",   2.5, path_colors[7]),
        ("边界响应\n调节",   2.8, path_colors[8]),
        ("拓扑代谢\n调控",   4.2, path_colors[9]),
    ]
    # 左半圈：20 个精炼模块（90° 逆时针到 -90°，避开拥挤保证零文字重叠）
    modules = [
        ("M01", 1.2, mod_colors[0]),
        ("M02", 1.0, mod_colors[1]),
        ("M03", 1.0, mod_colors[2]),
        ("M04", 1.0, mod_colors[3]),
        ("M05", 1.0, mod_colors[4]),
        ("M06", 1.0, mod_colors[5]),
        ("M07", 1.0, mod_colors[6]),
        ("M08", 1.0, mod_colors[7]),
        ("M09", 1.1, mod_colors[8]),
        ("M10", 1.3, mod_colors[9]),
        ("M11", 1.0, mod_colors[10]),
        ("M12", 1.0, mod_colors[11]),
        ("M13", 1.0, mod_colors[12]),
        ("M14", 1.0, mod_colors[13]),
        ("M15", 1.0, mod_colors[14]),
        ("M16", 1.0, mod_colors[15]),
        ("M17", 1.0, mod_colors[16]),
        ("M18", 1.1, mod_colors[17]),
        ("M19", 1.0, mod_colors[18]),
        ("M20", 1.0, mod_colors[19]),
    ]

    # 分配右侧弧度范围（82° -> -88°，留 2.6° 间隙）
    gap_p = 2.6
    total_pw = sum(p[1] for p in pathways)
    span_p = 170.0 - gap_p * (len(pathways) - 1)
    p_arcs = []
    cur = 82.0
    for nm, wt, col in pathways:
        d = wt / total_pw * span_p
        a_hi, a_lo = cur, cur - d
        p_arcs.append((nm, a_lo, a_hi, col))
        axA.add_patch(Wedge((0, 0), r_out, a_lo, a_hi, width=r_out - r_in, facecolor=col, edgecolor="none", zorder=3))
        _place_radial_label(axA, r_out + 0.055, 0.5 * (a_lo + a_hi), nm, fontsize=7.9, color="#181818")
        cur = a_lo - gap_p

    # 分配左侧弧度范围（92° -> 266°，留 2.6° 间隙）
    gap_m = 2.6
    total_mw = sum(m[1] for m in modules)
    span_m = 174.0 - gap_m * (len(modules) - 1)
    m_arcs = []
    cur = 92.0
    for nm, wt, col in modules:
        d = wt / total_mw * span_m
        a_lo, a_hi = cur, cur + d
        m_arcs.append((nm, a_lo, a_hi, col))
        axA.add_patch(Wedge((0, 0), r_out, a_lo, a_hi, width=r_out - r_in, facecolor=col, edgecolor="none", zorder=3))
        _place_radial_label(axA, r_out + 0.055, 0.5 * (a_lo + a_hi), nm, fontsize=7.2, color="#181818")
        cur = a_hi + gap_m

    # 构造丰富、自然、交织的 (module_idx, pathway_idx, weight) 连接关系
    edges = [
        (0, 0, 1.0), (0, 1, 0.8), (0, 3, 0.9), (0, 6, 0.7), (0, 9, 0.6),
        (1, 2, 1.0), (1, 5, 0.8), (1, 9, 0.7),
        (2, 2, 0.9), (2, 5, 0.7), (2, 9, 0.8),
        (3, 4, 1.0), (3, 0, 0.5),
        (4, 4, 0.9), (4, 8, 0.7),
        (5, 4, 0.7), (5, 7, 0.7), (5, 8, 0.6),
        (6, 0, 0.9), (6, 3, 0.7), (6, 7, 0.8),
        (7, 3, 0.9), (7, 7, 0.9), (7, 8, 0.8),
        (8, 0, 0.8), (8, 3, 0.8), (8, 7, 0.9), (8, 8, 0.7),
        (9, 1, 1.0), (9, 3, 0.9), (9, 4, 0.8), (9, 7, 0.9), (9, 8, 0.8), (9, 9, 0.7),
        (10, 0, 0.8), (10, 1, 0.8), (10, 6, 0.7),
        (11, 0, 0.7), (11, 1, 0.7),
        (12, 1, 0.9), (12, 9, 0.8),
        (13, 1, 0.7), (13, 8, 0.9), (13, 9, 0.8),
        (14, 2, 0.8), (14, 5, 0.9), (14, 9, 1.0),
        (15, 2, 0.7), (15, 5, 0.8), (15, 9, 0.9),
        (16, 4, 0.8), (16, 9, 0.7),
        (17, 1, 0.8), (17, 8, 0.8), (17, 9, 0.7),
        (18, 0, 0.7), (18, 1, 0.8), (18, 6, 0.8),
        (19, 1, 0.7), (19, 3, 0.7), (19, 8, 0.6),
    ]

    # 计算每个模块与子系统的内部切片角度，确保和弦不堆死在一点
    m_deg_sum = [0.0] * len(modules)
    p_deg_sum = [0.0] * len(pathways)
    for mi, pi, w in edges:
        m_deg_sum[mi] += w
        p_deg_sum[pi] += w

    m_cur = [arc[1] for arc in m_arcs]
    p_cur = [arc[1] for arc in p_arcs]
    for mi, pi, w in edges:
        _, ma0, ma1, _ = m_arcs[mi]
        _, pa0, pa1, pcol = p_arcs[pi]
        dm = w / m_deg_sum[mi] * (ma1 - ma0)
        dp = w / p_deg_sum[pi] * (pa1 - pa0)
        sa0, sa1 = m_cur[mi], m_cur[mi] + dm
        sb0, sb1 = p_cur[pi], p_cur[pi] + dp
        m_cur[mi] += dm
        p_cur[pi] += dp
        _draw_ribbon(axA, r_rib, sa0, sa1, sb0, sb1, color=pcol, alpha=0.62, pull=0.09)

    # =======================================================================
    # PANEL b —— 右上单中枢放射状和弦图 (Iconic Mint-Teal Pinwheel)
    # =======================================================================
    axB = fig.add_axes([0.504, 0.468, 0.494, 0.525])
    axB.set_aspect("equal")
    axB.set_xlim(-1.50, 1.54)
    axB.set_ylim(-1.48, 1.48)
    axB.axis("off")
    axB.text(-1.46, 1.42, "b", fontsize=17.5, fontweight="bold", color="#111111", va="top")

    # 右侧单一大型薄荷青弧带 (82° -> -102°)
    hub_lo, hub_hi = -102.0, 82.0
    axB.add_patch(Wedge((0, 0), r_out, hub_lo, hub_hi, width=r_out - r_in, facecolor=hub_color, edgecolor="none", zorder=3))
    axB.text(r_out + 0.075, -0.02, "全局协同耦合\n交互网络", fontsize=8.6, color="#181818", ha="left", va="center", linespacing=1.18)

    # 左侧 11 个均匀分布的节点弧 (88° -> 252°)
    hub_labels = ["F12", "T10", "T11", "L07", "L06", "R02", "R10", "G15", "E02", "C17", "A01"]
    n_hub = len(hub_labels)
    gap_h = 3.0
    span_h = 166.0 - gap_h * (n_hub - 1)
    dh = span_h / n_hub
    hub_span = (hub_hi - hub_lo) - 1.2
    seg_h = hub_span / n_hub

    cur_m = 88.0
    for i, (lbl, col) in enumerate(zip(hub_labels, hub_nodes)):
        ma0, ma1 = cur_m, cur_m + dh
        axB.add_patch(Wedge((0, 0), r_out, ma0, ma1, width=r_out - r_in, facecolor=col, edgecolor="none", zorder=3))
        _place_radial_label(axB, r_out + 0.06, 0.5 * (ma0 + ma1), lbl, fontsize=8.1, color="#181818")
        # 对应到右侧大弧的均匀扇叶切片，细微透叠呈现原图清雅风车效果
        hb0 = hub_lo + 0.6 + i * seg_h + 0.12
        hb1 = hb0 + seg_h - 0.24
        _draw_ribbon(
            axB, r_rib,
            ma0 + 0.22, ma1 - 0.22,
            hb0, hb1,
            color=hub_color,
            alpha=0.72,
            edgecolor="none",
            lw=0.0,
            pull=0.04,
        )
        cur_m = ma1 + gap_h

    # =======================================================================
    # PANEL c —— 底部双极简黑白柱状统计图
    # =======================================================================
    # c 左：总分类柱状图（内部型 73 vs 广播型 20）
    axCL = fig.add_axes([0.088, 0.056, 0.258, 0.388])
    cats_l = ["内部型", "广播型"]
    vals_l = [73, 20]
    bars_l = axCL.bar(
        [0, 1], vals_l, width=0.58,
        color=[bar_white, bar_solid],
        edgecolor=bar_edge,
        linewidth=1.15,
        zorder=3,
    )
    axCL.text(0, 73 * 0.50, "73", fontsize=10.5, color="#111111", ha="center", va="center")
    axCL.text(1, 20 * 0.50, "20", fontsize=10.5, color="#FFFFFF", ha="center", va="center")
    axCL.set_xticks([0, 1])
    axCL.set_xticklabels(cats_l, fontsize=9.8, color="#181818")
    axCL.set_yticks([0, 15, 30, 45, 60, 75, 90])
    axCL.set_yticklabels(["0", "15", "30", "45", "60", "75", "90"], fontsize=8.8, color="#181818")
    axCL.set_xlim(-0.55, 1.55)
    axCL.set_ylim(0, 92)
    axCL.set_ylabel("节点数量", fontsize=10.0, color="#181818", labelpad=5)
    for sp in ("top", "right"):
        axCL.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axCL.spines[sp].set_color("#181818")
        axCL.spines[sp].set_linewidth(0.95)
    axCL.tick_params(axis="both", length=4.0, width=0.9, colors="#181818", pad=4)
    axCL.text(-0.27, 1.03, "c", transform=axCL.transAxes, fontsize=17.5, fontweight="bold", color="#111111")

    # c 右：12 个子域分布堆叠柱状图
    axCR = fig.add_axes([0.398, 0.056, 0.564, 0.388])
    domains = [
        "核心层", "主控域", "汇聚域", "总线域", "缓存域", "仲裁域",
        "接口层", "时钟域", "传感域", "传输域", "均衡域", "终端层",
    ]
    non_sec = np.array([10, 0, 4, 2, 2, 1, 1, 0, 1, 1, 1, 1], dtype=float)
    sec_val = np.array([0, 5, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0], dtype=float)
    x_d = np.arange(len(domains))

    # 广播型（实心色块）置底，内部型（白底黑框）叠在上方
    axCR.bar(x_d, sec_val, width=0.80, color=bar_solid, edgecolor=bar_edge, linewidth=1.0, label="广播型", zorder=3)
    axCR.bar(x_d, non_sec, bottom=sec_val, width=0.80, color=bar_white, edgecolor=bar_edge, linewidth=1.0, label="内部型", zorder=3)

    for i, (sv, nv) in enumerate(zip(sec_val, non_sec)):
        if sv > 0:
            axCR.text(i, sv * 0.50, str(int(sv)), fontsize=9.2, color="#FFFFFF", ha="center", va="center", zorder=4)
        if nv > 0:
            axCR.text(i, sv + nv * 0.50, str(int(nv)), fontsize=9.2, color="#111111", ha="center", va="center", zorder=4)

    axCR.set_xticks(x_d)
    axCR.set_xticklabels(domains, rotation=42, ha="right", fontsize=9.4, color="#181818")
    axCR.set_yticks([0, 5, 10, 15])
    axCR.set_yticklabels(["0", "5", "10", "15"], fontsize=8.8, color="#181818")
    axCR.set_xlim(-0.62, len(domains) - 0.38)
    axCR.set_ylim(0, 15.4)
    axCR.set_ylabel("节点数量", fontsize=10.0, color="#181818", labelpad=5)

    # 右上简洁无框图例（顺序：内部型 在上、广播型 在下，复刻原图）
    leg_handles = [
        Rectangle((0, 0), 1, 1, facecolor=bar_white, edgecolor=bar_edge, linewidth=1.0, label="内部型"),
        Rectangle((0, 0), 1, 1, facecolor=bar_solid, edgecolor=bar_edge, linewidth=1.0, label="广播型"),
    ]
    axCR.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.94, 0.90),
        frameon=False,
        fontsize=9.8,
        handlelength=0.95,
        handleheight=0.95,
        labelspacing=0.45,
        handletextpad=0.55,
    )

    for sp in ("top", "right"):
        axCR.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axCR.spines[sp].set_color("#181818")
        axCR.spines[sp].set_linewidth(0.95)
    axCR.tick_params(axis="both", length=4.0, width=0.9, colors="#181818", pad=4)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00009.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
