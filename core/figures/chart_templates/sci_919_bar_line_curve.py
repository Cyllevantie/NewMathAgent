# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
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

# Original Cell Metab 6-series palette (extracted colors faithfully tuned)
_DEFAULT_COLORS = [
    "#58678C",  # 基准工况 / 对照组 (slate blue)
    "#A6B5CE",  # 工况组 A (light steel blue)
    "#D4AA7D",  # 工况组 B (warm tan)
    "#F2D6B5",  # 工况组 C (pale peach)
    "#9B9A9A",  # 工况组 D (medium gray)
    "#C9C9C9",  # 工况组 E (light gray)
]


def _resolve_colors(n: int = 6) -> list[str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [mcolors.to_hex(cmap(v)) for v in np.linspace(0.15, 0.85, n)]
    return [_DEFAULT_COLORS[i % len(_DEFAULT_COLORS)] for i in range(n)]


def _darken(color: str, factor: float = 0.72) -> tuple[float, float, float]:
    r, g, b = mcolors.to_rgb(color)
    return (r * factor, g * factor, b * factor)


def _beeswarm_offsets(values: np.ndarray, width: float = 0.44, tol: float = 0.08) -> np.ndarray:
    """Deterministic symmetric horizontal offsets preventing dot overlaps."""
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    order = np.argsort(vals)
    offsets = np.zeros(n, dtype=float)
    placed: list[tuple[float, float]] = []  # (y_norm, x_off)

    v_span = max(float(vals.max() - vals.min()), 1e-6)
    y_norm = (vals - vals.min()) / v_span

    # Try center first, then symmetric steps outward
    candidates = [0.0]
    for k in range(1, 10):
        step = k * (width / 7.5)
        candidates.extend([-step, step])

    for idx in order:
        yi = float(y_norm[idx])
        best_x = 0.0
        min_penalty = float("inf")
        for cx in candidates:
            if abs(cx) > width * 0.55:
                continue
            ok = True
            penalty = abs(cx) * 0.05
            for py, px in placed:
                dy = (yi - py) / max(tol, 1e-6)
                dx = (cx - px) / (width * 0.30)
                dist = np.hypot(dx, dy)
                if dist < 1.0:
                    ok = False
                    penalty += (1.0 - dist) * 10.0
            if ok:
                best_x = cx
                break
            if penalty < min_penalty:
                min_penalty = penalty
                best_x = cx
        offsets[idx] = best_x
        placed.append((yi, best_x))
    return offsets


def _draw_bracket(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y: float,
    label: str,
    fontsize: float = 8.8,
    lw: float = 0.9,
    text_pad: float = 0.025,
    x_text: float | None = None,
) -> None:
    ax.plot([x1, x2], [y, y], color="#111111", lw=lw, solid_capstyle="butt", clip_on=False)
    ymin, ymax = ax.get_ylim()
    yt = y + (ymax - ymin) * text_pad
    tx = (x1 + x2) / 2.0 if x_text is None else x_text
    ax.text(
        tx,
        yt,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color="#111111",
        clip_on=False,
    )


def _style_bar_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.0, colors="#111111")


