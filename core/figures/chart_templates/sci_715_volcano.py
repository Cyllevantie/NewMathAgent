# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_color(c_hex, target_hex, frac):
    c1 = np.array(mcolors.to_rgb(c_hex))
    c2 = np.array(mcolors.to_rgb(target_hex))
    return mcolors.to_hex(np.clip(c1 * (1.0 - frac) + c2 * frac, 0.0, 1.0))


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_left_main = mcolors.to_hex(cmap(0.28))
        c_left_light = _mix_color(c_left_main, "#FFFFFF", 0.42)
        c_left_hi = _mix_color(c_left_main, "#000000", 0.48)
        c_right_main = mcolors.to_hex(cmap(0.76))
        c_right_light = _mix_color(c_right_main, "#FFFFFF", 0.40)
        c_right_hi = _mix_color(c_right_main, "#000000", 0.45)
        c_bg_light = _mix_color(mcolors.to_hex(cmap(0.52)), "#FFFFFF", 0.58)
        c_bg_mid = _mix_color(mcolors.to_hex(cmap(0.52)), "#FFFFFF", 0.36)
        c_thresh = _mix_color(mcolors.to_hex(cmap(0.50)), "#444444", 0.35)
        return {
            "left_main": c_left_main,
            "left_light": c_left_light,
            "left_hi": c_left_hi,
            "right_main": c_right_main,
            "right_light": c_right_light,
            "right_hi": c_right_hi,
            "bg_light": c_bg_light,
            "bg_mid": c_bg_mid,
            "thresh": c_thresh,
        }

    if has_discrete:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#448DC0", "#DB524F", "#807F7F", "#A3C9E0"]
        c_left_main = pal[0]
        c_right_main = pal[1]
        c_mid = pal[2]
        c_left_light = _mix_color(c_left_main, "#FFFFFF", 0.44)
        c_left_hi = _mix_color(c_left_main, "#000000", 0.48)
        c_right_light = _mix_color(c_right_main, "#FFFFFF", 0.42)
        c_right_hi = _mix_color(c_right_main, "#000000", 0.46)
        c_bg_light = _mix_color(c_mid, "#FFFFFF", 0.62)
        c_bg_mid = _mix_color(c_mid, "#FFFFFF", 0.40)
        c_thresh = _mix_color(c_mid, "#333333", 0.38)
        return {
            "left_main": c_left_main,
            "left_light": c_left_light,
            "left_hi": c_left_hi,
            "right_main": c_right_main,
            "right_light": c_right_light,
            "right_hi": c_right_hi,
            "bg_light": c_bg_light,
            "bg_mid": c_bg_mid,
            "thresh": c_thresh,
        }

    # Exact reference palette
    return {
        "left_main": "#3A86BD",
        "left_light": "#A3C9E0",
        "left_hi": "#1B4469",
        "right_main": "#DA463F",
        "right_light": "#F1AE8E",
        "right_hi": "#6E0E1E",
        "bg_light": "#DCDBDC",
        "bg_mid": "#C4C2C2",
        "thresh": "#807F7F",
    }


