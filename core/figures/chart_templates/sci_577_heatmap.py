# -*- coding: utf-8 -*-
"""d00577: 多通道空间响应率热图与双向序列矩阵 (Neuron Fig. 1 1:1 复刻)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return original colors by default; switch when NMA theme env vars are set."""
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS", "") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP", "") or "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        c_red = pal[0]
        c_blue = pal[1] if len(pal) > 1 else "#3C5488"
        c_orange = pal[2] if len(pal) > 2 else "#F39B7F"
        c_star = pal[3] if len(pal) > 3 else pal[0]
    else:
        c_red = "#E61E18"
        c_blue = "#1C2CE0"
        c_orange = "#F07A28"
        c_star = "#E61E18"

    cmap_name = cmap_env if cmap_env else "jet"
    cmap = plt.get_cmap(cmap_name)
    return c_red, c_blue, c_orange, c_star, cmap


def _draw_probe_icon(ax, cx, cy, scale=1.0, angle_deg=0.0):
    """Draw a minimal geometric autonomous rover / probe silhouette (domain-desensitized)."""
    theta = np.deg2rad(angle_deg)
    rot = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])

    def _xf(pts):
        p = np.asarray(pts, dtype=float) * scale
        return (p @ rot.T) + np.array([cx, cy])

    # Chassis body (rounded-ish diamond/hexagon)
    body = _xf([
        [0.0, 0.022],
        [0.0085, 0.009],
        [0.0095, -0.010],
        [0.0055, -0.018],
        [-0.0055, -0.018],
        [-0.0095, -0.010],
        [-0.0085, 0.009],
    ])
    ax.add_patch(Polygon(body, closed=True, facecolor="#2E2B29", edgecolor="#1A1817", linewidth=0.5, zorder=6))
    # Rear sensor deck highlight
    deck = _xf([
        [0.0, 0.011],
        [0.0052, 0.003],
        [0.0045, -0.009],
        [-0.0045, -0.009],
        [-0.0052, 0.003],
    ])
    ax.add_patch(Polygon(deck, closed=True, facecolor="#6E6A66", edgecolor="none", zorder=7))
    # Forward heading node
    nose = _xf([[0.0, 0.020]])[0]
    ax.add_patch(Circle((nose[0], nose[1]), 0.0028 * scale, facecolor="#D8D4CE", edgecolor="#22201E", linewidth=0.4, zorder=8))
    # Side wheels / stabilizers
    for sx in (-0.0108, 0.0108):
        for sy in (0.004, -0.010):
            w = _xf([[sx, sy]])[0]
            ax.add_patch(Circle((w[0], w[1]), 0.0022 * scale, facecolor="#4A4644", edgecolor="none", zorder=5))


