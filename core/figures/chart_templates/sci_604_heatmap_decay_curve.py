import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Polygon
from matplotlib.ticker import MultipleLocator, LogLocator, NullFormatter
import numpy as np
from scipy.optimize import curve_fit
from scipy.special import erf

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def _interp_colors(hex_list, n):
    rgbs = np.array([_hex_to_rgb(c) for c in hex_list])
    xs = np.linspace(0.0, 1.0, len(rgbs))
    xq = np.linspace(0.0, 1.0, n)
    out = np.column_stack([np.interp(xq, xs, rgbs[:, k]) for k in range(3)])
    return [tuple(row) for row in out]


def _make_streak_cmap():
    stops = [
        (0.00, "#000000"),
        (0.05, "#000060"),
        (0.14, "#0028D8"),
        (0.28, "#0088FF"),
        (0.42, "#00E2EE"),
        (0.56, "#2CF23A"),
        (0.71, "#FFEE00"),
        (0.85, "#FF7300"),
        (1.00, "#F80000"),
    ]
    return LinearSegmentedColormap.from_list("streak_nature", stops)


def _generate_heatmap_data(rng):
    t = np.linspace(0.0, 380.0, 420)
    w = np.linspace(640.0, 760.0, 260)
    T, W = np.meshgrid(t, w)

    # Hot-carrier / blue-shifted fan wing around t = 45..220 ps (smooth teardrop shape)
    onset_fan = 0.5 * (1.0 + erf((T - 58.0) / 16.0))
    w_center_fan = 678.0 + 30.0 * (1.0 - np.exp(-np.maximum(T - 42.0, 0.0) / 76.0))
    sig_w_fan = 17.5 - 3.5 * (1.0 - np.exp(-np.maximum(T - 42.0, 0.0) / 90.0))
    fan = 690.0 * onset_fan * np.exp(-np.maximum(T - 58.0, 0.0) / 128.0) * np.exp(
        -0.5 * ((W - w_center_fan) / sig_w_fan) ** 2
    )

    # Secondary blue upper shoulder (gentle curved front near 655-690 nm)
    onset_sh = 0.5 * (1.0 + erf((T - 52.0) / 13.0))
    shoulder = 360.0 * onset_sh * np.exp(-np.maximum(T - 56.0, 0.0) / 72.0) * np.exp(
        -0.5 * ((W - 670.0) / 12.5) ** 2
    )

    # Primary bright SF burst core at (52 ps, 706 nm)
    dx1 = (T - 52.0) / 14.5
    dy1 = (W - 706.0) / 9.2
    burst1 = 7000.0 * np.exp(-0.5 * (dx1 ** 2 + dy1 ** 2))
    # Halo around primary core
    burst1_halo = 880.0 * np.exp(-0.5 * (((T - 56.0) / 23.0) ** 2 + ((W - 706.0) / 15.0) ** 2))

    # Secondary pulse at (116 ps, 709 nm) — clear orange-red core with yellow-green ring
    dx2 = (T - 116.0) / 18.0
    dy2 = (W - 709.0) / 9.8
    burst2 = 1950.0 * np.exp(-0.5 * (dx2 ** 2 + dy2 ** 2))

    # Tertiary weak pulse at (200 ps, 710 nm)
    dx3 = (T - 200.0) / 38.0
    dy3 = (W - 710.0) / 11.8
    burst3 = 580.0 * np.exp(-0.5 * (dx3 ** 2 + dy3 ** 2))

    # Broad long decay tail centered around 709 nm
    onset_tail = 0.5 * (1.0 + erf((T - 44.0) / 18.0))
    tail = 480.0 * onset_tail * np.exp(-np.maximum(T - 55.0, 0.0) / 270.0) * np.exp(
        -0.5 * ((W - 709.0) / 13.5) ** 2
    )

    # Slight early-time leading glow
    early = 220.0 * np.exp(-0.5 * (((T - 29.0) / 13.0) ** 2 + ((W - 703.0) / 10.5) ** 2))

    sig = fan + shoulder + burst1 + burst1_halo + burst2 + burst3 + tail + early

    # Streak-camera Poisson speckle + dark baseline
    photon_scale = 22.0
    noisy = rng.poisson(np.clip((sig + 32.0) / photon_scale, 0.0, None)) * photon_scale
    noisy = noisy + rng.normal(0.0, 38.0, size=sig.shape)
    return t, w, np.clip(noisy, 0.0, 3200.0)


