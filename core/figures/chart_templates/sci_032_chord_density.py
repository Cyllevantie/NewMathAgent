import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None


def _mix_color(c1: str, c2: str, ratio: float = 0.5) -> str:
    """将两种颜色线性混合，返回 HEX。"""
    rgb1 = np.array(mcolors.to_rgb(c1))
    rgb2 = np.array(mcolors.to_rgb(c2))
    mixed = np.clip((1.0 - ratio) * rgb1 + ratio * rgb2, 0.0, 1.0)
    return mcolors.to_hex(mixed)


def _resolve_colors() -> dict:
    """默认 100% 忠实原图精确采样色；设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 时实时切换。"""
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            same_main = pal[2] if len(pal) >= 3 else pal[1]
            opp_main = pal[0]
            return {
                "same_shades": [
                    _mix_color(same_main, "#0A1E16", 0.25),
                    _mix_color(same_main, "#0A1E16", 0.10),
                    same_main,
                    _mix_color(same_main, "#FFFFFF", 0.16),
                ],
                "same_legend": same_main,
                "opp_main": opp_main,
                "opp_soft": _mix_color(opp_main, "#FFFFFF", 0.36),
                "opp_deep": _mix_color(opp_main, "#2B110A", 0.34),
                "opp_legend": opp_main,
                "ring_dark": "#0D0D0D",
                "ring_light": "#C5C5C5",
                "text": "#111111",
            }

    # 原图精确采样主色：
    # ['#138613', '#409E40', '#67B266', '#8EC18C', '#BCD0B9', '#E0EADF', '#7A331D', '#74716D']
    return {
        "same_shades": [
            "#0A6E0A",  # 浓烈深森林绿
            "#118011",  # 经典鲜森林绿
            "#1B8E1B",  # 翠绿
            "#3B9C3B",  # 明亮中绿
        ],
        "same_legend": "#0B7E0B",
        "opp_main": "#DC1A1A",     # 反向锐利鲜红
        "opp_soft": "#EB6A6A",     # 浅珊瑚红
        "opp_deep": "#8A2B18",     # 暗栗红（贴合 #7A331D）
        "opp_legend": "#F20C0C",   # 图例鲜红
        "ring_dark": "#060606",    # 外环黑色扇区
        "ring_light": "#C5C5C5",   # 外环浅灰扇区
        "text": "#111111",
    }


