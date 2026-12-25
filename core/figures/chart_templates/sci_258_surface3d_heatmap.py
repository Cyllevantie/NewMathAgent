"""
1:1 replication of Nature Fig. 1 (d00258):
激光微腔干涉场热图与3D波面分布（光学光路示意、波导高度剖面与双阱耦合传播）。
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_twilight_cavity_cmap():
    """Custom colormap matching reference height map (dark purple -> slate blue -> pale cyan -> warm tan -> plum)."""
    stops = [
        (0.00, "#180822"),
        (0.08, "#2C1040"),
        (0.18, "#3C2060"),
        (0.28, "#4D468A"),
        (0.39, "#6D83B8"),
        (0.47, "#9FC6D8"),
        (0.52, "#C2D4DB"),
        (0.59, "#C9AA90"),
        (0.68, "#B47A63"),
        (0.80, "#86424B"),
        (0.91, "#4E1D32"),
        (1.00, "#240A1A"),
    ]
    return LinearSegmentedColormap.from_list("cavity_height", stops, N=512)


def _draw_coord_triad(ax, x0, y0, dx, dy, lx="x", ly="y", lz="z", z_dot=True, fontsize=9):
    """Draw a compact right-handed coordinate triad in axes coordinates."""
    # horizontal arrow
    ax.annotate(
        "", xy=(x0 + dx, y0), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>", color="k", lw=1.0, mutation_scale=8),
        annotation_clip=False,
    )
    ax.text(x0 + dx + 0.008, y0, f"${lx}$", transform=ax.transAxes,
            ha="left", va="center", fontsize=fontsize, clip_on=False)

    # vertical arrow
    ax.annotate(
        "", xy=(x0, y0 + dy), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>", color="k", lw=1.0, mutation_scale=8),
        annotation_clip=False,
    )
    ax.text(x0, y0 + dy + 0.008, f"${ly}$", transform=ax.transAxes,
            ha="center", va="bottom", fontsize=fontsize, clip_on=False)

    # origin circle (dot = out of page, cross = into page)
    ax.plot(x0, y0, marker="o", ms=6.2, mfc="white", mec="k", mew=0.9,
            transform=ax.transAxes, clip_on=False, zorder=10)
    if z_dot:
        ax.plot(x0, y0, marker=".", ms=2.8, mfc="k", mec="k",
                transform=ax.transAxes, clip_on=False, zorder=11)
    else:
        ax.plot(x0, y0, marker="x", ms=3.5, mfc="k", mec="k", mew=0.8,
                transform=ax.transAxes, clip_on=False, zorder=11)
    ax.text(x0 - 0.012, y0 - 0.012, f"${lz}$", transform=ax.transAxes,
            ha="right", va="top", fontsize=fontsize, clip_on=False)


def _clipped_grad(ax, verts, arr, cmap, extent, alpha=1.0, zorder=1, origin="lower", aspect="auto"):
    """Draw a smooth gradient image clipped to an arbitrary polygon."""
    poly = PathPatch(MplPath(verts), facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(poly)
    im = ax.imshow(arr, cmap=cmap, extent=extent, origin=origin, aspect=aspect,
                   alpha=alpha, zorder=zorder, interpolation="bicubic")
    im.set_clip_path(poly)
    return im, poly


def _build_panel_a(ax, recolor_active, pal, cmap_override):
    """Panel a: Optical microcavity excitation & imaging schematic."""
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    # Colors (adapt when recolor hook active)
    laser_col = pal[1] if recolor_active else "#34A835"
    laser_light = pal[1] if recolor_active else "#7AD872"
    cam_beam_col = pal[0] if recolor_active else "#E05A5A"
    dichroic_col = pal[2] if recolor_active else "#90E684"
    mirror_dark = pal[3] if recolor_active else "#8AD8EC"
    mirror_light = "#E2F7FC" if not recolor_active else "#D7E8F2"
    cavity_pink = "#F9B2B2" if not recolor_active else "#E8C5C5"
    mode_line_col = pal[0] if recolor_active else "#D94444"

    # --- Grayscale & colored gradients ---
    metal_cmap = LinearSegmentedColormap.from_list("metal", ["#6A6E73", "#D8DCE0", "#F3F5F7", "#AEB3B8", "#5E6266"])
    cam_cmap = LinearSegmentedColormap.from_list("cam", ["#7C8084", "#EFF1F3", "#9EA2A6"])
    lens_cmap = LinearSegmentedColormap.from_list("lens", ["#A9DCF0", "#EAF7FC", "#B8E4F5"])
    mirror_cmap = LinearSegmentedColormap.from_list("mirror", [mirror_dark, mirror_light])
    pink_cmap = LinearSegmentedColormap.from_list("pink_cav", ["#F69A9A", "#FBC4C4", "#F69A9A"])
    green_beam_cmap = LinearSegmentedColormap.from_list("gbeam", [(1, 1, 1, 0), laser_light, laser_col, laser_light, (1, 1, 1, 0)])
    red_beam_cmap = LinearSegmentedColormap.from_list("rbeam", [(1, 1, 1, 0), cam_beam_col, (1, 1, 1, 0)])

    gx = np.linspace(0, 1, 128)[None, :]
    gy = np.linspace(0, 1, 128)[:, None]

    # --- 1. Beams (behind optical elements) ---
    # Vertical green beam: Laser -> SLM
    g_vert = np.exp(-((gx - 0.5) / 0.25) ** 2) * (0.45 + 0.3 * gy)
    ax.imshow(g_vert, cmap=LinearSegmentedColormap.from_list(
        "gv", [(0.45, 0.85, 0.42, 0.0), (0.35, 0.80, 0.32, 0.65)] if not recolor_active
        else [(1, 1, 1, 0.0), matplotlib.colors.to_rgba(laser_col, 0.65)]
    ), extent=[0.735, 0.905, 0.405, 0.81], origin="lower", aspect="auto", zorder=1)

    # Diagonal green beam: SLM -> Dichroic mirror
    g_diag_verts = [(0.79, 0.40), (0.85, 0.43), (0.46, 0.59), (0.41, 0.54)]
    ax.add_patch(patches.Polygon(g_diag_verts, closed=True,
                                 facecolor=laser_light, alpha=0.42, edgecolor="none", zorder=1))
    ax.add_patch(patches.Polygon([(0.805, 0.408), (0.835, 0.423), (0.445, 0.578), (0.425, 0.556)],
                                 closed=True, facecolor=laser_col, alpha=0.42, edgecolor="none", zorder=1))

    # Downward focused green beam: Dichroic mirror -> Objective -> Microcavity notch
    ax.add_patch(patches.Polygon([(0.415, 0.53), (0.455, 0.53), (0.455, 0.43), (0.415, 0.43)],
                                 closed=True, facecolor=laser_col, alpha=0.40, edgecolor="none", zorder=1))
    ax.add_patch(patches.Polygon([(0.418, 0.375), (0.448, 0.375), (0.345, 0.200), (0.332, 0.200)],
                                 closed=True, facecolor=laser_col, alpha=0.58, edgecolor="none", zorder=2))

    # Red beam: Microcavity -> Objective (wide cone)
    r_cone_grad = np.exp(-((gx - 0.5) / 0.32) ** 2) * (1.0 - 0.55 * gy)
    rc_cmap = LinearSegmentedColormap.from_list(
        "rc", [(0.88, 0.30, 0.30, 0.0), (0.88, 0.30, 0.30, 0.58)] if not recolor_active
        else [(1, 1, 1, 0.0), matplotlib.colors.to_rgba(cam_beam_col, 0.58)]
    )
    _clipped_grad(ax, [(0.32, 0.255), (0.82, 0.255), (0.50, 0.38), (0.37, 0.38)],
                  r_cone_grad, rc_cmap, [0.30, 0.85, 0.25, 0.39], zorder=1)

    # Red beam: Dichroic mirror -> Lens (parallel column)
    r_col_grad = np.exp(-((gx - 0.5) / 0.32) ** 2) * np.ones_like(gy)
    _clipped_grad(ax, [(0.385, 0.52), (0.485, 0.52), (0.485, 0.72), (0.385, 0.72)],
                  r_col_grad * 0.7, rc_cmap, [0.38, 0.49, 0.52, 0.72], zorder=1)

    # Red beam: Lens -> Camera (converging cone)
    _clipped_grad(ax, [(0.385, 0.74), (0.485, 0.74), (0.440, 0.825), (0.430, 0.825)],
                  r_col_grad * (0.45 + 0.55 * gy), rc_cmap, [0.38, 0.49, 0.73, 0.83], zorder=1)

    # --- 2. Camera (top-left) ---
    # Sensor head neck
    ax.add_patch(patches.Rectangle((0.395, 0.825), 0.08, 0.016, facecolor="#C8CCD0", edgecolor="#222", lw=0.8, zorder=4))
    # Main body
    _clipped_grad(ax, [(0.335, 0.841), (0.535, 0.841), (0.535, 0.903), (0.335, 0.903)],
                  np.repeat(gy, 60, axis=1), cam_cmap, [0.335, 0.535, 0.841, 0.903], zorder=4)
    ax.add_patch(patches.Rectangle((0.335, 0.841), 0.20, 0.062, facecolor="none", edgecolor="#222", lw=0.9, zorder=5))
    # Pixelated top bar
    n_pix = 9
    pw = 0.16 / n_pix
    for k in range(n_pix):
        col = "#1E1E1E" if k % 2 == 0 else "#EFEFEF"
        ax.add_patch(patches.Rectangle((0.355 + k * pw, 0.903), pw, 0.008, facecolor=col, edgecolor="#222", lw=0.4, zorder=5))
    ax.text(0.435, 0.922, "相机", ha="center", va="bottom", fontsize=10.5, color="#111")

    # --- 3. Laser (top-right) ---
    laser_body_verts = [(0.74, 0.81), (0.90, 0.81), (0.90, 0.91), (0.74, 0.91)]
    _clipped_grad(ax, laser_body_verts, np.repeat(gx, 60, axis=0), metal_cmap, [0.74, 0.90, 0.81, 0.91], zorder=4)
    # Glowing green core inside laser tube
    g_core = np.repeat(np.exp(-((gx - 0.5) / 0.22) ** 2), 60, axis=0)
    core_cmap = LinearSegmentedColormap.from_list("core", ["#5E6468", laser_light, laser_col, laser_light, "#5E6468"])
    ax.imshow(g_core, cmap=core_cmap, extent=[0.768, 0.872, 0.815, 0.905], origin="lower", aspect="auto", zorder=5)
    # Left & right thick metallic side plates & top cap
    ax.add_patch(patches.Rectangle((0.74, 0.81), 0.032, 0.095, facecolor="#A6AAAC", edgecolor="#222", lw=0.8, zorder=6))
    ax.add_patch(patches.Rectangle((0.868, 0.81), 0.032, 0.095, facecolor="#A6AAAC", edgecolor="#222", lw=0.8, zorder=6))
    ax.add_patch(patches.Rectangle((0.735, 0.904), 0.17, 0.012, facecolor="#1A1A1A", edgecolor="#1A1A1A", lw=0.6, zorder=6))
    ax.add_patch(patches.Rectangle((0.785, 0.799), 0.07, 0.011, facecolor="#444", edgecolor="#111", lw=0.6, zorder=6))
    ax.text(0.82, 0.927, "激光器", ha="center", va="bottom", fontsize=10.5, color="#111")

    # --- 4. Biconvex Lens ---
    tt = np.linspace(-1, 1, 60)
    lx_top = 0.435 + 0.088 * tt
    ly_top = 0.728 + 0.017 * (1 - tt ** 2)
    ly_bot = 0.728 - 0.017 * (1 - tt ** 2)
    lens_verts = list(zip(lx_top, ly_top)) + list(zip(lx_top[::-1], ly_bot[::-1]))
    _clipped_grad(ax, lens_verts, np.repeat(gy, 60, axis=1), lens_cmap, [0.34, 0.53, 0.708, 0.748], zorder=4)
    ax.add_patch(patches.Polygon(lens_verts, closed=True, facecolor="none", edgecolor="#2B4250", lw=0.8, zorder=5))

    # --- 5. Dichroic Mirror ---
    dm_cx, dm_cy = 0.435, 0.562
    dm_len, dm_thick = 0.215, 0.029
    ang = np.deg2rad(46)
    ca, sa = np.cos(ang), np.sin(ang)
    u = np.array([ca, sa])
    v = np.array([-sa, ca])
    c = np.array([dm_cx, dm_cy])
    dm_verts = [
        c - 0.5 * dm_len * u - 0.5 * dm_thick * v,
        c + 0.5 * dm_len * u - 0.5 * dm_thick * v,
        c + 0.5 * dm_len * u + 0.5 * dm_thick * v,
        c - 0.5 * dm_len * u + 0.5 * dm_thick * v,
    ]
    dm_cmap = LinearSegmentedColormap.from_list("dm", [dichroic_col, "#CCF5C6", dichroic_col])
    _clipped_grad(ax, dm_verts, np.repeat(gx, 60, axis=0), dm_cmap, [0.31, 0.56, 0.45, 0.68], zorder=5)
    ax.add_patch(patches.Polygon(dm_verts, closed=True, facecolor="none", edgecolor="#1A2B1A", lw=0.95, zorder=6))
    ax.text(0.325, 0.605, "二向色镜", ha="right", va="center", fontsize=9.8, color="#111")

    # --- 6. SLM (Spatial Light Modulator) ---
    slm_cx, slm_cy = 0.825, 0.408
    slm_len, slm_thick = 0.165, 0.024
    c2 = np.array([slm_cx, slm_cy])
    slm_verts = [
        c2 - 0.5 * slm_len * u - 0.5 * slm_thick * v,
        c2 + 0.5 * slm_len * u - 0.5 * slm_thick * v,
        c2 + 0.5 * slm_len * u + 0.5 * slm_thick * v,
        c2 - 0.5 * slm_len * u + 0.5 * slm_thick * v,
    ]
    # Dark pixelated front surface
    ax.add_patch(patches.Polygon(slm_verts, closed=True, facecolor="#4A4D52", edgecolor="#111", lw=0.9, zorder=5))
    # Subtle grid lines on SLM face
    for f in np.linspace(-0.44, 0.44, 11):
        p1 = c2 + f * slm_len * u - 0.42 * slm_thick * v
        p2 = c2 + f * slm_len * u + 0.42 * slm_thick * v
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#B0B4BA", lw=0.45, zorder=6)
    ax.text(0.845, 0.352, "空间光调制器", ha="center", va="top", fontsize=8.4, color="#111")

    # --- 7. Objective ---
    obj_verts = [
        (0.355, 0.435), (0.515, 0.435),
        (0.515, 0.382), (0.495, 0.356),
        (0.375, 0.356), (0.355, 0.382),
    ]
    obj_cmap = LinearSegmentedColormap.from_list("obj", ["#BFC3C7", "#F2F4F6", "#FFFFFF", "#C9CDD2", "#9A9EA3"])
    _clipped_grad(ax, obj_verts, np.repeat(gx, 60, axis=0), obj_cmap, [0.35, 0.52, 0.35, 0.44], zorder=5)
    ax.add_patch(patches.Polygon(obj_verts, closed=True, facecolor="none", edgecolor="#444", lw=0.75, zorder=6))
    ax.plot([0.355, 0.515], [0.382, 0.382], color="#777", lw=0.6, zorder=6)
    ax.text(0.33, 0.412, "物镜", ha="right", va="center", fontsize=10.0, color="#111")

    # --- 8. Microcavity (bottom) ---
    # Top mirror slab
    top_mir_verts = [
        (0.08, 0.285), (0.93, 0.285), (0.955, 0.272),
        (0.955, 0.248), (0.055, 0.248), (0.055, 0.272),
    ]
    _clipped_grad(ax, top_mir_verts, np.repeat(gy, 60, axis=1), mirror_cmap, [0.05, 0.96, 0.245, 0.288], zorder=4)
    ax.add_patch(patches.Polygon(top_mir_verts, closed=True, facecolor="none", edgecolor="#65B8D0", lw=0.6, zorder=5))

    # Bottom mirror slab with carved waveguide cross-section profile
    prof_x = np.array([
        0.055, 0.055, 0.28, 0.305, 0.34, 0.46, 0.475, 0.475, 0.68, 0.72, 0.955, 0.955
    ])
    prof_y = np.array([
        0.095, 0.194, 0.194, 0.210, 0.187, 0.187, 0.189, 0.204, 0.204, 0.190, 0.190, 0.095
    ])
    bot_mir_verts = list(zip(prof_x, prof_y))
    _clipped_grad(ax, bot_mir_verts, np.repeat(1 - gy, 60, axis=1), mirror_cmap, [0.05, 0.96, 0.095, 0.214], zorder=4)
    ax.add_patch(patches.Polygon(bot_mir_verts, closed=True, facecolor="none", edgecolor="#65B8D0", lw=0.6, zorder=5))

    # Pink microcavity interior between top and bottom mirrors
    cav_x = np.concatenate([[0.055], prof_x[1:-1], [0.955, 0.955, 0.055]])
    cav_y = np.concatenate([[0.248], prof_y[1:-1], [0.248, 0.248, 0.248]])
    cav_verts = list(zip(cav_x, cav_y))
    _clipped_grad(ax, cav_verts, np.repeat(gy, 60, axis=1), pink_cmap, [0.05, 0.96, 0.18, 0.25], zorder=2)

    # Subtle red dashed cavity modes inside the pink region
    mx_left = np.linspace(0.32, 0.465, 35)
    mx_right = np.linspace(0.478, 0.78, 55)
    for dy_mode in [0.0, 0.011, 0.022, 0.033]:
        my_l = 0.206 + dy_mode - 0.012 * ((mx_left - 0.32) / 0.145)
        my_r = 0.216 + dy_mode - 0.008 * ((mx_right - 0.478) / 0.302)
        ax.plot(mx_left, my_l, ls="--", color=mode_line_col, lw=0.75, alpha=0.82, zorder=3)
        ax.plot(mx_right, my_r, ls="--", color=mode_line_col, lw=0.75, alpha=0.82, zorder=3)

    # Dark edge highlighting the carved notch/profile inside bottom mirror
    ax.plot(prof_x[2:-2], prof_y[2:-2], color="#2F8CA8", lw=0.9, zorder=5)

    ax.text(0.505, 0.074, "微腔", ha="center", va="top", fontsize=10.5, color="#111")

    # Coordinate triad for Panel a (x right, z up, y into page)
    _draw_coord_triad(ax, 0.055, 0.048, 0.175, 0.078, lx="x", ly="z", lz="y", z_dot=False, fontsize=9.8)


def _generate_cavity_height_map(rng):
    """Synthesize realistic 2D height map (nm) matching reference Fig. 1b."""
    nx, ny = 840, 140
    x = np.linspace(-950.0, 730.0, nx)
    y = np.linspace(-42.0, 42.0, ny)
    X, Y = np.meshgrid(x, y)

    H = np.zeros_like(X)

    # Smooth step masks for left (x < -8) and right (x >= -8) sections
    left_m = 0.5 * (1.0 - np.tanh((X + 10.0) / 3.0))
    right_m = 0.5 * (1.0 + np.tanh((X + 6.0) / 3.0))

    # --- Left section (x = -915 to -10): symmetric tuning-fork / coupled ridges ---
    active_l = 0.5 * (1.0 + np.tanh((X + 914.0) / 4.0)) * left_m
    yl_top = 13.0
    yl_bot = -13.0
    taper = np.exp(-np.clip(X + 908.0, 0, None) / 145.0)
    w_wall_l = 6.2 + 5.0 * taper
    h_wall_l = 10.2 + 4.4 * taper

    # Super-Gaussian flat-top walls matching solid bright tan bars in reference
    wall_l_top = h_wall_l * np.exp(-0.5 * (np.abs(Y - yl_top) / w_wall_l) ** 2.6)
    wall_l_bot = h_wall_l * np.exp(-0.5 * (np.abs(Y - yl_bot) / w_wall_l) ** 2.6)
    # Left end cap wall closing the U-shape at x = -906 (produces the sharp 16 nm spike!)
    end_cap = 16.4 * np.exp(-0.5 * ((X + 906.0) / 6.0) ** 2) * (0.5 * (1.0 - np.tanh((np.abs(Y) - 18.0) / 3.0)))
    # Sloped central floor decaying from ~8.0 nm at x = -895 to 0 at x = -610
    center_floor_l = np.clip(8.2 * (1.0 - np.clip(X + 898.0, 0, None) / 290.0), 0.0, 8.2) * np.exp(-0.5 * (Y / 11.5) ** 2)

    H_left = active_l * np.maximum.reduce([wall_l_top, wall_l_bot, center_floor_l, end_cap])
    H_left += active_l * 2.2 * np.exp(-0.5 * (Y / 20.0) ** 2) * taper

    # --- Right section (x = -6 to +730): shifted wider double-well waveguide ---
    yr_mid = -7.5
    dy_r = Y - yr_mid
    after_500 = np.clip((X - 500.0) / 225.0, 0.0, 1.2)
    h_well_factor = np.where(X <= 500.0, 1.0 - 0.05 * np.clip(X / 500.0, 0, 1), np.clip(0.95 * (1.0 - after_500), 0.0, 1.0))

    wall_r_top = 12.8 * np.exp(-0.5 * (np.abs(dy_r - 20.5) / 6.4) ** 2.8)
    wall_r_bot = 12.8 * np.exp(-0.5 * (np.abs(dy_r + 20.5) / 6.4) ** 2.8)
    center_bump_r = 6.1 * np.exp(-0.5 * (dy_r / 7.8) ** 2)
    well_floor_r = 4.65 * np.exp(-0.5 * (dy_r / 22.0) ** 2)

    cs_r = np.maximum(np.maximum(wall_r_top, wall_r_bot), np.maximum(center_bump_r, well_floor_r))
    outer_env_r = 0.5 * (1.0 - np.tanh((np.abs(dy_r) - 29.5) / 4.2))
    H_right = right_m * cs_r * h_well_factor * outer_env_r

    # Add narrow vertical fabrication ridge right at x = -2 (tiny seam visible in reference)
    seam = 6.5 * np.exp(-0.5 * ((X + 2.0) / 2.2) ** 2) * (0.5 * (1.0 - np.tanh((np.abs(Y - 2.0) - 28.0) / 3.0)))

    H = np.maximum(H_left + H_right, seam)

    # Background floor ~0.5 nm + gentle realistic AFM noise
    H += 0.35 + rng.normal(0.0, 0.14, size=H.shape)

    # Subtle bright dust specks along top/bottom periphery (authentic Nature interferometer detail)
    specks = [
        (-920, 27, 13.0, 2.2, 4.5),
        (-875, 36, 9.5, 2.5, 4.0),
        (-810, -29, 10.5, 2.2, 5.2),
        (-785, -34, 11.5, 2.0, 4.0),
        (-655, 35, 9.8, 2.2, 4.8),
        (-560, -28, 9.5, 2.2, 5.0),
        (-330, -34, 8.8, 2.0, 4.2),
        (-190, -32, 9.0, 2.2, 4.0),
        (-110, -36, 8.2, 2.0, 3.8),
        (510, 32, 8.5, 2.4, 3.5),
    ]
    for sx, sy, sh, wx, wy in specks:
        H += sh * np.exp(-0.5 * (((X - sx) / wx) ** 2 + ((Y - sy) / wy) ** 2))

    # Extract smooth 1D red profile (along y = 0) and green profile (along y = -15 for x in [0, 500])
    idx_red = np.argmin(np.abs(y - 0.0))
    idx_green = np.argmin(np.abs(y - (-15.0)))
    prof_red = np.interp(x, x, H[idx_red, :]) - 0.55
    # Fine-tune left spike and linear decay to match Panel b 1D curve crisply
    prof_red_clean = np.zeros_like(x)
    for i, xv in enumerate(x):
        if xv < -918:
            prof_red_clean[i] = 0.0
        elif xv < -906:
            prof_red_clean[i] = 16.2 * ((xv + 918.0) / 12.0) ** 1.6
        elif xv < -894:
            prof_red_clean[i] = 16.2 - (16.2 - 7.7) * ((xv + 906.0) / 12.0)
        elif xv < -615:
            t = (xv + 894.0) / 279.0
            prof_red_clean[i] = 7.7 * (1.0 - t) ** 1.25
        elif xv < -10:
            prof_red_clean[i] = -0.35 + 0.12 * np.sin((xv + 300) / 90.0)
        elif xv < 5:
            t = (xv + 10.0) / 15.0
            prof_red_clean[i] = -0.3 + 4.7 * (0.5 * (1.0 - np.cos(np.pi * t)))
        elif xv < 500:
            prof_red_clean[i] = 4.45 - 0.35 * ((xv - 5.0) / 495.0) ** 2.2
        else:
            t = (xv - 500.0) / 230.0
            prof_red_clean[i] = max(-0.2, 4.1 * (1.0 - t))

    prof_red_clean += rng.normal(0.0, 0.18, size=x.shape)
    mask_g = (x >= 0.0) & (x <= 500.0)
    xg = x[mask_g]
    prof_green = 4.50 - 0.32 * (xg / 500.0) ** 2.2 + rng.normal(0.0, 0.18, size=xg.shape)

    return x, y, np.clip(H, 0.0, 20.5), prof_red_clean, xg, prof_green


def _generate_coupling_strips(rng):
    """Generate the three 2D propagation intensity maps |psi_{m,a}|^2 for panel c."""
    nx, ny = 360, 48
    x = np.linspace(0, 650, nx)
    y = np.linspace(-1, 1, ny)
    X, Y = np.meshgrid(x, y)

    # Two waveguide modes centered at y = +0.42 (psi_m) and y = -0.42 (psi_a)
    mode_m = np.exp(-0.5 * ((Y - 0.42) / 0.24) ** 2)
    mode_a = np.exp(-0.5 * ((Y + 0.42) / 0.24) ** 2)

    # 1. Top strip: Delta > hbar*J_0 -> vivid sustained out-of-phase spatial beating across 0..650 um
    k_beat = 2 * np.pi / 106.0  # ~6.2 bright blobs per channel across 650 um
    env_1 = 0.90 + 0.10 * np.exp(-X / 220.0)
    mod_1 = 0.88 + 0.12 * np.cos(2 * np.pi * X / 215.0 + 0.3)
    mode_m_c = np.exp(-0.5 * ((Y - 0.42) / 0.28) ** 2)
    mode_a_c = np.exp(-0.5 * ((Y + 0.42) / 0.28) ** 2)
    im_top = (
        env_1 * mod_1 * (
            (np.cos(0.5 * k_beat * X) ** 2 * 0.88 + 0.16) * mode_m_c
            + (np.sin(0.5 * k_beat * X) ** 2 * 0.92 + 0.14) * mode_a_c
        )
    )
    im_top += 0.22 * np.exp(-0.5 * ((X - 20) / 18) ** 2) * mode_m_c
    im_top += rng.normal(0.0, 0.025, size=im_top.shape)

    # 2. Middle strip: |Delta| < hbar*J_0 -> bright launch coupling & moderate decay over 0..460 um
    env_2 = np.exp(-X / 245.0)
    im_mid = (
        env_2 * (
            (0.68 + 0.32 * np.cos(2 * np.pi * X / 110.0)) * mode_m_c * np.exp(-X / 480.0)
            + (0.55 + 0.36 * np.sin(2 * np.pi * X / 110.0 - 0.6)) * mode_a_c * (1.0 - np.exp(-X / 22.0))
        )
    )
    im_mid += 0.35 * np.exp(-0.5 * ((X - 18) / 18) ** 2) * mode_m_c
    im_mid += rng.normal(0.0, 0.024, size=im_mid.shape)

    # 3. Bottom strip: Delta < -hbar*J_0 -> vivid localized launch & rapid decay by x ~ 140 um
    im_bot = (
        1.05 * np.exp(-X / 55.0) * mode_m_c
        + 0.36 * np.exp(-X / 80.0) * (1.0 - np.exp(-X / 12.0)) * mode_a_c
        + 0.07 * np.exp(-X / 280.0) * (mode_m_c + mode_a_c) * 0.5
    )
    im_bot += rng.normal(0.0, 0.022, size=im_bot.shape)

    return x, y, [
        np.clip(im_top, 0, 1.05),
        np.clip(im_mid, 0, 1.05),
        np.clip(im_bot, 0, 1.05),
    ]


def main():
    rng = np.random.default_rng(2026)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(pal_env or custom_env)
    pal = get_palette("auto") if recolor_active else ["#D62728", "#2B8A3E", "#4E4D8F", "#8AD8EC"]

    cmap_height = plt.get_cmap(cmap_env) if cmap_env else _make_twilight_cavity_cmap()
    cmap_prop = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    # Target exact reference aspect ratio 2168/952 = 2.277
    fig = plt.figure(figsize=(13.66, 6.0), facecolor="#FFFFFF")

    # --- Panel a: Optical schematic (left column) ---
    ax_a = fig.add_axes([0.006, 0.025, 0.212, 0.945])
    _build_panel_a(ax_a, recolor_active, pal, cmap_env)
    fig.text(0.009, 0.960, "a", fontsize=14, fontweight="bold", ha="left", va="top")

    # --- Generate cavity height data ---
    x_h, y_h, H_map, prof_red, x_g, prof_green = _generate_cavity_height_map(rng)

    # --- Panel b (top): 1D Height profile ---
    ax_b1 = fig.add_axes([0.244, 0.742, 0.692, 0.218])
    red_col = pal[0] if recolor_active else "#DC2626"
    green_col = pal[1] if recolor_active else "#1B8F3A"
    ax_b1.plot(x_h, prof_red, color=red_col, lw=1.65, zorder=3)
    ax_b1.plot(x_g, prof_green, color=green_col, lw=1.65, zorder=4)
    ax_b1.set_xlim(-950, 730)
    ax_b1.set_ylim(-2.2, 17.5)
    ax_b1.set_xticks(np.arange(-900, 701, 100))
    ax_b1.set_yticks([0, 5, 10, 15])
    ax_b1.tick_params(axis="both", labelsize=9.2, direction="out", length=3.2, pad=2.5)
    ax_b1.set_xlabel(r"$x\ (\mu\mathrm{m})$", fontsize=10.2, labelpad=2.0)
    ax_b1.set_ylabel("高度 (nm)", fontsize=10.2, labelpad=4.0)
    ax_b1.spines["top"].set_visible(False)
    ax_b1.spines["right"].set_visible(False)
    ax_b1.spines["left"].set_linewidth(0.85)
    ax_b1.spines["bottom"].set_linewidth(0.85)
    fig.text(0.212, 0.960, "b", fontsize=14, fontweight="bold", ha="left", va="top")

    # --- Panel b (middle): 2D Height heatmap ---
    ax_b2 = fig.add_axes([0.244, 0.432, 0.692, 0.205])
    im_h = ax_b2.imshow(
        H_map, cmap=cmap_height, vmin=0, vmax=20,
        extent=[x_h[0], x_h[-1], y_h[0], y_h[-1]],
        origin="lower", aspect="auto", interpolation="bilinear",
    )
    # Red dashed line (upper channel / central left axis) and Green dashed line (lower right well)
    ax_b2.axhline(0.0, color=red_col, ls=(0, (6, 4)), lw=1.35, zorder=4)
    ax_b2.plot([0, 500], [-15.0, -15.0], color=green_col, ls=(0, (6, 4)), lw=1.35, zorder=4)
    # Vertical black dashed line at x = 500 (cross-section cut location)
    ax_b2.axvline(500.0, color="#111111", ls=(0, (5, 3)), lw=1.55, zorder=5)

    # White scale bars inside left of heatmap
    ax_b2.plot([-926, -926], [-21, 21], color="#FFFFFF", lw=2.3, solid_capstyle="butt", zorder=5)
    ax_b2.plot([-710, -610], [-32, -32], color="#FFFFFF", lw=2.3, solid_capstyle="butt", zorder=5)

    ax_b2.set_xlim(-950, 730)
    ax_b2.set_ylim(-42, 42)
    ax_b2.set_xticks([])
    ax_b2.set_yticks([])
    for sp in ax_b2.spines.values():
        sp.set_visible(False)

    # Coordinate triad placed neatly in white margin at bottom-left of heatmap
    _draw_coord_triad(ax_b2, -0.017, -0.105, 0.048, 0.36, lx="x", ly="y", lz="z", z_dot=True, fontsize=9.2)

    # Colorbar for height heatmap
    cax_b = fig.add_axes([0.941, 0.432, 0.014, 0.205])
    cb_b = fig.colorbar(im_h, cax=cax_b)
    cb_b.set_ticks([0, 5, 10, 15, 20])
    cb_b.ax.tick_params(labelsize=9.0, length=2.5, pad=2.5)
    cb_b.set_label("高度 (nm)", fontsize=10.2, labelpad=4.0)
    cb_b.outline.set_linewidth(0.75)

    # --- Cross-section Inset (bottom-right) ---
    ax_cs = fig.add_axes([0.742, 0.072, 0.194, 0.296])
    yy = np.linspace(-35.0, 35.0, 400)
    cs_top = 12.6 * np.exp(-0.5 * ((yy - 20.5) / 5.9) ** 2)
    cs_bot = 12.6 * np.exp(-0.5 * ((yy + 20.5) / 5.9) ** 2)
    cs_mid = 5.95 * np.exp(-0.5 * (yy / 7.8) ** 2)
    cs_base = 4.55 * np.exp(-0.5 * (yy / 22.0) ** 2)
    cs_h = np.maximum(np.maximum(cs_top, cs_bot), np.maximum(cs_mid, cs_base))
    # Smooth outer skirt cleanly down to 0 at y = +-35
    cs_h *= 0.5 * (1.0 - np.tanh((np.abs(yy) - 29.0) / 4.2))
    # Add tiny authentic roughness
    cs_h += 0.06 * np.sin(yy * 1.1) + 0.04 * np.cos(yy * 2.7)
    cs_h = np.clip(cs_h, 0.0, 13.0)

    # Gradient fill under the cross-section curve using exact same height colormap
    verts_cs = [(-35.0, 0.0)] + list(zip(yy, cs_h)) + [(35.0, 0.0)]
    h_grid = np.linspace(0.0, 20.0, 256)[:, None]
    _clipped_grad(ax_cs, verts_cs, np.repeat(h_grid, 10, axis=1),
                  cmap_height, [-35.0, 35.0, 0.0, 20.0], zorder=2, origin="lower")
    ax_cs.set_xlim(-35, 35)
    ax_cs.set_ylim(0, 13.2)
    ax_cs.set_xticks([-20, 0, 20])
    ax_cs.set_yticks([0, 2, 4, 6, 8, 10, 12])
    ax_cs.tick_params(axis="both", labelsize=9.2, direction="out", length=3.0, pad=2.5)
    ax_cs.set_xlabel(r"$y\ (\mu\mathrm{m})$", fontsize=10.2, labelpad=2.0)
    ax_cs.set_ylabel("高度 (nm)", fontsize=10.2, labelpad=3.5)
    ax_cs.spines["top"].set_visible(False)
    ax_cs.spines["right"].set_visible(False)
    ax_cs.spines["left"].set_linewidth(0.85)
    ax_cs.spines["bottom"].set_linewidth(0.85)

    # Glowing mode spheres inside the two wells (y ≈ -9.0 and y ≈ +9.0)
    ball_col = pal[0] if recolor_active else "#E62020"
    b_rgb = matplotlib.colors.to_rgb(ball_col)
    # Left ball: sharp glowing sphere (psi_m)
    ax_cs.scatter([-9.2], [5.12], s=380, color=ball_col, alpha=0.22, edgecolors="none", zorder=5)
    ax_cs.scatter([-9.2], [5.12], s=195, color=ball_col, alpha=0.92, edgecolors="#FFFFFF", linewidths=1.1, zorder=6)
    ax_cs.scatter([-9.8], [5.42], s=22, color="#FFFFFF", alpha=0.85, edgecolors="none", zorder=7)
    # Right ball: softer translucent glowing radial spot (psi_a)
    ax_cs.scatter([9.2], [5.12], s=360, color=ball_col, alpha=0.14, edgecolors="none", zorder=5)
    ax_cs.scatter([9.2], [5.12], s=210, color=ball_col, alpha=0.28, edgecolors="none", zorder=6)
    ax_cs.scatter([9.2], [5.12], s=105, color=ball_col, alpha=0.55, edgecolors="none", zorder=7)
    ax_cs.scatter([9.2], [5.12], s=35, color=ball_col, alpha=0.85, edgecolors="none", zorder=8)

    # Coupling double-headed dashed arrow and J_0 label
    ax_cs.annotate(
        "", xy=(11.2, 6.45), xytext=(-11.2, 6.45),
        arrowprops=dict(arrowstyle="<|-|>", ls="--", color="#6B5A4D", lw=1.0, mutation_scale=9),
        zorder=7,
    )
    ax_cs.text(0.0, 6.85, r"$J_0$", ha="center", va="bottom", fontsize=10.5, color="#111", zorder=8)
    ax_cs.text(-9.0, 3.85, r"$\psi_{\mathrm{m}}$", ha="center", va="top", fontsize=10.5, color="#FFFFFF", zorder=8)
    ax_cs.text(9.0, 3.85, r"$\psi_{\mathrm{a}}$", ha="center", va="top", fontsize=10.5, color="#FFFFFF", zorder=8)

    # Slanted black dashed guide lines connecting heatmap x=500 cut down to cross-section top edges
    x_cut_fig = 0.244 + 0.692 * ((500.0 - (-950.0)) / (730.0 - (-950.0)))
    y_cut_bot = 0.432
    ln1 = Line2D([x_cut_fig, 0.742], [y_cut_bot, 0.370], transform=fig.transFigure,
                 color="#111111", ls=(0, (6, 4)), lw=1.55, clip_on=False)
    ln2 = Line2D([x_cut_fig, 0.936], [y_cut_bot, 0.370], transform=fig.transFigure,
                 color="#111111", ls=(0, (6, 4)), lw=1.55, clip_on=False)
    fig.add_artist(ln1)
    fig.add_artist(ln2)

    # --- Panel c: Three stacked propagation intensity strips ---
    xc, yc, strips = _generate_coupling_strips(rng)
    box_labels = [r"$\Delta > \hbar J_0$", r"$|\Delta| < \hbar J_0$", r"$\Delta < -\hbar J_0$"]
    y_bottoms = [0.278, 0.175, 0.072]
    strip_h = 0.092

    fig.text(0.212, 0.388, "c", fontsize=14, fontweight="bold", ha="left", va="top")

    last_im_c = None
    for idx, (arr, lbl, yb) in enumerate(zip(strips, box_labels, y_bottoms)):
        ax_c = fig.add_axes([0.244, yb, 0.386, strip_h])
        last_im_c = ax_c.imshow(
            arr, cmap=cmap_prop, vmin=0.0, vmax=1.0,
            extent=[xc[0], xc[-1], yc[0], yc[-1]],
            origin="lower", aspect="auto", interpolation="bilinear",
        )
        ax_c.set_xlim(0, 650)
        ax_c.set_ylim(-1, 1)
        ax_c.set_yticks([])
        for sp in ax_c.spines.values():
            sp.set_visible(False)

        # Label box at right side (dark background with thin white border, matching Nature Fig. 1c)
        ax_c.text(
            0.975, 0.50, lbl, transform=ax_c.transAxes,
            ha="right", va="center", fontsize=9.8, color="#FFFFFF",
            bbox=dict(boxstyle="square,pad=0.22", facecolor="#08080A", edgecolor="#FFFFFF", lw=0.75, alpha=0.88),
        )

        if idx == 0:
            # psi_m / psi_a labels on the left of the top strip
            ax_c.plot([-22, 0], [0.0, 0.0], color="#111", ls="--", lw=0.95, clip_on=False)
            ax_c.text(-9, 0.42, r"$\psi_{\mathrm{m}}$", ha="right", va="center", fontsize=9.8, color="#111", clip_on=False)
            ax_c.text(-9, -0.42, r"$\psi_{\mathrm{a}}$", ha="right", va="center", fontsize=9.8, color="#111", clip_on=False)

        if idx < 2:
            ax_c.set_xticks([])
        else:
            ax_c.set_xticks([0, 200, 400, 600])
            ax_c.tick_params(axis="x", labelsize=9.2, direction="out", length=3.0, pad=11.0)
            ax_c.set_xlabel(r"$x\ (\mu\mathrm{m})$", fontsize=10.2, labelpad=2.5)
            ax_c.spines["bottom"].set_visible(True)
            ax_c.spines["bottom"].set_linewidth(0.85)
            # Coordinate triad at bottom-left of panel c, clearly above tick labels
            _draw_coord_triad(ax_c, -0.024, -0.085, 0.068, 0.72, lx="x", ly="y", lz="z", z_dot=True, fontsize=9.2)

    # Shared colorbar for Panel c
    cax_c = fig.add_axes([0.637, 0.072, 0.015, 0.298])
    cb_c = fig.colorbar(last_im_c, cax=cax_c)
    cb_c.set_ticks([0.0, 1.0])
    cb_c.set_ticklabels(["最小", "最大"])
    cb_c.ax.tick_params(labelsize=9.4, length=0, pad=4.0)
    cb_c.set_label(r"$|\psi_{\mathrm{m,a}}|^2$", fontsize=10.2, labelpad=6.0)
    cb_c.outline.set_linewidth(0.75)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
