import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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


def _hex_to_rgb01(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _darken(hx: str, factor: float = 0.55) -> tuple[float, float, float]:
    rgb = _hex_to_rgb01(hx) * factor
    return tuple(np.clip(rgb, 0.0, 1.0))


def _generate_volcano_data(seed: int = 20260878):
    rng = np.random.default_rng(seed)

    # Simulate realistic two-group differential signal statistics (t-test structure)
    # so the lower envelope forms the exact crisp V-shaped funnel meeting at (0, 0).
    df = 10

    def sample_branch(n: int, side: str, scale: float, tail_prob: float, tail_scale: float):
        # Effect sizes: heavily concentrated core + smoothly decaying exponential tail
        is_tail = rng.random(n) < tail_prob
        core_mag = rng.gamma(shape=1.25, scale=scale, size=n)
        tail_mag = rng.exponential(scale=tail_scale, size=n) + 0.55
        mag = np.where(is_tail, tail_mag, core_mag)
        x = -mag if side == "neg" else mag

        # Standard errors produce the sharp t-test funnel with organic sparse outer wings
        se = rng.uniform(0.50, 1.28, size=n)
        low_var = rng.random(n) < 0.14
        se = np.where(low_var, se * rng.uniform(0.50, 0.85, size=n), se)

        t_stat = np.abs(x) / se
        p_val = 2.0 * stats.t.sf(t_stat, df=df)
        y = -np.log10(np.clip(p_val, 1e-12, 1.0))

        keep = (y > 0.015) & (y < 4.10) & (x > -3.55) & (x < 7.20)
        return x[keep], y[keep]

    # Dense symmetric inner cone hugging x = ±1 up to y ~ 2.6
    x_l_core, y_l_core = sample_branch(2600, "neg", scale=0.29, tail_prob=0.055, tail_scale=0.58)
    x_r_core, y_r_core = sample_branch(3100, "pos", scale=0.33, tail_prob=0.075, tail_scale=0.82)

    # Extra dense base near (0, 0) to reproduce the tight crisp V-shaped stem
    n_stem = 1400
    x_stem = rng.normal(0.0, 0.36, size=n_stem)
    se_stem = rng.uniform(0.68, 1.28, size=n_stem)
    y_stem = -np.log10(np.clip(2.0 * stats.t.sf(np.abs(x_stem) / se_stem, df=df), 1e-12, 1.0))
    m_stem = (y_stem > 0.0) & (y_stem < 2.15) & (np.abs(x_stem) < 1.25)
    x_stem, y_stem = x_stem[m_stem], y_stem[m_stem]

    # Thin tapering mid-flank points (avoiding boxy/rectangular cloud edges)
    n_l_flank = 150
    x_lf = -(0.65 + rng.exponential(scale=0.52, size=n_l_flank))
    se_lf = rng.uniform(0.55, 1.25, size=n_l_flank)
    y_lf = -np.log10(np.clip(2.0 * stats.t.sf(np.abs(x_lf) / se_lf, df=df), 1e-12, 1.0))
    m_lf = (y_lf > 0.55) & (y_lf < 3.10) & (x_lf > -2.85)
    x_lf, y_lf = x_lf[m_lf], y_lf[m_lf]

    n_r_flank = 195
    x_rf = 0.65 + rng.exponential(scale=0.72, size=n_r_flank)
    se_rf = rng.uniform(0.55, 1.30, size=n_r_flank)
    y_rf = -np.log10(np.clip(2.0 * stats.t.sf(np.abs(x_rf) / se_rf, df=df), 1e-12, 1.0))
    m_rf = (y_rf > 0.55) & (y_rf < 3.45) & (x_rf < 4.20)
    x_rf, y_rf = x_rf[m_rf], y_rf[m_rf]

    # Outer silhouette anchor points closely matching the reference scatter pattern
    left_outliers = np.array(
        [
            [-3.42, 2.47],
            [-3.43, 1.98],
            [-3.38, 1.75],
            [-3.13, 1.95],
            [-2.78, 1.58],
            [-2.62, 2.18],
            [-2.67, 2.06],
            [-2.47, 2.63],
            [-2.47, 3.68],
            [-2.35, 3.20],
            [-1.88, 4.02],
            [-1.56, 3.72],
            [-1.54, 3.54],
            [-1.42, 3.41],
            [-1.14, 3.46],
            [-1.08, 3.25],
            [-1.85, 2.71],
            [-1.84, 2.24],
            [-2.46, 1.32],
            [-2.14, 1.06],
            [-1.76, 0.74],
            [-0.87, 2.95],
            [0.00, 0.01],
        ]
    )

    right_outliers = np.array(
        [
            [1.14, 3.93],
            [1.11, 3.80],
            [1.08, 3.43],
            [1.18, 3.28],
            [1.31, 3.19],
            [2.04, 3.87],
            [2.33, 3.80],
            [2.45, 4.05],
            [3.27, 4.11],
            [2.08, 3.52],
            [2.20, 3.39],
            [2.34, 3.43],
            [2.32, 3.35],
            [2.13, 3.30],
            [2.10, 3.22],
            [1.81, 3.22],
            [1.88, 3.04],
            [2.90, 2.47],
            [3.09, 2.47],
            [3.13, 2.89],
            [3.18, 3.06],
            [3.42, 2.66],
            [3.41, 2.58],
            [3.77, 2.51],
            [3.98, 3.25],
            [3.99, 2.80],
            [3.92, 2.16],
            [4.36, 2.18],
            [4.43, 3.68],
            [4.52, 3.45],
            [4.62, 3.55],
            [4.72, 3.39],
            [4.59, 2.39],
            [4.90, 2.38],
            [5.15, 3.21],
            [5.45, 2.72],
            [6.28, 3.44],
            [6.89, 2.95],
            [3.51, 1.46],
            [3.14, 1.99],
            [2.91, 1.89],
            [2.75, 1.39],
            [2.65, 1.35],
            [2.60, 1.66],
            [2.49, 1.78],
            [2.22, 1.59],
            [1.99, 1.14],
            [1.82, 0.90],
            [1.56, 0.81],
        ]
    )

    x_all = np.concatenate([x_l_core, x_r_core, x_stem, x_lf, x_rf, left_outliers[:, 0], right_outliers[:, 0]])
    y_all = np.concatenate([y_l_core, y_r_core, y_stem, y_lf, y_rf, left_outliers[:, 1], right_outliers[:, 1]])

    # Thin outer upper flanks slightly so right side breathes cleanly like the original
    keep_prob = np.ones_like(x_all)
    n_anchors = len(left_outliers) + len(right_outliers)
    is_sim = np.arange(len(x_all)) < (len(x_all) - n_anchors)
    keep_prob[is_sim & (x_all < -1.55) & (y_all > 1.30)] = 0.48
    keep_prob[is_sim & (x_all > 1.75) & (y_all > 2.05)] = 0.36
    keep_prob[is_sim & (x_all > 2.65) & (y_all > 1.55)] = 0.30
    mask = rng.random(len(x_all)) < keep_prob
    x_all = x_all[mask]
    y_all = y_all[mask]

    # Sort by ascending y so higher points layer cleanly above dense base
    order = np.argsort(y_all)
    x_all, y_all = x_all[order], y_all[order]

    # Empirical lower funnel curve matching reference silhouette
    lower_bound = 0.35 * (np.abs(x_all) ** 1.15)
    y_keep = y_all >= (lower_bound - 0.04)
    x_all, y_all = x_all[y_keep], y_all[y_keep]

    # Highlighted significant outlier signals (desensitized Chinese labels)
    highlights = [
        {"x": 1.62, "y": 4.50, "label": "特征M1", "dx": 0.36, "dy": 0.20, "ha": "center", "va": "bottom"},
        {"x": 2.25, "y": 4.40, "label": "因子F2", "dx": 0.30, "dy": 0.02, "ha": "left", "va": "center"},
        {"x": 4.58, "y": 4.38, "label": "模块H4", "dx": 0.04, "dy": 0.20, "ha": "left", "va": "bottom"},
        {"x": 7.21, "y": 4.37, "label": "信号S3", "dx": 0.02, "dy": -0.20, "ha": "right", "va": "top"},
    ]

    return x_all, y_all, highlights


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))

    env_palette = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(env_palette or env_custom)

    # Exact reference colors by default
    bulk_fill = "#909090"
    bulk_edge = "#111111"
    hi_fill = "#E42504"
    hi_edge = "#0A0A0A"
    line_color = "#111111"
    use_cmap = False
    cmap_obj = None

    if env_cmap:
        cmap_obj = plt.get_cmap(env_cmap)
        use_cmap = True
        hi_fill = cmap_obj(0.92)
        hi_edge = "#111111"
        line_color = cmap_obj(0.15)
    elif recolor_mode:
        pal = get_palette("auto")
        if len(pal) >= 2:
            hi_fill = pal[0]
            bulk_fill = pal[1]
            bulk_edge = _darken(pal[1], 0.45)
            hi_edge = _darken(pal[0], 0.40)
            line_color = _darken(pal[2], 0.65) if len(pal) >= 3 else "#222222"
        elif len(pal) == 1:
            hi_fill = pal[0]
            bulk_fill = pal[0]
            bulk_edge = _darken(pal[0], 0.45)

    x_all, y_all, highlights = _generate_volcano_data()

    # Exact aspect ratio matching 1093x783 (AR = 1.396)
    fig = plt.figure(figsize=(7.60, 5.44), facecolor="#FFFFFF")
    ax = fig.add_axes([0.155, 0.165, 0.800, 0.750])
    ax.set_facecolor("#FFFFFF")

    # Threshold lines
    y_thr = 4.32
    ax.axvline(0.0, color=line_color, linestyle="-", linewidth=0.85, zorder=1)
    ax.axvline(-1.0, color=line_color, linestyle=(0, (4.5, 3.2)), linewidth=1.10, zorder=1)
    ax.axvline(1.0, color=line_color, linestyle=(0, (4.5, 3.2)), linewidth=1.10, zorder=1)
    ax.axhline(y_thr, color=line_color, linestyle=(0, (4.5, 3.2)), linewidth=1.10, zorder=1)

    # Dense grey volcano points with crisp dark outlines
    if use_cmap and cmap_obj is not None:
        norm_vals = np.clip(y_all / 4.3, 0.0, 1.0)
        ax.scatter(
            x_all,
            y_all,
            s=27,
            c=norm_vals,
            cmap=cmap_obj,
            vmin=0.0,
            vmax=1.0,
            edgecolors="#222222",
            linewidths=0.62,
            zorder=2,
            rasterized=False,
        )
    else:
        ax.scatter(
            x_all,
            y_all,
            s=27,
            c=bulk_fill,
            edgecolors=bulk_edge,
            linewidths=0.66,
            zorder=2,
            rasterized=False,
        )

    # Highlighted outlier points (larger red circles above dashed line)
    hx = [h["x"] for h in highlights]
    hy = [h["y"] for h in highlights]
    ax.scatter(
        hx,
        hy,
        s=155,
        c=[hi_fill] * len(highlights),
        edgecolors=hi_edge,
        linewidths=0.95,
        zorder=4,
    )

    # Crisp localized annotations with generous clearance
    for h in highlights:
        ax.text(
            h["x"] + h["dx"],
            h["y"] + h["dy"],
            h["label"],
            fontsize=11.5,
            color="#111111",
            ha=h["ha"],
            va=h["va"],
            fontweight="normal",
            zorder=5,
        )

    # Limits & ticks
    ax.set_xlim(-4.0, 8.0)
    ax.set_ylim(0.0, 5.0)
    ax.set_xticks([-4, -2, 0, 2, 4, 6, 8])
    ax.set_yticks([0, 1, 2, 3, 4, 5])

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=6.5,
        width=0.9,
        color="#111111",
        labelsize=11.5,
        pad=6,
    )

    # Full 4-sided Nature-style frame
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    # Chinese-localized & domain-desensitized axis titles
    ax.set_xlabel(r"$-\log$(变化倍数)", fontsize=12.5, color="#111111", labelpad=8)
    ax.set_ylabel(r"$-\log$($P$ 值)", fontsize=12.5, color="#111111", labelpad=8)

    # Top-left bold panel letter 'a'
    fig.text(0.045, 0.942, "a", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="top")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.26, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
