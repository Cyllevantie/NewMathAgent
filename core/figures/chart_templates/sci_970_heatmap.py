# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib.cm import ScalarMappable
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Coordinate transform: piecewise linear (t <= 1 ps) + log10 (t >= 1 ps)
# ---------------------------------------------------------------------------
U_T0 = 0.045
U_T1 = 0.112
T_MAX = 3900.0
LOG_T_MAX = np.log10(T_MAX)
U_SLOPE = (1.0 - U_T1) / LOG_T_MAX
T_MIN = -U_T0 / (U_T1 - U_T0)  # ~ -0.67 ps


def time_to_u(t: np.ndarray) -> np.ndarray:
    t_arr = np.asarray(t, dtype=float)
    u = np.empty_like(t_arr)
    mask = t_arr <= 1.0
    u[mask] = U_T0 + (U_T1 - U_T0) * t_arr[mask]
    u[~mask] = U_T1 + U_SLOPE * np.log10(np.maximum(t_arr[~mask], 1.0))
    return u


def u_to_time(u: np.ndarray) -> np.ndarray:
    u_arr = np.asarray(u, dtype=float)
    t = np.empty_like(u_arr)
    mask = u_arr <= U_T1
    t[mask] = (u_arr[mask] - U_T0) / (U_T1 - U_T0)
    t[~mask] = 10.0 ** ((u_arr[~mask] - U_T1) / U_SLOPE)
    return t


# ---------------------------------------------------------------------------
# Colormap & recolor hooks
# ---------------------------------------------------------------------------
def _build_default_cmap() -> LinearSegmentedColormap:
    # Tuned to the exact Nature spectroscopy rainbow scale (-65 to +35 mO.D.)
    stops = [
        (0.00, "#0000FF"),  # -65
        (0.10, "#0030FF"),  # -55
        (0.20, "#00A2FF"),  # -45
        (0.30, "#00F2F0"),  # -35
        (0.40, "#00FF78"),  # -25
        (0.50, "#00FA00"),  # -15
        (0.58, "#5CFF00"),  # -7
        (0.65, "#C2FF00"),  # 0
        (0.72, "#E8FB00"),  # 7
        (0.79, "#FFEA00"),  # 14
        (0.86, "#FFB000"),  # 21
        (0.93, "#FF5800"),  # 28
        (1.00, "#FF0500"),  # 35
    ]
    return LinearSegmentedColormap.from_list("nature_ta", stops, N=512)


