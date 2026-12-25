import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(hex_or_rgb, weight_color):
    rgb = np.array(to_rgb(hex_or_rgb), dtype=float)
    return tuple((1.0 - weight_color) + weight_color * rgb)


def _resolve_colors():
    default_c1 = "#1C64EA"
    default_c2 = "#FF4A05"
    default_bg1 = "#EEF8FA"
    default_bg2 = "#FFE5DC"
    default_raw1 = "#9DBDF2"
    default_raw2 = "#FFB499"
    default_ref_low = "#3A4652"

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else "#D95F02"
        bg1 = _blend_with_white(c1, 0.16)
        bg2 = _blend_with_white(c2, 0.16)
        raw1 = _blend_with_white(c1, 0.42)
        raw2 = _blend_with_white(c2, 0.42)
        return c1, c2, bg1, bg2, raw1, raw2, default_ref_low

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c1 = cmap(0.22)[:3]
        c2 = cmap(0.78)[:3]
        bg1 = _blend_with_white(c1, 0.16)
        bg2 = _blend_with_white(c2, 0.16)
        raw1 = _blend_with_white(c1, 0.42)
        raw2 = _blend_with_white(c2, 0.42)
        return c1, c2, bg1, bg2, raw1, raw2, default_ref_low

    return default_c1, default_c2, default_bg1, default_bg2, default_raw1, default_raw2, default_ref_low


def _build_series(t, anchors, rng, noise_s1, noise_s2, spike_s1, spike_s2,
                  floor_s2=None, smooth_sigma=7.0, spike_boost_window=None):
    ax_t = np.array([p[0] for p in anchors], dtype=float)
    ax_y = np.array([p[1] for p in anchors], dtype=float)
    base = np.interp(t, ax_t, ax_y)
    # Add gentle mesoscale drift to the smooth baseline
    drift = gaussian_filter1d(rng.normal(0.0, 1.0, len(t)), sigma=18.0)
    drift = drift / (np.std(drift) + 1e-9)

    mask1 = t <= 1.5
    mask2 = t > 1.5

    drift_amp = np.where(mask1, noise_s1 * 0.45, noise_s2 * 0.35)
    smooth_target = base + drift * drift_amp

    # High-frequency raw trajectory fluctuations
    raw = smooth_target.copy()
    hf1 = rng.normal(0.0, noise_s1, mask1.sum())
    hf2 = rng.normal(0.0, noise_s2, mask2.sum())

    # Occasional sharp excursions mirroring real time-series bursts
    burst1 = rng.standard_t(df=4.2, size=mask1.sum()) * spike_s1
    burst2 = rng.standard_t(df=4.5, size=mask2.sum()) * spike_s2
    burst1 = np.clip(burst1, -3.0 * noise_s1, 3.2 * noise_s1)
    burst2 = np.clip(burst2, -2.6 * noise_s2, 3.2 * noise_s2)

    raw[mask1] += 0.55 * hf1 + 0.55 * burst1
    raw[mask2] += 0.55 * hf2 + 0.55 * burst2

    if spike_boost_window is not None:
        w0, w1, amp, up_bias = spike_boost_window
        wm = (t >= w0) & (t <= w1)
        raw[wm] += np.abs(rng.normal(0.0, amp, wm.sum())) * up_bias + rng.normal(0.0, amp * 0.4, wm.sum())

    if floor_s2 is not None:
        # Skew stage 2 slightly upward like TM3 reference while keeping lower floor soft
        below = mask2 & (raw < floor_s2)
        raw[below] = floor_s2 + 0.15 * (raw[below] - floor_s2)
        # Occasional upward excursions in stage 2
        up_m = mask2 & (rng.random(len(t)) < 0.18)
        raw[up_m] += np.abs(rng.normal(0.0, noise_s2 * 1.15, up_m.sum()))

    # Keep the sharp drop right at the phase boundary faithful
    smooth = np.empty_like(raw)
    smooth[mask1] = gaussian_filter1d(raw[mask1], sigma=smooth_sigma)
    smooth[mask2] = gaussian_filter1d(raw[mask2], sigma=smooth_sigma)
    # Re-center smooth curve gently toward anchor base at transition edge to match continuous look
    edge_blend = np.exp(-((t - 1.5) / 0.06) ** 2)
    smooth = (1.0 - 0.55 * edge_blend) * smooth + (0.55 * edge_blend) * base
    return raw, smooth


