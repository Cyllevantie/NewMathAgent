import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ra, ga, ba = mcolors.to_rgb(hex_a)
    rb, gb, bb = mcolors.to_rgb(hex_b)
    return mcolors.to_hex((ra * (1 - t) + rb * t, ga * (1 - t) + gb * t, ba * (1 - t) + bb * t))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal or cmap_name:
        pal = get_palette("auto") if has_pal else None
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            c_up = mcolors.to_hex(cmap(0.92)) if pal is None else pal[0]
            c_down = mcolors.to_hex(cmap(0.18)) if pal is None else pal[1]
            c_ns = _blend_hex(mcolors.to_hex(cmap(0.45)), "#9E9E9E", 0.35)
        else:
            c_up = pal[0]
            c_down = pal[1]
            base_ns = pal[2] if len(pal) > 2 else pal[1]
            c_ns = _blend_hex(base_ns, "#A8A8A8", 0.42)
        c_up_label = _blend_hex(c_up, "#D95F02", 0.25)
        c_line = _blend_hex(c_ns, "#999999", 0.5)
        return c_down, c_ns, c_up, c_up_label, c_line
    return "#0A1DF0", "#828282", "#EE1010", "#EE4400", "#9E9E9E"


def _build_volcano_data():
    rng = np.random.default_rng(615)

    # --- Significant Down (exact 15 points, x < -1.5, y > 1.301) ---
    down_pts = np.array([
        [-2.70, 2.31],
        [-1.53, 2.18],
        [-1.60, 2.07],
        [-2.78, 1.92],
        [-1.95, 1.71],
        [-1.72, 1.72],
        [-2.41, 1.70],
        [-3.52, 1.64],
        [-2.33, 1.61],
        [-1.90, 1.61],
        [-1.54, 1.57],
        [-2.65, 1.48],
        [-1.62, 1.44],
        [-1.89, 1.38],
        [-1.65, 1.32],
    ])

    # --- Highlighted key Up points (5 indicators) ---
    key_up = [
        (2.53, 2.23, "指标 A", (0.50, 0.00), "left", "center"),
        (7.72, 1.75, "指标 B", (0.45, 0.21), "left", "center"),
        (7.28, 1.60, "指标 C", (0.72, 0.01), "left", "center"),
        (7.30, 1.43, "指标 D", (0.70, -0.07), "left", "center"),
        (6.76, 1.44, "指标 E", (-0.52, 0.09), "right", "center"),
    ]
    key_xy = np.array([[p[0], p[1]] for p in key_up])

    # --- Remaining Up points: 71 total - 5 key = 66 points ---
    up_anchors = np.array([
        # Inner-right upper/mid spire
        [2.92, 2.94], [3.12, 2.66], [3.18, 2.57], [2.46, 2.34],
        [2.90, 2.15], [2.45, 2.13], [1.82, 2.11], [2.16, 2.05],
        [2.35, 2.01], [1.73, 1.94], [1.68, 1.88], [1.92, 1.84],
        [2.30, 1.82], [2.87, 1.78], [1.59, 1.77], [1.84, 1.71],
        [2.05, 1.70], [3.32, 1.68], [2.62, 1.63], [1.63, 1.61],
        [1.81, 1.56], [2.25, 1.57], [3.50, 1.56], [1.54, 1.50],
        [1.76, 1.49], [1.94, 1.47], [2.11, 1.48], [2.82, 1.47],
        [1.62, 1.43], [1.88, 1.40], [2.04, 1.38], [2.48, 1.38],
        [1.70, 1.36], [2.28, 1.35], [2.74, 1.35], [3.16, 1.39],
        [1.83, 1.52], [1.96, 1.60], [2.36, 1.46], [3.98, 1.45],
        [1.56, 1.45], [1.75, 1.34], [2.20, 1.34], [2.62, 1.34],
        # Far-right cluster
        [8.00, 2.46], [6.83, 2.38], [7.66, 2.02], [7.30, 1.92],
        [7.55, 1.92], [7.38, 1.88], [7.17, 1.75], [7.19, 1.68],
        [6.91, 1.63], [6.00, 1.58], [7.42, 1.55], [7.06, 1.51],
        [6.94, 1.46], [7.13, 1.37], [6.98, 1.36], [6.65, 1.33],
        [6.82, 1.34], [7.32, 1.36], [7.52, 1.62], [7.24, 1.53],
        [7.04, 1.66], [6.84, 1.52],
    ])
    up_pts = np.vstack([key_xy, up_anchors])
    assert len(down_pts) == 15
    assert len(up_pts) == 71

    # --- Non-significant grey points (~3,600 points for exact visual density) ---
    ns_x_parts = []
    ns_y_parts = []

    # 1. Dense central V-bottom cone (sharp apex at (0, 0), tapering smoothly upward)
    n_cone = 1950
    yc = rng.beta(1.45, 1.85, n_cone) * 1.32
    spread = 0.06 + 0.92 * np.power(yc / 1.30, 1.05)
    xc = rng.normal(0.0, 1.0, n_cone) * spread * 0.68
    yc = np.maximum(yc, 0.19 * np.abs(xc) + rng.uniform(0.0, 0.06, n_cone))
    keep = (np.abs(xc) <= 1.85) & (yc <= 1.30)
    ns_x_parts.append(xc[keep])
    ns_y_parts.append(yc[keep])

    # 2. Inner-bottom tightly packed wedge (crisp solid grey heart near (0, 0.0..0.9))
    n_heart = 1050
    yh = rng.uniform(0.0, 0.98, n_heart)
    xh = rng.uniform(-1.0, 1.0, n_heart) * (0.03 + yh * 1.25)
    yh = np.maximum(yh, 0.21 * np.abs(xh))
    ns_x_parts.append(xh)
    ns_y_parts.append(yh)

    # 3. Dense central vertical shaft (x in [-0.18, 0.18], tapering naturally up to 2.25)
    n_shaft = 360
    ys = rng.beta(1.15, 2.25, n_shaft) * 2.40
    xs = rng.normal(0.0, 0.065 + 0.035 * (ys < 1.1), n_shaft)
    ns_x_parts.append(xs)
    ns_y_parts.append(ys)

    # 4. Smoothly decaying mid-height grey plume between x = -1.5 and +1.5 (no flat cutoff!)
    n_plume = 520
    yp = 0.85 + rng.beta(1.2, 3.2, n_plume) * 1.75
    t_p = np.clip((yp - 0.85) / 1.50, 0.0, 1.0)
    width_p = 1.46 * (1.0 - 0.62 * t_p)
    xp = rng.normal(0.0, 1.0, n_plume) * width_p * 0.52
    keep_p = np.abs(xp) < 1.48
    ns_x_parts.append(xp[keep_p])
    ns_y_parts.append(yp[keep_p])

    # 5. Tall grey spire & scattered high grey dots inside |x| < 1.5
    spire_pts = np.array([
        [0.01, 3.30], [0.03, 3.16], [-0.82, 3.09], [0.02, 2.98],
        [0.02, 2.90], [1.31, 2.86], [0.03, 2.84], [-0.94, 2.71],
        [-0.90, 2.57], [0.03, 2.47], [0.03, 2.45], [-0.52, 2.44],
        [-0.86, 2.39], [-0.08, 2.25], [-0.62, 2.24], [-1.25, 2.23],
        [-0.12, 2.18], [-0.70, 2.15], [0.04, 2.12], [-0.98, 2.09],
        [-0.64, 2.05], [-0.04, 2.01], [-0.60, 1.98], [-0.30, 1.94],
        [-0.78, 1.90], [-0.61, 1.87], [0.01, 1.85], [-0.88, 1.84],
        [-1.12, 1.83], [0.95, 1.82], [-0.46, 1.78], [0.85, 1.74],
        [-0.58, 1.70], [1.18, 1.66], [-1.32, 1.61], [0.68, 1.56],
        [-1.18, 1.51], [1.34, 1.48], [0.56, 1.43], [-0.94, 1.38],
        [1.14, 1.36], [1.38, 1.34], [-1.41, 1.34], [-0.82, 1.35],
    ])
    ns_x_parts.append(spire_pts[:, 0])
    ns_y_parts.append(spire_pts[:, 1])

    # 6. Sparse organic lower-flank spread around |x| in [1.3, 3.3], y in [0.40, 1.29]
    n_flank_l = 52
    xl = -(1.30 + rng.exponential(0.55, n_flank_l))
    yl = rng.uniform(0.45, 1.29, n_flank_l)
    keep_l = (np.abs(xl) <= 3.1) & (yl > 0.18 * np.abs(xl) + 0.16)
    ns_x_parts.append(xl[keep_l])
    ns_y_parts.append(yl[keep_l])

    n_flank_r = 64
    xr = 1.30 + rng.exponential(0.60, n_flank_r)
    yr = rng.uniform(0.42, 1.29, n_flank_r)
    keep_r = (xr <= 3.2) & (yr > 0.18 * np.abs(xr) + 0.12)
    ns_x_parts.append(xr[keep_r])
    ns_y_parts.append(yr[keep_r])

    # 7. Characteristic flat discrete P-value floor bands on both sides
    xl_band = np.concatenate([
        rng.uniform(-7.35, -5.85, 22),
        rng.uniform(-5.45, -4.65, 5),
    ])
    yl_band = 0.458 + 0.008 * (xl_band + 7.4) + rng.normal(0.0, 0.004, len(xl_band))
    ns_x_parts.append(xl_band)
    ns_y_parts.append(yl_band)

    xr_band = np.concatenate([
        rng.uniform(2.85, 5.48, 36),
        rng.uniform(4.78, 5.45, 18),
    ])
    yr_band = 0.432 + 0.011 * (xr_band - 2.85) + rng.normal(0.0, 0.004, len(xr_band))
    ns_x_parts.append(xr_band)
    ns_y_parts.append(yr_band)

    # 8. Sparse left outer tail (x in [-8.3, -4.9], y in [0.60, 1.05])
    left_tail = np.array([
        [-8.22, 0.80], [-8.02, 0.79], [-7.65, 0.69], [-7.58, 0.65],
        [-7.40, 0.64], [-7.35, 0.68], [-7.12, 0.79], [-7.05, 0.67],
        [-6.95, 0.69], [-6.00, 1.00], [-5.90, 0.80], [-5.88, 0.74],
        [-5.82, 0.67], [-5.12, 0.72], [-4.85, 0.64], [-3.20, 0.41],
        [-2.75, 0.36], [-2.55, 0.45], [-2.98, 0.62], [-2.82, 0.56],
        [-2.48, 0.76], [-2.22, 0.79], [-3.05, 0.88], [-2.85, 0.89],
        [-2.52, 1.11], [-2.35, 1.08], [-1.92, 1.12], [-1.75, 1.07],
        [-7.72, 0.72], [-7.48, 0.69], [-7.22, 0.80], [-7.18, 0.82],
    ])
    ns_x_parts.append(left_tail[:, 0])
    ns_y_parts.append(left_tail[:, 1])

    # 9. Rising right wing feeding into the far-right significant cluster
    n_rwing = 105
    xrw = rng.uniform(5.10, 7.05, n_rwing)
    yrw_base = 0.49 + 0.34 * (xrw - 5.10)
    yrw = np.clip(yrw_base + rng.normal(0.0, 0.14, n_rwing), 0.49, 1.295)
    # Keep shape narrow near x=7.0, wider around x=5.8-6.6
    keep_rw = (xrw < 6.85) | (yrw > 0.92)
    ns_x_parts.append(xrw[keep_rw])
    ns_y_parts.append(yrw[keep_rw])

    # Extra scattered points bridging inner right and right wing
    right_bridge = np.array([
        [4.12, 0.66], [4.25, 0.78], [4.42, 0.83], [4.55, 0.56],
        [4.68, 0.98], [4.85, 0.76], [4.92, 0.82], [4.95, 0.54],
        [5.05, 0.73], [5.15, 0.80], [5.22, 0.55], [5.38, 0.96],
        [3.42, 0.58], [3.55, 0.64], [3.70, 0.53], [3.85, 0.71],
        [4.75, 1.20], [5.48, 1.28], [5.68, 1.08], [5.95, 1.24],
    ])
    ns_x_parts.append(right_bridge[:, 0])
    ns_y_parts.append(right_bridge[:, 1])

    ns_x = np.concatenate(ns_x_parts)
    ns_y = np.concatenate(ns_y_parts)

    # Ensure strictly non-significant mask (either |x| <= 1.5 or y <= 1.301)
    valid_ns = (np.abs(ns_x) <= 1.5) | (ns_y <= 1.301)
    ns_x = ns_x[valid_ns]
    ns_y = np.clip(ns_y[valid_ns], 0.0, 3.35)

    return ns_x, ns_y, down_pts, up_pts, key_up


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_down, c_ns, c_up, c_up_label, c_line = _resolve_colors()
    ns_x, ns_y, down_pts, up_pts, key_up = _build_volcano_data()

    fig = plt.figure(figsize=(6.35, 6.18), facecolor="#FFFFFF")
    ax = fig.add_axes([0.185, 0.162, 0.665, 0.620])
    ax.set_facecolor("#FFFFFF")
    cx = 0.185 + 0.665 / 2.0  # exact horizontal center of axes = 0.5175

    # Threshold dashed lines behind significant points
    ax.axhline(1.301, color=c_line, linestyle=(0, (5.2, 2.8)), linewidth=1.6, zorder=1)
    ax.axvline(-1.5, color=c_line, linestyle=(0, (5.2, 2.8)), linewidth=1.6, zorder=1)
    ax.axvline(1.5, color=c_line, linestyle=(0, (5.2, 2.8)), linewidth=1.6, zorder=1)

    # Scatter layers
    ax.scatter(ns_x, ns_y, s=22, c=c_ns, edgecolors="none", alpha=0.95, zorder=2, rasterized=False)
    ax.scatter(down_pts[:, 0], down_pts[:, 1], s=34, c=c_down, edgecolors="none", alpha=0.96, zorder=3)
    ax.scatter(up_pts[:, 0], up_pts[:, 1], s=34, c=c_up, edgecolors="none", alpha=0.96, zorder=3)

    # Highlighted indicator points with crisp black ring + callout leader lines
    for x, y, label, (dx, dy), ha, va in key_up:
        ax.scatter([x], [y], s=40, c=c_up, edgecolors="#000000", linewidths=1.35, zorder=5)
        tx = x + dx
        ty = y + dy
        ax.plot([x, tx], [y, ty], color="#000000", linewidth=1.1, zorder=4, clip_on=False)
        pad_x = 0.08 if ha == "left" else -0.08
        ax.text(
            tx + pad_x, ty, label,
            fontsize=11.5, color="#111111", ha=ha, va=va,
            clip_on=False, zorder=6,
        )

    # Axes limits, ticks, spines
    ax.set_xlim(-8.5, 8.5)
    ax.set_ylim(-0.02, 3.42)
    ax.set_xticks([-8, -6, -4, -2, 0, 2, 4, 6, 8])
    ax.set_yticks([0, 1, 2, 3])
    ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=1.8, labelsize=13.5, pad=4, colors="#000000")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(2.0)
    ax.spines["bottom"].set_color("#000000")

    # Y-axis label
    ax.set_ylabel(r"$-\mathrm{Log}_{10}$ (校正 $P$ 值)", fontsize=16.5, labelpad=7, color="#000000")

    # Frameless top-left legend
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_down, markeredgecolor="none", markersize=9.5, label="降低"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_ns, markeredgecolor="none", markersize=9.5, label="无显著"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c_up, markeredgecolor="none", markersize=9.5, label="升高"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.005, 1.03),
        frameon=False,
        handletextpad=0.22,
        labelspacing=0.45,
        borderaxespad=0.1,
        fontsize=15.0,
    )

    # Bottom corner count annotations inside axes
    ax.text(-7.85, 0.09, f"降低: {len(down_pts)}", fontsize=13.5, color=c_down, ha="left", va="bottom", zorder=6)
    ax.text(7.90, 0.09, f"升高: {len(up_pts)}", fontsize=13.5, color=c_up, ha="right", va="bottom", zorder=6)

    # Custom bottom X-axis annotation row: 基准态  ←  Log2 变化量  →  异常态
    fig.text(cx, 0.056, r"$\mathrm{Log}_2$ 变化量", fontsize=15.5, color="#000000", ha="center", va="center")
    fig.text(0.258, 0.056, "基准态", fontsize=15.0, color=c_down, ha="center", va="center")
    fig.text(0.778, 0.056, "异常态", fontsize=15.0, color=c_up_label, ha="center", va="center")

    # Crisp vector arrows flanking center X label (mutation_scale renders clear arrowheads!)
    ax_arrow_l = dict(arrowstyle="->,head_width=0.32,head_length=0.40", lw=2.3, color="#000000", mutation_scale=17)
    fig.add_artist(matplotlib.patches.FancyArrowPatch((0.413, 0.056), (0.332, 0.056), transform=fig.transFigure, **ax_arrow_l))
    fig.add_artist(matplotlib.patches.FancyArrowPatch((0.623, 0.056), (0.704, 0.056), transform=fig.transFigure, **ax_arrow_l))

    # Panel letter & centered title
    fig.text(0.055, 0.892, "D", fontsize=30, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(cx, 0.840, r"异常工况 $\mathit{vs}$ 基准工况", fontsize=20.0, color="#000000", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
