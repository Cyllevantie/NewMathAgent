import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_ridge_pal", pal[:6], N=256)
    # Default reference gradient (deep indigo -> purple -> magenta -> coral -> gold -> yellow)
    stops = [
        (0.00, "#1C2468"),
        (0.14, "#431D7F"),
        (0.24, "#552D84"),
        (0.38, "#8E2E84"),
        (0.49, "#AD3B83"),
        (0.62, "#D2546E"),
        (0.74, "#E77C56"),
        (0.87, "#F5C036"),
        (1.00, "#EDE822"),
    ]
    return LinearSegmentedColormap.from_list("ref_pseudotime", stops, N=512)


def _gmm_curve(t: np.ndarray, components, t_min_clip=None, t_max_clip=None, smooth_edge=0.04):
    """Evaluate a sum of Gaussians with optional smooth endpoint tapering."""
    y = np.zeros_like(t, dtype=float)
    for mu, amp, sigma in components:
        y += amp * np.exp(-0.5 * ((t - mu) / sigma) ** 2)
    if t_min_clip is not None:
        w = np.clip((t - t_min_clip) / smooth_edge, 0.0, 1.0)
        y *= w * w * (3.0 - 2.0 * w)
    if t_max_clip is not None:
        w = np.clip((t_max_clip - t) / smooth_edge, 0.0, 1.0)
        y *= w * w * (3.0 - 2.0 * w)
    return y


