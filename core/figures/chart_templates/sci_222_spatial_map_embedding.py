# -*- coding: utf-8 -*-
"""1:1 replication of d00222: Six-panel UMAP manifold feature coloring plot."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colormap():
    """Return active colormap: original viridis by default, theme-shifted when requested."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if env_cmap and env_cmap.lower() != "viridis":
            return plt.get_cmap(env_cmap)
        # Default reference is already viridis; derive a high-contrast theme colormap
        # from the requested discrete palette so theme recolor visibly transforms the figure.
        if len(pal) >= 4:
            stops = [pal[1], pal[3], pal[0], pal[2]]
        elif len(pal) >= 2:
            stops = [pal[0], pal[-1]]
        else:
            return plt.get_cmap("plasma")
        return mcolors.LinearSegmentedColormap.from_list("nma_theme_cmap", stops, N=256)

    if env_cmap:
        if env_cmap.lower() == "viridis":
            return plt.get_cmap("viridis")
        return plt.get_cmap(env_cmap)

    return plt.get_cmap("viridis")


def _sample_aniso_gaussian(rng, n, cx, cy, sx, sy, theta_deg=0.0):
    """Sample 2D points from an oriented anisotropic Gaussian lobe."""
    t = np.deg2rad(theta_deg)
    u = rng.normal(0.0, sx, size=n)
    v = rng.normal(0.0, sy, size=n)
    ct, st = np.cos(t), np.sin(t)
    x = cx + u * ct - v * st
    y = cy + u * st + v * ct
    return x, y


def _sample_curved_ridge(rng, n, p0, p1, p2, w_start, w_end):
    """Sample points along a quadratic Bezier ridge (tails, bridges, horns)."""
    s = rng.uniform(0.0, 1.0, size=n)
    omt = 1.0 - s
    bx = omt * omt * p0[0] + 2.0 * omt * s * p1[0] + s * s * p2[0]
    by = omt * omt * p0[1] + 2.0 * omt * s * p1[1] + s * s * p2[1]
    # Tangent for perpendicular jitter
    tx = 2.0 * omt * (p1[0] - p0[0]) + 2.0 * s * (p2[0] - p1[0])
    ty = 2.0 * omt * (p1[1] - p0[1]) + 2.0 * s * (p2[1] - p1[1])
    norm = np.hypot(tx, ty) + 1e-9
    nx, ny = -ty / norm, tx / norm
    w = w_start * omt + w_end * s
    jitter = rng.normal(0.0, w, size=n)
    return bx + nx * jitter, by + ny * jitter


