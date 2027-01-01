# -*- coding: utf-8 -*-
"""d00603: 3D激光腔波动曲面与瞬态光谱热图 (1:1 pure-code Matplotlib replication)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.colors import LinearSegmentedColormap, LightSource
from matplotlib.patches import Circle, FancyArrowPatch, Polygon
import numpy as np
from mpl_toolkits.mplot3d import proj3d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


class _Arrow3D(FancyArrowPatch):
    """Draw a crisp vector arrow in 3D axes coordinates."""

    def __init__(self, xs, ys, zs, *args, **kwargs):
        super().__init__((0, 0), (0, 0), *args, **kwargs)
        self._verts3d = (xs, ys, zs)

    def do_3d_projection(self, renderer=None):
        xs3d, ys3d, zs3d = self._verts3d
        xs, ys, zs = proj3d.proj_transform(xs3d, ys3d, zs3d, self.axes.M)
        self.set_positions((xs[0], ys[0]), (xs[1], ys[1]))
        return float(np.min(zs))


def _resolve_colors():
    """Return original reference colors, or theme-overridden palette/cmaps."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        # Discrete ramps derived from active palette
        c_pink = pal[0]
        c_mid = pal[2] if len(pal) > 2 else pal[0]
        c_blue = pal[1]
        c_accent = pal[3] if len(pal) > 3 else pal[1]
        spec_cmap = LinearSegmentedColormap.from_list("pal_spec", [c_pink, c_mid, c_blue], N=256)
        spec_colors = [mcolors.to_hex(spec_cmap(t)) for t in np.linspace(0.0, 1.0, 6)]
        ring_slow_edge = c_pink
        ring_slow_fill = mcolors.to_rgba(c_pink, 0.22)
        ring_slow_wave = c_accent
        ring_fast_edge = c_blue
        ring_fast_fill = mcolors.to_rgba(c_blue, 0.24)
        ring_fast_wave = c_accent
        ladder_center = c_blue
        ladder_outer = mcolors.to_hex(
            LinearSegmentedColormap.from_list("lad", [c_blue, "#FFFFFF"])(0.75)
        )
        ladder_cmap = LinearSegmentedColormap.from_list("lad_c", [c_blue, c_mid, "#EAF2F8"])
        am_color = c_pink
        fm_color = c_blue
    else:
        spec_colors = ["#C462A3", "#AB55A0", "#8D4AA3", "#6B5BB8", "#4380CC", "#2586D0"]
        ring_slow_edge = "#CFA2C2"
        ring_slow_fill = (0.94, 0.84, 0.91, 0.45)
        ring_slow_wave = "#D43B87"
        ring_fast_edge = "#1A6BB5"
        ring_fast_fill = (0.60, 0.80, 0.95, 0.35)
        ring_fast_wave = "#D93B3B"
        ladder_center = "#0B587A"
        ladder_outer = "#E4F2FA"
        ladder_cmap = LinearSegmentedColormap.from_list(
            "lad_orig", ["#0B587A", "#2C82B0", "#8DC6E6", "#E2F2FA"]
        )
        am_color = "#B755A1"
        fm_color = "#327BC1"

    if has_cmap:
        ov = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        cmap_slow_heat = ov
        cmap_fast_heat = ov
        cmap_slow_surf = ov
        cmap_fast_surf = ov
    else:
        # Original Nature Photonics magenta-white & navy-cyan-white colormaps
        cmap_slow_heat = LinearSegmentedColormap.from_list(
            "slow_heat",
            [
                (0.00, "#5E0E58"),
                (0.20, "#751F6C"),
                (0.45, "#9A5993"),
                (0.68, "#C69FC1"),
                (0.86, "#EAE0E9"),
                (1.00, "#FFFFFF"),
            ],
            N=256,
        )
        cmap_fast_heat = LinearSegmentedColormap.from_list(
            "fast_heat",
            [
                (0.00, "#02087C"),
                (0.22, "#0636AF"),
                (0.46, "#0B7EE0"),
                (0.70, "#10C7F7"),
                (0.87, "#5CF2FF"),
                (1.00, "#FFFFFF"),
            ],
            N=256,
        )
        cmap_slow_surf = LinearSegmentedColormap.from_list(
            "slow_surf",
            [
                (0.00, "#FDF8FC"),
                (0.20, "#F0D1E6"),
                (0.42, "#DC9EC9"),
                (0.64, "#B55D9E"),
                (0.84, "#771E62"),
                (1.00, "#3D0531"),
            ],
            N=256,
        )
        cmap_fast_surf = LinearSegmentedColormap.from_list(
            "fast_surf",
            [
                (0.00, "#F0F8FF"),
                (0.20, "#B4D6F7"),
                (0.42, "#6BA7E8"),
                (0.64, "#2B6BCE"),
                (0.84, "#0A32B2"),
                (1.00, "#010A9E"),
            ],
            N=256,
        )

    return dict(
        spec_colors=spec_colors,
        ring_slow_edge=ring_slow_edge,
        ring_slow_fill=ring_slow_fill,
        ring_slow_wave=ring_slow_wave,
        ring_fast_edge=ring_fast_edge,
        ring_fast_fill=ring_fast_fill,
        ring_fast_wave=ring_fast_wave,
        ladder_center=ladder_center,
        ladder_outer=ladder_outer,
        ladder_cmap=ladder_cmap,
        am_color=am_color,
        fm_color=fm_color,
        cmap_slow_heat=cmap_slow_heat,
        cmap_fast_heat=cmap_fast_heat,
        cmap_slow_surf=cmap_slow_surf,
        cmap_fast_surf=cmap_fast_surf,
    )


