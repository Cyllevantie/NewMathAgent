# -*- coding: utf-8 -*-
"""
d00260: Nature-style 2x4 faceted UMAP multi-stage evolution scatter plot.
All biological terms desensitized and translated into clean Chinese system-state labels.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Default exact colors sampled from reference figure
DEFAULT_COLORS = {
    "iN": "#02BD68",     # 稳态 (emerald green)
    "aNSC": "#F5776E",   # 活态 (coral salmon)
    "IP": "#02BCC9",     # 过渡 (cyan turquoise)
    "RGP": "#FE69CA",    # 源态 (hot pink magenta)
    "Oligo": "#C47CFB",  # 辅态 (lavender purple)
    "Astro": "#BA8C00",  # 聚态 (ochre gold-brown)
    "CR": "#7FA200",     # 先导 (olive green)
    "OBNB": "#0098FF",   # 侧支 (bright azure blue)
}

LABEL_MAP = {
    "iN": "稳态",
    "aNSC": "活态",
    "IP": "过渡",
    "RGP": "源态",
    "Oligo": "辅态",
    "Astro": "聚态",
    "CR": "先导",
    "OBNB": "侧支",
}

STATE_ORDER = ["iN", "aNSC", "IP", "RGP", "Oligo", "Astro", "CR", "OBNB"]


def _resolve_colors():
    """Return color dict; switch to NMA palette/cmap when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < len(STATE_ORDER):
            pal = [pal[i % len(pal)] for i in range(len(STATE_ORDER))]
        return {k: pal[i] for i, k in enumerate(STATE_ORDER)}
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.08, 0.94, len(STATE_ORDER))
        return {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(STATE_ORDER, vals)}
    return dict(DEFAULT_COLORS)


def _blob(rng, n, cx, cy, sx, sy, angle=0.0):
    """Generate a rotated 2D Gaussian point cloud."""
    if n <= 0:
        return np.empty((0, 2))
    pts = rng.normal(size=(n, 2)) * np.array([sx, sy])
    if angle != 0.0:
        c, s = np.cos(angle), np.sin(angle)
        pts = pts @ np.array([[c, s], [-s, c]])
    pts[:, 0] += cx
    pts[:, 1] += cy
    return pts


def _arc(rng, n, cx, cy, rx, ry, theta0, theta1, noise_x=0.18, noise_y=0.18):
    """Generate points distributed along an elliptical arc."""
    if n <= 0:
        return np.empty((0, 2))
    th = rng.uniform(theta0, theta1, size=n)
    x = cx + rx * np.cos(th) + rng.normal(0, noise_x, size=n)
    y = cy + ry * np.sin(th) + rng.normal(0, noise_y, size=n)
    return np.column_stack([x, y])


def _curve_band(rng, p0, p1, p2, n, spread=0.22):
    """Quadratic Bezier band for natural UMAP trajectories."""
    if n <= 0:
        return np.empty((0, 2))
    t = rng.uniform(0.0, 1.0, size=(n, 1))
    base = (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)
    return base + rng.normal(0, spread, size=(n, 2))


def _concat(parts):
    valid = [p for p in parts if len(p) > 0]
    return np.vstack(valid) if valid else np.empty((0, 2))


