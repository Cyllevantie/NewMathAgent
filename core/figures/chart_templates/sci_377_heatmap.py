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


def _hex_to_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _blend_with_white(rgb: tuple, alpha: float) -> tuple:
    return tuple(alpha * c + (1.0 - alpha) for c in rgb)


def _get_colors() -> dict:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cus_env or cmap_env)

    if not recolor:
        return {
            "bg": "#CCCCCC",
            "amp": "#ED2124",       # 幅值增强
            "del": "#3A53A4",       # 深度下坠
            "inframe": "#8C2423",   # 局部偏移
            "missense": "#176533",  # 点值漂移
            "splice": "#F57F20",    # 边界异常
            "trunc": "#020303",     # 信号截断
            "fusion": "#B174B1",    # 耦合重组
            "s_evo": "#406FB5",     # 演化态
            "s_init": "#96AFDB",    # 初始态
            "r_t1": "#BD2330",      # 类型 I
            "r_t2": "#F6ADCD",      # 类型 II
            "r_t3": "#FAD5E6",      # 类型 III
            "l_yes": "#09AC5E",     # 已触发
            "l_no": "#7CC898",      # 未触发
        }

    # Dynamic theme palette mode
    pal = get_palette("auto")
    if len(pal) < 8:
        extra = ["#2B6CB0", "#DD6B20", "#319795", "#805AD5", "#D53F8C", "#2F855A", "#4A5568", "#C53030"]
        pal = list(pal) + [c for c in extra if c not in pal]
    cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    def _c_hex(rgba):
        return "#{:02X}{:02X}{:02X}".format(int(rgba[0] * 255), int(rgba[1] * 255), int(rgba[2] * 255))

    s_evo = pal[0]
    s_init = _c_hex(_blend_with_white(_hex_to_rgb(pal[0]), 0.42))
    r_t1 = pal[1]
    r_t2 = _c_hex(_blend_with_white(_hex_to_rgb(pal[1]), 0.55))
    r_t3 = _c_hex(_blend_with_white(_hex_to_rgb(pal[1]), 0.25))
    l_yes = _c_hex(cmap(0.72))
    l_no = _c_hex(_blend_with_white(cmap(0.72)[:3], 0.42))
    bg_tint = _c_hex(_blend_with_white(_hex_to_rgb(pal[0]), 0.18))

    return {
        "bg": bg_tint,
        "amp": pal[0],
        "del": pal[1],
        "inframe": pal[5] if len(pal) > 5 else _c_hex(cmap(0.18)),
        "missense": pal[2],
        "splice": pal[4] if len(pal) > 4 else _c_hex(cmap(0.85)),
        "trunc": pal[3],
        "fusion": pal[6] if len(pal) > 6 else _c_hex(cmap(0.50)),
        "s_evo": s_evo,
        "s_init": s_init,
        "r_t1": r_t1,
        "r_t2": r_t2,
        "r_t3": r_t3,
        "l_yes": l_yes,
        "l_no": l_no,
    }


