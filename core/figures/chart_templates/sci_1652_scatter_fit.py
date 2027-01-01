import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2]
        if len(pal) == 2:
            return pal[0], pal[1], pal[0]
        if len(pal) == 1:
            return pal[0], "#D95F02", "#1B9E77"
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.28), cmap(0.72), cmap(0.90)
    # Exact reference palette (default mode)
    return "#929292", "#E680A2", "#52BEB5"


def _build_synthetic_data():
    """Generate deterministic synthetic log-log cloud + highlight groups."""
    rng = np.random.default_rng(202609)

    # 1. Main correlated diagonal cloud (modeled on count-ratio dispersion)
    n_main = 12800
    u_core = rng.normal(loc=-4.85, scale=0.92, size=n_main)
    # Add extra density across the mid-lower region (-6.2 to -3.6)
    u_mid = rng.uniform(-6.35, -3.15, size=4200)
    u_hi = rng.normal(loc=-3.45, scale=0.48, size=1400)
    lx_main = np.concatenate([u_core, u_mid, u_hi])
    keep = (lx_main >= -6.65) & (lx_main <= -2.18)
    lx_main = lx_main[keep]

    # Taper density smoothly near the upper-right tip (above -2.9)
    hi_prob = np.where(
        lx_main <= -3.05,
        1.0,
        np.clip(1.0 - (lx_main + 3.05) / 0.92, 0.04, 1.0) ** 1.7,
    )
    lx_main = lx_main[rng.random(lx_main.size) < hi_prob]

    # Dispersion narrows at higher relative abundance (shot-noise scaling)
    t = np.clip((lx_main + 6.4) / 4.2, 0.0, 1.0)
    sigma_y = 0.30 * (1.0 - t) + 0.16 * t
    bias_y = 0.04 * (1.0 - t) - 0.03 * t
    ly_main = lx_main + bias_y + rng.normal(0.0, sigma_y, size=lx_main.size)

    # Trim extreme vertical tails gently so upper/lower silhouettes stay crisp
    max_up = lx_main + 0.88 - 0.30 * t
    min_dn = np.maximum(
        lx_main - 0.92 + 0.34 * t,
        -6.92 + 0.45 * np.maximum(0.0, -6.05 - lx_main),
    )
    # Slightly soften boundaries with small noise
    in_env = (ly_main <= max_up + rng.normal(0.0, 0.09, lx_main.size)) & (
        ly_main >= min_dn + rng.normal(0.0, 0.08, lx_main.size)
    )
    lx_main = lx_main[in_env]
    ly_main = ly_main[in_env]

    # 2. Lower-left horizontal floor wedge connecting (-7.6,-6.0) to (-5.6,-6.0)
    n_floor = 2400
    lx_fl = rng.uniform(-7.55, -5.70, size=n_floor)
    w_fl = np.clip((lx_fl + 7.55) / 1.85, 0.0, 1.0)
    lx_fl = lx_fl[rng.random(n_floor) < (0.10 + 0.90 * (w_fl ** 1.8))]
    wf = np.clip((lx_fl + 7.55) / 1.85, 0.0, 1.0)
    ly_fl = -6.00 + 0.12 * wf + rng.normal(0.0, 0.06 + 0.16 * wf, size=lx_fl.size)
    ramp = -6.08 - 0.12 * np.clip((lx_fl + 7.20) / 1.15, 0.0, 1.0)
    ly_fl = np.maximum(ly_fl, ramp + rng.normal(0.0, 0.03, size=lx_fl.size))

    # 3. Cusp lobe dipping toward (-6.0, -6.85)
    n_cusp = 1200
    lx_cp = rng.normal(-6.02, 0.27, size=n_cusp)
    ly_cp = rng.normal(-6.22, 0.27, size=n_cusp)
    v_floor = -6.82 + 1.16 * np.abs(lx_cp + 6.02)
    tri_mask = (
        (ly_cp >= -6.88)
        & (ly_cp <= -5.50)
        & (ly_cp >= v_floor + rng.normal(0.0, 0.04, size=n_cusp))
    )
    lx_cp = lx_cp[tri_mask]
    ly_cp = ly_cp[tri_mask]

    # 4. Sparse neutral outlier halo matching natural measurement tail (no artificial line)
    lx_out = np.array([
        -7.95, -7.88, -7.66, -7.64, -7.58, -7.45, -7.39, -7.25, -7.12,
        -7.01, -6.96, -6.88, -6.78, -6.12, -5.94, -5.92, -5.68, -5.58,
        -5.42, -5.36, -5.29, -5.20, -4.82, -4.64, -3.32, -2.98, -2.84,
        -2.72, -2.53, -2.41, -2.32, -2.25, -2.18, -7.75, -7.52, -7.28,
        -6.84, -3.95, -3.55, -2.89, -2.62, -2.38, -5.96, -5.82, -5.45,
        -4.96, -3.18, -2.69,
    ])
    ly_out = np.array([
        -5.74, -6.35, -5.28, -5.86, -5.65, -5.48, -5.95, -5.82, -5.61,
        -5.78, -5.46, -5.68, -5.39, -6.86, -6.92, -6.78, -6.48, -6.35,
        -6.68, -6.54, -6.26, -6.14, -6.18, -5.88, -3.75, -3.38, -3.26,
        -2.88, -3.32, -2.65, -2.42, -2.26, -2.15, -5.96, -6.01, -6.02,
        -5.12, -2.82, -2.64, -2.44, -2.36, -2.52, -4.72, -4.68, -4.18,
        -3.68, -2.54, -2.48,
    ])

    lx_gray = np.concatenate([lx_main, lx_fl, lx_cp, lx_out])
    ly_gray = np.concatenate([ly_main, ly_fl, ly_cp, ly_out])

    # 5. Highlighted outlier cluster ("特征信号簇", upper-left & rising ridge)
    pink_coords = np.array([
        [-7.66, -4.23],
        [-7.61, -4.78],
        [-7.56, -4.43],
        [-7.55, -4.94],
        [-7.28, -4.56],
        [-6.89, -4.66],
        [-6.88, -4.13],
        [-6.79, -4.10],
        [-6.73, -4.78],
        [-6.65, -3.86],
        [-6.59, -4.44],
        [-6.56, -4.06],
        [-5.87, -3.80],
        [-5.31, -3.17],
        [-5.20, -2.94],
        [-5.02, -2.67],
        [-4.90, -2.64],
        [-4.80, -2.34],
        [-4.65, -2.50],
        [-4.54, -2.43],
        [-4.48, -2.39],
        [-4.35, -2.30],
        [-4.20, -2.12],
        [-4.16, -2.04],
        [-4.11, -1.96],
        [-3.94, -1.72],
    ])

    # 6. Highlighted reference anchor point ("基准锚点")
    teal_coord = np.array([-0.50, -1.26])

    return (
        10.0 ** lx_gray,
        10.0 ** ly_gray,
        10.0 ** pink_coords[:, 0],
        10.0 ** pink_coords[:, 1],
        10.0 ** teal_coord[0],
        10.0 ** teal_coord[1],
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_gray, c_pink, c_teal = _resolve_colors()
    xg, yg, xp, yp, xt, yt = _build_synthetic_data()

    fig = plt.figure(figsize=(5.50, 5.38), facecolor="#FFFFFF")
    ax = fig.add_axes([0.235, 0.214, 0.669, 0.684])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal", adjustable="box")

    # Background high-density gray cloud
    ax.scatter(
        xg,
        yg,
        s=6.5,
        c=c_gray,
        edgecolors="none",
        alpha=0.92,
        linewidths=0.0,
        zorder=2,
        rasterized=False,
    )

    # Diagonal y = x dashed reference line
    diag = np.array([1e-8, 1.0])
    ax.plot(
        diag,
        diag,
        color="#1C1C1C",
        linestyle=(0, (8.0, 4.8)),
        linewidth=1.05,
        zorder=3,
    )

    # Highlighted cluster
    ax.scatter(
        xp,
        yp,
        s=12.0,
        c=c_pink,
        edgecolors="none",
        linewidths=0.0,
        zorder=4,
    )

    # Highlighted single anchor node
    ax.scatter(
        [xt],
        [yt],
        s=13.5,
        c=c_teal,
        edgecolors="none",
        linewidths=0.0,
        zorder=5,
    )

    # Log-log scales and exact 10^-8 .. 10^0 bounds
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e-8, 1.0)
    ax.set_ylim(1e-8, 1.0)

    major_locs = [10.0 ** k for k in range(-8, 1)]
    ax.xaxis.set_major_locator(mticker.FixedLocator(major_locs))
    ax.yaxis.set_major_locator(mticker.FixedLocator(major_locs))
    ax.xaxis.set_major_formatter(mticker.LogFormatterMathtext(base=10))
    ax.yaxis.set_major_formatter(mticker.LogFormatterMathtext(base=10))
    ax.xaxis.set_minor_locator(
        mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 1.0, numticks=100)
    )
    ax.yaxis.set_minor_locator(
        mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 1.0, numticks=100)
    )
    ax.xaxis.set_minor_formatter(mticker.NullFormatter())
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())

    # Outward ticks on bottom & left only, clean thin black frame on all 4 sides
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=6.0,
        width=0.95,
        color="#1A1A1A",
        labelcolor="#111111",
        labelsize=10.8,
        pad=5.0,
        top=False,
        right=False,
    )
    ax.tick_params(
        axis="both",
        which="minor",
        direction="out",
        length=3.8,
        width=0.8,
        color="#1A1A1A",
        top=False,
        right=False,
    )
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.95)
        spine.set_color("#1A1A1A")

    # Desensitized Chinese axis labels
    ax.set_xlabel("外相组分相对丰度", fontsize=12.0, color="#111111", labelpad=9.0)
    ax.set_ylabel("内部组分相对丰度", fontsize=12.0, color="#111111", labelpad=8.5)

    # Panel label 'c' aligned top-left outside frame (Nature style)
    ax.text(
        -0.238,
        1.012,
        "c",
        transform=ax.transAxes,
        fontsize=17.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    # In-plot direct annotations (zero overlap with points, diagonal, or spines)
    ax.text(
        10.0 ** (-7.62),
        10.0 ** (-2.12),
        "特征信号簇",
        fontsize=12.2,
        color=c_pink,
        ha="left",
        va="center",
        zorder=6,
    )
    ax.text(
        10.0 ** (-0.12),
        10.0 ** (-1.68),
        "基准锚点",
        fontsize=11.6,
        color=c_teal,
        ha="right",
        va="top",
        zorder=6,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
