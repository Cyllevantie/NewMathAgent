import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.collections import PolyCollection
from scipy.interpolate import make_interp_spline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (brown_col, peach_col, heatmap_cmap) supporting theme recolor env vars."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_dark = cmap(0.82)
        c_light = cmap(0.32)
        return c_dark, c_light, cmap

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c_dark = pal[0]
            c_light = pal[1]
        else:
            c_dark = pal[0]
            c_light = pal[0]
        r, g, b = to_rgb(c_dark)
        mid1 = (0.86 + 0.14 * r, 0.86 + 0.14 * g, 0.86 + 0.14 * b)
        mid2 = (0.50 + 0.50 * r, 0.50 + 0.50 * g, 0.50 + 0.50 * b)
        mid3 = (0.20 + 0.80 * r, 0.20 + 0.80 * g, 0.20 + 0.80 * b)
        cmap = LinearSegmentedColormap.from_list(
            "nma_recolor_heat",
            [(0.0, "#FFFFFF"), (0.25, mid1), (0.55, mid2), (0.80, mid3), (1.0, c_dark)],
        )
        return c_dark, c_light, cmap

    # Default faithful Nature colors
    c_dark = "#8F6F4B"
    c_light = "#F3CD9E"
    cmap = LinearSegmentedColormap.from_list(
        "nature_red_heat",
        [
            (0.00, "#FFFFFF"),
            (0.22, "#FDECE8"),
            (0.42, "#F9C5B9"),
            (0.65, "#F08C7B"),
            (0.85, "#E04A3F"),
            (1.00, "#D31D24"),
        ],
    )
    return c_dark, c_light, cmap


def _smooth_curve(x_pts, y_pts, n=240):
    x_arr = np.asarray(x_pts, dtype=float)
    y_arr = np.asarray(y_pts, dtype=float)
    xs = np.linspace(x_arr[0], x_arr[-1], n)
    spl = make_interp_spline(x_arr, y_arr, k=3)
    ys = np.clip(spl(xs), 0.0, 1.0)
    return xs, ys


def _build_curves():
    """Six trajectory pairs matching reference panel e."""
    return [
        {
            "label": "早期 (137)",
            "label_pos": (12.0, 0.78),
            "brown": (
                [0.0, 1.5, 3.0, 5.0, 7.5, 10.0, 13.0, 16.5, 20.0, 22.5],
                [0.85, 0.58, 0.39, 0.24, 0.16, 0.12, 0.10, 0.095, 0.09, 0.11],
            ),
            "peach": (
                [0.0, 1.5, 3.0, 4.5, 6.2, 8.0, 9.5],
                [0.85, 0.79, 0.76, 0.65, 0.52, 0.43, 0.39],
            ),
        },
        {
            "label": "早至成熟 (89)",
            "label_pos": (12.2, 0.16),
            "brown": (
                [0.0, 2.0, 4.5, 7.0, 9.5, 12.5, 15.5, 18.5, 21.0, 22.5],
                [0.67, 0.71, 0.78, 0.80, 0.74, 0.62, 0.48, 0.32, 0.19, 0.11],
            ),
            "peach": (
                [0.0, 1.5, 3.0, 4.5, 6.2, 8.0, 9.5],
                [0.67, 0.75, 0.81, 0.72, 0.57, 0.42, 0.34],
            ),
        },
        {
            "label": "通道A全域\n(125)",
            "label_pos": (11.5, 0.27),
            "brown": (
                [0.0, 1.5, 3.5, 6.0, 9.0, 12.5, 16.0, 19.5, 22.5],
                [0.76, 0.68, 0.64, 0.63, 0.61, 0.59, 0.56, 0.53, 0.54],
            ),
            "peach": (
                [0.0, 1.2, 2.6, 4.2, 5.8, 7.6, 9.5],
                [0.76, 0.40, 0.19, 0.09, 0.11, 0.15, 0.17],
            ),
        },
        {
            "label": "成至稳态 (129)",
            "label_pos": (12.4, 0.11),
            "brown": (
                [0.0, 2.0, 4.0, 6.0, 8.2, 10.5, 13.5, 16.5, 19.5, 22.5],
                [0.07, 0.24, 0.47, 0.72, 0.86, 0.83, 0.75, 0.68, 0.63, 0.61],
            ),
            "peach": (
                [0.0, 1.8, 3.6, 5.4, 7.2, 9.5],
                [0.07, 0.23, 0.37, 0.45, 0.46, 0.42],
            ),
        },
        {
            "label": "通道B后段\n(124)",
            "label_pos": (12.0, 0.33),
            "brown": (
                [0.0, 2.0, 4.5, 7.5, 11.0, 15.0, 19.0, 21.5, 22.5],
                [0.18, 0.11, 0.075, 0.07, 0.085, 0.11, 0.14, 0.17, 0.19],
            ),
            "peach": (
                [0.0, 1.5, 2.8, 3.9, 5.1, 6.5, 8.0, 9.5],
                [0.18, 0.37, 0.67, 0.83, 0.74, 0.62, 0.54, 0.59],
            ),
        },
        {
            "label": "稳态 (223)",
            "label_pos": (11.8, 0.78),
            "brown": (
                [0.0, 2.0, 4.5, 7.5, 11.0, 14.5, 17.5, 19.8, 21.4, 22.5],
                [0.16, 0.10, 0.085, 0.085, 0.08, 0.10, 0.16, 0.28, 0.45, 0.65],
            ),
            "peach": (
                [0.0, 1.5, 3.2, 5.0, 6.7, 8.2, 9.5],
                [0.16, 0.11, 0.12, 0.15, 0.23, 0.40, 0.70],
            ),
        },
    ]


