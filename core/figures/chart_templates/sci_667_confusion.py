# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _build_colormaps():
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if cmap_override:
        base_cmap = plt.get_cmap(cmap_override)
        return base_cmap, base_cmap

    if pal_override:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = pal + ["#2A9D8F", "#E9C46A", "#F4A261", "#E76F51"]
        dist_cmap = LinearSegmentedColormap.from_list("nma_dist_override", pal[:6])
        conf_cmap = LinearSegmentedColormap.from_list(
            "nma_conf_override", [pal[0], pal[min(1, len(pal) - 1)], pal[min(2, len(pal) - 1)], "#FFFFFF"]
        )
        return dist_cmap, conf_cmap

    parula_stops = [
        (0.00, "#2F1485"),
        (0.12, "#3D3193"),
        (0.24, "#45459D"),
        (0.35, "#4B6CB1"),
        (0.45, "#4CA1CA"),
        (0.52, "#49B69F"),
        (0.60, "#59B76B"),
        (0.70, "#88C829"),
        (0.80, "#D9B80B"),
        (0.88, "#F8B218"),
        (1.00, "#EEF619"),
    ]
    dist_cmap = LinearSegmentedColormap.from_list("neuron_parula", parula_stops, N=256)

    hot_stops = [
        (0.00, "#0B0504"),
        (0.20, "#6E0200"),
        (0.40, "#DD0C00"),
        (0.60, "#FF6E00"),
        (0.80, "#F8F018"),
        (1.00, "#FFFFF2"),
    ]
    conf_cmap = LinearSegmentedColormap.from_list("neuron_hot", hot_stops, N=256)
    return dist_cmap, conf_cmap


def _make_data():
    rng = np.random.default_rng(20260667)

    # Panel A: 5x5 distance matrix (system S1)
    mat_a = np.array([
        [ 0.2, 23.0, 27.5, 34.8, 30.8],
        [23.0,  0.1, 27.2, 38.8, 38.9],
        [27.5, 27.2,  0.2, 32.0, 37.8],
        [34.8, 38.8, 32.0,  0.3, 19.8],
        [30.8, 38.9, 37.8, 19.8,  0.2],
    ], dtype=float)

    # Panel B: 5x5 distance matrix (system S2)
    mat_b = np.array([
        [ 0.2, 29.8, 29.0, 33.4, 33.0],
        [29.8,  0.1, 26.2, 33.5, 33.6],
        [29.0, 26.2,  0.3, 30.0, 29.8],
        [33.4, 33.5, 30.0,  0.4, 29.5],
        [30.0, 33.6, 32.9, 29.5,  0.2],
    ], dtype=float)

    # Panel C: 12x12 confusion matrix (system S1, moderate accuracy)
    mat_c = rng.uniform(0.5, 5.8, size=(12, 12))
    # Slightly elevated confusion across adjacent pairs and later channels
    for p in range(0, 12, 2):
        mat_c[p, p + 1] += rng.uniform(5.0, 9.5)
        mat_c[p + 1, p] += rng.uniform(5.0, 9.5)
    # Prominent top-left pair cross-talk
    mat_c[0, 1] = 28.5
    mat_c[1, 0] = 31.0
    # Mild secondary block structure
    mat_c[8:12, 8:12] += rng.uniform(1.5, 5.5, size=(4, 4))
    mat_c[2:6, 2:6] += rng.uniform(0.8, 3.0, size=(4, 4))
    diag_c = np.array([34.0, 42.5, 22.0, 18.5, 24.5, 23.0, 21.0, 29.0, 18.0, 26.0, 20.5, 22.5])
    np.fill_diagonal(mat_c, diag_c)
    # Normalize slight variation to look authentic
    mat_c = np.clip(mat_c, 0.0, 100.0)

    # Panel D: 12x12 confusion matrix (system S2, high diagonal accuracy)
    mat_d = rng.uniform(0.2, 2.8, size=(12, 12))
    for p in range(0, 12, 2):
        mat_d[p, p + 1] += rng.uniform(2.5, 5.5)
        mat_d[p + 1, p] += rng.uniform(2.5, 5.5)
    mat_d[0, 1] = 11.5
    mat_d[1, 0] = 12.8
    mat_d[8, 9] = 9.5
    mat_d[9, 8] = 10.5
    mat_d[10, 11] = 7.0
    mat_d[11, 10] = 6.5
    diag_d = np.array([82.0, 79.0, 81.0, 84.0, 80.5, 78.5, 77.5, 83.0, 68.5, 70.0, 76.5, 81.5])
    np.fill_diagonal(mat_d, diag_d)
    mat_d = np.clip(mat_d, 0.0, 100.0)

    # Panel E: 5x5 direction state confusion matrix (system S1, near-perfect)
    mat_e = rng.uniform(0.3, 1.8, size=(5, 5))
    diag_e = np.array([97.5, 96.8, 98.2, 95.8, 97.6])
    np.fill_diagonal(mat_e, diag_e)
    mat_e = np.clip(mat_e, 0.0, 100.0)

    # Panel F: 5x5 direction state confusion matrix (system S2, high accuracy)
    mat_f = rng.uniform(0.4, 2.6, size=(5, 5))
    mat_f[1, 0] = 3.8
    mat_f[0, 1] = 3.2
    mat_f[2, 1] = 2.8
    mat_f[3, 4] = 2.5
    diag_f = np.array([84.0, 82.5, 85.0, 91.5, 86.0])
    np.fill_diagonal(mat_f, diag_f)
    mat_f = np.clip(mat_f, 0.0, 100.0)

    return mat_a, mat_b, mat_c, mat_d, mat_e, mat_f


