import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    else:
        hm_cmap = LinearSegmentedColormap.from_list(
            "d00532_rose_plum",
            [
                (0.00, "#FFFFFF"),
                (0.16, "#F7E2E8"),
                (0.36, "#EAB2C4"),
                (0.58, "#D97AA1"),
                (0.76, "#BC3C86"),
                (0.90, "#75176B"),
                (1.00, "#380747"),
            ],
        )

    if use_recolor:
        pal = get_palette("auto")
        # Ensure at least 8 distinct colors by cycling
        def p(i):
            return pal[i % len(pal)]
        colors = {
            "ch1": p(0),
            "ch2": p(2),
            "ch3": p(1),
            "box_face": p(3),
            "box_edge": "#252530",
            "track_m1_peak": "#252530",
            "track_m1_cov": p(2),
            "track_m1_bg": "#D9D9DC",
            "track_m2_peak": p(4),
            "track_m2_cov": p(0),
            "track_m2_bg": "#D9D9DC",
            "track_pulse": p(1),
            "arrow_green": p(2),
            "profile_line": p(1),
            "venn4": [p(1), p(3), p(2), p(0)],
            "venn2": ["#B2B4B8", p(1)],
            "venn_g1": [p(0), p(5), p(2)],
            "venn_g2": [p(1), p(3), p(2)],
        }
    else:
        colors = {
            "ch1": "#E6403B",
            "ch2": "#46B234",
            "ch3": "#3A54A4",
            "box_face": "#CFCFD1",
            "box_edge": "#252530",
            "track_m1_peak": "#1F1F24",
            "track_m1_cov": "#6DA668",
            "track_m1_bg": "#DFDFE2",
            "track_m2_peak": "#7A282D",
            "track_m2_cov": "#E68A6E",
            "track_m2_bg": "#E1E1E3",
            "track_pulse": "#3A58B5",
            "arrow_green": "#4FA84A",
            "profile_line": "#4F5684",
            "venn4": ["#8A9AD0", "#F3BA78", "#8AB886", "#EE9B74"],
            "venn2": ["#B4B6B9", "#6C72C2"],
            "venn_g1": ["#F28A73", "#ECE06E", "#7DC779"],
            "venn_g2": ["#7D81C5", "#7FC9E0", "#7EC878"],
        }
    return hm_cmap, colors


def _clean_ax(ax, left=True, bottom=True, top=False, right=False):
    ax.spines["top"].set_visible(top)
    ax.spines["right"].set_visible(right)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    for sp in ax.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#222226")
    ax.tick_params(axis="both", which="both", labelsize=6.8, length=2.5, width=0.6, pad=1.8, color="#222226")


def _make_fiber_image(rng, x_len, h, peaks_ch1, peaks_ch2, strand_y_offsets, ch_rgbs, intensity_boost=1.0):
    """Synthesize a crisp black-background fluorescence strip image (H, W, 3)."""
    x = np.linspace(0, 1, x_len)
    y = np.linspace(0, 1, h)
    yy, xx = np.meshgrid(y, x, indexing="ij")

    def make_channel(peaks, base_level=0.0, width_y=0.18, seed_shift=0.0):
        img = np.zeros((h, x_len), dtype=float)
        # Underlying thin fiber signal
        for sy in strand_y_offsets:
            wobble = 0.045 * np.sin(2 * np.pi * (xx * 2.3 + seed_shift)) + 0.025 * np.cos(2 * np.pi * (xx * 5.7 + seed_shift * 2))
            fiber = np.exp(-0.5 * ((yy - (sy + wobble)) / width_y) ** 2)
            noise_x = gaussian_filter1d(rng.uniform(0.45, 1.0, x_len), sigma=5.0)
            img += base_level * fiber * noise_x[None, :]
        # Bright localized puncta/segments
        for cx, sx, amp, sy in peaks:
            seg = np.exp(-0.5 * ((xx - cx) / sx) ** 2) * np.exp(-0.5 * ((yy - sy) / (width_y * 1.15)) ** 2)
            speck = gaussian_filter(rng.uniform(0.6, 1.2, (h, x_len)), sigma=(0.8, 2.2))
            img += amp * seg * speck
        img = gaussian_filter(img, sigma=(0.7, 1.6))
        img = np.clip(img * intensity_boost, 0.0, 1.0)
        return img

    c1 = make_channel(peaks_ch1, base_level=0.04, width_y=0.14, seed_shift=0.2)
    c2 = make_channel(peaks_ch2, base_level=0.05, width_y=0.13, seed_shift=1.1)
    c3 = make_channel(
        [(0.28, 0.16, 0.35, strand_y_offsets[0]), (0.68, 0.18, 0.35, strand_y_offsets[-1])],
        base_level=0.48,
        width_y=0.11,
        seed_shift=2.3,
    )
    # Apply dark gaps in channel 3 where needed
    rgb1 = np.clip(c1[..., None] * np.array(ch_rgbs[0])[None, None, :], 0, 1)
    rgb2 = np.clip(c2[..., None] * np.array(ch_rgbs[1])[None, None, :], 0, 1)
    rgb3 = np.clip(c3[..., None] * np.array(ch_rgbs[2])[None, None, :], 0, 1)
    merge = np.clip(rgb1 + rgb2 + rgb3 * 0.9, 0, 1)
    return rgb1, rgb2, rgb3, merge, c1, c2, c3


