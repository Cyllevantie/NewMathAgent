import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
import numpy as np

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


def _resolve_colors(n_curves: int):
    """Return (curve_colors, slab_top, slab_left, slab_front) respecting theme env hooks."""
    default_curves = [
        "#0000EA",  # 0.39 K
        "#2525FE",
        "#4E4EFE",
        "#7676FE",
        "#A2A2FE",
        "#F4B6B6",
        "#FF7D7D",
        "#FF4A4A",
        "#FF1F1F",
        "#FF0000",  # 2.05 K
    ]
    default_slab = ("#CE9E00", "#ECC41E", "#F0CA28")

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        curve_colors = [cmap(v) for v in np.linspace(0.06, 0.94, n_curves)]
        if env_pal or env_custom:
            pal = get_palette("auto")
            c_slab = pal[min(1, len(pal) - 1)]
        else:
            c_slab = cmap(0.75)
        slab_rgb = np.array(matplotlib.colors.to_rgb(c_slab))
        slab_top = tuple(np.clip(slab_rgb * 0.92, 0.0, 1.0))
        slab_left = tuple(np.clip(slab_rgb * 1.06, 0.0, 1.0))
        slab_front = tuple(np.clip(slab_rgb * 1.14, 0.0, 1.0))
        return curve_colors, slab_top, slab_left, slab_front

    if env_pal or env_custom:
        pal = get_palette("auto")
        cmap = LinearSegmentedColormap.from_list("nma_custom_mr", pal, N=256)
        curve_colors = [cmap(v) for v in np.linspace(0.04, 0.96, n_curves)]
        c_slab = pal[min(2, len(pal) - 1)]
        slab_rgb = np.array(matplotlib.colors.to_rgb(c_slab))
        slab_top = tuple(np.clip(slab_rgb * 0.92, 0.0, 1.0))
        slab_left = tuple(np.clip(slab_rgb * 1.06, 0.0, 1.0))
        slab_front = tuple(np.clip(slab_rgb * 1.14, 0.0, 1.0))
        return curve_colors, slab_top, slab_left, slab_front

    return default_curves, *default_slab


