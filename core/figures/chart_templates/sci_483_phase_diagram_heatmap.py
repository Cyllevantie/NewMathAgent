# -*- coding: utf-8 -*-
"""
d00483: 光腔非线性相图与四态光谱对比 (Nature Fig. 1 1:1 复刻)
纯代码独立复刻脚本 — 中文化、去领域敏感词、支持动态主题换色钩子。
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(color, alpha):
    """Blend an RGB/hex color with white (alpha=1 keeps original color)."""
    r, g, b = mcolors.to_rgb(color)
    return (
        alpha * r + (1.0 - alpha) * 1.0,
        alpha * g + (1.0 - alpha) * 1.0,
        alpha * b + (1.0 - alpha) * 1.0,
    )


def _resolve_theme():
    """Resolve default reference colors or active NMA theme overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal or has_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        primary = pal[0]
        wall_back = _blend_with_white(pal[1], 0.85)
        wall_front = _blend_with_white(pal[1], 0.50)
        ring_base = _blend_with_white(pal[1], 0.25)
        instab_fill = _blend_with_white(pal[2], 0.34)
        table_fill = _blend_with_white(pal[2], 0.34)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        primary = mcolors.to_hex(cmap(0.18))
        wall_back = _blend_with_white(cmap(0.45), 0.85)
        wall_front = _blend_with_white(cmap(0.55), 0.50)
        ring_base = _blend_with_white(cmap(0.68), 0.25)
        instab_fill = _blend_with_white(cmap(0.88), 0.36)
        table_fill = _blend_with_white(cmap(0.88), 0.36)
    else:
        # Exact reference swatches sampled from Nature Fig. 1
        primary = "#045297"
        wall_back = "#639EC5"
        wall_front = "#9CC3DE"
        ring_base = "#C7DFEE"
        instab_fill = "#FAE8CF"
        table_fill = "#FAE8CF"

    return {
        "primary": primary,
        "wall_back": wall_back,
        "wall_front": wall_front,
        "ring_base": ring_base,
        "instab_fill": instab_fill,
        "table_fill": table_fill,
        "ink": "#181818",
        "axis": "#222222",
    }


def _ring_profile(theta, mode):
    """Return normalized intensity height h(theta) around the ring cavity."""
    if mode == "p1":
        # P1 defect turbulence: irregular multi-peak oscillations dipping to base
        h = (
            0.40
            + 0.28 * np.sin(8.0 * theta + 0.4)
            + 0.22 * np.cos(13.0 * theta - 0.9)
            + 0.14 * np.sin(19.0 * theta + 1.5)
            + 0.12 * np.cos(5.0 * theta + 2.2)
            + 0.10 * np.sin(3.0 * theta - 0.6)
        )
        # Enhance back-center tall peak & right-back peak to match Fig. 1 silhouette
        h += 0.36 * np.exp(-((theta - 1.38) / 0.16) ** 2)
        h += 0.28 * np.exp(-((theta - 0.72) / 0.15) ** 2)
        h += 0.26 * np.exp(-((theta - 2.38) / 0.16) ** 2)
        h += 0.18 * np.exp(-((theta - 2.86) / 0.12) ** 2)
        # Front edge wave dips near base
        h -= 0.18 * np.exp(-((theta - 4.78) / 0.24) ** 2)
        h -= 0.12 * np.exp(-((theta - 3.72) / 0.18) ** 2)
        h = np.clip(h, -0.02, 1.12)
        return h

    if mode == "p2":
        # P2 homoclon: mostly smooth high ring with gentle undulations on front arc
        h = np.full_like(theta, 0.84)
        h -= 0.24 * np.exp(-((theta - 3.88) / 0.34) ** 2)
        h -= 0.10 * np.exp(-((theta - 4.65) / 0.28) ** 2)
        h -= 0.18 * np.exp(-((theta - 5.65) / 0.28) ** 2)
        h += 0.04 * np.sin(2.0 * theta + 0.5)
        h -= 0.03 * np.cos(4.0 * theta - 0.2)
        return h

    if mode == "p3_sm":
        # P3 single mode: uniform constant intensity
        return np.full_like(theta, 0.84)

    if mode == "p3_soliton":
        # P3 Nozaki-Bekki soliton: flat background with sharp asymmetric hole notch
        h = np.full_like(theta, 0.82)
        # Deep sharp notch centered at front-right (theta ~ 5.62 rad ~ 322 deg)
        notch = 0.94 * np.exp(-((theta - 5.62) / 0.058) ** 2)
        # Asymmetric recovery shelf immediately to the right of the notch
        shelf = 0.36 * np.exp(-((theta - 5.84) / 0.14) ** 2) * (theta > 5.58)
        return np.clip(h - notch - shelf, -0.15, 0.84)

    raise ValueError(f"Unknown mode: {mode}")


