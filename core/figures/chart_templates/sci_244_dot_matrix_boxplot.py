import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    return mcolors.to_rgb(h)


def _expand_palette(base_colors, n):
    """Expand a discrete palette to n visually distinct colors."""
    if len(base_colors) >= n:
        return list(base_colors[:n])
    # Interpolate through base colors smoothly while keeping distinctiveness
    out = []
    rgb_list = [mcolors.to_rgb(c) for c in base_colors]
    for i in range(n):
        if i < len(rgb_list):
            out.append(mcolors.to_hex(rgb_list[i]))
        else:
            pos = (i / max(1, n - 1)) * (len(rgb_list) - 1)
            j = int(pos)
            k = min(j + 1, len(rgb_list) - 1)
            t = pos - j
            c = tuple(rgb_list[j][ch] * (1 - t) + rgb_list[k][ch] * t for ch in range(3))
            # Slightly shift brightness so adjacent expanded colors stay distinct
            hsv = mcolors.rgb_to_hsv(c)
            hsv[2] = np.clip(hsv[2] * (0.85 if i % 2 else 1.05), 0.25, 0.95)
            out.append(mcolors.to_hex(mcolors.hsv_to_rgb(hsv)))
    return out


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Check theme recolor hooks
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Desensitized Chinese labels (12 rows, top -> bottom)
    row_labels = [
        "兴奋态主干簇",
        "抑制态调节簇",
        "投射型关联簇",
        "反馈型校准簇",
        "门控型缓冲簇",
        "中继型枢纽簇",
        "前驱态待定簇",
        "封装型绝缘簇",
        "支撑型稳定簇",
        "巡检型响应簇",
        "输运型通道簇",
        "边界型隔离簇",
    ]

    # Desensitized Chinese metric labels (31 columns, left -> right)
    col_labels = [
        "通道A1", "通道A2", "频段P1", "增益G1", "增益G2", "衰减D1", "衰减D2",
        "电容C1", "谐波H1", "包络E1", "时延T1", "耦合S1", "阻抗K1", "阻尼R1",
        "相位P2", "电压V1", "幅值M1", "模量M2", "隔离L1", "通量F1", "波动W1",
        "稳态B1", "校验Q1", "反馈Q2", "裕度N1", "余量N2", "载波Z1", "功耗U1",
        "漂移Y1", "偏差Y2", "基准J1",
    ]

    n_rows = len(row_labels)
    n_cols = len(col_labels)

    # Default background small dots (very tiny pinpoint specks matching Cell reference)
    rng = np.random.default_rng(244)
    frac = rng.uniform(0.25, 0.95, size=(n_rows, n_cols))
    expr = rng.uniform(0.0, 0.08, size=(n_rows, n_cols))

    # Specific prominent dots faithfully matching the reference panel (row, col, frac%, expr 0..2)
    dot_overrides = {
        0: [
            (0, 44.0, 1.20), (1, 9.0, 0.12), (2, 42.0, 1.98), (9, 15.5, 0.68),
            (10, 10.5, 0.25), (11, 49.0, 1.98), (14, 11.5, 0.68), (16, 18.5, 0.52),
            (18, 7.5, 0.14), (19, 24.5, 0.83),
        ],
        1: [
            (3, 78.0, 1.98), (4, 77.0, 1.98), (11, 20.5, 1.38), (12, 12.5, 0.54),
            (13, 10.5, 0.18), (14, 35.5, 1.46), (16, 12.0, 0.32), (19, 17.5, 0.59),
        ],
        2: [
            (3, 38.0, 0.82), (4, 92.0, 1.98), (6, 49.0, 1.54), (7, 74.0, 1.98),
            (8, 13.0, 0.22), (10, 10.5, 0.18), (11, 76.0, 1.98), (16, 17.0, 0.42),
            (18, 8.5, 0.15), (19, 17.0, 0.51), (26, 25.0, 0.51),
        ],
        3: [
            (0, 9.5, 0.12), (8, 82.0, 1.42), (9, 92.0, 1.68), (10, 77.0, 1.42),
        ],
        4: [
            (3, 94.0, 1.98), (4, 96.0, 1.98), (10, 44.0, 0.78), (11, 96.0, 1.98),
            (12, 98.0, 1.98), (13, 81.0, 1.46), (15, 70.0, 1.91),
        ],
        5: [
            (1, 31.0, 1.67), (2, 22.0, 1.52), (3, 20.0, 1.65), (4, 25.0, 1.92),
            (8, 26.0, 0.77), (9, 16.5, 0.72), (10, 34.0, 1.96), (11, 59.0, 1.98),
            (14, 75.0, 1.98), (16, 30.0, 1.35), (18, 21.0, 0.35), (19, 36.0, 1.27),
            (20, 9.5, 0.32), (26, 20.0, 0.38),
        ],
        6: [
            (2, 9.0, 0.20), (9, 19.5, 0.34), (11, 39.0, 0.99), (14, 97.0, 1.98),
            (15, 95.0, 1.98), (19, 43.0, 1.20), (20, 11.0, 0.20),
        ],
        7: [
            (16, 97.0, 1.98), (17, 68.0, 0.68), (18, 60.0, 1.60),
        ],
        8: [
            (16, 17.0, 0.46), (19, 98.0, 1.98), (20, 74.0, 1.48), (21, 71.0, 1.98),
            (25, 8.0, 0.13),
        ],
        9: [
            (16, 29.0, 0.59), (22, 62.0, 1.27), (23, 74.0, 1.64), (24, 46.0, 0.75),
        ],
        10: [
            (16, 15.0, 0.44), (19, 10.0, 0.38), (20, 10.0, 0.25), (25, 43.0, 1.35),
            (26, 54.0, 1.62), (27, 59.0, 1.98),
        ],
        11: [
            (7, 15.5, 0.62), (16, 16.0, 1.62), (18, 8.0, 0.20), (19, 20.0, 1.66),
            (20, 19.0, 0.71), (21, 10.5, 0.30), (25, 21.0, 0.45), (28, 75.0, 1.98),
            (29, 70.0, 1.98), (30, 21.0, 0.15),
        ],
    }

    for r, items in dot_overrides.items():
        for c, f_val, e_val in items:
            frac[r, c] = f_val
            expr[r, c] = e_val

    # Middle panel bar values (top -> bottom)
    bar_vals = np.array([29.9, 25.9, 18.0, 10.0, 12.9, 39.0, 13.9, 14.1, 16.0, 14.1, 19.9, 25.1])

    default_bar_colors = [
        "#488F8A", "#576B9D", "#613D85", "#4F7D95", "#533885", "#77B5AA",
        "#EBB474", "#E99976", "#C54456", "#AB4922", "#C45D8C", "#E16946",
    ]
    default_scatter_colors = [
        "#E08A96", "#E99A58", "#CDAD58", "#BAB96A", "#7EA167", "#6FB793",
        "#CCCCCC", "#90BFCD", "#7FA5CE", "#A79AC8", "#C88CB8", "#E38DB9",
    ]

    if use_custom_pal:
        pal = get_palette("auto")
        bar_colors = _expand_palette(pal, n_rows)
        scatter_colors = _expand_palette(list(reversed(pal)), n_rows)
    else:
        bar_colors = default_bar_colors
        scatter_colors = default_scatter_colors

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "cell_white_red",
            [(0.0, "#FFFFFF"), (0.20, "#FCE2D5"), (0.42, "#F28566"),
             (0.68, "#D82A1E"), (0.86, "#9E1311"), (1.0, "#5C0A07")],
        )
    norm = mcolors.Normalize(vmin=0.0, vmax=2.0)

    # Right panel log10 count distributions (row 6 intentionally None)
    box_specs = [
        (3.54, 4.32, 4.71, 4.87, 5.07, 30),  # 0
        (3.48, 4.01, 4.30, 4.45, 4.70, 26),  # 1
        (3.32, 3.77, 3.93, 4.12, 4.28, 18),  # 2
        (3.94, 4.54, 4.94, 5.06, 5.14, 10),  # 3
        (3.25, 3.43, 3.72, 3.78, 4.12, 13),  # 4
        (2.45, 2.87, 3.14, 3.54, 4.04, 39),  # 5
        None,                                 # 6 (absent in reference)
        (3.98, 4.52, 4.96, 5.10, 5.28, 14),  # 7
        (3.86, 4.14, 4.42, 4.61, 4.86, 16),  # 8
        (2.96, 3.49, 4.04, 4.35, 4.54, 14),  # 9
        (3.38, 3.83, 4.10, 4.28, 4.49, 20),  # 10
        (2.14, 2.52, 2.90, 3.16, 3.52, 25),  # 11
    ]

    # Figure matching exact reference aspect ratio (2035 / 1293 = 1.5739)
    fig = plt.figure(figsize=(10.0, 6.353), facecolor="#FFFFFF")

    # Normalized panel rectangles calibrated to reference image
    y_bot, y_h = 0.300, 0.623
    ax_dot = fig.add_axes([0.279, y_bot, 0.365, y_h])
    ax_bar = fig.add_axes([0.660, y_bot, 0.117, y_h])
    ax_box = fig.add_axes([0.825, y_bot, 0.117, y_h])

    # Top-left panel tag "E"
    fig.text(0.062, 0.908, "E", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")

    # --- Panel 1: Bubble / Dot Matrix ---
    y_coords = np.arange(n_rows)[::-1]  # row 0 at top (y=11), row 11 at bottom (y=0)
    x_coords = np.arange(n_cols)

    # Size scaling: 100% -> area matching ~16px radius in 2035x1293 ref
    def frac_to_size(f):
        return np.clip(f, 0.0, 100.0) * 1.80

    xx, yy = np.meshgrid(x_coords, y_coords)
    f_flat = frac.ravel()
    sizes = frac_to_size(f_flat)
    vals = expr.ravel()
    face_colors = cmap(norm(vals))

    # Draw tiny background specks delicately, prominent circles crisply
    bg_mask = f_flat < 4.0
    fg_mask = ~bg_mask
    ax_dot.scatter(
        xx.ravel()[bg_mask],
        yy.ravel()[bg_mask],
        s=sizes[bg_mask],
        c=face_colors[bg_mask],
        edgecolors="#777777",
        linewidths=0.25,
        zorder=2,
    )
    ax_dot.scatter(
        xx.ravel()[fg_mask],
        yy.ravel()[fg_mask],
        s=sizes[fg_mask],
        c=face_colors[fg_mask],
        edgecolors="#222222",
        linewidths=0.45,
        zorder=3,
    )

    ax_dot.set_xlim(-0.8, n_cols - 0.2)
    ax_dot.set_ylim(-0.75, n_rows - 0.25)
    ax_dot.set_yticks(y_coords)
    ax_dot.set_yticklabels(row_labels, fontsize=10.5, color="#111111")
    ax_dot.set_xticks(x_coords)
    ax_dot.set_xticklabels(col_labels, rotation=90, fontsize=6.9, color="#111111", ha="center", va="top")
    ax_dot.tick_params(axis="both", length=3.2, width=0.85, color="#111111", pad=3.5)

    for sp in ax_dot.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # --- Panel 2: Horizontal Bar Chart ---
    ax_bar.barh(
        y_coords,
        bar_vals,
        height=0.76,
        color=bar_colors,
        edgecolor="none",
        zorder=3,
    )
    ax_bar.set_xlim(0, 42.5)
    ax_bar.set_ylim(-0.75, n_rows - 0.25)
    ax_bar.set_yticks([])
    ax_bar.set_xticks([0, 20, 40])
    ax_bar.set_xticklabels(["0", "20", "40"], fontsize=10.5, color="#111111")
    ax_bar.set_xlabel("子簇数量", fontsize=11.5, color="#111111", labelpad=5)
    ax_bar.tick_params(axis="x", length=3.2, width=0.85, color="#111111", pad=3.5)

    for sp in ax_bar.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # --- Panel 3: Horizontal Boxplot + Jittered Strip Plot ---
    for r, spec in enumerate(box_specs):
        if spec is None:
            continue
        w_lo, q1, med, q3, w_hi, n_pts = spec
        yc = y_coords[r]
        sc_col = scatter_colors[r]

        # Synthesize realistic points clustered tightly around median/box inside whiskers
        pts_left = rng.uniform(w_lo, q1, size=max(2, n_pts // 5))
        pts_mid = rng.normal(loc=med, scale=max(0.08, (q3 - q1) * 0.45), size=max(4, n_pts - 2 * (n_pts // 5)))
        pts_mid = np.clip(pts_mid, q1 - 0.05, q3 + 0.05)
        pts_right = rng.uniform(q3, w_hi, size=max(2, n_pts // 5))
        pts = np.concatenate([pts_left, pts_mid, pts_right])
        jit = rng.uniform(-0.17, 0.17, size=len(pts))

        # Draw jittered points underneath the dark crisp boxplot frame
        ax_box.scatter(
            pts,
            yc + jit,
            s=11,
            color=sc_col,
            alpha=0.68,
            edgecolors="none",
            zorder=2,
        )

        # Draw boxplot manually for exact styling fidelity
        bh = 0.36  # half-height of box
        cap_h = 0.18
        lw_box = 0.85
        col_line = "#2B2B2B"

        # Whiskers + caps
        ax_box.plot([w_lo, q1], [yc, yc], color=col_line, linewidth=lw_box, zorder=3)
        ax_box.plot([q3, w_hi], [yc, yc], color=col_line, linewidth=lw_box, zorder=3)
        ax_box.plot([w_lo, w_lo], [yc - cap_h, yc + cap_h], color=col_line, linewidth=lw_box, zorder=3)
        ax_box.plot([w_hi, w_hi], [yc - cap_h, yc + cap_h], color=col_line, linewidth=lw_box, zorder=3)

        # Box outline
        box_rect = plt.Rectangle(
            (q1, yc - bh),
            q3 - q1,
            2 * bh,
            facecolor="none",
            edgecolor=col_line,
            linewidth=lw_box,
            zorder=4,
        )
        ax_box.add_patch(box_rect)

        # Median line (thicker)
        ax_box.plot([med, med], [yc - bh, yc + bh], color="#111111", linewidth=1.65, zorder=5)

    ax_box.set_xlim(1.96, 5.45)
    ax_box.set_ylim(-0.75, n_rows - 0.25)
    ax_box.set_yticks([])
    ax_box.set_xticks([2, 4])
    ax_box.set_xticklabels(["2", "4"], fontsize=10.5, color="#111111")
    ax_box.set_xlabel(r"$\log_{10}$(样本规模)", fontsize=11.5, color="#111111", labelpad=5)
    ax_box.tick_params(axis="x", length=3.2, width=0.85, color="#111111", pad=3.5)

    for sp in ax_box.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # --- Bottom-Right Legend 1: Dot Size Legend ---
    ax_leg_sz = fig.add_axes([0.652, 0.055, 0.145, 0.145])
    ax_leg_sz.set_xlim(0.0, 1.0)
    ax_leg_sz.set_ylim(0.0, 1.0)
    ax_leg_sz.axis("off")

    pct_vals = [20, 40, 60, 80, 100]
    px_pos = [0.09, 0.255, 0.44, 0.655, 0.90]
    ax_leg_sz.text(0.50, 0.87, "组内占比 (%)", fontsize=10.5, ha="center", va="center", color="#111111")
    for xp, pv in zip(px_pos, pct_vals):
        ax_leg_sz.scatter(
            [xp],
            [0.44],
            s=frac_to_size(pv),
            c="#9E9E9E",
            edgecolors="#4A4A4A",
            linewidths=0.6,
            zorder=3,
        )
        # Small tick line
        ax_leg_sz.plot([xp, xp], [0.22, 0.27], color="#111111", linewidth=0.8)
        ax_leg_sz.text(xp, 0.08, str(pv), fontsize=9.2, ha="center", va="center", color="#111111")

    # --- Bottom-Right Legend 2: Horizontal Colorbar ---
    cax = fig.add_axes([0.840, 0.105, 0.102, 0.052])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([0, 1, 2])
    cb.ax.set_xticklabels(["0", "1", "2"], fontsize=9.8, color="#111111")
    cb.ax.tick_params(axis="x", length=3.0, width=0.85, color="#111111", pad=3)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#111111")
    fig.text(0.891, 0.181, "组内均值强度", fontsize=10.5, ha="center", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
