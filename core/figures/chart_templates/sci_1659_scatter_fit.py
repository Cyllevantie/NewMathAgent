# -*- coding: utf-8 -*-
"""Replication of d09215: 7-panel + schematic reduction trade-off quadrant scatter plot."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _tint(color, amount=0.14):
    rgb = np.array(matplotlib.colors.to_rgb(color))
    return tuple(np.clip(rgb * amount + (1.0 - amount) * 1.0, 0.0, 1.0))


def _resolve_colors():
    default_series = {
        "a": "#3288BD",
        "b": "#004B7A",
        "c": "#D53E4F",
        "d": "#9E0142",
        "e": "#66C2A5",
        "f": "#66C2A5",
        "g": "#F46D43",
    }
    default_quads = {
        "Q1": "#F3F5F0",  # NE: Synergy (soft sage)
        "Q2": "#FAF2F2",  # NW: Trade-offs favouring B (soft blush)
        "Q3": "#F6F1F6",  # SW: Negative synergy (soft lavender)
        "Q4": "#FDEAD6",  # SE: Trade-offs favouring A (soft apricot)
    }

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                   or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * ((7 // len(pal)) + 1))[:7]
        series = {k: pal[i % len(pal)] for i, k in enumerate(["a", "b", "c", "d", "e", "f", "g"])}
        # Stronger tint in recolor mode for clear visual & metric shift
        quads = {
            "Q1": _tint(pal[0], 0.24),
            "Q2": _tint(pal[1], 0.24),
            "Q3": _tint(pal[2 % len(pal)], 0.24),
            "Q4": _tint(pal[3 % len(pal)], 0.24),
        }
        return series, quads, True

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        vals = [cm(v) for v in np.linspace(0.15, 0.88, 7)]
        series = {k: vals[i] for i, k in enumerate(["a", "b", "c", "d", "e", "f", "g"])}
        quads = {
            "Q1": _tint(cm(0.20), 0.22),
            "Q2": _tint(cm(0.45), 0.22),
            "Q3": _tint(cm(0.70), 0.22),
            "Q4": _tint(cm(0.90), 0.22),
        }
        return series, quads, True

    return default_series, default_quads, False


def _draw_quadrants(ax, xlim, ylim, x0, y0, quads, diag=True):
    xmin, xmax = xlim
    ymin, ymax = ylim
    # Q1 NE, Q2 NW, Q3 SW, Q4 SE
    ax.add_patch(Rectangle((x0, y0), xmax - x0, ymax - y0, facecolor=quads["Q1"], edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((xmin, y0), x0 - xmin, ymax - y0, facecolor=quads["Q2"], edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((xmin, ymin), x0 - xmin, y0 - ymin, facecolor=quads["Q3"], edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((x0, ymin), xmax - x0, y0 - ymin, facecolor=quads["Q4"], edgecolor="none", zorder=0))

    dash_kw = dict(color="#7A7A7A", linestyle=(0, (5, 4)), linewidth=0.85, zorder=1)
    ax.axvline(x0, **dash_kw)
    ax.axhline(y0, **dash_kw)
    if diag:
        lo = min(xmin, ymin) - 5
        hi = max(xmax, ymax) + 5
        ax.plot([lo, hi], [lo, hi], **dash_kw)


def _plot_marker(ax, x, y, code, color):
    ms = 115
    if code == "R1":  # YGP: hollow circle with X inside
        ax.scatter([x], [y], s=ms * 1.15, marker="o", facecolors="none",
                   edgecolors=color, linewidths=1.35, zorder=4)
        ax.scatter([x], [y], s=ms * 0.85, marker="x", c=[color],
                   linewidths=1.25, zorder=5)
    elif code == "R2":  # NASR: plain cross
        ax.scatter([x], [y], s=ms * 1.1, marker="x", c=[color],
                   linewidths=1.45, zorder=4)
    elif code == "R3":  # QTP: filled circle
        ax.scatter([x], [y], s=ms, marker="o", facecolors=color,
                   edgecolors=color, linewidths=0.8, zorder=4)
    elif code == "R4":  # LP: hollow circle
        ax.scatter([x], [y], s=ms * 1.1, marker="o", facecolors="none",
                   edgecolors=color, linewidths=1.4, zorder=4)
    elif code == "R5":  # H-H-H: hollow square
        ax.scatter([x], [y], s=ms * 1.1, marker="s", facecolors="none",
                   edgecolors=color, linewidths=1.4, zorder=4)
    elif code == "R6":  # SC: filled square
        ax.scatter([x], [y], s=ms * 1.0, marker="s", facecolors=color,
                   edgecolors=color, linewidths=0.8, zorder=4)
    elif code == "R7":  # MLYP: hollow triangle up
        ax.scatter([x], [y], s=ms * 1.45, marker="^", facecolors="none",
                   edgecolors=color, linewidths=1.45, zorder=4)
    elif code == "R8":  # NCP: filled diamond
        ax.scatter([x], [y], s=ms * 0.95, marker="D", facecolors=color,
                   edgecolors=color, linewidths=0.6, zorder=4)
    elif code == "R9":  # SCB: filled triangle up
        ax.scatter([x], [y], s=ms * 1.45, marker="^", facecolors=color,
                   edgecolors=color, linewidths=0.8, zorder=4)
    elif code == "AVG":  # National: black 8-ray asterisk
        ax.scatter([x], [y], s=ms * 1.8, marker="+", c=["#111111"],
                   linewidths=1.55, zorder=6)
        ax.scatter([x], [y], s=ms * 1.25, marker="x", c=["#111111"],
                   linewidths=1.45, zorder=6)


def main():
    series_colors, quads, _recolored = _resolve_colors()

    W, H = 6.60, 13.40
    fig = plt.figure(figsize=(W, H), facecolor="#FFFFFF")

    ax_w = 0.402
    ax_h = ax_w * (W / H)  # exact 1:1 square panels
    x_left = 0.088
    x_right = 0.588

    y_rows = [0.766, 0.542, 0.318, 0.092]  # top row down to bottom row

    # Exact dataset matching reference visual distribution
    panels = [
        {
            "id": "a", "pos": (x_left, y_rows[0]),
            "xlim": (-0.95, 0.95), "ylim": (-0.12, 1.75),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [-0.8, -0.4, 0, 0.4, 0.8], "xticklabels": ["-0.8", "-0.4", "0", "0.4", "0.8"],
            "yticks": [0, 0.4, 0.8, 1.2, 1.6], "yticklabels": ["0", "0.4", "0.8", "1.2", "1.6"],
            "ylabel": "排放 B 削减率 (%)", "xlabel": None,
            "title": "源头优化：\n方案 M1",
            "header": "2000–2014 年策略\n整体权衡 (SI = $-0.11$)",
            "quad_labels": [
                (-0.46, 1.07, "权衡\n(偏向指标 B)"),
                (0.47, 1.07, "协同\n(共同削减)"),
            ],
            "pts": [
                ("R7", 0.20, 1.60), ("R9", 0.09, 0.84), ("R8", -0.05, 0.78),
                ("R4", -0.19, 0.52), ("R6", -0.02, 0.46), ("R5", 0.13, 0.37),
                ("R1", 0.13, 0.37), ("R2", 0.01, 0.16), ("R3", 0.00, 0.03),
                ("AVG", 0.09, 0.76),
            ],
        },
        {
            "id": "b", "pos": (x_right, y_rows[0]),
            "xlim": (-3.0, 33.0), "ylim": (-3.0, 33.0),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [0, 10, 20, 30], "xticklabels": ["0", "10", "20", "30"],
            "yticks": [0, 10, 20, 30], "yticklabels": ["0", "10", "20", "30"],
            "ylabel": None, "xlabel": None,
            "title": "源头优化：\n方案 M1+M2",
            "header": "2015–2022 年策略\n整体协同 (SI = $0.36$)",
            "quad_labels": [
                (24.8, 25.0, "协同\n(共同削减)"),
            ],
            "pts": [
                ("R6", 17.4, 20.0), ("R7", 16.4, 18.8), ("R4", 17.0, 14.0),
                ("R9", 12.6, 12.8), ("R1", 11.3, 12.4), ("R5", 15.9, 10.6),
                ("R8", 12.1, 8.7), ("R2", 4.4, 5.2), ("R3", 2.1, 2.3),
                ("AVG", 12.9, 12.6),
            ],
        },
        {
            "id": "c", "pos": (x_left, y_rows[1]),
            "xlim": (-1.8, 2.2), "ylim": (-3.35, 0.65),
            "x0": -1.0, "y0": 0.0, "diag": False,
            "xticks": [-1.0, 0, 1.0, 2.0], "xticklabels": ["-1.0", "0", "1.0", "2.0"],
            "yticks": [-3.0, -2.0, -1.0, 0], "yticklabels": ["-3.0", "-2.0", "-1.0", "0"],
            "ylabel": "排放 B 削减率 (%)", "xlabel": None,
            "title": "过程调控：\n方案 M3",
            "header": None,
            "quad_labels": [
                (0.55, -1.32, "权衡\n(偏向指标 A)"),
            ],
            "pts": [
                ("R6", -0.84, -0.54), ("R1", -0.76, -0.18), ("R7", -0.72, -0.22),
                ("R4", -0.68, -0.25), ("R9", -0.45, -0.34), ("R5", -0.34, -0.27),
                ("R8", -0.32, -1.00), ("R3", 0.26, -1.87), ("R2", 0.38, -2.92),
                ("AVG", -0.37, -0.50),
            ],
        },
        {
            "id": "d", "pos": (x_right, y_rows[1]),
            "xlim": (-2.5, 9.5), "ylim": (-8.7, 2.95),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [-2.0, 0, 2.0, 4.0, 6.0, 8.0], "xticklabels": ["-2.0", "0", "2.0", "4.0", "6.0", "8.0"],
            "yticks": [-8.0, -6.0, -4.0, -2.0, 0, 2.0], "yticklabels": ["-8.0", "-6.0", "-4.0", "-2.0", "0", "2.0"],
            "ylabel": None, "xlabel": None,
            "title": "过程调控：\n方案 M3+M4",
            "header": None,
            "quad_labels": [
                (5.2, 1.05, "协同\n(共同削减)"),
                (5.0, -3.15, "权衡\n(偏向指标 A)"),
            ],
            "pts": [
                ("R6", 0.95, 0.14), ("R5", 1.08, 0.28), ("R1", 1.32, 0.42),
                ("R7", 1.45, 0.56), ("R4", 1.42, 0.18), ("R9", 1.48, -0.16),
                ("R8", 1.48, -0.82), ("R2", 3.12, -5.00), ("R3", 3.95, -7.60),
                ("AVG", 1.52, -0.68),
            ],
        },
        {
            "id": "e", "pos": (x_left, y_rows[2]),
            "xlim": (-6.4, 1.5), "ylim": (-3.3, 4.6),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [-6.0, -4.0, -2.0, 0], "xticklabels": ["-6.0", "-4.0", "-2.0", "0"],
            "yticks": [-3.0, -1.0, 1.0, 3.0], "yticklabels": ["-3.0", "-1.0", "1.0", "3.0"],
            "ylabel": "排放 B 削减率 (%)", "xlabel": None,
            "title": "余量回收利用",
            "header": None,
            "quad_labels": [
                (-2.85, 1.98, "权衡\n(偏向指标 B)"),
                (-2.15, -1.80, "负向协同\n(共同增长)"),
            ],
            "pts": [
                ("R8", -4.88, -1.10), ("R7", -4.40, 0.72), ("R6", -3.26, 0.25),
                ("R2", -2.22, 0.86), ("R5", -1.95, 0.15), ("R1", -1.74, 0.45),
                ("R4", -1.78, 0.44), ("R9", -1.68, 0.50), ("R3", -0.10, 0.03),
                ("AVG", -2.78, 0.30),
            ],
        },
        {
            "id": "f", "pos": (x_right, y_rows[2]),
            "xlim": (-6.5, 1.5), "ylim": (-3.3, 4.6),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [-6.0, -4.0, -2.0, 0], "xticklabels": ["-6.0", "-4.0", "-2.0", "0"],
            "yticks": [-3.0, -1.0, 1.0, 3.0], "yticklabels": ["-3.0", "-1.0", "1.0", "3.0"],
            "ylabel": None, "xlabel": None,
            "title": "余量回收利用",
            "header": None,
            "quad_labels": [
                (-2.85, 1.98, "权衡\n(偏向指标 B)"),
                (-1.82, -1.82, "负向协同\n(共同增长)"),
            ],
            "pts": [
                ("R8", -5.35, 2.55), ("R7", -2.55, -0.10), ("R5", -2.22, -0.35),
                ("R6", -1.35, 0.05), ("R9", -1.02, 0.25), ("R1", -0.68, 0.02),
                ("R4", -0.55, 0.16), ("R2", -0.35, 0.32), ("R3", -0.02, 0.00),
                ("AVG", -1.95, 0.22),
            ],
        },
        {
            "id": "g", "pos": (x_right, y_rows[3]),
            "xlim": (-16.0, 1.2), "ylim": (-13.8, 2.05),
            "x0": 0.0, "y0": 0.0, "diag": True,
            "xticks": [-15.0, -10.0, -5.0, 0], "xticklabels": ["-15.0", "-10.0", "-5.0", "0"],
            "yticks": [-12.0, -8.0, -4.0, 0], "yticklabels": ["-12.0", "-8.0", "-4.0", "0"],
            "ylabel": None, "xlabel": "排放 A 削减率 (%)",
            "title": "产能稳控策略",
            "header": None,
            "quad_labels": [
                (-10.1, -9.6, "负向协同\n(共同增长)"),
            ],
            "pts": [
                ("R1", -5.90, -6.15), ("R9", -5.15, -6.30), ("R6", -4.15, -5.35),
                ("R7", -4.00, -4.70), ("R8", -3.75, -5.05), ("R5", -3.30, -4.75),
                ("R4", -3.15, -4.65), ("R2", -1.35, -1.90), ("R3", -0.15, -0.15),
                ("AVG", -3.60, -4.70),
            ],
        },
    ]

    for p in panels:
        ax = fig.add_axes([p["pos"][0], p["pos"][1], ax_w, ax_h])
        ax.set_xlim(p["xlim"])
        ax.set_ylim(p["ylim"])
        _draw_quadrants(ax, p["xlim"], p["ylim"], p["x0"], p["y0"], quads, diag=p["diag"])

        c = series_colors[p["id"]]
        for code, x, y in p["pts"]:
            _plot_marker(ax, x, y, code, c)

        ax.set_xticks(p["xticks"])
        ax.set_xticklabels(p["xticklabels"], fontsize=8.0, color="#222222")
        ax.set_yticks(p["yticks"])
        ax.set_yticklabels(p["yticklabels"], fontsize=8.0, color="#222222")
        ax.tick_params(direction="out", length=3.0, width=0.75, color="#333333", pad=2.5)

        for sp in ax.spines.values():
            sp.set_color("#2B2B2B")
            sp.set_linewidth(0.85)

        if p["ylabel"]:
            ax.set_ylabel(p["ylabel"], fontsize=9.0, color="#1A1A1A", labelpad=4)
        if p["xlabel"]:
            ax.set_xlabel(p["xlabel"], fontsize=9.0, color="#1A1A1A", labelpad=5)

        # Panel letter slightly outside top-left
        ax.text(-0.135, 1.015, p["id"], transform=ax.transAxes,
                fontsize=12.0, fontweight="bold", va="bottom", ha="left", color="#111111")

        # Subtitle inside top-left
        ax.text(0.028, 0.972, p["title"], transform=ax.transAxes,
                fontsize=8.2, va="top", ha="left", color="#1A1A1A", linespacing=1.18, zorder=7)

        # Quadrant descriptions (subtle background pill for panel b where y=x crosses text)
        for qx, qy, qtxt in p["quad_labels"]:
            q_bbox = dict(facecolor=quads["Q1"], edgecolor="none", pad=1.2) if p["id"] == "b" else None
            ax.text(qx, qy, qtxt, fontsize=8.2, ha="center", va="center",
                    color="#1F1F1F", linespacing=1.25, zorder=3, bbox=q_bbox)

        # Column header above panels a and b
        if p["header"]:
            ax.text(0.5, 1.045, p["header"], transform=ax.transAxes,
                    fontsize=9.3, ha="center", va="bottom", color="#111111", linespacing=1.28)

    # Bottom-left schematic quadrant diagram
    ax_s = fig.add_axes([x_left, y_rows[3], ax_w, ax_h])
    ax_s.set_xlim(-1.0, 1.0)
    ax_s.set_ylim(-1.0, 1.0)
    ax_s.add_patch(Rectangle((0, 0), 1, 1, facecolor=quads["Q1"], edgecolor="none", zorder=0))
    ax_s.add_patch(Rectangle((-1, 0), 1, 1, facecolor=quads["Q2"], edgecolor="none", zorder=0))
    ax_s.add_patch(Rectangle((-1, -1), 1, 1, facecolor=quads["Q3"], edgecolor="none", zorder=0))
    ax_s.add_patch(Rectangle((0, -1), 1, 1, facecolor=quads["Q4"], edgecolor="none", zorder=0))

    # Central cross axes with arrows extending slightly outside
    ax_s.plot([-1.0, 1.0], [0, 0], color="#1F1F1F", lw=0.95, zorder=3)
    ax_s.plot([0, 0], [-1.0, 1.0], color="#1F1F1F", lw=0.95, zorder=3)
    arrow_kw = dict(arrowstyle="-|>", color="#1F1F1F", lw=0.95, mutation_scale=8.5,
                    shrinkA=0, shrinkB=0)
    ax_s.annotate("", xy=(1.045, 0), xytext=(0.95, 0), arrowprops=arrow_kw,
                  annotation_clip=False, zorder=4)
    ax_s.annotate("", xy=(0, 1.045), xytext=(0, 0.95), arrowprops=arrow_kw,
                  annotation_clip=False, zorder=4)
    ax_s.text(1.075, 0.0, "(+)", fontsize=7.6, va="center", ha="left", color="#1A1A1A", clip_on=False)
    ax_s.text(-1.055, 0.0, "(-)", fontsize=7.6, va="center", ha="right", color="#1A1A1A", clip_on=False)
    ax_s.text(0.0, 1.075, "(+)", fontsize=7.6, va="bottom", ha="center", color="#1A1A1A", clip_on=False)
    ax_s.text(0.0, -1.055, "(-)", fontsize=7.6, va="top", ha="center", color="#1A1A1A", clip_on=False)

    ax_s.text(-0.50, 0.50, "权衡\n(偏向指标 B)", fontsize=8.4, ha="center", va="center", color="#1A1A1A", linespacing=1.28)
    ax_s.text(0.50, 0.50, "协同\n(共同削减)", fontsize=8.4, ha="center", va="center", color="#1A1A1A", linespacing=1.28)
    ax_s.text(-0.50, -0.50, "负向协同\n(共同增长)", fontsize=8.4, ha="center", va="center", color="#1A1A1A", linespacing=1.28)
    ax_s.text(0.50, -0.50, "权衡\n(偏向指标 A)", fontsize=8.4, ha="center", va="center", color="#1A1A1A", linespacing=1.28)

    for sp in ax_s.spines.values():
        sp.set_visible(False)
    ax_s.set_xticks([])
    ax_s.set_yticks([])
    ax_s.text(-0.145, 0.50, "排放 B 削减率 (%)", transform=ax_s.transAxes,
              fontsize=9.0, rotation=90, va="center", ha="center", color="#1A1A1A")
    ax_s.text(0.50, -0.105, "排放 A 削减率 (%)", transform=ax_s.transAxes,
              fontsize=9.0, va="top", ha="center", color="#1A1A1A")

    # Bottom-left marker legend (3 cols x 3 rows + overall mean)
    ax_leg = fig.add_axes([0.025, 0.004, 0.505, 0.044])
    ax_leg.set_xlim(0, 10.2)
    ax_leg.set_ylim(0, 3)
    ax_leg.axis("off")

    leg_items = [
        ("R1", 0.35, 2.35, "区域1"),
        ("R4", 2.60, 2.35, "区域4"),
        ("R7", 4.95, 2.35, "区域7"),
        ("R2", 0.35, 1.40, "区域2"),
        ("R5", 2.60, 1.40, "区域5"),
        ("R8", 4.95, 1.40, "区域8"),
        ("R3", 0.35, 0.45, "区域3"),
        ("R6", 2.60, 0.45, "区域6"),
        ("R9", 4.95, 0.45, "区域9"),
        ("AVG", 7.45, 0.45, "整体均值"),
    ]
    for code, lx, ly, lbl in leg_items:
        c = "#1A1A1A"
        ms_l = 80
        if code == "R1":
            ax_leg.scatter([lx], [ly], s=ms_l, marker="o", facecolors="none", edgecolors=c, linewidths=1.1)
            ax_leg.scatter([lx], [ly], s=ms_l * 0.72, marker="x", c=[c], linewidths=1.0)
        elif code == "R2":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.9, marker="x", c=[c], linewidths=1.15)
        elif code == "R3":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.85, marker="o", facecolors=c, edgecolors=c, linewidths=0.7)
        elif code == "R4":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.9, marker="o", facecolors="none", edgecolors=c, linewidths=1.1)
        elif code == "R5":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.9, marker="s", facecolors="none", edgecolors=c, linewidths=1.1)
        elif code == "R6":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.82, marker="s", facecolors=c, edgecolors=c, linewidths=0.7)
        elif code == "R7":
            ax_leg.scatter([lx], [ly], s=ms_l * 1.15, marker="^", facecolors="none", edgecolors=c, linewidths=1.15)
        elif code == "R8":
            ax_leg.scatter([lx], [ly], s=ms_l * 0.75, marker="D", facecolors=c, edgecolors=c, linewidths=0.5)
        elif code == "R9":
            ax_leg.scatter([lx], [ly], s=ms_l * 1.15, marker="^", facecolors=c, edgecolors=c, linewidths=0.7)
        elif code == "AVG":
            ax_leg.scatter([lx], [ly], s=ms_l * 1.35, marker="+", c=[c], linewidths=1.2)
            ax_leg.scatter([lx], [ly], s=ms_l * 0.95, marker="x", c=[c], linewidths=1.1)
        ax_leg.text(lx + 0.36, ly, lbl, fontsize=8.0, va="center", ha="left", color="#1A1A1A")

    # Bottom-right abbreviation glossary
    fig.text(
        0.565, 0.005,
        "M1：精准测控与配方优化\n"
        "M2：投入强度递减调控\n"
        "M3：规模化流程标准化\n"
        "M4：副产物循环再利用",
        fontsize=8.0, va="bottom", ha="left", color="#1A1A1A", linespacing=1.35,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
