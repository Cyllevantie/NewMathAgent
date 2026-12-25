from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
import numpy as np

# ---------------------------------------------------------------------------
# NewMathAgent color helper compatibility
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_palette = None  # type: ignore[assignment]
    get_colormap = None  # type: ignore[assignment]

# Typography matching journal style + crisp Chinese rendering
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Exact colors sampled from the reference Nat Nanotechnol plate (copper heat + accents)
_DEFAULT_CMAP_STOPS = [
    (0.00, "#030201"),
    (0.10, "#20140D"),
    (0.22, "#3F2819"),
    (0.35, "#5F3C26"),
    (0.47, "#7E5033"),
    (0.58, "#9E6440"),
    (0.70, "#BD784C"),
    (0.80, "#DD8C59"),
    (0.89, "#FC9F65"),
    (0.95, "#FFB372"),
    (1.00, "#FFC57D"),
]

_DEFAULT_BADGE_HEX = "#DA686E"
_DEFAULT_LEFT_ORB_HEX = "#642B7E"
_DEFAULT_RIGHT_ORB_HEX = "#E7B160"
_DEFAULT_ARROW_MID_HEX = "#F9AC7C"


def _resolve_colors():
    """Return (cmap, badge_color, left_orb, right_orb, arrow_colors) honoring env overrides."""
    cmap_env = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    if cmap_env:
        if get_colormap is not None:
            try:
                cmap = get_colormap()
            except Exception:
                cmap = plt.get_cmap(cmap_env)
        else:
            cmap = plt.get_cmap(cmap_env)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "nma_ref_copper",
            _DEFAULT_CMAP_STOPS,
            N=256,
        )

    pal_env = str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    if (pal_env or custom_env) and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            badge_col = pal[0]
            left_orb = pal[2]
            right_orb = pal[1]
            arrow_mid = pal[3]
            return cmap, badge_col, left_orb, right_orb, (left_orb, arrow_mid, right_orb)

    return (
        cmap,
        _DEFAULT_BADGE_HEX,
        _DEFAULT_LEFT_ORB_HEX,
        _DEFAULT_RIGHT_ORB_HEX,
        (_DEFAULT_LEFT_ORB_HEX, "#B8497E", _DEFAULT_ARROW_MID_HEX, "#FFD9A6"),
    )


def _norm_y(eps: float, eps_lim: tuple[float, float], y_span: tuple[float, float]) -> float:
    """Linearly map a band's physical detuning coordinate into the unified axes y in [0, 1]."""
    e0, e1 = eps_lim
    y0, y1 = y_span
    return y0 + (eps - e0) / (e1 - e0) * (y1 - y0)


