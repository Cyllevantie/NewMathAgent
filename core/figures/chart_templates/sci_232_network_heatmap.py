# -*- coding: utf-8 -*-
"""d00232: Nature | 热图与矩阵关联 | 染色体Hi-C互作接触矩阵图 (1:1 复刻，已脱敏中文化)"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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

# 10 个主分组的原生采样色与子模块结构（总长度 10,093.1 单位，118 个子模块）
_DEFAULT_GROUP_COLORS = [
    "#00FFFF",  # G1: 青色
    "#7FFFD4",  # G2: 碧绿
    "#3D9140",  # G3: 深森绿
    "#00FF00",  # G4: 亮绿
    "#7FFF00",  # G5: 黄绿
    "#32CD32",  # G6: 翠绿
    "#BDFCC9",  # G7: 浅薄荷绿
    "#6B8E23",  # G8: 橄榄绿
    "#87CEEB",  # G9: 天蓝
    "#4169E1",  # G10: 宝蓝
]

_GROUP_FRACS = np.array([
    0.1450, 0.1290, 0.1106, 0.1118, 0.0885,
    0.0885, 0.0823, 0.0590, 0.0823, 0.1032,
], dtype=float)
_GROUP_FRACS /= _GROUP_FRACS.sum()

_GROUP_SUBCOUNTS = [13, 12, 12, 12, 11, 12, 12, 10, 12, 12]
_GROUP_LABELS = [
    (f"组 {i + 1}-1", f"组 {i + 1}-{cnt}", cnt > 10)
    for i, cnt in enumerate(_GROUP_SUBCOUNTS)
]

_TOTAL_LEN = 10093.1
_N_PIX = 1400
_VMAX = 5150.0


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if not pal:
            pal = list(_DEFAULT_GROUP_COLORS)
        group_colors = [pal[i % len(pal)] for i in range(len(_DEFAULT_GROUP_COLORS))]
    else:
        group_colors = list(_DEFAULT_GROUP_COLORS)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        recolor_active = True
    elif env_pal or env_custom:
        cmap = plt.get_cmap("viridis")
        recolor_active = True
    else:
        cmap = LinearSegmentedColormap.from_list(
            "contact_red",
            [
                (0.00, "#FFFFFF"),
                (0.04, "#FFF2F2"),
                (0.28, "#FFB3B3"),
                (0.58, "#FF5252"),
                (0.87, "#FF0505"),
                (1.00, "#E00000"),
            ],
        )
        recolor_active = False

    return group_colors, cmap, recolor_active


def _build_boundaries(rng):
    """生成 10 个主分组与 118 个子模块的像素及坐标边界。"""
    group_lengths = _GROUP_FRACS * _TOTAL_LEN
    group_edges_data = np.concatenate([[0.0], np.cumsum(group_lengths)])
    group_edges_data[-1] = _TOTAL_LEN

    sub_edges_data = [0.0]
    group_sub_slices = []
    idx = 0
    for g, cnt in enumerate(_GROUP_SUBCOUNTS):
        g0, g1 = group_edges_data[g], group_edges_data[g + 1]
        weights = rng.uniform(0.82, 1.18, size=cnt)
        # 首尾子模块略微均衡
        weights = weights / weights.sum() * (g1 - g0)
        local_edges = g0 + np.cumsum(weights)
        local_edges[-1] = g1
        sub_edges_data.extend(local_edges.tolist())
        group_sub_slices.append((idx, idx + cnt))
        idx += cnt

    sub_edges_data = np.array(sub_edges_data, dtype=float)
    group_edges_px = np.round(group_edges_data / _TOTAL_LEN * _N_PIX).astype(int)
    sub_edges_px = np.round(sub_edges_data / _TOTAL_LEN * _N_PIX).astype(int)
    group_edges_px[-1] = _N_PIX
    sub_edges_px[-1] = _N_PIX
    return group_edges_data, sub_edges_data, group_edges_px, sub_edges_px, group_sub_slices


def _simulate_contact_matrix(sub_edges_px, group_edges_px, group_sub_slices, rng):
    """合成具有强主对角线、组内子模块同源对角条纹与极稀疏组间微弱信号的接触矩阵。"""
    mat = np.zeros((_N_PIX, _N_PIX), dtype=np.float32)

    # 1. 组内子模块耦合矩阵（形成清晰的红色斜条纹网格）
    for g, (s_start, s_end) in enumerate(group_sub_slices):
        g0, g1 = group_edges_px[g], group_edges_px[g + 1]
        # 不同主分组的整体斜条纹密度/强度略有差异，还原原图视觉层次
        group_strength = [0.92, 0.90, 0.94, 0.84, 0.90, 1.00, 0.84, 1.05, 0.90, 0.92][g]
        for a in range(s_start, s_end):
            y0, y1 = sub_edges_px[a], sub_edges_px[a + 1]
            h = y1 - y0
            if h <= 1:
                continue
            for b in range(a, s_end):
                x0, x1 = sub_edges_px[b], sub_edges_px[b + 1]
                w = x1 - x0
                if w <= 1:
                    continue

                if a == b:
                    # 自身对角块：强主对角信号（带自然起伏与轻微断点）+ 细粒度衰落
                    yy, xx = np.mgrid[0:h, 0:w]
                    d_px = np.abs(yy - xx * (h / max(w, 1)))
                    main_band = 4700.0 * np.exp(-d_px / 1.05)
                    # 局部断点/纹理起伏，避免过于均匀的激光线
                    profile = rng.uniform(0.58, 1.08, size=h)
                    # 偶有局部较强热点
                    hot = rng.random(h) < 0.12
                    profile[hot] *= 1.15
                    main_band *= profile[:, None]
                    # 极其细微的邻近散点
                    speck_mask = rng.random((h, w)) < 0.07
                    speck = speck_mask * rng.uniform(500.0, 1950.0, size=(h, w))
                    block = np.maximum(main_band, speck)
                    mat[y0:y1, x0:x1] = np.maximum(mat[y0:y1, x0:x1], block)
                else:
                    # 同组非对角子模块：清晰锐利的红色斜条纹（与原图视觉密度一致）
                    pair_amp = rng.uniform(2100.0, 3900.0) * group_strength
                    n_steps = max(h, w)
                    t = np.linspace(0.0, 1.0, n_steps)
                    # 轻微偏移模拟真实结构对齐
                    phase = rng.uniform(-0.04, 0.04)
                    # 偶尔出现极短局部倒置段
                    invert = rng.random() < 0.07
                    if invert:
                        xs = np.clip(np.round((1.0 - t + phase) * (w - 1)).astype(int), 0, w - 1)
                    else:
                        xs = np.clip(np.round((t + phase) * (w - 1)).astype(int), 0, w - 1)
                    ys = np.clip(np.round(t * (h - 1)).astype(int), 0, h - 1)

                    # 沿条纹施加细碎的强弱调制（模拟真实高分辨率点线纹理）
                    along = pair_amp * rng.uniform(0.52, 1.22, size=n_steps)
                    drop = rng.random(n_steps) < 0.11
                    along[drop] *= 0.28

                    # 中心强线 + 邻近 1px 清晰羽化，保证缩放后依然清晰可见
                    for k in range(n_steps):
                        yy, xx, val = ys[k], xs[k], along[k]
                        if val > mat[y0 + yy, x0 + xx]:
                            mat[y0 + yy, x0 + xx] = val
                        if yy + 1 < h:
                            v2 = val * 0.62
                            if v2 > mat[y0 + yy + 1, x0 + xx]:
                                mat[y0 + yy + 1, x0 + xx] = v2
                        if xx + 1 < w:
                            v3 = val * 0.42
                            if v3 > mat[y0 + yy, x0 + xx + 1]:
                                mat[y0 + yy, x0 + xx + 1] = v3

                    # 极少量局部随机微弱噪点
                    n_dots = rng.integers(0, 4)
                    if n_dots > 0:
                        ry = rng.integers(0, h, size=n_dots)
                        rx = rng.integers(0, w, size=n_dots)
                        rv = rng.uniform(700.0, 1950.0, size=n_dots)
                        for yy, xx, val in zip(ry, rx, rv):
                            if val > mat[y0 + yy, x0 + xx]:
                                mat[y0 + yy, x0 + xx] = val

                    # 镜像到下三角
                    mat[x0:x1, y0:y1] = np.maximum(mat[x0:x1, y0:y1], mat[y0:y1, x0:x1].T)

        # 组内主对角线（局部有强弱变化，保留真实颗粒感）
        diag_idx = np.arange(g0, g1)
        mat[diag_idx, diag_idx] = np.maximum(
            mat[diag_idx, diag_idx],
            rng.uniform(3500.0, 5150.0, size=len(diag_idx)),
        )

    # 2. 复现原图几处极微弱、极稀疏的跨组耦合点线特征
    def _add_faint_segment(g_row, r_frac, g_col, c0_frac, c1_frac, horizontal=True, amp=1900.0):
        ry0, ry1 = group_edges_px[g_row], group_edges_px[g_row + 1]
        cx0, cx1 = group_edges_px[g_col], group_edges_px[g_col + 1]
        if horizontal:
            y = int(ry0 + r_frac * (ry1 - ry0))
            x_start = int(cx0 + c0_frac * (cx1 - cx0))
            x_end = int(cx0 + c1_frac * (cx1 - cx0))
            for x in range(x_start, x_end):
                if rng.random() < 0.42:
                    v = rng.uniform(amp * 0.55, amp * 1.15)
                    mat[y, x] = max(mat[y, x], v)
                    mat[x, y] = max(mat[x, y], v)
        else:
            x = int(cx0 + r_frac * (cx1 - cx0))
            y_start = int(ry0 + c0_frac * (ry1 - ry0))
            y_end = int(ry0 + c1_frac * (ry1 - ry0))
            for y in range(y_start, y_end):
                if rng.random() < 0.40:
                    v = rng.uniform(amp * 0.55, amp * 1.10)
                    mat[y, x] = max(mat[y, x], v)
                    mat[x, y] = max(mat[x, y], v)

    _add_faint_segment(0, 0.89, 2, 0.15, 0.85, horizontal=True, amp=2150.0)
    _add_faint_segment(2, 0.61, 5, 0.08, 0.88, horizontal=True, amp=2050.0)
    _add_faint_segment(5, 0.48, 2, 0.25, 0.85, horizontal=False, amp=1750.0)
    _add_faint_segment(0, 0.35, 1, 0.12, 0.58, horizontal=True, amp=1350.0)

    # 极少量孤立微弱散点（跨组背景几乎纯白）
    n_bg = 110
    by = rng.integers(0, _N_PIX, size=n_bg)
    bx = rng.integers(0, _N_PIX, size=n_bg)
    bv = rng.uniform(600.0, 1450.0, size=n_bg)
    for y, x, v in zip(by, bx, bv):
        mat[y, x] = max(mat[y, x], v)
        mat[x, y] = max(mat[x, y], v)

    # 强对称化
    mat = np.maximum(mat, mat.T)
    idx = np.arange(_N_PIX)
    mat[idx, idx] = np.clip(rng.uniform(3750.0, 5150.0, size=_N_PIX), 0.0, _VMAX)
    return np.clip(mat, 0.0, _VMAX)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(232)
    group_colors, cmap, recolor_active = _resolve_theme()
    group_edges_data, sub_edges_data, group_edges_px, sub_edges_px, group_sub_slices = _build_boundaries(rng)
    mat = _simulate_contact_matrix(sub_edges_px, group_edges_px, group_sub_slices, rng)

    # 画布比例精确对齐参考图 1124 x 981 (ar = 1.1458)
    fig_w, fig_h = 9.36, 8.17
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 精确坐标轴定位（以画布比例对齐原图）
    # 矩阵为严格正方形: width_frac * fig_w == height_frac * fig_h
    mat_h = 0.830
    mat_w = mat_h * (fig_h / fig_w)  # ≈ 0.7244
    mat_y0 = 0.084
    mat_x0 = 0.130

    sb_x0 = 0.042
    sb_w = 0.086

    cb_x0 = 0.896
    cb_w = 0.022
    cb_h = 0.456
    cb_y0 = mat_y0 + (mat_h - cb_h) * 0.50

    ax_sb = fig.add_axes([sb_x0, mat_y0, sb_w, mat_h])
    ax_mat = fig.add_axes([mat_x0, mat_y0, mat_w, mat_h])
    ax_cb = fig.add_axes([cb_x0, cb_y0, cb_w, cb_h])

    # --- 1. 绘制接触矩阵热图 ---
    im = ax_mat.imshow(
        mat,
        cmap=cmap,
        vmin=0.0,
        vmax=_VMAX,
        origin="upper",
        extent=[0.0, _TOTAL_LEN, _TOTAL_LEN, 0.0],
        interpolation="nearest",
        aspect="auto",
        rasterized=True,
    )

    # 绘制 118 个子模块细灰网格线（还原原图清晰格网质感）
    grid_color = "#ABABAB" if not recolor_active else "#FFFFFF"
    grid_alpha = 0.84 if not recolor_active else 0.28
    grid_lw = 0.46
    for pos in sub_edges_data[1:-1]:
        ax_mat.axhline(pos, color=grid_color, lw=grid_lw, alpha=grid_alpha, zorder=3)
        ax_mat.axvline(pos, color=grid_color, lw=grid_lw, alpha=grid_alpha, zorder=3)

    # 外边框
    for sp in ax_mat.spines.values():
        sp.set_visible(True)
        sp.set_color("#808080")
        sp.set_linewidth(0.85)

    # X 轴刻度与标签（完全脱敏中文化）
    xticks = [0.0, 2000.0, 4000.0, 6000.0, 8000.0, _TOTAL_LEN]
    xlabels = ["0", "2,000.0", "4,000.0", "6,000.0", "8,000.0", "10,093.1 单位"]
    ax_mat.set_xticks(xticks)
    ax_mat.set_xticklabels(xlabels, fontsize=11.0, color="#111111")
    ax_mat.tick_params(axis="x", which="major", direction="out", length=5.5, width=0.85, color="#111111", pad=5.5)
    ax_mat.set_yticks([])
    ax_mat.tick_params(axis="y", left=False, labelleft=False)
    ax_mat.set_xlim(0.0, _TOTAL_LEN)
    ax_mat.set_ylim(_TOTAL_LEN, 0.0)

    # --- 2. 左侧 10 分组彩色条带 ---
    ax_sb.set_xlim(0.0, 1.0)
    ax_sb.set_ylim(_TOTAL_LEN, 0.0)
    ax_sb.axis("off")

    for g in range(len(_GROUP_SUBCOUNTS)):
        y0, y1 = group_edges_data[g], group_edges_data[g + 1]
        yc = 0.5 * (y0 + y1)
        gh = y1 - y0
        c = group_colors[g]

        # 计算亮度以保证换色模式下标签清晰可读
        rgb = matplotlib.colors.to_rgb(c)
        lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        txt_col = "#111111" if lum > 0.36 else "#FFFFFF"

        rect = Rectangle((0.0, y0), 1.0, gh, facecolor=c, edgecolor="none", clip_on=False)
        ax_sb.add_patch(rect)

        top_lbl, bot_lbl, has_dots = _GROUP_LABELS[g]
        if has_dots:
            # 顶部/底部标签位置与原图一致，中间绘制居中三点省略号（无缺字风险）
            pad_y = min(gh * 0.16, 138.0)
            ax_sb.text(0.50, y0 + pad_y, top_lbl, ha="center", va="center",
                       fontsize=9.1, color=txt_col, fontweight="normal")
            ax_sb.text(0.50, y1 - pad_y, bot_lbl, ha="center", va="center",
                       fontsize=9.1, color=txt_col, fontweight="normal")
            dot_span = min(gh * 0.10, 82.0)
            for dy in (-dot_span, 0.0, dot_span):
                ax_sb.plot(0.50, yc + dy, marker="o", markersize=1.35,
                           color=txt_col, linestyle="none")
        else:
            # G8 高度最紧凑，直接放置起止两行
            ax_sb.text(0.50, y0 + gh * 0.28, top_lbl, ha="center", va="center",
                       fontsize=9.0, color=txt_col, fontweight="normal")
            ax_sb.text(0.50, y0 + gh * 0.74, bot_lbl, ha="center", va="center",
                       fontsize=9.0, color=txt_col, fontweight="normal")

    # --- 3. 右侧颜色条（标题在左，刻度在右）---
    cb = fig.colorbar(im, cax=ax_cb, orientation="vertical")
    cb.set_ticks([0.0, 1500.0, 3000.0, 4500.0])
    cb.set_ticklabels(["0", "1,500", "3,000", "4,500"])
    ax_cb.yaxis.set_ticks_position("right")
    ax_cb.yaxis.set_label_position("left")
    ax_cb.set_ylabel("接触频次", fontsize=11.5, color="#111111", labelpad=7.0)
    ax_cb.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.85,
                      color="#111111", labelsize=10.8, pad=4.5)
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.85)

    # --- 4. 左上角面板标号 ---
    fig.text(0.041, 0.936, "d", fontsize=19.5, fontweight="bold", color="#000000",
             ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
