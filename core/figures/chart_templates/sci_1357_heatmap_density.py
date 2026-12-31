import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_profile(y_grid: np.ndarray, knots: list[tuple[float, float]]) -> np.ndarray:
    """Smooth piecewise-cubic shape-preserving DOS profile."""
    pts = sorted(knots, key=lambda p: p[0])
    ys = np.array([p[0] for p in pts], dtype=float)
    xs = np.array([p[1] for p in pts], dtype=float)
    interp = PchipInterpolator(ys, xs, extrapolate=False)
    out = interp(y_grid)
    out = np.nan_to_num(out, nan=0.0)
    return np.clip(out, 0.0, None)


def _gauss(y: np.ndarray, center: float, sigma: float, amp: float) -> np.ndarray:
    return amp * np.exp(-0.5 * ((y - center) / sigma) ** 2)


def _make_dos_data():
    """Generate high-resolution mirrored DOS curves matching the reference morphology."""
    y = np.linspace(-5.55, 4.10, 900)

    # ── Left side: 组分 A (3d) (plotted at negative x) ──
    a3d_base = _build_profile(
        y,
        [
            (-5.52, 0.00),
            (-5.25, 0.06),
            (-4.70, 0.22),
            (-4.15, 0.42),
            (-3.75, 0.34),
            (-3.35, 0.56),
            (-2.85, 1.05),
            (-2.50, 1.50),
            (-2.30, 1.98),
            (-2.22, 2.08),
            (-2.05, 1.25),
            (-1.82, 0.52),
            (-1.55, 0.38),
            (-1.05, 0.34),
            (-0.55, 0.20),
            (-0.22, 0.22),
            (0.05, 0.46),
            (0.32, 1.15),
            (0.55, 2.48),
            (0.68, 2.20),
            (0.84, 1.18),
            (1.06, 1.38),
            (1.26, 2.45),
            (1.37, 5.20),
            (1.42, 6.28),
            (1.49, 5.15),
            (1.58, 4.82),
            (1.66, 4.85),
            (1.76, 4.35),
            (1.90, 2.85),
            (2.08, 1.20),
            (2.28, 0.08),
            (2.35, 0.03),
            (2.55, 0.65),
            (2.75, 1.32),
            (2.98, 1.90),
            (3.16, 1.98),
            (3.32, 1.88),
            (3.52, 1.80),
            (3.75, 1.20),
            (3.96, 0.35),
            (4.08, 0.00),
        ],
    )
    # Slight fine structure sharpening for Normal vs CDW (调制态)
    a3d_norm = np.clip(
        a3d_base
        + _gauss(y, 1.42, 0.045, 0.08)
        + _gauss(y, -2.23, 0.06, 0.14)
        + _gauss(y, 0.56, 0.06, 0.12)
        - _gauss(y, 2.15, 0.07, 0.06),
        0.0,
        None,
    )
    a3d_cdw = np.clip(
        a3d_base
        - _gauss(y, 1.42, 0.06, 0.42)
        + _gauss(y, 1.48, 0.04, 0.18)
        - _gauss(y, 1.66, 0.05, 0.25)
        + _gauss(y, 0.56, 0.055, 0.28)
        - _gauss(y, 0.85, 0.06, 0.10)
        - _gauss(y, -2.23, 0.055, 0.16)
        + _gauss(y, -2.28, 0.035, 0.14)
        - _gauss(y, 3.16, 0.12, 0.10)
        + _gauss(y, 3.55, 0.08, 0.08),
        0.0,
        None,
    )
    # Clean endpoints at pinch y=2.32 and ends
    a3d_norm[y > 4.05] = 0.0
    a3d_cdw[y > 4.05] = 0.0
    a3d_norm[y < -5.48] = 0.0
    a3d_cdw[y < -5.48] = 0.0

    # ── Left side: 组分 A (4s, ×2) (yellow, near x=0) ──
    a4s_norm = _build_profile(
        y,
        [
            (-5.45, 0.00),
            (-5.15, 0.12),
            (-4.75, 0.22),
            (-4.42, 0.34),
            (-4.20, 0.28),
            (-3.95, 0.18),
            (-3.45, 0.16),
            (-2.85, 0.11),
            (-2.05, 0.09),
            (-1.20, 0.06),
            (-0.45, 0.04),
            (0.25, 0.02),
            (1.15, 0.02),
            (1.55, 0.09),
            (1.78, 0.22),
            (1.94, 0.16),
            (2.12, 0.03),
            (2.35, 0.01),
            (3.10, 0.02),
            (3.95, 0.00),
        ],
    )
    a4s_cdw = np.clip(
        a4s_norm
        + _gauss(y, -4.45, 0.09, 0.04)
        - _gauss(y, 1.78, 0.06, 0.03),
        0.0,
        None,
    )

    # ── Right side: 组分 B (4p) (plotted at positive x) ──
    b4p_base = _build_profile(
        y,
        [
            (-5.52, 0.00),
            (-5.30, 0.18),
            (-5.05, 0.78),
            (-4.78, 1.18),
            (-4.52, 2.08),
            (-4.35, 2.98),
            (-4.18, 2.68),
            (-3.98, 2.08),
            (-3.70, 2.16),
            (-3.35, 2.48),
            (-2.98, 2.38),
            (-2.72, 2.75),
            (-2.50, 3.22),
            (-2.34, 3.16),
            (-2.24, 3.55),
            (-2.12, 2.86),
            (-1.90, 2.45),
            (-1.60, 2.18),
            (-1.32, 2.06),
            (-1.05, 1.80),
            (-0.78, 1.05),
            (-0.56, 0.42),
            (-0.28, 0.34),
            (0.05, 0.24),
            (0.32, 0.30),
            (0.55, 0.44),
            (0.84, 0.32),
            (1.12, 0.62),
            (1.36, 1.12),
            (1.52, 1.05),
            (1.76, 0.68),
            (2.02, 0.32),
            (2.26, 0.05),
            (2.38, 0.08),
            (2.60, 0.56),
            (2.86, 1.08),
            (3.10, 1.48),
            (3.32, 1.38),
            (3.55, 1.44),
            (3.78, 0.92),
            (3.98, 0.24),
            (4.08, 0.00),
        ],
    )
    b4p_norm = np.clip(
        b4p_base
        + _gauss(y, -4.36, 0.055, 0.14)
        + _gauss(y, -2.24, 0.045, 0.08)
        + _gauss(y, 1.40, 0.06, 0.10)
        + _gauss(y, 3.12, 0.08, 0.05),
        0.0,
        None,
    )
    b4p_cdw = np.clip(
        b4p_base
        - _gauss(y, -2.24, 0.045, 0.22)
        + _gauss(y, -2.42, 0.055, 0.12)
        - _gauss(y, -4.35, 0.05, 0.12)
        - _gauss(y, 1.40, 0.055, 0.18)
        + _gauss(y, 1.46, 0.04, 0.08)
        + _gauss(y, -1.32, 0.08, 0.06),
        0.0,
        None,
    )
    b4p_norm[y > 4.05] = 0.0
    b4p_cdw[y > 4.05] = 0.0
    b4p_norm[y < -5.48] = 0.0
    b4p_cdw[y < -5.48] = 0.0

    # ── Right side: 组分 B (4s, ×2) (green, near x=0) ──
    b4s_norm = _build_profile(
        y,
        [
            (-5.45, 0.00),
            (-5.10, 0.06),
            (-4.40, 0.12),
            (-3.40, 0.14),
            (-2.30, 0.11),
            (-1.20, 0.08),
            (-0.30, 0.05),
            (0.60, 0.05),
            (1.60, 0.05),
            (2.25, 0.02),
            (2.55, 0.10),
            (3.05, 0.17),
            (3.55, 0.20),
            (3.85, 0.11),
            (4.06, 0.00),
        ],
    )
    b4s_cdw = np.clip(b4s_norm + _gauss(y, 3.55, 0.09, 0.02), 0.0, None)

    return y, a3d_norm, a3d_cdw, a4s_norm, a4s_cdw, b4p_norm, b4p_cdw, b4s_norm, b4s_cdw


