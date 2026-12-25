import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Wedge

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_recolor_cmaps(cmap_env: str, pal_env: str, custom_env: str):
    """默认严格复刻原图色图；换色模式下显著切换全部连续色图与离散色盘。"""
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        pal_cols = get_palette("auto") if (pal_env or custom_env) else []
        if len(pal_cols) >= 3:
            cmap_a = mcolors.LinearSegmentedColormap.from_list(
                "recolor_a", ["#F7F8FA", pal_cols[1], pal_cols[0]]
            )
            cmap_b = mcolors.LinearSegmentedColormap.from_list(
                "recolor_b", ["#FAF6F6", pal_cols[2], pal_cols[3 % len(pal_cols)]]
            )
        else:
            cmap_a = base_cmap
            cmap_b = plt.get_cmap(cmap_env + "_r") if not cmap_env.endswith("_r") else plt.get_cmap(cmap_env[:-2])
        cmap_c = base_cmap
        return cmap_a, cmap_b, cmap_c
    if pal_env or custom_env:
        pal_cols = get_palette("auto")
        c0 = pal_cols[0]
        c1 = pal_cols[1 % len(pal_cols)]
        c2 = pal_cols[2 % len(pal_cols)]
        c3 = pal_cols[3 % len(pal_cols)]
        return (
            mcolors.LinearSegmentedColormap.from_list("p_a", [c2, "#F5E663"]),
            mcolors.LinearSegmentedColormap.from_list("p_b", ["#F7F7FA", c0]),
            mcolors.LinearSegmentedColormap.from_list("p_c", ["#F7FAFC", c1, c3]),
        )
    return plt.get_cmap("summer"), plt.get_cmap("PuRd"), plt.get_cmap("Blues")


