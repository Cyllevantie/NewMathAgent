import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import numpy as np
from scipy.interpolate import PchipInterpolator, make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return default reference-matched colors or theme-recolored palette."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 10:
            cmap = plt.get_cmap(env_cmap if env_cmap else "tab10")
            pal = [matplotlib.colors.to_hex(cmap(i / 9.0)) for i in range(10)]
        return {
            "a_cyan": pal[0],
            "a_red": pal[1],
            "a_brown": pal[2],
            "b_green": pal[3],
            "b_yellow": pal[4],
            "b_purple": pal[5],
            "b_black": pal[6],
            "c_blue": pal[7],
            "c_orange": pal[8 % len(pal)],
            "d_teal": pal[0],
            "e_purple": pal[5],
            "e_red": pal[1],
            "band_pink": pal[1],
            "band_blue": pal[3],
            "band_alpha": 0.24,
            "bar_alpha": 0.34,
            "arrow_dark": pal[6],
            "recolored": True,
        }
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.08, 0.92, 10)
        pal = [matplotlib.colors.to_hex(cmap(v)) for v in vals]
        return {
            "a_cyan": pal[0],
            "a_red": pal[8],
            "a_brown": pal[5],
            "b_green": pal[2],
            "b_yellow": pal[7],
            "b_purple": pal[4],
            "b_black": pal[0],
            "c_blue": pal[1],
            "c_orange": pal[9],
            "d_teal": pal[3],
            "e_purple": pal[4],
            "e_red": pal[8],
            "band_pink": pal[7],
            "band_blue": pal[2],
            "band_alpha": 0.24,
            "bar_alpha": 0.34,
            "arrow_dark": pal[1],
            "recolored": True,
        }

    return {
        "a_cyan": "#0CB3B8",
        "a_red": "#D84A36",
        "a_brown": "#7B565A",
        "b_green": "#0E7E57",
        "b_yellow": "#F4BE5E",
        "b_purple": "#6B3EA0",
        "b_black": "#0C0C0C",
        "c_blue": "#2F6C99",
        "c_orange": "#EC7C2D",
        "d_teal": "#0BB3B8",
        "e_purple": "#735896",
        "e_red": "#D64F38",
        "band_pink": "#F7BDD6",
        "band_blue": "#D6D8EA",
        "band_alpha": 0.72,
        "bar_alpha": 0.85,
        "arrow_dark": "#3E4A5C",
        "recolored": False,
    }


def _smooth(pts, n=260):
    pts = np.asarray(pts, dtype=float)
    x, y = pts[:, 0], pts[:, 1]
    xs = np.linspace(x[0], x[-1], n)
    spl = PchipInterpolator(x, y)
    return xs, spl(xs)