def _resolve_colors():
    """Return default Nature Physics palette, or recolored palette when env overrides are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap and not (env_pal or env_custom):
        cmap = plt.get_cmap(env_cmap)
        c_left = mcolors.to_hex(cmap(0.18))
        c_right = mcolors.to_hex(cmap(0.82))
        c_lyel = mcolors.to_hex(cmap(0.38))
        c_rgrn = mcolors.to_hex(cmap(0.62))
        c_olive = mcolors.to_hex(cmap(0.45))
        c_teal = mcolors.to_hex(cmap(0.92))
        return {
            "left_hi": c_left,
            "left_lo": mcolors.to_hex(0.85 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.15 * np.array(mcolors.to_rgb(c_left))),
            "left_line": c_left,
            "left_bar": c_left,
            "right_hi": c_right,
            "right_lo": mcolors.to_hex(0.85 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.15 * np.array(mcolors.to_rgb(c_right))),
            "right_line": c_right,
            "right_bar": c_teal,
            "lyel_fill": c_lyel,
            "lyel_line": mcolors.to_hex(0.75 * np.array(mcolors.to_rgb(c_lyel))),
            "rgrn_fill": c_rgrn,
            "rgrn_line": mcolors.to_hex(0.70 * np.array(mcolors.to_rgb(c_rgrn))),
            "olive_bar": c_olive,
            "olive_arrow": c_olive,
            "blue_arrow": c_teal,
            "legend_fill": "#ABADA9",
            "legend_line": "#4A4A4A",
        }

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_left = pal[0]
        c_right = pal[1]
        c_lyel = pal[2]
        c_rgrn = pal[3]
        c_olive = pal[4]
        c_teal = pal[5]
        return {
            "left_hi": c_left,
            "left_lo": mcolors.to_hex(0.84 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.16 * np.array(mcolors.to_rgb(c_left))),
            "left_line": mcolors.to_hex(0.82 * np.array(mcolors.to_rgb(c_left))),
            "left_bar": c_left,
            "right_hi": c_right,
            "right_lo": mcolors.to_hex(0.84 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.16 * np.array(mcolors.to_rgb(c_right))),
            "right_line": mcolors.to_hex(0.82 * np.array(mcolors.to_rgb(c_right))),
            "right_bar": c_teal,
            "lyel_fill": c_lyel,
            "lyel_line": mcolors.to_hex(0.75 * np.array(mcolors.to_rgb(c_lyel))),
            "rgrn_fill": c_rgrn,
            "rgrn_line": mcolors.to_hex(0.72 * np.array(mcolors.to_rgb(c_rgrn))),
            "olive_bar": c_olive,
            "olive_arrow": c_olive,
            "blue_arrow": c_teal,
            "legend_fill": "#ABADA9",
            "legend_line": "#4A4A4A",
        }

    # Exact reference palette (Nature Physics d08900)
    return {
        "left_hi": "#A83336",
        "left_lo": "#F6ECEA",
        "left_line": "#8D1F25",
        "left_bar": "#991221",
        "right_hi": "#6E96CE",
        "right_lo": "#E2E9F6",
        "right_line": "#2D5F9E",
        "right_bar": "#016699",
        "lyel_fill": "#F4EBA8",
        "lyel_line": "#CCB01D",
        "rgrn_fill": "#88C79F",
        "rgrn_line": "#297A48",
        "olive_bar": "#5D632C",
        "olive_arrow": "#5D632C",
        "blue_arrow": "#2A6B9C",
        "legend_fill": "#ABADA9",
        "legend_line": "#4D4D4D",
    }


def _add_horizontal_gradient_fill(ax, y, x_vals, x_edge, c_near_zero, c_far, alpha=0.92, zorder=2):
    """Fill curve between x=0 and x=x_vals with a smooth horizontal color gradient."""
    if x_edge < 0:
        verts = np.vstack([np.column_stack([x_vals, y]), np.array([[0.0, y[-1]], [0.0, y[0]]])])
        grad = np.linspace(0.0, 1.0, 256)[None, :]
        rgb0 = np.array(mcolors.to_rgb(c_far))
        rgb1 = np.array(mcolors.to_rgb(c_near_zero))
        img = (1.0 - grad[:, :, None]) * rgb0 + grad[:, :, None] * rgb1
        extent = [x_edge, 0.0, float(y.min()), float(y.max())]
    else:
        verts = np.vstack([np.column_stack([x_vals, y]), np.array([[0.0, y[-1]], [0.0, y[0]]])])
        grad = np.linspace(0.0, 1.0, 256)[None, :]
        rgb0 = np.array(mcolors.to_rgb(c_near_zero))
        rgb1 = np.array(mcolors.to_rgb(c_far))
        img = (1.0 - grad[:, :, None]) * rgb0 + grad[:, :, None] * rgb1
        extent = [0.0, x_edge, float(y.min()), float(y.max())]

    poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none", zorder=zorder)
    ax.add_patch(poly)
    im = ax.imshow(
        np.repeat(img, 4, axis=0),
        aspect="auto",
        extent=extent,
        origin="lower",
        interpolation="bicubic",
        alpha=alpha,
        zorder=zorder,
    )
    im.set_clip_path(poly)


def _add_gradient_arrow(
    ax,
    x_center,
    y_start,
    y_end,
    shaft_w,
    head_w,
    head_h,
    color_hex,
    max_alpha=0.72,
    zorder=5,
):
    """Draw a crisp vertical arrow fading smoothly from transparent at y_start to colored at y_end."""
    from matplotlib.path import Path as MplPath

    y_neck = y_end - head_h
    verts = np.array(
        [
            [x_center - shaft_w / 2, y_start],
            [x_center + shaft_w / 2, y_start],
            [x_center + shaft_w / 2, y_neck],
            [x_center + head_w / 2, y_neck],
            [x_center, y_end],
            [x_center - head_w / 2, y_neck],
            [x_center - shaft_w / 2, y_neck],
        ],
        dtype=float,
    )

    # Rasterize arrow mask directly into RGBA with anti-aliased subpixel sampling
    # so clip_on=False outside the axes spine always renders exact shaft + triangular head.
    x0 = x_center - head_w / 2
    x1 = x_center + head_w / 2
    nx, ny = 240, 640
    # 2x2 subpixel anti-aliasing
    sub_offsets = [(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)]
    dx = (x1 - x0) / nx
    dy = (y_end - y_start) / ny
    xs_base = np.linspace(x0 + 0.5 * dx, x1 - 0.5 * dx, nx)
    ys_base = np.linspace(y_start + 0.5 * dy, y_end - 0.5 * dy, ny)
    path = MplPath(verts)
    coverage = np.zeros((ny, nx), dtype=float)
    for ox, oy in sub_offsets:
        gx, gy = np.meshgrid(xs_base + ox * dx, ys_base + oy * dy)
        pts = np.column_stack([gx.ravel(), gy.ravel()])
        coverage += path.contains_points(pts).reshape(ny, nx)
    coverage /= len(sub_offsets)

    rgb = np.array(mcolors.to_rgb(color_hex))
    t = np.linspace(0.0, 1.0, ny) ** 1.15
    rgba = np.zeros((ny, nx, 4), dtype=float)
    rgba[:, :, :3] = rgb[None, None, :]
    rgba[:, :, 3] = coverage * (t * max_alpha)[:, None]

    ax.imshow(
        rgba,
        aspect="auto",
        extent=[x0, x1, y_start, y_end],
        origin="lower",
        interpolation="bilinear",
        clip_on=False,
        zorder=zorder,
    )


def _draw_circled_num(ax, x, y, num_str, fontsize=10.0, zorder=8):
    ax.text(
        x,
        y,
        num_str,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="normal",
        color="#222222",
        bbox=dict(boxstyle="circle,pad=0.14", facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.8),
        clip_on=False,
        zorder=zorder,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    (
        y,
        a3d_norm,
        a3d_cdw,
        a4s_norm,
        a4s_cdw,
        b4p_norm,
        b4p_cdw,
        b4s_norm,
        b4s_cdw,
    ) = _make_dos_data()

    fig = plt.figure(figsize=(5.56, 8.66), facecolor="#FFFFFF")
    # Exact frame placement measured from 556x866 reference:
    # left=0.155, bottom=0.169, width=0.770, height=0.702
    ax = fig.add_axes([0.155, 0.169, 0.770, 0.702], facecolor="#FFFFFF")

    xlim = (-6.50, 4.20)
    ylim = (-5.65, 4.35)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # ── Filled Normal DOS with smooth horizontal gradients ──
    _add_horizontal_gradient_fill(ax, y, -a3d_norm, -6.35, c["left_lo"], c["left_hi"], alpha=0.92, zorder=2)
    _add_horizontal_gradient_fill(ax, y, b4p_norm, 3.75, c["right_lo"], c["right_hi"], alpha=0.90, zorder=2)

    # ── Secondary s-band fills overlaid near x = 0 ──
    ax.fill_betweenx(y, -a4s_norm, 0.0, facecolor=c["lyel_fill"], edgecolor="none", alpha=0.92, zorder=3)
    ax.fill_betweenx(y, 0.0, b4s_norm, facecolor=c["rgrn_fill"], edgecolor="none", alpha=0.90, zorder=3)

    # ── Overlaid CDW (调制态) solid outlines ──
    ax.plot(-a3d_cdw, y, color=c["left_line"], linewidth=0.95, zorder=4)
    ax.plot(-a4s_cdw, y, color=c["lyel_line"], linewidth=0.80, zorder=4)
    ax.plot(b4p_cdw, y, color=c["right_line"], linewidth=0.95, zorder=4)
    ax.plot(b4s_cdw, y, color=c["rgrn_line"], linewidth=0.80, zorder=4)

    # ── Central x = 0 dividing line & inline y-ticks ──
    ax.plot([0.0, 0.0], [ylim[0], ylim[1]], color="#222222", linewidth=0.95, zorder=6)
    yticks = [4, 2, 0, -2, -4]
    for yt in yticks:
        ax.plot([0.0, 0.16], [yt, yt], color="#222222", linewidth=0.95, zorder=7)
        yt_label = f"${yt}$" if yt >= 0 else f"$-{abs(yt)}$"
        y_text = yt + (0.04 if yt in (4, 2) else 0.0)
        x_text = 0.25 if yt in (4, 2) else 0.30
        ax.text(
            x_text,
            y_text,
            yt_label,
            ha="left",
            va="center",
            fontsize=11.0,
            color="#111111",
            zorder=7,
        )

    # ── Top axis ticks (inward) & labels ──
    top_ticks = [-6, -4, -2, 0, 2, 4]
    top_labels = ["6", "4", "2", "0", "2", "4"]
    ax.xaxis.tick_top()
    ax.set_xticks(top_ticks)
    ax.set_xticklabels(top_labels, fontsize=11.5, color="#111111")
    ax.tick_params(axis="x", which="major", top=True, bottom=False, direction="in", length=7.0, width=0.95, pad=6)
    ax.set_yticks([])

    # Outer rectangular box spines
    for side in ("top", "bottom", "left", "right"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_linewidth(0.95)
        ax.spines[side].set_color("#222222")

    # ── Titles & Panel Label ──
    fig.text(0.068, 0.922, "c", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.540, 0.922, "态密度（任意单位）", fontsize=13.5, ha="center", va="center", color="#111111")
    fig.text(0.088, 0.520, r"相对能量 $E - E_{\mathrm{F}}$ (eV)", fontsize=12.5, rotation=90, ha="center", va="center", color="#111111")

    # ── Compact Custom Legend (top-left inside box) ──
    ax.add_patch(Rectangle((-5.80, 3.60), 1.02, 0.24, facecolor=c["legend_fill"], edgecolor="none", zorder=7))
    ax.text(-4.48, 3.72, "常规态", fontsize=11.5, ha="left", va="center", color="#111111", zorder=7)
    ax.plot([-5.80, -4.78], [3.16, 3.16], color=c["legend_line"], linewidth=1.2, zorder=7)
    ax.text(-4.48, 3.16, "调制态", fontsize=11.5, ha="left", va="center", color="#111111", zorder=7)

    # ── Bottom Core-Level Bars (outside bottom spine) ──
    # Left bar: 能级 A-3p
    bar_a_y = -6.18
    ax.add_patch(
        Rectangle((-4.72, bar_a_y), 2.26, 0.23, facecolor=c["left_bar"], edgecolor="none", clip_on=False, zorder=6)
    )
    ax.text(-4.92, bar_a_y + 0.115, r"能级 A-$3p$", fontsize=11.0, ha="right", va="center", color="#111111", clip_on=False)

    # Right upper bar: 能级 B-3d5/2
    bar_b1_y = -6.68
    ax.add_patch(
        Rectangle((1.90, bar_b1_y), 2.28, 0.14, facecolor=c["olive_bar"], edgecolor="none", clip_on=False, zorder=6)
    )
    ax.text(1.58, bar_b1_y + 0.15, r"能级 B-$3d_{5/2}$", fontsize=10.5, ha="right", va="center", color="#111111", clip_on=False)

    # Right lower bar: 能级 B-3d3/2
    bar_b2_y = -6.98
    ax.add_patch(
        Rectangle((1.90, bar_b2_y), 2.28, 0.14, facecolor=c["right_bar"], edgecolor="none", clip_on=False, zorder=6)
    )
    ax.text(1.58, bar_b2_y - 0.04, r"能级 B-$3d_{3/2}$", fontsize=10.5, ha="right", va="center", color="#111111", clip_on=False)

    # ── Vertical Gradient Transition Arrows (1–5) ──
    _add_gradient_arrow(ax, -3.59, bar_a_y + 0.24, 2.30, shaft_w=0.56, head_w=1.22, head_h=0.98, color_hex=c["left_bar"], max_alpha=0.72, zorder=5)
    _add_gradient_arrow(ax, 2.08, bar_b1_y + 0.15, 1.40, shaft_w=0.14, head_w=0.42, head_h=0.40, color_hex=c["olive_arrow"], max_alpha=0.78, zorder=5)
    _add_gradient_arrow(ax, 2.63, bar_b2_y + 0.15, 1.40, shaft_w=0.14, head_w=0.42, head_h=0.40, color_hex=c["blue_arrow"], max_alpha=0.78, zorder=5)
    _add_gradient_arrow(ax, 3.18, bar_b1_y + 0.15, 3.16, shaft_w=0.14, head_w=0.42, head_h=0.40, color_hex=c["olive_arrow"], max_alpha=0.78, zorder=5)
    _add_gradient_arrow(ax, 3.73, bar_b2_y + 0.15, 3.16, shaft_w=0.14, head_w=0.42, head_h=0.40, color_hex=c["blue_arrow"], max_alpha=0.78, zorder=5)

    # Circled numbers (drawn with crisp circular patch borders)
    _draw_circled_num(ax, -3.59, 2.58, "1", fontsize=10.0)
    _draw_circled_num(ax, 2.08, 1.72, "2", fontsize=9.2)
    _draw_circled_num(ax, 2.63, 1.72, "3", fontsize=9.2)
    _draw_circled_num(ax, 3.18, 3.48, "4", fontsize=9.2)
    _draw_circled_num(ax, 3.73, 3.48, "5", fontsize=9.2)

    # ── Curve Annotations & Leader Lines ──
    # 右上：组分 B (4s, ×2)
    ax.plot([0.14, 1.04], [3.55, 3.80], color="#222222", linewidth=0.85, zorder=7)
    ax.text(1.10, 3.82, r"组分 B ($4s$,$\times 2$)", fontsize=9.8, ha="left", va="center", color="#111111", zorder=8)

    # 右中：组分 B (4p) with two short leader lines
    ax.plot([0.52, 1.08], [2.72, 2.40], color="#222222", linewidth=0.85, zorder=7)
    ax.plot([0.62, 1.08], [1.74, 2.15], color="#222222", linewidth=0.85, zorder=7)
    ax.text(1.14, 2.28, r"组分 B ($4p$)", fontsize=10.5, ha="left", va="center", color="#111111", zorder=8)

    # 左中下：组分 A (3d)
    ax.plot([-1.06, -1.62], [-2.52, -2.92], color="#222222", linewidth=0.85, zorder=7)
    ax.text(-1.35, -3.14, r"组分 A ($3d$)", fontsize=10.5, ha="right", va="center", color="#111111", zorder=8)

    # 左下：组分 A (4s, ×2)
    ax.plot([-0.22, -0.78], [-4.52, -4.92], color="#222222", linewidth=0.85, zorder=7)
    ax.text(-0.82, -5.06, r"组分 A ($4s$,$\times 2$)", fontsize=9.8, ha="right", va="center", color="#111111", zorder=8)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
