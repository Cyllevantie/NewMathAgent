import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, ListedColormap

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 1. Theme & palette configuration
# ---------------------------------------------------------------------------
ORIG_LEGEND_COLORS = [
    "#68B064",  # 1  green
    "#B3A1C7",  # 2  lavender
    "#F0B27A",  # 3  peach
    "#F2EB8C",  # 4  pale yellow
    "#2F5B9E",  # 5  medium blue
    "#D8197B",  # 6  magenta
    "#A85A1F",  # 7  brown
    "#666666",  # 8  dark grey
    "#D44630",  # 9  red-orange
    "#47ACC7",  # 10 cyan
    "#0D9473",  # 11 teal
    "#334F8C",  # 12 dark navy
    "#E99272",  # 13 salmon
    "#7D8BB5",  # 14 slate blue
    "#86C1B5",  # 15 mint green
    "#7D593D",  # 16 dark brown
    "#A6957E",  # 17 taupe
    "#3A50A4",  # 18 royal blue
    "#BE342B",  # 19 dark red
    "#6A944F",  # 20 olive green
    "#E3D766",  # 21 yellow
    "#486882",  # 22 slate grey-blue
    "#AD5D31",  # 23 rust brown
    "#4E9ECE",  # 24 sky blue
]

LEGEND_LABELS = [
    "组别-A1", "组别-A2", "组别-A3",
    "工况-05", "工况-06", "工况-07", "工况-08", "工况-09",
    "工况-10", "工况-11", "工况-12", "工况-17", "工况-19",
    "工况-21", "工况-22", "工况-23", "工况-24", "工况-25",
    "工况-26", "工况-27", "工况-35", "工况-36", "工况-37", "工况-38",
]

ORIG_BADGE_COLOR = "#F5C784"


def _resolve_colors():
    palette_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(palette_env or custom_env or cmap_env)

    if palette_env or custom_env:
        base = list(get_palette("auto"))
        if not base:
            base = ORIG_LEGEND_COLORS
        # Build 24 distinct colors by interpolating/cycling through base palette
        base_rgba = np.array([matplotlib.colors.to_rgb(c) for c in base])
        n_base = len(base_rgba)
        legend_colors = []
        for i in range(len(ORIG_LEGEND_COLORS)):
            if i < n_base:
                rgb = base_rgba[i]
            else:
                t = (i / len(ORIG_LEGEND_COLORS)) * (n_base - 1) if n_base > 1 else 0.0
                lo = int(np.floor(t))
                hi = min(lo + 1, n_base - 1)
                frac = t - lo
                rgb = (1.0 - frac) * base_rgba[lo] + frac * base_rgba[hi]
                # Slight brightness variation so adjacent swatches stay distinct
                shift = 0.88 + 0.24 * ((i % 3) / 2.0)
                rgb = np.clip(rgb * shift, 0.0, 1.0)
            legend_colors.append(matplotlib.colors.to_hex(rgb))
        badge_color = base[min(1, len(base) - 1)]
        badge_text_color = "#FFFFFF"
        # Check luminance of badge_color for readable label text
        br, bg, bb = matplotlib.colors.to_rgb(badge_color)
        if 0.299 * br + 0.587 * bg + 0.114 * bb > 0.62:
            badge_text_color = "#1F1F1F"
    else:
        legend_colors = list(ORIG_LEGEND_COLORS)
        badge_color = ORIG_BADGE_COLOR
        badge_text_color = "#222222"

    if cmap_env:
        base_cm = plt.get_cmap(cmap_env)
        stops = [base_cm(v) for v in np.linspace(0.95, 0.05, 9)]
        # Keep exact-zero cells distinct while ensuring strong global recolor diff
        cmap_colors = [base_cm(0.98)] + stops
        hm_cmap = LinearSegmentedColormap.from_list("recolor_hm", cmap_colors, N=256)
    else:
        # Original colormap: pure white -> cream yellow -> peach -> coral -> magenta -> deep purple -> dark indigo
        hm_cmap = LinearSegmentedColormap.from_list(
            "orig_clim",
            [
                (0.00, "#FFFFFF"),
                (0.04, "#FFFDF2"),
                (0.14, "#FCF0A8"),
                (0.30, "#F6B57C"),
                (0.46, "#E86C5B"),
                (0.62, "#B43974"),
                (0.78, "#6A2276"),
                (0.92, "#352659"),
                (1.00, "#1E1D3F"),
            ],
            N=256,
        )

    return legend_colors, badge_color, badge_text_color, hm_cmap, recolor


