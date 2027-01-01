import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, PathPatch
from matplotlib.path import Path as Curve
from scipy.ndimage import gaussian_filter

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


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _interp_palette(colors, n: int):
    rgb = np.array([mcolors.to_rgb(c) for c in colors], dtype=float)
    if len(rgb) == 1:
        return [mcolors.to_hex(rgb[0])] * n
    xs = np.linspace(0.0, 1.0, len(rgb))
    xq = np.linspace(0.0, 1.0, n)
    out = []
    for x in xq:
        r = np.interp(x, xs, rgb[:, 0])
        g = np.interp(x, xs, rgb[:, 1])
        b = np.interp(x, xs, rgb[:, 2])
        out.append(mcolors.to_hex((r, g, b)))
    return out


def _get_colors():
    recolor = _is_recolor_mode()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        c_blue = pal[0]
        c_purple = pal[1]
        c_pink = pal[2]
        c_cyan = pal[3 % len(pal)]
        c_h22 = _interp_palette(pal, 22)
        c_j7 = _interp_palette(pal, 7)
        if cmap_env:
            hm_cmap = plt.get_cmap(cmap_env)
        else:
            hm_cmap = mcolors.LinearSegmentedColormap.from_list(
                "recolor_hm", ["#F4F6F9", pal[1 % len(pal)], pal[0]]
            )
    else:
        c_blue = "#007FFF"
        c_purple = "#960096"
        c_pink = "#F6728C"
        c_cyan = "#00B1DB"
        c_h22 = [
            "#3B82D6", "#4B58B8", "#6B3FA0", "#9A209A", "#2E6EA8",
            "#3B9AD5", "#2FA89B", "#4FB3BF", "#3CB4C2", "#90D8E4", "#D8DFE6",
            "#EAB4CE", "#F0B6D8", "#F6B0C4", "#F694AA", "#E67AA6",
            "#DE58A8", "#CC4BB4", "#B842B8", "#A844B4", "#9A46B0", "#B274C8",
        ]
        c_j7 = [
            "#0032BA", "#9DA9D6", "#3B9AD5", "#72C1D5",
            "#00B4AF", "#9A4A9B", "#9A70AF",
        ]
        hm_cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("gray_r")
    return {
        "recolor": recolor,
        "blue": c_blue,
        "purple": c_purple,
        "pink": c_pink,
        "cyan": c_cyan,
        "h22": c_h22,
        "j7": c_j7,
        "hm_cmap": hm_cmap,
    }


def _style_clean_ax(ax, top=False, right=False, lw=0.8):
    ax.spines["top"].set_visible(top)
    ax.spines["right"].set_visible(right)
    for side in ("left", "bottom"):
        ax.spines[side].set_linewidth(lw)
        ax.spines[side].set_color("#1A1A1A")
    ax.tick_params(direction="out", length=2.8, width=0.75, color="#1A1A1A", labelsize=8.1, pad=2.0)


def _draw_node_timeline(fig, panel, colors):
    """Use local coordinates to keep text, ticks and marker positions independent."""
    x, y, width, end = {
        "a": (143, 105, 425, 42), "b": (772, 105, 425, 63),
        "e": (723, 714, 274, 14), "g": (618, 1276, 274, 35)
    }[panel]
    ax = fig.add_axes([x/2138, 1-(y+95)/2316, 660/2138, 190/2316])
    ax.set(xlim=(0, 660), ylim=(95, -95))
    ax.axis("off")
    ink = "#101010"
    accent = colors["blue"] if panel in "ab" else ink

    def curve(points, fill="none", lw=1.3):
        codes = [Curve.MOVETO] + [Curve.CURVE4]*(len(points)-1)
        ax.add_patch(PathPatch(Curve(points, codes), facecolor=fill, edgecolor=ink,
                               lw=lw, capstyle="round", clip_on=False))

    curve([(0,-25),(10,-33),(28,-27),(41,-39)], lw=1.1)
    curve([(39,-38),(40,-60),(59,-75),(84,-74),
           (110,-75),(129,-58),(129,-39),
           (129,-20),(42,-18),(39,-38)], "#cfd0d2")
    curve([(86,-61),(70,-84),(104,-98),(111,-71)], "#cfd0d2")
    for r in range(10, 0, -1):
        ax.add_patch(plt.Circle((96,-71),r,color=str(.28+.048*r),lw=0))
    ax.scatter([116],[-50],s=2,c=ink)
    ax.plot([114,139],[-62,-77],color=accent,lw=1)
    ax.scatter([114],[-62],s=29,c=accent,zorder=4)

    def label(u,v,t,c=ink,ha="left"):
        ax.text(u,v,t,fontsize=8.6,ha=ha,va="center",color=c)

    if panel=="a":
        label(145,-78,"基线组、")
        label(262,-78,"方案甲",colors["blue"])
        label(145,-43,"或")
        label(182,-43,"方案乙",colors["purple"])
    elif panel=="b":
        label(145,-78,"方案甲",accent)
    elif panel=="e":
        label(150,-78,"对照方案",colors["pink"])
        label(277,-78,"或")
        label(318,-78,"测试方案甲",colors["blue"])
    else:
        label(150,-78,"对照方案或其他测试方案")
    compact = panel in "eg"
    first = width*(.5 if compact else 7/end)
    ticks = list(np.linspace(0,first,4))
    if panel=="a":
        ticks.extend(np.linspace(first,width,6)[1:-1])
    if panel=="b":
        ticks.extend([139,180,221,262,303,344,385])
        ax.scatter([139,221,262,303,344,385,width],[-26]*7,s=27,c=ink)
        ax.scatter([256],[65],s=27,c=ink)
        label(275,65,"观测时点")
    ax.plot([0,width],[0,0],lw=1.0,color=ink,clip_on=False)
    for u in ticks+[width]:
        ax.plot([u,u],[-13,13],color=ink if u==width else "#999999",
                lw=1.9,solid_capstyle="butt",clip_on=False)
    label(0,34,"0","#999999","center")
    label(first,34,"7","#999999","center")
    label(width,34,f"{end} 天",ha="center")
    label(width-38,-47,"分布" if panel=="e" else "统计",ha="center")
    label(first/2 if compact else 205,70 if compact else 34,"观察阶段","#999999","center")


