# -*- coding: utf-8 -*-
"""
d00340: 分层扇形极坐标多基准雷达图 (CVPR | 分布对比与统计)
1:1 纯 Matplotlib 代码复刻（中文脱敏出版级）
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def build_colors():
    """默认严格还原原图马卡龙低饱和扇形配色；换色模式下切换为全局主题色板。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            return {
                "main": pal[0],
                "base_g": pal[1],
                "base_v": pal[2],
                "base_l": pal[3],
            }
    return {
        "main": "#DBFFC1",    # 原图浅绿（核心方案）
        "base_g": "#D6E5FC",  # 原图浅蓝（基线 G）
        "base_v": "#D1CBFF",  # 原图浅紫（基线 V）
        "base_l": "#FEF0CF",  # 原图浅橙（基线 L）
    }


def _tangent_angle(theta_deg: float) -> float:
    """将极角 (度) 映射到保持文字正立阅读的切向旋转角。"""
    t = theta_deg % 360.0
    if 0.0 <= t <= 180.0:
        return t - 90.0
    return t - 270.0


def _draw_radial_label(ax, theta_deg: float, r: float, text: str,
                       fontsize: float = 10.5, fontweight: str = "normal",
                       color: str = "#1E2022", alpha: float = 1.0,
                       rot_override: float = None, zorder: int = 8):
    rad = np.deg2rad(theta_deg)
    x = r * np.cos(rad)
    y = r * np.sin(rad)
    rot = _tangent_angle(theta_deg) if rot_override is None else rot_override
    ax.text(
        x, y, text,
        ha="center", va="center",
        rotation=rot, rotation_mode="anchor",
        fontsize=fontsize, fontweight=fontweight,
        color=color, alpha=alpha,
        zorder=zorder,
    )


