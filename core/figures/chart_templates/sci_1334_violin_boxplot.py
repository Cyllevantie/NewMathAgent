import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors():
    default_colors = [
        "#E26255",  # A  (coral red)
        "#743C95",  # A/N (purple)
        "#54A0F7",  # N  (sky blue)
        "#87AE4A",  # At (olive green)
        "#F0B85A",  # P  (amber gold)
        "#479299",  # B  (teal)
    ]
    recolored = False
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= 6:
            return pal[:6], True
        # Cycle if palette has fewer than 6 colors
        return [pal[i % len(pal)] for i in range(6)], True

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 6)], True

    return default_colors, recolored


def _generate_data():
    rng = np.random.default_rng(20260887)

    # Panel 1 (left): 特征簇 A
    # Target medians / spreads matching reference closely
    a1 = np.concatenate([
        rng.normal(0.14, 0.14, 520),
        rng.normal(0.32, 0.16, 150),
        rng.uniform(0.50, 0.86, 48),
        np.array([0.88, 0.90, 0.92, 0.95, 1.00, -0.31, -0.30, -0.29]),
    ])
    a1 = np.clip(a1, -0.315, 1.00)

    an1 = np.concatenate([
        rng.normal(-0.09, 0.11, 390),
        rng.normal(0.05, 0.10, 80),
        rng.uniform(0.18, 0.33, 18),
        np.array([0.59, -0.39, -0.38, -0.36]),
    ])
    an1 = np.clip(an1, -0.395, 0.595)

    n1 = np.concatenate([
        rng.normal(-0.06, 0.10, 260),
        rng.normal(0.04, 0.08, 70),
        np.array([0.22, 0.23, -0.32, -0.30, -0.43]),
    ])
    n1 = np.clip(n1, -0.435, 0.235)

    at1 = np.concatenate([
        rng.normal(-0.14, 0.095, 290),
        rng.normal(0.01, 0.08, 55),
        np.array([0.16, 0.19, 0.23, 0.26, -0.34, -0.38, -0.42]),
    ])
    at1 = np.clip(at1, -0.425, 0.265)

    p1 = np.concatenate([
        rng.normal(-0.205, 0.028, 34),
        np.array([-0.28, -0.26, -0.15]),
    ])
    p1 = np.clip(p1, -0.285, -0.145)

    b1 = np.concatenate([
        rng.normal(-0.29, 0.078, 320),
        rng.normal(-0.19, 0.065, 60),
        np.array([0.17, -0.03, -0.05, -0.48, -0.46, -0.45]),
    ])
    b1 = np.clip(b1, -0.485, 0.175)

    panel1 = [a1, an1, n1, at1, p1, b1]

    # Panel 2 (right): 特征簇 B
    a2 = np.concatenate([
        rng.normal(0.005, 0.042, 620),
        rng.normal(0.04, 0.055, 70),
        np.array([0.238, 0.175, 0.165, -0.122, -0.115]),
    ])
    a2 = np.clip(a2, -0.125, 0.242)

    an2 = np.concatenate([
        rng.normal(-0.006, 0.038, 430),
        rng.normal(0.025, 0.048, 55),
        np.array([0.138, 0.128, -0.142, -0.135]),
    ])
    an2 = np.clip(an2, -0.145, 0.142)

    n2 = np.concatenate([
        rng.normal(-0.009, 0.033, 300),
        rng.normal(0.015, 0.035, 35),
        np.array([0.118, 0.105, -0.112, -0.102]),
    ])
    n2 = np.clip(n2, -0.115, 0.122)

    at2 = np.concatenate([
        rng.normal(-0.010, 0.038, 320),
        rng.normal(0.022, 0.045, 45),
        np.array([0.152, 0.138, -0.142, -0.136]),
    ])
    at2 = np.clip(at2, -0.145, 0.155)

    # Small sample for group P so notched boxplot displays the authentic butterfly overhang
    p2 = np.array([
        -0.068,
        0.195,
        0.205,
        0.212,
        0.232,
        0.270,
        0.282,
        0.295,
        0.312,
        0.388,
        0.398,
        0.456,
    ])

    b2 = np.concatenate([
        rng.normal(0.038, 0.046, 360),
        rng.normal(0.068, 0.042, 65),
        np.array([0.220, 0.172, -0.098, -0.092]),
    ])
    b2 = np.clip(b2, -0.102, 0.225)

    panel2 = [a2, an2, n2, at2, p2, b2]
    return panel1, panel2