def _resolve_theme():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        bar_color = cmap(0.92)
        return cmap, bar_color
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = ["#264653", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51"]
        cmap = LinearSegmentedColormap.from_list("recolor_ta", pal[: min(len(pal), 7)], N=512)
        bar_color = pal[0]
        return cmap, bar_color
    return _build_default_cmap(), "#FF0000"


# ---------------------------------------------------------------------------
# Synthetic 2D transient absorption map
# ---------------------------------------------------------------------------
def _synthesize_ta_map(lam: np.ndarray, t: np.ndarray, u: np.ndarray) -> np.ndarray:
    rng = np.random.default_rng(20250970)
    LL, UU = np.meshgrid(lam, u)
    _, TT = np.meshgrid(lam, t)

    # Smooth positive baseline (+1.5 mO.D. -> crisp yellow-green chartreuse)
    Z = np.full_like(LL, 1.5)

    # Onset envelope around t ~ 0.15 - 0.5 ps (instrument response)
    onset = 0.5 * (1.0 + np.tanh((TT - 0.25) / 0.14))
    log_t = np.log10(np.maximum(TT, 0.25))

    # 1. Strong negative bleach / stimulated emission trough near 643-648 nm
    # Positioned so the red scatter mask at 640 nm lies slightly left of the deep-blue core
    bleach_center = 644.2 + 1.5 * np.clip(log_t + 0.3, 0.0, 3.6)
    bleach_width_l = 12.2 - 0.8 * np.clip(log_t, 0.0, 3.4)
    bleach_width_r = 9.2 + 0.9 * np.clip(log_t, 0.0, 3.4)
    dlam_b = LL - bleach_center
    sigma_b = np.where(dlam_b < 0.0, bleach_width_l, bleach_width_r)

    # Super-Gaussian core for flat saturated deep blue extending smoothly up to ~1000 ps
    bleach_spec = np.exp(-0.5 * (np.abs(dlam_b) / sigma_b) ** 2.45)
    # Soft left-side shoulder blending into green around 612-630 nm
    bleach_shoulder = 0.24 * np.exp(-0.5 * ((LL - 624.0) / 14.0) ** 2)

    # Multi-exponential decay matched to deep-blue (1-200 ps) -> cyan (500-1000 ps) -> cyan-green (top)
    bleach_decay = (
        0.30 * np.exp(-np.maximum(TT, 0.0) / 28.0)
        + 0.32 * np.exp(-np.maximum(TT, 0.0) / 380.0)
        + 0.38 * np.exp(-np.maximum(TT, 0.0) / 3500.0)
    )
    # Gentle horizontal band near 300-450 ps and slight dip near 25 ps
    bleach_mod = (
        1.0
        + 0.075 * np.exp(-0.5 * ((UU - 0.74) / 0.030) ** 2)
        - 0.04 * np.exp(-0.5 * ((UU - 0.45) / 0.045) ** 2)
    )
    Z -= 76.0 * onset * bleach_decay * bleach_mod * (bleach_spec + bleach_shoulder)

    # Broad shallow negative wing between 600 and 630 nm
    wing_env = 0.5 * (1.0 + np.tanh((TT - 0.50) / 0.25)) * np.exp(-np.maximum(TT, 0.0) / 2200.0)
    Z -= 7.0 * wing_env * np.exp(-0.5 * ((LL - 614.0) / 15.0) ** 2)

    # 2. Broad, soft diagonal warm-yellow excited-state absorption band on left (515 - 605 nm)
    esa_center = 579.0 - 5.5 * np.clip(log_t, 0.0, 2.8)
    esa_spec = np.exp(-0.5 * ((LL - esa_center) / 38.0) ** 2)
    esa_env = (
        onset
        * (0.60 + 0.40 * np.exp(-np.maximum(TT, 0.0) / 120.0))
        * (0.68 * np.exp(-np.maximum(TT, 0.0) / 550.0) + 0.32 * np.exp(-np.maximum(TT, 0.0) / 4000.0))
    )
    # Smooth warm yellow glow across 555-595 nm, 2-40 ps (no sharp vertical edge)
    esa_broad = (
        5.8
        * np.exp(-0.5 * ((LL - 578.0) / 27.0) ** 2)
        * np.exp(-0.5 * ((UU - 0.30) / 0.19) ** 2)
    )
    Z += 7.0 * esa_env * esa_spec + esa_broad

    # 3. Sharp positive transient peak on the right near t ~ 0.35-0.55 ps, 662-685 nm
    hot_spot = (
        25.0
        * np.exp(-0.5 * ((LL - 667.0) / 10.0) ** 2)
        * np.exp(-0.5 * ((TT - 0.36) / 0.19) ** 2)
    )
    hot_tail = (
        8.5
        * np.exp(-0.5 * ((LL - 680.0) / 15.0) ** 2)
        * np.exp(-0.5 * ((TT - 0.40) / 0.22) ** 2)
    )
    Z += hot_spot + hot_tail

    # 4. Very early baseline band (t <= 0.12 ps): slightly greener horizontal stripe
    early_mask = 0.5 * (1.0 - np.tanh((TT - 0.10) / 0.16))
    Z -= 2.4 * early_mask * (0.65 + 0.35 * np.cos((LL - 640.0) * np.pi / 120.0))

    # 5. Subtle experimental striations & fine detector noise
    row_ripple = (
        0.45 * np.sin(2.0 * np.pi * u * 7.0 + 0.4)
        + 0.28 * np.sin(2.0 * np.pi * u * 19.0 + 1.7)
        + rng.normal(0.0, 0.30, size=u.shape)
    )
    col_ripple = (
        0.38 * np.sin(2.0 * np.pi * (lam - 500.0) / 31.0)
        + 0.22 * np.cos(2.0 * np.pi * (lam - 500.0) / 14.0)
        + rng.normal(0.0, 0.28, size=lam.shape)
    )
    Z += row_ripple[:, None] + col_ripple[None, :]

    # Fine broadband spectrometer noise (isotropic / lightly smoothed)
    fine_noise = rng.normal(0.0, 0.80, size=Z.shape)
    kernel = np.array([0.22, 0.56, 0.22])
    smooth_noise = np.apply_along_axis(lambda r: np.convolve(r, kernel, mode="same"), 1, fine_noise)
    Z += smooth_noise

    return np.clip(Z, -65.0, 35.0)


def build_figure() -> plt.Figure:
    cmap, bar_color = _resolve_theme()

    # Exact aspect ratio of source image: 797 x 638 (AR = 1.2492)
    fig = plt.figure(figsize=(6.642, 5.317), dpi=240, facecolor="#FFFFFF")

    # Lock bounding box to exact canvas AR when saved with bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.0)
    fig.text(0.998, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.0)

    # Panel label 'd'
    fig.text(0.052, 0.912, "d", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")

    # Main axes and colorbar positions tuned 1:1 to source layout
    ax = fig.add_axes([0.228, 0.192, 0.546, 0.662])
    cax = fig.add_axes([0.788, 0.192, 0.044, 0.662])

    # Build grid
    n_lam = 420
    n_u = 420
    lam = np.linspace(500.0, 750.0, n_lam)
    u = np.linspace(0.0, 1.0, n_u)
    t = u_to_time(u)

    Z = _synthesize_ta_map(lam, t, u)
    norm = Normalize(vmin=-65.0, vmax=35.0)

    ax.imshow(
        Z,
        origin="lower",
        extent=[500.0, 750.0, 0.0, 1.0],
        aspect="auto",
        cmap=cmap,
        norm=norm,
        interpolation="bilinear",
        zorder=1,
    )

    # Solid vertical excitation-scatter mask bar centered near 640 nm, spanning ~0.45 ps to 1000 ps
    u_bar_bot = float(time_to_u(0.45))
    u_bar_top = float(time_to_u(1000.0))
    bar_width = 3.2
    rect = Rectangle(
        (640.0 - bar_width / 2.0, u_bar_bot),
        bar_width,
        u_bar_top - u_bar_bot,
        facecolor=bar_color,
        edgecolor="none",
        zorder=3,
    )
    ax.add_patch(rect)

    # Axis limits & labels
    ax.set_xlim(500.0, 750.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xlabel("波长 (nm)", fontsize=14.5, labelpad=7, color="#000000")
    ax.set_ylabel("延迟时间 (ps)", fontsize=14.5, labelpad=9, color="#000000")

    # X ticks (major every 50, minor every 25)
    ax.set_xticks([500, 550, 600, 650, 700, 750])
    ax.set_xticks([525, 575, 625, 675, 725], minor=True)
    ax.set_xticklabels(["500", "550", "600", "650", "700", "750"], fontsize=12.5, color="#000000")

    # Y ticks (major: 0, 1, 10, 100, 1,000; minor: -0.5, 0.5, 5, 50, 500)
    y_major_vals = [0.0, 1.0, 10.0, 100.0, 1000.0]
    y_major_labels = ["0", "1", "10", "100", "1,000"]
    y_minor_vals = [-0.45, 0.5, 5.0, 50.0, 500.0]

    ax.set_yticks(time_to_u(y_major_vals))
    ax.set_yticklabels(y_major_labels, fontsize=12.5, color="#000000")
    ax.set_yticks(time_to_u(y_minor_vals), minor=True)

    # Tick styling & heavy clean spines
    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.45, color="#000000", pad=5)
    ax.tick_params(axis="both", which="minor", direction="out", length=3.2, width=1.25, color="#000000")
    ax.tick_params(axis="x", which="both", top=False)
    ax.tick_params(axis="y", which="both", right=False)

    for spine in ax.spines.values():
        spine.set_linewidth(1.5)
        spine.set_color("#000000")

    # Diagonal axis-break slash crossing the left spine cleanly between t = 0 and t = 1 ps
    slash_y = 0.082
    ax.plot(
        [-0.019, 0.019],
        [slash_y - 0.013, slash_y + 0.013],
        transform=ax.transAxes,
        color="#000000",
        linewidth=1.85,
        solid_capstyle="butt",
        clip_on=False,
        zorder=10,
    )

    # Colorbar
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb_ticks = [-65.0, -55.0, -45.0, -35.0, -25.0, -15.0, -5.0, 5.0, 15.0, 25.0, 35.0]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([f"{v:.1f}" for v in cb_ticks])
    cb.ax.tick_params(axis="y", which="major", direction="out", length=5.0, width=1.4, labelsize=12.0, color="#000000", pad=4)
    cb.outline.set_linewidth(1.45)
    cb.outline.set_edgecolor("#000000")

    # Colorbar title placed cleanly above the colorbar (matching source)
    fig.text(
        0.862,
        0.888,
        r"$\Delta A$ (mO.D.)",
        fontsize=13.5,
        color="#000000",
        ha="center",
        va="center",
    )

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
