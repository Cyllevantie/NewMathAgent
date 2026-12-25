import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Wedge

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hx), dtype=float)


def _blend_hex(c_light: str, c_dark: str, t: float) -> str:
    rgb = (1.0 - t) * _hex_to_rgb(c_light) + t * _hex_to_rgb(c_dark)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _ramp_from_base(base_hex: str, n: int) -> list[str]:
    rgb = _hex_to_rgb(base_hex)
    white = np.array([1.0, 1.0, 1.0])
    black = np.array([0.0, 0.0, 0.0])
    c_light = mcolors.to_hex(np.clip(0.55 * rgb + 0.45 * white, 0.0, 1.0))
    c_dark = mcolors.to_hex(np.clip(0.88 * rgb + 0.12 * black, 0.0, 1.0))
    return [_blend_hex(c_light, c_dark, i / max(n - 1, 1)) for i in range(n)]


def _resolve_sector_palettes(n_slices: int = 10):
    default_ramps = [
        ("#BDBDBD", "#7A7A7A"),  # 灰：环境完整性
        ("#C0DAF2", "#68A4DF"),  # 蓝：水资源利用
        ("#C0A7BA", "#784E6F"),  # 紫：磷通量指标
        ("#D3C2B2", "#A18162"),  # 棕：氮通量指标
        ("#B4C39E", "#6B8249"),  # 绿：区域结构变迁
        ("#FFA4A4", "#FF5252"),  # 红：气候变化
    ]
    default_label_colors = [
        "#6E6E6E",
        "#68A4DF",
        "#7A5170",
        "#A38364",
        "#6F854D",
        "#EE4C4C",
    ]
    default_ring_color = "#DC2626"

    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        # 按视觉辨识度挑选 6 色
        base_colors = pal[:6]
        ramps = [_ramp_from_base(c, n_slices) for c in base_colors]
        label_colors = [
            mcolors.to_hex(np.clip(0.85 * _hex_to_rgb(c), 0.0, 1.0))
            for c in base_colors
        ]
        ring_color = pal[0] if pal[0].lower() != base_colors[5].lower() else "#1D4ED8"
        return ramps, label_colors, ring_color

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        base_colors = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)]
        ramps = [_ramp_from_base(c, n_slices) for c in base_colors]
        label_colors = [
            mcolors.to_hex(np.clip(0.85 * _hex_to_rgb(c), 0.0, 1.0))
            for c in base_colors
        ]
        ring_color = mcolors.to_hex(cmap(0.15))
        return ramps, label_colors, ring_color

    ramps = [
        [_blend_hex(c0, c1, (i / max(n_slices - 1, 1)) ** 0.85) for i in range(n_slices)]
        for c0, c1 in default_ramps
    ]
    return ramps, default_label_colors, default_ring_color


def _fmt_pct_label(v: float) -> str:
    if abs(v - round(v)) < 1e-6:
        return f"{int(round(v))}"
    return f"{v:.1f}"


def _cw_to_mpl_deg(deg_cw: float) -> float:
    """将从正上方 (12点方向) 顺时针的角度转换为 Matplotlib 极角 (从 +x 逆时针)."""
    return 90.0 - deg_cw


