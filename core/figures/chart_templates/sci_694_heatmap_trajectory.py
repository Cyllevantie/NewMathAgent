# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _build_camera(eye, target, up=(0.0, 0.0, 1.0), fov_deg=26.0):
    eye = np.asarray(eye, dtype=float)
    target = np.asarray(target, dtype=float)
    up = np.asarray(up, dtype=float)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    cam_up = np.cross(right, fwd)
    f = 1.0 / np.tan(np.deg2rad(fov_deg) * 0.5)

    def project(pts):
        pts = np.asarray(pts, dtype=float)
        orig_shape = pts.shape[:-1]
        p = pts.reshape(-1, 3) - eye[None, :]
        x_c = p @ right
        y_c = p @ cam_up
        z_c = p @ fwd
        z_c = np.maximum(z_c, 0.1)
        sx = (x_c * f / z_c)
        sy = (y_c * f / z_c)
        out = np.stack([sx, sy, z_c], axis=-1)
        return out.reshape(orig_shape + (3,))

    return project


def _smooth_step(x, edge0, edge1):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss2d(u, v, u0, v0, su, sv, amp, rot=0.0):
    du = u - u0
    dv = v - v0
    if rot != 0.0:
        c, s = np.cos(rot), np.sin(rot)
        du, dv = c * du + s * dv, -s * du + c * dv
    return amp * np.exp(-0.5 * ((du / su) ** 2 + (dv / sv) ** 2))


def _dist_to_polyline(u, v, pts):
    d2_min = np.full_like(u, np.inf, dtype=float)
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        vx, vy = bx - ax, by - ay
        denom = vx * vx + vy * vy + 1e-12
        t = np.clip(((u - ax) * vx + (v - ay) * vy) / denom, 0.0, 1.0)
        px = ax + t * vx
        py = ay + t * vy
        d2 = (u - px) ** 2 + (v - py) ** 2
        d2_min = np.minimum(d2_min, d2)
    return np.sqrt(d2_min)


def terrain_height(u, v):
    """Sculpted 3D potential landscape matching the reference Waddington block.
    Flatter terraced foreground + moderate stepped back wall + crisp central canyon.
    Domain: (u, v) in [0, 1]^2.
      (0,0): front-bottom corner
      (0,1): left-front corner (low exit edge)
      (1,0): right-back corner (moderate stepped back-right wall)
      (1,1): top-back corner (highest source plateau proCSC)
    """
    # Gentle base slope rising toward the back (u=1) — kept moderate so proCSC is the peak
    z = 0.088 + 0.195 * _smooth_step(u, 0.22, 0.90)

    # Terraced left-back flank (v > 0.66) giving the crisp stepped left silhouette
    left_flank = _smooth_step(v, 0.64, 0.86)
    terrace = (
        0.048 * _smooth_step(u, 0.26, 0.35)
        + 0.055 * _smooth_step(u, 0.50, 0.58)
        + 0.050 * _smooth_step(u, 0.72, 0.80)
    )
    z += left_flank * (terrace - 0.045 * _smooth_step(u, 0.22, 0.88))

    # Flat-ish right foreground shelf (u < 0.62, v < 0.45), stepping up ONLY near the back edge (u > 0.68)
    back_right_step = _smooth_step(u, 0.62, 0.82) * (1.0 - _smooth_step(v, 0.18, 0.58))
    z += 0.145 * back_right_step
    z += _gauss2d(u, v, 0.82, 0.18, 0.24, 0.24, 0.055)

    # Source high plateau at top-back (proCSC) — clearly the highest region of the block
    z += _gauss2d(u, v, 0.90, 0.64, 0.24, 0.22, 0.145)
    z += _gauss2d(u, v, 0.84, 0.46, 0.20, 0.20, 0.065)

    # Central rounded ridge separating main canyon from ER Stress basin
    z += _gauss2d(u, v, 0.58, 0.46, 0.12, 0.11, 0.095, rot=-0.30)
    z += _gauss2d(u, v, 0.48, 0.52, 0.10, 0.09, 0.048, rot=-0.20)

    # Left shoulder ridge beside the main canyon
    z += _gauss2d(u, v, 0.62, 0.83, 0.16, 0.14, 0.080)
    z += _gauss2d(u, v, 0.36, 0.84, 0.16, 0.13, 0.050)
    z += _gauss2d(u, v, 0.16, 0.78, 0.14, 0.16, 0.025)

    # Small foreground lip near front-bottom corner
    z += _gauss2d(u, v, 0.08, 0.16, 0.16, 0.14, 0.022)
    z += _gauss2d(u, v, 0.25, 0.10, 0.16, 0.13, 0.025)

    # Carve main curved central canyon: proCSC -> CSC -> TA -> Early -> Late
    main_curve = [
        (0.94, 0.63),
        (0.84, 0.65),
        (0.70, 0.66),
        (0.55, 0.67),
        (0.39, 0.67),
        (0.24, 0.62),
        (0.12, 0.53),
        (0.02, 0.44),
    ]
    d_main = _dist_to_polyline(u, v, main_curve)
    z -= 0.125 * np.exp(-0.5 * (d_main / 0.075) ** 2)
    z -= 0.052 * np.exp(-0.5 * (d_main / 0.036) ** 2)

    # Carve ER Stress / revCSC branching valley wrapping around the central hill
    er_curve = [
        (0.68, 0.62),
        (0.60, 0.54),
        (0.53, 0.43),
        (0.45, 0.32),
        (0.40, 0.22),
    ]
    d_er = _dist_to_polyline(u, v, er_curve)
    z -= 0.068 * np.exp(-0.5 * (d_er / 0.078) ** 2)

    # Shallow basin around ER Stress / back-right bowl
    z -= _gauss2d(u, v, 0.46, 0.27, 0.18, 0.15, 0.052)
    z -= _gauss2d(u, v, 0.62, 0.30, 0.12, 0.11, 0.032)

    # Front-right shelf channel (Goblet / DCS branch)
    branch_curve = [
        (0.25, 0.60),
        (0.26, 0.44),
        (0.26, 0.28),
        (0.26, 0.12),
    ]
    d_br = _dist_to_polyline(u, v, branch_curve)
    z -= 0.036 * np.exp(-0.5 * (d_br / 0.065) ** 2)

    # Keep foreground wall height cleanly flat & low near front corners
    z -= 0.024 * np.exp(-0.5 * (((u - 0.0) / 0.22) ** 2 + ((v - 0.0) / 0.22) ** 2))
    z = np.maximum(z, 0.058)
    return z


