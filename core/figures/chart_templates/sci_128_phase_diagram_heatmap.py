"""1:1 Replication of Nature Fig. 1 (d00128):
多相区临界相变相图与耦合振子—场态映射机制复合面板
Supports real-time recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import (
    Arc,
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette, lighten_hex

# Unified publication typography
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme() -> dict:
    has_pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal_override:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_blue = pal[1]
        c_violet = pal[0]
        c_peach = pal[2]
        c_orange = pal[3]
        c_pink = pal[4]
        c_cyan = pal[5]
        c_lilac_bg = lighten_hex(c_violet, 0.80)
        c_solid_bg = "#E6E6E8"
        c_supersolid_bg = lighten_hex(c_violet, 0.88)
        c_purple_sphere = c_violet
        c_blue_sphere = c_blue
        c_panel_l = "#F2F3F5"
        c_panel_r = lighten_hex(c_violet, 0.90)
        c_paramag = "#8F9399"
    else:
        # Exact colors sampled from original Nature Fig. 1
        c_blue = "#5186C7"
        c_violet = "#5B3494"
        c_peach = "#EBAD93"
        c_orange = "#BF6424"
        c_pink = "#EE8FA8"
        c_cyan = "#99CEE0"
        c_lilac_bg = "#CBC1D7"
        c_solid_bg = "#E5E5E7"
        c_supersolid_bg = "#F4ECF6"
        c_purple_sphere = "#7F4CA5"
        c_blue_sphere = "#3C76B8"
        c_panel_l = "#F3F3F5"
        c_panel_r = "#F6EEF5"
        c_paramag = "#9B9DA3"

    if cmap_override:
        try:
            phase_cmap = plt.get_cmap(cmap_override)
        except Exception:
            phase_cmap = get_colormap()
        # Also tint the QC plume with the cmap warm/mid anchor when cmap overridden
        plume_rgb = phase_cmap(0.78)[:3]
    else:
        # Exact colorbar gradient from panel c: 2π (left: soft white→rose pink) → π (cyan→lilac) → 0 (right: pale white)
        phase_cmap = LinearSegmentedColormap.from_list(
            "nature_phase_c",
            [
                (0.00, "#FAF4F6"),
                (0.10, "#F4B8C8"),
                (0.24, "#F08EA8"),
                (0.38, "#C6BCD8"),
                (0.50, "#DCD4E6"),
                (0.66, "#CFC4DD"),
                (0.84, "#DFD8E8"),
                (1.00, "#FAF8FC"),
            ],
        )
        plume_rgb = to_rgb("#EBAD93")

    return {
        "blue": c_blue,
        "violet": c_violet,
        "peach": c_peach,
        "plume_rgb": plume_rgb,
        "orange": c_orange,
        "pink": c_pink,
        "cyan": c_cyan,
        "lilac_bg": c_lilac_bg,
        "solid_bg": c_solid_bg,
        "supersolid_bg": c_supersolid_bg,
        "purple_sphere": c_purple_sphere,
        "blue_sphere": c_blue_sphere,
        "panel_l": c_panel_l,
        "panel_r": c_panel_r,
        "paramag": c_paramag,
        "phase_cmap": phase_cmap,
        "ink": "#1E1A24",
        "muted": "#524C5A",
        "has_cmap_override": bool(cmap_override),
        "has_pal_override": has_pal_override,
    }


def _make_sphere_sprite(base_hex: str, size: int = 128, specular: float = 0.72) -> np.ndarray:
    """Create a glossy 3D-shaded RGBA sphere sprite with anti-aliased edge."""
    base = np.array(to_rgb(base_hex), dtype=np.float32)
    yy, xx = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r2 = xx * xx + yy * yy
    r = np.sqrt(np.clip(r2, 0.0, 4.0))

    # Sphere normal
    nz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    # Key light from upper-left-front
    lx, ly, lz = -0.38, -0.44, 0.81
    ln = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    ndotl = np.clip(xx * lx + yy * ly + nz * lz, 0.0, 1.0)
    # Half-vector for Blinn-Phong specular
    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    spec = np.clip((xx * hx + yy * hy + nz * hz) / hn, 0.0, 1.0) ** 18

    # Rim shading (slightly darker edge for depth)
    ambient = 0.34
    diffuse = 0.68 * ndotl
    shade = ambient + diffuse
    rgb = np.clip(base[None, None, :] * shade[:, :, None] + specular * spec[:, :, None], 0.0, 1.0)

    # Subtle bottom-right bounce tint
    rim = np.clip((r - 0.72) / 0.28, 0.0, 1.0)
    rgb = rgb * (1.0 - 0.22 * rim[:, :, None])

    # Crisp dark outline + smooth AA alpha
    edge_dark = np.clip((r - 0.90) / 0.08, 0.0, 1.0)
    rgb = rgb * (1.0 - 0.45 * edge_dark[:, :, None])
    alpha = np.clip((1.0 - r) / 0.04, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def _draw_glossy_sphere(ax, cx: float, cy: float, radius: float, sprite: np.ndarray, zorder: int = 10):
    ax.imshow(
        sprite,
        extent=[cx - radius, cx + radius, cy - radius, cy + radius],
        origin="upper",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_3d_arrow_on_site(
    ax,
    cx: float,
    cy: float,
    dx: float,
    dy: float,
    shaft_color: str,
    silver_sprite: np.ndarray,
    sphere_r: float = 0.135,
    shaft_w: float = 0.068,
    head_len: float = 0.22,
    head_w: float = 0.155,
    zorder: int = 8,
    draw_rear_shaft: bool = True,
):
    """Draw a 3D-styled tilted spin/oscillator vector passing through a metallic silver sphere."""
    ang = np.arctan2(dy, dx)
    ux, uy = np.cos(ang), np.sin(ang)
    px, py = -uy, ux
    total_len = np.hypot(dx, dy)

    dark_c = tuple(np.clip(np.array(to_rgb(shaft_color)) * 0.62, 0.0, 1.0))
    light_c = tuple(np.clip(np.array(to_rgb(shaft_color)) * 1.24 + 0.08, 0.0, 1.0))

    # Rear shaft (extending behind sphere)
    if draw_rear_shaft:
        back = 0.42 * total_len
        p0 = (cx - ux * back, cy - uy * back)
        p1 = (cx, cy)
        poly_back = Polygon(
            [
                (p0[0] + px * shaft_w, p0[1] + py * shaft_w),
                (p1[0] + px * shaft_w, p1[1] + py * shaft_w),
                (p1[0] - px * shaft_w, p1[1] - py * shaft_w),
                (p0[0] - px * shaft_w, p0[1] - py * shaft_w),
            ],
            closed=True,
            facecolor=shaft_color,
            edgecolor=dark_c,
            linewidth=0.55,
            zorder=zorder - 1,
        )
        ax.add_patch(poly_back)
        # Rear rounded cap
        cap = Ellipse(
            p0,
            width=shaft_w * 2.0,
            height=shaft_w * 1.05,
            angle=np.degrees(ang) + 90,
            facecolor=dark_c,
            edgecolor=dark_c,
            linewidth=0.4,
            zorder=zorder - 1,
        )
        ax.add_patch(cap)

    # Metallic silver center sphere
    _draw_glossy_sphere(ax, cx, cy, sphere_r, silver_sprite, zorder=zorder)

    # Front shaft
    front_start = 0.06
    front_end = total_len - head_len * 0.85
    p_s = (cx + ux * front_start, cy + uy * front_start)
    p_e = (cx + ux * front_end, cy + uy * front_end)
    poly_front = Polygon(
        [
            (p_s[0] + px * shaft_w, p_s[1] + py * shaft_w),
            (p_e[0] + px * shaft_w, p_e[1] + py * shaft_w),
            (p_e[0] - px * shaft_w, p_e[1] - py * shaft_w),
            (p_s[0] - px * shaft_w, p_s[1] - py * shaft_w),
        ],
        closed=True,
        facecolor=shaft_color,
        edgecolor=dark_c,
        linewidth=0.5,
        zorder=zorder + 1,
    )
    ax.add_patch(poly_front)
    # Specular stripe along shaft
    poly_hi = Polygon(
        [
            (p_s[0] + px * shaft_w * 0.52, p_s[1] + py * shaft_w * 0.52),
            (p_e[0] + px * shaft_w * 0.52, p_e[1] + py * shaft_w * 0.52),
            (p_e[0] + px * shaft_w * 0.10, p_e[1] + py * shaft_w * 0.10),
            (p_s[0] + px * shaft_w * 0.10, p_s[1] + py * shaft_w * 0.10),
        ],
        closed=True,
        facecolor=light_c,
        edgecolor="none",
        alpha=0.72,
        zorder=zorder + 1.5,
    )
    ax.add_patch(poly_hi)

    # Arrowhead cone
    tip = (cx + ux * total_len, cy + uy * total_len)
    base_c = (cx + ux * front_end, cy + uy * front_end)
    cone = Polygon(
        [
            tip,
            (base_c[0] + px * head_w, base_c[1] + py * head_w),
            (base_c[0] - px * head_w, base_c[1] - py * head_w),
        ],
        closed=True,
        facecolor=shaft_color,
        edgecolor=dark_c,
        linewidth=0.55,
        joinstyle="round",
        zorder=zorder + 2,
    )
    ax.add_patch(cone)
    cone_hi = Polygon(
        [
            tip,
            (base_c[0] + px * head_w * 0.78, base_c[1] + py * head_w * 0.78),
            (base_c[0] + px * head_w * 0.05, base_c[1] + py * head_w * 0.05),
        ],
        closed=True,
        facecolor=light_c,
        edgecolor="none",
        alpha=0.65,
        zorder=zorder + 2.5,
    )
    ax.add_patch(cone_hi)


def _build_qc_plume(nx: int = 360, ny: int = 360, wide: bool = False, rgb=(0.92, 0.68, 0.58)) -> np.ndarray:
    """Generate smooth Gaussian-fanning peach/apricot quantum-critical plume RGBA image."""
    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    XX, YY = np.meshgrid(xs, ys)

    bc = 0.48
    if not wide:
        # Tighter, cleaner peach wedge near (bc, 0) in panel a, fading to pure white well below y=0.58
        sigma = 0.016 + 0.115 * (YY ** 0.72)
        alpha_x = np.exp(-0.5 * ((XX - bc) / sigma) ** 2)
        alpha_y = np.exp(-5.8 * (YY ** 1.35))
        strength = 0.96
        bnd_l = bc * np.sqrt(np.clip(1.0 - (YY / 0.68) ** 1.55, 0.0, 1.0))
        mask_l = np.where(YY < 0.68, np.clip((XX - bnd_l + 0.004) / 0.010, 0.0, 1.0), 1.0)
        bnd_r = bc + 0.30 * (YY ** 0.78)
        mask_r = np.clip((bnd_r - XX + 0.025) / 0.06, 0.0, 1.0)
        alpha = strength * alpha_x * alpha_y * mask_l * mask_r
    else:
        # Richer warm apricot fan filling central QC zone in panel b, crisp white above y~0.72
        sigma = 0.020 + 0.235 * (YY ** 0.70)
        alpha_x = np.exp(-0.5 * ((XX - bc) / sigma) ** 2)
        alpha_y = np.exp(-3.1 * (YY ** 1.55))
        strength = 0.98
        bnd_l = bc * np.sqrt(np.clip(1.0 - (YY / 0.68) ** 1.55, 0.0, 1.0))
        mask_l = np.where(YY < 0.68, np.clip((XX - bnd_l + 0.004) / 0.010, 0.0, 1.0), 1.0)
        bnd_r = bc + 0.50 * (YY ** 0.72)
        mask_r = np.clip((bnd_r - XX + 0.03) / 0.08, 0.0, 1.0)
        alpha = strength * alpha_x * alpha_y * mask_l * mask_r

    # Shift from saturated warm peach/apricot near (bc, 0) to softer pale tint upward
    warm_core = np.array(rgb, dtype=np.float32)
    deep_core = np.clip(warm_core * np.array([1.02, 0.68, 0.44]), 0.0, 1.0)
    t_y = np.clip(YY / 0.48, 0.0, 1.0)[:, :, None]
    col = deep_core[None, None, :] * (1.0 - t_y) + warm_core[None, None, :] * t_y

    rgba = np.zeros((ny, nx, 4), dtype=np.float32)
    rgba[:, :, :3] = col
    rgba[:, :, 3] = np.clip(alpha, 0.0, 1.0)
    return rgba


def _draw_phase_axes(ax, theme: dict):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color(theme["ink"])
    ax.spines["bottom"].set_color(theme["ink"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor("#FFFFFF")

    # Axis labels tucked cleanly right next to axis ends like Nature Fig. 1
    ax.text(-0.042, 0.90, "$T$", fontsize=11.5, fontweight="normal", ha="center", va="center", color=theme["ink"])
    ax.text(0.96, -0.068, "$B$", fontsize=11.5, fontweight="normal", ha="center", va="center", color=theme["ink"])
    ax.text(0.48, -0.072, r"$B_{\mathrm{c}}$", fontsize=11.5, ha="center", va="center", color=theme["ink"])


def _plot_panel_a(ax, theme: dict):
    _draw_phase_axes(ax, theme)
    bc = 0.48
    tn = 0.68

    # Smooth QC peach plume
    plume = _build_qc_plume(wide=False, rgb=theme["plume_rgb"])
    ax.imshow(plume, extent=[0, 1, 0, 1], origin="lower", aspect="auto", zorder=1)

    # Solid phase boundary (concave down from (0, tn) to (bc, 0))
    ts = np.linspace(0.0, tn, 260)
    xs_bnd = bc * np.sqrt(np.clip(1.0 - (ts / tn) ** 1.55, 0.0, 1.0))
    ax.fill_betweenx(ts, 0.0, xs_bnd, color=theme["solid_bg"], zorder=2)
    ax.plot(xs_bnd, ts, color="#4A4550", lw=1.05, zorder=4)

    # Straight grey reference line (Paramagnet / 无序态)
    ax.plot([0.10, 0.955], [0.22, 0.935], color=theme["paramag"], lw=1.0, zorder=3)

    # Blue adiabatic cooling curve (V-shaped dipping cleanly down to (bc, 0))
    x_left = np.linspace(0.11, bc - 0.008, 120)
    y_left = 0.56 * ((bc - x_left) / (bc - 0.11)) ** 0.72 * (1.0 - 0.25 * (x_left - 0.11) / (bc - 0.11))
    # Smooth dip into (bc, 0.03)
    x_l2 = np.linspace(0.11, bc, 160)
    y_l2 = 0.55 * (1.0 - ((x_l2 - 0.11) / (bc - 0.11)) ** 1.42)
    # Slight upward rounding right at top-left
    y_l2 = 0.56 * ((bc - x_l2) / (bc - 0.11)) ** 0.85 * 0.96
    # Better Bezier-like smooth curve matching original panel a:
    u_l = np.linspace(0.0, 1.0, 120)
    bx_l = (1 - u_l) ** 2 * 0.105 + 2 * (1 - u_l) * u_l * 0.365 + u_l ** 2 * bc
    by_l = (1 - u_l) ** 2 * 0.545 + 2 * (1 - u_l) * u_l * 0.425 + u_l ** 2 * 0.032

    u_r = np.linspace(0.0, 1.0, 140)
    bx_r = (1 - u_r) ** 3 * bc + 3 * (1 - u_r) ** 2 * u_r * 0.525 + 3 * (1 - u_r) * u_r ** 2 * 0.655 + u_r ** 3 * 0.955
    by_r = (1 - u_r) ** 3 * 0.032 + 3 * (1 - u_r) ** 2 * u_r * 0.215 + 3 * (1 - u_r) * u_r ** 2 * 0.515 + u_r ** 3 * 0.935

    ax.plot(bx_l, by_l, color=theme["blue"], lw=1.05, zorder=5)
    ax.plot(bx_r, by_r, color=theme["blue"], lw=1.05, zorder=5)

    # Small downward arrow parallel to cooling curve
    ax.annotate(
        "",
        xy=(0.660, 0.435),
        xytext=(0.715, 0.510),
        arrowprops=dict(arrowstyle="-|>", color=theme["blue"], lw=1.0, mutation_scale=9.5),
        zorder=6,
    )

    # Critical point markers
    ax.scatter([0.0], [tn], s=32, color="#4A4550", edgecolor="#4A4550", zorder=8, clip_on=False)
    ax.scatter([bc], [0.0], s=32, color="#4A4550", edgecolor="#4A4550", zorder=8, clip_on=False)

    # Labels
    ax.text(-0.048, tn, r"$T_{\mathrm{N}}$", fontsize=11.0, ha="center", va="center", color=theme["ink"])
    ax.text(0.025, tn + 0.038, "二阶相变", fontsize=10.0, ha="left", va="bottom", color=theme["ink"])
    ax.text(0.245, 0.145, "有序固相", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.495, 0.395, "临界区", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.755, 0.145, "‘液态’", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.735, 0.505, "绝热降温", fontsize=9.8, ha="left", va="center", color=theme["ink"])

    # Clean unboxed legend top-left
    ax.plot([0.035, 0.072], [0.900, 0.900], color=theme["blue"], lw=1.15, zorder=6)
    ax.text(0.088, 0.900, "无阻挫", fontsize=10.2, ha="left", va="center", color=theme["ink"])
    ax.plot([0.035, 0.072], [0.822, 0.822], color=theme["paramag"], lw=1.15, zorder=6)
    ax.text(0.088, 0.822, "无序态", fontsize=10.2, ha="left", va="center", color=theme["ink"])


def _plot_panel_b(ax, theme: dict):
    _draw_phase_axes(ax, theme)
    bc = 0.48
    tn = 0.68
    tbkt = 0.375

    # Wider, warmer QC peach plume
    plume = _build_qc_plume(wide=True, rgb=theme["plume_rgb"])
    ax.imshow(plume, extent=[0, 1, 0, 1], origin="lower", aspect="auto", zorder=1)

    # Outer solid region (grey)
    ts = np.linspace(0.0, tn, 260)
    xs_bnd = bc * np.sqrt(np.clip(1.0 - (ts / tn) ** 1.55, 0.0, 1.0))
    ax.fill_betweenx(ts, 0.0, xs_bnd, color=theme["solid_bg"], zorder=2)
    ax.plot(xs_bnd, ts, color="#4A4550", lw=1.05, zorder=4)

    # Inner supersolid region (pale lavender-pink under dotted BKT boundary)
    tb = np.linspace(0.0, tbkt, 240)
    xb_bnd = bc * np.sqrt(np.clip(1.0 - (tb / tbkt) ** 1.65, 0.0, 1.0))
    ax.fill_betweenx(tb, 0.0, xb_bnd, color=theme["supersolid_bg"], zorder=3)
    ax.plot(xb_bnd, tb, color="#4A4550", lw=1.55, ls=(0, (1.1, 1.7)), zorder=4.5)

    # Deep violet adiabatic cooling curve sweeping down from top-right then flat left into supersolid
    u_r = np.linspace(0.0, 1.0, 160)
    bx_r = (1 - u_r) ** 3 * bc + 3 * (1 - u_r) ** 2 * u_r * 0.505 + 3 * (1 - u_r) * u_r ** 2 * 0.640 + u_r ** 3 * 0.960
    by_r = (1 - u_r) ** 3 * 0.032 + 3 * (1 - u_r) ** 2 * u_r * 0.255 + 3 * (1 - u_r) * u_r ** 2 * 0.575 + u_r ** 3 * 0.935

    u_l = np.linspace(0.0, 1.0, 120)
    bx_l = (1 - u_l) ** 2 * 0.105 + 2 * (1 - u_l) * u_l * 0.435 + u_l ** 2 * bc
    by_l = (1 - u_l) ** 2 * 0.056 + 2 * (1 - u_l) * u_l * 0.056 + u_l ** 2 * 0.030

    # Subtle curve sweeping horizontally slightly higher near B_c
    x_flat = np.linspace(0.105, bc - 0.018, 80)
    y_flat = np.full_like(x_flat, 0.055)
    t_knee = np.linspace(0.0, 1.0, 40)
    xk = (1 - t_knee) ** 2 * (bc - 0.018) + 2 * (1 - t_knee) * t_knee * (bc - 0.002) + t_knee ** 2 * bc
    yk = (1 - t_knee) ** 2 * 0.055 + 2 * (1 - t_knee) * t_knee * 0.052 + t_knee ** 2 * 0.030

    ax.plot(np.concatenate([x_flat, xk]), np.concatenate([y_flat, yk]), color=theme["violet"], lw=1.15, zorder=5)
    ax.plot(bx_r, by_r, color=theme["violet"], lw=1.15, zorder=5)

    # Small downward arrow beside curve
    ax.annotate(
        "",
        xy=(0.618, 0.422),
        xytext=(0.668, 0.502),
        arrowprops=dict(arrowstyle="-|>", color=theme["violet"], lw=1.0, mutation_scale=9.5),
        zorder=6,
    )

    # Critical markers
    ax.scatter([0.0], [tn], s=32, color="#4A4550", edgecolor="#4A4550", zorder=8, clip_on=False)
    ax.scatter([0.0], [tbkt], s=34, color="#FFFFFF", edgecolor="#3A3542", linewidths=1.2, zorder=8, clip_on=False)
    ax.scatter([bc], [0.0], s=32, color="#4A4550", edgecolor="#4A4550", zorder=8, clip_on=False)

    # Labels
    ax.text(0.025, tn + 0.038, "二阶相变", fontsize=10.0, ha="left", va="bottom", color=theme["ink"])
    ax.text(0.025, tbkt + 0.036, "BKT", fontsize=10.2, ha="left", va="bottom", color=theme["ink"])
    ax.text(0.245, 0.145, "超固相", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.495, 0.535, "临界区", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.755, 0.145, "‘液态’", fontsize=10.5, ha="center", va="center", color=theme["ink"])
    ax.text(0.688, 0.505, "绝热降温", fontsize=9.8, ha="left", va="center", color=theme["ink"])

    # Clean unboxed legend top-left
    ax.plot([0.035, 0.072], [0.900, 0.900], color=theme["violet"], lw=1.25, zorder=6)
    ax.text(0.088, 0.900, "强阻挫", fontsize=10.2, ha="left", va="center", color=theme["ink"])


def _plot_panel_c(ax, cb_ax, theme: dict):
    """2D vortex-antivortex vector field with continuous phase-angle background + horizontal colorbar."""
    # High-res grid for background phase map
    nx_bg, ny_bg = 360, 320
    xb = np.linspace(-1.45, 1.45, nx_bg)
    yb = np.linspace(-1.25, 1.25, ny_bg)
    XB, YB = np.meshgrid(xb, yb)

    # Vortex (+) and antivortex (-) dipole centers inside left-of-center dashed oval
    xv, yv = -0.34, 0.36
    xa, ya = -0.60, -0.45

    def _field(X, Y):
        dxv, dyv = X - xv, Y - yv
        r2v = dxv ** 2 + dyv ** 2 + 0.048
        dxa, dya = X - xa, Y - ya
        r2a = dxa ** 2 + dya ** 2 + 0.068
        # Tight swirl around vortex (+), subtle return curl around (-)
        uv = (-dyv - 0.35 * dxv) / r2v * 0.62
        vv = (dxv - 0.35 * dyv) / r2v * 0.62
        ua = (dya * 0.80 + 0.16 * dxa) / r2a * 0.36
        va = (-dxa * 0.80 + 0.16 * dya) / r2a * 0.36
        # Far-field sweeping stream flowing nearly vertical at far upper-left, curving right across field
        left_band = np.exp(-((X + 1.38) ** 2) / 0.34) * np.clip((Y + 0.2) / 0.9, 0.0, 1.0)
        u_bg = 0.86 + 0.18 * np.tanh((Y + 0.05) * 1.4) - 0.62 * left_band
        v_bg = 0.34 + 0.68 * left_band + 0.08 * (Y - 0.1)
        U = u_bg + uv + ua
        V = v_bg + vv + va
        mag = np.hypot(U, V) + 1e-9
        return U / mag, V / mag

    Un, Vn = _field(XB, YB)

    # Phase angle color field matching original Nature Panel c
    ang = np.mod(np.arctan2(Vn, Un) + np.pi, 2.0 * np.pi)
    norm_ang = 1.0 - ang / (2.0 * np.pi)

    if theme["has_cmap_override"]:
        bg_rgb = theme["phase_cmap"](norm_ang)[:, :, :3]
        bg_rgb = bg_rgb * 0.72 + 0.28
    else:
        lilac = np.array(to_rgb(theme["lilac_bg"]), dtype=np.float32)
        pale = np.array([0.965, 0.950, 0.982], dtype=np.float32)
        pink = np.array(to_rgb("#F288A8"), dtype=np.float32)
        cyan = np.array(to_rgb("#8AC9DF"), dtype=np.float32)

        # Base lilac with subtle fade to pale upper-left
        fade = np.clip((0.76 - 0.20 * (YB - 0.05) + 0.22 * (XB + 0.25)), 0.0, 1.0)[:, :, None]
        bg_rgb = pale[None, None, :] * (1.0 - fade) + lilac[None, None, :] * fade

        # Vivid localized rose-pink lobe along left flank between (+) and (-)
        g_pink = np.exp(-(((XB + 0.58) / 0.28) ** 2 + ((YB + 0.02) / 0.44) ** 2))
        g_pink = np.clip(g_pink * 1.05, 0.0, 0.94)[:, :, None]
        bg_rgb = bg_rgb * (1.0 - g_pink) + pink[None, None, :] * g_pink

        # Crisp sky-cyan lobe along right/center inside the swirl
        g_cyan = np.exp(-(((XB + 0.22) / 0.26) ** 2 + ((YB + 0.06) / 0.46) ** 2))
        g_cyan = np.clip(g_cyan * 0.95, 0.0, 0.88)[:, :, None]
        bg_rgb = bg_rgb * (1.0 - g_cyan) + cyan[None, None, :] * g_cyan

        # Subtle pale mist at very top edge
        top_fade = np.clip((YB - 0.92) / 0.40, 0.0, 0.52)[:, :, None]
        bg_rgb = bg_rgb * (1.0 - top_fade) + 0.975 * top_fade

    ax.imshow(bg_rgb, extent=[-1.45, 1.45, -1.25, 1.25], origin="lower", aspect="auto", zorder=1)

    # Finer, denser dark-charcoal quiver arrows mimicking Nature's dense triangular lattice sampling
    nqx, nqy = 29, 25
    qx = np.linspace(-1.40, 1.40, nqx)
    qy = np.linspace(-1.20, 1.20, nqy)
    QX, QY = np.meshgrid(qx, qy)
    QX = QX + (np.arange(nqy)[:, None] % 2) * 0.042 - 0.02

    Unq, Vnq = _field(QX, QY)

    ax.quiver(
        QX,
        QY,
        Unq,
        Vnq,
        color="#2B2334",
        scale=29.5,
        width=0.0036,
        headwidth=3.8,
        headlength=4.8,
        headaxislength=4.1,
        pivot="mid",
        zorder=3,
    )

    # Bold dashed orange-brown tilted ellipse enclosing the vortex-antivortex dipole
    oval = Ellipse(
        xy=(-0.46, -0.09),
        width=1.22,
        height=1.68,
        angle=-9,
        facecolor="none",
        edgecolor=theme["orange"],
        linewidth=2.7,
        linestyle=(0, (4.4, 2.4)),
        zorder=5,
    )
    ax.add_patch(oval)

    # Vortex (+) marker in crisp red
    ax.plot([xv - 0.092, xv + 0.092], [yv, yv], color="#D62D2D", lw=2.5, zorder=7)
    ax.plot([xv, xv], [yv - 0.092, yv + 0.092], color="#D62D2D", lw=2.5, zorder=7)

    # Antivortex (-) subtle horizontal slate-blue marker
    ax.plot([xa - 0.10, xa + 0.10], [ya, ya], color="#5B80B5", lw=2.6, zorder=7)

    ax.set_xlim(-1.45, 1.45)
    ax.set_ylim(-1.25, 1.25)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Horizontal colorbar below panel c
    grad = np.linspace(0.0, 1.0, 320)[None, :]
    cb_ax.imshow(grad, aspect="auto", cmap=theme["phase_cmap"], extent=[0, 1, 0, 1], origin="lower")
    cb_ax.set_xticks([0.0, 0.5, 1.0])
    cb_ax.set_xticklabels([r"$2\pi$", r"$\pi$", r"$0$"], fontsize=10.5, color=theme["ink"])
    cb_ax.tick_params(axis="x", length=0, pad=3.5)
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color(theme["ink"])
    cb_ax.text(-0.045, 0.45, r"$\phi$", fontsize=11.5, ha="right", va="center", color=theme["ink"], transform=cb_ax.transAxes)


def _triangular_lattice_coords(nrows: int = 3, ncols: int = 4, dx: float = 1.05, dy: float = 0.88, shear: float = 0.48):
    coords = {}
    for r in range(nrows):
        for c in range(ncols):
            x = c * dx + r * shear
            y = r * dy
            coords[(r, c)] = (x, y)
    return coords


def _draw_lattice_edges(ax, coords: dict, nrows: int = 3, ncols: int = 4):
    for r in range(nrows):
        for c in range(ncols):
            p0 = coords[(r, c)]
            # Right neighbor
            if (r, c + 1) in coords:
                p1 = coords[(r, c + 1)]
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#1D1A22", ls=(0, (3.2, 2.2)), lw=1.35, zorder=2)
            # Up-right neighbor
            if (r + 1, c) in coords:
                p1 = coords[(r + 1, c)]
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#1D1A22", ls=(0, (3.2, 2.2)), lw=1.35, zorder=2)
            # Up-left diagonal neighbor (r+1, c-1)
            if (r + 1, c - 1) in coords:
                p1 = coords[(r + 1, c - 1)]
                ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#1D1A22", ls=(0, (3.2, 2.2)), lw=1.35, zorder=2)


def _plot_panel_d(ax, theme: dict):
    """3D tilted triangular lattice of local oscillators/vectors (振子)."""
    ax.set_aspect("equal")
    ax.axis("off")

    coords = _triangular_lattice_coords(nrows=3, ncols=4, dx=1.08, dy=0.80, shear=0.50)
    _draw_lattice_edges(ax, coords)

    silver_sp = _make_sphere_sprite("#B8BCC4", size=120, specular=0.85)
    purple_c = lighten_hex(theme["purple_sphere"], 0.10) if not theme["has_pal_override"] else theme["purple_sphere"]
    blue_c = lighten_hex(theme["blue_sphere"], 0.08) if not theme["has_pal_override"] else theme["blue_sphere"]

    for (r, c), (x, y) in coords.items():
        sub = (r - c) % 3
        if sub == 0:
            # Blue vertical up arrow (+Sz)
            _draw_3d_arrow_on_site(
                ax, x, y, 0.0, 0.44,
                shaft_color=blue_c,
                silver_sprite=silver_sp,
                sphere_r=0.112,
                shaft_w=0.058,
                head_len=0.18,
                head_w=0.125,
                zorder=8,
                draw_rear_shaft=True,
            )
        elif sub == 2:
            # Purple arrow tilted up-right (maps to →)
            _draw_3d_arrow_on_site(
                ax, x, y, 0.25, 0.26,
                shaft_color=purple_c,
                silver_sprite=silver_sp,
                sphere_r=0.112,
                shaft_w=0.058,
                head_len=0.17,
                head_w=0.125,
                zorder=8,
                draw_rear_shaft=True,
            )
        else:
            # Purple arrow tilted up-left (maps to ←)
            _draw_3d_arrow_on_site(
                ax, x, y, -0.25, 0.26,
                shaft_color=purple_c,
                silver_sprite=silver_sp,
                sphere_r=0.112,
                shaft_w=0.058,
                head_len=0.17,
                head_w=0.125,
                zorder=8,
                draw_rear_shaft=True,
            )

    # Panel title label
    ax.text(0.55, 1.56, "振子", fontsize=11.0, ha="center", va="center", color=theme["ink"])

    # Clean 3D coordinate triad clearly right of the lattice (zero overlap with bottom-right spin)
    ox, oy = 4.35, 0.24
    ax.annotate("", xy=(ox, oy + 0.54), xytext=(ox, oy), arrowprops=dict(arrowstyle="-|>", color="#18161E", lw=1.6, mutation_scale=11), zorder=10)
    ax.annotate("", xy=(ox + 0.48, oy), xytext=(ox, oy), arrowprops=dict(arrowstyle="-|>", color="#18161E", lw=1.6, mutation_scale=11), zorder=10)
    ax.annotate("", xy=(ox - 0.30, oy - 0.29), xytext=(ox, oy), arrowprops=dict(arrowstyle="-|>", color="#18161E", lw=1.6, mutation_scale=11), zorder=10)
    ax.scatter([ox], [oy], s=42, color="#8A8E96", edgecolor="#2E2C34", linewidths=0.7, zorder=11)
    ax.text(ox + 0.05, oy + 0.59, r"$S_z$", fontsize=10.5, ha="left", va="center", color=theme["ink"])
    ax.text(ox + 0.52, oy - 0.02, r"$S_y$", fontsize=10.5, ha="left", va="center", color=theme["ink"])
    ax.text(ox - 0.36, oy - 0.34, r"$S_x$", fontsize=10.5, ha="center", va="top", color=theme["ink"])

    ax.set_xlim(-0.35, 5.18)
    ax.set_ylim(-0.30, 2.08)


def _draw_precession_ring(ax, cx: float, cy: float, w: float, h: float, zorder: int = 12):
    """Subtle 3D elliptical phase-precession arrow around the top of a tilted vector."""
    arc = Arc((cx, cy), width=w, height=h, angle=0, theta1=-25, theta2=255, color="#7A7782", lw=1.25, zorder=zorder)
    ax.add_patch(arc)
    # Small arrowhead near theta = 255 deg pointing along CCW precession
    ang = np.radians(255)
    ex = cx + (w / 2) * np.cos(ang)
    ey = cy + (h / 2) * np.sin(ang)
    ax.annotate(
        "",
        xy=(ex + 0.09, ey + 0.01),
        xytext=(ex, ey),
        arrowprops=dict(arrowstyle="-|>", color="#7A7782", lw=1.2, mutation_scale=8.5),
        zorder=zorder,
    )


def _plot_panel_e(ax, theme: dict):
    """Side-by-side rounded mapping legend (映射) showing vector ↔ field-state correspondence."""
    ax.set_aspect("equal")
    ax.axis("off")

    # Left and right soft rounded containers
    box_l = FancyBboxPatch(
        (0.06, 0.06), 0.88, 2.28,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor=theme["panel_l"], edgecolor="none", zorder=0,
    )
    box_r = FancyBboxPatch(
        (1.06, 0.06), 0.88, 2.28,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor=theme["panel_r"], edgecolor="none", zorder=0,
    )
    ax.add_patch(box_l)
    ax.add_patch(box_r)

    ax.text(1.00, 2.60, "映射", fontsize=11.0, ha="center", va="center", color=theme["ink"])

    silver_sp = _make_sphere_sprite("#B8BCC4", size=120, specular=0.85)
    purple_sp = _make_sphere_sprite(theme["purple_sphere"], size=140, specular=0.68)
    blue_sp = _make_sphere_sprite(theme["blue_sphere"], size=120, specular=0.72)
    purple_c = lighten_hex(theme["purple_sphere"], 0.10) if not theme["has_pal_override"] else theme["purple_sphere"]
    blue_c = lighten_hex(theme["blue_sphere"], 0.08) if not theme["has_pal_override"] else theme["blue_sphere"]

    # Row 1 (top): right-tilted purple vector with φ precession ↔ purple sphere (→) with φ arc
    _draw_3d_arrow_on_site(
        ax, 0.50, 1.88, 0.26, 0.23,
        shaft_color=purple_c, silver_sprite=silver_sp,
        sphere_r=0.105, shaft_w=0.056, head_len=0.16, head_w=0.116, zorder=6,
    )
    _draw_precession_ring(ax, 0.52, 2.11, w=0.52, h=0.15, zorder=10)
    ax.text(0.14, 2.16, r"$\phi$", fontsize=10.8, ha="center", va="center", color=theme["ink"])

    _draw_glossy_sphere(ax, 1.44, 1.88, 0.215, purple_sp, zorder=6)
    ax.annotate(
        "",
        xy=(1.57, 1.88), xytext=(1.30, 1.88),
        arrowprops=dict(arrowstyle="-|>", color="#16131A", lw=2.3, mutation_scale=10.0),
        zorder=10,
    )
    # Curved grey rotation indicator on right side of sphere
    arc_r = Arc((1.44, 1.88), width=0.56, height=0.45, angle=0, theta1=-55, theta2=65, color="#7A7782", lw=1.4, zorder=9)
    ax.add_patch(arc_r)
    ax.annotate(
        "",
        xy=(1.59, 2.075), xytext=(1.66, 2.025),
        arrowprops=dict(arrowstyle="-|>", color="#7A7782", lw=1.2, mutation_scale=8),
        zorder=9,
    )
    ax.text(1.83, 1.89, r"$\phi$", fontsize=10.8, ha="center", va="center", color=theme["ink"])

    # Row 2 (middle): left-tilted purple vector with φ precession ↔ purple sphere (←) with arc on left
    _draw_3d_arrow_on_site(
        ax, 0.50, 1.12, -0.26, 0.23,
        shaft_color=purple_c, silver_sprite=silver_sp,
        sphere_r=0.105, shaft_w=0.056, head_len=0.16, head_w=0.116, zorder=6,
    )
    _draw_precession_ring(ax, 0.48, 1.35, w=0.52, h=0.15, zorder=10)

    _draw_glossy_sphere(ax, 1.54, 1.12, 0.215, purple_sp, zorder=6)
    ax.annotate(
        "",
        xy=(1.41, 1.12), xytext=(1.68, 1.12),
        arrowprops=dict(arrowstyle="-|>", color="#16131A", lw=2.3, mutation_scale=10.0),
        zorder=10,
    )
    arc_l = Arc((1.54, 1.12), width=0.56, height=0.45, angle=0, theta1=115, theta2=235, color="#7A7782", lw=1.4, zorder=9)
    ax.add_patch(arc_l)
    ax.annotate(
        "",
        xy=(1.39, 1.315), xytext=(1.32, 1.265),
        arrowprops=dict(arrowstyle="-|>", color="#7A7782", lw=1.2, mutation_scale=8),
        zorder=9,
    )

    # Row 3 (bottom): blue vertical vector ↔ small glossy blue sphere
    _draw_3d_arrow_on_site(
        ax, 0.50, 0.36, 0.0, 0.37,
        shaft_color=blue_c, silver_sprite=silver_sp,
        sphere_r=0.105, shaft_w=0.056, head_len=0.165, head_w=0.118, zorder=6,
    )
    _draw_glossy_sphere(ax, 1.50, 0.36, 0.115, blue_sp, zorder=6)

    ax.set_xlim(-0.08, 2.08)
    ax.set_ylim(-0.05, 2.82)


def _plot_panel_f(ax, theme: dict):
    """Triangular lattice of coherent field-state / bosonic spheres (场态)."""
    ax.set_aspect("equal")
    ax.axis("off")

    coords = _triangular_lattice_coords(nrows=3, ncols=4, dx=1.08, dy=0.80, shear=0.50)
    _draw_lattice_edges(ax, coords)

    purple_sp = _make_sphere_sprite(theme["purple_sphere"], size=144, specular=0.68)
    blue_sp = _make_sphere_sprite(theme["blue_sphere"], size=120, specular=0.72)

    for (r, c), (x, y) in coords.items():
        sub = (r - c) % 3
        if sub == 0:
            _draw_glossy_sphere(ax, x, y, 0.125, blue_sp, zorder=8)
        else:
            _draw_glossy_sphere(ax, x, y, 0.225, purple_sp, zorder=8)
            if sub == 2:
                # Right arrow →
                ax.annotate(
                    "",
                    xy=(x + 0.135, y), xytext=(x - 0.135, y),
                    arrowprops=dict(arrowstyle="-|>", color="#141118", lw=2.3, mutation_scale=10.0),
                    zorder=11,
                )
            else:
                # Left arrow ←
                ax.annotate(
                    "",
                    xy=(x - 0.135, y), xytext=(x + 0.135, y),
                    arrowprops=dict(arrowstyle="-|>", color="#141118", lw=2.3, mutation_scale=10.0),
                    zorder=11,
                )

    ax.text(0.55, 1.56, "场态", fontsize=11.0, ha="center", va="center", color=theme["ink"])

    ax.set_xlim(-0.35, 4.78)
    ax.set_ylim(-0.30, 2.08)


def build_figure() -> plt.Figure:
    theme = _resolve_theme()

    # Exact aspect ratio of original Nature Fig. 1 (2121 x 1034, ar = 2.051)
    fig = plt.figure(figsize=(14.0, 6.825), facecolor="#FFFFFF")

    # Precisely proportioned manual axes matching original grid
    ax_a = fig.add_axes([0.032, 0.435, 0.292, 0.500])
    ax_b = fig.add_axes([0.372, 0.435, 0.292, 0.500])
    ax_c = fig.add_axes([0.706, 0.460, 0.270, 0.475])
    cb_c = fig.add_axes([0.730, 0.422, 0.236, 0.022])

    ax_d = fig.add_axes([0.004, 0.015, 0.408, 0.340])
    ax_e = fig.add_axes([0.434, 0.015, 0.162, 0.352])
    ax_f = fig.add_axes([0.630, 0.015, 0.362, 0.340])

    _plot_panel_a(ax_a, theme)
    _plot_panel_b(ax_b, theme)
    _plot_panel_c(ax_c, cb_c, theme)
    _plot_panel_d(ax_d, theme)
    _plot_panel_e(ax_e, theme)
    _plot_panel_f(ax_f, theme)

    # Crisp lowercase bold Nature-style panel labels
    labels = [
        (0.010, 0.962, "a"),
        (0.352, 0.962, "b"),
        (0.692, 0.962, "c"),
        (0.010, 0.345, "d"),
        (0.426, 0.345, "e"),
        (0.636, 0.345, "f"),
    ]
    for lx, ly, txt in labels:
        fig.text(lx, ly, txt, fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00128.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
