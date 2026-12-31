# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb: np.ndarray) -> str:
    arr = np.clip(np.round(rgb * 255.0), 0, 255).astype(int)
    return f"#{arr[0]:02X}{arr[1]:02X}{arr[2]:02X}"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal = pal + pal
        pos_c = pal[0]
        neg_c = pal[1]
        ns_c = pal[2]
        pre_c = pal[3] if len(pal) > 3 else "#4A4A4A"
        shade_c = _rgb_to_hex(0.84 * np.ones(3) + 0.16 * _hex_to_rgb(pos_c))
        zero_c = _rgb_to_hex(0.45 * np.ones(3) + 0.55 * _hex_to_rgb(ns_c))
        vline_c = _rgb_to_hex(0.55 * np.ones(3) + 0.45 * _hex_to_rgb(pre_c))
        return dict(
            pos=pos_c,
            neg=neg_c,
            ns=ns_c,
            pre=pre_c,
            shade=shade_c,
            zero=zero_c,
            vline=vline_c,
            legend_sym=pre_c,
        )

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        pos_c = _rgb_to_hex(np.array(cmap(0.22)[:3]))
        neg_c = _rgb_to_hex(np.array(cmap(0.82)[:3]))
        ns_c = _rgb_to_hex(np.array(cmap(0.52)[:3]))
        pre_c = _rgb_to_hex(np.array(cmap(0.08)[:3]))
        shade_c = _rgb_to_hex(0.84 * np.ones(3) + 0.16 * np.array(cmap(0.35)[:3]))
        return dict(
            pos=pos_c,
            neg=neg_c,
            ns=ns_c,
            pre=pre_c,
            shade=shade_c,
            zero="#6E7B85",
            vline="#7E8A94",
            legend_sym=pre_c,
        )

    # Exact reference palette (Nature Sustainability Fig. 2)
    return dict(
        pos="#1572C6",
        neg="#D13232",
        ns="#949494",
        pre="#464646",
        shade="#F1F1F1",
        zero="#7D7D7D",
        vline="#969696",
        legend_sym="#0D0D0D",
    )