def _draw_panel_a(fig, colors, rng):
    fig.text(0.015, 0.986, "a", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")

    col_specs = [
        ("基准", 0.168, 0.200),
        ("扰动 A", 0.382, 0.200),
        ("扰动 B", 0.596, 0.200),
    ]
    ch_rgbs = [to_rgb(colors["ch1"]), to_rgb(colors["ch2"]), to_rgb(colors["ch3"])]
    W, H = 360, 26

    # Distinct realistic patterns for the 3 columns matching original
    fiber_configs = [
        # UT (基准)
        {
            "peaks1": [(0.08, 0.032, 0.95, 0.35), (0.74, 0.045, 0.92, 0.42), (0.94, 0.025, 0.85, 0.45)],
            "peaks2": [(0.55, 0.018, 0.35, 0.38)],
            "strands": [0.32, 0.68],
            "profile_mod": ("ut",),
        },
        # 1 mM HU (扰动 A)
        {
            "peaks1": [(0.23, 0.065, 0.92, 0.48), (0.76, 0.035, 0.88, 0.52)],
            "peaks2": [(0.19, 0.070, 0.98, 0.48), (0.48, 0.038, 0.92, 0.50), (0.76, 0.042, 0.90, 0.52)],
            "strands": [0.46, 0.58],
            "profile_mod": ("hu",),
        },
        # 5 uM APH (扰动 B)
        {
            "peaks1": [(0.56, 0.022, 0.98, 0.50)],
            "peaks2": [(0.58, 0.038, 0.95, 0.52), (0.82, 0.055, 0.55, 0.52)],
            "strands": [0.50, 0.58],
            "profile_mod": ("aph",),
        },
    ]

    row_labels_img = ["通道 1", "通道 2", "通道 3", "合成图"]
    row_labels_prof = ["通道 1", "通道 2", "通道 3"]

    img_tops = [0.966, 0.9545, 0.943, 0.9315]
    img_h = 0.0106
    prof_bottoms = [0.9165, 0.903, 0.8895]
    prof_h = 0.0118

    # Row labels on the left of Col 1
    for lbl, yt in zip(row_labels_img, img_tops):
        fig.text(0.160, yt + img_h * 0.5, lbl, fontsize=6.9, ha="right", va="center", color="#222226")
    for lbl, yb in zip(row_labels_prof, prof_bottoms):
        fig.text(0.160, yb + prof_h * 0.5, lbl, fontsize=6.9, ha="right", va="center", color="#222226")

    fig.text(
        0.105, 0.909, "滑动平均\n强度 (a.u.)", fontsize=6.8, ha="center", va="center",
        rotation=90, color="#222226", linespacing=1.15
    )

    x_prof = np.linspace(0, 1, 240)
    for col_idx, ((title, x0, cw), cfg) in enumerate(zip(col_specs, fiber_configs)):
        fig.text(x0 + cw / 2, 0.980, title, fontsize=7.8, ha="center", va="bottom", color="#111111")

        rgb1, rgb2, rgb3, merge, _, _, _ = _make_fiber_image(
            rng, W, H, cfg["peaks1"], cfg["peaks2"], cfg["strands"], ch_rgbs, intensity_boost=1.08
        )
        # Add black bar inside UT ch3 / merge to emulate gap in reference
        if col_idx == 0:
            pass
        elif col_idx == 2:
            # Tiny clean scale bar at bottom-right of Merge
            merge[-4:-2, -32:-4, :] = 0.0

        for r_idx, (img_arr, yt) in enumerate(zip([rgb1, rgb2, rgb3, merge], img_tops)):
            ax = fig.add_axes([x0, yt, cw, img_h])
            ax.imshow(img_arr, aspect="auto", interpolation="bilinear")
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(False)
            # Small white/black scale bar below Merge right edge on col 3
            if col_idx == 2 and r_idx == 3:
                ax.plot([W - 42, W - 4], [H + 2.5, H + 2.5], color="#111111", lw=1.2, clip_on=False)

        # Moving average profiles matching original shapes closely
        if col_idx == 0:
            p1 = 0.85 * np.exp(-((x_prof - 0.08) / 0.045) ** 2) + 0.92 * np.exp(-((x_prof - 0.72) / 0.065) ** 2) + 0.65 * np.exp(-((x_prof - 0.93) / 0.035) ** 2)
            p2 = 0.06 * np.exp(-((x_prof - 0.56) / 0.045) ** 2) + 0.02
            p3 = np.where((x_prof > 0.76) & (x_prof < 0.85), 0.12, 0.78 + 0.08 * np.sin(x_prof * 17))
            p3 = gaussian_filter1d(p3, sigma=3.0)
            p3[x_prof < 0.03] = 0.18
        elif col_idx == 1:
            p1 = 0.90 * np.exp(-((x_prof - 0.22) / 0.085) ** 2) + 0.78 * np.exp(-((x_prof - 0.75) / 0.055) ** 2) + 0.04
            p2 = 0.96 * np.exp(-((x_prof - 0.20) / 0.075) ** 2) + 0.72 * np.exp(-((x_prof - 0.45) / 0.050) ** 2) + 0.84 * np.exp(-((x_prof - 0.74) / 0.055) ** 2) + 0.03
            p3 = 0.80 * np.exp(-((x_prof - 0.24) / 0.14) ** 2) + 0.65 * np.exp(-((x_prof - 0.58) / 0.11) ** 2) + 0.75 * np.exp(-((x_prof - 0.88) / 0.08) ** 2)
            p3 = np.clip(p3, 0.04, 0.92)
            p3[x_prof > 0.93] = 0.0
        else:
            p1 = 0.96 * np.exp(-((x_prof - 0.55) / 0.028) ** 2) + 0.04
            p2 = 0.88 * np.exp(-((x_prof - 0.58) / 0.055) ** 2) + 0.42 * np.exp(-((x_prof - 0.81) / 0.068) ** 2) + 0.08
            p3 = 0.70 + 0.10 * np.sin(x_prof * 14 + 0.5)
            p3 = np.where((x_prof > 0.53) & (x_prof < 0.61), 0.35, p3)
            p3 = gaussian_filter1d(p3, sigma=3.0)
            p3[:4] = 0.22

        prof_colors = [colors["ch1"], colors["ch2"], colors["ch3"]]
        for p_arr, pcol, yb in zip([p1, p2, p3], prof_colors, prof_bottoms):
            ax = fig.add_axes([x0, yb, cw, prof_h])
            p_arr = np.clip(p_arr, 0, 1.0)
            ax.fill_between(x_prof, 0, p_arr, color=pcol, alpha=0.92, linewidth=0.5, edgecolor=pcol)
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1.08)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["left"].set_visible(False)
            ax.spines["bottom"].set_linewidth(0.55)
            ax.spines["bottom"].set_color("#333338")


