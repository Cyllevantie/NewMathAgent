import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np
from scipy.ndimage import gaussian_filter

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
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _get_colormaps():
    """Return (main_cmap, bg_tint_rgb) matching original or active theme hook."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        # Tint background slightly under recolor mode so overall image strongly shifts
        tint = np.array(to_rgb(cmap(0.25)))
        return cmap, tint, True
    if env_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", pal[:6], N=256)
        tint = np.array(to_rgb(pal[0]))
        return cmap, tint, True

    # Default exact Nature reference palette: vivid lemon-yellow -> lime-chartreuse -> bright emerald -> deep sea-teal
    colors = [
        (0.00, "#FAF01C"),
        (0.14, "#EFE42A"),
        (0.28, "#D4E03A"),
        (0.42, "#A6D94B"),
        (0.56, "#6FCA68"),
        (0.70, "#3EB57F"),
        (0.85, "#209E7E"),
        (1.00, "#158B76"),
    ]
    cmap = LinearSegmentedColormap.from_list("jet_orig", colors, N=256)
    return cmap, None, False


def _smooth_noise(rng: np.random.Generator, n_pts: int, sigma: float, amp: float) -> np.ndarray:
    raw = rng.standard_normal(n_pts)
    sm = gaussian_filter(raw, sigma=sigma, mode="nearest")
    std = np.std(sm)
    if std > 1e-8:
        sm = sm / std
    return sm * amp


def _build_background_field(x_min: float, x_max: float, y_min: float, y_max: float, tint_rgb=None):
    """Build grayscale continuum density field: sharp black core + diffuse jet halo."""
    nx, ny = 720, 432
    xs = np.linspace(x_min, x_max, nx)  # 0.5 -> -9.5
    ys = np.linspace(y_min, y_max, ny)  # -1.5 -> 4.5
    X, Y = np.meshgrid(xs, ys)
    S = -X  # positive distance rightward from core (0 -> 9.5)

    # 1. Intense compact black core centered horizontally at (0.0, 0.0)
    r2_core = ((X - 0.0) / 0.24) ** 2 + (Y / 0.125) ** 2
    core = 1.75 * np.exp(-0.5 * (r2_core ** 1.35))

    # 2. Inner dark-gray sheath and pronounced lower-right dark lobe underneath core streamlines
    r2_halo_c = ((X + 0.04) / 0.36) ** 2 + ((Y + 0.02) / 0.24) ** 2
    core_halo = 0.56 * np.exp(-0.5 * r2_halo_c)

    r2_lobe = ((X + 0.42) / 0.36) ** 2 + ((Y + 0.29) / 0.21) ** 2
    lower_lobe = 0.54 * np.exp(-0.5 * r2_lobe)

    r2_lobe2 = ((X + 0.85) / 0.48) ** 2 + ((Y + 0.36) / 0.23) ** 2
    lower_lobe2 = 0.36 * np.exp(-0.5 * r2_lobe2)

    # 3. Prominent dark charcoal-gray conical shadow underneath the left yellow web (x=0..-1.8)
    t_cone = np.clip((S + 0.05) / 2.2, 0.0, 1.0)
    yc_cone = -0.02 - 0.08 * t_cone
    sig_y_cone = 0.21 + 0.38 * t_cone
    cone = 0.54 * np.exp(-0.5 * ((Y - yc_cone) / sig_y_cone) ** 2) * np.exp(-((S - 0.65) / 1.35) ** 2) * (S > -0.25)

    # 4. Very soft light-gray upper crest halo (hugging outside lime arc, white in far top-right corner!)
    s_u = np.clip(S, 0.0, 10.0)
    r2_crest1 = ((S - 6.35) / 1.25) ** 2 + ((Y - 3.62) / 0.55) ** 2
    crest_cloud1 = 0.13 * np.exp(-0.5 * r2_crest1)

    r2_crest2 = ((S - 7.75) / 1.15) ** 2 + ((Y - 3.68) / 0.48) ** 2
    crest_cloud2 = 0.11 * np.exp(-0.5 * r2_crest2)

    r2_mid_left_haze = ((S - 4.75) / 1.10) ** 2 + ((Y - 2.95) / 0.45) ** 2
    ml_cloud = 0.09 * np.exp(-0.5 * r2_mid_left_haze)

    # 5. Soft gray lower-edge shadow from x=-1.0 to x=-3.3
    r2_low = ((S - 1.95) / 1.15) ** 2 + ((Y + 0.52) / 0.28) ** 2
    low_cloud = 0.28 * np.exp(-0.5 * r2_low)

    # 6. Very subtle diffuse gray veil right beneath the central body (keeps corners pure white)
    yc_body = np.interp(s_u, [0, 2.0, 4.0, 6.0, 8.0, 9.6], [0.0, 0.24, 0.78, 1.32, 1.62, 1.55])
    sig_body = np.interp(s_u, [0, 2.0, 4.0, 6.0, 8.0, 9.6], [0.22, 0.62, 1.05, 1.32, 1.25, 1.05])
    amp_body = np.interp(s_u, [0, 0.8, 3.0, 5.8, 8.2, 9.4], [0.0, 0.09, 0.10, 0.09, 0.06, 0.02])
    body_cloud = amp_body * np.exp(-0.5 * ((Y - yc_body) / sig_body) ** 2)

    density = core + core_halo + lower_lobe + lower_lobe2 + cone + crest_cloud1 + crest_cloud2 + ml_cloud + low_cloud + body_cloud
    # Clean crisp white borders on left, top, and far top-right
    left_mask = np.clip((S + 0.36) / 0.16, 0.0, 1.0)
    top_mask = np.clip((4.35 - Y) / 0.45, 0.0, 1.0)
    right_top_mask = 1.0 - 0.85 * np.clip((S - 8.4) / 1.0, 0.0, 1.0) * np.clip((Y - 3.05) / 0.85, 0.0, 1.0)
    density *= left_mask * top_mask * right_top_mask
    density = gaussian_filter(density, sigma=1.0)
    density = np.clip(density, 0.0, 1.0)

    # Map density to crisp RGB image (white -> soft gray -> deep black)
    gray = 1.0 - density
    if tint_rgb is None:
        # Subtle warm-neutral paper gray like reference
        rgb = np.stack([gray, gray, np.clip(gray - 0.004 * density, 0.0, 1.0)], axis=-1)
    else:
        # Theme-recolor mode: tint the halo cleanly using palette color
        rgb = np.ones((ny, nx, 3), dtype=float)
        alpha_d = np.clip(density, 0.0, 1.0)[..., None]
        dark_col = 0.22 * tint_rgb[None, None, :]
        mid_col = 0.55 + 0.45 * tint_rgb[None, None, :]
        target = np.where(alpha_d > 0.55, dark_col, mid_col)
        rgb = 1.0 * (1.0 - alpha_d) + target * alpha_d
    return np.clip(rgb, 0.0, 1.0)


def _envelope_bounds(s: np.ndarray):
    """Exact upper/lower envelope coordinates measured from lib1_08753_p02.png."""
    sk = np.array([0.0, 0.4, 0.9, 1.5, 2.0, 2.8, 3.6, 4.4, 5.2, 6.0, 6.8, 7.6, 8.4, 9.2, 9.7])
    y_bot = np.array([-0.22, -0.35, -0.54, -0.74, -0.88, -1.00, -1.12, -1.20, -1.10, -0.84, -0.56, -0.30, -0.04, 0.22, 0.40])
    y_top = np.array([0.16, 0.36, 0.68, 1.12, 1.56, 1.84, 2.08, 2.44, 2.98, 3.44, 3.72, 3.80, 3.72, 3.48, 3.24])
    return np.interp(s, sk, y_bot), np.interp(s, sk, y_top)


def _generate_streamlines(rng: np.random.Generator, cmap, recolor: bool):
    """Generate 6 realistic sub-populations of overlapping jet streamlines."""
    segments = []
    colors = []
    lws = []

    def add_line(x_arr, y_arr, col_u, lw, alpha):
        pts = np.column_stack([x_arr, y_arr])
        segs = np.stack([pts[:-1], pts[1:]], axis=1)
        u_mid = 0.5 * (col_u[:-1] + col_u[1:])
        rgba = cmap(np.clip(u_mid, 0.0, 1.0))
        if np.ndim(alpha) == 0:
            rgba[:, 3] = alpha
        else:
            rgba[:, 3] = 0.5 * (alpha[:-1] + alpha[1:])
        segments.append(segs)
        colors.append(rgba)
        lws.append(np.full(len(segs), lw))

    # ── Population A: Broad Main Fan (620 streamlines, rich dense layering) ──
    n_main = 620
    for i in range(n_main):
        u0 = rng.uniform(0.0, 1.0)
        if i < 460:
            v = np.clip(0.50 + 0.40 * rng.standard_normal() * 0.72, 0.03, 0.99)
        else:
            v = u0
        s_start = rng.uniform(0.02, 0.45)
        if v > 0.80:
            s_end = rng.uniform(6.9, 9.05)
        elif v < 0.14:
            s_end = rng.uniform(5.8, 8.4)
        else:
            s_end = rng.uniform(8.1, 9.68)
        n_pts = 145
        s = np.linspace(s_start, s_end, n_pts)
        yb, yt = _envelope_bounds(np.clip(s, 0.0, 9.7))

        s_frac = np.clip((s - s_start) / max(s_end - s_start, 1e-4), 0.0, 1.0)
        v_drift = _smooth_noise(rng, n_pts, sigma=22.0, amp=0.05) * (s_frac ** 0.75)
        v_curve = np.clip(v + v_drift, 0.0, 1.01)
        y_base = yb + v_curve * (yt - yb)

        env_amp = np.clip(s / 1.8, 0.12, 1.0)
        w1 = _smooth_noise(rng, n_pts, sigma=14.0, amp=0.125) * env_amp
        w2 = _smooth_noise(rng, n_pts, sigma=5.2, amp=0.052) * env_amp
        w3 = 0.032 * np.sin(2.0 * np.pi * s / rng.uniform(1.6, 3.0) + rng.uniform(0, 6.28)) * env_amp
        # Smooth organic upper edge (no hard piecewise clamp!)
        y = y_base + w1 + w2 + w3

        if not recolor:
            # Keep upper crest (v > 0.62, s < 8.4) vividly yellow-lime-chartreuse!
            # Right/lower-mid fan turns richly emerald-teal!
            upper_lime_boost = np.clip((v_curve - 0.50) / 0.45, 0.0, 1.0) * np.exp(-((s - 6.0) / 2.9) ** 2)
            col_u = (
                0.112 * s
                - 0.36 * upper_lime_boost
                + 0.08 * (1.0 - v_curve) * np.clip((s - 3.2) / 3.5, 0.0, 1.0)
                + rng.uniform(-0.04, 0.04)
            )
            col_u = np.where((v_curve < 0.18) & (s < 6.8), col_u - 0.12 * (1.0 - v_curve / 0.18), col_u)
            col_u = np.where((s > 6.8) & (v_curve < 0.65), col_u + 0.09 * (s - 6.8), col_u)
            col_u = np.clip(col_u, 0.0, 1.0)
        else:
            col_u = np.clip(0.095 * s + 0.18 * (1.0 - v_curve) + rng.uniform(-0.04, 0.04), 0.0, 1.0)

        lw = rng.uniform(0.38, 0.66)
        base_a = rng.uniform(0.18, 0.33)
        # Slightly lower alpha near core (s < 1.3) so dark charcoal core shadow shows through golden web!
        alpha_arr = base_a * np.clip(0.45 + 0.55 * (s / 1.4), 0.45, 1.0)
        add_line(-s, y, col_u, lw, alpha_arr)

    # ── Population B: Bright Lime-Yellow Upper Crest Arc (225 lines) ─────────
    for _ in range(225):
        s_start = rng.uniform(2.6, 5.2)
        s_end = rng.uniform(7.5, 9.15)
        n_pts = 115
        s = np.linspace(s_start, s_end, n_pts)
        yb, yt = _envelope_bounds(np.clip(s, 0.0, 9.7))
        v = np.clip(rng.uniform(0.68, 0.985), 0.66, 0.99)
        y_base = yb + v * (yt - yb)
        wave = _smooth_noise(rng, n_pts, sigma=11.0, amp=0.072) + _smooth_noise(rng, n_pts, sigma=4.5, amp=0.030)
        y = y_base + wave
        if not recolor:
            col_u = np.clip(0.22 + 0.065 * np.maximum(s - 3.8, 0.0) - 0.14 * (v - 0.68) + rng.uniform(-0.035, 0.035), 0.12, 0.56)
        else:
            col_u = np.clip(0.15 + 0.12 * (s - 2.6) / 6.0, 0.05, 0.85)
        add_line(-s, y, col_u, rng.uniform(0.42, 0.70), rng.uniform(0.22, 0.36))

    # ── Population C: Upper-Left Turbulent Yellow Loops/Arches (120 lines) ───
    for _ in range(120):
        s_start = rng.uniform(0.55, 1.90)
        s_end = rng.uniform(2.9, 6.2)
        n_pts = 130
        s = np.linspace(s_start, s_end, n_pts)
        rise = np.clip((s - s_start) / max(s_end - s_start, 1e-4), 0.0, 1.0)
        y_arch = (
            rng.uniform(0.18, 0.58)
            + rng.uniform(1.18, 2.02) * (1.0 - np.exp(-2.8 * rise))
            + 0.22 * np.maximum(s - 3.6, 0.0)
        )
        freq = rng.uniform(3.4, 6.8)
        phase = rng.uniform(0, 6.28)
        bump = np.exp(-((s - rng.uniform(1.85, 3.35)) / rng.uniform(0.60, 1.25)) ** 2)
        wave = (
            _smooth_noise(rng, n_pts, sigma=4.0, amp=0.14)
            + 0.15 * np.sin(freq * s + phase) * (0.45 + 0.55 * bump)
            + rng.uniform(0.06, 0.32) * bump
        )
        y = y_arch + wave
        if not recolor:
            col_u = np.clip(0.03 + 0.075 * np.maximum(s - 1.8, 0.0) + rng.uniform(-0.035, 0.035), 0.0, 0.44)
        else:
            col_u = np.clip(0.08 + 0.11 * s + rng.uniform(-0.05, 0.05), 0.0, 0.65)
        add_line(-s, y, col_u, rng.uniform(0.36, 0.58), rng.uniform(0.15, 0.27))

    # ── Population D: Iconic Bright Yellow Central Filament & Hook (130 lines) ─
    sk_f = np.array([0.0, 0.6, 1.2, 1.65, 2.15, 2.9, 3.6, 4.15, 4.75, 5.3, 5.7, 5.95, 6.18, 6.58])
    yk_f = np.array([-0.02, -0.05, 0.03, 0.12, -0.15, -0.23, -0.32, -0.37, -0.30, -0.07, 0.24, 0.60, 0.96, 1.26])
    for i in range(130):
        s_start = rng.uniform(0.18, 1.10)
        s_end = rng.uniform(5.85, 6.72) if i < 75 else rng.uniform(4.7, 6.38)
        n_pts = 150
        s = np.linspace(s_start, s_end, n_pts)
        y_center = np.interp(s, sk_f, yk_f)
        sig_bundle = (
            0.030
            + 0.068 * np.exp(-((s - 0.8) / 0.75) ** 2)
            + 0.14 * np.clip((s - 5.65) / 0.85, 0.0, 1.0) ** 1.4
        )
        offset = rng.normal(0.0, 1.0) * sig_bundle
        wiggle = _smooth_noise(rng, n_pts, sigma=7.0, amp=0.024) + 0.015 * np.sin(5.2 * s + rng.uniform(0, 6.28))
        hook_mask = np.clip((s - 5.65) / 0.55, 0.0, 1.0)
        wiggle += hook_mask * (_smooth_noise(rng, n_pts, sigma=2.8, amp=0.085))
        y = y_center + offset + wiggle

        if not recolor:
            col_u = np.clip(0.0 + 0.055 * np.maximum(s - 3.8, 0.0) + 0.34 * (hook_mask ** 1.25) + rng.uniform(-0.02, 0.02), 0.0, 0.68)
        else:
            col_u = np.clip(0.02 + 0.10 * (s / 6.5) + 0.35 * hook_mask, 0.0, 0.85)

        lw = rng.uniform(0.50, 0.90) if i < 75 else rng.uniform(0.38, 0.62)
        alpha = rng.uniform(0.24, 0.42) if i < 75 else rng.uniform(0.18, 0.30)
        add_line(-s, y, col_u, lw, alpha)

    # ── Population E: Rich Saturated Emerald-Teal Right-Side Plume (420 lines)
    for i in range(420):
        s_start = rng.uniform(2.8, 5.8)
        s_end = rng.uniform(8.3, 9.75)
        n_pts = 115
        s = np.linspace(s_start, s_end, n_pts)
        yb, yt = _envelope_bounds(np.clip(s, 0.0, 9.7))
        v = np.clip(0.42 + 0.21 * rng.standard_normal(), 0.06, 0.72)
        y_base = yb + v * (yt - yb)
        wave = (
            _smooth_noise(rng, n_pts, sigma=11.0, amp=0.10)
            + _smooth_noise(rng, n_pts, sigma=4.0, amp=0.042)
        )
        y = y_base + wave
        if not recolor:
            col_u = np.clip(0.62 + 0.095 * (s - 5.4) + 0.12 * (0.48 - v) + rng.uniform(-0.045, 0.045), 0.50, 1.0)
        else:
            col_u = np.clip(0.52 + 0.095 * (s - 4.8) + rng.uniform(-0.05, 0.05), 0.38, 1.0)
        add_line(-s, y, col_u, rng.uniform(0.38, 0.68), rng.uniform(0.18, 0.33))

    # ── Population F: Delicate Core Hairlines & Bottom Wisps (130 lines) ─────
    for i in range(75):
        s_start = rng.uniform(0.05, 0.32)
        s_end = rng.uniform(1.1, 2.8)
        n_pts = 80
        s = np.linspace(s_start, s_end, n_pts)
        angle = rng.uniform(-0.46, 0.42)
        y_base = rng.uniform(-0.14, 0.08) + angle * s * rng.uniform(0.75, 1.15)
        wave = _smooth_noise(rng, n_pts, sigma=5.0, amp=0.06) * np.clip(s / 1.0, 0.15, 1.0)
        y = y_base + wave
        if not recolor:
            col_u = np.clip(0.02 + 0.06 * np.maximum(s - 1.2, 0.0) + rng.uniform(-0.02, 0.04), 0.0, 0.30)
        else:
            col_u = np.clip(0.05 + 0.12 * s, 0.0, 0.45)
        add_line(-s, y, col_u, rng.uniform(0.28, 0.46), rng.uniform(0.18, 0.30))

    for _ in range(55):
        s_start = rng.uniform(1.3, 3.2)
        s_end = rng.uniform(5.2, 8.2)
        n_pts = 95
        s = np.linspace(s_start, s_end, n_pts)
        yb, _ = _envelope_bounds(np.clip(s, 0.0, 9.7))
        dip = rng.uniform(-0.12, 0.16)
        wave = _smooth_noise(rng, n_pts, sigma=8.5, amp=0.07)
        y = yb + dip + wave
        if not recolor:
            col_u = np.clip(0.32 + 0.08 * (s - 3.0) + rng.uniform(-0.04, 0.04), 0.24, 0.72)
        else:
            col_u = np.clip(0.35 + 0.08 * (s - 2.5) + rng.uniform(-0.05, 0.05), 0.22, 0.90)
        add_line(-s, y, col_u, rng.uniform(0.32, 0.54), rng.uniform(0.16, 0.28))

    all_segs = np.concatenate(segments, axis=0)
    all_cols = np.concatenate(colors, axis=0)
    all_lws = np.concatenate(lws, axis=0)
    return all_segs, all_cols, all_lws


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, tint_rgb, recolor = _get_colormaps()
    rng = np.random.default_rng(20260403)

    # Exact aspect & data limits matched to lib1_08753_p02.png (1120x785, AR=1.427)
    x_left, x_right = 0.50, -9.50
    y_bot, y_top = -1.50, 4.50

    fig = plt.figure(figsize=(8.0, 8.0 / 1.4268), facecolor="#FFFFFF")
    ax = fig.add_axes([0.049, 0.162, 0.908, 0.777])

    # Layer 1: Grayscale continuum density field (black core + soft diffuse cloud)
    bg_rgb = _build_background_field(x_left, x_right, y_bot, y_top, tint_rgb=tint_rgb)
    ax.imshow(
        bg_rgb,
        extent=[x_left, x_right, y_bot, y_top],
        origin="lower",
        aspect="equal",
        interpolation="bilinear",
        zorder=1,
    )

    # Layer 2: Dense multi-population jet streamline bundle
    segs, cols, lws = _generate_streamlines(rng, cmap, recolor)
    lc = LineCollection(segs, colors=cols, linewidths=lws, capstyle="round", joinstyle="round", zorder=2)
    ax.add_collection(lc)

    # Layer 3: Subtle semi-transparent charcoal core overlay so dark core & olive-gold web show through!
    if not recolor:
        nx_c, ny_c = 280, 180
        xc = np.linspace(x_left, x_right, nx_c)
        yc = np.linspace(y_bot, y_top, ny_c)
        Xc, Yc = np.meshgrid(xc, yc)
        r2_ov_core = ((Xc - 0.0) / 0.25) ** 2 + (Yc / 0.13) ** 2
        ov_core = 0.92 * np.exp(-0.5 * (r2_ov_core ** 1.3))
        Sc = np.clip(-Xc, -0.5, 10.0)
        ov_neck = 0.36 * np.exp(-0.5 * ((Yc + 0.06 + 0.06 * np.clip(Sc / 1.5, 0, 1)) / (0.20 + 0.26 * np.clip(Sc / 1.5, 0, 1))) ** 2) * np.exp(-((Sc - 0.45) / 0.85) ** 2)
        ov_a = np.clip(ov_core + ov_neck, 0.0, 0.96)
        ov_rgba = np.zeros((ny_c, nx_c, 4), dtype=float)
        ov_rgba[..., :3] = 0.03
        ov_rgba[..., 3] = ov_a
        ax.imshow(
            ov_rgba,
            extent=[x_left, x_right, y_bot, y_top],
            origin="lower",
            aspect="equal",
            interpolation="bilinear",
            zorder=3,
        )

    # Axis limits & exact ticks matching reference
    ax.set_xlim(x_left, x_right)
    ax.set_ylim(y_bot, y_top)
    ax.set_aspect("equal")

    ax.set_xticks([0, -2, -4, -6, -8])
    ax.set_xticklabels(["0", "−2", "−4", "−6", "−8"], fontsize=11.5, color="#111111")
    ax.set_xlabel("横向偏移 (mas)", fontsize=12, color="#111111", labelpad=6)

    ax.set_yticks([-1, 0, 1, 2, 3, 4])
    ax.set_yticklabels([])

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, color="#111111", pad=5)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.95)
        spine.set_color("#111111")

    # Panel label 'b' at top-left inside frame
    ax.text(
        0.012,
        0.972,
        "b",
        transform=ax.transAxes,
        fontsize=15.5,
        fontweight="bold",
        va="top",
        ha="left",
        color="#111111",
        zorder=10,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.08)
    plt.close(fig)


if __name__ == "__main__":
    main()
