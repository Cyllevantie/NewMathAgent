import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _get_theme():
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    cust_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()

    use_recolor = bool(pal_env or cust_env)
    if use_recolor:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        col_mag = pal[0]
        col_cyan = pal[1]
        col_blue = pal[3] if len(pal) > 3 else pal[2]
        col_grey = "#9BA0A6"
        col_axis_r = pal[0]
        col_axis_g = pal[2]
    else:
        col_mag = "#DA1AD9"
        col_cyan = "#09CBD4"
        col_blue = "#2246DE"
        col_grey = "#9FA1A6"
        col_axis_r = "#D92626"
        col_axis_g = "#18B018"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        if not use_recolor:
            col_mag = matplotlib.colors.to_hex(cmap(0.92))
            col_cyan = matplotlib.colors.to_hex(cmap(0.10))
            col_grey = matplotlib.colors.to_hex(cmap(0.50))
            col_blue = matplotlib.colors.to_hex(cmap(0.28))
    else:
        if use_recolor:
            cmap = LinearSegmentedColormap.from_list(
                "spin_custom", [col_cyan, "#B5B8BE", col_mag], N=256
            )
        else:
            cmap = LinearSegmentedColormap.from_list(
                "spin_nat", ["#00ECEF", "#8AD6D9", "#A8ACB2", "#D58CD4", "#F20DF0"], N=256
            )

    return {
        "mag": col_mag,
        "mag_rgb": _hex_to_rgb(col_mag),
        "cyan": col_cyan,
        "cyan_rgb": _hex_to_rgb(col_cyan),
        "blue": col_blue,
        "blue_rgb": _hex_to_rgb(col_blue),
        "grey": col_grey,
        "grey_rgb": _hex_to_rgb(col_grey),
        "axis_r": col_axis_r,
        "axis_g": col_axis_g,
        "cmap": cmap,
        "recolored": bool(use_recolor or cmap_env),
    }


def _ortho_basis(azim_deg, elev_deg):
    az = np.deg2rad(azim_deg)
    el = np.deg2rad(elev_deg)
    # Camera forward (pointing from origin toward viewer)
    cam = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], dtype=float)
    cam /= np.linalg.norm(cam)
    world_up = np.array([0.0, 0.0, 1.0], dtype=float)
    right = np.cross(world_up, cam)
    if np.linalg.norm(right) < 1e-6:
        right = np.array([1.0, 0.0, 0.0])
    else:
        right /= np.linalg.norm(right)
    up = np.cross(cam, right)
    up /= np.linalg.norm(up)
    return right, up, cam


def _project_pts(pts, right, up, cam):
    pts = np.asarray(pts, dtype=float)
    sx = pts @ right
    sy = pts @ up
    sz = pts @ cam
    return sx, sy, sz


