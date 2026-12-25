import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


def _blend_with_white(color, amount):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(np.clip(rgb * (1.0 - amount) + amount, 0.0, 1.0))


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette:
        pal = get_palette("auto")
        neg_dot = pal[0]
        pos_dot = pal[1] if len(pal) > 1 else pal[0]
        if pos_dot.lower() == neg_dot.lower() and len(pal) > 2:
            pos_dot = pal[2]
        return {
            "neg_bg_dark": _blend_with_white(neg_dot, 0.42),
            "neg_bg_light": _blend_with_white(neg_dot, 0.74),
            "pos_bg_dark": _blend_with_white(pos_dot, 0.42),
            "pos_bg_light": _blend_with_white(pos_dot, 0.74),
            "neg_dot": neg_dot,
            "neg_line": neg_dot,
            "pos_dot": pos_dot,
            "pos_line": pos_dot,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        neg_dot = mcolors.to_hex(cmap(0.18))
        pos_dot = mcolors.to_hex(cmap(0.82))
        return {
            "neg_bg_dark": _blend_with_white(neg_dot, 0.42),
            "neg_bg_light": _blend_with_white(neg_dot, 0.74),
            "pos_bg_dark": _blend_with_white(pos_dot, 0.42),
            "pos_bg_light": _blend_with_white(pos_dot, 0.74),
            "neg_dot": neg_dot,
            "neg_line": neg_dot,
            "pos_dot": pos_dot,
            "pos_line": pos_dot,
        }

    return {
        "neg_bg_dark": "#C38E8F",
        "neg_bg_light": "#E4CCCC",
        "pos_bg_dark": "#93B38E",
        "pos_bg_light": "#CEDDCC",
        "neg_dot": "#760002",
        "neg_line": "#7E1214",
        "pos_dot": "#0B5401",
        "pos_line": "#1D5E14",
    }


def _simulate_panel_a(rng):
    """Simulate sorted Hedges' g and 95% CI half-widths for panel a (n_neg=213, n_pos=157)."""
    n_neg, n_pos = 213, 157

    # Negative side (sorted ascending from most negative to just below 0)
    u_neg = np.linspace(0.0, 1.0, n_neg)
    neg_core = -1.32 * (1.0 - u_neg) ** 1.48 - 0.004
    neg_tail = -4.60 * np.exp(-u_neg * 19.0)
    g_neg = neg_core + neg_tail + rng.normal(0.0, 0.022, n_neg)
    g_neg = np.sort(np.clip(g_neg, -5.92, -0.004))
    g_neg[:12] = np.array(
        [-5.88, -4.65, -4.18, -3.55, -3.32, -3.02, -2.68, -2.42, -2.38, -2.26, -2.14, -2.04]
    ) + rng.normal(0.0, 0.03, 12)
    g_neg = np.sort(g_neg)

    # Positive side (sorted ascending from just above 0 to most positive)
    u_pos = np.linspace(0.0, 1.0, n_pos)
    pos_core = 1.42 * u_pos ** 1.42 + 0.005
    pos_tail = 3.45 * np.exp(-(1.0 - u_pos) * 16.0)
    g_pos = pos_core + pos_tail + rng.normal(0.0, 0.022, n_pos)
    g_pos = np.sort(np.clip(g_pos, 0.005, 5.10))
    g_pos[-10:] = np.array(
        [2.45, 2.58, 2.72, 2.86, 2.94, 3.12, 3.36, 3.68, 4.78, 5.05]
    ) + rng.normal(0.0, 0.04, 10)
    g_pos = np.sort(g_pos)

    g = np.concatenate([g_neg, g_pos])

    # 95% CI half-widths: organic mix of moderate and wide intervals, wider in tails
    base_hw = rng.lognormal(mean=np.log(0.56), sigma=0.44, size=n_neg + n_pos)
    base_hw = np.clip(base_hw, 0.18, 1.65)
    tail_boost = 0.28 * np.abs(g) ** 0.72
    hw = base_hw + rng.uniform(0.55, 1.05, size=n_neg + n_pos) * tail_boost
    hw = np.clip(hw, 0.20, 2.55)
    # Slightly narrower right around zero for the classic waist silhouette
    mid_mask = np.abs(g) < 0.35
    hw[mid_mask] *= rng.uniform(0.65, 1.05, size=mid_mask.sum())

    return g, hw, n_neg, n_pos


def _simulate_panel_b(rng):
    """Simulate sorted Hedges' g and 95% CI half-widths for panel b (n_neg=56, n_pos=314)."""
    n_neg, n_pos = 56, 314

    # Negative side: compact cap down to ~ -1.1
    u_neg = np.linspace(0.0, 1.0, n_neg)
    g_neg = -0.58 * (1.0 - u_neg) ** 1.25 - 0.42 * np.exp(-u_neg * 9.5) - 0.005
    g_neg += rng.normal(0.0, 0.015, n_neg)
    g_neg = np.sort(np.clip(g_neg, -1.08, -0.004))

    # Positive side: long gentle ramp curving up into heavy positive tail
    u_pos = np.linspace(0.0, 1.0, n_pos)
    pos_core = 1.68 * u_pos ** 1.25 + 0.005
    pos_tail = 2.90 * np.exp(-(1.0 - u_pos) * 14.5)
    g_pos = pos_core + pos_tail + rng.normal(0.0, 0.02, n_pos)
    g_pos = np.sort(np.clip(g_pos, 0.005, 5.05))
    g_pos[-10:] = np.array(
        [2.72, 2.84, 2.96, 3.08, 3.22, 3.38, 3.55, 3.92, 4.82, 5.15]
    ) + rng.normal(0.0, 0.04, 10)
    g_pos = np.sort(g_pos)

    g = np.concatenate([g_neg, g_pos])

    base_hw = rng.lognormal(mean=np.log(0.54), sigma=0.42, size=n_neg + n_pos)
    base_hw = np.clip(base_hw, 0.18, 1.55)
    tail_boost = 0.24 * np.abs(g) ** 0.72
    hw = base_hw + rng.uniform(0.50, 1.00, size=n_neg + n_pos) * tail_boost
    hw = np.clip(hw, 0.20, 2.40)
    mid_mask = np.abs(g) < 0.35
    hw[mid_mask] *= rng.uniform(0.65, 1.05, size=mid_mask.sum())

    return g, hw, n_neg, n_pos


def _draw_panel(
    ax,
    g,
    hw,
    n_neg,
    n_pos,
    colors,
    panel_letter,
    title,
    subtitle,
    neg_text,
    pos_text,
    avg_g,
    avg_lo,
    avg_hi,
    avg_side,
):
    n_total = n_neg + n_pos
    h_sum = 14.8
    pad_bot = 1.0
    pad_top = 1.0
    y_top = h_sum + pad_bot + n_total + pad_top

    # In data coords, index 0 (most negative) sits at the top, index n_total-1 at bottom
    y_vals = h_sum + pad_bot + (n_total - 1 - np.arange(n_total)) + 0.5
    y_split = h_sum + pad_bot + n_pos

    # Four quadrant background rectangles
    ax.add_patch(
        mpatches.Rectangle(
            (-6.0, y_split), 6.0, y_top - y_split,
            facecolor=colors["neg_bg_dark"], edgecolor="none", zorder=0,
        )
    )
    ax.add_patch(
        mpatches.Rectangle(
            (-6.0, 0.0), 6.0, y_split,
            facecolor=colors["neg_bg_light"], edgecolor="none", zorder=0,
        )
    )
    ax.add_patch(
        mpatches.Rectangle(
            (0.0, y_split), 6.0, y_top - y_split,
            facecolor=colors["pos_bg_light"], edgecolor="none", zorder=0,
        )
    )
    ax.add_patch(
        mpatches.Rectangle(
            (0.0, 0.0), 6.0, y_split,
            facecolor=colors["pos_bg_dark"], edgecolor="none", zorder=0,
        )
    )

    # Vertical dashed zero reference line
    ax.plot(
        [0.0, 0.0], [0.0, y_top],
        color="#1A1A1A", linestyle=(0, (2.2, 2.2)), linewidth=0.85, zorder=2,
    )

    # Horizontal divider separating individual studies from bottom summary row
    ax.plot([-6.0, 6.0], [h_sum, h_sum], color="#111111", linewidth=0.85, zorder=5)

    # Negative points & 95% CIs
    neg_mask = np.arange(n_total) < n_neg
    pos_mask = ~neg_mask

    ax.hlines(
        y_vals[neg_mask],
        g[neg_mask] - hw[neg_mask],
        g[neg_mask] + hw[neg_mask],
        colors=colors["neg_line"],
        linewidth=0.68,
        zorder=3,
    )
    ax.scatter(
        g[neg_mask],
        y_vals[neg_mask],
        s=15.0,
        color=colors["neg_dot"],
        edgecolors="none",
        zorder=4,
    )

    # Positive points & 95% CIs
    ax.hlines(
        y_vals[pos_mask],
        g[pos_mask] - hw[pos_mask],
        g[pos_mask] + hw[pos_mask],
        colors=colors["pos_line"],
        linewidth=0.68,
        zorder=3,
    )
    ax.scatter(
        g[pos_mask],
        y_vals[pos_mask],
        s=15.0,
        color=colors["pos_dot"],
        edgecolors="none",
        zorder=4,
    )

    # Summary average point & 95% CI in bottom strip
    y_avg = h_sum * 0.5
    avg_color = colors["neg_dot"] if avg_g < 0 else colors["pos_dot"]
    avg_line = colors["neg_line"] if avg_g < 0 else colors["pos_line"]
    ax.hlines(y_avg, avg_lo, avg_hi, colors=avg_line, linewidth=1.75, zorder=6)
    ax.scatter([avg_g], [y_avg], s=28.0, color=avg_color, edgecolors="none", zorder=7)

    avg_label = f"均值：$g$ = {avg_g:.2f}（{avg_lo:.2f} 至 {avg_hi:.2f}）".replace("-", "−")
    if avg_side == "left":
        ax.text(
            avg_lo - 0.14, y_avg, avg_label,
            ha="right", va="center", fontsize=9.2, color="#111111", zorder=7,
        )
    else:
        ax.text(
            avg_hi + 0.14, y_avg, avg_label,
            ha="left", va="center", fontsize=9.2, color="#111111", zorder=7,
        )

    # Quadrant text annotations
    y_neg_mid = (y_split + y_top) * 0.5 + (6.0 if n_neg > 100 else 0.0)
    y_pos_mid = (h_sum + y_split) * 0.5 + (8.0 if n_pos > 250 else 0.0)
    ax.text(
        -5.82, y_neg_mid, neg_text,
        ha="left", va="center", fontsize=9.2, color="#111111",
        linespacing=1.45, zorder=6,
    )
    ax.text(
        5.82, y_pos_mid, pos_text,
        ha="right", va="center", fontsize=9.2, color="#111111",
        linespacing=1.45, zorder=6,
    )

    # Axes styling
    ax.set_xlim(-6.0, 6.0)
    ax.set_ylim(0.0, y_top)
    ax.set_xticks([-6, -3, 0, 3, 6])
    ax.set_xticklabels(["−6", "−3", "0", "3", "6"], fontsize=9.6, color="#111111")
    ax.set_yticks([])

    ax.spines["top"].set_visible(True)
    ax.spines["top"].set_color("#111111")
    ax.spines["top"].set_linewidth(0.85)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.tick_params(axis="x", which="major", direction="out", length=4.2, width=0.85, color="#111111", pad=5)
    ax.set_xlabel("效应量（Hedges' $g$，含 95% 置信区间）", fontsize=10.6, color="#111111", labelpad=7)

    # Panel title, subtitle, and lowercase bold letter
    ax.text(
        0.5, 1.048, title,
        transform=ax.transAxes, ha="center", va="bottom",
        fontsize=12.4, fontweight="normal", color="#111111",
    )
    ax.text(
        0.5, 1.012, subtitle,
        transform=ax.transAxes, ha="center", va="bottom",
        fontsize=10.2, color="#111111",
    )
    ax.text(
        -0.024, 1.046, panel_letter,
        transform=ax.transAxes, ha="left", va="bottom",
        fontsize=16.5, fontweight="bold", color="#000000",
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20240480)

    g_a, hw_a, n_neg_a, n_pos_a = _simulate_panel_a(rng)
    g_b, hw_b, n_neg_b, n_pos_b = _simulate_panel_b(rng)

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(10.25, 7.96), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.020, right=0.985, top=0.924, bottom=0.070, wspace=0.072)

    _draw_panel(
        ax_a, g_a, hw_a, n_neg_a, n_pos_a, colors,
        panel_letter="a",
        title="人机协同效应",
        subtitle="人机系统 对比 max(人类, AI)",
        neg_text="人机协同组表现\n劣于人类与 AI 中较优者\n($n$ = 213, 58%)",
        pos_text="人机协同组表现\n优于人类与 AI 中较优者\n($n$ = 157, 42%)",
        avg_g=-0.23, avg_lo=-0.39, avg_hi=-0.07,
        avg_side="left",
    )
    _draw_panel(
        ax_b, g_b, hw_b, n_neg_b, n_pos_b, colors,
        panel_letter="b",
        title="人类增强效应",
        subtitle="人机系统 对比 单独人类",
        neg_text="人机协同组表现\n劣于单独人类\n($n$ = 56, 15%)",
        pos_text="人机协同组表现\n优于单独人类\n($n$ = 314, 85%)",
        avg_g=0.64, avg_lo=0.53, avg_hi=0.74,
        avg_side="right",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