def _polar_xy(r: float, deg_cw: float) -> tuple[float, float]:
    rad = np.radians(deg_cw)
    return float(r * np.sin(rad)), float(r * np.cos(rad))


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 归一化径向参数（以参考图 2169×2162、外半径 1079px 为基准）
    R_REF = 1079.0
    R_HOLE = 209.0 / R_REF        # 0% 基准圆
    K_PER_100 = 41.2 / R_REF      # 每 100% 对应的径向增量
    R_BOUNDARY = R_HOLE + K_PER_100  # 100% 阈值红圈 (~0.2317)
    R_RING_IN = 918.5 / R_REF     # 外环内半径
    R_RING_OUT = 1.0              # 外环外半径

    # 6 个扇区数据（按从 12 点方向顺时针排列，每扇区 10 个分组，份额和为 100.0%）
    # scale_pct: 内圈柱高(%) = share * scale_pct
    sectors = [
        {
            "title": "环境完整性\n（结构损耗率）",
            "shares": [2.5, 3.1, 3.7, 4.5, 5.2, 6.1, 8.1, 11.3, 18.3, 37.2],
            "show_min": 5.0,
            "scale_pct": 13.10,
            "label_r": 0.625,
            "label_dtheta": 0.0,
        },
        {
            "title": "水资源利用\n（蓝水消耗量）",
            "shares": [4.5, 7.9, 8.9, 9.4, 9.4, 9.5, 9.4, 10.4, 12.1, 18.5],
            "show_min": 5.0,
            "scale_pct": 5.90,
            "label_r": 0.610,
            "label_dtheta": -1.5,
        },
        {
            "title": "磷通量指标\n（投入强度值）",
            "shares": [2.6, 4.3, 5.6, 6.2, 7.0, 8.5, 10.4, 13.7, 17.0, 24.7],
            "show_min": 5.0,
            "scale_pct": 30.15,
            "label_r": 0.625,
            "label_dtheta": -0.5,
        },
        {
            "title": "氮通量指标\n（定向输入量）",
            "shares": [2.3, 4.4, 5.4, 6.0, 6.9, 8.3, 10.2, 13.4, 17.0, 26.1],
            "show_min": 5.0,
            "scale_pct": 21.55,
            "label_r": 0.625,
            "label_dtheta": 0.5,
        },
        {
            "title": "区域结构变迁\n（资源占用率）",
            "shares": [5.4, 5.2, 5.7, 6.6, 7.5, 8.5, 10.0, 12.3, 15.8, 23.0],
            "show_min": 5.0,
            "scale_pct": 13.40,
            "label_r": 0.610,
            "label_dtheta": 1.0,
        },
        {
            "title": "气候变化\n（CO$_2$ 排放量）",
            "shares": [0.8, 1.3, 1.7, 2.5, 3.8, 5.5, 8.4, 12.9, 20.1, 43.0],
            "show_min": 5.0,
            "scale_pct": 39.70,
            "label_r": 0.635,
            "label_dtheta": -3.5,
        },
    ]

    # 基准旋转偏移：还原原图 12 点轴略微顺时针倾斜 3.5° 的视觉特征
    axis_angles = [3.5 + i * 60.0 for i in range(6)]
    ramps, label_colors, ring_color = _resolve_sector_palettes(n_slices=10)

    fig, ax = plt.subplots(figsize=(8.6, 8.6), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    lim = 1.015
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)

    r_ring_mid = 0.5 * (R_RING_IN + R_RING_OUT)
    ring_width = R_RING_OUT - R_RING_IN

    # 绘制外环与内圈极坐标柱
    for si, sec in enumerate(sectors):
        a0 = axis_angles[si]
        shares = sec["shares"]
        colors = ramps[si]
        n = len(shares)
        bar_span = 60.0 / n
        scale_pct = sec["scale_pct"]

        cur_a = a0
        for j, sh in enumerate(shares):
            # 1) 外环份额扇段（角度宽度严格正比于份额）
            seg_span = (sh / 100.0) * 60.0
            a_start = cur_a
            a_end = cur_a + seg_span
            cur_a = a_end

            t1 = _cw_to_mpl_deg(a_end)
            t2 = _cw_to_mpl_deg(a_start)
            outer_wedge = Wedge(
                (0.0, 0.0),
                R_RING_OUT,
                t1,
                t2,
                width=ring_width,
                facecolor=colors[j],
                edgecolor="#FFFFFF",
                linewidth=1.35,
                zorder=3,
            )
            ax.add_patch(outer_wedge)

            # 外环份额数字（水平正放，按扇段宽度自适应字号避免压线）
            if sh >= sec["show_min"]:
                tx, ty = _polar_xy(r_ring_mid, 0.5 * (a_start + a_end))
                if sh < 5.6:
                    fs_ring = 7.6
                elif sh < 6.6:
                    fs_ring = 8.4
                else:
                    fs_ring = 9.5
                ax.text(
                    tx,
                    ty,
                    _fmt_pct_label(sh),
                    ha="center",
                    va="center",
                    fontsize=fs_ring,
                    color="#1B1B1B",
                    fontweight="normal",
                    zorder=5,
                )

            # 2) 内圈等宽极坐标玫瑰柱（柱高 = 份额 × 扇区系数）
            b_start = a0 + j * bar_span
            b_end = b_start + bar_span
            pct_val = sh * scale_pct
            r_bar_out = min(R_HOLE + (pct_val / 100.0) * K_PER_100, R_RING_IN - 0.004)
            bar_wedge = Wedge(
                (0.0, 0.0),
                r_bar_out,
                _cw_to_mpl_deg(b_end),
                _cw_to_mpl_deg(b_start),
                width=r_bar_out - R_HOLE,
                facecolor=colors[j],
                edgecolor="#FFFFFF",
                linewidth=0.75,
                zorder=2,
            )
            ax.add_patch(bar_wedge)

    # 绘制 100% 边界参考红圈（压在内圈柱上以确保全圆连贯可见）
    boundary_circle = Circle(
        (0.0, 0.0),
        R_BOUNDARY,
        fill=False,
        edgecolor=ring_color,
        linewidth=1.85,
        zorder=6,
    )
    ax.add_patch(boundary_circle)

    # 内圈空白圆盘及细描边
    hole_circle = Circle(
        (0.0, 0.0),
        R_HOLE,
        facecolor="#FFFFFF",
        edgecolor="#222222",
        linewidth=0.75,
        zorder=7,
    )
    ax.add_patch(hole_circle)

    # 6 条径向分隔坐标轴及刻度标签（500%、1,000%、1,500%）
    tick_specs = [
        (500, "500%"),
        (1000, "1,000%"),
        (1500, "1,500%"),
    ]
    tick_len = 0.022
    tick_text_rot = [0.0, -63.5, 56.5, 0.0, -63.5, 56.5]
    tick_text_ha = ["left", "left", "right", "right", "right", "left"]
    tick_label_gap = 0.014

    for si, ax_deg in enumerate(axis_angles):
        x0, y0 = _polar_xy(R_HOLE, ax_deg)
        x1, y1 = _polar_xy(R_RING_IN, ax_deg)
        ax.plot([x0, x1], [y0, y1], color="#1A1A1A", linewidth=0.95, zorder=8)

        rad = np.radians(ax_deg)
        # 顺时针法向量
        nx, ny = np.cos(rad), -np.sin(rad)

        for pct_tick, tick_lbl in tick_specs:
            rt = R_HOLE + (pct_tick / 100.0) * K_PER_100
            bx, by = _polar_xy(rt, ax_deg)
            tx_end, ty_end = bx + tick_len * nx, by + tick_len * ny
            ax.plot([bx, tx_end], [by, ty_end], color="#1A1A1A", linewidth=0.95, zorder=8)

            # 刻度文字严格锚定于刻度线外侧，避免跨线/压线
            lx = bx + (tick_len + tick_label_gap) * nx
            ly = by + (tick_len + tick_label_gap) * ny

            ax.text(
                lx,
                ly,
                tick_lbl,
                ha=tick_text_ha[si],
                va="center",
                rotation=tick_text_rot[si],
                rotation_mode="anchor",
                fontsize=8.2,
                color="#1A1A1A",
                zorder=9,
            )

    # 6 个扇区中文标题（切向旋转，保持正向易读）
    sector_label_rots = [-33.5, 86.5, 26.5, -33.5, 86.5, 26.5]
    for si, sec in enumerate(sectors):
        a_mid = axis_angles[si] + 30.0 + sec["label_dtheta"]
        lx, ly = _polar_xy(sec["label_r"], a_mid)
        ax.text(
            lx,
            ly,
            sec["title"],
            ha="center",
            va="center",
            rotation=sector_label_rots[si],
            rotation_mode="anchor",
            fontsize=11.0,
            linespacing=1.30,
            color=label_colors[si],
            fontweight="normal",
            zorder=9,
        )

    fig.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