class ZBuffer:
    """Compact vectorized triangle z-buffer with Blinn-Phong shading."""

    def __init__(self, width, height, xlim, ylim):
        self.w = int(width)
        self.h = int(height)
        self.xlim = xlim
        self.ylim = ylim
        self.img = np.ones((self.h, self.w, 4), dtype=np.float32)
        self.img[..., 3] = 0.0
        self.zbuf = np.full((self.h, self.w), -1e9, dtype=np.float32)
        self.light1 = np.array([-0.42, 0.58, 0.70], dtype=np.float32)
        self.light1 /= np.linalg.norm(self.light1)
        self.light2 = np.array([0.55, -0.25, 0.79], dtype=np.float32)
        self.light2 /= np.linalg.norm(self.light2)

    def _to_px(self, sx, sy):
        px = (sx - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * (self.w - 1)
        py = (self.ylim[1] - sy) / (self.ylim[1] - self.ylim[0]) * (self.h - 1)
        return px, py

    def splat_grid(self, X, Y, Z, color_rgb, right, up, cam, double_sided=True,
                   ambient=0.34, diffuse=0.58, specular=0.30, shininess=26.0, alpha=1.0):
        """Render a structured surface grid (nu, nv) using dense bilinear sub-splatting."""
        # Compute normals via central differences
        P = np.stack([X, Y, Z], axis=-1)
        du = np.gradient(P, axis=0)
        dv = np.gradient(P, axis=1)
        N = np.cross(du, dv)
        nlen = np.linalg.norm(N, axis=-1, keepdims=True)
        N = N / np.maximum(nlen, 1e-8)

        # Project to screen + camera space normals
        sx = P @ right
        sy = P @ up
        sz = P @ cam

        nx = N @ right
        ny = N @ up
        nz = N @ cam
        if double_sided:
            flip = np.where(nz < 0, -1.0, 1.0)
            nx = nx * flip
            ny = ny * flip
            nz = nz * flip

        # Blinn-Phong lighting in camera space (viewer is +Z)
        view = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        n_dot_l1 = np.clip(nx * self.light1[0] + ny * self.light1[1] + nz * self.light1[2], 0.0, 1.0)
        n_dot_l2 = np.clip(nx * self.light2[0] + ny * self.light2[1] + nz * self.light2[2], 0.0, 1.0)
        h1 = self.light1 + view
        h1 /= np.linalg.norm(h1)
        spec1 = np.clip(nx * h1[0] + ny * h1[1] + nz * h1[2], 0.0, 1.0) ** shininess

        base = np.asarray(color_rgb, dtype=np.float32)
        if base.ndim == 1:
            base = base[None, None, :]
        shade = ambient + diffuse * (0.78 * n_dot_l1 + 0.30 * n_dot_l2)
        # Slightly darken concave/back-facing surfaces for stronger 3D depth
        col = np.clip(base * shade[..., None] + specular * spec1[..., None], 0.0, 1.0)

        px, py = self._to_px(sx, sy)
        px_f = px.ravel()
        py_f = py.ravel()
        zflat = sz.astype(np.float32).ravel()
        cflat = col.reshape(-1, 3)

        finite = np.isfinite(px_f) & np.isfinite(py_f) & np.isfinite(zflat)
        px_f, py_f, zflat, cflat = px_f[finite], py_f[finite], zflat[finite], cflat[finite]
        ix = np.rint(px_f).astype(np.int32)
        iy = np.rint(py_f).astype(np.int32)

        valid = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
        ix, iy, zflat, cflat = ix[valid], iy[valid], zflat[valid], cflat[valid]

        # 3x3 coverage with slightly tighter grid ensures zero moiré pinholes and silk-smooth shading
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
            qx = ix + dx
            qy = iy + dy
            m = (qx >= 0) & (qx < self.w) & (qy >= 0) & (qy < self.h)
            qx, qy, zq, cq = qx[m], qy[m], zflat[m], cflat[m]
            order = np.argsort(zq)
            qx, qy, zq, cq = qx[order], qy[order], zq[order], cq[order]
            idx = qy * self.w + qx
            cur_z = self.zbuf.ravel()[idx]
            keep = zq >= cur_z
            if np.any(keep):
                qk = idx[keep]
                if alpha >= 0.999:
                    self.zbuf.ravel()[qk] = zq[keep]
                    self.img.reshape(-1, 4)[qk, :3] = cq[keep]
                    self.img.reshape(-1, 4)[qk, 3] = 1.0
                else:
                    old = self.img.reshape(-1, 4)[qk, :3]
                    oa = self.img.reshape(-1, 4)[qk, 3:4]
                    self.img.reshape(-1, 4)[qk, :3] = cq[keep] * alpha + old * (1.0 - alpha)
                    self.img.reshape(-1, 4)[qk, 3] = np.clip(alpha + oa[:, 0] * (1.0 - alpha), 0.0, 1.0)

    def add_sphere(self, center, radius, color_rgb, right, up, cam, n_lat=32, n_lon=48,
                   specular=0.55, shininess=38.0, ambient=0.28, diffuse=0.68):
        u = np.linspace(0, 2 * np.pi, n_lon)
        v = np.linspace(0, np.pi, n_lat)
        U, V = np.meshgrid(u, v)
        X = center[0] + radius * np.sin(V) * np.cos(U)
        Y = center[1] + radius * np.sin(V) * np.sin(U)
        Z = center[2] + radius * np.cos(V)
        self.splat_grid(X, Y, Z, color_rgb, right, up, cam, double_sided=False,
                        ambient=ambient, diffuse=diffuse, specular=specular, shininess=shininess)

    def add_cylinder(self, p0, p1, radius, color_rgb, right, up, cam,
                     n_ang=28, n_len=24, specular=0.45, shininess=28.0, ambient=0.30, diffuse=0.62,
                     r1=None):
        p0 = np.asarray(p0, dtype=float)
        p1 = np.asarray(p1, dtype=float)
        axis = p1 - p0
        length = np.linalg.norm(axis)
        if length < 1e-8:
            return
        w = axis / length
        tmp = np.array([0.0, 0.0, 1.0]) if abs(w[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(w, tmp)
        u /= np.linalg.norm(u)
        v = np.cross(w, u)
        if r1 is None:
            r1 = radius
        t = np.linspace(0.0, 1.0, n_len)
        ang = np.linspace(0.0, 2 * np.pi, n_ang)
        T, A = np.meshgrid(t, ang, indexing="ij")
        R = radius * (1.0 - T) + r1 * T
        X = p0[0] + axis[0] * T + R * (np.cos(A) * u[0] + np.sin(A) * v[0])
        Y = p0[1] + axis[1] * T + R * (np.cos(A) * u[1] + np.sin(A) * v[1])
        Z = p0[2] + axis[2] * T + R * (np.cos(A) * u[2] + np.sin(A) * v[2])
        self.splat_grid(X, Y, Z, color_rgb, right, up, cam, double_sided=True,
                        ambient=ambient, diffuse=diffuse, specular=specular, shininess=shininess)

    def add_arrow3d(self, center, direction, shaft_len, shaft_r, head_len, head_r,
                    color_rgb, right, up, cam, centered=True):
        d = np.asarray(direction, dtype=float)
        d = d / max(np.linalg.norm(d), 1e-8)
        c = np.asarray(center, dtype=float)
        total = shaft_len + head_len
        if centered:
            p0 = c - d * (0.48 * total)
        else:
            p0 = c
        p_mid = p0 + d * shaft_len
        p_tip = p_mid + d * head_len
        self.add_cylinder(p0, p_mid, shaft_r, color_rgb, right, up, cam, n_ang=32, n_len=40,
                          specular=0.55, shininess=34.0)
        self.add_cylinder(p_mid, p_tip, head_r, color_rgb, right, up, cam, r1=0.002,
                          n_ang=36, n_len=36, specular=0.55, shininess=34.0)


def _draw_paraboloid_pair(ax, mode, theme):
    """Render panel a top: crisp glossy 3D intersecting paraboloids with exact z-buffer."""
    zb = ZBuffer(420, 320, (-1.45, 1.45), (-0.70, 1.42))
    right, up, cam = _ortho_basis(azim_deg=-68, elev_deg=24)

    nr, nt = 240, 380
    theta = np.linspace(0, 2 * np.pi, nt)

    # Outer magenta and inner cyan (from theme)
    c_mag = theme["mag_rgb"]
    c_cyan = theme["cyan_rgb"]
    if not theme["recolored"]:
        c_mag = np.array([0.84, 0.04, 0.82])
        c_cyan = np.array([0.02, 0.80, 0.84])

    if mode == "s":
        # Outer wider magenta paraboloid
        r1 = np.linspace(0.0, 1.08, nr)
        R1, T1 = np.meshgrid(r1, theta, indexing="ij")
        X1 = R1 * np.cos(T1)
        Y1 = R1 * np.sin(T1)
        Z1 = 0.86 * (R1 ** 2)
        zb.splat_grid(X1, Y1, Z1, c_mag, right, up, cam, ambient=0.30, diffuse=0.62, specular=0.38, shininess=28)
        # Inner narrower cyan paraboloid lifted up
        r2 = np.linspace(0.0, 0.72, nr)
        R2, T2 = np.meshgrid(r2, theta, indexing="ij")
        X2 = R2 * np.cos(T2)
        Y2 = R2 * np.sin(T2)
        Z2 = 0.25 + 1.45 * (R2 ** 2)
        zb.splat_grid(X2, Y2, Z2, c_cyan, right, up, cam, ambient=0.32, diffuse=0.60, specular=0.40, shininess=30)

    elif mode == "d":
        # Sheet 1 (magenta): elongated along x
        s = np.linspace(0.0, 1.0, nr)
        S, T = np.meshgrid(s, theta, indexing="ij")
        Emax = 0.96
        rx1 = np.sqrt(Emax / 0.72)
        ry1 = np.sqrt(Emax / 1.85)
        X1 = rx1 * S * np.cos(T)
        Y1 = ry1 * S * np.sin(T)
        Z1 = 0.72 * X1 ** 2 + 1.85 * Y1 ** 2
        zb.splat_grid(X1, Y1, Z1, c_mag, right, up, cam, ambient=0.30, diffuse=0.62, specular=0.36, shininess=26)

        # Sheet 2 (cyan): elongated along y (rotated 90 deg)
        rx2 = np.sqrt(Emax / 1.85)
        ry2 = np.sqrt(Emax / 0.72)
        X2 = rx2 * S * np.cos(T)
        Y2 = ry2 * S * np.sin(T)
        Z2 = 1.85 * X2 ** 2 + 0.72 * Y2 ** 2
        zb.splat_grid(X2, Y2, Z2, c_cyan, right, up, cam, ambient=0.32, diffuse=0.60, specular=0.38, shininess=28)

    else:  # p wave
        r = np.linspace(0.0, 0.88, nr)
        R, T = np.meshgrid(r, theta, indexing="ij")
        # Left magenta shifted along -kx
        X1 = -0.34 + R * np.cos(T)
        Y1 = R * np.sin(T)
        Z1 = 1.24 * (R ** 2)
        zb.splat_grid(X1, Y1, Z1, c_mag, right, up, cam, ambient=0.30, diffuse=0.62, specular=0.38, shininess=28)
        # Right cyan shifted along +kx
        X2 = 0.34 + R * np.cos(T)
        Y2 = R * np.sin(T)
        Z2 = 1.24 * (R ** 2)
        zb.splat_grid(X2, Y2, Z2, c_cyan, right, up, cam, ambient=0.32, diffuse=0.60, specular=0.40, shininess=30)

    ax.imshow(zb.img, extent=[-1.45, 1.45, -0.70, 1.42], origin="upper", interpolation="bilinear")
    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-0.70, 1.42)
    ax.set_aspect("equal")
    ax.axis("off")

    # Crisp black coordinate triad (E, k_y, k_x)
    ox, oy = -0.88, -0.25
    # E axis (vertical up)
    ax.annotate("", xy=(ox, oy + 0.90), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.45, mutation_scale=10))
    ax.text(ox - 0.10, oy + 0.78, "$E$", fontsize=9.5, ha="right", va="center", color="#111111")
    # k_y axis (back-left/up-right slanted as in reference)
    ax.annotate("", xy=(ox - 0.42, oy + 0.25), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.45, mutation_scale=10))
    ax.text(ox - 0.34, oy + 0.01, "$k_y$", fontsize=9.0, ha="center", va="top", color="#111111")
    # k_x axis (front-right slightly downward)
    ax.annotate("", xy=(ox + 1.98, oy - 0.34), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.45, mutation_scale=10))
    ax.text(ox + 1.88, oy - 0.42, "$k_x$", fontsize=9.0, ha="center", va="top", color="#111111")


