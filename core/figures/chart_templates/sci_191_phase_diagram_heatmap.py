import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle
import matplotlib.patheffects as pe
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color configuration with clean theme recolor hooks
# ---------------------------------------------------------------------------
_USE_CUSTOM_PAL = bool(
    os.environ.get("NMA_FIG_PALETTE", "").strip()
    or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
)
_CUSTOM_CMAP_NAME = os.environ.get("NMA_FIG_CMAP", "").strip()

if _USE_CUSTOM_PAL:
    _PAL = get_palette("auto")
    COL_BLOCK = _PAL[0]
    COL_BLUE = _PAL[1]
    COL_RED = _PAL[2]
    COL_GREEN = _PAL[3]
    COL_BLUE_LIGHT = matplotlib.colors.to_hex(
        np.clip(np.array(matplotlib.colors.to_rgb(COL_BLUE)) * 0.45 + 0.55, 0, 1)
    )
    COL_RED_LIGHT = matplotlib.colors.to_hex(
        np.clip(np.array(matplotlib.colors.to_rgb(COL_RED)) * 0.45 + 0.55, 0, 1)
    )
    COL_GREEN_LIGHT = matplotlib.colors.to_hex(
        np.clip(np.array(matplotlib.colors.to_rgb(COL_GREEN)) * 0.45 + 0.55, 0, 1)
    )
else:
    COL_BLOCK = "#00AA79"
    COL_BLUE = "#0000FF"
    COL_RED = "#FF0000"
    COL_GREEN = "#008000"
    COL_BLUE_LIGHT = "#6E6EFF"
    COL_RED_LIGHT = "#FF6E6E"
    COL_GREEN_LIGHT = "#68B568"

if _CUSTOM_CMAP_NAME:
    CMAP_S = plt.get_cmap(_CUSTOM_CMAP_NAME)
    CMAP_W = plt.get_cmap(_CUSTOM_CMAP_NAME)
    _ef_vals = np.linspace(0.18, 0.90, 6)
    EF_COLORS = [CMAP_S(v) for v in _ef_vals]
else:
    CMAP_S = LinearSegmentedColormap.from_list(
        "s_bwr", ["#FF0000", "#FF8C8C", "#FFFFFF", "#8C8CFF", "#0000FF"], N=256
    )
    CMAP_W = LinearSegmentedColormap.from_list(
        "w_btlg",
        [
            "#1A63B0",
            "#1289B8",
            "#0DADBD",
            "#08C4B2",
            "#00CC80",
            "#00D92B",
            "#41E700",
            "#B2F200",
            "#FFD600",
        ],
        N=256,
    )
    EF_COLORS = ["#FF9B9B", "#FF7F7F", "#FF6363", "#FF4646", "#FF2424", "#E60000"]

# Panel b shading tints follow theme colors
SHADE_BLUE = COL_BLUE
SHADE_RED = COL_RED
SHADE_GREEN = COL_GREEN


