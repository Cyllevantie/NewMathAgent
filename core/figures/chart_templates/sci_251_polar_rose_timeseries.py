import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Wedge, FancyBboxPatch
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    if _is_recolor_mode():
        pal = get_palette("auto")
        # Ensure at least 8 distinct colors by cycling if needed
        c = [pal[i % len(pal)] for i in range(10)]
        return {
            "recolor": True,
            "solo": c[1],
            "bepi": c[2],
            "stereo": c[0],
            "earth": c[3],
            "mp": c[0],
            "ca": c[4],
            "merc_light": c[5] if len(pal) > 5 else "#C8D0D8",
            "merc_dark": c[6] if len(pal) > 6 else "#708090",
            "p23": c[0],
            "p45": c[2],
            "p67": c[4],
            "e1": c[1],
            "e3": c[3],
            "e6": c[5] if len(pal) > 5 else c[2],
            "flyby_fill": c[1],
        }
    return {
        "recolor": False,
        "solo": "#1C90FF",
        "bepi": "#FFA500",
        "stereo": "#FF0000",
        "earth": "#00B050",
        "mp": "#0000FF",
        "ca": "#FF0000",
        "merc_light": "#C4C4C4",
        "merc_dark": "#808080",
        "p23": "#461E00",
        "p45": "#996607",
        "p67": "#F7B85F",
        "e1": "#2B1A53",
        "e3": "#3FA3D3",
        "e6": "#00E1FF",
        "flyby_fill": None,
    }


def _parker_spiral(r_sc, theta_sc_deg, r_max=1.20, k_rad=1.08):
    r = np.linspace(0.0, r_max, 220)
    theta_sc = np.deg2rad(theta_sc_deg)
    theta = theta_sc - k_rad * (r - r_sc)
    return theta, r


def _build_panel_a(fig, colors):
    # Exact polar position matching reference (2143x1514)
    ax = fig.add_axes([0.024, 0.584, 0.274, 0.386], projection="polar")
    ax.set_facecolor("#FFFFFF")
    ax.set_theta_offset(np.deg2rad(74.0))
    ax.set_theta_direction(1)

    r_max = 1.20
    ax.set_ylim(0, r_max)
    ax.set_yticks([0.5])
    ax.set_yticklabels(["0.5"], fontsize=9.8, color="#111111")
    ax.set_rlabel_position(322)

    angles = [0, 45, 90, 135, 180, 225, 270, 315]
    ax.set_xticks(np.deg2rad(angles))
    ax.set_xticklabels([f"{a}°" for a in angles], fontsize=9.8, color="#111111")
    ax.tick_params(axis="x", pad=3)

    ax.grid(True, color="#B8B8B8", linewidth=0.75, linestyle="-")
    ax.spines["polar"].set_color("#111111")
    ax.spines["polar"].set_linewidth(1.5)

    # Sun at center
    ax.plot(0, 0, marker="o", markersize=6.2, color="#F4C542",
            markeredgecolor="#B8860B", markeredgewidth=0.6, zorder=10)
    ax.text(np.deg2rad(28), 0.22, "恒星", fontsize=8.8, ha="center", va="center",
            color="#222222", zorder=11)

    # Spacecraft positions (r in AU, theta in deg with offset=74 CCW)
    sc_list = [
        ("solo",   0.60, 336.0, 1.00),
        ("bepi",   0.314, 272.0, 1.15),
        ("stereo", 0.94, 227.0, 1.02),
        ("earth",  1.00, 196.0, 1.06),
    ]

    for key, r_sc, th_sc, k_rad in sc_list:
        col = colors[key]
        # Dotted radial line from Sun to spacecraft
        ax.plot([np.deg2rad(th_sc), np.deg2rad(th_sc)], [0.0, r_sc],
                linestyle=":", linewidth=1.25, color=col, zorder=4)
        # Parker spiral
        th_sp, r_sp = _parker_spiral(r_sc, th_sc, r_max=r_max, k_rad=k_rad)
        ax.plot(th_sp, r_sp, linewidth=1.15, color=col, zorder=5)
        # Square marker
        ax.plot(np.deg2rad(th_sc), r_sc, marker="s", markersize=9.5,
                color=col, markeredgecolor=col, zorder=7)

    # Boxed labels placed cleanly clear of markers & dotted lines
    box_kw = dict(boxstyle="square,pad=0.25", facecolor="#FFFFFF",
                  edgecolor="#222222", linewidth=0.95)
    ax.text(0.67, 0.72, "太阳轨道器", transform=ax.transAxes,
            fontsize=8.8, color=colors["solo"], ha="left", va="center",
            bbox=box_kw, clip_on=False, zorder=15)
    ax.text(0.71, 0.44, "贝皮探测器", transform=ax.transAxes,
            fontsize=8.8, color=colors["bepi"], ha="left", va="center",
            bbox=box_kw, clip_on=False, zorder=15)
    ax.text(0.73, 0.16, "立体探测器-A", transform=ax.transAxes,
            fontsize=8.8, color=colors["stereo"], ha="left", va="center",
            bbox=box_kw, clip_on=False, zorder=15)
    ax.text(0.39, 0.23, "地球", transform=ax.transAxes,
            fontsize=8.8, color=colors["earth"], ha="center", va="center",
            bbox=box_kw, clip_on=False, zorder=15)
    return ax


