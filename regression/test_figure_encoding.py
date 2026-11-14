# -*- coding: utf-8 -*-
"""Advisories for axis encodings that the atlas applicability table cannot see."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILL = PROJECT / "skills" / "research-figures"
for path in (str(PROJECT), str(SKILL), str(SKILL / "atlas")):
    if path not in sys.path:
        sys.path.insert(0, path)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from director.figure_encoding import issues  # noqa: E402


class FigureEncodingTests(unittest.TestCase):
    def _figure(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        return fig, ax

    def test_log_scale_bars_are_flagged(self):
        fig, ax = self._figure()
        ax.bar([1, 2, 3], [1.0, 10.0, 100.0])
        ax.set_yscale("log")
        messages = issues(fig)
        self.assertTrue(any("对数轴" in message for message in messages), messages)

    def test_log_scale_lines_are_not_flagged(self):
        fig, ax = self._figure()
        ax.plot([1, 2, 3], [1.0, 10.0, 100.0])
        ax.set_yscale("log")
        self.assertEqual(issues(fig), [])

    def test_linear_bars_are_not_flagged(self):
        fig, ax = self._figure()
        ax.bar([1, 2, 3], [1.0, 2.0, 3.0])
        self.assertEqual(issues(fig), [])

    def test_colorbar_clipping_is_flagged(self):
        fig, ax = self._figure()
        image = ax.imshow(np.array([[0.0, 1.0], [2.0, 10.0]]), vmin=0.0, vmax=2.0)
        fig.colorbar(image, ax=ax, label="D / (m²/s)")
        messages = issues(fig)
        self.assertTrue(any("色标范围" in message for message in messages), messages)

    def test_colorbar_covering_data_is_not_flagged(self):
        fig, ax = self._figure()
        image = ax.imshow(np.array([[0.0, 1.0], [2.0, 10.0]]), vmin=0.0, vmax=10.0)
        fig.colorbar(image, ax=ax, label="D / (m²/s)")
        self.assertEqual(issues(fig), [])

    def test_boundary_norm_is_not_compared_as_linear_clim(self):
        from matplotlib.colors import BoundaryNorm
        fig, ax = self._figure()
        norm = BoundaryNorm([0.0, 1.0, 2.0], ncolors=2)
        image = ax.imshow(np.array([[0.0, 2.0], [1.0, 2.0]]), norm=norm)
        fig.colorbar(image, ax=ax)
        self.assertEqual(issues(fig), [])


if __name__ == "__main__":
    unittest.main()
