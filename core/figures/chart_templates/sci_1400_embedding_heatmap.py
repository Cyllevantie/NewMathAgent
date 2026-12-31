import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch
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

# Biexponential / arcsinh scale matching standard flow-cytometry layout
COFACTOR = 650.0
AX_MIN = -1.80
AX_MAX = 6.35
AX_SPAN = AX_MAX - AX_MIN


def _fwd(v):
    return np.arcsinh(np.asarray(v, dtype=float) / COFACTOR)


# Gate positions matching exact reference fractions (x=0.355, y=0.390)
X_GATE = AX_MIN + 0.355 * AX_SPAN
Y_GATE = AX_MIN + 0.390 * AX_SPAN

MAJOR_VALS = np.array([-1e3, 0.0, 1e3, 1e4, 1e5])
MAJOR_TICKS = _fwd(MAJOR_VALS)
MAJOR_LABELS = [r"$-10^{3}$", "0", r"$10^{3}$", r"$10^{4}$", r"$10^{5}$"]

MINOR_VALS = np.concatenate([
    np.arange(-900, 0, 100, dtype=float),
    np.arange(100, 1000, 100, dtype=float),
    np.arange(2e3, 1e4, 1e3, dtype=float),
    np.arange(2e4, 1e5, 1e4, dtype=float),
    np.array([2e5], dtype=float),
])
MINOR_TICKS = _fwd(MINOR_VALS)
MINOR_TICKS = MINOR_TICKS[(MINOR_TICKS >= AX_MIN) & (MINOR_TICKS <= AX_MAX)]

# Classic FlowJo pseudo-color density colormap
_DEFAULT_STOPS = [
    (0.00, "#2B3E88"),
    (0.18, "#3B579E"),
    (0.34, "#3B86B8"),
    (0.48, "#3DB484"),
    (0.62, "#65C348"),
    (0.75, "#B8DC30"),
    (0.85, "#F2DE24"),
    (0.93, "#ED7D20"),
    (1.00, "#D9231E"),
]


def _resolve_theme():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(cmap_env or pal_env or cust_env)
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        accent = mcolors.to_hex(cmap(0.25))
    elif pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#F39B7F"]
        cmap = mcolors.LinearSegmentedColormap.from_list("nma_theme_density", pal[:6])
        accent = pal[0]
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list("flowjo_pseudo", _DEFAULT_STOPS)
        accent = "#1A1A1A"
    return cmap, recolor, accent


def _gauss_2d(rng, n, mean, cov):
    return rng.multivariate_normal(mean, cov, size=int(round(n)))


