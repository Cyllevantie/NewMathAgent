import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (cmap, c_orig, c_syn, recolor_active)."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_active = bool(env_pal or env_custom)
    cmap_active = bool(env_cmap)

    if cmap_active:
        cmap = plt.get_cmap(env_cmap)
    elif pal_active:
        pal = get_palette("auto")
        cmap = LinearSegmentedColormap.from_list(
            "custom_div", [pal[1], "#F5F7F9", pal[0]], N=256
        )
    else:
        cmap = LinearSegmentedColormap.from_list(
            "ref_rdbu",
            [
                "#053061",
                "#185B96",
                "#428CC0",
                "#94C4DF",
                "#F3F6F8",
                "#F2B397",
                "#D9684E",
                "#A31B2A",
                "#67001F",
            ],
            N=256,
        )

    if pal_active:
        pal = get_palette("auto")
        c_orig = pal[0]
        c_syn = pal[1] if len(pal) > 1 else "#D97B29"
    else:
        c_orig = "#1F77B4"
        c_syn = "#FF7F0E"

    return cmap, c_orig, c_syn, (pal_active or cmap_active)


def _draw_heatmap(ax, data, stars, row_labels, col_labels, cmap, norm, show_row_labels=True, col_fs=6.0, row_fs=6.8):
    nrows, ncols = data.shape
    ax.imshow(data, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")

    # Crisp thin white grid separating cells
    ax.set_xticks(np.arange(-0.5, ncols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, nrows, 1), minor=True)
    ax.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=0.75)
    ax.tick_params(which="minor", bottom=False, left=False)

    ax.set_xticks(np.arange(ncols))
    ax.set_xticklabels(col_labels, fontsize=col_fs, color="#222222", linespacing=1.05)
    ax.set_yticks(np.arange(nrows))
    if show_row_labels:
        ax.set_yticklabels(row_labels, fontsize=row_fs, color="#222222")
    else:
        ax.set_yticklabels([])
    ax.tick_params(axis="both", which="major", length=0, pad=3.0)

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#555555")
        sp.set_linewidth(0.6)

    # Significance annotations centered inside cells
    for r in range(nrows):
        for c in range(ncols):
            mark = stars[r][c]
            if not mark:
                continue
            val = data[r, c]
            txt_color = "#111111" if abs(val) < 0.85 else "#1B1B1B"
            if val <= -1.05:
                txt_color = "#0D1A26"
            fs = 8.0 if mark == "·" else 6.0
            ax.text(
                c,
                r + (0.04 if mark != "·" else 0.02),
                mark,
                ha="center",
                va="center",
                fontsize=fs,
                fontweight="bold" if mark == "·" else "normal",
                color=txt_color,
            )


def _synth_group(rng, n, q25, med, q75, hi_whisk_extra, outliers):
    """Synthesize a clean sample matching target quartiles, whisker cap, and upper outliers."""
    # Piecewise uniform around quartiles so empirical box aligns visually
    n_lo = n // 4
    n_m1 = n // 4
    n_m2 = n // 4
    n_hi = n - n_lo - n_m1 - n_m2

    iqr = max(q75 - q25, 400.0)
    lo_cap = max(0.0, q25 - 0.65 * iqr)
    hi_cap = q75 + hi_whisk_extra

    lo_pts = rng.uniform(lo_cap, q25, size=n_lo)
    m1_pts = rng.uniform(q25, med, size=n_m1)
    m2_pts = rng.uniform(med, q75, size=n_m2)
    hi_pts = rng.uniform(q75, hi_cap, size=n_hi)

    pts = [lo_pts, m1_pts, m2_pts, hi_pts]
    if outliers:
        pts.append(np.array(outliers, dtype=float))
    return np.concatenate(pts)