def make_figure(out_png: Path):
    c1, c2, bg1, bg2, raw1, raw2, ref_low_color = _resolve_colors()
    rng = np.random.default_rng(20250551)

    t = np.linspace(0.04, 5.0, 3100)
    idx_split = int(np.searchsorted(t, 1.5))

    # Panel specifications matching reference geometry & visual curves
    panels = [
        {
            "title": "整体系统",
            "ylim": (0.64, 6.0),
            "yticks": [1, 2, 3, 4, 5, 6],
            "ref_high": 3.40,
            "ref_low": 1.24,
            "rect": [0.104, 0.701, 0.846, 0.248],
            "show_xlabel": False,
            "anchors": [
                (0.04, 3.32), (0.17, 3.85), (0.28, 3.55), (0.42, 3.50), (0.52, 3.42),
                (0.57, 2.98), (0.70, 3.38), (0.86, 3.12), (1.00, 3.04), (1.14, 3.42),
                (1.22, 3.64), (1.35, 3.74), (1.44, 2.95), (1.50, 2.72),
                (1.56, 2.66), (1.65, 2.15), (1.82, 2.18), (2.00, 2.22), (2.15, 2.10),
                (2.30, 2.34), (2.48, 2.28), (2.70, 2.02), (2.95, 2.08), (3.18, 2.06),
                (3.32, 2.22), (3.48, 2.58), (3.61, 2.10), (3.73, 2.40), (3.88, 1.98),
                (4.20, 2.02), (4.55, 1.98), (4.82, 2.04), (5.00, 2.08),
            ],
            "noise": (0.38, 0.16, 0.34, 0.16),
            "floor_s2": None,
            "boost": (3.36, 3.64, 0.18, 0.55),
            "ref_high_pad": 0.08,
            "ref_low_pad": 0.04,
        },
        {
            "title": "模块 M3",
            "ylim": (-0.14, 4.0),
            "yticks": [0, 1, 2, 3, 4],
            "ref_high": 1.96,
            "ref_low": 0.56,
            "rect": [0.104, 0.409, 0.846, 0.245],
            "show_xlabel": False,
            "anchors": [
                (0.04, 1.95), (0.16, 2.08), (0.28, 1.92), (0.37, 1.76), (0.48, 1.96),
                (0.62, 1.95), (0.76, 2.02), (0.88, 1.74), (1.02, 1.98), (1.16, 2.18),
                (1.30, 1.98), (1.42, 1.99), (1.50, 2.00),
                (1.54, 2.10), (1.64, 1.12), (1.80, 1.08), (1.96, 1.12), (2.12, 1.38),
                (2.26, 1.24), (2.40, 1.04), (2.56, 0.86), (2.75, 0.82), (2.98, 0.86),
                (3.22, 0.88), (3.42, 0.96), (3.55, 1.04), (3.68, 0.72), (3.85, 0.78),
                (4.06, 0.68), (4.26, 0.86), (4.50, 0.96), (4.78, 0.94), (5.00, 1.02),
            ],
            "noise": (0.29, 0.25, 0.26, 0.24),
            "floor_s2": 0.56,
            "boost": (1.52, 2.55, 0.16, 0.60),
            "ref_high_pad": 0.07,
            "ref_low_pad": 0.04,
        },
        {
            "title": "模块 M6",
            "ylim": (0.70, 10.0),
            "yticks": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "ref_high": 7.35,
            "ref_low": 1.58,
            "rect": [0.104, 0.085, 0.846, 0.273],
            "show_xlabel": True,
            "anchors": [
                (0.04, 6.95), (0.18, 7.88), (0.31, 7.30), (0.44, 7.12), (0.52, 7.05),
                (0.57, 5.98), (0.70, 6.62), (0.86, 6.42), (1.00, 6.18), (1.14, 6.85),
                (1.24, 7.25), (1.35, 7.82), (1.44, 5.85), (1.50, 5.38),
                (1.55, 5.35), (1.66, 4.18), (1.84, 4.10), (2.06, 3.85), (2.22, 4.35),
                (2.40, 4.28), (2.52, 4.52), (2.75, 4.00), (3.00, 4.15), (3.24, 4.18),
                (3.38, 4.44), (3.50, 5.08), (3.62, 4.15), (3.73, 4.60), (3.88, 4.08),
                (4.20, 4.12), (4.55, 4.15), (4.82, 4.18), (5.00, 4.24),
            ],
            "noise": (0.68, 0.39, 0.62, 0.36),
            "floor_s2": None,
            "boost": (3.36, 3.64, 0.32, 0.50),
            "ref_high_pad": 0.16,
            "ref_low_pad": 0.08,
        },
    ]

    fig = plt.figure(figsize=(6.995, 7.10), facecolor="#FFFFFF")

    for spec in panels:
        ax = fig.add_axes(spec["rect"])
        ax.set_facecolor("#FFFFFF")

        # Background stage shading (x in [0, 1.5] vs [1.5, 5.0])
        ax.axvspan(0.0, 1.5, facecolor=bg1, edgecolor="none", zorder=0)
        ax.axvspan(1.5, 5.0, facecolor=bg2, edgecolor="none", zorder=0)
        ax.axvline(1.5, color="#D8D4D2", linewidth=0.55, alpha=0.65, zorder=0.5)

        # Reference horizontal dashed lines
        ax.axhline(spec["ref_high"], color=c1, linestyle=(0, (3.2, 2.2)), linewidth=0.85, zorder=1.5)
        ax.axhline(spec["ref_low"], color=ref_low_color, linestyle=(0, (3.2, 2.2)), linewidth=0.85, zorder=1.5)

        # Generate and plot time series
        ns1, ns2, ss1, ss2 = spec["noise"]
        raw, smooth = _build_series(
            t, spec["anchors"], rng,
            noise_s1=ns1, noise_s2=ns2, spike_s1=ss1, spike_s2=ss2,
            floor_s2=spec["floor_s2"], smooth_sigma=11.0,
            spike_boost_window=spec["boost"],
        )
        # Keep raw inside axis bounds cleanly
        lo, hi = spec["ylim"]
        raw = np.clip(raw, lo + 0.02 * (hi - lo), hi - 0.02 * (hi - lo))

        # Raw high-frequency fluctuation trace
        ax.plot(t[: idx_split + 1], raw[: idx_split + 1], color=raw1, linewidth=0.52, alpha=0.92, zorder=2.0)
        ax.plot(t[idx_split:], raw[idx_split:], color=raw2, linewidth=0.52, alpha=0.92, zorder=2.0)

        # Smoothed trend curve
        ax.plot(t[: idx_split + 1], smooth[: idx_split + 1], color=c1, linewidth=1.35, zorder=3.0)
        ax.plot(t[idx_split:], smooth[idx_split:], color=c2, linewidth=1.35, zorder=3.0)

        # Right-aligned state annotations
        ax.text(
            4.94, spec["ref_high"] + spec["ref_high_pad"], "活跃状态",
            color=c1, fontsize=9.6, fontweight="normal",
            ha="right", va="bottom", zorder=4.0,
        )
        ax.text(
            4.94, spec["ref_low"] - spec["ref_low_pad"], "静默状态",
            color="#555B61", fontsize=9.4, fontweight="normal",
            ha="right", va="top", zorder=4.0,
        )

        # Panel title inside top center (matching reference position)
        ax.text(
            0.465, 0.90, spec["title"],
            transform=ax.transAxes,
            ha="center", va="center",
            fontsize=14.0, fontweight="bold", color="#111111", zorder=5.0,
        )

        # Axes limits, ticks, labels
        ax.set_xlim(0.0, 5.0)
        ax.set_ylim(lo, hi)
        ax.set_xticks([0, 1, 2, 3, 4, 5])
        ax.set_xticklabels(["0", "1", "2", "3", "4", "5"], fontsize=9.8, color="#111111")
        ax.set_yticks(spec["yticks"])
        ax.set_yticklabels([str(v) for v in spec["yticks"]], fontsize=9.8, color="#111111")

        ax.set_ylabel("均方根偏差 (Å)", fontsize=11.0, fontweight="bold", color="#111111", labelpad=5)
        if spec["show_xlabel"]:
            ax.set_xlabel("时间 (μs)", fontsize=11.2, fontweight="bold", color="#111111", labelpad=4)

        # Spines & ticks styling
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")
        ax.tick_params(axis="both", direction="out", length=4.2, width=0.85, color="#111111", pad=3.0)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_path)
