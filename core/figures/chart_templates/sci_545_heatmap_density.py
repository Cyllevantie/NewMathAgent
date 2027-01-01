import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle, Wedge
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = 0.55
plt.rcParams["hatch.color"] = "#555555"


def _arc_y(x, alt, x_c=484.0, r0=3320.0, y_peak0=-6.0, k_alt=0.52):
    """Return y coordinate along the curved Earth-centered orbital shell."""
    r = r0 + k_alt * alt
    y_c = y_peak0 - r0
    dx = x - x_c
    inside = np.maximum(r * r - dx * dx, 0.0)
    return y_c + np.sqrt(inside) - (r - r0) + alt


def _build_default_cmap():
    """Original Nature satellite altitude colormap: lime-yellow -> emerald -> teal -> slate -> purple."""
    stops = [
        (0.00, "#C7E03A"),
        (0.10, "#66BE46"),
        (0.24, "#3DA844"),
        (0.32, "#9DD43E"),
        (0.37, "#CFD935"),
        (0.42, "#469B92"),
        (0.55, "#6E91B0"),
        (0.72, "#879CB9"),
        (0.86, "#4A2A7D"),
        (1.00, "#23207A"),
    ]
    return LinearSegmentedColormap.from_list("orbit_nature", stops)


def _draw_arrakihs(ax, x, y, c_body="#D5D8DC", c_dark="#2D3136", c_accent="#8E969E"):
    """Dual-aperture space telescope icon (ARRAKIHS)."""
    # Main horizontal cylinder tilted slightly
    body = FancyBboxPatch(
        (x - 38, y - 18), 76, 36,
        boxstyle="round,pad=1,rounding_size=5",
        facecolor=c_body, edgecolor="#555A60", lw=0.8, zorder=12
    )
    ax.add_patch(body)
    # Collar rings
    for ox in (-12, 10, 26):
        ax.add_patch(Rectangle((x + ox, y - 19), 5, 38, facecolor=c_accent, edgecolor="#4D5258", lw=0.5, zorder=13))
    # Front plate + twin dark apertures
    ax.add_patch(Ellipse((x - 36, y), 18, 34, facecolor="#B9BFC5", edgecolor="#555A60", lw=0.7, zorder=14))
    ax.add_patch(Circle((x - 39, y + 6.5), 6.2, facecolor=c_dark, edgecolor="#7D848B", lw=0.5, zorder=15))
    ax.add_patch(Circle((x - 39, y - 6.5), 6.2, facecolor=c_dark, edgecolor="#7D848B", lw=0.5, zorder=15))
    # Back cap
    ax.add_patch(Ellipse((x + 38, y), 10, 32, facecolor="#A4ACB3", edgecolor="#555A60", lw=0.6, zorder=12))


def _draw_spherex(ax, x, y, c_shield="#CDD3D8", c_inner="#3C444D"):
    """Conical nested photon-shield dish icon (SPHEREx)."""
    # Outer wide cone shield
    outer = Polygon(
        [(x - 52, y + 36), (x + 52, y + 30), (x + 24, y - 22), (x - 26, y - 22)],
        closed=True, facecolor=c_shield, edgecolor="#4F5861", lw=0.8, zorder=12
    )
    ax.add_patch(outer)
    # Inner dark cavity ellipse
    ax.add_patch(Ellipse((x, y + 32), 102, 20, facecolor=c_inner, edgecolor="#5F6973", lw=0.7, zorder=13))
    # Mid baffle rim
    ax.add_patch(Ellipse((x, y + 20), 82, 13, facecolor="#9AA3AB", edgecolor="#4F5861", lw=0.6, zorder=13))
    ax.add_patch(Ellipse((x, y + 22), 70, 9, facecolor="#2C3238", edgecolor="none", zorder=14))
    # Central telescope barrel sticking up
    ax.add_patch(Rectangle((x - 9, y + 18), 18, 22, facecolor="#B2B9C0", edgecolor="#4F5861", lw=0.6, zorder=15))
    # Spacecraft bus below cone
    ax.add_patch(Rectangle((x - 20, y - 40), 40, 20, facecolor="#78828C", edgecolor="#3B4249", lw=0.7, zorder=12))
    ax.add_patch(Rectangle((x - 10, y - 36), 20, 12, facecolor="#D6C69C", edgecolor="#555A60", lw=0.4, zorder=13))
    # Small side solar wing
    ax.add_patch(Polygon([(x + 19, y - 34), (x + 48, y - 44), (x + 46, y - 28), (x + 19, y - 22)],
                         closed=True, facecolor="#2C4D75", edgecolor="#1E334E", lw=0.6, zorder=12))


