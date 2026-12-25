import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        c_red = pal[0]
        c_gray = pal[1 % len(pal)]
        c_yellow = pal[2 % len(pal)]
        return c_gray, c_yellow, c_red
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return cm(0.28), cm(0.68), cm(0.95)
    return "#6E6D6B", "#F7AD00", "#C81C15"


def build_synthetic_series(seed: int = 42):
    rng = np.random.default_rng(seed)
    years = np.arange(1, 2024, dtype=float)
    n = len(years)

    # Smooth multi-centennial climate background (relative to 1850-1900 baseline)
    bg = np.zeros(n)
    knots_x = np.array([
        1, 120, 246, 282, 360, 480, 535, 555, 620, 700, 820, 950,
        1061, 1140, 1250, 1345, 1415, 1465, 1550, 1605, 1645, 1685,
        1760, 1825, 1855, 1900, 1940, 1970, 1998, 2016, 2023,
    ])
    knots_y = np.array([
        -0.12, -0.05, 0.22, 0.18, -0.08, -0.02, -0.04, -0.45, -0.10, -0.02,
        -0.12, -0.02, 0.10, -0.06, -0.05, -0.18, 0.05, -0.35, -0.08, -0.32,
        -0.25, -0.22, -0.08, -0.38, -0.08, -0.10, 0.22, 0.28, 0.90, 1.32, 1.65,
    ])
    bg = np.interp(years, knots_x, knots_y)
    bg = gaussian_filter1d(bg, sigma=10.0)

    # Autocorrelated annual-to-decadal variability for the yellow reconstruction
    ar = np.zeros(n)
    for i in range(1, n):
        ar[i] = 0.52 * ar[i - 1] + rng.normal(0.0, 0.21)
    y_yellow = bg + ar

    # Slight baseline tuning so the yellow distribution peaks just left of 0 (-0.04 C)
    y_yellow += 0.035

    # Add moderate natural volcanic dips across 2000 years so KDE has realistic left tail
    volcanic_minor = [
        (135, -0.75, 1.8), (169, -0.82, 2.0), (266, -0.58, 1.8), (303, -0.50, 1.5),
        (430, -0.55, 1.5), (540, -1.05, 2.2), (574, -0.68, 1.6), (682, -0.65, 1.8),
        (753, -0.55, 1.6), (822, -0.62, 1.6), (900, -0.65, 1.6), (939, -0.55, 1.5),
        (1109, -0.78, 1.8), (1171, -0.58, 1.6), (1258, -0.65, 2.0), (1286, -0.55, 1.6),
        (1345, -0.82, 2.0), (1453, -0.78, 2.0), (1465, -0.65, 2.0), (1641, -0.78, 1.8),
        (1675, -0.85, 2.0), (1695, -0.65, 1.8), (1783, -0.52, 1.5), (1809, -0.72, 2.0),
        (1816, -0.88, 2.0), (1835, -0.58, 1.5),
    ]
    for yr, amp, width in volcanic_minor:
        y_yellow += amp * np.exp(-0.5 * ((years - yr) / width) ** 2)

    # Pin iconic named events to exact values matching Panel b dashed lines
    events_yellow = {
        246: 0.875,
        282: 0.725,
        536: -1.73,
        627: -1.47,
        1061: 0.725,
        1601: -1.37,
    }
    # Add narrow shoulder around 536 and 246 so peaks look sharp and organic
    y_yellow += -1.35 * np.exp(-0.5 * ((years - 536) / 1.4) ** 2)
    y_yellow += -1.05 * np.exp(-0.5 * ((years - 627) / 1.2) ** 2)
    y_yellow += -0.95 * np.exp(-0.5 * ((years - 1601) / 1.3) ** 2)
    y_yellow += 0.65 * np.exp(-0.5 * ((years - 246) / 2.2) ** 2)
    y_yellow += 0.45 * np.exp(-0.5 * ((years - 282) / 2.0) ** 2)
    y_yellow += 0.45 * np.exp(-0.5 * ((years - 1061) / 2.0) ** 2)
    for yr, val in events_yellow.items():
        y_yellow[int(yr) - 1] = val

    # Smooth the yellow end slightly into the late-20th century warming
    idx_1960 = 1959
    ramp = np.linspace(0.0, 1.0, n - idx_1960)
    y_yellow[idx_1960:] = (
        (1.0 - 0.55 * ramp) * y_yellow[idx_1960:]
        + 0.55 * ramp * np.interp(years[idx_1960:], [1960, 1980, 1998, 2010, 2016, 2023], [0.25, 0.58, 1.25, 1.20, 1.72, 1.95])
    )

    # Instrumental red curve (1850-2023)
    years_red = np.arange(1850, 2024, dtype=float)
    nr = len(years_red)
    r_knots_x = np.array([
        1850, 1865, 1880, 1895, 1910, 1925, 1940, 1955, 1965,
        1975, 1985, 1992, 1998, 2005, 2012, 2016, 2020, 2023,
    ])
    r_knots_y = np.array([
        0.24, 0.30, 0.25, 0.30, 0.26, 0.38, 0.46, 0.36, 0.32,
        0.48, 0.62, 0.72, 1.47, 1.22, 1.38, 1.93, 1.70, 2.07,
    ])
    r_base = np.interp(years_red, r_knots_x, r_knots_y)
    r_noise = np.zeros(nr)
    for i in range(1, nr):
        r_noise[i] = 0.22 * r_noise[i - 1] + rng.normal(0.0, 0.16)
    # Keep 1850-1960 centered tightly around 0.2-0.55 like the red KDE peak
    y_red = r_base + r_noise * np.where(years_red < 1975, 1.0, 0.75)
    y_red = np.clip(y_red, -0.12, 2.08)
    y_red[int(1998 - 1850)] = 1.47
    y_red[int(2016 - 1850)] = 1.93
    y_red[int(2023 - 1850)] = 2.07
    # Ensure slightly higher values matching red curve visual spikes in 1850-1910
    y_red[int(1862 - 1850)] = 0.56
    y_red[int(1878 - 1850)] = 0.82
    y_red[int(1893 - 1850)] = 0.02

    # Ensemble gray members (~20 realizations covering the dense band + extreme spikes)
    n_members = 20
    # Ensemble stops at 2019 (just before final red tip)
    n_ens = 2019
    ens = np.zeros((n_members, n_ens))
    spike_years = {
        135: -1.15, 169: -1.20, 246: 0.72, 266: -0.95, 536: -1.25, 545: -1.20,
        627: -1.85, 675: 0.90, 990: 0.75, 1109: -1.10, 1258: -0.75, 1345: -1.25,
        1453: -0.95, 1601: -0.95, 1641: -1.05, 1675: -1.35, 1816: -0.65,
    }
    for m in range(n_members):
        noise = np.zeros(n_ens)
        phi = rng.uniform(0.10, 0.35)
        sig = rng.uniform(0.28, 0.42)
        for i in range(1, n_ens):
            noise[i] = phi * noise[i - 1] + rng.normal(0.0, sig)
        member = y_yellow[:n_ens] + noise + rng.normal(0.0, 0.08)
        # Random sparse extreme spikes for natural jagged whiskers
        n_neg = rng.integers(8, 16)
        neg_idx = rng.integers(5, n_ens - 40, size=n_neg)
        member[neg_idx] -= rng.uniform(0.55, 1.15, size=n_neg)
        n_pos = rng.integers(5, 11)
        pos_idx = rng.integers(5, n_ens - 40, size=n_pos)
        member[pos_idx] += rng.uniform(0.45, 0.90, size=n_pos)
        # Apply iconic ensemble extreme whiskers to a few members
        if m < 4:
            for yr, sp in spike_years.items():
                if yr < n_ens:
                    jitter = rng.integers(-2, 3)
                    idx = np.clip(yr - 1 + jitter, 0, n_ens - 1)
                    member[idx] = y_yellow[idx] + sp * rng.uniform(0.75, 1.05)
        ens[m] = np.clip(member, -3.38, 1.85)

    # Specifically match iconic deep gray spikes visible in Panel a
    ens[0, 535] = -3.05
    ens[1, 626] = -3.35
    ens[2, 1344] = -2.48
    ens[3, 1600] = -2.35
    ens[4, 1640] = -2.38
    ens[5, 1674] = -2.68
    ens[6, 1108] = -2.20
    ens[7, 134] = -2.10
    ens[8, 168] = -2.20
    ens[9, 245] = 1.65

    # Match Panel a yellow curve continuing neatly underneath red after 1850
    y_yellow_ens = y_yellow.copy()
    # Keep yellow up to 2018 slightly below red in late 20th c so red stands out cleanly
    return years, y_yellow_ens, years_red, y_red, ens