def _generate_stage_data(seed=260):
    """Synthesize realistic multi-stage 2D UMAP point clouds matching reference topology."""
    rng = np.random.default_rng(seed)
    stages = {}

    # Shared visual space: x in [0, 10], y in [0, 10]
    # ------------------------------------------------------------------
    # Row 0, Col 0: 阶段8 (D8)
    # ------------------------------------------------------------------
    rgp_d8 = _concat([
        _blob(rng, 420, 5.05, 8.15, 0.30, 0.34, angle=0.35),
        _blob(rng, 220, 5.30, 7.65, 0.20, 0.25, angle=0.45),
        _blob(rng, 110, 4.78, 8.48, 0.18, 0.18, angle=-0.15),
        np.array([[6.25, 6.22]]),
    ])
    cr_d8 = _concat([
        _blob(rng, 180, 4.20, 7.62, 0.22, 0.16, angle=-0.30),
        _blob(rng, 70, 3.85, 7.45, 0.12, 0.09, angle=0.10),
    ])
    ip_d8 = np.array([[5.45, 4.95]])
    ansc_d8 = np.array([[6.12, 3.12]])
    stages["D8"] = {"RGP": rgp_d8, "CR": cr_d8, "IP": ip_d8, "aNSC": ansc_d8}

    # ------------------------------------------------------------------
    # Row 0, Col 1: 阶段13 (D13)
    # ------------------------------------------------------------------
    in_d13 = _concat([
        _curve_band(rng, [1.85, 7.05], [2.75, 5.88], [3.95, 4.72], 700, spread=0.20),
        _blob(rng, 260, 2.75, 5.95, 0.32, 0.30, angle=-0.55),
        _blob(rng, 140, 3.45, 5.25, 0.24, 0.22, angle=-0.40),
        _curve_band(rng, [0.35, 6.55], [1.45, 6.85], [2.40, 6.25], 38, spread=0.25),
    ])
    ip_d13 = _concat([
        _blob(rng, 680, 5.45, 5.32, 0.48, 0.46, angle=0.08),
        _arc(rng, 520, 5.45, 5.38, 0.64, 0.78, -0.3, 3.3, noise_x=0.13, noise_y=0.13),
        _curve_band(rng, [3.65, 4.95], [4.35, 4.25], [5.40, 4.15], 280, spread=0.16),
    ])
    rgp_d13 = _concat([
        _blob(rng, 680, 7.22, 5.35, 0.42, 0.74, angle=-0.08),
        _arc(rng, 340, 6.95, 5.35, 0.56, 0.86, -1.2, 1.4, noise_x=0.12, noise_y=0.12),
        _blob(rng, 140, 6.72, 3.95, 0.20, 0.24, angle=0.10),
        np.array([[4.65, 8.62], [5.05, 8.32], [5.72, 7.62]]),
    ])
    ansc_d13 = _concat([
        _blob(rng, 280, 4.05, 3.85, 0.36, 0.17, angle=-0.12),
        _blob(rng, 140, 3.50, 3.62, 0.22, 0.13, angle=0.08),
        _curve_band(rng, [6.72, 4.15], [6.62, 3.05], [6.08, 1.78], 190, spread=0.11),
        _blob(rng, 55, 6.24, 2.30, 0.13, 0.22, angle=0.15),
        np.array([[5.65, 7.88]]),
    ])
    astro_d13 = _blob(rng, 28, 6.06, 1.50, 0.06, 0.08)
    cr_d13 = np.array([[4.65, 7.75], [5.12, 7.72], [5.55, 7.76], [4.05, 7.80]])
    stages["D13"] = {"iN": in_d13, "IP": ip_d13, "RGP": rgp_d13, "aNSC": ansc_d13, "Astro": astro_d13, "CR": cr_d13}

    # ------------------------------------------------------------------
    # Row 0, Col 2: 阶段20 (D20)
    # ------------------------------------------------------------------
    in_d20 = _concat([
        _blob(rng, 980, 1.98, 5.95, 0.68, 0.48, angle=-0.12),
        _blob(rng, 580, 3.05, 5.38, 0.48, 0.34, angle=-0.30),
        _curve_band(rng, [2.75, 5.25], [3.78, 4.75], [4.68, 4.58], 340, spread=0.16),
        _blob(rng, 160, 2.48, 4.68, 0.30, 0.12, angle=-0.03),
        _blob(rng, 80, 1.28, 5.45, 0.24, 0.16, angle=0.10),
    ])
    ip_d20 = _concat([
        _curve_band(rng, [4.60, 4.48], [5.30, 4.65], [6.00, 5.02], 280, spread=0.15),
        _arc(rng, 380, 6.72, 5.55, 0.78, 0.80, 0.15, 2.75, noise_x=0.12, noise_y=0.12),
        _blob(rng, 210, 6.08, 4.75, 0.34, 0.24, angle=0.18),
        _blob(rng, 95, 7.35, 5.82, 0.20, 0.22),
        np.array([[5.45, 8.05]]),
    ])
    rgp_d20 = _concat([
        _arc(rng, 160, 7.15, 5.25, 1.02, 1.00, -0.55, 1.45, noise_x=0.14, noise_y=0.14),
        _blob(rng, 85, 7.90, 4.65, 0.24, 0.35, angle=-0.18),
        _blob(rng, 55, 6.78, 6.08, 0.30, 0.18, angle=-0.08),
        _curve_band(rng, [7.95, 4.35], [8.52, 4.65], [8.92, 5.08], 35, spread=0.09),
    ])
    ansc_d20 = _concat([
        _blob(rng, 680, 6.02, 3.22, 0.74, 0.50, angle=0.04),
        _blob(rng, 380, 5.30, 3.68, 0.56, 0.30, angle=-0.08),
        _blob(rng, 320, 7.05, 3.72, 0.46, 0.28, angle=0.12),
        _blob(rng, 200, 5.65, 2.15, 0.38, 0.26, angle=-0.08),
        _blob(rng, 150, 7.28, 2.65, 0.34, 0.28, angle=0.16),
    ])
    obnb_d20 = _concat([
        _blob(rng, 110, 4.62, 3.42, 0.18, 0.15, angle=-0.12),
        _blob(rng, 35, 5.05, 3.48, 0.11, 0.11),
    ])
    cr_d20 = _concat([
        _blob(rng, 42, 4.10, 4.10, 0.14, 0.11),
        np.array([[5.42, 7.92]]),
    ])
    oligo_d20 = _concat([
        _curve_band(rng, [4.35, 3.55], [4.18, 2.45], [4.35, 1.38], 320, spread=0.17),
        _blob(rng, 340, 4.30, 1.15, 0.42, 0.30, angle=0.08),
        _blob(rng, 110, 4.82, 1.65, 0.22, 0.20),
    ])
    astro_d20 = _concat([
        _blob(rng, 420, 7.08, 1.22, 0.32, 0.34, angle=0.08),
        _blob(rng, 240, 7.25, 1.85, 0.25, 0.24, angle=-0.12),
        _blob(rng, 100, 6.72, 0.78, 0.22, 0.14),
    ])
    stages["D20"] = {
        "iN": in_d20, "IP": ip_d20, "RGP": rgp_d20, "aNSC": ansc_d20,
        "OBNB": obnb_d20, "CR": cr_d20, "Oligo": oligo_d20, "Astro": astro_d20,
    }

    # ------------------------------------------------------------------
    # Row 0, Col 3: 阶段25 (D25)
    # ------------------------------------------------------------------
    in_d25 = _concat([
        _blob(rng, 880, 1.92, 5.98, 0.64, 0.46, angle=-0.12),
        _blob(rng, 520, 3.02, 5.38, 0.45, 0.32, angle=-0.30),
        _curve_band(rng, [2.75, 5.25], [3.68, 4.76], [4.58, 4.62], 270, spread=0.15),
        _blob(rng, 145, 2.40, 4.65, 0.30, 0.12, angle=-0.04),
    ])
    ip_d25 = _concat([
        _curve_band(rng, [4.65, 4.45], [5.45, 4.62], [6.18, 4.88], 105, spread=0.14),
        _arc(rng, 150, 6.72, 5.45, 0.76, 0.80, 0.35, 2.55, noise_x=0.13, noise_y=0.13),
        _blob(rng, 65, 7.15, 4.95, 0.22, 0.24),
    ])
    rgp_d25 = _concat([
        _arc(rng, 65, 7.25, 5.15, 1.10, 0.86, -0.55, 0.85, noise_x=0.15, noise_y=0.15),
        _curve_band(rng, [7.95, 4.25], [8.80, 4.62], [9.25, 5.02], 38, spread=0.09),
        np.array([[6.12, 8.62]]),
    ])
    obnb_d25 = _concat([
        _blob(rng, 340, 2.75, 3.55, 0.40, 0.24, angle=-0.06),
        _blob(rng, 105, 3.38, 3.65, 0.20, 0.15),
        _blob(rng, 85, 4.68, 3.50, 0.18, 0.13),
    ])
    cr_d25 = _blob(rng, 34, 4.08, 4.05, 0.14, 0.11)
    ansc_d25 = _concat([
        _blob(rng, 680, 6.08, 3.15, 0.74, 0.50, angle=0.04),
        _blob(rng, 360, 5.30, 3.62, 0.54, 0.28, angle=-0.08),
        _blob(rng, 300, 7.08, 3.62, 0.48, 0.28, angle=0.12),
        _blob(rng, 220, 5.75, 2.15, 0.36, 0.28, angle=-0.06),
        _blob(rng, 150, 7.32, 2.55, 0.32, 0.26, angle=0.16),
    ])
    oligo_d25 = _concat([
        _curve_band(rng, [4.35, 3.55], [4.18, 2.40], [4.32, 1.38], 300, spread=0.16),
        _blob(rng, 440, 4.25, 1.12, 0.45, 0.32, angle=0.06),
        _blob(rng, 130, 4.80, 1.62, 0.24, 0.22),
    ])
    astro_d25 = _concat([
        _blob(rng, 450, 7.12, 1.20, 0.34, 0.34, angle=0.06),
        _blob(rng, 250, 7.30, 1.85, 0.26, 0.24, angle=-0.10),
        _blob(rng, 120, 6.76, 0.76, 0.22, 0.14),
    ])
    stages["D25"] = {
        "iN": in_d25, "IP": ip_d25, "RGP": rgp_d25, "aNSC": ansc_d25,
        "OBNB": obnb_d25, "CR": cr_d25, "Oligo": oligo_d25, "Astro": astro_d25,
    }

    # ------------------------------------------------------------------
    # Row 1, Col 0: 基准10 (E10)
    # ------------------------------------------------------------------
    rgp_e10 = _concat([
        _blob(rng, 400, 4.95, 8.18, 0.34, 0.32, angle=0.25),
        _blob(rng, 200, 5.22, 7.65, 0.22, 0.25, angle=0.40),
        _blob(rng, 105, 4.55, 8.42, 0.19, 0.18, angle=-0.15),
    ])
    cr_e10 = _concat([
        _blob(rng, 200, 4.12, 7.50, 0.27, 0.19, angle=-0.30),
        _blob(rng, 95, 3.35, 7.18, 0.19, 0.12, angle=-0.10),
        np.array([[3.78, 3.16]]),
    ])
    ansc_e10 = _concat([
        _blob(rng, 28, 4.35, 7.12, 0.11, 0.08),
        np.array([[3.95, 3.12], [4.08, 3.18]]),
    ])
    stages["E10"] = {"RGP": rgp_e10, "CR": cr_e10, "aNSC": ansc_e10}

    # ------------------------------------------------------------------
    # Row 1, Col 1: 基准13 (E13)
    # ------------------------------------------------------------------
    in_e13 = _concat([
        _curve_band(rng, [1.82, 7.08], [2.78, 5.90], [3.98, 4.72], 660, spread=0.20),
        _blob(rng, 240, 2.78, 5.95, 0.32, 0.28, angle=-0.52),
        _blob(rng, 130, 3.45, 5.25, 0.23, 0.21, angle=-0.40),
        _curve_band(rng, [0.30, 6.52], [1.40, 6.85], [2.40, 6.28], 40, spread=0.26),
    ])
    ip_e13 = _concat([
        _blob(rng, 640, 5.45, 5.30, 0.48, 0.45, angle=0.08),
        _arc(rng, 490, 5.45, 5.35, 0.64, 0.78, -0.3, 3.3, noise_x=0.13, noise_y=0.13),
        _curve_band(rng, [3.68, 4.98], [4.38, 4.25], [5.42, 4.15], 260, spread=0.16),
    ])
    rgp_e13 = _concat([
        _blob(rng, 650, 7.25, 5.32, 0.42, 0.74, angle=-0.08),
        _arc(rng, 320, 6.95, 5.32, 0.56, 0.86, -1.2, 1.4, noise_x=0.12, noise_y=0.12),
        _blob(rng, 125, 6.72, 3.92, 0.20, 0.24, angle=0.10),
        np.array([[4.65, 8.65]]),
    ])
    ansc_e13 = _concat([
        _blob(rng, 270, 4.10, 3.85, 0.36, 0.17, angle=-0.12),
        _blob(rng, 130, 3.52, 3.62, 0.22, 0.13, angle=0.08),
        _curve_band(rng, [6.72, 4.15], [6.62, 3.05], [6.10, 1.82], 165, spread=0.12),
        _blob(rng, 52, 6.26, 2.35, 0.13, 0.20, angle=0.15),
    ])
    cr_e13 = np.array([[3.42, 7.62]])
    stages["E13"] = {"iN": in_e13, "IP": ip_e13, "RGP": rgp_e13, "aNSC": ansc_e13, "CR": cr_e13}

    # ------------------------------------------------------------------
    # Row 1, Col 2: 基准16 (E16)
    # ------------------------------------------------------------------
    in_e16 = _concat([
        _blob(rng, 640, 2.52, 5.95, 0.54, 0.44, angle=-0.22),
        _blob(rng, 360, 3.32, 5.32, 0.42, 0.32, angle=-0.30),
        _curve_band(rng, [2.75, 5.25], [3.82, 4.70], [4.72, 4.55], 260, spread=0.18),
        _curve_band(rng, [0.55, 6.78], [1.65, 7.05], [2.45, 6.55], 110, spread=0.25),
        _blob(rng, 100, 2.65, 7.08, 0.34, 0.20, angle=-0.12),
    ])
    ip_e16 = _concat([
        _curve_band(rng, [4.65, 4.42], [5.45, 4.62], [6.15, 5.02], 260, spread=0.15),
        _arc(rng, 340, 6.72, 5.52, 0.76, 0.78, 0.15, 2.65, noise_x=0.13, noise_y=0.13),
        _blob(rng, 175, 6.08, 4.72, 0.32, 0.22, angle=0.16),
    ])
    rgp_e16 = _concat([
        _arc(rng, 130, 7.15, 5.20, 1.02, 0.96, -0.55, 1.25, noise_x=0.15, noise_y=0.15),
        _blob(rng, 65, 7.88, 4.60, 0.24, 0.32, angle=-0.18),
        _curve_band(rng, [7.95, 4.25], [8.50, 4.60], [8.88, 5.00], 30, spread=0.09),
    ])
    ansc_e16 = _concat([
        _blob(rng, 520, 5.78, 3.55, 0.78, 0.34, angle=-0.04),
        _blob(rng, 300, 4.65, 3.62, 0.46, 0.24, angle=-0.12),
        _blob(rng, 240, 6.85, 3.45, 0.42, 0.28, angle=0.16),
        _blob(rng, 145, 5.55, 2.58, 0.34, 0.22, angle=0.04),
        _blob(rng, 70, 5.25, 2.00, 0.20, 0.16),
    ])
    cr_e16 = np.array([[5.45, 8.20]])
    stages["E16"] = {"iN": in_e16, "IP": ip_e16, "RGP": rgp_e16, "aNSC": ansc_e16, "CR": cr_e16}

    # ------------------------------------------------------------------
    # Row 1, Col 3: 终期1 (P1)
    # ------------------------------------------------------------------
    in_p1 = _concat([
        _blob(rng, 520, 2.52, 6.00, 0.52, 0.42, angle=-0.22),
        _blob(rng, 320, 3.28, 5.38, 0.38, 0.30, angle=-0.28),
        _curve_band(rng, [2.75, 5.25], [3.75, 4.75], [4.62, 4.58], 200, spread=0.16),
        _curve_band(rng, [0.85, 6.68], [1.75, 6.95], [2.45, 6.42], 90, spread=0.25),
        _blob(rng, 115, 2.75, 4.72, 0.25, 0.12, angle=-0.04),
    ])
    ip_p1 = _concat([
        _curve_band(rng, [4.65, 4.42], [5.45, 4.60], [6.18, 4.88], 115, spread=0.14),
        _arc(rng, 130, 6.72, 5.42, 0.74, 0.78, 0.30, 2.45, noise_x=0.13, noise_y=0.13),
        _blob(rng, 65, 7.15, 4.90, 0.22, 0.22),
    ])
    rgp_p1 = _concat([
        _arc(rng, 44, 7.20, 5.10, 1.02, 0.82, -0.50, 0.75, noise_x=0.15, noise_y=0.15),
        np.array([[6.25, 8.62]]),
    ])
    obnb_p1 = _concat([
        _blob(rng, 115, 4.68, 3.45, 0.19, 0.15, angle=-0.08),
        _blob(rng, 38, 4.28, 3.62, 0.11, 0.09),
    ])
    cr_p1 = _blob(rng, 28, 4.18, 4.10, 0.13, 0.09)
    ansc_p1 = _concat([
        _blob(rng, 720, 6.10, 3.12, 0.74, 0.50, angle=0.04),
        _blob(rng, 380, 5.32, 3.62, 0.54, 0.28, angle=-0.08),
        _blob(rng, 320, 7.08, 3.62, 0.46, 0.28, angle=0.12),
        _blob(rng, 230, 5.75, 2.15, 0.36, 0.26, angle=-0.06),
        _blob(rng, 160, 7.32, 2.55, 0.32, 0.26, angle=0.16),
    ])
    oligo_p1 = _concat([
        _curve_band(rng, [4.35, 3.55], [4.18, 2.40], [4.32, 1.38], 310, spread=0.16),
        _blob(rng, 400, 4.28, 1.12, 0.44, 0.32, angle=0.06),
        _blob(rng, 115, 4.80, 1.62, 0.22, 0.20),
    ])
    astro_p1 = _concat([
        _blob(rng, 440, 7.12, 1.20, 0.34, 0.34, angle=0.06),
        _blob(rng, 240, 7.32, 1.85, 0.26, 0.24, angle=-0.10),
        _blob(rng, 110, 6.76, 0.76, 0.22, 0.14),
    ])
    stages["P1"] = {
        "iN": in_p1, "IP": ip_p1, "RGP": rgp_p1, "aNSC": ansc_p1,
        "OBNB": obnb_p1, "CR": cr_p1, "Oligo": oligo_p1, "Astro": astro_p1,
    }

    return stages


