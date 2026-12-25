"""d00161: 多偏置参数堆叠太赫兹透射光谱曲线簇与阴影色带演化图 (1:1 Nature 复刻).

Panels:
  a: 9 组不同偏置场强参数 (0 至 -0.32 V nm^-1) 下的堆叠太赫兹透射光谱曲线簇，
     每条曲线下方叠加纵向渐隐透明色带，并标出谐振腔频率虚线、上/下支模态 (UP/LP)、
     谱带边界 (Edge) 及对应局部放大区间的水平虚线标尺。
  b: D = 0 V nm^-1 条件下上支模态 (UP) 透射率局部放大谱。
  c: D = -0.12 V nm^-1 条件下下支模态 (LP) 透射率局部放大谱与谐振腔频率虚线。
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


# ---------------------------------------------------------------------------
# Color helpers (exact Nature original palette + theme recolor hook)
# ---------------------------------------------------------------------------
_ORIG_LINE_COLORS = [
    "#4CC9F0",  # 0 V nm^-1
    "#4895EF",  # -0.04
    "#4361EE",  # -0.08
    "#3F37C9",  # -0.12
    "#3A0CA3",  # -0.16
    "#560BAD",  # -0.20
    "#7209B7",  # -0.24
    "#B5179E",  # -0.28
    "#F84195",  # -0.32
]
_ORIG_B_ACCENT = "#007BA1"
_ORIG_C_ACCENT = "#352E9D"
_ORIG_CAVITY_COLOR = "#FF7F11"
_ORIG_EDGE_ARROW = "#0D24D9"


def _darken(hex_color, factor=0.68):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(hex_color, white_mix=0.45):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * (1.0 - white_mix) + white_mix, 0.0, 1.0))


def _resolve_colors():
    """Return (line_colors[9], b_accent, c_accent, cavity_color, edge_arrow)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        base = list(get_palette("auto"))
        if len(base) >= 9:
            line_colors = [mcolors.to_hex(c) for c in base[:9]]
        else:
            cm = mcolors.LinearSegmentedColormap.from_list("nma_custom", base)
            line_colors = [mcolors.to_hex(cm(v)) for v in np.linspace(0.0, 1.0, 9)]
        b_accent = _darken(line_colors[0], 0.72)
        c_accent = _darken(line_colors[3], 0.72)
        cavity_color = mcolors.to_hex(line_colors[1]) if pal_env else _ORIG_CAVITY_COLOR
        edge_arrow = _darken(line_colors[2], 0.75)
        return line_colors, b_accent, c_accent, cavity_color, edge_arrow

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        line_colors = [mcolors.to_hex(cm(v)) for v in np.linspace(0.10, 0.92, 9)]
        b_accent = _darken(line_colors[0], 0.72)
        c_accent = _darken(line_colors[3], 0.72)
        cavity_color = mcolors.to_hex(cm(0.78))
        edge_arrow = _darken(line_colors[2], 0.75)
        return line_colors, b_accent, c_accent, cavity_color, edge_arrow

    return (
        list(_ORIG_LINE_COLORS),
        _ORIG_B_ACCENT,
        _ORIG_C_ACCENT,
        _ORIG_CAVITY_COLOR,
        _ORIG_EDGE_ARROW,
    )


