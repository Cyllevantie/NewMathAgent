"""1:1 replicated scientific figure: d00120
Multi-metric significance bubble matrix with aligned grouped effect-size error bars.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np

# Compatible NewMathAgent palette / colormap hook
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hx), dtype=float)


def _blend(hx: str, target_hx: str, t: float) -> str:
    rgb = (1.0 - t) * _hex_to_rgb(hx) + t * _hex_to_rgb(target_hx)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_theme():
    """Return exact original Nat Aging lilac/ice-blue theme by default,
    or switch dynamically when NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP is set.
    """
    pal_env = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    cmap_env = os.environ.get("NMA_FIG_CMAP")

    if pal_env and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            c_high = pal[0]
            c_low = pal[1]
        else:
            c_high = "#9470b1"
            c_low = "#8cb4e0"
        c_high_bar = c_high
        c_low_bar = _blend(c_low, "#ffffff", 0.55)
        c_high_dark = _blend(c_high, "#1a1426", 0.45)
        c_low_dark = _blend(c_low, "#0e1e48", 0.45)
        c_mid = "#f2f1f5"
    else:
        # Exact colors sampled from lib1_10736_p04.png
        c_low = "#8cb5e2"       # ice blue at low stage
        c_low_bar = "#d9e9f9"   # pale ice-blue bar fill
        c_low_dark = "#2a4d9b"  # deep blue error bar & dots
        c_mid = "#f2eff5"       # soft lavender-white neutral midpoint at 50
        c_high = "#9976b7"      # lilac purple at high stage
        c_high_bar = "#9473b0"  # lilac purple bar fill
        c_high_dark = "#4c2266" # deep plum error bar & dots

    if cmap_env:
        try:
            if get_colormap is not None:
                cmap = get_colormap(cmap_env)
            else:
                cmap = plt.get_cmap(cmap_env)
        except Exception:
            cmap = plt.get_cmap(cmap_env)
    else:
        if pal_env:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "d00120_custom_div",
                [c_low, _blend(c_low, c_mid, 0.55), c_mid, _blend(c_high, c_mid, 0.5), c_high],
                N=256,
            )
        else:
            # Matches original colorbar: 30->#8cb5e2, 40->#b9d3ee, 50->#f2eff5, 60->#d8cbe2, 70->#ba9ed0, 80->#9470b1
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "d00120_lilac_iceblue",
                [
                    (0.00, "#8cb5e2"),
                    (0.20, "#b8d2ed"),
                    (0.42, "#eef0f6"),
                    (0.50, "#f5f3f7"),
                    (0.62, "#dccfe5"),
                    (0.80, "#bc9fd1"),
                    (1.00, "#9470b1"),
                ],
                N=256,
            )

    return {
        "c_low": c_low,
        "c_low_bar": c_low_bar,
        "c_low_dark": c_low_dark,
        "c_high": c_high,
        "c_high_bar": c_high_bar,
        "c_high_dark": c_high_dark,
        "cmap": cmap,
    }


def main():
    theme = _resolve_theme()
    cmap = theme["cmap"]
    norm = mcolors.Normalize(vmin=30, vmax=80, clip=True)

    # Desensitized universal modeling/optimization terms matching original word length
    rows = ["指标 M1", "指标 M2", "指标 M3", "指标 M4", "指标 M5"]
    stages = np.array([30, 32, 37, 41, 79, 88, 83, 70, 80], dtype=float)
    stage_labels = [str(int(v)) for v in stages]

    # Bubble matrix values (5 rows × 9 columns), matching visual area hierarchy of original
    bubble_vals = np.array([
        [0.98, 0.34, 0.85, 0.44, 5.19, 2.75, 3.85, 2.15, 2.78],  # M1
        [0.72, 0.38, 0.68, 0.48, 1.48, 1.05, 1.38, 1.36, 1.48],  # M2
        [0.76, 0.46, 0.64, 0.56, 0.14, 0.38, 0.09, 1.56, 1.38],  # M3
        [0.72, 0.38, 0.62, 0.46, 0.38, 1.32, 0.52, 0.98, 1.42],  # M4
        [0.68, 0.46, 0.58, 0.54, 1.28, 0.68, 0.88, 1.42, 1.62],  # M5
    ], dtype=float)

    # Grouped bar data (right panel): baseline normalized to 1.0, evolved with 5 replicates
    baseline_pts = [
        np.array([0.58, 0.76, 1.22, 1.44]),
        np.array([0.82, 0.86, 1.12, 1.20]),
        np.array([0.78, 0.92, 1.05, 1.25]),
        np.array([0.82, 0.90, 1.08, 1.20]),
        np.array([0.96, 0.99, 1.01, 1.04]),
    ]
    evolved_pts = [
        np.array([2.98, 3.45, 3.72, 4.88, 5.20]),
        np.array([1.42, 1.58, 1.78, 1.98, 2.02]),
        np.array([0.22, 0.35, 0.45, 1.62, 1.86]),
        np.array([0.62, 0.95, 1.35, 1.66, 1.76]),
        np.array([1.15, 1.32, 1.58, 1.82, 2.12]),
    ]
    p_labels = [
        r"$P$ = 0.0008",
        r"$P$ = 0.0023",
        r"$P$ = 0.8037",
        r"$P$ = 0.2935",
        r"$P$ = 0.0266",
    ]
    bracket_xs = [5.52, 4.92, 4.92, 4.92, 4.92]

    # Exact aspect ratio of lib1_10736_p04.png (1106 x 767, ar = 1.442)
    fig = plt.figure(figsize=(7.6, 5.27), facecolor="#FFFFFF")

    # Main bubble matrix axes (left)
    ax_dot = fig.add_axes([0.135, 0.255, 0.515, 0.505], facecolor="#FFFFFF")
    # Right grouped horizontal bar axes (aligned row-for-row)
    ax_bar = fig.add_axes([0.668, 0.255, 0.188, 0.505], facecolor="#FFFFFF", sharey=ax_dot)

    n_rows, n_cols = bubble_vals.shape
    y_pos = np.arange(n_rows, dtype=float)
    x_pos = np.arange(n_cols, dtype=float)

    # Size scaling: area strictly proportional to value, matching legend dots 0.09, 0.69, 5.19
    max_val = 5.19
    s_max = 1780.0

    def val_to_size(v):
        return s_max * (v / max_val)

    # Draw bubble matrix (no stroke, flat clean circles as in original)
    for r in range(n_rows):
        for c in range(n_cols):
            val = bubble_vals[r, c]
            col_color = cmap(norm(stages[c]))
            ax_dot.scatter(
                c, r,
                s=val_to_size(val),
                color=col_color,
                edgecolors="none",
                linewidths=0,
                zorder=3,
                clip_on=True,
            )

    # Invert y so row 0 (M1) is at the top with clean breathing margin above and below
    ax_dot.set_ylim(n_rows - 0.14, -0.88)
    ax_dot.set_xlim(-0.98, n_cols - 0.02)

    # Top x-ticks for stage values
    ax_dot.set_xticks(x_pos)
    ax_dot.set_xticklabels(stage_labels, fontsize=9.8, color="#1a1a1a")
    ax_dot.xaxis.tick_top()
    ax_dot.tick_params(axis="x", which="both", top=True, bottom=False,
                       length=5.5, width=0.8, pad=4, color="#222222")

    # Left y-ticks for metric names
    ax_dot.set_yticks(y_pos)
    ax_dot.set_yticklabels(rows, fontsize=11.0, color="#1a1a1a")
    ax_dot.tick_params(axis="y", which="both", left=True, right=False,
                       length=5.5, width=0.8, pad=6, color="#222222")

    # Full thin black rectangular frame on bubble matrix
    for spine in ax_dot.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#222222")

    # Header annotations above bubble matrix (group brackets + labels + stage label)
    trans_top = ax_dot.get_xaxis_transform()
    ax_dot.text(
        -0.78, 1.075, "阶段\n(轮次)",
        transform=trans_top, ha="right", va="bottom",
        fontsize=10.5, color="#1a1a1a", linespacing=1.18, clip_on=False,
    )
    groups = [
        (0, 1, "组别 A"),
        (2, 3, "组别 B"),
        (4, 6, "组别 A"),
        (7, 8, "组别 B"),
    ]
    for g0, g1, gname in groups:
        ax_dot.plot(
            [g0 - 0.28, g1 + 0.28], [1.145, 1.145],
            transform=trans_top, color="#222222", lw=0.85, clip_on=False,
        )
        ax_dot.text(
            0.5 * (g0 + g1), 1.168, gname,
            transform=trans_top, ha="center", va="bottom",
            fontsize=10.5, color="#1a1a1a", clip_on=False,
        )

    # Panel identifier 'g' at top-left
    fig.text(0.044, 0.922, "g", fontsize=16.5, fontweight="bold", color="#111111", va="top")

    # ---------------- Right panel: grouped horizontal bars + scatter + SD ----------------
    bar_h = 0.28
    rng = np.random.default_rng(42)

    for r in range(n_rows):
        b_arr = baseline_pts[r]
        e_arr = evolved_pts[r]
        b_mean, b_sd = float(np.mean(b_arr)), float(np.std(b_arr, ddof=1))
        e_mean, e_sd = float(np.mean(e_arr)), float(np.std(e_arr, ddof=1))

        y_evolved = r - 0.16
        y_base = r + 0.16

        # Upper bar: Evolved group (lilac purple)
        ax_bar.barh(
            y_evolved, e_mean, height=bar_h,
            color=theme["c_high_bar"], edgecolor="#2a2433", linewidth=0.95, zorder=2,
        )
        # Lower bar: Baseline group (pale ice blue)
        ax_bar.barh(
            y_base, b_mean, height=bar_h,
            color=theme["c_low_bar"], edgecolor="#222833", linewidth=0.95, zorder=2,
        )

        # Error bars (mean ± SD)
        ax_bar.errorbar(
            e_mean, y_evolved, xerr=e_sd, fmt="none",
            ecolor=theme["c_high_dark"], elinewidth=1.05, capsize=3.2, capthick=1.0, zorder=4,
        )
        ax_bar.errorbar(
            b_mean, y_base, xerr=b_sd, fmt="none",
            ecolor=theme["c_low_dark"], elinewidth=1.05, capsize=3.2, capthick=1.0, zorder=4,
        )

        # Individual replicate points (deterministic mild vertical jitter for legibility)
        ej = rng.uniform(-0.045, 0.045, size=len(e_arr))
        bj = rng.uniform(-0.045, 0.045, size=len(b_arr))
        ax_bar.scatter(
            e_arr, y_evolved + ej, s=16.5,
            color=theme["c_high_dark"], edgecolors="none", zorder=5,
        )
        ax_bar.scatter(
            b_arr, y_base + bj, s=16.5,
            color=theme["c_low_dark"], edgecolors="none", zorder=5,
        )

        # Right vertical comparison bracket & P-value label
        bx = bracket_xs[r]
        ax_bar.plot(
            [bx, bx], [y_evolved - 0.135, y_base + 0.135],
            color="#222222", lw=0.75, clip_on=False, zorder=3,
        )
        ax_bar.text(
            bx + 0.22, r, p_labels[r],
            ha="left", va="center", fontsize=9.6, color="#1a1a1a", clip_on=False,
        )

    ax_bar.set_xlim(0.0, 6.0)
    ax_bar.set_xticks([0, 2, 4, 6])
    ax_bar.set_xticklabels(["0", "2", "4", "6"], fontsize=9.8, color="#1a1a1a")
    ax_bar.tick_params(axis="x", which="both", bottom=True, top=False,
                       length=4.5, width=0.8, pad=4, color="#222222")
    ax_bar.tick_params(axis="y", which="both", left=True, right=False,
                       labelleft=False, length=5.0, width=0.8, color="#222222")
    ax_bar.set_xlabel("相对效应倍数", fontsize=10.5, color="#1a1a1a", labelpad=6)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(0.85)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["bottom"].set_linewidth(0.85)
    ax_bar.spines["bottom"].set_color("#222222")

    # Legend above right panel (Baseline vs Evolved)
    legend_handles = [
        Patch(facecolor=theme["c_low_bar"], edgecolor="#222833", linewidth=0.95, label="基线组"),
        Patch(facecolor=theme["c_high_bar"], edgecolor="#2a2433", linewidth=0.95, label="演化组"),
    ]
    ax_bar.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.56, 1.015),
        frameon=False,
        ncol=1,
        handlelength=1.6,
        handleheight=0.95,
        handletextpad=0.65,
        labelspacing=0.45,
        fontsize=10.4,
    )

    # ---------------- Bottom legends under left bubble matrix ----------------
    # 1) Size legend axis (0.09, 0.69, 5.19)
    ax_sleg = fig.add_axes([0.135, 0.128, 0.515, 0.112], frameon=False)
    ax_sleg.set_xlim(0, 1)
    ax_sleg.set_ylim(0, 1)
    ax_sleg.set_xticks([])
    ax_sleg.set_yticks([])

    ax_sleg.text(
        0.13, 0.50, "相对响应\n强度水平",
        ha="center", va="center", fontsize=10.0, color="#1a1a1a", linespacing=1.22,
    )
    leg_specs = [
        (0.285, 0.09, "0.09", 0.030),
        (0.495, 0.69, "0.69", 0.052),
        (0.768, 5.19, "5.19", 0.106),
    ]
    for lx, lv, ltxt, dx in leg_specs:
        ax_sleg.scatter(
            lx, 0.50, s=val_to_size(lv),
            color="#222222", edgecolors="none", clip_on=False, zorder=3,
        )
        ax_sleg.text(
            lx + dx, 0.50, ltxt,
            ha="left", va="center", fontsize=9.8, color="#1a1a1a",
        )

    # 2) Colorbar legend axis (Stage 30 -> 80)
    ax_cb_lbl = fig.add_axes([0.135, 0.068, 0.145, 0.045], frameon=False)
    ax_cb_lbl.set_xlim(0, 1)
    ax_cb_lbl.set_ylim(0, 1)
    ax_cb_lbl.set_xticks([])
    ax_cb_lbl.set_yticks([])
    ax_cb_lbl.text(0.88, 0.50, "阶段 (轮次)", ha="right", va="center", fontsize=10.0, color="#1a1a1a")

    ax_cb = fig.add_axes([0.282, 0.072, 0.180, 0.036])
    grad = np.linspace(30, 80, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=cmap, norm=norm, extent=[30, 80, 0, 1], origin="lower")
    ax_cb.set_yticks([])
    ax_cb.set_xticks([30, 40, 50, 60, 70, 80])
    ax_cb.set_xticklabels(["30", "40", "50", "60", "70", "80"], fontsize=9.4, color="#1a1a1a")
    ax_cb.tick_params(axis="x", which="both", length=3.0, width=0.7, pad=2.5, color="#222222")
    for spine in ax_cb.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.75)
        spine.set_color("#222222")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00120.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
