import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
  if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(
      _cand
  ) not in sys.path:
    sys.path.insert(0, str(_cand))
    break

from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _rgb_dist(c1, c2):
  a = np.array(to_rgb(c1), dtype=float)
  b = np.array(to_rgb(c2), dtype=float)
  return float(np.linalg.norm(a - b))


def _tint(hex_col, mix_white=0.0):
  r, g, b = to_rgb(hex_col)
  return (
      r + (1.0 - r) * mix_white,
      g + (1.0 - g) * mix_white,
      b + (1.0 - b) * mix_white,
  )


def _shade(hex_col, factor=0.5):
  r, g, b = to_rgb(hex_col)
  return (r * factor, g * factor, b * factor)


def _resolve_colors():
  orig_bar = "#D17B7F"
  orig_dot = "#B83135"
  orig_line = "#141414"

  pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
  custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
  cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

  recolor = bool(pal_env or custom_env)
  if recolor:
    pal = get_palette("auto")
    chosen = pal[0]
    if len(pal) >= 2 and _rgb_dist(chosen, orig_bar) < 0.35:
      # Pick a color clearly distinct from the original muted rose if available
      chosen = max(pal[:4], key=lambda c: _rgb_dist(c, orig_bar))
    bar_col = chosen
    dot_col = _shade(chosen, 0.72)
  else:
    bar_col = orig_bar
    dot_col = orig_dot

  if cmap_env:
    base_cmap = plt.get_cmap(cmap_env)
    colors = [base_cmap(x) for x in np.linspace(0.08, 0.98, 256)]
    hex_cmap = LinearSegmentedColormap.from_list("custom_hex_env", colors)
  elif recolor:
    stops = [
        _tint(bar_col, 0.86),
        _tint(bar_col, 0.62),
        _tint(bar_col, 0.30),
        to_rgb(bar_col),
        _shade(bar_col, 0.58),
        _shade(bar_col, 0.28),
        _shade(bar_col, 0.10),
    ]
    hex_cmap = LinearSegmentedColormap.from_list("theme_hex", stops, N=256)
  else:
    stops = [
        (0.00, "#F6ECED"),
        (0.14, "#E9C5C7"),
        (0.30, "#DE9B9E"),
        (0.46, "#CA6C71"),
        (0.64, "#9C3236"),
        (0.80, "#661F22"),
        (0.92, "#321515"),
        (1.00, "#120909"),
    ]
    hex_cmap = LinearSegmentedColormap.from_list("orig_rose_hex", stops, N=256)

  return bar_col, dot_col, orig_line, hex_cmap


def _simulate_2mer(rng):
  """Simulate ~124 2-feature frequencies (ppm) matching both marginal shapes and diagonal scatter."""
  # Construct 9-bin target profile matching reference top histogram closely
  bin_edges = np.array([40, 340, 640, 940, 1240, 1540, 1840, 2140, 2440, 2740], dtype=float)
  x_counts = np.array([6, 20, 15, 18, 17, 13, 9, 6, 7], dtype=int)
  xs = []
  ys = []
  for i, cnt in enumerate(x_counts):
    lo, hi = bin_edges[i], bin_edges[i + 1]
    bx = rng.uniform(lo, hi, size=cnt)
    spread = 95.0 + 0.30 * bx
    by = 0.85 * bx + 165.0 + rng.normal(0.0, spread, size=cnt)
    # Resample out-of-range values rather than hard-clipping (avoids ceiling pileup)
    bad = (by < 235.0) | (by > 2720.0)
    while bad.any():
      by[bad] = 0.85 * bx[bad] + 165.0 + rng.normal(0.0, spread[bad])
      bad_still = (by < 235.0) | (by > 2720.0)
      if bad_still.sum() == bad.sum():
        by[bad_still] = rng.uniform(250.0, 2600.0, size=bad_still.sum())
        break
      bad = bad_still
    xs.append(bx)
    ys.append(by)

  x = np.concatenate(xs)
  y = np.concatenate(ys)

  # Add realistic high/low outliers visible in the reference scatter
  out_x = np.array([105, 580, 690, 1080, 1280, 1860, 2240, 2460, 2600, 2660, 200, 420, 1490], dtype=float)
  out_y = np.array([1180, 1730, 2290, 2370, 2130, 2710, 1180, 1010, 1120, 2470, 670, 310, 990], dtype=float)
  x = np.concatenate([x, out_x])
  y = np.concatenate([y, out_y])

  # Gently concentrate a few mid-range values around [780, 1280] so right-hist peaks at bar 3
  mid_idx = np.where((x > 480) & (x < 1950) & (y > 1950))[0]
  if len(mid_idx) > 4:
    y[mid_idx[:4]] = rng.uniform(810, 1180, size=4)

  return x, y


