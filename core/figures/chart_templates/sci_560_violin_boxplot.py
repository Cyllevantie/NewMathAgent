import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return theme-aware colors: exact reference palette by default, dynamic recolor under env vars."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not has_pal and not cmap_name:
        return {
            "violin": "#FF2A2A",
            "band": "#B2B1FF",
            "band_alpha": 1.0,
            "ribbon": "#F38D61",
            "ribbon_edge": "#2F2B2A",
            "coil_bg": "#9E9EA2",
            "wedge": "#1D1B1C",
            "mean_line": "#7A7A7A",
            "dot": "#000000",
        }
    pal = get_palette("auto")
    if len(pal) < 4:
        pal = list(pal) + ["#2E86AB", "#A23B72", "#F18F01", "#3B9A6F"]
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        band_col = mcolors.to_hex(cm(0.72))
        violin_col = mcolors.to_hex(cm(0.18))
        ribbon_col = mcolors.to_hex(cm(0.48))
        wedge_col = mcolors.to_hex(cm(0.08))
    else:
        violin_col = pal[1] if len(pal) > 1 else pal[0]
        band_col = pal[2] if len(pal) > 2 else pal[0]
        ribbon_col = pal[3] if len(pal) > 3 else pal[0]
        wedge_col = pal[0]
    return {
        "violin": violin_col,
        "band": band_col,
        "band_alpha": 0.58,
        "ribbon": ribbon_col,
        "ribbon_edge": "#252525",
        "coil_bg": "#8D9299",
        "wedge": wedge_col,
        "mean_line": "#6C7278",
        "dot": "#111111",
    }


