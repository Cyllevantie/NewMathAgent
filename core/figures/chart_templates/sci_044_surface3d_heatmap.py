import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np

# ---------------------------------------------------------------------------
# NewMathAgent palette / colormap integration (optional runtime switching)
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette  # type: ignore
except Exception:
    get_palette = None

try:
    from core.figures.plot_utils import get_colormap  # type: ignore
except Exception:
    get_colormap = None


# ---------------------------------------------------------------------------
# Typography (Nature-style crisp sans-serif + Chinese consistency)
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["xtick.major.width"] = 0.75
plt.rcParams["ytick.major.width"] = 0.75
plt.rcParams["xtick.minor.width"] = 0.55
plt.rcParams["ytick.minor.width"] = 0.55
plt.rcParams["xtick.major.size"] = 3.2
plt.rcParams["ytick.major.size"] = 3.2
plt.rcParams["xtick.minor.size"] = 1.8


def _resolve_colors():
    """Return exact original Nature palette by default, or NMA palette if set."""
    use_nma = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_nma and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return {
                "red": pal[0],
                "blue": pal[1],
                "green": pal[2],
                "lavender": pal[3],
                "red_fill": _blend(pal[0], "#FFFFFF", 0.62),
                "blue_fill": _blend(pal[1], "#FFFFFF", 0.66),
                "frame_red": pal[0],
                "glow_red": _blend(pal[0], "#FFFFFF", 0.35),
                "glass_tint": _blend(pal[1], "#FFFFFF", 0.45),
                "spacer": _blend(pal[3], "#8888AA", 0.35),
                "arrow_gold": pal[4] if len(pal) > 4 else "#F6C83A",
            }
    return {
        "red": "#C82C26",
        "blue": "#1F3BC4",
        "green": "#008B5E",
        "lavender": "#8F9CFD",
        "red_fill": "#EFA5A1",
        "blue_fill": "#B6C6FC",
        "frame_red": "#C83420",
        "glow_red": "#FF6464",
        "glass_tint": "#8ACAF0",
        "spacer": "#928BB8",
        "arrow_gold": "#F9CE48",
    }


