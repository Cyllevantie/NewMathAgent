import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_data():
    y_labels = [
        "主干响应A1", "通路增益B1", "稳态偏移A2", "阻尼系数M2", "谐振峰值T2",
        "耦合强度I1", "边界反射R1", "结构刚度C1", "结构刚度C2", "传输负荷S2",
        "流量阈值S7", "驱动幅值D1", "相位锁定F5", "调制深度G5", "阶跃响应P4",
        "衰减因子R2", "频带能量K1", "梯度斜率L2", "同步指数X6", "局域偏差S9",
        "通量密度S3", "交换速率S6", "敏度因子N1", "余弦相关R4", "扩散特征A9",
        "扩散特征A0", "漂移速率V1", "映射权重M1", "脉冲密度X1", "基准模量G1",
        "瞬态响应N5", "阻抗特征T1", "通透指数Q4",
    ]
    x_labels = [
        "主干通道簇 I", "分支通道簇 II", "微网通道簇 III", "汇流通道簇 IV", "回流通道簇 V",
        "基质支撑簇", "输运调节簇",
        "主干驱动簇", "分支驱动簇", "回流驱动簇",
        "外层边界簇", "屏障隔离簇", "内层隔离簇", "表层过渡簇", "深层缓冲簇",
        "边缘监测簇", "核心巡检簇",
        "编码模块", "计算节点", "预备簇群", "辅助稳态簇",
    ]

    # Top annotation bar: (start_col, span, default_hex_color)
    group_specs = [
        (0, 5, "#1B7BB7"),
        (5, 2, "#D86828"),
        (7, 3, "#7B7776"),
        (10, 5, "#1A8163"),
        (15, 2, "#BA872C"),
        (17, 1, "#D486B0"),
        (18, 1, "#E8AA19"),
        (19, 1, "#F5E643"),
        (20, 1, "#78BDE7"),
    ]

    n_rows, n_cols = 33, 21
    # Sparse baseline matrix: small low-value dots across grid
    rng = np.random.default_rng(347)
    size_mat = rng.uniform(0.03, 0.08, size=(n_rows, n_cols))
    val_mat = rng.uniform(0.04, 0.22, size=(n_rows, n_cols))

    def set_dots(row, entries):
        for col, sz, val in entries:
            size_mat[row, col] = sz
            val_mat[row, col] = val

    # 33 rows faithfully mirroring reference dot matrix distribution (size in [0,1], color val in [0,1])
    set_dots(0,  [(0, 0.72, 1.00), (1, 0.22, 0.72), (10, 0.14, 0.28), (11, 0.15, 0.30)])
    set_dots(1,  [(0, 0.48, 0.96), (1, 0.19, 0.62)])
    set_dots(2,  [(0, 0.44, 0.80), (1, 0.46, 0.98), (2, 0.30, 0.68), (3, 0.18, 0.56), (10, 0.44, 0.76), (11, 0.16, 0.34)])
    set_dots(3,  [(1, 0.28, 0.80), (2, 0.42, 0.98), (3, 0.24, 0.72), (4, 0.34, 0.66), (15, 0.26, 0.44), (16, 0.17, 0.36)])
    set_dots(4,  [(1, 0.14, 0.32), (2, 0.30, 0.68), (3, 0.84, 0.96), (4, 1.00, 1.00), (11, 0.32, 0.38),
                  (12, 0.18, 0.34), (13, 0.22, 0.38), (14, 0.26, 0.42), (17, 0.34, 0.44), (18, 0.14, 0.28),
                  (19, 0.34, 0.40), (20, 0.26, 0.42)])
    set_dots(5,  [(3, 0.40, 0.88), (4, 0.72, 1.00), (5, 0.22, 0.70), (6, 0.28, 0.60), (7, 0.24, 0.50),
                  (8, 0.28, 0.46), (9, 0.32, 0.48), (10, 0.28, 0.32), (11, 0.28, 0.32), (12, 0.42, 0.56),
                  (13, 0.38, 0.46), (14, 0.40, 0.48), (15, 0.30, 0.42), (17, 0.16, 0.30)])
    set_dots(6,  [(3, 0.28, 0.80), (4, 0.78, 1.00)])
    set_dots(7,  [(0, 0.34, 0.26), (1, 0.18, 0.24), (2, 0.18, 0.22), (3, 0.18, 0.24), (4, 0.26, 0.32),
                  (5, 0.66, 1.00), (6, 0.36, 0.62), (7, 0.86, 0.68), (8, 0.76, 0.66), (9, 0.96, 0.78),
                  (10, 0.16, 0.26), (11, 0.24, 0.26), (12, 0.42, 0.28), (13, 0.40, 0.38), (14, 0.44, 0.40)])
    set_dots(8,  [(0, 0.34, 0.34), (1, 0.24, 0.28), (2, 0.22, 0.26), (3, 0.24, 0.25), (4, 0.36, 0.42),
                  (5, 0.68, 1.00), (6, 0.48, 0.68), (7, 0.88, 0.65), (8, 0.82, 0.62), (9, 0.94, 0.78),
                  (10, 0.22, 0.24), (11, 0.24, 0.28), (12, 0.54, 0.44), (13, 0.58, 0.48), (14, 0.52, 0.45),
                  (17, 0.24, 0.16), (20, 0.20, 0.20)])
    set_dots(9,  [(0, 0.24, 0.16), (1, 0.18, 0.14), (2, 0.20, 0.16), (3, 0.22, 0.18), (4, 0.34, 0.34),
                  (5, 0.34, 0.56), (6, 0.64, 0.84), (7, 0.50, 0.22), (8, 0.50, 0.22), (9, 0.48, 0.30),
                  (10, 0.72, 0.60), (11, 0.74, 0.55), (12, 0.84, 0.68), (13, 0.76, 0.68), (14, 0.86, 0.78),
                  (15, 0.32, 0.10), (16, 0.22, 0.08), (17, 0.46, 0.14), (18, 0.32, 0.22), (19, 0.34, 0.24),
                  (20, 0.38, 0.28)])
    set_dots(10, [(4, 0.20, 0.48), (5, 0.22, 0.62), (6, 0.48, 1.00), (11, 0.16, 0.36), (12, 0.18, 0.38),
                  (13, 0.16, 0.34), (14, 0.16, 0.34), (19, 0.16, 0.34), (20, 0.16, 0.36)])
    set_dots(11, [(7, 0.88, 1.00), (8, 0.48, 0.78), (9, 0.28, 0.64)])
    set_dots(12, [(8, 0.22, 1.00)])
    set_dots(13, [(7, 0.72, 0.52), (8, 0.74, 0.56), (9, 0.98, 1.00), (10, 0.74, 0.76), (11, 0.22, 0.28),
                  (12, 0.22, 0.38), (13, 0.60, 0.66), (14, 0.42, 0.52), (15, 0.22, 0.38), (17, 0.18, 0.28),
                  (19, 0.18, 0.28), (20, 0.18, 0.30)])
    set_dots(14, [(9, 0.48, 1.00), (10, 0.20, 0.42), (13, 0.18, 0.40), (14, 0.18, 0.42)])
    set_dots(15, [(10, 0.60, 1.00), (11, 0.22, 0.48), (12, 0.18, 0.44), (13, 0.20, 0.56)])
    set_dots(16, [(7, 0.62, 0.36), (8, 0.46, 0.28), (9, 0.66, 0.48), (10, 1.00, 1.00), (11, 0.36, 0.44),
                  (12, 0.20, 0.36), (15, 0.36, 0.36), (16, 0.52, 0.44), (17, 0.62, 0.54), (18, 0.36, 0.32),
                  (19, 0.94, 0.68), (20, 0.74, 0.64)])
    set_dots(17, [(0, 0.22, 0.22), (8, 0.20, 0.28), (9, 0.64, 0.76), (10, 0.94, 1.00), (11, 0.30, 0.32),
                  (12, 0.20, 0.28), (13, 0.22, 0.30), (16, 0.20, 0.34), (17, 0.42, 0.54), (18, 0.22, 0.30),
                  (19, 0.32, 0.44), (20, 0.18, 0.34)])
    set_dots(18, [(0, 0.42, 0.46), (1, 0.30, 0.52), (2, 0.40, 0.58), (3, 0.44, 0.62), (4, 0.48, 0.52),
                  (10, 0.48, 0.80), (11, 0.92, 1.00), (16, 0.18, 0.34), (17, 0.28, 0.32), (18, 0.20, 0.30),
                  (19, 0.34, 0.38), (20, 0.24, 0.40)])
    set_dots(19, [(10, 0.18, 0.38), (11, 0.44, 1.00)])
    set_dots(20, [(10, 0.20, 0.34), (11, 0.38, 0.56), (12, 0.50, 1.00), (17, 0.34, 0.50), (18, 0.26, 0.62),
                  (19, 0.22, 0.32), (20, 0.32, 0.64)])
    set_dots(21, [(11, 0.20, 0.46), (12, 0.44, 1.00), (17, 0.18, 0.46)])
    set_dots(22, [(13, 0.28, 1.00)])
    set_dots(23, [(11, 0.26, 0.64), (12, 0.22, 0.60), (13, 0.52, 1.00), (14, 0.18, 0.38)])
    set_dots(24, [(5, 0.18, 0.44), (6, 0.34, 0.52), (11, 0.46, 0.48), (12, 0.80, 0.78), (13, 0.82, 0.84),
                  (14, 0.96, 1.00)])
    set_dots(25, [(11, 0.30, 0.44), (12, 0.48, 0.66), (13, 0.76, 0.88), (14, 0.98, 1.00), (17, 0.24, 0.22)])
    set_dots(26, [(15, 0.68, 1.00), (16, 0.32, 0.76), (20, 0.18, 0.38)])
    set_dots(27, [(15, 0.86, 1.00), (16, 0.46, 0.82)])
    set_dots(28, [(15, 0.22, 0.48), (16, 0.80, 1.00)])
    set_dots(29, [(11, 0.18, 0.38), (12, 0.18, 0.38), (13, 0.18, 0.44), (14, 0.20, 0.48), (17, 0.72, 1.00),
                  (18, 0.18, 0.46), (19, 0.50, 0.96), (20, 0.20, 0.48)])
    set_dots(30, [(17, 0.20, 0.48), (18, 0.72, 1.00), (19, 0.20, 0.46)])
    set_dots(31, [(17, 0.46, 0.58), (18, 0.22, 0.42), (19, 1.00, 1.00), (20, 0.20, 0.46)])
    set_dots(32, [(17, 0.18, 0.46), (19, 0.20, 0.38), (20, 0.72, 1.00)])

    return y_labels, x_labels, group_specs, size_mat, val_mat


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    y_labels, x_labels, group_specs, size_mat, val_mat = _build_data()

    # Palette & colormap hook for theme recolor verification
    use_custom_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_custom_pal:
        pal = get_palette("auto")
        group_colors = [pal[i % len(pal)] for i in range(len(group_specs))]
    else:
        group_colors = [spec[2] for spec in group_specs]

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = plt.get_cmap("viridis")

    # Reference dimensions: 1218 x 2112 (ar = 0.577)
    fig = plt.figure(figsize=(6.09, 10.56), dpi=240, facecolor="#FFFFFF")

    # Main matrix axes matching reference bbox
    ax_left, ax_bottom, ax_width, ax_height = 0.289, 0.220, 0.647, 0.701
    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("#FFFFFF")

    n_rows, n_cols = size_mat.shape
    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))
    # Area scaled quadratically with normalized diameter; max diameter ~ 0.98 * col width (no overlap)
    max_area = 138.0
    areas = np.maximum((size_mat.ravel() ** 2) * max_area, 0.9)
    vals = np.clip(val_mat.ravel(), 0.0, 1.0)

    # Crisp thin dark edges around dots, matching Cell dot-plot style
    ax.scatter(
        xs.ravel(),
        ys.ravel(),
        s=areas,
        c=vals,
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        edgecolors="#222222",
        linewidths=0.40,
        zorder=3,
        clip_on=False,
    )

    ax.set_xlim(-0.55, n_cols - 0.45)
    ax.set_ylim(n_rows - 0.45, -0.55)
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(x_labels, rotation=90, ha="center", va="top", fontsize=9.8, color="#111111")
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(y_labels, fontsize=9.5, color="#111111")
    ax.tick_params(axis="x", length=3.5, width=0.9, pad=3.5, color="#222222")
    ax.tick_params(axis="y", length=3.5, width=0.9, pad=3.5, color="#222222")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#111111")

    # Top group-type color strip axes
    bar_gap = 0.007
    bar_height = 0.016
    ax_bar = fig.add_axes([ax_left, ax_bottom + ax_height + bar_gap, ax_width, bar_height])
    ax_bar.set_xlim(-0.55, n_cols - 0.45)
    ax_bar.set_ylim(0, 1)
    ax_bar.axis("off")

    for (start, span, _), color in zip(group_specs, group_colors):
        rect = Rectangle(
            (start - 0.55, 0.0),
            span if start + span < n_cols else span + 0.10,
            1.0,
            facecolor=color,
            edgecolor="#111111",
            linewidth=0.75,
        )
        # Adjust first rectangle width to meet xlim cleanly
        if start == 0:
            rect.set_width(span + 0.05)
        elif start + span == n_cols:
            rect.set_x(start - 0.50)
            rect.set_width(span + 0.05)
        else:
            rect.set_x(start - 0.50)
            rect.set_width(span)
        ax_bar.add_patch(rect)

    # Outer crisp border around the bar
    ax_bar.add_patch(
        Rectangle((-0.55, 0.0), n_cols + 0.10, 1.0, facecolor="none", edgecolor="#111111", linewidth=0.85, zorder=5)
    )

    # Label next to top bar & panel tag F
    fig.text(
        ax_left - 0.014,
        ax_bottom + ax_height + bar_gap + bar_height * 0.5,
        "簇群类别",
        ha="right",
        va="center",
        fontsize=10.5,
        color="#111111",
    )
    fig.text(0.068, 0.938, "F", ha="left", va="center", fontsize=20, fontweight="bold", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
