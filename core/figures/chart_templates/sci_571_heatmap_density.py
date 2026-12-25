import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
import numpy as np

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


def _gaussian(x, mu, amp, sigma):
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _lorentz_gauss(x, mu, amp, sigma, eta=0.35):
    g = np.exp(-0.5 * ((x - mu) / sigma) ** 2)
    l = 1.0 / (1.0 + ((x - mu) / (sigma * 1.15)) ** 2)
    return amp * ((1.0 - eta) * g + eta * l)


def _make_spectrum(x, peaks, ripples=None, seed=0, ripple_amp=0.0012):
    y = np.zeros_like(x, dtype=float)
    for p in peaks:
        if len(p) == 3:
            mu, amp, sig = p
            y += _gaussian(x, mu, amp, sig)
        else:
            mu, amp, sig, eta = p
            y += _lorentz_gauss(x, mu, amp, sig, eta)
    if ripples:
        for mu, amp, sig in ripples:
            y += _gaussian(x, mu, amp, sig)
    if ripple_amp > 0:
        rng = np.random.default_rng(seed)
        low_freq = rng.normal(0.0, 1.0, size=65)
        xp = np.linspace(x.min(), x.max(), len(low_freq))
        w = np.interp(x, xp, low_freq)
        # smooth baseline texture
        k = np.exp(-0.5 * (np.linspace(-2.5, 2.5, 19)) ** 2)
        k /= k.sum()
        w = np.convolve(w, k, mode="same")
        w = np.clip(w, -1.8, 1.8)
        y += np.maximum(0.0, w * ripple_amp)
    return np.maximum(y, 0.0)


def _interp_colors(c_start, c_end, n):
    cmap = LinearSegmentedColormap.from_list("custom_grad", [c_start, c_end])
    return [to_hex(cmap(i / max(n - 1, 1))) for i in range(n)]


def _tint_hex(color, alpha=0.14):
    rgb = np.array(to_rgb(color))
    mixed = rgb * alpha + np.ones(3) * (1.0 - alpha)
    return to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if use_theme or use_cmap:
        if use_theme:
            pal = list(get_palette("auto"))
            while len(pal) < 6:
                pal = pal + pal
            c_a = _interp_colors(pal[0], pal[2], 5)
            c_b = _interp_colors(pal[1], pal[3], 8)
            c_c_top = pal[1]
            c_c_g = _interp_colors(pal[1], pal[4], 4)
            c_c_p = _interp_colors(pal[3], pal[0], 4)
            c_c_gray = pal[5]
            band_b1 = _tint_hex(pal[2], 0.24)
            band_b2 = _tint_hex(pal[0], 0.22)
            band_c1 = _tint_hex(pal[1], 0.22)
            band_c2 = _tint_hex(pal[3], 0.22)
        else:
            cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            c_a = [to_hex(cm(v)) for v in np.linspace(0.15, 0.90, 5)]
            c_b = [to_hex(cm(v)) for v in np.linspace(0.08, 0.88, 8)]
            c_c_top = to_hex(cm(0.12))
            c_c_g = [to_hex(cm(v)) for v in np.linspace(0.18, 0.58, 4)]
            c_c_p = [to_hex(cm(v)) for v in np.linspace(0.65, 0.95, 4)]
            c_c_gray = to_hex(cm(0.45))
            band_b1 = _tint_hex(cm(0.85), 0.24)
            band_b2 = _tint_hex(cm(0.25), 0.22)
            band_c1 = _tint_hex(cm(0.45), 0.22)
            band_c2 = _tint_hex(cm(0.75), 0.22)
    else:
        # Exact colors sampled from reference image
        c_a = ["#FF8C00", "#EC9600", "#D99F00", "#C6A900", "#B2B200"]
        c_b = [
            "#008000",
            "#198700",
            "#338E00",
            "#4C9600",
            "#669D00",
            "#7FA400",
            "#99AB00",
            "#B2B200",
        ]
        c_c_top = "#008000"
        c_c_g = ["#006C2C", "#228A44", "#40AD75", "#65C2A3"]
        c_c_p = ["#800F7B", "#88409C", "#8C6AB1", "#8C95C6"]
        c_c_gray = "#696969"
        band_b1 = "#FCFADD"
        band_b2 = "#E4F3FB"
        band_c1 = "#E0F3EE"
        band_c2 = "#F9EFF4"

    return {
        "a": c_a,
        "b": c_b,
        "c_top": c_c_top,
        "c_g": c_c_g,
        "c_p": c_c_p,
        "c_gray": c_c_gray,
        "band_b1": band_b1,
        "band_b2": band_b2,
        "band_c1": band_c1,
        "band_c2": band_c2,
    }


