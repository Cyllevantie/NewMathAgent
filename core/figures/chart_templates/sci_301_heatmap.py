import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(color, target, weight):
    c1 = np.array(mcolors.to_rgb(color))
    c2 = np.array(mcolors.to_rgb(target))
    return mcolors.to_hex(np.clip(c1 * (1.0 - weight) + c2 * weight, 0.0, 1.0))


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette or cmap_name:
        if use_palette:
            pal = get_palette("auto")
            c_thz = pal[0]
            c_teal = pal[1 % len(pal)]
            c_pink = pal[2 % len(pal)]
            c_orange = pal[3 % len(pal)]
            c_gray1 = _blend(pal[4 % len(pal)], "#FFFFFF", 0.35)
            c_gray2 = _blend(pal[5 % len(pal)], "#888888", 0.25)
        else:
            cmap = plt.get_cmap(cmap_name)
            c_thz = mcolors.to_hex(cmap(0.20))
            c_teal = mcolors.to_hex(cmap(0.45))
            c_pink = mcolors.to_hex(cmap(0.72))
            c_orange = mcolors.to_hex(cmap(0.92))
            c_gray1 = mcolors.to_hex(cmap(0.32))
            c_gray2 = mcolors.to_hex(cmap(0.58))

        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            fill_rgb = mcolors.to_rgb(cmap(0.35))
            c_fill = _blend(fill_rgb, "#FFFFFF", 0.38)
            fill_alpha = 0.72
            use_cmap_fill = True
        else:
            c_fill = _blend(c_thz, "#FFFFFF", 0.55)
            fill_alpha = 0.85
            use_cmap_fill = False

        c_teal_edge = _blend(c_teal, "#111111", 0.45)
        c_dash = _blend(c_orange, "#2A2A2A", 0.70)
        return {
            "fill": c_fill,
            "fill_alpha": fill_alpha,
            "use_cmap_fill": use_cmap_fill,
            "cmap_name": cmap_name,
            "thz": c_thz,
            "pink": c_pink,
            "teal": c_teal,
            "teal_edge": c_teal_edge,
            "orange": c_orange,
            "gray1": c_gray1,
            "gray2": c_gray2,
            "dash": c_dash,
            "recolor": True,
        }

    return {
        "fill": "#D9EBFF",
        "fill_alpha": 1.0,
        "use_cmap_fill": False,
        "cmap_name": "",
        "thz": "#5289C4",
        "pink": "#E06CBB",
        "teal": "#29C7B2",
        "teal_edge": "#15695E",
        "orange": "#F75800",
        "gray1": "#B5B5B5",
        "gray2": "#9F9F9F",
        "dash": "#444445",
        "recolor": False,
    }