def _build_outer_colors(default_colors, pal_env: str, custom_env: str):
    if not (pal_env or custom_env):
        return list(default_colors)
    pal = get_palette("auto")
    if not pal:
        return list(default_colors)
    out = []
    n = len(default_colors)
    npal = len(pal)
    for i in range(n):
        rgb = np.array(mcolors.to_rgb(pal[i % npal]), dtype=float)
        # 在同色板内微调明度，保持40个细分类可区分且整体色调显著切换
        tier = (i // npal) % 4
        if tier == 1:
            rgb = np.clip(rgb * 0.78 + 0.22, 0.0, 1.0)
        elif tier == 2:
            rgb = np.clip(rgb * 0.72, 0.0, 1.0)
        elif tier == 3:
            rgb = np.clip(rgb * 0.85 + 0.10, 0.0, 1.0)
        out.append(mcolors.to_hex(rgb))
    return out


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    # 9 大类与 40 个子类别（自 12 点钟位置逆时针排列，对应原图结构）
    groups = [
        ("交通", 5),
        ("乐器", 3),
        ("饮食", 5),
        ("自然景观", 6),
        ("人物", 3),
        ("运动", 4),
        ("植物", 3),
        ("水生目标", 4),
        ("陆生目标", 7),
    ]

    categories = [
        # 交通 (5)
        "船舶", "飞机", "热气球", "汽车", "自行车",
        # 乐器 (3)
        "钢琴", "吉他", "鼓组",
        # 饮食 (5)
        "西瓜", "披萨", "饮品", "蛋糕", "香蕉",
        # 自然景观 (6)
        "烟花", "水域", "道路", "山峰", "建筑", "海滩",
        # 人物 (3)
        "人群", "双人", "人像",
        # 运动 (4)
        "滑雪", "跑步", "舞蹈", "拳击",
        # 植物 (3)
        "树木", "菌菇", "花卉",
        # 水生目标 (4)
        "陆龟", "鲨型", "浮游", "鱼礁",
        # 陆生目标 (7)
        "飞鸟", "长耳", "斑熊", "骏马", "巨象", "犬影", "猫影",
    ]
    n_cat = len(categories)  # 40

    # 内环到外环共 5 层指标
    # Ring 0: 主体占比 (0..1, summer)
    ring_subject = np.array([
        0.02, 0.02, 0.02, 0.03, 0.05,
        0.85, 0.80, 0.72,
        0.10, 0.12, 0.08, 0.09, 0.04,
        0.04, 0.02, 0.03, 0.02, 0.04, 0.10,
        0.98, 0.99, 0.99,
        0.96, 0.96, 0.99, 0.95,
        0.02, 0.02, 0.02,
        0.01, 0.01, 0.01, 0.01,
        0.02, 0.03, 0.02, 0.05, 0.03, 0.05, 0.04,
    ], dtype=float)

    # Ring 1: 面部占比 (0..1, summer)
    ring_face = np.array([
        0.01, 0.01, 0.01, 0.02, 0.02,
        0.48, 0.65, 0.68,
        0.04, 0.03, 0.04, 0.04, 0.02,
        0.01, 0.01, 0.01, 0.01, 0.02, 0.03,
        0.96, 0.98, 0.99,
        0.14, 0.68, 0.86, 0.80,
        0.01, 0.01, 0.01,
        0.01, 0.01, 0.01, 0.01,
        0.01, 0.01, 0.01, 0.02, 0.01, 0.02, 0.02,
    ], dtype=float)

    # Ring 2: 目标数量 (0..3, PuRd)
    ring_count = np.array([
        1.15, 1.35, 2.05, 1.05, 1.85,
        1.35, 1.15, 2.95,
        1.75, 1.15, 1.05, 1.05, 1.85,
        2.95, 1.05, 1.95, 1.15, 2.85, 2.95,
        2.98, 2.05, 1.05,
        1.20, 1.30, 1.45, 1.65,
        2.05, 2.95, 2.05,
        2.15, 1.40, 2.05, 1.55,
        1.55, 1.25, 1.95, 1.35, 1.15, 1.15, 1.25,
    ], dtype=float)

    # Ring 3: 光流强度 (0..2, Blues)
    ring_flow = np.array([
        0.55, 0.52, 0.45, 1.28, 1.95,
        0.35, 0.45, 0.55,
        0.40, 1.28, 1.05, 0.35, 0.42,
        0.65, 1.45, 1.55, 1.05, 0.65, 0.55,
        0.85, 0.55, 0.45,
        1.48, 1.68, 0.65, 0.65,
        0.75, 0.85, 0.85,
        0.45, 1.18, 0.95, 0.45,
        0.95, 0.55, 0.55, 0.78, 0.45, 0.55, 0.55,
    ], dtype=float)

    # Ring 4: 主导色（1:1 采样自原图外环）
    default_outer_colors = [
        "#9BD8F2", "#4366CA", "#A2EA13", "#EB1C1C", "#3E3E40",  # 交通
        "#F7F7F7", "#DAC765", "#C8C8C8",                        # 乐器
        "#61BF43", "#EC5D30", "#9E304F", "#E88DA1", "#AEF212",  # 饮食
        "#0E0E11", "#C1CEC9", "#9A9C9F", "#45BF88", "#A5A49B", "#F5DC89",  # 自然景观
        "#747676", "#8989EC", "#EBB97E",                        # 人物
        "#F7F7F7", "#454547", "#C2AAA6", "#F3586E",             # 运动
        "#1FA349", "#0C6429", "#FAEE24",                        # 植物
        "#639AE4", "#1D1DF7", "#71DA58", "#F27B29",             # 水生目标
        "#C747CB", "#B3B3B1", "#EAEAE7", "#8F5A20", "#585242", "#8A867C", "#EFC371",  # 陆生目标
    ]

    cmap_sub, cmap_cnt, cmap_flow = _build_recolor_cmaps(cmap_env, pal_env, custom_env)
    outer_colors = _build_outer_colors(default_outer_colors, pal_env, custom_env)

    # 几何参数：自 90° 逆时针覆盖 315°（右上留 45° 缺口用于放置 5 层环形指标名）
    start_deg = 90.0
    total_span = 315.0
    dtheta = total_span / n_cat  # 7.875°

    r_edges = np.linspace(0.476, 1.000, 6)  # 5 等宽环带
    ring_names = ["主体占比", "面部占比", "目标数量", "光流强度", "主导色"]

    fig = plt.figure(figsize=(6.4, 6.25), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_aspect("equal")
    ax.axis("off")

    # 绘制 5 层共 200 个扇形单元格
    norm_sub = mcolors.Normalize(vmin=0.0, vmax=1.0)
    norm_cnt = mcolors.Normalize(vmin=0.0, vmax=3.0)
    norm_flow = mcolors.Normalize(vmin=0.0, vmax=2.0)

    for i in range(n_cat):
        th1 = start_deg + i * dtheta
        th2 = th1 + dtheta
        cell_colors = [
            cmap_sub(norm_sub(ring_subject[i])),
            cmap_sub(norm_sub(ring_face[i])),
            cmap_cnt(norm_cnt(ring_count[i])),
            cmap_flow(norm_flow(ring_flow[i])),
            outer_colors[i],
        ]
        for r_idx in range(5):
            r_in = r_edges[r_idx]
            r_out = r_edges[r_idx + 1]
            width = r_out - r_in
            w = Wedge(
                center=(0.0, 0.0),
                r=r_out,
                theta1=th1,
                theta2=th2,
                width=width,
                facecolor=cell_colors[r_idx],
                edgecolor="#FFFFFF",
                linewidth=0.65,
                zorder=2,
            )
            ax.add_patch(w)

    # 内圈轻细边界弧线与大类分隔刻度
    r_arc = 0.422
    r_tick_in = 0.398
    r_grp_lbl = 0.345

    arc_line = Arc(
        (0.0, 0.0),
        width=2.0 * r_arc,
        height=2.0 * r_arc,
        angle=0.0,
        theta1=start_deg,
        theta2=start_deg + total_span,
        color="#2B2B2B",
        linewidth=0.75,
        zorder=3,
    )
    ax.add_patch(arc_line)

    cum = 0
    tick_indices = [0]
    for grp_name, cnt in groups:
        a_start = start_deg + cum * dtheta
        a_end = start_deg + (cum + cnt) * dtheta
        a_mid = 0.5 * (a_start + a_end)
        tick_indices.append(cum + cnt)

        rad = np.deg2rad(a_mid)
        lx = r_grp_lbl * np.cos(rad)
        ly = r_grp_lbl * np.sin(rad)

        # 切向旋转，保证所有大类文字正向易读
        rot = a_mid - 90.0
        rot = ((rot + 180.0) % 360.0) - 180.0
        if rot > 90.0:
            rot -= 180.0
        elif rot < -90.0:
            rot += 180.0

        ax.text(
            lx,
            ly,
            grp_name,
            fontsize=6.9,
            color="#1F1F1F",
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=4,
        )
        cum += cnt

    for ti in tick_indices:
        ang = np.deg2rad(start_deg + ti * dtheta)
        ax.plot(
            [r_tick_in * np.cos(ang), r_arc * np.cos(ang)],
            [r_tick_in * np.sin(ang), r_arc * np.sin(ang)],
            color="#2B2B2B",
            linewidth=0.75,
            zorder=3,
        )

    # 顶右缺口处的 5 层环形指标名（水平紧贴 12 点钟切边）
    for r_idx, rname in enumerate(ring_names):
        r_mid = 0.5 * (r_edges[r_idx] + r_edges[r_idx + 1])
        ax.text(
            0.025,
            r_mid,
            rname,
            fontsize=6.8,
            color="#1F1F1F",
            ha="left",
            va="center",
            zorder=5,
        )

    # 外圈 40 个子类别径向标签（左半自动翻转避免倒置，避免截断）
    r_lbl = 1.032
    for i, cname in enumerate(categories):
        a_mid = start_deg + (i + 0.5) * dtheta
        a_norm = a_mid % 360.0
        rad = np.deg2rad(a_norm)
        x = r_lbl * np.cos(rad)
        y = r_lbl * np.sin(rad)

        if 90.0 < a_norm < 270.0:
            rot = a_norm - 180.0
            ha = "right"
        else:
            rot = a_norm
            ha = "left"

        ax.text(
            x,
            y,
            cname,
            fontsize=6.6,
            color="#1F1F1F",
            ha=ha,
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=4,
        )

    # 中心 3 条纵向色条（对应原图 0-1, 0-3, 0-2 三套连续色图）
    cbar_specs = [
        (-0.215, cmap_sub, 0.0, 1.0, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0", "0.2", "0.4", "0.6", "0.8", "1"]),
        (-0.052, cmap_cnt, 0.0, 3.0, [0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3"]),
        (0.098, cmap_flow, 0.0, 2.0, [0.0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1", "1.5", "2"]),
    ]
    cb_w = 0.056
    cb_h = 0.340
    cb_y0 = -0.172
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)

    for cb_x0, cb_cmap, vmin, vmax, ticks, tick_labels in cbar_specs:
        ax.imshow(
            grad,
            origin="lower",
            aspect="auto",
            cmap=cb_cmap,
            extent=[cb_x0, cb_x0 + cb_w, cb_y0, cb_y0 + cb_h],
            interpolation="bicubic",
            zorder=4,
        )
        rect = plt.Rectangle(
            (cb_x0, cb_y0),
            cb_w,
            cb_h,
            fill=False,
            edgecolor="#3A3A3A",
            linewidth=0.55,
            zorder=5,
        )
        ax.add_patch(rect)
        for tv, tlab in zip(ticks, tick_labels):
            frac = (tv - vmin) / (vmax - vmin)
            ty = cb_y0 + frac * cb_h
            ax.plot(
                [cb_x0 + cb_w, cb_x0 + cb_w + 0.008],
                [ty, ty],
                color="#3A3A3A",
                linewidth=0.55,
                zorder=5,
            )
            ax.text(
                cb_x0 + cb_w + 0.015,
                ty,
                tlab,
                fontsize=6.2,
                color="#222222",
                ha="left",
                va="center",
                zorder=5,
            )

    # 左上角面板标识（无多余邻图字母）
    ax.text(-1.14, 1.09, "A", fontsize=17, fontweight="bold", color="#000000", ha="left", va="top", zorder=6)

    ax.set_xlim(-1.24, 1.24)
    ax.set_ylim(-1.21, 1.21)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
