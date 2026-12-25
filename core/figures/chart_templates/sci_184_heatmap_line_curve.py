"""d00184 — 带内嵌二维频谱热图的高频脉冲响应时序曲线 (1:1 Nature-style replication)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


class _DualTriangleHandler(HandlerBase):
    """Render two side-by-side downward triangles connected by a short line segment."""

    def __init__(self, c_left, c_right, **kwargs):
        super().__init__(**kwargs)
        self.c_left = c_left
        self.c_right = c_right

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        yc = ydescent + 0.5 * height
        x0 = xdescent
        x1 = xdescent + width
        x_l = x0 + 0.30 * width
        x_r = x0 + 0.70 * width
        line_l = Line2D([x0, 0.5 * (x0 + x1)], [yc, yc], color=self.c_left, lw=1.6, alpha=0.85, transform=trans)
        line_r = Line2D([0.5 * (x0 + x1), x1], [yc, yc], color=self.c_right, lw=1.6, alpha=0.90, transform=trans)
        mk_l = Line2D(
            [x_l], [yc], marker="v", linestyle="None", markersize=6.2,
            markerfacecolor=self.c_left, markeredgecolor=self.c_left, markeredgewidth=0.4, transform=trans,
        )
        mk_r = Line2D(
            [x_r], [yc], marker="v", linestyle="None", markersize=6.2,
            markerfacecolor=self.c_right, markeredgecolor=self.c_right, markeredgewidth=0.4, transform=trans,
        )
        return [line_l, line_r, mk_l, mk_r]


def _make_spectrogram_i(ny: int = 160, nx: int = 240, seed: int = 184) -> np.ndarray:
    """Synthesize low-energy sparse vertical-fringe 2D spectral heatmap (i)."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 1.0, nx)[None, :]
    y = np.linspace(0.0, 1.0, ny)[:, None]

    # Faint diffuse violet haze toward the left side
    left_haze = 0.30 * np.exp(-((x - 0.03) / 0.16) ** 2) * (0.78 + 0.22 * np.sin(np.pi * y))
    # Broad dim mid-band envelope
    mid_env = np.exp(-((x - 0.54) / 0.22) ** 2) * (0.76 + 0.24 * np.sin(np.pi * np.clip(y, 0.0, 1.0)))

    # Nearly straight vertical spectral filaments (subtle realistic drift only)
    warp = 0.0025 * np.sin(np.pi * y + 0.3)
    xw = x + warp
    col_amp = rng.uniform(0.10, 1.0, size=nx) ** 2.1
    filament_centers = [
        0.19, 0.25, 0.31, 0.36, 0.40, 0.435, 0.47, 0.50,
        0.535, 0.565, 0.59, 0.615, 0.645, 0.675, 0.72, 0.76,
    ]
    filament_widths = [
        0.005, 0.0045, 0.004, 0.0038, 0.0035, 0.004, 0.0045, 0.0048,
        0.004, 0.0045, 0.0042, 0.0038, 0.0042, 0.004, 0.0045, 0.005,
    ]
    filament_strengths = [
        0.16, 0.22, 0.26, 0.34, 0.44, 0.58, 0.66, 0.74,
        0.58, 0.80, 0.62, 0.46, 0.36, 0.28, 0.22, 0.16,
    ]

    stripes = np.zeros((ny, nx), dtype=float)
    for cx, cw, cs in zip(filament_centers, filament_widths, filament_strengths):
        ph = rng.uniform(0.0, 2.0 * np.pi)
        vmod = 0.72 + 0.28 * np.sin(np.pi * y + 0.20 * np.sin(3.0 * np.pi * y + ph))
        stripes += cs * np.exp(-((xw - cx) / cw) ** 2) * vmod

    # Fine high-frequency vertical comb texture
    comb = 0.5 * (1.0 + np.cos(2.0 * np.pi * xw * 72.0))
    comb_field = 0.28 * mid_env * (comb ** 1.8) * (0.45 + 0.55 * col_amp[None, :])

    noise = rng.normal(0.0, 0.018, size=(ny, nx))
    speck = rng.uniform(0.0, 1.0, size=(ny, nx))
    data = left_haze * (0.78 + 0.22 * comb) + stripes * 0.64 + comb_field + noise
    data += np.where(speck > 0.994, rng.uniform(0.12, 0.28, size=(ny, nx)) * mid_env, 0.0)
    right_fade = 1.0 - 0.88 * (1.0 / (1.0 + np.exp(-(x - 0.79) / 0.045)))
    data = np.clip(data * right_fade, 0.0, 1.0)
    return data * 0.72


