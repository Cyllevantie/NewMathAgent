from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.ndimage import gaussian_filter, gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme() -> dict:
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        try:
            wtc_cmap = plt.get_cmap(cmap_env).copy()
        except Exception:
            wtc_cmap = None
    else:
        wtc_cmap = None

    if wtc_cmap is None:
        # Exact MATLAB parula colormap sampled from Current Biology Fig. 3
        parula_stops = [
            (0.00, "#352A87"),
            (0.10, "#1E51C6"),
            (0.22, "#2476D1"),
            (0.35, "#1E9BC2"),
            (0.48, "#29B4A2"),
            (0.60, "#6AC06A"),
            (0.73, "#BCC23B"),
            (0.86, "#F3C327"),
            (1.00, "#FBE81E"),
        ]
        wtc_cmap = mcolors.LinearSegmentedColormap.from_list(
            "orig_parula", parula_stops, N=512
        )

    wtc_cmap.set_bad("#FFFFFF")

    if has_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        hist_face = pal[0]
        hist_edge = "#2E2E2E"
        line_obs = pal[2] if len(pal) > 2 else "#333333"
        line_ref = pal[3] if len(pal) > 3 else "#404040"
    else:
        hist_face = "#66A5D4"
        hist_edge = "#2E343B"
        line_obs = "#555555"
        line_ref = "#484848"

    return {
        "cmap": wtc_cmap,
        "hist_face": hist_face,
        "hist_edge": hist_edge,
        "line_obs": line_obs,
        "line_ref": line_ref,
    }


