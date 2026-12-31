"""1:1 replicated dual-panel volcano plot (d09156), Chinese-localized & domain-desensitized."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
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


def _resolve_colors():
    """Return plot colors: exact reference colors by default, or recolored palette when env vars are set."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "teal": cmap(0.32),
            "pink": cmap(0.68),
            "blue": cmap(0.18),
            "orange": cmap(0.84),
            "sig": cmap(0.28),
            "ns": cmap(0.74),
            "recolored": True,
        }
    if pal_name or custom_raw:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728"]
        return {
            "teal": pal[2 % len(pal)],
            "pink": pal[3 % len(pal)],
            "blue": pal[0],
            "orange": pal[1 % len(pal)],
            "sig": pal[4 % len(pal)],
            "ns": pal[5 % len(pal)],
            "recolored": True,
        }
    return {
        "teal": "#ADD9D8",
        "pink": "#F4B1D0",
        "blue": "#2B75B4",
        "orange": "#DB613B",
        "sig": "#6C6867",
        "ns": "#D5D4D2",
        "recolored": False,
    }


def _gen_panel_e_data(rng: np.random.Generator):
    """Synthesize Panel E volcano point cloud matching reference density and thresholds."""
    # Dense V-shaped non-significant background near origin
    n_core = 480
    x_core = rng.normal(0.0, 0.72, n_core)
    x_core = np.clip(x_core, -2.55, 2.55)
    y_core = 1.15 * np.abs(x_core) + np.abs(rng.normal(0.0, 0.55, n_core))
    y_core = np.clip(y_core, 0.04, 3.05)

    # Extra lower-funnel fill around x in [-1.1, 1.1]
    n_mid = 260
    x_mid = rng.uniform(-1.05, 1.05, n_mid)
    y_mid = np.abs(x_mid) * rng.uniform(0.6, 2.2, n_mid) + rng.uniform(0.02, 0.55, n_mid)
    y_mid = np.clip(y_mid, 0.03, 2.95)

    # Sparse non-significant points with small |log2FC| but moderate/high -log(Padj)
    x_lowfc = np.array([-0.92, -0.78, -0.64, -0.48, -0.35, -0.18, 0.14, 0.36, 0.55, 0.78, 0.88, 0.94, -0.82])
    y_lowfc = np.array([3.35, 3.85, 3.12, 3.02, 3.45, 3.08, 3.22, 3.10, 3.62, 4.10, 5.20, 9.42, 7.10])

    x_ns = np.concatenate([x_core, x_mid, x_lowfc])
    y_ns = np.concatenate([y_core, y_mid, y_lowfc])

    # Significant left cluster (x <= -1.12, y >= 3.0)
    x_sig_l = rng.normal(-2.02, 0.42, 36)
    x_sig_l = np.clip(x_sig_l, -2.85, -1.14)
    y_sig_l = rng.gamma(2.2, 0.55, 36) + 2.95
    y_sig_l = np.clip(y_sig_l, 3.05, 6.35)
    # Key visual outliers on left matching reference
    x_sig_l_extra = np.array([-2.80, -2.55, -2.38, -1.82, -1.66, -1.24, -1.18, -2.05, -1.42])
    y_sig_l_extra = np.array([6.25, 4.42, 5.45, 5.42, 6.18, 3.55, 3.12, 4.45, 4.35])

    # Significant right cluster (x >= 1.15, y >= 3.0)
    x_sig_r = rng.normal(1.88, 0.38, 28)
    x_sig_r = np.clip(x_sig_r, 1.18, 2.86)
    y_sig_r = rng.gamma(2.0, 0.48, 28) + 2.95
    y_sig_r = np.clip(y_sig_r, 3.02, 5.05)
    x_sig_r_extra = np.array([1.54, 1.75, 2.62, 2.86, 2.58, 2.34, 1.48, 1.62])
    y_sig_r_extra = np.array([4.72, 4.55, 4.42, 3.68, 3.42, 3.35, 3.72, 3.92])

    x_sig = np.concatenate([x_sig_l, x_sig_l_extra, x_sig_r, x_sig_r_extra])
    y_sig = np.concatenate([y_sig_l, y_sig_l_extra, y_sig_r, y_sig_r_extra])

    return (x_ns, y_ns), (x_sig, y_sig)


