# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _build_colors():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(pal_env or cus_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_list = [matplotlib.colors.to_hex(cmap(v)) for v in (0.20, 0.40, 0.60, 0.80, 0.92)]
        theme = {
            "cmap": cmap,
            "e_cmap": cmap,
            "seg": c_list[0],
            "track_acc": c_list[3],
            "track_anc": c_list[1],
            "track_fp": c_list[2],
            "n1": c_list[4],
            "n2": c_list[2],
            "n3": c_list[0],
            "nB": c_list[3],
            "nC": c_list[1],
            "nD": c_list[0],
            "stripe_f": c_list[4],
            "diag_bg": "#06060D",
        }
        return theme

    if recolor:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = (list(pal) * 3)[:6]
        stops = ["#080812"] + list(pal[:5])
        cmap = LinearSegmentedColormap.from_list("nma_recolor_hic", stops, N=512)
        theme = {
            "cmap": cmap,
            "e_cmap": cmap,
            "seg": pal[0],
            "track_acc": pal[2 % len(pal)],
            "track_anc": pal[1 % len(pal)],
            "track_fp": pal[3 % len(pal)],
            "n1": pal[4 % len(pal)],
            "n2": pal[2 % len(pal)],
            "n3": pal[0],
            "nB": pal[3 % len(pal)],
            "nC": pal[1 % len(pal)],
            "nD": pal[0],
            "stripe_f": pal[4 % len(pal)],
            "diag_bg": "#06060D",
        }
        return theme

    # Exact Cell Fig 1 Hi-C / Micro-C palette:
    # black -> dark indigo -> royal blue -> electric cyan -> yellow-green -> orange -> red -> neon magenta
    hic_stops = [
        (0.00, "#000000"),
        (0.04, "#04030A"),
        (0.11, "#0B0D5C"),
        (0.20, "#0A28A8"),
        (0.31, "#134BD0"),
        (0.44, "#15B5DC"),
        (0.56, "#46DF86"),
        (0.67, "#E8EB36"),
        (0.77, "#F5861D"),
        (0.86, "#EA1F2E"),
        (0.95, "#EF1ED4"),
        (1.00, "#F72BE2"),
    ]
    cmap = LinearSegmentedColormap.from_list("cell_hic_exact", hic_stops, N=512)
    e_cmap = LinearSegmentedColormap.from_list(
        "cell_e_spot",
        [(0.0, "#04030A"), (0.14, "#16124A"), (0.38, "#6E2380"), (0.65, "#DA4238"), (0.86, "#F59C2E"), (1.0, "#FDF274")],
        N=256,
    )
    return {
        "cmap": cmap,
        "e_cmap": e_cmap,
        "seg": "#060B81",
        "track_acc": "#C0318A",
        "track_anc": "#46229C",
        "track_fp": "#3C96E0",
        "n1": "#F5B84B",
        "n2": "#EC7A5C",
        "n3": "#8E52B4",
        "nB": "#EB736B",
        "nC": "#8B5CB0",
        "nD": "#9D6EC8",
        "stripe_f": "#EF1ED4",
        "diag_bg": "#04030A",
    }


def _gen_matrix_a(rng, n=320):
    """State 1 full locus high-resolution contact matrix."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - y).astype(float)

    # Strong diagonal with fine modulation
    mat = 31.0 * np.exp(-d / 2.6)

    # Parallel periodic sliding stripes fading slowly off-diagonal (vivid pink-magenta like original A)
    period = 11.2
    phase = np.cos(2.0 * np.pi * d / period)
    stripes = np.clip((phase - 0.30) / 0.70, 0.0, 1.0) ** 1.65
    mat += 21.5 * stripes * np.exp(-d / 52.0)

    # Dense nanoscale domain (9% to 59% of locus)
    dom_lo, dom_hi = int(0.09 * n), int(0.59 * n)
    yy, xx = y[dom_lo:dom_hi, dom_lo:dom_hi], x[dom_lo:dom_hi, dom_lo:dom_hi]
    dd = np.abs(xx - yy)
    env = np.exp(-((yy - 0.34 * n) ** 2 + (xx - 0.34 * n) ** 2) / (2.0 * (0.21 * n) ** 2))
    sub_grid = 0.62 + 0.38 * np.sin(2.0 * np.pi * xx / 16.0) * np.sin(2.0 * np.pi * yy / 16.0)
    sub_fine = 0.60 + 0.40 * np.cos(2.0 * np.pi * dd / 11.2)
    mat[dom_lo:dom_hi, dom_lo:dom_hi] += 13.5 * env * sub_grid * sub_fine * np.exp(-dd / 115.0)

    # Promoter core sub-region (61% to 71.5%)
    p_lo, p_hi = int(0.61 * n), int(0.715 * n)
    mat[p_lo:p_hi, p_lo:p_hi] += 12.0 * np.exp(-np.abs(x[p_lo:p_hi, p_lo:p_hi] - y[p_lo:p_hi, p_lo:p_hi]) / 30.0)

    # Local bright clusters along diagonal
    for center, amp, sig in [(0.11, 18, 7), (0.20, 16, 8), (0.31, 14, 9), (0.42, 16, 10), (0.50, 14, 9), (0.65, 18, 8), (0.72, 16, 7), (0.83, 14, 8)]:
        c = int(center * n)
        g = amp * np.exp(-((x - c) ** 2 + (y - c) ** 2) / (2.0 * sig ** 2))
        mat += g

    # Bright anchor stripes (CTCF at 0.10, core peaks at 0.25, 0.46, 0.66, 0.72)
    for pos, amp, width in [(0.10, 8.0, 2.4), (0.25, 4.2, 2.0), (0.46, 5.2, 2.2), (0.58, 3.6, 2.0), (0.66, 6.2, 2.4), (0.72, 7.2, 2.5)]:
        c = int(pos * n)
        prof = amp * np.exp(-((np.arange(n) - c) ** 2) / (2.0 * width ** 2))
        mat += prof[:, None] * np.exp(-d / 180.0)
        mat += prof[None, :] * np.exp(-d / 180.0)

    # Weak far corner contacts between CTCF/anchor & promoter
    for r, c, amp, s in [(0.10, 0.66, 10.0, 6.0), (0.10, 0.72, 8.5, 5.5), (0.24, 0.66, 6.5, 7.0), (0.38, 0.66, 8.0, 7.5)]:
        ry, cx = int(r * n), int(c * n)
        blob = amp * np.exp(-((y - ry) ** 2 + (x - cx) ** 2) / (2.0 * s ** 2))
        mat += blob + blob.T

    # Upper-right weak signal extending along the segment
    ur_lo = int(0.70 * n)
    mat[ur_lo:, ur_lo:] += 5.5 * np.exp(-np.abs(x[ur_lo:, ur_lo:] - y[ur_lo:, ur_lo:]) / 42.0)

    # Rich Micro-C speckled shot noise (authentic warm pink/yellow/cyan sparkles in domain)
    noise_bg = rng.exponential(scale=1.6, size=(n, n)) * (0.22 + 1.55 * np.exp(-d / 85.0))
    dom_sparkle = np.zeros((n, n))
    dom_sparkle[dom_lo:dom_hi, dom_lo:dom_hi] = rng.exponential(scale=3.4, size=(dom_hi - dom_lo, dom_hi - dom_lo))
    mat = mat + noise_bg + dom_sparkle * (rng.random((n, n)) < 0.56)
    mat = 0.5 * (mat + mat.T)

    # Vertical / horizontal mappability & probe boundary dropout lines
    gaps = [18, 42, 76, 108, 134, 159, 186, 212, 240, 268, 294]
    for g_idx in gaps:
        w = rng.integers(1, 3)
        mat[max(0, g_idx - w):g_idx + w, :] *= 0.14
        mat[:, max(0, g_idx - w):g_idx + w] *= 0.14

    return np.clip(mat, 0.0, 27.0)


def _gen_matrix_b(rng, n=320):
    """State 2 full locus contact matrix: strong fixed-spacing sliding bands, dark off-diagonal."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - y).astype(float)

    mat = 30.0 * np.exp(-d / 2.2)

    # Crisp vivid magenta parallel periodic diagonal stripes (nucleosome sliding with fixed spacing)
    period = 11.4
    phase = np.cos(2.0 * np.pi * d / period)
    stripes = np.clip((phase - 0.45) / 0.55, 0.0, 1.0) ** 2.0
    pos_env = 0.78 + 0.45 * np.exp(-((x + y) / 2.0 - 0.25 * n) ** 2 / (2.0 * (0.30 * n) ** 2))
    mat += 26.5 * stripes * np.exp(-d / 36.0) * pos_env

    # Additional faint secondary stripes extending slightly farther
    stripes2 = np.clip((np.cos(2.0 * np.pi * d / period) - 0.35) / 0.65, 0.0, 1.0) ** 2.3
    mat += 7.5 * stripes2 * np.exp(-d / 72.0) * pos_env

    # Very subtle promoter/anchor cross lines
    for pos, amp, width in [(0.10, 4.2, 2.0), (0.65, 2.8, 2.0), (0.72, 2.5, 1.8)]:
        c = int(pos * n)
        prof = amp * np.exp(-((np.arange(n) - c) ** 2) / (2.0 * width ** 2))
        mat += prof[:, None] * np.exp(-d / 120.0)
        mat += prof[None, :] * np.exp(-d / 120.0)

    # Sparse speckled background
    sparkle = rng.exponential(scale=1.6, size=(n, n)) * (rng.random((n, n)) < (0.06 + 0.35 * np.exp(-d / 45.0)))
    mat = mat + sparkle
    mat = 0.5 * (mat + mat.T)

    gaps = [18, 42, 76, 108, 134, 159, 186, 212, 240, 268, 294]
    for g_idx in gaps:
        w = rng.integers(1, 3)
        mat[max(0, g_idx - w):g_idx + w, :] *= 0.16
        mat[:, max(0, g_idx - w):g_idx + w] *= 0.16

    return np.clip(mat, 0.0, 27.0)