def _resolve_cmap():
    """Return exact periwinkle-white-crimson cmap by default, or NMA cmap if set."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        if get_colormap is not None:
            try:
                return get_colormap(cmap_name)
            except TypeError:
                try:
                    return get_colormap()
                except Exception:
                    pass
        try:
            return plt.get_cmap(cmap_name)
        except Exception:
            pass
    # Exact visual match to 09419_nature_Fig4.png diverging colorbar
    colors = [
        (0.00, "#7E94FA"),
        (0.24, "#97AAFD"),
        (0.46, "#D8DFFD"),
        (0.54, "#FFFFFF"),
        (0.67, "#F2B6B1"),
        (0.82, "#DC4840"),
        (0.93, "#C61D19"),
        (1.00, "#9E0B09"),
    ]
    return LinearSegmentedColormap.from_list("nature_ice_crimson", colors, N=256)


def _blend(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    )


def _shade_poly(ax, pts, color, edgecolor="none", lw=0.0, alpha=1.0, zorder=2):
    poly = Polygon(
        pts,
        closed=True,
        facecolor=color,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        joinstyle="round",
        zorder=zorder,
    )
    ax.add_patch(poly)
    return poly


def _draw_panel_a(ax, colors):
    """Draw 1:1 perspective 3D optical modulation cavity schematic."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Perspective camera projection matching original panel a tilt
    def proj(x, y, z):
        # x: right-front (-1..1), y: depth back (-1..1), z: height (0..1.5)
        yaw = np.deg2rad(-14.5)
        pitch = np.deg2rad(26.0)
        cx, sx = np.cos(yaw), np.sin(yaw)
        cp, sp = np.cos(pitch), np.sin(pitch)
        xr = x * cx - y * sx
        yr = x * sx + y * cx
        # Mild perspective factor
        cam_dist = 7.6
        yp = yr * cp - z * sp
        zp = yr * sp + z * cp
        scale = cam_dist / (cam_dist + yp)
        u = 0.455 + 0.245 * xr * scale
        v = 0.245 + 0.245 * zp * scale
        return (u, v)

    def box_corners(x0, x1, y0, y1, z0, z1):
        return {
            "000": proj(x0, y0, z0),
            "100": proj(x1, y0, z0),
            "110": proj(x1, y1, z0),
            "010": proj(x0, y1, z0),
            "001": proj(x0, y0, z1),
            "101": proj(x1, y0, z1),
            "111": proj(x1, y1, z1),
            "011": proj(x0, y1, z1),
        }

    # --- 1. Gold substrate slab ---
    gb = box_corners(-1.02, 1.02, -0.96, 0.96, -0.21, 0.0)
    # Subtle soft drop shadow beneath slab
    shadow_pts = [
        (gb["000"][0] - 0.005, gb["000"][1] - 0.008),
        (gb["100"][0] + 0.008, gb["100"][1] - 0.008),
        (gb["110"][0] + 0.008, gb["110"][1] - 0.002),
        (gb["010"][0] - 0.004, gb["010"][1] - 0.002),
    ]
    _shade_poly(ax, shadow_pts, "#000000", alpha=0.06, zorder=0.5)

    # Top gold face (gradient via thin strips along y for realistic metallic sheen)
    ny_g = 28
    for i in range(ny_g):
        t0, t1 = i / ny_g, (i + 1) / ny_g
        y_a = -0.96 + (0.96 - (-0.96)) * t0
        y_b = -0.96 + (0.96 - (-0.96)) * t1
        col = _blend("#A68049", "#E5C68C", 0.25 + 0.55 * (1.0 - abs(t0 - 0.35)))
        if t0 > 0.65:
            col = _blend(col, "#8F6A34", (t0 - 0.65) / 0.35 * 0.6)
        _shade_poly(
            ax,
            [proj(-1.02, y_a, 0), proj(1.02, y_a, 0), proj(1.02, y_b, 0), proj(-1.02, y_b, 0)],
            col,
            edgecolor=col,
            lw=0.4,
            zorder=1.0,
        )
    # Subtle golden glint on right-front area
    _shade_poly(
        ax,
        [proj(0.2, -0.96, 0), proj(1.02, -0.96, 0), proj(1.02, 0.25, 0), proj(0.2, 0.25, 0)],
        "#F3DEAA",
        alpha=0.18,
        zorder=1.1,
    )
    # Left side face of gold slab
    _shade_poly(
        ax,
        [gb["000"], gb["010"], gb["011"], gb["001"]],
        "#7D5929",
        edgecolor="#5B3F1B",
        lw=0.45,
        zorder=1.2,
    )
    # Front side face of gold slab (warm bronze-gold)
    _shade_poly(
        ax,
        [gb["000"], gb["100"], gb["101"], gb["001"]],
        "#A3793F",
        edgecolor="#6B4C20",
        lw=0.45,
        zorder=1.3,
    )
    # Slight highlight along front top bevel
    ax.plot(
        [gb["001"][0], gb["101"][0]],
        [gb["001"][1], gb["101"][1]],
        color="#ECCF92",
        lw=0.8,
        alpha=0.8,
        zorder=1.4,
    )
    ax.plot(
        [gb["001"][0], gb["011"][0]],
        [gb["001"][1], gb["011"][1]],
        color="#B89358",
        lw=0.6,
        alpha=0.7,
        zorder=1.4,
    )

    # --- 2. Thin translucent lavender spacer layer ---
    sp = box_corners(-0.82, 0.82, -0.78, 0.78, 0.0, 0.032)
    _shade_poly(
        ax,
        [sp["001"], sp["101"], sp["111"], sp["011"]],
        _blend(colors["spacer"], "#D8D6EE", 0.35),
        edgecolor="#6C6694",
        lw=0.55,
        alpha=0.72,
        zorder=1.8,
    )
    _shade_poly(
        ax,
        [sp["000"], sp["100"], sp["101"], sp["001"]],
        _blend(colors["spacer"], "#4E4970", 0.25),
        edgecolor="#5D5782",
        lw=0.45,
        alpha=0.85,
        zorder=1.9,
    )
    _shade_poly(
        ax,
        [sp["000"], sp["010"], sp["011"], sp["001"]],
        _blend(colors["spacer"], "#3D3859", 0.35),
        edgecolor="#4E4970",
        lw=0.45,
        alpha=0.85,
        zorder=1.9,
    )

    # --- 3. 2x2 translucent blue dielectric glass cavity array ---
    z_bot = 0.032
    z_top = 0.90
    gap = 0.035
    cells = [
        (-0.74, -gap / 2, gap / 2, 0.70),   # back-left
        (gap / 2, 0.74, gap / 2, 0.70),     # back-right
        (-0.74, -gap / 2, -0.70, -gap / 2), # front-left
        (gap / 2, 0.74, -0.70, -gap / 2),   # front-right
    ]

    glass_base = colors["glass_tint"]
    glass_deep = _blend(glass_base, "#3E89C4", 0.42)
    glass_bright = _blend(glass_base, "#EAF7FF", 0.62)
    edge_col = _blend(glass_base, "#2E75AD", 0.55)

    for idx, (x0, x1, y0, y1) in enumerate(cells):
        c = box_corners(x0, x1, y0, y1, z_bot, z_top)
        zord = 2.2 + idx * 0.6
        # Back face
        _shade_poly(
            ax,
            [c["010"], c["110"], c["111"], c["011"]],
            _blend(glass_deep, "#D8F0FD", 0.40),
            edgecolor=edge_col,
            lw=0.45,
            alpha=0.42,
            zorder=zord,
        )
        # Right internal face
        _shade_poly(
            ax,
            [c["100"], c["110"], c["111"], c["101"]],
            _blend(glass_base, "#DDF2FE", 0.25),
            edgecolor=edge_col,
            lw=0.45,
            alpha=0.48,
            zorder=zord + 0.1,
        )
        # Left visible face
        _shade_poly(
            ax,
            [c["000"], c["010"], c["011"], c["001"]],
            _blend(glass_base, "#4D9CD6", 0.22),
            edgecolor=edge_col,
            lw=0.55,
            alpha=0.58,
            zorder=zord + 0.2,
        )
        # Subtle glass reflection stripe on left face
        if idx in (0, 2):
            _shade_poly(
                ax,
                [
                    proj(x0, y0 + 0.10, z_bot + 0.04),
                    proj(x0, y0 + 0.28, z_bot + 0.04),
                    proj(x0, y0 + 0.28, z_top - 0.04),
                    proj(x0, y0 + 0.10, z_top - 0.04),
                ],
                glass_bright,
                alpha=0.28,
                zorder=zord + 0.25,
            )
        # Front visible face
        _shade_poly(
            ax,
            [c["000"], c["100"], c["101"], c["001"]],
            _blend(glass_base, "#CBEBFF", 0.22),
            edgecolor=edge_col,
            lw=0.55,
            alpha=0.56,
            zorder=zord + 0.3,
        )
        # Vertical specular highlight bar on front face
        xm1 = x0 + (x1 - x0) * 0.18
        xm2 = x0 + (x1 - x0) * 0.34
        _shade_poly(
            ax,
            [
                proj(xm1, y0, z_bot + 0.03),
                proj(xm2, y0, z_bot + 0.03),
                proj(xm2, y0, z_top - 0.03),
                proj(xm1, y0, z_top - 0.03),
            ],
            "#FFFFFF",
            alpha=0.34,
            zorder=zord + 0.35,
        )
        # Bottom subtle inner tint
        _shade_poly(
            ax,
            [c["000"], c["100"], c["110"], c["010"]],
            _blend(glass_deep, "#FFFFFF", 0.3),
            edgecolor=edge_col,
            lw=0.4,
            alpha=0.38,
            zorder=zord + 0.15,
        )
        # Top inner tint
        _shade_poly(
            ax,
            [c["001"], c["101"], c["111"], c["011"]],
            _blend(glass_bright, glass_base, 0.25),
            edgecolor="none",
            lw=0.0,
            alpha=0.32,
            zorder=zord + 0.4,
        )

    # --- 4. Crisp red 2x2 raised frame bars on top of the cavity ---
    z_f0, z_f1 = z_top - 0.012, z_top + 0.024
    f_col_top = _blend(colors["frame_red"], "#FF7B61", 0.16)
    f_col_side = _blend(colors["frame_red"], "#6E130B", 0.28)
    f_edge = _blend(colors["frame_red"], "#590E08", 0.42)

    def draw_bar(x0, x1, y0, y1, zord):
        b = box_corners(x0, x1, y0, y1, z_f0, z_f1)
        _shade_poly(ax, [b["000"], b["010"], b["011"], b["001"]], f_col_side, f_edge, 0.30, 0.98, zord)
        _shade_poly(ax, [b["000"], b["100"], b["101"], b["001"]], colors["frame_red"], f_edge, 0.30, 0.98, zord + 0.02)
        _shade_poly(ax, [b["100"], b["110"], b["111"], b["101"]], f_col_side, f_edge, 0.30, 0.95, zord + 0.01)
        _shade_poly(ax, [b["001"], b["101"], b["111"], b["011"]], f_col_top, f_edge, 0.30, 1.0, zord + 0.04)

    hw = 0.020
    # Outer back bar & left/right/middle/front bars ordered back-to-front
    draw_bar(-0.75, 0.75, 0.70 - hw, 0.70 + hw, 5.2)
    draw_bar(-0.75, -0.75 + 2 * hw, -0.70, 0.70, 5.35)
    draw_bar(-hw, hw, -0.70, 0.70, 5.45)
    draw_bar(0.75 - 2 * hw, 0.75, -0.70, 0.70, 5.55)
    draw_bar(-0.75, 0.75, -hw, hw, 5.65)
    draw_bar(-0.75, 0.75, -0.70 - hw, -0.70 + hw, 5.8)

    # --- 5. Glowing radial red aura + upward helical chiral wave ---
    center_wave_u, center_wave_v = proj(0.0, 0.0, 1.56)
    nx, ny = 180, 180
    gx = np.linspace(center_wave_u - 0.22, center_wave_u + 0.22, nx)
    gy = np.linspace(center_wave_v - 0.22, center_wave_v + 0.22, ny)
    GX, GY = np.meshgrid(gx, gy)
    r2 = ((GX - center_wave_u) / 0.13) ** 2 + ((GY - center_wave_v) / 0.145) ** 2
    glow = np.exp(-r2 * 1.55)
    glow_rgb = to_rgb(colors["glow_red"])
    rgba = np.zeros((ny, nx, 4))
    rgba[..., 0] = glow_rgb[0]
    rgba[..., 1] = glow_rgb[1]
    rgba[..., 2] = glow_rgb[2]
    rgba[..., 3] = np.clip(glow * 0.45, 0.0, 0.45)
    ax.imshow(
        rgba,
        extent=[gx.min(), gx.max(), gy.min(), gy.max()],
        origin="lower",
        interpolation="bilinear",
        zorder=6.0,
        aspect="auto",
    )

    # Vertical wave axis & top arrow
    ax.annotate(
        "",
        xy=(center_wave_u, center_wave_v + 0.205),
        xytext=(center_wave_u, center_wave_v - 0.165),
        arrowprops=dict(
            arrowstyle="-|>",
            color=colors["red"],
            lw=1.1,
            mutation_scale=9.0,
        ),
        zorder=6.3,
    )

    # Helical chiral light envelope (5.5 turns, Gaussian amplitude modulation)
    s = np.linspace(-1.0, 1.0, 420)
    env = np.exp(-2.8 * (s ** 2)) * 0.080
    turns = 5.5
    phase = 2.0 * np.pi * turns * s
    hx = center_wave_u + env * np.sin(phase)
    hy = center_wave_v + 0.012 + s * 0.160 + 0.009 * env * np.cos(phase)
    # Draw back/front depth cue by alpha splitting
    cos_p = np.cos(phase)
    for i in range(len(s) - 1):
        is_front = cos_p[i] >= 0
        ax.plot(
            hx[i : i + 2],
            hy[i : i + 2],
            color=colors["red"] if is_front else _blend(colors["red"], "#FFFFFF", 0.35),
            lw=1.45 if is_front else 1.0,
            alpha=0.95 if is_front else 0.72,
            solid_capstyle="round",
            zorder=6.5 if is_front else 6.1,
        )

    # --- 6. Slender golden horizontal +B arrow pointing left into the cavity ---
    y_arr = 0.358
    x_tip, x_neck, x_tail = 0.680, 0.718, 0.864
    t_half, h_half = 0.0095, 0.0255
    arrow_pts = [
        (x_tip, y_arr),
        (x_neck, y_arr + h_half),
        (x_neck, y_arr + t_half),
        (x_tail, y_arr + t_half),
        (x_tail, y_arr - t_half),
        (x_neck, y_arr - t_half),
        (x_neck, y_arr - h_half),
    ]
    _shade_poly(
        ax,
        arrow_pts,
        colors["arrow_gold"],
        edgecolor="#A8740D",
        lw=0.65,
        alpha=1.0,
        zorder=7.0,
    )
    ax.text(
        0.772,
        y_arr + 0.036,
        r"$+B$",
        ha="center",
        va="bottom",
        fontsize=10.0,
        color="#1A1A1A",
        zorder=7.2,
    )

    # --- 7. Label next to helical wave (concise Chinese academic term) ---
    ax.text(
        center_wave_u + 0.142,
        center_wave_v + 0.030,
        "增强型\n手性信号",
        ha="left",
        va="center",
        fontsize=9.8,
        color="#1A1A1A",
        linespacing=1.28,
        zorder=7.5,
    )