# ---------------------------------------------------------------------------
# Synthetic coupled-resonator anti-crossing heatmaps (1:1 visual fidelity)
# ---------------------------------------------------------------------------
def _make_band1(rng: np.random.Generator) -> tuple[np.ndarray, list[float]]:
    """Bottom band (modes 2 -> 3): wide S-shaped avoided crossing + horizontal bridge."""
    f0, f1 = 11.709, 11.871
    e0, e1 = -0.587, 0.617
    nf, ne = 156, 48
    f = np.linspace(f0, f1, nf)[None, :]
    e = np.linspace(e0, e1, ne)[:, None]

    # Coupled-mode resonance frequency: gently tilted S-curve with sharper upturns
    f_mid = 11.790
    df = 0.119
    delta = 0.062
    f_res = f_mid + 0.5 * df * (e / np.sqrt(e**2 + delta**2)) + 0.011 * e
    f_res -= 0.0035 * np.exp(-((e + 0.24) / 0.17) ** 2)

    # Steepness weights: narrow on vertical legs, broadened and organic along tilted bridge
    sig_f = 0.0023 + 0.0165 * np.exp(-((e - 0.01) / 0.072) ** 2)

    # Main bright resonance ridge (slightly softer along middle so bridge feels natural)
    main_amp = 0.30 + 0.14 * np.exp(-((np.abs(e) - 0.36) / 0.22) ** 2)
    main_ridge = main_amp / (1.0 + ((f - f_res) / sig_f) ** 2)

    # Gently tilted, fuzzy broadened bridge around zero detuning (matches reference slope)
    e_bridge = 0.025 + 0.65 * (f - 11.790)
    bridge_env = np.exp(-((e - e_bridge) / 0.060) ** 2)
    bridge_f = np.exp(-((f - 11.780) / 0.048) ** 2)
    bridge = 0.22 * bridge_env * bridge_f

    # Faint noisy horizontal background streak near e = -0.03
    horiz_line = 0.065 * np.exp(-((e + 0.028) / 0.032) ** 2) * (
        0.35 + 0.65 * np.exp(-((f - 11.770) / 0.078) ** 2)
    )

    # Weak satellite arc branching above zero detuning toward upper right
    f_sat = 11.832 + 0.015 * np.tanh((e - 0.18) / 0.19)
    sat_mask = 1.0 / (1.0 + np.exp(-(e - 0.02) / 0.05))
    sat = 0.085 * sat_mask * np.exp(-((f - f_sat) / 0.0040) ** 2)

    # Subtle vertical shadow line near f = 11.734 for e < -0.15
    vert_l = 0.075 * (1.0 / (1.0 + np.exp((e + 0.12) / 0.08))) * np.exp(-((f - 11.733) / 0.0052) ** 2)

    # Granular experimental pixelation across the bridge and ridges
    noise = rng.normal(0.0, 0.017, size=(ne, nf))
    mult_noise = 1.0 + rng.normal(0.0, 0.22, size=(ne, nf))
    signal = (main_ridge + bridge + horiz_line + sat + vert_l) * np.clip(mult_noise, 0.32, 1.55)

    # Stepped frequency-sweep column variation
    col_jitter = 1.0 + rng.normal(0.0, 0.12, size=(1, nf))
    signal *= np.clip(col_jitter, 0.68, 1.32)

    Z = 0.165 + signal + np.maximum(noise, -0.01) * (0.20 + 1.8 * np.clip(signal, 0.0, 0.5))
    speckle = rng.random((ne, nf)) < 0.042
    Z += speckle * rng.uniform(0.012, 0.055, size=(ne, nf)) * np.exp(-((e / 0.42) ** 2))
    return np.clip(Z, 0.165, 0.635), [f0, f1, e0, e1]


def _make_band2(rng: np.random.Generator) -> tuple[np.ndarray, list[float]]:
    """Second band (modes 3 -> 4): S-curve with characteristic central intensity dip."""
    f0, f1 = 11.870, 11.972
    e0, e1 = -1.08, 1.23
    nf, ne = 104, 48
    f = np.linspace(f0, f1, nf)[None, :]
    e = np.linspace(e0, e1, ne)[:, None]

    f_mid = 11.922
    df = 0.072
    delta = 0.31
    f_res = f_mid + 0.5 * df * (e / np.sqrt(e**2 + delta**2)) + 0.002 * e

    sig_f = 0.00145 + 0.0022 * np.exp(-((e / 0.42) ** 2))
    # Stronger dark suppression gap in middle waist with broken dash-like speckles
    waist_dip = 1.0 - 0.89 * np.exp(-((e - 0.02) / 0.40) ** 2)
    dash = 0.52 + 0.48 * np.sin(22.0 * e + 0.4)
    waist_mod = np.where(np.abs(e) < 0.62, waist_dip * (0.55 + 0.45 * dash), 1.0)

    main_ridge = 0.41 * waist_mod / (1.0 + ((f - f_res) / sig_f) ** 2)

    # Extra crisp glow on top right and bottom left legs
    leg_boost = 0.13 * (
        np.exp(-((e - 0.88) / 0.40) ** 2) + np.exp(-((e + 0.80) / 0.36) ** 2)
    ) / (1.0 + ((f - f_res) / 0.00165) ** 2)

    # Very subtle sparse speckling near center crossing
    center_dust = 0.020 * np.exp(-((e / 0.15) ** 2)) * np.exp(-((f - 11.922) / 0.028) ** 2)

    mult = np.clip(1.0 + rng.normal(0.0, 0.22, size=(ne, nf)), 0.30, 1.50)
    signal = (main_ridge + leg_boost + center_dust) * mult
    noise = rng.normal(0.0, 0.010, size=(ne, nf))
    Z = 0.165 + signal + np.maximum(noise, 0.0) * (0.10 + 1.4 * np.clip(signal, 0.0, 0.5))
    return np.clip(Z, 0.165, 0.635), [f0, f1, e0, e1]