def _draw_dipole_xz(ax):
    zc = -0.2  # Mercury sphere center offset in MSM
    r_merc = 1.0

    # Dayside closed compressed loops (X > 0)
    for L_eq in [1.08, 1.15, 1.22, 1.29, 1.36, 1.42]:
        lat = np.linspace(-np.pi / 2, np.pi / 2, 220)
        x = L_eq * (np.cos(lat) ** 3) * (1.0 - 0.08 * (L_eq - 1.0))
        z = zc + L_eq * (np.cos(lat) ** 2) * np.sin(lat) * 0.90
        mask = (x >= 0) & ((x ** 2 + (z - zc) ** 2) >= r_merc ** 2 - 0.002)
        ax.plot(x[mask], z[mask], color="#111111", lw=0.82, zorder=2)

    # Nightside closed loops (X < 0) - clean nested dipole arches
    for L_eq in [1.14, 1.28, 1.46, 1.72, 2.02]:
        lat = np.linspace(-np.pi / 2, np.pi / 2, 260)
        stretch = 1.0 + 0.16 * (L_eq - 1.0)
        x = -L_eq * (np.cos(lat) ** 3) * stretch
        z = zc + L_eq * (np.cos(lat) ** 2) * np.sin(lat) * (0.94 - 0.04 * (L_eq - 1.0))
        mask = (x <= 0.02) & ((x ** 2 + (z - zc) ** 2) >= r_merc ** 2 - 0.002)
        ax.plot(x[mask], z[mask], color="#111111", lw=0.82, zorder=2)

    # Stretched magnetotail lobe lines (north and south) - strictly monotonic, non-crossing
    u = np.linspace(0.0, 1.0, 220)
    tail_levels = [
        (0.95, 0.30, 0.25, 0.18),
        (0.88, 0.45, 0.48, 0.26),
        (0.79, 0.59, 0.72, 0.34),
        (0.68, 0.71, 0.96, 0.42),
        (0.55, 0.82, 1.22, 0.50),
        (0.41, 0.90, 1.50, 0.58),
        (0.26, 0.95, 1.80, 0.65),
        (0.11, 0.98, 2.12, 0.70),
    ]
    for lat_frac, r_sin, z_end, bulge in tail_levels:
        # North lobe: emerge from polar surface (x0, z0) and curve smoothly horizontally left
        ang = np.arcsin(np.clip(lat_frac, 0.05, 0.98))
        x0 = -r_merc * np.cos(ang) * 0.68
        z_off = r_merc * np.sin(ang) * 0.98
        # Ensure starts on sphere surface
        z_off = np.sqrt(max(r_merc ** 2 - x0 ** 2, 0.01))
        for sgn in (1.0, -1.0):
            x = x0 - (2.62 + x0) * u
            z_start = zc + sgn * z_off
            z_target = sgn * z_end
            # Smooth exponential rise toward tail lobe altitude, with subtle outward arch
            blend = 1.0 - np.exp(-3.4 * u)
            z = z_start * (1.0 - blend) + z_target * blend + sgn * bulge * (u ** 0.7) * ((1.0 - u) ** 1.35)
            ax.plot(x, z, color="#111111", lw=0.82, zorder=2)

    # Extra outermost open polar cusp lines curving smoothly toward top-left / bottom-left
    for shift in [0.06, 0.24]:
        xn = -0.05 - 2.57 * u
        zn = (zc + 0.99) + (0.62 + shift) * (1.0 - np.exp(-2.6 * u)) + 0.14 * u
        xs = -0.05 - 2.57 * u
        zs = (zc - 0.99) - (0.58 + shift) * (1.0 - np.exp(-2.6 * u)) - 0.14 * u
        ax.plot(xn, zn, color="#111111", lw=0.82, zorder=2)
        ax.plot(xs, zs, color="#111111", lw=0.82, zorder=2)


