import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_with_white(hex_color: str, factor: float) -> str:
    """Blend a color toward white. factor in [0, 1], higher = lighter."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb + (1.0 - rgb) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _darken(hex_color: str, factor: float) -> str:
    """Darken a color by scaling RGB toward black. factor in [0, 1]."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * (1.0 - factor), 0.0, 1.0))


def _get_colors():
    """Return palette colors matching the reference by default, or recolored via env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    if not is_recolor:
        # Exact reference colors (Nat Water style)
        series = {
            "K":  {"edge": "#5D5C5C", "fill": "#C4C2BF", "arrow": "#7E7E7E"},
            "Na": {"edge": "#D55E00", "fill": "#F5B890", "arrow": "#D55E00"},
            "Li": {"edge": "#0072B2", "fill": "#9CD3EE", "arrow": "#0072B2"},
            "Mg": {"edge": "#CC79A7", "fill": "#E6B2D0", "arrow": "#D994BA"},
        }
        bg_left_rgb = np.array(mcolors.to_rgb("#BAF8FD"))
        bg_mid_rgb = np.array(mcolors.to_rgb("#FFFDF7"))
        return series, bg_left_rgb, bg_mid_rgb, False

    pal = get_palette("auto")
    if len(pal) < 4:
        pal = (list(pal) * 4)[:4]
    keys = ["K", "Na", "Li", "Mg"]
    series = {}
    for k, base in zip(keys, pal[:4]):
        series[k] = {
            "edge": _darken(base, 0.08),
            "fill": _mix_with_white(base, 0.45),
            "arrow": base,
        }
    cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")
    # Distinct tinted gradient in recolor mode so both discrete & continuous hooks respond cleanly
    bg_left_rgb = np.array(cmap(0.18)[:3]) * 0.42 + np.ones(3) * 0.58
    bg_mid_rgb = np.array(cmap(0.82)[:3]) * 0.22 + np.ones(3) * 0.78
    return series, bg_left_rgb, bg_mid_rgb, True


def _build_background(xlim, ylim, bg_left_rgb, bg_mid_rgb):
    """Build smooth horizontal interface-membrane-interface gradient strip."""
    nx = 600
    xs = np.linspace(xlim[0], xlim[1], nx)

    def _smoothstep(edge0, edge1, x):
        t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    # Cyan-tinted interface regions on left (x < ~10) and right (x > ~98)
    w_left = 1.0 - _smoothstep(-16.0, 11.0, xs)
    w_right = _smoothstep(97.0, 126.0, xs)
    # Slight plateau boost near outer edges to mimic reference gradient
    w_cyan = np.clip(w_left * 0.92 + w_right * 0.92, 0.0, 1.0)
    # Sharpen edge fade smoothly near x=9 and x=99
    fade_left = 1.0 - _smoothstep(5.0, 11.5, xs)
    fade_right = _smoothstep(97.5, 105.0, xs)
    w_total = np.clip(fade_left * (0.45 + 0.55 * w_left) + fade_right * (0.45 + 0.55 * w_right), 0.0, 1.0)

    rgb = (
        w_total[:, None] * bg_left_rgb[None, :]
        + (1.0 - w_total[:, None]) * bg_mid_rgb[None, :]
    )
    rgb = np.clip(rgb, 0.0, 1.0)
    return np.repeat(rgb[None, :, :], 4, axis=0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    series_colors, bg_left_rgb, bg_mid_rgb, _ = _get_colors()

    # 26 evenly spaced coordinate points from -21.0 to 123.0 A
    x = np.linspace(-21.0, 123.0, 26)

    # Free energy profiles (kJ mol^-1) extracted 1:1 from reference
    y_mg = np.array([
        41.0, 43.0, 46.0, 51.0, 57.0, 71.0, 33.0, -1.0,
        14.0, 89.0, 162.0, 182.0, 159.0, 184.0, 165.0, 148.0,
        134.0, 120.0, 108.0, 98.0, 89.0, 80.0, 74.0, 69.0,
        66.0, 64.0,
    ])
    y_li = np.array([
        0.0, 1.5, 5.0, 10.5, 16.5, 28.0, 40.5, 6.0,
        20.0, 44.0, 69.0, 92.0, 69.0, 95.0, 76.0, 59.0,
        45.0, 38.0, 62.0, 52.0, 42.0, 34.0, 28.0, 23.0,
        20.0, 18.0,
    ])
    y_k = np.array([
        0.0, 2.0, 5.5, 11.0, 16.5, 28.0, 41.0, 41.5,
        12.0, 32.5, 52.0, 72.5, 49.0, 37.0, 17.5, 27.5,
        36.5, 21.0, 52.0, 40.0, 31.0, 22.5, 16.0, 11.0,
        7.5, 6.0,
    ])
    y_na = np.array([
        12.0, 13.5, 17.0, 22.0, 28.0, 40.0, 24.0, 24.0,
        7.0, 33.0, 52.5, 28.5, 25.5, 25.0, 25.0, 25.0,
        29.0, 56.0, 44.0, 33.0, 23.0, 15.5, 9.5, 4.5,
        1.0, 0.0,
    ])

    xlim = (-25.0, 130.0)
    ylim = (-10.0, 234.0)

    fig, ax = plt.subplots(figsize=(8.6, 4.76), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.135, right=0.968, top=0.835, bottom=0.19)

    # Background horizontal gradient regions
    bg_img = _build_background(xlim, ylim, bg_left_rgb, bg_mid_rgb)
    ax.imshow(
        bg_img,
        extent=[xlim[0], xlim[1], ylim[0], ylim[1]],
        aspect="auto",
        origin="lower",
        interpolation="bilinear",
        zorder=0,
    )

    # Reference zero energy dashed line
    ax.axhline(0, color="#8C8C8C", linestyle=(0, (6, 4)), linewidth=1.35, zorder=1)

    # Subtle barrier ceiling dashed lines
    # Left (interface partitioning)
    ax.plot([-7.6, 7.6], [75.0, 75.0], color=series_colors["Mg"]["arrow"],
            linestyle=(0, (2.6, 2.2)), linewidth=1.3, zorder=2)
    ax.plot([-1.5, 19.2], [43.0, 43.0], color=series_colors["K"]["arrow"],
            linestyle=(0, (2.6, 2.2)), linewidth=1.3, zorder=2)
    # Middle (membrane peak)
    ax.plot([26.8, 54.0], [189.0, 189.0], color=series_colors["Mg"]["arrow"],
            linestyle=(0, (2.6, 2.2)), linewidth=1.3, zorder=2)

    # Vertical double-headed dashed arrows indicating energy barriers
    arrow_specs = [
        # (x_pos, y_top, color_key)
        (-6.2, 74.5, "Mg"),
        (0.2, 42.5, "K"),
        (5.0, 39.5, "Na"),
        (11.0, 34.5, "Li"),
        (28.8, 188.5, "Mg"),
        (37.0, 50.0, "Na"),
        (42.6, 68.5, "K"),
        (54.2, 91.0, "Li"),
    ]
    for ax_x, y_top, ck in arrow_specs:
        ax.annotate(
            "",
            xy=(ax_x, y_top),
            xytext=(ax_x, 0.0),
            arrowprops=dict(
                arrowstyle="<|-|>,head_length=0.45,head_width=0.22",
                color=series_colors[ck]["arrow"],
                lw=1.35,
                ls=(0, (4.0, 3.0)),
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=2,
        )

    # Plot curves (order carefully matches overlap hierarchy in reference)
    curve_defs = [
        ("K",  y_k,  "s", 6.6, r"$\mathrm{K^+}$",     3),
        ("Li", y_li, "^", 7.8, r"$\mathrm{Li^+}$",    4),
        ("Na", y_na, "o", 7.2, r"$\mathrm{Na^+}$",    5),
        ("Mg", y_mg, "v", 7.8, r"$\mathrm{Mg^{2+}}$", 6),
    ]
    handles_by_key = {}
    for ck, y_vals, marker, ms, label, zo in curve_defs:
        c = series_colors[ck]
        (ln,) = ax.plot(
            x,
            y_vals,
            color=c["edge"],
            linewidth=1.55,
            marker=marker,
            markersize=ms,
            markerfacecolor=c["fill"],
            markeredgecolor=c["edge"],
            markeredgewidth=0.85,
            label=label,
            zorder=zo,
        )
        handles_by_key[ck] = ln

    # Region labels inside top of plot (well clear of the y=189 barrier line)
    text_kw = dict(fontsize=10.2, color="#111111", va="top", ha="left", zorder=7)
    ax.text(-21.5, 224.5, "界面处离子分配", **text_kw)
    ax.text(32.5, 224.5, "膜内离子迁移\n与扩散", linespacing=1.18, **text_kw)
    ax.text(87.0, 224.5, "界面处再水合", **text_kw)

    # Axes limits, ticks, labels
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks([-20, 0, 20, 40, 60, 80, 100, 120])
    ax.set_yticks([0, 50, 100, 150, 200])
    ax.tick_params(axis="both", which="major", labelsize=11.0, length=4.2, width=1.0, color="#111111", pad=5.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.0)
        spine.set_color("#111111")

    ax.set_xlabel(r"反应坐标 ($\mathrm{\AA}$)", fontsize=13.0, labelpad=8.0, color="#111111")
    ax.set_ylabel(r"自由能 ($\mathrm{kJ\,mol^{-1}}$)", fontsize=13.0, labelpad=8.0, color="#111111")

    # Legend centered above the axes in exact order: K+, Na+, Li+, Mg2+
    ordered_handles = [handles_by_key["K"], handles_by_key["Na"], handles_by_key["Li"], handles_by_key["Mg"]]
    ax.legend(
        handles=ordered_handles,
        loc="lower center",
        bbox_to_anchor=(0.56, 0.996),
        ncol=4,
        frameon=False,
        fontsize=11.5,
        handlelength=2.3,
        handletextpad=0.65,
        columnspacing=2.1,
    )

    # Panel label top-left matching reference
    fig.text(0.048, 0.878, "f", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