def _draw_panel_b(fig, colors, rng):
    fig.text(0.015, 0.868, "b", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")

    ax = fig.add_axes([0.082, 0.735, 0.172, 0.118])
    labels = ["基准", "低强 A", "高强 A", "工况 B", "工况 C", "工况 D"]

    # Skewed positive distributions resembling H3K9me3 intensities at EdU spots
    specs = [
        (4.0, 2.2, 2.0, 32, 0.90),    # 基准
        (21.0, 13.0, 2.2, 118, 0.88), # 低强 A
        (33.0, 20.0, 3.0, 132, 0.88), # 高强 A
        (25.0, 15.0, 2.8, 120, 0.90), # 工况 B
        (22.0, 14.0, 2.0, 112, 0.90), # 工况 C
        (25.0, 18.0, 2.2, 126, 0.90), # 工况 D
    ]
    data = []
    for med, iqr_scale, lo, hi, shape in specs:
        vals = rng.lognormal(mean=np.log(max(med, 1.0)), sigma=0.62 if med > 10 else 0.72, size=180)
        # Scale slightly to match target range
        vals = np.clip(vals, lo, hi * 0.82)
        if med > 10:
            outliers = rng.uniform(hi * 0.72, hi, size=5)
        else:
            outliers = rng.uniform(18, 29, size=4)
        data.append(np.concatenate([vals, outliers]))

    positions = np.arange(1, 7)
    bp = ax.boxplot(
        data,
        positions=positions,
        widths=0.62,
        patch_artist=True,
        showmeans=True,
        meanprops={"marker": "+", "markeredgecolor": "#111111", "markersize": 3.8, "markeredgewidth": 0.75},
        medianprops={"color": "#111111", "linewidth": 0.9},
        boxprops={"facecolor": colors["box_face"], "edgecolor": colors["box_edge"], "linewidth": 0.75},
        whiskerprops={"color": colors["box_edge"], "linewidth": 0.7},
        capprops={"color": colors["box_edge"], "linewidth": 0.7},
        flierprops={"marker": "o", "markerfacecolor": "#111111", "markeredgecolor": "none", "markersize": 2.0},
    )
    _ = bp

    # Significance brackets matching original
    brackets = [
        (1, 2, 152, "****"),
        (1, 3, 168, "****"),
        (2, 3, 162, "*"),
        (1, 4, 183, "****"),
        (1, 5, 198, "****"),
        (1, 6, 213, "****"),
    ]
    for x1, x2, y, txt in brackets:
        ax.plot([x1, x2], [y, y], color="#222226", lw=0.6)
        ax.text((x1 + x2) / 2, y + 1.0, txt, ha="center", va="bottom", fontsize=6.4, color="#111111")

    ax.set_ylim(0, 232)
    ax.set_xlim(0.35, 6.65)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=6.6, color="#222226")
    ax.set_yticks([0, 50, 100, 150, 200])
    ax.set_ylabel("通道 1 点位处\n通道 2 强度 (a.u.)", fontsize=6.9, color="#222226", labelpad=3)
    _clean_ax(ax, left=True, bottom=True, top=False, right=False)


