import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyArrowPatch
import numpy as np
from scipy.special import erfc

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# Default exact colors sampled from the original Nature Electronics figure
DEFAULT_PALETTE = [
    "#4B1775",  # 0: deep purple (curves, scatter, slow readout)
    "#A62E70",  # 1: magenta-rose (arrows, fast readout, error annotations)
    "#F6946F",  # 2: coral-orange (fits, avoided crossing, long T1)
    "#7A3A84",  # 3: mid purple
    "#C86283",  # 4: soft rose
    "#B65285",  # 5: uncertainty band rose
    "#D91920",  # 6: accent red arrow
    "#7F7F7F",  # 7: dashed reference grey
]

DEFAULT_CMAP_STOPS = [
    (0.00, "#120B33"),
    (0.16, "#2D115B"),
    (0.34, "#5C1B7B"),
    (0.52, "#952E7E"),
    (0.70, "#CC5373"),
    (0.86, "#F3906A"),
    (1.00, "#FBE1AC"),
]


def _resolve_colors():
    use_env_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_env_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + list(DEFAULT_PALETTE[len(pal):])
        pal = pal[:8]
    else:
        pal = list(DEFAULT_PALETTE)

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            if get_colormap is not None:
                cmap = get_colormap()
            else:
                cmap = LinearSegmentedColormap.from_list("nma_magma_orig", DEFAULT_CMAP_STOPS)
    else:
        cmap = LinearSegmentedColormap.from_list("nma_magma_orig", DEFAULT_CMAP_STOPS)
    return pal, cmap


def _setup_style():
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.linewidth"] = 0.7
    plt.rcParams["xtick.major.width"] = 0.65
    plt.rcParams["ytick.major.width"] = 0.65
    plt.rcParams["xtick.minor.width"] = 0.45
    plt.rcParams["ytick.minor.width"] = 0.45
    plt.rcParams["xtick.major.size"] = 3.2
    plt.rcParams["ytick.major.size"] = 3.2
    plt.rcParams["xtick.minor.size"] = 1.8
    plt.rcParams["ytick.minor.size"] = 1.8
    plt.rcParams["xtick.direction"] = "out"
    plt.rcParams["ytick.direction"] = "out"


def _add_top_colorbar(fig, ax, mappable, label, ticks=(0, 50, 100)):
    pos = ax.get_position()
    cb_w = pos.width * 0.44
    cb_h = 0.0115
    cb_x = pos.x0
    cb_y = pos.y1 + 0.0115
    cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    cb = fig.colorbar(mappable, cax=cax, orientation="horizontal")
    cb.set_ticks(list(ticks))
    cb.ax.xaxis.set_ticks_position("top")
    cb.ax.xaxis.set_label_position("top")
    cb.ax.tick_params(labelsize=8.0, pad=2.0, length=2.8, width=0.6)
    cb.outline.set_linewidth(0.65)
    cb.set_label(label, fontsize=8.8, labelpad=3.5)
    return cax, cb


