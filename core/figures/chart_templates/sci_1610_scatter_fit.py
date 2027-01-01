import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator
from scipy.stats import spearmanr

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
    """Return colors for default reproduction or themed recolor mode."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            dot_a_color = pal[1]
            dot_b_color = pal[2]
        elif len(pal) == 2:
            dot_a_color = pal[1]
            dot_b_color = pal[0]
        else:
            dot_a_color = pal[0]
            dot_b_color = "#1F4E79"
        # Ensure strong visual separation from default red/black in recolor audit
        return {
            "dot_a": dot_a_color,
            "dot_b": dot_b_color,
            "text_a": dot_a_color,
            "text_b": dot_b_color,
            "alpha_a": 0.62,
            "alpha_b": 0.90,
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        dot_a_color = cmap(0.28)
        dot_b_color = cmap(0.82)
        return {
            "dot_a": dot_a_color,
            "dot_b": dot_b_color,
            "text_a": dot_a_color,
            "text_b": dot_b_color,
            "alpha_a": 0.62,
            "alpha_b": 0.90,
        }

    return {
        "dot_a": "#FC2929",
        "dot_b": "#000000",
        "text_a": "#FC2929",
        "text_b": "#000000",
        "alpha_a": 0.42,
        "alpha_b": 0.88,
    }


def _generate_data():
    """Generate two correlated datasets matching the original quantized layout."""
    rng = np.random.default_rng(20260916)

    # Discrete x-positions and point counts mimicking the vertical striping of dataset A
    x_cols = np.array([
        1.00, 1.12, 1.21, 1.35, 1.46, 1.56, 1.66, 1.76, 1.87, 1.97,
        2.06, 2.16, 2.28, 2.36, 2.46, 2.56, 2.67, 2.77, 2.87, 2.97,
        3.06, 3.17, 3.27, 3.37, 3.46, 3.55, 3.66, 3.76, 3.86, 3.97,
        4.08, 4.18, 4.28, 4.38, 4.49, 4.60, 4.70, 4.80, 4.90, 5.00,
    ])
    col_counts = np.array([
        34, 6, 13, 10, 13, 7, 11, 16, 13, 13,
        14, 7, 3, 28, 12, 23, 7, 6, 8, 9,
        20, 7, 6, 11, 16, 17, 9, 12, 13, 20,
        11, 14, 10, 7, 5, 5, 8, 7, 6, 10,
    ])

    xs_a = []
    ys_a = []
    for x0, cnt in zip(x_cols, col_counts):
        t = (x0 - 1.0) / 4.0
        base = 0.08 + 0.87 * (0.72 * t + 0.28 * (3.0 * t**2 - 2.0 * t**3))
        if x0 == 1.00:
            # Dense cluster near 0..0.24 plus scattered high outliers up to 0.99
            n_low = cnt - 10
            n_high = 10
            y_low = np.clip(rng.normal(0.11, 0.062, n_low), 0.00, 0.24)
            y_high = np.clip(rng.uniform(0.40, 0.99, n_high), 0.38, 0.99)
            y_col = np.concatenate([y_low, y_high])
        elif x0 in (2.36, 2.56):
            # Vertical bands with moderate spread and both high/low outliers
            n_main = cnt - 5
            y_main = np.clip(rng.normal(base, 0.065, n_main), 0.16, 0.56)
            y_out = np.array([0.00, 0.05, 0.71, 0.85, 0.98 if x0 == 2.56 else 0.90])
            y_col = np.concatenate([y_main, y_out])
        elif x0 in (3.06, 3.55, 3.97):
            n_main = cnt - 3
            y_main = np.clip(rng.normal(base, 0.055, n_main), 0.28, 0.94)
            if x0 == 3.06:
                y_out = np.array([0.10, 0.33, 0.71])
            elif x0 == 3.55:
                y_out = np.array([0.20, 0.42, 0.84])
            else:
                y_out = np.array([0.02, 0.52, 0.98])
            y_col = np.concatenate([y_main, y_out])
        else:
            sigma = 0.044 + 0.010 * np.sin(np.pi * t)
            y_col = np.clip(rng.normal(base, sigma, cnt), 0.00, 0.99)

        xs_a.append(np.full(cnt, x0))
        ys_a.append(y_col)

    x_a = np.concatenate(xs_a)
    y_a = np.concatenate(ys_a)

    # Add a few isolated outliers matching reference scatter pattern
    out_x_a = np.array([
        1.35, 1.56, 1.66, 1.76, 1.96, 2.06,
        3.37, 3.68, 4.08, 4.29, 4.69, 4.69, 5.00,
    ])
    out_y_a = np.array([
        0.70, 0.78, 0.86, 0.53, 0.62, 0.88,
        0.89, 0.09, 0.16, 0.10, 0.22, 0.26, 0.64,
    ])
    x_a = np.concatenate([x_a, out_x_a])
    y_a = np.concatenate([y_a, out_y_a])

    # Dataset B (sparse darker series, tighter correlation ~0.90)
    x_b_base = np.array([
        1.00, 1.00, 1.00, 1.11, 1.21, 1.31, 1.49, 1.70, 1.70, 1.70,
        1.99, 2.00, 2.10, 2.10, 2.10, 2.31, 2.40, 2.40, 2.40, 2.50,
        2.50, 2.50, 2.50, 2.60, 2.60, 2.70, 2.80, 2.80, 2.91, 2.91,
        3.00, 3.00, 3.10, 3.10, 3.10, 3.20, 3.31, 3.40, 3.50, 3.50,
        3.50, 3.50, 3.50, 3.60, 3.60, 3.70, 3.81, 4.00, 4.00, 4.10,
        4.10, 4.10, 4.20, 4.30, 4.30, 4.30, 4.40, 4.50, 4.60, 4.70,
        4.80, 4.90, 5.00, 5.00,
    ])
    t_b = (x_b_base - 1.0) / 4.0
    mu_b = 0.015 + 0.945 * (0.72 * t_b + 0.28 * (3.0 * t_b**2 - 2.0 * t_b**3))
    noise_b = rng.normal(0.0, 0.088, len(x_b_base))
    y_b = np.clip(mu_b + noise_b, 0.00, 0.99)

    # Pin key anchor clusters & outliers matching the reference visual profile
    y_b[:3] = [0.00, 0.01, 0.045]
    y_b[19:23] = [0.15, 0.31, 0.42, 0.62]
    y_b[25] = 0.59
    y_b[38:43] = [0.28, 0.45, 0.51, 0.55, 0.57]
    y_b[49:52] = [0.66, 0.72, 0.85]
    y_b[53:56] = [0.70, 0.81, 0.84]
    y_b[-2:] = [0.91, 0.99]

    rho_a = float(spearmanr(x_a, y_a).statistic)
    rho_b = float(spearmanr(x_b_base, y_b).statistic)

    return x_a, y_a, x_b_base, y_b, rho_a, rho_b


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    x_a, y_a, x_b, y_b, rho_a, rho_b = _generate_data()

    fig = plt.figure(figsize=(6.55, 6.00), facecolor="#FFFFFF")
    # Explicit axes placement closely matching reference AR and whitespace
    ax = fig.add_axes([0.145, 0.175, 0.785, 0.610])
    ax.set_facecolor("#FFFFFF")

    # Plot dataset A (dense translucent layer underneath)
    ax.scatter(
        x_a,
        y_a,
        s=34,
        c=[colors["dot_a"]],
        alpha=colors["alpha_a"],
        edgecolors="none",
        linewidths=0,
        zorder=2,
        clip_on=False,
    )

    # Plot dataset B (darker sparse layer on top)
    ax.scatter(
        x_b,
        y_b,
        s=34,
        c=[colors["dot_b"]],
        alpha=colors["alpha_b"],
        edgecolors="none",
        linewidths=0,
        zorder=3,
        clip_on=False,
    )

    # Axis limits with subtle padding matching reference
    ax.set_xlim(0.82, 5.12)
    ax.set_ylim(-0.032, 1.032)

    # Ticks matching original (labeled 1..5 and 0, 0.5, 1; unlabeled minor ticks at 0.25, 0.75)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=20, color="#000000")

    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1"], fontsize=20, color="#000000")
    ax.yaxis.set_minor_locator(FixedLocator([0.25, 0.75]))

    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.9, pad=7, color="#000000")
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.9, pad=8, color="#000000")
    ax.tick_params(axis="y", which="minor", direction="out", length=3.8, width=0.9, color="#000000")

    # Minimalist Cell-style spines (only left & bottom)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # X-axis label (desensitized & localized)
    ax.set_xlabel("分区响应综合评分", fontsize=20, color="#000000", labelpad=11)

    # Dual correlation header annotations placed above the plot frame
    rho_b_str = f"{rho_b:.2f}".rstrip("0").rstrip(".") if abs(round(rho_b, 2) - 0.90) < 0.005 else f"{rho_b:.2f}"
    rho_a_str = f"{rho_a:.2f}"

    fig.text(
        0.185,
        0.892,
        f"$\\rho$={rho_b_str}（基准数据集 A，2005）",
        fontsize=19.5,
        color=colors["text_b"],
        ha="left",
        va="center",
    )
    fig.text(
        0.185,
        0.818,
        f"$\\rho$={rho_a_str}（对照数据集 B，2018）",
        fontsize=19.5,
        color=colors["text_a"],
        ha="left",
        va="center",
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"SAVED {out_png} rho_b={rho_b:.4f} rho_a={rho_a:.4f}")


if __name__ == "__main__":
    main()
