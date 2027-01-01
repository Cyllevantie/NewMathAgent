# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _build_camera():
    """Perspective camera matching the 3D Brillouin zone cube orientation."""
    # Camera placed in (+x, +y, +z) octant so:
    #   k_x points down-left, k_y points right-and-slightly-down, k_z points up-slightly-left
    cam_pos = np.array([4.85, 1.05, 2.38], dtype=np.float64)
    target = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    forward = target - cam_pos
    forward /= np.linalg.norm(forward)

    # CCW roll (~10 deg) so top/bottom edges slope gently down-right and k_z tilts slightly left
    world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right0 = np.cross(forward, world_up)
    right0 /= np.linalg.norm(right0)
    up0 = np.cross(right0, forward)
    up0 /= np.linalg.norm(up0)

    roll = np.deg2rad(-10.2)
    cr, sr = np.cos(roll), np.sin(roll)
    right = cr * right0 + sr * up0
    up = -sr * right0 + cr * up0

    focal = 3.10
    return cam_pos, forward, right, up, focal


def _project_points(pts, cam_pos, forward, right, up, focal):
    """Project (N, 3) world points into screen (sx, sy, depth) coordinates."""
    rel = pts - cam_pos[None, :]
    z = rel @ forward
    x = rel @ right
    y = rel @ up
    sx = focal * x / z
    sy = focal * y / z
    return sx, sy, z


def _eval_main_sheet(p):
    """Implicit Fermi surface shell inside [-1, 1]^3.

    Defines the flared square-like hollow tube (narrowest waist at z = 0,
    flaring smoothly toward the 4 vertical corners at z = +-1).
    The 4 slender vertical oval windows on (+-1, 0, 0) & (0, +-1, 0) are
    punched cleanly through this thin shell using `_in_oval_window(p)`.
    """
    x = p[..., 0]
    y = p[..., 1]
    z = p[..., 2]
    ax = np.abs(x)
    ay = np.abs(y)
    az = np.abs(z)

    # Gently concave/diamond tubular radius profile flaring near z = +-1
    flare = 0.22 * (az ** 2.4)
    diag_flare = 0.16 * (az ** 1.5) * (np.minimum(ax, ay) ** 1.2)
    r_xy = (ax ** 2.25 + ay ** 2.25) ** (1.0 / 2.25)
    # Slight waist pinch toward the 4 flat mid-faces
    waist_pinch = 0.04 * (1.0 - az ** 2) * (1.0 - np.minimum(ax, ay))
    return r_xy - (0.68 + flare + diag_flare - waist_pinch)


def _in_oval_window(p):
    """True inside the 4 tall vertical oval windows piercing the side faces."""
    ax = np.abs(p[..., 0])
    ay = np.abs(p[..., 1])
    z = p[..., 2]
    # Slender vertical oval apertures on (+-1, 0, 0) and (0, +-1, 0)
    in_x = (ax > 0.35) & (((ay / 0.24) ** 2 + (z / 0.88) ** 2) < 1.0)
    in_y = (ay > 0.35) & (((ax / 0.24) ** 2 + (z / 0.88) ** 2) < 1.0)
    return in_x | in_y


def _eval_corner_pockets(p):
    """Signed distance to 8 spherical corner pockets centered at (+-1, +-1, +-1)."""
    q = np.abs(p) - 1.0
    r_pocket = 0.29
    return np.sqrt(np.sum(q * q, axis=-1)) - r_pocket


def _eval_normal(func, p, eps=1.5e-3):
    """Central-difference unit normal vector."""
    nx = func(p + np.array([eps, 0.0, 0.0])) - func(p - np.array([eps, 0.0, 0.0]))
    ny = func(p + np.array([0.0, eps, 0.0])) - func(p - np.array([0.0, eps, 0.0]))
    nz = func(p + np.array([0.0, 0.0, eps])) - func(p - np.array([0.0, 0.0, eps]))
    n = np.stack([nx, ny, nz], axis=-1)
    norm = np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
    return n / norm


def _ray_box_intersect(orig, dirs, half=1.0):
    """Slab intersection of rays orig + t * dirs with [-half, half]^3."""
    inv_d = np.where(np.abs(dirs) > 1e-9, 1.0 / np.where(np.abs(dirs) > 1e-9, dirs, 1.0), 1e12)
    t1 = (-half - orig[None, :]) * inv_d
    t2 = (half - orig[None, :]) * inv_d
    tmin = np.max(np.minimum(t1, t2), axis=-1)
    tmax = np.min(np.maximum(t1, t2), axis=-1)
    hit = (tmax > tmin) & (tmax > 0.0)
    tmin = np.maximum(tmin, 0.0)
    return hit, tmin, tmax


