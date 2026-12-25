"""
d00101: 多波段宽谱增益响应曲线与分频背景色带图
1:1 code replication of Nature-style multi-band waveguide gain spectrum plot.
"""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from scipy.interpolate import PchipInterpolator

# NewMathAgent palette / colormap integration
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# Typography matching Chinese publication standards
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _tint(hex_color: str, amount: float = 0.80) -> str:
    """Blend a color toward white by `amount` (0=original, 1=white)."""
    r, g, b = mcolors.to_rgb(hex_color)
    nr = r + (1.0 - r) * amount
    ng = g + (1.0 - g) * amount
    nb = b + (1.0 - b) * amount
    return mcolors.to_hex((nr, ng, nb))


def _resolve_colors():
    """Return exact original colors by default; switch dynamically when env vars are set."""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    # Exact colors sampled from lib1_02815_p02.png
    line_colors = {
        "ch_a": "#99CC67",    # C-band baseline (green)
        "ch_b": "#EDB120",    # L-band baseline (amber)
        "base": "#BA0000",    # Baseline waveguide (deep crimson)
        "opt":  "#336699",    # Optimized wideband waveguide (steel blue)
    }
    band_colors = [
        "#E5D5E8",  # O band (soft lavender)
        "#CCE3F2",  # E band (ice blue)
        "#DBF2FC",  # S band (pale sky blue)
        "#E4EED6",  # C band (soft sage green)
        "#FBEFD2",  # L band (warm cream)
        "#F7DDD1",  # U band (pale peach)
    ]

    if use_custom and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        line_colors["base"] = pal[0]
        line_colors["opt"]  = pal[1]
        line_colors["ch_a"] = pal[2]
        line_colors["ch_b"] = pal[3]
        band_colors = [_tint(pal[i % len(pal)], 0.80) for i in range(6)]

    if use_cmap:
        cmap = None
        if get_colormap is not None:
            try:
                cmap = get_colormap()
            except Exception:
                cmap = None
        if cmap is None:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        band_colors = [
            _tint(mcolors.to_hex(cmap(v)), 0.72)
            for v in np.linspace(0.08, 0.92, 6)
        ]

    return line_colors, band_colors


