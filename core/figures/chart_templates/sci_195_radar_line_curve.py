import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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
    """Return colors matching the original figure, honoring theme recolor hooks."""
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "")

    if use_palette:
        pal = get_palette("auto")
        c_p = pal[0]
        c_cc = pal[1] if len(pal) > 1 else pal[0]
        return {
            "p_line": c_p,
            "p_fill": c_p,
            "cc_line": c_cc,
            "cc_fill": c_cc,
            "cc_line_alpha": 0.78,
            "p_fill_alpha": 0.30,
            "cc_fill_alpha": 0.42,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_p = cmap(0.22)
        c_cc = cmap(0.78)
        return {
            "p_line": c_p,
            "p_fill": c_p,
            "cc_line": c_cc,
            "cc_fill": c_cc,
            "cc_line_alpha": 0.78,
            "p_fill_alpha": 0.30,
            "cc_fill_alpha": 0.42,
        }

    # Exact default colors sampled from reference image and provided swatches
    return {
        "p_line": "#4B7BB6",
        "p_fill": "#628CBC",
        "cc_line": "#F59D1B",
        "cc_fill": "#DDA64E",
        "cc_line_alpha": 0.78,
        "p_fill_alpha": 0.30,
        "cc_fill_alpha": 0.42,
    }


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()

    # 24 domains (1 to 24), radial coordinate: 5=1st, 4=2nd, 3=3rd, 2=4th, 1=>5th
    n_domains = 24
    domains = np.arange(1, n_domains + 1)

    p_vals = np.array([
        5, 5, 5, 5, 5, 5,
        5, 5, 5, 1, 5, 5,
        5, 5, 5, 5, 5, 5,
        5, 5, 5, 5, 5, 5,
    ], dtype=float)

    cc_vals = np.array([
        5, 5, 5, 5, 4, 3,
        5, 5, 5, 1, 5, 5,
        5, 3, 5, 4, 4, 5,
        4, 4, 1, 5, 5, 5,
    ], dtype=float)

    # Angles starting at 12 o'clock (pi/2), proceeding clockwise
    angles = np.pi / 2.0 - np.arange(n_domains) * (2.0 * np.pi / n_domains)
    angles_closed = np.append(angles, angles[0])
    p_closed = np.append(p_vals, p_vals[0])
    cc_closed = np.append(cc_vals, cc_vals[0])

    fig = plt.figure(figsize=(5.6, 6.4), facecolor="#FFFFFF")
    ax = fig.add_axes([0.025, 0.02, 0.95, 0.785])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    # Panel label "C"
    fig.text(0.035, 0.96, "C", fontsize=22, fontweight="bold", color="#000000", ha="left", va="top")

    # Title and custom horizontal legend
    fig.text(0.50, 0.892, "正确域排序对比", fontsize=19, color="#000000", ha="center", va="center")

    legend_handles = [
        Line2D([0], [0], color=colors["p_line"], lw=3.0, marker="o", markersize=9.5,
               markerfacecolor=colors["p_line"], markeredgecolor=colors["p_line"], label="$p$ 值排序"),
        Line2D([0], [0], color=colors["cc_line"], lw=3.0, marker="o", markersize=9.5,
               markerfacecolor=colors["cc_line"], markeredgecolor=colors["cc_line"], label="相关系数排序"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.50, 0.858),
        ncol=2,
        frameon=False,
        fontsize=15.0,
        handlelength=2.1,
        handletextpad=0.48,
        columnspacing=1.2,
    )

    # Shaded polygons (layered so overlap naturally blends into warm sand-beige)
    xp, yp = p_closed * np.cos(angles_closed), p_closed * np.sin(angles_closed)
    xc, yc = cc_closed * np.cos(angles_closed), cc_closed * np.sin(angles_closed)

    ax.fill(xp, yp, facecolor=colors["p_fill"], alpha=colors["p_fill_alpha"], edgecolor="none", zorder=1)
    ax.fill(xc, yc, facecolor=colors["cc_fill"], alpha=colors["cc_fill_alpha"], edgecolor="none", zorder=2)

    # Concentric 24-sided polygonal grid rings (r = 1..5)
    grid_color = "#6E6F6D"
    for r in [1.0, 2.0, 3.0, 4.0, 5.0]:
        gx = r * np.cos(angles_closed)
        gy = r * np.sin(angles_closed)
        ax.plot(gx, gy, color=grid_color, lw=0.65, alpha=0.80, zorder=3)

    # Radial spokes from origin to outermost ring
    for ang in angles:
        ax.plot([0.0, 5.0 * np.cos(ang)], [0.0, 5.0 * np.sin(ang)],
                color=grid_color, lw=0.60, alpha=0.72, zorder=3)

    # Blue series line + markers (under orange line)
    ax.plot(xp, yp, color=colors["p_line"], lw=2.6, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    ax.scatter(
        p_vals * np.cos(angles), p_vals * np.sin(angles),
        s=34, color=colors["p_line"], edgecolors="none", zorder=4.5,
    )

    # Orange series line (slightly translucent so shared edges blend into warm bronze) + solid markers
    ax.plot(
        xc, yc, color=colors["cc_line"], lw=2.6, alpha=colors["cc_line_alpha"],
        solid_capstyle="round", solid_joinstyle="round", zorder=5,
    )
    ax.scatter(
        cc_vals * np.cos(angles), cc_vals * np.sin(angles),
        s=34, color=colors["cc_line"], edgecolors="none", zorder=6,
    )

    # Domain index labels (1..24) around outer ring
    label_radius = 5.42
    for d, ang in zip(domains, angles):
        lx = label_radius * np.cos(ang)
        ly = label_radius * np.sin(ang)
        ax.text(lx, ly, str(d), fontsize=11.5, color="#1A1A1A", ha="center", va="center", zorder=7)

    # Radial rank labels positioned cleanly to the right of spoke 1
    rank_labels = [
        (4.68, "第1"),
        (3.80, "第2"),
        (2.88, "第3"),
        (1.94, "第4"),
        (0.98, ">第5"),
    ]
    for ry, rtxt in rank_labels:
        ax.text(0.18, ry, rtxt, fontsize=12.8, color="#111111",
                ha="left", va="center", zorder=8)

    ax.set_xlim(-5.88, 5.88)
    ax.set_ylim(-5.88, 5.88)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
