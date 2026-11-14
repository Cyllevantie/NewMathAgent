# -*- coding: utf-8 -*-
"""Small statistical helpers shared by the correlation / distribution figures."""
from __future__ import annotations

import math

import numpy as np


def kde_1d(values, grid):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(grid)
    std = max(float(np.std(values, ddof=1)), 1e-9)
    bandwidth = max(1.06 * std * values.size ** (-1 / 5), std * 0.16, 1e-6)
    z = (grid[:, None] - values[None, :]) / bandwidth
    density = np.exp(-0.5 * z ** 2).mean(axis=1) / (bandwidth * np.sqrt(2 * np.pi))
    peak = float(density.max())
    return density / peak if peak > 0 else density


def fit_line_with_ci(x, y, x_grid):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    slope, intercept = np.polyfit(x, y, deg=1)
    y_hat = slope * x_grid + intercept
    residuals = y - (slope * x + intercept)
    n = x.size
    s_err = math.sqrt(float(np.sum(residuals ** 2)) / max(n - 2, 1))
    x_mean = x.mean()
    ssx = float(np.sum((x - x_mean) ** 2))
    se_mean = s_err * np.sqrt(1.0 / n + (x_grid - x_mean) ** 2 / max(ssx, 1e-12))
    ci = 1.96 * se_mean
    return y_hat, y_hat - ci, y_hat + ci


def fisher_p_value(r, n):
    clipped = float(np.clip(r, -0.999999, 0.999999))
    z = 0.5 * math.log((1 + clipped) / (1 - clipped)) * math.sqrt(max(n - 3, 1))
    return math.erfc(abs(z) / math.sqrt(2.0))


def stars_for_p(p_value):
    if p_value < 0.001:
        return "***"
    if p_value < 0.01:
        return "**"
    if p_value < 0.05:
        return "*"
    return ""
