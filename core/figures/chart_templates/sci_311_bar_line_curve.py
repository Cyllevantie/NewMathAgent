import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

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
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#E64B35", "#4DBBD5", "#00A087"]
        c_clim, c_topo, c_hydro = pal[0], pal[2], pal[1]
        c_topo_leg, c_hydro_leg = c_topo, c_hydro
    elif os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        c_clim = cmap(0.15)
        c_topo = cmap(0.55)
        c_hydro = cmap(0.85)
        c_topo_leg, c_hydro_leg = c_topo, c_hydro
    else:
        c_clim = "#FBB4AE"
        c_topo = "#CCEBC5"
        c_hydro = "#B3CDE3"
        c_topo_leg = "#B2DF8A"
        c_hydro_leg = "#1F78B4"
    return {
        "clim": c_clim,
        "topo": c_topo,
        "hydro": c_hydro,
        "clim_leg": c_clim,
        "topo_leg": c_topo_leg,
        "hydro_leg": c_hydro_leg,
        "pdp": "#000000",
    }


def _gen_ice_curves(rng, x, pdp_base, *, spread_fn, outlier_count=10,
                    outlier_low=0.2, jitter_scale=0.02, n_curves=280,
                    bump_fn=None, clip_min=0.08, clip_max=2.45):
    """Synthesize realistic centered/heterogeneous ICE curves whose mean matches pdp_base."""
    n_x = len(x)
    half_s = spread_fn(x)
    # Stratified baseline offsets create dense continuous overlapping bands like XGBoost ICE plots
    main_n = n_curves - outlier_count
    # Uniform + mild Gaussian concentrates density smoothly across the entire band (no hollow center!)
    q = np.linspace(-0.98, 0.98, main_n)
    z_base = 0.62 * q + 0.38 * np.clip(rng.normal(0.0, 0.58, size=main_n), -1.0, 1.0)
    rng.shuffle(z_base)

    # Small random step/drift variations per curve
    curves = np.empty((n_curves, n_x), dtype=float)
    for i in range(main_n):
        slope_tilt = rng.normal(0.0, 0.07) * np.linspace(-1.0, 1.0, n_x)
        local_w = rng.normal(0.0, jitter_scale, size=n_x)
        kernel = np.array([0.2, 0.6, 0.2])
        local_w = np.convolve(local_w, kernel, mode="same")
        extra = bump_fn(x, z_base[i], rng) if bump_fn is not None else 0.0
        # Slight upward skew in the middle-upper region matching real ICE bundles
        curves[i] = pdp_base + z_base[i] * half_s + slope_tilt + local_w + extra

    # Low outlier curves visible underneath main band in every panel
    for k in range(outlier_count):
        low_off = rng.uniform(outlier_low, 1.05)
        dip = rng.normal(0.0, 0.04, size=n_x)
        dip = np.convolve(dip, np.array([0.25, 0.5, 0.25]), mode="same")
        frac = 0.32 + 0.52 * (k / max(outlier_count - 1, 1))
        curve = (pdp_base - half_s * 1.10) * frac
        curve = np.minimum(curve, pdp_base - low_off) + dip
        curves[main_n + k] = curve

    curves = np.clip(curves, clip_min, clip_max)
    # Recenter slightly so thick black PDP is truly the sample mean
    pdp = np.mean(curves, axis=0)
    shift = pdp_base - pdp
    curves = np.clip(curves + shift, clip_min, clip_max)
    pdp = np.mean(curves, axis=0)
    return curves, pdp


def _draw_rug(ax, rug_x, y_top=0.115):
    ax.vlines(rug_x, 0.0, y_top, color="#000000", linewidth=0.55, alpha=0.88, zorder=4)