# ---------------------------------------------------------------------------
# Geometry helpers for metamaterial blocks
# ---------------------------------------------------------------------------
def _draw_unit_cell_schematic(ax, x0, y0, scale=1.0):
    """Draw the deformed & ghosted undeformed unit cell inside panel a."""
    # Coordinates relative to bottom bar center (x0, y0)
    def T(pts):
        return [(x0 + px * scale, y0 + py * scale) for px, py in pts]

    # Single half-block (diamond-like tilted parallelogram / pentagon)
    def cell_polys(dx_mid=0.0, dy_top=0.0, squeeze=0.0):
        # Bottom fixed bar
        h_bar = 0.030
        w_bar = 0.200
        bot_bar = [(-w_bar / 2, 0.0), (w_bar / 2, 0.0), (w_bar / 2, h_bar), (-w_bar / 2, h_bar)]
        y_b = h_bar
        y_t = 0.565 - dy_top
        y_m = 0.5 * (y_b + y_t)
        h_neck = 0.018
        w_neck = 0.022
        # Lower block tilted from bottom neck to central neck (shifted by dx_mid)
        wb = 0.095 + squeeze * 0.02
        lower_neck = [
            (-w_neck / 2, y_b),
            (w_neck / 2, y_b),
            (w_neck / 2, y_b + h_neck),
            (-w_neck / 2, y_b + h_neck),
        ]
        # Asymmetric tilted thick block silhouette matching Nature Fig.1a
        ym_l = 0.5 * (y_b + h_neck + y_m - h_neck / 2)
        lower_blk = [
            (-w_neck / 2, y_b + h_neck),
            (w_neck / 2, y_b + h_neck),
            (dx_mid + wb * 0.72, ym_l - 0.050),
            (dx_mid + w_neck / 2, y_m - h_neck / 2),
            (dx_mid - w_neck / 2, y_m - h_neck / 2),
            (dx_mid - wb * 0.85, ym_l + 0.050),
        ]
        # Central hinge waist
        mid_neck = [
            (dx_mid - w_neck / 2, y_m - h_neck / 2),
            (dx_mid + w_neck / 2, y_m - h_neck / 2),
            (dx_mid + w_neck / 2, y_m + h_neck / 2),
            (dx_mid - w_neck / 2, y_m + h_neck / 2),
        ]
        ym_u = 0.5 * (y_m + h_neck / 2 + y_t - h_neck)
        upper_blk = [
            (dx_mid - w_neck / 2, y_m + h_neck / 2),
            (dx_mid + w_neck / 2, y_m + h_neck / 2),
            (dx_mid + wb * 0.72, ym_u + 0.050),
            (w_neck / 2, y_t - h_neck),
            (-w_neck / 2, y_t - h_neck),
            (dx_mid - wb * 0.85, ym_u - 0.050),
        ]
        upper_neck = [
            (-w_neck / 2, y_t - h_neck),
            (w_neck / 2, y_t - h_neck),
            (w_neck / 2, y_t),
            (-w_neck / 2, y_t),
        ]
        top_bar = [
            (-w_bar / 2, y_t),
            (w_bar / 2, y_t),
            (w_bar / 2, y_t + h_bar),
            (-w_bar / 2, y_t + h_bar),
        ]
        return [bot_bar, lower_neck, lower_blk, mid_neck, upper_blk, upper_neck, top_bar], (
            y_b,
            y_m,
            y_t,
            h_bar,
        )

    # Ghosted undeformed state (straight vertically, taller)
    g_polys, (_, _, y_t0, h_bar) = cell_polys(dx_mid=-0.032, dy_top=0.0, squeeze=0.0)
    for p in g_polys:
        ax.add_patch(
            Polygon(T(p), closed=True, facecolor=COL_BLOCK, edgecolor="#0E5A44", lw=0.4, alpha=0.22, zorder=2)
        )

    # Solid deformed state (buckled right, compressed downward by u)
    dy_u = 0.058
    dx_w = 0.044
    d_polys, (y_b, y_m, y_t1, h_bar) = cell_polys(dx_mid=dx_w, dy_top=dy_u, squeeze=1.0)
    for i, p in enumerate(d_polys):
        ec = "#064734" if i in (2, 4) else "none"
        ax.add_patch(
            Polygon(T(p), closed=True, facecolor=COL_BLOCK, edgecolor=ec, lw=0.55, zorder=3)
        )

    # Small dashed crease lines inside the deformed block to give geometric crispness
    c1 = T([(-0.011, y_b + 0.018), (dx_w + 0.011, y_m - 0.009)])
    c2 = T([(dx_w + 0.011, y_m + 0.009), (-0.011, y_t1 - 0.018)])
    for seg in (c1, c2):
        ax.plot([seg[0][0], seg[1][0]], [seg[0][1], seg[1][1]], color="#074F3A", lw=0.45, alpha=0.35, zorder=4)

    # F_cr downward arrow above top bar
    ax.annotate(
        "",
        xy=(x0, y0 + (y_t1 + h_bar + 0.008) * scale),
        xytext=(x0, y0 + (y_t0 + h_bar + 0.145) * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.42,head_width=0.22", lw=1.25, color="#111111"),
        zorder=6,
    )
    ax.text(
        x0 + 0.028 * scale,
        y0 + (y_t0 + h_bar + 0.095) * scale,
        r"$F_{\mathrm{cr}}$",
        fontsize=10.5,
        ha="left",
        va="center",
        color="#111111",
    )

    # u dimension bracket on left of top bar
    x_u = x0 - 0.145 * scale
    ax.plot([x_u - 0.015 * scale, x0 - 0.108 * scale], [y0 + (y_t0 + h_bar) * scale] * 2, color="#111111", lw=0.7)
    ax.plot([x_u - 0.015 * scale, x0 - 0.108 * scale], [y0 + (y_t1 + h_bar) * scale] * 2, color="#111111", lw=0.7)
    ax.annotate(
        "",
        xy=(x_u, y0 + (y_t1 + h_bar) * scale),
        xytext=(x_u, y0 + (y_t0 + h_bar + 0.062) * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.75, color="#111111"),
    )
    ax.annotate(
        "",
        xy=(x_u, y0 + (y_t0 + h_bar) * scale),
        xytext=(x_u, y0 + (y_t1 + h_bar - 0.062) * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.75, color="#111111"),
    )
    ax.text(
        x_u - 0.022 * scale,
        y0 + (0.5 * (y_t0 + y_t1) + h_bar) * scale,
        r"$u$",
        fontsize=9.5,
        ha="right",
        va="center",
        color="#111111",
    )

    # l dimension line on far left
    x_l = x0 - 0.242 * scale
    ax.plot([x_l - 0.015 * scale, x0 - 0.115 * scale], [y0 + y_b * scale] * 2, color="#111111", lw=0.7)
    ax.plot([x_l - 0.015 * scale, x0 - 0.115 * scale], [y0 + y_t1 * scale] * 2, color="#111111", lw=0.7)
    ax.annotate(
        "",
        xy=(x_l, y0 + y_t1 * scale),
        xytext=(x_l, y0 + y_b * scale),
        arrowprops=dict(arrowstyle="<|-|>,head_length=0.30,head_width=0.15", lw=0.8, color="#111111"),
    )
    ax.text(
        x_l - 0.018 * scale,
        y0 + 0.5 * (y_b + y_t1) * scale,
        r"$\ell$",
        fontsize=10.5,
        ha="right",
        va="center",
        color="#111111",
    )

    # W arrow pointing right at central hinge
    ax.annotate(
        "",
        xy=(x0 + (dx_w + 0.130) * scale, y0 + y_m * scale),
        xytext=(x0 + (dx_w + 0.012) * scale, y0 + y_m * scale),
        arrowprops=dict(arrowstyle="-|>,head_length=0.32,head_width=0.16", lw=0.95, color="#111111"),
        zorder=6,
    )
    ax.text(
        x0 + (dx_w + 0.088) * scale,
        y0 + (y_m + 0.048) * scale,
        r"$W$",
        fontsize=9.8,
        ha="center",
        va="bottom",
        color="#111111",
    )

    # t arrows at bottom hinge neck
    y_t_arr = y0 + (y_b + 0.011) * scale
    ax.annotate(
        "",
        xy=(x0 - 0.012 * scale, y_t_arr),
        xytext=(x0 - 0.078 * scale, y_t_arr),
        arrowprops=dict(arrowstyle="-|>,head_length=0.24,head_width=0.12", lw=0.75, color="#111111"),
    )
    ax.annotate(
        "",
        xy=(x0 + 0.012 * scale, y_t_arr),
        xytext=(x0 + 0.078 * scale, y_t_arr),
        arrowprops=dict(arrowstyle="-|>,head_length=0.24,head_width=0.12", lw=0.75, color="#111111"),
    )
    ax.text(
        x0 + 0.095 * scale,
        y_t_arr + 0.012 * scale,
        r"$t$",
        fontsize=9.5,
        ha="left",
        va="center",
        color="#111111",
    )


def _draw_self_contact_icon(ax, xc, y_bot, y_top, w=0.042):
    """Draw the green self-contacted unit cell schematic on the right of panel b."""
    h = y_top - y_bot
    bar_h = 0.058 * h
    bar_w = w * 0.88
    # Bottom bar
    ax.add_patch(
        Rectangle((xc - bar_w / 2, y_bot), bar_w, bar_h, facecolor=COL_BLOCK, edgecolor="#07513B", lw=0.3, zorder=8, clip_on=False)
    )
    # Top bar
    ax.add_patch(
        Rectangle((xc - bar_w / 2, y_top - bar_h), bar_w, bar_h, facecolor=COL_BLOCK, edgecolor="#07513B", lw=0.3, zorder=8, clip_on=False)
    )
    # Vertical necks
    nk_w = w * 0.16
    nk_h = 0.055 * h
    ax.add_patch(
        Rectangle((xc - nk_w / 2, y_bot + bar_h), nk_w, nk_h, facecolor=COL_BLOCK, edgecolor="none", zorder=8, clip_on=False)
    )
    ax.add_patch(
        Rectangle((xc - nk_w / 2, y_top - bar_h - nk_h), nk_w, nk_h, facecolor=COL_BLOCK, edgecolor="none", zorder=8, clip_on=False)
    )
    # Sleek C-shaped pressed blocks (flush seam, no distracting internal box edge)
    mid = 0.5 * (y_bot + y_top)
    blk_x = xc - bar_w * 0.18
    blk_w = w * 0.78
    yb0 = y_bot + bar_h + nk_h
    yt0 = y_top - bar_h - nk_h
    for (y0_p, y1_p) in [(yb0, mid - 0.008 * h), (mid + 0.008 * h, yt0)]:
        ax.add_patch(
            Rectangle((blk_x, y0_p), blk_w, y1_p - y0_p, facecolor=COL_BLOCK, edgecolor="none", zorder=8, clip_on=False)
        )
    # Subtle outer border around pressed pair
    ax.add_patch(
        Rectangle((blk_x, yb0), blk_w, yt0 - yb0, facecolor="none", edgecolor="#064A36", lw=0.45, zorder=9, clip_on=False)
    )
    # Inner contact lip on left
    ax.add_patch(
        Rectangle((xc - bar_w * 0.42, yb0 + 0.06 * h), bar_w * 0.24, (yt0 - yb0) - 0.12 * h,
                  facecolor=COL_BLOCK, edgecolor="#064A36", lw=0.35, zorder=8, clip_on=False)
    )
    # Thin horizontal white seam at mid
    ax.plot(
        [blk_x + 0.04 * blk_w, blk_x + 0.96 * blk_w],
        [mid, mid],
        color="#FFFFFF",
        lw=0.65,
        zorder=10,
        clip_on=False,
    )


def _draw_snapped_pair(ax, xc, y_bot, y_top, direction, cmap, norm, show_outline=True):
    """Draw a collapsed buckled metamaterial cell with continuous W-displacement colormap."""
    h = y_top - y_bot
    w_blk = 0.34
    shift = direction * 0.175
    gap = 0.028 * h
    bh = (h - gap) * 0.5

    # Vertical necks connecting to adjacent diamond nodes
    nk_w = 0.075
    ax.add_patch(
        Rectangle((xc - nk_w / 2, y_bot - 0.065 * h), nk_w, 0.095 * h, facecolor=COL_BLOCK, edgecolor="none", zorder=2)
    )
    ax.add_patch(
        Rectangle((xc - nk_w / 2, y_top - 0.030 * h), nk_w, 0.095 * h, facecolor=COL_BLOCK, edgecolor="none", zorder=2)
    )

    # Color gradient image clipped to each rectangular block
    nx = 40
    for idx_b, yb in enumerate((y_bot, y_bot + bh + gap)):
        x_left = xc + shift - w_blk / 2
        x_right = xc + shift + w_blk / 2
        if direction > 0:
            vals = np.linspace(0.0, 6.8, nx)[None, :]
        else:
            vals = np.linspace(-6.8, 0.0, nx)[None, :]
        vals2 = np.vstack([vals, vals])
        # Subtle outward tilt for snapped blocks (authentic C-buckled silhouette)
        tilt = (0.018 if idx_b == 0 else -0.018) * direction
        poly_pts = [
            (x_left, yb + (tilt if direction > 0 else -tilt)),
            (x_right, yb + (-tilt if direction > 0 else tilt)),
            (x_right, yb + bh + (-tilt if direction > 0 else tilt)),
            (x_left, yb + bh + (tilt if direction > 0 else -tilt)),
        ]
        clip_poly = Polygon(poly_pts, closed=True, facecolor="none", edgecolor="none")
        ax.add_patch(clip_poly)
        im = ax.imshow(
            vals2,
            extent=[x_left, x_right, yb - 0.03, yb + bh + 0.03],
            aspect="auto",
            cmap=cmap,
            norm=norm,
            origin="lower",
            zorder=4,
            interpolation="bilinear",
        )
        im.set_clip_path(clip_poly)
        ls = "--" if show_outline else "-"
        lw_b = 0.72 if show_outline else 0.50
        ax.add_patch(
            Polygon(poly_pts, closed=True, facecolor="none", edgecolor="#1A1A1A", lw=lw_b, linestyle=ls, zorder=5)
        )

    # Inner vertical connector hinge
    x_hinge = xc + shift + (-w_blk * 0.40 if direction > 0 else w_blk * 0.40)
    ax.plot([x_hinge, x_hinge], [y_bot + 0.06 * bh, y_top - 0.06 * bh], color="#111111", lw=0.45, alpha=0.55, zorder=5)


def _draw_diamond(ax, xc, yc, w=0.22, h=0.22):
    """Draw a green upright rotated-square (diamond) unit or node."""
    pts = [(xc, yc + h / 2), (xc + w / 2, yc), (xc, yc - h / 2), (xc - w / 2, yc)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=COL_BLOCK, edgecolor="#064A36", lw=0.4, zorder=3))