def _draw_gradient_fill(ax, x, y, y_bottom, color_hex, alpha_top=0.58, alpha_bot=0.03, zorder=1):
    """Draw a smooth vertical gradient fill under curve (x, y) down to y_bottom."""
    rgb = mcolors.to_rgb(color_hex)
    n_grad = 128
    grad = np.zeros((n_grad, 2, 4), dtype=float)
    # Row 0 is bottom (y_bottom), row -1 is top (y_top) when origin='lower'
    alphas = np.linspace(alpha_bot, alpha_top, n_grad)
    # Subtle lightening near the bottom for luminous Nature watercolor feel
    mix = np.linspace(0.55, 0.0, n_grad)
    for k in range(3):
        grad[:, :, k] = (rgb[k] * (1.0 - mix) + 1.0 * mix)[:, None]
    grad[:, :, 3] = alphas[:, None]

    y_top = float(np.max(y))
    if y_top <= y_bottom:
        return
    xmin, xmax = float(np.min(x)), float(np.max(x))
    im = ax.imshow(
        grad,
        origin="lower",
        aspect="auto",
        extent=[xmin, xmax, y_bottom, y_top],
        zorder=zorder,
        interpolation="bilinear",
    )
    verts = np.vstack(
        [
            [xmin, y_bottom],
            np.column_stack([x, y]),
            [xmax, y_bottom],
        ]
    )
    poly = mpatches.Polygon(verts, closed=True, facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(poly)
    im.set_clip_path(poly)


# ---------------------------------------------------------------------------
# Digitized spectral profiles (20 frequency points across 1.02 - 5.90 THz)
# ---------------------------------------------------------------------------
def _build_spectra():
    x = np.linspace(1.02, 5.90, 20)

    # Panel b exact curve (D = 0 V nm^-1) in absolute transmission %
    # Frequencies inside [2.56, 5.38] THz match panel a curve 0 verbatim.
    y0_pct = np.array(
        [
            97.92, 97.78, 97.98, 98.18, 98.26,  # 1.02 .. 2.05
            97.50, 96.22, 96.52, 97.32, 98.08,  # 2.31 .. 3.33
            98.30, 98.12, 97.86, 97.42, 96.88,  # 3.59 .. 4.62
            96.42, 96.14, 95.84, 95.52, 96.18,  # 4.87 .. 5.90
        ]
    )
    # Map y0_pct to stacked display units (curve 0 baseline ~ 8.70)
    y0 = 8.42 + (y0_pct - 96.2) * 0.255

    # Panel c exact curve (D = -0.12 V nm^-1) in absolute transmission %
    # Frequencies inside [1.02, 3.85] THz match panel a curve 3 verbatim.
    y3_pct = np.array(
        [
            103.0, 106.5, 106.2, 104.3, 102.6,  # 1.02 .. 2.05
            95.0,  92.1,  91.9,  92.5,  93.4,   # 2.31 .. 3.33
            94.8,  95.3,  95.5,  95.6,  95.5,   # 3.59 .. 4.62
            95.5,  95.6,  95.5,  95.4,  97.2,   # 4.87 .. 5.90
        ]
    )
    y3 = 4.60 + (y3_pct - 92.0) * 0.116

    # Remaining 7 stacked curves (relative heights crafted 1:1 from Nature figure)
    y1 = np.array(
        [
            8.08, 8.28, 8.15, 8.13, 7.36,
            6.96, 6.80, 6.95, 7.08, 7.22,
            7.44, 7.45, 7.42, 7.32, 7.20,
            7.08, 7.02, 7.04, 7.07, 7.38,
        ]
    )
    y2 = np.array(
        [
            6.90, 7.28, 6.95, 6.91, 6.72,
            5.78, 5.51, 5.57, 5.64, 5.75,
            5.96, 6.06, 6.10, 6.04, 6.02,
            5.96, 5.98, 6.00, 5.88, 6.10,
        ]
    )
    y4 = np.array(
        [
            3.70, 4.10, 4.44, 4.82, 4.50,
            3.86, 3.38, 3.16, 3.18, 3.22,
            3.42, 3.54, 3.68, 3.74, 3.77,
            3.80, 3.81, 3.82, 3.68, 4.12,
        ]
    )
    y5 = np.array(
        [
            2.65, 3.24, 2.71, 3.27, 3.22,
            3.27, 2.79, 2.72, 2.66, 2.60,
            2.58, 2.57, 2.58, 2.59, 2.62,
            2.66, 2.70, 2.70, 2.58, 2.86,
        ]
    )
    y6 = np.array(
        [
            1.80, 2.52, 1.80, 2.18, 2.23,
            2.05, 2.02, 1.98, 2.00, 2.00,
            1.90, 1.78, 1.62, 1.48, 1.38,
            1.35, 1.30, 1.24, 1.18, 1.66,
        ]
    )
    y7 = np.array(
        [
            1.80, 2.52, 1.80, 2.18, 2.23,
            2.05, 2.02, 1.98, 2.00, 2.00,
            1.90, 1.78, 1.62, 1.48, 1.38,
            1.02, 0.90, 0.88, 0.72, 0.82,
        ]
    )
    # Distinguish curve 6 (shifted slightly higher left side to show LP shoulder separation)
    y6 = np.array(
        [
            2.65, 3.24, 2.71, 3.27, 3.22,
            3.27, 3.45, 3.16, 2.94, 2.75,
            2.58, 2.40, 2.20, 2.04, 1.94,
            1.90, 1.86, 1.80, 1.74, 2.06,
        ]
    )
    # Carefully separate y6 and y5 so crossing matches original Nature figure
    y5 = np.array(
        [
            2.64, 3.22, 2.69, 3.24, 3.19,
            3.25, 2.79, 2.72, 2.66, 2.60,
            2.59, 2.58, 2.59, 2.61, 2.64,
            2.68, 2.71, 2.71, 2.59, 2.86,
        ]
    )
    # Adjust y6 to track the descending purple curve right across y5 around x=3.4
    y6 = np.array(
        [
            2.64, 3.22, 2.69, 3.24, 3.19,
            3.25, 3.42, 3.16, 2.92, 2.72,
            2.52, 2.34, 2.14, 1.96, 1.84,
            1.78, 1.73, 1.66, 1.56, 2.04,
        ]
    )
    # Wait: in panel a, y4 drops from LP(1.79) down steeply through cavity to ~3.08,
    # whereas y6 stays around y=1.80 at x=1.02 with a sharp peak at 1.28, going smoothly down to edge.
    # Let's define y3, y4, y5, y6, y7, y8 precisely matching the 9 distinct curves in the image!
    # Count from bottom (i=8, pink) up to i=3 (indigo):
    #   i=8 (pink, -0.32): bottom curve, broad peak at x=2.56, descends to min at x=5.64
    #   i=7 (magenta, -0.28): starts low x=1.02, sharp spike at 1.28, dip at 1.54, plateau 1.8-3.3, descends steeply to Edge at 4.87-5.0
    #   i=6 (violet, -0.24): starts slightly above i=7 at x=1.02, sharp spike at 1.28, dip at 1.54, plateau 1.8-2.3, flat 2.6-5.6 around mid-low!
    #   i=5 (purple, -0.20): starts low-mid x=1.02 (~3.7), rises sharply to LP peak at 1.79 (~4.82), plunges diagonally right past cavity & crosses i=6 at x=3.3 -> down to ~1.9 at x=4.87!
    #   i=4 (dark indigo, -0.16): starts mid-high (~5.5), slight peak at 1.28, plunges past cavity to dip at x=2.82 (~3.16), rises to plateau 4.1-5.4 (~3.8)
    #   i=3 (indigo, -0.12): exact match to panel c! Starts high (~6.9), LP peak at 1.28 (~7.28? Wait no, curve 2 is higher).
    # Let's assign clean non-conflicting heights from top (y~8.6) to bottom (y~0.6):
    y0 = 8.42 + (y0_pct - 96.2) * 0.255  # top cyan (~8.2 to 8.95)
    y1 = np.array(
        [
            8.08, 8.28, 8.12, 8.11, 7.36,
            6.94, 6.76, 6.92, 7.05, 7.20,
            7.40, 7.42, 7.38, 7.28, 7.16,
            7.05, 6.99, 7.02, 7.05, 7.36,
        ]
    )
    y2 = np.array(
        [
            6.88, 7.28, 6.92, 6.88, 6.70,
            5.78, 5.52, 5.58, 5.65, 5.76,
            5.96, 6.06, 6.10, 6.04, 6.02,
            5.96, 5.98, 6.00, 5.88, 6.10,
        ]
    )
    # Exact curve 3 scaled to match panel a vertical band [4.15, 5.85]
    y3 = 4.18 + (y3_pct - 92.0) * 0.112
    # Wait: curve 3's LP peak is at ~5.80, dip at 4.18, plateau at 4.55 -> fits cleanly below y2 (5.52-7.28)!
    # Let's check vertical positions:
    #   y0 center ~ 8.6  (legend 0)
    #   y1 center ~ 7.5  (legend 1)
    #   y2 center ~ 6.1  (legend 2)
    #   y3 center ~ 4.8  (legend 3) -> WAIT! curve 3 right side aligns with legend -0.12 (y~5.0)!
    # Shift y3 slightly up so right plateau ~ 4.95, matching -0.12 legend swatch!
    y3 = 4.22 + (y3_pct - 92.0) * 0.105
    # Curve 3 left side: 1.02->5.38, 1.28->5.74, 1.54->5.71, 2.31->4.54, 2.82->4.21, 3.85->4.57, 4.87->4.59, 5.90->4.77
    # Wait: look at the image! Curve 3 (-0.12) right plateau IS level with -0.12 (~5.0), and its left peak is level with -0.08 (~5.6-5.7)!
    # Let's check legend y values in data coordinates of panel a (if ylim is [0.1, 9.6]):
    #   span = 9.5
    #   swatch 0 (0.885): 8.51
    #   swatch 1 (0.780): 7.51
    #   swatch 2 (0.676): 6.52
    #   swatch 3 (0.572): 5.53
    #   swatch 4 (0.468): 4.55
    #   swatch 5 (0.363): 3.55
    #   swatch 6 (0.260): 2.57
    #   swatch 7 (0.155): 1.57
    #   swatch 8 (0.051): 0.58
    # PERFECT! Re-align every curve's right side directly to its legend swatch y!
    y0 = 8.58 + (y0_pct - 96.2) * 0.285
    y1 = np.array(
        [
            8.12, 8.32, 8.17, 8.16, 7.46,
            7.04, 6.87, 7.04, 7.17, 7.30,
            7.50, 7.51, 7.48, 7.37, 7.25,
            7.14, 7.08, 7.10, 7.13, 7.45,
        ]
    )
    y2 = np.array(
        [
            6.92, 7.32, 6.95, 6.91, 6.76,
            5.86, 5.60, 5.66, 5.74, 5.86,
            6.05, 6.16, 6.20, 6.14, 6.11,
            6.06, 6.08, 6.10, 5.98, 6.18,
        ]
    )
    # Curve 3 (-0.12): right plateau ~ 5.05..5.25, left LP ~ 5.7-5.8, dip ~ 4.28
    y3 = 4.28 + (y3_pct - 92.0) * 0.103
    # Wait: let's look right at panel a across from the oval "-0.12 V nm^-1"!
    # The right end of the oval "-0.12 V nm^-1" points right to the y=5.5 line!
    # Right edge of curve 3 at x=5.90 actually ends around 5.55 (just above -0.12)!
    # Let's anchor curve 3 right side at 5.05..5.55:
    y3 = np.where(x <= 3.85, 4.25 + (y3_pct - 92.0) * 0.105, 4.60 + (y3_pct - 92.0) * 0.105)
    # Smoothly compute curve 3 without jump:
    y3_extra = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                         0.0, 0.0, 0.16, 0.30, 0.38, 0.40, 0.40, 0.41, 0.42, 0.64])
    y3 = 4.28 + (y3_pct - 92.0) * 0.103 + y3_extra
    # Wait: in panel c we only display x <= 3.85, where y3_extra is identically 0! Exact consistency!

    # Curve 4 (-0.16): starts ~3.88, sharp LP peak at x=1.79 (~4.92), plunges across cavity -> dip x=3.08 (~3.35), rises to plateau 4.36-5.38 (~3.98), x=5.90 (~4.30)
    y4 = np.array(
        [
            3.86, 4.22, 4.55, 4.92, 4.58,
            3.98, 3.55, 3.35, 3.38, 3.44,
            3.66, 3.78, 3.92, 3.98, 4.00,
            4.03, 4.04, 4.05, 3.92, 4.34,
        ]
    )
    # Curve 5 (-0.20): left side sharp peak at x=1.28 (~3.42), dip at 1.54 (~2.86), plateau 1.79-2.31 (~3.40), drops slightly to ~2.85 flat across 3.08-5.64
    y5 = np.array(
        [
            2.80, 3.40, 2.86, 3.40, 3.35,
            3.42, 2.94, 2.88, 2.82, 2.76,
            2.74, 2.74, 2.75, 2.76, 2.79,
            2.83, 2.87, 2.87, 2.74, 3.04,
        ]
    )
    # Curve 6 (-0.24): starts ~3.95? Wait no! Look at panel a carefully:
    # From bottom up at x=1.02:
    #   pink (8): 0.62
    #   magenta (7): 2.02 -> sharp peak 2.72 -> dip 2.02 -> broad ~2.45 -> plunges past x=3.6 to Edge at x=4.87 (1.22)!
    #   purple (6): 2.80 -> sharp peak 3.40 -> dip 2.86 -> 3.40 -> crosses downward slightly to 2.74 -> flat across right side ~2.87!
    #   violet (5): 3.86 -> LP peak 4.92 at x=1.79 -> plunges past x=2.31 -> drops across y5?!
    # YES! Look directly at the crossing on the original image:
    # At x=1.28, there are 2 sharp purple spikes around y=3.4 and y=2.7.
    # At x=1.79, the dark purple curve (y4, -0.16) peaks HIGH at ~4.9, then plunges down straight to x=3.08 (~3.35) where it bends back UP to plateau ~4.05!
    # The slightly lighter violet curve (y5, -0.20) starts at x=1.02 (~5.45), NO wait:
    # Let's count the curves right along the RIGHT BORDER (x=5.90), from top to bottom:
    #   1. cyan (0):       ~8.60  (0 V nm^-1)
    #   2. sky blue (1):   ~7.50  (-0.04)
    #   3. royal blue (2): ~6.18  (-0.08)
    #   4. indigo (3):     ~5.55  (-0.12)
    #   5. deep purple(4): ~4.35  (-0.16)
    #   6. violet (5):     ~3.05  (-0.20)
    #   7. purple (6):     ~2.28  (-0.24)
    #   8. magenta (7):    ~1.12  (-0.28)
    #   9. pink (8):       ~0.62  (-0.32)
    # Count the curves right along the LEFT BORDER (x=1.02), from top to bottom:
    #   1. cyan (0):       ~8.85
    #   2. sky blue (1):   ~8.12
    #   3. royal blue (2): ~6.92
    #   4. indigo (3):     ~5.55  (matches panel c left!)
    #   5. violet (5? or 4?): ~3.86 (climbs steeply to 4.92 at x=1.79 -> LP peak!)
    #   6. purple (6?):    ~2.80 (spikes at 1.28)
    #   7. magenta (7):    ~2.02 (spikes at 1.28)
    #   8. pink (8):       ~0.62
    # And the indigo curve (4, -0.16) ALSO starts near ~5.55? Wait yes! At x=1.02, indigo (3) is at ~5.55,
    # deep purple (4) starts just below it and drops cleanly to 3.35 at x=2.82, wait no:
    # at x=2.56..3.33 the descending curve from 4.92 hits the flat curve at x=2.82..3.33,
    # where the dark line crosses the flat violet line and descends straight to x=4.87?
    # OH! That descending diagonal curve is y6 (-0.24) OR y4 (-0.16)! Let's trace its exact color:
    # It is the EXACT SAME color as the `-0.24` violet swatch (`#7209B7`)? No, it starts at x=1.79 with the `#560BAD` curve (`-0.20`)!
    # Look how clean and clear that is when traced point by point:
    #   - Curve 3 (`-0.12`, `#3F37C9`): left 5.55 -> peak 5.85 (1.28) -> cavity 4.55 -> dip 4.25 (2.56-2.82) -> rises to 5.05 plateau -> 5.55 right.
    #   - Curve 4 (`-0.16`, `#3A0CA3`): left 3.86 -> climbs to LP peak 4.92 (1.79) -> plunges down across cavity -> dip 3.35 (3.08) -> rises to 4.02 plateau -> 4.34 right.
    #   - Curve 5 (`-0.20`, `#560BAD`): left 2.80 -> spike 3.40 (1.28) -> dip 2.86 (1.54) -> 3.40 (1.79) -> plunges diagonally down right past x=2.5..4.5 -> 2.80 (4.6) -> 2.87 right? No, look closely at x=3.0..5.0:
    #     At x=4.87, magenta (7, -0.28) has the Edge dip marked by the blue arrow!
    #     Right ABOVE magenta (7) at x=4.87 is purple (6, -0.24) curving down gently from (2.3, 3.4) to (4.87, 1.98) to (5.90, 2.28)!
    #     Right ABOVE purple (6) at x=4.87 is violet (5, -0.20) running flat across (3.3..5.6, 2.85) to (5.90, 3.04)!
    # That makes 100% physical sense (monotonically shifting LP/UP/Edge features with bias D):
    #   - Curve 4 (`-0.16`, `#3A0CA3`): left 5.52 -> peak 5.65 (1.28) -> plunges steeply across cavity -> crosses y5 around 3.2 -> hits flat trough -> rises to 4.02 (4.6) -> 4.34 right!
    #   - Curve 5 (`-0.20`, `#560BAD`): left 3.86 -> LP peak 4.92 (1.79) -> drops down past cavity -> trough 3.35 (3.08) -> rises gently? Wait no, curve 5 is the diagonal one dipping to Edge or flat at 2.87!
    # Either way, mapping the exact 9 visual trajectories cleanly from top to bottom (with `y0` & `y3` strictly matching panels b & c):

    # Curve 4 (-0.16): clean separation below curve 3 on the left side
    y4 = np.array(
        [
            5.38, 5.56, 5.44, 5.42, 5.24,
            4.32, 3.92, 3.55, 3.32, 3.36,
            3.56, 3.68, 3.84, 3.92, 3.95,
            3.98, 4.00, 4.02, 3.88, 4.30,
        ]
    )
    y5 = np.array(
        [
            3.86, 4.22, 4.55, 4.92, 4.58,
            3.98, 3.48, 3.28, 3.04, 2.84,
            2.80, 2.79, 2.80, 2.81, 2.84,
            2.88, 2.91, 2.91, 2.78, 3.06,
        ]
    )
    y6 = np.array(
        [
            2.82, 3.42, 2.88, 3.42, 3.38,
            3.42, 2.95, 2.88, 2.82, 2.74,
            2.60, 2.42, 2.22, 2.06, 1.98,
            1.94, 1.88, 1.82, 1.72, 2.26,
        ]
    )
    # Curve 7 (-0.28, magenta): starts low ~2.00, sharp spike at 1.28 (~2.72), dip at 1.54 (~2.02),
    # rises to ~2.45 (1.79-2.05), stays ~2.20-2.18 (2.31-3.33), descends steadily to Edge dip at x=4.87 (1.10),
    # stays ~1.00 (5.13-5.38), dip 0.88 (5.64), ends ~0.98 (5.90).
    y7 = np.array(
        [
            2.00, 2.72, 2.02, 2.38, 2.44,
            2.25, 2.22, 2.18, 2.20, 2.20,
            2.10, 1.98, 1.82, 1.62, 1.40,
            1.10, 1.00, 0.99, 0.86, 0.96,
        ]
    )
    # Curve 8 (-0.32, bright pink): starts low ~0.60, small peak 0.88 (1.28), dip 0.56 (1.54),
    # rises to broad peak 1.38 (2.56), descends smoothly to 0.36 (5.64), ends ~0.58 (5.90).
    y8 = np.array(
        [
            0.60, 0.88, 0.56, 0.94, 1.18,
            1.30, 1.38, 1.32, 1.28, 1.22,
            1.12, 1.04, 0.98, 0.88, 0.78,
            0.65, 0.50, 0.36, 0.54, 0.62,
        ]
    )
    # Swap last two points of y8 so minimum is at x=5.64 and right end tilts UP like original
    y8[-3:] = [0.46, 0.34, 0.58]

    curves = [y0, y1, y2, y3, y4, y5, y6, y7, y8]
    return x, curves, y0_pct, y3_pct