def _build_panel_data():
    """Construct faithful event-study point estimates and 95% half-widths.

    Each panel stores tuples (y, err) for t = -5..10 (length 16):
      - 'wait': 待干预对照 (circle marker, plotted at t - 0.14)
      - 'never': 未干预对照 (triangle marker, plotted at t + 0.14)
    """
    pre_wait = [
        (0.08, 0.22), (0.04, 0.22), (0.10, 0.22), (0.02, 0.22), (-0.30, 0.22)
    ]
    pre_never = [
        (0.18, 0.20), (0.10, 0.20), (0.02, 0.20), (0.12, 0.20), (0.04, 0.20)
    ]
    pre_wait_b = [
        (-0.08, 0.25), (0.05, 0.25), (-0.12, 0.25), (0.06, 0.25), (-0.28, 0.25)
    ]
    pre_never_b = [
        (0.14, 0.22), (0.20, 0.22), (0.05, 0.22), (0.18, 0.22), (0.02, 0.22)
    ]
    pre_wait_c = [
        (0.12, 0.18), (0.00, 0.18), (0.16, 0.18), (0.04, 0.18), (0.18, 0.18)
    ]
    pre_never_c = [
        (0.02, 0.16), (-0.06, 0.16), (-0.02, 0.16), (-0.10, 0.16), (-0.04, 0.16)
    ]

    data = {
        # Row a: 自然演进模式
        (0, 0): dict(
            wait=pre_wait + [
                (-0.42, 0.28), (-2.45, 3.55), (-3.15, 3.80), (-2.25, 0.62),
                (-2.82, 0.72), (-5.50, 2.25), (-3.65, 1.48), (-3.95, 1.52),
                (-10.05, 6.45), (-11.55, 6.65), (-6.70, 2.35),
            ],
            never=pre_never + [
                (-0.05, 0.22), (-0.22, 0.22), (-0.30, 0.22), (-0.52, 0.24),
                (-0.92, 0.25), (-1.40, 0.28), (-1.68, 0.30), (-1.82, 0.32),
                (-2.12, 0.35), (-2.62, 0.38), (-2.22, 0.36),
            ],
            # Keep t=0 circle blue and t=0 triangle blue (tiny non-overlapping CI below 0)
            force_color={
                ("wait", 0): "pos", ("never", 0): "pos",
                ("wait", 1): "ns", ("wait", 2): "ns",
                ("never", 1): "pos", ("never", 2): "pos",
            },
        ),
        (0, 1): dict(
            wait=[
                (-0.05, 0.22), (-0.12, 0.22), (-0.22, 0.22), (-0.65, 0.22), (-0.12, 0.22)
            ] + [
                (-0.38, 0.24), (-0.52, 0.26), (-1.08, 0.30), (-1.88, 0.34),
                (-2.45, 0.38), (-7.00, 1.42), (-4.05, 1.05), (-7.48, 1.40),
                (-4.82, 0.90), (-6.42, 1.12), (-6.32, 1.15),
            ],
            never=[
                (-0.18, 0.20), (-0.04, 0.20), (-0.10, 0.20), (-0.08, 0.20), (0.04, 0.20)
            ] + [
                (-0.15, 0.20), (-0.42, 0.22), (-1.02, 0.25), (-1.82, 0.26),
                (-2.40, 0.28), (-2.85, 0.32), (-3.65, 0.36), (-4.55, 0.40),
                (-5.15, 0.42), (-6.02, 0.46), (-5.42, 0.45),
            ],
            force_color={("never", 0): "pos"},
        ),
        (0, 2): dict(
            wait=[
                (-0.15, 0.20), (-0.22, 0.20), (-0.28, 0.20), (-0.72, 0.20), (-0.25, 0.20)
            ] + [
                (-0.48, 0.22), (-0.98, 0.24), (-1.75, 0.28), (-2.55, 0.32),
                (-3.08, 0.35), (-6.52, 0.85), (-5.08, 0.62), (-7.82, 0.78),
                (-5.88, 0.68), (-7.72, 0.75), (-8.55, 0.80),
            ],
            never=[
                (-0.08, 0.18), (-0.18, 0.18), (-0.12, 0.18), (-0.18, 0.18), (-0.28, 0.18)
            ] + [
                (-0.38, 0.18), (-0.95, 0.20), (-1.72, 0.22), (-2.58, 0.25),
                (-3.88, 0.28), (-4.72, 0.32), (-5.98, 0.35), (-7.02, 0.38),
                (-8.12, 0.42), (-9.42, 0.46), (-8.70, 0.45),
            ],
            force_color={},
        ),

        # Row b: 主动干预模式
        (1, 0): dict(
            wait=pre_wait_b + [
                (-0.45, 0.32), (-1.12, 0.35), (-1.42, 0.38), (-2.28, 0.42),
                (-2.40, 0.45), (-4.78, 0.90), (-2.18, 6.75), (-2.58, 6.55),
                (-2.68, 6.18), (-6.62, 6.45), (-0.95, 17.60),
            ],
            never=pre_never_b + [
                (-0.18, 0.25), (-0.60, 0.25), (-0.78, 0.28), (-1.28, 0.30),
                (-1.38, 0.32), (-1.58, 0.35), (-2.08, 0.38), (-2.50, 0.40),
                (-2.78, 0.42), (-3.18, 0.44), (-3.32, 0.45),
            ],
            force_color={
                ("never", 0): "pos", ("wait", 6): "ns", ("wait", 7): "ns",
                ("wait", 8): "ns", ("wait", 9): "pos", ("wait", 10): "ns",
            },
        ),
        (1, 1): dict(
            wait=[
                (-0.08, 0.22), (0.04, 0.22), (-0.08, 0.22), (0.02, 0.22), (-0.18, 0.22)
            ] + [
                (-0.10, 0.35), (-0.42, 0.28), (-0.82, 0.30), (-1.32, 0.32),
                (-1.90, 0.36), (-3.45, 0.55), (1.35, 1.62), (0.12, 1.55),
                (-0.12, 1.48), (-1.45, 1.60), (-3.28, 1.75),
            ],
            never=[
                (0.06, 0.20), (0.08, 0.20), (0.04, 0.20), (0.10, 0.20), (-0.12, 0.20)
            ] + [
                (-0.16, 0.22), (-0.34, 0.24), (-0.74, 0.25), (-1.22, 0.26),
                (-1.72, 0.28), (-2.28, 0.30), (-2.68, 0.32), (-3.18, 0.34),
                (-3.58, 0.36), (-4.08, 0.38), (-4.58, 0.42),
            ],
            force_color={("wait", 0): "ns", ("never", 0): "pos", ("wait", 10): "pos"},
        ),
        (1, 2): dict(
            wait=[
                (-0.08, 0.20), (-0.06, 0.20), (-0.14, 0.20), (0.06, 0.20), (-0.16, 0.20)
            ] + [
                (-0.12, 0.35), (-0.50, 0.26), (-0.88, 0.28), (-1.32, 0.30),
                (-1.82, 0.32), (-2.75, 0.50), (2.68, 1.15), (1.32, 1.05),
                (-0.18, 0.78), (-0.35, 0.75), (-4.28, 0.78),
            ],
            never=[
                (0.04, 0.18), (0.06, 0.18), (-0.06, 0.18), (0.02, 0.18), (-0.08, 0.18)
            ] + [
                (-0.28, 0.20), (-0.58, 0.22), (-1.08, 0.24), (-1.58, 0.25),
                (-2.38, 0.28), (-2.98, 0.30), (-3.42, 0.32), (-3.88, 0.34),
                (-4.08, 0.36), (-4.38, 0.38), (-5.68, 0.42),
            ],
            force_color={("wait", 0): "ns", ("wait", 6): "neg", ("wait", 7): "neg"},
        ),

        # Row c: 复合协同模式
        (2, 0): dict(
            wait=pre_wait_c + [
                (0.08, 0.25), (0.58, 0.26), (-0.12, 0.36), (0.12, 0.42),
                (0.62, 0.38), (-0.22, 1.38), (0.12, 1.78), (1.98, 2.25),
                (4.82, 3.25), (7.32, 3.98), (7.85, 5.18),
            ],
            never=pre_never_c + [
                (0.04, 0.22), (-0.08, 0.25), (-0.38, 0.24), (-0.58, 0.26),
                (0.06, 0.28), (-0.28, 0.80), (-0.48, 0.98), (0.08, 1.08),
                (2.38, 1.42), (4.48, 1.78), (4.88, 2.12),
            ],
            force_color={
                ("wait", 0): "ns", ("never", 0): "ns",
                ("wait", 1): "neg", ("wait", 4): "neg",
                ("never", 2): "pos", ("never", 3): "pos",
                ("wait", 7): "ns",
            },
        ),
        (2, 1): dict(
            wait=[
                (0.06, 0.16), (-0.04, 0.16), (0.08, 0.16), (-0.02, 0.16), (0.04, 0.16)
            ] + [
                (0.42, 0.18), (0.72, 0.22), (1.32, 0.26), (0.94, 0.28),
                (0.92, 0.30), (0.82, 0.38), (1.02, 0.52), (2.48, 0.78),
                (4.52, 0.98), (6.52, 1.12), (10.58, 1.38),
            ],
            never=[
                (-0.18, 0.16), (-0.28, 0.16), (-0.36, 0.16), (-0.42, 0.16), (-0.18, 0.16)
            ] + [
                (-0.22, 0.16), (0.06, 0.18), (-0.04, 0.18), (-0.14, 0.18),
                (-0.16, 0.20), (-0.26, 0.24), (-1.10, 0.50), (-0.60, 0.58),
                (0.58, 0.70), (2.90, 0.98), (3.52, 1.12),
            ],
            force_color={
                ("never", 0): "pos", ("never", 6): "pos", ("wait", 0): "neg",
                ("never", 8): "ns",
            },
        ),
        (2, 2): dict(
            wait=[
                (0.08, 0.16), (-0.04, 0.16), (0.14, 0.16), (-0.02, 0.16), (0.06, 0.16)
            ] + [
                (0.32, 0.16), (0.68, 0.20), (1.20, 0.24), (0.50, 0.24),
                (0.32, 0.22), (0.34, 0.22), (0.52, 0.28), (1.72, 0.46),
                (3.22, 0.62), (4.72, 0.78), (7.52, 1.05),
            ],
            never=[
                (-0.40, 0.16), (-0.46, 0.16), (-0.52, 0.16), (-0.58, 0.16), (-0.32, 0.16)
            ] + [
                (-0.34, 0.16), (-0.54, 0.18), (-0.76, 0.20), (-1.10, 0.22),
                (-1.28, 0.24), (-2.00, 0.38), (-2.68, 0.46), (-2.58, 0.48),
                (-1.98, 0.56), (-1.00, 0.60), (-0.68, 0.68),
            ],
            force_color={
                ("wait", 0): "neg", ("wait", 4): "neg", ("wait", 5): "neg",
                ("never", 10): "ns",
            },
        ),
    }
    return data