def _build_spectra():
    x = np.linspace(0.0, 6.0, 1200)

    # Smooth broad THz envelope (double-peaked spectrum matching reference)
    thz_x = np.array([
        0.00, 0.08, 0.22, 0.38, 0.55, 0.68, 0.80, 0.94, 1.08,
        1.22, 1.33, 1.44, 1.58, 1.78, 1.98, 2.20, 2.38, 2.55,
        2.75, 2.95, 3.20, 3.45, 3.72, 4.05, 4.40, 6.00
    ])
    thz_y = np.array([
        0.02, 0.14, 0.38, 0.61, 0.81, 0.90, 0.87, 0.84, 0.88,
        0.96, 1.00, 0.98, 0.89, 0.81, 0.74, 0.64, 0.49, 0.34,
        0.25, 0.17, 0.11, 0.06, 0.025, 0.008, 0.0, 0.0
    ])
    y_thz = np.clip(PchipInterpolator(thz_x, thz_y)(x), 0.0, 1.0)

    # Pink dashed mode (Eu), narrow peak centered near 1.92 THz with small side lobe
    pink_x = np.array([
        0.00, 1.38, 1.48, 1.58, 1.68, 1.78, 1.86, 1.92, 1.98,
        2.06, 2.16, 2.28, 2.38, 2.48, 2.58, 2.66, 2.74, 6.00
    ])
    pink_y = np.array([
        0.00, 0.00, 0.02, 0.14, 0.31, 0.50, 0.68, 0.75, 0.70,
        0.58, 0.42, 0.25, 0.13, 0.05, 0.10, 0.03, 0.00, 0.00
    ])
    y_pink = np.clip(PchipInterpolator(pink_x, pink_y)(x), 0.0, 1.0)

    # Sharp primary resonance curve (teal)
    teal_x = np.array([
        0.00, 2.85, 3.05, 3.25, 3.45, 3.60, 3.70, 3.78, 3.84,
        3.90, 3.95, 3.99, 4.03, 4.09, 4.18, 4.30, 4.42, 4.55,
        4.70, 4.88, 5.10, 5.40, 6.00
    ])
    teal_y = np.array([
        0.00, 0.00, 0.005, 0.022, 0.052, 0.072, 0.115, 0.27, 0.50,
        0.74, 0.94, 1.00, 0.96, 0.80, 0.57, 0.36, 0.20, 0.095,
        0.038, 0.012, 0.002, 0.00, 0.00
    ])
    y_teal = np.clip(PchipInterpolator(teal_x, teal_y)(x), 0.0, 1.0)

    # Slight broader experimental background traces (two gray curves)
    rng = np.random.default_rng(301)

    g1_x = np.array([
        0.00, 0.05, 0.14, 0.25, 0.36, 0.50, 0.68, 0.85, 1.05,
        1.25, 1.48, 1.72, 1.95, 2.18, 2.40, 2.65, 2.90, 3.12,
        3.38, 3.55, 3.70, 3.79, 3.86, 3.94, 4.00, 4.08, 4.20,
        4.38, 4.55, 4.78, 5.05, 5.38, 5.70, 6.00
    ])
    g1_y = np.array([
        0.39, 0.24, 0.14, 0.12, 0.11, 0.07, 0.06, 0.075, 0.06,
        0.07, 0.055, 0.05, 0.035, 0.06, 0.085, 0.075, 0.08, 0.065,
        0.11, 0.075, 0.115, 0.28, 0.53, 0.90, 1.00, 0.85, 0.58,
        0.31, 0.18, 0.095, 0.058, 0.032, 0.015, 0.010
    ])
    y_gray1 = PchipInterpolator(g1_x, g1_y)(x)
    # Subtle fine experimental ripple below 3.7 THz
    ripple1 = 0.005 * np.sin(2 * np.pi * x * 2.1 + 0.4)
    w1 = np.exp(-((x - 1.5) / 2.2) ** 2) * (x < 3.75)
    y_gray1 = np.clip(y_gray1 + ripple1 * w1, 0.0, 1.0)
    # Subtle experimental inflection near x=0.05..0.45
    low_mask = (x > 0.05) & (x < 0.45)
    y_gray1[low_mask] += 0.008 * np.sin(2 * np.pi * x[low_mask] * 6.5)
    y_gray1 = np.clip(y_gray1, 0.0, 1.0)

    g2_x = np.array([
        0.00, 0.06, 0.18, 0.34, 0.52, 0.72, 0.95, 1.18, 1.40,
        1.65, 1.88, 2.12, 2.35, 2.58, 2.82, 3.05, 3.28, 3.45,
        3.62, 3.74, 3.84, 3.94, 4.00, 4.08, 4.22, 4.40, 4.62,
        4.88, 5.18, 5.52, 5.82, 6.00
    ])
    g2_y = np.array([
        0.31, 0.16, 0.085, 0.06, 0.038, 0.03, 0.025, 0.028, 0.02,
        0.015, 0.022, 0.04, 0.065, 0.095, 0.078, 0.068, 0.095, 0.105,
        0.072, 0.135, 0.42, 0.88, 1.00, 0.84, 0.56, 0.28, 0.14,
        0.065, 0.040, 0.020, 0.010, 0.008
    ])
    y_gray2 = PchipInterpolator(g2_x, g2_y)(x)
    ripple2 = 0.005 * np.cos(2 * np.pi * x * 2.4)
    w2 = (x > 0.1) & (x < 3.65)
    y_gray2[w2] = np.clip(y_gray2[w2] + ripple2[w2] * 0.85, 0.0, 1.0)

    # Phase difference curve on [3.0, 5.0] THz (in radians, range [-pi, pi])
    ph_x = np.linspace(3.01, 5.02, 220)
    ph_anchor_x = np.array([
        3.01, 3.16, 3.30, 3.45, 3.57, 3.65, 3.74, 3.83,
        3.95, 4.10, 4.25, 4.42, 4.58, 4.74, 4.88, 4.98, 5.02
    ])
    ph_anchor_y = np.array([
        -0.575, -0.555, -0.525, -0.500, -0.455, -0.440, -0.495, -0.510,
        -0.500, -0.498, -0.495, -0.490, -0.480, -0.458, -0.428, -0.398, -0.415
    ]) * np.pi
    y_phase = PchipInterpolator(ph_anchor_x, ph_anchor_y)(ph_x)
    # Tiny realistic experimental micro-fluctuations around the curve (smoothed)
    raw_noise = rng.normal(0.0, 0.011 * np.pi, size=ph_x.size)
    kernel = np.array([0.2, 0.6, 0.2])
    smooth_noise = np.convolve(raw_noise, kernel, mode="same")
    # Keep the central resonance plateau extra flat
    plateau_weight = np.where((ph_x >= 3.82) & (ph_x <= 4.42), 0.25, 1.0)
    y_phase = y_phase + smooth_noise * plateau_weight

    return x, y_thz, y_pink, y_teal, y_gray1, y_gray2, ph_x, y_phase