def _generate_data():
    rng = np.random.default_rng(20260626)

    # --- Panel a ---
    a_cyan_pts = [
        (2955, 0.90), (2975, 0.65), (3000, 0.85), (3025, 1.30), (3050, 1.92),
        (3075, 1.98), (3095, 1.25), (3118, 1.58), (3142, 1.15), (3165, 1.85),
        (3185, 2.08), (3212, 1.12), (3238, 2.15), (3268, 2.35), (3292, 1.82),
        (3312, 2.32), (3335, 1.92), (3358, 2.05), (3382, 1.72), (3408, 1.38),
        (3435, 0.82), (3462, -0.02), (3492, -0.68),
    ]
    a_cyan_x, a_cyan_y = _smooth(a_cyan_pts, 280)
    sc_cx = np.concatenate([
        rng.uniform(2955, 3045, 26),
        rng.uniform(3045, 3165, 62),
        rng.uniform(3165, 3295, 62),
        rng.uniform(3295, 3425, 58),
        rng.uniform(3425, 3488, 16),
    ])
    sc_cx.sort()
    f_c = PchipInterpolator(np.array(a_cyan_pts)[:, 0], np.array(a_cyan_pts)[:, 1])
    sc_cy = f_c(sc_cx) + rng.normal(0.0, 0.52, size=sc_cx.size)
    # Add a few realistic low excursions matching original
    extra_cx = np.array([3028, 3098, 3210, 3234, 3340, 3412])
    extra_cy = np.array([-0.42, 0.05, -0.08, -0.35, 0.12, -0.32])
    sc_cx = np.concatenate([sc_cx, extra_cx])
    sc_cy = np.concatenate([sc_cy, extra_cy])

    a_red_pts = [
        (2900, 5.80), (2918, 6.25), (2938, 6.02), (2954, 6.60), (2964, 7.12),
        (2978, 6.28), (2996, 6.42), (3012, 7.65), (3025, 7.75), (3035, 6.05),
        (3046, 6.32), (3055, 5.05), (3068, 5.75), (3088, 5.38), (3102, 5.10),
        (3114, 5.85), (3126, 6.72), (3142, 7.15), (3154, 6.35), (3163, 5.15),
        (3174, 5.88), (3190, 4.42), (3204, 5.30), (3218, 5.55), (3234, 4.88),
        (3254, 4.98), (3275, 5.58), (3290, 5.95), (3302, 7.22), (3315, 7.08),
        (3326, 5.35), (3340, 6.18), (3355, 7.58), (3370, 7.35), (3390, 6.22),
        (3410, 4.55), (3426, 2.98), (3438, 3.35), (3452, 4.18), (3466, 4.78),
        (3474, 4.86),
    ]
    a_red_x, a_red_y = _smooth(a_red_pts, 320)
    f_r = PchipInterpolator(np.array(a_red_pts)[:, 0], np.array(a_red_pts)[:, 1])
    sc_rx = rng.uniform(2905, 3468, 105)
    sc_ry = f_r(sc_rx) + rng.normal(0.0, 0.36, size=sc_rx.size)
    sc_ry = np.clip(sc_ry, 2.0, 8.05)

    a_brown_pts = [
        (2900, 5.65), (2912, 4.48), (2925, 3.85), (2940, 4.62), (2952, 4.08),
        (2966, 4.92), (2980, 5.45), (2996, 5.05), (3016, 4.55), (3036, 6.58),
        (3052, 4.85), (3074, 4.05), (3090, 3.85), (3110, 3.05), (3130, 3.25),
        (3155, 4.25), (3175, 3.98), (3200, 3.92), (3220, 4.45), (3238, 4.62),
        (3256, 4.68), (3276, 4.18), (3296, 5.75), (3314, 4.35), (3334, 4.18),
        (3352, 5.92), (3368, 4.52), (3382, 3.75), (3398, 4.02), (3416, 2.68),
        (3436, 2.90), (3452, 2.48), (3464, 2.42), (3474, 2.88),
    ]
    a_brown_x, a_brown_y = _smooth(a_brown_pts, 300)
    f_b = PchipInterpolator(np.array(a_brown_pts)[:, 0], np.array(a_brown_pts)[:, 1])
    sc_bx = rng.uniform(2920, 3458, 95)
    sc_by = f_b(sc_bx) + rng.normal(0.0, 0.58, size=sc_bx.size)
    extra_bx = np.array([2922, 3016, 3064, 3264, 3362])
    extra_by = np.array([2.40, 3.35, 3.15, 3.38, 3.02])
    sc_bx = np.concatenate([sc_bx, extra_bx])
    sc_by = np.concatenate([sc_by, extra_by])

    # --- Panel b ---
    b_green_pts = [
        (3350, 2.58), (3366, 2.18), (3382, 1.92), (3398, 2.18), (3418, 2.38),
        (3438, 2.68), (3458, 2.78), (3476, 3.45), (3495, 4.48),
    ]
    b_yellow_pts = [
        (2900, 0.45), (2924, 0.78), (2950, 1.24), (2978, 1.85), (3006, 2.48),
        (3032, 2.18), (3058, 2.70), (3086, 3.42), (3116, 3.80), (3146, 4.02),
        (3176, 3.25), (3204, 2.70), (3232, 1.92), (3262, 1.65), (3296, 1.22),
        (3326, 0.72), (3358, 0.25), (3386, 0.52), (3412, 1.38), (3438, 2.02),
        (3466, 2.56), (3495, 2.46),
    ]
    b_purple_pts = [
        (2900, 0.68), (2928, 0.36), (2956, 1.10), (2980, 2.28), (3008, 3.02),
        (3036, 3.72), (3066, 3.96), (3090, 4.45), (3115, 4.98), (3140, 4.70),
        (3170, 3.98), (3200, 2.68), (3230, 1.92), (3262, 1.58), (3296, 1.42),
        (3328, 0.88), (3360, 0.35), (3386, 0.28), (3412, 0.58), (3438, 1.15),
        (3466, 1.58), (3495, 1.96),
    ]
    b_black_pts = [
        (2900, 1.52), (2922, 1.44), (2948, 2.05), (2974, 2.95), (3002, 3.92),
        (3022, 4.42), (3046, 3.75), (3072, 3.62), (3092, 4.02), (3114, 3.72),
        (3136, 3.98), (3156, 4.42), (3178, 3.82), (3202, 3.12), (3226, 2.02),
        (3254, 2.34), (3282, 1.75), (3306, 1.44), (3336, 1.75), (3362, 0.54),
        (3392, 0.42), (3420, 0.72), (3446, 1.28), (3472, 1.66), (3495, 2.00),
    ]
    b_green = _smooth(b_green_pts, 120)
    b_yellow = _smooth(b_yellow_pts, 260)
    b_purple = _smooth(b_purple_pts, 260)
    b_black = _smooth(b_black_pts, 260)

    # --- Panel c ---
    c_blue_env = [
        (2900, 0.80), (2918, 0.45), (2938, 0.78), (2954, 1.58), (2972, 0.65),
        (2992, 0.68), (3018, 0.55), (3042, 0.62), (3062, 0.45), (3076, 0.14),
        (3095, 0.65), (3118, 0.68), (3140, 0.18), (3156, 0.14), (3168, 0.65),
        (3185, 0.35), (3212, 0.32), (3232, 1.05), (3248, 0.55), (3270, 0.58),
        (3290, 0.84), (3312, 0.25), (3332, 0.45), (3358, 0.48), (3378, 0.32),
        (3396, 0.10), (3416, 0.12), (3432, 0.28), (3448, 0.52), (3472, 0.34),
        (3498, 0.48),
    ]
    cx = np.linspace(2900, 3500, 210)
    cb_base = PchipInterpolator(np.array(c_blue_env)[:, 0], np.array(c_blue_env)[:, 1])(cx)
    cb_noise = rng.normal(0.0, 0.14, size=cx.size)
    # Dampen noise at extreme peaks/troughs so key features stay crisp
    cb_y = np.clip(cb_base + cb_noise * 0.85, 0.08, 1.66)
    # Force exact landmark peaks/troughs
    cb_y[np.argmin(np.abs(cx - 2954))] = 1.62
    cb_y[np.argmin(np.abs(cx - 3076))] = 0.13
    cb_y[np.argmin(np.abs(cx - 3233))] = 1.08
    cb_y[np.argmin(np.abs(cx - 3291))] = 0.90

    c_orange_env = [
        (2900, -1.10), (2918, -0.82), (2938, -1.62), (2956, -1.25), (2978, -1.12),
        (3002, -1.05), (3026, -1.52), (3048, -1.32), (3072, -1.02), (3094, -1.38),
        (3120, -1.12), (3146, -1.18), (3166, -1.78), (3188, -1.36), (3218, -1.52),
        (3246, -1.48), (3270, -1.42), (3295, -0.92), (3318, -1.02), (3344, -0.94),
        (3368, -1.18), (3394, -1.28), (3420, -1.42), (3445, -1.68), (3462, -0.95),
        (3484, -1.52), (3500, -1.28),
    ]
    co_x = np.linspace(2900, 3500, 220)
    co_base = PchipInterpolator(np.array(c_orange_env)[:, 0], np.array(c_orange_env)[:, 1])(co_x)
    co_y = np.clip(co_base + rng.normal(0.0, 0.18, size=co_x.size), -1.96, -0.46)
    co_y[np.argmin(np.abs(co_x - 2940))] = -1.88
    co_y[np.argmin(np.abs(co_x - 3166))] = -1.94
    co_y[np.argmin(np.abs(co_x - 3294))] = -0.82
    co_y[np.argmin(np.abs(co_x - 3445))] = -1.76

    # --- Panel d ---
    d_pts = [
        (2953, 0.92), (2990, 0.70), (3020, 0.56), (3044, 0.73), (3052, 0.34),
        (3060, 0.45), (3068, 0.14), (3074, 0.44), (3080, 0.28), (3088, 0.40),
        (3095, 0.26), (3102, 0.34), (3106, 0.05), (3112, 0.62), (3117, 0.09),
        (3124, 0.38), (3130, 0.12), (3136, 0.49), (3144, 0.42), (3150, 0.57),
        (3156, 0.26), (3164, 0.84), (3172, 0.62), (3179, 0.44), (3185, 0.55),
        (3192, 0.31), (3198, 0.50), (3204, 0.35), (3212, 0.62), (3220, 0.74),
        (3227, 0.88), (3233, 0.75), (3241, 0.82), (3249, 0.67), (3258, 0.71),
        (3267, 0.60), (3275, 0.54), (3283, 0.45), (3289, 0.16), (3296, 0.85),
        (3304, 0.58), (3312, 0.36), (3320, 0.72), (3328, 0.48), (3336, 0.64),
        (3344, 0.40), (3352, 0.84), (3360, 0.62), (3368, 0.76), (3375, 0.73),
        (3392, 0.58), (3412, 0.40), (3427, 0.24),
    ]
    d_arr = np.asarray(d_pts, dtype=float)

    # --- Panel e ---
    # Obliquity (smooth ~41 ka astronomical cycle matching reference peaks/troughs)
    ob_extrema = [
        (2900, 23.15), (2910, 23.62), (2930, 22.58), (2950, 23.90), (2970, 22.46),
        (2991, 23.68), (3012, 22.88), (3038, 23.75), (3054, 22.76), (3078, 23.56),
        (3096, 22.84), (3117, 23.48), (3138, 22.64), (3158, 23.82), (3179, 22.70),
        (3199, 23.52), (3224, 22.72), (3242, 23.50), (3260, 22.74), (3280, 23.48),
        (3301, 22.58), (3326, 23.72), (3346, 22.42), (3365, 23.90), (3385, 22.68),
        (3408, 23.58), (3428, 22.62), (3452, 23.88), (3468, 22.48), (3493, 23.68),
        (3500, 23.18),
    ]
    ob_arr = np.asarray(ob_extrema, dtype=float)
    ob_x = np.linspace(2900, 3500, 600)
    ob_y = make_interp_spline(ob_arr[:, 0], ob_arr[:, 1], k=3)(ob_x)

    # Benthic / base d18O signal (CENOGRID)
    e_env = [
        (2900, 3.45), (2920, 3.68), (2932, 3.92), (2948, 3.25), (2968, 3.85),
        (2990, 3.30), (3014, 3.98), (3036, 3.28), (3058, 3.65), (3082, 3.22),
        (3104, 3.82), (3126, 3.42), (3146, 3.78), (3168, 3.28), (3188, 3.45),
        (3208, 3.25), (3228, 3.55), (3250, 3.32), (3270, 3.62), (3285, 3.92),
        (3297, 4.38), (3308, 4.02), (3322, 3.55), (3342, 3.82), (3365, 3.52),
        (3392, 3.38), (3422, 3.05), (3455, 3.26), (3482, 3.16), (3500, 3.18),
    ]
    ex = np.linspace(2900, 3500, 520)
    eb = PchipInterpolator(np.array(e_env)[:, 0], np.array(e_env)[:, 1])(ex)
    # High-frequency jitter + slight AR(1) autocorrelation for authentic record look
    raw_n = rng.normal(0.0, 0.11, size=ex.size)
    ar_n = np.zeros_like(raw_n)
    for i in range(1, ex.size):
        ar_n[i] = 0.45 * ar_n[i - 1] + raw_n[i]
    ey = np.clip(eb + ar_n, 2.82, 4.46)

    return {
        "a_cyan": (a_cyan_x, a_cyan_y),
        "a_sc_c": (sc_cx, sc_cy),
        "a_red": (a_red_x, a_red_y),
        "a_sc_r": (sc_rx, sc_ry),
        "a_brown": (a_brown_x, a_brown_y),
        "a_sc_b": (sc_bx, sc_by),
        "b_green": b_green,
        "b_yellow": b_yellow,
        "b_purple": b_purple,
        "b_black": b_black,
        "c_blue": (cx, cb_y),
        "c_orange": (co_x, co_y),
        "d_teal": (d_arr[:, 0], d_arr[:, 1]),
        "e_ob": (ob_x, ob_y),
        "e_d18o": (ex, ey),
    }