def _build_data():
    n_cols = 158
    rng = np.random.default_rng(202604)

    # Row labels (desensitized generic indicator names)
    rows = [f"指标 {i:02d}" for i in range(1, 13)]

    # Alteration type order matching OncoPrint visual hierarchy
    # full-height: 'amp', 'del'; half-height centered: 'inframe', 'missense', 'splice', 'trunc', 'fusion'
    # Each cell holds a list of alteration tags (supports co-occurring events)
    grid = [[[] for _ in range(n_cols)] for _ in range(len(rows))]

    def set_range(r, cols, tag):
        for c in cols:
            if 0 <= c < n_cols and tag not in grid[r][c]:
                grid[r][c].append(tag)

    # 指标 01 (formerly RB1, 14% -> 22 cols: ~3 fusion, 3 del, 11 trunc, 5 splice)
    set_range(0, [0, 1, 2, 3], "fusion")
    set_range(0, [4, 5, 6], "del")
    set_range(0, range(7, 18), "trunc")
    set_range(0, range(18, 23), "splice")

    # 指标 02 (formerly MYC, 21% -> 33 cols: all amp)
    set_range(1, [0, 4, 7, 8, 9, 10, 18], "amp")
    set_range(1, range(23, 49), "amp")

    # 指标 03 (formerly AURKA, 7% -> 11 cols: all amp)
    set_range(2, [18, 23, 24], "amp")
    set_range(2, range(49, 57), "amp")

    # 指标 04 (formerly PIK3CA, 16% -> 25 cols: mostly missense + 2 inframe)
    set_range(3, [1, 5, 7, 11, 12, 13, 14, 18, 20, 25, 26, 27, 28, 49, 50, 54], "missense")
    set_range(3, [24, 57], "inframe")
    set_range(3, range(58, 65), "missense")

    # 指标 05 (formerly PTEN, 11% -> 17 cols: del, trunc, missense, splice, fusion)
    set_range(4, [4, 11, 15, 20, 58, 60, 72], "trunc")
    set_range(4, [6, 69, 70, 71], "del")
    set_range(4, [8, 19, 73], "missense")
    set_range(4, [61, 74], "splice")
    set_range(4, [26], "fusion")

    # 指标 06 (formerly GATA3, 9% -> 14 cols: trunc + 1 splice)
    set_range(5, [5, 51, 62] + list(range(75, 85)), "trunc")
    set_range(5, [85], "splice")

    # 指标 07 (formerly CDH1, 10% -> 16 cols: del, trunc, splice, missense, fusion)
    set_range(6, [2, 12, 25, 69, 86], "del")
    set_range(6, [8, 21, 29, 63, 88, 89], "trunc")
    set_range(6, [30, 90, 91], "splice")
    set_range(6, [85], "missense")
    set_range(6, [87], "fusion")

    # 指标 08 (formerly ARID1A, 7% -> 11 cols: trunc + 1 splice)
    set_range(7, [12, 25, 31, 52, 70] + list(range(92, 97)), "trunc")
    set_range(7, [64], "splice")

    # 指标 09 (formerly ESR1, 11% -> 17 cols: missense + 1 inframe + 2 fusion)
    set_range(8, [23], "inframe")
    set_range(8, [31, 33, 49, 53, 75, 76, 92] + list(range(99, 106)), "missense")
    set_range(8, [32, 98], "fusion")

    # 指标 10 (formerly ERBB2, 5% -> 8 cols: amp + 1 inframe)
    set_range(9, [0, 34, 59, 64, 65, 73, 106], "amp")
    set_range(9, [107], "inframe")

    # 指标 11 (formerly EGFR, 1% -> 1-2 cols: amp)
    set_range(10, [18], "amp")

    # 指标 12 (formerly NF1, 2% -> 3 cols: trunc, fusion)
    set_range(11, [36, 64], "trunc")
    set_range(11, [35, 93], "fusion")

    # Exact stacked bar counts for left cohort (特征A, n=158) computed directly from grid
    # Order inside barplot (from 0 outward, matching reference visual style):
    # Right-to-left on 特征A barplot and left-to-right on 基准组 barplot
    alt_keys = ["amp", "del", "inframe", "missense", "splice", "trunc", "fusion"]
    left_counts = np.zeros((len(rows), len(alt_keys)), dtype=int)
    for r in range(len(rows)):
        for c in range(n_cols):
            tags = grid[r][c]
            if not tags:
                continue
            # Count unique cell primary tag so bar length matches altered sample counts (pct)
            for k, ak in enumerate(alt_keys):
                if ak in tags:
                    left_counts[r, k] += 1
                    break

    left_pct = [14, 21, 7, 16, 11, 9, 10, 7, 11, 5, 1, 2]
    right_pct = [4, 12, 4, 37, 8, 14, 14, 5, 7, 16, 1, 4]

    # Right cohort (基准组, n=4800) stacked counts matching reference proportions & colors
    # Columns order: ["amp", "del", "inframe", "missense", "splice", "trunc", "fusion"]
    right_counts = np.array([
        [  0,  38,   0,  14,  34, 102,  12],  # 指标 01: 4%  (~200, trunc+splice+del)
        [565,   0,   0,   0,   0,   0,   0],  # 指标 02: 12% (~565, amp)
        [195,   0,   0,   0,   0,   0,   0],  # 指标 03: 4%  (~195, amp)
        [ 18,   5, 110,1625,   8,   6,   4],  # 指标 04: 37% (~1776, missense+inframe)
        [  0, 125,   0,  60,  22, 165,  14],  # 指标 05: 8%  (~386, trunc+del+missense)
        [  0,  10,   0,  12,  52, 588,  10],  # 指标 06: 14% (~672, trunc+splice)
        [  0,  85,   0,  20,  28, 525,  12],  # 指标 07: 14% (~670, trunc+del)
        [  0,  10,   0,   8,  18, 198,   6],  # 指标 08: 5%  (~240, trunc)
        [  8,   0,  12, 300,   6,   4,  10],  # 指标 09: 7%  (~340, missense)
        [595,   0,  12, 155,   0,   0,   6],  # 指标 10: 16% (~768, amp+missense)
        [ 44,   0,   0,   6,   0,   0,   0],  # 指标 11: 1%  (~50, amp)
        [  0,  18,   0,  14,  18, 134,  10],  # 指标 12: 4%  (~194, trunc)
    ], dtype=float)

    # Top annotation tracks (158 cols), crisp barcode rhythm matching the reference density
    # 0 = primary/evo (#406FB5), 1 = init (#96AFDB)
    sample_type = (rng.random(n_cols) < 0.34).astype(int)
    for a, b in [(0, 6), (8, 12), (14, 18), (33, 38), (52, 56), (92, 97), (125, 130), (140, 145)]:
        sample_type[a:b] = 0
    for a, b in [(21, 24), (59, 62), (84, 87), (112, 115)]:
        sample_type[a:b] = 1

    # Status track: 0 = 类型 I (dominant dark crimson ~74%), 1 = 类型 II (~10%), 2 = 类型 III (~16%)
    r_probs = rng.random(n_cols)
    status = np.where(r_probs < 0.74, 0, np.where(r_probs < 0.84, 1, 2))
    for a, b in [(4, 9), (11, 16), (22, 27), (46, 51), (63, 69), (120, 126), (138, 143)]:
        status[a:b] = 0
    for a, b in [(19, 21), (34, 36), (78, 80)]:
        status[a:b] = 2

    # Symmetry track: 0 = 已触发 (dominant emerald green ~75%), 1 = 未触发 (~25%)
    loh = (rng.random(n_cols) < 0.25).astype(int)
    for a, b in [(0, 6), (8, 13), (15, 21), (32, 39), (62, 68), (82, 88), (146, 152)]:
        loh[a:b] = 0
    loh[[6, 13, 27, 41, 50, 56, 75, 89, 97, 102, 107, 118, 124, 134, 141]] = 1

    return rows, grid, alt_keys, left_counts, left_pct, right_counts, right_pct, sample_type, status, loh