def _quad_bezier(p0: np.ndarray, p1: np.ndarray, pc: np.ndarray, n: int = 44) -> np.ndarray:
    """计算二次贝塞尔曲线离散点坐标。"""
    t = np.linspace(0.0, 1.0, n)[:, None]
    pts = ((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * pc + (t ** 2) * p1
    return pts


def _angle_on_circle(deg: float, radius: float) -> np.ndarray:
    rad = np.deg2rad(deg)
    return np.array([radius * np.cos(rad), radius * np.sin(rad)])


def main() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    colors = _resolve_colors()

    # 18 个黑白交替系统节点扇区（从正上方 12 点钟方向顺时针排布，比例精确匹配原图）
    # (中文通用节点名, 扇区角宽 deg, 是否使用外引导线, 额外径向偏移)
    sectors = [
        ("输入层", 20.5, False, 0.00),      # 0  black  (顶部正中，对应原 BAZ2B)
        ("编码器", 19.0, False, 0.00),      # 1  gray   (CLASP1)
        ("嵌入态", 21.0, False, 0.00),      # 2  black  (EHMT1)
        ("特征核", 16.5, False, 0.00),      # 3  gray   (KMT2E)
        ("桥接点", 5.8, True, 0.088),       # 4  black  (MSANTD2 极窄 + 引线，舒适外移零贴合)
        ("池化层", 15.0, False, 0.00),      # 5  gray   (NIPBL)
        ("注意力", 19.5, False, 0.00),      # 6  black  (NR2F1)
        ("前馈网", 26.5, False, 0.00),      # 7  gray   (NR2F1-AS1)
        ("门控层", 18.0, False, 0.00),      # 8  black  (POT1)
        ("聚合器", 26.0, False, 0.00),      # 9  gray   (PPP3CA)
        ("残差块", 19.0, False, 0.00),      # 10 black  (SETD1B)
        ("归一化", 18.0, False, 0.00),      # 11 gray   (SETD2)
        ("投影头", 21.5, False, 0.00),      # 12 black  (SETD5)
        ("路由层", 29.0, False, 0.00),      # 13 gray   (SOX2-OT)
        ("缓存区", 22.5, False, 0.00),      # 14 black  (SRCAP)
        ("触发器", 10.2, False, 0.00),      # 15 gray   (ST7)
        ("调度器", 19.5, False, 0.00),      # 16 black  (WAC)
        ("输出端", 23.0, False, 0.00),      # 17 gray   (WDFY3)
    ]

    raw_widths = np.array([s[1] for s in sectors], dtype=float)
    widths = raw_widths * (360.0 / raw_widths.sum())
    start_cursor = 90.0 + widths[0] / 2.0

    sector_spans = []
    for idx, (name, _, use_leader, r_extra) in enumerate(sectors):
        w = widths[idx]
        t_hi = start_cursor
        t_lo = start_cursor - w
        t_mid = 0.5 * (t_hi + t_lo)
        sector_spans.append((t_lo, t_hi, t_mid, (idx % 2 == 0), name, use_leader, r_extra))
        start_cursor = t_lo

    # 精确匹配原图 741x663 (纵横比 1.118)
    fig = plt.figure(figsize=(6.30, 5.64), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.03, 0.025, 0.94, 0.95])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    r_in = 0.935
    r_out = 0.985
    r_chord = 0.931

    # 1. 绘制外围黑白灰交替环形扇区
    for t_lo, t_hi, t_mid, is_dark, name, use_leader, r_extra in sector_spans:
        fc = colors["ring_dark"] if is_dark else colors["ring_light"]
        wedge = mpatches.Wedge(
            center=(0.0, 0.0),
            r=r_out,
            theta1=t_lo,
            theta2=t_hi,
            width=(r_out - r_in),
            facecolor=fc,
            edgecolor=fc,
            linewidth=0.3,
            zorder=4,
        )
        ax.add_patch(wedge)

    # 2. 精选紧凑成束的高辨识度贝塞尔弦线：均衡「跨 2~6 扇区优雅拱弧束 + 适度穿心主弦」
    # 精准复刻原图 circlize 中央透亮星格与环内花瓣包络韵律！
    rng = np.random.default_rng(202633)
    same_bundles = [
        # ---- 中短距环内拱弧束（形成原图标志性的清晰白底花瓣层叠！）----
        # 顶部 0 (输入层) 两侧对称展开拱弧
        (0, (0.06, 0.24), 16, (0.52, 0.72), 5),
        (0, (0.26, 0.44), 15, (0.25, 0.65), 4),
        (0, (0.62, 0.80), 2, (0.55, 0.78), 5),
        (0, (0.76, 0.94), 3, (0.35, 0.60), 4),
        # 右侧上 -> 中下拱弧
        (1, (0.14, 0.36), 4, (0.20, 0.75), 4),
        (1, (0.42, 0.66), 6, (0.30, 0.56), 5),
        (1, (0.68, 0.90), 8, (0.28, 0.54), 5),
        (2, (0.12, 0.34), 6, (0.60, 0.82), 5),
        (2, (0.38, 0.60), 7, (0.22, 0.44), 5),
        (2, (0.66, 0.88), 9, (0.16, 0.36), 4),
        (3, (0.16, 0.40), 7, (0.48, 0.70), 4),
        (3, (0.52, 0.78), 10, (0.16, 0.38), 4),
        (4, (0.22, 0.78), 8, (0.56, 0.78), 3),
        (5, (0.14, 0.38), 9, (0.58, 0.80), 4),
        (5, (0.46, 0.70), 11, (0.22, 0.46), 4),
        # 右下 -> 底部 -> 左下拱弧
        (6, (0.14, 0.36), 10, (0.44, 0.66), 5),
        (6, (0.42, 0.66), 12, (0.16, 0.38), 4),
        (6, (0.70, 0.90), 13, (0.16, 0.32), 4),
        (7, (0.10, 0.30), 11, (0.54, 0.78), 5),
        (7, (0.34, 0.56), 12, (0.48, 0.70), 5),
        (7, (0.62, 0.84), 13, (0.68, 0.86), 5),
        (8, (0.14, 0.38), 12, (0.68, 0.88), 4),
        (8, (0.44, 0.68), 14, (0.20, 0.44), 4),
        (9, (0.10, 0.30), 13, (0.38, 0.56), 5),
        (9, (0.34, 0.54), 14, (0.52, 0.74), 5),
        (9, (0.62, 0.82), 16, (0.14, 0.34), 4),
        # 左下 -> 左上拱弧（保持左上 17-16 醒目呼吸留白！）
        (10, (0.16, 0.38), 14, (0.68, 0.88), 4),
        (10, (0.48, 0.72), 16, (0.36, 0.58), 4),
        (11, (0.16, 0.40), 15, (0.22, 0.62), 4),
        (11, (0.46, 0.70), 17, (0.12, 0.32), 4),
        (12, (0.18, 0.40), 16, (0.64, 0.84), 4),
        (12, (0.52, 0.74), 17, (0.34, 0.54), 4),
        (13, (0.10, 0.26), 16, (0.18, 0.36), 5),
        (13, (0.54, 0.72), 17, (0.58, 0.76), 5),
        (14, (0.16, 0.38), 17, (0.72, 0.90), 4),
        (14, (0.48, 0.70), 0, (0.36, 0.54), 4),
        (15, (0.20, 0.72), 1, (0.24, 0.42), 3),
        (16, (0.22, 0.42), 2, (0.20, 0.40), 4),
        (17, (0.14, 0.34), 3, (0.64, 0.84), 4),
        # ---- 少量适度穿心远距主弦（中央保留清晰透亮白底星格！）----
        (0, (0.46, 0.56), 9, (0.38, 0.48), 3),
        (0, (0.52, 0.60), 10, (0.24, 0.34), 3),
        (1, (0.28, 0.36), 11, (0.72, 0.82), 3),
        (2, (0.44, 0.52), 12, (0.28, 0.38), 3),
        (3, (0.40, 0.48), 13, (0.44, 0.54), 3),
        (5, (0.56, 0.64), 14, (0.34, 0.44), 3),
        (6, (0.52, 0.60), 16, (0.48, 0.56), 3),
        (7, (0.78, 0.86), 17, (0.42, 0.50), 3),
        (8, (0.72, 0.80), 0, (0.14, 0.22), 3),
        (9, (0.80, 0.88), 1, (0.54, 0.62), 3),
        (10, (0.76, 0.84), 2, (0.70, 0.78), 3),
    ]

    same_segments = []
    same_colors = []
    same_widths = []
    shades = colors["same_shades"]

    for src_i, s_rel, dst_i, d_rel, n_lines in same_bundles:
        s_lo, s_hi = sector_spans[src_i][0], sector_spans[src_i][1]
        d_lo, d_hi = sector_spans[dst_i][0], sector_spans[dst_i][1]
        s_a = np.linspace(
            s_lo + (s_hi - s_lo) * s_rel[0],
            s_lo + (s_hi - s_lo) * s_rel[1],
            n_lines,
        )
        d_a = np.linspace(
            d_lo + (d_hi - d_lo) * d_rel[1],
            d_lo + (d_hi - d_lo) * d_rel[0],
            n_lines,
        )
        # 根据扇区跨度自适应微调贝塞尔控制点：中短距保持优雅外拱弧度，远距平滑穿越中心
        base_idx = int(rng.integers(0, len(shades)))
        for k in range(n_lines):
            p0 = _angle_on_circle(s_a[k], r_chord)
            p1 = _angle_on_circle(d_a[k], r_chord)
            diff = abs((s_a[k] - d_a[k] + 180.0) % 360.0 - 180.0)
            # 夹角越小，控制点越往外偏，形成清晰圆润的花瓣包络弧
            mid_ang = np.rad2deg(
                np.arctan2(
                    np.sin(np.deg2rad(s_a[k])) + np.sin(np.deg2rad(d_a[k])),
                    np.cos(np.deg2rad(s_a[k])) + np.cos(np.deg2rad(d_a[k])),
                )
            )
            pull = max(0.0, (125.0 - diff) / 125.0) * 0.22
            pc = _angle_on_circle(mid_ang, pull) + rng.normal(0.0, 0.012, size=2)
            same_segments.append(_quad_bezier(p0, p1, pc, n=48))
            shade = shades[(base_idx + (k % 2)) % len(shades)]
            same_colors.append(mcolors.to_rgba(shade, alpha=rng.uniform(0.80, 0.96)))
            same_widths.append(rng.uniform(0.68, 1.12))

    lc_same = LineCollection(
        same_segments,
        colors=same_colors,
        linewidths=same_widths,
        capstyle="round",
        joinstyle="round",
        zorder=2,
    )
    ax.add_collection(lc_same)

    # 3. 精致克制的反向（Opposite）红色/珊瑚红/暗栗红点缀弦线
    opp_specs = [
        # 左半边标志性弯曲红弧：路由层(13) -> 调度器(16)
        (13, (0.20, 0.235), 16, (0.76, 0.81), 3, (0.85, 1.15), (0.78, 0.90), "opp_soft"),
        (13, (0.21, 0.225), 16, (0.78, 0.795), 2, (0.95, 1.30), (0.88, 0.96), "opp_main"),
        # 斜穿圆心的极细红线：触发器(15) -> 池化层(5)
        (15, (0.43, 0.47), 5, (0.22, 0.26), 2, (0.68, 0.92), (0.76, 0.88), "opp_soft"),
        (15, (0.45, 0.45), 5, (0.24, 0.24), 1, (0.78, 0.85), (0.88, 0.95), "opp_deep"),
        # 右上细弯红弧：嵌入态(2) -> 桥接点(4) & 池化层(5)
        (2, (0.31, 0.34), 4, (0.38, 0.62), 2, (0.68, 0.92), (0.74, 0.88), "opp_soft"),
        (2, (0.32, 0.33), 5, (0.70, 0.73), 1, (0.75, 0.85), (0.82, 0.92), "opp_deep"),
    ]
    opp_segments = []
    opp_colors = []
    opp_widths = []
    for s_i, s_rel, d_i, d_rel, n_l, w_rng, a_rng, c_key in opp_specs:
        s_lo, s_hi = sector_spans[s_i][0], sector_spans[s_i][1]
        d_lo, d_hi = sector_spans[d_i][0], sector_spans[d_i][1]
        s_a = np.linspace(
            s_lo + (s_hi - s_lo) * s_rel[0],
            s_lo + (s_hi - s_lo) * s_rel[1],
            n_l,
        )
        d_a = np.linspace(
            d_lo + (d_hi - d_lo) * d_rel[0],
            d_lo + (d_hi - d_lo) * d_rel[1],
            n_l,
        )
        for k in range(n_l):
            p0 = _angle_on_circle(s_a[k], r_chord)
            p1 = _angle_on_circle(d_a[k], r_chord)
            opp_segments.append(_quad_bezier(p0, p1, np.array([0.0, 0.0]), n=48))
            opp_colors.append(mcolors.to_rgba(colors[c_key], alpha=rng.uniform(*a_rng)))
            opp_widths.append(rng.uniform(*w_rng))

    lc_opp = LineCollection(
        opp_segments,
        colors=opp_colors,
        linewidths=opp_widths,
        capstyle="round",
        joinstyle="round",
        zorder=3.2,
    )
    ax.add_collection(lc_opp)

    # 4. 外围沿弧切线标签排版（零碰撞、秀气字号、极窄扇区配加长径向引线）
    for t_lo, t_hi, t_mid, is_dark, name, use_leader, r_extra in sector_spans:
        norm_deg = t_mid % 360.0
        if 0.0 <= norm_deg <= 180.0:
            rot = norm_deg - 90.0
        else:
            rot = norm_deg + 90.0

        r_label = 1.078 + r_extra
        x, y = _angle_on_circle(norm_deg, r_label)

        if use_leader:
            p_start = _angle_on_circle(norm_deg, r_out + 0.015)
            p_end = _angle_on_circle(norm_deg, r_out + 0.105)
            ax.plot(
                [p_start[0], p_end[0]],
                [p_start[1], p_end[1]],
                color=colors["text"],
                linewidth=1.1,
                solid_capstyle="butt",
                zorder=5,
            )

        ax.text(
            x,
            y,
            name,
            fontsize=10.2,
            color=colors["text"],
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=5,
        )

    ax.set_xlim(-1.24, 1.56)
    ax.set_ylim(-1.24, 1.24)

    # 5. 左上角面板序号（克制比例）
    fig.text(
        0.048,
        0.922,
        "d",
        fontsize=19.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # 6. 右上角极简无框图例（关联方向：同向 / 反向）
    leg_same = mpatches.Patch(
        facecolor=colors["same_legend"],
        edgecolor="#111111",
        linewidth=1.0,
        label="同向",
    )
    leg_opp = mpatches.Patch(
        facecolor=colors["opp_legend"],
        edgecolor="#111111",
        linewidth=1.0,
        label="反向",
    )
    leg = fig.legend(
        handles=[leg_same, leg_opp],
        title="关联方向",
        loc="upper right",
        bbox_to_anchor=(0.955, 0.905),
        frameon=False,
        fontsize=10.8,
        title_fontsize=11.0,
        handlelength=1.42,
        handleheight=1.42,
        handletextpad=0.62,
        labelspacing=0.65,
        borderpad=0.2,
    )
    leg._legend_box.align = "left"

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00032.png"
    )
    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_path,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.18,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