def _build_panel_a_data(x):
    specs = [
        (
            "基准态 A",
            0.572,
            [
                (412, 0.015, 16),
                (932, 0.118, 18, 0.25),
                (1050, 0.285, 20, 0.30),
                (1408, 0.012, 22),
                (1522, 0.008, 28),
                (1766, 0.079, 25, 0.20),
                (1898, 0.036, 22, 0.15),
                (2400, 0.006, 45),
            ],
            11,
        ),
        (
            "7.5 Å",
            0.440,
            [
                (410, 0.012, 18),
                (965, 0.098, 22, 0.20),
                (1050, 0.268, 25, 0.30),
                (1460, 0.018, 26),
                (1760, 0.075, 32, 0.20),
                (1945, 0.024, 30),
                (2380, 0.006, 45),
            ],
            12,
        ),
        (
            "5.7 Å",
            0.309,
            [
                (380, 0.008, 20),
                (995, 0.145, 25, 0.22),
                (1060, 0.048, 26),
                (1122, 0.280, 29, 0.28),
                (1455, 0.018, 28),
                (1782, 0.096, 33, 0.20),
                (1975, 0.014, 32),
            ],
            13,
        ),
        (
            "2.8 Å",
            0.177,
            [
                (942, 0.042, 22),
                (1000, 0.275, 20, 0.28),
                (1460, 0.026, 22),
                (1762, 0.062, 25, 0.20),
                (1862, 0.020, 24),
                (2050, 0.011, 35),
                (2600, 0.007, 45),
            ],
            14,
        ),
        (
            "2.6 Å",
            0.046,
            [
                (770, 0.013, 28),
                (946, 0.272, 20, 0.28),
                (992, 0.026, 18),
                (1346, 0.014, 22),
                (1408, 0.028, 18),
                (1745, 0.048, 24, 0.20),
                (1876, 0.036, 24, 0.15),
                (2400, 0.007, 50),
            ],
            15,
        ),
    ]
    return [
        (label, y0, _make_spectrum(x, peaks, seed=seed, ripple_amp=0.0014))
        for label, y0, peaks, seed in specs
    ]