def _generate_data(seed=42):
    rng = np.random.default_rng(seed)

    # Non-significant funnel cloud (y < 1.30)
    n_bg_light = 980
    y_bg_l = rng.beta(1.55, 2.2, n_bg_light) * 1.30
    spread_bg_l = 0.08 + 0.58 * (y_bg_l ** 1.15)
    x_bg_l = rng.normal(0.0, spread_bg_l)
    # Clip extreme tails while keeping realistic sparse gray points
    mask_l = np.abs(x_bg_l) < 4.2
    x_bg_l, y_bg_l = x_bg_l[mask_l], y_bg_l[mask_l]
    # Add a few wider sparse gray points just below threshold
    x_bg_l_ext = rng.choice([-1.0, 1.0], 26) * rng.uniform(1.5, 4.1, 26)
    y_bg_l_ext = rng.uniform(0.55, 1.28, 26)
    x_bg_l = np.concatenate([x_bg_l, x_bg_l_ext])
    y_bg_l = np.concatenate([y_bg_l, y_bg_l_ext])

    n_bg_mid = 340
    y_bg_m = rng.beta(1.4, 2.4, n_bg_mid) * 1.28
    spread_bg_m = 0.07 + 0.45 * (y_bg_m ** 1.15)
    x_bg_m = rng.normal(0.0, spread_bg_m)
    mask_m = np.abs(x_bg_m) < 2.8
    x_bg_m, y_bg_m = x_bg_m[mask_m], y_bg_m[mask_m]

    # Left significant wing (downregulated, blues)
    # Main blue tier (denser along inner-to-mid arc)
    n_lm = 155
    u_lm = rng.beta(1.2, 2.2, n_lm)
    y_lm = 1.32 + u_lm * 8.45
    x_center_lm = -(0.72 + 0.54 * (y_lm - 1.3) + 0.015 * ((y_lm - 1.3) ** 2))
    x_spread_lm = 0.25 + 0.14 * (y_lm - 1.3)
    x_lm = x_center_lm + rng.normal(0.0, x_spread_lm)
    x_lm = np.minimum(x_lm, -0.52 - 0.18 * (y_lm - 1.3))
    # Explicit high-significance outliers matching ref geometry
    x_lm_out = np.array([-8.82, -7.08, -6.15, -5.56, -5.32, -6.12, -5.20, -4.75, -3.55])
    y_lm_out = np.array([10.35, 3.08, 1.30, 9.58, 9.50, 9.18, 9.18, 8.60, 7.62])
    x_lm = np.concatenate([x_lm, x_lm_out])
    y_lm = np.concatenate([y_lm, y_lm_out])

    # Light blue tier (wider slightly to the left)
    n_ll = 140
    u_ll = rng.beta(1.15, 2.35, n_ll)
    y_ll = 1.32 + u_ll * 7.80
    x_center_ll = -(0.95 + 0.62 * (y_ll - 1.3) + 0.018 * ((y_ll - 1.3) ** 2))
    x_spread_ll = 0.34 + 0.20 * (y_ll - 1.3)
    x_ll = x_center_ll + rng.normal(0.0, x_spread_ll)
    x_ll = np.minimum(x_ll, -0.56 - 0.20 * (y_ll - 1.3))
    x_ll = np.maximum(x_ll, -10.2)
    x_ll_out = np.array([-10.12, -8.84, -7.28, -7.02, -6.38, -5.45, -4.40])
    y_ll_out = np.array([8.38, 6.88, 8.32, 8.32, 7.72, 8.35, 8.95])
    x_ll = np.concatenate([x_ll, x_ll_out])
    y_ll = np.concatenate([y_ll, y_ll_out])

    # Right significant wing (upregulated, reds/peaches)
    # Main red tier: dense near x in [0.5, 2.1], y in [1.3, 4.5], sparser high arc
    n_rm_lo = 115
    y_rm_lo = 1.32 + rng.beta(1.1, 2.4, n_rm_lo) * 4.2
    x_rm_lo = 0.48 + rng.gamma(1.4, 0.36, n_rm_lo) + 0.14 * (y_rm_lo - 1.3)
    n_rm_hi = 48
    y_rm_hi = 3.2 + rng.uniform(0.0, 6.6, n_rm_hi)
    x_rm_hi = 0.85 + 0.68 * (y_rm_hi - 2.0) + rng.normal(0.0, 1.45, n_rm_hi)
    x_rm_hi = np.clip(x_rm_hi, 1.15, 11.8)
    x_rm_out = np.array([10.68, 8.62, 11.68, 11.28, 10.28, 9.60, 7.82, 7.72, 6.02, 5.45, 5.95, 6.40])
    y_rm_out = np.array([10.75, 9.82, 9.48, 8.58, 8.18, 9.35, 2.68, 4.58, 1.50, 9.48, 9.36, 8.98])
    x_rm = np.concatenate([x_rm_lo, x_rm_hi, x_rm_out])
    y_rm = np.concatenate([y_rm_lo, y_rm_hi, y_rm_out])

    # Light peach tier (tight low cluster + wide right high arc)
    n_rl_lo = 52
    y_rl_lo = 1.35 + rng.uniform(0.0, 1.25, n_rl_lo)
    x_rl_lo = 0.65 + rng.beta(1.8, 2.8, n_rl_lo) * 1.15
    n_rl_hi = 36
    y_rl_hi = 2.6 + rng.uniform(0.0, 6.0, n_rl_hi)
    x_rl_hi = 1.9 + 0.72 * (y_rl_hi - 2.0) + rng.normal(0.0, 1.65, n_rl_hi)
    x_rl_hi = np.clip(x_rl_hi, 1.6, 11.8)
    x_rl_out = np.array([11.82, 10.65, 8.90, 7.98, 7.20, 6.58, 5.82])
    y_rl_out = np.array([8.55, 7.20, 7.18, 6.55, 8.32, 8.34, 7.05])
    x_rl = np.concatenate([x_rl_lo, x_rl_hi, x_rl_out])
    y_rl = np.concatenate([y_rl_lo, y_rl_hi, y_rl_out])

    # Side strip 1D distributions (y in [11, 26])
    y_strip_l_main = np.concatenate([
        rng.uniform(14.1, 21.0, 42),
        np.array([22.45, 22.72, 25.18, 25.25]),
    ])
    y_strip_l_light = np.concatenate([
        rng.uniform(12.3, 19.2, 24),
        np.array([20.25, 22.02, 24.08]),
    ])

    y_strip_r_main = np.concatenate([
        rng.uniform(13.2, 22.8, 54),
        np.array([23.8, 24.5]),
    ])
    y_strip_r_light = np.concatenate([
        rng.uniform(14.2, 21.8, 18),
        np.array([23.72, 24.50]),
    ])

    # Highlighted focal markers (domain-desensitized generic module/metric IDs)
    hi_left = [
        (-5.82, 6.88, r"模块B$^{\mathrm{p1}}$", (-5.82, 7.45), "center", "bottom"),
        (-5.12, 5.68, r"组件D$^{\mathrm{a2}}$", (-5.48, 6.04), "right", "bottom"),
        (-5.12, 5.38, r"模块B$^{\mathrm{p1}}$", (-5.62, 5.20), "right", "center"),
        (-4.18, 4.18, r"组件D$^{\mathrm{a2}}$", (-4.78, 4.14), "right", "center"),
        (-2.98, 1.85, r"核心T$^{\mathrm{s3}}$", (-3.32, 2.18), "right", "bottom"),
    ]

    hi_right = [
        (1.20, 3.92, r"指标C$^{\mathrm{r5}}$", (1.28, 4.35), "center", "bottom"),
        (2.02, 1.66, r"指标E$^{\mathrm{q3}}$", (2.56, 1.66), "left", "center"),
    ]

    hi_strip_r = [
        (20.52, r"模块B$^{\mathrm{l6}}$"),
        (19.04, r"组件D$^{\mathrm{y2}}$"),
    ]

    return {
        "bg_l": (x_bg_l, y_bg_l),
        "bg_m": (x_bg_m, y_bg_m),
        "lm": (x_lm, y_lm),
        "ll": (x_ll, y_ll),
        "rm": (x_rm, y_rm),
        "rl": (x_rl, y_rl),
        "strip_lm": y_strip_l_main,
        "strip_ll": y_strip_l_light,
        "strip_rm": y_strip_r_main,
        "strip_rl": y_strip_r_light,
        "hi_left": hi_left,
        "hi_right": hi_right,
        "hi_strip_r": hi_strip_r,
    }