def _plot_bar_scatter(
    ax: plt.Axes,
    groups: list[np.ndarray],
    colors: list[str],
    bar_width: float = 0.64,
    dot_size: float = 28.0,
    dot_lw: float = 0.95,
    swarm_width: float = 0.42,
    swarm_tol: float = 0.22,
    capsize: float = 3.6,
    err_lw: float = 0.95,
    manual_offsets: list[np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    x = np.arange(len(groups))
    means = np.array([np.mean(g) for g in groups], dtype=float)
    sds = np.array([np.std(g, ddof=1) for g in groups], dtype=float)

    for i, (g, col) in enumerate(zip(groups, colors)):
        ax.bar(
            x[i],
            means[i],
            width=bar_width,
            color=col,
            edgecolor="none",
            zorder=2,
        )
        ec = _darken(col, 0.72)
        ax.errorbar(
            x[i],
            means[i],
            yerr=[[0.0], [sds[i]]],
            fmt="none",
            ecolor=ec,
            elinewidth=err_lw,
            capsize=capsize,
            capthick=err_lw,
            zorder=3,
        )
        if manual_offsets is not None:
            dx = manual_offsets[i]
        else:
            dx = _beeswarm_offsets(g, width=swarm_width, tol=swarm_tol)
        ax.scatter(
            np.full_like(g, x[i], dtype=float) + dx,
            g,
            s=dot_size,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidths=dot_lw,
            zorder=4,
            clip_on=False,
        )
    return means, sds


def main() -> None:
    colors = _resolve_colors(6)

    # Exact aspect ratio matching 1984 x 851 (AR = 2.3314)
    fig = plt.figure(figsize=(11.657, 5.000), facecolor="#FFFFFF")

    # Subtle corner anchors lock tight bounding box strictly to exact figure AR
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.001, 0.999], [0.001, 0.999], marker=".", markersize=0.5, linestyle="none", color="#FFFFFF")

    # =========================================================================
    # Data (faithful reconstruction of all 3 panels)
    # =========================================================================
    labels_r = ["基准工况", "工况组 A", "工况组 B", "工况组 C", "工况组 D", "工况组 E"]
    labels_s = ["对照组", "工况组 A", "工况组 B", "工况组 C", "工况组 D", "工况组 E"]
    labels_t = ["对照组", "工况组 A1", "工况组 B", "工况组 C", "工况组 D", "工况组 E"]

    # Panel R: n = 6 per group
    data_r = [
        np.array([3.65, 3.92, 4.18, 4.55, 4.72, 4.82]),  # mean ~4.31
        np.array([1.48, 1.56, 1.82, 2.01, 2.18, 2.48]),  # mean ~1.92
        np.array([2.48, 2.98, 3.45, 3.51, 3.58, 4.10]),  # mean ~3.35
        np.array([3.61, 3.69, 3.74, 3.82, 4.46, 4.65]),  # mean ~4.00
        np.array([3.32, 3.41, 3.68, 4.56, 4.80, 4.98]),  # mean ~4.13
        np.array([3.62, 3.98, 4.24, 4.38, 4.82, 4.95]),  # mean ~4.33
    ]
    offsets_r = [
        np.array([-0.12, -0.04, -0.18, 0.16, 0.08, -0.18]),
        np.array([-0.20, 0.18, -0.16, -0.18, -0.15, 0.18]),
        np.array([0.00, 0.00, -0.20, 0.02, 0.20, 0.04]),
        np.array([-0.20, 0.00, 0.20, -0.08, -0.08, 0.14]),
        np.array([-0.22, 0.20, -0.04, -0.14, -0.14, 0.18]),
        np.array([0.00, 0.10, -0.18, 0.22, -0.14, 0.18]),
    ]

    # Panel S: n = 10 per group
    data_s = [
        np.array([3.5, 5.1, 5.5, 6.2, 6.5, 7.6, 8.8, 10.6, 14.3, 16.2]),   # mean ~8.43
        np.array([13.0, 14.9, 15.8, 16.9, 19.6, 20.6, 20.8, 21.2, 21.6, 25.0]),  # mean ~18.94
        np.array([11.4, 11.6, 12.1, 13.0, 13.3, 14.2, 15.1, 15.7, 16.4, 16.6]),  # mean ~13.94
        np.array([5.0, 5.5, 6.1, 6.5, 6.9, 7.3, 7.6, 8.6, 8.9, 10.1]),     # mean ~7.25
        np.array([4.6, 5.8, 6.7, 7.3, 8.4, 9.2, 10.0, 10.6, 11.2, 12.9]),  # mean ~8.67
        np.array([4.4, 6.3, 7.2, 7.5, 8.0, 8.5, 9.8, 11.0, 11.4, 13.1]),   # mean ~8.72
    ]
    offsets_s = [
        np.array([0.00, -0.05, 0.18, -0.22, 0.04, 0.18, 0.00, -0.10, 0.02, -0.04]),
        np.array([-0.08, 0.16, -0.16, 0.02, -0.18, -0.02, 0.20, -0.14, 0.06, 0.00]),
        np.array([-0.18, 0.04, 0.22, -0.14, 0.10, -0.04, 0.16, 0.08, -0.20, -0.02]),
        np.array([-0.16, 0.14, -0.06, 0.18, -0.18, 0.02, 0.18, -0.16, 0.04, 0.20]),
        np.array([-0.20, 0.18, -0.16, 0.06, -0.14, 0.16, -0.14, 0.14, -0.06, 0.02]),
        np.array([-0.02, -0.16, 0.18, -0.18, 0.02, -0.06, 0.14, -0.16, 0.06, 0.20]),
    ]

    # Panel T: time course (min)
    time_x = np.array([0, 15, 30, 60, 90, 120], dtype=float)
    series_t = [
        (np.array([4.8, 14.9, 20.1, 13.2, 8.1, 7.9]), np.array([0.5, 1.8, 1.6, 1.5, 0.9, 1.1]), "s", 6.2),
        (np.array([4.9, 21.8, 28.9, 21.6, 13.8, 10.6]), np.array([0.4, 1.9, 1.8, 2.2, 1.2, 0.9]), "^", 6.8),
        (np.array([4.8, 17.5, 24.5, 15.6, 10.3, 9.3]), np.array([0.5, 2.3, 3.0, 2.0, 1.1, 1.1]), "o", 6.4),
        (np.array([4.9, 16.5, 19.3, 14.6, 9.0, 6.2]), np.array([0.4, 2.2, 4.4, 2.5, 1.5, 0.8]), "v", 6.4),
        (np.array([4.9, 16.8, 20.9, 15.1, 8.8, 8.0]), np.array([0.4, 2.5, 2.2, 1.9, 1.2, 1.0]), "D", 5.8),
        (np.array([4.8, 16.2, 20.3, 14.2, 7.8, 6.6]), np.array([0.4, 1.6, 1.7, 1.7, 1.0, 0.9]), "o", 5.6),
    ]

    # Panel T Inset: AUC (n = 8 tight points per bar)
    data_auc = [
        np.array([1380, 1410, 1445, 1460, 1475, 1500, 1515, 1535]),  # ~1465
        np.array([2200, 2215, 2225, 2235, 2255, 2270, 2285, 2310]),  # ~2249
        np.array([1620, 1650, 1680, 1705, 1720, 1750, 1875, 1905]),  # ~1738
        np.array([1415, 1435, 1455, 1470, 1485, 1505, 1535, 1560]),  # ~1483
        np.array([1500, 1525, 1550, 1580, 1605, 1640, 1675, 1730]),  # ~1601
        np.array([1385, 1405, 1430, 1445, 1465, 1480, 1495, 1515]),  # ~1453
    ]
    offsets_auc = [
        np.array([-0.18, 0.00, 0.16, -0.10, 0.08, -0.14, 0.14, 0.02]),
        np.array([0.16, -0.18, 0.00, 0.12, -0.06, -0.16, 0.10, -0.02]),
        np.array([0.18, -0.16, 0.02, -0.12, 0.12, -0.04, -0.08, 0.12]),
        np.array([0.18, -0.16, 0.02, 0.12, -0.10, 0.00, -0.12, 0.08]),
        np.array([-0.18, 0.16, -0.02, -0.12, 0.10, 0.02, -0.10, 0.08]),
        np.array([0.18, -0.16, 0.00, 0.12, -0.10, 0.04, -0.12, 0.08]),
    ]

    # =========================================================================
    # Panel Letters
    # =========================================================================
    fig.text(0.036, 0.905, "R", fontsize=21, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.296, 0.905, "S", fontsize=21, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.556, 0.905, "T", fontsize=21, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # Panel R
    # =========================================================================
    ax_r = fig.add_axes([0.098, 0.340, 0.190, 0.445])
    _plot_bar_scatter(
        ax_r,
        data_r,
        colors,
        bar_width=0.65,
        dot_size=32.0,
        dot_lw=1.0,
        capsize=3.8,
        err_lw=1.0,
        manual_offsets=offsets_r,
    )
    _style_bar_axes(ax_r)
    ax_r.set_xlim(-0.65, 5.65)
    ax_r.set_ylim(0.0, 8.0)
    ax_r.set_xticks(range(6))
    ax_r.set_xticklabels(labels_r, rotation=72, ha="right", rotation_mode="anchor", fontsize=8.8, color="#111111")
    ax_r.set_yticks([0, 2, 4, 6, 8])
    ax_r.tick_params(axis="y", labelsize=11.0)
    ax_r.set_ylabel("稳态特征浓度\n(μmol/L)", fontsize=11.2, color="#111111", labelpad=6)

    _draw_bracket(ax_r, 0.0, 1.0, 5.35, r"$P < 0.0001$", fontsize=9.8, lw=0.95, text_pad=0.032, x_text=0.80)
    _draw_bracket(ax_r, 0.0, 2.0, 6.65, r"$P = 0.0496$", fontsize=9.8, lw=0.95, text_pad=0.032, x_text=1.05)

    # =========================================================================
    # Panel S
    # =========================================================================
    ax_s = fig.add_axes([0.354, 0.340, 0.190, 0.445])
    _plot_bar_scatter(
        ax_s,
        data_s,
        colors,
        bar_width=0.65,
        dot_size=26.0,
        dot_lw=0.95,
        capsize=3.8,
        err_lw=1.0,
        manual_offsets=offsets_s,
    )
    _style_bar_axes(ax_s)
    ax_s.set_xlim(-0.65, 5.65)
    ax_s.set_ylim(0.0, 40.0)
    ax_s.set_xticks(range(6))
    ax_s.set_xticklabels(labels_s, rotation=72, ha="right", rotation_mode="anchor", fontsize=8.8, color="#111111")
    ax_s.set_yticks([0, 10, 20, 30, 40])
    ax_s.tick_params(axis="y", labelsize=11.0)
    ax_s.set_ylabel("综合阻抗指数", fontsize=11.2, color="#111111", labelpad=6)

    _draw_bracket(ax_s, 0.0, 1.0, 27.2, r"$P < 0.0001$", fontsize=9.8, lw=0.95, text_pad=0.032, x_text=0.80)
    _draw_bracket(ax_s, 0.0, 2.0, 33.6, r"$P = 0.016$", fontsize=9.8, lw=0.95, text_pad=0.032, x_text=1.05)

    # =========================================================================
    # Panel T
    # =========================================================================
    ax_t = fig.add_axes([0.606, 0.280, 0.319, 0.540])
    handles = []
    for i, (y_vals, y_errs, mk, msz) in enumerate(series_t):
        col = colors[i]
        ec = _darken(col, 0.85)
        ax_t.errorbar(
            time_x,
            y_vals,
            yerr=y_errs,
            color=col,
            ecolor=ec,
            elinewidth=0.9,
            capsize=3.2,
            capthick=0.9,
            marker=mk,
            markersize=msz,
            markerfacecolor=col,
            markeredgecolor=col,
            linewidth=1.15,
            zorder=3 + (i == 0),
        )
        # Legend proxy without error bars for crisp Cell Metab legend appearance
        (h,) = ax_t.plot(
            [],
            [],
            color=col,
            marker=mk,
            markersize=msz * 0.92,
            markerfacecolor=col,
            markeredgecolor=col,
            linewidth=1.15,
            label=labels_t[i],
        )
        handles.append(h)

    _style_bar_axes(ax_t)
    ax_t.set_xlim(0.0, 150.0)
    ax_t.set_ylim(0.0, 60.0)
    ax_t.set_xticks([0, 30, 60, 90, 120, 150])
    ax_t.set_yticks([0, 10, 20, 30, 40, 50, 60])
    ax_t.tick_params(axis="both", labelsize=11.0)
    ax_t.set_xlabel("时间 (min)", fontsize=11.2, color="#111111", labelpad=7)
    ax_t.set_ylabel("特征信号幅值 (mM)", fontsize=11.2, color="#111111", labelpad=6)

    fig.text(0.768, 0.875, "瞬态响应测试", fontsize=11.5, ha="center", va="center", color="#111111")

    ax_t.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(-0.015, 1.02),
        frameon=False,
        fontsize=10.2,
        handlelength=1.7,
        handletextpad=0.55,
        labelspacing=0.40,
        borderaxespad=0.2,
    )

    # =========================================================================
    # Panel T Inset (Area under curve)
    # =========================================================================
    ax_in = fig.add_axes([0.836, 0.515, 0.130, 0.290])
    _plot_bar_scatter(
        ax_in,
        data_auc,
        colors,
        bar_width=0.66,
        dot_size=15.0,
        dot_lw=0.75,
        capsize=2.0,
        err_lw=0.75,
        manual_offsets=offsets_auc,
    )
    _style_bar_axes(ax_in)
    ax_in.spines["left"].set_linewidth(0.85)
    ax_in.spines["bottom"].set_linewidth(0.85)
    ax_in.tick_params(axis="both", length=3.2, width=0.85, pad=2.5)
    ax_in.set_xlim(-0.65, 5.65)
    ax_in.set_ylim(0.0, 5000.0)
    ax_in.set_xticks(range(6))
    ax_in.set_xticklabels([])
    ax_in.set_yticks([0, 1000, 2000, 3000, 4000, 5000])
    ax_in.tick_params(axis="y", labelsize=8.2)
    ax_in.set_ylabel("曲线下面积", fontsize=9.0, color="#111111", labelpad=3)

    _draw_bracket(ax_in, 0.0, 1.0, 2500.0, r"$P < 0.0001$", fontsize=6.9, lw=0.75, text_pad=0.018, x_text=1.05)
    _draw_bracket(ax_in, 0.0, 2.0, 3100.0, r"$P = 0.3669$", fontsize=7.0, lw=0.75, text_pad=0.018, x_text=1.05)
    _draw_bracket(ax_in, 0.0, 3.0, 3700.0, r"$P = 0.2633$", fontsize=7.0, lw=0.75, text_pad=0.018, x_text=1.50)
    _draw_bracket(ax_in, 0.0, 4.0, 4300.0, r"$P = 0.6207$", fontsize=7.0, lw=0.75, text_pad=0.018, x_text=2.00)
    _draw_bracket(ax_in, 0.0, 5.0, 4900.0, r"$P = 0.1163$", fontsize=7.0, lw=0.75, text_pad=0.018, x_text=2.50)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