def _build_replicate_kde(rng, center, spread, lower_clip, upper_clip,
                         tail_low_prob=0.0, tail_low_span=0.08,
                         tail_high_prob=0.0, tail_high_span=0.05,
                         bimodal=False, n_pts=30, bw_scale=1.05):
    """Synthesize a smooth symmetric violin outline (ys, half_widths) for one ensemble replicate."""
    if bimodal:
        # Tall, broad, occasionally gently waisted distribution (e.g., group 36)
        shift = rng.normal(0.0, spread * 0.16)
        c1 = center + shift - spread * rng.uniform(0.32, 0.56)
        c2 = center + shift + spread * rng.uniform(0.30, 0.58)
        s1 = rng.normal(c1, spread * rng.uniform(0.28, 0.42), n_pts // 2)
        s2 = rng.normal(c2, spread * rng.uniform(0.30, 0.46), n_pts - n_pts // 2)
        samples = np.concatenate([s1, s2])
    else:
        loc = center + rng.normal(0.0, spread * 0.12)
        scale = spread * rng.uniform(0.72, 1.15)
        samples = rng.normal(loc, scale, n_pts)
        if rng.random() < tail_low_prob:
            n_tail = rng.integers(1, 3)
            tail_vals = center - rng.uniform(tail_low_span * 0.55, tail_low_span * 1.15, n_tail)
            samples = np.concatenate([samples, tail_vals])
        if rng.random() < tail_high_prob:
            n_tail = rng.integers(1, 3)
            tail_vals = center + rng.uniform(tail_high_span * 0.55, tail_high_span * 1.10, n_tail)
            samples = np.concatenate([samples, tail_vals])

    # Sample support spans beyond data range smoothly so violins taper to natural points
    # instead of wide flat horizontal shelves (except intentional high clip above panel top).
    raw_lo = float(np.min(samples))
    raw_hi = float(np.max(samples))
    span = max(raw_hi - raw_lo, 0.05)
    pad_lo = 0.015 * span
    pad_hi = 0.015 * span
    lo = max(lower_clip, raw_lo - pad_lo)
    hi = min(upper_clip, raw_hi + pad_hi)
    if hi - lo < 0.04:
        lo -= 0.02
        hi += 0.02
    samples = np.clip(samples, lo, hi)
    kde = gaussian_kde(samples)
    kde.set_bandwidth(kde.factor * bw_scale)
    ys = np.linspace(lo, hi, 200)
    dens = kde(ys)
    # Taper gently to zero at the finite endpoints to give authentic teardrop/diamond violin tips
    t_norm = np.linspace(0.0, 1.0, len(ys))
    taper_lo = np.clip(t_norm / 0.14, 0.0, 1.0) ** 0.72
    taper_hi = np.clip((1.0 - t_norm) / 0.14, 0.0, 1.0) ** 0.72
    # Keep flat top if intentionally clipped above the visible top frame (e.g., group 36)
    if upper_clip > 0.65:
        taper_hi = np.ones_like(taper_hi)
    dens = dens * taper_lo * taper_hi
    dmax = dens.max()
    if dmax > 0:
        dens = dens / dmax
    return ys, dens


def _draw_ribbon_curve(ax, x, y, lw_main, color_fill, color_edge, zorder=4):
    """Draw a smooth rounded ribbon with dark outer border matching the schematic motif."""
    ax.plot(x, y, color=color_edge, lw=lw_main + 1.8, solid_capstyle="round",
            solid_joinstyle="round", zorder=zorder)
    ax.plot(x, y, color=color_fill, lw=lw_main, solid_capstyle="round",
            solid_joinstyle="round", zorder=zorder + 0.1)


def _draw_left_schematic(ax, colors):
    """Draw the compact-to-extended ensemble schematic column on the left side."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    rng = np.random.default_rng(42)
    t = np.linspace(0, 1, 220)

    # --- Top compact/folded state ---
    cx, cy = 0.50, 0.725
    # Background tangled light-gray ensemble curves
    bg_specs = [
        (0.24, 0.062, 2.2, 1.7, 0.2, 0.9, 0.01, -0.005),
        (0.22, 0.055, 1.8, 2.4, 1.1, 0.3, -0.02, 0.010),
        (0.25, 0.050, 2.7, 1.4, 2.2, 1.4, 0.02, 0.008),
        (0.21, 0.060, 1.5, 2.1, 3.0, 0.5, -0.01, -0.010),
        (0.23, 0.052, 3.1, 1.9, 0.7, 2.1, 0.015, -0.002),
    ]
    for rx, ry, fx, fy, px, py, dx, dy in bg_specs:
        ang = 2 * np.pi * t
        xb = cx + dx + rx * np.sin(fx * ang + px) * (0.72 + 0.28 * np.cos(ang + px))
        yb = cy + dy + ry * np.cos(fy * ang + py) * (0.78 + 0.22 * np.sin(2 * ang))
        # Break into 2 open segments to look like disordered background loops
        ax.plot(xb[:145], yb[:145], color=colors["coil_bg"], lw=1.35, alpha=0.82,
                solid_capstyle="round", zorder=2)
        ax.plot(xb[165:], yb[165:], color=colors["coil_bg"], lw=1.15, alpha=0.65,
                solid_capstyle="round", zorder=2)

    # Prominent compact folded orange ribbon (4 upright hairpin folds matching reference motif)
    u = np.linspace(0, 1, 320)
    xf = cx - 0.172 + 0.344 * u + 0.026 * np.sin(4.0 * np.pi * u + 0.25)
    yf = cy + 0.041 * np.sin(4.0 * np.pi * u - 0.55)
    _draw_ribbon_curve(ax, xf, yf, lw_main=5.0,
                       color_fill=colors["ribbon"],
                       color_edge=colors["ribbon_edge"], zorder=4)

    # --- Vertical tapering black wedge ---
    wedge_pts = np.array([
        [0.412, 0.145],   # bottom left
        [0.588, 0.145],   # bottom right
        [0.500, 0.642],   # top apex
    ])
    wedge = Polygon(wedge_pts, closed=True, facecolor=colors["wedge"], edgecolor="none", zorder=3)
    ax.add_patch(wedge)

    # Labels flanking the wedge
    ax.text(0.278, 0.390, "系综尺度", rotation=90, ha="center", va="center",
            fontsize=12.4, color="#1A1A1A", fontweight="normal")
    ax.text(0.688, 0.390, r"$E_{\mathrm{f}}$", rotation=90, ha="center", va="center",
            fontsize=13.4, color="#1A1A1A")

    # --- Bottom extended/unfolded state ---
    by = 0.072
    xs_ext = np.linspace(0.11, 0.89, 220)
    # Background extended light-gray wavy strands
    for k in range(5):
        amp = rng.uniform(0.010, 0.020)
        freq = rng.uniform(1.3, 2.3)
        phase = rng.uniform(0, 2 * np.pi)
        slope = rng.uniform(-0.008, 0.008)
        off = rng.uniform(-0.012, 0.012)
        yb = by + off + slope * (xs_ext - 0.5) + amp * np.sin(2 * np.pi * freq * xs_ext + phase)
        lo_i = int(rng.integers(0, 25))
        hi_i = int(rng.integers(190, 220))
        ax.plot(xs_ext[lo_i:hi_i], yb[lo_i:hi_i], color=colors["coil_bg"], lw=1.25,
                alpha=0.80, solid_capstyle="round", zorder=2)

    # Prominent extended orange wavy ribbon
    xe = np.linspace(0.135, 0.865, 240)
    ye = by + 0.018 * np.sin(2.05 * np.pi * (xe - 0.14) / 0.72) - 0.004 * np.cos(3.2 * np.pi * xe)
    _draw_ribbon_curve(ax, xe, ye, lw_main=4.8,
                       color_fill=colors["ribbon"],
                       color_edge=colors["ribbon_edge"], zorder=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(202505)

    # Exact target aspect ratio 894 x 556 (AR = 1.608)
    fig = plt.figure(figsize=(8.94, 5.56), dpi=240, facecolor="#FFFFFF")

    # Left schematic column axes
    ax_sch = fig.add_axes([0.025, 0.010, 0.215, 0.945])
    _draw_left_schematic(ax_sch, colors)

    # Panel title and top-left label
    fig.text(0.052, 0.908, "e", fontsize=19.0, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.160, 0.888, r"目标 $R_{\mathrm{e}}$", fontsize=13.8, ha="center", va="center", color="#000000")
    fig.text(0.212, 0.798, r"$n =$", fontsize=13.0, ha="center", va="center", color="#000000")

    # Three panels geometry matching lib1_08993_p05.png closely
    panel_w = 0.2015
    panel_h = 0.672
    panel_y = 0.088
    panel_xs = [0.251, 0.501, 0.752]

    # Panel definitions: exact counts, means, error bars, bottom IDs, stats, and violin synthesis params
    panels = [
        {
            "title": "31 Å",
            "ids": ("35", "36"),
            "ns": (8, 10),
            "means": (0.535, 0.494),
            "errs": (0.0085, 0.0280),
            "sig": "**",
            "sig_size": 14.0,
            "sig_y": 0.109,
            "show_ylabels": True,
            "show_band_label": True,
            "v_params": [
                dict(center=0.535, spread=0.036, lower_clip=0.415, upper_clip=0.642,
                     tail_low_prob=0.55, tail_low_span=0.102, tail_high_prob=0.45,
                     tail_high_span=0.095, bimodal=False, n_pts=34, bw_scale=1.18, width=0.31),
                dict(center=0.515, spread=0.140, lower_clip=0.295, upper_clip=0.730,
                     tail_low_prob=0.40, tail_low_span=0.125, tail_high_prob=0.40,
                     tail_high_span=0.135, bimodal=True, n_pts=38, bw_scale=1.08, width=0.30),
            ],
        },
        {
            "title": "48 Å",
            "ids": ("37", "38"),
            "ns": (10, 9),
            "means": (0.440, 0.384),
            "errs": (0.0042, 0.0072),
            "sig": "****",
            "sig_size": 14.0,
            "sig_y": 0.109,
            "show_ylabels": False,
            "show_band_label": False,
            "v_params": [
                dict(center=0.440, spread=0.023, lower_clip=0.275, upper_clip=0.510,
                     tail_low_prob=0.65, tail_low_span=0.105, tail_high_prob=0.25,
                     tail_high_span=0.055, bimodal=False, n_pts=32, bw_scale=1.18, width=0.31),
                dict(center=0.384, spread=0.028, lower_clip=0.218, upper_clip=0.454,
                     tail_low_prob=0.70, tail_low_span=0.125, tail_high_prob=0.25,
                     tail_high_span=0.052, bimodal=False, n_pts=32, bw_scale=1.18, width=0.30),
            ],
        },
        {
            "title": "64 Å",
            "ids": ("39", "40"),
            "ns": (9, 9),
            "means": (0.226, 0.221),
            "errs": (0.0068, 0.0072),
            "sig": "不显著",
            "sig_size": 11.0,
            "sig_y": 0.118,
            "show_ylabels": False,
            "show_band_label": False,
            "v_params": [
                dict(center=0.226, spread=0.029, lower_clip=0.118, upper_clip=0.348,
                     tail_low_prob=0.55, tail_low_span=0.095, tail_high_prob=0.55,
                     tail_high_span=0.102, bimodal=False, n_pts=32, bw_scale=1.15, width=0.31),
                dict(center=0.221, spread=0.028, lower_clip=0.122, upper_clip=0.354,
                     tail_low_prob=0.55, tail_low_span=0.090, tail_high_prob=0.55,
                     tail_high_span=0.105, bimodal=False, n_pts=32, bw_scale=1.15, width=0.31),
            ],
        },
    ]

    band_lo, band_hi = 0.215, 0.348

    for p_idx, (px, pinfo) in enumerate(zip(panel_xs, panels)):
        ax = fig.add_axes([px, panel_y, panel_w, panel_h])
        ax.set_facecolor("#FFFFFF")

        # Title + horizontal underline above each panel (in figure coords for crisp alignment)
        cx_fig = px + panel_w * 0.5
        fig.text(cx_fig, 0.888, pinfo["title"], fontsize=13.8, ha="center", va="center", color="#000000")
        fig.lines.append(
            matplotlib.lines.Line2D(
                [px + 0.008, px + panel_w - 0.008], [0.858, 0.858],
                transform=fig.transFigure, color="#1A1A1A", lw=0.95
            )
        )

        # Sample sizes n aligned directly over the two violin centers (x=0 and x=1 in xlim=[-0.5, 1.5])
        x0_fig = px + panel_w * 0.25
        x1_fig = px + panel_w * 0.75
        fig.text(x0_fig, 0.798, str(pinfo["ns"][0]), fontsize=13.2, ha="center", va="center", color="#000000")
        fig.text(x1_fig, 0.798, str(pinfo["ns"][1]), fontsize=13.2, ha="center", va="center", color="#000000")

        # Shaded benchmark range band ("基准范围" / "Library range")
        ax.axhspan(band_lo, band_hi, facecolor=colors["band"], edgecolor="none",
                   alpha=colors["band_alpha"], zorder=0)
        if pinfo["show_band_label"]:
            ax.text(0.5, 0.5 * (band_lo + band_hi), "基准\n范围",
                    ha="center", va="center", fontsize=13.0, linespacing=1.24,
                    color="#000000", zorder=6)

        # Horizontal dashed guide band spanning between the two group means across the full panel
        m0, m1 = pinfo["means"]
        y_lo_m, y_hi_m = min(m0, m1), max(m0, m1)
        rect_mean = Rectangle(
            (-0.495, y_lo_m), 1.99, y_hi_m - y_lo_m,
            facecolor="none", edgecolor=colors["mean_line"],
            linestyle="--", linewidth=0.80, zorder=2
        )
        ax.add_patch(rect_mean)

        # Overlapping translucent replicate violin outlines
        for g_idx in range(2):
            n_rep = pinfo["ns"][g_idx]
            vp = pinfo["v_params"][g_idx]
            w_scale = vp["width"]
            for r_i in range(n_rep):
                # Subtle natural variation across ensemble replicates without harsh flat shelves
                lo_c = vp["lower_clip"] + (rng.uniform(0.0, 0.025) if r_i > 1 else 0.0)
                hi_c = vp["upper_clip"] - (rng.uniform(0.0, 0.022) if r_i > 1 else 0.0)
                if p_idx == 1 and g_idx == 0 and r_i == 0:
                    # Signature single long lower whisker tail in panel 2 left group
                    lo_c = 0.052
                ys, dens = _build_replicate_kde(
                    rng,
                    center=vp["center"],
                    spread=vp["spread"],
                    lower_clip=lo_c,
                    upper_clip=hi_c,
                    tail_low_prob=vp["tail_low_prob"],
                    tail_low_span=vp["tail_low_span"],
                    tail_high_prob=vp["tail_high_prob"],
                    tail_high_span=vp["tail_high_span"],
                    bimodal=vp["bimodal"],
                    n_pts=vp["n_pts"],
                    bw_scale=vp["bw_scale"],
                )
                hw = dens * w_scale * rng.uniform(0.84, 1.05)
                if p_idx == 1 and g_idx == 0 and r_i == 0:
                    # Add slender single downward tail spike matching the original
                    ys = np.concatenate([[0.052, 0.27], ys])
                    hw = np.concatenate([[0.0018, 0.0045], hw])
                xs_poly = np.concatenate([g_idx - hw, (g_idx + hw)[::-1], [g_idx - hw[0]]])
                ys_poly = np.concatenate([ys, ys[::-1], [ys[0]]])
                ax.plot(xs_poly, ys_poly, color=colors["violin"], lw=0.62, alpha=0.58, zorder=3)

        # In panel 3 left group, add subtle ultra-thin tail reaching bottom frame like original
        if p_idx == 2:
            ax.plot([0.0, 0.0], [0.048, 0.145], color=colors["violin"], lw=0.50, alpha=0.42, zorder=2.8)

        # Group mean markers & vertical error bars
        for g_idx in range(2):
            ax.errorbar(
                g_idx, pinfo["means"][g_idx], yerr=pinfo["errs"][g_idx],
                fmt="o", color=colors["dot"], ecolor=colors["dot"],
                markersize=6.2, elinewidth=1.75, capsize=3.8, capthick=1.6,
                zorder=10
            )

        # Bottom significance bracket + group ID labels inside the bottom margin of the panel
        by_bar = 0.098
        by_top = 0.114
        ax.plot([0.0, 0.0, 1.0, 1.0], [by_top, by_bar, by_bar, by_top],
                color="#1A1A1A", lw=0.90, solid_capstyle="projecting", zorder=8)
        ax.text(0.5, pinfo["sig_y"], pinfo["sig"], ha="center", va="bottom",
                fontsize=pinfo["sig_size"], color="#000000", zorder=9)
        ax.text(0.0, 0.072, pinfo["ids"][0], ha="center", va="center",
                fontsize=12.8, color="#000000", zorder=9)
        ax.text(1.0, 0.072, pinfo["ids"][1], ha="center", va="center",
                fontsize=12.8, color="#000000", zorder=9)

        # Axes limits, inward ticks, clean spines
        ax.set_xlim(-0.5, 1.5)
        ax.set_ylim(0.048, 0.652)
        ax.set_yticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
        ax.set_xticks([])
        if pinfo["show_ylabels"]:
            ax.set_yticklabels(["0.1", "0.2", "0.3", "0.4", "0.5", "0.6"],
                               fontsize=13.0, color="#000000")
        else:
            ax.set_yticklabels([])
        ax.tick_params(axis="y", which="major", direction="in", length=4.5, width=0.95,
                       left=True, right=False, pad=5.5, colors="#000000")
        ax.tick_params(axis="x", which="both", bottom=False, top=False)
        for sp in ("top", "bottom", "left", "right"):
            ax.spines[sp].set_visible(True)
            ax.spines[sp].set_linewidth(0.95)
            ax.spines[sp].set_color("#1A1A1A")

    # Invisible tiny corner anchors to lock tight-bbox aspect ratio to exact 894x556 proportions
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  facecolor="none", edgecolor="none")
    )
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    main()
