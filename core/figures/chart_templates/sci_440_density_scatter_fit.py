import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator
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


def _resolve_theme():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    is_themed = bool(env_cmap or env_pal or env_custom)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        pal = get_palette("auto")
        stops = [pal[i % len(pal)] for i in range(min(6, max(3, len(pal))))]
        cmap = mcolors.LinearSegmentedColormap.from_list("themed_density", stops, N=256)
    else:
        # Classic flow-cytometry pseudocolor matching the reference precisely
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "flow_pseudocolor",
            [
                (0.00, "#0010E8"),
                (0.18, "#0048FF"),
                (0.34, "#00B8FF"),
                (0.50, "#08E8A0"),
                (0.64, "#38F020"),
                (0.78, "#FFE600"),
                (0.90, "#FF6600"),
                (1.00, "#EE0800"),
            ],
            N=256,
        )

    if is_themed:
        pal = get_palette("auto")
        qbox_fill = mcolors.to_rgba(pal[0], alpha=0.22)
        bar_color = pal[1] if len(pal) > 1 else "#1F2937"
    else:
        qbox_fill = "#DFDFDF"
        bar_color = "#111111"

    return cmap, qbox_fill, bar_color


def _sample_curved_ridge(rng, n, t_low, t_high, mode_t, t_spread, x0, x1, y_fn, sy, sx_noise=0.11, skew=0.0):
    """Sample a smooth curved manifold typical of coupled fluorescence/signal streams."""
    u = rng.beta(mode_t, t_spread, size=n)
    t = t_low + (t_high - t_low) * u
    x = x0 + (x1 - x0) * t + rng.normal(0.0, sx_noise, size=n)
    y = y_fn(t) + rng.normal(0.0, sy, size=n)
    if skew != 0.0:
        y += skew * (x - (x0 + (x1 - x0) * t))
    return x, y


def _sample_bivariate(rng, n, mx, my, sx, sy, rho=0.0):
    cov = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
    pts = rng.multivariate_normal([mx, my], cov, size=n)
    return pts[:, 0], pts[:, 1]


