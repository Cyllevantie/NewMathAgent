import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_palette:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = (list(pal) * 5)[:5]
        return {
            "waterfall": pal[0],
            "front": pal[1],
            "orange": pal[2],
            "purple": pal[3],
            "blue": pal[4],
            "dashed": pal[1],
            "cmap": plt.get_cmap(cmap_name) if cmap_name else None,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "waterfall": cmap(0.42),
            "front": cmap(0.88),
            "orange": cmap(0.72),
            "purple": cmap(0.18),
            "blue": cmap(0.55),
            "dashed": cmap(0.88),
            "cmap": cmap,
        }
    return {
        "waterfall": "#1DA2D4",
        "front": "#D02EE8",
        "orange": "#FF9800",
        "purple": "#70309F",
        "blue": "#00AFEF",
        "dashed": "#D624DD",
        "cmap": None,
    }


def _generate_spectra(n_traces=52, n_pts=480):
    """Synthesize realistic time-resolved IR absorption waterfall spectra."""
    rng = np.random.default_rng(20240388)
    wn = np.linspace(2500.0, 1000.0, n_pts)
    t_vals = np.linspace(0.0, 1.0, n_traces)

    # Front trace (t = 0) baseline shape: asymmetric main peak, secondary peak, broad hump, negative dips
    def gauss(x, mu, sigma, amp):
        return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)

    spectra = np.zeros((n_traces, n_pts))
    for i, t in enumerate(t_vals):
        # Main intense band around 1642 cm^-1 (sharp peak decaying in a dramatic fan to the right)
        center_main = 1642.0 - 48.0 * (1.0 - np.exp(-t / 0.14))
        amp_main = 0.00222 * np.exp(-t / 0.095)
        y = (
            gauss(wn, center_main, 38.0, amp_main)
            + gauss(wn, center_main - 36.0, 22.0, 0.22 * amp_main)
            + gauss(wn, center_main + 44.0, 30.0, 0.21 * amp_main)
            + gauss(wn, 1742.0, 20.0, 0.00009 * np.exp(-t / 0.08))
        )

        # Secondary drifting ridge fan behind the main peak (authentic Nat Chem waterfall depth)
        y += gauss(wn, 1575.0 - 115.0 * t, 36.0, 0.00038 * np.exp(-((t - 0.19) / 0.14) ** 2))
        y += gauss(wn, 1485.0 - 95.0 * t, 42.0, 0.00022 * np.exp(-((t - 0.44) / 0.24) ** 2))
        y += gauss(wn, 1385.0 - 70.0 * t, 36.0, 0.00014 * np.exp(-((t - 0.56) / 0.28) ** 2))
        y += gauss(wn, 1815.0 + 35.0 * t, 50.0, 0.00011 * np.exp(-((t - 0.32) / 0.34) ** 2))

        # Medium band at ~1374 cm^-1 (solid orange arrow)
        y += gauss(wn, 1374.0, 40.0, 0.00072 * np.exp(-t / 0.055))
        y += gauss(wn, 1344.0, 20.0, 0.00013 * np.exp(-t / 0.04))

        # Broad weak hump around ~2115 cm^-1 (1st dashed magenta arrow)
        y += gauss(wn, 2115.0, 78.0, 0.00022 * np.exp(-t / 0.22))

        # Small shoulder/bump feature near ~1484 cm^-1 (4th dashed magenta arrow)
        y += gauss(wn, 1484.0, 14.0, 0.00015 * np.exp(-t / 0.05))
        y -= gauss(wn, 1514.0, 18.0, 0.00008 * np.exp(-t / 0.05))
        y -= gauss(wn, 1456.0, 15.0, 0.00006 * np.exp(-t / 0.05))

        # Sharp negative dips at 2342 cm^-1 (CO2) and 1094 cm^-1 (solid purple and blue arrows)
        y -= gauss(wn, 2342.0, 5.8, 0.00024 * np.exp(-t / 0.025))
        y -= gauss(wn, 1094.0, 5.5, 0.00025 * np.exp(-t / 0.025))

        # Authentic jagged FTIR baseline noise (dense, crisp micro-peaks across all cyan traces)
        fine_noise = gaussian_filter1d(rng.normal(0.0, 1.0, n_pts), sigma=0.85) * 0.000048
        med_noise = gaussian_filter1d(rng.normal(0.0, 1.0, n_pts), sigma=3.0) * 0.000078
        high_freq = rng.normal(0.0, 0.000018, n_pts)

        noise_scale = 0.50 if i == 0 else (0.98 + 0.28 * t)
        y += (fine_noise + med_noise + high_freq) * noise_scale

        if i > 0:
            y += 0.000032 * np.sin((wn - 1000.0) / 140.0 + 2.1 * t)

        spectra[i] = y

    return wn, t_vals, spectra