def _draw_panel_c(fig, colors, rng):
    fig.text(0.285, 0.868, "c", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")

    # Top timeline schematic
    ax_sch = fig.add_axes([0.34, 0.834, 0.43, 0.046])
    ax_sch.set_xlim(0, 10)
    ax_sch.set_ylim(0, 3.8)
    ax_sch.axis("off")

    # Horizontal arrows
    ag = colors["arrow_green"]
    # Top row: UT (基准)
    ax_sch.plot([1.0, 5.2], [2.42, 2.42], color="#55555C", lw=0.6, ls="--")
    ax_sch.annotate("", xy=(6.55, 2.42), xytext=(5.2, 2.42), arrowprops=dict(arrowstyle="-|>", color=ag, lw=1.15, mutation_scale=7))
    ax_sch.text(5.88, 2.58, "脉冲标记\n20 min", ha="center", va="bottom", fontsize=6.0, color="#222226", linespacing=1.06)
    ax_sch.text(6.72, 2.42, "基准", ha="left", va="center", fontsize=6.8, color="#111111")

    # Bottom row: HU (扰动 A)
    ax_sch.plot([1.0, 1.8], [0.65, 0.65], color="#55555C", lw=0.6, ls="--")
    ax_sch.annotate("", xy=(3.15, 0.65), xytext=(1.8, 0.65), arrowprops=dict(arrowstyle="-|>", color=ag, lw=1.15, mutation_scale=7))
    ax_sch.text(2.47, 0.82, "脉冲标记\n20 min", ha="center", va="bottom", fontsize=6.0, color="#222226", linespacing=1.06)
    ax_sch.annotate("", xy=(6.55, 0.65), xytext=(3.15, 0.65), arrowprops=dict(arrowstyle="-|>", color=ag, lw=1.15, mutation_scale=7))
    ax_sch.text(4.85, 0.82, "扰动 A\n60 min", ha="center", va="bottom", fontsize=6.0, color="#222226", linespacing=1.06)
    ax_sch.text(6.72, 0.65, "扰动 A", ha="left", va="center", fontsize=6.8, color="#111111")

    # Locus header
    fig.text(0.548, 0.824, "区间 1: 79817464–79822022", fontsize=7.2, ha="center", va="bottom", color="#111111")

    x0, cw = 0.342, 0.415
    n_bins = 280
    x = np.linspace(79817.46, 79822.02, n_bins)

    # Synthetic realistic signal tracks matching Fig 1c
    t1_ut = np.zeros(n_bins)
    t2_hu = np.zeros(n_bins)

    # ChIC coverage bars (grey UT, green HU)
    cov_m1_ut = np.clip(rng.gamma(0.45, 0.14, n_bins), 0, 0.72)
    cov_m1_ut = np.where(rng.random(n_bins) < 0.38, cov_m1_ut, 0.0)
    cov_m1_hu = np.clip(rng.gamma(0.45, 0.18, n_bins), 0, 0.88)
    cov_m1_hu += 0.38 * np.exp(-((x - 79818.18) / 0.12) ** 2) + 0.42 * np.exp(-((x - 79819.36) / 0.14) ** 2)
    cov_m1_hu = np.where((rng.random(n_bins) < 0.48) | (cov_m1_hu > 0.25), cov_m1_hu, 0.0)

    # Rep-ChIC peaks (maroon)
    t4_ut = np.zeros(n_bins)
    t5_hu = (
        0.92 * np.exp(-((x - 79818.18) / 0.085) ** 2)
        + 0.38 * np.exp(-((x - 79820.38) / 0.045) ** 2)
        + 0.78 * np.exp(-((x - 79821.18) / 0.055) ** 2)
    )
    t5_hu = np.where(t5_hu > 0.08, t5_hu * rng.uniform(0.7, 1.15, n_bins), 0.0)
    t5_hu = np.clip(t5_hu, 0, 1.0)

    # Rep-ChIC coverage (grey UT, salmon-red HU)
    cov_m2_ut = np.clip(rng.gamma(0.35, 0.10, n_bins), 0, 0.45)
    cov_m2_ut = np.where(rng.random(n_bins) < 0.30, cov_m2_ut, 0.0)
    cov_m2_hu = np.clip(rng.gamma(0.35, 0.14, n_bins), 0, 0.65)
    cov_m2_hu += (
        0.72 * np.exp(-((x - 79818.18) / 0.12) ** 2)
        + 0.35 * np.exp(-((x - 79820.42) / 0.10) ** 2)
        + 0.85 * np.exp(-((x - 79821.22) / 0.10) ** 2)
        + 0.45 * np.exp(-((x - 79821.82) / 0.12) ** 2)
    )
    cov_m2_hu = np.where((rng.random(n_bins) < 0.42) | (cov_m2_hu > 0.25), cov_m2_hu, 0.0)

    # BrdU-HU seq (royal blue, filled)
    pulse_sig = (
        18.5 * np.exp(-((x - 79818.22) / 0.28) ** 2)
        + 10.5 * np.exp(-((x - 79819.12) / 0.38) ** 2)
        + 8.0 * np.exp(-((x - 79819.75) / 0.22) ** 2)
        + 11.2 * np.exp(-((x - 79820.52) / 0.32) ** 2)
        + 15.8 * np.exp(-((x - 79821.35) / 0.26) ** 2)
        + 21.0 * np.exp(-((x - 79821.92) / 0.18) ** 2)
        + 2.8
    )
    pulse_sig = np.clip(gaussian_filter1d(pulse_sig + rng.uniform(-1.5, 2.2, n_bins), sigma=1.1), 1.5, 26.0)

    # Vertical positions of 7 tracks (generous vertical gaps so 0/1.01 never touch)
    tracks = [
        (0.810, 0.0085, "fill", t1_ut, colors["track_m1_peak"], (0, 1.01), "基准", ["0", "1.01"]),
        (0.793, 0.0085, "fill", t2_hu, colors["track_m1_peak"], (0, 1.01), "扰动 A", ["0", "1.01"]),
        (0.774, 0.0155, "overlay", (cov_m1_ut, cov_m1_hu), (colors["track_m1_bg"], colors["track_m1_cov"]), (0, 1.05), "", []),
        (0.761, 0.0085, "fill", t4_ut, colors["track_m2_peak"], (0, 1.01), "基准", ["0", "1.01"]),
        (0.744, 0.0085, "fill", t5_hu, colors["track_m2_peak"], (0, 1.01), "扰动 A", ["0", "1.01"]),
        (0.725, 0.0155, "overlay", (cov_m2_ut, cov_m2_hu), (colors["track_m2_bg"], colors["track_m2_cov"]), (0, 1.05), "", []),
        (0.708, 0.0145, "fill", pulse_sig, colors["track_pulse"], (0, 26.25), "脉冲-A 信号谱", ["0", "26.25"]),
    ]

    bar_w = (x[-1] - x[0]) / n_bins * 0.92
    for i, (yb, th, mode, vals, col, ylim, rlabel, yticks_lbl) in enumerate(tracks):
        ax = fig.add_axes([x0, yb, cw, th])
        if mode == "fill":
            ax.fill_between(x, 0, vals, color=col, linewidth=0.3, edgecolor=col)
        else:
            v_ut, v_hu = vals
            c_ut, c_hu = col
            ax.bar(x, v_ut, width=bar_w, color=c_ut, alpha=0.88, linewidth=0)
            ax.bar(x, v_hu, width=bar_w, color=c_hu, alpha=0.72, linewidth=0)
        ax.set_xlim(x[0], x[-1])
        ax.set_ylim(*ylim)
        if yticks_lbl:
            ax.set_yticks([ylim[0], ylim[1]])
            ax.set_yticklabels(yticks_lbl, fontsize=5.1, color="#222226")
            ax.tick_params(axis="y", length=1.8, width=0.5, pad=1.2)
        else:
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.55)
        ax.spines["bottom"].set_linewidth(0.55)
        ax.spines["left"].set_color("#333338")
        ax.spines["bottom"].set_color("#333338")

        if i == len(tracks) - 1:
            ax.set_xticks([79818, 79819, 79820, 79821, 79822])
            ax.set_xticklabels(["79818", "79819", "79820", "79821", "79822 k"], fontsize=6.3, color="#222226")
            ax.tick_params(axis="x", length=2.0, width=0.55, pad=1.5)
        else:
            ax.set_xticks([])

        if rlabel:
            fig.text(x0 + cw + 0.008, yb + th / 2, rlabel, fontsize=6.3, ha="left", va="center", color="#222226")

    # Grouped right-side labels & vertical divider bars matching original
    fig.text(x0 + cw + 0.044, 0.814, "通道 2 峰值", fontsize=6.3, ha="left", va="center", color="#222226")
    fig.text(x0 + cw + 0.044, 0.797, "模式 M1", fontsize=6.3, ha="left", va="center", color="#222226")
    for y_top, y_bot in [(0.819, 0.793), (0.770, 0.744)]:
        ln = Line2D([x0 + cw + 0.039, x0 + cw + 0.039], [y_bot, y_top], transform=fig.transFigure, color="#55555C", lw=0.6)
        fig.add_artist(ln)

    fig.text(x0 + cw + 0.008, 0.781, "模式 M1 通道 2 覆盖度\n扰动 A (绿) 与 基准 (灰)", fontsize=5.9, ha="left", va="center", color="#222226", linespacing=1.15)
    fig.text(x0 + cw + 0.044, 0.765, "通道 2 峰值", fontsize=6.3, ha="left", va="center", color="#222226")
    fig.text(x0 + cw + 0.044, 0.748, "模式 M2", fontsize=6.3, ha="left", va="center", color="#222226")
    fig.text(x0 + cw + 0.008, 0.732, "模式 M2 通道 2 覆盖度\n扰动 A (红) 与 基准 (灰)", fontsize=5.9, ha="left", va="center", color="#222226", linespacing=1.15)