def main():
    c_gray, c_yellow, c_red = resolve_colors()
    years, y_yellow, years_red, y_red, ens = build_synthetic_series(seed=42)

    fig = plt.figure(figsize=(10.5, 6.0), facecolor="#FFFFFF")
    # Precise gridspec matching reference ratio (panel a taller, panel b shorter)
    gs = fig.add_gridspec(2, 1, height_ratios=[1.64, 1.0], hspace=0.34, left=0.075, right=0.985, top=0.948, bottom=0.105)

    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # -------------------- Panel a --------------------
    n_ens = ens.shape[1]
    years_ens = years[:n_ens]
    for m in range(ens.shape[0]):
        ax_a.plot(years_ens, ens[m], color=c_gray, lw=0.72, alpha=0.88, solid_capstyle="round", zorder=1)

    ax_a.plot(years, y_yellow, color=c_yellow, lw=1.40, alpha=0.99, zorder=3)
    ax_a.plot(years_red, y_red, color=c_red, lw=1.40, alpha=0.99, zorder=4)

    # Open circle marker at 2023
    ax_a.plot(
        2023,
        y_red[-1],
        marker="o",
        markersize=5.6,
        markerfacecolor="#FFFFFF",
        markeredgecolor=c_red,
        markeredgewidth=1.4,
        zorder=6,
    )

    # Annotations in Panel a
    arrow_kw = dict(arrowstyle="->", color="#1A1A1A", lw=1.1, shrinkA=1, shrinkB=4, mutation_scale=10)
    ax_a.annotate(
        "246",
        xy=(246, y_yellow[245]),
        xytext=(218, 1.48),
        ha="center",
        va="center",
        fontsize=11.5,
        color="#111111",
        arrowprops=dict(arrowstyle="->", color="#1A1A1A", lw=1.05, shrinkA=2, shrinkB=3, mutation_scale=9.5),
        zorder=7,
    )
    ax_a.annotate(
        "536",
        xy=(536, y_yellow[535]),
        xytext=(440, -1.80),
        ha="center",
        va="center",
        fontsize=11.5,
        color="#111111",
        arrowprops=dict(arrowstyle="->", color="#1A1A1A", lw=1.05, shrinkA=3, shrinkB=4, mutation_scale=9.5),
        zorder=7,
    )
    ax_a.annotate(
        "2023",
        xy=(2018, 2.07),
        xytext=(1915, 2.07),
        ha="center",
        va="center",
        fontsize=11.5,
        color="#111111",
        arrowprops=arrow_kw,
        zorder=7,
    )

    ax_a.set_xlim(-18, 2048)
    ax_a.set_ylim(-3.48, 2.15)
    ax_a.set_xticks(np.arange(0, 2001, 200))
    ax_a.set_yticks([-3, -2, -1, 0, 1, 2])
    ax_a.set_xlabel("年份", fontsize=12.5, labelpad=4, color="#111111")
    ax_a.set_ylabel("温度异常 (°C)", fontsize=12.5, labelpad=6, color="#111111")

    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(1.1)
    ax_a.spines["bottom"].set_linewidth(1.1)
    ax_a.spines["left"].set_bounds(-3.48, 2.02)
    ax_a.spines["bottom"].set_bounds(-18, 2028)
    ax_a.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.1, labelsize=11.5, colors="#111111")

    # Panel label 'a'
    fig.text(0.012, 0.952, "a", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#000000")

    # -------------------- Panel b --------------------
    # Smooth KDE curves derived directly from Panel a series
    kde_y = gaussian_kde(y_yellow, bw_method=0.22)
    xg_y = np.linspace(-1.75, 2.05, 600)
    # Scale yellow KDE to frequency in years (peak ~325)
    dens_y = kde_y(xg_y)
    scale_y = 325.0 / dens_y.max()
    freq_y = dens_y * scale_y

    kde_r = gaussian_kde(y_red, bw_method=0.25)
    xg_r = np.linspace(-0.12, 2.08, 400)
    dens_r = kde_r(xg_r)
    scale_r = 56.0 / dens_r.max()
    freq_r = dens_r * scale_r

    ax_b.plot(xg_y, freq_y, color=c_yellow, lw=1.9, zorder=3)
    ax_b.plot(xg_r, freq_r, color=c_red, lw=1.9, zorder=4)

    # Vertical reference line for 1850-1900 baseline (x = 0)
    ax_b.plot([0.0, 0.0], [0, 368], linestyle=(0, (4.0, 2.8)), color="#111111", lw=1.1, zorder=2)
    ax_b.text(
        -0.052,
        166,
        "1850–1900",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.5,
        color="#111111",
        zorder=6,
    )

    # Vertical dashed event markers
    markers_b = [
        (-1.73, "536"),
        (-1.47, "627"),
        (-1.37, "1601"),
        (0.725, "282, 1061"),
        (0.875, "246"),
        (1.47, "1998"),
        (1.93, "2016"),
        (2.065, "2023"),
    ]
    for xv, label in markers_b:
        ax_b.plot([xv, xv], [0, 130], linestyle=(0, (4.0, 3.0)), color="#111111", lw=1.0, zorder=2)
        ax_b.text(
            xv,
            138,
            label,
            rotation=90,
            ha="center",
            va="bottom",
            fontsize=11.0,
            color="#111111",
            zorder=6,
        )

    ax_b.set_xlim(-2.04, 2.13)
    ax_b.set_ylim(0, 368)
    xticks_b = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    ax_b.set_xticks(xticks_b)
    ax_b.set_xticklabels(["−2.0", "−1.5", "−1.0", "−0.5", "0", "0.5", "1.0", "1.5", "2.0"])
    ax_b.set_yticks([0, 100, 200, 300])
    ax_b.set_xlabel("温度异常 (°C)", fontsize=12.5, labelpad=4, color="#111111")
    ax_b.set_ylabel("频次 (年)", fontsize=12.5, labelpad=6, color="#111111")

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(1.1)
    ax_b.spines["bottom"].set_linewidth(1.1)
    ax_b.spines["left"].set_bounds(0, 365)
    ax_b.spines["bottom"].set_bounds(-2.04, 2.12)
    ax_b.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.1, labelsize=11.5, colors="#111111")

    # Panel label 'b'
    fig.text(0.012, 0.398, "b", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