def _gen_matrix_c(rng, n=160):
    """State 1 zoomed core sub-region reconstructed contact matrix."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - y).astype(float)

    mat = 52.0 * np.exp(-d / 3.8)

    # Bead-like bright diagonal segments along the zoomed region
    diag_beads = [0.06, 0.13, 0.21, 0.29, 0.36, 0.43, 0.50, 0.58, 0.65, 0.72, 0.80, 0.87, 0.94]
    for pos in diag_beads:
        c = pos * n
        mat += 24.0 * np.exp(-((x - c) ** 2 + (y - c) ** 2) / (2.0 * 4.8 ** 2))

    # Rich regulatory / feature node contact grid (nodes: minor anchors + A, B, C, D)
    # A (NANOG)~0.42, B (GATA)~0.68, C (OCT4)~0.81, D (KLF)~0.93
    nodes = [0.07, 0.16, 0.24, 0.33, 0.42, 0.68, 0.81, 0.93]
    strong_pairs = [
        # Lower-left cluster rich grid
        (0.07, 0.16, 36), (0.07, 0.24, 24), (0.07, 0.33, 42), (0.07, 0.42, 26),
        (0.16, 0.24, 46), (0.16, 0.33, 48), (0.16, 0.42, 34), (0.16, 0.68, 22),
        (0.24, 0.33, 52), (0.24, 0.42, 46), (0.24, 0.68, 30), (0.24, 0.81, 20),
        (0.33, 0.42, 54), (0.33, 0.68, 44), (0.33, 0.81, 36), (0.33, 0.93, 28),
        (0.42, 0.68, 42), (0.42, 0.81, 34), (0.42, 0.93, 24),
        # Upper-right trio: B-C strong, C-D strong, B-D weak/missing (matching dashed white circles!)
        (0.68, 0.81, 48),
        (0.81, 0.93, 46),
        (0.68, 0.93, 7.5),   # weak/missing contact highlighted by dashed circle!
        # Extra sub-spots matching dense vivid texture of original C
        (0.11, 0.33, 28), (0.20, 0.38, 32), (0.29, 0.47, 36), (0.37, 0.56, 30),
        (0.15, 0.56, 16), (0.23, 0.56, 20), (0.31, 0.72, 24), (0.38, 0.74, 22),
        (0.51, 0.68, 24), (0.56, 0.81, 20), (0.61, 0.74, 22), (0.48, 0.93, 18),
        (0.19, 0.81, 26), (0.19, 0.93, 24), (0.09, 0.68, 24), (0.09, 0.81, 22),
    ]
    # Rich multi-scale jittered bright blobs mimicking organic single-bp reconstruction
    for r, c, amp in strong_pairs:
        ry, cx = r * n, c * n
        sy = rng.uniform(2.8, 4.8)
        sx = rng.uniform(2.8, 4.8)
        blob = amp * 1.25 * np.exp(-((y - ry) ** 2 / (2.0 * sy ** 2) + (x - cx) ** 2 / (2.0 * sx ** 2)))
        mat += blob + blob.T
        if amp >= 24:
            for _ in range(2):
                jy, jx = ry + rng.uniform(-3.0, 3.0), cx + rng.uniform(-3.0, 3.0)
                sub = (amp * 0.55) * np.exp(-((y - jy) ** 2 + (x - jx) ** 2) / (2.0 * rng.uniform(1.6, 2.8) ** 2))
                mat += sub + sub.T

    # Diffuse low-level blue halo around main interaction axes
    for pos in nodes:
        c = pos * n
        mat += 6.2 * np.exp(-((x - c) ** 2) / (2.0 * 4.0 ** 2)) * (0.35 + 0.65 * np.exp(-d / 95.0))
        mat += 6.2 * np.exp(-((y - c) ** 2) / (2.0 * 4.0 ** 2)) * (0.35 + 0.65 * np.exp(-d / 95.0))

    # Fine clustered noise for authentic vivid Cell reconstructed appearance
    noise_coarse = gaussian_filter(rng.exponential(scale=5.8, size=(n, n)), sigma=1.1)
    noise_fine = rng.exponential(scale=4.2, size=(n, n)) * (rng.random((n, n)) < 0.35)
    mat += (noise_coarse + noise_fine * 0.55) * (0.28 + 1.12 * np.exp(-d / 100.0))
    mat = gaussian_filter(mat, sigma=0.45)
    mat = 0.5 * (mat + mat.T)

    # Sharp thin black probe-boundary notches along diagonal & faint lines
    for g in [22, 54, 83, 114]:
        mat[g:g + 1, :] *= 0.25
        mat[:, g:g + 1] *= 0.25

    # Clean black floor so deep blue & neon magenta pop brightly against pure black
    mat = np.where(mat < 6.8, mat * 0.16, mat - 4.2)
    return np.clip(mat, 0.0, 54.0)


def _gen_matrix_d(rng, n=160):
    """State 2 zoomed core sub-region reconstructed contact matrix: isolated nucleosome beads, dark off-diagonal."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - y).astype(float)

    mat = 42.0 * np.exp(-d / 2.9)

    # Distinct bright beads along diagonal with darker linkers
    beads = [0.05, 0.14, 0.26, 0.34, 0.45, 0.56, 0.67, 0.77, 0.87, 0.95]
    for i, pos in enumerate(beads):
        c = pos * n
        amp = 28.0 if i in (2, 3, 5, 6, 8) else 20.0
        sig = 4.6 if i in (2, 3, 5, 6, 8) else 3.8
        mat += amp * np.exp(-((x - c) ** 2 + (y - c) ** 2) / (2.0 * sig ** 2))

    # Very sparse, weak off-diagonal blue flecks (dramatically quieter than C)
    weak_spots = [
        (0.14, 0.26, 15), (0.26, 0.34, 22), (0.34, 0.45, 18), (0.45, 0.56, 14),
        (0.56, 0.67, 16), (0.67, 0.77, 18), (0.77, 0.87, 14), (0.26, 0.56, 12),
        (0.24, 0.68, 19), (0.34, 0.81, 14), (0.16, 0.72, 13), (0.43, 0.88, 12),
    ]
    for r, c, amp in weak_spots:
        ry, cx = r * n, c * n
        blob = amp * np.exp(-((y - ry) ** 2 + (x - cx) ** 2) / (2.0 * 3.2 ** 2))
        mat += blob + blob.T

    noise = gaussian_filter(rng.exponential(scale=3.8, size=(n, n)), sigma=0.95)
    mat += noise * (0.12 + 0.68 * np.exp(-d / 32.0))
    mat = gaussian_filter(mat, sigma=0.48)
    mat = 0.5 * (mat + mat.T)

    for g in [22, 54, 83, 114]:
        mat[g:g + 1, :] *= 0.16
        mat[:, g:g + 1] *= 0.16

    mat = np.where(mat < 6.8, mat * 0.14, mat - 4.4)
    return np.clip(mat, 0.0, 54.0)


