import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Polygon, Rectangle
from scipy.interpolate import PchipInterpolator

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


def _hex_blend(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_themed = bool(env_pal or env_custom or env_cmap)

    if not is_themed:
        return {
            "in_edge": "#B3CBE2",
            "in_mid": "#DCE8F3",
            "in_center": "#FFFFFF",
            "out_edge": "#DCDCDC",
            "out_mid": "#EFEFEF",
            "out_center": "#FFFFFF",
            "band_dark": "#404040",
            "band_light": "#BEBEBE",
            "fermi": "#5F86CD",
            "hex_edge": "#172C51",
            "grid": "#3A3A3A",
            "spine": "#222222",
            "text": "#111111",
            "dot": "#000000",
        }

    pal = get_palette("auto") if (env_pal or env_custom) else None
    cmap = plt.get_cmap(env_cmap) if env_cmap else None

    def _to_hex(rgb_tuple) -> str:
        r, g, b = rgb_tuple[:3]
        return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"

    if cmap is not None:
        in_edge = _to_hex(_hex_blend(_to_hex(cmap(0.18)), "#FFFFFF", 0.35))
        in_mid = _to_hex(_hex_blend(_to_hex(cmap(0.28)), "#FFFFFF", 0.62))
        out_edge = _to_hex(_hex_blend(_to_hex(cmap(0.75)), "#FFFFFF", 0.45))
        out_mid = _to_hex(_hex_blend(_to_hex(cmap(0.75)), "#FFFFFF", 0.72))
        band_dark = _to_hex(cmap(0.10))
        fermi = _to_hex(cmap(0.55))
        hex_edge = _to_hex(cmap(0.05))
        band_light = _to_hex(_hex_blend(_to_hex(cmap(0.88)), "#999999", 0.25))
    else:
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else pal[0]
        c2 = pal[2] if len(pal) > 2 else c1
        c3 = pal[3] if len(pal) > 3 else c0
        in_edge = _to_hex(_hex_blend(c1, "#FFFFFF", 0.38))
        in_mid = _to_hex(_hex_blend(c1, "#FFFFFF", 0.68))
        out_edge = _to_hex(_hex_blend(c2, "#FFFFFF", 0.48))
        out_mid = _to_hex(_hex_blend(c2, "#FFFFFF", 0.75))
        band_dark = _to_hex(_hex_blend(c3, "#1A1A1A", 0.35))
        fermi = c0
        hex_edge = _to_hex(_hex_blend(c0, "#000000", 0.30))
        band_light = _to_hex(_hex_blend(c2, "#FFFFFF", 0.20))

    if pal is not None and len(pal) >= 1 and cmap is None:
        pass
    elif pal is not None and len(pal) >= 1:
        fermi = pal[0]
        band_dark = _to_hex(_hex_blend(pal[3 if len(pal) > 3 else 0], "#1D1D1D", 0.28))

    return {
        "in_edge": in_edge,
        "in_mid": in_mid,
        "in_center": "#FFFFFF",
        "out_edge": out_edge,
        "out_mid": out_mid,
        "out_center": "#FFFFFF",
        "band_dark": band_dark,
        "band_light": band_light,
        "fermi": fermi,
        "hex_edge": hex_edge,
        "grid": "#333333",
        "spine": "#222222",
        "text": "#111111",
        "dot": "#111111",
    }


def _eval_curve(pts, n=160):
    pts_arr = np.asarray(pts, dtype=float)
    x = pts_arr[:, 0]
    y = pts_arr[:, 1]
    order = np.argsort(x)
    x, y = x[order], y[order]
    xs = np.linspace(x[0], x[-1], n)
    if len(x) >= 3:
        interp = PchipInterpolator(x, y)
        ys = interp(xs)
    else:
        ys = np.interp(xs, x, y)
    return xs, ys


def _build_band_data():
    # High-symmetry x positions matching exact hexagonal BZ ratios
    # Gamma=0, M=0.866, K=1.366, Gamma=2.366, A=3.376
    XG, XM, XK, XG2, XA = 0.0, 0.866, 1.366, 2.366, 3.376

    # Conduction bands (upper energy panel, E in [2.17, 4.00])
    cond_bands = [
        # Lowest conduction band
        [
            (XG, 2.91),
            (0.24, 2.88),
            (0.56, 2.83),
            (XM, 2.84),
            (1.10, 2.74),
            (XK, 2.63),
            (1.62, 2.66),
            (1.88, 2.75),
            (2.14, 2.84),
            (XG2, 2.91),
            (2.85, 2.90),
            (XA, 2.94),
        ],
        # Second conduction band with sharp peak at K
        [
            (XG, 3.01),
            (0.22, 2.92),
            (0.52, 2.98),
            (XM, 3.04),
            (1.06, 3.29),
            (1.24, 3.59),
            (XK, 3.79),
        ],
        [
            (XK, 3.79),
            (1.50, 3.60),
            (1.72, 3.29),
            (1.92, 3.03),
            (2.12, 2.93),
            (XG2, 3.01),
            (2.75, 3.00),
            (XA, 2.96),
        ],
        # Third conduction band (steep rise before M, enters after K)
        [
            (XG, 3.02),
            (0.18, 3.23),
            (0.42, 3.52),
            (0.64, 3.84),
            (0.75, 4.02),
        ],
        [
            (1.06, 4.02),
            (1.24, 3.93),
            (XK, 3.89),
            (1.54, 3.78),
            (1.82, 3.54),
            (2.10, 3.32),
            (XG2, 3.24),
            (2.68, 3.21),
            (3.04, 3.10),
            (XA, 2.99),
        ],
        # Fourth conduction band (outer steep rise before M, dips near K, meets 3.06 at Gamma2)
        [
            (XG, 3.24),
            (0.18, 3.31),
            (0.44, 3.59),
            (0.66, 3.91),
            (0.73, 4.02),
        ],
        [
            (1.27, 4.02),
            (XK, 3.94),
            (1.42, 4.02),
        ],
        [
            (1.66, 4.02),
            (1.82, 3.72),
            (2.04, 3.44),
            (2.22, 3.21),
            (XG2, 3.06),
            (2.72, 3.04),
            (3.08, 2.99),
            (XA, 2.98),
        ],
    ]

    # Highlighted light-grey flat band (dips sharply below Fermi level in out-of-plane)
    light_band = [
        (XG, 0.215),
        (0.45, 0.215),
        (XM, 0.215),
        (1.06, 0.225),
        (XK, 0.215),
        (1.85, 0.215),
        (XG2, 0.215),
        (2.44, 0.205),
        (2.53, 0.145),
        (2.60, 0.045),
        (2.67, -0.060),
        (2.76, -0.075),
        (XA, -0.075),
    ]

    # Dark valence bands (lower energy panel, E in [-1.00, 0.80])
    val_bands = [
        # V1: highest valence kissing E_F=0
        [
            (XG, -0.04),
            (0.32, -0.01),
            (0.62, 0.00),
            (XM, 0.00),
            (1.12, 0.00),
            (XK, 0.00),
            (1.62, 0.02),
            (1.94, 0.00),
            (2.18, -0.03),
            (XG2, -0.04),
            (2.85, -0.06),
            (XA, -0.08),
        ],
        # V2
        [
            (XG, -0.08),
            (0.42, -0.14),
            (XM, -0.18),
            (1.12, -0.12),
            (XK, -0.04),
            (1.62, -0.07),
            (1.94, -0.12),
            (2.18, -0.09),
            (XG2, -0.08),
            (2.85, -0.12),
            (XA, -0.16),
        ],
        # V3
        [
            (XG, -0.12),
            (0.42, -0.17),
            (XM, -0.22),
            (1.12, -0.17),
            (XK, -0.11),
            (1.62, -0.19),
            (1.88, -0.23),
            (2.14, -0.15),
            (XG2, -0.12),
            (2.85, -0.14),
            (XA, -0.19),
        ],
        # V4
        [
            (XG, -0.31),
            (0.45, -0.33),
            (XM, -0.35),
            (1.12, -0.40),
            (XK, -0.42),
            (1.66, -0.38),
            (1.96, -0.30),
            (2.20, -0.31),
            (XG2, -0.31),
            (2.85, -0.30),
            (XA, -0.27),
        ],
        # V5
        [
            (XG, -0.33),
            (0.42, -0.37),
            (XM, -0.36),
            (1.10, -0.39),
            (XK, -0.40),
            (1.58, -0.42),
            (1.90, -0.34),
            (XG2, -0.33),
            (2.85, -0.33),
            (XA, -0.31),
        ],
        # V6
        [
            (XG, -0.35),
            (0.45, -0.39),
            (XM, -0.41),
            (1.12, -0.47),
            (XK, -0.59),
            (1.54, -0.46),
            (1.88, -0.37),
            (XG2, -0.35),
            (2.85, -0.36),
            (XA, -0.33),
        ],
        # V7
        [
            (XG, -0.36),
            (0.45, -0.46),
            (XM, -0.52),
            (1.12, -0.50),
            (XK, -0.47),
            (1.58, -0.54),
            (1.88, -0.45),
            (2.14, -0.38),
            (XG2, -0.36),
            (2.82, -0.39),
            (3.08, -0.45),
            (XA, -0.49),
        ],
        # V8 (steep diving band on out-of-plane side)
        [
            (XG, -0.36),
            (0.42, -0.44),
            (XM, -0.51),
            (1.12, -0.55),
            (XK, -0.61),
            (1.48, -0.64),
            (1.78, -0.52),
            (2.08, -0.39),
            (XG2, -0.36),
            (2.68, -0.40),
            (2.90, -0.52),
            (3.06, -0.71),
            (3.18, -0.86),
            (XA, -0.90),
        ],
        # V8b (continuous branch dipping in out-of-plane around 2.88)
        [
            (XG2, -0.12),
            (2.58, -0.11),
            (2.74, -0.15),
            (2.88, -0.25),
            (3.08, -0.22),
            (XA, -0.19),
        ],
        # V9
        [
            (XG, -0.69),
            (0.45, -0.69),
            (XM, -0.69),
            (1.12, -0.68),
            (XK, -0.71),
            (1.55, -0.66),
            (1.94, -0.64),
            (XG2, -0.69),
            (2.84, -0.65),
            (3.12, -0.59),
            (XA, -0.53),
        ],
        # V10
        [
            (XG, -0.72),
            (0.45, -0.74),
            (XM, -0.76),
            (1.12, -0.76),
            (XK, -0.77),
            (1.56, -0.72),
            (1.90, -0.76),
            (XG2, -0.72),
            (2.75, -0.71),
            (3.08, -0.66),
            (XA, -0.62),
        ],
        # V11
        [
            (XG, -0.86),
            (0.42, -0.79),
            (XM, -0.80),
            (1.12, -0.84),
            (XK, -0.77),
            (1.52, -0.76),
            (1.86, -0.81),
            (XG2, -0.86),
            (2.85, -0.88),
            (XA, -0.90),
        ],
        # V12
        [
            (XG, -0.92),
            (0.44, -0.95),
            (XM, -0.87),
            (1.12, -0.88),
            (XK, -0.84),
            (1.56, -0.89),
            (1.92, -0.94),
            (XG2, -0.92),
            (2.85, -0.93),
            (XA, -0.99),
        ],
        # V13
        [
            (XG, -1.00),
            (0.42, -0.98),
            (XM, -0.94),
            (1.12, -0.92),
            (XK, -1.00),
            (1.54, -0.94),
            (1.92, -1.00),
            (XG2, -1.00),
            (2.85, -1.00),
            (XA, -1.00),
        ],
        # V14 (arch crossing near K bottom)
        [
            (0.32, -1.00),
            (0.60, -0.91),
            (XM, -0.87),
            (1.14, -0.92),
            (XK, -1.00),
        ],
        [
            (1.00, -1.00),
            (1.22, -0.92),
            (XK, -0.84),
            (1.50, -0.91),
            (1.76, -1.00),
        ],
        [
            (1.64, -1.00),
            (1.94, -0.92),
            (2.18, -0.98),
            (XG2, -1.00),
        ],
        # Subtle lower-right cross under V12
        [
            (2.70, -0.93),
            (3.02, -0.97),
            (XA, -1.00),
        ],
    ]

    return (XG, XM, XK, XG2, XA), cond_bands, light_band, val_bands


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    (XG, XM, XK, XG2, XA), cond_bands, light_band, val_bands = _build_band_data()

    # Unified y-coordinate mapping keeping EXACT equal physical scale (1 eV == 1 unit)
    # Lower panel: E in [-1.00, 0.80]  -> y_plot in [-1.00, 0.80]
    # Break gap:                        y_plot in [0.80, 0.86]   (thin crisp break)
    # Upper panel: E in [2.17, 4.00]  -> y_plot in [0.86, 2.69]
    Y_LOW_MIN, Y_LOW_MAX = -1.00, 0.80
    GAP_BOT, GAP_TOP = 0.80, 0.86
    E_HIGH_MIN, E_HIGH_MAX = 2.17, 4.00
    SHIFT_HIGH = GAP_TOP - E_HIGH_MIN  # maps 2.17 -> 0.86, 4.00 -> 2.69
    Y_TOT_MIN = Y_LOW_MIN
    Y_TOT_MAX = E_HIGH_MAX + SHIFT_HIGH  # 2.69
    Y_BREAK_MID = 0.5 * (GAP_BOT + GAP_TOP)  # 0.83

    def map_high(e):
        return e + SHIFT_HIGH

    # Target exact reference aspect ratio 628/662 = 0.949
    fig = plt.figure(figsize=(5.58, 5.88), facecolor="#FFFFFF")
    # Plot box position matching reference margins:
    # x: [0.185, 0.885] (w=0.700), y: [0.180, 0.881] (h=0.701)
    ax = fig.add_axes([0.185, 0.180, 0.700, 0.701])
    ax.set_xlim(XG, XA)
    ax.set_ylim(Y_TOT_MIN, Y_TOT_MAX)
    ax.set_facecolor("#FFFFFF")

    # Background vertical gradients (smoothly peaking to pure white across the band gap)
    cmap_in = LinearSegmentedColormap.from_list(
        "bg_in",
        [
            (0.00, theme["in_edge"]),
            (0.18, theme["in_mid"]),
            (0.38, theme["in_center"]),
            (0.62, theme["in_center"]),
            (0.82, theme["in_mid"]),
            (1.00, theme["in_edge"]),
        ],
    )
    cmap_out = LinearSegmentedColormap.from_list(
        "bg_out",
        [
            (0.00, theme["out_edge"]),
            (0.18, theme["out_mid"]),
            (0.38, theme["out_center"]),
            (0.62, theme["out_center"]),
            (0.82, theme["out_mid"]),
            (1.00, theme["out_edge"]),
        ],
    )
    grad = np.linspace(0.0, 1.0, 512)[:, None] * np.ones((1, 2))
    ax.imshow(
        grad,
        extent=[XG, XG2, Y_TOT_MIN, Y_TOT_MAX],
        origin="lower",
        aspect="auto",
        cmap=cmap_in,
        vmin=0.0,
        vmax=1.0,
        zorder=0,
        interpolation="bilinear",
    )
    ax.imshow(
        grad,
        extent=[XG2, XA, Y_TOT_MIN, Y_TOT_MAX],
        origin="lower",
        aspect="auto",
        cmap=cmap_out,
        vmin=0.0,
        vmax=1.0,
        zorder=0,
        interpolation="bilinear",
    )

    # Vertical high-symmetry lines
    for xv in (XM, XK, XG2):
        ax.plot(
            [xv, xv],
            [Y_TOT_MIN, Y_TOT_MAX],
            color=theme["grid"],
            lw=1.0,
            zorder=1,
            solid_capstyle="butt",
        )

    # Fermi energy dashed reference line at E = 0
    ax.plot(
        [XG, XA],
        [0.0, 0.0],
        color=theme["fermi"],
        lw=1.35,
        ls=(0, (3.2, 2.2)),
        zorder=2,
    )

    # Highlighted light-grey flat band
    lx, ly = _eval_curve(light_band, n=240)
    ax.plot(
        lx,
        ly,
        color=theme["band_light"],
        lw=2.0,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=3,
    )

    # Upper conduction bands
    for seg in cond_bands:
        cx, cy = _eval_curve(seg, n=180)
        cy_m = map_high(cy)
        # Keep lines strictly inside upper panel [GAP_TOP, Y_TOT_MAX]
        mask = (cy_m >= GAP_TOP) & (cy_m <= Y_TOT_MAX + 0.02)
        if np.any(mask):
            ax.plot(
                cx[mask],
                cy_m[mask],
                color=theme["band_dark"],
                lw=1.45,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=4,
            )

    # Lower valence bands
    for seg in val_bands:
        vx, vy = _eval_curve(seg, n=200)
        ax.plot(
            vx,
            vy,
            color=theme["band_dark"],
            lw=1.45,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=4,
        )

    # Spines
    for side in ("top", "bottom", "left", "right"):
        ax.spines[side].set_color(theme["spine"])
        ax.spines[side].set_linewidth(0.95)
        ax.spines[side].set_zorder(10)

    # Y-axis major and minor ticks (exact physical mapping across break)
    y_maj_pos = [-1.0, 0.0, map_high(3.0), map_high(4.0)]
    y_maj_lab = ["−1", "0", "3", "4"]
    y_min_pos = [-0.5, 0.5, map_high(2.5), map_high(3.5)]
    ax.set_yticks(y_maj_pos)
    ax.set_yticklabels(y_maj_lab, fontsize=12.5, color=theme["text"])
    ax.set_yticks(y_min_pos, minor=True)
    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=5.5,
        width=0.95,
        color=theme["spine"],
        pad=5,
    )
    ax.tick_params(
        axis="y",
        which="minor",
        direction="out",
        length=3.3,
        width=0.85,
        color=theme["spine"],
    )

    # X-axis ticks
    ax.set_xticks([XG, XM, XK, XG2, XA])
    ax.set_xticklabels(
        [r"$\Gamma$", "M", "K", r"$\Gamma$", "A"],
        fontsize=12.5,
        color=theme["text"],
    )
    ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=4.5,
        width=0.95,
        color=theme["spine"],
        pad=5,
    )

    # Axis break double-bar marks on left and right spines (exact Nature style)
    dx_gap = 0.015 * (XA - XG)
    dx_bar = 0.022 * (XA - XG)
    for xb in (XG, XA):
        # White mask hiding spine segment inside the break
        ax.add_patch(
            Rectangle(
                (xb - dx_gap, GAP_BOT),
                2 * dx_gap,
                GAP_TOP - GAP_BOT,
                facecolor="#FFFFFF",
                edgecolor="none",
                clip_on=False,
                zorder=11,
            )
        )
        # Parallel horizontal break bars
        for yb in (GAP_BOT, GAP_TOP):
            ax.plot(
                [xb - dx_bar, xb + dx_bar],
                [yb, yb],
                color=theme["spine"],
                lw=0.95,
                clip_on=False,
                zorder=12,
            )

    # Labels
    ax.set_ylabel(
        r"相对能量 $E - E_{\mathrm{F}}$ (eV)",
        fontsize=13.0,
        color=theme["text"],
        labelpad=8,
    )
    ax.set_xlabel(
        "波矢路径",
        fontsize=13.0,
        color=theme["text"],
        labelpad=9,
    )

    # Fermi energy label on right spine
    ax.text(
        XA + 0.045,
        -0.01,
        r"$E_{\mathrm{F}}$",
        fontsize=13.0,
        color=theme["text"],
        va="center",
        ha="left",
        clip_on=False,
    )

    # Top region labels (centered over in-plane and out-of-plane panels)
    ax.text(
        0.5 * (XG + XG2),
        Y_TOT_MAX + 0.09,
        "面内方向",
        fontsize=12.0,
        color=theme["text"],
        ha="center",
        va="bottom",
        clip_on=False,
    )
    ax.text(
        0.5 * (XG2 + XA),
        Y_TOT_MAX + 0.09,
        "面外方向",
        fontsize=12.0,
        color=theme["text"],
        ha="center",
        va="bottom",
        clip_on=False,
    )

    # Panel label 'c' in upper-left corner
    fig.text(
        0.048,
        0.928,
        "c",
        fontsize=17,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Inset Brillouin zone hexagon inside out-of-plane region spanning the break
    cx, cy = 2.815, 0.72
    # Exact parallel-edge 3D-tilted regular hexagon vertices
    sx, sy = 1.03, 1.08
    v0 = (cx - 0.10 * sx, cy + 0.24 * sy)
    v1 = (cx + 0.24 * sx, cy + 0.16 * sy)
    v2 = (cx + 0.34 * sx, cy - 0.08 * sy)
    v3 = (cx + 0.10 * sx, cy - 0.24 * sy)  # K
    v4 = (cx - 0.24 * sx, cy - 0.16 * sy)
    v5 = (cx - 0.34 * sx, cy + 0.08 * sy)
    hex_poly = Polygon(
        [v0, v1, v2, v3, v4, v5],
        closed=True,
        fill=False,
        edgecolor=theme["hex_edge"],
        linewidth=1.55,
        joinstyle="miter",
        zorder=8,
    )
    ax.add_patch(hex_poly)

    # High-symmetry points on BZ inset
    g_pt = (cx, cy)
    a_pt = (cx, cy + 0.56 * sy)
    k_pt = v3
    m_pt = (0.5 * (v2[0] + v3[0]), 0.5 * (v2[1] + v3[1]))

    # Dotted vertical Gamma -> A path
    ax.plot(
        [g_pt[0], a_pt[0]],
        [g_pt[1], a_pt[1]],
        color=theme["dot"],
        lw=1.75,
        ls=(0, (1.1, 1.3)),
        zorder=9,
    )
    for px, py in (g_pt, a_pt, k_pt, m_pt):
        ax.scatter(
            [px],
            [py],
            s=17,
            color=theme["dot"],
            edgecolor="none",
            zorder=10,
        )

    # BZ inset labels (spaced cleanly with zero overlap)
    ax.text(
        a_pt[0],
        a_pt[1] + 0.06,
        "A",
        fontsize=12.0,
        color=theme["text"],
        ha="center",
        va="bottom",
        zorder=11,
    )
    ax.text(
        g_pt[0] - 0.045,
        g_pt[1] - 0.015,
        r"$\Gamma$",
        fontsize=12.0,
        color=theme["text"],
        ha="right",
        va="top",
        zorder=11,
    )
    ax.text(
        k_pt[0] + 0.01,
        k_pt[1] - 0.075,
        "K",
        fontsize=12.0,
        color=theme["text"],
        ha="center",
        va="top",
        zorder=11,
    )
    ax.text(
        m_pt[0] + 0.055,
        m_pt[1] - 0.055,
        "M",
        fontsize=12.0,
        color=theme["text"],
        ha="left",
        va="top",
        zorder=11,
    )

    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.14,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
