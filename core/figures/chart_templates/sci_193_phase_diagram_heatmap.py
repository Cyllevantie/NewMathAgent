import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle
from matplotlib.colors import to_rgb
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_white(rgb, frac):
    """Blend an RGB tuple toward white by frac (0=original, 1=white)."""
    r, g, b = rgb
    return (r + (1.0 - r) * frac, g + (1.0 - g) * frac, b + (1.0 - b) * frac)


def _mix_black(rgb, frac):
    """Blend an RGB tuple toward black by frac (0=original, 1=black)."""
    r, g, b = rgb
    return (r * (1.0 - frac), g * (1.0 - frac), b * (1.0 - frac))


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_palette or cmap_name:
        pal = get_palette("auto") if use_palette else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        c0 = to_rgb(pal[0])
        c1 = to_rgb(pal[1])
        c2 = to_rgb(pal[2])
        c3 = to_rgb(pal[3])
        c4 = to_rgb(pal[4]) if len(pal) > 4 else c0
        c5 = to_rgb(pal[5]) if len(pal) > 5 else c1
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            beam_cmap = cmap
            phase_i = _mix_white(cmap(0.88)[:3], 0.30)
            phase_ii = _mix_white(cmap(0.22)[:3], 0.25)
            phase_iii = _mix_white(cmap(0.55)[:3], 0.25)
            beam_core = cmap(0.75)[:3]
            beam_edge = cmap(0.28)[:3]
            sphere_base = cmap(0.18)[:3]
            arrow_red = cmap(0.12)[:3]
        else:
            beam_cmap = None
            phase_i = _mix_white(c4, 0.35)
            phase_ii = _mix_white(c0, 0.45)
            phase_iii = _mix_white(c1, 0.45)
            beam_core = _mix_white(c0, 0.38)
            beam_edge = _mix_black(c0, 0.05)
            sphere_base = c3
            arrow_red = _mix_black(c0, 0.12)
        return dict(
            phase_i=phase_i,
            phase_ii=phase_ii,
            phase_iii=phase_iii,
            bar_h2=c3,
            bar_blue=c2,
            bar_h1=c0,
            beam_core=beam_core,
            beam_edge=beam_edge,
            beam_cmap=beam_cmap,
            disc_fill=_mix_white(beam_edge, 0.22),
            disc_edge=_mix_black(beam_edge, 0.08),
            sphere_base=sphere_base,
            arrow_red=arrow_red,
            arrow_purple=c3,
            spin_dark=_mix_black(c3, 0.55),
            recolor=True,
        )
    # Exact Nature reference palette
    return dict(
        phase_i="#F6ECAC",
        phase_ii="#EFC5C6",
        phase_iii="#D0E0EE",
        bar_h2="#88469C",
        bar_blue="#1E6AB4",
        bar_h1="#CB3336",
        beam_core=to_rgb("#FAC8CA"),
        beam_edge=to_rgb("#EE6D72"),
        beam_cmap=None,
        disc_fill="#F08084",
        disc_edge="#DF464B",
        sphere_base=to_rgb("#7D3A82"),
        arrow_red="#C41E22",
        arrow_purple="#8F34A6",
        spin_dark="#382B3E",
        recolor=False,
    )