def _draw_panel_a(ax, colors):
    """Isometric stack of spectra morphing from AM (narrow pink) to FM (broad blue)."""
    ax.set_xlim(-0.02, 1.04)
    ax.set_ylim(-0.02, 1.02)
    ax.axis("off")

    spec_colors = colors["spec_colors"]
    am_col = colors["am_color"]
    fm_col = colors["fm_color"]

    # Projection basis: u = frequency (-1..1), v = T1 axis (0=pink back, 1=blue front)
    origin_x, origin_y = 0.34, 0.615
    ux, uy = 0.150, 0.132
    vx, vy = 0.425, -0.305
    zy = 0.205

    u_grid = np.linspace(-1.05, 1.05, 420)
    n_slices = 6

    for idx in range(n_slices):
        t = idx / (n_slices - 1)
        v = t * 1.06
        col = spec_colors[idx]
        rgba_dark = mcolors.to_rgba(col, 0.90)
        rgba_fill = mcolors.to_rgba(col, 0.38 + 0.10 * t)

        # Smooth transition: narrow tall Gaussian -> broad flat-topped multi-peak spectrum
        w = 0.30 + 0.68 * (t ** 0.82)
        h = 0.90 - 0.56 * (t ** 0.62)
        power = 2.0 + 5.5 * t
        env = h * np.exp(-((np.abs(u_grid) / w) ** power) * 1.95)

        # Discrete mode modulation inside envelope (scalloped comb lobes)
        n_half = 3.2 + 0.6 * t
        mod_wave = 0.45 + 0.55 * (np.cos(np.pi * n_half * u_grid / w) ** 2)
        # Keep slight peak coherence for narrow pink slice
        if idx == 0:
            mod_wave = 0.55 + 0.45 * (np.cos(np.pi * 3.0 * u_grid / w) ** 2)
        z_curve = env * mod_wave
        # Clean cutoff at edges
        z_curve[np.abs(u_grid) > w * 1.15] = 0.0

        sx = origin_x + u_grid * ux + v * vx
        sy_base = origin_y + u_grid * uy + v * vy
        sy_top = sy_base + z_curve * zy

        # Subtle back baseline
        ax.plot(sx, sy_base, color=mcolors.to_rgba(col, 0.45), lw=0.75, zorder=2 + idx * 3)

        # Translucent filled area under curve
        poly_x = np.concatenate([sx, sx[::-1]])
        poly_y = np.concatenate([sy_base, sy_top[::-1]])
        ax.fill(poly_x, poly_y, facecolor=rgba_fill, edgecolor="none", zorder=2.2 + idx * 3)

        # Inner highlight layer near bottom
        ax.fill(
            np.concatenate([sx, sx[::-1]]),
            np.concatenate([sy_base, (sy_base + 0.35 * z_curve * zy)[::-1]]),
            facecolor=mcolors.to_rgba(col, 0.25),
            edgecolor="none",
            zorder=2.4 + idx * 3,
        )

        # Discrete comb stems under lobes
        n_stems = 7
        stem_u = np.linspace(-w * 0.88, w * 0.88, n_stems)
        for su in stem_u:
            s_env = h * np.exp(-((abs(su) / w) ** power) * 1.95)
            if s_env < 0.035:
                continue
            bx = origin_x + su * ux + v * vx
            by = origin_y + su * uy + v * vy
            ty = by + s_env * zy * (0.94 if idx == 0 else 0.96)
            ax.plot([bx, bx], [by, ty], color="#2B2435", lw=0.82, alpha=0.82, zorder=2.7 + idx * 3)

        # Top contour stroke
        mask = z_curve > 0.008
        if np.any(mask):
            ax.plot(
                sx[mask],
                sy_top[mask],
                color=rgba_dark,
                lw=1.35 if idx in (0, 5) else 1.15,
                zorder=3.0 + idx * 3,
            )

    # Frequency arrow (left upper side, pointing up-right)
    p0_x, p0_y = origin_x - 1.18 * ux - 0.18 * vx, origin_y - 1.18 * uy - 0.18 * vy
    p1_x, p1_y = origin_x + 1.10 * ux - 0.18 * vx, origin_y + 1.10 * uy - 0.18 * vy
    ax.annotate(
        "",
        xy=(p1_x, p1_y),
        xytext=(p0_x, p0_y),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color="#683482", lw=1.35),
        zorder=25,
    )
    ax.text(
        (p0_x + p1_x) * 0.5 - 0.048,
        (p0_y + p1_y) * 0.5 + 0.048,
        "频率",
        fontsize=10.8,
        color="#181818",
        rotation=40,
        ha="center",
        va="center",
    )

    # T1 > T_rep pink arrow along back-right, pointing up-left
    r0_x, r0_y = origin_x + 1.24 * ux + 1.10 * vx, origin_y + 1.24 * uy + 1.10 * vy
    r1_x, r1_y = origin_x + 1.24 * ux - 0.02 * vx, origin_y + 1.24 * uy - 0.02 * vy
    pink_arrow_col = mcolors.to_hex(
        LinearSegmentedColormap.from_list("pa", [spec_colors[0], "#F0B9DA"])(0.50)
    )
    ax.annotate(
        "",
        xy=(r1_x, r1_y),
        xytext=(r0_x, r0_y),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=pink_arrow_col, lw=1.5),
        zorder=25,
    )
    ax.text(
        (r0_x + r1_x) * 0.5 + 0.048,
        (r0_y + r1_y) * 0.5 + 0.036,
        r"$T_1 > T_{\mathrm{rep}}$",
        fontsize=10.0,
        color="#181818",
        rotation=-36,
        ha="center",
        va="center",
    )

    # T1 << T_rep blue arrow along front-left, pointing down-right
    b0_x, b0_y = origin_x - 1.24 * ux - 0.02 * vx, origin_y - 1.24 * uy - 0.02 * vy
    b1_x, b1_y = origin_x - 1.24 * ux + 1.10 * vx, origin_y - 1.24 * uy + 1.10 * vy
    ax.annotate(
        "",
        xy=(b1_x, b1_y),
        xytext=(b0_x, b0_y),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=fm_col, lw=1.45),
        zorder=25,
    )
    ax.text(
        (b0_x + b1_x) * 0.5 - 0.045,
        (b0_y + b1_y) * 0.5 - 0.040,
        r"$T_1 \ll T_{\mathrm{rep}}$",
        fontsize=10.0,
        color="#181818",
        rotation=-36,
        ha="center",
        va="center",
    )

    # --- Top-left inset: I_AM(t) pulsed waveform ---
    ix0, iy0, iw, ih = 0.09, 0.84, 0.28, 0.115
    tt = np.linspace(0, 1, 500)
    pulses = np.zeros_like(tt)
    for center in [0.06, 0.29, 0.52, 0.75]:
        pulses += 0.85 * np.exp(-((tt - center) / 0.011) ** 2)
    pulses = np.clip(pulses, 0, 0.90)
    ax.fill_between(ix0 + tt * iw, iy0, iy0 + pulses * ih, color=mcolors.to_rgba(am_col, 0.28), zorder=26)
    ax.plot(ix0 + tt * iw, iy0 + pulses * ih, color=am_col, lw=1.35, zorder=27)
    # Inset axes arrows
    ax.annotate(
        "", xy=(ix0, iy0 + ih * 1.18), xytext=(ix0, iy0 - 0.004),
        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.24", color=am_col, lw=1.0), zorder=28
    )
    ax.annotate(
        "", xy=(ix0 + iw * 1.07, iy0), xytext=(ix0 - 0.005, iy0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.24", color=am_col, lw=1.0), zorder=28
    )
    ax.text(ix0 - 0.012, iy0 + ih * 0.52, r"$I_{\mathrm{AM}}(t)$", fontsize=9.8, color=am_col, ha="right", va="center")

    # Pink arrow from BW formula pointing left to I_AM(t)
    ax.annotate(
        "",
        xy=(0.40, 0.852),
        xytext=(0.51, 0.852),
        arrowprops=dict(arrowstyle="-|>,head_width=0.20,head_length=0.30", color=pink_arrow_col, lw=1.3),
        zorder=26,
    )
    ax.text(0.625, 0.854, r"$\mathrm{BW} \propto \sqrt[4]{M}$", fontsize=10.2, color="#181818", ha="center", va="center")

    # --- Bottom-right inset: I_FM(t) constant intensity with vertical gradient ---
    fx0, fy0, fw, fh = 0.725, 0.045, 0.255, 0.118
    # Lead-in blue arrow
    ax.annotate(
        "", xy=(fx0 - 0.008, fy0 + 0.004), xytext=(fx0 - 0.080, fy0 + 0.004),
        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.24", color=fm_col, lw=1.0), zorder=26
    )
    ax.text(fx0 - 0.018, fy0 + fh * 0.56, r"$I_{\mathrm{FM}}(t)$", fontsize=9.8, color=fm_col, ha="right", va="center", zorder=30)

    # Gradient rectangle for quasi-CW intensity
    nx_g, ny_g = 120, 40
    grad_img = np.zeros((ny_g, nx_g, 4))
    rgb_fm = mcolors.to_rgb(fm_col)
    for j in range(ny_g):
        frac = j / (ny_g - 1)  # 0 bottom -> 1 top
        grad_img[j, :, :3] = rgb_fm
        grad_img[j, :, 3] = 0.06 + 0.58 * (frac ** 1.4)
    ax.imshow(
        grad_img,
        extent=[fx0, fx0 + fw * 0.94, fy0, fy0 + fh * 0.88],
        origin="lower",
        aspect="auto",
        zorder=24,
    )
    # Slight ripple on top edge
    tf = np.linspace(0, 1, 200)
    ripple = 0.88 + 0.025 * np.sin(2 * np.pi * 12 * tf) * np.cos(2 * np.pi * 3 * tf)
    ax.plot(fx0 + tf * fw * 0.94, fy0 + ripple * fh, color=fm_col, lw=1.15, zorder=27)
    ax.plot([fx0, fx0], [fy0, fy0 + fh * 1.15], color=fm_col, lw=1.0, zorder=27)
    ax.annotate(
        "", xy=(fx0, fy0 + fh * 1.25), xytext=(fx0, fy0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.24", color=fm_col, lw=1.0), zorder=28
    )
    ax.annotate(
        "", xy=(fx0 + fw * 1.07, fy0), xytext=(fx0, fy0),
        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.24", color=fm_col, lw=1.0), zorder=28
    )


def _draw_panel_b_ladder(ax, colors):
    """Vertical 7-node coupled mode ladder with omega_0 and Omega labels."""
    ax.set_xlim(-0.23, 0.26)
    ax.set_ylim(-0.02, 1.03)
    ax.axis("off")

    n_nodes = 7
    ys = np.linspace(0.06, 0.90, n_nodes)
    center_idx = 3
    lad_cmap = colors["ladder_cmap"]

    # Dashed vertical line with upward arrow
    ax.plot([0.0, 0.0], [0.00, 0.96], ls="--", color=colors["ladder_center"], lw=1.45, zorder=1, clip_on=False)
    ax.annotate(
        "",
        xy=(0.0, 1.015),
        xytext=(0.0, 0.945),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.34", color=colors["ladder_center"], lw=1.45),
        zorder=2,
        annotation_clip=False,
    )

    # Nodes
    for i, y in enumerate(ys):
        dist = abs(i - center_idx) / 3.0
        face = lad_cmap(dist)
        edge = colors["ladder_center"] if i == center_idx else lad_cmap(min(dist * 0.52, 0.72))
        circ = Circle((0.0, y), radius=0.044, facecolor=face, edgecolor=edge, lw=1.35, zorder=4, clip_on=False)
        ax.add_patch(circ)

    # Curved coupling arcs on the left side
    for i in range(n_nodes - 1):
        y_lo = ys[i]
        y_hi = ys[i + 1]
        mid_dist = abs((i + 0.5) - center_idx) / 3.0
        arc_col = lad_cmap(min(mid_dist * 0.92, 0.85))
        if i >= center_idx:
            start, end, rad = (-0.046, y_lo + 0.006), (-0.046, y_hi - 0.006), -0.68
        else:
            start, end, rad = (-0.046, y_hi - 0.006), (-0.046, y_lo + 0.006), 0.68
        arc = FancyArrowPatch(
            start,
            end,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_width=2.8,head_length=3.6",
            color=arc_col,
            lw=1.35,
            zorder=3,
            clip_on=False,
        )
        ax.add_patch(arc)

    ax.text(0.085, ys[center_idx], r"$\omega_0$", fontsize=12.0, color="#111111", va="center", ha="left", clip_on=False)
    ax.text(0.085, (ys[-1] + ys[-2]) * 0.5, r"$\Omega$", fontsize=11.5, color="#111111", va="center", ha="left", clip_on=False)


def _simulate_spectra_heatmaps():
    """Synthesize physically realistic time-resolved comb spectra for slow & fast T1."""
    nt, nf = 140, 121
    t = np.linspace(0.0, 41.0, nt)
    df = np.linspace(-0.88, 0.88, nf)
    TT, FF = np.meshgrid(t, df)

    # --- (ii) Fast gain recovery (coherent FM comb buildup + crisp diamond lattice) ---
    # Bandwidth expands linearly up to t~10, then saturates near +/-0.55 THz
    bw_fast = 0.052 * t
    bw_fast = 0.56 * np.tanh(bw_fast / 0.56)
    bw_fast = np.maximum(bw_fast, 0.018)
    # Argument for Bessel-like interference inside cone
    phase_arg = 24.5 * bw_fast[None, :]
    norm_f = FF / (bw_fast[None, :] + 1e-6)
    # Smooth FM envelope peaking near horn edges +/-0.9
    inside_fast = np.exp(-np.maximum(np.abs(norm_f) - 0.90, 0.0) ** 2 / 0.018)
    # Diamond crossing interference ridges (coherent beating of counter-propagating modes)
    ray_a = np.cos(14.5 * (TT * 0.055 - np.abs(FF)) * 2.0 * np.pi / 1.8)
    ray_b = np.cos(14.5 * (TT * 0.055 + np.abs(FF)) * 2.0 * np.pi / 1.8)
    # Fade transient diamond fringes into steady horizontal FM stripes after t~12
    trans = np.exp(-TT / 9.5)
    horns = 0.34 * np.exp(-((np.abs(FF) - 0.52) / 0.095) ** 2) * (1.0 - np.exp(-TT / 5.5))
    stripes = 0.22 * (np.cos(2.0 * np.pi * FF / 0.165) ** 2) * (0.45 + 0.55 * (1.0 - trans))
    diamond = (0.30 + 0.30 * ray_a * ray_b) * trans
    # Bright core at t=0, df=0
    seed_fast = 3.2 * np.exp(-((TT / 1.4) ** 2 + (FF / 0.05) ** 2))
    # Combine into intensity scale [1, 7]
    fast_spec = 1.0 + inside_fast * (
        1.10 + 2.55 * (diamond + stripes + horns) + 0.65 * np.exp(-((np.abs(norm_f) - 0.86) / 0.14) ** 2)
    )
    fast_spec += 0.45 * inside_fast * np.cos(2.0 * np.pi * (FF * 8.5)) ** 2 * np.exp(-((TT - 8) / 28) ** 2)
    fast_spec += seed_fast * 1.15
    # Subtle outer halo
    fast_spec += 0.35 * np.exp(-np.maximum(np.abs(norm_f) - 1.0, 0.0) ** 2 / 0.04) * (1.0 - np.exp(-TT / 8.0))
    fast_spec = np.clip(fast_spec, 1.0, 7.0)

    # --- (i) Slow gain recovery (broader, fluctuating multi-mode interference plaid) ---
    bw_slow = 0.68 * np.tanh((0.068 * t) / 0.68)
    bw_slow = np.maximum(bw_slow, 0.022)
    norm_s = FF / (bw_slow[None, :] + 1e-6)
    inside_slow = np.exp(-np.maximum(np.abs(norm_s) - 0.96, 0.0) ** 2 / 0.020)

    rng = np.random.default_rng(603)
    # Build fluctuating interference from fewer, crisper drifting plane waves (plaid streaks)
    fluct = np.zeros_like(TT)
    for _ in range(14):
        kf = rng.uniform(5.0, 20.0)
        kt = rng.uniform(0.14, 0.56)
        sgn = rng.choice([-1.0, 1.0])
        ph = rng.uniform(0.0, 2.0 * np.pi)
        w = rng.uniform(0.28, 0.52)
        fluct += w * np.cos(kf * FF + sgn * kt * TT + ph)
    fluct = (fluct - fluct.min()) / (fluct.max() - fluct.min() + 1e-9)
    fluct = fluct ** 1.35

    # Add coherent opening cone for t < 11 like original (i)
    trans_s = np.exp(-TT / 8.5)
    cone_rays = (
        0.5
        + 0.5
        * np.cos(14.0 * (TT * 0.060 - np.abs(FF)) * 2.0 * np.pi / 1.8)
        * np.cos(14.0 * (TT * 0.060 + np.abs(FF)) * 2.0 * np.pi / 1.8)
    )
    # Crisp diagonal crisscrossing bright ridges in the steady regime
    ridges = (
        0.56 * np.exp(-((np.abs(FF) - 0.55) / 0.095) ** 2)
        + 0.44 * (np.cos(2.0 * np.pi * (FF * 6.5 + 0.024 * TT)) ** 4)
        + 0.42 * (np.cos(2.0 * np.pi * (FF * 5.2 - 0.032 * TT)) ** 4)
        + 0.24 * np.exp(-(FF / 0.16) ** 2)
    )
    seed_slow = 3.6 * np.exp(-((TT / 1.5) ** 2 + (FF / 0.055) ** 2))
    slow_spec = 1.0 + inside_slow * (
        0.48 + 3.45 * (0.50 * trans_s * cone_rays + 0.68 * (1.0 - 0.45 * trans_s) * fluct + 0.46 * ridges)
    )
    # Slight smooth modulation along time mimicking slow gain breathing
    slow_spec += 0.34 * inside_slow * np.sin(0.28 * TT + 2.0 * FF) * (1.0 - trans_s)
    slow_spec += seed_slow
    slow_spec = np.clip(slow_spec, 1.0, 7.0)

    return t, df, slow_spec, fast_spec


def _draw_panel_c_ring(ax, colors, mode="slow"):
    """Draw 3D translucent cavity ring schematic with fluctuation profile."""
    ax.set_xlim(-1.22, 1.22)
    ax.set_ylim(-0.62, 0.72)
    ax.axis("off")

    th = np.linspace(0, 2 * np.pi, 360)
    rx, ry = 1.05, 0.24
    base_y = -0.10
    ring_h = 0.28

    if mode == "slow":
        edge_c = colors["ring_slow_edge"]
        fill_c = colors["ring_slow_fill"]
        wave_c = colors["ring_slow_wave"]
        ring_h = 0.21

        # Smooth, low-profile undulating fluctuations around the top rim (not tall jagged spikes)
        spikes = (
            0.015
            + 0.095 * np.exp(-((th - 1.15) / 0.13) ** 2)
            + 0.060 * np.exp(-((th - 1.85) / 0.15) ** 2)
            + 0.115 * np.exp(-((th - 2.35) / 0.11) ** 2)
            + 0.055 * np.exp(-((th - 3.05) / 0.18) ** 2)
            + 0.080 * np.exp(-((th - 3.90) / 0.13) ** 2)
            + 0.110 * np.exp(-((th - 4.78) / 0.09) ** 2)
            + 0.075 * np.exp(-((th - 5.38) / 0.12) ** 2)
            + 0.014 * np.sin(6 * th + 0.4)
        )
        # Front-half bold crimson fluctuation wave
        front = (th >= np.pi) & (th <= 2 * np.pi)
        back = ~front

        x_ring = rx * np.cos(th)
        y_bot = base_y + ry * np.sin(th)
        y_top = base_y + ring_h + ry * np.sin(th) + spikes

        # Translucent cylinder body (gradient from solid bottom to pale top)
        xf = rx * np.cos(np.linspace(np.pi, 2 * np.pi, 180))
        yb = base_y + ry * np.sin(np.linspace(np.pi, 2 * np.pi, 180))
        yt_idx = np.linspace(np.pi, 2 * np.pi, 180)
        sp_f = np.interp(yt_idx, th, spikes)
        yt = base_y + ring_h + ry * np.sin(yt_idx) + sp_f

        poly_body = np.column_stack([np.concatenate([xf, xf[::-1]]), np.concatenate([yb, yt[::-1]])])
        ax.add_patch(Polygon(poly_body, facecolor=fill_c, edgecolor="none", zorder=2))
        # Back wall
        xb = rx * np.cos(np.linspace(0, np.pi, 180))
        ybb = base_y + ry * np.sin(np.linspace(0, np.pi, 180))
        sp_b = np.interp(np.linspace(0, np.pi, 180), th, spikes)
        ybt = base_y + ring_h + ry * np.sin(np.linspace(0, np.pi, 180)) + sp_b
        poly_back = np.column_stack([np.concatenate([xb, xb[::-1]]), np.concatenate([ybb, ybt[::-1]])])
        ax.add_patch(Polygon(poly_back, facecolor=mcolors.to_rgba(edge_c, 0.20), edgecolor="none", zorder=1))

        # Subtle mid-height reference ring
        ax.plot(x_ring[front], base_y + 0.56 * ring_h + ry * np.sin(th[front]), color=edge_c, lw=0.7, alpha=0.60, zorder=2.5)
        ax.plot(x_ring[back], base_y + 0.56 * ring_h + ry * np.sin(th[back]), color=edge_c, lw=0.6, alpha=0.38, zorder=1.5)

        # Back & front fluctuating rim
        ax.plot(x_ring[back], y_top[back], color=edge_c, lw=0.95, zorder=2)
        ax.plot(x_ring[front], y_top[front], color=edge_c, lw=1.15, zorder=4)
        # Bottom ellipse contour
        ax.plot(x_ring[front], y_bot[front], color=edge_c, lw=0.85, alpha=0.8, zorder=3)
        ax.plot(x_ring[back], y_bot[back], color=edge_c, lw=0.6, alpha=0.4, zorder=1)

        # Front crimson fluctuating trace wrapping smoothly across cavity
        wave_y = base_y + 0.60 * ring_h + ry * np.sin(th[front]) + 0.72 * (
            -0.06 * np.exp(-((th[front] - 4.58) / 0.16) ** 2)
            + 0.14 * np.exp(-((th[front] - 4.82) / 0.08) ** 2)
            - 0.05 * np.exp(-((th[front] - 5.10) / 0.12) ** 2)
            + 0.05 * np.exp(-((th[front] - 5.48) / 0.11) ** 2)
            + 0.03 * np.exp(-((th[front] - 4.10) / 0.14) ** 2)
        )
        ax.plot(x_ring[front], wave_y, color=wave_c, lw=1.55, zorder=5)
        ax.plot(x_ring[front], wave_y - 0.014, color=mcolors.to_rgba("#E8A4C8", 0.7), lw=0.9, zorder=4.5)

    else:
        edge_c = colors["ring_fast_edge"]
        fill_c = colors["ring_fast_fill"]
        wave_c = colors["ring_fast_wave"]

        # Smooth blue cylindrical cavity with one localized suppressed notch in front center
        th_f = np.linspace(np.pi, 2 * np.pi, 240)
        th_b = np.linspace(0, np.pi, 180)
        xf = rx * np.cos(th_f)
        xb = rx * np.cos(th_b)

        # Localized notch around 3*pi/2 (front center)
        notch = -0.22 * np.exp(-((th_f - 1.52 * np.pi) / 0.085) ** 2) + 0.045 * np.exp(
            -((th_f - 1.44 * np.pi) / 0.05) ** 2
        ) + 0.045 * np.exp(-((th_f - 1.60 * np.pi) / 0.05) ** 2)

        # Back wall with vertical gradient via thin strips
        for j in range(18):
            frac = j / 17.0
            y0_b = base_y + ry * np.sin(th_b) + frac * ring_h
            y1_b = base_y + ry * np.sin(th_b) + (frac + 1 / 17.0) * ring_h
            poly = np.column_stack([np.concatenate([xb, xb[::-1]]), np.concatenate([y0_b, y1_b[::-1]])])
            ax.add_patch(
                Polygon(
                    poly,
                    facecolor=mcolors.to_rgba(edge_c, 0.06 + 0.34 * (frac ** 1.3)),
                    edgecolor="none",
                    zorder=1,
                )
            )
        # Front wall gradient
        for j in range(18):
            frac = j / 17.0
            y0_f = base_y + ry * np.sin(th_f) + frac * ring_h
            y1_f = base_y + ry * np.sin(th_f) + (frac + 1 / 17.0) * ring_h
            poly = np.column_stack([np.concatenate([xf, xf[::-1]]), np.concatenate([y0_f, y1_f[::-1]])])
            ax.add_patch(
                Polygon(
                    poly,
                    facecolor=mcolors.to_rgba(edge_c, 0.03 + 0.24 * (frac ** 1.5)),
                    edgecolor="none",
                    zorder=2,
                )
            )

        # Side walls
        ax.plot([-rx, -rx], [base_y, base_y + ring_h], color=edge_c, lw=0.9, zorder=3)
        ax.plot([rx, rx], [base_y, base_y + ring_h], color=edge_c, lw=0.9, zorder=3)

        # Top smooth ellipse (back)
        ax.plot(xb, base_y + ring_h + ry * np.sin(th_b), color=edge_c, lw=1.25, zorder=3.5)
        # Front rim with sharp localized notch (clamped fluctuation)
        yf_rim = base_y + ring_h + ry * np.sin(th_f)
        ax.plot(xf, yf_rim + 0.35 * notch, color=edge_c, lw=1.55, zorder=4.2)
        # Red clamped trace along front rim
        ax.plot(xf, yf_rim + 0.42 * notch - 0.015, color=wave_c, lw=1.05, alpha=0.88, zorder=4.5)
        # Deeper inner blue curve echoing dip
        ax.plot(xf, yf_rim + 1.15 * notch - 0.035, color=edge_c, lw=2.3, zorder=4.0)

        # Two gray suppression arrows pointing at notch
        nx = rx * np.cos(1.52 * np.pi)
        ny_mid = base_y + ring_h + ry * np.sin(1.52 * np.pi)
        ax.annotate(
            "", xy=(nx, ny_mid + 0.03), xytext=(nx, ny_mid + 0.42),
            arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.26", color="#707070", lw=1.1),
            zorder=6,
        )
        ax.annotate(
            "", xy=(nx, ny_mid - 0.28), xytext=(nx, ny_mid - 0.56),
            arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.26", color="#707070", lw=1.1),
            zorder=6,
        )


def _draw_panel_c_surface(ax, cmap, mode="slow"):
    """Draw shaded 3D cavity fluctuation surface with clean floating arrows."""
    nx, ny = 96, 100
    x = np.linspace(-1.0, 1.0, nx)  # Cavity position (-L/T .. L/T)
    y = np.linspace(0.0, 1.0, ny)   # Physical time (0 back .. 1 front)
    X, Y = np.meshgrid(x, y)

    # Sharp initial pulse at (x=0, y=0)
    spike = 0.0148 * np.exp(-((X / 0.046) ** 2 + (Y / 0.036) ** 2))

    if mode == "slow":
        # Smooth, sweeping dispersive interference waves fanning cleanly from the spike
        r = np.sqrt(X ** 2 + (Y * 0.92 + 0.03) ** 2)
        envelope = np.exp(-0.55 * Y)
        cone = np.exp(-np.maximum(np.abs(X) - (0.16 + 0.98 * Y), 0.0) ** 2 / 0.09)
        wake = (
            0.0029 * np.cos(25.0 * r - 4.5 * Y) * cone * (0.48 + 0.52 * envelope)
            + 0.0014 * np.cos(17.0 * (X - 0.68 * Y)) * cone * (0.35 + 0.65 * Y)
            + 0.0014 * np.cos(17.0 * (X + 0.68 * Y)) * cone * (0.35 + 0.65 * Y)
        )
        # Smooth low-order undulating profile at the final-time boundary Y=1
        wake += 0.00085 * np.sin(13.5 * X + 0.6) * (0.25 + 0.75 * Y ** 1.3)
        Z = 0.9884 + spike * 0.92 + wake
    else:
        # Fast gain recovery: spike collapses rapidly into a calm flat plateau!
        decay = np.exp(-9.0 * Y)
        tiny_ripple = 0.0016 * np.cos(36.0 * X) * np.exp(-7.5 * Y) * np.exp(-(X ** 2) / 0.12)
        faint = 0.00024 * np.cos(22.0 * (X - 0.55 * Y)) * np.exp(-1.5 * Y)
        Z = 0.9888 + spike * 0.96 + tiny_ripple + faint + 0.0003 * decay * np.exp(-(X / 0.25) ** 2)

    Z = np.clip(Z, 0.980, 1.0008)
    norm = mcolors.Normalize(vmin=0.980, vmax=1.000)

    # Soft Lambertian shading over exact colormap
    ls = LightSource(azdeg=305, altdeg=40)
    rgb = ls.shade(Z, cmap=cmap, norm=norm, vert_exag=95, blend_mode="soft")

    # Map physical time Y (0=back, 1=front) to plot axis Yp = 1 - Y so azim=-122 matches
    # the exact Nature Photonics perspective (spike at back-top-left, black edge at front-right!)
    Yp = 1.0 - Y

    ax.plot_surface(
        X, Yp, Z,
        facecolors=rgb,
        rstride=1, cstride=1,
        shade=False,
        linewidth=0,
        antialiased=False,
        zorder=2,
    )

    # Bold black profile curve along final time edge (Y=1 -> Yp=0, front!)
    ax.plot(X[-1, :], Yp[-1, :], Z[-1, :] + 0.00018, color="#0C0C0C", lw=1.75, zorder=10)

    # Clean floating 3D axis arrows matching original layout
    z_floor = 0.9866
    # Cavity arrow along back edge (Yp=1.06, X=-1.08 -> +1.12)
    arr_cav = _Arrow3D(
        [-1.08, 1.14], [1.06, 1.06], [z_floor, z_floor],
        mutation_scale=11, lw=1.25, arrowstyle="-|>", color="#7A7A7A", zorder=12
    )
    ax.add_artist(arr_cav)
    # Time arrow along left edge (X=-1.08, Yp=1.06 -> -0.08)
    arr_time = _Arrow3D(
        [-1.08, -1.08], [1.06, -0.08], [z_floor, z_floor],
        mutation_scale=11, lw=1.25, arrowstyle="-|>", color="#7A7A7A", zorder=12
    )
    ax.add_artist(arr_time)

    # Text labels in 3D space matching original orientation (clear of the initial spike!)
    ax.text(-0.56, 1.28, z_floor + 0.0004, "腔位置", fontsize=10.5, color="#181818", ha="center", va="center", zorder=14)
    ax.text(-1.34, 0.45, z_floor, "时间", fontsize=10.5, color="#181818", ha="center", va="center", zorder=14)
    ax.text(-1.16, 1.07, z_floor + 0.0002, r"$-\frac{L}{T}$", fontsize=12.6, color="#111111", ha="right", va="center")
    ax.text(1.18, 1.06, z_floor + 0.0008, r"$\frac{L}{T}$", fontsize=12.6, color="#111111", ha="left", va="center")

    ax.set_xlim(-1.14, 1.14)
    ax.set_ylim(-0.08, 1.16)
    ax.set_zlim(0.9808, 1.0008)
    ax.view_init(elev=35, azim=-122)
    ax.set_box_aspect((1.05, 1.05, 0.66))
    ax.set_axis_off()
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 0))
    return norm


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio of reference image: 1598 / 1027 = 1.556
    fig = plt.figure(figsize=(11.2, 7.2), facecolor="#FFFFFF")

    # ---- Panel labels & titles (figure coords) ----
    fig.text(0.012, 0.962, "a", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.440, 0.962, "b", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.012, 0.415, "c", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="center")

    fig.text(0.755, 0.968, "时间分辨光谱", fontsize=12.2, color="#111111", ha="center", va="center")
    fig.text(0.606, 0.935, "+187 THz", fontsize=9.8, color="#111111", ha="left", va="center")
    fig.text(0.500, 0.415, "谐振腔波动抑制", fontsize=12.2, color="#111111", ha="center", va="center")

    # ---- Panel a: 3D stacked spectra + AM/FM insets ----
    ax_a = fig.add_axes([0.010, 0.455, 0.425, 0.505])
    _draw_panel_a(ax_a, colors)

    # ---- Panel b left: vertical coupled-mode ladder (full tall height matching heatmaps) ----
    ax_b_lad = fig.add_axes([0.422, 0.488, 0.130, 0.440])
    # Exact physical W/H ratio (~0.46) matches xlim/ylim span so circles stay true & box fills height
    ax_b_lad.set_aspect("equal", adjustable="box")
    _draw_panel_b_ladder(ax_b_lad, colors)

    # ---- Panel b right: time-resolved spectra heatmaps ----
    t, df, slow_spec, fast_spec = _simulate_spectra_heatmaps()

    # Heatmap (i): slow T1 = 10 ps
    ax_h1 = fig.add_axes([0.606, 0.720, 0.300, 0.198])
    im1 = ax_h1.imshow(
        slow_spec,
        extent=[t[0], t[-1], df[0], df[-1]],
        origin="lower",
        aspect="auto",
        cmap=colors["cmap_slow_heat"],
        vmin=1.0,
        vmax=7.0,
        interpolation="bilinear",
    )
    ax_h1.set_yticks([-0.5, 0.0, 0.5])
    ax_h1.set_yticklabels(["−0.5", "0", "0.5"], fontsize=9.2)
    ax_h1.set_xticks([0, 10, 20, 30, 40])
    ax_h1.set_xticklabels([])
    ax_h1.tick_params(direction="out", length=3.0, width=0.8, color="#222222")
    ax_h1.set_ylabel(r"$\Delta f$ (THz)", fontsize=10.2, labelpad=3)
    ax_h1.text(0.03, 0.90, r"(i) $T_1 = 10\ \mathrm{ps}$", transform=ax_h1.transAxes,
               fontsize=10.2, color="#FFFFFF", va="top", ha="left")
    for sp in ax_h1.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    cax_h1 = fig.add_axes([0.911, 0.720, 0.012, 0.198])
    cb1 = fig.colorbar(im1, cax=cax_h1, ticks=[1, 7])
    cb1.ax.tick_params(labelsize=9.0, length=0, pad=3)
    cb1.outline.set_linewidth(0.75)
    cb1.set_label("光谱强度", fontsize=10.0, rotation=270, labelpad=9, va="center")

    # Heatmap (ii): fast T1 = 0.2 ps
    ax_h2 = fig.add_axes([0.606, 0.502, 0.300, 0.198])
    im2 = ax_h2.imshow(
        fast_spec,
        extent=[t[0], t[-1], df[0], df[-1]],
        origin="lower",
        aspect="auto",
        cmap=colors["cmap_fast_heat"],
        vmin=1.0,
        vmax=7.0,
        interpolation="bilinear",
    )
    ax_h2.set_yticks([-0.5, 0.0, 0.5])
    ax_h2.set_yticklabels(["−0.5", "0", "0.5"], fontsize=9.2)
    ax_h2.set_xticks([0, 10, 20, 30, 40])
    ax_h2.set_xticklabels(["0", "10", "20", "30", "40"], fontsize=9.2)
    ax_h2.tick_params(direction="out", length=3.0, width=0.8, color="#222222")
    ax_h2.set_ylabel(r"$\Delta f$ (THz)", fontsize=10.2, labelpad=3)
    ax_h2.set_xlabel(r"时间 ($1/M$)", fontsize=10.2, labelpad=4)
    ax_h2.text(0.03, 0.90, r"(ii) $T_1 = 0.2\ \mathrm{ps}$", transform=ax_h2.transAxes,
               fontsize=10.2, color="#FFFFFF", va="top", ha="left")
    for sp in ax_h2.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    cax_h2 = fig.add_axes([0.911, 0.502, 0.012, 0.198])
    cb2 = fig.colorbar(im2, cax=cax_h2, ticks=[1, 7])
    cb2.ax.tick_params(labelsize=9.0, length=0, pad=3)
    cb2.outline.set_linewidth(0.75)
    cb2.set_label("光谱强度", fontsize=10.0, rotation=270, labelpad=9, va="center")

    # ---- Panel c(i): slow gain recovery ----
    fig.text(0.014, 0.376, "(i)", fontsize=11.0, color="#111111", ha="left", va="center")
    ax_ring1 = fig.add_axes([0.006, 0.242, 0.184, 0.145])
    _draw_panel_c_ring(ax_ring1, colors, mode="slow")
    fig.text(0.095, 0.148, r"$T_1 > \dfrac{T_{\mathrm{rep}}}{n_{\mathrm{max}}}$",
             fontsize=11.2, color="#111111", ha="center", va="center")

    ax_s1 = fig.add_axes([0.122, 0.018, 0.314, 0.398], projection="3d")
    norm_s1 = _draw_panel_c_surface(ax_s1, colors["cmap_slow_surf"], mode="slow")
    cax_s1 = fig.add_axes([0.440, 0.068, 0.011, 0.285])
    sm1 = plt.cm.ScalarMappable(cmap=colors["cmap_slow_surf"], norm=norm_s1)
    sm1.set_array([])
    cbs1 = fig.colorbar(sm1, cax=cax_s1, ticks=[0.98, 1.00])
    cbs1.ax.set_yticklabels(["0.98", "1.00"], fontsize=9.2)
    cbs1.ax.tick_params(length=0, pad=3)
    cbs1.outline.set_linewidth(0.65)
    cbs1.set_label("强度 (a.u.)", fontsize=10.2, rotation=270, labelpad=14, va="center")
    fig.text(0.292, 0.020, "慢增益恢复", fontsize=11.0, color="#111111", ha="center", va="center")

    # ---- Panel c(ii): fast gain recovery ----
    fig.text(0.498, 0.376, "(ii)", fontsize=11.0, color="#111111", ha="left", va="center")
    ax_ring2 = fig.add_axes([0.494, 0.242, 0.184, 0.145])
    _draw_panel_c_ring(ax_ring2, colors, mode="fast")
    fig.text(0.585, 0.148, r"$T_1 < \dfrac{T_{\mathrm{rep}}}{n_{\mathrm{max}}}$",
             fontsize=11.2, color="#111111", ha="center", va="center")

    ax_s2 = fig.add_axes([0.612, 0.018, 0.314, 0.398], projection="3d")
    norm_s2 = _draw_panel_c_surface(ax_s2, colors["cmap_fast_surf"], mode="fast")
    cax_s2 = fig.add_axes([0.930, 0.068, 0.011, 0.285])
    sm2 = plt.cm.ScalarMappable(cmap=colors["cmap_fast_surf"], norm=norm_s2)
    sm2.set_array([])
    cbs2 = fig.colorbar(sm2, cax=cax_s2, ticks=[0.98, 1.00])
    cbs2.ax.set_yticklabels(["0.98", "1.00"], fontsize=9.2)
    cbs2.ax.tick_params(length=0, pad=3)
    cbs2.outline.set_linewidth(0.65)
    cbs2.set_label("强度 (a.u.)", fontsize=10.2, rotation=270, labelpad=14, va="center")
    fig.text(0.785, 0.020, "快增益恢复", fontsize=11.0, color="#111111", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
