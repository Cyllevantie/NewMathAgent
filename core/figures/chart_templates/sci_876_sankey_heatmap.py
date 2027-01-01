# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=np.float64)


def _blend_ribbon(canvas, x0, x1, y0_top, y0_bot, y1_top, y1_bot,
                  rgb0, rgb1, a0, a1, scale=2, gamma=1.0):
    """Render a smooth cubic-Hermite Sankey ribbon with horizontal gradient via source-over alpha."""
    H, W, _ = canvas.shape
    ix0 = max(0, int(np.floor(x0 * scale)))
    ix1 = min(W - 1, int(np.ceil(x1 * scale)))
    if ix1 <= ix0:
        return

    xs = np.arange(ix0, ix1 + 1, dtype=np.float64)
    u = np.clip((xs / scale - x0) / max(x1 - x0, 1e-6), 0.0, 1.0)
    # Smooth cubic Hermite interpolation (horizontal tangents at both endpoints)
    s = 3.0 * u * u - 2.0 * u * u * u
    # Subtle ease for color/alpha progression
    cg = u ** gamma

    yt = (y0_top + (y1_top - y0_top) * s) * scale
    yb = (y0_bot + (y1_bot - y0_bot) * s) * scale

    col_r = rgb0[0] + (rgb1[0] - rgb0[0]) * cg
    col_g = rgb0[1] + (rgb1[1] - rgb0[1]) * cg
    col_b = rgb0[2] + (rgb1[2] - rgb0[2]) * cg
    col_a = a0 + (a1 - a0) * cg

    iy_min = max(0, int(np.floor(np.min(yt))) - 1)
    iy_max = min(H - 1, int(np.ceil(np.max(yb))) + 1)
    if iy_max < iy_min:
        return

    ys = np.arange(iy_min, iy_max + 1, dtype=np.float64)[:, None]
    yt_row = yt[None, :]
    yb_row = yb[None, :]

    # Soft 1px antialiased vertical edges
    cov = np.clip(np.minimum(ys - yt_row + 0.5, yb_row - ys + 0.5), 0.0, 1.0)
    alpha = cov * col_a[None, :]

    region = canvas[iy_min:iy_max + 1, ix0:ix1 + 1, :]
    inv_a = 1.0 - alpha
    region[:, :, 0] = region[:, :, 0] * inv_a + col_r[None, :] * alpha
    region[:, :, 1] = region[:, :, 1] * inv_a + col_g[None, :] * alpha
    region[:, :, 2] = region[:, :, 2] * inv_a + col_b[None, :] * alpha


def _resolve_colors():
    """Return node colors, neutral bar color, left-ribbon RGB, and recolor flag."""
    base_right_colors = [
        "#B9B9B9",  # 0  基线组
        "#3DB6E8",  # 1  1 天
        "#51BABE",  # 2  4 天
        "#71B98E",  # 3  7 天
        "#A1B169",  # 4  14 天
        "#D0A25F",  # 5  1 个月
        "#F5906E",  # 6  2 个月
        "#16B9E5",  # 7  轻度
        "#CA99C5",  # 8  重度
        "#F183AB",  # 9  完全
        "#F5E24F",  # 10 冲击
        "#395FAB",  # 11 半程
        "#A32389",  # 12 高阶段
        "#F27066",  # 13 甲型组
        "#AA5FA5",  # 14 策略A
        "#C9DA2E",  # 15 策略B
        "#3A6CA0",  # 16 基准标记
        "#36A048",  # 17 变体C
    ]
    gray_bar = "#B9B9B9"
    left_rib_rgb = _hex_to_rgb("#B8B8B8")
    left_rib_end_rgb = _hex_to_rgb("#B5B5B5")
    recolor = False

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    n_col = len(base_right_colors) - 1
    if cmap_env:
        recolor = True
        cmap = plt.get_cmap(cmap_env)
        cols = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.94, n_col)]
        right_colors = [mcolors.to_hex(cmap(0.25))] + cols
        gray_bar = mcolors.to_hex(cmap(0.32))
        left_rib_rgb = _hex_to_rgb(mcolors.to_hex(cmap(0.20)))
        left_rib_end_rgb = _hex_to_rgb(mcolors.to_hex(cmap(0.58)))
        return right_colors, gray_bar, left_rib_rgb, left_rib_end_rgb, recolor

    if pal_env or cust_env:
        recolor = True
        pal = list(get_palette("auto"))
        if len(pal) == 0:
            pal = base_right_colors[1:]
        # Interpolate smoothly across palette entries when fewer than 17 colors
        if len(pal) >= n_col:
            cols = [mcolors.to_hex(c) for c in pal[:n_col]]
        else:
            p_rgb = np.array([mcolors.to_rgb(c) for c in pal])
            idx_src = np.linspace(0.0, 1.0, len(pal))
            idx_dst = np.linspace(0.0, 1.0, n_col)
            interp = np.stack([np.interp(idx_dst, idx_src, p_rgb[:, k]) for k in range(3)], axis=1)
            cols = [mcolors.to_hex(interp[i]) for i in range(n_col)]
        gray_bar = mcolors.to_hex(pal[0])
        right_colors = [gray_bar] + cols
        left_rib_rgb = _hex_to_rgb(pal[min(1, len(pal) - 1)])
        left_rib_end_rgb = _hex_to_rgb(pal[0])
        return right_colors, gray_bar, left_rib_rgb, left_rib_end_rgb, recolor

    return base_right_colors, gray_bar, left_rib_rgb, left_rib_end_rgb, recolor


