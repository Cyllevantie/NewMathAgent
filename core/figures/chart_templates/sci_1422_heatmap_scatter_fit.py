import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import to_rgb, LinearSegmentedColormap
from matplotlib.ticker import LogLocator, NullFormatter
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return theme colors: exact Nature reference colors by default, or distinct recolored palette."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "accent": "#FA1818",
            "point": "#EB3838",
            "baseline": "#000000",
            "band": "#C6C6C6",
            "star_face": "#FF1A1A",
            "probe_rgb": (0.84, 0.16, 0.16),
            "sphere_tint": (1.0, 1.0, 1.0),
            "bar_cmap": LinearSegmentedColormap.from_list("ref_bar", ["#F5F5F5", "#A6A6A6"]),
            "bar_dark": "#000000",
            "fit_line": "#000000",
            "spine": "#000000",
        }

    # Theme recolor mode: pick strongly contrasting hues from get_palette("auto") / NMA_FIG_CMAP
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        pal = [matplotlib.colors.to_hex(cm(v)) for v in (0.18, 0.42, 0.65, 0.85, 0.30)]
    else:
        raw = list(get_palette("auto"))
        if not raw:
            raw = ["#0072B2", "#009E73", "#56B4E9", "#3C5488"]
        pal = raw

    ref_red = np.array(to_rgb("#FA1818"))
    # Sort palette entries by Euclidean RGB distance from default red so recolor is unmistakable
    pal_sorted = sorted(
        pal,
        key=lambda c: float(np.linalg.norm(np.array(to_rgb(c)) - ref_red)),
        reverse=True,
    )
    accent = pal_sorted[0]
    secondary = pal_sorted[1] if len(pal_sorted) > 1 else accent
    dark_tone = pal_sorted[-1] if len(pal_sorted) > 2 else "#1F2937"

    # Keep dark_tone rich and dark enough for baseline traces while clearly tinted
    dt_rgb = np.array(to_rgb(dark_tone)) * 0.55
    acc_rgb = np.array(to_rgb(accent))
    sec_rgb = np.array(to_rgb(secondary))
    band_rgb = 0.78 * np.ones(3) + 0.22 * (sec_rgb - 0.5)
    band_rgb = np.clip(band_rgb, 0.62, 0.90)

    bar_light = tuple(np.clip(0.92 + 0.08 * (sec_rgb - 0.5), 0.78, 0.97))
    bar_mid = tuple(np.clip(0.62 * np.ones(3) + 0.28 * (acc_rgb - 0.3), 0.25, 0.78))

    return {
        "recolor": True,
        "accent": accent,
        "point": accent,
        "baseline": matplotlib.colors.to_hex(np.clip(dt_rgb, 0.0, 1.0)),
        "band": matplotlib.colors.to_hex(band_rgb),
        "star_face": accent,
        "probe_rgb": acc_rgb,
        "sphere_tint": np.clip(0.65 + 0.45 * sec_rgb, 0.5, 1.0),
        "bar_cmap": LinearSegmentedColormap.from_list("recolor_bar", [bar_light, bar_mid]),
        "bar_dark": matplotlib.colors.to_hex(np.clip(acc_rgb * 0.38, 0.0, 1.0)),
        "fit_line": matplotlib.colors.to_hex(np.clip(acc_rgb * 0.45, 0.0, 1.0)),
        "spine": "#111111",
    }


def _make_probe_volume_rgba(rgb, size=128):
    """Soft glowing square representing the probe volume."""
    coords = np.linspace(-1.0, 1.0, size)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    d = np.maximum(np.abs(xx), np.abs(yy))
    # Smooth feathered square matching the defocused probe volume icon
    core = np.clip((0.92 - d) / 0.48, 0.0, 1.0)
    alpha = core ** 1.65
    shade = 0.68 + 0.30 * np.clip(1.0 - (xx + 0.18) * 0.28 - (yy + 0.18) * 0.28, 0.0, 1.0)
    rgba = np.ones((size, size, 4), dtype=float)
    for ch in range(3):
        rgba[..., ch] = np.clip(rgb[ch] * shade * (0.82 + 0.18 * alpha) + (1.0 - alpha) * 0.90, 0.0, 1.0)
    rgba[..., 3] = alpha
    return rgba


