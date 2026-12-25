import os
import sys
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource
from matplotlib.patches import FancyArrow
from mpl_toolkits.mplot3d import proj3d
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

    def get_colormap(name=None):
        return plt.get_cmap(name or "viridis")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_surface_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            return plt.get_cmap(cmap_env)
        except Exception:
            try:
                return get_colormap(cmap_env)
            except Exception:
                pass

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return LinearSegmentedColormap.from_list("nma_pal_surface", pal[:6], N=512)

    # Faithfully matched Nature Water Fig 2 hypsometric ramp:
    # deep emerald -> forest green -> bright olive -> golden amber -> ochre -> rust crimson -> dark umber
    stops = [
        (0.00, "#1A5124"),
        (0.16, "#24602A"),
        (0.30, "#3D7731"),
        (0.42, "#739434"),
        (0.52, "#BFA631"),
        (0.62, "#D49B26"),
        (0.72, "#BA621A"),
        (0.82, "#8B2C12"),
        (0.92, "#59150D"),
        (1.00, "#340B07"),
    ]
    return LinearSegmentedColormap.from_list("nature_water_relief", stops, N=512)


def _asym_spike(x, c, w_left, w_right, p_right=1.65):
    dx = x - c
    left = np.exp(-((np.minimum(0.0, dx)) / w_left) ** 2)
    right = np.exp(-((np.maximum(0.0, dx)) / w_right) ** p_right)
    return np.where(dx < 0.0, left, right)


def make_hydro_panel_a(n_days=160):
    """Snowmelt / summer-monsoon basin: undulating green Oct-Apr plain, vivid May-Sep peaks (1979-2024)."""
    rng = np.random.default_rng(202501)
    years = np.arange(1979, 2025)
    n_years = len(years)
    x = np.linspace(0.0, 11.0, n_days)

    Z = np.zeros((n_years, n_days))
    for i, yr in enumerate(years):
        # Gentle undulating low-season plain (not flat plastic)
        base = (
            35.0
            + 26.0 * np.exp(-((x - 2.2) / 2.6) ** 2)
            + 18.0 * np.sin(0.85 * x + i * 0.25 + rng.uniform(-0.3, 0.3))
            + 12.0 * np.cos(1.9 * x + rng.uniform(0, 6.28))
        )
        base = np.maximum(18.0, base)
        row = base.copy()

        # Subtle back-side early-season bumps for 2015-2024
        if yr >= 2014:
            row += rng.uniform(25, 115) * _asym_spike(
                x, rng.uniform(0.8, 3.8), rng.uniform(0.4, 0.8), rng.uniform(0.5, 1.0)
            )

        # Prominent multi-ridge summer peak belt (May-Sep, x=6.0..10.3)
        year_amp = rng.uniform(0.68, 1.18)
        if yr in (1982, 1986, 1991, 1995, 1998, 2002, 2006, 2011, 2015, 2017, 2019, 2022, 2023):
            year_amp *= rng.uniform(1.18, 1.45)

        n_spikes = rng.integers(5, 9)
        for _ in range(n_spikes):
            c = rng.uniform(5.9, 10.05)
            w_l = rng.uniform(0.16, 0.38)
            w_r = rng.uniform(0.24, 0.56)
            h = rng.uniform(320.0, 920.0) * year_amp
            row += h * _asym_spike(x, c, w_l, w_r, 1.6)

        row += rng.uniform(0.0, 18.0, size=n_days)
        Z[i] = row

    Z = gaussian_filter(Z, sigma=(0.42, 0.60))

    # Craft dramatic crisp peaks in "Last decade" (2014-2024)
    for yr_p, c, wl, wr, h in [
        (2016, 7.15, 0.22, 0.36, 860.0),
        (2017, 7.85, 0.20, 0.30, 1160.0),
        (2018, 6.75, 0.28, 0.42, 680.0),
        (2020, 8.30, 0.22, 0.36, 780.0),
        (2022, 7.45, 0.24, 0.35, 1020.0),
        (2023, 8.65, 0.22, 0.38, 940.0),
    ]:
        yi = int(yr_p - 1979)
        Z[yi] += h * _asym_spike(x, c, wl, wr, 1.55)

    # Keep Oct-Apr gently textured (organic low-flow ripples) while May-Sep rises boldly
    calm_mask = np.clip((x - 4.7) / 1.7, 0.0, 1.0)
    Z = 28.0 + (Z - 28.0) * (0.20 + 0.80 * calm_mask[None, :])
    Z = 18.0 + (Z - Z.min()) / (Z.max() - Z.min()) * (1800.0 - 18.0)

    dec_mask = years >= 2014
    years_dec = years[dec_mask]
    Z_dec = Z[dec_mask].copy()
    Z_dec = 45.0 + (Z_dec - Z_dec.min()) / (Z_dec.max() - Z_dec.min()) * (1530.0 - 45.0)
    return x, years, Z, years_dec, Z_dec


