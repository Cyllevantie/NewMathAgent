# -*- coding: utf-8 -*-
"""
d00471: 克隆演化时间线与鱼骨流图 (1:1 复刻 Nature Fig. 1, 领域脱敏 + 中文化)
Reference: 00046_nature_Fig1.png (2166x2083, AR=1.040)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Ellipse, Rectangle, Arc, FancyArrowPatch
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color system (exact reference colors by default; theme-aware recolor hook)
# ---------------------------------------------------------------------------
DEFAULT_CAT_COLORS = {
    "cat_a": "#3B82B8",   # DNA methylation -> blue
    "cat_b": "#E47C2C",   # Chromatin modifiers -> orange
    "cat_c": "#59B352",   # Transcription factors -> light green
    "cat_d": "#278246",   # Transcriptional co-repressors -> dark green
    "cat_e": "#9748B5",   # Tumour suppressor -> purple
    "cat_f": "#C73566",   # Spliceosome -> magenta/crimson
    "cat_g": "#17A299",   # Cohesin -> teal
    "cat_h": "#1B52A0",   # Cell signalling -> royal blue
    "cat_m": "#E5283E",   # Core anomaly M -> bright red
    "cat_s": "#5B6166",   # Structural shift -> slate grey
}


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _tint(color, amount=0.65):
    """Blend color toward white by amount in [0, 1]."""
    rgb = _hex_to_rgb(color) if isinstance(color, str) and color.startswith("#") else color[:3]
    return tuple(c + (1.0 - c) * amount for c in rgb)


def _shade(color, amount=0.25):
    """Darken color toward black by amount in [0, 1]."""
    rgb = _hex_to_rgb(color) if isinstance(color, str) and color.startswith("#") else color[:3]
    return tuple(c * (1.0 - amount) for c in rgb)


def _build_theme():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
        or os.environ.get("NMA_FIG_CMAP")
    )
    if not recolor:
        return {
            "recolor": False,
            "cats": dict(DEFAULT_CAT_COLORS),
            "hist_fill": "#C7C9CC",
            "hist_edge": "#333333",
            "cohort_title": "#4C79B8",
            "avatar_tones": ["#D4B4A2", "#C9A18E", "#DFC3B3", "#B98F7C", "#E2C9BA",
                             "#C59E8C", "#D8B9A7", "#BE9480", "#E6D0C2", "#CFA896"],
            "vial_liq_top": "#E35A43",
            "vial_liq_bot": "#A82B1E",
            "header_bg": "#F2F4F6",
            "struct_blue": "#9DC3DB",
            "struct_blue_dark": "#6E9DBE",
            "struct_tan": "#E8B079",
            "struct_tan_dark": "#C98548",
            "star_fill": "#F5D23B",
            "box_border": "#888C91",
            "mach_accent": "#4F81B0",
            "swatch_colors": ["#9B4D2B", "#4B8B3B", "#E67E22", "#3B70A2", "#7C9F6E"],
        }

    # Theme recolor mode: visibly switch discrete and/or continuous colors
    env_cmap = os.environ.get("NMA_FIG_CMAP", "")
    pal = list(get_palette("auto")) if (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")) else []
    cmap = plt.get_cmap(env_cmap) if env_cmap else None

    if len(pal) < 10:
        sample_cmap = cmap if cmap is not None else plt.get_cmap("tab10")
        extra = [matplotlib.colors.to_hex(sample_cmap(v)) for v in np.linspace(0.08, 0.92, 10)]
        pal = (pal + extra)[:10]
    else:
        pal = [matplotlib.colors.to_hex(c) for c in pal[:10]]

    # Force strong visual shift on fills and histogram bars
    keys = ["cat_a", "cat_b", "cat_c", "cat_d", "cat_e", "cat_f", "cat_g", "cat_h", "cat_m", "cat_s"]
    cats = {k: pal[i] for i, k in enumerate(keys)}
    hist_fill = pal[0] if not cmap else matplotlib.colors.to_hex(cmap(0.45))
    struct_b = pal[1] if len(pal) > 1 else pal[0]
    struct_t = pal[2] if len(pal) > 2 else pal[0]
    return {
        "recolor": True,
        "cats": cats,
        "hist_fill": hist_fill,
        "hist_edge": "#26292E",
        "cohort_title": pal[0],
        "avatar_tones": [_tint(pal[i % len(pal)], 0.35 + 0.04 * (i % 3)) for i in range(10)],
        "vial_liq_top": pal[0],
        "vial_liq_bot": _shade(pal[0], 0.35),
        "header_bg": _tint(pal[1], 0.85),
        "struct_blue": _tint(struct_b, 0.32),
        "struct_blue_dark": _shade(struct_b, 0.18),
        "struct_tan": _tint(struct_t, 0.32),
        "struct_tan_dark": _shade(struct_t, 0.18),
        "star_fill": pal[3] if len(pal) > 3 else "#F5D23B",
        "box_border": "#6F7780",
        "mach_accent": pal[0],
        "swatch_colors": pal[:5],
    }


# ---------------------------------------------------------------------------
# Panel a: Cohort icon + 2001-2011 Longitudinal Sampling Timeline
# ---------------------------------------------------------------------------
def _draw_person_icon(ax, cx, cy, scale, face_color, edge_color="#3A2D28"):
    # Shoulders
    sh = mpatches.Arc((cx, cy - 0.11 * scale), width=0.80 * scale, height=0.72 * scale,
                      angle=0, theta1=0, theta2=180, color="none")
    ax.add_patch(sh)
    shoulder_poly = Polygon([
        (cx - 0.38 * scale, cy - 0.38 * scale),
        (cx - 0.38 * scale, cy - 0.18 * scale),
        (cx - 0.25 * scale, cy - 0.06 * scale),
        (cx + 0.25 * scale, cy - 0.06 * scale),
        (cx + 0.38 * scale, cy - 0.18 * scale),
        (cx + 0.38 * scale, cy - 0.38 * scale),
    ], closed=True, facecolor=face_color, edgecolor=edge_color, lw=0.65, zorder=2)
    ax.add_patch(shoulder_poly)
    # Head
    head = Circle((cx, cy + 0.14 * scale), radius=0.19 * scale,
                  facecolor=face_color, edgecolor=edge_color, lw=0.65, zorder=3)
    ax.add_patch(head)


def _draw_vial(ax, cx, cy, scale, liq_top, liq_bot):
    """Draw a tilted sample tube/vial matching the reference aesthetic."""
    angle = np.deg2rad(-13)
    c, s = np.cos(angle), np.sin(angle)

    def rot(px, py):
        return cx + (px * c - py * s) * scale, cy + (px * s + py * c) * scale

    # Outer glass tube body (rounded bottom via half circle + rect)
    w = 0.085
    h_top = 0.29
    h_bot = -0.22
    pts = []
    # bottom arc
    for a in np.linspace(np.pi, 2 * np.pi, 14):
        pts.append(rot(w * np.cos(a), h_bot + w * np.sin(a)))
    pts.append(rot(w, h_top))
    pts.append(rot(-w, h_top))
    tube = Polygon(pts, closed=True, facecolor="#F5F6F7", edgecolor="#444444", lw=0.65, zorder=3)
    ax.add_patch(tube)

    # Liquid gradient (lower half)
    liq_pts_bot = [rot(w * 0.80 * np.cos(a), h_bot + w * 0.80 * np.sin(a)) for a in np.linspace(np.pi, 2 * np.pi, 12)]
    liq_pts_bot += [rot(w * 0.80, -0.02), rot(-w * 0.80, -0.02)]
    ax.add_patch(Polygon(liq_pts_bot, closed=True, facecolor=liq_bot, edgecolor="none", zorder=4))

    liq_pts_top = [rot(-w * 0.80, -0.03), rot(w * 0.80, -0.03),
                   rot(w * 0.80, 0.14), rot(-w * 0.80, 0.14)]
    ax.add_patch(Polygon(liq_pts_top, closed=True, facecolor=liq_top, edgecolor="none", zorder=4))

    # Subtle highlight streak on glass
    x1, y1 = rot(-w * 0.42, -0.18)
    x2, y2 = rot(-w * 0.42, 0.23)
    ax.plot([x1, x2], [y1, y2], color="#FFFFFF", lw=0.7, alpha=0.65, zorder=5)

    # Dark cap
    cap_pts = [rot(-w * 1.18, h_top - 0.01), rot(w * 1.18, h_top - 0.01),
               rot(w * 1.18, h_top + 0.085), rot(-w * 1.18, h_top + 0.085)]
    ax.add_patch(Polygon(cap_pts, closed=True, facecolor="#2C3034", edgecolor="#1E2022", lw=0.5, zorder=5))


def _draw_panel_a(fig, theme):
    ax = fig.add_axes([0.020, 0.862, 0.960, 0.125])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 13.5)
    ax.axis("off")

    # Group of stylized overlapping avatars on left
    tones = theme["avatar_tones"]
    # Back row (3)
    for idx, (px, py) in enumerate([(2.9, 8.6), (4.6, 8.9), (6.3, 8.6)]):
        _draw_person_icon(ax, px, py, 2.5, tones[idx % len(tones)])
    # Mid row (4)
    for idx, (px, py) in enumerate([(2.0, 6.7), (3.7, 7.0), (5.5, 7.0), (7.2, 6.7)]):
        _draw_person_icon(ax, px, py, 2.6, tones[(idx + 3) % len(tones)])
    # Front row (3)
    for idx, (px, py) in enumerate([(2.9, 4.9), (4.6, 5.1), (6.3, 4.9)]):
        _draw_person_icon(ax, px, py, 2.7, tones[(idx + 7) % len(tones)])

    # Cohort title above & count below
    ax.text(4.6, 11.7, "队列 A", ha="center", va="center", fontsize=11.5,
            fontweight="bold", color=theme["cohort_title"])
    ax.text(4.6, 1.9, "×50,000", ha="center", va="center", fontsize=8.8, color="#222222")

    # Timeline arrow line (2001..2011)
    x_start, x_end = 10.6, 87.2
    y_line = 9.4
    ax.plot([x_start, x_end - 0.8], [y_line, y_line], color="#2B2E33", lw=1.6, zorder=2)
    ax.annotate("", xy=(x_end, y_line), xytext=(x_end - 1.5, y_line),
                arrowprops=dict(arrowstyle="-|>", color="#2B2E33", lw=1.6, mutation_scale=11))

    # Year ticks, grey downward arrows, vials
    years = list(range(2001, 2012))
    xs = np.linspace(12.2, 84.8, len(years))
    for yr, xv in zip(years, xs):
        ax.plot([xv, xv], [y_line, y_line + 0.55], color="#2B2E33", lw=1.2)
        ax.text(xv, y_line + 1.55, str(yr), ha="center", va="center", fontsize=8.8, color="#222222")
        ax.annotate("", xy=(xv, 6.95), xytext=(xv, y_line - 0.25),
                    arrowprops=dict(arrowstyle="-|>", color="#8D9196", lw=0.95, mutation_scale=8))
        _draw_vial(ax, xv, 4.95, 3.85, theme["vial_liq_top"], theme["vial_liq_bot"])

    # Dotted arrow to right outcome note
    ax.annotate("", xy=(91.2, y_line), xytext=(x_end + 0.4, y_line),
                arrowprops=dict(arrowstyle="-|>", color="#555A60", lw=1.1, ls=(0, (1.8, 1.5)), mutation_scale=9))
    ax.text(91.9, y_line + 0.05, "47 个后续触发\n异常事件样本", ha="left", va="center",
            fontsize=8.2, color="#222222", linespacing=1.28)

    # Dashed curly-style bracket spanning below the 11 vials
    by = 2.95
    br_x0, br_x1 = 10.9, 86.2
    mid_x = 0.5 * (br_x0 + br_x1)
    ax.plot([br_x0, br_x0], [by + 0.55, by + 0.15], color="#9DA2A8", lw=0.95, ls=(0, (2.5, 2.0)))
    ax.plot([br_x1, br_x1], [by + 0.55, by + 0.15], color="#9DA2A8", lw=0.95, ls=(0, (2.5, 2.0)))
    ax.plot([br_x0, mid_x - 0.6], [by + 0.15, by + 0.15], color="#9DA2A8", lw=0.95, ls=(0, (2.5, 2.0)))
    ax.plot([mid_x + 0.6, br_x1], [by + 0.15, by + 0.15], color="#9DA2A8", lw=0.95, ls=(0, (2.5, 2.0)))
    ax.plot([mid_x - 0.6, mid_x, mid_x + 0.6], [by + 0.15, by - 0.25, by + 0.15],
            color="#9DA2A8", lw=0.95, ls=(0, (2.5, 2.0)))

    ax.text(mid_x, 1.55, "来自 47 个预警前样本组与 46 个配对基准对照组的最多 10 次年度采集样本",
            ha="center", va="center", fontsize=8.3, color="#222222")

    # Vertical arrow down to panel b (starts cleanly below text)
    ax.annotate("", xy=(mid_x, -0.58), xytext=(mid_x, 0.72), annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>", color="#8D9196", lw=1.05, mutation_scale=9))


# ---------------------------------------------------------------------------
# Panel b: Multi-modal Signal Detection Pipeline Box
# ---------------------------------------------------------------------------
def _draw_instrument(ax, x0, y0, w, h, accent):
    """Minimalist sleek benchtop analytical instrument silhouette."""
    # Main body
    body = FancyBboxPatch((x0, y0 + 0.06 * h), w, 0.94 * h,
                          boxstyle="round,pad=0.0,rounding_size=0.35",
                          facecolor="#ECEEF0", edgecolor="#44484D", lw=0.85, zorder=2)
    ax.add_patch(body)
    # Base plinth
    ax.add_patch(Rectangle((x0 + 0.05 * w, y0), 0.90 * w, 0.09 * h,
                           facecolor="#2F3338", edgecolor="#1E2022", lw=0.6, zorder=1))
    # Top recess lid
    ax.add_patch(Rectangle((x0 + 0.06 * w, y0 + 0.80 * h), 0.88 * w, 0.16 * h,
                           facecolor="#F7F8F9", edgecolor="#8B9096", lw=0.55, zorder=3))
    # Side display panel
    ax.add_patch(Rectangle((x0 + 0.52 * w, y0 + 0.44 * h), 0.41 * w, 0.25 * h,
                           facecolor="#1F2429", edgecolor="#4A5056", lw=0.55, zorder=3))
    # Subtle blue LED strip on front
    ax.add_patch(Rectangle((x0 + 0.05 * w, y0 + 0.42 * h), 0.42 * w, 0.035 * h,
                           facecolor=accent, edgecolor="none", zorder=4))
    # Lower drawer slot lines
    ax.plot([x0 + 0.05 * w, x0 + 0.95 * w], [y0 + 0.36 * h, y0 + 0.36 * h],
            color="#9BA0A6", lw=0.55, zorder=3)
    ax.add_patch(Rectangle((x0 + 0.10 * w, y0 + 0.14 * h), 0.80 * w, 0.16 * h,
                           facecolor="#DFE2E5", edgecolor="#B2B7BD", lw=0.45, zorder=3))
    ax.text(x0 + 0.26 * w, y0 + 0.56 * h, "MS-Seq", ha="center", va="center",
            fontsize=5.2, color="#555A60", fontweight="bold", zorder=4)


def _draw_segment_rod(ax, cx, y_bot, y_top, w, color, edgecolor="#2D3136", lw=0.65,
                      constriction_y=None, linestyle="-", fill=True, zorder=3):
    """Draw a rounded vertical segment pair rod (abstract module/band icon)."""
    fc = color if fill else "none"
    if constriction_y is None:
        rod = FancyBboxPatch((cx - w / 2, y_bot), w, y_top - y_bot,
                             boxstyle=f"round,pad=0.0,rounding_size={w * 0.48:.3f}",
                             facecolor=fc, edgecolor=edgecolor, lw=lw, linestyle=linestyle, zorder=zorder)
        ax.add_patch(rod)
    else:
        # Upper segment above waist
        h_up = y_top - (constriction_y + 0.18)
        h_lo = (constriction_y - 0.18) - y_bot
        if h_up > 0.05:
            ax.add_patch(FancyBboxPatch(
                (cx - w / 2, constriction_y + 0.18), w, h_up,
                boxstyle=f"round,pad=0.0,rounding_size={w * 0.46:.3f}",
                facecolor=fc, edgecolor=edgecolor, lw=lw, linestyle=linestyle, zorder=zorder))
        if h_lo > 0.05:
            ax.add_patch(FancyBboxPatch(
                (cx - w / 2, y_bot), w, h_lo,
                boxstyle=f"round,pad=0.0,rounding_size={w * 0.46:.3f}",
                facecolor=fc, edgecolor=edgecolor, lw=lw, linestyle=linestyle, zorder=zorder))
        # Narrow waist node
        if fill:
            ax.add_patch(Circle((cx, constriction_y), radius=w * 0.30,
                                facecolor=edgecolor, edgecolor=edgecolor, lw=0.3, zorder=zorder + 1))


def _draw_star(ax, cx, cy, r, color):
    ang = np.linspace(0, 2 * np.pi, 11) + np.pi / 2
    rad = np.where(np.arange(11) % 2 == 0, r, r * 0.44)
    pts = np.column_stack([cx + rad * np.cos(ang), cy + rad * np.sin(ang)])
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="#4D4210", lw=0.45, zorder=6))


def _draw_panel_b(fig, theme):
    ax = fig.add_axes([0.020, 0.654, 0.960, 0.194])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 18.8)
    ax.axis("off")

    # Outer rounded frame
    outer = FancyBboxPatch((0.2, 0.4), 99.6, 17.8,
                           boxstyle="round,pad=0.0,rounding_size=0.85",
                           facecolor="#FFFFFF", edgecolor=theme["box_border"], lw=0.95, zorder=1)
    ax.add_patch(outer)

    # Top header tint bar (clipped inside outer rounded top)
    hdr = FancyBboxPatch((0.25, 14.35), 99.5, 3.8,
                         boxstyle="round,pad=0.0,rounding_size=0.75",
                         facecolor=theme["header_bg"], edgecolor="none", zorder=2)
    ax.add_patch(hdr)
    ax.plot([0.2, 99.8], [14.35, 14.35], color="#D0D4D8", lw=0.75, zorder=3)
    ax.text(2.2, 16.25, "综合双通道纠错时序检测流程（MS-seq）",
            ha="left", va="center", fontsize=9.8, color="#1F2226", zorder=4)

    # Section 1: Instrument (x: 2..15)
    ax.text(8.4, 12.6, "同步检测项目：", ha="center", va="center", fontsize=8.8, color="#222222")
    _draw_instrument(ax, 5.4, 2.5, 5.9, 8.6, theme["mach_accent"])

    # Hollow arrow between Section 1 and Section 2
    arrow_pts = [(16.0, 7.65), (18.2, 7.65), (18.2, 8.2), (19.6, 7.25),
                 (18.2, 6.3), (18.2, 6.85), (16.0, 6.85)]
    ax.add_patch(Polygon(arrow_pts, closed=True, facecolor="#E6E8EB", edgecolor="#6F747A", lw=0.7, zorder=3))

    # Section 2: 34 high-frequency parameters (x: 21..39)
    ax.text(29.8, 12.6, "34 类高频异常参数", ha="center", va="center", fontsize=8.8, color="#222222")
    sw = theme["swatch_colors"]
    # Pair 1 (brown tags, staggered right)
    ax.add_patch(Rectangle((27.2, 9.75), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((27.2, 9.75), 0.75, 0.72, facecolor=sw[0], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((27.2, 8.75), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((27.2, 8.75), 0.75, 0.72, facecolor=sw[0], edgecolor="none", zorder=4))
    # Pair 2 (green left tags)
    ax.add_patch(Rectangle((23.9, 7.15), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((23.9, 7.15), 0.75, 0.72, facecolor=sw[1], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((23.9, 6.15), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((23.9, 6.15), 0.75, 0.72, facecolor=sw[1], edgecolor="none", zorder=4))
    # Pair 3 (orange right-overlapping tags + 2 yellow stars)
    ax.add_patch(Rectangle((30.4, 7.15), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((30.4, 7.15), 0.75, 0.72, facecolor=sw[2], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((30.4, 6.15), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((30.4, 6.15), 0.75, 0.72, facecolor=sw[2], edgecolor="none", zorder=4))
    _draw_star(ax, 34.1, 7.51, 0.62, theme["star_fill"])
    _draw_star(ax, 34.1, 6.51, 0.62, theme["star_fill"])
    # Pair 4 (blue + orange dual tags)
    ax.add_patch(Rectangle((25.1, 3.85), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((25.1, 3.85), 0.75, 0.72, facecolor=sw[3], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((29.95, 3.85), 0.75, 0.72, facecolor=sw[2], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((25.1, 2.85), 5.6, 0.72, facecolor="#FFFFFF", edgecolor="#333333", lw=0.65, zorder=3))
    ax.add_patch(Rectangle((25.1, 2.85), 0.75, 0.72, facecolor=sw[3], edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((29.95, 2.85), 0.75, 0.72, facecolor=sw[2], edgecolor="none", zorder=4))

    ax.text(29.8, 1.55, "检测下限 ~0.1% 占比", ha="center", va="center", fontsize=8.3, color="#222222")

    # Plus sign 1
    ax.text(40.2, 7.2, "+", ha="center", va="center", fontsize=15.5, color="#1F2226", fontweight="bold")

    # Section 3: Structural drifts & swaps (x: 43..72)
    ax.text(57.8, 12.6, "关联结构漂移与通道交换", ha="center", va="center", fontsize=8.8, color="#222222")

    # Paired rods illustrating translocation/swap
    _draw_segment_rod(ax, 46.8, 3.3, 10.6, 0.92, theme["struct_tan"], constriction_y=8.2)
    _draw_segment_rod(ax, 50.0, 3.7, 9.7, 0.92, theme["struct_blue"], constriction_y=7.5)
    # Dashed swap highlight boxes at bottom of rods
    ax.add_patch(FancyBboxPatch((46.05, 3.05), 1.5, 2.55, boxstyle="round,pad=0.0,rounding_size=0.2",
                                facecolor="none", edgecolor="#555A60", lw=0.65, ls=(0, (2.0, 1.5)), zorder=4))
    ax.add_patch(FancyBboxPatch((49.25, 3.45), 1.5, 1.85, boxstyle="round,pad=0.0,rounding_size=0.2",
                                facecolor="none", edgecolor="#555A60", lw=0.65, ls=(0, (2.0, 1.5)), zorder=4))
    ax.annotate("", xy=(49.25, 4.3), xytext=(47.55, 4.85),
                arrowprops=dict(arrowstyle="<->", color="#44484D", lw=0.75,
                                connectionstyle="arc3,rad=0.25", mutation_scale=7))

    # Inversion ring illustration
    ring_cx, ring_cy = 55.2, 7.4
    ax.add_patch(Arc((ring_cx, ring_cy), width=3.1, height=4.5, angle=0, theta1=105, theta2=255,
                     color="#6F747A", lw=0.7, ls=(0, (1.8, 1.5))))
    ax.add_patch(Arc((ring_cx, ring_cy), width=3.1, height=4.5, angle=0, theta1=-75, theta2=75,
                     color="#6F747A", lw=0.7, ls=(0, (1.8, 1.5))))
    # Curved colored arc segments on ring
    ax.add_patch(Arc((ring_cx, ring_cy), width=2.45, height=3.8, angle=0, theta1=18, theta2=162,
                     color=theme["struct_blue_dark"], lw=2.3))
    ax.add_patch(Arc((ring_cx, ring_cy), width=2.45, height=3.8, angle=0, theta1=198, theta2=342,
                     color=theme["struct_tan_dark"], lw=2.3))
    # Tiny inner swap arrows
    ax.annotate("", xy=(ring_cx + 0.55, ring_cy + 1.55), xytext=(ring_cx - 0.55, ring_cy - 1.55),
                arrowprops=dict(arrowstyle="<->", color="#2D3136", lw=0.7,
                                connectionstyle="arc3,rad=0.45", mutation_scale=6))
    ax.add_patch(Circle((ring_cx, ring_cy + 1.9), radius=0.22, facecolor="#333333", zorder=5))
    ax.add_patch(Circle((ring_cx, ring_cy - 1.9), radius=0.22, facecolor="#333333", zorder=5))

    # Desensitized structural event code list
    codes = [
        "E(6;9) M1::N2",
        "E(8;21) A1::A2",
        "E(9;11) K2::M3",
        "E(9;22) B1::A3",
        "E(15;17) P1::R1",
        "E(16;16) C1::M4",
        "Inv(16) C1::M5",
    ]
    y_codes = np.linspace(10.55, 4.05, len(codes))
    for yc, code in zip(y_codes, codes):
        ax.text(60.4, yc, code, ha="left", va="center", fontsize=7.6, color="#26292E")

    ax.text(57.8, 1.48, "占比定量评估", ha="center", va="center", fontsize=8.3, color="#222222")

    # Plus sign 2
    ax.text(74.8, 7.5, "+", ha="center", va="center", fontsize=15.5, color="#1F2226", fontweight="bold")

    # Section 4: Structural Offset (SO) - Gain, Loss, Symmetric Replace (x: 78..97)
    ax.text(87.8, 12.6, "结构偏移（SO）", ha="center", va="center", fontsize=8.8, color="#222222")

    # 1. Gain (增益)
    gx = 81.2
    _draw_segment_rod(ax, gx - 0.85, 5.1, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    _draw_segment_rod(ax, gx + 0.85, 5.1, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    ax.add_patch(FancyBboxPatch((gx + 0.41, 4.65), 0.88, 2.05, boxstyle="round,pad=0.0,rounding_size=0.35",
                                facecolor=theme["struct_blue_dark"], edgecolor="#2D3136", lw=0.65, alpha=0.88, zorder=2))
    ax.add_patch(FancyBboxPatch((gx + 0.12, 4.42), 1.46, 2.55, boxstyle="round,pad=0.0,rounding_size=0.22",
                                facecolor="none", edgecolor="#44484D", lw=0.65, ls=(0, (1.8, 1.5)), zorder=5))
    ax.text(gx, 3.25, "增益", ha="center", va="center", fontsize=8.0, color="#222222")

    # 2. Loss (缺失)
    lx = 87.8
    _draw_segment_rod(ax, lx - 0.85, 5.1, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    _draw_segment_rod(ax, lx + 0.85, 6.85, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    ax.add_patch(FancyBboxPatch((lx + 0.30, 5.05), 1.12, 1.98, boxstyle="round,pad=0.0,rounding_size=0.22",
                                facecolor="none", edgecolor="#44484D", lw=0.65, ls=(0, (1.8, 1.5)), zorder=5))
    ax.text(lx, 3.25, "缺失", ha="center", va="center", fontsize=8.0, color="#222222")

    # 3. Symmetric Replace (对称替换)
    cx = 94.4
    _draw_segment_rod(ax, cx - 0.85, 5.1, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    _draw_segment_rod(ax, cx + 0.85, 5.1, 10.9, 0.88, theme["struct_blue"], constriction_y=8.7)
    ax.add_patch(FancyBboxPatch((cx - 1.29, 5.1), 0.88, 3.32, boxstyle="round,pad=0.0,rounding_size=0.36",
                                facecolor=theme["struct_blue_dark"], edgecolor="#2D3136", lw=0.65, zorder=3))
    ax.add_patch(FancyBboxPatch((cx + 0.25, 4.90), 1.22, 3.55, boxstyle="round,pad=0.0,rounding_size=0.22",
                                facecolor="none", edgecolor="#44484D", lw=0.65, ls=(0, (1.8, 1.5)), zorder=5))
    ax.text(cx, 3.25, "对称替换", ha="center", va="center", fontsize=8.0, color="#222222")

    ax.text(87.8, 1.48, "检测下限 ~1% 占比", ha="center", va="center", fontsize=8.3, color="#222222")


# ---------------------------------------------------------------------------
# Panel c: Trajectories & Histograms
# ---------------------------------------------------------------------------
def _plot_halo_line(ax, x, y, color, lw=1.25, halo_extra=1.45, alpha=1.0, zorder=3):
    """Draw a Nature-style crisp white-halo trajectory line."""
    ax.plot(x, y, color="#FFFFFF", lw=lw + halo_extra, solid_capstyle="round",
            solid_joinstyle="round", alpha=0.92, zorder=zorder - 0.1)
    ax.plot(x, y, color=color, lw=lw, solid_capstyle="round",
            solid_joinstyle="round", alpha=alpha, zorder=zorder)


def _generate_case_trajectories(rng):
    """Generate ~120 realistic background curves + 7 highlighted feature curves."""
    bg = []

    # 1) Dense low band (0..10%), spanning -15..-0.2
    for i in range(28):
        cat = rng.choice(["cat_a", "cat_a", "cat_a", "cat_g", "cat_e", "cat_s", "cat_h", "cat_b", "cat_f"],
                         p=[0.36, 0.10, 0.06, 0.10, 0.12, 0.08, 0.08, 0.06, 0.04])
        x0 = rng.uniform(-14.9, -4.5)
        x1 = rng.uniform(-2.8, -0.15)
        n = rng.integers(4, 9)
        xs = np.linspace(x0, x1, n)
        y_base = rng.uniform(0.3, 4.5)
        slope = rng.uniform(-0.15, 0.72)
        ys = y_base + slope * (xs - x0) + rng.normal(0, 0.8, n)
        ys = np.clip(ys, 0.2, 15.0)
        bg.append((xs, ys, cat))

    # 2) Rising fan from low-mid (-8..-0.2) to 15..52%
    for i in range(21):
        cat = rng.choice(["cat_a", "cat_h", "cat_f", "cat_e", "cat_g", "cat_s", "cat_m", "cat_b"],
                         p=[0.36, 0.15, 0.13, 0.11, 0.07, 0.08, 0.06, 0.04])
        x0 = rng.uniform(-10.5, -2.5)
        x1 = rng.uniform(-1.6, -0.15)
        n = rng.integers(4, 8)
        xs = np.linspace(x0, x1, n)
        y0 = rng.uniform(2.0, 14.0)
        y1 = rng.uniform(16.0, 48.0)
        p = rng.uniform(1.0, 2.2)
        t = (xs - x0) / max(x1 - x0, 1e-6)
        ys = y0 + (y1 - y0) * (t ** p) + rng.normal(0, 1.5, n)
        ys = np.clip(ys, 0.5, 55.0)
        bg.append((xs, ys, cat))

    # 3) Mid-height crisscrossing curves (32..80%)
    for i in range(15):
        cat = rng.choice(["cat_a", "cat_f", "cat_h", "cat_e", "cat_s", "cat_g", "cat_b"],
                         p=[0.42, 0.16, 0.14, 0.10, 0.08, 0.06, 0.04])
        x0 = rng.uniform(-10.8, -4.5)
        x1 = rng.uniform(-2.6, -0.18)
        n = rng.integers(5, 9)
        xs = np.linspace(x0, x1, n)
        y0 = rng.uniform(26.0, 74.0)
        y1 = rng.uniform(28.0, 82.0)
        t = (xs - x0) / max(x1 - x0, 1e-6)
        wave = rng.uniform(-8, 8) * np.sin(np.pi * t * rng.uniform(0.8, 1.6))
        ys = y0 + (y1 - y0) * t + wave + rng.normal(0, 1.4, n)
        ys = np.clip(ys, 15.0, 92.0)
        bg.append((xs, ys, cat))

    # 4) High ceiling plateau bundle (84..102%)
    for i in range(12):
        cat = rng.choice(["cat_a", "cat_d", "cat_b", "cat_s", "cat_h", "cat_f"],
                         p=[0.45, 0.12, 0.13, 0.12, 0.10, 0.08])
        x0 = rng.uniform(-11.8, -5.0)
        x1 = rng.uniform(-1.5, -0.18)
        n = rng.integers(5, 9)
        xs = np.linspace(x0, x1, n)
        y0 = rng.uniform(76.0, 99.0)
        y1 = rng.uniform(86.0, 99.5)
        t = (xs - x0) / max(x1 - x0, 1e-6)
        ys = y0 + (y1 - y0) * (t ** 0.7) + rng.normal(0, 1.4, n)
        ys = np.clip(ys, 72.0, 101.8)
        bg.append((xs, ys, cat))

    # 5) Hand-crafted prominent background sweeps mimicking the Nature figure
    bg.extend([
        (np.array([-10.7, -9.6, -8.5, -7.2, -5.8, -4.6, -3.5]), np.array([75.5, 83.0, 88.0, 91.5, 87.5, 82.0, 85.0]), "cat_a"),
        (np.array([-10.6, -9.5, -8.3, -7.1, -5.8, -4.3, -2.5, -0.5]), np.array([50.5, 70.0, 77.5, 80.0, 84.0, 88.5, 91.0, 88.5]), "cat_a"),
        (np.array([-11.7, -10.3, -8.9, -7.4, -6.1]), np.array([98.0, 99.2, 99.0, 98.2, 96.5]), "cat_d"),
        (np.array([-9.8, -8.3, -7.2, -6.0, -4.9, -3.8, -2.3, -0.5]), np.array([93.0, 95.5, 95.0, 91.0, 88.0, 93.0, 94.5, 89.0]), "cat_a"),
        (np.array([-7.6, -6.2, -5.1, -4.0, -2.9, -1.8, -0.4]), np.array([45.0, 56.0, 62.0, 48.0, 38.0, 45.0, 49.0]), "cat_a"),
        (np.array([-6.8, -5.6, -4.5, -3.4, -2.2, -0.8]), np.array([15.0, 33.0, 54.0, 73.0, 82.0, 79.0]), "cat_f"),
        (np.array([-5.8, -4.6, -3.5, -2.4, -1.1, -0.2]), np.array([25.0, 48.0, 62.0, 78.0, 85.0, 91.5]), "cat_a"),
        (np.array([-4.5, -3.4, -2.3, -1.2, -0.2]), np.array([58.0, 44.0, 33.0, 22.0, 14.0]), "cat_h"),
        (np.array([-2.8, -1.8, -1.1, -0.25]), np.array([3.0, 7.5, 16.0, 38.0]), "cat_h"),
        (np.array([-2.3, -1.5, -0.85, -0.2]), np.array([1.8, 3.8, 12.0, 28.0]), "cat_m"),
        (np.array([-3.3, -2.2, -1.4, -0.5]), np.array([46.0, 51.0, 44.0, 34.0]), "cat_s"),
        (np.array([-2.0, -1.35, -0.7]), np.array([62.0, 47.0, 31.0]), "cat_s"),
        (np.array([-5.2, -4.1, -2.9, -1.6]), np.array([96.0, 94.5, 92.0, 94.5]), "cat_b"),
        (np.array([-10.2, -8.8, -7.4, -6.1]), np.array([18.5, 19.2, 20.5, 22.0]), "cat_a"),
        (np.array([-3.4, -2.5, -1.5, -0.3]), np.array([11.0, 18.0, 26.0, 44.0]), "cat_a"),
        (np.array([-1.7, -0.9, -0.2]), np.array([2.5, 9.0, 19.5]), "cat_f"),
    ])

    # 7 Featured thick highlighted trajectories
    highlights = [
        # 1. Completed sweep (blue)
        (np.array([-10.7, -9.6, -8.6, -7.5, -6.4, -5.3, -4.3, -3.2, -2.1]),
         np.array([96.2, 99.6, 100.0, 101.6, 99.5, 102.6, 100.8, 99.6, 102.5]), "cat_a"),
        # 2. Stalled growth (blue)
        (np.array([-13.85, -12.75, -11.6, -10.65, -9.75, -8.7, -7.55, -6.5, -5.45, -4.85]),
         np.array([15.2, 21.8, 32.8, 38.6, 35.6, 53.6, 51.5, 52.8, 52.5, 55.2]), "cat_a"),
        # 3. Low cell fraction expansion (teal)
        (np.array([-10.35, -8.2, -7.05]),
         np.array([6.0, 5.6, 7.2]), "cat_g"),
        # 4. Classic selective sweep (royal blue)
        (np.array([-7.3, -6.1, -5.25, -4.3, -3.25, -2.15]),
         np.array([4.0, 37.5, 71.0, 96.2, 96.8, 102.8]), "cat_h"),
        # 5. Multiple reversals in fortune (magenta)
        (np.array([-7.6, -6.55, -5.5, -4.3, -3.3, -2.4, -1.55, -0.45]),
         np.array([28.5, 30.8, 41.0, 57.5, 70.8, 66.2, 54.5, 63.2]), "cat_f"),
        # 6. Reversal of growth (royal blue)
        (np.array([-7.15, -6.0, -4.3, -3.25, -2.2]),
         np.array([1.8, 6.8, 21.0, 19.2, 4.5]), "cat_h"),
        # 7. Rapid growth (bright red)
        (np.array([-2.3, -1.0, -0.18]),
         np.array([4.2, 2.2, 42.5]), "cat_m"),
    ]
    return bg, highlights


def _generate_control_trajectories(rng):
    """Generate ~22 realistic airy low-fraction control curves + 1 highlighted purple curve."""
    bg = []
    for i in range(16):
        cat = rng.choice(["cat_a", "cat_e", "cat_g", "cat_b", "cat_s", "cat_h"],
                         p=[0.52, 0.14, 0.10, 0.08, 0.10, 0.06])
        x0 = rng.uniform(-14.6, -4.8)
        x1 = rng.uniform(-3.0, -0.25)
        n = rng.integers(3, 6)
        xs = np.linspace(x0, x1, n)
        y_base = rng.uniform(0.3, 10.5)
        slope = rng.uniform(-0.18, 0.55)
        ys = y_base + slope * (xs - x0) + rng.normal(0, 0.75, n)
        ys = np.clip(ys, 0.2, 16.5)
        bg.append((xs, ys, cat))

    bg.extend([
        (np.array([-10.7, -9.4, -8.2, -7.0, -5.8, -4.6, -3.5]), np.array([17.6, 15.6, 16.1, 17.3, 17.5, 17.2, 17.0]), "cat_a"),
        (np.array([-10.3, -8.9, -7.2]), np.array([11.8, 12.6, 15.8]), "cat_s"),
        (np.array([-14.8, -11.5, -8.0, -5.2, -2.5, -0.3]), np.array([3.3, 3.1, 4.4, 4.7, 4.1, 3.8]), "cat_a"),
        (np.array([-10.8, -9.0, -6.5, -4.0, -1.8, -0.2]), np.array([5.1, 4.3, 5.7, 6.1, 5.4, 6.7]), "cat_e"),
        (np.array([-7.6, -6.2, -4.8, -3.4, -1.8, -0.4]), np.array([8.5, 11.2, 13.0, 12.4, 11.8, 11.2]), "cat_a"),
        (np.array([-6.4, -4.8, -3.1, -1.2]), np.array([2.2, 1.9, 1.5, 1.2]), "cat_b"),
    ])

    highlight = (
        np.array([-5.2, -4.1, -3.1, -1.9, -0.22]),
        np.array([2.4, 3.2, 5.0, 5.5, 7.0]),
        "cat_e",
    )
    return bg, highlight


def _draw_callout(ax, text, xy_box, xy_targets, fontsize=7.6):
    """Draw a crisp white rounded callout box with dark arrow(s) pointing to targets."""
    box = dict(boxstyle="round,pad=0.34,rounding_size=0.22",
               facecolor="#FFFFFF", edgecolor="#6F747A", lw=0.75, alpha=0.98)
    ax.text(xy_box[0], xy_box[1], text, ha="center", va="center",
            fontsize=fontsize, color="#1F2226", bbox=box, zorder=12)
    for tx, ty, sx, sy in xy_targets:
        ax.annotate("", xy=(tx, ty), xytext=(sx, sy), zorder=11,
                    arrowprops=dict(arrowstyle="-|>", color="#26292E", lw=1.05, mutation_scale=8.5))


def _draw_panel_c(fig, theme):
    cats = theme["cats"]
    rng = np.random.default_rng(4207)

    # Legend strip at top of panel c
    ax_leg = fig.add_axes([0.045, 0.600, 0.900, 0.046])
    ax_leg.set_xlim(0, 100)
    ax_leg.set_ylim(0, 10)
    ax_leg.axis("off")

    ax_leg.text(11.0, 5.2, "异常特征类别：", ha="right", va="center", fontsize=8.4, color="#222222")
    legend_items = [
        # Row 1 (y=7.0), Row 2 (y=3.0) across 5 columns
        (12.2, 7.0, "cat_a", "参数 A 类"),
        (12.2, 3.0, "cat_b", "参数 B 类"),
        (28.0, 7.0, "cat_c", "参数 C 类"),
        (28.0, 3.0, "cat_d", "参数 D 类"),
        (45.5, 7.0, "cat_e", "参数 E 类"),
        (45.5, 3.0, "cat_f", "参数 F 类"),
        (61.5, 7.0, "cat_g", "参数 G 类"),
        (61.5, 3.0, "cat_h", "参数 H 类"),
        (77.0, 7.0, "cat_m", "核心异常 M"),
        (77.0, 3.0, "cat_s", "结构偏移"),
    ]
    for lx, ly, key, lbl in legend_items:
        ax_leg.plot([lx, lx + 2.4], [ly, ly], color=cats[key], lw=1.9, solid_capstyle="round")
        ax_leg.text(lx + 3.1, ly, lbl, ha="left", va="center", fontsize=8.0, color="#222222")

    # ---------------- Upper Main Panel: 47 Pre-event Cases ----------------
    ax_top = fig.add_axes([0.056, 0.308, 0.822, 0.260])
    ax_top.set_xlim(-15.0, 0.0)
    ax_top.set_ylim(0.0, 106.5)

    bg_top, hl_top = _generate_case_trajectories(rng)
    for xs, ys, cat in bg_top:
        _plot_halo_line(ax_top, xs, ys, cats[cat], lw=1.08, halo_extra=1.0, alpha=0.95, zorder=2.5)
    for xs, ys, cat in hl_top:
        _plot_halo_line(ax_top, xs, ys, cats[cat], lw=3.20, halo_extra=1.9, alpha=1.0, zorder=5.0)

    # Dashed vertical event line at x=0
    ax_top.plot([0.0, 0.0], [0.0, 104.5], color="#1F2226", lw=1.75, ls=(0, (2.6, 1.8)),
                clip_on=False, zorder=8)
    ax_top.text(0.0, 106.2, "异常事件\n发生", ha="center", va="bottom",
                fontsize=7.7, color="#1F2226", linespacing=1.12, clip_on=False)

    # Top-left panel badge
    ax_top.text(-14.78, 99.0, "47 个预警前样本组", ha="left", va="center", fontsize=8.2, color="#1F2226",
                bbox=dict(boxstyle="round,pad=0.28,rounding_size=0.20",
                          facecolor="#FFFFFF", edgecolor="#A4A8AD", lw=0.75), zorder=10)

    # Callout annotations (well-spaced, zero overlap)
    _draw_callout(ax_top, "已完成替代", (-9.20, 86.2), [(-9.20, 98.4, -9.20, 90.3)])
    _draw_callout(ax_top, "增长停滞", (-7.60, 65.5), [(-7.60, 52.8, -7.60, 61.3)])
    _draw_callout(ax_top, "低占比扩展", (-8.70, 18.2), [(-8.70, 6.8, -8.70, 14.0)])
    _draw_callout(ax_top, "经典选择性替代", (-5.50, 82.0), [(-5.30, 68.5, -5.42, 77.8)])
    _draw_callout(ax_top, "多次“趋势反转”", (-1.80, 79.2),
                  [(-2.32, 66.8, -2.10, 75.0), (-1.55, 55.6, -1.66, 75.0)])
    _draw_callout(ax_top, "增长回落", (-3.25, 29.2), [(-3.12, 19.8, -3.18, 25.0)])
    _draw_callout(ax_top, "快速跃升", (-0.90, 34.0), [(-0.54, 23.0, -0.74, 29.8)])

    ax_top.set_xticks(np.arange(-15, 1, 1))
    ax_top.set_yticks(np.arange(0, 101, 10))
    ax_top.tick_params(axis="both", labelsize=7.8, length=3.2, width=0.75, color="#333333", pad=2.5)
    ax_top.set_ylabel("组件占比 (%)", fontsize=8.6, color="#1F2226", labelpad=4)
    ax_top.set_xlabel("距异常事件发生年数", fontsize=8.6, color="#1F2226", labelpad=3)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.8)
    ax_top.spines["bottom"].set_linewidth(0.8)

    # ---------------- Upper Right Histogram ----------------
    ax_htop = fig.add_axes([0.901, 0.308, 0.080, 0.260])
    bins = np.arange(0, 100, 10)
    counts_top = np.array([358, 52, 30, 28, 24, 22, 10, 8, 40, 98])
    ax_htop.barh(bins, counts_top, height=10.0, align="edge",
                 color=theme["hist_fill"], edgecolor=theme["hist_edge"], lw=0.65)
    ax_htop.set_ylim(0.0, 106.5)
    ax_htop.set_xlim(0.0, 425.0)
    ax_htop.set_xticks([0, 200, 400])
    ax_htop.set_yticks(np.arange(0, 101, 10))
    ax_htop.set_yticklabels([])
    ax_htop.tick_params(axis="x", labelsize=7.6, length=3.0, width=0.75, color="#333333", pad=2.5)
    ax_htop.tick_params(axis="y", length=0)
    ax_htop.set_xlabel("观测频次", fontsize=8.2, color="#1F2226", labelpad=3)
    ax_htop.spines["top"].set_visible(False)
    ax_htop.spines["right"].set_visible(False)
    ax_htop.spines["left"].set_linewidth(0.8)
    ax_htop.spines["bottom"].set_linewidth(0.8)

    # ---------------- Lower Main Panel: 46 Matched Controls ----------------
    ax_bot = fig.add_axes([0.056, 0.052, 0.822, 0.200])
    ax_bot.set_xlim(-15.0, 0.0)
    ax_bot.set_ylim(0.0, 106.5)

    bg_bot, hl_bot = _generate_control_trajectories(rng)
    for xs, ys, cat in bg_bot:
        _plot_halo_line(ax_bot, xs, ys, cats[cat], lw=1.08, halo_extra=1.0, alpha=0.95, zorder=2.5)
    _plot_halo_line(ax_bot, hl_bot[0], hl_bot[1], cats[hl_bot[2]], lw=3.05, halo_extra=1.9, alpha=1.0, zorder=5.0)

    ax_bot.text(-14.78, 97.5, "46 个配对对照组", ha="left", va="center", fontsize=8.2, color="#1F2226",
                bbox=dict(boxstyle="round,pad=0.28,rounding_size=0.20",
                          facecolor="#FFFFFF", edgecolor="#A4A8AD", lw=0.75), zorder=10)

    _draw_callout(ax_bot, "低占比扩展", (-2.25, 22.0), [(-2.25, 6.2, -2.25, 16.5)])

    ax_bot.set_xticks(np.arange(-15, 1, 1))
    ax_bot.set_yticks(np.arange(0, 101, 10))
    ax_bot.tick_params(axis="both", labelsize=7.8, length=3.2, width=0.75, color="#333333", pad=2.5)
    ax_bot.set_ylabel("组件占比 (%)", fontsize=8.6, color="#1F2226", labelpad=4)
    ax_bot.set_xlabel("距配对样本异常事件发生年数", fontsize=8.6, color="#1F2226", labelpad=3)
    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.spines["left"].set_linewidth(0.8)
    ax_bot.spines["bottom"].set_linewidth(0.8)

    # ---------------- Lower Right Histogram ----------------
    ax_hbot = fig.add_axes([0.901, 0.052, 0.080, 0.200])
    counts_bot = np.array([278, 39, 0, 0, 0, 0, 0, 0, 0, 0])
    ax_hbot.barh(bins, counts_bot, height=10.0, align="edge",
                 color=theme["hist_fill"], edgecolor=theme["hist_edge"], lw=0.65)
    ax_hbot.set_ylim(0.0, 106.5)
    ax_hbot.set_xlim(0.0, 425.0)
    ax_hbot.set_xticks([0, 200, 400])
    ax_hbot.set_yticks(np.arange(0, 101, 10))
    ax_hbot.set_yticklabels([])
    ax_hbot.tick_params(axis="x", labelsize=7.6, length=3.0, width=0.75, color="#333333", pad=2.5)
    ax_hbot.tick_params(axis="y", length=0)
    ax_hbot.set_xlabel("观测频次", fontsize=8.2, color="#1F2226", labelpad=3)
    ax_hbot.spines["top"].set_visible(False)
    ax_hbot.spines["right"].set_visible(False)
    ax_hbot.spines["left"].set_linewidth(0.8)
    ax_hbot.spines["bottom"].set_linewidth(0.8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _build_theme()

    # Aspect ratio matching reference 2166 x 2083 (AR = 1.040)
    fig = plt.figure(figsize=(10.4, 10.0), facecolor="#FFFFFF")

    _draw_panel_a(fig, theme)
    _draw_panel_b(fig, theme)
    _draw_panel_c(fig, theme)

    # Panel letters a, b, c aligned flush left
    fig.text(0.008, 0.980, "a", fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.008, 0.840, "b", fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.008, 0.632, "c", fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
