import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colormap():
    cmap_env = os.environ.get("NMA_FIG_CMAP")
    pal_env = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")

    if cmap_env:
        try:
            return plt.get_cmap(cmap_env)
        except Exception:
            if get_colormap is not None:
                return get_colormap(cmap_env)

    if pal_env and get_palette is not None:
        pal = get_palette("auto")
        if isinstance(pal, (list, tuple)) and len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_custom_seq", ["#F7F8FA", pal[1], pal[0], pal[2]], N=256)

    # Exact Nature Food YlGnBu palette sampled from original figure
    stops = [
        (0.00, "#FFFFD9"),
        (0.10, "#F2F6C4"),
        (0.22, "#D2EAB4"),
        (0.36, "#80CEBB"),
        (0.48, "#47B5C2"),
        (0.60, "#2292BE"),
        (0.73, "#245FA8"),
        (0.87, "#223A85"),
        (1.00, "#081D58"),
    ]
    return LinearSegmentedColormap.from_list("nat_food_ylgnbu", stops, N=256)


def build_synthetic_matrix():
    """Generate a 33x11 desensitized multi-region benchmark matrix preserving the exact visual distribution."""
    base_mean = np.array([
        [1.4, 22.8, 0.3, 2.7, 2.6, 3.0, 6.6, 0.7, 2.0, 0.8, 1.4],
        [1.0, 15.7, 4.6, 1.0, 5.9, 5.2, 3.8, 1.1, 5.6, 1.2, 5.3],
        [1.3, 14.7, 1.1, 3.8, 1.8, 1.2, 2.2, 0.2, 0.3, 0.9, 1.4],
        [1.0, 4.0, 2.6, 1.4, 1.1, 3.0, 2.2, 0.1, 0.3, 0.0, 1.7],
        [0.7, 3.6, 2.5, 0.3, 1.0, 2.1, 4.0, 1.9, 0.5, 0.4, 1.1],
        [1.1, 11.1, 5.2, 0.7, 2.8, 1.9, 0.6, 3.1, 8.6, 1.9, 5.8],
        [1.2, 1.6, 1.3, 0.4, 0.6, 0.5, 0.8, 0.6, 0.7, 0.2, 1.5],
        [3.2, 2.4, 4.1, 4.7, 3.8, 23.1, 10.9, 5.3, 5.7, 12.7, 6.5],
        [11.6, 0.2, 3.9, 1.7, 2.1, 2.3, 1.5, 3.5, 1.4, 3.3, 10.3],
        [1.6, 0.3, 1.9, 0.1, 0.6, 1.5, 0.2, 0.5, 0.4, 0.7, 0.6],
        [5.7, 1.0, 5.5, 0.6, 2.4, 4.1, 1.0, 2.7, 2.1, 1.1, 5.9],
        [0.6, 1.5, 1.0, 0.3, 0.1, 0.0, 0.6, 0.3, 0.0, 0.0, 1.7],
        [2.9, 18.0, 11.3, 1.0, 0.2, 15.5, 2.4, 5.0, 3.7, 0.3, 2.2],
        [1.7, 4.8, 6.5, 0.2, 0.6, 8.1, 2.5, 4.8, 1.7, 6.1, 10.5],
        [0.8, 2.2, 3.6, 0.1, 0.0, 5.0, 0.4, 0.3, 0.0, 0.1, 0.3],
        [4.1, 0.7, 20.3, 0.6, 0.2, 0.6, 0.4, 3.8, 9.7, 0.5, 6.7],
        [4.9, 7.6, 4.8, 2.4, 8.6, 8.5, 5.9, 7.3, 7.2, 23.0, 8.4],
        [0.7, 0.9, 1.1, 0.4, 1.2, 0.9, 0.4, 0.7, 1.0, 1.6, 1.3],
        [14.1, 11.5, 14.0, 7.0, 10.4, 6.4, 8.7, 12.4, 8.0, 6.3, 12.3],
        [15.8, 12.3, 18.1, 6.4, 11.7, 11.1, 12.4, 16.7, 12.9, 8.5, 16.4],
        [12.8, 12.2, 9.3, 3.8, 14.4, 9.1, 4.7, 15.8, 16.8, 16.8, 15.1],
        [24.5, 26.2, 24.9, 10.5, 25.4, 18.2, 18.6, 28.0, 24.7, 33.1, 29.8],
        [17.6, 26.3, 32.9, 10.1, 23.6, 19.6, 16.7, 16.6, 25.5, 8.3, 34.0],
        [7.2, 17.7, 20.3, 6.6, 13.8, 15.4, 8.5, 13.2, 16.1, 6.4, 15.1],
        [11.3, 0.2, 58.9, 0.1, 0.1, 0.4, 0.2, 6.2, 0.0, 0.6, 9.4],
        [0.1, 4.0, 0.6, 0.3, 0.1, 0.4, 0.3, 0.0, 0.2, 0.0, 0.5],
        [0.1, 3.8, 0.8, 0.2, 0.1, 0.9, 0.2, 0.1, 1.2, 0.0, 0.6],
        [0.5, 3.0, 2.6, 0.2, 0.3, 1.9, 0.2, 0.2, 0.3, 0.0, 1.0],
        [0.3, 2.5, 1.7, 0.2, 0.8, 7.1, 0.8, 0.1, 0.4, 0.0, 0.9],
        [0.2, 9.4, 1.8, 0.5, 0.3, 0.4, 0.7, 0.4, 3.9, 0.1, 2.1],
        [0.0, 1.9, 0.1, 0.0, 0.0, 0.4, 0.1, 0.1, 0.0, 0.0, 0.3],
        [0.8, 1.2, 13.0, 0.1, 0.2, 0.4, 0.0, 0.5, 1.9, 0.9, 1.8],
        [0.1, 1.8, 0.7, 0.3, 0.0, 1.3, 0.0, 0.0, 0.2, 0.0, 0.3],
    ], dtype=np.float64)

    base_std = np.array([
        [0.2, 0.8, 0.2, 0.3, 0.2, 0.3, 0.6, 0.1, 0.5, 0.1, 0.1],
        [0.2, 0.7, 0.6, 0.2, 0.3, 0.4, 0.5, 0.1, 0.8, 0.2, 0.3],
        [0.2, 0.7, 0.3, 0.3, 0.2, 0.2, 0.4, 0.1, 0.2, 0.2, 0.1],
        [0.2, 0.4, 0.4, 0.2, 0.2, 0.3, 0.4, 0.1, 0.2, 0.0, 0.2],
        [0.1, 0.4, 0.4, 0.1, 0.1, 0.2, 0.5, 0.2, 0.2, 0.1, 0.1],
        [0.2, 0.6, 0.6, 0.1, 0.2, 0.2, 0.2, 0.2, 1.0, 0.2, 0.3],
        [0.2, 0.2, 0.3, 0.1, 0.1, 0.1, 0.2, 0.1, 0.3, 0.1, 0.2],
        [0.3, 0.3, 0.6, 0.4, 0.3, 0.7, 0.8, 0.3, 0.8, 0.5, 0.3],
        [0.5, 0.1, 0.5, 0.2, 0.2, 0.2, 0.3, 0.2, 0.4, 0.3, 0.4],
        [0.2, 0.1, 0.4, 0.0, 0.1, 0.2, 0.1, 0.1, 0.2, 0.1, 0.1],
        [0.4, 0.2, 0.6, 0.1, 0.2, 0.3, 0.3, 0.2, 0.5, 0.2, 0.3],
        [0.1, 0.2, 0.3, 0.1, 0.1, 0.0, 0.2, 0.1, 0.0, 0.0, 0.2],
        [0.3, 0.7, 0.9, 0.2, 0.1, 0.6, 0.4, 0.3, 0.6, 0.1, 0.2],
        [0.2, 0.4, 0.7, 0.1, 0.1, 0.4, 0.4, 0.3, 0.4, 0.4, 0.4],
        [0.1, 0.3, 0.5, 0.0, 0.0, 0.4, 0.1, 0.1, 0.0, 0.0, 0.1],
        [0.3, 0.2, 1.1, 0.1, 0.1, 0.1, 0.2, 0.3, 1.0, 0.1, 0.3],
        [0.3, 0.5, 0.6, 0.3, 0.4, 0.5, 0.6, 0.4, 0.9, 0.7, 0.3],
        [0.1, 0.2, 0.3, 0.1, 0.2, 0.2, 0.2, 0.1, 0.3, 0.2, 0.1],
        [0.5, 0.6, 1.0, 0.4, 0.5, 0.4, 0.7, 0.4, 0.9, 0.4, 0.4],
        [0.6, 0.6, 1.1, 0.4, 0.5, 0.5, 0.8, 0.5, 1.2, 0.5, 0.5],
        [0.5, 0.6, 0.8, 0.3, 0.5, 0.5, 0.5, 0.5, 1.3, 0.6, 0.5],
        [0.7, 0.8, 1.2, 0.5, 0.6, 0.6, 1.0, 0.6, 1.5, 0.8, 0.6],
        [0.6, 0.8, 1.3, 0.5, 0.6, 0.6, 0.9, 0.5, 1.5, 0.5, 0.6],
        [0.4, 0.7, 1.1, 0.4, 0.5, 0.6, 0.7, 0.5, 1.3, 0.4, 0.5],
        [0.5, 0.1, 1.4, 0.1, 0.0, 0.1, 0.1, 0.3, 0.1, 0.1, 0.4],
        [0.1, 0.4, 0.2, 0.1, 0.0, 0.1, 0.1, 0.0, 0.1, 0.0, 0.1],
        [0.0, 0.4, 0.3, 0.1, 0.0, 0.2, 0.1, 0.0, 0.4, 0.0, 0.1],
        [0.1, 0.3, 0.4, 0.1, 0.1, 0.2, 0.1, 0.1, 0.2, 0.0, 0.1],
        [0.1, 0.3, 0.4, 0.1, 0.1, 0.4, 0.2, 0.0, 0.2, 0.0, 0.1],
        [0.1, 0.6, 0.4, 0.1, 0.1, 0.1, 0.2, 0.1, 0.7, 0.1, 0.2],
        [0.0, 0.3, 0.1, 0.0, 0.0, 0.1, 0.1, 0.0, 0.0, 0.0, 0.1],
        [0.1, 0.2, 0.9, 0.1, 0.1, 0.1, 0.0, 0.1, 0.5, 0.2, 0.2],
        [0.1, 0.3, 0.2, 0.1, 0.0, 0.2, 0.0, 0.0, 0.1, 0.0, 0.1],
    ], dtype=np.float64)

    # Apply subtle deterministic noise so data is synthetic while preserving exact visual layout
    rng = np.random.default_rng(2026)
    jitter = np.where(base_mean > 0.3, rng.normal(0.0, 0.18, base_mean.shape), 0.0)
    mean_mat = np.clip(np.round(base_mean + jitter, 1), 0.0, 59.8)
    std_jitter = np.where(base_std > 0.1, rng.normal(0.0, 0.04, base_std.shape), 0.0)
    std_mat = np.clip(np.round(base_std + std_jitter, 1), 0.0, 2.0)
    return mean_mat, std_mat


