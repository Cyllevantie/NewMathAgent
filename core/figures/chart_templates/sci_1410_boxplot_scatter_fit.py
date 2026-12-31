import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _blend_with_white(color_hex: str, white_ratio: float) -> str:
    rgb = np.array(mcolors.to_rgb(color_hex))
    blended = rgb * (1.0 - white_ratio) + np.ones(3) * white_ratio
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        c0_edge = mcolors.to_hex(pal[0])
        c1_edge = mcolors.to_hex(pal[1]) if len(pal) > 1 else mcolors.to_hex(pal[0])
        c0_dot = _blend_with_white(c0_edge, 0.22)
        c1_dot = _blend_with_white(c1_edge, 0.22)
        c0_fill = _blend_with_white(c0_edge, 0.72)
        c1_fill = _blend_with_white(c1_edge, 0.72)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c0_edge = mcolors.to_hex(cmap(0.22))
        c1_edge = mcolors.to_hex(cmap(0.78))
        c0_dot = _blend_with_white(c0_edge, 0.22)
        c1_dot = _blend_with_white(c1_edge, 0.22)
        c0_fill = _blend_with_white(c0_edge, 0.72)
        c1_fill = _blend_with_white(c1_edge, 0.72)
    else:
        # 1:1 matched to reference image & swatches
        c0_edge = "#0072BD"
        c0_dot = "#55A1D2"
        c0_fill = "#CAE2F1"
        c1_edge = "#D95319"
        c1_dot = "#E4835A"
        c1_fill = "#F2E6E0"
    return (c0_edge, c0_dot, c0_fill), (c1_edge, c1_dot, c1_fill)