def _build_spectra(wl: np.ndarray):
    """Synthesize smooth, physically faithful multi-band gain curves."""
    # 1) Channel A amplifier (narrow peak inside C band, slight twin hump + gentle right tail)
    pts_a_x = np.array([
        1517.0, 1521.0, 1526.0, 1532.0, 1538.0, 1543.5, 1547.5, 1551.5,
        1556.0, 1561.0, 1567.0, 1574.0, 1583.0, 1593.0, 1604.0, 1614.0,
        1623.0, 1630.0
    ])
    pts_a_y = np.array([
        0.000, 0.065, 0.220, 0.430, 0.640, 0.785, 0.745, 0.752,
        0.745, 0.630, 0.430, 0.255, 0.195, 0.172, 0.150, 0.112,
        0.055, 0.000
    ])
    interp_a = PchipInterpolator(pts_a_x, pts_a_y, extrapolate=False)
    y_a = np.nan_to_num(interp_a(wl), nan=0.0)
    y_a = np.clip(y_a, 0.0, 1.0)

    # 2) Channel B amplifier (narrow peak near C/L border + shoulder across L band)
    pts_b_x = np.array([
        1520.0, 1527.0, 1535.0, 1542.0, 1549.0, 1555.0, 1560.5, 1564.0,
        1569.0, 1576.0, 1584.0, 1594.0, 1603.0, 1611.0, 1619.0, 1626.0,
        1632.0, 1637.0
    ])
    pts_b_y = np.array([
        0.000, 0.015, 0.045, 0.145, 0.340, 0.620, 0.770, 0.788,
        0.720, 0.610, 0.562, 0.530, 0.495, 0.415, 0.275, 0.160,
        0.065, 0.000
    ])
    interp_b = PchipInterpolator(pts_b_x, pts_b_y, extrapolate=False)
    y_b = np.nan_to_num(interp_b(wl), nan=0.0)
    y_b = np.clip(y_b, 0.0, 1.0)

    # 3) Baseline waveguide (symmetric double-peaked parametric gain, smooth peaks, valley touching 0.254)
    d_base = wl - 1550.0
    # Two smooth Gaussians/super-Gaussians peaking around 1502 and 1598 nm
    lobe_left = np.exp(-0.5 * ((d_base + 48.0) / 21.0) ** 2)
    lobe_right = np.exp(-0.5 * ((d_base - 48.0) / 21.0) ** 2)
    # Add smooth central saddle bridge so valley at 1550 nm touches blue curve cleanly
    bridge = 0.196 * np.exp(-0.5 * (d_base / 30.0) ** 2)
    env_base = lobe_left + lobe_right + bridge
    y_base = 0.790 * (env_base / np.max(env_base))

    # Crisp skirt ripples ONLY on outer lower flanks (|d| > 60 nm), keeping main peaks silky smooth
    outer_mask = 0.5 * (1.0 + np.tanh((np.abs(d_base) - 66.0) / 4.5))
    skirt_osc = outer_mask * (
        0.026 * np.exp(-((np.abs(d_base) - 82.0) / 20.0) ** 2) * np.sin(0.55 * (np.abs(d_base) - 66.0))
        + 0.018 * np.exp(-((np.abs(d_base) - 102.0) / 22.0) ** 2) * (0.5 + 0.5 * np.cos(0.70 * (np.abs(d_base) - 70.0)))
    )
    y_base = y_base + skirt_osc
    # Taper extreme wings smoothly to zero past +/-130 nm
    wing_fade = np.clip(1.0 - np.maximum(0.0, (np.abs(d_base) - 110.0) / 30.0), 0.0, 1.0)
    y_base = np.clip(y_base, 0.0, 1.0) * np.where(np.abs(d_base) > 110.0, wing_fade ** 1.6, 1.0)
    # Re-normalize peak to exact 0.790
    y_base = 0.790 * y_base / np.max(y_base)

    # 4) Optimized wideband waveguide (ultra-broad flat-top dual wings + crisp sinc^2 edge ripples)
    # Symmetric in optical frequency f = 1/lambda relative to 1550 nm:
    #   1318 nm and 1882 nm both correspond to |u| = 1.0
    f0 = 1.0 / 1550.0
    f = 1.0 / wl
    u = np.abs(f - f0) / 1.132e-4

    # Smooth steep wall at u=1.0 matching rounded Nature shoulders
    main_mask = 0.5 * (1.0 - np.tanh((u - 0.985) / 0.028))
    # Valley at u=0 (1550 nm) is ~0.246, rising smoothly to broad flat-top ~0.790 from u=0.55 to 0.92
    inner_rise = 0.246 + (0.786 - 0.246) * (1.0 - np.exp(-(u / 0.34) ** 2.45))
    # Gentle wide double-hump across the flat-top plateau matching original Nature curve
    plateau_hump = (
        0.008 * np.cos(2.0 * np.pi * (u - 0.62) / 0.34)
        * 0.5 * (1.0 + np.tanh((u - 0.42) / 0.08))
        * 0.5 * (1.0 - np.tanh((u - 0.94) / 0.04))
    )
    y_opt_main = (inner_rise + plateau_hump) * main_mask

    # Crisp damped high-frequency sinc^2 edge oscillations outside u = 1.0
    excess = np.maximum(0.0, u - 0.996)
    osc_phase = 56.0 * excess
    osc_env = np.exp(-excess / 0.092)
    osc_onset = 0.5 * (1.0 + np.tanh((u - 0.998) / 0.008))
    y_opt_osc = osc_onset * 0.072 * osc_env * (np.sin(osc_phase) ** 2)

    y_opt = np.where(u < 0.996, y_opt_main, y_opt_main + y_opt_osc)
    # Crisp dip near u=1.000 before bouncing into ripples
    notch = np.exp(-((u - 1.000) / 0.009) ** 2)
    y_opt = y_opt * (1.0 - 0.86 * notch)
    # Smoothly decay to zero right at 1255 and 1938 nm so right edge never clips mid-peak
    edge_taper = np.clip((1940.0 - wl) / 14.0, 0.0, 1.0) * np.clip((wl - 1250.0) / 14.0, 0.0, 1.0)
    y_opt = np.clip(y_opt, 0.0, 1.0) * np.where((wl > 1926.0) | (wl < 1264.0), edge_taper ** 1.3, 1.0)
    # Normalize flat-top peak cleanly to 0.790
    y_opt = np.where(u < 0.96, y_opt * (0.790 / np.max(y_opt[u < 0.96])), y_opt)

    return y_a, y_b, y_base, y_opt


