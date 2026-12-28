# -*- coding: utf-8 -*-
"""d00619: 多模态层级任务金字塔与旭日图 (1:1 中文脱敏纯代码复刻)."""
import os
import sys
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import (
    Polygon, Wedge, Circle, FancyBboxPatch, Arc, FancyArrowPatch, Rectangle
)
from matplotlib.path import Path as MplPath
import matplotlib.colors as mcolors
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _mix(c1, c2, t):
    rgb = _hex_to_rgb(c1) * (1.0 - t) + _hex_to_rgb(c2) * t
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _tint(c, t):
    """Mix color c toward white by fraction t in [0, 1]."""
    return _mix(c, "#FFFFFF", t)


def _shade(c, t):
    """Mix color c toward dark slate by fraction t in [0, 1]."""
    return _mix(c, "#1E293B", t)


def _build_colors():
    """Return exact CVPR reference palette by default, or recolor cleanly on env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env or cmap_env)

    if not recolor:
        # Exact colors sampled from reference CVPR 2024 SEED-Bench figure
        return {
            # Pyramid 5 tiers (bottom L0 -> top L4): (left_face, right_face, banner_start, banner_end)
            "tiers": [
                ("#CBF5E1", "#BCEAD8", "#A6F4CC", "#E6FCF1"),  # L0 mint green
                ("#A1E4EC", "#88CBE2", "#6BD3E6", "#9CE4EF"),  # L1 turquoise / cyan
                ("#82BBD9", "#729EC9", "#69B0DF", "#8DC3E8"),  # L2 sky blue
                ("#7891C9", "#6C7EB8", "#5E98D4", "#82B0E0"),  # L3 periwinkle / indigo
                ("#D9D9D9", "#CDCDCD", "#D5D7DA", "#E5E7EA"),  # L4 silver grey
            ],
            "arrow_edge": "#6E747A",
            "lock_body": "#F6AD2B",
            "lock_dark": "#4A3516",
            # Sunburst 3 parts: inner(Part ring), mid(category ring), outer(leaf ring)
            "p1_inner": "#61AAD6",
            "p1_mid": "#6BAED9",
            "p1_outer_single": "#92BFE0",
            "p1_outer_multi": "#A6C2D8",
            "p1_outer_video": "#9BC2DF",
            "p2_inner": "#5FA182",
            "p2_mid": "#95CBB2",
            "p2_outer": "#D1EBDF",
            "p3_inner": "#AE7B68",
            "p3_mid_img": "#C79C87",
            "p3_mid_both": "#C1917B",
            "p3_outer_img": "#E2BFA9",
            "p3_outer_both": "#DCAD93",
            # Center spiral arrows (L1 inner, L2 mid, L3 outer)
            "spiral": ["#76B7DE", "#8FC9AE", "#CC9478"],
            "text_dark": "#182026",
            "text_muted": "#3A4248",
        }

    # Recolor mode: pull vivid discrete palette and/or colormap so diff >> 0.15
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 3)[:5]
    else:
        cm = plt.get_cmap(cmap_env)
        pal = [mcolors.to_hex(cm(v)) for v in [0.15, 0.35, 0.55, 0.75, 0.90]]

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_tiers = [mcolors.to_hex(cm(v)) for v in [0.12, 0.30, 0.50, 0.70, 0.88]]
        # Blend cmap with palette if both set so both hooks visibly drive the output
        if pal_env or cust_env:
            c_base = [_mix(pal[i % len(pal)], c_tiers[i], 0.35) for i in range(5)]
        else:
            c_base = c_tiers
    else:
        c_base = [pal[i % len(pal)] for i in range(5)]

    tiers = [
        (_tint(c_base[i], 0.25), _tint(c_base[i], 0.12), _tint(c_base[i], 0.10), _tint(c_base[i], 0.35))
        for i in range(5)
    ]
    p1 = pal[0]
    p2 = pal[1] if len(pal) > 1 else c_base[1]
    p3 = pal[2] if len(pal) > 2 else c_base[2]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        p1 = _mix(p1, mcolors.to_hex(cm(0.22)), 0.35)
        p2 = _mix(p2, mcolors.to_hex(cm(0.55)), 0.35)
        p3 = _mix(p3, mcolors.to_hex(cm(0.85)), 0.35)

    return {
        "tiers": tiers,
        "arrow_edge": "#334155",
        "lock_body": pal[3] if len(pal) > 3 else "#F59E0B",
        "lock_dark": "#1E293B",
        "p1_inner": _shade(p1, 0.10),
        "p1_mid": p1,
        "p1_outer_single": _tint(p1, 0.30),
        "p1_outer_multi": _tint(p1, 0.44),
        "p1_outer_video": _tint(p1, 0.36),
        "p2_inner": _shade(p2, 0.10),
        "p2_mid": _tint(p2, 0.18),
        "p2_outer": _tint(p2, 0.48),
        "p3_inner": _shade(p3, 0.10),
        "p3_mid_img": _tint(p3, 0.18),
        "p3_mid_both": _tint(p3, 0.08),
        "p3_outer_img": _tint(p3, 0.45),
        "p3_outer_both": _tint(p3, 0.34),
        "spiral": [p1, p2, p3],
        "text_dark": "#182026",
        "text_muted": "#334155",
    }


def _draw_gradient_arrow_banner(ax, x0, x1, y_top, y_bot, tip_dx, c_left, c_right, z=1):
    """Draw a horizontal right-pointing chevron/arrow banner with smooth horizontal color gradient."""
    ym = 0.5 * (y_top + y_bot)
    poly_pts = [
        (x0, y_top),
        (x1, y_top),
        (x1 + tip_dx, ym),
        (x1, y_bot),
        (x0, y_bot),
    ]
    patch = Polygon(poly_pts, closed=True, facecolor="none", edgecolor="none", zorder=z)
    ax.add_patch(patch)

    # Render smooth gradient clipped to the banner polygon
    n = 128
    grad = np.zeros((2, n, 4), dtype=float)
    r0 = _hex_to_rgb(c_left)
    r1 = _hex_to_rgb(c_right)
    for i in range(n):
        t = i / (n - 1)
        rgb = r0 * (1.0 - t) + r1 * t
        grad[:, i, :3] = rgb
        grad[:, i, 3] = 1.0
    im = ax.imshow(
        grad,
        extent=[x0, x1 + tip_dx, y_bot, y_top],
        aspect="auto",
        interpolation="bilinear",
        zorder=z,
    )
    im.set_clip_path(patch)
    # Crisp subtle top/bottom edge highlight
    ax.plot([x0, x1, x1 + tip_dx, x1, x0], [y_top, y_top, ym, y_bot, y_bot],
            color="#FFFFFF", lw=0.7, alpha=0.55, zorder=z + 0.1)


def _draw_user_icon(ax, cx, cy, s=1.0, z=6):
    """Draw a clean flat-vector user bust icon (centered at cx, cy; y increases downward)."""
    # Shoulders / suit
    body = Wedge((cx, cy + 12.5 * s), 10.5 * s, 180, 360,
                 facecolor="#2B3A4A", edgecolor="#182026", lw=0.8, zorder=z)
    # Note: y is inverted in pyramid axes, so draw polygon for crisp shoulders
    ax.add_patch(FancyBboxPatch(
        (cx - 8.5 * s, cy + 2.5 * s), 17.0 * s, 10.5 * s,
        boxstyle=f"round,pad=0,rounding_size={4.0 * s}",
        facecolor="#2D3E50", edgecolor="#182026", lw=0.75, zorder=z
    ))
    # Shirt collar V
    ax.add_patch(Polygon([
        (cx - 2.6 * s, cy + 2.5 * s), (cx + 2.6 * s, cy + 2.5 * s), (cx, cy + 7.2 * s)
    ], closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=z + 0.2))
    # Tie
    ax.add_patch(Polygon([
        (cx - 0.9 * s, cy + 4.3 * s), (cx + 0.9 * s, cy + 4.3 * s),
        (cx + 1.2 * s, cy + 10.2 * s), (cx, cy + 11.8 * s), (cx - 1.2 * s, cy + 10.2 * s)
    ], closed=True, facecolor="#C84B4B", edgecolor="none", zorder=z + 0.3))
    # Neck
    ax.add_patch(Rectangle((cx - 2.0 * s, cy - 0.3 * s), 4.0 * s, 3.6 * s,
                           facecolor="#F1C39E", edgecolor="none", zorder=z + 0.1))
    # Head
    ax.add_patch(Circle((cx, cy - 4.5 * s), 5.6 * s,
                        facecolor="#F6CEAD", edgecolor="#182026", lw=0.7, zorder=z + 0.2))
    # Hair cap (top half with inverted y -> theta 180..360)
    ax.add_patch(Wedge((cx, cy - 5.2 * s), 5.9 * s, 185, 355,
                       facecolor="#2C241E", edgecolor="none", zorder=z + 0.3))
    # Eyes
    ax.plot([cx - 2.0 * s, cx + 2.0 * s], [cy - 4.2 * s, cy - 4.2 * s],
            marker="o", markersize=1.4 * s, color="#182026", ls="none", zorder=z + 0.4)


def _draw_robot_icon(ax, cx, cy, s=1.0, z=6):
    """Draw a clean flat-vector assistant robot icon (centered at cx, cy; y downward)."""
    # Antenna
    ax.plot([cx, cx], [cy - 10.8 * s, cy - 14.0 * s], color="#2C3E50", lw=1.2 * s, zorder=z)
    ax.add_patch(Circle((cx, cy - 14.8 * s), 1.8 * s,
                        facecolor="#6BB4DE", edgecolor="#1E293B", lw=0.65, zorder=z + 0.2))
    # Side ears
    ax.add_patch(FancyBboxPatch((cx - 11.4 * s, cy - 7.5 * s), 2.8 * s, 6.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={1.0 * s}",
                                facecolor="#7FB5D9", edgecolor="#1E293B", lw=0.65, zorder=z))
    ax.add_patch(FancyBboxPatch((cx + 8.6 * s, cy - 7.5 * s), 2.8 * s, 6.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={1.0 * s}",
                                facecolor="#7FB5D9", edgecolor="#1E293B", lw=0.65, zorder=z))
    # Body shoulders
    ax.add_patch(FancyBboxPatch((cx - 7.6 * s, cy + 3.2 * s), 15.2 * s, 9.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={3.0 * s}",
                                facecolor="#B8DDF0", edgecolor="#1E293B", lw=0.75, zorder=z))
    ax.add_patch(Rectangle((cx - 3.6 * s, cy + 5.6 * s), 7.2 * s, 3.8 * s,
                           facecolor="#5EA5D1", edgecolor="#1E293B", lw=0.5, zorder=z + 0.2))
    # Head
    ax.add_patch(FancyBboxPatch((cx - 9.4 * s, cy - 10.8 * s), 18.8 * s, 13.4 * s,
                                boxstyle=f"round,pad=0,rounding_size={3.8 * s}",
                                facecolor="#D7EDF8", edgecolor="#1E293B", lw=0.8, zorder=z + 0.1))
    # Dark visor
    ax.add_patch(FancyBboxPatch((cx - 6.8 * s, cy - 7.8 * s), 13.6 * s, 6.6 * s,
                                boxstyle=f"round,pad=0,rounding_size={2.2 * s}",
                                facecolor="#1F2E3D", edgecolor="none", zorder=z + 0.2))
    # Glowing eyes
    ax.add_patch(Circle((cx - 3.0 * s, cy - 4.6 * s), 1.55 * s, facecolor="#7BE0F0", edgecolor="none", zorder=z + 0.3))
    ax.add_patch(Circle((cx + 3.0 * s, cy - 4.6 * s), 1.55 * s, facecolor="#7BE0F0", edgecolor="none", zorder=z + 0.3))
    # Smile
    th = np.linspace(0.15 * np.pi, 0.85 * np.pi, 18)
    ax.plot(cx + 2.8 * s * np.cos(th), cy - 0.1 * s + 1.3 * s * np.sin(th),
            color="#1E293B", lw=0.9 * s, zorder=z + 0.3)


def _draw_image_card(ax, cx, cy, w=20.0, h=16.5, frame_col="#F2C94C", z=6):
    """Draw a miniature framed landscape image icon."""
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(FancyBboxPatch((x0, y0), w, h,
                                boxstyle="round,pad=0,rounding_size=1.4",
                                facecolor="#8FD3F4", edgecolor=frame_col, lw=1.6, zorder=z))
    ax.add_patch(Rectangle((x0, y0), w, h, facecolor="none", edgecolor="#2C3E50", lw=0.65, zorder=z + 0.4))
    # Sun
    ax.add_patch(Circle((x0 + 0.28 * w, y0 + 0.30 * h), 0.13 * h,
                        facecolor="#FFE066", edgecolor="none", zorder=z + 0.1))
    # Green mountains
    ax.add_patch(Polygon([
        (x0 + 0.05 * w, y0 + 0.94 * h),
        (x0 + 0.34 * w, y0 + 0.50 * h),
        (x0 + 0.62 * w, y0 + 0.94 * h),
    ], closed=True, facecolor="#4CAF7D", edgecolor="none", zorder=z + 0.2))
    ax.add_patch(Polygon([
        (x0 + 0.36 * w, y0 + 0.94 * h),
        (x0 + 0.68 * w, y0 + 0.38 * h),
        (x0 + 0.96 * w, y0 + 0.94 * h),
    ], closed=True, facecolor="#2E8B57", edgecolor="none", zorder=z + 0.25))


def _draw_doc_icon(ax, cx, cy, w=15.5, h=19.5, pencil=False, z=6):
    """Draw a clean document sheet icon with optional diagonal pencil."""
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(FancyBboxPatch((x0, y0), w, h,
                                boxstyle="round,pad=0,rounding_size=1.0",
                                facecolor="#FFFFFF", edgecolor="#2C3E50", lw=0.85, zorder=z))
    # Text lines
    for i, frac in enumerate([0.24, 0.40, 0.56, 0.72]):
        lw_end = 0.80 if i < 3 else 0.52
        ax.plot([x0 + 0.18 * w, x0 + lw_end * w],
                [y0 + frac * h, y0 + frac * h],
                color="#4B5563", lw=1.0, solid_capstyle="round", zorder=z + 0.1)
    if pencil:
        # Pink/purple diagonal pencil
        px0, py0 = cx + 0.05 * w, cy + 0.15 * h
        px1, py1 = cx + 0.78 * w, cy - 0.36 * h
        ax.plot([px0, px1], [py0, py1], color="#C86DD7", lw=2.8, solid_capstyle="butt", zorder=z + 0.3)
        ax.plot([px0, px1], [py0, py1], color="#2C3E50", lw=3.6, solid_capstyle="butt", zorder=z + 0.25)
        ax.plot([px0 - 2.0, px0], [py0 + 1.4, py0], color="#F6AD55", lw=2.0, solid_capstyle="round", zorder=z + 0.35)


def _draw_mixed_card_icon(ax, cx, cy, w=22.0, h=18.5, pencil=True, z=6):
    """Draw an interleaved image+text webpage card icon."""
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(FancyBboxPatch((x0, y0), w, h,
                                boxstyle="round,pad=0,rounding_size=1.2",
                                facecolor="#FFFFFF", edgecolor="#2C3E50", lw=0.85, zorder=z))
    # Header bar
    ax.add_patch(Rectangle((x0 + 0.8, y0 + 0.8), w - 1.6, 3.2,
                           facecolor="#7AB3E0", edgecolor="none", zorder=z + 0.1))
    # Embedded mini image
    _draw_image_card(ax, x0 + 0.33 * w, y0 + 0.56 * h, w=0.48 * w, h=0.48 * h,
                     frame_col="#94A3B8", z=z + 0.15)
    # Side text lines
    for frac in [0.40, 0.55, 0.70]:
        ax.plot([x0 + 0.64 * w, x0 + 0.90 * w], [y0 + frac * h, y0 + frac * h],
                color="#4B5563", lw=0.9, solid_capstyle="round", zorder=z + 0.2)
    if pencil:
        px0, py0 = cx + 0.10 * w, cy + 0.35 * h
        px1, py1 = cx + 0.68 * w, cy - 0.12 * h
        ax.plot([px0, px1], [py0, py1], color="#2C3E50", lw=3.2, solid_capstyle="butt", zorder=z + 0.55)
        ax.plot([px0, px1], [py0, py1], color="#F2B138", lw=2.1, solid_capstyle="butt", zorder=z + 0.6)


def _draw_padlock(ax, cx, cy, s=1.0, body_col="#F6AD2B", dark_col="#4A3516", z=8):
    """Draw the iconic golden padlock on the L4 right face apex."""
    # Shackle arc (inverted y: upper arc is 180..360)
    shackle = Arc((cx, cy - 4.0 * s), 13.0 * s, 16.0 * s, angle=0, theta1=180, theta2=360,
                  color=dark_col, lw=3.2 * s, zorder=z)
    ax.add_patch(shackle)
    shackle_in = Arc((cx, cy - 4.0 * s), 13.0 * s, 16.0 * s, angle=0, theta1=180, theta2=360,
                     color="#CBD5E1", lw=1.4 * s, zorder=z + 0.1)
    ax.add_patch(shackle_in)
    # Lock body
    ax.add_patch(FancyBboxPatch((cx - 9.8 * s, cy - 3.6 * s), 19.6 * s, 16.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={2.6 * s}",
                                facecolor=body_col, edgecolor=dark_col, lw=1.4 * s, zorder=z + 0.2))
    # Subtle highlight stripe
    ax.add_patch(FancyBboxPatch((cx - 7.6 * s, cy - 1.6 * s), 3.4 * s, 12.2 * s,
                                boxstyle=f"round,pad=0,rounding_size={1.2 * s}",
                                facecolor="#FFFFFF", alpha=0.28, edgecolor="none", zorder=z + 0.25))
    # Keyhole
    ax.add_patch(Circle((cx, cy + 2.6 * s), 2.5 * s, facecolor=dark_col, edgecolor="none", zorder=z + 0.3))
    ax.add_patch(Polygon([
        (cx - 1.5 * s, cy + 3.0 * s), (cx + 1.5 * s, cy + 3.0 * s),
        (cx + 2.1 * s, cy + 8.6 * s), (cx - 2.1 * s, cy + 8.6 * s)
    ], closed=True, facecolor=dark_col, edgecolor="none", zorder=z + 0.3))


def _draw_pyramid_panel(ax, pal):
    """Draw the left-side 5-tier hierarchical task pyramid + horizontal modality banners."""
    # Exact coordinate geometry aligned to original 1253x503 layout (y increases downward)
    apex = np.array([271.0, 22.0])
    bot_center = np.array([271.0, 466.0])
    bot_left = np.array([18.0, 356.0])
    bot_right = np.array([524.0, 356.0])

    # Tier boundary fractions along the ridge from apex (0.0) to base (1.0)
    # Ordered bottom -> top: L0, L1, L2, L3, L4
    t_bounds = [
        (0.74, 1.00),  # L0
        (0.55, 0.74),  # L1
        (0.37, 0.55),  # L2
        (0.19, 0.37),  # L3
        (0.00, 0.19),  # L4
    ]

    # Banner vertical bands (y_top, y_bot, x_end, tip_dx, in_txt, out_txt, icon_mode)
    # Ordered L0 (bottom) -> L4 (top)
    banners = [
        (316, 396, 706, 32, "输入：文本", "输出：文本", "L0"),
        (241, 316, 650, 31, "输入：图像与文本", "输出：文本", "L1"),
        (168, 241, 594, 30, "输入：图文交错", "输出：文本", "L2"),
        (96,  168, 536, 29, "输入：图文交错", "输出：图像与文本", "L3"),
        (22,   96, 474, 28, "输入：图文交错", "输出：图文交错", "L4"),
    ]

    # 1) Draw horizontal modality banners BEHIND the pyramid right face
    for idx, (y_top, y_bot, x_end, tip_dx, in_lbl, out_lbl, mode) in enumerate(banners):
        _, _, c_bl, c_br = pal["tiers"][idx]
        # Left start tucks neatly behind the pyramid right face at that y
        x_start = 278.0 + (idx == 0) * 18.0
        _draw_gradient_arrow_banner(ax, x_start, x_end, y_top, y_bot, tip_dx, c_bl, c_br, z=1.0 + idx * 0.1)

        # Compute clean center positions for left (input) and right (output) icon groups
        # Right face edge at vertical midpoint of banner
        ym = 0.5 * (y_top + y_bot)
        # On right face slope from apex (271,22) to bot_right (524,356)
        t_y = (ym - apex[1]) / (bot_right[1] - apex[1])
        x_face_right = apex[0] + t_y * (bot_right[0] - apex[0])
        # Actually, banners L0-L3 sit slightly to the right of the ridge slope
        avail_left = max(x_face_right + 16.0, 318.0 + (4 - idx) * 48.0)
        if idx == 4:  # L4 top banner
            cx_in, cx_out = 344.0, 434.0
        elif idx == 3:
            cx_in, cx_out = 398.0, 494.0
        elif idx == 2:
            cx_in, cx_out = 452.0, 548.0
        elif idx == 1:
            cx_in, cx_out = 510.0, 608.0
        else:
            cx_in, cx_out = 568.0, 668.0

        # Small crisp titles above icons
        ax.text(cx_in, y_top + 15.0, in_lbl, ha="center", va="center",
                fontsize=7.3, fontweight="bold", color=pal["text_dark"], zorder=7)
        ax.text(cx_out, y_top + 15.0, out_lbl, ha="center", va="center",
                fontsize=7.3, fontweight="bold", color=pal["text_dark"], zorder=7)

        iy = y_top + 46.5
        # Left user + input modality icon
        _draw_user_icon(ax, cx_in - 16.0, iy, s=1.05, z=6)
        if mode == "L0":
            _draw_doc_icon(ax, cx_in + 12.0, iy + 1.0, w=16.5, h=20.5, pencil=False, z=6)
        elif mode == "L1":
            _draw_mixed_card_icon(ax, cx_in + 13.5, iy + 0.5, w=23.0, h=19.5, pencil=False, z=6)
        else:
            _draw_image_card(ax, cx_in + 14.0, iy + 1.0, w=23.5, h=18.5, frame_col="#E6B84C", z=6)

        # Right robot + output modality icon
        _draw_robot_icon(ax, cx_out - 16.0, iy + 0.5, s=1.02, z=6)
        if mode in ("L0", "L1", "L2"):
            _draw_doc_icon(ax, cx_out + 13.0, iy + 1.0, w=16.5, h=20.5, pencil=True, z=6)
        elif mode == "L3":
            _draw_mixed_card_icon(ax, cx_out + 14.0, iy + 0.5, w=23.0, h=19.5, pencil=True, z=6)
        else:
            _draw_mixed_card_icon(ax, cx_out + 14.0, iy + 0.5, w=24.0, h=20.0, pencil=True, z=6)

    # 2) Draw the 5-tier 3D isometric pyramid faces (over banners!)
    ang_left = math.degrees(math.atan2(-(bot_center[1] - bot_left[1]), bot_center[0] - bot_left[0]))
    # Note: with inverted y-axis, positive rotation angle tilts UP-right, negative tilts DOWN-right!
    # Left bottom edge goes from (18,356) to (271,466): dx=+253, dy=+110 (down-right in data coords)
    # In matplotlib inverted y, a vector (+dx, +dy) appears going down-right at screen angle -atan2(dy, dx)
    rot_left = -math.degrees(math.atan2(bot_center[1] - bot_left[1], bot_center[0] - bot_left[0]))
    rot_right = math.degrees(math.atan2(bot_center[1] - bot_right[1], bot_right[0] - bot_center[0]))

    def _lerp(p0, p1, t):
        return p0 * (1.0 - t) + p1 * t

    for idx, (t0, t1) in enumerate(t_bounds):
        c_left, c_right, _, _ = pal["tiers"][idx]
        # Left face polygon
        l_pts = [
            _lerp(apex, bot_left, t0),
            _lerp(apex, bot_center, t0),
            _lerp(apex, bot_center, t1),
            _lerp(apex, bot_left, t1),
        ]
        # Right face polygon
        r_pts = [
            _lerp(apex, bot_center, t0),
            _lerp(apex, bot_right, t0),
            _lerp(apex, bot_right, t1),
            _lerp(apex, bot_center, t1),
        ]
        if idx == 4:
            l_pts = [apex, _lerp(apex, bot_center, t1), _lerp(apex, bot_left, t1)]
            r_pts = [apex, _lerp(apex, bot_right, t1), _lerp(apex, bot_center, t1)]

        ax.add_patch(Polygon(l_pts, closed=True, facecolor=c_left,
                             edgecolor="#FFFFFF", lw=0.75, zorder=3.5))
        ax.add_patch(Polygon(r_pts, closed=True, facecolor=c_right,
                             edgecolor="#FFFFFF", lw=0.75, zorder=3.5))

    # Crisp ridge shadow line along center seam
    ax.plot([apex[0], bot_center[0]], [apex[1], bot_center[1]],
            color="#475569", lw=0.65, alpha=0.45, zorder=4.2)

    # 3) Place Chinese desensitized text inside each tier (one single string per row -> zero AABB overlap!)
    # Helper: point inside left face at fraction t along ridge & fraction u from ridge toward left edge
    def _pt_left(t, u):
        p_ridge = _lerp(apex, bot_center, t)
        p_edge = _lerp(apex, bot_left, t)
        return _lerp(p_ridge, p_edge, u)

    def _pt_right(t, u):
        p_ridge = _lerp(apex, bot_center, t)
        p_edge = _lerp(apex, bot_right, t)
        return _lerp(p_ridge, p_edge, u)

    # Left face: 对应模型体系 (per-item placement matches CVPR reference & eliminates rotated AABB overlap)
    left_items = [
        # L0 row 1 (t=0.798) & row 2 (t=0.922)
        (0.798, 0.78, "指令G3", 6.8, "normal"),
        (0.798, 0.59, "代码型", 6.8, "normal"),
        (0.798, 0.40, "中文C", 6.8, "normal"),
        (0.798, 0.21, "通用W", 6.8, "normal"),
        (0.922, 0.84, "基座T", 6.6, "normal"),
        (0.922, 0.67, "开源L", 6.6, "normal"),
        (0.922, 0.50, "多语P", 6.6, "normal"),
        (0.922, 0.33, "对话V", 6.6, "normal"),
        (0.922, 0.16, "对齐S", 6.6, "normal"),
        # L1
        (0.648, 0.50, "轻量适配器架构", 8.6, "bold"),
        # L2 row 1 & row 2
        (0.418, 0.72, "交错基座", 6.5, "normal"),
        (0.418, 0.28, "视觉增强", 6.5, "normal"),
        (0.502, 0.78, "开源VL", 6.4, "normal"),
        (0.502, 0.50, "示范O", 6.4, "normal"),
        (0.502, 0.21, "少样本F", 6.4, "normal"),
        # L3 row 1 & row 2
        (0.240, 0.47, "统一交错模型", 6.5, "normal"),
        (0.320, 0.68, "联合生成", 6.4, "normal"),
        (0.320, 0.27, "梦境D", 6.4, "normal"),
    ]
    for t, u, txt, fs, fw in left_items:
        px, py = _pt_left(t, u)
        ax.text(px, py, txt, ha="center", va="center", rotation=rot_left,
                fontsize=fs, fontweight=fw, color=pal["text_dark"], zorder=5)

    # Right face: 对应评测基准
    right_items = [
        # L0 row 1 (t=0.798) & row 2 (t=0.922)
        (0.798, 0.18, "真实性", 6.6, "normal"),
        (0.798, 0.39, "常识推理", 6.6, "normal"),
        (0.798, 0.61, "科学问答", 6.6, "normal"),
        (0.798, 0.82, "综合选择", 6.6, "normal"),
        (0.922, 0.15, "多科集", 6.2, "normal"),
        (0.922, 0.32, "多语问答", 6.2, "normal"),
        (0.922, 0.50, "阅读理解", 6.2, "normal"),
        (0.922, 0.68, "复杂推理", 6.2, "normal"),
        (0.922, 0.85, "数学", 6.2, "normal"),
        # L1
        (0.648, 0.20, "综合评测", 6.9, "normal"),
        (0.648, 0.50, "多维指标", 6.9, "normal"),
        (0.648, 0.80, "跨模态集", 6.9, "normal"),
        # L2
        (0.460, 0.20, "通用基准B", 6.1, "normal"),
        (0.460, 0.55, "触石评测", 6.1, "normal"),
        (0.460, 0.84, "视觉集", 6.1, "normal"),
        # L3
        (0.285, 0.50, "核心多模态基准", 7.4, "bold"),
    ]
    for t, u, txt, fs, fw in right_items:
        px, py = _pt_right(t, u)
        ax.text(px, py, txt, ha="center", va="center", rotation=rot_right,
                fontsize=fs, fontweight=fw, color=pal["text_dark"], zorder=5)

    # Golden padlock on L4 right face
    lpx, lpy = _pt_right(0.125, 0.46)
    _draw_padlock(ax, lpx, lpy, s=0.92, body_col=pal["lock_body"], dark_col=pal["lock_dark"], z=8)

    # 4) Left diagonal arrow "层级任务等级" with L0..L4 labels
    a_start = np.array([12.0, 326.0])
    a_end = np.array([234.0, 26.0])
    ax.annotate("", xy=a_end, xytext=a_start,
                arrowprops=dict(arrowstyle="-|>", color=pal["arrow_edge"], lw=1.9, mutation_scale=13),
                zorder=5)
    # Angle of diagonal arrow (up-right in inverted y -> positive angle!)
    ang_arrow = math.degrees(math.atan2(-(a_end[1] - a_start[1]), a_end[0] - a_start[0]))
    mid_a = 0.5 * (a_start + a_end)
    ax.text(mid_a[0] - 40.0, mid_a[1] - 30.0, "层级任务等级",
            ha="center", va="center", rotation=ang_arrow,
            fontsize=11.8, fontweight="bold", color=pal["text_dark"], zorder=6)

    # L0..L4 markers along arrow
    for i, frac in enumerate([0.04, 0.25, 0.45, 0.65, 0.85]):
        pt = _lerp(a_start, a_end, frac)
        ax.text(pt[0] + 12.5, pt[1] + 9.5, f"L{i}",
                ha="center", va="center", rotation=ang_arrow,
                fontsize=7.8, fontweight="bold", color=pal["text_muted"], zorder=6)

    # 5) Bottom-left & bottom-right axis titles
    bl_mid = 0.5 * (bot_left + bot_center)
    br_mid = 0.5 * (bot_right + bot_center)
    ax.text(bl_mid[0] - 16.0, bl_mid[1] + 34.0, "对应模型体系",
            ha="center", va="center", rotation=rot_left,
            fontsize=13.5, fontweight="bold", color=pal["text_dark"], zorder=6)
    ax.text(br_mid[0] + 16.0, br_mid[1] + 34.0, "对应评测基准",
            ha="center", va="center", rotation=rot_right,
            fontsize=13.5, fontweight="bold", color=pal["text_dark"], zorder=6)


def _draw_sunburst_panel(ax, pal):
    """Draw the right-side 3-level concentric sunburst taxonomy chart (27 leaves)."""
    # Work in standard Cartesian coords centered at (0, 0), radius ~ 1.0
    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")

    # Exact 27 outer task leaves going clockwise starting from 12 o'clock (90 deg)
    leaves_p1_single = [
        "场景\n理解", "实例\n识别", "实例\n属性", "实例\n定位",
        "实例\n计数", "空间\n关系", "实例\n交互", "视觉\n推理",
        "文字\n识别", "实体\n识别", "地标\n识别", "图表\n理解",
        "视觉\n指代", "科学\n常识", "情感\n识别", "视觉\n数学",
    ]
    leaves_p1_multi = ["差异\n检测", "隐喻\n理解"]
    leaves_p1_video = ["全局视频\n理解", "动作\n识别", "动作\n预测", "流程\n理解"]
    leaves_p2 = ["上下文\n描述", "图文交错\n分析"]
    leaves_p3_img = ["文生图\n生成", "下一图\n预测"]
    leaves_p3_both = ["图文协同\n创作"]

    n_total = 27
    step = 360.0 / n_total  # 13.3333 deg per leaf
    start_top = 90.0

    # Radii (matching CVPR reference proportions closely)
    r_outer_in = 0.715
    r_outer_out = 1.000
    r_mid_in = 0.425
    r_mid_out = 0.702
    r_part_out = 0.415

    # Groups for outer & middle rings
    # (start_idx, count, mid_label, mid_color, outer_labels, outer_color, part_id)
    groups = [
        (0,  16, "单图与文本理解", pal["p1_mid"],     leaves_p1_single, pal["p1_outer_single"], 1),
        (16,  2, "多图与文本\n理解", pal["p1_mid"],   leaves_p1_multi,  pal["p1_outer_multi"],  1),
        (18,  4, "视频与文本\n理解", pal["p1_mid"],   leaves_p1_video,  pal["p1_outer_video"],  1),
        (22,  2, "图文交错\n理解", pal["p2_mid"],     leaves_p2,        pal["p2_outer"],        2),
        (24,  2, "图像\n生成",     pal["p3_mid_img"], leaves_p3_img,    pal["p3_outer_img"],    3),
        (26,  1, "图文联合\n生成", pal["p3_mid_both"], leaves_p3_both,  pal["p3_outer_both"],   3),
    ]

    # 1) Draw stepped inner Part ring (Part 1, Part 2, Part 3) creating the signature spiral notch
    part_specs = [
        (0,  22, 0.340, r_part_out, pal["p1_inner"], "模块一"),
        (22,  2, 0.275, r_part_out, pal["p2_inner"], "模块二"),
        (24,  3, 0.205, r_part_out, pal["p3_inner"], "模块三"),
    ]
    for s_idx, cnt, r_in, r_out, col, lbl in part_specs:
        th2 = start_top - s_idx * step
        th1 = th2 - cnt * step
        # Wedge draws CCW from theta1 to theta2
        w = Wedge((0, 0), r_out, th1, th2, width=(r_out - r_in),
                  facecolor=col, edgecolor="#FFFFFF", lw=1.6, zorder=2)
        ax.add_patch(w)

        # Label placement along the ring (keep upright & well clear of edges)
        if lbl == "模块一":
            ang_deg = -68.0
            rot = ang_deg + 90.0
            rr = 0.5 * (r_in + r_out)
        elif lbl == "模块二":
            ang_deg = 0.5 * (th1 + th2)
            rot = ang_deg - 90.0
            rr = 0.352
        else:
            ang_deg = 0.5 * (th1 + th2)
            rot = ang_deg - 90.0
            rr = 0.342
        rad = math.radians(ang_deg)
        ax.text(rr * math.cos(rad), rr * math.sin(rad), lbl,
                ha="center", va="center", rotation=rot,
                fontsize=6.8, fontweight="bold", color="#FFFFFF" if _is_dark(col) else pal["text_dark"],
                zorder=5)

    # 2) Draw middle ring (category ring) and outer ring (27 leaves)
    for s_idx, cnt, mid_lbl, mid_col, outer_lbls, out_col, part_id in groups:
        th2 = start_top - s_idx * step
        th1 = th2 - cnt * step
        w_mid = Wedge((0, 0), r_mid_out, th1, th2, width=(r_mid_out - r_mid_in),
                      facecolor=mid_col, edgecolor="#FFFFFF", lw=1.6, zorder=2.5)
        ax.add_patch(w_mid)

        # Middle ring label placement
        ang_mid = 0.5 * (th1 + th2)
        rad_mid = math.radians(ang_mid)
        r_lbl = 0.5 * (r_mid_in + r_mid_out)
        if cnt == 16:
            # Place horizontally at 3 o'clock just like the CVPR reference!
            ax.text(0.558, -0.02, mid_lbl, ha="center", va="center",
                    fontsize=7.3, fontweight="bold", color=pal["text_dark"], zorder=6)
        elif cnt == 4:
            # Place horizontally on the left side at 9 o'clock
            ax.text(-0.562, 0.03, mid_lbl, ha="center", va="center",
                    fontsize=6.9, fontweight="bold", color=pal["text_dark"], zorder=6)
        elif cnt == 1:
            rot = ang_mid - 90.0
            ax.text(r_lbl * math.cos(rad_mid), r_lbl * math.sin(rad_mid), mid_lbl,
                    ha="center", va="center", rotation=rot,
                    fontsize=5.6, fontweight="bold", color=pal["text_dark"], zorder=6)
        else:
            # Radial label for 2-leaf groups (Multi-image, Interleaved, Image Gen)
            rot = _radial_rot(ang_mid)
            ax.text(r_lbl * math.cos(rad_mid), r_lbl * math.sin(rad_mid), mid_lbl,
                    ha="center", va="center", rotation=rot,
                    fontsize=6.3, fontweight="bold", color=pal["text_dark"], zorder=6)

        # Outer individual leaves
        for j, leaf_txt in enumerate(outer_lbls):
            lt2 = start_top - (s_idx + j) * step
            lt1 = lt2 - step
            w_out = Wedge((0, 0), r_outer_out, lt1, lt2, width=(r_outer_out - r_outer_in),
                          facecolor=out_col, edgecolor="#FFFFFF", lw=1.45, zorder=2.5)
            ax.add_patch(w_out)

            la = 0.5 * (lt1 + lt2)
            lrad = math.radians(la)
            lr = 0.5 * (r_outer_in + r_outer_out) + 0.004
            lrot = _radial_rot(la)
            ax.text(lr * math.cos(lrad), lr * math.sin(lrad), leaf_txt,
                    ha="center", va="center", rotation=lrot,
                    fontsize=6.15, fontweight="normal", color=pal["text_dark"],
                    linespacing=1.12, zorder=6)

    # 3) Draw 3 concentric spiral arrows inside center white hole + L1, L2, L3 labels
    # Outer arrow (L3, warm terracotta), middle arrow (L2, soft mint), inner arrow (L1, sky blue)
    arrow_specs = [
        (0.268, 128, 412, pal["spiral"][2], 4.2, "L$_3$", -0.210),
        (0.198, 134, 418, pal["spiral"][1], 3.9, "L$_2$", -0.145),
        (0.128, 145, 424, pal["spiral"][0], 3.6, "L$_1$", -0.075),
    ]
    for r_arr, th_start, th_end, col, lw_pt, l_txt, y_lbl in arrow_specs:
        # Leave a clean bottom opening slightly? Reference shows nearly complete concentric rings
        # ending with crisp arrowheads at upper-left (around 120-135 deg)
        ths = np.linspace(math.radians(th_start), math.radians(th_end), 160)
        xs = r_arr * np.cos(ths)
        ys = r_arr * np.sin(ths)
        ax.plot(xs, ys, color=col, lw=lw_pt, solid_capstyle="round", zorder=4)
        # Arrowhead pointing counter-clockwise at th_start
        p_tip = np.array([r_arr * math.cos(math.radians(th_start - 10)),
                          r_arr * math.sin(math.radians(th_start - 10))])
        p_base = np.array([r_arr * math.cos(math.radians(th_start + 8)),
                           r_arr * math.sin(math.radians(th_start + 8))])
        ax.annotate("", xy=p_tip, xytext=p_base,
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=lw_pt * 0.5, mutation_scale=11),
                    zorder=4.5)
        ax.text(0.0, y_lbl, l_txt, ha="center", va="center",
                fontsize=7.2, fontweight="bold", color=pal["text_dark"], zorder=6)


def _radial_rot(ang_deg):
    """Normalize rotation angle so radial text always reads upright."""
    a = ang_deg % 360.0
    if 90.0 < a < 270.0:
        return a - 180.0
    return a


def _is_dark(hex_col):
    r, g, b = _hex_to_rgb(hex_col)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return lum < 0.56


def build_figure():
    pal = _build_colors()
    # Exact target aspect ratio 1253 / 503 = 2.491
    fig = plt.figure(figsize=(12.53, 5.03), dpi=240, facecolor="#FFFFFF")

    # Left axes: pyramid + banners (maps directly to x: [0, 755], y: [0, 503])
    ax_left = fig.add_axes([0.0, 0.0, 0.602, 1.0])
    ax_left.set_xlim(0.0, 754.0)
    ax_left.set_ylim(503.0, 0.0)  # Inverted y to match exact image pixel coordinates
    ax_left.axis("off")
    _draw_pyramid_panel(ax_left, pal)

    # Right axes: sunburst (x: [754, 1253] -> width 499, square 492x492 centered vertically)
    ax_right = fig.add_axes([0.602, 0.015, 0.394, 0.970])
    _draw_sunburst_panel(ax_right, pal)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
