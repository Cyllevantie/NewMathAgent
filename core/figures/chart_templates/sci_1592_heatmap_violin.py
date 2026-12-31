import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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


def resolve_colors(n: int = 6) -> list[str]:
    default_colors = [
        "#52A675",
        "#8AC926",
        "#C5CA30",
        "#1982C4",
        "#FFCA3A",
        "#FF924C",
    ]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_name and not (pal_name or custom_colors):
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.12, 0.88, n)
        return [matplotlib.colors.to_hex(cmap(v)) for v in vals]
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    return default_colors[:n]


def build_violin_profile(
    y_grid: np.ndarray,
    skirt_w: float,
    skirt_sigma: float,
    lobe_w: float,
    modes: list[tuple[float, float, float]],
    y_cap: float,
    shoulder_noise: tuple[float, float, float] | None = None,
    needle_only: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Build a smooth zero-inflated KDE-style density profile normalized to max=1."""
    mask = y_grid <= y_cap
    y_out = y_grid[mask]

    # Plump flat-bottomed zero-inflation skirt (matching Seurat bounded KDE)
    skirt = skirt_w * np.exp(-0.5 * (y_out / skirt_sigma) ** 2)

    if needle_only:
        stem = np.where(y_out <= y_cap, 0.011, 0.0)
        d_out = np.maximum(skirt, stem)
        d_out[-1] = 0.0
        return y_out, d_out

    lobe = np.zeros_like(y_out, dtype=float)
    for w, mu, sig in modes:
        lobe += w * np.exp(-0.5 * ((y_out - mu) / sig) ** 2)
    lobe_max = max(lobe.max(), 1e-12)
    lobe = lobe / lobe_max

    if shoulder_noise is not None:
        amp, freq, phase = shoulder_noise
        mod = 1.0 + amp * np.sin(freq * y_out + phase)
        lobe *= np.clip(mod, 0.86, 1.14)
        lobe = lobe / max(lobe.max(), 1e-12)

    # Smooth taper to crisp tip at y_cap (matching real bounded KDE tails)
    taper_start = max(y_cap - 0.58, 0.0)
    taper_mask = y_out > taper_start
    if np.any(taper_mask):
        t = (y_cap - y_out[taper_mask]) / max(y_cap - taper_start, 1e-6)
        lobe[taper_mask] *= np.clip(t, 0.0, 1.0) ** 0.72

    lobe *= lobe_w
    d_out = np.maximum(skirt, lobe)

    # Smooth narrow neck linking zero skirt and upper lobe
    if modes:
        upper_peak_mu = max(m[1] for m in modes)
        stem_mask = (y_out >= 0.0) & (y_out <= upper_peak_mu)
        d_out[stem_mask] = np.maximum(d_out[stem_mask], 0.018)

    d_out[-1] = 0.0
    return y_out, d_out


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    row_labels = [
        "基准信号",
        "响应信号",
        "稳态特征",
        "耦合特征",
        "核心特征",
        "门控信号",
        "边缘信号",
        "增益特征",
        "终端信号",
    ]
    col_labels = ["稳态基准", "工况A", "工况B", "工况C", "工况D", "工况E"]
    colors = resolve_colors(len(col_labels))

    # Each cell: (skirt_w, skirt_sigma, lobe_w, [(w, mu, sig), ...], y_cap, shoulder_noise, needle_only)
    # Directly calibrated against reference d09147.png row-by-row, column-by-column
    specs = [
        # 0: 基准信号 (full-width upper lobe ~3.1-3.8, small subtle y=0 flare)
        [
            (0.28, 0.16, 1.00, [(0.74, 3.30, 0.60), (0.26, 2.55, 0.56)], 5.10, (0.04, 4.2, 0.4), False),
            (0.32, 0.17, 1.00, [(0.68, 3.52, 0.58), (0.32, 2.72, 0.52)], 4.88, (0.05, 5.0, 1.1), False),
            (0.22, 0.15, 0.96, [(0.72, 3.35, 0.56), (0.28, 2.60, 0.50)], 5.05, (0.04, 4.6, 0.8), False),
            (0.26, 0.16, 0.98, [(0.76, 3.05, 0.54), (0.24, 2.35, 0.48)], 4.62, (0.04, 4.8, 0.2), False),
            (0.14, 0.14, 1.00, [(0.75, 3.70, 0.58), (0.25, 2.98, 0.48)], 5.15, (0.03, 4.5, 1.0), False),
            (0.14, 0.14, 0.96, [(0.74, 3.30, 0.52), (0.26, 2.62, 0.50)], 4.92, (0.05, 5.2, 0.6), False),
        ],
        # 1: 响应信号 (broad upper lobe + distinct wide flat y=0 skirt across all cols)
        [
            (0.95, 0.21, 0.78, [(0.65, 2.95, 0.66), (0.35, 2.38, 0.52)], 4.95, (0.05, 5.2, 0.3), False),
            (0.92, 0.21, 1.00, [(0.62, 3.02, 0.64), (0.38, 2.48, 0.48)], 4.72, (0.04, 4.9, 1.2), False),
            (0.90, 0.21, 0.96, [(0.64, 2.95, 0.62), (0.36, 2.38, 0.48)], 4.72, (0.04, 4.6, 0.5), False),
            (0.95, 0.23, 0.78, [(0.58, 2.48, 0.64), (0.42, 1.98, 0.50)], 4.85, (0.05, 5.0, 0.9), False),
            (0.68, 0.19, 1.00, [(0.68, 3.12, 0.60), (0.32, 2.60, 0.46)], 4.72, (0.03, 4.5, 0.2), False),
            (0.94, 0.22, 0.80, [(0.60, 2.65, 0.62), (0.40, 2.15, 0.48)], 4.48, (0.06, 5.8, 1.0), False),
        ],
        # 2: 稳态特征 (wide flat y=0 skirt + slim rounded teardrop ~2.1-2.5)
        [
            (0.98, 0.22, 0.18, [(1.00, 2.15, 0.55)], 4.55, (0.04, 5.0, 0.2), False),
            (0.98, 0.22, 0.30, [(1.00, 2.45, 0.50)], 4.32, (0.04, 4.8, 0.7), False),
            (0.98, 0.22, 0.24, [(1.00, 2.25, 0.52)], 4.12, (0.03, 4.5, 1.1), False),
            (0.98, 0.22, 0.19, [(1.00, 2.20, 0.54)], 3.88, (0.04, 5.2, 0.4), False),
            (0.98, 0.22, 0.24, [(1.00, 2.38, 0.52)], 4.32, (0.03, 4.7, 0.9), False),
            (0.98, 0.22, 0.20, [(1.00, 2.12, 0.52)], 4.25, (0.04, 5.1, 0.1), False),
        ],
        # 3: 耦合特征 (prominent flat y=0 skirt + plump rounded diamond lobe ~2.0-3.1)
        [
            (0.96, 0.21, 0.44, [(1.00, 2.40, 0.62)], 4.65, (0.04, 5.0, 0.3), False),
            (0.84, 0.20, 0.84, [(1.00, 2.75, 0.60)], 4.62, (0.04, 4.7, 0.9), False),
            (0.96, 0.22, 0.58, [(1.00, 2.32, 0.60)], 4.52, (0.05, 5.3, 0.5), False),
            (0.96, 0.22, 0.46, [(1.00, 2.15, 0.62)], 4.48, (0.04, 4.9, 1.2), False),
            (0.76, 0.20, 0.94, [(1.00, 3.05, 0.60)], 4.95, (0.04, 4.6, 0.2), False),
            (0.96, 0.22, 0.56, [(1.00, 2.30, 0.62)], 4.52, (0.05, 5.2, 0.8), False),
        ],
        # 4: 核心特征 (very full upper lobe + clear flat bottom flare)
        [
            (0.82, 0.21, 0.68, [(1.00, 2.65, 0.64)], 4.80, (0.04, 4.8, 0.5), False),
            (0.72, 0.20, 0.98, [(1.00, 2.85, 0.64)], 5.00, (0.04, 4.6, 1.0), False),
            (0.78, 0.20, 0.92, [(1.00, 2.70, 0.64)], 4.85, (0.04, 5.1, 0.2), False),
            (0.86, 0.22, 0.78, [(1.00, 2.45, 0.62)], 4.62, (0.04, 4.7, 0.7), False),
            (0.70, 0.20, 0.96, [(1.00, 2.82, 0.62)], 4.78, (0.03, 4.9, 0.4), False),
            (0.78, 0.21, 0.96, [(1.00, 2.55, 0.62)], 4.58, (0.04, 5.0, 1.1), False),
        ],
        # 5: 门控信号 (full upper lobe in cols 1/2/5, slightly narrower in cols 0/3/4)
        [
            (0.92, 0.22, 0.64, [(1.00, 2.68, 0.62)], 4.68, (0.04, 4.9, 0.3), False),
            (0.72, 0.20, 1.00, [(1.00, 2.85, 0.64)], 4.95, (0.04, 4.7, 0.8), False),
            (0.78, 0.20, 0.94, [(1.00, 2.75, 0.62)], 4.95, (0.03, 5.0, 1.0), False),
            (0.96, 0.24, 0.48, [(1.00, 2.15, 0.64)], 4.28, (0.04, 4.8, 0.2), False),
            (0.92, 0.22, 0.66, [(1.00, 2.50, 0.60)], 4.48, (0.04, 5.2, 0.6), False),
            (0.84, 0.21, 0.86, [(1.00, 2.58, 0.64)], 4.78, (0.05, 4.6, 0.9), False),
        ],
        # 6: 边缘信号 (signature sparse row: cols 1, 2, 3 are vertical needles!)
        [
            (0.98, 0.21, 0.14, [(1.00, 2.02, 0.50)], 4.65, (0.03, 5.0, 0.2), False),
            (0.98, 0.18, 0.00, [], 4.18, None, True),
            (0.98, 0.18, 0.00, [], 4.12, None, True),
            (0.98, 0.18, 0.00, [], 3.55, None, True),
            (0.96, 0.22, 0.34, [(1.00, 2.22, 0.52)], 4.42, (0.04, 4.8, 0.7), False),
            (0.98, 0.22, 0.22, [(1.00, 1.78, 0.50)], 3.72, (0.04, 5.2, 0.3), False),
        ],
        # 7: 增益特征 (wide flat y=0 skirt + clear rounded diamond lobe across all 6 cols)
        [
            (0.98, 0.22, 0.30, [(1.00, 2.05, 0.56)], 4.55, (0.04, 4.9, 0.4), False),
            (0.96, 0.22, 0.36, [(1.00, 2.25, 0.54)], 4.38, (0.03, 4.7, 0.9), False),
            (0.96, 0.22, 0.68, [(1.00, 2.30, 0.58)], 4.55, (0.04, 5.1, 0.2), False),
            (0.96, 0.24, 0.54, [(1.00, 2.05, 0.60)], 4.42, (0.04, 4.8, 1.0), False),
            (0.96, 0.22, 0.42, [(1.00, 2.25, 0.56)], 4.42, (0.04, 5.0, 0.5), False),
            (0.98, 0.22, 0.34, [(1.00, 1.85, 0.56)], 4.28, (0.05, 5.2, 0.8), False),
        ],
        # 8: 终端信号 (signature sparse row: cols 1, 3 are vertical needles!)
        [
            (0.98, 0.21, 0.14, [(1.00, 1.98, 0.50)], 4.42, (0.03, 4.9, 0.3), False),
            (0.98, 0.18, 0.00, [], 4.22, None, True),
            (0.98, 0.21, 0.18, [(1.00, 2.05, 0.48)], 4.42, (0.03, 5.1, 0.7), False),
            (0.98, 0.18, 0.00, [], 4.18, None, True),
            (0.98, 0.21, 0.26, [(1.00, 2.15, 0.52)], 4.22, (0.04, 4.8, 0.2), False),
            (0.98, 0.21, 0.14, [(1.00, 1.82, 0.48)], 4.22, (0.03, 5.0, 0.9), False),
        ],
    ]

    n_rows = len(row_labels)
    n_cols = len(col_labels)
    y_grid = np.linspace(0.0, 5.3, 360)
    half_width = 0.455

    # Tuned so tight-saved output matches orig AR=1.803 closely
    fig_w, fig_h = 10.9, 6.50
    fig, axes = plt.subplots(
        n_rows,
        1,
        figsize=(fig_w, fig_h),
        sharex=True,
        gridspec_kw={"hspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.088, right=0.880, top=0.904, bottom=0.118, hspace=0.0)

    for r in range(n_rows):
        ax = axes[r]
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(-0.56, n_cols - 0.44)
        ax.set_ylim(0.0, 5.32)

        for c in range(n_cols):
            sk_w, sk_sig, lb_w, modes, y_cap, noise, is_needle = specs[r][c]
            yv, dv = build_violin_profile(
                y_grid=y_grid,
                skirt_w=sk_w,
                skirt_sigma=sk_sig,
                lobe_w=lb_w,
                modes=modes,
                y_cap=y_cap,
                shoulder_noise=noise,
                needle_only=is_needle,
            )
            w_arr = dv * half_width
            xs = np.concatenate([c - w_arr, (c + w_arr)[::-1]])
            ys = np.concatenate([yv, yv[::-1]])
            poly = Polygon(
                np.column_stack([xs, ys]),
                closed=True,
                facecolor=colors[c],
                edgecolor="#000000",
                linewidth=1.30,
                joinstyle="round",
                zorder=3,
                clip_on=True,
            )
            ax.add_patch(poly)

            # For needle-only distributions draw an explicit crisp black vertical hairline
            if is_needle:
                ax.plot(
                    [c, c],
                    [0.0, y_cap],
                    color="#000000",
                    linewidth=1.30,
                    solid_capstyle="round",
                    zorder=4,
                )

        # Clean row borders: keep all 4 on top row, hide top spine on subsequent rows
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["left"].set_color("#000000")
        ax.spines["right"].set_linewidth(0.95)
        ax.spines["right"].set_color("#000000")
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["bottom"].set_color("#000000")
        if r == 0:
            ax.spines["top"].set_linewidth(0.95)
            ax.spines["top"].set_color("#000000")
        else:
            ax.spines["top"].set_visible(False)

        # Y ticks [0, 4] on every row with generous gap between rows
        ax.set_yticks([0.0, 4.0])
        ax.set_yticklabels(["0", "4"], fontsize=9.0, color="#111111")
        ax.tick_params(
            axis="y",
            which="both",
            length=3.5,
            width=0.9,
            color="#000000",
            pad=5,
            direction="out",
        )
        # Keep tick label "0" lifted slightly above the bottom border to match Nature spacing
        y_ticks_txt = ax.get_yticklabels()
        if y_ticks_txt:
            y_ticks_txt[0].set_verticalalignment("bottom")

        # X ticks only on the bottom row
        if r == n_rows - 1:
            ax.set_xticks(range(n_cols))
            ax.set_xticklabels(col_labels, fontsize=11.0, color="#111111")
            ax.tick_params(
                axis="x",
                which="both",
                length=3.8,
                width=0.9,
                color="#000000",
                pad=7,
                direction="out",
            )
        else:
            ax.tick_params(axis="x", which="both", length=0, labelbottom=False)

        # Right-side row label centered vertically in the row strip
        ax.text(
            1.016,
            0.5,
            row_labels[r],
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=11.5,
            color="#111111",
        )

    # Shared Y-axis label on left
    fig.text(
        0.044,
        0.511,
        "响应水平",
        rotation=90,
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    # Panel label "b" at top-left outside plot frame
    fig.text(
        0.040,
        0.922,
        "b",
        ha="left",
        va="top",
        fontsize=19.0,
        fontweight="bold",
        color="#000000",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
