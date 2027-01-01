import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return default reference bathymetry-to-alpine cmap or theme-recolored cmap."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap), True
    if env_pal or env_custom:
        cols = get_palette("auto")
        if len(cols) >= 3:
            return LinearSegmentedColormap.from_list("nma_recolor", cols[:6], N=256), True
    # Exact color stops matched to the vibrant reference bathymetry-to-alpine terrain
    stops = [
        (0.00, "#050642"),
        (0.08, "#0C1D8E"),
        (0.17, "#163B8A"),
        (0.28, "#225E82"),
        (0.39, "#2D778B"),
        (0.50, "#43949B"),
        (0.59, "#5CB0A1"),
        (0.67, "#76B484"),
        (0.73, "#548A3B"),
        (0.79, "#88A054"),
        (0.85, "#C4C687"),
        (0.92, "#C9A183"),
        (0.97, "#E3CEBF"),
        (1.00, "#F3EAE4"),
    ]
    return LinearSegmentedColormap.from_list("prop_space_terrain", stops, N=512), False


def _get_arrow_color(is_recolor):
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        cols = get_palette("auto")
        if cols:
            return cols[0]
    if is_recolor:
        cmap, _ = _build_colormap()
        return cmap(0.45)
    return "#A5BCE2"


def _fbm_noise(u, v, seed=42):
    rng = np.random.default_rng(seed)
    n = np.zeros_like(u, dtype=float)
    freqs = [2.6, 4.8, 7.6, 11.5, 16.8]
    amps = [0.115, 0.088, 0.062, 0.042, 0.025]
    for freq, amp in zip(freqs, amps):
        for _ in range(4):
            ang = rng.uniform(0, np.pi)
            phase = rng.uniform(0, 2 * np.pi)
            k = freq * (np.cos(ang) * u + np.sin(ang) * v) + phase
            n += (amp / 4.0) * np.sin(k)
    # Sharp rocky crag jitter for crisp faceted texture
    n += rng.normal(0.0, 0.028, size=u.shape)
    return n


def _terrain_height(u, v):
    # Broad rising ramp toward (+u, +v) sweeping continuously up to the right-most summit horn
    ramp_u = np.clip((u + 0.25) / 1.25, 0.0, 1.0)
    ramp_v = np.clip((v + 1.0) / 2.0, 0.0, 1.0)
    z = 0.24 + 0.42 * (ramp_u ** 2.2) * (0.28 + 0.72 * ramp_v)

    def peak(u0, v0, amp, su, sv=None, theta=0.0):
        sv = su if sv is None else sv
        du = u - u0
        dv = v - v0
        ct, st = np.cos(theta), np.sin(theta)
        ur = ct * du + st * dv
        vr = -st * du + ct * dv
        return amp * np.exp(-0.5 * ((ur / su) ** 2 + (vr / sv) ** 2))

    # 1. Deep narrow diagonal trench/valley through left-center (dark vivid indigo)
    z -= peak(-0.26, -0.02, 0.42, 0.16, 0.62, theta=-0.28)
    z -= peak(-0.22, -0.58, 0.30, 0.22, 0.26, theta=0.12)
    z -= peak(-0.52, 0.34, 0.24, 0.18, 0.25, theta=0.10)
    z -= peak(-0.08, -0.82, 0.22, 0.24, 0.22)

    # 2. Prominent back-left secondary teal peak
    z += peak(-0.74, 0.56, 0.58, 0.18, 0.22, theta=0.25)
    z += peak(-0.58, 0.42, 0.18, 0.16, 0.16, theta=-0.2)

    # 3. Foreground left rolling craggy lobes / shoulders
    z += peak(-0.66, -0.26, 0.32, 0.22, 0.20, theta=0.3)
    z += peak(-0.88, -0.52, 0.22, 0.22, 0.20)
    z += peak(-0.44, -0.56, 0.24, 0.16, 0.18)
    z += peak(-0.82, -0.18, 0.18, 0.16, 0.16)

    # 4. Central multi-bumped teal ridge/plateau (stronger relief matching reference)
    z += peak(-0.08, 0.20, 0.28, 0.18, 0.18)
    z += peak(0.14, 0.32, 0.26, 0.18, 0.18, theta=-0.35)
    z += peak(0.08, -0.14, 0.28, 0.18, 0.18, theta=0.2)
    z += peak(0.28, -0.42, 0.22, 0.20, 0.18)
    z += peak(0.18, -0.68, 0.16, 0.18, 0.16)

    # 5. Lower-right front gently dipping edge
    z -= peak(0.68, -0.84, 0.16, 0.30, 0.25)

    # 6. Right-side soaring alpine massif (olive -> khaki -> rosy tan -> ivory horn)
    z += peak(0.42, -0.02, 0.34, 0.18, 0.18, theta=0.15)
    z += peak(0.56, 0.44, 0.56, 0.22, 0.20, theta=-0.28)
    z += peak(0.48, 0.62, 0.36, 0.16, 0.16)
    z += peak(0.72, 0.66, 0.48, 0.22, 0.20, theta=0.2)
    z += peak(0.84, 0.40, 0.28, 0.20, 0.22, theta=-0.15)
    # Sharp extreme upper-right corner crest soaring HIGHER than twin peak
    z += peak(1.04, 1.02, 0.96, 0.24, 0.24, theta=0.1)
    z += peak(0.92, 0.88, 0.34, 0.16, 0.18)

    # Multi-frequency organic ridges + strong localized rocky crags
    z += _fbm_noise(u, v, seed=17)
    z += 0.085 * np.sin(6.2 * u + 2.8 * v) * np.cos(5.4 * v - 1.9 * u)
    z += 0.052 * np.abs(np.sin(8.5 * u - 6.3 * v))

    # Normalize gently into [0, 1] with strong high-end separation
    z_min, z_max = float(z.min()), float(z.max())
    z = (z - z_min) / (z_max - z_min + 1e-12)
    z = 0.02 + 0.98 * (z ** 1.04)
    return z


