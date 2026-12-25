import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource
from mpl_toolkits.mplot3d import proj3d
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_surface_colormap():
    """Return colormap and shading mode honoring NMA recolor hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env), True
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            cols = list(pal[:4])
        elif len(pal) >= 2:
            cols = list(pal)
        else:
            cols = ["#264653", "#2A9D8F", "#E9C46A", "#E76F51"]
        return LinearSegmentedColormap.from_list("nma_eggbox", cols, N=256), True

    # Default luminous amber-orange gradient sampled from reference
    orange_stops = [
        (0.00, "#E57100"),
        (0.24, "#F58400"),
        (0.52, "#FF9501"),
        (0.82, "#FFA204"),
        (1.00, "#FFB51B"),
    ]
    return LinearSegmentedColormap.from_list("ref_eggbox_orange", orange_stops, N=256), False


def _compute_shaded_rgb(X, Y, Z, cmap, is_recolor):
    """Compute smooth vertex-normal shaded RGBA matching the reference lighting."""
    z_min, z_max = float(Z.min()), float(Z.max())
    z_norm = (Z - z_min) / max(z_max - z_min, 1e-12)

    dx = float(X[0, 1] - X[0, 0])
    dy = float(Y[1, 0] - Y[0, 0])
    dzdy, dzdx = np.gradient(Z, dy, dx)

    # Light source matching soft overhead front-left illumination
    ls = LightSource(azdeg=308, altdeg=56)

    if is_recolor:
        # Map height directly through the requested colormap + soft hillshade
        base = cmap(z_norm)[..., :3]
        hill = ls.hillshade(Z, vert_exag=1.35, dx=dx, dy=dy)
        shade = 0.62 + 0.48 * hill
        rgb = np.clip(base * shade[..., None], 0.0, 1.0)
    else:
        # Rich, warm-orange shading: blend height tint + Lambertian normal shading
        # Compute surface normals explicitly to avoid muddy/dark shadows
        nx, ny, nz = -dzdx, -dzdy, np.ones_like(Z)
        nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

        # Primary light from upper-left-front, secondary soft fill from top-right
        l1 = np.array([-0.38, -0.45, 0.81], dtype=float)
        l1 /= np.linalg.norm(l1)
        l2 = np.array([0.45, 0.35, 0.82], dtype=float)
        l2 /= np.linalg.norm(l2)

        diff1 = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)
        diff2 = np.clip(nx * l2[0] + ny * l2[1] + nz * l2[2], 0.0, 1.0)

        # Gentle specular glint on crest tops
        view = np.array([0.44, -0.78, 0.44], dtype=float)
        view /= np.linalg.norm(view)
        half = l1 + view
        half /= np.linalg.norm(half)
        spec = np.clip(nx * half[0] + ny * half[1] + nz * half[2], 0.0, 1.0) ** 10

        # Combine height tone with directional illumination
        tone = np.clip(0.42 * z_norm + 0.42 * diff1 + 0.16 * diff2 + 0.10 * spec, 0.0, 1.0)
        rgb = cmap(tone)[..., :3].copy()

        # Very gentle warm darkening only in deepest crevices
        ao = 0.94 + 0.06 * np.clip(0.65 * z_norm + 0.35 * nz, 0.0, 1.0)
        rgb = np.clip(rgb * ao[..., None], 0.0, 1.0)

    rgba = np.ones((Z.shape[0], Z.shape[1], 4), dtype=float)
    rgba[..., :3] = rgb
    return rgba


def _proj_to_fig(ax3d, fig, x, y, z):
    """Project a 3D data point (x, y, z) to 2D figure-normalized coordinates."""
    x2, y2, _ = proj3d.proj_transform(x, y, z, ax3d.get_proj())
    disp = ax3d.transData.transform((x2, y2))
    fx, fy = fig.transFigure.inverted().transform(disp)
    return float(fx), float(fy)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Match reference aspect ratio 727 x 649 (ar = 1.120)
    fig = plt.figure(figsize=(6.40, 5.71), dpi=240, facecolor="#FFFFFF")

    # Fill canvas with the 3D surface axes strictly inside [0, 1] for exact 1.120 aspect ratio
    ax = fig.add_axes([0.00, 0.01, 1.00, 0.88], projection="3d", facecolor="none")
    ax.set_axis_off()
    ax.grid(False)
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = False
        pane.set_edgecolor("none")

    # Periodic additive egg-box interface: z = -H * (cos(2*pi*x/S) + cos(2*pi*y/S))
    # Domain [-S, S] x [-S, S] yields 4 peaks at (+/-0.5S, +/-0.5S) with z = +2H
    # and 4 corners + center + edge midpoints at z = -2H => total peak-to-trough = 4H.
    S = 1.0
    H = 0.25
    n_grid = 210
    xs = np.linspace(-1.0 * S, 1.0 * S, n_grid)
    ys = np.linspace(-1.0 * S, 1.0 * S, n_grid)
    X, Y = np.meshgrid(xs, ys)
    Z = -H * (np.cos(2.0 * np.pi * X / S) + np.cos(2.0 * np.pi * Y / S))

    cmap, is_recolor = _build_surface_colormap()
    face_rgba = _compute_shaded_rgb(X, Y, Z, cmap, is_recolor)

    ax.plot_surface(
        X, Y, Z,
        facecolors=face_rgba,
        rstride=1,
        cstride=1,
        linewidth=0,
        antialiased=False,
        shade=False,
    )

    ax.set_xlim(-1.02 * S, 1.02 * S)
    ax.set_ylim(-1.02 * S, 1.02 * S)
    ax.set_zlim(-2.15 * H, 2.15 * H)
    ax.set_box_aspect((1.0, 1.0, 0.43))
    ax.view_init(elev=36.5, azim=-64)
    ax.set_proj_type("persp", focal_length=1.40)
    ax.dist = 6.95

    # Force layout draw so projection matrix is finalized
    fig.canvas.draw()

    # Exact projected key points
    p_back_left = _proj_to_fig(ax, fig, -0.5 * S, 0.5 * S, 2.0 * H)
    p_back_right = _proj_to_fig(ax, fig, 0.5 * S, 0.5 * S, 2.0 * H)
    p_front_right = _proj_to_fig(ax, fig, 0.5 * S, -0.5 * S, 2.0 * H)
    p_bot_corner = _proj_to_fig(ax, fig, 1.0 * S, -1.0 * S, -2.0 * H)

    # 2D overlay axes for razor-sharp geometric annotations & labels
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="none")
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.set_axis_off()

    # Panel tag (top-left)
    ov.text(
        0.048, 0.936, "c",
        fontsize=22, fontweight="bold", color="#000000",
        ha="left", va="top", family="DejaVu Sans",
    )

    # Title (top-center) — well separated above peak-separation annotation
    ov.text(
        0.545, 0.902, "蛋盒波浪界面",
        fontsize=15.5, fontweight="normal", color="#000000",
        ha="center", va="center",
    )

    # --- Annotation 1: Peak separation (S) between the two back-row peaks ---
    dash_kw = dict(
        color="#111111", linestyle=(0, (3.6, 2.6)), linewidth=1.30,
        solid_capstyle="butt", clip_on=False, zorder=10,
    )
    x_bl, y_bl = p_back_left
    x_br, y_br = p_back_right

    # Vertical dashed guide lines anchored on back-row peaks, rising above the arrow
    arrow_y_bl = y_bl + 0.056
    arrow_y_br = y_br + 0.056
    ov.plot([x_bl, x_bl], [y_bl - 0.055, arrow_y_bl + 0.032], **dash_kw)
    ov.plot([x_br, x_br], [y_br - 0.055, arrow_y_br + 0.032], **dash_kw)

    ov.annotate(
        "",
        xy=(x_br, arrow_y_br),
        xytext=(x_bl, arrow_y_bl),
        arrowprops=dict(
            arrowstyle="<|-|>",
            color="#111111",
            lw=1.35,
            mutation_scale=11,
            shrinkA=0.5,
            shrinkB=0.5,
        ),
    )

    mid_x = 0.5 * (x_bl + x_br)
    mid_y = 0.5 * (arrow_y_bl + arrow_y_br)
    ov.text(
        mid_x + 0.045, mid_y + 0.034,
        "峰间距 ($S$)",
        fontsize=14.2, color="#000000",
        ha="center", va="bottom",
    )

    # --- Annotation 2: Vertical total amplitude 4H (front-right peak to bottom corner) ---
    x_fr, y_fr = p_front_right
    x_bc, y_bc = p_bot_corner
    arrow_x = x_fr + 0.008

    # Horizontal dashed guide lines aligned exactly to front-right peak and bottom corner tip
    ov.plot([arrow_x - 0.095, arrow_x + 0.062], [y_fr, y_fr], **dash_kw)
    ov.plot([arrow_x - 0.056, x_bc + 0.004], [y_bc, y_bc], **dash_kw)

    ov.annotate(
        "",
        xy=(arrow_x, y_fr),
        xytext=(arrow_x, y_bc),
        arrowprops=dict(
            arrowstyle="<|-|>",
            color="#111111",
            lw=1.35,
            mutation_scale=11,
            shrinkA=0.5,
            shrinkB=0.5,
        ),
    )

    # Label "4H" to the left of the vertical arrow
    ov.text(
        arrow_x - 0.022, 0.5 * (y_fr + y_bc) - 0.020,
        "$4H$",
        fontsize=14.5, color="#000000",
        ha="right", va="center",
    )

    # Label "峰高 (H)" to the right of the lower portion of the arrow
    ov.text(
        arrow_x + 0.020, y_bc + 0.088,
        "峰高 ($H$)",
        fontsize=14.2, color="#000000",
        ha="left", va="center",
    )

    # Fixed exact canvas save (preserves 1.120 reference aspect ratio & exact overlay coordinates)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