def _generate_manifold(n_total=56000, seed=202604):
    """Generate synthetic 2D two-lobe UMAP manifold matching the reference silhouette."""
    rng = np.random.default_rng(seed)

    # Components: (weight, cx, cy, sx, sy, theta_deg)
    lobes = [
        # --- Left hemisphere lobe (broad, rounded brain hemisphere) ---
        (0.125, -0.52,  0.12, 0.210, 0.235,  12.0),  # main outer-left body
        (0.100, -0.31,  0.05, 0.145, 0.225,  -8.0),  # inner-left dense column
        (0.068, -0.71,  0.02, 0.130, 0.175,  18.0),  # far-left full rounded cheek
        (0.052, -0.45,  0.42, 0.155, 0.115,  -6.0),  # upper-left shoulder dome
        (0.028, -0.41,  0.58, 0.088, 0.098,  -4.0),  # top-left sub-crest
        (0.015, -0.37,  0.74, 0.052, 0.068,   8.0),  # feathery top-left tip
        (0.046, -0.60, -0.24, 0.135, 0.118, -22.0),  # lower-left belly
        (0.036, -0.45, -0.30, 0.112, 0.110,   8.0),  # lower-left inner anchor
        (0.026, -0.74, -0.28, 0.085, 0.068,  12.0),  # lower-left corner nub
        (0.028, -0.46,  0.18, 0.085, 0.085,  -5.0),  # dense inner-left knot 1
        (0.022, -0.30,  0.00, 0.075, 0.082,  16.0),  # dense inner-left knot 2

        # --- Central sparse canyon / bridge ---
        (0.024, -0.09,  0.04, 0.105, 0.200,   4.0),  # soft diffuse central bridge
        (0.014, -0.08, -0.24, 0.075, 0.090, -12.0),  # lower central filament

        # --- Right hemisphere lobe (broad, ruffled, signature horn + J-tail) ---
        (0.105,  0.34,  0.17, 0.195, 0.205, -10.0),  # main upper-right core
        (0.078,  0.51,  0.06, 0.160, 0.190,  14.0),  # mid-right bulk
        (0.050,  0.16,  0.05, 0.120, 0.178,   8.0),  # inner-right flank facing canyon
        (0.054,  0.24, -0.25, 0.140, 0.132, -16.0),  # lower-central dense pocket
        (0.042,  0.52, -0.15, 0.130, 0.108,  20.0),  # lower-right flank
        (0.030,  0.33,  0.48, 0.105, 0.132,  -8.0),  # rising upper-right neck
        (0.018,  0.37,  0.72, 0.062, 0.095,  -6.0),  # tall upper spire / horn
        (0.024,  0.67,  0.34, 0.105, 0.072,  16.0),  # upper-right shoulder wing
        (0.014,  0.80,  0.38, 0.062, 0.045,  22.0),  # upper-right horn tip
        (0.024,  0.75,  0.05, 0.115, 0.060,  -4.0),  # horizontal far-right spur
        (0.011,  0.89,  0.07, 0.054, 0.038, -10.0),  # extreme right lacy tip
        (0.020,  0.34,  0.34, 0.070, 0.074,  10.0),  # dense right-top knot
        (0.018,  0.23, -0.29, 0.070, 0.068,  -8.0),  # dense lower-mid knot
    ]

    # Curved ridges for signature tails and connectors
    ridges = [
        # Left lobe bottom teardrop hook tail
        (0.022, (-0.43, -0.34), (-0.40, -0.53), (-0.34, -0.62), 0.056, 0.028),
        # Right lobe sweeping J-hook bottom tail
        (0.034, (0.28, -0.35), (0.48, -0.62), (0.31, -0.82), 0.082, 0.034),
        (0.014, (0.37, -0.76), (0.29, -0.86), (0.20, -0.83), 0.034, 0.024),
        # Thin bridge arching near bottom-center
        (0.009, (-0.24, -0.42), (-0.05, -0.50), (0.14, -0.40), 0.046, 0.052),
        # Upper-right delicate antler bridge
        (0.009, (0.44, 0.56), (0.59, 0.45), (0.74, 0.36), 0.036, 0.030),
        # Lower-right jagged fringe curl
        (0.012, (0.59, -0.14), (0.69, -0.26), (0.56, -0.38), 0.042, 0.026),
        # Left upper-right crest wisp
        (0.007, (-0.38, 0.62), (-0.33, 0.76), (-0.30, 0.84), 0.030, 0.018),
        # Tall right spire top wisp
        (0.006, (0.37, 0.68), (0.42, 0.82), (0.37, 0.90), 0.030, 0.018),
    ]

    xs, ys = [], []
    w_sum = sum(l[0] for l in lobes) + sum(r[0] for r in ridges)
    n_main = int(n_total * 0.980)

    for w, cx, cy, sx, sy, th in lobes:
        k = max(10, int(round(n_main * w / w_sum)))
        x, y = _sample_aniso_gaussian(rng, k, cx, cy, sx, sy, th)
        xs.append(x)
        ys.append(y)

    for w, p0, p1, p2, ws, we in ridges:
        k = max(10, int(round(n_main * w / w_sum)))
        x, y = _sample_curved_ridge(rng, k, p0, p1, p2, ws, we)
        xs.append(x)
        ys.append(y)

    x = np.concatenate(xs)
    y = np.concatenate(ys)

    # Organic multi-scale flow warp to break smooth Gaussian silhouettes
    dx = (
        0.034 * np.sin(3.4 * y + 0.5)
        + 0.020 * np.cos(6.7 * x - 4.1 * y)
        + 0.012 * np.sin(11.3 * y + 5.2 * x)
    )
    dy = (
        0.032 * np.cos(3.1 * x - 0.3)
        + 0.020 * np.sin(6.3 * y + 3.8 * x)
        + 0.012 * np.cos(10.8 * x - 5.9 * y)
    )
    x = x + dx
    y = y + dy

    # Carve a natural light vertical valley between the two lobes near x ~ -0.09
    dist_canyon = np.abs(x - (-0.088 + 0.036 * np.sin(2.4 * y)))
    in_canyon = (dist_canyon < 0.062) & (y > -0.35) & (y < 0.65)
    keep_prob = np.where(in_canyon, 0.34 + 0.66 * (dist_canyon / 0.062) ** 1.3, 1.0)
    bridge_boost = 0.28 * np.exp(-((x + 0.09) / 0.11) ** 2 - ((y + 0.06) / 0.20) ** 2)
    keep_prob = np.clip(keep_prob + bridge_boost, 0.0, 1.0)
    keep_mask = rng.uniform(0.0, 1.0, size=len(x)) < keep_prob
    x = x[keep_mask]
    y = y[keep_mask]

    # Add delicate wispy peripheral halo & a few isolated satellite specks
    n_halo = n_total - len(x)
    if n_halo > 0:
        pick = rng.integers(0, len(x), size=max(0, n_halo - 12))
        hx = x[pick] + rng.normal(0.0, 0.036, size=len(pick))
        hy = y[pick] + rng.normal(0.0, 0.036, size=len(pick))
        sx_out = np.array([0.08, 0.11, -0.05, 0.48, 0.50, -0.62, 0.89, 0.26, 0.30, 0.74, -0.22, 0.62])
        sy_out = np.array([-0.96, -0.95, -0.89, -0.93, -0.92, -0.58, -0.22, -0.97, -0.96, 0.55, 0.72, -0.54])
        x = np.concatenate([x, hx, sx_out])
        y = np.concatenate([y, hy, sy_out])

    # Normalize cleanly to roughly x in [-0.97, 0.97], y in [-0.96, 0.96]
    x = x - 0.5 * (np.percentile(x, 0.4) + np.percentile(x, 99.6))
    y = y - 0.5 * (np.percentile(y, 0.4) + np.percentile(y, 99.6))
    scale_x = 0.97 / (np.percentile(np.abs(x), 99.7) + 1e-6)
    scale_y = 0.95 / (np.percentile(np.abs(y), 99.7) + 1e-6)
    x = x * scale_x
    y = y * scale_y

    return x, y


