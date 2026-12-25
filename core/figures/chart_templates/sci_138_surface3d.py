"""1:1 replicated template d00138: Three 3D dispersion surface pairs (s / d / p symmetry modes).

Default colors reproduce the original Nature figure (deep violet/magenta vs deep teal/electric cyan).
Honors NMA_FIG_CMAP, NMA_FIG_PALETTE, and NMA_FIG_CUSTOM_COLORS for real-time theme recoloring.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# Publication typography & math rendering setup
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.asarray(mcolors.to_rgb(hx), dtype=np.float64)


def _shade_ramp(
    dark: str,
    mid: str,
    bright: str,
    rim: str,
    tag: str,
) -> tuple[mcolors.LinearSegmentedColormap, mcolors.LinearSegmentedColormap]:
    """Return (outer_cmap, inner_cmap) smooth lighting ramps."""
    outer = mcolors.LinearSegmentedColormap.from_list(f"outer_{tag}", [dark, mid, bright], N=256)
    inner = mcolors.LinearSegmentedColormap.from_list(f"inner_{tag}", [rim, mid, bright], N=256)
    return outer, inner


def _resolve_surface_cmaps() -> tuple[
    tuple[mcolors.Colormap, mcolors.Colormap],
    tuple[mcolors.Colormap, mcolors.Colormap],
]:
    """Resolve shaded colormaps for Shell A (outer/left) and Shell B (inner/right)."""
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()

    if cmap_env:
        base = plt.get_cmap(cmap_env)
        c1_d, c1_m, c1_b = [mcolors.to_hex(base(v)) for v in (0.04, 0.22, 0.44)]
        c2_d, c2_m, c2_b = [mcolors.to_hex(base(v)) for v in (0.56, 0.76, 0.96)]
        return (
            _shade_ramp(c1_d, c1_m, c1_b, c1_m, f"{cmap_env}_a"),
            _shade_ramp(c2_d, c2_m, c2_b, c2_m, f"{cmap_env}_b"),
        )

    if pal_env or custom_env:
        pal = get_palette("auto")
        c1 = _hex_to_rgb(pal[0])
        c2 = _hex_to_rgb(pal[1] if len(pal) > 1 else pal[0])

        def _tint(rgb: np.ndarray, factor: float) -> str:
            out = rgb * factor if factor < 1.0 else rgb + (1.0 - rgb) * (factor - 1.0)
            return mcolors.to_hex(np.clip(out, 0.0, 1.0))

        return (
            _shade_ramp(_tint(c1, 0.56), _tint(c1, 0.92), _tint(c1, 1.38), _tint(c1, 1.12), "pal_a"),
            _shade_ramp(_tint(c2, 0.56), _tint(c2, 0.92), _tint(c2, 1.38), _tint(c2, 1.12), "pal_b"),
        )

    # Exact Nature figure violet-magenta and deep-teal-electric-cyan ramps
    s1 = (
        mcolors.LinearSegmentedColormap.from_list(
            "orig_mag_outer",
            ["#4A016C", "#6E0384", "#9104AA", "#B606CC"],
            N=256,
        ),
        mcolors.LinearSegmentedColormap.from_list(
            "orig_mag_inner",
            ["#A80268", "#C805A6", "#DF0CE6", "#EC1DF0"],
            N=256,
        ),
    )
    s2 = (
        mcolors.LinearSegmentedColormap.from_list(
            "orig_cya_outer",
            ["#034466", "#046A92", "#0584AC", "#05A6C6"],
            N=256,
        ),
        mcolors.LinearSegmentedColormap.from_list(
            "orig_cya_inner",
            ["#037B9E", "#04AEC8", "#03DCE4", "#1BF2F7"],
            N=256,
        ),
    )
    return s1, s2


def _camera_basis(azim_deg: float = -66.0, elev_deg: float = 21.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Orthographic camera basis (screen_right, screen_up, view_toward_camera)."""
    az = np.deg2rad(azim_deg)
    el = np.deg2rad(elev_deg)
    u = np.array([-np.sin(az), np.cos(az), 0.0])
    w = np.array([-np.sin(el) * np.cos(az), -np.sin(el) * np.sin(az), np.cos(el)])
    v = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    return u, w, v