def _make_mr_curve(
    b_abs: np.ndarray,
    r_plat: float,
    b_mid: float,
    width: float,
    asym_top: float,
    r_zero_floor: float,
    kink_b: float,
    kink_amp: float,
    kink_w: float,
    shoulder_b: float,
    shoulder_amp: float,
    rng: np.random.Generator,
    b_sign: np.ndarray,
) -> np.ndarray:
    """Synthesize a realistic magnetoresistance curve with subtle shoulder/kink structure."""
    # Asymmetric smoothed transition (sharper near bottom, slightly gentler toward normal plateau)
    u = (b_abs - b_mid) / width
    # Combine two logistic slopes for authentic rounded shoulder & steep rise
    s_base = 1.0 / (1.0 + np.exp(-u))
    s_sharp = 1.0 / (1.0 + np.exp(-1.55 * (b_abs - (b_mid - 0.18 * width)) / width))
    # Smooth blend: sharper at bottom, softer into plateau
    frac = 0.62 * s_base + 0.38 * (s_sharp ** asym_top)

    r = r_plat * frac

    # Optional subtle finite zero-field floor for high-T curves (smooth V-dip around B=0)
    if r_zero_floor > 0.0:
        # Smooth V-shaped minimum around B=0 matching experimental curves
        v_dip = r_zero_floor + (r_plat - r_zero_floor) * (1.0 - np.exp(-((b_abs / (width * 1.38)) ** 1.55)))
        # Ensure sharp central V trough right near B=0
        sharp_v = r_zero_floor + 11.0 * np.tanh(b_abs / 0.038)
        v_blend = np.maximum(v_dip, np.minimum(sharp_v, r_plat))
        r = np.maximum(r, v_blend)
        # Re-soften plateau approach
        r = r_plat * (1.0 - np.exp(-np.maximum(r, 0.0) / (r_plat * 0.65))) / (1.0 - np.exp(-1.0 / 0.65))
        # Clamp strictly to realistic V minimum
        low_mask = b_abs < width * 2.5
        if np.any(low_mask):
            target_min = r_zero_floor + (r_plat - r_zero_floor) * (
                1.0 / (1.0 + np.exp(-(b_abs - b_mid) / (width * 0.85)))
                - 1.0 / (1.0 + np.exp(b_mid / (width * 0.85)))
            ) / (1.0 - 1.0 / (1.0 + np.exp(b_mid / (width * 0.85))))
            r = np.where(low_mask, np.clip(target_min, r_zero_floor, r_plat), r)

    # Low-resistance kink/hump (prominent on low-T curves around R ~ 5-7 Ohm)
    if kink_amp > 0.0:
        bump = kink_amp * np.exp(-0.5 * ((b_abs - kink_b) / kink_w) ** 2)
        dip = -0.45 * kink_amp * np.exp(-0.5 * ((b_abs - (kink_b + 1.55 * kink_w)) / (0.85 * kink_w)) ** 2)
        r = r + bump + dip

    # Subtle mid-transition ripple (around R ~ 25-35 Ohm)
    if shoulder_amp != 0.0:
        r = r + shoulder_amp * np.exp(-0.5 * ((b_abs - shoulder_b) / 0.035) ** 2)

    # Slight normal-state slope (gentle negative slope above plateau)
    r = r + 0.35 * (b_abs - 0.6) * (r / r_plat)

    # Clip strictly to [0, r_plat + 0.5] before adding tiny experimental measurement noise
    r = np.clip(r, 0.0, r_plat + 0.4)

    # Realistic slight positive/negative field noise
    noise = rng.normal(0.0, 0.14, size=b_abs.shape)
    # Suppress noise right at the superconducting zero-resistance flat floor
    noise = noise * np.clip(r / 1.5, 0.0, 1.0)
    # Tiny slow drift wobble
    wobble = 0.22 * np.sin(19.0 * b_sign * b_abs + rng.uniform(0, 2 * np.pi)) * np.exp(-((b_abs - b_mid) / 0.35) ** 2) * np.clip(r / 4.0, 0.0, 1.0)

    r_out = np.clip(r + noise + wobble, 0.0, 70.5)
    return r_out


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260417)
    n_curves = 10
    curve_colors, slab_top, slab_left, slab_front = _resolve_colors(n_curves)

    # Reference dimensions: 754 x 588 (ar = 1.2823)
    fig = plt.figure(figsize=(5.60, 4.37), facecolor="#FFFFFF")
    ax = fig.add_axes([0.215, 0.185, 0.745, 0.735])
    ax.set_facecolor("#FFFFFF")

    # Curve parameters: (b_max, b_mid, width, asym_top, r_zero_floor, kink_b, kink_amp, kink_w, shoulder_b, shoulder_amp)
    # Ordered from lowest T (0.39 K, outermost dark blue) to highest T (2.05 K, innermost pure red)
    specs = [
        # 0: 0.39 K dark blue (outermost)
        (1.40, 0.665, 0.128, 1.15, 0.0, 0.345, 2.0, 0.048, 0.59, -1.0),
        # 1: royal blue
        (1.40, 0.605, 0.122, 1.12, 0.0, 0.310, 1.5, 0.045, 0.54, -0.8),
        # 2: medium blue
        (1.40, 0.545, 0.115, 1.10, 0.0, 0.275, 1.0, 0.042, 0.49, -0.7),
        # 3: periwinkle blue
        (1.40, 0.480, 0.108, 1.08, 0.0, 0.235, 0.7, 0.040, 0.43, -0.6),
        # 4: pale lavender blue
        (1.40, 0.415, 0.102, 1.05, 0.0, 0.195, 0.4, 0.038, 0.38, -0.5),
        # 5: pale pink (extends all the way to ±1.40, sitting cleanly on top at plateau ends)
        (1.40, 0.340, 0.095, 1.02, 0.0, 0.150, 0.25, 0.034, 0.31, -0.7),
        # 6: salmon/coral
        (0.98, 0.260, 0.086, 1.00, 0.0, 0.105, 0.15, 0.030, 0.24, -0.9),
        # 7: medium red
        (0.82, 0.185, 0.078, 1.00, 0.5, 0.000, 0.0, 0.025, 0.16, -1.0),
        # 8: bright red (V minimum at ~16.5 Ohm)
        (0.68, 0.115, 0.068, 1.00, 16.5, 0.000, 0.0, 0.025, 0.10, -0.8),
        # 9: 2.05 K pure red (V minimum at ~33.4 Ohm, sweep ends at ±0.50)
        (0.50, 0.056, 0.046, 1.00, 33.4, 0.000, 0.0, 0.025, 0.05, -0.6),
    ]

    r_plat = 69.2

    for i, sp in enumerate(specs):
        b_max, b_mid, width, asym_top, r_zero_floor, kink_b, kink_amp, kink_w, shoulder_b, shoulder_amp = sp
        n_pts = int(700 * (b_max / 1.40)) + 120
        b = np.linspace(-b_max, b_max, n_pts)
        b_abs = np.abs(b)
        b_sign = np.where(b >= 0, 1.0, -1.0)

        if i == 9:
            # 2.05 K curve: crisp V-trough at 33.4 Ohm rising cleanly to flat 69.2 Ohm plateau
            r_v = 33.4 + (r_plat - 33.4) * (1.0 - np.exp(-((b_abs / 0.090) ** 1.38)))
            r_v = np.where(
                b_abs < 0.030,
                33.4 + (r_v - 33.4) * (b_abs / 0.030) ** 0.85,
                r_v,
            )
            noise = rng.normal(0.0, 0.13, size=b.shape)
            r = np.clip(r_v + noise, 33.0, 69.55)
        elif i == 8:
            # Second innermost bright red: V-trough at 16.5 Ohm rising smoothly to plateau
            r_v = 16.5 + (r_plat - 16.5) * (1.0 - np.exp(-((b_abs / 0.160) ** 1.42)))
            r_v = r_v - 1.1 * np.exp(-0.5 * ((b_abs - 0.125) / 0.028) ** 2)
            noise = rng.normal(0.0, 0.13, size=b.shape)
            r = np.clip(r_v + noise, 16.0, 69.45)
        elif i == 7:
            # Third innermost medium red: V-trough nearly reaching 0.5 Ohm
            r_v = 0.5 + (r_plat - 0.5) * (1.0 - np.exp(-((b_abs / 0.228) ** 1.46)))
            r_v = r_v - 1.3 * np.exp(-0.5 * ((b_abs - 0.145) / 0.028) ** 2)
            noise = rng.normal(0.0, 0.13, size=b.shape) * np.clip(r_v / 3.0, 0.2, 1.0)
            r = np.clip(r_v + noise, 0.2, 69.45)
        else:
            r = _make_mr_curve(
                b_abs=b_abs,
                r_plat=r_plat,
                b_mid=b_mid,
                width=width,
                asym_top=asym_top,
                r_zero_floor=r_zero_floor,
                kink_b=kink_b,
                kink_amp=kink_amp,
                kink_w=kink_w,
                shoulder_b=shoulder_b,
                shoulder_amp=shoulder_amp,
                rng=rng,
                b_sign=b_sign,
            )
            if i == 5:
                # Keep pale pink cleanly visible across the outer plateau ends
                r = np.where(b_abs > 0.50, np.clip(r + 0.35, 0.0, 69.65), r)

        # Layer pale pink above outer blues/corals at plateau ends, and 2.05 K pure red on top of all
        z_ord = 10 + i
        if i == 5:
            z_ord = 21
        elif i == 9:
            z_ord = 25
        ax.plot(
            b,
            r,
            color=curve_colors[i],
            linewidth=2.85,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=z_ord,
        )

    # Axes limits matching the reference image (slight gap below 0 so zero-R lines sit above spine)
    ax.set_xlim(-1.40, 1.40)
    ax.set_ylim(-2.2, 77.5)

    # Spines: left & bottom only
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Ticks: inward on bottom & left with exact major & minor spacing
    ax.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax.set_xticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=13)
    ax.set_xticks([-1.25, -0.75, -0.25, 0.25, 0.75, 1.25], minor=True)

    ax.set_yticks([0, 20, 40, 60])
    ax.set_yticklabels(["0", "20", "40", "60"], fontsize=13)
    ax.set_yticks([10, 30, 50, 70], minor=True)

    ax.tick_params(axis="both", which="major", direction="in", length=5.2, width=1.1, pad=6, top=False, right=False)
    ax.tick_params(axis="both", which="minor", direction="in", length=2.9, width=0.95, top=False, right=False)

    # Axis labels (Chinese localization for Resistance, standard physical symbol for B_perp)
    ax.set_ylabel("电阻 (Ω)", fontsize=14.5, labelpad=11, color="#000000")
    ax.set_xlabel(r"$B_{\perp}$ (T)", fontsize=14.5, labelpad=8, color="#000000")

    # Panel label 'd' in upper-left corner outside axes
    fig.text(0.068, 0.892, "d", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="center")

    # Temperature annotations and diagonal trend arrow
    ax.text(0.03, 72.2, "2.05 K", fontsize=13.0, color="#000000", ha="center", va="center", zorder=30)
    ax.text(0.86, 23.0, "0.39 K", fontsize=13.0, color="#000000", ha="center", va="center", zorder=30)

    ax.annotate(
        "",
        xy=(-0.08, 66.8),
        xytext=(0.76, 27.6),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.26",
            color="#000000",
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=29,
    )

    # Lower-left 3D sample slab schematic inset with vertical B_perp arrow
    ax_in = fig.add_axes([0.222, 0.228, 0.258, 0.246], facecolor="none")
    ax_in.set_xlim(0.0, 1.0)
    ax_in.set_ylim(0.0, 1.0)
    ax_in.axis("off")

    # Oblique thin rectangular slab coordinates
    p_tl = (0.03, 0.45)  # top-left of upper face
    p_tr = (0.64, 0.45)  # top-right of upper face
    p_br = (0.93, 0.14)  # front-right of upper face
    p_bl = (0.32, 0.14)  # front-left of upper face
    h = 0.048            # slab thickness

    top_face = Polygon([p_tl, p_tr, p_br, p_bl], closed=True, facecolor=slab_top, edgecolor="none", zorder=2)
    left_face = Polygon(
        [p_tl, p_bl, (p_bl[0], p_bl[1] - h), (p_tl[0], p_tl[1] - h)],
        closed=True,
        facecolor=slab_left,
        edgecolor="none",
        zorder=2,
    )
    front_face = Polygon(
        [p_bl, p_br, (p_br[0], p_br[1] - h), (p_bl[0], p_bl[1] - h)],
        closed=True,
        facecolor=slab_front,
        edgecolor="none",
        zorder=2,
    )
    ax_in.add_patch(top_face)
    ax_in.add_patch(left_face)
    ax_in.add_patch(front_face)

    # Vertical B_perp arrow emerging from center of slab top face
    ax_in.annotate(
        "",
        xy=(0.45, 0.90),
        xytext=(0.45, 0.29),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.50,head_width=0.25",
            color="#000000",
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=4,
    )
    ax_in.text(0.51, 0.72, r"$B_{\perp}$", fontsize=13.5, color="#000000", ha="left", va="center", zorder=4)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