def make_hydro_panel_b(n_days=160):
    """Humid multi-peak basin: dense golden-amber-crimson mountain range across all seasons (1910-2024)."""
    rng = np.random.default_rng(202502)
    years = np.arange(1910, 2025)
    n_years = len(years)
    x = np.linspace(0.0, 11.0, n_days)

    Z = np.zeros((n_years, n_days))
    seasonal_env = (
        0.72
        + 0.42 * np.exp(-((x - 3.6) / 3.0) ** 2)
        + 0.32 * np.exp(-((x - 6.8) / 2.2) ** 2)
        - 0.42 * np.exp(-((x - 10.6) / 1.25) ** 2)
    )
    seasonal_env = np.clip(seasonal_env, 0.16, 1.22)

    for i, yr in enumerate(years):
        dec_factor = 0.84 + 0.28 * np.sin((yr - 1915) / 12.0) + 0.18 * np.cos((yr - 1928) / 6.8)
        row = 16.0 + 28.0 * seasonal_env * dec_factor
        n_spikes = rng.integers(10, 17)
        for _ in range(n_spikes):
            c = rng.uniform(0.25, 10.1)
            w_l = rng.uniform(0.18, 0.46)
            w_r = rng.uniform(0.24, 0.60)
            local_e = seasonal_env[np.argmin(np.abs(x - c))]
            h = rng.uniform(18.0, 62.0) * local_e * dec_factor
            row += h * _asym_spike(x, c, w_l, w_r, 1.7)
        row += rng.uniform(0.0, 9.0, size=n_days)
        Z[i] = row

    Z = gaussian_filter(Z, sigma=(0.48, 0.55))

    # Rich clustered golden/rust ridge massifs across decades
    massifs = [
        (1920, 3.2, 1.1, 42.0),
        (1934, 4.9, 1.2, 48.0),
        (1946, 2.7, 0.95, 40.0),
        (1956, 3.6, 1.15, 52.0),
        (1966, 6.2, 1.05, 44.0),
        (1975, 4.8, 1.25, 50.0),
        (1986, 3.4, 1.00, 46.0),
        (1996, 4.6, 1.15, 56.0),
        (2005, 5.9, 1.00, 48.0),
        (2016, 3.2, 0.85, 40.0),
        (2019, 4.8, 0.80, 58.0),
        (2022, 6.0, 0.85, 52.0),
    ]
    for yr_peak, center, width, amp in massifs:
        yi = yr_peak - 1910
        for dy in range(-4, 5):
            if 0 <= yi + dy < n_years:
                wt = np.exp(-(dy / 2.1) ** 2)
                Z[yi + dy] += amp * wt * np.exp(-((x - center) / width) ** 2)

    Z = 1.0 + (Z - Z.min()) / (Z.max() - Z.min()) * (136.0 - 1.0)
    # Slightly raise mid-range distribution so dramatic golden-amber-rust massifs dominate panel b
    Z = 1.0 + 135.0 * (((Z - 1.0) / 135.0) ** 0.82)

    dec_mask = years >= 2014
    years_dec = years[dec_mask]
    Z_dec = Z[dec_mask].copy()
    Z_dec = 3.0 + (Z_dec - Z_dec.min()) / (Z_dec.max() - Z_dec.min()) * (124.0 - 3.0)
    return x, years, Z, years_dec, Z_dec


