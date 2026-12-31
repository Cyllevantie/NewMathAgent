import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _resolve_colormap():
    """Return exact RdBu-matched colormap by default, or active theme cmap/palette."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        return plt.get_cmap(env_cmap), True
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("nma_theme_div", pal, N=256), True
        return plt.get_cmap("viridis"), True

    # Default: exact 11-level RdBu matching the reference image (0 -> dark maroon, 1 -> dark navy)
    return plt.get_cmap("RdBu"), False


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, is_recolored = _resolve_colormap()
    line_color = "#111111"
    edge_color = "#111111"
    if is_recolored:
        # Subtle shift of connector/error line tint in theme-recolor mode keeps contrast strong
        line_color = cmap(0.88)

    # Extracted 11 discrete feature evaluation points ordered from high V (bottom-left) to low V (top-right)
    # Columns: x (observed AP), y (disentangled model AP), yerr (half-bar), cramer_v (0..1)
    data = np.array(
        [
            [0.5403, 0.5401, 0.0205, 1.00],
            [0.5773, 0.6774, 0.0420, 0.90],
            [0.6209, 0.8404, 0.0225, 0.80],
            [0.6898, 0.9165, 0.0110, 0.70],
            [0.7372, 0.9293, 0.0085, 0.60],
            [0.7977, 0.9337, 0.0085, 0.50],
            [0.8592, 0.9412, 0.0085, 0.40],
            [0.9051, 0.9422, 0.0085, 0.30],
            [0.9370, 0.9411, 0.0135, 0.20],
            [0.9570, 0.9435, 0.0125, 0.10],
            [0.9612, 0.9398, 0.0120, 0.00],
        ],
        dtype=float,
    )

    xs = data[:, 0]
    ys = data[:, 1]
    yerrs = data[:, 2]
    vs = data[:, 3]

    # Sample 11 discrete color stops from the active colormap
    discrete_colors = cmap(np.linspace(0.0, 1.0, 11))
    discrete_cmap = mcolors.ListedColormap(discrete_colors)
    norm = mcolors.Normalize(vmin=0.0, vmax=1.0)

    # Match reference image aspect ratio (545 x 553, AR = 0.986)
    fig = plt.figure(figsize=(5.45, 5.53), facecolor="#FFFFFF")
    # Square plot box matching pixel coordinates [119..486] / 545, [100..467] / 553
    ax = fig.add_axes([0.218, 0.181, 0.673, 0.663])
    ax.set_facecolor("#FFFFFF")

    # 1. Connecting dashed trajectory (underneath error bars and markers)
    ax.plot(
        xs,
        ys,
        linestyle=(0, (4.3, 3.6)),
        linewidth=1.18,
        color=line_color,
        zorder=1,
        solid_capstyle="butt",
    )

    # 2. Vertical error bars (no end caps)
    ax.errorbar(
        xs,
        ys,
        yerr=yerrs,
        fmt="none",
        ecolor=line_color,
        elinewidth=1.18,
        capsize=0,
        zorder=2,
    )

    # 3. Scatter markers drawn from low V -> high V so crimson (V=0.1) sits in front of maroon (V=0.0)
    order = np.argsort(vs)
    for idx in order:
        ax.scatter(
            xs[idx],
            ys[idx],
            s=102,
            color=[cmap(vs[idx])],
            edgecolors=edge_color,
            linewidths=1.05,
            zorder=3.0 + 0.01 * vs[idx],
        )

    # Axes bounds, ticks, spines
    ax.set_xlim(0.50, 1.00)
    ax.set_ylim(0.50, 1.00)
    ticks = np.array([0.50, 0.60, 0.70, 0.80, 0.90, 1.00])
    tick_labels = [f"{t:.2f}" for t in ticks]
    ax.set_xticks(ticks)
    ax.set_xticklabels(tick_labels, fontsize=11.8, color="#111111")
    ax.set_yticks(ticks)
    ax.set_yticklabels(tick_labels, fontsize=11.8, color="#111111")

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=1.15,
        color="#111111",
        pad=3.8,
        top=False,
        right=False,
    )

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.15)

    # Localized & domain-desensitized labels and title
    ax.set_xlabel("平均精度 - 观测基准", fontsize=12.6, color="#111111", labelpad=8.5)
    ax.set_ylabel("平均精度 - 深度解析模型", fontsize=12.6, color="#111111", labelpad=9.0)
    ax.set_title("离散特征解耦性能", fontsize=13.6, color="#111111", pad=9.5, fontweight="normal")

    # Panel identifier "E" in upper-left margin
    fig.text(
        0.072,
        0.928,
        "E",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Inset horizontal colorbar (11 discrete RdBu bands) inside lower-right of axes
    cax = ax.inset_axes([0.672, 0.112, 0.296, 0.050])
    sm = plt.cm.ScalarMappable(cmap=discrete_cmap, norm=norm)
    sm.set_array([])
    grad = np.linspace(0.0, 1.0, 11).reshape(1, 11)
    cax.imshow(
        grad,
        aspect="auto",
        cmap=discrete_cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        extent=[0.0, 1.0, 0.0, 1.0],
    )
    cax.set_yticks([])
    cax.set_xticks([0.05, 0.95])
    cax.set_xticklabels(["0", "1"], fontsize=11.0, color="#111111")
    cax.tick_params(axis="x", which="major", length=0, pad=3.5, top=False, bottom=True)
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.0)
    cax.set_title("克莱姆系数 $V$", fontsize=11.0, color="#111111", pad=5.5, fontweight="normal")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
