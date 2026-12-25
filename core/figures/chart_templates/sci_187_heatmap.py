import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.ticker import FixedLocator, FormatStrFormatter
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    stops = [
        (0.00, "#FDBCE0"),
        (0.14, "#FDBBC7"),
        (0.28, "#F2A592"),
        (0.41, "#E5A166"),
        (0.54, "#C39543"),
        (0.66, "#93873A"),
        (0.76, "#5C6846"),
        (0.86, "#2D4754"),
        (0.94, "#152130"),
        (1.00, "#070B14"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("nat_mater_bronze", stops, N=512)


def _coupled_branches(B):
    """Coupled two-oscillator anti-crossing dispersion curves (GHz vs T)."""
    dB = B - 0.930
    f1 = 5.786 - 0.22 * dB
    f2 = 5.793 - 3.85 * dB - 25.0 * (dB ** 2)
    g = 0.0235
    mid = 0.5 * (f1 + f2)
    diff = 0.5 * (f1 - f2)
    split = np.sqrt(diff ** 2 + g ** 2)
    f_plus = mid + split
    f_minus = mid - split
    return f_plus, f_minus, f1, f2


def _make_heatmap(B_grid, F_grid, rng):
    """Synthesize realistic 2D spectroscopic anti-crossing map S21 (dB)."""
    B2, F2 = np.meshgrid(B_grid, F_grid)
    f_plus, f_minus, f1, f2 = _coupled_branches(B2)

    # Smooth antique-gold / olive-bronze background matching Nat Mater Fig 4
    S = -65.2 + 2.6 * np.sin((F2 - 5.65) * 24.0) * np.exp(-((B2 - 0.922) / 0.042) ** 2)
    # Warmer olive-gold upper-left quadrant
    S += 3.8 * np.exp(-((B2 - 0.910) / 0.022) ** 2) * np.exp(-((F2 - 5.915) / 0.042) ** 2)
    # Soft blush-pink band right along the top edge (5.935-5.950 GHz)
    top_wash = -11.0 * np.exp(-((F2 - 5.952) / 0.020) ** 2)
    S += top_wash

    # Soft horizontal standing-wave / harmonic bands (warm rose/peach streaks)
    bands = [
        (5.736, 0.0085, -13.5, 0.912, 0.028),
        (5.752, 0.0055, -7.2, 0.916, 0.036),
        (5.716, 0.0068, -6.8, 0.916, 0.038),
        (5.798, 0.0055, -6.2, 0.922, 0.048),
        (5.816, 0.0055, -6.8, 0.916, 0.040),
        (5.834, 0.0045, -4.8, 0.915, 0.036),
        (5.862, 0.0065, -7.0, 0.922, 0.046),
        (5.898, 0.0075, -4.8, 0.930, 0.052),
        (5.930, 0.0065, -7.8, 0.938, 0.050),
    ]
    for f0, fw, amp, b0, bw in bands:
        S += amp * np.exp(-((F2 - f0) / fw) ** 2) * (0.35 + 0.65 * np.exp(-((B2 - b0) / bw) ** 2))

    # Right-side gentle peach glow around 5.735-5.775
    S += -8.8 * np.exp(-((F2 - 5.750) / 0.024) ** 2) * np.exp(-((B2 - 0.957) / 0.017) ** 2)
    S += -6.0 * np.exp(-((F2 - 5.790) / 0.014) ** 2) * np.exp(-((B2 - 0.952) / 0.016) ** 2)

    # Slight vertical ridge texture across field sweeps
    sweep_noise = rng.normal(0.0, 1.0, size=(1, B_grid.size))
    sweep_noise = gaussian_filter(sweep_noise, sigma=(0, 1.1))
    S += 1.3 * sweep_noise

    # Broad horizontal ripple texture across frequency
    freq_noise = rng.normal(0.0, 1.0, size=(F_grid.size, 1))
    freq_noise = gaussian_filter(freq_noise, sigma=(1.8, 0))
    S += 2.1 * freq_noise

    # Coupling-dependent mode weights (Hopfield coefficients)
    det = f2 - f1
    g = 0.0235
    denom = np.sqrt(det ** 2 + (2.0 * g) ** 2)
    w_plus = 0.5 * (1.0 + det / denom)   # high weight when f2 > f1 (left side)
    w_minus = 1.0 - w_plus                # high weight when f2 < f1 (right side)

    # Rich dark-slate absorption/transmission ridges along anti-crossing branches
    gamma_p = 0.0095 + 0.0065 * (1.0 - w_plus)
    gamma_m = 0.0095 + 0.0065 * (1.0 - w_minus)

    amp_p = 12.2 * (0.28 + 0.92 * w_plus)
    amp_m = 13.0 * (0.28 + 0.95 * w_minus)

    # Stronger dark slate peak near bottom-right corner where tuning mode sweeps down
    amp_m += 6.2 * np.exp(-((B2 - 0.958) / 0.015) ** 2)
    amp_p += 3.0 * np.exp(-((B2 - 0.903) / 0.016) ** 2)

    ridge_p = amp_p / (1.0 + ((F2 - f_plus) / gamma_p) ** 2)
    ridge_m = amp_m / (1.0 + ((F2 - f_minus) / gamma_m) ** 2)

    # Subtle bright halo (Fano interference dip) right beside the dark ridges
    halo_p = -6.8 * (0.4 + 0.6 * w_plus) * np.exp(-((F2 - (f_plus - 0.012)) / 0.0065) ** 2)
    halo_m = -6.0 * (0.4 + 0.6 * w_minus) * np.exp(-((F2 - (f_minus - 0.010)) / 0.0065) ** 2)

    # Subtle secondary olive band above upper branch on the left
    ghost = 3.2 * np.exp(-((F2 - (f_plus + 0.025)) / 0.014) ** 2) * np.exp(-((B2 - 0.905) / 0.022) ** 2)

    S += ridge_p + ridge_m + halo_p + halo_m + ghost

    # Fine experimental grain
    fine = gaussian_filter(rng.normal(0.0, 1.0, size=S.shape), sigma=(0.9, 0.9))
    S += 1.45 * fine
    return np.clip(S, -89.5, -46.5)


def _make_slice_b(rng):
    f = np.linspace(5.752, 5.858, 420)
    # Rising corrugated baseline
    y = -76.5 + 32.0 * (f - 5.752)
    y += 3.8 * np.sin((f - 5.752) * 145.0) * np.exp(-((f - 5.785) / 0.032) ** 2)
    y += 2.6 * np.cos((f - 5.752) * 290.0)
    # Deep sharp Fano dip at ~5.768 GHz (paired with blue star)
    y -= 30.0 * np.exp(-((f - 5.7675) / 0.0014) ** 2)
    y += 6.2 * np.exp(-((f - 5.7745) / 0.0045) ** 2)
    # Secondary ripple dips between 5.79 and 5.83
    y -= 8.5 * np.exp(-((f - 5.805) / 0.0038) ** 2)
    y -= 7.8 * np.exp(-((f - 5.826) / 0.0019) ** 2)
    # Prominent peak at ~5.845 GHz (paired with blue circle)
    y += 14.5 * np.exp(-((f - 5.8455) / 0.0058) ** 2)
    y += -7.0 * np.exp(-((f - 5.832) / 0.0045) ** 2)
    # High-frequency fine ripples & noise
    y += 1.8 * rng.normal(0.0, 1.0, size=f.shape)
    y += 1.6 * gaussian_filter(rng.normal(0.0, 1.0, size=f.shape), sigma=1.2)
    return f, np.clip(y, -103.0, -59.5)


def _make_slice_c(rng):
    f = np.linspace(5.750, 5.850, 420)
    # Steeply rising envelope from left, smooth dome in the middle (no flat clipping)
    y = -70.0 + 7.2 * np.exp(-((f - 5.778) / 0.019) ** 2)
    y -= 13.5 * np.exp(-((f - 5.808) / 0.015) ** 2)
    # Left roll-off
    y -= 31.0 * np.exp(-((f - 5.749) / 0.0045) ** 2)
    # Sharp dip #1 around 5.764 GHz (up-triangle region)
    y -= 31.0 * np.exp(-((f - 5.7640) / 0.0015) ** 2)
    # Sharp dip #2 around 5.816 GHz (near anti-crossing upper branch)
    y -= 33.0 * np.exp(-((f - 5.8160) / 0.0018) ** 2)
    # Sharp peak lobe at 5.825 GHz (down-triangle region)
    y += 3.5 * np.exp(-((f - 5.8255) / 0.0040) ** 2)
    # Sharp dip #3 around 5.8345 GHz
    y -= 32.5 * np.exp(-((f - 5.8345) / 0.0019) ** 2)
    # Fine ripples & measurement noise
    y += 1.6 * rng.normal(0.0, 1.0, size=f.shape)
    y += 1.3 * gaussian_filter(rng.normal(0.0, 1.0, size=f.shape), sigma=0.9)
    return f, np.clip(y, -102.6, -61.2)


def _make_slice_d(rng):
    f = np.linspace(5.700, 5.780, 420)
    # Baseline with big broad peak at ~5.724 GHz (circle) and dip at ~5.766 GHz (star)
    y = -76.5 - 5.8 * ((f - 5.720) / 0.060)
    y += 15.8 * np.exp(-((f - 5.7245) / 0.0092) ** 2)
    y -= 9.5 * np.exp(-((f - 5.7460) / 0.0070) ** 2)
    y += 5.8 * np.exp(-((f - 5.7580) / 0.0050) ** 2)
    y -= 22.0 * np.exp(-((f - 5.7660) / 0.0016) ** 2)
    y -= 10.0 * np.exp(-((f - 5.7710) / 0.0042) ** 2)
    # Extra high-frequency noise on right side (above 5.755 GHz)
    noise_amp = 1.0 + 2.5 * (1.0 / (1.0 + np.exp(-(f - 5.758) / 0.004)))
    y += noise_amp * rng.normal(0.0, 1.0, size=f.shape)
    return f, np.clip(y, -102.0, -61.0)


def main():
    rng = np.random.default_rng(20260418)

    # Dynamic palette & colormap hooks
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = _build_default_cmap()

    if env_pal or env_custom:
        pal = get_palette("auto")
        col_b = pal[0]
        col_c = pal[1 % len(pal)]
        col_d = pal[2 % len(pal)]
        col_fit = pal[3 % len(pal)]
    else:
        col_b = "#244B96"
        col_c = "#DC1E3C"
        col_d = "#6E1F64"
        col_fit = "#F5D033"

    # Match reference aspect ratio 1501 x 1409 (ar = 1.0653)
    fig = plt.figure(figsize=(8.52, 8.00), facecolor="#FFFFFF")

    # Panel (a) heatmap axes
    ax_a = fig.add_axes([0.145, 0.378, 0.710, 0.548])
    # Horizontal colorbar directly above panel (a)
    cax = fig.add_axes([0.455, 0.946, 0.375, 0.021])

    # Bottom row panels (b, c, d)
    y_bot, h_bot, w_bot = 0.072, 0.194, 0.214
    ax_b = fig.add_axes([0.105, y_bot, w_bot, h_bot])
    ax_c = fig.add_axes([0.440, y_bot, w_bot, h_bot])
    ax_d = fig.add_axes([0.775, y_bot, w_bot, h_bot])

    # ---- Panel (a): 2D Anti-crossing spectroscopic heatmap ----
    B_grid = np.linspace(0.900, 0.960, 320)
    F_grid = np.linspace(5.650, 5.950, 360)
    S_map = _make_heatmap(B_grid, F_grid, rng)

    im = ax_a.imshow(
        S_map,
        origin="lower",
        extent=[0.900, 0.960, 5.650, 5.950],
        aspect="auto",
        cmap=cmap,
        vmin=-90.0,
        vmax=-45.0,
        interpolation="bilinear",
    )

    # Colorbar
    cbar = fig.colorbar(im, cax=cax, orientation="horizontal")
    cbar.set_ticks([-90, -75, -60, -45])
    cax.xaxis.set_ticks_position("top")
    cax.tick_params(axis="x", labelsize=10.5, pad=3, length=3.5, width=0.9)
    for sp in cax.spines.values():
        sp.set_linewidth(0.8)
    fig.text(
        0.442,
        0.956,
        "传输增益 $S_{21}$ (dB)",
        ha="right",
        va="center",
        fontsize=10.5,
        color="#111111",
    )

    # Theoretical coupled-mode dash-dot lines
    B_line = np.linspace(0.900, 0.960, 400)
    fp_line, fm_line, _, _ = _coupled_branches(B_line)
    ax_a.plot(B_line, fp_line, ls="-.", lw=1.45, color=col_fit, zorder=4)
    ax_a.plot(B_line, fm_line, ls="-.", lw=1.45, color=col_fit, zorder=4)

    # Vertical cross-section dashed lines corresponding to b, c, d
    B_cuts = [(0.9175, col_b), (0.9295, col_c), (0.9460, col_d)]
    for bc, col in B_cuts:
        ax_a.axvline(bc, ls=(0, (4.5, 4.0)), lw=1.05, color=col, zorder=3)

    # Paired geometric markers on heatmap (matching b, c, d)
    # b (blue, B = 0.9175 T)
    fp_b, fm_b, _, _ = _coupled_branches(0.9175)
    ax_a.scatter([0.9175], [fp_b], marker="o", s=90, color=col_b, zorder=6)
    ax_a.scatter([0.9175], [fm_b], marker="*", s=140, color=col_b, zorder=6)

    # c (red, B = 0.9295 T)
    fp_c, fm_c, _, _ = _coupled_branches(0.9295)
    ax_a.scatter([0.9295], [fp_c + 0.015], marker="v", s=85, color=col_c, zorder=6)
    ax_a.scatter([0.9295], [fm_c - 0.012], marker="^", s=85, color=col_c, zorder=6)

    # d (purple, B = 0.9460 T)
    fp_d, fm_d, _, _ = _coupled_branches(0.9460)
    ax_a.scatter([0.9460], [fp_d], marker="*", s=140, color=col_d, zorder=6)
    ax_a.scatter([0.9460], [fm_d], marker="o", s=90, color=col_d, zorder=6)

    # 2g splitting double-headed arrow
    arrow_x = 0.9310
    fp_arr, fm_arr, _, _ = _coupled_branches(arrow_x)
    ax_a.annotate(
        "",
        xy=(arrow_x, fp_arr - 0.002),
        xytext=(arrow_x, fm_arr + 0.002),
        arrowprops=dict(arrowstyle="<->", color="#111111", lw=1.6, shrinkA=0, shrinkB=0),
        zorder=7,
    )
    ax_a.text(
        arrow_x + 0.0012,
        0.5 * (fp_arr + fm_arr),
        "$2g$",
        fontsize=11.0,
        ha="left",
        va="center",
        color="#111111",
        zorder=7,
    )

    # Equation annotations with arrows pointing to upper & lower branches
    eq_plus = r"$|\Psi^+\rangle = \alpha|\mathrm{M}_2\rangle + \beta|\mathrm{S}_a\rangle + \delta|\mathrm{S}_b\rangle + \gamma|\mathrm{M}_1\rangle$"
    eq_minus = r"$|\Psi^-\rangle = \alpha|\mathrm{M}_2\rangle + \beta|\mathrm{S}_a\rangle - \delta|\mathrm{S}_b\rangle + \gamma|\mathrm{M}_1\rangle$"
    ax_a.annotate(
        eq_plus,
        xy=(0.9325, 5.817),
        xytext=(0.9335, 5.896),
        ha="center",
        va="bottom",
        fontsize=10.3,
        color="#111111",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=12, shrinkA=3, shrinkB=2),
        zorder=8,
    )
    ax_a.annotate(
        eq_minus,
        xy=(0.9285, 5.763),
        xytext=(0.9225, 5.689),
        ha="center",
        va="top",
        fontsize=10.3,
        color="#111111",
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=12, shrinkA=3, shrinkB=2),
        zorder=8,
    )

    ax_a.set_xlim(0.900, 0.960)
    ax_a.set_ylim(5.650, 5.950)
    ax_a.xaxis.set_major_locator(FixedLocator([0.90, 0.92, 0.94, 0.96]))
    ax_a.yaxis.set_major_locator(FixedLocator([5.65, 5.75, 5.85, 5.95]))
    ax_a.set_xlabel("偏置场强 $B_0$ (T)", fontsize=11.5, labelpad=6)
    ax_a.set_ylabel("特征频率 $f_q$ (GHz)", fontsize=11.5, labelpad=6)
    ax_a.tick_params(axis="both", labelsize=10.0, length=4.0, width=0.9, pad=4)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # ---- Panels (b), (c), (d): Cross-section spectra ----
    yt = [-103.67, -88.50, -73.33, -58.17]

    # Panel b
    fb, yb = _make_slice_b(rng)
    ax_b.plot(fb, yb, color=col_b, lw=1.35, label="偏置 $B = 0.917$ T")
    ax_b.scatter([5.7695], [-68.8], marker="*", s=110, color=col_b, zorder=5)
    ax_b.scatter([5.8470], [-76.0], marker="o", s=78, color=col_b, zorder=5)
    ax_b.set_xlim(5.750, 5.860)
    ax_b.xaxis.set_major_locator(FixedLocator([5.75, 5.79, 5.82, 5.86]))
    ax_b.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    ax_b.legend(loc="upper left", frameon=False, fontsize=9.2, handlelength=1.4, handletextpad=0.5, borderaxespad=0.55)

    # Panel c
    fc, yc = _make_slice_c(rng)
    ax_c.plot(fc, yc, color=col_c, lw=1.35, label="偏置 $B = 0.929$ T")
    ax_c.scatter([5.7700], [-81.0], marker="^", s=72, color=col_c, zorder=5)
    ax_c.scatter([5.8225], [-63.2], marker="v", s=72, color=col_c, zorder=5)
    ax_c.set_xlim(5.750, 5.850)
    ax_c.xaxis.set_major_locator(FixedLocator([5.75, 5.78, 5.82, 5.85]))
    ax_c.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    leg_c = ax_c.legend(
        loc="lower left",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=0.88,
        fontsize=8.6,
        handlelength=1.1,
        handletextpad=0.4,
        borderpad=0.22,
        borderaxespad=0.45,
    )
    leg_c.set_zorder(7)

    # Panel d
    fd, yd = _make_slice_d(rng)
    ax_d.plot(fd, yd, color=col_d, lw=1.35, label="偏置 $B = 0.946$ T")
    ax_d.scatter([5.7245], [-81.5], marker="o", s=78, color=col_d, zorder=5)
    ax_d.scatter([5.7660], [-77.0], marker="*", s=110, color=col_d, zorder=5)
    ax_d.set_xlim(5.700, 5.780)
    ax_d.xaxis.set_major_locator(FixedLocator([5.70, 5.73, 5.75, 5.78]))
    ax_d.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
    leg_d = ax_d.legend(
        loc="upper right",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="none",
        framealpha=0.88,
        fontsize=8.6,
        handlelength=1.1,
        handletextpad=0.4,
        borderpad=0.22,
        borderaxespad=0.45,
    )
    leg_d.set_zorder(7)

    for ax in (ax_b, ax_c, ax_d):
        ax.set_ylim(-103.67, -58.17)
        ax.yaxis.set_major_locator(FixedLocator(yt))
        ax.yaxis.set_major_formatter(FormatStrFormatter("%.2f"))
        ax.set_xlabel("频率 (GHz)", fontsize=10.5, labelpad=6)
        ax.set_ylabel("响应幅值 $S_{21}$ (dB)", fontsize=10.0, labelpad=4)
        ax.tick_params(axis="both", labelsize=9.2, length=3.5, width=0.85, pad=3.5)
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#111111")

    # Panel labels (a, b, c, d) in crisp bold
    fig.text(0.015, 0.960, "a", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.015, 0.285, "b", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.352, 0.285, "c", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.688, 0.285, "d", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
