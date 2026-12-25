"""1:1 replication of Nature Fig 1 (d00451): Multi-model GMST reconstruction time series."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default = ["#FF8C00", "#0000FF", "#8B008B", "#87CEFA", "#8B2323"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[:5]
        return [pal[i % len(pal)] for i in range(5)]
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [matplotlib.colors.to_hex(cmap(v)) for v in [0.05, 0.28, 0.52, 0.74, 0.94]]
    return default


def _pchip(years, pts):
    xs, ys = zip(*pts)
    fn = PchipInterpolator(np.asarray(xs, dtype=float), np.asarray(ys, dtype=float))
    return fn(years)


def _lp_hp(y, sigma=4.4):
    valid = np.isfinite(y)
    out_lp = np.full_like(y, np.nan, dtype=float)
    out_hp = np.full_like(y, np.nan, dtype=float)
    idx = np.where(valid)[0]
    if len(idx) == 0:
        return out_lp, out_hp
    s, e = idx[0], idx[-1] + 1
    seg = y[s:e]
    # Linearly extrapolate edges slightly so steep late-century warming isn't pulled down
    pad = int(np.ceil(3 * sigma))
    slope_l = (seg[min(10, len(seg) - 1)] - seg[0]) / max(1, min(10, len(seg) - 1))
    slope_r = (seg[-1] - seg[max(0, len(seg) - 16)]) / max(1, len(seg) - 1 - max(0, len(seg) - 16))
    left_pad = seg[0] - slope_l * np.arange(pad, 0, -1)
    right_pad = seg[-1] + slope_r * np.arange(1, pad + 1)
    ext = np.concatenate([left_pad, seg, right_pad])
    lp = gaussian_filter1d(ext, sigma=sigma, mode="nearest")[pad:pad + len(seg)]
    out_lp[s:e] = lp
    out_hp[s:e] = seg - lp
    return out_lp, out_hp


def _build_data():
    rng = np.random.default_rng(4207)
    yr = np.arange(1850, 2021, dtype=float)
    n = len(yr)

    # Active masks per dataset (matching exact start/end years in reference)
    ranges = {
        "cr5": (1850, 2020),
        "hs4": (1850, 2020),
        "hsu": (1850, 2020),
        "nmat": (1880, 2019),
        "chyb": (1850, 2016),
    }

    # --- Panel d: Forced response (shared volcanic eruptions + diverging late warming) ---
    base_forced = _pchip(yr, [
        (1850, -0.22), (1865, -0.19), (1880, -0.16), (1883, -0.18),
        (1892, -0.20), (1900, -0.15), (1910, -0.18), (1920, -0.11),
        (1930, -0.05), (1940, 0.00), (1950, 0.00), (1960, 0.01),
        (1966, -0.06), (1975, -0.04), (1985, 0.06), (1992, 0.17),
        (1998, 0.27), (2005, 0.48), (2012, 0.68), (2018, 0.86), (2020, 0.92),
    ])
    # Sharp volcanic cooling spikes
    volc = np.zeros_like(yr)
    for y0, amp, tau_rise, tau_fall in [
        (1884.0, -0.30, 0.8, 3.6),   # Krakatoa
        (1903.0, -0.16, 0.7, 2.8),   # Santa Maria
        (1912.5, -0.12, 0.7, 2.5),   # Katmai
        (1963.8, -0.22, 0.8, 3.3),   # Agung
        (1982.8, -0.13, 0.7, 2.4),   # El Chichon
        (1991.8, -0.26, 0.7, 2.8),   # Pinatubo
    ]:
        dt = yr - y0
        spike = np.where(dt < 0, amp * np.exp(-(dt / tau_rise) ** 2),
                         amp * np.exp(-dt / tau_fall))
        volc += spike
    # Fine jitter on forced curve
    forced_common = base_forced + volc + gaussian_filter1d(rng.normal(0, 0.016, n), 0.7)

    # Late-century divergence among datasets in forced response
    late_t = np.clip((yr - 1990.0) / 30.0, 0.0, 1.0) ** 1.35
    forced = {
        "cr5": forced_common + 0.02 * late_t + 0.01,
        "hs4": forced_common - 0.01 * late_t,
        "hsu": forced_common - 0.21 * late_t + np.where(yr < 1890, -0.02, 0.0),
        "nmat": forced_common - 0.31 * late_t + np.where(yr < 1890, 0.02, 0.0),
        "chyb": forced_common - 0.21 * late_t + 0.005,
    }
    forced_sd = {
        "cr5": 0.032 + 0.015 * (yr < 1940),
        "hs4": 0.026 + 0.008 * (yr < 1940),
        "hsu": 0.024 + 0.008 * (yr < 1940),
        "nmat": 0.025 + 0.006 * (yr < 1940),
        "chyb": 0.024 + 0.008 * (yr < 1940),
    }

    # --- Panel e: Unforced low-pass filtered (>20 yr) ---
    unforced_lp_raw = {
        "cr5": _pchip(yr, [
            (1850, -0.04), (1862, -0.12), (1878, -0.10), (1890, -0.14),
            (1906, -0.06), (1920, -0.11), (1932, -0.09), (1943, 0.02),
            (1954, -0.10), (1968, -0.03), (1982, 0.03), (1995, 0.03),
            (2008, -0.04), (2015, -0.05), (2020, -0.04),
        ]),
        "hs4": _pchip(yr, [
            (1850, -0.06), (1862, -0.13), (1878, -0.09), (1892, -0.22),
            (1902, -0.34), (1912, -0.46), (1925, -0.35), (1935, -0.16),
            (1942, -0.03), (1953, -0.12), (1964, -0.02), (1975, -0.04),
            (1986, 0.09), (1996, 0.09), (2006, 0.00), (2015, -0.04), (2020, -0.03),
        ]),
        "hsu": _pchip(yr, [
            (1850, -0.27), (1862, -0.38), (1878, -0.33), (1892, -0.51),
            (1902, -0.71), (1912, -0.85), (1925, -0.75), (1934, -0.50),
            (1943, -0.05), (1953, -0.11), (1964, -0.02), (1975, -0.04),
            (1986, 0.02), (1996, 0.01), (2006, -0.03), (2015, -0.06), (2020, -0.05),
        ]),
        "nmat": _pchip(yr, [
            (1850, 0.05), (1880, 0.11), (1892, -0.08), (1902, -0.32),
            (1912, -0.47), (1922, -0.24), (1932, -0.12), (1942, -0.02),
            (1953, -0.12), (1964, -0.05), (1975, -0.04), (1986, 0.08),
            (1996, 0.05), (2006, -0.03), (2015, -0.09), (2020, -0.09),
        ]),
        "chyb": _pchip(yr, [
            (1850, -0.02), (1862, -0.33), (1878, -0.17), (1892, -0.12),
            (1902, -0.07), (1912, -0.06), (1925, -0.07), (1935, 0.06),
            (1942, 0.08), (1953, -0.10), (1964, -0.03), (1975, -0.02),
            (1986, 0.02), (1996, 0.00), (2006, -0.07), (2015, -0.08), (2020, -0.07),
        ]),
    }

    # --- Panel f: Unforced high-pass (<20 yr) — coherent ENSO/interannual variability ---
    t_norm = yr - 1850.0
    common_hf = (
        0.095 * np.sin(2 * np.pi * t_norm / 6.3 + 0.4)
        + 0.075 * np.sin(2 * np.pi * t_norm / 4.1 + 1.8)
        + 0.055 * np.sin(2 * np.pi * t_norm / 9.7 + 0.9)
        + rng.normal(0, 0.085, n)
    )
    # Remove any low-frequency drift
    common_hf = common_hf - gaussian_filter1d(common_hf, 5.5, mode="nearest")
    # Boost a few notable spikes to match reference texture (~ +/- 0.25..0.30)
    common_hf *= 1.05
    for y_pk, val in [(1865, 0.26), (1878, 0.27), (1889, -0.23), (1915, 0.24),
                      (1941, 0.22), (1947, -0.21), (1973, 0.19), (1998, 0.22)]:
        idx = int(y_pk - 1850)
        common_hf[idx] += 0.35 * (val - common_hf[idx])

    unforced_hf = {}
    orig = {}
    orig_lp = {}
    orig_hp = {}
    unforced_lp = {}
    unforced_lp_sd = {}
    orig_sd = {}
    unforced_hf_sd = {}

    lp_band_spec = {
        "cr5": (0.20, 0.03),
        "hs4": (0.085, 0.025),
        "hsu": (0.022, 0.012),
        "nmat": (0.048, 0.016),
        "chyb": (0.024, 0.012),
    }

    noise_scale = {"cr5": 0.058, "hs4": 0.040, "hsu": 0.036, "nmat": 0.048, "chyb": 0.068}
    for k in ["cr5", "hs4", "hsu", "nmat", "chyb"]:
        y0, y1 = ranges[k]
        mask = (yr >= y0) & (yr <= y1)
        hf_i = common_hf + rng.normal(0, noise_scale[k], n)
        # CoastalHybridSST has slightly larger early-period scatter
        if k == "chyb":
            hf_i += np.where(yr < 1882, rng.normal(0, 0.085, n), 0.0)
        hf_i = hf_i - gaussian_filter1d(hf_i, 5.2, mode="nearest")

        # Keep e & f cleanly truncated at 2015 like the reference image
        ef_mask = mask & (yr <= 2014)
        u_lp = np.full(n, np.nan)
        u_lp[ef_mask] = unforced_lp_raw[k][ef_mask]
        u_hf = np.full(n, np.nan)
        u_hf[ef_mask] = hf_i[ef_mask]

        # Original reconstruction (panel a) covers full range through 2020/2019/2016
        f_arr = np.full(n, np.nan)
        f_arr[mask] = forced[k][mask]
        o_arr = np.full(n, np.nan)
        o_arr[mask] = forced[k][mask] + unforced_lp_raw[k][mask] + hf_i[mask]

        # Panels b & c = low-pass / high-pass of original reconstruction
        olp, ohp = _lp_hp(o_arr, sigma=4.4)

        early_w = np.clip((1965.0 - yr) / 115.0, 0.0, 1.0)
        b_early, b_late = lp_band_spec[k]
        sd_lp = np.full(n, np.nan)
        sd_lp[mask] = b_late + (b_early - b_late) * (early_w[mask] ** 0.75)

        unforced_lp[k] = u_lp
        unforced_hf[k] = u_hf
        forced[k] = f_arr
        orig[k] = o_arr
        orig_lp[k] = olp
        orig_hp[k] = ohp
        unforced_lp_sd[k] = sd_lp
        orig_sd[k] = sd_lp * 1.05
        unforced_hf_sd[k] = sd_lp * 0.42

    # --- Panel g: Implied SST adjustments relative to HadSST4-unadj ---
    adj_hs4 = _pchip(yr, [
        (1850, 0.17), (1865, 0.20), (1880, 0.23), (1895, 0.27),
        (1908, 0.27), (1914, 0.37), (1925, 0.38), (1936, 0.34),
        (1940, 0.27), (1942, 0.01), (1948, 0.05), (1956, -0.06),
        (1965, -0.09), (1973, -0.06), (1980, 0.06), (1992, 0.12),
        (2002, 0.10), (2012, 0.13), (2020, 0.18),
    ]) + gaussian_filter1d(rng.normal(0, 0.012, n), 0.7)

    adj_chyb_base = _pchip(yr, [
        (1850, 0.20), (1860, 0.05), (1872, 0.02), (1882, 0.20),
        (1892, 0.40), (1902, 0.58), (1912, 0.72), (1924, 0.67),
        (1934, 0.66), (1939, 0.48), (1941.5, 0.00), (1945, -0.05),
        (1948, 0.28), (1953, 0.04), (1959, -0.08), (1968, -0.09),
        (1977, 0.08), (1986, 0.07), (1995, 0.11), (2004, 0.06),
        (2012, 0.14), (2016, 0.16),
    ])
    early_noise = np.where(yr < 1882, rng.normal(0, 0.125, n), rng.normal(0, 0.028, n))
    adj_chyb = adj_chyb_base + early_noise
    # Clip early spikes gently to stay faithful to reference (-0.24..0.38)
    adj_chyb[yr < 1880] = np.clip(adj_chyb[yr < 1880], -0.24, 0.36)
    adj_chyb[yr > 2016] = np.nan

    return {
        "yr": yr,
        "orig": orig,
        "orig_lp": orig_lp,
        "orig_hp": orig_hp,
        "forced": forced,
        "unforced_lp": unforced_lp,
        "unforced_hf": unforced_hf,
        "orig_sd": orig_sd,
        "unforced_lp_sd": unforced_lp_sd,
        "unforced_hf_sd": unforced_hf_sd,
        "forced_sd": forced_sd,
        "adj_hs4": adj_hs4,
        "adj_chyb": adj_chyb,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00451.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_cr5, c_hs4, c_hsu, c_nmat, c_chyb = _resolve_colors()
    color_map = {
        "cr5": c_cr5,
        "hs4": c_hs4,
        "hsu": c_hsu,
        "nmat": c_nmat,
        "chyb": c_chyb,
    }
    z_order = {"cr5": 3.0, "nmat": 3.5, "hs4": 4.0, "hsu": 4.5, "chyb": 3.2}
    band_alpha = {"cr5": 0.24, "hs4": 0.20, "hsu": 0.14, "nmat": 0.18, "chyb": 0.14}

    data = _build_data()
    yr = data["yr"]

    # Match reference 1055 x 1650 (aspect ~ 0.6394)
    fig = plt.figure(figsize=(6.394, 10.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.145, 0.056, 0.782, 0.905])
    ax.set_facecolor("#FFFFFF")

    # Single coordinate system: each panel offset by -1.5 degC
    x_min, x_max = 1847.2, 2022.5
    y_min, y_max = -9.66, 1.58
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    # Hide default box spines & ticks; draw exact alternating Nature spines
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Continuous subtle vertical gridlines at 1900, 1930, 1950, 2000 (spanning all panels)
    grid_grey = "#B6B6B6"
    for gx, lw, col in [
        (1900, 0.75, "#BFBFBF"),
        (1930, 1.05, "#A5A5A5"),
        (1950, 0.75, "#BFBFBF"),
        (2000, 0.75, "#BFBFBF"),
    ]:
        ax.plot([gx, gx], [-9.55, 1.05], color=col, lw=lw, zorder=0.5, solid_capstyle="butt")

    # Horizontal y=0 reference line for every panel a..g
    panel_offsets = [0.0, -1.5, -3.0, -4.5, -6.0, -7.5, -9.0]
    for off in panel_offsets:
        ax.plot([x_min, x_max], [off, off], color=grid_grey, lw=0.80, zorder=0.6,
                solid_capstyle="butt")

    # Helper to plot one panel of 5 series
    def plot_panel(series_dict, sd_dict, off, lw=1.65, draw_bands=True, z_base=2.0):
        # First pass: shaded uncertainty bands
        if draw_bands:
            for k in ["cr5", "hs4", "nmat", "hsu", "chyb"]:
                y = series_dict[k]
                sd = sd_dict[k]
                ok = np.isfinite(y) & np.isfinite(sd)
                if np.any(ok):
                    ax.fill_between(
                        yr[ok], y[ok] - sd[ok] + off, y[ok] + sd[ok] + off,
                        color=color_map[k], alpha=band_alpha[k], linewidth=0.0,
                        zorder=z_base + 0.2,
                    )
        # Second pass: main lines
        for k in ["cr5", "nmat", "hs4", "chyb", "hsu"]:
            y = series_dict[k]
            ok = np.isfinite(y)
            if np.any(ok):
                ax.plot(
                    yr[ok], y[ok] + off,
                    color=color_map[k], lw=lw, solid_joinstyle="round",
                    solid_capstyle="round", zorder=z_base + z_order[k] * 0.2,
                )

    # Panels a..f
    plot_panel(data["orig"], data["orig_sd"], panel_offsets[0], lw=1.55)
    plot_panel(data["orig_lp"], data["unforced_lp_sd"], panel_offsets[1], lw=1.65)
    plot_panel(data["orig_hp"], data["unforced_hf_sd"], panel_offsets[2], lw=1.50)
    plot_panel(data["forced"], data["forced_sd"], panel_offsets[3], lw=1.80)
    plot_panel(data["unforced_lp"], data["unforced_lp_sd"], panel_offsets[4], lw=1.65)
    plot_panel(data["unforced_hf"], data["unforced_hf_sd"], panel_offsets[5], lw=1.45)

    # Panel g: Implied SST adjustments relative to HadSST4-unadj
    off_g = panel_offsets[6]
    ok_h = np.isfinite(data["adj_hs4"])
    ok_c = np.isfinite(data["adj_chyb"])
    ax.plot(yr[ok_h], data["adj_hs4"][ok_h] + off_g, color=c_hs4, lw=2.0,
            solid_joinstyle="round", zorder=3.4)
    ax.plot(yr[ok_c], data["adj_chyb"][ok_c] + off_g, color=c_chyb, lw=1.8,
            solid_joinstyle="round", zorder=3.2)

    # Draw alternating left / right y-axis spines + major & minor ticks + labels
    major_tick_len = 2.8
    minor_tick_len = 1.65
    for i, off in enumerate(panel_offsets):
        is_left = (i % 2 == 0)
        y_lo = -0.5 if i == 6 else -1.0
        y_hi = 1.0
        # Slight spine extension like reference
        sp_lo = off + (-0.56 if i == 6 else -1.0)
        sp_hi = off + 1.0
        x_sp = x_min if is_left else x_max
        sign = -1.0 if is_left else 1.0

        ax.plot([x_sp, x_sp], [sp_lo, sp_hi], color="#111111", lw=1.05,
                clip_on=False, zorder=6.0)

        maj_vals = np.arange(y_lo, y_hi + 0.01, 0.5)
        min_vals = np.arange(y_lo, y_hi + 0.01, 0.1)
        for mv in min_vals:
            ax.plot([x_sp, x_sp + sign * minor_tick_len], [off + mv, off + mv],
                    color="#111111", lw=0.75, clip_on=False, zorder=6.0)
        for mv in maj_vals:
            ax.plot([x_sp, x_sp + sign * major_tick_len], [off + mv, off + mv],
                    color="#111111", lw=1.00, clip_on=False, zorder=6.0)
            lbl = f"{mv:.1f}" if abs(mv) > 1e-9 else "0"
            if abs(mv - 0.0) < 1e-9:
                lbl = "0"
            elif mv < 0:
                lbl = f"−{abs(mv):.1f}"
            ax.text(
                x_sp + sign * (major_tick_len + 1.6), off + mv, lbl,
                ha="right" if is_left else "left", va="center",
                fontsize=9.6, color="#111111", clip_on=False,
            )

    # Bottom x-axis spine & ticks (below panel g)
    y_bot = -9.66
    ax.plot([x_min, x_max], [y_bot, y_bot], color="#111111", lw=1.05,
            clip_on=False, zorder=6.0)
    for xt in [1850, 1900, 1950, 2000, 2020]:
        ax.plot([xt, xt], [y_bot, y_bot - 0.17], color="#111111", lw=1.0,
                clip_on=False, zorder=6.0)
        ax.text(xt, y_bot - 0.25, str(xt), ha="center", va="top",
                fontsize=9.2, color="#111111", clip_on=False)

    # Axis labels
    ax.text(x_min - 24.5, -3.75, r"预测全球平均表面温度距平 $\hat{T}$ (°C)",
            rotation=90, ha="center", va="center", fontsize=11.0,
            color="#111111", clip_on=False)
    ax.text(x_min - 24.5, -8.85, "隐含海表温度\n修正量 (°C)",
            rotation=90, ha="center", va="center", fontsize=10.2,
            color="#111111", linespacing=1.18, clip_on=False)
    ax.text(1935.0, y_bot - 0.62, "年份", ha="center", va="top",
            fontsize=11.0, color="#111111", clip_on=False)

    # Panel letters & Chinese titles (placed cleanly in open whitespace matching reference)
    panel_labels = [
        ("a", "原始重建序列", 1851.0, 0.80, "top"),
        ("b", "低通滤波\n(>20年)", 1851.0, -0.84, "top"),
        ("c", "高通滤波\n(<20年)", 1851.0, -2.14, "top"),
        ("d", "外部强迫响应", 1851.0, -3.82, "top"),
        ("e", "非强迫低通滤波 (>20年)", 1851.0, -5.22, "top"),
        ("f", "非强迫高通滤波 (<20年)", 1851.0, -6.92, "top"),
        ("g", "相对未校正序列的隐含海表修正量", 1851.0, -8.06, "top"),
    ]
    for letter, title, tx, ty, va in panel_labels:
        ax.text(tx, ty, letter, ha="left", va=va, fontsize=13.5,
                fontweight="bold", color="#111111", zorder=7.0)
        ax.text(tx + 6.8, ty - 0.04, title, ha="left", va=va, fontsize=10.2,
                color="#111111", linespacing=1.15, zorder=7.0)

    # Top boxed legend (matching exact 2-column centered layout above panel a)
    leg_handles = [
        Line2D([0], [0], color=c_cr5, lw=2.8, solid_capstyle="round", label="陆表站点序列"),
        Line2D([0], [0], color=c_hs4, lw=2.8, solid_capstyle="round", label="校正海表序列"),
        Line2D([0], [0], color=c_hsu, lw=2.8, solid_capstyle="round", label="未校正海表序列"),
        Line2D([0], [0], color=c_nmat, lw=2.8, solid_capstyle="round", label="夜间气温序列"),
        Line2D([0], [0], color=c_chyb, lw=2.8, solid_capstyle="round", label="混合海表序列"),
    ]
    top_leg = fig.legend(
        handles=leg_handles,
        title="温度重建所用的数据集",
        loc="upper center",
        bbox_to_anchor=(0.515, 0.994),
        ncol=2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        framealpha=1.0,
        fancybox=False,
        fontsize=9.6,
        title_fontsize=10.8,
        handlelength=1.25,
        handletextpad=0.65,
        columnspacing=2.1,
        labelspacing=0.40,
        borderpad=0.52,
    )
    top_leg.get_frame().set_linewidth(0.95)
    top_leg.get_title().set_color("#111111")

    # Bottom boxed legend (inside lower part of panel g)
    bot_handles = [
        Line2D([0], [0], color=c_hs4, lw=2.5, solid_capstyle="round",
               label=r"$\hat{T}$校正 − $\hat{T}$未校正"),
        Line2D([0], [0], color=c_chyb, lw=2.5, solid_capstyle="round",
               label=r"$\hat{T}$混合 − $\hat{T}$未校正"),
    ]
    bot_leg = ax.legend(
        handles=bot_handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 0.010),
        ncol=2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        framealpha=1.0,
        fancybox=False,
        fontsize=10.0,
        handlelength=1.35,
        handletextpad=0.60,
        columnspacing=2.8,
        borderpad=0.48,
    )
    bot_leg.get_frame().set_linewidth(0.95)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