def make_hydro_panel_c(n_days=160):
    """Flashy winter-spring basin: vivid needle-peaks in Oct-May, rippled forest green in Jun-Sep (1973-2024)."""
    rng = np.random.default_rng(202503)
    years = np.arange(1973, 2025)
    n_years = len(years)
    x = np.linspace(0.0, 11.0, n_days)

    Z = np.zeros((n_years, n_days))
    env = np.clip(np.exp(-((x - 2.6) / 3.2) ** 2) + 0.16, 0.10, 1.12)

    for i, yr in enumerate(years):
        row = 1.2 + 2.2 * env + rng.uniform(0.0, 1.2)
        n_spikes = rng.integers(8, 15)
        for _ in range(n_spikes):
            c = rng.uniform(0.25, 6.8)
            w_l = rng.uniform(0.09, 0.24)
            w_r = rng.uniform(0.13, 0.34)
            local_e = np.exp(-((c - 2.8) / 3.1) ** 2)
            h = rng.uniform(4.8, 15.8) * (0.40 + 0.78 * local_e)
            if rng.random() < 0.24:
                h *= rng.uniform(1.25, 1.55)
            row += h * _asym_spike(x, c, w_l, w_r, 1.58)
        summer_spikes = rng.integers(2, 5)
        for _ in range(summer_spikes):
            c = rng.uniform(6.8, 10.6)
            row += rng.uniform(1.0, 3.8) * np.exp(-((x - c) / rng.uniform(0.14, 0.30)) ** 2)
        row += np.abs(rng.normal(0, 0.45, size=n_days))
        Z[i] = row

    Z = gaussian_filter(Z, sigma=(0.28, 0.40))
    for yr_p, c, w, h in [
        (2015, 1.65, 0.16, 10.5),
        (2016, 2.25, 0.16, 12.8),
        (2017, 3.15, 0.18, 11.4),
        (2020, 4.10, 0.17, 9.6),
        (2021, 2.85, 0.15, 11.8),
        (2022, 3.55, 0.18, 10.2),
        (2023, 2.40, 0.16, 8.9),
    ]:
        yi = int(yr_p - 1973)
        Z[yi] += h * np.exp(-((x - c) / w) ** 2)

    Z = (Z - Z.min()) / (Z.max() - Z.min()) * 24.0

    dec_mask = years >= 2014
    years_dec = years[dec_mask]
    Z_dec = Z[dec_mask].copy()
    Z_dec = (Z_dec - Z_dec.min()) / (Z_dec.max() - Z_dec.min()) * 18.0
    return x, years, Z, years_dec, Z_dec


def shade_surface(Z, cmap, vmin, vmax, color_gamma=0.68, vert_exag=2.2, azdeg=305, altdeg=40, alpha=1.0):
    """Apply rich hypsometric color stretch + luminous topographic LightSource shading."""
    norm_z = np.clip((Z - vmin) / max(vmax - vmin, 1e-9), 0.0, 1.0)
    # Concave gamma brings mid-height ridges vividly into olive -> gold -> amber -> rust
    rgb_base = cmap(norm_z ** color_gamma)[..., :3]

    ls = LightSource(azdeg=azdeg, altdeg=altdeg)
    illum = ls.hillshade(norm_z, vert_exag=vert_exag, dx=0.065, dy=0.065)
    # Richer topographic shadow contrast matching Nature Water Fig 2
    shade = 0.54 + 0.66 * illum
    rgb_shaded = np.clip(rgb_base * shade[..., None], 0.0, 1.0)

    rgba = np.ones((Z.shape[0], Z.shape[1], 4))
    rgba[..., :3] = rgb_shaded
    rgba[..., 3] = alpha
    return rgba


def project_to_fig(fig, ax, x, y, z):
    """Project a 3D data point (x, y, z) on ax into normalized figure coordinates [0, 1]."""
    x2, y2, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
    disp_pt = ax.transData.transform((x2, y2))
    fig_pt = fig.transFigure.inverted().transform(disp_pt)
    return float(fig_pt[0]), float(fig_pt[1])


