import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c))


def _darken(c, factor=0.72):
    rgb = np.clip(_hex_to_rgb(c) * factor, 0.0, 1.0)
    return mcolors.to_hex(rgb)


def _lighten(c, factor=0.42):
    rgb = _hex_to_rgb(c)
    rgb = np.clip(rgb + (1.0 - rgb) * factor, 0.0, 1.0)
    return mcolors.to_hex(rgb)


def _resolve_colors():
    default_colors = ["#E8CD28", "#F7B937", "#4F59A7", "#28306E"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return [pal[0], pal[1], pal[2], pal[3]]
        while len(pal) < 4:
            pal.extend(pal)
        return pal[:4]
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return [mcolors.to_hex(cmap(v)) for v in (0.15, 0.40, 0.70, 0.92)]
    return default_colors


def _gen_trace(rng, n, mu, sigma, spike_prob=0.0, spike_scale=0.0, asym=0.0):
    y = rng.normal(mu, sigma, size=n)
    if spike_prob > 0.0 and spike_scale > 0.0:
        mask = rng.random(n) < spike_prob
        if asym < 0:
            signs = -np.abs(rng.normal(0.0, 1.0, size=mask.sum()))
        elif asym > 0:
            signs = np.abs(rng.normal(0.0, 1.0, size=mask.sum()))
        else:
            signs = rng.standard_normal(size=mask.sum())
        y[mask] += signs * spike_scale
    return y


def _plot_level_hist(ax, y, color, bin_width, mu, sigma, fit_color="#252525"):
    y_min = mu - 4.2 * sigma
    y_max = mu + 4.2 * sigma
    edges = np.arange(y_min, y_max + bin_width, bin_width)
    counts, edges = np.histogram(y, bins=edges)
    centers = 0.5 * (edges[:-1] + edges[1:])
    ax.barh(
        centers,
        counts,
        height=bin_width * 0.88,
        color=_lighten(color, 0.25),
        edgecolor=_darken(color, 0.78),
        linewidth=0.45,
        zorder=2,
    )
    # Gaussian curve fit matching histogram scaling
    yy = np.linspace(y_min, y_max, 400)
    amp = len(y) * bin_width / (np.sqrt(2.0 * np.pi) * sigma)
    fit = amp * np.exp(-0.5 * ((yy - mu) / sigma) ** 2)
    ax.plot(fit, yy, color=fit_color, linewidth=0.95, zorder=3)
    return float(amp)


def _draw_sigma_arrows(ax, x_pos, mu, sigma, label_text, dy_label_offset=0.0, fontsize=11.0, arm_len=0.22):
    """Draw inward vertical arrows bracketing [mu - sigma, mu + sigma]."""
    y_hi = mu + sigma
    y_lo = mu - sigma
    span_y = abs(ax.get_ylim()[1] - ax.get_ylim()[0])
    ext = span_y * arm_len * 0.34

    # Upper inward arrow pointing down to mu + sigma
    ax.annotate(
        "",
        xy=(x_pos, y_hi),
        xytext=(x_pos, y_hi + ext),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", color="black", lw=1.05, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    # Lower inward arrow pointing up to mu - sigma
    ax.annotate(
        "",
        xy=(x_pos, y_lo),
        xytext=(x_pos, y_lo - ext),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", color="black", lw=1.05, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    # Clean sigma label to the right of the lower arrowhead
    ax.text(
        x_pos + 12.0,
        y_lo - ext * 0.52 + dy_label_offset,
        label_text,
        fontsize=fontsize,
        color="black",
        ha="left",
        va="center",
        zorder=7,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_10003, c_10002, c_3, c_2 = _resolve_colors()
    rng = np.random.default_rng(20260304)

    n_pts = 2000
    x = np.arange(1, n_pts + 1)

    # Top row parameters (x 10^-3 S)
    mu_10003, sig_10003 = 3.58810, 0.000024
    mu_10002, sig_10002 = 3.58770, 0.000025
    y_10003 = _gen_trace(rng, n_pts, mu_10003, sig_10003, spike_prob=0.012, spike_scale=0.000035, asym=0.0)
    y_10002 = _gen_trace(rng, n_pts, mu_10002, sig_10002, spike_prob=0.018, spike_scale=0.000040, asym=-0.3)

    # Bottom row parameters (x 10^-7 S)
    mu_3, sig_3 = 7.72, 0.145
    mu_2, sig_2 = 3.92, 0.145
    y_3 = _gen_trace(rng, n_pts, mu_3, sig_3, spike_prob=0.012, spike_scale=0.22, asym=0.0)
    y_2 = _gen_trace(rng, n_pts, mu_2, sig_2, spike_prob=0.014, spike_scale=0.24, asym=0.2)

    # Figure geometry matching reference aspect ratio ~0.998 (640x641)
    fig = plt.figure(figsize=(6.0, 6.0), facecolor="#FFFFFF")

    left_x = 0.238
    w_ts = 0.408
    w_hi = 0.204
    mid_x = left_x + w_ts

    bot_y = 0.162
    h_bot = 0.278
    gap_y = 0.015
    top_y = bot_y + h_bot + gap_y
    h_top = 0.274

    ax_tl = fig.add_axes([left_x, top_y, w_ts, h_top])
    ax_tr = fig.add_axes([mid_x, top_y, w_hi, h_top], sharey=ax_tl)
    ax_bl = fig.add_axes([left_x, bot_y, w_ts, h_bot])
    ax_br = fig.add_axes([mid_x, bot_y, w_hi, h_bot], sharey=ax_bl)

    # Styling spines cleanly
    spine_lw = 1.25
    for ax in (ax_tl, ax_tr, ax_bl, ax_br):
        ax.set_facecolor("#FFFFFF")
        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_linewidth(spine_lw)
            ax.spines[sp].set_color("black")
        ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.15, colors="black", labelsize=12.5)

    # Hide interior/unused spines
    ax_tl.spines["top"].set_visible(False)
    ax_tl.spines["right"].set_visible(False)
    ax_tl.spines["bottom"].set_visible(False)
    ax_tl.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    ax_tr.spines["top"].set_visible(False)
    ax_tr.spines["right"].set_visible(False)
    ax_tr.spines["bottom"].set_visible(False)
    ax_tr.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    ax_tr.tick_params(axis="y", which="both", left=False, labelleft=False)

    ax_bl.spines["top"].set_visible(False)
    ax_bl.spines["right"].set_visible(False)

    ax_br.spines["top"].set_visible(False)
    ax_br.spines["right"].set_visible(False)
    ax_br.tick_params(axis="y", which="both", left=False, labelleft=False)

    # Time series traces
    ax_tl.plot(x, y_10003, color=c_10003, linewidth=0.80, rasterized=False, zorder=2)
    ax_tl.plot(x, y_10002, color=c_10002, linewidth=0.80, rasterized=False, zorder=2)

    ax_bl.plot(x, y_3, color=c_3, linewidth=0.80, rasterized=False, zorder=2)
    ax_bl.plot(x, y_2, color=c_2, linewidth=0.80, rasterized=False, zorder=2)

    # Axis limits
    ax_tl.set_xlim(0, 2000)
    ax_tl.set_ylim(3.587565, 3.588215)
    ax_tl.set_yticks([3.5877, 3.5881])
    ax_tl.set_yticklabels(["3.5877", "3.5881"], fontsize=12.5)

    ax_bl.set_xlim(0, 2000)
    ax_bl.set_ylim(3.25, 9.05)
    ax_bl.set_yticks([4, 8])
    ax_bl.set_yticklabels(["4", "8"], fontsize=12.5)
    ax_bl.set_xticks([500, 1500])
    ax_bl.set_xticklabels(["500", "1,500"], fontsize=12.5)

    # Level text labels (localized Chinese)
    ax_tl.text(1180, 3.588018, "能级 10,003", fontsize=11.5, color="black", ha="center", va="top")
    ax_tl.text(1180, 3.587788, "能级 10,002", fontsize=11.5, color="black", ha="center", va="bottom")
    ax_bl.text(1180, 7.22, "能级 3", fontsize=11.5, color="black", ha="center", va="top")
    ax_bl.text(1180, 4.48, "能级 2", fontsize=11.5, color="black", ha="center", va="bottom")

    # Right marginal histograms + Gaussian fits
    x_hi_max = 295
    ax_tr.set_xlim(0, x_hi_max)
    ax_br.set_xlim(0, x_hi_max)
    ax_br.set_xticks([0, 200])
    ax_br.set_xticklabels(["0", "200"], fontsize=12.5)

    bw_top = 0.0000074
    bw_bot = 0.044
    _plot_level_hist(ax_tr, y_10003, c_10003, bw_top, mu_10003, sig_10003)
    _plot_level_hist(ax_tr, y_10002, c_10002, bw_top, mu_10002, sig_10002)
    _plot_level_hist(ax_br, y_3, c_3, bw_bot, mu_3, sig_3)
    _plot_level_hist(ax_br, y_2, c_2, bw_bot, mu_2, sig_2)

    # Dashed baseline levels across histograms
    x_dash_end = 285
    for yv in (mu_10003, mu_10002):
        ax_tr.plot([0, x_dash_end], [yv, yv], linestyle=(0, (4.0, 2.5)), color="black", linewidth=0.95, zorder=4)
    for yv in (mu_3, mu_2):
        ax_br.plot([0, x_dash_end], [yv, yv], linestyle=(0, (4.0, 2.5)), color="black", linewidth=0.95, zorder=4)

    # Vertical double-headed delta-G arrows
    arrow_x = 278
    ax_tr.annotate(
        "",
        xy=(arrow_x, mu_10003),
        xytext=(arrow_x, mu_10002),
        arrowprops=dict(arrowstyle="<|-|>,head_length=0.55,head_width=0.30", color="black", lw=1.15, shrinkA=1.5, shrinkB=1.5),
        zorder=5,
    )
    ax_tr.text(arrow_x - 14, 0.5 * (mu_10003 + mu_10002), r"$\Delta G_{10,003}$", fontsize=11.5, color="black", ha="right", va="center")

    ax_br.annotate(
        "",
        xy=(arrow_x, mu_3),
        xytext=(arrow_x, mu_2),
        arrowprops=dict(arrowstyle="<|-|>,head_length=0.55,head_width=0.30", color="black", lw=1.15, shrinkA=1.5, shrinkB=1.5),
        zorder=5,
    )
    ax_br.text(arrow_x - 14, 0.5 * (mu_3 + mu_2), r"$\Delta G_{3}$", fontsize=11.5, color="black", ha="right", va="center")

    # Sigma width inward arrows
    _draw_sigma_arrows(ax_tr, 122, mu_10003, sig_10003, r"$\sigma_{10,003}$", dy_label_offset=-0.000002, fontsize=11.0, arm_len=0.30)
    _draw_sigma_arrows(ax_tr, 122, mu_10002, sig_10002, r"$\sigma_{10,002}$", dy_label_offset=0.000005, fontsize=11.0, arm_len=0.30)
    _draw_sigma_arrows(ax_br, 122, mu_3, sig_3, r"$\sigma_{3}$", dy_label_offset=-0.03, fontsize=11.0, arm_len=0.34)
    _draw_sigma_arrows(ax_br, 122, mu_2, sig_2, r"$\sigma_{2}$", dy_label_offset=0.06, fontsize=11.0, arm_len=0.34)

    # Right-side G^0 peak labels (outside clip box, well clear of dashed break)
    ax_tr.text(294, mu_10003 + 0.000006, r"$G^{0}_{10,003}$", fontsize=11.5, color="black", ha="left", va="center", clip_on=False)
    ax_tr.text(294, mu_10002 - 0.000008, r"$G^{0}_{10,002}$", fontsize=11.5, color="black", ha="left", va="center", clip_on=False)
    ax_br.text(294, mu_3 + 0.05, r"$G^{0}_{3}$", fontsize=11.5, color="black", ha="left", va="center", clip_on=False)
    ax_br.text(294, mu_2 - 0.08, r"$G^{0}_{2}$", fontsize=11.5, color="black", ha="left", va="center", clip_on=False)

    # Axis break horizontal dashed lines spanning full plot width
    break_x0 = left_x
    break_x1 = mid_x + w_hi
    for by in (bot_y + h_bot, top_y):
        fig.lines.append(
            matplotlib.lines.Line2D(
                [break_x0, break_x1],
                [by, by],
                transform=fig.transFigure,
                linestyle=(0, (6.0, 2.5)),
                color="black",
                linewidth=1.35,
                zorder=10,
            )
        )

    # Scientific notation multipliers above each panel (clear of tick labels)
    fig.text(left_x - 0.012, top_y + h_top + 0.010, r"$\times 10^{-3}$", fontsize=11.8, color="black", ha="right", va="bottom")
    fig.text(left_x - 0.032, bot_y + h_bot - 0.002, r"$\times 10^{-7}$", fontsize=11.0, color="black", ha="right", va="top")

    # Axis titles (Chinese)
    fig.text(0.068, 0.5 * (bot_y + top_y + h_top), "电导 (S)", fontsize=13.5, color="black", ha="center", va="center", rotation=90)
    ax_bl.set_xlabel("数据点数", fontsize=13.5, labelpad=8, color="black")
    ax_br.set_xlabel("计数", fontsize=13.5, labelpad=8, color="black")

    # Panel label 'c' matching Nature bold sans-serif style
    fig.text(0.095, 0.915, "c", fontsize=21, fontweight="bold", family="DejaVu Sans", color="black", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