def _simulate_3mer(rng):
  """Simulate ~2,550 3-feature frequencies (ppm) with lacy hex texture, dark core near (12, 12), and plateau-to-taper marginals."""
  # Component 1: tight high-density core near (6..26, 6..26) -> dark maroon/black hexes
  n_core = 460
  c_x = rng.gamma(shape=3.4, scale=4.3, size=n_core)
  c_y = 0.88 * c_x + rng.normal(1.8, 4.8, size=n_core)

  # Component 2: correlated ridge stretching smoothly across [5, 106]
  n_mid = 1100
  m_t = rng.uniform(4.0, 105.0, size=n_mid)
  # Slightly favor lower-mid values [10..55] while keeping high tail populated
  keep_prob = 0.96 - 0.50 * (m_t / 106.0)
  m_t = m_t[rng.random(n_mid) < keep_prob]
  m_spread = 8.5 + 0.28 * m_t
  m_x = m_t + rng.normal(0.0, m_spread * 0.68, size=len(m_t))
  m_y = m_t + rng.normal(0.0, m_spread * 0.92, size=len(m_t))

  # Component 3: broad slightly structured background (creates lacy white holes & mid-red specks)
  n_bg = 1150
  b_x = rng.uniform(2.0, 106.0, size=n_bg)
  b_y = rng.uniform(4.0, 106.0, size=n_bg)
  # Smooth rejection taper matching reference top (plateau 10-40, gentle decline to 105) & right (low near 0-10, peak 18-38)
  p_x = 0.98 - 0.56 * (b_x / 106.0) ** 1.15
  p_y = np.where(
      b_y < 22.0,
      0.45 + 0.52 * (b_y / 22.0),
      0.97 - 0.62 * (np.maximum(0.0, b_y - 22.0) / 84.0) ** 1.05,
  )
  keep = rng.random(n_bg) < (p_x * p_y)
  b_x = b_x[keep]
  b_y = b_y[keep]

  # Component 4: gentle extra mass in x∈[12, 48], y∈[15, 55] to keep the 17-bin plateau realistic
  n_plat = 480
  p_x2 = rng.uniform(10.0, 52.0, size=n_plat)
  p_y2 = rng.uniform(12.0, 56.0, size=n_plat)

  # Component 5: light upper-right tail keeping marginal bars near 80-105 ppm at ~20-26% of peak
  n_tail = 420
  t_x = rng.uniform(44.0, 105.0, size=n_tail)
  t_y = rng.uniform(18.0, 104.0, size=n_tail)

  x = np.concatenate([c_x, m_x, b_x, p_x2, t_x])
  y = np.concatenate([c_y, m_y, b_y, p_y2, t_y])

  valid = (x >= 1.2) & (x <= 105.5) & (y >= 2.8) & (y <= 105.5)
  x = x[valid]
  y = y[valid]

  # Slight discrete step jitter mimics quantized frequency rates (organic white/rose lacing)
  x = np.clip(np.round(x / 3.2) * 3.2 + rng.normal(0, 0.85, size=len(x)), 1.2, 105.2)
  y = np.clip(np.round(y / 2.8) * 2.8 + rng.normal(0, 0.78, size=len(y)), 3.0, 105.2)
  return x, y


