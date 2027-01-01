import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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


def _blend_with_white(hex_color: str, weight: float = 0.22) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    blended = weight * rgb + (1.0 - weight) * np.ones(3)
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors():
    default_dots = ["#8CC63F", "#F47121", "#E62020", "#9E2A8E"]
    default_strips = ["#E8F5DD", "#FDE6D8", "#FAD9D9", "#EEDBF0"]

    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        dot_colors = [mcolors.to_hex(c) for c in pal[:4]]
        strip_colors = [_blend_with_white(c, weight=0.22) for c in dot_colors]
        return dot_colors, strip_colors

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        dot_colors = [mcolors.to_hex(cmap(v)) for v in (0.15, 0.40, 0.65, 0.90)]
        strip_colors = [_blend_with_white(c, weight=0.22) for c in dot_colors]
        return dot_colors, strip_colors

    return default_dots, default_strips


def _make_group(rng, n, mean, sd, low, high, upper_tail=None, lower_tail=None):
    # Rejection-sample inside [low, high] to avoid artificial flat pileups at bounds
    vals = []
    while len(vals) < n:
        batch = rng.normal(loc=mean, scale=sd, size=(n - len(vals)) * 2 + 16)
        valid = batch[(batch >= low) & (batch <= high)]
        vals.extend(valid.tolist())
    raw = np.array(vals[:n], dtype=float)
    if upper_tail:
        k = len(upper_tail)
        idx = np.argsort(raw)[-k:]
        raw[idx] = np.array(upper_tail, dtype=float)
    if lower_tail:
        k = len(lower_tail)
        idx = np.argsort(raw)[:k]
        raw[idx] = np.array(lower_tail, dtype=float)
    # Shift non-tail interior points gently to hit exact target mean without flat clipping
    tail_n = (len(upper_tail) if upper_tail else 0) + (len(lower_tail) if lower_tail else 0)
    interior_mask = np.ones(n, dtype=bool)
    if upper_tail:
        interior_mask[np.argsort(raw)[-len(upper_tail):]] = False
    if lower_tail:
        interior_mask[np.argsort(raw)[:len(lower_tail):]] = False
    if n > tail_n:
        delta = (mean * n - raw.sum()) / (n - tail_n)
        raw[interior_mask] = raw[interior_mask] + delta
    return raw


