import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, ConnectionPatch, FancyBboxPatch, Rectangle
from scipy.interpolate import PchipInterpolator

# 兼容导入 NewMathAgent 调色板系统
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# 字体与出版级基础配置
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = get_palette("auto")
        if not pal or len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        return {
            "curve_up": pal[1],
            "band_up": pal[1],
            "curve_down": pal[0],
            "band_down": pal[0],
            "solute_core": pal[2] if len(pal) > 2 else pal[1],
            "solute_end": pal[3] if len(pal) > 3 else "#2D4DA8",
            "solvent_head": pal[0],
            "wall_fill": "#B9BCC2",
            "wall_edge": "#5A5D63",
        }
    # 默认 100% 忠实原图 Nature 绯红/柔粉/雾蓝/青蓝配色
    return {
        "curve_up": "#7190CC",
        "band_up": "#7190CC",
        "curve_down": "#EC7B7E",
        "band_down": "#EFA6A8",
        "solute_core": "#58B0C3",
        "solute_end": "#3459C7",
        "solvent_head": "#D34141",
        "wall_fill": "#B8BAC0",
        "wall_edge": "#565556",
    }


def draw_shaded_ball(ax, x, y, r, color, edge="#48484A", lw=0.45, z=5):
    """绘制带极简径向高光的 3D 球体粒子。"""
    ax.add_patch(
        Circle((x, y), r, facecolor=color, edgecolor=edge, linewidth=lw, zorder=z)
    )
    ax.add_patch(
        Circle(
            (x - r * 0.28, y + r * 0.28),
            r * 0.28,
            facecolor="#FFFFFF",
            edgecolor="none",
            alpha=0.55,
            zorder=z + 0.1,
        )
    )


def draw_wall(ax, x0, x1, y, r, fill, edge, z=3):
    """绘制受限纳米通道平行原子壁面。"""
    xs = np.arange(x0 + r, x1 - r * 0.5, r * 1.92)
    for x in xs:
        draw_shaded_ball(ax, x, y, r, fill, edge=edge, lw=0.42, z=z)


def draw_solvent(ax, x, y, angle_deg, red_color, scale=1.0, z=4):
    """绘制 V 形三原子溶剂介质分子（红核 + 双白端基）。"""
    th = np.deg2rad(angle_deg)
    ro = 0.040 * scale
    rh = 0.029 * scale
    bond = 0.052 * scale
    half_ang = np.deg2rad(52.0)

    hx1 = x + bond * np.cos(th + half_ang)
    hy1 = y + bond * np.sin(th + half_ang)
    hx2 = x + bond * np.cos(th - half_ang)
    hy2 = y + bond * np.sin(th - half_ang)

    ax.plot(
        [x, hx1], [y, hy1], color="#6C6C70", lw=0.65 * scale, zorder=z - 0.1, solid_capstyle="round"
    )
    ax.plot(
        [x, hx2], [y, hy2], color="#6C6C70", lw=0.65 * scale, zorder=z - 0.1, solid_capstyle="round"
    )
    draw_shaded_ball(ax, hx1, hy1, rh, "#F5F6F8", edge="#565556", lw=0.35, z=z)
    draw_shaded_ball(ax, hx2, hy2, rh, "#F5F6F8", edge="#565556", lw=0.35, z=z)
    draw_shaded_ball(ax, x, y, ro, red_color, edge="#565556", lw=0.38, z=z + 0.2)