def draw_3d_surface_and_ticks(
    fig,
    ax,
    ax_ov,
    x,
    years,
    Z,
    cmap,
    z_ticks,
    y_ticks,
    is_decade=False,
    box_aspect=(1.0, 2.08, 0.42),
    azim=-56,
    elev=27,
    color_gamma=0.68,
    vert_exag=2.2,
    show_discharge_label=True,
):
    X, Y = np.meshgrid(x, years)
    zmin, zmax = float(z_ticks[0]), float(z_ticks[-1])

    rgba = shade_surface(
        Z,
        cmap,
        vmin=zmin,
        vmax=zmax,
        color_gamma=color_gamma,
        vert_exag=vert_exag,
        azdeg=302,
        altdeg=42,
        alpha=0.76 if is_decade else 1.0,
    )

    ax.set_proj_type("ortho")
    ax.view_init(elev=elev, azim=azim)
    ax.set_box_aspect(box_aspect)
    ax.grid(False)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("none")
        axis.line.set_color((0, 0, 0, 0))
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    ax.set_xlim(0.0, 11.0)
    ax.set_ylim(float(years[0]), float(years[-1]))
    ax.set_zlim(zmin, zmax)

    if is_decade:
        ax.plot_surface(
            X, Y, Z,
            facecolors=rgba,
            rstride=1, cstride=1,
            linewidth=0.0, antialiased=True, shade=False, zorder=1,
        )
        for i in range(len(years)):
            ax.plot(
                x, np.full_like(x, years[i]), Z[i],
                color="#202A1D", linewidth=0.45, alpha=0.58, zorder=3,
            )
    else:
        ax.plot_surface(
            X, Y, Z,
            facecolors=rgba,
            rstride=1, cstride=1,
            linewidth=0.0, antialiased=False, shade=False, zorder=1,
        )

    axis_color = "#232323"
    lw = 0.78
    y0, y1 = float(years[0]), float(years[-1])
    y_span = y1 - y0
    x_span = 11.0

    x_base_y = y0 - 0.015 * y_span
    y_base_x = 11.0 + 0.025 * x_span

    # Axis spine lines drawn in 3D so they stay perfectly locked to the surface geometry
    ax.plot([0.0, 11.0], [x_base_y, x_base_y], [zmin, zmin], color=axis_color, linewidth=lw, zorder=10)
    ax.plot([y_base_x, y_base_x], [y0, y1], [zmin, zmin], color=axis_color, linewidth=lw, zorder=10)
    ax.plot([y_base_x, y_base_x], [y1, y1], [zmin, zmax], color=axis_color, linewidth=lw, zorder=10)

    tick_len_y = (0.044 if is_decade else 0.025) * y_span
    for mi in range(12):
        mx = float(mi)
        ax.plot([mx, mx], [x_base_y, x_base_y - tick_len_y], [zmin, zmin], color=axis_color, linewidth=lw * 0.85, zorder=10)

    tick_len_x = 0.030 * x_span
    for yt in y_ticks:
        ax.plot([y_base_x, y_base_x + tick_len_x], [yt, yt], [zmin, zmin], color=axis_color, linewidth=lw * 0.85, zorder=10)

    tick_len_xz = 0.028 * x_span
    for zt in z_ticks:
        ax.plot([y_base_x, y_base_x + tick_len_xz], [y1, y1], [zt, zt], color=axis_color, linewidth=lw * 0.85, zorder=10)

    # Return metadata so labels are placed on the 2D overlay after projection matrix settles
    return {
        "ax": ax,
        "y0": y0,
        "y1": y1,
        "zmin": zmin,
        "zmax": zmax,
        "x_base_y": x_base_y,
        "y_base_x": y_base_x,
        "tick_len_y": tick_len_y,
        "tick_len_x": tick_len_x,
        "tick_len_xz": tick_len_xz,
        "y_ticks": y_ticks,
        "z_ticks": z_ticks,
        "is_decade": is_decade,
        "show_discharge_label": show_discharge_label,
    }


