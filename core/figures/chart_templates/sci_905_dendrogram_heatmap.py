# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, to_hex
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from scipy.cluster.hierarchy import linkage
from scipy.spatial.distance import pdist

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


def _hex_list(n: int, defaults: list[str]) -> list[str]:
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if not has_pal:
        return defaults[:n]
    pal = list(get_palette("auto"))
    if not pal:
        return defaults[:n]
    out = [to_hex(pal[i % len(pal)]) for i in range(n)]
    return out


def _build_col_cmaps(custom_cmap_name: str):
    if custom_cmap_name:
        cm_main = plt.get_cmap(custom_cmap_name)
        cm_sim = plt.get_cmap(custom_cmap_name)
        return cm_main, cm_sim
    cm_main = LinearSegmentedColormap.from_list(
        "density_gray",
        [
            (0.00, "#FFFFFF"),
            (0.18, "#EDEDEA"),
            (0.36, "#C6C4C6"),
            (0.56, "#86868E"),
            (0.78, "#4C535C"),
            (1.00, "#14161A"),
        ],
    )
    cm_sim = LinearSegmentedColormap.from_list(
        "motif_sim",
        [
            (0.00, "#FFFFFF"),
            (0.06, "#FFFDF6"),
            (0.16, "#FCE8C5"),
            (0.28, "#F5CCA5"),
            (0.42, "#F29659"),
            (0.58, "#EB3A36"),
            (0.74, "#A01D38"),
            (0.87, "#28225E"),
            (1.00, "#0C0C1A"),
        ],
    )
    return cm_main, cm_sim


