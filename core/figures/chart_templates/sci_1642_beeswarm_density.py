# -*- coding: utf-8 -*-
"""
d09198: 分组水平蜂群散点分布图 (Grouped Horizontal Beeswarm Distribution Plot)
1:1 pure-code matplotlib replication, Chinese-localized & domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


def resolve_colors():
    """Default to exact reference swatches; support palette/cmap recoloring."""
    default_enriched = "#A82D2E"  # crimson-burgundy (ref enriched points)
    default_neither = "#8B8989"   # neutral grey (ref swatches #797777/#929090)

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.20), cmap(0.75), True
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1], True
    return default_enriched, default_neither, False


def size_to_area_pt2(size_val):
    """Map neighbourhood size (50..250) to matplotlib scatter area s (pt^2)."""
    # Matches exact reference hollow legend circle diameters:
    # 50->~2.0pt, 100->~3.7pt, 150->~5.4pt, 200->~7.1pt, 250->~8.8pt
    d_pt = 0.034 * size_val + 0.30
    return np.pi * (d_pt * 0.5) ** 2


def pack_beeswarm_y(xs, areas_pt2, x_min, x_max, box_w_pt, box_h_pt, pack_factor=0.63):
    """Deterministic greedy beeswarm vertical placement in display-point units."""
    n = len(xs)
    if n == 0:
        return np.array([])

    x_pt = (xs - x_min) / (x_max - x_min) * box_w_pt
    radii = np.sqrt(areas_pt2 / np.pi)
    order = np.argsort(x_pt, kind="mergesort")

    ys_out = np.zeros(n, dtype=float)
    placed_x = np.empty(n, dtype=float)
    placed_y = np.empty(n, dtype=float)
    placed_r = np.empty(n, dtype=float)
    half_h = box_h_pt * 0.5

    for k, idx in enumerate(order):
        xp = x_pt[idx]
        rp = radii[idx]
        max_y = max(0.2, half_h - rp * 0.72)

        if k == 0:
            yp = 0.0
        else:
            # Find nearby already-placed points along x
            dx = np.abs(placed_x[:k] - xp)
            thresh_vec = pack_factor * (placed_r[:k] + rp)
            near = dx < thresh_vec
            if not np.any(near):
                yp = 0.0
            else:
                nx = placed_x[:k][near]
                ny = placed_y[:k][near]
                nt = thresh_vec[near]
                dy_req = np.sqrt(np.maximum(0.0, nt * nt - (nx - xp) ** 2))

                # Candidate y positions: 0 and just above/below each blocker
                cands = [0.0]
                for y0, d in zip(ny, dy_req):
                    c1 = y0 + d + 0.02
                    c2 = y0 - d - 0.02
                    if abs(c1) <= max_y:
                        cands.append(c1)
                    if abs(c2) <= max_y:
                        cands.append(c2)
                cands.sort(key=lambda v: (abs(v), v))

                yp = None
                for c in cands:
                    if np.all(((nx - xp) ** 2 + (ny - c) ** 2) >= (nt * 0.995) ** 2):
                        yp = c
                        break
                if yp is None:
                    # Fallback: least-overlap y inside box bounds
                    grid = np.linspace(-max_y, max_y, 25)
                    best_y, best_cost = 0.0, float("inf")
                    for g in grid:
                        dist2 = (nx - xp) ** 2 + (ny - g) ** 2
                        overlap_pen = np.sum(np.maximum(0.0, nt * nt - dist2))
                        cost = overlap_pen + 0.15 * g * g
                        if cost < best_cost:
                            best_cost = cost
                            best_y = float(g)
                    yp = best_y

        placed_x[k] = xp
        placed_y[k] = yp
        placed_r[k] = rp
        ys_out[idx] = yp / half_h  # normalized to [-1, 1]

    return ys_out


def build_synthetic_groups(rng):
    """Build 10 group datasets matching the visual densities, peaks & colors of d09198."""
    groups = []

    def make_cluster(n, loc, scale, clip, enriched_prob_fn, size_low=50, size_high=190, size_mode=85):
        xs = rng.normal(loc, scale, size=n)
        xs = np.clip(xs, clip[0], clip[1])
        sizes = rng.triangular(size_low, size_mode, size_high, size=n)
        probs = enriched_prob_fn(xs)
        is_enr = rng.random(n) < probs
        return xs, sizes, is_enr

    def combine(parts):
        xs = np.concatenate([p[0] for p in parts])
        sz = np.concatenate([p[1] for p in parts])
        en = np.concatenate([p[2] for p in parts])
        return xs, sz, en

    # 0. 指标A⁺ 调节簇 (bimodal: grey 1.0-2.8, red 2.95-3.85, red 4.4-6.1)
    groups.append((
        "指标A$^{+}$ 调节簇",
        combine([
            make_cluster(36, 2.28, 0.45, (0.95, 2.82), lambda x: np.zeros_like(x), 45, 130, 75),
            make_cluster(28, 3.35, 0.25, (2.92, 3.90), lambda x: np.ones_like(x), 55, 165, 92),
            make_cluster(76, 5.42, 0.31, (4.40, 6.15), lambda x: np.ones_like(x), 48, 200, 88),
        ]),
        None,
    ))

    # 1. 核心型调节簇 (very rich spanning 0.35-6.35)
    groups.append((
        "核心型调节簇",
        combine([
            make_cluster(56, 1.92, 0.62, (0.35, 2.85), lambda x: np.where(x > 2.35, 0.16, 0.0), 50, 210, 100),
            make_cluster(74, 3.35, 0.46, (2.40, 4.30), lambda x: np.ones_like(x), 55, 225, 105),
            make_cluster(145, 5.48, 0.32, (4.65, 6.38), lambda x: np.ones_like(x), 48, 235, 95),
        ]),
        None,
    ))

    # 2. 引导型 C1 簇
    groups.append((
        "引导型 C1 簇",
        combine([
            make_cluster(44, 1.82, 0.56, (0.60, 2.90), lambda x: np.where(x > 2.65, 0.12, 0.0), 50, 205, 98),
            make_cluster(30, 3.30, 0.24, (2.82, 3.85), lambda x: np.ones_like(x), 48, 165, 88),
            make_cluster(36, 5.38, 0.26, (4.60, 5.95), lambda x: np.ones_like(x), 48, 145, 80),
        ]),
        None,
    ))

    # 3. 过渡型 C2 簇 (sparse red scatter with slight vertical spread)
    groups.append((
        "过渡型 C2 簇",
        combine([
            make_cluster(96, 1.48, 0.48, (-0.10, 2.65), lambda x: np.where(x > 2.25, 0.12, 0.0), 48, 165, 86),
            (
                np.array([2.82, 2.95, 3.22, 3.55, 4.65, 5.05, 5.35, 5.58]),
                np.array([195.0, 82.0, 72.0, 105.0, 58.0, 62.0, 78.0, 65.0]),
                np.ones(8, dtype=bool),
            ),
        ]),
        {96: -0.35, 97: 0.48, 98: 0.16, 99: -0.14, 100: 0.26, 101: -0.28, 102: 0.22, 103: 0.08},
    ))

    # 4. 初始基态簇 (huge dense grey spindle + medium red cluster + 4 small far red)
    groups.append((
        "初始基态簇",
        combine([
            make_cluster(280, 0.85, 0.68, (-0.90, 2.62), lambda x: np.zeros_like(x), 48, 210, 90),
            make_cluster(42, 3.08, 0.36, (2.55, 4.02), lambda x: np.ones_like(x), 55, 225, 98),
            (
                np.array([5.32, 5.42, 5.48, 5.65]),
                np.array([75.0, 65.0, 82.0, 68.0]),
                np.ones(4, dtype=bool),
            ),
        ]),
        {322: -0.18, 323: 0.28, 324: -0.05, 325: 0.15},
    ))

    # 5. 衰减型 C3 簇 (sparse red dots slightly scattered vertically)
    groups.append((
        "衰减型 C3 簇",
        combine([
            make_cluster(98, 1.25, 0.78, (-0.60, 2.85), lambda x: np.zeros_like(x), 48, 190, 96),
            (
                np.array([3.08, 4.55, 4.72, 4.95, 5.18, 5.42, 5.52]),
                np.array([78.0, 58.0, 62.0, 75.0, 68.0, 82.0, 70.0]),
                np.ones(7, dtype=bool),
            ),
        ]),
        {98: -0.08, 99: -0.26, 100: 0.24, 101: -0.42, 102: 0.08, 103: 0.30, 104: -0.14},
    ))

    # 6. 标志B⁺ 输出簇
    groups.append((
        "标志B$^{+}$ 输出簇",
        combine([
            make_cluster(230, 1.05, 0.64, (-0.85, 2.82), lambda x: np.zeros_like(x), 48, 210, 90),
            (
                np.array([3.08, 3.16, 3.38, 3.88]),
                np.array([82.0, 68.0, 92.0, 130.0]),
                np.ones(4, dtype=bool),
            ),
        ]),
        {230: -0.24, 231: 0.18, 232: 0.36, 233: -0.30},
    ))

    # 7. 常驻型输出簇 (very dense spindle shifted to ~0.0, huge grey near top)
    groups.append((
        "常驻型输出簇",
        combine([
            make_cluster(260, 0.08, 0.68, (-1.65, 2.38), lambda x: np.zeros_like(x), 48, 215, 90),
            (
                np.array([0.05]),
                np.array([265.0]),
                np.zeros(1, dtype=bool),
            ),
            (
                np.array([3.02, 3.14, 3.32, 3.45, 3.52]),
                np.array([68.0, 82.0, 70.0, 95.0, 78.0]),
                np.ones(5, dtype=bool),
            ),
        ]),
        {261: -0.22, 262: 0.14, 263: -0.36, 264: 0.28, 265: -0.08},
    ))

    # 8. 未归类簇 (UG)
    groups.append((
        "未归类簇 (UG)",
        combine([
            make_cluster(76, 0.05, 0.56, (-1.20, 2.32), lambda x: np.zeros_like(x), 46, 165, 84),
        ]),
        None,
    ))

    # 9. 活跃型输出簇
    groups.append((
        "活跃型输出簇",
        combine([
            make_cluster(48, -0.22, 0.42, (-1.05, 0.88), lambda x: np.zeros_like(x), 46, 145, 80),
            (
                np.array([2.02]),
                np.array([86.0]),
                np.zeros(1, dtype=bool),
            ),
        ]),
        None,
    ))

    return groups


def render(out_png: Path):
    rng = np.random.default_rng(20250418)
    color_enriched, color_neither, recolored = resolve_colors()
    edge_color = "#1F1B1B" if not recolored else "#222222"
    grid_color = "#ECECEC"

    # Match reference aspect ratio 615x592 (AR=1.039) closely after tight crop
    fig_w, fig_h = 6.55, 5.75
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Panel box geometry in figure fraction coordinates
    box_left = 0.125
    box_right = 0.625
    box_w = box_right - box_left
    n_groups = 10
    y_bottom = 0.165
    y_top = 0.785
    total_h = y_top - y_bottom
    gap = 0.0056
    box_h = (total_h - (n_groups - 1) * gap) / n_groups

    box_w_pt = box_w * fig_w * 72.0
    box_h_pt = box_h * fig_h * 72.0
    x_min, x_max = -2.0, 6.7

    groups = build_synthetic_groups(rng)
    grid_xs = [-1, 0, 1, 2, 3, 4, 5, 6]

    for i, (label, (xs, sizes, is_enr), y_overrides) in enumerate(groups):
        ax_y = y_top - (i + 1) * box_h - i * gap
        ax = fig.add_axes([box_left, ax_y, box_w, box_h])
        ax.set_facecolor("#FFFFFF")

        # Subtle vertical gridlines matching reference
        for gx in grid_xs:
            ax.axvline(gx, color=grid_color, linewidth=0.65, zorder=0)

        # Compute beeswarm vertical coordinates
        areas = size_to_area_pt2(sizes)
        if len(xs) > 150:
            pack = 0.60
        elif len(xs) > 70:
            pack = 0.72
        else:
            pack = 0.84
        ys = pack_beeswarm_y(xs, areas, x_min, x_max, box_w_pt, box_h_pt, pack_factor=pack)
        if y_overrides:
            for idx, yv in y_overrides.items():
                if idx < len(ys):
                    ys[idx] = yv

        # Draw grey ("neither") then red ("enriched") so red stays crisp at transition
        mask_n = ~is_enr
        mask_e = is_enr
        if np.any(mask_n):
            ax.scatter(
                xs[mask_n],
                ys[mask_n],
                s=areas[mask_n],
                color=color_neither,
                edgecolors=edge_color,
                linewidths=0.42,
                alpha=0.92,
                zorder=2,
            )
        if np.any(mask_e):
            ax.scatter(
                xs[mask_e],
                ys[mask_e],
                s=areas[mask_e],
                color=color_enriched,
                edgecolors=edge_color,
                linewidths=0.42,
                alpha=0.92,
                zorder=3,
            )

        ax.set_xlim(x_min, x_max)
        ax.set_ylim(-1.12, 1.12)
        ax.set_yticks([])

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#181818")
            spine.set_linewidth(0.85)

        if i == n_groups - 1:
            ax.set_xticks([0, 2, 4, 6])
            ax.set_xticklabels(["0", "2", "4", "6"], fontsize=11.0, color="#111111")
            ax.tick_params(axis="x", length=3.2, width=0.8, color="#181818", pad=4)
            ax.set_xlabel(r"$\log_2[\mathrm{FC}]$", fontsize=12.0, color="#111111", labelpad=5)
        else:
            ax.set_xticks([])
            ax.tick_params(axis="x", length=0)

        # Right-side group label centered vertically on the box
        ax.text(
            1.026,
            0.5,
            label,
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=11.0,
            color="#111111",
            clip_on=False,
        )

    # Panel identifier 'f' in top-left corner (matching reference)
    fig.text(0.052, 0.905, "f", fontsize=19, fontweight="bold", color="#111111", ha="left", va="center")

    # Left color legend (above plot box, aligned left)
    leg_x_dot = 0.085
    leg_x_txt = 0.104
    leg_y1 = 0.873
    leg_y2 = 0.825
    dot_ms = 5.4
    fig.add_artist(
        Line2D([leg_x_dot], [leg_y1], marker="o", linestyle="None",
               markersize=dot_ms, markerfacecolor=color_enriched,
               markeredgecolor="#1F1B1B", markeredgewidth=0.35,
               transform=fig.transFigure)
    )
    fig.text(leg_x_txt, leg_y1, "高负荷工况富集", fontsize=11.0, color="#111111", ha="left", va="center")

    fig.add_artist(
        Line2D([leg_x_dot], [leg_y2], marker="o", linestyle="None",
               markersize=dot_ms, markerfacecolor=color_neither,
               markeredgecolor="#1F1B1B", markeredgewidth=0.35,
               transform=fig.transFigure)
    )
    fig.text(leg_x_txt, leg_y2, "无显著富集", fontsize=11.0, color="#111111", ha="left", va="center")

    # Right size legend (title + horizontal row of 5 hollow circles)
    fig.text(0.625, 0.876, "邻域规模", fontsize=11.5, color="#111111", ha="center", va="center")

    size_vals = [50, 100, 150, 200, 250]
    xs_dot = [0.432, 0.494, 0.570, 0.654, 0.748]
    y_sz = 0.825
    for sv, xd in zip(size_vals, xs_dot):
        d_pt = 2.0 * np.sqrt(size_to_area_pt2(sv) / np.pi)
        fig.add_artist(
            Line2D([xd], [y_sz], marker="o", linestyle="None",
                   markersize=d_pt, markerfacecolor="#FFFFFF",
                   markeredgecolor="#1A1A1A", markeredgewidth=0.7,
                   transform=fig.transFigure)
        )
        dx_txt = (d_pt * 0.5 + 2.4) / (fig_w * 72.0)
        fig.text(xd + dx_txt, y_sz, str(sv), fontsize=10.8, color="#111111", ha="left", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    render(out_png)


if __name__ == "__main__":
    main()
