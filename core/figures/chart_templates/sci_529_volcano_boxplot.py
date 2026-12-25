import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return exact reference colors by default, or recolored palette under theme env."""
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        # Ensure at least 6 distinct colors
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        return {
            "volcano_down": pal[1],
            "volcano_up": pal[0],
            "volcano_ns": pal[5] if len(pal) > 5 else "#8A96A3",
            "title_top": pal[2],
            "title_bot": pal[3],
            "banner_base": pal[4],
            "banner_exp": pal[0],
            "box_g1": pal[2],
            "box_g2": pal[3],
            "box_edge": "#383734",
            "dot_color": "#1E1E1E",
            "thresh_line": "#222222",
            "thresh_gray": "#696B6A",
            "panel_text": "#111111",
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "volcano_down": cmap(0.18),
            "volcano_up": cmap(0.85),
            "volcano_ns": cmap(0.50),
            "title_top": cmap(0.28),
            "title_bot": cmap(0.75),
            "banner_base": cmap(0.35),
            "banner_exp": cmap(0.80),
            "box_g1": cmap(0.25),
            "box_g2": cmap(0.78),
            "box_edge": "#383734",
            "dot_color": "#1E1E1E",
            "thresh_line": "#222222",
            "thresh_gray": "#696B6A",
            "panel_text": "#111111",
        }

    # Exact reference palette (d00529)
    return {
        "volcano_down": "#319DD1",
        "volcano_up": "#D42A27",
        "volcano_ns": "#898888",
        "title_top": "#00918E",
        "title_bot": "#CC7A22",
        "banner_base": "#7F8080",
        "banner_exp": "#982FC5",
        "box_g1": "#3F9B99",
        "box_g2": "#D6B15F",
        "box_edge": "#4A4A48",
        "dot_color": "#0F0F0F",
        "thresh_line": "#1A1A1A",
        "thresh_gray": "#696B6A",
        "panel_text": "#000000",
    }


def make_volcano_data_distant(rng):
    """Synthetic dual-tail volcano cloud matching 'Distant stroma' distribution."""
    # Non-significant core
    n_ns = 390
    x_ns = rng.normal(0.15, 0.88, n_ns)
    y_ns = np.abs(rng.normal(0.55, 0.36, n_ns))
    y_ns = np.clip(y_ns, 0.0, 0.99)
    # Trim far tails of gray cloud slightly so shape matches reference cone
    keep_ns = (np.abs(x_ns) < 2.9) & (
        (np.abs(x_ns) > 0.5) | (y_ns <= 1.0)
    )
    x_ns, y_ns = x_ns[keep_ns], y_ns[keep_ns]
    # Add extra dense points around x in [-1.5, 1.5], y in [0.1, 0.98]
    x_ns2 = rng.normal(0.05, 0.62, 160)
    y_ns2 = rng.uniform(0.06, 0.99, 160)
    x_ns = np.concatenate([x_ns, x_ns2])
    y_ns = np.concatenate([y_ns, y_ns2])
    # Mask points that fall into significant regions
    sig_mask = (np.abs(x_ns) >= 0.5) & (y_ns >= 1.0)
    x_ns, y_ns = x_ns[~sig_mask], y_ns[~sig_mask]

    # Significant negative (cyan-blue)
    n_down = 88
    x_down = -0.5 - np.abs(rng.normal(0.85, 0.62, n_down))
    y_down = 1.0 + rng.beta(1.5, 1.8, n_down) * 1.02
    # Anchor a couple of realistic far-left dots like reference
    x_down = np.concatenate([x_down, np.array([-4.02, -3.72, -3.45])])
    y_down = np.concatenate([y_down, np.array([1.88, 1.52, 1.24])])
    x_down = np.clip(x_down, -4.15, -0.53)

    # Significant positive (crimson red)
    n_up = 115
    x_up = 0.5 + np.abs(rng.normal(0.95, 0.72, n_up))
    y_up = 1.0 + rng.beta(1.4, 1.9, n_up) * 0.85
    x_up = np.concatenate([x_up, np.array([4.62, 3.30, 3.15, 2.75])])
    y_up = np.concatenate([y_up, np.array([1.18, 1.44, 1.08, 1.06])])
    x_up = np.clip(x_up, 0.53, 4.75)

    # 6 highlighted markers (desensitized feature codes)
    # (label, x, y, marker, text_offset_xy, ha, va)
    highlights = [
        ("特征A", 1.42, 2.13, "v", (0.55, 0.00), "left", "center"),
        ("特征B", 0.90, 1.49, "v", (-1.15, 0.25), "right", "center"),
        ("特征C", 1.22, 1.38, "v", (0.85, 0.04), "left", "center"),
        ("特征D", 0.82, 0.88, "v", (0.65, 0.06), "left", "center"),
        ("特征E", 0.68, 0.65, "<", (0.58, -0.05), "left", "center"),
        ("特征F", -0.22, 0.02, "v", (-0.55, 0.24), "center", "bottom"),
    ]
    return (x_ns, y_ns), (x_down, y_down), (x_up, y_up), highlights


def make_volcano_data_adjacent(rng):
    """Synthetic dual-tail volcano cloud matching 'Adjacent stroma' distribution."""
    # Non-significant core with flat base at y ~ 0
    n_ns = 320
    x_ns = rng.normal(-0.08, 0.62, n_ns)
    y_ns = np.abs(rng.normal(0.45, 0.34, n_ns))
    y_ns = np.clip(y_ns, 0.0, 0.99)
    # Flat baseline band
    x_base = rng.uniform(-0.85, 0.45, 75)
    y_base = rng.uniform(0.0, 0.04, 75)
    # Wider gray shoulder on left & right
    x_left_g = rng.uniform(-2.65, -0.52, 48)
    y_left_g = rng.uniform(0.42, 0.99, 48)
    x_right_g = rng.uniform(0.52, 1.15, 28)
    y_right_g = rng.uniform(0.28, 0.96, 28)
    x_ns = np.concatenate([x_ns, x_base, x_left_g, x_right_g])
    y_ns = np.concatenate([y_ns, y_base, y_left_g, y_right_g])
    sig_mask = (np.abs(x_ns) >= 0.5) & (y_ns >= 1.0)
    x_ns, y_ns = x_ns[~sig_mask], y_ns[~sig_mask]
    x_ns = np.clip(x_ns, -2.75, 1.25)

    # Significant negative (cyan-blue)
    n_down = 86
    x_down = -0.5 - np.abs(rng.normal(0.75, 0.68, n_down))
    y_down = 1.0 + rng.beta(1.5, 1.8, n_down) * 0.96
    x_down = np.concatenate([x_down, np.array([-3.52, -3.38, -2.85])])
    y_down = np.concatenate([y_down, np.array([1.15, 1.56, 1.28])])
    x_down = np.clip(x_down, -3.60, -0.53)

    # Significant positive (crimson red, sparser like reference)
    x_up = np.array([0.55, 0.61, 0.65, 0.69, 0.75, 0.80, 0.92, 1.01, 1.12, 1.20, 1.38, 0.58, 0.72, 0.86, 1.05])
    y_up = np.array([1.08, 1.19, 1.12, 1.25, 1.04, 1.14, 1.28, 1.48, 1.34, 1.58, 1.56, 1.03, 1.21, 1.10, 1.44])

    # 6 highlighted markers (same desensitized codes)
    highlights = [
        ("特征E", 1.04, 1.46, "v", (-0.12, 0.28), "right", "bottom"),
        ("特征B", 0.49, 1.02, "v", (0.30, 0.02), "left", "center"),
        ("特征A", 0.04, 0.89, "v", (-0.50, 0.01), "right", "center"),
        ("特征D", 0.03, 0.78, "v", (-0.52, -0.10), "right", "center"),
        ("特征C", 0.21, 0.60, "<", (0.32, -0.02), "left", "center"),
        ("特征F", -0.05, 0.29, "<", (-0.34, -0.02), "right", "center"),
    ]
    return (x_ns, y_ns), (x_down, y_down), (x_up, y_up), highlights


def make_boxplot_data(rng):
    """Return 3 pairs of (group_n5, group_n23) matching reference N = 28 (5|23)."""
    # Pair 1: ** (teal higher, gold lower with 1 outlier at 0)
    p1_g1 = np.array([4.05, 4.35, 4.62, 4.98, 5.18])
    p1_g2 = np.concatenate([
        np.array([0.0]),
        np.clip(rng.normal(3.12, 0.88, 22), 1.92, 5.55),
    ])
    p1_g2[-1] = 5.45
    p1_g2[-2] = 5.15
    p1_g2[-3] = 2.02

    # Pair 2: * (teal higher with 1 lower point, gold lower with 1 outlier at 0)
    p2_g1 = np.array([3.32, 4.42, 4.66, 4.95, 5.52])
    p2_g2 = np.concatenate([
        np.array([0.0]),
        np.clip(rng.normal(3.58, 0.92, 22), 1.98, 5.10),
    ])
    p2_g2[-1] = 5.02
    p2_g2[-2] = 2.05

    # Pair 3: NS (both lower, closer medians)
    p3_g1 = np.array([1.22, 2.28, 2.75, 2.98, 3.30])
    p3_g2 = np.clip(rng.normal(2.12, 0.62, 23), 0.92, 3.25)
    p3_g2[-1] = 3.25
    p3_g2[-2] = 0.98

    return [(p1_g1, p1_g2), (p2_g1, p2_g2), (p3_g1, p3_g2)]


def draw_volcano(ax, ns, down, up, highlights, title, xlim, ylim, xticks, colors, title_color, v_colors=("k", "k")):
    ax.scatter(ns[0], ns[1], s=5.5, c=[colors["volcano_ns"]], alpha=0.72, linewidths=0, zorder=1)
    ax.scatter(down[0], down[1], s=6.5, c=[colors["volcano_down"]], alpha=0.88, linewidths=0, zorder=2)
    ax.scatter(up[0], up[1], s=6.5, c=[colors["volcano_up"]], alpha=0.90, linewidths=0, zorder=2)

    ax.axhline(1.0, color=colors["thresh_line"], ls="--", lw=0.75, zorder=3)
    ax.axvline(-0.5, color=v_colors[0], ls="--", lw=0.75, zorder=3)
    ax.axvline(0.5, color=v_colors[1], ls="--", lw=0.95, zorder=3)

    # Highlighted feature markers + non-overlapping italic labels
    for label, hx, hy, marker, (dx, dy), ha, va in highlights:
        ax.scatter(
            [hx], [hy],
            s=18, marker=marker,
            facecolors="#FFFFFF", edgecolors="#000000",
            linewidths=0.95, zorder=5,
        )
        tx, ty = hx + dx, hy + dy
        ax.annotate(
            label,
            xy=(hx, hy),
            xytext=(tx, ty),
            fontsize=6.2,
            fontstyle="italic",
            fontweight="normal",
            color="#111111",
            ha=ha,
            va=va,
            bbox=dict(
                boxstyle="round,pad=0.06",
                facecolor="#FFFFFF",
                edgecolor="none",
                alpha=0.78,
            ),
            arrowprops=dict(
                arrowstyle="-",
                color="#444444",
                lw=0.45,
                shrinkA=0.8,
                shrinkB=2.4,
            ),
            zorder=6,
            clip_on=False,
        )

    ax.set_title(title, fontsize=10.5, fontweight="bold", color=title_color, pad=4.5)
    ax.set_ylabel(r"$-\log_{10}$ (校正 $P$)", fontsize=9.8, labelpad=4)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(t) if t != int(t) else str(int(t)) for t in xticks], fontsize=8.8)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["0", "1", "2"], fontsize=8.8)
    ax.tick_params(axis="both", length=3.2, width=1.0, pad=2.5)
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_linewidth(1.05)
        ax.spines[sp].set_color("#1A1A1A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250529)
    colors = resolve_colors()

    fig = plt.figure(figsize=(6.4, 4.37), facecolor="#FFFFFF")

    # Panel letter (matches reference cropped framing)
    fig.text(
        0.065, 0.875, "h",
        fontsize=20, fontweight="bold",
        color=colors["panel_text"],
        ha="left", va="center",
    )

    # Left column: two stacked volcano plots
    ax_top = fig.add_axes([0.285, 0.565, 0.215, 0.285])
    ax_bot = fig.add_axes([0.285, 0.145, 0.215, 0.285])

    ns1, dn1, up1, hi1 = make_volcano_data_distant(rng)
    draw_volcano(
        ax_top, ns1, dn1, up1, hi1,
        title="远端区域",
        xlim=(-4.45, 5.05),
        ylim=(-0.12, 2.28),
        xticks=[0, 5],
        colors=colors,
        title_color=colors["title_top"],
        v_colors=(colors["thresh_line"], colors["thresh_line"]),
    )

    ns2, dn2, up2, hi2 = make_volcano_data_adjacent(rng)
    draw_volcano(
        ax_bot, ns2, dn2, up2, hi2,
        title="邻近区域",
        xlim=(-3.80, 1.75),
        ylim=(-0.12, 2.12),
        xticks=[-2.5, 0],
        colors=colors,
        title_color=colors["title_bot"],
        v_colors=(colors["thresh_gray"], colors["thresh_line"]),
    )

    # Right column top: sample-size header + 2 group banners
    ax_hdr = fig.add_axes([0.675, 0.590, 0.250, 0.220])
    ax_hdr.set_xlim(0, 1)
    ax_hdr.set_ylim(0, 1)
    ax_hdr.axis("off")

    ax_hdr.text(
        0.50, 0.86, r"$N = 28\ (5|23)$",
        fontsize=11.0, color="#111111",
        ha="center", va="center",
    )

    # Upper banner (Baseline -> 基准组)
    rect_base = mpatches.Rectangle(
        (0.02, 0.41), 0.96, 0.18,
        facecolor=colors["banner_base"], edgecolor="none",
    )
    ax_hdr.add_patch(rect_base)
    ax_hdr.text(
        0.50, 0.50, "基准组",
        fontsize=9.2, color="#FFFFFF", fontweight="normal",
        ha="center", va="center",
    )

    # Lower banner (pMMR -> 实验组)
    rect_exp = mpatches.Rectangle(
        (0.02, 0.08), 0.96, 0.18,
        facecolor=colors["banner_exp"], edgecolor="none",
    )
    ax_hdr.add_patch(rect_exp)
    ax_hdr.text(
        0.50, 0.17, "实验组",
        fontsize=9.2, color="#FFFFFF", fontweight="normal",
        ha="center", va="center",
    )

    # Right column bottom: grouped boxplots with overlaid jittered points
    ax_box = fig.add_axes([0.685, 0.130, 0.240, 0.395])
    pairs = make_boxplot_data(rng)

    pair_centers = [1.0, 2.0, 3.0]
    offset = 0.205
    box_w = 0.345

    sig_labels = ["**", "*", "不显著"]
    sig_heights = [6.35, 6.08, 4.18]

    for idx, (g1, g2) in enumerate(pairs):
        cx = pair_centers[idx]
        pos1, pos2 = cx - offset, cx + offset

        bp1 = ax_box.boxplot(
            [g1], positions=[pos1], widths=box_w,
            patch_artist=True, showfliers=False,
            medianprops=dict(color=colors["box_edge"], linewidth=1.7),
            whiskerprops=dict(color=colors["box_edge"], linewidth=1.35),
            capprops=dict(color=colors["box_edge"], linewidth=1.35),
            boxprops=dict(facecolor=colors["box_g1"], edgecolor=colors["box_edge"], linewidth=1.7),
            zorder=2,
        )
        bp2 = ax_box.boxplot(
            [g2], positions=[pos2], widths=box_w,
            patch_artist=True, showfliers=False,
            medianprops=dict(color=colors["box_edge"], linewidth=1.7),
            whiskerprops=dict(color=colors["box_edge"], linewidth=1.35),
            capprops=dict(color=colors["box_edge"], linewidth=1.35),
            boxprops=dict(facecolor=colors["box_g2"], edgecolor=colors["box_edge"], linewidth=1.7),
            zorder=2,
        )
        _ = (bp1, bp2)

        # Jittered sample dots
        j1 = rng.uniform(-0.085, 0.085, len(g1))
        j2 = rng.uniform(-0.095, 0.095, len(g2))
        ax_box.scatter(
            np.full(len(g1), pos1) + j1, g1,
            s=7.5, c=[colors["dot_color"]], linewidths=0, zorder=4,
        )
        ax_box.scatter(
            np.full(len(g2), pos2) + j2, g2,
            s=7.5, c=[colors["dot_color"]], linewidths=0, zorder=4,
        )

        # Significance bracket + label
        by = sig_heights[idx]
        bh = 0.22
        ax_box.plot(
            [pos1, pos1, pos2, pos2],
            [by - bh, by, by, by - bh],
            color="#111111", lw=1.05, zorder=5,
        )
        txt = sig_labels[idx]
        fs = 10.5 if txt in ("*", "**") else 8.4
        pad_y = 0.22 if txt in ("*", "**") else 0.42
        ax_box.text(
            cx, by + pad_y, txt,
            fontsize=fs, fontweight="normal",
            color="#111111", ha="center", va="bottom",
            zorder=6,
        )

    ax_box.set_ylabel("特征C 标准化强度\n(log 指标值)", fontsize=9.8, labelpad=6, linespacing=1.18)
    ax_box.set_xlim(0.45, 3.55)
    ax_box.set_ylim(-0.32, 10.15)
    ax_box.set_yticks([0, 10])
    ax_box.set_yticklabels(["0", "10"], fontsize=9.0)
    ax_box.set_xticks(pair_centers)
    ax_box.set_xticklabels(["", "", ""])
    ax_box.tick_params(axis="both", length=3.8, width=1.15, pad=3.0)
    ax_box.spines["top"].set_visible(False)
    ax_box.spines["right"].set_visible(False)
    ax_box.spines["left"].set_linewidth(1.25)
    ax_box.spines["bottom"].set_linewidth(1.25)
    ax_box.spines["left"].set_color("#111111")
    ax_box.spines["bottom"].set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