def _draw_dipole_yz(ax):
    zc = -0.2
    r_merc = 1.0
    for L_eq in [1.08, 1.17, 1.26, 1.35, 1.44, 1.54, 1.64]:
        lat = np.linspace(-np.pi / 2, np.pi / 2, 220)
        y = L_eq * (np.cos(lat) ** 3)
        z = zc + L_eq * (np.cos(lat) ** 2) * np.sin(lat) * 1.04
        mask = (y ** 2 + (z - zc) ** 2) >= r_merc ** 2 - 0.002
        ax.plot(y[mask], z[mask], color="#111111", lw=0.82, zorder=2)
        ax.plot(-y[mask], z[mask], color="#111111", lw=0.82, zorder=2)


def _build_panel_b(fig, colors):
    # b1: X_MSM vs Z_MSM (square box matching ref: x=819..1416, y=23..620)
    ax1 = fig.add_axes([0.381, 0.590, 0.279, 0.394])
    # b2: Y_MSM vs Z_MSM (square box matching ref: x=1520..2117, y=23..620)
    ax2 = fig.add_axes([0.709, 0.590, 0.279, 0.394])

    for ax in (ax1, ax2):
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(-2.6, 2.6)
        ax.set_ylim(-2.6, 2.6)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([-2, -1, 0, 1, 2])
        ax.set_yticks([-2, -1, 0, 1, 2])
        ax.tick_params(axis="both", which="major", labelsize=10, direction="out", length=4)
        for sp in ax.spines.values():
            sp.set_linewidth(1.0)
            sp.set_color("#111111")

    zc = -0.2
    # --- b1 elements ---
    _draw_dipole_xz(ax1)

    # Magnetopause (Shue model)
    th = np.linspace(-0.78 * np.pi, 0.78 * np.pi, 400)
    r_mp = 1.45 * (2.0 / (1.0 + np.cos(th))) ** 0.55
    x_mp = r_mp * np.cos(th)
    z_mp = r_mp * np.sin(th)
    ax1.plot(x_mp, z_mp, color=colors["mp"], lw=2.0, zorder=4, label="磁层顶")

    # Mercury sphere: dark nightside (left), light dayside (right)
    # Slight ~5 deg tilt like reference terminator
    w_night = Wedge((0, zc), 1.0, 90, 275, facecolor=colors["merc_dark"], edgecolor="#111111", lw=1.0, zorder=5)
    w_day = Wedge((0, zc), 1.0, -85, 90, facecolor=colors["merc_light"], edgecolor="#111111", lw=1.0, zorder=5)
    ax1.add_patch(w_night)
    ax1.add_patch(w_day)
    # Crisp terminator line
    ax1.plot([0.0, 0.087], [zc + 1.0, zc - 0.996], color="#111111", lw=0.9, zorder=6)

    # MPO trajectory in X-Z
    s = np.linspace(-1.0, 1.0, 300)
    # Closest approach at (0.0, 0.52)
    z_tr = 0.52 - 3.15 * s
    x_tr = 0.0 - 0.62 * s + 0.025 * (s ** 2)
    # Fit visually: top Z=2.6 -> X=-0.42; ca Z=0.52 -> X=0.0; bot Z=-2.6 -> X=0.61
    # Use clean quadratic through those 3 points
    pts_z = np.array([2.60, 0.52, -2.60])
    pts_x = np.array([-0.48, 0.00, 0.62])
    poly_xz = np.poly1d(np.polyfit(pts_z, pts_x, 2))
    z_fine = np.linspace(-2.6, 2.6, 300)
    x_fine = poly_xz(z_fine)
    ax1.plot(x_fine, z_fine, color="#111111", lw=1.45, zorder=7)
    z_dots = np.linspace(-2.55, 2.55, 26)
    ax1.plot(poly_xz(z_dots), z_dots, "o", color="#111111", ms=2.8, zorder=8)

    # Closest approach red marker
    ax1.plot(0.0, 0.52, "o", color=colors["ca"], ms=9.5, zorder=10)

    # Sun direction arrow & label
    ax1.annotate("", xy=(2.26, 0.04), xytext=(1.58, 0.04),
                 arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55",
                                 color="#111111", lw=2.3))
    ax1.text(1.92, 0.28, "太阳", fontsize=10.2, ha="center", va="bottom", color="#111111")

    # Trajectory direction arrow (bottom right)
    ax1.annotate("", xy=(0.88, -1.78), xytext=(0.74, -1.16),
                 arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55",
                                 color="#111111", lw=2.2))

    # Axis labels
    ax1.set_xlabel(r"$X_{\mathrm{MSM}}$ ($R_{\mathrm{M}}$)", fontsize=11.5, labelpad=3)
    ax1.set_ylabel(r"$Z_{\mathrm{MSM}}$ ($R_{\mathrm{M}}$)", fontsize=11.5, labelpad=1)

    # Info boxes (bottom left) with crisp separation
    info_kw = dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#222222", lw=0.9)
    ax1.text(-2.48, -2.35, r"$R_s = 0.314\ \mathrm{AU}$", fontsize=7.6,
             ha="left", va="bottom", bbox=info_kw, zorder=12)
    ax1.text(-0.98, -2.35, "DI = 27/100", fontsize=7.6,
             ha="left", va="bottom", bbox=info_kw, zorder=12)

    # Legend (top right)
    leg_handles = [
        Line2D([0], [0], color="#111111", lw=1.4, marker="o", ms=3.5, label="探测器轨迹"),
        Line2D([0], [0], color="none", marker="o", ms=8.5, markerfacecolor=colors["ca"],
               markeredgecolor=colors["ca"], label="最近接近点"),
        Line2D([0], [0], color=colors["mp"], lw=2.0, label="磁层顶"),
    ]
    ax1.legend(handles=leg_handles, loc="upper right", frameon=True,
               facecolor="#FFFFFF", edgecolor="none", framealpha=0.88,
               fontsize=8.6, handlelength=1.8, borderpad=0.3, labelspacing=0.35)

    # --- b2 elements ---
    _draw_dipole_yz(ax2)

    # Magnetopause circle in Y-Z
    ang = np.linspace(0, 2 * np.pi, 360)
    ax2.plot(2.08 * np.cos(ang), 2.08 * np.sin(ang), color=colors["mp"], lw=2.0, zorder=4)

    # Full light grey Mercury disk
    merc_yz = Circle((0, zc), 1.0, facecolor=colors["merc_light"], edgecolor="#111111", lw=1.0, zorder=5)
    ax2.add_patch(merc_yz)

    # MPO trajectory in Y-Z (smooth parametric curve matching ref)
    t_b2 = np.array([2.60, 1.85, 1.05, 0.55, 0.0, -0.80, -1.65, -2.60])
    y_b2 = np.array([1.42, 0.42, -0.45, -0.90, -1.16, -1.36, -1.48, -1.56])
    # Smooth interpolation via cubic spline
    from scipy.interpolate import make_interp_spline
    spl = make_interp_spline(t_b2[::-1], y_b2[::-1], k=3)
    zf2 = np.linspace(-2.6, 2.6, 300)
    yf2 = spl(zf2)
    ax2.plot(yf2, zf2, color="#111111", lw=1.45, zorder=7)
    # Sparse dots matching ref spacing
    z_dots2 = np.array([2.40, 2.00, 1.50, 1.00, 0.55, 0.15, -0.25, -0.65, -1.05, -1.45, -1.85, -2.25, -2.55])
    ax2.plot(spl(z_dots2), z_dots2, "o", color="#111111", ms=2.8, zorder=8)

    # Closest approach red marker
    ax2.plot(-0.90, 0.55, "o", color=colors["ca"], ms=9.5, zorder=10)

    # Direction arrow (bottom left)
    ax2.annotate("", xy=(-1.98, -1.82), xytext=(-1.74, -1.18),
                 arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.55",
                                 color="#111111", lw=2.2))

    ax2.set_xlabel(r"$Y_{\mathrm{MSM}}$ ($R_{\mathrm{M}}$)", fontsize=11.5, labelpad=3)

    # Info boxes (bottom right) with crisp separation
    ax2.text(1.16, -2.35, r"$R_s = 0.314\ \mathrm{AU}$", fontsize=7.6,
             ha="right", va="bottom", bbox=info_kw, zorder=12)
    ax2.text(2.48, -2.35, "DI = 27/100", fontsize=7.6,
             ha="right", va="bottom", bbox=info_kw, zorder=12)

    # Legend (top left)
    ax2.legend(handles=leg_handles, loc="upper left", frameon=True,
               facecolor="#FFFFFF", edgecolor="none", framealpha=0.88,
               fontsize=8.6, handlelength=1.8, borderpad=0.3, labelspacing=0.35)

    return ax1, ax2


