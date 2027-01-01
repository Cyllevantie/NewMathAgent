# -*- coding: utf-8 -*-
import colorsys
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon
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
# Color system matching original Seurat-like rainbow hue wheel with recolor hooks
# ---------------------------------------------------------------------------
_BASE_HEX_23 = [
    "#F3766E",  # 01 coral red
    "#EA8041",  # 02 orange coral
    "#DE8E19",  # 03 amber orange
    "#CA9B00",  # 04 gold
    "#B3A400",  # 05 olive gold
    "#96AB00",  # 06 olive green
    "#73B000",  # 07 yellow green
    "#46B500",  # 08 lime green
    "#18B844",  # 09 bright green
    "#00BB6E",  # 10 emerald
    "#00BE8E",  # 11 mint teal
    "#00C0AB",  # 12 teal
    "#00BFC6",  # 13 cyan teal
    "#00B7E0",  # 14 cyan sky
    "#00ACF4",  # 15 sky blue
    "#1B9DFB",  # 16 azure blue
    "#5B8AFF",  # 17 periwinkle blue
    "#8D77FF",  # 18 indigo violet
    "#B568FA",  # 19 lavender purple
    "#D75EE8",  # 20 orchid magenta
    "#ED5BC9",  # 21 magenta pink
    "#F85FA6",  # 22 hot rose pink
    "#FC6683",  # 23 coral pink
]


def _resolve_row_colors(n_rows: int) -> list[tuple[float, float, float, float]]:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [cmap(float(v)) for v in np.linspace(0.06, 0.94, n_rows)]

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_recolor", pal, N=256)
            return [cmap(float(v)) for v in np.linspace(0.04, 0.96, n_rows)]
        if len(pal) == 1:
            return [matplotlib.colors.to_rgba(pal[0])] * n_rows

    if n_rows == len(_BASE_HEX_23):
        return [matplotlib.colors.to_rgba(c) for c in _BASE_HEX_23]
    out = []
    for i in range(n_rows):
        h = (0.015 + 0.955 * i / max(1, n_rows - 1)) % 1.0
        r, g, b = colorsys.hls_to_rgb(h, 0.57, 0.80)
        out.append((r, g, b, 1.0))
    return out


# ---------------------------------------------------------------------------
# Row/Column labels (fully Chinese localized & domain desensitized)
# ---------------------------------------------------------------------------
ROW_LABELS = [f"特征{i:02d}" for i in range(1, 24)]
COL_LABELS = [f"阶段{i}" for i in range(1, 17)]
N_ROWS = len(ROW_LABELS)
N_COLS = len(COL_LABELS)


# ---------------------------------------------------------------------------
# Violin geometry specification per cell:
#   None                        -> blank (baseline only)
#   ("s", h)                    -> thin vertical sparse outlier spike of height h
#   ("v", width, peak_y, sigma, top_h, base_w, shoulder_pos, shoulder_amp)
#       width: max half-width in data units (<= 0.44 for 1.0 col spacing)
#       peak_y: center of main distribution bulb in [0, 1]
#       sigma: vertical spread of main bulb
#       top_h: upper tail cutoff in [0, 1]
#       base_w: optional narrow base pinch/foot near y=0 (fraction of width)
#       shoulder_pos / shoulder_amp: optional secondary harmonic bump for realism
# ---------------------------------------------------------------------------
def _v(w: float, py: float, sig: float, top: float, bw: float = 0.0,
       sp: float = 0.12, sa: float = 0.0, bot: float = 0.0) -> tuple:
    return ("v", w, py, sig, top, bw, sp, sa, bot)


def _s(h: float) -> tuple:
    return ("s", h)


