import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


def gaussian_fwhm(x: np.ndarray, fwhm: float, x0: float = 0.0, amp: float = 1.0) -> np.ndarray:
    """Normalized Gaussian profile parameterized by FWHM."""
    return amp * np.exp(-4.0 * np.log(2.0) * ((x - x0) / fwhm) ** 2)


def resolve_colors():
    """Return (fit_color, scatter_color), preserving exact reference colors by default."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 4:
            return pal[1], pal[3]
        if len(pal) >= 2:
            return pal[1], pal[0]
        return pal[0], "#1F3B5B"
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return cmap(0.82), cmap(0.22)
    return "#C72A29", "#000000"


def generate_panel_data(rng: np.random.Generator):
    """Synthesize realistic multi-scan intensity profiles matching each PSF FWHM."""
    # Row 0: x profiles (xlim ~ [-0.54, 0.54])
    x0 = np.linspace(-0.525, 0.525, 130)
    y0_base = (
        gaussian_fwhm(x0, 0.315, x0=0.015, amp=0.98)
        + 0.14 * np.exp(-((x0 + 0.27) / 0.13) ** 2)
        - 0.06 * np.exp(-((x0 - 0.20) / 0.09) ** 2)
    )
    y0_noise = rng.normal(0.0, 0.028, size=x0.size) * (0.25 + 0.75 * np.exp(-(x0 / 0.32) ** 2))
    x0_extra = rng.uniform(-0.18, 0.18, 30)
    y0_extra = gaussian_fwhm(x0_extra, 0.315, x0=0.01, amp=0.96) + rng.normal(0.0, 0.045, size=30)
    d00 = (
        np.concatenate([x0, x0_extra]),
        np.clip(np.concatenate([y0_base + y0_noise, y0_extra]), 0.0, 1.005),
    )

    x1 = np.concatenate([
        np.linspace(-0.525, -0.18, 45),
        np.linspace(-0.18, 0.18, 120),
        np.linspace(0.18, 0.525, 45),
    ])
    y1_base = (
        gaussian_fwhm(x1, 0.114, x0=0.0, amp=0.985)
        + 0.06 * np.exp(-(x1 / 0.18) ** 2)
        + 0.02 * np.exp(-((x1 - 0.20) / 0.11) ** 2)
    )
    y1_noise = rng.normal(0.0, 0.026, size=x1.size) * (0.3 + 0.9 * np.exp(-(x1 / 0.12) ** 2))
    d01 = (x1, np.clip(y1_base + y1_noise, 0.0, 1.01))

    x2 = np.concatenate([
        np.linspace(-0.525, -0.24, 42),
        np.linspace(-0.24, 0.24, 130),
        np.linspace(0.24, 0.525, 42),
    ])
    y2_base = (
        gaussian_fwhm(x2, 0.203, x0=0.0, amp=0.99)
        + 0.055 * np.exp(-((x2 + 0.08) / 0.22) ** 2)
    )
    y2_noise = rng.normal(0.0, 0.024, size=x2.size) * (0.2 + 0.95 * np.exp(-(x2 / 0.18) ** 2))
    d02 = (x2, np.clip(y2_base + y2_noise, 0.0, 1.01))

    # Row 1: z profiles (xlim ~ [-1.06, 1.06])
    def multi_scan_z(x_range, centers, fwhms, amps, n_per_scan, jitter_x, jitter_y, wing_amp=0.0, wing_w=0.45):
        xs, ys = [], []
        for c, f, a in zip(centers, fwhms, amps):
            xg = np.linspace(x_range[0], x_range[1], n_per_scan) + rng.normal(0.0, jitter_x, n_per_scan)
            xg = np.clip(xg, x_range[0], x_range[1])
            yg = gaussian_fwhm(xg, f, x0=c, amp=a)
            if wing_amp > 0:
                yg += wing_amp * np.exp(-(xg / wing_w) ** 2)
            env = 0.22 + 0.78 * np.exp(-(xg / (f * 0.75)) ** 2)
            yg += rng.normal(0.0, jitter_y, n_per_scan) * env
            xs.append(xg)
            ys.append(np.clip(yg, 0.0, 1.01))
        return np.concatenate(xs), np.concatenate(ys)

    d10 = multi_scan_z(
        (-1.02, 1.02),
        centers=[-0.04, 0.00, 0.04, -0.02, 0.06],
        fwhms=[0.96, 1.06, 1.12, 1.00, 0.94],
        amps=[0.97, 0.99, 0.95, 0.89, 0.93],
        n_per_scan=52,
        jitter_x=0.018,
        jitter_y=0.042,
        wing_amp=0.04,
        wing_w=0.95,
    )

    d11 = multi_scan_z(
        (-0.98, 0.98),
        centers=[-0.05, -0.01, 0.03, 0.06, -0.02],
        fwhms=[0.50, 0.57, 0.62, 0.54, 0.44],
        amps=[0.98, 0.96, 0.94, 0.90, 0.85],
        n_per_scan=56,
        jitter_x=0.016,
        jitter_y=0.038,
        wing_amp=0.03,
        wing_w=0.55,
    )

    x5_core = np.linspace(-0.42, 0.42, 130)
    x5_left = np.linspace(-0.95, -0.42, 42)
    x5_right = np.linspace(0.42, 0.95, 42)
    x5 = np.concatenate([x5_left, x5_core, x5_right])
    y5_base = (
        gaussian_fwhm(x5, 0.300, x0=0.0, amp=0.995)
        + 0.065 * np.exp(-(x5 / 0.38) ** 2)
        + 0.022 * np.exp(-((x5 + 0.52) / 0.25) ** 2)
    )
    y5_noise = rng.normal(0.0, 0.026, size=x5.size) * (0.28 + 0.95 * np.exp(-(x5 / 0.28) ** 2))
    x5_pk = rng.uniform(-0.18, 0.18, 38)
    y5_pk = gaussian_fwhm(x5_pk, 0.295, x0=0.0, amp=0.95) + rng.normal(0.0, 0.048, size=38)
    d12 = (
        np.concatenate([x5, x5_pk]),
        np.clip(np.concatenate([y5_base + y5_noise, y5_pk]), 0.0, 1.01),
    )

    return [[d00, d01, d02], [d10, d11, d12]]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_fit, c_pts = resolve_colors()
    rng = np.random.default_rng(20250920)
    data = generate_panel_data(rng)

    col_titles = [
        "横向\nSTED\nAO 关闭",
        "横向\nSTED\nAO 开启",
        "轴向\nSTED\nAO 开启",
    ]
    row_labels = [
        "$x$\n方\n向\n剖\n面",
        "$z$\n方\n向\n剖\n面",
    ]
    fwhms = [
        [0.315, 0.114, 0.203],
        [1.060, 0.569, 0.300],
    ]
    fwhm_texts = [
        ["315 nm", "114 nm", "203 nm"],
        ["1,060 nm", "569 nm", "300 nm"],
    ]
    xlims = [(-0.54, 0.54), (-1.06, 1.06)]
    xticks_list = [[-0.5, 0, 0.5], [-1, 0, 1]]
    xtick_labels_list = [["-0.5", "0", "0.5"], ["-1", "0", "1"]]

    # Reference aspect ratio: 712 / 644 = 1.1056
    fig, axes = plt.subplots(2, 3, figsize=(5.35, 4.84), dpi=240, facecolor="#FFFFFF")
    fig.subplots_adjust(
        left=0.075,
        right=0.890,
        bottom=0.145,
        top=0.775,
        wspace=0.22,
        hspace=0.33,
    )

    for r in range(2):
        xlim = xlims[r]
        x_curve = np.linspace(xlim[0], xlim[1], 400)
        for c in range(3):
            ax = axes[r, c]
            ax.set_facecolor("#FFFFFF")
            xs, ys = data[r][c]
            y_curve = gaussian_fwhm(x_curve, fwhms[r][c])

            ax.scatter(
                xs,
                ys,
                s=22,
                color=c_pts,
                edgecolors="none",
                linewidths=0,
                zorder=2,
                rasterized=False,
            )
            ax.plot(
                x_curve,
                y_curve,
                color=c_fit,
                linewidth=2.85,
                solid_capstyle="round",
                zorder=3,
            )

            # FWHM annotation centered across the peak waist with clean white cutout
            ax.text(
                0.0,
                0.50,
                fwhm_texts[r][c],
                color=c_fit,
                fontsize=12.6,
                fontweight="normal",
                ha="center",
                va="center",
                zorder=5,
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.0, alpha=0.96),
            )

            ax.set_xlim(xlim)
            ax.set_ylim(-0.045, 1.045)
            ax.set_xticks(xticks_list[r])
            ax.set_xticklabels(xtick_labels_list[r], fontsize=11.0, color="#111111")
            ax.set_yticks([0.0, 0.5, 1.0])
            ax.set_yticklabels([])

            ax.tick_params(
                axis="x",
                direction="out",
                top=False,
                bottom=True,
                length=3.6,
                width=0.9,
                pad=4.0,
                color="#111111",
            )
            ax.tick_params(
                axis="y",
                direction="out",
                left=True,
                right=False,
                length=3.6,
                width=0.9,
                color="#111111",
            )

            for spine in ax.spines.values():
                spine.set_visible(True)
                spine.set_color("#111111")
                spine.set_linewidth(0.95)

            if r == 0:
                ax.set_title(
                    col_titles[c],
                    fontsize=12.2,
                    color="#111111",
                    linespacing=1.32,
                    pad=10.5,
                )

        # Row label centered vertically on the right side of the last column
        pos = axes[r, 2].get_position()
        fig.text(
            pos.x1 + 0.044,
            (pos.y0 + pos.y1) * 0.5,
            row_labels[r],
            rotation=0,
            ha="center",
            va="center",
            fontsize=10.8,
            linespacing=1.18,
            color="#111111",
        )

    # Bottom axis label placed between bottom-left and bottom-center matching reference
    p0 = axes[1, 0].get_position()
    p1 = axes[1, 1].get_position()
    fig.text(
        (p0.x0 + p0.x1) * 0.5 + (p1.x0 - p0.x0) * 0.48,
        p0.y0 - 0.105,
        r"位置 ($\mu$m)",
        ha="center",
        va="center",
        fontsize=12.4,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