def draw_solute_cluster(ax, cx, cy, angle_deg, core_col, end_col, red_col, scale=1.0, z=6):
    """绘制青蓝色环状示踪粒子簇（去生物化物理模型，保持原图多原子球团密度与质感）。"""
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)

    def rot(dx, dy):
        return cx + (dx * c - dy * s) * scale, cy + (dx * s + dy * c) * scale

    # 六元环骨架核心
    ring_r = 0.088
    core_r = 0.056 * scale
    for k in range(6):
        ang = np.deg2rad(k * 60.0 + 15.0)
        px, py = rot(ring_r * np.cos(ang), ring_r * np.sin(ang))
        draw_shaded_ball(ax, px, py, core_r, core_col, edge="#2E4C54", lw=0.48, z=z + 0.15 * (k % 2))

    # 左侧两个极性端基（红 + 白）
    for ox, oy, col, rr in [
        (-0.155, 0.052, red_col, 0.048),
        (-0.152, -0.058, red_col, 0.048),
        (-0.205, 0.072, "#F4F5F7", 0.032),
        (-0.200, -0.078, "#F4F5F7", 0.032),
    ]:
        px, py = rot(ox, oy)
        draw_shaded_ball(ax, px, py, rr * scale, col, edge="#46464A", lw=0.40, z=z - 0.1)

    # 右侧尾链与功能端基（青蓝 + 深蓝 + 白）
    for ox, oy, col, rr in [
        (0.145, 0.015, core_col, 0.050),
        (0.205, -0.035, core_col, 0.050),
        (0.262, 0.008, end_col, 0.052),
        (0.295, -0.036, "#F4F5F7", 0.031),
        (0.292, 0.054, "#F4F5F7", 0.031),
        (-0.025, 0.145, "#F4F5F7", 0.030),
        (0.030, -0.145, "#F4F5F7", 0.030),
    ]:
        px, py = rot(ox, oy)
        draw_shaded_ball(ax, px, py, rr * scale, col, edge="#363B42", lw=0.40, z=z + 0.05)


def populate_channel(ax, y_mid, label, p1, p2, rng, colors, show_wall_top=True):
    """在右侧插图坐标系内绘制一个修长的受限纳米通道及其内部粒子构型。"""
    x0, x1 = 0.36, 2.28
    half_h = 0.255
    wall_r = 0.023

    if show_wall_top:
        draw_wall(ax, x0, x1, y_mid + half_h, wall_r, colors["wall_fill"], colors["wall_edge"])
    draw_wall(ax, x0, x1, y_mid - half_h, wall_r, colors["wall_fill"], colors["wall_edge"])

    # 通道左侧标签 (位于虚线框内部左侧，与框线留足呼吸间距)
    ax.text(
        0.19,
        y_mid,
        label,
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
        zorder=10,
    )

    # 放置 26 个紧凑小巧的溶剂介质分子（自动避开示踪粒子簇中心）
    placed = []
    attempts = 0
    while len(placed) < 26 and attempts < 900:
        attempts += 1
        sx = rng.uniform(x0 + 0.08, x1 - 0.08)
        sy = rng.uniform(y_mid - half_h + 0.075, y_mid + half_h - 0.075)
        d1 = np.hypot(sx - p1[0], sy - (y_mid + p1[1]))
        d2 = np.hypot(sx - p2[0], sy - (y_mid + p2[1]))
        if d1 < 0.20 or d2 < 0.20:
            continue
        if any(np.hypot(sx - qx, sy - qy) < 0.135 for qx, qy in placed):
            continue
        placed.append((sx, sy))
        draw_solvent(ax, sx, sy, rng.uniform(0, 360), colors["solvent_head"], scale=0.70, z=4.2)

    # 壁面外缘零星附着 1 个示意介质分子（复刻原图上方红白小点缀）
    draw_solvent(ax, 1.66, y_mid + half_h + 0.025, 25, colors["solvent_head"], scale=0.68, z=5.0)

    # 放置两个青蓝色示踪粒子簇
    draw_solute_cluster(
        ax,
        p1[0],
        y_mid + p1[1],
        p1[2],
        colors["solute_core"],
        colors["solute_end"],
        colors["solvent_head"],
        scale=0.68,
        z=6.2,
    )
    draw_solute_cluster(
        ax,
        p2[0],
        y_mid + p2[1],
        p2[2],
        colors["solute_core"],
        colors["solute_end"],
        colors["solvent_head"],
        scale=0.68,
        z=6.8,
    )


