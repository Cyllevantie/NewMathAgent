# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(hex_low: str, hex_high: str, t: float) -> str:
    t = float(np.clip(t, 0.0, 1.0))
    c0 = np.array(mcolors.to_rgb(hex_low))
    c1 = np.array(mcolors.to_rgb(hex_high))
    rgb = c0 * (1.0 - t) + c1 * t
    return mcolors.to_hex(rgb)


def _lighten_hex(hex_color: str, factor: float = 0.85) -> str:
    c = np.array(mcolors.to_rgb(hex_color))
    rgb = c + (1.0 - c) * float(np.clip(factor, 0.0, 1.0))
    return mcolors.to_hex(rgb)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Check recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_discrete_override = bool(pal_env or custom_env)
    has_cmap_override = bool(cmap_env)

    # Default Nature Methods-inspired exact palette (from source figure & swatches)
    default_group_colors = [
        "#BA8D69",  # 0: 全局特征 (tan-brown)
        "#B97AB0",  # 1: 单元级质控 (orchid-purple)
        "#94B1D4",  # 2: 通道质控 (periwinkle blue)
        "#AB917E",  # 3: 特征对齐度 (taupe-brown)
        "#D0C362",  # 4: 分布组成相似性 (yellow-gold)
        "#71A2CC",  # 5: 输出纯度 (cerulean blue)
        "#C57388",  # 6: 空间多样性 (dusty rose)
        "#AC8EC2",  # 7: 轮廓系数 (lavender)
    ]
    default_ds_colors = [
        "#2B8C48",  # 域甲-1
        "#268A6E",  # 域甲-2
        "#1E6E3B",  # 域甲-3
        "#C9961A",  # 域乙-1
        "#274BC0",  # 域丙-1
        "#C9302C",  # 域丁-1
        "#7C2E9A",  # 域戊-1
    ]

    if has_discrete_override:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = (pal * ((8 // max(len(pal), 1)) + 1))
        group_colors = [pal[i % len(pal)] for i in range(8)]
        ds_colors = [pal[(i * 2) % len(pal)] for i in range(7)]
        overall_cmap = mcolors.LinearSegmentedColormap.from_list(
            "overall_recolor", [_lighten_hex(pal[0], 0.86), pal[0]]
        )
        rank_colors = [pal[i % len(pal)] for i in range(9)]
        rank_cmap = mcolors.LinearSegmentedColormap.from_list("rank_recolor", rank_colors)
    else:
        group_colors = list(default_group_colors)
        ds_colors = list(default_ds_colors)
        overall_cmap = mcolors.LinearSegmentedColormap.from_list(
            "overall_default", ["#F1F2F1", "#DCE7DB", "#BDD6BA", "#96BF93"]
        )
        rank_stops = [
            "#156634",  # 1
            "#4A9E56",  # 2
            "#8DC974",  # 3
            "#C8E083",  # 4
            "#F7F0AA",  # 5
            "#F6C973",  # 6
            "#ED864C",  # 7
            "#D74234",  # 8
            "#9E182A",  # 9
        ]
        rank_cmap = mcolors.LinearSegmentedColormap.from_list("rank_default", rank_stops)

    override_cmap = plt.get_cmap(cmap_env) if has_cmap_override else None
    if override_cmap is not None:
        overall_cmap = override_cmap
        rank_cmap = override_cmap
        if not has_discrete_override:
            group_colors = [mcolors.to_hex(override_cmap(t)) for t in np.linspace(0.12, 0.90, 8)]
            ds_colors = [mcolors.to_hex(override_cmap(t)) for t in np.linspace(0.15, 0.88, 7)]

    # Category definitions: (name, start_col, end_col_inclusive, color_idx)
    cat_groups = [
        ("全局\n特征", 0, 1, 0),
        ("单元级\n质控", 2, 3, 1),
        ("通道\n质控", 4, 4, 2),
        ("特征\n对齐度", 5, 6, 3),
        ("分布组成\n相似性", 7, 10, 4),
        ("输出\n纯度", 11, 12, 5),
        ("空间\n多样性", 13, 13, 6),
        ("轮廓系数", 14, 14, 7),
    ]
    col_to_gidx = {}
    for _, c0, c1, gi in cat_groups:
        for c in range(c0, c1 + 1):
            col_to_gidx[c] = gi

    metric_labels = [
        "切分单元数",
        "信号分配率",
        "单区总信号",
        "单区特征数",
        "特征占比",
        "信号-参考",
        "长径-信号",
        "响应-参考",
        "簇群相关",
        "响应-总量",
        "类别占比",
        "正样本纯度",
        "F1 分数",
        "信号-熵值",
        "轮廓系数",
        "综合得分",
        "综合排名",
    ]

    # Exact dataset blocks: (label_line1, label_line2, methods, overall_scores, missing_cols, top3_dict)
    # top3_dict maps col_idx -> (method_idx_rank1, method_idx_rank2, method_idx_rank3)
    # Faithfully mirrors the original figure's 7 blocks (56 rows total) and exact rank pattern.
    datasets = [
        (
            "场景 A", "域甲-1",
            ["模型M2", "算法B", "模型S2", "模型S1", "框架C1", "网络P", "求解R", "基线W"],
            [0.60, 0.56, 0.52, 0.44, 0.34, 0.28, 0.22, 0.16],
            {5, 6},
            {
                0: (1, 7, 4),
                1: (0, 1, 3),
                2: (2, 0, 3),
                3: (2, 0, 3),
                4: (2, 0, 1),
                7: (1, 0, 2),
                8: (0, 2, 1),
                9: (0, 2, 1),
                10: (0, 5, 1),
                11: (2, 0, 3),
                12: (4, 6, 5),
                13: (7, 6, 3),
                14: (2, 3, 4),
            },
        ),
        (
            "场景 A", "域甲-2",
            ["模型S2", "模型S1", "模型M2", "网络P", "分类T", "基线W"],
            [0.74, 0.65, 0.42, 0.35, 0.28, 0.16],
            set(),
            {
                0: (1, 2, 0),
                1: (1, 0, 2),
                2: (0, 1, 2),
                3: (0, 1, 2),
                4: (0, 1, 2),
                5: (3, 1, 0),
                6: (3, 1, 0),
                7: (2, 1, 0),
                8: (0, 1, 2),
                9: (0, 1, 2),
                10: (4, 3, 5),
                11: (2, 1, 0),
                12: (5, 3, 4),
                13: (2, 0, 4),
                14: (0, 2, 3),
            },
        ),
        (
            "场景 A", "域甲-3",
            ["框架C1", "算法B", "网络P", "模型S1", "模型S2", "框架C0", "模型M2", "分类T", "求解R"],
            [0.86, 0.66, 0.62, 0.46, 0.41, 0.38, 0.34, 0.30, 0.18],
            set(),
            {
                0: (1, 2, 0),
                1: (1, 0, 2),
                2: (0, 4, 1),
                3: (0, 1, 4),
                4: (0, 4, 1),
                5: (2, 7, 0),
                6: (2, 0, 7),
                7: (5, 6, 2),
                8: (0, 4, 1),
                9: (0, 4, 1),
                10: (8, 5, 7),
                11: (0, 4, 1),
                12: (8, 7, 5),
                13: (6, 0, 4),
                14: (0, 1, 8),
            },
        ),
        (
            "场景 B", "域乙-1",
            ["模型S2", "算法B", "模型S1", "模型M2", "求解R", "网络P", "基线W", "分类T"],
            [0.64, 0.56, 0.52, 0.45, 0.36, 0.30, 0.25, 0.18],
            set(),
            {
                0: (1, 3, 5),
                1: (3, 1, 4),
                2: (0, 4, 3),
                3: (0, 3, 4),
                4: (0, 2, 3),
                5: (1, 5, 2),
                6: (1, 4, 2),
                7: (6, 5, 7),
                8: (0, 4, 2),
                9: (0, 4, 2),
                10: (3, 5, 6),
                11: (0, 4, 2),
                12: (7, 5, 6),
                13: (0, 2, 1),
                14: (0, 1, 4),
            },
        ),
        (
            "场景 C", "域丙-1",
            ["框架C1", "算法B", "分类T", "网络P", "模型M2", "求解R", "框架C0"],
            [0.62, 0.57, 0.47, 0.39, 0.30, 0.24, 0.18],
            set(),
            {
                0: (1, 6, 0),
                1: (1, 0, 6),
                2: (2, 0, 3),
                3: (2, 0, 3),
                4: (2, 0, 3),
                5: (1, 5, 0),
                6: (1, 5, 4),
                7: (2, 1, 3),
                8: (2, 0, 3),
                9: (2, 0, 3),
                10: (4, 0, 3),
                11: (2, 0, 3),
                12: (1, 5, 4),
                13: (6, 5, 4),
                14: (0, 1, 4),
            },
        ),
        (
            "场景 D", "域丁-1",
            ["模型M2", "求解R", "模型S1", "算法B", "模型S2", "网络P", "框架C1", "分类T", "框架C0"],
            [0.66, 0.61, 0.54, 0.47, 0.40, 0.34, 0.28, 0.23, 0.17],
            set(),
            {
                0: (5, 1, 0),
                1: (1, 0, 3),
                2: (1, 0, 2),
                3: (0, 1, 2),
                4: (2, 4, 0),
                5: (0, 8, 6),
                6: (0, 8, 1),
                7: (3, 0, 1),
                8: (0, 1, 2),
                9: (0, 1, 2),
                10: (1, 0, 6),
                11: (4, 2, 0),
                12: (8, 6, 5),
                13: (7, 0, 2),
                14: (8, 2, 3),
            },
        ),
        (
            "场景 E", "域戊-1",
            ["模型S1", "算法B", "网络P", "模型S2", "模型M2", "分类T", "框架C1", "框架C0", "求解R"],
            [0.64, 0.62, 0.58, 0.52, 0.48, 0.45, 0.38, 0.19, 0.10],
            {5, 6, 7, 10},
            {
                0: (6, 7, 2),
                1: (7, 0, 2),
                2: (3, 0, 1),
                3: (3, 0, 1),
                4: (3, 0, 1),
                8: (0, 3, 1),
                9: (0, 3, 1),
                11: (2, 7, 6),
                12: (8, 7, 6),
                13: (0, 1, 2),
                14: (0, 1, 2),
            },
        ),
    ]

    # Deterministic score matrix generator matching exact top-3 ranks and natural spread
    rng = np.random.default_rng(202509)

    def _gen_col_scores(n_rows: int, top3_idx: tuple, col_idx: int) -> np.ndarray:
        vals = np.full(n_rows, 0.0, dtype=float)
        # Ensure clean visual variation across rows while keeping 1st >= 2nd >= 3rd >= rest
        hi_1 = rng.uniform(0.91, 0.99)
        hi_2 = rng.uniform(0.76, hi_1 - 0.07)
        hi_3 = rng.uniform(0.60, hi_2 - 0.06)
        r1, r2, r3 = top3_idx
        used = {r1, r2, r3}
        vals[r1] = hi_1
        vals[r2] = hi_2
        vals[r3] = hi_3
        # Remaining rows: mostly small-to-medium crisp circles, some near-bottom
        rest = [i for i in range(n_rows) if i not in used]
        low_cap = max(0.28, hi_3 - 0.10)
        for i in rest:
            vals[i] = rng.uniform(0.08, low_cap)
        # Make a couple of specific columns look slightly fuller like the original yellow/purple/lavender cols
        if col_idx in (7, 10, 13, 14):
            for i in rest:
                vals[i] = rng.uniform(0.22, min(0.56, hi_3 - 0.05))
        return np.clip(vals, 0.06, 1.0)

    # Coordinate geometry matching target AR = 2172 / 2532 = 0.8578
    fig_w, fig_h = 10.86, 12.66
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible corner anchors to guarantee exact AR under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.0, lw=0.1)

    total_rows = sum(len(ds[2]) for ds in datasets)  # 56

    # Horizontal layout fractions
    x_ds_left = 0.008
    x_ds_right = 0.092
    x_tool_right = 0.168
    x_metrics_left = 0.175
    x_circle_end = 0.872
    n_circle_cols = 15
    col_w = (x_circle_end - x_metrics_left) / n_circle_cols  # ~0.0465

    x_overall_left = 0.880
    x_overall_right = 0.946
    overall_w = x_overall_right - x_overall_left

    x_rank_left = 0.954
    x_rank_right = 0.988
    rank_cx = 0.5 * (x_rank_left + x_rank_right)

    # Vertical layout fractions
    y_top_table = 0.935
    y_bot_table = 0.088
    row_h = (y_top_table - y_bot_table) / total_rows  # ~0.01512

    # Compute circle radius in axis coords (true circles in inches)
    min_r_in = 0.040
    max_r_in = 0.082

    # Draw subtle vertical separators between metric groups
    sep_x_positions = [x_metrics_left]
    for _, c0, c1, _ in cat_groups:
        sep_x_positions.append(x_metrics_left + (c1 + 1) * col_w)
    for sx in sep_x_positions:
        ax.plot([sx, sx], [y_bot_table, y_top_table], color="#ECECEC", lw=0.7, zorder=1)
    # Also faint line between every single circle column
    for c in range(1, n_circle_cols):
        cx_line = x_metrics_left + c * col_w
        if all(abs(cx_line - sp) > 1e-4 for sp in sep_x_positions):
            ax.plot([cx_line, cx_line], [y_bot_table, y_top_table], color="#F4F4F4", lw=0.45, zorder=0)

    # Top-left corner header: 指标维度 / 基准数据集 + diagonal divider + 方法
    ax.plot([0.008, 0.098], [0.990, 0.938], color="#222222", lw=0.85)
    ax.text(
        0.070, 0.980, "指标维度", fontsize=8.6, fontweight="bold",
        color="#111111", ha="center", va="center"
    )
    ax.text(
        0.036, 0.948, "基准数据集", fontsize=8.4, fontweight="bold",
        color="#111111", ha="center", va="center"
    )
    ax.text(
        0.130, 0.948, "方法", fontsize=8.8, fontweight="normal",
        color="#111111", ha="center", va="center"
    )

    # Category headers above circle columns with matching colored underline
    for name, c0, c1, gi in cat_groups:
        cx0 = x_metrics_left + c0 * col_w
        cx1 = x_metrics_left + (c1 + 1) * col_w
        xc = 0.5 * (cx0 + cx1)
        gcol = group_colors[gi]
        # Darken slightly for crisp text legibility
        tcol = _blend_hex("#1F1F1F", gcol, 0.72) if not has_discrete_override and override_cmap is None else _blend_hex("#111111", gcol, 0.78)
        ax.text(
            xc, y_top_table + 0.032, name,
            fontsize=8.7, fontweight="bold", color=tcol,
            ha="center", va="center", linespacing=1.18
        )
        ax.plot([cx0 + 0.003, cx1 - 0.003], [y_top_table + 0.003, y_top_table + 0.003], color=gcol, lw=1.6)

    # Overall and Rank headers
    ax.text(
        0.5 * (x_overall_left + x_overall_right), y_top_table + 0.022, "综合",
        fontsize=8.8, fontweight="normal", color="#111111", ha="center", va="center"
    )
    ax.plot([x_overall_left, x_overall_right], [y_top_table + 0.003, y_top_table + 0.003], color="#222222", lw=1.2)

    ax.text(
        rank_cx, y_top_table + 0.022, "排名",
        fontsize=8.8, fontweight="normal", color="#111111", ha="center", va="center"
    )
    ax.plot([x_rank_left, x_rank_right], [y_top_table + 0.003, y_top_table + 0.003], color="#222222", lw=1.2)

    # Top horizontal black baseline separating headers from body
    ax.plot([x_ds_left, x_rank_right + 0.004], [y_top_table, y_top_table], color="#B5B5B5", lw=0.7)

    # Draw each dataset block
    cur_row = 0
    for ds_idx, (ds_l1, ds_l2, methods, overall_scores, missing_cols, top3_dict) in enumerate(datasets):
        n_m = len(methods)
        y_block_top = y_top_table - cur_row * row_h
        y_block_bot = y_block_top - n_m * row_h
        y_block_mid = 0.5 * (y_block_top + y_block_bot)

        # Dataset left label (colored, bold, centered in block)
        ax.text(
            0.5 * (x_ds_left + x_ds_right), y_block_mid, f"{ds_l1}\n{ds_l2}",
            fontsize=9.3, fontweight="bold", color=ds_colors[ds_idx],
            ha="center", va="center", linespacing=1.28
        )

        # Pre-generate column scores for this block
        col_scores = {}
        for c in range(n_circle_cols):
            if c in missing_cols:
                continue
            top3 = top3_dict[c]
            col_scores[c] = _gen_col_scores(n_m, top3, c)

        # Method rows
        for mi, mname in enumerate(methods):
            yc = y_block_top - (mi + 0.5) * row_h

            # Method name (centered right of dataset label)
            ax.text(
                0.5 * (x_ds_right + x_tool_right), yc, mname,
                fontsize=8.0, color="#1A1A1A", ha="center", va="center"
            )

            # Subtle very light horizontal guide across circles for readability
            if mi < n_m - 1:
                ax.plot(
                    [x_metrics_left, x_circle_end], [yc - 0.5 * row_h, yc - 0.5 * row_h],
                    color="#F7F7F7", lw=0.4, zorder=0
                )

            # 15 bubble metric columns
            for c in range(n_circle_cols):
                xc = x_metrics_left + (c + 0.5) * col_w
                if c in missing_cols:
                    ax.text(xc, yc, "–", fontsize=8.8, color="#555555", ha="center", va="center")
                    continue

                v = float(col_scores[c][mi])
                gi = col_to_gidx[c]
                gcol = group_colors[gi]

                # True-circle radius in inches -> ellipse axes in data coords
                r_in = min_r_in + (max_r_in - min_r_in) * (v ** 0.78)
                rx = r_in / fig_w
                ry = r_in / fig_h

                if override_cmap is not None:
                    # Vivid recolor ramp when NMA_FIG_CMAP is explicitly set
                    fc = override_cmap(0.10 + 0.85 * v)
                else:
                    light_base = _lighten_hex(gcol, 0.84)
                    fc = _blend_hex(light_base, gcol, v ** 0.90)

                ell = matplotlib.patches.Ellipse(
                    (xc, yc), width=2.0 * rx, height=2.0 * ry,
                    facecolor=fc, edgecolor="#111111", linewidth=0.84, zorder=3
                )
                ax.add_patch(ell)

                # Top-3 rank number inside the bubble
                top3 = top3_dict[c]
                if mi in top3:
                    rank_num = top3.index(mi) + 1
                    # Pick contrasting ink if circle is very dark
                    rgb = mcolors.to_rgb(fc)
                    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
                    txt_col = "#FFFFFF" if lum < 0.42 else "#111111"
                    ax.text(
                        xc, yc - 0.0002, str(rank_num),
                        fontsize=6.5, fontweight="normal", color=txt_col,
                        ha="center", va="center", zorder=4
                    )

            # Overall horizontal bar
            ov = float(overall_scores[mi])
            bar_h = row_h * 0.50
            bar_w = ov * (overall_w * 0.94)
            bar_fc = overall_cmap(np.clip((ov - 0.08) / 0.82, 0.0, 1.0))
            rect_ov = Rectangle(
                (x_overall_left, yc - 0.5 * bar_h), bar_w, bar_h,
                facecolor=bar_fc, edgecolor="#151515", linewidth=0.76, zorder=3
            )
            ax.add_patch(rect_ov)

            # Rank square box
            r_idx = mi + 1
            r_norm = (r_idx - 1) / max(n_m - 1, 1)
            # Map rank 1..9 consistently so 9 is deep red even when block has fewer rows
            r_global_norm = (r_idx - 1) / 8.0
            rk_fc = rank_cmap(np.clip(r_global_norm if n_m >= 6 else r_norm, 0.0, 1.0))
            sq_in = 0.146
            sq_w = sq_in / fig_w
            sq_h = sq_in / fig_h
            rect_rk = Rectangle(
                (rank_cx - 0.5 * sq_w, yc - 0.5 * sq_h), sq_w, sq_h,
                facecolor=rk_fc, edgecolor="#111111", linewidth=0.80, zorder=3
            )
            ax.add_patch(rect_rk)
            rgb_rk = mcolors.to_rgb(rk_fc)
            lum_rk = 0.2126 * rgb_rk[0] + 0.7152 * rgb_rk[1] + 0.0722 * rgb_rk[2]
            rk_txt_col = "#FFFFFF" if lum_rk < 0.36 else "#111111"
            ax.text(
                rank_cx, yc - 0.0002, str(r_idx),
                fontsize=7.2, fontweight="normal", color=rk_txt_col,
                ha="center", va="center", zorder=4
            )

        # Horizontal divider line at bottom of dataset block
        ax.plot(
            [x_ds_left, x_rank_right + 0.004], [y_block_bot, y_block_bot],
            color="#B8B8B8", lw=0.75, zorder=2
        )
        cur_row += n_m

    # Bottom axis tick labels (rotated 35 deg, cleanly anchored below table)
    all_col_centers = [x_metrics_left + (c + 0.5) * col_w for c in range(n_circle_cols)]
    all_col_centers.append(0.5 * (x_overall_left + x_overall_right))
    all_col_centers.append(rank_cx)

    for xc, lbl in zip(all_col_centers, metric_labels):
        ax.text(
            xc + 0.004, y_bot_table - 0.009, lbl,
            fontsize=8.1, color="#111111",
            ha="right", va="top", rotation=40, rotation_mode="anchor"
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