def _draw_ring_cavity(ax, mode, theme, title=None, ylabel=None, show_cavity_label=False):
    """Draw a 3D-perspective ring cavity intensity ribbon on a clean axes."""
    ax.set_xlim(-1.38, 1.38)
    ax.set_ylim(-0.40, 1.38)
    ax.set_axis_off()

    a, b = 1.00, 0.245
    flare = 0.17  # slight upward frustum flare matching Nature Fig. 1

    theta_back = np.linspace(0.0, np.pi, 400)
    theta_front = np.linspace(np.pi, 2.0 * np.pi, 400)
    theta_full = np.linspace(0.0, 2.0 * np.pi, 800)

    def _project(th, h_vals):
        scale = 1.0 + flare * h_vals
        x = scale * a * np.cos(th)
        y = scale * b * np.sin(th) + h_vals
        return x, y

    hb = _ring_profile(theta_back, mode)
    hf = _ring_profile(theta_front, mode)

    xb_base, yb_base = a * np.cos(theta_back), b * np.sin(theta_back)
    xb_top, yb_top = _project(theta_back, hb)

    xf_base, yf_base = a * np.cos(theta_front), b * np.sin(theta_front)
    xf_top, yf_top = _project(theta_front, hf)

    # 1. Back wall ribbon (darker translucent blue)
    poly_bx = np.concatenate([xb_base, xb_top[::-1]])
    poly_by = np.concatenate([yb_base, yb_top[::-1]])
    ax.fill(poly_bx, poly_by, facecolor=theme["wall_back"], edgecolor="none",
            alpha=0.88 if mode != "p1" else 0.72, zorder=1)

    # 2. Ring cavity base ellipse floor
    ex = a * np.cos(theta_full)
    ey = b * np.sin(theta_full)
    ax.fill(ex, ey, facecolor=theme["ring_base"], edgecolor="none", alpha=0.92, zorder=2)

    # Subtle side silhouette edges for frustum modes
    if mode in ("p2", "p3_sm", "p3_soliton"):
        # Left edge (theta = pi) and right edge (theta = 0)
        hl = float(_ring_profile(np.array([np.pi]), mode)[0])
        hr = float(_ring_profile(np.array([0.0]), mode)[0])
        xlt, ylt = _project(np.pi, hl)
        xrt, yrt = _project(0.0, hr)
        ax.plot([-a, xlt], [0.0, ylt], color=theme["primary"], lw=1.35, zorder=3.5, solid_capstyle="round")
        ax.plot([a, xrt], [0.0, yrt], color=theme["primary"], lw=1.35, zorder=3.5, solid_capstyle="round")

    # 3. Back top intensity curve
    ax.plot(xb_top, yb_top, color=theme["primary"],
            lw=1.55 if mode == "p1" else 1.85,
            alpha=0.92 if mode == "p1" else 1.0,
            zorder=3.2 if mode == "p1" else 4.0,
            solid_capstyle="round")

    # 4. Front wall ribbon (lighter semi-transparent blue so back rim subtly shows through)
    poly_fx = np.concatenate([xf_base, xf_top[::-1]])
    poly_fy = np.concatenate([yf_base, yf_top[::-1]])
    ax.fill(poly_fx, poly_fy, facecolor=theme["wall_front"], edgecolor="none",
            alpha=0.56 if mode != "p1" else 0.42, zorder=4.2)

    # 5. Crisp black base ellipse outline
    ax.plot(ex, ey, color=theme["ink"], lw=1.35, zorder=4.8)

    # 6. Front top intensity curve (bold primary line on top)
    ax.plot(xf_top, yf_top, color=theme["primary"],
            lw=1.80 if mode == "p1" else 2.05,
            zorder=5.5, solid_capstyle="round", solid_joinstyle="round")

    # Re-draw crisp left/right connector strokes for P1 if front curve ends sharply
    if mode == "p1":
        hl = float(_ring_profile(np.array([np.pi]), mode)[0])
        hr = float(_ring_profile(np.array([0.0]), mode)[0])
        xlt, ylt = _project(np.pi, hl)
        xrt, yrt = _project(0.0, hr)
        ax.plot([-a, xlt], [0.0, ylt], color=theme["primary"], lw=1.55, zorder=5.2, solid_capstyle="round")
        ax.plot([a, xrt], [0.0, yrt], color=theme["primary"], lw=1.55, zorder=5.2, solid_capstyle="round")

    # Title positioned cleanly above ring
    if title:
        ty = 1.24 if "\n" in title else 1.20
        ax.text(0.0, ty, title, ha="center", va="bottom",
                fontsize=14.2, fontweight="normal", color=theme["ink"],
                linespacing=1.18, clip_on=False)

    # Optional vertical y-label ("强度") for P2 panel
    if ylabel:
        ax.text(-1.30, 0.36, ylabel, ha="center", va="center",
                rotation=90, fontsize=12.8, color=theme["ink"], clip_on=False)

    # Optional "环形腔" leader annotation extending into the upper whitespace of BL spectrum
    if show_cavity_label:
        ax.plot([0.36, 0.36], [-0.10, -0.58], color=theme["ink"], lw=1.0, zorder=10, clip_on=False)
        ax.text(0.45, -0.56, "环形腔", ha="left", va="top",
                fontsize=12.2, color=theme["ink"], linespacing=1.12, zorder=10, clip_on=False)


