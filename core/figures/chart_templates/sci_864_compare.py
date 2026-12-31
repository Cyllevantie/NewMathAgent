# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, Circle, Wedge, Arc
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#%02X%02X%02X" % tuple(int(round(np.clip(c, 0.0, 1.0) * 255)) for c in rgb)


def _mix(c1, c2, t):
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex((r1 * (1 - t) + r2 * t, g1 * (1 - t) + g2 * t, b1 * (1 - t) + b2 * t))


def _luminance(hex_c):
    r, g, b = _hex_to_rgb(hex_c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _text_color_for(bg_hex):
    return "#1F2328" if _luminance(bg_hex) > 0.56 else "#FFFFFF"


def _get_theme_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = pal + ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948"]
        return True, pal, None
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        pal = [_rgb_to_hex(cm(v)[:3]) for v in np.linspace(0.12, 0.90, 10)]
        return True, pal, cm
    return False, None, None


# ---------------------------------------------------------------------------
# Drawing primitives (figure normalized coordinates)
# ---------------------------------------------------------------------------
def _draw_stacked_box(ax, x, y, w, h, facecolor, text, fontsize=8.0, text_color="#111111", lw=1.0, offset=(0.0045, 0.0065)):
    ox, oy = offset
    for k in (2, 1, 0):
        rect = Rectangle(
            (x - k * ox, y + k * oy), w, h,
            facecolor=facecolor, edgecolor="#111111", linewidth=lw, zorder=2 + (2 - k),
        )
        ax.add_patch(rect)
    ax.text(
        x + w / 2.0, y + h / 2.0, text,
        ha="center", va="center", fontsize=fontsize, color=text_color,
        linespacing=1.22, zorder=6,
    )


def _draw_bracket_left(ax, x, y0, y1, tick=0.007, lw=1.05):
    ax.plot([x + tick, x, x, x + tick], [y0, y0, y1, y1], color="#111111", lw=lw, solid_capstyle="butt", zorder=3)


def _draw_bracket_right(ax, x, y0, y1, tick=0.007, lw=1.05):
    ax.plot([x - tick, x, x, x - tick], [y0, y0, y1, y1], color="#111111", lw=lw, solid_capstyle="butt", zorder=3)


def _draw_arrow(ax, x0, y0, x1, y1, lw=1.05, color="#111111", head_length=6.0, head_width=4.0):
    ax.annotate(
        "", xy=(x1, y1), xytext=(x0, y0),
        arrowprops=dict(
            arrowstyle="-|>,head_length=%.2f,head_width=%.2f" % (head_length / 18.0, head_width / 18.0),
            color=color, lw=lw, shrinkA=0, shrinkB=0,
        ),
        zorder=4,
    )


def _draw_person(ax, cx, cy, scale=1.0, color="#111111"):
    # Head + torso silhouette drawn strictly in figure aspect-corrected units
    # Figure is AR = 1.569, so vertical radius = horizontal radius * AR
    ar = 1.569
    hrx = 0.0033 * scale
    hry = hrx * ar
    head = Circle((cx, cy + 0.0072 * scale * ar), radius=1.0, facecolor=color, edgecolor="none", zorder=5)
    # Use Ellipse via Polygon so aspect ratio is exact
    ang = np.linspace(0, 2 * np.pi, 24)
    hx = cx + hrx * np.cos(ang)
    hy = cy + 0.0068 * scale * ar + hry * np.sin(ang)
    ax.add_patch(Polygon(np.column_stack([hx, hy]), closed=True, facecolor=color, edgecolor="none", zorder=5))
    # Shoulders / torso
    tw = 0.0058 * scale
    th = 0.0078 * scale * ar
    ang2 = np.linspace(0, np.pi, 18)
    tx = np.concatenate([[cx - tw], cx + tw * np.cos(ang2[::-1]), [cx + tw]])
    ty = np.concatenate([[cy - 0.0020 * scale * ar], cy - 0.0005 * scale * ar + th * np.sin(ang2[::-1]) * 0.72, [cy - 0.0020 * scale * ar]])
    ax.add_patch(Polygon(np.column_stack([tx, ty]), closed=True, facecolor=color, edgecolor="none", zorder=5))


def _draw_ai_icon(ax, cx, cy, r=0.009, color="#111111"):
    ar = 1.569
    rx = r
    ry = r * ar
    for k in range(6):
        th = k * np.pi / 3.0 + np.pi / 6.0
        px = cx + rx * 0.56 * np.cos(th)
        py = cy + ry * 0.56 * np.sin(th)
        th2 = th + np.pi / 3.0
        qx = cx + rx * 0.92 * np.cos(th2)
        qy = cy + ry * 0.92 * np.sin(th2)
        ax.plot([px, qx], [py, qy], color=color, lw=1.0, zorder=5)
    ang = np.linspace(0, 2 * np.pi, 32)
    ax.plot(cx + rx * np.cos(ang), cy + ry * np.sin(ang), color=color, lw=0.95, zorder=5)
    # Inner hexagon
    ang6 = np.linspace(0, 2 * np.pi, 7) + np.pi / 6.0
    ax.plot(cx + rx * 0.45 * np.cos(ang6), cy + ry * 0.45 * np.sin(ang6), color=color, lw=0.95, zorder=5)


# ---------------------------------------------------------------------------
# Pure Python Squarified Treemap Algorithm
# ---------------------------------------------------------------------------
def _worst_ratio(row, side):
    if not row or side <= 0:
        return float("inf")
    s = sum(row)
    rmax = max(row)
    rmin = min(row)
    if rmin <= 0 or s <= 0:
        return float("inf")
    s2 = s * s
    side2 = side * side
    return max((side2 * rmax) / s2, s2 / (side2 * rmin))


def _squarify_rects(items, x, y, w, h, ar=1.569):
    """Return list of (rx, ry, rw, rh, label, value) inside [x, x+w] x [y, y+h].
    Weights are normalized to visual area accounting for figure aspect ratio.
    """
    if not items or w <= 0 or h <= 0:
        return []
    # Work in isotropic coordinates: X = x * ar, Y = y
    vw, vh = w * ar, h
    total_val = sum(v for _, v in items)
    if total_val <= 0:
        return []
    scale = (vw * vh) / total_val
    sorted_items = sorted([(lbl, v, v * scale) for lbl, v in items if v > 0], key=lambda t: -t[2])

    rects = []
    cur_x, cur_y, cur_w, cur_h = x * ar, y, vw, vh
    idx = 0
    while idx < len(sorted_items):
        short_side = min(cur_w, cur_h)
        row = []
        row_areas = []
        while idx < len(sorted_items):
            cand = sorted_items[idx]
            if not row_areas or _worst_ratio(row_areas + [cand[2]], short_side) <= _worst_ratio(row_areas, short_side):
                row.append(cand)
                row_areas.append(cand[2])
                idx += 1
            else:
                break
        row_sum = sum(row_areas)
        if cur_w >= cur_h:
            # Lay out vertically along cur_h
            col_w = row_sum / cur_h if cur_h > 0 else 0
            py = cur_y + cur_h
            for lbl, val, area in row:
                rh = area / col_w if col_w > 0 else 0
                rects.append((cur_x / ar, py - rh, col_w / ar, rh, lbl, val))
                py -= rh
            cur_x += col_w
            cur_w -= col_w
        else:
            # Lay out horizontally along cur_w
            row_h = row_sum / cur_w if cur_w > 0 else 0
            px = cur_x
            for lbl, val, area in row:
                rw = area / row_h if row_h > 0 else 0
                rects.append((px / ar, cur_y + cur_h - row_h, rw / ar, row_h, lbl, val))
                px += rw
            cur_h -= row_h
    return rects


def _draw_treemap_group(ax, x, y, w, h, title, items, color, header_h=0.020, pad=0.0018,
                        title_color=None, cell_text_color=None, border_color="#FFFFFF",
                        ar=1.569, show_title=True, title_fs=7.6, min_cell_fs=4.4):
    # Outer container fill
    outer = Rectangle((x, y), w, h, facecolor=color, edgecolor="none", zorder=2)
    ax.add_patch(outer)
    if title_color is None:
        title_color = _text_color_for(color)
    if cell_text_color is None:
        cell_text_color = _text_color_for(color)

    if show_title and h > header_h + 0.008 and w > 0.015:
        th = min(header_h, h * 0.28)
        fs_t = title_fs
        # Shrink header font if title is wider than container
        est_w = len(title) * fs_t * 0.00090
        if est_w > (w - 0.004):
            fs_t = max(4.8, fs_t * (w - 0.004) / est_w)
        ax.text(
            x + 0.0032, y + h - th * 0.52, title,
            ha="left", va="center", fontsize=fs_t, fontweight="bold",
            color=title_color, zorder=5,
        )
        inner_y = y + pad
        inner_h = h - th - pad
    else:
        inner_y = y + pad
        inner_h = h - 2 * pad

    inner_x = x + pad
    inner_w = w - 2 * pad
    if inner_w <= 0.002 or inner_h <= 0.002 or not items:
        return

    rects = _squarify_rects(items, inner_x, inner_y, inner_w, inner_h, ar=ar)
    for rx, ry, rw, rh, lbl, val in rects:
        cell = Rectangle(
            (rx, ry), rw, rh,
            facecolor=color, edgecolor=border_color, linewidth=0.95, zorder=3,
        )
        ax.add_patch(cell)
        if not lbl:
            continue
        # Adaptive labeling with strict clearance so zero overlaps occur
        # Approximate figure inches: 15.69 x 10.0
        w_in = rw * 15.69
        h_in = rh * 10.0
        txt_full = "%s\n(n = %d)" % (lbl, val)
        txt_short = "%s\n(%d)" % (lbl, val)

        # Estimate font sizes that fit comfortably inside cell
        def _fits(text_str, fs):
            lines = text_str.split("\n")
            max_chars = max(sum(1.0 if ord(ch) > 127 else 0.58 for ch in ln) for ln in lines)
            tw_in = max_chars * fs / 72.0 * 1.12
            th_in = len(lines) * fs / 72.0 * 1.38
            return tw_in <= w_in * 0.84 and th_in <= h_in * 0.82

        chosen = None
        chosen_fs = 0.0
        for fs in (9.6, 8.4, 7.4, 6.5, 5.6, 5.0, 4.5):
            if fs < min_cell_fs:
                continue
            if _fits(txt_full, fs):
                chosen, chosen_fs = txt_full, fs
                break
        if chosen is None:
            for fs in (7.0, 6.2, 5.4, 4.6):
                if fs < min_cell_fs:
                    continue
                if _fits(txt_short, fs):
                    chosen, chosen_fs = txt_short, fs
                    break
        if chosen is None and w_in > 0.24 and h_in > 0.14:
            if _fits(lbl, 4.6):
                chosen, chosen_fs = lbl, 4.6

        if chosen is not None:
            ax.text(
                rx + 0.0028, ry + rh - 0.0028, chosen,
                ha="left", va="top", fontsize=chosen_fs,
                color=cell_text_color, linespacing=1.18, zorder=5,
            )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    is_recolor, theme_pal, theme_cmap = _get_theme_colors()

    # Exact aspect ratio 2164 / 1379 = 1.569
    fig_w, fig_h = 15.69, 10.00
    ar = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas transparent overlay axis for panels a, b, c, e and panel letters
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # Invisible corner anchors to lock exact AR under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0.1)

    # Palette assignment (original Nature Methods colors by default)
    if not is_recolor:
        c_grey_box = "#DFDFDF"
        c_gold_box = "#F9C623"
        c_match = "#3C8271"
        c_mismatch = "#E08E96"
        c_uncert = "#CCCCCC"
        c_p_sky = "#6BB4DF"
        c_p_green = "#6DB344"
        c_p_olive = "#C5A85C"
        c_p_blue = "#2F8AC4"
        c_p_teal = "#238F77"
    else:
        c_grey_box = "#EAECEE"
        c_gold_box = theme_pal[1]
        c_match = theme_pal[0]
        c_mismatch = theme_pal[2] if len(theme_pal) > 2 else theme_pal[1]
        c_uncert = "#D3D6DA"
        c_p_sky = theme_pal[0]
        c_p_green = theme_pal[1]
        c_p_olive = theme_pal[2] if len(theme_pal) > 2 else theme_pal[0]
        c_p_blue = theme_pal[3 % len(theme_pal)]
        c_p_teal = theme_pal[4 % len(theme_pal)]

    # =========================================================================
    # Panel labels (a, b, c, d, e)
    # =========================================================================
    label_kw = dict(fontsize=14.0, fontweight="bold", color="#111111", ha="left", va="top", zorder=10)
    ax.text(0.008, 0.991, "a", **label_kw)
    ax.text(0.678, 0.991, "b", **label_kw)
    ax.text(0.008, 0.674, "c", **label_kw)
    ax.text(0.431, 0.674, "d", **label_kw)
    ax.text(0.008, 0.394, "e", **label_kw)

    # =========================================================================
    # Panel a: Re-aligned dataset pipeline
    # =========================================================================
    ax.text(0.025, 0.840, "重对齐数据集", rotation=90, ha="center", va="center", fontsize=10.5, color="#111111")
    _draw_bracket_left(ax, 0.043, 0.703, 0.978, tick=0.008, lw=1.1)

    _draw_stacked_box(
        ax, 0.068, 0.855, 0.072, 0.112, c_grey_box,
        "可映射的\n原始序列\n数据文件\n(公共库)", fontsize=9.0,
    )
    _draw_arrow(ax, 0.145, 0.912, 0.246, 0.912, lw=1.15)
    ax.text(0.1955, 0.927, "标准映射引擎", ha="center", va="bottom", fontsize=8.4, color="#111111")
    ax.text(0.1955, 0.896, "统一参考基线", ha="center", va="top", fontsize=8.4, color="#111111")

    _draw_stacked_box(
        ax, 0.259, 0.855, 0.072, 0.112, c_grey_box,
        "计数特征\n矩阵集合\n(n = 6,754)", fontsize=9.0,
    )

    # Data QC vertical drop & left branches
    trunk_x = 0.296
    ax.plot([trunk_x, trunk_x], [0.853, 0.728], color="#111111", lw=1.1, zorder=3)
    qc_items = [
        (0.818, "去除重复项 (n = 777)"),
        (0.773, "去除低置信度映射 (n = 1,360)"),
        (0.728, "去除低规模矩阵 (n = 802)"),
    ]
    for qy, qtxt in qc_items:
        _draw_arrow(ax, trunk_x, qy, 0.273, qy, lw=1.0, head_length=5.0, head_width=3.5)
        ax.text(0.268, qy, qtxt, ha="right", va="center", fontsize=8.7, color="#111111")
    _draw_bracket_left(ax, 0.088, 0.715, 0.831, tick=0.007, lw=1.05)
    ax.text(0.076, 0.773, "数据质控", rotation=90, ha="center", va="center", fontsize=8.8, color="#111111")

    # Trunk continues right then up for Meta QC
    meta_x = 0.398
    ax.plot([trunk_x, meta_x, meta_x], [0.728, 0.728, 0.955], color="#111111", lw=1.1, zorder=3)
    ax.text(0.385, 0.836, "核查提交者提供的元信息", rotation=90, ha="center", va="center", fontsize=8.8, color="#111111")

    meta_items = [
        (0.955, "元信息不完整 (n = 407)"),
        (0.912, "离线仿真样本 (n = 1,218)"),
        (0.868, "初始期样本 (n = 132)"),
    ]
    for my, mtxt in meta_items:
        _draw_arrow(ax, meta_x, my, 0.436, my, lw=1.0, head_length=5.0, head_width=3.5)
        ax.text(0.442, my, mtxt, ha="left", va="center", fontsize=8.7, color="#111111")
    _draw_bracket_right(ax, 0.592, 0.855, 0.968, tick=0.007, lw=1.05)
    ax.text(0.606, 0.911, "元信息质控", rotation=-90, ha="center", va="center", fontsize=8.8, color="#111111")

    # Arrow to re-aligned matrices gold box + summary box
    _draw_arrow(ax, meta_x, 0.764, 0.437, 0.764, lw=1.05, head_length=5.2, head_width=3.6)
    _draw_stacked_box(
        ax, 0.450, 0.707, 0.072, 0.114, c_gold_box,
        "重对齐\n特征矩阵\n(n = 2,058)", fontsize=9.0,
        text_color=_text_color_for(c_gold_box),
    )
    sum_a = Rectangle((0.522, 0.707), 0.128, 0.114, facecolor="#FFFFFF", edgecolor="#111111", lw=1.0, zorder=2)
    ax.add_patch(sum_a)
    ax.text(
        0.586, 0.764,
        r"$12.60 \times 10^{6}$ 条记录" + "\n来自异常组 (n = 632) 与\n常规组 (n = 1,426)\n独立样本",
        ha="center", va="center", fontsize=8.6, color="#111111", linespacing=1.28, zorder=5,
    )

    # =========================================================================
    # Panel b: Curated dataset
    # =========================================================================
    ax.text(0.696, 0.840, "整合汇编数据集", rotation=90, ha="center", va="center", fontsize=10.5, color="#111111")
    _draw_bracket_left(ax, 0.713, 0.703, 0.978, tick=0.008, lw=1.1)

    _draw_stacked_box(
        ax, 0.739, 0.855, 0.075, 0.112, c_grey_box,
        "文献来源数据\n(计数矩阵或\n预处理特征\n矩阵集合)", fontsize=8.5,
    )
    _draw_arrow(ax, 0.819, 0.912, 0.888, 0.912, lw=1.15)
    ax.text(0.8535, 0.927, "归集汇总", ha="center", va="bottom", fontsize=8.4, color="#111111")
    ax.text(0.8535, 0.896, "重标元信息", ha="center", va="top", fontsize=8.4, color="#111111")

    _draw_stacked_box(
        ax, 0.902, 0.855, 0.076, 0.112, c_gold_box,
        "多源参考\n特征矩阵\n(n = 6,204)", fontsize=9.0,
        text_color=_text_color_for(c_gold_box),
    )

    sum_b = Rectangle((0.728, 0.707), 0.252, 0.114, facecolor="#FFFFFF", edgecolor="#111111", lw=1.0, zorder=2)
    ax.add_patch(sum_b)
    ax.text(0.854, 0.799, r"$33.90 \times 10^{6}$ 条记录", ha="center", va="center", fontsize=9.2, color="#111111", zorder=5)
    ax.text(
        0.790, 0.744,
        "独立样本数:\n异常组 (n = 931) 与\n常规组 (n = 5,273)",
        ha="center", va="center", fontsize=8.4, color="#111111", linespacing=1.28, zorder=5,
    )
    ax.text(
        0.916, 0.744,
        "矩阵类型:\n计数矩阵 (n = 5,634)\n预处理矩阵 (n = 570)",
        ha="center", va="center", fontsize=8.4, color="#111111", linespacing=1.28, zorder=5,
    )

    # =========================================================================
    # Panel c: Metadata annotation workflow
    # =========================================================================
    ax.text(0.025, 0.542, "元信息标注流程", rotation=90, ha="center", va="center", fontsize=10.5, color="#111111")
    _draw_bracket_left(ax, 0.043, 0.422, 0.658, tick=0.008, lw=1.1)

    _draw_stacked_box(
        ax, 0.064, 0.525, 0.059, 0.104, c_grey_box,
        "计数特征\n矩阵集合", fontsize=8.0,
    )
    # Vertical ID box
    id_box = Rectangle((0.132, 0.525), 0.022, 0.104, facecolor="#FFFFFF", edgecolor="#111111", lw=1.0, zorder=3)
    ax.add_patch(id_box)
    ax.text(0.143, 0.577, "编号 / 索引 #", rotation=90, ha="center", va="center", fontsize=7.8, color="#111111", zorder=5)

    # Parse arrow to sample description
    _draw_arrow(ax, 0.155, 0.577, 0.194, 0.577, lw=1.05, head_length=5.0, head_width=3.5)
    ax.text(0.1745, 0.591, "解析器", ha="center", va="bottom", fontsize=7.4, color="#111111")
    ax.text(0.219, 0.577, "样本描述\n文本", ha="center", va="center", fontsize=8.0, color="#111111", linespacing=1.25)

    # Flow from Sample description -> AI Round 1 -> AI Round 2
    ax.plot([0.246, 0.273, 0.273], [0.577, 0.577, 0.658], color="#111111", lw=1.05, zorder=3)
    ax.plot([0.273, 0.328], [0.658, 0.658], color="#111111", lw=1.05, zorder=3)
    _draw_arrow(ax, 0.328, 0.658, 0.328, 0.638, lw=1.05, head_length=4.5, head_width=3.2)
    ax.text(0.311, 0.640, "第1轮", rotation=90, ha="center", va="center", fontsize=6.8, color="#333333")
    _draw_ai_icon(ax, 0.328, 0.618, r=0.0085, color="#111111")
    ax.text(0.298, 0.618, "智能体", ha="center", va="center", fontsize=7.6, color="#111111")
    ax.text(0.348, 0.638, "标注元信息", ha="left", va="center", fontsize=8.4, color="#111111")

    _draw_arrow(ax, 0.328, 0.600, 0.328, 0.562, lw=1.05, head_length=4.5, head_width=3.2)
    ax.text(0.311, 0.576, "第2轮", rotation=90, ha="center", va="center", fontsize=6.8, color="#333333")
    _draw_ai_icon(ax, 0.328, 0.542, r=0.0085, color="#111111")
    ax.text(0.298, 0.542, "智能体", ha="center", va="center", fontsize=7.6, color="#111111")
    ax.text(0.348, 0.565, "统一术语规范", ha="left", va="center", fontsize=8.4, color="#111111")

    # Down arrow from ID box to human annotate
    _draw_arrow(ax, 0.143, 0.524, 0.143, 0.456, lw=1.05, head_length=5.0, head_width=3.5)
    _draw_person(ax, 0.129, 0.484, scale=0.88, color="#111111")
    ax.text(0.153, 0.490, "标注", rotation=90, ha="center", va="center", fontsize=7.4, color="#111111")

    # Cross-validate team of 3 human icons
    _draw_person(ax, 0.211, 0.502, scale=0.82, color=c_p_sky)
    _draw_person(ax, 0.199, 0.476, scale=0.82, color=c_p_green)
    _draw_person(ax, 0.217, 0.476, scale=0.82, color=c_p_olive)
    ax.plot([0.152, 0.190, 0.190], [0.455, 0.455, 0.515], color="#111111", lw=1.0, zorder=3)
    ax.plot([0.190, 0.233], [0.515, 0.515], color="#111111", lw=1.0, zorder=3)
    _draw_arrow(ax, 0.233, 0.515, 0.233, 0.456, lw=1.0, head_length=4.5, head_width=3.2)
    ax.text(0.244, 0.485, "交叉验证", rotation=90, ha="center", va="center", fontsize=7.4, color="#111111")

    # Cross-check team of 3 human icons
    _draw_arrow(ax, 0.328, 0.524, 0.328, 0.456, lw=1.0, head_length=4.5, head_width=3.2)
    _draw_person(ax, 0.312, 0.502, scale=0.82, color="#111111")
    _draw_person(ax, 0.300, 0.476, scale=0.82, color=c_p_blue)
    _draw_person(ax, 0.318, 0.476, scale=0.82, color=c_p_teal)
    ax.text(0.341, 0.485, "交叉复核", rotation=90, ha="center", va="center", fontsize=7.4, color="#111111")

    # Legend human icon
    _draw_person(ax, 0.068, 0.453, scale=0.72, color="#808080")
    ax.text(0.080, 0.456, "人工\n标注员", ha="left", va="center", fontsize=7.0, color="#333333", linespacing=1.15)

    # Bottom metadata summary line
    ax.text(0.220, 0.431, "元信息: 类别、模块、状态、亚型、区室、属性A、属性B、...", ha="center", va="center", fontsize=7.6, color="#111111")

    # =========================================================================
    # Panel d: Stacked bar charts (Overall & Module identity)
    # =========================================================================
    overall_labels = [
        "类别\n(73.03%)", "模块\n(85.47%)", "状态\n(79.11%)", "亚型\n(92.08%)", "区室\n(85.47%)",
    ]
    overall_match = np.array([0.7303, 0.8547, 0.7911, 0.9208, 0.8547])
    overall_mism = np.array([0.1450, 0.0550, 0.1550, 0.0320, 0.0550])
    overall_unc = np.clip(1.0 - overall_match - overall_mism, 0.0, 1.0)

    ax_d1 = fig.add_axes([0.482, 0.494, 0.088, 0.142])
    x1 = np.arange(len(overall_labels))
    ax_d1.bar(x1, overall_match, width=0.76, color=c_match, edgecolor="none")
    ax_d1.bar(x1, overall_mism, width=0.76, bottom=overall_match, color=c_mismatch, edgecolor="none")
    ax_d1.bar(x1, overall_unc, width=0.76, bottom=overall_match + overall_mism, color=c_uncert, edgecolor="none")
    ax_d1.set_title("总体", fontsize=10.0, pad=10, color="#111111")
    ax_d1.set_xlim(-0.55, len(overall_labels) - 0.45)
    ax_d1.set_ylim(0.0, 1.02)
    ax_d1.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d1.set_yticklabels(["0.00", "0.20", "0.40", "0.60", "0.80", "1.00"], fontsize=7.6, color="#222222")
    ax_d1.set_xticks(x1)
    ax_d1.set_xticklabels(overall_labels, rotation=90, ha="center", va="top", fontsize=6.6, color="#111111")
    ax_d1.tick_params(axis="x", length=0, pad=3)
    ax_d1.tick_params(axis="y", length=3, width=0.7, color="#333333", pad=2)
    for sp in ("top", "right"):
        ax_d1.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_d1.spines[sp].set_color("#333333")
        ax_d1.spines[sp].set_linewidth(0.8)

    # Right stacked bar chart: 46 modules
    mod_data = [
        ("总体", 0.855, 0.055), ("流路", 0.865, 0.045), ("中枢", 0.820, 0.080),
        ("主核", 0.785, 0.045), ("底层", 0.980, 0.020), ("表层", 0.790, 0.060),
        ("内环", 0.765, 0.145), ("入口", 0.770, 0.030), ("气道", 0.735, 0.095),
        ("视窗", 0.915, 0.085), ("滤器", 1.000, 0.000), ("高维腔", 1.000, 0.000),
        ("回流", 0.960, 0.000), ("管网", 0.860, 0.000), ("前级", 1.000, 0.000),
        ("气隙", 0.520, 0.480), ("通道", 0.350, 0.650), ("校准", 1.000, 0.000),
        ("支路", 1.000, 0.000), ("缓冲", 1.000, 0.000), ("次表", 0.100, 0.800),
        ("调节", 0.880, 0.120), ("内核", 1.000, 0.000), ("支架", 1.000, 0.000),
        ("导槽", 1.000, 0.000), ("源端", 1.000, 0.000), ("节点", 0.750, 0.250),
        ("采口", 1.000, 0.000), ("润液", 1.000, 0.000), ("储仓", 1.000, 0.000),
        ("泵站", 1.000, 0.000), ("框架", 1.000, 0.000), ("未定", 1.000, 0.000),
        ("辅核", 1.000, 0.000), ("排管", 1.000, 0.000), ("稳压", 1.000, 0.000),
        ("汇槽", 1.000, 0.000), ("连管", 1.000, 0.000), ("母线", 1.000, 0.000),
        ("废液", 1.000, 0.000), ("分液", 1.000, 0.000), ("声口", 0.000, 0.000),
        ("阀口", 0.000, 0.650), ("积液", 0.000, 0.000), ("旁路", 0.000, 0.000),
        ("端子", 0.000, 0.000),
    ]
    m_lbls = [d[0] for d in mod_data]
    m_mat = np.array([d[1] for d in mod_data])
    m_mis = np.array([d[2] for d in mod_data])
    m_unc = np.clip(1.0 - m_mat - m_mis, 0.0, 1.0)

    ax_d2 = fig.add_axes([0.614, 0.494, 0.372, 0.142])
    x2 = np.arange(len(m_lbls))
    ax_d2.bar(x2, m_mat, width=0.80, color=c_match, edgecolor="none", label="一致")
    ax_d2.bar(x2, m_mis, width=0.80, bottom=m_mat, color=c_mismatch, edgecolor="none", label="不一致")
    ax_d2.bar(x2, m_unc, width=0.80, bottom=m_mat + m_mis, color=c_uncert, edgecolor="none", label="不确定")
    ax_d2.set_xlim(-0.6, len(m_lbls) - 0.4)
    ax_d2.set_ylim(0.0, 1.02)
    ax_d2.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d2.set_yticklabels(["0.00", "0.20", "0.40", "0.60", "0.80", "1.00"], fontsize=7.6, color="#222222")
    ax_d2.set_xticks(x2)
    ax_d2.set_xticklabels(m_lbls, rotation=90, ha="center", va="top", fontsize=6.0, color="#111111")
    ax_d2.tick_params(axis="x", length=0, pad=3)
    ax_d2.tick_params(axis="y", length=3, width=0.7, color="#333333", pad=2)
    for sp in ("top", "right"):
        ax_d2.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_d2.spines[sp].set_color("#333333")
        ax_d2.spines[sp].set_linewidth(0.8)

    # Inline title + flat legend directly above ax_d2
    ax.text(0.790, 0.656, "模块标识", ha="right", va="center", fontsize=10.6, fontweight="normal", color="#111111")
    leg_items = [(0.803, c_match, "一致"), (0.858, c_mismatch, "不一致"), (0.923, c_uncert, "不确定")]
    for lx, lc, ltxt in leg_items:
        ax.add_patch(Rectangle((lx, 0.648), 0.011, 0.017, facecolor=lc, edgecolor="none", zorder=5))
        ax.text(lx + 0.014, 0.656, ltxt, ha="left", va="center", fontsize=9.4, color="#111111", zorder=5)

    # =========================================================================
    # Panel e: Multi-level nested treemap (1:1 structural match, desensitized)
    # =========================================================================
    def _tcol(orig_hex, idx):
        if not is_recolor:
            return orig_hex
        if theme_cmap is not None:
            return _rgb_to_hex(theme_cmap((idx * 0.137 + 0.08) % 0.90)[:3])
        base = theme_pal[idx % len(theme_pal)]
        shift = (idx // len(theme_pal)) % 3
        if shift == 1:
            return _mix(base, "#FFFFFF", 0.28)
        if shift == 2:
            return _mix(base, "#1F2328", 0.22)
        return base

    # 1. Blood -> 流路
    blood_items = [
        ("状态-01", 80), ("状态-02", 42), ("状态-03", 33), ("状态-04", 30),
        ("状态-05", 29), ("状态-06", 28), ("状态-07", 27), ("状态-08", 26),
        ("状态-09", 24), ("状态-10", 17), ("状态-11", 15), ("状态-12", 15),
        ("状态-13", 13), ("状态-14", 9), ("状态-15", 8), ("状态-16", 8),
        ("状态-17", 7), ("状态-18", 7), ("状态-19", 7), ("状态-20", 6),
        ("状态-21", 6), ("状态-22", 5), ("状态-23", 5), ("状态-24", 5),
        ("状态-25", 4), ("状态-26", 4), ("状态-27", 4), ("状态-28", 4),
        ("状态-29", 4), ("状态-30", 4), ("状态-31", 3), ("状态-32", 3),
        ("状态-33", 3), ("状态-34", 2), ("状态-35", 2), ("状态-36", 2),
        ("状态-37", 2), ("状态-38", 2), ("", 1), ("", 1), ("", 1), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.018, 0.008, 0.336, 0.372, "流路", blood_items,
        _tcol("#80C3DF", 0), header_h=0.022, title_color="#224A5E" if not is_recolor else None,
        cell_text_color="#1B3A4B" if not is_recolor else None, ar=ar,
    )

    # 2. Brain -> 中枢
    brain_items = [
        ("簇-A1", 36), ("簇-A2", 14), ("簇-A3", 13), ("簇-A4", 10),
        ("簇-A5", 9), ("簇-A6", 8), ("簇-A7", 7), ("簇-A8", 5),
        ("簇-A9", 3), ("簇-A10", 3), ("簇-A11", 2), ("簇-A12", 2),
        ("簇-A13", 2), ("", 1), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.358, 0.175, 0.138, 0.205, "中枢", brain_items,
        _tcol("#5B56A4", 1), header_h=0.021, ar=ar,
    )

    # 3. Bone marrow -> 底层
    bm_items = [
        ("簇-B1", 39), ("簇-B2", 9), ("簇-B3", 8), ("簇-B4", 8),
        ("簇-B5", 6), ("簇-B6", 4), ("簇-B7", 3), ("簇-B8", 3),
        ("簇-B9", 2), ("簇-B10", 2), ("", 1), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.358, 0.008, 0.138, 0.163, "底层", bm_items,
        _tcol("#2B8A3E", 2), header_h=0.020, ar=ar,
    )

    # 4. Skin -> 表层
    skin_items = [
        ("簇-C1", 21), ("簇-C2", 9), ("簇-C3", 8), ("簇-C4", 6),
        ("簇-C5", 6), ("簇-C6", 5), ("簇-C7", 4), ("簇-C8", 3),
        ("簇-C9", 3), ("簇-C10", 3), ("簇-C11", 3), ("簇-C12", 2),
        ("簇-C13", 2), ("", 2), ("", 1), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.500, 0.202, 0.114, 0.178, "表层", skin_items,
        _tcol("#4C662B", 3), header_h=0.020, ar=ar,
    )

    # 5. Intestine -> 内环
    int_items = [
        ("簇-D1", 56), ("簇-D2", 14), ("簇-D3", 7), ("簇-D4", 2),
        ("簇-D5", 2), ("", 2), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.500, 0.008, 0.114, 0.190, "内环", int_items,
        _tcol("#E87A4A", 4), header_h=0.020, title_color="#6E2E14" if not is_recolor else None,
        cell_text_color="#4D1F0D" if not is_recolor else None, ar=ar,
    )

    # 6. Liver -> 主核
    liv_items = [
        ("簇-E1", 30), ("簇-E2", 16), ("簇-E3", 10), ("簇-E4", 9),
        ("簇-E5", 4), ("簇-E6", 4), ("簇-E7", 3), ("", 2),
    ]
    _draw_treemap_group(
        ax, 0.618, 0.196, 0.095, 0.184, "主核", liv_items,
        _tcol("#F3EAC2", 5), header_h=0.020, title_color="#6B591F" if not is_recolor else None,
        cell_text_color="#4D3F13" if not is_recolor else None, ar=ar,
    )

    # 7. Lung -> 气道
    lung_items = [
        ("簇-F1", 42), ("簇-F2", 15), ("簇-F3", 4), ("簇-F4", 2),
        ("", 2), ("", 1),
    ]
    _draw_treemap_group(
        ax, 0.618, 0.008, 0.095, 0.184, "气道", lung_items,
        _tcol("#E88B14", 6), header_h=0.020, title_color="#613700" if not is_recolor else None,
        cell_text_color="#402400" if not is_recolor else None, ar=ar,
    )

    # 8. Mouth -> 入口
    mouth_items = [("簇-G1", 39), ("簇-G2", 8), ("簇-G3", 7), ("簇-G4", 4)]
    _draw_treemap_group(
        ax, 0.717, 0.228, 0.095, 0.152, "入口", mouth_items,
        _tcol("#995128", 7), header_h=0.020, ar=ar,
    )

    # 9. Kidney -> 滤器
    kid_items = [("簇-H1", 38), ("", 4)]
    _draw_treemap_group(
        ax, 0.717, 0.122, 0.095, 0.102, "滤器", kid_items,
        _tcol("#EBEBEB", 8), header_h=0.020, title_color="#3D3D3D" if not is_recolor else None,
        cell_text_color="#2A2A2A" if not is_recolor else None, ar=ar,
    )

    # 10. Fluid_cerebrospinal -> 高维腔
    fcs_items = [("簇-I1", 15), ("簇-I2", 8), ("簇-I3", 6), ("簇-I4", 4), ("", 2), ("", 2), ("", 1)]
    _draw_treemap_group(
        ax, 0.717, 0.008, 0.095, 0.110, "高维腔", fcs_items,
        _tcol("#1B2D5E", 9), header_h=0.020, ar=ar,
    )

    # Right multi-block cluster (x: 0.816 .. 0.992)
    # Row 1 (top)
    _draw_treemap_group(ax, 0.816, 0.273, 0.068, 0.107, "前级", [("簇-J1", 31)], _tcol("#EC8561", 10), header_h=0.019, title_color="#5C2816" if not is_recolor else None, cell_text_color="#401B0E" if not is_recolor else None, ar=ar)
    _draw_treemap_group(ax, 0.888, 0.273, 0.062, 0.107, "管网", [("簇-K1", 21), ("", 5)], _tcol("#5EA83A", 11), header_h=0.019, ar=ar)
    _draw_treemap_group(ax, 0.954, 0.273, 0.038, 0.107, "回流", [("簇-L1", 14), ("", 6), ("", 2)], _tcol("#25B08C", 12), header_h=0.019, title_fs=6.8, ar=ar)

    # Row 2
    _draw_treemap_group(ax, 0.816, 0.178, 0.047, 0.091, "通道", [("M1", 9), ("M2", 9)], _tcol("#ECD6A4", 13), header_h=0.018, title_fs=6.8, title_color="#574720" if not is_recolor else None, cell_text_color="#3E3214" if not is_recolor else None, ar=ar)
    _draw_treemap_group(ax, 0.867, 0.178, 0.043, 0.091, "气隙", [("N1", 7), ("", 3), ("", 2), ("", 2)], _tcol("#AD8318", 14), header_h=0.018, title_fs=6.8, ar=ar)
    _draw_treemap_group(ax, 0.914, 0.178, 0.038, 0.091, "导槽", [("P1", 13)], _tcol("#C78A3C", 15), header_h=0.018, title_fs=6.6, ar=ar)
    _draw_treemap_group(ax, 0.956, 0.178, 0.036, 0.091, "调节", [("Q1", 7), ("", 3), ("", 2), ("", 2)], _tcol("#7A7F80", 16), header_h=0.018, title_fs=6.6, ar=ar)

    # Row 3 & 4
    _draw_treemap_group(ax, 0.816, 0.088, 0.047, 0.086, "次表", [("R1", 10), ("", 4), ("", 2), ("", 2)], _tcol("#243A3C", 17), header_h=0.018, title_fs=6.8, ar=ar)
    _draw_treemap_group(ax, 0.816, 0.008, 0.047, 0.076, "视窗", [("S1", 14)], _tcol("#6FB4E0", 18), header_h=0.018, title_fs=6.8, ar=ar)

    _draw_treemap_group(ax, 0.867, 0.130, 0.034, 0.044, "润液", [("", 8)], _tcol("#F2DDD1", 19), header_h=0.016, title_fs=6.0, title_color="#594032" if not is_recolor else None, ar=ar)
    _draw_treemap_group(ax, 0.867, 0.068, 0.034, 0.058, "支路", [("", 9)], _tcol("#A3727F", 20), header_h=0.016, title_fs=6.0, ar=ar)
    _draw_treemap_group(ax, 0.867, 0.008, 0.034, 0.056, "储仓", [("", 7)], _tcol("#F6F5E3", 21), header_h=0.016, title_fs=6.0, title_color="#4D4A2F" if not is_recolor else None, ar=ar)

    _draw_treemap_group(ax, 0.905, 0.130, 0.032, 0.044, "源端", [("", 6), ("", 2)], _tcol("#EAEAF0", 22), header_h=0.016, title_fs=5.8, title_color="#3B3B47" if not is_recolor else None, ar=ar)
    _draw_treemap_group(ax, 0.905, 0.092, 0.032, 0.034, "泵站", [("", 5)], _tcol("#66B09D", 23), header_h=0.015, title_fs=5.6, ar=ar)
    _draw_treemap_group(ax, 0.905, 0.049, 0.032, 0.039, "缓冲", [("", 6)], _tcol("#C95B93", 24), header_h=0.015, title_fs=5.6, ar=ar)
    _draw_treemap_group(ax, 0.905, 0.008, 0.032, 0.037, "辅核", [("", 4)], _tcol("#2F8546", 25), header_h=0.015, title_fs=5.6, ar=ar)

    _draw_treemap_group(ax, 0.941, 0.130, 0.026, 0.044, "框架", [("", 6), ("", 2)], _tcol("#9E3E93", 26), header_h=0.015, title_fs=5.6, ar=ar)
    _draw_treemap_group(ax, 0.971, 0.130, 0.021, 0.044, "未定", [("", 7)], _tcol("#DFDFDE", 27), header_h=0.015, title_fs=5.2, title_color="#3A3A38" if not is_recolor else None, ar=ar)
    _draw_treemap_group(ax, 0.941, 0.092, 0.026, 0.034, "稳压", [("", 4)], _tcol("#DB6C9A", 28), header_h=0.014, title_fs=5.2, ar=ar)
    _draw_treemap_group(ax, 0.971, 0.092, 0.021, 0.034, "汇槽", [("", 4)], _tcol("#90B228", 29), header_h=0.014, title_fs=5.2, ar=ar)

    # Bottom tiny 2x4 tile grid (x: 0.941..0.992, y: 0.008..0.088)
    tiny_tiles = [
        (0.941, 0.049, 0.012, 0.039, "#DB3773", 30),
        (0.955, 0.049, 0.012, 0.039, "#E65A7D", 31),
        (0.969, 0.049, 0.011, 0.039, "#F5D831", 32),
        (0.982, 0.049, 0.010, 0.039, "#E89D72", 33),
        (0.941, 0.008, 0.012, 0.037, "#173222", 34),
        (0.955, 0.008, 0.012, 0.037, "#A65E79", 35),
        (0.969, 0.008, 0.011, 0.037, "#A63A50", 36),
        (0.982, 0.008, 0.010, 0.037, "#524A42", 37),
    ]
    for tx, ty, tw, th, tcol, tidx in tiny_tiles:
        ax.add_patch(Rectangle((tx, ty), tw, th, facecolor=_tcol(tcol, tidx), edgecolor="#FFFFFF", lw=0.6, zorder=3))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
