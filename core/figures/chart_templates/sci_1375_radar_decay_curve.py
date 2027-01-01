import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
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
    default_discrete = ["#009ED9", "#CBD98E", "#6CC16E", "#E6602A", "#E86DA0"]
    default_cmap_stops = [
        (0.00, "#D95B2B"),
        (0.16, "#E8966E"),
        (0.30, "#F0C4A9"),
        (0.45, "#E8E0DA"),
        (0.58, "#BCE0EC"),
        (0.74, "#6CC3E0"),
        (0.88, "#1F96C1"),
        (1.00, "#0086C3"),
    ]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        discrete = pal[:5]
        # Also recolor continuous map sharply from palette stops when no explicit cmap is set
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "nma_recolor_div", [pal[3 % len(pal)], pal[4 % len(pal)], "#EAEAEA", pal[1 % len(pal)], pal[0]]
            )
    else:
        discrete = default_discrete
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = mcolors.LinearSegmentedColormap.from_list("nmi_lifetime", default_cmap_stops)

    return discrete, cmap


def _generate_degradation_curves(n_cells=401, seed=42):
    """Synthesize realistic multi-regime degradation trajectories (0..1500 cycles)."""
    rng = np.random.default_rng(seed)
    cycles = np.arange(0, 1501, 2, dtype=float)
    n_t = cycles.size

    # Lifetime distribution spanning 142 to 4049 cycles matching visual color density
    u = rng.random(n_cells)
    lifetimes = np.empty(n_cells, dtype=float)
    for i in range(n_cells):
        r = u[i]
        if r < 0.22:
            lifetimes[i] = rng.uniform(142, 1050)
        elif r < 0.54:
            lifetimes[i] = rng.uniform(1050, 2250)
        elif r < 0.90:
            lifetimes[i] = rng.uniform(2250, 3450)
        else:
            lifetimes[i] = rng.uniform(3450, 4049)
    # Pin min and max exact endpoints
    lifetimes[0] = 142.0
    lifetimes[1] = 4049.0

    # Shuffle draw order slightly so colors interleave cleanly
    order = rng.permutation(n_cells)
    lifetimes = lifetimes[order]

    curves = np.empty((n_cells, n_t), dtype=float)
    for i, life in enumerate(lifetimes):
        norm_l = (life - 142.0) / (4049.0 - 142.0)

        # Initial capacity matching original b2 band structure:
        # high-capacity 1.02-1.05 are pale grey/beige (mid-life),
        # cyan curves cluster cleanly at 0.95-1.025 (with a lower stepped band 0.93-0.96),
        # short-life peach/orange curves sit lower at 0.91-0.985.
        if 0.35 < norm_l < 0.62 and rng.random() < 0.08:
            c0 = rng.uniform(1.018, 1.046)
        elif norm_l < 0.25:
            c0 = np.clip(rng.normal(0.955, 0.020), 0.910, 0.992)
        elif norm_l < 0.56:
            c0 = np.clip(rng.normal(0.976, 0.015), 0.936, 1.012)
        else:
            c0 = np.clip(rng.normal(0.996, 0.016), 0.942, 1.028)

        # Optional mild formation/activation bump in first 10-30 cycles
        bump = 0.0
        if rng.random() < 0.50:
            amp = rng.uniform(0.002, 0.013)
            tau = rng.uniform(6.0, 22.0)
            bump = amp * (1.0 - np.exp(-cycles / tau))

        # Target drop to 0.80 near `life`, with mild dispersion
        eff_life = life * rng.uniform(0.84, 1.16)
        eff_life = max(eff_life, 105.0)

        # Power-law / knee degradation shape
        if norm_l < 0.25:
            p = rng.uniform(1.08, 1.48)
            drop_at_life = c0 - 0.80 + rng.uniform(0.008, 0.032)
            rate = drop_at_life / (eff_life ** p)
            decay = rate * (cycles ** p)
        elif norm_l < 0.56:
            p = rng.uniform(1.18, 1.80)
            lin = rng.uniform(0.018, 0.055) * (cycles / 1000.0)
            knee = (0.14 + rng.uniform(-0.025, 0.035)) * ((cycles / eff_life) ** p)
            decay = lin + knee
        else:
            # Long-life gentle fade reaching ~0.86-0.93 at cycle 1500
            end_target = rng.uniform(0.862, 0.932)
            total_fade = max(0.032, (c0 + (0.005 if isinstance(bump, np.ndarray) else 0.0)) - end_target)
            p = rng.uniform(0.95, 1.40)
            decay = total_fade * ((cycles / 1500.0) ** p)

        # Subtle periodic step drops on a subset of medium-long-life blue curves
        step_offset = np.zeros_like(cycles)
        if norm_l > 0.52 and rng.random() < 0.14:
            step_period = rng.uniform(95.0, 175.0)
            step_size = rng.uniform(0.004, 0.012)
            n_steps = np.floor(cycles / step_period)
            step_offset = -step_size * n_steps
            c0 = np.clip(c0 - rng.uniform(0.020, 0.042), 0.932, 0.978)

        # Very mild measurement noise
        noise = rng.normal(0.0, 0.00050, size=n_t)
        if rng.random() < 0.25:
            ripple = np.cumsum(rng.normal(0.0, 0.00018, size=n_t))
            ripple -= np.linspace(ripple[0], ripple[-1], n_t)
            noise += ripple

        y = c0 + bump - decay + step_offset + noise
        curves[i] = y

    return cycles, curves, lifetimes


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    discrete_colors, cmap = _resolve_colors()

    # Exact aspect ratio matching reference (2164x529 -> AR = 4.091)
    fig = plt.figure(figsize=(14.5, 3.55), dpi=240, facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: 5-axis circular radar chart + legend
    # ------------------------------------------------------------------
    # Keep physical aspect 1:1 with generous diameter matching original
    ax_a = fig.add_axes([0.044, 0.062, 0.212, 0.865])
    ax_a.set_xlim(-1.14, 1.14)
    ax_a.set_ylim(-1.08, 1.13)
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.axis("off")

    n_vars = 5
    # Clockwise starting from top (90 deg)
    angles = np.pi / 2.0 - np.arange(n_vars) * (2.0 * np.pi / n_vars)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    # Concentric grid circles (3 inner grey rings + 1 outer black border)
    theta_circle = np.linspace(0, 2 * np.pi, 360)
    r_outer = 1.00
    for r_ring in (0.25, 0.50, 0.75):
        ax_a.plot(
            r_ring * np.cos(theta_circle),
            r_ring * np.sin(theta_circle),
            color="#9A9A9A",
            lw=0.95,
            zorder=1,
        )
    ax_a.plot(
        r_outer * np.cos(theta_circle),
        r_outer * np.sin(theta_circle),
        color="#111111",
        lw=1.15,
        zorder=2,
    )

    # Radial spokes from origin to outer black circle
    for c, s in zip(cos_a, sin_a):
        ax_a.plot([0.0, r_outer * c], [0.0, r_outer * s], color="#9A9A9A", lw=0.90, zorder=1)

    # Radar normalized values (This study vertices lie cleanly at r = 0.75)
    series_data = [
        ("本研究", [0.75, 0.75, 0.75, 0.75, 0.75], discrete_colors[0], 0.20, 1.45, 5.0, 4),
        ("MATR", [0.42, 0.23, 0.42, 0.16, 0.18], discrete_colors[1], 0.16, 1.25, 4.6, 5),
        ("HUST", [0.42, 0.14, 0.44, 0.15, 0.15], discrete_colors[2], 0.15, 1.25, 4.5, 6),
        ("SNL", [0.42, 0.11, 0.10, 0.45, 0.45], discrete_colors[3], 0.16, 1.30, 4.6, 7),
        ("CALCE", [0.04, 0.11, 0.04, 0.04, 0.04], discrete_colors[4], 0.22, 1.15, 3.6, 8),
    ]

    for label, vals, color, fill_alpha, lw, ms, zo in series_data:
        r_vals = np.array(vals, dtype=float)
        xs = r_vals * cos_a
        ys = r_vals * sin_a
        xs_c = np.append(xs, xs[0])
        ys_c = np.append(ys, ys[0])
        ax_a.fill(xs_c, ys_c, color=color, alpha=fill_alpha, zorder=zo - 0.5)
        ax_a.plot(xs_c, ys_c, color=color, lw=lw, zorder=zo)
        ax_a.scatter(xs, ys, color=color, s=ms * ms, zorder=zo + 0.3, edgecolors="none")

    # Outer spoke category labels (localized & desensitized)
    spoke_labels = [
        ("封装结构", 0.00, 1.055, "center", "bottom"),
        ("样本总数", 1.055, 0.34, "left", "center"),
        ("循环工况", 0.635, -0.88, "left", "top"),
        ("环境温度", -0.635, -0.88, "right", "top"),
        ("电极材料", -1.055, 0.34, "right", "center"),
    ]
    for txt, lx, ly, ha, va in spoke_labels:
        ax_a.text(lx, ly, txt, fontsize=10.5, color="#111111", ha=ha, va=va)

    # Numeric tick annotations inside the radar chart (generous offsets to avoid overlaps)
    tick_annots = [
        # Spoke 0: 封装结构 (top)
        ("2", -0.075, 0.80, "right", "center"),
        ("1", -0.075, 0.45, "right", "center"),
        # Spoke 1: 样本总数 (top-right)
        ("401", 0.725, 0.325, "center", "bottom"),
        ("240", 0.420, 0.240, "center", "bottom"),
        # Spoke 2: 循环工况 (bottom-right)
        ("168", 0.515, -0.665, "left", "center"),
        ("100", 0.325, -0.450, "left", "center"),
        # Spoke 3: 环境温度 (bottom-left)
        ("5", -0.375, -0.700, "center", "top"),
        ("3", -0.235, -0.460, "center", "top"),
        # Spoke 4: 电极材料 (top-left)
        ("5", -0.765, 0.165, "center", "top"),
        ("3", -0.460, 0.065, "center", "top"),
    ]
    for txt, tx, ty, ha, va in tick_annots:
        ax_a.text(tx, ty, txt, fontsize=9.0, color="#111111", ha=ha, va=va, zorder=10)

    # Legend to the right of Panel a
    legend_handles = [
        Line2D(
            [0],
            [0],
            color=color,
            lw=1.5,
            marker="o",
            markersize=4.8,
            markerfacecolor=color,
            markeredgecolor=color,
            label=name,
        )
        for name, _, color, *_ in series_data
    ]
    leg = ax_a.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(1.22, 0.50),
        frameon=False,
        fontsize=10.3,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.62,
    )
    for text in leg.get_texts():
        text.set_color("#111111")

    # ------------------------------------------------------------------
    # Panel b: Two cycle degradation panels + shared colorbar
    # ------------------------------------------------------------------
    cycles, curves, lifetimes = _generate_degradation_curves(n_cells=401, seed=42)
    norm = mcolors.Normalize(vmin=142.0, vmax=4049.0)

    # Exact geometry matching reference (2164x529)
    ax_b1 = fig.add_axes([0.444, 0.164, 0.212, 0.758])
    ax_b2 = fig.add_axes([0.712, 0.164, 0.212, 0.758])
    cax = fig.add_axes([0.932, 0.164, 0.0110, 0.758])

    mask_zoom = cycles <= 100.0
    cycles_zoom = cycles[mask_zoom]

    for y, life in zip(curves, lifetimes):
        col = cmap(norm(life))
        ax_b1.plot(cycles, y, color=col, lw=0.56, alpha=0.33, rasterized=False)
        ax_b2.plot(cycles_zoom, y[mask_zoom], color=col, lw=0.60, alpha=0.36, rasterized=False)

    # Formatting Panel b1 (0..1500 cycles)
    ax_b1.set_xlim(0, 1500)
    ax_b1.set_ylim(0.80, 1.06)
    ax_b1.set_xticks([0, 250, 500, 750, 1000, 1250, 1500])
    ax_b1.xaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
    ax_b1.set_yticks([0.80, 0.85, 0.90, 0.95, 1.00, 1.05])
    ax_b1.set_yticklabels([f"{v:.2f}" for v in [0.80, 0.85, 0.90, 0.95, 1.00, 1.05]])
    ax_b1.set_xlabel("循环次数", fontsize=10.8, labelpad=6, color="#111111")
    ax_b1.set_ylabel("归一化放电容量", fontsize=10.8, labelpad=6, color="#111111")
    ax_b1.tick_params(axis="both", which="major", labelsize=9.2, direction="out", length=4.2, width=0.85, colors="#111111")
    for sp in ax_b1.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.85)

    # Formatting Panel b2 (0..100 cycles zoom)
    ax_b2.set_xlim(0, 100)
    ax_b2.set_ylim(0.85, 1.06)
    ax_b2.set_xticks([0, 20, 40, 60, 80, 100])
    ax_b2.set_yticks([0.85, 0.90, 0.95, 1.00, 1.05])
    ax_b2.set_yticklabels([f"{v:.2f}" for v in [0.85, 0.90, 0.95, 1.00, 1.05]])
    ax_b2.set_xlabel("循环次数", fontsize=10.8, labelpad=6, color="#111111")
    ax_b2.tick_params(axis="both", which="major", labelsize=9.2, direction="out", length=4.2, width=0.85, colors="#111111")
    for sp in ax_b2.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.85)

    # Shared colorbar on the far right
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb_ticks = [142, 923, 1704, 2486, 3267, 4049]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([f"{t:,}" for t in cb_ticks])
    cb.ax.tick_params(labelsize=9.0, direction="out", length=3.5, width=0.8, colors="#111111", pad=4)
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.85)
    cb.set_label("电池寿命（循环次数）", fontsize=10.5, labelpad=10, color="#111111", rotation=270, va="bottom")

    # Panel labels (bold lowercase, matching Nature Machine Intelligence style)
    fig.text(0.008, 0.945, "a", fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.398, 0.945, "b", fontsize=13.5, fontweight="bold", color="#000000", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