def _generate_spectrum(mode, seed=42):
    """Synthesize realistic discrete comb spectra matching the 4 Nature Fig. 1 panels."""
    rng = np.random.default_rng(seed)
    m = np.arange(-50, 51)

    if mode == "p1":
        # Broad noisy bell-triangular comb spanning nearly the entire 100 FSR window
        env = 7.6 * np.exp(-0.5 * (m / 24.5) ** 2) + 0.55 * (1.0 - np.abs(m) / 55.0)
        noise = rng.uniform(0.55, 1.18, size=len(m))
        h = env * noise
        h[np.abs(m) <= 2] = np.clip(h[np.abs(m) <= 2] + 0.5, 0, 7.9)
        h = np.clip(h, 0.25, 7.95)
        # Taper extreme ends slightly and allow occasional sparse dips
        mask = (np.abs(m) <= 49)
        h = np.where(mask, h, 0.0)
        low_idx = rng.choice(np.where(np.abs(m) > 38)[0], size=4, replace=False)
        h[low_idx] *= 0.25
        return m, h

    if mode == "p2":
        # Narrow spiky homoclon comb around 0 FSR
        env = 7.6 * np.exp(-np.abs(m) / 4.8)
        noise = rng.uniform(0.32, 1.12, size=len(m))
        h = env * noise
        h[m == 0] = 7.75
        h[np.abs(m) == 1] = [5.6, 6.2]
        h[np.abs(m) == 2] = [4.9, 5.2]
        h = np.where(np.abs(m) <= 14, h, 0.0)
        h = np.where(h < 0.35, 0.0, h)
        return m, np.clip(h, 0.0, 7.95)

    if mode == "p3_sm":
        # Single mode: solitary sharp line at 0 FSR
        h = np.zeros_like(m, dtype=float)
        h[m == 0] = 7.70
        return m, h

    if mode == "p3_soliton":
        # Broad triangular/exponential envelope with slight asymmetry, sharp spike left of 0, rounded hump right of 0
        left_wing = 6.2 * np.exp(-0.082 * np.abs(m))
        right_wing = 6.2 * np.exp(-0.072 * np.abs(m))
        env = np.where(m <= 0, left_wing, right_wing)
        # Convert slight parabolic-to-linear log-dB wing feel
        tri_l = np.maximum(0.0, 5.9 * (1.0 - np.abs(m) / 41.0))
        tri_r = np.maximum(0.0, 6.0 * (1.0 - np.abs(m) / 46.5))
        h = np.where(m <= 0, 0.72 * tri_l + 0.28 * env, 0.72 * tri_r + 0.28 * env)
        # Slight modulation ripples
        h += 0.14 * np.cos(0.95 * m) * (h > 1.2)
        # Signature sharp spike slightly left of 0
        h += 2.65 * np.exp(-((m + 4.0) / 1.15) ** 2)
        # Signature dip slightly right of 0 and secondary rounded hump around +8
        h -= 1.05 * np.exp(-((m - 1.2) / 2.2) ** 2)
        h += 1.45 * np.exp(-((m - 8.2) / 4.3) ** 2)
        h = np.where((m >= -40) & (m <= 45), h, 0.0)
        return m, np.clip(h, 0.0, 7.95)

    raise ValueError(f"Unknown mode: {mode}")


