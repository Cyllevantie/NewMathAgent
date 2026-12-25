import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    stops = [
        (0.00, "#172870"),
        (0.11, "#042E73"),
        (0.24, "#084D88"),
        (0.35, "#327CA6"),
        (0.45, "#5B9CBC"),
        (0.54, "#B5D2E2"),
        (0.63, "#ECE8E5"),
        (0.73, "#DCA686"),
        (0.83, "#C46F40"),
        (0.92, "#8F341B"),
        (1.00, "#631416"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("photon_div", stops, N=512)


def _get_theme():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = _build_default_cmap()

    # Default reference arrow styles: (fill_hex, pattern_hex, edge_hex, is_patterned)
    arrow_styles = [
        ("#E99DE2", "#E99DE2", "#1B2E66", False),
        ("#F5CCF2", "#DFA3DC", "#1B2E66", True),
        ("#4BB4E6", "#4BB4E6", "#1D5288", False),
        ("#C4E9F8", "#8AD2EE", "#1D5288", True),
    ]

    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            c0, c1, c2, c3 = pal[0], pal[1], pal[2], pal[3]
            arrow_styles = [
                (c0, c0, "#1F2937", False),
                ("#FFFFFF", c1, "#1F2937", True),
                (c2, c2, "#1F2937", False),
                ("#FFFFFF", c3, "#1F2937", True),
            ]
        elif len(pal) >= 2:
            c0, c1 = pal[0], pal[1]
            arrow_styles = [
                (c0, c0, "#1F2937", False),
                ("#FFFFFF", c0, "#1F2937", True),
                (c1, c1, "#1F2937", False),
                ("#FFFFFF", c1, "#1F2937", True),
            ]

    return cmap, arrow_styles


def _make_distribution(mode_idx: int) -> np.ndarray:
    """Generate realistic 9x9 two-mode photon-number distributions P(n1, n2).

    Ordered from top (strongly bunched g^(2)=3.07) to bottom (weakly bunched g^(2)=1.50).
    All returned arrays are normalized to max = 1.0 to match the reference visual height.
    """
    rng = np.random.default_rng(202604 + mode_idx * 17)
    n = np.arange(9, dtype=float)
    n1, n2 = np.meshgrid(n, n, indexing="ij")
    s = n1 + n2

    if mode_idx == 0:
        # g^(2) = 3.07: sharp super-bunched spike at (0,0) with visible stepped shoulder
        base = 0.72 * np.exp(-0.78 * s) + 0.28 * np.exp(-1.15 * (n1 ** 1.15 + n2 ** 1.15))
        base[0, 0] *= 1.65
        base[1, 0] *= 1.38
        base[0, 1] *= 1.35
        base[1, 1] *= 1.25
        base[2, 0] *= 1.15
        base[0, 2] *= 1.12
        jitter = 1.0 + rng.uniform(-0.025, 0.025, size=base.shape)
        mat = base * jitter
        mat = np.where(s >= 5, mat * 0.22, mat)
        mat = np.where(s >= 7, mat * 0.08, mat)
        mat = np.clip(mat, 0.0, None)
        mat /= mat.max()
        return mat

    if mode_idx == 1:
        # g^(2) = 2.58: taller shoulder at (1,0)/(0,1) ~ 0.62, tight front decay
        base = 0.76 * np.exp(-0.62 * s) + 0.24 * np.exp(-0.88 * (n1 ** 1.18 + n2 ** 1.18))
        base[0, 0] *= 1.44
        base[1, 0] *= 1.28
        base[0, 1] *= 1.24
        base[1, 1] *= 1.18
        jitter = 1.0 + rng.uniform(-0.025, 0.025, size=base.shape)
        mat = base * jitter
        mat = np.where(s >= 6, mat * 0.25, mat)
        mat = np.where(s >= 8, mat * 0.08, mat)
        mat = np.clip(mat, 0.0, None)
        mat /= mat.max()
        return mat

    if mode_idx == 2:
        # g^(2) = 1.98: classic two-mode thermal distribution (near g^(2)=2)
        mu = 1.04
        comb = (s + 1.0) ** 0.70
        base = comb * (mu / (1.0 + mu)) ** s
        base[0, 0] *= 1.20
        base[1, 0] *= 1.16
        base[0, 1] *= 1.12
        base[1, 1] *= 1.04
        jitter = 1.0 + rng.uniform(-0.03, 0.03, size=base.shape)
        mat = base * jitter
        mat = np.where(s >= 7, mat * 0.30, mat)
        mat = np.clip(mat, 0.0, None)
        mat /= mat.max()
        return mat

    # mode_idx == 3: g^(2) = 1.50: broad partially coherent distribution with warm plateau at (0..1, 0..1)
    lam1, lam2 = 1.15, 1.12
    from math import factorial
    fact = np.array([factorial(int(k)) for k in range(9)], dtype=float)
    f1, f2 = np.meshgrid(fact, fact, indexing="ij")
    pois = (lam1 ** n1) * np.exp(-lam1) / f1 * (lam2 ** n2) * np.exp(-lam2) / f2
    therm = ((s + 1.0) ** 0.65) * (0.54 ** s)
    therm /= therm.sum()
    pois /= pois.sum()
    base = 0.65 * pois + 0.35 * therm
    base[0, 0] *= 1.06
    base[1, 0] *= 1.08
    base[0, 1] *= 1.04
    base[1, 1] *= 1.02
    jitter = 1.0 + rng.uniform(-0.03, 0.03, size=base.shape)
    mat = base * jitter
    mat = np.where(s >= 8, mat * 0.35, mat)
    mat = np.clip(mat, 0.0, None)
    mat /= mat.max()
    return mat


def _shade_rgb(rgba_arr: np.ndarray, factor: float) -> np.ndarray:
    out = rgba_arr.copy()
    out[..., :3] = np.clip(out[..., :3] * factor, 0.0, 1.0)
    return out


def _draw_3d_histogram(
    ax,
    data: np.ndarray,
    origin_xy: tuple[float, float],
    ux_uy: tuple[float, float],
    vx_vy: tuple[float, float],
    z_scale: float,
    cmap,
    g2_label: str,
    z_base_min: float = 0.020,
    bar_fill: float = 0.80,
    n_slices: int = 28,
):
    """Render an exact axonometric 3D bar histogram with smooth vertical colormap gradients."""
    ox, oy = origin_xy
    ux, uy = ux_uy  # step per +1 in Arm 1 (down-right on screen: ux > 0, uy < 0)
    vx, vy = vx_vy  # step per +1 in Arm 2 (down-left on screen: vx < 0, vy < 0)

    def proj(n1, n2, z):
        return (ox + n1 * ux + n2 * vx, oy + n1 * uy + n2 * vy + z * z_scale)

    margin = (1.0 - bar_fill) * 0.5
    polys = []
    facecolors = []

    # Back-to-front painter's algorithm (n1 + n2 ascending)
    order = sorted([(i, j) for i in range(9) for j in range(9)], key=lambda p: (p[0] + p[1], p[0]))

    for i, j in order:
        val = float(data[i, j])
        h = max(val, z_base_min)

        i0, i1 = i + margin, i + 1.0 - margin
        j0, j1 = j + margin, j + 1.0 - margin

        # Base corner projections
        b_back = proj(i0, j0, 0.0)
        b_right = proj(i1, j0, 0.0)
        b_front = proj(i1, j1, 0.0)
        b_left = proj(i0, j1, 0.0)

        # Determine number of vertical gradient strips proportional to height
        slices = max(2, int(np.ceil(n_slices * (h / 1.0))))
        zs = np.linspace(0.0, h, slices + 1)
        z_mids = 0.5 * (zs[:-1] + zs[1:])
        c_mids = cmap(np.clip(z_mids, 0.0, 1.0))

        # Slight shading difference: left face bright, right face shaded for crisp 3D edge
        c_left = _shade_rgb(c_mids, 1.02)
        c_right = _shade_rgb(c_mids, 0.74)

        for k in range(slices):
            z0 = zs[k]
            z1 = zs[k + 1] + (0.0025 if k < slices - 1 else 0.0)
            dz0, dz1 = z0 * z_scale, z1 * z_scale

            # Front-left face (facing +n2): b_left -> b_front
            polys.append([
                (b_left[0], b_left[1] + dz0),
                (b_front[0], b_front[1] + dz0),
                (b_front[0], b_front[1] + dz1),
                (b_left[0], b_left[1] + dz1),
            ])
            facecolors.append(c_left[k])

            # Front-right face (facing +n1): b_front -> b_right
            polys.append([
                (b_front[0], b_front[1] + dz0),
                (b_right[0], b_right[1] + dz0),
                (b_right[0], b_right[1] + dz1),
                (b_front[0], b_front[1] + dz1),
            ])
            facecolors.append(c_right[k])

        # Top face
        top_dz = h * z_scale
        top_c = _shade_rgb(np.array([cmap(np.clip(val, 0.0, 1.0))]), 1.05)[0]
        # Give tiny zero tiles crisp deep navy tone
        if val < 0.03:
            top_c = cmap(0.0)
        polys.append([
            (b_back[0], b_back[1] + top_dz),
            (b_right[0], b_right[1] + top_dz),
            (b_front[0], b_front[1] + top_dz),
            (b_left[0], b_left[1] + top_dz),
        ])
        facecolors.append(top_c)

    coll = PolyCollection(
        polys,
        facecolors=facecolors,
        edgecolors=facecolors,
        linewidths=0.12,
        antialiaseds=True,
        zorder=3,
    )
    ax.add_collection(coll)

    # Axis ticks along Arm 1 (left-front edge: j = 9, i = 0..8)
    arm1_angle = np.degrees(np.arctan2(uy, ux))
    arm2_angle = np.degrees(np.arctan2(-vy, -vx))

    for t in [0, 2, 4, 6, 8]:
        # Arm 1 tick (outside left edge, offset along +v)
        px1, py1 = proj(t + 0.5, 9.52, 0.0)
        ax.text(
            px1, py1, str(t),
            fontsize=9.4, color="#111111",
            ha="center", va="center", zorder=5,
        )
        # Arm 2 tick (outside right edge, offset along +u)
        px2, py2 = proj(9.52, t + 0.5, 0.0)
        ax.text(
            px2, py2, str(t),
            fontsize=9.4, color="#111111",
            ha="center", va="center", zorder=5,
        )

    # Axis titles: two lines, rotated cleanly parallel to each bottom edge
    l1x, l1y = proj(4.5, 13.0, 0.0)
    ax.text(
        l1x, l1y, "通道 1\n光子数",
        fontsize=9.8, color="#111111",
        ha="center", va="center",
        rotation=arm1_angle, rotation_mode="anchor",
        linespacing=1.18, zorder=5,
    )

    l2x, l2y = proj(13.0, 4.5, 0.0)
    ax.text(
        l2x, l2y, "通道 2\n光子数",
        fontsize=9.8, color="#111111",
        ha="center", va="center",
        rotation=arm2_angle, rotation_mode="anchor",
        linespacing=1.18, zorder=5,
    )

    # g^(2) annotation placed cleanly to the upper-right of the peak
    gx, gy = proj(0.0, 0.0, 0.66)
    ax.text(
        gx + 46, gy, g2_label,
        fontsize=12.0, color="#111111",
        ha="left", va="center", zorder=6,
    )


def _draw_chevron_arrow(
    ax,
    x0: float,
    yc: float,
    length: float,
    shaft_h: float,
    head_h: float,
    head_len: float,
    notch: float,
    fill_color: str,
    pattern_color: str,
    edge_color: str,
    patterned: bool = False,
):
    """Draw a horizontal chevron-tailed arrow, optionally filled with a fine diamond checkerboard."""
    xs = x0 + length - head_len
    verts = [
        (x0, yc - shaft_h / 2),
        (xs, yc - shaft_h / 2),
        (xs, yc - head_h / 2),
        (x0 + length, yc),
        (xs, yc + head_h / 2),
        (xs, yc + shaft_h / 2),
        (x0, yc + shaft_h / 2),
        (x0 + notch, yc),
    ]

    base_fill = "#FFFFFF" if patterned else fill_color
    arrow_patch = Polygon(
        verts, closed=True,
        facecolor=base_fill, edgecolor="none", zorder=4,
    )
    ax.add_patch(arrow_patch)

    if patterned:
        # Fine rotated diamond checkerboard clipped cleanly inside the arrow polygon
        cell = 4.6
        r = cell * 0.5
        tile_polys = []
        nx = int(np.ceil((length + 2 * cell) / cell))
        ny = int(np.ceil((head_h + 2 * cell) / cell))
        for ix in range(-1, nx + 1):
            for iy in range(-ny, ny + 1):
                if (ix + iy) % 2 == 0:
                    cx = x0 + ix * cell
                    cy = yc + iy * cell * 0.92
                    tile_polys.append([
                        (cx, cy - r * 0.92),
                        (cx + r, cy),
                        (cx, cy + r * 0.92),
                        (cx - r, cy),
                    ])
        tile_coll = PolyCollection(
            tile_polys,
            facecolors=pattern_color,
            edgecolors="none",
            alpha=0.72,
            zorder=4.5,
        )
        tile_coll.set_clip_path(arrow_patch)
        ax.add_collection(tile_coll)

    border_patch = Polygon(
        verts, closed=True,
        facecolor="none", edgecolor=edge_color,
        linewidth=1.05, joinstyle="miter", zorder=5,
    )
    ax.add_patch(border_patch)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, arrow_styles = _get_theme()

    # Exact canvas dimensions matching reference 717 x 1400 (aspect ratio = 0.5121)
    W, H = 717.0, 1400.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible full-canvas anchor so bbox_inches="tight" preserves exact 717:1400 ratio
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Main Title (top, slightly right of center matching the 3D column visual center)
    ax.text(
        406.0, H - 68.0,
        "透射端光子数分布",
        fontsize=17.0, fontweight="bold", color="#0A0A0A",
        ha="center", va="center", zorder=6,
    )

    # 3D projection basis matching the reference dimetric perspective
    ux_uy = (15.0, -9.2)
    vx_vy = (-16.6, -7.5)
    z_scale = 136.0

    # Four vertically stacked layers (top-to-bottom coordinates in y-up canvas)
    # origin = back corner (n1=0, n2=0, z=0)
    configs = [
        (0, (426.0, 1138.0), r"$g^{(2)} = 3.07$", 1118.0),
        (1, (424.0, 842.0),  r"$g^{(2)} = 2.58$", 898.0),
        (2, (422.0, 544.0),  r"$g^{(2)} = 1.98$", 632.0),
        (3, (420.0, 244.0),  r"$g^{(2)} = 1.50$", 396.0),
    ]

    for mode_idx, origin_xy, g2_label, arrow_yc in configs:
        data = _make_distribution(mode_idx)
        _draw_3d_histogram(
            ax=ax,
            data=data,
            origin_xy=origin_xy,
            ux_uy=ux_uy,
            vx_vy=vx_vy,
            z_scale=z_scale,
            cmap=cmap,
            g2_label=g2_label,
        )
        fill_c, pat_c, edge_c, is_pat = arrow_styles[mode_idx]
        _draw_chevron_arrow(
            ax=ax,
            x0=59.0,
            yc=arrow_yc,
            length=147.0,
            shaft_h=14.5,
            head_h=30.0,
            head_len=14.0,
            notch=7.5,
            fill_color=fill_c,
            pattern_color=pat_c,
            edge_color=edge_c,
            patterned=is_pat,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