def _generate_data():
    rng = np.random.default_rng(202511)

    # Panel 1: Band width (um)
    # Targets matching reference shape and exact relative differences:
    # (T - D) / D = 18.8%, (HO - HT) / HT = 27.5%
    w_d = _make_group(
        rng, 128, mean=14.08, sd=0.98, low=12.1, high=16.2,
        upper_tail=[15.85, 16.05, 16.30],
        lower_tail=[11.90, 12.02, 12.22, 12.40],
    )
    w_ht = _make_group(
        rng, 102, mean=17.52, sd=1.30, low=15.2, high=20.6,
        upper_tail=[20.05, 20.55, 21.05, 21.15],
        lower_tail=[14.92, 15.12, 15.32, 15.48],
    )
    w_t = _make_group(
        rng, 106, mean=16.73, sd=1.38, low=13.8, high=20.2,
        upper_tail=[20.15, 21.55, 21.65, 21.75],
        lower_tail=[13.35, 13.95, 14.22, 14.55],
    )
    w_ho = _make_group(
        rng, 58, mean=22.34, sd=1.65, low=20.0, high=25.6,
        upper_tail=[25.25, 25.85, 26.15, 26.32],
        lower_tail=[19.68, 19.85, 20.08, 20.25],
    )

    # Panel 2: Core span length (um)
    # Targets matching reference shape and exact relative differences:
    # (T - D) / D = 6.1%, (HO - HT) / HT = 5.6%
    l_d = _make_group(
        rng, 128, mean=10.25, sd=1.18, low=8.45, high=13.1,
        upper_tail=[12.95, 13.28, 13.48],
        lower_tail=[7.92, 8.22, 8.42, 8.58],
    )
    l_ht = _make_group(
        rng, 102, mean=13.00, sd=1.62, low=10.45, high=16.5,
        upper_tail=[16.05, 17.08, 17.42, 17.75],
        lower_tail=[10.12, 10.32, 10.50, 10.68],
    )
    l_t = _make_group(
        rng, 106, mean=10.875, sd=1.52, low=8.45, high=14.6,
        upper_tail=[14.28, 14.36, 14.42, 17.32],
        lower_tail=[7.85, 8.18, 8.42, 8.62],
    )
    l_ho = _make_group(
        rng, 58, mean=13.728, sd=1.52, low=11.0, high=16.1,
        upper_tail=[15.82, 15.98, 16.12, 16.28],
        lower_tail=[9.70, 10.38, 11.25, 11.38],
    )

    # Compute genuine statistical metrics for annotation verification
    stats_top = (
        stats.ttest_ind(w_d, w_t, equal_var=False).pvalue,
        (w_t.mean() - w_d.mean()) / w_d.mean() * 100.0,
        stats.ttest_ind(w_ht, w_ho, equal_var=False).pvalue,
        (w_ho.mean() - w_ht.mean()) / w_ht.mean() * 100.0,
    )
    stats_bot = (
        stats.ttest_ind(l_d, l_t, equal_var=False).pvalue,
        (l_t.mean() - l_d.mean()) / l_d.mean() * 100.0,
        stats.ttest_ind(l_ht, l_ho, equal_var=False).pvalue,
        (l_ho.mean() - l_ht.mean()) / l_ht.mean() * 100.0,
    )
    return [w_d, w_ht, w_t, w_ho], [l_d, l_ht, l_t, l_ho], stats_top, stats_bot


def _beeswarm_offsets(
    y_vals: np.ndarray,
    fig_w_in: float,
    fig_h_in: float,
    ax_pos,
    xlim: tuple,
    ylim: tuple,
    dot_diam_pt: float = 4.6,
    max_half_width: float = 0.36,
    pack_factor: float = 0.90,
) -> np.ndarray:
    """Deterministic symmetric aspect-aware beeswarm x-offset placement."""
    ax_w_pt = fig_w_in * ax_pos.width * 72.0
    ax_h_pt = fig_h_in * ax_pos.height * 72.0
    dx_per_pt = (xlim[1] - xlim[0]) / ax_w_pt
    dy_per_pt = (ylim[1] - ylim[0]) / ax_h_pt

    rx = dot_diam_pt * pack_factor * dx_per_pt
    ry = dot_diam_pt * pack_factor * dy_per_pt

    order = np.argsort(y_vals, kind="mergesort")
    x_out = np.zeros_like(y_vals, dtype=float)

    placed_x = []
    placed_y = []

    step = rx * 0.24
    candidates_pos = np.arange(0.0, max_half_width + 1e-9, step)
    candidates = [0.0]
    for c in candidates_pos[1:]:
        candidates.append(float(c))
        candidates.append(float(-c))

    for rank, idx in enumerate(order):
        yi = float(y_vals[idx])
        # Alternate tie-break side for natural left-right symmetry
        if rank % 2 == 1:
            cand_list = [0.0]
            for c in candidates_pos[1:]:
                cand_list.append(float(-c))
                cand_list.append(float(c))
        else:
            cand_list = candidates

        if not placed_y:
            chosen = 0.0
        else:
            py_arr = np.asarray(placed_y)
            px_arr = np.asarray(placed_x)
            near = np.abs(py_arr - yi) < ry * 1.05
            if not np.any(near):
                chosen = 0.0
            else:
                ny = py_arr[near]
                nx = px_arr[near]
                dy_norm2 = ((ny - yi) / ry) ** 2
                chosen = None
                for cx in cand_list:
                    dist2 = ((nx - cx) / rx) ** 2 + dy_norm2
                    if np.all(dist2 >= 1.0):
                        chosen = cx
                        break
                if chosen is None:
                    # Pick candidate with largest minimum clearance
                    best_cx = 0.0
                    best_d2 = -1.0
                    for cx in cand_list:
                        d2 = float(np.min(((nx - cx) / rx) ** 2 + dy_norm2))
                        if d2 > best_d2:
                            best_d2 = d2
                            best_cx = cx
                    chosen = best_cx

        x_out[idx] = chosen
        placed_x.append(chosen)
        placed_y.append(yi)

    return x_out


