import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_themed() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_surface_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    if _is_themed():
        return plt.get_cmap("viridis")
    return None


def _get_point_colors(default_colors):
    if _is_themed():
        pal = get_palette("auto")
        if pal:
            return [pal[i % len(pal)] for i in range(len(default_colors))]
    return list(default_colors)


def _make_projector():
    """Calibrated 3D-to-2D perspective camera matching the reference 4x4 grid."""
    # Base corners in reference pixel space (y upward, canvas 760 x 745)
    # P_B=(322, 173), P_R=(705, 286), P_L=(40, 314)
    theta = np.deg2rad(36.36)
    elev = np.deg2rad(22.6)
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    sin_e, cos_e = np.sin(elev), np.cos(elev)

    # Slight perspective foreshortening factor
    cam_dist = 4.6
    # Scale calibrated so base corners match reference P_L=(40,314), P_B=(322,173), P_R=(705,286)
    sx = 444.0
    sy = 442.0
    # Center of grid (0.5, 0.5, 0.0) in image coords (y upward)
    cx = 376.0
    cy = 294.0
    z_scale = 264.0

    def project(u, v, z):
        uc = np.asarray(u, dtype=float) - 0.5
        vc = np.asarray(v, dtype=float) - 0.5
        zc = np.asarray(z, dtype=float)

        # Horizontal rotation so (u, v)=(1,0) goes right-up, (0,1) goes left-up
        xr = uc * cos_t - vc * sin_t
        yr = uc * sin_t + vc * cos_t

        # Camera depth (positive = closer to viewer; front corner (0,0) has yr<0)
        depth = -yr * cos_e + zc * sin_e
        persp = cam_dist / (cam_dist - depth)

        px = cx + sx * xr * persp
        py = cy + (sy * yr * sin_e + z_scale * zc * cos_e) * persp
        # Return depth so smaller depth = further back (drawn first)
        return px, py, depth

    def unproject_base(px, py):
        """Invert project(u, v, 0) numerically for exact stem foot placement."""
        u_est, v_est = 0.5, 0.5
        for _ in range(18):
            qx, qy, _ = project(u_est, v_est, 0.0)
            eps = 1e-4
            qx_u, qy_u, _ = project(u_est + eps, v_est, 0.0)
            qx_v, qy_v, _ = project(u_est, v_est + eps, 0.0)
            J = np.array([
                [(qx_u - qx) / eps, (qx_v - qx) / eps],
                [(qy_u - qy) / eps, (qy_v - qy) / eps],
            ])
            delta = np.linalg.solve(J, np.array([px - qx, py - qy]))
            u_est += delta[0]
            v_est += delta[1]
        return float(u_est), float(v_est)

    def solve_z(u, v, py_target):
        """Solve for height z such that project(u, v, z)[1] == py_target."""
        z_est = 0.4
        for _ in range(16):
            _, qy, _ = project(u, v, z_est)
            eps = 1e-4
            _, qy2, _ = project(u, v, z_est + eps)
            slope = (qy2 - qy) / eps
            z_est += (py_target - qy) / slope
        return float(z_est)

    return project, unproject_base, solve_z