def _build_panel_points(rng, panel_idx, x_gate, y_gate):
    """Generate realistic multi-population 2D log10 density scatter data matching target Q2/(Q2+Q3)."""
    targets = [54.3, 74.7, 13.0, 15.8, 37.8, 67.8]
    target_pct = targets[panel_idx]

    # Common background (Q4) cluster
    if panel_idx in (0, 1):
        n_q4 = 4200
        q4x, q4y = _sample_bivariate(rng, n_q4, 1.38, 1.25, 0.42, 0.43, rho=0.18)
        n_halo = 900
        hx, hy = _sample_bivariate(rng, n_halo, 1.80, 1.45, 0.65, 0.50, rho=0.12)
        q4x = np.concatenate([q4x, hx])
        q4y = np.concatenate([q4y, hy])
    elif panel_idx in (2, 3):
        n_q4 = 10200
        q4x, q4y = _sample_bivariate(rng, n_q4, 1.44, 1.28, 0.40, 0.37, rho=0.28)
        n_halo = 1500
        q4hx, q4hy = _sample_bivariate(rng, n_halo, 1.48, 1.25, 0.62, 0.55, rho=0.15)
        n_q1 = 560 if panel_idx == 2 else 620
        hx, hy = _sample_bivariate(rng, n_q1, 1.85, 3.05, 0.55, 0.42, rho=0.05)
        q4x = np.concatenate([q4x, q4hx, hx])
        q4y = np.concatenate([q4y, q4hy, hy])
    else:
        n_q4 = 3800
        q4x, q4y = _sample_bivariate(rng, n_q4, 1.45, 1.28, 0.42, 0.40, rho=0.20)
        n_q1 = 480
        hx, hy = _sample_bivariate(rng, n_q1, 2.05, 2.55, 0.60, 0.54, rho=0.25)
        q4x = np.concatenate([q4x, hx])
        q4y = np.concatenate([q4y, hy])

    # Build a smooth pool of active/responding population points for (Q2 + Q3)
    if panel_idx == 0:
        # Pair 1 Dark (54.3%): smooth rising curved stream from Q3 into dense Q2 core + tail to (4.9, 3.85)
        tx1, ty1 = _sample_curved_ridge(
            rng, 6000, 0.0, 1.0, 2.0, 2.2, 2.95, 4.18,
            lambda t: 1.32 + 1.90 * t + 0.12 * np.sin(np.pi * t), 0.23, sx_noise=0.19, skew=0.30
        )
        tx2, ty2 = _sample_bivariate(rng, 4600, 4.02, 3.12, 0.33, 0.28, rho=0.58)
        tx3, ty3 = _sample_curved_ridge(
            rng, 2500, 0.0, 1.0, 1.6, 2.0, 3.70, 4.92,
            lambda t: 2.86 + 0.90 * t, 0.18, sx_noise=0.13, skew=0.40
        )
        tx4, ty4 = _sample_bivariate(rng, 3200, 3.55, 2.05, 0.35, 0.38, rho=0.55)
        px = np.concatenate([tx1, tx2, tx3, tx4])
        py = np.concatenate([ty1, ty2, ty3, ty4])
        dy_pool = np.linspace(-0.25, 0.25, 161)

    elif panel_idx == 1:
        # Pair 1 Light (74.7%): strong shift up into huge red-orange Q2 core + tail staying below y=4.05
        tx1, ty1 = _sample_curved_ridge(
            rng, 4400, 0.0, 1.0, 2.3, 2.0, 3.05, 4.25,
            lambda t: 1.40 + 1.80 * t, 0.24, sx_noise=0.20, skew=0.32
        )
        tx2, ty2 = _sample_bivariate(rng, 7000, 4.08, 3.12, 0.35, 0.29, rho=0.55)
        tx3, ty3 = _sample_curved_ridge(
            rng, 2500, 0.0, 1.0, 1.6, 2.1, 3.75, 4.94,
            lambda t: 2.92 + 0.88 * t, 0.17, sx_noise=0.13, skew=0.38
        )
        tx4, ty4 = _sample_bivariate(rng, 2000, 3.50, 2.10, 0.35, 0.40, rho=0.50)
        px = np.concatenate([tx1, tx2, tx3, tx4])
        py = np.concatenate([ty1, ty2, ty3, ty4])
        dy_pool = np.linspace(-0.25, 0.25, 161)

    elif panel_idx == 2:
        # Pair 2 Dark (13.0%): dense orange-red diagonal ridge in Q3 + modest cyan cloud in Q2
        tx1, ty1 = _sample_curved_ridge(
            rng, 10200, 0.0, 1.0, 2.0, 2.1, 2.95, 4.76,
            lambda t: 1.24 + 1.12 * (t ** 0.96), 0.16, sx_noise=0.14, skew=0.38
        )
        tx2, ty2 = _sample_bivariate(rng, 1320, 3.90, 3.16, 0.34, 0.28, rho=0.38)
        tx3, ty3 = _sample_bivariate(rng, 420, 3.55, 2.75, 0.46, 0.48, rho=0.22)
        px = np.concatenate([tx1, tx2, tx3])
        py = np.concatenate([ty1, ty2, ty3])
        dy_pool = np.linspace(-0.35, 0.25, 181)

    elif panel_idx == 3:
        # Pair 2 Light (15.8%): dense Q3 diagonal ridge + slightly stronger Q2 cluster
        tx1, ty1 = _sample_curved_ridge(
            rng, 10000, 0.0, 1.0, 2.0, 2.1, 2.98, 4.80,
            lambda t: 1.26 + 1.14 * (t ** 0.96), 0.17, sx_noise=0.14, skew=0.38
        )
        tx2, ty2 = _sample_bivariate(rng, 1750, 3.95, 3.18, 0.36, 0.29, rho=0.40)
        tx3, ty3 = _sample_bivariate(rng, 480, 3.60, 2.78, 0.48, 0.48, rho=0.25)
        px = np.concatenate([tx1, tx2, tx3])
        py = np.concatenate([ty1, ty2, ty3])
        dy_pool = np.linspace(-0.35, 0.25, 181)

    elif panel_idx == 4:
        # Pair 3 Dark (37.8%): continuous bimodal Q3->Q2 diagonal band matching original
        tx1, ty1 = _sample_bivariate(rng, 5200, 3.42, 1.88, 0.35, 0.36, rho=0.60)
        tx2, ty2 = _sample_bivariate(rng, 3900, 4.02, 3.04, 0.33, 0.29, rho=0.58)
        tx3, ty3 = _sample_curved_ridge(
            rng, 3600, 0.0, 1.0, 1.8, 1.9, 3.18, 4.84,
            lambda t: 1.56 + 2.06 * t, 0.21, sx_noise=0.15, skew=0.42
        )
        px = np.concatenate([tx1, tx2, tx3])
        py = np.concatenate([ty1, ty2, ty3])
        dy_pool = np.linspace(-0.25, 0.25, 161)

    else:
        # Pair 3 Light (67.8%): strong shift upward into huge red-orange Q2 core + weaker Q3 tail
        tx1, ty1 = _sample_bivariate(rng, 2600, 3.42, 1.92, 0.34, 0.40, rho=0.56)
        tx2, ty2 = _sample_bivariate(rng, 7000, 4.08, 3.12, 0.35, 0.28, rho=0.56)
        tx3, ty3 = _sample_curved_ridge(
            rng, 2600, 0.0, 1.0, 1.8, 2.0, 3.35, 4.92,
            lambda t: 2.02 + 1.72 * t, 0.20, sx_noise=0.15, skew=0.42
        )
        px = np.concatenate([tx1, tx2, tx3])
        py = np.concatenate([ty1, ty2, ty3])
        dy_pool = np.linspace(-0.25, 0.25, 161)

    # Light background scatter halo across the active quadrants matching real cytometer noise
    n_noise = 820 if panel_idx in (2, 3) else 950
    nx, ny = _sample_bivariate(rng, n_noise, 3.15, 2.25, 0.90, 0.78, rho=0.35)

    # Calibrate vertical offset (smoothly!) so actual Q2/(Q2+Q3)*100 equals target_pct
    best_dy = 0.0
    best_err = 1e9
    for dy in dy_pool:
        x_all = np.concatenate([q4x, px, nx])
        y_all = np.concatenate([q4y, py + dy, ny])
        mask_in = (x_all >= 0.05) & (x_all <= 4.98) & (y_all >= 0.05) & (y_all <= 4.98)
        xa, ya = x_all[mask_in], y_all[mask_in]
        q2 = np.sum((xa >= x_gate) & (ya >= y_gate))
        q3 = np.sum((xa >= x_gate) & (ya < y_gate))
        pct = 100.0 * q2 / max(1, q2 + q3)
        err = abs(pct - target_pct)
        if err < best_err:
            best_err = err
            best_dy = dy

    x_all = np.concatenate([q4x, px, nx])
    y_all = np.concatenate([q4y, py + best_dy, ny])
    mask = (x_all >= 0.04) & (x_all <= 4.98) & (y_all >= 0.04) & (y_all <= 4.98)
    x_all, y_all = x_all[mask], y_all[mask]

    q2 = np.sum((x_all >= x_gate) & (y_all >= y_gate))
    q3 = np.sum((x_all >= x_gate) & (y_all < y_gate))
    actual_pct = 100.0 * q2 / max(1, q2 + q3)
    return x_all, y_all, actual_pct