def _make_heatmap_matrix(rng, n_rows, n_cols, style="smooth_center", peak_amp=0.28, bg_amp=0.08, seed_phase=0.0):
    x = np.linspace(-3.5, 3.5, n_cols)
    y = np.linspace(0, 1, n_rows)
    # Row decay (stronger signals sorted at top like deepTools plotHeatmap)
    row_strength = np.exp(-2.3 * y) * 0.78 + 0.22
    if style == "sharp_center":
        center = peak_amp * np.exp(-0.5 * (x / 0.16) ** 2)
        flank = bg_amp * np.exp(-0.5 * (x / 1.85) ** 2)
        mat = row_strength[:, None] * (center[None, :] + flank[None, :])
        mat += rng.normal(0, 0.012, (n_rows, n_cols))
    elif style == "mid_center":
        center = peak_amp * np.exp(-0.5 * (x / 0.26) ** 2)
        flank = bg_amp * np.exp(-0.5 * (x / 2.2) ** 2)
        mat = row_strength[:, None] * (center[None, :] + flank[None, :])
        mat += rng.normal(0, 0.013, (n_rows, n_cols))
    elif style == "broad_center":
        center = peak_amp * np.exp(-0.5 * (x / 0.62) ** 2)
        flank = bg_amp * np.exp(-0.5 * (x / 2.6) ** 2)
        mat = row_strength[:, None] * (center[None, :] + flank[None, :])
        mat += rng.normal(0, 0.014, (n_rows, n_cols))
    elif style == "sparse_peak":
        # Noisy speckled rows like panel e
        row_strength = np.exp(-1.55 * y) * 0.85 + 0.15
        center = peak_amp * np.exp(-0.5 * (x / 0.19) ** 2)
        bg = bg_amp * (0.45 + 0.55 * np.exp(-0.5 * (x / 2.8) ** 2))
        mat = row_strength[:, None] * (center[None, :] + bg[None, :])
        speckle = rng.gamma(0.55, 1.8, (n_rows, n_cols))
        mat = mat * (0.35 + 0.65 * speckle)
        mat = gaussian_filter(mat, sigma=(0.35, 0.55))
    elif style == "sparse_broad":
        # Very noisy UT-like sparse matrix in panel e
        row_strength = np.exp(-1.4 * y) * 0.82 + 0.18
        bg = bg_amp * (0.72 + 0.28 * np.cos(x * 0.4 + seed_phase))
        mat = row_strength[:, None] * bg[None, :]
        speckle = rng.gamma(0.50, 2.0, (n_rows, n_cols))
        mat = mat * speckle
        mat = gaussian_filter(mat, sigma=(0.35, 0.65))
    else:
        mat = np.zeros((n_rows, n_cols))
    return mat


