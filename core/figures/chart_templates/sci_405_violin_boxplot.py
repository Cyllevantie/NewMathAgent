import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(hex_color, amount=0.80):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(rgb + (1.0 - rgb) * amount)


def _resolve_colors():
    default_violins = [
        "#F2756D",
        "#E08826",
        "#C29A2D",
        "#97A83B",
        "#52B348",
        "#2CB356",
        "#28B791",
        "#19AEC0",
        "#0FA7E0",
        "#4193CF",
        "#7C83BF",
        "#9579B5",
    ]
    default_zones = ["#E2E2E2", "#FFFFFF", "#FBD2D3", "#D1E3F1"]
    default_hdr_colors = ["#000000", "#000000", "#E23438", "#3C3F98"]
    default_ref_line = "#E6EC1C"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        base = list(get_palette("auto"))
        if len(base) < 2:
            base = default_violins
        cmap_from_pal = mcolors.LinearSegmentedColormap.from_list("nma_pal", base, N=256)
        violins = [mcolors.to_hex(cmap_from_pal(t)) for t in np.linspace(0.0, 1.0, 12)]
        zones = [
            _lighten(base[3 % len(base)], 0.88),
            "#FFFFFF",
            _lighten(base[0], 0.78),
            _lighten(base[1 % len(base)], 0.78),
        ]
        hdr_colors = ["#000000", "#000000", base[0], base[1 % len(base)]]
        ref_line = base[2 % len(base)]
        return violins, zones, hdr_colors, ref_line

    if env_cmap:
        cm = plt.get_cmap(env_cmap)
        violins = [mcolors.to_hex(cm(t)) for t in np.linspace(0.08, 0.92, 12)]
        zones = [
            _lighten(mcolors.to_hex(cm(0.15)), 0.88),
            "#FFFFFF",
            _lighten(mcolors.to_hex(cm(0.45)), 0.80),
            _lighten(mcolors.to_hex(cm(0.82)), 0.80),
        ]
        hdr_colors = [
            "#000000",
            "#000000",
            mcolors.to_hex(cm(0.35)),
            mcolors.to_hex(cm(0.75)),
        ]
        ref_line = mcolors.to_hex(cm(0.95))
        return violins, zones, hdr_colors, ref_line

    return default_violins, default_zones, default_hdr_colors, default_ref_line


def _make_group_data(rng, spec):
    """Synthesize distribution closely matching reference violin/box/scatter profile."""
    n = spec["n"]
    parts = []
    for weight, loc, scale in spec["comps"]:
        k = max(1, int(round(n * weight)))
        parts.append(rng.normal(loc, scale, size=k))
    vals = np.concatenate(parts)
    if len(vals) > n:
        vals = rng.choice(vals, size=n, replace=False)
    elif len(vals) < n:
        extra = rng.normal(spec["comps"][0][1], spec["comps"][0][2], size=n - len(vals))
        vals = np.concatenate([vals, extra])
    lo, hi = spec["clip"]
    vals = np.clip(vals, lo, hi)
    # Anchor exact extrema to match reference violin tips
    vals[0] = lo
    vals[-1] = hi
    return vals


