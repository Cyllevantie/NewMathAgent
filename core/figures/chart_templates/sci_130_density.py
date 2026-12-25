# -*- coding: utf-8 -*-
"""
1:1 Replication of Nature Fig1 (03972_nature_Fig1.png):
垂直高度剖面演化曲线与多区域堆积面积分布复合面板
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
from matplotlib.patches import Patch
import numpy as np

# Compatible import of NewMathAgent palette utility
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict:
    """Default to exact original HEX colors; switch dynamically on NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS."""
    default = {
        # Panel a curves
        "obs": "#111111",
        "no_npf": "#FB07FD",
        "mech4": "#EE1C24",
        "best": "#0302FE",
        "mech11": "#00D8E6",
        "band": "#CECECE",
        # Panel b 11 stacked pathway classes
        "p_h2o_neu": "#000000",     # 双组分中性
        "p_h2o_ion": "#ED0A0A",     # 双组分离子
        "p_nh3_neu": "#A8A8A8",     # 三组分中性
        "p_nh3_ion": "#FB07FD",     # 三组分离子
        "p_hno3": "#FFF000",        # 多组分协同
        "p_org_neu": "#00EEFF",     # 有机中性
        "p_org_ion": "#FDA403",     # 有机离子
        "p_org_h2s": "#0302FE",     # 有机耦合
        "p_amine": "#10E800",       # 胺类耦合
        "p_iod_neu": "#6E30A0",     # 含氧酸中性
        "p_iod_ion": "#8B4513",     # 含氧酸离子
    }
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cus = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if (env_pal or env_cus) and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            def p(i: int) -> str:
                return pal[i % len(pal)]
            return {
                "obs": "#1F2937",
                "no_npf": p(2),
                "mech4": p(0),
                "best": p(1),
                "mech11": p(3),
                "band": "#D5D9DF",
                "p_h2o_neu": "#1F2937",
                "p_h2o_ion": p(0),
                "p_nh3_neu": "#B0B7C3",
                "p_nh3_ion": p(4),
                "p_hno3": p(5),
                "p_org_neu": p(3),
                "p_org_ion": p(2),
                "p_org_h2s": p(1),
                "p_amine": p(6),
                "p_iod_neu": p(7),
                "p_iod_ion": p(0),
            }
    return default


def _interp_jagged(z_fine: np.ndarray, pts: list[tuple[float, float]], jitter: np.ndarray | None = None) -> np.ndarray:
    zs = np.array([p[0] for p in pts], dtype=float)
    vs = np.array([p[1] for p in pts], dtype=float)
    y = np.interp(z_fine, zs, vs)
    if jitter is not None:
        y = y + jitter
    return np.clip(y, 0.0, 1.0)


def _normalize_stack(layers: list[np.ndarray]) -> list[np.ndarray]:
    arr = np.vstack([np.maximum(0.0, l) for l in layers])
    s = np.sum(arr, axis=0)
    s = np.where(s <= 1e-12, 1.0, s)
    return [arr[i] / s for i in range(arr.shape[0])]


def _build_panel_a_data() -> dict:
    # 27 altitude levels from 0 to 15 km matching original marker cadence
    z = np.array([
        0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5,
        5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.6, 9.2, 9.9,
        10.7, 11.4, 12.1, 12.7, 13.3, 14.0, 14.8
    ])
    obs_z = np.array([
        0.5, 1.1, 1.8, 2.4, 3.2, 3.9, 4.6, 5.2, 5.9, 6.6,
        7.3, 8.0, 8.7, 9.2, 9.8, 10.6, 11.3, 12.1, 12.6, 13.3, 14.1
    ])
    obs_x = np.array([
        1950, 2150, 1780, 1500, 1420, 1380, 1560, 2100, 1460, 2020,
        2950, 3680, 4850, 7820, 5600, 10250, 5750, 11750, 5580, 7250, 4800
    ])
    obs_lo = np.array([
        1400, 1500, 1250, 1100, 1050, 1020, 1120, 1350, 1050, 1250,
        1650, 1950, 2100, 3400, 2150, 3900, 2100, 3300, 2100, 2600, 1950
    ])
    obs_hi = np.array([
        2700, 3150, 2480, 2050, 1950, 1850, 2150, 2900, 2080, 2850,
        4200, 5200, 6800, 9600, 7600, 14550, 7950, 15050, 7850, 9450, 6800
    ])

    no_npf = np.array([
        1180, 1120, 1050, 980, 900, 820, 730, 650, 570, 490,
        410, 340, 280, 230, 190, 165, 145, 130, 120, 110,
        105, 100, 98, 95, 92, 90, 88
    ])

    mech4 = np.array([
        1480, 1450, 1390, 1310, 1210, 1090, 960, 830, 710, 610,
        540, 510, 520, 580, 680, 820, 980, 1120, 1250, 1420,
        1680, 1980, 2300, 2580, 2720, 2520, 1750
    ])

    best = np.array([
        1520, 1480, 1440, 1410, 1390, 1380, 1370, 1375, 1385, 1410,
        1440, 1490, 1560, 1720, 1960, 2280, 2650, 3150, 3920, 5200,
        7420, 9480, 11180, 11680, 10980, 9250, 4120
    ])

    mech11 = np.array([
        3950, 4520, 5150, 5680, 6040, 5980, 5680, 5220, 4680, 4100,
        3550, 3080, 2720, 2450, 2280, 2240, 2340, 2580, 2940, 3480,
        4180, 4880, 5380, 5580, 5320, 4350, 2420
    ])

    return {
        "z": z,
        "obs_z": obs_z, "obs_x": obs_x, "obs_lo": obs_lo, "obs_hi": obs_hi,
        "no_npf": no_npf, "mech4": mech4, "best": best, "mech11": mech11,
    }


def _build_region_data(z: np.ndarray, region: str) -> tuple[list[np.ndarray], np.ndarray]:
    """
    Build realistic 11-pathway fraction profiles + total rate curve (log10-friendly positive values)
    closely mimicking the three regions of Nature 03972 Fig1b.
    Order matches legend:
      0: h2o_neu (black)
      1: h2o_ion (red)
      2: nh3_neu (gray)
      3: nh3_ion (magenta)
      4: hno3 (yellow)
      5: org_neu (cyan)
      6: org_ion (amber/orange)
      7: org_h2s (electric blue)
      8: amine (lime)
      9: iod_neu (purple)
      10: iod_ion (brown)
    """
    rng = np.random.default_rng({"amazon": 11, "africa": 22, "asia": 33}[region])
    n = len(z)
    zero = np.zeros(n)

    def teeth(amp: float, freq: float, z0: float, z1: float) -> np.ndarray:
        mask = np.clip((z - z0) / 0.8, 0, 1) * np.clip((z1 - z) / 0.8, 0, 1)
        wave = (
            0.55 * np.sin(2 * np.pi * z * freq)
            + 0.30 * np.sin(2 * np.pi * z * (freq * 2.1) + 1.3)
            + 0.15 * rng.normal(0, 0.7, n)
        )
        # Smooth slightly
        wave = np.convolve(wave, [0.25, 0.5, 0.25], mode="same")
        return amp * mask * wave

    if region == "amazon":
        # Tiny left slivers
        h2o_neu = zero.copy()
        h2o_ion = _interp_jagged(z, [(0, 0.004), (5, 0.003), (10, 0.002), (17, 0.001)])
        nh3_neu = _interp_jagged(z, [(0, 0.012), (4, 0.008), (10, 0.006), (17, 0.008)])
        nh3_ion = _interp_jagged(z, [(0, 0.005), (3, 0.003), (7, 0.001), (17, 0.000)])
        hno3 = zero.copy()
        org_neu = _interp_jagged(
            z,
            [(0, 0.004), (7, 0.008), (9.5, 0.015), (12, 0.025), (14, 0.032), (15.5, 0.020), (17, 0.005)],
            jitter=teeth(0.006, 0.45, 9, 16),
        )
        # Boundary between amber (org_ion) and blue (org_h2s)
        org_ion_top = _interp_jagged(
            z,
            [
                (0, 0.008), (4.5, 0.012), (5.8, 0.045), (6.5, 0.075), (7.2, 0.34),
                (7.8, 0.12), (8.2, 0.45), (8.6, 0.54), (9.0, 0.45), (9.5, 0.85),
                (10.0, 0.78), (10.5, 0.92), (11.5, 0.95), (13.0, 0.96), (14.5, 0.97),
                (16.0, 0.985), (17.0, 0.99),
            ],
            jitter=teeth(0.028, 0.58, 7.2, 11.2),
        )
        left_sum = h2o_neu + h2o_ion + nh3_neu + nh3_ion + hno3 + org_neu
        org_ion = np.maximum(0.0, org_ion_top - left_sum)
        org_h2s = np.maximum(0.0, 1.0 - left_sum - org_ion)
        amine = zero.copy()
        iod_neu = zero.copy()
        iod_ion = zero.copy()

        # Total NPF rate white curve (cm^-3 s^-1), log-scale 1e-5 to 1e2
        rate_log = np.interp(
            z,
            [0.0, 1.0, 1.8, 3.0, 4.0, 6.0, 8.0, 9.2, 10.0, 11.0, 11.8, 12.8, 13.8, 14.5, 15.8, 16.5, 17.0],
            [-4.85, -4.10, -3.55, -3.52, -2.85, -2.85, -2.62, -1.92, -1.65, -0.82, -0.32, -0.05, -0.26, -0.35, -0.88, -1.48, -2.28],
        )
        rate_log += teeth(0.09, 0.35, 1.0, 16.5)
        rate = 10.0 ** np.clip(rate_log, -5.0, 2.0)

    elif region == "africa":
        h2o_neu = zero.copy()
        h2o_ion = _interp_jagged(z, [(0, 0.004), (6, 0.006), (11, 0.003), (17, 0.001)])
        nh3_neu = _interp_jagged(
            z,
            [(0, 0.11), (1.5, 0.09), (3.0, 0.06), (4.5, 0.03), (6.5, 0.015),
             (10.0, 0.012), (14.0, 0.016), (15.8, 0.025), (16.6, 0.012), (17.0, 0.004)],
            jitter=teeth(0.012, 0.45, 0.5, 16.0),
        )
        nh3_ion = _interp_jagged(
            z,
            [(0, 0.54), (0.6, 0.72), (1.6, 0.79), (2.4, 0.77), (3.2, 0.58),
             (4.0, 0.34), (4.8, 0.16), (6.0, 0.09), (7.2, 0.05), (9.0, 0.015), (11.5, 0.002), (17.0, 0.0)],
            jitter=teeth(0.025, 0.48, 0.8, 6.2),
        )
        hno3 = zero.copy()
        org_neu = _interp_jagged(
            z,
            [(0, 0.0), (8.0, 0.002), (10.5, 0.012), (12.0, 0.024), (13.8, 0.038),
             (14.8, 0.055), (15.8, 0.042), (16.5, 0.025), (17.0, 0.002)],
            jitter=teeth(0.010, 0.52, 10.0, 16.4),
        )
        org_ion_top = _interp_jagged(
            z,
            [(0, 0.0), (5.2, 0.0), (6.0, 0.12), (7.0, 0.16), (7.8, 0.32),
             (8.5, 0.44), (9.2, 0.62), (9.8, 0.67), (10.2, 0.81), (11.0, 0.86),
             (12.2, 0.89), (13.8, 0.90), (14.6, 0.94), (15.5, 0.95), (16.5, 0.96), (16.8, 0.85), (17.0, 0.78)],
            jitter=teeth(0.026, 0.55, 6.5, 11.8),
        )
        # Bottom-right corner amine + iodine
        iod_ion = _interp_jagged(z, [(0, 0.06), (0.3, 0.03), (0.65, 0.004), (1.0, 0.0), (17.0, 0.0)])
        iod_neu = _interp_jagged(z, [(0, 0.01), (0.3, 0.008), (0.7, 0.0), (17.0, 0.0)])
        amine = _interp_jagged(z, [(0, 0.03), (0.35, 0.025), (0.85, 0.005), (1.2, 0.0), (17.0, 0.0)])

        left_sum = h2o_neu + h2o_ion + nh3_neu + nh3_ion + hno3 + org_neu
        right_tail = amine + iod_neu + iod_ion
        org_ion = np.maximum(0.0, org_ion_top - left_sum)
        org_h2s = np.maximum(0.0, 1.0 - left_sum - org_ion - right_tail)

        rate_log = np.interp(
            z,
            [0.0, 0.6, 1.6, 2.8, 4.0, 5.5, 7.2, 8.6, 9.6, 10.6, 11.6, 12.6, 13.6, 14.8, 16.0, 16.6, 17.0],
            [-2.45, -3.22, -2.55, -2.65, -2.75, -2.42, -2.18, -1.65, -0.95, -0.45, -0.18, -0.05, -0.25, -0.58, -1.15, -1.85, -4.85],
        )
        rate_log += teeth(0.08, 0.32, 0.8, 16.2)
        rate = 10.0 ** np.clip(rate_log, -5.0, 2.0)

    else:  # asia
        h2o_neu = zero.copy()
        h2o_ion = _interp_jagged(
            z,
            [(0, 0.003), (1.5, 0.006), (3.0, 0.015), (4.8, 0.042), (6.5, 0.088),
             (7.8, 0.112), (9.2, 0.085), (10.5, 0.048), (12.0, 0.025), (13.8, 0.008), (15.5, 0.002), (17.0, 0.0)],
            jitter=teeth(0.012, 0.42, 3.0, 13.0),
        )
        nh3_neu = _interp_jagged(
            z,
            [(0, 0.24), (0.8, 0.14), (2.2, 0.06), (4.5, 0.06), (6.5, 0.06),
             (8.2, 0.06), (10.0, 0.16), (11.5, 0.22), (12.5, 0.20), (14.2, 0.14),
             (15.5, 0.08), (16.2, 0.04), (17.0, 0.04)],
            jitter=teeth(0.022, 0.50, 0.5, 16.0),
        )
        nh3_ion = _interp_jagged(
            z,
            [(0, 0.22), (0.5, 0.42), (1.2, 0.58), (2.2, 0.68), (3.2, 0.56),
             (4.0, 0.66), (5.0, 0.68), (6.0, 0.51), (7.5, 0.34), (9.2, 0.12),
             (10.8, 0.03), (12.5, 0.002), (17.0, 0.0)],
            jitter=teeth(0.032, 0.55, 1.0, 8.8),
        )
        hno3 = zero.copy()
        org_neu = _interp_jagged(
            z,
            [(0, 0.0), (10.0, 0.004), (11.8, 0.015), (13.2, 0.024), (14.5, 0.032),
             (15.5, 0.042), (16.4, 0.028), (17.0, 0.003)],
            jitter=teeth(0.009, 0.52, 10.5, 16.3),
        )
        org_ion_top = _interp_jagged(
            z,
            [(0, 0.0), (8.6, 0.0), (9.2, 0.26), (10.2, 0.40), (11.2, 0.54),
             (12.2, 0.66), (13.0, 0.72), (13.8, 0.76), (14.6, 0.85), (15.4, 0.90),
             (16.2, 0.92), (16.8, 0.88), (17.0, 0.82)],
            jitter=teeth(0.028, 0.58, 9.2, 15.8),
        )
        iod_ion = _interp_jagged(
            z,
            [(0, 0.45), (0.25, 0.22), (0.55, 0.11), (1.0, 0.04), (1.5, 0.012), (2.2, 0.0), (17.0, 0.0)],
        )
        iod_neu = _interp_jagged(
            z,
            [(0, 0.05), (0.4, 0.06), (0.9, 0.03), (1.6, 0.01), (2.4, 0.0), (17.0, 0.0)],
        )
        amine = _interp_jagged(
            z,
            [(0, 0.02), (0.4, 0.015), (1.0, 0.018), (1.8, 0.025), (2.8, 0.045),
             (3.8, 0.042), (4.8, 0.022), (5.8, 0.005), (6.5, 0.0), (17.0, 0.0)],
        )

        left_sum = h2o_neu + h2o_ion + nh3_neu + nh3_ion + hno3 + org_neu
        right_tail = amine + iod_neu + iod_ion
        org_ion = np.maximum(0.0, org_ion_top - left_sum)
        org_h2s = np.maximum(0.0, 1.0 - left_sum - org_ion - right_tail)

        rate_log = np.interp(
            z,
            [0.0, 0.35, 0.8, 1.4, 2.5, 3.8, 5.2, 6.8, 8.2, 9.5, 11.0, 12.6, 13.8, 14.8, 16.0, 16.6, 17.0],
            [1.60, -1.65, -2.92, -3.72, -2.65, -2.18, -1.92, -2.18, -2.15, -1.85, -1.18, -0.45, -0.32, -0.68, -0.95, -1.65, -2.92],
        )
        rate_log += teeth(0.08, 0.35, 1.2, 16.2)
        rate = 10.0 ** np.clip(rate_log, -5.0, 2.0)

    raw_layers = [
        h2o_neu, h2o_ion, nh3_neu, nh3_ion, hno3, org_neu,
        org_ion, org_h2s, amine, iod_neu, iod_ion,
    ]
    return _normalize_stack(raw_layers), rate


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    c = _resolve_colors()

    # Exact aspect ratio matching 2116 x 1110 (ar = 1.906)
    fig = plt.figure(figsize=(11.4, 5.98), dpi=240, facecolor="#FFFFFF")

    # Precise grid layout: panel a narrower on left, 3 equal stacked panels on right
    gs = gridspec.GridSpec(
        1, 4,
        width_ratios=[1.02, 1.0, 1.0, 1.0],
        wspace=0.27,
        left=0.055, right=0.985, top=0.728, bottom=0.088,
    )

    # ===================== PANEL a: Vertical Profiles =====================
    ax_a = fig.add_subplot(gs[0])
    da = _build_panel_a_data()

    # Shaded uncertainty band
    ax_a.fill_betweenx(
        da["obs_z"], da["obs_lo"], da["obs_hi"],
        color=c["band"], alpha=0.88, linewidth=0, zorder=1,
    )

    # Curves matching exact markers & visual hierarchy of original Nature Fig1a
    l_obs, = ax_a.plot(
        da["obs_x"], da["obs_z"], color=c["obs"], lw=1.65,
        marker="o", markersize=3.2, markerfacecolor=c["obs"], markeredgecolor=c["obs"],
        label="实测廓线", zorder=5,
    )
    l_no, = ax_a.plot(
        da["no_npf"], da["z"], color=c["no_npf"], lw=1.6,
        marker="^", markersize=4.6, markerfacecolor=c["no_npf"], markeredgecolor=c["no_npf"],
        label="无成核基准", zorder=4,
    )
    l_m4, = ax_a.plot(
        da["mech4"], da["z"], color=c["mech4"], lw=1.6,
        marker="s", markersize=2.8, markerfacecolor=c["mech4"], markeredgecolor=c["mech4"],
        label="机制模型 M4", zorder=3,
    )
    l_best, = ax_a.plot(
        da["best"], da["z"], color=c["best"], lw=1.7,
        marker="D", markersize=3.9, markerfacecolor=c["best"], markeredgecolor=c["best"],
        label="最优情景", zorder=6,
    )
    l_m11, = ax_a.plot(
        da["mech11"], da["z"], color=c["mech11"], lw=1.65,
        marker="o", markersize=3.6, markerfacecolor=c["mech11"], markeredgecolor=c["mech11"],
        label="恒定产率 M11", zorder=4,
    )

    ax_a.set_xlim(0, 15000)
    ax_a.set_ylim(0, 15)
    ax_a.set_xticks([0, 5000, 10000, 15000])
    ax_a.set_xticklabels(["0", "5,000", "10,000", "15,000"], fontsize=9.2)
    ax_a.set_yticks([0, 5, 10, 15])
    ax_a.set_yticklabels(["0", "5", "10", "15"], fontsize=9.2)
    ax_a.yaxis.set_minor_locator(mticker.MultipleLocator(1))
    ax_a.xaxis.set_minor_locator(mticker.MultipleLocator(2500))
    ax_a.set_xlabel(r"数密度 ($\mathrm{cm}^{-3}$)", fontsize=9.8, labelpad=4)
    ax_a.set_ylabel("高度 (km)", fontsize=9.8, labelpad=3)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.8)
    ax_a.tick_params(axis="both", which="minor", direction="out", length=1.8, width=0.6)

    # Panel a vertical legend above plot (aligned cleanly with panel b legend top)
    ax_a.legend(
        handles=[l_obs, l_no, l_m4, l_best, l_m11],
        loc="upper left",
        bbox_to_anchor=(0.04, 1.37),
        frameon=False,
        fontsize=8.7,
        handlelength=2.1,
        handletextpad=0.55,
        labelspacing=0.24,
        borderaxespad=0.0,
    )

    # ===================== PANEL b: 3 Regional Stacked Area Plots =====================
    z_fine = np.linspace(0.0, 17.0, 220)
    regions = [
        ("amazon", "区域 I：热带雨林"),
        ("africa", "区域 II：内陆盆地"),
        ("asia", "区域 III：东亚季风"),
    ]
    pathway_keys = [
        "p_h2o_neu", "p_h2o_ion", "p_nh3_neu", "p_nh3_ion", "p_hno3", "p_org_neu",
        "p_org_ion", "p_org_h2s", "p_amine", "p_iod_neu", "p_iod_ion",
    ]
    pathway_labels = [
        "双组分中性路径", "双组分离子路径", "三组分中性路径",
        "三组分离子路径", "多组分协同路径", "有机中性路径",
        "有机离子路径", "有机耦合路径", "胺类耦合路径",
        "含氧酸中性路径", "含氧酸离子路径",
    ]

    for idx, (rkey, rtitle) in enumerate(regions):
        ax = fig.add_subplot(gs[idx + 1])
        layers, rate = _build_region_data(z_fine, rkey)

        cum = np.zeros_like(z_fine)
        for pkey, layer in zip(pathway_keys, layers):
            nxt = np.clip(cum + layer, 0.0, 1.0)
            ax.fill_betweenx(
                z_fine, cum, nxt,
                color=c[pkey], edgecolor="none", linewidth=0.0, antialiased=False, zorder=2,
            )
            cum = nxt

        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 17.0)
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=9.0)
        ax.set_yticks(np.arange(0, 18, 2))
        ax.set_yticklabels([str(int(v)) for v in np.arange(0, 18, 2)], fontsize=9.0)
        ax.yaxis.set_minor_locator(mticker.MultipleLocator(1))
        ax.set_xlabel("相对占比", fontsize=9.8, labelpad=4)
        ax.set_ylabel("相对高度 (km)", fontsize=9.6, labelpad=2)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["right"].set_linewidth(0.85)
        ax.spines["top"].set_linewidth(0.85)
        ax.tick_params(axis="both", which="major", direction="out", length=3.0, width=0.8)
        ax.tick_params(axis="both", which="minor", direction="out", length=1.6, width=0.6)

        # Secondary top log-scale axis for white total rate curve
        ax_top = ax.twiny()
        ax_top.set_xscale("log")
        ax_top.set_xlim(1e-5, 1e2)
        ax_top.set_xticks([1e-5, 1e-3, 1e-1, 1e1])
        ax_top.set_xticklabels([r"$10^{-5}$", r"$10^{-3}$", r"$10^{-1}$", r"$10^{1}$"], fontsize=8.9)
        ax_top.xaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
        ax_top.xaxis.set_minor_formatter(mticker.NullFormatter())
        ax_top.tick_params(axis="x", which="major", direction="out", length=3.0, width=0.8, pad=2)
        ax_top.tick_params(axis="x", which="minor", direction="in", length=1.6, width=0.55)
        ax_top.set_xlabel(r"总生成速率 ($\mathrm{cm}^{-3}\,\mathrm{s}^{-1}$)", fontsize=9.1, labelpad=4)
        ax_top.spines["bottom"].set_visible(False)
        ax_top.spines["left"].set_visible(False)
        ax_top.spines["right"].set_visible(False)
        ax_top.spines["top"].set_linewidth(0.85)

        # White total rate curve
        ax_top.plot(rate, z_fine, color="#FFFFFF", linewidth=2.5, solid_capstyle="round", zorder=10)

        # Panel region title above top axis
        ax_top.set_title(rtitle, fontsize=9.6, pad=22, fontweight="normal", color="#111111")

    # Shared 4-column legend above Panel b
    leg_patches = [
        Patch(facecolor=c[k], edgecolor="none", label=lbl)
        for k, lbl in zip(pathway_keys, pathway_labels)
    ]
    fig.legend(
        handles=leg_patches,
        loc="upper left",
        bbox_to_anchor=(0.280, 0.996),
        ncol=4,
        frameon=False,
        fontsize=8.6,
        handlelength=1.15,
        handleheight=0.88,
        handletextpad=0.45,
        columnspacing=1.25,
        labelspacing=0.28,
    )

    # Panel letters 'a' and 'b' (Nature lowercase bold style)
    fig.text(0.015, 0.988, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.262, 0.988, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