def _sigmoid(x, x0, w):
    return 1.0 / (1.0 + np.exp(-np.clip((x - x0) / w, -40, 40)))


def _generate_flux_series():
    from scipy.ndimage import gaussian_filter1d
    rng = np.random.default_rng(20240901)
    # 5 days = 120 hours, 240s resolution -> 1800 samples
    t = np.linspace(0.0, 120.0, 1800)

    def _wander(scale, sigma=28):
        return gaussian_filter1d(rng.normal(0.0, scale, len(t)), sigma=sigma)

    # Common event mask: data gap h in [38.5, 45.8]
    gap = (t >= 38.5) & (t <= 45.8)

    # Smooth flyby dropout around h=93.85 (dashed lines at 93.0 and 94.8)
    dip_dip = 1.0 - 0.94 * np.exp(-((t - 93.85) / 0.22) ** 2)
    dip_hcs = 1.0 - 0.65 * np.exp(-((t - 73.2) / 0.55) ** 2)

    # --- Protons (upper panel) ---
    base_p23 = (
        0.42
        + 2.4 * _sigmoid(t, 16.0, 0.9) * (1 - 0.35 * _sigmoid(t, 28, 3.0))
        + 8.5 * _sigmoid(t, 33.5, 2.2)
        + 15.0 * _sigmoid(t, 45.0, 1.8)
        + 215.0 * _sigmoid(t, 52.8, 1.6) * np.exp(-np.maximum(t - 58.0, 0) / 34.0)
        + 42.0 * _sigmoid(t, 76.0, 2.5)
        + 98.0 * np.exp(-((t - 115.2) / 1.4) ** 2)
    )
    base_p23 = base_p23 * (1.0 - 0.36 * _sigmoid(t, 70.5, 1.8)) + 26.0 * _sigmoid(t, 76.0, 2.5)
    sig_p23 = np.where(t < 16, 0.58, np.where(t < 35, 0.24, 0.11))
    p23 = base_p23 * np.exp(sig_p23 * rng.normal(0.0, 1.0, len(t)) + _wander(0.45, 24)) * dip_dip * (0.40 + 0.60 * dip_hcs)

    base_p45 = (
        0.09
        + 0.22 * _sigmoid(t, 16.8, 1.0)
        + 1.35 * _sigmoid(t, 32.5, 2.0)
        + 3.2 * _sigmoid(t, 45.0, 1.8)
        + 38.0 * _sigmoid(t, 52.5, 1.6) * np.exp(-np.maximum(t - 57.0, 0) / 28.0)
        + 10.5 * _sigmoid(t, 76.0, 2.0)
        + 18.0 * np.exp(-((t - 115.2) / 1.3) ** 2)
    )
    base_p45 = base_p45 * (1.0 - 0.26 * _sigmoid(t, 70.5, 1.8)) + 5.0 * _sigmoid(t, 76.0, 2.0)
    sig_p45 = np.where(t < 16, 0.95, np.where(t < 31, 0.38, 0.11))
    p45 = base_p45 * np.exp(sig_p45 * rng.normal(0.0, 1.0, len(t)) + _wander(0.40, 24)) * dip_dip * (0.44 + 0.56 * dip_hcs)
    p45 = np.where((t < 16) & (p45 < 0.014), np.nan, np.maximum(p45, 0.008))

    base_p67 = (
        0.004
        + 0.012 * _sigmoid(t, 18.5, 1.5)
        + 0.36 * _sigmoid(t, 25.0, 1.8)
        + 0.64 * _sigmoid(t, 51.5, 2.2) * np.exp(-np.maximum(t - 56.0, 0) / 48.0)
        + 0.30 * _sigmoid(t, 75.0, 2.5)
        + 0.22 * np.exp(-((t - 115.0) / 1.8) ** 2)
    )
    sig_p67 = np.where(t < 24, 0.72, 0.16)
    p67 = base_p67 * np.exp(sig_p67 * rng.normal(0.0, 1.0, len(t)) + _wander(0.32, 26)) * dip_dip * (0.55 + 0.45 * dip_hcs)
    early_mask = t < 22.8
    spike_mask = rng.random(len(t)) < 0.16
    p67 = np.where(early_mask, np.where(spike_mask, 0.012, 0.0055), p67)

    # --- Electrons (lower panel): onset cleanly AFTER legend (~h=18.5..22) ---
    rise_e = _sigmoid(t, 19.6, 1.1)
    decay_e = np.exp(-np.maximum(t - 24.0, 0) / 12.5)
    base_e1 = (
        185.0
        + 32000.0 * rise_e * (0.20 + 0.80 * decay_e)
        + 4200.0 * _sigmoid(t, 54.0, 3.8) * (1 - 0.30 * _sigmoid(t, 74, 4.0))
        + 2100.0 * np.exp(-((t - 115.0) / 3.5) ** 2)
    )
    base_e1 = np.where(t > 45.8, np.maximum(base_e1, 5600.0), base_e1)
    sig_e1 = np.where(t < 15.5, 0.18, 0.06)
    e1 = base_e1 * np.exp(sig_e1 * rng.normal(0.0, 1.0, len(t)) + _wander(0.28, 30)) * (1.0 - 0.965 * np.exp(-((t - 93.85) / 0.22) ** 2)) * (0.22 + 0.78 * dip_hcs)

    base_e3 = (
        1.1
        + 1080.0 * _sigmoid(t, 19.2, 1.0) * (0.20 + 0.80 * np.exp(-np.maximum(t - 23.0, 0) / 10.5))
        + 68.0 * _sigmoid(t, 54.0, 3.5) * (1 - 0.2 * _sigmoid(t, 80, 4.0))
        + 78.0 * np.exp(-((t - 115.0) / 3.0) ** 2)
    )
    base_e3 = np.where(t > 45.8, np.maximum(base_e3, 195.0), base_e3)
    sig_e3 = np.where(t < 16.0, 0.92, np.where(t < 19.0, 0.22, 0.08))
    e3 = base_e3 * np.exp(sig_e3 * rng.normal(0.0, 1.0, len(t)) + _wander(0.26, 30)) * (1.0 - 0.96 * np.exp(-((t - 93.85) / 0.22) ** 2)) * (0.30 + 0.70 * dip_hcs)
    e3 = np.clip(e3, 0.12, None)

    base_e6 = (
        0.13
        + 2.60 * _sigmoid(t, 18.8, 1.0) * (0.16 + 0.84 * np.exp(-np.maximum(t - 22.0, 0) / 11.0))
        + 0.26 * _sigmoid(t, 53.0, 3.0)
        + 0.62 * _sigmoid(t, 107.0, 2.5) * (1 - 0.25 * _sigmoid(t, 117.0, 1.5))
    )
    sig_e6 = np.where(t < 16.0, 0.50, np.where(t > 45, 0.25, 0.19))
    e6 = base_e6 * np.exp(sig_e6 * rng.normal(0.0, 1.0, len(t)) + _wander(0.24, 30)) * (1.0 - 0.78 * np.exp(-((t - 93.85) / 0.22) ** 2)) * (0.55 + 0.45 * dip_hcs)
    e6 = np.clip(e6, 0.04, None)

    # Apply data gap
    for arr in (p23, p45, p67, e1, e3, e6):
        arr[gap] = np.nan

    return t, p23, p45, p67, e1, e3, e6