def _build_panel_data(seed):
    rng = np.random.default_rng(seed)

    def _clip(pts):
        m = (
            (pts[:, 0] > AX_MIN + 0.08)
            & (pts[:, 0] < AX_MAX - 0.10)
            & (pts[:, 1] > AX_MIN + 0.08)
            & (pts[:, 1] < AX_MAX - 0.10)
        )
        return pts[m]

    # Panel 1: A1+ signal cluster (LL dense core, LR horizontal tail, UL narrow vertical lobe, UR sparse)
    p1 = np.vstack([
        _gauss_2d(rng, 5200, [0.16, 0.25], [[0.026, 0.003], [0.003, 0.088]]),   # LL tight core
        _gauss_2d(rng, 1450, [0.52, 0.28], [[0.16, 0.01], [0.01, 0.075]]),     # LL->LR bridge
        _gauss_2d(rng, 2000, [1.95, 0.30], [[0.48, 0.01], [0.01, 0.060]]),     # LR horizontal tail
        _gauss_2d(rng, 280, [2.75, 0.32], [[0.42, 0.02], [0.02, 0.085]]),      # LR diffuse tip
        _gauss_2d(rng, 1100, [0.28, 3.00], [[0.016, 0.007], [0.007, 0.28]]),   # UL narrow vertical streak
        _gauss_2d(rng, 240, [0.29, 1.95], [[0.024, 0.004], [0.004, 0.18]]),    # UL lower neck
        _gauss_2d(rng, 260, [1.85, 2.35], [[0.82, 0.10], [0.10, 0.68]]),       # UR sparse scatter
    ])

    # Panel 2: A2+ signal cluster (rich 4-quadrant distribution with two high-density left cores + UR/LR lobes)
    p2 = np.vstack([
        _gauss_2d(rng, 6800, [0.18, 0.24], [[0.026, 0.002], [0.002, 0.082]]),  # LL intense core
        _gauss_2d(rng, 1300, [0.55, 0.28], [[0.15, 0.00], [0.00, 0.075]]),     # LL->LR neck
        _gauss_2d(rng, 2200, [2.10, 0.28], [[0.40, 0.01], [0.01, 0.072]]),     # LR horizontal lobe
        _gauss_2d(rng, 2600, [2.76, 0.30], [[0.11, 0.005], [0.005, 0.056]]),   # LR green-cyan core
        _gauss_2d(rng, 11800, [0.26, 3.30], [[0.022, -0.004], [-0.004, 0.29]]),# UL dominant vertical core
        _gauss_2d(rng, 2400, [0.29, 2.35], [[0.040, 0.004], [0.004, 0.22]]),   # UL lower extension
        _gauss_2d(rng, 3200, [1.76, 2.95], [[0.44, -0.03], [-0.03, 0.30]]),    # UR left-middle cloud
        _gauss_2d(rng, 4900, [3.14, 2.74], [[0.13, 0.05], [0.05, 0.19]]),      # UR distinct green lobe
        _gauss_2d(rng, 1500, [2.78, 2.02], [[0.32, 0.04], [0.04, 0.30]]),      # UR lower-right bridge
        _gauss_2d(rng, 1200, [2.62, 3.42], [[0.44, 0.06], [0.06, 0.18]]),      # UR upper fringe
    ])

    # Panel 3: B1 steady cluster (90.2% LR compact horizontal oval + 8.5% LL pinch)
    p3 = np.vstack([
        _gauss_2d(rng, 1050, [2.76, 0.32], [[0.20, 0.01], [0.01, 0.048]]),     # LR main core
        _gauss_2d(rng, 240, [2.05, 0.30], [[0.34, 0.00], [0.00, 0.060]]),      # LR left tail
        _gauss_2d(rng, 145, [0.22, 0.28], [[0.020, 0.002], [0.002, 0.052]]),   # LL tight pinch
        _gauss_2d(rng, 26, [0.35, 2.85], [[0.07, 0.00], [0.00, 0.50]]),        # UL sparse
        _gauss_2d(rng, 30, [2.45, 2.15], [[0.50, 0.02], [0.02, 0.48]]),        # UR sparse
    ])

    # Panel 4: C2 cooperative cluster (delicate sparse vertical tilted arc across LR/UR)
    p4 = np.vstack([
        _gauss_2d(rng, 290, [2.78, 0.68], [[0.18, 0.09], [0.09, 0.20]]),       # LR core
        _gauss_2d(rng, 230, [3.08, 1.95], [[0.19, 0.05], [0.05, 0.52]]),       # UR upright band
        _gauss_2d(rng, 70, [2.10, 2.45], [[0.44, 0.05], [0.05, 0.50]]),        # UR diffuse left
        _gauss_2d(rng, 32, [0.42, 0.34], [[0.12, 0.01], [0.01, 0.048]]),       # LL tail
        _gauss_2d(rng, 30, [0.46, 2.35], [[0.12, 0.01], [0.01, 0.38]]),        # UL sparse
    ])

    # Panel 5: D1^low D2+ core cluster (96.7% intense narrow vertical cigar in UL)
    p5 = np.vstack([
        _gauss_2d(rng, 13800, [0.32, 3.24], [[0.023, 0.004], [0.004, 0.33]]),  # UL intense core
        _gauss_2d(rng, 3100, [0.30, 2.10], [[0.022, 0.002], [0.002, 0.20]]),   # UL lower stem
        _gauss_2d(rng, 280, [0.28, 1.25], [[0.024, 0.001], [0.001, 0.10]]),    # LL pointed tip
        _gauss_2d(rng, 680, [2.25, 2.55], [[0.88, -0.05], [-0.05, 0.80]]),     # UR sparse haze
        _gauss_2d(rng, 160, [2.15, 0.85], [[0.76, 0.02], [0.02, 0.15]]),       # LR sparse haze
    ])

    # Panel 6: D1^hi D2- core cluster (delicate horizontal LR band + diffuse UR upward cloud)
    p6 = np.vstack([
        _gauss_2d(rng, 920, [2.32, 0.32], [[0.36, 0.01], [0.01, 0.058]]),      # LR warm horizontal core
        _gauss_2d(rng, 300, [1.35, 0.30], [[0.20, 0.00], [0.00, 0.058]]),      # LR->LL transition
        _gauss_2d(rng, 230, [0.46, 0.30], [[0.13, 0.00], [0.00, 0.055]]),      # LL band
        _gauss_2d(rng, 340, [2.35, 1.85], [[0.82, 0.05], [0.05, 0.54]]),       # UR sparse cloud
        _gauss_2d(rng, 68, [0.42, 2.05], [[0.11, 0.00], [0.00, 0.48]]),        # UL sparse dots
    ])

    return [
        {
            "title": r"A1$^{+}$ 信号簇",
            "pts": _clip(p1),
            "pct": ("1.8%", "0.3%", "15.5%", "6.4%"),
            "size": 1.15,
            "gamma": 0.64,
            "sigma": 1.40,
        },
        {
            "title": r"A2$^{+}$ 信号簇",
            "pts": _clip(p2),
            "pct": ("38.9%", "23.1%", "26.9%", "11.1%"),
            "size": 1.15,
            "gamma": 0.68,
            "sigma": 1.45,
        },
        {
            "title": "B1 稳态簇",
            "pts": _clip(p3),
            "pct": ("0.6%", "0.8%", "8.5%", "90.2%"),
            "size": 1.25,
            "gamma": 0.58,
            "sigma": 1.35,
        },
        {
            "title": "C2 协同信号簇",
            "pts": _clip(p4),
            "pct": ("3.4%", "40.8%", "3.5%", "52.3%"),
            "size": 1.45,
            "gamma": 0.62,
            "sigma": 1.25,
        },
        {
            "title": r"D1$^{\mathrm{low}}$ D2$^{+}$ 核心簇",
            "pts": _clip(p5),
            "pct": ("96.7%", "1.7%", "1.2%", "0.5%"),
            "size": 1.10,
            "gamma": 0.70,
            "sigma": 1.45,
        },
        {
            "title": r"D1$^{\mathrm{hi}}$ D2$^{-}$ 核心簇",
            "pts": _clip(p6),
            "pct": ("2.7%", "14.2%", "15.5%", "67.6%"),
            "size": 1.25,
            "gamma": 0.60,
            "sigma": 1.35,
        },
    ]