def _build_wtc_field(
    freqs: np.ndarray,
    times: np.ndarray,
    *,
    is_real: bool,
    seed: int,
) -> np.ndarray:
    """Synthesize a physically faithful Morlet wavelet coherence (WTC) scalogram.

    Uses strongly vertically coherent smoothing in log-frequency space
    combined with narrow 1/f-scaled horizontal Gaussian smoothing so that
    high frequencies exhibit razor-thin vertical flame streaks and low-mid
    frequencies exhibit tall glowing vertical coherence islands, masked by
    the authentic cone of influence (COI).
    """
    rng = np.random.default_rng(seed)
    nf = len(freqs)
    nt = len(times)
    dt = times[1] - times[0]

    # Step 1: Vertically elongated latent noise fields in log-frequency space
    # In Morlet WTC, wavelet scale bandwidth in log-f is constant (~15-25% of plot height).
    raw_hf = rng.standard_normal((nf, nt))
    raw_mf = rng.standard_normal((nf, nt))
    raw_lf = rng.standard_normal((nf, nt))

    # Strong vertical coherence FIRST (creates upright flame columns!)
    v_hf = gaussian_filter1d(raw_hf, sigma=18.0, axis=0, mode="nearest")
    v_mf = gaussian_filter1d(raw_mf, sigma=24.0, axis=0, mode="nearest")
    v_lf = gaussian_filter1d(raw_lf, sigma=15.0, axis=0, mode="nearest")

    # Step 2: Row-wise horizontal smoothing with width proportional to 1 / f
    z_hf = np.zeros_like(v_hf)
    z_mf = np.zeros_like(v_mf)
    z_lf = np.zeros_like(v_lf)
    for i, f in enumerate(freqs):
        # Much narrower horizontally than vertically -> crisp upright flames!
        s_hf = np.clip(0.0014 / f, 0.0007, 0.012) / dt
        s_mf = np.clip(0.0032 / f, 0.0015, 0.022) / dt
        s_lf = np.clip(0.0048 / f, 0.0022, 0.032) / dt
        z_hf[i] = gaussian_filter1d(v_hf[i], sigma=s_hf, mode="reflect")
        z_mf[i] = gaussian_filter1d(v_mf[i], sigma=s_mf, mode="reflect")
        z_lf[i] = gaussian_filter1d(v_lf[i], sigma=s_lf, mode="reflect")
        # Normalize variance per row so every frequency band has vivid contrast
        z_hf[i] /= float(z_hf[i].std()) + 1e-8
        z_mf[i] /= float(z_mf[i].std()) + 1e-8
        z_lf[i] /= float(z_lf[i].std()) + 1e-8

    # Gentle final vertical pass to keep flame contours silky smooth
    z_hf = gaussian_filter1d(z_hf, sigma=4.5, axis=0, mode="nearest")
    z_mf = gaussian_filter1d(z_mf, sigma=5.5, axis=0, mode="nearest")
    z_lf = gaussian_filter1d(z_lf, sigma=3.5, axis=0, mode="nearest")
    z_hf = (z_hf - z_hf.mean()) / (z_hf.std() + 1e-8)
    z_mf = (z_mf - z_mf.mean()) / (z_mf.std() + 1e-8)
    z_lf = (z_lf - z_lf.mean()) / (z_lf.std() + 1e-8)

    logf = np.log10(freqs)[:, None]
    tt = times[None, :]
    # Frequency-dependent blend: narrow vertical needles at top, tall smooth islands in mid/low
    w_high = 1.0 / (1.0 + np.exp(-(logf - np.log10(0.42)) / 0.16))
    texture = w_high * (0.72 * z_hf + 0.28 * z_mf) + (1.0 - w_high) * (
        0.58 * z_mf + 0.42 * z_lf
    )
    texture = (texture - texture.mean()) / (texture.std() + 1e-8)

    if is_real:
        # Large glowing upright yellow coherence islands across 0.10 - 0.34 mHz
        band_env = np.exp(-0.5 * ((logf - np.log10(0.185)) / 0.215) ** 2)
        bursts = (
            1.28 * np.exp(-0.5 * ((tt - 0.245) / 0.048) ** 2)
            + 1.18 * np.exp(-0.5 * ((tt - 0.405) / 0.056) ** 2)
            + 1.15 * np.exp(-0.5 * ((tt - 0.505) / 0.036) ** 2)
            + 1.32 * np.exp(-0.5 * ((tt - 0.625) / 0.052) ** 2)
            + 1.48 * np.exp(-0.5 * ((tt - 0.785) / 0.072) ** 2)
            + 1.26 * np.exp(-0.5 * ((tt - 0.925) / 0.042) ** 2)
            + 0.78 * np.exp(-0.5 * ((tt - 0.092) / 0.024) ** 2)
        )
        # Tall vertical separation canyons (matching authentic WTC dyad structure)
        canyons = (
            0.95 * np.exp(-0.5 * ((tt - 0.160) / 0.020) ** 2)
            + 0.85 * np.exp(-0.5 * ((tt - 0.320) / 0.018) ** 2)
            + 0.92 * np.exp(-0.5 * ((tt - 0.558) / 0.018) ** 2)
            + 0.72 * np.exp(-0.5 * ((tt - 0.710) / 0.014) ** 2)
            + 0.68 * np.exp(-0.5 * ((tt - 0.868) / 0.016) ** 2)
        ) * np.exp(-0.5 * ((logf - np.log10(0.18)) / 0.34) ** 2)

        # Extra bright vertical flame near bottom-left and bottom-right
        bottom_glow = (
            0.78 * np.exp(-0.5 * ((tt - 0.11) / 0.026) ** 2 - 0.5 * ((logf - np.log10(0.055)) / 0.10) ** 2)
            + 0.92 * np.exp(-0.5 * ((tt - 0.81) / 0.058) ** 2 - 0.5 * ((logf - np.log10(0.105)) / 0.14) ** 2)
            + 0.88 * np.exp(-0.5 * ((tt - 0.64) / 0.068) ** 2 - 0.5 * ((logf - np.log10(0.285)) / 0.14) ** 2)
        )

        # Subtle golden sparks in high-frequency zone (matching original cool teal-blue top)
        hf_boost = 0.08 * w_high * np.maximum(z_hf, 0.0)

        score = (
            0.84 * texture
            + 1.38 * band_env * bursts
            + bottom_glow
            + hf_boost
            - 1.05 * canyons
            - 0.36
        )
        # Slightly cooler at very bottom (f < 0.075) except bottom_glow
        score -= 0.52 * (1.0 / (1.0 + np.exp((logf - np.log10(0.072)) / 0.06)))
        # Keep top high-frequency band balanced in cool blue-teal with sporadic yellow streaks
        score -= 0.24 * w_high

        wtc = 1.0 / (1.0 + np.exp(-1.75 * score))
        wtc = np.clip(0.02 + 0.99 * wtc, 0.015, 0.995)
    else:
        # Pseudo dyad: predominantly deep indigo-blue/cyan with sparser smaller flame tips
        band_env = np.exp(-0.5 * ((logf - np.log10(0.185)) / 0.19) ** 2)
        bursts = (
            0.82 * np.exp(-0.5 * ((tt - 0.415) / 0.062) ** 2)
            + 0.72 * np.exp(-0.5 * ((tt - 0.575) / 0.045) ** 2)
            + 0.96 * np.exp(-0.5 * ((tt - 0.790) / 0.056) ** 2)
            + 0.85 * np.exp(-0.5 * ((tt - 0.905) / 0.036) ** 2)
            + 0.62 * np.exp(-0.5 * ((tt - 0.275) / 0.038) ** 2)
        )
        # Slight bright patch at top edge around t=0.46 (matches subtle real wavelet artifact)
        score = (
            0.88 * texture
            + 0.90 * band_env * bursts
            + 0.08 * w_high * np.maximum(z_hf, 0.0)
            - 0.88
        )
        score -= 0.38 * (1.0 / (1.0 + np.exp((logf - np.log10(0.08)) / 0.07)))
        score -= 0.16 * w_high
        wtc = 1.0 / (1.0 + np.exp(-1.75 * score))
        wtc = np.clip(0.01 + 0.96 * wtc, 0.008, 0.96)

    # Authentic wavelet Cone of Influence (COI) curved white wings
    coi_margin = 0.00175 / freqs[:, None]
    outside_coi = (tt < coi_margin) | (tt > (1.0 - coi_margin))
    wtc_masked = np.ma.masked_where(outside_coi, wtc)
    return wtc_masked