def _build_shell_quads(
    X: np.ndarray,
    Y: np.ndarray,
    Z: np.ndarray,
    outer_cmap: mcolors.Colormap,
    inner_cmap: mcolors.Colormap,
    u: np.ndarray,
    w: np.ndarray,
    v: np.ndarray,
    light_dir: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Convert regular parametric surface (nr, nt) to projected 2D quads, depths, RGBA colors, and centers."""
    pts = np.stack([X, Y, Z], axis=-1)
    p00 = pts[:-1, :-1]
    p10 = pts[1:, :-1]
    p11 = pts[1:, 1:]
    p01 = pts[:-1, 1:]
    quads3d = np.stack([p00, p10, p11, p01], axis=2).reshape(-1, 4, 3)

    e1 = p10 - p00
    e2 = p01 - p00
    normals = np.cross(e2, e1)
    center_xy = np.mean(pts[:, :-1, :2], axis=1, keepdims=True)
    mid_pts = 0.25 * (p00 + p10 + p11 + p01)
    radial = np.concatenate([mid_pts[..., :2] - center_xy[:-1], np.zeros((*mid_pts.shape[:2], 1))], axis=-1)
    sign = np.where(np.sum(normals * radial, axis=-1, keepdims=True) >= 0.0, 1.0, -1.0)
    normals = normals * sign
    normals = (normals / (np.linalg.norm(normals, axis=-1, keepdims=True) + 1e-12)).reshape(-1, 3)

    centers = mid_pts.reshape(-1, 3)
    depths = centers @ v

    facing_out = (normals @ v) >= 0.0
    n_cam = np.where(facing_out[:, None], normals, -normals)

    lambert = np.clip(n_cam @ light_dir, 0.0, 1.0)
    z_norm = np.clip(centers[:, 2], 0.0, 1.0)
    # Brighter left inner wall, slightly deeper crimson/teal on right inner wall (matches Nature figure)
    left_boost = np.clip((-centers @ u) * 0.50 + 0.50, 0.0, 1.0)

    shade_out = np.clip(0.14 + 0.46 * lambert + 0.28 * z_norm + 0.12 * left_boost, 0.0, 1.0)
    shade_in = np.clip(0.16 + 0.36 * lambert + 0.14 * z_norm + 0.44 * left_boost, 0.0, 1.0)

    colors = np.where(facing_out[:, None], outer_cmap(shade_out), inner_cmap(shade_in))
    polys2d = np.stack([quads3d @ u, quads3d @ w], axis=-1)
    return polys2d, depths, colors, centers


def _build_depth_buffer(
    polys2d: np.ndarray,
    depths: np.ndarray,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    grid: int = 240,
) -> np.ndarray:
    """Fast rasterized bounding-box z-buffer to perform exact hidden-line removal on curves."""
    zbuf = np.full((grid, grid), -1e9, dtype=np.float32)
    x0, x1 = xlim
    y0, y1 = ylim
    sx = (grid - 1) / (x1 - x0)
    sy = (grid - 1) / (y1 - y0)

    px = np.clip(np.round((polys2d[..., 0] - x0) * sx).astype(np.int32), 0, grid - 1)
    py = np.clip(np.round((polys2d[..., 1] - y0) * sy).astype(np.int32), 0, grid - 1)
    cx = px.mean(axis=1).astype(np.int32)
    cy = py.mean(axis=1).astype(np.int32)

    # Splat quad centers + vertex corners into z-buffer for robust occlusion masking
    np.maximum.at(zbuf, (cy, cx), depths.astype(np.float32))
    for k in range(4):
        np.maximum.at(zbuf, (py[:, k], px[:, k]), depths.astype(np.float32))
    return zbuf


def _draw_visible_curve(
    ax: plt.Axes,
    pts3d: np.ndarray,
    u: np.ndarray,
    w: np.ndarray,
    v: np.ndarray,
    zbuf: np.ndarray,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    color: str = "#1C1424",
    lw: float = 0.60,
    alpha: float = 0.85,
    tol: float = 0.045,
    zorder: float = 3.5,
) -> None:
    """Draw only the camera-visible segments of a 3D curve using the surface depth buffer."""
    grid = zbuf.shape[0]
    cx = pts3d @ u
    cy = pts3d @ w
    cd = pts3d @ v

    x0, x1 = xlim
    y0, y1 = ylim
    ix = np.clip(np.round((cx - x0) / (x1 - x0) * (grid - 1)).astype(np.int32), 0, grid - 1)
    iy = np.clip(np.round((cy - y0) / (y1 - y0) * (grid - 1)).astype(np.int32), 0, grid - 1)

    # Sample local 3x3 max depth to stay immune to sparse center splats
    local_max = np.full_like(cd, -1e9)
    for dy in (-1, 0, 1):
        jy = np.clip(iy + dy, 0, grid - 1)
        for dx in (-1, 0, 1):
            jx = np.clip(ix + dx, 0, grid - 1)
            local_max = np.maximum(local_max, zbuf[jy, jx])

    vis = cd >= (local_max - tol)
    seg_vis = vis[:-1] & vis[1:]
    if not np.any(seg_vis):
        return
    segs = np.stack([np.column_stack([cx[:-1], cy[:-1]]), np.column_stack([cx[1:], cy[1:]])], axis=1)
    lc = LineCollection(segs[seg_vis], colors=color, linewidths=lw, alpha=alpha, zorder=zorder)
    ax.add_collection(lc)


def _draw_surface_pair(
    ax: plt.Axes,
    mode: str,
    s1_cmaps: tuple[mcolors.Colormap, mcolors.Colormap],
    s2_cmaps: tuple[mcolors.Colormap, mcolors.Colormap],
    u: np.ndarray,
    w: np.ndarray,
    v: np.ndarray,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
) -> None:
    """Render one pair of 3D dispersion shells with true depth sorting and clean hidden-line seams."""
    nr, nt = 68, 196
    e_vals = np.linspace(0.006, 1.0, nr)
    th_vals = np.linspace(0.0, 2.0 * np.pi, nt)
    EE, TT = np.meshgrid(e_vals, th_vals, indexing="ij")

    if mode == "s":
        r1 = 0.96 * np.sqrt(EE)
        z1 = EE * 1.00
        x1, y1 = r1 * np.cos(TT), r1 * np.sin(TT)

        r2 = 0.67 * np.sqrt(EE)
        z2 = 0.24 + 0.76 * EE
        x2, y2 = r2 * np.cos(TT), r2 * np.sin(TT)
    elif mode == "d":
        eps = 0.27
        r1 = 0.89 * np.sqrt(EE) * (1.0 - eps * np.cos(2.0 * TT))
        r2 = 0.89 * np.sqrt(EE) * (1.0 + eps * np.cos(2.0 * TT))
        x1, y1, z1 = r1 * np.cos(TT), r1 * np.sin(TT), EE
        x2, y2, z2 = r2 * np.cos(TT), r2 * np.sin(TT), EE
    else:
        shift = 0.27
        r = 0.67 * np.sqrt(EE)
        x1, y1, z1 = r * np.cos(TT) - shift, r * np.sin(TT), EE
        x2, y2, z2 = r * np.cos(TT) + shift, r * np.sin(TT), EE

    light_raw = -0.66 * u + 0.44 * w + 0.60 * v
    light_dir = light_raw / np.linalg.norm(light_raw)

    p1, d1, c1, _ = _build_shell_quads(x1, y1, z1, s1_cmaps[0], s1_cmaps[1], u, w, v, light_dir)
    p2, d2, c2, _ = _build_shell_quads(x2, y2, z2, s2_cmaps[0], s2_cmaps[1], u, w, v, light_dir)

    all_polys = np.concatenate([p1, p2], axis=0)
    all_depths = np.concatenate([d1, d2], axis=0)
    all_colors = np.concatenate([c1, c2], axis=0)

    order = np.argsort(all_depths)
    coll = PolyCollection(
        all_polys[order],
        facecolors=all_colors[order],
        edgecolors=all_colors[order],
        linewidths=0.35,
        antialiaseds=True,
        zorder=2,
    )
    ax.add_collection(coll)

    # Exact depth buffer for clean occlusion-aware rim & intersection curves
    zbuf = _build_depth_buffer(all_polys, all_depths, xlim, ylim, grid=240)

    rim1 = np.stack([x1[-1], y1[-1], z1[-1]], axis=-1)
    rim2 = np.stack([x2[-1], y2[-1], z2[-1]], axis=-1)
    for rim in (rim1, rim2):
        _draw_visible_curve(ax, rim, u, w, v, zbuf, xlim, ylim, color="#1C1424", lw=0.62, alpha=0.88, tol=0.055)

    if mode == "d":
        seam_angles = [np.pi / 4.0, 3.0 * np.pi / 4.0, 5.0 * np.pi / 4.0, 7.0 * np.pi / 4.0]
        ee_line = np.linspace(0.01, 1.0, 90)
        rr_line = 0.89 * np.sqrt(ee_line)
        for ang in seam_angles:
            pts = np.stack([rr_line * np.cos(ang), rr_line * np.sin(ang), ee_line], axis=-1)
            _draw_visible_curve(ax, pts, u, w, v, zbuf, xlim, ylim, color="#1C1424", lw=0.52, alpha=0.80, tol=0.048)
    elif mode == "p":
        ee_min = (0.27 / 0.67) ** 2
        ee_line = np.linspace(ee_min, 1.0, 90)
        yy_line = np.sqrt(np.maximum((0.67 * np.sqrt(ee_line)) ** 2 - 0.27 ** 2, 0.0))
        for sgn in (-1.0, 1.0):
            pts = np.stack([np.zeros_like(ee_line), sgn * yy_line, ee_line], axis=-1)
            _draw_visible_curve(ax, pts, u, w, v, zbuf, xlim, ylim, color="#1C1424", lw=0.52, alpha=0.80, tol=0.048)


def _draw_triad(ax: plt.Axes, u: np.ndarray, w: np.ndarray) -> None:
    """Draw clean black (E, k_x, k_y) coordinate arrow triad with zero label overlap."""
    origin_3d = np.array([-0.82, -0.78, -0.10])
    ox = float(origin_3d @ u)
    oy = float(origin_3d @ w)

    vec_x = np.array([1.22, 0.0, 0.0])
    vec_y = np.array([0.0, 0.92, 0.0])
    vec_z = np.array([0.0, 0.0, 0.62])

    for vec in (vec_x, vec_y, vec_z):
        ex = ox + float(vec @ u)
        ey = oy + float(vec @ w)
        ax.annotate(
            "",
            xy=(ex, ey),
            xytext=(ox, oy),
            arrowprops=dict(
                arrowstyle="-|>",
                color="#0F172A",
                lw=1.35,
                mutation_scale=11.0,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=5,
        )

    # k_x at tip of horizontal arrow
    ax.text(
        ox + float(vec_x @ u) + 0.05,
        oy + float(vec_x @ w) - 0.01,
        "$k_x$",
        fontsize=12.2,
        color="#0F172A",
        ha="left",
        va="center",
        zorder=6,
    )
    # k_y cleanly centered inside the wedge between k_y arrow and k_x arrow (zero line overlap!)
    ax.text(
        ox + 0.56 * float(vec_y @ u) + 0.06,
        oy + 0.56 * float(vec_y @ w) - 0.01,
        "$k_y$",
        fontsize=12.2,
        color="#0F172A",
        ha="left",
        va="top",
        zorder=6,
    )
    # E neatly above the vertical arrow tip
    ax.text(
        ox + float(vec_z @ u) - 0.02,
        oy + float(vec_z @ w) + 0.06,
        "$E$",
        fontsize=12.2,
        color="#0F172A",
        ha="center",
        va="bottom",
        zorder=6,
    )


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00138.png")
    s1_cmaps, s2_cmaps = _resolve_surface_cmaps()
    u, w, v = _camera_basis(azim_deg=-66.0, elev_deg=21.0)

    # Exact aspect ratio of original image: 795 x 306 (ar = 2.598)
    fig = plt.figure(figsize=(8.6, 3.31), facecolor="#FFFFFF")
    fig.add_axes([0.0, 0.0, 1.0, 1.0]).set_axis_off()

    # Global panel label 'a' matching bold top-left Nature style
    fig.text(0.036, 0.865, "a", fontsize=19, fontweight="bold", color="#0A0A0A", va="center", ha="left")

    xlim = (-1.30, 1.24)
    ylim = (-0.82, 1.48)

    panels = [
        ("s", "s 型对称模态", [0.055, 0.04, 0.285, 0.78]),
        ("d", "d 型对称模态", [0.365, 0.04, 0.285, 0.78]),
        ("p", "p 型对称模态", [0.675, 0.04, 0.285, 0.78]),
    ]

    for mode, title, rect in panels:
        ax = fig.add_axes(rect, facecolor="#FFFFFF")
        ax.set_aspect("equal", adjustable="box")
        _draw_surface_pair(ax, mode, s1_cmaps, s2_cmaps, u, w, v, xlim, ylim)
        _draw_triad(ax, u, w)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_axis_off()

        # Centered concise Chinese title with crisp whitespace above top rim
        ax.text(
            0.50,
            0.96,
            title,
            transform=ax.transAxes,
            fontsize=11.5,
            fontweight="normal",
            color="#111827",
            ha="center",
            va="bottom",
        )

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