def _build_panel_c(fig, colors):
    t, p23, p45, p67, e1, e3, e6 = _generate_flux_series()

    # Exact layout matching reference
    ax_top = fig.add_axes([0.092, 0.273, 0.888, 0.199])
    ax_bot = fig.add_axes([0.092, 0.061, 0.888, 0.199], sharex=ax_top)

    for ax in (ax_top, ax_bot):
        ax.set_facecolor("#FFFFFF")
        ax.set_yscale("log")
        ax.set_xlim(0.0, 120.0)
        ax.tick_params(axis="both", which="major", labelsize=9.8, direction="in", length=4.5, top=False, right=False)
        ax.tick_params(axis="both", which="minor", length=0)
        for sp in ax.spines.values():
            sp.set_linewidth(1.0)
            sp.set_color("#111111")

    # Subtle flyby shaded band (neutral grey in default, palette tint in recolor mode)
    flyby_x1, flyby_x2 = 93.0, 94.8
    if colors["recolor"] and colors["flyby_fill"]:
        ax_top.axvspan(flyby_x1, flyby_x2, color=colors["flyby_fill"], alpha=0.16, zorder=0)
        ax_bot.axvspan(flyby_x1, flyby_x2, color=colors["flyby_fill"], alpha=0.16, zorder=0)
        for d in [0, 24, 48, 72, 96]:
            if (d // 24) % 2 == 0:
                ax_top.axvspan(d, d + 24, color=colors["e3"], alpha=0.055, zorder=0)
                ax_bot.axvspan(d, d + 24, color=colors["p45"], alpha=0.055, zorder=0)
    else:
        ax_top.axvspan(flyby_x1, flyby_x2, color="#E2E2E2", alpha=0.72, zorder=0)
        ax_bot.axvspan(flyby_x1, flyby_x2, color="#E2E2E2", alpha=0.72, zorder=0)

    # Upper panel curves (Protons)
    ax_top.plot(t, p23, color=colors["p23"], lw=1.15, label="P2 + P3 (~1.40 MeV)", zorder=3)
    ax_top.plot(t, p45, color=colors["p45"], lw=1.15, label="P4 + P5 (~2.85 MeV)", zorder=4)
    ax_top.plot(t, p67, color=colors["p67"], lw=1.15, label="P6 + P7 (~9.43 MeV)", zorder=5)

    ax_top.set_ylim(5.5e-3, 4.8e2)
    ax_top.set_yticks([1e-2, 1e-1, 1e0, 1e1, 1e2])
    ax_top.set_yticklabels([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$", r"$10^{2}$"])
    ax_top.tick_params(axis="x", labelbottom=False)

    # Flyby dashed lines & label cleanly in open channel between tan and brown curves
    for xv in (flyby_x1, flyby_x2):
        ax_top.axvline(xv, color="#111111", linestyle="--", lw=1.15, zorder=6)
        ax_bot.axvline(xv, color="#111111", linestyle="--", lw=1.15, zorder=6)
    ax_top.text(95.8, 3.8, "飞掠", fontsize=10.2, ha="left", va="center", color="#222222")

    # Legend upper
    leg_top = ax_top.legend(
        loc="upper left", frameon=False, fontsize=8.2,
        handlelength=2.1, borderaxespad=0.55, labelspacing=0.30
    )
    for ln in leg_top.get_lines():
        ln.set_linewidth(2.8)

    # Title centered above upper subplot
    ax_top.set_title("探测器粒子能谱（240 s 平均）", fontsize=12.5, pad=8, color="#111111")

    # Lower panel curves (Electrons)
    ax_bot.plot(t, e1, color=colors["e1"], lw=1.15, label="E1 (~0.07 MeV)", zorder=3)
    ax_bot.plot(t, e3, color=colors["e3"], lw=1.15, label="E3 (~0.17 MeV)", zorder=4)
    ax_bot.plot(t, e6, color=colors["e6"], lw=1.15, label="E6 (~2.12 MeV)", zorder=5)

    ax_bot.set_ylim(2.5e-2, 1.3e5)
    ax_bot.set_yticks([1e-1, 1e0, 1e1, 1e2, 1e3, 1e4, 1e5])
    ax_bot.set_yticklabels([r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$", r"$10^{2}$", r"$10^{3}$", r"$10^{4}$", r"$10^{5}$"])

    # Legend lower (cleanly clear of rising E1 curve)
    leg_bot = ax_bot.legend(
        loc="upper left", frameon=False, fontsize=8.0,
        handlelength=2.0, borderaxespad=0.45, labelspacing=0.28
    )
    for ln in leg_bot.get_lines():
        ln.set_linewidth(2.8)

    # X ticks every 12 hours
    xticks = np.arange(0, 121, 12)
    xlabels = [
        "9月1日 00", "9月1日 12",
        "9月2日 00", "9月2日 12",
        "9月3日 00", "9月3日 12",
        "9月4日 00", "9月4日 12",
        "9月5日 00", "9月5日 12",
        "9月6日 00",
    ]
    ax_bot.set_xticks(xticks)
    ax_bot.set_xticklabels(xlabels, fontsize=9.8, color="#111111")
    ax_bot.set_xlabel("日期与时间 (UTC)", fontsize=11.5, labelpad=8, color="#111111")

    # Year indicator at bottom right clearly separated from tick labels
    fig.text(0.980, 0.005, "2024", fontsize=10.5, ha="right", va="bottom", color="#111111")

    # Shared vertical y-axis label spanning both subplots
    fig.text(
        0.022, 0.267,
        r"通量强度 ($(\mathrm{cm}^{2}\,\mathrm{sr}\,\mathrm{s}\,\mathrm{MeV})^{-1}$)",
        fontsize=11.8, rotation=90, ha="center", va="center", color="#111111"
    )

    return ax_top, ax_bot


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00251.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _get_colors()
    fig = plt.figure(figsize=(11.8, 8.34), dpi=240, facecolor="#FFFFFF")

    _build_panel_a(fig, colors)
    _build_panel_b(fig, colors)
    _build_panel_c(fig, colors)

    # Panel labels (a, b, c) matching Nature Astronomy style
    fig.text(0.012, 0.985, "a", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.326, 0.985, "b", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.012, 0.494, "c", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