def _surface_height(u, v):
    """Smooth multi-peak 3D landscape mimicking the reference sequence-function surface."""
    def g2(u0, v0, su, sv, amp, rho=0.0):
        du = (u - u0) / su
        dv = (v - v0) / sv
        denom = max(1.0 - rho * rho, 1e-6)
        return amp * np.exp(-0.5 * (du * du - 2.0 * rho * du * dv + dv * dv) / denom)

    # Subtle rounded multi-peak landscape matching the reference sequence-function surface
    # Tallest main central-back peak (crown directly behind dark/purple cluster around (407, 125))
    z = g2(0.67, 0.62, 0.108, 0.104, 1.04, rho=-0.10)
    # Distinct secondary left-back shoulder with clear saddle valley
    z += g2(0.44, 0.64, 0.114, 0.106, 0.56, rho=0.14)
    # Small rear-left ridge bump
    z += g2(0.18, 0.72, 0.068, 0.060, 0.17, rho=0.05)
    # Small far-right shoulder bump near the edge
    z += g2(0.92, 0.24, 0.078, 0.078, 0.16, rho=-0.12)
    # Gentle low ridge beneath the green/cyan cluster
    z += g2(0.70, 0.34, 0.115, 0.092, 0.11, rho=0.18)
    # Tiny low bump near the two front-left yellow points
    z += g2(0.20, 0.22, 0.075, 0.065, 0.08, rho=0.0)
    # Very faint smooth skirt under central ridge
    z += g2(0.58, 0.54, 0.210, 0.185, 0.03, rho=0.0)
    # No plateau clipping: keep graceful dome tip
    return np.clip(z, 0.0, 1.35)


def _make_sphere_sprite(hex_color: str, size: int = 72) -> np.ndarray:
    """Create a crisp RGBA glossy 3D shaded sphere sprite."""
    rgb = np.array(to_rgb(hex_color), dtype=float)
    yy, xx = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    nz = np.zeros_like(r2)
    nz[mask] = np.sqrt(np.clip(1.0 - r2[mask], 0.0, 1.0))
    # Note: image row 0 is top (yy = -1), so light from upper-left => (-0.42, -0.45, 0.79)
    nx = np.where(mask, xx, 0.0)
    ny = np.where(mask, yy, 0.0)

    lx, ly, lz = -0.40, -0.46, 0.79
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)

    # Half-vector with view (0, 0, 1) for soft specular sheen
    hx, hy, hz = lx, ly, lz + 1.0
    hnorm = np.sqrt(hx * hx + hy * hy + hz * hz)
    ndoth = np.clip((nx * hx + ny * hy + nz * hz) / hnorm, 0.0, 1.0)
    spec = np.power(ndoth, 18.0) * 0.55

    # Soft ambient + diffuse + rim darkening for crisp 3D depth
    shade = 0.42 + 0.68 * ndotl
    rim = 0.80 + 0.20 * np.power(nz, 0.55)
    col = np.clip(rgb[None, None, :] * (shade * rim)[:, :, None] + spec[:, :, None], 0.0, 1.0)

    # Darken outermost pixel band subtly for crisp edges on pale background
    edge_dark = np.clip((np.sqrt(r2) - 0.86) / 0.14, 0.0, 1.0)
    col = col * (1.0 - 0.28 * edge_dark[:, :, None])

    # Smooth antialiased circular alpha
    rad = np.sqrt(r2)
    alpha = np.clip((1.0 - rad) * (size * 0.38), 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=float)
    rgba[:, :, :3] = col
    rgba[:, :, 3] = alpha
    return rgba