def build_figure():
    colors = _resolve_colors()
    data = _generate_data(seed=42)

    # Exact aspect ratio 1058 / 599 = 1.7663
    fig = plt.figure(figsize=(8.83, 5.00), facecolor="#FFFFFF")

    # Full-figure invisible white corner anchors to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.6,
                   linestyle="none", color="#FFFFFF", alpha=1.0, zorder=-10)

    # Layout coordinates matching reference proportions
    ax_left = fig.add_axes([0.100, 0.242, 0.028, 0.658])
    ax_main = fig.add_axes([0.214, 0.236, 0.538, 0.638])
    ax_right = fig.add_axes([0.800, 0.242, 0.028, 0.658])

    # Panel tag "c"
    fig.text(0.039, 0.910, "c", fontsize=22.0, fontweight="bold",
             color="#000000", ha="left", va="center")

    # --- Left 1D strip axis ---
    ax_left.set_facecolor("none")
    ax_left.axvline(0.0, color="#000000", linewidth=2.6, zorder=1)
    ax_left.scatter(np.zeros_like(data["strip_ll"]), data["strip_ll"],
                    s=64, color=colors["left_light"], edgecolors="none", alpha=0.92, zorder=2)
    ax_left.scatter(np.zeros_like(data["strip_lm"]), data["strip_lm"],
                    s=64, color=colors["left_main"], edgecolors="none", alpha=0.92, zorder=3)
    ax_left.set_xlim(-0.52, 0.52)
    ax_left.set_ylim(10.8, 26.0)
    ax_left.set_yticks([11, 13, 15, 17, 19, 21, 23, 25])
    ax_left.set_xticks([])
    ax_left.spines["top"].set_visible(False)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["bottom"].set_visible(False)
    ax_left.spines["left"].set_linewidth(0.95)
    ax_left.spines["left"].set_color("#1A1A1A")
    ax_left.tick_params(axis="y", length=6.0, width=0.95, color="#1A1A1A",
                        labelsize=16.5, pad=6)

    # --- Center volcano plot ---
    ax_main.set_facecolor("none")
    # Significance threshold dashed line
    ax_main.axhline(1.30, color=colors["thresh"], linestyle=(0, (4.2, 3.2)),
                    linewidth=1.55, zorder=2)

    # Background non-significant cloud
    ax_main.scatter(data["bg_l"][0], data["bg_l"][1],
                    s=15, color=colors["bg_light"], edgecolors="none", alpha=0.72, zorder=1)
    ax_main.scatter(data["bg_m"][0], data["bg_m"][1],
                    s=15, color=colors["bg_mid"], edgecolors="none", alpha=0.62, zorder=1)

    # Downregulated wing (left)
    ax_main.scatter(data["ll"][0], data["ll"][1],
                    s=18, color=colors["left_light"], edgecolors="none", alpha=0.86, zorder=3)
    ax_main.scatter(data["lm"][0], data["lm"][1],
                    s=18, color=colors["left_main"], edgecolors="none", alpha=0.88, zorder=4)

    # Upregulated wing (right)
    ax_main.scatter(data["rl"][0], data["rl"][1],
                    s=18, color=colors["right_light"], edgecolors="none", alpha=0.88, zorder=3)
    ax_main.scatter(data["rm"][0], data["rm"][1],
                    s=18, color=colors["right_main"], edgecolors="none", alpha=0.88, zorder=4)

    _halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF")]

    # Highlighted focal markers & annotations (left)
    for x0, y0, label, (xt, yt), ha, va in data["hi_left"]:
        ax_main.scatter([x0], [y0], s=50, color=colors["left_hi"],
                        edgecolors="#111111", linewidths=0.95, zorder=6)
        ax_main.text(xt, yt, label, fontsize=14.8, color="#0A0A0A",
                     ha=ha, va=va, path_effects=_halo, zorder=7)

    # Highlighted focal markers & annotations (right)
    for x0, y0, label, (xt, yt), ha, va in data["hi_right"]:
        ax_main.scatter([x0], [y0], s=52, color=colors["right_hi"],
                        edgecolors="none", zorder=6)
        ax_main.text(xt, yt, label, fontsize=14.8, color="#0A0A0A",
                     ha=ha, va=va, path_effects=_halo, zorder=7)

    ax_main.set_xlim(-11.2, 13.0)
    ax_main.set_ylim(-0.08, 11.5)
    ax_main.set_xticks([-10, -5, 0, 5, 10])
    ax_main.set_yticks([0, 2, 4, 6, 8, 10])
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(0.95)
    ax_main.spines["bottom"].set_linewidth(0.95)
    ax_main.spines["left"].set_color("#1A1A1A")
    ax_main.spines["bottom"].set_color("#1A1A1A")
    ax_main.tick_params(axis="both", length=6.0, width=0.95, color="#1A1A1A",
                        labelsize=16.0, pad=6)

    ax_main.set_ylabel(r"$-\log_{10}$(校正 $P$ 值)", fontsize=17.0, color="#0A0A0A", labelpad=8)
    ax_main.set_xlabel(r"$\log_{2}$(倍数变化 (扰动组/对照组))", fontsize=17.0, color="#0A0A0A", labelpad=10)

    # --- Right 1D strip axis ---
    ax_right.set_facecolor("none")
    ax_right.axvline(0.0, color="#000000", linewidth=2.6, zorder=1)
    ax_right.scatter(np.zeros_like(data["strip_rl"]), data["strip_rl"],
                     s=64, color=colors["right_light"], edgecolors="none", alpha=0.92, zorder=2)
    ax_right.scatter(np.zeros_like(data["strip_rm"]), data["strip_rm"],
                     s=64, color=colors["right_main"], edgecolors="none", alpha=0.92, zorder=3)
    for y0, label in data["hi_strip_r"]:
        ax_right.scatter([0.0], [y0], s=68, color=colors["right_hi"],
                         edgecolors="none", zorder=5)
        ax_right.text(0.58, y0, label, fontsize=14.8, color="#0A0A0A",
                      ha="left", va="center", clip_on=False, zorder=6)

    ax_right.set_xlim(-0.52, 0.52)
    ax_right.set_ylim(10.8, 26.0)
    ax_right.set_yticks([11, 13, 15, 17, 19, 21, 23, 25])
    ax_right.set_xticks([])
    ax_right.spines["top"].set_visible(False)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["bottom"].set_visible(False)
    ax_right.spines["left"].set_linewidth(0.95)
    ax_right.spines["left"].set_color("#1A1A1A")
    ax_right.tick_params(axis="y", length=6.0, width=0.95, color="#1A1A1A",
                         labelsize=16.5, pad=6)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
