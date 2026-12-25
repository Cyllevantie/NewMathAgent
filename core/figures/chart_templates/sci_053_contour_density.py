import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path as MplPath
import numpy as np

# Compatible import of NewMathAgent plot_utils
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None


# Typography & math styling aligned with Chinese publication style
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Default to exact sampled palette/colormap from original figure; switch on NMA_FIG_* env vars."""
    use_env_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    use_env_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    # Sampled group header & marker accents from original image
    default_accents = {
        "front": "#808000",
        "bulk": "#808080",
        "gap": "#4A0094",
        "pcon": "#6170B2",
        "star": "#CC0505",
    }

    if use_env_palette and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            accents = {
                "front": pal[0],
                "bulk": pal[4],
                "gap": pal[2],
                "pcon": pal[1],
                "star": pal[3],
            }
        else:
            accents = default_accents
    else:
        accents = default_accents

    # Exact sampled deep-navy -> teal -> mint -> sage -> warm sand stops from colorbar
    stops = [
        (0.00, "#002954"),
        (0.05, "#00305C"),
        (0.10, "#003861"),
        (0.15, "#004770"),
        (0.20, "#005980"),
        (0.28, "#05708C"),
        (0.35, "#0A858F"),
        (0.40, "#0F9694"),
        (0.45, "#12A196"),
        (0.50, "#38A899"),
        (0.55, "#6BB09E"),
        (0.60, "#9EBAA3"),
        (0.65, "#BABFA3"),
        (0.70, "#CCBDA1"),
        (0.76, "#C9B89E"),
        (0.82, "#C9B59C"),
        (0.88, "#C7B299"),
        (0.94, "#C7B096"),
        (1.00, "#C7B094"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("nature_vintage_teal_sand", stops, N=512)

    if use_env_cmap:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            cmap = get_colormap(cmap_name) if get_colormap is not None else plt.get_cmap(cmap_name)
        except Exception:
            cmap = plt.get_cmap(cmap_name)
    else:
        cmap = default_cmap

    return accents, cmap


def _efficiency_surface(x, y):
    """Smooth analytical dual-parameter efficiency response surface replicating original contours."""
    # Ohmic-like linear loss in y plus mildly sublinear loss in x, with gentle cross-coupling
    z = (
        27.24
        - 0.00412 * y
        - 0.00000005 * (y ** 2)
        - 0.124 * (x ** 0.745)
        - 0.0000042 * x * y
    )
    return z


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00053.png")
    accents, cmap = _resolve_theme()

    # Original aspect ratio: 1083 / 669 = 1.6188
    fig = plt.figure(figsize=(9.0, 5.56), dpi=240, facecolor="#FFFFFF")

    # Left typographic parameter-stack legend (clean, borderless, exact vertical rhythm)
    groups = [
        (
            "前置界面层",
            accents["front"],
            ["氧化介质层", "钝化缓冲层", "非晶过渡层"],
        ),
        (
            "体相基底",
            accents["bulk"],
            ["N型单晶基底"],
        ),
        (
            "耦合间隙区",
            accents["gap"],
            ["本征隔离层", "N型传导层", "介质保护层", "界面匹配层", "P型耦合层", "透明电极层"],
        ),
        (
            "后置接触层",
            accents["pcon"],
            ["界面缓冲层", "P型接触层"],
        ),
    ]

    y_cur = 0.892
    x_left = 0.042
    line_step = 0.0415
    group_gap = 0.056
    for header, hcol, items in groups:
        fig.text(
            x_left,
            y_cur,
            header,
            fontsize=11.6,
            fontweight="bold",
            color=hcol,
            ha="left",
            va="top",
        )
        y_cur -= line_step
        for item in items:
            fig.text(
                x_left,
                y_cur,
                item,
                fontsize=10.6,
                color="#141414",
                ha="left",
                va="top",
            )
            y_cur -= line_step
        y_cur -= (group_gap - line_step * 0.25)

    # Exact plot and colorbar box proportions matching original (1083x669)
    ax = fig.add_axes([0.427, 0.135, 0.453, 0.735])
    cax = fig.add_axes([0.896, 0.135, 0.014, 0.735])

    # Panel label 'b' and title / unit header
    fig.text(0.305, 0.897, "b", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(
        0.6535,
        0.930,
        "双参数效率响应面精细等高线热力分布图",
        fontsize=11.4,
        fontweight="bold",
        color="#1E293B",
        ha="center",
        va="bottom",
    )
    fig.text(0.880, 0.885, "效率 (%)", fontsize=11.5, color="#000000", ha="right", va="bottom")

    # Fine log-spaced grid
    nx, ny = 320, 320
    xs = np.logspace(np.log10(0.2), np.log10(200.0), nx)
    ys = np.logspace(np.log10(2.0), np.log10(2000.0), ny)
    X, Y = np.meshgrid(xs, ys)
    Z = np.clip(_efficiency_surface(X, Y), 13.5, 28.0)

    vmin, vmax = 13.5, 28.0
    fill_levels = np.linspace(vmin, vmax, 59)  # smooth 0.25% step bands
    cf = ax.contourf(X, Y, Z, levels=fill_levels, cmap=cmap, vmin=vmin, vmax=vmax)

    # Dotted dark-gray iso-efficiency contour lines (matching original levels)
    line_levels = [23.0, 24.0, 25.0, 25.5, 26.0, 26.5, 27.0]
    cs = ax.contour(
        X,
        Y,
        Z,
        levels=line_levels,
        colors=["#6E6A66"],
        linewidths=0.80,
        linestyles=[(0, (1.1, 1.3))],
    )

    # Exact clean contour value annotations positioned along lower/right contour segments
    # Using local cmap background pill to cleanly break the dotted line behind each number
    label_specs = [
        (27.0, (2.25, 2.55)),
        (26.5, (6.5, 3.0)),
        (26.0, (14.0, 4.0)),
        (25.5, (23.0, 5.8)),
        (25.0, (37.0, 9.0)),
        (24.0, (68.0, 18.0)),
        (23.0, (112.0, 42.0)),
    ]
    for lv, pos in label_specs:
        bg_rgba = cmap(np.clip((lv - vmin) / (vmax - vmin), 0.0, 1.0))
        ax.text(
            pos[0],
            pos[1],
            f"{lv:.1f}",
            fontsize=9.3,
            color="#5C5A56",
            ha="center",
            va="center",
            bbox=dict(boxstyle="square,pad=0.06", facecolor=bg_rgba, edgecolor="none", alpha=0.92),
            zorder=4,
        )

    # Five optimal-trajectory star markers + numerical values
    stars = [
        (31.0, 310.0, "23.78"),
        (8.5, 280.0, "25.07"),
        (2.9, 180.0, "26.13"),
        (1.2, 130.0, "26.59"),
        (0.82, 65.0, "26.93"),
    ]
    for sx, sy, s_lbl in stars:
        ax.scatter(
            [sx],
            [sy],
            marker="*",
            s=118,
            color=accents["star"],
            edgecolors=accents["star"],
            linewidths=0.4,
            zorder=7,
        )
        ax.text(
            sx * 1.15,
            sy * 0.99,
            s_lbl,
            fontsize=9.8,
            color="#0B0B0B",
            ha="left",
            va="center",
            zorder=8,
        )

    # Smooth curved dashed white optimization-pathway arrow arching above the stars
    verts = [
        (100.0, 520.0),
        (22.0, 475.0),
        (2.4, 360.0),
        (0.56, 62.0),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    path = MplPath(verts, codes)
    arrow = FancyArrowPatch(
        path=path,
        arrowstyle="-|>,head_length=5.5,head_width=3.6",
        linestyle=(0, (3.2, 2.2)),
        linewidth=2.35,
        color="#FFFFFF",
        zorder=6,
        mutation_scale=1.0,
    )
    ax.add_patch(arrow)

    # Slightly rotated concise Chinese process labels along the white dashed arrow
    stage_labels = [
        (35.0, 595.0, "边缘刻蚀优化", 7.0),
        (5.8, 435.0, "接口重构", 16.0),
        (1.55, 282.0, "致密排布", 27.0),
        (0.49, 132.0, "全光刻直写", 55.0),
    ]
    for lx, ly, ltxt, rot in stage_labels:
        ax.text(
            lx,
            ly,
            ltxt,
            fontsize=9.2,
            color="#0C0C0C",
            ha="center",
            va="center",
            rotation=rot,
            rotation_mode="anchor",
            zorder=9,
        )

    # Log axes setup matching original ticks & crisp outward tick styling
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.2, 200.0)
    ax.set_ylim(2.0, 2000.0)

    ax.set_xticks([1, 10, 100])
    ax.set_xticklabels(["1", "10", "100"], fontsize=10.5, color="#000000")
    ax.xaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax.xaxis.set_minor_formatter(mticker.NullFormatter())

    ax.set_yticks([10, 100, 1000])
    ax.set_yticklabels(["10", "100", "1,000"], fontsize=10.5, color="#000000")
    ax.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())

    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=0.95, pad=6, color="#000000")
    ax.tick_params(axis="both", which="minor", direction="out", length=2.8, width=0.75, color="#000000")

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.95)
        sp.set_color("#000000")

    ax.set_xlabel(r"串联阻抗参数 $r_{\mathrm{s}}$ ($\mathrm{m\Omega\cdot cm^2}$)", fontsize=11.0, labelpad=6, color="#000000")
    ax.set_ylabel(r"总接触阻抗 $\rho_{\mathrm{c}}$ ($\mathrm{m\Omega\cdot cm^2}$)", fontsize=11.8, labelpad=6, color="#000000")

    # Colorbar with crisp narrow box and exact tick intervals
    cb = fig.colorbar(cf, cax=cax)
    cb_ticks = [15.0, 17.0, 19.0, 21.0, 23.0, 25.0, 27.0]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([f"{t:.1f}" for t in cb_ticks])
    cb.ax.tick_params(axis="y", which="major", direction="out", length=3.5, width=0.85, labelsize=10.2, pad=5, color="#000000")
    cb.outline.set_linewidth(0.9)
    cb.outline.set_edgecolor("#000000")

    # Subtle invisible corner anchor inside figure to keep tight bounding box ratio close to 1.619
    fig.text(0.01, 0.01, " ", fontsize=1)
    fig.text(0.99, 0.99, " ", fontsize=1)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