def _draw_violin_box_jitter(
    ax,
    datasets,
    colors,
    rng,
    hollow_idx=None,
    dot_size_small=7.5,
    dot_size_hollow=14.0,
    max_width=0.44,
    bw_override=None,
    recolored=False,
):
    for i, (vals, col) in enumerate(zip(datasets, colors)):
        is_hollow = (hollow_idx is not None and i == hollow_idx)
        n = len(vals)

        # Smooth trimmed KDE violin
        bw = bw_override.get(i, "scott") if bw_override else "scott"
        kde = gaussian_kde(vals, bw_method=bw)
        ys = np.linspace(vals.min(), vals.max(), 240)
        dens = kde(ys)
        if dens.max() > 0:
            dens = dens / dens.max() * max_width
        else:
            dens = np.zeros_like(ys)

        # Build symmetric polygon
        xs_poly = np.concatenate([i - dens, (i + dens)[::-1]])
        ys_poly = np.concatenate([ys, ys[::-1]])
        if is_hollow:
            v_face = "#FAF8F4" if not recolored else matplotlib.colors.to_rgba(col, alpha=0.14)
            v_edge = "#A8A8A8" if not recolored else col
            v_lw = 0.85
            v_alpha = 1.0
        else:
            v_face = col
            v_edge = col
            v_lw = 0.35
            v_alpha = 0.88

        ax.fill(
            xs_poly,
            ys_poly,
            facecolor=v_face,
            edgecolor=v_edge,
            linewidth=v_lw,
            alpha=v_alpha,
            zorder=2,
        )

        # Jittered scatter points clipped roughly to violin density envelope
        # Subsample only if extremely dense (our sets are <= 730 pts so draw all for rich texture)
        dens_pts = kde(vals)
        dmax = dens.max() if dens.max() > 0 else 1.0
        rel_w = (dens_pts / (kde(ys).max() + 1e-12)) * max_width * 0.84
        if is_hollow:
            # Slightly wider jitter inside hollow violin to match reference
            jitter = rng.uniform(-0.34, 0.34, size=n)
            jitter = np.clip(jitter, -np.maximum(rel_w * 1.15, 0.08), np.maximum(rel_w * 1.15, 0.08))
            pt_alpha = 0.72
            pt_sz = dot_size_hollow
            pt_lw = 0.25
            pt_edge = col
        else:
            jitter = rng.normal(0.0, 0.42, size=n) * np.maximum(rel_w, 0.035)
            jitter = np.clip(jitter, -np.maximum(rel_w, 0.025), np.maximum(rel_w, 0.025))
            pt_alpha = 0.55
            pt_sz = dot_size_small
            pt_lw = 0.25
            pt_edge = col

        ax.scatter(
            i + jitter,
            vals,
            s=pt_sz,
            facecolor=col,
            edgecolor=pt_edge,
            linewidth=pt_lw,
            alpha=pt_alpha,
            zorder=3,
            rasterized=False,
        )

        # Notched boxplot (matching R/ggplot2 style: no caps, notched box, clean median line)
        box_w = 0.66 if not is_hollow else 0.68
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        # Whiskers extend to furthest point within 1.5*IQR
        lo_lim = q1 - 1.5 * iqr
        hi_lim = q3 + 1.5 * iqr
        w_lo = vals[vals >= lo_lim].min()
        w_hi = vals[vals <= hi_lim].max()

        # Draw whiskers (no caps)
        ax.plot([i, i], [w_lo, q1], color="#1A1A1A", linewidth=1.0, zorder=4.5, solid_capstyle="butt")
        ax.plot([i, i], [q3, w_hi], color="#1A1A1A", linewidth=1.0, zorder=4.5, solid_capstyle="butt")

        # Notch half-height (classic McGill formula; allows authentic overhang for small n)
        notch_hh = 1.57 * iqr / np.sqrt(max(n, 1))
        if is_hollow:
            # Amplify slightly only if needed to match reference butterfly visually
            notch_lo = med - notch_hh * 1.18
            notch_hi = med + notch_hh * 1.18
        else:
            notch_lo = max(q1, med - notch_hh)
            notch_hi = min(q3, med + notch_hh)

        hw = box_w / 2.0
        nw = hw * 0.44  # waist half-width

        # Build notched polygon path
        verts = [
            (i - hw, q1),
            (i + hw, q1),
            (i + hw, notch_lo),
            (i + nw, med),
            (i + hw, notch_hi),
            (i + hw, q3),
            (i - hw, q3),
            (i - hw, notch_hi),
            (i - nw, med),
            (i - hw, notch_lo),
            (i - hw, q1),
        ]
        codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
        path = MplPath(verts, codes)
        box_fc = "none" if is_hollow else col
        box_alpha = 1.0 if is_hollow else 0.90
        patch = PathPatch(
            path,
            facecolor=box_fc,
            edgecolor="#111111",
            linewidth=1.0,
            alpha=box_alpha,
            zorder=5,
            joinstyle="miter",
        )
        ax.add_patch(patch)

        # Median line across the narrow waist
        ax.plot(
            [i - nw, i + nw],
            [med, med],
            color="#111111",
            linewidth=1.35,
            zorder=6,
            solid_capstyle="butt",
        )


def _add_bracket(ax, x1, x2, y, h, label, fontsize=10.5, label_pad=0.015, lw=0.88):
    ax.plot(
        [x1, x1, x2, x2],
        [y - h, y, y, y - h],
        color="#1A1A1A",
        linewidth=lw,
        clip_on=False,
        zorder=7,
    )
    txt_y = y + label_pad
    if label == "****":
        # Stars sit slightly closer to the bar visually in Nature figures
        txt_y = y - label_pad * 0.15
        fs = fontsize + 1.0
    else:
        fs = fontsize - 0.3
    ax.text(
        0.5 * (x1 + x2),
        txt_y,
        label,
        ha="center",
        va="bottom",
        fontsize=fs,
        color="#111111",
        clip_on=False,
        zorder=8,
    )