def main():
    rng = np.random.default_rng(42)

    labels = [
        "基准",
        "过渡1",
        "过渡2",
        "汇聚早",
        "汇聚中",
        "汇聚后",
        "汇聚亚",
        "发散A",
        "发散前",
        "发散B",
        "发散C",
        "发散D",
    ]

    # Carefully tuned mixture parameters matching reference medians, IQRs, tails, and dot densities
    specs = [
        # 0: ISC
        {"n": 620, "clip": (-0.68, 0.82), "comps": [(0.74, -0.08, 0.22), (0.16, 0.14, 0.25), (0.10, -0.34, 0.16)]},
        # 1: TA
        {"n": 340, "clip": (-0.70, 0.89), "comps": [(0.76, 0.04, 0.22), (0.14, 0.34, 0.24), (0.10, -0.34, 0.17)]},
        # 2: TA2 (subtle bimodal bulge near 0.7)
        {"n": 145, "clip": (-0.53, 0.95), "comps": [(0.70, 0.18, 0.18), (0.20, 0.56, 0.18), (0.10, -0.18, 0.18)]},
        # 3: EarlyAE (very dense, tall upper tail)
        {"n": 800, "clip": (-0.61, 1.35), "comps": [(0.68, 0.11, 0.24), (0.22, 0.44, 0.28), (0.10, -0.26, 0.15)]},
        # 4: IntermAE (very dense, slightly higher median)
        {"n": 800, "clip": (-0.55, 1.25), "comps": [(0.65, 0.18, 0.24), (0.25, 0.52, 0.26), (0.10, -0.20, 0.15)]},
        # 5: MatureAE (very dense, compact top)
        {"n": 840, "clip": (-0.60, 0.80), "comps": [(0.74, 0.02, 0.22), (0.16, 0.32, 0.19), (0.10, -0.30, 0.13)]},
        # 6: AE2
        {"n": 460, "clip": (-0.76, 1.12), "comps": [(0.72, -0.02, 0.26), (0.18, 0.36, 0.27), (0.10, -0.40, 0.16)]},
        # 7: Paneth (low, sparse)
        {"n": 88, "clip": (-1.16, 0.05), "comps": [(0.75, -0.48, 0.22), (0.15, -0.78, 0.18), (0.10, -0.18, 0.12)]},
        # 8: Sec_prog
        {"n": 250, "clip": (-0.89, 0.73), "comps": [(0.72, -0.24, 0.25), (0.18, 0.18, 0.24), (0.10, -0.58, 0.14)]},
        # 9: Tuft (sparse)
        {"n": 95, "clip": (-0.74, 0.52), "comps": [(0.80, -0.28, 0.19), (0.12, 0.16, 0.18), (0.08, -0.54, 0.10)]},
        # 10: Goblet (medium-dense teardrop)
        {"n": 390, "clip": (-0.90, 0.85), "comps": [(0.76, -0.32, 0.23), (0.14, 0.14, 0.28), (0.10, -0.62, 0.14)]},
        # 11: EEC (sparse, flat-ish upper)
        {"n": 98, "clip": (-0.77, 0.30), "comps": [(0.78, -0.40, 0.19), (0.12, 0.02, 0.14), (0.10, -0.62, 0.10)]},
    ]

    datasets = [_make_group_data(rng, sp) for sp in specs]
    violin_colors, zone_colors, hdr_colors, ref_line_color = _resolve_colors()

    fig, ax = plt.subplots(figsize=(7.6, 7.6), facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    xlim = (-0.54, 11.54)
    ylim = (-1.28, 1.46)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # Four background zones
    zone_bounds = [
        (xlim[0], 0.50),
        (0.50, 2.50),
        (2.50, 6.50),
        (6.50, xlim[1]),
    ]
    for (x0, x1), zcol in zip(zone_bounds, zone_colors):
        ax.axvspan(x0, x1, color=zcol, lw=0, zorder=0)

    # Vertical separator lines between zones
    ax.axvline(0.50, color="#989898", lw=2.1, zorder=1)
    ax.axvline(2.50, color="#989898", lw=2.1, zorder=1)
    ax.axvline(6.50, color="#B2B2B2", lw=1.2, zorder=1)

    # Violins + jittered scatter + IQR box & median line
    max_half_width = 0.44
    box_half_width = 0.155
    jitter_half_width = 0.40

    for i, (vals, vcol) in enumerate(zip(datasets, violin_colors)):
        vmin, vmax = vals.min(), vals.max()
        ys = np.linspace(vmin, vmax, 220)
        kde = gaussian_kde(vals, bw_method=0.34 if len(vals) > 150 else 0.42)
        dens = kde(ys)
        if dens.max() > 0:
            dens = dens / dens.max() * max_half_width

        # Filled violin with charcoal outline
        ax.fill_betweenx(
            ys,
            i - dens,
            i + dens,
            facecolor=vcol,
            edgecolor="#2F2F2F",
            linewidth=1.45,
            zorder=2,
        )

        # Black jittered points (slightly spilling beyond narrow tails, matching Seurat/ggplot2)
        jx = rng.uniform(-jitter_half_width, jitter_half_width, size=len(vals))
        ax.scatter(
            i + jx,
            vals,
            s=9.2,
            color="#080808",
            alpha=0.95,
            edgecolors="none",
            rasterized=False,
            zorder=3,
        )

        # Inner IQR box (same fill color as violin, no whiskers) drawn ON TOP of scatter
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        rect = plt.Rectangle(
            (i - box_half_width, q1),
            2 * box_half_width,
            q3 - q1,
            facecolor=vcol,
            edgecolor="#323232",
            linewidth=1.85,
            zorder=4,
        )
        ax.add_patch(rect)
        ax.plot(
            [i - box_half_width, i + box_half_width],
            [med, med],
            color="#323232",
            linewidth=2.0,
            solid_capstyle="butt",
            zorder=4.1,
        )

    # Horizontal yellow dashed reference line across entire plot
    ax.axhline(
        -0.08,
        color=ref_line_color,
        linestyle=(0, (3.2, 2.2)),
        linewidth=2.8,
        zorder=5,
    )

    # Zone header labels above plot box
    zone_headers = [
        ("基准态", 0.0, hdr_colors[0]),
        ("过渡\n集群", 1.5, hdr_colors[1]),
        ("汇聚型\n分支", 4.5, hdr_colors[2]),
        ("发散型\n分支", 9.0, hdr_colors[3]),
    ]
    for text, xc, col in zone_headers:
        ax.text(
            xc,
            1.535,
            text,
            color=col,
            fontsize=13.5,
            ha="center",
            va="bottom",
            linespacing=1.18,
            clip_on=False,
            zorder=6,
        )

    # Significance asterisks inside zones 2, 3, and 4
    for xc in (1.5, 4.5, 9.0):
        ax.text(
            xc,
            1.28,
            "****",
            color="#000000",
            fontsize=14.0,
            ha="center",
            va="center",
            zorder=6,
        )

    # Axes styling: crisp left + thin bottom L-frame matching reference, clean y ticks, no x tick marks
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(0.95)

    ax.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax.set_yticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=12.5, color="#000000")
    ax.tick_params(axis="y", which="major", length=3.8, width=0.95, color="#1A1A1A", pad=5)

    ax.set_xticks(np.arange(12))
    ax.set_xticklabels(
        labels,
        fontsize=11.5,
        color="#000000",
        rotation=45,
        ha="right",
        rotation_mode="anchor",
    )
    ax.tick_params(axis="x", which="major", length=0, pad=6)

    ax.set_ylabel("综合模块评分", fontsize=13.5, color="#000000", labelpad=8)

    # Adjust axes margins to match reference framing and top-left lowercase bold panel label 'a'
    fig.subplots_adjust(left=0.145, right=0.975, top=0.805, bottom=0.145)

    fig.text(
        0.042,
        0.950,
        "a",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
