import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.ndimage import gaussian_filter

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
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        cols = list(get_palette("auto"))
        if len(cols) >= 3:
            return mcolors.LinearSegmentedColormap.from_list("nma_custom_hydro", cols[: min(8, len(cols))])
    # Default exact Nat Water hydrological elevation palette (rich green -> gold -> burnt orange -> dark crimson)
    stops = [
        (0.00, "#1A5628"),
        (0.09, "#2A6B30"),
        (0.18, "#478541"),
        (0.28, "#7FA133"),
        (0.39, "#C5A824"),
        (0.51, "#CE7D1B"),
        (0.64, "#B53D15"),
        (0.79, "#8E1D11"),
        (1.00, "#430B06"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("nat_water_hydro", stops)


def _generate_hydro_data(seed=202407):
    rng = np.random.default_rng(seed)
    n_years = 115  # 1910..2024
    n_steps = 120  # 10 samples per month, Oct..Sep
    years = np.arange(1910, 2025)
    m_pos = np.linspace(0.0, 11.0, n_steps)  # 0=Oct, 11=Sep

    # Seasonal baseline: low green in Oct-Nov and Jul-Sep, fuller winter-spring ridges Dec-Jun
    seasonal = (
        8.0
        + 24.0 * np.exp(-0.5 * ((m_pos - 4.1) / 2.2) ** 2)
        + 13.0 * np.exp(-0.5 * ((m_pos - 2.3) / 1.35) ** 2)
    )

    # Smooth inter-annual wetness factor (distinct wet/dry multi-year bands)
    raw_wet = rng.normal(0.0, 1.0, n_years)
    wet_factor = gaussian_filter(raw_wet, sigma=2.2)
    wet_factor = 1.0 + 0.36 * (wet_factor / (np.std(wet_factor) + 1e-9))
    wet_factor = np.clip(wet_factor, 0.56, 1.58)

    Z = np.zeros((n_years, n_steps), dtype=float)
    for i in range(n_years):
        base = seasonal * (0.68 + 0.44 * wet_factor[i])
        ripple = gaussian_filter(rng.normal(0.0, 1.0, n_steps), sigma=1.9)
        base = base + ripple * 4.2 * wet_factor[i]

        # Dense storm & snowmelt flood events across Nov-Jun (heavy Dec-Apr peaks)
        n_events = rng.integers(5, 10)
        for _ in range(n_events):
            center = rng.normal(4.0, 2.2)
            center = np.clip(center, 0.10, 10.1)
            season_mod = 1.08 if 1.2 <= center <= 5.8 else (0.72 if center < 7.0 else max(0.24, 0.72 - 0.16 * (center - 7.0)))
            amp = rng.gamma(shape=2.6, scale=18.5) * wet_factor[i] * season_mod
            width = rng.uniform(0.24, 0.85)
            dt = m_pos - center
            pulse = np.where(
                dt < 0,
                np.exp(-0.5 * (dt / (width * 0.68)) ** 2),
                np.exp(-dt / (width * 1.18)),
            )
            base += amp * pulse

        # Broad spring-snowmelt wave for rich golden/amber mid-slopes
        if rng.random() < 0.85:
            c2 = rng.uniform(2.6, 5.8)
            a2 = rng.uniform(18.0, 42.0) * wet_factor[i]
            w2 = rng.uniform(0.85, 1.65)
            base += a2 * np.exp(-0.5 * ((m_pos - c2) / w2) ** 2)

        Z[i, :] = base

    # Mild smoothing to preserve crisp mountain ridges
    Z = gaussian_filter(Z, sigma=(0.28, 0.55))

    # Craft rich, unmistakable peak profile in the last decade (2014..2024, indices -11..-1)
    idx_tail = np.arange(n_years - 11, n_years)
    Z[idx_tail[0]] = 6.0 + 26.0 * np.exp(-0.5 * ((m_pos - 3.6) / 1.4) ** 2) + 18.0 * np.exp(-0.5 * ((m_pos - 1.9) / 0.55) ** 2)
    Z[idx_tail[1]] = 8.0 + 48.0 * np.exp(-0.5 * ((m_pos - 2.6) / 0.52) ** 2) + 34.0 * np.exp(-0.5 * ((m_pos - 4.4) / 1.15) ** 2)
    Z[idx_tail[2]] = (
        9.0
        + 88.0 * np.where(m_pos < 1.85, np.exp(-0.5 * ((m_pos - 1.85) / 0.28) ** 2), np.exp(-(m_pos - 1.85) / 0.58))
        + 50.0 * np.exp(-0.5 * ((m_pos - 4.1) / 1.05) ** 2)
        + 16.0 * np.exp(-0.5 * ((m_pos - 6.6) / 0.95) ** 2)
    )
    Z[idx_tail[3]] = (
        10.0
        + 114.0 * np.where(m_pos < 2.95, np.exp(-0.5 * ((m_pos - 2.95) / 0.34) ** 2), np.exp(-(m_pos - 2.95) / 0.72))
        + 64.0 * np.exp(-0.5 * ((m_pos - 4.6) / 0.72) ** 2)
        + 32.0 * np.exp(-0.5 * ((m_pos - 6.2) / 0.85) ** 2)
    )
    Z[idx_tail[4]] = (
        7.5
        + 48.0 * np.exp(-0.5 * ((m_pos - 3.5) / 0.58) ** 2)
        + 38.0 * np.exp(-0.5 * ((m_pos - 5.1) / 0.75) ** 2)
    )
    Z[idx_tail[5]] = (
        8.5
        + 74.0 * np.exp(-0.5 * ((m_pos - 3.1) / 0.48) ** 2)
        + 52.0 * np.exp(-0.5 * ((m_pos - 4.9) / 0.82) ** 2)
    )
    Z[idx_tail[6]] = 5.5 + 24.0 * np.exp(-0.5 * ((m_pos - 4.2) / 1.5) ** 2) + 12.0 * np.exp(-0.5 * ((m_pos - 2.4) / 0.7) ** 2)
    Z[idx_tail[7]] = (
        8.5
        + 122.0 * np.where(m_pos < 3.65, np.exp(-0.5 * ((m_pos - 3.65) / 0.32) ** 2), np.exp(-(m_pos - 3.65) / 0.62))
        + 78.0 * np.exp(-0.5 * ((m_pos - 5.0) / 0.58) ** 2)
        + 34.0 * np.exp(-0.5 * ((m_pos - 6.6) / 0.78) ** 2)
    )
    Z[idx_tail[8]] = (
        7.5
        + 68.0 * np.exp(-0.5 * ((m_pos - 3.4) / 0.72) ** 2)
        + 56.0 * np.exp(-0.5 * ((m_pos - 5.2) / 0.82) ** 2)
        + 22.0 * np.exp(-0.5 * ((m_pos - 7.1) / 0.90) ** 2)
    )
    Z[idx_tail[9]] = (
        6.5
        + 58.0 * np.exp(-0.5 * ((m_pos - 4.0) / 0.56) ** 2)
        + 38.0 * np.exp(-0.5 * ((m_pos - 5.8) / 0.92) ** 2)
    )
    Z[idx_tail[10]] = (
        4.0
        + 28.0 * np.exp(-0.5 * ((m_pos - 3.8) / 0.95) ** 2)
        + 16.0 * np.exp(-0.5 * ((m_pos - 6.1) / 1.15) ** 2)
    )
    tail_noise = gaussian_filter(rng.normal(0.0, 2.8, (11, n_steps)), sigma=(0.0, 1.3))
    Z[idx_tail] = np.clip(Z[idx_tail] + tail_noise, 3.0, None)

    # Full history softly compressed at extreme upper tail so gold/amber/red bands stay lush and dense
    z_hist = Z[:-11]
    zh_p99 = np.percentile(z_hist, 99.3)
    zh_norm = np.clip((z_hist - z_hist.min()) / (zh_p99 - z_hist.min() + 1e-9), 0.0, 1.0)
    Z[:-11] = 1.0 + (zh_norm ** 0.88) * 135.0

    # Last decade exact range [3, 124]
    zt = Z[idx_tail]
    zt_min, zt_max = zt.min(), zt.max()
    Z[idx_tail] = 3.0 + (zt - zt_min) / (zt_max - zt_min) * 121.0
    Z = np.clip(Z, 1.0, 136.0)
    return years, m_pos, Z


def _shaded_colors(Z, cmap, vmin, vmax, gamma=0.74, z_scale=0.015, light_dir=(-0.58, -0.40, 0.70), shade_strength=0.45):
    norm = mcolors.PowerNorm(gamma=gamma, vmin=vmin, vmax=vmax)
    dz_dy, dz_dx = np.gradient(Z * z_scale)
    nx = -dz_dx
    ny = -dz_dy
    nz = np.ones_like(Z)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx /= nlen
    ny /= nlen
    nz /= nlen

    ld = np.array(light_dir, dtype=float)
    ld /= np.linalg.norm(ld)
    dot = nx * ld[0] + ny * ld[1] + nz * ld[2]
    intensity = np.clip((1.0 - shade_strength) + shade_strength * (0.42 + 1.02 * np.clip(dot, 0.0, 1.0)), 0.40, 1.18)

    rgba = cmap(norm(Z))
    rgb = np.clip(rgba[..., :3] * intensity[..., None], 0.0, 1.0)
    out = np.ones_like(rgba)
    out[..., :3] = rgb
    return out


def _draw_surface_back_to_front(ax, x, y, Z, face_colors_node, alpha=1.0, ridge_color="#1A1A1A", ridge_lw=0.42, ridge_alpha=0.65, ridge_stride=1):
    """Draw a smooth surface ribbon-by-ribbon from back (max y) to front (min y) for clean occlusion."""
    ny, nx = Z.shape
    polys = []
    fcols = []
    # Back-to-front along year axis y (since camera is at negative y)
    for i in range(ny - 2, -1, -1):
        y0, y1 = y[i], y[i + 1]
        for j in range(nx - 1):
            x0, x1 = x[j], x[j + 1]
            quad = [
                (x0, y0, Z[i, j]),
                (x1, y0, Z[i, j + 1]),
                (x1, y1, Z[i + 1, j + 1]),
                (x0, y1, Z[i + 1, j]),
            ]
            polys.append(quad)
            c = 0.25 * (
                face_colors_node[i, j]
                + face_colors_node[i, j + 1]
                + face_colors_node[i + 1, j + 1]
                + face_colors_node[i + 1, j]
            )
            fcols.append((c[0], c[1], c[2], alpha))

    coll = Poly3DCollection(polys, facecolors=fcols, edgecolors="none", linewidth=0.0, antialiased=False)
    coll.set_sort_zpos(0)
    ax.add_collection3d(coll)

    # Crisp dark ridge lines along each water year
    for i in range(ny - 1, -1, -ridge_stride):
        ax.plot(
            x,
            np.full_like(x, y[i]),
            Z[i, :],
            color=ridge_color,
            linewidth=ridge_lw,
            alpha=ridge_alpha,
            solid_capstyle="round",
            zorder=10,
        )


def _project_to_fig(fig, ax, x, y, z):
    x2, y2, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
    disp = ax.transData.transform((x2, y2))
    return fig.transFigure.inverted().transform(disp)


def _draw_offset_axes(
    fig,
    ax,
    x_min,
    x_max,
    y_min,
    y_max,
    z_min,
    z_max,
    month_ticks,
    month_labels,
    year_ticks,
    year_labels,
    z_ticks,
    z_labels,
    x_axis_gap=0.58,
    y_axis_gap=0.06,
    tick_len_x=0.35,
    tick_len_y=0.032,
    tick_len_z=0.38,
    month_label_offset=0.58,
    year_label_offset=0.045,
    month_title_offset=1.88,
    year_title_offset=0.145,
    z_tick_dx_fig=0.004,
    z_title_dx_fig=0.024,
    fs_tick=7.2,
    fs_title=9.0,
    axis_lw=0.75,
):
    lc = "#1F1F1F"
    # 1. Month X-axis (front edge, y = y_min - y_axis_gap)
    yy = y_min - y_axis_gap
    ax.plot([x_min, x_max], [yy, yy], [z_min, z_min], color=lc, lw=axis_lw)
    for tx, lbl in zip(month_ticks, month_labels):
        ax.plot([tx, tx], [yy, yy - tick_len_y], [z_min, z_min], color=lc, lw=axis_lw * 0.85)
        ax.text(
            tx,
            yy - tick_len_y - month_label_offset * y_axis_gap * 0.9,
            z_min,
            lbl,
            fontsize=fs_tick,
            color=lc,
            ha="right",
            va="top",
        )
    ax.text(
        0.5 * (x_min + x_max) - 0.5,
        yy - month_title_offset * y_axis_gap,
        z_min - 0.05 * (z_max - z_min),
        "月份",
        fontsize=fs_title,
        color=lc,
        ha="center",
        va="top",
    )

    # 2. Water year Y-axis (right edge, x = x_max + x_axis_gap)
    xx = x_max + x_axis_gap
    ax.plot([xx, xx], [y_min, y_max], [z_min, z_min], color=lc, lw=axis_lw)
    for ty, lbl in zip(year_ticks, year_labels):
        ax.plot([xx, xx + tick_len_x], [ty, ty], [z_min, z_min], color=lc, lw=axis_lw * 0.85)
        ax.text(
            xx + tick_len_x + year_label_offset * x_axis_gap * 2.5,
            ty,
            z_min - 0.03 * (z_max - z_min),
            lbl,
            fontsize=fs_tick,
            color=lc,
            ha="left",
            va="top" if lbl == "2024" else "center",
        )
    ax.text(
        xx + tick_len_x + year_title_offset * x_axis_gap * 14.0,
        0.5 * (y_min + y_max) - 0.03 * (y_max - y_min),
        z_min - 0.05 * (z_max - z_min),
        "水文年",
        fontsize=fs_title,
        color=lc,
        ha="left",
        va="center",
    )

    # 3. Discharge Z-axis (back-right corner; tick line in 3D, labels in exact projected 2D fig coords so zero overlap!)
    zx = x_max + x_axis_gap
    zy = y_max
    ax.plot([zx, zx], [zy, zy], [z_min, z_max], color=lc, lw=axis_lw)
    z_label_specs = []
    for tz, lbl in zip(z_ticks, z_labels):
        ax.plot([zx, zx + tick_len_z], [zy, zy], [tz, tz], color=lc, lw=axis_lw * 0.85)
        z_label_specs.append((zx + tick_len_z, zy, tz, lbl))

    return z_label_specs, (zx + tick_len_z, zy, 0.5 * (z_min + z_max), r"流量 ($\mathrm{m^3\,s^{-1}}$)", z_tick_dx_fig, z_title_dx_fig, fs_tick, fs_title, lc)


def _place_z_labels(fig, ax, z_label_specs, title_spec):
    _, _, _, title_txt, z_tick_dx_fig, z_title_dx_fig, fs_tick, fs_title, lc = title_spec
    for i, (x, y, z, lbl) in enumerate(z_label_specs):
        fx, fy = _project_to_fig(fig, ax, x, y, z)
        # Keep bottom z-tick label slightly above the last year label ('2024') so there is crisp daylight
        va = "bottom" if i == 0 else "center"
        dy_bump = 0.004 if i == 0 else 0.0
        fig.text(fx + z_tick_dx_fig, fy + dy_bump, lbl, fontsize=fs_tick, color=lc, ha="left", va=va)
    tx, ty, tz, _, _, _, _, _, _ = title_spec
    fx, fy = _project_to_fig(fig, ax, tx, ty, tz)
    fig.text(fx + z_title_dx_fig, fy, title_txt, fontsize=fs_title, color=lc, ha="left", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()
    years, m_pos, Z = _generate_hydro_data(seed=202407)
    months_cn = ["10月", "11月", "12月", "1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月"]
    m_ticks = np.arange(12, dtype=float)

    # Exact reference aspect ratio: 2314 / 943 = 2.4539
    fig = plt.figure(figsize=(13.5, 5.5), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # LEFT 3D PANEL: Full historical record 1910–2024 (opaque shaded)
    # ------------------------------------------------------------------
    ax1 = fig.add_axes([-0.02, 0.02, 0.57, 0.96], projection="3d", facecolor="none")
    ax1.set_axis_off()

    y1 = (years - 1910) / (2024 - 1910)
    colors_left = _shaded_colors(
        Z,
        cmap=cmap,
        vmin=0.0,
        vmax=128.0,
        gamma=0.74,
        z_scale=0.018,
        light_dir=(-0.60, -0.40, 0.69),
        shade_strength=0.46,
    )
    _draw_surface_back_to_front(
        ax1,
        m_pos,
        y1,
        Z,
        colors_left,
        alpha=1.0,
        ridge_color="#1A1510",
        ridge_lw=0.38,
        ridge_alpha=0.66,
        ridge_stride=1,
    )

    yt_vals = np.array([1910, 1923, 1935, 1948, 1961, 1973, 1986, 1999, 2011, 2024])
    y_ticks_left = (yt_vals - 1910) / (2024 - 1910)
    z1_specs, z1_title = _draw_offset_axes(
        fig,
        ax1,
        x_min=0.0,
        x_max=11.0,
        y_min=0.0,
        y_max=1.0,
        z_min=1.0,
        z_max=136.0,
        month_ticks=m_ticks,
        month_labels=months_cn,
        year_ticks=y_ticks_left,
        year_labels=[str(v) for v in yt_vals],
        z_ticks=[1.0, 69.0, 136.0],
        z_labels=["1", "69", "136"],
        x_axis_gap=0.52,
        y_axis_gap=0.036,
        tick_len_x=0.38,
        tick_len_y=0.022,
        tick_len_z=0.42,
        month_label_offset=0.75,
        year_label_offset=0.14,
        month_title_offset=3.20,
        year_title_offset=0.34,
        z_tick_dx_fig=0.004,
        z_title_dx_fig=0.024,
        fs_tick=6.8,
        fs_title=9.0,
        axis_lw=0.75,
    )

    ax1.set_xlim(-0.6, 13.8)
    ax1.set_ylim(-0.14, 1.06)
    ax1.set_zlim(-6.0, 144.0)
    ax1.set_box_aspect((1.05, 2.50, 0.45), zoom=1.28)
    ax1.view_init(elev=35, azim=-56)

    # ------------------------------------------------------------------
    # RIGHT 3D PANEL: Last decade 2014–2024 (semi-transparent + crisp ridges)
    # ------------------------------------------------------------------
    ax2 = fig.add_axes([0.52, -0.02, 0.47, 0.84], projection="3d", facecolor="none")
    ax2.set_axis_off()

    years_r = years[-11:]
    Z_r = Z[-11:, :]
    y2 = np.linspace(0.0, 1.0, len(years_r))

    colors_right = _shaded_colors(
        Z_r,
        cmap=cmap,
        vmin=0.0,
        vmax=124.0,
        gamma=0.76,
        z_scale=0.014,
        light_dir=(-0.55, -0.45, 0.70),
        shade_strength=0.32,
    )
    step = 2
    m_pos_r = m_pos[::step]
    Z_r_sub = Z_r[:, ::step]
    colors_right_sub = colors_right[:, ::step, :]

    _draw_surface_back_to_front(
        ax2,
        m_pos_r,
        y2,
        Z_r_sub,
        colors_right_sub,
        alpha=0.68,
        ridge_color="#23221E",
        ridge_lw=0.62,
        ridge_alpha=0.82,
        ridge_stride=1,
    )

    yt_r_vals = np.array([2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024])
    y_ticks_right = (yt_r_vals - 2014) / (2024 - 2014)
    z2_specs, z2_title = _draw_offset_axes(
        fig,
        ax2,
        x_min=0.0,
        x_max=11.0,
        y_min=0.0,
        y_max=1.0,
        z_min=3.0,
        z_max=124.0,
        month_ticks=m_ticks,
        month_labels=months_cn,
        year_ticks=y_ticks_right,
        year_labels=[str(v) for v in yt_r_vals],
        z_ticks=[3.0, 63.0, 124.0],
        z_labels=["3", "63", "124"],
        x_axis_gap=0.56,
        y_axis_gap=0.055,
        tick_len_x=0.40,
        tick_len_y=0.032,
        tick_len_z=0.42,
        month_label_offset=0.72,
        year_label_offset=0.14,
        month_title_offset=3.10,
        year_title_offset=0.35,
        z_tick_dx_fig=0.004,
        z_title_dx_fig=0.025,
        fs_tick=6.8,
        fs_title=9.0,
        axis_lw=0.75,
    )

    ax2.set_xlim(-0.6, 14.2)
    ax2.set_ylim(-0.20, 1.06)
    ax2.set_zlim(-6.0, 132.0)
    ax2.set_box_aspect((1.05, 1.48, 0.57), zoom=1.24)
    ax2.view_init(elev=30, azim=-56)

    # Render once so 3D projections are finalized before placing 2D Z-axis labels
    fig.canvas.draw()
    _place_z_labels(fig, ax1, z1_specs, z1_title)
    _place_z_labels(fig, ax2, z2_specs, z2_title)

    # ------------------------------------------------------------------
    # PANEL LABEL + TRANSITION ARROW ("近十年")
    # ------------------------------------------------------------------
    fig.text(0.032, 0.895, "b", fontsize=17, fontweight="bold", color="#111111", ha="left", va="center")

    arrow = FancyArrowPatch(
        posA=(0.515, 0.635),
        posB=(0.638, 0.415),
        transform=fig.transFigure,
        arrowstyle="Simple,tail_width=9.5,head_width=26,head_length=22",
        facecolor="#E5E6E5",
        edgecolor="none",
        alpha=0.90,
        zorder=5,
    )
    fig.add_artist(arrow)

    dx_in = (0.638 - 0.515) * 13.5
    dy_in = (0.415 - 0.635) * 5.5
    angle_deg = np.degrees(np.arctan2(dy_in, dx_in))
    fig.text(
        0.571,
        0.552,
        "近十年",
        fontsize=10.5,
        color="#7A7E7A",
        ha="center",
        va="center",
        rotation=angle_deg,
        rotation_mode="anchor",
        zorder=6,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