def _style_axes(ax, yticks, ylim, title):
    ax.set_ylim(ylim)
    ax.set_xlim(-0.62, 5.62)
    ax.set_xticks(range(6))
    ax.set_xticklabels(["A", "A/N", "N", "At", "P", "B"], rotation=90, fontsize=11.0, color="#111111")
    ax.set_yticks(yticks)
    yticklabels = [f"{t:g}" if t == 0 else (f"{t:.1f}" if abs(t) >= 0.1 else f"{t:g}") for t in yticks]
    # Keep "-0.5", "0", "0.5", "1.0" and "-0.2", "0", "0.2", "0.4", "0.6"
    ax.set_yticklabels(yticklabels, fontsize=11.0, color="#111111")
    ax.set_ylabel("特征评分", fontsize=12.0, color="#111111", labelpad=5.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.tick_params(axis="y", direction="out", length=3.5, width=0.95, color="#222222", pad=3.5)
    ax.tick_params(axis="x", direction="out", length=3.5, width=0.95, color="#222222", pad=3.5)

    # Set panel title well above top bracket
    ax.text(
        0.5,
        1.27,
        title,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#111111",
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, recolored = _resolve_colors()
    panel1, panel2 = _generate_data()
    rng = np.random.default_rng(77123)

    # Original canvas: 638x477 (AR = 1.3375)
    fig = plt.figure(figsize=(6.38, 5.07), dpi=240, facecolor="#FFFFFF")

    # Precise axis placement matching reference spines
    ax1 = fig.add_axes([0.198, 0.175, 0.278, 0.575])
    ax2 = fig.add_axes([0.672, 0.175, 0.278, 0.575])

    # Panel 1: 特征簇 A
    _draw_violin_box_jitter(
        ax1,
        panel1,
        colors,
        rng,
        hollow_idx=None,
        dot_size_small=7.5,
        max_width=0.45,
        bw_override={4: 0.45},
        recolored=recolored,
    )
    _style_axes(ax1, yticks=[-0.5, 0.0, 0.5, 1.0], ylim=(-0.58, 1.08), title="特征簇 A")

    # Significance brackets (Panel 1) — clean vertical & horizontal separation
    _add_bracket(ax1, 0.00, 3.88, 1.255, 0.055, "****", fontsize=10.5, label_pad=0.012)
    _add_bracket(ax1, 0.00, 1.12, 1.120, 0.055, "****", fontsize=10.5, label_pad=0.012)
    _add_bracket(ax1, 1.12, 4.10, 1.005, 0.055, "NS", fontsize=10.2, label_pad=0.022)
    _add_bracket(ax1, 1.12, 2.00, 0.840, 0.055, "0.03", fontsize=10.2, label_pad=0.022)
    _add_bracket(ax1, 2.00, 3.92, 0.695, 0.055, "0.02", fontsize=10.2, label_pad=0.022)
    _add_bracket(ax1, 4.08, 5.00, 0.695, 0.055, "NS", fontsize=10.2, label_pad=0.022)
    _add_bracket(ax1, 3.00, 3.92, 0.530, 0.055, "NS", fontsize=10.2, label_pad=0.022)

    ax1.text(
        0.04,
        0.014,
        r"KW, $P < 2 \times 10^{-16}$",
        transform=ax1.transAxes,
        ha="left",
        va="bottom",
        fontsize=10.5,
        color="#111111",
        zorder=9,
    )

    # Panel 2: 特征簇 B
    _draw_violin_box_jitter(
        ax2,
        panel2,
        colors,
        rng,
        hollow_idx=4,
        dot_size_small=7.0,
        dot_size_hollow=15.0,
        max_width=0.45,
        bw_override={4: 0.42},
        recolored=recolored,
    )
    _style_axes(ax2, yticks=[-0.2, 0.0, 0.2, 0.4, 0.6], ylim=(-0.225, 0.645), title="特征簇 B")

    # Significance brackets (Panel 2)
    _add_bracket(ax2, 0.00, 3.90, 0.688, 0.030, "0.0002", fontsize=10.2, label_pad=0.012)
    _add_bracket(ax2, 0.92, 3.90, 0.602, 0.030, "****", fontsize=10.5, label_pad=0.006)
    _add_bracket(ax2, 2.95, 3.90, 0.516, 0.030, "****", fontsize=10.5, label_pad=0.006)
    _add_bracket(ax2, 4.10, 5.05, 0.516, 0.030, "NS", fontsize=10.2, label_pad=0.012)

    ax2.text(
        0.04,
        0.014,
        r"KW, $P < 2 \times 10^{-16}$",
        transform=ax2.transAxes,
        ha="left",
        va="bottom",
        fontsize=10.5,
        color="#111111",
        zorder=9,
    )

    # Panel letter "m" at top-left matching Nature style
    fig.text(
        0.042,
        0.925,
        "m",
        ha="left",
        va="top",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
        fontfamily="DejaVu Sans",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