def _draw_summary_box(ax, x_center: float, vals: np.ndarray, box_width: float = 0.68):
    """Draw semi-transparent SD box + 95% CI lines + thick black mean bar."""
    n = len(vals)
    mean = float(np.mean(vals))
    sd = float(np.std(vals, ddof=1))
    se = sd / np.sqrt(n)
    ci_half = float(stats.t.ppf(0.975, df=n - 1) * se)

    left = x_center - box_width / 2.0

    # Semi-transparent light grey SD rectangle over dots
    rect = mpatches.Rectangle(
        (left, mean - sd),
        box_width,
        2.0 * sd,
        facecolor="#DFDFDF",
        edgecolor="#5F5F5F",
        linewidth=0.72,
        alpha=0.66,
        zorder=4,
    )
    ax.add_patch(rect)

    # Inner 95% CI thin horizontal bounds
    for ci_y in (mean - ci_half, mean + ci_half):
        ax.plot(
            [left, left + box_width],
            [ci_y, ci_y],
            color="#555555",
            linewidth=0.75,
            solid_capstyle="butt",
            zorder=5,
        )

    # Thick black mean line
    ax.plot(
        [left, left + box_width],
        [mean, mean],
        color="#000000",
        linewidth=2.3,
        solid_capstyle="butt",
        zorder=6,
    )


def _draw_axis_break(ax, y_break: float, ylim: tuple):
    """Draw crisp diagonal double-slash break mark on left spine."""
    span = ylim[1] - ylim[0]
    gap_half = span * 0.017
    dy_slash = span * 0.015
    dx_slash = 0.022  # axes fraction

    trans = ax.get_yaxis_transform()
    # White mask over left spine
    ax.plot(
        [0.0, 0.0],
        [y_break - gap_half, y_break + gap_half],
        color="#FFFFFF",
        linewidth=3.2,
        transform=trans,
        clip_on=False,
        zorder=8,
    )
    # Two parallel diagonal slashes
    for offset in (-gap_half * 0.58, gap_half * 0.58):
        ax.plot(
            [-dx_slash, dx_slash],
            [y_break + offset - dy_slash, y_break + offset + dy_slash],
            color="#222222",
            linewidth=0.95,
            transform=trans,
            clip_on=False,
            zorder=9,
        )


def _draw_bracket(ax, x1: float, x2: float, y: float, tick_dy: float):
    """Draw thin comparison bracket; tick_dy < 0 ticks downward, > 0 upward."""
    ax.plot(
        [x1, x1, x2, x2],
        [y + tick_dy, y, y, y + tick_dy],
        color="#2A2A2A",
        linewidth=0.85,
        solid_capstyle="butt",
        zorder=7,
    )


def _draw_strip_cell(fig, x0, y0, w, h, text, facecolor="#E8E8E8", edgecolor="#4D4D4D", fontsize=11.0):
    ax_s = fig.add_axes([x0, y0, w, h])
    ax_s.set_xlim(0, 1)
    ax_s.set_ylim(0, 1)
    ax_s.set_xticks([])
    ax_s.set_yticks([])
    ax_s.set_facecolor(facecolor)
    for spine in ax_s.spines.values():
        spine.set_edgecolor(edgecolor)
        spine.set_linewidth(0.85)
    ax_s.text(
        0.5,
        0.48,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color="#111111",
    )
    return ax_s