def draw_projected_labels(fig, ax_ov, info):
    ax = info["ax"]
    y0, y1 = info["y0"], info["y1"]
    zmin, zmax = info["zmin"], info["zmax"]
    x_base_y = info["x_base_y"]
    y_base_x = info["y_base_x"]
    tick_len_y = info["tick_len_y"]
    tick_len_x = info["tick_len_x"]
    tick_len_xz = info["tick_len_xz"]
    is_decade = info["is_decade"]

    # Month labels in crisp 2D projected coordinates (compact numeric + "月" axis title avoids crowding)
    months = ["10", "11", "12", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
    for mi, mlab in enumerate(months):
        fx, fy = project_to_fig(fig, ax, float(mi), x_base_y - tick_len_y * 1.15, zmin)
        ax_ov.text(
            fx - 0.002,
            fy - 0.004,
            mlab,
            fontsize=6.5 if is_decade else 6.8,
            color="#242424",
            ha="right",
            va="top",
            zorder=30,
        )
    # Month title centered below midpoint
    fx_m, fy_m = project_to_fig(fig, ax, 5.2, x_base_y - tick_len_y * (5.2 if is_decade else 5.5), zmin)
    ax_ov.text(
        fx_m - 0.015,
        fy_m - 0.014,
        "月份（10月–9月）",
        fontsize=8.2,
        color="#1A1A1A",
        ha="center",
        va="top",
        zorder=30,
    )

    # Water year labels: keep 2023 and 2024 cleanly separated vertically
    for yt in info["y_ticks"]:
        fx, fy = project_to_fig(fig, ax, y_base_x + tick_len_x * 1.35, yt, zmin)
        dy_nudge = 0.0005 if (is_decade and yt == y1) else (-0.0025 if yt == y1 else 0.0)
        dx_nudge = 0.002 if (is_decade and yt == y1) else 0.0
        ax_ov.text(
            fx + 0.003 + dx_nudge,
            fy + dy_nudge,
            f"{int(yt)}",
            fontsize=6.2 if is_decade else 6.7,
            color="#242424",
            ha="left",
            va="center",
            zorder=30,
        )
    fx_y, fy_y = project_to_fig(fig, ax, y_base_x + tick_len_x * (6.2 if is_decade else 6.8), y0 + (y1 - y0) * 0.44, zmin)
    ax_ov.text(
        fx_y + 0.010,
        fy_y - 0.002,
        "水文年",
        fontsize=8.2,
        color="#1A1A1A",
        ha="left",
        va="center",
        zorder=30,
    )

    # Discharge vertical axis tick labels in 2D projected coordinates (fixes 3D Text bbox bug cleanly!)
    z_label_xs = []
    z_label_ys = []
    for i_z, zt in enumerate(info["z_ticks"]):
        fx, fy = project_to_fig(fig, ax, y_base_x + tick_len_xz * 1.25, y1, zt)
        # Nudge bottom tick slightly up so it never touches "2024"
        y_nudge = 0.0085 if i_z == 0 else 0.0
        ax_ov.text(
            fx + 0.003,
            fy + y_nudge,
            f"{int(zt):,}",
            fontsize=6.8,
            color="#242424",
            ha="left",
            va="center",
            zorder=30,
        )
        z_label_xs.append(fx)
        z_label_ys.append(fy)

    if info["show_discharge_label"]:
        # Place cleanly to the right of the widest tick text without colliding
        pad_x = 0.044 if not is_decade else 0.040
        label_x = max(z_label_xs) + pad_x
        label_y = float(np.mean(z_label_ys)) + 0.004
        ax_ov.text(
            label_x,
            label_y,
            r"流量 ($\mathrm{m^3\,s^{-1}}$)",
            fontsize=7.6,
            color="#1A1A1A",
            ha="left",
            va="center",
            zorder=30,
        )


def add_connector_arrow(fig, ax_ov, x0, y0, dx, dy, text="近十年"):
    arrow = FancyArrow(
        x0, y0, dx, dy,
        width=0.015,
        head_width=0.030,
        head_length=0.021,
        length_includes_head=True,
        facecolor="#E4E5E4",
        edgecolor="#CFD2CF",
        linewidth=0.35,
        alpha=0.86,
        zorder=15,
    )
    ax_ov.add_patch(arrow)

    angle = np.degrees(np.arctan2(dy * fig.get_figheight(), dx * fig.get_figwidth()))
    ax_ov.text(
        x0 + dx * 0.43,
        y0 + dy * 0.43 + 0.009,
        text,
        fontsize=9.0,
        color="#7A7F7A",
        ha="center",
        va="bottom",
        rotation=angle,
        rotation_mode="anchor",
        zorder=16,
    )


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00028.png")
    cmap = resolve_surface_cmap()

    fig = plt.figure(figsize=(10.2, 11.4), facecolor="#FFFFFF")

    xa, ya, Za, ya_d, Za_d = make_hydro_panel_a()
    xb, yb, Zb, yb_d, Zb_d = make_hydro_panel_b()
    xc, yc, Zc, yc_d, Zc_d = make_hydro_panel_c()

    panels = [
        {
            "label": "a",
            "label_y": 0.985,
            "left_pos": [-0.075, 0.642, 0.585, 0.382],
            "right_pos": [0.460, 0.638, 0.468, 0.335],
            "x": xa, "y": ya, "Z": Za, "yd": ya_d, "Zd": Za_d,
            "z_ticks": [18, 909, 1800],
            "zd_ticks": [45, 787, 1530],
            "y_ticks": [1979, 1984, 1989, 1994, 1999, 2004, 2009, 2014, 2019, 2024],
            "yd_ticks": [2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024],
            "arrow": (0.506, 0.865, 0.088, -0.068),
            "color_gamma": 0.60,
            "vert_exag": 2.6,
        },
        {
            "label": "b",
            "label_y": 0.650,
            "left_pos": [-0.075, 0.314, 0.585, 0.382],
            "right_pos": [0.460, 0.308, 0.468, 0.335],
            "x": xb, "y": yb, "Z": Zb, "yd": yb_d, "Zd": Zb_d,
            "z_ticks": [1, 69, 136],
            "zd_ticks": [3, 63, 124],
            "y_ticks": [1910, 1923, 1935, 1948, 1961, 1973, 1986, 1999, 2011, 2024],
            "yd_ticks": [2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024],
            "arrow": (0.506, 0.535, 0.088, -0.068),
            "color_gamma": 0.62,
            "vert_exag": 2.5,
        },
        {
            "label": "c",
            "label_y": 0.315,
            "left_pos": [-0.075, -0.016, 0.585, 0.382],
            "right_pos": [0.460, -0.018, 0.468, 0.335],
            "x": xc, "y": yc, "Z": Zc, "yd": yc_d, "Zd": Zc_d,
            "z_ticks": [0, 12, 24],
            "zd_ticks": [0, 9, 18],
            "y_ticks": [1973, 1979, 1984, 1990, 1996, 2001, 2007, 2013, 2018, 2024],
            "yd_ticks": [2014, 2015, 2016, 2017, 2018, 2020, 2021, 2022, 2023, 2024],
            "arrow": (0.506, 0.205, 0.088, -0.068),
            "color_gamma": 0.58,
            "vert_exag": 2.5,
        },
    ]

    ax_ov = fig.add_axes([0, 0, 1, 1], frameon=False, zorder=20)
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.axis("off")

    label_infos = []
    for p in panels:
        ax_l = fig.add_axes(p["left_pos"], projection="3d")
        ax_l.patch.set_alpha(0.0)
        info_l = draw_3d_surface_and_ticks(
            fig, ax_l, ax_ov,
            p["x"], p["y"], p["Z"],
            cmap=cmap,
            z_ticks=p["z_ticks"],
            y_ticks=p["y_ticks"],
            is_decade=False,
            box_aspect=(1.0, 2.08, 0.42),
            azim=-56,
            elev=27,
            color_gamma=p["color_gamma"],
            vert_exag=p["vert_exag"],
            show_discharge_label=True,
        )
        label_infos.append(info_l)

        ax_r = fig.add_axes(p["right_pos"], projection="3d")
        ax_r.patch.set_alpha(0.0)
        info_r = draw_3d_surface_and_ticks(
            fig, ax_r, ax_ov,
            p["x"], p["yd"], p["Zd"],
            cmap=cmap,
            z_ticks=p["zd_ticks"],
            y_ticks=p["yd_ticks"],
            is_decade=True,
            box_aspect=(1.0, 1.50, 0.56),
            azim=-55,
            elev=27,
            color_gamma=p["color_gamma"],
            vert_exag=p["vert_exag"] * 0.9,
            show_discharge_label=True,
        )
        label_infos.append(info_r)

        ax_ov.text(
            0.012,
            p["label_y"],
            p["label"],
            fontsize=14.0,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="top",
            zorder=35,
        )

        ax0, ay0, adx, ady = p["arrow"]
        add_connector_arrow(fig, ax_ov, ax0, ay0, adx, ady, text="近十年")

    # Force projection matrices to initialize before computing exact 2D label coordinates
    fig.canvas.draw()
    for info in label_infos:
        draw_projected_labels(fig, ax_ov, info)

    # Invisible corner anchor so exact canvas aspect ratio 10.2:11.4 (~0.895) is preserved
    ax_ov.plot([0.004, 0.996], [0.004, 0.996], alpha=0.0)

    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
