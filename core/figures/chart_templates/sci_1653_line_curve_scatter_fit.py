"""Standalone 1:1 replication of d09209 (Nat Water multi-panel scatter/trend + error-bar figure).

Chinese-localized & domain-desensitized pure matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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


def _resolve_colors():
    """Return original reference colors by default, or recolored palette when env overrides are set."""
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_discrete:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else "#4DBBD5"
        c2 = pal[2] if len(pal) > 2 else "#00A087"
        c3 = pal[3] if len(pal) > 3 else "#3C5488"
        return {
            "pre_pt": c0,
            "pre_fit": c3,
            "post_pt": c1,
            "post_fit": c2,
            "quick": c0,
            "slow": c1,
            "divider": c2,
            "post_err": c3,
            "post_edge": c3,
            "title_gray": "#5A5A5A",
            "recolor": True,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0, c1, c2, c3 = cmap(0.18), cmap(0.45), cmap(0.72), cmap(0.90)
        return {
            "pre_pt": c0,
            "pre_fit": c3,
            "post_pt": c1,
            "post_fit": c2,
            "quick": c0,
            "slow": c1,
            "divider": c2,
            "post_err": c3,
            "post_edge": c3,
            "title_gray": "#5A5A5A",
            "recolor": True,
        }
    return {
        "pre_pt": "#1E78B4",     # blue hollow triangle (Pre)
        "pre_fit": "#0000F5",    # vivid blue dashed fit (Pre-fit)
        "post_pt": "#E5A82C",    # warm amber plus (Post)
        "post_fit": "#DC1010",   # vivid red dashed fit (Post-fit)
        "quick": "#2F8FCA",      # cerulean blue (quick)
        "slow": "#E2AC2E",       # warm gold (slow)
        "divider": "#DF3A46",    # coral-red vertical dashed divider
        "post_err": "#1A1A1A",   # dark errorbar for post points
        "post_edge": "#1A1A1A",  # dark marker edge for post points
        "title_gray": "#737070", # muted gray season titles
        "recolor": False,
    }


def _mix_curve(q, c_slow, c_quick, k, p):
    """Smooth two-endmember concentration-discharge mixing curve."""
    kq = (k * q) ** p
    return (c_slow + c_quick * kq) / (1.0 + kq)


def _generate_data():
    rng = np.random.default_rng(202409)

    # ---- Panel a: Summer / Autumn (low to moderate discharge) ----
    q_sa_pre = np.array([0.015, 0.036, 0.115, 0.145, 0.185, 0.215, 0.405, 0.670])
    alk_sa_pre = np.array([3615, 3580, 3330, 3380, 3235, 3165, 2905, 2480])
    ca_sa_pre = np.array([3535, 3590, 3165, 3295, 3260, 3195, 2945, 2580])

    q_sa_post_base = np.exp(rng.uniform(np.log(0.24), np.log(2.35), 40))
    # Add a few points matching the visible visual cluster density
    q_sa_post = np.concatenate([
        q_sa_post_base,
        np.array([0.23, 0.28, 0.48, 0.55, 0.62, 0.72, 0.88, 1.05, 1.48, 1.85, 2.20]),
    ])
    q_sa_post.sort()

    # Curve fits for Summer/Autumn (using Panel b endmembers directly)
    q_sa_pre_grid = np.geomspace(0.014, 0.70, 200)
    alk_sa_pre_fit = _mix_curve(q_sa_pre_grid, 4170, 890, 0.844, 0.398)
    ca_sa_pre_fit = _mix_curve(q_sa_pre_grid, 4210, 1070, 0.968, 0.336)

    q_sa_post_grid = np.geomspace(0.23, 2.45, 200)
    alk_sa_post_fit = _mix_curve(q_sa_post_grid, 3840, 2010, 0.701, 0.401)
    ca_sa_post_fit = _mix_curve(q_sa_post_grid, 3780, 2120, 0.762, 0.446)

    alk_sa_post = _mix_curve(q_sa_post, 3840, 2010, 0.701, 0.401) + rng.normal(0, 72, len(q_sa_post))
    alk_sa_post += np.where((q_sa_post > 0.6) & (q_sa_post < 0.85), rng.normal(-35, 35, len(q_sa_post)), 0)
    alk_sa_post = np.clip(alk_sa_post, 2720, 3175)

    ca_sa_post = _mix_curve(q_sa_post, 3780, 2120, 0.762, 0.446) + rng.normal(0, 70, len(q_sa_post))
    ca_sa_post = np.clip(ca_sa_post, 2760, 3220)

    # Inject a couple of characteristic points in SA post
    alk_sa_post[0] = 2945
    alk_sa_post[14] = 2780
    alk_sa_post[18] = 2890
    alk_sa_post[-1] = 2850

    # ---- Panel a: Winter / Spring (moderate to high discharge) ----
    q_ws_pre = np.array([
        0.33, 0.36, 0.42, 0.49, 0.55, 0.62, 0.72, 0.81, 0.90, 0.98,
        1.08, 1.21, 1.38, 1.56, 1.75, 1.98, 2.25, 2.52, 2.82, 3.20,
        3.65, 4.30, 5.45, 6.80,
    ])
    alk_ws_pre_base = _mix_curve(q_ws_pre, 4190, 820, 0.823, 0.457)
    alk_ws_pre = alk_ws_pre_base + rng.normal(0, 48, len(q_ws_pre))
    alk_ws_pre[0] = 3095
    alk_ws_pre[-1] = 1915

    ca_ws_pre_base = _mix_curve(q_ws_pre, 4080, 980, 0.838, 0.442)
    ca_ws_pre = ca_ws_pre_base + rng.normal(0, 45, len(q_ws_pre))
    ca_ws_pre[0] = 3035
    ca_ws_pre[-1] = 1985

    q_ws_pre_grid = np.geomspace(0.32, 6.9, 200)
    alk_ws_pre_fit = _mix_curve(q_ws_pre_grid, 4190, 820, 0.823, 0.457)
    ca_ws_pre_fit = _mix_curve(q_ws_pre_grid, 4080, 980, 0.838, 0.442)

    q_ws_post = np.exp(rng.uniform(np.log(0.34), np.log(4.95), 42))
    q_ws_post.sort()
    q_ws_post_grid = np.geomspace(0.34, 5.05, 200)
    alk_ws_post_fit = _mix_curve(q_ws_post_grid, 4200, 600, 0.528, 0.403)
    ca_ws_post_fit = _mix_curve(q_ws_post_grid, 4030, 950, 0.522, 0.463)

    alk_ws_post = _mix_curve(q_ws_post, 4200, 600, 0.528, 0.403) + rng.normal(0, 72, len(q_ws_post))
    ca_ws_post = _mix_curve(q_ws_post, 4030, 950, 0.522, 0.463) + rng.normal(0, 68, len(q_ws_post))

    # Reproduce the subtle high/low visual outliers seen in Winter/Spring Post
    alk_ws_post[22] = 2880
    alk_ws_post[36] = 2020
    alk_ws_post[-1] = 2130
    ca_ws_post[20] = 2895
    ca_ws_post[-1] = 1835

    # ---- Panel b: Endmember concentration estimates (quick, slow) ----
    # Order: W/Sp pre, S/A pre, W/Sp post, S/A post
    alk_b = {
        "quick_y": np.array([820.0, 890.0, 600.0, 2010.0]),
        "quick_err": np.array([140.0, 190.0, 720.0, 310.0]),
        "slow_y": np.array([4190.0, 4170.0, 4200.0, 3840.0]),
        "slow_err": np.array([135.0, 195.0, 320.0, 275.0]),
    }
    ca_b = {
        "quick_y": np.array([980.0, 1070.0, 950.0, 2120.0]),
        "quick_err": np.array([105.0, 175.0, 790.0, 210.0]),
        "slow_y": np.array([4080.0, 4210.0, 4030.0, 3780.0]),
        "slow_err": np.array([115.0, 175.0, 330.0, 180.0]),
    }

    return {
        "sa_pre": (q_sa_pre, alk_sa_pre, ca_sa_pre),
        "sa_pre_fit": (q_sa_pre_grid, alk_sa_pre_fit, ca_sa_pre_fit),
        "sa_post": (q_sa_post, alk_sa_post, ca_sa_post),
        "sa_post_fit": (q_sa_post_grid, alk_sa_post_fit, ca_sa_post_fit),
        "ws_pre": (q_ws_pre, alk_ws_pre, ca_ws_pre),
        "ws_pre_fit": (q_ws_pre_grid, alk_ws_pre_fit, ca_ws_pre_fit),
        "ws_post": (q_ws_post, alk_ws_post, ca_ws_post),
        "ws_post_fit": (q_ws_post_grid, alk_ws_post_fit, ca_ws_post_fit),
        "alk_b": alk_b,
        "ca_b": ca_b,
    }


def _style_scatter_ax(ax, title, ylabel, yticks, ylim, title_color):
    ax.set_xscale("log")
    ax.set_xlim(0.01, 10.0)
    ax.set_xticks([1e-2, 1e-1, 1e0, 1e1])
    ax.set_xticklabels([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$"])
    ax.xaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.set_xlabel(r"$q\ (\mathrm{mm\ d}^{-1})$", fontsize=11.0, labelpad=4)
    ax.set_ylabel(ylabel, fontsize=11.0, labelpad=6)
    ax.set_title(title, fontsize=11.0, color=title_color, pad=7, fontweight="normal")
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=3.5,
        width=0.75,
        labelsize=9.5,
        top=False,
        right=False,
        pad=4,
    )
    for spine in ax.spines.values():
        spine.set_linewidth(0.75)
        spine.set_color("#1A1A1A")


def _style_err_ax(ax, ylabel):
    ax.set_xlim(-0.85, 3.85)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xticklabels(["冬/春\n前", "夏/秋\n前", "冬/春\n后", "夏/秋\n后"], fontsize=9.2)
    ax.set_ylim(-1000, 5000)
    ax.set_yticks([-1000, 0, 1000, 2000, 3000, 4000, 5000])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.set_ylabel(ylabel, fontsize=11.0, labelpad=6)
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=3.5,
        width=0.75,
        labelsize=9.5,
        top=False,
        right=False,
        pad=4,
    )
    for spine in ax.spines.values():
        spine.set_linewidth(0.75)
        spine.set_color("#1A1A1A")


def _plot_scatter(ax, q_pre, y_pre, q_pre_g, fit_pre, q_post, y_post, q_post_g, fit_post, colors):
    # Post plus markers behind or alongside fits
    ax.plot(
        q_post,
        y_post,
        linestyle="none",
        marker="+",
        markersize=6.2,
        markeredgewidth=1.15,
        color=colors["post_pt"],
        zorder=2,
    )
    # Pre hollow upward triangles
    ax.plot(
        q_pre,
        y_pre,
        linestyle="none",
        marker="^",
        markersize=6.3,
        markerfacecolor="none",
        markeredgecolor=colors["pre_pt"],
        markeredgewidth=1.15,
        zorder=3,
    )
    # Fit lines (dashed)
    ax.plot(
        q_pre_g,
        fit_pre,
        linestyle=(0, (4.5, 3.0)),
        linewidth=1.85,
        color=colors["pre_fit"],
        zorder=4,
    )
    ax.plot(
        q_post_g,
        fit_post,
        linestyle=(0, (4.5, 3.0)),
        linewidth=1.85,
        color=colors["post_fit"],
        zorder=5,
    )


def _plot_err(ax, d, colors):
    ax.axvline(1.5, color=colors["divider"], linestyle=(0, (5.5, 3.8)), linewidth=1.0, zorder=1)
    # Pre (x=0, 1): hollow markers + colored errorbars
    ax.errorbar(
        [0, 1],
        d["quick_y"][:2],
        yerr=d["quick_err"][:2],
        fmt="o",
        markersize=6.5,
        markerfacecolor="none",
        markeredgecolor=colors["quick"],
        markeredgewidth=1.35,
        ecolor=colors["quick"],
        elinewidth=1.3,
        capsize=4.2,
        capthick=1.3,
        zorder=3,
    )
    ax.errorbar(
        [0, 1],
        d["slow_y"][:2],
        yerr=d["slow_err"][:2],
        fmt="v",
        markersize=6.8,
        markerfacecolor="none",
        markeredgecolor=colors["slow"],
        markeredgewidth=1.35,
        ecolor=colors["slow"],
        elinewidth=1.3,
        capsize=4.2,
        capthick=1.3,
        zorder=3,
    )
    # Post (x=2, 3): filled markers + dark edge & errorbars
    ax.errorbar(
        [2, 3],
        d["quick_y"][2:],
        yerr=d["quick_err"][2:],
        fmt="o",
        markersize=6.7,
        markerfacecolor=colors["quick"],
        markeredgecolor=colors["post_edge"],
        markeredgewidth=1.15,
        ecolor=colors["post_err"],
        elinewidth=1.25,
        capsize=4.2,
        capthick=1.25,
        zorder=4,
    )
    ax.errorbar(
        [2, 3],
        d["slow_y"][2:],
        yerr=d["slow_err"][2:],
        fmt="v",
        markersize=7.0,
        markerfacecolor=colors["slow"],
        markeredgecolor=colors["post_edge"],
        markeredgewidth=1.15,
        ecolor=colors["post_err"],
        elinewidth=1.25,
        capsize=4.2,
        capthick=1.25,
        zorder=4,
    )


def main():
    colors = _resolve_colors()
    data = _generate_data()

    # Exact figure proportion matching 1808x1000 (AR=1.808)
    fig = plt.figure(figsize=(10.85, 6.00), facecolor="#FFFFFF")

    # Explicit panel geometry matching original 2x3 square-ish boxes
    w_ax, h_ax = 0.200, 0.360
    x_cols = [0.088, 0.394, 0.708]
    y_rows = [0.600, 0.098]

    ax_alk_sa = fig.add_axes([x_cols[0], y_rows[0], w_ax, h_ax])
    ax_alk_ws = fig.add_axes([x_cols[1], y_rows[0], w_ax, h_ax])
    ax_alk_b = fig.add_axes([x_cols[2], y_rows[0], w_ax, h_ax])

    ax_ca_sa = fig.add_axes([x_cols[0], y_rows[1], w_ax, h_ax])
    ax_ca_ws = fig.add_axes([x_cols[1], y_rows[1], w_ax, h_ax])
    ax_ca_b = fig.add_axes([x_cols[2], y_rows[1], w_ax, h_ax])

    # Top row: Alkalinity (总碱度)
    _plot_scatter(
        ax_alk_sa,
        data["sa_pre"][0], data["sa_pre"][1],
        data["sa_pre_fit"][0], data["sa_pre_fit"][1],
        data["sa_post"][0], data["sa_post"][1],
        data["sa_post_fit"][0], data["sa_post_fit"][1],
        colors,
    )
    _style_scatter_ax(
        ax_alk_sa,
        "夏季/秋季",
        "总碱度\n" + r"浓度 ($\mu\mathrm{eq\ L}^{-1}$)",
        [2000, 2500, 3000, 3500],
        (1750, 3780),
        colors["title_gray"],
    )

    _plot_scatter(
        ax_alk_ws,
        data["ws_pre"][0], data["ws_pre"][1],
        data["ws_pre_fit"][0], data["ws_pre_fit"][1],
        data["ws_post"][0], data["ws_post"][1],
        data["ws_post_fit"][0], data["ws_post_fit"][1],
        colors,
    )
    _style_scatter_ax(
        ax_alk_ws,
        "冬季/春季",
        "总碱度\n" + r"浓度 ($\mu\mathrm{eq\ L}^{-1}$)",
        [2000, 2500, 3000, 3500],
        (1750, 3780),
        colors["title_gray"],
    )

    _plot_err(ax_alk_b, data["alk_b"], colors)
    _style_err_ax(
        ax_alk_b,
        "总碱度\n" + r"(快流, 慢流) ($\mu\mathrm{eq\ L}^{-1}$)",
    )

    # Bottom row: Calcium ion (钙离子)
    _plot_scatter(
        ax_ca_sa,
        data["sa_pre"][0], data["sa_pre"][2],
        data["sa_pre_fit"][0], data["sa_pre_fit"][2],
        data["sa_post"][0], data["sa_post"][2],
        data["sa_post_fit"][0], data["sa_post_fit"][2],
        colors,
    )
    _style_scatter_ax(
        ax_ca_sa,
        "夏季/秋季",
        "钙离子\n" + r"浓度 ($\mu\mathrm{eq\ L}^{-1}$)",
        [1500, 2000, 2500, 3000, 3500],
        (1500, 3780),
        colors["title_gray"],
    )

    _plot_scatter(
        ax_ca_ws,
        data["ws_pre"][0], data["ws_pre"][2],
        data["ws_pre_fit"][0], data["ws_pre_fit"][2],
        data["ws_post"][0], data["ws_post"][2],
        data["ws_post_fit"][0], data["ws_post_fit"][2],
        colors,
    )
    _style_scatter_ax(
        ax_ca_ws,
        "冬季/春季",
        "钙离子\n" + r"浓度 ($\mu\mathrm{eq\ L}^{-1}$)",
        [1500, 2000, 2500, 3000, 3500],
        (1500, 3780),
        colors["title_gray"],
    )

    _plot_err(ax_ca_b, data["ca_b"], colors)
    _style_err_ax(
        ax_ca_b,
        "钙离子\n" + r"(快流, 慢流) ($\mu\mathrm{eq\ L}^{-1}$)",
    )

    # Legend inside panel a (top-left subplot)
    handles_a = [
        Line2D([0], [0], linestyle="none", marker="^", markersize=6.4,
               markerfacecolor="none", markeredgecolor=colors["pre_pt"],
               markeredgewidth=1.2, label="干预前"),
        Line2D([0], [0], linestyle=(0, (4.5, 3.0)), linewidth=1.85,
               color=colors["pre_fit"], label="干预前拟合"),
        Line2D([0], [0], linestyle="none", marker="+", markersize=6.4,
               markeredgewidth=1.2, color=colors["post_pt"], label="干预后"),
        Line2D([0], [0], linestyle=(0, (4.5, 3.0)), linewidth=1.85,
               color=colors["post_fit"], label="干预后拟合"),
    ]
    ax_alk_sa.legend(
        handles=handles_a,
        loc="lower left",
        bbox_to_anchor=(0.02, 0.03),
        frameon=False,
        fontsize=8.9,
        handlelength=2.4,
        handletextpad=0.65,
        labelspacing=0.45,
        borderaxespad=0.2,
    )

    # Legend outside panel b (top-right) using real errorbar-style handles
    ax_leg = fig.add_axes([0.914, 0.690, 0.082, 0.270])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    leg_items = [
        (0.84, "o", "none", colors["quick"], colors["quick"], "快流-前"),
        (0.58, "o", colors["quick"], colors["post_edge"], colors["post_err"], "快流-后"),
        (0.32, "v", "none", colors["slow"], colors["slow"], "慢流-前"),
        (0.06, "v", colors["slow"], colors["post_edge"], colors["post_err"], "慢流-后"),
    ]
    for y_pos, mk, mfc, mec, ec, lbl in leg_items:
        ax_leg.errorbar(
            [0.14], [y_pos], yerr=[0.072],
            fmt=mk, markersize=5.8,
            markerfacecolor=mfc, markeredgecolor=mec, markeredgewidth=1.2,
            ecolor=ec, elinewidth=1.25, capsize=3.5, capthick=1.25,
            clip_on=False,
        )
        ax_leg.text(0.32, y_pos, lbl, va="center", ha="left", fontsize=9.2, color="#1A1A1A")

    # Panel labels a, b
    fig.text(0.008, 0.975, "a", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.618, 0.975, "b", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
