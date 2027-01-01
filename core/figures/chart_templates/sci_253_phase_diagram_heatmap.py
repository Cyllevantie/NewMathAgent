import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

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
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal = pal + pal
        c_blue = pal[0]
        c_gray = pal[1]
        c_dark = pal[2]
        c_accent = pal[3]
        c_fit = pal[2]
        c_dash = pal[1]
    else:
        c_blue = "#336CA0"
        c_gray = "#9B9B9B"
        c_dark = "#181818"
        c_accent = "#5A5A5A"
        c_fit = "#6E6E6E"
        c_dash = "#7A7A7A"

    if cmap_env:
        cmap_div = plt.get_cmap(cmap_env)
        cmap_bw = plt.get_cmap(cmap_env)
    else:
        cmap_div = LinearSegmentedColormap.from_list(
            "natphys_div",
            [
                (0.00, "#C34339"),
                (0.25, "#E09C96"),
                (0.50, "#EFF0F2"),
                (0.75, "#9FBCCF"),
                (1.00, "#2B7491"),
            ],
        )
        cmap_bw = LinearSegmentedColormap.from_list(
            "natphys_bw",
            [
                (0.00, "#FFFFFF"),
                (0.50, "#8E8E90"),
                (1.00, "#0A0A0A"),
            ],
        )

    return {
        "has_pal": has_pal,
        "c_blue": c_blue,
        "c_blue_fill": "#86B0D2" if not has_pal else c_blue,
        "c_blue_err": "#C2D5E6" if not has_pal else c_blue,
        "c_blue_line": "#8BB0D2" if not has_pal else c_blue,
        "c_gray": c_gray,
        "c_gray_fill": "#AFAFAF" if not has_pal else c_gray,
        "c_gray_err": "#D4D4D4" if not has_pal else c_gray,
        "c_gray_line": "#9A9A9A" if not has_pal else c_gray,
        "c_dark": c_dark,
        "c_dark_fill": "#4F4F4F" if not has_pal else c_dark,
        "c_dark_err": "#BDBDBD" if not has_pal else c_dark,
        "c_dark_line": "#5A5A5A" if not has_pal else c_dark,
        "c_accent": c_accent,
        "c_fit": c_fit,
        "c_dash": c_dash,
        "cmap_div": cmap_div,
        "cmap_bw": cmap_bw,
    }


def _omega_eff(h):
    return 0.965 + 0.195 * (h ** 2)


def _model_nm2(t, h):
    om = _omega_eff(h)
    amp = 0.305 / (1.0 + 0.36 * (h ** 2))
    damp = 0.24 + 0.16 * np.abs(h)
    base = 0.455 - 0.068 * np.abs(h) - 0.008 * t
    return base - amp * np.exp(-damp * t) * np.cos(2.0 * np.pi * om * t)


def _model_nm1(t, h):
    om = _omega_eff(h)
    amp = 0.225 / (1.0 + 0.28 * (h ** 2))
    damp = 0.20 + 0.12 * np.abs(h)
    base = 0.505 + 0.032 * np.abs(h)
    return base + amp * np.exp(-damp * t) * np.cos(2.0 * np.pi * om * t)


def _model_sl(t, h):
    om = _omega_eff(h)
    amp = 0.46 / (1.0 + 0.24 * (h ** 2))
    damp = 0.30 + 0.14 * np.abs(h)
    base = 0.06 - 0.045 * (h ** 2) / (1.0 + 0.4 * (h ** 2))
    # Slight temporal skew so peak sits near Jt/pi = 0.42
    phase = 0.32
    return base - amp * np.exp(-damp * t) * np.cos(2.0 * np.pi * om * t + phase)


