import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        cols = get_palette("auto")
        if cols and len(cols) >= 2:
            return LinearSegmentedColormap.from_list("custom_pal", cols[:6], N=256)
    # Exact 11-stop colormap sampled from the reference colorbar
    ref_stops = [
        "#473F99",
        "#5059A7",
        "#5068B1",
        "#4B86C6",
        "#11AADF",
        "#19BCB6",
        "#58BE83",
        "#9DC942",
        "#E8BA2B",
        "#FBD32F",
        "#F3EB2A",
    ]
    return LinearSegmentedColormap.from_list("ref_parula", ref_stops, N=512)


def _catmull_rom(pts, n_per_seg=40):
    pts = np.asarray(pts, dtype=float)
    if len(pts) < 3:
        return pts[:, 0], pts[:, 1]
    # Extrapolate endpoints linearly for smooth natural tangents
    p0 = 2 * pts[0] - pts[1]
    pn = 2 * pts[-1] - pts[-2]
    ext = np.vstack([p0, pts, pn])
    xs, ys = [], []
    for i in range(1, len(ext) - 2):
        P0, P1, P2, P3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        t = np.linspace(0, 1, n_per_seg, endpoint=(i == len(ext) - 3))
        t2 = t * t
        t3 = t2 * t
        xy = 0.5 * (
            (2 * P1)
            + (-P0 + P2) * t[:, None]
            + (2 * P0 - 5 * P1 + 4 * P2 - P3) * t2[:, None]
            + (-P0 + 3 * P1 - 3 * P2 + P3) * t3[:, None]
        )
        xs.append(xy[:, 0])
        ys.append(xy[:, 1])
    return np.concatenate(xs), np.concatenate(ys)


def _add_arrow_on_curve(ax, x, y, frac, color, size=10.5, lw=1.6, zorder=8):
    # Compute cumulative arc length
    dx = np.diff(x)
    dy = np.diff(y)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(dx, dy))])
    target = frac * s[-1]
    idx = int(np.searchsorted(s, target))
    idx = max(1, min(idx, len(x) - 2))
    # Use a small symmetric tangent window for crisp direction
    i0 = max(0, idx - 4)
    i1 = min(len(x) - 1, idx + 4)
    tx, ty = x[i1] - x[i0], y[i1] - y[i0]
    norm = np.hypot(tx, ty) + 1e-12
    tx, ty = tx / norm, ty / norm
    dt = 0.04
    ax.annotate(
        "",
        xy=(x[idx] + tx * dt, y[idx] + ty * dt),
        xytext=(x[idx] - tx * dt, y[idx] - ty * dt),
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=lw,
            mutation_scale=size,
            shrinkA=0,
            shrinkB=0,
            joinstyle="miter",
        ),
        zorder=zorder,
    )


def _compute_slab_field(x_min, x_max, y_min, y_max, cx, half_w=0.94, nx=520, ny=300):
    xs = np.linspace(x_min, x_max, nx)
    ys = np.linspace(y_min, y_max, ny)
    X, Y = np.meshgrid(xs, ys)
    xi = X - cx
    d = y_max - Y  # depth below top surface of slab (>= 0)

    # Analytic 2D field magnitude of a vertically magnetized finite strip
    # hovering just above the substrate surface (gives flat-topped bright dome
    # and smooth rounded shoulders).
    h1 = 0.68
    h2 = 1.38
    bx = 0.5 * np.log(((xi + half_w) ** 2 + (d + h1) ** 2) / ((xi - half_w) ** 2 + (d + h1) ** 2))
    bx -= 0.5 * np.log(((xi + half_w) ** 2 + (d + h2) ** 2) / ((xi - half_w) ** 2 + (d + h2) ** 2))
    by = np.arctan((xi + half_w) / (d + h1)) - np.arctan((xi - half_w) / (d + h1))
    by -= np.arctan((xi + half_w) / (d + h2)) - np.arctan((xi - half_w) / (d + h2))
    mag = np.hypot(bx, by)
    mag = mag / (mag.max() + 1e-12)

    # Rich flat-topped yellow plateau transitioning into deep indigo-blue corners
    field = np.clip(np.power(mag, 0.96) * 1.24, 0.0, 1.0)
    field = 0.05 + 0.95 * field
    return np.clip(field, 0.0, 1.0)