def main():
    cmap = resolve_colormap()
    mean_mat, std_mat = build_synthetic_matrix()
    n_rows, n_cols = mean_mat.shape

    row_labels = [
        # 减量型 (12)
        "低能耗/节能约束",
        "零额外碳排",
        "无冗余负荷",
        "低峰值波动",
        "轻量化架构",
        "低延迟/低损耗",
        "低通信开销",
        "低资源占用",
        "低异常漂移",
        "低饱和拥塞",
        "低耦合风险",
        "低响应抖动",
        # 增强型 (4)
        "算力/存储强化",
        "高吞吐/高并发",
        "冗余容错增强",
        "高带宽/弹性扩展",
        # 原生型 (9)
        "全原生协议",
        "无外挂中间件",
        "无手工启发式调参",
        "无外部先验注入",
        "无静态缓存依赖",
        "零附加/零驻留",
        "纯开源架构",
        "端到端自适应",
        "全链路原生融合",
        # 功能型 (8)
        "智能决策与控制",
        "安全防护与鲁棒",
        "数据清洗与融合",
        "协同演化/迁移",
        "抗扰动稳定",
        "负载均衡与增益",
        "主干链路调度",
        "多维感知/状态监测",
    ]

    col_labels = [
        "核心城区",
        "工业园区",
        "科教新区",
        "商贸中心",
        "仓储物流",
        "交通枢纽",
        "能源基地",
        "综合港湾",
        "高新制造\n集聚区",
        "生态缓冲\n示范带",
        "边缘城镇",
    ]

    group_info = [
        ("减量型", 0, 11),
        ("增强型", 12, 15),
        ("原生型", 16, 24),
        ("功能型", 25, 32),
    ]
    divider_rows = [12, 16, 25]

    # Exact aspect ratio matching 1603 x 2111 (0.759)
    fig = plt.figure(figsize=(10.4, 13.7), dpi=240, facecolor="#FFFFFF")

    # Heatmap axes & tall right-side colorbar axes (clean separation for left group labels)
    ax = fig.add_axes([0.216, 0.112, 0.688, 0.868])
    cax = fig.add_axes([0.916, 0.112, 0.025, 0.868])

    im = ax.imshow(
        mean_mat,
        cmap=cmap,
        vmin=0.0,
        vmax=60.0,
        aspect="auto",
        interpolation="nearest",
    )

    # Subtle internal cell gridlines
    ax.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n_rows, 1), minor=True)
    ax.grid(which="minor", color="#D6DADF", linestyle="-", linewidth=0.45, zorder=2)
    ax.tick_params(which="minor", bottom=False, left=False, top=False, right=False)

    # Crisp outer border
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.85)

    # Solid dark horizontal group divider lines
    for r in divider_rows:
        ax.axhline(r - 0.5, color="#1A1A1A", linewidth=1.15, zorder=4)

    # Cell annotations (mean ± std) with automatic dark/light contrast
    norm = mpl.colors.Normalize(vmin=0.0, vmax=60.0)
    for i in range(n_rows):
        for j in range(n_cols):
            val = mean_mat[i, j]
            err = std_mat[i, j]
            rgba = cmap(norm(val))
            # Relative luminance check for crisp readability across any colormap (including viridis!)
            lum = 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]
            txt_color = "#FFFFFF" if lum < 0.42 else "#111111"
            ax.text(
                j, i,
                f"{val:.1f} ± {err:.1f}",
                ha="center", va="center",
                fontsize=6.85,
                color=txt_color,
                zorder=5,
            )

    # Major ticks & labels
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=10.6, color="#111111", linespacing=1.12)
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels, ha="right", va="center", fontsize=10.1, color="#111111")

    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.8, pad=5, colors="#222222")
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.8, pad=5, colors="#222222")

    # Left rotated group labels placed neatly in figure coordinates aligned to row centers
    fig.canvas.draw()
    ax_pos = ax.get_position()
    y_top = ax_pos.y1
    y_h = ax_pos.height

    for label, r_start, r_end in group_info:
        r_mid = 0.5 * (r_start + r_end) + 0.5
        y_fig = y_top - (r_mid / n_rows) * y_h
        fig.text(
            0.058, y_fig, label,
            rotation=90,
            ha="center", va="center",
            fontsize=11.6,
            color="#111111",
        )

    # Super-axis titles
    fig.text(
        0.024, y_top - 0.5 * y_h, "指标类型",
        rotation=90,
        ha="center", va="center",
        fontsize=12.6,
        color="#111111",
    )
    fig.text(
        ax_pos.x0 + 0.5 * ax_pos.width, 0.022, "系统分区类别",
        ha="center", va="center",
        fontsize=12.6,
        color="#111111",
    )

    # Tall vertical colorbar matching exact heatmap height
    cb = fig.colorbar(im, cax=cax, orientation="vertical")
    cb.set_ticks([0, 10, 20, 30, 40, 50, 60])
    cb.ax.tick_params(axis="y", direction="out", length=4.0, width=0.8, pad=4, labelsize=10.5, colors="#111111")
    cb.outline.set_edgecolor("#222222")
    cb.outline.set_linewidth(0.85)
    cb.set_label("指标满足占比 (%)", rotation=270, labelpad=19, fontsize=12.2, color="#111111")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