def build_figure():
    rng = np.random.default_rng(202503)
    pal = _resolve_colors()

    # Exact aspect ratio of reference (1594 x 880 = 1.8114)
    fig = plt.figure(figsize=(10.0, 5.52), dpi=240, facecolor="#FFFFFF")

    # Axes geometry directly mapped from reference pixel coordinates
    # Column a: x in [91, 641] / 1594 = [0.0571, 0.4021], w = 0.3450
    ax_a_left = 0.062
    ax_a_w = 0.344
    h_panel = 0.268
    bot_a3 = 0.133
    ax_a3 = fig.add_axes([ax_a_left, bot_a3, ax_a_w, h_panel])
    ax_a2 = fig.add_axes([ax_a_left, bot_a3 + h_panel, ax_a_w, h_panel])
    ax_a1 = fig.add_axes([ax_a_left, bot_a3 + 2 * h_panel, ax_a_w, h_panel])

    cb_left = ax_a_left + ax_a_w + 0.017
    cb_w = 0.017
    cb_h = h_panel * 0.80
    cb_pad = (h_panel - cb_h) * 0.5
    cax1 = fig.add_axes([cb_left, bot_a3 + 2 * h_panel + cb_pad, cb_w, cb_h])
    cax2 = fig.add_axes([cb_left, bot_a3 + h_panel + cb_pad, cb_w, cb_h])
    cax3 = fig.add_axes([cb_left, bot_a3 + cb_pad, cb_w, cb_h])

    # Column b & c: x in [904, 1570] / 1594 = [0.5671, 0.985], w = 0.4179
    ax_b_left = 0.567
    ax_b_w = 0.412
    ax_b = fig.add_axes([ax_b_left, 0.608, ax_b_w, 0.362])
    ax_c = fig.add_axes([ax_b_left, 0.098, ax_b_w, 0.362])

    # --- Synthetic 2D heatmap fields for panel a ---
    t_edges = np.linspace(0.11, 1.97, 55)
    h_edges = np.linspace(-2.50, 2.50, 32)
    t_c = 0.5 * (t_edges[:-1] + t_edges[1:])
    h_c = 0.5 * (h_edges[:-1] + h_edges[1:])
    TT, HH = np.meshgrid(t_c, h_c)

    # Mild horizontal tilt / asymmetry matching experimental detuning drift
    hh_eff = HH + 0.05 * np.sin(0.8 * TT)
    Z1 = _model_nm1(TT, hh_eff) + rng.normal(0.0, 0.042, size=TT.shape)
    Z2 = _model_nm2(TT, hh_eff) + rng.normal(0.0, 0.046, size=TT.shape)

    # Subtle column-wise jitter for realistic experimental strip texture
    row_bias_1 = rng.normal(0.0, 0.015, size=(TT.shape[0], 1))
    row_bias_2 = rng.normal(0.0, 0.018, size=(TT.shape[0], 1))
    Z1 = np.clip(Z1 + row_bias_1, 0.05, 0.95)
    Z2 = np.clip(Z2 + row_bias_2, 0.05, 0.95)

    t_edges_s = np.linspace(0.11, 1.97, 63)
    h_edges_s = np.linspace(-2.50, 2.50, 35)
    t_cs = 0.5 * (t_edges_s[:-1] + t_edges_s[1:])
    h_cs = 0.5 * (h_edges_s[:-1] + h_edges_s[1:])
    TTs, HHs = np.meshgrid(t_cs, h_cs)
    Z3 = _model_sl(TTs, HHs) + rng.normal(0.0, 0.088, size=TTs.shape)
    Z3 = np.clip(Z3, -0.95, 0.95)

    # Render heatmaps
    im1 = ax_a1.pcolormesh(
        t_edges, h_edges, Z1, cmap=pal["cmap_div"], vmin=0.0, vmax=1.0, shading="flat", rasterized=True
    )
    im2 = ax_a2.pcolormesh(
        t_edges, h_edges, Z2, cmap=pal["cmap_div"], vmin=0.0, vmax=1.0, shading="flat", rasterized=True
    )
    im3 = ax_a3.pcolormesh(
        t_edges_s, h_edges_s, Z3, cmap=pal["cmap_bw"], vmin=-1.0, vmax=1.0, shading="flat", rasterized=True
    )

    # Horizontal dashed slice markers on panel a2
    ax_a2.axhline(1.57, color=pal["c_dark"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, zorder=4)
    ax_a2.axhline(0.79, color=pal["c_accent"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, zorder=4)
    ax_a2.axhline(0.02, color=pal["c_blue"], linestyle=(0, (3.2, 2.2)), linewidth=1.25, zorder=4)

    # Configure heatmap axes
    box_labels = [
        (ax_a1, r"$\bar{n}_{m_1}$"),
        (ax_a2, r"$\bar{n}_{m_2}$"),
        (ax_a3, r"$\bar{s}_{\ell}^{\tilde{x}}$"),
    ]
    for idx, (ax, label) in enumerate(box_labels):
        ax.set_xlim(0.11, 1.97)
        ax.set_ylim(-2.50, 2.50)
        ax.set_yticks([-2, 0, 2])
        ax.set_yticklabels(["−2", "0", "2"], fontsize=10.5)
        ax.set_ylabel(r"$h/J$", fontsize=11.5, labelpad=4)
        ax.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.8, pad=3)
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#202020")
            sp.set_linewidth(0.85)
        if idx < 2:
            ax.set_xticks([])
            ax.tick_params(axis="x", which="both", bottom=False, top=False)
        else:
            ax.set_xticks([0.5, 1.0, 1.5])
            ax.set_xticklabels(["0.5", "1.0", "1.5"], fontsize=10.5)
            ax.set_xlabel(r"$Jt/\pi$", fontsize=11.5, labelpad=4)

        # Label badge inside top-right corner of each heatmap
        ax.text(
            0.945,
            0.855,
            label,
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=13.5,
            color="#111111",
            bbox=dict(boxstyle="square,pad=0.52", facecolor="#FFFFFF", edgecolor="#181818", linewidth=0.95),
            zorder=5,
        )

    # Colorbars
    for cax, im, ticks, tlabels in [
        (cax1, im1, [0.0, 0.5, 1.0], ["0", "0.5", "1.0"]),
        (cax2, im2, [0.0, 0.5, 1.0], ["0", "0.5", "1.0"]),
        (cax3, im3, [-1.0, 0.0, 1.0], ["−1", "0", "1"]),
    ]:
        cb = fig.colorbar(im, cax=cax, orientation="vertical", ticks=ticks)
        cb.ax.set_yticklabels(tlabels, fontsize=10.2)
        cb.ax.tick_params(direction="out", length=3.0, width=0.8, pad=3)
        cb.outline.set_edgecolor("#202020")
        cb.outline.set_linewidth(0.85)

    # --- Panel b: 1D slices & damped oscillation fits ---
    t_fit = np.linspace(0.12, 1.95, 280)
    t_pts = np.linspace(0.125, 1.945, 45)

    def _slice_curve(t, h):
        if abs(h - 0.02) < 0.1:
            return 0.456 + 0.352 * np.exp(-0.31 * t) * np.cos(2.0 * np.pi * 1.00 * (t - 0.49))
        elif abs(h - 0.79) < 0.1:
            return 0.398 + 0.262 * np.exp(-0.44 * t) * np.cos(2.0 * np.pi * 1.205 * (t - 0.46))
        else:
            return 0.332 + 0.118 * np.exp(-0.30 * t) * np.cos(2.0 * np.pi * 1.515 * (t - 0.37))

    series_cfg = [
        (
            0.02,
            r"$h/J = 0.02$",
            "o",
            4.8,
            pal["c_blue"],
            pal["c_blue_fill"],
            pal["c_blue_err"],
            pal["c_blue_line"],
            0.030,
            0.024,
            1.15,
            3,
        ),
        (
            0.79,
            r"$h/J = 0.79$",
            "^",
            5.1,
            pal["c_gray"],
            pal["c_gray_fill"],
            pal["c_gray_err"],
            pal["c_gray_line"],
            0.028,
            0.022,
            0.9,
            2,
        ),
        (
            1.57,
            r"$h/J = 1.57$",
            "s",
            4.7,
            pal["c_dark"],
            pal["c_dark_fill"],
            pal["c_dark_err"],
            pal["c_dark_line"],
            0.025,
            0.021,
            1.2,
            4,
        ),
    ]

    leg_handles = []
    for h_val, lbl, mk, ms, mec, mfc, ec_col, ln_col, noise_s, err_s, mew, zo in series_cfg:
        y_smooth = _slice_curve(t_fit, h_val)
        y_pts = _slice_curve(t_pts, h_val) + rng.normal(0.0, noise_s, size=t_pts.shape)
        y_pts = np.clip(y_pts, 0.17, 0.82)
        y_err = np.full_like(t_pts, err_s) + rng.uniform(-0.004, 0.006, size=t_pts.shape)

        # Slightly offset points horizontally for visual clarity matching real scan
        t_j = t_pts + rng.uniform(-0.006, 0.006, size=t_pts.shape)

        ax_b.plot(t_fit, y_smooth, color=ln_col, linewidth=1.85, alpha=0.88, zorder=zo - 1)
        container = ax_b.errorbar(
            t_j,
            y_pts,
            yerr=y_err,
            fmt=mk,
            markersize=ms,
            markeredgecolor=mec,
            markerfacecolor=mfc,
            markeredgewidth=mew,
            ecolor=ec_col,
            elinewidth=1.0,
            capsize=1.8,
            capthick=0.8,
            linestyle="none",
            label=lbl,
            zorder=zo,
        )
        leg_handles.append(container)

    ax_b.set_xlim(0.04, 2.02)
    ax_b.set_ylim(0.13, 0.86)
    ax_b.set_xticks([0.5, 1.0, 1.5, 2.0])
    ax_b.set_xticklabels(["0.5", "1.0", "1.5", "2.0"], fontsize=10.5)
    ax_b.set_yticks([0.2, 0.4, 0.6, 0.8])
    ax_b.set_yticklabels(["0.2", "0.4", "0.6", "0.8"], fontsize=10.5)
    ax_b.set_xlabel(r"$Jt/\pi$", fontsize=11.5, labelpad=4)
    ax_b.set_ylabel(r"$\bar{n}_{m_2}$", fontsize=12.0, labelpad=5)
    ax_b.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.8, pad=3)
    for sp in ax_b.spines.values():
        sp.set_color("#202020")
        sp.set_linewidth(0.85)

    ax_b.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.915, 0.965),
        ncol=2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#BDBDBD",
        framealpha=0.96,
        fontsize=10.0,
        handletextpad=0.35,
        columnspacing=0.9,
        labelspacing=0.45,
        borderpad=0.45,
    )

    # --- Panel c: Oscillation frequency vs h/J ---
    h_dash = np.linspace(-2.0, 2.0, 200)
    om_bare = np.sqrt(1.0 + h_dash ** 2)

    h_solid = np.linspace(-2.08, 1.88, 200)
    om_solid = 0.962 + 0.178 * (h_solid ** 2)

    ax_c.plot(h_dash, om_bare, color=pal["c_dash"], linestyle=(0, (3.2, 2.4)), linewidth=1.25, zorder=1)
    ax_c.plot(h_solid, om_solid, color=pal["c_fit"], linestyle="-", linewidth=2.6, zorder=2)

    h_data = np.linspace(-2.46, 2.18, 31)
    om_data = np.array([
        2.00, 1.80, 1.73, 1.61, 1.55, 1.55, 1.36, 1.38, 1.31, 1.19,
        1.19, 1.07, 1.05, 1.05, 1.00, 1.01, 1.00, 1.01, 1.02, 1.09,
        1.06, 1.16, 1.17, 1.20, 1.30, 1.38, 1.43, 1.65, 1.66, 1.90,
        1.72,
    ])
    ax_c.scatter(
        h_data,
        om_data,
        s=24,
        facecolor=pal["c_dark_fill"],
        edgecolor=pal["c_dark"],
        linewidths=1.25,
        zorder=4,
    )

    ax_c.set_xlim(-2.70, 2.38)
    ax_c.set_ylim(0.92, 2.07)
    ax_c.set_xticks([-2, -1, 0, 1, 2])
    ax_c.set_xticklabels(["−2", "−1", "0", "1", "2"], fontsize=10.5)
    ax_c.set_yticks([1.0, 1.5, 2.0])
    ax_c.set_yticklabels(["1.0", "1.5", "2.0"], fontsize=10.5)
    ax_c.set_xlabel(r"$h/J$", fontsize=11.5, labelpad=4)
    ax_c.set_ylabel(r"$\Omega_0/J$", fontsize=12.0, labelpad=5)
    ax_c.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.8, pad=3)
    for sp in ax_c.spines.values():
        sp.set_color("#202020")
        sp.set_linewidth(0.85)

    # Panel labels a, b, c
    fig.text(0.008, 0.968, "a", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.506, 0.968, "b", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.506, 0.495, "c", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#000000")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00253.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