def _generate_trpl_curves(rng):
    t = np.linspace(0.0, 350.0, 620)
    fluences = [17, 34, 45, 56, 85, 113, 169, 198, 226, 283]

    # (slow_amp, t0, w0, tau_slow, a1, t1, s1l, s1r, a2, t2, s2, a3, t3, s3, a4, t4, s4, noise_rel, noise_add)
    params = {
        17:  (30.0, 38.0, 15.0, 350.0,   0.0,  55.0, 12.0, 12.0,   0.0, 115.0, 22.0,   0.0, 200.0, 26.0,  0.0, 270.0, 22.0, 0.30, 5.5),
        34:  (72.0, 36.0, 14.0, 300.0,   0.0,  55.0, 12.0, 12.0,   0.0, 115.0, 22.0,   0.0, 200.0, 26.0,  0.0, 270.0, 22.0, 0.16, 4.5),
        45:  (94.0, 35.0, 14.0, 285.0,  10.0,  60.0, 14.0, 14.0,   5.0, 118.0, 24.0,   0.0, 200.0, 26.0,  0.0, 270.0, 22.0, 0.13, 4.0),
        56:  (125., 34.0, 13.0, 260.0,  35.0,  56.0, 13.0, 13.0,  12.0, 116.0, 22.0,   0.0, 200.0, 26.0,  0.0, 270.0, 22.0, 0.10, 4.0),
        85:  (165., 30.0, 12.0, 230.0, 220.0,  55.0, 12.0, 11.5,  60.0, 114.0, 20.0,  22.0, 198.0, 24.0,  8.0, 268.0, 22.0, 0.06, 3.5),
        113: (240., 28.0, 11.5, 220.0, 960.0,  54.0, 11.0, 10.5, 165.0, 115.0, 19.0,  52.0, 200.0, 23.0, 20.0, 270.0, 22.0, 0.05, 3.0),
        169: (320., 26.0, 11.0, 210.0, 4100.,  53.0, 10.5, 10.0, 390.0, 116.0, 19.0, 120.0, 201.0, 23.0, 45.0, 271.0, 21.0, 0.045, 2.5),
        198: (390., 25.0, 10.8, 200.0, 7400.,  53.0, 10.2,  9.8, 520.0, 116.0, 18.5, 170.0, 200.0, 23.0, 58.0, 270.0, 21.0, 0.042, 2.5),
        226: (460., 24.0, 10.5, 195.0, 10100., 53.0, 10.0,  9.8, 720.0, 116.0, 18.5, 225.0, 200.0, 23.0, 75.0, 270.0, 21.0, 0.040, 2.5),
        283: (540., 23.0, 10.5, 190.0, 11500., 52.0, 10.0,  9.6, 860.0, 116.0, 18.5, 280.0, 201.0, 23.0, 95.0, 272.0, 21.0, 0.040, 2.5),
    }

    curves = {}
    fits = {}
    for f in fluences:
        (a_s, t0, w0, tau_s, a1, t1, s1l, s1r, a2, t2, s2, a3, t3, s3, a4, t4, s4, n_rel, n_add) = params[f]
        slow = a_s * 0.5 * (1.0 + erf((t - t0) / w0)) * np.exp(-np.maximum(t - t0, 0.0) / tau_s)
        s1 = np.where(t < t1, s1l, s1r)
        p1 = a1 * np.exp(-0.5 * ((t - t1) / s1) ** 2)
        p2 = a2 * np.exp(-0.5 * ((t - t2) / s2) ** 2)
        p3 = a3 * np.exp(-0.5 * ((t - t3) / s3) ** 2)
        p4 = a4 * np.exp(-0.5 * ((t - t4) / s4) ** 2)
        y_fit = slow + p1 + p2 + p3 + p4

        # Add realistic multiplicative & additive shot noise
        noise = rng.normal(0.0, 1.0, size=t.shape)
        y_raw = y_fit * (1.0 + n_rel * noise) + n_add * rng.normal(0.0, 1.0, size=t.shape)
        if f <= 34:
            # Occasional deep downward shot spikes matching low-fluence curve
            drop_mask = rng.random(t.shape) < (0.045 if f == 17 else 0.015)
            y_raw[drop_mask] *= rng.uniform(0.15, 0.5, size=drop_mask.sum())

        # Smooth floor above 0.5 for log plotting
        y_raw = np.clip(y_raw, 0.6, None)
        y_fit_c = np.clip(y_fit, 0.6, None)
        curves[f] = y_raw
        fits[f] = y_fit_c
    return t, fluences, curves, fits