def _build_cell_specs() -> list[list[tuple | None]]:
    rng = np.random.default_rng(20260401)

    def spikes(heights: list[float]) -> list[tuple]:
        return [_s(h) for h in heights]

    rows: list[list[tuple | None]] = [
        # 01 (coral red)
        [_v(0.40, 0.30, 0.22, 0.94, bw=0.22, sp=0.72, sa=0.14),
         _v(0.08, 0.14, 0.10, 0.88, bw=0.12),
         _v(0.07, 0.10, 0.08, 0.68, bw=0.10),
         _s(0.44), _s(0.48), _s(0.32), _s(0.40), _s(0.50),
         _s(0.52), _s(0.54), _s(0.46), _s(0.44), _s(0.48),
         _s(0.52), _s(0.46), _s(0.40)],
        # 02 (orange coral)
        [_v(0.40, 0.56, 0.18, 0.95, bw=0.10, sp=0.22, sa=0.06, bot=0.04),
         _s(0.76), _s(0.36), _s(0.38), _s(0.34), _s(0.52),
         _s(0.40), _s(0.32), _s(0.46), _s(0.48),
         _v(0.11, 0.07, 0.06, 0.66, bw=0.28),
         _s(0.36), _s(0.30), _s(0.36), _s(0.42),
         _v(0.11, 0.06, 0.06, 0.68, bw=0.25)],
        # 03 (amber orange)
        [_v(0.41, 0.24, 0.17, 0.90, bw=0.34, sp=0.58, sa=0.08),
         _v(0.11, 0.12, 0.08, 0.82, bw=0.20),
         _s(0.34), _s(0.32), _s(0.36), _s(0.32), _s(0.38), _s(0.40),
         _s(0.42), _s(0.38), _s(0.42), _s(0.36), _s(0.34), _s(0.28), _s(0.34), _s(0.44)],
        # 04 (gold)
        [_v(0.41, 0.48, 0.17, 0.90, bw=0.12, sp=0.24, sa=0.08, bot=0.03),
         _s(0.58), _s(0.30), _s(0.36), _s(0.48), _s(0.52),
         _s(0.62), _s(0.48), _s(0.46), _s(0.44), _s(0.46), _s(0.48),
         _s(0.42), _s(0.40), _s(0.46), _s(0.44)],
        # 05 (olive gold)
        [_v(0.40, 0.50, 0.18, 0.92, bw=0.14, sp=0.26, sa=0.10, bot=0.04),
         _s(0.38), _s(0.28), _s(0.30), _s(0.40), _s(0.46),
         _s(0.50),
         _v(0.06, 0.14, 0.08, 0.62, bw=0.28),
         _v(0.08, 0.18, 0.10, 0.86, bw=0.24),
         _s(0.36), _s(0.32), _s(0.34), _s(0.30), _s(0.28), _s(0.36), _s(0.32)],
        # 06 (olive green)
        [_v(0.42, 0.38, 0.16, 0.90, bw=0.16, sp=0.66, sa=0.05),
         _v(0.13, 0.10, 0.08, 0.78, bw=0.28),
         _s(0.44), _s(0.36), _s(0.36), _s(0.44), _s(0.48), _s(0.46),
         _s(0.42), _s(0.38), _s(0.40), _s(0.36), _s(0.38), _s(0.36), _s(0.34), _s(0.34)],
        # 07 (yellow green)
        [None, None,
         _v(0.36, 0.22, 0.14, 0.94, bw=0.26, sp=0.44, sa=0.08),
         _v(0.09, 0.14, 0.08, 0.72, bw=0.22),
         _s(0.68), _s(0.76), _s(0.66), _s(0.62), _s(0.60),
         _s(0.58), _s(0.62), _s(0.60), _s(0.54), _s(0.52), _s(0.58), _s(0.56)],
        # 08 (lime green)
        [_s(0.14),
         _v(0.41, 0.30, 0.19, 0.88, bw=0.38, sp=0.58, sa=0.06),
         _v(0.43, 0.32, 0.19, 0.88, bw=0.36, sp=0.60, sa=0.08),
         _v(0.11, 0.11, 0.07, 0.66, bw=0.24),
         _v(0.08, 0.08, 0.06, 0.60, bw=0.24),
         _s(0.28), _s(0.26), _s(0.22), _s(0.26), _s(0.24),
         _s(0.28), _s(0.30), _s(0.28), _s(0.26), _s(0.28), _s(0.28)],
        # 09 (bright green)
        [_v(0.40, 0.42, 0.15, 0.88, bw=0.14, sp=0.20, sa=0.12, bot=0.03),
         _v(0.40, 0.30, 0.16, 0.82, bw=0.22, sp=0.52, sa=0.07),
         _v(0.43, 0.40, 0.16, 0.88, bw=0.18, sp=0.22, sa=0.08),
         _v(0.40, 0.26, 0.16, 0.82, bw=0.28, sp=0.50, sa=0.08),
         _v(0.23, 0.14, 0.10, 0.56, bw=0.32),
         _s(0.76), _s(0.56), _s(0.58), _s(0.54), _s(0.50),
         _s(0.48), _s(0.52), _s(0.50), _s(0.48), _s(0.46), _s(0.48)],
        # 10 (emerald)
        [_v(0.42, 0.34, 0.22, 0.88, bw=0.32, sp=0.58, sa=0.12),
         _v(0.44, 0.40, 0.22, 0.90, bw=0.26, sp=0.64, sa=0.10),
         _v(0.43, 0.38, 0.21, 0.86, bw=0.26, sp=0.58, sa=0.08),
         _v(0.41, 0.30, 0.20, 0.80, bw=0.30, sp=0.52, sa=0.08),
         _v(0.43, 0.20, 0.16, 0.68, bw=0.40, sp=0.42, sa=0.10),
         _s(0.84), _s(0.72), _s(0.68), _s(0.70), _s(0.68),
         _s(0.68), _s(0.70), _s(0.66), _s(0.64), _s(0.68), _s(0.64)],
        # 11 (mint teal)
        [_s(0.18),
         _v(0.26, 0.26, 0.16, 0.88, bw=0.28),
         _v(0.41, 0.36, 0.18, 0.88, bw=0.26, sp=0.56, sa=0.08),
         _v(0.38, 0.26, 0.17, 0.78, bw=0.30, sp=0.46, sa=0.08),
         _v(0.27, 0.18, 0.12, 0.60, bw=0.34),
         _s(0.42), _s(0.50), _s(0.46), _s(0.44), _s(0.46),
         _s(0.44), _s(0.42), _s(0.46), _s(0.44), _s(0.42), _s(0.44)],
        # 12 (teal)
        [_v(0.28, 0.22, 0.14, 0.68, bw=0.30, sp=0.42, sa=0.08),
         _v(0.43, 0.34, 0.20, 0.92, bw=0.28, sp=0.58, sa=0.10),
         _v(0.41, 0.30, 0.18, 0.82, bw=0.28, sp=0.54, sa=0.08),
         _v(0.16, 0.12, 0.09, 0.62, bw=0.30),
         _v(0.11, 0.08, 0.07, 0.48, bw=0.26),
         _s(0.34), _s(0.32), _s(0.30), _s(0.34), _s(0.32),
         _s(0.36), _s(0.32), _s(0.34), _s(0.32), _s(0.34), _s(0.30)],
        # 13 (cyan teal)
        [None,
         _v(0.15, 0.16, 0.10, 0.70, bw=0.28),
         _v(0.43, 0.20, 0.15, 0.68, bw=0.40, sp=0.38, sa=0.10),
         _v(0.23, 0.14, 0.10, 0.58, bw=0.34),
         _v(0.11, 0.08, 0.06, 0.44, bw=0.28),
         _s(0.28), _s(0.36), _s(0.38), _s(0.34), _s(0.38),
         _s(0.38), _s(0.95), _s(0.88), _s(0.96), _s(0.92), _s(0.68)],
        # 14 (cyan sky)
        [_v(0.18, 0.30, 0.16, 0.78, bw=0.24),
         _v(0.40, 0.56, 0.20, 0.94, bw=0.14, sp=0.24, sa=0.10, bot=0.04),
         _v(0.44, 0.58, 0.19, 0.94, bw=0.12, sp=0.26, sa=0.08, bot=0.04),
         _v(0.44, 0.40, 0.18, 0.80, bw=0.22, sp=0.58, sa=0.12),
         _v(0.43, 0.28, 0.17, 0.72, bw=0.30, sp=0.48, sa=0.10),
         _v(0.12, 0.34, 0.18, 0.88, bw=0.22),
         _s(0.36), _s(0.38), _s(0.36), _s(0.32),
         _s(0.34), _s(0.36), _s(0.32), _s(0.30), _s(0.34), _s(0.34)],
        # 15 (sky blue)
        [_v(0.36, 0.52, 0.16, 0.92, bw=0.12, sp=0.22, sa=0.08, bot=0.03),
         _v(0.40, 0.32, 0.18, 0.82, bw=0.24, sp=0.54, sa=0.08),
         _v(0.43, 0.34, 0.18, 0.82, bw=0.26, sp=0.56, sa=0.10),
         _v(0.39, 0.24, 0.15, 0.70, bw=0.34, sp=0.44, sa=0.08),
         _v(0.36, 0.20, 0.14, 0.66, bw=0.36, sp=0.38, sa=0.08),
         _s(0.30), _s(0.34), _s(0.32), _s(0.34), _s(0.36),
         _s(0.34), _s(0.30), _s(0.34), _s(0.32), _s(0.30), _s(0.34)],
        # 16 (azure blue)
        [_v(0.39, 0.44, 0.16, 0.88, bw=0.14, sp=0.24, sa=0.08, bot=0.03),
         _v(0.44, 0.38, 0.19, 0.84, bw=0.22, sp=0.58, sa=0.08),
         _v(0.43, 0.38, 0.18, 0.82, bw=0.22, sp=0.56, sa=0.08),
         _v(0.40, 0.30, 0.16, 0.72, bw=0.28, sp=0.48, sa=0.08),
         _v(0.39, 0.24, 0.15, 0.68, bw=0.34, sp=0.42, sa=0.08),
         _s(0.32), _s(0.30), _s(0.28), _s(0.32), _s(0.30),
         _s(0.32), _s(0.28), _s(0.32), _s(0.30), _s(0.28), _s(0.32)],
        # 17 (periwinkle blue)
        [None,
         _v(0.14, 0.18, 0.11, 0.74, bw=0.24),
         _v(0.43, 0.54, 0.19, 0.94, bw=0.14, sp=0.28, sa=0.10, bot=0.04),
         _v(0.44, 0.54, 0.19, 0.92, bw=0.14, sp=0.28, sa=0.10, bot=0.04),
         _v(0.43, 0.50, 0.19, 0.90, bw=0.16, sp=0.28, sa=0.08, bot=0.03),
         _v(0.41, 0.50, 0.18, 0.90, bw=0.14, sp=0.26, sa=0.08, bot=0.03),
         _v(0.18, 0.32, 0.16, 0.80, bw=0.24),
         _v(0.24, 0.28, 0.16, 0.76, bw=0.26),
         _v(0.15, 0.24, 0.14, 0.70, bw=0.26),
         _v(0.09, 0.18, 0.11, 0.64, bw=0.26),
         _s(0.42), _s(0.40), _s(0.38), _s(0.34), _s(0.36), _s(0.40)],
        # 18 (indigo violet)
        [_v(0.12, 0.20, 0.12, 0.68, bw=0.24),
         _v(0.40, 0.44, 0.19, 0.92, bw=0.20, sp=0.22, sa=0.08),
         _v(0.42, 0.44, 0.18, 0.88, bw=0.20, sp=0.24, sa=0.08),
         _v(0.43, 0.40, 0.18, 0.86, bw=0.22, sp=0.58, sa=0.08),
         _v(0.42, 0.40, 0.18, 0.82, bw=0.22, sp=0.56, sa=0.08),
         _v(0.33, 0.48, 0.19, 0.88, bw=0.18, sp=0.24, sa=0.08),
         _v(0.17, 0.28, 0.15, 0.78, bw=0.26),
         _v(0.22, 0.24, 0.14, 0.74, bw=0.28),
         _v(0.18, 0.20, 0.13, 0.72, bw=0.28),
         _v(0.16, 0.18, 0.12, 0.66, bw=0.28),
         _s(0.38), _s(0.36), _s(0.34), _s(0.38), _s(0.36), _s(0.38)],
        # 19 (lavender purple)
        [_v(0.39, 0.50, 0.17, 0.88, bw=0.14, sp=0.24, sa=0.08, bot=0.03),
         _v(0.43, 0.50, 0.17, 0.88, bw=0.14, sp=0.26, sa=0.08, bot=0.03),
         _v(0.44, 0.58, 0.16, 0.92, bw=0.12, sp=0.30, sa=0.08, bot=0.04),
         _v(0.44, 0.60, 0.16, 0.92, bw=0.12, sp=0.30, sa=0.08, bot=0.04),
         _v(0.43, 0.56, 0.16, 0.90, bw=0.12, sp=0.28, sa=0.08, bot=0.04),
         _v(0.41, 0.58, 0.17, 0.92, bw=0.12, sp=0.28, sa=0.08, bot=0.04),
         _v(0.44, 0.64, 0.19, 0.95, bw=0.12, sp=0.32, sa=0.12, bot=0.06),
         _v(0.43, 0.64, 0.19, 0.95, bw=0.12, sp=0.32, sa=0.12, bot=0.06),
         _v(0.42, 0.66, 0.18, 0.95, bw=0.10, sp=0.34, sa=0.12, bot=0.06),
         _v(0.31, 0.64, 0.18, 0.92, bw=0.12, sp=0.30, sa=0.10, bot=0.05),
         _s(0.68), _s(0.36), _s(0.38), _s(0.34), _s(0.36), _s(0.34)],
        # 20 (orchid magenta)
        [_v(0.38, 0.28, 0.17, 0.88, bw=0.30, sp=0.52, sa=0.08),
         _v(0.43, 0.50, 0.20, 0.92, bw=0.18, sp=0.26, sa=0.10, bot=0.04),
         _v(0.44, 0.64, 0.18, 0.95, bw=0.14, sp=0.32, sa=0.12, bot=0.05),
         _v(0.44, 0.66, 0.17, 0.95, bw=0.14, sp=0.34, sa=0.10, bot=0.05),
         _v(0.43, 0.66, 0.17, 0.92, bw=0.14, sp=0.34, sa=0.10, bot=0.05),
         _v(0.43, 0.64, 0.17, 0.92, bw=0.14, sp=0.32, sa=0.10, bot=0.05),
         _v(0.44, 0.64, 0.18, 0.92, bw=0.14, sp=0.32, sa=0.10, bot=0.05),
         _v(0.43, 0.62, 0.18, 0.92, bw=0.16, sp=0.30, sa=0.10, bot=0.05),
         _v(0.42, 0.60, 0.18, 0.92, bw=0.16, sp=0.28, sa=0.10, bot=0.04),
         _v(0.41, 0.56, 0.19, 0.90, bw=0.18, sp=0.28, sa=0.10, bot=0.04),
         _v(0.39, 0.40, 0.20, 0.82, bw=0.28, sp=0.58, sa=0.08),
         _v(0.29, 0.22, 0.14, 0.78, bw=0.34),
         _v(0.19, 0.16, 0.11, 0.62, bw=0.34),
         _v(0.15, 0.14, 0.10, 0.58, bw=0.32),
         _v(0.11, 0.12, 0.09, 0.52, bw=0.30),
         _v(0.14, 0.16, 0.11, 0.62, bw=0.30)],
        # 21 (magenta pink)
        [_v(0.19, 0.22, 0.14, 0.84, bw=0.26),
         _v(0.43, 0.48, 0.18, 0.92, bw=0.16, sp=0.24, sa=0.08, bot=0.03),
         _v(0.44, 0.50, 0.18, 0.92, bw=0.16, sp=0.26, sa=0.08, bot=0.04),
         _v(0.43, 0.44, 0.18, 0.88, bw=0.18, sp=0.24, sa=0.08, bot=0.03),
         _v(0.42, 0.36, 0.17, 0.82, bw=0.24, sp=0.56, sa=0.08),
         _v(0.43, 0.54, 0.18, 0.92, bw=0.16, sp=0.28, sa=0.08, bot=0.04),
         _v(0.30, 0.30, 0.16, 0.80, bw=0.24),
         _v(0.20, 0.22, 0.14, 0.74, bw=0.26),
         _v(0.21, 0.22, 0.14, 0.78, bw=0.26),
         _v(0.25, 0.26, 0.15, 0.82, bw=0.26),
         _v(0.29, 0.24, 0.15, 0.78, bw=0.28),
         _v(0.26, 0.22, 0.14, 0.72, bw=0.28),
         _v(0.25, 0.20, 0.13, 0.68, bw=0.30),
         _v(0.19, 0.18, 0.12, 0.64, bw=0.28),
         _v(0.15, 0.15, 0.10, 0.60, bw=0.28),
         _v(0.22, 0.24, 0.14, 0.74, bw=0.26)],
        # 22 (hot rose pink)
        [_v(0.38, 0.70, 0.16, 0.95, bw=0.10, sp=0.36, sa=0.10, bot=0.08),
         _v(0.43, 0.62, 0.17, 0.92, bw=0.14, sp=0.32, sa=0.10, bot=0.05),
         _v(0.44, 0.66, 0.16, 0.92, bw=0.12, sp=0.36, sa=0.08, bot=0.06),
         _v(0.43, 0.64, 0.16, 0.92, bw=0.12, sp=0.34, sa=0.08, bot=0.06),
         _v(0.43, 0.64, 0.16, 0.92, bw=0.12, sp=0.34, sa=0.08, bot=0.06),
         _v(0.44, 0.68, 0.15, 0.92, bw=0.12, sp=0.38, sa=0.08, bot=0.07),
         _v(0.44, 0.68, 0.15, 0.92, bw=0.12, sp=0.38, sa=0.08, bot=0.07),
         _v(0.43, 0.70, 0.15, 0.95, bw=0.10, sp=0.40, sa=0.08, bot=0.07),
         _v(0.43, 0.70, 0.15, 0.95, bw=0.10, sp=0.40, sa=0.08, bot=0.07),
         _v(0.43, 0.66, 0.16, 0.92, bw=0.12, sp=0.36, sa=0.08, bot=0.06),
         _v(0.39, 0.56, 0.18, 0.90, bw=0.16, sp=0.30, sa=0.10, bot=0.04),
         _v(0.24, 0.34, 0.24, 0.84, bw=0.32, sp=0.62, sa=0.16),
         _v(0.22, 0.32, 0.23, 0.82, bw=0.34, sp=0.58, sa=0.16),
         _v(0.11, 0.20, 0.14, 0.68, bw=0.28),
         _s(0.40), _s(0.44)],
        # 23 (coral pink)
        [None,
         _v(0.42, 0.46, 0.19, 0.92, bw=0.18, sp=0.24, sa=0.10, bot=0.04),
         _v(0.44, 0.56, 0.19, 0.94, bw=0.16, sp=0.30, sa=0.10, bot=0.05),
         _v(0.43, 0.46, 0.19, 0.90, bw=0.18, sp=0.24, sa=0.10, bot=0.04),
         _v(0.40, 0.36, 0.18, 0.84, bw=0.24, sp=0.56, sa=0.08),
         _v(0.15, 0.20, 0.13, 0.72, bw=0.26),
         _v(0.11, 0.14, 0.10, 0.64, bw=0.26),
         _s(0.42), _s(0.56), _s(0.38),
         _v(0.25, 0.24, 0.15, 0.78, bw=0.26),
         _v(0.23, 0.22, 0.14, 0.74, bw=0.26),
         _v(0.19, 0.18, 0.13, 0.70, bw=0.28),
         _v(0.14, 0.15, 0.11, 0.64, bw=0.26),
         _v(0.10, 0.12, 0.09, 0.58, bw=0.26),
         _v(0.12, 0.14, 0.10, 0.62, bw=0.26)],
    ]

    # Tiny deterministic height jitter on spikes so it looks organic
    for r in range(len(rows)):
        for c in range(len(rows[r])):
            spec = rows[r][c]
            if spec is not None and spec[0] == "s":
                h = float(np.clip(spec[1] + rng.uniform(-0.04, 0.04), 0.12, 0.96))
                rows[r][c] = ("s", h)
    return rows


