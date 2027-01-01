#!/usr/bin/env python3
"""1:1 replication of Nature Neuroscience overview & faceted stage UMAP clustering figure."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

# Compatible import of NewMathAgent palette utilities
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover - standalone fallback
    def get_palette(name: str = "auto") -> tuple[str, ...]:
        return ("#D33138", "#1F65A4", "#1A8F45", "#3FA93C", "#6699B9", "#A8B2A0")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Default to exact sampled Nat Neurosci crimson / cobalt / emerald palette; swap on env override."""
    use_env = bool(
        str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    if use_env:
        raw = list(get_palette("auto"))
        if len(raw) < 3:
            raw = (raw * 3)[:3]
        return {
            "t1": raw[0],
            "t2": raw[1],
            "t3": raw[2],
            "t3_hi": raw[2],
            "bg": "#DEDFDD",
            "ink": "#1A1A1A",
        }
    return {
        "t1": "#D33138",    # deep crimson red (FT-E11.5)
        "t2": "#1F65A4",    # cobalt blue (FT-E14.5)
        "t3": "#1A8F45",    # rich emerald green (FT-E16.5)
        "t3_hi": "#2FA13C", # crisp meadow green highlight matching original vibrancy
        "bg": "#DEDFDD",    # light manifold reference grey
        "ink": "#1A1A1A",
    }


def _tight_lobe(rng: np.random.Generator, cx: float, cy: float, sx: float, sy: float,
                n: int, angle_deg: float = 0.0, clip_r: float = 1.72) -> np.ndarray:
    """Generate a dense, sharp-edged anisotropic lobe (minimal stray halo, authentic UMAP texture)."""
    # Uniform-ish radial profile inside ellipse with subtle organic crinkling
    u = rng.uniform(0.0, 1.0, size=n)
    theta = rng.uniform(0.0, 2.0 * np.pi, size=n)
    r = (u ** 0.52) * clip_r
    # Gentle angular crinkling to mimic crinkled UMAP boundaries
    wobble = 1.0 + 0.09 * np.sin(3.0 * theta + cx * 7.0) + 0.06 * np.cos(5.0 * theta - cy * 9.0)
    x = r * wobble * np.cos(theta) * sx
    y = r * wobble * np.sin(theta) * sy
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    return np.column_stack([cx + c * x - s * y, cy + s * x + c * y])


def _tight_ridge(rng: np.random.Generator, x0: float, y0: float, x1: float, y1: float,
                 cx: float, cy: float, width: float, n: int) -> np.ndarray:
    """Generate tightly bounded points along a quadratic Bezier ridge."""
    t = rng.uniform(0.0, 1.0, size=n)
    bx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t ** 2 * x1
    by = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t ** 2 * y1
    # Bounded triangular-like perpendicular scatter (no wild tails)
    off_x = (rng.uniform(-1, 1, size=n) + rng.uniform(-1, 1, size=n)) * 0.5 * width
    off_y = (rng.uniform(-1, 1, size=n) + rng.uniform(-1, 1, size=n)) * 0.5 * width
    return np.column_stack([bx + off_x, by + off_y])


def _generate_manifold(seed: int = 2025) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize a crisp 3-stage branching UMAP manifold matching the original silhouette 1:1."""
    rng = np.random.default_rng(seed)

    # --- Stage T1 (crimson red): left peninsula, upper crescent ridge, sparse central stem ---
    t1_parts = [
        _tight_lobe(rng, -0.83, 0.16, 0.10, 0.085, 580, angle_deg=18),
        _tight_lobe(rng, -0.75, 0.28, 0.075, 0.055, 260, angle_deg=35),
        _tight_lobe(rng, -0.92, 0.12, 0.055, 0.070, 200, angle_deg=-15),
        _tight_lobe(rng, -0.64, 0.22, 0.095, 0.055, 320, angle_deg=16),
        _tight_ridge(rng, -0.58, 0.25, 0.10, 0.62, -0.22, 0.56, 0.068, 860),
        _tight_lobe(rng, -0.34, 0.44, 0.095, 0.048, 280, angle_deg=34),
        _tight_lobe(rng, -0.02, 0.58, 0.10, 0.045, 260, angle_deg=14),
        # Lower-middle stem & crisp red pocket tucked on right edge of trunk
        _tight_ridge(rng, -0.52, 0.14, -0.20, -0.18, -0.44, -0.06, 0.055, 240),
        _tight_lobe(rng, -0.02, -0.08, 0.075, 0.085, 220, angle_deg=-25),
        _tight_lobe(rng, -0.04, -0.26, 0.065, 0.075, 190, angle_deg=-10),
        _tight_lobe(rng, -0.12, -0.40, 0.055, 0.060, 120, angle_deg=5),
        # A handful of isolated red dots drifting into right bay (matches original FT-E11.5)
        _tight_lobe(rng, 0.18, 0.14, 0.13, 0.12, 32),
        _tight_lobe(rng, 0.56, 0.42, 0.09, 0.07, 16),
    ]
    pts_t1 = np.vstack(t1_parts)

    # --- Stage T2 (cobalt blue): left peninsula + sweeping central bridge + right wing + lower tail ---
    t2_parts = [
        _tight_lobe(rng, -0.80, 0.17, 0.095, 0.065, 420, angle_deg=12),
        _tight_lobe(rng, -0.54, 0.22, 0.12, 0.068, 480, angle_deg=20),
        _tight_ridge(rng, -0.56, 0.22, 0.36, 0.42, -0.10, 0.46, 0.105, 1280),
        _tight_lobe(rng, -0.10, 0.34, 0.14, 0.105, 920, angle_deg=18),
        _tight_lobe(rng, 0.16, 0.36, 0.15, 0.115, 960, angle_deg=10),
        _tight_lobe(rng, 0.44, 0.38, 0.15, 0.12, 860, angle_deg=24),
        _tight_lobe(rng, 0.68, 0.40, 0.115, 0.115, 560, angle_deg=12),
        _tight_lobe(rng, 0.58, 0.64, 0.085, 0.09, 260, angle_deg=-8),
        _tight_lobe(rng, 0.85, 0.38, 0.065, 0.06, 150, angle_deg=5),
        # Left descending arm & lower trunk/foot + light scatter bridging upper bay
        _tight_lobe(rng, -0.46, 0.00, 0.065, 0.095, 340, angle_deg=-18),
        _tight_lobe(rng, -0.22, 0.08, 0.11, 0.10, 340, angle_deg=12),
        _tight_lobe(rng, -0.36, -0.22, 0.075, 0.09, 300, angle_deg=-10),
        _tight_lobe(rng, -0.20, -0.36, 0.085, 0.11, 440, angle_deg=-5),
        _tight_lobe(rng, -0.18, -0.58, 0.075, 0.095, 360, angle_deg=4),
        _tight_lobe(rng, -0.15, -0.74, 0.065, 0.055, 190, angle_deg=0),
        _tight_lobe(rng, 0.12, -0.22, 0.065, 0.075, 130, angle_deg=12),
    ]
    pts_t2 = np.vstack(t2_parts)

    # --- Stage T3 (emerald green): left island + bulbous right wing + upper horn + bottom foot ---
    t3_parts = [
        _tight_lobe(rng, -0.78, 0.16, 0.088, 0.075, 320, angle_deg=20),
        _tight_lobe(rng, -0.60, 0.05, 0.075, 0.072, 240, angle_deg=-12),
        _tight_lobe(rng, -0.44, -0.10, 0.068, 0.085, 220, angle_deg=8),
        # Thin bridge connecting across central ridge
        _tight_ridge(rng, -0.30, 0.24, 0.30, 0.38, -0.02, 0.34, 0.085, 420),
        # Massive dense right wing (signature green lobe)
        _tight_lobe(rng, 0.30, 0.38, 0.14, 0.12, 920, angle_deg=16),
        _tight_lobe(rng, 0.56, 0.44, 0.15, 0.14, 1180, angle_deg=8),
        _tight_lobe(rng, 0.78, 0.40, 0.13, 0.12, 940, angle_deg=-14),
        _tight_lobe(rng, 0.94, 0.37, 0.060, 0.062, 260, angle_deg=10),
        # Upper-right horn pointing sharply up
        _tight_lobe(rng, 0.58, 0.68, 0.085, 0.095, 480, angle_deg=-16),
        _tight_lobe(rng, 0.62, 0.81, 0.052, 0.048, 160, angle_deg=-5),
        # Mid-right lower bulge
        _tight_lobe(rng, 0.48, 0.22, 0.12, 0.085, 580, angle_deg=22),
        _tight_lobe(rng, 0.64, 0.16, 0.075, 0.068, 250, angle_deg=0),
        _tight_lobe(rng, 0.20, 0.18, 0.10, 0.08, 280, angle_deg=8),
        # Narrower vertical lower trunk & bulbous bottom foot (matching original!)
        _tight_lobe(rng, -0.34, -0.22, 0.072, 0.092, 300, angle_deg=-8),
        _tight_lobe(rng, -0.20, -0.44, 0.082, 0.12, 520, angle_deg=-4),
        _tight_lobe(rng, -0.18, -0.66, 0.095, 0.095, 680, angle_deg=6),
        _tight_lobe(rng, -0.16, -0.78, 0.070, 0.052, 300, angle_deg=0),
        _tight_lobe(rng, 0.08, -0.28, 0.072, 0.078, 220, angle_deg=12),
        _tight_lobe(rng, 0.14, -0.38, 0.055, 0.055, 130, angle_deg=5),
    ]
    pts_t3 = np.vstack(t3_parts)

    # Carve crisp internal crevices (authentic irregular bay instead of wide sharp triangle)
    def _carve(pts: np.ndarray, strength: float) -> np.ndarray:
        d1 = np.hypot((pts[:, 0] + 0.08) / 0.10, (pts[:, 1] - 0.03) / 0.08)
        d2 = np.hypot((pts[:, 0] - 0.28) / 0.16, (pts[:, 1] + 0.06) / 0.11)
        d3 = np.hypot((pts[:, 0] - 0.42) / 0.060, (pts[:, 1] - 0.62) / 0.070)
        keep = np.ones(len(pts))
        keep[d1 < 1.0] *= (1.0 - strength)
        keep[d2 < 1.0] *= 0.10
        keep[d3 < 1.0] *= 0.22
        return pts[rng.uniform(0.0, 1.0, size=len(pts)) < keep]

    pts_t1 = _carve(pts_t1, 0.42)
    pts_t2 = _carve(pts_t2, 0.72)
    pts_t3 = _carve(pts_t3, 0.85)

    xlim, ylim = (-1.06, 1.06), (-0.88, 0.90)
    def _clip(p: np.ndarray) -> np.ndarray:
        m = (p[:, 0] >= xlim[0]) & (p[:, 0] <= xlim[1]) & (p[:, 1] >= ylim[0]) & (p[:, 1] <= ylim[1])
        return p[m]

    return _clip(pts_t1), _clip(pts_t2), _clip(pts_t3)


def build_figure(out_path: str) -> None:
    colors = _resolve_colors()
    pts_t1, pts_t2, pts_t3 = _generate_manifold(seed=2025)
    pts_all = np.vstack([pts_t1, pts_t2, pts_t3])

    # Exact original image aspect ratio: 711 / 742 = 0.9582
    fig = plt.figure(figsize=(6.8, 7.1), facecolor="#FFFFFF")

    # Bold lowercase panel label matching Nat Neurosci placement
    fig.text(0.056, 0.922, "a", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")

    # =========================================================================
    # Top main overview UMAP panel (generous whitespace matching original!)
    # =========================================================================
    ax_main = fig.add_axes([0.075, 0.405, 0.635, 0.545])
    ax_main.set_facecolor("#FFFFFF")
    ax_main.axis("off")

    rng_mix = np.random.default_rng(11)
    idx2 = rng_mix.permutation(len(pts_t2))
    idx3 = rng_mix.permutation(len(pts_t3))
    n2_top = int(len(pts_t2) * 0.22)
    n3_back = int(len(pts_t3) * 0.55)

    # Layer 1: Crimson red base (peeks boldly along upper crescent & left peninsula)
    ax_main.scatter(pts_t1[:, 0], pts_t1[:, 1], s=11.0, c=colors["t1"],
                    edgecolors="none", alpha=0.98, zorder=1, rasterized=True)
    # Layer 2: Cobalt blue mid-body
    ax_main.scatter(pts_t2[idx2[n2_top:], 0], pts_t2[idx2[n2_top:], 1], s=10.5, c=colors["t2"],
                    edgecolors="none", alpha=0.96, zorder=2, rasterized=True)
    # Layer 3: Rich emerald green foreground (dominant right wing & bottom tail)
    ax_main.scatter(pts_t3[idx3[:n3_back], 0], pts_t3[idx3[:n3_back], 1], s=10.5, c=colors["t3"],
                    edgecolors="none", alpha=0.96, zorder=3, rasterized=True)
    ax_main.scatter(pts_t3[idx3[n3_back:], 0], pts_t3[idx3[n3_back:], 1], s=10.2, c=colors["t3_hi"],
                    edgecolors="none", alpha=0.96, zorder=4, rasterized=True)
    # Layer 4: Subtle cobalt blue interleaving peeking across green wing (authentic co-embedding!)
    ax_main.scatter(pts_t2[idx2[:n2_top], 0], pts_t2[idx2[:n2_top], 1], s=9.8, c=colors["t2"],
                    edgecolors="none", alpha=0.95, zorder=5, rasterized=True)
    # Layer 5: Tight red pocket peeking in lower-middle region right beside trunk (matching original!)
    mid_red = (pts_t1[:, 0] > -0.18) & (pts_t1[:, 0] < 0.12) & (pts_t1[:, 1] > -0.36) & (pts_t1[:, 1] < -0.02)
    ax_main.scatter(pts_t1[mid_red, 0], pts_t1[mid_red, 1], s=10.2, c=colors["t1"],
                    edgecolors="none", alpha=0.98, zorder=6, rasterized=True)

    ax_main.set_xlim(-1.08, 1.08)
    ax_main.set_ylim(-0.90, 0.90)
    ax_main.set_aspect("equal", adjustable="box")

    # Right-side floating legend (3 crisp solid circles matching original spacing)
    leg_labels = [("阶段 T1", colors["t1"]), ("阶段 T2", colors["t2"]), ("阶段 T3", colors["t3"])]
    handles = [
        Line2D([0], [0], linestyle="none", marker="o", markersize=8.8,
               markerfacecolor=c, markeredgecolor="none", label=lbl)
        for lbl, c in leg_labels
    ]
    fig.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(0.688, 0.595),
        frameon=False,
        fontsize=11.6,
        labelspacing=0.68,
        handletextpad=0.45,
        handlelength=1.2,
    )

    # Iconic floating L-shaped UMAP arrows (pointing LEFT and UP, matching original exact orientation!)
    arrow_x0, arrow_y0 = 0.660, 0.398
    arrow_len_x, arrow_len_y = 0.145, 0.145
    fig.add_artist(plt.Annotation(
        "", xy=(arrow_x0 - arrow_len_x, arrow_y0), xytext=(arrow_x0, arrow_y0),
        xycoords="figure fraction", textcoords="figure fraction",
        arrowprops=dict(arrowstyle="-|>", color=colors["ink"], lw=1.05, mutation_scale=11, shrinkA=0, shrinkB=0),
    ))
    fig.add_artist(plt.Annotation(
        "", xy=(arrow_x0, arrow_y0 + arrow_len_y), xytext=(arrow_x0, arrow_y0),
        xycoords="figure fraction", textcoords="figure fraction",
        arrowprops=dict(arrowstyle="-|>", color=colors["ink"], lw=1.05, mutation_scale=11, shrinkA=0, shrinkB=0),
    ))
    fig.text(arrow_x0 - arrow_len_x / 2.0, arrow_y0 - 0.026, "UMAP-1",
             ha="center", va="center", fontsize=10.2, color=colors["ink"])
    fig.text(arrow_x0 + 0.025, arrow_y0 + arrow_len_y * 0.56, "UMAP-2",
             ha="center", va="center", rotation=90, fontsize=10.2, color=colors["ink"])

    # =========================================================================
    # Bottom row: 3 side-by-side faceted stage panels with subtle grey backdrop
    # =========================================================================
    facets = [
        ("阶段 T1", pts_t1, colors["t1"], 0.088),
        ("阶段 T2", pts_t2, colors["t2"], 0.376),
        ("阶段 T3", pts_t3, colors["t3"], 0.664),
    ]
    facet_w, facet_h, facet_b = 0.258, 0.220, 0.048

    for lbl, pts, col, left in facets:
        ax_f = fig.add_axes([left, facet_b, facet_w, facet_h])
        ax_f.set_facecolor("#FFFFFF")
        ax_f.axis("off")

        # Ultra-subtle light-grey full manifold backdrop for cross-stage alignment
        ax_f.scatter(pts_all[::4, 0], pts_all[::4, 1], s=1.8, c=colors["bg"],
                     edgecolors="none", alpha=0.35, zorder=1, rasterized=True)
        # Prominent foreground stage cluster
        ax_f.scatter(pts[:, 0], pts[:, 1], s=5.6, c=col,
                     edgecolors="none", alpha=0.98, zorder=2, rasterized=True)

        ax_f.set_xlim(-1.08, 1.08)
        ax_f.set_ylim(-0.90, 0.90)
        ax_f.set_aspect("equal", adjustable="box")

        # Colored dot + title centered above each facet
        cx = left + facet_w / 2.0
        ty = facet_b + facet_h + 0.036
        fh = [Line2D([0], [0], linestyle="none", marker="o", markersize=6.4,
                     markerfacecolor=col, markeredgecolor="none", label=lbl)]
        fig.legend(
            handles=fh,
            loc="center",
            bbox_to_anchor=(cx, ty),
            frameon=False,
            fontsize=11.2,
            handletextpad=0.32,
            handlelength=1.0,
        )

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    # Use exact figure size (without tight crop shrinking natural Nature margins!)
    fig.savefig(str(out_p), dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    build_figure(out_path)


if __name__ == "__main__":
    main()
