import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


def _build_field():
  """Construct the 2D anisotropic expansion vector field matching the reference layout."""
  # Base grid matching the reference's 11 vertical rows and 9..13 horizontal nodes
  # Rows y in [-5, 5] (11 rows, spacing ~0.094 of box height)
  # Columns: staggered quasi-regular grid matching reference visual density
  pts_x = []
  pts_y = []

  rows = np.arange(-5, 6, dtype=float)
  for j in rows:
    aj = abs(j)
    if aj == 5:
      # Top/bottom rows: 13 evenly spaced arrows across the box width
      xs = np.linspace(-5.6, 5.6, 13)
    elif aj == 0:
      # Center horizontal line (blue line): 9 markers matching reference spacing
      xs = np.linspace(-4.25, 4.25, 9)
    else:
      # Interior rows: 11 evenly spaced markers
      xs = np.linspace(-5.45, 5.45, 11)
    for x in xs:
      if aj == 0 and abs(x) < 1e-9:
        continue
      pts_x.append(x)
      pts_y.append(j)

  X = np.array(pts_x, dtype=float)
  Y = np.array(pts_y, dtype=float)

  # Exact symmetric core vectors around origin (matching reference focal burst)
  # Add the inner pair of steep diagonal arrows just above/below the origin
  # seen flanking the central vertical arrows in the reference figure
  extra_x = np.array([-0.42, 0.42, -0.42, 0.42], dtype=float)
  extra_y = np.array([1.05, 1.05, -1.05, -1.05], dtype=float)
  extra_u = np.array([-0.55, 0.55, -0.55, 0.55], dtype=float)
  extra_v = np.array([1.55, 1.55, -1.55, -1.55], dtype=float)

  r2 = X**2 + Y**2
  r = np.sqrt(r2)

  # Anisotropic vertical-expansion dipole-like decay:
  # - Strong vertical expansion along x=0 decaying smoothly ~ 1 / r^1.15
  # - Rapid decay along y=0 (only |x|<=1.2 keeps a visible arrow; farther out -> tiny dot)
  # - Visible outward arrowheads near corners (|x|~5, |y|~5)
  # - Very weak tiny dots along left/right flanks (|x|>=3, |y|<=2)
  eps2 = 0.25
  base_mag = 2.05 / np.power(r2 + eps2, 0.62)

  # Angular weighting: strongly favors vertical/diagonal directions while keeping
  # immediate horizontal neighbors (±1, 0) clearly visible
  sin2_theta = (Y**2) / (r2 + 1e-9)
  cos2_theta = (X**2) / (r2 + 1e-9)
  horiz_boost = np.exp(-(r2) / 1.8)

  ang_weight = 0.96 * np.power(sin2_theta + 0.015, 0.65) + 0.52 * cos2_theta * horiz_boost

  # Slight radial anisotropy so arrows flare gently outward (more vertical near center)
  dir_x = (0.72 * X) / np.sqrt((0.72 * X) ** 2 + Y**2 + 1e-9)
  dir_y = Y / np.sqrt((0.72 * X) ** 2 + Y**2 + 1e-9)

  # Near y=0 make outer points strictly tiny dots (matching reference blue-line dots)
  on_axis_mask = np.abs(Y) < 0.01
  outer_x_mask = on_axis_mask & (np.abs(X) > 1.5)
  inner_x_mask = on_axis_mask & (np.abs(X) <= 1.5)

  mag = base_mag * ang_weight
  mag[inner_x_mask] = 1.05
  mag[outer_x_mask] = 0.001

  # Suppress flank arrows near left/right edges at small |y| to tiny dots
  flank_mask = (np.abs(X) >= 3.2) & (np.abs(Y) <= 2.1)
  mag[flank_mask] = 0.001

  # Boost central vertical arrows for crisp 1:1 visual punch
  center_col = np.abs(X) < 0.01
  mag[center_col & (np.abs(Y) == 1)] = 1.90
  mag[center_col & (np.abs(Y) == 2)] = 1.05
  mag[center_col & (np.abs(Y) == 3)] = 0.68
  mag[center_col & (np.abs(Y) == 4)] = 0.48
  mag[center_col & (np.abs(Y) == 5)] = 0.36

  # Soften inner-diagonal row |y|=1 arrows just outside extra pair
  near_diag = (np.abs(Y) == 1) & (np.abs(X) > 0.8) & (np.abs(X) < 1.5)
  mag[near_diag] = 1.65

  U = mag * dir_x
  V = mag * dir_y

  # Ensure exact vertical / horizontal alignment on axes
  U[center_col] = 0.0
  U[inner_x_mask] = np.sign(X[inner_x_mask]) * 1.05
  V[on_axis_mask] = 0.0

  # Append the flanking inner-pair vectors near (±0.42, ±1.05)
  X = np.concatenate([X, extra_x])
  Y = np.concatenate([Y, extra_y])
  U = np.concatenate([U, extra_u])
  V = np.concatenate([V, extra_v])

  return X, Y, U, V