def _draw_panel_a(ax, c_orange):
    """Draw the three-branch symmetric test track schematic (panel A)."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Observation zone trapezoid (top)
    trap = Polygon(
        [(0.34, 0.80), (0.64, 0.80), (0.58, 0.96), (0.40, 0.96)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor=c_orange,
        linewidth=1.7,
        zorder=2,
    )
    ax.add_patch(trap)
    _draw_probe_icon(ax, 0.49, 0.875, scale=2.9, angle_deg=0.0)
    ax.text(0.32, 0.94, "观测区", fontsize=9.2, fontweight="bold", ha="right", va="center", color="#111111")
    # Small orange node dots below trapezoid corners
    ax.add_patch(Circle((0.365, 0.775), 0.017, facecolor=c_orange, edgecolor="none", zorder=4))
    ax.add_patch(Circle((0.615, 0.775), 0.017, facecolor=c_orange, edgecolor="none", zorder=4))

    # Track walls (double-edged narrow gray/black corridors)
    # Top horizontal corridor
    ax.add_patch(Rectangle((0.15, 0.650), 0.68, 0.048, facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.2, zorder=1))
    # Left slanted arm (E -> R)
    left_arm = Polygon(
        [(0.31, 0.08), (0.355, 0.08), (0.195, 0.65), (0.150, 0.65)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="#383838",
        linewidth=1.2,
        zorder=1,
    )
    ax.add_patch(left_arm)
    # Right slanted arm (E -> R)
    right_arm = Polygon(
        [(0.625, 0.08), (0.670, 0.08), (0.830, 0.65), (0.785, 0.65)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="#383838",
        linewidth=1.2,
        zorder=1,
    )
    ax.add_patch(right_arm)
    # Center vertical arm (S -> top junction)
    ax.add_patch(Rectangle((0.466, 0.08), 0.048, 0.57, facecolor="#FFFFFF", edgecolor="#383838", linewidth=1.2, zorder=1))

    # Orange reference nodes (R) at top-left and top-right
    ax.add_patch(Circle((0.172, 0.674), 0.042, facecolor=c_orange, edgecolor="#383838", linewidth=0.8, zorder=5))
    ax.add_patch(Circle((0.808, 0.674), 0.042, facecolor=c_orange, edgecolor="#383838", linewidth=0.8, zorder=5))

    # Dashed gray path arrows inside corridors
    arrow_kw = dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", linestyle="--", color="#6C6C6C", linewidth=1.15, zorder=4)
    # Center up
    ax.add_patch(FancyArrowPatch((0.490, 0.25), (0.490, 0.64), **arrow_kw))
    # Top left & right
    ax.add_patch(FancyArrowPatch((0.47, 0.674), (0.225, 0.674), **arrow_kw))
    ax.add_patch(FancyArrowPatch((0.51, 0.674), (0.755, 0.674), **arrow_kw))
    # Side arms down
    ax.add_patch(FancyArrowPatch((0.184, 0.61), (0.318, 0.14), **arrow_kw))
    ax.add_patch(FancyArrowPatch((0.796, 0.61), (0.662, 0.14), **arrow_kw))

    # Bottom mobile probe icon on center start arm
    _draw_probe_icon(ax, 0.490, 0.170, scale=2.7, angle_deg=0.0)

    # Labels R, S, E
    ax.text(0.095, 0.674, "R", fontsize=11.0, ha="right", va="center", color="#111111")
    ax.text(0.885, 0.674, "R", fontsize=11.0, ha="left", va="center", color="#111111")
    ax.text(0.335, 0.015, "E", fontsize=10.5, ha="center", va="center", color="#111111")
    ax.text(0.490, 0.015, "S", fontsize=10.5, ha="center", va="center", color="#111111")
    ax.text(0.645, 0.015, "E", fontsize=10.5, ha="center", va="center", color="#111111")

    # Main track callout (replaces "Demo")
    ax.plot([0.215, 0.285], [0.165, 0.205], color="#333333", linewidth=0.9)
    ax.text(0.205, 0.155, "主通道", fontsize=8.8, ha="right", va="center", color="#111111")

    # 30 cm vertical scale bar
    ax.plot([0.895, 0.895], [0.22, 0.42], color="#111111", linewidth=1.6)
    ax.text(0.895, 0.155, "30 cm", fontsize=8.2, ha="center", va="center", color="#111111")


def _draw_route_arrow(fig, x0, y0, w, h, kind, color="#000000", lw=2.3, labels=None):
    """Draw thick black or colored schematic trajectory arrows directly on figure coords.

    kind:
      'right_out': S -> up -> right -> R
      'left_out':  S -> up -> left -> R
      'right_in':  R -> down-left -> E  (arrow pointing down-left)
      'left_in':   R -> down-right -> E (arrow pointing down-right)
      'right_in_rev': E -> up-right -> R (arrow pointing up-right)
      'left_in_rev':  E -> up-left -> R  (arrow pointing up-left)
      'right_out_rev': R -> left -> down -> S
      'left_out_rev':  R -> right -> down -> S
    """
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(-0.18, 1.18)
    ax.set_ylim(-0.18, 1.18)
    ax.axis("off")

    hw = 0.26 * (lw / 2.3)
    hl = 0.30 * (lw / 2.3)

    if kind == "right_out":
        ax.plot([0.12, 0.12, 0.72], [0.06, 0.88, 0.88], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.70, 0.88 - hw * 0.48), (1.00, 0.88), (0.70, 0.88 + hw * 0.48)], closed=True, facecolor=color, edgecolor="none"))
        if labels:
            ax.text(0.12, -0.04, labels[0], fontsize=8.8, ha="center", va="top", color="#111111")
            ax.text(1.06, 0.88, labels[1], fontsize=8.8, ha="left", va="center", color="#111111")
    elif kind == "right_out_rev":
        ax.plot([0.88, 0.88, 0.88], [0.88, 0.88, 0.88], color=color, lw=0)  # no-op
        ax.plot([0.92, 0.14, 0.14], [0.88, 0.88, 0.24], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.14 - hw * 0.48, 0.26), (0.14, -0.04), (0.14 + hw * 0.48, 0.26)], closed=True, facecolor=color, edgecolor="none"))
        if labels:
            ax.text(0.14, -0.10, labels[0], fontsize=8.0, ha="center", va="top", color="#111111")
            ax.text(0.98, 0.88, labels[1], fontsize=8.0, ha="left", va="center", color="#111111")
    elif kind == "left_out":
        ax.plot([0.88, 0.88, 0.28], [0.06, 0.88, 0.88], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.30, 0.88 - hw * 0.48), (0.00, 0.88), (0.30, 0.88 + hw * 0.48)], closed=True, facecolor=color, edgecolor="none"))
        if labels:
            ax.text(0.88, -0.04, labels[0], fontsize=8.8, ha="center", va="top", color="#111111")
            ax.text(-0.06, 0.88, labels[1], fontsize=8.8, ha="right", va="center", color="#111111")
    elif kind == "left_out_rev":
        ax.plot([0.08, 0.86, 0.86], [0.88, 0.88, 0.24], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.86 - hw * 0.48, 0.26), (0.86, -0.04), (0.86 + hw * 0.48, 0.26)], closed=True, facecolor=color, edgecolor="none"))
    elif kind == "right_in":
        ax.add_patch(FancyArrowPatch((0.80, 0.90), (0.20, 0.04), arrowstyle="-|>,head_width=3.6,head_length=5.2", color=color, linewidth=lw, mutation_scale=1.0))
        if labels:
            ax.text(0.86, 0.92, labels[0], fontsize=8.8, ha="left", va="center", color="#111111")
            ax.text(0.14, 0.02, labels[1], fontsize=8.8, ha="right", va="center", color="#111111")
    elif kind == "left_in":
        ax.add_patch(FancyArrowPatch((0.20, 0.90), (0.80, 0.04), arrowstyle="-|>,head_width=3.6,head_length=5.2", color=color, linewidth=lw, mutation_scale=1.0))
        if labels:
            ax.text(0.14, 0.92, labels[0], fontsize=8.8, ha="right", va="center", color="#111111")
            ax.text(0.86, 0.02, labels[1], fontsize=8.8, ha="left", va="center", color="#111111")
    elif kind == "right_in_rev":
        ax.add_patch(FancyArrowPatch((0.20, 0.04), (0.82, 0.92), arrowstyle="-|>,head_width=3.6,head_length=5.2", color=color, linewidth=lw, mutation_scale=1.0))
        if labels:
            ax.text(0.14, 0.02, labels[0], fontsize=8.0, ha="right", va="center", color="#111111")
            ax.text(0.86, 0.92, labels[1], fontsize=8.0, ha="left", va="center", color="#111111")
    elif kind == "left_in_rev":
        ax.add_patch(FancyArrowPatch((0.80, 0.04), (0.18, 0.92), arrowstyle="-|>,head_width=3.6,head_length=5.2", color=color, linewidth=lw, mutation_scale=1.0))
        if labels:
            ax.text(0.86, 0.02, labels[0], fontsize=8.0, ha="left", va="center", color="#111111")
            ax.text(0.14, 0.92, labels[1], fontsize=8.0, ha="right", va="center", color="#111111")
    elif kind == "up_right_bent":
        ax.plot([0.14, 0.14, 0.72], [0.06, 0.86, 0.86], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.70, 0.86 - hw * 0.48), (1.00, 0.86), (0.70, 0.86 + hw * 0.48)], closed=True, facecolor=color, edgecolor="none"))
    elif kind == "up_left_bent":
        ax.plot([0.86, 0.86, 0.28], [0.06, 0.86, 0.86], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.30, 0.86 - hw * 0.48), (0.00, 0.86), (0.30, 0.86 + hw * 0.48)], closed=True, facecolor=color, edgecolor="none"))
    elif kind == "down_right_bent":
        ax.plot([0.86, 0.16, 0.16], [0.88, 0.88, 0.26], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.16 - hw * 0.48, 0.28), (0.16, -0.02), (0.16 + hw * 0.48, 0.28)], closed=True, facecolor=color, edgecolor="none"))
    elif kind == "down_left_bent":
        ax.plot([0.14, 0.84, 0.84], [0.88, 0.88, 0.26], color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        ax.add_patch(Polygon([(0.84 - hw * 0.48, 0.28), (0.84, -0.02), (0.84 + hw * 0.48, 0.28)], closed=True, facecolor=color, edgecolor="none"))
    return ax


def _draw_template_ridges(fig, x0, y0, w, h, n_cells, color, seed=0, show_nums=False, slope_dir=1):
    """Draw stacked 1D spatial tuning ridge plots (place-field-like profiles)."""
    rng = np.random.default_rng(seed)
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.4, n_cells + 0.65)
    ax.axis("off")

    xs = np.linspace(0.0, 1.0, 160)
    for i in range(n_cells):
        # row i=0 at top, i=n_cells-1 at bottom
        y_base = n_cells - 1 - i
        frac = (i + 0.5) / max(n_cells, 1)
        if slope_dir > 0:
            center = 0.10 + 0.78 * frac + rng.normal(0.0, 0.032)
        else:
            center = 0.90 - 0.78 * frac + rng.normal(0.0, 0.032)
        center = float(np.clip(center, 0.08, 0.92))
        sigma = float(rng.uniform(0.034, 0.072))
        amp = float(rng.uniform(0.70, 1.38))
        curve = amp * np.exp(-0.5 * ((xs - center) / sigma) ** 2)
        # Occasional minor secondary lobe for authentic irregularity
        if rng.random() < 0.35:
            c2 = float(np.clip(center + rng.choice([-1, 1]) * rng.uniform(0.14, 0.28), 0.06, 0.94))
            curve += float(rng.uniform(0.22, 0.50)) * np.exp(-0.5 * ((xs - c2) / rng.uniform(0.025, 0.05)) ** 2)
        # Slightly noisy serrated profile matching histogrammed empirical rates
        serr = 1.0 + 0.14 * rng.standard_normal(xs.size)
        serr = gaussian_filter(serr, sigma=0.95)
        curve = np.clip(curve * serr, 0.0, 1.62)
        mask = curve > 0.07
        # Draw only non-zero lobes (no full-width horizontal baseline across empty space)
        ax.fill_between(
            xs, y_base, y_base + curve,
            where=mask, interpolate=True,
            facecolor=color, edgecolor=color, linewidth=0.2, alpha=0.95, zorder=n_cells - i
        )

    if show_nums:
        ax.text(1.04, n_cells - 0.9, "1", fontsize=8.8, ha="left", va="center", color="#111111")
        ax.text(1.04, 0.2, str(n_cells), fontsize=8.8, ha="left", va="center", color="#111111")
    return ax


def _make_posterior_map(n_pos, n_t, mode="diag_up", seed=0, sharpness=2.2, gap_prob=0.14, peak_jitter=0.04):
    """Synthesize a crisp, authentic Bayesian-like posterior probability strip."""
    rng = np.random.default_rng(seed)
    arr = np.zeros((n_pos, n_t), dtype=float)
    y_grid = np.arange(n_pos, dtype=float)

    for t in range(n_t):
        frac = (t + 0.5) / n_t
        if mode == "diag_up":
            mu = frac * (n_pos - 1)
        elif mode == "diag_down":
            mu = (1.0 - frac) * (n_pos - 1)
        elif mode == "step_up":
            mu = (0.12 + 0.82 * frac) * (n_pos - 1)
        elif mode == "step_down":
            mu = (0.88 - 0.82 * frac) * (n_pos - 1)
        else:
            mu = frac * (n_pos - 1)

        if rng.random() < gap_prob:
            # Sparse column with weak diffused activity
            bg_c = rng.uniform(0, n_pos - 1)
            arr[:, t] = rng.uniform(0.08, 0.35) * np.exp(-0.5 * ((y_grid - bg_c) / 2.2) ** 2)
        else:
            jit = rng.normal(0.0, peak_jitter * n_pos)
            sig = rng.uniform(1.2, sharpness)
            amp = rng.uniform(0.68, 1.05)
            arr[:, t] = amp * np.exp(-0.5 * ((y_grid - (mu + jit)) / sig) ** 2)
            # Small secondary noise hotspot
            if rng.random() < 0.25:
                c2 = rng.uniform(0, n_pos - 1)
                arr[:, t] += rng.uniform(0.10, 0.36) * np.exp(-0.5 * ((y_grid - c2) / rng.uniform(1.0, 2.5)) ** 2)

    # Normalize each column slightly like probability distribution
    arr = gaussian_filter(arr, sigma=(0.45, 0.22))
    mx = np.max(arr)
    if mx > 0:
        arr = arr / mx
    # Crisp dark-blue floor
    arr = np.power(np.clip(arr, 0.0, 1.0), 1.18)
    return arr


def _draw_stacked_heatmap(fig, x0, y0, w, h, bands, cmap, score_inside=True, side_labels=None):
    """Draw 2-band or 3-band stacked heatmap separated by crisp white horizontal lines.

    bands: list of dicts {mode, seed, score, score_pos, n_pos, n_t, sharpness, gap_prob}
    """
    n_b = len(bands)
    ax = fig.add_axes([x0, y0, w, h])
    # Display top-to-bottom equal heights
    n_t = bands[0].get("n_t", 14)
    rows = []
    dividers = []
    row_cursor = 0
    for idx, b in enumerate(bands):
        n_pos = b.get("n_pos", 20)
        mat = _make_posterior_map(
            n_pos,
            n_t,
            mode=b.get("mode", "diag_up"),
            seed=b.get("seed", idx),
            sharpness=b.get("sharpness", 2.1),
            gap_prob=b.get("gap_prob", 0.14),
            peak_jitter=b.get("peak_jitter", 0.045),
        )
        # origin='lower' inside each band means row 0 is bottom of band -> flip vertically to stack top-to-bottom
        rows.append(mat[::-1, :])
        row_cursor += n_pos
        if idx < n_b - 1:
            dividers.append(row_cursor)
    full = np.vstack(rows)
    ax.imshow(full, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="nearest")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    for dy in dividers:
        ax.axhline(dy - 0.5, color="#FFFFFF", linewidth=1.45, zorder=5)

    total_h = full.shape[0]
    if score_inside:
        y_start = 0
        for b in bands:
            n_pos = b.get("n_pos", 20)
            sc = b.get("score", "")
            pos_tag = b.get("score_pos", "top")
            if sc:
                if pos_tag == "top":
                    ty = y_start + 3.0
                    va = "top"
                elif pos_tag == "bottom":
                    ty = y_start + n_pos - 2.2
                    va = "bottom"
                elif pos_tag == "top_above_div":
                    ty = y_start + n_pos - 2.0
                    va = "bottom"
                else:
                    ty = y_start + 2.2
                    va = "top"
                tx = b.get("score_x", n_t * 0.42 if pos_tag in ("top", "top_above_div") else n_t * 0.56)
                ax.text(tx, ty, sc, color="#FFFFFF", fontsize=8.8, ha="center", va=va, fontweight="normal", zorder=6)
            y_start += n_pos

    if side_labels:
        # e.g. ('S', 'R', 'E')
        ax.text(-0.8, 1.0, side_labels[0], fontsize=9.0, ha="right", va="top", color="#111111")
        ax.text(-0.8, dividers[0] - 0.5, side_labels[1], fontsize=9.0, ha="right", va="center", color="#111111")
        ax.text(-0.8, total_h - 1.0, side_labels[2], fontsize=9.0, ha="right", va="bottom", color="#111111")
    return ax


def _draw_chevron_raster(fig, x0, y0, w, h, color, seed=0, show_labels=False, scale_text="40 ms", scale_pos=0.68, scale_w=0.28, triple=False, triple_dirs=None, triple_colors=None):
    """Draw zoomed-in sequence spike raster (V-shaped chevron or 3-segment sequence)."""
    rng = np.random.default_rng(seed)
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    segs = []
    seg_colors = []

    if not triple:
        # Top half: diagonal down-right (forward)
        n_top = 12
        for i in range(n_top):
            yy = 0.94 - i * (0.40 / n_top)
            xx = 0.14 + (i / n_top) * 0.68 + rng.normal(0.0, 0.045)
            xx = float(np.clip(xx, 0.04, 0.95))
            segs.append([(xx, yy - 0.017), (xx, yy + 0.017)])
            seg_colors.append(color)
            if rng.random() < 0.45:
                x2 = float(np.clip(xx + rng.uniform(0.018, 0.042), 0.04, 0.96))
                segs.append([(x2, yy - 0.017), (x2, yy + 0.017)])
                seg_colors.append(color)
            if rng.random() < 0.25:
                x3 = float(np.clip(xx + rng.uniform(0.045, 0.085), 0.04, 0.96))
                segs.append([(x3, yy - 0.017), (x3, yy + 0.017)])
                seg_colors.append(color)

        # Bottom half: diagonal up-right (reverse)
        n_bot = 11
        for i in range(n_bot):
            yy = 0.10 + i * (0.39 / n_bot)
            xx = 0.16 + (i / n_bot) * 0.66 + rng.normal(0.0, 0.048)
            xx = float(np.clip(xx, 0.04, 0.95))
            segs.append([(xx, yy - 0.017), (xx, yy + 0.017)])
            seg_colors.append(color)
            if rng.random() < 0.48:
                x2 = float(np.clip(xx + rng.uniform(0.018, 0.045), 0.04, 0.96))
                segs.append([(x2, yy - 0.017), (x2, yy + 0.017)])
                seg_colors.append(color)
            if rng.random() < 0.22:
                x3 = float(np.clip(xx - rng.uniform(0.03, 0.065), 0.04, 0.96))
                segs.append([(x3, yy - 0.017), (x3, yy + 0.017)])
                seg_colors.append(color)

        # Dashed gray trend arrows
        arr_kw = dict(arrowstyle="-|>,head_width=2.6,head_length=4.0", linestyle="--", color="#777777", linewidth=1.15, mutation_scale=1.0)
        ax.add_patch(FancyArrowPatch((0.08, 0.94), (0.64, 0.56), **arr_kw))
        ax.add_patch(FancyArrowPatch((0.08, 0.13), (0.66, 0.49), **arr_kw))

        if show_labels:
            ax.text(0.17, 0.80, "正向", fontsize=8.6, rotation=-35, ha="center", va="center", color="#222222")
            ax.text(0.18, 0.27, "反向", fontsize=8.6, rotation=32, ha="center", va="center", color="#222222")
    else:
        # Three stacked sub-bands for tRE
        y_bands = [(0.68, 0.96), (0.37, 0.63), (0.08, 0.32)]
        dirs = triple_dirs or [1, 1, 1]
        cols = triple_colors or [color, color, color]
        arr_kw = dict(arrowstyle="-|>,head_width=2.4,head_length=3.8", linestyle="--", color="#777777", linewidth=1.05, mutation_scale=1.0)
        for (ylo, yhi), d, col in zip(y_bands, dirs, cols):
            n_ch = 9
            for i in range(n_ch):
                frac = i / max(n_ch - 1, 1)
                yy = ylo + frac * (yhi - ylo)
                if d > 0:
                    xx = 0.26 + frac * 0.56 + rng.normal(0.0, 0.045)
                else:
                    xx = 0.80 - frac * 0.54 + rng.normal(0.0, 0.045)
                xx = float(np.clip(xx, 0.08, 0.95))
                segs.append([(xx, yy - 0.014), (xx, yy + 0.014)])
                seg_colors.append(col)
                if rng.random() < 0.42:
                    x2 = float(np.clip(xx + rng.uniform(0.02, 0.05), 0.08, 0.96))
                    segs.append([(x2, yy - 0.014), (x2, yy + 0.014)])
                    seg_colors.append(col)
            if d > 0:
                ax.add_patch(FancyArrowPatch((0.12, ylo + 0.01), (0.58, yhi - 0.01), **arr_kw))
            else:
                ax.add_patch(FancyArrowPatch((0.16, yhi - 0.01), (0.64, ylo + 0.01), **arr_kw))

    lc = LineCollection(segs, colors=seg_colors, linewidths=1.05, zorder=3)
    ax.add_collection(lc)

    # Scale bar below
    if scale_text:
        sx0 = scale_pos - scale_w * 0.5
        sx1 = scale_pos + scale_w * 0.5
        ax.plot([sx0, sx1], [0.018, 0.018], color="#111111", linewidth=1.6, clip_on=False)
        ax.text(scale_pos, -0.028, scale_text, fontsize=7.6, ha="center", va="top", color="#111111", clip_on=False)
    return ax


def _draw_macro_panel(fig, x0, y0_ras, w, h_ras, y0_lfp, h_lfp, title, c_star, seed=0, burst_t=0.57, show_yaxis=True, show_3s=True, density=1.0):
    """Draw the macro high-frequency envelope waveform + 61-channel spike raster."""
    rng = np.random.default_rng(seed)
    n_pts = 2600
    t = np.linspace(0.0, 1.0, n_pts)

    # High-frequency burst trace
    env = 0.055 + 0.018 * np.abs(rng.standard_normal(n_pts))
    env = gaussian_filter(env, sigma=4.0)
    burst_centers = [0.09, burst_t, 0.77, 0.90] if show_3s else [0.16, burst_t, 0.62, 0.85]
    burst_amps = [0.22, 0.52, 0.28, 0.16] if show_3s else [0.20, 0.54, 0.31, 0.19]
    for bc, ba in zip(burst_centers, burst_amps):
        bw = 0.0085 if bc != burst_t else 0.010
        env += ba * np.exp(-0.5 * ((t - bc) / bw) ** 2)
    wave = env * np.sin(2.0 * np.pi * t * 185.0 + rng.uniform(0, 6)) * (0.65 + 0.45 * rng.standard_normal(n_pts))
    wave = np.clip(wave, -0.58, 0.58)

    ax_lfp = fig.add_axes([x0, y0_lfp, w, h_lfp])
    ax_lfp.plot(t, wave, color="#111111", linewidth=0.72)
    ax_lfp.set_xlim(0.0, 1.0)
    ax_lfp.set_ylim(-0.62, 0.76)
    ax_lfp.set_xticks([])
    if show_yaxis:
        ax_lfp.set_yticks([-0.5, 0.0, 0.5])
        ax_lfp.set_yticklabels(["-0.5", "0", "0.5"], fontsize=8.0)
        ax_lfp.spines["left"].set_visible(True)
        ax_lfp.spines["left"].set_linewidth(0.85)
        ax_lfp.text(-0.088, 0.0, "高频振荡\n(mV)", fontsize=8.2, ha="right", va="center", color="#111111", transform=ax_lfp.get_yaxis_transform())
    else:
        ax_lfp.set_yticks([])
        ax_lfp.spines["left"].set_visible(False)
    for sp_name in ("top", "right", "bottom"):
        ax_lfp.spines[sp_name].set_visible(False)

    # Red asterisk above main burst (clear separation below title)
    ax_lfp.text(burst_t, 0.56, "*", fontsize=16.5, fontweight="bold", color=c_star, ha="center", va="center", zorder=8)
    ax_lfp.text(0.50, 1.12, title, fontsize=11.6, ha="center", va="bottom", color="#111111", transform=ax_lfp.transAxes)

    # 61-channel spike raster
    ax_ras = fig.add_axes([x0, y0_ras, w, h_ras])
    ax_ras.set_xlim(0.0, 1.0)
    ax_ras.set_ylim(0.0, 62.0)
    ax_ras.set_xticks([])
    ax_ras.set_yticks([])
    for sp in ax_ras.spines.values():
        sp.set_visible(False)

    segs = []
    # Background sparse spikes
    n_bg = int(280 * density)
    bt = rng.uniform(0.01, 0.99, n_bg)
    by = rng.integers(1, 62, n_bg)
    for tx, ty in zip(bt, by):
        segs.append([(tx, ty - 0.42), (tx, ty + 0.42)])

    # Synchronous vertical burst events matching waveform peaks
    for bc, ba in zip(burst_centers, burst_amps):
        n_sp = int(26 + 52 * ba * density)
        for _ in range(n_sp):
            tx = float(np.clip(bc + rng.normal(0.0, 0.0052), 0.01, 0.99))
            ty = int(rng.integers(1, 62))
            segs.append([(tx, ty - 0.45), (tx, ty + 0.45)])
    # A few smaller background mini-bursts
    for bc in rng.uniform(0.05, 0.95, 5):
        n_sp = int(rng.integers(7, 16))
        for _ in range(n_sp):
            tx = float(np.clip(bc + rng.normal(0.0, 0.004), 0.01, 0.99))
            ty = int(rng.integers(1, 62))
            segs.append([(tx, ty - 0.42), (tx, ty + 0.42)])

    ax_ras.add_collection(LineCollection(segs, colors="#111111", linewidths=1.08))

    if show_yaxis:
        ax_ras.text(-0.015, 59.5, "1", fontsize=8.4, ha="right", va="center", color="#111111")
        ax_ras.text(-0.015, 2.5, "61", fontsize=8.4, ha="right", va="center", color="#111111")
        ax_ras.text(-0.072, 31.0, "通道编号", fontsize=9.0, rotation=90, ha="center", va="center", color="#111111")

    if show_3s:
        ax_ras.add_patch(Rectangle((0.21, 13.0), 0.30, 14.5, facecolor="#FFFFFF", edgecolor="none", alpha=0.92, zorder=5))
        ax_ras.plot([0.23, 0.49], [16.5, 16.5], color="#111111", linewidth=1.8, zorder=6)
        ax_ras.text(0.36, 19.5, "3 s", fontsize=9.2, ha="center", va="bottom", color="#111111", zorder=6)

    # Highlight rectangle around main burst event
    bw_rect = 0.028
    rect_x0 = burst_t - bw_rect * 0.5
    rect_x1 = burst_t + bw_rect * 0.5
    ax_ras.add_patch(Rectangle((rect_x0, 0.5), bw_rect, 60.5, facecolor="none", edgecolor="#222222", linewidth=0.75, zorder=6))

    # Return figure coordinates of rectangle bottom corners for zoom connector lines
    fig_x0 = x0 + rect_x0 * w
    fig_x1 = x0 + rect_x1 * w
    fig_y = y0_ras + (0.5 / 62.0) * h_ras
    return fig_x0, fig_x1, fig_y


def _draw_boxed_frame(fig, x0, y0, w, h, lw=0.95):
    """Draw a crisp rectangular border directly in figure coordinates."""
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-1)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    ax.add_patch(Rectangle((x0, y0), w, h, facecolor="none", edgecolor="#1A1A1A", linewidth=lw, transform=ax.transAxes))


def build_figure(out_png: Path):
    c_red, c_blue, c_orange, c_star, cmap = _resolve_colors()

    # Exact target aspect ratio: 2890 / 4151 = 0.6962
    fig = plt.figure(figsize=(10.0, 14.36), facecolor="#FFFFFF")

    # Invisible full-canvas helper axis for clean panel labels & connector lines
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    # ---------------- Panel A: Schematic ----------------
    ax_bg.text(0.012, 0.979, "A", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax_a = fig.add_axes([0.025, 0.855, 0.245, 0.132])
    _draw_panel_a(ax_a, c_orange)

    # ---------------- Panel B: Spatial Template Profiles ----------------
    ax_bg.text(0.280, 0.979, "B", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    b_specs = [
        ("右侧去程", 0.295, "right_out", ("S", "R"), 12, c_red, 101, 1),
        ("右侧回程", 0.460, "right_in", ("R", "E"), 10, c_red, 102, 1),
        ("左侧去程", 0.625, "left_out", ("S", "R"), 13, c_blue, 103, 1),
        ("左侧回程", 0.790, "left_in", ("R", "E"), 11, c_blue, 104, 1),
    ]
    for title, bx, akind, alabs, n_ch, col, sd, sdir in b_specs:
        ax_bg.text(bx + 0.072, 0.966, title, fontsize=9.8, ha="center", va="center", color="#111111")
        _draw_route_arrow(fig, bx + 0.002, 0.870, 0.056, 0.068, akind, color="#111111", lw=2.3, labels=alabs)
        _draw_template_ridges(fig, bx + 0.066, 0.865, 0.068, 0.076, n_ch, col, seed=sd, show_nums=True, slope_dir=sdir)

    # 90 cm horizontal scale bar under first B subpanel
    ax_bg.plot([0.362, 0.426], [0.856, 0.856], color="#111111", linewidth=1.6)
    ax_bg.text(0.394, 0.846, "90 cm", fontsize=8.4, ha="center", va="center", color="#111111")
    ax_bg.text(0.976, 0.903, "通道编号", fontsize=9.2, rotation=-90, ha="center", va="center", color="#111111")

    # ---------------- Panel C & E: Macro Waveforms + Rasters ----------------
    ax_bg.text(0.012, 0.834, "C", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    cx0, cx1, cy = _draw_macro_panel(
        fig, x0=0.095, y0_ras=0.671, w=0.440, h_ras=0.118, y0_lfp=0.793, h_lfp=0.036,
        title="静态舱", c_star=c_star, seed=201, burst_t=0.585, show_yaxis=True, show_3s=True, density=0.92
    )

    ax_bg.text(0.548, 0.834, "E", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ex0, ex1, ey = _draw_macro_panel(
        fig, x0=0.562, y0_ras=0.671, w=0.425, h_ras=0.118, y0_lfp=0.793, h_lfp=0.036,
        title="运行轨", c_star=c_star, seed=202, burst_t=0.435, show_yaxis=False, show_3s=False, density=1.28
    )

    # Connector lines from highlight boxes down to D and F
    ax_bg.plot([cx0, 0.210], [cy, 0.642], color="#222222", linewidth=0.75)
    ax_bg.plot([cx1, 0.428], [cy, 0.642], color="#222222", linewidth=0.75)
    ax_bg.plot([ex0, 0.628], [ey, 0.642], color="#222222", linewidth=0.75)
    ax_bg.plot([ex1, 0.848], [ey, 0.642], color="#222222", linewidth=0.75)

    # ---------------- Panel D: Zoomed Box Event ----------------
    ax_bg.text(0.012, 0.638, "D", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax_bg.text(0.156, 0.569, "工况 1", fontsize=9.8, rotation=90, ha="center", va="center", color="#111111")
    _draw_chevron_raster(fig, 0.190, 0.503, 0.130, 0.136, c_red, seed=301, show_labels=True, scale_text="40 ms", scale_pos=0.62, scale_w=0.32)
    _draw_stacked_heatmap(
        fig, 0.340, 0.502, 0.088, 0.139,
        bands=[
            {"mode": "diag_up", "seed": 311, "score": "0.90", "score_pos": "top", "n_pos": 22, "n_t": 14, "sharpness": 2.3},
            {"mode": "diag_up", "seed": 312, "score": "0.96", "score_pos": "bottom", "n_pos": 22, "n_t": 14, "sharpness": 2.2},
        ],
        cmap=cmap, score_inside=True, side_labels=("S", "R", "E")
    )
    _draw_route_arrow(fig, 0.434, 0.577, 0.052, 0.056, "right_out", color=c_red, lw=2.0, labels=("S", "R"))
    _draw_route_arrow(fig, 0.434, 0.508, 0.052, 0.056, "right_in_rev", color=c_red, lw=2.0, labels=("E", "R"))

    # Colorbar between D and F
    cax = fig.add_axes([0.525, 0.527, 0.017, 0.050])
    grad = np.linspace(1.0, 0.0, 128).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0)
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    ax_bg.text(0.550, 0.576, "max", fontsize=8.4, ha="left", va="center", color="#111111")
    ax_bg.text(0.550, 0.527, "0", fontsize=8.4, ha="left", va="center", color="#111111")

    # ---------------- Panel F: Zoomed Maze Event ----------------
    ax_bg.text(0.552, 0.638, "F", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    _draw_chevron_raster(fig, 0.610, 0.503, 0.130, 0.136, c_red, seed=302, show_labels=True, scale_text="40 ms", scale_pos=0.62, scale_w=0.32)
    _draw_stacked_heatmap(
        fig, 0.760, 0.502, 0.088, 0.139,
        bands=[
            {"mode": "step_up", "seed": 321, "score": "0.82", "score_pos": "top", "n_pos": 22, "n_t": 14, "sharpness": 2.1, "gap_prob": 0.18},
            {"mode": "diag_up", "seed": 322, "score": "0.93", "score_pos": "bottom", "n_pos": 22, "n_t": 14, "sharpness": 1.9, "gap_prob": 0.12},
        ],
        cmap=cmap, score_inside=True, side_labels=("S", "R", "E")
    )
    _draw_route_arrow(fig, 0.854, 0.577, 0.052, 0.056, "right_out", color=c_red, lw=2.0, labels=("S", "R"))
    _draw_route_arrow(fig, 0.854, 0.508, 0.052, 0.056, "right_in_rev", color=c_red, lw=2.0, labels=("E", "R"))

    # ---------------- Panel G: Bottom Matrix Grid ----------------
    ax_bg.text(0.012, 0.464, "G", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax_bg.text(0.118, 0.456, "模板分布", fontsize=10.2, ha="center", va="center", color="#111111")
    ax_bg.text(0.312, 0.456, "静态双段", fontsize=10.2, ha="center", va="center", color="#111111")
    ax_bg.text(0.548, 0.456, "动态双段", fontsize=10.2, ha="center", va="center", color="#111111")
    ax_bg.text(0.798, 0.456, "模板分布", fontsize=10.2, ha="center", va="center", color="#111111")
    ax_bg.text(0.922, 0.456, "三段复合", fontsize=10.2, ha="center", va="center", color="#111111")

    row_y0s = [0.309, 0.161, 0.013]
    row_h = 0.133

    # ---- Left 3 boxed rows (工况 2, 3, 4) ----
    left_rows = [
        {
            "label": "工况 2", "color": c_red, "t_kinds": ("right_out", "right_in"),
            "a_kinds": ("right_out", "right_in_rev"), "n_chs": (11, 10),
            "box_scores": ("0.78", "top", "0.97", "bottom"), "box_ms": "40 ms",
            "maze_scores": ("0.93", "top_above_div", "0.96", "bottom"), "maze_ms": "80 ms",
            "seed": 410, "show_80cm": False,
        },
        {
            "label": "工况 3", "color": c_blue, "t_kinds": ("left_out", "left_in"),
            "a_kinds": ("left_out", "left_in_rev"), "n_chs": (11, 10),
            "box_scores": ("0.98", "top_above_div", "0.85", "below_div"), "box_ms": "40 ms",
            "maze_scores": ("0.88", "top_above_div", "0.96", "bottom"), "maze_ms": "40 ms",
            "seed": 420, "show_80cm": False,
        },
        {
            "label": "工况 4", "color": c_red, "t_kinds": ("right_out", "right_in"),
            "a_kinds": ("right_out", "right_in_rev"), "n_chs": (10, 10),
            "box_scores": ("0.97", "top", "0.96", "bottom"), "box_ms": "40 ms",
            "maze_scores": ("0.89", "top", "0.97", "bottom"), "maze_ms": "40 ms",
            "seed": 430, "show_80cm": True,
        },
    ]

    for ry0, info in zip(row_y0s, left_rows):
        _draw_boxed_frame(fig, 0.032, ry0, 0.654, row_h, lw=0.95)
        ax_bg.text(0.017, ry0 + row_h * 0.5, info["label"], fontsize=9.8, rotation=90, ha="center", va="center", color="#111111")

        # Template top & bottom
        _draw_route_arrow(fig, 0.045, ry0 + 0.072, 0.044, 0.046, info["t_kinds"][0], color="#111111", lw=2.0)
        _draw_template_ridges(fig, 0.088, ry0 + 0.068, 0.088, 0.056, info["n_chs"][0], info["color"], seed=info["seed"] + 1)
        _draw_route_arrow(fig, 0.045, ry0 + 0.018, 0.044, 0.046, info["t_kinds"][1], color="#111111", lw=2.0)
        _draw_template_ridges(fig, 0.088, ry0 + 0.012, 0.088, 0.052, info["n_chs"][1], info["color"], seed=info["seed"] + 2)

        if info["show_80cm"]:
            ax_bg.plot([0.088, 0.168], [ry0 + 0.019, ry0 + 0.019], color="#111111", linewidth=1.6)
            ax_bg.text(0.128, ry0 + 0.0085, "80 cm", fontsize=7.6, ha="center", va="center", color="#111111")

        # Static double-segment (Box dRE)
        _draw_chevron_raster(fig, 0.184, ry0 + 0.025, 0.112, 0.099, info["color"], seed=info["seed"] + 3, show_labels=False, scale_text=info["box_ms"], scale_pos=0.66, scale_w=0.34)
        _draw_stacked_heatmap(
            fig, 0.298, ry0 + 0.006, 0.074, 0.120,
            bands=[
                {"mode": "diag_up", "seed": info["seed"] + 4, "score": info["box_scores"][0], "score_pos": info["box_scores"][1], "n_pos": 20, "n_t": 12, "sharpness": 2.0, "gap_prob": 0.18},
                {"mode": "diag_up", "seed": info["seed"] + 5, "score": info["box_scores"][2], "score_pos": info["box_scores"][3], "n_pos": 20, "n_t": 12, "sharpness": 1.9, "gap_prob": 0.16},
            ],
            cmap=cmap, score_inside=True
        )
        _draw_route_arrow(fig, 0.376, ry0 + 0.070, 0.044, 0.050, info["a_kinds"][0], color=info["color"], lw=2.2)
        _draw_route_arrow(fig, 0.376, ry0 + 0.012, 0.044, 0.050, info["a_kinds"][1], color=info["color"], lw=2.2)

        # Dynamic double-segment (Maze dRE)
        _draw_chevron_raster(fig, 0.428, ry0 + 0.025, 0.110, 0.099, info["color"], seed=info["seed"] + 6, show_labels=False, scale_text=info["maze_ms"], scale_pos=0.64, scale_w=0.34)
        _draw_stacked_heatmap(
            fig, 0.540, ry0 + 0.006, 0.074, 0.120,
            bands=[
                {"mode": "step_up", "seed": info["seed"] + 7, "score": info["maze_scores"][0], "score_pos": info["maze_scores"][1], "n_pos": 20, "n_t": 12, "sharpness": 2.0, "gap_prob": 0.18},
                {"mode": "diag_up", "seed": info["seed"] + 8, "score": info["maze_scores"][2], "score_pos": info["maze_scores"][3], "n_pos": 20, "n_t": 12, "sharpness": 1.9, "gap_prob": 0.15},
            ],
            cmap=cmap, score_inside=True
        )
        _draw_route_arrow(fig, 0.618, ry0 + 0.070, 0.044, 0.050, info["a_kinds"][0], color=info["color"], lw=2.2)
        _draw_route_arrow(fig, 0.618, ry0 + 0.012, 0.044, 0.050, info["a_kinds"][1], color=info["color"], lw=2.2)

    # ---- Right 3 boxed rows (工况 1, 2, 3 | 三段复合) ----
    right_rows = [
        {
            "label": "工况 1", "tag": "静态舱", "ms": "100 ms",
            "t_kinds": ("right_out", "right_in", "left_in"),
            "t_cols": (c_red, c_red, c_blue),
            "r_dirs": (1, 1, 1),
            "a_kinds": ("down_right_bent", "right_in_rev", "left_in_rev"),
            "scores": ("0.89", "0.98", "0.86"),
            "modes": ("diag_down", "diag_up", "diag_up"),
            "seed": 510,
        },
        {
            "label": "工况 2", "tag": "静态舱", "ms": "40 ms",
            "t_kinds": ("left_out", "left_in", "right_out"),
            "t_cols": (c_blue, c_blue, c_red),
            "r_dirs": (1, 1, -1),
            "a_kinds": ("down_left_bent", "left_in_rev", "right_out"),
            "scores": ("0.96", "0.84", "0.88"),
            "modes": ("diag_down", "diag_up", "diag_up"),
            "seed": 520,
        },
        {
            "label": "工况 3", "tag": "运行轨", "ms": "60 ms",
            "t_kinds": ("right_out", "right_in", "left_out"),
            "t_cols": (c_red, c_red, c_blue),
            "r_dirs": (1, 1, 1),
            "a_kinds": ("down_right_bent", "right_in_rev", "left_out"),
            "scores": ("0.95", "0.89", "0.97"),
            "modes": ("diag_down", "diag_up", "diag_up"),
            "seed": 530,
        },
    ]

    for ry0, info in zip(row_y0s, right_rows):
        _draw_boxed_frame(fig, 0.728, ry0, 0.258, row_h, lw=0.95)
        ax_bg.text(0.713, ry0 + row_h * 0.5, info["label"], fontsize=9.8, rotation=90, ha="center", va="center", color="#111111")
        ax_bg.text(0.735, ry0 + row_h - 0.011, info["tag"], fontsize=8.0, ha="left", va="center", color="#111111")

        # 3 stacked template rows
        ty_offs = [0.080, 0.044, 0.008]
        for idx, (ty, tk, tc) in enumerate(zip(ty_offs, info["t_kinds"], info["t_cols"])):
            _draw_route_arrow(fig, 0.736, ry0 + ty + 0.004, 0.030, 0.030, tk, color="#111111", lw=1.6)
            _draw_template_ridges(fig, 0.766, ry0 + ty, 0.068, 0.035, 7, tc, seed=info["seed"] + idx)

        # 3-band raster
        _draw_chevron_raster(
            fig, 0.836, ry0 + 0.025, 0.060, 0.099, c_red, seed=info["seed"] + 10,
            show_labels=False, scale_text=info["ms"], scale_pos=0.45, scale_w=0.48,
            triple=True, triple_dirs=info["r_dirs"], triple_colors=info["t_cols"]
        )

        # 3-band heatmap
        _draw_stacked_heatmap(
            fig, 0.898, ry0 + 0.006, 0.048, 0.120,
            bands=[
                {"mode": info["modes"][0], "seed": info["seed"] + 11, "n_pos": 15, "n_t": 10, "sharpness": 1.9},
                {"mode": info["modes"][1], "seed": info["seed"] + 12, "n_pos": 15, "n_t": 10, "sharpness": 1.8},
                {"mode": info["modes"][2], "seed": info["seed"] + 13, "n_pos": 15, "n_t": 10, "sharpness": 1.8},
            ],
            cmap=cmap, score_inside=False
        )

        # Right arrows + clean black correlation score right beneath each arrow
        ay_offs = [0.095, 0.056, 0.017]
        for ay, ak, tc, sc in zip(ay_offs, info["a_kinds"], info["t_cols"], info["scores"]):
            _draw_route_arrow(fig, 0.950, ry0 + ay, 0.030, 0.028, ak, color=tc, lw=1.7)
            ax_bg.text(0.965, ry0 + ay - 0.004, sc, fontsize=7.6, ha="center", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