def _trace_implicit(func, orig, dirs, tmin, tmax, n_steps=84, n_bisect=6, hole_func=None):
    """Vectorized first zero-crossing ray marcher inside [tmin, tmax], skipping optional holes."""
    M = dirs.shape[0]
    ts = np.linspace(0.0, 1.0, n_steps, dtype=np.float64)
    hit_t = np.full(M, np.inf, dtype=np.float64)
    found = np.zeros(M, dtype=bool)
    chunk = 25000
    for s0 in range(0, M, chunk):
        s1 = min(s0 + chunk, M)
        d_c = dirs[s0:s1]
        t0_c = tmin[s0:s1]
        t1_c = tmax[s0:s1]
        t_grid = t0_c[:, None] + (t1_c - t0_c)[:, None] * ts[None, :]
        pts = orig[None, None, :] + t_grid[:, :, None] * d_c[:, None, :]
        vals = func(pts)
        # Detect sign changes between consecutive steps
        sc = (vals[:, :-1] * vals[:, 1:]) <= 0.0
        if hole_func is not None:
            # Skip any crossing whose midpoint lies inside an open oval window
            pts_mid = 0.5 * (pts[:, :-1, :] + pts[:, 1:, :])
            sc &= ~hole_func(pts_mid)
        has_sc = np.any(sc, axis=1)
        if not np.any(has_sc):
            continue
        idx_first = np.argmax(sc[has_sc], axis=1)
        c_idx = np.where(has_sc)[0]
        ta = t_grid[c_idx, idx_first]
        tb = t_grid[c_idx, idx_first + 1]
        va = vals[c_idx, idx_first]
        dh = d_c[c_idx]
        for _ in range(n_bisect):
            tm = 0.5 * (ta + tb)
            pm = orig[None, :] + tm[:, None] * dh
            vm = func(pm)
            go_right = (va * vm) > 0.0
            ta = np.where(go_right, tm, ta)
            va = np.where(go_right, vm, va)
            tb = np.where(go_right, tb, tm)
        hit_t[s0 + c_idx] = 0.5 * (ta + tb)
        found[s0 + c_idx] = True
    return found, hit_t