def _build_tri_polys_and_colors(u, v, z, cmap, light_dir):
    ny, nx = z.shape
    verts = []
    face_z = []
    normals = []

    def add_tri(p0, p1, p2):
        e1 = p1 - p0
        e2 = p2 - p0
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n)
        if ln > 1e-12:
            n = n / ln
        if n[2] < 0:
            n = -n
        verts.append([p0, p1, p2])
        face_z.append((p0[2] + p1[2] + p2[2]) / 3.0)
        normals.append(n)

    for j in range(ny - 1):
        for i in range(nx - 1):
            p00 = np.array([u[j, i], v[j, i], z[j, i]])
            p10 = np.array([u[j, i + 1], v[j, i + 1], z[j, i + 1]])
            p01 = np.array([u[j + 1, i], v[j + 1, i], z[j + 1, i]])
            p11 = np.array([u[j + 1, i + 1], v[j + 1, i + 1], z[j + 1, i + 1]])
            # Alternate diagonal slightly for more natural crystalline triangulation
            if (i + j) % 2 == 0:
                add_tri(p00, p10, p11)
                add_tri(p00, p11, p01)
            else:
                add_tri(p00, p10, p01)
                add_tri(p10, p11, p01)

    face_z = np.asarray(face_z)
    normals = np.asarray(normals)

    # Slight contrast stretch for rich colormap utilization
    zn = np.clip((face_z - face_z.min()) / (face_z.max() - face_z.min() + 1e-12), 0.0, 1.0)
    base_rgba = cmap(zn)
    base_rgb = base_rgba[:, :3].copy()

    # Flat-facet Lambertian shading: luminous ambient so teal/greens stay vivid like reference
    ld = np.asarray(light_dir, dtype=float)
    ld = ld / np.linalg.norm(ld)
    ndotl = np.clip(normals @ ld, 0.0, 1.0)
    shade = 0.66 + 0.52 * ndotl
    trough_ao = 0.80 + 0.20 * np.clip(zn / 0.22, 0.0, 1.0)
    shade = shade * trough_ao

    # Keep highest crests bright warm ivory
    rgb = np.clip(base_rgb * shade[:, None], 0.0, 1.0)
    rgba = np.concatenate([rgb, np.ones((len(rgb), 1))], axis=1)
    return verts, rgba