def _build_panel_b_data(x):
    specs = [
        (
            "基准态 B",
            0.668,
            [
                (1640, 0.013, 42),
                (1828, 0.018, 45),
                (2005, 0.015, 50),
                (2335, 0.038, 62, 0.20),
                (2690, 0.186, 88, 0.18),
                (2880, 0.028, 95),
            ],
            21,
        ),
        (
            "7.5 Å",
            0.578,
            [
                (382, 0.028, 110),
                (1552, 0.056, 138),
                (2128, 0.182, 138, 0.15),
                (2520, 0.034, 150),
                (2920, 0.012, 160),
            ],
            22,
        ),
        (
            "5.7 Å",
            0.488,
            [
                (400, 0.032, 96),
                (1545, 0.072, 110),
                (2048, 0.186, 132, 0.16),
                (2480, 0.028, 150),
                (3405, 0.016, 145),
            ],
            23,
        ),
        (
            "4.9 Å",
            0.398,
            [
                (422, 0.035, 92),
                (1528, 0.095, 108),
                (1965, 0.185, 112, 0.16),
                (2340, 0.026, 135),
                (3415, 0.015, 155),
            ],
            24,
        ),
        (
            "3.9 Å",
            0.308,
            [
                (482, 0.038, 84),
                (1552, 0.118, 104),
                (1910, 0.185, 108, 0.16),
                (2260, 0.022, 120),
                (2750, 0.010, 140),
            ],
            25,
        ),
        (
            "3.2 Å",
            0.218,
            [
                (448, 0.052, 26),
                (535, 0.012, 22),
                (1200, 0.020, 75),
                (1352, 0.172, 42, 0.22),
                (1485, 0.068, 62),
                (1766, 0.110, 48, 0.18),
                (2040, 0.014, 70),
            ],
            26,
        ),
        (
            "2.9 Å",
            0.128,
            [
                (504, 0.042, 28),
                (705, 0.014, 42),
                (1200, 0.195, 42, 0.22),
                (1355, 0.044, 58),
                (1784, 0.062, 54, 0.18),
            ],
            27,
        ),
        (
            "2.6 Å",
            0.038,
            [
                (715, 0.017, 52),
                (1044, 0.196, 46, 0.22),
                (1315, 0.016, 45),
                (1766, 0.050, 56, 0.18),
            ],
            28,
        ),
    ]
    return [
        (label, y0, _make_spectrum(x, peaks, seed=seed, ripple_amp=0.0012))
        for label, y0, peaks, seed in specs
    ]


def _build_panel_c_data(x):
    # Top single green baseline
    top_curve = (
        "基准态 B",
        0.625,
        _make_spectrum(
            x,
            [
                (1640, 0.015, 45),
                (1825, 0.022, 46),
                (2055, 0.016, 55),
                (2335, 0.048, 64, 0.20),
                (2700, 0.238, 86, 0.18),
                (2920, 0.042, 95),
                (3070, 0.056, 84, 0.15),
                (3220, 0.015, 70),
            ],
            seed=31,
            ripple_amp=0.0012,
        ),
    )

    # 4 paired baselines (green-teal left peak + purple-blue right peak)
    y_pairs = [0.508, 0.393, 0.277, 0.161]
    labels_pairs = ["5.7 Å", "3.6 Å", "2.9 Å", "2.8 Å"]

    g_specs = [
        [(2776, 0.232, 86, 0.20), (2995, 0.045, 92), (3190, 0.014, 80)],
        [(2960, 0.235, 48, 0.22), (3080, 0.032, 55), (3220, 0.012, 65)],
        [(3106, 0.235, 34, 0.24), (3168, 0.048, 28)],
        [(3154, 0.232, 32, 0.24), (3216, 0.046, 28)],
    ]
    p_specs = [
        [
            (3282, 0.032, 26),
            (3372, 0.238, 26, 0.24),
            (3476, 0.024, 18),
            (3558, 0.018, 24),
            (3662, 0.012, 24),
        ],
        [
            (3265, 0.024, 30),
            (3322, 0.228, 29, 0.24),
            (3396, 0.030, 30),
            (3532, 0.020, 32),
        ],
        [
            (3288, 0.232, 30, 0.24),
            (3396, 0.042, 30),
            (3468, 0.022, 28),
        ],
        [
            (3250, 0.232, 30, 0.24),
            (3368, 0.032, 24),
            (3430, 0.018, 28),
        ],
    ]

    pairs = []
    for i in range(4):
        lbl = labels_pairs[i]
        y0 = y_pairs[i]
        yg = _make_spectrum(x, g_specs[i], seed=40 + i, ripple_amp=0.0010)
        yp = _make_spectrum(x, p_specs[i], seed=50 + i, ripple_amp=0.0010)
        # restrict purple tail far from its peaks just like reference
        mask_p = x > 2400
        yp_clean = np.where(mask_p, yp, 0.0)
        pairs.append((lbl, y0, yg, yp_clean))

    # Bottom gray curve
    bottom_curve = (
        "2.6 Å",
        0.045,
        _make_spectrum(
            x,
            [
                (3210, 0.240, 32, 0.24),
                (3340, 0.022, 24),
                (3405, 0.026, 36),
                (3472, 0.022, 36),
            ],
            seed=61,
            ripple_amp=0.0011,
        ),
    )

    return top_curve, pairs, bottom_curve