def _generate_ta_curve(rng, mode):
    # Higher sampling density near early delay (matching original)
    t = np.concatenate([
        np.linspace(-1.5, -0.05, 18),
        np.linspace(0.0, 10.5, 130),
        np.linspace(10.8, 35.0, 48),
    ])
    y = np.zeros_like(t)
    pre = t < 0.0
    y[pre] = rng.normal(0.0, 0.042, size=pre.sum())

    rise_mask = (t >= 0.0) & (t < 1.1)
    y[rise_mask] = 0.92 * (1.0 - np.exp(-t[rise_mask] / 0.30)) + rng.normal(0.0, 0.042, size=rise_mask.sum())

    post = t >= 1.1
    tp = t[post]
    if mode == 20:
        base = 0.91 - 0.002 * tp + 0.03 * np.sin(tp / 2.6)
        nscale = np.where(tp < 7.5, 0.060, 0.024)
        yp = base + rng.normal(0.0, nscale)
        # Keep plateau peak near 1.0
        yp = yp / max(np.max(yp[:85]), 1e-6) * 0.99
    elif mode == 75:
        drop = 0.16 * 0.5 * (1.0 + erf((tp - 11.2) / 1.4))
        base = 0.90 - drop + 0.02 * np.cos(tp / 2.8)
        nscale = np.where(tp < 10.5, 0.058, 0.022)
        yp = base + rng.normal(0.0, nscale)
        yp = yp / max(np.max(yp[:100]), 1e-6) * 0.98
    elif mode == 95:
        dip = 0.25 * np.exp(-0.5 * ((tp - 6.3) / 0.45) ** 2)
        decay = 0.28 * 0.5 * (1.0 + erf((tp - 14.0) / 8.5))
        base = 0.90 - dip - decay + 0.025 * np.sin(tp / 2.4)
        nscale = np.where(tp < 6.0, 0.062, 0.026)
        yp = base + rng.normal(0.0, nscale)
        yp = yp / max(np.max(yp[:65]), 1e-6) * 0.98
    else:  # 150
        # Dramatic SF burst dip right around t=3.2..4.2 ps
        burst_dip = 0.72 * np.exp(-0.5 * ((tp - 3.65) / 0.42) ** 2)
        post_step = 0.34 * 0.5 * (1.0 + erf((tp - 3.5) / 0.45))
        slow_dec = 0.18 * (np.maximum(tp - 8.0, 0.0) / 27.0)
        base = 0.93 - post_step - burst_dip - slow_dec + 0.025 * np.sin(tp / 3.1)
        nscale = np.where(tp < 3.2, 0.065, 0.024)
        yp = base + rng.normal(0.0, nscale)
        # Ensure sharp dip drops cleanly down to ~0.16
        dip_idx = np.argmin(np.abs(tp - 3.7))
        yp[dip_idx] = 0.15
        yp = yp / max(np.max(yp[:40]), 1e-6) * 0.99

    y[post] = yp
    return t, y


def _add_gradient_fill(ax, t, y, color_hex="#F4BCC6", max_alpha=0.22):
    # Render a subtle vertical gradient clipped under the curve
    grad = np.linspace(0.0, 1.0, 128).reshape(-1, 1)
    rgba = np.zeros((128, 1, 4))
    rgb = to_rgba(color_hex)[:3]
    rgba[:, 0, :3] = rgb
    rgba[:, 0, 3] = max_alpha * (grad[:, 0] ** 1.15)
    im = ax.imshow(
        rgba,
        aspect="auto",
        extent=[t.min(), t.max(), 0.0, 1.05],
        origin="lower",
        zorder=1,
        interpolation="bicubic",
    )
    verts = [(t[0], 0.0)] + list(zip(t, np.clip(y, 0.0, 1.12))) + [(t[-1], 0.0)]
    poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none")
    ax.add_patch(poly)
    im.set_clip_path(poly)