def _gen_panel_f_data(rng: np.random.Generator):
    """Synthesize Panel F volcano point cloud matching narrow steep distribution."""
    # Dense bottom block near origin (|x| < 0.72, y < 10)
    n_base = 640
    x_base = rng.uniform(-0.74, 0.74, n_base)
    y_base = np.where(
        np.abs(x_base) < 0.35,
        rng.exponential(2.2, n_base),
        rng.uniform(0.0, 9.6, n_base),
    )
    y_base = np.clip(y_base, 0.0, 9.6)

    # Sparse light gray flanks extending out at low/moderate significance
    x_flank_l = rng.uniform(-2.9, -0.75, 48)
    y_flank_l = rng.exponential(8.0, 48) + 0.5
    y_flank_l = np.clip(y_flank_l, 0.2, 56.0)
    x_flank_r = rng.uniform(0.75, 2.5, 40)
    y_flank_r = rng.exponential(7.5, 40) + 0.5
    y_flank_r = np.clip(y_flank_r, 0.2, 46.0)

    x_ns = np.concatenate([x_base, x_flank_l, x_flank_r])
    y_ns = np.concatenate([y_base, y_flank_l, y_flank_r])

    # Significant dark-gray left column rising steeply
    n_sl = 52
    x_sl = rng.normal(-1.48, 0.30, n_sl)
    x_sl = np.clip(x_sl, -2.18, -0.76)
    y_sl = np.concatenate([
        rng.uniform(12.0, 48.0, 32),
        rng.uniform(48.0, 102.0, 14),
        np.array([118.0, 122.0, 129.0, 131.0, 146.0, 152.0]),
    ])
    x_sl_extra = np.array([-2.16, -2.12, -1.96, -1.86, -1.62, -1.42, -1.24, -1.20, -1.52, -1.16])
    y_sl_extra = np.array([130.0, 20.0, 118.0, 52.0, 44.0, 100.0, 100.0, 56.0, 151.0, 62.0])

    # Significant dark-gray right stream rising from (0.1, 2) toward (1.2, 60)
    n_sr = 46
    t = rng.uniform(0.0, 1.0, n_sr)
    x_sr = 0.22 + 0.96 * (t ** 0.78) + rng.normal(0.0, 0.16, n_sr)
    x_sr = np.clip(x_sr, 0.08, 2.25)
    y_sr = 2.0 + 48.0 * (t ** 1.45) + rng.normal(0.0, 3.8, n_sr)
    y_sr = np.clip(y_sr, 1.2, 58.0)
    x_sr_extra = np.array([1.14, 1.84, 2.16, 1.22, 0.62, 0.42, 0.56, 0.78, 0.96, 1.04])
    y_sr_extra = np.array([60.0, 19.0, 51.0, 26.0, 22.0, 12.0, 15.0, 18.0, 29.0, 34.0])

    x_sig = np.concatenate([x_sl, x_sl_extra, x_sr, x_sr_extra])
    y_sig = np.concatenate([y_sl, y_sl_extra, y_sr, y_sr_extra])

    return (x_ns, y_ns), (x_sig, y_sig)