def _compute_density(x, y, bins=110, sigma=1.65):
    hist, xedges, yedges = np.histogram2d(x, y, bins=bins, range=[[0, 5], [0, 5]])
    smooth = gaussian_filter(hist, sigma=sigma)
    ix = np.clip(np.searchsorted(xedges, x, side="right") - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, y, side="right") - 1, 0, bins - 1)
    d = smooth[ix, iy]
    # Mild power compression brings out crisp blue->cyan->green->yellow->red layering
    d_norm = d / max(1e-9, d.max())
    d_norm = np.power(np.clip(d_norm, 0.0, 1.0), 0.72)
    return d_norm


def _set_log10_minor_ticks(ax, axis="both"):
    minor_locs = []
    for decade in range(5):
        for k in range(2, 10):
            minor_locs.append(decade + np.log10(k))
    if axis in ("x", "both"):
        ax.xaxis.set_minor_locator(FixedLocator(minor_locs))
    if axis in ("y", "both"):
        ax.yaxis.set_minor_locator(FixedLocator(minor_locs))


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, qbox_fill, bar_color = _resolve_theme()
    rng = np.random.default_rng(20260440)

    # Match reference aspect ratio 1795 / 476 = 3.771
    fig_w, fig_h = 13.20, 3.50
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-bleed anchor so bbox_inches="tight" locks exact canvas aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")
    # Transparent corner artists ensure exact 13.20:3.50 (ar=3.771) bounding box
    bg_ax.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", alpha=0.01, edgecolors="none")

    # Panel geometry (figure-normalized)
    x_starts = [0.085, 0.212, 0.348, 0.475, 0.611, 0.738]
    pw = 0.107
    y0 = 0.305
    ph = 0.435

    x_gate = 2.40
    y_gate = 2.60
    titles = ["暗场", "10 min 光照"] * 3

    for i, xs in enumerate(x_starts):
        ax = fig.add_axes([xs, y0, pw, ph])
        ax.set_facecolor("#FFFFFF")

        x, y, pct = _build_panel_points(rng, i, x_gate, y_gate)
        d = _compute_density(x, y, bins=115, sigma=1.65)
        order = np.argsort(d)
        ax.scatter(
            x[order],
            y[order],
            c=d[order],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=0.68,
            marker="o",
            edgecolors="none",
            rasterized=True,
            zorder=2,
        )

        # Gate crosshairs
        ax.axvline(x_gate, color="#111111", linewidth=0.95, zorder=5)
        ax.axhline(y_gate, color="#111111", linewidth=0.95, zorder=5)

        # Percentage readout inside Q2 (clean white corner above point tail)
        ax.text(
            4.86,
            4.72,
            f"{pct:.1f}%",
            ha="right",
            va="top",
            fontsize=11.0,
            color="#111111",
            zorder=6,
        )

        # Axes limits & ticks
        ax.set_xlim(0, 5)
        ax.set_ylim(0, 5)
        ax.set_xticks([0, 1, 2, 3, 4, 5])
        ax.set_yticks([0, 1, 2, 3, 4, 5])
        ax.set_xticklabels(["0", "1", "2", "3", "4", "5"], fontsize=10.5, color="#111111")
        if i == 0:
            ax.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=10.5, color="#111111")
        else:
            ax.set_yticklabels([])

        _set_log10_minor_ticks(ax, axis="both")
        ax.tick_params(axis="both", which="major", direction="out", length=3.8, width=0.85, pad=3.5, color="#111111")
        ax.tick_params(axis="both", which="minor", direction="out", length=2.1, width=0.65, color="#111111")

        for spine in ax.spines.values():
            spine.set_linewidth(0.85)
            spine.set_color("#111111")

        # Condition title centered above panel
        bg_ax.text(
            xs + pw * 0.5,
            y0 + ph + 0.045,
            titles[i],
            ha="center",
            va="center",
            fontsize=12.0,
            color="#111111",
        )

    # Three horizontal black divider bars above paired panels
    for pair_idx in range(3):
        left_x = x_starts[2 * pair_idx] - 0.002
        right_x = x_starts[2 * pair_idx + 1] + pw + 0.002
        bg_ax.plot(
            [left_x, right_x],
            [0.848, 0.848],
            color=bar_color,
            linewidth=1.55,
            solid_capstyle="butt",
        )

    # Shared Y-axis label + upward arrow (left of panel 1)
    bg_ax.text(
        0.048,
        0.435,
        r"通道 B ($\log_{10}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )
    bg_ax.annotate(
        "",
        xy=(0.048, 0.775),
        xytext=(0.048, 0.595),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.6, mutation_scale=11),
    )

    # Shared X-axis label + rightward arrow (below panels 1..6)
    bg_ax.text(
        0.138,
        0.172,
        r"通道 A ($\log_{10}$)",
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )
    bg_ax.annotate(
        "",
        xy=(x_starts[-1] + pw + 0.002, 0.172),
        xytext=(0.200, 0.172),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.7, mutation_scale=11),
    )

    # Rightmost Q1-Q4 legend schematic (exact visual square in physical inches)
    q_x = 0.864
    q_w = 0.084
    q_h = q_w * (fig_w / fig_h)  # exact 1:1 square
    q_y = y0 + ph - q_h - 0.005

    rect = mpatches.Rectangle(
        (q_x, q_y),
        q_w,
        q_h,
        facecolor=qbox_fill,
        edgecolor="#111111",
        linewidth=1.8,
        zorder=3,
    )
    bg_ax.add_patch(rect)
    bg_ax.plot([q_x + q_w * 0.5, q_x + q_w * 0.5], [q_y, q_y + q_h], color="#111111", lw=1.6, zorder=4)
    bg_ax.plot([q_x, q_x + q_w], [q_y + q_h * 0.5, q_y + q_h * 0.5], color="#111111", lw=1.6, zorder=4)

    q_labels = [
        (0.25, 0.75, "Q1"),
        (0.75, 0.75, "Q2"),
        (0.25, 0.25, "Q4"),
        (0.75, 0.25, "Q3"),
    ]
    for fx, fy, lbl in q_labels:
        bg_ax.text(
            q_x + q_w * fx,
            q_y + q_h * fy,
            lbl,
            ha="center",
            va="center",
            fontsize=12.5,
            color="#111111",
            zorder=5,
        )

    bg_ax.text(
        q_x + q_w * 0.5,
        y0 + ph + 0.048,
        "Q2/(Q2 + Q3) (%)",
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