def _draw_mini_lattice(ax, mode, theme):
    """Render panel a bottom: tilted 3x3 oblique spin lattice with glossy spheres and arrows."""
    zb = ZBuffer(420, 250, (-2.25, 2.25), (-1.28, 1.28))
    right, up, cam = _ortho_basis(azim_deg=-52, elev_deg=42)

    c_mag = theme["mag_rgb"]
    c_cyan = theme["cyan_rgb"]
    c_blue = theme["blue_rgb"]

    xs = np.array([-1.28, 0.0, 1.28])
    ys = np.array([-0.78, 0.0, 0.78])

    # Faint lattice grid lines drawn first underneath via matplotlib plot
    for i in range(3):
        pts = np.array([[xs[i], ys[0], 0.0], [xs[i], ys[2], 0.0]])
        sx, sy, _ = _project_pts(pts, right, up, cam)
        ax.plot(sx, sy, color="#BEC0C8", lw=0.65, ls="--", zorder=1)
    for j in range(3):
        pts = np.array([[xs[0], ys[j], 0.0], [xs[2], ys[j], 0.0]])
        sx, sy, _ = _project_pts(pts, right, up, cam)
        ax.plot(sx, sy, color="#BEC0C8", lw=0.65, ls="--", zorder=1)

    # Blue interstitial spheres (shifted cleanly onto edge midpoints)
    blue_pos = [
        (-0.64, -0.78, -0.02), (0.64, -0.78, -0.02),
        (-0.64, 0.0, -0.02), (0.64, 0.0, -0.02),
        (-0.64, 0.78, -0.02), (0.64, 0.78, -0.02),
    ]
    for bp in blue_pos:
        zb.add_sphere(bp, 0.125, c_blue, right, up, cam, n_lat=28, n_lon=40)

    # Magnetic spheres + spin arrows
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            p = np.array([x, y, 0.0])
            if mode == "s":
                col = c_mag
                dvec = np.array([-0.42, 0.25, 0.87])
            elif mode == "d":
                if i == 1:
                    col = c_cyan
                    dvec = np.array([0.42, -0.25, -0.87])
                else:
                    col = c_mag
                    dvec = np.array([-0.42, 0.25, 0.87])
            else:  # p wave spiral
                if i == 0:
                    col = c_mag
                    dvec = np.array([-0.48, 0.24, 0.84])
                elif i == 1:
                    col = c_cyan
                    dvec = np.array([-0.92, -0.25, -0.24])
                else:
                    col = c_mag
                    dvec = np.array([0.88, -0.25, -0.36])
            zb.add_sphere(p, 0.165, col, right, up, cam, n_lat=32, n_lon=46)
            zb.add_arrow3d(p, dvec, shaft_len=0.46, shaft_r=0.044, head_len=0.20, head_r=0.095,
                           color_rgb=col, right=right, up=up, cam=cam, centered=True)

    ax.imshow(zb.img, extent=[-2.25, 2.25, -1.28, 1.28], origin="upper", interpolation="bilinear", zorder=2)
    ax.set_xlim(-2.25, 2.25)
    ax.set_ylim(-1.28, 1.28)
    ax.set_aspect("equal")
    ax.axis("off")

    if mode == "d":
        arr = FancyArrowPatch((-0.92, -0.98), (0.92, -0.98),
                              connectionstyle="arc3,rad=0.22",
                              arrowstyle="<|-|>", mutation_scale=9, lw=1.25, color="#111111", zorder=4)
        ax.add_patch(arr)
        ax.text(0.0, -1.35, r"$[C_2 || C_4]$", fontsize=9.8, ha="center", va="top", color="#111111")
    elif mode == "p":
        arr = FancyArrowPatch((-0.92, -0.96), (0.92, -1.06),
                              arrowstyle="-|>", mutation_scale=10, lw=1.35, color="#111111", zorder=4)
        ax.add_patch(arr)
        ax.text(0.0, -1.35, r"$[C_2 || \mathbf{t}]$", fontsize=9.8, ha="center", va="top", color="#111111")


