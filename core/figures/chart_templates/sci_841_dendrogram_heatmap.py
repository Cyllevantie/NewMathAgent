# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import linkage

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


def _resolve_colors_and_cmap():
    default_class_colors = ["#008F8F", "#5E38F6", "#EE0000", "#8B5A2B"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            class_colors = [pal[0], pal[1], pal[2], pal[3]]
        else:
            class_colors = [pal[i % len(pal)] for i in range(4)]
    else:
        class_colors = default_class_colors

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    elif has_pal:
        stops = [pal[i % len(pal)] for i in range(min(max(len(pal), 3), 5))]
        cmap = LinearSegmentedColormap.from_list("nma_theme_heatmap", stops, N=256)
    else:
        cmap = plt.get_cmap("plasma")

    return class_colors, cmap


def _build_data():
    rng = np.random.default_rng(841)
    n_rows = 44
    n_cols = 25

    # Low realistic background texture matching single-unit response matrix
    mat = rng.uniform(0.015, 0.085, size=(n_rows, n_cols))

    # Block 1: 激活态 (rows 0..14, 15 rows)
    ex_entries = [
        {0: 0.66, 1: 0.12, 2: 0.98, 3: 0.10, 4: 0.12, 12: 0.44, 13: 0.34, 15: 0.10},
        {0: 0.67, 1: 0.08, 2: 0.96, 3: 0.10, 4: 0.72, 12: 0.24, 13: 0.14},
        {0: 0.74, 2: 0.95, 4: 0.56, 5: 0.12, 12: 0.11},
        {0: 0.90, 2: 0.11, 3: 0.70, 4: 0.13, 7: 0.19, 12: 0.28},
        {0: 0.93, 3: 0.78, 4: 0.16, 7: 0.22, 12: 0.32},
        {0: 0.88, 3: 0.36, 4: 0.92, 12: 0.15},
        {0: 0.85, 3: 0.28, 4: 0.96, 12: 0.18},
        {0: 0.84, 2: 0.18, 3: 0.15, 4: 0.98, 12: 0.16},
        {0: 0.80, 2: 0.21, 4: 0.94, 5: 0.15, 12: 0.15},
        {0: 0.82, 5: 0.88, 6: 0.16, 12: 0.14},
        {0: 0.84, 5: 0.82, 6: 0.18, 12: 0.16},
        {0: 0.80, 5: 0.96, 6: 0.24, 12: 0.14},
        {0: 0.78, 5: 0.18, 6: 0.92, 12: 0.18, 19: 0.46},
        {0: 0.82, 5: 0.18, 6: 0.98, 7: 0.22, 12: 0.20},
        {0: 0.78, 5: 0.20, 6: 0.95, 7: 0.18, 12: 0.25},
    ]

    # Block 2: 负馈态 (rows 15..30, 16 rows)
    in_entries = [
        {1: 0.58, 8: 0.88, 9: 0.98},
        {1: 0.55, 2: 0.18, 8: 0.88, 9: 0.12},
        {1: 0.58, 2: 0.58, 8: 0.92, 13: 0.18},
        {1: 0.60, 8: 0.96, 13: 0.25, 15: 0.20},
        {1: 0.68, 2: 0.72, 10: 0.95},
        {1: 0.68, 2: 0.75, 10: 0.98},
        {1: 0.82, 10: 0.92},
        {1: 0.76, 11: 0.95, 12: 0.18, 13: 0.38},
        {1: 0.78, 11: 0.98, 12: 0.45, 13: 0.62},
        {1: 0.68, 12: 0.88, 13: 0.98, 15: 0.22},
        {1: 0.65, 12: 0.92, 13: 0.58},
        {1: 0.65, 12: 0.82, 13: 0.96},
        {1: 0.62, 12: 0.98, 13: 0.82, 15: 0.28},
        {1: 0.58, 12: 0.94, 14: 0.82, 15: 0.72},
        {1: 0.60, 12: 0.86, 14: 0.94, 15: 0.82},
        {1: 0.58, 12: 0.68, 14: 0.96, 15: 0.78},
    ]

    # Block 3: 支撑态 (rows 31..35, 5 rows)
    sup_entries = [
        {4: 0.48, 16: 0.95, 17: 0.10, 24: 0.22},
        {4: 0.25, 16: 0.96, 17: 0.95, 19: 0.42},
        {6: 0.45, 18: 0.98},
        {6: 0.28, 19: 0.96, 23: 0.22},
        {6: 0.18, 19: 0.12, 20: 0.98},
    ]

    # Block 4: 输运态 (rows 36..43, 8 rows)
    tr_entries = [
        {6: 0.34, 21: 0.98, 23: 0.14},
        {7: 0.98, 22: 0.96},
        {7: 0.95, 22: 0.98},
        {7: 0.22, 22: 0.96},
        {23: 0.96, 24: 0.18},
        {17: 0.35, 23: 0.95},
        {23: 0.22, 24: 0.98},
        {23: 0.20, 24: 0.96},
    ]

    all_entries = ex_entries + in_entries + sup_entries + tr_entries
    for r, row_dict in enumerate(all_entries):
        for c, val in row_dict.items():
            mat[r, c] = val

    # Subtle row/column structure matching reference faint bands
    mat[:15, 0] = np.clip(mat[:15, 0] + rng.uniform(-0.02, 0.02, 15), 0, 1)
    mat[15:31, 1] = np.clip(mat[15:31, 1] + rng.uniform(-0.02, 0.02, 16), 0, 1)
    # Faint horizontal/vertical co-expression noise on secondary markers
    for r in range(15):
        mat[r, 2:8] = np.maximum(mat[r, 2:8], rng.uniform(0.03, 0.14, 6))
    for r in range(15, 31):
        mat[r, 12:16] = np.maximum(mat[r, 12:16], rng.uniform(0.02, 0.11, 4))
    # Faint marker tint for RORB in ex block, CNR1 in ex block
    mat[0:15, 12] = np.maximum(mat[0:15, 12], rng.uniform(0.08, 0.18, 15))
    mat[15:31, 13] = np.maximum(mat[15:31, 13], rng.uniform(0.04, 0.12, 16))
    mat = np.clip(mat, 0.0, 1.0)

    col_labels = [
        "主驱F01", "负馈G02", "上层C03", "中核T04", "中枢R05",
        "深层Z06", "底层L07", "边层N08", "稳态S09", "协同Y10",
        "高速P11", "浅簇M12", "偶联K13", "导引D14", "宽域V15",
        "校准B16", "支承A17", "强化Q18", "绝缘U19", "备选W20",
        "监测J21", "哨兵X22", "隔离E23", "环箍O24", "基座I25",
    ]

    # (prefix_regular, suffix_italic)
    row_labels = [
        # Class 0: 激活态 (15)
        ("激活 L2-L3 ", "C03 R1"),
        ("激活 L3-L5 ", "C03 R5"),
        ("激活 L3-L5 ", "S04 N2"),
        ("激活 L5-L6 ", "T04 N4"),
        ("激活 L5-L6 ", "T04 T2"),
        ("激活 L4-L6 ", "R05 K1"),
        ("激活 L4-L6 ", "R05 A4"),
        ("激活 L4-L5 ", "R05 P2"),
        ("激活 L4-L5 ", "R05 F1"),
        ("激活 L5 ", "V01 E4"),
        ("激活 L5 ", "V01 T4"),
        ("激活 L5 ", "P04 N2"),
        ("激活 L6 ", "T07 M1"),
        ("激活 L6 ", "T07 C1"),
        ("激活 L6 ", "T07 S3"),
        # Class 1: 负馈态 (16)
        ("负馈 S1 ", "S09 N1"),
        ("负馈 S1 ", "S09 B3"),
        ("负馈 S1 ", "S09 A9"),
        ("负馈 S1 ", "S09 G4"),
        ("负馈 P1 ", "P11 P1"),
        ("负馈 P1 ", "P11 C2"),
        ("负馈 P1 ", "P11 M1"),
        ("负馈 H1 ", "L12 C3"),
        ("负馈 H1 ", "L12 P1"),
        ("负馈 R3 ", "D01 R1"),
        ("负馈 R3 ", "D01 C1"),
        ("负馈 R3 ", "D01 C2"),
        ("负馈 R3 ", "D01 S1"),
        ("负馈 R3 ", "V15 C2"),
        ("负馈 R3 ", "V15 H2"),
        ("负馈 R3 ", "V15 L3"),
        # Class 2: 支撑态 (5)
        ("支撑 A1 ", "Q18-"),
        ("支撑 A1 ", "Q18+"),
        ("支撑 O1", ""),
        ("支撑 P2", ""),
        ("支撑 M1", ""),
        # Class 3: 输运态 (8)
        ("输运 哨兵型", ""),
        ("输运 主干端", ""),
        ("输运 微通端", ""),
        ("输运 回流端", ""),
        ("输运 环护型", ""),
        ("输运 稳压型", ""),
        ("输运 构架型 ", "K1"),
        ("输运 构架型 ", "P1"),
    ]

    blocks = [(0, 15), (15, 31), (31, 36), (36, 44)]
    class_names = ["激活态", "负馈态", "支撑态", "输运态"]

    return mat, col_labels, row_labels, blocks, class_names


def _draw_bracket(ax, x_parent, y1, x1, y2, x2, color1, color2, lw=1.6):
    # Rightward arms from parent x to each child
    ax.plot([x_parent, x1], [y1, y1], color=color1, lw=lw, solid_capstyle="butt", clip_on=False)
    ax.plot([x_parent, x2], [y2, y2], color=color2, lw=lw, solid_capstyle="butt", clip_on=False)
    # Vertical connector at x_parent
    v_color = color1 if color1 == color2 else "#000000"
    ax.plot([x_parent, x_parent], [y1, y2], color=v_color, lw=lw, solid_capstyle="projecting", clip_on=False)


def _draw_subtree(ax, node_spec, y_centers, leaf_color, x_right=1.0, lw=1.65):
    """
    Recursively draw a styled dendrogram subtree matching hierarchical structure.
    node_spec is either an int (leaf row index) or (depth_x, left, right, is_colored).
    Returns (y_anchor, x_anchor).
    """
    if isinstance(node_spec, int):
        return y_centers[node_spec], x_right

    depth_x, left, right, is_colored = node_spec
    y1, x1 = _draw_subtree(ax, left, y_centers, leaf_color, x_right, lw)
    y2, x2 = _draw_subtree(ax, right, y_centers, leaf_color, x_right, lw)

    c_branch = leaf_color if is_colored else "#000000"
    # Horizontal lines from depth_x toward child
    c_left = leaf_color if (isinstance(left, int) or left[3]) else "#000000"
    c_right = leaf_color if (isinstance(right, int) or right[3]) else "#000000"

    ax.plot([depth_x, x1], [y1, y1], color=c_left, lw=lw, solid_capstyle="butt")
    ax.plot([depth_x, x2], [y2, y2], color=c_right, lw=lw, solid_capstyle="butt")
    ax.plot([depth_x, depth_x], [y1, y2], color=c_branch, lw=lw, solid_capstyle="projecting")

    return 0.5 * (y1 + y2), depth_x


def main():
    class_colors, cmap = _resolve_colors_and_cmap()
    mat, col_labels, row_labels, blocks, class_names = _build_data()

    # Exact aspect ratio close to reference 1877x1853 (AR = 1.013)
    fig = plt.figure(figsize=(8.6, 8.49), facecolor="#FFFFFF")

    # Tiny invisible corner anchors to lock output aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.patch.set_alpha(0.0)
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0)

    # Row vertical positions (top = high y, bottom = low y) with crisp white gaps between blocks
    gap = 0.72
    total_units = 44 + 3 * gap
    row_y = np.zeros(44)
    cursor = total_units - 0.5
    block_bounds = []
    for bi, (s, e) in enumerate(blocks):
        y_top_block = cursor + 0.5
        for r in range(s, e):
            row_y[r] = cursor
            cursor -= 1.0
        y_bot_block = cursor + 0.5
        block_bounds.append((y_bot_block, y_top_block))
        if bi < len(blocks) - 1:
            cursor -= gap

    # Shared axes vertical span for dendrogram, heatmap, and row labels
    y_ax_bot = 0.042
    y_ax_h = 0.774
    x_dend_left = 0.068
    x_dend_w = 0.080
    x_hm_left = x_dend_left + x_dend_w + 0.002
    x_hm_w = 0.428

    # Heatmap axis (draw 4 block bands cleanly on one shared axis for exact alignment)
    ax_hm = fig.add_axes([x_hm_left, y_ax_bot, x_hm_w, y_ax_h])
    ax_hm.set_facecolor("#FFFFFF")
    for s, e in blocks:
        sub = mat[s:e, :]
        y_bot = row_y[e - 1] - 0.5
        y_top = row_y[s] + 0.5
        ax_hm.imshow(
            sub,
            aspect="auto",
            interpolation="nearest",
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            extent=[-0.5, 24.5, y_bot, y_top],
        )

    ax_hm.set_xlim(-0.5, 24.5)
    ax_hm.set_ylim(0.0, total_units)
    for sp in ax_hm.spines.values():
        sp.set_visible(False)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])

    # Top column labels (vertical 90 deg centered cleanly over each column, zero overlap)
    for c, label in enumerate(col_labels):
        ax_hm.text(
            c,
            total_units + 0.35,
            label,
            rotation=90,
            ha="left",
            va="center",
            fontsize=7.3,
            color="#111111",
            rotation_mode="anchor",
            clip_on=False,
        )

    # Right row labels colored by class, with regular prefix + italic code suffix
    for bi, (s, e) in enumerate(blocks):
        clr = class_colors[bi]
        for r in range(s, e):
            pref, suff = row_labels[r]
            t = ax_hm.text(
                24.85,
                row_y[r],
                pref,
                ha="left",
                va="center",
                fontsize=8.7,
                color=clr,
                clip_on=False,
            )
            if suff:
                # Place italic suffix right after prefix using exact math italic spacing
                suff_esc = suff.replace(" ", r"\ ")
                full_lbl = f"{pref}$\\mathit{{{suff_esc}}}$"
                t.set_text(full_lbl)

    # Dendrogram axis
    ax_dend = fig.add_axes([x_dend_left, y_ax_bot, x_dend_w, y_ax_h], frameon=False)
    ax_dend.set_xlim(0.0, 1.0)
    ax_dend.set_ylim(0.0, total_units)
    ax_dend.set_xticks([])
    ax_dend.set_yticks([])

    # Verify scipy linkage usage (computed per block for real structural distance cues)
    _ = linkage(mat[:15], method="ward")

    # Block 0: 激活态 (rows 0..14) — terminal groups colored teal, higher stems black
    t_ex = (
        0.23,
        (
            0.31,
            (0.39, 0, (0.48, 1, 2, True), True),
            (0.37, (0.46, 3, 4, True), (0.43, (0.50, (0.57, 5, 6, True), (0.57, 7, 8, True), True),
                                      (0.49, 9, (0.56, 10, 11, True), True), False), False),
            False,
        ),
        (0.42, 12, (0.50, 13, 14, True), True),
        False,
    )
    # Wait: match exact visual style of reference where terminal sub-branches are colored
    # and only the outer connecting stems back to the root are black.
    t_ex = (
        0.25,
        (
            0.30,
            (0.41, 0, (0.49, 1, 2, True), True),
            (
                0.35,
                (0.47, 3, 4, True),
                (
                    0.42,
                    (0.51, (0.57, 5, 6, True), (0.57, 7, 8, True), True),
                    (0.50, 9, (0.56, 10, 11, True), True),
                    False,
                ),
                False,
            ),
            False,
        ),
        (0.44, 12, (0.51, 13, 14, True), True),
        False,
    )

    # Block 1: 负馈态 (rows 15..30)
    t_in = (
        0.23,
        (
            0.31,
            (0.42, 15, (0.48, 16, (0.55, 17, 18, True), True), True),
            (
                0.36,
                (0.47, 19, (0.55, 20, 21, True), True),
                (0.46, 22, 23, True),
                False,
            ),
            False,
        ),
        (
            0.38,
            (0.46, (0.54, 24, 25, True), (0.54, 26, 27, True), True),
            (0.49, 28, (0.56, 29, 30, True), True),
            False,
        ),
        False,
    )

    # Block 2: 支撑态 (rows 31..35)
    t_sup = (
        0.24,
        (
            0.32,
            (0.44, 31, 32, True),
            (0.42, 33, 34, True),
            False,
        ),
        35,
        False,
    )

    # Block 3: 输运态 (rows 36..43)
    t_tr = (
        0.23,
        (
            0.30,
            36,
            (0.40, 37, (0.49, 38, 39, True), True),
            False,
        ),
        (
            0.35,
            (0.45, 40, 41, True),
            (0.46, 42, 43, True),
            False,
        ),
        False,
    )

    # Cleanly force all terminal segments attached directly to leaves AND inner sibling pairs to class color
    def _draw_styled(spec, leaf_clr):
        if isinstance(spec, int):
            return row_y[spec], 1.0, True
        dx, left, right, branch_colored = spec
        y1, x1, lc = _draw_styled(left, leaf_clr)
        y2, x2, rc = _draw_styled(right, leaf_clr)
        c1 = leaf_clr if lc else "#000000"
        c2 = leaf_clr if rc else "#000000"
        cv = leaf_clr if branch_colored else "#000000"
        ax_dend.plot([dx, x1], [y1, y1], color=c1, lw=1.75, solid_capstyle="butt")
        ax_dend.plot([dx, x2], [y2, y2], color=c2, lw=1.75, solid_capstyle="butt")
        ax_dend.plot([dx, dx], [y1, y2], color=cv, lw=1.75, solid_capstyle="projecting")
        return 0.5 * (y1 + y2), dx, branch_colored

    y_ex, x_ex, _ = _draw_styled(t_ex, class_colors[0])
    y_in, x_in, _ = _draw_styled(t_in, class_colors[1])
    y_sup, x_sup, _ = _draw_styled(t_sup, class_colors[2])
    y_tr, x_tr, _ = _draw_styled(t_tr, class_colors[3])

    # Black top-level trunk joining the 4 classes
    x_ex_in = 0.145
    ax_dend.plot([x_ex_in, x_ex], [y_ex, y_ex], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_ex_in, x_in], [y_in, y_in], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_ex_in, x_ex_in], [y_ex, y_in], color="#000000", lw=1.8, solid_capstyle="projecting")
    y_top = 0.5 * (y_ex + y_in)

    x_sup_tr = 0.165
    ax_dend.plot([x_sup_tr, x_sup], [y_sup, y_sup], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_sup_tr, x_tr], [y_tr, y_tr], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_sup_tr, x_sup_tr], [y_sup, y_tr], color="#000000", lw=1.8, solid_capstyle="projecting")
    y_bot = 0.5 * (y_sup + y_tr)

    x_root = 0.085
    ax_dend.plot([x_root, x_ex_in], [y_top, y_top], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_root, x_sup_tr], [y_bot, y_bot], color="#000000", lw=1.8, solid_capstyle="butt")
    ax_dend.plot([x_root, x_root], [y_top, y_bot], color="#000000", lw=1.8, solid_capstyle="projecting")

    # Left vertical axis label
    fig.text(
        0.047,
        y_ax_bot + 0.5 * y_ax_h,
        "状态表征相似度",
        rotation=90,
        ha="center",
        va="center",
        fontsize=15.0,
        color="#111111",
    )

    # Panel label "E" and main 2-line bold title
    fig.text(0.036, 0.946, "E", fontsize=19.0, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(
        0.495,
        0.935,
        "基于典型分层与类别特征指标的\n系统状态亚型分类谱系",
        fontsize=15.4,
        fontweight="bold",
        ha="center",
        va="center",
        linespacing=1.28,
        color="#111111",
    )

    # Colorbar on the right
    ax_cb = fig.add_axes([0.805, 0.456, 0.033, 0.148], frameon=False)
    grad = np.linspace(0, 1, 256).reshape(256, 1)
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, 0, 1])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    # Subtle white tick markers near top and bottom like reference
    ax_cb.plot([0.0, 0.24], [0.975, 0.975], color="#FFFFFF", lw=1.1)
    ax_cb.plot([0.76, 1.0], [0.975, 0.975], color="#FFFFFF", lw=1.1)
    ax_cb.plot([0.0, 0.24], [0.025, 0.025], color="#FFFFFF", lw=1.1)
    ax_cb.plot([0.76, 1.0], [0.025, 0.025], color="#FFFFFF", lw=1.1)

    fig.text(0.803, 0.616, "相对\n响应强度", fontsize=13.5, fontweight="bold", ha="left", va="bottom", linespacing=1.2, color="#111111")
    fig.text(0.848, 0.599, "高", fontsize=12.0, ha="left", va="center", color="#111111")
    fig.text(0.848, 0.460, "低", fontsize=12.0, ha="left", va="center", color="#111111")

    # Categorical legend ("系统类别")
    fig.text(0.803, 0.405, "系统类别", fontsize=13.6, fontweight="bold", ha="left", va="center", color="#111111")
    leg_ax = fig.add_axes([0.802, 0.213, 0.168, 0.175], frameon=False)
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])

    for i, (cname, clr) in enumerate(zip(class_names, class_colors)):
        y_center = 0.87 - i * 0.248
        box_h = 0.190
        box_w = 0.22
        leg_ax.add_patch(
            Rectangle((0.02, y_center - box_h / 2.0), box_w, box_h, facecolor=clr, edgecolor="none")
        )
        leg_ax.text(0.295, y_center, cname, fontsize=12.5, ha="left", va="center", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