def _build_heatmap_data():
    """24 x 6 matrix of -log[P] values matching reference panel f."""
    row_labels = [
        # 主控模块类 (11)
        "状态 A1",
        "状态 A2",
        "状态 A3",
        "状态 A4",
        "状态 A5",
        "周期波动",
        "基线评分",
        "综合得分",
        "耦合偏差",
        "重复反馈",
        "瞬态扰动",
        # 传输网络类 (7)
        "节点 B1",
        "多点阻滞",
        "谐波漂移",
        "相位同步",
        "局部峰值",
        "链路中断",
        "衰减 B7",
        # 外部工况类 (6)
        "负载累积",
        "稳态失衡",
        "容量余量",
        "响应滞后",
        "边界溢流",
        "内层振荡",
    ]
    col_labels = ["早期", "早至成熟", "通道A全域", "成至稳态", "通道B后段", "稳态"]

    data = np.array(
        [
            # 早期  早至成熟  通道A全域  成至稳态  通道B后段  稳态
            [0.95, 0.75, 3.05, 0.35, 0.20, 1.50],  # 0  状态 A1
            [1.95, 0.70, 1.15, 0.95, 0.50, 0.45],  # 1  状态 A2
            [0.95, 0.85, 0.55, 0.60, 0.95, 0.30],  # 2  状态 A3
            [0.90, 0.45, 0.70, 0.75, 0.35, 0.30],  # 3  状态 A4
            [0.45, 0.80, 0.95, 0.60, 0.70, 1.05],  # 4  状态 A5
            [0.80, 0.45, 0.30, 0.75, 0.45, 0.40],  # 5  周期波动
            [1.45, 0.45, 0.95, 0.30, 0.55, 0.45],  # 6  基线评分
            [1.00, 0.80, 0.70, 0.50, 0.55, 0.75],  # 7  综合得分
            [0.25, 0.70, 0.50, 0.15, 0.55, 0.40],  # 8  耦合偏差
            [0.30, 0.50, 0.35, 0.45, 1.25, 0.45],  # 9  重复反馈
            [0.15, 0.60, 0.45, 1.40, 1.05, 0.35],  # 10 瞬态扰动
            # --- divider 1 ---
            [0.40, 0.35, 1.35, 0.10, 0.25, 1.40],  # 11 节点 B1
            [0.10, 0.40, 0.20, 0.40, 0.20, 2.85],  # 12 多点阻滞
            [0.35, 0.40, 0.50, 0.95, 0.35, 0.20],  # 13 谐波漂移
            [0.55, 0.10, 0.65, 0.65, 0.45, 0.35],  # 14 相位同步
            [0.20, 1.25, 3.05, 0.40, 1.10, 0.15],  # 15 局部峰值
            [0.55, 0.40, 0.65, 0.55, 0.40, 0.55],  # 16 链路中断
            [0.40, 1.05, 0.50, 0.50, 0.50, 0.65],  # 17 衰减 B7
            # --- divider 2 ---
            [0.50, 0.10, 0.10, 0.20, 0.35, 0.25],  # 18 负载累积
            [0.50, 1.15, 1.05, 0.20, 0.30, 1.90],  # 19 稳态失衡
            [0.10, 0.25, 0.55, 0.15, 0.30, 0.20],  # 20 容量余量
            [0.15, 0.75, 0.40, 0.25, 0.35, 0.30],  # 21 响应滞后
            [0.80, 0.15, 0.25, 0.15, 0.15, 2.15],  # 22 边界溢流
            [1.00, 0.35, 0.80, 0.40, 0.35, 0.40],  # 23 内层振荡
        ],
        dtype=float,
    )

    symbols = {
        (0, 2): "#",
        (0, 5): "*",
        (1, 0): "*",
        (6, 0): "*",
        (9, 4): "*",
        (10, 3): "*",
        (11, 2): "*",
        (11, 5): "*",
        (12, 5): "#",
        (15, 1): "*",
        (15, 2): "#",
        (19, 5): "*",
        (22, 5): "*",
    }
    return row_labels, col_labels, data, symbols