def _draw_figure(out_png: Path) -> None:
    colors = _get_colors()
    rows, grid, alt_keys, left_counts, left_pct, right_counts, right_pct, sample_type, status, loh = _build_data()
    n_rows = len(rows)
    n_cols = len(sample_type)

    # Exact reference aspect ratio: 2223 / 911 = 2.4402
    fig = plt.figure(figsize=(11.115, 4.555), facecolor="#FFFFFF")

    # Normalized layout coordinates matched directly to reference image
    gx0, gx1 = 0.153, 0.790
    gw = gx1 - gx0
    pitch_x = gw / n_cols
    cell_w = pitch_x * 0.875

    # Vertical positions (top-down in figure fraction)
    y_anno_top = 0.876
    h_anno = 0.0329
    gap_anno = 0.0044

    y_gene_top = 0.7662
    h_gene = 0.0395
    gap_gene = 0.0036
    row_step = h_gene + gap_gene

    # Main OncoPrint canvas axes (covers full figure for crisp vector placement)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel label 'e'
    ax.text(0.033, 0.902, "e", fontsize=11.5, fontweight="bold", ha="left", va="center", color="#000000")

    # Top cohort title
    ax.text(0.5 * (gx0 + gx1), 0.910, "特征A", fontsize=8.8, ha="center", va="center", color="#000000")

    # Draw 3 top annotation tracks (seamless continuous strips like reference)
    anno_defs = [
        ("采样类型", sample_type, {0: colors["s_evo"], 1: colors["s_init"]}),
        ("状态分型", status, {0: colors["r_t1"], 1: colors["r_t2"], 2: colors["r_t3"]}),
        ("对称状态", loh, {0: colors["l_yes"], 1: colors["l_no"]}),
    ]
    for i, (label, arr, cmap_dict) in enumerate(anno_defs):
        y0 = y_anno_top - (i + 1) * h_anno - i * gap_anno
        ax.text(gx0 - 0.008, y0 + 0.5 * h_anno, label, fontsize=8.0, ha="right", va="center", color="#000000")
        for c in range(n_cols):
            # slight overlap eliminates anti-alias hairlines between adjacent blocks
            rect = Rectangle(
                (gx0 + c * pitch_x, y0),
                pitch_x + 0.00025,
                h_anno,
                facecolor=cmap_dict[int(arr[c])],
                edgecolor="none",
                linewidth=0,
            )
            ax.add_patch(rect)

    # Draw 12 OncoPrint indicator rows
    half_h = h_gene * 0.41
    for r in range(n_rows):
        y0 = y_gene_top - r * row_step - h_gene
        ax.text(gx0 - 0.008, y0 + 0.5 * h_gene, rows[r], fontsize=7.9, ha="right", va="center", color="#000000")
        for c in range(n_cols):
            x0 = gx0 + c * pitch_x
            tags = grid[r][c]
            # Base background rectangle
            ax.add_patch(Rectangle((x0, y0), cell_w, h_gene, facecolor=colors["bg"], edgecolor="none", linewidth=0))
            if not tags:
                continue
            # Draw full-height alterations first (amp / del)
            for tag in tags:
                if tag in ("amp", "del"):
                    ax.add_patch(Rectangle((x0, y0), cell_w, h_gene, facecolor=colors[tag], edgecolor="none", linewidth=0))
            # Draw half-height centered alterations on top
            half_tags = [t for t in tags if t not in ("amp", "del")]
            if len(half_tags) == 1:
                t = half_tags[0]
                ax.add_patch(Rectangle((x0, y0 + 0.5 * (h_gene - half_h)), cell_w, half_h, facecolor=colors[t], edgecolor="none", linewidth=0))
            elif len(half_tags) >= 2:
                # Split vertically into stacked sub-bars if multiple half-height tags co-occur
                sh = half_h / len(half_tags)
                for k, t in enumerate(half_tags):
                    ax.add_patch(Rectangle((x0, y0 + 0.5 * (h_gene - half_h) + k * sh), cell_w, sh, facecolor=colors[t], edgecolor="none", linewidth=0))

    # Right-side cohort comparison section
    # Left percentage column
    pct_l_x = 0.820
    pct_r_x = 0.949
    bl_x0, bl_x1 = 0.8295, 0.8768   # mirrored barplot (特征A: 30..0)
    br_x0, br_x1 = 0.8866, 0.9390   # standard barplot (基准组: 0..1,500)
    y_bot_rows = y_gene_top - (n_rows - 1) * row_step - h_gene
    h_rows_span = y_gene_top - y_bot_rows

    # Left barplot axes (mirrored, reversed x)
    ax_bl = fig.add_axes([bl_x0, y_bot_rows, bl_x1 - bl_x0, h_rows_span])
    ax_bl.set_xlim(34.0, 0.0)
    ax_bl.set_ylim(-0.5, n_rows - 0.5)
    ax_bl.invert_yaxis()
    ax_bl.set_facecolor("none")

    # Right barplot axes
    ax_br = fig.add_axes([br_x0, y_bot_rows, br_x1 - br_x0, h_rows_span])
    ax_br.set_xlim(0.0, 1850.0)
    ax_br.set_ylim(-0.5, n_rows - 0.5)
    ax_br.invert_yaxis()
    ax_br.set_facecolor("none")

    # Bar thickness matched visually to row height
    bar_h = 0.64
    # Stack order matching reference visual arrangement
    stack_order = ["amp", "del", "missense", "inframe", "splice", "trunc", "fusion"]
    idx_map = {k: i for i, k in enumerate(alt_keys)}

    for r in range(n_rows):
        y_center = y_gene_top - r * row_step - 0.5 * h_gene
        # Percentage text labels flanking the two barplots
        ax.text(pct_l_x, y_center, f"{left_pct[r]}%", fontsize=7.6, ha="right", va="center", color="#000000")
        ax.text(pct_r_x, y_center, f"{right_pct[r]}%", fontsize=7.6, ha="left", va="center", color="#000000")

        # Stacked horizontal bar for 特征A (right-to-left from 0)
        cum_l = 0.0
        for sk in stack_order:
            val = float(left_counts[r, idx_map[sk]])
            if val > 0:
                ax_bl.barh(r, val, left=cum_l, height=bar_h, color=colors[sk], edgecolor="none", linewidth=0)
                cum_l += val

        # Stacked horizontal bar for 基准组 (left-to-right from 0)
        cum_r = 0.0
        for sk in stack_order:
            val = float(right_counts[r, idx_map[sk]])
            if val > 0:
                ax_br.barh(r, val, left=cum_r, height=bar_h, color=colors[sk], edgecolor="none", linewidth=0)
                cum_r += val

    # Style top axes for both barplots (exact Nature OncoPrint top tick axis)
    for b_ax, ticks, labels, title in [
        (ax_bl, [0, 10, 20, 30], ["0", "10", "20", "30"], "特征A"),
        (ax_br, [0, 500, 1500], ["0", "500", "1,500"], "基准组"),
    ]:
        b_ax.xaxis.tick_top()
        b_ax.set_xticks(ticks)
        b_ax.set_xticklabels(labels, fontsize=6.2)
        b_ax.set_yticks([])
        for sp in ("left", "right", "bottom"):
            b_ax.spines[sp].set_visible(False)
        b_ax.spines["top"].set_visible(True)
        b_ax.spines["top"].set_linewidth(0.7)
        b_ax.spines["top"].set_color("#222222")
        b_ax.tick_params(axis="x", top=True, bottom=False, length=2.8, width=0.7, pad=2.0, color="#222222")
        # Place title cleanly above top ticks
        b_ax.text(0.5, 1.115, title, transform=b_ax.transAxes, fontsize=7.6, ha="center", va="bottom", color="#000000")

    # Bottom Legends (4 groups arranged identically to reference)
    y_leg_title = 0.214
    sw_w = 0.0095
    sw_h = 0.025
    leg_dy = 0.0295
    leg_fs = 7.4
    title_fs = 7.7

    # Group 1: Alterations (2 columns)
    gx_leg1_a = gx0 + 0.002
    gx_leg1_b = gx0 + 0.123
    ax.text(gx_leg1_a, y_leg_title, "异常类型（核心驱动项）", fontsize=title_fs, ha="left", va="center", color="#000000")
    col1_items = [
        ("amp", "幅值增强", True),
        ("del", "深度下坠", True),
        ("inframe", "局部偏移", False),
        ("missense", "点值漂移", False),
    ]
    col2_items = [
        ("splice", "边界异常", False),
        ("trunc", "信号截断", False),
        ("fusion", "耦合重组", False),
    ]
    for idx, (key, lbl, is_full) in enumerate(col1_items):
        yy = y_leg_title - 0.032 - idx * leg_dy
        if is_full:
            ax.add_patch(Rectangle((gx_leg1_a, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors[key], edgecolor="none"))
        else:
            ax.add_patch(Rectangle((gx_leg1_a, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors["bg"], edgecolor="none"))
            ax.add_patch(Rectangle((gx_leg1_a, yy - 0.21 * sw_h), sw_w, 0.42 * sw_h, facecolor=colors[key], edgecolor="none"))
        ax.text(gx_leg1_a + sw_w + 0.0045, yy, lbl, fontsize=leg_fs, ha="left", va="center", color="#000000")

    for idx, (key, lbl, is_full) in enumerate(col2_items):
        yy = y_leg_title - 0.032 - idx * leg_dy
        ax.add_patch(Rectangle((gx_leg1_b, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors["bg"], edgecolor="none"))
        ax.add_patch(Rectangle((gx_leg1_b, yy - 0.21 * sw_h), sw_w, 0.42 * sw_h, facecolor=colors[key], edgecolor="none"))
        ax.text(gx_leg1_b + sw_w + 0.0045, yy, lbl, fontsize=leg_fs, ha="left", va="center", color="#000000")

    # Group 2: 采样类型
    gx_leg2 = 0.415
    ax.text(gx_leg2, y_leg_title, "采样类型", fontsize=title_fs, ha="left", va="center", color="#000000")
    for idx, (key, lbl) in enumerate([("s_evo", "演化态"), ("s_init", "初始态")]):
        yy = y_leg_title - 0.032 - idx * leg_dy
        ax.add_patch(Rectangle((gx_leg2, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors[key], edgecolor="none"))
        ax.text(gx_leg2 + sw_w + 0.0045, yy, lbl, fontsize=leg_fs, ha="left", va="center", color="#000000")

    # Group 3: 状态分型
    gx_leg3 = 0.495
    ax.text(gx_leg3, y_leg_title, "状态分型", fontsize=title_fs, ha="left", va="center", color="#000000")
    for idx, (key, lbl) in enumerate([("r_t1", "类型 I"), ("r_t2", "类型 II"), ("r_t3", "类型 III")]):
        yy = y_leg_title - 0.032 - idx * leg_dy
        ax.add_patch(Rectangle((gx_leg3, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors[key], edgecolor="none"))
        ax.text(gx_leg3 + sw_w + 0.0045, yy, lbl, fontsize=leg_fs, ha="left", va="center", color="#000000")

    # Group 4: 对称状态
    gx_leg4 = 0.594
    ax.text(gx_leg4, y_leg_title, "对称状态", fontsize=title_fs, ha="left", va="center", color="#000000")
    for idx, (key, lbl) in enumerate([("l_yes", "已触发"), ("l_no", "未触发")]):
        yy = y_leg_title - 0.032 - idx * leg_dy
        ax.add_patch(Rectangle((gx_leg4, yy - 0.5 * sw_h), sw_w, sw_h, facecolor=colors[key], edgecolor="none"))
        ax.text(gx_leg4 + sw_w + 0.0045, yy, lbl, fontsize=leg_fs, ha="left", va="center", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    _draw_figure(out_png)


if __name__ == "__main__":
    main()