def _generate_heatmap_data(t, wl, mode="continuous", seed=42):
    """Synthesize high-density spectroscopic time-series matching original Fig.4b."""
    rng = np.random.default_rng(seed)
    T, W = np.meshgrid(t, wl)

    # Shared magnetic field plateau intervals (match B(t) precisely)
    plateaus = [
        (4.0, 29.0),
        (53.0, 88.0),
        (116.0, 152.0),
        (178.0, 214.0),
        (240.0, 279.0),
    ]

    # Smooth subtle vertical laser fluctuation stripes across time
    raw_fluc = rng.normal(0.0, 1.0, len(t))
    kernel = np.array([0.12, 0.24, 0.28, 0.24, 0.12])
    fluc = np.convolve(raw_fluc, kernel, mode="same")
    # High-frequency ripple for authentic experimental texture
    hf_ripple = 0.09 * np.sin(2 * np.pi * t / 4.2 + seed) + 0.06 * rng.normal(0, 1, len(t))

    if mode == "continuous":
        center = 688.8 + 0.55 * np.sin(2 * np.pi * t / 92.0) - 0.35 * (t / 295.0)
        sigma = 4.6 + 0.35 * np.cos(2 * np.pi * t / 31.0)
        # Main spectral emission band
        band = np.exp(-0.5 * ((W - center[None, :]) / sigma[None, :]) ** 2)
        # Subtle secondary shoulder below main band (like original pale streak ~682nm)
        shoulder = 0.22 * np.exp(-0.5 * ((W - (center[None, :] - 7.5)) / 5.5) ** 2)
        # Time modulation (slight flicker around t=95s and t=210s)
        mod = 0.90 + 0.11 * fluc + hf_ripple * 0.55
        dip = 1.0 - 0.10 * np.exp(-((t - 96.0) / 8.0) ** 2)
        mod = np.clip(mod * dip, 0.68, 1.08)
        # Soft background vertical haze
        bg_haze = 0.055 * np.exp(-0.5 * ((W - 692.0) / 16.0) ** 2) * (0.85 + 0.25 * fluc[None, :])
        z = (band * mod[None, :] + shoulder * 0.65 + bg_haze)
        # Keep flat blue background ultra-clean (Nature style)
        noise = rng.normal(0.0, 0.016, z.shape) * np.clip(z * 1.4, 0.0, 1.0)
        data = 7200.0 + 11900.0 * np.clip(z + noise, 0.0, 1.0)
        return data

    elif mode == "rcp":
        # Pulsed emission around 708 nm during high-field windows
        gate = np.zeros_like(t)
        pulse_amps = [0.76, 0.84, 0.78, 0.94, 0.93]
        for (a, b), amp in zip(plateaus, pulse_amps):
            # Slightly narrower inside ramp edges, with soft jitter
            rise = 0.5 * (1.0 + np.tanh((t - (a + 1.0)) / 1.25))
            fall = 0.5 * (1.0 - np.tanh((t - (b - 1.0)) / 1.25))
            gate = np.maximum(gate, amp * rise * fall)
        # Realistic intra-pulse vertical striation modulation
        striation = (
            0.80
            + 0.24 * np.sin(2 * np.pi * t / 3.9 + 0.7)
            + 0.18 * fluc
            + 0.13 * np.sin(2 * np.pi * t / 11.5)
        )
        # Deep notch in middle of pulse 3 (like original 09419 Fig.4b!)
        notch3 = 1.0 - 0.35 * np.exp(-((t - 135.0) / 3.0) ** 2)
        notch2 = 1.0 - 0.18 * np.exp(-((t - 64.0) / 2.6) ** 2)
        env_t = np.clip(gate * striation * notch3 * notch2, 0.0, 1.05)

        center = 708.3 + 0.35 * np.sin(2 * np.pi * t / 65.0)
        sigma = 3.8
        band = np.exp(-0.5 * ((W - center[None, :]) / sigma) ** 2)
        # Faint vertical pale ghost streaks spanning broader wavelengths during ON & transitions
        ghost_band = np.exp(-0.5 * ((W - 706.0) / 14.0) ** 2)
        ghost_t = 0.16 * gate + 0.11 * np.clip(
            np.exp(-((t - 38.0) / 6.0) ** 2)
            + 0.8 * np.exp(-((t - 102.0) / 7.0) ** 2)
            + 0.7 * np.exp(-((t - 163.0) / 5.5) ** 2)
            + 0.6 * np.exp(-((t - 224.0) / 6.0) ** 2),
            0.0,
            1.0,
        )
        z = band * env_t[None, :] + ghost_band * ghost_t[None, :] * (0.7 + 0.4 * np.abs(fluc[None, :]))
        noise = rng.normal(0.0, 0.018, z.shape) * np.clip(z * 1.5, 0.0, 1.0)
        data = 6700.0 + 3850.0 * np.clip(z + noise, 0.0, 1.0)
        return data

    else:  # "lcp"
        # Stronger, wider pulsed emission around 704 nm during high-field windows
        gate = np.zeros_like(t)
        pulse_amps = [0.95, 0.82, 0.96, 0.96, 0.94]
        for (a, b), amp in zip(plateaus, pulse_amps):
            rise = 0.5 * (1.0 + np.tanh((t - (a + 1.2)) / 1.1))
            fall = 0.5 * (1.0 - np.tanh((t - (b - 1.2)) / 1.1))
            gate = np.maximum(gate, amp * rise * fall)
        striation = (
            0.90
            + 0.14 * np.sin(2 * np.pi * t / 3.4 + 1.3)
            + 0.15 * fluc
        )
        # Pulse 2 has slightly richer vertical texture (just like original)
        p2_mask = np.exp(-((t - 71.0) / 14.0) ** 2)
        striation = striation - 0.18 * p2_mask * (0.5 + 0.5 * np.sin(2 * np.pi * t / 2.9))
        env_t = np.clip(gate * striation, 0.0, 1.08)

        center = 704.1 + 0.25 * np.cos(2 * np.pi * t / 85.0)
        sigma = 4.6
        band = np.exp(-0.5 * ((W - center[None, :]) / sigma) ** 2)
        # Very faint broad background streaks below 704 nm
        ghost = 0.13 * np.exp(-0.5 * ((W - 696.0) / 15.0) ** 2) * (0.35 + 0.65 * gate[None, :])
        z = band * env_t[None, :] + ghost * (0.7 + 0.35 * np.abs(fluc[None, :]))
        noise = rng.normal(0.0, 0.015, z.shape) * np.clip(z * 1.5, 0.0, 1.0)
        data = 9200.0 + 7550.0 * np.clip(z + noise, 0.0, 1.0)
        return data