def _point_color(t: int, y: float, err: float, key: str, force_map: dict, colors: dict) -> str:
    if t < 0:
        return colors["pre"]
    if (key, t) in force_map:
        return colors[force_map[(key, t)]]
    if y + err < 0:
        return colors["pos"]
    if y - err > 0:
        return colors["neg"]
    return colors["ns"]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    panel_data = _build_panel_data()

    # Exact aspect ratio matching 1512x908 (AR = 1.6652)
    fig, axes = plt.subplots(
        3, 3,
        figsize=(10.5, 6.306),
        sharex=True,
        sharey="row",
    )
    fig.patch.set_facecolor("#FFFFFF")

    fig.subplots_adjust(
        left=0.074,
        right=0.946,
        top=0.940,
        bottom=0.150,
        wspace=0.036,
        hspace=0.068,
    )

    col_titles = ["核心区域", "5 km 缓冲带", "10 km 缓冲带"]
    row_labels = ["自\n然\n演\n进\n模\n式", "主\n动\n干\n预\n模\n式", "复\n合\n协\n同\n模\n式"]
    panel_letters = ["a", "b", "c"]
    row_ylims = [(-19.8, 2.2), (-23.2, 17.2), (-4.2, 14.0)]
    row_yticks = [[0, -5, -10, -15], [10, 0, -10, -20], [0, 5, 10]]

    ts = np.arange(-5, 11)
    dodge = 0.145

    for r in range(3):
        for c in range(3):
            ax = axes[r, c]
            ax.set_facecolor("#FFFFFF")

            # Pre-treatment shaded band (left edge to x = -1)
            ax.axvspan(-5.65, -1.0, facecolor=colors["shade"], edgecolor="none", zorder=0)

            # Reference lines
            ax.axhline(0, color=colors["zero"], linestyle=(0, (4.5, 3.5)), linewidth=1.35, zorder=1)
            ax.axvline(-1.0, color=colors["vline"], linestyle=(0, (1.1, 2.3)), linewidth=1.85, zorder=1)

            spec = panel_data[(r, c)]
            force_map = spec["force_color"]

            for idx, t in enumerate(ts):
                # 待干预对照 (circle, left)
                yw, ew = spec["wait"][idx]
                cw = _point_color(int(t), yw, ew, "wait", force_map, colors)
                ax.errorbar(
                    t - dodge, yw, yerr=ew,
                    fmt="o", color=cw, ecolor=cw,
                    markersize=4.6, elinewidth=1.45, capsize=0,
                    markeredgewidth=0.0, zorder=3,
                )

                # 未干预对照 (triangle, right)
                yn, en = spec["never"][idx]
                cn = _point_color(int(t), yn, en, "never", force_map, colors)
                ax.errorbar(
                    t + dodge, yn, yerr=en,
                    fmt="^", color=cn, ecolor=cn,
                    markersize=5.1, elinewidth=1.45, capsize=0,
                    markeredgewidth=0.0, zorder=3,
                )

            ax.set_xlim(-5.65, 10.75)
            ax.set_ylim(*row_ylims[r])
            ax.set_xticks([-5, 0, 5, 10])
            ax.set_yticks(row_yticks[r])

            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_color("#1A1A1A")
                sp.set_linewidth(0.85)

            if r == 0:
                ax.set_title(col_titles[c], fontsize=12.5, color="#111111", pad=7, fontweight="normal")

            if r == 2:
                ax.tick_params(axis="x", which="both", bottom=True, top=False, length=3.5, width=0.8,
                               labelsize=10.5, colors="#111111", pad=4)
            else:
                ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

            if c == 0:
                ax.tick_params(axis="y", which="both", left=True, right=False, length=3.5, width=0.8,
                               labelsize=10.5, colors="#111111", pad=4)
            else:
                ax.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)

            if c == 0:
                ax.text(
                    -0.118, 0.995, panel_letters[r],
                    transform=ax.transAxes,
                    fontsize=16.0, fontweight="bold", color="#000000",
                    ha="right", va="bottom",
                )

            if c == 2:
                ax.text(
                    1.072, 0.5, row_labels[r],
                    transform=ax.transAxes,
                    fontsize=11.0, color="#111111",
                    linespacing=1.18,
                    rotation=0, ha="center", va="center",
                )

    # Shared axis labels
    fig.text(
        0.020, 0.545, "估计指标偏移 (pp)",
        rotation=90, ha="center", va="center",
        fontsize=12.5, color="#111111",
    )
    fig.text(
        0.510, 0.074, "距干预起始时间 (年)",
        ha="center", va="center",
        fontsize=12.5, color="#111111",
    )

    # Bottom single-row legend matching reference order
    legend_handles = [
        Line2D([0], [0], marker="^", color="none", markerfacecolor=colors["legend_sym"],
               markeredgecolor=colors["legend_sym"], markersize=6.0, label="未干预对照"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["legend_sym"],
               markeredgecolor=colors["legend_sym"], markersize=5.6, label="待干预对照"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["pos"],
               markeredgecolor=colors["pos"], markersize=5.8, label="正向溢出"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["ns"],
               markeredgecolor=colors["ns"], markersize=5.8, label="无显著差异"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["neg"],
               markeredgecolor=colors["neg"], markersize=5.8, label="负向溢出"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.510, 0.010),
        ncol=5,
        frameon=False,
        fontsize=11.8,
        handletextpad=0.35,
        columnspacing=1.95,
        handlelength=1.2,
    )

    # Invisible full-figure frame anchor to preserve exact AR under bbox_inches="tight"
    fig.add_artist(
        Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            fill=False, edgecolor="#FFFFFF", linewidth=0.5, zorder=-10,
        )
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