def _draw_gradient_ridge(
    ax,
    x: np.ndarray,
    y_base: float,
    y_height: np.ndarray,
    cmap,
    c_x_min: float,
    c_x_max: float,
    zorder: int,
    outline_color: str = "#111111",
    outline_lw: float = 1.15,
):
    """Draw a ridge filled with a global horizontal gradient clipped strictly to its curve."""
    y_top = y_base + y_height
    verts = np.vstack(
        [
            [x[0], y_base],
            np.column_stack([x, y_top]),
            [x[-1], y_base],
            [x[0], y_base],
        ]
    )
    codes = np.full(len(verts), MplPath.LINETO, dtype=np.uint8)
    codes[0] = MplPath.MOVETO
    codes[-1] = MplPath.CLOSEPOLY
    clip_patch = PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(clip_patch)

    # Trim active x range for crisp rendering
    active = y_height > 1e-4
    if np.any(active):
        grad_res = 512
        grad = np.linspace(0.0, 1.0, grad_res)[None, :]
        y_max_val = float(y_top.max()) + 1e-4
        im = ax.imshow(
            grad,
            aspect="auto",
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            extent=[c_x_min, c_x_max, y_base - 1e-4, y_max_val],
            origin="lower",
            interpolation="bilinear",
            zorder=zorder,
        )
        im.set_clip_path(clip_patch)

    # Outline only along the raised portion of the curve (so baseline stays clean gray)
    if np.any(active):
        idx = np.where(active)[0]
        i0 = max(0, idx[0] - 1)
        i1 = min(len(x), idx[-1] + 2)
        ax.plot(
            x[i0:i1],
            y_top[i0:i1],
            color=outline_color,
            lw=outline_lw,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=zorder + 0.15,
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()

    # Palette-aware neutral colors (kept faithful by default)
    is_recolor = bool(
        os.environ.get("NMA_FIG_CMAP", "").strip()
        or os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    grid_color = "#C8C6C6"
    text_color = "#111111"
    outline_color = "#141414"

    # Match reference aspect ratio 559x781 (ar = 0.716)
    fig = plt.figure(figsize=(5.0, 6.985), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # Coordinate mapping: pseudotime t in [-0.36, 3.30] mapped to figure x
    # Vertical grid lines at t = 0, 1, 2, 3
    t_vlines = np.array([0.0, 1.0, 2.0, 3.0])
    x_v0 = 0.372
    dx_unit = 0.168
    x_of_t = lambda t_val: x_v0 + dx_unit * t_val

    # Horizontal baselines extent and colorbar extent
    x_line_left = x_of_t(-0.34)
    x_line_right = x_of_t(3.29)
    x_cbar_left = x_of_t(-0.27)
    x_cbar_right = x_of_t(3.06)

    # Vertical grid lines spanning from just above colorbar to just above tallest top peak
    y_grid_bot = 0.142
    y_grid_top = 0.878
    for tv in t_vlines:
        xv = x_of_t(tv)
        ax.plot([xv, xv], [y_grid_bot, y_grid_top], color=grid_color, lw=1.25, zorder=1)

    # Dense evaluation grid across baseline span
    t_grid = np.linspace(-0.34, 3.06, 1200)
    x_grid = x_of_t(t_grid)

    # Scale factor converting normalized ridge height (0..1) into figure y height
    top_scale = 0.212
    bot_scale = 0.205

    # Top group: Stage distributions (back to front = top to bottom)
    top_specs = [
        (
            "阶段-T1",
            0.668,
            [
                (0.07, 0.99, 0.125),
                (0.62, 0.48, 0.165),
                (0.88, 0.33, 0.155),
                (1.18, 0.44, 0.175),
                (1.69, 0.22, 0.165),
            ],
            -0.31,
            2.05,
        ),
        (
            "阶段-T2",
            0.598,
            [
                (0.11, 0.21, 0.135),
                (0.45, 0.13, 0.170),
                (0.75, 0.23, 0.150),
                (0.96, 0.56, 0.165),
                (1.30, 0.16, 0.155),
                (1.94, 0.62, 0.145),
                (2.38, 0.21, 0.165),
                (2.70, 0.28, 0.140),
            ],
            -0.27,
            3.02,
        ),
        (
            "阶段-T3",
            0.530,
            [
                (0.11, 0.14, 0.120),
                (0.45, 0.06, 0.170),
                (0.85, 0.16, 0.165),
                (1.20, 0.63, 0.148),
                (1.98, 0.30, 0.165),
                (2.32, 0.37, 0.165),
                (2.62, 0.83, 0.125),
            ],
            -0.25,
            3.04,
        ),
    ]

    # Bottom group: Cluster / state distributions (back to front = top to bottom)
    bot_specs = [
        (
            "初始簇群",
            0.292,
            [
                (0.085, 0.82, 0.082),
                (0.285, 0.11, 0.055),
            ],
            -0.16,
            0.44,
        ),
        (
            "过渡簇群",
            0.242,
            [
                (0.46, 0.27, 0.075),
                (0.61, 0.50, 0.058),
                (0.82, 0.40, 0.062),
            ],
            0.16,
            1.10,
        ),
        (
            "稳态簇群",
            0.180,
            [
                (0.99, 0.17, 0.082),
                (1.24, 0.25, 0.062),
                (1.51, 0.04, 0.070),
                (1.75, 0.07, 0.078),
                (1.98, 0.16, 0.072),
                (2.28, 0.10, 0.082),
                (2.62, 0.22, 0.082),
            ],
            0.68,
            2.87,
        ),
    ]

    label_x = x_line_left - 0.025

    for idx, (label, y_base, comps, t_lo, t_hi) in enumerate(top_specs):
        ax.plot([x_line_left, x_line_right], [y_base, y_base], color=grid_color, lw=1.25, zorder=2 + idx * 2)
        h = _gmm_curve(t_grid, comps, t_min_clip=t_lo, t_max_clip=t_hi, smooth_edge=0.08)
        # Ensure sharp baseline landing outside support
        h[t_grid < t_lo] = 0.0
        h[t_grid > t_hi] = 0.0
        _draw_gradient_ridge(
            ax,
            x_grid,
            y_base,
            h * top_scale,
            cmap=cmap,
            c_x_min=x_cbar_left,
            c_x_max=x_cbar_right,
            zorder=3 + idx * 2,
            outline_color=outline_color,
            outline_lw=1.18,
        )
        ax.text(
            label_x,
            y_base + 0.026,
            label,
            ha="right",
            va="center",
            fontsize=13.2,
            color=text_color,
            zorder=20,
        )

    for idx, (label, y_base, comps, t_lo, t_hi) in enumerate(bot_specs):
        ax.plot([x_line_left, x_line_right], [y_base, y_base], color=grid_color, lw=1.25, zorder=10 + idx * 2)
        h = _gmm_curve(t_grid, comps, t_min_clip=t_lo, t_max_clip=t_hi, smooth_edge=0.055)
        h[t_grid < t_lo] = 0.0
        h[t_grid > t_hi] = 0.0
        _draw_gradient_ridge(
            ax,
            x_grid,
            y_base,
            h * bot_scale,
            cmap=cmap,
            c_x_min=x_cbar_left,
            c_x_max=x_cbar_right,
            zorder=11 + idx * 2,
            outline_color=outline_color,
            outline_lw=1.18,
        )
        ax.text(
            label_x,
            y_base + 0.024,
            label,
            ha="right",
            va="center",
            fontsize=13.2,
            color=text_color,
            zorder=20,
        )

    # Bottom continuous pseudotime colorbar
    y_cb_bot = 0.095
    y_cb_top = 0.130
    grad_cb = np.linspace(0.0, 1.0, 512)[None, :]
    ax.imshow(
        grad_cb,
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        extent=[x_cbar_left, x_cbar_right, y_cb_bot, y_cb_top],
        origin="lower",
        interpolation="bilinear",
        zorder=18,
    )

    # Labels below colorbar
    ax.text(
        x_cbar_left,
        0.072,
        "早期",
        ha="left",
        va="top",
        fontsize=12.8,
        color=text_color,
        zorder=20,
    )
    ax.text(
        x_cbar_right + 0.012,
        0.072,
        "晚期",
        ha="right",
        va="top",
        fontsize=12.8,
        color=text_color,
        zorder=20,
    )

    # Top title centered over the 4 gridlines
    ax.text(
        0.5 * (x_of_t(0.0) + x_of_t(2.65)),
        0.922,
        "伪时间",
        ha="center",
        va="center",
        fontsize=14.2,
        color=text_color,
        zorder=20,
    )

    # Panel index letter at top-left
    ax.text(
        0.078,
        0.927,
        "i",
        ha="center",
        va="center",
        fontsize=21.0,
        fontweight="bold",
        color="#000000" if not is_recolor else text_color,
        zorder=20,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