def _style_ice_ax(ax, xlim, xticks, xticklabels, xlabel):
    ax.set_xlim(xlim)
    ax.set_ylim(0.0, 2.5)
    ax.set_xticks(xticks)
    if xticklabels is not None:
        ax.set_xticklabels(xticklabels, fontsize=8.8)
    else:
        ax.tick_params(axis="x", labelsize=8.8)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0", "2.5"], fontsize=8.8)
    ax.set_xlabel(xlabel, fontsize=9.8, labelpad=6)
    ax.set_ylabel("事件发生频率\n(次·年$^{-1}$)", fontsize=9.5, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="both", length=3.8, width=0.8, pad=3.5, direction="out")


def _sample_rug(rng, x_min, x_max, n_main, clusters=None):
    pts = [rng.uniform(x_min, x_max, size=n_main)]
    if clusters:
        for lo, hi, cnt in clusters:
            pts.append(rng.uniform(lo, hi, size=cnt))
    return np.concatenate(pts)


def main():
    rng = np.random.default_rng(31102)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(10.45, 7.75), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a (top): Stacked Gain Percentage Bar
    # ------------------------------------------------------------------
    ax_top = fig.add_axes([0.095, 0.930, 0.340, 0.055])
    pct_vals = [59.2, 22.4, 18.3]
    pct_cols = [colors["clim"], colors["topo"], colors["hydro"]]
    left = 0.0
    for val, col in zip(pct_vals, pct_cols):
        ax_top.barh([0.0], [val], left=left, height=0.92, color=col, edgecolor="none")
        ax_top.text(
            left + val / 2.0,
            0.0,
            f"{val:.1f}%",
            ha="center",
            va="center",
            fontsize=8.8,
            color="#111111",
        )
        left += val
    ax_top.set_xlim(0.0, 100.0)
    ax_top.set_ylim(-0.46, 0.46)
    ax_top.set_xticks([0, 100])
    ax_top.set_xticklabels(["0", "100"], fontsize=8.8)
    ax_top.set_yticks([])
    ax_top.set_xlabel("增益占比 (%)", fontsize=10.2, labelpad=3)
    for sp in ("top", "right", "left", "bottom"):
        ax_top.spines[sp].set_visible(False)
    ax_top.tick_params(axis="x", length=0, pad=5)

    # ------------------------------------------------------------------
    # Panel a (main): Horizontal Feature Gain Bar Chart
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.095, 0.072, 0.340, 0.774])
    features = [
        ("最低气温", 0.237, "clim"),
        ("流域面积", 0.150, "topo"),
        ("径流量", 0.149, "hydro"),
        ("水温", 0.098, "clim"),
        ("实际蒸散", 0.076, "clim"),
        ("海拔高度", 0.074, "topo"),
        ("最高气温", 0.056, "clim"),
        ("干旱指数", 0.042, "clim"),
        ("降水量", 0.041, "clim"),
        ("土壤蓄水", 0.034, "hydro"),
        ("平均气温", 0.023, "clim"),
        ("湿润指数", 0.018, "clim"),
    ]
    labels_a = [f[0] for f in features][::-1]
    vals_a = [f[1] for f in features][::-1]
    cols_a = [colors[f[2]] for f in features][::-1]
    y_pos = np.arange(len(features))

    ax_a.barh(y_pos, vals_a, height=0.76, color=cols_a, edgecolor="none")
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(labels_a, fontsize=9.8, color="#111111")
    ax_a.set_xlim(0.0, 0.262)
    ax_a.set_ylim(-0.78, len(features) - 0.15)
    ax_a.set_xticks([0.0, 0.1, 0.2])
    ax_a.set_xticklabels(["0", "0.1", "0.2"], fontsize=8.8)
    ax_a.set_xlabel("增益", fontsize=10.5, labelpad=7)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.tick_params(axis="both", length=4.0, width=0.85, pad=4)

    leg_a_handles = [
        Patch(facecolor=colors["clim"], edgecolor="none", label="气候因子"),
        Patch(facecolor=colors["topo"], edgecolor="none", label="地形因子"),
        Patch(facecolor=colors["hydro"], edgecolor="none", label="水文因子"),
    ]
    ax_a.legend(
        handles=leg_a_handles,
        loc="lower center",
        bbox_to_anchor=(0.56, 0.22),
        frameon=False,
        fontsize=9.4,
        handlelength=1.3,
        handleheight=1.25,
        labelspacing=0.95,
        handletextpad=0.65,
    )

    # Panel label 'a' aligned cleanly near top of horizontal bar plot gap
    fig.text(0.018, 0.888, "a", fontsize=14, fontweight="bold", ha="left", va="bottom")

    # ------------------------------------------------------------------
    # Global top-right legend for panels b–g (2x2 layout)
    # ------------------------------------------------------------------
    leg_ice_handles = [
        Line2D([0], [0], color=colors["pdp"], lw=2.8, label="PDP 均值"),
        Line2D([0], [0], color=colors["clim_leg"], lw=2.4, label="气候类个体曲线"),
        Line2D([0], [0], color=colors["topo_leg"], lw=2.4, label="地形类个体曲线"),
        Line2D([0], [0], color=colors["hydro_leg"], lw=2.4, label="水文类个体曲线"),
    ]
    fig.legend(
        handles=leg_ice_handles,
        loc="center",
        bbox_to_anchor=(0.752, 0.955),
        ncol=2,
        frameon=False,
        fontsize=9.3,
        handlelength=1.45,
        columnspacing=1.8,
        labelspacing=0.85,
        handletextpad=0.55,
    )

    # ------------------------------------------------------------------
    # Panel axes positions (3 rows x 2 cols)
    # ------------------------------------------------------------------
    col_x = [0.550, 0.814]
    row_y = [0.692, 0.382, 0.072]
    ax_w, ax_h = 0.172, 0.212

    # ------------------------------------------------------------------
    # Panel b: 最低气温 (AT_min, Climatic)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([col_x[0], row_y[0], ax_w, ax_h])
    x_b = np.linspace(-7.0, 18.0, 48)
    pdp_b_base = np.interp(
        x_b,
        [-7, -5, -4, -2.5, -1, 1, 3, 5.5, 7, 10, 14, 16.5, 18],
        [1.51, 1.49, 1.56, 1.55, 1.62, 1.75, 1.85, 1.86, 1.79, 1.79, 1.78, 1.78, 1.83],
    )
    spread_b = np.interp(x_b, [-7, -2, 3, 18], [0.40, 0.48, 0.56, 0.56])
    curves_b, pdp_b = _gen_ice_curves(
        rng, x_b, pdp_b_base, spread_fn=lambda t: spread_b,
        outlier_count=12, outlier_low=0.55, jitter_scale=0.018, n_curves=300,
    )
    for row in curves_b:
        ax_b.plot(x_b, row, color=colors["clim"], lw=0.65, alpha=0.82, zorder=2)
    ax_b.plot(x_b, pdp_b, color=colors["pdp"], lw=2.3, zorder=5)
    rug_b = _sample_rug(rng, -6.8, 17.8, 110, [(-6.5, 1.5, 55), (2.0, 11.0, 45), (12.0, 17.5, 25)])
    _draw_rug(ax_b, rug_b)
    _style_ice_ax(ax_b, (-8.3, 19.3), [0, 10], ["0", "10"], "最低气温 (°C)")
    fig.text(col_x[0] - 0.068, row_y[0] + ax_h - 0.008, "b", fontsize=14, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel c: 流域面积 (Area, Topographic)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([col_x[1], row_y[0], ax_w, ax_h])
    x_c = np.linspace(0.0, 4.85, 42)
    pdp_c_base = np.interp(
        x_c,
        [0.0, 0.35, 0.65, 1.4, 2.1, 2.9, 3.8, 4.85],
        [1.52, 1.71, 1.85, 1.90, 1.94, 1.93, 1.87, 1.82],
    )
    spread_c = np.interp(x_c, [0.0, 0.7, 2.1, 4.85], [0.46, 0.56, 0.58, 0.54])
    curves_c, pdp_c = _gen_ice_curves(
        rng, x_c, pdp_c_base, spread_fn=lambda t: spread_c,
        outlier_count=12, outlier_low=0.58, jitter_scale=0.014, n_curves=280,
    )
    for row in curves_c:
        ax_c.plot(x_c, row, color=colors["topo"], lw=0.65, alpha=0.82, zorder=2)
    ax_c.plot(x_c, pdp_c, color=colors["pdp"], lw=2.3, zorder=5)
    rug_c = _sample_rug(rng, 0.01, 4.82, 55, [(0.01, 0.85, 160), (0.85, 2.1, 35)])
    _draw_rug(ax_c, rug_c)
    _style_ice_ax(
        ax_c,
        (-0.08, 5.05),
        [0, 1, 2, 3, 4, 5],
        ["0", "1", "2", "3", "4", "5"],
        r"流域面积 ($\times 10^{4}\ \mathrm{km}^{2}$)",
    )
    fig.text(col_x[1] - 0.068, row_y[0] + ax_h - 0.008, "c", fontsize=14, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel d: 径流量 (Runoff, Hydrologic)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([col_x[0], row_y[1], ax_w, ax_h])
    x_d = np.linspace(0.0, 1410.0, 56)
    pdp_d_base = np.interp(
        x_d,
        [0, 100, 250, 420, 620, 820, 1020, 1140, 1235, 1310, 1410],
        [1.56, 1.67, 1.79, 1.84, 1.84, 1.83, 1.80, 1.75, 1.49, 1.58, 1.59],
    )
    spread_d = np.interp(x_d, [0, 350, 900, 1235, 1410], [0.44, 0.56, 0.53, 0.58, 0.58])
    curves_d, pdp_d = _gen_ice_curves(
        rng, x_d, pdp_d_base, spread_fn=lambda t: spread_d,
        outlier_count=12, outlier_low=0.55, jitter_scale=0.016, n_curves=280,
    )
    for row in curves_d:
        ax_d.plot(x_d, row, color=colors["hydro"], lw=0.65, alpha=0.82, zorder=2)
    ax_d.plot(x_d, pdp_d, color=colors["pdp"], lw=2.3, zorder=5)
    rug_d = _sample_rug(rng, 5, 1400, 45, [(5, 920, 185), (920, 1150, 20)])
    _draw_rug(ax_d, rug_d)
    _style_ice_ax(
        ax_d,
        (-15, 1440),
        [0, 500, 1000],
        ["0", "500", "1,000"],
        "径流量 (mm)",
    )
    fig.text(col_x[0] - 0.068, row_y[1] + ax_h - 0.008, "d", fontsize=14, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel e: 水温 (WT, Climatic)
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([col_x[1], row_y[1], ax_w, ax_h])
    x_e = np.linspace(2.0, 25.0, 48)
    pdp_e_base = np.interp(
        x_e,
        [2, 4.5, 6.5, 8.5, 10.5, 12.5, 15, 18.5, 21, 25],
        [1.42, 1.44, 1.56, 1.61, 1.61, 1.75, 1.81, 1.82, 1.77, 1.77],
    )
    spread_e = np.interp(x_e, [2, 6, 12, 18, 25], [0.58, 0.59, 0.58, 0.55, 0.55])
    # A few lower pink curves stay lower at cool WT then ramp up smoothly across 7-13 C
    def _wt_bump(x_arr, zb, _rng):
        if zb < -0.72:
            x0 = _rng.uniform(7.5, 13.0)
            w = _rng.uniform(0.9, 2.2)
            ramp = 1.0 / (1.0 + np.exp(-(x_arr - x0) / w))
            amp = _rng.uniform(0.32, 0.60)
            return -amp * (1.0 - ramp) + 0.06 * ramp
        return 0.0

    curves_e, pdp_e = _gen_ice_curves(
        rng, x_e, pdp_e_base, spread_fn=lambda t: spread_e,
        outlier_count=10, outlier_low=0.58, jitter_scale=0.014, n_curves=300,
        bump_fn=_wt_bump,
    )
    for row in curves_e:
        ax_e.plot(x_e, row, color=colors["clim"], lw=0.65, alpha=0.82, zorder=2)
    ax_e.plot(x_e, pdp_e, color=colors["pdp"], lw=2.3, zorder=5)
    rug_e = _sample_rug(rng, 2.2, 24.8, 120, [(3.5, 18.5, 95), (18.5, 24.8, 45)])
    _draw_rug(ax_e, rug_e)
    _style_ice_ax(ax_e, (0.8, 26.2), [5, 10, 15, 20, 25], ["5", "10", "15", "20", "25"], "水温 (°C)")
    fig.text(col_x[1] - 0.068, row_y[1] + ax_h - 0.008, "e", fontsize=14, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel f: 实际蒸散 (AET, Climatic)
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([col_x[0], row_y[2], ax_w, ax_h])
    x_f = np.linspace(145.0, 1180.0, 48)
    pdp_f_base = np.interp(
        x_f,
        [145, 210, 265, 320, 430, 520, 620, 740, 860, 1010, 1100, 1180],
        [1.73, 1.72, 1.67, 1.76, 1.72, 1.74, 1.78, 1.77, 1.76, 1.71, 1.77, 1.78],
    )
    spread_f = np.interp(x_f, [145, 600, 1180], [0.54, 0.56, 0.54])
    curves_f, pdp_f = _gen_ice_curves(
        rng, x_f, pdp_f_base, spread_fn=lambda t: spread_f,
        outlier_count=12, outlier_low=0.58, jitter_scale=0.017, n_curves=300,
    )
    for row in curves_f:
        ax_f.plot(x_f, row, color=colors["clim"], lw=0.65, alpha=0.82, zorder=2)
    ax_f.plot(x_f, pdp_f, color=colors["pdp"], lw=2.3, zorder=5)
    rug_f = _sample_rug(rng, 180, 1140, 140, [(260, 1020, 110)])
    _draw_rug(ax_f, rug_f)
    _style_ice_ax(ax_f, (95, 1230), [300, 600, 900], ["300", "600", "900"], "实际蒸散 (mm)")
    fig.text(col_x[0] - 0.068, row_y[2] + ax_h - 0.008, "f", fontsize=14, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel g: 海拔高度 (Elev, Topographic)
    # ------------------------------------------------------------------
    ax_g = fig.add_axes([col_x[1], row_y[2], ax_w, ax_h])
    x_g = np.linspace(0.0, 3500.0, 48)
    pdp_g_base = np.interp(
        x_g,
        [0, 220, 420, 800, 1300, 1850, 2080, 2420, 2850, 3150, 3500],
        [1.76, 1.77, 1.73, 1.76, 1.78, 1.79, 1.85, 1.84, 1.77, 1.72, 1.72],
    )
    spread_g = np.interp(x_g, [0, 1800, 2200, 3500], [0.57, 0.56, 0.58, 0.56])
    curves_g, pdp_g = _gen_ice_curves(
        rng, x_g, pdp_g_base, spread_fn=lambda t: spread_g,
        outlier_count=10, outlier_low=0.58, jitter_scale=0.015, n_curves=280,
    )
    for row in curves_g:
        ax_g.plot(x_g, row, color=colors["topo"], lw=0.65, alpha=0.82, zorder=2)
    ax_g.plot(x_g, pdp_g, color=colors["pdp"], lw=2.3, zorder=5)
    rug_g = _sample_rug(rng, 10, 3490, 140, [(50, 2800, 110)])
    _draw_rug(ax_g, rug_g)
    _style_ice_ax(
        ax_g,
        (-190, 3680),
        [0, 1000, 2000, 3000],
        ["0", "1,000", "2,000", "3,000"],
        "海拔高度 (m)",
    )
    fig.text(col_x[1] - 0.068, row_y[2] + ax_h - 0.008, "g", fontsize=14, fontweight="bold")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