def _gen_signal_block(rng: np.random.Generator, n_rows: int, n_cols: int, is_top: bool):
    """生成带竖向条纹和中心强峰的超密信号矩阵。"""
    x = np.linspace(-500.0, 500.0, n_cols)
    mat = np.zeros((n_rows, n_cols), dtype=float)

    for r in range(n_rows):
        frac = r / max(n_rows - 1, 1)
        if is_top:
            if frac < 0.56:
                sigma = rng.uniform(22.0, 95.0)
                amp = rng.uniform(2.6, 5.2)
            elif frac < 0.72:
                sigma = rng.uniform(30.0, 140.0)
                amp = rng.uniform(1.8, 4.9)
            else:
                sigma = rng.uniform(18.0, 75.0)
                amp = rng.uniform(1.6, 4.8)
        else:
            if frac < 0.695:
                sigma = rng.uniform(18.0, 88.0)
                amp = rng.uniform(1.8, 5.2)
                if rng.random() < 0.16:
                    sigma = rng.uniform(75.0, 195.0)
                    amp = rng.uniform(1.1, 2.7)
            else:
                sigma = rng.uniform(20.0, 115.0)
                amp = rng.uniform(1.6, 4.8)

        profile = amp * np.exp(-0.5 * (x / sigma) ** 2)
        # 添加清晰的离散细条纹结构（模拟单碱基/高频周期性峰位响应）
        stripe_freq = rng.uniform(0.14, 0.42)
        stripe_phase = rng.uniform(0.0, 2.0 * np.pi)
        modulation = 0.65 + 0.55 * np.sin(stripe_freq * x + stripe_phase)
        noise = rng.normal(0.0, 0.22, size=n_cols)
        row_vals = profile * modulation + noise * np.exp(-0.5 * (x / (sigma * 2.2)) ** 2)

        # 稀疏远端噪点（宽跨度弱响应带）
        if rng.random() < 0.35:
            far_amp = rng.uniform(0.5, 1.5)
            far_sigma = rng.uniform(130.0, 290.0)
            far_mask = rng.random(n_cols) < rng.uniform(0.18, 0.45)
            row_vals[far_mask] += far_amp * np.exp(-0.5 * (x[far_mask] / far_sigma) ** 2)

        # 偶尔几行在中心极宽或偏暗，增强真实异质性
        if rng.random() < 0.08:
            row_vals *= rng.uniform(0.35, 0.72)

        mat[r] = np.clip(row_vals, 0.0, 5.0)

    # 偶发局部密集垂直高带
    for _ in range(max(4, n_rows // 32)):
        r0 = int(rng.integers(0, max(1, n_rows - 14)))
        rh = int(rng.integers(4, 15))
        r1 = min(n_rows, r0 + rh)
        sw = rng.uniform(28.0, 120.0)
        sa = rng.uniform(1.5, 4.0)
        band = sa * np.exp(-0.5 * (x / sw) ** 2)
        mat[r0:r1] = np.clip(0.55 * mat[r0:r1] + 0.65 * band[None, :], 0.0, 5.0)

    # 零值阈值清理，保留纯白背景感
    mat[mat < 0.28] = 0.0
    return mat


def _gen_ann_strips(rng: np.random.Generator, n_rows: int, is_top: bool):
    """生成左两侧离散注释条（0..3）。"""
    if is_top:
        ev = rng.choice([0, 1, 2, 3], size=n_rows, p=[0.18, 0.34, 0.26, 0.22])
        ic = rng.choice([0, 1, 2, 3], size=n_rows, p=[0.14, 0.24, 0.34, 0.28])
    else:
        ev = rng.choice([0, 1, 2, 3], size=n_rows, p=[0.12, 0.28, 0.34, 0.26])
        ic = rng.choice([0, 1, 2, 3], size=n_rows, p=[0.18, 0.30, 0.32, 0.20])
    # 略微按邻近小块聚类使视觉更接近真实热图
    for arr in (ev, ic):
        for _ in range(n_rows // 10):
            s = int(rng.integers(0, max(1, n_rows - 4)))
            ln = int(rng.integers(2, 5))
            arr[s : min(n_rows, s + ln)] = arr[s]
    return ev, ic


def _draw_logo_axes(ax, rows: list[tuple[str, list[list[tuple[str, float]]]]], sym_colors: dict[str, str],
                    label_fs: float = 5.8, max_pos: int = 12, label_w: float = 0.24):
    """使用矢量 TextPath 绘制高质量、无基因术语的符号序列徽标栈。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#2C6E9B")
        sp.set_linewidth(0.85)
    ax.set_facecolor("#FFFFFF")

    n_rows = len(rows)
    pad_y = 0.045
    usable_h = 1.0 - 2.0 * pad_y
    row_h = usable_h / n_rows
    slot_x0 = label_w + 0.02
    slot_w = (0.98 - slot_x0) / max_pos

    # 缓存字母原始路径与外接框，避免重复构建
    tp_cache: dict[str, tuple[TextPath, float, float, float, float]] = {}
    for ch in sym_colors:
        tp = TextPath((0, 0), ch, size=1.0, prop={"family": "DejaVu Sans", "weight": "bold"})
        bb = tp.get_extents()
        tp_cache[ch] = (tp, bb.x0, bb.y0, bb.width, bb.height)

    for r_idx, (lbl, cols) in enumerate(rows):
        y_top = 1.0 - pad_y - r_idx * row_h
        y_bot = y_top - row_h
        y_mid = 0.5 * (y_top + y_bot)

        ax.text(
            label_w - 0.015,
            y_mid,
            lbl,
            ha="right",
            va="center",
            fontsize=label_fs,
            color="#111111",
        )

        # 微弱基线提升对齐感
        glyph_bot = y_bot + 0.14 * row_h
        glyph_h_max = row_h * 0.72
        n_cols = len(cols)
        offset_cols = max(0, (max_pos - n_cols) // 2) if n_cols < max_pos else 0

        for c_idx, stack in enumerate(cols):
            if not stack:
                continue
            x0 = slot_x0 + (offset_cols + c_idx) * slot_w
            x_pad = 0.05 * slot_w
            gw = slot_w * 0.90
            cur_y = glyph_bot
            for ch, h_frac in stack:
                if h_frac <= 0.025 or ch not in tp_cache:
                    continue
                tp, bx0, by0, bw, bh = tp_cache[ch]
                target_h = glyph_h_max * h_frac
                trans = (
                    Affine2D()
                    .translate(-bx0, -by0)
                    .scale(gw / max(bw, 1e-6), target_h / max(bh, 1e-6))
                    .translate(x0 + x_pad, cur_y)
                    + ax.transData
                )
                patch = PathPatch(tp, transform=trans, facecolor=sym_colors[ch], edgecolor="none", lw=0.0)
                ax.add_patch(patch)
                cur_y += target_h


def _make_logo_row(rng: np.random.Generator, length: int, core: str, core_start: int,
                   sym_alpha: tuple[str, str, str, str]):
    """基于核心模式生成带微量随机扰动的符号堆叠列。"""
    cols: list[list[tuple[str, float]]] = []
    for i in range(length):
        if core_start <= i < core_start + len(core):
            ch_main = core[i - core_start]
            if ch_main == ".":
                h1 = rng.uniform(0.06, 0.22)
                c1 = sym_alpha[int(rng.integers(0, 4))]
                cols.append([(c1, h1)])
            else:
                h_main = rng.uniform(0.62, 0.96)
                stack = []
                if rng.random() < 0.35:
                    other = sym_alpha[int(rng.integers(0, 4))]
                    if other != ch_main:
                        stack.append((other, rng.uniform(0.06, 0.16)))
                stack.append((ch_main, min(h_main, 0.98 - sum(v for _, v in stack))))
                cols.append(stack)
        else:
            r = rng.random()
            if r < 0.50:
                cols.append([])
            elif r < 0.85:
                c1 = sym_alpha[int(rng.integers(0, 4))]
                cols.append([(c1, rng.uniform(0.07, 0.24))])
            else:
                idxs = rng.choice(4, size=2, replace=False)
                cols.append([
                    (sym_alpha[int(idxs[0])], rng.uniform(0.06, 0.14)),
                    (sym_alpha[int(idxs[1])], rng.uniform(0.08, 0.20)),
                ])
    return cols


def _build_similarity_matrix(rng: np.random.Generator, n: int):
    """构建上三角基序相似度矩阵，含显著集群块与对角线。"""
    mat = np.zeros((n, n), dtype=float)

    # 低强度背景稀疏相关性（主要集中在左上区域）
    bg = rng.exponential(0.045, size=(n, n))
    bg_mask = rng.random((n, n)) < 0.22
    mat[bg_mask] = np.clip(bg[bg_mask], 0.0, 0.24)

    # 大面积中等橘黄块（对应左上聚类大簇，x=0.14..0.41）
    b_lo, b_hi = int(0.14 * n), int(0.41 * n)
    for i in range(b_lo, b_hi):
        for j in range(i + 1, b_hi):
            if rng.random() < 0.72:
                mat[i, j] = max(mat[i, j], rng.uniform(0.10, 0.42))
    # 上方横带稀疏橘点
    for i in range(int(0.02 * n), b_lo):
        for j in range(int(0.28 * n), int(0.42 * n)):
            if rng.random() < 0.62:
                mat[i, j] = max(mat[i, j], rng.uniform(0.08, 0.34))

    # 右侧稀疏垂直条纹
    for j in range(int(0.50 * n), n):
        if rng.random() < 0.22:
            strength = rng.uniform(0.12, 0.32)
            for i in range(0, min(j, int(0.65 * n))):
                if rng.random() < 0.28:
                    mat[i, j] = max(mat[i, j], strength * rng.uniform(0.5, 1.15))

    # 强化 7 个蓝框标注子簇
    clusters = [
        (0.070, 0.095, 0.42, 0.86),   # 簇A
        (0.235, 0.255, 0.45, 0.84),   # 簇B
        (0.360, 0.415, 0.28, 0.72),   # 簇C（醒目橘紫块）
        (0.618, 0.635, 0.38, 0.78),   # 簇D
        (0.700, 0.742, 0.55, 0.98),   # 簇F（深蓝黑强块）
        (0.742, 0.760, 0.28, 0.62),   # 簇E微块
        (0.860, 0.892, 0.22, 0.55),   # 簇G
    ]
    for f0, f1, lo, hi in clusters:
        i0, i1 = int(f0 * n), int(f1 * n)
        for i in range(i0, i1):
            for j in range(i + 1, i1):
                mat[i, j] = max(mat[i, j], rng.uniform(lo, hi))
        # 小块外围光晕
        p0, p1 = max(0, i0 - 3), min(n, i1 + 3)
        for i in range(p0, p1):
            for j in range(i + 1, p1):
                if rng.random() < 0.55:
                    mat[i, j] = max(mat[i, j], rng.uniform(0.10, 0.42))

    # 补上少量紧邻对角的小热点，还原真实矩阵质感
    for i in range(n - 3):
        if rng.random() < 0.45:
            mat[i, i + 1] = max(mat[i, i + 1], rng.uniform(0.18, 0.62))
        if rng.random() < 0.22:
            mat[i, i + 2] = max(mat[i, i + 2], rng.uniform(0.12, 0.42))

    # 保证纯上三角 + 对角为1 + 下三角设为 NaN（纯白空白）
    tri = np.full((n, n), np.nan, dtype=float)
    for i in range(n):
        tri[i, i] = 1.0
        for j in range(i + 1, n):
            tri[i, j] = mat[i, j]

    # 对称矩阵仅用于生成拓扑一致的顶部层次聚类树
    sym = np.zeros((n, n), dtype=float)
    for i in range(n):
        sym[i, i] = 1.0
        for j in range(i + 1, n):
            sym[i, j] = mat[i, j]
            sym[j, i] = mat[i, j]
    return tri, sym


def _draw_dendrogram_top(ax, sym: np.ndarray, n: int):
    """按固定叶序绘制扁平顶刊风顶部树状图 + 红色截断线。"""
    # 基于对称相似度构造高度分布，但保持叶序严格等于矩阵列序 0..n-1
    rng = np.random.default_rng(20250905)
    # 先用 linkage 计算合理合并高度参考，再自底向上按相邻合并生成不交叉的直角树
    feats = np.column_stack([sym, np.linspace(0, 2.2, n)])
    dists = pdist(feats, metric="euclidean")
    Z = linkage(dists, method="average")
    h_vals = np.sort(Z[:, 2])

    nodes = [(float(i), 0.0) for i in range(n)]
    active = list(range(n))
    cur_h = np.zeros(n, dtype=float)

    # 优先合并相邻且相似度更高的节点，确保严格无交叉
    for step in range(n - 1):
        best_idx = 0
        best_score = -1e9
        for k in range(len(active) - 1):
            a, b = active[k], active[k + 1]
            # 对角附近相似度估算
            lo_a, hi_a = min(a, n - 1), min(b, n - 1)
            sim_ab = sym[lo_a, hi_a] if lo_a < n and hi_a < n else 0.0
            score = sim_ab - 0.14 * max(cur_h[a], cur_h[b]) + rng.uniform(-0.08, 0.08)
            if score > best_score:
                best_score = score
                best_idx = k

        a, b = active[best_idx], active[best_idx + 1]
        xa, ya = nodes[a]
        xb, yb = nodes[b]
        # 构造扁平顶冠高度分布，与 Nature 原图一致
        t = step / max(n - 2, 1)
        target_y = max(ya, yb) + 0.04 + 0.88 * (t ** 0.42) * (0.28 + 0.72 * (h_vals[step] / max(h_vals[-1], 1e-6)))
        target_y = min(target_y, 0.99)
        if step > n - 8:
            target_y = 0.88 + 0.11 * ((step - (n - 8)) / 7.0)

        ax.plot([xa, xa], [ya, target_y], color="#111111", lw=0.52, solid_capstyle="butt")
        ax.plot([xb, xb], [yb, target_y], color="#111111", lw=0.52, solid_capstyle="butt")
        ax.plot([xa, xb], [target_y, target_y], color="#111111", lw=0.52, solid_capstyle="butt")

        new_id = len(nodes)
        nodes.append((0.5 * (xa + xb), target_y))
        cur_h = np.append(cur_h, target_y)
        active[best_idx : best_idx + 2] = [new_id]

    ax.axhline(0.68, color="#E62A24", lw=1.05, zorder=5)
    ax.set_xlim(-0.5, n - 0.5)
    ax.set_ylim(0.0, 1.03)
    ax.axis("off")


def _draw_cat_strip_and_labels(ax_bar, ax_lbl, segments, cat_colors, header_text=None, label_fs: float = 5.8):
    """绘制右侧分类色条与带防重叠折线的中文标签（支持双列错落排布）。"""
    n = sum(s[1] - s[0] for s in segments)
    arr = np.zeros((n, 1), dtype=int)
    for seg in segments:
        r0, r1, c_key = seg[0], seg[1], seg[2]
        arr[r0:r1, 0] = c_key

    cmap_cat = ListedColormap(cat_colors)
    ax_bar.imshow(arr, aspect="auto", cmap=cmap_cat, vmin=0, vmax=len(cat_colors) - 1, interpolation="nearest")
    ax_bar.set_xticks([])
    ax_bar.set_yticks([])
    for sp in ax_bar.spines.values():
        sp.set_visible(False)

    if header_text:
        ax_bar.text(0.5, 1.015, header_text, transform=ax_bar.transAxes, ha="center", va="bottom",
                    fontsize=7.2, color="#111111")

    ax_lbl.set_xlim(0.0, 1.0)
    ax_lbl.set_ylim(0.0, 1.0)
    ax_lbl.axis("off")

    for seg in segments:
        r0, r1, _, label, y_shift = seg[:5]
        x_col = seg[5] if len(seg) > 5 else 0.08
        y_true = 1.0 - (0.5 * (r0 + r1)) / n
        y_txt = y_true + y_shift
        if x_col > 0.20:
            ax_lbl.plot([0.02, x_col - 0.03], [y_true, y_txt], color="#222222", lw=0.52)
            x_txt = x_col
        elif abs(y_shift) > 0.008:
            ax_lbl.plot([0.02, 0.14, 0.21], [y_true, y_true, y_txt], color="#222222", lw=0.52)
            x_txt = 0.24
        else:
            x_txt = x_col
        ax_lbl.text(x_txt, y_txt, label, ha="left", va="center", fontsize=label_fs, color="#111111")


def main():
    rng = np.random.default_rng(420905)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    custom_cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cm_main, cm_sim = _build_col_cmaps(custom_cmap_name)

    # 离散色方案（默认严格贴合原图，若启用换色模式则自动从 get_palette 替换）
    ev_colors = _hex_list(4, ["#96CEC2", "#55A698", "#326D67", "#1D3B39"])
    ic_colors = _hex_list(4, ["#DFB3DD", "#B174B2", "#7B447C", "#4C1F4E"])
    cat_colors = _hex_list(4, ["#EC3325", "#4399B2", "#AAD3E5", "#F3CC26"])
    # 符号字母（完全脱敏，不含 DNA 碱基 G/T）与四色映射
    sym_alpha = ("B", "C", "Q", "R")
    sym_hex = _hex_list(4, ["#239A3B", "#1E56A0", "#F2A61E", "#D62728"])
    sym_colors = dict(zip(sym_alpha, sym_hex))

    # 精确锁定原图 2170x1640 (AR = 1.32317)
    fig = plt.figure(figsize=(10.85, 8.20), facecolor="#FFFFFF")

    # 隐形对角锚点，确保 bbox_inches='tight' 下纵横比严格贴合原图
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0.1)

    # 面板编号 a / b
    ax_anchor.text(0.008, 0.980, "a", fontsize=11.0, fontweight="bold", ha="left", va="center", color="#111111")
    ax_anchor.text(0.515, 0.980, "b", fontsize=11.0, fontweight="bold", ha="left", va="center", color="#111111")

    # ============================================================
    # 面板 a：超密信号热图（上下双块 + 左右注释条 + 中列图例）
    # ============================================================
    n_cols = 201
    n_top = 180
    n_bot = 380
    mat_top = _gen_signal_block(rng, n_top, n_cols, is_top=True)
    mat_bot = _gen_signal_block(rng, n_bot, n_cols, is_top=False)
    ev_top, ic_top = _gen_ann_strips(rng, n_top, is_top=True)
    ev_bot, ic_bot = _gen_ann_strips(rng, n_bot, is_top=False)

    # 竖向区间定义
    top_y0, top_h = 0.728, 0.236
    bot_y0, bot_h = 0.056, 0.660

    x_ev, w_ann = 0.022, 0.011
    x_ic = 0.035
    x_hm, w_hm = 0.050, 0.232
    x_cat, w_cat = 0.285, 0.009
    x_lbl, w_lbl = 0.295, 0.120

    # 左侧竖排总标签
    ax_anchor.text(0.013, top_y0 + 0.5 * top_h, "对照组", rotation=90, ha="center", va="center",
                   fontsize=7.6, color="#111111")
    ax_anchor.text(0.013, bot_y0 + 0.5 * bot_h, "核心特征集", rotation=90, ha="center", va="center",
                   fontsize=7.6, color="#111111")

    cm_ev = ListedColormap(ev_colors)
    cm_ic = ListedColormap(ic_colors)

    # 上块热图与注释条
    ax_ev_t = fig.add_axes([x_ev, top_y0, w_ann, top_h])
    ax_ev_t.imshow(ev_top[:, None], aspect="auto", cmap=cm_ev, vmin=0, vmax=3, interpolation="nearest")
    ax_ev_t.axis("off")

    ax_ic_t = fig.add_axes([x_ic, top_y0, w_ann, top_h])
    ax_ic_t.imshow(ic_top[:, None], aspect="auto", cmap=cm_ic, vmin=0, vmax=3, interpolation="nearest")
    ax_ic_t.axis("off")

    ax_hm_t = fig.add_axes([x_hm, top_y0, w_hm, top_h])
    ax_hm_t.imshow(mat_top, aspect="auto", cmap=cm_main, vmin=0.0, vmax=5.0, interpolation="nearest")
    ax_hm_t.set_xticks([])
    ax_hm_t.set_yticks([])
    for sp in ax_hm_t.spines.values():
        sp.set_visible(False)

    ax_cat_t = fig.add_axes([x_cat, top_y0, w_cat, top_h])
    ax_lbl_t = fig.add_axes([x_lbl, top_y0, w_lbl, top_h])
    segs_top = [
        (0, 102, 0, "主簇-A", 0.000, 0.06),
        (102, 113, 1, "子簇-B1", 0.012, 0.06),
        (113, 121, 2, "子簇-B2", -0.006, 0.56),
        (121, 130, 1, "子簇-C1", -0.022, 0.06),
        (130, 136, 2, "子簇-C2", -0.036, 0.56),
        (136, 148, 1, "子簇-D1", -0.052, 0.06),
        (148, 159, 2, "子簇-D2", -0.066, 0.56),
        (159, 169, 1, "子簇-E1", -0.088, 0.06),
        (169, 174, 2, "子簇-E2", -0.098, 0.56),
        (174, 177, 1, "子簇-F1", -0.118, 0.06),
        (177, 180, 2, "子簇-F2", -0.130, 0.56),
    ]
    _draw_cat_strip_and_labels(ax_cat_t, ax_lbl_t, segs_top, cat_colors, header_text="类别", label_fs=5.7)

    # 下块热图与注释条
    ax_ev_b = fig.add_axes([x_ev, bot_y0, w_ann, bot_h])
    ax_ev_b.imshow(ev_bot[:, None], aspect="auto", cmap=cm_ev, vmin=0, vmax=3, interpolation="nearest")
    ax_ev_b.axis("off")

    ax_ic_b = fig.add_axes([x_ic, bot_y0, w_ann, bot_h])
    ax_ic_b.imshow(ic_bot[:, None], aspect="auto", cmap=cm_ic, vmin=0, vmax=3, interpolation="nearest")
    ax_ic_b.axis("off")

    ax_hm_b = fig.add_axes([x_hm, bot_y0, w_hm, bot_h])
    ax_hm_b.imshow(mat_bot, aspect="auto", cmap=cm_main, vmin=0.0, vmax=5.0, interpolation="nearest")
    ax_hm_b.set_yticks([])
    ax_hm_b.set_xticks([0, n_cols // 2, n_cols - 1])
    ax_hm_b.set_xticklabels(["−500", "0", "500"], fontsize=7.6, color="#111111")
    ax_hm_b.tick_params(axis="x", length=3.0, width=0.7, pad=3.5, color="#333333")
    ax_hm_b.set_xlabel("相对峰值中心的偏移量", fontsize=7.8, labelpad=4.0, color="#111111")
    for name in ("top", "left", "right"):
        ax_hm_b.spines[name].set_visible(False)
    ax_hm_b.spines["bottom"].set_linewidth(0.75)
    ax_hm_b.spines["bottom"].set_color("#333333")

    ax_cat_b = fig.add_axes([x_cat, bot_y0, w_cat, bot_h])
    ax_lbl_b = fig.add_axes([x_lbl, bot_y0, w_lbl, bot_h])
    segs_bot = [
        (0, 265, 0, "主簇-A", 0.000, 0.06),
        (265, 273, 1, "子簇-G1", 0.002, 0.06),
        (273, 281, 2, "子簇-G2", 0.000, 0.56),
        (281, 289, 1, "子簇-B1", -0.002, 0.06),
        (289, 296, 2, "子簇-B2", 0.000, 0.56),
        (296, 307, 1, "子簇-H1", 0.002, 0.06),
        (307, 315, 2, "子簇-H2", 0.000, 0.56),
        (315, 330, 1, "子簇-I1", 0.000, 0.06),
        (330, 336, 2, "子簇-I2", 0.000, 0.56),
        (336, 342, 1, "子簇-I3", 0.004, 0.06),
        (342, 348, 2, "子簇-D2", 0.000, 0.56),
        (348, 354, 1, "子簇-J1", 0.002, 0.06),
        (354, 364, 2, "子簇-J2", 0.000, 0.56),
        (364, 368, 1, "子簇-K1", 0.006, 0.06),
        (368, 372, 2, "子簇-K2", -0.002, 0.56),
        (372, 380, 3, "未知类型", -0.003, 0.06),
    ]
    _draw_cat_strip_and_labels(ax_cat_b, ax_lbl_b, segs_bot, cat_colors, label_fs=5.7)

    # 中列 3 个纵向图例（避免与右侧子簇标签重叠）
    leg_x = 0.432
    leg_w = 0.014

    # 图例1：显著事件数
    ax_anchor.text(leg_x + 0.004, 0.916, "显著事件数\n($\\times 10^3$)", ha="left", va="bottom",
                   fontsize=7.3, color="#111111", linespacing=1.22)
    ax_leg_ev = fig.add_axes([leg_x, 0.806, leg_w, 0.102])
    ax_leg_ev.imshow(np.array([[0], [1], [2], [3]]), aspect="auto", cmap=cm_ev, vmin=0, vmax=3,
                     interpolation="nearest")
    ax_leg_ev.set_xticks([])
    ax_leg_ev.set_yticks([])
    for sp in ax_leg_ev.spines.values():
        sp.set_visible(False)
    for idx, txt in enumerate(["<1", "1–10", "10–25", ">25"]):
        y_p = 0.806 + 0.102 * (1.0 - (idx + 0.5) / 4.0)
        ax_anchor.text(leg_x + leg_w + 0.005, y_p, txt, ha="left", va="center", fontsize=7.0, color="#111111")

    # 图例2：模式熵值
    ax_anchor.text(leg_x + 0.004, 0.720, "模式熵值\n(IC)", ha="left", va="bottom",
                   fontsize=7.3, color="#111111", linespacing=1.22)
    ax_leg_ic = fig.add_axes([leg_x, 0.610, leg_w, 0.102])
    ax_leg_ic.imshow(np.array([[0], [1], [2], [3]]), aspect="auto", cmap=cm_ic, vmin=0, vmax=3,
                     interpolation="nearest")
    ax_leg_ic.set_xticks([])
    ax_leg_ic.set_yticks([])
    for sp in ax_leg_ic.spines.values():
        sp.set_visible(False)
    for idx, txt in enumerate(["<8", "8–16", "16–24", ">24"]):
        y_p = 0.610 + 0.102 * (1.0 - (idx + 0.5) / 4.0)
        ax_anchor.text(leg_x + leg_w + 0.005, y_p, txt, ha="left", va="center", fontsize=7.0, color="#111111")

    # 图例3：特征密度 z 分数
    ax_anchor.text(leg_x + 0.004, 0.514, "特征密度\nz 分数", ha="left", va="bottom",
                   fontsize=7.3, color="#111111", linespacing=1.22)
    ax_leg_z = fig.add_axes([leg_x, 0.305, leg_w, 0.200])
    grad_v = np.linspace(5.0, 0.0, 256)[:, None]
    ax_leg_z.imshow(grad_v, aspect="auto", cmap=cm_main, vmin=0.0, vmax=5.0, interpolation="bicubic")
    ax_leg_z.set_xticks([])
    ax_leg_z.set_yticks([])
    for sp in ax_leg_z.spines.values():
        sp.set_linewidth(0.55)
        sp.set_edgecolor("#444444")
    for idx, txt in enumerate(["≥5", "4", "3", "2", "1", "≤0"]):
        y_p = 0.305 + 0.200 * (1.0 - idx / 5.0)
        ax_anchor.text(leg_x + leg_w + 0.005, y_p, txt, ha="left", va="center", fontsize=7.0, color="#111111")

    # ============================================================
    # 面板 b：上三角基序相似性矩阵 + 树状图 + 7 组徽标放大框
    # ============================================================
    n_sim = 148
    tri, sym = _build_similarity_matrix(rng, n_sim)

    # 严格 1:1 正方形（fig AR = 1.32317）
    mat_x0, mat_w = 0.535, 0.457
    mat_h = mat_w * (10.85 / 8.20)  # ≈ 0.6047
    mat_y0 = 0.330

    # 顶部树状图
    ax_dend = fig.add_axes([mat_x0, mat_y0 + mat_h + 0.003, mat_w, 0.052])
    _draw_dendrogram_top(ax_dend, sym, n_sim)

    # 上三角矩阵
    ax_sim = fig.add_axes([mat_x0, mat_y0, mat_w, mat_h])
    cm_sim_use = cm_sim.copy()
    cm_sim_use.set_bad(color="#FFFFFF")
    ax_sim.imshow(tri, aspect="auto", cmap=cm_sim_use, vmin=0.0, vmax=1.0, interpolation="nearest")
    ax_sim.set_xlim(-0.5, n_sim - 0.5)
    ax_sim.set_ylim(n_sim - 0.5, -0.5)
    ax_sim.axis("off")

    # 工具函数：矩阵索引 (i, j) -> figure 归一化坐标
    def _mat_to_fig(col_idx: float, row_idx: float):
        fx = mat_x0 + ((col_idx + 0.5) / n_sim) * mat_w
        fy = mat_y0 + (1.0 - (row_idx + 0.5) / n_sim) * mat_h
        return fx, fy

    # 7 个对角蓝框
    diag_boxes = [
        (0.068, 0.095, "box1"),
        (0.233, 0.256, "box2"),
        (0.358, 0.415, "box3"),
        (0.616, 0.635, "box4"),
        (0.698, 0.742, "box6"),
        (0.742, 0.761, "box5"),
        (0.858, 0.893, "box7"),
    ]
    box_anchors = {}
    for f0, f1, key in diag_boxes:
        i0, i1 = int(f0 * n_sim), int(f1 * n_sim)
        rect = Rectangle((i0 - 0.5, i0 - 0.5), i1 - i0, i1 - i0,
                         fill=False, edgecolor="#2C6E9B", lw=1.05, zorder=6)
        ax_sim.add_patch(rect)
        # 记录底边中点与左中点
        box_anchors[key] = {
            "bot": _mat_to_fig(0.5 * (i0 + i1) - 0.5, i1 - 0.5),
            "left": _mat_to_fig(i0 - 0.5, 0.5 * (i0 + i1) - 0.5),
            "bl": _mat_to_fig(i0 - 0.5, i1 - 0.5),
        }

    # 7 个徽标调用框（坐标经精心排布，杜绝一切重叠）
    # Box 1 (3行)
    b1_rect = [0.515, 0.735, 0.112, 0.088]
    rows_b1 = [
        ("簇A-01", _make_logo_row(rng, 8, "CBQQQQC", 0, sym_alpha)),
        ("簇A-02", _make_logo_row(rng, 8, "CBQQQQC", 0, sym_alpha)),
        ("簇A-03", _make_logo_row(rng, 8, "QCBQQQQC", 0, sym_alpha)),
    ]
    ax_b1 = fig.add_axes(b1_rect)
    _draw_logo_axes(ax_b1, rows_b1, sym_colors, label_fs=5.9, max_pos=8, label_w=0.35)

    # Box 2 (2行)
    b2_rect = [0.515, 0.652, 0.138, 0.062]
    rows_b2 = [
        ("簇B-01", _make_logo_row(rng, 9, "CQ", 3, sym_alpha)),
        ("簇B-02", _make_logo_row(rng, 9, "CQR", 3, sym_alpha)),
    ]
    ax_b2 = fig.add_axes(b2_rect)
    _draw_logo_axes(ax_b2, rows_b2, sym_colors, label_fs=5.9, max_pos=9, label_w=0.30)

    # Box 3 (2行)
    b3_rect = [0.515, 0.572, 0.168, 0.060]
    rows_b3 = [
        ("簇C-01", _make_logo_row(rng, 10, "CQCB", 3, sym_alpha)),
        ("簇C-02", _make_logo_row(rng, 10, "CQCB", 3, sym_alpha)),
    ]
    ax_b3 = fig.add_axes(b3_rect)
    _draw_logo_axes(ax_b3, rows_b3, sym_colors, label_fs=5.9, max_pos=10, label_w=0.25)

    # Box 4 (12行，主中左大框)
    b4_rect = [0.515, 0.255, 0.194, 0.296]
    cores_b4 = [
        "CCQ", "CQ", "CQ", "CQ", "CQ", "CQ", "CQ", "CQ", "CQ", "CQCB", "QC", "CQCB"
    ]
    rows_b4 = [
        (f"簇D-{k + 1:02d}", _make_logo_row(rng, 10, cores_b4[k], 4, sym_alpha))
        for k in range(12)
    ]
    ax_b4 = fig.add_axes(b4_rect)
    _draw_logo_axes(ax_b4, rows_b4, sym_colors, label_fs=5.4, max_pos=10, label_w=0.23)

    # Box 5 (2行，中下)
    b5_rect = [0.572, 0.175, 0.145, 0.060]
    rows_b5 = [
        ("簇E-01", _make_logo_row(rng, 10, "CB..QRCB", 1, sym_alpha)),
        ("簇E-02", _make_logo_row(rng, 10, "CB..QRCB", 1, sym_alpha)),
    ]
    ax_b5 = fig.add_axes(b5_rect)
    _draw_logo_axes(ax_b5, rows_b5, sym_colors, label_fs=5.9, max_pos=10, label_w=0.28)

    # Box 6 (5行，中右)
    b6_rect = [0.764, 0.312, 0.118, 0.124]
    rows_b6 = [
        ("簇F-01", _make_logo_row(rng, 9, "BRRRR", 2, sym_alpha)),
        ("簇F-02", _make_logo_row(rng, 9, "BRRR", 2, sym_alpha)),
        ("簇F-03", _make_logo_row(rng, 9, "BRRRR", 2, sym_alpha)),
        ("簇F-04", _make_logo_row(rng, 9, "BRRRR", 2, sym_alpha)),
        ("簇F-05", _make_logo_row(rng, 9, "BRRRR", 2, sym_alpha)),
    ]
    ax_b6 = fig.add_axes(b6_rect)
    _draw_logo_axes(ax_b6, rows_b6, sym_colors, label_fs=5.6, max_pos=9, label_w=0.33)

    # Box 7 (11行，右下大框)
    b7_rect = [0.782, 0.048, 0.210, 0.244]
    cores_b7 = [
        "QCCQCRCRR", "CQCB.RCQCB", "C..BBRCQ", "CQBQBQQQ", "C.QQRCCRB",
        "CRRCBQBQCC", "QRBBQB", "RR.CR", "CBCQCBQCB", "CCC..CCC", "BQQCCRQBQ"
    ]
    rows_b7 = [
        (f"簇G-{k + 1:02d}", _make_logo_row(rng, 12, cores_b7[k], 1, sym_alpha))
        for k in range(11)
    ]
    ax_b7 = fig.add_axes(b7_rect)
    _draw_logo_axes(ax_b7, rows_b7, sym_colors, label_fs=5.3, max_pos=12, label_w=0.22)

    # 蓝框连接线（使用 figure 归一化坐标系精准直连）
    def _conn(pts, color="#2C6E9B", lw=0.82):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax_anchor.plot(xs, ys, color=color, lw=lw, solid_capstyle="butt", zorder=2)

    # Box 1 <- diag box1
    _conn([box_anchors["box1"]["bot"], (box_anchors["box1"]["bot"][0], b1_rect[1] + b1_rect[3])])
    # Box 2 <- diag box2
    _conn([box_anchors["box2"]["bot"], (box_anchors["box2"]["bot"][0], b2_rect[1] + b2_rect[3])])
    # Box 3 <- diag box3
    _conn([box_anchors["box3"]["bot"], (box_anchors["box3"]["bot"][0], b3_rect[1] + b3_rect[3])])
    # Box 4 <- diag box4 (折线)
    a4 = box_anchors["box4"]["left"]
    _conn([a4, (b4_rect[0] + b4_rect[2] + 0.025, a4[1]), (b4_rect[0] + b4_rect[2] + 0.025, b4_rect[1] + b4_rect[3] - 0.03),
           (b4_rect[0] + b4_rect[2], b4_rect[1] + b4_rect[3] - 0.03)])
    # Box 5 <- diag box5 (走 Box 4 右侧空白折线向下，不穿透任何方框)
    a5 = box_anchors["box5"]["left"]
    _conn([a5, (b4_rect[0] + b4_rect[2] + 0.035, a5[1]), (b4_rect[0] + b4_rect[2] + 0.035, b5_rect[1] + 0.030),
           (b5_rect[0] + b5_rect[2], b5_rect[1] + 0.030)])
    # Box 6 <- diag box6
    _conn([box_anchors["box6"]["bot"], (box_anchors["box6"]["bot"][0], b6_rect[1] + b6_rect[3])])
    # Box 7 <- diag box7
    _conn([box_anchors["box7"]["bot"], (box_anchors["box7"]["bot"][0], b7_rect[1] + b7_rect[3])])

    # 面板 b 底部色条（基序相似度）
    cb_x0, cb_y0, cb_w, cb_h = 0.530, 0.088, 0.228, 0.014
    ax_cb = fig.add_axes([cb_x0, cb_y0, cb_w, cb_h])
    grad_h = np.linspace(0.0, 1.0, 256)[None, :]
    ax_cb.imshow(grad_h, aspect="auto", cmap=cm_sim, vmin=0.0, vmax=1.0, interpolation="bicubic")
    ax_cb.set_yticks([])
    ax_cb.set_xticks(np.linspace(0, 255, 6))
    ax_cb.set_xticklabels(["≤0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=7.0, color="#111111")
    ax_cb.tick_params(axis="x", length=2.4, width=0.6, pad=2.5, color="#333333")
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.55)
        sp.set_edgecolor("#444444")

    ax_anchor.text(cb_x0 + 0.5 * cb_w, cb_y0 + cb_h + 0.012,
                   "基序相似度\n(对随机序列响应值的相关系数)",
                   ha="center", va="bottom", fontsize=7.1, color="#111111", linespacing=1.22)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