def _synth_from_five_num(
    rng: np.random.Generator,
    n: int,
    vmin: float,
    q1: float,
    med: float,
    q3: float,
    vmax: float,
    outliers: list[float] | None = None,
) -> np.ndarray:
    """Generate a smooth realistic sample matching target five-number summary."""
    n_out = len(outliers) if outliers else 0
    n_core = n - n_out
    q_idx = [0, n_core // 4, n_core // 2, (3 * n_core) // 4, n_core - 1]

    vals = np.empty(n_core, dtype=float)
    # Piecewise Beta-shaped spacing between exact quantile anchors
    anchors = [vmin, q1, med, q3, vmax]
    for k in range(4):
        lo_i, hi_i = q_idx[k], q_idx[k + 1]
        cnt = hi_i - lo_i + 1
        u = np.linspace(0.0, 1.0, cnt)
        if k in (1, 2):
            # slightly denser near median / inner quartiles
            jitter = rng.uniform(-0.35 / max(cnt, 1), 0.35 / max(cnt, 1), size=cnt)
            u_j = np.clip(u + jitter, 0.02, 0.98)
            u_j[0], u_j[-1] = 0.0, 1.0
            u_j.sort()
        else:
            # realistic slight clumping & spread in tails
            skew = rng.uniform(0.85, 1.15)
            u_s = u**skew
            jitter = rng.uniform(-0.45 / max(cnt, 1), 0.45 / max(cnt, 1), size=cnt)
            u_j = np.clip(u_s + jitter, 0.01, 0.99)
            u_j[0], u_j[-1] = 0.0, 1.0
            u_j.sort()
        vals[lo_i : hi_i + 1] = anchors[k] + u_j * (anchors[k + 1] - anchors[k])

    # Add gentle cluster-like jitter within interior points without crossing quartiles
    for k in range(4):
        lo_i, hi_i = q_idx[k] + 1, q_idx[k + 1]
        if hi_i > lo_i:
            span = anchors[k + 1] - anchors[k]
            vals[lo_i:hi_i] = np.clip(
                vals[lo_i:hi_i] + rng.normal(0.0, span * 0.04, size=hi_i - lo_i),
                anchors[k] + 0.0002,
                anchors[k + 1] - 0.0002,
            )

    if outliers:
        vals = np.concatenate([vals, np.asarray(outliers, dtype=float)])
    rng.shuffle(vals)
    return vals


def main():
    rng = np.random.default_rng(202612)
    (c0_edge, c0_dot, c0_fill), (c1_edge, c1_dot, c1_fill) = _resolve_colors()

    tasks = ["基线", "稳态", "音频", "视频"]
    n_pts = 66

    # (min_w, q1, med, q3, max_w, outliers, bracket_y)
    specs_ctrl = [
        (0.023, 0.050, 0.081, 0.110, 0.141, None, 0.163),
        (0.013, 0.046, 0.068, 0.100, 0.143, None, 0.165),
        (0.014, 0.051, 0.085, 0.107, 0.147, None, 0.158),
        (0.015, 0.065, 0.087, 0.105, 0.155, [0.004], 0.172),
    ]
    specs_exp = [
        (0.002, 0.028, 0.049, 0.083, 0.159, None, 0.163),
        (0.002, 0.026, 0.052, 0.072, 0.135, [0.160], 0.165),
        (0.001, 0.027, 0.057, 0.079, 0.152, None, 0.158),
        (0.001, 0.012, 0.048, 0.076, 0.167, None, 0.172),
    ]

    fig, ax = plt.subplots(figsize=(6.48, 5.42), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    box_w = 0.096
    off_c_box = -0.250
    off_c_dot = -0.086
    off_e_box = 0.086
    off_e_dot = 0.250

    for i in range(len(tasks)):
        x_cb = i + off_c_box
        x_cd = i + off_c_dot
        x_eb = i + off_e_box
        x_ed = i + off_e_dot

        y_ctrl = _synth_from_five_num(rng, n_pts, *specs_ctrl[i][:6])
        y_exp = _synth_from_five_num(rng, n_pts, *specs_exp[i][:6])
        out_c = set(specs_ctrl[i][5] or [])
        out_e = set(specs_exp[i][5] or [])
        y_ctrl_w = y_ctrl[~np.isin(y_ctrl, list(out_c))] if out_c else y_ctrl
        y_exp_w = y_exp[~np.isin(y_exp, list(out_e))] if out_e else y_exp

        # Control boxplot (no flier glyphs; all points drawn as jittered strip)
        bp0 = ax.boxplot(
            [y_ctrl_w],
            positions=[x_cb],
            widths=box_w,
            patch_artist=True,
            showfliers=False,
            whis=(0, 100),
            zorder=2,
            boxprops=dict(facecolor=c0_fill, edgecolor=c0_edge, linewidth=1.6),
            medianprops=dict(color=c0_edge, linewidth=1.6),
            whiskerprops=dict(color="#262626", linewidth=1.35),
            capprops=dict(color="#262626", linewidth=1.35),
        )
        _ = bp0

        # Experimental boxplot
        bp1 = ax.boxplot(
            [y_exp_w],
            positions=[x_eb],
            widths=box_w,
            patch_artist=True,
            showfliers=False,
            whis=(0, 100),
            zorder=2,
            boxprops=dict(facecolor=c1_fill, edgecolor=c1_edge, linewidth=1.6),
            medianprops=dict(color=c1_edge, linewidth=1.6),
            whiskerprops=dict(color="#262626", linewidth=1.35),
            capprops=dict(color="#262626", linewidth=1.35),
        )
        _ = bp1

        # Slight bell-like horizontal jitter matching reference strip density
        jx_c = np.clip(rng.normal(0.0, 0.032, size=len(y_ctrl)), -0.062, 0.062)
        jx_e = np.clip(rng.normal(0.0, 0.032, size=len(y_exp)), -0.062, 0.062)

        ax.scatter(
            x_cd + jx_c,
            y_ctrl,
            s=23,
            color=c0_dot,
            alpha=0.72,
            edgecolors="none",
            linewidths=0.0,
            zorder=3,
        )
        ax.scatter(
            x_ed + jx_e,
            y_exp,
            s=23,
            color=c1_dot,
            alpha=0.74,
            edgecolors="none",
            linewidths=0.0,
            zorder=3,
        )

        # Significance bar + asterisk between the two boxes
        by = specs_ctrl[i][6]
        ax.plot([x_cb, x_eb], [by, by], color="#1A1A1A", linewidth=0.95, zorder=4)
        ax.text(
            0.5 * (x_cb + x_eb),
            by + 0.0022,
            "*",
            ha="center",
            va="bottom",
            fontsize=13.5,
            fontweight="normal",
            color="#111111",
            zorder=5,
        )

    # Axes ticks, labels, and Nature styling
    ax.set_xticks(np.arange(len(tasks)))
    ax.set_xticklabels(tasks, fontsize=11.5, color="#1A1A1A")
    ax.set_xlim(-0.47, 3.47)

    yticks = np.arange(0.0, 0.201, 0.02)
    ylabels = ["0" if abs(v) < 1e-9 else f"{v:.2f}" for v in yticks]
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=11.0, color="#1A1A1A")
    ax.set_ylim(-0.005, 0.209)

    ax.set_ylabel("网络模块度", fontsize=12.0, color="#1A1A1A", labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=3.5,
        width=0.9,
        color="#1A1A1A",
        pad=6,
    )

    # Legend in upper left
    legend_handles = [
        mpatches.Patch(facecolor=c0_fill, edgecolor=c0_edge, linewidth=1.6, label="对照组"),
        mpatches.Patch(facecolor=c1_fill, edgecolor=c1_edge, linewidth=1.6, label="实验组"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.968),
        frameon=False,
        fontsize=11.0,
        handlelength=2.8,
        handleheight=1.12,
        labelspacing=0.45,
        handletextpad=0.65,
    )

    # Adjust subplot margins to match reference framing closely
    fig.subplots_adjust(left=0.145, right=0.965, bottom=0.115, top=0.905)

    # Panel label 'f'
    fig.text(
        0.045,
        0.920,
        "f",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