# Label coordinates (data space [0,10] x [0,10]) tuned to match reference 1:1 with generous spacing
PANEL_LABELS = {
    "D8": [
        ("RGP", 6.95, 8.20),
        ("CR", 3.15, 7.05),
        ("IP", 6.50, 4.95),
        ("aNSC", 7.40, 3.12),
    ],
    "D13": [
        ("CR", 5.05, 7.10),
        ("iN", 2.55, 5.75),
        ("IP", 5.55, 5.05),
        ("RGP", 8.25, 4.95),
        ("aNSC", 4.55, 2.85),
        ("Astro", 7.25, 0.90),
    ],
    "D20": [
        ("iN", 1.80, 6.10),
        ("IP", 6.05, 4.95),
        ("RGP", 8.65, 5.20),
        ("CR", 3.65, 4.32),
        ("OBNB", 2.50, 3.25),
        ("aNSC", 6.45, 2.65),
        ("Oligo", 3.55, 0.85),
        ("Astro", 7.55, 0.85),
    ],
    "D25": [
        ("iN", 1.75, 6.15),
        ("IP", 6.15, 4.90),
        ("RGP", 8.65, 5.15),
        ("CR", 3.65, 4.32),
        ("OBNB", 2.45, 3.20),
        ("aNSC", 6.55, 2.60),
        ("Oligo", 3.55, 0.85),
        ("Astro", 7.65, 0.85),
    ],
    "E10": [
        ("RGP", 6.85, 8.22),
        ("CR", 4.10, 7.18),
        ("aNSC", 4.05, 6.05),
    ],
    "E13": [
        ("CR", 4.65, 7.60),
        ("iN", 2.55, 5.80),
        ("IP", 5.55, 5.00),
        ("RGP", 8.25, 4.95),
        ("aNSC", 4.60, 2.85),
    ],
    "E16": [
        ("iN", 2.25, 6.05),
        ("IP", 5.95, 4.82),
        ("RGP", 8.40, 5.05),
        ("OBNB", 3.95, 2.15),
        ("aNSC", 7.05, 2.55),
    ],
    "P1": [
        ("iN", 2.20, 6.10),
        ("IP", 6.30, 4.88),
        ("CR", 3.70, 4.25),
        ("OBNB", 2.65, 3.18),
        ("aNSC", 6.55, 2.60),
        ("Oligo", 3.60, 0.85),
        ("Astro", 7.65, 0.85),
    ],
}