def _draw_rotated_colorbar(fig, cmap, vmin=0.0, vmax=3.2):
    """Draw the 45-degree tilted colorbar legend matching bottom-left of panel f."""
    ax_cb = fig.add_axes([0.482, 0.062, 0.160, 0.160], frameon=False)
    ax_cb.set_xlim(-0.22, 1.24)
    ax_cb.set_ylim(-0.22, 1.24)
    ax_cb.set_aspect("equal")
    ax_cb.axis("off")

    # Bar rectangle in local coordinates before 45-deg rotation
    angle = np.deg2rad(45.0)
    cos_a, sin_a = np.cos(angle), np.sin(angle)
    cx, cy = 0.52, 0.53

    def rot(u, v):
        return cx + u * cos_a - v * sin_a, cy + u * sin_a + v * cos_a

    bar_len = 0.96
    bar_w = 0.22
    n_seg = 128
    us = np.linspace(-bar_len / 2.0, bar_len / 2.0, n_seg + 1)
    verts = []
    facecols = []
    for i in range(n_seg):
        u0, u1 = us[i], us[i + 1]
        p0 = rot(u0, -bar_w / 2.0)
        p1 = rot(u1, -bar_w / 2.0)
        p2 = rot(u1, bar_w / 2.0)
        p3 = rot(u0, bar_w / 2.0)
        verts.append([p0, p1, p2, p3])
        t = (i + 0.5) / n_seg
        facecols.append(cmap(t))

    coll = PolyCollection(verts, facecolors=facecols, edgecolors=facecols, linewidths=0.4)
    ax_cb.add_collection(coll)

    # White inward ticks at values 1 and 3 along both edges of the bar
    for val in (1.0, 3.0):
        frac = (val - vmin) / (vmax - vmin)
        u_t = -bar_len / 2.0 + frac * bar_len
        for v0, v1 in ((-bar_w / 2.0, -bar_w / 2.0 + 0.044), (bar_w / 2.0 - 0.044, bar_w / 2.0)):
            x0, y0 = rot(u_t, v0)
            x1, y1 = rot(u_t, v1)
            ax_cb.plot([x0, x1], [y0, y1], color="#FFFFFF", linewidth=1.3, solid_capstyle="butt")
        tx, ty = rot(u_t, -bar_w / 2.0 - 0.145)
        ax_cb.text(
            tx,
            ty,
            f"{int(val)}",
            ha="center",
            va="center",
            fontsize=11.5,
            color="#111111",
            rotation=45,
        )

    # Title label above-left of the bar
    lx, ly = rot(0.0, bar_w / 2.0 + 0.185)
    ax_cb.text(
        lx,
        ly,
        r"$-\log[P]$",
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
        rotation=45,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08941.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_dark, c_light, cmap = _resolve_colors()

    fig = plt.figure(figsize=(8.19, 10.34), facecolor="#FFFFFF")

    # ── Panel e: 6 stacked pseudotime trajectory panels ──
    curves = _build_curves()
    e_left = 0.128
    e_width = 0.275
    e_height = 0.109
    e_top = 0.928
    e_gap = 0.0265

    for idx, item in enumerate(curves):
        bottom = e_top - (idx + 1) * e_height - idx * e_gap
        ax = fig.add_axes([e_left, bottom, e_width, e_height])
        ax.set_facecolor("#FFFFFF")

        xb, yb = _smooth_curve(*item["brown"])
        xp, yp = _smooth_curve(*item["peach"])
        ax.plot(xb, yb, color=c_dark, linewidth=3.7, solid_capstyle="round", zorder=2)
        ax.plot(xp, yp, color=c_light, linewidth=3.7, solid_capstyle="round", zorder=3)

        ax.text(
            item["label_pos"][0],
            item["label_pos"][1],
            item["label"],
            ha="center",
            va="center",
            fontsize=11.3,
            color="#111111",
            linespacing=1.18,
            zorder=4,
        )

        ax.set_xlim(-0.8, 23.3)
        ax.set_ylim(-0.06, 1.06)
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["0", "1"], fontsize=12.0, color="#111111")
        ax.set_xticks([0, 5, 10, 15, 20])
        if idx == len(curves) - 1:
            ax.set_xticklabels(["0", "5", "10", "", "20"], fontsize=12.0, color="#111111")
            ax.set_xlabel("拟时序", fontsize=13.2, labelpad=6, color="#111111")
        else:
            ax.set_xticklabels([])

        ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.0, color="#111111", pad=4)
        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_visible(True)
            ax.spines[sp].set_linewidth(1.0)
            ax.spines[sp].set_color("#111111")

    # Shared vertical y-axis label for panel e
    e_mid_y = e_top - 3.0 * e_height - 2.5 * e_gap
    fig.text(
        0.056,
        e_mid_y,
        "归一化响应值",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.0,
        color="#111111",
    )

    # ── Panel f: 24 x 6 heatmap ──
    row_labels, col_labels, data, symbols = _build_heatmap_data()
    vmin, vmax = 0.0, 3.2
    ax_h = fig.add_axes([0.662, 0.200, 0.252, 0.736])
    ax_h.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto", interpolation="nearest")

    n_rows, n_cols = data.shape
    ax_h.set_yticks(np.arange(n_rows))
    ax_h.set_yticklabels(row_labels, fontsize=11.4, color="#111111")
    ax_h.set_xticks(np.arange(n_cols))
    ax_h.set_xticklabels(
        col_labels,
        rotation=90,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=11.2,
        color="#111111",
    )
    ax_h.tick_params(axis="y", direction="out", length=5.5, width=1.0, color="#111111", pad=5)
    ax_h.tick_params(axis="x", direction="out", length=5.5, width=1.0, color="#111111", pad=5)

    # Visible left and bottom spines only
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(1.0)
    ax_h.spines["left"].set_color("#111111")
    ax_h.spines["bottom"].set_linewidth(1.0)
    ax_h.spines["bottom"].set_color("#111111")

    # Thick black horizontal category separators after row 10 and row 17
    for sep_y in (10.5, 17.5):
        ax_h.axhline(sep_y, color="#1A1A1A", linewidth=3.1, zorder=5)

    # Significance symbols inside cells (* and #)
    for (r, c), sym in symbols.items():
        if sym == "#":
            ax_h.text(c, r + 0.03, "#", ha="center", va="center", fontsize=14.0, color="#111111", zorder=6)
        else:
            ax_h.text(c, r + 0.08, "*", ha="center", va="center", fontsize=15.0, color="#111111", zorder=6)

    # Right-side vertical group labels
    groups = [
        ("主控模块类", 0, 10),
        ("传输网络类", 11, 17),
        ("外部工况类", 18, 23),
    ]
    for name, r0, r1 in groups:
        rc = 0.5 * (r0 + r1)
        ax_h.text(
            n_cols - 0.12,
            rc,
            name,
            rotation=90,
            ha="left",
            va="center",
            fontsize=11.8,
            color="#111111",
            clip_on=False,
        )

    # Tilted 45-degree colorbar legend
    _draw_rotated_colorbar(fig, cmap, vmin=vmin, vmax=vmax)

    # ── Panel letters e and f ──
    fig.text(0.048, 0.953, "e", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.428, 0.953, "f", fontsize=21, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