def main():
    colors = _resolve_colors()
    wn, t_vals, spectra = _generate_spectra(n_traces=52, n_pts=480)

    # Exact reference aspect ratio: 1452 x 990 = 1.4667
    fig = plt.figure(figsize=(7.333, 5.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible full-canvas bounding frame so bbox_inches="tight" preserves exact aspect ratio
    ax.add_patch(
        Rectangle((0.001, 0.001), 0.998, 0.998, fill=False, edgecolor="#FFFFFF", linewidth=0.2, zorder=0)
    )

    # Oblique projection geometry matched 1:1 to reference
    x_left0, x_right0 = 0.068, 0.734
    y_base0 = 0.244
    dx_depth = 0.208
    dy_depth_base = 0.678

    # Bottom x-axis (sits below front baseline to give room for upward feature arrows)
    ax_x0, ax_x1 = 0.063, 0.731
    ax_y = 0.155

    # Right depth axis
    d_x0, d_y0 = ax_x1, ax_y
    d_x1, d_y1 = ax_x1 + 0.211, 0.892

    # Vertical scale: 0.0005 Absorption = 0.136 in normalized figure height
    y_scale = 0.136 / 0.0005

    def wn_to_x0(w):
        return x_left0 + (2500.0 - w) / 1500.0 * (x_right0 - x_left0)

    # Draw waterfall back-to-front so front curves cleanly occlude rear curves
    n_traces = len(t_vals)
    x_base_norm = (2500.0 - wn) / 1500.0

    for i in range(n_traces - 1, -1, -1):
        t = t_vals[i]
        x_curve = (x_left0 + t * dx_depth) + x_base_norm * (x_right0 - x_left0)
        y_base = y_base0 + t * dy_depth_base
        y_curve = y_base + spectra[i] * y_scale

        # White occlusion skirt under each curve
        y_skirt = y_base - 0.085
        ax.fill_between(
            x_curve,
            y_skirt,
            y_curve,
            color="#FFFFFF",
            linewidth=0.0,
            zorder=2 + (n_traces - i) * 2,
        )

        # Subtle vertical pale right-edge line connecting back cyan traces down toward depth axis
        if i > 0:
            t_edge = i / (n_traces - 1)
            y_edge_bot = d_y0 + t_edge * (d_y1 - d_y0) + 0.012
            ax.plot(
                [x_curve[-1], x_curve[-1]],
                [y_edge_bot, y_curve[-1]],
                color=colors["waterfall"] if colors["cmap"] is None else colors["cmap"](0.20 + 0.65 * t),
                linewidth=0.45,
                alpha=0.28,
                zorder=2 + (n_traces - i) * 2,
            )

        if i == 0:
            line_color = colors["front"]
            lw = 1.02
            z_line = 3 + n_traces * 2
        else:
            if colors["cmap"] is not None:
                line_color = colors["cmap"](0.18 + 0.68 * (1.0 - t))
            else:
                line_color = colors["waterfall"]
            lw = 0.60 + 0.14 * (1.0 - t)
            z_line = 3 + (n_traces - i) * 2

        ax.plot(x_curve, y_curve, color=line_color, linewidth=lw, solid_joinstyle="round", zorder=z_line)

    # Bottom white mask strip below the front curve down to the x-axis (for clean crisp x-axis & arrows)
    ax.add_patch(
        Rectangle((0.04, 0.0), 0.70, ax_y, facecolor="#FFFFFF", edgecolor="none", zorder=200)
    )

    # Bottom x-axis spine & ticks (every 125 cm^-1, labeled every 250 cm^-1)
    ax.plot([ax_x0, ax_x1], [ax_y, ax_y], color="#000000", linewidth=1.7, solid_capstyle="butt", zorder=210)
    tick_wns = np.arange(1000, 2501, 125)
    for w in tick_wns:
        tx = ax_x0 + (2500.0 - w) / 1500.0 * (ax_x1 - ax_x0)
        is_major = (w % 250 == 0)
        tlen = 0.015 if is_major else 0.012
        ax.plot([tx, tx], [ax_y, ax_y - tlen], color="#000000", linewidth=1.55, solid_capstyle="butt", zorder=210)
        if is_major:
            ax.text(
                tx,
                ax_y - 0.032,
                f"{int(w):,}",
                ha="center",
                va="top",
                fontsize=9.5,
                color="#000000",
                zorder=215,
            )

    # X-axis label (localized Chinese with LaTeX mathtext unit)
    ax.text(
        0.5 * (ax_x0 + ax_x1),
        0.073,
        r"波数 ($\mathrm{cm}^{-1}$)",
        ha="center",
        va="center",
        fontsize=12.5,
        color="#000000",
        zorder=215,
    )

    # Right depth axis spine & horizontal ticks (6 equal intervals)
    ax.plot([d_x0, d_x1], [d_y0, d_y1], color="#000000", linewidth=1.7, solid_capstyle="butt", zorder=210)
    for k in range(1, 7):
        frac = k / 6.0
        tx = d_x0 + frac * (d_x1 - d_x0)
        ty = d_y0 + frac * (d_y1 - d_y0)
        tlen = 0.015 if k == 6 else 0.011
        ax.plot([tx, tx + tlen], [ty, ty], color="#000000", linewidth=1.6, solid_capstyle="butt", zorder=210)

    # Vertical scale bar (top-left)
    sb_x = 0.153
    sb_y0, sb_y1 = 0.763, 0.899
    ax.plot([sb_x, sb_x], [sb_y0, sb_y1], color="#000000", linewidth=1.45, solid_capstyle="butt", zorder=220)
    ax.plot([sb_x - 0.004, sb_x + 0.004], [sb_y0, sb_y0], color="#000000", linewidth=1.45, zorder=220)
    ax.plot([sb_x - 0.004, sb_x + 0.004], [sb_y1, sb_y1], color="#000000", linewidth=1.45, zorder=220)
    ax.text(sb_x - 0.011, 0.5 * (sb_y0 + sb_y1), "吸收强度", ha="right", va="center", fontsize=11.0, color="#000000", zorder=220)
    ax.text(sb_x + 0.011, 0.5 * (sb_y0 + sb_y1), "0.0005", ha="left", va="center", fontsize=11.0, color="#000000", zorder=220)

    # Panel label 'a'
    ax.text(0.041, 0.925, "a", ha="left", va="center", fontsize=17.0, fontweight="bold", color="#000000", zorder=220)

    # Feature indicator arrows pointing up to front spectrum
    def add_arrow(wn_pos, y_start, y_end, color, dashed=False, lw=2.0, mscale=11.5):
        xa = wn_to_x0(wn_pos)
        ls = (0, (2.8, 1.5)) if dashed else "solid"
        arr = FancyArrowPatch(
            (xa, y_start),
            (xa, y_end),
            arrowstyle="-|>",
            mutation_scale=mscale,
            linewidth=lw,
            linestyle=ls,
            color=color,
            shrinkA=0,
            shrinkB=0,
            zorder=225,
        )
        ax.add_patch(arr)

    # 1. Solid purple arrow (CO2 dip at 2342 cm^-1, starts below x-axis)
    add_arrow(2342.0, 0.090, 0.188, colors["purple"], dashed=False, lw=2.05, mscale=10.5)
    # 2. Dashed magenta arrow (broad hump around 2120 cm^-1)
    add_arrow(2122.0, 0.172, 0.286, colors["dashed"], dashed=True, lw=2.15, mscale=11.5)
    # 3. Dashed magenta arrow (shoulder at ~1745 cm^-1)
    add_arrow(1745.0, 0.172, 0.270, colors["dashed"], dashed=True, lw=2.15, mscale=11.5)
    # 4. Dashed magenta arrow (main peak center ~1608 cm^-1)
    add_arrow(1608.0, 0.155, 0.482, colors["dashed"], dashed=True, lw=2.15, mscale=11.5)
    # 5. Dashed magenta arrow (small peak/valley around ~1484 cm^-1)
    add_arrow(1484.0, 0.172, 0.296, colors["dashed"], dashed=True, lw=2.15, mscale=11.5)
    # 6. Solid orange arrow (medium peak around ~1374 cm^-1)
    add_arrow(1374.0, 0.174, 0.365, colors["orange"], dashed=False, lw=2.15, mscale=11.5)
    # 7. Solid cyan-blue arrow (sharp dip at 1094 cm^-1, starts below x-axis)
    add_arrow(1094.0, 0.086, 0.184, colors["blue"], dashed=False, lw=2.05, mscale=10.5)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
