import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Extracted 1:1 silhouette polygon of the particle (normalized [0,1] x [0,1])
_PARTICLE_POLY = np.array([
    (0.281, 1.000), (0.330, 1.000), (0.353, 0.966), (0.384, 1.000),
    (0.536, 1.000), (0.571, 0.950), (0.625, 0.935), (0.634, 0.912),
    (0.670, 0.897), (0.717, 0.756), (0.739, 0.733), (0.770, 0.656),
    (0.770, 0.550), (0.752, 0.473), (0.766, 0.366), (0.772, 0.355),
    (0.804, 0.355), (0.812, 0.370), (0.835, 0.370), (0.844, 0.355),
    (0.893, 0.347), (1.000, 0.107), (1.000, 0.050), (0.933, 0.027),
    (0.911, 0.000), (0.835, 0.004), (0.826, 0.019), (0.723, 0.050),
    (0.634, 0.179), (0.567, 0.240), (0.531, 0.240), (0.522, 0.256),
    (0.406, 0.256), (0.379, 0.332), (0.326, 0.324), (0.295, 0.294),
    (0.292, 0.344), (0.259, 0.401), (0.196, 0.439), (0.165, 0.477),
    (0.009, 0.424), (0.000, 0.618), (0.025, 0.649), (0.020, 0.718),
    (0.165, 0.752), (0.250, 0.821), (0.261, 0.840), (0.257, 0.985),
    (0.268, 0.981), (0.281, 1.000),
])

# Exact sampled diverging twilight-like colormap stops from reference colorbar (0.9 -> 1.0 -> 1.1)
_REF_STOPS = [
    (0.000, "#32123A"),
    (0.062, "#491564"),
    (0.125, "#5B2F94"),
    (0.188, "#5F57B0"),
    (0.250, "#6278BB"),
    (0.312, "#7499C1"),
    (0.375, "#96B6C7"),
    (0.438, "#C2CED4"),
    (0.500, "#E2D9E2"),
    (0.562, "#D8C6BD"),
    (0.625, "#CCA58B"),
    (0.688, "#C48065"),
    (0.750, "#B35953"),
    (0.812, "#9D3A50"),
    (0.875, "#792050"),
    (0.938, "#521545"),
    (1.000, "#321237"),
]


def _resolve_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_override", pal[:5], N=256)
        return plt.get_cmap("viridis")
    return LinearSegmentedColormap.from_list("ref_twilight_div", _REF_STOPS, N=256)


def _poly_mask(xx, yy, pts):
    path = MplPath(pts)
    flat = np.column_stack((xx.ravel(), yy.ravel()))
    return path.contains_points(flat).reshape(xx.shape)


