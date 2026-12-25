import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _resolve_style():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_custom or env_cmap)

    if is_recolor:
        pal = get_palette("auto")
        if env_cmap:
            cmap = plt.get_cmap(env_cmap)
        else:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "custom_div", [pal[0], "#F5F5F5", pal[1 % len(pal)]]
            )
        line_color = pal[0]
        line_alpha = 0.50
        edge_color = pal[1 % len(pal)]
        spine_color = "#4A4A4A"
        grid_color = "#E4E4E4"
    else:
        # Exact diverging colormap sampled from reference colorbar (6=red -> 8.2=white -> 10=blue)
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_duration",
            [
                (0.00, "#BF1C17"),
                (0.14, "#D64E3C"),
                (0.28, "#E88773"),
                (0.45, "#F9CFC5"),
                (0.56, "#FBFBFB"),
                (0.73, "#C6CDE3"),
                (0.88, "#8E9EC9"),
                (1.00, "#657AB3"),
            ],
        )
        line_color = "#B8B8B8"
        line_alpha = 0.65
        edge_color = "#262626"
        spine_color = "#6E6E6E"
        grid_color = "#EBEBEB"

    return cmap, line_color, line_alpha, edge_color, spine_color, grid_color, is_recolor


def _build_synthetic_data():
    """Generate realistic multi-wave longitudinal paired observations matching the reference."""
    rng = np.random.default_rng(43107)

    # Wave centers (just left/mid of year ticks as in reference)
    waves = [
        {"x": 2012.90, "n_r": 16, "n_u": 10, "mu": 22.58, "sd": 0.42, "xj": 0.045},
        {"x": 2013.68, "n_r": 12, "n_u": 10, "mu": 22.42, "sd": 0.48, "xj": 0.042},
        {"x": 2014.66, "n_r": 6,  "n_u": 3,  "mu": 23.15, "sd": 0.55, "xj": 0.045},
        {"x": 2016.76, "n_r": 38, "n_u": 2,  "mu": 22.58, "sd": 0.46, "xj": 0.048},
        {"x": 2017.75, "n_r": 2,  "n_u": 20, "mu": 23.02, "sd": 0.52, "xj": 0.046},
        {"x": 2018.88, "n_r": 12, "n_u": 12, "mu": 23.22, "sd": 0.42, "xj": 0.050},
        {"x": 2023.42, "n_r": 18, "n_u": 18, "mu": 23.28, "sd": 0.65, "xj": 0.052},
        {"x": 2023.88, "n_r": 42, "n_u": 16, "mu": 23.75, "sd": 0.72, "xj": 0.058},
        {"x": 2024.42, "n_r": 24, "n_u": 24, "mu": 23.42, "sd": 0.68, "xj": 0.052},
        {"x": 2024.85, "n_r": 24, "n_u": 22, "mu": 23.62, "sd": 0.72, "xj": 0.052},
    ]

    pts = []  # list of dicts: {id, w, x, y, grp, dur}
    wave_indices = {i: [] for i in range(len(waves))}

    def _sample_dur(y_val):
        # Negative correlation: later clock time tends to shorter duration
        base = 8.45 - 0.36 * (y_val - 23.0) + rng.normal(0.0, 0.82)
        return float(np.clip(base, 5.85, 10.15))

    # Fixed landmark outliers matching reference visual silhouette
    landmarks = [
        # (wave_idx, x_offset, y, grp, dur)
        (0, 0.00, 24.51, "U", 6.95),
        (0, -0.05, 21.76, "R", 9.45),
        (0, -0.01, 21.56, "R", 9.00),
        (0, 0.03, 23.28, "U", 6.75),
        (1, -0.10, 25.24, "U", 7.35),
        (1, -0.08, 23.86, "U", 8.05),
        (1, 0.00, 21.45, "U", 9.65),
        (1, 0.03, 21.60, "R", 9.75),
        (1, 0.02, 21.88, "R", 9.70),
        (2, -0.05, 24.47, "U", 6.65),
        (2, 0.01, 24.81, "R", 6.85),
        (2, 0.04, 24.19, "R", 7.15),
        (2, -0.04, 22.46, "U", 8.80),
        (2, 0.03, 22.49, "U", 9.05),
        (3, 0.00, 25.69, "R", 7.60),
        (3, 0.06, 25.56, "R", 7.75),
        (3, -0.03, 24.24, "R", 8.95),
        (3, 0.06, 24.46, "R", 8.75),
        (3, -0.02, 24.05, "R", 7.05),
        (3, 0.04, 21.68, "R", 9.10),
        (4, -0.08, 24.87, "U", 8.05),
        (4, -0.04, 24.46, "U", 7.65),
        (4, 0.09, 24.26, "U", 8.90),
        (4, -0.02, 21.97, "U", 8.35),
        (4, -0.01, 22.31, "U", 6.90),
        (5, -0.05, 24.68, "U", 6.35),
        (5, 0.05, 24.48, "U", 8.15),
        (5, -0.02, 24.11, "U", 7.65),
        (6, 0.02, 26.75, "U", 8.20),
        (6, 0.12, 26.62, "U", 7.10),
        (6, 0.04, 25.90, "U", 8.05),
        (6, 0.02, 21.74, "R", 9.25),
        (6, 0.04, 21.86, "R", 9.05),
        (7, 0.06, 26.97, "R", 7.05),
        (7, 0.06, 25.88, "R", 7.50),
        (7, 0.05, 25.73, "R", 7.55),
        (7, 0.07, 25.58, "R", 7.45),
        (7, -0.04, 25.46, "U", 6.65),
        (7, -0.04, 25.22, "R", 7.20),
        (8, -0.01, 26.31, "R", 8.10),
        (8, -0.01, 25.51, "U", 9.10),
        (8, 0.08, 25.45, "U", 8.60),
        (8, -0.01, 21.69, "R", 9.15),
        (9, -0.06, 26.39, "R", 7.05),
        (9, 0.06, 26.21, "U", 7.00),
        (9, -0.03, 25.51, "R", 7.60),
        (9, -0.02, 25.46, "R", 8.15),
        (9, 0.00, 24.82, "U", 6.20),
        (9, 0.01, 24.69, "U", 6.25),
        (9, 0.00, 22.13, "R", 7.95),
    ]

    for w_idx, x_off, y_val, grp, dur in landmarks:
        p = {
            "w": w_idx,
            "x": waves[w_idx]["x"] + x_off,
            "y": y_val,
            "grp": grp,
            "dur": dur,
        }
        wave_indices[w_idx].append(len(pts))
        pts.append(p)

    # Count how many of each group are already added per wave and fill the rest
    for w_idx, w in enumerate(waves):
        cur_r = sum(1 for i in wave_indices[w_idx] if pts[i]["grp"] == "R")
        cur_u = sum(1 for i in wave_indices[w_idx] if pts[i]["grp"] == "U")
        need_r = max(0, w["n_r"] - cur_r)
        need_u = max(0, w["n_u"] - cur_u)

        for grp, n_need in (("R", need_r), ("U", need_u)):
            for _ in range(n_need):
                y_val = float(rng.normal(w["mu"], w["sd"]))
                # slight skewness toward late onset in 2023-2024
                if w_idx >= 6 and rng.random() < 0.22:
                    y_val += float(rng.uniform(0.35, 1.35))
                y_val = float(np.clip(y_val, 21.65, 25.15 if w_idx < 6 else 25.45))
                # slight horizontal spread with mild clustering by group
                grp_shift = -0.012 if grp == "R" else 0.012
                x_val = w["x"] + grp_shift + float(rng.uniform(-w["xj"], w["xj"]))
                # keep late 2023-2024 softly warmer in duration
                dur = _sample_dur(y_val)
                if w_idx in (7, 9) and rng.random() < 0.25:
                    dur = float(np.clip(dur - rng.uniform(0.15, 0.55), 6.25, 9.8))
                if w_idx == 3 and rng.random() < 0.35:
                    dur = float(np.clip(dur + rng.uniform(0.2, 0.65), 6.5, 9.9))
                p = {
                    "w": w_idx,
                    "x": x_val,
                    "y": y_val,
                    "grp": grp,
                    "dur": dur,
                }
                wave_indices[w_idx].append(len(pts))
                pts.append(p)

    # Build paired longitudinal line segments
    edges = []

    def _connect_waves(w1, w2, n_links, max_dy=1.15, bias_close=True):
        idx1 = list(wave_indices[w1])
        idx2 = list(wave_indices[w2])
        rng.shuffle(idx1)
        used2 = set()
        made = 0
        for i1 in idx1:
            if made >= n_links:
                break
            p1 = pts[i1]
            cands = [i2 for i2 in idx2 if i2 not in used2]
            if not cands:
                break
            if bias_close:
                cands.sort(key=lambda i2: abs(pts[i2]["y"] - p1["y"]) + rng.uniform(0, 0.45))
                pick = cands[0]
                if abs(pts[pick]["y"] - p1["y"]) <= max_dy:
                    edges.append((i1, pick))
                    used2.add(pick)
                    made += 1
            else:
                pick = int(rng.choice(cands))
                edges.append((i1, pick))
                used2.add(pick)
                made += 1

    # Explicit signature cross-panel lines mirroring reference geometry
    edges.append((0, 25))   # 2012.9 sq 0.51 -> 2018.88 red sq 0.68-ish (horizontal!)
    # Find landmark indices cleanly
    def _find_nearest(w_idx, target_y):
        return min(wave_indices[w_idx], key=lambda i: abs(pts[i]["y"] - target_y))

    edges.append((_find_nearest(0, 24.51), _find_nearest(4, 24.46)))
    edges.append((_find_nearest(5, 24.68), _find_nearest(6, 24.68)))
    edges.append((_find_nearest(5, 23.60), _find_nearest(6, 26.75)))
    edges.append((_find_nearest(6, 26.75), _find_nearest(7, 25.58)))
    edges.append((_find_nearest(6, 26.62), _find_nearest(7, 25.22)))
    edges.append((_find_nearest(7, 26.97), _find_nearest(8, 25.51)))
    edges.append((_find_nearest(8, 26.31), _find_nearest(9, 25.46)))
    edges.append((_find_nearest(2, 24.81), _find_nearest(3, 22.80)))
    edges.append((_find_nearest(2, 24.47), _find_nearest(5, 24.48)))
    edges.append((_find_nearest(3, 22.40), _find_nearest(4, 24.87)))
    edges.append((_find_nearest(0, 21.56), _find_nearest(3, 22.10)))
    edges.append((_find_nearest(1, 21.60), _find_nearest(3, 22.25)))
    edges.append((_find_nearest(0, 22.20), _find_nearest(3, 22.60)))
    edges.append((_find_nearest(8, 21.69), _find_nearest(9, 22.13)))
    edges.append((_find_nearest(6, 21.74), _find_nearest(7, 22.70)))

    # Early waves: a few mild cross-links
    _connect_waves(0, 1, 13, max_dy=0.95)
    _connect_waves(0, 2, 4, max_dy=0.80)
    _connect_waves(0, 3, 5, max_dy=0.85)
    _connect_waves(1, 2, 5, max_dy=1.05)
    _connect_waves(1, 3, 7, max_dy=0.90)
    _connect_waves(2, 3, 3, max_dy=0.95)
    _connect_waves(3, 4, 14, max_dy=1.05)
    _connect_waves(3, 5, 9, max_dy=1.05)
    _connect_waves(4, 5, 11, max_dy=1.00)

    # Long crossing lines spanning 2019-2023 gap (subtle upward fan as in reference)
    def _connect_fan(w1, w2, n_links, shift_y=0.55, max_dy=1.35):
        idx1 = [i for i in wave_indices[w1] if 22.0 <= pts[i]["y"] <= 23.9]
        idx2 = [i for i in wave_indices[w2] if 22.3 <= pts[i]["y"] <= 25.0]
        rng.shuffle(idx1)
        used2 = set()
        made = 0
        for i1 in idx1:
            if made >= n_links:
                break
            p1 = pts[i1]
            cands = [i2 for i2 in idx2 if i2 not in used2]
            if not cands:
                break
            target = p1["y"] + shift_y
            cands.sort(key=lambda i2: abs(pts[i2]["y"] - target) + rng.uniform(0, 0.35))
            pick = cands[0]
            if abs(pts[pick]["y"] - target) <= max_dy:
                edges.append((i1, pick))
                used2.add(pick)
                made += 1

    _connect_fan(3, 6, 5, shift_y=0.55, max_dy=1.15)
    _connect_fan(3, 7, 4, shift_y=0.70, max_dy=1.20)
    _connect_fan(4, 6, 4, shift_y=0.45, max_dy=1.15)
    _connect_fan(4, 7, 3, shift_y=0.65, max_dy=1.25)
    _connect_fan(5, 6, 9, shift_y=0.45, max_dy=1.15)
    _connect_fan(5, 7, 7, shift_y=0.60, max_dy=1.20)
    _connect_fan(5, 8, 4, shift_y=0.55, max_dy=1.25)
    _connect_fan(1, 6, 2, shift_y=0.65, max_dy=1.10)

    # Recent 2023-2024 dense internal links
    _connect_waves(6, 7, 18, max_dy=1.15)
    _connect_waves(6, 8, 8, max_dy=1.25)
    _connect_waves(7, 8, 22, max_dy=1.15)
    _connect_waves(7, 9, 10, max_dy=1.30)
    _connect_waves(8, 9, 24, max_dy=1.15)

    return pts, edges


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, line_color, line_alpha, edge_color, spine_color, grid_color, is_recolor = (
        _resolve_style()
    )
    pts, edges = _build_synthetic_data()

    # Exact aspect ratio of reference (3046 x 1392 = 2.1882)
    fig = plt.figure(figsize=(12.0, 5.484), dpi=240, facecolor="#FFFFFF")

    # Exact plot box fractions measured from reference
    ax = fig.add_axes([0.076, 0.136, 0.779, 0.781], facecolor="#FFFFFF")

    # Gridlines: major vertical at integer years, major+minor horizontal every 0.5 h
    ax.set_axisbelow(True)
    xticks = list(range(2013, 2025))
    yticks_major = [22, 23, 24, 25, 26, 27]
    yticks_minor = [21.5, 22.5, 23.5, 24.5, 25.5, 26.5]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(y) for y in xticks], fontsize=11.5, color="#333333")
    ax.set_yticks(yticks_major)
    ax.set_yticklabels(["22", "23", "0", "1", "2", "3"], fontsize=11.5, color="#333333")
    ax.set_yticks(yticks_minor, minor=True)

    ax.grid(which="major", axis="both", color=grid_color, linewidth=0.85, linestyle="-")
    ax.grid(which="minor", axis="y", color="#EDEDED", linewidth=0.68, linestyle="-")
    ax.tick_params(which="minor", left=False, bottom=False)
    ax.tick_params(
        which="major",
        axis="both",
        length=3.5,
        width=0.75,
        color=spine_color,
        direction="out",
        pad=4.5,
    )

    # Box frame (ggplot2 theme_bw style)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(spine_color)
        spine.set_linewidth(0.85)

    # Plot limits matching reference spacing around 2013..2024 and 22..3
    ax.set_xlim(2012.30, 2025.55)
    ax.set_ylim(21.24, 27.32)

    # Draw paired longitudinal connecting lines behind markers
    for i1, i2 in edges:
        p1, p2 = pts[i1], pts[i2]
        ax.plot(
            [p1["x"], p2["x"]],
            [p1["y"], p2["y"]],
            color=line_color,
            linewidth=0.68,
            alpha=line_alpha,
            solid_capstyle="round",
            zorder=2,
        )

    # Normalize duration for colormap (5.55 to 10.30 matches colorbar padding around 6..10)
    norm = mcolors.Normalize(vmin=5.55, vmax=10.30)

    # Plot markers separated by group (circle = 外围组, square = 核心组)
    # Shuffle slightly so overlapping circles and squares interleave naturally
    rng_order = np.random.default_rng(19)
    order = rng_order.permutation(len(pts))
    for grp, marker, size in (("R", "o", 46), ("U", "s", 40)):
        sel = [pts[i] for i in order if pts[i]["grp"] == grp]
        xs = np.array([p["x"] for p in sel])
        ys = np.array([p["y"] for p in sel])
        ds = np.array([p["dur"] for p in sel])
        ax.scatter(
            xs,
            ys,
            s=size,
            c=ds,
            cmap=cmap,
            norm=norm,
            marker=marker,
            edgecolors=edge_color,
            linewidths=0.62,
            alpha=1.0,
            zorder=3,
        )

    # Axis labels (desensitized neutral Chinese terminology)
    ax.set_xlabel("年份", fontsize=14, color="#111111", labelpad=7)
    ax.set_ylabel("启动时刻 (时钟时间)", fontsize=14, color="#111111", labelpad=8)

    # Panel label B at top-left outside box
    fig.text(
        0.020,
        0.958,
        "B",
        fontsize=16.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )

    # Legend 1: Group (组别)
    legend_handles = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor="none",
            markeredgecolor="#222222",
            markeredgewidth=0.95,
            markersize=6.6,
            label="外围组",
        ),
        Line2D(
            [0], [0],
            marker="s",
            color="none",
            markerfacecolor="none",
            markeredgecolor="#222222",
            markeredgewidth=0.95,
            markersize=6.2,
            label="核心组",
        ),
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="组别",
        loc="upper left",
        bbox_to_anchor=(0.866, 0.728),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.45,
        borderaxespad=0.0,
        fontsize=11.5,
        title_fontsize=13.5,
    )
    leg._legend_box.align = "left"
    leg.get_title().set_color("#111111")

    # Legend 2: Colorbar (持续时长 (h)) positioned to match reference exactly
    cax = fig.add_axes([0.871, 0.320, 0.017, 0.187])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="vertical")
    cbar.outline.set_visible(False)
    cbar.set_ticks([6, 7, 8, 9, 10])
    cbar.set_ticklabels(["6", "7", "8", "9", "10"])
    cbar.ax.tick_params(
        axis="y",
        which="major",
        length=0,
        pad=5.5,
        labelsize=11.5,
        colors="#111111",
    )
    # White inward tick marks on both left and right edges (ggplot2 guide_colorbar style)
    for tv in [6, 7, 8, 9, 10]:
        cax.plot([0.0, 0.22], [tv, tv], color="#FFFFFF", linewidth=0.95, transform=cax.get_yaxis_transform(), clip_on=False)
        cax.plot([0.78, 1.0], [tv, tv], color="#FFFFFF", linewidth=0.95, transform=cax.get_yaxis_transform(), clip_on=False)

    fig.text(
        0.871,
        0.526,
        "持续时长 (h)",
        fontsize=13.5,
        color="#111111",
        ha="left",
        va="bottom",
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