# ---------------------------------------------------------------------------
# 2. Synthetic consensus clustering matrix (N = 200, 15 diagonal blocks)
# ---------------------------------------------------------------------------
def _smooth_block(rng, size, base_level, noise_scale, n_smooth=1, diag_boost=0.18):
    mat = base_level + rng.normal(0.0, noise_scale, size=(size, size))
    # Simple separable smoothing to produce natural sub-cluster texture
    for _ in range(n_smooth):
        mat = (
            mat
            + np.roll(mat, 1, axis=0)
            + np.roll(mat, -1, axis=0)
            + np.roll(mat, 1, axis=1)
            + np.roll(mat, -1, axis=1)
        ) / 5.0
    mat = 0.5 * (mat + mat.T)
    if diag_boost > 0:
        idx = np.arange(size)
        mat[idx, idx] = np.clip(mat[idx, idx] + diag_boost, 0.0, 1.0)
    return np.clip(mat, 0.0, 1.0)


def _build_consensus_matrix():
    rng = np.random.default_rng(20250522)

    # Exact proportional widths matched to reference (14 clusters + 1 low-quality tail block)
    block_sizes = [22, 23, 22, 23, 20, 20, 12, 14, 9, 5, 8, 4, 6, 7, 5]
    n = sum(block_sizes)  # 200
    starts = np.cumsum([0] + block_sizes[:-1])
    ends = np.cumsum(block_sizes)

    M = np.zeros((n, n), dtype=float)

    # --- Fill each diagonal block with faithful internal structure ---
    for bi, (s, e, sz) in enumerate(zip(starts, ends, block_sizes)):
        bnum = bi + 1
        if bnum == 1:
            # Mosaic plaid: coral, peach, magenta, crisp dark diagonal & white corners
            B = _smooth_block(rng, sz, 0.42, 0.24, n_smooth=1, diag_boost=0.35)
            # Sub-block structure
            B[:8, :8] += 0.16
            B[6:14, 6:14] -= 0.08
            # Sparse white pockets
            pockets = rng.random((sz, sz)) < 0.12
            pockets = pockets | pockets.T
            np.fill_diagonal(pockets, False)
            B[pockets] *= 0.22
            # Stronger diagonal ridge
            for d in range(-1, 2):
                ii = np.arange(max(0, -d), min(sz, sz - d))
                B[ii, ii + d] = np.clip(B[ii, ii + d] + (0.28 if d == 0 else 0.08), 0.0, 1.0)
            # Dark diagonal specks
            specks = [3, 6, 10, 13, 17, 19]
            for sp in specks:
                if sp < sz:
                    B[sp, sp] = 0.98
            B[0:3, 12:15] = 0.05
            B[12:15, 0:3] = 0.05
            B = np.clip(B, 0.0, 1.0)

        elif bnum == 2:
            # Warm coral/magenta block with dark bottom-left core and diagonal ridge
            B = _smooth_block(rng, sz, 0.56, 0.18, n_smooth=1, diag_boost=0.28)
            yy, xx = np.mgrid[0:sz, 0:sz]
            grad = 1.0 - 0.55 * (xx + yy) / (2.0 * sz)
            B = B * 0.72 + grad * 0.36
            # Dark core bottom-left
            B[:9, :9] = np.clip(B[:9, :9] + 0.18, 0.0, 1.0)
            # Distinct diagonal line
            for k in range(sz):
                B[k, k] = min(1.0, 0.88 + 0.10 * rng.random())
            # Subtle white flecks near right/top corner
            B[sz - 5 :, sz - 3 :] *= 0.45
            B[sz - 3 :, sz - 5 :] *= 0.45
            B = 0.5 * (B + B.T)

        elif bnum == 3:
            # Very dense dark indigo-purple square!
            B = _smooth_block(rng, sz, 0.89, 0.08, n_smooth=1, diag_boost=0.09)
            # Slightly lighter magenta/coral along top & right edge
            B[sz - 3 :, :] -= 0.22
            B[:, sz - 3 :] -= 0.22
            # Small lighter notch at top-left
            B[sz - 4 :, :4] -= 0.16
            B[:4, sz - 4 :] -= 0.16
            B = np.clip(0.5 * (B + B.T), 0.42, 1.0)

        elif bnum == 4:
            # Dramatic split internal structure: white/cream pockets + dark sub-blocks + plaid lines
            B = _smooth_block(rng, sz, 0.38, 0.22, n_smooth=1, diag_boost=0.20)
            # Strong dark lower-left sub-block
            B[:10, :10] = np.clip(_smooth_block(rng, 10, 0.76, 0.16, n_smooth=1, diag_boost=0.16), 0.0, 1.0)
            # Strong dark middle-right sub-block
            B[12:20, 12:20] = np.clip(_smooth_block(rng, 8, 0.78, 0.14, n_smooth=1, diag_boost=0.15), 0.0, 1.0)
            # Bright cream/white upper-left / lower-right off-diagonal region
            B[11:, :10] = np.clip(B[11:, :10] * 0.40, 0.0, 0.60)
            B[:10, 11:] = B[11:, :10].T
            # Striped coral/peach bands crossing through
            for idx_line in [3, 6, 12, 15, 18]:
                if idx_line < sz:
                    B[idx_line, :] = np.clip(B[idx_line, :] + 0.22, 0.0, 0.95)
                    B[:, idx_line] = B[idx_line, :]
            # Clear white corners
            B[sz - 6 :, :5] = 0.0
            B[:5, sz - 6 :] = 0.0
            B[sz - 4 :, 10:15] = rng.uniform(0.0, 0.18, (4, 5))
            B[10:15, sz - 4 :] = B[sz - 4 :, 10:15].T
            B = np.clip(0.5 * (B + B.T), 0.0, 1.0)

        elif bnum == 5:
            # Dense indigo-purple core with warm coral-magenta border
            B = _smooth_block(rng, sz, 0.84, 0.10, n_smooth=1, diag_boost=0.12)
            yy, xx = np.mgrid[0:sz, 0:sz]
            dist = np.maximum(np.abs(yy - sz / 2.0 + 0.5), np.abs(xx - sz / 2.0 + 0.5)) / (sz / 2.0)
            B = B - 0.32 * np.clip(dist - 0.48, 0.0, 1.0)
            # Crisp thin dark diagonal
            for k in range(sz):
                B[k, k] = min(1.0, 0.90 + 0.08 * rng.random())
            B = np.clip(0.5 * (B + B.T), 0.18, 1.0)

        elif bnum == 6:
            # Strong gradient from dark purple bottom-left to coral/cream top-right
            B = _smooth_block(rng, sz, 0.68, 0.16, n_smooth=1, diag_boost=0.18)
            yy, xx = np.mgrid[0:sz, 0:sz]
            grad = (xx + yy) / (2.0 * sz)
            B = B - 0.52 * (grad ** 1.4)
            B[:11, :11] = np.clip(B[:11, :11] + 0.16, 0.0, 1.0)
            for k in range(sz):
                B[k, k] = min(1.0, max(B[k, k], 0.82))
            B = np.clip(0.5 * (B + B.T), 0.06, 1.0)

        elif bnum == 7:
            # Medium purple core + pale cream patches along lower/left edge
            B = _smooth_block(rng, sz, 0.72, 0.18, n_smooth=1, diag_boost=0.18)
            B[:4, 5:] *= 0.35
            B[5:, :4] *= 0.35
            B = np.clip(0.5 * (B + B.T), 0.05, 1.0)

        elif bnum == 8:
            # Neat dark indigo core surrounded by coral-peach concentric halo
            B = _smooth_block(rng, sz, 0.58, 0.12, n_smooth=1, diag_boost=0.15)
            c = sz / 2.0 - 0.5
            yy, xx = np.mgrid[0:sz, 0:sz]
            r = np.maximum(np.abs(yy - c), np.abs(xx - c)) / (sz / 2.0)
            B = np.where(r < 0.48, 0.88 + rng.uniform(-0.06, 0.08, (sz, sz)), B - 0.18 * (r - 0.48))
            B = np.clip(0.5 * (B + B.T), 0.18, 1.0)

        elif bnum == 9:
            B = _smooth_block(rng, sz, 0.68, 0.18, n_smooth=1, diag_boost=0.20)
            B[:3, :] -= 0.25
            B[:, :3] -= 0.25
            B = np.clip(0.5 * (B + B.T), 0.10, 1.0)

        elif bnum in (10, 12):
            B = _smooth_block(rng, sz, 0.62, 0.20, n_smooth=0, diag_boost=0.24)
            B = np.clip(0.5 * (B + B.T), 0.20, 1.0)

        elif bnum in (11, 13, 14):
            B = _smooth_block(rng, sz, 0.58, 0.22, n_smooth=1, diag_boost=0.22)
            B = np.clip(0.5 * (B + B.T), 0.12, 1.0)

        else:  # LQ / tail block
            B = _smooth_block(rng, sz, 0.55, 0.22, n_smooth=0, diag_boost=0.25)
            B = np.clip(0.5 * (B + B.T), 0.18, 1.0)

        M[s:e, s:e] = B

    # --- Add characteristic sparse off-diagonal correlation streaks (symmetric!) ---
    def add_rect(r0, r1, c0, c1, val_lo, val_hi, density=0.85, smooth=False):
        r0, r1 = max(0, r0), min(n, r1)
        c0, c1 = max(0, c0), min(n, c1)
        if r1 <= r0 or c1 <= c0:
            return
        patch = rng.uniform(val_lo, val_hi, size=(r1 - r0, c1 - c0))
        if smooth:
            patch = (patch + np.roll(patch, 1, axis=0) + np.roll(patch, 1, axis=1)) / 3.0
        mask = rng.random(patch.shape) < density
        vals = np.where(mask, patch, 0.0)
        M[r0:r1, c0:c1] = np.maximum(M[r0:r1, c0:c1], vals)
        M[c0:c1, r0:r1] = np.maximum(M[c0:c1, r0:r1], vals.T)

    # Prominent dark purple vertical bar on left (aligned with block 1 right edge & block 6 height)
    add_rect(110, 128, 18, 22, 0.58, 0.95, density=0.92, smooth=True)
    # Companion coral-orange wispy bands near left edge (y=105..135, x=0..16)
    add_rect(110, 126, 0, 4, 0.22, 0.62, density=0.60, smooth=True)
    add_rect(108, 128, 7, 14, 0.07, 0.24, density=0.22, smooth=False)
    add_rect(103, 105, 0, 18, 0.08, 0.26, density=0.28, smooth=False)

    # Sparse streaks between Block 1 and Block 13/14 (top-left & bottom-right corners)
    add_rect(185, 194, 0, 5, 0.12, 0.52, density=0.45, smooth=True)
    add_rect(170, 177, 18, 23, 0.09, 0.28, density=0.28, smooth=False)
    add_rect(182, 191, 188, 194, 0.16, 0.48, density=0.42, smooth=True)

    # Subtle specks around mid-upper-left (y=162..182, x=22..40)
    add_rect(170, 176, 22, 38, 0.07, 0.20, density=0.18, smooth=False)
    add_rect(182, 189, 68, 74, 0.08, 0.28, density=0.26, smooth=True)

    # Soft tiny patch between Block 2 and Block 12/13 (symmetric)
    add_rect(177, 183, 84, 91, 0.14, 0.46, density=0.46, smooth=True)
    add_rect(162, 166, 156, 162, 0.09, 0.24, density=0.22, smooth=False)

    # Small delicate patch between Block 6 and Block 14 (far left-right margin)
    add_rect(127, 131, 189, 195, 0.18, 0.56, density=0.52, smooth=True)
    add_rect(112, 118, 189, 193, 0.07, 0.20, density=0.24, smooth=False)

    # Scattered delicate pale yellow/peach specks in lower-right & left margin
    add_rect(189, 194, 110, 118, 0.06, 0.20, density=0.22, smooth=False)
    add_rect(184, 191, 131, 138, 0.14, 0.42, density=0.35, smooth=True)
    add_rect(144, 149, 44, 50, 0.07, 0.24, density=0.18, smooth=False)
    add_rect(150, 156, 68, 76, 0.07, 0.20, density=0.16, smooth=False)
    add_rect(165, 171, 110, 116, 0.08, 0.22, density=0.18, smooth=False)
    add_rect(141, 145, 141, 146, 0.07, 0.20, density=0.16, smooth=False)
    add_rect(121, 125, 169, 174, 0.09, 0.28, density=0.22, smooth=False)
    add_rect(101, 106, 175, 180, 0.07, 0.20, density=0.18, smooth=False)

    # Random very sparse pinpoint speckles across lower-right/upper-left quadrant (matching ref texture)
    for _ in range(52):
        r = rng.integers(0, 16)
        c = rng.integers(90, 198)
        v = rng.uniform(0.08, 0.32)
        M[r, c] = max(M[r, c], v)
        M[c, r] = max(M[c, r], v)

    for _ in range(28):
        r = rng.integers(15, 50)
        c = rng.integers(155, 198)
        v = rng.uniform(0.07, 0.28)
        M[r, c] = max(M[r, c], v)
        M[c, r] = max(M[c, r], v)

    # Subtle tiny off-diagonal wisps near diagonal boundaries
    for s, e in zip(starts[:-1], ends[:-1]):
        if e + 3 < n:
            add_rect(e - 4, e + 2, e + 2, e + 5, 0.08, 0.26, density=0.30, smooth=False)

    # Symmetrize strictly
    M = np.maximum(M, M.T)
    M = np.clip(M, 0.0, 1.0)

    # Build top annotation stripe group assignments (diverse mixture of all 24 groups)
    group_ids = rng.integers(0, len(LEGEND_LABELS), size=n)
    # Give a few small adjacent runs so the bar looks authentically heterogeneous
    pos = 0
    while pos < n:
        run_len = int(rng.choice([1, 1, 1, 2, 2, 3]))
        gid = int(rng.integers(0, len(LEGEND_LABELS)))
        group_ids[pos : min(n, pos + run_len)] = gid
        pos += run_len

    return M, starts, ends, block_sizes, group_ids