def main():
    rng = np.random.default_rng(20260405)
    colors = _resolve_colors()
    ns_alpha = 0.55 if colors["recolored"] else 0.92

    fig, (ax_e, ax_f) = plt.subplots(1, 2, figsize=(7.725, 4.795), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.136, right=0.962, bottom=0.205, top=0.802, wspace=0.222)

    # Style both axes with crisp full box frame matching Cell Stem Cell reference
    for ax in (ax_e, ax_f):
        ax.set_facecolor("#FFFFFF")
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#111111")
            spine.set_linewidth(1.35)
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.8,
            width=1.35,
            colors="#111111",
            labelsize=13.0,
            pad=4.0,
        )
        ax.tick_params(
            axis="y",
            which="minor",
            direction="out",
            length=3.2,
            width=1.15,
            colors="#111111",
        )
        ax.grid(False)

    # ---------------- Panel E ----------------
    (e_xns, e_yns), (e_xsig, e_ysig) = _gen_panel_e_data(rng)
    ax_e.scatter(e_xns, e_yns, s=13, c=colors["ns"], edgecolors="none", alpha=ns_alpha, zorder=2, rasterized=False)
    ax_e.scatter(e_xsig, e_ysig, s=34, c=colors["sig"], edgecolors="none", alpha=0.96, zorder=3)

    # Highlighted features (desensitized generic node IDs)
    teal_pts = [
        (1.28, 8.95, "节点A1", (1.64, 8.95), "left", "center", False),
        (1.56, 5.95, "节点A2", (1.62, 7.22), "left", "center", True),
        (1.18, 5.05, "节点A3", (-0.18, 6.08), "center", "center", True),
    ]
    pink_pts = [
        (1.06, 6.72, "节点B1", (0.12, 7.62), "center", "center", False),
        (0.94, 4.65, "节点B2", (-0.58, 4.86), "center", "center", True),
        (1.38, 3.12, "节点B3", (0.64, 3.46), "center", "center", False),
    ]

    for px, py, label, (tx, ty), ha, va, use_line in teal_pts:
        ax_e.scatter([px], [py], s=148, marker="o", facecolors=colors["teal"], edgecolors="#111111", linewidths=1.35, zorder=5)
        if use_line:
            ax_e.annotate(
                label,
                xy=(px, py),
                xytext=(tx, ty),
                ha=ha,
                va=va,
                fontsize=12.4,
                color="#111111",
                arrowprops=dict(arrowstyle="-", color="#111111", lw=1.15, shrinkA=4, shrinkB=8.5),
                zorder=6,
            )
        else:
            ax_e.text(tx, ty, label, ha=ha, va=va, fontsize=12.4, color="#111111", zorder=6)

    for px, py, label, (tx, ty), ha, va, use_line in pink_pts:
        ax_e.scatter([px], [py], s=132, marker="s", facecolors=colors["pink"], edgecolors="#111111", linewidths=1.35, zorder=5)
        if use_line:
            ax_e.annotate(
                label,
                xy=(px, py),
                xytext=(tx, ty),
                ha=ha,
                va=va,
                fontsize=12.4,
                color="#111111",
                arrowprops=dict(arrowstyle="-", color="#111111", lw=1.15, shrinkA=4, shrinkB=8.5),
                zorder=6,
            )
        else:
            ax_e.text(tx, ty, label, ha=ha, va=va, fontsize=12.4, color="#111111", zorder=6)

    ax_e.set_xlim(-3.3, 3.3)
    ax_e.set_ylim(-0.35, 10.6)
    ax_e.set_xticks([-2, 0, 2])
    ax_e.set_yticks([0, 5, 10])
    ax_e.set_yticks([2.5, 7.5], minor=True)
    ax_e.set_ylabel(r"$-\mathrm{log}(\mathrm{P}_{\mathrm{adj}})$", fontsize=15.4, color="#111111", labelpad=8)
    ax_e.set_title("扩增态与非扩增态\n活跃单元对比", fontsize=15.2, color="#111111", pad=12, linespacing=1.18)

    # Bottom-left legend inside Panel E
    leg_handles = [
        Line2D([0], [0], marker="o", linestyle="None", markersize=9.5, markerfacecolor=colors["teal"], markeredgecolor="#111111", markeredgewidth=1.25, label="结构簇"),
        Line2D([0], [0], marker="s", linestyle="None", markersize=8.9, markerfacecolor=colors["pink"], markeredgecolor="#111111", markeredgewidth=1.25, label="周期簇"),
    ]
    ax_e.legend(
        handles=leg_handles,
        loc="lower left",
        bbox_to_anchor=(0.0, 0.0),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.36,
        borderaxespad=0.58,
        fontsize=12.8,
    )

    # Bottom-right orange directional callout
    ax_e.text(0.96, 0.048, "↑扩增簇", transform=ax_e.transAxes, ha="right", va="bottom", fontsize=13.5, fontweight="bold", color=colors["orange"], zorder=6)

    # ---------------- Panel F ----------------
    (f_xns, f_yns), (f_xsig, f_ysig) = _gen_panel_f_data(rng)
    ax_f.scatter(f_xns, f_yns, s=13, c=colors["ns"], edgecolors="none", alpha=ns_alpha, zorder=2)
    ax_f.scatter(f_xsig, f_ysig, s=31, c=colors["sig"], edgecolors="none", alpha=0.96, zorder=3)

    blue_pts = [
        (-1.55, 149.0, "指标S1", (-1.12, 149.0), "left", "center"),
        (-1.26, 141.5, "指标A1", (-0.82, 134.0), "left", "center"),
        (-1.68, 126.0, "指标A2", (-1.40, 108.5), "left", "center"),
        (-1.34, 80.5, "指标C3", (-0.94, 82.0), "left", "center"),
        (-1.82, 70.0, "指标H2", (-1.92, 87.5), "right", "center"),
    ]
    orange_pts = [
        (1.64, 51.0, "指标X2", (1.60, 68.5), "center", "center"),
        (0.92, 42.0, "指标F1", (0.62, 56.0), "right", "center"),
        (0.84, 36.5, "指标M9", (0.48, 36.5), "right", "center"),
    ]

    for px, py, label, (tx, ty), ha, va in blue_pts:
        ax_f.scatter([px], [py], s=152, marker="o", facecolors=colors["blue"], edgecolors="#111111", linewidths=1.35, zorder=5)
        ax_f.text(tx, ty, label, ha=ha, va=va, fontsize=12.4, color="#111111", zorder=6)

    for px, py, label, (tx, ty), ha, va in orange_pts:
        ax_f.scatter([px], [py], s=152, marker="o", facecolors=colors["orange"], edgecolors="#111111", linewidths=1.35, zorder=5)
        ax_f.text(tx, ty, label, ha=ha, va=va, fontsize=12.4, color="#111111", zorder=6)

    # Bottom directional callouts inside Panel F
    ax_f.text(0.03, 0.048, "邻近↓", transform=ax_f.transAxes, ha="left", va="bottom", fontsize=13.5, fontweight="bold", color=colors["blue"], zorder=6)
    ax_f.text(0.97, 0.048, "↑邻近", transform=ax_f.transAxes, ha="right", va="bottom", fontsize=13.5, fontweight="bold", color=colors["orange"], zorder=6)

    ax_f.set_xlim(-3.12, 3.12)
    ax_f.set_ylim(-5.0, 160.0)
    ax_f.set_xticks([-2, 0, 2])
    ax_f.set_yticks([0, 50, 100, 150])
    ax_f.set_title("邻近区与远端区\n扩增单元对比", fontsize=15.2, color="#111111", pad=12, linespacing=1.18)

    # Shared x-axis label centered across both panels
    mid_x = 0.5 * (ax_e.get_position().x0 + ax_f.get_position().x1)
    fig.text(mid_x, 0.072, r"log$_2$(倍比变化)", ha="center", va="center", fontsize=15.4, color="#111111")

    # Panel letters E and F
    fig.text(0.032, 0.916, "E", fontsize=19.0, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.506, 0.916, "F", fontsize=19.0, fontweight="bold", color="#111111", ha="left", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
