import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_band_colors():
    default_colors = [
        "#3d4dc1",  # g - deep royal blue
        "#7ea0f7",  # r - medium periwinkle blue
        "#f2cbba",  # i - soft peach
        "#c0d3f5",  # c - light powder blue
        "#ec856d",  # o - coral salmon
        "#b50628",  # z - deep crimson
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 6:
            return list(pal[:6])
        if len(pal) > 0:
            return [pal[i % len(pal)] for i in range(6)]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 6)]
    return default_colors


def _sawtooth_flux(t, period=12.52, t0=60.8, rise_frac=0.18, amp=0.072):
    """Asymmetric fast-rise, slow-decay sawtooth relative flux perturbation."""
    phase = np.mod((t - t0) / period, 1.0)
    # Peak at phase == 0, slow linear decay from 0 -> (1 - rise_frac), fast rise from (1 - rise_frac) -> 1
    decay_end = 1.0 - rise_frac
    val = np.empty_like(phase, dtype=float)
    mask_decay = phase < decay_end
    val[mask_decay] = 1.0 - 2.0 * (phase[mask_decay] / decay_end)
    val[~mask_decay] = -1.0 + 2.0 * ((phase[~mask_decay] - decay_end) / rise_frac)
    return amp * val


def _sample_obs_times(rng, t_min, t_max, n_early, n_late, split_t=190.0):
    """Generate realistic clustered astronomical observation epochs."""
    times = []
    # Early epochs: semi-regular cadence with slight clustering
    if t_min < split_t:
        hi = min(t_max, split_t)
        base = np.linspace(t_min, hi, max(6, int(n_early * 0.45)))
        times.append(base + rng.uniform(-0.8, 0.8, size=len(base)))
        n_rem = max(0, n_early - len(base))
        if n_rem > 0:
            centers = rng.uniform(t_min + 1.0, hi - 1.0, size=max(3, (n_rem + 2) // 3))
            bursts = np.repeat(centers, 3)[:n_rem] + rng.normal(0.0, 1.0, size=n_rem)
            times.append(bursts)
    # Late epochs (t >= 190): denser nightly burst cadence across full range
    if t_max > split_t and n_late > 0:
        lo = max(t_min, split_t)
        # Ensure coverage all the way to both ends of [lo, t_max]
        anchor = np.linspace(lo + 0.6, t_max - 0.6, max(6, int(n_late * 0.16)))
        n_rem_late = max(0, n_late - len(anchor))
        n_clusters = max(8, int(n_rem_late / 4.8))
        centers = rng.uniform(lo + 0.5, t_max - 0.5, size=n_clusters)
        counts = rng.multinomial(n_rem_late, np.ones(n_clusters) / n_clusters)
        pts = np.concatenate([
            rng.normal(c, 0.9, size=k) for c, k in zip(centers, counts) if k > 0
        ])
        times.extend([anchor, pts])
    t = np.concatenate(times)
    t = t[(t >= t_min) & (t <= t_max)]
    return np.sort(t)


def _baseline_mag(t, t_ref, m0, slope, quad=0.0):
    dt = t - t_ref
    return m0 + slope * dt + quad * (dt ** 2)


def _build_band_data(rng, cfg):
    t_dense = np.linspace(cfg["t_min"], cfg["t_max"], 650)
    m_base_dense = _baseline_mag(t_dense, cfg["t_ref"], cfg["m0"], cfg["slope"], cfg["quad"])
    f_saw_dense = _sawtooth_flux(t_dense, amp=cfg["amp"])
    m_mod_dense = m_base_dense - 2.5 * np.log10(np.clip(1.0 + f_saw_dense, 0.2, 5.0))

    t_obs = _sample_obs_times(
        rng, cfg["t_min"], cfg["t_max"], cfg["n_early"], cfg["n_late"], split_t=190.0
    )
    m_base_obs = _baseline_mag(t_obs, cfg["t_ref"], cfg["m0"], cfg["slope"], cfg["quad"])
    f_saw_obs = _sawtooth_flux(t_obs, amp=cfg["amp"])

    # Scatter grows slightly at later epochs (fainter source -> larger noise/errors)
    late_factor = np.where(t_obs > 190.0, 1.0 + 0.75 * np.clip((t_obs - 190.0) / 67.0, 0.0, 1.0), 1.0)
    err_base = cfg["err_base"] * late_factor * rng.uniform(0.7, 1.45, size=len(t_obs))
    # Occasional larger error bars matching real observing conditions
    outlier_err = rng.random(len(t_obs)) < 0.06
    err_base[outlier_err] *= rng.uniform(1.8, 3.0, size=outlier_err.sum())

    f_noise = rng.normal(0.0, cfg["noise_f"] * late_factor)
    # Small number of mild scatter outliers
    out_pts = rng.random(len(t_obs)) < 0.04
    f_noise[out_pts] += rng.normal(0.0, 0.075, size=out_pts.sum())

    f_obs = f_saw_obs + f_noise
    m_obs = m_base_obs - 2.5 * np.log10(np.clip(1.0 + f_obs, 0.25, 5.0))
    m_err = 1.0857 * err_base / np.clip(1.0 + f_obs, 0.35, 3.0)

    return {
        "t_dense": t_dense,
        "m_base_dense": m_base_dense,
        "m_mod_dense": m_mod_dense,
        "f_saw_dense": f_saw_dense,
        "t_obs": t_obs,
        "m_obs": m_obs,
        "m_err": m_err,
        "f_obs": f_obs,
        "f_err": err_base,
    }


def _build_inset_data(rng):
    """Synthesize full 0-300 d multi-band light curve including early dip and late steep drop."""
    out = {}

    # g - 0.8: early 'x' dip (10..50), main decay (50..265), cliff drop (265..292)
    t_gx = np.array([10, 14, 18, 22, 26, 29, 32, 35, 38, 40, 42, 45, 48, 51], dtype=float)
    t_gx += rng.uniform(-1.0, 1.0, size=len(t_gx))
    m_gx = 14.55 + 0.85 * np.exp(-((t_gx - 33.5) / 6.2) ** 2) + rng.normal(0.0, 0.09, size=len(t_gx))
    # slight bump near t=14
    m_gx[0:3] += np.array([0.12, 0.20, 0.05])
    out["g_x"] = (t_gx, m_gx)

    t_g = np.concatenate([
        np.linspace(51, 257, 130) + rng.uniform(-0.8, 0.8, 130),
        np.linspace(258, 291, 34) + rng.uniform(-0.4, 0.4, 34),
    ])
    t_g = np.sort(t_g)
    m_g = _baseline_mag(t_g, 56.0, 14.42, 0.0099, 0.0)
    f_g = _sawtooth_flux(t_g, amp=0.068)
    m_g = m_g - 2.5 * np.log10(np.clip(1.0 + f_g, 0.3, 4.0))
    # slight plateau/hump at 262-268 then steep plunge
    hump_g = -0.35 * np.exp(-((t_g - 266.0) / 5.0) ** 2)
    drop_g = 0.0115 * np.maximum(0.0, t_g - 268.0) ** 1.85
    m_g = m_g + hump_g + drop_g + rng.normal(0.0, 0.055, size=len(t_g))
    err_g = np.where(t_g > 278.0, rng.uniform(0.08, 0.48, len(t_g)), rng.uniform(0.02, 0.06, len(t_g)))
    out["g"] = (t_g, m_g, err_g)

    # r: 57..292
    t_r = np.concatenate([
        np.linspace(57, 257, 130) + rng.uniform(-0.9, 0.9, 130),
        np.linspace(258, 291, 34) + rng.uniform(-0.4, 0.4, 34),
    ])
    t_r = np.sort(t_r)
    m_r = _baseline_mag(t_r, 57.0, 14.62, 0.0134, 0.0)
    m_r = m_r - 2.5 * np.log10(np.clip(1.0 + _sawtooth_flux(t_r, amp=0.075), 0.3, 4.0))
    hump_r = -0.32 * np.exp(-((t_r - 265.5) / 5.0) ** 2)
    drop_r = 0.013 * np.maximum(0.0, t_r - 269.0) ** 1.82
    m_r = m_r + hump_r + drop_r + rng.normal(0.0, 0.06, size=len(t_r))
    err_r = np.where(t_r > 279.0, rng.uniform(0.10, 0.55, len(t_r)), rng.uniform(0.02, 0.07, len(t_r)))
    out["r"] = (t_r, m_r, err_r)

    # i + 1.0: 65..276
    t_i = np.concatenate([
        np.linspace(65, 257, 110) + rng.uniform(-1.0, 1.0, 110),
        np.linspace(258, 275, 18) + rng.uniform(-0.5, 0.5, 18),
    ])
    t_i = np.sort(t_i)
    m_i = _baseline_mag(t_i, 65.0, 15.32, 0.0127, 0.0)
    m_i = m_i - 2.5 * np.log10(np.clip(1.0 + _sawtooth_flux(t_i, amp=0.075), 0.3, 4.0))
    hump_i = -0.25 * np.exp(-((t_i - 264.0) / 4.5) ** 2)
    drop_i = 0.032 * np.maximum(0.0, t_i - 266.0) ** 1.7
    m_i = m_i + hump_i + drop_i + rng.normal(0.0, 0.075, size=len(t_i))
    err_i = rng.uniform(0.03, 0.09, len(t_i))
    out["i"] = (t_i, m_i, err_i)

    # c + 0.8: 66..234 (ends earlier)
    t_c = np.sort(np.linspace(66, 234, 82) + rng.uniform(-1.0, 1.0, 82))
    m_c = _baseline_mag(t_c, 66.0, 15.92, 0.0111, 0.0)
    m_c = m_c - 2.5 * np.log10(np.clip(1.0 + _sawtooth_flux(t_c, amp=0.072), 0.3, 4.0))
    m_c += rng.normal(0.0, 0.07, size=len(t_c))
    err_c = rng.uniform(0.03, 0.08, len(t_c))
    out["c"] = (t_c, m_c, err_c)

    # o + 1.5: early points (26..52) + main (52..253)
    t_o = np.concatenate([
        np.array([26, 28, 36, 39, 44, 48, 52], dtype=float) + rng.uniform(-0.8, 0.8, 7),
        np.linspace(54, 253, 102) + rng.uniform(-1.1, 1.1, 102),
    ])
    t_o = np.sort(t_o)
    m_o = _baseline_mag(t_o, 52.0, 15.96, 0.0131, 0.0)
    m_o = np.where(t_o < 52.0, 16.02 + 0.38 * np.exp(-((t_o - 34.0) / 10.0) ** 2), m_o)
    m_o = m_o - 2.5 * np.log10(np.clip(1.0 + _sawtooth_flux(t_o, amp=0.075), 0.3, 4.0))
    m_o += rng.normal(0.0, 0.085, size=len(t_o))
    err_o = rng.uniform(0.03, 0.10, len(t_o))
    out["o"] = (t_o, m_o, err_o)

    # z + 3.0: 192..268
    t_z = np.sort(np.linspace(192, 267, 110) + rng.uniform(-0.9, 0.9, 110))
    m_z = _baseline_mag(t_z, 192.0, 18.80, 0.010, 0.0)
    m_z = m_z - 2.5 * np.log10(np.clip(1.0 + _sawtooth_flux(t_z, amp=0.078), 0.3, 4.0))
    m_z += rng.normal(0.0, 0.17, size=len(t_z))
    err_z = rng.uniform(0.08, 0.24, len(t_z))
    out["z"] = (t_z, m_z, err_z)

    return out


def make_figure(out_png: Path):
    rng = np.random.default_rng(20260463)
    colors = _resolve_band_colors()

    band_configs = [
        {
            "key": "g", "label": "$g$", "legend": "$g - 0.8$", "color": colors[0],
            "t_min": 56.0, "t_max": 257.0, "t_ref": 56.0, "m0": 14.42, "slope": 0.0099, "quad": 0.0,
            "amp": 0.076, "n_early": 68, "n_late": 148, "err_base": 0.036, "noise_f": 0.032,
            "label_y": 16.43,
        },
        {
            "key": "r", "label": "$r$", "legend": "$r$", "color": colors[1],
            "t_min": 57.0, "t_max": 257.0, "t_ref": 57.0, "m0": 14.62, "slope": 0.0134, "quad": 0.0,
            "amp": 0.076, "n_early": 64, "n_late": 142, "err_base": 0.038, "noise_f": 0.033,
            "label_y": 17.30,
        },
        {
            "key": "i", "label": "$i$", "legend": "$i + 1.0$", "color": colors[2],
            "t_min": 65.0, "t_max": 257.0, "t_ref": 65.0, "m0": 15.32, "slope": 0.0127, "quad": 0.0,
            "amp": 0.078, "n_early": 54, "n_late": 135, "err_base": 0.044, "noise_f": 0.038,
            "label_y": 17.75,
        },
        {
            "key": "c", "label": "$c$", "legend": "$c + 0.8$", "color": colors[3],
            "t_min": 66.0, "t_max": 234.0, "t_ref": 66.0, "m0": 15.92, "slope": 0.0111, "quad": 0.0,
            "amp": 0.074, "n_early": 46, "n_late": 48, "err_base": 0.040, "noise_f": 0.034,
            "label_y": 18.18,
        },
        {
            "key": "o", "label": "$o$", "legend": "$o + 1.5$", "color": colors[4],
            "t_min": 52.0, "t_max": 252.0, "t_ref": 52.0, "m0": 15.96, "slope": 0.0131, "quad": 0.0,
            "amp": 0.076, "n_early": 88, "n_late": 62, "err_base": 0.042, "noise_f": 0.040,
            "label_y": 18.72,
        },
        {
            "key": "z", "label": "$z$", "legend": "$z + 3.0$", "color": colors[5],
            "t_min": 192.0, "t_max": 257.0, "t_ref": 192.0, "m0": 18.80, "slope": 0.0102, "quad": 0.0,
            "amp": 0.080, "n_early": 0, "n_late": 132, "err_base": 0.056, "noise_f": 0.048,
            "label_y": 19.45,
        },
    ]

    datasets = [_build_band_data(rng, cfg) for cfg in band_configs]
    inset_data = _build_inset_data(rng)

    # Match reference image aspect ratio: 1601 x 1888 (AR = 0.848)
    fig = plt.figure(figsize=(8.48, 10.0), facecolor="#FFFFFF")

    # Manual exact axes positions mirroring reference layout
    left = 0.084
    width = 0.868  # right spine ~0.952, leaving room for right band labels
    ax_a = fig.add_axes([left, 0.551, width, 0.431])

    # Panel b: 6 stacked strips from y=0.048 up to y=0.486 (height per strip = 0.073)
    strip_h = 0.073
    b_bottom = 0.048
    axes_b = []
    for idx in range(6):
        y0 = b_bottom + (5 - idx) * strip_h
        ax = fig.add_axes([left, y0, width, strip_h])
        axes_b.append(ax)

    # --- Panel a ---
    ax_a.set_facecolor("#FFFFFF")
    for cfg, d in zip(band_configs, datasets):
        c = cfg["color"]
        # Dashed baseline curve
        ax_a.plot(
            d["t_dense"], d["m_base_dense"],
            color=c, linestyle=(0, (6, 4)), linewidth=1.35, alpha=0.92, zorder=2
        )
        # Solid sawtooth-modulated curve
        ax_a.plot(
            d["t_dense"], d["m_mod_dense"],
            color=c, linestyle="-", linewidth=1.45, alpha=0.96, zorder=3
        )
        # Translucent error bars + large soft circular markers
        ax_a.errorbar(
            d["t_obs"], d["m_obs"], yerr=d["m_err"],
            fmt="o", color=c, ecolor=c,
            markersize=8.4, markeredgewidth=0.0,
            elinewidth=1.0, capsize=0,
            alpha=0.33, zorder=4
        )
        # Right-side italic band label
        ax_a.text(
            262.0, cfg["label_y"], cfg["label"],
            color="#111111", fontsize=12.5, fontweight="normal",
            ha="left", va="center"
        )

    ax_a.set_xlim(48, 260)
    ax_a.set_ylim(20.6, 14.15)  # inverted magnitude axis
    ax_a.set_xticks([50, 75, 100, 125, 150, 175, 200, 225, 250])
    ax_a.set_yticks([15, 16, 17, 18, 19, 20])
    ax_a.set_ylabel("星等 + 偏移量", fontsize=12, labelpad=8, color="#111111")
    ax_a.set_xlabel("儒略日偏移 (JD−2459700)", fontsize=12, labelpad=5, color="#111111")
    ax_a.tick_params(axis="both", which="major", labelsize=10.5, direction="out", length=4.5, width=0.9, colors="#111111")
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)

    # Inset inside Panel a (lower-left open area)
    ax_in = ax_a.inset_axes([0.056, 0.088, 0.465, 0.405])
    ax_in.set_facecolor("#FFFFFF")

    # Early g 'x' points
    t_gx, m_gx = inset_data["g_x"]
    ax_in.scatter(t_gx, m_gx, marker="x", s=16, linewidths=1.35, color=colors[0], zorder=5)

    for cfg in band_configs:
        key = cfg["key"]
        c = cfg["color"]
        ti, mi, ei = inset_data[key]
        ax_in.errorbar(
            ti, mi, yerr=ei,
            fmt="o", color=c, ecolor=c,
            markersize=4.5, markeredgewidth=0.0,
            elinewidth=0.85, capsize=0,
            alpha=0.95, zorder=4 if key != "z" else 6,
            label=cfg["legend"]
        )

    ax_in.set_xlim(-6, 304)
    ax_in.set_ylim(21.2, 13.75)
    ax_in.set_xticks([0, 50, 100, 150, 200, 250, 300])
    ax_in.set_yticks([14, 16, 18, 20])
    ax_in.tick_params(axis="both", which="major", labelsize=9.8, direction="out", length=3.8, width=0.85, colors="#111111")
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.9)
    ax_in.spines["bottom"].set_linewidth(0.9)

    ax_in.legend(
        loc="lower left", ncol=2, frameon=False,
        bbox_to_anchor=(0.015, 0.035),
        handletextpad=0.35, columnspacing=1.25, labelspacing=0.22,
        handlelength=1.0, fontsize=10.0, borderaxespad=0.2
    )

    # --- Panel b (6 stacked residual strips) ---
    for idx, (ax, cfg, d) in enumerate(zip(axes_b, band_configs, datasets)):
        c = cfg["color"]
        ax.set_facecolor("#FFFFFF")
        ax.plot(
            d["t_dense"], d["f_saw_dense"],
            color=c, linestyle="-", linewidth=1.35, alpha=0.96, zorder=3
        )
        ax.errorbar(
            d["t_obs"], d["f_obs"], yerr=d["f_err"],
            fmt="o", color=c, ecolor=c,
            markersize=8.4, markeredgewidth=0.0,
            elinewidth=1.0, capsize=0,
            alpha=0.33, zorder=4
        )
        ax.set_xlim(48, 260)
        ax.set_ylim(-0.275, 0.275)
        ax.set_yticks([-0.2, 0.0, 0.2])
        ax.set_yticklabels(["−0.2", "0", "0.2"], fontsize=10.0, color="#111111")
        ax.tick_params(axis="y", which="major", direction="out", length=4.0, width=0.85, colors="#111111")

        # Open right spine; open top spine on top strip only (matches Nature reference)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        if idx == 0:
            ax.spines["top"].set_visible(False)
        else:
            ax.spines["top"].set_visible(True)
            ax.spines["top"].set_linewidth(0.9)

        if idx < 5:
            ax.set_xticks([])
            ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
        else:
            ax.set_xticks([50, 75, 100, 125, 150, 175, 200, 225, 250])
            ax.tick_params(axis="x", which="major", labelsize=10.5, direction="out", length=4.5, width=0.9, colors="#111111")
            ax.set_xlabel("儒略日偏移 (JD−2459700)", fontsize=12, labelpad=5, color="#111111")

        # Right-side italic band label
        ax.text(
            262.0, 0.0, cfg["label"],
            color="#111111", fontsize=12.5, fontweight="normal",
            ha="left", va="center"
        )

    # Panel b shared y-axis label centered across all 6 strips
    b_mid_y = b_bottom + 3.0 * strip_h
    fig.text(
        0.018, b_mid_y,
        r"相对通量残差 $(F_\lambda - F_{\lambda,\mathrm{base}})/F_{\lambda,\mathrm{base}}$",
        rotation=90, va="center", ha="center", fontsize=11.8, color="#111111"
    )

    # Nature-style bold lowercase panel labels 'a' and 'b'
    fig.text(0.010, 0.985, "a", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.497, "b", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    make_figure(out_png)


if __name__ == "__main__":
    main()
