# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference-matched default palette
    colors = {
        "cyan": "#4DC3DC",
        "blue": "#436AE6",
        "crimson": "#A6202E",
        "orange": "#F2733A",
        "purple": "#A762BA",
        "steel": "#7C9EC7",
        "gray_trace": "#787878",
    }
    phase_cmap = None

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        colors = {
            "cyan": pal[0],
            "blue": pal[1],
            "crimson": pal[2],
            "orange": pal[3],
            "purple": pal[4],
            "steel": pal[5],
            "gray_trace": "#787878",
        }
        phase_cmap = LinearSegmentedColormap.from_list("recolor_phase", pal[: min(len(pal), 6)])
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        phase_cmap = cm
        colors = {
            "cyan": cm(0.15),
            "blue": cm(0.32),
            "crimson": cm(0.82),
            "orange": cm(0.66),
            "purple": cm(0.50),
            "steel": cm(0.24),
            "gray_trace": "#787878",
        }

    return colors, phase_cmap, (has_pal or bool(cmap_name))


def _build_phase_image(recolor_cmap, is_recolor):
    """Build smooth RGBA phase diagram for panel a matching reference boundaries and gradients."""
    nx, ny = 480, 720
    t_vals = np.linspace(0.0, 2.2, nx)
    b_vals = np.linspace(0.0, 29.8, ny)
    T, B = np.meshgrid(t_vals, b_vals)

    # Lower phase (I) right boundary T_sc1(B)
    # Curves smoothly from (T=2.03, B=0) up-left through (1.55, 10), (1.05, 15.2), (0, 21.3)
    b_pts_1 = np.array([0.0, 3.0, 6.0, 9.0, 12.0, 14.5, 16.5, 18.8, 21.3, 25.0, 30.0])
    t_pts_1 = np.array([2.03, 1.88, 1.69, 1.48, 1.24, 0.96, 0.72, 0.39, 0.00, -0.5, -1.0])
    t_sc1 = np.interp(B, b_pts_1, t_pts_1)
    # Smooth slightly via polynomial/spline-like Gaussian weights in B
    mask_1 = np.clip((t_sc1 - T) / 0.018 + 0.5, 0.0, 1.0)

    # Upper phase (II) right boundary T_sc2(B)
    # Starts near (1.16, 13.5), slight inward waist around (1.19, 15.2), curves out to (1.56, 26.2), back to (1.46, 29.8)
    b_pts_2 = np.array([0.0, 12.2, 13.3, 14.8, 16.5, 19.0, 22.0, 25.0, 27.5, 29.8])
    t_pts_2 = np.array([-1.0, -0.3, 1.15, 1.14, 1.21, 1.32, 1.43, 1.54, 1.53, 1.46])
    t_sc2 = np.interp(B, b_pts_2, t_pts_2)
    # Bottom boundary of upper phase curves up-left from (1.20, 13.8) to (0.0, 21.3)
    # Actually in the reference the magenta region smoothly meets the cyan/white region along B ~ 12.5..21.3
    b_bot_2 = 7.6 + 11.2 * (T / 1.55) ** 0.78
    mask_2_right = np.clip((t_sc2 - T) / 0.018 + 0.5, 0.0, 1.0)
    mask_2_bot = np.clip((B - b_bot_2) / 1.8 + 0.5, 0.0, 1.0)
    mask_2 = mask_2_right * mask_2_bot

    # Memory dashed-boundary arc: connects (0, 7.6) -> (0.78, 14.3) -> (0, 21.3)
    b_arc = np.linspace(7.55, 21.35, 300)
    u_arc = (b_arc - 14.45) / 6.90
    t_arc = 0.785 * np.maximum(0.0, 1.0 - u_arc ** 2) ** 0.72
    # Slightly asymmetric: bows wider near B~13.8
    t_arc *= (1.0 - 0.08 * u_arc)

    # Interior weight for memory lens
    u_grid = (B - 14.45) / 6.90
    t_lens = 0.785 * np.maximum(0.0, 1.0 - np.clip(u_grid, -1.0, 1.0) ** 2) ** 0.72 * (1.0 - 0.08 * np.clip(u_grid, -1.0, 1.0))
    inside_mem = np.where(np.abs(u_grid) < 1.0, np.clip((t_lens - T) / 0.25, 0.0, 1.0), 0.0)
    # Softly fade memory deep purple near T=0, B=13.5
    mem_glow = np.exp(-((T - 0.12) / 0.62) ** 2 - ((B - 13.8) / 4.8) ** 2)

    if is_recolor and recolor_cmap is not None:
        # High-contrast thematic recolor using provided palette/cmap
        sc1_norm = np.clip(0.58 * (T / 2.0) + 0.42 * (B / 21.0), 0.0, 1.0)
        sc2_norm = np.clip(0.55 * (1.0 - T / 1.6) + 0.45 * ((B - 10.0) / 20.0), 0.0, 1.0)
        c1 = recolor_cmap(sc1_norm)[..., :3]
        c2 = recolor_cmap(0.25 + 0.75 * sc2_norm)[..., :3]
        blend_2 = np.clip((B - (7.6 + 6.5 * (T / 1.3))) / 9.0, 0.0, 1.0)[..., None]
        rgb = (1.0 - blend_2) * c1 + blend_2 * c2
        # Slightly blend out soft edge at upper SC2
        rgb = rgb * (1.0 - 0.25 * inside_mem[..., None]) + np.array(recolor_cmap(0.95)[:3]) * (0.25 * inside_mem[..., None])
        alpha = np.clip(np.maximum(mask_1, mask_2_right * np.clip((B - 13.4) / 0.3, 0.0, 1.0)), 0.0, 1.0)
        out = np.ones((ny, nx, 4), dtype=float)
        out[..., :3] = alpha[..., None] * np.clip(rgb, 0.0, 1.0) + (1.0 - alpha[..., None]) * 1.0
        out[..., 3] = 1.0
        return out, t_arc, b_arc

    # Default reference-matched palette (deep indigo -> steel blue -> aqua; magenta -> blush pink -> pale cream; deep violet memory)
    c_bot_left = np.array(to_rgb("#26188E"))
    c_mid_blue = np.array(to_rgb("#5A78C4"))
    c_right_aqua = np.array(to_rgb("#9FD8E4"))
    c_top_mag = np.array(to_rgb("#EA2E92"))
    c_mid_pink = np.array(to_rgb("#F59CB6"))
    c_right_peach = np.array(to_rgb("#FBE5E6"))
    c_mem_purple = np.array(to_rgb("#5E1E8A"))
    c_mist = np.array(to_rgb("#EFEAEF"))

    # Lower phase color field
    s_t1 = np.clip(T / 1.95, 0.0, 1.0)
    s_b1 = np.clip(B / 16.5, 0.0, 1.0)
    rgb1 = (1.0 - s_t1[..., None]) * c_bot_left + s_t1[..., None] * c_right_aqua
    # Add mid-blue lift along middle of SC1
    mid_lift = (np.sin(np.pi * np.clip(s_t1, 0, 1)) * (1.0 - 0.3 * s_b1))[..., None]
    rgb1 = (1.0 - 0.32 * mid_lift) * rgb1 + 0.32 * mid_lift * c_mid_blue
    # Lift slightly to lighter cyan-lavender near (T=0.9..1.2, B=11..15)
    mist_1 = np.exp(-((T - 0.92) / 0.55) ** 2 - ((B - 13.8) / 3.8) ** 2)[..., None]
    rgb1 = (1.0 - 0.65 * mist_1) * rgb1 + 0.65 * mist_1 * c_mist

    # Upper phase color field
    s_t2 = np.clip(T / 1.50, 0.0, 1.0)
    s_b2 = np.clip((B - 14.0) / 15.5, 0.0, 1.0)
    rgb2 = (1.0 - s_t2[..., None]) * c_top_mag + s_t2[..., None] * c_right_peach
    # Soft rose in the middle
    rose_w = (np.sin(np.pi * s_t2) * (0.75 + 0.25 * (1.0 - s_b2)))[..., None]
    rgb2 = (1.0 - 0.38 * rose_w) * rgb2 + 0.38 * rose_w * c_mid_pink
    # Slightly deepen magenta near top-left
    deep_top = ((1.0 - s_t2) ** 1.3 * s_b2 ** 0.7)[..., None]
    rgb2 = (1.0 - 0.35 * deep_top) * rgb2 + 0.35 * deep_top * np.array(to_rgb("#E31E84"))

    # Blend lower and upper smoothly across diagonal crossover
    w_upper = np.clip((B - (11.5 + 3.2 * (1.0 - T / 1.5))) / 6.2 + 0.5, 0.0, 1.0)
    # Sharpen upper-right so SC2 dominates cleanly above B~13.8 for T>0.9
    w_upper = np.where((T > 0.75) & (B > 13.2), np.maximum(w_upper, np.clip((B - 13.2) / 2.2, 0.0, 1.0)), w_upper)
    rgb = (1.0 - w_upper[..., None]) * rgb1 + w_upper[..., None] * rgb2

    # Inject deep violet memory region inside the left-middle arc
    mem_w = np.clip(0.85 * mem_glow * (0.55 + 0.45 * inside_mem), 0.0, 0.92)[..., None]
    rgb = (1.0 - mem_w) * rgb + mem_w * c_mem_purple
    # Subtle soft pale sheen around the outer edge of the memory arc
    arc_sheen = np.exp(-((T - 0.85) / 0.40) ** 2 - ((B - 14.3) / 3.4) ** 2)[..., None]
    rgb = (1.0 - 0.42 * arc_sheen) * rgb + 0.42 * arc_sheen * np.array(to_rgb("#F4ECEF"))

    # Combined domain mask (exact silhouette of SC1 union SC2)
    mask_2_union = mask_2_right * np.clip((B - 13.5) / 0.35, 0.0, 1.0)
    alpha = np.clip(np.maximum(mask_1, mask_2_union), 0.0, 1.0)

    # Slight extra smooth notch where SC1 meets SC2 around (T=1.18, B=13.8)
    out = np.ones((ny, nx, 4), dtype=float)
    out[..., :3] = alpha[..., None] * np.clip(rgb, 0.0, 1.0) + (1.0 - alpha[..., None]) * 1.0
    out[..., 3] = 1.0
    return out, t_arc, b_arc