def _panel_label(fig, x, y, letter):
    fig.text(x, y, letter, fontsize=10.5, fontweight="bold", color="#000000", ha="left", va="top")


def _add_sig_bracket(ax, x1, x2, y, h, text, lw=0.75, fs=8.2):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#1A1A1A", lw=lw, clip_on=False)
    ax.text((x1 + x2) * 0.5, y + h + 0.015 * (ax.get_ylim()[1] - ax.get_ylim()[0]),
            text, ha="center", va="bottom", fontsize=fs, color="#1A1A1A", clip_on=False)


def _generate_flow_cloud(rng, n_main, n_gate, cx_main, cy_main, sx_main, sy_main, cx_g, cy_g, sx_g, sy_g):
    """Create pseudo-log flow cytometry points in [0, 5.2] x [0, 5.2]."""
    xm = rng.normal(cx_main, sx_main, n_main)
    ym = rng.normal(cy_main, sy_main, n_main)
    # Slight tilt
    ym = ym + 0.35 * (xm - cx_main)
    # Tail near y=0.2
    nt = int(n_main * 0.14)
    xt = rng.normal(cx_main - 0.45, 0.55, nt)
    yt = np.clip(rng.exponential(0.32, nt) + 0.1, 0.05, 2.2)
    # Upper right scatter
    nb = int(n_main * 0.012)
    xb = rng.uniform(0.3, 4.3, nb)
    yb = rng.uniform(0.2, 4.1, nb)
    # Gated cluster
    xg = rng.normal(cx_g, sx_g, n_gate)
    yg = rng.normal(cy_g, sy_g, n_gate)
    x = np.clip(np.concatenate([xm, xt, xb, xg]), 0.05, 5.05)
    y = np.clip(np.concatenate([ym, yt, yb, yg]), 0.05, 5.05)
    return x, y