def main():
    rng = np.random.default_rng(20260409)

    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal = get_palette("auto") if recolor else None

    # Default Nature colors vs theme-recolor colors
    if recolor and pal is not None and len(pal) >= 4:
        trpl_colors = _interp_colors([pal[0], pal[min(2, len(pal)-1)], pal[-1]], 10)
        fit_low_col = pal[min(1, len(pal)-1)]
        fit_high_col = pal[0]
        se_col = pal[min(3, len(pal)-1)]
        sf_col = pal[0]
        trpl_tri_col = pal[0]
        ta_tri_col = pal[1]
        theory_col = pal[min(2, len(pal)-1)]
        ta_fill_col = pal[0]
        ta_fill_alpha = 0.34
        ta_line_col = pal[min(2, len(pal)-1)]
        annot_col = pal[0]
    else:
        trpl_colors = [
            "#111111", "#281414", "#401818", "#581B1B", "#721C1C",
            "#8A1D1D", "#A21E1E", "#BA2020", "#D22222", "#E82424",
        ]
        fit_low_col = "#A4A4A4"
        fit_high_col = "#4E68BA"
        se_col = "#595959"
        sf_col = "#D93A34"
        trpl_tri_col = "#0033CC"
        ta_tri_col = "#CC1111"
        theory_col = "#1A1A1A"
        ta_fill_col = "#F5B8C4"
        ta_fill_alpha = 0.22
        ta_line_col = "#111111"
        annot_col = "#111111"

    if cmap_env:
        heat_cmap = plt.get_cmap(cmap_env).copy()
        heat_vmin = 0.0
    else:
        heat_cmap = _make_streak_cmap()
        heat_cmap.set_under("#000000")
        heat_vmin = 240.0

    fig = plt.figure(figsize=(10.96, 7.50), facecolor="#FFFFFF")

    # Precise axes positions tuned to Nature Fig2 (1810x1239, AR=1.461)
    ax_a = fig.add_axes([0.064, 0.606, 0.318, 0.376])
    ax_b = fig.add_axes([0.062, 0.068, 0.320, 0.418])
    ax_c1 = fig.add_axes([0.483, 0.726, 0.214, 0.256])
    ax_c2 = fig.add_axes([0.770, 0.726, 0.216, 0.256])
    ax_d1 = fig.add_axes([0.483, 0.390, 0.224, 0.222])
    ax_d2 = fig.add_axes([0.762, 0.390, 0.224, 0.222])
    ax_d3 = fig.add_axes([0.483, 0.068, 0.224, 0.222])
    ax_d4 = fig.add_axes([0.762, 0.068, 0.224, 0.222])

    # Panel letters (bold lowercase, matching Nature style)
    fig.text(0.004, 0.990, "a", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.004, 0.504, "b", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.416, 0.990, "c", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.416, 0.625, "d", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")

    # ── Panel a: 2D Streak-camera fluorescence heatmap ──────────────────────
    t_h, w_h, Z = _generate_heatmap_data(rng)
    im = ax_a.imshow(
        Z,
        origin="upper",
        aspect="auto",
        extent=[t_h.min(), t_h.max(), w_h.max(), w_h.min()],
        cmap=heat_cmap,
        vmin=heat_vmin,
        vmax=2000.0,
        interpolation="nearest",
    )
    ax_a.set_xlim(0, 380)
    ax_a.set_ylim(760, 640)
    ax_a.set_xticks([0, 100, 200, 300])
    ax_a.xaxis.set_minor_locator(MultipleLocator(50))
    ax_a.set_yticks([640, 660, 680, 700, 720, 740, 760])
    ax_a.yaxis.set_minor_locator(MultipleLocator(10))
    ax_a.set_xlabel("时间 (ps)", fontsize=9.8, labelpad=4)
    ax_a.set_ylabel("波长 (nm)", fontsize=9.8, labelpad=5)
    ax_a.tick_params(axis="both", which="major", labelsize=8.8, length=3.8, width=0.8, direction="out")
    ax_a.tick_params(axis="both", which="minor", length=2.0, width=0.6, direction="out")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111111")

    # Inset horizontal colorbar in lower-right of panel a
    cax = ax_a.inset_axes([0.695, 0.112, 0.252, 0.036])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([])
    cb.outline.set_edgecolor("#FFFFFF")
    cb.outline.set_linewidth(0.8)
    cb_txt_col = "#FFFFFF"
    ax_a.text(0.821, 0.168, "强度 (a.u.)", transform=ax_a.transAxes,
              color=cb_txt_col, fontsize=8.4, ha="center", va="bottom")
    ax_a.text(0.695, 0.095, "240" if not cmap_env else "0", transform=ax_a.transAxes,
              color=cb_txt_col, fontsize=8.0, ha="center", va="top")
    ax_a.text(0.947, 0.095, "2,000", transform=ax_a.transAxes,
              color=cb_txt_col, fontsize=8.0, ha="center", va="top")

    # ── Panel b: Multi-fluence TRPL decay curves ────────────────────────────
    t_b, fluences, curves, fits = _generate_trpl_curves(rng)
    handles = []
    labels = []
    for idx, f in enumerate(fluences):
        col = trpl_colors[idx]
        line, = ax_b.plot(t_b, curves[f], color=col, lw=0.95, zorder=2 + idx * 0.05)
        fcol = fit_low_col if f <= 56 else fit_high_col
        ax_b.plot(t_b, fits[f], color=fcol, lw=1.25, alpha=0.92, zorder=5 + idx * 0.05)
        handles.append(line)
        labels.append(f"{f}")

    ax_b.set_yscale("log")
    ax_b.set_xlim(0, 350)
    ax_b.set_ylim(1.0, 2.8e4)
    ax_b.set_xticks([0, 100, 200, 300])
    ax_b.xaxis.set_minor_locator(MultipleLocator(50))
    ax_b.set_yticks([1e0, 1e1, 1e2, 1e3, 1e4])
    ax_b.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_b.yaxis.set_minor_formatter(NullFormatter())
    ax_b.set_xlabel("时间 (ps)", fontsize=9.8, labelpad=4)
    ax_b.set_ylabel("荧光强度 (a.u.)", fontsize=9.8, labelpad=4)
    ax_b.tick_params(axis="both", which="major", labelsize=8.8, length=3.8, width=0.8)
    ax_b.tick_params(axis="both", which="minor", length=2.0, width=0.6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.8)
    ax_b.spines["bottom"].set_linewidth(0.8)

    leg_b = ax_b.legend(
        handles, labels,
        title="激发通量 ($\\mu$J cm$^{-2}$)",
        ncol=2,
        frameon=False,
        loc="upper right",
        bbox_to_anchor=(1.02, 1.01),
        fontsize=8.3,
        title_fontsize=8.6,
        handlelength=1.6,
        handletextpad=0.45,
        columnspacing=1.1,
        labelspacing=0.22,
    )
    leg_b._legend_box.align = "center"

    # ── Panel c-left: Log-log power dependence ──────────────────────────────
    p_se = np.array([17.0, 34.0, 45.0, 56.0])
    i_se = np.array([23.0, 68.0, 103.0, 146.0])
    p_sf = np.array([85.0, 113.0, 169.0, 198.0, 226.0, 283.0])
    i_sf = np.array([380.0, 1380.0, 4800.0, 8100.0, 10600.0, 12100.0])

    px_se = np.geomspace(10.0, 58.0, 80)
    py_se = 0.285 * (px_se ** 1.55)
    px_sf = np.geomspace(54.0, 315.0, 100)
    py_sf = 0.000435 * (px_sf ** 3.16)

    ax_c1.loglog(px_se, py_se, color=se_col, lw=1.0, zorder=2)
    ax_c1.loglog(px_sf, py_sf, color=sf_col, lw=1.05, zorder=2)
    ax_c1.scatter(p_se, i_se, s=36, color=se_col, edgecolor=se_col, linewidth=0.5, zorder=4)
    ax_c1.scatter(p_sf, i_sf, s=36, color=sf_col, edgecolor=sf_col, linewidth=0.5, zorder=4)
    # Small overlap red ring around the crossover point at 56 matching original
    ax_c1.scatter([56.0], [146.0], s=44, facecolor="none", edgecolor=sf_col, linewidth=0.8, zorder=3)

    ax_c1.set_xlim(10, 400)
    ax_c1.set_ylim(8, 6.5e4)
    ax_c1.set_xticks([10, 100])
    ax_c1.set_xticklabels(["10", "100"])
    ax_c1.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10))
    ax_c1.xaxis.set_minor_formatter(NullFormatter())
    ax_c1.set_yticks([1e1, 1e2, 1e3, 1e4])
    ax_c1.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_c1.yaxis.set_minor_formatter(NullFormatter())
    ax_c1.set_xlabel("激发通量 ($\\mu$J cm$^{-2}$)", fontsize=9.8, labelpad=4)
    ax_c1.set_ylabel("$I_{\\mathrm{PL0}}$ (a.u.)", fontsize=10.0, labelpad=3)
    ax_c1.tick_params(axis="both", which="major", labelsize=8.8, length=3.6, width=0.8)
    ax_c1.tick_params(axis="both", which="minor", length=2.0, width=0.6)
    ax_c1.spines["top"].set_visible(False)
    ax_c1.spines["right"].set_visible(False)
    ax_c1.spines["left"].set_linewidth(0.8)
    ax_c1.spines["bottom"].set_linewidth(0.8)

    ax_c1.text(0.58, 0.72, "$I_{\\mathrm{SF0}} \\sim P^{3.16\\pm0.07}$",
               transform=ax_c1.transAxes, fontsize=9.2, ha="right", va="center", color=annot_col)
    ax_c1.text(0.27, 0.17, "$I_{\\mathrm{SE0}} \\sim P^{1.55\\pm0.06}$",
               transform=ax_c1.transAxes, fontsize=9.2, ha="left", va="center", color=annot_col)

    # ── Panel c-right: Delay time tau_D vs fluence ──────────────────────────
    p_trpl = np.array([56.0, 85.0, 113.0, 169.0, 198.0, 226.0, 283.0])
    tau_trpl = np.array([11.7, 5.7, 3.3, 2.2, 1.6, 1.6, 1.5])
    err_trpl = np.array([2.4, 1.1, 0.55, 0.45, 0.35, 0.35, 0.40])

    p_ta = np.array([75.0, 95.0, 150.0])
    tau_ta = np.array([8.6, 4.6, 2.5])
    err_ta = np.array([1.5, 1.0, 0.60])

    def _theory_fn(x, a, b, c):
        return a * (x ** (-b)) + c

    p_all = np.concatenate([p_trpl, p_ta])
    t_all = np.concatenate([tau_trpl, tau_ta])
    popt, _ = curve_fit(_theory_fn, p_all, t_all, p0=[18000.0, 1.85, 0.5], maxfev=5000)
    p_th = np.linspace(45.0, 300.0, 260)
    tau_th = _theory_fn(p_th, *popt)

    ax_c2.plot(p_th, tau_th, color=theory_col, lw=1.05, label="理论拟合", zorder=2)
    ax_c2.errorbar(
        p_trpl, tau_trpl, yerr=err_trpl, fmt="^",
        markersize=6.2, markerfacecolor="#FFFFFF", markeredgecolor=trpl_tri_col, markeredgewidth=1.35,
        ecolor="#1A1A1A", elinewidth=0.9, capsize=0, linestyle="none", label="瞬态荧光 (TRPL)", zorder=4,
    )
    ax_c2.errorbar(
        p_ta, tau_ta, yerr=err_ta, fmt="^",
        markersize=6.2, markerfacecolor="#FFFFFF", markeredgecolor=ta_tri_col, markeredgewidth=1.35,
        ecolor="#1A1A1A", elinewidth=0.9, capsize=0, linestyle="none", label="瞬态吸收 (TA)", zorder=4,
    )
    # Re-order legend to TRPL, TA, Theory matching Nature original
    h_c2, l_c2 = ax_c2.get_legend_handles_labels()
    order = [1, 2, 0]
    ax_c2.legend(
        [h_c2[i] for i in order], [l_c2[i] for i in order],
        frameon=False, loc="upper right", bbox_to_anchor=(1.02, 1.00),
        fontsize=8.2, handlelength=1.4, handletextpad=0.5, labelspacing=0.35,
    )

    ax_c2.set_xlim(35, 300)
    ax_c2.set_ylim(0, 15)
    ax_c2.set_xticks([100, 200, 300])
    ax_c2.xaxis.set_minor_locator(MultipleLocator(50))
    ax_c2.set_yticks([0, 3, 6, 9, 12, 15])
    ax_c2.yaxis.set_minor_locator(MultipleLocator(1.5))
    ax_c2.set_xlabel("激发通量 ($\\mu$J cm$^{-2}$)", fontsize=9.8, labelpad=4)
    ax_c2.set_ylabel("$\\tau_{\\mathrm{D}}$ (ps)", fontsize=10.0, labelpad=3)
    ax_c2.tick_params(axis="both", which="major", labelsize=8.6, length=3.6, width=0.8)
    ax_c2.tick_params(axis="both", which="minor", length=2.0, width=0.6)
    ax_c2.spines["top"].set_visible(False)
    ax_c2.spines["right"].set_visible(False)
    ax_c2.spines["left"].set_linewidth(0.8)
    ax_c2.spines["bottom"].set_linewidth(0.8)

    # ── Panel d: 2x2 Transient Absorption curves ────────────────────────────
    d_specs = [
        (ax_d1, 20,  True,  False),
        (ax_d2, 75,  False, False),
        (ax_d3, 95,  True,  True),
        (ax_d4, 150, False, True),
    ]
    for ax_d, fluence, show_y, show_x in d_specs:
        td, yd = _generate_ta_curve(rng, fluence)
        _add_gradient_fill(ax_d, td, yd, color_hex=ta_fill_col, max_alpha=ta_fill_alpha)
        ax_d.plot(td, yd, color=ta_line_col, lw=0.88, zorder=3)

        ax_d.set_xlim(-1.5, 35.0)
        ax_d.set_ylim(-0.14, 1.13)
        ax_d.set_xticks([0, 10, 20, 30])
        ax_d.xaxis.set_minor_locator(MultipleLocator(5))
        ax_d.set_yticks([0.0, 0.5, 1.0])
        ax_d.yaxis.set_minor_locator(MultipleLocator(0.25))
        if show_y:
            ax_d.set_yticklabels(["0", "0.5", "1.0"])
            ax_d.set_ylabel("$-\\Delta A$ (归一化)", fontsize=9.6, labelpad=4)
        else:
            ax_d.set_yticklabels([])
        if show_x:
            ax_d.set_xlabel("时间 (ps)", fontsize=9.6, labelpad=4)

        ax_d.tick_params(axis="both", which="major", labelsize=8.6, length=3.6, width=0.8)
        ax_d.tick_params(axis="both", which="minor", length=2.0, width=0.6)
        ax_d.spines["top"].set_visible(False)
        ax_d.spines["right"].set_visible(False)
        ax_d.spines["left"].set_linewidth(0.8)
        ax_d.spines["bottom"].set_linewidth(0.8)

        ax_d.text(
            0.97, 0.14, f"{fluence} $\\mu$J cm$^{{-2}}$",
            transform=ax_d.transAxes, fontsize=8.8, ha="right", va="bottom", color=annot_col,
        )

    # Annotations specific to 75 and 150 panels
    ax_d2.annotate(
        "", xy=(10.5, 0.68), xytext=(0.9, 0.68),
        arrowprops=dict(arrowstyle="<->", linestyle="--", color=annot_col, lw=0.95, shrinkA=0, shrinkB=0),
        zorder=5,
    )
    ax_d2.text(5.7, 0.55, "延迟", fontsize=9.0, ha="center", va="center", color=annot_col)

    ax_d4.annotate(
        "超荧光脉冲",
        xy=(4.1, 0.52), xytext=(7.2, 0.68),
        fontsize=9.0, ha="left", va="center", color=annot_col,
        arrowprops=dict(arrowstyle="->", color=annot_col, lw=0.95, shrinkA=2, shrinkB=2),
        zorder=5,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