def _make_band3(rng: np.random.Generator) -> tuple[np.ndarray, list[float]]:
    """Third band (modes 4 -> 5): zoomed twin parallel anti-crossing ridges + glowing waist."""
    f0, f1 = 11.961, 11.992
    e0, e1 = -0.75, 1.00
    nf, ne = 46, 52
    f = np.linspace(f0, f1, nf)[None, :]
    e = np.linspace(e0, e1, ne)[:, None]

    # Crisp main S-curve (sharp twin-leg separation matching reference)
    f_main = 11.9765 + 0.0072 * (e / np.sqrt(e**2 + 0.19**2)) + 0.0010 * e
    sig_main = 0.00072 + 0.00125 * np.exp(-((e / 0.15) ** 2))
    main_ridge = 0.38 / (1.0 + ((f - f_main) / sig_main) ** 2)

    # Secondary crisp parallel line (left at bottom, right at top)
    f_sec_l = f_main - 0.0033
    f_sec_r = f_main + 0.0035
    sec_l = 0.25 * (1.0 / (1.0 + np.exp((e - 0.12) / 0.12))) / (1.0 + ((f - f_sec_l) / 0.00062) ** 2)
    sec_r = 0.26 * (1.0 / (1.0 + np.exp(-(e + 0.06) / 0.12))) / (1.0 + ((f - f_sec_r) / 0.00062) ** 2)

    # Compact glowing central crossing nexus + thin horizontal smudge at e = 0
    waist = 0.20 * np.exp(-((e - 0.0) / 0.11) ** 2) * np.exp(-((f - 11.9765) / 0.0036) ** 2)
    horiz_haze = 0.085 * np.exp(-((e + 0.005) / 0.065) ** 2) * np.exp(-((f - 11.9765) / 0.015) ** 2)

    # Subtle vertical scan striping matching stepped frequency sweep
    col_mod = np.clip(1.0 + rng.normal(0.0, 0.14, size=(1, nf)), 0.65, 1.35)
    mult = np.clip(1.0 + rng.normal(0.0, 0.18, size=(ne, nf)), 0.40, 1.45)
    signal = (main_ridge + sec_l + sec_r + waist + horiz_haze) * mult * col_mod
    noise = rng.normal(0.0, 0.012, size=(ne, nf))
    Z = 0.165 + signal + np.maximum(noise, 0.0) * (0.08 + 1.2 * np.clip(signal, 0.0, 0.5))
    return np.clip(Z, 0.165, 0.635), [f0, f1, e0, e1]


def _make_band4(rng: np.random.Generator) -> tuple[np.ndarray, list[float]]:
    """Top band (modes 5 -> 6): steep high-detuning vertical resonance bending near 0."""
    f0, f1 = 11.977, 12.006
    e0, e1 = -1.62, 5.00
    nf, ne = 44, 56
    f = np.linspace(f0, f1, nf)[None, :]
    e = np.linspace(e0, e1, ne)[:, None]

    # Sharp elbow near e = -0.3 rising steadily almost vertically to f ~ 12.002 at e = 5
    f_res = 11.9942 + 0.0048 * np.tanh((e + 0.15) / 1.05) + 0.00068 * np.maximum(e, 0.0)
    sig_f = 0.00088 + 0.00065 * np.exp(-((e + 0.25) / 0.80) ** 2)
    main_ridge = 0.43 / (1.0 + ((f - f_res) / sig_f) ** 2)

    knee = 0.13 * np.exp(-((e + 0.85) / 0.85) ** 2) * np.exp(-((f - (f_res - 0.0004)) / 0.0011) ** 2)
    top_fade = 1.0 - 0.22 * np.exp(-((e - 5.0) / 0.65) ** 2)
    mult = np.clip(1.0 + rng.normal(0.0, 0.16, size=(ne, nf)), 0.45, 1.42)
    signal = (main_ridge * top_fade + knee) * mult
    noise = rng.normal(0.0, 0.009, size=(ne, nf))
    Z = 0.165 + signal + np.maximum(noise, 0.0) * (0.08 + 1.1 * np.clip(signal, 0.0, 0.5))
    return np.clip(Z, 0.165, 0.635), [f0, f1, e0, e1]