def _draw_spectrum(ax, mode, theme, show_labels=False):
    """Draw a discrete optical spectrum plot matching Nature Fig. 1 styling."""
    m, h = _generate_spectrum(mode, seed={"p1": 107, "p2": 203, "p3_sm": 301, "p3_soliton": 409}[mode])
    nz = h > 0.01
    bar_w = 0.72 if mode != "p3_sm" else 0.95
    ax.bar(m[nz], h[nz], width=bar_w, color=theme["primary"], edgecolor="none", align="center", zorder=3)

    ax.set_xlim(-50, 50)
    ax.set_ylim(0, 8.2)

    ax.set_xticks([-50, -25, 0, 25, 50])
    ax.set_xticklabels([])
    ax.set_yticks(np.arange(0, 9, 1))
    ax.set_yticklabels([])

    ax.tick_params(axis="both", which="major", direction="out", length=3.8, width=1.05,
                   color=theme["axis"], top=False, right=False)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(theme["axis"])
    ax.spines["bottom"].set_color(theme["axis"])
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)

    if show_labels:
        ax.set_ylabel("强度\n(10 dB/格)", fontsize=12.8, color=theme["ink"], labelpad=8)
        ax.set_xlabel("频率", fontsize=12.8, color=theme["ink"], labelpad=6)

        # Double-headed "100 FSR" span arrow underneath x-axis label
        ax.annotate(
            "", xy=(44.0, -2.55), xytext=(-44.0, -2.55),
            xycoords="data", textcoords="data",
            arrowprops=dict(arrowstyle="<->", color=theme["ink"], lw=1.35, mutation_scale=13),
            annotation_clip=False,
        )
        ax.text(0.0, -3.05, "100 FSR", ha="center", va="top",
                fontsize=12.8, color=theme["ink"], clip_on=False)