def _style_spine_clean(ax, visible_sides):
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(side in visible_sides)
        ax.spines[side].set_linewidth(0.8)
        ax.spines[side].set_color("#222222")


def _build_figure(out_png: Path):
    C = _resolve_colors()
    D = _generate_data()

    # Match reference aspect ratio (1519 / 2017 = 0.7531) closely after tight bbox crop
    fig = plt.figure(figsize=(8.95, 11.42), facecolor="#FFFFFF")

    # Shared plot horizontal coordinates in figure fraction
    x_left = 0.085
    x_width = 0.625  # right spine at 0.710, right column for legends/labels
    xlim = (2900.0, 3500.0)

    def _x_to_fig(age):
        return x_left + (age - xlim[0]) / (xlim[1] - xlim[0]) * x_width

    # Panel vertical positions (bottom, height) matching original proportions
    pos_a = [x_left, 0.800, x_width, 0.153]
    pos_b = [x_left, 0.618, x_width, 0.152]
    pos_c = [x_left, 0.400, x_width, 0.184]
    pos_d = [x_left, 0.228, x_width, 0.148]
    pos_e = [x_left, 0.048, x_width, 0.152]

    # --- Continuous vertical shaded bands strictly BEHIND all axes/curves ---
    band_y0 = pos_e[1]
    band_h = (pos_a[1] + pos_a[3]) - band_y0

    def _add_fig_band(x0_ka, x1_ka, color, alpha, y0=band_y0, h=band_h, z=-10):
        fx0 = _x_to_fig(x0_ka)
        fw = _x_to_fig(x1_ka) - fx0
        rect = mpatches.Rectangle(
            (fx0, y0), fw, h,
            transform=fig.transFigure,
            facecolor=color, edgecolor="none",
            alpha=alpha, zorder=z,
        )
        fig.patches.append(rect)

    # Vertical KM5c narrow pink band (3,200 - 3,210 ka)
    _add_fig_band(3199.5, 3210.5, C["band_pink"], C["band_alpha"], z=-10)
    # Vertical M2 blue-grey band (3,288 - 3,310 ka)
    _add_fig_band(3288.0, 3310.0, C["band_blue"], C["band_alpha"], z=-10)
    # Vertical wider blue-grey band (3,358 - 3,435 ka)
    _add_fig_band(3358.0, 3435.0, C["band_blue"], C["band_alpha"], z=-10)

    # Create transparent axes with zorder > bands so curves keep 100% saturation
    ax_a = fig.add_axes(pos_a, facecolor="none", zorder=2)
    ax_b = fig.add_axes(pos_b, facecolor="none", zorder=2)
    ax_c = fig.add_axes(pos_c, facecolor="none", zorder=2)
    ax_c_r = ax_c.twinx()
    ax_c_r.set_facecolor("none")
    ax_c_r.set_zorder(2)
    ax_d = fig.add_axes(pos_d, facecolor="none", zorder=2)
    ax_e = fig.add_axes(pos_e, facecolor="none", zorder=2)
    ax_e_r = ax_e.twinx()
    ax_e_r.set_facecolor("none")
    ax_e_r.set_zorder(2)

    fmt_k = mticker.FuncFormatter(lambda x, pos: f"{int(x):,}")

    # =========================================================================
    # PANEL a
    # =========================================================================
    ax_a.set_xlim(*xlim)
    ax_a.set_ylim(-1.25, 8.35)
    _style_spine_clean(ax_a, ("top", "left"))
    ax_a.xaxis.tick_top()
    ax_a.xaxis.set_label_position("top")
    ax_a.set_xticks(np.arange(2900, 3501, 100))
    ax_a.set_xticks(np.arange(2950, 3500, 100), minor=True)
    ax_a.xaxis.set_major_formatter(fmt_k)
    ax_a.tick_params(axis="x", which="major", labelsize=9.2, length=4.5, width=0.8, pad=3, color="#222222")
    ax_a.tick_params(axis="x", which="minor", length=2.6, width=0.7, color="#222222")
    ax_a.set_xlabel("年龄 (ka)", fontsize=10.5, labelpad=6, color="#111111")

    ax_a.set_yticks(np.arange(-1, 9, 1))
    ax_a.tick_params(axis="y", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_a.set_ylabel(r"$\Delta$温度 ($^\circ$C)", fontsize=10.5, labelpad=5, color="#111111")

    # Top horizontal pink bar (mPWP / 暖期阶段) inside panel a
    bar_rect = mpatches.Rectangle(
        (3000, 7.50), 280, 0.85,
        facecolor=C["band_pink"], edgecolor="none", alpha=C["bar_alpha"], zorder=1
    )
    ax_a.add_patch(bar_rect)
    ax_a.text(3152, 7.90, "暖期阶段", fontsize=9.3, ha="center", va="center", color="#1A1A1A", zorder=5)
    ax_a.text(3299, 7.90, "M2", fontsize=9.0, ha="center", va="center", color="#1A1A1A", zorder=5)

    # Scatter layers (behind smooth curves)
    ax_a.scatter(*D["a_sc_c"], s=20, color=C["a_cyan"], alpha=0.45, edgecolors=C["a_cyan"], linewidths=0.35, zorder=2)
    ax_a.scatter(*D["a_sc_r"], s=18, marker="^", color=C["a_red"], alpha=0.42, edgecolors="none", zorder=2)
    ax_a.scatter(*D["a_sc_b"], s=15, marker="s", color=C["a_brown"], alpha=0.48, edgecolors="none", zorder=2)

    # Smooth curves
    ax_a.plot(*D["a_cyan"], color=C["a_cyan"], lw=2.3, zorder=4)
    ax_a.plot(*D["a_red"], color=C["a_red"], lw=2.3, zorder=4)
    ax_a.plot(*D["a_brown"], color=C["a_brown"], lw=2.1, zorder=4)

    # Upward arrow for thermocline shoaling
    ax_a.annotate(
        "", xy=(3443, 8.20), xytext=(3443, 5.45),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color=C["arrow_dark"], lw=1.4),
        zorder=5
    )
    ax_a.text(3451, 6.82, "温跃层\n抬升", fontsize=8.8, ha="left", va="center", color="#1F1F1F", linespacing=1.18)

    # Divergence label
    ax_a.text(3414, -0.58, "双指标\n分异区间", fontsize=8.9, ha="center", va="center", color="#1A1A1A", linespacing=1.18, zorder=5)

    # Panel label
    ax_a.text(2908, 7.62, "a", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000", zorder=6)

    # Panel a legend on right
    a_handles = [
        plt.Line2D([0], [0], color=C["a_cyan"], lw=2.1, marker="o", ms=4.5, label="测站 A\n(本研究)"),
        plt.Line2D([0], [0], color=C["a_red"], lw=2.1, marker="^", ms=4.8, label="测站 B\n(参考序列 1)"),
        plt.Line2D([0], [0], color=C["a_brown"], lw=2.1, marker="s", ms=4.3, label="测站 C\n(本研究)"),
    ]
    ax_a.legend(
        handles=a_handles, loc="center left", bbox_to_anchor=(1.09, 0.48),
        frameon=False, fontsize=8.7, handlelength=1.8, handletextpad=0.6,
        labelspacing=0.95
    )

    # =========================================================================
    # PANEL b
    # =========================================================================
    ax_b.set_xlim(*xlim)
    ax_b.set_ylim(0.0, 5.15)
    _style_spine_clean(ax_b, ("right",))
    ax_b.set_xticks([])
    ax_b.yaxis.tick_right()
    ax_b.yaxis.set_label_position("right")
    ax_b.set_yticks(np.arange(0, 6, 1))
    ax_b.tick_params(axis="y", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_b.set_ylabel(r"温度梯度 ($^\circ$C)", fontsize=10.2, labelpad=11, rotation=270, va="bottom", color="#111111")

    ax_b.plot(*D["b_yellow"], color=C["b_yellow"], lw=2.3, zorder=3)
    ax_b.plot(*D["b_purple"], color=C["b_purple"], lw=2.3, zorder=4)
    ax_b.plot(*D["b_black"], color=C["b_black"], lw=2.3, zorder=5)
    ax_b.plot(*D["b_green"], color=C["b_green"], lw=2.3, zorder=5)

    ax_b.text(2908, 4.78, "b", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000", zorder=6)

    # Panel b legend header + entries (aligned left with legend lines)
    fig.text(0.793, 0.742, "高纬区域温度梯度", fontsize=8.9, ha="left", va="bottom", color="#111111")
    fig.text(0.793, 0.724, "(综合参考 2)", fontsize=8.1, ha="left", va="bottom", color="#333333")
    b_handles = [
        plt.Line2D([0], [0], color=C["b_green"], lw=2.3, label="67°N–69°N 指标 1\n(测站 1)"),
        plt.Line2D([0], [0], color=C["b_yellow"], lw=2.3, label="41°N–53°N 指标 1"),
        plt.Line2D([0], [0], color=C["b_purple"], lw=2.3, label="41°N–53°N 差值\n(测站 2)"),
        plt.Line2D([0], [0], color=C["b_black"], lw=2.3, label="41°N–58°N 指标 1\n(测站 3)"),
    ]
    ax_b.legend(
        handles=b_handles, loc="upper left", bbox_to_anchor=(1.12, 0.72),
        frameon=False, fontsize=8.4, handlelength=1.7, handletextpad=0.6,
        labelspacing=0.72
    )

    # =========================================================================
    # PANEL c
    # =========================================================================
    ax_c.set_xlim(*xlim)
    ax_c.set_ylim(0.14, -2.08)  # inverted left axis
    _style_spine_clean(ax_c, ("left",))
    ax_c.set_xticks([])
    ax_c.set_yticks([0.0, -0.5, -1.0, -1.5, -2.0])
    ax_c.set_yticklabels(["0", "-0.5", "-1", "-1.5", "-2"])
    ax_c.tick_params(axis="y", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_c.set_ylabel(r"$\delta^{18}\mathrm{O}$ 表层信号 (‰)", fontsize=10.3, labelpad=6, color="#111111")

    ax_c_r.set_xlim(*xlim)
    ax_c_r.set_ylim(0.0, 1.72)
    _style_spine_clean(ax_c_r, ("right",))
    ax_c_r.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_c_r.set_yticklabels(["0", "0.5", "1", "1.5"])
    ax_c_r.tick_params(axis="y", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_c_r.set_ylabel("累积速率", fontsize=10.2, labelpad=11, rotation=270, va="bottom", color="#111111")

    ax_c_r.plot(*D["c_blue"], color=C["c_blue"], lw=1.45, zorder=3)
    ax_c.plot(*D["c_orange"], color=C["c_orange"], lw=1.45, zorder=4)

    # Left annotations (salinity / fresher) with crisp gap below panel letter c
    ax_c.text(2908, -1.78, "来流\n更淡", fontsize=8.4, ha="left", va="center", color=C["c_orange"], linespacing=1.18, zorder=6)
    ax_c.text(2908, 0.02, "更咸", fontsize=8.4, ha="left", va="center", color=C["c_orange"], zorder=6)

    # Right annotations (circulation stronger / weaker) with arrows
    ax_c.text(3463, -1.82, "深水环流\n增强", fontsize=8.5, ha="center", va="center", color=C["c_blue"], linespacing=1.18, zorder=6)
    ax_c.text(3463, 0.02, "减弱", fontsize=8.5, ha="center", va="center", color=C["c_blue"], zorder=6)

    ax_c.annotate(
        "", xy=(3297, -1.26), xytext=(3430, -1.76),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color=C["c_orange"], lw=1.4),
        zorder=5
    )
    ax_c.annotate(
        "", xy=(3297, -0.80), xytext=(3432, -0.14),
        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color=C["c_blue"], lw=1.4),
        zorder=5
    )

    # Panel letter c placed cleanly above the top edge (zero overlap with 来流/更淡)
    ax_c.text(2908, -2.14, "c", fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#000000", zorder=6)

    # Panel c legend (aligned left with legend lines)
    fig.text(0.800, 0.517, "海盆测站 999", fontsize=8.9, ha="left", va="bottom", color="#111111")
    fig.text(0.800, 0.499, "(综合参考 3)", fontsize=8.1, ha="left", va="bottom", color="#333333")
    c_handles = [
        plt.Line2D([0], [0], color=C["c_blue"], lw=2.1, label="颗粒累积速率\n" + r"($\mathrm{g\ cm^{-2}\ kyr^{-1}}$)"),
        plt.Line2D([0], [0], color=C["c_orange"], lw=2.1, label="表层盐度代理"),
    ]
    ax_c.legend(
        handles=c_handles, loc="upper left", bbox_to_anchor=(1.13, 0.48),
        frameon=False, fontsize=8.4, handlelength=1.8, handletextpad=0.6,
        labelspacing=0.95
    )

    # =========================================================================
    # PANEL d
    # =========================================================================
    ax_d.set_xlim(*xlim)
    ax_d.set_ylim(0.0, 1.05)
    _style_spine_clean(ax_d, ("left",))
    ax_d.set_xticks([])
    ax_d.set_yticks([0.0, 0.5, 1.0])
    ax_d.set_yticks([0.25, 0.75], minor=True)
    ax_d.set_yticklabels(["0", "0.5", "1.0"])
    ax_d.tick_params(axis="y", which="major", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_d.tick_params(axis="y", which="minor", length=2.5, width=0.7, color="#222222")
    ax_d.set_ylabel("锋面指数", fontsize=10.3, labelpad=6, color="#111111")

    ax_d.plot(*D["d_teal"], color=C["d_teal"], lw=1.45, zorder=4)

    # Left double-headed arrow (支流 / 偏弱-偏强)
    ax_d.annotate(
        "", xy=(2936, 0.80), xytext=(2936, 0.20),
        arrowprops=dict(arrowstyle="<|-|>,head_length=0.45,head_width=0.25", color=C["d_teal"], lw=1.4),
        zorder=5
    )
    ax_d.text(2936, 0.87, "偏弱", fontsize=8.3, ha="center", va="center", color=C["d_teal"])
    ax_d.text(2936, 0.13, "偏强", fontsize=8.3, ha="center", va="center", color=C["d_teal"])
    ax_d.text(2946, 0.50, "支流", fontsize=8.3, ha="left", va="center", color=C["d_teal"])

    # Right double-headed arrow (锋面 / 偏北-偏南)
    ax_d.annotate(
        "", xy=(3476, 0.80), xytext=(3476, 0.20),
        arrowprops=dict(arrowstyle="<|-|>,head_length=0.45,head_width=0.25", color=C["d_teal"], lw=1.4),
        zorder=5
    )
    ax_d.text(3476, 0.87, "偏北", fontsize=8.3, ha="center", va="center", color=C["d_teal"])
    ax_d.text(3476, 0.13, "偏南", fontsize=8.3, ha="center", va="center", color=C["d_teal"])
    ax_d.text(3467, 0.50, "锋面", fontsize=8.3, ha="right", va="center", color=C["d_teal"])

    ax_d.text(2908, 0.99, "d", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000", zorder=6)

    # Event labels sitting cleanly between panels d and e
    fig.text(_x_to_fig(3205.0), 0.208, "KM5c", fontsize=9.8, ha="center", va="bottom", color="#111111")
    fig.text(_x_to_fig(3299.0), 0.208, "M2", fontsize=9.8, ha="center", va="bottom", color="#111111")

    # =========================================================================
    # PANEL e
    # =========================================================================
    ax_e.set_xlim(*xlim)
    ax_e.set_ylim(4.60, 2.45)  # inverted left axis
    _style_spine_clean(ax_e, ("left", "bottom"))
    ax_e.set_xticks(np.arange(2900, 3501, 100))
    ax_e.set_xticks(np.arange(2950, 3500, 100), minor=True)
    ax_e.xaxis.set_major_formatter(fmt_k)
    ax_e.tick_params(axis="x", which="major", labelsize=9.2, length=4.5, width=0.8, pad=4, color="#222222")
    ax_e.tick_params(axis="x", which="minor", length=2.6, width=0.7, color="#222222")
    ax_e.set_xlabel("年龄 (ka)", fontsize=10.5, labelpad=6, color="#111111")

    ax_e.set_yticks([2.5, 3.0, 3.5, 4.0, 4.5])
    ax_e.tick_params(axis="y", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_e.set_ylabel(r"$\delta^{18}\mathrm{O}$ 基底信号 (‰)", fontsize=10.3, labelpad=6, color="#111111")

    ax_e_r.set_xlim(*xlim)
    ax_e_r.set_ylim(22.22, 24.16)
    _style_spine_clean(ax_e_r, ("right",))
    ax_e_r.set_yticks([22.4, 24.0])
    ax_e_r.set_yticks([23.2], minor=True)
    ax_e_r.tick_params(axis="y", which="major", labelsize=9.2, length=4, width=0.8, color="#222222")
    ax_e_r.tick_params(axis="y", which="minor", length=2.5, width=0.7, color="#222222")
    ax_e_r.set_ylabel(r"倾角 ($^\circ$)", fontsize=10.2, labelpad=6, rotation=270, va="bottom", color=C["e_red"])

    ax_e_r.plot(*D["e_ob"], color=C["e_red"], lw=1.35, zorder=3)
    ax_e.plot(*D["e_d18o"], color=C["e_purple"], lw=0.72, zorder=4)

    ax_e.text(2908, 2.57, "e", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#000000", zorder=6)

    e_handles = [
        plt.Line2D([0], [0], color=C["e_purple"], lw=1.25, label="综合基准序列\n(参考 4)"),
        plt.Line2D([0], [0], color=C["e_red"], lw=1.45, label="轨道倾角\n(参考 5)"),
    ]
    ax_e.legend(
        handles=e_handles, loc="center left", bbox_to_anchor=(1.13, 0.56),
        frameon=False, fontsize=8.5, handlelength=1.8, handletextpad=0.6,
        labelspacing=1.05
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    _build_figure(out_png)


if __name__ == "__main__":
    main()