# ---------------------------------------------------------------------------
# 3. Main render routine
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    legend_colors, badge_color, badge_text_color, hm_cmap, recolor = _resolve_colors()
    M, starts, ends, block_sizes, group_ids = _build_consensus_matrix()
    n = M.shape[0]

    # Reference aspect ratio: 1101 x 1023 -> AR = 1.0762
    fig = plt.figure(figsize=(8.6, 7.99), facecolor="#FFFFFF")

    # Main heatmap axes (matches ref box proportions)
    hm_left, hm_bottom, hm_width, hm_height = 0.242, 0.052, 0.692, 0.804
    ax = fig.add_axes([hm_left, hm_bottom, hm_width, hm_height])

    # Top annotation stripe axes directly touching top edge of heatmap
    bar_height = 0.022
    ax_bar = fig.add_axes([hm_left, hm_bottom + hm_height, hm_width, bar_height])

    # Left vertical contiguous legend axes
    leg_left = 0.052
    leg_width = 0.032
    leg_bottom = hm_bottom + 0.008
    leg_height = hm_height + bar_height - 0.016
    ax_leg = fig.add_axes([leg_left, leg_bottom, leg_width, leg_height])

    # --- Heatmap ---
    ax.imshow(
        M,
        origin="lower",
        interpolation="nearest",
        aspect="auto",
        cmap=hm_cmap,
        vmin=0.0,
        vmax=1.0,
        extent=(0, n, 0, n),
    )

    # Crisp black outline around each diagonal block
    for s, e, sz in zip(starts, ends, block_sizes):
        rect = mpatches.Rectangle(
            (s, s),
            sz,
            sz,
            linewidth=1.15,
            edgecolor="#141414",
            facecolor="none",
            zorder=4,
        )
        ax.add_patch(rect)

    # Outer heatmap border
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_edgecolor("#1A1A1A")
        spine.set_linewidth(1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(0, n)
    ax.set_ylim(0, n)

    # --- Cluster circle badges (matching exact alternating sides of reference) ---
    # side: 'right', 'left', 'right_low', 'corner'
    badge_specs = [
        ("1",  "right",     10.8),
        ("2",  "right",     10.8),
        ("3",  "right",     10.8),
        ("4",  "right",     10.8),
        ("5",  "right",     10.8),
        ("6",  "right",     10.8),
        ("7",  "right",     10.8),
        ("8",  "right",     10.8),
        ("9",  "left",      10.8),
        ("10", "right_low", 10.4),
        ("11", "left",      10.4),
        ("12", "right_low", 10.4),
        ("13", "right_low", 10.4),
        ("14", "left",      10.4),
        ("低质", "corner",   8.2),
    ]

    # Axis data-aspect correction so circles stay visually round!
    fig_w, fig_h = fig.get_size_inches()
    phys_w = hm_width * fig_w
    phys_h = hm_height * fig_h
    r_x = 5.5
    r_y = r_x * (phys_w / phys_h)

    for bi, (label, side, fsize) in enumerate(badge_specs):
        s, e = starts[bi], ends[bi]
        mid = 0.5 * (s + e)

        if side == "right":
            cx, cy = e + 9.2, mid
        elif side == "left":
            cx, cy = s - 9.2, mid
        elif side == "right_low":
            if bi == 9:   # 10
                cx, cy = e + 10.0, s - 5.2
            elif bi == 11:  # 12
                cx, cy = e + 9.0, s - 5.6
            elif bi == 12:  # 13
                cx, cy = e + 8.8, s - 3.6
            else:
                cx, cy = e + 9.2, s - 4.0
        else:  # "corner" (低质)
            cx, cy = e + 5.2, e - 5.6

        # Slightly wider badge for 2-character Chinese tag "低质"
        rx_use = r_x * (1.16 if len(label) > 1 and not label.isdigit() else 1.0)
        ry_use = r_y * (1.00 if len(label) > 1 and not label.isdigit() else 1.0)

        ellipse = mpatches.Ellipse(
            (cx, cy),
            width=2.0 * rx_use,
            height=2.0 * ry_use,
            facecolor=badge_color,
            edgecolor="none",
            zorder=6,
            clip_on=False,
        )
        ax.add_patch(ellipse)
        ax.text(
            cx,
            cy,
            label,
            ha="center",
            va="center",
            fontsize=fsize,
            color=badge_text_color,
            fontweight="normal",
            zorder=7,
            clip_on=False,
        )

    # --- Top annotation stripe bar ---
    bar_cmap = ListedColormap(legend_colors)
    ax_bar.imshow(
        group_ids[np.newaxis, :],
        origin="lower",
        interpolation="nearest",
        aspect="auto",
        cmap=bar_cmap,
        vmin=-0.5,
        vmax=len(legend_colors) - 0.5,
        extent=(0, n, 0, 1),
    )
    for spine_name, spine in ax_bar.spines.items():
        spine.set_visible(True)
        spine.set_edgecolor("#6E6E6E" if spine_name != "bottom" else "#1A1A1A")
        spine.set_linewidth(0.75 if spine_name != "bottom" else 1.0)
    ax_bar.set_xticks([])
    ax_bar.set_yticks([])

    # --- Title above annotation bar (left-aligned with heatmap) ---
    fig.text(
        hm_left,
        hm_bottom + hm_height + bar_height + 0.012,
        "共识关联矩阵",
        ha="left",
        va="bottom",
        fontsize=19,
        color="#1A1A1A",
        fontweight="normal",
    )

    # --- Panel label "A" (top-left) ---
    fig.text(
        0.055,
        0.942,
        "A",
        ha="left",
        va="top",
        fontsize=28,
        color="#000000",
        fontweight="bold",
    )

    # --- Left contiguous 24-entry color legend ---
    n_leg = len(LEGEND_LABELS)
    for i in range(n_leg):
        # Top-to-bottom ordering matches reference (index 0 at top)
        y_pos = n_leg - 1 - i
        rect = mpatches.Rectangle(
            (0.0, y_pos),
            1.0,
            1.0,
            facecolor=legend_colors[i],
            edgecolor="none",
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            1.30,
            y_pos + 0.5,
            LEGEND_LABELS[i],
            ha="left",
            va="center",
            fontsize=12.0,
            color="#1F1F1F",
            clip_on=False,
        )
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, n_leg)
    ax_leg.axis("off")

    # Subtle marker in recolor check mode is handled naturally by palette/cmap replacement above
    _ = recolor

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)