def _generate_field_waveform(t):
    """Synthesize stepped trapezoidal magnetic field B(t) matching Fig.4b bottom."""
    # Exact cycle timestamps (t_start_up, t_top_start, t_top_end, t_end_down)
    cycles = [
        (2.0, 10.5, 26.5, 33.5),
        (51.0, 58.0, 86.5, 96.5),
        (114.5, 122.0, 153.5, 160.5),
        (176.5, 183.5, 214.5, 221.5),
        (238.5, 246.0, 277.5, 285.5),
    ]
    b_max = 0.395
    b = np.zeros_like(t, dtype=float)
    for t0, t1, t2, t3 in cycles:
        up = (t >= t0) & (t < t1)
        top = (t >= t1) & (t <= t2)
        dn = (t > t2) & (t <= t3)
        # Slight stepped quantization matching magnet power supply steps
        b[up] = np.round(((t[up] - t0) / (t1 - t0)) * 5.0) / 5.0 * b_max
        b[top] = b_max
        b[dn] = np.round(((t3 - t[dn]) / (t3 - t2)) * 5.0) / 5.0 * b_max
    return b


def _add_inset_colorbar(ax, im, vmin, vmax, ticks, tick_labels):
    """Place compact horizontal inset colorbar at top-right inside a heatmap."""
    cax = ax.inset_axes([0.725, 0.785, 0.225, 0.042])
    cbar = plt.colorbar(im, cax=cax, orientation="horizontal")
    cbar.set_ticks(ticks)
    cbar.set_ticklabels(tick_labels)
    cax.tick_params(
        axis="x",
        which="major",
        labelsize=7.6,
        length=2.4,
        width=0.65,
        pad=1.6,
        direction="out",
        color="#222222",
    )
    for lbl in cax.get_xticklabels():
        lbl.set_rotation(35)
        lbl.set_horizontalalignment("right")
        lbl.set_rotation_mode("anchor")
    for sp in cax.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.65)
    cax.set_title("强度 (a.u.)", fontsize=8.3, pad=3.2, color="#111111")
    return cbar