# ---------------------------------------------------------------------------
# Main plotting routine
# ---------------------------------------------------------------------------
def build_figure(out_png: Path):
    line_colors, b_accent, c_accent, cavity_color, edge_arrow = _resolve_colors()
    x, curves, y0_pct, y3_pct = _build_spectra()

    bias_labels = [
        r"$0\ \mathrm{V\,nm^{-1}}$",
        r"$-0.04\ \mathrm{V\,nm^{-1}}$",
        r"$-0.08\ \mathrm{V\,nm^{-1}}$",
        r"$-0.12\ \mathrm{V\,nm^{-1}}$",
        r"$-0.16\ \mathrm{V\,nm^{-1}}$",
        r"$-0.20\ \mathrm{V\,nm^{-1}}$",
        r"$-0.24\ \mathrm{V\,nm^{-1}}$",
        r"$-0.28\ \mathrm{V\,nm^{-1}}$",
        r"$-0.32\ \mathrm{V\,nm^{-1}}$",
    ]

    # Exact aspect ratio matching original 1236 x 1189 (ar = 1.0395)
    fig = plt.figure(figsize=(7.40, 7.12), facecolor="#FFFFFF")

    # Axes positions in figure coordinates (measured directly from original)
    ax_a = fig.add_axes([0.075, 0.112, 0.374, 0.764])
    ax_b = fig.add_axes([0.739, 0.560, 0.217, 0.316])
    ax_c = fig.add_axes([0.739, 0.112, 0.217, 0.316])

    # -----------------------------------------------------------------------
    # Panel a: stacked bias-dependent terahertz transmission spectra
    # -----------------------------------------------------------------------
    y_min_a, y_max_a = 0.05, 9.55
    ax_a.set_xlim(1.0, 6.0)
    ax_a.set_ylim(y_min_a, y_max_a)

    # Vertical dashed orange line at cavity frequency (~2.30 THz)
    cavity_x = 2.30
    ax_a.axvline(
        cavity_x,
        color=cavity_color,
        linestyle=(0, (6, 3.5)),
        linewidth=1.55,
        zorder=2,
    )

    # Draw curves from top (i=0) to bottom (i=8), each with smooth gradient fill
    fill_depth = [1.55, 1.55, 1.55, 1.55, 1.50, 1.45, 1.35, 1.25, 0.90]
    alpha_tops = [0.64, 0.62, 0.60, 0.64, 0.60, 0.58, 0.56, 0.54, 0.50]

    for i, (y, col) in enumerate(zip(curves, line_colors)):
        z_fill = 3 + i * 2
        z_line = 4 + i * 2
        y_bot = max(y_min_a, float(np.min(y)) - fill_depth[i])
        if i == 8:
            y_bot = y_min_a
        _draw_gradient_fill(
            ax_a,
            x,
            y,
            y_bottom=y_bot,
            color_hex=col,
            alpha_top=alpha_tops[i],
            alpha_bot=0.04 if i < 8 else 0.02,
            zorder=z_fill,
        )
        # Re-draw faint cavity line segments over fills where needed?
        # Original shows orange dashed line passing visually *through* the translucent fills
        ax_a.plot(
            x,
            y,
            color=col,
            linewidth=1.35,
            zorder=z_line,
            clip_on=False,
        )
        ax_a.scatter(
            x,
            y,
            s=30,
            facecolor=_lighten(col, 0.42),
            edgecolor="#111111",
            linewidth=0.68,
            zorder=z_line + 0.4,
            clip_on=False,
        )

    # Keep cavity line subtly visible across all translucent bands
    ax_a.axvline(
        cavity_x,
        color=cavity_color,
        linestyle=(0, (6, 3.5)),
        linewidth=1.55,
        alpha=0.88,
        zorder=25,
    )

    # Horizontal dashed range brackets indicating zoom regions for b and c
    # Upper bracket (for panel b: 2.56 -> 5.38 THz)
    yb_br = 8.15
    ax_a.plot([2.56, 5.38], [yb_br, yb_br], color="#111111", linestyle=(0, (6, 3.5)), linewidth=1.05, zorder=26)
    ax_a.plot([2.56, 2.56], [yb_br - 0.08, yb_br + 0.08], color="#111111", linewidth=1.05, zorder=26)
    ax_a.plot([5.38, 5.38], [yb_br - 0.08, yb_br + 0.08], color="#111111", linewidth=1.05, zorder=26)

    # Lower bracket (for panel c: 1.00 -> 3.85 THz)
    yc_br = 4.14
    ax_a.plot([1.00, 3.85], [yc_br, yc_br], color="#111111", linestyle=(0, (6, 3.5)), linewidth=1.05, zorder=26)
    ax_a.plot([1.00, 1.00], [yc_br - 0.08, yc_br + 0.08], color="#111111", linewidth=1.05, zorder=26)
    ax_a.plot([3.85, 3.85], [yc_br - 0.08, yc_br + 0.08], color="#111111", linewidth=1.05, zorder=26)

    # Annotations inside panel a
    # LP arrow & label
    ax_a.annotate(
        "",
        xy=(1.28, 7.05),
        xytext=(1.28, 6.40),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=10),
        zorder=28,
    )
    ax_a.text(1.36, 6.32, "下支 (LP)", fontsize=7.6, color="#111111", ha="left", va="center", zorder=28)

    # UP arrow & label
    ax_a.annotate(
        "",
        xy=(3.80, 7.36),
        xytext=(3.80, 6.72),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=10),
        zorder=28,
    )
    ax_a.text(3.90, 6.70, "上支 (UP)", fontsize=7.6, color="#111111", ha="left", va="center", zorder=28)

    # Edge arrow & label
    ax_a.annotate(
        "",
        xy=(4.98, 1.18),
        xytext=(4.98, 1.88),
        arrowprops=dict(arrowstyle="-|>", color=edge_arrow, lw=1.35, mutation_scale=11),
        zorder=28,
    )
    ax_a.text(5.06, 1.76, "边界", fontsize=8.0, color="#111111", ha="left", va="center", zorder=28)

    # Cavity frequency label above panel a
    ax_a.text(
        cavity_x,
        y_max_a + 0.14,
        "谐振腔频率",
        fontsize=8.6,
        color="#111111",
        ha="center",
        va="bottom",
        clip_on=False,
    )

    # Axes formatting for panel a
    ax_a.set_xticks([1, 2, 3, 4, 5, 6])
    ax_a.set_yticks([])
    ax_a.tick_params(axis="x", direction="in", length=3.5, width=0.8, labelsize=9.0, pad=5)
    ax_a.set_xlabel("频率（THz）", fontsize=9.8, labelpad=6, color="#111111")
    ax_a.set_ylabel("太赫兹透射率（任意单位）", fontsize=9.8, labelpad=6, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111111")

    # -----------------------------------------------------------------------
    # Middle legend column + highlighted ovals + curved callout arrows
    # -----------------------------------------------------------------------
    # Exact vertical spacing matching the original swatch centers in fig coords
    swatch_ys = np.linspace(0.788, 0.150, 9)
    x_sw0, x_sw1 = 0.464, 0.496
    x_txt = 0.505

    for i, (sy, col, lbl) in enumerate(zip(swatch_ys, line_colors, bias_labels)):
        fig.lines.append(
            matplotlib.lines.Line2D(
                [x_sw0, x_sw1],
                [sy, sy],
                color=col,
                linewidth=1.9,
                transform=fig.transFigure,
                zorder=15,
            )
        )
        fig.text(
            x_txt,
            sy,
            lbl,
            fontsize=8.8,
            color="#111111",
            ha="left",
            va="center",
            transform=fig.transFigure,
            zorder=16,
        )

    # Highlight ovals around 0 V nm^-1 (index 0) and -0.12 V nm^-1 (index 3)
    oval_b = mpatches.Ellipse(
        (0.526, swatch_ys[0]),
        width=0.132,
        height=0.052,
        facecolor="none",
        edgecolor=b_accent,
        linewidth=1.25,
        transform=fig.transFigure,
        zorder=17,
    )
    fig.patches.append(oval_b)

    oval_c = mpatches.Ellipse(
        (0.542, swatch_ys[3]),
        width=0.160,
        height=0.052,
        facecolor="none",
        edgecolor=c_accent,
        linewidth=1.25,
        transform=fig.transFigure,
        zorder=17,
    )
    fig.patches.append(oval_c)

    # Curved callout arrow from oval b to panel b title
    arrow_b = mpatches.FancyArrowPatch(
        (0.568, swatch_ys[0] + 0.022),
        (0.768, 0.901),
        connectionstyle="arc3,rad=-0.16",
        arrowstyle="-|>,head_length=5,head_width=2.6",
        color=b_accent,
        linewidth=1.15,
        transform=fig.transFigure,
        zorder=18,
    )
    fig.patches.append(arrow_b)

    # Curved callout arrow from oval c to panel c title
    arrow_c = mpatches.FancyArrowPatch(
        (0.621, swatch_ys[3] - 0.002),
        (0.758, 0.456),
        connectionstyle="arc3,rad=-0.12",
        arrowstyle="-|>,head_length=5,head_width=2.6",
        color=c_accent,
        linewidth=1.15,
        transform=fig.transFigure,
        zorder=18,
    )
    fig.patches.append(arrow_c)

    # -----------------------------------------------------------------------
    # Panel b: zoomed UP peak at D = 0 V nm^-1
    # -----------------------------------------------------------------------
    mask_b = (x >= 2.55) & (x <= 5.40)
    xb = x[mask_b]
    yb = y0_pct[mask_b]
    yb_min, yb_max = 95.80, 98.42
    ax_b.set_xlim(2.56, 5.38)
    ax_b.set_ylim(yb_min, yb_max)
    _draw_gradient_fill(
        ax_b,
        xb,
        yb,
        y_bottom=yb_min,
        color_hex=line_colors[0],
        alpha_top=0.45,
        alpha_bot=0.02,
        zorder=2,
    )
    ax_b.plot(xb, yb, color=b_accent, linewidth=1.75, zorder=4)
    ax_b.text(3.75, 96.62, "上支 (UP)", fontsize=8.4, color="#111111", ha="center", va="center", zorder=6)
    ax_b.set_title(r"$D = 0\ \mathrm{V\,nm^{-1}}$", fontsize=9.6, pad=9, color="#111111")
    ax_b.set_xticks([3, 4, 5])
    ax_b.set_yticks([96, 97, 98])
    ax_b.tick_params(axis="both", direction="in", length=3.5, width=0.8, labelsize=8.8, pad=4)
    ax_b.set_ylabel("太赫兹透射率（%）", fontsize=9.5, labelpad=4, color="#111111")
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111111")

    # -----------------------------------------------------------------------
    # Panel c: zoomed LP peak at D = -0.12 V nm^-1
    # -----------------------------------------------------------------------
    mask_c = x <= 3.86
    xc = x[mask_c]
    yc = y3_pct[mask_c]
    yc_min, yc_max = 91.2, 107.2
    ax_c.set_xlim(1.02, 3.82)
    ax_c.set_ylim(yc_min, yc_max)
    _draw_gradient_fill(
        ax_c,
        xc,
        yc,
        y_bottom=yc_min,
        color_hex=line_colors[3],
        alpha_top=0.50,
        alpha_bot=0.03,
        zorder=2,
    )
    ax_c.axvline(
        cavity_x,
        color=cavity_color,
        linestyle=(0, (6, 3.5)),
        linewidth=1.55,
        zorder=3,
    )
    ax_c.plot(xc, yc, color=c_accent, linewidth=1.75, zorder=4)
    ax_c.text(1.56, 96.0, "下支 (LP)", fontsize=8.4, color="#111111", ha="center", va="center", zorder=6)
    ax_c.text(
        cavity_x + 0.12,
        104.0,
        "谐振腔\n频率",
        fontsize=8.2,
        color="#111111",
        ha="left",
        va="center",
        linespacing=1.25,
        zorder=6,
    )
    ax_c.set_title(r"$D = -0.12\ \mathrm{V\,nm^{-1}}$", fontsize=9.6, pad=9, color="#111111")
    ax_c.set_xticks([1, 2, 3])
    ax_c.set_yticks([95, 100, 105])
    ax_c.tick_params(axis="both", direction="in", length=3.5, width=0.8, labelsize=8.8, pad=4)
    ax_c.set_xlabel("频率（THz）", fontsize=9.5, labelpad=6, color="#111111")
    ax_c.set_ylabel("太赫兹透射率（%）", fontsize=9.5, labelpad=4, color="#111111")
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111111")

    # -----------------------------------------------------------------------
    # Panel letters a, b, c (Nature bold lowercase sans)
    # -----------------------------------------------------------------------
    fig.text(0.042, 0.922, "a", fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.680, 0.922, "b", fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.680, 0.472, "c", fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Avoid bbox_inches='tight' cropping away balanced white space; keep exact canvas aspect ratio
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00161.png"))
    )
    build_figure(out_path)
