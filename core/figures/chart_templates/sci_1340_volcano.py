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


def _resolve_colors():
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "mode": "cmap",
            "cmap": cmap,
            "neutral": None,
            "up": cmap(0.92),
            "down": cmap(0.12),
            "line": cmap(0.55),
            "leader": "#111111",
            "text": "#111111",
        }

    if pal_env:
        pal = list(get_palette("auto"))
        if not pal:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        col_up = pal[0]
        col_down = pal[1 % len(pal)]
        col_neutral = pal[2 % len(pal)]
        col_line = pal[3 % len(pal)]
        return {
            "mode": "palette",
            "cmap": None,
            "neutral": col_neutral,
            "up": col_up,
            "down": col_down,
            "line": col_line,
            "leader": col_up,
            "text": "#111111",
        }

    return {
        "mode": "default",
        "cmap": None,
        "neutral": "#808080",
        "up": "#8C1515",
        "down": "#0B5394",
        "line": "#000000",
        "leader": "#000000",
        "text": "#000000",
    }


def _generate_volcano_data():
    rng = np.random.default_rng(20260882)

    # 1. Tight base cone pinned near (0, 0), matching the exact slender funnel shape
    n_base = 1100
    y_base = rng.beta(1.12, 3.05, size=n_base) * 1.18
    # Two slight lateral lobes create the characteristic central notch above y~0.35
    side = rng.choice([-1.0, 1.0], size=n_base, p=[0.46, 0.54])
    spread = 0.011 + 0.056 * (y_base ** 0.78)
    center_shift = side * (0.008 + 0.032 * np.clip(y_base - 0.14, 0.0, 1.2) ** 0.72)
    x_base = center_shift + rng.normal(0.0, 1.0, size=n_base) * spread * 0.52

    # 2. Inner bottom fill near (0, 0) so apex is dense and crisp
    n_apex = 580
    y_apex = rng.exponential(scale=0.13, size=n_apex)
    y_apex = np.clip(y_apex, 0.01, 0.58)
    x_apex = rng.normal(0.0, 1.0, size=n_apex) * (0.010 + 0.048 * y_apex)

    # 3. Left & right mid-elevation lobes (tapered sharply above y=1.3)
    n_left_lobe = 135
    y_ll = rng.uniform(0.42, 2.30, size=n_left_lobe)
    y_ll = 0.42 + ((y_ll - 0.42) / 1.88) ** 2.25 * 1.88
    x_ll = rng.normal(-0.070, 0.034, size=n_left_lobe)
    x_ll = np.clip(x_ll, -0.235, -0.025)

    n_right_lobe = 150
    y_rl = rng.uniform(0.40, 2.40, size=n_right_lobe)
    y_rl = 0.40 + ((y_rl - 0.40) / 2.00) ** 2.25 * 2.00
    x_rl = rng.normal(0.076, 0.036, size=n_right_lobe)
    x_rl = np.clip(x_rl, 0.022, 0.235)

    # 4. Sparse neutral scatter outside the core lobes (still non-significant)
    n_wide = 38
    y_wide = rng.uniform(0.25, 1.24, size=n_wide)
    side_w = rng.choice([-1.0, 1.0], size=n_wide, p=[0.5, 0.5])
    x_wide = side_w * rng.uniform(0.11, 0.238, size=n_wide)

    # Keep central cloud strictly below significance threshold outside [-0.25, 0.25]
    x_cloud = np.concatenate([x_base, x_apex, x_ll, x_rl, x_wide])
    y_cloud = np.concatenate([y_base, y_apex, y_ll, y_rl, y_wide])

    # Manual characteristic neutral outliers matching the reference image silhouette
    outliers_x = np.array([
        -0.452, -0.356, -0.298, -0.270, -0.245, -0.236, -0.228, -0.215,
        -0.195, -0.176, -0.168, -0.155, -0.142, -0.128, -0.088, -0.068,
        -0.056, -0.048, -0.036, 0.055, 0.072, 0.092, 0.115, 0.138,
        0.162, 0.188, 0.212, 0.232, 0.246, 0.280, 0.362,
        -0.132, -0.115, 0.066, 0.082, 0.098, 0.145,
    ])
    outliers_y = np.array([
        1.06, 0.33, 0.81, 1.08, 1.18, 1.72, 1.98, 1.78,
        1.56, 2.02, 1.44, 1.24, 2.34, 3.82, 4.08, 2.36,
        2.52, 2.21, 1.96, 2.22, 2.48, 2.42, 1.98, 2.86,
        3.74, 1.62, 2.33, 1.68, 1.22, 0.72, 1.25,
        2.28, 2.15, 2.08, 1.88, 2.14, 1.48,
    ])

    x_neutral = np.concatenate([x_cloud, outliers_x])
    y_neutral = np.concatenate([y_cloud, outliers_y])

    # Remove any accidental neutral points inside significant quadrants
    y_thr = -np.log10(0.05)  # 1.30103
    x_thr = 0.25
    sig_mask = (np.abs(x_neutral) >= x_thr) & (y_neutral >= y_thr)
    x_neutral = x_neutral[~sig_mask]
    y_neutral = y_neutral[~sig_mask]

    # Exact significant left (blue) points
    x_down = np.array([-0.474, -0.391, -0.310, -0.298])
    y_down = np.array([2.04, 1.39, 2.17, 1.56])

    # Exact significant right (red) points
    x_up = np.array([0.398, 0.382, 0.388, 0.262, 0.278, 0.251])
    y_up = np.array([4.52, 4.13, 3.16, 3.65, 1.61, 1.33])

    return x_neutral, y_neutral, x_down, y_down, x_up, y_up, x_thr, y_thr


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    x_neutral, y_neutral, x_down, y_down, x_up, y_up, x_thr, y_thr = _generate_volcano_data()

    fig = plt.figure(figsize=(5.35, 4.90), facecolor="#FFFFFF")
    ax = fig.add_axes([0.19, 0.23, 0.75, 0.655])
    ax.set_facecolor("#FFFFFF")

    # Neutral scatter cloud
    if colors["mode"] == "cmap":
        vals = np.clip(0.28 + 0.55 * (y_neutral / 4.2) + 0.17 * (np.abs(x_neutral) / 0.5), 0.15, 0.85)
        ax.scatter(
            x_neutral,
            y_neutral,
            c=vals,
            cmap=colors["cmap"],
            vmin=0.0,
            vmax=1.0,
            s=4.5,
            marker="o",
            edgecolors="none",
            alpha=0.92,
            zorder=2,
            rasterized=False,
        )
    else:
        ax.scatter(
            x_neutral,
            y_neutral,
            color=colors["neutral"],
            s=4.5,
            marker="o",
            edgecolors="none",
            alpha=0.95,
            zorder=2,
            rasterized=False,
        )

    # Threshold dashed lines
    dash_kw = dict(color=colors["line"], linewidth=1.35, linestyle=(0, (4.3, 3.1)), zorder=3)
    ax.axhline(y_thr, **dash_kw)
    ax.axvline(-x_thr, **dash_kw)
    ax.axvline(x_thr, **dash_kw)

    # Significant points (left: down, right: up)
    ax.scatter(
        x_down,
        y_down,
        color=colors["down"],
        s=11.0,
        marker="o",
        edgecolors="none",
        zorder=4,
    )
    ax.scatter(
        x_up,
        y_up,
        color=colors["up"],
        s=11.0,
        marker="o",
        edgecolors="none",
        zorder=4,
    )

    # Desensitized Chinese annotations for the 4 highlighted features
    annotations = [
        {
            "label": "特征 B",
            "xy": (0.382, 4.13),
            "xytext": (0.155, 5.16),
            "ha": "right",
            "va": "bottom",
            "pad": 0.03,
        },
        {
            "label": "特征 A",
            "xy": (0.398, 4.52),
            "xytext": (0.435, 4.86),
            "ha": "left",
            "va": "bottom",
            "pad": 0.03,
        },
        {
            "label": "指标 D",
            "xy": (0.262, 3.65),
            "xytext": (0.205, 4.02),
            "ha": "right",
            "va": "top",
            "pad": 0.03,
        },
        {
            "label": "特征 C",
            "xy": (0.388, 3.16),
            "xytext": (0.455, 3.92),
            "ha": "left",
            "va": "bottom",
            "pad": 0.03,
        },
    ]

    for ann in annotations:
        ax.annotate(
            ann["label"],
            xy=ann["xy"],
            xytext=ann["xytext"],
            ha=ann["ha"],
            va=ann["va"],
            fontsize=11.8,
            fontweight="normal",
            color=colors["text"],
            arrowprops=dict(
                arrowstyle="-",
                color=colors["leader"],
                linewidth=0.95,
                shrinkA=2.0,
                shrinkB=2.8,
            ),
            bbox=dict(
                boxstyle=f"square,pad={ann['pad']}",
                facecolor="#FFFFFF",
                edgecolor="none",
                alpha=0.88,
            ),
            zorder=5,
        )

    # Axes limits, ticks, and spines
    ax.set_xlim(-1.10, 1.10)
    ax.set_ylim(-0.26, 5.75)
    ax.set_xticks([-1, 0, 1])
    ax.set_yticks([0, 2, 4])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(axis="both", which="major", direction="out", length=4.6, width=1.0, colors="#000000", labelsize=13.5, pad=6)

    # Axis labels (mathtext + localized desensitized subtitle)
    ax.set_ylabel(r"$-\log_{10}[P]$", fontsize=14.0, color="#000000", labelpad=8)
    ax.set_xlabel(r"$\log_{2}[\mathrm{FC}]$" + "\n(扰动工况 1.0)", fontsize=13.5, color="#000000", labelpad=8, linespacing=1.35)

    # Bold Nature-style panel letter 'd'
    fig.text(0.068, 0.892, "d", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="baseline")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