def _style_legend(leg):
    leg.set_zorder(20)
    frame = leg.get_frame()
    frame.set_facecolor("#FFFFFF")
    frame.set_edgecolor("#BBBBBB")
    frame.set_linewidth(1.1)
    frame.set_alpha(1.0)
    frame.set_boxstyle("square,pad=0.35")


def build_figure(out_png: Path):
    colors = _resolve_colors()
    x = np.linspace(0.0, 4000.0, 1601)

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(7.65, 8.70),
        sharex=True,
        gridspec_kw={"hspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.088, right=0.962, top=0.960, bottom=0.095, hspace=0.0)

    ax_a, ax_b, ax_c = axes

    # ---- Panel a ----
    data_a = _build_panel_a_data(x)
    handles_a = []
    for idx, (label, y0, y) in enumerate(data_a):
        col = colors["a"][idx]
        ax_a.plot(x, y0 + y, color=col, linewidth=1.65, zorder=2 + idx)
        handles_a.append(Line2D([0], [0], color=col, lw=2.0, label=label))

    ax_a.set_ylim(0.0, 1.0)
    ax_a.set_xlim(0.0, 4000.0)
    ax_a.set_yticks([])
    ax_a.text(
        0.015,
        0.955,
        "a",
        transform=ax_a.transAxes,
        fontsize=17,
        fontweight="bold",
        va="top",
        ha="left",
        color="#000000",
    )
    ax_a.text(
        0.068,
        0.938,
        "移除全部耦合组分后的核心簇谱图",
        transform=ax_a.transAxes,
        fontsize=12.2,
        va="top",
        ha="left",
        color="#111111",
    )
    leg_a = ax_a.legend(
        handles=handles_a,
        loc="lower right",
        bbox_to_anchor=(0.968, 0.068),
        frameon=True,
        fontsize=8.3,
        handlelength=2.1,
        handletextpad=0.65,
        labelspacing=0.38,
        borderpad=0.5,
    )
    _style_legend(leg_a)

    # ---- Panel b ----
    ax_b.axvspan(1000, 1650, color=colors["band_b1"], zorder=0, lw=0)
    ax_b.axvspan(1650, 2300, color=colors["band_b2"], zorder=0, lw=0)

    data_b = _build_panel_b_data(x)
    handles_b = []
    for idx, (label, y0, y) in enumerate(data_b):
        col = colors["b"][idx]
        ax_b.plot(x, y0 + y, color=col, linewidth=1.70, zorder=2 + idx)
        handles_b.append(Line2D([0], [0], color=col, lw=2.0, label=label))

    ax_b.set_ylim(0.0, 1.0)
    ax_b.set_yticks([])
    ax_b.text(
        0.015,
        0.955,
        "b",
        transform=ax_b.transAxes,
        fontsize=17,
        fontweight="bold",
        va="top",
        ha="left",
        color="#000000",
    )
    ax_b.text(
        0.068,
        0.938,
        "移除单个外围单元后的中心模态谱",
        transform=ax_b.transAxes,
        fontsize=12.2,
        va="top",
        ha="left",
        color="#111111",
    )
    leg_b = ax_b.legend(
        handles=handles_b,
        loc="lower right",
        bbox_to_anchor=(0.968, 0.072),
        ncol=2,
        frameon=True,
        fontsize=8.3,
        handlelength=2.0,
        handletextpad=0.60,
        columnspacing=1.05,
        labelspacing=0.38,
        borderpad=0.5,
    )
    _style_legend(leg_b)

    # ---- Panel c ----
    ax_c.axvspan(2600, 3200, color=colors["band_c1"], zorder=0, lw=0)
    ax_c.axvspan(3200, 3500, color=colors["band_c2"], zorder=0, lw=0)

    top_curve, pairs, bottom_curve = _build_panel_c_data(x)
    # Draw from top baseline to bottom so lower curves layer cleanly over upper
    ax_c.plot(
        x,
        top_curve[1] + top_curve[2],
        color=colors["c_top"],
        linewidth=1.75,
        zorder=2,
    )
    for i, (lbl, y0, yg, yp) in enumerate(pairs):
        ax_c.plot(x, y0 + yg, color=colors["c_g"][i], linewidth=1.75, zorder=3 + 2 * i)
        # Hide flat zero stretch for purple curves left of 2400 to match clean overlap
        mask_p = x >= 2400
        ax_c.plot(
            x[mask_p],
            y0 + yp[mask_p],
            color=colors["c_p"][i],
            linewidth=1.75,
            zorder=4 + 2 * i,
        )
    ax_c.plot(
        x,
        bottom_curve[1] + bottom_curve[2],
        color=colors["c_gray"],
        linewidth=1.80,
        zorder=12,
    )

    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_yticks([])
    ax_c.text(
        0.015,
        0.955,
        "c",
        transform=ax_c.transAxes,
        fontsize=17,
        fontweight="bold",
        va="top",
        ha="left",
        color="#000000",
    )
    ax_c.text(
        0.068,
        0.938,
        "移除单个外围单元后的边界模态谱",
        transform=ax_c.transAxes,
        fontsize=12.2,
        va="top",
        ha="left",
        color="#111111",
    )

    # 2-column legend (column-major fill in matplotlib)
    # Column 1: green group + baseline B; Column 2: purple group + 2.6 Å
    handles_c = [
        Line2D([0], [0], color=colors["c_g"][0], lw=2.0, label="5.7 Å"),
        Line2D([0], [0], color=colors["c_g"][1], lw=2.0, label="3.6 Å"),
        Line2D([0], [0], color=colors["c_g"][2], lw=2.0, label="2.9 Å"),
        Line2D([0], [0], color=colors["c_g"][3], lw=2.0, label="2.8 Å"),
        Line2D([0], [0], color=colors["c_top"], lw=2.0, label="基准态 B"),
        Line2D([0], [0], color=colors["c_p"][0], lw=2.0, label="5.7 Å"),
        Line2D([0], [0], color=colors["c_p"][1], lw=2.0, label="3.6 Å"),
        Line2D([0], [0], color=colors["c_p"][2], lw=2.0, label="2.9 Å"),
        Line2D([0], [0], color=colors["c_p"][3], lw=2.0, label="2.8 Å"),
        Line2D([0], [0], color=colors["c_gray"], lw=2.0, label="2.6 Å"),
    ]
    leg_c = ax_c.legend(
        handles=handles_c,
        loc="lower left",
        bbox_to_anchor=(0.032, 0.068),
        ncol=2,
        frameon=True,
        fontsize=8.3,
        handlelength=2.0,
        handletextpad=0.60,
        columnspacing=1.05,
        labelspacing=0.38,
        borderpad=0.5,
    )
    _style_legend(leg_c)

    # ---- Spines & Ticks ----
    for ax in axes:
        for spine in ax.spines.values():
            spine.set_color("#222222")
            spine.set_linewidth(0.85)
        ax.tick_params(
            axis="y", left=False, right=False, labelleft=False, labelright=False
        )
        ax.tick_params(
            axis="x", which="both", top=False, labeltop=False
        )

    ax_a.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    ax_b.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    major_ticks = np.arange(0, 4001, 500)
    ax_c.set_xticks(major_ticks)
    ax_c.set_xticklabels([f"{int(t):,}" for t in major_ticks], fontsize=10.8, color="#111111")
    ax_c.xaxis.set_minor_locator(MultipleLocator(100))
    ax_c.tick_params(
        axis="x", which="major", direction="in", length=5.2, width=0.85, pad=6, color="#222222"
    )
    ax_c.tick_params(
        axis="x", which="minor", direction="in", length=2.8, width=0.70, color="#333333"
    )

    ax_c.set_xlabel("频率 (cm$^{-1}$)", fontsize=12.8, labelpad=10, color="#111111")
    ax_b.set_ylabel("相对强度", fontsize=12.8, labelpad=12, color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)