def _style_main_ax(ax, lim, ticks, label, tick_fs=13.5, label_fs=15.0):
  ax.set_xlim(*lim)
  ax.set_ylim(*lim)
  ax.set_xticks(ticks)
  ax.set_yticks(ticks)
  ax.set_xticklabels(
      [str(t) for t in ticks],
      rotation=45,
      ha="right",
      va="top",
      rotation_mode="anchor",
      fontsize=tick_fs,
      color="#1A1A1A",
  )
  ax.set_yticklabels(
      [str(t) for t in ticks],
      fontsize=tick_fs,
      color="#1A1A1A",
  )
  ax.tick_params(axis="both", which="both", length=0, pad=5)
  ax.set_xlabel(label, fontsize=label_fs, color="#1A1A1A", labelpad=8)
  ax.set_ylabel(label, fontsize=label_fs, color="#1A1A1A", labelpad=6)

  ax.spines["top"].set_visible(False)
  ax.spines["right"].set_visible(False)
  ax.spines["left"].set_linewidth(1.15)
  ax.spines["left"].set_color("#1A1A1A")
  ax.spines["bottom"].set_linewidth(1.15)
  ax.spines["bottom"].set_color("#1A1A1A")
  ax.set_facecolor("#FFFFFF")


def _style_marginal_top(ax, xlim):
  ax.set_xlim(*xlim)
  ax.set_xticks([])
  ax.set_yticks([])
  ax.spines["top"].set_visible(False)
  ax.spines["right"].set_visible(False)
  ax.spines["left"].set_visible(False)
  ax.spines["bottom"].set_linewidth(1.15)
  ax.spines["bottom"].set_color("#1A1A1A")
  ax.set_facecolor("#FFFFFF")


def _style_marginal_right(ax, ylim):
  ax.set_ylim(*ylim)
  ax.set_xticks([])
  ax.set_yticks([])
  ax.spines["top"].set_visible(False)
  ax.spines["right"].set_visible(False)
  ax.spines["bottom"].set_visible(False)
  ax.spines["left"].set_linewidth(1.15)
  ax.spines["left"].set_color("#1A1A1A")
  ax.set_facecolor("#FFFFFF")


def _add_corner_legend(fig):
  ax_leg = fig.add_axes([0.068, 0.080, 0.138, 0.180])
  ax_leg.set_xlim(0.0, 1.0)
  ax_leg.set_ylim(0.0, 1.0)
  ax_leg.axis("off")

  ox, oy = 0.36, 0.25
  arrow_kw = dict(arrowstyle="-|>,head_width=0.38,head_length=0.58", lw=1.45, color="#1A1A1A")
  # Vertical arrow (sample / measured condition)
  ax_leg.annotate("", xy=(ox, 0.80), xytext=(ox, oy), arrowprops=arrow_kw)
  # Horizontal arrow (reference library)
  ax_leg.annotate("", xy=(0.82, oy), xytext=(ox - 0.008, oy), arrowprops=arrow_kw)

  ax_leg.text(
      ox - 0.08,
      0.51,
      "实测样本",
      rotation=90,
      ha="right",
      va="center",
      fontsize=13.5,
      color="#1A1A1A",
  )
  ax_leg.text(
      0.58,
      oy - 0.08,
      "基准集",
      ha="center",
      va="top",
      fontsize=13.5,
      color="#1A1A1A",
  )