def _generate_permutation_data() -> tuple[np.ndarray, float, float, float]:
    rng = np.random.default_rng(2026072)
    n_perm = 10000
    null_vals = rng.normal(loc=0.3600, scale=0.00635, size=n_perm)
    # Match exact mild skewness/smoothness and empirical range ~ [0.339, 0.384]
    null_vals = np.clip(null_vals, 0.3392, 0.3838)
    null_mean = float(null_vals.mean())
    null_sd = float(null_vals.std(ddof=1))
    obs_real = 0.3811
    return null_vals, null_mean, null_sd, obs_real


def _fmt_x_hist(val: float, _pos: int) -> str:
    s = f"{val:.3f}".rstrip("0").rstrip(".")
    return s


def main() -> None:
    theme = _resolve_theme()

    # Exact aspect ratio of 10853_current-biology_Fig3.webp (1600 x 1307, ar = 1.224)
    fig = plt.figure(figsize=(9.6, 7.84), facecolor="#FFFFFF")

    # Two-row layout: top row has Panel A, Panel B, and shared thin colorbar
    gs_outer = gridspec.GridSpec(
        2,
        1,
        height_ratios=[1.09, 1.0],
        hspace=0.255,
        left=0.072,
        right=0.968,
        top=0.955,
        bottom=0.068,
    )
    gs_top = gridspec.GridSpecFromSubplotSpec(
        1,
        3,
        subplot_spec=gs_outer[0],
        width_ratios=[1.0, 1.0, 0.042],
        wspace=0.115,
    )

    ax_a = fig.add_subplot(gs_top[0, 0])
    ax_b = fig.add_subplot(gs_top[0, 1])
    # Slightly pull colorbar close to Panel B
    pos_b = ax_b.get_position()
    pos_cax = fig.add_subplot(gs_top[0, 2]).get_position()
    fig.delaxes(fig.axes[-1])
    cax = fig.add_axes([pos_b.x1 + 0.015, pos_b.y0, 0.0185, pos_b.height])

    ax_c = fig.add_subplot(gs_outer[1])

    # Slightly tighten gap between A and B while keeping B's tick labels clean
    pos_a = ax_a.get_position()
    extra_shift = 0.014
    ax_b.set_position([pos_b.x0 - extra_shift, pos_b.y0, pos_b.width + 0.012, pos_b.height])
    ax_a.set_position([pos_a.x0 - 0.020, pos_a.y0, pos_a.width + 0.012, pos_a.height])
    pos_b2 = ax_b.get_position()
    cax.set_position([pos_b2.x1 + 0.015, pos_b2.y0, 0.018, pos_b2.height])

    # Align Panel C horizontally with Panel A left edge and colorbar right edge
    pos_a2 = ax_a.get_position()
    pos_c = ax_c.get_position()
    ax_c.set_position([pos_a2.x0 + 0.025, pos_c.y0, (cax.get_position().x1 - (pos_a2.x0 + 0.025)), pos_c.height])
    # Wait: match original where A left edge and C left edge align closely, and C right edge reaches colorbar right edge!
    c_left = pos_a2.x0 + 0.032
    ax_a.set_position([c_left, pos_a2.y0, pos_a2.width - 0.032, pos_a2.height])
    # Actually keep A/B equal width cleanly
    total_top_w = 0.968 - 0.068
    c_w = 0.0175
    gap_ab = 0.052
    gap_cb = 0.015
    panel_w = (total_top_w - gap_ab - gap_cb - c_w) / 2.0
    x_a = 0.068
    x_b = x_a + panel_w + gap_ab
    x_cax = x_b + panel_w + gap_cb
    y_top = 0.545
    h_top = 0.410
    ax_a.set_position([x_a, y_top, panel_w, h_top])
    ax_b.set_position([x_b, y_top, panel_w, h_top])
    cax.set_position([x_cax, y_top, c_w, h_top])
    ax_c.set_position([x_a + 0.012, 0.068, (x_cax + c_w) - (x_a + 0.012), 0.388])

    # --- Panels A & B: WTC Heatmaps ---
    n_f, n_t = 220, 960
    freqs = np.geomspace(0.05, 1.48, n_f)
    times = np.linspace(0.0, 1.0, n_t)

    wtc_real = _build_wtc_field(freqs, times, is_real=True, seed=4201)
    wtc_pseudo = _build_wtc_field(freqs, times, is_real=False, seed=8409)

    for ax, data, title, show_ylabel in (
        (ax_a, wtc_real, "真实配对序列小波相干谱", True),
        (ax_b, wtc_pseudo, "伪随机对照序列小波相干谱", False),
    ):
        im = ax.pcolormesh(
            times,
            freqs,
            data,
            cmap=theme["cmap"],
            vmin=0.0,
            vmax=1.0,
            shading="gouraud",
            rasterized=True,
        )
        ax.set_yscale("log")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.05, 1.48)
        ax.set_facecolor("#FFFFFF")

        ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
        ax.set_yticks([0.1, 1.0])
        ax.set_yticklabels([r"$10^{-1}$", r"$10^{0}$"])
        ax.yaxis.set_minor_locator(
            mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12)
        )
        ax.yaxis.set_minor_formatter(mticker.NullFormatter())

        ax.tick_params(
            axis="both",
            which="major",
            direction="in",
            length=4.0,
            width=0.8,
            labelsize=10.5,
            colors="#202020",
            pad=4,
            top=False,
            right=False,
        )
        ax.tick_params(
            axis="y",
            which="minor",
            direction="in",
            length=2.2,
            width=0.65,
            colors="#444444",
            right=False,
        )
        for sp in ax.spines.values():
            sp.set_color("#262626")
            sp.set_linewidth(0.85)

        ax.set_xlabel("归一化时间", fontsize=11.5, labelpad=4, color="#181818")
        if show_ylabel:
            ax.set_ylabel("频率 (mHz)", fontsize=11.5, labelpad=4, color="#181818")
        ax.set_title(title, fontsize=12.0, fontweight="bold", pad=6.5, color="#111111")

    # Shared colorbar
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks(np.arange(0.1, 1.0, 0.1))
    cb.ax.set_yticklabels([f"{v:.1f}" for v in np.arange(0.1, 1.0, 0.1)])
    cb.ax.tick_params(
        axis="y",
        direction="in",
        length=3.5,
        width=0.75,
        labelsize=9.8,
        colors="#202020",
        pad=4,
    )
    cb.outline.set_edgecolor("#262626")
    cb.outline.set_linewidth(0.8)

    # --- Panel C: Permutation Test Histogram ---
    null_vals, null_mean, null_sd, obs_real = _generate_permutation_data()
    bins = np.linspace(0.339, 0.384, 42)
    ax_c.hist(
        null_vals,
        bins=bins,
        color=theme["hist_face"],
        edgecolor=theme["hist_edge"],
        linewidth=0.75,
        alpha=0.95,
        zorder=3,
    )

    # Grid behind histogram bars
    ax_c.grid(True, which="major", axis="both", color="#D8DCE0", linewidth=0.65, zorder=1)
    ax_c.set_axisbelow(True)

    # Vertical reference lines
    ax_c.axvline(
        null_mean,
        color=theme["line_ref"],
        linestyle=(0, (4.5, 2.8)),
        linewidth=2.0,
        zorder=5,
    )
    ax_c.axvline(
        null_mean + null_sd,
        color=theme["line_ref"],
        linestyle=(0, (1.2, 2.0)),
        linewidth=1.55,
        zorder=5,
    )
    ax_c.axvline(
        null_mean - null_sd,
        color=theme["line_ref"],
        linestyle=(0, (1.2, 2.0)),
        linewidth=1.55,
        zorder=5,
    )
    ax_c.axvline(
        obs_real,
        color=theme["line_obs"],
        linestyle="-",
        linewidth=2.6,
        zorder=6,
    )

    ax_c.set_xlim(0.3368, 0.3872)
    ax_c.set_ylim(0, 800)
    x_ticks_c = np.arange(0.34, 0.386, 0.005)
    ax_c.set_xticks(x_ticks_c)
    ax_c.xaxis.set_major_formatter(mticker.FuncFormatter(_fmt_x_hist))
    ax_c.set_yticks(np.arange(0, 801, 100))

    ax_c.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.5,
        width=0.8,
        labelsize=10.5,
        colors="#202020",
        pad=4.5,
        top=True,
        right=True,
    )
    for sp in ax_c.spines.values():
        sp.set_color("#262626")
        sp.set_linewidth(0.85)

    ax_c.set_xlabel("组间平均相干性", fontsize=11.5, labelpad=4, color="#181818")
    ax_c.set_ylabel("频数", fontsize=11.5, labelpad=5, color="#181818")
    ax_c.set_title(
        "置换检验结果（置换次数=10000），$p$=0.0004",
        fontsize=12.2,
        fontweight="bold",
        pad=6.5,
        color="#111111",
    )

    # Boxed legend inside left-middle of Panel C
    leg_handles = [
        Patch(facecolor=theme["hist_face"], edgecolor=theme["hist_edge"], linewidth=0.75, label="零假设分布"),
        Line2D([0], [0], color=theme["line_ref"], linestyle=(0, (4.5, 2.8)), linewidth=1.8, label="零假设均值"),
        Line2D([0], [0], color=theme["line_ref"], linestyle=(0, (1.2, 2.0)), linewidth=1.5, label="零假设 +1 SD"),
        Line2D([0], [0], color=theme["line_ref"], linestyle=(0, (1.2, 2.0)), linewidth=1.5, label="零假设 −1 SD"),
        Line2D([0], [0], color=theme["line_obs"], linestyle="-", linewidth=2.4, label="真实观测值"),
    ]
    leg = ax_c.legend(
        handles=leg_handles,
        loc="center left",
        bbox_to_anchor=(0.015, 0.50),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#444444",
        framealpha=0.96,
        fontsize=9.4,
        handlelength=2.8,
        handletextpad=0.6,
        labelspacing=0.38,
        borderpad=0.48,
    )
    leg.get_frame().set_linewidth(0.8)

    # Bold panel letters A, B, C aligned cleanly like Current Biology
    fig.text(0.016, 0.986, "A", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top", fontfamily="DejaVu Sans")
    fig.text(0.493, 0.986, "B", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top", fontfamily="DejaVu Sans")
    fig.text(0.016, 0.482, "C", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top", fontfamily="DejaVu Sans")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00072.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