def _draw_hubble(ax, x, y, c_body="#C6CDD3", c_panel="#284366"):
    """Hubble space telescope icon."""
    # Solar panels (angled dark blue)
    left_panel = Polygon(
        [(x - 62, y + 32), (x - 42, y + 42), (x - 8, y + 2), (x - 24, y - 8)],
        closed=True, facecolor=c_panel, edgecolor="#17283D", lw=0.7, zorder=11
    )
    right_panel = Polygon(
        [(x + 14, y - 6), (x + 32, y + 6), (x + 62, y - 34), (x + 44, y - 44)],
        closed=True, facecolor=c_panel, edgecolor="#17283D", lw=0.7, zorder=11
    )
    ax.add_patch(left_panel)
    ax.add_patch(right_panel)
    # Main silver cylinder tilted ~ -28 deg
    tube = Polygon(
        [(x - 44, y + 18), (x + 28, y - 24), (x + 42, y - 4), (x - 30, y + 38)],
        closed=True, facecolor=c_body, edgecolor="#4A5056", lw=0.8, zorder=13
    )
    ax.add_patch(tube)
    # Aft shroud wider section
    aft = Polygon(
        [(x + 4, y - 10), (x + 34, y - 28), (x + 50, y - 3), (x + 20, y + 15)],
        closed=True, facecolor="#A4AEB6", edgecolor="#4A5056", lw=0.8, zorder=14
    )
    ax.add_patch(aft)
    # Aperture door
    door = Polygon(
        [(x - 44, y + 18), (x - 60, y + 28), (x - 46, y + 46), (x - 30, y + 38)],
        closed=True, facecolor="#DDE2E6", edgecolor="#4A5056", lw=0.6, zorder=12
    )
    ax.add_patch(door)
    # Dark interior aperture
    ax.add_patch(Ellipse((x - 37, y + 28), 11, 22, angle=-30, facecolor="#1F2429", edgecolor="#60676E", lw=0.5, zorder=14))
    # Subtle metallic band
    ax.plot([x - 16, x - 2], [y + 2, y + 22], color="#5B636B", lw=1.0, zorder=15)


def _draw_xuntian(ax, x, y, c_body="#DFE4E8", c_panel="#244C7E"):
    """Xuntian space telescope icon."""
    # Back solar wing
    w1 = Polygon(
        [(x - 2, y + 8), (x + 44, y + 40), (x + 56, y + 24), (x + 10, y - 8)],
        closed=True, facecolor=c_panel, edgecolor="#142C4A", lw=0.7, zorder=11
    )
    w2 = Polygon(
        [(x - 18, y - 10), (x - 62, y - 38), (x - 50, y - 52), (x - 6, y - 24)],
        closed=True, facecolor=c_panel, edgecolor="#142C4A", lw=0.7, zorder=11
    )
    ax.add_patch(w1)
    ax.add_patch(w2)
    # Truss struts
    for t in [0.25, 0.5, 0.75]:
        ax.plot([x - 2 + 46 * t, x + 10 + 46 * t], [y + 8 + 32 * t, y - 8 + 32 * t],
                color="#7EA6D4", lw=0.45, alpha=0.65, zorder=12)
        ax.plot([x - 18 - 44 * t, x - 6 - 44 * t], [y - 10 - 28 * t, y - 24 - 28 * t],
                color="#7EA6D4", lw=0.45, alpha=0.65, zorder=12)
    # White octagonal telescope body
    body = Polygon(
        [(x - 32, y - 6), (x + 22, y + 18), (x + 32, y - 2), (x - 22, y - 26)],
        closed=True, facecolor=c_body, edgecolor="#4E565E", lw=0.8, zorder=13
    )
    ax.add_patch(body)
    # Sunshade hood
    ax.add_patch(Ellipse((x + 27, y + 8), 11, 21, angle=24, facecolor="#3A4149", edgecolor="#7B848C", lw=0.5, zorder=14))
    # Rear dark service module
    ax.add_patch(Polygon([(x - 32, y - 6), (x - 42, y - 10), (x - 32, y - 30), (x - 22, y - 26)],
                         closed=True, facecolor="#8E98A2", edgecolor="#4E565E", lw=0.7, zorder=12))