def _draw_rollers(ax, xc, yc, half_span=0.145, wall_w=0.125):
    """Draw symmetric roller bearings and hatched guide walls around an intermediate node."""
    r = 0.048
    for side in (-1, 1):
        # Two small roller circles stacked vertically
        cx = xc + side * (half_span + r * 0.92)
        for dy in (-0.055, 0.055):
            ax.add_patch(
                Circle((cx, yc + dy), r, facecolor="#E8ECEB", edgecolor="#111111", lw=0.65, zorder=5)
            )
            ax.add_patch(
                Circle((cx, yc + dy), r * 0.30, facecolor="#111111", edgecolor="none", zorder=6)
            )
        # Guide wall vertical line
        wx = cx + side * r * 1.02
        wy0, wy1 = yc - 0.14, yc + 0.14
        ax.plot([wx, wx], [wy0, wy1], color="#111111", lw=0.95, zorder=6)
        # Diagonal hatching strokes
        n_hatch = 6
        for k in range(n_hatch):
            yy = wy0 + (k + 0.3) * (wy1 - wy0) / n_hatch
            ax.plot(
                [wx, wx + side * wall_w],
                [yy, yy + 0.042 * (1 if side > 0 else -1)],
                color="#222222",
                lw=0.55,
                zorder=5,
            )