# Exact draw order so top-layer clusters match reference occlusion cleanly
DRAW_ORDER = ["Oligo", "Astro", "aNSC", "OBNB", "CR", "IP", "RGP", "iN"]

PANEL_SPECS = [
    ("D8", "阶段8"),
    ("D13", "阶段13"),
    ("D20", "阶段20"),
    ("D25", "阶段25"),
    ("E10", "基准10"),
    ("E13", "基准13"),
    ("E16", "基准16"),
    ("P1", "终期1"),
]


def _draw_umap_arrows(ax):
    """Draw compact L-shaped UMAP1/UMAP2 arrow axes in the bottom-left corner."""
    x0, y0 = 1.05, 0.80
    dx, dy = 4.60, 3.00
    ax.add_patch(FancyArrowPatch(
        (x0, y0), (x0 + dx, y0),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linewidth=1.15, color="#111111", mutation_scale=1.0, zorder=10,
        clip_on=False,
    ))
    ax.add_patch(FancyArrowPatch(
        (x0, y0), (x0, y0 + dy),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        linewidth=1.15, color="#111111", mutation_scale=1.0, zorder=10,
        clip_on=False,
    ))
    ax.text(x0 + dx * 0.50, y0 - 0.55, "UMAP1", ha="center", va="top",
            fontsize=11.0, color="#111111")
    ax.text(x0 - 0.45, y0 + dy * 0.50, "UMAP2", ha="right", va="center",
            rotation=90, fontsize=11.0, color="#111111")