def _gen_matrix_f(rng, n=260):
    """Inactive segment metaplot: intense crisp periodic diagonal stripes."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - y).astype(float)

    # Strong periodic stripes representing fixed internucleosome spacing
    period = 11.8
    ridge = 0.5 + 0.5 * np.cos(2.0 * np.pi * d / period)
    sharp_ridge = ridge ** 3.0

    # Envelope decays smoothly away from diagonal
    env = np.exp(-d / 88.0)
    base_diag = 40.0 * np.exp(-d / 3.2)
    stripes = 54.0 * sharp_ridge * env

    # Subtle glowing magenta-blue enhancement along central segment
    center_boost = 1.0 + 0.30 * np.exp(-((x + y) / 2.0 - 0.52 * n) ** 2 / (2.0 * (0.30 * n) ** 2))

    # Fine stippled blue-black noise + faint horizontal/vertical texture
    stipple = rng.exponential(scale=5.8, size=(n, n)) * (0.18 + 1.35 * np.exp(-d / 92.0))
    cross = 2.0 * (np.sin(2.0 * np.pi * x / 5.5) ** 2 + np.sin(2.0 * np.pi * y / 5.5) ** 2) * np.exp(-d / 100.0)

    mat = (base_diag + stripes) * center_boost + stipple + cross
    mat = 0.5 * (mat + mat.T)
    return np.clip(mat, 0.0, 54.0)


def _draw_probe_strip(fig, rect, horizontal=True, n_bars=46, two_row=True):
    """Draw alternating black/white tiled probe barcode strip."""
    ax = fig.add_axes(rect)
    ax.set_axis_off()
    if horizontal:
        ax.set_xlim(0, n_bars)
        ax.set_ylim(0, 2 if two_row else 1)
        for i in range(n_bars):
            if two_row:
                ax.add_patch(Rectangle((i, 0), 0.96, 0.95, facecolor="#0B0B0D" if i % 2 == 0 else "#FFFFFF", edgecolor="none"))
                ax.add_patch(Rectangle((i, 1.0), 0.96, 0.95, facecolor="#FFFFFF" if i % 2 == 0 else "#0B0B0D", edgecolor="none"))
            else:
                ax.add_patch(Rectangle((i, 0), 0.96, 0.95, facecolor="#0B0B0D" if i % 2 == 0 else "#FFFFFF", edgecolor="none"))
    else:
        ax.set_xlim(0, 2 if two_row else 1)
        ax.set_ylim(0, n_bars)
        for i in range(n_bars):
            if two_row:
                ax.add_patch(Rectangle((0, i), 0.95, 0.96, facecolor="#0B0B0D" if i % 2 == 0 else "#FFFFFF", edgecolor="none"))
                ax.add_patch(Rectangle((1.0, i), 0.95, 0.96, facecolor="#FFFFFF" if i % 2 == 0 else "#0B0B0D", edgecolor="none"))
            else:
                ax.add_patch(Rectangle((0, i), 0.95, 0.96, facecolor="#0B0B0D" if i % 2 == 0 else "#FFFFFF", edgecolor="none"))
    return ax


def _draw_segment_bar(fig, rect, color, horizontal=True, label="区段A"):
    """Draw dark navy segment indicator bar with tiny white chevron arrows."""
    ax = fig.add_axes(rect)
    ax.set_axis_off()
    if horizontal:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.plot([0.55, 0.98], [0.5, 0.5], color=color, lw=2.0, solid_capstyle="butt")
        ax.add_patch(Rectangle((0.58, 0.20), 0.25, 0.60, facecolor=color, edgecolor="none"))
        for xv in np.linspace(0.59, 0.815, 16):
            ax.text(xv, 0.48, "›", color="#FFFFFF", fontsize=6.5, ha="center", va="center", fontweight="bold")
        ax.text(0.555, 0.5, label, color=color, fontsize=7.8, ha="right", va="center", fontweight="bold")
    else:
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.plot([0.5, 0.5], [0.52, 0.98], color=color, lw=2.0, solid_capstyle="butt")
        ax.add_patch(Rectangle((0.20, 0.56), 0.60, 0.24, facecolor=color, edgecolor="none"))
        for yv in np.linspace(0.575, 0.785, 14):
            ax.text(0.50, yv, "›", color="#FFFFFF", fontsize=6.0, ha="center", va="center", rotation=90, fontweight="bold")
        ax.text(0.50, 0.535, label, color=color, fontsize=7.8, ha="center", va="top", rotation=90, fontweight="bold")
    return ax


def _draw_colorbar(fig, rect, cmap, vmin, vmax, ticks):
    ax_cb = fig.add_axes(rect)
    grad = np.linspace(vmin, vmax, 256).reshape(-1, 1)
    ax_cb.imshow(grad, origin="lower", aspect="auto", cmap=cmap, extent=[0, 1, vmin, vmax], interpolation="bilinear")
    ax_cb.set_xticks([])
    ax_cb.yaxis.tick_right()
    ax_cb.set_yticks(ticks)
    ax_cb.tick_params(axis="y", labelsize=6.8, length=2.0, pad=2.0, color="#333333")
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.5)
        sp.set_color("#444444")
    return ax_cb


def _draw_expand_icon(ax):
    """Draw tiny white 4-way expand arrows icon in top-left corner of zoomed matrices."""
    ox, oy = 0.042, 0.955
    for dx, dy in [(-1, 1), (1, 1), (-1, -1), (1, -1)]:
        ax.annotate(
            "", xy=(ox + dx * 0.025, oy + dy * 0.025), xytext=(ox + dx * 0.005, oy + dy * 0.005),
            xycoords="axes fraction", textcoords="axes fraction",
            arrowprops=dict(arrowstyle="-|>,head_length=0.22,head_width=0.14", color="#FFFFFF", lw=1.0),
        )
    ax.add_patch(Rectangle((ox - 0.008, oy - 0.008), 0.016, 0.016, transform=ax.transAxes, facecolor="#FFFFFF", edgecolor="none", zorder=6))


def _draw_scalebar(ax, x0, x1, y, label):
    """Draw crisp white horizontal scale bar with end caps."""
    ax.plot([x0, x1], [y, y], transform=ax.transAxes, color="#FFFFFF", lw=1.1, zorder=8)
    ax.plot([x0, x0], [y - 0.012, y + 0.012], transform=ax.transAxes, color="#FFFFFF", lw=1.1, zorder=8)
    ax.plot([x1, x1], [y - 0.012, y + 0.012], transform=ax.transAxes, color="#FFFFFF", lw=1.1, zorder=8)
    ax.text((x0 + x1) / 2.0, y + 0.020, label, transform=ax.transAxes, color="#FFFFFF", fontsize=7.0,
            ha="center", va="bottom", zorder=8,
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])


def _draw_signal_track(fig, rect, y_vals, color, label, range_text, ymax):
    ax = fig.add_axes(rect)
    x = np.linspace(0, 1, len(y_vals))
    ax.fill_between(x, 0, y_vals, color=color, alpha=0.95, linewidth=0.3, edgecolor=color)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, ymax)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.spines["bottom"].set_linewidth(0.5)
    ax.text(-0.012, 0.42, label, transform=ax.transAxes, color=color, fontsize=7.0, fontweight="bold", ha="right", va="center")
    ax.text(0.992, 0.88, range_text, transform=ax.transAxes, color=color, fontsize=6.6, fontweight="bold", ha="right", va="top")
    return ax


def _draw_footprint_track(fig, rect, spikes, color, label, range_text, highlight_bands=None):
    ax = fig.add_axes(rect)
    x = np.linspace(0, 1, len(spikes))
    if highlight_bands:
        for lo, hi in highlight_bands:
            ax.axvspan(lo, hi, color="#D8D8DF", alpha=0.95, zorder=0)
    ax.bar(x, spikes, width=1.0 / len(spikes) * 1.15, color=color, edgecolor="none", zorder=2)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 2600)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#888888")
    ax.spines["bottom"].set_linewidth(0.5)
    ax.text(-0.012, 0.90, label, transform=ax.transAxes, color=color, fontsize=6.8, fontweight="bold", ha="right", va="center")
    ax.text(0.992, 0.95, range_text, transform=ax.transAxes, color=color, fontsize=6.6, fontweight="bold", ha="right", va="top")
    return ax


def _draw_e_mini_matrix(fig, rect, colors, specific=True):
    """Draw 3x3 schematic contact matrix for Panel E."""
    ax = fig.add_axes(rect)
    n = 120
    img = np.zeros((n, n), dtype=float)
    y, x = np.mgrid[0:n, 0:n]

    # Checkerboard subtle blue/black background
    centers = [0.22, 0.50, 0.78]
    grid = np.zeros((n, n))
    for i in range(3):
        for j in range(3):
            if (i + j) % 2 == 0:
                r0, r1 = int(i * n / 3), int((i + 1) * n / 3)
                c0, c1 = int(j * n / 3), int((j + 1) * n / 3)
                grid[r0:r1, c0:c1] = 0.08
    img += grid

    for i, cy in enumerate(centers):
        for j, cx in enumerate(centers):
            if specific and ((i == 0 and j == 2) or (i == 2 and j == 0)):
                continue
            g = 0.95 * np.exp(-((y - cy * n) ** 2 + (x - cx * n) ** 2) / (2.0 * (0.068 * n) ** 2))
            img = np.maximum(img, g)

    # Schematic colormap matching theme (warm purple-orange-yellow glow like original E)
    base_cmap = colors.get("e_cmap", colors["cmap"])
    ax.imshow(img, origin="lower", cmap=base_cmap, vmin=0.0, vmax=1.0, aspect="equal", extent=[0, 1, 0, 1])
    # Subtle white diagonal guide line
    ax.plot([0, 1], [0, 1], color="#FFFFFF", lw=0.8, alpha=0.85)
    # Dashed white circles on missing contacts
    if specific:
        for (cx, cy) in [(0.22, 0.78), (0.78, 0.22)]:
            ax.add_patch(Circle((cx, cy), 0.082, fill=False, edgecolor="#FFFFFF", lw=1.0, ls="--"))
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.7)

    # Colored node badges (1, 2, 3) on bottom and left
    node_cols = [colors["n1"], colors["n2"], colors["n3"]]
    for idx, (pos, nc) in enumerate(zip(centers, node_cols), start=1):
        # left badge
        circ_l = Circle((-0.115, pos), 0.082, transform=ax.transAxes, facecolor=nc, edgecolor="#111111", lw=0.7, clip_on=False)
        ax.add_patch(circ_l)
        ax.text(-0.115, pos, str(idx), transform=ax.transAxes, ha="center", va="center", fontsize=6.4, fontweight="bold", color="#111111" if idx == 1 else "#FFFFFF", clip_on=False)
        # bottom badge
        circ_b = Circle((pos, -0.115), 0.082, transform=ax.transAxes, facecolor=nc, edgecolor="#111111", lw=0.7, clip_on=False)
        ax.add_patch(circ_b)
        ax.text(pos, -0.115, str(idx), transform=ax.transAxes, ha="center", va="center", fontsize=6.4, fontweight="bold", color="#111111" if idx == 1 else "#FFFFFF", clip_on=False)
    return ax


def _draw_e_arc_schematic(fig, rect, colors, specific=True):
    """Draw curved segment schematic with 3 nodes and contact arrows."""
    ax = fig.add_axes(rect)
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    title_line = "特异互作" if specific else "非特异互作"
    sub_line = "（1 不与 3 接触）" if specific else "（全部两两接触）"
    ax.text(0.02, 0.90, title_line, fontsize=7.8, color="#111111", fontweight="bold", ha="left", va="center")
    ax.text(0.02, 0.72, sub_line, fontsize=7.0, color="#333333", ha="left", va="center")

    # Curved arc backbone
    t = np.linspace(0.08, 0.92, 120)
    arc_y = 0.08 + 0.34 * np.maximum(0.0, np.sin(np.pi * (t - 0.08) / 0.84)) ** 0.72
    ax.plot(t, arc_y, color="#111111", lw=1.2)

    pts = [(0.24, 0.28, "1", colors["n1"], "#111111"), (0.50, 0.42, "2", colors["n2"], "#111111"), (0.76, 0.28, "3", colors["n3"], "#FFFFFF")]
    for px, py, txt, fc, tc in pts:
        ax.add_patch(Circle((px, py), 0.085, facecolor=fc, edgecolor="#111111", lw=0.8, zorder=5))
        ax.text(px, py, txt, ha="center", va="center", fontsize=6.6, fontweight="bold", color=tc, zorder=6)

    # Top arrows: 1 <-> 2 and 2 <-> 3
    ax.plot([0.24, 0.24, 0.47, 0.47], [0.39, 0.56, 0.56, 0.52], color="#222222", lw=0.85)
    ax.plot([0.53, 0.53, 0.76, 0.76], [0.52, 0.56, 0.56, 0.39], color="#222222", lw=0.85)
    for ax_x, ay_y in [(0.24, 0.378), (0.47, 0.505), (0.53, 0.505), (0.76, 0.378)]:
        ax.plot([ax_x], [ay_y], marker="v", markersize=3.0, color="#222222")

    # Bottom arrow between 1 and 3: dashed gray for specific, solid black for non-specific
    ls = "--" if specific else "-"
    lc = "#888888" if specific else "#222222"
    ax.plot([0.24, 0.24, 0.76, 0.76], [0.18, 0.08, 0.08, 0.18], color=lc, lw=0.85, ls=ls)
    for ax_x in (0.24, 0.76):
        ax.plot([ax_x], [0.188], marker="^", markersize=3.0, color=lc)
    return ax


def _draw_f_schematic(fig, rect, colors):
    """Draw Panel F left schematic: fixed internucleosome distance with variable position."""
    ax = fig.add_axes(rect)
    ax.set_facecolor("#04030A")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.8)

    # Diagonal bright magenta stripes
    sc = colors["stripe_f"]
    for offset in [-0.52, -0.02, 0.48]:
        ax.plot([0, 1], [offset, offset + 1.0], color=sc, lw=2.8, alpha=0.95)

    # Two sliding pairs of wrapped unit spheres with double-headed spacing arrow
    def draw_pair(xc, yc):
        for dx, dy in [(-0.14, -0.14), (0.14, 0.14)]:
            ax.add_patch(Circle((xc + dx, yc + dy), 0.115, facecolor="#8C8C96", edgecolor="#D8D8E0", lw=0.7, alpha=0.88, zorder=4))
            ax.plot([xc + dx - 0.08, xc + dx + 0.08], [yc + dy + 0.04, yc + dy - 0.04], color=sc, lw=1.2, alpha=0.85, zorder=5)
        ax.annotate(
            "", xy=(xc + 0.16, yc + 0.16), xytext=(xc - 0.16, yc - 0.16),
            arrowprops=dict(arrowstyle="<->", color="#FFFFFF", lw=1.0), zorder=6,
        )

    draw_pair(0.32, 0.36)
    draw_pair(0.68, 0.56)
    ax.text(0.60, 0.84, "190 单元", color="#FFFFFF", fontsize=6.6, ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")], zorder=7)
    return ax


def build_figure(out_png: Path):
    rng = np.random.default_rng(732)
    colors = _build_colors()
    cmap = colors["cmap"]

    # Exact target aspect ratio matching 800x1091 (AR = 0.73327)
    fig = plt.figure(figsize=(8.8, 12.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_axis_off()
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.plot([0.004, 0.996], [0.004, 0.996], linestyle="none", marker="o", markersize=0.6, color="#FEFEFE", alpha=0.05)

    # Generate matrices
    mat_a = _gen_matrix_a(rng, n=320)
    mat_b = _gen_matrix_b(rng, n=320)
    mat_c = _gen_matrix_c(rng, n=160)
    mat_d = _gen_matrix_d(rng, n=160)
    mat_f = _gen_matrix_f(rng, n=260)

    # Square dimensions: width = 0.368, height = 0.270 (0.368 * (8.8/12.0) = 0.2699)
    w_sq, h_sq = 0.368, 0.270

    # =========================================================================
    # PANEL A (Top-left)
    # =========================================================================
    xA, yA = 0.088, 0.684
    fig.text(0.016, 0.976, "A", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(xA, 0.961, "区段A  态一 高分辨互作矩阵（单位格）", fontsize=8.8, ha="left", va="bottom", color="#111111")

    _draw_segment_bar(fig, [0.044, yA, 0.022, h_sq], colors["seg"], horizontal=False, label="区段A")
    _draw_probe_strip(fig, [0.072, yA, 0.011, h_sq], horizontal=False, n_bars=44, two_row=True)

    ax_a = fig.add_axes([xA, yA, w_sq, h_sq])
    ax_a.imshow(mat_a, origin="lower", cmap=cmap, vmin=0, vmax=27, aspect="auto", interpolation="nearest", extent=[0, 1, 0, 1])
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")

    _draw_scalebar(ax_a, 0.055, 0.245, 0.935, "1 千单元")
    # TSS -> 基准点
    ax_a.annotate("基准点", xy=(0.71, 0.73), xytext=(0.81, 0.73), xycoords="axes fraction", textcoords="axes fraction",
                  color="#FFFFFF", fontsize=7.2, ha="left", va="center", fontweight="bold",
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#FFFFFF", lw=0.0),
                  path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])
    # Bracket: Promoter expanded in (C)
    ax_a.plot([0.74, 0.765, 0.765, 0.74], [0.605, 0.605, 0.695, 0.695], transform=ax_a.transAxes, color="#FFFFFF", lw=1.0)
    ax_a.text(0.785, 0.650, "核心子区\n放大见(C)", transform=ax_a.transAxes, color="#FFFFFF", fontsize=6.8, ha="left", va="center",
              linespacing=1.22, path_effects=[pe.withStroke(linewidth=1.6, foreground="#000000")])
    # Bracket: Nanoscale domain
    ax_a.plot([0.74, 0.765, 0.765, 0.74], [0.10, 0.10, 0.585, 0.585], transform=ax_a.transAxes, color="#FFFFFF", lw=1.0)
    ax_a.text(0.785, 0.345, "微尺度簇域", transform=ax_a.transAxes, color="#FFFFFF", fontsize=7.0, ha="left", va="center",
              path_effects=[pe.withStroke(linewidth=1.6, foreground="#000000")])
    # CTCF -> 锚点
    ax_a.annotate("锚点", xy=(0.24, 0.10), xytext=(0.33, 0.10), xycoords="axes fraction", textcoords="axes fraction",
                  color="#7CE0FF", fontsize=7.2, ha="left", va="center", fontweight="bold",
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#FFFFFF", lw=0.0),
                  path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])

    _draw_colorbar(fig, [xA + w_sq + 0.006, yA + 0.128, 0.011, 0.140], cmap, 0, 27, [5, 10, 15, 20, 25])
    _draw_probe_strip(fig, [xA, yA - 0.012, w_sq, 0.0085], horizontal=True, n_bars=44, two_row=True)
    fig.text(xA - 0.008, yA - 0.008, "探针", fontsize=6.6, ha="right", va="center", color="#111111")
    _draw_segment_bar(fig, [xA, yA - 0.030, w_sq, 0.013], colors["seg"], horizontal=True, label="区段A")

    # Bottom signal tracks for Panel A
    tx = np.linspace(0, 1, 220)
    atac_a = (
        180
        + 420 * np.exp(-((tx - 0.31) / 0.09) ** 2)
        + 680 * np.exp(-((tx - 0.42) / 0.06) ** 2)
        + 2150 * np.exp(-((tx - 0.51) / 0.025) ** 2)
        + 850 * np.exp(-((tx - 0.56) / 0.035) ** 2)
        + 360 * np.exp(-((tx - 0.10) / 0.025) ** 2)
        + rng.uniform(0, 80, size=len(tx))
    )
    atac_a = gaussian_filter(atac_a, sigma=1.0)
    ctcf_a = (
        0.04
        + 1.55 * np.exp(-((tx - 0.095) / 0.022) ** 2)
        + 0.45 * np.exp(-((tx - 0.13) / 0.018) ** 2)
        + 0.18 * np.exp(-((tx - 0.50) / 0.018) ** 2)
        + 0.12 * np.exp(-((tx - 0.68) / 0.015) ** 2)
        + rng.uniform(0, 0.03, size=len(tx))
    )
    _draw_signal_track(fig, [xA, 0.635, w_sq, 0.017], atac_a, colors["track_acc"], "可达性", "0–3000", 2600)
    _draw_signal_track(fig, [xA, 0.616, w_sq, 0.014], ctcf_a, colors["track_anc"], "锚定值", "0–2", 2.0)

    # =========================================================================
    # PANEL B (Top-right)
    # =========================================================================
    xB, yB = 0.562, 0.684
    fig.text(0.506, 0.976, "B", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(xB, 0.961, "区段A  态二 高分辨互作矩阵（单位格）", fontsize=8.8, ha="left", va="bottom", color="#111111")

    _draw_segment_bar(fig, [0.518, yB, 0.022, h_sq], colors["seg"], horizontal=False, label="区段A")
    _draw_probe_strip(fig, [0.546, yB, 0.011, h_sq], horizontal=False, n_bars=44, two_row=True)

    ax_b = fig.add_axes([xB, yB, w_sq, h_sq])
    ax_b.imshow(mat_b, origin="lower", cmap=cmap, vmin=0, vmax=27, aspect="auto", interpolation="nearest", extent=[0, 1, 0, 1])
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")

    _draw_scalebar(ax_b, 0.055, 0.245, 0.935, "1 千单元")
    ax_b.plot([0.555, 0.578, 0.578, 0.555], [0.605, 0.605, 0.695, 0.695], transform=ax_b.transAxes, color="#FFFFFF", lw=1.0)
    ax_b.text(0.598, 0.650, "核心子区\n放大见(D)", transform=ax_b.transAxes, color="#FFFFFF", fontsize=6.8, ha="left", va="center",
              linespacing=1.22, path_effects=[pe.withStroke(linewidth=1.6, foreground="#000000")])
    ax_b.annotate("等距滑移带", xy=(0.30, 0.38), xytext=(0.39, 0.38), xycoords="axes fraction", textcoords="axes fraction",
                  color="#FFFFFF", fontsize=7.0, ha="left", va="center",
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#FFFFFF", lw=0.0),
                  path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])
    ax_b.annotate("锚点", xy=(0.24, 0.10), xytext=(0.33, 0.10), xycoords="axes fraction", textcoords="axes fraction",
                  color="#7CE0FF", fontsize=7.2, ha="left", va="center", fontweight="bold",
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#FFFFFF", lw=0.0),
                  path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])

    _draw_colorbar(fig, [xB + w_sq + 0.006, yB + 0.128, 0.011, 0.140], cmap, 0, 27, [5, 10, 15, 20, 25])
    _draw_probe_strip(fig, [xB, yB - 0.012, w_sq, 0.0085], horizontal=True, n_bars=44, two_row=True)
    fig.text(xB - 0.008, yB - 0.008, "探针", fontsize=6.6, ha="right", va="center", color="#111111")
    _draw_segment_bar(fig, [xB, yB - 0.030, w_sq, 0.013], colors["seg"], horizontal=True, label="区段A")

    atac_b = (
        65
        + 550 * np.exp(-((tx - 0.51) / 0.022) ** 2)
        + 160 * np.exp(-((tx - 0.10) / 0.025) ** 2)
        + 120 * np.exp(-((tx - 0.34) / 0.04) ** 2)
        + rng.uniform(0, 35, size=len(tx))
    )
    atac_b = gaussian_filter(atac_b, sigma=1.0)
    ctcf_b = (
        0.04
        + 1.65 * np.exp(-((tx - 0.095) / 0.022) ** 2)
        + 0.42 * np.exp(-((tx - 0.13) / 0.018) ** 2)
        + 0.10 * np.exp(-((tx - 0.50) / 0.02) ** 2)
        + rng.uniform(0, 0.025, size=len(tx))
    )
    _draw_signal_track(fig, [xB, 0.635, w_sq, 0.017], atac_b, colors["track_acc"], "可达性", "0–3000", 2600)
    _draw_signal_track(fig, [xB, 0.616, w_sq, 0.014], ctcf_b, colors["track_anc"], "锚定值", "0–2", 2.0)

    # =========================================================================
    # PANEL C (Middle-left)
    # =========================================================================
    xC, yC = 0.088, 0.304
    fig.text(0.016, 0.598, "C", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(xC, 0.582, "态一 · 核心子区重构矩阵", fontsize=8.8, ha="left", va="bottom", color="#111111")

    # Left feature annotations (节点A, B, C, D)
    ax_fl = fig.add_axes([0.056, yC, 0.010, h_sq])
    ax_fl.set_axis_off()
    ax_fl.set_xlim(0, 1)
    ax_fl.set_ylim(0, 1)
    ax_fl.plot([0.5, 0.5], [0.02, 0.98], color="#111111", lw=1.0)
    feat_pos = [
        (0.415, 0.460, "节点A"),
        (0.675, 0.720, "节点B"),
        (0.790, 0.835, "节点C"),
        (0.905, 0.955, "节点D"),
    ]
    for lo, hi, lbl in feat_pos:
        ax_fl.add_patch(Rectangle((0.10, lo), 0.80, hi - lo, facecolor="#BFC2CC", edgecolor="none"))
        fig.text(0.052, yC + 0.5 * (lo + hi) * h_sq, lbl, fontsize=7.0, ha="right", va="center", color="#111111")

    # Simple black/white probe track left of C
    ax_pc_l = fig.add_axes([0.073, yC, 0.008, h_sq])
    ax_pc_l.set_axis_off()
    ax_pc_l.set_xlim(0, 1)
    ax_pc_l.set_ylim(0, 1)
    for lo, hi in [(0.02, 0.30), (0.32, 0.58), (0.61, 0.98)]:
        ax_pc_l.add_patch(Rectangle((0.18, lo), 0.64, hi - lo, facecolor="#111111", edgecolor="none"))

    ax_c = fig.add_axes([xC, yC, w_sq, h_sq])
    ax_c.imshow(mat_c, origin="lower", cmap=cmap, vmin=0, vmax=54, aspect="auto", interpolation="bilinear", extent=[0, 1, 0, 1])
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")

    _draw_expand_icon(ax_c)
    _draw_scalebar(ax_c, 0.11, 0.40, 0.925, "100 单元")

    # Dashed & solid white highlight circles centered cleanly on node pairs (0.68, 0.81, 0.93)
    circle_specs = [
        (0.68, 0.93, "--"),  # B-D weak/missing
        (0.81, 0.93, "-"),   # C-D strong
        (0.68, 0.81, "-"),   # B-C strong
        (0.93, 0.81, "-"),   # D-C strong
        (0.81, 0.68, "-"),   # C-B strong
        (0.93, 0.68, "--"),  # D-B weak/missing
    ]
    for cx, cy, ls in circle_specs:
        ax_c.add_patch(Circle((cx, cy), 0.042, transform=ax_c.transAxes, fill=False, edgecolor="#FFFFFF", lw=1.15, ls=ls, zorder=7))

    _draw_colorbar(fig, [xC + w_sq + 0.006, yC + 0.130, 0.011, 0.138], cmap, 0, 54, [10, 20, 30, 40, 50])

    # Bottom probe strip C
    ax_pc_b = fig.add_axes([xC, yC - 0.010, w_sq, 0.007])
    ax_pc_b.set_axis_off()
    ax_pc_b.set_xlim(0, 1)
    ax_pc_b.set_ylim(0, 1)
    for lo, hi in [(0.02, 0.30), (0.32, 0.58), (0.61, 0.98)]:
        ax_pc_b.add_patch(Rectangle((lo, 0.18), hi - lo, 0.64, facecolor="#111111", edgecolor="none"))
    fig.text(xC - 0.008, yC - 0.007, "探针", fontsize=6.6, ha="right", va="center", color="#111111")

    # MCC footprinting -> 信号足迹 (C)
    n_fp = 180
    fp_x = np.linspace(0, 1, n_fp)
    fp_c = (
        rng.exponential(scale=260, size=n_fp)
        + 1500 * np.exp(-((fp_x - 0.15) / 0.03) ** 2) * rng.uniform(0.3, 1.1, n_fp)
        + 980 * np.exp(-((fp_x - 0.43) / 0.035) ** 2) * rng.uniform(0.25, 1.0, n_fp)
        + 1250 * np.exp(-((fp_x - 0.70) / 0.022) ** 2) * rng.uniform(0.3, 1.1, n_fp)
        + 950 * np.exp(-((fp_x - 0.81) / 0.020) ** 2) * rng.uniform(0.3, 1.1, n_fp)
        + 1180 * np.exp(-((fp_x - 0.93) / 0.022) ** 2) * rng.uniform(0.3, 1.1, n_fp)
    )
    hl_bands = [(lo, hi) for lo, hi, _ in feat_pos]
    _draw_footprint_track(fig, [xC, 0.258, w_sq, 0.031], fp_c, colors["track_fp"], "信号足迹", "0–2500", highlight_bands=hl_bands)

    # Bottom node label & mini interaction diagram under C
    fig.text(xC + 0.437 * w_sq, 0.246, "节点A", fontsize=6.8, ha="center", va="center", color="#111111")
    ax_mini = fig.add_axes([xC + 0.63 * w_sq, 0.218, 0.37 * w_sq, 0.038])
    ax_mini.set_axis_off()
    ax_mini.set_xlim(0.63, 1.00)
    ax_mini.set_ylim(0, 1)
    mini_nodes = [(0.698, "节点B", colors["nB"]), (0.812, "节点C", colors["nC"]), (0.930, "节点D", colors["nD"])]
    for mx, mlbl, mc in mini_nodes:
        ax_mini.text(mx, 0.82, mlbl, fontsize=6.4, ha="center", va="center", color="#111111")
        ax_mini.add_patch(Circle((mx, 0.43), 0.026 if False else 0.17, facecolor=mc, edgecolor="#111111", lw=0.7, zorder=4))
        # Use aspect-corrected oval/circle in axis coords? Let's draw a Circle with aspect="equal" below instead!
    ax_mini.remove()
    # Redraw with exact aspect ratio so mini circles are perfectly round!
    ax_mini = fig.add_axes([xC + 0.64 * w_sq, 0.218, 0.35 * w_sq, 0.038])
    ax_mini.set_axis_off()
    ax_mini.set_aspect("equal")
    # width_in = 0.35 * 0.368 * 8.8 = 1.133 in; height_in = 0.038 * 12.0 = 0.456 in -> ratio = 2.485
    ax_mini.set_xlim(0, 2.485)
    ax_mini.set_ylim(0, 1.0)
    m_pts = [(0.38, "节点B", colors["nB"]), (1.23, "节点C", colors["nC"]), (2.08, "节点D", colors["nD"])]
    for mx, mlbl, mc in m_pts:
        ax_mini.text(mx, 0.82, mlbl, fontsize=6.3, ha="center", va="center", color="#111111")
        ax_mini.add_patch(Circle((mx, 0.46), 0.20, facecolor=mc, edgecolor="#111111", lw=0.75, zorder=4))
    # Solid arrows B<->C and C<->D
    ax_mini.annotate("", xy=(1.01, 0.46), xytext=(0.60, 0.46), arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.85))
    ax_mini.annotate("", xy=(1.86, 0.46), xytext=(1.45, 0.46), arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.85))
    # Dashed curved gray arrow B<-->D below
    ax_mini.add_patch(FancyArrowPatch((0.46, 0.24), (2.00, 0.24), connectionstyle="arc3,rad=0.28",
                                      arrowstyle="<->,head_length=2.5,head_width=1.8", color="#888888", lw=0.8, ls="--"))

    # =========================================================================
    # PANEL D (Middle-right)
    # =========================================================================
    xD, yD = 0.562, 0.304
    fig.text(0.506, 0.598, "D", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(xD, 0.582, "态二 · 核心子区重构矩阵", fontsize=8.8, ha="left", va="bottom", color="#111111")

    ax_pd_l = fig.add_axes([0.547, yD, 0.008, h_sq])
    ax_pd_l.set_axis_off()
    ax_pd_l.set_xlim(0, 1)
    ax_pd_l.set_ylim(0, 1)
    for lo, hi in [(0.02, 0.30), (0.32, 0.58), (0.61, 0.98)]:
        ax_pd_l.add_patch(Rectangle((0.18, lo), 0.64, hi - lo, facecolor="#111111", edgecolor="none"))

    ax_d = fig.add_axes([xD, yD, w_sq, h_sq])
    ax_d.imshow(mat_d, origin="lower", cmap=cmap, vmin=0, vmax=54, aspect="auto", interpolation="bilinear", extent=[0, 1, 0, 1])
    ax_d.set_xticks([])
    ax_d.set_yticks([])
    for sp in ax_d.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")

    _draw_expand_icon(ax_d)
    _draw_scalebar(ax_d, 0.11, 0.40, 0.925, "100 单元")

    # Annotations inside Panel D (diagonal double arrow + labels)
    ax_d.annotate("", xy=(0.72, 0.55), xytext=(0.40, 0.23), xycoords="axes fraction", textcoords="axes fraction",
                  arrowprops=dict(arrowstyle="<->", color="#FFFFFF", lw=1.0))
    ax_d.text(0.49, 0.37, "核心单元", transform=ax_d.transAxes, color="#FFFFFF", fontsize=7.0, ha="center", va="center",
              path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])
    ax_d.text(0.75, 0.27, "连接区", transform=ax_d.transAxes, color="#FFFFFF", fontsize=6.8, ha="center", va="center",
              path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])
    ax_d.text(0.84, 0.16, "核心单元", transform=ax_d.transAxes, color="#FFFFFF", fontsize=6.8, ha="center", va="center",
              path_effects=[pe.withStroke(linewidth=1.5, foreground="#000000")])

    _draw_colorbar(fig, [xD + w_sq + 0.006, yD + 0.130, 0.011, 0.138], cmap, 0, 54, [10, 20, 30, 40, 50])

    ax_pd_b = fig.add_axes([xD, yD - 0.010, w_sq, 0.007])
    ax_pd_b.set_axis_off()
    ax_pd_b.set_xlim(0, 1)
    ax_pd_b.set_ylim(0, 1)
    for lo, hi in [(0.02, 0.30), (0.32, 0.58), (0.61, 0.98)]:
        ax_pd_b.add_patch(Rectangle((lo, 0.18), hi - lo, 0.64, facecolor="#111111", edgecolor="none"))
    fig.text(xD - 0.008, yD - 0.007, "探针", fontsize=6.6, ha="right", va="center", color="#111111")

    fp_d = (
        rng.exponential(scale=120, size=n_fp)
        + 420 * np.exp(-((fp_x - 0.15) / 0.028) ** 2) * rng.uniform(0.3, 1.0, n_fp)
        + 360 * np.exp(-((fp_x - 0.43) / 0.032) ** 2) * rng.uniform(0.3, 1.0, n_fp)
        + 480 * np.exp(-((fp_x - 0.70) / 0.025) ** 2) * rng.uniform(0.3, 1.0, n_fp)
        + 380 * np.exp(-((fp_x - 0.85) / 0.025) ** 2) * rng.uniform(0.3, 1.0, n_fp)
    )
    _draw_footprint_track(fig, [xD, 0.258, w_sq, 0.031], fp_d, colors["track_fp"], "信号足迹", "0–2500", highlight_bands=None)

    # =========================================================================
    # PANEL E (Bottom-left: Schematic comparison)
    # =========================================================================
    fig.text(0.016, 0.200, "E", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    _draw_e_arc_schematic(fig, [0.056, 0.106, 0.156, 0.088], colors, specific=True)
    _draw_e_mini_matrix(fig, [0.254, 0.112, 0.106, 0.078], colors, specific=True)
    fig.text(0.372, 0.152, "特异互作", fontsize=7.6, color="#111111", ha="left", va="center")
    fig.text(0.372, 0.128, "缺失互作", fontsize=7.6, color="#444444", ha="left", va="center")

    _draw_e_arc_schematic(fig, [0.056, 0.012, 0.156, 0.088], colors, specific=False)
    _draw_e_mini_matrix(fig, [0.254, 0.018, 0.106, 0.078], colors, specific=False)
    fig.text(0.372, 0.056, "检测到全部\n潜在互作", fontsize=7.6, color="#111111", ha="left", va="center", linespacing=1.35)

    # =========================================================================
    # PANEL F (Bottom-right: Metaplot)
    # =========================================================================
    fig.text(0.506, 0.200, "F", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.804, 0.194, "非活跃区段汇总平均图", fontsize=8.8, ha="center", va="bottom", color="#111111")

    _draw_f_schematic(fig, [0.542, 0.072, 0.112, 0.082], colors)
    fig.text(0.598, 0.055, "等距滑移\n位置可变", fontsize=7.4, color="#111111", ha="center", va="top", linespacing=1.30)

    xF, yF, wF, hF = 0.678, 0.008, 0.250, 0.183  # 0.250 * 0.7333 = 0.1833 exact square
    ax_f = fig.add_axes([xF, yF, wF, hF])
    ax_f.imshow(mat_f, origin="lower", cmap=cmap, vmin=0, vmax=54, aspect="auto", interpolation="nearest", extent=[0, 1, 0, 1])
    ax_f.set_xticks([])
    ax_f.set_yticks([])
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#222222")
    _draw_scalebar(ax_f, 0.06, 0.30, 0.905, "1 千单元")

    _draw_colorbar(fig, [xF + wF + 0.006, yF + 0.080, 0.011, 0.102], cmap, 0, 54, [10, 20, 30, 40, 50])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