def build_pmf_curves():
    """用 PCHIP 保形插值 + 精细物理波动构造与原图 1:1 对应的自由能曲线及误差带。"""
    x = np.linspace(0.4, 1.4, 320)

    # 上曲线 (i) -> (ii): 从 1.4 的 0 上升过势垒 1.32，下降到 0.63 的极小值 -1.96，再到 0.4 的 +0.52
    xp_up = np.array([0.40, 0.44, 0.48, 0.52, 0.56, 0.60, 0.63, 0.67, 0.72, 0.78, 0.85, 0.90, 0.95, 1.00, 1.07, 1.15, 1.22, 1.28, 1.34, 1.40])
    yp_up = np.array([0.52, 0.12, -0.78, -1.16, -1.78, -1.85, -1.97, -1.70, -1.25, -0.78, -0.26, -0.14, 0.02, 0.58, 0.90, 1.32, 1.06, 0.92, 0.62, 0.00])
    y_up = PchipInterpolator(xp_up, yp_up)(x)
    # 叠加极细微采样波动（端点 1.4 处收敛到 0）
    taper = np.sin(np.pi * (1.4 - x) / 1.0)
    y_up += 0.022 * np.sin(38.0 * x) * taper

    # 上曲线误差带宽度（低谷处略宽，1.4 处收敛至 0）
    e_up = (0.14 + 0.14 * np.exp(-((x - 0.63) / 0.14) ** 2) + 0.08 * np.exp(-((x - 1.15) / 0.12) ** 2)) * (
        1.0 - np.exp(-((1.4 - x) / 0.07) ** 2)
    )

    # 下曲线 (i) -> (iii): 从 1.4 的 0 起伏缓慢下滑后陡降至 0.60 的深阱 -3.92，再到 0.4 的 -0.95
    xp_dn = np.array([0.40, 0.45, 0.50, 0.55, 0.59, 0.64, 0.70, 0.75, 0.80, 0.86, 0.92, 0.97, 1.03, 1.10, 1.16, 1.23, 1.29, 1.35, 1.40])
    yp_dn = np.array([-0.96, -1.92, -2.68, -3.45, -3.91, -3.76, -3.28, -2.55, -2.14, -1.35, -0.45, -0.22, -0.15, -0.38, -0.28, 0.08, -0.14, -0.18, 0.00])
    y_dn = PchipInterpolator(xp_dn, yp_dn)(x)
    y_dn += 0.020 * np.cos(41.0 * x) * taper

    e_dn = (0.12 + 0.15 * np.exp(-((x - 0.59) / 0.12) ** 2) + 0.04 * np.exp(-((x - 1.12) / 0.15) ** 2)) * (
        1.0 - np.exp(-((1.4 - x) / 0.07) ** 2)
    )

    return x, y_up, e_up, y_dn, e_dn


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00081.png"
    )
    colors = resolve_colors()

    # 匹配原图 894x657 (ar = 1.361)，补偿 tight 裁剪后精确逼近原图纵横比
    fig = plt.figure(figsize=(8.65, 6.62), facecolor="#FFFFFF")

    # 主坐标轴 (左侧自由能曲线)
    ax = fig.add_axes([0.162, 0.148, 0.456, 0.735], facecolor="#FFFFFF")
    # 右侧机理示意图轴 (无边框自由画布)
    ax_ins = fig.add_axes([0.660, 0.056, 0.308, 0.830], facecolor="none")
    ax_ins.set_xlim(0.0, 2.40)
    ax_ins.set_ylim(0.0, 3.85)
    ax_ins.axis("off")

    # === 1. 绘制自由能主曲线与误差阴影 ===
    x, y_up, e_up, y_dn, e_dn = build_pmf_curves()

    ax.fill_between(
        x, y_up - e_up, y_up + e_up, color=colors["band_up"], alpha=0.26, linewidth=0, zorder=2
    )
    ax.plot(x, y_up, color=colors["curve_up"], linewidth=2.2, label="(i) 至 (ii)", zorder=4)

    ax.fill_between(
        x, y_dn - e_dn, y_dn + e_dn, color=colors["band_down"], alpha=0.28, linewidth=0, zorder=2
    )
    ax.plot(x, y_dn, color=colors["curve_down"], linewidth=2.2, label="(i) 至 (iii)", zorder=4)

    # 坐标轴设置（严格保持原图反向 X 轴 1.4 -> 0.4 与内向刻度）
    ax.set_xlim(1.40, 0.40)
    ax.set_ylim(-5.0, 2.2)
    ax.set_xticks([1.4, 1.2, 1.0, 0.8, 0.6, 0.4])
    ax.set_xticklabels(["1.4", "1.2", "1.0", "0.8", "0.6", "0.4"], fontsize=13.5, color="#111111")
    ax.set_yticks([-4.0, -2.0, 0.0, 2.0])
    ax.set_yticklabels(["−4.0", "−2.0", "0", "2.0"], fontsize=13.5, color="#111111")

    ax.tick_params(
        axis="both", which="major", direction="in", length=6.0, width=1.05, pad=7, colors="#111111"
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    # 坐标轴标题（通用物理/数理建模中文 + 规范 mathtext）
    ax.set_xlabel(r"$|x_1 - x_2|$ (nm)", fontsize=14.5, labelpad=8, color="#111111")
    ax.set_ylabel(r"自由能势阱 (kcal mol$^{-1}$)", fontsize=14.5, labelpad=8, color="#111111")

    # 状态点标注 (i), (ii), (iii)
    ax.text(1.34, -0.62, "(i)", fontsize=13.5, ha="center", va="center", color="#111111")
    ax.text(0.63, -1.28, "(ii)", fontsize=13.5, ha="center", va="center", color="#111111")
    ax.text(0.61, -3.24, "(iii)", fontsize=13.5, ha="center", va="center", color="#111111")

    # 左下角极简无边框图例
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(0.02, 0.09),
        frameon=False,
        fontsize=13.5,
        handlelength=2.7,
        handletextpad=0.6,
        labelspacing=0.65,
    )

    # 左上角子图标识 b
    fig.text(0.048, 0.908, "b", fontsize=22, fontweight="bold", color="#000000")

    # === 2. 绘制右侧虚线放大框及三态受限通道微观机理示意 ===
    box_x, box_y, box_w, box_h = 0.02, 1.06, 2.34, 2.58
    ax_ins.add_patch(
        Rectangle(
            (box_x, box_y),
            box_w,
            box_h,
            fill=False,
            edgecolor="#111111",
            linewidth=1.9,
            linestyle=(0, (5.5, 3.8)),
            zorder=8,
        )
    )

    rng = np.random.default_rng(2026)

    # (i) 分离态：两粒子簇位于通道左右两端
    populate_channel(
        ax_ins,
        y_mid=3.16,
        label="(i)",
        p1=(0.74, -0.01, 14),
        p2=(1.78, -0.01, -18),
        rng=rng,
        colors=colors,
    )
    # (ii) 近邻接触态：两粒子簇靠拢于左侧
    populate_channel(
        ax_ins,
        y_mid=2.34,
        label="(ii)",
        p1=(0.76, 0.00, 14),
        p2=(1.22, 0.01, -20),
        rng=rng,
        colors=colors,
    )
    # (iii) 稳定耦合态：两粒子簇紧密协同迁移至右侧
    populate_channel(
        ax_ins,
        y_mid=1.52,
        label="(iii)",
        p1=(1.42, 0.04, -22),
        p2=(1.86, -0.05, 26),
        rng=rng,
        colors=colors,
    )

    # 右下角放大图例（去生物化为溶剂介质分子 / 溶质示踪粒子，宽裕留白零挤压）
    draw_solvent(ax_ins, 0.36, 0.68, 138, colors["solvent_head"], scale=1.42, z=6)
    ax_ins.text(
        0.78, 0.68, "溶剂介质分子", va="center", ha="left", fontsize=13.0, color="#111111"
    )

    draw_solute_cluster(
        ax_ins,
        0.38,
        0.24,
        -12,
        colors["solute_core"],
        colors["solute_end"],
        colors["solvent_head"],
        scale=1.02,
        z=6,
    )
    ax_ins.text(
        0.78, 0.24, "溶质示踪粒子", va="center", ha="left", fontsize=13.0, color="#111111"
    )

    # === 3. 连接主图右边缘到虚线插图框上下两角的放射虚线 ===
    con_top = ConnectionPatch(
        xyA=(0.39, 0.62),
        coordsA=ax.transData,
        xyB=(box_x - 0.02, box_y + box_h),
        coordsB=ax_ins.transData,
        linestyle=(0, (5.2, 3.8)),
        linewidth=1.8,
        color="#111111",
    )
    con_bot = ConnectionPatch(
        xyA=(0.39, -3.12),
        coordsA=ax.transData,
        xyB=(box_x - 0.02, box_y),
        coordsB=ax_ins.transData,
        linestyle=(0, (5.2, 3.8)),
        linewidth=1.8,
        color="#111111",
    )
    fig.add_artist(con_top)
    fig.add_artist(con_bot)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.22)
    plt.close(fig)


if __name__ == "__main__":
    main()