def make_figure(out_png: Path):
    colors = build_colors()
    pal_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    # 5 大维度扇区（每个 72°，从 126° 起按顺时针排列，使首个扇区居中于正上方 90°）
    # 每个扇区包含 3 个 24° 子扇形，半径按扇区内最大值独立归一化至 1.0
    # 顺序：每个元组的子项依次对应 (高角度 -> 低角度，即逆时针末端到起始端)
    sectors = [
        {
            "name": "推理分析",
            "center_deg": 90.0,
            "cat_r": 0.40,
            "cat_rot": 0.0,
            "items": [
                # (显示名称, 数值, 颜色键, 是否加粗, 强制旋转角或None)
                ("基线 G", 51.4, "base_g", False, None),
                ("主方案 R1", 59.0, "main", True, None),
                ("基线 V", 44.3, "base_v", False, None),
            ],
        },
        {
            "name": "指代定位",
            "center_deg": 18.0,
            "cat_r": 0.40,
            "cat_rot": -72.0,
            "items": [
                ("基线 G", 58.3, "base_g", False, -48.0),
                ("主方案 R1", 63.6, "main", True, -72.0),
                ("基线 V", 57.4, "base_v", False, -96.0),
            ],
        },
        {
            "name": "鲁棒测试",
            "center_deg": -54.0,
            "cat_r": 0.40,
            "cat_rot": 36.0,
            "items": [
                ("基线 G", 17.9, "base_g", False, 60.0),
                ("主方案 R1", 28.5, "main", True, 36.0),
                ("基线 V", 15.5, "base_v", False, 12.0),
            ],
        },
        {
            "name": "动态分割",
            "center_deg": -126.0,
            "cat_r": 0.40,
            "cat_rot": -36.0,
            "items": [
                ("基线 G", 51.3, "base_g", False, -12.0),
                ("主方案 R1", 52.2, "main", True, -36.0),
                ("基线 V", 44.5, "base_v", False, -60.0),
            ],
        },
        {
            "name": "复合追踪",
            "center_deg": 162.0,
            "cat_r": 0.40,
            "cat_rot": 72.0,
            "items": [
                ("基线 G", 49.9, "base_g", False, -84.0),
                ("主方案 R1", 59.9, "main", True, 72.0),
                ("基线 L", 47.5, "base_l", False, 48.0),
            ],
        },
    ]

    # 画布尺寸精确匹配原图纵横比 (574 x 590, ar = 0.973)
    fig = plt.figure(figsize=(5.74, 5.90), facecolor="#FFFFFF")
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.93])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    wedge_alpha = 0.92 if pal_active else 1.0
    value_color = "#FFFFFF" if pal_active else "#202224"

    # 1. 绘制 5 个扇区中的 15 个子扇形
    sub_span = 24.0
    for sec in sectors:
        c_deg = sec["center_deg"]
        vals = [it[1] for it in sec["items"]]
        max_v = max(vals)
        # 三个子扇形从高角度到低角度排布（第 0 项位于 [c+12, c+36]，第 1 项位于 [c-12, c+12]，第 2 项位于 [c-36, c-12]）
        if sec["name"] == "复合追踪":
            # 复合追踪中：基线 L 在顶部 (126°~150°)，主方案在中间 (150°~174°)，基线 G 在底部 (174°~198°)
            ranges = [(174.0, 198.0), (150.0, 174.0), (126.0, 150.0)]
        else:
            ranges = [
                (c_deg + 12.0, c_deg + 36.0),
                (c_deg - 12.0, c_deg + 12.0),
                (c_deg - 36.0, c_deg - 12.0),
            ]
        if sec["name"] in ("指代定位", "复合追踪"):
            # 指代定位：基线 G 在上 (30°~54°)，主方案在中 (6°~30°)，基线 V 在下 (-18°~6°)
            pass
        elif sec["name"] in ("鲁棒测试", "动态分割"):
            # 鲁棒测试 (center=-54°): 基线 G 在右上 (-42°~-18°)，主方案在中 (-66°~-42°)，基线 V 在左 (-90°~-66°)
            # 动态分割 (center=-126°): 基线 G 在右 (-114°~-90°)，主方案在中 (-138°~-114°)，基线 V 在左 (-162°~-138°)
            pass

        for (t1, t2), (label, val, ckey, is_bold, rot_ov) in zip(ranges, sec["items"]):
            r_norm = val / max_v
            w = Wedge(
                center=(0.0, 0.0),
                r=r_norm,
                theta1=t1,
                theta2=t2,
                facecolor=colors[ckey],
                edgecolor="none",
                alpha=wedge_alpha,
                zorder=2,
            )
            ax.add_patch(w)

            mid_deg = 0.5 * (t1 + t2)
            # 数值与方法标签径向排布：短扇形外置，长扇形数值内置、方法外置
            if r_norm >= 0.68:
                r_val = r_norm - (0.120 if is_bold else 0.100)
                r_lbl = 1.135 if is_bold else (r_norm + 0.108)
                val_col = value_color
            else:
                r_val = r_norm + 0.068
                r_lbl = r_norm + 0.285
                val_col = "#202224"

            _draw_radial_label(
                ax, mid_deg, r_val, f"{val:.1f}",
                fontsize=9.2, fontweight="normal",
                color=val_col, rot_override=rot_ov, zorder=8,
            )
            _draw_radial_label(
                ax, mid_deg, r_lbl, label,
                fontsize=9.2, fontweight=("bold" if is_bold else "normal"),
                color="#1E2022", rot_override=rot_ov, zorder=8,
            )

    # 2. 绘制同心细网格圆环（置于扇形上方以保持清晰层次，低透明度不遮挡数值）
    for r_ring, lw, alpha in [(0.333, 0.7, 0.45), (0.667, 0.8, 0.55), (1.0, 1.0, 0.85)]:
        circ = Circle(
            (0.0, 0.0), r_ring,
            fill=False, edgecolor="#C7CCCE",
            linewidth=lw, alpha=alpha, zorder=4,
        )
        ax.add_patch(circ)

    # 3. 绘制 5 条径向黑色虚线分隔线
    divider_angles = [126.0, 54.0, -18.0, -90.0, -162.0]
    for ang in divider_angles:
        rad = np.deg2rad(ang)
        ax.plot(
            [0.0, 1.09 * np.cos(rad)],
            [0.0, 1.09 * np.sin(rad)],
            color="#46494C", linewidth=1.75,
            linestyle=(0, (4.2, 2.8)),
            solid_capstyle="butt", zorder=5,
        )

    # 4. 绘制 5 个扇区中心维度标签（灰色粗体半透明）
    cat_color = "#FFFFFF" if pal_active else "#8A9095"
    cat_alpha = 0.90 if pal_active else 0.78
    for sec in sectors:
        _draw_radial_label(
            ax, sec["center_deg"], sec["cat_r"], sec["name"],
            fontsize=11.8, fontweight="bold",
            color=cat_color, alpha=cat_alpha,
            rot_override=sec["cat_rot"], zorder=7,
        )

    # 5. 底部子图标题（居中）
    ax.text(
        0.0, -1.26, "(c) 多基准综合性能对比",
        ha="center", va="center",
        fontsize=12.0, fontweight="bold",
        color="#1A1B1C", zorder=10,
    )

    ax.set_xlim(-1.30, 1.30)
    ax.set_ylim(-1.37, 1.26)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
