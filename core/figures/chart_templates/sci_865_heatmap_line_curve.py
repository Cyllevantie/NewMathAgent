# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import ConnectionPatch, Rectangle
import numpy as np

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


def _resolve_theme():
    """Return colors and colormap respecting NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_line_colors = [
        "#1A1A1A",  # 主峰α
        "#8C3B7E",  # 谱线1
        "#3168A8",  # 谱线2
        "#659BD1",  # 谱线3
        "#A4C7E5",  # 谱线4
        "#0E9AA7",  # 共振峰
        "#1C5C4C",  # 特征A
        "#288652",  # 特征B
        "#56A64B",  # 谷值ε
        "#88B53E",  # 谷值δ
        "#D8B822",  # 谷值γ
        "#E39424",  # 特征C
        "#D95826",  # 谷值β
        "#B8332A",  # 特征D1 (unlabeled)
        "#A61C24",  # 特征D2
    ]

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        model_color = pal[0]
        err_color = pal[1]
        data_color = "#111111"
        scatter_color = pal[2]
        line_colors = [pal[i % len(pal)] for i in range(len(default_line_colors))]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = LinearSegmentedColormap.from_list("nma_recolor_cmap", pal)
    else:
        model_color = "#E61F1F"
        err_color = "#8CBCE2"
        data_color = "#111111"
        scatter_color = "#808080"
        line_colors = default_line_colors
        cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    return {
        "model": model_color,
        "err": err_color,
        "data": data_color,
        "scatter": scatter_color,
        "line_colors": line_colors,
        "cmap": cmap,
        "recolored": has_discrete or bool(cmap_env),
    }


def _build_spectrum_model(x: np.ndarray) -> np.ndarray:
    """Construct realistic synthetic 1D spectral energy curve with jump and sharp absorption dips."""
    model = np.zeros_like(x, dtype=float)
    mask = x >= 0.1216
    xm = x[mask]

    # Smooth UV-to-optical continuum power law with Balmer break near 0.370
    uv = 6.95 * (xm / 0.1216) ** (-1.03)
    opt = 2.98 * (xm / 0.382) ** (-1.22)
    # Blend smoothly across the break region [0.363, 0.377]
    w_break = 1.0 / (1.0 + np.exp(-(xm - 0.370) / 0.0038))
    # Slight dip just below 0.368 before rising across the Balmer break
    pre_dip = -0.14 * np.exp(-0.5 * ((xm - 0.360) / 0.011) ** 2)
    cont = (1.0 - w_break) * (uv + pre_dip) + w_break * opt

    # Keep the optical tail near ~1.55 at 0.63 matching reference
    tail_lift = 0.06 * (1.0 / (1.0 + np.exp(-(xm - 0.52) / 0.045)))
    cont = cont + tail_lift

    # Subtle UV fine-structure absorption ripples (0.122 - 0.185)
    uv_dips = [
        (0.1260, 0.55, 0.0012),
        (0.1296, 0.45, 0.0013),
        (0.1335, 0.60, 0.0014),
        (0.1398, 0.40, 0.0014),
        (0.1455, 0.25, 0.0016),
        (0.1528, 0.38, 0.0015),
        (0.1608, 0.22, 0.0016),
        (0.1672, 0.28, 0.0016),
        (0.1755, 0.18, 0.0018),
        (0.1838, 0.22, 0.0018),
        (0.1975, 0.16, 0.0020),
    ]
    for pos, amp, width in uv_dips:
        cont = cont - amp * np.exp(-0.5 * ((xm - pos) / width) ** 2)

    # Sharp Balmer-series-like absorption comb near 0.368 - 0.486 (oscillating ~2.1 - 2.95)
    opt_dips = [
        (0.3695, 0.28, 0.00075),
        (0.3718, 0.44, 0.00075),
        (0.3742, 0.56, 0.00075),
        (0.3766, 0.64, 0.00075),
        (0.3796, 0.68, 0.00085),
        (0.3835, 0.72, 0.00095),
        (0.3889, 0.74, 0.00100),
        (0.3970, 0.76, 0.00110),  # 谷值ε
        (0.4102, 0.78, 0.00120),  # 谷值δ
        (0.4341, 0.64, 0.00120),  # 谷值γ
        (0.4861, 0.58, 0.00130),  # 谷值β
    ]
    for pos, amp, width in opt_dips:
        cont = cont - amp * np.exp(-0.5 * ((xm - pos) / width) ** 2)

    model[mask] = np.clip(cont, 0.0, None)
    return model


def _build_2d_snr(x_grid: np.ndarray, y_grid: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Generate realistic 2D slit-position vs wavelength S/N heatmap with nod troughs and spikes."""
    ny = len(y_grid)
    nx = len(x_grid)

    # Base detector background noise with slight column striping (sky residual signature)
    col_bias = rng.normal(0.0, 0.28, size=(1, nx))
    sky_mask = 0.35 + 0.65 * np.clip((x_grid - 0.10) / 0.52, 0.0, 1.0)
    # Slightly positive outer baseline matching reference blue-slate background (#44407C / #336E8A)
    y_col = y_grid[:, None]
    outer_bg = 0.38 * (1.0 - np.exp(-0.5 * ((np.abs(y_col) - 0.72) / 0.30) ** 2))
    noise = 0.22 + outer_bg + rng.normal(0.0, 0.72, size=(ny, nx)) + col_bias * sky_mask[None, :]

    # Distinct dark purple nod-subtraction troughs flanking central trace
    x_on = 1.0 / (1.0 + np.exp(-(x_grid - 0.1216) / 0.0018))
    trough_pos = (
        np.exp(-0.5 * ((y_col - 0.44) / 0.11) ** 2)
        + np.exp(-0.5 * ((y_col + 0.44) / 0.11) ** 2)
        + 0.75 * np.exp(-0.5 * ((y_col + 1.16) / 0.22) ** 2)
    )

    # Central horizontal bright trace profile (slightly broader near onset 0.122 - 0.165)
    sigma_y = 0.115 + 0.048 * np.exp(-((x_grid - 0.145) / 0.055) ** 2)
    trace_y = np.exp(-0.5 * (y_col / sigma_y[None, :]) ** 2)

    # S/N amplitude decays gently with wavelength and becomes weaker/noisier at red end
    amp_x = (6.6 - 2.65 * np.clip((x_grid - 0.1216) / 0.51, 0.0, 1.0)) * x_on
    amp_x = amp_x - 0.65 * np.exp(-0.5 * ((x_grid - 0.35) / 0.03) ** 2) * x_on
    amp_x = amp_x * (1.0 + 0.15 * rng.normal(0.0, 1.0, size=nx))

    snr = noise + trace_y * amp_x[None, :] - 1.05 * trough_pos * (0.45 + 0.55 * x_on[None, :])

    # Add realistic sparse vertical hot-pixel / cosmic-ray bursts in outer slit regions
    n_spikes = 44
    for _ in range(n_spikes):
        ci = int(rng.integers(2, nx - 2))
        ri = int(rng.integers(0, ny))
        if abs(y_grid[ri]) < 0.32:
            continue
        height = int(rng.integers(1, 3))
        val = rng.uniform(3.4, 5.6)
        for dr in range(height):
            if 0 <= ri + dr < ny:
                snr[ri + dr, ci] = val - 0.45 * dr

    # Enhance faint positive specks near edges as seen in original
    extra_cols = rng.integers(0, nx, size=18)
    for ci in extra_cols:
        ri = int(rng.choice([0, 1, ny - 2, ny - 1]))
        snr[ri, ci] = rng.uniform(2.8, 5.0)

    return np.clip(snr, -1.15, 5.45)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    rng = np.random.default_rng(20250865)

    # Shared axis range and exact scale factor (top observed vs bottom rest)
    x_min, x_max = 0.073, 0.638
    scale_obs = 8.28  # 1 + z conversion factor

    # Generate high-resolution model curve + binned observed spectrum
    x_model = np.linspace(x_min, x_max, 1400)
    y_model_hi = _build_spectrum_model(x_model)

    n_spec = 460
    x_spec = np.linspace(x_min, x_max, n_spec)
    y_model = _build_spectrum_model(x_spec)

    # Uncertainties vary smoothly across spectrum (higher at blue end < 0.121 and red end > 0.50)
    sigma = np.empty_like(x_spec)
    pre_mask = x_spec < 0.1216
    sigma[pre_mask] = rng.uniform(0.50, 0.90, size=pre_mask.sum())
    post_x = x_spec[~pre_mask]
    base_sig = (
        0.38
        + 0.12 * np.exp(-((post_x - 0.15) / 0.05) ** 2)
        + 0.42 * np.clip((post_x - 0.42) / 0.22, 0.0, 1.0) ** 1.35
    )
    sigma[~pre_mask] = base_sig * rng.uniform(0.75, 1.25, size=post_x.size)

    # Residuals chi ~ N(0, 1) with a couple of natural slight excursions
    chi = rng.normal(0.0, 1.02, size=n_spec)
    # Mild smooth emission/bump structure around 0.14-0.155 matching visual fluctuations
    bump = 0.9 * np.exp(-0.5 * ((x_spec - 0.148) / 0.008) ** 2) - 0.4 * np.exp(-0.5 * ((x_spec - 0.130) / 0.006) ** 2)
    chi = np.clip(chi + bump * 0.55, -3.7, 3.7)
    y_data = y_model + chi * sigma

    # Slightly exaggerate noise dips on far left blue end (<0.11) like the reference
    far_blue = x_spec < 0.108
    y_data[far_blue] = y_data[far_blue] - 0.35

    # Generate 2D S/N heatmap
    nx_2d, ny_2d = 240, 20
    x_2d = np.linspace(x_min, x_max, nx_2d)
    y_2d = np.linspace(-1.32, 1.44, ny_2d)
    snr_2d = _build_2d_snr(x_2d, y_2d, rng)

    # Feature line table: (rest_x, label, label_x_offset, label_y, side, color_idx)
    features = [
        (0.1216, "主峰α",  0.0000,  7.72, "top", 0),
        (0.1549, "谱线1",  0.0000,  3.12, "bot", 1),
        (0.1640, "谱线2",  0.0000,  1.88, "bot", 2),
        (0.1666, "谱线3",  0.0068,  0.42, "bot", 3),
        (0.1909, "谱线4",  0.0000,  7.38, "top", 4),
        (0.2799, "共振峰", 0.0000,  5.35, "top", 5),
        (0.3727, "特征A",  0.0000,  0.05, "bot", 6),
        (0.3869, "特征B",  0.0000, -1.25, "bot", 7),
        (0.3970, "谷值ε",  0.0000,  0.08, "bot", 8),
        (0.4102, "谷值δ",  0.0000, -1.28, "bot", 9),
        (0.4341, "谷值γ",  0.0000, -0.58, "bot", 10),
        (0.4686, "特征C",  0.0000, -1.08, "bot", 11),
        (0.4861, "谷值β",  0.0000, -0.45, "bot", 12),
        (0.4959, "",       0.0000,  0.00, "none", 13),
        (0.5007, "特征D",  0.0000, -1.25, "bot", 14),
    ]

    # Exact square figure matching 1383x1379 (AR = 1.003)
    fig = plt.figure(figsize=(7.60, 7.58), facecolor="#FFFFFF")

    # Explicit panel geometry matching original proportions identically
    left = 0.085
    width = 0.840
    bot_h = 0.149
    mid_h = 0.445
    top_h = 0.298
    y_bot = 0.058
    y_mid = y_bot + bot_h
    y_top = y_mid + mid_h

    ax_top = fig.add_axes([left, y_top, width, top_h])
    ax_mid = fig.add_axes([left, y_mid, width, mid_h])
    ax_bot = fig.add_axes([left, y_bot, width, bot_h])
    ax_cb = fig.add_axes([left + width, y_top, 0.025, top_h])

    # ---- Panel 1: Top 2D S/N Heatmap ----
    im = ax_top.imshow(
        snr_2d,
        origin="lower",
        aspect="auto",
        extent=[x_min, x_max, -1.35, 1.48],
        cmap=theme["cmap"],
        vmin=-1.15,
        vmax=5.35,
        interpolation="nearest",
    )

    # White vertical dashed guides broken across the central horizontal trace
    for fx, _lbl, _dx, _ly, _side, _ci in features:
        ax_top.plot([fx, fx], [0.46, 1.48], color="#FFFFFF", ls="--", lw=0.82, alpha=0.92, zorder=3)
        ax_top.plot([fx, fx], [-1.35, -0.46], color="#FFFFFF", ls="--", lw=0.82, alpha=0.92, zorder=3)

    ax_top.set_xlim(x_min, x_max)
    ax_top.set_ylim(-1.35, 1.48)
    ax_top.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_top.set_yticklabels(["-1.0", "-0.5", "0", "0.5", "1.0"], fontsize=10.5)
    ax_top.set_ylabel("狭缝位置 (角秒)", fontsize=11.5, labelpad=4)
    ax_top.tick_params(axis="x", bottom=False, labelbottom=False)
    ax_top.tick_params(axis="y", direction="in", left=True, right=False, width=0.8, length=3.2)

    # Top x-axis showing scaled observed wavelength
    obs_ticks = np.array([1, 2, 3, 4, 5], dtype=float)
    ax_top_x = ax_top.twiny()
    ax_top_x.set_xlim(x_min * scale_obs, x_max * scale_obs)
    ax_top_x.set_xticks(obs_ticks)
    ax_top_x.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=10.5)
    ax_top_x.set_xlabel(r"观测波长 $\lambda$ ($\mu$m)", fontsize=11.5, labelpad=5)
    ax_top_x.tick_params(axis="x", direction="in", top=True, width=0.8, length=3.2, pad=3)

    for sp in ax_top.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")
    for sp in ax_top_x.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")

    # Colorbar flush against right edge of top heatmap
    cb = fig.colorbar(im, cax=ax_cb)
    cb.set_ticks([0, 1, 2, 3, 4, 5])
    cb.ax.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=10.5)
    cb.set_label("信噪比 S/N", fontsize=11.0, labelpad=4)
    cb.ax.tick_params(direction="in", width=0.75, length=2.8, pad=3)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#1A1A1A")

    # ---- Panel 2: Middle 1D Spectrum + Error Band + Model + Inset ----
    ax_mid.axhline(0.0, color="#808080", ls="--", lw=0.88, zorder=1)

    # Shaded uncertainty band behind data line
    ax_mid.fill_between(
        x_spec,
        y_data - sigma,
        y_data + sigma,
        step="mid",
        color=theme["err"],
        alpha=0.88,
        linewidth=0.0,
        zorder=2,
    )

    # Colored vertical feature dashed lines
    for fx, _lbl, _dx, _ly, _side, ci in features:
        lc = theme["line_colors"][ci]
        ax_mid.axvline(fx, color=lc, ls="--", lw=0.88, alpha=0.92, zorder=2.4)

    # Observed spectrum (stepped black curve) and smooth fitted model (red curve)
    ax_mid.step(x_spec, y_data, where="mid", color=theme["data"], lw=0.88, zorder=3.5)
    ax_mid.step(x_model, y_model_hi, where="mid", color=theme["model"], lw=1.18, zorder=4.2)

    # Rotated vertical feature labels with crisp white break behind each label
    for fx, lbl, dx, ly, side, ci in features:
        if not lbl:
            continue
        ax_mid.text(
            fx + dx,
            ly,
            lbl,
            rotation=90,
            ha="center",
            va="center",
            fontsize=8.8,
            color="#111111",
            zorder=5.5,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.75, alpha=0.95),
        )

    # Inset zoom region specification
    zx0, zx1 = 0.360, 0.505
    zy0, zy1 = 0.95, 3.88
    rect = Rectangle(
        (zx0, zy0),
        zx1 - zx0,
        zy1 - zy0,
        fill=False,
        edgecolor="#555555",
        linewidth=0.82,
        zorder=6.0,
    )
    ax_mid.add_patch(rect)

    # Inset axes positioned in upper right of Panel 2
    ax_ins = ax_mid.inset_axes([0.490, 0.588, 0.486, 0.365], zorder=7.0)
    ax_ins.set_facecolor("#FFFFFF")
    ax_ins.fill_between(
        x_spec,
        y_data - sigma,
        y_data + sigma,
        step="mid",
        color=theme["err"],
        alpha=0.90,
        linewidth=0.0,
        zorder=2,
    )
    for fx, _lbl, _dx, _ly, _side, ci in features:
        if zx0 <= fx <= zx1:
            ax_ins.axvline(fx, color=theme["line_colors"][ci], ls="--", lw=0.88, alpha=0.95, zorder=2.4)
    ax_ins.step(x_spec, y_data, where="mid", color=theme["data"], lw=0.88, zorder=3.5)
    ax_ins.step(x_model, y_model_hi, where="mid", color=theme["model"], lw=1.20, zorder=4.2)
    ax_ins.set_xlim(zx0, zx1)
    ax_ins.set_ylim(zy0, zy1)
    ax_ins.set_xticks([])
    ax_ins.set_yticks([])
    for sp in ax_ins.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#333333")

    # Crisp connector lines linking zoom rectangle to inset bottom corners
    con_l = ConnectionPatch(
        xyA=(zx0, zy1), coordsA=ax_mid.transData,
        xyB=(0.0, 0.0), coordsB=ax_ins.transAxes,
        color="#555555", lw=0.72, zorder=6.2,
    )
    con_r = ConnectionPatch(
        xyA=(zx1, zy0), coordsA=ax_mid.transData,
        xyB=(1.0, 0.0), coordsB=ax_ins.transAxes,
        color="#555555", lw=0.72, zorder=6.2,
    )
    ax_mid.add_artist(con_l)
    ax_mid.add_artist(con_r)

    ax_mid.set_xlim(x_min, x_max)
    ax_mid.set_ylim(-2.2, 8.65)
    ax_mid.set_yticks([-2, 0, 2, 4, 6, 8])
    ax_mid.set_yticklabels(["-2", "0", "2", "4", "6", "8"], fontsize=10.5)
    ax_mid.set_ylabel(r"加权通量 $\lambda F_\lambda$ ($\times 10^{-17}$ 相对单位)", fontsize=11.3, labelpad=6)
    ax_mid.tick_params(axis="x", bottom=False, labelbottom=False)
    ax_mid.tick_params(axis="y", direction="in", left=True, right=True, width=0.8, length=3.2)
    for sp in ax_mid.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")

    # ---- Panel 3: Bottom Residual Scatter (chi) ----
    ax_bot.axhline(0.0, color="#808080", ls="--", lw=0.88, zorder=1)
    ax_bot.scatter(
        x_spec,
        chi,
        s=4.0,
        color="#747474" if not theme["recolored"] else theme["scatter"],
        alpha=0.88,
        edgecolors="none",
        linewidths=0.0,
        zorder=2.5,
    )
    ax_bot.set_xlim(x_min, x_max)
    ax_bot.set_ylim(-3.95, 3.95)
    ax_bot.set_yticks([-2.5, 0.0, 2.5])
    ax_bot.set_yticklabels(["-2.5", "0", "2.5"], fontsize=10.5)
    ax_bot.set_xticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax_bot.set_xticklabels(["0.1", "0.2", "0.3", "0.4", "0.5", "0.6"], fontsize=10.5)
    ax_bot.set_ylabel(r"$\chi$", fontsize=12.0, labelpad=6)
    ax_bot.set_xlabel(r"参考波长 $\lambda$ ($\mu$m)", fontsize=11.5, labelpad=4)
    ax_bot.tick_params(axis="both", direction="in", top=False, right=True, width=0.8, length=3.2, pad=4)
    for sp in ax_bot.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")

    # Invisible corner anchors to guarantee exact AR=1.003 even under bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, alpha=0.0)
    fig.text(0.998, 0.998, " ", fontsize=1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