def _draw_param_table(ax, theme):
    """Draw the clean frameless Nature parameter table (P1, P2, P3 vs c_NL, c_D)."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # Column widths sum to 1.0; row heights sum to 1.0 (bottom to top)
    col_x = [0.0, 0.28, 0.64, 1.0]
    row_y = [0.0, 0.25, 0.50, 0.75, 1.0]

    # Fill header row (cols 1, 2) and first column (rows 1, 2, 3 from top) with peach tint
    # Note: row index 3 is top row, row index 0 is bottom row
    fill_cells = [
        (1, 3), (2, 3),  # header: c_NL, c_D
        (0, 2), (0, 1), (0, 0),  # P1, P2, P3
    ]
    for ci, ri in fill_cells:
        rect = mpatches.Rectangle(
            (col_x[ci], row_y[ri]),
            col_x[ci + 1] - col_x[ci],
            row_y[ri + 1] - row_y[ri],
            facecolor=theme["table_fill"],
            edgecolor="none",
            zorder=1,
        )
        ax.add_patch(rect)

    # Inner grid lines only (matching Nature Fig. 1)
    for xv in col_x[1:-1]:
        ax.plot([xv, xv], [row_y[0], row_y[-1]], color=theme["ink"], lw=1.15, zorder=2)
    for yv in row_y[1:-1]:
        ax.plot([col_x[0], col_x[-1]], [yv, yv], color=theme["ink"], lw=1.15, zorder=2)

    data = [
        ["", r"$c_{\mathrm{NL}}$", r"$c_{\mathrm{D}}$"],
        [r"$\mathrm{P}_1$", "2.00", "−2.00"],
        [r"$\mathrm{P}_2$", "1.10", "−1.00"],
        [r"$\mathrm{P}_3$", "2.00", "0.55"],
    ]
    for r_top in range(4):
        ri = 3 - r_top
        yc = 0.5 * (row_y[ri] + row_y[ri + 1])
        for ci in range(3):
            txt = data[r_top][ci]
            if not txt:
                continue
            xc = 0.5 * (col_x[ci] + col_x[ci + 1])
            fs = 14.0 if r_top == 0 else 13.6
            ax.text(xc, yc, txt, ha="center", va="center", fontsize=fs, color=theme["ink"], zorder=3)


def _draw_phase_diagram(ax, theme):
    """Draw the c_NL vs c_D stability phase diagram with P1/P2/P3 markers."""
    lim = 2.55
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_facecolor("#FFFFFF")

    # Instability condition: 1 + c_NL * c_D < 0  =>  c_NL = -1 / c_D
    # Upper-left region: c_D < 0, c_NL > -1 / c_D
    xd_l = np.linspace(-lim, -1.0 / lim, 600)
    yd_l = -1.0 / xd_l
    ax.fill_between(xd_l, yd_l, lim, facecolor=theme["instab_fill"], edgecolor="none", zorder=1)
    ax.plot(xd_l, yd_l, color=theme["ink"], lw=1.25, zorder=2)

    # Lower-right region: c_D > 0, c_NL < -1 / c_D
    xd_r = np.linspace(1.0 / lim, lim, 600)
    yd_r = -1.0 / xd_r
    ax.fill_between(xd_r, -lim, yd_r, facecolor=theme["instab_fill"], edgecolor="none", zorder=1)
    ax.plot(xd_r, yd_r, color=theme["ink"], lw=1.25, zorder=2)

    # Shortened internal crosshair axes at c_D=0 and c_NL=0 (leaving margin to borders)
    cross_lim = 2.25
    ax.plot([-cross_lim, cross_lim], [0.0, 0.0], color=theme["ink"], lw=1.0, zorder=2)
    ax.plot([0.0, 0.0], [-cross_lim, cross_lim], color=theme["ink"], lw=1.0, zorder=2)

    # Instability labels (comfortably separated from P1/P2 markers)
    ax.text(-1.58, 1.62, "失稳区", ha="center", va="center", fontsize=12.6, color=theme["ink"], zorder=3)
    ax.text(1.56, -1.52, "失稳区", ha="center", va="center", fontsize=12.6, color=theme["ink"], zorder=3)

    # Operating points P1, P2, P3
    pts = [
        ("p1", -2.00, 2.00, r"$\mathrm{P}_1$", (-2.00, 2.30), (-1.58, 2.30), "left"),
        ("p2", -1.00, 1.10, r"$\mathrm{P}_2$", None, (-1.62, 1.04), "right"),
        ("p3", 0.55, 2.00, r"$\mathrm{P}_3$", (0.55, 2.30), (0.97, 2.30), "left"),
    ]
    for key, px, py, label, elbow, text_pos, ha in pts:
        # Crisp hollow ring marker
        face = theme["instab_fill"] if key in ("p1", "p2") else "#FFFFFF"
        ax.scatter([px], [py], s=54, facecolors=face, edgecolors=theme["ink"], linewidths=1.65, zorder=5)
        if elbow is not None:
            ex, ey = elbow
            tx, ty = text_pos
            # Leave slight gap from circle edge
            ax.plot([px, ex, tx - 0.06], [py + 0.17, ey, ty], color=theme["ink"], lw=1.0, zorder=4)
            ax.text(tx, ty, label, ha=ha, va="center", fontsize=13.2, color=theme["ink"], zorder=6)
        else:
            tx, ty = text_pos
            ax.plot([px - 0.17, tx + 0.06], [py, ty], color=theme["ink"], lw=1.0, zorder=4)
            ax.text(tx, ty, label, ha=ha, va="center", fontsize=13.2, color=theme["ink"], zorder=6)

    # Axis ticks & labels (clean frameless ticks matching Fig. 1)
    ax.set_xticks([-1.25, 0.0, 1.25])
    ax.set_xticklabels(["−1.25", "0", "1.25"], fontsize=12.4, color=theme["ink"])
    ax.set_yticks([-1.25, 0.0, 1.25])
    ax.set_yticklabels(["−1.25", "0", "1.25"], fontsize=12.4, color=theme["ink"])
    ax.tick_params(axis="both", which="major", length=0, pad=5)

    ax.set_xlabel(r"$c_{\mathrm{D}}$", fontsize=14.0, color=theme["ink"], labelpad=5)
    ax.set_ylabel(r"$c_{\mathrm{NL}}$", fontsize=14.0, color=theme["ink"], labelpad=4)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(theme["ink"])
        spine.set_linewidth(1.15)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()

    # Exact aspect ratio of reference: 1047 x 783 -> AR = 1.33716
    fig = plt.figure(figsize=(9.6, 7.18), facecolor="#FFFFFF")

    # Precise fractional layout matched to sampled reference bounds
    # Left column: P1 (top) & P2 (bottom)
    ax_ring_tl = fig.add_axes([0.056, 0.778, 0.278, 0.172])
    ax_spec_tl = fig.add_axes([0.066, 0.584, 0.260, 0.200], facecolor="none")

    ax_ring_bl = fig.add_axes([0.058, 0.295, 0.278, 0.172], zorder=10)
    ax_spec_bl = fig.add_axes([0.068, 0.102, 0.260, 0.200], facecolor="none", zorder=2)

    # Center column: Parameter table (top) & phase diagram (bottom, square in physical size)
    ax_table = fig.add_axes([0.427, 0.688, 0.256, 0.220])
    ax_phase = fig.add_axes([0.401, 0.189, 0.308, 0.411])

    # Right column: P3 single mode (top) & P3 Nozaki-Bekki soliton (bottom)
    ax_ring_tr = fig.add_axes([0.728, 0.778, 0.264, 0.172])
    ax_spec_tr = fig.add_axes([0.738, 0.584, 0.250, 0.200], facecolor="none")

    ax_ring_br = fig.add_axes([0.726, 0.295, 0.264, 0.172])
    ax_spec_br = fig.add_axes([0.736, 0.102, 0.252, 0.200], facecolor="none")

    # Render schematics
    _draw_ring_cavity(ax_ring_tl, "p1", theme, title=r"$\mathrm{P}_1$ 缺陷湍流态")
    _draw_ring_cavity(ax_ring_bl, "p2", theme, title=r"$\mathrm{P}_2$ 同宿波包态",
                      ylabel="强度", show_cavity_label=True)
    _draw_ring_cavity(ax_ring_tr, "p3_sm", theme, title=r"$\mathrm{P}_3$ 单模稳态")
    _draw_ring_cavity(ax_ring_br, "p3_soliton", theme, title=r"$\mathrm{P}_3$ Nozaki–Bekki" + "\n孤子态")

    # Render spectra
    _draw_spectrum(ax_spec_tl, "p1", theme, show_labels=False)
    _draw_spectrum(ax_spec_bl, "p2", theme, show_labels=True)
    _draw_spectrum(ax_spec_tr, "p3_sm", theme, show_labels=False)
    _draw_spectrum(ax_spec_br, "p3_soliton", theme, show_labels=False)

    # Render center table & phase diagram
    _draw_param_table(ax_table, theme)
    _draw_phase_diagram(ax_phase, theme)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