def _draw_chain_column(
    ax, xc, snapped_map, highlight_cell=None, label_text=None, label_mode="auto", show_rollers=False, show_ell=False
):
    """
    Draw one vertical chain of 6 collapsible cells + 5 intermediate node diamonds + top/bottom caps.
    snapped_map: dict {cell_idx (0=top..5=bottom): direction (+1 right, -1 left)}
    """
    y_cursor = 0.14
    cap_h = 0.072
    cap_w = 0.30
    node_h = 0.255
    node_w = 0.23
    cell_h_open = 0.465
    cell_h_snap = 0.245
    neck_gap = 0.022

    norm_w = Normalize(vmin=-7.0, vmax=7.0)

    # Bottom cap
    ax.add_patch(
        Rectangle((xc - cap_w / 2, y_cursor), cap_w, cap_h, facecolor=COL_BLOCK, edgecolor="#064A36", lw=0.45, zorder=3)
    )
    y_cursor += cap_h + neck_gap

    # Build from bottom (cell 5) up to top (cell 0)
    cell_centers = {}
    for c_idx in range(5, -1, -1):
        is_snap = c_idx in snapped_map
        ch = cell_h_snap if is_snap else cell_h_open
        yc = y_cursor + ch / 2
        cell_centers[c_idx] = yc

        if is_snap:
            direction = snapped_map[c_idx]
            _draw_snapped_pair(
                ax,
                xc,
                y_cursor,
                y_cursor + ch,
                direction,
                CMAP_W,
                norm_w,
                show_outline=(c_idx == highlight_cell),
            )
        else:
            _draw_diamond(ax, xc, yc, w=0.28, h=ch * 0.95)
            ax.add_patch(Rectangle((xc - 0.030, y_cursor - neck_gap), 0.060, neck_gap + 0.02, facecolor=COL_BLOCK, edgecolor="none", zorder=2))
            ax.add_patch(Rectangle((xc - 0.030, y_cursor + ch - 0.02), 0.060, neck_gap + 0.02, facecolor=COL_BLOCK, edgecolor="none", zorder=2))

        y_cursor += ch + neck_gap

        if c_idx > 0:
            yn = y_cursor + node_h / 2
            _draw_diamond(ax, xc, yn, w=node_w, h=node_h * 0.88)
            if show_rollers:
                _draw_rollers(ax, xc, yn)
            y_cursor += node_h + neck_gap

    # Top cap
    ax.add_patch(
        Rectangle((xc - cap_w / 2, y_cursor), cap_w, cap_h, facecolor=COL_BLOCK, edgecolor="#064A36", lw=0.45, zorder=3)
    )
    y_top = y_cursor + cap_h

    # Bracket for ell on first column (top cell)
    if show_ell:
        y_hi = y_top - cap_h
        y_lo = y_hi - cell_h_open - node_h * 0.50
        xb = xc - 0.48
        ax.plot([xb - 0.05, xc - 0.18], [y_hi, y_hi], color="#111111", lw=0.75)
        ax.plot([xb - 0.05, xc - 0.18], [y_lo, y_lo], color="#111111", lw=0.75)
        ax.annotate(
            "",
            xy=(xb, y_hi),
            xytext=(xb, y_lo),
            arrowprops=dict(arrowstyle="<|-|>,head_length=0.28,head_width=0.14", lw=0.8, color="#111111"),
        )
        ax.text(xb - 0.055, 0.5 * (y_hi + y_lo), r"$\ell$", fontsize=10.5, ha="right", va="center", color="#111111")

    # Annotation arrow W_k placed cleanly in open whitespace
    if highlight_cell is not None and label_text is not None:
        direction = snapped_map[highlight_cell]
        yc = cell_centers[highlight_cell]
        lbl_bbox = dict(boxstyle="square,pad=0.04", facecolor="#FFFFFF", edgecolor="none", alpha=0.88)
        if label_mode == "above_right":
            ax.annotate(
                "",
                xy=(xc + 0.02, yc + 0.04),
                xytext=(xc + 0.30, yc + 0.28),
                arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.82, color="#111111"),
                zorder=8,
            )
            ax.text(xc + 0.32, yc + 0.30, label_text, fontsize=9.6, ha="left", va="bottom", color="#111111", bbox=lbl_bbox, zorder=9)
        elif label_mode == "right_up":
            ax.annotate(
                "",
                xy=(xc + 0.02, yc + 0.02),
                xytext=(xc + 0.34, yc + 0.10),
                arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.82, color="#111111"),
                zorder=8,
            )
            ax.text(xc + 0.35, yc + 0.12, label_text, fontsize=9.6, ha="left", va="center", color="#111111", bbox=lbl_bbox, zorder=9)
        elif direction > 0:
            ax.annotate(
                "",
                xy=(xc - 0.02, yc),
                xytext=(xc - 0.31, yc),
                arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.82, color="#111111"),
                zorder=8,
            )
            ax.text(xc - 0.33, yc + 0.03, label_text, fontsize=9.6, ha="right", va="center", color="#111111", bbox=lbl_bbox, zorder=9)
        else:
            ax.annotate(
                "",
                xy=(xc + 0.02, yc),
                xytext=(xc + 0.31, yc),
                arrowprops=dict(arrowstyle="-|>,head_length=0.26,head_width=0.14", lw=0.82, color="#111111"),
                zorder=8,
            )
            ax.text(xc + 0.33, yc + 0.03, label_text, fontsize=9.6, ha="left", va="center", color="#111111", bbox=lbl_bbox, zorder=9)