def make_figure(out_path: str):
    line_colors, band_colors = _resolve_colors()

    # Exact aspect ratio of original: 1113 x 629 (ar = 1.7695)
    fig = plt.figure(figsize=(8.85, 5.00), facecolor="#FFFFFF")
    ax = fig.add_axes([0.098, 0.180, 0.862, 0.625], facecolor="#FFFFFF")

    wl = np.linspace(1250.0, 1940.0, 2400)
    y_a, y_b, y_base, y_opt = _build_spectra(wl)

    # 6 spectral band regions (O, E, S, C, L, U)
    bands = [
        ("O", 1260.0, 1360.0),
        ("E", 1360.0, 1460.0),
        ("S", 1460.0, 1530.0),
        ("C", 1530.0, 1565.0),
        ("L", 1565.0, 1625.0),
        ("U", 1625.0, 1675.0),
    ]

    for (name, x0, x1), bg_col in zip(bands, band_colors):
        rect = Rectangle(
            (x0, 0.0), x1 - x0, 1.00,
            facecolor=bg_col, edgecolor="none", zorder=1
        )
        ax.add_patch(rect)

        # Double-headed horizontal arrow inside top of each band
        y_arr = 0.872
        ax.annotate(
            "", xy=(x1, y_arr), xytext=(x0, y_arr),
            arrowprops=dict(
                arrowstyle="<->", color="#111111", lw=1.05,
                shrinkA=0.0, shrinkB=0.0, mutation_scale=10.5
            ),
            zorder=2
        )
        ax.text(
            0.5 * (x0 + x1), 0.896, name,
            ha="center", va="bottom", fontsize=12.0, fontweight="normal",
            color="#111111", zorder=2
        )

    # Plot the 4 gain spectra (matching exact visual stacking order)
    ax.plot(wl, y_a,    color=line_colors["ch_a"], lw=2.35, solid_capstyle="round", zorder=3)
    ax.plot(wl, y_b,    color=line_colors["ch_b"], lw=2.35, solid_capstyle="round", zorder=3)
    ax.plot(wl, y_base, color=line_colors["base"], lw=2.45, solid_capstyle="round", zorder=4)
    ax.plot(wl, y_opt,  color=line_colors["opt"],  lw=2.45, solid_capstyle="round", zorder=5)

    # Axes styling: Nature minimalist left + bottom black spines, inward ticks
    ax.set_xlim(1250.0, 1940.0)
    ax.set_ylim(0.0, 1.00)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.45)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.45)

    # Y ticks: 4 unmarked inward divisions representing 10 dB per division
    ax.set_yticks([0.215, 0.430, 0.645, 0.860])
    ax.set_yticklabels([])
    ax.tick_params(axis="y", direction="in", length=6.0, width=1.4, colors="#111111")

    # X ticks: exact band boundary wavelengths rotated 45 deg
    xticks = [1260, 1360, 1460, 1530, 1565, 1625, 1675, 1940]
    xlabels = ["1,260", "1,360", "1,460", "1,530", "1,565", "1,625", "1,675", "1,940"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, rotation=42, ha="right", rotation_mode="anchor",
                       fontsize=11.5, color="#111111")
    ax.tick_params(axis="x", direction="in", length=6.0, width=1.4, pad=5, colors="#111111")

    # Axis titles (concise, domain-general Chinese terms)
    ax.set_ylabel("归一化增益\n（每格 10 dB）", fontsize=12.5, color="#111111", labelpad=12, linespacing=1.3)
    ax.set_xlabel("工作波长 (nm)", fontsize=12.5, color="#111111", labelpad=10)

    # Panel identifier 'b' matching original Nature layout
    fig.text(0.046, 0.878, "b", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    # 2x2 top legend (frameless, crisp horizontal color bars)
    legend_handles = [
        Line2D([0], [0], color=line_colors["ch_a"], lw=2.8, label="通道 A 放大器"),
        Line2D([0], [0], color=line_colors["base"], lw=2.8, label="基准波导结构"),
        Line2D([0], [0], color=line_colors["ch_b"], lw=2.8, label="通道 B 放大器"),
        Line2D([0], [0], color=line_colors["opt"],  lw=2.8, label="宽谱优化波导"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.092, 0.928),
        ncol=2,
        frameon=False,
        fontsize=12.0,
        handlelength=1.15,
        handletextpad=0.65,
        columnspacing=3.4,
        labelspacing=0.68,
    )

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    make_figure(out_path)


if __name__ == "__main__":
    main()