def _violin_width_profile(ys: np.ndarray, peak_y: float, sig: float,
                          top_h: float, base_w: float,
                          sh_pos: float, sh_amp: float,
                          bot_y: float) -> np.ndarray:
    """Smooth symmetric density-like profile mimicking Seurat/Scanpy violins."""
    prof = np.exp(-0.5 * np.abs((ys - peak_y) / max(sig, 1e-4)) ** 2.15)
    if sh_amp > 0.0:
        prof = prof + sh_amp * np.exp(-0.5 * ((ys - sh_pos) / max(sig * 0.62, 1e-4)) ** 2)
    # Optional narrow foot near zero for zero-inflated distributions
    if base_w > 0.0:
        prof = prof + base_w * np.exp(-0.5 * (ys / 0.09) ** 2)
    # Sharp slender stem above the main bulb to represent sparse high outliers
    stem_mask = ys > peak_y
    stem = np.zeros_like(ys)
    span = max(top_h - peak_y, 0.05)
    stem[stem_mask] = 0.048 * np.clip(1.0 - (ys[stem_mask] - peak_y) / span, 0.0, 1.0) ** 0.7
    prof = np.maximum(prof, stem)
    # Smooth taper at very top
    taper = np.clip((top_h - ys) / max(0.09, top_h * 0.14), 0.0, 1.0)
    prof = prof * (taper ** 0.55)
    # Below bottom cutoff taper quickly to zero
    if bot_y > 0.0:
        low_taper = np.clip((ys - bot_y) / max(0.08, bot_y + 0.08), 0.0, 1.0)
        prof = prof * (low_taper ** 0.75)
    mx = float(np.max(prof))
    if mx > 1e-9:
        prof = prof / mx
    prof[ys > top_h] = 0.0
    if bot_y > 0.0:
        prof[ys < bot_y] = 0.0
    return prof