# ---------------------------------------------------------------------------
# Inset double-well potential schematic (exact Nat Nanotechnol profile)
# ---------------------------------------------------------------------------
def _draw_double_well_schematic(ax, left_orb_hex: str, right_orb_hex: str, arrow_colors: tuple[str, ...]):
    """Draw the paired tilted double-well potential transfer diagram inside upper-left canvas."""
    # Analytic smooth asymmetric double-well using Gaussian dips below a flat rim level
    def asym_double_well(u: np.ndarray, left_deep: bool = True) -> np.ndarray:
        # Rim baseline = 1.0; outer slopes rise smoothly to 1.0 without shooting upward!
        d_left = 1.00 if left_deep else 0.58
        d_right = 0.58 if left_deep else 1.00
        # Two smooth Gaussian wells + modest central barrier dipping slightly below rim
        wells = (
            1.0
            - d_left * np.exp(-((u + 0.52) / 0.31) ** 2)
            - d_right * np.exp(-((u - 0.52) / 0.31) ** 2)
        )
        # Normalize gently so outer rims match the exact rounded plateau height (~1.0)
        return wells

    u = np.linspace(-1.05, 1.05, 280)
    y_bot = 0.668
    y_h = 0.160
    x_half = 0.0445

    # Left double-well (left well deeper)
    x_left_c = 11.7840
    xl = x_left_c + u * x_half
    yl = y_bot + y_h * asym_double_well(u, left_deep=True)
    ax.plot(xl, yl, color="#000000", lw=2.35, solid_capstyle="round", zorder=5)

    # Right double-well (mirror image: right well deeper)
    x_right_c = 11.8940
    xr = x_right_c + u * x_half
    yr = y_bot + y_h * asym_double_well(u, left_deep=False)
    ax.plot(xr, yr, color="#000000", lw=2.35, solid_capstyle="round", zorder=5)

    # Place the two mode orbs neatly inside their respective deeper wells
    orb_lx = x_left_c - 0.52 * x_half
    orb_ly = y_bot + y_h * 0.42
    orb_rx = x_right_c + 0.52 * x_half
    orb_ry = y_bot + y_h * 0.42

    # Tilted vector arrows passing cleanly through each orb
    for ox, oy, col in ((orb_lx, orb_ly, left_orb_hex), (orb_rx, orb_ry, right_orb_hex)):
        dx, dy = 0.0085, 0.042
        ax.annotate(
            "",
            xy=(ox + dx, oy + dy),
            xytext=(ox - dx * 0.72, oy - dy * 0.72),
            arrowprops=dict(
                arrowstyle="-|>",
                color="#000000",
                lw=1.75,
                mutation_scale=9.5,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=7,
        )
        ax.scatter(
            [ox],
            [oy],
            s=115,
            facecolor=col,
            edgecolor="#000000",
            linewidth=1.15,
            zorder=8,
        )

    # Smooth horizontal gradient arrow cleanly centered in the gap between the two double-wells
    ax_x0, ax_x1 = 11.8295, 11.8490
    ay = y_bot + y_h * 0.47
    shaft_h = 0.0095
    head_len = 0.0062
    head_half = 0.0175
    body_x1 = ax_x1 - head_len

    grad_cmap = LinearSegmentedColormap.from_list("nma_arrow_grad", list(arrow_colors), N=256)
    grad_img = np.linspace(0.0, 1.0, 200)[None, :]
    verts = [
        (ax_x0, ay - shaft_h / 2),
        (body_x1, ay - shaft_h / 2),
        (body_x1, ay - head_half),
        (ax_x1, ay),
        (body_x1, ay + head_half),
        (body_x1, ay + shaft_h / 2),
        (ax_x0, ay + shaft_h / 2),
        (ax_x0, ay - shaft_h / 2),
    ]
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    arrow_patch = patches.PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="none", zorder=6)
    ax.add_patch(arrow_patch)
    im = ax.imshow(
        grad_img,
        extent=[ax_x0, ax_x1, ay - head_half, ay + head_half],
        aspect="auto",
        cmap=grad_cmap,
        origin="lower",
        zorder=6,
    )
    im.set_clip_path(arrow_patch)