def _make_metallic_sphere_rgba(tint=(1.0, 1.0, 1.0), size=160):
    """3D shaded metallic colloid sphere with crisp upper-left specular highlight."""
    coords = np.linspace(-1.0, 1.0, size)
    yy, xx = np.meshgrid(coords, coords, indexing="ij")
    r2 = xx ** 2 + yy ** 2
    mask = r2 <= 0.92 ** 2
    z = np.sqrt(np.clip(0.92 ** 2 - r2, 0.0, 1.0)) / 0.92
    nx = xx / 0.92
    ny = -yy / 0.92
    nz = z

    lx, ly, lz = -0.38, 0.42, 0.82
    lnorm = np.sqrt(lx ** 2 + ly ** 2 + lz ** 2)
    lx, ly, lz = lx / lnorm, ly / lnorm, lz / lnorm

    diff = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    hx, hy, hz = lx, ly, lz + 1.0
    hnorm = np.sqrt(hx ** 2 + hy ** 2 + hz ** 2)
    spec = np.clip((nx * hx + ny * hy + nz * hz) / hnorm, 0.0, 1.0) ** 26

    # Slight rim bounce light at lower edge for realistic metallic depth
    rim = np.clip(1.0 - nz, 0.0, 1.0) ** 2.6 * 0.16
    gray = np.clip(0.14 + 0.56 * (diff ** 1.15) + 0.46 * spec + rim, 0.0, 1.0)

    # Anti-aliased alpha edge
    edge_r = np.sqrt(r2)
    alpha = np.clip((0.95 - edge_r) / 0.06, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=float)
    for ch in range(3):
        val = gray * tint[ch]
        rgba[..., ch] = np.clip(val, 0.0, 1.0)
    rgba[..., 3] = np.where(edge_r <= 0.95, alpha, 0.0)
    return rgba


def _star_polygon(cx, cy, r_outer, r_inner, n=5, angle_offset=np.pi / 2.0):
    verts = []
    for i in range(2 * n):
        ang = angle_offset + i * np.pi / n
        r = r_outer if i % 2 == 0 else r_inner
        verts.append((cx + r * np.cos(ang), cy + r * np.sin(ang)))
    return verts


def _gaussian(x, mu, sigma, amp):
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _lorentzian(x, mu, gamma, amp):
    return amp / (1.0 + ((x - mu) / gamma) ** 2)