def build_figure(out_png: Path):
    W, H = 760.0, 745.0
    dpi = 240
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=dpi, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    project, unproject_base, solve_z = _make_projector()
    themed = _is_themed()
    surf_cmap = _get_surface_cmap()

    # Preserve exact full-canvas white margins under bbox_inches="tight"
    ax.plot([2.0, W - 2.0], [2.0, H - 2.0], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", zorder=0)

    # 1. Base 4x4 grid plane (z = 0)
    grid_vals = np.linspace(0.0, 1.0, 5)
    grid_color = "#1F2937" if themed else "#1E1E1E"
    for g in grid_vals:
        x0, y0, _ = project(g, 0.0, 0.0)
        x1, y1, _ = project(g, 1.0, 0.0)
        ax.plot([x0, x1], [y0, y1], color=grid_color, lw=0.80, alpha=0.92, zorder=2, solid_capstyle="round")
        x0, y0, _ = project(0.0, g, 0.0)
        x1, y1, _ = project(1.0, g, 0.0)
        ax.plot([x0, x1], [y0, y1], color=grid_color, lw=0.80, alpha=0.92, zorder=2, solid_capstyle="round")

    # 2. Smooth 3D landscape surface (slightly lifted above base grid just like original)
    nu, nv = 112, 112
    u_lin = np.linspace(-0.01, 1.01, nu)
    v_lin = np.linspace(-0.01, 1.01, nv)
    U, V = np.meshgrid(u_lin, v_lin)
    z_lift = 0.042
    Z_raw = _surface_height(U, V)
    Z = Z_raw + z_lift

    X, Y, D = project(U, V, Z)

    # Surface normals in world coordinates for Lambertian lighting
    du = u_lin[1] - u_lin[0]
    dv = v_lin[1] - v_lin[0]
    dZdv, dZdu = np.gradient(Z_raw, dv, du)
    # Approximate normal vector pointing upward/outward
    nx = -dZdu * 0.42
    ny = -dZdv * 0.42
    nz = np.ones_like(Z_raw)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen

    # Soft directional light from upper-left/front
    light = np.array([-0.55, 0.40, 0.73])
    light /= np.linalg.norm(light)
    ndotl = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0.0, 1.0)

    # Gentle secondary ambient shadow on right-facing slopes
    light2 = np.array([0.45, -0.55, 0.70])
    light2 /= np.linalg.norm(light2)
    fill = np.clip(nx * light2[0] + ny * light2[1] + nz * light2[2], 0.0, 1.0)

    # Compute cell centers and painter's depth order
    z_cell = 0.25 * (Z_raw[:-1, :-1] + Z_raw[1:, :-1] + Z_raw[1:, 1:] + Z_raw[:-1, 1:])
    d_cell = 0.25 * (D[:-1, :-1] + D[1:, :-1] + D[1:, 1:] + D[:-1, 1:])
    l_cell = 0.25 * (ndotl[:-1, :-1] + ndotl[1:, :-1] + ndotl[1:, 1:] + ndotl[:-1, 1:])
    f_cell = 0.25 * (fill[:-1, :-1] + fill[1:, :-1] + fill[1:, 1:] + fill[:-1, 1:])

    # Build quads
    q0 = np.stack([X[:-1, :-1], Y[:-1, :-1]], axis=-1)
    q1 = np.stack([X[1:, :-1], Y[1:, :-1]], axis=-1)
    q2 = np.stack([X[1:, 1:], Y[1:, 1:]], axis=-1)
    q3 = np.stack([X[:-1, 1:], Y[:-1, 1:]], axis=-1)
    quads = np.stack([q0, q1, q2, q3], axis=2).reshape(-1, 4, 2)

    z_flat = z_cell.ravel()
    d_flat = d_cell.ravel()
    l_flat = l_cell.ravel()
    f_flat = f_cell.ravel()

    # Sort back-to-front (smaller depth first)
    order = np.argsort(d_flat)
    quads_sorted = quads[order]
    z_s = z_flat[order]
    l_s = l_flat[order]
    f_s = f_flat[order]

    z_norm = np.clip(z_s / 1.02, 0.0, 1.0)
    if surf_cmap is not None:
        base_rgba = surf_cmap(z_norm)
        shade = 0.62 + 0.38 * l_s + 0.08 * f_s
        face_rgb = np.clip(base_rgba[:, :3] * shade[:, None], 0.0, 1.0)
        face_alpha = 0.66 + 0.18 * np.power(z_norm, 0.7)
    else:
        # Silky translucent frosted silver-gray matching Nat Methods swatches
        shade = 0.84 + 0.13 * l_s + 0.02 * f_s - 0.06 * z_norm
        shade = np.clip(shade, 0.76, 0.968)
        face_rgb = np.column_stack([shade, shade, shade + 0.003])
        face_rgb = np.clip(face_rgb, 0.0, 1.0)
        # Airy low opacity on flat apron, soft frosted depth on elevated peaks
        face_alpha = 0.40 + 0.28 * np.power(z_norm, 0.78)

    face_rgba = np.column_stack([face_rgb, face_alpha])
    poly = PolyCollection(
        quads_sorted,
        facecolors=face_rgba,
        edgecolors=face_rgba,
        linewidths=0.45,
        antialiased=True,
        zorder=4,
    )
    ax.add_collection(poly)

    # 3. 14 discrete 3D lollipops (stem feet + sphere tips precisely matching reference)
    # Tuples: (sphere_px_x, sphere_py_topdown, foot_py_topdown, default_hex_color)
    raw_points = [
        (283.6, 504.1, 508.0, "#E4DC43"),  # 1: front-left low yellow
        (300.9, 478.5, 487.5, "#C7BF33"),  # 2: front-left low olive-yellow
        (321.8, 347.8, 425.0, "#50C6A2"),  # 3: mid-left mint-teal
        (334.1, 227.0, 390.0, "#557A9E"),  # 4: left-back ridge slate blue
        (368.1, 330.3, 424.0, "#41C4B5"),  # 5: center-left bright teal
        (375.0, 183.0, 348.0, "#2B3641"),  # 6: high dark charcoal-navy
        (385.0, 152.8, 353.0, "#6E4A97"),  # 7: high deep purple
        (394.4, 261.6, 405.0, "#559EC0"),  # 8: center cerulean blue
        (431.2, 143.8, 351.0, "#834FA8"),  # 9: summit bright violet-purple
        (449.8, 227.3, 367.0, "#4B97B8"),  # 10: back-right steel-teal
        (468.6, 319.2, 419.0, "#3FC8C0"),  # 11: lower-right bright cyan
        (486.1, 289.6, 406.0, "#56BCCD"),  # 12: mid-right sky-cyan
        (510.0, 323.0, 374.0, "#84BF78"),  # 13: right-back soft green
        (528.7, 390.5, 430.0, "#B4E06B"),  # 14: front-right lime green
    ]

    default_colors = [p[3] for p in raw_points]
    pt_colors = _get_point_colors(default_colors)

    lollipops = []
    for (sx, sy_top, foot_top, _), col in zip(raw_points, pt_colors):
        py_sphere = H - sy_top
        py_foot = H - foot_top
        u_i, v_i = unproject_base(sx, py_foot)
        z_i = solve_z(u_i, v_i, py_sphere)
        fx, fy, depth = project(u_i, v_i, 0.0)
        tx, ty, _ = project(u_i, v_i, z_i)
        lollipops.append((depth, fx, fy, tx, ty, col))

    # Draw back-to-front by camera depth
    lollipops.sort(key=lambda item: item[0])
    stem_color = "#2C3E50" if themed else "#2E2E2E"
    sphere_r = 5.45  # radius in reference px coordinates (matches ~11px diameter balls)

    for idx, (_, fx, fy, tx, ty, col) in enumerate(lollipops):
        # Vertical projection stem down to base plane
        if ty - fy > 1.5:
            ax.plot(
                [fx, tx],
                [fy, ty],
                color=stem_color,
                lw=0.82,
                alpha=0.92,
                solid_capstyle="round",
                zorder=10 + idx * 0.1,
            )
        # Glossy 3D spherical marker at tip
        sprite = _make_sphere_sprite(col, size=72)
        ax.imshow(
            sprite,
            extent=[tx - sphere_r, tx + sphere_r, ty - sphere_r, ty + sphere_r],
            interpolation="bicubic",
            zorder=20 + idx * 0.1,
            aspect="equal",
        )

    # 4. Panel label, top title, and bottom annotation (clean, de-biologized Chinese)
    ax.text(
        48.0,
        H - 52.0,
        "a",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
        zorder=40,
    )
    ax.text(
        W * 0.5,
        H - 52.0,
        "实验序列–功能观测数据",
        fontsize=16.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
        zorder=40,
    )
    ax.text(
        W * 0.5,
        H - 688.0,
        "~10²–10³ 组训练样本",
        fontsize=15.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
        zorder=40,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