def _draw_boxplot_panel(ax, spec, c_orig, c_syn, rng, x_labels, show_xlabel=True):
    n_cat = len(x_labels)
    positions_orig = np.arange(n_cat) - 0.19
    positions_syn = np.arange(n_cat) + 0.19

    data_orig = []
    data_syn = []
    for item in spec["groups"]:
        o_q25, o_med, o_q75, o_hi, o_out = item["orig"]
        s_q25, s_med, s_q75, s_hi, s_out = item["syn"]
        data_orig.append(_synth_group(rng, 44, o_q25, o_med, o_q75, o_hi, o_out))
        data_syn.append(_synth_group(rng, 44, s_q25, s_med, s_q75, s_hi, s_out))

    flier_style = dict(
        marker="d",
        markerfacecolor="#4A4A4A",
        markeredgecolor="#4A4A4A",
        markersize=2.1,
        alpha=0.88,
        linestyle="none",
    )
    whisker_style = dict(color="#333333", linewidth=0.75)
    cap_style = dict(color="#333333", linewidth=0.75)
    median_style = dict(color="#1F1F1F", linewidth=1.05)

    bp_o = ax.boxplot(
        data_orig,
        positions=positions_orig,
        widths=0.35,
        patch_artist=True,
        showfliers=True,
        whis=1.35,
        boxprops=dict(facecolor=c_orig, edgecolor="#2F2F2F", linewidth=0.75),
        whiskerprops=whisker_style,
        capprops=cap_style,
        medianprops=median_style,
        flierprops=flier_style,
        zorder=3,
    )
    bp_s = ax.boxplot(
        data_syn,
        positions=positions_syn,
        widths=0.35,
        patch_artist=True,
        showfliers=True,
        whis=1.35,
        boxprops=dict(facecolor=c_syn, edgecolor="#2F2F2F", linewidth=0.75),
        whiskerprops=whisker_style,
        capprops=cap_style,
        medianprops=median_style,
        flierprops=flier_style,
        zorder=3,
    )
    _ = (bp_o, bp_s)

    # Significance markers above category pairs
    for idx, (star_txt, star_y) in enumerate(spec["stars"]):
        if star_txt:
            ax.text(
                idx,
                star_y,
                star_txt,
                ha="center",
                va="bottom",
                fontsize=7.2,
                fontweight="bold",
                color="#1A1A1A",
                zorder=5,
            )

    ax.set_xlim(-0.58, n_cat - 0.42)
    ax.set_ylim(0, 82500)
    ax.set_yticks(np.arange(0, 80001, 10000))
    ax.set_yticklabels([f"{v}" for v in np.arange(0, 80001, 10000)], fontsize=6.2, color="#333333")
    ax.set_xticks(np.arange(n_cat))
    ax.set_xticklabels(x_labels, fontsize=6.5, color="#222222")
    ax.tick_params(axis="both", which="major", length=2.4, width=0.65, color="#444444", pad=2.2)

    ax.yaxis.grid(True, color="#E1E3E6", linewidth=0.55, linestyle="-", zorder=0)
    ax.set_axisbelow(True)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#555555")
    ax.spines["left"].set_linewidth(0.65)
    ax.spines["bottom"].set_color("#555555")
    ax.spines["bottom"].set_linewidth(0.65)

    ax.set_ylabel("特征覆盖量", fontsize=6.8, color="#222222", labelpad=3.0)
    if show_xlabel:
        ax.set_xlabel("模式类型", fontsize=6.8, color="#222222", labelpad=2.5)

    leg_handles = [
        Patch(facecolor=c_orig, edgecolor="#2F2F2F", linewidth=0.65, label="实测数据"),
        Patch(facecolor=c_syn, edgecolor="#2F2F2F", linewidth=0.65, label="合成基准"),
    ]
    leg = ax.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.995, 0.995),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#CCCCCC",
        framealpha=0.92,
        fontsize=6.0,
        handlelength=1.4,
        handleheight=0.85,
        handletextpad=0.45,
        labelspacing=0.25,
        borderpad=0.35,
    )
    leg.get_frame().set_linewidth(0.6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, c_orig, c_syn, _ = _resolve_colors()
    rng = np.random.default_rng(202604)

    fig = plt.figure(figsize=(7.4, 9.59), dpi=240, facecolor="#FFFFFF")

    row_labels = ["模式A", "模式B", "模式C", "模式D", "模式E", "模式F"]

    # ---- Panel A: Three heatmaps + shared colorbar ----
    cols_top = [
        "系统1", "系统2", "系统3", "系统4\n扩展", "系统5", "系统6",
        "系统7\n扩展", "系统8\n复合", "系统9", "系统10", "系统11\n稳态",
    ]
    data_top = np.array([
        [ 0.45,  1.35, -0.95,  1.30,  1.32,  1.30,  1.35,  0.85,  1.35,  1.35,  1.35],
        [-0.12,  1.35,  1.25,  1.32,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35],
        [ 1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35],
        [ 1.35,  1.35,  0.45,  0.60,  1.35,  0.85,  0.90,  0.95,  1.35,  0.65,  1.35],
        [ 0.42,  0.45,  0.32,  0.92,  1.05,  1.25,  1.05,  0.30,  1.35,  1.00,  0.50],
        [ 1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35,  1.35],
    ], dtype=float)
    stars_top = [
        ["",   "*",  "",   "**", "**", "**", "**", "**", "**", "**", "**"],
        ["",   "**", "*",  "**", "**", "**", "**", "**", "**", "**", "**"],
        ["**", "**", "**", "**", "**", "**", "**", "**", "**", "**", "**"],
        ["**", "**", "*",  "",   "**", "",   "**", "**", "**", "*",  "**"],
        ["*",  "**", "**", "**", "**", "**", "**", "**", "**", "**", "**"],
        ["**", "**", "**", "**", "**", "*",  "**", "**", "**", "**", "**"],
    ]

    cols_bl = ["子域B1", "子域B2", "子域B3", "子域B4", "子域B5"]
    data_bl = np.array([
        [-0.08, -0.22,  0.98,  1.35, -1.35],
        [-0.05, -0.78,  0.38,  0.72, -0.58],
        [-1.08, -1.35, -1.35, -1.08, -1.35],
        [-0.65, -1.35, -0.22,  0.02, -0.78],
        [-0.38, -0.95, -0.30, -0.18, -0.48],
        [-0.62, -1.18,  0.32, -0.28, -1.22],
    ], dtype=float)
    stars_bl = [
        ["",   "",   "",   "",   "**"],
        ["",   "",   "",   "",   ""],
        ["*",  "**", "**", "*",  "**"],
        ["",   "**", "",   "",   "**"],
        ["",   "**", "",   "",   ""],
        ["",   "**", "",   "",   "**"],
    ]

    cols_br = ["子域C1", "子域C2", "子域C3", "子域C4"]
    data_br = np.array([
        [ 0.98, -0.22,  0.52, -0.18],
        [ 0.42,  0.50,  1.35, -0.30],
        [-1.02, -1.35, -0.38, -1.05],
        [-0.58, -1.30, -0.48, -0.62],
        [-0.45, -0.75, -0.38, -0.42],
        [-0.78, -0.95, -0.58, -0.78],
    ], dtype=float)
    stars_br = [
        ["*",  "",   "",   ""],
        ["·",  "*",  "**", ""],
        ["*",  "**", "",   "**"],
        ["·",  "**", "·",  ""],
        ["",   "",   "",   ""],
        ["**", "**", "**", "**"],
    ]

    norm = Normalize(vmin=-1.35, vmax=1.35)

    ax_top = fig.add_axes([0.082, 0.818, 0.808, 0.152])
    ax_bl = fig.add_axes([0.082, 0.642, 0.365, 0.130])
    ax_br = fig.add_axes([0.528, 0.642, 0.362, 0.130])
    ax_cb = fig.add_axes([0.908, 0.642, 0.020, 0.328])

    _draw_heatmap(ax_top, data_top, stars_top, row_labels, cols_top, cmap, norm, col_fs=6.0, row_fs=6.6)
    _draw_heatmap(ax_bl, data_bl, stars_bl, row_labels, cols_bl, cmap, norm, col_fs=6.0, row_fs=6.6)
    _draw_heatmap(ax_br, data_br, stars_br, row_labels, cols_br, cmap, norm, col_fs=6.0, row_fs=6.6)

    cb = plt.colorbar(
        plt.cm.ScalarMappable(norm=norm, cmap=cmap),
        cax=ax_cb,
        orientation="vertical",
    )
    cb.set_ticks([-1.0, 0.0, 1.0])
    cb.set_ticklabels(["0.5×", "1×", "2×"])
    cb.ax.tick_params(labelsize=6.0, length=2.2, width=0.6, pad=2.2, colors="#222222")
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor("#444444")

    fig.text(
        0.922, 0.625, r"$\log_2$(实测/合成)",
        ha="center", va="top", fontsize=5.8, color="#222222",
    )

    # Significance key box under bottom-right heatmap (neatly clear of cbar label and Panel C)
    fig.text(
        0.855, 0.606,
        "** q<0.01    * q<0.05    · q<0.1",
        ha="right", va="center", fontsize=5.8, color="#222222",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#C5C8CC", linewidth=0.6),
    )

    # Panel letter A
    fig.text(0.014, 0.968, "A", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # ---- Panels B–G: 3 x 2 grouped boxplots with upper outliers ----
    # Each tuple: (q25, med, q75, hi_whisk_extra, outliers_list)
    specs = {
        "B": {
            "pos": [0.095, 0.432, 0.382, 0.138],
            "label_xy": (0.014, 0.580),
            "stars": [("", 0), ("", 0), ("**", 29500), ("", 0), ("**", 56000), ("**", 15500)],
            "groups": [
                {"orig": (3200, 5200, 8200, 4500, [14200, 15800]),
                 "syn":  (1800, 4200, 8800, 6200, [16200, 18500, 21200, 24000, 29000, 52200])},
                {"orig": (1100, 1650, 2300, 1200, [3400, 4100]),
                 "syn":  (300, 1100, 2900, 2800, [8200, 11500, 13200, 16200, 18000, 24500, 52500])},
                {"orig": (3100, 4100, 5100, 2500, [8400, 9200, 10800]),
                 "syn":  (300, 950, 1950, 1600, [4800, 6500, 7200, 25200])},
                {"orig": (13200, 15200, 17400, 3800, [21500, 22800, 24200]),
                 "syn":  (10200, 12800, 15600, 4900, [29500, 33000, 42200, 45500, 56500, 70200])},
                {"orig": (7800, 9100, 10300, 2400, [13200, 14800, 16800, 17600]),
                 "syn":  (3400, 5200, 7600, 4200, [14500, 26800, 33500, 37200, 38600, 48000, 52800])},
                {"orig": (3500, 4400, 5300, 2200, [8200, 9400, 11500]),
                 "syn":  (400, 950, 1600, 1400, [3400, 4800, 6200])},
            ],
        },
        "C": {
            "pos": [0.578, 0.432, 0.382, 0.138],
            "label_xy": (0.502, 0.580),
            "stars": [("*", 45000), ("**", 9800), ("**", 46500), ("**", 58500), ("**", 60200), ("**", 18000)],
            "groups": [
                {"orig": (6200, 7900, 9600, 2600, [12800, 13400]),
                 "syn":  (1200, 3800, 6200, 4800, [14200, 18200, 22500, 29000, 41800])},
                {"orig": (2200, 2900, 3600, 1200, [5200, 5800]),
                 "syn":  (150, 450, 850, 700, [1800, 2100])},
                {"orig": (8800, 10800, 12600, 3200, [16500, 18500, 19200, 42200]),
                 "syn":  (200, 650, 1350, 1100, [2900, 3400])},
                {"orig": (12400, 13800, 15200, 2200, [17900, 18400]),
                 "syn":  (9800, 11600, 13400, 3200, [17500, 35800, 54200])},
                {"orig": (14800, 17100, 19600, 4200, [24200, 53000]),
                 "syn":  (2800, 4200, 5600, 2400, [8600, 9800])},
                {"orig": (7200, 8600, 10200, 2500, [13200, 14100]),
                 "syn":  (200, 600, 1250, 900, [2600, 3400, 4800])},
            ],
        },
        "D": {
            "pos": [0.095, 0.236, 0.382, 0.138],
            "label_xy": (0.014, 0.384),
            "stars": [("", 0), ("**", 13800), ("**", 78500), ("**", 65500), ("*", 78500), ("**", 17800)],
            "groups": [
                {"orig": (850, 1600, 2400, 1400, [4200]),
                 "syn":  (400, 1500, 3800, 3200, [8200, 11500, 14200, 18800])},
                {"orig": (1800, 2400, 3000, 1000, [4400]),
                 "syn":  (180, 650, 1600, 1500, [4200, 5400, 6500, 9600])},
                {"orig": (3200, 4800, 8200, 4800, [15200, 16200, 19800]),
                 "syn":  (180, 620, 1300, 1100, [2900, 3800, 4600, 8800])},
                {"orig": (20500, 21800, 23400, 3200, [27500, 37200]),
                 "syn":  (9500, 11200, 13200, 3500, [18200, 21500, 26500, 61200])},
                {"orig": (5200, 6200, 7200, 1900, [9600]),
                 "syn":  (2400, 3800, 5400, 2900, [9200, 11200, 12800, 13800])},
                {"orig": (950, 1550, 2250, 1400, [4200, 8800]),
                 "syn":  (180, 580, 1200, 1100, [3200, 4600, 8200, 11800])},
            ],
        },
        "E": {
            "pos": [0.578, 0.236, 0.382, 0.138],
            "label_xy": (0.502, 0.384),
            "stars": [("*", 26800), ("**", 75500), ("**", 61500), ("**", 78500), ("**", 78500), ("**", 27500)],
            "groups": [
                {"orig": (3800, 6200, 8400, 4200, [14200, 15400]),
                 "syn":  (400, 1600, 3900, 3400, [8500, 11200, 13200, 22800])},
                {"orig": (5200, 8600, 10800, 4200, [16200, 21800]),
                 "syn":  (250, 950, 2100, 1800, [5200, 6800, 11200, 17200, 70500])},
                {"orig": (8100, 9600, 11400, 3400, [16500, 18200, 19200, 23200]),
                 "syn":  (180, 550, 1150, 900, [2600, 3800, 5200])},
                {"orig": (25800, 33600, 41800, 17500, [68500, 70800]),
                 "syn":  (9600, 11000, 12800, 3200, [17200, 19800, 21200])},
                {"orig": (17500, 20200, 31600, 14500, [71200]),
                 "syn":  (2400, 3600, 4800, 2200, [7800, 9200, 10800])},
                {"orig": (8000, 9600, 11200, 2900, [15200, 16800, 17800]),
                 "syn":  (180, 620, 1300, 1000, [3200, 4400, 10500, 12200])},
            ],
        },
        "F": {
            "pos": [0.095, 0.042, 0.382, 0.138],
            "label_xy": (0.014, 0.190),
            "stars": [("**", 76500), ("**", 44800), ("**", 37200), ("**", 77200), ("**", 77200), ("**", 14800)],
            "groups": [
                {"orig": (6600, 8100, 9600, 2400, [12600, 13200]),
                 "syn":  (450, 1600, 3400, 2800, [7200, 14200, 31800, 72500])},
                {"orig": (13600, 16400, 19200, 4800, [25200, 26800]),
                 "syn":  (480, 1800, 3800, 3200, [9500, 12800, 14500, 19500, 34200, 41200])},
                {"orig": (3600, 4500, 5600, 2200, [8800, 11500, 13800]),
                 "syn":  (180, 650, 1450, 1200, [3600, 5200, 11800, 14500, 24800, 28200, 32500])},
                {"orig": (22400, 24200, 25800, 3200, [29500, 34500]),
                 "syn":  (9200, 11000, 12800, 3600, [17500, 19800, 24500, 28200, 38200, 42200, 73800])},
                {"orig": (11800, 13100, 14400, 2600, [17500, 18800]),
                 "syn":  (2800, 4200, 5800, 3200, [10500, 12800, 15200, 35800, 37200, 69500])},
                {"orig": (4400, 5100, 5900, 1800, [8200, 9100]),
                 "syn":  (200, 750, 1550, 1400, [3800, 5200, 6400, 8800])},
            ],
        },
        "G": {
            "pos": [0.578, 0.042, 0.382, 0.138],
            "label_xy": (0.502, 0.190),
            "stars": [("**", 78500), ("**", 26800), ("**", 37500), ("**", 78500), ("**", 78500), ("**", 13200)],
            "groups": [
                {"orig": (5000, 6200, 7500, 2200, [10200, 10800]),
                 "syn":  (850, 1800, 3100, 2200, [6200, 7600, 12200, 25200, 34200, 63500])},
                {"orig": (6800, 9800, 12800, 6200, [21800]),
                 "syn":  (650, 2600, 4800, 3600, [9500, 11800, 14200, 15800, 19200])},
                {"orig": (2200, 3400, 4600, 2400, [7800, 9200]),
                 "syn":  (350, 1200, 2600, 2400, [6200, 8800, 11200, 14500, 32500])},
                {"orig": (15600, 17400, 19200, 3600, [24200, 26800]),
                 "syn":  (8000, 9800, 11800, 3400, [16200, 18800, 21200, 26200, 42200, 56500])},
                {"orig": (5400, 6600, 7900, 2400, [11200, 12500]),
                 "syn":  (2000, 3200, 4600, 2800, [8600, 10800, 16500, 31200, 58800, 76200])},
                {"orig": (1400, 2100, 2900, 1400, [4800]),
                 "syn":  (200, 700, 1450, 1200, [3400, 4800, 6800, 8200])},
            ],
        },
    }

    for key in ["B", "C", "D", "E", "F", "G"]:
        spec = specs[key]
        ax = fig.add_axes(spec["pos"])
        _draw_boxplot_panel(ax, spec, c_orig, c_syn, rng, row_labels, show_xlabel=True)
        lx, ly = spec["label_xy"]
        fig.text(lx, ly, key, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