def build_figure():
    colors = _resolve_colors()
    stages = _generate_stage_data(seed=260)

    fig, axes = plt.subplots(2, 4, figsize=(9.37, 8.09), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.065, right=0.975, top=0.895, bottom=0.060,
                        wspace=0.02, hspace=0.14)

    # Top-left panel tag matching reference
    fig.text(0.042, 0.935, "j", fontsize=17.5, fontweight="bold",
             color="#000000", ha="left", va="center")

    for idx, (key, title_cn) in enumerate(PANEL_SPECS):
        r, c = divmod(idx, 4)
        ax = axes[r, c]
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, 10.0)
        ax.set_ylim(-0.2, 9.5)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

        ax.set_title(title_cn, fontsize=12.5, color="#111111", pad=5, fontweight="normal")

        data = stages[key]
        for st in DRAW_ORDER:
            pts = data.get(st)
            if pts is None or len(pts) == 0:
                continue
            # Slight size tuning for very sparse stages (D8/E10)
            sz = 10.5 if key in ("D8", "E10") else 8.8
            ax.scatter(
                pts[:, 0], pts[:, 1],
                s=sz, c=colors[st],
                edgecolors="none", alpha=0.98, rasterized=False, zorder=3,
            )

        for st, lx, ly in PANEL_LABELS[key]:
            ax.text(
                lx, ly, LABEL_MAP[st],
                ha="center", va="center",
                fontsize=11.0, fontweight="normal", color="#0A0A0A", zorder=12,
            )

        if c == 0:
            _draw_umap_arrows(ax)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