def build_figure(out_png: Path):
    rng = np.random.default_rng(202604)
    C = _get_colors()

    # Exact aspect ratio of 2138 x 2316 = 0.92314
    fig = plt.figure(figsize=(10.0, 10.83), facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: Schematic + dilution response curves
    # =========================================================================
    _panel_label(fig, 0.002, 0.999, "a")
    _draw_node_timeline(fig, "a", C)

    ax_a = fig.add_axes([0.068, 0.792, 0.207, 0.126])
    _style_clean_ax(ax_a)
    dil = np.array([3e-6, 1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2])
    y_lm88 = np.array([0.08, 0.14, 0.36, 1.02, 2.22, 3.30, 3.78, np.nan])
    e_lm88 = np.array([0.02, 0.03, 0.05, 0.10, 0.14, 0.14, 0.12, np.nan])
    y_lm87 = np.array([0.07, 0.11, 0.25, 0.74, 1.56, 2.40, 2.94, 3.04])
    e_lm87 = np.array([0.02, 0.02, 0.04, 0.08, 0.13, 0.14, 0.12, 0.08])
    y_n88 = np.array([0.04, 0.05, 0.05, 0.06, 0.06, 0.07, 0.09, 0.12])
    y_n87 = np.array([0.04, 0.04, 0.05, 0.05, 0.06, 0.06, 0.07, 0.09])

    m88 = ~np.isnan(y_lm88)
    ax_a.errorbar(
        dil[m88], y_lm88[m88], yerr=e_lm88[m88],
        color="#1A1A1A", lw=1.0, elinewidth=0.75, capsize=1.5,
        marker="o", markersize=4.6, markerfacecolor=C["blue"],
        markeredgecolor="#1A1A1A", markeredgewidth=0.65, label="方案甲 主响应", zorder=5,
    )
    ax_a.errorbar(
        dil, y_lm87, yerr=e_lm87,
        color="#1A1A1A", lw=1.0, elinewidth=0.75, capsize=1.5,
        marker="o", markersize=4.6, markerfacecolor=C["purple"],
        markeredgecolor="#1A1A1A", markeredgewidth=0.65, label="方案乙 主响应", zorder=4,
    )
    ax_a.plot(
        dil, y_n88, color="#1A1A1A", lw=0.9,
        marker="s", markersize=4.0, markerfacecolor=C["blue"],
        markeredgecolor="#1A1A1A", markeredgewidth=0.6, label="基线 对 方案甲", zorder=3,
    )
    ax_a.plot(
        dil, y_n87, color="#1A1A1A", lw=0.9,
        marker="s", markersize=4.0, markerfacecolor=C["purple"],
        markeredgecolor="#1A1A1A", markeredgewidth=0.6, label="基线 对 方案乙", zorder=2,
    )
    ax_a.set_xscale("log")
    ax_a.set_xlim(1e-6, 1.5e-2)
    ax_a.set_xticks([1e-6, 1e-5, 1e-4, 1e-3, 1e-2])
    ax_a.set_ylim(-0.08, 4.15)
    ax_a.set_yticks([0, 1, 2, 3, 4])
    ax_a.set_xlabel("输入比例", fontsize=8.5, labelpad=2.5)
    ax_a.set_ylabel("综合得分\n平均值（分）", fontsize=8.2, labelpad=2.5)
    handles, labels = ax_a.get_legend_handles_labels()
    ax_a.legend([handles[i] for i in (2,3,0,1)], [labels[i] for i in (2,3,0,1)],
        loc="upper left", bbox_to_anchor=(0.01, 1.03),
        frameon=False, fontsize=8.2, handlelength=1.4, labelspacing=0.35, handletextpad=0.45,
    )

    # =========================================================================
    # Panel b: Schematic + time-course total response
    # =========================================================================
    _panel_label(fig, 0.308, 0.999, "b")
    _draw_node_timeline(fig, "b", C)

    ax_b = fig.add_axes([0.361, 0.792, 0.203, 0.126])
    _style_clean_ax(ax_b)
    weeks_b = np.array([0, 2, 4, 5, 6, 7, 8, 9], dtype=float)
    vals_b = [
        np.full(5, 100.0),
        10 ** rng.uniform(2.3, 3.85, 7),
        10 ** rng.uniform(2.9, 4.35, 8),
        10 ** rng.uniform(3.6, 4.85, 9),
        10 ** rng.uniform(2.8, 5.10, 10),
        10 ** rng.uniform(4.2, 5.42, 8),
        10 ** rng.uniform(4.0, 4.88, 8),
        10 ** rng.uniform(4.3, 4.92, 7),
    ]
    med_b = []
    for wk, vs in zip(weeks_b, vals_b):
        ax_b.scatter(
            np.full_like(vs, wk), vs, s=26, color=C["blue"],
            edgecolor="#1A1A1A", linewidth=0.55, zorder=4, clip_on=False,
        )
        med_b.append(10 ** np.mean(np.log10(vs)))
    ax_b.plot(weeks_b, med_b, color="#1A1A1A", lw=0.95, zorder=3)
    ax_b.set_yscale("log")
    ax_b.set_ylim(100, 1.3e6)
    ax_b.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6])
    ax_b.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$"])
    ax_b.set_xlim(-0.35, 9.4)
    ax_b.set_xticks([0, 3, 6, 9])
    ax_b.set_xlabel("时间 (周)", fontsize=8.5, labelpad=2.5)
    ax_b.set_ylabel("样本综合得分", fontsize=8.2, labelpad=2.0)
    ax_b.text(0.05, 0.90, "总指标", transform=ax_b.transAxes, fontsize=7.8, va="top", ha="left")

    # =========================================================================
    # Panel c: 3x2 grid of sub-indicator time courses
    # =========================================================================
    _panel_label(fig, 0.600, 0.999, "c")
    fig.text(0.818, 0.960, "样本分项得分", fontsize=8.5, ha="center", va="bottom", color="#1A1A1A")
    fig.add_artist(Line2D([0.650, 0.985], [0.955, 0.955], color="#3A3A3A", lw=0.8, transform=fig.transFigure))

    sub_names = ["指标一", "指标二", "指标三", "指标四", "指标五", "指标六"]
    sub_peaks = [4.95, 5.15, 4.45, 2.95, 2.75, 2.65]
    trends = [[2,3.4,4.25,4.65,4.75,4.96,4.9,4.9],
              [2,3.3,4.0,4.4,4.7,4.9,4.7,4.85],
              [2,2.65,2.8,3.6,4.05,4.15,3.85,3.7],
              [2,2,2.25,2.36,2.94,3.05,2.92,3.1],
              [2,2,2.2,2.25,2.58,2.2,2.1,2.1],
              [2.12,2.1,2.12,2.2,2.54,2.32,2.18,2.38]]
    sub_spreads = [0.55, 0.72, 0.65, 0.42, 0.35, 0.35]
    c_weeks = np.array([0, 2, 4, 5, 6, 7, 8, 9], dtype=float)
    for idx, (sname, pk, sp) in enumerate(zip(sub_names, sub_peaks, sub_spreads)):
        row = idx // 3
        col = idx % 3
        ax_s = fig.add_axes([0.636 + col * 0.116, 0.870 - row * 0.078, 0.106, 0.064])
        _style_clean_ax(ax_s, lw=0.7)
        ax_s.tick_params(labelsize=7.6, length=2.2, pad=1.5)
        for k, wk in enumerate(c_weeks):
            if wk == 0:
                vs = np.full(5, 100.0)
            elif wk == 2:
                if row == 0:
                    logv = np.clip(rng.normal(2.2 + 0.35 * (pk - 2.5), 0.32, 6), 2.0, pk - 0.5)
                else:
                    logv = np.full(6, 2.0)
                vs = 10 ** logv
            else:
                mu = trends[idx][k]
                logv = np.clip(rng.normal(mu, sp, 7), 2.0, 5.8)
                vs = 10 ** logv
            ax_s.scatter(
                np.full_like(vs, wk), vs, s=2.6, color=C["blue"],
                edgecolor="#1A1A1A", linewidth=0.35, zorder=4, clip_on=False,
            )
        ax_s.plot(c_weeks, 10 ** np.array(trends[idx]), color="#1A1A1A", lw=0.65, zorder=3)
        ax_s.set_yscale("log")
        ax_s.set_ylim(100, 1.3e6)
        ax_s.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6])
        if col == 0:
            ax_s.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$"])
        else:
            ax_s.set_yticklabels([])
        ax_s.set_xlim(-0.35, 9.4)
        ax_s.set_xticks([0, 3, 6, 9])
        if row == 1:
            ax_s.set_xticklabels(["0", "3", "6", "9"])
        else:
            ax_s.set_xticklabels([])
        ax_s.text(0.05, 0.94, sname, transform=ax_s.transAxes, fontsize=7.2, va="top", ha="left")

    # =========================================================================
    fig.text(.804,.761,"时间 (周)",ha="center",va="center",fontsize=8.6)
    # Panel d: Surface wash time course (linear)
    # =========================================================================
    _panel_label(fig, 0.009, 0.742, "d")
    fig.text(0.170, 0.681, "分组统计", fontsize=8.5, ha="center", va="bottom", color="#1A1A1A")
    fig.add_artist(Line2D([0.068, 0.271], [0.678, 0.678], color="#3A3A3A", lw=0.8, transform=fig.transFigure))

    ax_d = fig.add_axes([0.068, 0.548, 0.203, 0.125])
    _style_clean_ax(ax_d)
    weeks_d = np.array([0, 2, 4, 5, 6, 7, 8, 9], dtype=float)
    vals_d = [
        rng.uniform(0.08, 0.17, 4),
        rng.uniform(0.10, 0.19, 5),
        rng.uniform(0.22, 0.52, 4),
        rng.uniform(0.21, 0.68, 5),
        rng.uniform(0.14, 0.62, 6),
        rng.uniform(0.38, 0.92, 5),
        rng.uniform(0.30, 1.32, 6),
        rng.uniform(0.66, 0.94, 4),
    ]
    mean_d = []
    for wk, vs in zip(weeks_d, vals_d):
        ax_d.scatter(
            np.full_like(vs, wk), vs, s=26, color=C["blue"],
            edgecolor="#1A1A1A", linewidth=0.55, zorder=4, clip_on=False,
        )
        mean_d.append(np.mean(vs))
    ax_d.plot(weeks_d, mean_d, color="#1A1A1A", lw=0.95, zorder=3)
    ax_d.set_xlim(-0.4, 9.4)
    ax_d.set_xticks([0, 3, 6, 9])
    ax_d.set_ylim(0.0, 1.56)
    ax_d.set_yticks([0, 0.5, 1.0, 1.5])
    ax_d.set_xlabel("时间 (周)", fontsize=8.5, labelpad=2.5)
    ax_d.set_ylabel("分项得分\n平均值（分）", fontsize=8.2, labelpad=2.5)
    ax_d.text(0.05, 0.94, "分项四", transform=ax_d.transAxes, fontsize=7.8, va="top", ha="left")

    # =========================================================================
    # Panel e: Flow cytometry schematic + 3 density plots + bar summary
    # =========================================================================
    _panel_label(fig, 0.326, 0.742, "e")
    _draw_node_timeline(fig, "e", C)

    flow_specs = [
        ("基线", "#3A3A3A", "#1A1A1A", "0.32", 42),
        ("对照组", C["pink"], C["pink"], "0.59", 72),
        ("方案甲", C["blue"], C["blue"], "1.63", 175),
    ]
    grid_e = np.linspace(0, 5.1, 140)
    Xe, Ye = np.meshgrid(grid_e, grid_e)
    for idx, (ftitle, tcol, gcol, gpct, ngate) in enumerate(flow_specs):
        ax_f = fig.add_axes([0.370 + idx * 0.108, 0.548, 0.098, 0.090])
        _style_clean_ax(ax_f, top=True, right=True, lw=0.72)
        xf, yf = _generate_flow_cloud(
            rng, n_main=2200, n_gate=ngate,
            cx_main=3.55, cy_main=2.05, sx_main=0.33, sy_main=0.68,
            cx_g=1.95, cy_g=3.05, sx_g=0.42, sy_g=0.22,
        )
        # Density contour map
        H, _, _ = np.histogram2d(xf, yf, bins=140, range=[[0, 5.1], [0, 5.1]])
        H = gaussian_filter(H.T, sigma=3.25)
        H_norm = H / max(H.max(), 1e-6)
        # Background dots (outer low-density scatter)
        ax_f.scatter(xf, yf, s=0.32, color="#181818", alpha=0.88, linewidths=0, zorder=1)
        levels = [0.06, 0.14, 0.26, 0.42, 0.60, 0.78, 0.94]
        ax_f.contourf(Xe, Ye, H_norm, levels=[.06,1.01], colors=["white"], zorder=2)
        ax_f.contour(Xe, Ye, H_norm, levels=np.linspace(.06,.96,23), colors="#666666", linewidths=0.20, zorder=3)
        # Highlight gate ellipse
        ell = Ellipse((1.95, 3.05), width=2.25, height=1.28, facecolor="none", edgecolor=gcol, linewidth=1.15, zorder=5)
        ax_f.add_patch(ell)
        ax_f.text(1.75, 3.92, gpct, fontsize=7.8, color="#1A1A1A", ha="center", va="bottom", zorder=6)
        ax_f.set_title(ftitle, fontsize=8.0, color=tcol, pad=3.0)
        ax_f.set_xlim(0.0, 5.1)
        ax_f.set_ylim(0.0, 5.1)
        ax_f.set_xticks([0.2, 2.0, 3.0, 4.0, 5.0])
        ax_f.set_yticks([0.2, 2.0, 3.0, 4.0, 5.0])
        if idx == 0:
            ax_f.set_xticklabels(["0", "$10^{2}$", "$10^{3}$", "$10^{4}$", "$10^{5}$"], fontsize=7.1)
            ax_f.annotate("", (.16,-.36), (-.43,-.36), xycoords="axes fraction",
                          arrowprops=dict(arrowstyle="-|>",color="black",lw=.8))
            ax_f.annotate("", (-.43,.24), (-.43,-.37), xycoords="axes fraction",
                          arrowprops=dict(arrowstyle="-|>",color="black",lw=.8))
            ax_f.text(.21,-.36,"横向指标",fontsize=8.5,transform=ax_f.transAxes,va="center")
        else:
            ax_f.set_xticklabels([])
        if idx == 0:
            ax_f.set_yticklabels(["0", "$10^{2}$", "$10^{3}$", "$10^{4}$", "$10^{5}$"], fontsize=7.1)
            ax_f.text(-.43,.31,"纵向指标",fontsize=8.5,transform=ax_f.transAxes,rotation=90,ha="center")
        else:
            ax_f.set_yticklabels([])

    # Panel e summary bar plot
    ax_eb = fig.add_axes([0.754, 0.548, 0.108, 0.155])
    _style_clean_ax(ax_eb)
    e_groups = [
        np.array([0.08, 0.16, 0.25, 0.34, 0.42, 0.48, 0.54, 0.92, 1.24]),
        np.array([0.24, 0.46, 0.55, 0.59, 0.62]),
        np.array([0.74, 0.96, 1.48, 1.68, 1.98, 2.75, 2.90]),
    ]
    e_colors = ["#FFFFFF", C["pink"], C["blue"]]
    e_labels = ["基线", "对照组", "方案甲"]
    for i, (vals, col) in enumerate(zip(e_groups, e_colors)):
        mean_v = float(np.mean(vals))
        sem_v = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))
        ax_eb.bar(
            i, mean_v, width=0.64, facecolor="#FFFFFF",
            edgecolor="#1A1A1A", linewidth=0.85, zorder=2,
        )
        ax_eb.errorbar(
            i, mean_v, yerr=sem_v, color="#1A1A1A",
            elinewidth=0.85, capsize=2.8, capthick=0.85, zorder=4,
        )
        jitter = rng.uniform(-0.14, 0.14, len(vals))
        ax_eb.scatter(
            np.full(len(vals), i) + jitter, vals,
            s=28, facecolor=col, edgecolor="#1A1A1A", linewidth=0.65, zorder=5,
        )
    ax_eb.set_ylim(0, 3.18)
    ax_eb.set_yticks([0, 1, 2, 3])
    ax_eb.set_xticks([0, 1, 2])
    ax_eb.set_xticklabels([])
    ax_eb.set_ylabel("目标样本占比\n（%）", fontsize=8.1, labelpad=2.5)
    _add_sig_bracket(ax_eb, 1, 2, 3.04, 0.08, "$P = 0.0208$", fs=8.2)
    _add_sig_bracket(ax_eb, 0, 2, 3.38, 0.08, "$P = 0.0026$", fs=8.2)

    handles_e = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=5.2,
               markerfacecolor=c, markeredgecolor="#1A1A1A", markeredgewidth=0.7, label=lbl)
        for c, lbl in zip(e_colors, e_labels)
    ]
    ax_eb.legend(
        handles=handles_e, loc="upper left", bbox_to_anchor=(1.04, 1.02),
        frameon=False, fontsize=7.6, handletextpad=0.35, labelspacing=0.42,
    )

    # =========================================================================
    # Panel f: Phylogenetic / hierarchical tree
    # =========================================================================
    _panel_label(fig, 0.002, 0.481, "f")
    ax_ft = fig.add_axes([0.013, 0.302, 0.236, 0.171])
    ax_ft.set_xlim(0.0, 1.05)
    ax_ft.set_ylim(-0.35, 6.6)
    ax_ft.axis("off")

    # Tree structure matching original 7 leaves (top y=6, bottom y=0)
    # Leaves: 对照组(6), 方案丙(5), 方案丁(4), 方案甲(3), 方案己(2), 方案乙(1), 方案戊(0)
    # Root at x=0.04, y=4.6
    # 对照组 dashed from 0.42 to 0.62
    ax_ft.plot([0.04, 0.04], [3.65, 6.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.04, 0.40], [6.0, 6.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.40, 0.62], [6.0, 6.0], color="#1A1A1A", lw=0.95, ls=(0, (3, 2)))

    # Lower clade split at x=0.38
    ax_ft.plot([0.04, 0.38], [3.65, 3.65], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.38, 0.38], [2.36, 5.0], color="#1A1A1A", lw=0.95)
    # 方案丙 branch
    ax_ft.plot([0.38, 0.47], [5.0, 5.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.47, 0.62], [5.0, 5.0], color="#1A1A1A", lw=0.95, ls=(0, (3, 2)))
    # Subclade at x=0.55
    ax_ft.plot([0.38, 0.55], [2.36, 2.36], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.55, 0.55], [1.25, 3.5], color="#1A1A1A", lw=0.95)
    # Upper pair (方案丁, 方案甲)
    ax_ft.plot([0.55, 0.585], [3.5, 3.5], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.585, 0.585], [3.0, 4.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.585, 0.615], [4.0, 4.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.585, 0.615], [3.0, 3.0], color="#1A1A1A", lw=0.95)
    # Lower triplet (方案己, 方案乙, 方案戊)
    ax_ft.plot([0.55, 0.575], [1.25, 1.25], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.575, 0.575], [0.5, 2.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.575, 0.615], [2.0, 2.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.575, 0.595], [0.5, 0.5], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.595, 0.595], [0.0, 1.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.595, 0.615], [1.0, 1.0], color="#1A1A1A", lw=0.95)
    ax_ft.plot([0.595, 0.615], [0.0, 0.0], color="#1A1A1A", lw=0.95)

    leaf_info = [
        (6.0, "对照组", "#1A1A1A"),
        (5.0, "方案丙", "#1A1A1A"),
        (4.0, "方案丁", "#1A1A1A"),
        (3.0, "方案甲", C["blue"]),
        (2.0, "方案己", C["purple"]),
        (1.0, "方案乙", C["purple"]),
        (0.0, "方案戊", C["purple"]),
    ]
    for ly, ltxt, lcol in leaf_info:
        ax_ft.text(0.65, ly, ltxt, fontsize=8.6, color=lcol, va="center", ha="left")

    # Scale bar
    ax_ft.plot([0.39, 0.53], [-0.42, -0.42], color="#1A1A1A", lw=0.9, clip_on=False)
    ax_ft.plot([0.39, 0.39], [-0.30, -0.54], color="#1A1A1A", lw=0.9, clip_on=False)
    ax_ft.plot([0.53, 0.53], [-0.30, -0.54], color="#1A1A1A", lw=0.9, clip_on=False)
    ax_ft.text(0.46, -0.78, "标尺 1", fontsize=7.9, ha="center", va="top", color="#1A1A1A", clip_on=False)

    # =========================================================================
    # Panel g: Schematic + cross-reactivity heatmap
    # =========================================================================
    _panel_label(fig, 0.254, 0.481, "g")
    _draw_node_timeline(fig, "g", C)

    hm_data = np.array([
        [0, 0, 0, 0, 2700, 2550, 2250, 120],
        [0, 0, 0, 0, 3950, 2750, 3400, 160],
        [0, 0, 0, 0, 120, 220, 140, 6000],
        [0, 0, 240, 120, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ], dtype=float)
    row_labels_g = [("方案乙", C["purple"]), ("方案戊", C["purple"]), ("方案甲", C["blue"]), ("方案丙", "#1A1A1A"), ("对照组", "#1A1A1A")]
    col_labels_g = [
        ("基线", "#1A1A1A"), ("对照组", "#1A1A1A"), ("方案丙", "#1A1A1A"), ("方案丁", "#1A1A1A"),
        ("方案己", C["purple"]), ("方案乙", C["purple"]), ("方案戊", C["purple"]), ("方案甲", C["blue"]),
    ]

    ax_g = fig.add_axes([0.332, 0.261, 0.135, 0.083])
    im_g = ax_g.pcolormesh(np.arange(9)-.5, np.arange(6)-.5, hm_data, cmap=C["hm_cmap"], vmin=0, vmax=6000)
    ax_g.invert_yaxis()
    ax_g.set_yticks(range(len(row_labels_g)))
    ax_g.set_yticklabels([t for t, _ in row_labels_g], fontsize=7.6)
    for tick, (_, col) in zip(ax_g.get_yticklabels(), row_labels_g):
        tick.set_color(col)
    ax_g.xaxis.tick_top()
    ax_g.set_xticks(range(len(col_labels_g)))
    ax_g.set_xticklabels([t for t, _ in col_labels_g], fontsize=8.3, rotation=90, ha="center", va="bottom")
    for tick, (_, col) in zip(ax_g.get_xticklabels(), col_labels_g):
        tick.set_color(col)
    ax_g.tick_params(length=0, pad=2.5)
    for sp in ax_g.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.8)
        sp.set_color("#1A1A1A")
    ax_g.set_ylabel("统计对象", fontsize=8.0, labelpad=3.0)
    ax_g.set_xlabel("样本综合得分", fontsize=7.8, labelpad=4.0)
    fig.text(0.400, 0.394, "样本分组", fontsize=7.8, ha="center", va="bottom", color="#1A1A1A")

    ax_gc = fig.add_axes([0.478, 0.261, 0.012, 0.083])
    cb = fig.colorbar(im_g, cax=ax_gc, ticks=[0, 2000, 4000, 6000])
    cb.solids.set_rasterized(False)
    cb.ax.set_yticklabels(["0", "2,000", "4,000", "6,000"], fontsize=5.9)
    cb.outline.set_linewidth(0.75)
    cb.ax.tick_params(length=2.2, width=0.7, pad=2.0)

    # =========================================================================
    # Panel h: Two stacked bar+scatter charts + 22-item shared legend
    # =========================================================================
    _panel_label(fig, 0.551, 0.481, "h")
    fig.text(0.729, 0.429, "基准样本统计", fontsize=8.5, ha="center", va="bottom", color="#1A1A1A")
    fig.add_artist(Line2D([0.607, 0.851], [0.426, 0.426], color="#3A3A3A", lw=0.8, transform=fig.transFigure))

    names_22 = [f"第 {i:02d} 组样本" for i in range(1,23)]
    # Generate 11 samples x 22 configs matrix (log10 response)
    staph_means = np.array([5.55, 5.15, 5.02, 4.95, 4.86, 4.78, 4.65, 4.58, 4.46, 4.25, 4.22])
    coryn_means = np.array([5.15, 4.65, 4.48, 4.82, 4.60, 4.35, 4.18, 4.02, 3.88, 3.72, 3.55])
    log_means_22 = np.concatenate([staph_means, coryn_means])
    n_samples = 11
    mat_h = np.zeros((n_samples, 22))
    for j in range(22):
        spread = 0.78 if j in (0, 11) else 0.31
        mat_h[:, j] = np.clip(rng.normal(log_means_22[j], spread, n_samples), 2.15, 6.45)

    # Top panel h: sorted across 22 configs
    ax_ht = fig.add_axes([0.607, 0.266, 0.244, 0.149])
    _style_clean_ax(ax_ht)
    x_22 = np.arange(22)
    vals_mean_22 = 10 ** np.mean(mat_h, axis=0)
    vals_sem_22 = np.array([
        10 ** (np.mean(mat_h[:, j]) + np.std(mat_h[:, j], ddof=1) / np.sqrt(n_samples)) - vals_mean_22[j]
        for j in range(22)
    ])
    ax_ht.bar(x_22, vals_mean_22, width=0.66, facecolor="#FFFFFF", edgecolor="#3A3A3A", linewidth=0.55, zorder=2)
    ax_ht.errorbar(x_22, vals_mean_22, yerr=vals_sem_22, fmt="none", ecolor="#3A3A3A", elinewidth=0.6, capsize=1.3, zorder=3)
    for j in range(22):
        ys = 10 ** mat_h[:, j]
        xj = np.full(n_samples, j) + rng.uniform(-0.14, 0.14, n_samples)
        ax_ht.scatter(
            xj, ys, s=15.5, facecolor=C["h22"][j],
            edgecolor="#1A1A1A", linewidth=0.38, zorder=4,
        )
    ax_ht.set_yscale("log")
    ax_ht.set_ylim(100, 1.4e7)
    ax_ht.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7])
    ax_ht.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$", "$10^{7}$"], fontsize=7.6)
    ax_ht.set_xlim(-0.75, 21.75)
    ax_ht.set_xticks([])
    ax_ht.set_ylabel("参考样本综合得分", fontsize=8.1, labelpad=2.5)

    # Category brackets beneath top h chart (using figure coordinates for crisp precision)
    yb1 = 0.261
    fig.add_artist(Line2D([0.596, 0.715], [yb1, yb1], color="#1A1A1A", lw=0.75, transform=fig.transFigure))
    fig.text(0.655, yb1 - 0.005, "甲类-主组", fontsize=7.5, ha="center", va="top", color="#1A1A1A")
    yb2 = 0.242
    fig.add_artist(Line2D([0.596, 0.750], [yb2, yb2], color="#1A1A1A", lw=0.75, transform=fig.transFigure))
    fig.text(0.673, yb2 - 0.005, "甲类簇群", fontsize=7.5, ha="center", va="top", color="#1A1A1A")
    fig.add_artist(Line2D([0.759, 0.841], [yb1, yb1], color="#1A1A1A", lw=0.75, transform=fig.transFigure))
    fig.text(0.800, yb1 - 0.005, "乙类簇群", fontsize=7.5, ha="center", va="top", color="#1A1A1A")

    # Bottom panel h: sorted by sample ID
    ax_hb = fig.add_axes([0.607, 0.043, 0.244, 0.149])
    _style_clean_ax(ax_hb)
    sample_labels = ["7", "8", "11", "3", "4", "6", "2", "5", "10", "9", "1"]
    order_s = np.argsort(-np.mean(10 ** mat_h, axis=1))
    mat_hs = mat_h[order_s]
    x_11 = np.arange(n_samples)
    vals_mean_11 = np.mean(10 ** mat_hs, axis=1)
    vals_sem_11 = np.std(10 ** mat_hs, axis=1, ddof=1)/np.sqrt(22)
    ax_hb.bar(x_11, vals_mean_11, width=0.66, facecolor="#FFFFFF", edgecolor="#3A3A3A", linewidth=0.58, zorder=2)
    ax_hb.errorbar(x_11, vals_mean_11, yerr=vals_sem_11, fmt="none", ecolor="#3A3A3A", elinewidth=0.65, capsize=1.6, zorder=3)
    for i in range(n_samples):
        for j in range(22):
            xj = i + rng.uniform(-0.19, 0.19)
            ax_hb.scatter(
                [xj], [10 ** mat_hs[i, j]], s=15.0, facecolor=C["h22"][j],
                edgecolor="#1A1A1A", linewidth=0.35, zorder=4,
            )
    ax_hb.set_yscale("log")
    ax_hb.set_ylim(100, 1.4e7)
    ax_hb.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7])
    ax_hb.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$", "$10^{7}$"], fontsize=7.6)
    ax_hb.set_xlim(-0.7, 10.7)
    ax_hb.set_xticks(x_11)
    ax_hb.set_xticklabels(sample_labels, fontsize=7.9)
    ax_hb.set_xlabel("样本编号", fontsize=8.2, labelpad=2.5)
    ax_hb.set_ylabel("参考样本综合得分", fontsize=8.1, labelpad=2.5)

    # Shared 22-item legend on right of panel h
    ax_hl = fig.add_axes([0.876, 0.097, 0.121, 0.383])
    ax_hl.set_xlim(0, 1)
    ax_hl.set_ylim(0, 24.0)
    ax_hl.axis("off")
    ax_hl.text(0.0, 23.4, "22 组参考配置", fontsize=8.0, va="top", ha="left", color="#1A1A1A")
    ax_hl.plot([.0,.92],[22.48]*2,color="black",lw=.75)
    for j in range(22):
        yy = 21.8 - j * 0.96
        ax_hl.scatter([0.07], [yy], s=24, facecolor=C["h22"][j], edgecolor="#1A1A1A", linewidth=0.55)
        ax_hl.text(0.18, yy, names_22[j], fontsize=8.0, va="center", ha="left", color="#1A1A1A")

    # =========================================================================
    # Panel i: Paired comparison (monoclonal vs polyclonal analog)
    # =========================================================================
    _panel_label(fig, 0.002, 0.242, "i")
    handles_i = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=4.8,
               markerfacecolor="#1A1A1A", markeredgecolor="#1A1A1A", label="单项得分"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=4.8,
               markerfacecolor=C["cyan"], markeredgecolor="#1A1A1A", markeredgewidth=0.6, label="综合得分"),
    ]
    fig.legend(
        handles=handles_i, loc="upper left", bbox_to_anchor=(0.036, 0.243),
        frameon=False, fontsize=7.5, labelspacing=0.35, handletextpad=0.35,
    )

    ax_i = fig.add_axes([0.105, 0.043, 0.106, 0.148])
    _style_clean_ax(ax_i)
    n_pair = 11
    y_mono = np.full(n_pair, 100.0)
    y_poly = 10 ** np.linspace(4.78, 5.44, n_pair) + rng.normal(0, 1.5e4, n_pair)
    y_poly = np.clip(y_poly, 5.2e4, 3.0e5)
    mean_poly = float(np.mean(y_poly))
    sem_poly = float(np.std(y_poly, ddof=1) / np.sqrt(n_pair))

    ax_i.bar([0], [105.0], width=0.58, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.8, zorder=1)
    ax_i.bar([1], [mean_poly], width=0.58, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.8, zorder=1)
    ax_i.errorbar([1], [mean_poly], yerr=[sem_poly], color="#1A1A1A", elinewidth=0.85, capsize=2.8, zorder=3)
    for k in range(n_pair):
        ax_i.plot([0, 1], [y_mono[k], y_poly[k]], color="#1A1A1A", lw=0.75, zorder=2)
    ax_i.scatter(np.zeros(n_pair), y_mono, s=22, facecolor="#1A1A1A", edgecolor="#1A1A1A", zorder=4, clip_on=False)
    ax_i.scatter(np.ones(n_pair), y_poly, s=22, facecolor=C["cyan"], edgecolor="#1A1A1A", linewidth=0.55, zorder=4)
    ax_i.set_yscale("log")
    ax_i.set_ylim(100, 1.3e6)
    ax_i.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6])
    ax_i.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$"])
    ax_i.set_xlim(-0.55, 1.55)
    ax_i.set_xticks([])
    ax_i.set_xlabel("甲类样本分组", fontsize=8.2, labelpad=4.5)
    ax_i.set_ylabel("甲类样本得分", fontsize=8.2, labelpad=2.5)
    ax_i.plot([0,1],[4.45e5]*2,color="black",lw=.7)
    ax_i.text(0.5, 4.6e5, "$P < 0.0001$", fontsize=7.6, ha="center", va="bottom", color="#1A1A1A")

    # =========================================================================
    # Panel j: External node group bar + scatter
    # =========================================================================
    _panel_label(fig, 0.254, 0.242, "j")
    fig.text(0.388, 0.202, "外部样本统计", fontsize=8.5, ha="center", va="bottom", color="#1A1A1A")
    fig.add_artist(Line2D([0.308, 0.468], [0.195, 0.195], color="#3A3A3A", lw=0.8, transform=fig.transFigure))

    ax_j = fig.add_axes([0.308, 0.043, 0.160, 0.148])
    _style_clean_ax(ax_j)
    j_labels = [f"组{i}" for i in range(1,8)]
    j_log_means = [5.12, 4.34, 4.02, 3.98, 4.05, 3.88, 3.68]
    for k, (jl, lm, jc) in enumerate(zip(j_labels, j_log_means, C["j7"])):
        vs = 10 ** np.clip(rng.normal(lm, 0.22, 8), 3.15, 5.45)
        m_v = float(np.mean(vs))
        s_v = float(np.std(vs, ddof=1) / np.sqrt(len(vs)))
        ax_j.bar(k, m_v, width=0.62, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.72, zorder=2)
        ax_j.errorbar(k, m_v, yerr=s_v, fmt="none", ecolor="#1A1A1A", elinewidth=0.75, capsize=2.0, zorder=3)
        xj = np.full(len(vs), k) + rng.uniform(-0.16, 0.16, len(vs))
        ax_j.scatter(xj, vs, s=22, facecolor=jc, edgecolor="#1A1A1A", linewidth=0.45, zorder=4)

    handles_j = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=4.4,
               markerfacecolor=C["j7"][k], markeredgecolor="#1A1A1A", markeredgewidth=0.5, label=j_labels[k])
        for k in range(7)
    ]
    ax_j.legend(
        handles=handles_j, loc="upper right", bbox_to_anchor=(1.32, 1.03),
        ncol=2, frameon=False, fontsize=7.1, handletextpad=0.2, columnspacing=0.65, labelspacing=0.25,
    )
    ax_j.set_yscale("log")
    ax_j.set_ylim(100, 1.3e6)
    ax_j.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6])
    ax_j.set_yticklabels(["下限", "$10^{3}$", "$10^{4}$", "$10^{5}$", "$10^{6}$"])
    ax_j.set_xlim(-0.65, 6.65)
    ax_j.set_xticks([])
    ax_j.set_xlabel("外部样本分组", fontsize=8.2, labelpad=4.5)
    ax_j.set_ylabel("样本综合得分", fontsize=8.2, labelpad=2.5)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)