def _style_clean_axes(ax, spine_color="#000000"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["bottom"].set_color(spine_color)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.tick_params(axis="both", which="major", direction="in", length=4.2, width=1.0, color=spine_color, pad=5)
    ax.tick_params(axis="both", which="minor", direction="in", length=2.4, width=0.8, color=spine_color)


def _generate_spectra_b(rng):
    x = np.linspace(754.0, 1134.0, 260)
    # STD: smooth reference Raman spectrum with dominant ~798 cm-1 peak & ~908 cm-1 band
    std = (
        0.045
        + _gaussian(x, 796.5, 11.2, 0.62)
        + _lorentzian(x, 797.5, 10.0, 0.20)
        + _gaussian(x, 907.0, 7.2, 0.44)
        + _gaussian(x, 934.0, 7.5, 0.12)
        + _gaussian(x, 980.0, 14.0, 0.08)
        + _gaussian(x, 758.0, 6.0, 0.14)
        + _gaussian(x, 1136.0, 12.0, 0.14)
        + 0.03 * np.exp(-((x - 1035.0) / 45.0) ** 2)
    )
    std = std - np.min(std)

    def noisy_trace(peak_amp=0.0, peak_mu=803.0, peak_w=6.5, bump_amp=0.22, right_rise=0.0, n_scale=0.145, seed_shift=0):
        local_rng = np.random.default_rng(100 + seed_shift)
        raw = local_rng.normal(0.0, n_scale, size=x.size)
        # Slightly sharpen/jagged spectral noise like real CCD Raman trace
        y = 0.72 * raw + 0.28 * np.roll(raw, 1)
        if peak_amp > 0:
            y += _gaussian(x, peak_mu, peak_w, peak_amp)
            # Add sharp spike near peak center
            idx = np.argmin(np.abs(x - peak_mu))
            y[idx - 1:idx + 2] += np.array([0.08, 0.22, 0.05]) * peak_amp
        # Broad weak artifact around ~865-875 cm-1 seen across traces
        y += _gaussian(x, 872.0, 12.0, bump_amp)
        if right_rise > 0:
            y += right_rise * np.clip((x - 1080.0) / 54.0, 0.0, 1.0) ** 1.4
            y += _gaussian(x, 1118.0, 9.0, 0.16 * right_rise)
        # Add subtle negative/positive outlier spikes characteristic of raw spectra
        for sp_idx in local_rng.integers(5, x.size - 5, size=9):
            y[sp_idx] += local_rng.choice([-1.0, 1.0]) * local_rng.uniform(0.18, 0.34)
        return y

    traces = [
        ("背景谱", noisy_trace(0.0, bump_amp=0.18, n_scale=0.105, seed_shift=1), False),
        ("vi", noisy_trace(0.0, bump_amp=0.19, n_scale=0.115, seed_shift=2), False),
        ("v", noisy_trace(0.0, bump_amp=0.20, n_scale=0.112, seed_shift=3), False),
        ("iv", noisy_trace(0.0, bump_amp=0.22, n_scale=0.112, seed_shift=4), False),
        ("iii", noisy_trace(0.76, peak_mu=800.5, peak_w=6.8, bump_amp=0.18, n_scale=0.145, seed_shift=5), True),
        ("ii", noisy_trace(0.68, peak_mu=806.0, peak_w=7.5, bump_amp=0.26, right_rise=0.45, n_scale=0.155, seed_shift=6), True),
        ("i", noisy_trace(0.62, peak_mu=804.0, peak_w=7.0, bump_amp=0.15, n_scale=0.165, seed_shift=7), True),
        ("标准谱", std, True),
    ]
    return x, traces


def _generate_spectra_d(rng):
    x = np.linspace(550.0, 954.0, 260)
    local_rng0 = np.random.default_rng(200)
    std = (
        0.03
        + _gaussian(x, 735.5, 9.8, 0.64)
        + _lorentzian(x, 736.5, 8.8, 0.22)
        + _gaussian(x, 790.0, 12.0, 0.08)
        + _gaussian(x, 682.0, 6.0, 0.05)
        + local_rng0.normal(0.0, 0.014, size=x.size)
    )
    std = std - np.min(std)

    def noisy_trace(peak_amp=0.0, peak_mu=744.0, peak_w=8.5, double_peak=False, n_scale=0.135, seed_shift=0):
        lr = np.random.default_rng(210 + seed_shift)
        raw = lr.normal(0.0, n_scale, size=x.size)
        y = 0.70 * raw + 0.30 * np.roll(raw, 1)
        if peak_amp > 0:
            if double_peak:
                y += _gaussian(x, 738.0, 6.2, peak_amp * 0.90)
                y += _gaussian(x, 752.0, 6.8, peak_amp * 0.95)
            else:
                y += _gaussian(x, peak_mu, peak_w, peak_amp)
                idx = np.argmin(np.abs(x - peak_mu))
                y[idx - 1:idx + 2] += np.array([0.08, 0.20, 0.06]) * peak_amp
        # Broad weak baseline fluctuation
        y += 0.09 * np.sin((x - 560.0) / 36.0) * (0.4 + 0.6 * lr.random())
        for sp_idx in lr.integers(6, x.size - 6, size=8):
            y[sp_idx] += lr.choice([-1.0, 1.0]) * lr.uniform(0.15, 0.30)
        return y

    traces = [
        ("背景谱", noisy_trace(0.0, n_scale=0.145, seed_shift=1), False),
        ("vi", noisy_trace(0.0, n_scale=0.118, seed_shift=2), False),
        ("v", noisy_trace(0.0, n_scale=0.115, seed_shift=3), False),
        ("iv", noisy_trace(0.0, n_scale=0.110, seed_shift=4), False),
        ("iii", noisy_trace(0.62, peak_mu=744.5, peak_w=7.2, n_scale=0.128, seed_shift=5), True),
        ("ii", noisy_trace(0.72, peak_mu=748.0, peak_w=8.0, n_scale=0.125, seed_shift=6), True),
        ("i", noisy_trace(0.70, double_peak=True, n_scale=0.145, seed_shift=7), True),
        ("标准谱", std, True),
    ]
    return x, traces


def build_figure():
    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Exact aspect ratio match to reference (1134 x 968, AR = 1.1715)
    fig = plt.figure(figsize=(9.45, 8.07), facecolor="#FFFFFF")

    # Invisible full-bleed anchor frame keeps bbox_inches="tight" at exact target AR
    anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    anchor.set_xlim(0.0, 1.0)
    anchor.set_ylim(0.0, 1.0)
    anchor.axis("off")

    # =========================================================================
    # 1. TOP SCHEMATIC: Raman mapping arrow, segmented gradient strip & legend
    # =========================================================================
    bar_x0, bar_x1 = 0.106, 0.912
    bar_w = bar_x1 - bar_x0
    bar_y0, bar_h = 0.870, 0.032

    # Top horizontal arrow
    arrow_y = 0.916
    anchor.annotate(
        "",
        xy=(bar_x1 + 0.004, arrow_y),
        xytext=(bar_x0 - 0.004, arrow_y),
        arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.45", lw=1.35, color=colors["spine"]),
    )
    anchor.text(
        0.509,
        0.941,
        "拉曼映射扫描",
        ha="center",
        va="center",
        fontsize=14.0,
        color=colors["spine"],
    )

    # Continuous gradient strip across 25 segments with selected solid black blocks
    n_cells = 25
    cell_w = bar_w / n_cells
    grad = np.linspace(0.0, 1.0, 512).reshape(1, -1)
    anchor.imshow(
        grad,
        extent=[bar_x0, bar_x1, bar_y0, bar_y0 + bar_h],
        aspect="auto",
        cmap=colors["bar_cmap"],
        vmin=0.0,
        vmax=1.0,
        zorder=1,
        interpolation="bilinear",
    )

    black_indices = {0, 2, 5, 8, 17, 20}
    for idx in range(n_cells):
        cx0 = bar_x0 + idx * cell_w
        if idx in black_indices:
            rect = patches.Rectangle(
                (cx0, bar_y0),
                cell_w,
                bar_h,
                facecolor=colors["bar_dark"],
                edgecolor="none",
                zorder=2,
            )
            anchor.add_patch(rect)
        if 0 < idx <= 23:
            anchor.plot([cx0, cx0], [bar_y0, bar_y0 + bar_h], color=colors["spine"], lw=0.95, zorder=3)

    # Crisp outer border of mapping strip (top, bottom, left, right)
    anchor.plot([bar_x0, bar_x1], [bar_y0, bar_y0], color=colors["spine"], lw=1.15, zorder=4)
    anchor.plot([bar_x0, bar_x1], [bar_y0 + bar_h, bar_y0 + bar_h], color=colors["spine"], lw=1.15, zorder=4)
    anchor.plot([bar_x0, bar_x0], [bar_y0, bar_y0 + bar_h], color=colors["spine"], lw=1.15, zorder=4)
    anchor.plot([bar_x1, bar_x1], [bar_y0, bar_y0 + bar_h], color=colors["spine"], lw=1.05, zorder=4)

    # Icon legend row below mapping strip
    leg_y = 0.826
    ar_fig = 9.45 / 8.07

    # Icon 1: Probe volume (soft glowing square)
    p_cx = 0.121
    p_h = 0.022
    p_w = p_h / ar_fig
    probe_img = _make_probe_volume_rgba(colors["probe_rgb"], size=128)
    anchor.imshow(
        probe_img,
        extent=[p_cx - p_w, p_cx + p_w, leg_y - p_h, leg_y + p_h],
        aspect="auto",
        zorder=3,
    )
    anchor.text(0.146, leg_y, "探测体积", ha="left", va="center", fontsize=13.5, color=colors["spine"])

    # Icon 2: Metallic colloids (3D shaded sphere)
    s_cx = 0.388
    s_h = 0.024
    s_w = s_h / ar_fig
    sphere_img = _make_metallic_sphere_rgba(colors["sphere_tint"], size=160)
    anchor.imshow(
        sphere_img,
        extent=[s_cx - s_w, s_cx + s_w, leg_y - s_h, leg_y + s_h],
        aspect="auto",
        zorder=3,
    )
    anchor.text(0.415, leg_y, "金属胶体", ha="left", va="center", fontsize=13.5, color=colors["spine"])

    # Icon 3: Target molecules (crisp outlined 5-point star)
    t_cx = 0.686
    t_ry = 0.023
    t_rx = t_ry / ar_fig
    raw_verts = _star_polygon(0.0, 0.0, 1.0, 0.42, n=5, angle_offset=np.pi / 2.0)
    star_verts = [(t_cx + vx * t_rx, leg_y + vy * t_ry) for vx, vy in raw_verts]
    star_patch = patches.Polygon(
        star_verts,
        closed=True,
        facecolor=colors["star_face"],
        edgecolor=colors["spine"],
        linewidth=1.1,
        zorder=3,
    )
    anchor.add_patch(star_patch)
    anchor.text(0.713, leg_y, "目标分子", ha="left", va="center", fontsize=13.5, color=colors["spine"])

    # =========================================================================
    # 2. PANEL b: Left stacked Raman spectra
    # =========================================================================
    ax_b = fig.add_axes([0.088, 0.118, 0.214, 0.655])
    ax_b.set_facecolor("#FFFFFF")
    _style_clean_axes(ax_b, colors["spine"])

    xb, traces_b = _generate_spectra_b(rng)
    offsets_b = [0.35, 1.50, 2.60, 3.72, 4.88, 6.04, 7.18, 8.32]

    # Gray highlight band spanning full panel height
    ax_b.axvspan(783.0, 822.0, ymin=0.0, ymax=1.0, color=colors["band"], alpha=1.0, zorder=0, lw=0)

    for (label, y_vals, is_signal), off in zip(traces_b, offsets_b):
        c = colors["accent"] if is_signal else colors["baseline"]
        lw = 1.45 if label == "标准谱" else 1.25
        ax_b.plot(xb, y_vals + off, color=c, lw=lw, solid_joinstyle="round", zorder=2)
        if label == "标准谱":
            lbl_x, lbl_y = 988.0, off + 0.44
        elif label == "背景谱":
            lbl_x, lbl_y = 995.0, off + 0.36
        else:
            lbl_x, lbl_y = 995.0, off + 0.36
        ax_b.text(lbl_x, lbl_y, label, ha="center", va="bottom", fontsize=12.2, color=colors["spine"], zorder=3)

    ax_b.set_xlim(754.0, 1134.0)
    ax_b.set_ylim(0.0, 10.15)
    ax_b.set_yticks([])
    ax_b.set_xticks([800, 900, 1000, 1100])
    ax_b.set_xticklabels(["800", "900", "1,000", "1,100"], fontsize=11.3, color=colors["spine"])
    ax_b.set_xlabel("拉曼位移 ($\\mathrm{cm}^{-1}$)", fontsize=12.8, labelpad=7, color=colors["spine"])
    ax_b.set_ylabel("拉曼强度 (a.u.)", fontsize=12.8, labelpad=14, color=colors["spine"])
    anchor.text(0.048, 0.778, "b", ha="center", va="center", fontsize=16.5, fontweight="bold", color=colors["spine"])

    # =========================================================================
    # 3. PANEL d: Middle stacked Raman spectra
    # =========================================================================
    ax_d = fig.add_axes([0.399, 0.118, 0.214, 0.655])
    ax_d.set_facecolor("#FFFFFF")
    _style_clean_axes(ax_d, colors["spine"])

    xd, traces_d = _generate_spectra_d(rng)
    offsets_d = [0.55, 1.68, 2.78, 3.88, 5.02, 6.14, 7.26, 8.38]

    ax_d.axvspan(716.0, 769.0, ymin=0.0, ymax=1.0, color=colors["band"], alpha=1.0, zorder=0, lw=0)

    for (label, y_vals, is_signal), off in zip(traces_d, offsets_d):
        c = colors["accent"] if is_signal else colors["baseline"]
        lw = 1.45 if label == "标准谱" else 1.25
        ax_d.plot(xd, y_vals + off, color=c, lw=lw, solid_joinstyle="round", zorder=2)
        if label == "标准谱":
            lbl_x, lbl_y = 852.0, off + 0.44
        elif label == "背景谱":
            lbl_x, lbl_y = 856.0, off + 0.36
        else:
            lbl_x, lbl_y = 848.0, off + 0.36
        ax_d.text(lbl_x, lbl_y, label, ha="center", va="bottom", fontsize=12.2, color=colors["spine"], zorder=3)

    ax_d.set_xlim(550.0, 954.0)
    ax_d.set_ylim(0.0, 10.15)
    ax_d.set_yticks([])
    ax_d.set_xticks([600, 700, 800, 900])
    ax_d.set_xticklabels(["600", "700", "800", "900"], fontsize=11.3, color=colors["spine"])
    ax_d.set_xlabel("拉曼位移 ($\\mathrm{cm}^{-1}$)", fontsize=12.8, labelpad=7, color=colors["spine"])
    ax_d.set_ylabel("拉曼强度 (a.u.)", fontsize=12.8, labelpad=14, color=colors["spine"])
    anchor.text(0.354, 0.778, "d", ha="center", va="center", fontsize=16.5, fontweight="bold", color=colors["spine"])

    # =========================================================================
    # 4. PANEL f: Upper-right log-log calibration curve (10^-13 to 10^-9 M)
    # =========================================================================
    ax_f = fig.add_axes([0.745, 0.506, 0.192, 0.267])
    ax_f.set_facecolor("#FFFFFF")
    _style_clean_axes(ax_f, colors["spine"])

    xf = np.array([1e-13, 1e-12, 1e-11, 1e-10])
    yf = np.array([0.295, 0.52, 0.94, 1.24])
    yerr_f = np.array([
        [0.065, 0.08, 0.11, 0.13],
        [0.075, 0.09, 0.12, 0.14],
    ])

    lx_f, ly_f = np.log10(xf), np.log10(yf)
    slope_f, inter_f = np.polyfit(lx_f, ly_f, 1)
    xf_fit = np.logspace(-13.0, -10.0, 60)
    yf_fit = 10.0 ** (slope_f * np.log10(xf_fit) + inter_f)

    ax_f.set_xscale("log")
    ax_f.set_yscale("log")
    ax_f.errorbar(
        xf, yf, yerr=yerr_f,
        fmt="o", color=colors["point"], ecolor=colors["point"],
        markersize=5.2, elinewidth=1.7, capsize=3.8, capthick=1.7,
        zorder=3,
    )
    ax_f.plot(xf_fit, yf_fit, color=colors["fit_line"], lw=1.7, zorder=4)

    ax_f.set_xlim(10 ** -13.95, 10 ** -9.0)
    ax_f.set_ylim(0.1, 100.0)
    ax_f.set_xticks([1e-13, 1e-11, 1e-9])
    ax_f.set_xticklabels(["$10^{-13}$", "$10^{-11}$", "$10^{-9}$"], fontsize=12.2, color=colors["spine"])
    ax_f.set_yticks([0.1, 1.0, 10.0, 100.0])
    ax_f.set_yticklabels(["0.1", "1.0", "10.0", "100.0"], fontsize=12.2, color=colors["spine"])
    ax_f.tick_params(axis="x", which="major", pad=6)
    ax_f.tick_params(axis="y", which="major", pad=5)
    ax_f.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax_f.xaxis.set_minor_formatter(NullFormatter())
    ax_f.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax_f.yaxis.set_minor_formatter(NullFormatter())

    ax_f.set_xlabel("浓度 (M)", fontsize=12.8, labelpad=6, color=colors["spine"])
    ax_f.set_ylabel("相对峰强 (%)", fontsize=12.6, labelpad=6, color=colors["spine"])
    ax_f.text(0.08, 0.86, "$R^2 = 0.99$", transform=ax_f.transAxes, fontsize=12.2, color=colors["spine"])
    anchor.text(0.654, 0.778, "f", ha="center", va="center", fontsize=16.5, fontweight="bold", color=colors["spine"])

    # =========================================================================
    # 5. PANEL g: Lower-right log-log calibration curve (10^-10 to 10^-6 M)
    # =========================================================================
    ax_g = fig.add_axes([0.745, 0.085, 0.192, 0.267])
    ax_g.set_facecolor("#FFFFFF")
    _style_clean_axes(ax_g, colors["spine"])

    xg = np.array([1e-9, 1e-8, 1e-7])
    yg = np.array([0.96, 1.88, 3.16])
    yerr_g = np.array([
        [0.34, 0.36, 0.44],
        [0.38, 0.42, 0.48],
    ])

    lx_g, ly_g = np.log10(xg), np.log10(yg)
    slope_g, inter_g = np.polyfit(lx_g, ly_g, 1)
    xg_fit = np.logspace(-9.0, -7.0, 60)
    yg_fit = 10.0 ** (slope_g * np.log10(xg_fit) + inter_g)

    ax_g.set_xscale("log")
    ax_g.set_yscale("log")
    ax_g.errorbar(
        xg, yg, yerr=yerr_g,
        fmt="o", color=colors["point"], ecolor=colors["point"],
        markersize=5.2, elinewidth=1.7, capsize=3.8, capthick=1.7,
        zorder=3,
    )
    ax_g.plot(xg_fit, yg_fit, color=colors["fit_line"], lw=1.7, zorder=4)

    ax_g.set_xlim(10 ** -10.0, 10 ** -6.0)
    ax_g.set_ylim(0.1, 100.0)
    ax_g.set_xticks([1e-10, 1e-8, 1e-6])
    ax_g.set_xticklabels(["$10^{-10}$", "$10^{-8}$", "$10^{-6}$"], fontsize=12.2, color=colors["spine"])
    ax_g.set_yticks([0.1, 1.0, 10.0, 100.0])
    ax_g.set_yticklabels(["0.1", "1.0", "10.0", "100.0"], fontsize=12.2, color=colors["spine"])
    ax_g.tick_params(axis="x", which="major", pad=7)
    ax_g.tick_params(axis="y", which="major", pad=6)
    ax_g.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax_g.xaxis.set_minor_formatter(NullFormatter())
    ax_g.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=20))
    ax_g.yaxis.set_minor_formatter(NullFormatter())

    # No x-label on panel g to faithfully match reference figure
    ax_g.set_ylabel("相对峰强 (%)", fontsize=12.6, labelpad=6, color=colors["spine"])
    ax_g.text(0.08, 0.86, "$R^2 = 0.99$", transform=ax_g.transAxes, fontsize=12.2, color=colors["spine"])
    anchor.text(0.654, 0.378, "g", ha="center", va="center", fontsize=16.5, fontweight="bold", color=colors["spine"])

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