def _draw_heatmap_group(
    fig,
    x_starts,
    col_w,
    col_titles,
    group_title,
    group_title_x,
    prof_bottom,
    prof_h,
    hm_bottom,
    hm_h,
    hm_cmap,
    line_color,
    vmax,
    cbar_ticks,
    cbar_labels,
    prof_ylim,
    prof_yticks,
    prof_mult_label,
    prof_ytick_cols,
    brackets,
    hm_specs,
    rng,
):
    fig.text(group_title_x, prof_bottom + prof_h + 0.025, group_title, fontsize=6.6, ha="center", va="bottom", color="#111111", linespacing=1.16)

    n_cols = 84
    n_rows = 240 if vmax >= 0.25 else 210
    x_axis = np.linspace(-3.5, 3.5, n_cols)

    for idx, (x0, ctitle, (style, pamp, bamp, p_scale)) in enumerate(zip(x_starts, col_titles, hm_specs)):
        # Column subtitle
        fig.text(x0 + col_w / 2, prof_bottom + prof_h + 0.0035, ctitle, fontsize=6.0, ha="center", va="bottom", color="#222226", linespacing=1.08)

        # Profile curve
        ax_p = fig.add_axes([x0, prof_bottom, col_w, prof_h])
        if style == "broad_center":
            prof = prof_ylim[0] + p_scale * (0.28 + 0.72 * np.exp(-0.5 * (x_axis / 0.58) ** 2))
        elif style == "mid_center":
            prof = prof_ylim[0] + p_scale * (0.14 + 0.86 * np.exp(-0.5 * (x_axis / 0.28) ** 2))
        elif style == "sharp_center":
            prof = prof_ylim[0] + p_scale * (0.09 + 0.91 * np.exp(-0.5 * (x_axis / 0.16) ** 2))
        elif style == "sparse_peak":
            prof = prof_ylim[0] + p_scale * (0.20 + 0.80 * np.exp(-0.5 * (x_axis / 0.20) ** 2))
        else:
            prof = prof_ylim[0] + p_scale * (0.48 + 0.08 * np.sin(x_axis * 0.9 + idx))
        prof = prof + rng.normal(0, (prof_ylim[1] - prof_ylim[0]) * 0.008, n_cols)

        ax_p.plot(x_axis, prof, color=line_color, lw=0.78)
        ax_p.set_xlim(-3.5, 3.5)
        ax_p.set_ylim(*prof_ylim)
        ax_p.set_xticks([-3.5, 0, 3.5])
        ax_p.set_xticklabels([])
        ax_p.tick_params(axis="x", length=1.8, width=0.5, pad=1)
        ax_p.spines["top"].set_visible(False)
        ax_p.spines["right"].set_visible(False)
        ax_p.spines["left"].set_linewidth(0.55)
        ax_p.spines["bottom"].set_linewidth(0.55)
        ax_p.spines["left"].set_color("#333338")
        ax_p.spines["bottom"].set_color("#333338")

        if idx in prof_ytick_cols:
            ax_p.set_yticks(prof_yticks)
            ax_p.set_yticklabels([f"{v:g}" if v != int(v) or vmax >= 0.2 else (f"{v:.1f}" if v % 1 else f"{int(v)}") for v in prof_yticks], fontsize=5.6, color="#222226")
            ax_p.tick_params(axis="y", length=1.8, width=0.5, pad=1.2)
            ax_p.text(-4.10, prof_ylim[1] * 1.03, prof_mult_label, fontsize=5.3, ha="right", va="bottom", color="#222226", clip_on=False)
        else:
            ax_p.set_yticks([])

        # Heatmap
        ax_h = fig.add_axes([x0, hm_bottom, col_w, hm_h])
        mat = _make_heatmap_matrix(rng, n_rows, n_cols, style=style, peak_amp=pamp, bg_amp=bamp, seed_phase=idx * 0.7)
        mat = np.clip(mat, 0.0, vmax)
        ax_h.imshow(mat, aspect="auto", cmap=hm_cmap, vmin=0.0, vmax=vmax, origin="upper", interpolation="nearest")
        ax_h.set_xticks([0, (n_cols - 1) / 2, n_cols - 1])
        ax_h.set_xticklabels(["-3.5", "中心", "3.5 k"], rotation=90, fontsize=5.9, color="#222226")
        ax_h.set_yticks([])
        ax_h.tick_params(axis="x", length=1.8, width=0.5, pad=1.4)
        for sp in ax_h.spines.values():
            sp.set_visible(False)

        # Horizontal colorbar below heatmap with edge-aligned labels so adjacent colorbars never overlap
        ax_cb = fig.add_axes([x0, hm_bottom - 0.043, col_w, 0.0068])
        grad = np.linspace(0, vmax, 256)[None, :]
        ax_cb.imshow(grad, aspect="auto", cmap=hm_cmap, vmin=0, vmax=vmax)
        ax_cb.set_yticks([])
        tick_xs = [t / vmax * 255 for t in cbar_ticks]
        ax_cb.set_xticks(tick_xs)
        ax_cb.set_xticklabels([])
        ax_cb.tick_params(axis="x", length=1.6, width=0.5, pad=0.8)
        for t_i, (tx, tlbl) in enumerate(zip(tick_xs, cbar_labels)):
            ha_t = "left" if t_i == 0 else ("right" if t_i == len(tick_xs) - 1 else "center")
            ax_cb.text(tx, 1.38, tlbl, fontsize=4.8, ha=ha_t, va="top", color="#222226", clip_on=False)
        for sp in ax_cb.spines.values():
            sp.set_linewidth(0.45)
            sp.set_color("#333338")

    # Significance brackets in gap between profile and heatmap
    for c1, c2, dy, stars in brackets:
        xa = x_starts[c1] + col_w * 0.5
        xb = x_starts[c2] + col_w * 0.5
        yb = hm_bottom + hm_h + dy
        ln = Line2D([xa, xb], [yb, yb], transform=fig.transFigure, color="#222226", lw=0.6)
        fig.add_artist(ln)
        fig.text((xa + xb) / 2, yb - 0.0012, stars, ha="center", va="top", fontsize=5.8, color="#111111")


