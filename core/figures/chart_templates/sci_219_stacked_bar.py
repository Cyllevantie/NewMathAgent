import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle, Ellipse, Polygon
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


def _hex_blend(c1: str, c2: str, t: float) -> str:
    """Blend two hex colors by factor t in [0, 1]."""
    c1 = c1.lstrip("#")
    c2 = c2.lstrip("#")
    r1, g1, b1 = int(c1[0:2], 16), int(c1[2:4], 16), int(c1[4:6], 16)
    r2, g2, b2 = int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16)
    r = int(round(r1 + (r2 - r1) * t))
    g = int(round(g1 + (g2 - g1) * t))
    b = int(round(b1 + (b2 - b1) * t))
    return f"#{r:02X}{g:02X}{b:02X}"


def _resolve_colors():
    """Return exact reference palette by default, or theme-recolored palette when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        c_bar = pal[0]
        c_flow_low = pal[1]
        c_flow_high = pal[2]
        c_row_hi = _hex_blend("#FFFFFF", pal[0], 0.16)
        c_badge = pal[3]
        c_cluster = pal[4] if len(pal) > 4 else pal[2]
        c_shell_edge = _hex_blend("#333333", pal[1], 0.35)
        c_shell_fill = _hex_blend("#FFFFFF", pal[3], 0.28)
        c_shell_inner = _hex_blend("#FFFFFF", pal[0], 0.12)
        c_shell_wave = _hex_blend("#FFFFFF", pal[2], 0.45)
        c_link = _hex_blend("#222222", pal[1], 0.20)
        return {
            "bar": c_bar,
            "dot_on": c_bar,
            "dot_off": "#DCDCDC",
            "link": c_link,
            "row_hi": c_row_hi,
            "row_alt": "#F4F4F4",
            "flow_low": c_flow_low,
            "flow_high": c_flow_high,
            "badge": c_badge,
            "cluster": c_cluster,
            "shell_edge": c_shell_edge,
            "shell_fill": c_shell_fill,
            "shell_inner": c_shell_inner,
            "shell_wave": c_shell_wave,
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        to_hex = lambda v: matplotlib.colors.to_hex(cmap(v))
        c_bar = to_hex(0.62)
        c_flow_low = to_hex(0.38)
        c_flow_high = to_hex(0.14)
        c_badge = to_hex(0.76)
        c_cluster = to_hex(0.90)
        return {
            "bar": c_bar,
            "dot_on": c_bar,
            "dot_off": "#DCDCDC",
            "link": "#2F3136",
            "row_hi": _hex_blend("#FFFFFF", c_bar, 0.16),
            "row_alt": "#F4F4F4",
            "flow_low": c_flow_low,
            "flow_high": c_flow_high,
            "badge": c_badge,
            "cluster": c_cluster,
            "shell_edge": "#4A5158",
            "shell_fill": _hex_blend("#FFFFFF", c_flow_low, 0.25),
            "shell_inner": _hex_blend("#FFFFFF", c_bar, 0.10),
            "shell_wave": _hex_blend("#FFFFFF", c_flow_high, 0.35),
        }

    # Exact reference palette
    return {
        "bar": "#2BA7DC",
        "dot_on": "#2BA7DC",
        "dot_off": "#E0E0E0",
        "link": "#38383A",
        "row_hi": "#DDEEF9",
        "row_alt": "#F5F5F5",
        "flow_low": "#0E65A8",
        "flow_high": "#023B74",
        "badge": "#00A896",
        "cluster": "#6B2D8A",
        "shell_edge": "#5A585C",
        "shell_fill": "#E8EDF2",
        "shell_inner": "#F7F9FB",
        "shell_wave": "#B6C6D6",
    }


def _bezier_band(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, facecolor, edgecolor="none", lw=0.0, zorder=2):
    """Draw a smooth cubic Bezier alluvial band between two vertical segments."""
    cx = 0.50 * (x0 + x1)
    verts = [
        (x0, y0_bot),
        (cx, y0_bot),
        (cx, y1_bot),
        (x1, y1_bot),
        (x1, y1_top),
        (cx, y1_top),
        (cx, y0_top),
        (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    path = MplPath(verts, codes)
    patch = mpatches.PathPatch(path, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=zorder)
    ax.add_patch(patch)


def _draw_cluster(ax, cx, cy, r_main, color, edge_color="#2A1F33", zorder=7):
    """Draw a compact geometric node cluster rosette."""
    offsets = [
        (0.0, 0.0, 0.52),
        (-0.46, 0.28, 0.36),
        (0.45, 0.24, 0.35),
        (-0.36, -0.38, 0.36),
        (0.38, -0.36, 0.34),
        (0.02, 0.50, 0.32),
        (0.04, -0.52, 0.30),
        (-0.56, -0.05, 0.28),
        (0.56, -0.06, 0.27),
    ]
    for dx, dy, rf in offsets:
        c = Ellipse(
            (cx + dx * r_main, cy + dy * r_main),
            width=2 * rf * r_main * 1.15,
            height=2 * rf * r_main * 0.90,
            facecolor=color,
            edgecolor=edge_color,
            linewidth=0.35,
            zorder=zorder,
        )
        ax.add_patch(c)


def _draw_container_icon(ax, cx, cy, w, h, colors, has_cluster=False):
    """Draw a clean domain-agnostic system container/reservoir schematic icon."""
    # Upper dual intake channels
    for sign in (-1, 1):
        xs = np.array([
            cx + sign * 0.36 * w,
            cx + sign * 0.38 * w,
            cx + sign * 0.35 * w,
            cx + sign * 0.44 * w,
            cx + sign * 0.47 * w,
            cx + sign * 0.45 * w,
        ])
        ys = np.array([
            cy + 0.16 * h,
            cy + 0.38 * h,
            cy + 0.52 * h,
            cy + 0.52 * h,
            cy + 0.38 * h,
            cy + 0.10 * h,
        ])
        poly = Polygon(
            np.column_stack([xs, ys]),
            closed=True,
            facecolor=colors["shell_fill"],
            edgecolor=colors["shell_edge"],
            linewidth=0.9,
            zorder=4,
        )
        ax.add_patch(poly)

    # Lower outlet conduit
    outlet = Polygon(
        [
            (cx - 0.11 * w, cy - 0.24 * h),
            (cx + 0.11 * w, cy - 0.24 * h),
            (cx + 0.08 * w, cy - 0.46 * h),
            (cx - 0.08 * w, cy - 0.46 * h),
        ],
        closed=True,
        facecolor=colors["shell_fill"],
        edgecolor=colors["shell_edge"],
        linewidth=0.9,
        zorder=4,
    )
    ax.add_patch(outlet)

    # Main outer chamber
    outer = FancyBboxPatch(
        (cx - 0.42 * w, cy - 0.26 * h),
        0.84 * w,
        0.54 * h,
        boxstyle="round,pad=0.01,rounding_size=0.032",
        facecolor=colors["shell_fill"],
        edgecolor=colors["shell_edge"],
        linewidth=1.1,
        zorder=5,
    )
    ax.add_patch(outer)

    # Inner cavity chamber
    inner = FancyBboxPatch(
        (cx - 0.31 * w, cy - 0.19 * h),
        0.62 * w,
        0.40 * h,
        boxstyle="round,pad=0.008,rounding_size=0.024",
        facecolor=colors["shell_inner"],
        edgecolor=colors["shell_edge"],
        linewidth=0.65,
        zorder=6,
    )
    ax.add_patch(inner)

    # Subtle internal horizontal contour lines (flow strata)
    for k, yf in enumerate((-0.09, -0.02, 0.05, 0.12)):
        tx = np.linspace(cx - 0.24 * w, cx + 0.24 * w, 30)
        amp = 0.018 * h * (1.0 - 0.15 * abs(k - 1.5))
        ty = cy + yf * h + amp * np.sin((tx - cx) / (0.24 * w) * np.pi + 0.6 * k)
        ax.plot(tx, ty, color=colors["shell_wave"], linewidth=1.1, solid_capstyle="round", zorder=6.5)

    if has_cluster:
        _draw_cluster(
            ax,
            cx - 0.14 * w,
            cy + 0.17 * h,
            r_main=0.030,
            color=colors["cluster"],
            edge_color=_hex_blend(colors["cluster"], "#000000", 0.35),
            zorder=8,
        )


def _draw_badge_icon(ax, cx, cy, w, h, colors):
    """Draw the floating state-transition badge icon between left and right reservoirs."""
    capsule = Ellipse(
        (cx, cy),
        width=w,
        height=h,
        facecolor=colors["badge"],
        edgecolor=_hex_blend(colors["badge"], "#000000", 0.25),
        linewidth=0.8,
        zorder=6,
    )
    ax.add_patch(capsule)
    _draw_cluster(
        ax,
        cx + 0.02 * w,
        cy + 0.02 * h,
        r_main=0.024,
        color=colors["cluster"],
        edge_color=_hex_blend(colors["cluster"], "#000000", 0.35),
        zorder=7,
    )


def main():
    colors = _resolve_colors()

    # Exact dataset from reference figure (16 intersections, 5 series)
    # Row order (bottom -> top): S01(0), S02(1), S05(2), S06(3), S07(4)
    series_ids = ["S01", "S02", "S05", "S06", "S07"]
    series_labels = [
        "基准参考状态",
        "节点迁移状态",
        "远端扩散状态",
        "远端扩散状态",
        "节点迁移状态",
    ]
    counts = [11244, 1117, 930, 600, 590, 490, 268, 171, 75, 49, 16, 8, 6, 5, 2, 2]
    intersections = [
        [0, 1, 2, 3, 4],  # 11,244
        [0, 1],           # 1,117
        [0],              # 930
        [3],              # 600
        [0, 2],           # 590
        [0, 4],           # 490
        [0, 1, 2],        # 268
        [0, 1, 3, 4],     # 171
        [0, 1, 2, 4],     # 75
        [0, 1, 2, 3],     # 49
        [0, 1, 3],        # 16
        [0, 2, 3, 4],     # 8
        [0, 2, 4],        # 6
        [0, 1, 4],        # 5
        [0, 3, 4],        # 2
        [0, 2, 3],        # 2
    ]

    fig = plt.figure(figsize=(9.33, 6.68), facecolor="#FFFFFF")

    # Panel label 'e'
    fig.text(0.036, 0.935, "e", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center")

    # Axes geometry matched to reference aspect ratio (1.397)
    x_left = 0.165
    ax_w = 0.542
    ax_bar = fig.add_axes([x_left, 0.308, ax_w, 0.578])
    ax_mat = fig.add_axes([x_left, 0.062, ax_w, 0.232])

    x_idx = np.arange(len(counts), dtype=float)
    xlim = (-0.90, 15.75)

    # --- Top Bar Chart ---
    ax_bar.bar(
        x_idx,
        counts,
        width=0.60,
        color=colors["bar"],
        edgecolor="#111111",
        linewidth=0.85,
        zorder=3,
    )

    for xi, val in zip(x_idx, counts):
        label_str = f"{val:,}"
        # Slightly smaller font for 4+ digit counts on dense bars so no horizontal crowding
        if val == 11244:
            fs, dy = 8.4, 240
        elif val >= 1000:
            fs, dy = 8.2, 240
        else:
            fs, dy = 8.2, 220
        # Slight vertical breathing room for 1,117 vs 930
        if val == 1117:
            dy = 480
        ax_bar.text(
            xi + (0.06 if val == 11244 else 0.0),
            val + dy,
            label_str,
            ha="center",
            va="bottom",
            fontsize=fs,
            color="#111111",
            zorder=5,
        )

    ax_bar.set_xlim(*xlim)
    ax_bar.set_ylim(0, 12950)
    ax_bar.set_xticks([])
    ax_bar.set_yticks([0, 4000, 8000, 12000])
    ax_bar.set_yticklabels(["0", "4,000", "8,000", "12,000"], fontsize=11.5, color="#111111")
    ax_bar.set_ylabel("共享特征事件数量", fontsize=13.5, color="#111111", labelpad=10)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.5)
    ax_bar.spines["bottom"].set_linewidth(1.5)
    ax_bar.spines["left"].set_color("#111111")
    ax_bar.spines["bottom"].set_color("#111111")
    ax_bar.tick_params(axis="y", direction="out", length=4.5, width=1.4, color="#111111", pad=6)
    ax_bar.set_facecolor("#FFFFFF")

    # --- Bottom UpSet Matrix ---
    ax_mat.set_xlim(*xlim)
    ax_mat.set_ylim(-0.52, 4.52)
    ax_mat.set_facecolor("#FFFFFF")

    for r in range(5):
        if r == 0:
            bg = colors["row_hi"]
        elif r in (2, 4):
            bg = colors["row_alt"]
        else:
            bg = "#FFFFFF"
        rect = mpatches.Rectangle(
            (xlim[0], r - 0.50),
            xlim[1] - xlim[0],
            1.0,
            facecolor=bg,
            edgecolor="none",
            zorder=0,
        )
        ax_mat.add_patch(rect)

    # Inactive dots, connecting lines, and active dots
    for xi, active_rows in enumerate(intersections):
        # Connecting stem line runs cleanly above inactive dots and under active dots
        if len(active_rows) > 1:
            ax_mat.plot(
                [xi, xi],
                [min(active_rows), max(active_rows)],
                color=colors["link"],
                linewidth=1.85,
                solid_capstyle="round",
                zorder=2.5,
            )
        active_set = set(active_rows)
        for r in range(5):
            if r in active_set:
                ax_mat.scatter(
                    [xi],
                    [r],
                    s=36,
                    facecolor=colors["dot_on"],
                    edgecolor="#111111",
                    linewidths=1.05,
                    zorder=4,
                )
            else:
                ax_mat.scatter(
                    [xi],
                    [r],
                    s=14,
                    facecolor=colors["dot_off"],
                    edgecolor="none",
                    zorder=1,
                )

    ax_mat.set_xticks([])
    ax_mat.set_yticks(range(5))
    ax_mat.set_yticklabels(series_ids, fontsize=12.0, color="#111111")
    ax_mat.tick_params(axis="y", length=0, pad=10)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)

    # Right-side series description labels
    for r, desc in enumerate(series_labels):
        ax_mat.text(
            xlim[1] + 0.42,
            r,
            desc,
            ha="left",
            va="center",
            fontsize=12.0,
            color="#111111",
            clip_on=False,
        )

    # --- Upper-Right Inset Alluvial Flow Diagram ---
    ax_flow = fig.add_axes([0.488, 0.345, 0.422, 0.560])
    ax_flow.set_xlim(0.0, 1.0)
    ax_flow.set_ylim(0.0, 1.0)
    ax_flow.axis("off")

    # Right stacked bar geometry (0 to ~11,600 units)
    x_r0, x_r1 = 0.555, 0.708
    y_r0 = 0.175
    scale_r = 0.455 / 10000.0  # 10,000 units = 0.455 axes units
    val_low = 5180.0
    val_high = 6420.0
    y_r_mid = y_r0 + val_low * scale_r
    y_r1 = y_r0 + (val_low + val_high) * scale_r
    y_r5k = y_r0 + 5000.0 * scale_r
    y_r10k = y_r0 + 10000.0 * scale_r

    # Left stacked bar geometry (visually amplified baseline bar labeled 0..200)
    x_l0, x_l1 = 0.095, 0.175
    y_l0 = 0.415
    h_l = 0.058
    y_l_mid = y_l0 + 0.69 * h_l
    y_l1 = y_l0 + h_l

    # Smooth alluvial ribbons
    _bezier_band(ax_flow, x_l1, y_l0, y_l_mid, x_r0, y_r0, y_r_mid, facecolor=colors["flow_low"], zorder=2)
    _bezier_band(ax_flow, x_l1, y_l_mid, y_l1, x_r0, y_r_mid, y_r1, facecolor=colors["flow_high"], zorder=2)

    # Solid vertical endpoint bars
    ax_flow.add_patch(
        mpatches.Rectangle((x_l0, y_l0), x_l1 - x_l0, y_l_mid - y_l0, facecolor=colors["flow_low"], edgecolor="none", zorder=3)
    )
    ax_flow.add_patch(
        mpatches.Rectangle((x_l0, y_l_mid), x_l1 - x_l0, y_l1 - y_l_mid, facecolor=colors["flow_high"], edgecolor="none", zorder=3)
    )
    ax_flow.add_patch(
        mpatches.Rectangle((x_r0, y_r0), x_r1 - x_r0, y_r_mid - y_r0, facecolor=colors["flow_low"], edgecolor="none", zorder=3)
    )
    ax_flow.add_patch(
        mpatches.Rectangle((x_r0, y_r_mid), x_r1 - x_r0, y_r1 - y_r_mid, facecolor=colors["flow_high"], edgecolor="none", zorder=3)
    )

    # Left ticks & labels (0, 200)
    for y_t, txt in ((y_l0, "0"), (y_l1, "200")):
        ax_flow.plot([x_l0 - 0.016, x_l0], [y_t, y_t], color="#B5B7BA", linewidth=1.2, zorder=4)
        ax_flow.text(x_l0 - 0.025, y_t, txt, ha="right", va="center", fontsize=11.0, color="#111111")

    # Right ticks & labels (0, 5,000, 10,000)
    for y_t, txt in ((y_r0, "0"), (y_r5k, "5,000"), (y_r10k, "10,000")):
        ax_flow.plot([x_r1, x_r1 + 0.018], [y_t, y_t], color="#111111", linewidth=1.2, zorder=4)
        ax_flow.text(x_r1 + 0.028, y_t, txt, ha="left", va="center", fontsize=11.0, color="#111111")

    # Ribbon labels (domain-agnostic component terms, normal weight for clean Microsoft YaHei rendering)
    ax_flow.text(0.605, 0.558, "模式 II", ha="center", va="center", fontsize=12.0, color="#FFFFFF", zorder=5)
    ax_flow.text(0.605, 0.288, "模式 I", ha="center", va="center", fontsize=12.0, color="#FFFFFF", zorder=5)

    # Condition labels below left and right bars
    ax_flow.text(0.115, 0.335, "基准参考\n状态", ha="center", va="center", fontsize=11.0, color="#111111", linespacing=1.18)
    ax_flow.text(0.632, 0.088, "节点迁移\n末端状态", ha="center", va="center", fontsize=11.0, color="#111111", linespacing=1.18)

    # Minimalist geometric state-container icons (abstract replacements for reference schematics)
    _draw_container_icon(ax_flow, cx=0.145, cy=0.602, w=0.148, h=0.205, colors=colors, has_cluster=False)
    _draw_badge_icon(ax_flow, cx=0.478, cy=0.775, w=0.052, h=0.088, colors=colors)
    _draw_container_icon(ax_flow, cx=0.642, cy=0.840, w=0.148, h=0.205, colors=colors, has_cluster=True)

    # Output saving
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