def _gauss2d(x, y, cx, cy, sx, sy, amp=1.0):
    return amp * np.exp(-0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2))


def _with_dropout(rng, base, noise_std=0.14, drop_rate=0.16, drop_scale=0.35, clip_hi=0.96):
    """Apply realistic single-channel speckle variance and dropout like real feature UMAPs."""
    # Add spatially varying micro-speckle
    val = base + rng.normal(0.0, noise_std, size=base.shape)
    # Random dropout pulls a fraction of points toward low values
    drop_mask = rng.uniform(0.0, 1.0, size=base.shape) < drop_rate
    val[drop_mask] *= rng.uniform(0.0, drop_scale, size=drop_mask.sum())
    # Small fraction of high-tail bursts in active areas
    burst = (base > 0.35) & (rng.uniform(0.0, 1.0, size=base.shape) < 0.08)
    val[burst] += rng.uniform(0.05, 0.16, size=burst.sum())
    return np.clip(val, 0.0, clip_hi)


def _compute_feature_fields(x, y, seed=4242):
    """Compute six distinct spatial feature fields matching the 6 reference panels."""
    rng = np.random.default_rng(seed)

    # Panel 1 (row 0, col 0): 特征 F1 (ref: WIF1)
    # Broad pastel sage-green left lobe + teal bottom-left tail; rich muted purple right lobe
    f1 = (
        0.04
        + _gauss2d(x, y, -0.50, 0.14, 0.42, 0.46, 0.68)
        + _gauss2d(x, y, -0.66, -0.10, 0.26, 0.30, 0.16)
        + _gauss2d(x, y, -0.37, -0.56, 0.16, 0.22, 0.44)
        + _gauss2d(x, y, -0.37, 0.58, 0.19, 0.20, 0.22)
        - _gauss2d(x, y,  0.34, 0.18, 0.38, 0.40, 0.18)
        - _gauss2d(x, y,  0.26, -0.30, 0.28, 0.30, 0.16)
        + _gauss2d(x, y,  0.76, 0.12, 0.18, 0.24, 0.14)
    )
    f1 = _with_dropout(rng, np.clip(f1, 0.02, 0.78), noise_std=0.10, drop_rate=0.14, drop_scale=0.32, clip_hi=0.84)

    # Panel 2 (row 0, col 1): 特征 F2 (ref: GRM3)
    # Brighter broad green left lobe + subtle blue-teal right shoulder spur
    f2 = (
        0.04
        + _gauss2d(x, y, -0.52, 0.08, 0.44, 0.48, 0.72)
        + _gauss2d(x, y, -0.66, -0.14, 0.28, 0.32, 0.16)
        + _gauss2d(x, y, -0.37, -0.54, 0.16, 0.22, 0.44)
        + _gauss2d(x, y, -0.36, 0.54, 0.20, 0.20, 0.20)
        + _gauss2d(x, y,  0.72, 0.18, 0.26, 0.26, 0.28)
        - _gauss2d(x, y,  0.26, -0.32, 0.28, 0.30, 0.16)
    )
    f2 = _with_dropout(rng, np.clip(f2, 0.02, 0.80), noise_std=0.10, drop_rate=0.13, drop_scale=0.34, clip_hi=0.86)

    # Panel 3 (row 1, col 0): 指标 M1 (ref: TNC)
    # Deep muted purple left lobe; broad lush green right lobe + teal-green bottom J-tail
    m1 = (
        0.03
        + _gauss2d(x, y,  0.38,  0.10, 0.44, 0.48, 0.64)
        + _gauss2d(x, y,  0.56, -0.06, 0.28, 0.32, 0.16)
        + _gauss2d(x, y,  0.32,  0.56, 0.20, 0.24, 0.38)
        + _gauss2d(x, y,  0.34, -0.60, 0.20, 0.30, 0.48)
        + _gauss2d(x, y,  0.22, -0.22, 0.22, 0.24, 0.18)
        - _gauss2d(x, y, -0.52,  0.08, 0.36, 0.40, 0.18)
        + _gauss2d(x, y, -0.36, -0.56, 0.14, 0.18, 0.24)
    )
    m1 = _with_dropout(rng, np.clip(m1, 0.01, 0.78), noise_std=0.10, drop_rate=0.14, drop_scale=0.28, clip_hi=0.84)

    # Panel 4 (row 1, col 1): 指标 M2 (ref: GFAP)
    # Mixed dusty slate-teal left lobe; lush broad green right lobe with soft yellow-green lower-mid core
    m2 = (
        0.14
        + _gauss2d(x, y, -0.30,  0.14, 0.30, 0.40, 0.26)
        - _gauss2d(x, y, -0.74, -0.02, 0.24, 0.38, 0.18)
        + _gauss2d(x, y,  0.36,  0.04, 0.42, 0.44, 0.48)
        + _gauss2d(x, y,  0.24, -0.28, 0.24, 0.24, 0.28)
        + _gauss2d(x, y,  0.56,  0.02, 0.28, 0.28, 0.20)
        + _gauss2d(x, y,  0.32,  0.58, 0.22, 0.24, 0.28)
        - _gauss2d(x, y,  0.34, -0.78, 0.18, 0.20, 0.26)
    )
    m2 = _with_dropout(rng, np.clip(m2, 0.02, 0.82), noise_std=0.11, drop_rate=0.15, drop_scale=0.38, clip_hi=0.88)

    # Panel 5 (row 2, col 0): 信号 S1 (ref: SLC6A11)
    # Moderate slate-teal upper-left; broad bright green hotspot in UPPER-right lobe; muted lower-right
    s1 = (
        0.07
        + _gauss2d(x, y, -0.40,  0.24, 0.30, 0.30, 0.32)
        + _gauss2d(x, y, -0.36, -0.56, 0.16, 0.20, 0.36)
        - _gauss2d(x, y, -0.68, -0.18, 0.26, 0.30, 0.16)
        + _gauss2d(x, y,  0.40,  0.28, 0.34, 0.32, 0.66)
        + _gauss2d(x, y,  0.66,  0.06, 0.26, 0.26, 0.50)
        + _gauss2d(x, y,  0.54, -0.18, 0.22, 0.22, 0.32)
        + _gauss2d(x, y,  0.32,  0.62, 0.20, 0.22, 0.36)
        - _gauss2d(x, y,  0.24, -0.40, 0.28, 0.30, 0.20)
        - _gauss2d(x, y,  0.32, -0.76, 0.22, 0.22, 0.22)
    )
    s1 = _with_dropout(rng, np.clip(s1, 0.02, 0.82), noise_std=0.10, drop_rate=0.14, drop_scale=0.34, clip_hi=0.88)

    # Panel 6 (row 2, col 1): 信号 S2 (ref: CCDC85A)
    # Almost completely muted deep purple EXCEPT crisp lush green bottom-right J-hook tail!
    s2 = (
        0.03
        + _gauss2d(x, y,  0.36, -0.68, 0.19, 0.26, 0.72)
        + _gauss2d(x, y,  0.26, -0.40, 0.22, 0.24, 0.38)
        + _gauss2d(x, y,  0.50,  0.00, 0.28, 0.30, 0.22)
        + _gauss2d(x, y,  0.26,  0.38, 0.24, 0.26, 0.10)
        - _gauss2d(x, y, -0.50,  0.04, 0.42, 0.46, 0.16)
    )
    s2 = _with_dropout(rng, np.clip(s2, 0.01, 0.82), noise_std=0.10, drop_rate=0.16, drop_scale=0.28, clip_hi=0.88)

    return [
        ("特征 F1", f1),
        ("特征 F2", f2),
        ("指标 M1", m1),
        ("指标 M2", m2),
        ("信号 S1", s1),
        ("信号 S2", s2),
    ]