def _iv_curves_b(rng):
    """Generate realistic smooth curves matching panel b (2x3 hysteresis loops)."""
    j_pos = np.linspace(0.0, 8.6, 280)
    j_neg = np.linspace(-8.6, 0.0, 280)

    # Smooth reference knots digitized visually from Nature Fig. 1b
    kp_j = np.array([0.0, 1.50, 1.80, 2.30, 3.00, 3.80, 4.50, 5.20, 6.20, 7.40, 8.60])
    kp_v = np.array([0.0, 0.00, 3.80, 13.5, 26.2, 39.0, 47.2, 53.0, 60.2, 68.2, 76.0])
    # Slight smooth Gaussian convolution on dense grid to eliminate piecewise kinks
    from scipy.ndimage import gaussian_filter1d
    vp_raw = np.interp(j_pos, kp_j, kp_v)
    vp_smooth = gaussian_filter1d(vp_raw, sigma=5.0)
    vp_smooth = np.where(j_pos < 1.50, 0.0, vp_smooth)

    # Positive pumped/lagged curve: stays near 0 until J~2.45, slower rise, sharp step at J~5.05
    kl_j = np.array([0.0, 2.35, 2.85, 3.50, 4.20, 4.88, 5.04, 5.10, 5.60, 6.50, 8.60])
    kl_v = np.array([0.0, 0.00, 3.50, 11.2, 22.8, 36.2, 41.0, 52.2, 56.0, 62.2, 76.0])
    vp_pump_raw = np.interp(j_pos, kl_j, kl_v)
    vp_pump_s = vp_pump_raw.copy()
    mask_pre = j_pos < 4.98
    vp_pump_s[mask_pre] = gaussian_filter1d(vp_pump_raw, sigma=3.5)[mask_pre]
    vp_pump_s = np.where(j_pos < 2.28, 0.0, np.minimum(vp_pump_s, vp_smooth + 0.05))
    # Force exact join above J=5.12
    vp_pump_s = np.where(j_pos > 5.15, vp_smooth, vp_pump_s)

    # Negative erased/lagged curve: flat to -2.25, slower drop, sharp step at J~-4.48
    ke_j = np.array([0.0, 2.20, 2.75, 3.40, 4.05, 4.40, 4.48, 4.55, 5.20, 6.50, 8.60])
    ke_v = np.array([0.0, 0.00, 3.20, 11.5, 24.5, 34.5, 41.0, 47.6, 53.0, 62.2, 76.0])
    ja = np.abs(j_neg)
    vn_eq_smooth = -np.interp(ja, j_pos, vp_smooth)
    vn_er_raw = np.interp(ja, ke_j, ke_v)
    vn_er_s = vn_er_raw.copy()
    vn_er_s = -np.where(ja < 2.15, 0.0, np.where(ja > 4.62, np.interp(ja, j_pos, vp_smooth), vn_er_s))

    n1 = rng.normal(0.0, 0.25, size=j_pos.size)
    n2 = rng.normal(0.0, 0.25, size=j_neg.size)
    vp_eq = np.where(j_pos < 1.52, 0.0, vp_smooth + n1)
    vn_eq = np.where(ja < 1.52, 0.0, vn_eq_smooth + n2)
    vp_pump = np.where(j_pos < 2.30, 0.0, vp_pump_s + rng.normal(0.0, 0.25, size=j_pos.size))
    vn_erase = np.where(ja < 2.18, 0.0, vn_er_s + rng.normal(0.0, 0.25, size=j_neg.size))

    return j_pos, j_neg, vp_eq, vn_eq, vp_pump, vn_erase


