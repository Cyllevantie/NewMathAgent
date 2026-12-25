"""1:1 replication of template d00307: dual-channel spatiotemporal intensity heatmap."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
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


def _resolve_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap and env_cmap.lower() != "viridis":
        return plt.get_cmap(env_cmap)
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_theme_ramp", pal[: min(6, len(pal))])
    return LinearSegmentedColormap.from_list(
        "ref_intensity_cmap",
        [
            "#440154",
            "#451F6A",
            "#414682",
            "#29768B",
            "#2BAB7E",
            "#78CC4F",
            "#CBE021",
            "#FDE725",
        ],
    )


def _add_scanline_texture(arr, rng, row_gain_std=0.038, noise_amp=0.022):
    """Apply subtle horizontal kymograph scanline variation matching reference."""
    n_t, n_x = arr.shape
    row_gain = 1.0 + gaussian_filter(rng.normal(0.0, row_gain_std, size=n_t), sigma=0.7)
    raw = rng.normal(0.0, 1.0, size=(n_t, n_x))
    streaks = gaussian_filter(raw, sigma=(0.35, 11.0))
    streaks = streaks / (np.std(streaks) + 1e-8) * noise_amp
    fine = gaussian_filter(rng.normal(0.0, 0.008, size=(n_t, n_x)), sigma=(0.3, 2.0))
    return np.clip(arr * row_gain[:, None] + streaks + fine, 0.0, 1.0)


def _synth_control_panels(rng, n_t=140, n_x=140):
    t = np.linspace(0.0, 1.0, n_t)[:, None]
    x = np.linspace(0.0, 1.0, n_x)[None, :]

    # Row 0 (24h -> 48h): broad emerging wave peaking warm yellow-green at bottom center
    base0 = 0.03 + 0.05 * t + 0.035 * np.exp(-0.5 * ((x - 0.85) / 0.25) ** 2) * t
    mu0 = 0.56 + 0.04 * t
    sig0 = 0.24 + 0.025 * t
    amp0 = 0.14 + 0.74 * (t ** 1.15)
    core0 = amp0 * np.exp(-0.5 * ((x - mu0) / sig0) ** 2)
    halo0 = (0.18 * (t ** 0.65)) * np.exp(-0.5 * ((x - 0.66) / 0.28) ** 2)
    # Soft dip at very top so top edge begins dark violet-indigo
    top_fade0 = 0.58 + 0.42 * np.tanh(t * 2.4)
    z0 = (base0 + core0 + halo0 * 0.65) * top_fade0
    z0 = _add_scanline_texture(z0, rng, row_gain_std=0.035, noise_amp=0.018)

    # Row 1 (48h -> 72h): bright yellow crest sweeps rightward with teal left tail
    base1 = 0.05 + 0.035 * (1.0 - t) + 0.025 * np.exp(-0.5 * ((x - 0.22) / 0.20) ** 2) * (0.4 + 0.6 * t)
    mu1 = 0.57 + 0.24 * (t ** 1.12)
    sig1_left = 0.205 - 0.088 * t
    sig1_right = 0.155 - 0.068 * t
    sig1 = np.where(x < mu1, sig1_left, sig1_right)
    amp1 = 0.94 - 0.05 * t + 0.025 * np.sin(np.pi * t)
    core1 = amp1 * np.exp(-0.5 * ((x - mu1) / sig1) ** 2)
    # Broad teal-blue wake trailing on the left side
    wake_mu1 = mu1 - (0.16 - 0.03 * t)
    wake_sig1 = 0.22 - 0.07 * t
    wake1 = (0.32 - 0.07 * t) * np.exp(-0.5 * ((x - wake_mu1) / wake_sig1) ** 2)
    # Right-edge subtle cool glow
    right1 = 0.16 * (1.0 - 0.3 * t) * np.exp(-0.5 * ((x - 0.94) / 0.16) ** 2)
    z1 = base1 + np.maximum(core1, wake1 * 0.95) + 0.10 * wake1 + right1 * (1.0 - core1 * 0.75)
    z1 = _add_scanline_texture(z1, rng, row_gain_std=0.042, noise_amp=0.020)

    # Row 2 (72h -> 96h): bright peak hugs right edge, gradually dimming to teal-green
    base2 = 0.035 + 0.022 * (1.0 - t) * np.exp(-0.5 * ((x - 0.12) / 0.18) ** 2)
    base2 += 0.018 * np.exp(-0.5 * ((x - 0.50) / 0.22) ** 2) * (1.0 - 0.7 * t)
    mu2 = 0.855 + 0.075 * (t ** 0.9)
    sig2_left = 0.132 + 0.020 * t
    sig2_right = 0.115 + 0.030 * t
    sig2 = np.where(x < mu2, sig2_left, sig2_right)
    amp2 = 0.94 - 0.37 * (t ** 0.82)
    core2 = amp2 * np.exp(-0.5 * ((x - mu2) / sig2) ** 2)
    wake2 = (0.28 - 0.08 * t) * np.exp(-0.5 * ((x - (mu2 - 0.175)) / 0.185) ** 2)
    z2 = base2 + np.maximum(core2, wake2 * 0.90) + 0.08 * wake2
    z2 = _add_scanline_texture(z2, rng, row_gain_std=0.040, noise_amp=0.019)

    return [z0, z1, z2]


def _synth_inhibited_panels(rng, n_t=140, n_x=140):
    t = np.linspace(0.0, 1.0, n_t)[:, None]
    x = np.linspace(0.0, 1.0, n_x)[None, :]

    # Row 0 (24h -> 48h): faint diffuse indigo-slate band
    z0 = (
        0.048
        + 0.185 * (0.48 + 0.52 * np.sin(np.pi * np.clip(t * 0.90 + 0.10, 0, 1)))
        * np.exp(-0.5 * ((x - (0.64 + 0.10 * t)) / 0.33) ** 2)
        + 0.045 * np.exp(-0.5 * ((x - 0.84) / 0.18) ** 2) * (0.4 + 0.6 * t)
    )
    z0 = _add_scanline_texture(z0, rng, row_gain_std=0.045, noise_amp=0.015)

    # Row 1 (48h -> 72h): deep dark purple with faint upper indigo sheen
    z1 = (
        0.030
        + 0.080 * ((1.0 - t) ** 1.6) * np.exp(-0.5 * ((x - 0.62) / 0.34) ** 2)
        + 0.028 * np.exp(-0.5 * ((x - 0.90) / 0.18) ** 2) * (0.5 + 0.5 * t)
        + 0.020 * np.exp(-0.5 * ((x - 0.28) / 0.22) ** 2) * (1.0 - t)
    )
    z1 = _add_scanline_texture(z1, rng, row_gain_std=0.045, noise_amp=0.013)

    # Row 2 (72h -> 96h): uniformly very dark purple with trace center-right haze
    z2 = (
        0.028
        + 0.068 * (0.3 + 0.7 * np.sin(np.pi * np.clip(t * 0.85, 0, 1)))
        * np.exp(-0.5 * ((x - (0.56 + 0.14 * t)) / 0.24) ** 2)
        + 0.022 * (1.0 - t) * np.exp(-0.5 * ((x - 0.86) / 0.18) ** 2)
    )
    z2 = _add_scanline_texture(z2, rng, row_gain_std=0.045, noise_amp=0.012)

    return [z0, z1, z2]


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(307)
    cmap = _resolve_cmap()

    ctrl_panels = _synth_control_panels(rng)
    inh_panels = _synth_inhibited_panels(rng)
    columns = [("对照组", ctrl_panels), ("抑制组", inh_panels)]

    # Exact canvas geometry matched to reference (974 x 1146, ar = 0.8499)
    fig_w, fig_h = 4.87, 5.73
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    col_x = [(198.0 / 974.0, 296.0 / 974.0), (531.0 / 974.0, 297.0 / 974.0)]
    row_y = [
        (1.0 - 395.0 / 1146.0, 286.0 / 1146.0),
        (1.0 - 692.0 / 1146.0, 286.0 / 1146.0),
        (1.0 - 989.0 / 1146.0, 285.0 / 1146.0),
    ]

    last_im = None
    for c_idx, (col_title, panels) in enumerate(columns):
        x0, cw = col_x[c_idx]
        for r_idx, data in enumerate(panels):
            y0, ch = row_y[r_idx]
            ax = fig.add_axes([x0, y0, cw, ch])
            im = ax.imshow(
                data,
                cmap=cmap,
                vmin=0.0,
                vmax=1.0,
                aspect="auto",
                origin="upper",
                interpolation="bicubic",
            )
            last_im = im

            for spine in ax.spines.values():
                spine.set_visible(True)
                spine.set_color("#1A1A1A")
                spine.set_linewidth(0.85)

            ax.set_yticks([])
            if r_idx < 2:
                ax.set_xticks([])
            else:
                n_x = data.shape[1]
                ax.set_xticks([0, (n_x - 1) * 0.5, n_x - 1])
                ax.set_xticklabels(["0", "", "1"], fontsize=13.5, color="#1A1A1A")
                ax.tick_params(
                    axis="x",
                    which="major",
                    direction="out",
                    length=3.5,
                    width=0.9,
                    pad=3.0,
                    color="#1A1A1A",
                )

            if r_idx == 0:
                ax.set_title(
                    col_title,
                    fontsize=15.0,
                    fontweight="normal",
                    color="#1A1A1A",
                    pad=8.5,
                )

    # Timepoint labels aligned cleanly at top, inter-panel gaps, and bottom of left column
    time_labels = [
        ("24h", row_y[0][0] + row_y[0][1] - 0.012),
        ("48h", (row_y[0][0] + row_y[1][0] + row_y[1][1]) * 0.5),
        ("72h", (row_y[1][0] + row_y[2][0] + row_y[2][1]) * 0.5),
        ("96h", row_y[2][0] + 0.010),
    ]
    tx = col_x[0][0] - 0.012
    for label, ty in time_labels:
        fig.text(
            tx,
            ty,
            label,
            ha="right",
            va="center",
            fontsize=13.5,
            color="#1A1A1A",
        )

    # Shared x-axis label centered across both columns
    x_center = 0.5 * (col_x[0][0] + col_x[1][0] + col_x[1][1])
    fig.text(
        x_center,
        0.068,
        "归一化长度 (A → P)",
        ha="center",
        va="center",
        fontsize=14.0,
        color="#1A1A1A",
    )

    # Panel identifier "B" in top-left corner
    fig.text(
        0.056,
        0.925,
        "B",
        ha="left",
        va="center",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
    )

    # Right colorbar spanning vertically from mid row 0 to mid row 2
    cb_ax = fig.add_axes(
        [
            848.0 / 974.0,
            1.0 - 802.0 / 1146.0,
            23.0 / 974.0,
            500.0 / 1146.0,
        ]
    )
    cbar = fig.colorbar(last_im, cax=cb_ax)
    cbar.set_ticks([])
    cbar.outline.set_edgecolor("#1A1A1A")
    cbar.outline.set_linewidth(0.85)

    cb_ax.text(
        2.00,
        0.5,
        "目标信号强度 [a.u.]",
        rotation=-90,
        ha="center",
        va="center",
        fontsize=14.0,
        color="#1A1A1A",
        transform=cb_ax.transAxes,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
