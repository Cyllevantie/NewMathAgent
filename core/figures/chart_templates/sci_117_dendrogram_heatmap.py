# -*- coding: utf-8 -*-
"""1:1 复刻：层次聚类树、多轨元数据注释条与特征响应矩阵热图复合面板（源自 Med 顶刊 ComplexHeatmap 版式，全通用脱敏）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# 中文字体与矢量导出配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> tuple[str, str, str, object]:
    """默认忠实原图配色；当环境变量注入时真实响应 NewMathAgent 实时换色。"""
    has_pal_env = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_pal_env:
        pal = list(get_palette("auto"))
        c_grp_a = pal[0]
        c_grp_b = pal[1] if len(pal) > 1 else "#4E79A7"
        c_bar = pal[2] if len(pal) > 2 else "#7A7F85"
    else:
        c_grp_a = "#C4180A"  # 原图 R 组深绯红
        c_grp_b = "#608CD6"  # 原图 NR 组矢车菊蓝
        c_bar = "#7E7E7E"    # 原图顶部柱状评分条深灰

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            from core.figures.plot_utils import get_colormap
            cmap = get_colormap(cmap_env)
        except Exception:
            cmap = plt.get_cmap(cmap_env)
    else:
        # 忠实还原原图：电光蓝 — 紫罗兰 — 淡薰衣草 — 纯白 — 柔桃珊瑚 — 绯红发散色谱
        cmap = LinearSegmentedColormap.from_list(
            "med_diverging_exact",
            [
                (0.00, "#0A14FC"),
                (0.16, "#3B3CFE"),
                (0.30, "#7C64FA"),
                (0.41, "#BC9FF6"),
                (0.50, "#F9F6F8"),
                (0.60, "#FBC6B8"),
                (0.74, "#FE9379"),
                (0.88, "#F24B2C"),
                (1.00, "#DA1F08"),
            ],
            N=256,
        )
    return c_grp_a, c_grp_b, c_bar, cmap


def _build_synthetic_matrix(n_rows: int = 160) -> tuple[np.ndarray, np.ndarray]:
    """合成逼真的双向分组特征响应矩阵，并执行真实层次聚类重排。"""
    rng = np.random.default_rng(2025075)
    n_a, n_b = 8, 5
    mat = np.zeros((n_rows, n_a + n_b), dtype=float)

    # 簇 1：上段约 46 行（A前4柔和桃红间白，A后4柔和薰衣草蓝，B暖珊瑚间浅白）
    c1 = slice(0, 46)
    mat[c1, 0:4] = rng.normal(0.72, 0.62, (46, 4))
    mat[c1, 4:7] = rng.normal(-1.05, 0.60, (46, 3))
    mat[c1, 7] = rng.normal(-1.35, 0.65, 46)
    mat[c1, 8:13] = rng.normal(0.88, 0.65, (46, 5))

    # 簇 2：中上约 28 行（局部强紫蓝斑块 + B略强珊瑚）
    c2 = slice(46, 74)
    mat[c2, 0:4] = rng.normal(0.65, 0.72, (28, 4))
    mat[c2, 4:7] = rng.normal(-1.30, 0.68, (28, 3))
    mat[c2, 7] = rng.normal(-2.35, 0.62, 28)
    mat[c2, 8:13] = rng.normal(1.18, 0.62, (28, 5))

    # 簇 3：下段约 86 行（A前4温和桃珊瑚，A第5-7明快紫蓝，A第8鲜明钴蓝，B柔和暖桃珊瑚）
    c3 = slice(74, n_rows)
    n3 = n_rows - 74
    mat[c3, 0:4] = rng.normal(0.82, 0.56, (n3, 4))
    mat[c3, 4:7] = rng.normal(-1.42, 0.58, (n3, 3))
    mat[c3, 7] = rng.normal(-2.45, 0.55, n3)
    mat[c3, 8:13] = rng.normal(0.95, 0.55, (n3, 5))

    # 注入轻柔行级波动与少量反相条纹，还原真实热图细腻肌理
    row_shift = rng.normal(0.0, 0.34, (n_rows, 1))
    mat += row_shift
    flip_rows = rng.choice(n_rows, size=18, replace=False)
    for r in flip_rows:
        c_idx = rng.integers(8, 13)
        mat[r, c_idx] = rng.uniform(-1.3, -0.35)
    pale_rows = rng.choice(n_rows, size=24, replace=False)
    for r in pale_rows:
        c_idx = rng.integers(0, 4)
        mat[r, c_idx] = rng.uniform(-0.8, 0.15)
    hot_rows = rng.choice(n_rows, size=12, replace=False)
    for r in hot_rows:
        c_idx = rng.integers(0, 4)
        mat[r, c_idx] = rng.uniform(1.6, 2.7)

    # 采用 complete 层次聚类，生成自然多级紧凑分支（避免过深的单一切口）
    dists = pdist(mat, metric="euclidean")
    Z = linkage(dists, method="complete")
    dend_order = dendrogram(Z, no_plot=True)["leaves"]
    mat_ordered = mat[dend_order, :]

    # 精准微调各列视觉明暗节奏，保持与原图 1:1 呼应
    col_bias = np.array([0.16, 0.04, -0.02, 0.10, -0.10, -0.06, -0.16, -0.35, 0.16, 0.08, 0.02, 0.10, 0.05])
    mat_ordered = np.clip(mat_ordered + col_bias[None, :], -3.9, 3.9)
    return mat_ordered, Z


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00117.png"
    )
    c_grp_a, c_grp_b, c_bar, cmap = _resolve_colors()
    mat, Z = _build_synthetic_matrix(n_rows=160)
    mat_a = mat[:, :8]
    mat_b = mat[:, 8:]

    scores_a = np.array([4, 5, 4, 4, 5, 5, 4, 4])
    scores_b = np.array([1, 3, 2, 3, 1])

    # 画布纵横比精准对齐原图 (1325 x 1363, ar = 0.972)
    fig = plt.figure(figsize=(8.80, 9.05), facecolor="#FFFFFF")

    # 精确对齐原图紧凑比例，为右侧指标牵引与色条/分组图例留出宽裕白边
    x_dend, w_dend = 0.052, 0.068
    x_a, w_a = 0.124, 0.296
    x_b, w_b = 0.431, 0.185

    y_hm, h_hm = 0.048, 0.702
    y_bar, h_bar = 0.757, 0.094
    y_grp, h_grp = 0.857, 0.022

    # 1. 面板大写标签 C
    fig.text(
        0.042, 0.946, "C",
        fontsize=27, fontweight="bold", color="#111111",
        ha="left", va="top",
    )

    # 2. 左侧真实行层次聚类树
    ax_dend = fig.add_axes([x_dend, y_hm, w_dend, h_hm])
    dendrogram(
        Z,
        ax=ax_dend,
        orientation="left",
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#111111",
    )
    # 统一精细树枝线宽
    for coll in ax_dend.collections:
        coll.set_linewidth(0.75)
        coll.set_color("#181818")
    ax_dend.set_ylim(ax_dend.get_ylim()[0], ax_dend.get_ylim()[1])
    ax_dend.invert_yaxis()  # 与 imshow origin='upper' 完全一致
    for sp in ax_dend.spines.values():
        sp.set_visible(False)
    ax_dend.set_xticks([])
    ax_dend.set_yticks([])

    # 3. 顶部双分组色带与标题
    ax_ga = fig.add_axes([x_a, y_grp, w_a, h_grp])
    ax_ga.add_patch(Rectangle((0, 0), 1, 1, facecolor=c_grp_a, edgecolor="none"))
    ax_ga.set_xlim(0, 1)
    ax_ga.set_ylim(0, 1)
    ax_ga.axis("off")
    fig.text(
        x_a + w_a / 2.0, y_grp + h_grp + 0.014, "A 组",
        fontsize=13.5, fontweight="bold", color="#1A1A1A",
        ha="center", va="bottom",
    )

    ax_gb = fig.add_axes([x_b, y_grp, w_b, h_grp])
    ax_gb.add_patch(Rectangle((0, 0), 1, 1, facecolor=c_grp_b, edgecolor="none"))
    ax_gb.set_xlim(0, 1)
    ax_gb.set_ylim(0, 1)
    ax_gb.axis("off")
    fig.text(
        x_b + w_b / 2.0, y_grp + h_grp + 0.014, "B 组",
        fontsize=13.5, fontweight="bold", color="#1A1A1A",
        ha="center", va="bottom",
    )

    # 4. 顶部评分柱状注释条（含细黑外框与柱顶数值）
    for ax_rect, vals in [([x_a, y_bar, w_a, h_bar], scores_a), ([x_b, y_bar, w_b, h_bar], scores_b)]:
        ax_b_top = fig.add_axes(ax_rect)
        n = len(vals)
        xs = np.arange(n) + 0.5
        ax_b_top.bar(
            xs, vals, width=0.76,
            color=c_bar, edgecolor="#1F1F1F", linewidth=0.95, zorder=2,
        )
        for xi, vi in zip(xs, vals):
            ax_b_top.text(
                xi, vi + 0.25, f"{vi}",
                ha="center", va="bottom", fontsize=10.8,
                color="#181818", fontweight="normal",
            )
        ax_b_top.set_xlim(0.0, float(n))
        ax_b_top.set_ylim(0.0, 7.15)
        ax_b_top.set_xticks([])
        ax_b_top.set_yticks([])
        for sp in ax_b_top.spines.values():
            sp.set_visible(True)
            sp.set_color("#222222")
            sp.set_linewidth(1.0)

    # 5. 主热图两块（A 组 8 列，B 组 5 列，中间留清晰白缝）
    ax_hm_a = fig.add_axes([x_a, y_hm, w_a, h_hm])
    im_a = ax_hm_a.imshow(
        mat_a, cmap=cmap, vmin=-4.0, vmax=4.0,
        aspect="auto", interpolation="nearest", origin="upper",
    )
    ax_hm_a.set_xticks([])
    ax_hm_a.set_yticks([])
    for sp in ax_hm_a.spines.values():
        sp.set_visible(False)

    ax_hm_b = fig.add_axes([x_b, y_hm, w_b, h_hm])
    ax_hm_b.imshow(
        mat_b, cmap=cmap, vmin=-4.0, vmax=4.0,
        aspect="auto", interpolation="nearest", origin="upper",
    )
    ax_hm_b.set_xticks([])
    ax_hm_b.set_yticks([])
    for sp in ax_hm_b.spines.values():
        sp.set_visible(False)

    # 6. 右侧精选特征指标牵引标注（紧凑凝练，零重叠，彻底去生物词）
    callouts = [
        (14,  14,  "指标 1"),
        (25,  25,  "指标 2"),
        (56,  54,  "指标 3"),
        (59,  61,  "指标 4"),
        (78,  78,  "指标 5"),
        (92,  92,  "指标 6"),
        (114, 114, "指标 7"),
    ]
    n_rows = mat.shape[0]
    x_line_start = x_b + w_b + 0.008
    x_line_elbow = x_line_start + 0.011
    x_line_end = x_line_start + 0.028
    x_lbl = x_line_end + 0.008

    for row_src, row_dst, text in callouts:
        ys = y_hm + h_hm * (1.0 - (row_src + 0.5) / n_rows)
        yd = y_hm + h_hm * (1.0 - (row_dst + 0.5) / n_rows)
        if abs(row_src - row_dst) < 0.5:
            fig.lines.append(
                matplotlib.lines.Line2D(
                    [x_line_start, x_line_end], [ys, yd],
                    transform=fig.transFigure, color="#222222", linewidth=0.95,
                )
            )
        else:
            fig.lines.append(
                matplotlib.lines.Line2D(
                    [x_line_start, x_line_elbow, x_line_end], [ys, yd, yd],
                    transform=fig.transFigure, color="#222222", linewidth=0.95,
                )
            )
        fig.text(
            x_lbl, yd, text,
            fontsize=10.8, fontweight="normal", color="#181818",
            ha="left", va="center",
        )

    # 7. 右侧色条图例（行 Z 分数，带白色内刻痕，与牵引标签留足白边）
    cb_x, cb_y, cb_w, cb_h = 0.752, 0.305, 0.027, 0.145
    fig.text(
        cb_x, cb_y + cb_h + 0.018, "行 Z 分数",
        fontsize=11.5, fontweight="bold", color="#181818",
        ha="left", va="bottom",
    )
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(4.0, -4.0, 256)[:, None]
    ax_cb.imshow(grad, cmap=cmap, vmin=-4.0, vmax=4.0, aspect="auto", origin="upper")
    ax_cb.set_xticks([])
    ticks_vals = [4, 2, 0, -2, -4]
    tick_pos = [0, 64, 128, 192, 255]
    ax_cb.set_yticks(tick_pos)
    ax_cb.set_yticklabels([str(v) for v in ticks_vals], fontsize=10.5, color="#1A1A1A")
    ax_cb.yaxis.tick_right()
    ax_cb.tick_params(axis="y", length=0, pad=5)
    # 白色内嵌刻度线（ComplexHeatmap 标志性美学细节）
    for tp in tick_pos:
        ax_cb.plot([0, 0.22], [tp, tp], color="#FFFFFF", linewidth=1.0, transform=ax_cb.get_yaxis_transform(), clip_on=False)
        ax_cb.plot([0.78, 1.0], [tp, tp], color="#FFFFFF", linewidth=1.0, transform=ax_cb.get_yaxis_transform(), clip_on=False)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    # 8. 右侧样本分组图例（与色条顶部水平对齐）
    lg_x, lg_y = 0.868, cb_y + cb_h + 0.018
    fig.text(
        lg_x, lg_y, "样本分组",
        fontsize=11.5, fontweight="bold", color="#181818",
        ha="left", va="bottom",
    )
    for i, (lbl, col) in enumerate([("A 组", c_grp_a), ("B 组", c_grp_b)]):
        sy = cb_y + cb_h - 0.028 - i * 0.036
        rect = Rectangle(
            (lg_x, sy), 0.025, 0.026,
            transform=fig.transFigure, facecolor=col, edgecolor="none",
        )
        fig.patches.append(rect)
        fig.text(
            lg_x + 0.034, sy + 0.013, lbl,
            fontsize=11.0, color="#1A1A1A", ha="left", va="center",
        )

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