def main():
  rng = np.random.default_rng(202604)
  bar_col, dot_col, line_col, hex_cmap = _resolve_colors()

  x2, y2 = _simulate_2mer(rng)
  x3, y3 = _simulate_3mer(rng)

  fig = plt.figure(figsize=(9.35, 6.26), facecolor="#FFFFFF")

  # Shared vertical geometry matching reference proportions and tight-bbox aspect ratio (~1.578)
  y0 = 0.218
  h_main = 0.492
  w_main = 0.288
  gap_y = 0.015
  gap_x = 0.010
  h_top = 0.084
  w_right = 0.0556  # Matches visual thickness of h_top in inches

  # Left panel (2-feature scatter + marginal histograms)
  xL = 0.174
  axL = fig.add_axes([xL, y0, w_main, h_main])
  axLt = fig.add_axes([xL, y0 + h_main + gap_y, w_main, h_top])
  axLr = fig.add_axes([xL + w_main + gap_x, y0, w_right, h_main])

  # Right panel (3-feature hexbin + marginal histograms)
  xR = 0.618
  axR = fig.add_axes([xR, y0, w_main, h_main])
  axRt = fig.add_axes([xR, y0 + h_main + gap_y, w_main, h_top])
  axRr = fig.add_axes([xR + w_main + gap_x, y0, w_right, h_main])

  # --- Left panel: 2-feature scatter ---
  lim2 = (-140, 2900)
  ticks2 = [0, 500, 1000, 1500, 2000, 2500]
  axL.plot([0, 2800], [0, 2800], linestyle=":", color=line_col, linewidth=1.45, zorder=2)
  axL.scatter(x2, y2, s=7.8, color=dot_col, alpha=0.92, edgecolors="none", zorder=3)
  _style_main_ax(axL, lim2, ticks2, "2元特征频率 (ppm)", tick_fs=13.5, label_fs=15.0)

  # Marginal histograms (9 bins matching reference)
  axLt.hist(x2, bins=9, color=bar_col, edgecolor="#FFFFFF", linewidth=0.85, zorder=2)
  _style_marginal_top(axLt, lim2)
  axLt.set_ylim(0, axLt.get_ylim()[1] * 1.04)

  axLr.hist(y2, bins=9, orientation="horizontal", color=bar_col, edgecolor="#FFFFFF", linewidth=0.85, zorder=2)
  _style_marginal_right(axLr, lim2)
  axLr.set_xlim(0, axLr.get_xlim()[1] * 1.04)

  # --- Right panel: 3-feature hexbin ---
  lim3 = (-5.5, 113.0)
  ticks3 = [0, 20, 40, 60, 80, 100]
  hb = axR.hexbin(
      x3,
      y3,
      gridsize=31,
      extent=(0.0, 107.0, 0.0, 107.0),
      mincnt=1,
      cmap=hex_cmap,
      linewidths=0.12,
      edgecolors="face",
      zorder=2,
  )
  axR.plot([0, 108], [0, 108], linestyle=":", color=line_col, linewidth=1.45, zorder=4)
  _style_main_ax(axR, lim3, ticks3, "3元特征频率 (ppm)", tick_fs=13.5, label_fs=15.0)
  # Use unmasked array so numpy percentile emits no MaskedArray warning
  raw_counts = hb.get_array()
  if raw_counts is not None and len(raw_counts) > 0:
    valid_counts = np.asarray(raw_counts.compressed() if np.ma.isMaskedArray(raw_counts) else raw_counts, dtype=float)
    valid_counts = valid_counts[valid_counts > 0]
    if len(valid_counts) > 0:
      hb.set_clim(1.0, max(2.0, float(np.percentile(valid_counts, 99.1))))

  # Marginal histograms (17 bins matching reference)
  axRt.hist(x3, bins=17, color=bar_col, edgecolor="#FFFFFF", linewidth=0.65, zorder=2)
  _style_marginal_top(axRt, lim3)
  axRt.set_ylim(0, axRt.get_ylim()[1] * 1.04)

  axRr.hist(y3, bins=17, orientation="horizontal", color=bar_col, edgecolor="#FFFFFF", linewidth=0.65, zorder=2)
  _style_marginal_right(axRr, lim3)
  axRr.set_xlim(0, axRr.get_xlim()[1] * 1.04)

  # Panel letter & main title (tighter vertical alignment matching reference)
  fig.text(0.042, 0.922, "G", fontsize=25.5, fontweight="bold", color="#0F0F0F", ha="left", va="center")
  fig.text(
      0.525,
      0.868,
      "k元特征频率对比：实测样本 vs 基准参考集",
      fontsize=18.8,
      fontweight="normal",
      color="#141414",
      ha="center",
      va="center",
  )

  # Bottom-left orthogonal arrow legend
  _add_corner_legend(fig)

  out_png = (
      Path(sys.argv[1])
      if len(sys.argv) > 1
      else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
  )
  out_png.parent.mkdir(parents=True, exist_ok=True)
  fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
  plt.close(fig)


if __name__ == "__main__":
  main()