# ---------------------------------------------------------------------------
# Main figure construction
# ---------------------------------------------------------------------------
def build_figure(out_png: Path) -> None:
    fig = plt.figure(figsize=(10.26, 6.0), facecolor="#FFFFFF")

    # Panel labels helper (placed neatly in figure coordinates)
    label_kw = dict(fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.008, 0.986, "a", **label_kw)
    fig.text(0.336, 0.986, "b", **label_kw)
    fig.text(0.635, 0.986, "c", **label_kw)
    fig.text(0.008, 0.492, "d", **label_kw)
    fig.text(0.336, 0.492, "e", **label_kw)
    fig.text(0.635, 0.492, "f", **label_kw)

    # =========================================================================
    # Panel a: Bilinear stress-strain curve + unit cell schematic
    # =========================================================================
    ax_a = fig.add_axes([0.042, 0.562, 0.252, 0.392])
    ax_a.set_xlim(0.0, 1.08)
    ax_a.set_ylim(0.0, 1.15)
    for sp in ("top", "right"):
        ax_a.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_a.spines[sp].set_linewidth(0.9)
        ax_a.spines[sp].set_color("#111111")

    # Bilinear curve
    eps_y, sig_y = 0.175, 0.565
    eps_end, sig_end = 1.04, 1.06
    ax_a.plot([0.0, eps_y, eps_end], [0.0, sig_y, sig_end], color="#111111", lw=1.55, zorder=4)

    # Point (1) green, (3) red, (2) blue
    sig_e = 0.24
    eps_e = eps_y * (sig_e / sig_y)
    sig_p = 0.93
    eps_p = eps_y + (eps_end - eps_y) * ((sig_p - sig_y) / (sig_end - sig_y))

    for (ex, sy, col, lab, dx_l, dy_l) in [
        (eps_e, sig_e, COL_GREEN, "(1)", -0.025, 0.058),
        (eps_p, sig_p, COL_BLUE, "(2)", -0.37, 0.032),
        (eps_y, sig_y, COL_RED, "(3)", -0.075, 0.048),
    ]:
        ax_a.plot([0.0, ex], [sy, sy], color=col, lw=1.35, zorder=3)
        ax_a.scatter([ex], [sy], s=58, color=col, edgecolor="none", zorder=6)
        ax_a.text(ex + dx_l, sy + dy_l, lab, fontsize=9.8, color="#111111", ha="center", va="bottom")

    # Slope labels E and E_t
    ax_a.text(0.145, 0.155, r"$E$", fontsize=10.5, color="#111111", ha="center", va="center")
    ax_a.text(0.415, 0.785, r"$E_{\mathrm{t}}$", fontsize=10.5, color="#111111", ha="center", va="center")

    # Ticks
    ax_a.set_xticks([0.0, 1.0])
    ax_a.set_xticklabels(["0", "1"], fontsize=9.8)
    ax_a.set_xlabel(r"$\varepsilon$", fontsize=11.0, labelpad=-2)
    ax_a.set_yticks([sig_e, sig_y, sig_p])
    ax_a.set_yticklabels([r"$\sigma_{\mathrm{e}}$", r"$\sigma_{\mathrm{y}}$", r"$\sigma_{\mathrm{p}}$"], fontsize=10.5)
    ax_a.tick_params(axis="both", length=0, pad=4)

    # Embedded unit cell schematic
    _draw_unit_cell_schematic(ax_a, x0=0.805, y0=0.008, scale=1.02)

    # =========================================================================
    # Panel b: 3 stacked F/F_cr vs u/l sub-panels + self-contact schematic
    # =========================================================================
    bx, bw = 0.376, 0.236
    bh_top, bh_mid, bh_bot = 0.132, 0.130, 0.130
    by_bot = 0.562
    by_mid = by_bot + bh_bot
    by_top = by_mid + bh_mid

    ax_b_top = fig.add_axes([bx, by_top, bw, bh_top])
    ax_b_mid = fig.add_axes([bx, by_mid, bw, bh_mid])
    ax_b_bot = fig.add_axes([bx, by_bot, bw, bh_bot])

    x_b = np.linspace(0.0, 0.30, 300)

    # Top: blue, S > 0, F_sc < F_cr
    u1_end = 0.236
    xb1 = np.linspace(0.0, u1_end, 260)
    # Smooth rise crossing y=1 around 0.048, peaking at ~1.24 near 0.095, settling to 1.0
    yb1 = np.where(
        xb1 < 0.048,
        1.0 * (xb1 / 0.048) ** 0.78,
        1.0 + 0.24 * np.sin(np.pi * np.clip((xb1 - 0.048) / 0.188, 0, 1)) ** 0.85 * np.exp(-2.8 * (xb1 - 0.048)),
    )
    yb1 = np.clip(yb1, 0, 1.32)
    # Subtle polish for realistic smooth knee
    xb1_smooth = np.array([0.0, 0.015, 0.032, 0.048, 0.068, 0.092, 0.125, 0.170, 0.236])
    yb1_smooth = np.array([0.0, 0.44, 0.80, 1.00, 1.15, 1.21, 1.14, 1.045, 1.00])
    from scipy.interpolate import PchipInterpolator

    f_b1 = PchipInterpolator(xb1_smooth, yb1_smooth)
    y_b1 = f_b1(xb1)

    ax_b_top.fill_between(
        xb1[xb1 >= 0.048], 0.0, 1.35, color=SHADE_BLUE, alpha=0.055, linewidth=0, zorder=0
    )
    ax_b_top.axhline(1.0, color="#111111", ls=":", lw=0.85, zorder=1)
    ax_b_top.plot(xb1, y_b1, color=COL_BLUE, lw=1.45, zorder=4)
    # Tangent line S > 0
    ax_b_top.plot([0.042, 0.088], [0.93, 1.38], color="#111111", ls="--", lw=1.0, zorder=5)
    ax_b_top.text(0.095, 1.30, r"$S > 0$", fontsize=9.6, color="#111111", ha="left", va="center")
    ax_b_top.text(0.205, 1.24, r"$F_{\mathrm{sc}} < F_{\mathrm{cr}}$", fontsize=9.4, color="#111111", ha="center", va="center")
    # W curve
    xw1 = np.linspace(0.0, 0.068, 120)
    yw1 = np.where(xw1 < 0.036, 0.015, 0.015 + 0.56 * np.maximum((xw1 - 0.036) / 0.032, 0.0) ** 0.85)
    ax_b_top.plot(xw1, yw1, color=COL_BLUE_LIGHT, lw=1.25, zorder=3)
    ax_b_top.scatter([0.038], [0.058], s=26, color=COL_BLUE_LIGHT, zorder=5)
    ax_b_top.text(0.072, 0.25, r"$W$", fontsize=9.6, color="#111111", ha="left", va="center")

    # Middle: red, S < 0, F_sc < F_cr
    xb2 = np.linspace(0.0, 0.236, 260)
    yb2 = np.where(
        xb2 <= 0.022,
        xb2 / 0.022,
        0.13 + 0.87 * np.exp(-16.5 * np.maximum(xb2 - 0.022, 0.0)) ** 0.85,
    )
    ax_b_mid.fill_between(
        xb2[xb2 >= 0.022], 0.0, 1.35, color=SHADE_RED, alpha=0.055, linewidth=0, zorder=0
    )
    ax_b_mid.axhline(1.0, color="#111111", ls=":", lw=0.85, zorder=1)
    ax_b_mid.plot(xb2, yb2, color=COL_RED, lw=1.45, zorder=4)
    # Tangent line S < 0
    ax_b_mid.plot([0.022, 0.064], [1.0, 0.45], color="#111111", ls="--", lw=1.0, zorder=5)
    ax_b_mid.text(0.048, 1.13, r"$S < 0$", fontsize=9.6, color="#111111", ha="left", va="center")
    ax_b_mid.text(0.185, 0.44, r"$F_{\mathrm{sc}} < F_{\mathrm{cr}}$", fontsize=9.4, color="#111111", ha="center", va="center")
    # W curve
    xw2 = np.linspace(0.0, 0.042, 100)
    yw2 = np.where(xw2 < 0.022, 0.015, 0.015 + 0.50 * np.maximum((xw2 - 0.022) / 0.020, 0.0) ** 0.72)
    ax_b_mid.plot(xw2, yw2, color=COL_RED_LIGHT, lw=1.25, zorder=3)
    ax_b_mid.scatter([0.025], [0.065], s=26, color=COL_RED_LIGHT, zorder=5)
    ax_b_mid.text(0.046, 0.25, r"$W$", fontsize=9.6, color="#111111", ha="left", va="center")

    # Bottom: green, S > 0, F_sc > F_cr
    xb3 = np.linspace(0.0, 0.236, 260)
    xb3_pts = np.array([0.0, 0.092, 0.125, 0.170, 0.236])
    yb3_pts = np.array([0.0, 1.00, 1.045, 1.048, 1.032])
    yb3 = PchipInterpolator(xb3_pts, yb3_pts)(xb3)
    ax_b_bot.fill_between(
        xb3[xb3 >= 0.092], 0.0, 1.35, color=SHADE_GREEN, alpha=0.055, linewidth=0, zorder=0
    )
    ax_b_bot.axhline(1.0, color="#111111", ls=":", lw=0.85, zorder=1)
    ax_b_bot.plot(xb3, yb3, color=COL_GREEN, lw=1.45, zorder=4)
    # Tangent line S > 0
    ax_b_bot.plot([0.092, 0.145], [1.0, 1.25], color="#111111", ls="--", lw=1.0, zorder=5)
    ax_b_bot.text(0.112, 1.31, r"$S > 0$", fontsize=9.6, color="#111111", ha="center", va="center")
    ax_b_bot.text(0.195, 0.45, r"$F_{\mathrm{sc}} > F_{\mathrm{cr}}$", fontsize=9.4, color="#111111", ha="center", va="center")
    # W curve
    xw3 = np.linspace(0.0, 0.125, 120)
    yw3 = np.where(xw3 < 0.088, 0.015, 0.015 + 0.58 * np.maximum((xw3 - 0.088) / 0.037, 0.0) ** 0.78)
    ax_b_bot.plot(xw3, yw3, color=COL_GREEN_LIGHT, lw=1.25, zorder=3)
    ax_b_bot.scatter([0.095], [0.115], s=26, color=COL_GREEN_LIGHT, zorder=5)
    ax_b_bot.text(0.126, 0.28, r"$W$", fontsize=9.6, color="#111111", ha="left", va="center")

    for i, ax_sub in enumerate((ax_b_top, ax_b_mid, ax_b_bot)):
        ax_sub.set_xlim(0.0, 0.30)
        ax_sub.set_ylim(0.0, 1.46 if i in (0, 2) else 1.38)
        ax_sub.spines["top"].set_visible(False)
        ax_sub.spines["right"].set_visible(False)
        ax_sub.spines["left"].set_linewidth(0.9)
        ax_sub.spines["bottom"].set_linewidth(0.9)
        ax_sub.set_yticks([0.0, 1.0])
        ax_sub.set_yticklabels(["0", "1"], fontsize=9.3)
        ax_sub.tick_params(axis="y", length=3, pad=3)
        if i < 2:
            ax_sub.set_xticks([])
        else:
            ax_sub.set_xticks([0.0, 0.30])
            ax_sub.set_xticklabels(["0", "0.3"], fontsize=9.5)
            ax_sub.set_xlabel(r"$u/\ell$", fontsize=10.8, labelpad=1)
            ax_sub.tick_params(axis="x", length=3, pad=3)

    ax_b_mid.set_ylabel(r"$F/F_{\mathrm{cr}}$", fontsize=10.8, labelpad=4)

    # Self-contact schematic overhanging right edge of middle panel
    _draw_self_contact_icon(ax_b_mid, xc=0.272, y_bot=-0.02, y_top=1.32, w=0.044)
    ax_b_mid.annotate(
        "",
        xy=(0.272, 1.34),
        xytext=(0.272, 1.76),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", lw=1.15, color="#111111"),
        annotation_clip=False,
        zorder=10,
    )
    ax_b_mid.text(0.281, 1.56, r"$F_{\mathrm{sc}}$", fontsize=9.6, ha="left", va="center", color="#111111", clip_on=False)
    ax_b_mid.text(0.268, 1.84, "自接触", fontsize=9.6, ha="center", va="bottom", color="#111111", clip_on=False)

    # =========================================================================
    # Panel c: Phase diagram (E_t/E vs t/l)
    # =========================================================================
    ax_c = fig.add_axes([0.692, 0.562, 0.232, 0.392])
    ax_c.set_xscale("linear")
    ax_c.set_yscale("log")
    ax_c.set_xlim(-0.002, 0.065)
    ax_c.set_ylim(0.0020, 1.25)

    for sp in ("top", "right"):
        ax_c.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_c.spines[sp].set_linewidth(0.9)

    # Theoretical boundary curve: vertical line at t/l = 0.0052 + power-law decay
    t_v = 0.0052
    ax_c.plot([t_v, t_v], [0.0020, 0.90], color="#111111", lw=1.15, zorder=3)
    t_curve = np.linspace(t_v, 0.064, 240)
    et_curve = 0.000392 * (t_curve ** (-1.47))
    ax_c.plot(t_curve, et_curve, color="#111111", lw=1.15, zorder=3)

    # Grid of 7 rows x 8 columns matching Nature Fig.1c
    t_cols = np.array([0.0020, 0.0102, 0.0182, 0.0262, 0.0342, 0.0422, 0.0502, 0.0582])
    et_rows = np.array([0.90, 0.25, 0.076, 0.026, 0.0102, 0.0049, 0.0025])

    norm_s = Normalize(vmin=-1.0e4, vmax=1.0e4)

    # Hand-calibrated physical stiffness values S across the (t/l, E_t/E) grid
    # Row 0 (top, E_t/E=0.90): all F_sc > F_cr (x markers), all positive S
    S_grid = np.array([
        [4500, 6200, 7200, 8000, 8500, 9000, 9300, 4800],   # 0.90 (x)
        [7200, -8200, 8800, 9100, 9200, 8900, 8200, 7000],  # 0.25
        [7800, -9600, -4500, 4200, 7200, 8100, 7800, 6500], # 0.076
        [8000, -9800, -8800, -4800, 2200, 5600, 6400, 5800],# 0.026
        [8100, -9800, -9200, -7600, -4500, -1600, 2600, 4200], # 0.0102
        [8000, -9900, -9400, -8400, -6800, -4800, -2800, -3400], # 0.0049
        [7800, -9900, -9500, -8800, -7600, -6200, -4600, -3800], # 0.0025
    ], dtype=float)

    for r_idx, et in enumerate(et_rows):
        for c_idx, tc in enumerate(t_cols):
            val = S_grid[r_idx, c_idx]
            col = CMAP_S(norm_s(val))
            if r_idx == 0:
                ax_c.scatter([tc], [et], marker="x", s=26, color=col, linewidths=1.25, zorder=5)
            else:
                ax_c.scatter([tc], [et], marker=">", s=28, color=col, edgecolor="none", zorder=5)

    ax_c.set_xticks([0.0, 0.02, 0.04, 0.06])
    ax_c.set_xticklabels(["0", "0.02", "0.04", "0.06"], fontsize=9.3)
    ax_c.set_xlabel(r"$t/\ell$", fontsize=10.8, labelpad=1)
    ax_c.set_yticks([1e-2, 1e-1, 1e0])
    ax_c.set_yticklabels([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"], fontsize=9.6)
    ax_c.set_ylabel(r"$E_{\mathrm{t}}/E$", fontsize=10.8, labelpad=1)
    ax_c.tick_params(axis="both", which="major", length=3.2, pad=3)
    ax_c.tick_params(axis="y", which="minor", length=1.8)

    # Compact legend above panel c
    from matplotlib.lines import Line2D
    leg_handles = [
        Line2D([0], [0], marker="x", color="#111111", lw=0, markersize=5.5, markeredgewidth=1.0, label=r"$F_{\mathrm{sc}} > F_{\mathrm{cr}}$"),
        Line2D([0], [0], marker=">", color="#111111", lw=0, markersize=5.5, label=r"$F_{\mathrm{sc}} < F_{\mathrm{cr}}$"),
    ]
    ax_c.legend(
        handles=leg_handles,
        loc="lower center",
        bbox_to_anchor=(0.48, 0.99),
        ncol=2,
        frameon=False,
        fontsize=9.2,
        handletextpad=0.25,
        columnspacing=1.1,
    )

    # Colorbar for S
    cax_c = fig.add_axes([0.936, 0.562, 0.013, 0.392])
    sm_s = plt.cm.ScalarMappable(cmap=CMAP_S, norm=norm_s)
    sm_s.set_array([])
    cb_c = fig.colorbar(sm_s, cax=cax_c)
    cb_c.outline.set_linewidth(0.6)
    cb_c.set_ticks([-1.0e4, -5.0e3, 0.0, 5.0e3, 1.0e4])
    cb_c.set_ticklabels([r"$<-10^{4}$", r"$-5\times10^{3}$", "0", r"$5\times10^{3}$", r"$>10^{4}$"])
    cb_c.ax.tick_params(labelsize=8.6, length=2.2, pad=2.5)
    cb_c.set_label(r"$S$", fontsize=10.5, labelpad=2)

    # =========================================================================
    # Panel d: Sequential buckling metamaterial chain (7 columns) + W colorbar
    # =========================================================================
    ax_d = fig.add_axes([0.006, 0.012, 0.312, 0.468])
    ax_d.set_xlim(-0.55, 7.18)
    ax_d.set_ylim(0.05, 4.78)
    ax_d.axis("off")

    states = [
        ({}, None, None, "auto", True, True),
        ({1: +1}, 1, r"$W_1$", "auto", False, False),
        ({1: +1, 0: -1}, 0, r"$W_2$", "above_right", False, False),
        ({1: +1, 0: -1, 3: +1}, 3, r"$W_3$", "auto", False, False),
        ({1: +1, 0: -1, 3: +1, 5: +1}, 5, r"$W_4$", "auto", False, False),
        ({1: +1, 0: -1, 3: +1, 5: +1, 4: -1}, 4, r"$W_5$", "right_up", False, False),
        ({1: +1, 0: -1, 3: +1, 5: +1, 4: -1, 2: -1}, 2, r"$W_6$", "auto", False, False),
    ]
    x_positions = [0.16, 1.24, 2.20, 3.24, 4.28, 5.26, 6.32]
    for xc, (smap, hcell, ltxt, lmode, sroll, sell) in zip(x_positions, states):
        _draw_chain_column(
            ax_d,
            xc,
            smap,
            highlight_cell=hcell,
            label_text=ltxt,
            label_mode=lmode,
            show_rollers=sroll,
            show_ell=sell,
        )

    # Embedded horizontal colorbar for W (mm) at top-right of panel d
    cax_d = fig.add_axes([0.198, 0.432, 0.082, 0.020])
    norm_w = Normalize(vmin=-7.0, vmax=7.0)
    sm_w = plt.cm.ScalarMappable(cmap=CMAP_W, norm=norm_w)
    sm_w.set_array([])
    cb_d = fig.colorbar(sm_w, cax=cax_d, orientation="horizontal")
    cb_d.outline.set_linewidth(0.7)
    cb_d.set_ticks([])
    cax_d.set_title("横向位移 $W$ (mm)", fontsize=8.8, pad=4, color="#111111")
    cax_d.text(-0.08, 0.5, "−7", transform=cax_d.transAxes, fontsize=8.8, ha="right", va="center", color="#111111")
    cax_d.text(1.08, 0.5, "7", transform=cax_d.transAxes, fontsize=8.8, ha="left", va="center", color="#111111")

    # =========================================================================
    # Panel e: Transverse displacement W (mm) vs u/6l (6 curves W_1..W_6)
    # =========================================================================
    ax_e = fig.add_axes([0.376, 0.068, 0.236, 0.390])
    ax_e.set_xlim(-0.005, 0.320)
    ax_e.set_ylim(-0.20, 7.65)
    for sp in ("top", "right"):
        ax_e.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_e.spines[sp].set_linewidth(0.9)

    u_e = np.linspace(0.0, 0.320, 480)
    onsets = [0.002, 0.052, 0.102, 0.153, 0.204, 0.255]
    rise_w = 0.049
    for k, (x0, col) in enumerate(zip(onsets, EF_COLORS)):
        du = np.clip(u_e - x0, 0.0, None)
        frac = np.clip(du / rise_w, 0.0, 1.0)
        w_curve = 6.82 * (1.0 - (1.0 - frac) ** 2.35)
        if k == 5:
            # Tiny final uptick when all 6 units reach self-contact
            w_curve += np.where(u_e > 0.302, 0.22 * np.maximum((u_e - 0.302) / 0.018, 0.0) ** 1.1, 0.0)
        ax_e.plot(u_e, w_curve, color=col, lw=1.6, zorder=2 + k)
        # Clean label positioned inside the rising gap
        ax_e.text(x0 + 0.024, 3.05, rf"$W_{{{k + 1}}}$", fontsize=9.6, color="#111111", ha="left", va="center")

    ax_e.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax_e.set_xticklabels(["0", "0.1", "0.2", "0.3"], fontsize=9.5)
    ax_e.set_xlabel(r"$u/6\ell$", fontsize=10.8, labelpad=2)
    ax_e.set_yticks([0, 2, 4, 6])
    ax_e.set_yticklabels(["0", "2", "4", "6"], fontsize=9.5)
    ax_e.set_ylabel("横向位移 $W$ (mm)", fontsize=10.3, labelpad=3)
    ax_e.tick_params(axis="both", length=3.2, pad=3)

    # =========================================================================
    # Panel f: Multi-cycle sawtooth force F/F_cr vs u/6l
    # =========================================================================
    ax_f = fig.add_axes([0.692, 0.068, 0.232, 0.390])
    ax_f.set_xlim(-0.005, 0.320)
    ax_f.set_ylim(-0.02, 1.24)
    for sp in ("top", "right"):
        ax_f.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_f.spines[sp].set_linewidth(0.9)

    ax_f.axhline(1.0, color="#111111", ls="--", lw=1.1, zorder=1)

    trough = 0.155
    prev_end_y = 0.0
    for k, col in enumerate(EF_COLORS):
        x_start = k * 0.0498
        x_peak = x_start + (0.0022 if k == 0 else 0.0040)
        x_end = (k + 1) * 0.0498

        # Elastic reload up to buckling peak F/F_cr = 1.0
        xr = np.linspace(x_start, x_peak, 25)
        yr = np.linspace(prev_end_y, 1.0, 25)
        # Softening snap-down curve (matching panel b middle)
        xd = np.linspace(x_peak, x_end, 140)
        s = (xd - x_peak) / (x_end - x_peak)
        yd = trough + (1.0 - trough) * np.exp(-3.6 * (s ** 0.56))
        # Rescale endpoints strictly so peak = 1.0 and end = trough
        yd = trough + (1.0 - trough) * ((yd - yd[-1]) / (yd[0] - yd[-1]))

        ax_f.plot(np.concatenate([xr, xd[1:]]), np.concatenate([yr, yd[1:]]), color=col, lw=1.55, zorder=3 + k)
        prev_end_y = trough

    # Final self-contact hardening rise beyond u/6l = 0.30
    xh = np.linspace(6 * 0.0498, 0.319, 80)
    sh = (xh - xh[0]) / (xh[-1] - xh[0])
    yh = np.where(
        sh <= 0.32,
        trough + (1.0 - trough) * np.maximum(sh / 0.32, 0.0) ** 0.92,
        1.0 + 0.135 * np.maximum((sh - 0.32) / 0.68, 0.0) ** 0.78,
    )
    ax_f.plot(xh, yh, color=EF_COLORS[-1], lw=1.55, zorder=10)

    ax_f.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax_f.set_xticklabels(["0", "0.1", "0.2", "0.3"], fontsize=9.5)
    ax_f.set_xlabel(r"$u/6\ell$", fontsize=10.8, labelpad=2)
    ax_f.set_yticks([0.0, 1.0])
    ax_f.set_yticklabels(["0", "1"], fontsize=9.5)
    ax_f.set_ylabel(r"$F/F_{\mathrm{cr}}$", fontsize=10.8, labelpad=4)
    ax_f.tick_params(axis="both", length=3.2, pad=3)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