def _draw_gradient_arrow(fig, color_hex):
    """Draw the soft vertical fade-in downward arrow beneath the terrain."""
    ax_a = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")

    cx = 0.50
    y_top = 0.238
    y_head_top = 0.140
    y_tip = 0.072
    shaft_hw = 0.0175
    head_hw = 0.043

    # Build smooth RGBA vertical gradient image clipped to arrow polygon
    h, w = 240, 120
    rgba_img = np.zeros((h, w, 4), dtype=float)
    rgb = matplotlib.colors.to_rgb(color_hex)
    # y goes from y_tip (row h-1) to y_top (row 0)
    ys = np.linspace(y_top, y_tip, h)
    # Alpha ramps smoothly from 0 at y_top to 1.0 at y_tip (with quick fill by head)
    t = np.clip((y_top - ys) / (y_top - y_tip), 0.0, 1.0)
    alpha = np.clip(t ** 1.15 * 1.02, 0.0, 0.96)
    # Very slight darkening toward the bottom tip
    tint = 1.06 - 0.10 * t
    for c in range(3):
        rgba_img[:, :, c] = np.clip(rgb[c] * tint[:, None], 0.0, 1.0)
    rgba_img[:, :, 3] = alpha[:, None]

    # Arrow polygon clip path
    poly_pts = np.array([
        [cx - shaft_hw, y_top],
        [cx + shaft_hw, y_top],
        [cx + shaft_hw, y_head_top],
        [cx + head_hw, y_head_top],
        [cx, y_tip],
        [cx - head_hw, y_head_top],
        [cx - shaft_hw, y_head_top],
    ])
    clip_poly = Polygon(poly_pts, closed=True, transform=ax_a.transData)
    im = ax_a.imshow(
        rgba_img,
        extent=[cx - head_hw, cx + head_hw, y_tip, y_top],
        origin="upper",
        aspect="auto",
        interpolation="bilinear",
        zorder=2,
    )
    im.set_clip_path(clip_poly)


def build_figure():
    cmap, is_recolor = _build_colormap()
    arrow_color = _get_arrow_color(is_recolor)

    # Match reference 469x542 aspect ratio (0.865)
    fig = plt.figure(figsize=(4.69, 5.42), facecolor="#FFFFFF")

    # 3D axes placed tightly in the upper-middle region matching reference composition
    ax3d = fig.add_axes([-0.10, 0.26, 1.20, 0.69], projection="3d", facecolor="#FFFFFF")
    ax3d.set_axis_off()
    ax3d.patch.set_alpha(0.0)

    # Generate faceted terrain mesh (crisp medium-low poly triangles matching reference)
    n_grid = 34
    lin = np.linspace(-1.0, 1.0, n_grid)
    u, v = np.meshgrid(lin, lin)
    z = _terrain_height(u, v)

    # Directional light from upper-left-front so right-facing slopes shade richer olive/blue
    light_dir = (-0.62, -0.32, 0.72)
    verts, facecolors = _build_tri_polys_and_colors(u, v, z, cmap, light_dir)

    poly = Poly3DCollection(
        verts,
        facecolors=facecolors,
        edgecolors=facecolors,
        linewidths=0.25,
        antialiased=False,
        shade=False,
    )
    ax3d.add_collection3d(poly)

    ax3d.set_xlim(-1.05, 1.05)
    ax3d.set_ylim(-1.05, 1.05)
    ax3d.set_zlim(0.0, 1.04)
    ax3d.set_box_aspect((1.0, 1.0, 0.84))
    ax3d.view_init(elev=30, azim=-50)
    # Remove any faint pane/grid residuals
    for axis in (ax3d.xaxis, ax3d.yaxis, ax3d.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("none")
        axis._axinfo["grid"]["linewidth"] = 0

    # Title centered above the terrain
    fig.text(
        0.50,
        0.922,
        "属性空间",
        ha="center",
        va="center",
        fontsize=17.5,
        color="#111111",
        fontweight="normal",
    )

    # Downward gradient arrow below the terrain
    _draw_gradient_arrow(fig, arrow_color)

    # Full-canvas invisible white border anchor keeps saved aspect ratio locked to 469x542
    ax_anchor = fig.axes[-1]
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