def main():
    colors = _resolve_colors()
    cmap = _resolve_cmap()

    # Exact aspect ratio matching 1789 x 1401 (ar = 1.277)
    fig = plt.figure(figsize=(10.2, 7.98), facecolor="#FFFFFF")

    # Root manual layout for pinpoint 1:1 visual alignment with original Fig.4
    # Left column: panel a (top), panel c (bottom, two stacked semi-log plots)
    ax_a = fig.add_axes([0.028, 0.625, 0.362, 0.360])
    _draw_panel_a(ax_a, colors)

    # Panel c: two stacked axes with zero vertical gap (shared x-axis)
    c_left, c_width = 0.082, 0.290
    c_bot_h, c_top_h = 0.244, 0.244
    c_y0 = 0.072
    ax_c_top = fig.add_axes([c_left, c_y0 + c_bot_h, c_width, c_top_h])
    ax_c_bot = fig.add_axes([c_left, c_y0, c_width, c_bot_h], sharex=ax_c_top)

    rng_c = np.random.default_rng(2026)
    b_curve = np.logspace(np.log10(0.052), np.log10(0.64), 200)
    b_pts = np.array([
        0.072, 0.102, 0.145, 0.168, 0.205, 0.235, 0.295,
        0.325, 0.365, 0.405, 0.448, 0.482, 0.515, 0.542, 0.562
    ])

    # Upper panel c: I_SF(B) ~ y0 + a * B^2
    i_y0, i_a = 20280.0, 24800.0
    i_curve = i_y0 + i_a * (b_curve ** 2)
    i_pts = i_y0 + i_a * (b_pts ** 2) + rng_c.normal(0.0, 210.0, len(b_pts))
    # Slight fine-tune to match original scatter silhouette
    i_pts[0] += 180
    i_pts[6] -= 420
    i_pts[-1] += 260
    i_pts[-2] -= 180

    ax_c_top.plot(b_curve, i_curve, color=colors["red"], lw=1.25, label=r"$B^2$", zorder=2)
    ax_c_top.scatter(
        b_pts,
        i_pts,
        s=36,
        facecolors=colors["red_fill"],
        edgecolors=colors["red"],
        linewidths=1.05,
        zorder=3,
    )
    ax_c_top.set_xscale("log")
    ax_c_top.set_xlim(0.052, 1.0)
    ax_c_top.set_ylim(19550, 29450)
    ax_c_top.set_yticks([20000, 25000])
    ax_c_top.set_yticklabels(["20,000", "25,000"], fontsize=9.0)
    ax_c_top.set_ylabel(r"$I_{\mathrm{SF}}(B)$", fontsize=9.8, labelpad=4)
    ax_c_top.spines["top"].set_visible(False)
    ax_c_top.spines["right"].set_visible(False)
    ax_c_top.tick_params(axis="x", which="both", bottom=True, top=False, labelbottom=False)
    ax_c_top.legend(
        loc="upper left",
        frameon=False,
        handlelength=1.8,
        handletextpad=0.5,
        fontsize=9.5,
        bbox_to_anchor=(0.01, 0.96),
    )

    # Lower panel c: DCP (%) ~ y0 + a * B^2
    d_y0, d_a = 13.36, 10.95
    d_curve = d_y0 + d_a * (b_curve ** 2)
    d_pts = d_y0 + d_a * (b_pts ** 2) + rng_c.normal(0.0, 0.14, len(b_pts))
    d_pts[0] += 0.12
    d_pts[6] -= 0.25
    d_pts[10] += 0.28
    d_pts[-3] += 0.15
    d_pts[-1] -= 0.30

    b_curve_bot = np.logspace(np.log10(0.052), np.log10(0.575), 200)
    d_curve_bot = d_y0 + d_a * (b_curve_bot ** 2)
    ax_c_bot.plot(b_curve_bot, d_curve_bot, color=colors["blue"], lw=1.25, label=r"$B^2$", zorder=2)
    ax_c_bot.scatter(
        b_pts,
        d_pts,
        s=36,
        facecolors=colors["blue_fill"],
        edgecolors=colors["blue"],
        linewidths=1.05,
        zorder=3,
    )
    ax_c_bot.set_xscale("log")
    ax_c_bot.set_xlim(0.052, 1.0)
    ax_c_bot.set_ylim(13.0, 17.0)
    ax_c_bot.set_yticks([13, 14, 15, 16])
    ax_c_bot.set_yticklabels(["13", "14", "15", "16"], fontsize=9.0)
    ax_c_bot.set_xticks([0.1, 1.0])
    ax_c_bot.set_xticklabels(["0.1", "1.0"], fontsize=9.0)
    ax_c_bot.set_xlabel(r"$B$ (T)", fontsize=9.8, labelpad=4)
    ax_c_bot.set_ylabel("圆偏振度 (%)", fontsize=9.5, labelpad=6)
    ax_c_bot.spines["right"].set_visible(False)
    ax_c_bot.spines["top"].set_visible(True)
    ax_c_bot.tick_params(axis="x", which="both", bottom=True, top=False)
    ax_c_bot.legend(
        loc="upper left",
        frameon=False,
        handlelength=1.8,
        handletextpad=0.5,
        fontsize=9.5,
        bbox_to_anchor=(0.01, 0.96),
    )

    # -----------------------------------------------------------------------
    # Right column: panel b (3 spectral heatmaps + bottom B(t) waveform)
    # -----------------------------------------------------------------------
    b_left, b_width = 0.464, 0.518
    hm_h = 0.256
    hm_gap = 0.015
    bt_h = 0.078
    bt_y0 = 0.072

    ax_b3 = fig.add_axes([b_left, bt_y0 + bt_h + hm_gap, b_width, hm_h])
    ax_b2 = fig.add_axes([b_left, bt_y0 + bt_h + 2 * hm_gap + hm_h, b_width, hm_h], sharex=ax_b3)
    ax_b1 = fig.add_axes([b_left, bt_y0 + bt_h + 3 * hm_gap + 2 * hm_h, b_width, hm_h], sharex=ax_b3)
    ax_bt = fig.add_axes([b_left, bt_y0, b_width, bt_h], sharex=ax_b3)

    t = np.linspace(0.0, 295.0, 320)
    wl = np.linspace(673.0, 742.0, 128)

    configs = [
        (
            ax_b1,
            "continuous",
            101,
            (7200, 18600),
            [8000, 13000, 18000],
            ["8,000", "13,000", "18,000"],
            "基准通道 非偏振响应",
            (18.0, 718.0),
            (18.0, 699.0),
        ),
        (
            ax_b2,
            "rcp",
            202,
            (6700, 10200),
            [7000, 8000, 10000],
            ["7,000", "8,000", "10,000"],
            "右旋通道 RCP响应",
            (18.0, 728.0),
            (18.0, 715.0),
        ),
        (
            ax_b3,
            "lcp",
            303,
            (9200, 16200),
            [10000, 13000, 16000],
            ["10,000", "13,000", "16,000"],
            "左旋通道 LCP响应",
            (18.0, 727.0),
            (18.0, 713.0),
        ),
    ]

    for ax, mode, seed, (vmin, vmax), cticks, clabels, title_lbl, txt_pos, arr_tip in configs:
        data = _generate_heatmap_data(t, wl, mode=mode, seed=seed)
        im = ax.imshow(
            data,
            extent=[t[0], t[-1], wl[0], wl[-1]],
            origin="lower",
            aspect="auto",
            cmap=cmap,
            vmin=vmin,
            vmax=vmax,
            interpolation="bilinear",
        )
        ax.set_yticks([680, 700, 720, 740])
        ax.set_yticklabels(["680", "700", "720", "740"], fontsize=9.0)
        ax.set_ylabel("波长 (nm)", fontsize=9.6, labelpad=4)
        ax.tick_params(axis="x", which="both", bottom=True, top=False, labelbottom=False, direction="out")
        ax.set_xlim(0.0, 295.0)
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.75)

        ax.text(
            7.0,
            txt_pos[1],
            title_lbl,
            fontsize=8.8,
            color="#111111",
            ha="left",
            va="bottom",
            zorder=5,
        )
        ax.annotate(
            "",
            xy=arr_tip,
            xytext=(arr_tip[0], txt_pos[1] - 1.5),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=0.9, mutation_scale=7.5),
            zorder=5,
        )
        _add_inset_colorbar(ax, im, vmin, vmax, cticks, clabels)

    # Bottom magnetic field B(t) panel
    b_wave = _generate_field_waveform(t)
    ax_bt.plot(t, b_wave, color=colors["green"], lw=1.35)
    ax_bt.set_xlim(0.0, 295.0)
    ax_bt.set_ylim(-0.04, 0.48)
    ax_bt.set_yticks([0.0, 0.4])
    ax_bt.set_yticklabels(["0", "0.4"], fontsize=9.0)
    ax_bt.set_xticks([50, 100, 150, 200, 250])
    ax_bt.set_xticklabels(["50", "100", "150", "200", "250"], fontsize=9.0)
    ax_bt.set_ylabel(r"$B$ (T)", fontsize=9.6, labelpad=11)
    ax_bt.set_xlabel("时间 (s)", fontsize=9.8, labelpad=4)
    ax_bt.spines["top"].set_visible(False)
    ax_bt.spines["right"].set_visible(False)
    ax_bt.tick_params(axis="x", which="both", bottom=True, top=False)

    # Bold lowercase Nature panel labels (zero overlap with ticks/labels)
    fig.text(0.014, 0.974, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.398, 0.974, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.014, 0.585, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00044.png"
    )
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
