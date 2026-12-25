import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_recolor", pal)
        return plt.get_cmap("viridis")

    # Original diverging blue-neutral-red colormap sampled from the reference colorbar
    stops = [
        (0.000, "#43539E"),
        (0.125, "#6682C1"),
        (0.250, "#94AFDC"),
        (0.375, "#BACDEB"),
        (0.500, "#DCDCDC"),
        (0.625, "#F4C4AD"),
        (0.750, "#F49B7D"),
        (0.875, "#E1644E"),
        (1.000, "#BB182B"),
    ]
    return LinearSegmentedColormap.from_list("auroc_ref", stops)


def _ribbon_patch(x0, y0_top, y0_bot, x1, y1_top, y1_bot, color, zorder=2, alpha=1.0, bend=0.50):
    dx = (x1 - x0) * bend
    verts = [
        (x0, y0_top),
        (x0 + dx, y0_top),
        (x1 - dx, y1_top),
        (x1, y1_top),
        (x1, y1_bot),
        (x1 - dx, y1_bot),
        (x0 + dx, y0_bot),
        (x0, y0_bot),
        (x0, y0_top),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    return PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none", alpha=alpha, zorder=zorder)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()
    norm = Normalize(vmin=0.70, vmax=1.00)
    recolor_active = bool(
        os.environ.get("NMA_FIG_CMAP", "").strip()
        or os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    def get_link_color(auroc_val, ref_hex):
        if recolor_active:
            return cmap(norm(auroc_val))
        return ref_hex

    # Canvas geometry matched 1:1 to reference 1792 x 1024 (aspect ratio = 1.75)
    W, H = 1792.0, 1024.0
    fig = plt.figure(figsize=(10.5, 6.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)  # Top-down coordinates matching layout reference
    ax.axis("off")

    bar_w = 5.5
    x1, x2, x3 = 282.0, 557.0, 1295.0

    # Stage node bars: (y0, y1)
    col1_bars = [
        (275.0, 293.0),  # 1A
        (332.0, 366.0),  # 1B
        (405.0, 423.0),  # 1C
    ]
    col2_bars = [
        (275.0, 343.0),  # 2A
        (424.0, 497.0),  # 2B
        (572.0, 624.0),  # 2C
        (708.0, 725.0),  # 2D
    ]
    col3_bars = [
        (275.0, 293.0),  # 3-1
        (332.0, 350.0),  # 3-2
        (389.0, 423.0),  # 3-3
        (461.0, 496.0),  # 3-4
        (534.0, 552.0),  # 3-5
        (591.0, 625.0),  # 3-6
        (664.0, 682.0),  # 3-7
        (720.0, 738.0),  # 3-8
        (777.0, 795.0),  # 3-9
    ]

    # Flows from Stage 16 -> Stage 25: (y0_top, y0_bot, y1_top, y1_bot, auroc, ref_hex)
    links_12 = [
        (275.0, 293.0, 275.0, 293.0, 0.952, "#DA5848"),
        (332.0, 349.0, 424.0, 441.5, 0.718, "#4C63AF"),
        (349.0, 366.0, 572.0, 589.5, 0.795, "#8EA9D8"),
        (405.0, 423.0, 708.0, 725.0, 0.893, "#FCBC98"),
    ]

    # Flows from Stage 25 -> Stage 50 (ordered so crossing 2B-1 sits cleanly over 2A-4)
    links_23 = [
        # From 2A (275..343)
        (275.0, 292.0, 275.0, 293.0, 0.708, "#455BA6"),
        (292.0, 309.0, 332.0, 350.0, 0.925, "#ED7F64"),
        (309.0, 326.0, 389.0, 406.0, 0.930, "#E8795D"),
        (326.0, 343.0, 461.0, 478.5, 0.815, "#A0B9E1"),
        # From 2B (424..497)
        (424.0, 442.0, 406.0, 423.0, 0.740, "#5C75B8"),
        (442.0, 460.0, 478.5, 496.0, 0.762, "#718BC6"),
        (460.0, 478.0, 534.0, 552.0, 0.994, "#BC1E2D"),
        (478.0, 497.0, 591.0, 608.0, 0.740, "#5E73B6"),
        # From 2C (572..624)
        (572.0, 589.3, 608.0, 625.0, 0.865, "#EBD4CC"),
        (589.3, 606.6, 664.0, 682.0, 0.898, "#F7B69A"),
        (606.6, 624.0, 720.0, 738.0, 0.732, "#576EB2"),
        # From 2D (708..725)
        (708.0, 725.0, 777.0, 795.0, 0.922, "#EF8367"),
    ]

    for i, (y0t, y0b, y1t, y1b, val, ref_hex) in enumerate(links_12):
        p = _ribbon_patch(x1 + bar_w * 0.45, y0t, y0b, x2 - bar_w * 0.45, y1t, y1b,
                          get_link_color(val, ref_hex), zorder=2 + i * 0.01, bend=0.48)
        ax.add_patch(p)

    for i, (y0t, y0b, y1t, y1b, val, ref_hex) in enumerate(links_23):
        p = _ribbon_patch(x2 + bar_w * 0.45, y0t, y0b, x3 - bar_w * 0.45, y1t, y1b,
                          get_link_color(val, ref_hex), zorder=2 + i * 0.01, bend=0.47)
        ax.add_patch(p)

    # Vertical node anchor bars
    for xb, bars in [(x1, col1_bars), (x2, col2_bars), (x3, col3_bars)]:
        for y0, y1 in bars:
            ax.add_patch(Rectangle((xb - bar_w / 2.0, y0), bar_w, y1 - y0,
                                   facecolor="#0A0A0A", edgecolor="none", zorder=5))

    # Panel identifier
    ax.text(112, 118, "N", fontsize=25, fontweight="bold", color="#0A0A0A", ha="center", va="center")

    # Top group headings
    ax.text(1055, 106, "诱导体系\n目标模块", fontsize=17.5, fontweight="bold", color="#0A0A0A",
            ha="center", va="center", linespacing=1.42)
    ax.text(1515, 88, "基准参考模块", fontsize=17.5, fontweight="bold", color="#0A0A0A",
            ha="center", va="center")
    ax.text(1515, 134, "（参考数据集，2023）", fontsize=14.8, fontstyle="italic", color="#1A1A1A",
            ha="center", va="center")

    # Underlined stage column titles
    stage_titles = [
        (x1, 222, "阶段 16"),
        (x2, 222, "阶段 25"),
        (x3, 222, "阶段 50"),
    ]
    for sx, sy, label in stage_titles:
        ax.text(sx, sy, label, fontsize=16.5, fontweight="normal", color="#0A0A0A",
                ha="center", va="center")
        half_w = 46.0
        ax.plot([sx - half_w, sx + half_w], [sy + 21.0, sy + 21.0], color="#0A0A0A", lw=1.4, zorder=6)

    # Stage 16 labels (right-aligned to bar)
    col1_labels = [
        (284.0, "特征 A1+"),
        (349.0, "特征 B1+"),
        (414.0, "特征 C1+"),
    ]
    for ly, txt in col1_labels:
        ax.text(x1 - 12.0, ly, txt, fontsize=15.5, color="#0A0A0A", ha="right", va="center", zorder=6)

    # Stage 25 labels (placed cleanly below each bar, matching reference)
    ax.text(x2 + 12.0, 368.0, "特征 A1+", fontsize=15.5, color="#0A0A0A", ha="center", va="center", zorder=7)
    ax.text(
        x2 + 95.0, 521.0, "特征 D1+/D2+", fontsize=15.5, color="#0A0A0A", ha="center", va="center",
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=3.2), zorder=7,
    )
    ax.text(x2 + 10.0, 649.0, "特征 B1+", fontsize=15.5, color="#0A0A0A", ha="center", va="center", zorder=7)
    ax.text(x2 + 10.0, 750.0, "特征 C1+", fontsize=15.5, color="#0A0A0A", ha="center", va="center", zorder=7)

    # Stage 50 labels (left-aligned to bar)
    col3_labels = [
        (284.0, "未归类"),
        (341.0, "特征 A1+/E1+"),
        (406.0, "特征 E2+/E3+"),
        (478.5, "特征 E3+/E4+"),
        (543.0, "特征 D1+/D2+"),
        (608.0, "特征 E5+/B1+"),
        (673.0, "特征 E6+/E7+"),
        (729.0, "特征 E8+/B1+"),
        (786.0, "特征 C1+/D1+/E9+"),
    ]
    for ly, txt in col3_labels:
        ax.text(x3 + 12.0, ly, txt, fontsize=15.5, color="#0A0A0A", ha="left", va="center", zorder=6)

    # Vertical AUROC colorbar at bottom-left
    cb_x0, cb_x1 = 184.0, 214.0
    cb_y0, cb_y1 = 711.0, 940.0
    grad = np.linspace(1.0, 0.0, 256).reshape(-1, 1)
    ax.imshow(
        grad,
        extent=[cb_x0, cb_x1, cb_y1, cb_y0],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=4,
    )
    ax.add_patch(Rectangle((cb_x0, cb_y0), cb_x1 - cb_x0, cb_y1 - cb_y0,
                           facecolor="none", edgecolor="#1A1A1A", linewidth=0.9, zorder=5))
    ax.text((cb_x0 + cb_x1) / 2.0 + 12.0, cb_y0 - 46.0, "AUROC", fontsize=17.0,
            color="#0A0A0A", ha="center", va="center")

    cb_ticks = [
        (cb_y0, "1.00"),
        ((cb_y0 + cb_y1) / 2.0, "0.85"),
        (cb_y1, "0.70"),
    ]
    for ty, tlabel in cb_ticks:
        ax.plot([cb_x1, cb_x1 + 5.0], [ty, ty], color="#1A1A1A", lw=0.9, zorder=6)
        ax.text(cb_x1 + 9.0, ty, tlabel, fontsize=11.0, color="#0A0A0A", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
