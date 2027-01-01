import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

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


def _lighten(color, amount=0.35):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _darken(color, amount=0.25):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * (1.0 - amount))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        return {
            "a_green": pal[2 % len(pal)],
            "a_magenta": pal[0 % len(pal)],
            "a_pink": _lighten(pal[0 % len(pal)], 0.35),
            "a_arrow_m": pal[0 % len(pal)],
            "a_arrow_g": pal[2 % len(pal)],
            "orange_line": pal[0 % len(pal)],
            "orange_dot": _lighten(pal[0 % len(pal)], 0.30),
            "orange_edge": _darken(pal[0 % len(pal)], 0.12),
            "blue_line": pal[1 % len(pal)],
            "blue_dot": _lighten(pal[1 % len(pal)], 0.30),
            "blue_edge": _darken(pal[1 % len(pal)], 0.12),
            "d_colors": [pal[i % len(pal)] for i in range(4)],
            "e_green": pal[2 % len(pal)],
            "e_red": pal[0 % len(pal)],
            "bar_blue": pal[0 % len(pal)],
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        cs = [mcolors.to_hex(cmap(v)) for v in (0.15, 0.42, 0.68, 0.90)]
        return {
            "a_green": cs[2],
            "a_magenta": cs[0],
            "a_pink": _lighten(cs[0], 0.35),
            "a_arrow_m": cs[0],
            "a_arrow_g": cs[2],
            "orange_line": cs[0],
            "orange_dot": _lighten(cs[0], 0.28),
            "orange_edge": _darken(cs[0], 0.15),
            "blue_line": cs[2],
            "blue_dot": _lighten(cs[2], 0.28),
            "blue_edge": _darken(cs[2], 0.15),
            "d_colors": cs,
            "e_green": cs[2],
            "e_red": cs[0],
            "bar_blue": cs[1],
        }
    # Exact probed reference colors from d09218.png
    return {
        "a_green": "#2EA949",
        "a_magenta": "#EA008A",
        "a_pink": "#ED5A9F",
        "a_arrow_m": "#D51EB4",
        "a_arrow_g": "#2EA949",
        "orange_line": "#F6921F",
        "orange_dot": "#F9B76B",
        "orange_edge": "#E88B28",
        "blue_line": "#03AEEE",
        "blue_dot": "#57C8F3",
        "blue_edge": "#249ED4",
        "d_colors": ["#54B0E5", "#BD2FBD", "#00976E", "#ECE041"],
        "e_green": "#30A94A",
        "e_red": "#EB1D24",
        "bar_blue": "#0070BA",
    }


def _gen_bias_scatter(rng, amp, scale, noise_sd, tail_extra=None):
    # Dense center bins + sparser tails resembling quantile-binned prediction error data
    x_mid = np.linspace(-0.72, 0.72, 24) + rng.normal(0, 0.025, 24)
    x_neg = np.array([-2.65, -2.05, -1.55, -1.22, -0.98, -0.82]) + rng.normal(0, 0.06, 6)
    x_pos = np.array([0.82, 0.98, 1.25, 1.62, 2.15, 2.70]) + rng.normal(0, 0.06, 6)
    x = np.concatenate([x_neg, x_mid, x_pos])
    y = amp * np.tanh(x / 0.36) * np.exp(-0.18 * np.maximum(np.abs(x) - 0.6, 0) ** 1.4)
    # Add gentle positive tail bias like original plot
    y += 0.032 * np.sign(x) * (np.abs(x) > 1.0)
    y += rng.normal(0, noise_sd, len(x)) * (0.55 + 0.45 * np.tanh(np.abs(x)))
    if tail_extra is not None:
        xe, ye = tail_extra
        x = np.concatenate([x, np.asarray(xe)])
        y = np.concatenate([y, np.asarray(ye)])
    y = np.clip(y, -0.45, 0.45)
    return x, y


def _simple_swarm(y_vals, center_x, max_width=0.34, y_tol=0.44, dx=0.058):
    order = np.argsort(y_vals)
    x_out = np.zeros_like(y_vals, dtype=float)
    placed = []
    for idx in order:
        yv = y_vals[idx]
        candidate = 0.0
        step = 0
        while True:
            if step == 0:
                offs = [0.0]
            else:
                offs = [step * dx, -step * dx]
            found = False
            for off in offs:
                if abs(off) > max_width:
                    continue
                ok = True
                for px, py in placed:
                    if abs(yv - py) < y_tol and abs(off - px) < dx * 0.92:
                        ok = False
                        break
                if ok:
                    candidate = off
                    found = True
                    break
            if found or step > 7:
                break
            step += 1
        x_out[idx] = center_x + candidate
        placed.append((candidate, yv))
    return x_out


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C = _resolve_colors()
    rng = np.random.default_rng(20240918)

    # Match reference image aspect ratio: 2166 x 1047 -> AR = 2.0688
    fig = plt.figure(figsize=(11.8, 5.70), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Conceptual schematic (prediction / input / output error)
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.042, 0.650, 0.170, 0.295])
    ax_a.set_xlim(0.0, 1.02)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.75)
    ax_a.spines["bottom"].set_linewidth(0.75)
    ax_a.set_yticks([])
    ax_a.set_xticks([0.20, 0.56, 0.88])
    ax_a.set_xticklabels(
        ["预测值\n$t$", "输入值\n$t$", "输出值\n$t$"],
        rotation=42,
        ha="right",
        rotation_mode="anchor",
        multialignment="center",
        fontsize=8.0,
    )
    ax_a.tick_params(axis="x", length=0, pad=5)
    ax_a.set_ylabel("观测值", fontsize=8.8, labelpad=6)

    # Dashed reference lines
    ax_a.plot([0.08, 0.99], [0.81, 0.81], ls="--", color="#111111", lw=1.0, zorder=1)
    ax_a.plot([0.62, 0.99], [0.71, 0.71], ls="--", color="#111111", lw=1.0, zorder=1)

    # Vertical double-headed arrows
    ax_a.annotate(
        "",
        xy=(0.20, 0.805),
        xytext=(0.20, 0.305),
        arrowprops=dict(arrowstyle="<->", color=C["a_arrow_m"], lw=1.25, shrinkA=0, shrinkB=0),
        zorder=2,
    )
    ax_a.text(0.255, 0.545, "oPE", fontsize=8.5, color="#111111", va="center", ha="left")

    ax_a.annotate(
        "",
        xy=(0.71, 0.81),
        xytext=(0.71, 0.71),
        arrowprops=dict(arrowstyle="<->", color=C["a_arrow_g"], lw=1.1, shrinkA=0, shrinkB=0),
        zorder=2,
    )
    ax_a.text(1.01, 0.76, "估计\n误差", fontsize=8.0, color="#111111", va="center", ha="left", linespacing=1.05)

    # Nodes
    ax_a.scatter([0.20], [0.27], s=95, color=C["a_green"], edgecolors="#222222", linewidths=0.55, zorder=4)
    ax_a.scatter([0.56], [0.81], s=95, color=C["a_magenta"], edgecolors="#222222", linewidths=0.55, zorder=4)
    ax_a.scatter([0.88], [0.71], s=95, color=C["a_pink"], edgecolors="#222222", linewidths=0.55, zorder=4)

    # ------------------------------------------------------------------
    # Panel b & c: Binned estimation error vs oPE scatter
    # ------------------------------------------------------------------
    def _draw_scatter_panel(rect, show_legend=False, seed_offset=0):
        r_loc = np.random.default_rng(1000 + seed_offset)
        ax = fig.add_axes(rect)
        ax.set_xlim(-3.0, 3.0)
        ax.set_ylim(-0.5, 0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.axhline(0, color="#111111", lw=0.75, zorder=1)
        ax.axvline(0, color="#111111", lw=0.75, zorder=1)
        ax.plot([-0.5, 0.5], [-0.5, 0.5], ls="--", color="#8F8F8F", lw=0.95, zorder=1)

        if seed_offset == 0:
            x_cp, y_cp = _gen_bias_scatter(
                r_loc, 0.118, 1.35, 0.032, tail_extra=([-1.85, 2.55], [0.01, 0.06])
            )
            x_ob, y_ob = _gen_bias_scatter(
                r_loc, 0.088, 1.25, 0.030, tail_extra=([-2.25, -1.65, 1.85], [0.09, 0.01, 0.14])
            )
        else:
            x_cp, y_cp = _gen_bias_scatter(
                r_loc, 0.112, 1.40, 0.034, tail_extra=([-2.15, 2.42], [0.03, 0.12])
            )
            x_ob, y_ob = _gen_bias_scatter(
                r_loc, 0.085, 1.30, 0.031, tail_extra=([-2.45, 1.45, 2.62], [0.04, -0.02, 0.05])
            )

        # Orange first, sky blue on top slightly offset like original
        ax.scatter(
            x_cp,
            y_cp,
            s=17,
            color=C["orange_dot"],
            edgecolors=C["orange_edge"],
            linewidths=0.6,
            alpha=0.90,
            zorder=3,
            label="突变工况",
        )
        ax.scatter(
            x_ob,
            y_ob,
            s=17,
            color=C["blue_dot"],
            edgecolors=C["blue_edge"],
            linewidths=0.6,
            alpha=0.90,
            zorder=4,
            label="异常工况",
        )

        ax.set_xticks([-3, 3])
        ax.set_xticklabels(["-3", "3"], fontsize=8.0)
        ax.set_yticks([-0.5, 0, 0.5])
        ax.set_yticklabels(["-0.5", "0", "0.5"], fontsize=8.0)
        ax.tick_params(length=3, width=0.75, pad=3)
        ax.set_xlabel("预测误差 (oPE)", fontsize=8.6, labelpad=2)
        ax.set_ylabel("估计误差", fontsize=8.6, labelpad=2)

        if show_legend:
            ax.legend(
                loc="upper left",
                frameon=False,
                fontsize=8.0,
                handletextpad=0.35,
                borderaxespad=0.35,
                labelspacing=0.3,
                markerscale=1.05,
            )
        return ax

    _draw_scatter_panel([0.320, 0.642, 0.184, 0.322], show_legend=True, seed_offset=0)
    _draw_scatter_panel([0.562, 0.642, 0.184, 0.322], show_legend=False, seed_offset=1)

    # ------------------------------------------------------------------
    # Panel d: Beeswarm of normalized regression coefficients
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.802, 0.642, 0.186, 0.322])
    ax_d.set_xlim(-0.58, 3.58)
    ax_d.set_ylim(-10.5, 10.5)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.75)
    ax_d.spines["bottom"].set_linewidth(0.75)
    ax_d.axhline(0, color="#111111", lw=0.75, zorder=1)

    d_rng = np.random.default_rng(7788)
    g0 = np.clip(d_rng.normal(1.15, 0.85, 58), -0.35, 3.4)
    g0 = np.append(g0, [6.2])
    g1 = np.clip(d_rng.normal(-0.35, 0.88, 58), -2.4, 2.0)
    g2 = np.clip(d_rng.normal(-1.45, 0.95, 58), -3.8, 0.95)
    g3 = np.clip(d_rng.normal(-0.45, 0.92, 58), -2.5, 2.8)
    groups = [g0, g1, g2, g3]
    x_marks = [7.8, -1.9, -10.1, -3.65]

    for i, (vals, col, xm) in enumerate(zip(groups, C["d_colors"], x_marks)):
        xs = _simple_swarm(vals, center_x=float(i), max_width=0.36, y_tol=0.58, dx=0.072)
        ax_d.scatter(
            xs,
            vals,
            s=12.5,
            color=col,
            edgecolors="#1B1B1B",
            linewidths=0.45,
            zorder=3,
        )
        med = float(np.median(vals))
        ax_d.plot([i - 0.16, i + 0.16], [med, med], color="#111111", lw=0.95, zorder=4)
        ax_d.scatter([i], [xm], marker="x", s=26, color="#111111", linewidths=1.45, zorder=5, clip_on=False)

    ax_d.set_yticks([-10, -5, 0, 5, 10])
    ax_d.set_yticklabels(["-10", "-5", "0", "5", "10"], fontsize=8.0)
    ax_d.set_xticks([0, 1, 2, 3])
    ax_d.set_xticklabels(
        ["PE", "PE×STP\n×工况", "PE×STP", "PE×熵"],
        rotation=0,
        ha="center",
        va="top",
        fontsize=7.3,
        linespacing=1.1,
    )
    ax_d.tick_params(axis="both", length=3, width=0.75, pad=3)
    ax_d.set_ylabel("标准化系数", fontsize=8.6, labelpad=3)

    # ------------------------------------------------------------------
    # Panel e: High-bias vs low-bias conceptual crosshair
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.042, 0.088, 0.180, 0.305])
    ax_e.set_xlim(-1.08, 1.08)
    ax_e.set_ylim(-0.78, 0.86)
    for sp in ("top", "right", "left", "bottom"):
        ax_e.spines[sp].set_visible(False)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    ax_e.axhline(0, color="#111111", lw=0.8, zorder=1)
    ax_e.axvline(0, color="#111111", lw=0.8, zorder=1)

    xs_g = np.array([-0.78, 0.78])
    ax_e.plot(xs_g, 0.85 * xs_g, ls="--", color=C["e_green"], lw=0.95, zorder=2)
    xs_r = np.array([-1.05, 0.96])
    ax_e.plot(xs_r, 0.14 * xs_r, ls="--", color=C["e_red"], lw=0.95, zorder=2)

    ax_e.scatter([0.0], [0.0], s=36, color="#000000", zorder=5)
    ax_e.scatter(
        [-0.33, 0.54],
        [-0.33 * 0.85, 0.54 * 0.85],
        s=52,
        color=C["e_green"],
        edgecolors="#1B1B1B",
        linewidths=0.6,
        zorder=4,
    )
    ax_e.scatter(
        [-0.48, 0.54],
        [-0.48 * 0.14, 0.54 * 0.14],
        s=52,
        color=C["e_red"],
        edgecolors="#1B1B1B",
        linewidths=0.6,
        zorder=4,
    )

    ax_e.text(0.56, 0.56, "高偏差\n样本", fontsize=8.0, color="#111111", ha="center", va="bottom", linespacing=1.08)
    ax_e.text(0.68, 0.14, "低偏差\n样本", fontsize=8.0, color="#111111", ha="center", va="bottom", linespacing=1.08)
    ax_e.set_xlabel("预测误差 (oPE)", fontsize=8.6, labelpad=4)
    ax_e.set_ylabel("估计误差", fontsize=8.6, labelpad=4)

    # ------------------------------------------------------------------
    # Panels f, g, h: Mean bias across signal quantiles
    # ------------------------------------------------------------------
    def _draw_quantile_panel(rect, y_cp, y_ob, se_cp, se_ob, xlabel, show_legend=False):
        ax = fig.add_axes(rect)
        x = np.array([1, 2, 3, 4, 5], dtype=float)
        ax.set_xlim(0.45, 5.55)
        ax.set_ylim(0.20, 0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)

        for vals, ses, col in (
            (y_cp, se_cp, C["orange_line"]),
            (y_ob, se_ob, C["blue_line"]),
        ):
            ax.errorbar(
                x,
                vals,
                yerr=ses,
                fmt="o",
                color=col,
                ecolor=col,
                elinewidth=0.9,
                capsize=0,
                markersize=4.2,
                zorder=4,
            )
            slope, intercept = np.polyfit(x, vals, 1)
            x_fit = np.array([1.0, 5.0])
            ax.plot(x_fit, slope * x_fit + intercept, color=col, lw=1.1, zorder=3)

        ax.set_xticks([1, 2, 3, 4, 5])
        ax.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=8.0)
        ax.set_yticks([0.20, 0.35])
        ax.set_yticklabels(["0.20", "0.35"], fontsize=8.0)
        ax.tick_params(length=3, width=0.75, pad=3)
        ax.set_xlabel(xlabel, fontsize=8.6, labelpad=4)
        ax.set_ylabel("平均偏差", fontsize=8.6, labelpad=2)

        if show_legend:
            handles = [
                Line2D([0], [0], color=C["orange_line"], lw=1.3, label="突变工况"),
                Line2D([0], [0], color=C["blue_line"], lw=1.3, label="异常工况"),
            ]
            ax.legend(
                handles=handles,
                loc="upper left",
                bbox_to_anchor=(0.01, 1.03),
                frameon=False,
                fontsize=7.8,
                handlelength=1.0,
                handletextpad=0.4,
                labelspacing=0.25,
            )
        return ax

    _draw_quantile_panel(
        [0.312, 0.075, 0.124, 0.318],
        np.array([0.318, 0.311, 0.303, 0.268, 0.269]),
        np.array([0.286, 0.257, 0.246, 0.259, 0.233]),
        np.array([0.012, 0.012, 0.012, 0.011, 0.011]),
        np.array([0.011, 0.012, 0.012, 0.012, 0.011]),
        "信号A分位",
        show_legend=True,
    )
    _draw_quantile_panel(
        [0.502, 0.075, 0.124, 0.318],
        np.array([0.317, 0.299, 0.283, 0.292, 0.280]),
        np.array([0.283, 0.257, 0.241, 0.264, 0.247]),
        np.array([0.012, 0.011, 0.011, 0.012, 0.011]),
        np.array([0.011, 0.011, 0.011, 0.012, 0.011]),
        "信号B分位",
        show_legend=False,
    )
    _draw_quantile_panel(
        [0.692, 0.075, 0.124, 0.318],
        np.array([0.326, 0.297, 0.301, 0.276, 0.263]),
        np.array([0.290, 0.257, 0.253, 0.262, 0.223]),
        np.array([0.012, 0.012, 0.012, 0.011, 0.011]),
        np.array([0.012, 0.012, 0.011, 0.011, 0.011]),
        "联合信号分位",
        show_legend=False,
    )

    # ------------------------------------------------------------------
    # Panel i: Sum of bias slopes bar chart (hanging down from 0)
    # ------------------------------------------------------------------
    ax_i = fig.add_axes([0.884, 0.075, 0.106, 0.318])
    bar_vals = np.array([-0.0365, -0.0145, -0.0335, -0.0252, -0.0225])
    bar_errs = np.array([0.0080, 0.0085, 0.0078, 0.0075, 0.0092])
    bar_sig = [True, False, True, True, True]
    bx = np.arange(len(bar_vals))

    ax_i.bar(
        bx,
        bar_vals,
        width=0.78,
        color=C["bar_blue"],
        edgecolor="#111111",
        linewidth=0.75,
        zorder=3,
    )
    ax_i.errorbar(
        bx,
        bar_vals,
        yerr=bar_errs,
        fmt="none",
        ecolor="#111111",
        elinewidth=0.8,
        capsize=2.2,
        capthick=0.8,
        zorder=4,
    )
    for x0, v0, e0, is_sig in zip(bx, bar_vals, bar_errs, bar_sig):
        if is_sig:
            ax_i.text(
                x0,
                v0 - e0 - 0.0012,
                "*",
                ha="center",
                va="top",
                fontsize=11.0,
                fontweight="bold",
                color="#111111",
            )

    ax_i.axhline(0, color="#111111", lw=0.75, zorder=5)
    ax_i.set_xlim(-0.58, 4.58)
    ax_i.set_ylim(-0.052, 0.0008)
    ax_i.spines["top"].set_visible(False)
    ax_i.spines["right"].set_visible(False)
    ax_i.spines["bottom"].set_visible(False)
    ax_i.spines["left"].set_linewidth(0.75)
    ax_i.set_yticks([-0.05, 0])
    ax_i.set_yticklabels(["-0.05", "0"], fontsize=8.0)
    ax_i.set_xticks(bx)
    ax_i.set_xticklabels(
        ["1阶\n+", "2阶\n+", "1阶\n-", "2阶\n-", "信号\nB"],
        rotation=0,
        ha="center",
        va="top",
        fontsize=7.2,
        linespacing=1.05,
    )
    ax_i.tick_params(axis="y", length=3, width=0.75, pad=3)
    ax_i.tick_params(axis="x", length=0, pad=4)
    ax_i.set_ylabel("偏差斜率之和", fontsize=8.6, labelpad=2)

    # ------------------------------------------------------------------
    # Panel labels (a-i) aligned horizontally per row
    # ------------------------------------------------------------------
    labels = [
        ("a", 0.005, 0.968),
        ("b", 0.258, 0.968),
        ("c", 0.500, 0.968),
        ("d", 0.758, 0.968),
        ("e", 0.005, 0.415),
        ("f", 0.258, 0.415),
        ("g", 0.448, 0.415),
        ("h", 0.638, 0.415),
        ("i", 0.836, 0.415),
    ]
    for txt, lx, ly in labels:
        fig.text(lx, ly, txt, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
