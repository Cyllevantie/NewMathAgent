import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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


def _resolve_colors():
    """Return exact reference palette by default, or theme-swapped palette under env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        return {
            "CR": pal[0],
            "PR": pal[1],
            "SD": pal[2],
            "TS": pal[3],
            "PD": pal[4],
            "bracket": pal[5] if len(pal) > 5 else pal[0],
            "break_line": pal[0],
            "milestone": pal[4],
            "grid": "#DCDCDC",
            "text": "#000000",
        }
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "CR": matplotlib.colors.to_hex(cmap(0.15)),
            "PR": matplotlib.colors.to_hex(cmap(0.35)),
            "SD": matplotlib.colors.to_hex(cmap(0.85)),
            "TS": matplotlib.colors.to_hex(cmap(0.65)),
            "PD": matplotlib.colors.to_hex(cmap(0.50)),
            "bracket": matplotlib.colors.to_hex(cmap(0.10)),
            "break_line": matplotlib.colors.to_hex(cmap(0.12)),
            "milestone": matplotlib.colors.to_hex(cmap(0.45)),
            "grid": "#DCDCDC",
            "text": "#000000",
        }
    return {
        "CR": "#00B050",
        "PR": "#4FE393",
        "SD": "#D6EAFF",
        "TS": "#92EAFC",
        "PD": "#A8A8A8",
        "bracket": "#44546A",
        "break_line": "#44546A",
        "milestone": "#A5A5A5",
        "grid": "#DBDBDB",
        "text": "#000000",
    }


def _clip_poly_x(pts, xmin, xmax):
    """Exact Sutherland-Hodgman clip of a polygon against vertical slab [xmin, xmax]."""
    def _clip_edge(poly, inside, intersect):
        out = []
        n = len(poly)
        if n == 0:
            return out
        for i in range(n):
            curr = poly[i]
            prev = poly[i - 1]
            c_in = inside(curr)
            p_in = inside(prev)
            if c_in:
                if not p_in:
                    out.append(intersect(prev, curr))
                out.append(curr)
            elif p_in:
                out.append(intersect(prev, curr))
        return out

    def _ix_min(p, q):
        t = (xmin - p[0]) / (q[0] - p[0])
        return (xmin, p[1] + t * (q[1] - p[1]))

    def _ix_max(p, q):
        t = (xmax - p[0]) / (q[0] - p[0])
        return (xmax, p[1] + t * (q[1] - p[1]))

    res = _clip_edge(pts, lambda p: p[0] >= xmin, _ix_min)
    res = _clip_edge(res, lambda p: p[0] <= xmax, _ix_max)
    return res


def _draw_striped_rect(ax, x0, x1, y_center, height, color, stripe_w_x=0.72, slope=0.53, zorder=3):
    """Draw analytically clipped vector diagonal white-and-color stripes strictly inside [x0, x1] x [y0, y1]."""
    y0 = y_center - height / 2.0
    y1 = y_center + height / 2.0
    bg = patches.Rectangle((x0, y0), x1 - x0, height, facecolor="#FFFFFF", edgecolor="none", zorder=zorder)
    ax.add_patch(bg)

    dx_tilt = height / slope
    step = stripe_w_x * 2.0
    xs = np.arange(x0 - dx_tilt - step, x1 + step, step)
    for sx in xs:
        raw = [(sx, y0), (sx + stripe_w_x, y0), (sx + stripe_w_x + dx_tilt, y1), (sx + dx_tilt, y1)]
        clipped = _clip_poly_x(raw, x0, x1)
        if len(clipped) >= 3:
            poly = patches.Polygon(
                clipped,
                closed=True,
                facecolor=color,
                edgecolor="none",
                zorder=zorder + 0.1,
            )
            ax.add_patch(poly)


def _draw_rt_icon(ax, cx, cy, size_x=0.70, aspect_y_over_x=1.42, zorder=6):
    """Draw crisp geometric triangle icon representing localized calibration (replaces RT symbol)."""
    h = size_x * aspect_y_over_x
    # Outer triangle
    verts = [
        (cx, cy + h * 0.56),
        (cx - size_x * 0.88, cy - h * 0.44),
        (cx + size_x * 0.88, cy - h * 0.44),
    ]
    tri = patches.Polygon(verts, closed=True, facecolor="#E8ECEF", edgecolor="#1A1A1A", linewidth=0.95, zorder=zorder)
    ax.add_patch(tri)

    # Three inner sector wedges mimicking the reference trifoil glyph
    cy_inner = cy - h * 0.09
    r_out_x = size_x * 0.44
    r_out_y = r_out_x * aspect_y_over_x
    r_in_x = size_x * 0.14
    r_in_y = r_in_x * aspect_y_over_x
    for ang_deg in (90, 210, 330):
        t = np.linspace(np.deg2rad(ang_deg - 28), np.deg2rad(ang_deg + 28), 14)
        outer_pts = [(cx + r_out_x * np.cos(a), cy_inner + r_out_y * np.sin(a)) for a in t]
        inner_pts = [(cx + r_in_x * np.cos(a), cy_inner + r_in_y * np.sin(a)) for a in t[::-1]]
        wedge = patches.Polygon(outer_pts + inner_pts, closed=True, facecolor="#1A1A1A", edgecolor="none", zorder=zorder + 0.1)
        ax.add_patch(wedge)
    dot = patches.Ellipse((cx, cy_inner), width=r_in_x * 1.45, height=r_in_y * 1.45,
                          facecolor="#1A1A1A", edgecolor="none", zorder=zorder + 0.2)
    ax.add_patch(dot)


def _draw_rfa_icon(ax, cx, cy, size_x=0.64, aspect_y_over_x=1.42, zorder=6):
    """Draw crisp 8-point starburst icon representing pulse reset (replaces RFA symbol)."""
    n_pts = 16
    angles = np.linspace(0, 2 * np.pi, n_pts, endpoint=False) + np.pi / 16.0
    radii = np.array([1.0 if i % 2 == 0 else 0.42 for i in range(n_pts)])
    # Slight organic jitter for crisp starburst character
    pts = [
        (cx + size_x * r * np.cos(a), cy + size_x * aspect_y_over_x * r * np.sin(a))
        for a, r in zip(angles, radii)
    ]
    star = patches.Polygon(pts, closed=True, facecolor="#4A4A4A", edgecolor="#1A1A1A", linewidth=0.85, zorder=zorder)
    ax.add_patch(star)


def main():
    colors = _resolve_colors()

    # Match final cropped aspect ratio closely to reference 2299 x 1303 (1.7644)
    fig = plt.figure(figsize=(11.50, 6.85), facecolor="#FFFFFF")
    ax = fig.add_axes([0.128, 0.128, 0.838, 0.746], facecolor="#FFFFFF")

    # 25 rows ordered from top (y=24) to bottom (y=0)
    # Segments: (x0, x1, kind) where kind in {'SD', 'TS', 'PR', 'CR', 'PD', 'PR_NE', 'CR_NE', 'PD_NE'}
    # Events: (x, kind) where kind in {'X', 'RT', 'RFA'}
    rows = [
        # DL5 BF (3)
        ("模块A", [(0, 8, "SD"), (8, 14, "TS"), (14, 32, "PR"), (32, 36, "PD")], [(31.3, "X")]),
        ("模块B", [(0, 4, "SD")], [(3.3, "X")]),
        ("模块C", [(0, 4, "SD")], [(3.3, "X")]),
        # DL5 (3)
        ("节点D*", [(0, 48, "SD")], [(47.2, "X")]),
        ("节点D", [(0, 4, "SD")], [(3.3, "X")]),
        ("节点D", [(0, 4, "SD")], [(3.3, "X")]),
        # DL4 BF (3)
        ("模块E", [(0, 14, "SD")], [(13.3, "X")]),
        ("节点D", [(0, 8, "SD")], [(7.3, "X")]),
        ("模块C", [(0, 16, "SD"), (16, 34, "TS")], [(33.3, "X")]),
        # DL4 (3)
        ("模块F", [(0, 8, "SD"), (8, 16, "TS"), (16, 24, "PR"), (24, 30, "TS"), (30, 36, "PD")], [(29.3, "X")]),
        ("节点D", [(0, 24, "SD"), (24, 30, "PD"), (30, 53.6, "PR_NE"), (53.6, 56.4, "PD"),
                   (56.4, 81.6, "PR_NE"), (81.6, 84.0, "PD")], [(29.1, "RT"), (57.3, "RT"), (83.2, "X")]),
        ("模块G", [(0, 14, "SD")], [(13.3, "X")]),
        # DL3 BF (3)
        ("节点D*", [(0, 6, "SD"), (6, 14, "PD")], [(13.3, "X")]),
        ("模块C", [(0, 10, "SD")], [(9.1, "X")]),
        ("复合H", [(0, 8, "SD"), (8, 31.0, "PR"), (31.0, 89.2, "CR_NE"), (89.2, 94.3, "PD_NE")],
         [(30.2, "RFA"), (88.2, "X")]),
        # DL3 (3)
        ("模块I", [(0, 6, "SD"), (6, 8, "PD")], [(7.3, "X")]),
        ("节点D", [(0, 8, "SD"), (8, 18, "PD")], [(7.4, "X")]),
        ("节点D", [(0, 6, "SD"), (6, 10, "PD")], [(9.3, "X")]),
        # DL2 (4)
        ("节点D", [(0, 6, "SD")], [(5.3, "X")]),
        ("节点J", [(0, 8, "SD")], [(7.3, "X")]),
        ("节点K", [(0, 8, "SD")], [(7.3, "X")]),
        ("节点L", [(0, 8, "SD")], [(7.3, "X")]),
        # DL1 (3)
        ("模块M", [(0, 8, "SD")], [(7.3, "X")]),
        ("节点D", [(0, 8, "SD")], [(7.3, "X")]),
        ("模块A", [(0, 18, "SD"), (18, 20, "PD")], [(19.2, "X")]),
    ]

    # Groups: (label, top_idx, bottom_idx) in 0-based top-to-bottom row indices
    groups = [
        ("5档\n复合", 0, 2),
        ("5档", 3, 5),
        ("4档\n复合", 6, 8),
        ("4档", 9, 11),
        ("3档\n复合", 12, 14),
        ("3档", 15, 17),
        ("2档", 18, 21),
        ("1档", 22, 24),
    ]

    n_rows = len(rows)
    bar_h = 0.655
    x_max = 95.5
    y_min = -0.70
    y_max = 25.05

    ax.set_xlim(0, x_max)
    ax.set_ylim(y_min, y_max)

    # Calculate visual aspect ratio (height_in_per_unit / width_in_per_unit) for isotropic icons/stripes
    fig_w, fig_h = fig.get_size_inches()
    pos = ax.get_position()
    ax_w_in = pos.width * fig_w
    ax_h_in = pos.height * fig_h
    x_in_per_u = ax_w_in / x_max
    y_in_per_u = ax_h_in / (y_max - y_min)
    # 1 data unit in x equals (x_in_per_u / y_in_per_u) data units in y
    aspect_y_over_x = x_in_per_u / y_in_per_u  # ~0.53

    # Vertical gridlines (shortened neatly above legend region with bottom stubs, matching reference)
    grid_specs = [
        (8, None),
        (16, None),
        (24, None),
        (32, None),
        (40, 6.2),   # stops above SD/CR legend
        (48, 6.2),
        (56, 7.6),   # stops above Events legend
        (64, 7.6),
        (72, 7.6),
        (80, 7.6),
        (88, None),  # tick 112
    ]
    for gx, stop_y in grid_specs:
        if stop_y is None:
            ax.plot([gx, gx], [y_min, 24.75], color=colors["grid"], linewidth=1.8, zorder=0.5, solid_capstyle="butt")
        else:
            ax.plot([gx, gx], [stop_y, 24.75], color=colors["grid"], linewidth=1.8, zorder=0.5, solid_capstyle="butt")
            ax.plot([gx, gx], [y_min, 0.28], color=colors["grid"], linewidth=1.8, zorder=0.5, solid_capstyle="butt")

    # Milestone vertical bars (6, 12, 18 months)
    milestones = [
        (27.95, "6 个月", None),
        (52.60, "12 个月", 7.6),
        (77.95, "18 个月", None),
    ]
    for mx, mlabel, stop_y in milestones:
        if stop_y is None:
            ax.plot([mx, mx], [y_min, 25.45], color=colors["milestone"], linewidth=2.6, zorder=1.0, solid_capstyle="butt", clip_on=False)
        else:
            ax.plot([mx, mx], [stop_y, 25.45], color=colors["milestone"], linewidth=2.6, zorder=1.0, solid_capstyle="butt", clip_on=False)
            ax.plot([mx, mx], [y_min, 0.28], color=colors["milestone"], linewidth=2.6, zorder=1.0, solid_capstyle="butt")
        ax.text(mx, 25.95, mlabel, ha="center", va="bottom", fontsize=10.5, color=colors["text"], clip_on=False)

    # Phase 1 header at top left of chart
    ax.text(-0.2, 25.95, "第一阶段", ha="left", va="bottom", fontsize=10.5, color=colors["text"], clip_on=False)

    # Panel label 'a' top-left
    fig.text(0.036, 0.916, "a", fontsize=13.5, fontweight="bold", color=colors["text"], ha="left", va="top")

    # Draw horizontal bars and events
    for idx, (label, segs, events) in enumerate(rows):
        yc = n_rows - 1 - idx
        for x0, x1, kind in segs:
            if kind in ("SD", "TS", "PR", "CR", "PD"):
                rect = patches.Rectangle(
                    (x0, yc - bar_h / 2.0),
                    x1 - x0,
                    bar_h,
                    facecolor=colors[kind],
                    edgecolor="none",
                    zorder=2.5,
                )
                ax.add_patch(rect)
            elif kind == "PR_NE":
                _draw_striped_rect(ax, x0, x1, yc, bar_h, colors["PR"], stripe_w_x=0.80, slope=aspect_y_over_x, zorder=2.5)
            elif kind == "CR_NE":
                _draw_striped_rect(ax, x0, x1, yc, bar_h, colors["CR"], stripe_w_x=0.80, slope=aspect_y_over_x, zorder=2.5)
            elif kind == "PD_NE":
                _draw_striped_rect(ax, x0, x1, yc, bar_h, colors["PD"], stripe_w_x=0.80, slope=aspect_y_over_x, zorder=2.5)

        for ex, ekind in events:
            if ekind == "X":
                ax.text(ex, yc - 0.02, "X", ha="center", va="center", fontsize=9.8, color="#111111",
                        fontweight="normal", zorder=5.5)
            elif ekind == "RT":
                _draw_rt_icon(ax, ex, yc - 0.02, size_x=0.78, aspect_y_over_x=aspect_y_over_x, zorder=6.0)
            elif ekind == "RFA":
                _draw_rfa_icon(ax, ex, yc - 0.02, size_x=0.70, aspect_y_over_x=aspect_y_over_x, zorder=6.0)

        # Row label on left
        ax.text(-0.85, yc, label, ha="right", va="center", fontsize=9.6, color=colors["text"], clip_on=False)

    # Group square brackets and tier labels on left
    bracket_x_right = -5.75
    bracket_x_left = -6.55
    for glabel, r_top, r_bot in groups:
        y_top = (n_rows - 1 - r_top) + 0.38
        y_bot = (n_rows - 1 - r_bot) - 0.38
        y_mid = (y_top + y_bot) / 2.0
        ax.plot(
            [bracket_x_right, bracket_x_left, bracket_x_left, bracket_x_right],
            [y_top, y_top, y_bot, y_bot],
            color=colors["bracket"],
            linewidth=1.6,
            clip_on=False,
            solid_capstyle="butt",
        )
        ax.text(
            bracket_x_left - 0.85,
            y_mid,
            glabel,
            ha="right",
            va="center",
            fontsize=9.6,
            linespacing=1.18,
            color=colors["text"],
            clip_on=False,
        )

    # Double vertical axis-break lines (dark slate blue-gray), drawn above bars
    break_pairs = [(85.55, 86.18), (91.15, 91.78)]
    for bx1, bx2 in break_pairs:
        # Thin white gap between double bars so lines read cleanly across stripes
        gap = patches.Rectangle((bx1, y_min - 0.25), bx2 - bx1, (25.55 - (y_min - 0.25)),
                                facecolor="#FFFFFF", edgecolor="none", zorder=7.0, clip_on=False)
        ax.add_patch(gap)
        ax.plot([bx1, bx1], [y_min - 0.25, 25.55], color=colors["break_line"], linewidth=1.9, zorder=7.5, clip_on=False)
        ax.plot([bx2, bx2], [y_min - 0.25, 25.55], color=colors["break_line"], linewidth=1.9, zorder=7.5, clip_on=False)

    # Axes spines & ticks
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(0.85)

    ax.set_yticks([])
    xticks = [0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 93.8]
    xtick_labels = ["0", "8", "16", "24", "32", "40", "48", "56", "64", "72", "80", "112", "135"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xtick_labels, fontsize=9.8, color=colors["text"])
    ax.tick_params(axis="x", which="both", length=0, pad=6)
    ax.set_xlabel("运行观测时长 (周)", fontsize=10.5, labelpad=8, color=colors["text"])

    # --- In-plot Legend (response states, bottom center; generously spaced for Chinese labels) ---
    leg_sw_w = 1.25
    leg_sw_h = 0.62
    leg_col1_x = 29.4
    leg_col2_x = 39.2
    leg_ys = [4.50, 3.25, 2.00]

    left_items = [("CR", "完全达标"), ("SD", "稳态维持"), ("PD", "性能退化")]
    for (k, txt), ly in zip(left_items, leg_ys):
        rect = patches.Rectangle((leg_col1_x, ly - leg_sw_h / 2.0), leg_sw_w, leg_sw_h,
                                 facecolor=colors[k], edgecolor="none", zorder=4.0)
        ax.add_patch(rect)
        ax.text(leg_col1_x + leg_sw_w + 0.65, ly, txt, ha="left", va="center", fontsize=9.6, color=colors["text"], zorder=4.0)

    right_items = [("PR", "部分达标"), ("TS", "偏差收敛"), ("PD_NE", "待评估 (干预后)")]
    for (k, txt), ly in zip(right_items, leg_ys):
        if k == "PD_NE":
            _draw_striped_rect(ax, leg_col2_x, leg_col2_x + leg_sw_w, ly, leg_sw_h, colors["PD"],
                               stripe_w_x=0.30, slope=aspect_y_over_x, zorder=4.0)
            border = patches.Rectangle((leg_col2_x, ly - leg_sw_h / 2.0), leg_sw_w, leg_sw_h,
                                       facecolor="none", edgecolor=colors["PD"], linewidth=0.6, zorder=4.2)
            ax.add_patch(border)
        else:
            rect = patches.Rectangle((leg_col2_x, ly - leg_sw_h / 2.0), leg_sw_w, leg_sw_h,
                                     facecolor=colors[k], edgecolor="none", zorder=4.0)
            ax.add_patch(rect)
        ax.text(leg_col2_x + leg_sw_w + 0.65, ly, txt, ha="left", va="center", fontsize=9.6, color=colors["text"], zorder=4.0)

    # --- In-plot Legend (Events, bottom right) ---
    ev_x = 57.5
    ax.text(ev_x - 0.5, 6.35, "关键事件", ha="left", va="center", fontsize=10.1, fontweight="normal", color=colors["text"], zorder=4.0)
    ev_ys = [5.15, 3.95, 2.75]
    ax.text(ev_x, ev_ys[0], "X", ha="center", va="center", fontsize=9.8, color="#111111", zorder=4.5)
    ax.text(ev_x + 1.5, ev_ys[0], "状态失稳越限", ha="left", va="center", fontsize=9.6, color=colors["text"], zorder=4.5)

    _draw_rt_icon(ax, ev_x, ev_ys[1], size_x=0.78, aspect_y_over_x=aspect_y_over_x, zorder=4.5)
    ax.text(ev_x + 1.5, ev_ys[1], "局部校正", ha="left", va="center", fontsize=9.6, color=colors["text"], zorder=4.5)

    _draw_rfa_icon(ax, ev_x, ev_ys[2], size_x=0.70, aspect_y_over_x=aspect_y_over_x, zorder=4.5)
    ax.text(ev_x + 1.5, ev_ys[2], "脉冲重置", ha="left", va="center", fontsize=9.6, color=colors["text"], zorder=4.5)

    # Keep outer framing padding faithful to the original image
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
