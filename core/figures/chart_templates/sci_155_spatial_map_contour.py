"""
d00155: 带聚簇虚线包络轮廓的高维流形 UMAP 散点图 (Cell 1:1 复刻)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.interpolate import splprep, splev

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认精确还原原图靛紫/酒红配色；外部传入主题或色板时实时换色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            # 将两组互换映射到高对比主题色，确保换色差异显著且视觉协调
            return pal[0], pal[1]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return matplotlib.colors.to_hex(cmap(0.22)), matplotlib.colors.to_hex(cmap(0.84))
    # 原图图例精确采样主色：深靛紫 (#2D3091) 与深酒红 (#BD202D)
    return "#2D3091", "#BD202D"


def _blob(rng, cx, cy, sx, sy, angle_deg, n, red_prob, clip_box=None):
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    x = cx + u * sx * ca - v * sy * sa
    y = cy + u * sx * sa + v * sy * ca
    if clip_box is not None:
        xmin, xmax, ymin, ymax = clip_box
        x = np.clip(x, xmin, xmax)
        y = np.clip(y, ymin, ymax)
    lbl = (rng.random(n) < red_prob).astype(np.int8)
    return x, y, lbl


def _curve_band(rng, ctrl_pts, n, spread_start, spread_end, red_prob, jitter_along=0.6):
    pts = np.asarray(ctrl_pts, dtype=float)
    tck, _ = splprep([pts[:, 0], pts[:, 1]], s=0, k=min(3, len(pts) - 1))
    u = np.clip(rng.random(n) + rng.normal(0.0, jitter_along / 100.0, n), 0.0, 1.0)
    cx, cy = splev(u, tck)
    dx, dy = splev(u, tck, der=1)
    norm = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / norm, dx / norm
    spread = spread_start + (spread_end - spread_start) * u
    off = rng.normal(0.0, spread, n)
    off_t = rng.normal(0.0, spread * 0.25, n)
    x = cx + nx * off + (dx / norm) * off_t
    y = cy + ny * off + (dy / norm) * off_t
    lbl = (rng.random(n) < red_prob).astype(np.int8)
    return x, y, lbl


def _smooth_closed_contour(ctrl_pts, n_eval=240):
    pts = np.asarray(ctrl_pts, dtype=float)
    # 闭合 Periodic B-spline
    pts_closed = np.vstack([pts, pts[0]])
    tck, _ = splprep([pts_closed[:, 0], pts_closed[:, 1]], s=0, per=True, k=3)
    u = np.linspace(0.0, 1.0, n_eval)
    xs, ys = splev(u, tck)
    return xs, ys


def _generate_manifold_data(seed=202604):
    """生成 1:1 对应原图空间拓扑结构的高维流形 UMAP 模拟点云（全簇群与疏密分布还原）。"""
    rng = np.random.default_rng(seed)
    chunks = []

    # ---- 聚簇 9：左上孤立紧凑小簇（偏扰动状态酒红）----
    chunks.append(_blob(rng, 22.8, 86.2, 0.9, 1.4, -18, 85, 0.72))
    chunks.append(_blob(rng, 22.0, 83.2, 0.65, 1.1, 10, 38, 0.75))

    # ---- 聚簇 8：左上虚线椭圆内的弯曲条带簇（显著偏酒红，紧贴包络线内侧）----
    chunks.append(_curve_band(
        rng,
        [(26.2, 60.2), (27.4, 64.2), (28.6, 68.0), (30.8, 70.8), (33.5, 71.8)],
        240, 1.05, 0.95, 0.78, jitter_along=0.9,
    ))
    chunks.append(_blob(rng, 27.6, 65.2, 1.5, 2.3, -18, 95, 0.75))
    chunks.append(_blob(rng, 32.0, 71.0, 2.0, 0.95, 12, 55, 0.72))

    # ---- 聚簇 3：中上大虚线梨形轮廓簇（核心密集 + 顶芽 + 右下拖尾，与主簇之间留白清晰）----
    chunks.append(_blob(rng, 51.0, 62.0, 4.1, 3.2, 10, 820, 0.56))
    chunks.append(_blob(rng, 49.0, 65.0, 2.4, 2.0, -20, 260, 0.58))
    chunks.append(_blob(rng, 54.6, 73.2, 0.75, 1.25, -6, 65, 0.52))  # 顶部小凸起
    chunks.append(_blob(rng, 51.6, 55.2, 3.5, 2.4, 22, 240, 0.53))
    chunks.append(_blob(rng, 50.2, 51.6, 4.0, 1.6, -5, 120, 0.52))
    # 聚簇 3 右下稀疏延伸带与末端小结节
    chunks.append(_curve_band(
        rng,
        [(56.5, 57.5), (62.0, 55.2), (68.0, 53.0), (74.2, 50.8)],
        160, 2.1, 1.2, 0.58, jitter_along=1.2,
    ))
    chunks.append(_blob(rng, 74.2, 50.6, 1.45, 1.15, -30, 95, 0.62))
    chunks.append(_blob(rng, 61.5, 50.0, 2.8, 1.35, -10, 70, 0.50))

    # ---- 聚簇 4：左侧斜椭圆虚线轮廓簇（致密主肩部，包络贴合不溢散）----
    chunks.append(_blob(rng, 17.6, 47.6, 5.6, 3.5, 27, 940, 0.52))
    chunks.append(_blob(rng, 11.8, 42.6, 3.6, 2.5, 32, 390, 0.48))
    chunks.append(_blob(rng, 23.4, 51.2, 3.4, 2.2, 24, 380, 0.50))
    # 聚簇 4 左缘少量散点
    chunks.append(_blob(rng, 7.6, 39.4, 1.8, 1.9, 34, 80, 0.46))

    # ---- 聚簇 0/5：庞大核心主簇 ----
    chunks.append(_blob(rng, 27.0, 38.8, 8.6, 4.9, 6, 1620, 0.54))
    chunks.append(_blob(rng, 36.5, 37.8, 6.8, 4.2, -10, 1220, 0.55))
    chunks.append(_blob(rng, 21.8, 32.0, 5.2, 3.2, -22, 580, 0.53))
    chunks.append(_blob(rng, 34.5, 29.8, 4.8, 2.8, 8, 480, 0.56))
    chunks.append(_blob(rng, 45.2, 35.8, 5.2, 3.6, 12, 580, 0.53))
    chunks.append(_blob(rng, 13.5, 35.2, 3.2, 2.2, 15, 170, 0.48))

    # ---- 聚簇 2：中部横向主拱桥 ----
    chunks.append(_curve_band(
        rng,
        [(43.0, 39.0), (52.5, 40.0), (62.5, 41.2), (72.5, 41.6), (80.5, 40.5)],
        1620, 3.2, 2.3, 0.55, jitter_along=1.3,
    ))
    chunks.append(_blob(rng, 52.0, 35.4, 4.8, 2.4, 16, 440, 0.54))
    chunks.append(_blob(rng, 40.8, 43.2, 4.2, 2.0, -18, 280, 0.52))
    chunks.append(_blob(rng, 58.0, 42.2, 4.8, 1.8, 6, 300, 0.53))

    # ---- 聚簇 1：右侧向下弯钩 ----
    chunks.append(_curve_band(
        rng,
        [(77.5, 40.6), (84.8, 38.4), (88.8, 33.0), (89.5, 26.2), (87.8, 19.2), (84.2, 14.8), (79.8, 13.2)],
        1250, 2.2, 1.2, 0.56, jitter_along=1.0,
    ))
    chunks.append(_blob(rng, 87.2, 35.0, 2.1, 3.2, -18, 260, 0.57))
    chunks.append(_blob(rng, 84.8, 15.0, 1.9, 1.4, 35, 150, 0.62))
    # 弯钩内侧稀疏垂须
    chunks.append(_curve_band(
        rng,
        [(82.8, 31.0), (81.2, 26.0), (80.4, 21.8)],
        85, 1.3, 0.9, 0.60, jitter_along=1.2,
    ))
    chunks.append(_blob(rng, 80.5, 28.0, 1.2, 2.5, 10, 45, 0.58))

    # ---- 聚簇 6/7：底部经典 U 型挂环（留出清晰内部白洞）----
    chunks.append(_curve_band(
        rng,
        [(28.5, 26.5), (29.2, 18.2), (31.5, 10.8), (34.8, 4.8), (39.5, 2.8), (44.2, 4.4), (47.0, 10.0), (46.0, 15.6)],
        960, 1.75, 0.85, 0.55, jitter_along=1.0,
    ))
    chunks.append(_blob(rng, 31.8, 24.5, 2.9, 2.3, -10, 290, 0.53))
    chunks.append(_blob(rng, 36.5, 4.2, 2.3, 1.25, -12, 150, 0.56))
    # 挂环右上方稀疏散点桥
    chunks.append(_curve_band(
        rng,
        [(43.8, 15.8), (47.0, 19.2), (50.2, 22.4)],
        42, 1.1, 1.4, 0.55, jitter_along=1.5,
    ))
    chunks.append(_blob(rng, 45.8, 24.2, 2.4, 1.9, 25, 42, 0.55))

    # ---- 轻度背景过渡散点（复刻原图极少数边界噪点）----
    chunks.append(_blob(rng, 37.5, 46.8, 3.8, 2.1, 10, 75, 0.52))
    chunks.append(_blob(rng, 68.5, 36.5, 3.2, 2.0, -20, 60, 0.54))
    chunks.append(_blob(rng, 39.5, 20.5, 2.8, 1.6, 8, 32, 0.50))

    xs = np.concatenate([c[0] for c in chunks])
    ys = np.concatenate([c[1] for c in chunks])
    lbls = np.concatenate([c[2] for c in chunks])

    # 裁剪至坐标框安全区，保留极干净留白
    keep = (xs > 2.2) & (xs < 93.0) & (ys > 0.8) & (ys < 90.0)
    xs, ys, lbls = xs[keep], ys[keep], lbls[keep]

    # 完全打乱绘制顺序，避免单一颜色系统性遮盖另一颜色
    order = rng.permutation(len(xs))
    return xs[order], ys[order], lbls[order]


def build_figure(out_png: Path):
    color_a, color_b = _resolve_colors()
    xs, ys, lbls = _generate_manifold_data()

    # 原图宽高比 872x891 ≈ 0.979，微调画布与边距使导出图精确匹配原图纵横比
    fig, ax = plt.subplots(figsize=(6.35, 6.82), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # 精确控制主坐标区位置，留足左侧标签/顶部子图号与底部标签呼吸空间
    fig.subplots_adjust(left=0.162, right=0.955, bottom=0.125, top=0.880)

    # ---- 绘制流形散点 ----
    point_colors = np.where(lbls == 0, color_a, color_b)
    ax.scatter(
        xs, ys,
        c=point_colors,
        s=4.4,
        alpha=0.94,
        linewidths=0.0,
        edgecolors="none",
        rasterized=False,
        zorder=2,
    )

    # ---- 绘制 3 条标志性虚线聚簇包络轮廓 ----
    contour_4 = [
        (3.6, 36.2), (8.2, 46.8), (16.8, 54.4),
        (25.2, 57.6), (29.2, 54.0), (24.5, 45.2),
        (16.2, 37.8), (8.0, 34.4),
    ]
    contour_8 = [
        (21.6, 67.2), (24.0, 75.8), (30.5, 79.4),
        (37.4, 76.0), (39.6, 68.5), (36.8, 61.2),
        (30.2, 57.6), (23.6, 60.4),
    ]
    contour_3 = [
        (41.2, 55.2), (43.8, 66.2), (47.8, 75.2),
        (54.2, 79.0), (61.2, 74.2), (65.4, 65.5),
        (72.5, 58.6), (81.4, 52.2), (83.0, 47.6),
        (74.8, 45.4), (62.5, 45.2), (49.8, 46.8),
        (41.6, 50.5),
    ]

    for ctrl in (contour_4, contour_8, contour_3):
        cx, cy = _smooth_closed_contour(ctrl, n_eval=260)
        ax.plot(
            cx, cy,
            color="#111111",
            linewidth=2.25,
            linestyle=(0, (3.0, 2.0)),
            dash_capstyle="round",
            solid_capstyle="round",
            zorder=4,
        )

    # ---- 聚簇编号标注（粗黑高对比，位置与原图 1:1 呼应且零重叠）----
    label_specs = [
        (29.0, 86.2, "9"),
        (15.2, 70.6, "8"),
        (3.4, 58.8, "4"),
        (73.2, 69.8, "3"),
        (13.0, 22.4, "0/5"),
        (64.8, 28.8, "2"),
        (96.0, 34.8, "1"),
        (57.8, 6.2, "6/7"),
    ]
    for lx, ly, txt in label_specs:
        ax.text(
            lx, ly, txt,
            fontsize=20.0,
            fontweight="bold",
            color="#0E0E0E",
            ha="center",
            va="center",
            zorder=6,
        )

    # ---- 坐标轴外观：L 形纯黑轴线，无刻度线与刻度数字 ----
    ax.set_xlim(-1.0, 102.0)
    ax.set_ylim(-0.5, 97.5)
    ax.set_xticks([])
    ax.set_yticks([])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_linewidth(2.35)
    ax.spines["bottom"].set_linewidth(2.35)

    # ---- 轴标题（精准中文化脱敏）----
    ax.set_xlabel("流形维度 1 (UMAP_1)", fontsize=20.5, color="#111111", labelpad=13)
    ax.set_ylabel("流形维度 2 (UMAP_2)", fontsize=20.5, color="#111111", labelpad=12)

    # ---- 右上角无框图例（大圆点，与原图 1:1 构图）----
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=color_a,
               markeredgewidth=0, markersize=16.2, label="基准状态"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=color_b,
               markeredgewidth=0, markersize=16.2, label="扰动状态"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper right",
        bbox_to_anchor=(0.995, 0.985),
        frameon=False,
        fontsize=19.2,
        handletextpad=0.34,
        labelspacing=0.55,
        borderaxespad=0.25,
    )

    # ---- 左上角子图标号 K（保持原图 Cell 排版气质）----
    fig.text(
        0.048, 0.935, "K",
        fontsize=26.5,
        fontweight="bold",
        color="#0A0A0A",
        ha="left",
        va="top",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