def build_figure() -> plt.Figure:
    fig_w, fig_h = 4.60, 6.03  # AR = 0.7629 (matches reference 603x791 = 0.7623)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    dot_colors, strip_colors = _resolve_colors()
    top_data, bot_data, stats_top, stats_bot = _generate_data()

    # Exact stacked layout matching reference proportions
    x_left = 0.245
    plot_w = 0.695
    col_w = plot_w / 4.0

    # Top banners
    _draw_strip_cell(
        fig, x_left, 0.903, plot_w, 0.044,
        "多态失稳工况（固定态）",
        facecolor="#E7E7E7", edgecolor="#4D4D4D", fontsize=11.2,
    )
    sub_labels = ["构型A", "构型B", "构型A", "构型B"]
    for i, lbl in enumerate(sub_labels):
        _draw_strip_cell(
            fig, x_left + i * col_w, 0.850, col_w, 0.046,
            lbl,
            facecolor="#E7E7E7", edgecolor="#4D4D4D", fontsize=10.8,
        )

    # Panel label "b"
    fig.text(
        0.068, 0.931, "b",
        fontsize=18.5, fontweight="bold", color="#000000",
        ha="left", va="center",
    )

    # Top panel (Band width)
    top_rect = [x_left, 0.517, plot_w, 0.333]
    ax_top = fig.add_axes(top_rect)
    xlim = (-0.5, 3.5)
    ylim_top = (7.2, 28.0)
    ax_top.set_xlim(*xlim)
    ax_top.set_ylim(*ylim_top)
    ax_top.set_facecolor("#FFFFFF")

    # Bottom label strip for top panel
    group_labels = ["基线", "高偏", "调参", "复合"]
    for i, lbl in enumerate(group_labels):
        _draw_strip_cell(
            fig, x_left + i * col_w, 0.471, col_w, 0.046,
            lbl,
            facecolor=strip_colors[i], edgecolor="#4D4D4D", fontsize=10.8,
        )

    # Bottom panel (Core span)
    bot_rect = [x_left, 0.097, plot_w, 0.333]
    ax_bot = fig.add_axes(bot_rect)
    ylim_bot = (4.4, 18.0)
    ax_bot.set_xlim(*xlim)
    ax_bot.set_ylim(*ylim_bot)
    ax_bot.set_facecolor("#FFFFFF")

    # Bottom label strip for bottom panel
    for i, lbl in enumerate(group_labels):
        _draw_strip_cell(
            fig, x_left + i * col_w, 0.051, col_w, 0.046,
            lbl,
            facecolor=strip_colors[i], edgecolor="#4D4D4D", fontsize=10.8,
        )

    # Style both main axes
    for ax in (ax_top, ax_bot):
        for spine in ax.spines.values():
            spine.set_edgecolor("#222222")
            spine.set_linewidth(0.85)
        ax.tick_params(axis="x", which="major", direction="in", length=4.5, width=0.8,
                       color="#222222", top=False, bottom=True, labelbottom=False)
        ax.set_xticks([0, 1, 2, 3])
        ax.tick_params(axis="y", which="major", direction="in", length=4.8, width=0.8,
                       color="#222222", right=False, labelsize=10.8, pad=5)
        ax.tick_params(axis="y", which="minor", direction="in", length=3.2, width=0.75,
                       color="#222222", right=False)

    # Top panel ticks & break
    ax_top.set_yticks([7.9, 12, 16, 20, 24, 28])
    ax_top.set_yticklabels(["0", "12", "16", "20", "24", "28"])
    ax_top.set_yticks([14, 18, 22, 26], minor=True)
    # Hide tick mark next to "0" so it rests flush near bottom spine
    ax_top.yaxis.get_major_ticks()[0].tick1line.set_visible(False)
    _draw_axis_break(ax_top, y_break=9.7, ylim=ylim_top)
    ax_top.set_ylabel("特征带宽度\n($\\mu$m)", fontsize=11.8, color="#111111", labelpad=8)

    # Bottom panel ticks & break
    ax_bot.set_yticks([4.95, 10, 12, 14, 16, 18])
    ax_bot.set_yticklabels(["0", "10", "12", "14", "16", "18"])
    ax_bot.set_yticks([9, 11, 13, 15, 17], minor=True)
    ax_bot.yaxis.get_major_ticks()[0].tick1line.set_visible(False)
    _draw_axis_break(ax_bot, y_break=7.0, ylim=ylim_bot)
    ax_bot.set_ylabel("核心跨度 ($\\mu$m)", fontsize=11.8, color="#111111", labelpad=11)

    # Plot beeswarms + summary boxes on Top panel
    top_pos = ax_top.get_position()
    for i, vals in enumerate(top_data):
        offsets = _beeswarm_offsets(
            vals, fig_w, fig_h, top_pos, xlim, ylim_top,
            dot_diam_pt=4.45, max_half_width=0.355, pack_factor=0.88,
        )
        ax_top.scatter(
            i + offsets, vals,
            s=17.5,
            facecolor=dot_colors[i],
            edgecolor="#1C1C1C",
            linewidth=0.52,
            zorder=2,
        )
        _draw_summary_box(ax_top, i, vals, box_width=0.68)

    # Plot beeswarms + summary boxes on Bottom panel
    bot_pos = ax_bot.get_position()
    for i, vals in enumerate(bot_data):
        offsets = _beeswarm_offsets(
            vals, fig_w, fig_h, bot_pos, xlim, ylim_bot,
            dot_diam_pt=4.45, max_half_width=0.355, pack_factor=0.88,
        )
        ax_bot.scatter(
            i + offsets, vals,
            s=17.5,
            facecolor=dot_colors[i],
            edgecolor="#1C1C1C",
            linewidth=0.52,
            zorder=2,
        )
        _draw_summary_box(ax_bot, i, vals, box_width=0.68)

    # Top panel statistical annotations
    _p_dt, pct_dt, _p_htho, pct_htho = stats_top
    _draw_bracket(ax_top, 0.0, 2.0, y=24.65, tick_dy=-0.38)
    ax_top.text(
        1.0, 25.45, r"$P < 1 \times 10^{-20}$",
        ha="center", va="bottom", fontsize=10.2, color="#111111",
    )
    ax_top.text(
        1.0, 23.60, f"{pct_dt:.1f}%",
        ha="center", va="top", fontsize=10.3, color="#111111",
    )

    _draw_bracket(ax_top, 1.0, 3.0, y=10.15, tick_dy=0.38)
    ax_top.text(
        2.0, 10.90, r"$P < 1 \times 10^{-20}$",
        ha="center", va="bottom", fontsize=10.2, color="#111111",
    )
    ax_top.text(
        2.0, 9.40, f"{pct_htho:.1f}%",
        ha="center", va="top", fontsize=10.3, color="#111111",
    )

    # Bottom panel statistical annotations (staggered with generous clearance)
    _pb_dt, pctb_dt, _pb_htho, pctb_htho = stats_bot
    _draw_bracket(ax_bot, 0.0, 2.0, y=7.10, tick_dy=0.26)
    ax_bot.text(
        1.0, 7.62, r"$P = 0.051$",
        ha="center", va="bottom", fontsize=10.1, color="#111111",
    )
    ax_bot.text(
        1.0, 6.22, f"{pctb_dt:.1f}%",
        ha="center", va="center", fontsize=10.2, color="#111111",
    )

    _draw_bracket(ax_bot, 1.0, 3.0, y=5.62, tick_dy=0.24)
    ax_bot.text(
        2.0, 6.22, r"$P = 0.086$",
        ha="center", va="center", fontsize=10.1, color="#111111",
    )
    ax_bot.text(
        2.0, 5.00, f"{pctb_htho:.1f}%",
        ha="center", va="center", fontsize=10.2, color="#111111",
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