def build_figure(out_png: Path):
    """Build and save the 6-panel UMAP feature coloring figure."""
    cmap = _resolve_colormap()
    x, y = _generate_manifold(n_total=56000, seed=202604)
    panels = _compute_feature_fields(x, y, seed=4242)

    # Shuffle draw order so overlapping points intermix naturally
    order_rng = np.random.default_rng(777)
    perm = order_rng.permutation(len(x))
    xp, yp = x[perm], y[perm]

    # Exact reference canvas aspect ratio: 1068 / 1310 = 0.8153
    fig_w, fig_h = 6.80, 8.34
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 3 rows x 2 cols matching exact reference cloud width/height ratio (~1.34:1)
    col_x0 = [0.052, 0.502]
    col_w = 0.432
    row_y0 = [0.664, 0.358, 0.052]
    row_h = 0.264

    for idx, (title, vals) in enumerate(panels):
        r = idx // 2
        c = idx % 2
        ax = fig.add_axes([col_x0[c], row_y0[r], col_w, row_h])
        ax.set_facecolor("#FFFFFF")

        vp = vals[perm]
        ax.scatter(
            xp,
            yp,
            c=vp,
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=0.40,
            alpha=0.38,
            linewidths=0.0,
            edgecolors="none",
            rasterized=True,
        )
        ax.set_xlim(-1.02, 1.02)
        ax.set_ylim(-1.02, 1.02)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_axis_off()

        ax.set_title(
            title,
            fontsize=15.5,
            fontweight="normal",
            color="#111111",
            pad=2.5,
        )

    # Panel identifier 'D' at top-left matching the reference
    fig.text(
        0.044,
        0.955,
        "D",
        fontsize=25.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Vertical colorbar positioned along the right margin between row 1 (M2) and row 2 (S2)
    cb_x, cb_y, cb_w, cb_h = 0.928, 0.326, 0.017, 0.104
    cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        origin="lower",
        extent=[0, 1, 0, 1],
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    fig.text(
        cb_x + cb_w * 0.5,
        cb_y + cb_h + 0.007,
        "高",
        fontsize=11.5,
        color="#111111",
        ha="center",
        va="bottom",
    )
    fig.text(
        cb_x + cb_w * 0.5,
        cb_y - 0.008,
        "低",
        fontsize=11.5,
        color="#111111",
        ha="center",
        va="top",
    )

    # Add an invisible anchor patch spanning the full figure rectangle so bbox_inches='tight'
    # preserves exact 1068:1310 aspect ratio and native publication whitespace.
    anchor = mpatches.Rectangle(
        (0.012, 0.012),
        0.976,
        0.976,
        transform=fig.transFigure,
        fill=False,
        edgecolor="none",
        linewidth=0.0,
    )
    fig.patches.append(anchor)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