def _draw_inset_waveform(ax_main, bbox_data, t_vals, y_vals, ylim=(0.0, 1.05)):
    """Draw an inset L-shaped arrowed waveform subplot at bbox_data=(x0,y0,w,h) in main data coords."""
    x0, y0, w, h = bbox_data
    inv = ax_main.transData.transform
    fig = ax_main.figure
    inv_fig = fig.transFigure.inverted().transform
    p0 = inv_fig(inv((x0, y0)))
    p1 = inv_fig(inv((x0 + w, y0 + h)))
    ax_in = fig.add_axes([p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]], zorder=8)
    ax_in.set_facecolor("none")
    for sp in ax_in.spines.values():
        sp.set_visible(False)
    ax_in.set_xticks([])
    ax_in.set_yticks([])
    ax_in.set_xlim(-0.04, 1.08)
    ax_in.set_ylim(-0.06, 1.15)

    # L-shaped axes with crisp arrowheads
    ax_in.annotate(
        "",
        xy=(1.04, 0.0),
        xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.46", color="#111111", lw=1.45, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    ax_in.annotate(
        "",
        xy=(0.0, 1.08),
        xytext=(0.0, 0.0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.46", color="#111111", lw=1.45, shrinkA=0, shrinkB=0),
        zorder=3,
    )
    # Waveform curve
    ax_in.plot(t_vals, y_vals, color="#111111", lw=1.25, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    # Labels matching reference size & placement
    ax_in.text(0.08, 0.99, r"$|\Delta_{\mathrm{BCS}}|$", fontsize=15.5, ha="left", va="center", color="#111111", zorder=5)
    ax_in.text(0.88, 0.16, r"$t$", fontsize=16.5, ha="center", va="center", color="#111111", zorder=5)
    return ax_in


def _make_cylinder_rgba(width_px, height_px, ry_frac, is_top=True, tint_rgb=None):
    """Generate a photorealistic metallic chrome cylindrical mirror RGBA image."""
    H, W = height_px, width_px
    rgba = np.zeros((H, W, 4), dtype=np.float32)

    u = np.linspace(-1.0, 1.0, W)[None, :]  # [-1, 1]
    v = np.linspace(0.0, 1.0, H)[:, None]   # 0 at top, 1 at bottom

    # Elliptical top & bottom boundaries in normalized y
    ry = ry_frac  # vertical radius of ellipse in v units
    y_top_center = ry
    y_bot_center = 1.0 - ry

    # Metallic chrome horizontal reflection profile (matching Nature mirror look)
    stops = np.array([-1.00, -0.88, -0.78, -0.68, -0.58, -0.42, -0.30, -0.18, -0.05, 0.12, 0.28, 0.45, 0.62, 0.72, 0.84, 0.94, 1.00])
    lum   = np.array([0.46,  0.54,  0.34,  0.06,  0.22,  0.86,  0.94,  0.62,  0.07,  0.15, 0.40, 0.60, 0.82, 0.96, 0.86, 0.48, 0.36])
    prof = np.interp(u[0], stops, lum)
    r_ch = prof.copy()
    g_ch = prof.copy()
    b_ch = prof.copy()
    # Add cool steel-blue reflection near left-center metallic band
    cool_mask = np.exp(-((u[0] + 0.34) / 0.16) ** 2)
    b_ch = np.clip(b_ch + 0.10 * cool_mask, 0, 1)
    r_ch = np.clip(r_ch - 0.05 * cool_mask, 0, 1)
    if tint_rgb is not None:
        r_ch = 0.72 * r_ch + 0.28 * tint_rgb[0]
        g_ch = 0.72 * g_ch + 0.28 * tint_rgb[1]
        b_ch = 0.72 * b_ch + 0.28 * tint_rgb[2]

    # Subtle vertical shading on side wall
    wall_shade = 0.96 + 0.06 * np.cos((v - 0.5) * np.pi)
    wall_r = np.clip(r_ch[None, :] * wall_shade, 0, 1)
    wall_g = np.clip(g_ch[None, :] * wall_shade, 0, 1)
    wall_b = np.clip(b_ch[None, :] * wall_shade, 0, 1)

    # Bottom elliptical rim curve
    inside_x = np.abs(u) <= 1.0
    ell = np.sqrt(np.clip(1.0 - u ** 2, 0.0, 1.0))
    y_upper_back = y_top_center - ry * ell
    y_upper_front = y_top_center + ry * ell
    y_lower_front = y_bot_center + ry * ell

    # Side wall mask
    side_mask = (v >= y_upper_front) & (v <= y_lower_front) & inside_x
    rgba[side_mask, 0] = wall_r[side_mask]
    rgba[side_mask, 1] = wall_g[side_mask]
    rgba[side_mask, 2] = wall_b[side_mask]
    rgba[side_mask, 3] = 1.0

    # Rim shading along front top edge of cylinder wall (thin bright bevel)
    dist_front_edge = np.abs(v - y_upper_front)
    bevel = (dist_front_edge < 0.032) & side_mask
    rgba[bevel, :3] = np.clip(rgba[bevel, :3] * 0.55 + 0.35, 0, 1)

    # Subtle dark bottom lip
    dist_bot_edge = np.abs(v - y_lower_front)
    bot_lip = (dist_bot_edge < 0.028) & side_mask
    rgba[bot_lip, :3] = rgba[bot_lip, :3] * 0.52

    # Top cap ellipse
    cap_mask = (v >= y_upper_back) & (v <= y_upper_front) & inside_x
    if is_top:
        # Smooth matte-silver top cap with gentle directional sheen
        cap_lum = 0.62 + 0.22 * (0.5 * u + 0.5) - 0.10 * ((v - y_top_center) / max(ry, 1e-6))
        cap_r = np.clip(cap_lum, 0.35, 0.96)
        cap_g = np.clip(cap_lum, 0.35, 0.96)
        cap_b = np.clip(cap_lum + 0.015, 0.35, 0.97)
    else:
        # Reflective pinkish-glowing inner surface of bottom mirror
        rad = np.sqrt(u ** 2 + ((v - y_top_center) / max(ry, 1e-6)) ** 2)
        glow = np.exp(-2.2 * rad ** 2)
        base = 0.72 - 0.16 * rad
        if tint_rgb is not None:
            cap_r = np.clip(base * (1 - 0.45 * glow) + tint_rgb[0] * 0.45 * glow, 0, 1)
            cap_g = np.clip(base * (1 - 0.45 * glow) + tint_rgb[1] * 0.45 * glow, 0, 1)
            cap_b = np.clip(base * (1 - 0.45 * glow) + tint_rgb[2] * 0.45 * glow, 0, 1)
        else:
            cap_r = np.clip(base + 0.22 * glow, 0, 1)
            cap_g = np.clip(base - 0.08 * glow, 0, 1)
            cap_b = np.clip(base - 0.08 * glow, 0, 1)

    cap_r_2d = np.broadcast_to(cap_r, (H, W))
    cap_g_2d = np.broadcast_to(cap_g, (H, W))
    cap_b_2d = np.broadcast_to(cap_b, (H, W))
    rgba[cap_mask, 0] = cap_r_2d[cap_mask]
    rgba[cap_mask, 1] = cap_g_2d[cap_mask]
    rgba[cap_mask, 2] = cap_b_2d[cap_mask]
    rgba[cap_mask, 3] = 1.0

    # Crisp dark rim around outer cap ellipse
    norm_rad = np.sqrt(u ** 2 + ((v - y_top_center) / max(ry, 1e-6)) ** 2)
    rim_ring = (np.abs(norm_rad - 0.985) < 0.025) & (v >= y_upper_back - 0.01) & (v <= y_upper_front + 0.01)
    rgba[rim_ring, :3] *= 0.62

    # Subtle outer side vertical dark edge
    edge_x = (np.abs(u) > 0.975) & (v >= y_top_center) & (v <= y_lower_front)
    rgba[edge_x, :3] *= 0.60

    return rgba


def _make_beam_rgba(width_px, height_px, w_waist, z_r, core_rgb, edge_rgb, beam_cmap=None):
    """Generate smooth hyperboloid translucent optical cavity beam RGBA."""
    H, W = height_px, width_px
    y = np.linspace(-1.0, 1.0, H)[:, None]  # -1 bottom, +1 top
    x = np.linspace(-1.0, 1.0, W)[None, :]

    # Gaussian beam waist profile: wider at top/bottom, pinched in middle
    w_y = w_waist * np.sqrt(1.0 + (y / z_r) ** 2)
    r = np.abs(x) / w_y

    inside = r <= 1.0
    # Radial profile: soft luminous core, richer colored edges (fresnel tube look)
    edge_t = np.clip(r ** 2.4, 0.0, 1.0)
    # Vertical fade slightly brighter near mirrors
    vert_bright = 0.85 + 0.20 * (y ** 2)

    rgba = np.zeros((H, W, 4), dtype=np.float32)
    if beam_cmap is not None:
        c_val = np.clip(0.32 + 0.45 * (1.0 - edge_t) + 0.12 * (y ** 2), 0.0, 1.0)
        mapped = beam_cmap(c_val)
        rgba[..., 0] = mapped[..., 0]
        rgba[..., 1] = mapped[..., 1]
        rgba[..., 2] = mapped[..., 2]
    else:
        for ch in range(3):
            col = core_rgb[ch] * (1.0 - edge_t) + edge_rgb[ch] * edge_t
            rgba[..., ch] = np.clip(col * vert_bright, 0.0, 1.0)

    # Opacity: richer translucent coral tube matching Nature reference
    alpha_prof = (0.68 + 0.30 * (r ** 2.1)) * (0.90 + 0.14 * (y ** 2))
    # Soft anti-aliased edge
    aa = np.clip((1.0 - r) / 0.032, 0.0, 1.0)
    # Soft elliptical curve fade at top & bottom ends so beam seats naturally inside mirrors
    rgba[..., 3] = np.where(inside, np.clip(alpha_prof * aa, 0.0, 0.96), 0.0)
    return rgba


def _make_sphere_rgba(size_px, base_rgb):
    """Generate a glossy 3D ray-traced sphere RGBA image."""
    N = size_px
    lin = np.linspace(-1.05, 1.05, N)
    X, Y = np.meshgrid(lin, lin)  # Y increases downward in imshow origin='upper'
    R2 = X ** 2 + Y ** 2
    inside = R2 <= 1.0
    Z = np.sqrt(np.clip(1.0 - R2, 0.0, 1.0))

    # Normal vector (up is -Y in image coords)
    nx, ny, nz = X, -Y, Z

    # Primary light from upper-left-front
    lx, ly, lz = -0.45, 0.55, 0.70
    ln = np.sqrt(lx ** 2 + ly ** 2 + lz ** 2)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    # Half vector for Blinn-Phong specular
    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.sqrt(hx ** 2 + hy ** 2 + hz ** 2)
    ndoth = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0.0, 1.0)
    spec_sharp = ndoth ** 36
    spec_broad = ndoth ** 6

    # Soft bottom rim bounce light from pink cavity
    rim = np.clip((1.0 - nz) ** 2.6, 0.0, 1.0) * np.clip(-ny * 0.5 + 0.5, 0.0, 1.0)

    rgba = np.zeros((N, N, 4), dtype=np.float32)
    ambient = 0.28
    diff = 0.92 * ndotl
    for ch in range(3):
        val = (
            base_rgb[ch] * (ambient + diff)
            + 0.34 * spec_broad * (0.55 + 0.45 * base_rgb[ch])
            + 0.88 * spec_sharp
            + 0.16 * rim * (1.0 if ch == 0 else 0.55)
        )
        rgba[..., ch] = np.clip(val, 0.0, 1.0)

    # Anti-aliased outer edge
    dist = np.sqrt(R2)
    alpha = np.clip((1.0 - dist) / 0.04, 0.0, 1.0)
    rgba[..., 3] = alpha
    return rgba


def _draw_spin_sphere(ax, cx, cy, rad, spin_up, sphere_rgba, spin_color, zorder_base=10):
    """Draw a 3D sphere with a clean vertical spin arrow piercing through it."""
    shaft_lw = 2.6
    # Bottom segment (emerges below sphere)
    if spin_up:
        # Tail below sphere
        ax.plot([cx, cx], [cy - rad * 1.48, cy - rad * 0.78], color=spin_color, lw=shaft_lw, solid_capstyle="butt", zorder=zorder_base)
    else:
        # Arrowhead pointing down below sphere
        ax.annotate(
            "",
            xy=(cx, cy - rad * 1.98),
            xytext=(cx, cy - rad * 0.65),
            arrowprops=dict(arrowstyle="-|>,head_width=0.34,head_length=0.45", color=spin_color, lw=shaft_lw, shrinkA=0, shrinkB=0),
            zorder=zorder_base + 2,
        )

    # Glossy sphere
    ax.imshow(
        sphere_rgba,
        extent=[cx - rad * 1.05, cx + rad * 1.05, cy - rad * 1.05, cy + rad * 1.05],
        origin="upper",
        zorder=zorder_base + 1,
        aspect="auto",
        interpolation="bilinear",
    )

    # Top segment (emerges above sphere)
    if spin_up:
        # Arrowhead pointing up above sphere
        ax.annotate(
            "",
            xy=(cx, cy + rad * 1.98),
            xytext=(cx, cy + rad * 0.65),
            arrowprops=dict(arrowstyle="-|>,head_width=0.34,head_length=0.45", color=spin_color, lw=shaft_lw, shrinkA=0, shrinkB=0),
            zorder=zorder_base + 2,
        )
    else:
        # Tail peeking above sphere
        ax.plot([cx, cx], [cy + rad * 0.72, cy + rad * 1.48], color=spin_color, lw=shaft_lw, solid_capstyle="butt", zorder=zorder_base)


def main():
    C = _resolve_colors()

    # Exact aspect ratio of reference 974x707 (ar = 1.37765)
    fig = plt.figure(figsize=(9.74, 7.07), dpi=240, facecolor="#FFFFFF")

    # ============================================================
    # Left Panel: Quantum Phase Diagram
    # ============================================================
    # Reference pixel box: x=[77, 570]/974, y_from_bot=[125, 630]/707
    ax = fig.add_axes([0.080, 0.177, 0.506, 0.714], zorder=1)
    ax.set_xlim(0.0, 3.0)
    ax.set_ylim(0.0, 3.0)

    # Exact phase boundaries extracted from reference
    x_i_ii = 0.320
    x_i_iii = 0.636
    x_curve_pts = np.array([0.636, 0.70, 0.82, 0.95, 1.20, 1.45, 1.70, 1.95, 2.20, 2.45, 2.70, 2.948])
    y_curve_pts = np.array([1.000, 1.012, 1.066, 1.158, 1.354, 1.574, 1.806, 2.038, 2.281, 2.520, 2.758, 3.000])
    pchip = PchipInterpolator(x_curve_pts, y_curve_pts)
    xc = np.linspace(0.636, 2.948, 250)
    yc = np.clip(pchip(xc), 1.0, 3.0)

    # Region I (Yellow)
    poly_i = [(0.0, 0.0), (x_i_ii, 0.0), (x_i_ii, 1.0), (x_i_iii, 1.0), (x_i_iii, 3.0), (0.0, 3.0)]
    ax.add_patch(Polygon(poly_i, closed=True, facecolor=C["phase_i"], edgecolor="none", zorder=1))

    # Region III & V (Light Blue)
    poly_iii = [(x_i_iii, 1.0)] + list(zip(xc, yc)) + [(x_i_iii, 3.0)]
    ax.add_patch(Polygon(poly_iii, closed=True, facecolor=C["phase_iii"], edgecolor="none", zorder=1))

    # Region II (Pink)
    poly_ii = [(x_i_ii, 0.0), (3.0, 0.0), (3.0, 3.0), (2.948, 3.0)] + list(zip(xc[::-1], yc[::-1])) + [(x_i_ii, 1.0)]
    ax.add_patch(Polygon(poly_ii, closed=True, facecolor=C["phase_ii"], edgecolor="none", zorder=1))

    # Crisp black boundary lines
    ax.plot([x_i_ii, x_i_ii, x_i_iii, x_i_iii], [0.0, 1.0, 1.0, 3.0], color="#111111", lw=1.35, zorder=3)
    ax.plot(xc, yc, color="#111111", lw=1.35, zorder=3)

    # Colored slice / trajectory bars
    # H2 purple horizontal bar (drawn below blue vertical bar)
    h2_y = 2.439
    h2_h = 0.056
    ax.add_patch(Rectangle((0.0, h2_y - h2_h / 2), 3.0, h2_h, facecolor=C["bar_h2"], edgecolor="none", zorder=4))

    # H1 red dashed horizontal bar
    h1_y = 0.070
    h1_h = 0.058
    dash_starts = np.arange(0.0, 3.0, 0.214)
    dash_w = 0.095
    for ds in dash_starts:
        dw = min(dash_w, 3.0 - ds)
        if dw > 0.01:
            ax.add_patch(Rectangle((ds, h1_y - h1_h / 2), dw, h1_h, facecolor=C["bar_h1"], edgecolor="none", zorder=4))

    # Blue vertical bar (drawn OVER both H1 and H2!)
    blue_x = 2.528
    blue_w = 0.060
    ax.add_patch(Rectangle((blue_x - blue_w / 2, 0.0), blue_w, 3.0, facecolor=C["bar_blue"], edgecolor="none", zorder=5))

    # Region labels
    ax.text(0.315, 2.74, "I", fontsize=21, ha="center", va="center", color="#111111", zorder=7)
    ax.text(1.56, 2.74, "III", fontsize=21, ha="center", va="center", color="#111111", zorder=7)
    ax.text(2.645, 2.835, "V", fontsize=20, ha="center", va="center", color="#111111", zorder=7)
    ax.text(2.815, 1.48, "II", fontsize=21, ha="center", va="center", color="#111111", zorder=7)
    ax.text(2.81, 2.58, "H2", fontsize=17.5, ha="center", va="center", color="#111111", zorder=7)
    ax.text(2.81, 0.20, "H1", fontsize=17.5, ha="center", va="center", color=C["bar_h1"], zorder=7)

    # Frame spines & ticks
    for sp in ax.spines.values():
        sp.set_linewidth(1.45)
        sp.set_color("#111111")
        sp.set_zorder(9)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_yticks([0, 1, 2, 3])
    ax.tick_params(axis="both", which="major", labelsize=16.5, length=7.5, width=1.45, pad=7, direction="out", color="#111111")
    ax.set_xlabel(r"$\chi N / E_{\mathrm{W}}$", fontsize=20, labelpad=9, color="#111111")

    # ============================================================
    # 3 Inset Waveform Subplots (matching exact decay/oscillation)
    # ============================================================
    t_dense = np.linspace(0.0, 0.96, 360)

    # Inset I: fast exponential decay with small damped ringing near zero
    y_i = 0.84 * np.exp(-t_dense / 0.082) + 0.095 * np.exp(-t_dense / 0.24) * np.sin(2.0 * np.pi * 6.8 * t_dense) + 0.028
    y_i = np.clip(y_i, 0.015, 0.92)
    _draw_inset_waveform(ax, (0.065, 1.65, 0.56, 0.65), t_dense, y_i)

    # Inset III: persistent large-amplitude oscillation (limit cycle)
    y_iii = 0.49 + 0.29 * (0.82 + 0.18 * np.exp(-t_dense / 0.30)) * np.cos(2.0 * np.pi * 6.35 * t_dense)
    y_iii[:26] = 0.49 + 0.37 * np.cos(2.0 * np.pi * 6.35 * t_dense[:26])
    y_iii = np.clip(y_iii, 0.14, 0.88)
    _draw_inset_waveform(ax, (0.765, 1.65, 0.72, 0.65), t_dense, y_iii)

    # Inset II: rapid damping to steady finite plateau
    y_ii = 0.57 + 0.12 * np.exp(-t_dense / 0.22) * np.cos(2.0 * np.pi * 6.3 * t_dense)
    _draw_inset_waveform(ax, (1.72, 1.00, 0.70, 0.65), t_dense, y_ii)

    # ============================================================
    # Right Panel (d): 3D Optical Cavity Quantum Schematic
    # ============================================================
    ax_d = fig.add_axes([0.595, 0.025, 0.385, 0.92], zorder=2)
    ax_d.set_xlim(0.0, 1.0)
    ax_d.set_ylim(0.0, 1.0)
    ax_d.axis("off")

    # Panel label 'd'
    ax_d.text(0.08, 0.920, "d", fontsize=22, fontweight="bold", ha="center", va="center", color="#111111")

    cx = 0.565  # horizontal center of cavity

    # 1. Optical cavity waisted Gaussian beam (rendered behind mirrors' lips)
    beam_w = 0.68
    beam_y0, beam_y1 = 0.225, 0.840
    beam_rgba = _make_beam_rgba(
        width_px=380,
        height_px=520,
        w_waist=0.69,
        z_r=0.90,
        core_rgb=C["beam_core"],
        edge_rgb=C["beam_edge"],
        beam_cmap=C["beam_cmap"],
    )

    # 2. Top & bottom cylindrical metallic mirrors
    mir_w = 0.72
    mir_h = 0.120
    tint = C["beam_edge"] if C["recolor"] else None
    top_mir_rgba = _make_cylinder_rgba(400, 130, ry_frac=0.22, is_top=True, tint_rgb=tint)
    bot_mir_rgba = _make_cylinder_rgba(400, 130, ry_frac=0.22, is_top=False, tint_rgb=tint)

    # Draw bottom mirror FIRST (so beam sits neatly on top of its reflective face!)
    ax_d.imshow(
        bot_mir_rgba,
        extent=[cx - mir_w / 2, cx + mir_w / 2, 0.148, 0.148 + mir_h],
        origin="upper",
        zorder=2,
        aspect="auto",
        interpolation="bilinear",
    )

    # Draw cavity beam
    ax_d.imshow(
        beam_rgba,
        extent=[cx - beam_w / 2, cx + beam_w / 2, beam_y0, beam_y1],
        origin="upper",
        zorder=3,
        aspect="auto",
        interpolation="bilinear",
    )

    # Draw thin glowing rim on top of bottom mirror face so it blends seamlessly
    ax_d.add_patch(
        Ellipse((cx, 0.240), width=0.64, height=0.056, facecolor=C["disc_fill"], alpha=0.40, edgecolor=C["disc_edge"], lw=1.1, zorder=3.5)
    )

    # Draw top mirror OVER top of beam
    ax_d.imshow(
        top_mir_rgba,
        extent=[cx - mir_w / 2, cx + mir_w / 2, 0.822, 0.822 + mir_h],
        origin="upper",
        zorder=15,
        aspect="auto",
        interpolation="bilinear",
    )

    # 3. Four standing-wave antinode elliptical planes
    def beam_half_width(y_val):
        yn = (y_val - 0.5 * (beam_y0 + beam_y1)) / (0.5 * (beam_y1 - beam_y0))
        return 0.5 * beam_w * 0.69 * np.sqrt(1.0 + (yn / 0.90) ** 2)

    layer_ys = [0.728, 0.588, 0.445, 0.308]
    for ly in layer_ys:
        hw = beam_half_width(ly) * 0.985
        ax_d.add_patch(
            Ellipse(
                (cx, ly),
                width=2.0 * hw,
                height=0.088,
                facecolor=C["disc_fill"],
                alpha=0.30,
                edgecolor=C["disc_edge"],
                lw=1.10,
                zorder=5,
            )
        )

    # 4. Glossy 3D spin spheres arranged on the 4 planes
    sphere_rgba = _make_sphere_rgba(140, C["sphere_base"])
    sph_rad_x = 0.057
    aspect_comp = (0.385 * 9.74) / (0.92 * 7.07)

    spheres_spec = [
        # L1 (top): 2 spheres
        (-0.090, 0.728, False, 8),
        ( 0.078, 0.736, True,  8),
        # L2 (k): 3 spheres
        (-0.128, 0.588, True,  10),
        ( 0.008, 0.596, True,  10),
        ( 0.146, 0.588, True,  10),
        # L3: 2 spheres
        (-0.102, 0.446, False, 11),
        ( 0.128, 0.454, False, 11),
        # L4 (k'): 3 spheres
        (-0.125, 0.308, False, 12),
        ( 0.004, 0.328, True,  12),
        ( 0.135, 0.308, False, 12),
    ]

    for dx, sy, spin_up, zb in spheres_spec:
        cx_s = cx + dx
        rx = sph_rad_x
        ry = sph_rad_x * aspect_comp
        # Tail behind / tip in front with circular sphere aspect
        shaft_lw = 2.6
        if spin_up:
            ax_d.plot([cx_s, cx_s], [sy - ry * 1.55, sy - ry * 0.75], color=C["spin_dark"], lw=shaft_lw, solid_capstyle="butt", zorder=zb)
        else:
            ax_d.annotate(
                "",
                xy=(cx_s, sy - ry * 1.98),
                xytext=(cx_s, sy - ry * 0.60),
                arrowprops=dict(arrowstyle="-|>,head_width=0.34,head_length=0.45", color=C["spin_dark"], lw=shaft_lw, shrinkA=0, shrinkB=0),
                zorder=zb + 2,
            )
        ax_d.imshow(
            sphere_rgba,
            extent=[cx_s - rx * 1.05, cx_s + rx * 1.05, sy - ry * 1.05, sy + ry * 1.05],
            origin="upper",
            zorder=zb + 1,
            aspect="auto",
            interpolation="bilinear",
        )
        if spin_up:
            ax_d.annotate(
                "",
                xy=(cx_s, sy + ry * 1.98),
                xytext=(cx_s, sy + ry * 0.60),
                arrowprops=dict(arrowstyle="-|>,head_width=0.34,head_length=0.45", color=C["spin_dark"], lw=shaft_lw, shrinkA=0, shrinkB=0),
                zorder=zb + 2,
            )
        else:
            ax_d.plot([cx_s, cx_s], [sy + ry * 0.75, sy + ry * 1.55], color=C["spin_dark"], lw=shaft_lw, solid_capstyle="butt", zorder=zb)

    # 5. Four curved double-headed red interaction arrows (χ)
    red_arr_kw = dict(
        arrowstyle="<|-|>,head_width=0.38,head_length=0.48",
        color=C["arrow_red"],
        lw=3.8,
        shrinkA=2,
        shrinkB=2,
        mutation_scale=13.5,
    )
    # Left outer long curve (k <-> k')
    ax_d.add_patch(
        FancyArrowPatch(
            (cx - 0.172, 0.580),
            (cx - 0.172, 0.312),
            connectionstyle="arc3,rad=0.48",
            zorder=14,
            **red_arr_kw,
        )
    )
    # Right outer curve (L1 right <-> L3 right)
    ax_d.add_patch(
        FancyArrowPatch(
            (cx + 0.128, 0.728),
            (cx + 0.180, 0.458),
            connectionstyle="arc3,rad=-0.46",
            zorder=14,
            **red_arr_kw,
        )
    )
    # Inner middle curve (L2 right <-> L3 left)
    ax_d.add_patch(
        FancyArrowPatch(
            (cx + 0.120, 0.556),
            (cx - 0.052, 0.450),
            connectionstyle="arc3,rad=-0.26",
            zorder=14,
            **red_arr_kw,
        )
    )
    # Bottom small U-curve (L4 middle <-> L4 right)
    ax_d.add_patch(
        FancyArrowPatch(
            (cx + 0.018, 0.290),
            (cx + 0.120, 0.282),
            connectionstyle="arc3,rad=0.66",
            zorder=14,
            **red_arr_kw,
        )
    )

    # 6. Labels & purple indicator arrows (k, k', χ)
    ax_d.text(cx - 0.405, 0.588, r"$k$", fontsize=19, ha="center", va="center", color="#111111", zorder=16)
    ax_d.annotate(
        "",
        xy=(cx - 0.188, 0.588),
        xytext=(cx - 0.352, 0.588),
        arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.40", color=C["arrow_purple"], lw=2.5, shrinkA=0, shrinkB=0),
        zorder=16,
    )
    ax_d.text(cx - 0.410, 0.308, r"$k'$", fontsize=19, ha="center", va="center", color="#111111", zorder=16)
    ax_d.annotate(
        "",
        xy=(cx - 0.188, 0.308),
        xytext=(cx - 0.352, 0.308),
        arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.40", color=C["arrow_purple"], lw=2.5, shrinkA=0, shrinkB=0),
        zorder=16,
    )
    ax_d.text(cx - 0.375, 0.450, r"$\chi$", fontsize=19, ha="center", va="center", color="#111111", zorder=16)

    # 7. Escaping wavy photon arrow below bottom mirror (Δ_BCS)
    s = np.linspace(0.0, 1.0, 160)
    wx = cx - 0.048 + 0.015 * np.sin(2.0 * np.pi * 2.35 * s) - 0.010 * (s ** 3)
    wy = 0.145 - 0.088 * s
    ax_d.plot(wx, wy, color=C["arrow_red"], lw=3.0, solid_capstyle="round", zorder=14)
    ax_d.annotate(
        "",
        xy=(wx[-1] - 0.012, wy[-1] - 0.014),
        xytext=(wx[-14], wy[-14]),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.48", color=C["arrow_red"], lw=3.0, shrinkA=0, shrinkB=0),
        zorder=14,
    )
    ax_d.text(cx + 0.025, 0.075, r"$\Delta_{\mathrm{BCS}}$", fontsize=18, ha="left", va="center", color="#111111", zorder=16)

    # ============================================================
    # Save output
    # ============================================================
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use fixed canvas size matching exact 974x707 aspect ratio
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
