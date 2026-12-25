# -*- coding: utf-8 -*-
"""d00313: 电子/空穴掺杂铜氧化物超导相图与四幅插图物性曲线 (1:1 Nature Physics style)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_rgba(color_a, color_b, t):
    """Linearly blend two RGB/hex colors using array t in [0, 1]."""
    ca = np.array(to_rgb(color_a), dtype=float)
    cb = np.array(to_rgb(color_b), dtype=float)
    t = np.clip(t, 0.0, 1.0)[..., None]
    return ca * (1.0 - t) + cb * t


def _build_colors():
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on or cmap_name:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        cmap = plt.get_cmap(cmap_name if cmap_name else "viridis")
        return {
            "afm": pal[0],
            "sc": pal[2],
            "tstar_hi": pal[3],
            "tstar_lo": pal[3],
            "pg_deep": cmap(0.35),
            "pg_light": cmap(0.85),
            "sm_main": cmap(0.60),
            "sm_pale": "#F2F4F8",
            "left_pink": cmap(0.72),
            "fl_edge": cmap(0.08),
            "fl_mid": cmap(0.28),
            "bi_color": pal[1],
            "tstar_dash": pal[3],
            "tpg_dash": pal[4],
            "outline_afm": "#333333",
            "outline_sc": "#222222",
            "sc_points": pal[4] if len(pal) > 4 else "#111111",
            "recolor": True,
        }

    # Exact sampled Nature Physics reference palette
    return {
        "afm": "#FF8888",
        "sc": "#FFF8B0",
        "tstar_hi": "#FFFFFF",
        "tstar_lo": "#C2FFB1",
        "pg_deep": "#94FEFB",
        "pg_light": "#E8FFFE",
        "sm_main": "#FFD6FE",
        "sm_pale": "#FFF6FE",
        "left_pink": "#FBD8FC",
        "fl_edge": "#4849EB",
        "fl_mid": "#7B7CEF",
        "bi_color": "#4AD2F6",
        "tstar_dash": "#1FB41F",
        "tpg_dash": "#B5A8B5",
        "outline_afm": "#5E5E5E",
        "outline_sc": "#2D2D2D",
        "sc_points": "#080808",
        "recolor": False,
    }


def _make_clip_patch(ax, verts):
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 1) + [MplPath.CLOSEPOLY]
    path = MplPath(np.vstack([verts, verts[0]]), codes)
    patch = PathPatch(path, facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(patch)
    return patch


def _fill_gradient_polygon(ax, verts, img_rgb, extent, zorder=1):
    """Render a smooth RGB gradient clipped strictly to polygon verts."""
    im = ax.imshow(
        img_rgb,
        origin="lower",
        extent=extent,
        aspect="auto",
        interpolation="bilinear",
        zorder=zorder,
    )
    clip = _make_clip_patch(ax, verts)
    im.set_clip_path(clip)
    return im


def main():
    c = _build_colors()

    # Exact canvas aspect ratio matching 1770 x 984 (1.7988)
    fig = plt.figure(figsize=(10.8, 6.004), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    x0 = 0.4294  # center T(K) vertical axis
    yb = 0.0945  # bottom horizontal doping axis
    yt = 0.998   # top arrow tip

    # ------------------------------------------------------------------
    # 1. Background fields (FL, left lavender fade, PG cyan, SM magenta)
    # ------------------------------------------------------------------
    nx, ny = 520, 320
    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    XX, YY = np.meshgrid(xs, ys)

    # 1a. Left side background (white top -> soft pink/magenta bottom + FL blue wedge)
    left_rgb = np.ones((ny, nx, 3), dtype=float)
    # Horizontal boundary where soft pink appears on far left (around y=0.315)
    t_pink = np.clip((0.318 - YY) / 0.015, 0.0, 1.0)
    # Subtle pale pink fading slightly rightward near SC bottom
    t_fade_x = np.clip((x0 - XX) / 0.14, 0.0, 1.0)
    pink_col = np.array(to_rgb(c["left_pink"]))
    white_col = np.array([1.0, 1.0, 1.0])
    # Slightly stronger pink in the lower-left band below the inset
    pink_strength = t_pink * (0.48 + 0.52 * np.clip((YY - yb) / 0.22, 0.0, 1.0))
    pink_strength *= 0.85 * t_fade_x + 0.15
    # Also very gentle blush just below bottom-left inset (y in 0.318..0.44)
    upper_blush = np.clip((0.46 - YY) / 0.14, 0.0, 1.0) * (1.0 - t_pink) * 0.25
    tot_pink = np.clip(pink_strength + upper_blush, 0.0, 1.0)[..., None]
    left_rgb = white_col * (1.0 - tot_pink) + pink_col * tot_pink

    # Far bottom-left Fermi liquid wedge gradient: diagonal line from (0.015, 0.315) to (0.105, yb)
    d_fl_l = ((0.102 - XX) / 0.088) - ((YY - yb) / 0.235)
    t_fl_l = np.clip(d_fl_l * 1.15, 0.0, 1.0)
    t_fl_l = t_fl_l ** 1.38
    fl_edge = np.array(to_rgb(c["fl_edge"]))
    fl_mid = np.array(to_rgb(c["fl_mid"]))
    # Smooth two-stage transition: pink/white -> mid blue -> deep blue-violet at far left edge
    fl_col_l = np.where(
        (t_fl_l < 0.5)[..., None],
        left_rgb * (1.0 - (t_fl_l / 0.5)[..., None]) + fl_mid * ((t_fl_l / 0.5)[..., None]),
        fl_mid * (1.0 - ((t_fl_l - 0.5) / 0.5)[..., None]) + fl_edge * (((t_fl_l - 0.5) / 0.5)[..., None]),
    )
    # Apply only for x < x0 and y >= yb
    mask_l = (XX <= x0) & (YY >= yb) & (XX >= 0.014)
    left_rgb[mask_l] = fl_col_l[mask_l]
    # Pure white outside plot axes margins
    left_rgb[YY < yb] = 1.0
    left_rgb[XX < 0.014] = 1.0

    # Draw left background clipped to [0.014, x0] x [yb, 1.0]
    _fill_gradient_polygon(
        ax,
        np.array([[0.014, yb], [x0, yb], [x0, 1.0], [0.014, 1.0]]),
        left_rgb,
        extent=[0.0, 1.0, 0.0, 1.0],
        zorder=0.5,
    )

    # 1b. Right side Pseudogap (PG) cyan gradient up to T_PG boundary
    # T_PG dashed boundary curve coordinates (from top to p* at bottom)
    tpg_y = np.array([0.0945, 0.24, 0.38, 0.48, 0.58, 0.72, 0.86, 1.00])
    tpg_x = np.array([0.768, 0.757, 0.742, 0.725, 0.703, 0.668, 0.629, 0.589])
    f_tpg_x = PchipInterpolator(tpg_y, tpg_x)
    tpg_y_fine = np.linspace(yb, 1.00, 240)
    tpg_x_fine = f_tpg_x(tpg_y_fine)

    # Pseudogap polygon
    pg_verts = np.vstack([
        [x0, yb],
        [0.768, yb],
        np.column_stack([tpg_x_fine, tpg_y_fine]),
        [x0, 1.00],
    ])
    # Smooth cyan gradient: strongest near x=0.47..0.56, fading cleanly to light cyan/white at T_PG
    x_tpg_grid = np.interp(YY, tpg_y_fine, tpg_x_fine)
    frac_pg = np.clip((XX - x0) / np.maximum(x_tpg_grid - x0, 1e-3), 0.0, 1.0)
    # Slight vertical glow (brightest cyan near mid-height y=0.35..0.75)
    t_pg_col = np.clip(0.10 + 0.90 * (frac_pg ** 1.15), 0.0, 1.0)
    pg_rgb = _blend_rgba(c["pg_deep"], c["pg_light"], t_pg_col)
    if not c["recolor"]:
        # Very soft blend toward white near top center and edge
        edge_white = np.clip((frac_pg - 0.84) / 0.16, 0.0, 1.0) * 0.65
        pg_rgb = pg_rgb * (1.0 - edge_white[..., None]) + 1.0 * edge_white[..., None]
    _fill_gradient_polygon(ax, pg_verts, pg_rgb, extent=[0.0, 1.0, 0.0, 1.0], zorder=1.0)

    # 1c. Right side Strange Metal (SM) magenta/pink gradient + FL blue wedge
    sm_verts = np.vstack([
        np.column_stack([tpg_x_fine, tpg_y_fine]),
        [0.986, 1.00],
        [0.986, yb],
    ])
    # Vertical fade: vibrant pastel pink top/mid -> pale near bottom right (y=0.095..0.28)
    t_sm_fade = np.clip((0.33 - YY) / 0.23, 0.0, 1.0)
    # Slightly stronger white glow near bottom-right corner before FL wedge
    t_sm_fade *= np.clip((XX - 0.80) / 0.12, 0.25, 1.0)
    sm_rgb = _blend_rgba(c["sm_main"], c["sm_pale"], t_sm_fade * 0.92)

    # Far bottom-right Fermi liquid wedge: diagonal from (0.910, yb) to (0.986, 0.365)
    d_fl_r = ((XX - 0.910) / 0.076) - ((YY - yb) / 0.270)
    t_fl_r = np.clip(d_fl_r * 1.15, 0.0, 1.0) ** 1.38
    fl_col_r = np.where(
        (t_fl_r < 0.5)[..., None],
        sm_rgb * (1.0 - (t_fl_r / 0.5)[..., None]) + fl_mid * ((t_fl_r / 0.5)[..., None]),
        fl_mid * (1.0 - ((t_fl_r - 0.5) / 0.5)[..., None]) + fl_edge * (((t_fl_r - 0.5) / 0.5)[..., None]),
    )
    sm_rgb = np.where((t_fl_r > 0)[..., None], fl_col_r, sm_rgb)
    _fill_gradient_polygon(ax, sm_verts, sm_rgb, extent=[0.0, 1.0, 0.0, 1.0], zorder=1.0)

    # ------------------------------------------------------------------
    # 2. Left T* green wedge (between x=0.180 and left AFM boundary)
    # ------------------------------------------------------------------
    tstar_y = np.array([0.270, 0.42, 0.58, 0.72, 0.835])
    tstar_x = np.array([0.178, 0.232, 0.286, 0.335, 0.371])
    tstar_verts = np.vstack([
        np.column_stack([tstar_x, tstar_y]),
        [x0, 0.835],
        [x0, 0.250],
    ])
    t_green = np.clip((YY - 0.27) / 0.56, 0.0, 1.0)
    if c["recolor"]:
        green_rgb = _blend_rgba(c["tstar_lo"], "#FFFFFF", 0.45 * (t_green ** 1.6))
    else:
        green_rgb = _blend_rgba("#BFFFAD", "#E8FFE2", 0.65 * (t_green ** 1.8))
    _fill_gradient_polygon(ax, tstar_verts, green_rgb, extent=[0.0, 1.0, 0.0, 1.0], zorder=1.5)

    # ------------------------------------------------------------------
    # 3. Left & Right AFM domes
    # ------------------------------------------------------------------
    # Left AFM dome (extends beneath SC down to x=0.273, y=yb)
    afm_l_y = np.array([yb, 0.19, 0.295, 0.42, 0.56, 0.68, 0.78, 0.845, 0.876, 0.884])
    afm_l_x = np.array([0.273, 0.278, 0.285, 0.296, 0.316, 0.337, 0.360, 0.382, 0.405, x0])
    f_afm_l = PchipInterpolator(afm_l_y, afm_l_x)
    yl_fine = np.linspace(yb, 0.884, 240)
    xl_fine = f_afm_l(yl_fine)
    afm_l_verts = np.vstack([
        [0.273, yb],
        np.column_stack([xl_fine, yl_fine]),
        [x0, yb],
    ])
    ax.add_patch(Polygon(afm_l_verts, closed=True, facecolor=c["afm"], edgecolor="none", zorder=2.2))

    # Left AFM upper solid edge (above SC dome intersection around y=0.292)
    mask_afm_up = yl_fine >= 0.292
    ax.plot(xl_fine[mask_afm_up], yl_fine[mask_afm_up], color=c["outline_afm"], lw=1.15, zorder=2.6)

    # Right AFM dome (narrow tall sliver right of center axis)
    afm_r_y = np.array([yb, 0.22, 0.40, 0.58, 0.72, 0.83, 0.892, 0.916])
    afm_r_x = np.array([0.481, 0.480, 0.476, 0.469, 0.461, 0.450, 0.439, x0])
    f_afm_r = PchipInterpolator(afm_r_y, afm_r_x)
    yr_fine = np.linspace(yb, 0.916, 200)
    xr_fine = f_afm_r(yr_fine)
    afm_r_verts = np.vstack([
        [x0, yb],
        np.column_stack([xr_fine, yr_fine]),
        [x0, 0.916],
    ])
    ax.add_patch(Polygon(afm_r_verts, closed=True, facecolor=c["afm"], edgecolor="none", zorder=2.2))
    ax.plot(xr_fine, yr_fine, color=c["outline_afm"], lw=2.3, solid_capstyle="round", zorder=2.8)

    # ------------------------------------------------------------------
    # 4. Left & Right SC domes (drawn over AFM bottoms)
    # ------------------------------------------------------------------
    # Left SC dome
    scl_x_pts = np.array([0.105, 0.125, 0.150, 0.175, 0.200, 0.220, 0.240, 0.265, 0.292, 0.315, 0.337])
    scl_y_pts = np.array([yb, 0.145, 0.208, 0.258, 0.294, 0.312, 0.317, 0.308, 0.275, 0.215, yb])
    f_scl = PchipInterpolator(scl_x_pts, scl_y_pts)
    scl_x = np.linspace(0.105, 0.337, 260)
    scl_y = np.maximum(f_scl(scl_x), yb)
    scl_verts = np.vstack([
        [0.105, yb],
        np.column_stack([scl_x, scl_y]),
        [0.337, yb],
    ])
    ax.add_patch(Polygon(scl_verts, closed=True, facecolor=c["sc"], edgecolor="none", zorder=3.0))
    ax.plot(scl_x, scl_y, color=c["outline_sc"], lw=1.35, zorder=3.6)

    # Dashed gray AFM continuation inside left SC dome
    mask_afm_in = (yl_fine >= yb) & (yl_fine <= 0.296)
    ax.plot(
        xl_fine[mask_afm_in],
        yl_fine[mask_afm_in],
        color="#6E6E6E",
        lw=2.0,
        linestyle=(0, (3.2, 2.2)),
        zorder=3.4,
    )

    # Dashed green T* continuation inside left SC dome down to x_FSR (x=0.160)
    g_y = np.array([yb, 0.145, 0.205, 0.255, 0.287])
    g_x = np.array([0.160, 0.165, 0.173, 0.181, 0.189])
    f_gx = PchipInterpolator(g_y, g_x)
    gy_fine = np.linspace(yb, 0.287, 100)
    ax.plot(
        f_gx(gy_fine),
        gy_fine,
        color=c["tstar_dash"],
        lw=2.1,
        linestyle=(0, (3.0, 1.8)),
        zorder=3.5,
    )

    # Left SC solid black Tc data circles along outer rising slope
    tc_pts_x = np.array([
        0.100, 0.106, 0.111, 0.116, 0.123, 0.129, 0.134, 0.139,
        0.145, 0.151, 0.157, 0.163, 0.169, 0.175, 0.181, 0.187, 0.193,
    ])
    tc_pts_y = np.array([
        yb, yb, 0.112, 0.127, 0.148, 0.163, 0.176, 0.188,
        0.201, 0.214, 0.226, 0.238, 0.249, 0.259, 0.268, 0.276, 0.283,
    ])
    ax.scatter(
        tc_pts_x,
        tc_pts_y,
        s=52,
        facecolor=c["sc_points"],
        edgecolor=c["sc_points"],
        linewidths=0.4,
        zorder=4.2,
    )

    # Right SC dome (classic asymmetric cuprate dome with pseudogap inflection)
    scr_x_pts = np.array([
        0.481, 0.505, 0.530, 0.562, 0.592, 0.625, 0.658, 0.692,
        0.725, 0.758, 0.788, 0.818, 0.848, 0.875,
    ])
    scr_y_pts = np.array([
        yb, 0.195, 0.285, 0.358, 0.405, 0.460, 0.504, 0.521,
        0.504, 0.440, 0.365, 0.275, 0.182, yb,
    ])
    f_scr = PchipInterpolator(scr_x_pts, scr_y_pts)
    scr_x = np.linspace(0.481, 0.875, 320)
    scr_y = np.maximum(f_scr(scr_x), yb)
    scr_verts = np.vstack([
        [0.481, yb],
        np.column_stack([scr_x, scr_y]),
        [0.875, yb],
    ])
    ax.add_patch(Polygon(scr_verts, closed=True, facecolor=c["sc"], edgecolor="none", zorder=3.0))
    ax.plot(scr_x, scr_y, color=c["outline_sc"], lw=1.55, zorder=3.6)

    # ------------------------------------------------------------------
    # 5. Right T_PG dashed line (full height down to p* inside SC dome)
    # ------------------------------------------------------------------
    mask_tpg_above = tpg_y_fine >= 0.415
    mask_tpg_in = tpg_y_fine <= 0.415
    ax.plot(
        tpg_x_fine[mask_tpg_above],
        tpg_y_fine[mask_tpg_above],
        color=c["tpg_dash"],
        lw=2.1,
        linestyle=(0, (3.2, 2.0)),
        zorder=3.8,
    )
    ax.plot(
        tpg_x_fine[mask_tpg_in],
        tpg_y_fine[mask_tpg_in],
        color="#9A9580" if not c["recolor"] else c["tpg_dash"],
        lw=2.1,
        linestyle=(0, (3.0, 2.0)),
        zorder=3.8,
    )

    # ------------------------------------------------------------------
    # 6. Main Axes Arrows & Ticks
    # ------------------------------------------------------------------
    # Vertical T(K) axis
    ax.annotate(
        "",
        xy=(x0, yt),
        xytext=(x0, yb - 0.002),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.26", color="#111111", lw=1.5),
        zorder=5.0,
    )
    # Horizontal doping axis (left arrow)
    ax.annotate(
        "",
        xy=(0.000, yb),
        xytext=(x0 + 0.002, yb),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.26", color="#111111", lw=1.5),
        zorder=5.0,
    )
    # Horizontal doping axis (right arrow)
    ax.annotate(
        "",
        xy=(0.999, yb),
        xytext=(x0 - 0.002, yb),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.26", color="#111111", lw=1.5),
        zorder=5.0,
    )

    # Bottom axis tick labels (exact match to reference spacing)
    left_ticks = [
        (0.059, "0.20"),
        (0.160, r"$x_{\mathrm{FSR}}$"),
        (0.237, "0.10"),
        (0.341, "0.05"),
    ]
    right_ticks = [
        (0.481, "0.05"),
        (0.581, "0.10"),
        (0.684, "0.15"),
        (0.768, r"$p^*$"),
        (0.826, "0.25"),
        (0.903, "0.30"),
    ]
    for tx, lbl in left_ticks + right_ticks:
        ax.text(tx, yb - 0.021, lbl, ha="center", va="top", fontsize=11.0, color="#111111", zorder=6.0)

    # Axis titles
    ax.text(x0 - 0.012, 0.976, r"$T$ (K)", ha="right", va="center", fontsize=11.8, color="#111111", zorder=6.0)
    ax.text(0.215, 0.016, r"电子（Ce）掺杂浓度，$x$", ha="center", va="center", fontsize=12.0, color="#111111", zorder=6.0)
    ax.text(0.735, 0.016, r"空穴掺杂浓度，$p$", ha="center", va="center", fontsize=12.0, color="#111111", zorder=6.0)

    # ------------------------------------------------------------------
    # 7. Region & Boundary Text Labels (clean Chinese physics labels)
    # ------------------------------------------------------------------
    lbl_col = "#141414"
    # Left side phase labels
    ax.text(0.045, 0.158, "费米液体", ha="center", va="center", fontsize=9.8, color="#111111", zorder=6.0)
    ax.text(0.226, 0.192, "超导", ha="center", va="center", fontsize=12.5, color=lbl_col, zorder=6.0)
    ax.text(0.371, 0.435, "反铁磁", ha="center", va="center", fontsize=12.0, color=lbl_col, zorder=6.0)
    ax.text(0.155, 0.250, r"$T_{\mathrm{c}}$", ha="right", va="center", fontsize=11.2, color=lbl_col, zorder=6.0)
    ax.text(0.289, 0.630, r"$T^*$", ha="right", va="center", fontsize=11.2, color=lbl_col, zorder=6.0)
    ax.text(0.369, 0.865, r"$T_{\mathrm{N}}$", ha="center", va="bottom", fontsize=11.2, color=lbl_col, zorder=6.0)

    # Right side phase labels
    ax.text(0.453, 0.435, "反铁磁", ha="center", va="center", fontsize=8.0, color=lbl_col, zorder=6.0)
    ax.text(0.474, 0.742, r"$T_{\mathrm{N}}$", ha="left", va="center", fontsize=11.2, color=lbl_col, zorder=6.0)
    ax.text(0.585, 0.542, "赝能隙", ha="center", va="center", fontsize=12.5, color=lbl_col, zorder=6.0)
    ax.text(0.580, 0.415, r"$T_{\mathrm{c}}$", ha="right", va="bottom", fontsize=11.2, color=lbl_col, zorder=6.0)
    ax.text(0.668, 0.238, "超导", ha="center", va="center", fontsize=13.0, color=lbl_col, zorder=6.0)
    ax.text(0.865, 0.278, "奇异金属", ha="center", va="center", fontsize=11.8, color=lbl_col, zorder=6.0)
    ax.text(0.957, 0.158, "费米液体", ha="center", va="center", fontsize=9.8, color="#111111", zorder=6.0)
    ax.text(0.682, 0.775, r"$T_{\mathrm{PG}}$", ha="left", va="center", fontsize=11.2, color=lbl_col, zorder=6.0)

    # ------------------------------------------------------------------
    # 8. Four Inset Plots
    # ------------------------------------------------------------------
    line_col = "#111111" if not c["recolor"] else c["fl_edge"]
    sq_col = "#0A0A0A" if not c["recolor"] else c["sc_points"]

    # Inset 1 (Top-Left): LCCO x = 0.159, rho(T) vs T
    ax_tl = fig.add_axes([0.072, 0.697, 0.152, 0.258], facecolor="#FFFFFF")
    t_lcco = np.linspace(0, 290, 240)
    rho_lcco = np.where(
        t_lcco < 10.0,
        0.0,
        np.where(
            t_lcco < 15.0,
            19.0 * (t_lcco - 10.0) / 5.0,
            19.0 + 0.115 * (t_lcco - 15.0) + 0.00192 * (t_lcco - 15.0) ** 2,
        ),
    )
    ax_tl.plot(t_lcco, rho_lcco, color=line_col, lw=1.4)
    ax_tl.set_xlim(0, 300)
    ax_tl.set_ylim(0, 212)
    ax_tl.set_xticks([0, 150, 300])
    ax_tl.set_yticks([0, 100, 200])
    ax_tl.tick_params(direction="in", length=3.0, width=0.85, labelsize=9.2, pad=2.5)
    ax_tl.spines["top"].set_visible(False)
    ax_tl.spines["right"].set_visible(False)
    ax_tl.spines["left"].set_linewidth(0.85)
    ax_tl.spines["bottom"].set_linewidth(0.85)
    ax_tl.set_xlabel(r"$T$ (K)", fontsize=10.2, labelpad=1.5)
    ax_tl.set_ylabel(r"$\rho(T)$ ($\mu\Omega\ \mathrm{cm}$)", fontsize=10.2, labelpad=2.0)
    ax_tl.text(0.11, 0.88, "LCCO", transform=ax_tl.transAxes, fontsize=9.8, ha="left", va="top")
    ax_tl.text(0.11, 0.74, r"$x = 0.159$", transform=ax_tl.transAxes, fontsize=9.8, ha="left", va="top")

    # Inset 2 (Bottom-Left): LCCO, A1^square vs x (reversed x-axis!)
    ax_bl = fig.add_axes([0.062, 0.451, 0.172, 0.151], facecolor="#FFFFFF")
    x_a1 = np.array([
        0.179, 0.177, 0.175, 0.173, 0.171, 0.169, 0.167, 0.165, 0.163, 0.161,
        0.159, 0.157, 0.155, 0.153, 0.151, 0.149, 0.147, 0.145, 0.143, 0.140,
        0.137, 0.134, 0.131, 0.128, 0.125,
    ])
    y_a1 = np.array([
        2.5, 2.7, 3.1, 3.5, 3.9, 4.4, 4.9, 5.2, 5.7, 6.2,
        6.5, 6.8, 7.9, 8.2, 8.4, 9.2, 10.7, 12.4, 10.9, 11.4,
        13.0, 12.1, 12.6, 14.8, 17.5,
    ])
    ax_bl.scatter(x_a1, y_a1, marker="s", s=16, facecolor=sq_col, edgecolor=sq_col, linewidths=0.3)
    ax_bl.set_xlim(0.190, 0.110)  # reversed x-axis matching reference
    ax_bl.set_ylim(0, 20.5)
    ax_bl.set_xticks([0.18, 0.15, 0.12])
    ax_bl.set_yticks([0, 10, 20])
    ax_bl.tick_params(direction="in", length=3.0, width=0.85, labelsize=9.2, pad=2.5)
    ax_bl.spines["top"].set_visible(False)
    ax_bl.spines["right"].set_visible(False)
    ax_bl.spines["left"].set_linewidth(0.85)
    ax_bl.spines["bottom"].set_linewidth(0.85)
    ax_bl.set_xlabel(r"$x$", fontsize=10.5, labelpad=1.0)
    ax_bl.set_ylabel("$A_1^{\u25a1}$ ($\\Omega\\ \\mathrm{K}^{-1}$)", fontsize=10.2, labelpad=2.0)
    ax_bl.text(0.08, 0.90, "LCCO", transform=ax_bl.transAxes, fontsize=9.8, ha="left", va="top")

    # Inset 3 (Top-Right): LSCO p = 0.20, rho(T) vs T (T-linear strange metal!)
    ax_tr = fig.add_axes([0.781, 0.688, 0.159, 0.264], facecolor="#FFFFFF")
    t_lsco = np.linspace(0, 300, 240)
    rho_lsco = np.where(
        t_lsco < 31.0,
        0.0,
        np.where(
            t_lsco < 35.0,
            35.0 * (t_lsco - 31.0) / 4.0,
            35.0 + 0.875 * (t_lsco - 35.0),
        ),
    )
    ax_tr.plot(t_lsco, rho_lsco, color=line_col, lw=1.4)
    ax_tr.set_xlim(0, 300)
    ax_tr.set_ylim(0, 305)
    ax_tr.set_xticks([0, 150, 300])
    ax_tr.set_yticks([0, 150, 300])
    ax_tr.tick_params(direction="in", length=3.0, width=0.85, labelsize=9.2, pad=2.5)
    ax_tr.spines["top"].set_visible(False)
    ax_tr.spines["right"].set_visible(False)
    ax_tr.spines["left"].set_linewidth(0.85)
    ax_tr.spines["bottom"].set_linewidth(0.85)
    ax_tr.set_xlabel(r"$T$ (K)", fontsize=10.2, labelpad=1.5)
    ax_tr.set_ylabel(r"$\rho(T)$ ($\mu\Omega\ \mathrm{cm}$)", fontsize=10.2, labelpad=2.0)
    ax_tr.text(0.11, 0.88, "LSCO", transform=ax_tr.transAxes, fontsize=9.8, ha="left", va="top")
    ax_tr.text(0.11, 0.74, r"$p = 0.20$", transform=ax_tr.transAxes, fontsize=9.8, ha="left", va="top")

    # Inset 4 (Bottom-Right): LSCO, Bi2201, Tl2201, A1^square vs p (y-axis on RIGHT!)
    ax_br = fig.add_axes([0.755, 0.440, 0.175, 0.165], facecolor="none")
    p_lsco = np.array([0.191, 0.201, 0.210, 0.230, 0.241, 0.260, 0.289])
    a_lsco = np.array([18.7, 17.9, 14.2, 11.7, 6.2, 7.1, 2.2])
    p_bi = np.array([0.205, 0.216, 0.230, 0.248, 0.260, 0.278])
    a_bi = np.array([13.5, 8.2, 9.6, 5.7, 5.4, 2.9])
    p_tl = np.array([0.225, 0.230, 0.246, 0.252, 0.271, 0.280, 0.285, 0.295, 0.300, 0.310])
    a_tl = np.array([9.9, 10.1, 6.8, 5.9, 4.7, 3.0, 2.7, 2.9, 1.0, 0.5])

    ax_br.scatter(p_lsco, a_lsco, marker="s", s=19, facecolor=sq_col, edgecolor="#111111", lw=0.4, label="LSCO", zorder=3)
    ax_br.scatter(p_bi, a_bi, marker="D", s=21, facecolor=c["bi_color"], edgecolor="#111111", lw=0.75, label="Bi2201", zorder=4)
    ax_br.scatter(p_tl, a_tl, marker="o", s=20, facecolor="#FFFFFF", edgecolor="#111111", lw=0.85, label="Tl2201", zorder=5)

    ax_br.set_xlim(0.180, 0.320)
    ax_br.set_ylim(0, 21.5)
    ax_br.set_xticks([0.2, 0.25, 0.3])
    ax_br.set_xticklabels(["0.2", "0.25", "0.3"])
    ax_br.set_yticks([0, 10, 20])
    ax_br.yaxis.tick_right()
    ax_br.yaxis.set_label_position("right")
    ax_br.tick_params(axis="both", direction="in", length=3.0, width=0.85, labelsize=9.2, pad=2.5)
    ax_br.spines["top"].set_visible(False)
    ax_br.spines["left"].set_visible(False)
    ax_br.spines["right"].set_linewidth(0.85)
    ax_br.spines["bottom"].set_linewidth(0.85)
    ax_br.set_xlabel(r"$p$", fontsize=10.5, labelpad=1.0)
    ax_br.set_ylabel("$A_1^{\u25a1}$ ($\\Omega\\ \\mathrm{K}^{-1}$)", fontsize=10.2, labelpad=9.5, rotation=-90, va="bottom")

    leg = ax_br.legend(
        loc="upper right",
        bbox_to_anchor=(0.98, 1.01),
        frameon=False,
        fontsize=8.6,
        handletextpad=0.35,
        labelspacing=0.22,
        borderaxespad=0.1,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # ------------------------------------------------------------------
    # Save figure
    # ------------------------------------------------------------------
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
