# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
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


def _resolve_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        colors = get_palette("auto")
        if colors and len(colors) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("nma_recolor", colors, N=256)
    return plt.get_cmap("viridis")


def _build_grid():
    # 37 frequency bins (~0.10 MHz) x 30 power bins (~0.10 dBm)
    nx, ny = 37, 30
    x_edges = np.linspace(595.20, 598.90, nx + 1)
    y_edges = np.linspace(-119.70, -116.70, ny + 1)
    xc = 0.5 * (x_edges[:-1] + x_edges[1:])
    yc = 0.5 * (y_edges[:-1] + y_edges[1:])
    X, Y = np.meshgrid(xc, yc)

    # Exact stepped sweep mask (bottom-left and top-right cutouts)
    mask = np.zeros_like(X, dtype=bool)
    mask |= (Y < -117.92) & (X < 595.95)
    mask |= (Y < -118.70) & (X < 596.95)
    mask |= (Y > -116.94) & (X > 597.15)
    mask |= (Y > -117.34) & (X > 597.95)
    return x_edges, y_edges, X, Y, mask


def _synthesize_fields(X, Y, mask):
    rng = np.random.default_rng(42)

    # Nonlinear resonance trajectory passing through reference marker (596.90, -117.50)
    dp = Y + 117.50
    f0 = 596.90 - 1.98 * dp - 0.14 * (dp ** 2)
    df = X - f0

    # Local linewidth broadens as probe power decreases
    sigma = 0.10 + 0.52 * np.clip((-116.70 - Y) / 3.0, 0.0, 1.0) ** 1.15
    # Slight asymmetry in the resonance profile
    skew_df = np.where(df < 0, df * 1.18, df * 0.90)
    ridge_gauss = np.exp(-0.5 * (skew_df / sigma) ** 2)

    # --- Panel a: Responsivity (0 - 1.35 mV aW^-1) ---
    # Sharp bright yellow peak concentrated at 595.8-596.4, -117.05 to -117.30;
    # drops smoothly to teal-green (~0.70) at the red cross (596.90, -117.50).
    amp_env = (
        1.15 * np.exp(-0.5 * ((Y + 117.13) / 0.28) ** 2)
        + 0.42 * np.exp(-0.5 * ((Y + 117.56) / 0.48) ** 2)
        + 0.16 * np.exp(-0.5 * ((Y + 118.25) / 0.85) ** 2)
    )
    # Attenuate the very top-left corner along the ridge so it stays cool blue-teal
    top_left_roll = 1.0 - 0.58 * np.clip((Y + 116.92) / 0.24, 0.0, 1.0)
    a_bg = 0.065 + 0.060 * np.exp(-0.5 * ((df / (sigma * 2.8)) ** 2))
    a_bg += 0.045 * np.clip((X - 597.5) / 1.4, 0.0, 1.0) * np.clip((-117.5 - Y) / 2.2, 0.0, 1.0)
    data_a = a_bg + amp_env * top_left_roll * ridge_gauss
    # Narrow bright yellow segment just upper-left of the red cross
    bright_seg = np.exp(-0.5 * ((df - 0.01) / 0.085) ** 2) * np.exp(-0.5 * ((Y + 117.16) / 0.16) ** 2)
    data_a += 0.34 * bright_seg
    data_a += rng.normal(0.0, 0.012, size=X.shape)
    data_a = np.clip(data_a, 0.02, 1.35)
    data_a[mask] = np.nan

    # --- Panel b: Thermal time constant (log scale, 0.01 - 2.0 ms) ---
    # Bright yellow-green core in upper-left (Y > -117.25); gentle broad green glow elsewhere
    log_tau_bg = -0.70 + 0.18 * np.exp(-0.5 * ((X - 598.1) / 0.90) ** 2) * np.exp(-0.5 * ((Y + 118.4) / 1.10) ** 2)
    log_tau_bg -= 0.22 * np.clip((Y + 117.22) / 0.52, 0.0, 1.0) * np.clip((X - 596.8) / 1.2, 0.0, 1.0)
    log_tau_bg -= 0.14 * np.exp(-0.5 * ((X - 596.4) / 0.52) ** 2) * np.exp(-0.5 * ((Y + 118.3) / 0.52) ** 2)
    ridge_tau = 0.56 * np.exp(-0.5 * ((skew_df / (sigma * 1.65)) ** 2))
    ridge_tau *= (0.36 + 0.64 * np.clip((Y + 118.6) / 1.9, 0.0, 1.0))
    # Bright yellow core concentrated strictly in upper-left ridge (above -117.3)
    ul_core = 0.52 * np.exp(-0.5 * ((Y + 116.96) / 0.22) ** 2) * np.exp(-0.5 * ((df / 0.26) ** 2))
    log10_tau = log_tau_bg + ridge_tau + ul_core + rng.normal(0.0, 0.068, size=X.shape)
    log10_tau += 0.16 * np.exp(-0.5 * ((X - 597.8) / 0.60) ** 2) * np.exp(-0.5 * ((Y + 119.3) / 0.50) ** 2)
    data_b = np.clip(10.0 ** log10_tau, 0.012, 2.0)
    data_b[mask] = np.nan

    # --- Panel c: Average NEP (40 - 150 zW/sqrt(Hz)) ---
    # Deep minimum valley along the lower/middle ridge; elevated at left/lower-left valid boundary
    c_base = 73.0
    c_valley = -22.0 * np.exp(-0.5 * (((df - 0.14) / (sigma * 1.22)) ** 2)) * (
        0.52 + 0.48 * np.exp(-0.5 * ((Y + 117.72) / 0.85) ** 2)
    )
    c_right_dip = -10.0 * np.exp(-0.5 * ((X - 598.45) / 0.55) ** 2) * np.exp(-0.5 * ((Y + 118.0) / 0.75) ** 2)
    c_left_wall = 32.0 * np.exp(-0.5 * ((X - 595.55) / 0.52) ** 2) * np.exp(-0.5 * ((Y + 117.65) / 0.42) ** 2)
    c_bl_wall = 28.0 * np.exp(-0.5 * ((X - 596.22) / 0.40) ** 2) * np.exp(-0.5 * ((Y + 118.42) / 0.42) ** 2)
    c_bot_band = 22.0 * np.exp(-0.5 * ((X - 597.35) / 0.50) ** 2) * np.exp(-0.5 * ((Y + 119.35) / 0.42) ** 2)
    c_tr_band = 16.0 * np.exp(-0.5 * ((X - 597.45) / 0.65) ** 2) * np.exp(-0.5 * ((Y + 117.15) / 0.32) ** 2)
    data_c = c_base + c_valley + c_right_dip + c_left_wall + c_bl_wall + c_bot_band + c_tr_band
    spike_mask = (Y > -117.16) & (X < 596.05) & (np.abs(df) < 0.13)
    spikes_c = np.where(spike_mask & (rng.random(X.shape) < 0.42), rng.uniform(48.0, 82.0, X.shape), 0.0)
    data_c += spikes_c + rng.normal(0.0, 5.4, size=X.shape)
    data_c = np.clip(data_c, 42.0, 150.0)
    data_c[mask] = np.nan

    # --- Panel d: Energy resolution estimate (0.8 - 4.0 zJ) ---
    d_base = 1.66
    d_valley = -0.66 * np.exp(-0.5 * (((df - 0.10) / (sigma * 1.18)) ** 2)) * (
        0.52 + 0.45 * np.exp(-0.5 * ((Y + 117.55) / 0.78) ** 2)
    )
    d_top_dark = -0.48 * np.exp(-0.5 * ((X - 596.65) / 0.60) ** 2) * np.exp(-0.5 * ((Y + 116.85) / 0.32) ** 2)
    d_right_dip = -0.38 * np.exp(-0.5 * ((X - 598.45) / 0.55) ** 2) * np.exp(-0.5 * ((Y + 117.95) / 0.78) ** 2)
    d_left_wall = 0.84 * np.exp(-0.5 * ((X - 595.55) / 0.52) ** 2) * np.exp(-0.5 * ((Y + 117.65) / 0.42) ** 2)
    d_bl_wall = 0.88 * np.exp(-0.5 * ((X - 596.22) / 0.40) ** 2) * np.exp(-0.5 * ((Y + 118.42) / 0.42) ** 2)
    d_bot_band = 0.64 * np.exp(-0.5 * ((X - 597.35) / 0.50) ** 2) * np.exp(-0.5 * ((Y + 119.35) / 0.42) ** 2)
    d_tr_band = 0.18 * np.exp(-0.5 * ((X - 597.65) / 0.60) ** 2) * np.exp(-0.5 * ((Y + 117.18) / 0.32) ** 2)
    data_d = d_base + d_valley + d_top_dark + d_right_dip + d_left_wall + d_bl_wall + d_bot_band + d_tr_band
    spikes_d = np.where(spike_mask & (rng.random(X.shape) < 0.42), rng.uniform(1.15, 2.35, X.shape), 0.0)
    data_d += spikes_d + rng.normal(0.0, 0.15, size=X.shape)
    data_d = np.clip(data_d, 0.80, 4.00)
    data_d[mask] = np.nan

    return data_a, data_b, data_c, data_d


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap().copy()
    cmap.set_bad(color="#FFFFFF")

    x_edges, y_edges, X, Y, mask = _build_grid()
    data_a, data_b, data_c, data_d = _synthesize_fields(X, Y, mask)

    # Match reference image aspect ratio (759x809, AR=0.938)
    fig = plt.figure(figsize=(7.59, 8.09), dpi=240, facecolor="#FFFFFF")

    # Precise manual subplot rectangles to preserve exact margins, label space, and cell aspect
    left_m, right_m = 0.088, 0.985
    bot_m, top_m = 0.056, 0.986
    h_gap = 0.100
    v_gap = 0.072
    w_ax = (right_m - left_m - h_gap) / 2.0
    h_ax = (top_m - bot_m - v_gap) / 2.0

    rects = [
        [left_m, bot_m + h_ax + v_gap, w_ax, h_ax],            # a
        [left_m + w_ax + h_gap, bot_m + h_ax + v_gap, w_ax, h_ax],  # b
        [left_m, bot_m, w_ax, h_ax],                           # c
        [left_m + w_ax + h_gap, bot_m, w_ax, h_ax],            # d
    ]

    panels = [
        {
            "label": "a",
            "data": data_a,
            "norm": mcolors.Normalize(vmin=0.0, vmax=1.35),
            "cb_title": "响应度\n($\\mathrm{mV\\,aW^{-1}}$)",
            "cb_ticks": [0.0, 0.5, 1.0],
            "cb_tick_labels": ["0", "0.5", "1.0"],
            "is_log": False,
        },
        {
            "label": "b",
            "data": data_b,
            "norm": mcolors.LogNorm(vmin=0.01, vmax=2.0),
            "cb_title": "热时间常数\n(ms)",
            "cb_ticks": [0.01, 0.1, 1.0],
            "cb_tick_labels": ["0.01", "0.1", "1"],
            "is_log": True,
        },
        {
            "label": "c",
            "data": data_c,
            "norm": mcolors.Normalize(vmin=40.0, vmax=150.0),
            "cb_title": "平均等效噪声功率\n($\\mathrm{zW/\\sqrt{Hz}}$)",
            "cb_ticks": [50.0, 100.0, 150.0],
            "cb_tick_labels": ["50", "100", "150"],
            "is_log": False,
        },
        {
            "label": "d",
            "data": data_d,
            "norm": mcolors.Normalize(vmin=0.8, vmax=4.0),
            "cb_title": "能量分辨率估计\n(zJ)",
            "cb_ticks": [1.0, 2.0, 3.0, 4.0],
            "cb_tick_labels": ["1", "2", "3", "4"],
            "is_log": False,
        },
    ]

    marker_x, marker_y = 596.90, -117.50
    x_ticks = [596, 597, 598]
    y_ticks = [-117.0, -117.5, -118.0, -118.5, -119.0, -119.5]

    for rect, cfg in zip(rects, panels):
        ax = fig.add_axes(rect)
        ax.set_facecolor("#FFFFFF")

        pcm = ax.pcolormesh(
            x_edges,
            y_edges,
            cfg["data"],
            cmap=cmap,
            norm=cfg["norm"],
            shading="flat",
            edgecolors="none",
            rasterized=True,
        )

        # Reference operating-point cross marker
        ax.plot(
            marker_x,
            marker_y,
            marker="x",
            color="#E5261A",
            markersize=8.2,
            markeredgewidth=1.75,
            linestyle="none",
            zorder=5,
        )

        ax.set_xlim(x_edges[0], x_edges[-1])
        ax.set_ylim(y_edges[0], y_edges[-1])
        ax.set_xticks(x_ticks)
        ax.set_xticklabels([str(t) for t in x_ticks], fontsize=8.4, color="#1A1A1A")
        ax.set_yticks(y_ticks)
        ax.set_yticklabels([f"{t:.1f}" for t in y_ticks], fontsize=8.4, color="#1A1A1A")

        ax.set_xlabel("探测频率 (MHz)", fontsize=9.2, color="#1A1A1A", labelpad=4.0)
        ax.set_ylabel("探测功率 (dBm)", fontsize=9.2, color="#1A1A1A", labelpad=4.0)

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=3.2,
            width=0.65,
            color="#2B2B2B",
            top=False,
            right=False,
            pad=3.0,
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#2B2B2B")
        ax.spines["left"].set_linewidth(0.65)
        ax.spines["bottom"].set_color("#2B2B2B")
        ax.spines["bottom"].set_linewidth(0.65)

        # Panel identifier aligned cleanly outside top-left
        fig.text(
            rect[0] - 0.080,
            rect[1] + rect[3] + 0.002,
            cfg["label"],
            fontsize=11.5,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="top",
        )

        # Inset horizontal colorbar positioned neatly inside bottom-left white cutout
        cax = ax.inset_axes([0.080, 0.032, 0.340, 0.032])
        cb = fig.colorbar(pcm, cax=cax, orientation="horizontal")
        cb.outline.set_edgecolor("#2B2B2B")
        cb.outline.set_linewidth(0.60)
        cax.xaxis.set_ticks_position("top")
        cax.xaxis.set_label_position("top")
        cb.set_ticks(cfg["cb_ticks"])
        cb.set_ticklabels(cfg["cb_tick_labels"])
        cax.tick_params(
            axis="x",
            which="major",
            direction="out",
            top=True,
            bottom=False,
            labeltop=True,
            labelbottom=False,
            length=2.2,
            width=0.55,
            color="#2B2B2B",
            labelsize=7.8,
            pad=2.0,
        )
        if cfg["is_log"]:
            cax.tick_params(
                axis="x",
                which="minor",
                direction="out",
                top=True,
                bottom=False,
                length=1.4,
                width=0.45,
                color="#2B2B2B",
            )
        else:
            cax.minorticks_off()

        cax.set_title(
            cfg["cb_title"],
            fontsize=8.2,
            color="#1A1A1A",
            pad=15.0,
            linespacing=1.22,
        )

    # Invisible corner anchors to guarantee exact exported canvas aspect ratio
    fig.text(0.001, 0.001, " ", fontsize=1, alpha=0.0)
    fig.text(0.999, 0.999, " ", fontsize=1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