def main():
    rng = np.random.default_rng(42)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Check recolor mode
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_recolor = bool(env_pal or env_custom or env_cmap)

    if has_recolor:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = (list(pal) * 3)[:10]
        c_traj1 = pal[0]
        c_traj2 = pal[1]
        c_traj3 = pal[2]
        c_traj4 = pal[3]
        c_arrow = pal[4]
        c_pro = pal[0]
        c_csc = pal[1]
        c_rev = pal[2]
        c_ta = pal[4]
        c_er = pal[5]
        c_early = pal[3]
        c_late = pal[6]
        c_side = pal[7]
        terrain_cmap = plt.get_cmap(env_cmap) if env_cmap else None
    else:
        c_traj1 = "#F2C6DC"   # pink trajectory 1
        c_traj2 = "#7A6A5E"   # brown-gray trajectory 2
        c_traj3 = "#DE4819"   # orange-red trajectory 3
        c_traj4 = "#008B38"   # emerald green trajectory 4
        c_arrow = "#F8EC7A"   # pale yellow velocity arrow
        c_pro = "#1D2470"     # deep navy
        c_csc = "#484D8C"     # slate blue-violet
        c_rev = "#B81D24"     # crimson red
        c_ta = "#EA7EB0"      # rose pink
        c_er = "#8E438E"      # purple
        c_early = "#4BB362"   # bright-mid green
        c_late = "#25662B"    # dark forest green
        c_side = "#DE9F1C"    # amber gold
        terrain_cmap = None

    # Exact aspect ratio lock to reference (2295 x 1778 -> 1.290776)
    fig = plt.figure(figsize=(10.326, 8.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to prevent bbox_inches="tight" from shifting AR
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.patch.set_alpha(0.0)
    ax_anchor.scatter([0.001, 0.999], [0.001, 0.999], s=0.5, c="#FFFFFF", alpha=0.01, linewidths=0)

    # Panel A letter in top-left outside frame
    ax_anchor.text(
        0.044, 0.946, "A",
        fontsize=20, fontweight="bold", color="#000000",
        ha="center", va="center",
    )

    # Framed 3D panel region (matching reference: x=[0.258, 0.962], y=[0.046, 0.954])
    px0, py0, pw, ph = 0.258, 0.046, 0.704, 0.908
    ax = fig.add_axes([px0, py0, pw, ph], frameon=False)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # Soft studio cyclorama backdrop gradient inside the frame
    gx = np.linspace(0.0, 1.0, 180)
    gy = np.linspace(0.0, 1.0, 180)
    GX, GY = np.meshgrid(gx, gy)
    if has_recolor:
        tint = _hex_to_rgb(c_traj1) * 0.14 + np.array([0.88, 0.88, 0.89]) * 0.86
        base_bg = np.clip(tint, 0.0, 1.0)
    else:
        base_bg = np.array([0.965, 0.964, 0.964])
    # Subtle studio light brighter on upper-left, softly shadowed toward upper-right & lower-right
    shade_bg = 1.0 - 0.125 * (0.55 * GX + 0.45 * (1.0 - GY)) - 0.035 * np.exp(-((GX - 0.92) ** 2 + (GY - 0.88) ** 2) / 0.18)
    # Soft ambient floor shadow beneath the 3D block
    shadow = 0.055 * np.exp(-(((GX - 0.53) / 0.30) ** 2 + ((GY - 0.30) / 0.16) ** 2))
    shade_bg = np.clip(shade_bg - shadow, 0.80, 1.0)
    bg_img = np.clip(base_bg[None, None, :] * shade_bg[:, :, None], 0.0, 1.0)
    ax.imshow(bg_img, extent=[0.0, 1.0, 0.0, 1.0], origin="lower", aspect="auto", zorder=0)

    # Outer dark gray panel border
    ax_anchor.add_patch(
        Rectangle((px0, py0), pw, ph, fill=False, edgecolor="#5A5A5A", linewidth=1.45, zorder=20)
    )

    # 3D camera setup matching original asymmetric angle (flatter left-front wall, steeper right-front wall)
    eye = np.array([-2.65, -1.05, 1.85])
    target = np.array([0.48, 0.46, 0.16])
    project = _build_camera(eye, target, up=(0.0, 0.0, 1.0), fov_deg=27.5)

    # Raw projection bounds mapped into panel [0,1]x[0,1] (square axes -> uniform scale preserves 3D shape)
    def to_panel(pts3d):
        p = project(pts3d)
        sx = p[..., 0] * 0.515 + 0.500
        sy = p[..., 1] * 0.515 + 0.448
        return np.stack([sx, sy, p[..., 2]], axis=-1)

    # High-resolution smooth grid for terrain clay surface
    nu, nv = 54, 54
    u_lin = np.linspace(0.0, 1.0, nu)
    v_lin = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(u_lin, v_lin, indexing="ij")
    Z = terrain_height(U, V)

    # Compute surface normals for realistic Lambertian + hemisphere studio shading
    du = u_lin[1] - u_lin[0]
    dv = v_lin[1] - v_lin[0]
    dZ_du, dZ_dv = np.gradient(Z, du, dv)
    N = np.stack([-dZ_du, -dZ_dv, np.ones_like(Z)], axis=-1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12

    light1 = np.array([-0.55, 0.48, 0.68])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([0.60, -0.35, 0.72])
    light2 /= np.linalg.norm(light2)
    view_dir = (eye - target)
    view_dir /= np.linalg.norm(view_dir)

    # Project all grid vertices
    V3 = np.stack([U, V, Z], axis=-1)
    P2 = to_panel(V3)

    # Build surface quads (back-to-front painter's algorithm)
    quads = []
    depths = []
    face_colors = []

    z_min, z_max = float(Z.min()), float(Z.max())
    # Estimate soft ambient occlusion inside valleys
    lap = (
        np.roll(Z, 1, 0) + np.roll(Z, -1, 0) + np.roll(Z, 1, 1) + np.roll(Z, -1, 1) - 4.0 * Z
    )
    ao = np.clip(1.0 - 4.5 * np.maximum(lap, 0.0), 0.70, 1.0)

    # Luminous studio clay palette stops (brighter to match reference light gray-white clay)
    c_hi = _hex_to_rgb("#F4F3F3")
    c_mid = _hex_to_rgb("#E5E3E3")
    c_lo = _hex_to_rgb("#C3C1BF")

    for i in range(nu - 1):
        for j in range(nv - 1):
            poly = [
                (P2[i, j, 0], P2[i, j, 1]),
                (P2[i + 1, j, 0], P2[i + 1, j, 1]),
                (P2[i + 1, j + 1, 0], P2[i + 1, j + 1, 1]),
                (P2[i, j + 1, 0], P2[i, j + 1, 1]),
            ]
            d = 0.25 * (P2[i, j, 2] + P2[i + 1, j, 2] + P2[i + 1, j + 1, 2] + P2[i, j + 1, 2])
            n_avg = 0.25 * (N[i, j] + N[i + 1, j] + N[i + 1, j + 1] + N[i, j + 1])
            n_avg /= np.linalg.norm(n_avg) + 1e-12
            z_avg = 0.25 * (Z[i, j] + Z[i + 1, j] + Z[i + 1, j + 1] + Z[i, j + 1])
            z_norm = np.clip((z_avg - z_min) / (z_max - z_min + 1e-12), 0.0, 1.0)
            ao_avg = 0.25 * (ao[i, j] + ao[i + 1, j] + ao[i + 1, j + 1] + ao[i, j + 1])

            diff1 = max(0.0, float(np.dot(n_avg, light1)))
            diff2 = max(0.0, float(np.dot(n_avg, light2)))
            # Subtle specular highlight on smooth clay ridges
            hvec = light1 + view_dir
            hvec /= np.linalg.norm(hvec) + 1e-12
            spec = max(0.0, float(np.dot(n_avg, hvec))) ** 18 * 0.06
            lum = np.clip((0.48 + 0.42 * diff1 + 0.16 * diff2) * ao_avg + spec, 0.42, 1.05)

            if terrain_cmap is not None:
                base_col = np.array(terrain_cmap(0.15 + 0.72 * z_norm)[:3])
                col = np.clip(base_col * (0.58 + 0.48 * lum), 0.0, 1.0)
            elif has_recolor:
                # Blend active palette colors across elevation in recolor mode so diff >= 0.15
                c_a = _hex_to_rgb(c_traj1)
                c_b = _hex_to_rgb(c_traj3)
                c_c = _hex_to_rgb(c_traj4)
                if z_norm < 0.5:
                    t = z_norm * 2.0
                    base_col = c_c * (1.0 - t) + c_a * t
                else:
                    t = (z_norm - 0.5) * 2.0
                    base_col = c_a * (1.0 - t) + c_b * t
                base_col = 0.72 * base_col + 0.28 * np.array([0.92, 0.92, 0.92])
                col = np.clip(base_col * (0.55 + 0.50 * lum), 0.0, 1.0)
            else:
                if lum >= 0.78:
                    t = (lum - 0.78) / 0.25
                    col = c_mid * (1.0 - np.clip(t, 0, 1)) + c_hi * np.clip(t, 0, 1)
                else:
                    t = (lum - 0.42) / 0.36
                    col = c_lo * (1.0 - np.clip(t, 0, 1)) + c_mid * np.clip(t, 0, 1)
                # Slightly cooler-bright upper plateau, subtly deeper valley tint
                col = np.clip(col * (0.94 + 0.07 * z_norm), 0.0, 1.0)

            quads.append(poly)
            depths.append(d)
            face_colors.append(col)

    # Also build the two visible cutaway vertical side walls (u=0 front-left wall, v=0 front-right wall)
    z_base = 0.0
    # Wall 1: u = 0, v in [0, 1] (facing front-left)
    w1_top = to_panel(np.stack([np.zeros(nv), v_lin, Z[0, :]], axis=-1))
    w1_bot = to_panel(np.stack([np.zeros(nv), v_lin, np.full(nv, z_base)], axis=-1))
    # Wall 2: v = 0, u in [0, 1] (facing front-right)
    w2_top = to_panel(np.stack([u_lin, np.zeros(nu), Z[:, 0]], axis=-1))
    w2_bot = to_panel(np.stack([u_lin, np.zeros(nu), np.full(nu, z_base)], axis=-1))

    if has_recolor:
        if terrain_cmap is not None:
            w1_col = np.clip(np.array(terrain_cmap(0.28)[:3]) * 0.92, 0.0, 1.0)
            w2_col = np.clip(np.array(terrain_cmap(0.20)[:3]) * 0.78, 0.0, 1.0)
        else:
            w1_col = np.clip(0.55 * _hex_to_rgb(c_traj4) + 0.45 * np.array([0.85, 0.85, 0.85]), 0.0, 1.0)
            w2_col = np.clip(0.55 * _hex_to_rgb(c_traj3) + 0.45 * np.array([0.74, 0.74, 0.74]), 0.0, 1.0)
    else:
        w1_col = _hex_to_rgb("#E8E6E5")
        w2_col = _hex_to_rgb("#D8D6D5")

    for j in range(nv - 1):
        poly = [
            (w1_bot[j, 0], w1_bot[j, 1]),
            (w1_top[j, 0], w1_top[j, 1]),
            (w1_top[j + 1, 0], w1_top[j + 1, 1]),
            (w1_bot[j + 1, 0], w1_bot[j + 1, 1]),
        ]
        d = 0.25 * (w1_bot[j, 2] + w1_top[j, 2] + w1_top[j + 1, 2] + w1_bot[j + 1, 2])
        quads.append(poly)
        depths.append(d)
        face_colors.append(np.clip(w1_col * (0.98 + 0.04 * (j / nv)), 0.0, 1.0))

    for i in range(nu - 1):
        poly = [
            (w2_bot[i, 0], w2_bot[i, 1]),
            (w2_top[i, 0], w2_top[i, 1]),
            (w2_top[i + 1, 0], w2_top[i + 1, 1]),
            (w2_bot[i + 1, 0], w2_bot[i + 1, 1]),
        ]
        d = 0.25 * (w2_bot[i, 2] + w2_top[i, 2] + w2_top[i + 1, 2] + w2_bot[i + 1, 2])
        quads.append(poly)
        depths.append(d)
        # Slightly darker shading toward the far tall right wall
        shade_w = 0.90 + 0.11 * (1.0 - i / nu)
        face_colors.append(np.clip(w2_col * shade_w, 0.0, 1.0))

    # Draw surface + walls sorted back-to-front
    order = np.argsort(depths)[::-1]
    sorted_quads = [quads[k] for k in order]
    sorted_colors = [face_colors[k] for k in order]

    # Subtle matching grid lines using low-alpha edgecolor on every quad is clean,
    # and we overlay crisp coarser grid lines for exact cell-systems clay aesthetic
    pc = PolyCollection(sorted_quads, facecolors=sorted_colors, edgecolors="none", antialiased=True, zorder=2)
    ax.add_collection(pc)

    # Subtle wireframe grid lines along surface (every 2 cells) + cutaway vertical ribs
    grid_segs = []
    step_g = 2
    for i in range(0, nu, step_g):
        pts = P2[i, :, :2]
        for j in range(nv - 1):
            grid_segs.append([pts[j], pts[j + 1]])
    for j in range(0, nv, step_g):
        pts = P2[:, j, :2]
        for i in range(nu - 1):
            grid_segs.append([pts[i], pts[i + 1]])
    # Vertical grid lines on front-left & front-right walls
    for j in range(0, nv, step_g):
        grid_segs.append([w1_bot[j, :2], w1_top[j, :2]])
    for i in range(0, nu, step_g):
        grid_segs.append([w2_bot[i, :2], w2_top[i, :2]])
    # Crisp bottom edge and outer top silhouette edges
    edge_segs = []
    for j in range(nv - 1):
        edge_segs.append([w1_bot[j, :2], w1_bot[j + 1, :2]])
        edge_segs.append([w1_top[j, :2], w1_top[j + 1, :2]])
    for i in range(nu - 1):
        edge_segs.append([w2_bot[i, :2], w2_bot[i + 1, :2]])
        edge_segs.append([w2_top[i, :2], w2_top[i + 1, :2]])
    edge_segs.append([w1_bot[0, :2], w1_top[0, :2]])
    edge_segs.append([w1_bot[-1, :2], w1_top[-1, :2]])
    edge_segs.append([w2_bot[-1, :2], w2_top[-1, :2]])

    ax.add_collection(LineCollection(grid_segs, colors="#626262", linewidths=0.42, alpha=0.25, zorder=3))
    ax.add_collection(LineCollection(edge_segs, colors="#4E4E4E", linewidths=0.65, alpha=0.40, zorder=3.1))

    # Helper to project (u, v) sitting slightly above the terrain surface
    def uv_to_panel(u_arr, v_arr, dz=0.008):
        u_arr = np.asarray(u_arr, dtype=float)
        v_arr = np.asarray(v_arr, dtype=float)
        z_arr = terrain_height(u_arr, v_arr) + dz
        pts = np.stack([u_arr, v_arr, z_arr], axis=-1)
        return to_panel(pts)[..., :2]

    # Helper to generate scattered cluster along a curve or gaussian region
    def add_cluster(u_c, v_c, su, sv, n, color, size=3.4, alpha=0.92, rot=0.0, z_off=0.009):
        du = rng.normal(0.0, su, n)
        dv = rng.normal(0.0, sv, n)
        if rot != 0.0:
            c, s = np.cos(rot), np.sin(rot)
            du, dv = c * du - s * dv, s * du + c * dv
        uu = np.clip(u_c + du, 0.02, 0.98)
        vv = np.clip(v_c + dv, 0.02, 0.98)
        xy = uv_to_panel(uu, vv, dz=z_off)
        ax.scatter(xy[:, 0], xy[:, 1], s=size, c=color, alpha=alpha, linewidths=0, zorder=5)
        return xy

    # Scatter dense state-cluster points strictly seated on the sculpted terrain
    # proCSC (top-back source plateau)
    add_cluster(0.89, 0.62, 0.032, 0.038, 65, c_pro, size=3.4, alpha=0.95)
    add_cluster(0.84, 0.64, 0.025, 0.026, 28, c_pro, size=3.0, alpha=0.88)

    # CSC (upper canyon neck)
    add_cluster(0.68, 0.67, 0.038, 0.028, 70, c_csc, size=3.5, alpha=0.92)
    add_cluster(0.56, 0.72, 0.042, 0.022, 48, "#4A5ED6" if not has_recolor else c_csc, size=3.2, alpha=0.86)

    # revCSC (right-flank crimson cluster transitioning down canyon wall)
    add_cluster(0.64, 0.50, 0.038, 0.038, 68, c_rev, size=3.4, alpha=0.92)
    add_cluster(0.54, 0.62, 0.048, 0.022, 72, c_rev, size=3.2, alpha=0.90)
    add_cluster(0.45, 0.64, 0.036, 0.020, 42, c_rev, size=3.0, alpha=0.86)

    # Transit Amplifying (mixed blue-pink-red-green band descending central canyon)
    add_cluster(0.43, 0.68, 0.055, 0.020, 45, c_ta, size=2.9, alpha=0.82)
    add_cluster(0.46, 0.66, 0.040, 0.018, 35, "#5A55A5" if not has_recolor else c_csc, size=2.8, alpha=0.80)

    # ER Stress (purple band wrapping around the front-right bowl)
    er_pts = np.array([
        [0.43, 0.44], [0.43, 0.36], [0.45, 0.28], [0.48, 0.22],
    ])
    for t in np.linspace(0.0, 1.0, 10):
        idx = t * (len(er_pts) - 1)
        i0 = min(int(idx), len(er_pts) - 2)
        f = idx - i0
        uu, vv = er_pts[i0] * (1 - f) + er_pts[i0 + 1] * f
        add_cluster(uu, vv, 0.016, 0.022, 13, c_er, size=3.5, alpha=0.92)

    # Early Enterocyte (vibrant green cluster lining the lower canyon basin)
    add_cluster(0.28, 0.64, 0.050, 0.024, 95, c_early, size=3.5, alpha=0.90)
    add_cluster(0.22, 0.60, 0.036, 0.028, 70, c_early, size=3.4, alpha=0.90)
    add_cluster(0.26, 0.56, 0.025, 0.016, 25, c_er, size=2.8, alpha=0.72)

    # Late Enterocyte (dark green trail exiting along the front valley groove)
    late_pts = np.array([
        [0.20, 0.59], [0.15, 0.55], [0.10, 0.49], [0.06, 0.44], [0.03, 0.36], [0.02, 0.24],
    ])
    for k, (uu, vv) in enumerate(late_pts):
        n_pts = 28 if k < 3 else 16
        add_cluster(uu, vv, 0.018 if k < 3 else 0.008, 0.018 if k < 3 else 0.025, n_pts, c_late, size=3.8, alpha=0.95)

    # Goblet / DCS (amber-gold sparse trail along front-right shelf)
    side_pts = np.array([
        [0.25, 0.46], [0.25, 0.34], [0.25, 0.22], [0.24, 0.12],
    ])
    for uu, vv in side_pts:
        add_cluster(uu, vv, 0.012, 0.022, 16, c_side, size=3.6, alpha=0.95)

    # Subtle transition dark gray/green dots at junction
    add_cluster(0.23, 0.54, 0.016, 0.016, 24, "#5E635E" if not has_recolor else c_traj2, size=3.2, alpha=0.82)

    # 4 Bold Smooth 3D Trajectory Curves hugging the terrain surface
    def draw_traj(uv_list, color, lw=3.8, zorder=7):
        uv_arr = np.asarray(uv_list, dtype=float)
        # Densify along polyline so curve hugs every contour of the sculpted landscape
        us, vs = [], []
        for i in range(len(uv_arr) - 1):
            t = np.linspace(0.0, 1.0, 22, endpoint=(i == len(uv_arr) - 2))
            us.append(uv_arr[i, 0] + t * (uv_arr[i + 1, 0] - uv_arr[i, 0]))
            vs.append(uv_arr[i, 1] + t * (uv_arr[i + 1, 1] - uv_arr[i, 1]))
        uu = np.concatenate(us)
        vv = np.concatenate(vs)
        xy = uv_to_panel(uu, vv, dz=0.018)
        # Very subtle dark halo underneath light trajectories for crispness
        if color.upper() in ("#F2C6DC", "#F5D0E4", "#F8EC7A"):
            ax.plot(xy[:, 0], xy[:, 1], color="#444444", linewidth=lw + 0.7, solid_capstyle="round", solid_joinstyle="round", alpha=0.25, zorder=zorder - 0.1)
        ax.plot(xy[:, 0], xy[:, 1], color=color, linewidth=lw, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)

    # Trajectory 1 (pink): proCSC -> CSC junction
    draw_traj([(0.89, 0.62), (0.78, 0.65), (0.69, 0.66)], c_traj1, lw=4.2, zorder=7.5)

    # Trajectory 2 (brown-gray): CSC -> Transit Amplifying -> Early -> Late
    draw_traj([(0.69, 0.66), (0.58, 0.67), (0.45, 0.66), (0.31, 0.64), (0.21, 0.60), (0.04, 0.44)], c_traj2, lw=3.8, zorder=7.2)

    # Trajectory 3 (orange-red): Early junction -> front-right shelf (side branch)
    draw_traj([(0.24, 0.59), (0.25, 0.42), (0.25, 0.26), (0.25, 0.10)], c_traj3, lw=3.9, zorder=7.4)

    # Trajectory 4 (emerald green): CSC -> smooth inverted-L down ridge flank into ER Stress basin
    draw_traj([(0.69, 0.66), (0.60, 0.59), (0.50, 0.47), (0.45, 0.34), (0.44, 0.23)], c_traj4, lw=3.9, zorder=7.3)

    # Pale yellow velocity flow arrows sitting on the terrain surface
    def draw_vel_arrow(u0, v0, u1, v1, color=c_arrow):
        p0 = uv_to_panel(u0, v0, dz=0.019)
        p1 = uv_to_panel(u1, v1, dz=0.019)
        # Subtle shadow outline for pale yellow visibility on clay surface
        ax.add_patch(
            FancyArrowPatch(
                (p0[0], p0[1]), (p1[0], p1[1]),
                arrowstyle="-|>,head_length=4.5,head_width=3.0",
                linewidth=2.0, color="#6A6438", alpha=0.32,
                shrinkA=0, shrinkB=0, zorder=8.0,
            )
        )
        ax.add_patch(
            FancyArrowPatch(
                (p0[0], p0[1]), (p1[0], p1[1]),
                arrowstyle="-|>,head_length=4.2,head_width=2.7",
                linewidth=1.35, color=color,
                shrinkA=0, shrinkB=0, zorder=8.2,
            )
        )

    vel_arrows = [
        (0.84, 0.60, 0.77, 0.57),   # proCSC descending
        (0.67, 0.52, 0.69, 0.44),   # revCSC drifting right
        (0.63, 0.63, 0.56, 0.63),   # upper valley down
        (0.51, 0.68, 0.43, 0.68),   # TA down
        (0.42, 0.62, 0.34, 0.60),   # mid valley down
        (0.43, 0.34, 0.43, 0.27),   # ER stress outward
        (0.27, 0.60, 0.26, 0.52),   # early junction turning right
        (0.22, 0.61, 0.14, 0.56),   # early -> late descending
        (0.11, 0.51, 0.06, 0.44),   # late valley exit
    ]
    for u0, v0, u1, v1 in vel_arrows:
        draw_vel_arrow(u0, v0, u1, v1)

    # Small dark-gray arrow hinting bifurcation from junction into dark green basin
    p0_j = uv_to_panel(0.24, 0.56, dz=0.019)
    p1_j = uv_to_panel(0.20, 0.54, dz=0.019)
    ax.add_patch(
        FancyArrowPatch(
            (p0_j[0], p0_j[1]), (p1_j[0], p1_j[1]),
            arrowstyle="-|>,head_length=4.5,head_width=2.8",
            linewidth=1.35, color="#4B4F4B", zorder=8.1,
        )
    )

    # Crisp label annotations with clean gray leader lines (exact visual balance of reference)
    def add_callout(text, tx, ty, u_anc, v_anc, color, fontsize=14.5, ha="center", va="center", lw=2.0):
        anc = uv_to_panel(u_anc, v_anc, dz=0.016)
        ax.plot([tx, anc[0]], [ty, anc[1]], color="#7D7D7D", linewidth=lw, solid_capstyle="round", zorder=9)
        ax.text(
            tx, ty, text,
            fontsize=fontsize, fontweight="bold", color=color,
            ha=ha, va=va, linespacing=1.18, zorder=10,
            bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.0),
        )

    # Labels positioned generously around the sculpted terrain (zero overlap with terrain)
    add_callout("前驱稳态", 0.645, 0.858, 0.88, 0.62, c_pro, fontsize=15.0)
    add_callout("回溯稳态", 0.862, 0.778, 0.64, 0.51, c_rev, fontsize=15.0)
    add_callout("枢纽稳态", 0.258, 0.818, 0.68, 0.67, c_csc, fontsize=15.0)
    add_callout("过渡\n放大态", 0.132, 0.652, 0.45, 0.66, c_ta, fontsize=15.0)
    add_callout("应激\n偏移态", 0.855, 0.215, 0.45, 0.26, c_er, fontsize=15.0)
    add_callout("初阶稳态", 0.180, 0.168, 0.24, 0.60, c_early, fontsize=15.0)
    add_callout("终阶稳态", 0.382, 0.085, 0.05, 0.41, c_late, fontsize=15.0)
    add_callout("侧支稳态", 0.708, 0.058, 0.25, 0.20, c_side, fontsize=15.0)

    # Clean bottom-left legend outside the frame (matching reference layout)
    leg_x_txt = 0.172
    leg_x0, leg_x1 = 0.183, 0.243
    leg_rows = [
        (0.268, "演化路径 1", "line", c_traj1),
        (0.218, "演化路径 2", "line", c_traj2),
        (0.170, "演化路径 3", "line", c_traj3),
        (0.120, "演化路径 4", "line", c_traj4),
        (0.072, "速率矢量", "arrow", c_arrow),
    ]
    for ry, label, kind, col in leg_rows:
        ax_anchor.text(
            leg_x_txt, ry, label,
            fontsize=11.8, color="#1A1A1A", ha="right", va="center",
        )
        if kind == "line":
            ax_anchor.add_line(Line2D([leg_x0, leg_x1], [ry, ry], color=col, linewidth=3.3, solid_capstyle="butt"))
        else:
            ax_anchor.add_patch(
                FancyArrowPatch(
                    (leg_x0, ry), (leg_x1, ry),
                    arrowstyle="-|>,head_length=5.5,head_width=3.6",
                    linewidth=1.55, color=col,
                    shrinkA=0, shrinkB=0,
                )
            )
            # Crisp thin underlay edge so pale yellow arrow pops on white background
            ax_anchor.add_patch(
                FancyArrowPatch(
                    (leg_x0, ry), (leg_x1, ry),
                    arrowstyle="-|>,head_length=5.8,head_width=3.9",
                    linewidth=2.2, color="#8C8342", alpha=0.28,
                    shrinkA=0, shrinkB=0, zorder=0,
                )
            )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
