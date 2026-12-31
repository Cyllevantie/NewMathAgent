# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Wedge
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


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env overrides are set."""
    default = {
        "m1": "#296FB0",
        "m2": "#0A87A1",
        "mod_a": "#ABA7D8",
        "mod_b": "#F4AB1E",
        "mod_c": "#0AA410",
        "band1": "#6C9A9F",
        "band2": "#F6A6A6",
        "band3": "#B3B9FA",
        "band4": "#5E9CC6",
        "wedge": "#8A8688",
        "wedge_edge": "#6F6B6D",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        pts = np.linspace(0.12, 0.88, 9)
        cols = [cmap(p) for p in pts]
        return {
            "m1": cols[0],
            "m2": cols[2],
            "mod_a": cols[1],
            "mod_b": cols[4],
            "mod_c": cols[7],
            "band1": cols[1],
            "band2": cols[3],
            "band3": cols[5],
            "band4": cols[7],
            "wedge": cols[6],
            "wedge_edge": cols[8],
        }
    if pal_name or custom_raw:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        return {
            "m1": pal[0 % len(pal)],
            "m2": pal[1 % len(pal)],
            "mod_a": pal[2 % len(pal)],
            "mod_b": pal[3 % len(pal)],
            "mod_c": pal[4 % len(pal)],
            "band1": pal[0 % len(pal)],
            "band2": pal[1 % len(pal)],
            "band3": pal[2 % len(pal)],
            "band4": pal[3 % len(pal)],
            "wedge": pal[4 % len(pal)],
            "wedge_edge": pal[5 % len(pal)],
        }
    return default


def _draw_gradient_band(ax, x0, x1, y0, y1, color, max_alpha=0.58, min_alpha=0.04, zorder=0):
    """Draw a smooth left-to-right fading horizontal background band."""
    n = 256
    r, g, b = to_rgb(color)
    t = np.linspace(0.0, 1.0, n)
    # Smooth ease similar to reference highlight bands
    alpha = max_alpha * (1.0 - t ** 1.08) + min_alpha * (t ** 1.08)
    # Blend against pure white for crisp PNG/SVG rendering
    img = np.ones((2, n, 3), dtype=float)
    img[:, :, 0] = r * alpha + (1.0 - alpha)
    img[:, :, 1] = g * alpha + (1.0 - alpha)
    img[:, :, 2] = b * alpha + (1.0 - alpha)
    ax.imshow(
        img,
        extent=[x0, x1, y0, y1],
        aspect="auto",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_gene_arrow(ax, x, y, w, h, facecolor, edgecolor="#000000", lw=0.95, head_w=None, zorder=5):
    """Draw a right-pointing block arrow representing a modular unit."""
    if head_w is None:
        head_w = min(0.0145, w * 0.42)
    head_w = max(0.006, min(head_w, w * 0.55))
    body_x = x + w - head_w
    hh = h * 0.5
    ear = h * 0.24
    pts = [
        (x, y - hh),
        (body_x, y - hh),
        (body_x, y - hh - ear),
        (x + w, y),
        (body_x, y + hh + ear),
        (body_x, y + hh),
        (x, y + hh),
    ]
    poly = Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=zorder)
    ax.add_patch(poly)


def _draw_marker(ax, x, y, r, status, color, fig_aspect=0.923, zorder=6):
    """Draw aspect-corrected perfect circle, left semicircle (for collapsed clades), or nothing."""
    ry = r * fig_aspect  # correct for figsize width/height ratio so circles stay perfectly round
    if status == "full":
        c = Ellipse((x, y), width=2.0 * r, height=2.0 * ry, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(c)
    elif status == "half":
        theta = np.linspace(np.pi / 2.0, 1.5 * np.pi, 48)
        pts = [(x + r * np.cos(t), y + ry * np.sin(t)) for t in theta]
        c = Polygon(pts, closed=True, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(c)


def _build_rows():
    """Return ordered rows (0=top, 53=bottom): (label, m1, m2, modules, tip_x, kind)."""
    # modules tuple:
    #   None
    #   ("std", wA, wB, wC, gap_bc)
    #   ("split", wA, wB, wC_lone)
    return [
        ("样本单元 A-01 序列", "full", "full", None, 0.188, "leaf"),
        ("参考候选 A-02 强稳态", "full", "full", None, 0.183, "leaf"),
        # Band 1: 簇群 A (rows 2..6)
        ("基准节点 B-01 型号3091", "full", "none", None, 0.151, "leaf"),
        ("基准节点 B-02 深层型", "full", "none", ("std", 0.056, 0.055, 0.036, 0.008), 0.132, "leaf"),
        ("基准节点 B-03 曲率型", "full", "none", ("std", 0.057, 0.054, 0.039, 0.014), 0.140, "leaf"),
        ("基准节点 B-04 型号35061", "full", "none", None, 0.152, "leaf"),
        ("基准节点 B-05 暗态型", "full", "none", ("std", 0.056, 0.055, 0.044, 0.006), 0.125, "leaf"),
        # Rows 7..12
        ("过渡节点 C-01 低频态", "full", "full", None, 0.134, "leaf"),
        ("过渡节点 C-02 稳流态", "full", "full", None, 0.125, "leaf"),
        ("过渡节点 C-03 型号2661", "full", "full", None, 0.125, "leaf"),
        ("过渡节点 C-04 型号AV19", "full", "full", ("std", 0.056, 0.054, 0.042, 0.004), 0.118, "leaf"),
        ("过渡节点 C-05 型号3638", "full", "none", None, 0.112, "leaf"),
        ("过渡节点 C-06 标准KOD1", "full", "none", None, 0.112, "leaf"),
        # Band 2: 簇群 B (rows 13..24)
        ("强稳簇群 D-01 致密态", "full", "full", ("std", 0.055, 0.056, 0.095, 0.004), 0.165, "leaf"),
        ("强稳簇群 D-02 高载态", "full", "full", ("std", 0.055, 0.056, 0.112, 0.004), 0.164, "leaf"),
        ("强稳簇群 D-03 稳健态", "full", "full", ("std", 0.055, 0.056, 0.072, 0.004), 0.154, "leaf"),
        ("强稳簇群 D-04 型号B3", "full", "full", ("std", 0.055, 0.056, 0.072, 0.004), 0.162, "leaf"),
        ("强稳簇群 D-05 极值态", "full", "full", ("std", 0.055, 0.056, 0.124, 0.004), 0.158, "leaf"),
        ("强稳簇群 D-06 型号DS2", "full", "full", ("std", 0.055, 0.056, 0.126, 0.004), 0.168, "leaf"),
        ("强稳簇群 D-07 散射态", "full", "full", ("std", 0.055, 0.056, 0.098, 0.004), 0.156, "leaf"),
        ("强稳簇群 D-08 均衡态", "full", "full", ("std", 0.055, 0.056, 0.088, 0.004), 0.157, "leaf"),
        ("强稳簇群 D-09 型号12940", "full", "full", ("std", 0.055, 0.056, 0.074, 0.004), 0.166, "leaf"),
        ("强稳簇群 D-10 型号33960", "full", "full", ("std", 0.055, 0.056, 0.068, 0.004), 0.163, "leaf"),
        ("强稳簇群 D-11 标准稳态", "full", "full", ("std", 0.055, 0.056, 0.068, 0.004), 0.152, "leaf"),
        ("强稳簇群 D-12 边缘态", "full", "full", ("std", 0.055, 0.056, 0.066, 0.004), 0.145, "leaf"),
        # Rows 25..28
        ("中间节点 E-01 候选甲", "full", "full", ("std", 0.055, 0.055, 0.044, 0.004), 0.184, "leaf"),
        ("中间节点 E-02 候选乙", "full", "full", ("std", 0.055, 0.055, 0.046, 0.004), 0.183, "leaf"),
        ("中间节点 E-03 候选丙", "full", "full", ("std", 0.055, 0.055, 0.049, 0.004), 0.183, "leaf"),
        ("中间节点 E-04 高温态", "full", "full", ("std", 0.055, 0.055, 0.060, 0.004), 0.143, "leaf"),
        # Band 3: 簇群 C (rows 29..41)
        ("主体簇群 F-01 型号MS", "full", "full", ("split", 0.055, 0.054, 0.054), 0.123, "leaf"),
        ("主体簇群 F-02 型号5219", "full", "full", ("split", 0.055, 0.054, 0.054), 0.145, "leaf"),
        ("主体簇群 F-03 候选收敛态", "full", "full", ("std", 0.055, 0.055, 0.056, 0.004), 0.132, "leaf"),
        ("主体簇群 F-04 型号PT", "full", "full", ("std", 0.055, 0.055, 0.053, 0.004), 0.132, "leaf"),
        ("主体簇群 F-05 型号HZ254", "full", "full", ("std", 0.055, 0.055, 0.056, 0.004), 0.125, "leaf"),
        ("主体簇群 F-06 型号18856", "full", "full", ("split", 0.055, 0.054, 0.054), 0.143, "leaf"),
        ("主体簇群 F-07 型号E1-9c", "full", "full", ("std", 0.055, 0.055, 0.042, 0.004), 0.158, "leaf"),
        ("主体簇群 F-08 型号6A8", "full", "full", ("std", 0.055, 0.055, 0.042, 0.004), 0.158, "leaf"),
        ("主体簇群 F-09 螺旋态", "full", "full", ("std", 0.055, 0.055, 0.052, 0.004), 0.165, "leaf"),
        ("主体簇群 F-10 协同态", "full", "full", ("std", 0.055, 0.055, 0.057, 0.004), 0.155, "leaf"),
        ("主体簇群 F-11 跃迁态", "full", "full", ("std", 0.055, 0.055, 0.056, 0.004), 0.156, "leaf"),
        ("主体簇群 F-12 基准态", "full", "full", ("std", 0.055, 0.055, 0.053, 0.004), 0.156, "leaf"),
        ("主体簇群 F-13 型号Z", "full", "full", ("std", 0.055, 0.055, 0.051, 0.004), 0.162, "leaf"),
        # Band 4: 簇群 D (rows 42..43)
        ("深层簇群 G-01 型号10642", "full", "full", ("std", 0.055, 0.055, 0.049, 0.004), 0.132, "leaf"),
        ("深层簇群 G-02 型号4304", "full", "full", ("std", 0.055, 0.055, 0.055, 0.004), 0.131, "leaf"),
        # Row 44: Collapsed clade T
        ("折叠簇群 T", "half", "half", None, 0.123, "wedge_sm"),
        # Rows 45..52
        ("外群候选 H-01 子型一", "full", "none", ("split", 0.055, 0.054, 0.054), 0.132, "leaf"),
        ("外群候选 H-02 子型二", "full", "none", ("split", 0.055, 0.054, 0.054), 0.141, "leaf"),
        ("外群候选 H-03 耦合型", "none", "none", None, 0.142, "leaf"),
        ("外群候选 H-04 谱系甲", "full", "full", ("std", 0.055, 0.055, 0.055, 0.004), 0.122, "leaf"),
        ("外群候选 H-05 型号SRV19", "full", "full", ("std", 0.055, 0.055, 0.057, 0.004), 0.122, "leaf"),
        ("外群候选 H-06 谱系乙", "full", "full", ("std", 0.055, 0.055, 0.055, 0.004), 0.118, "leaf"),
        ("外群候选 H-07 谱系丙", "full", "full", ("std", 0.055, 0.055, 0.056, 0.004), 0.126, "leaf"),
        ("外群候选 H-08 谱系丁", "full", "full", ("std", 0.055, 0.055, 0.056, 0.004), 0.125, "leaf"),
        # Row 53: Collapsed clade P
        ("折叠簇群 P", "half", "half", None, 0.117, "wedge_lg"),
    ]


def _draw_branch_tree(ax, ys, tips, wedge_color, wedge_edge):
    """Draw a clean, accurate orthogonal phylogenetic/cluster tree matching the reference."""
    lw = 1.85
    c_line = "#000000"

    def draw_node(node):
        """
        node:
          - leaf index: int
          - internal: (x, children, dot_kind) where dot_kind in {None, 'black', 'gray'}
        Returns (x_attach, y_center).
        """
        if isinstance(node, int):
            return tips[node], ys[node]
        x, children, dot_kind = node
        child_pts = [draw_node(ch) for ch in children]
        child_ys = [p[1] for p in child_pts]
        y_min, y_max = min(child_ys), max(child_ys)
        y_mid = 0.5 * (y_min + y_max)
        # Vertical connector
        ax.plot([x, x], [y_min, y_max], color=c_line, linewidth=lw,
                solid_capstyle="projecting", zorder=3)
        # Horizontal connectors to children
        for cx, cy in child_pts:
            ax.plot([x, cx], [cy, cy], color=c_line, linewidth=lw,
                    solid_capstyle="butt", zorder=3)
        if dot_kind == "black":
            ax.plot(x, y_mid, "o", markersize=4.1, markerfacecolor="#000000",
                    markeredgecolor="#000000", markeredgewidth=0.6, zorder=4)
        elif dot_kind == "gray":
            ax.plot(x, y_mid, "o", markersize=4.3, markerfacecolor="#C6C6C6",
                    markeredgecolor="#000000", markeredgewidth=0.9, zorder=4)
        return x, y_mid

    # Carefully structured topology mirroring the reference image exactly
    tree = (
        0.044,
        [
            (
                0.048,
                [
                    # Rows 0..1
                    (0.068, [0, 1], None),
                    (
                        0.056,
                        [
                            # Band 1: rows 2..6
                            (
                                0.072,
                                [
                                    (
                                        0.098,
                                        [
                                            (0.111, [2, 3], "gray"),
                                            (0.116, [4, 5], "gray"),
                                        ],
                                        "black",
                                    ),
                                    6,
                                ],
                                "black",
                            ),
                            (
                                0.064,
                                [
                                    # Rows 7..10
                                    (
                                        0.075,
                                        [
                                            (
                                                0.101,
                                                [
                                                    (0.112, [7, 8], "black"),
                                                    9,
                                                ],
                                                "black",
                                            ),
                                            10,
                                        ],
                                        "gray",
                                    ),
                                    # Rows 11..12
                                    (0.098, [11, 12], "gray"),
                                    # Main lower group (13..43)
                                    (
                                        0.059,
                                        [
                                            # Rows 13..28
                                            (
                                                0.078,
                                                [
                                                    # Band 2: rows 13..24
                                                    (
                                                        0.112,
                                                        [
                                                            (
                                                                0.135,
                                                                [
                                                                    (0.145, [13, 14], "gray"),
                                                                    (
                                                                        0.142,
                                                                        [
                                                                            (0.149, [15, 16], "gray"),
                                                                            (
                                                                                0.146,
                                                                                [
                                                                                    (0.149, [17, 18], "black"),
                                                                                    19,
                                                                                ],
                                                                                "gray",
                                                                            ),
                                                                        ],
                                                                        "black",
                                                                    ),
                                                                    (
                                                                        0.138,
                                                                        [
                                                                            (0.144, [20, 21], "black"),
                                                                            (0.141, [22, 23], "gray"),
                                                                        ],
                                                                        "black",
                                                                    ),
                                                                ],
                                                                "black",
                                                            ),
                                                            24,
                                                        ],
                                                        "black",
                                                    ),
                                                    # Rows 25..28
                                                    (
                                                        0.091,
                                                        [
                                                            (
                                                                0.156,
                                                                [
                                                                    (0.165, [25, 26], "black"),
                                                                    27,
                                                                ],
                                                                "black",
                                                            ),
                                                            28,
                                                        ],
                                                        "black",
                                                    ),
                                                ],
                                                "black",
                                            ),
                                            # Band 3 (29..41) & Band 4 (42..43)
                                            (
                                                0.068,
                                                [
                                                    (
                                                        0.088,
                                                        [
                                                            (
                                                                0.105,
                                                                [
                                                                    (0.118, [29, 30], "black"),
                                                                    (
                                                                        0.109,
                                                                        [
                                                                            (0.115, [31, 32], "gray"),
                                                                            33,
                                                                        ],
                                                                        "black",
                                                                    ),
                                                                ],
                                                                "black",
                                                            ),
                                                            (
                                                                0.095,
                                                                [
                                                                    34,
                                                                    (
                                                                        0.118,
                                                                        [
                                                                            (0.133, [35, 36], "black"),
                                                                            (
                                                                                0.125,
                                                                                [
                                                                                    (0.131, [37, 38], "black"),
                                                                                    (
                                                                                        0.128,
                                                                                        [
                                                                                            (0.134, [39, 40], "black"),
                                                                                            41,
                                                                                        ],
                                                                                        "black",
                                                                                    ),
                                                                                ],
                                                                                "black",
                                                                            ),
                                                                        ],
                                                                        "black",
                                                                    ),
                                                                ],
                                                                "gray",
                                                            ),
                                                        ],
                                                        "black",
                                                    ),
                                                    # Band 4: rows 42..43
                                                    (0.108, [42, 43], "black"),
                                                ],
                                                "black",
                                            ),
                                        ],
                                        "black",
                                    ),
                                ],
                                "black",
                            ),
                        ],
                        "black",
                    ),
                ],
                None,
            ),
            # Collapsed clade T (row 44)
            44,
            # Outer clade H (rows 45..52)
            (
                0.051,
                [
                    (
                        0.062,
                        [
                            (0.072, [45, 46], "gray"),
                            47,
                        ],
                        "gray",
                    ),
                    (
                        0.057,
                        [
                            (
                                0.068,
                                [
                                    (
                                        0.088,
                                        [
                                            (0.104, [48, 49], "black"),
                                            50,
                                        ],
                                        "black",
                                    ),
                                    51,
                                ],
                                "gray",
                            ),
                            52,
                        ],
                        "black",
                    ),
                ],
                "black",
            ),
            # Collapsed clade P (row 53)
            53,
        ],
        None,
    )

    # Override leaf tip x for wedge rows so the horizontal stem ends at apex
    wedge_tips = dict(tips)
    wedge_tips[44] = 0.068
    wedge_tips[53] = 0.056

    def _draw_with_wedges(node):
        if isinstance(node, int):
            return wedge_tips[node], ys[node]
        x, children, dot_kind = node
        child_pts = [_draw_with_wedges(ch) for ch in children]
        child_ys = [p[1] for p in child_pts]
        y_min, y_max = min(child_ys), max(child_ys)
        y_mid = 0.5 * (y_min + y_max)
        ax.plot([x, x], [y_min, y_max], color=c_line, linewidth=lw,
                solid_capstyle="projecting", zorder=3)
        for cx, cy in child_pts:
            ax.plot([x, cx], [cy, cy], color=c_line, linewidth=lw,
                    solid_capstyle="butt", zorder=3)
        if dot_kind == "black":
            ax.plot(x, y_mid, "o", markersize=4.1, markerfacecolor="#000000",
                    markeredgecolor="#000000", markeredgewidth=0.6, zorder=4)
        elif dot_kind == "gray":
            ax.plot(x, y_mid, "o", markersize=4.3, markerfacecolor="#C6C6C6",
                    markeredgecolor="#000000", markeredgewidth=0.9, zorder=4)
        return x, y_mid

    _draw_with_wedges(tree)

    # Draw collapsed triangular clades
    w_sm = Polygon(
        [(0.066, ys[44]), (tips[44], ys[44] - 0.0068), (tips[44], ys[44] + 0.0068)],
        closed=True, facecolor=wedge_color, edgecolor=wedge_edge, linewidth=0.6, zorder=4,
    )
    ax.add_patch(w_sm)

    w_lg = Polygon(
        [(0.054, ys[53]), (tips[53], ys[53] - 0.0125), (tips[53], ys[53] + 0.0125)],
        closed=True, facecolor=wedge_color, edgecolor=wedge_edge, linewidth=0.6, zorder=4,
    )
    ax.add_patch(w_lg)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    cols = _resolve_colors()
    rows = _build_rows()

    # Exact aspect ratio matching 1867x2022 (AR = 0.9233)
    fig = plt.figure(figsize=(9.23, 10.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible corner anchors to guarantee exact AR under bbox_inches="tight"
    ax.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, markersize=0.1)

    # Compute row vertical positions (54 rows, matching reference spacing)
    dy = 0.0160
    ys = np.zeros(len(rows), dtype=float)
    y_cur = 0.926
    for i in range(len(rows)):
        if i == 44:
            y_cur -= 0.010  # extra gap before collapsed clade T
        elif i == 45:
            y_cur -= 0.008  # extra gap after collapsed clade T
        elif i == 53:
            y_cur -= 0.025  # extra gap before collapsed clade P
        ys[i] = y_cur
        y_cur -= dy

    # 1. Background horizontal gradient bands (zorder=0)
    band_x0, band_x1 = 0.038, 0.968
    pad_y = dy * 0.50
    _draw_gradient_band(ax, band_x0, band_x1, ys[6] - pad_y, ys[2] + pad_y, cols["band1"], max_alpha=0.60)
    _draw_gradient_band(ax, band_x0, band_x1, ys[24] - pad_y, ys[13] + pad_y, cols["band2"], max_alpha=0.60)
    _draw_gradient_band(ax, band_x0, band_x1, ys[41] - pad_y, ys[29] + pad_y, cols["band3"], max_alpha=0.60)
    _draw_gradient_band(ax, band_x0, band_x1, ys[43] - pad_y, ys[42] + pad_y, cols["band4"], max_alpha=0.65)

    # Band group labels inside highlighted regions
    ax.text(0.455, 0.5 * (ys[2] + ys[6]), "簇群 A", fontsize=9.8, color="#222222",
            va="center", ha="left", zorder=5)
    ax.text(0.478, 0.5 * (ys[13] + ys[24]), "簇群 B", fontsize=9.8, color="#222222",
            va="center", ha="left", zorder=5)
    ax.text(0.445, 0.5 * (ys[29] + ys[41]), "簇群 C", fontsize=9.8, color="#222222",
            va="center", ha="left", zorder=5)
    ax.text(0.470, 0.5 * (ys[42] + ys[43]), "簇群 D", fontsize=9.8, color="#222222",
            va="center", ha="left", zorder=5)

    # 2. Phylogenetic/cluster tree
    tips = {i: rows[i][4] for i in range(len(rows))}
    _draw_branch_tree(ax, ys, tips, cols["wedge"], cols["wedge_edge"])

    # 3. Leaf labels, presence markers, and module arrows
    x_m1 = 0.568
    x_m2 = 0.619
    r_dot = 0.0072
    x_arrow0 = 0.660
    arrow_h = 0.0080

    for i, (label, m1, m2, mods, tip_x, kind) in enumerate(rows):
        y = ys[i]
        tx = tip_x + 0.008 if kind == "leaf" else tip_x + 0.012
        ax.text(tx, y, label, fontsize=8.4, color="#1A1A1A", va="center", ha="left", zorder=5)

        _draw_marker(ax, x_m1, y, r_dot, m1, cols["m1"], fig_aspect=0.923, zorder=6)
        _draw_marker(ax, x_m2, y, r_dot, m2, cols["m2"], fig_aspect=0.923, zorder=6)

        if mods is not None:
            if mods[0] == "std":
                _, wA, wB, wC, gap_bc = mods
                xa = x_arrow0
                _draw_gene_arrow(ax, xa, y, wA, arrow_h, cols["mod_a"])
                xb = xa + wA + 0.004
                _draw_gene_arrow(ax, xb, y, wB, arrow_h, cols["mod_b"])
                xc = xb + wB + gap_bc
                _draw_gene_arrow(ax, xc, y, wC, arrow_h, cols["mod_c"])
            elif mods[0] == "split":
                _, wA, wB, wC_lone = mods
                xa = x_arrow0
                _draw_gene_arrow(ax, xa, y, wA, arrow_h, cols["mod_a"])
                xb = xa + wA + 0.004
                _draw_gene_arrow(ax, xb, y, wB, arrow_h, cols["mod_b"])
                x_brk = xb + wB + 0.068
                ax.text(x_brk, y, "---//---", fontsize=7.6, color="#222222",
                        va="center", ha="center", zorder=5)
                xc = x_brk + 0.025
                _draw_gene_arrow(ax, xc, y, wC_lone, arrow_h, "#FFFFFF", edgecolor="#000000", lw=1.0)

    # 4. Panel label & top scale bar
    ax.text(0.032, 0.978, "b", fontsize=14.0, fontweight="bold", color="#000000", va="top", ha="left")
    ax.text(0.046, 0.946, "树标尺", fontsize=8.8, color="#111111", va="center", ha="left")
    ax.plot([0.114, 0.182], [0.946, 0.946], color="#000000", linewidth=2.2, solid_capstyle="butt")
    ax.text(0.148, 0.953, "0.5", fontsize=9.0, color="#111111", va="bottom", ha="center")

    # 5. Column headers & arrow legend at top
    ax.text(x_m1, 0.946, "特征M1", fontsize=8.0, color="#111111", va="center", ha="center")
    ax.text(x_m2, 0.946, "特征M2", fontsize=8.0, color="#111111", va="center", ha="center")

    leg_y = 0.948
    leg_items = [
        (0.660, cols["mod_a"], "模块 A"),
        (0.730, cols["mod_b"], "模块 B"),
        (0.800, cols["mod_c"], "模块 C"),
        (0.870, "#FFFFFF", "独立模块 C"),
    ]
    sw, sh = 0.0155, 0.0155
    for lx, lcol, ltxt in leg_items:
        rect = FancyBboxPatch(
            (lx, leg_y - sh * 0.5), sw, sh,
            boxstyle="square,pad=0.0",
            facecolor=lcol, edgecolor="#000000", linewidth=0.95, zorder=5,
        )
        ax.add_patch(rect)
        ax.text(lx + sw + 0.0055, leg_y, ltxt, fontsize=8.2, color="#111111",
                va="center", ha="left", zorder=5)

    # 6. Bottom scale bar (500 单位)
    ax.plot([0.660, 0.722], [ys[53] - 0.006, ys[53] - 0.006], color="#000000", linewidth=1.8, solid_capstyle="butt")
    ax.text(0.691, ys[53] + 0.001, "500 单位", fontsize=8.6, color="#111111", va="bottom", ha="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
