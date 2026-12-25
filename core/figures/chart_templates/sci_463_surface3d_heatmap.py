import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Polygon
from scipy.interpolate import PchipInterpolator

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


def _resolve_colors():
    """Return ribbon colormap, green-plane RGB, yellow-plane RGB, and alpha scales."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_spec = np.array(cmap(0.22)[:3])
        c_pol = np.array(cmap(0.78)[:3])
        # Blend gently with white so planes stay translucent and airy
        spec_plane_rgb = 0.50 * c_spec + 0.50 * np.ones(3)
        pol_plane_rgb = 0.50 * c_pol + 0.50 * np.ones(3)
        return cmap, tuple(spec_plane_rgb), tuple(pol_plane_rgb), 0.42, 0.44, 0.90

    if pal_env:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E86AB", "#F6AE2D", "#55A868", "#C44E52"]
        cmap = LinearSegmentedColormap.from_list("nma_ribbon", pal[: max(4, min(8, len(pal)))])
        c_spec = np.array(to_rgb(pal[2 % len(pal)]))
        c_pol = np.array(to_rgb(pal[1 % len(pal)]))
        spec_plane_rgb = 0.52 * c_spec + 0.48 * np.ones(3)
        pol_plane_rgb = 0.52 * c_pol + 0.48 * np.ones(3)
        return cmap, tuple(spec_plane_rgb), tuple(pol_plane_rgb), 0.42, 0.44, 0.90

    # Default: exact 1:1 Nature reference palette
    ribbon_stops = [
        (0.00, "#9791BC"),  # dusty violet (left end)
        (0.08, "#93A0CA"),  # periwinkle
        (0.16, "#72B2DC"),  # clear sky blue
        (0.24, "#81C3E0"),  # bright cyan-blue
        (0.32, "#87C4CC"),  # sea teal
        (0.41, "#9DC49B"),  # soft sage green
        (0.50, "#B4CE95"),  # olive-meadow green
        (0.58, "#CFDAA0"),  # chartreuse-yellow
        (0.65, "#E5E2A4"),  # pale warm yellow
        (0.73, "#E6D79A"),  # golden cream
        (0.80, "#E0C696"),  # warm ochre-sand
        (0.88, "#E4B092"),  # soft peach
        (0.95, "#E59B84"),  # salmon-coral
        (1.00, "#E0937D"),  # muted coral (right cut edge)
    ]
    cmap = LinearSegmentedColormap.from_list("ref_spec_pol", ribbon_stops)
    spec_plane_rgb = to_rgb("#DCE7D0")  # airy pale sage green
    pol_plane_rgb = to_rgb("#F7EBC2")   # airy warm cream yellow
    return cmap, spec_plane_rgb, pol_plane_rgb, 0.50, 0.58, 0.88


def _build_ribbon_rgba(x_min, x_max, y_min, y_max, top_fn, bot_fn, cmap, base_alpha, width=1640, height=1082):
    """Rasterize a smooth, anti-aliased translucent ribbon RGBA image."""
    xs = np.linspace(x_min, x_max, width)
    ys = np.linspace(y_min, y_max, height)

    top_y = top_fn(xs)
    bot_y = bot_fn(xs)

    # Anti-aliased vertical coverage mask (smooth ~1.4 px edge feather)
    dy_px = (y_max - y_min) / height
    edge_soft = 1.15 * dy_px
    grid_y = ys[:, None]  # (H, 1)
    top_2d = top_y[None, :]
    bot_2d = bot_y[None, :]

    cov_top = np.clip((top_2d - grid_y) / edge_soft + 0.5, 0.0, 1.0)
    cov_bot = np.clip((grid_y - bot_2d) / edge_soft + 0.5, 0.0, 1.0)
    mask = cov_top * cov_bot

    # Normalized horizontal position along the ribbon for rainbow gradient
    u = np.clip((xs - x_min) / (x_max - x_min), 0.0, 1.0)
    rgb_line = cmap(u)[:, :3]  # (W, 3)

    # Subtle vertical shading: slightly brighter/lighter near the top crest, slightly richer below
    span = np.maximum(top_2d - bot_2d, 1e-6)
    v = np.clip((grid_y - bot_2d) / span, 0.0, 1.0)
    # Soft 3D sheen: gently lifts luminance near bottom curve and deepens slightly near upper ridges
    shade = 0.96 + 0.08 * (1.0 - v) ** 1.6
    # Very slight extra translucency along bottom belly to reveal axes softly
    alpha_grad = base_alpha * (0.90 + 0.14 * np.sin(np.pi * np.clip(v, 0.0, 1.0)))
    # Gently taper brightness at the left peak base and right cut edge for depth
    rgb = np.clip(rgb_line[None, :, :] * shade[:, :, None], 0.0, 1.0)
    rgba = np.zeros((height, width, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = mask * alpha_grad
    return rgba


def _add_arrow(ax, p0, p1, color="#111111", lw=1.7, head_len=14, head_wid=9, zorder=3):
    """Draw a crisp Nature-style solid axis line with sharp triangular arrowhead."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = np.hypot(dx, dy)
    ux, uy = dx / dist, dy / dist
    # Line stops at base of arrowhead
    bx, by = x1 - ux * (head_len * 0.78), y1 - uy * (head_len * 0.78)
    ax.plot([x0, bx], [y0, by], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    # Slightly notched sleek triangle arrowhead
    px, py = -uy, ux
    tip = (x1, y1)
    left = (x1 - ux * head_len + px * (head_wid * 0.5), y1 - uy * head_len + py * (head_wid * 0.5))
    notch = (x1 - ux * (head_len * 0.78), y1 - uy * (head_len * 0.78))
    right = (x1 - ux * head_len - px * (head_wid * 0.5), y1 - uy * head_len - py * (head_wid * 0.5))
    ax.add_patch(Polygon([tip, left, notch, right], closed=True, facecolor=color, edgecolor="none", zorder=zorder + 0.05))


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, spec_rgb, pol_rgb, spec_alpha, pol_alpha, ribbon_alpha = _resolve_colors()

    # Canvas geometry matches reference image pixel space (820 x 541, AR = 1.516)
    W, H = 820.0, 541.0
    fig = plt.figure(figsize=(8.2, 5.41), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # 3D Oblique coordinate anchor (pixel units, y upward)
    O = np.array([308.0, 257.0])
    I_tip = np.array([308.0, 471.0])
    lam_tip = np.array([620.0, 189.0])
    P_tip = np.array([136.0, 152.0])

    # Axis direction slopes for strictly parallel translucent planes
    v_lam = lam_tip - O
    slope_lam = v_lam[1] / v_lam[0]  # ~ -0.219
    v_P = P_tip - O
    slope_P = v_P[1] / v_P[0]        # ~ +0.622

    # Intersection vertical line between the two sectioning planes
    x_int = 363.0
    y_int_top = 406.0
    plane_h = 242.0
    y_int_bot = y_int_top - plane_h  # 164.0

    # Spectrum sectioning plane (sage green, parallel to I - lambda)
    xg_L, xg_R = 225.0, 541.0
    yg_L_top = y_int_top + slope_lam * (xg_L - x_int)
    yg_R_top = y_int_top + slope_lam * (xg_R - x_int)

    # Polarization sectioning plane (cream yellow, parallel to I - P)
    xp_L, xp_R = 273.0, 453.0
    yp_L_top = y_int_top + slope_P * (xp_L - x_int)
    yp_R_top = y_int_top + slope_P * (xp_R - x_int)

    # Layer 1: Back half of green spectrum plane (left of intersection)
    green_back = Polygon(
        [
            (xg_L, yg_L_top - plane_h),
            (x_int, y_int_bot),
            (x_int, y_int_top),
            (xg_L, yg_L_top),
        ],
        closed=True,
        facecolor=spec_rgb,
        edgecolor="none",
        alpha=spec_alpha,
        zorder=1.0,
    )
    ax.add_patch(green_back)

    # Layer 2: Back half of yellow polarization plane (right/back of intersection)
    yellow_back = Polygon(
        [
            (x_int, y_int_bot),
            (xp_R, yp_R_top - plane_h),
            (xp_R, yp_R_top),
            (x_int, y_int_top),
        ],
        closed=True,
        facecolor=pol_rgb,
        edgecolor="none",
        alpha=pol_alpha,
        zorder=1.2,
    )
    ax.add_patch(yellow_back)

    # Layer 3: Subtle axis arrows (drawn behind translucent ribbon for authentic depth)
    _add_arrow(ax, O, I_tip, color="#141414", lw=2.05, head_len=17.5, head_wid=11.5, zorder=2.0)
    _add_arrow(ax, O, lam_tip, color="#141414", lw=2.05, head_len=17.5, head_wid=11.5, zorder=2.0)
    _add_arrow(ax, O, P_tip, color="#141414", lw=2.05, head_len=17.5, head_wid=11.5, zorder=2.0)

    # Layer 4: Front half of yellow polarization plane (left/front of intersection)
    # Drawn lightly in front of axes for soft occlusion on the near-viewer corner
    yellow_front = Polygon(
        [
            (xp_L, yp_L_top - plane_h),
            (x_int, y_int_bot),
            (x_int, y_int_top),
            (xp_L, yp_L_top),
        ],
        closed=True,
        facecolor=pol_rgb,
        edgecolor="none",
        alpha=pol_alpha * 0.96,
        zorder=2.4,
    )
    ax.add_patch(yellow_front)

    # Layer 5: Front half of green spectrum plane (right of intersection)
    green_front = Polygon(
        [
            (x_int, y_int_bot),
            (xg_R, yg_R_top - plane_h),
            (xg_R, yg_R_top),
            (x_int, y_int_top),
        ],
        closed=True,
        facecolor=spec_rgb,
        edgecolor="none",
        alpha=spec_alpha * 0.96,
        zorder=2.6,
    )
    ax.add_patch(green_front)

    # Very faint seam along intersection top (above ribbon crest)
    ax.plot(
        [x_int, x_int],
        [y_int_top, 294.0],
        color="#B8BDAA",
        lw=0.55,
        alpha=0.55,
        zorder=2.8,
    )

    # Layer 6: Smooth curved spectral-polarization ribbon manifold (top & bottom PCHIP contours)
    x_rib_min, x_rib_max = 166.0, 588.0

    # Carefully measured contour control points (x, y_up) from reference image
    top_ctrl = np.array([
        [166.0, 175.0],
        [176.0, 180.0],
        [185.0, 198.0],
        [195.0, 232.0],
        [199.0, 238.0],  # sharp violet peak
        [204.0, 226.0],
        [211.0, 204.0],  # sharp dip
        [217.0, 214.0],
        [226.0, 246.0],
        [235.0, 260.0],  # bright sky-blue peak
        [244.0, 250.0],
        [253.0, 232.0],
        [265.0, 215.0],  # valley before origin
        [279.0, 219.0],
        [296.0, 242.0],
        [314.0, 272.0],
        [332.0, 296.0],
        [347.0, 304.0],  # broad sage-green dome peak
        [363.0, 296.0],  # crest at dashed intersection line
        [382.0, 274.0],
        [402.0, 241.0],
        [418.0, 221.0],
        [434.0, 214.0],  # wide pale-yellow trough
        [450.0, 224.0],
        [466.0, 262.0],
        [480.0, 304.0],
        [489.0, 314.0],  # tall smooth golden peak
        [498.0, 306.0],
        [508.0, 276.0],
        [514.0, 256.0],  # sharp narrow dip
        [519.0, 286.0],
        [523.0, 297.0],  # sharp peach spike
        [527.0, 283.0],
        [531.0, 277.0],  # crisp slight notch
        [539.0, 296.0],
        [546.0, 305.0],  # broad coral-salmon peak
        [556.0, 296.0],
        [568.0, 266.0],
        [579.0, 232.0],
        [588.0, 211.0],  # crisp right cut edge
    ])

    bot_ctrl = np.array([
        [166.0, 165.0],
        [184.0, 165.0],
        [198.0, 162.0],
        [214.0, 147.0],
        [235.0, 141.0],  # gentle front belly under blue peak
        [262.0, 146.0],
        [292.0, 152.0],
        [324.0, 156.0],
        [363.0, 164.0],  # meets vertical dashed line
        [404.0, 175.0],
        [442.0, 185.0],
        [476.0, 190.0],  # gentle rise under golden peak
        [505.0, 187.0],
        [528.0, 173.0],
        [552.0, 168.0],  # gentle belly under coral peak
        [574.0, 171.0],
        [588.0, 175.0],  # crisp right cut edge
    ])

    top_fn = PchipInterpolator(top_ctrl[:, 0], top_ctrl[:, 1])
    bot_fn = PchipInterpolator(bot_ctrl[:, 0], bot_ctrl[:, 1])

    y_img_min, y_img_max = 135.0, 322.0
    ribbon_rgba = _build_ribbon_rgba(
        x_rib_min, x_rib_max, y_img_min, y_img_max, top_fn, bot_fn, cmap, ribbon_alpha
    )
    ax.imshow(
        ribbon_rgba,
        origin="lower",
        extent=(x_rib_min, x_rib_max, y_img_min, y_img_max),
        aspect="auto",
        interpolation="bilinear",
        zorder=3.2,
    )

    # Layer 7: Crisp dark-gray dashed vertical section line across ribbon at intersection
    y_dash_top = float(top_fn(x_int))
    y_dash_bot = float(bot_fn(x_int))
    ax.plot(
        [x_int, x_int],
        [y_dash_bot, y_dash_top],
        color="#55555C",
        lw=1.15,
        linestyle=(0, (3.8, 2.4)),
        solid_capstyle="butt",
        zorder=4.0,
    )

    # Layer 8: Crisp vertical leader lines pointing into the two translucent planes
    # Polarization sectioning leader line
    ax.plot([413.0, 413.0], [404.0, 463.0], color="#1C1C1C", lw=1.35, zorder=4.2)
    # Spectrum sectioning leader line
    ax.plot([497.0, 497.0], [326.0, 383.0], color="#1C1C1C", lw=1.35, zorder=4.2)

    # Layer 9: Crisp Chinese-localized & standardized physical annotations
    ax.text(
        40.0, 480.0, "a",
        fontsize=23, fontweight="bold", color="#000000",
        ha="left", va="center", zorder=5.0,
    )
    ax.text(
        294.0, 464.0, r"$I$",
        fontsize=19.5, color="#000000",
        ha="right", va="center", zorder=5.0,
    )
    ax.text(
        634.0, 189.0, r"$\lambda$",
        fontsize=19.5, color="#000000",
        ha="left", va="center", zorder=5.0,
    )
    ax.text(
        126.0, 114.0, r"$P(S_0, S_1, S_2, S_3)$",
        fontsize=17.5, color="#000000",
        ha="center", va="center", zorder=5.0,
    )
    ax.text(
        413.0, 485.0, "偏振切分",
        fontsize=18, color="#000000",
        ha="center", va="center", zorder=5.0,
    )
    ax.text(
        497.0, 405.0, "光谱切分",
        fontsize=18, color="#000000",
        ha="center", va="center", zorder=5.0,
    )
    ax.text(
        342.0, 58.0, "高维光谱与偏振",
        fontsize=18.5, color="#000000",
        ha="center", va="center", zorder=5.0,
    )

    # Subtle invisible corner anchors to preserve exact 820:541 Nature panel framing on tight save
    ax.plot([12.0, 808.0], [12.0, 529.0], alpha=0.0, lw=0.1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
