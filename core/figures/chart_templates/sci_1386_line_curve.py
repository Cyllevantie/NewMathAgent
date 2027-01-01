import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath
from matplotlib.ticker import LogLocator, NullFormatter
from scipy.interpolate import CubicSpline

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(c1, c2, t):
    r1 = np.array(mcolors.to_rgb(c1))
    r2 = np.array(mcolors.to_rgb(c2))
    return mcolors.to_hex(np.clip(r1 * (1.0 - t) + r2 * t, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_primary = pal[0]
        c_secondary = pal[1]
        c_tertiary = pal[2]
        c_bg_seed = pal[3] if len(pal) > 3 else pal[0]
        return {
            "bg_panel": _blend(c_bg_seed, "#FFFFFF", 0.50),
            "wave_blue": c_primary,
            "wave_red": c_secondary,
            "line_gray": c_tertiary,
            "line_red": c_secondary,
            "line_blue": c_primary,
            "cu_orange": c_secondary,
            "fibre_label": c_primary,
            "fibre_stroke": _blend(c_primary, "#333333", 0.15),
            "skin_base": "#F0DED4",
            "skin_shade": "#DCC0B2",
            "skin_highlight": "#F8ECE5",
            "skin_edge": "#C9A898",
            "nail_fill": "#E8CBC0",
            "nail_edge": "#CAA697",
            "drop_blue": c_primary,
            "drop_light": _blend(c_primary, "#FFFFFF", 0.52),
            "roller_outer": _blend(c_tertiary, "#FFFFFF", 0.42),
            "roller_inner": _blend(c_tertiary, "#FFFFFF", 0.62),
            "roller_rim": _blend(c_tertiary, "#555555", 0.20),
            "roller_arrow": _blend(c_primary, "#111111", 0.30),
            "text_dark": "#141414",
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0 = mcolors.to_hex(cmap(0.22))
        c1 = mcolors.to_hex(cmap(0.78))
        c2 = mcolors.to_hex(cmap(0.50))
        return {
            "bg_panel": _blend(c2, "#FFFFFF", 0.52),
            "wave_blue": c0,
            "wave_red": c1,
            "line_gray": c2,
            "line_red": c1,
            "line_blue": c0,
            "cu_orange": c1,
            "fibre_label": c0,
            "fibre_stroke": c0,
            "skin_base": "#F0DED4",
            "skin_shade": "#DCC0B2",
            "skin_highlight": "#F8ECE5",
            "skin_edge": "#C9A898",
            "nail_fill": "#E8CBC0",
            "nail_edge": "#CAA697",
            "drop_blue": c0,
            "drop_light": _blend(c0, "#FFFFFF", 0.52),
            "roller_outer": _blend(c2, "#FFFFFF", 0.42),
            "roller_inner": _blend(c2, "#FFFFFF", 0.62),
            "roller_rim": _blend(c2, "#555555", 0.20),
            "roller_arrow": _blend(c0, "#111111", 0.30),
            "text_dark": "#141414",
        }

    # Exact reference palette (Nature Electronics d08929)
    return {
        "bg_panel": "#EEF2FA",
        "wave_blue": "#3F6FA8",
        "wave_red": "#C83834",
        "line_gray": "#8D8D8D",
        "line_red": "#C92A2A",
        "line_blue": "#1F5EA8",
        "cu_orange": "#E8823A",
        "fibre_label": "#557EB8",
        "fibre_stroke": "#7E93B2",
        "skin_base": "#F0DED4",
        "skin_shade": "#DDC2B4",
        "skin_highlight": "#F8EDE7",
        "skin_edge": "#CAA999",
        "nail_fill": "#EAD0C5",
        "nail_edge": "#CCA899",
        "drop_blue": "#428ACD",
        "drop_light": "#9DCBEF",
        "roller_outer": "#C5C5C5",
        "roller_inner": "#D9D9D9",
        "roller_rim": "#9E9E9E",
        "roller_arrow": "#425065",
        "text_dark": "#141414",
    }


def _transform_pts(pts, origin, angle_deg, scale_x, scale_y=None):
    """Map local (u, v) points into figure coords preserving true aspect ratio."""
    if scale_y is None:
        scale_y = scale_x
    rad = np.deg2rad(angle_deg)
    ca, sa = np.cos(rad), np.sin(rad)
    u = pts[:, 0]
    v = pts[:, 1]
    x = u * ca - v * sa
    y = u * sa + v * ca
    return np.column_stack([origin[0] + x * scale_x, origin[1] + y * scale_y])


def _finger_profile():
    """Smooth parametric closed contour of an index finger in local (u, v)."""
    # Upper contour: wrist/base (u=0) -> dorsal knuckle -> nail edge -> tip
    u_top = np.array([0.00, 0.20, 0.42, 0.62, 0.78, 0.90, 0.965, 1.00])
    v_top = np.array([0.185, 0.175, 0.160, 0.150, 0.140, 0.118, 0.072, 0.000])
    cs_top = CubicSpline(u_top, v_top)
    uu_t = np.linspace(0.0, 1.0, 80)
    vv_t = cs_top(uu_t)

    # Lower contour: tip -> fleshy pad -> slight dip -> base
    u_bot = np.array([0.00, 0.18, 0.40, 0.56, 0.74, 0.88, 0.96, 1.00])
    v_bot = np.array([-0.168, -0.162, -0.150, -0.158, -0.168, -0.136, -0.078, 0.000])
    cs_bot = CubicSpline(u_bot, v_bot)
    uu_b = np.linspace(1.0, 0.0, 80)
    vv_b = cs_bot(uu_b)

    contour = np.vstack([
        np.column_stack([uu_t, vv_t]),
        np.column_stack([uu_b[1:], vv_b[1:]]),
    ])
    return contour, cs_top, cs_bot


def _draw_finger(ax, origin, angle_deg, size, ar_fig, colors, cu_tape=True, fibres=True):
    """Draw a vector finger illustration with copper tape and wrapped fibres.

    ar_fig = fig_width / fig_height so circles/rotations never squash.
    """
    sx = size / ar_fig
    sy = size

    contour_loc, cs_top, cs_bot = _finger_profile()
    contour = _transform_pts(contour_loc, origin, angle_deg, sx, sy)

    # Main finger polygon (also serves as clip_path for inner details)
    finger_patch = mpatches.Polygon(
        contour,
        closed=True,
        facecolor=colors["skin_base"],
        edgecolor=colors["skin_edge"],
        linewidth=0.75,
        joinstyle="round",
        zorder=5,
    )
    ax.add_patch(finger_patch)

    # Subtle ventral (underside) shading for 3D roundness
    u_sh = np.linspace(0.0, 1.0, 60)
    v_sh_hi = np.minimum(cs_bot(u_sh) + 0.085, cs_top(u_sh) - 0.04)
    v_sh_lo = cs_bot(u_sh) - 0.01
    shade_loc = np.vstack([
        np.column_stack([u_sh, v_sh_hi]),
        np.column_stack([u_sh[::-1], v_sh_lo[::-1]]),
    ])
    shade_patch = mpatches.Polygon(
        _transform_pts(shade_loc, origin, angle_deg, sx, sy),
        closed=True,
        facecolor=colors["skin_shade"],
        edgecolor="none",
        alpha=0.58,
        zorder=6,
    )
    shade_patch.set_clip_path(finger_patch)
    ax.add_patch(shade_patch)

    # Subtle dorsal soft highlight along shaft
    u_hi = np.linspace(0.08, 0.72, 40)
    v_hi_top = cs_top(u_hi) - 0.025
    v_hi_bot = cs_top(u_hi) - 0.075
    hi_loc = np.vstack([
        np.column_stack([u_hi, v_hi_top]),
        np.column_stack([u_hi[::-1], v_hi_bot[::-1]]),
    ])
    hi_patch = mpatches.Polygon(
        _transform_pts(hi_loc, origin, angle_deg, sx, sy),
        closed=True,
        facecolor=colors["skin_highlight"],
        edgecolor="none",
        alpha=0.60,
        zorder=6,
    )
    hi_patch.set_clip_path(finger_patch)
    ax.add_patch(hi_patch)

    # Nail plate along upper distal tip
    u_n = np.linspace(0.68, 0.96, 30)
    v_n_top = cs_top(u_n) + 0.002
    v_n_bot = cs_top(u_n) - 0.030 * np.sin(np.linspace(0.15, np.pi - 0.15, 30))
    nail_loc = np.vstack([
        np.column_stack([u_n, v_n_top]),
        np.column_stack([u_n[::-1], v_n_bot[::-1]]),
    ])
    nail_patch = mpatches.Polygon(
        _transform_pts(nail_loc, origin, angle_deg, sx, sy),
        closed=True,
        facecolor=colors["nail_fill"],
        edgecolor=colors["nail_edge"],
        linewidth=0.45,
        zorder=7,
    )
    nail_patch.set_clip_path(finger_patch)
    ax.add_patch(nail_patch)

    # Subtle skin knuckle creases along shaft
    for u_k, len_k in [(0.33, 0.065), (0.37, 0.052)]:
        t_c = np.linspace(-0.5, 0.5, 16)
        uk = u_k + 0.010 * (1.0 - 4.0 * t_c**2)
        vk = 0.055 + len_k * t_c
        pk = _transform_pts(np.column_stack([uk, vk]), origin, angle_deg, sx, sy)
        ax.plot(pk[:, 0], pk[:, 1], color=colors["skin_edge"], lw=0.45, alpha=0.55, zorder=7)

    # Wrapped sensing fibres around distal phalanx (clipped inside finger)
    if fibres:
        t_v = np.linspace(0.0, 1.0, 26)
        for u0 in np.linspace(0.55, 0.84, 15):
            v0 = float(cs_bot(u0)) - 0.015
            v1 = float(cs_top(u0)) + 0.015
            vv = v0 + (v1 - v0) * t_v
            # Slight perspective bow wrapping around a cylinder
            uu = u0 + 0.048 * np.sin(np.pi * t_v)
            pts_f = _transform_pts(np.column_stack([uu, vv]), origin, angle_deg, sx, sy)
            ln, = ax.plot(
                pts_f[:, 0],
                pts_f[:, 1],
                color=colors["fibre_stroke"],
                lw=0.72,
                alpha=0.95,
                solid_capstyle="round",
                zorder=8,
            )
            ln.set_clip_path(finger_patch)

    # Copper tape strip flush along dorsal edge
    if cu_tape:
        u_cu = np.linspace(0.50, 0.78, 30)
        v_cu = cs_top(u_cu) + 0.014
        pts_cu = _transform_pts(np.column_stack([u_cu, v_cu]), origin, angle_deg, sx, sy)
        ax.plot(
            pts_cu[:, 0],
            pts_cu[:, 1],
            color=colors["cu_orange"],
            lw=3.0,
            solid_capstyle="butt",
            zorder=10,
        )

    # Return handy anchor points in figure coords
    anchors = {
        "cu_mid": _transform_pts(np.array([[0.635, float(cs_top(0.635)) + 0.018]]), origin, angle_deg, sx, sy)[0],
        "fibre_bot": _transform_pts(np.array([[0.70, float(cs_bot(0.70)) + 0.03]]), origin, angle_deg, sx, sy)[0],
        "tip": _transform_pts(np.array([[1.0, 0.0]]), origin, angle_deg, sx, sy)[0],
        "pad": _transform_pts(np.array([[0.82, float(cs_bot(0.82))]]), origin, angle_deg, sx, sy)[0],
    }
    return anchors


def _generate_pulse_trace(n_pts=340, n_peaks=6, seed=0):
    """Synthesize a crisp periodic ECG-like pulse train matching the reference."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 1.0, n_pts)
    y = np.zeros_like(t)
    spacing = 1.0 / (n_peaks + 0.15)
    for k in range(n_peaks):
        c = 0.095 + k * spacing + rng.uniform(-0.009, 0.009)
        amp = rng.uniform(0.82, 1.06)
        # Small pre-peak wave
        y += 0.14 * amp * np.exp(-0.5 * ((t - (c - 0.032)) / 0.010) ** 2)
        # Brief pre-dip
        y -= 0.12 * amp * np.exp(-0.5 * ((t - (c - 0.011)) / 0.004) ** 2)
        # Sharp tall primary spike
        y += 1.00 * amp * np.exp(-0.5 * ((t - c) / 0.0046) ** 2)
        # Sharp negative undershoot
        y -= 0.28 * amp * np.exp(-0.5 * ((t - (c + 0.010)) / 0.0048) ** 2)
        # Gentle secondary positive wave
        y += 0.21 * amp * np.exp(-0.5 * ((t - (c + 0.040)) / 0.014) ** 2)
    # Realistic baseline ripple / fine noise
    y += 0.035 * np.sin(2.0 * np.pi * t * 37.0 + seed)
    y += rng.normal(0.0, 0.045, size=n_pts)
    return t, y


def _draw_waveform_pair(
    ax,
    x0,
    width,
    y_bot_base,
    y_top_base,
    amp_scale,
    label_top,
    label_bot,
    color_top,
    color_bot,
    seed_top,
    seed_bot,
    text_color,
    show_scale_bar=True,
):
    t1, y1 = _generate_pulse_trace(n_pts=340, n_peaks=6, seed=seed_top)
    t2, y2 = _generate_pulse_trace(n_pts=340, n_peaks=6, seed=seed_bot)

    xt = x0 + t1 * width
    ax.plot(xt, y_top_base + y1 * amp_scale, color=color_top, lw=0.95, solid_joinstyle="round", zorder=8)
    ax.plot(xt, y_bot_base + y2 * amp_scale, color=color_bot, lw=0.95, solid_joinstyle="round", zorder=8)

    ax.text(
        x0 + width * 0.50,
        y_top_base + amp_scale * 1.18,
        label_top,
        fontsize=10.2,
        color=text_color,
        ha="center",
        va="bottom",
        zorder=10,
    )
    ax.text(
        x0 + width * 0.50,
        y_bot_base + amp_scale * 1.18,
        label_bot,
        fontsize=10.2,
        color=text_color,
        ha="center",
        va="bottom",
        zorder=10,
    )

    if show_scale_bar:
        # L-shaped scale bar at bottom-right of lower waveform
        sx1 = x0 + width + 0.004
        sx0 = sx1 - 0.030
        sy0 = y_bot_base - amp_scale * 0.42
        sy1 = sy0 + amp_scale * 1.15
        ax.plot([sx0, sx1, sx1], [sy1 * 0 + sy0, sy0, sy1], color="#111111", lw=1.9, solid_capstyle="butt", zorder=11)


def _draw_water_droplet(ax, cx, cy, size, ar_fig, colors):
    """Smooth teardrop with crisp pointed top and inner glossy reflection."""
    theta = np.linspace(0.0, 2.0 * np.pi, 180)
    # Sharper teardrop top (sin = +1 -> x = 0), smooth rounded bottom
    x_loc = 0.44 * np.cos(theta) * (1.0 - 0.56 * np.sin(theta)) * (1.0 + 0.08 * np.cos(theta) ** 2)
    y_loc = 0.68 * np.sin(theta) - 0.08 * (np.sin(theta) ** 2)
    y_loc = y_loc - 0.02
    sx = size / ar_fig
    sy = size
    pts = np.column_stack([cx + x_loc * sx, cy + y_loc * sy])
    drop = mpatches.Polygon(
        pts,
        closed=True,
        facecolor=colors["drop_blue"],
        edgecolor="none",
        zorder=7,
    )
    ax.add_patch(drop)

    # Glossy crescent highlight on lower-right side
    th_h = np.linspace(-1.42, -0.10, 44)
    xo = 0.34 * np.cos(th_h) * (1.0 - 0.36 * np.sin(th_h)) + 0.04
    yo = 0.48 * np.sin(th_h) - 0.07
    xi = 0.21 * np.cos(th_h[::-1]) * (1.0 - 0.30 * np.sin(th_h[::-1])) + 0.03
    yi = 0.34 * np.sin(th_h[::-1]) - 0.06
    hi_pts = np.vstack([
        np.column_stack([cx + xo * sx, cy + yo * sy]),
        np.column_stack([cx + xi * sx, cy + yi * sy]),
    ])
    hi = mpatches.Polygon(
        hi_pts,
        closed=True,
        facecolor=colors["drop_light"],
        edgecolor="none",
        alpha=0.90,
        zorder=8,
    )
    ax.add_patch(hi)


def _clip_disk_above_y(cx, cy, r, y_min, ar_fig, n=220):
    """Return polygon vertices of a circle mathematically clipped to y >= y_min."""
    sx = 1.0 / ar_fig
    dy = y_min - cy
    if dy <= -r:
        th = np.linspace(0.0, 2.0 * np.pi, n)
        return np.column_stack([cx + r * np.cos(th) * sx, cy + r * np.sin(th)])
    if dy >= r:
        return None
    a_start = np.arcsin(np.clip(dy / r, -1.0, 1.0))
    a_end = np.pi - a_start
    th = np.linspace(a_start, a_end, n)
    return np.column_stack([cx + r * np.cos(th) * sx, cy + r * np.sin(th)])


def _draw_roller(ax, cx, cy, r_outer, r_inner, y_clip_min, ar_fig, colors):
    """Draw the dry-friction cylindrical roller clipped cleanly above y_clip_min."""
    sx = 1.0 / ar_fig

    # Outer rim shadow slightly wider for subtle 3D wheel feel
    rim_pts = _clip_disk_above_y(cx, cy, r_outer * 1.035, y_clip_min, ar_fig)
    if rim_pts is not None:
        ax.add_patch(mpatches.Polygon(rim_pts, closed=True, facecolor=colors["roller_rim"], edgecolor="none", zorder=3))

    # Outer ring body
    outer_pts = _clip_disk_above_y(cx, cy, r_outer, y_clip_min, ar_fig)
    if outer_pts is not None:
        ax.add_patch(mpatches.Polygon(outer_pts, closed=True, facecolor=colors["roller_outer"], edgecolor="#AEAEAE", lw=0.6, zorder=4))

    # Inner lighter face
    inner_pts = _clip_disk_above_y(cx, cy, r_inner, y_clip_min, ar_fig)
    if inner_pts is not None:
        ax.add_patch(mpatches.Polygon(inner_pts, closed=True, facecolor=colors["roller_inner"], edgecolor="#B6B6B6", lw=0.5, zorder=5))

    # Curved clockwise rotation arrow inside upper half of wheel
    r_arr = r_inner * 0.72
    ang = np.linspace(np.deg2rad(154), np.deg2rad(38), 60)
    ax_x = cx + r_arr * np.cos(ang) * sx
    ax_y = cy + r_arr * np.sin(ang)
    keep = ax_y >= y_clip_min + 0.001
    ax.plot(ax_x[keep], ax_y[keep], color=colors["roller_arrow"], lw=2.4, solid_capstyle="butt", zorder=7)

    # Arrowhead at the clockwise end
    tip_ang = np.deg2rad(25)
    base_ang = np.deg2rad(45)
    head_pts = np.array([
        [cx + r_arr * np.cos(tip_ang) * sx, cy + r_arr * np.sin(tip_ang)],
        [cx + (r_arr + 0.015) * np.cos(base_ang) * sx, cy + (r_arr + 0.015) * np.sin(base_ang)],
        [cx + (r_arr - 0.015) * np.cos(base_ang) * sx, cy + (r_arr - 0.015) * np.sin(base_ang)],
    ])
    ax.add_patch(mpatches.Polygon(head_pts, closed=True, facecolor=colors["roller_arrow"], edgecolor="none", zorder=8))


def _style_log_plot(ax, x_max, x_ticks, x_labels, x_title, text_color):
    ax.set_facecolor("none")
    ax.set_yscale("log")
    ax.set_xlim(0.0, x_max)
    ax.set_ylim(1.0, 100.0)

    ax.set_yticks([1.0, 10.0, 100.0])
    ax.set_yticklabels([r"$10^{0}$", r"$10^{1}$", r"$10^{2}$"], fontsize=10.2, color=text_color)
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.set_xticks(x_ticks)
    if x_labels is not None:
        ax.set_xticklabels(x_labels, fontsize=10.2, color=text_color)
    else:
        ax.tick_params(axis="x", labelsize=10.2, colors=text_color)

    ax.tick_params(axis="y", which="major", length=4.0, width=0.9, color=text_color, pad=3.5)
    ax.tick_params(axis="y", which="minor", length=2.3, width=0.68, color=text_color)
    ax.tick_params(axis="x", which="major", length=3.8, width=0.9, color=text_color, pad=4.0)

    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(text_color)
        ax.spines[sp].set_linewidth(0.9)

    ax.set_ylabel(r"1 kHz 阻抗 $Z$ ($\mathrm{k\Omega}$)", fontsize=10.4, color=text_color, labelpad=4.0)
    ax.set_xlabel(x_title, fontsize=10.9, color=text_color, labelpad=5.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    tc = colors["text_dark"]

    # Match reference image aspect ratio 1295 / 1202 = 1.0774
    fig_w, fig_h = 8.633, 8.013
    ar_fig = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-figure canvas axes (preserves exact outer white frame and AR with bbox_inches="tight")
    ax_c = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_c.set_xlim(0.0, 1.0)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_xticks([])
    ax_c.set_yticks([])

    # Outer white anchor rectangle so tight bbox keeps exact AR=1.0774
    ax_c.add_patch(
        mpatches.Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            facecolor="#FFFFFF",
            edgecolor="#FFFFFF",
            linewidth=0.01,
            zorder=0,
        )
    )

    # Soft light-blue-gray main panel card matching reference bbox
    ax_c.add_patch(
        mpatches.Rectangle(
            (0.0417, 0.0458),
            0.9158,
            0.9093,
            facecolor=colors["bg_panel"],
            edgecolor="none",
            zorder=1,
        )
    )

    # Top-level panel tag & title
    ax_c.text(0.056, 0.919, "f", fontsize=19.5, fontweight="bold", color=tc, ha="left", va="center", zorder=10)
    ax_c.text(0.089, 0.919, "裸露纤维电极", fontsize=14.8, color=tc, ha="left", va="center", zorder=10)

    # 2x2 subpanel titles
    ax_c.text(0.068, 0.867, "(i)   常态佩戴", fontsize=12.2, color=tc, ha="left", va="center", zorder=10)
    ax_c.text(0.530, 0.867, "(ii)  按压点击", fontsize=12.2, color=tc, ha="left", va="center", zorder=10)
    ax_c.text(0.054, 0.435, "(iii) 干态摩擦", fontsize=12.2, color=tc, ha="left", va="center", zorder=10)
    ax_c.text(0.530, 0.435, "(iv)  静置湿态条件", fontsize=12.2, color=tc, ha="left", va="center", zorder=10)

    # =========================================================================
    # (i) Ambient wear: illustration + waveforms + impedance plot
    # =========================================================================
    a1 = _draw_finger(
        ax_c,
        origin=(0.120, 0.742),
        angle_deg=26.0,
        size=0.148,
        ar_fig=ar_fig,
        colors=colors,
    )
    # Callout: copper tape (left-above tape)
    ax_c.text(0.166, 0.826, "铜箔胶带", fontsize=11.0, color=colors["cu_orange"], ha="right", va="center", zorder=12)
    ax_c.plot([0.172, a1["cu_mid"][0] - 0.004], [0.822, a1["cu_mid"][1] + 0.001], color="#222222", lw=0.9, zorder=11)

    # Callout: sensing fibres (below-right of wrapped region, clean short leader)
    ax_c.text(0.246, 0.718, "传感纤维", fontsize=11.0, color=colors["fibre_label"], ha="center", va="center", zorder=12)
    ax_c.plot([0.240, a1["fibre_bot"][0] + 0.004], [0.731, a1["fibre_bot"][1] + 0.010], color="#222222", lw=0.9, zorder=11)

    _draw_waveform_pair(
        ax_c,
        x0=0.324,
        width=0.126,
        y_bot_base=0.722,
        y_top_base=0.793,
        amp_scale=0.032,
        label_top="0 h",
        label_bot="6 h",
        color_top=colors["wave_blue"],
        color_bot=colors["wave_blue"],
        seed_top=11,
        seed_bot=22,
        text_color=tc,
        show_scale_bar=True,
    )

    ax_i = fig.add_axes([0.1243, 0.5815, 0.3321, 0.1207])
    x_i = np.linspace(0.0, 6.0, 13)
    y_i = np.array([27.5, 25.8, 25.2, 26.2, 24.4, 24.9, 24.1, 25.0, 25.8, 25.2, 24.8, 24.5, 22.8])
    ax_i.plot(x_i, y_i, color=colors["line_gray"], lw=1.45, marker="o", ms=5.0, mec=colors["line_gray"], mfc=colors["line_gray"], clip_on=False, zorder=5)
    _style_log_plot(ax_i, 6.0, [0, 1, 2, 3, 4, 5, 6], None, "时间 (h)", tc)

    # =========================================================================
    # (ii) Clicking: illustration + burst rays + waveforms + impedance plot
    # =========================================================================
    a2 = _draw_finger(
        ax_c,
        origin=(0.625, 0.822),
        angle_deg=-42.0,
        size=0.146,
        ar_fig=ar_fig,
        colors=colors,
    )
    ax_c.text(0.606, 0.748, r"$F_{\mathrm{N}} \approx 1.5\ \mathrm{N}$", fontsize=10.8, color=tc, ha="center", va="center", zorder=12)

    # 5 bold black clicking burst rays symmetrically radiating around fingertip
    ray_cx, ray_cy = a2["tip"][0] - 0.011, a2["tip"][1] + 0.004
    for ang_deg, r0, r1 in [
        (-136, 0.025, 0.050),
        (-98, 0.026, 0.052),
        (-60, 0.026, 0.052),
        (-22, 0.025, 0.050),
        (16, 0.028, 0.054),
    ]:
        rad = np.deg2rad(ang_deg)
        dx, dy = np.cos(rad) / ar_fig, np.sin(rad)
        ax_c.plot(
            [ray_cx + r0 * dx, ray_cx + r1 * dx],
            [ray_cy + r0 * dy, ray_cy + r1 * dy],
            color="#111111",
            lw=3.5,
            solid_capstyle="butt",
            zorder=9,
        )

    _draw_waveform_pair(
        ax_c,
        x0=0.793,
        width=0.132,
        y_bot_base=0.722,
        y_top_base=0.793,
        amp_scale=0.032,
        label_top="0 次",
        label_bot="6,000 次",
        color_top=colors["wave_blue"],
        color_bot=colors["wave_blue"],
        seed_top=33,
        seed_bot=44,
        text_color=tc,
        show_scale_bar=True,
    )

    ax_ii = fig.add_axes([0.6008, 0.5807, 0.3320, 0.1206])
    x_ii = np.linspace(0.0, 6000.0, 13)
    y_ii = np.array([16.2, 18.2, 18.5, 17.8, 16.5, 16.2, 17.6, 17.9, 18.3, 18.0, 17.4, 18.6, 18.0])
    ax_ii.plot(x_ii, y_ii, color=colors["line_gray"], lw=1.45, marker="o", ms=5.0, mec=colors["line_gray"], mfc=colors["line_gray"], clip_on=False, zorder=5)
    _style_log_plot(ax_ii, 6000.0, [0, 2000, 4000, 6000], ["0", "2,000", "4,000", "6,000"], "按压次数", tc)

    # =========================================================================
    # (iii) Dry friction: finger + normal force arrow + rotating roller
    # =========================================================================
    _draw_roller(
        ax_c,
        cx=0.211,
        cy=0.278,
        r_outer=0.056,
        r_inner=0.039,
        y_clip_min=0.2687,
        ar_fig=ar_fig,
        colors=colors,
    )
    _draw_finger(
        ax_c,
        origin=(0.128, 0.402),
        angle_deg=-26.0,
        size=0.146,
        ar_fig=ar_fig,
        colors=colors,
    )
    # Normal force label + downward arrow
    ax_c.text(0.144, 0.340, r"$F_{\mathrm{N}} \approx 3\ \mathrm{N}$", fontsize=10.8, color=tc, ha="center", va="center", zorder=12)
    ax_c.annotate(
        "",
        xy=(0.184, 0.342),
        xytext=(0.184, 0.398),
        arrowprops=dict(arrowstyle="-|>", color="#454E5A", lw=2.0, mutation_scale=11.5),
        zorder=12,
    )

    _draw_waveform_pair(
        ax_c,
        x0=0.329,
        width=0.108,
        y_bot_base=0.289,
        y_top_base=0.361,
        amp_scale=0.032,
        label_top="0 m",
        label_bot="25 m",
        color_top=colors["wave_blue"],
        color_bot=colors["wave_blue"],
        seed_top=55,
        seed_bot=66,
        text_color=tc,
        show_scale_bar=True,
    )

    ax_iii = fig.add_axes([0.1243, 0.1489, 0.3321, 0.1198])
    x_iii = np.linspace(0.0, 25.0, 11)
    y_iii = np.array([19.5, 19.8, 20.6, 21.0, 21.8, 22.1, 22.8, 24.0, 24.8, 25.2, 24.8])
    ax_iii.plot(x_iii, y_iii, color=colors["line_gray"], lw=1.45, marker="o", ms=5.0, mec=colors["line_gray"], mfc=colors["line_gray"], clip_on=False, zorder=5)
    ax_iii.text(12.5, 3.3, r"摩擦速度 $\approx\ 4\ \mathrm{cm\ s^{-1}}$", fontsize=10.8, color=tc, ha="center", va="center", zorder=6)
    _style_log_plot(ax_iii, 25.0, [0, 5, 10, 15, 20, 25], None, "摩擦距离 (m)", tc)

    # =========================================================================
    # (iv) Unperturbed wet conditions: finger + water droplet + dual waveforms
    # =========================================================================
    _draw_finger(
        ax_c,
        origin=(0.590, 0.304),
        angle_deg=50.0,
        size=0.138,
        ar_fig=ar_fig,
        colors=colors,
    )
    _draw_water_droplet(ax_c, cx=0.718, cy=0.319, size=0.060, ar_fig=ar_fig, colors=colors)

    _draw_waveform_pair(
        ax_c,
        x0=0.793,
        width=0.128,
        y_bot_base=0.289,
        y_top_base=0.361,
        amp_scale=0.032,
        label_top="90% 相对湿度",
        label_bot="水中",
        color_top=colors["wave_blue"],
        color_bot=colors["wave_red"],
        seed_top=77,
        seed_bot=88,
        text_color=tc,
        show_scale_bar=True,
    )

    ax_iv = fig.add_axes([0.5992, 0.1481, 0.3321, 0.1206])
    x_iv = np.array([0, 5, 10, 15, 20, 25, 30], dtype=float)
    y_water = np.array([15.6, 16.0, 16.9, 16.5, 16.2, 16.4, 15.8])
    y_rh = np.array([13.8, 14.0, 12.8, 12.4, 12.2, 11.4, 12.0])

    ax_iv.plot(
        x_iv,
        y_water,
        color=colors["line_red"],
        lw=1.45,
        marker="o",
        ms=5.2,
        mfc="none",
        mec=colors["line_red"],
        mew=1.35,
        clip_on=False,
        label="水中",
        zorder=6,
    )
    ax_iv.plot(
        x_iv,
        y_rh,
        color=colors["line_blue"],
        lw=1.45,
        marker="^",
        ms=5.5,
        mfc="none",
        mec=colors["line_blue"],
        mew=1.35,
        clip_on=False,
        label="90% 相对湿度",
        zorder=5,
    )
    ax_iv.legend(
        loc="lower center",
        bbox_to_anchor=(0.50, 0.11),
        ncol=2,
        frameon=False,
        fontsize=10.2,
        handlelength=1.8,
        handletextpad=0.5,
        columnspacing=1.6,
    )
    _style_log_plot(ax_iv, 30.0, [0, 5, 10, 15, 20, 25, 30], None, "时间 (min)", tc)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