def _compute_plate_field(nx=240, ny=60):
    u = np.linspace(-1.0, 1.0, nx)
    v = np.linspace(-1.0, 1.0, ny)
    U, V = np.meshgrid(u, v)

    # Base teal-green interior (~0.56-0.68) with soft brighter yellow-orange lobes
    # near upper left/right corners and gentle vertical gradient
    val = 0.56 + 0.11 * (0.5 * (V + 1.0)) + 0.12 * np.exp(-((np.abs(U) - 0.68) / 0.28) ** 2 - ((V - 0.45) / 0.55) ** 2)
    # Slight softening toward center-bottom
    val -= 0.04 * np.exp(-(U / 0.45) ** 2 - ((V + 0.25) / 0.55) ** 2)

    # Thin deep-blue/purple edge border along top, bottom, and sides
    edge_v = np.exp(-((1.0 - np.abs(V)) / 0.14) ** 2)
    edge_u = np.exp(-((1.0 - np.abs(U)) / 0.045) ** 2)
    edge = np.maximum(edge_v, edge_u * 0.85)
    val = val * (1.0 - 0.84 * edge) + 0.08 * edge
    return np.clip(val, 0.0, 1.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap()
    line_color = "#919396"
    cx = 3.665

    # Exact aspect ratio 707 x 770 -> coordinate system 7.07 x 7.70
    W, H = 7.07, 7.70
    fig = plt.figure(figsize=(5.656, 6.16), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Anchor canvas frame (#FEFEFE so bbox_inches="tight" preserves exact 707x770 margins)
    ax.add_patch(patches.Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="#FEFEFE", linewidth=0.5, zorder=0))

    # --- 1. Lower slab heatmap ---
    slab_x0, slab_x1 = 0.67, 6.66
    slab_y0, slab_y1 = 1.51, 4.47
    slab_data = _compute_slab_field(slab_x0, slab_x1, slab_y0, slab_y1, cx)
    ax.imshow(
        slab_data,
        extent=(slab_x0, slab_x1, slab_y0, slab_y1),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # Crisp thin interface border along top edge of slab
    ax.plot([slab_x0, slab_x1], [slab_y1, slab_y1], color="#5B61AA", lw=1.6, zorder=2, solid_capstyle="butt")

    # --- 2. Upper rectangular plate heatmap & dashed border ---
    rx0, rx1 = 2.725, 4.605
    ry0, ry1 = 5.25, 5.565
    plate_data = _compute_plate_field()
    ax.imshow(
        plate_data,
        extent=(rx0, rx1, ry0, ry1),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
        zorder=4,
    )

    # Solid faint indigo inner rim + bold black dashed outer border
    ax.add_patch(
        patches.Rectangle(
            (rx0, ry0),
            rx1 - rx0,
            ry1 - ry0,
            facecolor="none",
            edgecolor="#4353A3",
            linewidth=1.1,
            zorder=5,
        )
    )
    ax.add_patch(
        patches.Rectangle(
            (rx0, ry0),
            rx1 - rx0,
            ry1 - ry0,
            facecolor="none",
            edgecolor="#1B1D21",
            linewidth=2.2,
            linestyle=(0, (2.2, 2.0)),
            zorder=6,
        )
    )

    # --- 3. Symmetric field lines & arrows ---
    lw_line = 1.9

    # (a) Center vertical line (drawn continuously on top of plate)
    y_bot_arr = np.linspace(slab_y0, slab_y1, 100)
    y_top_arr = np.linspace(ry1, 7.28, 100)
    ax.plot([cx, cx], [slab_y0, 7.28], color=line_color, lw=lw_line, solid_capstyle="butt", zorder=7)
    _add_arrow_on_curve(ax, np.full_like(y_bot_arr, cx), y_bot_arr, frac=0.68, color=line_color, size=11, lw=1.4, zorder=8)
    _add_arrow_on_curve(ax, np.full_like(y_top_arr, cx), y_top_arr, frac=0.45, color=line_color, size=11, lw=1.4, zorder=8)

    # Helper to draw mirrored curve pairs
    def draw_mirrored(pts_left, arrow_frac=None, zorder=3, arrow_size=11):
        pts_left = np.asarray(pts_left, dtype=float)
        xl, yl = _catmull_rom(pts_left, n_per_seg=45)
        xr = 2.0 * cx - xl
        yr = yl
        ax.plot(xl, yl, color=line_color, lw=lw_line, solid_capstyle="round", zorder=zorder)
        ax.plot(xr, yr, color=line_color, lw=lw_line, solid_capstyle="round", zorder=zorder)
        if arrow_frac is not None:
            _add_arrow_on_curve(ax, xl, yl, arrow_frac, color=line_color, size=arrow_size, lw=1.4, zorder=zorder + 1)
            _add_arrow_on_curve(ax, xr, yr, arrow_frac, color=line_color, size=arrow_size, lw=1.4, zorder=zorder + 1)

    # (b) Inner open lines: slab bottom edge -> interface -> bottom of plate
    inner_left = [
        (2.22, 1.51),
        (2.60, 2.25),
        (3.04, 3.05),
        (3.38, 3.80),
        (3.47, 4.30),
        (3.46, 4.66),
        (3.40, 5.00),
        (3.33, 5.26),
    ]
    draw_mirrored(inner_left, arrow_frac=0.66, zorder=3, arrow_size=11)

    # (c) Outer open lines: slab side edge -> interface -> bottom of plate
    outer_left = [
        (0.67, 2.40),
        (1.38, 2.66),
        (2.08, 3.05),
        (2.66, 3.55),
        (3.06, 4.02),
        (3.26, 4.38),
        (3.28, 4.70),
        (3.22, 5.03),
        (3.13, 5.26),
    ]
    draw_mirrored(outer_left, arrow_frac=0.71, zorder=3, arrow_size=11)

    # (d) Upper exit open lines: top of plate -> top boundary
    top_exit_left = [
        (3.23, 5.56),
        (3.19, 5.88),
        (3.08, 6.20),
        (2.86, 6.58),
        (2.54, 6.96),
        (2.14, 7.28),
    ]
    draw_mirrored(top_exit_left, arrow_frac=0.44, zorder=7, arrow_size=11)

    # (e) Closed side loops (left: counter-clockwise; right: clockwise)
    loop_left = [
        (2.90, 5.56),
        (2.70, 5.83),
        (2.34, 5.96),
        (1.90, 5.83),
        (1.63, 5.47),
        (1.54, 5.02),
        (1.69, 4.52),
        (1.96, 4.36),
        (2.32, 4.35),
        (2.62, 4.44),
        (2.84, 4.72),
        (2.92, 5.02),
        (2.75, 5.26),
    ]
    # Add arrows at top crest (pointing left) and slab top (pointing right)
    xl, yl = _catmull_rom(loop_left, n_per_seg=45)
    xr = 2.0 * cx - xl
    yr = yl
    ax.plot(xl, yl, color=line_color, lw=lw_line, solid_capstyle="round", zorder=7)
    ax.plot(xr, yr, color=line_color, lw=lw_line, solid_capstyle="round", zorder=7)
    _add_arrow_on_curve(ax, xl, yl, 0.145, color=line_color, size=10.5, lw=1.4, zorder=8)
    _add_arrow_on_curve(ax, xl, yl, 0.59, color=line_color, size=10.5, lw=1.4, zorder=8)
    _add_arrow_on_curve(ax, xr, yr, 0.145, color=line_color, size=10.5, lw=1.4, zorder=8)
    _add_arrow_on_curve(ax, xr, yr, 0.59, color=line_color, size=10.5, lw=1.4, zorder=8)

    # Tiny gray corner anchor rings at the bottom-left and bottom-right corners of the plate
    for cx_ring in (rx0 + 0.015, rx1 - 0.015):
        ax.add_patch(
            patches.Ellipse(
                (cx_ring, ry0 + 0.03),
                width=0.10,
                height=0.075,
                facecolor="none",
                edgecolor=line_color,
                linewidth=1.7,
                zorder=8,
            )
        )

    # --- 4. Labels ---
    ax.text(0.52, 7.12, "g", fontsize=21, fontweight="bold", color="#1A1A1A", ha="center", va="center", zorder=9)
    ax.text(3.84, 6.96, "g", fontsize=14.5, fontweight="bold", color="#1A1A1A", ha="left", va="center", zorder=9)

    # --- 5. Colorbar ---
    cb_x0, cb_x1 = 1.78, 5.56
    cb_y0, cb_y1 = 0.80, 0.98
    cb_grad = np.linspace(0.0, 1.0, 512)[None, :]
    ax.imshow(
        cb_grad,
        extent=(cb_x0, cb_x1, cb_y0, cb_y1),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        zorder=3,
    )
    ax.add_patch(
        patches.Rectangle(
            (cb_x0, cb_y0),
            cb_x1 - cb_x0,
            cb_y1 - cb_y0,
            facecolor="none",
            edgecolor="#222222",
            linewidth=0.95,
            zorder=4,
        )
    )
    # Center top tick mark inside colorbar
    cb_mid = 0.5 * (cb_x0 + cb_x1)
    ax.plot([cb_mid, cb_mid], [cb_y1 - 0.065, cb_y1], color="#222222", lw=0.95, zorder=5)

    # Colorbar labels (localized Chinese for Maximum, exact math notation for Pd bar)
    label_y = 0.49
    ax.text(cb_x0, label_y, "0", fontsize=12.5, color="#1A1A1A", ha="center", va="center", zorder=5)
    ax.text(cb_mid, label_y - 0.01, r"$\overline{Pd}$", fontsize=13.5, color="#1A1A1A", ha="center", va="center", zorder=5)
    ax.text(cb_x1, label_y, "最大值", fontsize=12.0, color="#1A1A1A", ha="center", va="center", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