def _draw_break_slashes(ax, y_breaks: list[tuple[float, float]]):
    """Draw clean Nat Nanotechnol double parallel '/' spine breaks on left and right spines."""
    # Coordinates in axes fraction (transAxes)
    dx_half = 0.0135
    dy_tilt = 0.0120
    for yb0, yb1 in y_breaks:
        ymid = 0.5 * (yb0 + yb1)
        for sx in (0.0, 1.0):
            # Erase vertical spine line inside the gap
            mask = patches.Rectangle(
                (sx - 0.008, yb0),
                0.016,
                yb1 - yb0,
                transform=ax.transAxes,
                facecolor="#FFFFFF",
                edgecolor="none",
                clip_on=False,
                zorder=9,
            )
            ax.add_patch(mask)
            # Two crisp parallel diagonal slashes terminating both spine ends
            for yy in (yb0, yb1):
                ax.plot(
                    [sx - dx_half, sx + dx_half],
                    [yy - dy_tilt, yy + dy_tilt],
                    transform=ax.transAxes,
                    color="#111111",
                    lw=0.95,
                    solid_capstyle="butt",
                    clip_on=False,
                    zorder=10,
                )


def _draw_badge(ax, x_freq: float, y_frac: float, label: str, facecolor: str):
    """Draw numbered circular badge matching original borderless coral-pink markers (2..6)."""
    ax.scatter(
        [x_freq],
        [y_frac],
        s=205,
        facecolor=facecolor,
        edgecolor="none",
        zorder=11,
    )
    ax.text(
        x_freq,
        y_frac - 0.001,
        label,
        ha="center",
        va="center",
        fontsize=10.5,
        fontweight="normal",
        color="#0A0A0A",
        zorder=12,
    )


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00147.png")
    rng = np.random.default_rng(20260417)
    cmap, badge_col, left_orb, right_orb, arrow_cols = _resolve_colors()

    # Exact figure dimensions matching reference 799 x 694 (ar = 1.1513)
    fig = plt.figure(figsize=(7.99, 6.94), dpi=240, facecolor="#FFFFFF")

    # Outer main frame geometry measured directly from source plate
    left = 0.1758
    bottom = 0.1765
    width = 0.5776
    height = 0.7320
    ax = fig.add_axes([left, bottom, width, height])
    ax.set_facecolor("#FFFFFF")

    f_min, f_max = 11.709, 12.006
    ax.set_xlim(f_min, f_max)
    ax.set_ylim(0.0, 1.0)

    # Exact normalized vertical spans of the 4 broken-y bands (bottom to top)
    # Measured from row span [63..571] (total 508 px):
    #   band1: 453..571 -> [0.000, 0.232]
    #   gap12: 443..450 -> [0.232, 0.252]
    #   band2: 323..440 -> [0.252, 0.488]
    #   gap23: 313..321 -> [0.488, 0.514]
    #   band3: 190..310 -> [0.514, 0.750]
    #   gap34: 184..191 -> [0.750, 0.764]
    #   band4:  63..184 -> [0.764, 1.000]
    bands_y = [
        (0.000, 0.234),  # band 1
        (0.256, 0.490),  # band 2
        (0.514, 0.748),  # band 3
        (0.768, 1.000),  # band 4
    ]
    y_breaks = [
        (0.234, 0.256),
        (0.490, 0.514),
        (0.748, 0.768),
    ]

    # Render each heatmap band with crisp nearest-neighbor experimental pixels
    Z1, ext1 = _make_band1(rng)
    Z2, ext2 = _make_band2(rng)
    Z3, ext3 = _make_band3(rng)
    Z4, ext4 = _make_band4(rng)

    vmin, vmax = 0.165, 0.635
    last_im = None
    for (Z, ext), (yb0, yb1) in zip(((Z1, ext1), (Z2, ext2), (Z3, ext3), (Z4, ext4)), bands_y):
        last_im = ax.imshow(
            Z,
            extent=[ext[0], ext[1], yb0, yb1],
            aspect="auto",
            origin="lower",
            cmap=cmap,
            vmin=vmin,
            vmax=vmax,
            interpolation="nearest",
            zorder=2,
        )

    # Numbered circular badges (2..6) at exact measured coordinates
    # Band 1: 2 (bottom-left), 3 (top-right)
    _draw_badge(ax, 11.7405, _norm_y(-0.425, (ext1[2], ext1[3]), bands_y[0]), "2", badge_col)
    _draw_badge(ax, 11.8380, _norm_y(0.460, (ext1[2], ext1[3]), bands_y[0]), "3", badge_col)
    # Band 2: 3 (bottom-left), 4 (top-right)
    _draw_badge(ax, 11.9035, _norm_y(-0.880, (ext2[2], ext2[3]), bands_y[1]), "3", badge_col)
    _draw_badge(ax, 11.9355, _norm_y(0.955, (ext2[2], ext2[3]), bands_y[1]), "4", badge_col)
    # Band 3: 4 (bottom-right), 5 (top-left)
    _draw_badge(ax, 11.9822, _norm_y(-0.525, (ext3[2], ext3[3]), bands_y[2]), "4", badge_col)
    _draw_badge(ax, 11.9722, _norm_y(0.760, (ext3[2], ext3[3]), bands_y[2]), "5", badge_col)
    # Band 4: 5 (bottom-left), 6 (top-right)
    _draw_badge(ax, 11.9782, _norm_y(-0.760, (ext4[2], ext4[3]), bands_y[3]), "5", badge_col)
    _draw_badge(ax, 11.9922, _norm_y(3.620, (ext4[2], ext4[3]), bands_y[3]), "6", badge_col)

    # Inset double-well potential schematic
    _draw_double_well_schematic(ax, left_orb, right_orb, arrow_cols)

    # Clean axes spines + exact break marks
    for spine in ax.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#1A1A1A")
    _draw_break_slashes(ax, y_breaks)

    # X-axis ticks and Chinese label
    xticks = [11.75, 11.80, 11.85, 11.90, 11.95, 12.00]
    ax.set_xticks(xticks)
    ax.set_xticklabels([f"{t:.2f}" for t in xticks], fontsize=13.5, color="#111111")
    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=0.9, pad=6.5, color="#1A1A1A")
    ax.set_xlabel("驱动频率 (GHz)", fontsize=15.0, color="#111111", labelpad=11.0)

    # Broken Y-axis ticks mapped precisely into unified [0, 1]
    y_tick_pos = [
        _norm_y(-0.5, (ext1[2], ext1[3]), bands_y[0]),
        _norm_y(0.0, (ext1[2], ext1[3]), bands_y[0]),
        _norm_y(0.5, (ext1[2], ext1[3]), bands_y[0]),
        _norm_y(-1.0, (ext2[2], ext2[3]), bands_y[1]),
        _norm_y(0.0, (ext2[2], ext2[3]), bands_y[1]),
        _norm_y(1.0, (ext2[2], ext2[3]), bands_y[1]),
        _norm_y(-0.5, (ext3[2], ext3[3]), bands_y[2]),
        _norm_y(0.0, (ext3[2], ext3[3]), bands_y[2]),
        _norm_y(0.5, (ext3[2], ext3[3]), bands_y[2]),
        _norm_y(0.0, (ext4[2], ext4[3]), bands_y[3]),
        _norm_y(5.0, (ext4[2], ext4[3]), bands_y[3]),
    ]
    y_tick_lbl = ["-0.5", "0", "0.5", "-1", "0", "1", "-0.5", "0", "0.5", "0", "5"]
    ax.set_yticks(y_tick_pos)
    ax.set_yticklabels(y_tick_lbl, fontsize=13.2, color="#111111")
    ax.tick_params(axis="y", which="major", direction="out", length=6.0, width=0.9, pad=5.5, color="#1A1A1A")
    ax.set_ylabel("失谐量 (meV)", fontsize=15.0, color="#111111", labelpad=10.5)

    # Vertical colorbar spanning the exact height of the outer frame
    cb_left = 0.8098
    cb_width = 0.0225
    cax = fig.add_axes([cb_left, bottom, cb_width, height])
    cbar = fig.colorbar(last_im, cax=cax, orientation="vertical")
    cbar.outline.set_linewidth(0.95)
    cbar.outline.set_edgecolor("#1A1A1A")
    cticks = [0.2, 0.3, 0.4, 0.5, 0.6]
    cbar.set_ticks(cticks)
    cbar.set_ticklabels([f"{t:.1f}" for t in cticks], fontsize=13.2, color="#111111")
    cax.tick_params(axis="y", which="major", direction="in", length=4.5, width=0.85, pad=6.5, color="#1A1A1A")
    cbar.set_label(
        "同\n相\n耦\n合\n概\n率",
        fontsize=14.2,
        color="#111111",
        rotation=0,
        labelpad=17.0,
        va="center",
        ha="center",
        linespacing=1.18,
    )

    # Panel label 'b' at top-left matching Nat Nanotechnol sans-serif bold style
    fig.text(0.088, 0.903, "b", fontsize=23.5, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