def _draw_iss(ax, x, y, c_panel="#495E78"):
    """International Space Station (ISS) miniature icon."""
    # Main integrated truss
    ax.plot([x - 66, x + 66], [y + 10, y - 10], color="#7A828A", lw=2.2, zorder=13)
    # 4 pairs of solar wings along the truss
    offsets = [-54, -36, 36, 54]
    for ox in offsets:
        yc = y - ox * (10.0 / 66.0)
        p_up = Polygon(
            [(x + ox - 5, yc + 4), (x + ox + 5, yc + 3), (x + ox + 11, yc + 36), (x + ox + 1, yc + 37)],
            closed=True, facecolor=c_panel, edgecolor="#2B3746", lw=0.45, zorder=12
        )
        p_dn = Polygon(
            [(x + ox - 5, yc - 4), (x + ox + 5, yc - 3), (x + ox - 1, yc - 36), (x + ox - 11, yc - 37)],
            closed=True, facecolor=c_panel, edgecolor="#2B3746", lw=0.45, zorder=12
        )
        ax.add_patch(p_up)
        ax.add_patch(p_dn)
    # Central pressurized modules
    ax.add_patch(Rectangle((x - 10, y - 26), 20, 52, facecolor="#D6DCE2", edgecolor="#555C63", lw=0.6, zorder=14))
    ax.add_patch(Rectangle((x - 24, y - 7), 48, 14, facecolor="#C1C9D0", edgecolor="#555C63", lw=0.6, zorder=14))
    # Radiators
    ax.add_patch(Rectangle((x - 22, y + 6), 8, 22, facecolor="#ECEFF2", edgecolor="#778089", lw=0.4, zorder=13))
    ax.add_patch(Rectangle((x + 14, y - 28), 8, 22, facecolor="#ECEFF2", edgecolor="#778089", lw=0.4, zorder=13))


def _draw_observatory_dome(ax, x, y):
    """Ground-based telescope observatory dome on Earth surface."""
    edge = "#7E7872"
    # Annex building
    ax.add_patch(Rectangle((x + 28, y - 34), 60, 42, facecolor="#CDC8C0", edgecolor=edge, lw=0.55, zorder=11))
    ax.add_patch(Rectangle((x + 42, y - 22), 14, 16, facecolor="#6C7176", edgecolor="none", zorder=12))
    ax.add_patch(Rectangle((x + 64, y - 24), 10, 14, facecolor="#5A5F64", edgecolor="none", zorder=12))
    # Cylindrical base tower
    ax.add_patch(Rectangle((x - 42, y - 36), 84, 58, facecolor="#B8B3AC", edgecolor=edge, lw=0.55, zorder=12))
    # Base shading ring
    ax.add_patch(Rectangle((x - 44, y + 18), 88, 7, facecolor="#9B9690", edgecolor=edge, lw=0.5, zorder=13))
    # Hemispherical silver dome
    dome = Wedge((x, y + 25), 42, 0, 180, facecolor="#DDDAD5", edgecolor=edge, lw=0.6, zorder=13)
    ax.add_patch(dome)
    # Curved dome highlight & shutter slit
    ax.add_patch(Wedge((x - 6, y + 25), 34, 65, 165, facecolor="#EEECE8", edgecolor="none", zorder=13.5))
    shutter = Polygon(
        [(x - 8, y + 25), (x + 8, y + 25), (x + 4, y + 66), (x - 4, y + 66)],
        closed=True, facecolor="#94928E", edgecolor="#6B6864", lw=0.45, zorder=14
    )
    ax.add_patch(shutter)
    ax.plot([x, x], [y + 25, y + 66], color="#52504D", lw=0.7, zorder=15)