def _generate_field(stage, xx, yy, base_mask, rng):
    """Synthesize realistic operando grainy spatial-temporal rate maps matching each stage."""
    # Multi-scale smooth noise + fine pixel grain to match microscopy texture
    raw_coarse = gaussian_filter(rng.normal(0.0, 1.0, xx.shape), sigma=3.2)
    raw_coarse = raw_coarse / (raw_coarse.std() + 1e-8)
    raw_mid = gaussian_filter(rng.normal(0.0, 1.0, xx.shape), sigma=1.15)
    raw_mid = raw_mid / (raw_mid.std() + 1e-8)
    raw_fine = rng.normal(0.0, 1.0, xx.shape)

    field = np.full(xx.shape, 1.000, dtype=float)
    field += 0.008 * raw_coarse + 0.010 * raw_mid + 0.014 * raw_fine

    dashed_polys = []

    if stage == 270:
        # Soft, pale, nearly uniform ~1.00 with delicate warm mottling upper-center, tiny cool nucleation pocket
        field = 1.000 + 0.004 * raw_coarse + 0.005 * raw_mid + 0.008 * raw_fine
        field += 0.007 * np.exp(-((xx - 0.50) ** 2 / 0.06 + (yy - 0.72) ** 2 / 0.08))
        field -= 0.005 * np.exp(-((xx - 0.14) ** 2 / 0.02 + (yy - 0.58) ** 2 / 0.03))
        pocket = np.array([
            (0.435, 0.700), (0.488, 0.768), (0.556, 0.742),
            (0.548, 0.605), (0.458, 0.598), (0.435, 0.700),
        ])
        pm = _poly_mask(xx, yy, pocket)
        field[pm] = 0.980 + 0.006 * raw_mid[pm] + 0.010 * raw_fine[pm]
        dashed_polys.append(pocket)

    elif stage == 280:
        # Far-left neck still slightly warm/neutral; upper-left-center strong violet; right ribbon blue-violet
        field = 0.996 + 0.005 * raw_coarse + 0.007 * raw_mid + 0.009 * raw_fine
        neck = np.array([
            (0.000, 0.430), (0.178, 0.470), (0.184, 0.748),
            (0.020, 0.718), (0.000, 0.618), (0.000, 0.430),
        ])
        nm = _poly_mask(xx, yy, neck)
        field[nm] = 1.004 + 0.009 * raw_mid[nm] + 0.010 * raw_fine[nm]
        field[nm & (yy < 0.54)] -= 0.022

        upper_dom = np.array([
            (0.178, 0.470), (0.184, 0.748), (0.258, 0.830), (0.262, 0.992),
            (0.538, 0.992), (0.592, 0.935), (0.418, 0.790), (0.265, 0.605),
            (0.195, 0.440), (0.178, 0.470),
        ])
        um = _poly_mask(xx, yy, upper_dom)
        field[um] = 0.934 + 0.009 * raw_mid[um] + 0.012 * raw_fine[um]
        field[um] -= 0.014 * np.exp(-((xx[um] - 0.37) ** 2 / 0.010 + (yy[um] - 0.88) ** 2 / 0.010))

        # Lower-center quiet pale-icy region (classic inverted-V window)
        mid_dom = np.array([
            (0.195, 0.440), (0.265, 0.605), (0.418, 0.790), (0.592, 0.935),
            (0.612, 0.640), (0.648, 0.410), (0.720, 0.240), (0.855, 0.030),
            (0.720, 0.060), (0.575, 0.240), (0.415, 0.265), (0.295, 0.320),
            (0.195, 0.440),
        ])
        mm = _poly_mask(xx, yy, mid_dom)
        field[mm] = 0.985 + 0.006 * raw_coarse[mm] + 0.008 * raw_mid[mm] + 0.010 * raw_fine[mm]

        # Right curving ribbon (kept tighter along right flank to match reference)
        right_dom = np.array([
            (0.592, 0.935), (0.665, 0.892), (0.732, 0.738), (0.770, 0.640),
            (0.752, 0.470), (0.776, 0.355), (0.888, 0.340), (0.992, 0.095),
            (0.920, 0.012), (0.848, 0.015), (0.720, 0.240), (0.648, 0.410),
            (0.612, 0.640), (0.592, 0.935),
        ])
        rm = _poly_mask(xx, yy, right_dom)
        field[rm] = 0.944 + 0.009 * raw_mid[rm] + 0.012 * raw_fine[rm]
        field[rm] -= 0.012 * np.exp(-((xx[rm] - 0.72) ** 2 / 0.006 + (yy[rm] - 0.62) ** 2 / 0.025))
        field[rm] -= 0.016 * np.exp(-((xx[rm] - 0.89) ** 2 / 0.006 + (yy[rm] - 0.14) ** 2 / 0.012))

        dashed_polys.extend([
            upper_dom,
            right_dom,
            np.array([(0.178, 0.460), (0.184, 0.750)]),
        ])

    elif stage == 290:
        # Peak activity: deep dark violet-black far-left neck, royal violet upper-center, deep purple-violet right flank
        field = 0.985 + 0.005 * raw_coarse + 0.007 * raw_mid + 0.009 * raw_fine
        neck = np.array([
            (0.000, 0.430), (0.178, 0.470), (0.184, 0.748),
            (0.020, 0.718), (0.000, 0.618), (0.000, 0.430),
        ])
        nm = _poly_mask(xx, yy, neck)
        field[nm] = 0.903 + 0.004 * raw_mid[nm] + 0.005 * raw_fine[nm]

        upper_dom = np.array([
            (0.178, 0.470), (0.184, 0.748), (0.258, 0.830), (0.262, 0.992),
            (0.542, 0.992), (0.592, 0.935), (0.612, 0.665), (0.585, 0.505),
            (0.415, 0.592), (0.268, 0.440), (0.178, 0.470),
        ])
        um = _poly_mask(xx, yy, upper_dom)
        field[um] = 0.932 + 0.009 * raw_mid[um] + 0.011 * raw_fine[um]
        field[um] -= 0.018 * np.exp(-((xx[um] - 0.40) ** 2 / 0.010 + (yy[um] - 0.84) ** 2 / 0.012))
        field[um] -= 0.015 * np.exp(-((xx[um] - 0.52) ** 2 / 0.008 + (yy[um] - 0.63) ** 2 / 0.015))
        sliver = um & (xx < 0.282) & (yy > 0.82)
        field[sliver] = 0.992 + 0.006 * raw_fine[sliver]

        lower_q = base_mask & (~nm) & (~um)
        field[lower_q] = 0.986 + 0.006 * raw_coarse[lower_q] + 0.008 * raw_mid[lower_q] + 0.010 * raw_fine[lower_q]

        # Right flank: deep purple-black (left dark end of twilight, 0.903-0.922, NOT reddish maroon)
        right_dom = np.array([
            (0.592, 0.935), (0.668, 0.892), (0.732, 0.738), (0.770, 0.640),
            (0.752, 0.470), (0.776, 0.355), (0.892, 0.340), (0.992, 0.095),
            (0.920, 0.012), (0.840, 0.015), (0.715, 0.200), (0.618, 0.420),
            (0.585, 0.505), (0.612, 0.665), (0.592, 0.935),
        ])
        rm = _poly_mask(xx, yy, right_dom)
        field[rm] = 0.908 + 0.008 * (1.0 - yy[rm]) + 0.006 * raw_mid[rm] + 0.008 * raw_fine[rm]
        tail_core = rm & (yy < 0.34) & (xx > 0.72)
        field[tail_core] = 0.916 + 0.009 * raw_mid[tail_core] + 0.010 * raw_fine[tail_core]
        field[rm & (yy < 0.14)] = 0.903 + 0.005 * raw_fine[rm & (yy < 0.14)]

        dashed_polys.extend([neck, upper_dom, right_dom])

    elif stage == 300:
        # Upper regions relaxed to medium-light blue; active dark violet-purple wave moved to lower-center & bottom tail
        field = 0.970 + 0.008 * raw_coarse + 0.009 * raw_mid + 0.010 * raw_fine
        field -= 0.015 * np.exp(-((xx - 0.42) ** 2 / 0.035 + (yy - 0.80) ** 2 / 0.038))
        field += 0.032 * np.exp(-((xx - 0.34) ** 2 / 0.004 + (yy - 0.39) ** 2 / 0.008))
        field += 0.018 * np.exp(-((xx - 0.64) ** 2 / 0.012 + (yy - 0.65) ** 2 / 0.025))
        field += 0.016 * np.exp(-((xx - 0.89) ** 2 / 0.012 + (yy - 0.23) ** 2 / 0.020))

        # Compact dark purple-black pocket lower-center (left dark end 0.902-0.912)
        pocket_c = np.array([
            (0.358, 0.495), (0.415, 0.545), (0.488, 0.468),
            (0.452, 0.270), (0.390, 0.295), (0.355, 0.415), (0.358, 0.495),
        ])
        pc_m = _poly_mask(xx, yy, pocket_c)
        field[pc_m] = 0.904 + 0.005 * raw_mid[pc_m] + 0.006 * raw_fine[pc_m]

        # Elongated diagonal lower-right active band: rich royal violet-purple (0.912-0.928)
        band_r = np.array([
            (0.488, 0.468), (0.558, 0.445), (0.648, 0.272), (0.768, 0.165),
            (0.905, 0.095), (0.888, 0.012), (0.822, 0.020), (0.715, 0.075),
            (0.618, 0.205), (0.535, 0.258), (0.452, 0.270), (0.488, 0.468),
        ])
        br_m = _poly_mask(xx, yy, band_r)
        field[br_m] = 0.916 + 0.007 * raw_mid[br_m] + 0.009 * raw_fine[br_m]
        edge_band = br_m & (yy < 0.18) & (xx > 0.72)
        field[edge_band] = 0.908 + 0.006 * raw_mid[edge_band] + 0.007 * raw_fine[edge_band]
        field -= 0.028 * np.exp(-((xx - 0.26) ** 2 / 0.004 + (yy - 0.45) ** 2 / 0.005))

        dashed_polys.extend([pocket_c, band_r])

    elif stage == 310:
        # Soft, almost fully relaxed back to ~1.00; faint warm top, faint cool bottom, tiny pocket inside bottom-left notch
        field = 0.996 + 0.004 * raw_coarse + 0.005 * raw_mid + 0.007 * raw_fine
        field += 0.011 * np.exp(-((xx - 0.48) ** 2 / 0.06 + (yy - 0.80) ** 2 / 0.05))
        field -= 0.010 * np.exp(-((xx - 0.22) ** 2 / 0.03 + (yy - 0.52) ** 2 / 0.04))
        field -= 0.009 * np.exp(-((xx - 0.78) ** 2 / 0.04 + (yy - 0.20) ** 2 / 0.03))

        pocket_s = np.array([
            (0.286, 0.425), (0.335, 0.445), (0.372, 0.382),
            (0.354, 0.308), (0.300, 0.312), (0.286, 0.425),
        ])
        ps_m = _poly_mask(xx, yy, pocket_s)
        field[ps_m] = 0.946 + 0.008 * raw_mid[ps_m] + 0.010 * raw_fine[ps_m]
        dashed_polys.append(pocket_s)

    field = np.clip(field, 0.900, 1.100)
    field[~base_mask] = np.nan
    return field, dashed_polys


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap()
    cmap.set_bad(color=(1.0, 1.0, 1.0, 0.0))
    norm = Normalize(vmin=0.9, vmax=1.1)

    fig = plt.figure(figsize=(7.62, 5.97), facecolor="#FFFFFF")
    # Invisible full-canvas anchor keeps exact 762x597 aspect ratio under bbox_inches="tight"
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none", zorder=-10)
    )

    # Panel positions [left, bottom, width, height] in figure coordinates matching reference 1:1
    panel_specs = [
        (270, [0.052, 0.648, 0.298, 0.220], "270 分钟"),
        (280, [0.351, 0.648, 0.298, 0.220], "280 分钟"),
        (290, [0.650, 0.648, 0.298, 0.220], "290 分钟"),
        (300, [0.650, 0.358, 0.298, 0.220], "300 分钟"),
        (310, [0.650, 0.068, 0.298, 0.220], "310 分钟"),
    ]

    # Discrete microscopy grid inside normalized [0, 1] x [0, 1] bounding box
    nx, ny = 148, 88
    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    xx, yy = np.meshgrid(xs, ys)
    base_mask = _poly_mask(xx, yy, _PARTICLE_POLY)

    rng = np.random.default_rng(202505)

    for stage, rect, title_txt in panel_specs:
        ax = fig.add_axes(rect)
        ax.set_facecolor("none")
        field, dashed_polys = _generate_field(stage, xx, yy, base_mask, rng)

        ax.imshow(
            field,
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            cmap=cmap,
            norm=norm,
            interpolation="nearest",
            aspect="auto",
            zorder=2,
        )

        # Crisp dotted black domain outlines matching Nature figure
        for poly in dashed_polys:
            ax.plot(
                poly[:, 0],
                poly[:, 1],
                color="#111111",
                linestyle=(0, (1.15, 0.9)),
                linewidth=1.95,
                solid_capstyle="butt",
                zorder=5,
            )

        # Title centered above the main particle body (slightly left of tail bbox center)
        ax.text(
            0.43,
            1.06,
            title_txt,
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=13.8,
            color="#111111",
            fontweight="normal",
        )

        ax.set_xlim(-0.01, 1.01)
        ax.set_ylim(-0.01, 1.01)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

    # Smooth curved time-progression arrow in figure coordinates
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=10)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    # Cubic Bezier path matching sampled arrow points
    verts = [
        (0.190, 0.590),
        (0.545, 0.590),
        (0.582, 0.555),
        (0.583, 0.145),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    bezier_path = MplPath(verts, codes)
    arrow = FancyArrowPatch(
        path=bezier_path,
        arrowstyle="-|>,head_length=6.8,head_width=3.6",
        color="#111111",
        linewidth=1.45,
        mutation_scale=1.0,
        zorder=10,
    )
    ax_ov.add_patch(arrow)

    # Horizontal colorbar in bottom-left empty quadrant matching exact reference placement
    cax = fig.add_axes([0.107, 0.405, 0.369, 0.025], zorder=12)
    sm = matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([0.9, 1.0, 1.1])
    cb.set_ticklabels(["0.9", "1.0", "1.1"])
    cb.ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=4.5,
        width=1.0,
        pad=6,
        labelsize=13.5,
        colors="#111111",
    )
    for sp in cb.ax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.95)
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.95)

    cb.ax.text(
        0.5,
        -2.75,
        r"变化速率 $\mathrm{d}l/\mathrm{d}t$",
        transform=cb.ax.transAxes,
        ha="center",
        va="top",
        fontsize=14.0,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