def _build_colormaps():
    """Return (main_cmap, pocket_rgb, is_recolored)."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        main_cmap = plt.get_cmap(cmap_env)
        if pal_env or custom_env:
            pal = get_palette("auto")
            pocket_rgb = np.array(matplotlib.colors.to_rgb(pal[0]), dtype=np.float64)
        else:
            pocket_rgb = np.array(main_cmap(0.12)[:3], dtype=np.float64)
        return main_cmap, pocket_rgb, True

    if pal_env or custom_env:
        pal = get_palette("auto")
        stops = list(pal[:4]) if len(pal) >= 4 else list(pal)
        if len(stops) == 1:
            stops = [stops[0], "#FFFFFF"]
        elif len(stops) == 2:
            stops = [stops[0], "#F0F0F5", stops[1]]
        else:
            mid = len(stops) // 2
            stops = [stops[0], stops[1], "#F4F2F6", stops[-1]] if mid >= 1 else stops
        main_cmap = LinearSegmentedColormap.from_list("recolored_main", stops, N=256)
        pocket_rgb = np.array(matplotlib.colors.to_rgb(pal[0]), dtype=np.float64)
        return main_cmap, pocket_rgb, True

    # Exact reference palette (slate-indigo -> royal periwinkle blue -> lavender-white -> bright coral red)
    ref_stops = [
        (0.00, "#4343B8"),
        (0.28, "#5555D0"),
        (0.48, "#8E8DE7"),
        (0.60, "#EFECEF"),
        (0.73, "#F4BDBD"),
        (0.86, "#F36B67"),
        (1.00, "#F94842"),
    ]
    main_cmap = LinearSegmentedColormap.from_list("fermi_ref", ref_stops, N=256)
    pocket_rgb = np.array([0.05, 0.08, 1.00], dtype=np.float64)
    return main_cmap, pocket_rgb, False


def _render_fermi_rgba(width, height, cam_pos, forward, right, up, focal, xlim, ylim):
    """Ray-cast the Fermi surface and 8 corner pockets into an RGBA image."""
    xs = np.linspace(xlim[0], xlim[1], width, dtype=np.float64)
    ys = np.linspace(ylim[1], ylim[0], height, dtype=np.float64)  # top to bottom
    gx, gy = np.meshgrid(xs, ys)

    dirs = forward[None, None, :] + (gx / focal)[:, :, None] * right[None, None, :] + (gy / focal)[:, :, None] * up[None, None, :]
    dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
    dirs_flat = dirs.reshape(-1, 3)

    hit_box, tmin, tmax = _ray_box_intersect(cam_pos, dirs_flat, half=1.0)
    rgba = np.zeros((height * width, 4), dtype=np.float64)

    if not np.any(hit_box):
        return rgba.reshape(height, width, 4)

    b_idx = np.where(hit_box)[0]
    d_b = dirs_flat[b_idx]
    t0_b = tmin[b_idx]
    t1_b = tmax[b_idx]

    found_main, t_main = _trace_implicit(
        _eval_main_sheet, cam_pos, d_b, t0_b, t1_b, n_steps=110, n_bisect=6, hole_func=_in_oval_window
    )
    found_pock, t_pock = _trace_implicit(_eval_corner_pockets, cam_pos, d_b, t0_b, t1_b, n_steps=64, n_bisect=5)

    # Slight extra check for the box-cut caps of the 8 corner pockets?
    # Reference pockets are open spherical shells facing into the corner (clipped cleanly at box faces).
    use_main = found_main & (t_main <= t_pock)
    use_pock = found_pock & (t_pock < t_main)

    main_cmap, pocket_rgb, is_recolored = _build_colormaps()

    # Lighting directions in world space
    light1 = 0.60 * (-forward) + 0.50 * right + 0.62 * up
    light1 /= np.linalg.norm(light1)
    light2 = 0.50 * (-forward) - 0.60 * right + 0.30 * up
    light2 /= np.linalg.norm(light2)
    light_rim = 0.25 * (-forward) + 0.72 * right - 0.35 * up
    light_rim /= np.linalg.norm(light_rim)

    # Shade main Fermi surface sheet
    if np.any(use_main):
        m_loc = np.where(use_main)[0]
        p_hit = cam_pos[None, :] + t_main[m_loc, None] * d_b[m_loc]
        n = _eval_normal(_eval_main_sheet, p_hit)
        view = -d_b[m_loc]
        ndv = np.sum(n * view, axis=-1)
        # Double-sided surface: flip normal toward camera, track interior faces
        is_inner = ndv < 0.0
        n = np.where(is_inner[:, None], -n, n)
        ndv = np.abs(ndv)

        # Scalar quantity mapped to colormap:
        #   blue/indigo on smooth vertical walls; silvery-white -> coral-red on
        #   the upper/lower flared corners and along the upper/lower lips of the oval windows.
        ax_p = np.abs(p_hit[:, 0])
        ay_p = np.abs(p_hit[:, 1])
        az_p = np.abs(p_hit[:, 2])

        # Distance to the oval window edges on (+-1, 0, 0) and (0, +-1, 0)
        d_oval_x = np.sqrt((ay_p / 0.24) ** 2 + (az_p / 0.88) ** 2)
        d_oval_y = np.sqrt((ax_p / 0.24) ** 2 + (az_p / 0.88) ** 2)
        rim_x = np.exp(-((d_oval_x - 1.0) / 0.28) ** 2) * np.clip((ax_p - 0.50) / 0.20, 0.0, 1.0)
        rim_y = np.exp(-((d_oval_y - 1.0) / 0.28) ** 2) * np.clip((ay_p - 0.50) / 0.20, 0.0, 1.0)
        rim_oval = np.maximum(rim_x, rim_y)

        # Focused red glow on the top flared corners and top/bottom oval tips (matches reference!)
        corner_flare = np.clip((np.minimum(ax_p, ay_p) - 0.35) / 0.45, 0.0, 1.0) * (az_p ** 2.2)
        top_bias = np.where(p_hit[:, 2] >= 0.0, 1.0, 0.55)
        oval_tip = rim_oval * np.clip((az_p - 0.20) / 0.65, 0.0, 1.0) ** 0.9
        # White-lavender band flanking the upper half of the front oval
        oval_mid_white = rim_oval * 0.56 * np.clip(1.0 - np.abs(p_hit[:, 2]) * 0.8, 0.0, 1.0)

        val = (
            0.78 * corner_flare * top_bias
            + 0.72 * oval_tip
            + oval_mid_white
            + 0.28 * (az_p ** 3.2) * top_bias
        )
        val = np.clip(val, 0.0, 1.0)

        base_rgb = np.array(main_cmap(val)[:, :3], dtype=np.float64)

        # Crisp studio Blinn-Phong lighting matching Sci Adv clean render
        diff1 = np.clip(np.sum(n * light1[None, :], axis=-1), 0.0, 1.0)
        diff2 = np.clip(np.sum(n * light2[None, :], axis=-1), 0.0, 1.0)
        diff_rim = np.clip(np.sum(n * light_rim[None, :], axis=-1), 0.0, 1.0)

        h1 = light1[None, :] + view
        h1 /= np.linalg.norm(h1, axis=-1, keepdims=True) + 1e-12
        spec1 = np.clip(np.sum(n * h1, axis=-1), 0.0, 1.0) ** 22

        ambient = np.where(is_inner, 0.38, 0.44)
        shade = ambient + 0.56 * diff1 + 0.20 * diff2 + 0.14 * diff_rim
        if not is_recolored:
            # Smooth slate-violet shading on the left vertical wall (matches #47466F / #342F55)
            side_cool = np.clip(-p_hit[:, 1] * 0.55 + 0.15, 0.0, 1.0) * (1.0 - 0.65 * diff1)
            shadow_tint = np.array([0.72, 0.68, 0.88], dtype=np.float64)
            col = base_rgb * (shade[:, None] * (1.0 - 0.38 * side_cool[:, None] * (1.0 - shadow_tint[None, :])))
        else:
            col = base_rgb * shade[:, None]
        col += 0.24 * spec1[:, None] * np.array([1.0, 0.98, 1.0])
        col = np.clip(col, 0.0, 1.0)

        out_idx = b_idx[m_loc]
        rgba[out_idx, :3] = col
        rgba[out_idx, 3] = 1.0

    # Shade 8 corner pockets
    if np.any(use_pock):
        p_loc = np.where(use_pock)[0]
        p_hit = cam_pos[None, :] + t_pock[p_loc, None] * d_b[p_loc]
        n = _eval_normal(_eval_corner_pockets, p_hit)
        view = -d_b[p_loc]
        ndv = np.sum(n * view, axis=-1)
        is_inner = ndv < 0.0
        n = np.where(is_inner[:, None], -n, n)

        diff1 = np.clip(np.sum(n * light1[None, :], axis=-1), 0.0, 1.0)
        diff2 = np.clip(np.sum(n * light2[None, :], axis=-1), 0.0, 1.0)
        h1 = light1[None, :] + view
        h1 /= np.linalg.norm(h1, axis=-1, keepdims=True) + 1e-12
        spec1 = np.clip(np.sum(n * h1, axis=-1), 0.0, 1.0) ** 24

        depth_t = np.clip((t_pock[p_loc] - 3.9) / 3.2, 0.0, 1.0)
        if not is_recolored:
            bright_blue = np.array([0.04, 0.07, 1.00], dtype=np.float64)
            dark_blue = np.array([0.16, 0.16, 0.44], dtype=np.float64)
            base_p = (1.0 - 0.72 * depth_t[:, None]) * bright_blue[None, :] + (0.72 * depth_t[:, None]) * dark_blue[None, :]
        else:
            dark_p = pocket_rgb * 0.42
            base_p = (1.0 - 0.55 * depth_t[:, None]) * pocket_rgb[None, :] + (0.55 * depth_t[:, None]) * dark_p[None, :]

        ambient = np.where(is_inner, 0.44, 0.54)
        shade = ambient + 0.52 * diff1 + 0.18 * diff2
        col = base_p * shade[:, None] + 0.34 * spec1[:, None] * np.array([0.82, 0.86, 1.0])
        col = np.clip(col, 0.0, 1.0)

        out_idx = b_idx[p_loc]
        rgba[out_idx, :3] = col
        rgba[out_idx, 3] = 1.0

    return rgba.reshape(height, width, 4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference aspect ratio: 283 x 303 (AR = 0.934)
    fig_w, fig_h = 3.54, 3.79
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_axis_off()

    # Screen coordinate window mapped cleanly with generous native whitespace
    xlim = (-1.92, 1.48)
    ylim = (-1.82, 1.82)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect("equal", adjustable="box")

    # Tiny invisible corner anchor points to lock exact aspect ratio under bbox_inches="tight"
    ax.plot([xlim[0], xlim[1]], [ylim[0], ylim[1]], color="#FEFEFE", lw=0.1, alpha=0.02, zorder=0)

    cam_pos, forward, right, up, focal = _build_camera()

    # Compute cube vertices in [-1, 1]^3
    verts = np.array([
        [-1, -1, -1],  # 0 back-bottom-left
        [-1,  1, -1],  # 1 back-bottom-right
        [-1,  1,  1],  # 2 back-top-right
        [-1, -1,  1],  # 3 back-top-left
        [ 1, -1, -1],  # 4 front-bottom-left
        [ 1,  1, -1],  # 5 front-bottom-right
        [ 1,  1,  1],  # 6 front-top-right
        [ 1, -1,  1],  # 7 front-top-left
    ], dtype=np.float64)

    sx, sy, sz = _project_points(verts, cam_pos, forward, right, up, focal)
    # Center cube slightly right and up to leave ample room for label A and k-axis triad
    cube_cx, cube_cy = 0.06, 0.02
    sx = sx + cube_cx
    sy = sy + cube_cy

    # Shift ray-casting viewport so cube center matches (cube_cx, cube_cy)
    render_xlim = (xlim[0] - cube_cx, xlim[1] - cube_cx)
    render_ylim = (ylim[0] - cube_cy, ylim[1] - cube_cy)

    # Render high-res supersampled Fermi surface RGBA
    rgba = _render_fermi_rgba(
        width=566,
        height=606,
        cam_pos=cam_pos,
        forward=forward,
        right=right,
        up=up,
        focal=focal,
        xlim=render_xlim,
        ylim=render_ylim,
    )

    # Cube edges split into back (behind Fermi surface) and front/outer (in front)
    back_edges = [
        (0, 1),  # back bottom
        (0, 3),  # back left vertical
        (0, 4),  # left bottom
    ]
    front_edges = [
        (1, 2),  # back right vertical
        (2, 3),  # back top
        (1, 5),  # right bottom
        (2, 6),  # right top
        (3, 7),  # left top
        (4, 5),  # front bottom
        (5, 6),  # front right vertical
        (6, 7),  # front top
        (7, 4),  # front left vertical
    ]

    for i, j in back_edges:
        ax.plot([sx[i], sx[j]], [sy[i], sy[j]], color="#161616", lw=0.72, solid_capstyle="round", zorder=1)

    ax.imshow(
        rgba,
        extent=[xlim[0], xlim[1], ylim[0], ylim[1]],
        origin="upper",
        interpolation="bilinear",
        zorder=2,
    )

    for i, j in front_edges:
        ax.plot([sx[i], sx[j]], [sy[i], sy[j]], color="#111111", lw=0.80, solid_capstyle="round", zorder=3)

    # Panel label A (top-left, exact Sci Adv sans-serif style)
    ax.text(
        -1.42,
        1.32,
        "A",
        fontsize=12.5,
        fontweight="bold",
        color="#0A0A0A",
        ha="left",
        va="top",
        zorder=5,
    )

    # Coordinate triad (k_x, k_y, k_z) at bottom-left, aligned with the exact camera basis
    tri_origin = np.array([-1.06, -0.92], dtype=np.float64)
    axis_len = 0.30
    basis_axes = [
        (np.array([1.0, 0.0, 0.0]), r"$k_x$", 1.38),
        (np.array([0.0, 1.0, 0.0]), r"$k_y$", 1.36),
        (np.array([0.0, 0.0, 1.0]), r"$k_z$", 1.32),
    ]
    for vec, label, lbl_mult in basis_axes:
        dx = float(np.dot(vec, right))
        dy = float(np.dot(vec, up))
        # Normalize projection lengths slightly for clean visual balance like reference
        ex = tri_origin[0] + axis_len * dx
        ey = tri_origin[1] + axis_len * dy
        ax.annotate(
            "",
            xy=(ex, ey),
            xytext=(tri_origin[0], tri_origin[1]),
            arrowprops=dict(
                arrowstyle="-|>",
                color="#111111",
                lw=0.78,
                mutation_scale=6.5,
                shrinkA=0.0,
                shrinkB=0.0,
            ),
            zorder=4,
        )
        lx = tri_origin[0] + axis_len * lbl_mult * dx
        ly = tri_origin[1] + axis_len * lbl_mult * dy
        ax.text(
            lx,
            ly,
            label,
            fontsize=8.2,
            color="#0A0A0A",
            ha="center",
            va="center",
            zorder=5,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
