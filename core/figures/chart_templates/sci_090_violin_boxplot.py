"""1:1 replicated template d00090 (Nature Aging style) — 三联高密分组散点—箱线统计对比面板."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Use exact original Nature Aging palette by default, or live NewMathAgent theme when set."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        return {
            "grp_a": pal[0],
            "grp_b": pal[1],
            "top_dot": pal[2] if len(pal) > 2 else "#E64B35",
            "top_text": pal[2] if len(pal) > 2 else "#E64B35",
            "low_dot": "#1F2937",
            "line": "#111827",
        }
    return {
        # Exact original-sampled Nature Aging palette: hot rose-magenta / neutral gray / coral-red
        "grp_a": "#E81C66",     # deepens visually to #8C0E3D wine-berry over dense charcoal scatter
        "grp_b": "#969394",     # neutral slate gray matching original right box
        "top_dot": "#F33A3F",   # vivid coral-red top-10% tail (blends toward #FAA7A9 on overlaps)
        "top_text": "#E32227",  # crisp red significance annotation
        "low_dot": "#161616",   # high-density charcoal stipple
        "line": "#121212",      # sharp ink spines, box outline, whiskers & median
    }


def _gen_skew_cluster(
    rng: np.random.Generator,
    n: int,
    loc: float,
    scale: float,
    upper_tail_amp: float,
    lower_tail_amp: float,
    clip_low: float,
    clip_high: float,
) -> np.ndarray:
    """Synthesize dense, realistic continuous distribution with natural upper/lower tails."""
    core_n = int(n * 0.80)
    hi_n = int(n * 0.11)
    lo_n = n - core_n - hi_n

    core = rng.normal(loc=loc, scale=scale, size=core_n)
    hi = loc + scale * (1.28 + rng.exponential(scale=upper_tail_amp, size=hi_n))
    lo = loc - scale * (1.30 + rng.exponential(scale=lower_tail_amp, size=lo_n))
    vals = np.concatenate([core, hi, lo])
    vals = np.clip(vals, clip_low, clip_high)
    rng.shuffle(vals)
    return vals


def _draw_dense_box_scatter(
    ax: plt.Axes,
    x_center: float,
    vals: np.ndarray,
    box_color: str,
    colors: dict[str, str],
    rng: np.random.Generator,
    box_width: float = 0.66,
    jitter_half: float = 0.285,
    dot_size: float = 9.0,
    top_quantile: float = 0.90,
) -> dict[str, float]:
    """Render Nature Aging style high-density jittered scatter + translucent box overlay."""
    q25, med, q75 = np.quantile(vals, [0.25, 0.50, 0.75])
    iqr = q75 - q25
    w_lo = float(np.min(vals[vals >= q25 - 1.5 * iqr]))
    w_hi = float(np.max(vals[vals <= q75 + 1.5 * iqr]))
    cutoff = float(np.quantile(vals, top_quantile))

    # Taper jitter slightly in far sparse tails for natural violin-like scatter envelope
    norm_dev = np.abs(vals - med) / max(iqr * 1.65, 1e-6)
    jitter_scale = jitter_half * np.clip(1.06 - 0.18 * np.maximum(norm_dev - 0.7, 0.0), 0.58, 1.0)
    # Mix uniform + truncated normal jitter for balanced horizontal packing (no hard boxy wall)
    u_jit = rng.uniform(-1.0, 1.0, size=vals.size) * 0.78 + rng.normal(0.0, 0.28, size=vals.size)
    u_jit = np.clip(u_jit, -1.0, 1.0)
    xs = x_center + u_jit * jitter_scale

    is_top = vals >= cutoff
    # Bottom 90% dense charcoal scatter
    ax.scatter(
        xs[~is_top],
        vals[~is_top],
        s=dot_size,
        c=colors["low_dot"],
        alpha=0.36,
        linewidths=0.0,
        edgecolors="none",
        rasterized=False,
        zorder=2,
    )
    # Top 10% vivid coral-red scatter
    ax.scatter(
        xs[is_top],
        vals[is_top],
        s=dot_size * 1.06,
        c=colors["top_dot"],
        alpha=0.40,
        linewidths=0.0,
        edgecolors="none",
        rasterized=False,
        zorder=2.4,
    )

    # Whiskers (vertical thin black lines, no end caps — matching Nature Aging aesthetic)
    ax.plot(
        [x_center, x_center],
        [w_lo, q25],
        color=colors["line"],
        linewidth=1.0,
        solid_capstyle="butt",
        zorder=3.8,
    )
    ax.plot(
        [x_center, x_center],
        [q75, w_hi],
        color=colors["line"],
        linewidth=1.0,
        solid_capstyle="butt",
        zorder=3.8,
    )

    # Translucent filled box sitting over scatter so dots show through richly
    box_fill = Rectangle(
        (x_center - box_width / 2.0, q25),
        box_width,
        q75 - q25,
        facecolor=box_color,
        edgecolor="none",
        alpha=0.56,
        zorder=3.0,
    )
    ax.add_patch(box_fill)

    # Crisp opaque box border + median line
    box_edge = Rectangle(
        (x_center - box_width / 2.0, q25),
        box_width,
        q75 - q25,
        facecolor="none",
        edgecolor=colors["line"],
        linewidth=1.05,
        zorder=4.0,
    )
    ax.add_patch(box_edge)
    ax.plot(
        [x_center - box_width / 2.0, x_center + box_width / 2.0],
        [med, med],
        color=colors["line"],
        linewidth=1.25,
        solid_capstyle="butt",
        zorder=4.2,
    )

    return {"q25": q25, "med": med, "q75": q75, "cutoff": cutoff, "w_hi": w_hi}


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    rng = np.random.default_rng(20240901)

    fig, axes = plt.subplots(1, 3, figsize=(10.2, 5.14), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.095, right=0.985, bottom=0.145, top=0.77, wspace=0.34)

    # Panel specifications faithfully matching original distributions, scales & layout
    panels = [
        {
            "xlabel": "阶段一\n初始采样集",
            "ylim": (-0.08, 4.22),
            "yticks": [0, 1, 2, 3, 4],
            "n_a": 1220,
            "n_b": 1200,
            "a_params": (1.68, 0.44, 0.65, 0.72, 0.14, 3.82),
            "b_params": (1.76, 0.46, 0.62, 0.75, 0.44, 3.95),
            "top_annot": "前 10%\n$Z^{\\mathrm{high}}$\n> 组 B\n$P = 0.0286$",
            "top_y": 2.95,
            "med_annot": "中位数\n$P < 0.0001$",
            "med_y": 1.66,
            "dot_size": 8.6,
        },
        {
            "xlabel": "阶段二\n早期基准组",
            "ylim": (1.35, 3.05),
            "yticks": [1.5, 2.0, 2.5, 3.0],
            "n_a": 1060,
            "n_b": 1080,
            "a_params": (1.99, 0.215, 0.85, 0.78, 1.43, 2.91),
            "b_params": (1.99, 0.230, 0.78, 0.80, 1.42, 2.95),
            "top_annot": "前 10%\n$Z^{\\mathrm{high}}$\n> 组 B\n$P = 0.006$",
            "top_y": 2.61,
            "med_annot": "中位数\n$P = \\mathrm{NS}$",
            "med_y": 1.99,
            "dot_size": 9.2,
        },
        {
            "xlabel": "阶段三\n高负载工况 ($>55$)",
            "ylim": (1.32, 3.05),
            "yticks": [1.5, 2.0, 2.5, 3.0],
            "n_a": 1080,
            "n_b": 1100,
            "a_params": (2.07, 0.235, 0.68, 0.88, 1.41, 2.88),
            "b_params": (2.01, 0.245, 0.76, 0.82, 1.40, 2.94),
            "top_annot": "前 10%\n$Z^{\\mathrm{high}}$\n< 组 B\n$P = 0.0145$",
            "top_y": 2.62,
            "med_annot": "中位数\n$P < 0.0001$",
            "med_y": 2.01,
            "dot_size": 9.2,
        },
    ]

    x_a, x_b = 1.0, 1.92
    for ax, spec in zip(axes, panels):
        ax.set_facecolor("#FFFFFF")
        vals_a = _gen_skew_cluster(rng, spec["n_a"], *spec["a_params"])
        vals_b = _gen_skew_cluster(rng, spec["n_b"], *spec["b_params"])

        _draw_dense_box_scatter(
            ax,
            x_a,
            vals_a,
            colors["grp_a"],
            colors,
            rng,
            box_width=0.72,
            jitter_half=0.31,
            dot_size=spec["dot_size"],
        )
        _draw_dense_box_scatter(
            ax,
            x_b,
            vals_b,
            colors["grp_b"],
            colors,
            rng,
            box_width=0.72,
            jitter_half=0.31,
            dot_size=spec["dot_size"],
        )

        # Despined crisp Nature style; bottom spine spans cleanly under the two groups only
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(colors["line"])
        ax.spines["left"].set_linewidth(1.0)
        ax.spines["bottom"].set_color(colors["line"])
        ax.spines["bottom"].set_linewidth(1.0)
        ax.spines["bottom"].set_bounds(x_a - 0.44, x_b + 0.44)

        ax.set_xlim(0.46, 3.38)
        ax.set_ylim(*spec["ylim"])
        ax.set_yticks(spec["yticks"])
        ax.tick_params(axis="y", which="major", direction="out", length=4.2, width=0.95, colors=colors["line"], labelsize=10.5, pad=4)
        ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

        ax.set_ylabel("指标 $Z$ 响应值", fontsize=11.5, color=colors["line"], labelpad=6)

        # Centered 2-line cohort label underneath the short bottom spine bar
        ax.text(
            (x_a + x_b) / 2.0,
            -0.042,
            spec["xlabel"],
            transform=ax.get_xaxis_transform(),
            ha="center",
            va="top",
            fontsize=11.0,
            color=colors["line"],
            linespacing=1.28,
        )

        # Right-side statistical annotations (matching Nature Aging placement)
        ax.text(
            x_b + 0.50,
            spec["top_y"],
            spec["top_annot"],
            ha="left",
            va="center",
            fontsize=9.8,
            color=colors["top_text"],
            linespacing=1.28,
        )
        ax.text(
            x_b + 0.50,
            spec["med_y"],
            spec["med_annot"],
            ha="left",
            va="center",
            fontsize=9.8,
            color=colors["line"],
            linespacing=1.28,
        )

    # Top-left panel tag ("i") matching the original Nature Aging layout
    fig.text(0.036, 0.915, "i", fontsize=20, fontweight="bold", color=colors["line"], ha="left", va="center")

    # Clean inline legend strip sitting directly above the left subplot
    fig.text(0.072, 0.838, "实测队列", fontsize=12.0, color=colors["line"], ha="left", va="center")
    swatch_a = mpatches.Patch(facecolor=colors["grp_a"], edgecolor=colors["line"], linewidth=0.9, label="组 A")
    swatch_b = mpatches.Patch(facecolor=colors["grp_b"], edgecolor=colors["line"], linewidth=0.9, label="组 B")
    fig.legend(
        handles=[swatch_a, swatch_b],
        loc="center left",
        bbox_to_anchor=(0.148, 0.838),
        ncol=2,
        frameon=False,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.45,
        columnspacing=1.35,
        fontsize=10.8,
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00090.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
