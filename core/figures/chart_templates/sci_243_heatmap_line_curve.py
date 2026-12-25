import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return original cool cyan-slate-indigo-black colormap or recolored theme cmap."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env), True

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        pal = get_palette("auto")
        stops = [
            (0.00, "#FFFFFF"),
            (0.28, pal[0]),
            (0.65, pal[1] if len(pal) > 1 else pal[0]),
            (1.00, pal[2] if len(pal) > 2 else "#111111"),
        ]
        return mcolors.LinearSegmentedColormap.from_list("nma_theme_seq", stops), True

    # Exact Nature Nanotechnology cool-mist -> slate -> indigo-charcoal -> black ramp
    stops = [
        (0.00, "#F9FBFB"),
        (0.12, "#ECF2F2"),
        (0.28, "#C7D8D8"),
        (0.45, "#92AAB0"),
        (0.62, "#606B7D"),
        (0.77, "#3B394B"),
        (0.90, "#1A1824"),
        (1.00, "#050508"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("natnano_rpp", stops), False


def _build_accent_color(recolored: bool) -> str:
    if recolored:
        pal = get_palette("auto")
        return pal[0] if pal else "#E64B35"
    return "#FA1414"


def _slice_corners(i: int):
    """
    Return (BL, BR, TR, TL) in canvas coordinates [0, 1836] x [0, 606] (y up).
    Reproduces the slight oblique 3D perspective sequence across d = [60, 47.5, 35, 22.5, 10] nm.
    """
    t = i / 4.0
    x_bl = 188.0 + t * (1452.0 - 188.0)
    y_bl = 211.0 + t * (122.0 - 211.0)
    h_l = 298.0
    w = 191.0 + t * 2.0
    # Right edge sits slightly higher and foreshortened by ~5 px (3D depth along k_x)
    dy_b = 13.0 + t * 2.0
    h_r = h_l - (5.0 - t * 0.5)
    # Very slight inward vertical convergence near the edges
    tl_dx = -1.5 + t * 0.5
    tr_dx = 1.0 - t * 0.5

    bl = np.array([x_bl, y_bl])
    tl = np.array([x_bl + tl_dx, y_bl + h_l])
    br = np.array([x_bl + w, y_bl + dy_b])
    tr = np.array([x_bl + w + tr_dx, y_bl + dy_b + h_r])
    return bl, br, tr, tl


def _bilinear_map(bl, br, tr, tl, s, t):
    """Map normalized slice coords s in [-1, 1], t in [-1, 1] to 2D canvas coords."""
    u = 0.5 * (s + 1.0)
    v = 0.5 * (t + 1.0)
    if np.ndim(u) == 0:
        return bl * (1.0 - u) * (1.0 - v) + br * u * (1.0 - v) + tr * u * v + tl * (1.0 - u) * v
    return (
        bl.reshape((2,) + (1,) * u.ndim) * (1.0 - u) * (1.0 - v)
        + br.reshape((2,) + (1,) * u.ndim) * u * (1.0 - v)
        + tr.reshape((2,) + (1,) * u.ndim) * u * v
        + tl.reshape((2,) + (1,) * u.ndim) * (1.0 - u) * v
    )


def _compute_field(slice_idx: int, s: np.ndarray, t: np.ndarray) -> np.ndarray:
    """
    Synthetic Im(r_pp(k_x, k_y)) isofrequency dispersion field across the
    elliptical (d=60 nm) -> canalized/flat (d=22.5 nm) -> hyperbolic (d=10 nm) transition.
    Calibrated to soft misty slate-indigo Lorentzian tails and luminous light-cone rim.
    """
    # Slice parameters ordered from d = 60, 47.5, 35, 22.5, 10 nm
    s0_list = [0.186, 0.181, 0.178, 0.176, 0.172]
    alpha_list = [-0.0110, -0.0050, 0.0010, 0.0080, 0.0365]
    w_core_list = [0.048, 0.044, 0.040, 0.036, 0.035]
    w_lor_list = [0.105, 0.092, 0.080, 0.070, 0.066]
    w_out_list = [0.260, 0.220, 0.185, 0.160, 0.150]
    amp_core_list = [0.22, 0.26, 0.31, 0.35, 0.38]
    amp_lor_list = [0.23, 0.24, 0.24, 0.23, 0.22]
    in_fill_list = [0.17, 0.135, 0.105, 0.075, 0.055]
    out_fill_list = [0.125, 0.108, 0.092, 0.078, 0.068]
    env_decay_list = [0.42, 0.32, 0.24, 0.18, 0.15]
    base_tint_list = [0.025, 0.024, 0.023, 0.022, 0.022]

    s0 = s0_list[slice_idx]
    alpha = alpha_list[slice_idx]
    w_core = w_core_list[slice_idx]
    w_lor = w_lor_list[slice_idx]
    w_out = w_out_list[slice_idx]
    amp_core = amp_core_list[slice_idx]
    amp_lor = amp_lor_list[slice_idx]
    in_fill = in_fill_list[slice_idx]
    out_fill = out_fill_list[slice_idx]
    env_decay = env_decay_list[slice_idx]
    base_tint = base_tint_list[slice_idx]

    r = np.sqrt(s * s + t * t)
    r0 = 0.176

    # Smooth dispersion branch curve s_peak(t)
    s_peak = np.sqrt(np.maximum(s0 * s0 + alpha * t * t, 0.012))
    ds = np.abs(np.abs(s) - s_peak)

    # Gradual broadening toward top/bottom edges
    w_c_eff = w_core * (1.0 + 0.45 * (t * t) * (0.55 + 0.45 * (1.0 - slice_idx / 4.0)))
    w_l_eff = w_lor * (1.0 + 0.42 * (t * t) * (0.55 + 0.45 * (1.0 - slice_idx / 4.0)))

    # Core + Lorentzian resonance peak + subtle atmospheric interior/outer haze
    core = amp_core * np.exp(-(ds / w_c_eff) ** 2)
    lorentz = amp_lor / (1.0 + (ds / w_l_eff) ** 2)
    inside_band = 1.0 / (1.0 + np.exp((np.abs(s) - s_peak) / 0.055))
    halo_in = in_fill * inside_band * (1.0 - 0.30 * t * t)
    halo_out = out_fill / (1.0 + (ds / w_out) ** 2)

    # Strongest peak just above/below the light-cone waist, softening toward edges and t=0
    waist_boost = 1.0 + 0.24 * np.exp(-((np.abs(t) - 0.24) / 0.24) ** 2)
    equator_dip = 1.0 - 0.38 * np.exp(-(t / 0.13) ** 2)
    env_t = 1.0 - env_decay * (t ** 2)

    # Smooth lateral falloff so slice edges stay airy
    side_damp = np.exp(-np.maximum(np.abs(s) - 0.42, 0.0) ** 2 / 0.25)
    pol = (core + lorentz + halo_in + halo_out) * waist_boost * equator_dip * env_t * side_damp

    # Soft mask inside the light-cone oval (preserves luminous pale cool interior)
    outside = 1.0 / (1.0 + np.exp(-(r - r0) / 0.012))
    inside_val = 0.045 + 0.085 * np.clip(r / r0, 0.0, 1.0) ** 2.5

    # Crisp slate-indigo light-cone boundary ring (distinct all the way around)
    theta = np.arctan2(t, s)
    ring_mod = 0.78 + 0.18 * np.cos(2.0 * theta) + 0.05 * np.cos(10.0 * theta)
    ring = ring_mod * 0.74 * np.exp(-((r - r0) / 0.015) ** 2)

    # Subtle bright halo right inside the light-cone rim for crisp contrast
    inner_glow = 0.045 * np.exp(-((r - (r0 - 0.024)) / 0.015) ** 2)

    field = outside * pol + (1.0 - outside) * inside_val
    field = np.maximum(field, ring)
    field = field - inner_glow + base_tint * (1.0 - 0.55 * np.clip(r / 1.15, 0.0, 1.0))

    # Extra soft cool mist flanking thick elliptical slices
    if slice_idx == 0:
        field += 0.036 * np.exp(-(t / 0.90) ** 2) * np.exp(-(s / 0.58) ** 2)
    elif slice_idx == 1:
        field += 0.020 * np.exp(-(t / 0.92) ** 2) * np.exp(-(s / 0.55) ** 2)

    return np.clip(field, 0.0, 0.96)


def _draw_red_icon(ax, bl, br, tr, tl, icon_type: str, color: str):
    """Draw the red topological IFC schematic icon directly in the slice plane."""
    lw = 1.95
    if icon_type == "ellipse":
        ang = np.linspace(0.0, 2.0 * np.pi, 160)
        s = 0.56 + 0.135 * np.cos(ang)
        t = 0.0 + 0.215 * np.sin(ang)
        pts = _bilinear_map(bl, br, tr, tl, s, t)
        ax.plot(pts[0], pts[1], color=color, lw=lw, solid_capstyle="round", zorder=6)
    elif icon_type == "parallel":
        t_line = np.linspace(-0.215, 0.215, 40)
        for s_pos in (0.50, 0.71):
            s_line = np.full_like(t_line, s_pos)
            pts = _bilinear_map(bl, br, tr, tl, s_line, t_line)
            ax.plot(pts[0], pts[1], color=color, lw=lw, solid_capstyle="round", zorder=6)
    elif icon_type == "hyperbola":
        t_curve = np.linspace(-0.265, 0.265, 100)
        s_center = 0.59
        a = 0.068
        b = 0.48
        offset = np.sqrt(a * a + (b * t_curve) ** 2)
        for sign in (-1.0, 1.0):
            s_curve = s_center + sign * offset
            pts = _bilinear_map(bl, br, tr, tl, s_curve, t_curve)
            ax.plot(pts[0], pts[1], color=color, lw=lw, solid_capstyle="round", zorder=6)


def main():
    W, H = 1836.0, 606.0
    fig_w = 10.2
    fig_h = fig_w * (H / W)

    cmap, recolored = _build_colormap()
    accent_color = _build_accent_color(recolored)

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Compute slice corner coordinates
    slices = [_slice_corners(i) for i in range(5)]

    # Bottom thickness axis line (behind slices for exact 3D occlusion)
    p_start = slices[0][0]  # 60 nm
    p_end = slices[4][0]    # 10 nm
    ax.plot(
        [p_start[0], p_end[0]],
        [p_start[1], p_end[1]],
        color="#1A1A1A",
        lw=0.85,
        solid_capstyle="butt",
        zorder=1,
    )

    axis_vec = p_end - p_start
    axis_angle_deg = float(np.degrees(np.arctan2(axis_vec[1], axis_vec[0])))

    # Thickness ticks and labels: 60 -> 10 in steps of 5 nm
    thickness_vals = [60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 10]
    for d in thickness_vals:
        frac = (60.0 - d) / 50.0
        pt = p_start + frac * axis_vec
        # Short upward tick (drawn behind slices so obscured ticks tuck cleanly behind)
        ax.plot([pt[0], pt[0]], [pt[1], pt[1] + 9.0], color="#1A1A1A", lw=0.8, zorder=2)
        ax.text(
            pt[0] - 1.5,
            pt[1] - 13.0,
            f"{d}",
            ha="center",
            va="top",
            fontsize=8.8,
            color="#111111",
            zorder=5,
        )

    # Tilted bottom axis title
    mid_axis = 0.5 * (p_start + p_end)
    ax.text(
        mid_axis[0] + 10.0,
        mid_axis[1] - 58.0,
        "厚度 (nm)",
        ha="center",
        va="top",
        rotation=axis_angle_deg,
        fontsize=10.2,
        color="#111111",
        zorder=5,
    )

    # Render the 5 warped 2D isofrequency heatmaps
    ns, nt = 200, 250
    s_grid = np.linspace(-1.0, 1.0, ns)
    t_grid = np.linspace(-1.0, 1.0, nt)
    S, T = np.meshgrid(s_grid, t_grid)

    icons = {0: "ellipse", 3: "parallel", 4: "hyperbola"}
    for i, (bl, br, tr, tl) in enumerate(slices):
        field = _compute_field(i, S, T)
        pts = _bilinear_map(bl, br, tr, tl, S, T)
        ax.pcolormesh(
            pts[0],
            pts[1],
            field,
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            shading="gouraud",
            rasterized=True,
            zorder=3,
        )
        # Crisp thin dark frame around each slice
        poly = Polygon(
            [bl, br, tr, tl],
            closed=True,
            fill=False,
            edgecolor="#141414",
            linewidth=0.82,
            joinstyle="miter",
            zorder=4,
        )
        ax.add_patch(poly)

        if i in icons:
            _draw_red_icon(ax, bl, br, tr, tl, icons[i], accent_color)

    # Slice 0 (60 nm) left-edge k_y ticks and labels
    bl0, br0, tr0, tl0 = slices[0]
    for ky_val in (5, 0, -5):
        t_pos = ky_val / 7.5
        p_out = _bilinear_map(bl0, br0, tr0, tl0, -1.0, t_pos)
        p_in = _bilinear_map(bl0, br0, tr0, tl0, -0.90, t_pos)
        ax.plot([p_out[0], p_in[0]], [p_out[1], p_in[1]], color="#111111", lw=0.85, zorder=5)
        ax.text(
            p_out[0] - 11.0,
            p_out[1],
            f"{ky_val}" if ky_val >= 0 else "−5",
            ha="right",
            va="center",
            fontsize=8.4,
            color="#111111",
            zorder=5,
        )
    p_ky_mid = _bilinear_map(bl0, br0, tr0, tl0, -1.0, 0.0)
    ax.text(
        p_ky_mid[0] - 58.0,
        p_ky_mid[1] + 2.0,
        "$k_y$",
        ha="center",
        va="center",
        fontsize=10.2,
        color="#111111",
        zorder=5,
    )

    # Slice 4 (10 nm) bottom-edge k_x ticks and labels
    bl4, br4, tr4, tl4 = slices[4]
    for s_pos, lbl in ((-0.66, None), (0.0, "0"), (0.66, None)):
        p_out = _bilinear_map(bl4, br4, tr4, tl4, s_pos, -1.0)
        p_in = _bilinear_map(bl4, br4, tr4, tl4, s_pos, -0.91)
        ax.plot([p_out[0], p_in[0]], [p_out[1], p_in[1]], color="#111111", lw=0.85, zorder=5)
        if lbl is not None:
            ax.text(
                p_out[0] + 1.0,
                p_out[1] - 14.0,
                lbl,
                ha="center",
                va="top",
                fontsize=8.4,
                color="#111111",
                zorder=5,
            )
    p_kx_mid = _bilinear_map(bl4, br4, tr4, tl4, 0.0, -1.0)
    ax.text(
        p_kx_mid[0] + 1.0,
        p_kx_mid[1] - 52.0,
        "$k_x$",
        ha="center",
        va="top",
        fontsize=10.2,
        color="#111111",
        zorder=5,
    )

    # Colorbar to the right of Slice 4 (aligned to Slice 4 right edge)
    cb_x0, cb_x1 = 1672.0, 1705.0
    cb_y0, cb_y1 = br4[1], tr4[1]
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    ax.imshow(
        grad,
        extent=[cb_x0, cb_x1, cb_y0, cb_y1],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=3,
    )
    cb_rect = Polygon(
        [(cb_x0, cb_y0), (cb_x1, cb_y0), (cb_x1, cb_y1), (cb_x0, cb_y1)],
        closed=True,
        fill=False,
        edgecolor="#141414",
        linewidth=0.85,
        zorder=4,
    )
    ax.add_patch(cb_rect)
    ax.text(cb_x1 + 10.0, cb_y0 + 1.0, "0", ha="left", va="center", fontsize=8.4, color="#111111")
    ax.text(cb_x1 + 10.0, cb_y1 - 1.0, "1", ha="left", va="center", fontsize=8.4, color="#111111")
    ax.text(
        cb_x1 + 42.0,
        0.5 * (cb_y0 + cb_y1),
        "虚部 $\\mathrm{Im}(r_{\\mathrm{pp}})$",
        ha="center",
        va="center",
        rotation=-90,
        fontsize=9.8,
        color="#111111",
    )

    # Top panel label 'e' and centered wavelength title
    ax.text(58.0, 538.0, "e", ha="left", va="top", fontsize=14.2, fontweight="bold", color="#000000")
    ax.text(
        915.0,
        535.0,
        "波长 $\\lambda$ = 5,500 nm",
        ha="center",
        va="top",
        fontsize=10.6,
        color="#111111",
    )

    # Keep exact canvas bounds so aspect ratio matches reference 1:1
    ax.plot([0.0, W], [0.0, H], alpha=0.0)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