def build_figure() -> plt.Figure:
    fig = plt.figure(figsize=(6.31, 9.65), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock tight bounding box aspect ratio to 631:965
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], color="#FFFFFF", alpha=0.0, linewidth=0.1)
    ax_anchor.plot([0.0, 1.0], [1.0, 0.0], color="#FFFFFF", alpha=0.0, linewidth=0.1)

    left = 0.122
    right = 0.818
    bottom = 0.108
    top = 0.928
    total_h = top - bottom
    strip_h = total_h / N_ROWS
    plot_w = right - left

    row_colors = _resolve_row_colors(N_ROWS)
    specs = _build_cell_specs()

    # Panel label top-left
    fig.text(0.062, 0.960, "h", fontsize=23, fontweight="bold",
             color="#000000", ha="left", va="center")

    # Shared left vertical axis label
    fig.text(0.082, (bottom + top) * 0.5, "响应水平", fontsize=15.5,
             color="#111111", rotation=90, ha="center", va="center")

    ys_fine = np.linspace(0.0, 1.0, 160)

    for r in range(N_ROWS):
        y0 = top - (r + 1) * strip_h
        ax = fig.add_axes([left, y0, plot_w, strip_h], facecolor="#FFFFFF")
        ax.set_xlim(-0.62, N_COLS - 0.38)
        ax.set_ylim(0.0, 1.02)

        fill_rgba = row_colors[r]

        for c in range(N_COLS):
            spec = specs[r][c]
            if spec is None:
                continue
            if spec[0] == "s":
                h = spec[1]
                ax.plot([c, c], [0.0, h], color="#1A1A1A", linewidth=0.95,
                        solid_capstyle="round", zorder=3)
            else:
                _, w, py, sig, top_h, bw, sp, sa, bot_y = spec
                prof = _violin_width_profile(ys_fine, py, sig, top_h, bw, sp, sa, bot_y)
                widths = prof * min(w * 1.06, 0.455)
                # Keep nonzero mask so tip terminates cleanly at top_h
                mask = (ys_fine >= max(0.0, bot_y)) & (ys_fine <= top_h)
                ym = ys_fine[mask]
                wm = widths[mask]
                if len(ym) < 3:
                    continue
                xs_poly = np.concatenate([c - wm, (c + wm)[::-1]])
                ys_poly = np.concatenate([ym, ym[::-1]])
                poly = Polygon(
                    np.column_stack([xs_poly, ys_poly]),
                    closed=True,
                    facecolor=fill_rgba,
                    edgecolor="#1A1A1A",
                    linewidth=0.80,
                    joinstyle="round",
                    zorder=3,
                )
                ax.add_patch(poly)
                # Ensure crisp thin vertical spike tip reaching top_h
                tip_idx = np.where(wm > 0.012)[0]
                if len(tip_idx) > 0:
                    y_hi = ym[tip_idx[-1]]
                    if top_h - y_hi > 0.02:
                        ax.plot([c, c], [y_hi, top_h], color="#1A1A1A",
                                linewidth=0.80, solid_capstyle="round", zorder=2)

        # Clean boxed strip borders with zero inner ticks
        for side in ("top", "bottom", "left", "right"):
            ax.spines[side].set_visible(True)
            ax.spines[side].set_color("#111111")
            ax.spines[side].set_linewidth(0.95)

        ax.set_yticks([])
        if r == N_ROWS - 1:
            ax.set_xticks(np.arange(N_COLS))
            ax.set_xticklabels(COL_LABELS, rotation=90, fontsize=11.5, color="#111111",
                               ha="center", va="top")
            ax.tick_params(axis="x", which="both", length=3.2, width=0.95,
                           color="#111111", pad=4.0, top=False, bottom=True)
        else:
            ax.set_xticks([])
            ax.tick_params(axis="both", which="both", length=0)

        # Right-side row label aligned to strip vertical midpoint
        fig.text(right + 0.016, y0 + strip_h * 0.5, ROW_LABELS[r],
                 fontsize=12.0, color="#111111", ha="left", va="center")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