def _synth_stability_map(rng):
    nx, ny = 220, 190
    x = np.linspace(0.6801, 0.6908, nx)
    y = np.linspace(1.0728, 1.0828, ny)
    X, Y = np.meshgrid(x, y)

    # Background texture with subtle vertical scan-line noise (authentic reflectometry look)
    Z = 19.0 + 4.5 * rng.standard_normal((ny, nx))
    col_noise = 3.8 * rng.standard_normal((1, nx))
    Z += col_noise

    # Gentle background gradient matching slight diagonal glow in upper-left & bottom-right
    Z += 8.0 * np.exp(-((X - 0.6813) ** 2 / 3.8e-6 + (Y - 1.0794) ** 2 / 3.2e-6))
    Z += 10.0 * np.exp(-((X - 0.6889) ** 2 / 4.5e-6 + (Y - 1.0748) ** 2 / 5.5e-6))

    # Diagonal outer charge-transition boundaries
    # 1) (1,1)/(0,1): from (0.6801, 1.0803) to (0.6826, 1.0781)
    y_lu = 1.0781 + (1.0803 - 1.0781) * (0.6826 - X) / (0.6826 - 0.6801)
    m_lu = X <= 0.6827
    Z += 33.0 * np.exp(-((Y - y_lu) / 0.00072) ** 2) * m_lu
    Z += 16.0 * np.exp(-((Y - (y_lu + 0.0003)) / 0.0014) ** 2) * (X <= 0.6829)

    # 2) (0,1)/(0,2): from (0.6826, 1.0781) down to (0.6833, 1.0728)
    x_ll = 0.6826 + (0.68325 - 0.6826) * (1.0781 - Y) / (1.0781 - 1.0728)
    m_ll = Y <= 1.0782
    Z += 26.0 * np.exp(-((X - x_ll) / 0.00038) ** 2) * m_ll

    # 3) (1,1)/(1,2): from (0.6866, 1.0781) up to (0.6861, 1.0828)
    x_ur = 0.6866 - (0.6866 - 0.68615) * (Y - 1.0781) / (1.0828 - 1.0781)
    m_ur = Y >= 1.0780
    Z += 16.0 * np.exp(-((X - x_ur) / 0.00034) ** 2) * m_ur

    # 4) (1,2)/(0,2): from (0.6866, 1.0781) down to (0.6901, 1.0746)
    y_lr = 1.0781 - (1.0781 - 1.0746) * (X - 0.6866) / (0.6901 - 0.6866)
    m_lr = X >= 0.6865
    # Broadens and brightens toward bottom-right
    w_lr = 0.00048 + 0.00085 * np.clip((X - 0.6866) / 0.0038, 0.0, 1.0)
    a_lr = 20.0 + 38.0 * np.clip((X - 0.6866) / 0.0032, 0.0, 1.0)
    Z += a_lr * np.exp(-((Y - y_lr) / w_lr) ** 2) * m_lr

    # Bright horizontal inter-well transition ridge (0,2)-(1,1)
    y_mid = 1.0781 + 0.00018 * (X - 0.6846) / 0.0020
    # Smooth flat-top envelope along x from 0.6826 to 0.6866
    env_x = 0.5 * (np.tanh((X - 0.68265) / 0.00028) - np.tanh((X - 0.68665) / 0.00032))
    ridge_core = 70.0 * np.exp(-((Y - y_mid) / 0.00028) ** 2) * env_x
    ridge_halo = 24.0 * np.exp(-((Y - y_mid) / 0.00072) ** 2) * env_x
    Z += ridge_core + ridge_halo

    # Subtle fine speckle noise across the ridge so it feels measured
    Z += 3.5 * rng.standard_normal((ny, nx)) * env_x * np.exp(-((Y - y_mid) / 0.0005) ** 2)

    # Darken very upper-left corner & lower-right far corner slightly
    Z -= 7.0 * np.exp(-((X - 0.6812) ** 2 / 1.5e-6 + (Y - 1.0742) ** 2 / 2.2e-6))
    Z -= 6.0 * np.exp(-((X - 0.6897) ** 2 / 1.6e-6 + (Y - 1.0816) ** 2 / 3.0e-6))

    # Slight vertical striping right above/below the bright line
    Z += 2.2 * np.sin(X * 14500.0) * rng.uniform(0.3, 1.0, (1, nx))

    return x, y, np.clip(Z, 0.0, 100.0)


def _synth_b_map(rng):
    nx, ny = 220, 180
    eps = np.linspace(-0.33, 0.33, nx)
    B = np.linspace(0.0, 600.0, ny)
    E, BB = np.meshgrid(eps, B)

    Z = 14.0 + 3.0 * rng.standard_normal((ny, nx))
    # Subtle horizontal/vertical detector streaks
    Z += 2.1 * rng.standard_normal((1, nx))
    Z += 1.1 * rng.standard_normal((ny, 1))

    # Bright resonance centered at eps=0, strongest at B=0, fading upward
    center = 0.012 * np.sin(BB / 135.0) - 0.008 * np.exp(-((BB - 20.0) / 55.0) ** 2)
    width = 0.022 + 0.012 * (BB / 300.0) + 0.016 * np.exp(-((BB - 10.0) / 48.0) ** 2)
    amp_b = (
        66.0 * np.exp(-((BB / 100.0) ** 1.35))
        + 44.0 * np.exp(-(((BB - 200.0) / 145.0) ** 2))
        + 12.0 * np.exp(-(((BB - 360.0) / 120.0) ** 2))
    )
    Z += amp_b * np.exp(-((E - center) / width) ** 2)

    # Broad faint glow around the peak base
    Z += 15.0 * np.exp(-(E / 0.075) ** 2) * np.exp(-(BB / 160.0) ** 1.2)
    Z += 9.0 * np.exp(-(E / 0.055) ** 2) * np.exp(-(((BB - 250.0) / 165.0) ** 2))

    # Darken outer lower corners slightly like original
    Z -= 6.5 * np.clip((np.abs(E) - 0.14) / 0.19, 0.0, 1.0) * np.exp(-BB / 180.0)

    return eps, B, np.clip(Z, 0.0, 100.0)


