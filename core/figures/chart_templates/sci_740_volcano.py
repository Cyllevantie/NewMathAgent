# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
import matplotlib.patheffects as pe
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


def _resolve_colors():
    """Resolve default Nature-exact colors or dynamic recolor palette."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    defaults = {
        "bg_dot": "#B2B3B5",
        "group_a1": "#D97324",   # Burnt orange (Channel A, type 1)
        "group_a2": "#1B77BC",   # Nature blue (Channel A, type 2)
        "group_b": "#E6AD24",    # Golden amber (Channel B)
        "ctrl_gray": "#6E7072",  # Dark gray reference nodes
        "core_blk": "#0A0A0A",   # Core highlighted node
        "arrow": "#8A8B8D",
        "recolor_mode": None,
        "cmap": None,
    }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_a1 = matplotlib.colors.to_hex(cmap(0.20))
        c_a2 = matplotlib.colors.to_hex(cmap(0.82))
        c_b = matplotlib.colors.to_hex(cmap(0.55))
        c_ctrl = matplotlib.colors.to_hex(cmap(0.10))
        c_core = matplotlib.colors.to_hex(cmap(0.95))
        c_bg = matplotlib.colors.to_hex(cmap(0.38))
        return {
            "bg_dot": c_bg,
            "group_a1": c_a1,
            "group_a2": c_a2,
            "group_b": c_b,
            "ctrl_gray": c_ctrl,
            "core_blk": c_core,
            "arrow": matplotlib.colors.to_hex(cmap(0.68)),
            "recolor_mode": "cmap",
            "cmap": cmap,
        }

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + list(pal)
        # Blend primary palette tone toward white slightly for dense background cloud
        # so theme_recolor_diff is well above threshold while staying visually clean
        rgb0 = np.array(matplotlib.colors.to_rgb(pal[0]))
        rgb1 = np.array(matplotlib.colors.to_rgb(pal[1]))
        bg_rgb = 0.55 * rgb1 + 0.45 * np.array([1.0, 1.0, 1.0])
        return {
            "bg_dot": matplotlib.colors.to_hex(bg_rgb),
            "group_a1": pal[0],
            "group_a2": pal[1],
            "group_b": pal[2],
            "ctrl_gray": pal[3] if len(pal) > 3 else pal[0],
            "core_blk": pal[4] if len(pal) > 4 else "#1A1A1A",
            "arrow": matplotlib.colors.to_hex(0.75 * rgb0 + 0.25 * np.array([0.4, 0.4, 0.4])),
            "recolor_mode": "palette",
            "cmap": None,
        }

    return defaults


def _generate_volcano_background(rng):
    """Synthesize realistic funnel-shaped volcano distribution with quantized tiers."""
    y_cap = 5.79

    # 1. Dense central base (y in [0.0, 0.82])
    n_base = 1100
    y_base = rng.beta(1.2, 2.5, size=n_base) * 0.86
    spread_base = 0.08 + 0.18 * (y_base ** 0.90)
    x_base = rng.normal(0.0, spread_base)
    x_base = np.clip(x_base, -0.46, 0.46)

    # 2. Mid-body funnel points forming classic crisp two-arm volcano wings
    n_mid_l = 320
    y_ml = rng.uniform(0.55, 3.8, size=n_mid_l) ** 1.08
    mu_ml = -(0.16 + 0.105 * (y_ml ** 0.86))
    sig_ml = 0.060 + 0.020 * y_ml
    x_ml = rng.normal(mu_ml, sig_ml)
    x_ml = np.clip(x_ml, -0.66, -0.06)

    n_mid_r = 350
    y_mr = rng.uniform(0.55, 4.1, size=n_mid_r) ** 1.08
    mu_mr = +(0.17 + 0.105 * (y_mr ** 0.86))
    sig_mr = 0.060 + 0.020 * y_mr
    x_mr = rng.normal(mu_mr, sig_mr)
    x_mr = np.clip(x_mr, 0.06, 0.68)

    # 3. Sparse high-significance wing points (matching reference airy top half)
    n_hi_l = 34
    y_hl = rng.uniform(2.2, 4.25, size=n_hi_l)
    x_hl = -rng.uniform(0.38, 0.62, size=n_hi_l) + rng.normal(0.0, 0.032, size=n_hi_l)

    n_hi_r = 46
    y_hr = rng.uniform(2.2, 4.95, size=n_hi_r)
    x_hr = rng.uniform(0.36, 0.62, size=n_hi_r) + rng.normal(0.0, 0.035, size=n_hi_r)

    # 4. Characteristic subtle horizontal striations (rank-permutation p-value tiers)
    tier_specs = [
        (0.88, -0.44, 0.44, 42, 0.030),
        (1.06, -0.44, 0.42, 36, 0.026),
        (1.24, -0.46, 0.44, 38, 0.022),
        (1.42, -0.44, 0.44, 34, 0.020),
        (1.66, -0.42, 0.44, 28, 0.018),
        (1.92, -0.44, 0.46, 20, 0.016),
        (2.18, -0.46, 0.48, 18, 0.015),
        (2.42, -0.48, 0.50, 14, 0.014),
        (2.82, -0.50, 0.54, 12, 0.012),
        (3.33, -0.56, 0.64, 10, 0.010),
        (4.06, -0.62, 0.64, 8, 0.010),
        (4.84, 0.44, 0.75, 8, 0.008),
    ]
    tx_list, ty_list = [], []
    for y_t, xl, xr, cnt, jy in tier_specs:
        # Bias toward wings (leave small gap around 0 for high y)
        half = cnt // 2
        xs_l = rng.uniform(xl, -min(0.10 + 0.045 * y_t, 0.36), size=half) if xl < 0 else np.array([])
        xs_r = rng.uniform(max(0.10 + 0.045 * y_t, 0.06 if xl > 0 else 0.14), xr, size=cnt - half)
        if xl > 0:
            xs_l = np.array([])
            xs_r = rng.uniform(xl, xr, size=cnt)
        xs = np.concatenate([xs_l, xs_r])
        ys = y_t + rng.normal(0.0, jy, size=xs.size)
        tx_list.append(xs)
        ty_list.append(ys)

    # 5. Sparse outliers & realistic right/left ceiling points at y_cap = 5.79
    x_ceil = np.array([-1.04, -0.78, -0.70, -0.63, -0.44, 0.62, 0.87, 0.91])
    y_ceil = np.full_like(x_ceil, y_cap)

    x_out = np.array([
        -0.55, -0.52, -0.48, -0.37, -0.40, -0.34, -0.11, -0.09,
        0.70, 0.77, 0.80, 0.65, 0.56, 0.46, 0.48, 0.42,
    ])
    y_out = np.array([
        4.32, 3.85, 3.42, 0.77, 0.48, 0.28, 2.34, 2.66,
        2.39, 2.21, 4.30, 5.31, 4.84, 5.31, 4.94, 4.74,
    ])

    xs = np.concatenate([x_base, x_ml, x_mr, x_hl, x_hr, *tx_list, x_ceil, x_out])
    ys = np.concatenate([y_base, y_ml, y_mr, y_hl, y_hr, *ty_list, y_ceil, y_out])

    # Keep inside volcano domain bounds
    mask = (xs >= -1.55) & (xs <= 1.55) & (ys >= 0.0) & (ys <= y_cap)
    xs, ys = xs[mask], ys[mask]

    # Wider realistic V-notch above y=0.8 around x=0
    keep = ~((np.abs(xs) < 0.11) & (ys > 0.72))
    keep &= ~((np.abs(xs) < 0.21) & (ys > 1.35))
    keep &= ~((np.abs(xs) < 0.30) & (ys > 2.25))
    keep &= ~((np.abs(xs) < 0.36) & (ys > 3.25))
    xs, ys = xs[keep], ys[keep]

    # A few natural stray points near center-left
    x_stray = np.array([-0.19, -0.15, -0.22, -0.11, 0.17, 0.21, 0.19, 0.29, 0.31])
    y_stray = np.array([1.25, 1.48, 1.15, 0.92, 1.02, 1.32, 1.62, 1.95, 2.15])
    xs = np.concatenate([xs, x_stray])
    ys = np.concatenate([ys, y_stray])

    return xs, ys


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(42)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(5.5, 5.28), facecolor="#FFFFFF")
    # Invisible outer border anchor to stabilize bbox_inches='tight' aspect ratio
    fig.patches.append(
        Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            fill=False, edgecolor="#FFFFFF", linewidth=0.2,
            transform=fig.transFigure, zorder=0,
        )
    )

    ax = fig.add_axes([0.160, 0.175, 0.770, 0.640], facecolor="#FFFFFF")

    # Background volcano cloud
    bx, by = _generate_volcano_background(rng)
    if colors["recolor_mode"] == "cmap" and colors["cmap"] is not None:
        norm_val = np.clip((bx + 1.15) / 2.30, 0.0, 1.0)
        bg_rgba = colors["cmap"](0.15 + 0.70 * norm_val)
        bg_rgba[:, 3] = 0.75
        ax.scatter(bx, by, s=7.5, c=bg_rgba, edgecolors="none", zorder=2, rasterized=True)
    else:
        ax.scatter(bx, by, s=7.5, c=colors["bg_dot"], edgecolors="none", alpha=0.92, zorder=2, rasterized=True)

    # Highlighted focal points (domain-desensitized codes matching reference positions)
    # Format: (x, y, color_key, label, lx, ly, ha, va, boxed)
    highlights = [
        # Top-left dark gray reference nodes
        (-1.50, 5.79, "ctrl_gray", "节点A1", -1.36, 5.36, "center", "center", False),
        (-1.35, 5.79, "ctrl_gray", "节点A2", -1.27, 6.13, "center", "center", False),
        # Channel A, type 1 (orange)
        (-0.85, 5.79, "group_a1", "因子C1", -0.71, 6.13, "center", "center", False),
        (-0.73, 4.07, "group_a1", "因子C2", -0.82, 4.44, "center", "center", False),
        (-0.69, 4.04, "group_a1", "因子C3", -0.80, 3.68, "center", "center", False),
        (-0.58, 3.03, "group_a1", "因子C4", -0.54, 3.31, "center", "center", False),
        (-0.65, 2.58, "group_a1", "因子C5", -0.97, 2.59, "center", "center", True),
        (-0.57, 1.73, "group_a1", "因子C6", -0.86, 1.73, "center", "center", False),
        (-0.24, 1.38, "group_a1", "因子C7", -0.22, 1.69, "center", "center", False),
        # Channel B (golden amber)
        (0.06, 0.72, "group_b", "因子E1", -0.15, 1.08, "center", "center", False),
        (0.68, 4.29, "group_b", "因子E2", 0.67, 4.68, "center", "center", False),
        (0.48, 3.33, "group_b", "因子E3", 0.62, 3.66, "center", "center", False),
        # Channel A, type 2 (blue)
        (0.23, 0.62, "group_a2", "因子D1", 0.48, 0.90, "center", "center", False),
        (0.24, 0.56, "group_a2", "因子D2", 0.28, 0.24, "center", "center", False),
        (1.10, 5.79, "group_a2", "因子D3", 1.24, 6.14, "center", "center", False),
        # Top-right core highlighted node (black)
        (0.61, 5.79, "core_blk", "核心H1", 0.61, 6.18, "center", "center", True),
    ]

    # Plot highlighted dots first so all labels sit cleanly on top
    for x, y, ckey, _lbl, _lx, _ly, _ha, _va, _boxed in highlights:
        ax.scatter(
            [x], [y],
            s=52,
            color=colors[ckey],
            edgecolors="none",
            zorder=5,
            clip_on=False,
        )

    # Plot labels (italicized to preserve classic Nature factor-label typography)
    for _x, _y, _ckey, lbl, lx, ly, ha, va, boxed in highlights:
        bbox_kw = (
            dict(boxstyle="square,pad=0.22", facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.85)
            if boxed else None
        )
        txt = ax.text(
            lx, ly, lbl,
            fontsize=11.0,
            fontstyle="italic",
            color="#111111",
            ha=ha, va=va,
            bbox=bbox_kw,
            zorder=7,
            clip_on=False,
        )
        if not boxed:
            txt.set_path_effects([pe.withStroke(linewidth=2.2, foreground="#FFFFFF", alpha=0.88)])

    # Top directional dashed arrows and headings (using axes/data coords above y=6)
    arrow_y = 6.60
    left_arrow = FancyArrowPatch(
        (-0.46, arrow_y), (-1.42, arrow_y),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linestyle=(0, (3.2, 2.4)),
        linewidth=1.15,
        color=colors["arrow"],
        mutation_scale=1.0,
        clip_on=False,
        zorder=4,
    )
    right_arrow = FancyArrowPatch(
        (0.41, arrow_y), (1.37, arrow_y),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linestyle=(0, (3.2, 2.4)),
        linewidth=1.15,
        color=colors["arrow"],
        mutation_scale=1.0,
        clip_on=False,
        zorder=4,
    )
    ax.add_patch(left_arrow)
    ax.add_patch(right_arrow)

    ax.text(-0.94, 6.76, "负向敏感", fontsize=11.5, color="#111111", ha="center", va="bottom", clip_on=False)
    ax.text(0.89, 6.76, "正向防护", fontsize=11.5, color="#111111", ha="center", va="bottom", clip_on=False)

    # Axes styling matching Nature crisp style
    ax.set_xlim(-1.60, 1.60)
    ax.set_ylim(0.0, 6.0)

    ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax.set_xticklabels(["−1.5", "−1.0", "−0.5", "0", "0.5", "1.0", "1.5"], fontsize=11.2, color="#111111")
    ax.set_yticks([0, 1, 2, 3, 4, 5, 6])
    ax.set_yticklabels(["0", "1", "2", "3", "4", "5", "6"], fontsize=11.2, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.85, color="#1A1A1A", pad=5.0)

    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=12.2, color="#111111", labelpad=8)
    ax.set_xlabel("信号丰度相对变化量（$\\log_2$）\n（实验组 对比 基线组）", fontsize=11.5, color="#111111", labelpad=8, linespacing=1.28)

    # Bottom-right legend (frameless, matching reference spacing)
    legend_handles = [
        plt.Line2D([0], [0], marker="o", linestyle="none", markersize=6.8,
                   markerfacecolor=colors["group_a1"], markeredgecolor="none", label="通道甲（A型）"),
        plt.Line2D([0], [0], marker="o", linestyle="none", markersize=6.8,
                   markerfacecolor=colors["group_a2"], markeredgecolor="none", label="通道甲（B型）"),
        plt.Line2D([0], [0], marker="o", linestyle="none", markersize=6.8,
                   markerfacecolor=colors["group_b"], markeredgecolor="none", label="通道乙"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower right",
        bbox_to_anchor=(1.03, 0.04),
        frameon=False,
        fontsize=10.6,
        handletextpad=0.35,
        labelspacing=0.45,
        borderpad=0.2,
    )

    # Panel letter "b" in top-left corner
    fig.text(0.055, 0.878, "b", fontsize=19, fontweight="bold", color="#000000", ha="left", va="bottom")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
