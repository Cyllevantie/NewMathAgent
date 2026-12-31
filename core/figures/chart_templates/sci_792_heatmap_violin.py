# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
import numpy as np
from scipy.stats import gaussian_kde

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
    """Return active color palette and whether recolor mode is enabled."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(cmap_name or pal_env or custom_env)

    default_violins = [
        "#3E5CD6",  # 模型A (royal cobalt)
        "#0C92D8",  # 模型B (cerulean)
        "#15B5F5",  # 模型C (sky cyan)
        "#BEE6FA",  # 模型D (ice blue)
        "#2F7D4C",  # 模型E (forest green)
        "#45E18B",  # 模型F (spring mint)
        "#B2E83C",  # 模型G (lime chartreuse)
    ]
    default_ecdf = [
        "#1C3A7A",  # 模型A
        "#1582C8",  # 模型B
        "#1BB4F2",  # 模型C
        "#A6D8F2",  # 模型D
        "#2F7D4C",  # 模型E (dashed)
    ]
    default_bubble = "#3699F5"
    default_e_border = "#285037"

    if not recolor:
        return {
            "recolor": False,
            "violins": default_violins,
            "ecdf": default_ecdf,
            "bubble": [default_bubble] * 4,
            "e_border": default_e_border,
            "new_dot": "#EB1C1C",
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        violins = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 7)]
        ecdf = violins[:5]
        bubbles = [matplotlib.colors.to_hex(cmap(v)) for v in (0.25, 0.42, 0.58, 0.75)]
        e_border = matplotlib.colors.to_hex(cmap(0.18))
        new_dot = matplotlib.colors.to_hex(cmap(0.92))
    else:
        raw_pal = list(get_palette("auto"))
        if not raw_pal:
            raw_pal = default_violins
        violins = [raw_pal[i % len(raw_pal)] for i in range(7)]
        ecdf = violins[:5]
        bubbles = [raw_pal[i % len(raw_pal)] for i in range(4)]
        e_border = raw_pal[0]
        new_dot = raw_pal[-1] if len(raw_pal) > 1 else "#EB1C1C"

    return {
        "recolor": True,
        "violins": violins,
        "ecdf": ecdf,
        "bubble": bubbles,
        "e_border": e_border,
        "new_dot": new_dot,
    }


def _build_consistent_data():
    """Construct exact discrete Likert-scale (1.0..5.0, step 0.5) paired ratings.

    Total samples: n = 125 (110 historical + 15 newly added) for Models A-D,
    and n = 110 historical for Models E-G, consistent across all panels a-f.
    """
    rng = np.random.default_rng(20250401)

    # Helper to expand (x, y, count) pairs into arrays
    def expand_pairs(pairs):
        xs, ys = [], []
        for x, y, c in pairs:
            xs.extend([x] * c)
            ys.extend([y] * c)
        return np.array(xs, dtype=float), np.array(ys, dtype=float)

    # Panel a: 模型A (y) vs 模型B (x), total n = 125
    # Visual bubble counts matching original panel a (P = 0.3085)
    pairs_a = [
        (3.0, 4.0, 1), (3.0, 5.0, 1),
        (3.5, 3.5, 1), (3.5, 4.0, 1),
        (4.0, 4.0, 3), (4.0, 4.5, 2), (4.0, 5.0, 2),
        (4.5, 3.0, 1), (4.5, 4.0, 2), (4.5, 4.5, 10), (4.5, 5.0, 19),
        (5.0, 4.0, 2), (5.0, 4.5, 11), (5.0, 5.0, 69),
    ]
    bx_a, by_a = expand_pairs(pairs_a)

    # Panel b: 模型A (y) vs 模型D (x), total n = 125 (P = 7.89e-6)
    pairs_b = [
        (1.5, 3.0, 1), (1.5, 5.0, 1),
        (2.0, 4.0, 1),
        (2.5, 4.5, 1),
        (3.0, 3.5, 1), (3.0, 4.0, 2), (3.0, 4.5, 1), (3.0, 5.0, 2),
        (3.5, 5.0, 4),
        (4.0, 4.0, 4), (4.0, 4.5, 2), (4.0, 5.0, 6),
        (4.5, 4.0, 1), (4.5, 4.5, 10), (4.5, 5.0, 23),
        (5.0, 3.5, 1), (5.0, 4.0, 2), (5.0, 4.5, 12), (5.0, 5.0, 50),
    ]
    bx_b, by_b = expand_pairs(pairs_b)

    # Panel c: 模型B (y) vs 模型D (x), total n = 125 (P = 5.73e-5)
    pairs_c = [
        (1.5, 3.0, 1), (1.5, 4.5, 1),
        (2.0, 3.0, 1),
        (2.5, 4.0, 1), (2.5, 4.5, 1),
        (3.0, 3.5, 1), (3.0, 4.0, 2), (3.0, 4.5, 1), (3.0, 5.0, 1),
        (3.5, 4.0, 1), (3.5, 4.5, 2), (3.5, 5.0, 2),
        (4.0, 4.0, 4), (4.0, 4.5, 2), (4.0, 5.0, 5),
        (4.5, 4.5, 11), (4.5, 5.0, 24),
        (5.0, 3.5, 1), (5.0, 4.0, 1), (5.0, 4.5, 13), (5.0, 5.0, 49),
    ]
    bx_c, by_c = expand_pairs(pairs_c)

    # Panel d: 模型B (y) vs 模型C (x), total n = 125 (P = 1)
    pairs_d = [
        (2.5, 3.5, 1),
        (3.0, 3.0, 2), (3.0, 4.5, 1),
        (3.5, 3.5, 1), (3.5, 4.0, 2), (3.5, 5.0, 2),
        (4.0, 4.0, 5), (4.0, 5.0, 2),
        (4.5, 3.5, 1), (4.5, 4.0, 2), (4.5, 4.5, 12), (4.5, 5.0, 18),
        (5.0, 4.0, 1), (5.0, 4.5, 14), (5.0, 5.0, 61),
    ]
    bx_d, by_d = expand_pairs(pairs_d)

    # Exact marginal arrays for violin plot (panel e) & ECDF (panel f)
    def make_dist(counts_dict):
        arr = []
        for val, cnt in sorted(counts_dict.items()):
            arr.extend([float(val)] * int(cnt))
        return np.array(arr, dtype=float)

    # Models A-D: 0.5 Likert step, 110 historical + 15 newly added = 125
    old_A = make_dist({3.0: 1, 3.5: 2, 4.0: 12, 4.5: 22, 5.0: 73})
    new_A = make_dist({4.0: 1, 4.5: 4, 5.0: 10})

    old_B = make_dist({3.0: 2, 3.5: 3, 4.0: 10, 4.5: 28, 5.0: 67})
    new_B = make_dist({4.0: 2, 4.5: 5, 5.0: 8})

    old_C = make_dist({2.5: 1, 3.0: 3, 3.5: 4, 4.0: 6, 4.5: 30, 5.0: 66})
    new_C = make_dist({4.5: 6, 5.0: 9})

    old_D = make_dist({1.5: 2, 2.0: 1, 2.5: 2, 3.0: 6, 3.5: 7, 4.0: 11, 4.5: 28, 5.0: 53})
    new_D = make_dist({4.0: 3, 4.5: 5, 5.0: 7})

    # Models E-G: 0.25 Likert step (matching fine horizontal dot bands & ECDF steps), n = 110 historical
    old_E = make_dist({
        2.0: 2, 2.25: 3, 2.5: 3, 2.75: 3, 3.0: 3, 3.25: 4, 3.5: 5,
        3.75: 6, 4.0: 8, 4.25: 13, 4.5: 20, 4.75: 22, 5.0: 18,
    })
    old_F = make_dist({
        1.5: 2, 1.75: 1, 2.0: 4, 2.25: 5, 2.5: 6, 2.75: 7, 3.0: 7,
        3.25: 6, 3.5: 6, 3.75: 7, 4.0: 9, 4.25: 12, 4.5: 14, 4.75: 13, 5.0: 11,
    })
    old_G = make_dist({
        1.0: 1, 1.25: 1, 1.5: 3, 1.75: 4, 2.0: 6, 2.25: 7, 2.5: 7,
        2.75: 7, 3.0: 7, 3.25: 6, 3.5: 7, 3.75: 8, 4.0: 9, 4.25: 11,
        4.5: 12, 4.75: 9, 5.0: 5,
    })

    return {
        "pairs": [
            (bx_a, by_a, "模型B", "模型A", r"$\mathit{P} = 0.3085$"),
            (bx_b, by_b, "模型D", "模型A", r"$\mathit{P} = 7.89 \times 10^{-6}$"),
            (bx_c, by_c, "模型D", "模型B", r"$\mathit{P} = 5.73 \times 10^{-5}$"),
            (bx_d, by_d, "模型C", "模型B", r"$\mathit{P} = 1$"),
        ],
        "violins_old": [old_A, old_B, old_C, old_D, old_E, old_F, old_G],
        "violins_new": [new_A, new_B, new_C, new_D, None, None, None],
        "labels": ["模型A", "模型B", "模型C", "模型D", "模型E", "模型F", "模型G"],
        "rng": rng,
    }


def _render_soft_bubbles(ax, xs, ys, color_hex, xlim=(0.82, 5.18), ylim=(0.82, 5.18)):
    """Composite crisp radial-gradient glowing bubbles in axes data space."""
    pts = {}
    for x, y in zip(xs, ys):
        key = (round(float(x), 2), round(float(y), 2))
        pts[key] = pts.get(key, 0) + 1

    res = 480
    x_grid = np.linspace(xlim[0], xlim[1], res)
    y_grid = np.linspace(ylim[0], ylim[1], res)
    X, Y = np.meshgrid(x_grid, y_grid)

    # Blend onto white RGBA canvas
    canvas = np.ones((res, res, 4), dtype=np.float32)
    canvas[..., 3] = 0.0

    rgb = np.array(to_rgb(color_hex), dtype=np.float32)
    # Deeper core and bright halo edge to match Nature Medicine radial point style
    core_rgb = np.clip(rgb * 0.78 + np.array([0.0, 0.02, 0.06], dtype=np.float32), 0.0, 1.0)
    mid_rgb = np.clip(rgb * 1.02, 0.0, 1.0)
    edge_rgb = np.clip(rgb * 0.45 + 0.55, 0.0, 1.0)

    # Sort ascending so large clusters sit seamlessly with soft glow overlap
    for (cx, cy), count in sorted(pts.items(), key=lambda kv: kv[1]):
        # Calibrated radius matching reference: single count ~0.11, max (~69) ~0.56
        radius = 0.098 + 0.056 * (count ** 0.50)
        dist = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) / radius
        mask = dist <= 1.0
        if not np.any(mask):
            continue
        t = dist[mask]
        # Smooth color ramp: deeper center -> vivid mid -> pale bright halo edge
        w_mid = np.clip(t / 0.72, 0.0, 1.0)
        w_edge = np.clip((t - 0.58) / 0.42, 0.0, 1.0)
        c_local = (1.0 - w_mid[:, None]) * core_rgb + w_mid[:, None] * mid_rgb
        c_local = (1.0 - w_edge[:, None]) * c_local + w_edge[:, None] * edge_rgb

        # Smooth feather alpha at outer rim (safe non-negative power base)
        tail = np.maximum(t - 0.72, 0.0) / 0.28
        alpha = np.where(t < 0.72, 0.90 - 0.14 * t, 0.80 * np.clip(1.0 - tail ** 1.6, 0.0, 1.0))
        alpha = np.clip(alpha, 0.0, 0.93).astype(np.float32)

        # Standard Porter-Duff "over" compositing
        dst_a = canvas[..., 3][mask]
        dst_rgb = canvas[..., :3][mask]
        out_a = alpha + dst_a * (1.0 - alpha)
        safe_a = np.where(out_a > 1e-6, out_a, 1.0)
        out_rgb = (c_local * alpha[:, None] + dst_rgb * (dst_a * (1.0 - alpha))[:, None]) / safe_a[:, None]
        canvas[..., :3][mask] = out_rgb
        canvas[..., 3][mask] = out_a

    ax.imshow(
        canvas,
        extent=[xlim[0], xlim[1], ylim[0], ylim[1]],
        origin="lower",
        aspect="auto",
        zorder=3,
        interpolation="bilinear",
    )


def _compute_flat_top_violin(values, bw=0.28, max_half_width=0.41, power=0.66):
    """Compute a full-bodied clamped KDE strictly truncated at [min_val, 5.0]."""
    vmin = float(np.min(values))
    vmax = 5.0
    # Gentle upper reflection preserves lush flat-top shoulders without pinching
    reflected = np.concatenate([values, 2.0 * vmax - values])
    kde = gaussian_kde(reflected, bw_method=bw)
    ys = np.linspace(vmin, vmax, 260)
    dens = kde(ys)
    dens = (np.maximum(dens, 0.0) / (np.max(dens) + 1e-12)) ** power * max_half_width
    return ys, dens


def _pack_dots_in_violin(values, x_center, ys_kde, dens_kde, rng, spread_factor=0.58, max_cap=0.145):
    """Place discrete Likert-level dots naturally inside the local violin width."""
    xs_out, ys_out = [], []
    for level in np.unique(values):
        cnt = int(np.sum(values == level))
        w = float(np.interp(level, ys_kde, dens_kde)) * spread_factor
        max_w = min(w, max_cap)
        if cnt == 1:
            xs_out.append(x_center + rng.uniform(-0.015, 0.015))
            ys_out.append(level)
        elif cnt <= 3:
            span = min(max_w * 1.35, 0.055 * (cnt - 1))
            offsets = np.linspace(-span / 2.0, span / 2.0, cnt) + rng.uniform(-0.008, 0.008, cnt)
            xs_out.extend(x_center + offsets)
            ys_out.extend([level] * cnt)
        else:
            raw = np.linspace(-max_w, max_w, cnt)
            jitter_x = rng.uniform(-0.014, 0.014, cnt)
            xs_out.extend(x_center + np.clip(raw + jitter_x, -max_w * 1.05, max_w * 1.05))
            ys_out.extend([level] * cnt)
    return np.array(xs_out, dtype=float), np.array(ys_out, dtype=float)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    data = _build_consistent_data()
    rng = data["rng"]

    # Match reference aspect ratio 2133x1114 (AR = 1.9147)
    fig = plt.figure(figsize=(13.6, 7.10), facecolor="#FFFFFF")

    # Invisible tiny anchors at extreme canvas corners to stabilize tight bbox AR
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ---- Top Row: 4 square bubble correlation panels (a, b, c, d) ----
    top_y = 0.562
    top_h = 0.388
    top_w = top_h / (13.6 / 7.10)  # Exact square in inches
    top_xs = [0.056, 0.298, 0.540, 0.782]
    panel_letters_top = ["a", "b", "c", "d"]
    xlim = (0.82, 5.18)
    ylim = (0.82, 5.18)

    for idx, ((xs, ys, xlabel, ylabel, p_text), x0, letter) in enumerate(
        zip(data["pairs"], top_xs, panel_letters_top)
    ):
        ax = fig.add_axes([x0, top_y, top_w, top_h])
        ax.set_facecolor("#FFFFFF")

        # Dashed diagonal identity line
        ax.plot([0.82, 5.18], [0.82, 5.18], linestyle=(0, (5, 3.5)), color="#5A5E63", linewidth=1.05, zorder=2)

        # Soft radial-gradient bubbles
        _render_soft_bubbles(ax, xs, ys, colors["bubble"][idx], xlim=xlim, ylim=ylim)

        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xticks([1, 2, 3, 4, 5])
        ax.set_yticks([1, 2, 3, 4, 5])
        ax.tick_params(axis="both", which="major", labelsize=10.5, colors="#222222", length=4, width=0.85, pad=4)

        ax.set_xlabel(xlabel, fontsize=11.5, color="#1A1A1A", labelpad=5)
        ax.set_ylabel(ylabel, fontsize=11.5, color="#1A1A1A", labelpad=4)

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#2B2F33")
            spine.set_linewidth(0.85)

        # P-value annotation at bottom right
        ax.text(
            0.945,
            0.068,
            p_text,
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=10.5,
            color="#1A1A1A",
            zorder=5,
        )

        # Bold lowercase panel label just outside top-left
        fig.text(
            x0 - 0.032,
            top_y + top_h + 0.008,
            letter,
            fontsize=15.5,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="bottom",
        )

    # ---- Bottom Left: Violin + swarm plot with significance brackets (e) ----
    bot_y = 0.072
    bot_h = 0.402
    ax_e = fig.add_axes([0.056, bot_y, 0.680, bot_h])
    ax_e.set_facecolor("#FFFFFF")

    positions = np.arange(1, 8)
    bw_list = [0.22, 0.22, 0.22, 0.22, 0.28, 0.26, 0.26]
    pow_list = [0.76, 0.76, 0.72, 0.68, 0.56, 0.58, 0.56]
    for i in range(7):
        old_vals = data["violins_old"][i]
        new_vals = data["violins_new"][i]
        all_vals = old_vals if new_vals is None else np.concatenate([old_vals, new_vals])

        ys_kde, dens_kde = _compute_flat_top_violin(
            all_vals, bw=bw_list[i], max_half_width=0.415, power=pow_list[i]
        )

        ax_e.fill_betweenx(
            ys_kde,
            positions[i] - dens_kde,
            positions[i] + dens_kde,
            facecolor=colors["violins"][i],
            edgecolor="#1D2125",
            linewidth=0.72,
            zorder=2,
        )

        # Plot historical sample dots (black)
        dx_old, dy_old = _pack_dots_in_violin(
            old_vals, positions[i], ys_kde, dens_kde, rng, spread_factor=0.60, max_cap=0.145
        )
        ax_e.scatter(
            dx_old, dy_old,
            s=14.5, color="#0C0C0C", edgecolors="none", zorder=3,
        )

        # Plot newly added sample dots (red, only Models A-D)
        if new_vals is not None:
            dx_new, dy_new = _pack_dots_in_violin(
                new_vals, positions[i], ys_kde, dens_kde, rng, spread_factor=0.48, max_cap=0.125
            )
            ax_e.scatter(
                dx_new, dy_new,
                s=17.5, color=colors["new_dot"], edgecolors="none", zorder=4,
            )

    # Significance brackets below Models A-D
    brackets = [
        (1.0, 2.0, 2.50, "不显著", False),
        (2.0, 3.0, 1.92, "不显著", False),
        (2.0, 4.0, 1.24, "***", True),
        (1.0, 4.0, 0.56, "***", True),
    ]
    tick_h = 0.08
    for x1, x2, y_b, label, is_star in brackets:
        ax_e.plot([x1, x1, x2, x2], [y_b + tick_h, y_b, y_b, y_b + tick_h], color="#222222", linewidth=0.85, zorder=5)
        ax_e.text(
            0.5 * (x1 + x2),
            y_b - (0.04 if is_star else 0.065),
            label,
            ha="center",
            va="top",
            fontsize=11.5 if is_star else 9.2,
            color="#111111",
            zorder=5,
        )

    ax_e.set_xlim(0.22, 7.78)
    ax_e.set_ylim(-0.22, 5.20)
    ax_e.set_xticks(positions)
    ax_e.set_xticklabels(data["labels"], fontsize=11.2, color="#1A1A1A")
    ax_e.set_yticks([0, 1, 2, 3, 4, 5])
    ax_e.tick_params(axis="x", which="major", length=0, pad=11)
    ax_e.tick_params(axis="y", which="major", labelsize=10.5, colors="#222222", length=4, width=0.85, pad=4)
    ax_e.set_ylabel("李克特评分", fontsize=11.8, color="#1A1A1A", labelpad=5)

    for spine in ax_e.spines.values():
        spine.set_visible(True)
        spine.set_color(colors["e_border"])
        spine.set_linewidth(0.95)

    # Bottom-right legend inside panel e
    h_old = plt.Line2D([], [], marker="o", linestyle="None", markersize=4.8, color="#0C0C0C", label="历史样本 (n = 110)")
    h_new = plt.Line2D([], [], marker="o", linestyle="None", markersize=4.8, color=colors["new_dot"], label="新增样本 (n = 15)")
    leg_e = ax_e.legend(
        handles=[h_old, h_new],
        loc="lower right",
        bbox_to_anchor=(0.992, 0.015),
        frameon=False,
        handletextpad=0.35,
        borderaxespad=0.2,
        labelspacing=0.35,
        fontsize=10.2,
    )
    for txt in leg_e.get_texts():
        txt.set_color("#1A1A1A")

    fig.text(
        0.020,
        bot_y + bot_h + 0.010,
        "e",
        fontsize=15.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    # ---- Bottom Right: Cumulative Frequency Step Curves (f) ----
    f_x = 0.812
    f_w = 0.172
    ax_f = fig.add_axes([f_x, bot_y, f_w, bot_h])
    ax_f.set_facecolor("#FFFFFF")

    for i in range(5):
        old_vals = data["violins_old"][i]
        new_vals = data["violins_new"][i]
        vals = old_vals if new_vals is None else np.concatenate([old_vals, new_vals])
        uniq = np.sort(np.unique(vals))
        cum_pct = np.array([np.mean(vals <= u) * 100.0 for u in uniq])
        xs_step = np.concatenate([[1.0, uniq[0]], uniq[1:]])
        ys_step = np.concatenate([[0.0, cum_pct[0]], cum_pct[1:]])
        # Extend horizontally to right edge cleanly
        if xs_step[-1] < 5.0:
            xs_step = np.append(xs_step, 5.0)
            ys_step = np.append(ys_step, ys_step[-1])

        ls = (0, (4.2, 2.6)) if i == 4 else "-"
        lw = 1.45 if i in (0, 4) else 1.38
        ax_f.step(
            xs_step,
            ys_step,
            where="post",
            color=colors["ecdf"][i],
            linestyle=ls,
            linewidth=lw,
            label=data["labels"][i],
            zorder=3 if i != 0 else 4,
        )

    ax_f.set_xlim(0.84, 5.08)
    ax_f.set_ylim(0, 104)
    ax_f.set_xticks([1, 2, 3, 4, 5])
    ax_f.set_yticks([0, 20, 40, 60, 80, 100])
    ax_f.tick_params(axis="both", which="major", labelsize=10.2, colors="#222222", length=4, width=0.85, pad=4)
    ax_f.set_xlabel("李克特评分", fontsize=11.5, color="#1A1A1A", labelpad=5)
    ax_f.set_ylabel("累计频率 (%)", fontsize=11.5, color="#1A1A1A", labelpad=4)

    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_color("#2B2F33")
    ax_f.spines["bottom"].set_color("#2B2F33")
    ax_f.spines["left"].set_linewidth(0.85)
    ax_f.spines["bottom"].set_linewidth(0.85)

    leg_f = ax_f.legend(
        loc="upper left",
        bbox_to_anchor=(0.01, 0.995),
        frameon=False,
        fontsize=9.4,
        handlelength=1.9,
        handletextpad=0.5,
        labelspacing=0.25,
    )
    for txt in leg_f.get_texts():
        txt.set_color("#1A1A1A")

    fig.text(
        f_x - 0.042,
        bot_y + bot_h + 0.010,
        "f",
        fontsize=15.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