def _fill_area_with_cmap(ax, x, y, cmap_name, alpha=0.75, zorder=1):
    cmap = plt.get_cmap(cmap_name)
    grad = np.linspace(0.15, 0.85, 256).reshape(1, -1)
    verts = [(x[0], 0.0)] + list(zip(x, y)) + [(x[-1], 0.0)]
    poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none", zorder=zorder)
    ax.add_patch(poly)
    im = ax.imshow(
        grad,
        extent=[x[0], x[-1], 0.0, 1.0],
        aspect="auto",
        origin="lower",
        cmap=cmap,
        alpha=alpha,
        zorder=zorder,
    )
    im.set_clip_path(poly)


def build_figure(out_png: Path):
    c = _resolve_colors()
    x, y_thz, y_pink, y_teal, y_gray1, y_gray2, ph_x, y_phase = _build_spectra()

    fig = plt.figure(figsize=(5.30, 4.83), facecolor="#FFFFFF")
    # Almost exact square plot area matching the 600x547 reference layout
    ax = fig.add_axes([0.215, 0.165, 0.560, 0.675])
    ax.set_facecolor("#FFFFFF")
    ax2 = ax.twinx()

    # 1. Pale blue THz reference spectrum area fill
    if c["use_cmap_fill"] and c["cmap_name"]:
        _fill_area_with_cmap(ax, x, y_thz, c["cmap_name"], alpha=c["fill_alpha"], zorder=1)
    else:
        ax.fill_between(x, 0.0, y_thz, color=c["fill"], alpha=c["fill_alpha"], linewidth=0.0, zorder=1)

    # 2. Dashed horizontal reference lines at +/- pi/2 (y = 0.75, 0.25)
    for y_ref in (0.25, 0.75):
        ax.axhline(
            y_ref,
            color=c["dash"],
            linewidth=1.25,
            linestyle=(0, (5.2, 3.8)),
            zorder=1.5,
        )

    # 3. Background experimental gray spectra
    ax.plot(x, y_gray1, color=c["gray1"], linewidth=1.75, solid_capstyle="round", zorder=2.0)
    ax.plot(x, y_gray2, color=c["gray2"], linewidth=1.45, solid_capstyle="round", zorder=2.1)

    # 4. Pink dashed mode spectrum (Eu)
    mask_pink = (x >= 1.38) & (x <= 2.74)
    ax.plot(
        x[mask_pink],
        y_pink[mask_pink],
        color=c["pink"],
        linewidth=1.80,
        linestyle=(0, (3.8, 2.2)),
        solid_capstyle="butt",
        zorder=3.0,
    )

    # 5. Primary sharp resonance spectrum (layered dark edge + vivid teal stroke)
    mask_teal = x >= 1.60
    ax.plot(
        x[mask_teal],
        y_teal[mask_teal],
        color=c["teal_edge"],
        linewidth=3.20,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3.6,
    )
    ax.plot(
        x[mask_teal],
        y_teal[mask_teal],
        color=c["teal"],
        linewidth=1.90,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3.8,
    )

    # 6. Orange phase difference curve on twin axis
    ax2.plot(
        ph_x,
        y_phase,
        color=c["orange"],
        linewidth=2.55,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=5.0,
    )

    # Axis limits & ticks
    ax.set_xlim(0.0, 6.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([0, 2, 4, 6])
    ax.set_yticks([0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1.0"])

    ax2.set_ylim(-np.pi, np.pi)
    ax2.set_yticks([-np.pi, -np.pi / 2, 0.0, np.pi / 2, np.pi])
    ax2.set_yticklabels([r"$-\pi$", r"$-\pi/2$", "0", r"$\pi/2$", r"$\pi$"])

    # Inward ticks and crisp spine styling
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=5.0,
        width=1.0,
        color="#111111",
        labelsize=13.0,
        pad=6,
    )
    ax.tick_params(axis="y", right=False)
    ax.tick_params(axis="x", top=False)

    ax2.tick_params(
        axis="y",
        which="major",
        direction="in",
        length=5.0,
        width=1.1,
        color=c["orange"],
        labelcolor=c["orange"],
        labelsize=13.0,
        pad=6,
    )

    for spine_name in ("left", "bottom", "top"):
        ax.spines[spine_name].set_visible(True)
        ax.spines[spine_name].set_color("#111111")
        ax.spines[spine_name].set_linewidth(1.05)
    ax.spines["right"].set_visible(False)

    for spine_name in ("left", "bottom", "top"):
        ax2.spines[spine_name].set_visible(False)
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_color(c["orange"])
    ax2.spines["right"].set_linewidth(1.15)

    # Axis labels and title (100% Chinese localized, clean physics terminology)
    ax.set_xlabel("频率 (THz)", fontsize=14.0, labelpad=7, color="#111111")
    ax.set_ylabel("振幅（归一化）", fontsize=14.0, labelpad=8, color="#111111")
    ax2.set_ylabel("相位差", fontsize=14.0, labelpad=8, color=c["orange"], rotation=270, va="bottom")
    ax.set_title("傅里叶变换", fontsize=14.5, pad=12, color="#111111")

    # Annotations inside plot area (carefully placed with generous clearance)
    ax.text(
        0.92,
        0.415,
        "太赫兹",
        color=c["thz"],
        fontsize=12.5,
        ha="center",
        va="center",
        zorder=6,
    )
    ax.text(
        1.92,
        0.785,
        r"$E_u$",
        color=c["pink"],
        fontsize=12.8,
        ha="center",
        va="bottom",
        zorder=6,
    )
    ax.annotate(
        "特征峰",
        xy=(3.74, 0.795),
        xytext=(3.32, 0.880),
        color=c["teal"],
        fontsize=12.2,
        fontweight="normal",
        ha="right",
        va="center",
        arrowprops=dict(
            arrowstyle="-|>",
            color=c["teal"],
            lw=2.1,
            mutation_scale=11,
            shrinkA=3,
            shrinkB=2,
        ),
        zorder=6,
    )
    ax.text(
        5.55,
        0.785,
        "右旋",
        color=c["dash"],
        fontsize=11.8,
        ha="right",
        va="bottom",
        zorder=6,
    )
    ax.text(
        5.55,
        0.215,
        "左旋",
        color=c["dash"],
        fontsize=11.8,
        ha="right",
        va="top",
        zorder=6,
    )

    # Panel label 'd' outside top-left
    fig.text(
        0.045,
        0.945,
        "d",
        fontsize=20.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