def _draw_balloon(ax, x, y):
    """SuperBIT stratospheric balloon observatory icon."""
    # Teardrop helium balloon using upper circle + lower tapered polygon
    theta = np.linspace(0, 2 * np.pi, 60)
    # Parametric teardrop shape
    bx = x + 32 * np.sin(theta) * (0.72 + 0.34 * np.cos(theta))
    by = y + 48 + 46 * np.cos(theta)
    # Pinch bottom tip smoothly
    taper = np.clip((by - (y + 2)) / 92.0, 0.0, 1.0)
    bx = x + (bx - x) * (0.16 + 0.84 * np.sqrt(taper))
    balloon = Polygon(np.column_stack([bx, by]), closed=True,
                      facecolor="#F2F6F8", edgecolor="#9AA8B2", lw=0.75, alpha=0.90, zorder=13)
    ax.add_patch(balloon)
    # Vertical seam lines
    for frac in (-0.42, 0.0, 0.42):
        sx = x + frac * 30 * np.sin(np.linspace(0, np.pi, 20))
        sy = y + 6 + 86 * np.linspace(0, 1, 20)
        ax.plot(sx, sy, color="#B6C3CC", lw=0.45, alpha=0.8, zorder=13.5)
    # Suspension tether + gondola box
    ax.plot([x - 4, x - 3], [y + 3, y - 10], color="#6E7880", lw=0.6, zorder=12)
    ax.plot([x + 4, x + 3], [y + 3, y - 10], color="#6E7880", lw=0.6, zorder=12)
    ax.add_patch(Rectangle((x - 5, y - 18), 10, 9, facecolor="#A6B1BA", edgecolor="#555F67", lw=0.5, zorder=13))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00545.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env or custom_env)

    if use_recolor:
        pal = get_palette("auto")
        c_arrakihs = pal[0 % len(pal)]
        c_spherex = pal[1 % len(pal)]
        c_hubble = pal[2 % len(pal)]
        c_xuntian = pal[3 % len(pal)]
        c_leader = pal[4 % len(pal)]
        c_earth_top = pal[1 % len(pal)]
        c_earth_bot = pal[0 % len(pal)]
        c_geo = pal[0 % len(pal)]
        c_meo = pal[2 % len(pal)]
    else:
        c_arrakihs = "#9B87D5"
        c_spherex = "#046B99"
        c_hubble = "#AEAEAE"
        c_xuntian = "#DD361C"
        c_leader = "#B22222"
        c_earth_top = "#68B6EE"
        c_earth_bot = "#479FE2"
        c_geo = "#26238A"
        c_meo = "#6866B8"

    cmap = plt.get_cmap(cmap_env) if cmap_env else _build_default_cmap()

    # Exact coordinate geometry matching 1704x1576 (AR = 1.0812)
    x_min, x_max = 0.0, 1913.0
    y_min, y_max = -152.0, 1750.0
    x_c = 484.0
    r0 = 3320.0
    y_peak0 = -6.0

    # Create figure sized to preserve exact aspect ratio including left axis margin
    fig = plt.figure(figsize=(8.6, 7.95), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.072, 0.008, 0.920, 0.984])
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_aspect("equal", adjustable="box")
    ax.set_facecolor("#FFFFFF")

    # 1. Atmospheric gradient & curved Earth surface
    nx, ny = 420, 260
    gx = np.linspace(x_min, x_max, nx)
    gy = np.linspace(y_min, 240.0, ny)
    XX, YY = np.meshgrid(gx, gy)
    earth_surf_grid = _arc_y(XX, 0.0, x_c=x_c, r0=r0, y_peak0=y_peak0)
    alt_grid = YY - earth_surf_grid

    rgba = np.ones((ny, nx, 4), dtype=float)
    # Atmosphere fade (alt from 0 to 230 km)
    atmo_t = np.clip(1.0 - alt_grid / 225.0, 0.0, 1.0) ** 1.85
    # Tint atmosphere very softly using cyan-blue (or recolor tint)
    if use_recolor:
        from matplotlib.colors import to_rgb
        er, eg, eb = to_rgb(c_earth_top)
        eb_r, eb_g, eb_b = to_rgb(c_earth_bot)
        ar, ag, ab = (0.72 + 0.28 * er, 0.86 + 0.14 * eg, 0.90 + 0.10 * eb)
    else:
        ar, ag, ab = (0.64, 0.85, 0.93)
        er, eg, eb = (0.40, 0.70, 0.93)
        eb_r, eb_g, eb_b = (0.28, 0.62, 0.89)

    mask_atmo = alt_grid >= 0
    rgba[mask_atmo, 0] = 1.0 - (1.0 - ar) * atmo_t[mask_atmo]
    rgba[mask_atmo, 1] = 1.0 - (1.0 - ag) * atmo_t[mask_atmo]
    rgba[mask_atmo, 2] = 1.0 - (1.0 - ab) * atmo_t[mask_atmo]

    # Earth interior gradient
    mask_earth = alt_grid < 0
    depth_t = np.clip(-alt_grid / 150.0, 0.0, 1.0)
    rgba[mask_earth, 0] = er + (eb_r - er) * depth_t[mask_earth]
    rgba[mask_earth, 1] = eg + (eb_g - eg) * depth_t[mask_earth]
    rgba[mask_earth, 2] = eb + (eb_b - eb) * depth_t[mask_earth]

    ax.imshow(rgba, extent=[x_min, x_max, y_min, 240.0], origin="lower", aspect="auto", zorder=0, interpolation="bilinear")

    # 2. Generate dense satellite constellation triangle field
    rng = np.random.default_rng(42)
    x_cloud_min = 505.0

    # Helper to sample triangles along an altitude band
    xs_all, alts_all, cvals_all, sizes_all, alphas_all = [], [], [], [], []

    def add_band(n, alt_lo, alt_hi, c_lo, c_hi, size=34, alpha=0.80, skew=1.0, x_lo=x_cloud_min, x_hi=x_max + 20):
        xs = rng.uniform(x_lo, x_hi, n)
        u = rng.random(n) ** skew
        alts = alt_lo + (alt_hi - alt_lo) * u
        cv = np.clip(c_lo + (c_hi - c_lo) * u + rng.normal(0, 0.035, n), 0.0, 1.0)
        xs_all.append(xs)
        alts_all.append(alts)
        cvals_all.append(cv)
        sizes_all.append(np.full(n, size))
        alphas_all.append(np.full(n, alpha))

    # Sparse upper LEO fringes (1260 - 1360 km)
    add_band(18, 1265, 1345, 0.84, 0.90, size=36, alpha=0.68, x_lo=590)

    # Dense OneWeb / Telesat shell (1200 km iconic deep purple ribbon!)
    add_band(240, 1196, 1204, 0.86, 0.95, size=40, alpha=0.90)

    # HVNET shell (1150 km slate-blue ribbon)
    add_band(90, 1144, 1154, 0.56, 0.66, size=36, alpha=0.84)

    # Mid-upper LEO scatter (860 - 1135 km: Hongyan, Hongyun, Xingwang, KLEO, SpinLaunch)
    add_band(280, 880, 1130, 0.56, 0.78, size=35, alpha=0.74)
    add_band(95, 960, 1080, 0.60, 0.74, size=34, alpha=0.76)

    # Mid LEO transition (655 - 880 km: Guangwang, Rassvet, Qianfan, Bluewalker, Ningxia)
    add_band(360, 675, 880, 0.48, 0.70, size=35, alpha=0.76)
    add_band(160, 642, 685, 0.41, 0.56, size=36, alpha=0.80)

    # Kuiper shell rim (628 - 645 km) bright yellow-green top crest
    add_band(240, 622, 644, 0.34, 0.39, size=42, alpha=0.92)

    # Ultra-dense LEO core (335 - 635 km: Cinnamon-937, Semaphore, Starlink, Globalstar3, Yinhe)
    add_band(2100, 395, 632, 0.04, 0.36, size=46, alpha=0.84)
    add_band(1400, 425, 622, 0.00, 0.32, size=50, alpha=0.78)
    add_band(950, 345, 455, 0.00, 0.25, size=45, alpha=0.82)

    # Lower LEO tapering fringe (245 - 350 km: Hanwha, Honghu-3, Astra)
    add_band(220, 290, 355, 0.02, 0.28, size=38, alpha=0.72, skew=0.75)
    add_band(55, 240, 300, 0.05, 0.26, size=34, alpha=0.60, skew=0.68)

    xs_cat = np.concatenate(xs_all)
    alts_cat = np.concatenate(alts_all)
    cvals_cat = np.concatenate(cvals_all)
    sizes_cat = np.concatenate(sizes_all)
    ys_cat = _arc_y(xs_cat, alts_cat, x_c=x_c, r0=r0, y_peak0=y_peak0)

    # Draw lower layers first, higher ribbons on top for crisp shell layering
    order = np.argsort(alts_cat)
    # Shuffle slightly inside main dense green core so yellow/green interleave naturally
    core_mask = (alts_cat[order] >= 330) & (alts_cat[order] <= 630)
    core_idx = np.where(core_mask)[0]
    rng.shuffle(order[core_idx])

    colors_cat = cmap(cvals_cat[order])
    colors_cat[:, 3] = np.concatenate(alphas_all)[order]
    ax.scatter(
        xs_cat[order], ys_cat[order],
        s=sizes_cat[order], marker="^", c=colors_cat,
        edgecolors="none", linewidths=0, zorder=3, rasterized=False
    )

    # 3. Top bands: Geosynchronous (36,000 km -> y=1700) & SferaCon (8,000 km -> y=1550)
    n_geo = 185
    gx_s = np.sort(rng.uniform(525, 1900, n_geo))
    gy_s = 1700.0 + rng.uniform(-11, 12, n_geo)
    if cmap_env:
        geo_c = cmap(np.full(n_geo, 0.96))
        geo_c[:, 3] = rng.uniform(0.75, 0.95, n_geo)
    else:
        geo_c = c_geo
    ax.scatter(gx_s, gy_s, s=36, marker="^", c=geo_c, edgecolors="none", alpha=0.86 if not cmap_env else None, zorder=5)

    n_meo = 64
    mx_s = np.sort(rng.uniform(515, 1900, n_meo))
    my_s = 1550.0 + rng.uniform(-9, 10, n_meo)
    if cmap_env:
        meo_c = cmap(np.full(n_meo, 0.78))
        meo_c[:, 3] = rng.uniform(0.72, 0.92, n_meo)
    else:
        meo_c = c_meo
    ax.scatter(mx_s, my_s, s=36, marker="^", c=meo_c, edgecolors="none", alpha=0.80 if not cmap_env else None, zorder=5)

    # 4. Hatched break bands between 36,000 / 8,000 / 1,400
    for y_lo, y_hi in [(1450.0, 1500.0), (1600.0, 1650.0)]:
        band = Rectangle(
            (x_min, y_lo), x_max - x_min, y_hi - y_lo,
            facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.85,
            hatch="/", zorder=8
        )
        ax.add_patch(band)
        # Re-stroke top and bottom band borders crisply
        ax.plot([x_min, x_max], [y_lo, y_lo], color="#1A1A1A", lw=0.85, zorder=9)
        ax.plot([x_min, x_max], [y_hi, y_hi], color="#1A1A1A", lw=0.85, zorder=9)

    # 5. Observatory orbital dashed curves
    x_curve = np.linspace(10.0, x_max, 500)
    curves = [
        (800.0, c_arrakihs, (0, (5.5, 3.2)), 2.5, 10.0),
        (650.0, c_spherex, (0, (5.5, 3.2)), 2.5, 10.0),
        (540.0, c_hubble, (0, (5.5, 3.2)), 2.5, 10.0),
        (445.0, c_xuntian, (0, (5.5, 3.2)), 2.5, 10.0),
    ]
    for alt, col, ls, lw, x_start in curves:
        xc = x_curve[x_curve >= x_start]
        ax.plot(xc, _arc_y(xc, alt, x_c=x_c, r0=r0, y_peak0=y_peak0),
                color=col, linestyle=ls, linewidth=lw, zorder=7)

    # ISS dotted black curve
    x_iss = x_curve[x_curve >= 485.0]
    ax.plot(x_iss, _arc_y(x_iss, 405.0, x_c=x_c, r0=r0, y_peak0=y_peak0),
            color="#111111", linestyle=(0, (1.1, 2.0)), linewidth=2.2, zorder=7)

    # Ground telescope horizon dashed line (0 km)
    ax.plot([0.0, 480.0], [0.0, 0.0], color="#8E969C", linestyle=(0, (2.2, 2.2)), linewidth=1.4, zorder=6)

    # SuperBIT balloon dashed grey curve
    x_sb = x_curve[x_curve >= 910.0]
    ax.plot(x_sb, _arc_y(x_sb, 42.0, x_c=x_c, r0=r0, y_peak0=y_peak0),
            color="#737B82", linestyle=(0, (5.0, 3.2)), linewidth=2.6, zorder=7)

    # 6. Observatory icons & clean labels
    _draw_arrakihs(ax, 195, _arc_y(195, 800.0, x_c=x_c, r0=r0, y_peak0=y_peak0))
    ax.text(370, _arc_y(370, 800.0, x_c=x_c, r0=r0, y_peak0=y_peak0) + 4, "ARRAKIHS",
            ha="center", va="center", fontsize=8.8, color="#111111",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.8, alpha=0.95), zorder=16)

    _draw_spherex(ax, 195, _arc_y(195, 650.0, x_c=x_c, r0=r0, y_peak0=y_peak0))
    ax.text(370, _arc_y(370, 650.0, x_c=x_c, r0=r0, y_peak0=y_peak0) + 4, "SPHEREx",
            ha="center", va="center", fontsize=8.8, color="#111111",
            bbox=dict(facecolor="white", edgecolor="none", pad=1.8, alpha=0.95), zorder=16)

    _draw_hubble(ax, 195, _arc_y(195, 540.0, x_c=x_c, r0=r0, y_peak0=y_peak0))
    ax.text(355, _arc_y(355, 540.0, x_c=x_c, r0=r0, y_peak0=y_peak0) + 4, "哈勃",
            ha="center", va="center", fontsize=9.0, color="#111111",
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0, alpha=0.95), zorder=16)

    _draw_xuntian(ax, 195, _arc_y(195, 445.0, x_c=x_c, r0=r0, y_peak0=y_peak0))
    ax.text(340, _arc_y(340, 445.0, x_c=x_c, r0=r0, y_peak0=y_peak0) + 4, "巡天",
            ha="center", va="center", fontsize=9.0, color="#111111",
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0, alpha=0.95), zorder=16)

    _draw_iss(ax, 455, _arc_y(455, 405.0, x_c=x_c, r0=r0, y_peak0=y_peak0) - 6)
    ax.text(455, _arc_y(455, 405.0, x_c=x_c, r0=r0, y_peak0=y_peak0) - 62, "国际空间站",
            ha="center", va="center", fontsize=8.6, color="#111111", zorder=16)

    _draw_observatory_dome(ax, 488, -2)
    ax.text(245, 36, "地面望远镜", ha="center", va="center", fontsize=9.2, color="#111111", zorder=16)

    _draw_balloon(ax, 848, -2)
    ax.text(1145, 46, "SuperBIT（气球观测台）", ha="center", va="center", fontsize=9.0, color="#111111", zorder=16)

    # Top band titles & triangle legend
    ax.text(45, 1700, "地球同步轨道卫星 (1,845)", ha="left", va="center", fontsize=9.2, color="#111111", zorder=12)
    ax.text(45, 1550, "SferaCon 星座 (640)", ha="left", va="center", fontsize=9.2, color="#111111", zorder=12)
    ax.text(620, -92, "地球", ha="center", va="center", fontsize=9.8, color="#111111", zorder=12)

    # Triangle unit legend
    ax.scatter([70], [1312], s=38, marker="^", c=[c_geo if not cmap_env else cmap(0.95)], edgecolors="none", zorder=12)
    ax.text(98, 1312, "= ×10 颗卫星", ha="left", va="center", fontsize=9.0, color="#111111", zorder=12)

    # 7. Right-side constellation callout ladder (red backbone + white-boxed Chinese labels)
    x_stem = 1445.0
    # Main vertical red backbone from OneWeb phase 2 down to Astra
    ax.plot([x_stem, x_stem], [160.0, 1210.0], color=c_leader, lw=1.05, zorder=11)

    lbl_bbox = dict(facecolor="#FFFFFF", edgecolor="none", pad=1.8, alpha=0.95)
    lbl_kw = dict(fontsize=8.3, color="#111111", va="center", bbox=lbl_bbox, zorder=15)

    # Centered labels sitting directly on the stem (with crisp white boxes)
    centered_callouts = [
        (x_stem, 1242.0, "一网二期 (6,372)"),
        (x_stem, 1134.0, "鸿雁 (320)"),
        (x_stem, 872.0, "SpinLaunch (1,190)"),
        (x_stem, 648.0, "柯伊伯 (3,232)"),
        (x_stem, 200.0, "鸿鹄三号 (10,000)"),
        (x_stem, 138.0, "Astra (13,620)"),
    ]
    for lx, ly, text in centered_callouts:
        ax.text(lx, ly, text, ha="center", **lbl_kw)

    # Left-side callouts: (text, label_y, tick_y_on_stem)
    left_callouts = [
        ("Telesat (300)", 1205.0, 1205.0),
        ("HVNET (1,440)", 1068.0, 1068.0),
        ("虹云 (80)", 998.0, 998.0),
        ("星网 (966)", 928.0, 928.0),
        ("广网 (12,992)", 816.0, 816.0),
        ("Rassvet (900)", 752.0, 752.0),
        ("宁夏一号 (50)", 694.0, 694.0),
        ("全球星3 (3,080)", 576.0, 576.0),
        ("银河航天 (1,000)", 492.0, 492.0),
        ("星链一代 (4,408)", 428.0, 428.0),
        ("星链二代第一部分 (7,462)", 346.0, 346.0),
        ("韩华 (2,000)", 256.0, 256.0),
    ]
    for text, ly, ty in left_callouts:
        gap = 98.0 if "全球星3" in text else (46.0 if "Telesat" in text else 28.0)
        if "星链二代第一部分" in text:
            gap = 38.0
        ax.plot([x_stem - gap + 6, x_stem], [ty, ty], color=c_leader, lw=0.95, zorder=11)
        ax.text(x_stem - gap, ly, text, ha="right", **lbl_kw)

    # Right-side callouts: (text, label_y, tick_y_on_stem)
    right_callouts = [
        ("一网一期 (716)", 1034.0, 1034.0),
        ("KLEO (300)", 964.0, 964.0),
        ("千帆 (32)", 794.0, 794.0),
        ("Bluewalker (243)", 726.0, 726.0),
        ("星盾 (32)", 562.0, 562.0),
        ("肉桂-937 (337,323)", 490.0, 490.0),
        ("信号旗 (116,640)", 416.0, 416.0),
        ("Lynk (2,000)", 358.0, 358.0),
        ("星链二代第二部分 (30,436)", 294.0, 294.0),
    ]
    for text, ly, ty in right_callouts:
        gap = 26.0
        if "星盾" in text:
            # Place slightly left of stem to match reference layout
            ax.text(x_stem - 2, ly, text, ha="center", **lbl_kw)
            continue
        ax.plot([x_stem, x_stem + gap - 6], [ty, ty], color=c_leader, lw=0.95, zorder=11)
        ax.text(x_stem + gap, ly, text, ha="left", **lbl_kw)

    # 8. Axes styling (exact Nature ticks and clean frame)
    yticks = [0, 200, 400, 600, 800, 1000, 1200, 1400, 1550, 1700]
    ylabels = ["0", "200", "400", "600", "800", "1,000", "1,200", "1,400", "8,000", "36,000"]
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=9.2, color="#111111")
    ax.set_xticks([])
    ax.tick_params(axis="y", direction="in", length=11, width=0.85, pad=6, colors="#111111", left=True, right=False)
    ax.set_ylabel("轨道高度 (km)", fontsize=10.5, color="#111111", labelpad=8)
    # Center ylabel cleanly on the 0..1400 segment
    ax.yaxis.set_label_coords(-0.064, (700.0 - y_min) / (y_max - y_min))

    ax.spines["top"].set_visible(True)
    ax.spines["bottom"].set_visible(True)
    ax.spines["left"].set_visible(True)
    ax.spines["right"].set_visible(False)
    for sp in ("top", "bottom", "left"):
        ax.spines[sp].set_color("#111111")
        ax.spines[sp].set_linewidth(0.85)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    main()