def _make_spectrogram_iii(ny: int = 160, nx: int = 240, seed: int = 351) -> np.ndarray:
    """Synthesize high-energy dense vertical-fringe 2D spectral heatmap (iii)."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 1.0, nx)[None, :]
    y = np.linspace(0.0, 1.0, ny)[:, None]

    # Very subtle phase curvature across vertical axis
    phase_warp = 0.0025 * np.sin(np.pi * y) - 0.0015 * (y - 0.5)
    xw = x + phase_warp

    # Broad high-intensity warm envelope spanning almost the whole inset width
    env_x = (
        1.0 / (1.0 + np.exp(-(x - 0.085) / 0.028))
        * (0.86 + 0.22 * np.exp(-((x - 0.49) / 0.27) ** 2))
        * (1.0 - 0.28 / (1.0 + np.exp(-(x - 0.88) / 0.07)))
    )
    edge_left = np.exp(-((x - 0.055) / 0.032) ** 2) * 0.30

    # Vertical envelope slightly brighter through center
    env_y = 0.88 + 0.12 * np.sin(np.pi * (0.10 + 0.80 * y))

    # Dense periodic vertical interference fringes (~33 crisp bright bars) with warm valley floor
    fringe_freq = 33.0
    carrier = 0.5 * (1.0 + np.cos(2.0 * np.pi * xw * fringe_freq + 0.3 * np.sin(2.0 * np.pi * x * 1.2)))
    fringes = 0.44 + 0.56 * (carrier ** 1.15)

    bar_mod = (
        0.84
        + 0.22 * np.exp(-((x - 0.52) / 0.15) ** 2)
        + 0.11 * np.sin(2.0 * np.pi * x * 8.5 + 0.7)
        - 0.08 * np.exp(-((x - 0.24) / 0.05) ** 2)
    )
    lobe = 0.18 * np.exp(-((x - 0.22) / 0.11) ** 2 - ((y - 0.42) / 0.42) ** 2)

    noise = rng.normal(0.0, 0.012, size=(ny, nx))
    data = env_x * env_y * fringes * bar_mod + edge_left * env_y + lobe + noise

    # Bright incandescent yellow-white highlight bands near x=0.40..0.64
    peak_boost = 0.20 * np.exp(-((x - 0.51) / 0.12) ** 2) * (carrier ** 1.8)
    data = np.clip(data + peak_boost, 0.0, 1.0)
    return data


def _build_default_cmap():
    """Deep-indigo -> purple -> magenta -> coral -> warm yellow spectral colormap."""
    stops = [
        (0.00, "#05020C"),
        (0.18, "#241343"),
        (0.38, "#4D1A69"),
        (0.58, "#B94075"),
        (0.76, "#E6857F"),
        (0.90, "#F8B665"),
        (1.00, "#FCF695"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("pulse_inferno", stops, N=256)


def _blend_white(hex_color: str, alpha: float = 0.18) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * alpha + np.ones(3) * (1.0 - alpha)
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or custom_env or cmap_env)

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_base = pal[2]
        c_i = pal[1]
        c_iii_l = pal[3]
        c_iii_r = pal[0]
        c_fill = _blend_white(pal[0], 0.24)
        c_thresh = pal[2]
        c_peak = pal[3]
    else:
        c_base = "#7D7D7D"
        c_i = "#E37A7A"
        c_iii_l = "#8B9DC0"
        c_iii_r = "#689DC9"
        c_fill = "#EFEFF1"
        c_thresh = "#7A7A7A"
        c_peak = "#000000"

    if cmap_env:
        spec_cmap = plt.get_cmap(cmap_env)
    else:
        spec_cmap = _build_default_cmap()

    # Exact digitized data points (1:1 with reference geometry)
    x_base_line = np.array([
        -1.50, -1.41, -1.31, -1.21, -1.12, -1.04, -0.91, -0.81, -0.71, -0.61,
        -0.50, -0.40, -0.30, -0.20,
    ])
    y_base_line = np.array([
        4.7e-5, 7.2e-5, 9.6e-5, 7.5e-5, 4.2e-5, 3.3e-5, 1.3e-5, 1.8e-5, 6.2e-5, 1.4e-4,
        6.0e-5, 2.4e-4, 1.2e-3, 1.6e-2,
    ])
    x_base_dash = np.array([-0.20, -0.04])
    y_base_dash = np.array([1.6e-2, 1.75e-1])

    x_i_line = np.array([
        -1.50, -1.39, -1.19, -0.99, -0.79, -0.60, -0.585, -0.50, -0.40, -0.30, -0.20,
    ])
    y_i_line = np.array([
        2.3e-8, 3.4e-8, 1.3e-7, 2.0e-8, 1.6e-7, 2.0e-6, 3.6e-6, 2.5e-5, 3.2e-5, 1.3e-4, 3.0e-2,
    ])
    x_i_dash = np.array([-0.20, -0.04])
    y_i_dash = np.array([3.0e-2, 1.75e-1])

    # Series (iii) split into left purple-blue and right steel-blue branches
    x_iii_l = np.array([-1.50, -1.29, -1.09, -0.99])
    y_iii_l = np.array([1.0e-8, 5.8e-8, 4.2e-8, 2.0e-8])

    x_iii_r = np.array([
        -0.99, -0.90, -0.86, -0.81, -0.76, -0.71, -0.66, -0.61,
        -0.55, -0.50, -0.45, -0.40, -0.35, -0.30, -0.25, -0.20, -0.15,
    ])
    y_iii_r = np.array([
        2.0e-8, 1.15e-8, 1.35e-8, 7.6e-9, 1.8e-8, 2.6e-8, 6.8e-8, 1.0e-7,
        2.1e-7, 1.9e-7, 2.5e-7, 4.4e-7, 7.6e-7, 7.2e-6, 1.5e-5, 3.7e-5, 1.5e-3,
    ])
    x_iii_dash = np.array([-0.15, -0.04])
    y_iii_dash = np.array([1.5e-3, 1.75e-1])

    # Full concatenated series (iii) for clean shaded fill between (i) and (iii)
    x_iii_all = np.concatenate([x_iii_l, x_iii_r[1:]])
    y_iii_all = np.concatenate([y_iii_l, y_iii_r[1:]])

    # Main pulse peak wing near t=0 (smooth Gaussian-like crest)
    t_peak = np.linspace(-0.04, 0.0, 120)
    sigma_t = 0.04 / np.sqrt(-np.log(0.175))
    y_peak = np.exp(-((t_peak / sigma_t) ** 2))

    # Figure sized to match 915 x 680 native aspect ratio (1.3456)
    fig = plt.figure(figsize=(9.15, 6.80), facecolor="#FFFFFF")
    ax = fig.add_axes([0.166, 0.190, 0.743, 0.717])
    ax.set_facecolor("#FFFFFF")

    # Shaded envelope between curve (i) and curve (iii) strictly inside [-1.50, -0.20]
    # (no spurious gray trapezoid sticking up past the red triangle at x=-0.20)
    x_grid = np.linspace(-1.50, -0.20, 420)
    log_yi = np.interp(x_grid, x_i_line, np.log10(y_i_line))
    log_yiii = np.interp(x_grid, x_iii_all, np.log10(y_iii_all))
    ax.fill_between(
        x_grid, 10.0 ** log_yiii, 10.0 ** log_yi,
        color=c_fill, alpha=0.88 if not recolor_mode else 0.72, linewidth=0, zorder=1,
    )

    # Horizontal threshold line at 1e-6
    ax.plot([-1.50, -0.008], [1e-6, 1e-6], linestyle=":", color=c_thresh, linewidth=1.2, zorder=2)
    ax.text(
        -1.482, 1.55e-6, "高动态对比阈值",
        fontsize=14.2, color="#111111", va="bottom", ha="left", zorder=6,
    )

    # Plot baseline curve (gray circles)
    ax.plot(x_base_line, y_base_line, color=c_base, lw=1.45, zorder=3)
    ax.plot(x_base_dash, y_base_dash, color=c_base, lw=1.45, linestyle="--", zorder=3)
    ax.plot(
        x_base_line[1:], y_base_line[1:], linestyle="None",
        marker="o", markersize=5.6, markerfacecolor=c_base, markeredgecolor=c_base, zorder=4,
    )

    # Plot series (i) (coral-red upward triangles)
    ax.plot(x_i_line, y_i_line, color=c_i, lw=1.45, zorder=4)
    ax.plot(x_i_dash, y_i_dash, color=c_i, lw=1.45, linestyle="--", zorder=4)
    ax.plot(
        x_i_line[1:], y_i_line[1:], linestyle="None",
        marker="^", markersize=6.4, markerfacecolor=c_i, markeredgecolor=c_i, zorder=5,
    )

    # Plot series (iii) (dual-tone downward triangles)
    ax.plot(x_iii_l, y_iii_l, color=c_iii_l, lw=1.45, alpha=0.92, zorder=4)
    ax.plot(
        x_iii_l[:-1], y_iii_l[:-1], linestyle="None",
        marker="v", markersize=6.2, markerfacecolor=c_iii_l, markeredgecolor=c_iii_l, zorder=5,
    )
    ax.plot(x_iii_r, y_iii_r, color=c_iii_r, lw=1.45, zorder=4)
    ax.plot(x_iii_dash, y_iii_dash, color=c_iii_r, lw=1.45, linestyle="--", zorder=4)
    ax.plot(
        x_iii_r[1:], y_iii_r[1:], linestyle="None",
        marker="v", markersize=6.2, markerfacecolor=c_iii_r, markeredgecolor=c_iii_r, zorder=5,
    )

    # Main peak curve near t = 0
    ax.plot(t_peak, y_peak, color=c_peak, lw=1.75, zorder=6)

    # Axes scaling, limits, ticks, spines
    ax.set_yscale("log")
    ax.set_xlim(-1.50, 0.00)
    ax.set_ylim(1e-10, 2.0)

    ax.set_xticks([-1.4, -1.2, -1.0, -0.8, -0.6, -0.4, 0.0])
    ax.set_xticklabels(["\u22121.4", "\u22121.2", "\u22121.0", "\u22120.8", "\u22120.6", "\u22120.4", "0"], fontsize=14.2)
    ax.set_yticks([1e-10, 1e-8, 1e-6, 1e-4, 1e-2, 1e0])
    ax.set_yticklabels([
        r"$10^{-10}$", r"$10^{-8}$", r"$10^{-6}$",
        r"$10^{-4}$", r"$10^{-2}$", r"$10^{0}$",
    ], fontsize=14.2)

    ax.tick_params(axis="both", which="major", length=6.5, width=1.1, direction="out", pad=6.5, color="#111111")
    ax.tick_params(axis="y", which="minor", length=0)
    ax.tick_params(axis="x", which="minor", length=0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel("时间 (ps)", fontsize=15.5, labelpad=11, color="#111111")
    ax.set_ylabel("相对信号强度", fontsize=15.5, labelpad=10, color="#111111")

    # Legend in lower-right matching exact position
    h_base = Line2D(
        [], [], color=c_base, lw=1.6, marker="o", markersize=5.8,
        markerfacecolor=c_base, markeredgecolor=c_base,
    )
    h_i = Line2D(
        [], [], color=c_i, lw=1.6, marker="^", markersize=6.6,
        markerfacecolor=c_i, markeredgecolor=c_i,
    )
    h_iii = Line2D([], [], color=c_iii_r, lw=1.6, marker="v", markersize=6.2)

    legend_handles = [h_base, h_i, h_iii]
    legend_labels = [
        "未调幅基准",
        r"(i) $\tau_{\mathrm{H}} = 711 \pm 25\ \mathrm{fs}$",
        r"(iii) $\tau_{\mathrm{H}} = 351 \pm 25\ \mathrm{fs}$",
    ]
    ax.legend(
        legend_handles, legend_labels,
        handler_map={h_iii: _DualTriangleHandler(c_iii_l, c_iii_r)},
        loc="lower right",
        bbox_to_anchor=(0.985, 0.035),
        frameon=False,
        fontsize=13.5,
        handlelength=2.1,
        handletextpad=0.65,
        labelspacing=0.62,
        borderpad=0.2,
    )

    # Embedded 2D spectral heatmaps (i) and (iii) in upper-left
    img_i = _make_spectrogram_i()
    img_iii = _make_spectrogram_iii()

    inset_specs = [
        ([0.028, 0.717, 0.253, 0.248], img_i, "(i)", 0.70),
        ([0.299, 0.717, 0.253, 0.248], img_iii, "(iii)", 0.96),
    ]
    for rect, data, label, vmax in inset_specs:
        iax = ax.inset_axes(rect)
        iax.imshow(
            data, origin="lower", aspect="auto", cmap=spec_cmap,
            vmin=0.0, vmax=vmax, interpolation="bilinear",
        )
        iax.set_xticks([])
        iax.set_yticks([])
        for sp in iax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(1.35)
            sp.set_edgecolor("#000000")
        # Semi-transparent light gray label box at top-right inside inset
        box_w = 0.23 if label == "(i)" else 0.26
        box_x = 0.99 - box_w
        iax.add_patch(
            Rectangle(
                (box_x, 0.56), box_w, 0.42,
                transform=iax.transAxes,
                facecolor="#DCDCE0", edgecolor="none", alpha=0.80, zorder=4,
            )
        )
        iax.text(
            box_x + 0.5 * box_w, 0.77, label,
            transform=iax.transAxes,
            fontsize=14.0, color="#111111", ha="center", va="center", zorder=5,
        )

    # Panel label 'b' at top-left matching Nature typography
    fig.text(0.052, 0.935, "b", fontsize=22.5, fontweight="bold", color="#000000", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