def main():
    W, H = 886, 588
    SCALE = 2
    right_colors, gray_bar, left_rib0, left_rib1, recolor = _resolve_colors()

    # Exact column x bounds (matching reference image geometry)
    xL_grp0, xL_grp1 = 85, 96       # vertical group bracket bar ("压缩")
    xL_sub0, xL_sub1 = 101, 107     # inner sub-bars under "压缩"
    xL0, xL1 = 85, 107              # full-width bars ("基线组", "冲击", "半程")
    xM0, xM1 = 363, 384             # middle column bars
    xR0, xR1 = 634, 656             # right column bars

    # Column 1 (Left) nodes: (y0, y1, label, is_sub)
    left_nodes = [
        (131, 152, "基线组", False),
        (160, 182, "轻度", True),
        (190, 401, "中度", True),
        (410, 431, "重度", True),
        (439, 461, "完全", True),
        (469, 492, "冲击", False),
        (499, 522, "半程", False),
    ]

    # Column 2 (Middle) nodes: (y0, y1, label)
    mid_nodes = [
        (149, 172, "1 天"),
        (179, 202, "4 天"),
        (214, 399, "7 天"),
        (409, 432, "14 天"),
        (440, 462, "1 个月"),
        (471, 536, "2 个月"),
    ]

    # Column 3 (Right) nodes: (y0, y1, label)
    right_labels = [
        "基线组",
        "1 天",
        "4 天",
        "7 天",
        "14 天",
        "1 个月",
        "2 个月",
        "轻度",
        "重度",
        "完全",
        "冲击",
        "半程",
        "高阶段",
        "甲型组",
        "策略A",
        "策略B",
        "基准标记",
        "变体C",
    ]
    right_spans = [
        (90, 113),
        (116, 138),
        (142, 163),
        (167, 189),
        (193, 214),
        (218, 240),
        (244, 265),
        (269, 291),
        (295, 316),
        (320, 342),
        (346, 367),
        (371, 393),
        (397, 418),
        (422, 444),
        (448, 469),
        (473, 495),
        (499, 520),
        (524, 546),
    ]

    # White RGBA-like float canvas (RGB only, composited in exact painter order)
    canvas = np.ones((H * SCALE, W * SCALE, 3), dtype=np.float64)

    # Alpha tuning (subtle watercolor gradient matching Nature reference; stronger under recolor mode)
    l_a0, l_a1 = (0.08, 0.46) if not recolor else (0.28, 0.70)
    r_a0_h, r_a1_h = (0.03, 0.42) if not recolor else (0.16, 0.68)
    r_a0_c, r_a1_c = (0.04, 0.50) if not recolor else (0.18, 0.72)

    # --- 1. Direct top band: Left "基线组" -> Right "基线组" ---
    u_rgb = _hex_to_rgb(right_colors[0])
    _blend_ribbon(canvas, xL1, xR0, 131, 152, 90, 113,
                  left_rib0 if recolor else _hex_to_rgb("#E2E2E2"),
                  u_rgb if recolor else _hex_to_rgb("#C9C9C9"),
                  0.52 if not recolor else 0.70, 0.70 if not recolor else 0.80,
                  scale=SCALE, gamma=0.9)

    # --- 2. Left -> Middle ribbons (subtle gray gradients, light at left -> darker at middle) ---
    left_mid_flows = [
        # (y0_top, y0_bot, y1_top, y1_bot, a0, a1)
        # 轻度 -> 7 天 (top slot)
        (160, 182, 214, 236, 0.14, 0.52),
        # 中度 splits:
        # -> 1 天
        (190, 213, 149, 172, 0.10, 0.44),
        # -> 4 天
        (213, 236, 179, 202, 0.10, 0.44),
        # -> 7 天 (wide central core band)
        (236, 328, 236, 328, 0.12, 0.48),
        # -> 14 天
        (328, 351, 409, 432, 0.12, 0.48),
        # -> 1 个月
        (351, 374, 440, 462, 0.12, 0.48),
        # -> 2 个月 (expanding fan)
        (374, 401, 471, 536, 0.12, 0.52),
        # 重度 -> 7 天
        (410, 431, 328, 351, 0.12, 0.46),
        # 完全 -> 7 天
        (439, 461, 351, 374, 0.12, 0.46),
        # 冲击 -> 7 天
        (469, 492, 374, 387, 0.12, 0.44),
        # 半程 -> 7 天
        (499, 522, 387, 399, 0.12, 0.44),
    ]
    for y0t, y0b, y1t, y1b, a0, a1 in left_mid_flows:
        use_a0 = l_a0 if not recolor else min(0.45, a0 + 0.18)
        use_a1 = l_a1 if not recolor else min(0.80, a1 + 0.22)
        _blend_ribbon(canvas, xL1, xM0, y0t, y0b, y1t, y1b,
                      left_rib0, left_rib1, use_a0, use_a1, scale=SCALE, gamma=1.15)

    # --- 3. Middle -> Right ribbons (layered exact painter order for woven transparency) ---
    def _mr(m_top, m_bot, r_idx, a0, a1, gamma=1.1):
        rt, rb = right_spans[r_idx]
        c = _hex_to_rgb(right_colors[r_idx])
        _blend_ribbon(canvas, xM1, xR0, m_top, m_bot, rt, rb,
                      c, c, a0, a1, scale=SCALE, gamma=gamma)

    # Horizontal subtle bands (重度, 完全, 冲击, 半程)
    _mr(295, 316, 8,  r_a0_h, r_a1_h, gamma=1.2)   # 重度 (lilac)
    _mr(320, 342, 9,  r_a0_h, r_a1_h, gamma=1.2)   # 完全 (pink)
    _mr(346, 367, 10, r_a0_h, r_a1_h, gamma=1.2)   # 冲击 (yellow)
    _mr(371, 393, 11, r_a0_h, r_a1_h, gamma=1.2)   # 半程 (royal blue)

    # Bottom near-horizontal bands from 2 个月 (基准标记, 变体C)
    _mr(493, 514, 16, r_a0_h, r_a1_c * 0.92, gamma=1.1)  # 基准标记
    _mr(514, 536, 17, r_a0_h, r_a1_c * 0.95, gamma=1.1)  # 变体C

    # Downward sweeping arcs from upper/mid 7 天 (高阶段, 甲型组, 策略A, 策略B)
    _mr(244, 267, 12, r_a0_c, r_a1_c, gamma=1.15)  # 高阶段
    _mr(260, 283, 13, r_a0_c, r_a1_c, gamma=1.15)  # 甲型组
    _mr(276, 299, 14, r_a0_c, r_a1_c, gamma=1.15)  # 策略A
    _mr(292, 315, 15, r_a0_c, r_a1_c, gamma=1.15)  # 策略B

    # Slight downward arc from top of 7 天 (轻度) and top bands (1 天, 4 天)
    _mr(214, 237, 7, r_a0_c * 1.1, r_a1_c, gamma=1.1)  # 轻度
    _mr(149, 172, 1, r_a0_c * 1.1, r_a1_c, gamma=1.0)  # 1 天
    _mr(179, 202, 2, r_a0_c * 1.1, r_a1_c, gamma=1.0)  # 4 天

    # Prominent upward sweeping rainbow waterfall (7 天, 14 天, 1 个月, 2 个月)
    _mr(376, 399, 3, r_a0_c * 0.85, r_a1_c * 1.05, gamma=1.1)  # 7 天 (green)
    _mr(409, 432, 4, r_a0_c * 0.85, r_a1_c * 1.05, gamma=1.1)  # 14 天 (olive)
    _mr(440, 462, 5, r_a0_c * 0.85, r_a1_c * 1.05, gamma=1.1)  # 1 个月 (tan)
    _mr(471, 493, 6, r_a0_c * 0.85, r_a1_c * 1.05, gamma=1.1)  # 2 个月 (peach)

    # --- Build Matplotlib figure locked to exact 886x588 AR ---
    fig = plt.figure(figsize=(8.86, 5.88), dpi=100, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    # Invisible corner anchors so bbox_inches="tight" preserves exact aspect ratio
    ax.scatter([1, W - 1], [1, H - 1], s=0.1, c="#FFFFFF", edgecolors="none", zorder=0)

    # Display composited ribbon artwork
    ax.imshow(np.clip(canvas, 0.0, 1.0), extent=(0, W, H, 0),
              aspect="auto", interpolation="bilinear", zorder=1)

    # --- Draw crisp vector node bars ---
    # Left bracket bar ("压缩")
    ax.add_patch(mpatches.Rectangle((xL_grp0, 160), xL_grp1 - xL_grp0, 461 - 160,
                                    facecolor=gray_bar, edgecolor="none", zorder=3))
    # Left column node bars
    for y0, y1, _lbl, is_sub in left_nodes:
        bx0 = xL_sub0 if is_sub else xL0
        bx1 = xL_sub1 if is_sub else xL1
        ax.add_patch(mpatches.Rectangle((bx0, y0), bx1 - bx0, y1 - y0,
                                        facecolor=gray_bar, edgecolor="none", zorder=3))

    # Middle column node bars
    for y0, y1, _lbl in mid_nodes:
        ax.add_patch(mpatches.Rectangle((xM0, y0), xM1 - xM0, y1 - y0,
                                        facecolor=gray_bar, edgecolor="none", zorder=3))

    # Right column colored node bars
    for (y0, y1), col in zip(right_spans, right_colors):
        ax.add_patch(mpatches.Rectangle((xR0, y0), xR1 - xR0, y1 - y0,
                                        facecolor=col, edgecolor="none", zorder=3))

    # --- Typography (clean Nature-style black sans-serif, zero overlap) ---
    text_kw = dict(color="#111111", va="center", ha="left", zorder=5)

    # Column titles (top, centered over each column)
    title_kw = dict(color="#111111", fontsize=12.8, ha="center", va="center",
                    linespacing=1.18, zorder=5)
    ax.text((xL0 + xL1) / 2.0, 58, "扰动模式\n与强度等级", **title_kw)
    ax.text((xM0 + xM1) / 2.0, 58, "扰动后\n观测时段", **title_kw)
    ax.text((xR0 + xR1) / 2.0, 58, "实验配置\n分组标签", **title_kw)

    # Vertical group label left of "压缩" bracket
    ax.text(xL_grp0 - 14, (160 + 461) / 2.0, "压缩",
            color="#111111", fontsize=12.2, ha="center", va="center",
            rotation=90, zorder=5)

    # Column 1 labels
    for y0, y1, lbl, _is_sub in left_nodes:
        ax.text(xL1 + 8, (y0 + y1) / 2.0 + 0.5, lbl, fontsize=12.0, **text_kw)

    # Column 2 labels
    for y0, y1, lbl in mid_nodes:
        ax.text(xM1 + 9, (y0 + y1) / 2.0 + 0.5, lbl, fontsize=12.0, **text_kw)

    # Column 3 labels (18 rows, 25.5px = 18.3pt spacing -> 11.2pt matches reference weight cleanly)
    for (y0, y1), lbl in zip(right_spans, right_labels):
        ax.text(xR1 + 8, (y0 + y1) / 2.0 + 0.5, lbl, fontsize=11.2, **text_kw)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
