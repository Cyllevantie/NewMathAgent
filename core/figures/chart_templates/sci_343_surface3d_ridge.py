import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap
from mpl_toolkits.mplot3d import proj3d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return surface colormap, honoring NMA_FIG_CMAP / NMA_FIG_PALETTE hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        cols = get_palette("auto")
        if cols and len(cols) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_surf", cols[: min(len(cols), 6)], N=256)

    # Exact reference palette: vibrant forest green -> olive/mustard -> amber -> crimson -> pale peak highlight
    stops = [
        (0.00, "#245B24"),
        (0.08, "#2E752E"),
        (0.18, "#3F8E35"),
        (0.28, "#5A942B"),
        (0.39, "#928E1C"),
        (0.50, "#BF8D16"),
        (0.62, "#C45E14"),
        (0.75, "#A32716"),
        (0.88, "#831614"),
        (1.00, "#EEDAD3"),
    ]
    return LinearSegmentedColormap.from_list("water_ridge_ref", stops, N=256)


def _generate_hydrograph(n_x=200, n_y=108, seed=20240343):
    """Synthesize multi-year daily-like hydrological runoff surface (1973-2024, Oct-Sep)."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 12.0, n_x)  # 0=Oct 1, 12=Sep 30
    y = np.linspace(1973.0, 2024.0, n_y)
    X, Y = np.meshgrid(x, y)

    # Multi-year climate wetness profile mimicking California/western water years
    wet_years = [
        (1974.0, 0.72, 1.3),
        (1978.0, 0.92, 1.2),
        (1980.0, 0.95, 1.2),
        (1982.5, 1.08, 1.6),
        (1986.0, 0.88, 1.1),
        (1993.0, 0.78, 1.2),
        (1995.2, 0.96, 1.2),
        (1997.8, 1.06, 1.5),
        (2005.5, 0.84, 1.3),
        (2011.0, 0.76, 1.2),
        (2017.2, 0.98, 1.2),
        (2019.2, 0.85, 1.1),
        (2023.2, 0.94, 1.3),
    ]
    wetness = np.full(n_y, 0.28, dtype=float)
    for yr0, amp, sig in wet_years:
        wetness += amp * np.exp(-0.5 * ((y - yr0) / sig) ** 2)
    wetness = np.clip(wetness, 0.22, 1.25)
    wet_2d = wetness[:, None]

    # Seasonal envelope (wet Nov-Apr, dry May-Sep)
    seasonal = (
        0.55
        + 1.65 * np.exp(-0.5 * ((X - 3.6) / 1.95) ** 2)
        + 0.45 * np.exp(-0.5 * ((X - 5.9) / 1.45) ** 2)
    )

    # Fine wavy horizontal ridges across water years (signature texture on the green floor)
    raw_yr = rng.normal(0.0, 1.0, size=(n_y, n_x))
    # Lightly smooth along X so streaks follow the Month axis cleanly
    kx = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 11) ** 2))
    kx /= kx.sum()
    smooth_x = np.apply_along_axis(lambda r: np.convolve(r, kx, mode="same"), 1, raw_yr)
    # Subtle multi-year wave modulation
    ky = np.exp(-0.5 * (np.linspace(-2.0, 2.0, 5) ** 2))
    ky /= ky.sum()
    smooth_xy = np.apply_along_axis(lambda c: np.convolve(c, ky, mode="same"), 0, smooth_x)

    # Baseflow surface
    Z = (
        0.52
        + 0.80 * seasonal * (0.48 + 0.52 * wet_2d)
        + 0.72 * smooth_x * (0.35 + 0.45 * seasonal)
        + 0.88 * smooth_xy * (0.30 + 0.35 * wet_2d)
    )

    # Additional fine undulating dry-season ridges (May-Sep)
    ridge_phase = rng.uniform(0, 2 * np.pi, size=n_y)[:, None]
    dry_mask = 1.0 / (1.0 + np.exp(-(X - 5.2) * 1.4))
    Z += (0.28 * np.sin(1.4 * X + ridge_phase) + 0.20 * np.cos(0.75 * Y + 0.9 * X)) * dry_mask * 0.65

    # Sharp anisotropic storm spikes (concentrated in wet season Oct-Apr)
    def add_peak(cx, cy, amp, wx, wy, power=1.35):
        nonlocal Z
        ix0 = max(0, int((cx - 4.0 * wx) / 12.0 * (n_x - 1)))
        ix1 = min(n_x, int((cx + 4.0 * wx) / 12.0 * (n_x - 1)) + 2)
        iy0 = max(0, int((cy - 4.0 * wy - 1973.0) / 51.0 * (n_y - 1)))
        iy1 = min(n_y, int((cy + 4.0 * wy - 1973.0) / 51.0 * (n_y - 1)) + 2)
        if ix1 <= ix0 or iy1 <= iy0:
            return
        dx = np.abs(X[iy0:iy1, ix0:ix1] - cx) / wx
        dy = np.abs(Y[iy0:iy1, ix0:ix1] - cy) / wy
        r = np.sqrt(dx * dx + dy * dy)
        spike = amp * np.exp(-(r**power))
        Z[iy0:iy1, ix0:ix1] = np.maximum(Z[iy0:iy1, ix0:ix1], Z[iy0:iy1, ix0:ix1] * 0.35 + spike)

    # Major wet-season storm clusters
    for _ in range(520):
        # Mixture centered around Jan-Mar with tail into Nov-May
        cx = rng.normal(3.6, 1.85)
        if cx < 0.15 or cx > 7.6:
            continue
        cy = rng.uniform(1973.2, 2023.8)
        iy_idx = int(np.clip(round((cy - 1973.0) / 51.0 * (n_y - 1)), 0, n_y - 1))
        w_yr = wetness[iy_idx]
        s_fac = np.exp(-0.5 * ((cx - 3.4) / 2.15) ** 2)
        base_amp = rng.gamma(shape=2.1, scale=2.7) * (0.45 + 0.95 * w_yr) * (0.35 + 0.85 * s_fac)
        amp = float(np.clip(base_amp, 1.5, 22.8))
        wx = rng.uniform(0.16, 0.38)
        wy = rng.uniform(0.35, 0.76)
        pwr = rng.uniform(1.08, 1.48)
        add_peak(cx, cy, amp, wx, wy, pwr)

    # Hero foreground/midground/back sharp peaks echoing the reference silhouette
    hero_peaks = [
        # Early 1978-1986 prominent foreground ridges (Dec-Mar)
        (2.4, 1978.2, 16.5, 0.22, 0.48, 1.15),
        (3.8, 1978.6, 14.2, 0.24, 0.50, 1.15),
        (4.1, 1980.1, 21.8, 0.21, 0.46, 1.10),
        (3.5, 1980.6, 18.2, 0.24, 0.52, 1.15),
        (4.9, 1981.3, 19.4, 0.23, 0.48, 1.12),
        (2.1, 1982.4, 15.8, 0.22, 0.46, 1.15),
        (3.2, 1983.0, 22.6, 0.20, 0.45, 1.08),
        (4.6, 1983.2, 19.0, 0.22, 0.50, 1.12),
        (1.6, 1985.8, 13.8, 0.24, 0.50, 1.15),
        (3.9, 1986.1, 18.5, 0.22, 0.48, 1.12),
        # Mid 1993-1999 towering ridge line
        (2.2, 1993.1, 17.5, 0.21, 0.48, 1.10),
        (3.6, 1995.2, 22.0, 0.22, 0.46, 1.08),
        (4.4, 1995.6, 19.5, 0.23, 0.48, 1.12),
        (2.9, 1997.1, 21.2, 0.20, 0.46, 1.10),
        (3.9, 1998.2, 20.6, 0.22, 0.48, 1.10),
        (5.1, 1998.6, 16.0, 0.24, 0.50, 1.15),
        # Late 2005-2024 sharp jagged crest
        (3.1, 2005.6, 18.4, 0.22, 0.48, 1.12),
        (4.0, 2011.2, 17.0, 0.23, 0.48, 1.12),
        (2.7, 2017.1, 20.8, 0.22, 0.46, 1.10),
        (3.9, 2017.5, 19.2, 0.21, 0.48, 1.10),
        (2.4, 2019.2, 17.6, 0.22, 0.48, 1.12),
        (3.4, 2023.1, 20.4, 0.22, 0.46, 1.10),
        (4.5, 2023.4, 17.2, 0.22, 0.48, 1.12),
        # Signature autumn / early-season small peaks near Oct-Nov
        (0.55, 1974.5, 6.2, 0.20, 0.48, 1.15),
        (0.85, 1978.8, 5.8, 0.22, 0.45, 1.18),
        (1.05, 1984.5, 8.2, 0.20, 0.48, 1.15),
        # Signature isolated tall red spike in dry season (Jul/Aug ~2009-2010)
        (9.35, 2009.4, 18.8, 0.18, 0.42, 1.08),
        # Minor dry-season isolated ripples matching reference
        (6.45, 1979.3, 8.8, 0.19, 0.42, 1.12),
        (6.95, 1995.8, 7.6, 0.20, 0.44, 1.15),
        (10.85, 2022.8, 5.8, 0.20, 0.46, 1.15),
        (11.35, 2023.5, 4.9, 0.18, 0.42, 1.18),
    ]
    for cx, cy, amp, wx, wy, pwr in hero_peaks:
        add_peak(cx, cy, amp, wx, wy, pwr)

    # Small dry-season scattered bumps for organic texture
    for _ in range(95):
        cx = rng.uniform(5.8, 11.8)
        cy = rng.uniform(1973.5, 2023.5)
        amp = rng.uniform(1.0, 3.6)
        wx = rng.uniform(0.18, 0.40)
        wy = rng.uniform(0.45, 0.95)
        add_peak(cx, cy, amp, wx, wy, 1.35)

    Z = np.clip(Z, 0.0, 24.0)
    return X, Y, Z


def _draw_custom_axes(fig, ax, x_edge_y, y_edge_x, z_corner_x, z_corner_y):
    """Draw spotless custom 3D spines, outward ticks, tick labels, and titles."""
    spine_kw = dict(color="#111111", linewidth=0.85, solid_capstyle="butt", zorder=10)
    tick_kw = dict(color="#111111", linewidth=0.8, solid_capstyle="butt", zorder=10)

    # 1. Month axis (front-left edge: x in [0, 12], y = x_edge_y)
    ax.plot([0.0, 12.0], [x_edge_y, x_edge_y], [0.0, 0.0], **spine_kw)
    month_labels = ["10月", "11月", "12月", "1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月"]
    month_pos = np.linspace(0.5, 11.5, 12)
    tick_len_y = 1.45
    for xm, lbl in zip(month_pos, month_labels):
        ax.plot([xm, xm], [x_edge_y, x_edge_y - tick_len_y], [0.0, 0.0], **tick_kw)
        ax.text(
            xm - 0.15,
            x_edge_y - tick_len_y - 1.50,
            0.0,
            lbl,
            fontsize=7.6,
            color="#111111",
            ha="right",
            va="top",
        )
    ax.text(
        5.55,
        x_edge_y - 8.8,
        0.0,
        "月份",
        fontsize=10.5,
        color="#111111",
        ha="center",
        va="top",
    )

    # 2. Water year axis (front-right edge: y in [1973, 2024], x = y_edge_x)
    ax.plot([y_edge_x, y_edge_x], [1973.0, 2024.0], [0.0, 0.0], **spine_kw)
    year_ticks = [1973, 1979, 1984, 1990, 1996, 2001, 2007, 2013, 2018, 2024]
    tick_len_x = 0.55
    for yr in year_ticks:
        ax.plot([y_edge_x, y_edge_x + tick_len_x], [float(yr), float(yr)], [0.0, 0.0], **tick_kw)
        y_off = -1.25 if yr == 2024 else -0.25
        z_off = -1.4 if yr == 2024 else 0.0
        ax.text(
            y_edge_x + tick_len_x + 0.30,
            float(yr) + y_off,
            z_off,
            str(yr),
            fontsize=8.2,
            color="#111111",
            ha="left",
            va="top",
        )
    ax.text(
        y_edge_x + 3.55,
        1997.5,
        0.0,
        "水文年",
        fontsize=10.5,
        color="#111111",
        ha="left",
        va="center",
    )

    # 3. Z-axis (back-right corner at Sep, 2024)
    ax.plot([z_corner_x, z_corner_x], [z_corner_y, z_corner_y], [0.0, 24.0], **spine_kw)
    z_tick_x = 0.50
    for zv in [0, 12, 24]:
        ax.plot([z_corner_x, z_corner_x + z_tick_x], [z_corner_y, z_corner_y], [float(zv), float(zv)], **tick_kw)

    # Place Z-axis labels via exact 2D projection so bboxes reflect true screen positions (zero overlap)
    fig.canvas.draw()
    for zv in [0, 12, 24]:
        x2, y2, _ = proj3d.proj_transform(
            z_corner_x + z_tick_x + 0.34,
            z_corner_y + (0.35 if zv == 0 else 0.0),
            float(zv) + (0.9 if zv == 0 else 0.0),
            ax.get_proj(),
        )
        disp = ax.transData.transform((x2, y2))
        fx, fy = fig.transFigure.inverted().transform(disp)
        fig.text(
            fx,
            fy,
            str(zv),
            fontsize=8.4,
            color="#111111",
            ha="left",
            va="bottom" if zv == 0 else "center",
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    X, Y, Z = _generate_hydrograph()
    cmap = _build_colormap()

    # Directional hill-shading matching reference's crisp dark right shadows and vibrant lit left slopes
    ls = LightSource(azdeg=250, altdeg=42)
    norm_z = np.clip(Z / 24.0, 0.0, 1.0)
    base_rgb = cmap(norm_z)[..., :3]

    # Compute surface illumination intensity using finite-difference slopes
    # Adjust dx, dy scale to match 3D box aspect so lighting looks physically realistic
    dx = (X[0, 1] - X[0, 0]) / 12.0 * 1.42
    dy = (Y[1, 0] - Y[0, 0]) / 51.0 * 2.00
    dz_scale = 0.36 / 24.0
    illum = ls.hillshade(Z * dz_scale, vert_exag=2.9, dx=dx, dy=dy, fraction=1.0)

    # Blend lighting smoothly: rich forest-green floor, crisp right-face shadows, glowing peak tips
    shade_factor = 0.46 + 0.75 * illum[..., None]
    rgb = np.clip(base_rgb * shade_factor, 0.0, 1.0)

    # Subtle specular gleam on steep lit upper slopes
    spec = np.clip((illum - 0.72) / 0.28, 0.0, 1.0) * np.clip((norm_z - 0.50) / 0.50, 0.0, 1.0)
    rgb = np.clip(rgb + 0.26 * spec[..., None], 0.0, 1.0)

    facecolors = np.ones((Z.shape[0], Z.shape[1], 4), dtype=float)
    facecolors[..., :3] = rgb

    # Figure sized to match reference aspect ratio (1189x795 = 1.496)
    fig = plt.figure(figsize=(8.976, 6.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.08, 1.0, 0.84], projection="3d", facecolor="#FFFFFF")
    ax.set_proj_type("persp", focal_length=0.95)

    # Plot surface with zero gaps / seamless quads
    surf = ax.plot_surface(
        X,
        Y,
        Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        shade=False,
        antialiased=False,
        linewidth=0.0,
        edgecolor="none",
        rasterized=False,
    )
    surf.set_sort_zpos(0)

    # Clean axis bounds matching reference native framing
    ax.set_xlim(-0.5, 14.8)
    ax.set_ylim(1964.0, 2025.0)
    ax.set_zlim(0.0, 25.0)
    ax.set_box_aspect((1.42, 2.00, 0.36), zoom=1.34)
    ax.view_init(elev=29.5, azim=-60.0)
    ax.set_axis_off()

    # Draw custom clean axes, ticks, labels, titles
    _draw_custom_axes(fig, ax, x_edge_y=1972.1, y_edge_x=12.42, z_corner_x=12.55, z_corner_y=2024.0)

    # Top-left bold panel tag 'c' positioned to echo reference native layout
    fig.text(0.035, 0.79, "c", fontsize=19, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