def _panel_a(fig, ax, pal, cmap, rng):
    x, y, Z = _synth_stability_map(rng)
    im = ax.imshow(
        Z,
        origin="lower",
        extent=[x[0], x[-1], y[0], y[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=0,
        vmax=100,
        interpolation="bilinear",
    )

    # Faint translucent white guide lines along the 4 diagonal boundaries
    guide_kw = dict(color="white", alpha=0.35, lw=2.3, solid_capstyle="round", zorder=3)
    ax.plot([0.6801, 0.68265], [1.0803, 1.0781], **guide_kw)
    ax.plot([0.68265, 0.68325], [1.0781, 1.0728], **guide_kw)
    ax.plot([0.68665, 0.68615], [1.0781, 1.0828], **guide_kw)
    ax.plot([0.68665, 0.6894], [1.0781, 1.0754], **guide_kw)

    # Charge-state labels
    lbl_kw = dict(color="white", fontsize=9.8, ha="center", va="center", zorder=4)
    ax.text(0.6817, 1.0811, "(1,1)", **lbl_kw)
    ax.text(0.6887, 1.0806, "(1,2)", **lbl_kw)
    ax.text(0.6811, 1.0746, "(0,1)", **lbl_kw)
    ax.text(0.6867, 1.0746, "(0,2)", **lbl_kw)

    # White trajectory E -> I -> M
    e_pt = (0.68035, 1.07685)
    i_pt = (0.6849, 1.07685)
    m_pt = (0.6849, 1.07815)
    ax.plot([e_pt[0], i_pt[0]], [e_pt[1], i_pt[1]], color="white", lw=1.35, zorder=5)
    ax.annotate(
        "",
        xy=(0.6834, 1.07685),
        xytext=(0.6818, 1.07685),
        arrowprops=dict(arrowstyle="-|>", color="white", lw=1.2, mutation_scale=8.5),
        zorder=6,
    )
    ax.annotate(
        "",
        xy=m_pt,
        xytext=i_pt,
        arrowprops=dict(arrowstyle="-|>", color="white", lw=1.35, mutation_scale=9.5),
        zorder=6,
    )
    ax.scatter(
        [e_pt[0], i_pt[0], m_pt[0]],
        [e_pt[1], i_pt[1], m_pt[1]],
        s=28,
        color="white",
        edgecolor="none",
        zorder=7,
    )
    ax.text(e_pt[0] + 0.00002, e_pt[1] + 0.00055, "E", color="white", fontsize=9.8, ha="center", va="bottom", zorder=7)
    ax.text(i_pt[0], i_pt[1] - 0.00045, "I", color="white", fontsize=9.8, ha="center", va="top", zorder=7)
    ax.text(m_pt[0], m_pt[1] + 0.00045, "M", color="white", fontsize=9.8, ha="center", va="bottom", zorder=7)

    # Dashed detuning arrow labeled epsilon
    ax.plot([0.6858, 0.6858], [1.0764, 1.07935], color="white", ls="--", lw=1.25, zorder=6)
    ax.annotate(
        "",
        xy=(0.6858, 1.07965),
        xytext=(0.6858, 1.0790),
        arrowprops=dict(arrowstyle="-|>", color="white", lw=1.25, mutation_scale=9.5),
        zorder=6,
    )
    ax.text(0.68555, 1.07985, r"$\varepsilon$", color="white", fontsize=10.5, ha="center", va="bottom", zorder=7)

    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(y[0], y[-1])
    ax.set_xticks([0.682, 0.686, 0.690])
    ax.set_xticklabels(["0.682", "0.686", "0.690"], fontsize=8.0)
    ax.set_yticks([1.074, 1.076, 1.078, 1.080, 1.082])
    ax.set_yticklabels(["1.074", "1.076", "1.078", "1.080", "1.082"], fontsize=8.0)
    ax.set_xlabel(r"控制电压 $u_1$ (V)", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"控制电压 $u_2$ (V)", fontsize=8.8, labelpad=4.0)
    ax.tick_params(pad=2.5)

    _add_top_colorbar(fig, ax, im, r"响应幅值 $V_{\mathrm{s}}$ (mV)", ticks=(0, 50, 100))
    return im


def _panel_b(ax, pal, rng):
    eps = np.linspace(-0.33, 0.33, 280)
    # Smooth Lorentzian-like peak (slight asymmetry as in real data)
    sigma = 0.032
    y_fit = -10.5 + 72.0 / (1.0 + (eps / sigma) ** 2) ** 1.15
    # Realistic correlated measurement noise
    raw_n = rng.standard_normal(eps.size)
    smooth_n = np.convolve(raw_n, np.array([0.2, 0.6, 0.2]), mode="same")
    # Emphasize slight oscillatory ringing on the baseline
    noise = 4.6 * smooth_n + 2.8 * np.sin(eps * 115.0) * np.exp(-(eps / 0.28) ** 2)
    y_meas = y_fit + noise
    # Slight dip on shoulder like original
    y_meas -= 3.5 * np.exp(-((eps - 0.045) / 0.014) ** 2)

    ax.plot(eps, y_meas, color=pal[0], lw=2.3, solid_capstyle="round", zorder=3)
    ax.plot(eps, y_fit, color=pal[2], ls="--", lw=1.35, dashes=(3.5, 2.2), zorder=4)

    # Region labels
    ax.text(-0.18, 30.0, "(0,2)", fontsize=9.6, color="#1A1A1A", ha="center", va="center")
    ax.text(0.18, 30.0, "(1,1)", fontsize=9.6, color="#1A1A1A", ha="center", va="center")

    # Noise amplitude double-arrow annotations (two opposing arrows for clarity)
    x_sig = -0.155
    ax.annotate(
        "",
        xy=(x_sig, -5.0),
        xytext=(x_sig, 5.0),
        arrowprops=dict(arrowstyle="-|>", color=pal[1], lw=1.25, mutation_scale=8.5),
        zorder=5,
    )
    ax.annotate(
        "",
        xy=(x_sig, -13.0),
        xytext=(x_sig, -21.5),
        arrowprops=dict(arrowstyle="-|>", color=pal[1], lw=1.25, mutation_scale=8.5),
        zorder=5,
    )
    ax.plot([x_sig - 0.012, x_sig + 0.012], [-5.0, -5.0], color=pal[1], lw=0.85, zorder=5)
    ax.plot([x_sig - 0.012, x_sig + 0.012], [-13.0, -13.0], color=pal[1], lw=0.85, zorder=5)
    ax.text(x_sig + 0.008, 3.0, r"$\sigma_{\mathrm{s}}$", fontsize=9.4, color=pal[1], ha="left", va="bottom")

    # Signal height arrow S_s
    x_s = 0.09
    ax.plot([x_s - 0.015, x_s + 0.015], [61.5, 61.5], color=pal[1], lw=0.85, zorder=5)
    ax.plot([x_s - 0.015, x_s + 0.015], [-10.5, -10.5], color=pal[1], lw=0.85, zorder=5)
    ax.annotate(
        "",
        xy=(x_s, 61.5),
        xytext=(x_s, -10.5),
        arrowprops=dict(arrowstyle="<|-|>", color=pal[1], lw=1.25, mutation_scale=8.5),
        zorder=5,
    )
    ax.text(x_s + 0.014, 53.0, r"$S_{\mathrm{s}}$", fontsize=9.6, color=pal[1], ha="left", va="center")

    ax.set_xlim(-0.32, 0.32)
    ax.set_ylim(-23, 73)
    ax.set_xticks([-0.2, 0.0, 0.2])
    ax.set_xticklabels(["−0.2", "0", "0.2"], fontsize=8.0)
    ax.set_yticks([-20, 0, 20, 40, 60])
    ax.set_yticklabels(["−20", "0", "20", "40", "60"], fontsize=8.0)
    ax.set_xlabel(r"失谐量 $\varepsilon$ (meV)", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"响应幅值 $V_{\mathrm{s}}$ (mV)", fontsize=8.8, labelpad=4.0)
    ax.tick_params(pad=2.5)


def _panel_c(fig, ax, pal, cmap, rng):
    eps, B, Z = _synth_b_map(rng)
    im = ax.imshow(
        Z,
        origin="lower",
        extent=[eps[0], eps[-1], B[0], B[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=0,
        vmax=100,
        interpolation="bilinear",
    )

    lbl_kw = dict(color="white", fontsize=9.6, ha="center", va="center", zorder=4)
    ax.text(-0.18, 280, "(0,2)", **lbl_kw)
    ax.text(0.18, 280, "(1,1)", **lbl_kw)

    ax.set_xlim(-0.32, 0.32)
    ax.set_ylim(0, 600)
    ax.set_xticks([-0.2, 0.0, 0.2])
    ax.set_xticklabels(["−0.2", "0", "0.2"], fontsize=8.0)
    ax.set_yticks([0, 200, 400, 600])
    ax.set_yticklabels(["0", "200", "400", "600"], fontsize=8.0)
    ax.set_xlabel(r"失谐量 $\varepsilon$ (meV)", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"偏置场 $B$ (mT)", fontsize=8.8, labelpad=4.0)
    ax.tick_params(pad=2.5)

    _add_top_colorbar(fig, ax, im, r"响应幅值 $V_{\mathrm{s}}$ (mV)", ticks=(0, 50, 100))
    return im


def _panel_d(ax, pal):
    e = np.linspace(-10.2, 10.2, 400)
    e_up = np.sqrt((0.5 * e) ** 2 + 1.0)
    e_dn = -np.sqrt((0.5 * e) ** 2 + 1.0)

    e_b0 = -0.5 * e
    e_bp = -0.5 * e + 2.45
    e_bm = -0.5 * e - 2.45

    ax.axvline(0.0, color=pal[7], ls="--", lw=1.45, dashes=(4.0, 3.0), zorder=1)

    ax.plot(e, e_bp, color=pal[0], lw=2.6, zorder=2)
    ax.plot(e, e_b0, color=pal[0], lw=2.6, zorder=2)
    ax.plot(e, e_bm, color=pal[0], lw=2.6, zorder=2)

    ax.plot(e, e_up, color=pal[2], lw=2.6, zorder=3)
    ax.plot(e, e_dn, color=pal[2], lw=2.6, zorder=3)

    # State labels (desensitized double-well basis A, B+, B0, B-)
    ax.text(-5.9, 3.85, "A(1,1)", color=pal[2], fontsize=8.8, rotation=-27, ha="center", va="center")
    ax.text(5.8, 3.80, "A(0,2)", color=pal[2], fontsize=8.8, rotation=27, ha="center", va="center")
    ax.text(-5.7, -3.75, "A(0,2)", color=pal[2], fontsize=8.8, rotation=27, ha="center", va="center")
    ax.text(5.2, -3.35, "A(1,1)", color=pal[2], fontsize=8.8, rotation=-27, ha="center", va="center")

    ax.text(-7.4, 2.15, r"B$_-$(1,1)", color=pal[0], fontsize=8.5, rotation=-27, ha="center", va="center")
    ax.text(6.6, 0.25, r"B$_+$(1,1)", color=pal[0], fontsize=8.5, rotation=-27, ha="center", va="center")
    ax.text(1.75, -0.05, r"B$_0$(1,1)", color=pal[0], fontsize=8.2, rotation=-26, ha="center", va="center")

    # White circled nodes I and M on lower avoided-crossing branch
    i_pos = (-4.85, -np.sqrt((0.5 * -4.85) ** 2 + 1.0))
    m_pos = (0.0, -1.0)
    ax.scatter(
        [i_pos[0], m_pos[0]],
        [i_pos[1], m_pos[1]],
        s=320,
        facecolor="white",
        edgecolor="#111111",
        lw=1.35,
        zorder=6,
    )
    ax.text(i_pos[0], i_pos[1] - 0.03, "I", fontsize=9.8, ha="center", va="center", color="#111111", zorder=7)
    ax.text(m_pos[0], m_pos[1] - 0.03, "M", fontsize=9.8, ha="center", va="center", color="#111111", zorder=7)

    # Black curved ramp arrows
    arr1 = FancyArrowPatch(
        (-8.6, -4.65),
        (-5.6, -3.05),
        connectionstyle="arc3,rad=0.07",
        arrowstyle="-|>",
        mutation_scale=9.5,
        lw=1.45,
        color="#111111",
        zorder=5,
    )
    arr2 = FancyArrowPatch(
        (-4.0, -2.02),
        (-0.82, -0.78),
        connectionstyle="arc3,rad=-0.10",
        arrowstyle="-|>",
        mutation_scale=9.5,
        lw=1.45,
        color="#111111",
        zorder=5,
    )
    # Red curved relaxation arrow from right of M down toward B-(1,1)
    arr_r = FancyArrowPatch(
        (0.82, -1.05),
        (0.82, -2.85),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>",
        mutation_scale=9.5,
        lw=1.7,
        color=pal[6],
        zorder=5,
    )
    ax.add_patch(arr1)
    ax.add_patch(arr2)
    ax.add_patch(arr_r)

    ax.set_xlim(-10.0, 10.0)
    ax.set_ylim(-5.0, 5.0)
    ax.set_xticks([-8, -4, 0, 4, 8])
    ax.set_xticklabels(["−8", "−4", "0", "4", "8"], fontsize=8.0)
    ax.set_yticks([-4, -2, 0, 2, 4])
    ax.set_yticklabels(["−4", "−2", "0", "2", "4"], fontsize=8.0)
    ax.set_xlabel(r"失谐量 $\varepsilon / t_c$", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"能级 $E / t_c$", fontsize=8.8, labelpad=4.0)
    ax.tick_params(pad=2.5)


def _panel_e(ax, pal, rng):
    tau_dense = np.logspace(np.log10(1.4e-8), np.log10(1.05e-4), 300)
    t1 = 24.0e-6
    v0 = 18.2
    v_fit = v0 * np.exp(-tau_dense / t1)
    band_hw = 2.0 + 0.9 * np.exp(-tau_dense / 2.2e-5)

    # Shaded uncertainty band (rose-magenta, behind curve and points)
    ax.fill_between(
        tau_dense,
        np.clip(v_fit - band_hw, 0.0, 22.5),
        np.clip(v_fit + band_hw, 0.0, 22.5),
        color=pal[5],
        alpha=0.88,
        lw=0,
        zorder=2,
    )
    ax.plot(tau_dense, v_fit, color=pal[2], lw=2.3, zorder=3)

    # Synthetic scattered data points matching density and spread
    tau_pts = np.logspace(np.log10(1.6e-8), np.log10(6.5e-5), 48)
    # Slight jitter in log time for authentic sampling
    tau_pts = np.sort(tau_pts * np.exp(rng.normal(0, 0.08, tau_pts.size)))
    v_pts = v0 * np.exp(-tau_pts / t1) + rng.normal(0.0, 1.35, tau_pts.size)
    # Add two characteristic lower outliers at early times
    v_pts[2] = 14.5
    v_pts[14] = 15.8
    v_pts = np.clip(v_pts, 0.8, 21.5)
    ax.scatter(tau_pts, v_pts, s=22, color=pal[0], edgecolor="none", zorder=4)

    # Relaxation annotation inside panel
    ax.text(2.2e-8, 8.6, r"$|\mathrm{A}\rangle$", fontsize=9.2, color="#111111", va="center", ha="left")
    ax.annotate(
        "",
        xy=(2.2e-7, 8.6),
        xytext=(4.6e-8, 8.6),
        arrowprops=dict(arrowstyle="-|>", color=pal[6], lw=1.45, mutation_scale=8.5),
        zorder=5,
    )
    ax.text(2.5e-7, 8.6, r"$|\mathrm{B}_-(1,1)\rangle$", fontsize=9.2, color="#111111", va="center", ha="left")
    ax.text(2.2e-8, 3.6, r"$T_1 = 24 \pm 7\ \mu\mathrm{s}$", fontsize=8.8, color=pal[2], va="center", ha="left")

    ax.set_xscale("log")
    ax.set_xlim(1.4e-8, 1.0e-4)
    ax.set_ylim(0.0, 22.5)
    ax.set_xticks([1e-7, 1e-6, 1e-5, 1e-4])
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.set_yticklabels(["0", "5", "10", "15", "20"], fontsize=8.0)
    ax.tick_params(axis="x", labelsize=8.0, pad=2.5)
    ax.tick_params(axis="y", labelsize=8.0, pad=2.5)
    ax.set_xlabel(r"保持时间 $\tau_{\mathrm{M}}$ (s)", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"响应幅值 $V_{\mathrm{s}}$ (mV)", fontsize=8.8, labelpad=4.0)


def _panel_f(ax, pal):
    tau = np.logspace(-7, np.log10(1.6e-4), 500)

    # Pure SNR error curves (log-log erfc-shaped sharp drop-offs)
    # Curve 1 (fast, high SNR): tau_min = 23 ns -> drops steeply to ~1e-2 at 9e-7 s
    e_snr_fast = 0.44 * erfc((tau / 3.8e-7) ** 0.72)
    # Curve 2 (slow, low SNR): tau_min = 7.6 us -> drops steeply to ~1e-2 at 1.5e-5 s
    e_snr_slow = 0.44 * erfc((tau / 6.2e-6) ** 0.78)

    # Relaxation infidelity branches (steep rising curves saturating at ~0.44)
    # Short T1 = 24 us branch rises from (9e-7, 0.01) to (1.1e-5, 0.40)
    e_rel_short = 0.44 * (1.0 - np.exp(-((tau / 9.2e-6) ** 1.65)))
    # Long T1 = 4.5 ms visual equivalent branch rises from (1.5e-5, 0.014) to (1.6e-4, 0.42)
    e_rel_long = 0.44 * (1.0 - np.exp(-((tau / 1.15e-4) ** 1.75)))

    # Combine with realistic ceiling near 0.44
    def combine(e1, e2):
        return np.clip(e1 + e2 - 1.15 * e1 * e2, 1e-4, 0.445)

    # 1) Magenta-rose curve: fast SNR + short T1
    y_mag = combine(e_snr_fast, e_rel_short)
    y_mag_lo = np.clip(y_mag * 0.78, 1e-4, 0.445)
    y_mag_hi = np.clip(y_mag * 1.24, 1e-4, 0.445)
    ax.fill_between(tau, y_mag_lo, y_mag_hi, color=pal[1], alpha=0.28, lw=0, zorder=1)
    ax.plot(tau, y_mag, color=pal[1], lw=2.8, zorder=3)
    # Dashed SNR-limited continuation downward past minimum
    m_f = e_snr_fast > 1e-3
    ax.plot(tau[m_f], e_snr_fast[m_f], color=pal[1], ls="--", lw=2.4, dashes=(3.0, 2.0), zorder=3)

    # 2) Coral-orange curve: slow SNR + long T1
    y_ora = combine(e_snr_slow, e_rel_long)
    y_ora_lo = np.clip(y_ora * 0.85, 1e-4, 0.445)
    y_ora_hi = np.clip(y_ora * 1.15, 1e-4, 0.445)
    ax.fill_between(tau, y_ora_lo, y_ora_hi, color=pal[2], alpha=0.25, lw=0, zorder=1)
    ax.plot(tau, y_ora, color=pal[2], lw=2.8, zorder=3)

    # 3) Deep-purple curve: slow SNR + short T1 (high valley near 0.28)
    y_pur = combine(e_snr_slow, e_rel_short)
    y_pur_lo = np.clip(y_pur * 0.90, 1e-4, 0.445)
    y_pur_hi = np.clip(y_pur * 1.08, 1e-4, 0.445)
    ax.fill_between(tau, y_pur_lo, y_pur_hi, color=pal[0], alpha=0.22, lw=0, zorder=2)
    ax.plot(tau, y_pur, color=pal[0], lw=2.8, zorder=4)

    # Alternating dashed purple overlay on the shared slow SNR drop-off branch
    m_s = (tau >= 1.9e-6) & (e_snr_slow > 2e-3)
    ax.plot(
        tau[m_s],
        e_snr_slow[m_s],
        color=pal[0],
        ls="--",
        lw=2.8,
        dashes=(3.0, 2.6),
        zorder=5,
    )

    # Tilted curve annotations matching original geometry
    ax.text(
        4.2e-7, 0.017, r"$\tau_{\min} = 23\ \mathrm{ns}$",
        color=pal[1], fontsize=8.5, rotation=-78, ha="center", va="center",
    )
    ax.text(
        2.15e-6, 0.068, r"$T_1 = 24\ \mu\mathrm{s}$",
        color=pal[1], fontsize=8.5, rotation=70, ha="center", va="center",
    )
    ax.text(
        6.1e-6, 0.0155, r"$\tau_{\min} = 7.6\ \mu\mathrm{s}$",
        color=pal[0], fontsize=8.5, rotation=-79, ha="center", va="center",
    )
    ax.text(
        4.8e-5, 0.125, r"$T_1 = 4.5\ \mathrm{ms}$",
        color=pal[2], fontsize=8.5, rotation=68, ha="center", va="center",
    )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1.0e-7, 1.6e-4)
    ax.set_ylim(5.5e-3, 0.50)
    ax.set_xticks([1e-7, 1e-6, 1e-5, 1e-4])
    ax.set_yticks([1e-2, 1e-1])
    ax.tick_params(axis="x", labelsize=8.0, pad=2.5)
    ax.tick_params(axis="y", labelsize=8.0, pad=2.5)
    ax.set_xlabel(r"积分时间 $\tau_{\mathrm{int}}$ (s)", fontsize=8.8, labelpad=4.0)
    ax.set_ylabel(r"误判率 $1 - \mathcal{F}_{\mathrm{r}}$", fontsize=8.8, labelpad=4.0)


def main():
    _setup_style()
    pal, cmap = _resolve_colors()
    rng = np.random.default_rng(20240407)

    # Exact aspect ratio matching original 1501x1927 (ar = 0.7789)
    fig = plt.figure(figsize=(7.40, 9.50), facecolor="#FFFFFF")

    gs = GridSpec(
        3,
        2,
        figure=fig,
        height_ratios=[1.26, 0.80, 1.00],
        width_ratios=[1.0, 1.0],
        left=0.105,
        right=0.975,
        top=0.915,
        bottom=0.060,
        wspace=0.255,
        hspace=0.355,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[2, 0])
    ax_d = fig.add_subplot(gs[0, 1])
    ax_e = fig.add_subplot(gs[1, 1])
    ax_f = fig.add_subplot(gs[2, 1])

    _panel_a(fig, ax_a, pal, cmap, rng)
    _panel_b(ax_b, pal, rng)
    _panel_c(fig, ax_c, pal, cmap, rng)
    _panel_d(ax_d, pal)
    _panel_e(ax_e, pal, rng)
    _panel_f(ax_f, pal)

    # Bold lowercase Nature-style panel labels
    label_specs = [
        (ax_a, "a", -0.175, 0.062),
        (ax_b, "b", -0.175, 0.015),
        (ax_c, "c", -0.175, 0.062),
        (ax_d, "d", -0.145, 0.008),
        (ax_e, "e", -0.145, 0.015),
        (ax_f, "f", -0.145, 0.012),
    ]
    for ax, ch, dx, dy in label_specs:
        pos = ax.get_position()
        fig.text(
            pos.x0 + dx * pos.width,
            pos.y1 + dy,
            ch,
            fontsize=11.5,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="bottom",
        )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00047.png"
    )
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