def _draw_panels_d_e(fig, hm_cmap, colors, rng):
    fig.text(0.015, 0.680, "d", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.464, 0.680, "e", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")

    prof_bottom, prof_h = 0.594, 0.042
    hm_bottom, hm_h = 0.196, 0.372

    # Panel d: Rep 1 (3 cols)
    d1_xs = [0.044, 0.111, 0.178]
    _draw_heatmap_group(
        fig, d1_xs, 0.056,
        ["基准", "扰动 A", "扰动 B"],
        "模式 M2 通道 2 信号\n（全部模式 M2 峰值区）\n重复 1",
        0.139, prof_bottom, prof_h, hm_bottom, hm_h, hm_cmap, colors["profile_line"],
        vmax=0.30, cbar_ticks=[0, 0.15, 0.30], cbar_labels=["0", "0.15", "0.30"],
        prof_ylim=(0.8, 5.2), prof_yticks=[1, 3, 5], prof_mult_label=r"$\times 10^{-1}$",
        prof_ytick_cols=(0,),
        brackets=[(0, 1, 0.0185, "****"), (1, 2, 0.0185, "****"), (0, 2, 0.0105, "****")],
        hm_specs=[
            ("broad_center", 0.17, 0.105, 2.35),
            ("sharp_center", 0.27, 0.118, 4.10),
            ("sharp_center", 0.30, 0.118, 4.30),
        ],
        rng=rng,
    )

    # Panel d: Rep 2 (3 cols)
    d2_xs = [0.264, 0.331, 0.398]
    _draw_heatmap_group(
        fig, d2_xs, 0.056,
        ["基准", "扰动 A", "扰动 B"],
        "模式 M2 通道 2 信号\n（全部模式 M2 峰值区）\n重复 2",
        0.359, prof_bottom, prof_h, hm_bottom, hm_h, hm_cmap, colors["profile_line"],
        vmax=0.30, cbar_ticks=[0, 0.15, 0.30], cbar_labels=["0", "0.15", "0.30"],
        prof_ylim=(0.8, 5.2), prof_yticks=[1, 3, 5], prof_mult_label=r"$\times 10^{-1}$",
        prof_ytick_cols=(0,),
        brackets=[(0, 1, 0.0185, "****"), (1, 2, 0.0185, "****"), (0, 2, 0.0105, "****")],
        hm_specs=[
            ("broad_center", 0.155, 0.098, 2.25),
            ("mid_center", 0.255, 0.115, 3.05),
            ("sharp_center", 0.30, 0.118, 3.85),
        ],
        rng=rng,
    )

    # Panel e: HU unique (4 cols)
    e1_xs = [0.496, 0.556, 0.616, 0.676]
    _draw_heatmap_group(
        fig, e1_xs, 0.052,
        ["基准\n重复 1", "扰动 A\n重复 1", "基准\n重复 2", "扰动 A\n重复 2"],
        "模式 M2 通道 2 信号（扰动 A 特有峰\n与脉冲富集区重叠处）",
        0.612, prof_bottom, prof_h, hm_bottom, hm_h, hm_cmap, colors["profile_line"],
        vmax=0.10, cbar_ticks=[0, 0.05, 0.10], cbar_labels=["0", "0.05", "0.10"],
        prof_ylim=(4.2, 10.6), prof_yticks=[5.0, 7.5, 10.0], prof_mult_label=r"$\times 10^{-2}$",
        prof_ytick_cols=(0,),
        brackets=[(0, 1, 0.0155, "****"), (2, 3, 0.0155, "****")],
        hm_specs=[
            ("sparse_broad", 0.02, 0.048, 1.4),
            ("sparse_peak", 0.092, 0.046, 6.0),
            ("sparse_broad", 0.02, 0.049, 1.5),
            ("sparse_peak", 0.072, 0.045, 4.6),
        ],
        rng=rng,
    )

    # Panel e: APH unique (4 cols)
    e2_xs = [0.758, 0.818, 0.878, 0.938]
    _draw_heatmap_group(
        fig, e2_xs, 0.052,
        ["基准\n重复 1", "扰动 B\n重复 1", "基准\n重复 2", "扰动 B\n重复 2"],
        "模式 M2 通道 2 信号（扰动 B 特有峰\n与脉冲富集区重叠处）",
        0.874, prof_bottom, prof_h, hm_bottom, hm_h, hm_cmap, colors["profile_line"],
        vmax=0.06, cbar_ticks=[0, 0.03, 0.06], cbar_labels=["0", "0.03", "0.06"],
        prof_ylim=(1.5, 10.6), prof_yticks=[2, 6, 10], prof_mult_label=r"$\times 10^{-2}$",
        prof_ytick_cols=(0,),
        brackets=[(0, 1, 0.0155, "****"), (2, 3, 0.0155, "****")],
        hm_specs=[
            ("sparse_broad", 0.015, 0.030, 1.6),
            ("sparse_peak", 0.048, 0.028, 4.4),
            ("sparse_broad", 0.015, 0.031, 1.7),
            ("sparse_peak", 0.058, 0.029, 7.6),
        ],
        rng=rng,
    )


def _draw_venn4(ax, colors4, top_labels, center_text, title):
    ax.set_xlim(-2.40, 2.40)
    ax.set_ylim(-1.68, 1.98)
    ax.set_aspect("equal")
    ax.axis("off")

    ellipses = [
        ((-0.55, -0.05), 2.55, 1.38, -36, colors4[0]),
        ((-0.18, 0.14), 2.55, 1.38, -36, colors4[1]),
        ((0.18, 0.14), 2.55, 1.38, 36, colors4[2]),
        ((0.55, -0.05), 2.55, 1.38, 36, colors4[3]),
    ]
    for (cx, cy), w, h, ang, col in ellipses:
        e = patches.Ellipse((cx, cy), w, h, angle=ang, facecolor=col, alpha=0.58, edgecolor="#26262C", linewidth=0.72)
        ax.add_patch(e)

    # Labels around the top petals
    lpos = [(-1.72, 0.85), (-0.82, 1.42), (0.82, 1.42), (1.72, 0.85)]
    for (lx, ly), txt in zip(lpos, top_labels):
        ha = "right" if lx < -1.2 else ("left" if lx > 1.2 else "center")
        ax.text(lx, ly, txt, fontsize=5.8, ha=ha, va="center", color="#111111")

    ax.text(0.0, -0.45, center_text, fontsize=6.0, ha="center", va="center", color="#111111", linespacing=1.15)
    ax.text(0.0, 1.72, title, fontsize=7.2, ha="center", va="bottom", color="#111111")


def _draw_venn2(ax, c_left, c_right, left_txt, mid_txt, right_txt, title, offset_scale=0.52, r_left=1.10, r_right=1.10):
    ax.set_xlim(-2.22, 2.22)
    ax.set_ylim(-1.42, 1.68)
    ax.set_aspect("equal")
    ax.axis("off")

    cl = patches.Circle((-offset_scale, -0.05), r_left, facecolor=c_left, alpha=0.68, edgecolor="#26262C", linewidth=0.72)
    cr = patches.Circle((offset_scale, -0.05), r_right, facecolor=c_right, alpha=0.68, edgecolor="#26262C", linewidth=0.72)
    ax.add_patch(cl)
    ax.add_patch(cr)

    ax.text(-offset_scale - r_left - 0.12, -0.05, left_txt, fontsize=5.8, ha="right", va="center", color="#111111", linespacing=1.15)
    ax.text(0.0, -0.05, mid_txt, fontsize=6.0, ha="center", va="center", color="#111111", linespacing=1.15)
    ax.text(offset_scale + r_right + 0.12, -0.05, right_txt, fontsize=5.8, ha="left", va="center", color="#111111", linespacing=1.15)
    ax.text(0.0, 1.38, title, fontsize=7.2, ha="center", va="bottom", color="#111111")


def _draw_venn_double_rim(ax, c_outer_l, c_mid, c_right, left_txt, mid_txt, right_txt):
    """Recreate the distinctive nearly-overlapping crescent Venn diagrams of Panel g."""
    ax.set_xlim(-2.42, 2.42)
    ax.set_ylim(-1.38, 1.42)
    ax.set_aspect("equal")
    ax.axis("off")

    # Left outer crescent set
    cl = patches.Circle((-0.34, 0.0), 1.18, facecolor=c_outer_l, alpha=0.88, edgecolor="#26262C", linewidth=0.70)
    # Right outer set
    cr = patches.Circle((0.30, 0.0), 1.18, facecolor=c_right, alpha=0.82, edgecolor="#26262C", linewidth=0.70)
    ax.add_patch(cl)
    ax.add_patch(cr)
    # Inner shared overlap highlight (smooth slightly smaller circle to emulate original double-rim)
    cm = patches.Circle((0.02, 0.0), 1.00, facecolor=c_mid, alpha=0.92, edgecolor="#333338", linewidth=0.55)
    ax.add_patch(cm)

    ax.text(-1.62, 0.0, left_txt, fontsize=5.8, ha="right", va="center", color="#111111", linespacing=1.15)
    ax.text(0.02, 0.0, mid_txt, fontsize=6.0, ha="center", va="center", color="#111111", linespacing=1.15)
    ax.text(1.58, 0.0, right_txt, fontsize=5.8, ha="left", va="center", color="#111111", linespacing=1.15)


def _draw_panels_f_g(fig, colors):
    # Panel f
    fig.text(0.015, 0.135, "f", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.258, 0.126, "模式 M2：通道 2 峰值在不同重复批次间的重叠", fontsize=7.0, ha="center", va="bottom", color="#111111")

    ax_f1 = fig.add_axes([0.008, 0.022, 0.178, 0.095])
    _draw_venn4(ax_f1, colors["venn4"], ["70,414", "74,348", "100,012", "93,643"], "45,892\n(56.3%)", "基准")

    ax_f2 = fig.add_axes([0.184, 0.022, 0.178, 0.095])
    _draw_venn4(ax_f2, colors["venn4"], ["131,264", "130,991", "105,526", "94,627"], "66,921\n(59%)", "扰动 A")

    ax_f3 = fig.add_axes([0.362, 0.022, 0.144, 0.095])
    _draw_venn2(
        ax_f3, colors["venn2"][0], colors["venn2"][1],
        "4,999\n重复 1", "48,194\n(90.6%)", "19,403\n重复 2", "扰动 B",
        offset_scale=0.32, r_left=1.12, r_right=1.12
    )

    # Legend for 4-way Venns
    handles = [
        patches.Patch(facecolor=colors["venn4"][i], edgecolor="none", alpha=0.72, label=f"重复 {i+1}")
        for i in range(4)
    ]
    leg_ax = fig.add_axes([0.092, 0.002, 0.21, 0.022])
    leg_ax.axis("off")
    leg_ax.legend(handles=handles, ncol=2, loc="center", frameon=False, fontsize=6.0, handlelength=1.1, handletextpad=0.45, columnspacing=1.5)

    # Panel g
    fig.text(0.520, 0.135, "g", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.752, 0.126, "模式 M2：通道 2 共有峰值与脉冲峰值的重叠", fontsize=7.0, ha="center", va="bottom", color="#111111")

    ax_g1 = fig.add_axes([0.526, 0.022, 0.222, 0.094])
    _draw_venn_double_rim(
        ax_g1, colors["venn_g1"][0], colors["venn_g1"][1], colors["venn_g1"][2],
        "7,031\n保守扰动 A\n特有峰", "35,632\n(83.5%)", "16,700\n脉冲峰"
    )

    ax_g2 = fig.add_axes([0.754, 0.022, 0.218, 0.094])
    _draw_venn_double_rim(
        ax_g2, colors["venn_g2"][0], colors["venn_g2"][1], colors["venn_g2"][2],
        "1,525\n扰动 B\n特有峰", "14,457\n(90.4%)", "8,857\n脉冲峰"
    )


def build_figure():
    rng = np.random.default_rng(532)
    hm_cmap, colors = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 12.5), dpi=240, facecolor="#FFFFFF")

    _draw_panel_a(fig, colors, rng)
    _draw_panel_b(fig, colors, rng)
    _draw_panel_c(fig, colors, rng)
    _draw_panels_d_e(fig, hm_cmap, colors, rng)
    _draw_panels_f_g(fig, colors)

    # Subtle invisible corner anchors to lock saved aspect ratio close to 0.800 with bbox_inches="tight"
    fig.text(0.002, 0.998, " ", fontsize=1)
    fig.text(0.998, 0.002, " ", fontsize=1)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