def _style_box(ax, lw=0.9):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(lw)
        sp.set_color("#111111")


def main():
    dist_cmap, conf_cmap = _build_colormaps()
    mat_a, mat_b, mat_c, mat_d, mat_e, mat_f = _make_data()

    # Exact aspect ratio match to reference (2917 x 1916 -> AR = 1.5224)
    fig = plt.figure(figsize=(12.18, 8.00), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches='tight'
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    pos_labels = ["位点 1", "位点 2", "位点 3", "位点 4", "位点 5"]
    ch_labels = ["M1", "M2", "A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2", "E1", "E2"]
    dir_labels = ["1", "2", "3", "4", "5"]

    # Panel coordinates: [left, bottom, width, height]
    # Carefully balanced across 2 rows x 3 columns with square heatmaps
    specs = [
        # (key, letter, letter_xy, ax_rect, cb_rect, data, cmap, vmin, vmax, title,
        #  xlabels, ylabel, xlabel, cb_ticks, cb_label, xtick_fs, ytick_fs, xrot, cb_fs)
        (
            "A", "A", (0.006, 0.908),
            [0.064, 0.590, 0.194, 0.296], [0.268, 0.590, 0.017, 0.296],
            mat_a, dist_cmap, 0.0, 39.5, "子系统 S1",
            pos_labels, "响应 1", "响应 2", [0, 5, 10, 15, 20, 25, 30, 35], "距离",
            9.0, 9.0, 0, 9.2,
        ),
        (
            "B", "B", (0.006, 0.415),
            [0.064, 0.098, 0.194, 0.296], [0.268, 0.098, 0.017, 0.296],
            mat_b, dist_cmap, 0.0, 34.0, "子系统 S2",
            pos_labels, "响应 1", "响应 2", [0, 5, 10, 15, 20, 25, 30], "距离",
            9.0, 9.0, 22, 9.2,
        ),
        (
            "C", "C", (0.330, 0.908),
            [0.386, 0.584, 0.196, 0.298], [0.592, 0.584, 0.021, 0.298],
            mat_c, conf_cmap, 0.0, 100.0, "子系统 S1\n通道类别",
            ch_labels, "真实类别", "预测类别", [0, 20, 40, 60, 80, 100], "准确率 (%)",
            7.8, 9.0, 0, 11.2,
        ),
        (
            "D", "D", (0.330, 0.415),
            [0.386, 0.092, 0.196, 0.298], [0.592, 0.092, 0.021, 0.298],
            mat_d, conf_cmap, 0.0, 100.0, "子系统 S2\n通道类别",
            ch_labels, "真实类别", "预测类别", [0, 20, 40, 60, 80, 100], "准确率 (%)",
            7.8, 9.0, 0, 11.2,
        ),
        (
            "E", "E", (0.684, 0.908),
            [0.730, 0.592, 0.190, 0.290], [0.930, 0.592, 0.021, 0.290],
            mat_e, conf_cmap, 0.0, 100.0, "子系统 S1\n方向状态",
            dir_labels, "真实状态", "预测状态", [0, 20, 40, 60, 80, 100], "准确率 (%)",
            12.8, 12.8, 0, 11.2,
        ),
        (
            "F", "F", (0.684, 0.415),
            [0.730, 0.100, 0.190, 0.290], [0.930, 0.100, 0.021, 0.290],
            mat_f, conf_cmap, 0.0, 100.0, "子系统 S2\n方向状态",
            dir_labels, "真实状态", "预测状态", [0, 20, 40, 60, 80, 100], "准确率 (%)",
            12.8, 12.8, 0, 11.2,
        ),
    ]

    for (
        key, letter, (lx, ly), ax_rect, cb_rect, data, cmap, vmin, vmax, title,
        labels, ylabel, xlabel, cb_ticks, cb_label, xtick_fs, ytick_fs, xrot, cb_fs,
    ) in specs:
        ax = fig.add_axes(ax_rect)
        im = ax.imshow(
            data, cmap=cmap, vmin=vmin, vmax=vmax,
            interpolation="nearest", aspect="auto", origin="upper",
        )
        n = data.shape[0]
        ax.set_xticks(np.arange(n))
        ax.set_yticks(np.arange(n))
        if xrot > 0:
            ax.set_xticklabels(labels, fontsize=xtick_fs, rotation=xrot, ha="right", rotation_mode="anchor", color="#111111")
        else:
            ax.set_xticklabels(labels, fontsize=xtick_fs, color="#111111")
        ax.set_yticklabels(labels, fontsize=ytick_fs, color="#111111")

        tick_len = 2.6 if n == 12 else 3.2
        ax.tick_params(axis="both", which="major", length=tick_len, width=0.8, color="#111111", pad=3.0)

        label_pad_x = 11.0 if key in ("A", "C", "D") else (8.5 if key == "B" else 9.0)
        label_pad_y = 6.5 if key in ("A", "B") else (5.5 if key in ("C", "D") else 7.0)
        ax.set_xlabel(xlabel, fontsize=14.0, color="#111111", labelpad=label_pad_x)
        ax.set_ylabel(ylabel, fontsize=14.0, color="#111111", labelpad=label_pad_y)

        title_pad = 9.0 if "\n" not in title else 7.5
        ax.set_title(title, fontsize=14.8, fontweight="bold", color="#111111", pad=title_pad, linespacing=1.10)
        _style_box(ax, lw=0.95)

        cax = fig.add_axes(cb_rect)
        cbar = fig.colorbar(im, cax=cax)
        cbar.set_ticks(cb_ticks)
        cbar.ax.tick_params(labelsize=cb_fs, length=2.6, width=0.8, color="#111111", pad=3.0)
        cb_pad = 7.0 if key in ("A", "B") else 5.5
        cbar.set_label(cb_label, fontsize=13.8, color="#111111", labelpad=cb_pad)
        cbar.outline.set_linewidth(0.95)
        cbar.outline.set_edgecolor("#111111")

        fig.text(
            lx, ly, letter,
            fontsize=17.5, fontweight="bold", color="#111111",
            ha="left", va="center",
        )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