def _draw_mini_inset(ax, segments):
    """Draw the small sweep-history inset diagram in the bottom-right of each panel b subplot."""
    ins = ax.inset_axes([0.50, 0.035, 0.46, 0.38])
    ins.set_xlim(-0.25, 6.5)
    ins.set_ylim(-1.25, 1.25)
    ins.axis("off")
    # Axes lines: vertical line at x=0 and horizontal time arrow at y=0
    ins.plot([0, 0], [-1.05, 1.05], color="#222222", lw=0.9)
    ins.annotate("", xy=(6.25, 0.0), xytext=(0.0, 0.0),
                 arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.9, mutation_scale=7.5, shrinkA=0, shrinkB=0))
    for item in segments:
        if len(item) == 5:
            x0, y0, x1, y1, col = item
            dashed = False
        else:
            x0, y0, x1, y1, col, dashed = item
        if dashed:
            ins.plot([x0, x1], [y0, y1], color=col, lw=0.95, ls=(0, (2.5, 2.0)))
        else:
            ins.annotate("", xy=(x1, y1), xytext=(x0, y0),
                         arrowprops=dict(arrowstyle="-|>", color=col, lw=1.7, mutation_scale=8.2, shrinkA=0, shrinkB=0))
    return ins


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, phase_cmap, is_recolor = _resolve_colors()
    rng = np.random.default_rng(42)

    # Reference dimensions: 1776 x 1075 (AR = 1.652)
    fig = plt.figure(figsize=(11.5, 6.96), facecolor="#FFFFFF")

    # Subtle invisible corner anchors to lock exact AR under bbox_inches='tight'
    fig.text(0.002, 0.002, ".", color="#FFFFFF", alpha=0.01, fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", alpha=0.01, fontsize=1)

    # =========================================================================
    # Panel a: Phase diagram (left top)
    # =========================================================================
    ax_a = fig.add_axes([0.056, 0.495, 0.156, 0.470])
    img_a, t_arc, b_arc = _build_phase_image(phase_cmap, is_recolor)
    ax_a.imshow(img_a, origin="lower", extent=[0.0, 2.2, 0.0, 29.8], aspect="auto", interpolation="bilinear", zorder=1)
    ax_a.plot(t_arc, b_arc, color="#FFFFFF", ls=(0, (4.2, 3.0)), lw=1.65, zorder=2)
    ax_a.set_xlim(0.0, 2.2)
    ax_a.set_ylim(0.0, 29.8)
    ax_a.set_xticks([0, 1, 2])
    ax_a.set_yticks([0, 12, 24])
    ax_a.tick_params(direction="in", length=3.2, width=0.8, labelsize=9.2, top=False, right=False, pad=3.5)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")
    ax_a.set_xlabel(r"温度 $T\ (\mathrm{K})$", fontsize=9.8, labelpad=3)
    ax_a.set_ylabel(r"场强 $B\ (\mathrm{T})$", fontsize=9.8, labelpad=3)

    # Region labels (desensitized from SC1/SC2/Memory)
    ax_a.text(0.62, 22.8, "相态 II", color="#FFFFFF", fontsize=10.6, ha="center", va="center")
    ax_a.text(0.41, 14.3, "记忆态", color="#FFFFFF", fontsize=9.8, ha="center", va="center")
    ax_a.text(0.76, 5.2, "相态 I", color="#FFFFFF", fontsize=10.6, ha="center", va="center")

    # =========================================================================
    # Panel b: 2x3 tightly packed hysteresis loops (top right)
    # =========================================================================
    j_pos, j_neg, vp_eq, vn_eq, vp_pump, vn_erase = _iv_curves_b(rng)
    b_left, b_bot, b_w, b_h = 0.278, 0.495, 0.708, 0.470
    sub_w = b_w / 3.0
    sub_h = b_h / 2.0

    axes_b = [[None] * 3 for _ in range(2)]
    for r in range(2):
        for c in range(3):
            ax = fig.add_axes([b_left + c * sub_w, b_bot + (1 - r) * sub_h, sub_w, sub_h])
            axes_b[r][c] = ax
            ax.set_xlim(-8.5, 8.5)
            ax.set_ylim(-80, 80)
            ax.set_xticks([-5, 0, 5])
            ax.set_yticks([-40, 0, 40, 80] if r == 0 else [-80, -40, 0, 40, 80])
            ax.axhline(0, color="#262626", ls=(0, (4.5, 3.2)), lw=0.75, zorder=0)
            ax.axvline(0, color="#262626", ls=(0, (4.5, 3.2)), lw=0.75, zorder=0)
            ax.tick_params(direction="in", length=2.8, width=0.75, labelsize=9.0,
                           labelbottom=(r == 1), labelleft=(c == 0), pad=3.2)
            for sp in ax.spines.values():
                sp.set_linewidth(0.8)
                sp.set_color("#222222")
            if r == 1:
                ax.set_xlabel(r"$J\ (\mathrm{A\ cm^{-2}})$", fontsize=9.8, labelpad=3)
            if c == 0:
                ax.set_ylabel(r"$V\ (\mu\mathrm{V})$", fontsize=9.8, labelpad=2.5)

    c_cyan = colors["cyan"]
    c_blue = colors["blue"]
    c_crim = colors["crimson"]
    c_oran = colors["orange"]
    c_gray = colors["gray_trace"]

    # Subplot (0,0): initial cyan sweep up
    ax00 = axes_b[0][0]
    ax00.plot(j_neg, vn_eq, color=c_cyan, lw=1.65, zorder=3)
    ax00.plot(j_pos, vp_eq, color=c_cyan, lw=1.65, zorder=3)
    ax00.text(-7.3, 47, "$B = 20\\ \\mathrm{T}$\n$T = 50\\ \\mathrm{mK}$", fontsize=9.5, va="center", ha="left", linespacing=1.32)
    ax00.annotate("", xy=(2.9, 39), xytext=(1.3, 19),
                  arrowprops=dict(arrowstyle="-|>", color=c_cyan, lw=1.7, mutation_scale=11.0))
    ins00 = _draw_mini_inset(ax00, [(0.0, -0.95, 1.15, 0.95, c_cyan)])
    ins00.text(3.35, -0.58, "时间", fontsize=8.8, ha="center", va="center", color="#1A1A1A")

    # Subplot (0,1): royal blue sweep down
    ax01 = axes_b[0][1]
    ax01.plot(j_neg, vn_eq, color=c_cyan, lw=1.15, alpha=0.5, zorder=2)
    ax01.plot(j_pos, vp_eq, color=c_cyan, lw=1.15, alpha=0.5, zorder=2)
    ax01.plot(j_neg, vn_eq, color=c_blue, lw=1.65, zorder=3)
    ax01.plot(j_pos, vp_eq, color=c_blue, lw=1.65, zorder=3)
    ax01.text(-7.3, 47, "体系 $M_1$\n试样 S1", fontsize=9.5, va="center", ha="left", linespacing=1.32)
    ax01.annotate("", xy=(-2.9, -39), xytext=(-1.3, -19),
                  arrowprops=dict(arrowstyle="-|>", color=c_blue, lw=1.7, mutation_scale=11.0))
    _draw_mini_inset(ax01, [
        (0.0, -0.95, 1.15, 0.95, c_cyan),
        (1.15, 0.95, 2.25, -0.95, c_blue),
    ])

    # Subplot (0,2): Pump -> crimson lagged curve on positive side
    ax02 = axes_b[0][2]
    ax02.plot(j_neg, vn_eq, color=c_blue, lw=1.65, zorder=3)
    ax02.plot(j_pos, vp_eq, color=c_blue, lw=1.65, zorder=3)
    ax02.plot(j_pos, vp_pump, color=c_crim, lw=1.72, zorder=4)
    ax02.annotate("", xy=(5.5, 31), xytext=(4.0, 11),
                  arrowprops=dict(arrowstyle="-|>", color=c_crim, lw=1.7, mutation_scale=11.0))
    _draw_mini_inset(ax02, [
        (0.0, -0.95, 1.15, 0.95, c_gray),
        (1.15, 0.95, 2.25, -0.95, c_blue),
        (2.25, -0.95, 2.25, 0.0, "#222222", True),
        (2.25, 0.0, 2.90, 0.65, c_crim),
    ])

    # Subplot (1,0): orange lagged curve on negative side + gray ref + crimson positive
    ax10 = axes_b[1][0]
    ax10.plot(j_neg, vn_eq, color=c_gray, lw=1.30, zorder=2)
    ax10.plot(j_pos, vp_eq, color=c_gray, lw=1.30, zorder=2)
    ax10.plot(j_pos, vp_pump, color=c_crim, lw=1.68, zorder=3)
    ax10.plot(j_neg, vn_erase, color=c_oran, lw=1.72, zorder=4)
    ax10.annotate("", xy=(-5.3, -30), xytext=(-3.9, -11),
                  arrowprops=dict(arrowstyle="-|>", color=c_oran, lw=1.7, mutation_scale=11.0))
    _draw_mini_inset(ax10, [
        (0.0, -0.95, 1.05, 0.95, c_gray),
        (1.05, 0.95, 2.05, -0.95, c_gray),
        (2.05, -0.95, 2.05, 0.0, "#222222", True),
        (2.05, 0.0, 2.68, 0.65, c_crim),
        (2.68, 0.65, 2.68, 0.0, "#222222", True),
        (2.68, 0.0, 3.35, -0.95, c_oran),
    ])

    # Subplot (1,1): Erase -> cyan sweep up over lagged crimson ref
    ax11 = axes_b[1][1]
    ax11.plot(j_pos, vp_pump, color=c_gray, lw=1.30, zorder=2)
    ax11.plot(j_neg, vn_erase, color=c_oran, lw=1.68, zorder=3)
    ax11.plot(j_neg, vn_eq, color=c_cyan, lw=1.15, alpha=0.55, zorder=2)
    ax11.plot(j_pos, vp_eq, color=c_cyan, lw=1.68, zorder=4)
    ax11.annotate("", xy=(2.9, 39), xytext=(1.3, 19),
                  arrowprops=dict(arrowstyle="-|>", color=c_cyan, lw=1.7, mutation_scale=11.0))
    _draw_mini_inset(ax11, [
        (0.0, -0.95, 0.95, 0.95, c_gray),
        (0.95, 0.95, 1.85, -0.95, c_gray),
        (1.85, -0.95, 2.40, 0.62, c_gray),
        (2.40, 0.62, 2.40, 0.0, "#222222", True),
        (2.40, 0.0, 3.05, -0.95, c_oran),
        (3.05, -0.95, 4.05, 0.95, c_cyan),
    ])

    # Subplot (1,2): royal blue sweep down over lagged gray refs
    ax12 = axes_b[1][2]
    ax12.plot(j_pos, vp_pump, color=c_gray, lw=1.30, zorder=2)
    ax12.plot(j_neg, vn_erase, color=c_gray, lw=1.30, zorder=2)
    ax12.plot(j_neg, vn_eq, color=c_blue, lw=1.68, zorder=4)
    ax12.plot(j_pos, vp_eq, color=c_blue, lw=1.68, zorder=4)
    ax12.annotate("", xy=(-2.9, -39), xytext=(-1.3, -19),
                  arrowprops=dict(arrowstyle="-|>", color=c_blue, lw=1.7, mutation_scale=11.0))
    _draw_mini_inset(ax12, [
        (0.0, -0.95, 0.85, 0.95, c_gray),
        (0.85, 0.95, 1.65, -0.95, c_gray),
        (1.65, -0.95, 2.15, 0.60, c_gray),
        (2.15, 0.60, 2.15, 0.0, "#222222", True),
        (2.15, 0.0, 2.75, -0.95, c_gray),
        (2.75, -0.95, 3.65, 0.95, c_cyan),
        (3.65, 0.95, 4.55, -0.95, c_blue),
    ])

    # Thick black transition arrows straddling subplot borders ("激励" & "擦除")
    arrow_y_top = b_bot + sub_h + 0.145
    arrow_x_top = b_left + 2 * sub_w
    fig.patches.append(mpatches.FancyArrowPatch(
        (arrow_x_top - 0.017, arrow_y_top), (arrow_x_top + 0.017, arrow_y_top),
        arrowstyle="Simple,tail_width=2.8,head_width=7.5,head_length=6.8",
        color="#050505", transform=fig.transFigure, zorder=10,
    ))
    fig.text(arrow_x_top + 0.022, arrow_y_top, "激励", fontsize=9.8, va="center", ha="left")

    arrow_y_bot = b_bot + 0.145
    arrow_x_bot = b_left + sub_w
    fig.patches.append(mpatches.FancyArrowPatch(
        (arrow_x_bot - 0.017, arrow_y_bot), (arrow_x_bot + 0.017, arrow_y_bot),
        arrowstyle="Simple,tail_width=2.8,head_width=7.5,head_length=6.8",
        color="#050505", transform=fig.transFigure, zorder=10,
    ))
    fig.text(arrow_x_bot + 0.022, arrow_y_bot, "擦除", fontsize=9.8, va="center", ha="left")

    # =========================================================================
    # Panel c: Low-field equilibrium vs out-of-equilibrium curve (bottom left)
    # =========================================================================
    ax_c = fig.add_axes([0.056, 0.088, 0.212, 0.319])
    jc_p = np.linspace(0.0, 5.85, 220)
    jc_n = np.linspace(-5.85, 0.0, 220)
    vc_eq_p = np.where(jc_p < 1.48, 0.0, 1.44 * (np.maximum(0.0, jc_p - 1.48) ** 1.24))
    vc_eq_n = -np.where(np.abs(jc_n) < 1.48, 0.0, 1.44 * (np.maximum(0.0, np.abs(jc_n) - 1.48) ** 1.24))
    # Smooth digitized non-equilibrium curve matching Nature Fig. 1c
    kc_j = np.array([0.0, 2.20, 2.85, 3.15, 3.60, 4.30, 5.05, 5.85])
    kc_v = np.array([0.0, 0.00, 0.32, 1.05, 2.55, 4.15, 6.05, 8.15])
    vc_lag_p = np.interp(jc_p, kc_j, kc_v)

    ax_c.axhline(0, color="#262626", ls=(0, (4.2, 3.0)), lw=0.75, zorder=0)
    ax_c.axvline(0, color="#262626", ls=(0, (4.2, 3.0)), lw=0.75, zorder=0)
    ax_c.plot(jc_n, vc_eq_n, color=c_cyan, lw=1.75, zorder=2)
    ax_c.plot(jc_p, vc_eq_p, color=c_cyan, lw=1.75, zorder=2)
    ax_c.plot(jc_p, vc_lag_p, color=c_crim, lw=1.75, zorder=3)
    ax_c.set_xlim(-6.0, 6.0)
    ax_c.set_ylim(-8.0, 8.8)
    ax_c.set_xticks([-6, -3, 0, 3, 6])
    ax_c.set_yticks([-8, -4, 0, 4, 8])
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.8)
    ax_c.spines["bottom"].set_linewidth(0.8)
    ax_c.tick_params(direction="in", length=3.0, width=0.75, labelsize=9.2, pad=3.5)
    ax_c.set_xlabel(r"$J\ (\mathrm{A\ cm^{-2}})$", fontsize=9.8, labelpad=3)
    ax_c.set_ylabel(r"$V\ (\mu\mathrm{V})$", fontsize=9.8, labelpad=2.5)
    ax_c.text(-4.5, 5.4, "7 T  S2\n50 mK", fontsize=9.4, va="center", ha="left", linespacing=1.35)
    ax_c.text(-2.35, 0.72, "平衡态", fontsize=9.4, va="bottom", ha="center")
    ax_c.text(2.9, -1.35, "非平衡态", fontsize=9.4, va="top", ha="center")

    # =========================================================================
    # Panel d: Cyclic pulse train + measured V response (bottom middle)
    # =========================================================================
    ax_d1 = fig.add_axes([0.352, 0.242, 0.292, 0.165])
    ax_d2 = fig.add_axes([0.352, 0.088, 0.292, 0.154])

    c_purp = colors["purple"]
    c_steel = colors["steel"]

    ax_d1.set_xlim(0, 400)
    ax_d1.set_ylim(0, 25.0)
    ax_d1.set_yticks([2, 10, 20])
    ax_d1.set_xticks([])
    ax_d1.spines["top"].set_visible(False)
    ax_d1.spines["right"].set_visible(False)
    ax_d1.spines["left"].set_linewidth(0.8)
    ax_d1.spines["bottom"].set_linewidth(0.8)
    ax_d1.tick_params(direction="in", length=3.0, width=0.75, labelsize=9.2, pad=3.5)
    ax_d1.set_ylabel(r"$J\ (\mathrm{A\ cm^{-2}})$", fontsize=9.8, labelpad=2.5)
    ax_d1.text(307, 18.2, "S2", fontsize=9.6, ha="center", va="center")

    ax_d2.set_xlim(0, 400)
    ax_d2.set_ylim(-0.10, 0.92)
    ax_d2.set_xticks([0, 100, 200, 300, 400])
    ax_d2.set_yticks([0, 0.5])
    ax_d2.set_yticklabels(["0", "0.5"])
    ax_d2.axhline(0.0, color="#262626", ls=(0, (4.2, 3.0)), lw=0.75, zorder=0)
    ax_d2.spines["top"].set_visible(False)
    ax_d2.spines["right"].set_visible(False)
    ax_d2.spines["left"].set_linewidth(0.8)
    ax_d2.spines["bottom"].set_linewidth(0.8)
    ax_d2.tick_params(direction="in", length=3.0, width=0.75, labelsize=9.2, pad=3.5)
    ax_d2.set_xlabel("时间 (s)", fontsize=9.8, labelpad=3)
    ax_d2.set_ylabel(r"$V\ (\mu\mathrm{V})$", fontsize=9.8, labelpad=2.5)

    for k in range(5):
        t0 = k * 80.0
        # Top pulse bars: Probe(steel), Pump(purple), Probe(crimson), Erase(blue)
        ax_d1.add_patch(mpatches.Rectangle((t0, 0), 20, 2.2, facecolor=c_steel, edgecolor="#2A2A2A", lw=0.45))
        ax_d1.add_patch(mpatches.Rectangle((t0 + 20, 0), 20, 20.0, facecolor=c_purp, edgecolor="#2A2A2A", lw=0.45))
        ax_d1.add_patch(mpatches.Rectangle((t0 + 40, 0), 18, 2.2, facecolor=c_crim, edgecolor="#2A2A2A", lw=0.45))
        ax_d1.add_patch(mpatches.Rectangle((t0 + 58, 0), 22, 5.4, facecolor=c_blue, edgecolor="#2A2A2A", lw=0.45))

        # Dashed vertical guide lines spanning from top plot seam down through bottom plot
        for tx in (t0, t0 + 20, t0 + 40, t0 + 58):
            if tx > 0:
                ax_d2.plot([tx, tx], [0.0, 0.92], color="#222222", ls=(0, (3.2, 2.4)), lw=0.8, zorder=1)

        # Bottom translucent shaded bar for high-V (equilibrium) probe state
        ax_d2.add_patch(mpatches.Rectangle((t0, 0.0), 20, 0.50, facecolor=c_steel, alpha=0.42, edgecolor="none", zorder=1))
        ax_d2.plot([t0, t0 + 20], [0.50, 0.50], color="#222222", ls=(0, (2.2, 2.0)), lw=0.65, zorder=2)

        # Scattered small upward triangles for equilibrium probe (around V=0.50)
        ts_hi = t0 + rng.uniform(1.5, 18.8, size=19)
        vs_hi = 0.50 + rng.normal(0.0, 0.055, size=19)
        vs_hi = np.clip(vs_hi, 0.34, 0.78)
        # Keep one occasional high outlier like reference
        if k == 0:
            vs_hi[0] = 0.80
        elif k == 2:
            vs_hi[0] = 0.71
        ax_d2.scatter(ts_hi, vs_hi, marker="^", s=16, facecolor=c_steel, edgecolor="#355276", linewidth=0.35, alpha=0.88, zorder=3)

        # Scattered small upward triangles for out-of-equilibrium probe (near V=0.05)
        ts_lo = t0 + 40 + rng.uniform(1.2, 16.8, size=19)
        vs_lo = 0.05 + rng.normal(0.0, 0.055, size=19)
        vs_lo = np.clip(vs_lo, -0.04, 0.26)
        ax_d2.scatter(ts_lo, vs_lo, marker="^", s=15, facecolor=c_crim, edgecolor="#5D0D16", linewidth=0.3, alpha=0.9, zorder=3)

    # =========================================================================
    # Panel e: Schematic pulse sequence (bottom right)
    # =========================================================================
    ax_e = fig.add_axes([0.696, 0.088, 0.290, 0.319])
    ax_e.set_xlim(0, 1.02)
    ax_e.set_ylim(0, 1.04)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax_e.spines[sp].set_visible(False)

    # Arrowed L-axes
    ax_e.annotate("", xy=(0.0, 1.03), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=0.9, mutation_scale=9, shrinkA=0, shrinkB=0), zorder=5)
    ax_e.annotate("", xy=(1.02, 0.0), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=0.9, mutation_scale=9, shrinkA=0, shrinkB=0), zorder=5)
    ax_e.set_xlabel("时间", fontsize=10.2, labelpad=4)
    ax_e.set_ylabel(r"$J$", fontsize=10.6, labelpad=4)

    blocks = [
        (0.00, 0.16, 0.175, c_steel, ""),
        (0.16, 0.16, 0.785, c_purp, ""),
        (0.32, 0.16, 0.175, c_crim, "探测"),
        (0.48, 0.16, 0.295, c_blue, ""),
        (0.64, 0.16, 0.175, c_steel, "探测"),
        (0.80, 0.16, 0.785, c_purp, ""),
    ]
    for x0, bw, bh, fc, lbl in blocks:
        ax_e.add_patch(mpatches.Rectangle((x0, 0.0), bw, bh, facecolor=fc, edgecolor="#262626", lw=0.55, zorder=2))
        if lbl:
            ax_e.text(x0 + bw / 2.0, bh / 2.0, lbl, color="#FFFFFF", fontsize=9.6, ha="center", va="center", zorder=3)

    ax_e.text(0.24, 0.90, "激励\n(非平衡态)", fontsize=9.6, ha="center", va="center", linespacing=1.28)
    ax_e.text(0.56, 0.44, "擦除\n(恢复平衡态)", fontsize=9.6, ha="center", va="center", linespacing=1.28)

    # =========================================================================
    # Panel labels (a, b, c, d, e)
    # =========================================================================
    fig.text(0.012, 0.968, "a", fontsize=13.0, fontweight="bold", va="top", ha="left")
    fig.text(0.220, 0.968, "b", fontsize=13.0, fontweight="bold", va="top", ha="left")
    fig.text(0.012, 0.415, "c", fontsize=13.0, fontweight="bold", va="top", ha="left")
    fig.text(0.304, 0.415, "d", fontsize=13.0, fontweight="bold", va="top", ha="left")
    fig.text(0.668, 0.415, "e", fontsize=13.0, fontweight="bold", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