def _get_colors():
  """Return (arrow_color, line_color, origin_color) with recolor hook support."""
  has_pal = bool(
      os.environ.get("NMA_FIG_PALETTE", "").strip()
      or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
  )
  cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

  if has_pal:
    pal = get_palette("auto")
    # Pick contrasting discrete palette color for dominant arrows (avoid red-on-red similarity)
    arrow_color = pal[1] if len(pal) > 1 else pal[0]
    line_color = pal[0]
    origin_color = pal[2] if len(pal) > 2 else pal[0]
    return arrow_color, line_color, origin_color
  if cmap_name:
    cmap = plt.get_cmap(cmap_name)
    return cmap(0.25), cmap(0.65), cmap(0.88)

  # Exact reference colors sampled from lib1_11388_p06.png
  return "#FF3334", "#6766FF", "#018001"


def main():
  out_png = (
      Path(sys.argv[1])
      if len(sys.argv) > 1
      else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
  )

  arrow_color, line_color, origin_color = _get_colors()
  X, Y, U, V = _build_field()

  # Reference canvas aspect ratio: 1178 x 1237 (ar = 0.9523)
  fig = plt.figure(figsize=(5.89, 6.185), facecolor="#FFFFFF")
  # Inner box position matching reference: [0.099, 0.104, 0.853, 0.792]
  ax = fig.add_axes([0.102, 0.102, 0.850, 0.792])
  ax.set_facecolor("#FFFFFF")

  # Horizontal centerline at Y = 0
  ax.axhline(0.0, color=line_color, linewidth=2.6, zorder=1, solid_capstyle="butt")

  # 2D vector field (quiver with minlength hexagon dots for near-zero vectors)
  # Separate central vertical arrows starting right from origin (pivot='tail') for 1:1 visual fidelity
  q_tail_mask = (np.abs(X) < 0.01) & (np.abs(Y) == 1)
  q_extra_mask = (np.abs(X) > 0.35) & (np.abs(X) < 0.50) & (np.abs(Y) > 1.0) & (np.abs(Y) < 1.1)
  q_main_mask = ~(q_tail_mask | q_extra_mask)

  # Main grid vectors (middle-pivoted)
  ax.quiver(
      X[q_main_mask],
      Y[q_main_mask],
      U[q_main_mask],
      V[q_main_mask],
      color=arrow_color,
      angles="xy",
      scale_units="xy",
      scale=0.95,
      pivot="mid",
      width=0.0092,
      headwidth=3.9,
      headlength=5.6,
      headaxislength=4.7,
      minshaft=1.0,
      minlength=0.18,
      zorder=3,
  )

  # Central vertical arrows emanating directly from origin (0, 0)
  ax.quiver(
      np.array([0.0, 0.0]),
      np.array([0.0, 0.0]),
      np.array([0.0, 0.0]),
      np.array([1.95, -1.95]),
      color=arrow_color,
      angles="xy",
      scale_units="xy",
      scale=0.95,
      pivot="tail",
      width=0.0092,
      headwidth=3.9,
      headlength=5.6,
      headaxislength=4.7,
      zorder=3,
  )

  # Flanking inner-pair steep diagonal arrows above/below origin
  ax.quiver(
      X[q_extra_mask],
      Y[q_extra_mask],
      U[q_extra_mask],
      V[q_extra_mask],
      color=arrow_color,
      angles="xy",
      scale_units="xy",
      scale=0.95,
      pivot="mid",
      width=0.0092,
      headwidth=3.9,
      headlength=5.6,
      headaxislength=4.7,
      zorder=3,
  )

  # Solid green origin marker at (0, 0)
  ax.scatter(
      [0.0],
      [0.0],
      s=42,
      color=origin_color,
      edgecolors="none",
      zorder=5,
  )

  # Limits & clean thick black square frame
  ax.set_xlim(-6.05, 6.05)
  ax.set_ylim(-5.40, 5.40)
  ax.set_xticks([])
  ax.set_yticks([])

  for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_color("#000000")
    spine.set_linewidth(2.1)

  # Panel label "E" and desensitized Chinese title (matching reference layout)
  fig.text(
      0.048,
      0.935,
      "E",
      fontsize=22,
      fontweight="bold",
      color="#000000",
      ha="left",
      va="center",
  )
  fig.text(
      0.527,
      0.935,
      "重嵌入后矢量扩张场",
      fontsize=21.5,
      fontweight="bold",
      color="#000000",
      ha="center",
      va="center",
  )

  # Axis labels: bold italic X and Y centered outside bottom and left spines
  fig.text(
      0.527,
      0.052,
      "X",
      fontsize=21.5,
      fontweight="bold",
      fontstyle="italic",
      color="#000000",
      ha="center",
      va="center",
  )
  fig.text(
      0.056,
      0.498,
      "Y",
      fontsize=21.5,
      fontweight="bold",
      fontstyle="italic",
      color="#000000",
      ha="center",
      va="center",
  )

  fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
  plt.close(fig)


if __name__ == "__main__":
  main()