def _draw_panel_c(ax, theme):
    """Render panel c: tall 3D Brillouin zone box containing multi-sheet Fermi surface."""
    zb = ZBuffer(360, 560, (-0.98, 1.05), (-1.92, 1.92))
    right, up, cam = _ortho_basis(azim_deg=-64, elev_deg=17)

    c_mag = theme["mag_rgb"]
    c_cyan = theme["cyan_rgb"]
    c_grey = theme["grey_rgb"]
    if theme["recolored"]:
        # Let cmap drive continuous variation on the surface too
        def spin_col(val):
            return theme["cmap"](np.clip(0.5 + 0.48 * val, 0.0, 1.0))[..., :3]
    else:
        def spin_col(val):
            v = np.clip(0.5 + 0.5 * val, 0.0, 1.0)
            return theme["cmap"](v)[..., :3]

    # Box dimensions
    bx, by, bz = 0.48, 0.40, 1.48

    # Helper to draw back wireframe edges
    def draw_box_edges(front=False):
        corners = np.array([
            [-bx, -by, -bz], [bx, -by, -bz], [bx, by, -bz], [-bx, by, -bz],
            [-bx, -by, bz], [bx, -by, bz], [bx, by, bz], [-bx, by, bz],
        ])
        sx, sy, sz = _project_pts(corners, right, up, cam)
        edges = [
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        ]
        # Back corner is the one with min sz
        back_idx = int(np.argmin(sz))
        for i, j in edges:
            is_back = (i == back_idx or j == back_idx)
            if front and not is_back:
                ax.plot([sx[i], sx[j]], [sy[i], sy[j]], color="#222222", lw=0.72, zorder=4)
            elif (not front) and is_back:
                ax.plot([sx[i], sx[j]], [sy[i], sy[j]], color="#A2A5AC", lw=0.58, zorder=1)

    draw_box_edges(front=False)

    # Central double-shell peanut / Fermi barrel along kz (smooth organic lobes, no jagged hole!)
    u = np.linspace(0, 2 * np.pi, 240)
    v = np.linspace(-1.0, 1.0, 200)
    U, V = np.meshgrid(u, v)

    # Vivid spin-polarized inner double-lobe core
    r_in = 0.30 * (0.76 + 0.30 * np.cos(np.pi * V) ** 2 - 0.14 * np.cos(2 * np.pi * V))
    r_in = r_in * np.sqrt(np.clip(1.0 - (V / 0.995) ** 4, 0.0, 1.0))
    Xi = r_in * np.cos(U) * 1.14
    Yi = r_in * np.sin(U) * 0.92
    Zi = 0.72 * V
    s_in = np.sin(U - 0.25) * 1.25
    zb.splat_grid(Xi, Yi, Zi, spin_col(s_in), right, up, cam,
                  ambient=0.35, diffuse=0.58, specular=0.34, shininess=24)

    # Outer sculpted grey bands hugging upper/lower waist organically (two smooth toroidal collars!)
    for z0 in (-0.36, 0.36):
        t_c = np.linspace(-1.0, 1.0, 75)
        UC, TC = np.meshgrid(u, t_c)
        r_col = 0.36 + 0.095 * np.cos(np.pi * TC * 0.92) + 0.03 * np.cos(2 * UC)
        Xc = r_col * np.cos(UC) * 1.05
        Yc = r_col * np.sin(UC) * 0.86
        Zc = z0 + 0.19 * TC
        s_col = 0.42 * np.sin(UC + 0.35) * np.cos(np.pi * TC * 0.5)
        col_c = 0.68 * c_grey + 0.32 * spin_col(s_col)
        zb.splat_grid(Xc, Yc, Zc, col_c, right, up, cam,
                      ambient=0.38, diffuse=0.52, specular=0.25, shininess=20)

    # Smooth translucent vertical side wings wrapping left/right flanks
    for u0 in (-0.15, np.pi - 0.15):
        du_w = np.linspace(-0.78, 0.78, 70)
        v_w = np.linspace(-0.74, 0.74, 90)
        UW, VW = np.meshgrid(u0 + du_w, v_w)
        r_w = 0.42 * (0.86 + 0.16 * np.cos(np.pi * VW / 0.74))
        Xw = r_w * np.cos(UW) * 1.04
        Yw = r_w * np.sin(UW) * 0.88
        Zw = VW
        s_w = 0.55 * np.sin(UW) * np.cos(np.pi * VW * 0.7)
        col_w = 0.66 * c_grey + 0.34 * spin_col(s_w)
        zb.splat_grid(Xw, Yw, Zw, col_w, right, up, cam,
                      ambient=0.38, diffuse=0.52, specular=0.24, shininess=20, alpha=0.88)

    # Upper & lower wavy Fermi pocket caps near +zm and -zm
    for sgn in (-1.0, 1.0):
        rr = np.linspace(0.05, 0.44, 90)
        tt = np.linspace(0, 2 * np.pi, 220)
        RR, TT = np.meshgrid(rr, tt, indexing="ij")
        Xc = RR * np.cos(TT) * 1.04
        Yc = RR * np.sin(TT) * 0.86
        Zc = sgn * (0.88 + 0.44 * np.sin(np.pi * np.clip(RR / 0.44, 0, 1))
                    - 0.10 * np.cos(2 * TT) * (RR / 0.44))
        sc = np.sin(TT + sgn * 0.25) * 1.05
        col_cap = 0.30 * c_grey + 0.70 * spin_col(sc)
        zb.splat_grid(Xc, Yc, Zc, col_cap, right, up, cam,
                      ambient=0.34, diffuse=0.58, specular=0.30, shininess=24)

        RR2 = np.linspace(0.14, 0.46, 80)
        R2, T2 = np.meshgrid(RR2, tt, indexing="ij")
        X2 = R2 * np.cos(T2) * 1.02
        Y2 = R2 * np.sin(T2) * 0.82
        Z2 = sgn * (1.14 + 0.32 * np.cos(np.pi * (R2 - 0.14) / 0.32))
        col_sk = 0.70 * c_grey + 0.30 * spin_col(0.8 * np.cos(T2 + 0.5))
        zb.splat_grid(X2, Y2, Z2, col_sk, right, up, cam,
                      ambient=0.38, diffuse=0.52, specular=0.22, shininess=18)

    ax.imshow(zb.img, extent=[-0.98, 1.05, -1.92, 1.92], origin="upper", interpolation="bilinear", zorder=2)
    draw_box_edges(front=True)

    # High-symmetry dots: z_m (top), x_m (left edge), Y_m (right edge) placed cleanly outside lines
    pts_sym = {
        "z": np.array([0.0, 0.0, bz]),
        "x": np.array([-bx, 0.0, 0.0]),
        "Y": np.array([0.0, by, 0.0]),
    }
    for key, p in pts_sym.items():
        sx, sy, _ = _project_pts(p, right, up, cam)
        ax.scatter([sx], [sy], s=14, color="#111111", zorder=6)
        if key == "z":
            ax.text(sx - 0.18, sy + 0.12, r"$\mathrm{z_m}$", fontsize=9.8, ha="right", va="bottom", color="#111111", zorder=7)
        elif key == "x":
            ax.text(sx - 0.16, sy - 0.04, r"$\mathrm{x_m}$", fontsize=9.8, ha="right", va="center", color="#111111", zorder=7)
        else:
            ax.text(sx + 0.18, sy + 0.01, r"$\mathrm{Y_m}$", fontsize=9.8, ha="left", va="center", color="#111111", zorder=7)

    # Coordinate triad at bottom-left of panel c
    ox, oy = -0.62, -1.35
    ax.annotate("", xy=(ox, oy + 0.72), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.35, mutation_scale=9))
    ax.text(ox - 0.08, oy + 0.62, "$k_z$", fontsize=9.2, ha="right", va="center", color="#111111")
    ax.annotate("", xy=(ox - 0.34, oy - 0.30), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.35, mutation_scale=9))
    ax.text(ox - 0.30, oy - 0.42, "$k_x$", fontsize=9.2, ha="center", va="top", color="#111111")
    ax.annotate("", xy=(ox + 0.56, oy - 0.16), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.35, mutation_scale=9))
    ax.text(ox + 0.52, oy - 0.25, "$k_y$", fontsize=9.2, ha="center", va="top", color="#111111")

    ax.set_xlim(-0.98, 1.05)
    ax.set_ylim(-1.92, 1.92)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_spin_plane_pair(ax, variant, theme):
    """Render one L-shaped pair of 3D perspective k-space spin-texture planes (panel d)."""
    cmap = theme["cmap"]
    norm = Normalize(vmin=-0.32, vmax=0.32)

    # Affine bases for the two perspective planes meeting along (x0, y0) -> (x0 + ux, y0 + uy)
    # Left-front corner of crease at (0, 0)
    # k_y vector (going right and slightly down)
    vy = np.array([1.02, -0.22])
    # k_z vector (going up)
    vz = np.array([0.05, 1.72])
    # k_x vector (going down-left from crease)
    vx = np.array([-0.50, -0.58])

    def map_vert(ky, kz):
        return 0.5 * (ky + 1.0) * vy + 0.5 * (kz + 1.0) * vz

    def map_horiz(kx, ky):
        return 0.5 * (ky + 1.0) * vy + 0.5 * (1.0 - kx) * vx

    # Draw subtle white background quads with crisp edges
    vc = np.array([map_vert(-1, -1), map_vert(1, -1), map_vert(1, 1), map_vert(-1, 1)])
    hc = np.array([map_horiz(1, -1), map_horiz(1, 1), map_horiz(-1, 1), map_horiz(-1, -1)])
    ax.fill(vc[:, 0], vc[:, 1], color="#FAFBFD", zorder=1)
    ax.fill(hc[:, 0], hc[:, 1], color="#FAFBFD", zorder=1)

    # Sample vertical plane (k_y, k_z) spin texture field
    ny_v, nz_v = 38, 48
    ky_g = np.linspace(-0.96, 0.96, ny_v)
    kz_g = np.linspace(-0.96, 0.96, nz_v)
    KY, KZ = np.meshgrid(ky_g, kz_g)

    if variant == "left":
        # Rich horizontal rippled bands + delicate outer field
        env = (
            0.88 * np.exp(-((np.abs(KY) - 0.34) / 0.25) ** 2) * (
                0.76 * np.exp(-((np.abs(KZ) - 0.20) / 0.11) ** 2)
                - 0.62 * np.exp(-((np.abs(KZ) - 0.56) / 0.11) ** 2)
                + 0.42 * np.exp(-((np.abs(KZ) - 0.86) / 0.08) ** 2)
            )
            + 0.28 * np.exp(-((np.abs(KY) - 0.72) / 0.16) ** 2) * np.cos(np.pi * KZ * 2.8)
        )
        sy_v = 0.27 * np.tanh(2.0 * np.sign(KY) * np.abs(KY) ** 0.48 * env)
        mask_v = np.abs(sy_v) > 0.018
        bg_alpha = 0.36
        p_all = map_vert(KY[..., None], KZ[..., None])
        ax.scatter(p_all[..., 0].ravel(), p_all[..., 1].ravel(), s=0.32, color="#B2B5BC", alpha=0.52, zorder=2)
    else:
        # Cleaner 2x3 cyan/magenta quadrants matching right panel d
        env = (
            np.exp(-((np.abs(KY) - 0.36) / 0.28) ** 2) * (
                0.92 * np.exp(-((np.abs(KZ) - 0.24) / 0.18) ** 2)
                - 0.85 * np.exp(-((np.abs(KZ) - 0.68) / 0.18) ** 2)
            )
        )
        sy_v = 0.30 * np.tanh(2.4 * (-np.sign(KY)) * np.abs(KY) ** 0.40 * env)
        mask_v = np.abs(sy_v) > 0.025
        bg_alpha = 0.42
        p_all = map_vert(KY[..., None], KZ[..., None])
        ax.scatter(p_all[..., 0].ravel(), p_all[..., 1].ravel(), s=0.30, color="#C8CBD2", alpha=0.45, zorder=2)

    # Render colored quiver segments on vertical plane
    p0_v = map_vert(KY[..., None], KZ[..., None])
    # In-plane spin arrow direction
    ang_v = np.where(sy_v >= 0, 0.22 * np.pi, -0.78 * np.pi) + 0.35 * np.sin(np.pi * KZ)
    len_v = 0.018 + 0.095 * (np.abs(sy_v) / 0.30)
    dx_v = len_v * np.cos(ang_v)
    dy_v = len_v * np.sin(ang_v)

    segs_v = []
    cols_v = []
    for r in range(nz_v):
        for c in range(ny_v):
            if mask_v[r, c]:
                x, y = p0_v[r, c, 0], p0_v[r, c, 1]
                segs_v.append([(x - 0.45 * dx_v[r, c], y - 0.45 * dy_v[r, c]),
                               (x + 0.55 * dx_v[r, c], y + 0.55 * dy_v[r, c])])
                cols_v.append(cmap(norm(sy_v[r, c])))
    if segs_v:
        lc_v = LineCollection(segs_v, colors=cols_v, linewidths=0.72, alpha=0.88, zorder=3)
        ax.add_collection(lc_v)

    # Translucent smooth glow dots for richer density matching Nature Fig 1d
    vm = mask_v
    cols_dot = cmap(norm(sy_v[vm]))
    ax.scatter(p0_v[vm, 0], p0_v[vm, 1], s=4.5, c=cols_dot, alpha=bg_alpha, edgecolors="none", zorder=2.5)

    # Horizontal plane (k_x, k_y) spin texture field
    nx_h, ny_h = 30, 38
    kx_g = np.linspace(-0.96, 0.96, nx_h)
    ky_h = np.linspace(-0.96, 0.96, ny_h)
    KX, KYH = np.meshgrid(kx_g, ky_h, indexing="ij")

    if variant == "left":
        sy_h = -0.32 * np.tanh(3.2 * KYH) * (
            np.exp(-((np.abs(KYH) - 0.38) / 0.34) ** 2)
            * np.exp(-((KX) / 0.58) ** 2)
            - 0.25 * np.exp(-((np.abs(KX) - 0.85) / 0.20) ** 2) * np.exp(-(KYH / 0.55) ** 2)
        )
        mask_h = np.abs(sy_h) > 0.015
    else:
        sy_h = -0.33 * np.tanh(3.4 * KYH) * (
            np.exp(-((np.abs(KYH) - 0.40) / 0.32) ** 2)
            * np.exp(-((KX) / 0.62) ** 2)
            - 0.18 * np.exp(-((np.abs(KX) - 0.86) / 0.18) ** 2) * np.exp(-(KYH / 0.50) ** 2)
        )
        mask_h = np.abs(sy_h) > 0.022

    p0_h = map_horiz(KX[..., None], KYH[..., None])
    ax.scatter(p0_h[..., 0].ravel(), p0_h[..., 1].ravel(), s=0.35, color="#B2B5BC", alpha=0.50, zorder=2)
    hm = mask_h
    cols_h = cmap(norm(sy_h[hm]))
    ax.scatter(p0_h[hm, 0], p0_h[hm, 1], s=5.8, c=cols_h, alpha=0.62, edgecolors="none", zorder=2.5)

    segs_h = []
    cols_hs = []
    ang_h = np.where(sy_h >= 0, 0.08 * np.pi, -0.92 * np.pi) + 0.25 * np.sin(np.pi * KX)
    len_h = 0.022 + 0.085 * (np.abs(sy_h) / 0.32)
    for r in range(nx_h):
        for c in range(ny_h):
            if mask_h[r, c]:
                x, y = p0_h[r, c, 0], p0_h[r, c, 1]
                dx = len_h[r, c] * np.cos(ang_h[r, c])
                dy = len_h[r, c] * np.sin(ang_h[r, c])
                segs_h.append([(x - 0.45 * dx, y - 0.45 * dy), (x + 0.55 * dx, y + 0.55 * dy)])
                cols_hs.append(cmap(norm(sy_h[r, c])))
    if segs_h:
        ax.add_collection(LineCollection(segs_h, colors=cols_hs, linewidths=0.72, alpha=0.88, zorder=3))

    # Crisp plane borders
    ax.plot(np.append(vc[:, 0], vc[0, 0]), np.append(vc[:, 1], vc[0, 1]), color="#222222", lw=0.72, zorder=4)
    ax.plot(np.append(hc[:, 0], hc[0, 0]), np.append(hc[:, 1], hc[0, 1]), color="#222222", lw=0.72, zorder=4)

    # High-symmetry points + labels
    pz = map_vert(0.0, 1.0)
    py_v = map_vert(1.0, 0.0)
    pg_v = map_vert(0.0, 0.0)
    px_h = map_horiz(-1.0, 0.0)
    py_h = map_horiz(0.0, 1.0)
    pg_h = map_horiz(0.0, 0.0)

    for pt in (pz, py_v, pg_v, px_h, py_h, pg_h):
        ax.scatter([pt[0]], [pt[1]], s=11, color="#111111", zorder=6)

    ax.text(pz[0] + 0.01, pz[1] + 0.04, r"$\mathrm{z_m}$", fontsize=9.2, ha="center", va="bottom", color="#111111")
    ax.text(py_v[0] + 0.05, py_v[1] - 0.01, r"$\mathrm{Y_m}$", fontsize=9.2, ha="left", va="center", color="#111111")
    ax.text(pg_v[0] - 0.04, pg_v[1] + 0.01, r"$\Gamma$", fontsize=9.2, ha="right", va="center",
            color="#111111", bbox=dict(boxstyle="round,pad=0.05", fc="#FFFFFF", ec="none", alpha=0.65), zorder=7)
    ax.text(px_h[0] - 0.02, px_h[1] - 0.05, r"$\mathrm{x_m}$", fontsize=9.2, ha="center", va="top", color="#111111")
    ax.text(py_h[0] + 0.05, py_h[1] - 0.04, r"$\mathrm{Y_m}$", fontsize=9.2, ha="left", va="top", color="#111111")
    ax.text(pg_h[0] + 0.03, pg_h[1] + 0.06, r"$\Gamma$", fontsize=9.0, ha="left", va="bottom",
            color="#111111", bbox=dict(boxstyle="round,pad=0.04", fc="#FFFFFF", ec="none", alpha=0.58), zorder=7)

    ax.set_xlim(-0.62, 1.38)
    ax.set_ylim(-0.82, 1.98)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_panel_b(ax, theme):
    """Render panel b: Spiral p-wave magnetic supercell 3D box with helical arrows."""
    zb = ZBuffer(1080, 260, (-5.45, 5.45), (-1.18, 1.18))
    right, up, cam = _ortho_basis(azim_deg=-86, elev_deg=9)

    c_mag = theme["mag_rgb"]
    c_cyan = theme["cyan_rgb"]
    c_blue = theme["blue_rgb"]

    # Supercell bounding box wireframe: X=b(y) horizontal, Y=c(z) depth, Z=a(x) vertical
    bx, by, bz = 5.05, 0.52, 0.58

    def to_world(b, c, a):
        return np.array([b, c, a], dtype=float)

    box_c = np.array([
        to_world(-bx, -by, -bz), to_world(bx, -by, -bz), to_world(bx, by, -bz), to_world(-bx, by, -bz),
        to_world(-bx, -by, bz), to_world(bx, -by, bz), to_world(bx, by, bz), to_world(-bx, by, bz),
    ])
    bsx, bsy, _ = _project_pts(box_c, right, up, cam)
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    for i, j in edges:
        ax.plot([bsx[i], bsx[j]], [bsy[i], bsy[j]], color="#8B8D94", lw=0.72, zorder=1)

    # 10 spiral positions along b(y): left 5 magenta, right 5 cyan
    xs = np.linspace(-4.58, 4.58, 10)
    angles = np.linspace(0.18, 2.0 * np.pi + 0.18, 10, endpoint=False)
    for k, (xb, phi) in enumerate(zip(xs, angles)):
        col = c_mag if k < 5 else c_cyan
        a_off = -0.20 if k % 2 == 0 else 0.20
        c_off = -0.18 if k % 2 == 0 else 0.18
        p = to_world(xb, c_off, a_off)
        # Smooth helical rotation in (a, b, c) with clear vertical wave from magenta up to cyan down
        sa = np.cos(phi)
        sb = 0.25 * np.sin(phi)
        sc = 0.35 * np.sin(phi)
        dvec = to_world(sb, sc, sa)
        zb.add_sphere(p, 0.21, col, right, up, cam, n_lat=30, n_lon=40)
        zb.add_arrow3d(p, dvec, shaft_len=0.70, shaft_r=0.052, head_len=0.25, head_r=0.115,
                       color_rgb=col, right=right, up=up, cam=cam, centered=True)

        # Interstitial blue dumbbell pairs
        if k < 9:
            xm = 0.5 * (xs[k] + xs[k + 1])
            am = 0.20 if k % 2 == 0 else -0.20
            cm = 0.12 if k % 2 == 0 else -0.12
            p1 = to_world(xm - 0.14, cm, am)
            p2 = to_world(xm + 0.14, cm, am)
            zb.add_cylinder(p1, p2, 0.048, c_blue * 0.85, right, up, cam, n_ang=20, n_len=12)
            zb.add_sphere(p1, 0.112, c_blue, right, up, cam, n_lat=22, n_lon=30)
            zb.add_sphere(p2, 0.112, c_blue, right, up, cam, n_lat=22, n_lon=30)

    # Extra blue atom at right edge
    zb.add_sphere(to_world(4.86, 0.06, -0.20), 0.112, c_blue, right, up, cam, n_lat=22, n_lon=30)

    # Central vertical grey symmetry axis [C_2z || M_y t]
    zb.add_cylinder(to_world(0.0, 0.0, -0.78), to_world(0.0, 0.0, 0.88), 0.055,
                    theme["grey_rgb"], right, up, cam, n_ang=24, n_len=18, specular=0.25)

    ax.imshow(zb.img, extent=[-5.45, 5.45, -1.18, 1.18], origin="upper", interpolation="bilinear", zorder=3)

    # Labels above box
    ax.text(-4.52, 0.74, "位点A", fontsize=9.8, color=theme["mag"], fontweight="bold", ha="center", va="bottom")
    ax.text(-3.55, 0.74, "位点B", fontsize=9.8, color=theme["blue"], fontweight="bold", ha="center", va="bottom")
    ax.text(0.02, 0.94, r"$[C_{2z} || M_y \mathbf{t}]$", fontsize=9.8, color="#7A7C82", ha="center", va="bottom")

    # Dashed translation guide lines + arrow underneath
    ax.plot([-4.58, -4.58], [0.05, -0.92], color="#111111", lw=1.1, ls=(0, (4, 3)), zorder=5)
    ax.plot([-0.02, -0.02], [-0.45, -1.26], color="#111111", lw=1.1, ls=(0, (4, 3)), zorder=5)
    ax.annotate("", xy=(-0.06, -1.16), xytext=(-4.54, -0.82),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=10))
    ax.text(2.15, -1.04, r"$\langle C_2 || \mathbf{t} \rangle$", fontsize=10.5, color="#111111", ha="center", va="center")

    ax.set_xlim(-5.45, 5.45)
    ax.set_ylim(-1.35, 1.24)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_panel_f(ax, theme):
    """Render panel f: Conical ferromagnet 2D/3D side view with tilted parallel arrows."""
    zb = ZBuffer(1080, 240, (-5.45, 5.45), (-1.05, 1.05))
    right, up, cam = _ortho_basis(azim_deg=-90, elev_deg=0)

    c_mag = theme["mag_rgb"]
    c_blue = theme["blue_rgb"]

    # Crisp outer rectangle
    rect = Rectangle((-5.05, -0.58), 10.10, 1.16, fill=False, edgecolor="#8B8D94", lw=0.82, zorder=1)
    ax.add_patch(rect)

    def to_world(b, c, a):
        return np.array([b, c, a], dtype=float)

    # 11 magenta sites staggered top/bottom with conical ferromagnet tilts
    xs = np.linspace(-4.58, 4.58, 11)
    for k, xb in enumerate(xs):
        a_off = -0.20 if k % 2 == 0 else 0.20
        p = to_world(xb, 0.0, a_off)
        tilt = 0.56 * np.sin(2.0 * np.pi * k / 5.0 + 0.6)
        dvec = to_world(tilt, 0.12, 0.88)
        zb.add_sphere(p, 0.205, c_mag, right, up, cam, n_lat=28, n_lon=38)
        zb.add_arrow3d(p, dvec, shaft_len=0.64, shaft_r=0.050, head_len=0.22, head_r=0.108,
                       color_rgb=c_mag, right=right, up=up, cam=cam, centered=True)

        if k < 10:
            xm = 0.5 * (xs[k] + xs[k + 1])
            am = 0.20 if k % 2 == 0 else -0.20
            p1 = to_world(xm - 0.14, 0.0, am)
            p2 = to_world(xm + 0.14, 0.0, am)
            zb.add_cylinder(p1, p2, 0.046, c_blue * 0.85, right, up, cam, n_ang=20, n_len=12)
            zb.add_sphere(p1, 0.110, c_blue, right, up, cam, n_lat=20, n_lon=28)
            zb.add_sphere(p2, 0.110, c_blue, right, up, cam, n_lat=20, n_lon=28)

    ax.imshow(zb.img, extent=[-5.45, 5.45, -1.05, 1.05], origin="upper", interpolation="bilinear", zorder=3)

    # Short dashed lines + arrow + label
    ax.plot([-1.83, -1.83], [0.16, -0.95], color="#111111", lw=1.1, ls=(0, (4, 3)), zorder=5)
    ax.plot([-0.01, -0.01], [-0.24, -1.24], color="#111111", lw=1.1, ls=(0, (4, 3)), zorder=5)
    ax.annotate("", xy=(-0.05, -1.14), xytext=(-1.80, -0.86),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=10))
    ax.text(2.15, -0.98, r"$\langle C_6 || \mathbf{t}' \rangle$", fontsize=10.5, color="#111111", ha="center", va="center")

    ax.set_xlim(-5.45, 5.45)
    ax.set_ylim(-1.32, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_rgb_triad(ax, show_c=True):
    """Small RGB coordinate triad (a(x) red up, b(y) green right, c(z) dot) matching Fig 1b/f."""
    ox, oy = 0.38, 0.32
    ax.annotate("", xy=(ox, oy + 0.52), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#D92626", lw=1.8, mutation_scale=9))
    ax.text(ox, oy + 0.58, r"$a\ (x)$", fontsize=8.8, ha="center", va="bottom", color="#111111")
    ax.annotate("", xy=(ox + 0.56, oy), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#18B018", lw=1.8, mutation_scale=9))
    ax.text(ox + 0.62, oy, r"$b\ (y)$", fontsize=8.8, ha="left", va="center", color="#111111")
    if show_c:
        ax.scatter([ox], [oy], s=26, color="#8D9096", edgecolors="#FFFFFF", linewidths=0.4, zorder=5)
        ax.text(ox - 0.08, oy - 0.06, r"$c\ (z)$", fontsize=8.8, ha="right", va="top", color="#111111")
    else:
        ax.scatter([ox], [oy], s=22, color="#8D9096", edgecolors="#FFFFFF", linewidths=0.4, zorder=5)
    ax.set_xlim(0.0, 1.45)
    ax.set_ylim(0.0, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")


def _plot_spin_curve(ax, x, y, spin, cmap, norm, lw=2.3):
    pts = np.array([x, y]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    s_mid = 0.5 * (spin[:-1] + spin[1:])
    lc = LineCollection(segs, cmap=cmap, norm=norm, linewidths=lw, capstyle="round", joinstyle="round", zorder=3)
    lc.set_array(s_mid)
    ax.add_collection(lc)


def _draw_band_panel_e(ax, soc_on, theme):
    """Panel e: Spiral p-wave spin-split band structure (antisymmetric in k_y)."""
    cmap = theme["cmap"]
    norm = Normalize(vmin=-0.05, vmax=0.05)
    x = np.linspace(-1.0, 1.0, 500)

    # Upper V-shaped shifted bands (p-wave antisymmetric: E_up(k) = E_dn(-k), S_y(-k) = -S_y(k))
    shift = 0.095 if soc_on else 0.082
    gap_u = 0.042 if soc_on else 0.036

    y_u1 = gap_u + 0.58 * (x + shift) ** 2 - 0.014 * np.exp(-((x + shift) / 0.14) ** 2)
    s_u1 = 0.05 * np.tanh(3.8 * (0.04 - x))
    _plot_spin_curve(ax, x, y_u1, s_u1, cmap, norm, lw=2.2)

    y_u2 = gap_u + 0.58 * (x - shift) ** 2 - 0.014 * np.exp(-((x - shift) / 0.14) ** 2)
    s_u2 = -0.05 * np.tanh(3.8 * (0.04 + x))
    _plot_spin_curve(ax, x, y_u2, s_u2, cmap, norm, lw=2.2)

    # Main inverted-V spin-split pair peaking near E=+0.024 eV at x = ±0.08
    pk = 0.075 if soc_on else 0.068
    y_m1 = 0.024 - 0.114 * np.sqrt((x + pk) ** 2 + 0.050 ** 2) + 0.006
    y_m1 += 0.010 * (x ** 2) * (x < -0.2)
    # Left slope vivid magenta, drops steeply right of peak turning cyan/grey
    s_m1 = 0.048 * np.tanh(4.0 * (0.14 - x)) * (1.0 - 0.35 * np.clip((-x - 0.72) / 0.30, 0, 1))
    _plot_spin_curve(ax, x, y_m1, s_m1, cmap, norm, lw=2.35)

    y_m2 = 0.024 - 0.114 * np.sqrt((x - pk) ** 2 + 0.050 ** 2) + 0.006
    y_m2 += 0.010 * (x ** 2) * (x > 0.2)
    s_m2 = -0.048 * np.tanh(4.0 * (0.14 + x)) * (1.0 - 0.35 * np.clip((x - 0.72) / 0.30, 0, 1))
    _plot_spin_curve(ax, x, y_m2, s_m2, cmap, norm, lw=2.35)

    # Second lower pair crossing near Gamma at E=0 (left edge cyan/grey, right edge magenta/grey)
    y_l1 = 0.001 - 0.120 * np.sqrt((x + 0.01) ** 2 + 0.062 ** 2) + 0.007
    s_l1 = -0.044 * np.tanh(2.8 * (x + 0.10)) * np.clip(1.0 - 0.85 * (np.abs(x) - 0.65) / 0.35, 0.05, 1.0)
    _plot_spin_curve(ax, x, y_l1, s_l1, cmap, norm, lw=2.0)

    y_l2 = 0.001 - 0.120 * np.sqrt((x - 0.01) ** 2 + 0.062 ** 2) + 0.007
    s_l2 = 0.044 * np.tanh(2.8 * (0.10 - x)) * np.clip(1.0 - 0.85 * (np.abs(x) - 0.65) / 0.35, 0.05, 1.0)
    _plot_spin_curve(ax, x, y_l2, s_l2, cmap, norm, lw=2.0)

    # Corner grey tails
    x_tail = np.linspace(-1.0, -0.56, 80)
    y_t = -0.078 + 0.017 * np.exp(-((x_tail + 0.74) / 0.16) ** 2) if soc_on else -0.070 + 0.013 * np.exp(-((x_tail + 0.76) / 0.18) ** 2)
    s_t = np.zeros_like(x_tail)
    _plot_spin_curve(ax, x_tail, y_t, s_t, cmap, norm, lw=1.7)
    _plot_spin_curve(ax, -x_tail[::-1], y_t[::-1], s_t, cmap, norm, lw=1.7)


def _draw_band_panel_g(ax, soc_on, theme):
    """Panel g: Conical ferromagnet band structure (symmetric in k_y)."""
    cmap = theme["cmap"]
    norm = Normalize(vmin=-0.05, vmax=0.05)
    x = np.linspace(-1.0, 1.0, 500)

    if soc_on:
        # Upper magenta W-shape band
        y_u1 = 0.046 - 0.014 * np.exp(-((np.abs(x) - 0.22) / 0.13) ** 2) + 0.18 * np.maximum(np.abs(x) - 0.22, 0.0) ** 1.45
        s_u1 = np.full_like(x, 0.048)
        _plot_spin_curve(ax, x, y_u1, s_u1, cmap, norm, lw=2.3)

        # Inner cyan bump peeking below upper gap
        x_mid = np.linspace(-0.22, 0.22, 160)
        y_mid = 0.056 - 0.42 * x_mid ** 2
        s_mid = np.full_like(x_mid, -0.046)
        _plot_spin_curve(ax, x_mid, y_mid, s_mid, cmap, norm, lw=2.2)

        # Main symmetric inverted-U (magenta peak near Gamma, cyan wings)
        y_m = 0.032 - 0.095 * np.abs(x) ** 1.32 - 0.011 * np.exp(-(x / 0.11) ** 2)
        y_m = np.clip(y_m, -0.09, 0.08)
        s_m = 0.048 * np.tanh(7.5 * (0.20 - np.abs(x)))
        _plot_spin_curve(ax, x, y_m, s_m, cmap, norm, lw=2.4)

        # Bottom cyan arch
        y_b = -0.046 - 0.022 * np.sin(0.5 * np.pi * np.abs(x)) ** 1.3 - 0.004 * (1 - np.cos(2 * np.pi * x))
        s_b = np.full_like(x, -0.048)
        _plot_spin_curve(ax, x, y_b, s_b, cmap, norm, lw=2.3)
    else:
        # SOC off: upper magenta double curve + wider split bottom cyan bands
        y_u1 = 0.062 - 0.016 * np.exp(-((np.abs(x) - 0.24) / 0.15) ** 2) + 0.19 * np.maximum(np.abs(x) - 0.22, 0.0) ** 1.4
        s_u1 = np.full_like(x, 0.048)
        _plot_spin_curve(ax, x, y_u1, s_u1, cmap, norm, lw=2.3)

        x_mid = np.linspace(-0.28, 0.28, 180)
        y_mid = 0.068 - 0.28 * x_mid ** 2
        s_mid = np.full_like(x_mid, -0.044)
        _plot_spin_curve(ax, x_mid, y_mid, s_mid, cmap, norm, lw=2.0)

        # Main inverted-U with magenta crown
        y_m = 0.041 - 0.090 * np.abs(x) ** 1.25 - 0.010 * np.exp(-(x / 0.09) ** 2)
        s_m = 0.048 * np.tanh(8.5 * (0.18 - np.abs(x)))
        _plot_spin_curve(ax, x, y_m, s_m, cmap, norm, lw=2.4)

        # Two lower cyan bands splitting symmetrically toward Gamma
        y_b1 = -0.036 - 0.022 * np.sin(0.65 * np.pi * np.abs(x)) ** 1.4
        s_b1 = np.full_like(x, -0.048)
        _plot_spin_curve(ax, x, y_b1, s_b1, cmap, norm, lw=2.25)

        y_b2 = -0.075 + 0.023 * np.abs(x) ** 1.35
        s_b2 = np.full_like(x, -0.048)
        _plot_spin_curve(ax, x, y_b2, s_b2, cmap, norm, lw=2.25)


def _style_band_ax(ax, show_ylabel=False, show_xticks=False, title=None):
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(-0.08, 0.08)
    ax.axvline(0.0, color="#111111", lw=1.05, ls="--", zorder=1)
    ax.axhline(0.0, color="#111111", lw=0.95, ls=":", zorder=1)
    ax.set_yticks([-0.08, 0.0, 0.08])
    ax.tick_params(axis="both", which="major", labelsize=9.2, length=3.2, width=0.85, color="#111111")
    for sp in ax.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")
    if show_ylabel:
        ax.set_yticklabels(["$-0.08$", "$0$", "$0.08$"])
        ax.set_ylabel(r"$E - E_\mathrm{F}\ (\mathrm{eV})$", fontsize=10.2, labelpad=3)
    else:
        ax.set_yticklabels([])
    ax.set_xticks([-1.0, 0.0, 1.0])
    if show_xticks:
        ax.set_xticklabels([r"$-\mathrm{Y_m}$", r"$\Gamma$", r"$\mathrm{Y_m}$"], fontsize=10.0)
    else:
        ax.set_xticklabels([])
    if title:
        ax.set_title(title, fontsize=10.8, pad=5, color="#111111")


def _draw_colorbar(fig, rect, cmap, vmin, vmax, label_top):
    cax = fig.add_axes(rect)
    grad = np.linspace(vmax, vmin, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[0, 1, vmin, vmax], origin="upper")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    fig.text(rect[0] + rect[2] * 0.5, rect[1] + rect[3] + 0.014, label_top,
             fontsize=10.2, ha="center", va="bottom", color="#111111")
    fig.text(rect[0] + rect[2] * 0.5, rect[1] + rect[3] + 0.002, f"{vmax:g}",
             fontsize=9.4, ha="center", va="bottom", color="#111111") if False else None
    # Match Nature placement: numbers right beside top and bottom ticks or just below/above bar
    cax.text(0.5, 0.985, f"{vmax:g}", transform=cax.transAxes, fontsize=9.4,
             ha="center", va="top", color="#111111",
             bbox=dict(boxstyle="square,pad=0.04", fc="#FFFFFF", ec="none", alpha=0.0)) if False else None
    # Clean external labels matching reference exactly (top value right above bar, bottom value right below bar)
    fig.text(rect[0] + rect[2] * 0.5, rect[1] + rect[3] + 0.005, f"{vmax:g}",
             fontsize=9.6, ha="center", va="bottom", color="#111111")
    fig.text(rect[0] + rect[2] * 0.5, rect[1] - 0.006, f"{vmin:g}",
             fontsize=9.6, ha="center", va="top", color="#111111")


def build_figure(out_png: Path):
    theme = _get_theme()
    fig = plt.figure(figsize=(12.68, 8.00), facecolor="#FFFFFF")

    # Panel letters (Nature bold lowercase)
    letter_kw = dict(fontsize=14.2, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.010, 0.985, "a", **letter_kw)
    fig.text(0.010, 0.472, "b", **letter_kw)
    fig.text(0.502, 0.985, "c", **letter_kw)
    fig.text(0.658, 0.985, "d", **letter_kw)
    fig.text(0.502, 0.472, "e", **letter_kw)
    fig.text(0.010, 0.228, "f", **letter_kw)
    fig.text(0.502, 0.228, "g", **letter_kw)

    # Panel a: 3 sub-columns (s, d, p wave)
    cols = [
        ("s", "s 波", 0.025),
        ("d", "d 波", 0.188),
        ("p", "p 波", 0.350),
    ]
    for mode, label, x0 in cols:
        fig.text(x0 + 0.072, 0.962, label, fontsize=11.6, ha="center", va="top", color="#111111")
        ax_top = fig.add_axes([x0, 0.722, 0.145, 0.205])
        _draw_paraboloid_pair(ax_top, mode, theme)
        ax_bot = fig.add_axes([x0 - 0.006, 0.518, 0.156, 0.188])
        _draw_mini_lattice(ax_bot, mode, theme)

    # Panel c: tall 3D Fermi surface
    ax_c = fig.add_axes([0.502, 0.525, 0.148, 0.440])
    _draw_panel_c(ax_c, theme)

    # Panel d: two perspective spin-texture L-plane pairs + colorbar
    ax_d1 = fig.add_axes([0.652, 0.530, 0.145, 0.438])
    _draw_spin_plane_pair(ax_d1, "left", theme)
    ax_d2 = fig.add_axes([0.790, 0.530, 0.145, 0.438])
    _draw_spin_plane_pair(ax_d2, "right", theme)

    # Colorbar for d (label above value, exact Nature layout)
    cax_d = fig.add_axes([0.949, 0.678, 0.014, 0.175])
    grad_d = np.linspace(0.3, -0.3, 256).reshape(-1, 1)
    cax_d.imshow(grad_d, aspect="auto", cmap=theme["cmap"], extent=[0, 1, -0.3, 0.3], origin="upper")
    cax_d.set_xticks([])
    cax_d.set_yticks([])
    for sp in cax_d.spines.values():
        sp.set_visible(False)
    fig.text(0.956, 0.892, r"$\langle S_y \rangle$", fontsize=10.4, ha="center", va="bottom", color="#111111")
    fig.text(0.956, 0.858, "0.3", fontsize=9.6, ha="center", va="bottom", color="#111111")
    fig.text(0.956, 0.671, "−0.3", fontsize=9.6, ha="center", va="top", color="#111111")

    # Panel b: Spiral p wave supercell
    fig.text(0.056, 0.456, "螺旋态：p 波", fontsize=11.0, ha="left", va="top", color="#111111")
    ax_b_tri = fig.add_axes([0.004, 0.285, 0.068, 0.095])
    _draw_rgb_triad(ax_b_tri, show_c=True)
    ax_b = fig.add_axes([0.054, 0.278, 0.422, 0.165])
    _draw_panel_b(ax_b, theme)

    # Panel f: Conical ferromagnet supercell
    fig.text(0.056, 0.208, "圆锥态：铁磁序", fontsize=11.0, ha="left", va="top", color="#111111")
    ax_f_tri = fig.add_axes([0.004, 0.052, 0.068, 0.095])
    _draw_rgb_triad(ax_f_tri, show_c=False)
    ax_f = fig.add_axes([0.054, 0.044, 0.422, 0.155])
    _draw_panel_f(ax_f, theme)

    # Panel e: Spiral p-wave bands (SOC on / SOC off)
    ax_e1 = fig.add_axes([0.562, 0.276, 0.162, 0.168])
    _draw_band_panel_e(ax_e1, True, theme)
    _style_band_ax(ax_e1, show_ylabel=True, show_xticks=False, title="耦合开启")

    ax_e2 = fig.add_axes([0.752, 0.276, 0.162, 0.168])
    _draw_band_panel_e(ax_e2, False, theme)
    _style_band_ax(ax_e2, show_ylabel=False, show_xticks=False, title="耦合关闭")

    # Panel g: Conical ferromagnet bands (SOC on / SOC off)
    ax_g1 = fig.add_axes([0.562, 0.058, 0.162, 0.168])
    _draw_band_panel_g(ax_g1, True, theme)
    _style_band_ax(ax_g1, show_ylabel=True, show_xticks=True)

    ax_g2 = fig.add_axes([0.752, 0.058, 0.162, 0.168])
    _draw_band_panel_g(ax_g2, False, theme)
    _style_band_ax(ax_g2, show_ylabel=False, show_xticks=True)

    # Colorbar for e & g
    cax_eg = fig.add_axes([0.946, 0.160, 0.014, 0.165])
    grad_eg = np.linspace(0.05, -0.05, 256).reshape(-1, 1)
    cax_eg.imshow(grad_eg, aspect="auto", cmap=theme["cmap"], extent=[0, 1, -0.05, 0.05], origin="upper")
    cax_eg.set_xticks([])
    cax_eg.set_yticks([])
    for sp in cax_eg.spines.values():
        sp.set_visible(False)
    fig.text(0.953, 0.365, r"$\langle S_y \rangle$", fontsize=10.4, ha="center", va="bottom", color="#111111")
    fig.text(0.953, 0.330, "0.05", fontsize=9.5, ha="center", va="bottom", color="#111111")
    fig.text(0.953, 0.153, "−0.05", fontsize=9.5, ha="center", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
