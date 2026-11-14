# -*- coding: utf-8 -*-
"""Shared runtime for the per-figure demo scripts.

Each ``figures/<id>/figure.py`` sets ``FIGURE_DIR`` before importing this
module, so ``save()`` writes ``example.png`` into that figure's folder.
The drawing functions stay editable per folder.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

SKILL = Path(__file__).resolve().parents[1]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))
if str(SKILL / "runtime") not in sys.path:
    sys.path.insert(0, str(SKILL / "runtime"))

from atlas_runtime import studio  # noqa: E402

FIGURE_DIR = Path(os.environ.get("FIGURE_DIR") or SKILL)
ctx = studio.context(SKILL)
_VARIANT = int(os.environ.get("FIGURE_VARIANT", "0") or 0)
rng = np.random.default_rng(23 + _VARIANT)

# Shared synthetic field used by the data-figure demos.
r = np.linspace(0.0, 2.0, 64)
t = np.linspace(0.0, 60.0, 80)
Rg, Tg = np.meshgrid(r, t)
C = 0.05 + 2.5 * np.exp(-((Rg - 2.0) ** 2) / 0.55) * np.exp(-Tg / 32.0)
Tf = 20.0 + 30.0 * (1.0 - np.exp(-Tg / 12.0)) * (0.55 + 0.45 * Rg / 2.0)


def fig2d(width_mm: float = 160, height_mm: float = 100):
    return studio.canvas(ctx, width_mm=width_mm, height_mm=height_mm,
                         constrained=False)


def save(fig, name: str):
    # One canonical preview per folder; name is kept for call compatibility.
    out = FIGURE_DIR / "example.png"
    fig.savefig(out, dpi=220, facecolor="white")
    plt.close(fig)
    return out