def _density_colors(pts, bins=110, sigma=1.45, gamma=0.65):
    x, y = pts[:, 0], pts[:, 1]
    H, xedges, yedges = np.histogram2d(
        x, y, bins=bins, range=[[AX_MIN, AX_MAX], [AX_MIN, AX_MAX]]
    )
    Hs = gaussian_filter(H, sigma=sigma)
    ix = np.clip(np.searchsorted(xedges, x, side="right") - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, y, side="right") - 1, 0, bins - 1)
    z = Hs[ix, iy]
    zmax = float(z.max()) if z.size else 1.0
    if zmax <= 0:
        zmax = 1.0
    zn = np.power(np.clip(z / zmax, 0.0, 1.0), gamma)
    order = np.argsort(zn, kind="mergesort")
    return x[order], y[order], zn[order]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    cmap, recolor, accent = _resolve_theme()

    # Exact reference aspect ratio: 1071 x 772 -> 1.3873
    fig = plt.figure(figsize=(10.71, 7.72), facecolor="#FFFFFF")

    # Normalized panel geometry measured directly from reference image
    col_x0 = [163 / 1071, 474 / 1071, 786 / 1071]
    pw = 239 / 1071
    row_y0 = [1.0 - 346 / 772, 1.0 - 656 / 772]
    ph = 226 / 772

    panels = _build_panel_data(seed=20261226)
    line_col = accent if recolor else "#111111"
    spine_col = "#222222" if not recolor else accent

    for idx, spec in enumerate(panels):
        r, c = divmod(idx, 3)
        ax = fig.add_axes([col_x0[c], row_y0[r], pw, ph])
        ax.set_facecolor("#FFFFFF")

        xs, ys, zn = _density_colors(
            spec["pts"], bins=115, sigma=spec["sigma"], gamma=spec["gamma"]
        )
        ax.scatter(
            xs,
            ys,
            c=zn,
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=spec["size"],
            marker="o",
            linewidths=0.0,
            rasterized=True,
            zorder=2,
        )

        # Quadrant gate lines
        ax.axvline(X_GATE, color=line_col, linewidth=1.15, zorder=3)
        ax.axhline(Y_GATE, color=line_col, linewidth=1.15, zorder=3)

        # Exact limits & ticks
        ax.set_xlim(AX_MIN, AX_MAX)
        ax.set_ylim(AX_MIN, AX_MAX)
        ax.set_xticks(MAJOR_TICKS)
        ax.set_xticklabels(MAJOR_LABELS, fontsize=11.0, color="#1A1A1A")
        ax.set_xticks(MINOR_TICKS, minor=True)
        ax.set_yticks(MAJOR_TICKS)
        ax.set_yticklabels(MAJOR_LABELS, fontsize=11.0, color="#1A1A1A")
        ax.set_yticks(MINOR_TICKS, minor=True)

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.5,
            width=0.95,
            color="#1A1A1A",
            pad=3.5,
        )
        ax.tick_params(
            axis="both",
            which="minor",
            direction="out",
            length=2.4,
            width=0.70,
            color="#1A1A1A",
        )

        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.95)
            sp.set_color(spine_col)

        # Panel subtitle
        ax.set_title(
            spec["title"],
            fontsize=12.5,
            color="#1A1A1A",
            pad=8.5,
            fontweight="normal",
        )

        # Quadrant percentages (UL, UR, LL, LR)
        q_ul, q_ur, q_ll, q_lr = spec["pct"]
        txt_kw = dict(transform=ax.transAxes, fontsize=11.5, color="#1A1A1A", zorder=4)
        ax.text(0.032, 0.960, q_ul, ha="left", va="top", **txt_kw)
        ax.text(0.968, 0.960, q_ur, ha="right", va="top", **txt_kw)
        ax.text(0.032, 0.028, q_ll, ha="left", va="bottom", **txt_kw)
        ax.text(0.968, 0.028, q_lr, ha="right", va="bottom", **txt_kw)

    # Top panel label 'a' and centered main title
    fig.text(
        0.045,
        0.923,
        "a",
        fontsize=19.5,
        fontweight="bold",
        color="#1A1A1A",
        ha="left",
        va="center",
    )
    center_x = (col_x0[0] + col_x0[2] + pw) / 2.0
    fig.text(
        center_x,
        0.919,
        "标准基准采样集",
        fontsize=13.5,
        color="#1A1A1A",
        ha="center",
        va="center",
    )

    # Outer Y-axis label + upward arrow
    arrow_x = 87 / 1071
    fig.text(
        arrow_x,
        0.228,
        "通道 B–647 强度",
        rotation=90,
        fontsize=12.5,
        color="#1A1A1A",
        ha="center",
        va="center",
    )
    y_arrow = FancyArrowPatch(
        (arrow_x, 0.338),
        (arrow_x, row_y0[0] + ph + 0.004),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=8.5,head_width=4.2",
        linewidth=1.35,
        color="#2A2A2A" if not recolor else accent,
        mutation_scale=1.0,
        shrinkA=0,
        shrinkB=0,
    )
    fig.add_artist(y_arrow)

    # Outer X-axis label + rightward arrow
    arrow_y = 1.0 - 718 / 772
    fig.text(
        col_x0[0],
        arrow_y,
        "通道 A–488 强度",
        fontsize=12.5,
        color="#1A1A1A",
        ha="left",
        va="center",
    )
    x_arrow = FancyArrowPatch(
        (0.292, arrow_y),
        (col_x0[2] + pw + 0.003, arrow_y),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=8.5,head_width=4.2",
        linewidth=1.35,
        color="#2A2A2A" if not recolor else accent,
        mutation_scale=1.0,
        shrinkA=0,
        shrinkB=0,
    )
    fig.add_artist(x_arrow)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Preserve exact full canvas ratio matching reference image whitespace
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
