import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    default_donut = [
        "#F28080",  # 核心态 (n=1)
        "#4A8AC9",  # 通道组 (n=10)
        "#79D2F2",  # 边缘态 (n=1)
        "#1E9641",  # 主控组 (n=6)
        "#99C93C",  # 稳态组 (n=6)
        "#FAD375",  # 高通组 (n=8)
        "#F9F27E",  # 过渡态 (n=3)
        "#747CBB",  # 基准组 (n=2)
        "#B589BE",  # 聚合组 (n=19)
        "#E990BC",  # 响应组 (n=7)
        "#85B59B",  # 耦合组 (n=7)
        "#FBE1C6",  # 缓冲组 (n=6)
    ]
    default_tiers = ["#ED1B24", "#283890", "#0BA14A"]
    default_special_blue = "#1C9ED6"

    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette:
        base = list(get_palette("auto"))
        if len(base) < 12:
            # Blend base colors to form 12 distinct themed hues while preserving strong shift
            rgb = np.array([matplotlib.colors.to_rgb(c) for c in base])
            donut_colors = []
            for i in range(12):
                pos = (i / 12.0) * len(rgb)
                i0 = int(np.floor(pos)) % len(rgb)
                i1 = (i0 + 1) % len(rgb)
                frac = pos - np.floor(pos)
                mix = rgb[i0] * (1.0 - frac) + rgb[i1] * frac
                donut_colors.append(matplotlib.colors.to_hex(np.clip(mix, 0, 1)))
        else:
            donut_colors = base[:12]
        tier_colors = [base[0], base[min(1, len(base) - 1)], base[min(2, len(base) - 1)]]
        special_blue = base[min(3, len(base) - 1)]
        return donut_colors, tier_colors, special_blue

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        donut_colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.94, 12)]
        tier_colors = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.50, 0.86)]
        special_blue = matplotlib.colors.to_hex(cmap(0.68))
        return donut_colors, tier_colors, special_blue

    return default_donut, default_tiers, default_special_blue


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    donut_colors, tier_colors, special_blue = resolve_colors()
    c_high, c_mid, c_low = tier_colors

    # 74 ranked samples across 3 magnitude tiers (desensitized alphanumeric unit codes)
    samples = [
        # High tier (>10000): 15 samples
        ("SYS-2286", 62800, "high", "black"),
        ("U8000S", 43200, "high", "black"),
        ("SYS-2030", 38400, "high", "high"),
        ("EX-02", 37000, "high", "black"),
        ("JR-C12", 29800, "high", "black"),
        ("VA-7681", 26400, "high", "black"),
        ("#4746", 25800, "high", "black"),
        ("CV-644", 19800, "high", "high"),
        ("TK-N01", 17400, "high", "high"),
        ("OV-08", 13900, "high", "black"),
        ("SYS-1703", 13600, "high", "high"),
        ("CA-03", 12900, "high", "black"),
        ("DL-8817", 12100, "high", "black"),
        ("SYS-0460", 11900, "high", "black"),
        ("DU-145", 11600, "high", "black"),
        # Medium tier (1000-10000): 31 samples
        ("HY-T30", 9600, "mid", "black"),
        ("VA-6427", 9000, "mid", "black"),
        ("OV-04", 8950, "mid", "black"),
        ("U87-MG", 8600, "mid", "black"),
        ("SU-86.86", 7600, "mid", "black"),
        ("OV-05", 7000, "mid", "black"),
        ("BT-549", 6600, "mid", "black"),
        ("MS-211H", 6200, "mid", "black"),
        ("AS-P01", 5400, "mid", "high"),
        ("HC-1650", 5350, "mid", "black"),
        ("SYS-0028", 5300, "mid", "black"),
        ("A-498", 5250, "mid", "black"),
        ("MD-M231", 5150, "mid", "black"),
        ("JR-C228", 5100, "mid", "black"),
        ("HP-F02", 5000, "mid", "black"),
        ("ME-S01", 4900, "mid", "black"),
        ("HL-01", 4820, "mid", "black"),
        ("U2-05", 4320, "mid", "black"),
        ("MD-M436", 3740, "mid", "black"),
        ("MP-C02", 3620, "mid", "black"),
        ("SYS-2452", 3520, "mid", "black"),
        ("UW-1.289", 2800, "mid", "black"),
        ("SW-480", 2280, "mid", "black"),
        ("SK-03", 1840, "mid", "black"),
        ("HC-116", 1780, "mid", "black"),
        ("HP-AC1", 1680, "mid", "black"),
        ("A-549", 1590, "mid", "black"),
        ("JR-C611", 1540, "mid", "black"),
        ("VA-6406", 1490, "mid", "black"),
        ("PC-09", 1480, "mid", "black"),
        ("LV-01", 1420, "mid", "black"),
        # Low/Absent tier (<1000): 28 samples
        ("BX-PC3", 910, "low", "black"),
        ("PC-03", 820, "low", "black"),
        ("OV-90", 780, "low", "black"),
        ("KR-M01", 765, "low", "black"),
        ("T-293", 645, "low", "black"),
        ("MF-10A", 505, "low", "low"),
        ("DL-D1", 445, "low", "black"),
        ("O-786", 405, "low", "black"),
        ("PN-C1", 340, "low", "black"),
        ("MD-M468", 335, "low", "black"),
        ("SK-B03", 318, "low", "black"),
        ("CM-A1", 288, "low", "black"),
        ("BS-2B", 275, "low", "low"),
        ("MF-07", 162, "low", "black"),
        (r"TK-N01$^{\mathrm{0}}$", 158, "low", "special"),
        ("SYS-0526", 138, "low", "black"),
        ("CC-02", 118, "low", "black"),
        ("JR-C62A", 106, "low", "black"),
        ("PA-01", 88, "low", "black"),
        ("RV-22", 78, "low", "black"),
        ("LN-CP", 62, "low", "black"),
        ("CW-22PC", 55, "low", "black"),
        ("SW-620", 42, "low", "black"),
        ("T-47D", 36, "low", "black"),
        ("BT-474", 26, "low", "black"),
        ("P-769", 18, "low", "black"),
        ("MD-M453", 12, "low", "black"),
        ("VC-AP", 8, "low", "black"),
    ]

    # Piecewise-linear vertical coordinate mapping for 3-segment broken y-axis
    # Lower:  [0, 1000]      -> [0.00, 1.00]
    # Gap 1:  (1000 dashed line sits at 1.00; middle axis starts at 1.15)
    # Middle: [1000, 10000]  -> [1.15, 2.33]  (10000 dashed line sits at 2.33)
    # Gap 2:  (upper axis starts at 2.49)
    # Upper:  [10000, 80000] -> [2.49, 3.60]
    Y_LOW_MIN, Y_LOW_MAX = 0.00, 1.00
    Y_MID_MIN, Y_MID_MAX = 1.15, 2.33
    Y_UP_MIN, Y_UP_MAX = 2.49, 3.60

    def map_y(val, tier):
        if tier == "low":
            return Y_LOW_MIN + (val / 1000.0) * (Y_LOW_MAX - Y_LOW_MIN)
        if tier == "mid":
            return Y_MID_MIN + ((val - 1000.0) / 9000.0) * (Y_MID_MAX - Y_MID_MIN)
        return Y_UP_MIN + ((val - 10000.0) / 70000.0) * (Y_UP_MAX - Y_UP_MIN)

    # Exact reference aspect ratio: 2530 / 1179 = 2.1459
    fig = plt.figure(figsize=(11.8, 5.5), facecolor="#FFFFFF")

    # Main broken-axis panel matching exact reference margins & proportions
    ax = fig.add_axes([0.115, 0.238, 0.845, 0.570])
    ax.set_facecolor("#FFFFFF")

    xs = np.arange(len(samples))
    ys = np.array([map_y(v, t) for _, v, t, _ in samples])
    tier_color_map = {"high": c_high, "mid": c_mid, "low": c_low}
    pt_colors = [tier_color_map[t] for _, _, t, _ in samples]

    ax.set_xlim(-0.95, len(samples) - 0.05)
    ax.set_ylim(0.0, Y_UP_MAX + 0.03)

    # Horizontal dashed tier dividers spanning full width
    ax.plot([-0.95, len(samples) - 0.05], [Y_MID_MAX, Y_MID_MAX],
            linestyle=(0, (6, 5)), color="#3A3A3A", linewidth=1.0, zorder=1)
    ax.plot([-0.95, len(samples) - 0.05], [Y_LOW_MAX, Y_LOW_MAX],
            linestyle=(0, (6, 5)), color="#3A3A3A", linewidth=1.0, zorder=1)

    # Scatter dots
    ax.scatter(xs, ys, c=pt_colors, s=82, linewidths=0, zorder=4)

    # Custom spines: keep bottom only, draw 3 segmented left spines manually
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(1.1)

    spine_x = -0.95
    for y0, y1 in [(Y_LOW_MIN, Y_LOW_MAX), (Y_MID_MIN, Y_MID_MAX), (Y_UP_MIN, Y_UP_MAX)]:
        ax.plot([spine_x, spine_x], [y0, y1], color="#111111", linewidth=1.1, clip_on=False, zorder=5)

    # Custom y-axis ticks and labels for all 3 segments
    y_ticks_spec = [
        # Lower band
        (0, "low", "0"),
        (200, "low", "200"),
        (400, "low", "400"),
        (600, "low", "600"),
        (800, "low", "800"),
        (1000, "low", "1000"),
        # Middle band
        (2000, "mid", "2000"),
        (4000, "mid", "4000"),
        (6000, "mid", "6000"),
        (8000, "mid", "8000"),
        (10000, "mid", "10000"),
        # Upper band
        (20000, "high", "20000"),
        (40000, "high", "40000"),
        (60000, "high", "60000"),
        (80000, "high", "80000"),
    ]
    tick_len_x = 0.85
    for val, tier, txt in y_ticks_spec:
        yp = map_y(val, tier)
        ax.plot([spine_x - tick_len_x, spine_x], [yp, yp], color="#111111", linewidth=1.0, clip_on=False, zorder=5)
        ax.text(spine_x - tick_len_x - 0.35, yp, txt, ha="right", va="center",
                fontsize=11.5, color="#111111")

    ax.set_yticks([])

    # X-axis ticks & rotated labels with selective group highlighting
    ax.set_xticks(xs)
    ax.tick_params(axis="x", which="major", length=5.5, width=0.95, color="#111111", pad=2.5)
    labels = [s[0] for s in samples]
    label_styles = [s[3] for s in samples]
    ax.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=7.9)

    label_color_map = {
        "black": "#111111",
        "high": c_high,
        "low": c_low,
        "special": special_blue,
    }
    for tick_lbl, st in zip(ax.get_xticklabels(), label_styles):
        tick_lbl.set_color(label_color_map[st])

    # Y-axis title centered vertically across the 3 bands
    fig.text(0.030, 0.525, "每单元目标信号量", rotation=90, ha="center", va="center",
             fontsize=14.0, color="#111111")

    # Panel identifier "B"
    fig.text(0.028, 0.922, "B", ha="left", va="center", fontsize=21.0, fontweight="bold", color="#000000")

    # Inset Donut Chart (top-left of middle-upper region, matching reference position & proportions)
    categories = [
        ("核心态", 1),
        ("通道组", 10),
        ("边缘态", 1),
        ("主控组", 6),
        ("稳态组", 6),
        ("高通组", 8),
        ("过渡态", 3),
        ("基准组", 2),
        ("聚合组", 19),
        ("响应组", 7),
        ("耦合组", 7),
        ("缓冲组", 6),
    ]
    counts = [c for _, c in categories]

    # Square axes in physical figure inches so the donut is a true circle
    fig_w, fig_h = fig.get_size_inches()
    d_size_h = 0.352
    d_size_w = d_size_h * (fig_h / fig_w)
    ax_pie = fig.add_axes([0.278, 0.610, d_size_w, d_size_h])
    ax_pie.set_aspect("equal")
    ax_pie.pie(
        counts,
        colors=donut_colors,
        startangle=90,
        counterclock=False,
        radius=1.0,
        wedgeprops={"width": 0.44, "edgecolor": "#111111", "linewidth": 1.0},
    )
    ax_pie.text(0, 0, "N=74", ha="center", va="center", fontsize=15.5, color="#111111")

    # 2-column × 6-row category legend next to donut
    col_xs = [0.453, 0.620]
    row_ys = np.linspace(0.900, 0.656, 6)
    sw_w, sw_h = 0.023, 0.033

    for idx, (cat_name, cnt) in enumerate(categories):
        col = idx // 6
        row = idx % 6
        x0 = col_xs[col]
        y0 = row_ys[row]
        rect = mpatches.Rectangle(
            (x0, y0), sw_w, sw_h,
            transform=fig.transFigure,
            facecolor=donut_colors[idx],
            edgecolor="#111111",
            linewidth=0.95,
            clip_on=False,
        )
        fig.patches.append(rect)
        fig.text(
            x0 + sw_w + 0.011, y0 + sw_h * 0.48,
            f"{cat_name} (n={cnt})",
            ha="left", va="center",
            fontsize=13.0, color="#111111",
        )

    # Right-side 3-tier scatter legend
    tier_leg_x = 0.798
    tier_leg_ys = [0.805, 0.742, 0.678]
    tier_leg_items = [
        (c_high, "高值 (>10000)"),
        (c_mid, "中值 (1000-10000)"),
        (c_low, "低/无 (<1000)"),
    ]
    for (col_hex, txt), ly in zip(tier_leg_items, tier_leg_ys):
        fig.add_artist(
            plt.Line2D(
                [tier_leg_x], [ly],
                marker="o", markersize=11.5,
                markerfacecolor=col_hex,
                markeredgecolor="none",
                linestyle="None",
                transform=fig.transFigure,
                clip_on=False,
            )
        )
        fig.text(
            tier_leg_x + 0.013, ly,
            txt,
            ha="left", va="center",
            fontsize=12.6, color="#111111",
        )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
