# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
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


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom:
        colors = list(get_palette("auto"))
        if len(colors) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_seq", colors[:6], N=256)
    return plt.get_cmap("viridis")


def _compute_efficiency(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Smooth physics-inspired thermoelectric efficiency surface η_max(x, y) in [%].

    x = A_p / A_n in [0.2, 5.0]
    y = H / (A_p + A_n) in [0.1, 0.5]
    Range spans approximately [5.6, 11.6] %.
    """
    # Optimal area ratio shifts slightly with geometry ratio y
    x0 = 1.52 + 0.22 * (y - 0.1)
    # Asymmetric leg-resistance mismatch factor: steep drop for x < x0, gentle decay for x > x0
    asym = np.sqrt(x / x0) - np.sqrt(x0 / x)
    beta = 0.135 - 0.015 * (y - 0.1)
    shape_x = 1.0 / (1.0 + beta * asym ** 2)

    # Broad yellow-green plateau near y=0.1-0.35, gentle attenuation toward y=0.5
    t_y = (y - 0.1) / 0.4
    loss_y = 1.0 - 0.048 * t_y ** 1.35

    eta_peak = 11.62
    z = eta_peak * shape_x * loss_y

    # Extra mild drop near very low x and back edge so min reaches 5.6% while ridge stays ~11%
    z -= 0.72 * np.clip((0.75 - x) / 0.55, 0.0, 1.0) ** 1.45 * (0.35 + 0.65 * t_y)
    z -= 0.35 * np.clip((x - 2.6) / 2.4, 0.0, 1.0) ** 1.2 * t_y

    # Very subtle physical ripple matching the organic surface look in the reference
    z += 0.045 * np.sin(2.8 * x + 1.5) * np.sin(7.0 * y) * np.exp(-0.22 * (x - 1.6) ** 2)

    return np.clip(z, 5.6, 11.6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap()
    vmin, vmax = 5.6, 11.6
    norm = Normalize(vmin=vmin, vmax=vmax)

    # Reference dimensions: 741 x 592 (AR = 1.2517)
    fig = plt.figure(figsize=(7.41, 5.92), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.01, lw=0.1)

    # 3D axes placed to closely match reference framing and whitespace
    ax = fig.add_axes([0.09, 0.09, 0.71, 0.80], projection="3d", computed_zorder=False)
    ax.set_facecolor("#FFFFFF")

    # Fine nonlinear mesh concentrated near low x for silky-smooth steep slope shading
    nx, ny = 220, 110
    u = np.linspace(0.0, 1.0, nx)
    xs = 0.2 + 4.8 * (u ** 1.45)
    ys = np.linspace(0.1, 0.5, ny)
    X, Y = np.meshgrid(xs, ys)
    Z = _compute_efficiency(X, Y)

    facecolors = cmap(norm(Z))

    # Bottom projection plane at z = 4.0 (drawn first, lower zorder)
    Z_floor = np.full_like(Z, 4.0)
    surf_floor = ax.plot_surface(
        X, Y, Z_floor,
        facecolors=facecolors,
        rstride=1, cstride=1,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
        shade=False,
        zorder=1,
    )
    surf_floor.set_rasterized(False)

    # 3D response surface (higher zorder)
    surf = ax.plot_surface(
        X, Y, Z,
        facecolors=facecolors,
        rstride=1, cstride=1,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
        shade=False,
        zorder=3,
    )
    surf.set_rasterized(False)

    # Back-most subtle vertical crease line (behind the surface)
    ax.plot([0.2, 0.2], [0.5, 0.5], [4.0, 13.0], color="#888888", lw=0.6, zorder=0)

    # Limits & box aspect matching reference cube proportions
    ax.set_xlim(0.2, 5.0)
    ax.set_ylim(0.1, 0.5)
    ax.set_zlim(4.0, 13.0)
    ax.set_box_aspect((1.06, 0.98, 0.96))

    # Viewing angle closely matched to reference perspective
    ax.view_init(elev=18.0, azim=-53.0)
    ax.set_proj_type("persp", focal_length=1.15)

    # Clean white panes with crisp thin dark borders matching reference
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = True
        pane.set_facecolor("#FFFFFF")
        pane.set_edgecolor("#444444")
        pane.set_linewidth(0.75)

    # Subtle light grey gridlines
    grid_kw = {"color": "#D2D4D2", "linewidth": 0.6, "linestyle": "-"}
    ax.xaxis._axinfo["grid"].update(grid_kw)
    ax.yaxis._axinfo["grid"].update(grid_kw)
    ax.zaxis._axinfo["grid"].update(grid_kw)

    # Clean dark spines and ticks
    for axis_obj in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis_obj.line.set_color("#222222")
        axis_obj.line.set_linewidth(0.75)

    # Ticks matching reference
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=11.0, color="#111111")
    ax.set_yticks([0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_yticklabels(["0.1", "0.2", "0.3", "0.4", "0.5"], fontsize=11.0, color="#111111")
    ax.set_zticks([4, 5, 6, 7, 8, 9, 10, 11, 12, 13])
    ax.set_zticklabels(["4", "5", "6", "7", "8", "9", "10", "11", "12", "13"], fontsize=11.0, color="#111111")

    ax.tick_params(axis="x", which="major", pad=0.5, length=3.2, color="#222222", width=0.7)
    ax.tick_params(axis="y", which="major", pad=0.5, length=3.2, color="#222222", width=0.7)
    ax.tick_params(axis="z", which="major", pad=2.5, length=3.2, color="#222222", width=0.7)

    # Put z-axis on the left side explicitly
    ax.zaxis.set_ticks_position("lower")

    # Clear default 3D labels (zlabel renders on the right behind colorbar) and place crisp fig-level labels
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_zlabel("")

    # Title, panel label, and rotated axis labels matched to reference positions with generous clearance
    fig.text(0.055, 0.875, "k", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.475, 0.885, "复合热电单元体系 A–B", fontsize=13.5, fontweight="normal", color="#111111", ha="center", va="center")
    fig.text(0.072, 0.495, r"最大效率 $\eta_{\max}$ (%)", fontsize=12.0, color="#111111",
             ha="center", va="center", rotation=90.0)
    fig.text(0.258, 0.088, r"面积比 $A_p / A_n$", fontsize=11.0, color="#111111",
             ha="center", va="center", rotation=-21.0)
    fig.text(0.732, 0.125, r"长宽比 $H / (A_p + A_n)$", fontsize=11.0, color="#111111",
             ha="center", va="center", rotation=31.0)

    # Vertical colorbar on the right matching reference style
    cax = fig.add_axes([0.815, 0.195, 0.029, 0.620])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_edgecolor("#222222")
    cb.outline.set_linewidth(0.75)
    cb.set_ticks([5.6, 11.6])
    cb.set_ticklabels(["5.6", "11.6"])
    cb.ax.tick_params(labelsize=11.5, length=3.5, width=0.75, pad=4, color="#222222", labelcolor="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
