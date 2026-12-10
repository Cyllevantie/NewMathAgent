# -*- coding: utf-8 -*-
"""Research Figures / data-figures: one style, one contract, many recipes.

This is the single studio implementation.  ``atlas/atlas_runtime/studio.py``
is a thin adapter that binds the atlas visualization backend to this module;
do not fork drawing code back into that adapter.

This module is deliberately a *thin* layer over the project's existing
``lib/visualization`` primitives.  It adds the parts that used to be copied
from figure to figure: language resolution, the unified palette/typography,
panel geometry in millimetres, source-data sidecars, and a handful of
composite recipes (paired raincloud, dot interval, Taylor, radar, 3D
projection, cylinder schematic).

It does not train models, fit curves, or invent intervals.  Every numeric
argument must come from a saved result.  The caller owns the claim.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import numpy as np

def _find_project_root(start: Path) -> Path:
    """Walk up to the project root; the .claude projection has one more level."""
    for parent in (start, *start.parents):
        if (parent / "lib" / "visualization").is_dir():
            return parent
    return Path(__file__).resolve().parents[4]


PROJECT_ROOT = _find_project_root(Path(__file__).resolve().parent)
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))
_ATLAS_DIR = _SCRIPT_DIR.parents[1] / "atlas"
if _ATLAS_DIR.is_dir() and str(_ATLAS_DIR) not in sys.path:
    # Append, not insert: data-figures scripts must keep resolving their own
    # sibling modules (e.g. ``composites``) before the atlas copies.
    sys.path.append(str(_ATLAS_DIR))

import matplotlib as mpl  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
from matplotlib import patches  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm, PowerNorm, TwoSlopeNorm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402

try:
    from lib.visualization import charts  # noqa: E402
    from lib.visualization.export import export as _export  # noqa: E402
    from lib.visualization.manifest_contract import role_issues as _role_issues  # noqa: E402
except ModuleNotFoundError:                 # standalone skill / .claude projection
    from atlas_lib.visualization import charts  # noqa: E402
    from atlas_lib.visualization.export import export as _export  # noqa: E402
    _role_issues = None

    # Isolated atlas demos retain the old drawing API and metadata.
    _collect_render_facts = None

    def scientific_component(_name):
        def decorate(draw):
            @wraps(draw)
            def wrapped(*args, n_actual=None, n_display=None, schematic=True,
                        label_annotations=None, **kwargs):
                empty_annotations = (label_annotations is None
                                     or isinstance(label_annotations, dict) and not label_annotations)
                if n_actual is not None or n_display is not None or schematic is not True or not empty_annotations:
                    raise ValueError("n_actual、n_display、非默认 schematic 和 label_annotations 需要完整项目")
                return draw(*args, **kwargs)
            return wrapped
        return decorate

    def drawing_items(ax, items):
        return items
else:
    from lib.visualization.component_facts import scientific_component
    from lib.visualization.render_facts import collect as _collect_render_facts, drawing_items

from resolve_context import resolve as _resolve  # noqa: E402


# context and style
@dataclass(frozen=True)
class Context:
    root: Path
    template: str
    language: str
    width_mm: float
    half_width_mm: float
    height_mm: float
    dpi: int
    font: str
    labels: Mapping[str, str]
    tokens: Mapping[str, object]
    font_candidates: Sequence[str] = ()
    label_map: Mapping[str, str] = field(default_factory=dict)
    label_map_en: Mapping[str, str] = field(default_factory=dict)

    def L(self, key: str, default: str | None = None) -> str:
        return str(self.labels.get(key, default if default is not None else key))

    def data_label(self, text: str) -> str:
        """Raw data label -> display in the template language."""
        value = str(text)
        mapping = self.label_map_en if self.language == "en" else self.label_map
        return str(mapping.get(value, value))

    def data_labels(self, values: Iterable[str]) -> list[str]:
        return [self.data_label(v) for v in values]


def _load_label_map(root: Path, language: str = "zh") -> dict[str, str]:
    try:
        data = json.loads((Path(root) / "reports" / "FIGURE_LABELS.json")
                          .read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    key = "labels_en" if language == "en" else "labels"
    labels = data.get(key) if isinstance(data, dict) else None
    if not isinstance(labels, dict):
        return {}
    return {str(k): str(v) for k, v in labels.items() if str(k).strip() and str(v).strip()}


def context(root: str | Path | None = None, template: str | None = None,
            width_mm: float | None = None) -> Context:
    root_path = Path(root or PROJECT_ROOT)
    data = _resolve(root_path, template=template, width_mm=width_mm)
    return Context(
        root=Path(data["root"]),
        template=data["template"],
        language=data["language"],
        width_mm=float(data["width_mm"]),
        half_width_mm=float(data["half_width_mm"]),
        height_mm=float(data["height_mm"]),
        dpi=int(data["dpi"]),
        font=data["font"],
        labels=data["labels"],
        tokens=data["tokens"],
        font_candidates=tuple(data.get("font_candidates") or ()),
        label_map=_load_label_map(root_path, "zh"),
        label_map_en=_load_label_map(root_path, "en"),
    )


def _typo(ctx: Context, width_mm: float | None = None) -> dict:
    """Pick the full-width or half-width typography profile."""
    typo = ctx.tokens.get("typography") or {}
    width = float(width_mm if width_mm is not None else ctx.width_mm)
    profile = ctx.language
    half = f"{ctx.language}_half"
    if width <= 90 and half in typo:
        profile = half
    return dict(typo.get(profile, typo.get(ctx.language, {})))


def _series(ctx: Context) -> list[str]:
    return list((ctx.tokens.get("palette") or {}).get("series") or
                ["#1D4ED8", "#0F766E", "#6D28D9", "#B45309", "#4D7C0F", "#475569"])


def density_point_size(count: int, base: float, floor: float = 3.0) -> float:
    """Marker area that shrinks as the point cloud grows.

    A fixed 22–26 pt² marker is readable for a dozen points and a blob for a
    thousand.  Templates that draw raw observations should use this instead
    of pinning one area; explicit per-call options still override it.
    """
    return max(float(floor), min(float(base), 900.0 / max(int(count), 1)))


def _lift_axes_legends(fig) -> None:
    """Put each legacy declarative panel's legend above its own Axes."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax in fig.axes:
        legend = ax.get_legend()
        if legend is None or not legend.get_visible():
            continue
        lbox = legend.get_window_extent(renderer)
        abox = ax.get_window_extent(renderer)
        cx = (lbox.x0 + lbox.x1) / 2.0
        cy = (lbox.y0 + lbox.y1) / 2.0
        if not (abox.x0 <= cx <= abox.x1 and abox.y0 <= cy <= abox.y1):
            continue
        handles = list(getattr(legend, "legend_handles", None)
                       or getattr(legend, "legendHandles", None) or [])
        labels = [str(text.get_text()) for text in legend.get_texts()]
        pairs = [(handle, label) for handle, label in zip(handles, labels)
                 if label and not label.startswith("_")]
        if not pairs:
            continue
        title = legend.get_title().get_text()
        ncol = getattr(legend, "_ncols", None) or min(len(pairs), 4)
        font = legend.get_texts()[0].get_fontsize() if legend.get_texts() else 7.0
        legend.remove()
        ax.legend([handle for handle, _ in pairs],
                  [label for _, label in pairs],
                  loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=min(int(ncol), 5), title=title or None,
                  frameon=False, fontsize=font,
                  handlelength=1.2, columnspacing=0.8, borderaxespad=0.2)


def _semantic(ctx: Context, key: str) -> str:
    return str((ctx.tokens.get("palette") or {}).get("semantic", {}).get(key, "#1F2937"))


def panel_letter(_panel_id, index: int = 0) -> str:
    """Panel order -> uppercase A/B/C… label (3 panels A–C, 5 panels A–E)."""
    return chr(ord("A") + index) if 0 <= index < 26 else ""


def add_panel_letter(fig, letter: str, rect_mm, *, width_mm: float,
                     height_mm: float, ctx: Context):
    """Draw one uppercase panel label just above its planned rectangle."""
    if not letter:
        return None
    x, y, w, h = (float(value) for value in rect_mm)
    label_y = y + h + 1.25
    va = "bottom"
    fontsize = float(_typo(ctx, width_mm=w).get("panel_title_pt", 9.0))
    fontsize_mm = fontsize * 0.3528
    if label_y + 1.2 * fontsize_mm > height_mm:
        label_y = y + h - 1.0
        va = "top"
    label = letter if letter.endswith(".") else f"{letter}."
    text = fig.text(
        x / width_mm, label_y / height_mm, label,
        ha="left", va=va, fontweight="bold", fontsize=fontsize,
        color=_semantic(ctx, "ink"), transform=fig.transFigure,
    )
    text._fma_panel_letter = True
    return text


def _bar_colors(ctx: Context) -> list[str]:
    bars = ctx.tokens.get("bars") or {}
    return list(bars.get("series") or _series(ctx))


def _apply_variant(tokens: dict) -> None:
    """Optional deterministic variation for the 61-script test run.

    It only rotates the figure's own palette/line styles/colormaps; no external
    template or data source is introduced.
    """
    import os
    try:
        variant = int(os.environ.get("FIGURE_VARIANT", "0") or 0)
    except ValueError:
        return
    if not variant or tokens.get("_variant_applied"):
        return
    tokens["_variant_applied"] = variant
    palette = tokens.get("palette") or {}
    series = list(palette.get("series") or [])
    if series:
        k = variant % len(series)
        palette["series"] = series[k:] + series[:k]
    lines = tokens.get("lines") or {}
    styles = list(lines.get("linestyles") or [])
    if styles:
        k = variant % len(styles)
        lines["linestyles"] = styles[k:] + styles[:k]
    if lines.get("width"):
        lines["width"] = round(float(lines["width"]) * (0.90 + 0.03 * (variant % 4)), 3)
    bars = tokens.get("bars") or {}
    bar_series = list(bars.get("series") or [])
    if bar_series:
        k = variant % len(bar_series)
        bars["series"] = bar_series[k:] + bar_series[:k]
    tokens["cylinder_cmap"] = ["Blues", "viridis", "cividis", "plasma"][variant % 4]
    tokens["streamfield_cmap"] = ["viridis", "cividis", "plasma", "magma"][variant % 4]
    alternatives = ["viridis", "cividis", "plasma", "magma", "inferno"]
    for i, (key, entry) in enumerate((tokens.get("quantity_cmap") or {}).items()):
        if isinstance(entry, dict) and entry.get("cmap"):
            original = str(entry["cmap"])
            alt = alternatives[(variant + i) % len(alternatives)]
            if alt == original:
                alt = alternatives[(variant + i + 1) % len(alternatives)]
            entry["cmap"] = alt


@contextmanager
def style(ctx: Context, *, width_mm: float | None = None):
    """Apply the unified rcParams and yield the merged export settings.

    Pass ``width_mm`` when the canvas will be narrower than ``ctx.width_mm``;
    that selects the half-width typography profile and records the effective
    width in the export settings.
    """
    effective_width = float(width_mm if width_mm is not None else ctx.width_mm)
    _apply_variant(ctx.tokens)
    typo = _typo(ctx, effective_width)
    fonts = [ctx.font] + [f for f in (ctx.font_candidates or ()) if f != ctx.font]
    series = _series(ctx)
    lstyle = ctx.tokens.get("lines") or {}
    linestyles = list(lstyle.get("linestyles") or ["-", "--", ":", "-."])
    with charts.style() as base:
        settings = dict(base)
        settings.update({
            "font_size": float(typo.get("body_pt", 9.0)),
            "min_font_size": float(typo.get("min_pt", 7.5)),
            "width_mm": effective_width,
            "height_mm": ctx.height_mm,
            "dpi": ctx.dpi,
            "palette": series,
            "fonts": fonts,
        })
        rc = {
            "font.family": "sans-serif",
            "font.sans-serif": fonts,
            "font.size": float(typo.get("body_pt", 9.0)),
            "axes.labelsize": float(typo.get("axis_pt", 9.0)),
            "axes.titlesize": float(typo.get("panel_title_pt", 9.0)),
            "xtick.labelsize": float(typo.get("tick_pt", 8.0)),
            "ytick.labelsize": float(typo.get("tick_pt", 8.0)),
            "legend.fontsize": float(typo.get("legend_pt", 8.0)),
            "axes.linewidth": float(typo.get("spine_width", lstyle.get("spine_width", 0.8))),
            "xtick.major.width": float(typo.get("tick_width", lstyle.get("tick_width", 0.8))),
            "ytick.major.width": float(typo.get("tick_width", lstyle.get("tick_width", 0.8))),
            "lines.linewidth": float(typo.get("line_width", lstyle.get("width", 1.2))),
            "lines.markersize": float(typo.get("marker_size", lstyle.get("marker_size", 4.5))),
            "axes.prop_cycle": mpl.cycler(
                color=series,
                linestyle=(linestyles * ((len(series) // max(1, len(linestyles))) + 1))[:len(series)],
            ),
            "mathtext.fontset": "stixsans",
            "axes.unicode_minus": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": 3.0,
            "ytick.major.size": 3.0,
            "legend.frameon": False,
            "legend.framealpha": 0.92,
            "legend.edgecolor": _semantic(ctx, "box"),
            "legend.facecolor": "white",
            "legend.fancybox": False,
            "hatch.linewidth": 0.35,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.dpi": ctx.dpi,
        }
        with mpl.rc_context(rc):
            yield settings


def canvas(ctx: Context, *, width_mm: float | None = None, height_mm: float | None = None,
           constrained: bool = True):
    w = float(width_mm or ctx.width_mm)
    h = float(height_mm or ctx.height_mm)
    fig = plt.figure(figsize=(w / 25.4, h / 25.4), facecolor="white")
    if constrained:
        fig.set_layout_engine("constrained")
    return fig


def axes_mm(fig, x: float, y: float, w: float, h: float, *, width_mm: float,
            height_mm: float, **kwargs):
    """Place an Axes using millimetres measured from the lower-left corner."""
    return fig.add_axes([x / width_mm, y / height_mm, w / width_mm, h / height_mm], **kwargs)


def clean(ax, *, grid: str | None = "y", color: str | None = None,
          linewidth: float = 0.7):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if grid:
        ax.grid(axis=grid,
                color=color or mpl.rcParams.get("grid.color", "#E2E8F0"),
                linewidth=linewidth)
    return ax


def _addon_semantic(ctx: Context | None, key: str, default: str) -> str:
    if ctx is not None:
        sem = (ctx.tokens.get("palette") or {}).get("semantic") or {}
        if key in sem:
            return str(sem[key])
    return default


def sequential_colors(n: int, ramp: str = "ocean", *,
                      ctx: Context | None = None,
                      reverse: bool = False) -> list[str]:
    """Sample ``n`` smooth hex colours from a curated sequential ramp."""
    count = max(1, int(n))
    ramps = ((ctx.tokens.get("bars") or {}).get("sequential_ramps")
             if ctx is not None else None) or {
        "ocean": {"cmap": "YlGnBu", "slice": [0.28, 0.86]},
        "teal": {"cmap": "PuBuGn", "slice": [0.30, 0.88]},
        "slate_blue": {"cmap": "PuBu", "slice": [0.32, 0.88]},
        "warm": {"cmap": "YlOrRd", "slice": [0.25, 0.85]},
    }
    entry = ramps.get(str(ramp))
    if isinstance(entry, Mapping):
        cmap_name = str(entry.get("cmap") or "YlGnBu")
        sl = entry.get("slice") or [0.25, 0.86]
        lo, hi = float(sl[0]), float(sl[1])
    else:
        cmap_name = str(ramp or "YlGnBu")
        lo, hi = 0.25, 0.86
    cmap = mpl.colormaps[cmap_name]
    pts = np.array([(lo + hi) * 0.5]) if count == 1 else np.linspace(lo, hi, count)
    if reverse:
        pts = pts[::-1]
    return [mcolors.to_hex(cmap(float(p))) for p in pts]


def add_threshold_band(ax, *, axis: str = "y", low=None, high=None,
                       line=None, label: str | None = None,
                       tone: str = "positive", alpha: float = 0.16,
                       line_color: str | None = None,
                       label_pos: str = "right",
                       ctx: Context | None = None):
    """Draw a pale translucent target/warning band plus fine dashed threshold."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return None
    tone_map = {
        "positive": (_addon_semantic(ctx, "band_positive", "#D1FAE5"),
                     _addon_semantic(ctx, "positive", "#15803D")),
        "warn": (_addon_semantic(ctx, "band_warn", "#FEE2E2"),
                 _addon_semantic(ctx, "warn", "#EF4444")),
        "info": (_addon_semantic(ctx, "band_info", "#E0F2FE"),
                 _addon_semantic(ctx, "wet", "#0F4D92")),
        "neutral": (_addon_semantic(ctx, "band_neutral", "#F1F5F9"),
                    _addon_semantic(ctx, "line", "#475569")),
    }
    band_col, default_line_col = tone_map.get(str(tone), tone_map["positive"])
    lcol = str(line_color or default_line_col)
    is_x = str(axis).lower() == "x"
    if low is not None and high is not None:
        lo, hi = float(low), float(high)
        if is_x:
            span = ax.axvspan(lo, hi, color=band_col, alpha=float(alpha),
                              zorder=0.5, lw=0)
        else:
            span = ax.axhspan(lo, hi, color=band_col, alpha=float(alpha),
                              zorder=0.5, lw=0)
        span.set_gid("_fma_band")
    if line is not None:
        lv = float(line)
        if is_x:
            ax.axvline(lv, color=lcol, lw=0.85, ls="--", zorder=1.8)
        else:
            ax.axhline(lv, color=lcol, lw=0.85, ls="--", zorder=1.8)
        if label:
            fsize = max(5.8, float(mpl.rcParams.get("legend.fontsize", 7.0)) * 0.92)
            bbox = {"facecolor": "white", "edgecolor": "none",
                    "alpha": 0.85, "pad": 0.6}
            if is_x:
                top_pos = str(label_pos).lower() != "bottom"
                ax.text(lv, 0.97 if top_pos else 0.03, f" {label}",
                        transform=ax.get_xaxis_transform(),
                        ha="left", va="top" if top_pos else "bottom",
                        fontsize=fsize, color=lcol, bbox=bbox, zorder=5)
            else:
                right_pos = str(label_pos).lower() != "left"
                ax.text(0.985 if right_pos else 0.015, lv, str(label),
                        transform=ax.get_yaxis_transform(),
                        ha="right" if right_pos else "left", va="bottom",
                        fontsize=fsize, color=lcol, bbox=bbox, zorder=5)
    return ax


def _occupancy_grid(ax, n: int = 20) -> np.ndarray:
    """20x20 occupancy grid in normalised axes coords [0, 1] x [0, 1]."""
    grid = np.zeros((n, n), dtype=float)
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    dx = (x1 - x0) or 1.0
    dy = (y1 - y0) or 1.0

    def mark_xy(xs, ys):
        for xv, yv in zip(xs, ys):
            if not (np.isfinite(xv) and np.isfinite(yv)):
                continue
            nx = (float(xv) - x0) / dx
            ny = (float(yv) - y0) / dy
            if 0.0 <= nx <= 1.0 and 0.0 <= ny <= 1.0:
                ix = min(n - 1, max(0, int(nx * n)))
                iy = min(n - 1, max(0, int(ny * n)))
                grid[iy, ix] += 1.0

    for ln in ax.get_lines():
        if not ln.get_visible():
            continue
        xd = np.asarray(ln.get_xdata(), dtype=float)
        yd = np.asarray(ln.get_ydata(), dtype=float)
        if xd.size == 2 and yd.size == 2 and (
                abs(xd[1] - xd[0]) < 1e-12 or abs(yd[1] - yd[0]) < 1e-12):
            continue
        mark_xy(xd, yd)
    for col in ax.collections:
        if not col.get_visible():
            continue
        offsets = getattr(col, "get_offsets", lambda: np.empty((0, 2)))()
        if len(offsets):
            arr = np.asarray(offsets, dtype=float)
            if arr.ndim == 2 and arr.shape[1] >= 2:
                mark_xy(arr[:, 0], arr[:, 1])
    for patch in ax.patches:
        if not patch.get_visible() or patch.get_gid() == "_fma_band":
            continue
        if isinstance(patch, Rectangle):
            px0, py0 = patch.get_x(), patch.get_y()
            px1, py1 = px0 + patch.get_width(), py0 + patch.get_height()
            ix0 = min(n - 1, max(0, int(((px0 - x0) / dx) * n)))
            ix1 = min(n - 1, max(0, int(((px1 - x0) / dx) * n)))
            iy0 = min(n - 1, max(0, int(((py0 - y0) / dy) * n)))
            iy1 = min(n - 1, max(0, int(((py1 - y0) / dy) * n)))
            grid[min(iy0, iy1):max(iy0, iy1) + 1,
                 min(ix0, ix1):max(ix0, ix1) + 1] += 1.0
    return grid


def _auto_quiet_box(ax, size: tuple[float, float] = (0.38, 0.34)) -> list[float]:
    """Pick the lowest-occupancy [x0, y0, w, h] inside [0.06, 0.94]."""
    n = 20
    grid = _occupancy_grid(ax, n=n)
    w = min(0.50, max(0.18, float(size[0])))
    h = min(0.50, max(0.18, float(size[1])))
    candidates = [
        [0.08, 0.08, w, h],               # lower-left
        [0.94 - w, 0.92 - h, w, h],       # upper-right
        [0.94 - w, 0.08, w, h],           # lower-right
        [0.08, 0.92 - h, w, h],           # upper-left
        [0.08, max(0.08, 0.50 - h / 2), w, h],      # middle-left
        [0.94 - w, max(0.08, 0.50 - h / 2), w, h],  # middle-right
    ]
    best = candidates[0]
    best_score = float("inf")
    for cand in candidates:
        cx0 = max(0.06, min(0.94 - w, cand[0]))
        cy0 = max(0.06, min(0.94 - h, cand[1]))
        ix0 = max(0, int(cx0 * n))
        ix1 = min(n, max(ix0 + 1, int((cx0 + w) * n) + 1))
        iy0 = max(0, int(cy0 * n))
        iy1 = min(n, max(iy0 + 1, int((cy0 + h) * n) + 1))
        score = float(grid[iy0:iy1, ix0:ix1].sum())
        if score < best_score:
            best_score = score
            best = [cx0, cy0, w, h]
    return best


def add_zoom_inset(ax, *, xlim, ylim=None, bounds="auto",
                   size: tuple[float, float] = (0.38, 0.34),
                   label: str | None = None, connect: bool = True,
                   box_color: str = "#475569", ctx: Context | None = None):
    """Create an embedded magnified inset axes cloning parent lines/scatters/bands."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return None
    xl0, xl1 = float(xlim[0]), float(xlim[1])
    if xl1 <= xl0:
        return None
    if ylim is None:
        ys: list[float] = []
        for ln in ax.get_lines():
            if not ln.get_visible():
                continue
            xd = np.asarray(ln.get_xdata(), dtype=float)
            yd = np.asarray(ln.get_ydata(), dtype=float)
            if xd.size == 2 and yd.size == 2 and abs(yd[1] - yd[0]) < 1e-12:
                continue
            mask = np.isfinite(xd) & np.isfinite(yd) & (xd >= xl0) & (xd <= xl1)
            if mask.any():
                ys.extend(yd[mask].tolist())
        for col in ax.collections:
            if not col.get_visible():
                continue
            offsets = getattr(col, "get_offsets", lambda: np.empty((0, 2)))()
            if len(offsets):
                arr = np.asarray(offsets, dtype=float)
                if arr.ndim == 2 and arr.shape[1] >= 2:
                    mask = (arr[:, 0] >= xl0) & (arr[:, 0] <= xl1)
                    if mask.any():
                        ys.extend(arr[mask, 1].tolist())
        if ys:
            ymin, ymax = float(min(ys)), float(max(ys))
            pad = max(1e-9, (ymax - ymin) * 0.08)
            yl0, yl1 = ymin - pad, ymax + pad
        else:
            yl0, yl1 = ax.get_ylim()
    else:
        yl0, yl1 = float(ylim[0]), float(ylim[1])

    if bounds == "auto" or bounds is None:
        box = _auto_quiet_box(ax, size=size)
    else:
        box = [float(v) for v in bounds]

    axins = ax.inset_axes(box)
    axins._fma_zoom_inset = True
    axins.set_facecolor("white")
    for side in ("top", "right", "bottom", "left"):
        axins.spines[side].set_visible(True)
        axins.spines[side].set_color(box_color)
        axins.spines[side].set_linewidth(0.65)

    for patch in ax.patches:
        if patch.get_gid() == "_fma_band" and isinstance(patch, (Rectangle, patches.Polygon)):
            try:
                xy = patch.get_xy() if hasattr(patch, "get_xy") else None
                if xy is not None and len(xy) >= 4:
                    ys_p = [float(pt[1]) for pt in xy]
                    axins.axhspan(min(ys_p), max(ys_p),
                                  color=patch.get_facecolor(), zorder=0.5, lw=0)
            except Exception:  # noqa: BLE001
                pass

    for ln in ax.get_lines():
        if not ln.get_visible():
            continue
        xd = ln.get_xdata()
        yd = ln.get_ydata()
        kw = {
            "color": ln.get_color(),
            "linestyle": ln.get_linestyle(),
            "linewidth": max(0.6, float(ln.get_linewidth()) * 0.85),
            "alpha": ln.get_alpha(),
            "zorder": ln.get_zorder(),
        }
        mk = ln.get_marker()
        if mk and mk not in ("None", "none", ""):
            kw["marker"] = mk
            kw["markersize"] = max(2.2, float(ln.get_markersize()) * 0.8)
            kw["markerfacecolor"] = ln.get_markerfacecolor()
            kw["markeredgecolor"] = ln.get_markeredgecolor()
            kw["markeredgewidth"] = ln.get_markeredgewidth()
            if ln.get_markevery() is not None:
                kw["markevery"] = ln.get_markevery()
        axins.plot(xd, yd, **kw)

    for col in ax.collections:
        if not col.get_visible():
            continue
        offsets = getattr(col, "get_offsets", lambda: np.empty((0, 2)))()
        if len(offsets):
            arr = np.asarray(offsets, dtype=float)
            if arr.ndim == 2 and arr.shape[1] >= 2:
                sizes = col.get_sizes()
                fc = col.get_facecolor()
                ec = col.get_edgecolor()
                axins.scatter(arr[:, 0], arr[:, 1],
                              s=sizes * 0.7 if len(sizes) else 16,
                              c=fc if len(fc) else None,
                              edgecolors=ec if len(ec) else "none",
                              linewidths=0.4, alpha=col.get_alpha(),
                              zorder=col.get_zorder())

    axins.set_xlim(xl0, xl1)
    axins.set_ylim(yl0, yl1)
    typo = _typo(ctx) if ctx is not None else {}
    min_pt = float(typo.get("min_pt", 6.0))
    tick_pt = float(typo.get("tick_pt", mpl.rcParams.get("xtick.labelsize", 7.0)))
    inset_pt = max(min_pt, tick_pt * 0.85)
    axins.tick_params(labelsize=inset_pt, width=0.5, length=2.2, pad=1.5)
    from matplotlib.ticker import MaxNLocator
    axins.xaxis.set_major_locator(MaxNLocator(nbins=4))
    axins.yaxis.set_major_locator(MaxNLocator(nbins=4))
    axins.grid(False)
    if label:
        axins.text(0.04, 0.94, str(label), transform=axins.transAxes,
                   ha="left", va="top", fontsize=inset_pt,
                   fontweight="bold", color=_addon_semantic(ctx, "ink", "#1F2937"),
                   bbox={"facecolor": "white", "edgecolor": "none",
                         "alpha": 0.82, "pad": 0.4})
    if connect:
        ax.indicate_inset_zoom(axins, edgecolor="#64748B", alpha=0.85, linewidth=0.75)
    return axins


def add_stat_note(ax, lines, *, loc: str = "upper left",
                  ctx: Context | None = None):
    """Render frameless Nature-style stat summary in a quiet corner."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return None
    if isinstance(lines, str):
        text = lines.strip()
    else:
        text = "\n".join(str(line).strip() for line in lines if str(line).strip())
    if not text:
        return None
    if str(loc).lower() == "auto":
        box = _auto_quiet_box(ax, size=(0.30, 0.22))
        x = box[0] + (0.02 if box[0] < 0.5 else box[2] - 0.02)
        y = box[1] + (0.02 if box[1] < 0.5 else box[3] - 0.02)
        ha = "left" if box[0] < 0.5 else "right"
        va = "bottom" if box[1] < 0.5 else "top"
    else:
        coords = {
            "upper left": (0.03, 0.96, "left", "top"),
            "upper right": (0.97, 0.96, "right", "top"),
            "lower left": (0.03, 0.04, "left", "bottom"),
            "lower right": (0.97, 0.04, "right", "bottom"),
        }
        x, y, ha, va = coords.get(str(loc).lower(), coords["upper left"])
    fsize = float(mpl.rcParams.get("legend.fontsize", 7.0))
    return ax.text(
        x, y, text, transform=ax.transAxes, ha=ha, va=va,
        fontsize=fsize, color=_addon_semantic(ctx, "ink", "#1F2937"),
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.82, "pad": 1.0},
        zorder=7,
    )


def add_callouts(ax, items: Sequence[Mapping], *, ctx: Context | None = None):
    """Add crisp highlight markers + thin 0.65 pt leader arrows + frameless labels."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return []
    out = []
    fsize = max(5.8, float(mpl.rcParams.get("legend.fontsize", 7.0)) * 0.94)
    default_col = _addon_semantic(ctx, "ink", "#1F2937")
    leader_col = _addon_semantic(ctx, "line", "#475569")
    for item in items or []:
        if not isinstance(item, Mapping):
            continue
        try:
            px, py = float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            continue
        col = str(item.get("color") or default_col)
        if item.get("marker", True):
            ax.scatter(
                [px], [py],
                marker=str(item.get("marker_shape") or "o"),
                s=float(item.get("size") or 26),
                color=str(item.get("marker_color") or col),
                edgecolor="white", linewidth=0.55, zorder=6,
            )
        label = str(item.get("text") or "").strip()
        if label:
            dx = float(item.get("dx", 8))
            dy = float(item.get("dy", 8))
            rad = float(item.get("rad", 0.12))
            ann = ax.annotate(
                label, xy=(px, py), xytext=(dx, dy),
                textcoords="offset points",
                ha=str(item.get("ha", "left" if dx >= 0 else "right")),
                va=str(item.get("va", "bottom" if dy >= 0 else "top")),
                fontsize=fsize, color=col, zorder=7,
                arrowprops={"arrowstyle": "-|>", "lw": 0.65, "color": leader_col,
                            "connectionstyle": f"arc3,rad={rad}",
                            "shrinkA": 2, "shrinkB": 3},
                bbox={"facecolor": "white", "edgecolor": "none",
                      "alpha": 0.85, "pad": 0.5},
            )
            out.append(ann)
    return out


def apply_bar_polish(ax, *, color_mode: str | None = None,
                     sequential_ramp: str = "ocean",
                     highlight_items: Sequence | None = None,
                     bar_edge: str = "white",
                     ctx: Context | None = None):
    """Apply crisp bar edges, optional smooth sequential ramp, and item highlights."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return ax
    rects = [
        p for container in ax.containers
        for p in container
        if isinstance(p, Rectangle) and p.get_gid() != "_fma_band"
    ]
    if not rects:
        rects = [
            p for p in ax.patches
            if isinstance(p, Rectangle)
            and p.get_gid() != "_fma_band"
            and p.get_data_transform() == ax.transData
            and (p.get_width() > 0 or p.get_height() > 0)
        ]
    if not rects:
        return ax
    edge_col = "#1F2937" if str(bar_edge).lower() == "ink" else "white"
    edge_lw = 0.45 if edge_col == "#1F2937" else 0.5
    for p in rects:
        p.set_edgecolor(edge_col)
        p.set_linewidth(edge_lw)

    if str(color_mode or "").lower() == "sequential":
        horiz = all(abs(p.get_x()) < 1e-6 or p.get_width() >= p.get_height()
                    for p in rects) and len(ax.get_yticklabels()) == len(rects)
        lengths = np.array([abs(p.get_width()) if horiz else abs(p.get_height())
                            for p in rects], dtype=float)
        order = np.argsort(np.argsort(lengths))
        ramp_cols = sequential_colors(len(rects), sequential_ramp, ctx=ctx)
        for idx, p in enumerate(rects):
            p.set_facecolor(ramp_cols[int(order[idx])])

    if highlight_items:
        targets = {str(x) for x in highlight_items}
        xlabels = [t.get_text() for t in ax.get_xticklabels()]
        ylabels = [t.get_text() for t in ax.get_yticklabels()]
        for idx, p in enumerate(rects):
            hit = str(idx) in targets
            if not hit and idx < len(xlabels) and xlabels[idx] in targets:
                hit = True
            if not hit and idx < len(ylabels) and ylabels[idx] in targets:
                hit = True
            p.set_alpha(0.95 if hit else 0.45)
    return ax


def add_ci_band(ax, x, low, high, *, color=None, alpha: float = 0.16,
                label: str | None = None, zorder: float = 1.5,
                ctx: Context | None = None):
    """Draw a restrained confidence/uncertainty band on ``ax``."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return None
    x_arr = np.asarray(x, dtype=float).reshape(-1)
    lo_arr = np.asarray(low, dtype=float).reshape(-1)
    hi_arr = np.asarray(high, dtype=float).reshape(-1)
    if x_arr.size < 2 or lo_arr.size != x_arr.size or hi_arr.size != x_arr.size:
        return None
    mask = np.isfinite(x_arr) & np.isfinite(lo_arr) & np.isfinite(hi_arr)
    if int(np.count_nonzero(mask)) < 2:
        return None
    col = color
    if col is None and ax.lines:
        col = ax.lines[0].get_color()
    if col is None:
        col = _series(ctx)[0]
    return ax.fill_between(
        x_arr[mask], lo_arr[mask], hi_arr[mask],
        color=col, alpha=float(alpha), linewidth=0.0,
        label=label, zorder=float(zorder),
    )


def add_secondary_overlay(ax, x, y, *, kind: str = "line", ylabel: str = "",
                          color=None, label: str | None = None,
                          alpha: float | None = None, bar_width=None,
                          lw: float | None = None, ctx: Context | None = None):
    """Overlay a secondary-unit line or soft background bar series on a twinx axis."""
    if getattr(ax, "name", "rectilinear") != "rectilinear":
        return None
    x_arr = np.asarray(x, dtype=float).reshape(-1)
    y_arr = np.asarray(y, dtype=float).reshape(-1)
    if x_arr.size < 1 or y_arr.size != x_arr.size:
        return None
    mask = np.isfinite(x_arr) & np.isfinite(y_arr)
    if not np.any(mask):
        return None
    x_val, y_val = x_arr[mask], y_arr[mask]

    palette = _series(ctx)
    col = color or (palette[1] if len(palette) > 1 else palette[0])
    spine_lw = float(mpl.rcParams.get("axes.linewidth", 0.7))
    tick_w = float(mpl.rcParams.get("ytick.major.width", 0.6))
    font_axis = float(mpl.rcParams.get("axes.labelsize", 8.5))
    font_tick = float(mpl.rcParams.get("ytick.labelsize", 7.5))
    line_w = float(lw if lw is not None else mpl.rcParams.get("lines.linewidth", 1.25))

    ax2 = ax.twinx()
    ax2._fma_secondary_axis = True
    ax2.set_facecolor("none")
    for side in ("top", "left", "bottom"):
        ax2.spines[side].set_visible(False)
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_linewidth(spine_lw)
    ax2.spines["right"].set_color(col)
    ax2.tick_params(axis="y", which="both", colors=col, width=tick_w,
                    length=3.0, direction="out", labelsize=font_tick)
    ax2.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    if ylabel:
        ax2.set_ylabel(str(ylabel), color=col, fontsize=font_axis)

    mode = str(kind or "line").lower()
    if mode == "bar":
        if bar_width is None:
            diffs = np.diff(np.sort(x_val))
            pos_diffs = diffs[diffs > 0]
            bar_width = float(np.median(pos_diffs) * 0.65) if pos_diffs.size else 0.6
        bar_alpha = 0.28 if alpha is None else float(alpha)
        ax2.bar(x_val, y_val, width=float(bar_width), color=col, alpha=bar_alpha,
                edgecolor="white", linewidth=0.5, label=label, zorder=1.0)
        # Keep primary curves above secondary background bars
        ax.set_zorder(ax2.get_zorder() + 1)
        ax.patch.set_visible(False)
    else:
        line_alpha = 0.92 if alpha is None else float(alpha)
        markevery = max(1, x_val.size // 8) if x_val.size > 18 else 1
        ax2.plot(x_val, y_val, color=col, linewidth=min(line_w, 1.4),
                 linestyle="--", marker="o",
                 markersize=min(float(mpl.rcParams.get("lines.markersize", 3.6)), 3.4),
                 markevery=markevery, alpha=line_alpha, label=label, zorder=3.0)
    return ax2


def field_cmap(ctx: Context, quantity="value", *, unit="", colorbar_label=None,
               cmap=None):
    """Resolve one physical quantity consistently across field renderers."""
    if cmap is not None:
        return cmap
    try:
        from lib.visualization.field_color import GENERIC, resolve
    except ModuleNotFoundError:             # standalone atlas export
        return charts.quantity_cmap(quantity) or "viridis"
    metadata = ctx.tokens.get("_field_color_identity") or {}
    name = quantity
    if name in GENERIC:
        name = metadata.get("quantity") or metadata.get("field") or name
    unit = unit or metadata.get("unit") or ""
    registry = dict(ctx.tokens.get("quantity_cmap") or {})
    path = ctx.root / "config" / "visualization.json"
    if path.is_file():
        settings = json.loads(path.read_text(encoding="utf-8"))
        registry.update(settings.get("quantity_cmap") or {})
    return resolve(name, unit=unit, label=colorbar_label or "",
                   registry=registry)


# recipes: fields and profiles
def field_panel(ax, x, y, z, ctx: Context, *, kind: str = "contour",
                quantity: str = "value", colorbar_label: str | None = None,
                level: float | None = None, level_label: str | None = None,
                xlabel: str | None = None, ylabel: str | None = None,
                title: str | None = None, vmin=None, vmax=None, gamma=None,
                levels: int = 14, xlim=None, ylim=None,
                show_level_legend: bool = True, label_lines: bool = True,
                legend_loc: str = "upper right",
                lognorm: bool = False,
                isoline_levels: Sequence[float] | None = None,
                isoline_labels: bool = True,
                annotations: Sequence[Mapping] | None = None,
                unit: str = "", cmap=None):
    """Space-time field: filled contour (thresholds/fronts) or mesh.

    ``xlim`` / ``ylim`` crop the rendered window before drawing; the colour
    normalization may still use explicit ``vmin``/``vmax`` (a zoomed panel
    should say so in its colorbar label).
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"field z must be (len(y), len(x)); got {z.shape}")
    if xlim is not None:
        keep = (x >= float(xlim[0])) & (x <= float(xlim[1]))
        x, z = x[keep], z[:, keep]
    if ylim is not None:
        keep = (y >= float(ylim[0])) & (y <= float(ylim[1]))
        y, z = y[keep], z[keep, :]
    if len(x) < 2 or len(y) < 2:
        raise ValueError("field window leaves fewer than two grid points")
    if colorbar_label is None:
        color_key = {
            "temperature": "temperature",
            "moisture": "moisture",
            "diffusivity": "diffusivity",
            "residual": "residual",
        }.get(str(quantity))
        colorbar_label = ctx.L(color_key) if color_key else ctx.L("value")
    # x is the radial coordinate and y is time: the field is (r, t) -> C.
    xlabel = xlabel or ctx.L("radius_cm")
    ylabel = ylabel or ctx.L("time_h")
    cmap = field_cmap(ctx, quantity, unit=unit, colorbar_label=colorbar_label,
                      cmap=cmap)

    if kind == "contour":
        lines = list(isoline_levels or ([] if level is None else [level]))
        charts.contour(
            ax, x, y, z, colorbar_label=colorbar_label, quantity=quantity, cmap=cmap,
            levels=levels, lines=(lines or None),
            highlight=level, highlight_color=_semantic(ctx, "warn"),
            label_lines=bool(label_lines and isoline_labels),
            highlight_label=((level_label or ctx.L("criterion"))
                             if level is not None and show_level_legend else None),
            vmin=vmin, vmax=vmax, gamma=gamma, legend_loc=legend_loc,
        )
    elif kind == "heatmap":
        g = charts.quantity_gamma(quantity) if gamma is None else gamma
        if lognorm:
            positive = z[np.isfinite(z) & (z > 0)]
            if positive.size == 0:
                raise ValueError("lognorm 需要至少一个正数场值")
            norm = LogNorm(vmin=float(positive.min()) if vmin is None else vmin,
                           vmax=float(np.nanmax(z)) if vmax is None else vmax)
        else:
            norm = PowerNorm(g, vmin=float(np.nanmin(z)) if vmin is None else vmin,
                             vmax=float(np.nanmax(z)) if vmax is None else vmax)
        mesh = ax.pcolormesh(x, y, z, cmap=cmap, norm=norm, shading="auto", rasterized=True)
        cb = ax.figure.colorbar(mesh, ax=ax, label=colorbar_label, shrink=.86)
        cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6))
        if isoline_levels:
            iso = ax.contour(x, y, z, levels=list(isoline_levels),
                             colors="#1F2937", linewidths=0.55, zorder=5)
            if isoline_labels:
                ax.clabel(iso, inline=True,
                          fontsize=max(6.0, mpl.rcParams["font.size"] * 0.85),
                          fmt="%.3g", colors="#1F2937")
        if level is not None and float(np.nanmin(z)) <= float(level) <= float(np.nanmax(z)):
            warn = _semantic(ctx, "warn")
            ax.contour(x, y, z, levels=[float(level)], colors=[warn],
                       linewidths=0.9, linestyles="--", zorder=4)
            if level_label and show_level_legend:
                ax.annotate(
                    str(level_label), xy=(float(x[-1]), float(level)),
                    xytext=(-3, 3), textcoords="offset points",
                    ha="right", va="bottom", color=warn, zorder=6,
                    fontsize=max(7.5, mpl.rcParams["legend.fontsize"] * 0.92),
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.9, "pad": 0.3})
    else:
        raise ValueError("kind must be 'contour' or 'heatmap'")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    for item in annotations or []:
        if not isinstance(item, Mapping):
            continue
        try:
            px, py = float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(item.get("color") or _semantic(ctx, "warn"))
        if item.get("marker"):
            ax.scatter([px], [py], s=float(item.get("size") or 22), color=color,
                       edgecolor="white", linewidth=0.4, zorder=6)
        if item.get("text"):
            # A call-out inside a field sits on top of a drawn contour often
            # enough that it must carry its own paper: without the opaque box
            # the criterion line shows through the glyphs (FR8-02 class).
            ax.annotate(str(item["text"]), xy=(px, py),
                        xytext=(float(item.get("dx", 4)), float(item.get("dy", 4))),
                        textcoords="offset points", ha=str(item.get("ha", "left")),
                        va=str(item.get("va", "center")),
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                        color=color, zorder=7,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.95, "pad": 0.6})
    if title:
        ax.set_title(title, loc="left", fontsize=mpl.rcParams["axes.titlesize"],
                     fontweight="bold", pad=4)
    return ax


def field_moving(ax, xi, t, z, radius, ctx: Context, *, quantity: str = "value",
                 colorbar_label: str | None = None,
                 level: float | None = None, level_label: str | None = None,
                 xlabel: str | None = None, ylabel: str | None = None,
                 title: str | None = None, vmin=None, vmax=None, gamma=None,
                 r_lines: Sequence[float] | None = None,
                 annotations: Sequence[Mapping] | None = None,
                 unit: str = "", cmap=None):
    """Moving-domain field in physical radius r = xi * R(t).

    A coordinate-transformed field hides the actual domain change: its right
    edge stays at xi=1.  This renders the same numbers on the physical grid,
    so the domain visibly changes from the initial to the final radius.
    """
    xi = np.asarray(xi, float)
    t = np.asarray(t, float)
    z = np.asarray(z, float)
    radius = np.asarray(radius, float)
    if z.shape != (len(t), len(xi)) or radius.shape != (len(t),):
        raise ValueError("field_moving needs z=(len(t),len(xi)) and one radius per time")
    if np.any(np.diff(xi) <= 0) or np.any(np.diff(t) <= 0):
        raise ValueError("field_moving grid coordinates must increase")
    X = xi[None, :] * radius[:, None]
    Y = np.repeat(t[:, None], len(xi), axis=1)
    cmap = field_cmap(ctx, quantity, unit=unit, colorbar_label=colorbar_label,
                      cmap=cmap)
    g = charts.quantity_gamma(quantity) if gamma is None else gamma
    lo = float(np.nanmin(z)) if vmin is None else float(vmin)
    hi = float(np.nanmax(z)) if vmax is None else float(vmax)
    norm = PowerNorm(g, vmin=lo, vmax=hi)
    mesh = ax.pcolormesh(X, Y, z, cmap=cmap, norm=norm, shading="auto", rasterized=True)
    cb = ax.figure.colorbar(mesh, ax=ax, label=colorbar_label or ctx.L("value"), shrink=.86)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6))
    # The physical boundary is the point of this panel: draw it explicitly.
    ax.plot(radius, t, color=_semantic(ctx, "line"), lw=1.0, zorder=4)
    if level is not None:
        cs = ax.contour(X, Y, z, levels=[float(level)], colors=[_semantic(ctx, "warn")],
                        linewidths=1.0, zorder=5)
        if level_label:
            labels = ax.clabel(cs, fmt=str(level_label), inline=True, inline_spacing=4,
                               fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                               colors=_semantic(ctx, "warn"))
            for label in labels or []:
                label.set_bbox({"facecolor": "white", "edgecolor": "none",
                                "alpha": 0.95, "pad": 0.6})
                label.set_zorder(6)
    for rv in r_lines or []:
        ax.axvline(float(rv), color=_semantic(ctx, "line"), lw=0.8, ls=":", zorder=3)
    ax.set_xlim(0.0, float(np.nanmax(radius)) * 1.02)
    ax.set_ylim(float(t[0]), float(t[-1]))
    ax.set_xlabel(xlabel or ctx.L("physical_radius_cm"))
    ax.set_ylabel(ylabel or ctx.L("time_h"))
    clean(ax)
    for item in annotations or []:
        if not isinstance(item, Mapping):
            continue
        try:
            px, py = float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(item.get("color") or _semantic(ctx, "warn"))
        if item.get("marker"):
            ax.scatter([px], [py], s=float(item.get("size") or 22), color=color,
                       edgecolor="white", linewidth=0.4, zorder=6)
        if item.get("text"):
            ax.annotate(str(item["text"]), xy=(px, py),
                        xytext=(float(item.get("dx", 4)), float(item.get("dy", 4))),
                        textcoords="offset points", ha=str(item.get("ha", "left")),
                        va=str(item.get("va", "center")),
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                        color=color, zorder=7,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.95, "pad": 0.6})
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def field_waterfall_panel(ax, x, y, z, ctx: Context, *, times=None,
                          n_profiles: int = 5, xlabel: str | None = None,
                          ylabel: str | None = None, logy: bool = False,
                          time_unit: str = "h",
                          direct: bool = False, legend: bool = True,
                          legend_loc: str = "best", legend_ncol: int = 1,
                          legend_bbox=None, ylim=None, hline=None,
                          hline_label=None, title: str | None = None):
    """A space-time field drawn as a family of line profiles (no heatmap).

    Same data contract as ``field_panel`` (x/y/z grid), but the time axis is
    sampled into a handful of profiles.  Use it when the claim is about how a
    front/profile moves, not about every cell of the field: it keeps the figure
    line-based and avoids a wall of heatmaps.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"field waterfall z must be (len(y), len(x)); got {z.shape}")
    if times:
        idx = sorted({int(np.argmin(np.abs(y - float(t)))) for t in times})
    else:
        idx = np.unique(np.linspace(0, len(y) - 1,
                                    max(2, int(n_profiles))).round().astype(int))
    series = {f"t {y[j]:g} {time_unit}": z[j] for j in idx}
    return profile_panel(ax, x, series, ctx, xlabel=xlabel, ylabel=ylabel,
                         logy=logy, direct=direct, legend=legend,
                         legend_loc=legend_loc, legend_ncol=legend_ncol,
                         legend_bbox=legend_bbox, ylim=ylim, hline=hline,
                         hline_label=hline_label, title=title)


def heatmap_panel(ax, values, rows: Sequence[str], columns: Sequence[str],
                  ctx: Context, *, colorbar_label: str | None = None,
                  quantity: str | None = None, correlation: bool = False,
                  annotate: bool | None = None, title: str | None = None,
                  label_rotation: float = 45.0, cmap: str | None = None,
                  fmt: str = "{:.3g}", kind: str = "auto",
                  contour: bool | None = None, unit: str = ""):
    """Labeled matrix heatmap (categorical rows/columns), wrapping charts.heatmap."""
    if not correlation and kind not in {"binary", "categorical", "discrete"}:
        cmap = field_cmap(ctx, quantity or "value", unit=unit,
                          colorbar_label=colorbar_label, cmap=cmap)
    charts.heatmap(
        ax, values, rows, columns, colorbar_label=colorbar_label or ctx.L("value"),
        quantity=quantity, correlation=correlation, annotate=annotate,
        cmap=cmap, fmt=fmt, kind=kind, contour=contour,
    )
    ax.set_xticklabels(columns, rotation=float(label_rotation),
                       ha="right" if float(label_rotation) else "center")
    ax.set_yticklabels(rows)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def profile_panel(ax, x, series: Mapping[str, Sequence[float]], ctx: Context, *,
                  xlabel: str | None = None, ylabel: str | None = None,
                  logy: bool = False, logx: bool = False,
                  direct: bool = True, markers: bool = False, markevery=None,
                  legend: bool = False, title: str | None = None,
                  colors: Sequence[str] | None = None,
                  legend_loc: str = "best", legend_bbox=None, legend_ncol: int = 1,
                  divide_by_value: float | None = None,
                  normalize: str | None = None,
                  ylim: Sequence[float] | None = None,
                  hline: float | None = None, hline_label: str | None = None,
                  annotations: Sequence[Mapping] | None = None,
                  zoom_inset: Mapping | None = None,
                  threshold_band: Mapping | None = None,
                  stat_note=None,
                  callouts: Sequence[Mapping] | None = None):
    """Several radial/time profiles, with direct end labels by default.

    ``divide_by_value`` / ``normalize='max'`` are presentation-only transforms:
    they keep the same data and fields, but put several series on one
    dimensionless scale (criterion ratio, peak-normalized properties).
    """
    x = np.asarray(x, float)
    if np.any(np.diff(x) <= 0):
        raise ValueError("profile x must be strictly increasing")
    cols = list(colors or _series(ctx))
    for i, (label, ys) in enumerate(series.items()):
        ys = np.asarray(ys, float)
        if divide_by_value not in (None, 0):
            ys = ys / float(divide_by_value)
        if str(normalize or "").lower() == "max":
            peak = float(np.nanmax(np.abs(ys)))
            if peak:
                ys = ys / peak
        ax.plot(x, ys, color=cols[i % len(cols)],
                linestyle=["-", "--", ":", "-."][i % 4],
                marker=("o", "s", "^", "D")[i % 4] if markers else None,
                markersize=mpl.rcParams["lines.markersize"] * 0.75,
                markevery=markevery,
                label=str(label))
        if direct and np.isfinite(ys[-1]):
            ax.annotate(str(label), xy=(x[-1], ys[-1]), xytext=(4, 0),
                        textcoords="offset points", va="center", ha="left",
                        fontsize=mpl.rcParams["legend.fontsize"],
                        color=cols[i % len(cols)], clip_on=False)
    if logy:
        ax.set_yscale("log")
    if logx:
        ax.set_xscale("log")
    if ylim is not None:
        ax.set_ylim(float(ylim[0]), float(ylim[1]))
    if direct:
        # Leave room for the end labels instead of letting them run off the
        # canvas; the data still occupy the same physical span.
        ax.set_xlim(float(x[0]), float(x[-1]) * 1.12)
    if hline is not None:
        ax.axhline(float(hline), color=_semantic(ctx, "line"), lw=0.8, ls="--", zorder=1)
        if hline_label:
            ax.annotate(str(hline_label), xy=(x[-1], float(hline)), xytext=(-2, 2),
                        textcoords="offset points", ha="right", va="bottom",
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                        color=_semantic(ctx, "line"))
    ax.set_xlabel(xlabel or ctx.L("radius_cm"))
    ax.set_ylabel(ylabel or ctx.L("value"))
    if legend and not direct:
        kw = dict(loc=legend_loc, ncol=legend_ncol, frameon=False)
        if legend_bbox is not None:
            kw["bbox_to_anchor"] = tuple(legend_bbox)
        ax.legend(**kw)
    for item in annotations or []:
        if not isinstance(item, Mapping):
            continue
        try:
            px, py = float(item["x"]), float(item["y"])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(item.get("color") or _semantic(ctx, "warn"))
        if item.get("marker"):
            ax.scatter([px], [py], s=float(item.get("size") or 22), color=color,
                       edgecolor="white", linewidth=0.4, zorder=5)
        if item.get("text"):
            ax.annotate(str(item["text"]), xy=(px, py),
                        xytext=(float(item.get("dx", 4)), float(item.get("dy", 4))),
                        textcoords="offset points", ha=str(item.get("ha", "left")),
                        va=str(item.get("va", "center")),
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                        color=color, zorder=6,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.95, "pad": 0.6})
    clean(ax)
    if threshold_band:
        add_threshold_band(ax, ctx=ctx, **dict(threshold_band))
    if callouts:
        add_callouts(ax, callouts, ctx=ctx)
    if stat_note:
        if isinstance(stat_note, Mapping):
            add_stat_note(ax, ctx=ctx, **dict(stat_note))
        else:
            add_stat_note(ax, stat_note, ctx=ctx)
    if zoom_inset:
        add_zoom_inset(ax, ctx=ctx, **dict(zoom_inset))
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def small_multiples(fig, x, series: Mapping[str, Sequence[float]], facets: Mapping[str, Sequence[str]],
                    ctx: Context, *, ncols: int = 3, xlabel: str | None = None,
                    ylabel: str | None = None, sharey: bool = True):
    """Facet a family of profiles into a compact grid."""
    names = list(facets)
    nrows = int(np.ceil(len(names) / ncols))
    axes = fig.subplots(nrows, ncols, sharex=True, sharey=sharey, squeeze=False)
    for k, name in enumerate(names):
        ax = axes[k // ncols][k % ncols]
        sub = {lab: series[lab] for lab in facets[name] if lab in series}
        profile_panel(ax, x, sub, ctx, xlabel=xlabel, ylabel=ylabel, direct=False)
        ax.set_title(str(name), loc="left", fontsize=mpl.rcParams["axes.titlesize"] * 0.9)
    for k in range(len(names), nrows * ncols):
        axes[k // ncols][k % ncols].axis("off")
    return axes


# recipes: distributions and estimates
def _kde_half(ax, values, x0: float, side: str, color: str, width: float = 0.28):
    vals = np.asarray(values, float)
    vals = vals[np.isfinite(vals)]
    if len(vals) < 5 or np.std(vals) <= 0:
        return
    try:
        from scipy.stats import gaussian_kde
        kde = gaussian_kde(vals)
        grid = np.linspace(vals.min(), vals.max(), 220)
        d = np.asarray(kde(grid), float)
        d = d / max(d.max(), 1e-12) * width
    except Exception:
        hist, edges = np.histogram(vals, bins=24, density=True)
        grid = 0.5 * (edges[:-1] + edges[1:])
        d = hist / max(hist.max(), 1e-12) * width
    if side == "left":
        ax.fill_betweenx(grid, x0 - d, x0, color=color, alpha=0.30, linewidth=0, zorder=1)
    else:
        ax.fill_betweenx(grid, x0, x0 + d, color=color, alpha=0.30, linewidth=0, zorder=1)


def _kde_half_h(ax, values, y0: float, side: str, color: str, width: float = 0.34):
    """Half violin for horizontal rainclouds (density on y, value on x)."""
    vals = np.asarray(values, float)
    vals = vals[np.isfinite(vals)]
    if len(vals) < 5 or np.std(vals) <= 0:
        return
    try:
        from scipy.stats import gaussian_kde
        kde = gaussian_kde(vals)
        grid = np.linspace(vals.min(), vals.max(), 220)
        d = np.asarray(kde(grid), float)
        d = d / max(d.max(), 1e-12) * width
    except Exception:
        hist, edges = np.histogram(vals, bins=24, density=True)
        grid = 0.5 * (edges[:-1] + edges[1:])
        d = hist / max(hist.max(), 1e-12) * width
    if side == "up":
        ax.fill_between(grid, y0, y0 + d, color=color, alpha=0.30,
                        linewidth=0, zorder=1)
    else:
        ax.fill_between(grid, y0 - d, y0, color=color, alpha=0.30,
                        linewidth=0, zorder=1)


def raincloud_groups(ax, groups: Mapping[str, Sequence[float]], ctx: Context, *,
                     xlabel: str | None = None, ylabel: str | None = None,
                     sort: bool = False, reference: float | None = None,
                     reference_label: str | None = None, logx: bool = False,
                     title: str | None = None, seed: int = 0,
                     value_labels: bool = False,
                     value_fmt: str = "{:.2f}") -> None:
    """Sci-box style group raincloud: half violin + box + jittered points.

    ``groups`` maps a category label to its observations.  Unlike
    ``distribution_box`` this keeps the (half) density visible, so a set of
    radial/time snapshots reads as a distribution rather than a line family.
    """
    names = list(groups)
    vals = [np.asarray(groups[n], float).ravel() for n in names]
    vals = [v[np.isfinite(v)] for v in vals]
    if sort:
        order = np.argsort([float(np.median(v)) if len(v) else np.inf
                            for v in vals])
        names = [names[i] for i in order]
        vals = [vals[i] for i in order]
    cols = _series(ctx)
    ink = _semantic(ctx, "ink")
    rng = np.random.default_rng(seed)
    n = len(names)
    for i, v in enumerate(vals):
        color = cols[i % len(cols)]
        if logx:
            v = v[v > 0]
        if len(v):
            _kde_half_h(ax, v, i, "up", color)
            # points below the violin; every observation stays visible
            ax.scatter(v, i - 0.24 + rng.uniform(-0.055, 0.055, len(v)),
                       s=6.5, color=color, alpha=0.55, linewidth=0, zorder=3)
            q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75])
            ax.plot([q1, q3], [i, i], color=ink, lw=2.0,
                    solid_capstyle="butt", zorder=4)
            ax.plot([med, med], [i - 0.055, i + 0.055], color=ink, lw=1.1,
                    zorder=5)
            if value_labels:
                ax.annotate(value_fmt.format(med), xy=(q3, i),
                            xytext=(4, 0), textcoords="offset points",
                            va="center", ha="left", fontsize=6.0,
                            color=color, zorder=6)
    if reference is not None:
        ax.axvline(float(reference), color=_semantic(ctx, "warn"),
                   lw=0.9, ls="--", zorder=0)
        if reference_label:
            ax.annotate(str(reference_label),
                        xy=(float(reference), n - 0.5), xytext=(3, -2),
                        textcoords="offset points", ha="left", va="top",
                        fontsize=mpl.rcParams["legend.fontsize"],
                        color=_semantic(ctx, "warn"),
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.9, "pad": 0.4}, zorder=6)
    if logx:
        ax.set_xscale("log")
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(names)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_xlabel(xlabel or ctx.L("value"))
    if ylabel:
        ax.set_ylabel(ylabel)
    clean(ax, grid="x")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)


def _select_time_indices(y, groups, n_groups: int) -> list[int]:
    y = np.asarray(y, float)
    if groups:
        if isinstance(groups, (int, float)):
            groups = [groups]
        return sorted({int(np.argmin(np.abs(y - float(t)))) for t in groups})
    n_groups = max(2, int(n_groups))
    return sorted(set(np.linspace(0, len(y) - 1, n_groups).round().astype(int).tolist()))


def field_raincloud(ax, x, y, z, ctx: Context, *, group_by: str = "time",
                    groups=None, n_groups: int = 5, xlabel: str | None = None,
                    group_labels=None, reference: float | None = None,
                    reference_label: str | None = None, logx: bool = False,
                    title: str | None = None, value_labels: bool = False,
                    value_fmt: str = "{:.2f}") -> None:
    """Turn a space-time field into group rainclouds — no line family.

    ``group_by='time'``: each selected time is a group; the observations are
    the values across the spatial axis.  ``group_by='space'``: each spatial
    band is a group; the observations are the values across time.  This is the
    sci-box distribution grammar for field claims where the message is how a
    profile shifts, not the exact location of every cell.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"field_raincloud z must be (len(y), len(x)); got {z.shape}")
    labels = list(group_labels or [])
    data: dict[str, np.ndarray] = {}
    if str(group_by).lower() == "time":
        idx = _select_time_indices(y, groups, n_groups)
        for k, j in enumerate(idx):
            label = labels[k] if k < len(labels) else f"t {y[j]:g} h"
            data[label] = z[j, :]
        xlabel = xlabel or ctx.L("value")
    elif str(group_by).lower() == "space":
        n_groups = max(2, int(n_groups))
        edges = np.linspace(0, len(x), n_groups + 1).round().astype(int)
        for k in range(n_groups):
            lo, hi = int(edges[k]), int(edges[k + 1])
            if hi <= lo:
                continue
            label = (labels[k] if k < len(labels)
                     else f"r {x[lo]:g}–{x[hi - 1]:g}")
            data[label] = z[:, lo:hi].ravel()
        xlabel = xlabel or ctx.L("value")
    else:
        raise ValueError("field_raincloud group_by must be 'time' or 'space'")
    if not data:
        raise ValueError("field_raincloud 没选出任何分组")
    raincloud_groups(ax, data, ctx, xlabel=xlabel, reference=reference,
                     reference_label=reference_label, logx=logx, title=title,
                     value_labels=value_labels, value_fmt=value_fmt)


def split_raincloud(ax, groups: Mapping[str, tuple[Sequence[float], Sequence[float]]],
                    ctx: Context, *, labels: Sequence[str] | None = None,
                    xlabel: str | None = None, title: str | None = None,
                    colors: Sequence[str] | None = None,
                    legend: bool = True, logx: bool = False,
                    xlim: Sequence[float] | None = None) -> None:
    """Back-to-back half violins per category (sci-box 05 split-violin grammar).

    ``groups`` maps a category (e.g. a time window) to two observation arrays
    (e.g. centre vs surface).  No scatter points: the information is the two
    distribution shapes and their medians, as in the reference template.
    """
    names = list(groups)
    cols = list(colors or _series(ctx))
    if len(cols) < 2:
        cols += ["#B45309"]
    ink = _semantic(ctx, "ink")
    if labels is None:
        labels = ("A", "B")
    for i, name in enumerate(names):
        left, right = groups[name]
        lv = np.asarray(left, float)
        rv = np.asarray(right, float)
        lv = lv[np.isfinite(lv)]
        rv = rv[np.isfinite(rv)]
        # Value is on x and categories on y, so the two halves mirror
        # **vertically** around the category line (up = group A, down = group B).
        # Passing "left"/"right" here would hit the old else-branch and draw
        # both clouds on the same side, superimposing them.
        _kde_half_h(ax, lv, i, "up", cols[0])
        _kde_half_h(ax, rv, i, "down", cols[1])
        for vals, side in ((lv, "left"), (rv, "right")):
            if not len(vals):
                continue
            q1, med, q3 = np.quantile(vals, [0.25, 0.5, 0.75])
            # median tick + quartile ticks inside the half violin
            ax.plot([med, med], [i - 0.30, i + 0.30], color=ink, lw=1.0,
                    zorder=4)
            for q in (q1, q3):
                ax.plot([q, q], [i - 0.18, i + 0.18], color=ink, lw=0.55,
                        ls=(0, (3, 2)), zorder=3)
    if xlim is not None:
        ax.set_xlim(float(xlim[0]), float(xlim[1]))
    if logx:
        ax.set_xscale("log")
    ax.set_yticks(np.arange(len(names)))
    ax.set_yticklabels(names)
    ax.set_ylim(len(names) - 0.5, -0.5)
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("value"))
    clean(ax, grid="x")
    if legend:
        from matplotlib.lines import Line2D
        handles = [Line2D([], [], color=cols[0], lw=2.0),
                   Line2D([], [], color=cols[1], lw=2.0)]
        ax.legend(handles, list(labels), loc="lower center",
                  bbox_to_anchor=(0.5, -0.28), ncol=2, frameon=False,
                  handlelength=1.8, columnspacing=1.2)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)


def field_split_raincloud(ax, x, y, z, ctx: Context, *,
                          windows=None, bands=None, n_windows: int = 4,
                          band_labels: Sequence[str] | None = None,
                          time_unit: str = "",
                          xlabel: str | None = None, title: str | None = None,
                          logx: bool = False,
                          xlim: Sequence[float] | None = None,
                          anomaly: bool = False) -> None:
    """Split half-violins from a space-time field.

    Each category is a time window; the two sides are two spatial bands
    (e.g. centre vs surface).  This is the honest part of sci-box template 05:
    the correlation matrix is not applicable to a deterministic field, but the
    split-violin grammar is.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"field_split_raincloud z must be (len(y), len(x)); got {z.shape}")
    if anomaly:
        # ΔT = T - radial mean: removes the shared heating ramp and exposes the
        # centre/surface lag that the split violin is meant to show.
        z = z - z.mean(axis=1, keepdims=True)
    if windows:
        pairs = [(float(a), float(b)) for a, b in windows]
    else:
        edges = np.linspace(float(y.min()), float(y.max()), max(2, n_windows + 1))
        pairs = [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]
    bands = bands or [[float(x.min()), float(x.min()) + (float(x.max()) - float(x.min())) / 3],
                      [float(x.max()) - (float(x.max()) - float(x.min())) / 3, float(x.max())]]
    labels = list(band_labels or [ctx.L("center"), ctx.L("surface")])
    groups: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for k, (t0, t1) in enumerate(pairs):
        # Half-open windows avoid counting the shared boundary row twice
        # (the last window keeps its right endpoint).
        upper = (y <= t1) if k == len(pairs) - 1 else (y < t1)
        rows = np.where((y >= t0) & upper)[0]
        tiled = []
        for a, b in bands:
            cols = np.where((x >= a) & (x <= b))[0]
            tiled.append(z[np.ix_(rows, cols)].ravel() if len(rows) and len(cols)
                         else np.array([], dtype=float))
        suffix = f" {time_unit}" if str(time_unit or "").strip() else ""
        groups[f"{t0:g}–{t1:g}{suffix}"] = (tiled[0], tiled[1])
    split_raincloud(ax, groups, ctx, labels=labels, xlabel=xlabel, title=title,
                    logx=logx, xlim=xlim)


def paired_raincloud(ax, before, after, ctx: Context, *, labels: Sequence[str] | None = None,
                     xlabel: str | None = None, ylabel: str | None = None,
                     title: str | None = None, seed: int = 0,
                     max_lines: int | None = None, point_size: float | None = None,
                     median_lw: float = 1.2, pair_lw: float = 0.45):
    """Paired raincloud: half violin + points + box + subject lines."""
    before = np.asarray(before, float)
    after = np.asarray(after, float)
    if before.shape != after.shape:
        raise ValueError("before/after must have the same paired length")
    labels = tuple(labels or (ctx.L("before"), ctx.L("after")))
    cols = _series(ctx)
    ink = _semantic(ctx, "ink")
    rng = np.random.default_rng(seed)
    xs = [0.0, 1.0]
    if point_size is None:
        # Keep small paired samples legible without turning a long cohort into
        # a band of overlapping dots.
        point_size = max(4.0, min(7.0, 70.0 / max(int(before.size), 1)))
    point_size = float(point_size)
    for j, (vals, x0, side) in enumerate(((before, xs[0], "left"), (after, xs[1], "right"))):
        _kde_half(ax, vals, x0, side, cols[j])
        jitter = rng.uniform(-0.045, 0.045, len(vals))
        ax.scatter(np.full(len(vals), x0) + jitter, vals, s=point_size, color=cols[j],
                   alpha=0.55, linewidth=0, zorder=3)
        q = np.quantile(vals, [0.25, 0.5, 0.75])
        ax.plot([x0 - 0.055, x0 + 0.055], [q[1], q[1]], color=ink,
                lw=float(median_lw), zorder=4)
        ax.plot([x0, x0], [q[0], q[2]], color=ink, lw=1.0, zorder=4)
        ax.scatter([x0], [q[1]], s=14, facecolor="white", edgecolor=ink, zorder=5)
    pairs = list(zip(before, after))
    if max_lines is not None and len(pairs) > int(max_lines) > 0:
        picks = np.linspace(0, len(pairs) - 1, int(max_lines)).round().astype(int)
        pairs = [pairs[index] for index in sorted(set(picks.tolist()))]
    for b, a in pairs:
        ax.plot(xs, [b, a], color=_semantic(ctx, "muted"), alpha=0.18,
                lw=float(pair_lw), zorder=0)
    ax.set_xticks(xs, list(labels))
    ax.set_xlim(-0.65, 1.65)
    ax.set_xlabel(xlabel or "")
    ax.set_ylabel(ylabel or ctx.L("value"))
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def paired_dumbbell(ax, before, after, ctx: Context, *, labels: Sequence[str] | None = None,
                    ylabel: str | None = None, title: str | None = None,
                    row_labels: Sequence[str] | None = None,
                    show_delta: bool = False, delta_fmt: str = "{:+.4f}"):
    """Small-n paired change: every subject is a line + two dots."""
    before = np.asarray(before, float)
    after = np.asarray(after, float)
    if before.shape != after.shape:
        raise ValueError("before/after must have the same paired length")
    labels = tuple(labels or (ctx.L("before"), ctx.L("after")))
    cols = _series(ctx)
    y = np.arange(len(before))
    for i, (b, a) in enumerate(zip(before, after)):
        ax.plot([b, a], [i, i], color=_semantic(ctx, "muted"), lw=1.0, zorder=1)
        if show_delta:
            ax.annotate(delta_fmt.format(a - b), ((b + a) / 2.0, i),
                        xytext=(0, 6), textcoords="offset points",
                        ha="center", va="bottom",
                        fontsize=max(8.0, mpl.rcParams["xtick.labelsize"]),
                        color=_semantic(ctx, "ink"))
    ax.scatter(before, y, color=cols[0], s=16, zorder=2, label=labels[0])
    ax.scatter(after, y, color=cols[1], s=16, zorder=2, label=labels[1])
    ax.set_yticks(y)
    if row_labels is not None and len(row_labels) >= len(y):
        ax.set_yticklabels([str(x) for x in row_labels][:len(y)],
                           fontsize=max(8.0, mpl.rcParams["xtick.labelsize"] * 0.9))
    else:
        ax.set_yticklabels([f"{i+1}" for i in y],
                           fontsize=max(8.0, mpl.rcParams["xtick.labelsize"] * 0.9))
    ax.invert_yaxis()
    ax.set_xlabel(ylabel or ctx.L("value"))
    ax.legend(loc="best", frameon=False)
    clean(ax, grid="x")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def distribution_box(ax, groups: Mapping[str, Sequence[float]], ctx: Context, *,
                     ylabel: str | None = None, xlabel: str | None = None,
                     logy: bool = False, title: str | None = None, showfliers: bool = False):
    """Box + strip; keeps every observation visible for small samples."""
    names = list(groups)
    vals = [np.asarray(groups[n], float) for n in names]
    bp = ax.boxplot(vals, tick_labels=names, showfliers=showfliers, widths=0.45,
                    patch_artist=True, medianprops={"color": _semantic(ctx, "ink"), "lw": 1.4},
                    whiskerprops={"color": _semantic(ctx, "line"), "lw": 0.8},
                    capprops={"color": _semantic(ctx, "line"), "lw": 0.8},
                    boxprops={"edgecolor": _semantic(ctx, "line"), "lw": 0.8})
    cols = _series(ctx)
    rng = np.random.default_rng(0)
    for i, (patch, v) in enumerate(zip(bp["boxes"], vals), start=1):
        patch.set_facecolor(cols[(i - 1) % len(cols)] + "33")
        jitter = rng.uniform(-0.08, 0.08, len(v))
        ax.scatter(np.full(len(v), i) + jitter, v, s=8, color=cols[(i - 1) % len(cols)],
                   alpha=0.65, linewidth=0, zorder=3)
    if logy:
        ax.set_yscale("log")
    ax.set_ylabel(ylabel or ctx.L("value"))
    if xlabel:
        ax.set_xlabel(xlabel)
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def dot_interval(ax, labels: Sequence[str], values: Sequence[float],
                 low: Sequence[float] | None, high: Sequence[float] | None,
                 ctx: Context, *, reference: float | None = None,
                 xlabel: str | None = None, title: str | None = None,
                 groups: Sequence[str] | None = None, sort: bool = True,
                 value_fmt: str = "{:.2f}", value_labels: bool = True,
                 censored_values: Sequence[float] | None = None,
                 censored_labels: Sequence[str] | None = None,
                 censored_style: str = "arrow_right",
                 xlim: Sequence[float] | None = None,
                 reference_color: str | None = None,
                 label_map: Mapping[str, str] | None = None,
                 interval_scope: str = "per_point",
                 interval_note: str | None = None,
                 highlight_threshold: float | None = None,
                 highlight_color: str | None = None,
                 value_label_side: str = "below"):
    """Sorted point estimates with real intervals; one row per category.

    ``interval_scope="global"`` means the bounds are one shared uncertainty
    (e.g. a combined ±0.5 h), not per-point intervals.  In that case no
    per-point whiskers are drawn; ``interval_note`` is printed once instead.

    ``censored_*`` entries are bounds, not observations.  They get a separate
    row and an arrow at the right edge, never a point on the observed x scale:
    a 200 h censoring bound must not read as a 200 h measurement.
    """
    if interval_scope not in {"per_point", "global", "none"}:
        raise ValueError("interval_scope must be per_point/global/none")
    values = np.asarray(values, float)
    labels = list(labels)
    if low is None or high is None:
        low = high = None
    else:
        low = np.asarray(low, float)
        high = np.asarray(high, float)
        if not (np.all(low <= values) and np.all(high >= values)):
            raise ValueError("interval bounds must contain the estimate")
    order = np.argsort(values) if sort else np.arange(len(values))
    values = values[order]
    labels = [labels[i] for i in order]
    # `label_map` is keyed by the *bundle's* label string and applied after the
    # sort.  A positional `options.labels` is applied before the sort, so any
    # caller that lists labels in sorted order silently shifts every row by the
    # sort permutation (a sorted label list put the extreme row at the wrong
    # end of the scale).  Map by name; never by position.
    if label_map:
        labels = [str(label_map.get(lab, lab)) for lab in labels]
    if low is not None:
        low, high = low[order], high[order]
    if groups is not None:
        groups = [groups[i] for i in order]
    n_data = len(values)
    cens = (np.asarray(censored_values, float).ravel()
            if censored_values is not None else np.array([], dtype=float))
    # numpy arrays cannot be used in a truth test; an empty/2+ element array
    # raises "truth value is ambiguous" before this comprehension.
    cens_labels = [str(x) for x in ([] if censored_labels is None
                                    else censored_labels)]
    cens_labels = (cens_labels + [f">{v:g} h" for v in cens])[:len(cens)]
    n_rows = n_data + len(cens)
    y = np.arange(n_data)
    cols = _series(ctx)
    if groups is None:
        colors = [cols[0]] * n_data
    else:
        uniq = list(dict.fromkeys(groups))
        colors = [cols[uniq.index(g) % len(cols)] for g in groups]
    if highlight_threshold is not None:
        # Sensitivity panels use colour as a threshold cue, not as a second
        # encoding of the category.  The row still keeps its group colour when
        # it is inside the threshold.
        threshold = abs(float(highlight_threshold))
        ref = float(reference) if reference is not None else 0.0
        hi_color = highlight_color or _semantic(ctx, "warn")
        colors = [hi_color if abs(float(v) - ref) > threshold else c
                  for v, c in zip(values, colors)]
    if low is not None and interval_scope == "per_point":
        xerr = np.vstack([values - low, high - values])
        ax.errorbar(values, y, xerr=xerr, fmt="none", ecolor=_semantic(ctx, "line"),
                    elinewidth=0.8, capsize=2.2, capthick=0.6, zorder=2)
    if value_label_side not in {"below", "left", "right", "auto"}:
        raise ValueError("value_label_side must be below/left/right/auto")
    for i, (v, c) in enumerate(zip(values, colors)):
        ax.scatter(v, y[i], s=22, color=c, edgecolor="white", linewidth=0.4, zorder=3)
        if value_labels:
            side = value_label_side
            if side == "auto":
                side = "right" if (reference is None or float(v) >= float(reference)) else "left"
            if side == "below":
                ax.text(v, y[i] - 0.28, value_fmt.format(v), ha="center", va="bottom",
                        fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.95),
                        color=_semantic(ctx, "line"), clip_on=False, zorder=4,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.97, "pad": 0.5})
            else:
                ax.annotate(value_fmt.format(v), xy=(float(v), float(y[i])),
                            xytext=(4 if side == "right" else -4, 0),
                            textcoords="offset points",
                            ha="left" if side == "right" else "right",
                            va="center", clip_on=False, zorder=4,
                            fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.95),
                            color=_semantic(ctx, "line"),
                            bbox={"facecolor": "white", "edgecolor": "none",
                                  "alpha": 0.97, "pad": 0.5})
    ax.set_yticks(np.arange(n_rows), labels + cens_labels)
    ax.set_ylim(-0.9, n_rows - 0.3)
    ax.invert_yaxis()
    if reference is not None:
        # The baseline is not a threshold: `warn` is reserved for thresholds and
        # anomalies, so callers can pass an auxiliary colour for it.
        ax.axvline(reference, color=(reference_color or _semantic(ctx, "warn")),
                   lw=1.0, ls="--", zorder=1)
    # A censored bound is an annotation, not a point: putting 200 h on the same
    # x scale would squash the 55–75 h observations and invite a wrong reading.
    warn = _semantic(ctx, "warn")
    for j, cv in enumerate(cens):
        row = n_data + j
        if str(censored_style) == "arrow_left":
            x_from, x_to = 0.97, 0.74
        else:
            x_from, x_to = 0.74, 0.97
        ax.annotate("", xy=(x_to, row), xytext=(x_from, row),
                    xycoords=("axes fraction", "data"),
                    textcoords=("axes fraction", "data"),
                    arrowprops={"arrowstyle": "->", "color": warn, "lw": 1.0,
                                "shrinkA": 0, "shrinkB": 0},
                    annotation_clip=False, zorder=4)
        ax.text(0.72, row, cens_labels[j], transform=ax.get_yaxis_transform(),
                ha="right", va="center",
                fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.95), color=warn,
                clip_on=False, zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none",
                      "alpha": 0.97, "pad": 0.5})
    if xlim is not None:
        ax.set_xlim(float(xlim[0]), float(xlim[1]))
    if interval_scope == "global" and interval_note:
        ax.text(0.98, 0.98, str(interval_note), transform=ax.transAxes,
                ha="right", va="top", fontsize=max(7.0, mpl.rcParams["xtick.labelsize"] * 0.9),
                color=_semantic(ctx, "muted"), clip_on=False,
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 0.6})
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("value"))
    clean(ax, grid="x")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


# recipes: comparison and composition
def sampled_bars(ax, x, series: Mapping[str, Sequence[float]], ctx: Context, *,
                 times=None, n_samples: int = 5,
                 category_fmt: str = "{:g}", xlabel: str | None = None,
                 ylabel: str | None = None, title: str | None = None,
                 horizontal: bool = False, value_fmt: str = "{:.2f}",
                 value_labels: bool = True, hatches: bool = False,
                 gradient: bool | None = None,
                 hline: float | None = None, hline_label: str | None = None,
                 rotate_labels: str | float | None = "auto"):
    """Sample one-dimensional series at selected x positions and draw bars.

    This is the non-line encoding for a time series whose claim is a comparison
    at a few checkpoints (start/peak/end), not a continuous trajectory.  It
    keeps the values and the x positions; it does not smooth or invent points.
    """
    x = np.asarray(x, float)
    if x.ndim != 1 or len(x) < 2:
        raise ValueError("sampled_bars x must be a 1-D array with >=2 points")
    if times:
        if isinstance(times, (int, float)):
            times = [times]
        idx = sorted({int(np.argmin(np.abs(x - float(t)))) for t in times})
    else:
        n = max(2, int(n_samples))
        idx = sorted(set(np.linspace(0, len(x) - 1, n).round().astype(int).tolist()))
    categories = [category_fmt.format(x[i]) for i in idx]
    sampled = {}
    for label, ys in series.items():
        arr = np.asarray(ys, float).ravel()
        if len(arr) != len(x):
            raise ValueError(f"sampled_bars 系列 {label!r} 长度 {len(arr)} 与 x 长度 {len(x)} 不一致")
        sampled[label] = [arr[i] for i in idx]
    grouped_bars(ax, categories, sampled, ctx, ylabel=ylabel, xlabel=xlabel,
                 horizontal=horizontal, title=title, value_fmt=value_fmt,
                 hatches=hatches, value_labels=value_labels, gradient=gradient,
                 hline=hline, hline_label=hline_label,
                 rotate_labels=rotate_labels)


def grouped_bars(ax, categories: Sequence[str], series: Mapping[str, Sequence[float]],
                 ctx: Context, *, ylabel: str | None = None, xlabel: str | None = None,
                 errors: Mapping[str, Sequence[float]] | None = None,
                 horizontal: bool = False, title: str | None = None,
                 value_fmt: str = "{:.2f}", hatches: bool = False,
                 value_labels: bool = True, gradient: bool | None = None,
                 hline: float | None = None, hline_label: str | None = None,
                 rotate_labels: str | float | None = "auto",
                 bar_colors=None, value_texts=None,
                 annotations=None, arrows=None):
    """Grouped bars with black edges, optional hatches and direct values.

    ``hline`` is for a real threshold/claim line; it is drawn
    behind the bars and labelled at the right edge, never as decoration.
    """
    cats = list(categories)
    names = list(series)
    n = len(names)
    cols = _bar_colors(ctx)
    width = 0.66 / max(1, n)
    base = np.arange(len(cats), dtype=float)
    if gradient is None:
        gradient = (n == 1 and len(cats) >= 3)
    if gradient:
        accent = (ctx.tokens.get("bars") or {}).get("gradient_color")
        if accent:
            tint = tuple(0.65 + 0.35 * channel for channel in mcolors.to_rgb(accent))
            stops = [tint, accent]
        else:
            stops = ["#DCE9FF", "#5B8FF9"]
        bar_cmap = mpl.colors.LinearSegmentedColormap.from_list("bar_gradient", stops)
        shades = [mpl.colors.to_hex(bar_cmap(t))
                  for t in np.linspace(0.28, 1.0, len(cats))]
    else:
        shades = []
    def _bar_color(name, index):
        if bar_colors is None:
            return shades if gradient else cols[index % len(cols)]
        if isinstance(bar_colors, Mapping):
            value = bar_colors.get(name)
            if value is None:
                return shades if gradient else cols[index % len(cols)]
        else:
            value = bar_colors if n == 1 else None
            if value is None:
                return shades if gradient else cols[index % len(cols)]
        if isinstance(value, str):
            return _geom_color(ctx, value, cols[index % len(cols)])
        if len(value) != len(cats):
            raise ValueError("bar_colors must match the category length")
        return [_geom_color(ctx, item, cols[index % len(cols)])
                for item in value]

    hatch_pool = ["", "///", "...", "\\\\\\", "xx"]
    for i, name in enumerate(names):
        vals = np.asarray(series[name], float)
        if vals.shape != (len(cats),):
            raise ValueError(f"series {name!r} does not match categories")
        offset = (i - (n - 1) / 2) * width
        kwargs = dict(color=_bar_color(name, i),
                      edgecolor=_semantic(ctx, "ink"), linewidth=0.32,
                      alpha=0.96,
                      hatch=hatch_pool[i % len(hatch_pool)] if hatches else None,
                      label=str(name), zorder=2)
        if isinstance(value_texts, Mapping):
            custom = value_texts.get(name)
        else:
            custom = value_texts if n == 1 else None
        if horizontal:
            xpos = base + offset
            ax.barh(xpos, vals, height=width * 0.88, **kwargs)
            if errors and name in errors:
                ax.errorbar(vals, xpos, xerr=errors[name], fmt="none",
                            ecolor=_semantic(ctx, "ink"), elinewidth=0.7, capsize=2)
            if value_labels:
                for idx, (xv, yv) in enumerate(zip(vals, xpos)):
                    text = (custom[idx] if custom and idx < len(custom)
                            else value_fmt.format(xv))
                    ax.annotate(text, xy=(xv, yv), xytext=(4, 0),
                                textcoords="offset points", va="center", ha="left",
                                fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.8),
                                color=_semantic(ctx, "ink"), clip_on=False)
        else:
            xpos = base + offset
            ax.bar(xpos, vals, width=width * 0.88, **kwargs)
            if errors and name in errors:
                ax.errorbar(xpos, vals, yerr=errors[name], fmt="none",
                            ecolor=_semantic(ctx, "ink"), elinewidth=0.7, capsize=2)
            if value_labels:
                for idx, (xv, yv) in enumerate(zip(xpos, vals)):
                    text = (custom[idx] if custom and idx < len(custom)
                            else value_fmt.format(yv))
                    va = "bottom" if yv >= 0 else "top"
                    dy = 2 if yv >= 0 else -2
                    ax.annotate(text, xy=(xv, yv), xytext=(0, dy),
                                textcoords="offset points", va=va, ha="center",
                                fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.8),
                                color=_semantic(ctx, "ink"), clip_on=False)
    if hline is not None:
        if horizontal:
            ax.axvline(float(hline), color=_semantic(ctx, "warn"), lw=0.9,
                       ls="--", zorder=1)
        else:
            ax.axhline(float(hline), color=_semantic(ctx, "warn"), lw=0.9,
                       ls="--", zorder=1)
        if hline_label:
            ax.annotate(str(hline_label),
                        xy=(len(cats) - 0.5, float(hline)) if not horizontal
                        else (float(hline), -0.5),
                        xytext=(-3, 3) if not horizontal else (3, -3),
                        textcoords="offset points", ha="right" if not horizontal else "left",
                        va="bottom" if not horizontal else "top",
                        fontsize=max(7.5, mpl.rcParams["legend.fontsize"] * 0.92),
                        color=_semantic(ctx, "warn"), zorder=6,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.92, "pad": 0.4})
    for note in annotations or []:
        ax.annotate(str(note.get("text", "")),
                    xy=(float(note["x"]), float(note["y"])),
                    xytext=(float(note.get("dx", 0)),
                            float(note.get("dy", 8))),
                    textcoords="offset points",
                    ha=note.get("ha", "center"), va=note.get("va", "bottom"),
                    color=_geom_color(ctx, note.get("color"),
                                      _semantic(ctx, "ink")),
                    fontsize=float(note.get("fontsize",
                                            mpl.rcParams["font.size"] * 0.78)),
                    zorder=float(note.get("zorder", 6)),
                    bbox=({"facecolor": "white", "edgecolor": "none",
                           "alpha": 0.9, "pad": 0.4}
                          if note.get("bbox", True) else None))
    for arrow in arrows or []:
        color = _geom_color(ctx, arrow.get("color"), _semantic(ctx, "ink"))
        ax.annotate("", xy=(float(arrow["x1"]), float(arrow["y1"])),
                    xytext=(float(arrow["x0"]), float(arrow["y0"])),
                    arrowprops={"arrowstyle": arrow.get("style", "-|>"),
                                "color": color,
                                "lw": float(arrow.get("lw", 0.9)),
                                "mutation_scale": float(arrow.get("scale", 8))},
                    zorder=float(arrow.get("zorder", 5)))
        if arrow.get("text"):
            tx = float(arrow.get("text_x",
                                 (float(arrow["x0"]) + float(arrow["x1"])) / 2))
            ty = float(arrow.get("text_y",
                                 (float(arrow["y0"]) + float(arrow["y1"])) / 2))
            ax.text(tx, ty, str(arrow["text"]), ha="center", va="bottom",
                    color=color,
                    fontsize=float(arrow.get("fontsize",
                                             mpl.rcParams["font.size"] * 0.72)),
                    zorder=float(arrow.get("zorder", 5)) + 1,
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.88, "pad": 0.3})
    if horizontal:
        ax.set_yticks(base, cats)
        ax.invert_yaxis()
        ax.set_xlabel(ylabel or ctx.L("value"))
        # In horizontal mode the value axis is x; xlabel names the category
        # axis (y).  Dropping it left horizontal panels mislabelled.
        if xlabel:
            ax.set_ylabel(xlabel)
    else:
        ax.set_xticks(base, cats)
        ax.set_ylabel(ylabel or ctx.L("value"))
        if xlabel:
            ax.set_xlabel(xlabel)
        rotation = rotate_labels
        if rotation == "auto":
            longest = max((len(str(c)) for c in cats), default=0)
            rotation = 35 if len(cats) >= 4 and longest > 6 else 0
        if rotation:
            for tick in ax.get_xticklabels():
                tick.set_rotation(float(rotation))
                tick.set_ha("right")
            ax.tick_params(axis="x", pad=2)
    clean(ax, grid="x" if horizontal else "y")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def date_numbers(values, fmt: str | None = None):
    """Convert date strings/dates/ordinals to matplotlib date numbers."""
    out = []
    for value in values:
        if isinstance(value, dt.datetime):
            parsed = value
        elif isinstance(value, dt.date):
            parsed = dt.datetime.combine(value, dt.time())
        elif isinstance(value, str):
            text = value.strip()
            parsed = (dt.datetime.strptime(text, fmt) if fmt
                      else dt.datetime.fromisoformat(text))
        else:
            parsed = dt.datetime.fromtimestamp(float(value))
        out.append(mdates.date2num(parsed))
    return np.asarray(out, float)


def format_date_axis(ax, *, fmt: str = "%m-%d", rotation: float = 0.0):
    """Use date ticks on an axis whose x values are date numbers."""
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
    ax.xaxis.set_major_formatter(mdates.DateFormatter(fmt))
    if rotation:
        for label in ax.get_xticklabels():
            label.set_rotation(rotation)
            label.set_ha("right")
    return ax


def stacked_composition(ax, categories: Sequence[str], components: Mapping[str, Sequence[float]],
                        ctx: Context, *, ylabel: str | None = None, title: str | None = None,
                        normalize: bool = False, legend: bool = True,
                        hatches: Sequence[str] | None = None,
                        show_values: bool = False, value_components: Sequence[str] | None = None,
                        value_fmt: str = "{:.1f}", value_min: float = 0.0,
                        label_size: float | None = None,
                        show_total: bool = False, total_fmt: str = "{:.1f}"):
    """Stacked composition; only use when the component sum is meaningful."""
    cats = list(categories)
    names = list(components)
    cols = _series(ctx)
    mat = np.vstack([np.asarray(components[n], float) for n in names])
    if mat.shape[1] != len(cats):
        raise ValueError("components must share the category length")
    if normalize:
        total = mat.sum(axis=0)
        mat = 100.0 * mat / np.where(total == 0, 1, total)
    hatch_pool = ["", "///", "...", "\\\\\\", "xx", "++"]
    hatch_values = list(hatch_pool if hatches is None else hatches)
    labelled = set(str(name) for name in (value_components or names))
    bottom = np.zeros(len(cats))
    x = np.arange(len(cats))
    for i, name in enumerate(names):
        face = cols[i % len(cols)]
        ax.bar(x, mat[i], bottom=bottom, color=face,
               edgecolor=_semantic(ctx, "ink"), linewidth=0.45,
               hatch=(hatch_values[i % len(hatch_values)] if hatch_values else ""),
               label=str(name), zorder=2)
        if show_values and str(name) in labelled:
            rgb = mpl.colors.to_rgb(face)
            light = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
            ink = "white" if light < 0.55 else _semantic(ctx, "ink")
            for j, value in enumerate(mat[i]):
                if abs(float(value)) < float(value_min):
                    continue
                ax.text(x[j], bottom[j] + value / 2.0,
                        value_fmt.format(float(value)), ha="center",
                        va="center", color=ink, zorder=5,
                        fontsize=float(label_size or
                                       mpl.rcParams["xtick.labelsize"] * 0.82))
        bottom += mat[i]
    if show_total:
        for j, value in enumerate(bottom):
            ax.text(x[j], value, total_fmt.format(float(value)), ha="center",
                    va="bottom", color=_semantic(ctx, "ink"), zorder=5,
                    fontsize=float(label_size or
                                   mpl.rcParams["xtick.labelsize"] * 0.86))
    ax.set_xticks(x, cats)
    ax.set_ylabel(ylabel or (ctx.L("share") if normalize else ctx.L("value")))
    clean(ax)
    if legend:
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=True,
                  borderaxespad=0, fontsize=mpl.rcParams["legend.fontsize"])
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def correlation_matrix(ax, variables: Sequence[str], matrix, ctx: Context, *,
                       lower: bool = True, title: str | None = None,
                       colorbar_label: str | None = None):
    """Correlation matrix, zero-centred, optional lower triangle."""
    a = np.asarray(matrix, float)
    if a.shape != (len(variables), len(variables)):
        raise ValueError("matrix shape must match variables")
    a = a.copy()
    if lower:
        a[np.triu_indices_from(a, k=1)] = np.nan
    cmap = mpl.colormaps["RdBu_r"].copy()
    cmap.set_bad("white")
    im = ax.imshow(np.ma.masked_invalid(a), cmap=cmap, vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(variables)), variables, rotation=45, ha="right")
    ax.set_yticks(range(len(variables)), variables)
    ax.tick_params(length=0)
    for i in range(len(variables)):
        for j in range(len(variables)):
            if np.isfinite(a[i, j]) and len(variables) <= 12:
                ax.text(j, i, f"{a[i, j]:.2f}", ha="center", va="center",
                        fontsize=mpl.rcParams["xtick.labelsize"] * 0.82,
                        color="white" if abs(a[i, j]) > 0.6 else _semantic(ctx, "ink"))
    cb = ax.figure.colorbar(im, ax=ax, label=colorbar_label or ctx.L("correlation"), shrink=.85)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    for s in ax.spines.values():
        s.set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def scatter_matrix(fig, data: Mapping[str, Sequence[float]], ctx: Context, *,
                   variables: Sequence[str] | None = None):
    """Small correlation pair-grid: lower scatter, diagonal histogram, upper r."""
    names = list(variables or data)
    k = len(names)
    gs = fig.add_gridspec(k, k, hspace=0.08, wspace=0.08)
    axes = np.empty((k, k), dtype=object)
    cols = _series(ctx)
    for i, yi in enumerate(names):
        for j, xj in enumerate(names):
            ax = fig.add_subplot(gs[i, j])
            axes[i, j] = ax
            xv = np.asarray(data[xj], float)
            yv = np.asarray(data[yi], float)
            if i == j:
                ax.hist(xv, bins=24, color=cols[i % len(cols)], alpha=0.75, edgecolor="white")
            elif i > j:
                ax.scatter(xv, yv, s=5, color=cols[0], alpha=0.35, linewidth=0, rasterized=True)
            else:
                r = float(np.corrcoef(xv, yv)[0, 1])
                ax.text(0.5, 0.5, f"r: {r:.2f}", ha="center", va="center",
                        transform=ax.transAxes,
                        fontsize=mpl.rcParams["xtick.labelsize"] * 0.9)
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
            if i == k - 1:
                ax.set_xlabel(xj, fontsize=mpl.rcParams["xtick.labelsize"] * 0.9)
            if j == 0:
                ax.set_ylabel(yi, fontsize=mpl.rcParams["xtick.labelsize"] * 0.9)
            ax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"] * 0.75)
            clean(ax, grid=None)
    return axes


# recipes: diagnostics, model evaluation, 3D
def prediction_marginal(fig, observed, predicted, ctx: Context, *,
                        xlabel: str | None = None, ylabel: str | None = None,
                        bins: int = 28):
    """Joint prediction-observation scatter with marginal distributions."""
    obs = np.asarray(observed, float)
    pred = np.asarray(predicted, float)
    if obs.shape != pred.shape:
        raise ValueError("observed and predicted must be paired")
    gs = fig.add_gridspec(2, 2, width_ratios=[4, 1], height_ratios=[1, 4],
                          hspace=0.05, wspace=0.05)
    ax = fig.add_subplot(gs[1, 0])
    top = fig.add_subplot(gs[0, 0], sharex=ax)
    right = fig.add_subplot(gs[1, 1], sharey=ax)
    lo = float(min(obs.min(), pred.min()))
    hi = float(max(obs.max(), pred.max()))
    hb = ax.hexbin(obs, pred, gridsize=34, mincnt=1, cmap="Blues", linewidths=0,
                   rasterized=True)
    ax.plot([lo, hi], [lo, hi], color=_semantic(ctx, "muted"), ls="--", lw=0.8)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_xlabel(xlabel or ctx.L("observed"))
    ax.set_ylabel(ylabel or ctx.L("predicted"))
    top.hist(obs, bins=bins, color=_series(ctx)[0], alpha=0.65, edgecolor="white")
    top.axis("off")
    right.hist(pred, bins=bins, orientation="horizontal", color=_series(ctx)[1],
               alpha=0.65, edgecolor="white")
    right.axis("off")
    rmse = float(np.sqrt(np.mean((pred - obs) ** 2)))
    ss = float(np.sum((obs - obs.mean()) ** 2))
    r2 = 1 - float(np.sum((pred - obs) ** 2)) / ss if ss > 0 else float("nan")
    ax.text(0.03, 0.97, f"n {len(obs):,}\nRMSE {rmse:.3g}\nR² {r2:.3f}",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 2})
    cb = fig.colorbar(hb, ax=ax, orientation="horizontal", pad=0.10, shrink=0.55)
    cb.set_label(ctx.L("count"), fontsize=mpl.rcParams["legend.fontsize"])
    clean(ax)
    return ax, top, right


def _roc_points(y_true, y_score):
    """ROC points without scikit-learn (the project does not require it)."""
    y = np.asarray(y_true).astype(float)
    score = np.asarray(y_score, float)
    if y.ndim != 1 or score.ndim != 1 or y.shape != score.shape:
        raise ValueError("ROC needs one-dimensional y_true and y_score of equal length")
    if not np.all(np.isin(y, (0.0, 1.0))):
        raise ValueError("y_true must be binary 0/1")
    order = np.argsort(-score, kind="mergesort")
    y, score = y[order], score[order]
    # One point per distinct score (ties are a single threshold).
    last = np.r_[np.where(np.diff(score))[0], len(score) - 1]
    tps = np.cumsum(y)[last]
    fps = (last + 1) - tps
    positives = float(y.sum())
    negatives = float(len(y) - positives)
    if positives == 0 or negatives == 0:
        raise ValueError("ROC needs both positive and negative examples")
    return (np.r_[0.0, fps / negatives], np.r_[0.0, tps / positives])


def _auc(fpr, tpr) -> float:
    return float(np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2.0))


def roc_panel(ax, curves: Mapping[str, tuple], ctx: Context, *,
              title: str | None = None):
    """ROC curves from real labels.  ``curves`` maps name -> (y_true, y_score)."""
    cols = _series(ctx)
    for i, (name, (y_true, y_score)) in enumerate(curves.items()):
        fpr, tpr = _roc_points(y_true, y_score)
        area = _auc(fpr, tpr)
        ax.plot(fpr, tpr, color=cols[i % len(cols)], lw=1.3,
                label=f"{name}（AUC {area:.2f}）")
    ax.plot([0, 1], [0, 1], color=_semantic(ctx, "muted"), ls=":", lw=0.8)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(ctx.L("false_positive_rate"))
    ax.set_ylabel(ctx.L("true_positive_rate"))
    ax.legend(loc="lower right", fontsize=mpl.rcParams["legend.fontsize"])
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def taylor_panel(ax, models: Sequence[str], correlation: Sequence[float],
                 std_ratio: Sequence[float], ctx: Context, *, title: str | None = None,
                 label_points: bool = True):
    """Taylor diagram drawn in Cartesian coordinates (a clean quarter circle).

    Radial distance is the standard-deviation ratio; the angle is arccos(r).
    Plotting it on a normal Axes avoids the overlapping polar tick labels that
    a raw ``projection='polar'`` produces when the panel is small.
    """
    corr = np.clip(np.asarray(correlation, float), -1, 1)
    ratio = np.asarray(std_ratio, float)
    theta = np.arccos(corr)
    x = ratio * np.cos(theta)
    y = ratio * np.sin(theta)
    rmax = max(1.05, float(np.nanmax(ratio)) * 1.12)
    grid = _semantic(ctx, "grid")
    line = _semantic(ctx, "line")
    ink = _semantic(ctx, "ink")
    cols = _series(ctx)

    ax.set_aspect("equal")
    ax.set_xlim(-0.02, rmax * 1.08)
    ax.set_ylim(-0.02, rmax * 1.08)

    arcs = np.linspace(0, np.pi / 2, 240)
    for r in np.linspace(rmax / 4, rmax, 4):
        ax.plot(r * np.cos(arcs), r * np.sin(arcs), color=grid, lw=0.65, zorder=0)
        ax.text(r * 0.70, r * 0.70, f"{r:.1f}", color=line,
                fontsize=mpl.rcParams["xtick.labelsize"],
                ha="center", va="center", zorder=1)
    for c in (0.90, 0.95, 0.99):
        th = np.arccos(c)
        ax.plot([0, rmax * np.cos(th)], [0, rmax * np.sin(th)],
                color=grid, lw=0.65, zorder=0)
        ax.text(rmax * 1.01 * np.cos(th), rmax * 1.01 * np.sin(th), f"{c:.2f}",
                color=line, fontsize=mpl.rcParams["xtick.labelsize"],
                ha="left", va="bottom", clip_on=False, zorder=1)
    ax.plot([0, rmax], [0, 0], color=line, lw=0.8, zorder=1)
    ax.plot([0, 0], [0, rmax], color=line, lw=0.8, zorder=1)
    ax.scatter([1.0], [0.0], marker="*", s=62, color=ink, zorder=5)
    ax.annotate(ctx.L("reference_point"), xy=(1.0, 0.0), xytext=(4, -12), textcoords="offset points",
                fontsize=mpl.rcParams["legend.fontsize"], color=ink)
    for i, name in enumerate(models):
        ax.scatter(x[i], y[i], s=26, color=cols[i % len(cols)],
                   edgecolor="white", linewidth=0.4, zorder=4)
        if label_points:
            ax.annotate(str(name), xy=(x[i], y[i]), xytext=(4, 4),
                        textcoords="offset points",
                        fontsize=mpl.rcParams["legend.fontsize"] * 0.82,
                        color=cols[i % len(cols)])
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=6)
    return ax

def radar_panel(ax, categories: Sequence[str], series: Mapping[str, Sequence[float]],
                ctx: Context, *, normalize: bool = False, title: str | None = None,
                legend: bool = True):
    """Radar fingerprint for 3-8 metrics; values must be comparable.

    A radar needs a polar Axes.  Silently drawing the same data on a
    rectilinear Axes produces a misleading sawtooth, so fail loudly instead.
    """
    if getattr(ax, "name", "") != "polar":
        raise ValueError("radar_panel requires a polar Axes; use fig.add_axes(..., projection='polar')")
    cats = list(categories)
    k = len(cats)
    angles = np.linspace(0, 2 * np.pi, k, endpoint=False).tolist()
    angles += angles[:1]
    cols = _series(ctx)
    mat = np.vstack([np.asarray(series[name], float) for name in series])
    if normalize:
        denom = np.nanmax(np.abs(mat), axis=0)
        mat = mat / np.where(denom == 0, 1, denom)
    for i, name in enumerate(series):
        vals = mat[i].tolist() + [mat[i][0]]
        ax.plot(angles, vals, color=cols[i % len(cols)], lw=1.2, label=str(name))
        ax.fill(angles, vals, color=cols[i % len(cols)], alpha=0.10)
    ax.set_xticks(angles[:-1], cats)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels([])
    ax.set_ylim(0, max(1.0, float(np.nanmax(mat)) * 1.12))
    ax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"])
    if legend:
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.12),
                  fontsize=mpl.rcParams["legend.fontsize"])
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=12)
    return ax


def surface3d_panel(ax, x, y, z, ctx: Context, *, quantity: str = "response_surface",
                    colorbar_label: str | None = None, projection_ax=None,
                    view: tuple[float, float] | None = None, title: str | None = None,
                    xlabel: str | None = None, ylabel: str | None = None,
                    zlabel: str | None = None, level: float | None = None,
                    level_color: str | None = None, colorbar: bool = True,
                    cmap: str | None = None, vmin=None, vmax=None,
                    gamma: float | None = None, edgecolor: str | None = None,
                    linewidth: float | None = None, shade: bool | None = None,
                    antialiased: bool | None = None, unit: str = ""):
    """3D data surface, not a waterfall.  Pair it with a 2D projection.

    ``level`` draws the first intersection of the surface with that value
    (e.g. a threshold front) as a 3-D line; it is computed on the full
    grid before the surface's row/column subsampling.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    cmap = field_cmap(ctx, quantity, unit=unit,
                      colorbar_label=colorbar_label or zlabel, cmap=cmap)
    # A 3-D panel already carries the scale on its z axis; a colour bar duplicating
    # it squeezes into the z tick labels in a narrow slot (q2_props).  Callers can
    # switch it off with `options.colorbar=false`.
    charts.surface3d(ax, x, y, z, colorbar_label=colorbar_label or ctx.L("diffusivity"),
                     quantity=quantity, cmap=cmap, vmin=vmin, vmax=vmax,
                     gamma=gamma, edgecolor=edgecolor, linewidth=linewidth,
                     shade=shade, antialiased=antialiased, colorbar=bool(colorbar) and projection_ax is None,
                     level=level, level_color=level_color,
                     view=view or (ctx.tokens.get("surface3d") or {}).get("view"))
    ax.set_xlabel(xlabel or ctx.L("moisture_short"))
    ax.set_ylabel(ylabel or ctx.L("temperature"))
    ax.set_zlabel(zlabel or ctx.L("diffusivity_log"))
    # mplot3d 把 ScalarFormatter 的 1e-8 偏移量贴在轴末端，常与轴标题叠成
    # “D / (m²/s 1e-8”。量级改由调用方写进轴标题；偏移量本身不再重复。
    ax.zaxis.get_offset_text().set_visible(False)
    if projection_ax is not None:
        charts.response(projection_ax, x, y, z, colorbar_label=colorbar_label or ctx.L("diffusivity"),
                        quantity=quantity, cmap=cmap, vmin=vmin, vmax=vmax,
                        gamma=gamma)
        projection_ax.set_xlabel(xlabel or ctx.L("moisture_short"))
        projection_ax.set_ylabel(ylabel or ctx.L("temperature"))
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def trajectory_panel(ax, x, y, ctx: Context, *, order=None, time=None,
                     xlabel: str | None = None, ylabel: str | None = None,
                     title: str | None = None, stride: int = 1,
                     point_size: float = 14):
    """Ordered state trajectory, optionally coloured by time.

    ``stride`` thins only the coloured markers (the line keeps every point):
    a 3000-point time series otherwise paints a thick opaque band.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if order is not None:
        x, y = x[order], y[order]
        if time is not None:
            time = np.asarray(time, float)[order]
    if time is None:
        ax.plot(x, y, color=_series(ctx)[0], lw=1.4)
    else:
        t = np.asarray(time, float)
        step = max(1, int(stride or 1))
        sc = ax.scatter(x[::step], y[::step], c=t[::step], cmap="viridis",
                        s=float(point_size or 14), zorder=2)
        ax.plot(x, y, color=_semantic(ctx, "muted"), lw=0.6, alpha=0.6, zorder=1)
        cb = ax.figure.colorbar(sc, ax=ax, label=ctx.L("time_h"), shrink=.85)
        cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    ax.scatter([x[0]], [y[0]], s=30, color=_semantic(ctx, "positive"), zorder=3)
    ax.scatter([x[-1]], [y[-1]], s=30, color=_semantic(ctx, "warn"), zorder=3)
    ax.set_xlabel(xlabel or ctx.L("value"))
    ax.set_ylabel(ylabel or ctx.L("value"))
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def convergence_panel(ax, resolution, values, ctx: Context, *, reference: float | None = None,
                      xlabel: str | None = None, ylabel: str | None = None,
                      logx: bool = False, logy: bool = False,
                      normalize: bool = False, band_pct: float | None = None,
                      vline: Mapping | None = None, value_labels: bool = False,
                      value_fmt: str = "{:+.3f}", title: str | None = None):
    """Convergence curve with an optional reference/±band and delivery grid.

    ``normalize=True`` plots values/reference, so several absolute metric
    series become a dimensionless plateau at 1.  ``band_pct`` then draws the
    claimed tolerance band (±1% means 0.99–1.01); ``vline`` marks the grid
    actually delivered (e.g. N=800 / N=200).
    """
    x = np.asarray(resolution, float)
    y = np.asarray(values, float)
    if normalize:
        if reference is None:
            raise ValueError("convergence normalize needs a reference value")
        y = y / float(reference)
    ax.plot(x, y, color=_series(ctx)[0], marker="o", ms=4, lw=1.3, zorder=3)
    center = 1.0 if normalize else (float(reference) if reference is not None else 0.0)
    if band_pct:
        half = abs(float(band_pct)) / 100.0 * (abs(center) if center else 1.0)
        ax.axhspan(center - half, center + half, color=_semantic(ctx, "grid"),
                   alpha=0.85, zorder=0)
    if normalize or reference is not None:
        ax.axhline(center, color=_semantic(ctx, "line"), ls="--", lw=0.8, zorder=1)
    if value_labels:
        xmax = float(np.nanmax(x))
        for xv, yv in zip(x, y):
            right = float(xv) >= xmax
            ax.annotate(str(value_fmt).format(float(yv)), xy=(float(xv), float(yv)),
                        xytext=(-4 if right else 4, 5), textcoords="offset points",
                        ha="right" if right else "left",
                        va="bottom", fontsize=mpl.rcParams["xtick.labelsize"] * 0.95,
                        color=_semantic(ctx, "line"), zorder=5)
    if logx:
        ax.set_xscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{v:g}" for v in x])
        ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    if logy:
        ax.set_yscale("log")
    if isinstance(vline, Mapping) and vline.get("x") is not None:
        xv = float(vline["x"])
        ax.axvline(xv, color=_semantic(ctx, "warn"), ls=":", lw=1.0, zorder=2)
        if vline.get("label"):
            ax.annotate(str(vline["label"]), xy=(xv, 1.01),
                        xycoords=("data", "axes fraction"), xytext=(0, 0),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=mpl.rcParams["legend.fontsize"],
                        color=_semantic(ctx, "warn"))
    ax.set_xlabel(xlabel or ctx.L("mesh"))
    ax.set_ylabel(ylabel or ctx.L("dry_time"))
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


@scientific_component("radial_control_volumes")
def radial_control_volumes(ax, ctx: Context, *, radius: float = 2.0,
                           n_rings: int = 10,
                           labels: Mapping[str, str] | None = None,
                           title: str | None = None, show_flux: bool = True):
    """Circular cross-section with centre / interior / surface control volumes."""
    labels = dict(labels or {})
    radius = float(radius)
    if radius <= 0:
        raise ValueError("radius 必须为正数")
    n = max(4, int(n_rings))
    scale = 1.0 / radius
    R = radius * scale
    dr = R / n
    cx = cy = 0.0
    ink = _semantic(ctx, "ink")
    line = _semantic(ctx, "line")
    grid = _semantic(ctx, "grid")
    warn = _semantic(ctx, "warn")
    for index in range(1, n + 1):
        ax.add_patch(patches.Circle((cx, cy), index * dr, fill=False,
                                    ec=grid, lw=0.55, zorder=1))
    ax.add_patch(patches.Circle((cx, cy), dr / 2.0, facecolor="#FDE68A",
                                edgecolor="#B45309", lw=0.9, zorder=2))
    j = max(1, n // 2)
    lo, hi = (j - 0.5) * dr, (j + 0.5) * dr
    ax.add_patch(patches.Wedge((cx, cy), hi, 0, 360, width=hi - lo,
                               facecolor="#CCFBF1", edgecolor="#0F766E",
                               lw=0.9, zorder=2))
    ax.add_patch(patches.Wedge((cx, cy), R, 0, 360, width=dr,
                               facecolor="#FECACA", edgecolor="#B91C1C",
                               lw=0.9, alpha=0.85, zorder=2))
    ax.add_patch(patches.Circle((cx, cy), R, fill=False, ec=ink, lw=1.2,
                                zorder=3))
    ax.annotate("", xy=(R * 0.96, 0.0), xytext=(0.0, 0.0),
                arrowprops={"arrowstyle": "->", "color": line, "lw": 0.9,
                            "linestyle": (0, (3, 2))}, zorder=4)
    ax.text(R * 0.55, 0.06, "r", color=ink, fontsize=8)
    ax.text(0.02, -0.08, "O", color=ink, fontsize=8, ha="left")

    def _leader(text: str, xy, xytext, color: str, ha: str = "left") -> None:
        ax.annotate(str(text), xy=xy, xytext=xytext, color=color,
                    fontsize=6.9, ha=ha, va="center",
                    arrowprops={"arrowstyle": "-", "color": color,
                                "lw": 0.6, "shrinkA": 2, "shrinkB": 2},
                    zorder=6)

    _leader(labels.get("center") or ctx.L("center_cv"),
            (dr * 0.22, dr * 0.22), (-1.02, 0.82), "#B45309", ha="right")
    _leader(labels.get("interior") or ctx.L("interior_cv"),
            (hi * np.cos(np.pi / 5), hi * np.sin(np.pi / 5)),
            (1.02, 0.98), "#0F766E")
    _leader(labels.get("surface") or ctx.L("surface_cv"),
            (R * np.cos(-np.pi / 5), R * np.sin(-np.pi / 5)),
            (1.02, -0.94), "#B91C1C")
    if show_flux:
        heat = labels.get("heat") or ctx.L("heat_flux")
        moisture = labels.get("moisture") or ctx.L("moisture_flux")
        for x in (-0.55, 0.0, 0.55):
            ytop = np.sqrt(max(R * R - x * x, 0.0))
            ybot = -ytop
            ax.add_patch(FancyArrowPatch(
                (x, 1.30), (x, ytop + 0.06), arrowstyle="-|>",
                mutation_scale=8, color="#B45309", lw=1.0, zorder=5,
                clip_on=False))
            ax.add_patch(FancyArrowPatch(
                (x, ybot - 0.06), (x, -1.30), arrowstyle="-|>",
                mutation_scale=8, color="#0F4D92", lw=1.0, zorder=5,
                clip_on=False))
        ax.text(0.0, 1.36, heat, ha="center", va="bottom",
                color="#B45309", fontsize=7.2)
        ax.text(0.0, -1.36, moisture, ha="center", va="top",
                color="#0F4D92", fontsize=7.2)
    ax.set_xlim(-1.32, 1.86)
    ax.set_ylim(-1.62, 1.52)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=3)


@scientific_component("radial_fv_strip")
def radial_fv_strip(ax, ctx: Context, *, radius: float = 2.0,
                    n_cells: int = 20,
                    labels: Mapping[str, str] | None = None,
                    title: str | None = None, show_env: bool = True):
    """Unwrap the radial grid into a 1-D finite-volume strip."""
    labels = dict(labels or {})
    radius = float(radius)
    if radius <= 0:
        raise ValueError("radius 必须为正数")
    n = max(6, int(n_cells))
    dr = radius / n
    ink = _semantic(ctx, "ink")
    line = _semantic(ctx, "line")
    grid = _semantic(ctx, "grid")
    y0, height = 0.0, 0.42
    j = n // 2
    for index in range(n):
        x = index * dr
        face = "#F1F5F9" if index % 2 == 0 else "white"
        if index == j:
            face = "#CCFBF1"
        ax.add_patch(Rectangle((x, y0), dr, height, facecolor=face,
                               edgecolor=grid, lw=0.5, zorder=1))
    ax.add_patch(Rectangle((0.0, y0), radius, height, fill=False,
                           ec=ink, lw=1.0, zorder=3))
    for index in range(n + 1):
        x = index * dr
        ax.plot([x, x], [y0, y0 + height], color=grid, lw=0.5, zorder=2)
    centers = [(index + 0.5) * dr for index in range(n)]
    ax.scatter(centers, np.full(n, y0 + height / 2.0), s=7.0, color=ink,
               edgecolor="white", linewidth=0.3, zorder=4)
    # highlighted cell faces and centre
    xl, xr = j * dr, (j + 1) * dr
    ax.plot([xl, xl], [y0 - 0.04, y0 + height + 0.04], color="#0F766E",
            lw=1.0, zorder=5)
    ax.plot([xr, xr], [y0 - 0.04, y0 + height + 0.04], color="#0F766E",
            lw=1.0, zorder=5)
    ax.scatter([(xl + xr) / 2.0], [y0 + height / 2.0], s=22.0,
               color="#0F766E", edgecolor="white", linewidth=0.5, zorder=6)
    for x, text, dx, dy, ha in (
            (xl, labels.get("left_face", "r_{j−1/2}"), -0.01, 0.14, "right"),
            ((xl + xr) / 2.0, labels.get("center", "r_j"), 0.0, 0.30, "center"),
            (xr, labels.get("right_face", "r_{j+1/2}"), 0.01, 0.14, "left")):
        ax.annotate(str(text), xy=(x, y0 + height + 0.02),
                    xytext=(x + dx, y0 + height + dy), ha=ha,
                    fontsize=6.6, color="#0F766E",
                    arrowprops={"arrowstyle": "-", "color": "#0F766E",
                                "lw": 0.55})
    # centre boundary
    ax.add_patch(Rectangle((0.0, y0 - 0.05), dr * 0.12, height + 0.10,
                           facecolor="#F59E0B", edgecolor="none", zorder=5))
    ax.annotate(labels.get("center_bc", "T_r, C_r: 0"),
                xy=(0.0, y0 + height + 0.02),
                xytext=(0.0, y0 + height + 0.30), ha="left",
                fontsize=6.6, color="#B45309",
                arrowprops={"arrowstyle": "-", "color": "#B45309",
                            "lw": 0.55})
    # surface boundary and environment
    ax.add_patch(Rectangle((radius - dr * 0.12, y0 - 0.05), dr * 0.12,
                           height + 0.10, facecolor="#DC2626",
                           edgecolor="none", zorder=5))
    ax.text(radius, y0 + height + 0.30, labels.get("surface_bc", "r: R"),
            ha="right", fontsize=6.6, color="#B91C1C")
    if show_env:
        ax.annotate("", xy=(radius + 0.22, y0 + height / 2.0),
                    xytext=(radius + 0.02, y0 + height / 2.0),
                    arrowprops={"arrowstyle": "-|>", "color": "#0F4D92",
                                "lw": 1.0}, zorder=5)
        ax.text(radius + 0.24, y0 + height / 2.0,
                labels.get("env") or ctx.L("env"), va="center", fontsize=6.6,
                color="#0F4D92")
    # node-number axis
    ynum = -0.22
    ax.plot([0.0, radius], [ynum, ynum], color=line, lw=0.7)
    ticks = sorted({0, j, n})
    for index in ticks:
        x = index * dr
        ax.plot([x, x], [ynum - 0.02, ynum + 0.02], color=line, lw=0.7)
        ax.text(x, ynum - 0.06, str(index), ha="center", va="top",
                fontsize=6.2, color=ink)
    ax.text(radius / 2.0, ynum - 0.19,
            labels.get("node_note") or ctx.L("node_note"),
            ha="center", va="top", fontsize=6.4, color=line)
    # radius axis
    yrad = -0.52
    ax.annotate("", xy=(radius, yrad), xytext=(0.0, yrad),
                arrowprops={"arrowstyle": "->", "color": ink, "lw": 0.7})
    for frac in (0.0, 0.5, 1.0):
        x = radius * frac
        ax.plot([x, x], [yrad - 0.02, yrad + 0.02], color=ink, lw=0.7)
        ax.text(x, yrad - 0.06, f"{radius * frac:g}", ha="center",
                va="top", fontsize=6.2, color=ink)
    ax.text(radius / 2.0, yrad - 0.19,
            labels.get("radius_axis") or ctx.L("radius_axis"), ha="center",
            va="top", fontsize=6.4, color=ink)
    ax.set_xlim(-0.12, radius + 0.40)
    ax.set_ylim(-0.80, 0.82)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=3)


@scientific_component("radial_fv_pair")
def radial_fv_pair(ax, ctx: Context, *, radius: float = 2.0,
                   n_rings: int = 10, n_cells: int = 20,
                   labels: Mapping[str, str] | None = None,
                   title: str | None = None,
                   font_scale: float = 1.0):
    """Two complementary schematics: control volumes + unwrapped FV strip."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    left = ax.inset_axes([0.00, 0.08, 0.46, 0.86])
    right = ax.inset_axes([0.50, 0.24, 0.50, 0.58])
    left._fma_panel_id = right._fma_panel_id = getattr(ax, "_fma_panel_id", "a")
    radial_control_volumes(left, ctx, radius=radius, n_rings=n_rings,
                           labels=labels, show_flux=True)
    radial_fv_strip(right, ctx, radius=radius, n_cells=n_cells,
                    labels=labels)
    if float(font_scale) != 1.0:
        seen = set()
        for host in (ax, left, right):
            for text in host.findobj(mpl.text.Text):
                if id(text) in seen:
                    continue
                seen.add(id(text))
                text.set_fontsize(float(text.get_fontsize()) * float(font_scale))
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=3)


def cylinder_radial_pair(ax, ctx: Context, *, radius: float = 2.0,
                         length: float = 25.0,
                         labels: Mapping[str, str] | None = None,
                         title: str | None = None):
    """Cylinder transfer geometry (left) + radial annulus control volume (right)."""
    labels = dict(labels or {})
    radius = float(radius)
    length = float(length)
    if radius <= 0 or length <= 0:
        raise ValueError("radius/length 必须为正数")
    ink = _semantic(ctx, "ink")
    line = _semantic(ctx, "line")
    grid = _semantic(ctx, "grid")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    left = ax.inset_axes([0.00, 0.12, 0.52, 0.76])
    right = ax.inset_axes([0.54, 0.12, 0.44, 0.76])

    # (a) longitudinal cylinder with heat/moisture boundary arrows
    left.set_xlim(0.0, 3.6)
    left.set_ylim(-0.45, 2.4)
    left.axis("off")
    x0, x1, yc, half = 0.55, 2.95, 1.1, 0.48
    left.add_patch(Rectangle((x0, yc - half), x1 - x0, 2 * half,
                             facecolor="#EFF6FF", edgecolor=ink, lw=1.0))
    left.add_patch(patches.Ellipse((x1, yc), 0.32, 2 * half, fill=False,
                                   ec=ink, lw=0.9))
    left.add_patch(patches.Arc((x0, yc), 0.32, 2 * half, theta1=90,
                               theta2=270, color=line, lw=0.8,
                               linestyle="--"))
    left.text((x0 + x1) / 2, yc + 0.06,
              labels.get("inside") or ctx.L("field_pair"),
              ha="center", va="center", fontsize=8.0, color=ink)
    for x in np.linspace(x0 + 0.25, x1 - 0.25, 5):
        left.add_patch(FancyArrowPatch(
            (x, 2.18), (x, yc + half + 0.03), arrowstyle="-|>",
            mutation_scale=7, color="#B45309", lw=1.0, zorder=4))
        left.add_patch(FancyArrowPatch(
            (x, yc - half - 0.03), (x, 0.18), arrowstyle="-|>",
            mutation_scale=7, color="#0F4D92", lw=1.0, zorder=4))
    left.text((x0 + x1) / 2, 2.26,
              labels.get("heat") or ctx.L("heat_air"),
              ha="center", va="bottom", fontsize=7.2, color="#B45309")
    left.text(x1 - 0.05, 1.98, "h", fontsize=8, color="#B45309", ha="left")
    left.text(x1 - 0.05, 0.08, "h_m", fontsize=8, color="#0F4D92", ha="left")
    left.annotate("", xy=(x0, yc + half + 0.22), xytext=(x0, yc),
                  arrowprops={"arrowstyle": "<->", "color": "#B45309",
                              "lw": 0.8}, annotation_clip=False)
    left.text(x0 - 0.08, yc + half + 0.12, f"R0: {radius:g} cm",
              ha="right", va="center", fontsize=7.0, color="#B45309")
    left.annotate("", xy=(x1, yc - half - 0.62), xytext=(x0, yc - half - 0.62),
                  arrowprops={"arrowstyle": "<->", "color": line, "lw": 0.8})
    left.text((x0 + x1) / 2, yc - half - 0.70,
              f"L: {length:g} cm", ha="center", va="top",
              fontsize=7.0, color=line)
    left.text((x0 + x1) / 2, yc - half + 0.12,
              labels.get("props", "ρ, c_p, k, D"), ha="center",
              va="bottom", fontsize=6.4, color=line)
    # radial annulus control volume
    right.set_xlim(-1.35, 1.35)
    right.set_ylim(-1.35, 1.35)
    right.set_aspect("equal")
    right.axis("off")
    R = 0.95
    inner = 0.66
    right.add_patch(patches.Circle((0, 0), R, facecolor="#F1F5F9",
                                    edgecolor=ink, lw=1.0))
    right.add_patch(patches.Wedge((0, 0), R, 0, 360, width=R - inner,
                                   facecolor="#CCFBF1", edgecolor="#0F766E",
                                   lw=0.9, alpha=0.9))
    right.add_patch(patches.Circle((0, 0), inner, fill=False,
                                   edgecolor=line, lw=0.7,
                                   linestyle="--"))
    right.add_patch(patches.Circle((0, 0), 0.025, color=ink, zorder=5))
    right.text(0.03, -0.08, "O", fontsize=8, color=ink, ha="left")
    right.annotate("", xy=(R, 0), xytext=(0, 0),
                   arrowprops={"arrowstyle": "->", "color": line, "lw": 0.9})
    right.text(R * 0.55, 0.10, "r", fontsize=8, color=ink,
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.72, "pad": 0.5})
    right.text(R * 0.82, -0.20, "R", fontsize=8, color="#B45309", ha="left",
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.72, "pad": 0.5})
    for angle in (65, 90, 115):
        rad = np.deg2rad(angle)
        x, y = R * np.cos(rad), R * np.sin(rad)
        right.add_patch(FancyArrowPatch(
            (x * 1.28, y * 1.28), (x, y), arrowstyle="-|>",
            mutation_scale=7, color="#B45309", lw=1.0, zorder=4))
    for angle in (245, 270, 295):
        rad = np.deg2rad(angle)
        x, y = R * np.cos(rad), R * np.sin(rad)
        right.add_patch(FancyArrowPatch(
            (x, y), (x * 1.25, y * 1.25), arrowstyle="-|>",
            mutation_scale=7, color="#0F4D92", lw=1.0, zorder=4))
    right.text(0.0, 1.20, labels.get("heat_in") or ctx.L("heat_in"),
               ha="center", fontsize=7.2, color="#B45309")
    right.text(0.0, -1.24, labels.get("moisture_out") or ctx.L("moisture_out"),
               ha="center", fontsize=7.2, color="#0F4D92")
    right.text(-0.95, 0.62, labels.get("annular_cv") or ctx.L("annular_cv"),
               fontsize=7.0, color="#0F766E", ha="left",
               bbox={"facecolor": "white", "edgecolor": "none",
                     "alpha": 0.78, "pad": 0.8})
    right.text(0.0, -1.38, labels.get("axis_symmetry") or ctx.L("axis_symmetry"),
               ha="center", va="top", fontsize=6.4, color=line)
    # key for the two sub-drawings
    ax.plot([0.06, 0.12], [0.035, 0.035], color="#B45309", lw=1.4,
            transform=ax.transAxes, clip_on=False)
    ax.text(0.13, 0.035,
            labels.get("heat_legend") or ctx.L("heat_conduction"),
            transform=ax.transAxes, va="center", fontsize=6.8,
            color="#B45309")
    ax.plot([0.56, 0.62], [0.035, 0.035], color="#0F4D92", lw=1.4,
            transform=ax.transAxes, clip_on=False)
    ax.text(0.63, 0.035,
            labels.get("moisture_legend") or ctx.L("moisture_transfer"),
            transform=ax.transAxes, va="center", fontsize=6.8,
            color="#0F4D92")
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=4)


def dual_axis_line(ax, x, left: Mapping[str, Sequence[float]],
                   right: Mapping[str, Sequence[float]], ctx: Context, *,
                   xlabel: str | None = None, ylabel_left: str | None = None,
                   ylabel_right: str | None = None,
                   spans: Sequence[Mapping] | None = None,
                   reference: Mapping | float | None = None,
                   markers: bool = True, legend: bool = True,
                   markevery: int | None = None,
                   left_step: bool = False, right_step: bool = False,
                   left_fill: bool = False, right_fill: bool = False,
                   fill_alpha: float = 0.18, fill_base: float = 0.0,
                   ls_left: str = "-", ls_right: str = "--",
                   date_axis: bool = False, date_format: str = "%m-%d",
                   date_fmt: str | None = None, date_rotate: float = 0.0):
    """Two line families on twin y axes, sharing one ordered x."""
    if date_axis:
        x = date_numbers(x, date_fmt)
    else:
        x = np.asarray(x, float)
    if x.ndim != 1 or x.size < 2:
        raise ValueError("x 至少需要两个点")
    if not left or not right:
        raise ValueError("left/right 各至少需要一条序列")
    colors = _series(ctx)
    ink = _semantic(ctx, "ink")
    line = _semantic(ctx, "line")
    grid = _semantic(ctx, "grid")
    markers_cycle = ["o", "s", "^", "D", "v", "P"]
    step = int(markevery) if markevery else max(1, x.size // 8)
    handles = []
    for index, (name, values) in enumerate(left.items()):
        values = np.asarray(values, float)
        if values.size != x.size:
            raise ValueError(f"left[{name!r}] 与 x 不等长")
        color = colors[index % len(colors)]
        handle, = ax.plot(x, values, color=color, lw=1.2,
                          ls=ls_left,
                          drawstyle="steps-post" if left_step else "default",
                          marker=markers_cycle[index % len(markers_cycle)]
                          if markers else None, markersize=2.8,
                          markevery=step,
                          markeredgecolor="white", markeredgewidth=0.3,
                          label=str(name))
        handles.append(handle)
        if left_fill:
            ax.fill_between(x, float(fill_base), values, color=color,
                            alpha=float(fill_alpha), linewidth=0,
                            step="post" if left_step else None, zorder=1)
    ax.set_xlabel(xlabel or "")
    ax.set_ylabel(ylabel_left or "", color=ink)
    ax.tick_params(axis="y", colors=ink)
    ax.grid(axis="y", color=grid, lw=0.55)
    ax.set_axisbelow(True)
    for side in ("top",):
        ax.spines[side].set_visible(False)
    ax2 = ax.twinx()
    offset = len(left)
    for index, (name, values) in enumerate(right.items()):
        values = np.asarray(values, float)
        if values.size != x.size:
            raise ValueError(f"right[{name!r}] 与 x 不等长")
        color = colors[(offset + index) % len(colors)]
        handle, = ax2.plot(x, values, color=color, lw=1.2, ls=ls_right,
                           drawstyle="steps-post" if right_step else "default",
                           marker=markers_cycle[(offset + index)
                                                % len(markers_cycle)]
                           if markers else None, markersize=2.8,
                           markevery=step,
                           markeredgecolor="white", markeredgewidth=0.3,
                           label=str(name))
        handles.append(handle)
        if right_fill:
            ax2.fill_between(x, float(fill_base), values, color=color,
                             alpha=float(fill_alpha), linewidth=0,
                             step="post" if right_step else None, zorder=1)
    ax2.set_ylabel(ylabel_right or "", color=ink)
    ax2.tick_params(axis="y", colors=ink)
    if date_axis:
        format_date_axis(ax, fmt=date_format, rotation=date_rotate)
    for side in ("top", "left", "bottom"):
        ax2.spines[side].set_visible(False)
    for span in spans or []:
        try:
            start, end = float(span["start"]), float(span["end"])
        except (KeyError, TypeError, ValueError):
            continue
        color = str(span.get("color") or "#FDE68A")
        ax.axvspan(start, end, color=color, alpha=0.22, lw=0, zorder=0)
        if span.get("label"):
            ymin, ymax = ax.get_ylim()
            ax.annotate("", xy=(end, ymax), xytext=(start, ymax),
                        arrowprops={"arrowstyle": "<->", "color": line,
                                    "lw": 0.7}, annotation_clip=False)
            ax.text((start + end) / 2.0, ymax,
                    str(span["label"]), ha="center", va="bottom",
                    fontsize=7.2, color=ink, clip_on=False)
    ref_value, ref_label = None, None
    if isinstance(reference, Mapping):
        ref_value = reference.get("value")
        ref_label = reference.get("label")
    elif reference is not None:
        ref_value = reference
    if ref_value is not None:
        ax.axhline(float(ref_value), color=line, lw=0.8, ls="--",
                   label=str(ref_label) if ref_label else None)
    if legend and handles:
        labels = [handle.get_label() for handle in handles]
        ax.legend(handles, labels, loc="best", frameon=False, fontsize=7.0)
    return ax


def phase_timeline(ax, x, y, phases: Sequence[Mapping], ctx: Context, *,
                   xlabel: str | None = None, ylabel: str | None = None,
                   reference: Mapping | float | None = None,
                   transition: Mapping | None = None,
                   title: str | None = None,
                   colors: Sequence[str] | None = None):
    """One series with shaded phases, top brackets and a regime transition."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.size != y.size or x.size < 2:
        raise ValueError("x/y 必须等长且至少两个点")
    ink = _semantic(ctx, "ink")
    line = _semantic(ctx, "line")
    grid = _semantic(ctx, "grid")
    palette = list(colors or ["#DBEAFE", "#FEF3C7", "#DCFCE7", "#FCE7F3"])
    ax.plot(x, y, color=_series(ctx)[0], lw=1.3, zorder=3)
    ymin, ymax = float(np.nanmin(y)), float(np.nanmax(y))
    pad = 0.08 * (ymax - ymin or 1.0)
    bracket_y = ymax + 1.4 * pad
    for index, phase in enumerate(phases or []):
        try:
            start, end = float(phase["start"]), float(phase["end"])
        except (KeyError, TypeError, ValueError):
            continue
        ax.axvspan(start, end, color=palette[index % len(palette)],
                   alpha=0.55, lw=0, zorder=0)
        if phase.get("label"):
            ax.annotate("", xy=(end, bracket_y), xytext=(start, bracket_y),
                        arrowprops={"arrowstyle": "<->", "color": line,
                                    "lw": 0.7}, annotation_clip=False)
            ax.text((start + end) / 2.0, bracket_y,
                    str(phase["label"]), ha="center", va="bottom",
                    fontsize=8.0, color=ink, clip_on=False)
    ref_value, ref_label = None, None
    if isinstance(reference, Mapping):
        ref_value = reference.get("value")
        ref_label = reference.get("label")
    elif reference is not None:
        ref_value = reference
    if ref_value is not None:
        ax.axhline(float(ref_value), color="#0F766E", lw=0.9, ls="--",
                   label=str(ref_label) if ref_label else None)
    if isinstance(transition, Mapping) and transition.get("x") is not None:
        tx = float(transition["x"])
        ax.axvline(tx, color="#B91C1C", lw=0.9, ls="--")
        if transition.get("label"):
            ax.text(tx, ymin - 0.6 * pad, str(transition["label"]),
                    color="#B91C1C", fontsize=8.0, ha="left", va="top")
    ax.set_xlabel(xlabel or "")
    ax.set_ylabel(ylabel or "")
    ax.set_ylim(ymin - pad, bracket_y + 1.0 * pad)
    ax.grid(axis="y", color=grid, lw=0.55)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if ref_label:
        ax.legend(loc="best", frameon=False, fontsize=7.0)
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=4)
    return ax


def polar_field_section(ax, r, values, ctx: Context, *,
                        quantity: str = "value",
                        unit: str = "", levels: int = 12,
                        contours: bool = True,
                        title: str | None = None, cmap=None):
    """Circular cross-section filled contour from one radial profile."""
    r = np.asarray(r, float)
    values = np.asarray(values, float)
    if r.ndim != 1 or values.ndim != 1 or r.size != values.size:
        raise ValueError("r/values 必须是一维且等长")
    if r.size < 3:
        raise ValueError("径向剖面至少需要三个点")
    order = np.argsort(r)
    r, values = r[order], values[order]
    if float(r[0]) < 0.0:
        raise ValueError("半径不能为负")
    theta = np.linspace(0.0, 2.0 * np.pi, 181)
    radius, angle = np.meshgrid(r, theta)
    x = radius * np.cos(angle)
    y = radius * np.sin(angle)
    z = np.broadcast_to(values, radius.shape)
    cmap = field_cmap(ctx, quantity, unit=unit, cmap=cmap)
    filled = ax.contourf(x, y, z, levels=int(levels), cmap=cmap)
    if contours:
        lines = ax.contour(x, y, z, levels=min(int(levels), 6),
                           colors="white", linewidths=0.45, alpha=0.75)
        ax.clabel(lines, inline=True, fontsize=8.0, fmt="%.3g",
                  colors="#1F2937")
    ax.add_patch(patches.Circle((0.0, 0.0), float(r[-1]), fill=False,
                                ec=_semantic(ctx, "line"), lw=0.9))
    ax.set_aspect("equal")
    ax.axis("off")
    try:
        quantity_label = ctx.L(str(quantity))
    except (KeyError, ValueError):
        quantity_label = str(quantity)
    label = f"{quantity_label} / {unit}" if unit else quantity_label
    cb = ax.figure.colorbar(filled, ax=ax, label=label, shrink=0.82)
    cb.ax.tick_params(labelsize=8.0)
    if title:
        ax.set_title(str(title), loc="left", fontweight="bold", pad=4)
    return ax


_TIMELINE_KEYS = {
    "center": "center", "surface": "surface", "mean": "average",
    "average": "average", "front": "front", "dry_front": "dry_front",
    "start": "start", "end": "end", "event": "event",
}


def _timeline_label(name, ctx: Context) -> str:
    text = str(name).strip()
    key = text.lower()
    mapped = _TIMELINE_KEYS.get(key) or _TIMELINE_KEYS.get(key.split("_")[-1])
    return ctx.L(mapped) if mapped else text


def timeline_panel(ax, events: Mapping[str, float], ctx: Context, *, title: str | None = None,
                   xlabel: str | None = None, time_fmt: str = "{:g}"):
    """Event timeline; labels alternate above and below the axis."""
    names = list(events)
    display = [_timeline_label(name, ctx) for name in names]
    times = [float(events[n]) for n in names]
    ax.axhline(0, color=_semantic(ctx, "line"), lw=1.0)
    for i, (name, t) in enumerate(zip(display, times)):
        ax.plot([t, t], [-0.08, 0.08], color=_series(ctx)[i % len(_series(ctx))], lw=1.2)
        ax.scatter([t], [0], s=18, color=_series(ctx)[i % len(_series(ctx))], zorder=3)
        ax.text(t, 0.15 if i % 2 == 0 else -0.22,
                f"{name}\n{time_fmt.format(t)} h",
                ha="center", va="bottom" if i % 2 == 0 else "top",
                fontsize=mpl.rcParams["legend.fontsize"])
    ax.margins(x=0.15)
    ax.set_ylim(-0.5, 0.5)
    ax.set_yticks([])
    ax.set_xlabel(xlabel or ctx.L("time_h"))
    clean(ax, grid=None)
    for s in ax.spines.values():
        s.set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


# recipes: schematic
def cylinder_schematic(ax, radius_cm: float, profile, ctx: Context, *,
                       length_cm: float = 8.0, title: str | None = None,
                       cmap_name: str | None = None, annotate: bool = True):
    """Longitudinal cutaway of a cylinder, mirrored moisture field, flux arrows."""
    r = np.asarray(profile, float)
    nr = len(r)
    nx, ny = 700, 240
    xs = np.linspace(0, length_cm, nx)
    ys = np.linspace(-radius_cm, radius_cm, ny)
    # r=0 at the centreline, r=radius at the wall
    rr = np.abs(ys)[:, None] / radius_cm * np.ones((1, nx))
    field = np.interp(rr.ravel(), np.linspace(0, 1, nr), r).reshape(ny, nx)
    cmap = mpl.colormaps[cmap_name or ctx.tokens.get("cylinder_cmap") or "Blues"]
    norm = PowerNorm(0.6, vmin=float(np.nanmin(field)), vmax=float(np.nanmax(field)))
    ax.imshow(field, extent=[0, length_cm, -radius_cm, radius_cm], origin="lower",
              aspect="auto", cmap=cmap, norm=norm, interpolation="bilinear", zorder=1)
    ax.add_patch(Rectangle((0, -radius_cm), length_cm, 2 * radius_cm, fill=False,
                           ec=_semantic(ctx, "line"), lw=1.0, zorder=3))
    ax.add_patch(patches.Ellipse((length_cm, 0), 0.45, 2 * radius_cm,
                                 fill=False, ec=_semantic(ctx, "line"), lw=0.9, zorder=3))
    if annotate:
        for x in np.linspace(1.0, length_cm - 0.8, 5):
            ax.add_patch(FancyArrowPatch((x, radius_cm), (x, radius_cm * 1.22),
                                         arrowstyle="-|>", mutation_scale=7,
                                         color=_semantic(ctx, "highlight"), lw=0.9,
                                         zorder=5, clip_on=False))
        ax.text(length_cm / 2, radius_cm * 1.30, ctx.L("evaporation_boundary"),
                ha="center", va="bottom", fontsize=mpl.rcParams["legend.fontsize"],
                color=_semantic(ctx, "highlight"))
        ax.annotate("", xy=(length_cm * 0.12, -radius_cm * 1.18),
                    xytext=(length_cm * 0.88, -radius_cm * 1.18),
                    arrowprops=dict(arrowstyle="<->", color=_semantic(ctx, "line"), lw=0.8))
        ax.text(length_cm / 2, -radius_cm * 1.30, f"{ctx.L('length')} {length_cm:g} cm",
                ha="center", va="top", fontsize=mpl.rcParams["legend.fontsize"])
        ax.annotate("", xy=(length_cm * 0.94, -radius_cm * 0.55),
                    xytext=(length_cm * 0.94, radius_cm * 0.55),
                    arrowprops=dict(arrowstyle="<->", color=_semantic(ctx, "line"), lw=0.8))
        ax.text(length_cm * 0.98, 0, f"{ctx.L('radius')} {radius_cm:g} cm", rotation=90,
                va="center", ha="left", fontsize=mpl.rcParams["legend.fontsize"])
    ax.set_xlim(-0.6, length_cm + 0.9)
    ax.set_ylim(-radius_cm * 1.55, radius_cm * 1.55)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


# layout and delivery
def grid_layout(fig, *, rows: int, cols: int, **kwargs):
    """Thin wrapper for an equal-weight panel grid."""
    return fig.add_gridspec(rows, cols, **kwargs)


def hero_layout(fig, ctx: Context, *, width_mm: float | None = None,
                height_mm: float | None = None, hero_fraction: float = 0.55,
                n_evidence: int = 3):
    """Return ``(hero_rect, [evidence_rects])`` in millimetres.

    This is a planning helper, not a renderer.  Callers place their own Axes
    with :func:`axes_mm` so a hero panel can be any recipe.
    """
    w = float(width_mm or ctx.width_mm)
    h = float(height_mm or ctx.height_mm)
    margin = float((ctx.tokens.get("composition") or {}).get("margin_mm", 6.0))
    gutter = float((ctx.tokens.get("composition") or {}).get("gutter_mm", 4.0))
    hero_w = (w - 2 * margin - gutter) * hero_fraction
    side_w = w - 2 * margin - gutter - hero_w
    hero = (margin, margin, hero_w, h - 2 * margin)
    side_h = (h - 2 * margin - gutter * (n_evidence - 1)) / max(1, n_evidence)
    evidence = [(margin + hero_w + gutter, margin + i * (side_h + gutter), side_w, side_h)
                for i in range(n_evidence)]
    return hero, evidence


def write_source_data(root: str | Path, figure_id: str, panel: str,
                      header: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """Write one tidy CSV per panel and return its project-relative path."""
    import re
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", str(figure_id)):
        raise ValueError(f"figure id 不合法：{figure_id!r}")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", str(panel)):
        raise ValueError(f"面板 id 不合法：{panel!r}")
    root = Path(root)
    rel = Path("figures") / "source_data" / f"{figure_id}__{panel}.csv"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(list(header))
        for row in rows:
            writer.writerow(list(row))
    return rel.as_posix()


def _write_json(path: str | Path, data) -> None:
    """Atomic JSON write (the same pattern as lib.visualization.evidence)."""
    import uuid
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _normalise_arrays(arrays: Mapping[str, object]) -> dict:
    import re
    import numpy as _np
    clean = {}
    for name, value in arrays.items():
        name = str(name)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError(f"bundle 字段名不合法：{name!r}（只能字母/数字/_，且不以数字开头）")
        if name == "file":
            # `numpy.savez_compressed(file, **arrays)` binds `file` to its own
            # output parameter — a bundle field named `file` would raise
            # "multiple values for argument 'file'".  Make it a clear error.
            raise ValueError("bundle 字段名不能是 'file'（与 numpy.savez 的参数冲突），请改名")
        arr = _np.asarray(value)
        if arr.dtype == object:
            try:
                arr = _np.asarray(value, dtype=str)
            except Exception as exc:       # noqa: BLE001
                raise ValueError(f"bundle 字段 {name!r} 不能转成数值或字符串数组：{exc}")
            if arr.dtype == object:
                raise ValueError(f"bundle 字段 {name!r} 是 object 数组；请传数值或字符串")
        if arr.ndim == 0:
            arr = arr.reshape(1)
        clean[name] = arr
    if not clean:
        raise ValueError("bundle 至少需要一个数组")
    return clean


_RECIPES_CACHE: dict | None = None
_ATLAS_MAP_CACHE: dict | None = None


def _recipes() -> dict:
    global _RECIPES_CACHE
    if _RECIPES_CACHE is None:
        path = _SCRIPT_DIR.parent / "assets" / "recipes.json"
        _RECIPES_CACHE = json.loads(path.read_text(encoding="utf-8"))
    return _RECIPES_CACHE


def _atlas_map() -> dict:
    """The item-by-item ``old recipe -> atlas D`` table (may be absent)."""
    global _ATLAS_MAP_CACHE
    if _ATLAS_MAP_CACHE is None:
        path = _SCRIPT_DIR.parent / "assets" / "recipe_atlas_map.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        _ATLAS_MAP_CACHE = data if isinstance(data, dict) else {}
    return _ATLAS_MAP_CACHE


def atlas_target(recipe: str) -> dict | None:
    """Resolve a legacy recipe or alias to its atlas template.

    Returns ``{"atlas": "D05", "target": "profiles", "mode": "same-id",
    "medium": "panel", "via": None}``; returns ``None`` for an unknown recipe.
    Composite recipes (hero_evidence / quantitative_grid / main_composite)
    return the entry with ``atlas=None`` — they are assembled by the director,
    not by one template.
    """
    name = str(recipe or "").strip().lower()
    if not name:
        return None
    data = _atlas_map()
    entry = (data.get("recipes") or {}).get(name)
    if not isinstance(entry, dict):
        entry = (data.get("aliases") or {}).get(name)
    if not isinstance(entry, dict):
        entry = (data.get("dispatch_aliases") or {}).get(name)
    if not isinstance(entry, dict):
        entry = (data.get("custom_aliases") or {}).get(name)
    if not isinstance(entry, dict):
        return None
    return {
        "atlas": entry.get("atlas"),
        "target": entry.get("target"),
        "mode": entry.get("mode"),
        "medium": entry.get("medium"),
        "via": entry.get("via"),
    }


def _validate_recipe(panel: Mapping, arrays: Mapping[str, object]) -> None:
    """Check the recipe exists and the panel's field_mapping covers its required fields."""
    recipe = str(panel.get("recipe") or "").strip()
    if not recipe:
        return                       # legacy specs may omit the recipe
    data = _recipes()
    ids = {r["id"] for r in data.get("recipes", [])}
    aliases = data.get("aliases") or {}
    # Exact id wins over an alias with the same spelling.
    target = recipe if recipe in ids else aliases.get(recipe, recipe)
    if target not in ids:
        raise ValueError(
            f"面板 {panel.get('id')}: 未知 recipe {recipe!r}；见 assets/recipes.json")
    spec = next((r for r in data.get("recipes", []) if r["id"] == target), {})
    mapping = panel.get("field_mapping") or {}
    # A required field may be declared in `field_mapping` (data reference) or in
    # `options` (a presentation value such as `level`, `series_labels`).
    declared = set(mapping) | set(panel.get("options") or {})
    missing = [f for f in (spec.get("required_fields") or []) if f not in declared]
    if missing:
        raise ValueError(
            f"面板 {panel.get('id')}: recipe {recipe!r} 的 field_mapping/options 缺 {missing}")
    # `field_mapping` 的值可能是标签/数值（如 series_labels、level），所以这里只校验
    # required key 存在；真正的数组引用由 `panel.fields` 校验（上面已做），渲染器再兜底。


def _normalise_panels(panels, arrays: Mapping[str, object]) -> list[dict]:
    """Validate panel ids/fields/claims and keep presentation fields as given."""
    import re
    if isinstance(panels, Mapping):
        panels = [dict(value, id=key) for key, value in panels.items()]
    out = []
    seen = set()
    for index, raw in enumerate(panels or []):
        if not isinstance(raw, Mapping):
            raise ValueError(f"panels[{index}] 必须是对象")
        panel = dict(raw)
        pid = str(panel.get("id") or chr(ord("a") + index))
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", pid):
            raise ValueError(f"面板 id 不合法：{pid!r}（只能字母/数字/_/-）")
        if pid in seen:
            raise ValueError(f"panels: 重复的面板 id {pid!r}")
        seen.add(pid)
        fields = panel.get("fields")
        if isinstance(fields, str):
            fields = [fields]
        fields = [str(f) for f in (fields or [])]
        if not fields:
            raise ValueError(f"面板 {pid}: fields 不能为空")
        missing = [f for f in fields if f not in arrays]
        if missing:
            raise ValueError(f"面板 {pid}: bundle 缺少字段 {missing}")
        claim = str(panel.get("claim") or "").strip()
        if not claim:
            raise ValueError(f"面板 {pid}: 必须写 claim（这张面板支持哪句话）")
        if "options" in panel and not isinstance(panel["options"], Mapping):
            raise ValueError(f"面板 {pid}: options 必须是对象")
        # A legend is part of the encoding; only the template decides whether it is meaningful.
        if isinstance(panel.get("options"), Mapping) and panel["options"].get("legend") is False:
            options = dict(panel["options"])
            options.pop("legend", None)
            panel["options"] = options
        if "field_mapping" in panel and not isinstance(panel["field_mapping"], Mapping):
            raise ValueError(f"面板 {pid}: field_mapping 必须是对象")
        if panel.get("n") is not None:
            try:
                panel["n"] = int(panel["n"])
            except (TypeError, ValueError):
                raise ValueError(f"面板 {pid}: n 必须是整数或省略")
        panel["id"] = pid
        panel["fields"] = fields
        panel.setdefault("recipe", "")
        panel["claim"] = claim
        _validate_recipe(panel, arrays)
        out.append(panel)
    if not out:
        raise ValueError("至少需要一个面板")
    return out


def _default_layout(panels: Sequence[Mapping]) -> dict:
    if len(panels) == 1:
        return {"kind": "single"}
    cols = 2 if len(panels) > 1 else 1
    rows = (len(panels) + cols - 1) // cols
    return {"kind": "grid", "rows": rows, "cols": cols}


def _validate_encoding_names(encodings: Sequence[str], panel_id: str) -> None:
    """Reject unknown recipe ids before ④ hands a manifest to ⑦."""
    data = _recipes()
    ids = {r["id"] for r in data.get("recipes", [])}
    aliases = data.get("aliases") or {}
    for name in encodings:
        name = str(name or "").strip()
        if not name:
            raise ValueError(f"面板 {panel_id}: supported_encodings 不能有空项")
        if name == "custom":
            continue
        if name not in ids and name not in aliases:
            raise ValueError(
                f"面板 {panel_id}: 未知视觉编码 {name!r}；见 assets/recipes.json")


def _contract_claim_types(root: Path) -> set[str]:
    try:
        data = json.loads((root / "config" / "figure_contract.json")
                          .read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return set()
    return set(data.get("claim_types") or [])


def _contract_shapes(root: Path) -> set[str]:
    try:
        data = json.loads((root / "config" / "figure_contract.json")
                          .read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return set()
    return set(data.get("evidence_shapes") or [])


def save_claims(root: str | Path, claims: Sequence[Mapping]) -> dict:
    """④'s CLAIMS.json v2 writer: validate the proposition contract, merge by id."""
    root = Path(root)
    claim_types = _contract_claim_types(root)
    shapes = _contract_shapes(root)
    entries = []
    seen = set()
    for index, claim in enumerate(claims or []):
        if not isinstance(claim, Mapping):
            raise ValueError(f"claims[{index}] 必须是对象")
        cid = str(claim.get("claim_id") or "").strip()
        if not cid:
            raise ValueError(f"claims[{index}] 缺 claim_id")
        if cid in seen:
            raise ValueError(f"claim_id 重复：{cid}")
        seen.add(cid)
        statement = str(claim.get("statement") or "").strip()
        if not statement:
            raise ValueError(f"{cid}: statement 不能为空")
        claim_type = str(claim.get("claim_type") or "").strip()
        if claim_types and claim_type not in claim_types:
            raise ValueError(f"{cid}: claim_type={claim_type!r} 不在 12 类词表里")
        shape = str(claim.get("evidence_shape") or "").strip()
        if shapes and shape not in shapes:
            raise ValueError(f"{cid}: evidence_shape={shape!r} 不在 shape 词表里")
        refs = claim.get("evidence_refs")
        if not isinstance(refs, (list, tuple)) or not refs:
            raise ValueError(f"{cid}: evidence_refs 必须是非空数组")
        if not str(claim.get("falsifier") or "").strip():
            raise ValueError(f"{cid}: falsifier 不能为空")
        extensions = [key for key in ("event", "evidence_sets", "robustness") if key in claim]
        if extensions:
            try:
                from lib.visualization.event_contract import event_issues, evidence_set_issues
                from lib.visualization.robustness_source import declaration_issues
            except ModuleNotFoundError as exc:
                if exc.name not in {"lib", "lib.visualization"}:
                    raise
                raise ValueError(f"{cid}: {'、'.join(extensions)} 需要完整项目") from exc
            errors = event_issues(claim) + evidence_set_issues(claim) + declaration_issues(claim)
            if errors:
                raise ValueError(f"{cid}: " + "; ".join(errors))
        entries.append({
            "claim_id": cid,
            "statement": statement,
            "claim_type": claim_type,
            "evidence_shape": shape,
            "section": str(claim.get("section") or ""),
            "importance": str(claim.get("importance") or "supporting"),
            "evidence_refs": [dict(ref) if isinstance(ref, Mapping) else ref
                              for ref in refs],
            "falsifier": str(claim.get("falsifier") or ""),
        })
        for key in extensions:
            entries[-1][key] = json.loads(json.dumps(claim[key]))
    path = root / "reports" / "CLAIMS.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(doc, dict):
            doc = {}
    except (OSError, ValueError):
        doc = {}
    merged = {str(c.get("claim_id")): c for c in (doc.get("claims") or [])
              if isinstance(c, dict) and c.get("claim_id")}
    for entry in entries:
        merged[entry["claim_id"]] = entry
    _write_json(path, {"schema_version": 2, "claims": list(merged.values())})
    return {"claims": "reports/CLAIMS.json", "count": len(merged)}


FORBIDDEN_MANIFEST_KEYS = {
    "panels", "recipe", "supported_encodings", "layout", "width_mm",
    "height_mm", "render", "field_mapping", "encoding_options",
}
STRUCTURE_NON_FIELD_KEYS = {"level", "label", "note", "threshold"}


def save_data(root: str | Path, figure_id: str, arrays: Mapping[str, object],
              *, claims: Sequence[str], sources: Sequence[str],
              structures: Sequence[Mapping],
              statistics: Mapping | None = None,
              question: str | None = None,
              caption: str | None = None,
              field_roles: Mapping[str, Sequence[str]] | None = None,
              units: Mapping[str, str] | None = None) -> dict:
    """④'s data delivery: bundle + DATA_MANIFEST v2 entry + data lock.

    The manifest carries facts and structure only: claim ids, the structures
    the arrays form, and each field's unit/shape/roles.  Visual keys (panels,
    recipe, layout, canvas size) are rejected here because choosing an encoding
    belongs to ⑦.
    """
    import re
    import uuid
    root = Path(root)
    if not (root / "config" / "visualization.json").is_file():
        raise FileNotFoundError(
            "save_data needs the project root (config/visualization.json is missing).")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", figure_id):
        raise ValueError("figure id 只能是字母/数字/_/-")
    clean = _normalise_arrays(arrays)
    claim_ids = [str(x).strip() for x in (claims or []) if str(x).strip()]
    if not claim_ids:
        raise ValueError("claims 不能为空：每张图至少要支持一条 claim")
    claims_path = root / "reports" / "CLAIMS.json"
    if claims_path.is_file():
        try:
            claims_doc = json.loads(claims_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            claims_doc = {}
        referenced = set()
        for claim in (claims_doc.get("claims") or []):
            if not isinstance(claim, Mapping):
                continue
            cid = str(claim.get("claim_id") or "").strip()
            for ref in (claim.get("evidence_refs") or []):
                if (isinstance(ref, Mapping)
                        and str(ref.get("bundle") or "").strip() == figure_id):
                    referenced.add(cid)
        missing = sorted(referenced - set(claim_ids))
        if missing:
            raise ValueError(
                f"CLAIMS.json 里 {missing} 的 evidence_refs 指向 {figure_id}，"
                "但 claims 参数没登记；补进 save_data(claims=...)，"
                "否则 ⑤ 的 claim 反向登记检查会失败")
    if isinstance(sources, (str, Path)):
        sources = [str(sources)]
    source_list = list(dict.fromkeys(str(s).replace("\\", "/") for s in sources))
    if statistics is not None and not isinstance(statistics, Mapping):
        raise ValueError("statistics 必须是对象")
    stats = dict(statistics or {})
    stats.setdefault("interval", {"kind": "none", "method": "不适用"})
    stats.setdefault("test", {"kind": "none", "p_values": False})
    stats.setdefault("unit", "")
    stats.setdefault("paired", False)
    if units is not None and not isinstance(units, Mapping):
        raise ValueError("units 必须是对象（字段名 -> 单位）")
    unit_map = {str(k): str(v) for k, v in (units or {}).items()}

    if not isinstance(structures, list) or not structures:
        raise ValueError("structures 必须是非空数组（说明数据是什么结构）")
    clean_structures = []
    for index, structure in enumerate(structures):
        if not isinstance(structure, Mapping):
            raise ValueError(f"structures[{index}] 必须是对象")
        forbidden = sorted(FORBIDDEN_MANIFEST_KEYS & set(structure))
        if forbidden:
            raise ValueError(f"structures[{index}] 含视觉键 {forbidden}；选型属于 ⑦")
        kind = str(structure.get("kind") or "").strip()
        if not kind:
            raise ValueError(f"structures[{index}] 缺 kind")
        for key, value in structure.items():
            if key == "kind" or key in STRUCTURE_NON_FIELD_KEYS:
                continue
            names = value if isinstance(value, (list, tuple)) else [value]
            missing = [str(name) for name in names if str(name) not in clean]
            if missing:
                raise ValueError(f"structures[{index}].{key} 引用了 bundle 里没有的字段 {missing}")
        clean_structures.append(dict(structure))

    if not isinstance(field_roles, Mapping):
        raise ValueError("field_roles 必须是对象（字段 -> roles）")
    unknown = sorted(set(str(k) for k in field_roles) - set(clean))
    if unknown:
        raise ValueError(f"field_roles 声明了 bundle 里没有的字段 {unknown}")
    fields_meta = {}
    for name, arr in clean.items():
        roles = field_roles.get(name)
        if not isinstance(roles, (list, tuple)) or not roles:
            raise ValueError(f"字段 {name}: 必须在 field_roles 里声明至少一个角色")
        fields_meta[name] = {
            "unit": unit_map.get(name, ""),
            "shape": list(arr.shape),
            "roles": [str(role) for role in roles],
        }
    if _role_issues is not None:
        problems = _role_issues(figure_id, clean_structures, fields_meta)
        if problems:
            raise ValueError("; ".join(problems))

    data_path = root / "figures" / "data" / f"{figure_id}.npz"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = data_path.with_name(data_path.name + "." + uuid.uuid4().hex + ".tmp.npz")
    np.savez_compressed(tmp, **clean)
    tmp.replace(data_path)
    entry = {
        "figure_id": figure_id,
        "question": str(question or caption or figure_id),
        "claims": claim_ids,
        "caption": str(caption or ""),
        "statistics": stats,
        "data": {
            "path": f"figures/data/{figure_id}.npz",
            "fields": {name: {"unit": unit_map.get(name, ""),
                              "dtype": str(arr.dtype),
                              "shape": list(arr.shape)}
                       for name, arr in clean.items()},
        },
        "fields": fields_meta,
        "structures": clean_structures,
        "sources": source_list,
    }
    manifest_path = root / "figures" / "DATA_MANIFEST.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        if not isinstance(manifest, dict):
            manifest = {}
    except (OSError, ValueError):
        manifest = {}
    manifest["schema_version"] = 2
    manifest["owner"] = "4Coding-and-computation"
    figures = manifest.get("figures")
    if not isinstance(figures, dict):
        figures = {}
    figures[figure_id] = entry
    manifest["figures"] = figures
    _write_json(manifest_path, manifest)

    import figure_lock
    lock = figure_lock.build(root, figure_id)
    return {"data": f"figures/data/{figure_id}.npz",
            "manifest": "figures/DATA_MANIFEST.json",
            "lock": f"figures/{figure_id}.lock.json",
            "lock_data": lock}


def save_bundle(root: str | Path, figure_id: str, arrays: Mapping[str, object],
                ctx: Context, *, claim: str, sources: Sequence[str],
                panels, statistics: Mapping | None = None,
                caption: str | None = None, width_mm: float | None = None,
                height_mm: float | None = None, layout: Mapping | None = None,
                units: Mapping[str, str] | None = None,
                render: Mapping | None = None) -> dict:
    """Legacy v1 delivery: bundle + spec + lock.

    New figures should call :func:`save_data`: the spec belongs to ⑦, and ④
    only owns the bundle, ``DATA_MANIFEST.json`` and the lock.  This function
    stays for old workspaces that still write a spec; it never writes pixels.
    """
    import re
    import uuid
    root = Path(root)
    if not (root / "config" / "visualization.json").is_file():
        raise FileNotFoundError(
            "save_bundle needs the project root (config/visualization.json is missing).")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", figure_id):
        raise ValueError("figure id 只能是字母/数字/_/-")
    claim = str(claim or "").strip()
    if not claim:
        raise ValueError("claim 不能为空：图必须支持一句可检验的话")
    clean = _normalise_arrays(arrays)
    normalised = _normalise_panels(panels, clean)
    if layout is not None and not isinstance(layout, Mapping):
        raise ValueError("layout 必须是对象（如 {'kind':'grid','rows':1,'cols':2}）")
    if render is not None and not isinstance(render, Mapping):
        raise ValueError("render 必须是对象")
    if statistics is not None and not isinstance(statistics, Mapping):
        raise ValueError("statistics 必须是对象")
    stats = dict(statistics or {})
    stats.setdefault("interval", {"kind": "none", "method": "不适用"})
    stats.setdefault("test", {"kind": "none", "p_values": False})
    stats.setdefault("unit", "")
    stats.setdefault("paired", False)
    width = float(width_mm or ctx.width_mm)
    height = float(height_mm or ctx.height_mm)
    if width <= 0 or height <= 0:
        raise ValueError("width_mm/height_mm 必须是正数")
    if units is not None and not isinstance(units, Mapping):
        raise ValueError("units 必须是对象（字段名 -> 单位）")
    unit_map = {str(k): str(v) for k, v in (units or {}).items()}
    if isinstance(sources, (str, Path)):
        sources = [str(sources)]
    data_path = root / "figures" / "data" / f"{figure_id}.npz"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = data_path.with_name(data_path.name + "." + uuid.uuid4().hex + ".tmp.npz")
    np.savez_compressed(tmp, **clean)
    tmp.replace(data_path)

    spec = {
        "schema_version": 2,
        "figure_id": figure_id,
        "language": ctx.language,
        "template": ctx.template,
        "width_mm": width,
        "height_mm": height,
        "claim": claim,
        "caption": str(caption or claim),
        "statistics": stats,
        "data": {
            "path": f"figures/data/{figure_id}.npz",
            "fields": {name: {"unit": unit_map.get(name, "")} for name in clean},
        },
        "sources": list(dict.fromkeys(str(s).replace("\\", "/") for s in sources)),
        "layout": dict(layout) if layout else _default_layout(normalised),
        "panels": normalised,
        "render": dict(render) if render else {
            "mode": "declarative", "script": "figures/make_figures.py"},
    }
    spec_path = root / "figures" / "spec" / f"{figure_id}.json"
    _write_json(spec_path, spec)

    # The lock module is deliberately dependency-free (NumPy + stdlib); import
    # it lazily so ``studio.py`` keeps working when only rendering.
    import figure_lock
    lock = figure_lock.build(root, figure_id,
                             spec_path=f"figures/spec/{figure_id}.json")
    return {"data": f"figures/data/{figure_id}.npz",
            "spec": f"figures/spec/{figure_id}.json",
            "lock": f"figures/{figure_id}.lock.json",
            "lock_data": lock}


def _check_figure_id(figure_id: str) -> str:
    import re
    figure_id = str(figure_id)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", figure_id):
        raise ValueError(f"figure id 不合法：{figure_id!r}")
    return figure_id


def load_bundle(root: str | Path, figure_id: str) -> dict:
    """Read the read-only data bundle ④ produced."""
    figure_id = _check_figure_id(figure_id)
    path = Path(root) / "figures" / "data" / f"{figure_id}.npz"
    if not path.is_file():
        raise FileNotFoundError(f"数据 bundle 不存在：{path}")
    with np.load(path, allow_pickle=False) as bundle:
        return {name: bundle[name].copy() for name in bundle.files}


def load_spec(root: str | Path, figure_id: str) -> dict | None:
    figure_id = _check_figure_id(figure_id)
    path = Path(root) / "figures" / "spec" / f"{figure_id}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def load_lock(root: str | Path, figure_id: str) -> dict | None:
    figure_id = _check_figure_id(figure_id)
    path = Path(root) / "figures" / f"{figure_id}.lock.json"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def lock_sources(root: str | Path, figure_id: str) -> list[str]:
    """Manifest sources for a decoupled figure: bundle + manifest/spec + lock."""
    lock = load_lock(root, figure_id)
    if not lock:
        return []
    rels = []
    for rel in ((lock.get("data") or {}).get("path"),
                (lock.get("manifest") or {}).get("path"),
                (lock.get("spec") or {}).get("path"),
                f"figures/spec/{figure_id}.json",
                f"figures/{figure_id}.lock.json"):
        if rel and rel not in rels and (Path(root) / str(rel)).is_file():
            rels.append(str(rel))
    for rel in (lock.get("sources") or {}):
        if rel not in rels:
            rels.append(str(rel))
    return rels


def figure_equals_texts(fig) -> list[str]:
    """Visible text strings that use ``x=y`` (figure text is facts, not equations)."""
    texts: list[str] = []
    for t in getattr(fig, "texts", []):
        texts.append(t.get_text())
    for ax in getattr(fig, "axes", []):
        for t in (ax.title, ax.xaxis.label, ax.yaxis.label):
            texts.append(t.get_text())
        for t in ax.texts:
            texts.append(t.get_text())
        for t in ax.get_xticklabels(minor=False) + ax.get_yticklabels(minor=False):
            texts.append(t.get_text())
        leg = ax.get_legend()
        if leg is not None:
            for t in leg.get_texts():
                texts.append(t.get_text())
    return [s for s in texts if s and "=" in s]


def _asset_sources(ctx: Context) -> tuple[str, ...]:
    """Skill assets that determined the pixels; atlas adapter overrides this."""
    return (
        "skills/research-figures/data-figures/scripts/studio.py",
        "skills/research-figures/data-figures/scripts/resolve_context.py",
        "skills/research-figures/data-figures/assets/style.tokens.json",
        f"skills/research-figures/data-figures/assets/labels.{ctx.language}.json",
    )


def save_figure(fig, root: str | Path, figure_id: str, ctx: Context, settings: Mapping,
                *, sources: Sequence[str], script: str, claim: str, caption: str,
                source_data: Mapping[str, tuple[Sequence[str], Iterable[Sequence[object]]]] | None = None,
                meta: Mapping | None = None, allow_duplicate: bool = False):
    """Export PDF/SVG/PNG, register, and write the source-data/meta sidecars."""
    root = Path(root)
    if not (root / "config" / "visualization.json").is_file():
        raise FileNotFoundError(
            "save_figure needs the project root (config/visualization.json is missing). "
            "Run from the project tree; a standalone demo must copy that config first."
        )
    if isinstance(sources, (str, Path)):
        sources = [str(sources)]
    sources = list(dict.fromkeys(str(s) for s in sources))
    freeze_path = root / "figures" / "DATA_FREEZE.json"
    checker = root / "lib" / "web" / "check_data_freeze.py"
    if freeze_path.is_file() and checker.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("fma_check_data_freeze", checker)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.check(root)
        if not result.get("ok"):
            raise RuntimeError("数据冻结校验失败，拒绝渲染："
                               + "；".join(result.get("issues") or []))
    # Generation-time guard: language, x=y, '·', internal file names, lowercase
    # panel letters, Panel-a sentences, source footnotes.  Text-shape rules
    # always run; language-specific checks need the template context file.
    context_exists = (root / "reports" / "FIGURE_CONTEXT.json").is_file()
    import figure_text_guard as _text_guard
    _text_guard.assert_clean(fig, root, ctx.language if context_exists else "",
                             "数据图")
    if context_exists:
        # Don't let a support figure that duplicates a main figure get
        # registered at all; `render_specs` skips these, but custom scripts
        # call save_figure directly.  The plate-era detector now returns
        # nothing; director.gate's evidence registry is the hard check.
        try:
            import check_figure_mix as _mix
            dupes = set(_mix.duplicate_ids(root))
        except (ImportError, OSError, ValueError):
            dupes = set()
        if figure_id in dupes and not allow_duplicate:
            raise ValueError(
                f"{figure_id} 与主图同源同图型；**不要删 spec/panel**。"
                f"优先补一张新 claim 的图；否则把 recipe 换成主图未用的编码家族"
                f"（例如 profiles / dot_interval / raincloud / radar / paired_dumbbell）；"
                f"确认所有 panel 都已由主图或合成图承载时，按 absorbed 保留 bundle/spec、"
                f"不单独出图。确实需要保留同型视图时显式 allow_duplicate。")
    if script:
        script_path = (root / script).resolve()
        if not script_path.is_relative_to(root.resolve()):
            raise ValueError(f"渲染脚本越界：{script}")
        if not script_path.is_file():
            raise FileNotFoundError(
                f"渲染脚本不存在：{script}。⑦ 要先写 figures/make_figures.py，再登记；"
                "否则 manifest 的快照没有可哈希的脚本，登记到一半会失败。")
        import figure_text_guard as _text_guard
        script_bad = _text_guard.script_problems(script_path)
        if script_bad:
            raise ValueError("渲染脚本不合规：\n- " + "\n- ".join(script_bad))
        if (root / "reports" / "FIGURE_CONTEXT.json").is_file():
            try:
                rel_script = script_path.relative_to(root.resolve()).as_posix()
            except ValueError:
                rel_script = Path(script).as_posix()
            if not rel_script.startswith("figures/"):
                raise ValueError(
                    f"渲染脚本必须住在 figures/（不要写进 code/）：{rel_script}")
    # Decoupled figures: refuse to render if the data layer was changed without
    # re-cutting the lock, or if ⑦ tries to replace the claim.  This is the
    # single enforcement point for "⑦ must not touch the data/claim".
    lock_path = root / "figures" / f"{figure_id}.lock.json"
    has_bundle = (root / "figures" / "data" / f"{figure_id}.npz").is_file()
    has_spec = (root / "figures" / "spec" / f"{figure_id}.json").is_file()
    spec_doc = {}
    if has_spec:
        try:
            loaded = json.loads((root / "figures" / "spec" / f"{figure_id}.json")
                                .read_text(encoding="utf-8-sig"))
            spec_doc = loaded if isinstance(loaded, dict) else {}
        except (OSError, ValueError):
            spec_doc = {}
    # A figure_map spec may draw panels from several bundles; there is no
    # single figure lock to compare against.  director.gate owns that contract,
    # and each source bundle still has its own v2 lock.
    director_spec = str(spec_doc.get("source") or "") == "figure_map"
    if lock_path.is_file():
        lock = load_lock(root, figure_id)
        if not isinstance(lock, dict) or not lock:
            raise ValueError(f"figure lock 不可读：figures/{figure_id}.lock.json")
        import figure_lock as _lock
        problems = [i for i in _lock.verify_one(root, figure_id, check_meta=False)
                    if i["kind"] in ("data", "contract")]
        if problems:
            raise ValueError(
                "figure lock 不通过，拒绝渲染（先修数据层/契约）：\n" +
                "\n".join(_lock.format_issue(i) for i in problems))
        locked_claim = str(lock.get("claim") or "").strip()
        if locked_claim:
            if locked_claim != str(claim or "").strip():
                raise ValueError("claim 与 figure lock 不一致；⑦ 只能改 caption/画法，不能改 claim")
        elif lock.get("claims"):
            # v2 locks carry claim ids; the rendered claim must be one of the
            # statements they point at (or the id itself).
            allowed = {str(x) for x in lock.get("claims") or []}
            try:
                claims_doc = json.loads((root / "reports" / "CLAIMS.json")
                                        .read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                claims_doc = {}
            statements = {str(item.get("statement") or "").strip()
                          for item in (claims_doc.get("claims") or [])
                          if isinstance(item, dict)
                          and str(item.get("claim_id")) in allowed}
            if str(claim or "").strip() not in statements | allowed:
                raise ValueError("claim 不在 figure lock 的 claims 里；⑦ 不能改 claim")
        sources.extend(lock_sources(root, figure_id))
    elif (has_bundle or has_spec) and not director_spec:
        raise ValueError(
            f"有 figures/data 或 figures/spec，但没有 figures/{figure_id}.lock.json；"
            "④ 未交付数据锁，拒绝渲染。先运行 studio.save_data（旧工作区用 save_bundle）"
            "或 figure_lock build。")
    else:
        lock = None
    if (root / "reports" / "FIGURE_CONTEXT.json").is_file():
        if has_bundle and not source_data:
            raise ValueError(
                f"{figure_id} 有 figures/data 数据包，但 save_figure 没有 source_data；"
                "每个面板都要写 figures/source_data/<id>__<panel>.csv")
        if not isinstance(meta, Mapping) or not {"intervals", "exclusions"} <= set(meta):
            raise ValueError(
                f"{figure_id} 的 meta 必须写 intervals 与 exclusions；"
                "不能留到 ⑧ 再补")
    # The shared skill is a real dependency of the pixels: record it when the
    # figure lives inside the project.  (The demo gallery is outside the
    # project tree and copies nothing, so it skips these entries.)
    for rel in _asset_sources(ctx):
        if (root / rel).is_file():
            sources.append(rel)
    source_rows = {}
    if source_data:
        for panel, (header, rows) in source_data.items():
            rel = write_source_data(root, figure_id, panel, header, rows)
            sources.append(rel)
            try:
                with (root / rel).open("r", encoding="utf-8-sig", newline="") as fh:
                    source_rows[panel] = max(0, sum(1 for _ in csv.reader(fh)) - 1)
            except OSError:
                source_rows[panel] = 0
    sources = list(dict.fromkeys(sources))
    entry = _export(
        fig, root, figure_id, sources=sources, script=script,
        claim=claim, caption=caption, settings=dict(settings),
    )
    actual_width = float(fig.get_figwidth() * 25.4)
    actual_height = float(fig.get_figheight() * 25.4)
    sidecar = {
        "figure_id": figure_id,
        "language": ctx.language,
        "template": ctx.template,
        "width_mm": actual_width,
        "height_mm": actual_height,
        "font": ctx.font,
        "claim": claim,
        "caption": caption,
        "source_data": {k: f"figures/source_data/{figure_id}__{k}.csv" for k in (source_data or {})},
        "counts": source_rows,
        "intervals": "未声明（请在 meta 中补区间类型/方法/水平）",
        "exclusions": "未声明（请在 meta 中补排除规则）",
    }
    if meta:
        sidecar.update(meta)
    if _collect_render_facts is None:
        sidecar["schema_version"] = 1
        sidecar.pop("render_facts", None)
    else:
        sidecar["schema_version"] = 2
        facts = _collect_render_facts(fig, root)
        facts["artifacts"] = {
            Path(name).name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in entry.get("artifacts", []) if (root / name).is_file()}
        sidecar["render_facts"] = facts
    sidecar.pop("objects", None)
    # These are contract fields, not caller-overridable presentation fields.
    sidecar["figure_id"] = figure_id
    sidecar["claim"] = claim
    sidecar["language"] = ctx.language
    sidecar["template"] = ctx.template
    if lock:
        sidecar.setdefault("spec", f"figures/spec/{figure_id}.json")
        sidecar.setdefault("figure_lock", f"figures/{figure_id}.lock.json")
        sidecar.setdefault("data", f"figures/data/{figure_id}.npz")
    # The rendered size is a fact, not a caller-supplied label.
    sidecar["width_mm"] = actual_width
    sidecar["height_mm"] = actual_height
    out = root / "figures" / f"{figure_id}.meta.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")
    return entry
# spec renderer: the default ⑦ implementation for declarative figures
_AXES_RECIPES = {
    "field-contour": "field_contour", "contour-field": "field_contour",
    "field_contour": "field_contour",
    "field-heatmap": "field_heatmap", "heatmap-field": "field_heatmap",
    "field_heatmap": "field_heatmap",
    "field-waterfall": "field_waterfall", "field_waterfall": "field_waterfall",
    "field-moving": "field_moving", "field_moving": "field_moving",
    "profiles": "profiles", "profile": "profiles",
    "trend-line": "profiles", "trend_line": "profiles",
    "parameter-sweep": "profiles", "parameter_sweep": "profiles",
    "paired-raincloud": "paired_raincloud", "paired_raincloud": "paired_raincloud",
    "paired-dumbbell": "paired_dumbbell", "paired_dumbbell": "paired_dumbbell",
    "distribution-box": "distribution_box", "distribution_box": "distribution_box",
    "distribution-violin": "distribution_violin",
    "distribution_violin": "distribution_violin",
    "distribution-strip": "distribution_box",
    "distribution_strip": "distribution_box",
    "raincloud": "raincloud", "group-raincloud": "raincloud",
    "group_raincloud": "raincloud",
    "field-raincloud": "field_raincloud", "field_raincloud": "field_raincloud",
    "split-raincloud": "split_raincloud", "split_raincloud": "split_raincloud",
    "field-split-raincloud": "field_split_raincloud",
    "field_split_raincloud": "field_split_raincloud",
    "horizontal-dot-interval": "dot_interval", "dot-interval": "dot_interval",
    "forest-plot": "dot_interval", "forest_plot": "dot_interval",
    "sensitivity-dot": "dot_interval", "sensitivity_dot": "dot_interval",
    "dot_interval": "dot_interval",
    "residual-panel": "residual_panel", "residual_panel": "residual_panel",
    "streamfield": "streamfield",
    "schematic-generic": "schematic_generic", "schematic_generic": "schematic_generic",
    "ecdf": "ecdf",
    "ridgeline": "ridgeline",
    "dotplot-matrix": "dotplot_matrix", "dotplot_matrix": "dotplot_matrix",
    "volcano-plot": "volcano_plot", "volcano_plot": "volcano_plot",
    "histogram-distribution": "histogram_distribution",
    "histogram_distribution": "histogram_distribution",
    "waterfall-contribution": "waterfall_contribution",
    "waterfall_contribution": "waterfall_contribution",
    "sensitivity-tornado": "sensitivity_tornado",
    "sensitivity_tornado": "sensitivity_tornado",
    "grouped-bars": "grouped_bars", "grouped_bars": "grouped_bars",
    "sampled-bars": "sampled_bars", "sampled_bars": "sampled_bars",
    "ablation-bars": "grouped_bars", "ablation_bars": "grouped_bars",
    "feature-importance": "grouped_bars", "feature_importance": "grouped_bars",
    "multi-metric-bar-panel": "grouped_bars", "multi_metric_bar_panel": "grouped_bars",
    "log-scale-bars": "grouped_bars", "log_scale_bars": "grouped_bars",
    "stacked-composition": "stacked_composition", "stacked_composition": "stacked_composition",
    "correlation-matrix": "correlation_matrix", "correlation_matrix": "correlation_matrix",
    "matrix-heatmap": "heatmap", "matrix_heatmap": "heatmap", "heatmap": "heatmap",
    "annotated-heatmap": "annotated_heatmap", "annotated_heatmap": "annotated_heatmap",
    "table-heatmap": "heatmap", "table_heatmap": "heatmap",
    "signed-error-heatmap": "heatmap", "signed_error_heatmap": "heatmap",
    "composition-heatmap": "heatmap", "composition_heatmap": "heatmap",
    "roc-curve": "roc_curve", "roc_curve": "roc_curve", "roc": "roc_curve",
    "taylor-diagram": "taylor", "taylor_diagram": "taylor", "taylor": "taylor",
    "radar": "radar",
    "surface3d-response": "surface3d", "surface3d": "surface3d",
    "trajectory-2d": "trajectory", "trajectory_2d": "trajectory", "trajectory": "trajectory",
    "convergence": "convergence",
    "timeline": "timeline",
    "cylinder-schematic": "cylinder", "cylinder_schematic": "cylinder",
}
_CUSTOM_ONLY = {
    "scatter-matrix", "scatter_matrix", "correlation-pairgrid",
    "marginal-joint-scatter", "prediction-marginal", "prediction_marginal",
    "shap-combo", "shap_combo",
    "split-violin-corr-matrix", "split_violin_corr_matrix", "circular-heatmap",
    "circular_heatmap", "distribution-composite", "distribution_composite",
    "chord-diagram", "chord_diagram", "roc-curve-ci", "roc_curve_ci",
    "hero-evidence", "hero_evidence", "quantitative-grid", "quantitative_grid",
    "main_composite", "diagnostic-strip", "diagnostic_strip",
    "small-multiples", "small_multiples",
    "decomposition-stl", "decomposition_stl",
    # Declared as implemented in recipes.json, but the legacy declarative
    # dispatch has no branch for them; route to make_figures.py instead of
    # failing with "unknown recipe".
    "surface3d-projection", "surface3d_projection",
    "schematic-cylinder", "schematic_cylinder",
}


def _recipe_name(panel: Mapping) -> str:
    return str(panel.get("recipe") or "").strip().lower()


def _resolved_recipe_name(panel: Mapping) -> str:
    """Resolve recipes.json aliases before the renderer dispatch table."""
    recipe = _recipe_name(panel)
    data = _recipes()
    ids = {r["id"] for r in data.get("recipes", [])}
    aliases = data.get("aliases") or {}
    return recipe if recipe in ids else aliases.get(recipe, recipe)


def _panel_value(panel: Mapping, key: str, index: int) -> str:
    mapping = panel.get("field_mapping") or {}
    value = mapping.get(key)
    if value is None:
        fields = list(panel.get("fields") or [])
        value = fields[index] if index < len(fields) else None
    if value is None:
        raise ValueError(f"面板 {panel.get('id')}: 缺少字段映射 {key!r}（fields={panel.get('fields')}）")
    if isinstance(value, (list, tuple)):
        raise ValueError(f"面板 {panel.get('id')}: {key!r} 需要单个字段，得到 {value!r}")
    return str(value)


def _strings(panel: Mapping, bundle: Mapping, key: str, default=None, required=True):
    options = panel.get("options") or {}
    value = options.get(key)
    if value is None:
        mapping = panel.get("field_mapping") or {}
        value = mapping.get(key)
        if isinstance(value, str) and value in bundle:
            value = bundle[value]
    if value is None:
        value = default
    if value is None:
        if required:
            raise ValueError(f"面板 {panel.get('id')}: 缺少 {key!r}（写在 options 或 bundle 字段里）")
        return []
    return [str(x) for x in (value if isinstance(value, (list, tuple, np.ndarray)) else [value])]


def _series_map(panel: Mapping, bundle: Mapping, key: str = "series",
                ctx: Context | None = None) -> dict:
    mapping = panel.get("field_mapping") or {}
    names = mapping.get(key)
    if names is None:
        names = list(panel.get("fields") or [])[1:]
    if isinstance(names, str):
        names = [names]
    names = [str(n) for n in names]
    options = panel.get("options") or {}
    labels = options.get("series_labels") or names
    if isinstance(labels, str):
        labels = [labels]
    if len(labels) != len(names):
        raise ValueError(f"面板 {panel.get('id')}: series_labels 与 series 长度不一致")
    missing = [n for n in names if n not in bundle]
    if missing:
        raise ValueError(f"面板 {panel.get('id')}: bundle 缺少 series 字段 {missing}")
    if ctx is not None:
        labels = [ctx.data_label(str(label)) for label in labels]
    return {str(label): bundle[name] for label, name in zip(labels, names)}


def _translate_bundle(bundle: Mapping, ctx: Context) -> dict:
    """Map string-array labels through FIGURE_LABELS before any recipe reads them."""
    if not (getattr(ctx, "label_map", None) or getattr(ctx, "label_map_en", None)):
        return dict(bundle)
    out = {}
    for key, value in bundle.items():
        if isinstance(value, np.ndarray) and value.dtype.kind in "US":
            out[key] = [ctx.data_label(x) for x in value.tolist()]
        elif (isinstance(value, (list, tuple)) and value
              and all(isinstance(x, str) for x in value)):
            out[key] = [ctx.data_label(x) for x in value]
        else:
            out[key] = value
    return out


def _distribution_groups(panel: Mapping, bundle: Mapping,
                         options: Mapping) -> dict[str, np.ndarray]:
    """Resolve a distribution panel's group mapping from fields or options.

    Accepts ``options.groups`` as ``{label: field}`` or as a field-name list;
    the latter keeps the old declarative style (``fields`` + ``group_labels``).
    """
    opts = options.get("groups")
    if isinstance(opts, Mapping):
        return {str(k): bundle[str(v)] for k, v in opts.items()}
    mapping = panel.get("field_mapping") or {}
    names = opts or mapping.get("groups") or list(panel.get("fields") or [])
    if isinstance(names, str):
        names = [names]
    labels = options.get("group_labels") or names
    if len(labels) != len(names):
        raise ValueError(f"面板 {panel.get('id')}: group_labels 与 groups 长度不一致")
    return {str(label): bundle[str(name)] for label, name in zip(labels, names)}


def render_panel(ax, panel: Mapping, bundle: Mapping, ctx: Context) -> None:
    """Public entry for composite figures: draw one panel into an existing axes.

    Composite scripts (``figures/make_composites.py``) read several bundles and
    call this per panel; the single-bundle spec renderer keeps using
    ``_render_panel`` internally.
    """
    return _render_panel(ax, panel, bundle, ctx)


def _render_panel(ax, panel: Mapping, bundle: Mapping, ctx: Context) -> None:
    bundle = _translate_bundle(bundle, ctx)
    recipe = _resolved_recipe_name(panel)
    alias = _AXES_RECIPES.get(recipe)
    if alias is None:
        if recipe in _CUSTOM_ONLY:
            raise ValueError(
                f"recipe {recipe!r} 需要图级自定义渲染；在 spec 里写 "
                f'"render": {{"mode": "custom"}}，由 figures/make_figures.py 处理')
        raise ValueError(f"未知 recipe {recipe!r}；见 assets/recipes.json")
    options = dict(panel.get("options") or {})
    title = panel.get("title")

    if alias == "field_moving":
        xi = bundle[_panel_value(panel, "x", 0)]
        t = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        radius = bundle[_panel_value(panel, "radius", 3)]
        field_moving(ax, xi, t, z, radius, ctx,
                     quantity=str(options.get("quantity") or "value"),
                     colorbar_label=options.get("colorbar_label"),
                     level=options.get("level"),
                     level_label=options.get("level_label"),
                     gamma=options.get("gamma"),
                     vmin=options.get("vmin"), vmax=options.get("vmax"),
                     xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                     r_lines=options.get("r_lines"),
                     annotations=options.get("annotations"),
                     title=title)
        return
    if alias == "field_waterfall":
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        field_waterfall_panel(
            ax, x, y, z, ctx,
            times=options.get("times"),
            n_profiles=int(options.get("n_profiles") or 5),
            xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
            logy=bool(options.get("logy")),
            direct=bool(options.get("direct", False)),
            legend=bool(options.get("legend", True)),
            legend_loc=str(options.get("legend_loc") or "best"),
            legend_ncol=int(options.get("legend_ncol") or 1),
            legend_bbox=options.get("legend_bbox"),
            ylim=options.get("ylim"),
            hline=options.get("hline"),
            hline_label=options.get("hline_label"),
            title=title)
        return
    if alias == "split_raincloud":
        opts_groups = options.get("groups") or {}
        if not isinstance(opts_groups, Mapping):
            raise ValueError(f"面板 {panel.get('id')}: split_raincloud 需要 options.groups 字典")
        groups = {}
        for label, pair in opts_groups.items():
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError(f"面板 {panel.get('id')}: 组 {label!r} 需要两个字段名")
            groups[str(label)] = (bundle[str(pair[0])], bundle[str(pair[1])])
        split_raincloud(ax, groups, ctx,
                        labels=options.get("split_labels"),
                        xlabel=options.get("xlabel"), title=title,
                        colors=options.get("colors"),
                        legend=bool(options.get("legend", True)),
                        logx=bool(options.get("logx")),
                        xlim=options.get("xlim"))
        return
    if alias == "field_split_raincloud":
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        field_split_raincloud(ax, x, y, z, ctx,
                              windows=options.get("windows"),
                              bands=options.get("bands"),
                              n_windows=int(options.get("n_windows") or 4),
                              band_labels=options.get("band_labels"),
                              xlabel=options.get("xlabel"), title=title,
                              logx=bool(options.get("logx")),
                              xlim=options.get("xlim"),
                              anomaly=bool(options.get("anomaly")))
        return
    if alias == "field_raincloud":
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        groups_opt = options.get("times") or options.get("groups")
        if isinstance(groups_opt, Mapping):
            groups_opt = list(groups_opt.values())
        field_raincloud(
            ax, x, y, z, ctx,
            group_by=str(options.get("group_by") or "time"),
            groups=groups_opt,
            n_groups=int(options.get("n_groups") or 5),
            xlabel=options.get("xlabel"),
            group_labels=options.get("group_labels"),
            reference=options.get("level"),
            reference_label=options.get("level_label"),
            logx=bool(options.get("logx")),
            title=title,
            value_labels=bool(options.get("value_labels")),
            value_fmt=str(options.get("value_fmt", "{:.2f}")))
        return
    if alias in ("field_contour", "field_heatmap"):
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        field_panel(ax, x, y, z, ctx,
                    kind="contour" if alias == "field_contour" else "heatmap",
                    quantity=str(options.get("quantity") or "value"),
                    colorbar_label=options.get("colorbar_label"),
                    level=options.get("level"),
                    level_label=options.get("level_label"),
                    gamma=options.get("gamma"),
                    vmin=options.get("vmin"), vmax=options.get("vmax"),
                    xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                    xlim=options.get("xlim"), ylim=options.get("ylim"),
                    show_level_legend=bool(options.get("show_level_legend", True)),
                    label_lines=bool(options.get("label_lines", True)),
                    annotations=options.get("annotations"),
                    title=title)
        return
    if alias == "profiles":
        x = bundle[_panel_value(panel, "x", 0)]
        profile_panel(ax, x, _series_map(panel, bundle, ctx=ctx), ctx,
                      xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                      logy=bool(options.get("logy")), direct=bool(options.get("direct", True)),
                      markers=bool(options.get("markers")),
                      markevery=options.get("markevery"),
                      legend=bool(options.get("legend")),
                      title=title,
                      legend_loc=str(options.get("legend_loc") or "best"),
                      legend_bbox=options.get("legend_bbox"),
                      legend_ncol=int(options.get("legend_ncol") or 1),
                      divide_by_value=options.get("divide_by_value"),
                      normalize=options.get("normalize"),
                      ylim=options.get("ylim"),
                      hline=options.get("hline"),
                      hline_label=options.get("hline_label"),
                      annotations=options.get("annotations"))
        # A real threshold/claim line is part of the evidence, not decoration.
        if options.get("level") is not None:
            ax.axhline(float(options["level"]), color=_semantic(ctx, "warn"),
                       lw=0.9, ls="--", zorder=1)
            if options.get("level_label"):
                # `level_label_x` lets the label sit where no series runs; the
                # default is the right edge, which is exactly where a saturating
                # series ends and can cross the label.
                lx = options.get("level_label_x")
                lx = float(lx) if lx is not None else float(x[-1])
                ax.annotate(str(options["level_label"]),
                            xy=(lx, float(options["level"])),
                            xytext=(float(options.get("level_label_dx", -4)),
                                    float(options.get("level_label_dy", 3))),
                            textcoords="offset points",
                            ha=str(options.get("level_label_ha", "right")), va="bottom",
                            fontsize=mpl.rcParams["legend.fontsize"],
                            color=_semantic(ctx, "warn"), zorder=6,
                            bbox={"facecolor": "white", "edgecolor": "none",
                                  "alpha": 0.95, "pad": 0.6})
        return
    if alias in ("paired_raincloud", "paired_dumbbell"):
        before = bundle[_panel_value(panel, "before", 0)]
        after = bundle[_panel_value(panel, "after", 1)]
        labels = options.get("labels") or [ctx.L("before"), ctx.L("after")]
        if alias == "paired_raincloud":
            paired_raincloud(ax, before, after, ctx, labels=labels,
                             xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                             title=title, seed=int(options.get("seed", 0)))
        else:
            row_labels = options.get("row_labels")
            if isinstance(row_labels, str) and row_labels in bundle:
                row_labels = [str(x) for x in bundle[row_labels]]
            paired_dumbbell(ax, before, after, ctx, labels=labels,
                            ylabel=options.get("ylabel"), title=title,
                            row_labels=row_labels)
        return
    if alias == "distribution_box":
        names = options.get("groups") or list(panel.get("fields") or [])
        if isinstance(names, str):
            names = [names]
        missing = [n for n in names if n not in bundle]
        if missing:
            raise ValueError(f"面板 {panel.get('id')}: 分布组缺少字段 {missing}")
        distribution_box(ax, {str(n): bundle[n] for n in names}, ctx,
                         ylabel=options.get("ylabel"), xlabel=options.get("xlabel"),
                         logy=bool(options.get("logy")), title=title)
        return
    if alias == "raincloud":
        opts_groups = options.get("groups")
        mapping = panel.get("field_mapping") or {}
        if isinstance(opts_groups, Mapping):
            groups = {str(k): bundle[str(v)] for k, v in opts_groups.items()}
        else:
            names = opts_groups or mapping.get("groups") or list(panel.get("fields") or [])
            if isinstance(names, str):
                names = [names]
            labels = options.get("group_labels") or names
            if len(labels) != len(names):
                raise ValueError(f"面板 {panel.get('id')}: group_labels 与 groups 长度不一致")
            groups = {str(label): bundle[str(n)] for label, n in zip(labels, names)}
        raincloud_groups(ax, groups, ctx,
                         xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                         sort=bool(options.get("sort", False)),
                         reference=options.get("level"),
                         reference_label=options.get("level_label"),
                         logx=bool(options.get("logx")), title=title,
                         value_labels=bool(options.get("value_labels")),
                         value_fmt=str(options.get("value_fmt", "{:.2f}")))
        return
    if alias == "distribution_violin":
        distribution_violin(ax, _distribution_groups(panel, bundle, options), ctx,
                            ylabel=options.get("ylabel"), xlabel=options.get("xlabel"),
                            logy=bool(options.get("logy")), title=title,
                            show_points=bool(options.get("show_points", True)),
                            seed=int(options.get("seed", 0)))
        return
    if alias == "histogram_distribution":
        histogram_distribution(ax, _distribution_groups(panel, bundle, options), ctx,
                               bins=int(options.get("bins") or 24),
                               density=bool(options.get("density", True)),
                               alpha=float(options.get("alpha", 0.50)),
                               xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                               title=title, logy=bool(options.get("logy")))
        return
    if alias == "ecdf":
        ecdf(ax, _distribution_groups(panel, bundle, options), ctx,
             xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
             title=title, logx=bool(options.get("logx")))
        return
    if alias == "ridgeline":
        groups = _distribution_groups(panel, bundle, options)
        order = options.get("order") or list(groups)
        if isinstance(order, str) and order in bundle:
            order = [str(x) for x in bundle[order]]
        ridgeline(ax, groups, order, ctx,
                  xlabel=options.get("xlabel"), title=title,
                  overlap=float(options.get("overlap", 1.6)),
                  fill=bool(options.get("fill", True)),
                  logx=bool(options.get("logx")))
        return
    if alias == "residual_panel":
        observed = bundle[_panel_value(panel, "observed", 0)]
        predicted = bundle[_panel_value(panel, "predicted", 1)]
        residual_panel(ax, observed, predicted, ctx,
                       xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                       title=title, show_band=bool(options.get("show_band", True)))
        return
    if alias == "streamfield":
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        u = bundle[_panel_value(panel, "u", 2)]
        v = bundle[_panel_value(panel, "v", 3)]
        streamfield(ax, x, y, u, v, ctx,
                    density=float(options.get("density", 1.4)),
                    colorbar_label=options.get("colorbar_label"),
                    xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                    title=title, cmap=options.get("cmap"))
        return
    if alias == "schematic_generic":
        entities = options.get("entities")
        relations = options.get("relations") or []
        if isinstance(entities, str) and entities in bundle:
            raise ValueError(f"面板 {panel.get('id')}: entities 需要 options 字典，不能是字段名")
        schematic_generic(ax, entities, relations, ctx, title=title,
                          box_w=float(options.get("box_w", 1.35)),
                          box_h=float(options.get("box_h", 0.58)))
        return
    if alias == "dotplot_matrix":
        rows = _strings(panel, bundle, "rows")
        columns = _strings(panel, bundle, "columns")
        size = bundle[_panel_value(panel, "size", 2)]
        color = bundle[_panel_value(panel, "color", 3)]
        dotplot_matrix(ax, rows, columns, size, color, ctx,
                       size_label=options.get("size_label"),
                       color_label=options.get("color_label"), title=title,
                       size_scale=float(options.get("size_scale", 420.0)),
                       cmap=options.get("cmap"))
        return
    if alias == "volcano_plot":
        features = _strings(panel, bundle, "features")
        effect = bundle[_panel_value(panel, "effect_size", 1)]
        p_value = bundle[_panel_value(panel, "adjusted_p", 2)]
        volcano_plot(ax, features, effect, p_value, ctx,
                     p_threshold=float(options.get("p_threshold", 0.05)),
                     effect_threshold=float(options.get("effect_threshold", 1.0)),
                     title=title, label_top=int(options.get("label_top", 8)),
                     xlabel=options.get("xlabel"), ylabel=options.get("ylabel"))
        return
    if alias == "waterfall_contribution":
        steps = _strings(panel, bundle, "steps")
        deltas = bundle[_panel_value(panel, "deltas", 1)]
        waterfall_contribution(ax, steps, deltas, ctx,
                               baseline=float(options.get("baseline", 0.0)),
                               ylabel=options.get("ylabel"), title=title,
                               value_fmt=str(options.get("value_fmt", "{:+.2f}")),
                               total_label=options.get("total_label"),
                               show_total=bool(options.get("show_total", True)))
        return
    if alias == "sensitivity_tornado":
        parameters = _strings(panel, bundle, "parameters")
        low = bundle[_panel_value(panel, "low", 1)]
        high = bundle[_panel_value(panel, "high", 2)]
        baseline = options.get("baseline")
        if baseline is None:
            mapping = panel.get("field_mapping") or {}
            fields = list(panel.get("fields") or [])
            if mapping.get("baseline") or len(fields) > 3:
                baseline = bundle[_panel_value(panel, "baseline", 3)]
            else:
                baseline = 0.0
        baseline = float(np.asarray(baseline).ravel()[0])
        sensitivity_tornado(ax, parameters, low, high, baseline, ctx,
                            xlabel=options.get("xlabel"), title=title,
                            sort=bool(options.get("sort", True)),
                            value_fmt=str(options.get("value_fmt", "{:+.2f}")))
        return
    if alias == "dot_interval":
        labels = _strings(panel, bundle, "labels", default=list(panel.get("fields") or []))
        values = bundle[_panel_value(panel, "values", 0)]
        low = high = None
        mapping = panel.get("field_mapping") or {}
        if mapping.get("low") or options.get("low"):
            low = bundle[str(mapping.get("low") or options["low"])]
        if mapping.get("high") or options.get("high"):
            high = bundle[str(mapping.get("high") or options["high"])]
        censored = None
        if mapping.get("censored") or options.get("censored"):
            censored = bundle[str(mapping.get("censored") or options["censored"])]
        censored_labels = None
        if mapping.get("censored_labels") or options.get("censored_labels"):
            censored_labels = bundle[str(mapping.get("censored_labels")
                                         or options["censored_labels"])]
        dot_interval(ax, labels, values, low, high, ctx,
                     reference=options.get("reference"),
                     xlabel=options.get("xlabel"), title=title,
                     groups=options.get("groups"),
                     sort=bool(options.get("sort", True)),
                     value_fmt=str(options.get("value_fmt", "{:.2f}")),
                     value_labels=bool(options.get("value_labels", True)),
                     censored_values=censored,
                     censored_labels=censored_labels,
                     censored_style=str(options.get("censored_style") or "arrow_right"),
                     xlim=options.get("xlim"),
                     reference_color=options.get("reference_color"),
                     label_map=options.get("label_map"),
                     interval_scope=str(options.get("interval_scope") or "per_point"),
                     interval_note=options.get("interval_note"),
                     highlight_threshold=options.get("highlight_threshold"),
                     highlight_color=options.get("highlight_color"),
                     value_label_side=str(options.get("value_label_side") or "below"))
        return
    if _recipe_name(panel) in ("ablation-bars", "ablation_bars"):
        labels = _strings(panel, bundle, "labels",
                          default=list(panel.get("fields") or []))
        values = bundle[_panel_value(panel, "values", 0)]
        grouped_bars(ax, labels,
                     {str(options.get("series_label") or ctx.L("value")): values},
                     ctx, horizontal=True, title=title,
                     value_fmt=str(options.get("value_fmt", "{:.2f}")),
                     value_labels=bool(options.get("value_labels", True)))
        return
    if _recipe_name(panel) in ("feature-importance", "feature_importance"):
        labels = _strings(panel, bundle, "features", default=None, required=False)
        if not labels:
            fields = [str(x) for x in panel.get("fields") or []]
            first = fields[0] if fields else None
            labels = bundle[first] if first and first in bundle else fields
        mapping = panel.get("field_mapping") or {}
        value_key = mapping.get("importance") or mapping.get("values")
        if not value_key:
            fields = [str(x) for x in panel.get("fields") or []]
            value_key = fields[1] if len(fields) > 1 else (fields[0] if fields else None)
        if not value_key:
            raise ValueError(
                f"面板 {panel.get('id')}: feature_importance 缺 importance/values 字段")
        values = bundle[str(value_key)]
        grouped_bars(ax, labels,
                     {str(options.get("series_label") or ctx.L("importance")): values},
                     ctx, horizontal=True, title=title,
                     value_fmt=str(options.get("value_fmt", "{:.3f}")),
                     value_labels=bool(options.get("value_labels", True)))
        return
    if alias == "sampled_bars":
        x = bundle[_panel_value(panel, "x", 0)]
        sampled_bars(ax, x, _series_map(panel, bundle, ctx=ctx), ctx,
                     times=options.get("times"),
                     n_samples=int(options.get("n_samples") or 5),
                     category_fmt=str(options.get("category_fmt") or "{:g}"),
                     xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                     title=title, horizontal=bool(options.get("horizontal")),
                     value_fmt=str(options.get("value_fmt", "{:.2f}")),
                     value_labels=bool(options.get("value_labels", True)),
                     hatches=bool(options.get("hatches", False)),
                     hline=options.get("hline", options.get("level")),
                     hline_label=options.get("hline_label",
                                              options.get("level_label")),
                     rotate_labels=options.get("rotate_labels", "auto"))
        return
    if alias == "grouped_bars":
        categories = _strings(panel, bundle, "categories")
        grouped_bars(ax, categories, _series_map(panel, bundle, ctx=ctx), ctx,
                     ylabel=options.get("ylabel"), xlabel=options.get("xlabel"),
                     horizontal=bool(options.get("horizontal")),
                     title=title, value_fmt=str(options.get("value_fmt", "{:.2f}")),
                     hatches=bool(options.get("hatches", False)),
                     value_labels=bool(options.get("value_labels", True)),
                     errors=options.get("errors"),
                     hline=options.get("hline", options.get("level")),
                     hline_label=options.get("hline_label",
                                              options.get("level_label")),
                     rotate_labels=options.get("rotate_labels", "auto"))
        return
    if alias == "stacked_composition":
        categories = _strings(panel, bundle, "categories")
        stacked_composition(ax, categories, _series_map(panel, bundle, "components", ctx=ctx), ctx,
                            ylabel=options.get("ylabel"), title=title,
                            normalize=bool(options.get("normalize")),
                            legend=bool(options.get("legend", True)))
        return
    if alias == "correlation_matrix":
        variables = _strings(panel, bundle, "variables", default=list(panel.get("fields") or []))
        matrix = bundle[_panel_value(panel, "matrix", 0)]
        correlation_matrix(ax, variables, matrix, ctx,
                           lower=bool(options.get("lower", True)), title=title,
                           colorbar_label=options.get("colorbar_label"))
        return
    if alias == "annotated_heatmap":
        rows = _strings(panel, bundle, "rows")
        columns = _strings(panel, bundle, "columns")
        mapping = panel.get("field_mapping") or {}
        value_key = mapping.get("values") or mapping.get("matrix")
        if not value_key:
            fields = [str(x) for x in (panel.get("fields") or [])]
            value_key = fields[-1] if fields else None
        if not value_key:
            raise ValueError(f"面板 {panel.get('id')}: annotated_heatmap 缺 values/matrix 字段")
        values = np.asarray(bundle[str(value_key)], float)
        if values.ndim != 2:
            raise ValueError(f"面板 {panel.get('id')}: annotated_heatmap values 必须是二维矩阵")
        if values.shape == (len(columns), len(rows)) and values.shape != (len(rows), len(columns)):
            values = values.T
        if values.shape != (len(rows), len(columns)):
            raise ValueError(
                f"面板 {panel.get('id')}: 矩阵 {values.shape} 与 rows={len(rows)} / "
                f"columns={len(columns)} 不匹配")
        def _even(n, k):
            k = max(1, min(int(k), n))
            return sorted(set(np.linspace(0, n - 1, k).round().astype(int).tolist()))
        # Default 10x8, but respect an explicit spec choice: the agent decides
        # how many cells stay readable. More cells are generally better, but
        # this is not a hard gate.
        ri = _even(len(rows), int(options.get("max_rows") or 10))
        ci = _even(len(columns), int(options.get("max_cols") or 8))
        values = values[np.ix_(ri, ci)]
        def _fmt_labels(labels):
            out = []
            for lab in labels:
                try:
                    out.append(f"{float(lab):.3g}")
                except (TypeError, ValueError):
                    out.append(str(lab))
            return out
        rows = _fmt_labels([rows[i] for i in ri])
        columns = _fmt_labels([columns[i] for i in ci])
        heatmap_panel(ax, values, rows, columns, ctx,
                      colorbar_label=options.get("colorbar_label"),
                      quantity=options.get("quantity"),
                      annotate=True, title=title,
                      label_rotation=float(options.get("label_rotation", 45.0)),
                      cmap=options.get("cmap"),
                      fmt=str(options.get("value_fmt", "{:.3g}")))
        return
    if alias == "heatmap":
        rows = _strings(panel, bundle, "rows")
        columns = _strings(panel, bundle, "columns")
        values = bundle[_panel_value(panel, "values", 0)]
        heatmap_panel(ax, values, rows, columns, ctx,
                      colorbar_label=options.get("colorbar_label"),
                      quantity=options.get("quantity"),
                      correlation=bool(options.get("correlation")),
                      annotate=options.get("annotate"), title=title,
                      cmap=options.get("cmap"),
                      fmt=str(options.get("value_fmt", "{:.3g}")))
        return
    if alias == "roc_curve":
        mapping = panel.get("field_mapping") or {}
        specs = options.get("curves") or []
        if not specs:
            raise ValueError(f"面板 {panel.get('id')}: roc_curve 需要 options.curves")
        curves = {}
        for item in specs:
            name = str(item.get("name") or item.get("model") or ctx.L("curve"))
            y_true = item.get("y_true") or mapping.get("y_true")
            y_score = item.get("y_score") or mapping.get("y_score")
            if not y_true or not y_score:
                raise ValueError(f"面板 {panel.get('id')}: ROC {name} 缺少 y_true/y_score")
            curves[name] = (bundle[str(y_true)], bundle[str(y_score)])
        roc_panel(ax, curves, ctx, title=title)
        return
    if alias == "taylor":
        models = _strings(panel, bundle, "models")
        correlation = bundle[_panel_value(panel, "correlation", 0)]
        std_ratio = bundle[_panel_value(panel, "std_ratio", 1)]
        taylor_panel(ax, models, correlation, std_ratio, ctx,
                     title=title, label_points=bool(options.get("label_points", True)))
        return
    if alias == "radar":
        categories = _strings(panel, bundle, "categories",
                              default=(panel.get("options") or {}).get("metrics"))
        radar_panel(ax, categories, _series_map(panel, bundle, ctx=ctx), ctx,
                    normalize=bool(options.get("normalize")), title=title,
                    legend=bool(options.get("legend", True)))
        return
    if alias == "surface3d":
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        z = bundle[_panel_value(panel, "z", 2)]
        view = options.get("view")
        if isinstance(view, Mapping):
            view = dict(view)
        elif isinstance(view, (list, tuple)) and len(view) == 2:
            view = {"elev": float(view[0]), "azim": float(view[1])}
        else:
            view = None
        surface3d_panel(ax, x, y, z, ctx,
                        quantity=str(options.get("quantity") or "response_surface"),
                        colorbar_label=options.get("colorbar_label"),
                        view=view,
                        title=title, xlabel=options.get("xlabel"),
                        ylabel=options.get("ylabel"), zlabel=options.get("zlabel"),
                        level=options.get("level"),
                        level_color=options.get("level_color"),
                        colorbar=bool(options.get("colorbar", True)),
                        cmap=options.get("cmap"))
        return
    if alias == "trajectory":
        mapping = panel.get("field_mapping") or {}
        x = bundle[_panel_value(panel, "x", 0)]
        y = bundle[_panel_value(panel, "y", 1)]
        order_field = options.get("order") or mapping.get("path_order")
        time_field = options.get("time") or mapping.get("time")
        order = bundle[str(order_field)] if order_field and str(order_field) in bundle else None
        time = bundle[str(time_field)] if time_field and str(time_field) in bundle else None
        trajectory_panel(ax, x, y, ctx, order=order, time=time,
                         xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                         title=title, stride=int(options.get("stride") or 1),
                         point_size=float(options.get("point_size") or 14))
        return
    if alias == "convergence":
        resolution = bundle[_panel_value(panel, "resolution", 0)]
        values = bundle[_panel_value(panel, "values", 1)]
        mapping = panel.get("field_mapping") or {}
        ref = options.get("reference")
        if ref is None and mapping.get("reference") and str(mapping["reference"]) in bundle:
            arr = np.asarray(bundle[str(mapping["reference"])]).ravel()
            ref = float(arr[0]) if arr.size else None
        convergence_panel(ax, resolution, values, ctx,
                          reference=ref,
                          xlabel=options.get("xlabel"), ylabel=options.get("ylabel"),
                          logx=bool(options.get("logx")), logy=bool(options.get("logy")),
                          normalize=bool(options.get("normalize")),
                          band_pct=options.get("band_pct"),
                          vline=options.get("vline"),
                          value_labels=bool(options.get("value_labels")),
                          value_fmt=str(options.get("value_fmt", "{:+.3f}")),
                          title=title)
        return
    if alias == "timeline":
        mapping = panel.get("field_mapping") or {}
        opts_events = options.get("events")
        if isinstance(opts_events, dict):
            events = {str(k): float(v) for k, v in opts_events.items()}
        else:
            labels_field = (opts_events or mapping.get("events")
                            or mapping.get("labels") or options.get("labels"))
            times_field = options.get("times") or mapping.get("times")
            if not (labels_field and times_field
                    and str(labels_field) in bundle and str(times_field) in bundle):
                raise ValueError(
                    f"面板 {panel.get('id')}: timeline 需要 options.events 字典，"
                    "或 field_mapping 同时给出 labels/events 与 times")
            events = {str(name): float(t)
                      for name, t in zip(bundle[str(labels_field)], bundle[str(times_field)])}
        timeline_panel(ax, events, ctx, title=title, xlabel=options.get("xlabel"))
        return
    if alias == "cylinder":
        radius = float(options.get("radius_cm") or 0.5)
        profile = bundle[_panel_value(panel, "profile", 0)]
        cylinder_schematic(ax, radius, profile, ctx,
                           length_cm=float(options.get("length_cm", 8.0)), title=title)
        return
    raise ValueError(f"未接线的 recipe {recipe!r}")


def _panel_source_data(panel: Mapping, bundle: Mapping):
    """A generic tidy CSV for a declarative panel.

    ⑦ may pass its own ``source_data`` for transformed panels; this covers the
    direct field-to-axes case so every declarative figure has traceable numbers.
    """
    names = [str(f) for f in (panel.get("fields") or []) if str(f) in bundle]
    if not names:
        return None
    arrays = [np.asarray(bundle[name]) for name in names]
    if all(a.ndim == 1 for a in arrays) and len({a.shape[0] for a in arrays}) == 1:
        header = names
        rows = zip(*[a.tolist() for a in arrays])
        return {str(panel.get("id") or "a"): (header, rows)}
    if (len(arrays) == 3 and arrays[0].ndim == 1 and arrays[1].ndim == 1
            and arrays[2].ndim == 2 and arrays[2].shape == (len(arrays[1]), len(arrays[0]))):
        x, y, z = arrays
        header = names
        rows = ((x[j].item() if hasattr(x[j], "item") else x[j],
                 y[i].item() if hasattr(y[i], "item") else y[i],
                 z[i, j].item() if hasattr(z[i, j], "item") else z[i, j])
                for i in range(len(y)) for j in range(len(x)))
        return {str(panel.get("id") or "a"): (header, rows)}
    header = ["index"] + names
    total = max(int(a.size) for a in arrays)
    rows = []
    for k in range(total):
        row = [k]
        for a in arrays:
            flat = a.reshape(-1)
            row.append(flat[k].item() if k < flat.size and hasattr(flat[k], "item") else
                       (flat[k] if k < flat.size else ""))
        rows.append(row)
    return {str(panel.get("id") or "a"): (header, rows)}


def _axes_for(fig, panel: Mapping, layout: Mapping, index: int, ctx: Context,
              width_mm: float, height_mm: float):
    recipe = _AXES_RECIPES.get(_resolved_recipe_name(panel))
    projection = panel.get("projection")
    if projection is None:
        projection = "polar" if recipe == "radar" else ("3d" if recipe == "surface3d" else None)
    kind = str(layout.get("kind") or "grid")
    if kind not in {"single", "grid", "mm"}:
        raise ValueError(f"未知 layout.kind={kind!r}；支持 single/grid/mm")
    if kind == "mm":
        box = panel.get("axes_mm")
        if not box or len(box) != 4:
            raise ValueError(f"面板 {panel.get('id')}: layout.kind=mm 需要 axes_mm=[x,y,w,h]")
        kwargs = {"projection": projection} if projection else {}
        return axes_mm(fig, float(box[0]), float(box[1]), float(box[2]), float(box[3]),
                       width_mm=width_mm, height_mm=height_mm, **kwargs)
    if kind == "single":
        if index > 0:
            raise ValueError("layout.kind=single 只能有一个面板")
        kwargs = {"projection": projection} if projection else {}
        return fig.add_subplot(111, **kwargs)
    rows = int(layout.get("rows") or 1)
    cols = int(layout.get("cols") or 1)
    gs = fig.add_gridspec(rows, cols, left=0.09, right=0.95, top=0.90, bottom=0.12,
                          wspace=0.42, hspace=0.52)
    kwargs = {"projection": projection} if projection else {}
    return fig.add_subplot(gs[index // cols, index % cols], **kwargs)


def render_spec(spec: Mapping, root: str | Path, ctx: Context | None = None,
                allow_duplicate: bool = False):
    """Render one declarative figure from its bundle + spec.

    This is the default implementation of ⑦'s renderer.  It never writes
    ``figures/data`` / ``spec`` / ``lock``; it reads the bundle and hands the
    pixels to ``save_figure``.  Specs that need a bespoke composition set
    ``render.mode = "custom"`` and are handled by ``figures/make_figures.py``.
    """
    import re
    root = Path(root)
    spec = dict(spec)
    figure_id = str(spec.get("figure_id") or "")
    if not figure_id:
        raise ValueError("spec.figure_id 为空")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", figure_id):
        raise ValueError(f"spec.figure_id 不合法：{figure_id!r}")
    render = spec.get("render") or {}
    if not isinstance(render, Mapping):
        raise ValueError(f"{figure_id}: spec.render 必须是对象")
    if str(render.get("mode") or "declarative") != "declarative":
        raise ValueError(f"{figure_id}: render.mode={render.get('mode')!r}，请交给自定义渲染器")
    atlas_mode = str(render.get("atlas") or "").strip().lower() in {"auto", "1", "true", "yes"}
    atlas_render = None
    if atlas_mode:
        try:
            from atlas_adapter import render_panel as atlas_render
        except Exception as exc:      # noqa: BLE001 - standalone data-figures
            raise ValueError(
                f"{figure_id}: render.atlas=auto 但 atlas_adapter 不可用：{exc}") from exc
    ctx = ctx or context(root, template=spec.get("template"))
    bundle = load_bundle(root, figure_id)
    width = float(spec.get("width_mm") or ctx.width_mm)
    height = float(spec.get("height_mm") or ctx.height_mm)
    layout = spec.get("layout") or _default_layout(spec.get("panels") or [])
    if not isinstance(layout, Mapping):
        raise ValueError(f"{figure_id}: spec.layout 必须是对象")
    panels = [p for p in (spec.get("panels") or []) if isinstance(p, dict)]
    if not panels:
        raise ValueError(f"{figure_id}: spec.panels 为空")
    if str(layout.get("kind") or "grid") == "grid":
        # `{"kind":"grid"}` without rows/cols used to put every panel in cell
        # (0,0) — they silently overlapped.  Fill the auto grid from panel count.
        layout = dict(layout)
        auto = _default_layout(panels)
        layout.setdefault("rows", auto.get("rows", 1))
        layout.setdefault("cols", auto.get("cols", 1))
        if not layout.get("rows") or not layout.get("cols"):
            layout["rows"], layout["cols"] = auto.get("rows", 1), auto.get("cols", 1)
        try:
            _rows, _cols = int(layout["rows"]), int(layout["cols"])
        except (TypeError, ValueError):
            raise ValueError(f"{figure_id}: layout.rows/cols 必须是整数")
        if _rows * _cols < len(panels):
            raise ValueError(
                f"{figure_id}: layout grid {_rows}×{_cols} 放不下 {len(panels)} 个面板")
    panel_ids = []
    for index, panel in enumerate(panels):
        if isinstance(panel.get("fields"), str):
            panel["fields"] = [panel["fields"]]
        if "field_mapping" in panel and not isinstance(panel["field_mapping"], Mapping):
            raise ValueError(f"{figure_id}: 面板 field_mapping 必须是对象")
        if "options" in panel and not isinstance(panel["options"], Mapping):
            raise ValueError(f"{figure_id}: 面板 options 必须是对象")
        pid = str(panel.get("id") or chr(ord("a") + index))
        panel["id"] = pid
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", pid):
            raise ValueError(f"{figure_id}: 面板 id 不合法：{pid!r}")
        panel_ids.append(pid)
    if len(panel_ids) != len(set(panel_ids)):
        raise ValueError(f"{figure_id}: 面板 id 重复：{panel_ids}")
    with style(ctx, width_mm=width) as settings:
        fig = canvas(ctx, width_mm=width, height_mm=height, constrained=False)
        source_data = {}
        axes = []
        for index, panel in enumerate(panels):
            ax = _axes_for(fig, panel, layout, index, ctx, width, height)
            axes.append(ax)
            if atlas_render is not None:
                if not atlas_render(ax, panel, bundle, ctx):
                    raise ValueError(
                        f"{figure_id}/{panel.get('id')}: render.atlas=auto 的 "
                        f"recipe {panel.get('recipe')!r} 没有 atlas 适配；"
                        f"请改用受支持的面板，或去掉 render.atlas")
            else:
                _render_panel(ax, panel, bundle, ctx)
            data = _panel_source_data(panel, bundle)
            if data:
                source_data.update(data)
        if isinstance(spec.get("figure_legend"), Mapping):
            raise ValueError(
                "spec.figure_legend 是整图级图例：图例必须放在对应面板的上方")
        if getattr(fig, "legends", None) and len(axes) > 1:
            raise ValueError(
                "多面板图里出现了整图级 fig.legend；图例必须放在对应面板上方")
        _lift_axes_legends(fig)
        stats = spec.get("statistics") or {}
        if not isinstance(stats, dict):
            stats = {}
        interval = stats.get("interval") or {}
        if not isinstance(interval, dict):
            interval = {}
        if str(interval.get("kind") or "none") == "none":
            interval_text = ctx.L("no_interval")
        else:
            interval_text = ctx.L("interval").format(
                kind=interval.get("kind"),
                method=interval.get("method") or ctx.L("method_not_stated"))
        exclusions = spec.get("exclusions")
        if not exclusions:
            exclusions = ctx.L("none")
        meta = {
            "intervals": interval_text,
            "exclusions": str(exclusions),
            "spec": f"figures/spec/{figure_id}.json",
            "figure_lock": f"figures/{figure_id}.lock.json",
            "data": f"figures/data/{figure_id}.npz",
        }
        # Record the atlas D each legacy recipe resolved to; composite recipes
        # have no single template and are omitted.
        atlas = {}
        for panel in panels:
            mapped = atlas_target(panel.get("recipe"))
            if mapped and mapped.get("atlas"):
                atlas[str(panel.get("id"))] = mapped["atlas"]
        if atlas:
            meta["atlas"] = atlas
        spec_sources = spec.get("sources")
        if isinstance(spec_sources, (str, Path)):
            spec_sources = [str(spec_sources)]
        sources = lock_sources(root, figure_id) or list(spec_sources or [])
        caption = str(spec.get("caption") or spec.get("claim") or "")
        try:
            entry = save_figure(
                fig, root, figure_id, ctx, settings,
                sources=sources,
                script=str(render.get("script") or "figures/make_figures.py"),
                claim=str(spec.get("claim") or ""),
                caption=caption,
                source_data=source_data,
                meta=meta,
                allow_duplicate=allow_duplicate,
            )
        finally:
            plt.close(fig)
        return entry


def render_specs(root: str | Path, figures: Sequence[str] | None = None,
                 ctx: Context | None = None) -> list[dict]:
    """Render every declarative spec (or the selected ids) under ``figures/spec``."""
    root = Path(root)
    spec_dir = root / "figures" / "spec"
    if not spec_dir.is_dir():
        return []
    out = []
    # `None` = render all; an explicit empty list = render none (the caller
    # already determined that every spec failed its lock).
    if isinstance(figures, (str, Path)):
        figures = [str(figures)]
    wanted = None if figures is None else set(figures)
    for path in sorted(spec_dir.glob("*.json")):
        try:
            spec = load_spec(root, path.stem)
        except ValueError as exc:
            print(f"skip {path.stem}: {exc}", flush=True)
            continue
        if not spec:
            continue
        if wanted is not None and path.stem not in wanted:
            continue
        render = spec.get("render") or {}
        mode = render.get("mode") if isinstance(render, Mapping) else "declarative"
        if str(mode or "declarative") != "declarative":
            print(f"skip {path.stem}: render.mode=custom", flush=True)
            continue
        spec_ctx = ctx or context(root, template=spec.get("template"))
        out.append(render_spec(spec, root, spec_ctx))
    return out


# recipes: six generic templates in the data-recipe-library module
def shap_combo(fig, features: Sequence[str], contributions, feature_values=None,
               ctx: Context | None = None, *, class_index: int = 0, top_n: int = 10,
               seed: int = 0):
    """Two-panel attribution view: mean |contribution| bars + beeswarm.

    ``contributions`` is ``(n_samples, n_features)`` or
    ``(n_samples, n_features, n_classes)``.  ``feature_values`` has the same
    first two dimensions; when omitted, colour encodes the signed contribution.
    """
    if ctx is None:
        raise ValueError("shap_combo needs the context (ctx)")
    features = [ctx.data_label(str(f)) for f in features]
    c = np.asarray(contributions, float)
    if c.ndim == 3:
        c = c[:, :, int(class_index)]
    if c.ndim != 2 or c.shape[1] != len(features):
        raise ValueError("contributions must be (n_samples, n_features[, n_classes])")
    if feature_values is None:
        fv = None
    else:
        fv = np.asarray(feature_values, float)
        if fv.ndim == 3:
            fv = fv[:, :, int(class_index)]
        if fv.shape != c.shape:
            raise ValueError("feature_values must match contributions")
    importance = np.mean(np.abs(c), axis=0)
    order = np.argsort(importance)[::-1][:max(1, int(top_n))]
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.65], wspace=0.08)
    ax_bar = fig.add_subplot(gs[0, 0])
    ax_swarm = fig.add_subplot(gs[0, 1])
    cols = _series(ctx)
    y = np.arange(len(order))
    ax_bar.barh(y, importance[order], color=cols[0], edgecolor=_semantic(ctx, "ink"), linewidth=0.5)
    ax_bar.set_yticks(y, [features[i] for i in order])
    ax_bar.invert_yaxis()
    ax_bar.set_xlabel(ctx.L("importance"))
    clean(ax_bar, grid="x")

    rng = np.random.default_rng(seed)
    if fv is None:
        vmax = max(1e-12, float(np.nanmax(np.abs(c[:, order]))))
        cmap = mpl.colormaps["RdBu_r"]
        norm = mpl.colors.Normalize(-vmax, vmax)
        color_label = ctx.L("contribution")
    else:
        cmap = mpl.colormaps[ctx.tokens.get("shap_cmap", "coolwarm")]
        norm = mpl.colors.Normalize(float(np.nanmin(fv[:, order])),
                                    float(np.nanmax(fv[:, order])))
        color_label = ctx.L("value")
    for rank, fi in enumerate(order):
        x = c[:, fi]
        jitter = rng.uniform(-0.28, 0.28, len(x))
        color = (fv[:, fi] if fv is not None else x)
        ax_swarm.scatter(x, np.full(len(x), rank) + jitter, c=color, cmap=cmap, norm=norm,
                         s=7, alpha=0.65, linewidth=0, rasterized=True)
    ax_swarm.axvline(0, color=_semantic(ctx, "line"), lw=0.8)
    ax_swarm.set_yticks(y, [features[i] for i in order])
    ax_swarm.invert_yaxis()
    ax_swarm.set_xlabel(ctx.L("contribution"))
    clean(ax_swarm, grid="x")
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=ax_swarm, label=color_label, shrink=.82, pad=0.02)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    return ax_bar, ax_swarm


def roc_curve_ci(ax, curves: Mapping[str, Sequence[tuple]], ctx: Context, *,
                 n_grid: int = 101, band: str = "sd", title: str | None = None):
    """Fold-level ROC curves with a mean line and a variability band.

    ``curves[name]`` is a sequence of ``(fpr, tpr)`` or ``(y_true, y_score)``
    pairs.  The band is ``±1 sample SD`` across folds by default; ``band='ci'``
    uses a normal 95% interval of the mean (also across folds).
    """
    grid = np.linspace(0, 1, int(n_grid))
    cols = _series(ctx)
    for i, (name, folds) in enumerate(curves.items()):
        tprs, areas = [], []
        for fold in folds:
            if len(fold) != 2:
                raise ValueError("each fold must be (fpr, tpr) or (y_true, y_score)")
            a, b = np.asarray(fold[0], float), np.asarray(fold[1], float)
            binary_a = set(np.unique(a).tolist()) <= {0.0, 1.0}
            looks_like_curve = (a.ndim == 1 and b.ndim == 1 and len(a) > 2
                                and a[0] == 0 and a[-1] == 1 and b[0] == 0 and b[-1] == 1
                                and np.all(np.diff(a) >= 0)
                                and np.all((a >= 0) & (a <= 1))
                                and np.all((b >= 0) & (b <= 1)))
            if looks_like_curve and not (binary_a and len(np.unique(b)) > 2):
                fpr, tpr = a, b
            else:
                fpr, tpr = _roc_points(a, b)
            order = np.argsort(fpr)
            fpr, tpr = fpr[order], tpr[order]
            tprs.append(np.interp(grid, fpr, tpr))
            areas.append(_auc(fpr, tpr))
        tprs = np.asarray(tprs)
        mean = tprs.mean(axis=0)
        sd = tprs.std(axis=0, ddof=1) if len(tprs) > 1 else np.zeros_like(mean)
        half = (1.96 * sd / np.sqrt(len(tprs))) if (band == "ci" and len(tprs) > 1) else sd
        color = cols[i % len(cols)]
        auc_sd = np.std(areas, ddof=1) if len(areas) > 1 else 0.0
        ax.plot(grid, mean, color=color, lw=1.4,
                label=f"{name}（AUC {np.mean(areas):.2f}±{auc_sd:.2f}）")
        if len(tprs) > 1:
            ax.fill_between(grid, np.clip(mean - half, 0, 1), np.clip(mean + half, 0, 1),
                            color=color, alpha=0.17, linewidth=0)
    ax.plot([0, 1], [0, 1], color=_semantic(ctx, "muted"), ls=":", lw=0.8)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(ctx.L("false_positive_rate"))
    ax.set_ylabel(ctx.L("true_positive_rate"))
    ax.legend(loc="lower right", fontsize=mpl.rcParams["legend.fontsize"] * 0.9)
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def split_violin_corr_matrix(fig, features: Sequence[str], groups: Mapping[str, np.ndarray],
                             ctx: Context, *, corr_matrix=None):
    """Lower-triangle correlation matrix with split violins on the diagonal.

    ``groups`` maps a group name to an array ``(n_group, n_features)``.  The
    diagonal compares the first two groups; extra groups are ignored on the
    diagonal but still enter the correlation matrix.
    """
    names = list(groups)
    if len(names) < 2:
        raise ValueError("need at least two groups for split violins")
    mats = [np.asarray(groups[n], float) for n in names]
    if any(m.ndim != 2 or m.shape[1] != len(features) for m in mats):
        raise ValueError("each group must be (n_group, n_features)")
    allv = np.vstack(mats)
    corr = np.asarray(corr_matrix, float) if corr_matrix is not None else np.corrcoef(allv, rowvar=False)
    k = len(features)
    if corr.shape != (k, k):
        raise ValueError("corr_matrix must be (n_features, n_features)")
    cols = _series(ctx)
    gs = fig.add_gridspec(k, k, hspace=0.06, wspace=0.06)
    cmap = mpl.colormaps[(ctx.tokens or {}).get("correlation_cmap", "RdBu_r")]
    for i in range(k):
        for j in range(k):
            ax = fig.add_subplot(gs[i, j])
            ax.set_xticks([]); ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            if i > j:
                ax.add_patch(Rectangle((0, 0), 1, 1, color=cmap((corr[i, j] + 1) / 2), lw=0))
                ax.text(0.5, 0.5, f"{corr[i, j]:.2f}", ha="center", va="center",
                        fontsize=mpl.rcParams["xtick.labelsize"] * 0.8,
                        color="white" if abs(corr[i, j]) > 0.6 else _semantic(ctx, "ink"))
                ax.set_xlim(0, 1); ax.set_ylim(0, 1)
            elif i == j:
                vals1, vals2 = mats[0][:, i], mats[1][:, i]
                lo, hi = float(np.nanmin(np.r_[vals1, vals2])), float(np.nanmax(np.r_[vals1, vals2]))
                if hi <= lo:
                    hi = lo + 1e-9
                ax.set_xlim(0, 1); ax.set_ylim(lo, hi)
                _kde_half(ax, vals1, 0.5, "left", cols[0], width=0.34)
                _kde_half(ax, vals2, 0.5, "right", cols[1], width=0.34)
                for vals, side in ((vals1, -0.02), (vals2, 0.02)):
                    q = np.quantile(vals, [0.25, 0.5, 0.75])
                    ax.plot([0.5 + side, 0.5 + side], [q[0], q[2]],
                            color=_semantic(ctx, "ink"), lw=1.0)
                ax.text(0.5, 0.97, features[i], ha="center", va="top",
                        transform=ax.transAxes,
                        fontsize=mpl.rcParams["xtick.labelsize"] * 0.8,
                        fontweight="bold")
            else:
                ax.axis("off")
    return gs


def circular_heatmap(ax, categories: Sequence[str], metrics: Sequence[str], values,
                     ctx: Context, *, cmap: str = "viridis", title: str | None = None):
    """Grouped circular heatmap: categories around the circle, metrics as rings."""
    if getattr(ax, "name", "") != "polar":
        raise ValueError("circular_heatmap requires a polar Axes")
    cats, mets = list(categories), list(metrics)
    v = np.asarray(values, float)
    if v.shape != (len(cats), len(mets)):
        raise ValueError("values must be (n_categories, n_metrics)")
    n = len(cats)
    width = 2 * np.pi / max(1, n)
    gap = width * 0.08
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    norm = mpl.colors.Normalize(float(np.nanmin(v)), float(np.nanmax(v)))
    cm = mpl.colormaps[cmap]
    ring = 1.0 / max(1, len(mets))
    for i in range(n):
        theta = i * width + width / 2
        for j in range(len(mets)):
            ax.bar(theta, ring * 0.92, width=width - gap, bottom=j * ring,
                   color=cm(norm(v[i, j])), edgecolor="white", linewidth=0.5, align="center")
    ax.set_xticks([i * width + width / 2 for i in range(n)], cats)
    ax.set_yticks([(j + 0.5) * ring for j in range(len(mets))])
    ax.set_yticklabels([])
    ax.set_ylim(0, len(mets) * ring)
    ax.tick_params(axis="x", labelsize=mpl.rcParams["xtick.labelsize"])
    handles = [Patch(facecolor="white", edgecolor=_semantic(ctx, "line"),
                     label=f"{j+1}. {m}") for j, m in enumerate(mets)]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.18, 1.06),
              frameon=False, fontsize=mpl.rcParams["legend.fontsize"] * 0.9,
              handlelength=1.0, handleheight=0.8)
    ax.spines["polar"].set_visible(False)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = ax.figure.colorbar(sm, ax=ax, label=ctx.L("value"), shrink=.8, pad=0.06)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=12)
    return ax


def distribution_composite(fig, categories: Sequence[str], components: Mapping[str, Sequence[float]],
                           observations: Mapping[str, Sequence[float]], ctx: Context, *,
                           normalize: bool = False):
    """Stacked composition + group raincloud + boxplot, one generic main composite."""
    cats = list(categories)
    obs = {k: np.asarray(v, float) for k, v in observations.items()}
    if not obs:
        raise ValueError("observations must contain at least one group")
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.25, 0.9], wspace=0.35)
    ax1 = fig.add_subplot(gs[0, 0])
    stacked_composition(ax1, cats, components, ctx, normalize=normalize, legend=True)
    ax1.set_title(ctx.L("composition"), loc="left", fontweight="bold", pad=4)
    ax2 = fig.add_subplot(gs[0, 1])
    cols = _series(ctx)
    for i, (name, vals) in enumerate(obs.items()):
        _kde_half(ax2, vals, float(i), "right", cols[i % len(cols)], width=0.32)
        rng = np.random.default_rng(i)
        ax2.scatter(np.full(len(vals), i) + rng.uniform(-0.06, 0.06, len(vals)), vals,
                    s=6, color=cols[i % len(cols)], alpha=0.5, linewidth=0)
        q = np.quantile(vals, [0.25, 0.5, 0.75])
        ax2.plot([i - 0.05, i + 0.05], [q[1], q[1]], color=_semantic(ctx, "ink"), lw=1.3)
        ax2.plot([i, i], [q[0], q[2]], color=_semantic(ctx, "ink"), lw=0.9)
    ax2.set_xticks(range(len(obs)), list(obs))
    ax2.set_ylabel(ctx.L("value"))
    ax2.set_title(ctx.L("distribution"), loc="left", fontweight="bold", pad=4)
    clean(ax2)
    ax3 = fig.add_subplot(gs[0, 2])
    ax3.boxplot(list(obs.values()), tick_labels=list(obs), widths=0.45, showfliers=False)
    ax3.set_title(ctx.L("comparison"), loc="left", fontweight="bold", pad=4)
    ax3.tick_params(axis="x", labelrotation=30)
    clean(ax3)
    return ax1, ax2, ax3


def chord_diagram(ax, links: Sequence[tuple[str, str, float]], ctx: Context, *,
                  title: str | None = None, min_weight: float = 0.0):
    """Generic chord diagram for source -> target weights."""
    links = [(str(s), str(t), float(w)) for s, t, w in links if float(w) > min_weight]
    if not links:
        raise ValueError("no links above min_weight")
    nodes = list(dict.fromkeys([s for s, _, _ in links] + [t for _, t, _ in links]))
    total = sum(w for _, _, w in links)
    if total <= 0:
        raise ValueError("weights must sum to a positive value")
    per = 180.0 / total
    colors = _series(ctx)
    node_color = {n: colors[i % len(colors)] for i, n in enumerate(nodes)}
    node_total = {n: 0.0 for n in nodes}
    for s, t, w in links:
        node_total[s] += w
        node_total[t] += w
    start = 90.0
    node_arc = {}
    for n in nodes:
        span = per * node_total[n]
        node_arc[n] = (start, start - span)
        start -= span + 1.2
    for n in nodes:
        a0, a1 = node_arc[n]
        ax.add_patch(patches.Wedge((0, 0), 1.0, a1, a0, width=0.045,
                                   facecolor=node_color[n], edgecolor="none", zorder=5))
        mid = np.radians((a0 + a1) / 2)
        ax.text(1.13 * np.cos(mid), 1.13 * np.sin(mid), n,
                ha="left" if np.cos(mid) >= 0 else "right", va="center",
                fontsize=mpl.rcParams["legend.fontsize"] * 0.95)
    src_cursor = {n: node_arc[n][0] for n in nodes}
    tgt_cursor = {n: node_arc[n][1] for n in nodes}
    for s, t, w in links:
        span = per * w
        s0, s1 = src_cursor[s], src_cursor[s] - span
        t0, t1 = tgt_cursor[t], tgt_cursor[t] + span
        src_cursor[s] = s1
        tgt_cursor[t] = t1
        p0 = (np.cos(np.radians(s0)), np.sin(np.radians(s0)))
        p1 = (np.cos(np.radians(s1)), np.sin(np.radians(s1)))
        p2 = (np.cos(np.radians(t1)), np.sin(np.radians(t1)))
        p3 = (np.cos(np.radians(t0)), np.sin(np.radians(t0)))
        verts = [p0, (0, 0), (0, 0), p2, p3, (0, 0), (0, 0), p1, p0]
        codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                 MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                 MplPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=node_color[s],
                               edgecolor="none", alpha=0.30, zorder=1))
    ax.set_aspect("equal")
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.28, 1.28)
    ax.axis("off")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


# recipes: distribution and diagnostic contracts that were previously external
def distribution_violin(ax, groups: Mapping[str, Sequence[float]], ctx: Context, *,
                        ylabel: str | None = None, xlabel: str | None = None,
                        logy: bool = False, title: str | None = None,
                        show_points: bool = True, seed: int = 0):
    """Full violin + box + points.

    ``raincloud_groups`` deliberately hides half the density; this recipe keeps
    both sides, so it is the right choice only when the shape itself is the
    claim and each group has enough observations for a density estimate.
    """
    names = list(groups)
    vals = [np.asarray(groups[n], float).ravel() for n in names]
    vals = [v[np.isfinite(v)] for v in vals]
    if not vals or any(len(v) == 0 for v in vals):
        raise ValueError("distribution_violin needs non-empty groups")
    cols = _series(ctx)
    parts = ax.violinplot(vals, showmeans=False, showmedians=False,
                          showextrema=False, widths=0.72)
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(cols[i % len(cols)])
        body.set_edgecolor(_semantic(ctx, "line"))
        body.set_linewidth(0.6)
        body.set_alpha(0.35)
    ax.boxplot(vals, widths=0.10, patch_artist=True, showfliers=False,
               medianprops={"color": _semantic(ctx, "ink"), "lw": 1.1},
               whiskerprops={"color": _semantic(ctx, "line"), "lw": 0.7},
               capprops={"color": _semantic(ctx, "line"), "lw": 0.7},
               boxprops={"facecolor": "white", "edgecolor": _semantic(ctx, "line"),
                         "lw": 0.6})
    if show_points:
        rng = np.random.default_rng(seed)
        for i, v in enumerate(vals):
            ax.scatter(np.full(len(v), i + 1) + rng.uniform(-0.10, 0.10, len(v)),
                       v, s=5.5, color=cols[i % len(cols)], alpha=0.55,
                       linewidth=0, zorder=3)
    if logy:
        ax.set_yscale("log")
    ax.set_xticks(np.arange(1, len(names) + 1), names)
    ax.set_ylabel(ylabel or ctx.L("value"))
    if xlabel:
        ax.set_xlabel(xlabel)
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def residual_panel(ax, observed, predicted, ctx: Context, *,
                   xlabel: str | None = None, ylabel: str | None = None,
                   title: str | None = None, show_band: bool = True):
    """Residual scatter against the prediction, with a zero line.

    The signed residual is ``observed - predicted``; an unsigned error would
    hide the systematic over/under-prediction this panel is meant to expose.
    """
    obs = np.asarray(observed, float).ravel()
    pred = np.asarray(predicted, float).ravel()
    if obs.shape != pred.shape:
        raise ValueError("observed and predicted must be paired")
    resid = obs - pred
    ax.scatter(pred, resid, s=12, color=_series(ctx)[0], alpha=0.55,
               linewidth=0, zorder=3)
    ax.axhline(0, color=_semantic(ctx, "line"), lw=1.0, zorder=2)
    if show_band and len(resid) > 2:
        sd = float(np.nanstd(resid))
        if sd > 0:
            for sign in (-2, 2):
                ax.axhline(sign * sd, color=_semantic(ctx, "muted"), lw=0.7,
                           ls=":", zorder=1)
    ax.set_xlabel(xlabel or ctx.L("predicted"))
    ax.set_ylabel(ylabel or ctx.L("residual"))
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def streamfield(ax, x, y, u, v, ctx: Context, *, density: float = 1.4,
                colorbar_label: str | None = None, xlabel: str | None = None,
                ylabel: str | None = None, title: str | None = None,
                cmap: str | None = None):
    """Streamline field from a regular grid; colour and length both encode speed."""
    x = np.asarray(x, float).ravel()
    y = np.asarray(y, float).ravel()
    u = np.asarray(u, float)
    v = np.asarray(v, float)
    if u.shape == (len(x), len(y)) and u.shape != (len(y), len(x)):
        u, v = u.T, v.T
    if u.shape != (len(y), len(x)) or v.shape != u.shape:
        raise ValueError("streamfield needs u,v shaped (len(y), len(x))")
    speed = np.hypot(u, v)
    lo, hi = float(np.nanmin(speed)), float(np.nanmax(speed))
    norm = mpl.colors.Normalize(vmin=lo, vmax=hi if hi > lo else lo + 1e-12)
    cmap = cmap or ctx.tokens.get("streamfield_cmap") or "viridis"
    ax.streamplot(x, y, u, v, color=speed, cmap=cmap, norm=norm,
                  density=float(density), linewidth=0.8, arrowsize=0.8,
                  zorder=2)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = ax.figure.colorbar(sm, ax=ax,
                            label=colorbar_label or ctx.L("density"), shrink=.85)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    ax.set_xlabel(xlabel or "x")
    ax.set_ylabel(ylabel or "y")
    clean(ax, grid=None)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def schematic_generic(ax, entities, relations, ctx: Context, *,
                      title: str | None = None, box_w: float = 1.35,
                      box_h: float = 0.58):
    """Box-and-arrow schematic from entities and relations.

    ``entities`` maps a label to ``(x, y)`` (or a mapping with ``x``/``y``);
    ``relations`` is a list of ``(source, target[, label])``.  Coordinates are
    data coordinates, so the caller controls the reading order.
    """
    if not isinstance(entities, Mapping) or not entities:
        raise ValueError("schematic_generic needs a non-empty entities mapping")
    pos: dict[str, tuple[float, float]] = {}
    for name, value in entities.items():
        if isinstance(value, Mapping):
            pos[str(name)] = (float(value["x"]), float(value["y"]))
        elif isinstance(value, (tuple, list)) and len(value) >= 2:
            pos[str(name)] = (float(value[0]), float(value[1]))
        else:
            raise ValueError(f"entity {name!r} needs (x, y) or a mapping with x/y")
    cols = _series(ctx)
    line = _semantic(ctx, "line")
    for i, (name, (x, y)) in enumerate(pos.items()):
        color = cols[i % len(cols)]
        ax.add_patch(FancyBboxPatch(
            (x - box_w / 2, y - box_h / 2), box_w, box_h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=color + "22", edgecolor=color, lw=1.0, zorder=2))
        ax.text(x, y, name, ha="center", va="center",
                fontsize=mpl.rcParams["axes.labelsize"] * 0.95, zorder=3)
    for rel in relations:
        if len(rel) < 2:
            continue
        a, b = str(rel[0]), str(rel[1])
        if a not in pos or b not in pos:
            raise ValueError(f"relation references unknown entity: {a!r} -> {b!r}")
        label = str(rel[2]) if len(rel) > 2 and rel[2] is not None else ""
        (x0, y0), (x1, y1) = pos[a], pos[b]
        ax.add_patch(FancyArrowPatch(
            (x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8,
            color=line, lw=0.9, shrinkA=18, shrinkB=18,
            connectionstyle="arc3,rad=0.0", zorder=1))
        if label:
            ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, label,
                    ha="center", va="bottom",
                    fontsize=mpl.rcParams["legend.fontsize"] * 0.95,
                    color=_semantic(ctx, "muted"),
                    bbox={"facecolor": "white", "edgecolor": "none",
                          "alpha": 0.92, "pad": 0.4}, zorder=4)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - box_w, max(xs) + box_w)
    ax.set_ylim(min(ys) - box_h, max(ys) + box_h)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def _geom_hull(points) -> list[tuple[float, float]]:
    """Convex hull (monotone chain); returns [] for fewer than three points."""
    pts = sorted({(float(x), float(y)) for x, y in points})
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return ((a[0] - o[0]) * (b[1] - o[1])
                - (a[1] - o[1]) * (b[0] - o[0]))

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _geom_color(ctx: Context, value, fallback: str) -> str:
    """Resolve a palette name, a semantic token, or a literal hex colour."""
    if value is None or value == "":
        return fallback
    key = str(value).strip().lower()
    series = _series(ctx)
    named = {
        "blue": series[0], "teal": series[1 % len(series)],
        "violet": series[2 % len(series)], "orange": series[3 % len(series)],
        "green": series[4 % len(series)], "slate": series[5 % len(series)],
        "red": series[7 % len(series)],
    }
    if key in named:
        return named[key]
    if key in {"ink", "line", "grid", "box", "warn", "positive",
               "highlight", "muted", "paper"}:
        return _semantic(ctx, key)
    return str(value)


def geom_panel(ax, spec: Mapping, ctx: Context, *, title: str | None = None):
    """Draw a declarative 2-D geometry diagram.

    ``spec`` carries shapes in data coordinates; this is the shared engine for
    coverage/intersection/sector/route templates and for synthesized geometry
    schematics.  Regions accept ``circle``, ``polygon``, ``hull``, ``sector``,
    and ``annulus``.  Lines, rays, arrows, points, dimensions, angle arcs and
    text boxes are separate lists so callers can describe a construction
    without writing matplotlib.
    """
    if not isinstance(spec, Mapping):
        raise ValueError("geom_panel needs a mapping spec")
    ink = _semantic(ctx, "ink")
    muted = _semantic(ctx, "muted")
    accent = _series(ctx)[0]
    grid = spec.get("grid")

    # regions -----------------------------------------------------------------
    for region in drawing_items(ax, spec.get("regions") or []):
        if not isinstance(region, Mapping):
            continue
        kind = str(region.get("kind") or "polygon").lower()
        edge = _geom_color(ctx, region.get("edge"), accent)
        face = _geom_color(ctx, region.get("face"), "#DBEAFE")
        # Fill and edge carry different information: a translucent operand still
        # needs a readable boundary, so alpha applies to the fill only.
        fill_alpha = float(region.get("alpha", 0.38))
        edge_alpha = float(region.get("edge_alpha", fill_alpha))
        face_color = ("none" if str(face).strip().lower() == "none"
                      else mcolors.to_rgba(face, fill_alpha))
        common = {
            "facecolor": face_color,
            "edgecolor": mcolors.to_rgba(edge, edge_alpha),
            "lw": float(region.get("lw", 1.0)),
            "ls": region.get("ls", "-"),
            "hatch": region.get("hatch"),
            "zorder": float(region.get("zorder", 1)),
        }
        legend_label = region.get("legend_label")
        if not legend_label and not spec.get("legend_explicit"):
            legend_label = region.get("label")
        face_is_none = str(region.get("face") or "").strip().lower() in {"", "none"}
        if legend_label and not face_is_none:
            common["label"] = str(legend_label)
        patch = None
        if kind == "circle":
            center = region.get("center") or (0.0, 0.0)
            patch = patches.Circle((float(center[0]), float(center[1])),
                                   float(region["r"]), **common)
        elif kind in {"polygon", "band"}:
            rings = [np.asarray(region.get("xy") or [], float)]
            rings += [np.asarray(hole, float)
                      for hole in region.get("holes") or []]
            rings = [ring for ring in rings if len(ring) >= 3]
            if len(rings) > 1:
                verts = []
                codes = []
                for ring in rings:
                    verts.extend(ring.tolist())
                    verts.append(ring[0].tolist())
                    codes.extend([MplPath.MOVETO]
                                 + [MplPath.LINETO] * (len(ring) - 1)
                                 + [MplPath.CLOSEPOLY])
                patch = PathPatch(MplPath(np.asarray(verts, float), codes),
                                  **common)
            elif rings:
                patch = patches.Polygon(rings[0], closed=True, **common)
        elif kind == "hull":
            hull = _geom_hull(region.get("points") or region.get("xy") or [])
            if len(hull) >= 3:
                patch = patches.Polygon(np.asarray(hull, float), closed=True,
                                        **common)
        elif kind in {"sector", "annulus"}:
            center = region.get("center") or (0.0, 0.0)
            outer = float(region.get("r_outer", region.get("r", 1.0)))
            inner = float(region.get("r_inner", 0.0)) if kind == "annulus" else 0.0
            theta1 = float(region.get("theta1", 0.0))
            theta2 = float(region.get("theta2", 360.0))
            if theta2 < theta1:
                theta1, theta2 = theta2, theta1
            patch = patches.Wedge((float(center[0]), float(center[1])),
                                  outer, theta1, theta2, width=outer - inner,
                                  **common)
        if patch is None:
            continue
        ax.add_patch(patch)
        if legend_label and face_is_none:
            # Outline-only objects are circles/polygons; a rectangular patch
            # swatch would misstate their shape, so use a line sample.
            ax.plot([], [], color=patch.get_edgecolor(),
                    ls=region.get("ls", "-"),
                    lw=float(region.get("lw", 1.0)),
                    label=str(legend_label))
        if region.get("label"):
            pos = region.get("label_pos")
            if pos is None:
                pos = region.get("center") or (0.0, 0.0)
            anchor = region.get("label_anchor")
            if region.get("label_leader") and anchor:
                ax.plot([float(anchor[0]), float(pos[0])],
                        [float(anchor[1]), float(pos[1])],
                        color=region.get("label_color", ink),
                        lw=0.6, alpha=0.75,
                        zorder=float(region.get("zorder", 1)) + 4)
            ax.text(float(pos[0]), float(pos[1]), str(region["label"]),
                    ha=region.get("label_ha", "center"),
                    va=region.get("label_va", "center"),
                    fontsize=float(region.get("label_size",
                                              mpl.rcParams["font.size"] * 0.92)),
                    color=region.get("label_color", ink),
                    zorder=float(region.get("zorder", 1)) + 5,
                    bbox=({"facecolor": "white", "edgecolor": "none",
                           "alpha": 0.55, "pad": 0.8}
                          if region.get("label_bbox", True) else None))

    # straight lines ----------------------------------------------------------
    for line in drawing_items(ax, spec.get("lines") or []):
        if not isinstance(line, Mapping):
            continue
        xs = np.asarray(line.get("x") or [], float)
        ys = np.asarray(line.get("y") or [], float)
        if xs.size < 2 or xs.size != ys.size:
            continue
        color = _geom_color(ctx, line.get("color"), ink)
        lw = float(line.get("lw", 1.3))
        ls = line.get("ls", "-")
        label = line.get("legend_label") or line.get("label")
        ax.plot(xs, ys, color=color, lw=lw, ls=ls,
                alpha=float(line.get("alpha", 1.0)),
                marker=line.get("marker"), ms=float(line.get("ms", 4.0)),
                label=str(label) if label else None,
                zorder=float(line.get("zorder", 3)))
        if line.get("arrow") and xs.size >= 2:
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
                        arrowprops={"arrowstyle": "-|>", "color": color,
                                    "lw": lw, "mutation_scale": 9},
                        zorder=float(line.get("zorder", 3)) + 1)

    # arrows ------------------------------------------------------------------
    for arrow in drawing_items(ax, spec.get("arrows") or []):
        if not isinstance(arrow, Mapping):
            continue
        start = arrow.get("start") or arrow.get("p0")
        end = arrow.get("end") or arrow.get("p1")
        if not start or not end:
            continue
        color = _geom_color(ctx, arrow.get("color"), accent)
        ax.annotate("", xy=(float(end[0]), float(end[1])),
                    xytext=(float(start[0]), float(start[1])),
                    arrowprops={"arrowstyle": arrow.get("style", "-|>"),
                                "color": color,
                                "lw": float(arrow.get("lw", 1.1)),
                                "mutation_scale": float(arrow.get("scale", 9))},
                    zorder=float(arrow.get("zorder", 4)))
        if arrow.get("label"):
            tx = float(arrow.get("text_x", (float(start[0]) + float(end[0])) / 2))
            ty = float(arrow.get("text_y", (float(start[1]) + float(end[1])) / 2))
            ax.text(tx, ty, str(arrow["label"]),
                    ha=arrow.get("ha", "center"), va=arrow.get("va", "bottom"),
                    fontsize=float(arrow.get("fontsize",
                                              mpl.rcParams["font.size"] * 0.9)),
                    color=color, zorder=float(arrow.get("zorder", 4)) + 1)

    # rays --------------------------------------------------------------------
    for ray in drawing_items(ax, spec.get("rays") or []):
        if not isinstance(ray, Mapping):
            continue
        origin = ray.get("origin") or (0.0, 0.0)
        angle = np.deg2rad(float(ray.get("angle", 0.0)))
        length = float(ray.get("length", 1.0))
        x1 = float(origin[0]) + length * np.cos(angle)
        y1 = float(origin[1]) + length * np.sin(angle)
        color = _geom_color(ctx, ray.get("color"), accent)
        ax.plot([float(origin[0]), x1], [float(origin[1]), y1],
                color=color, lw=float(ray.get("lw", 1.1)),
                ls=ray.get("ls", "-"), zorder=float(ray.get("zorder", 3)))
        if ray.get("arrow"):
            ax.annotate("", xy=(x1, y1),
                        xytext=(float(origin[0]), float(origin[1])),
                        arrowprops={"arrowstyle": "-|>", "color": color,
                                    "lw": float(ray.get("lw", 1.1)),
                                    "mutation_scale": 8})
        if ray.get("label"):
            at = float(ray.get("label_at", 0.62))
            lx = float(origin[0]) + at * (x1 - float(origin[0]))
            ly = float(origin[1]) + at * (y1 - float(origin[1]))
            ax.text(lx, ly, str(ray["label"]),
                    ha=ray.get("ha", "center"), va=ray.get("va", "bottom"),
                    fontsize=float(ray.get("fontsize",
                                              mpl.rcParams["font.size"] * 0.9)),
                    color=color, zorder=float(ray.get("zorder", 3)) + 1)

    # circular arcs -----------------------------------------------------------
    for arc in drawing_items(ax, spec.get("arcs") or []):
        if not isinstance(arc, Mapping):
            continue
        center = arc.get("center") or (0.0, 0.0)
        radius = float(arc.get("r", 1.0))
        color = _geom_color(ctx, arc.get("color"), muted)
        ax.add_patch(patches.Arc(
            (float(center[0]), float(center[1])), 2 * radius, 2 * radius,
            theta1=float(arc.get("theta1", 0.0)),
            theta2=float(arc.get("theta2", 360.0)),
            color=color, lw=float(arc.get("lw", 1.0)),
            ls=arc.get("ls", "-"),
            zorder=float(arc.get("zorder", 3))))
        if arc.get("legend_label"):
            ax.plot([], [], color=color, ls=arc.get("ls", "-"),
                    lw=float(arc.get("lw", 1.0)),
                    label=str(arc["legend_label"]))

    # points ------------------------------------------------------------------
    for point in drawing_items(ax, spec.get("points") or []):
        if not isinstance(point, Mapping):
            continue
        x = float(point["x"])
        y = float(point["y"])
        color = _geom_color(ctx, point.get("color"), ink)
        size = float(point.get("size", 22.0))
        marker = point.get("marker", "o")
        unfilled = marker in {"x", "+", "1", "2", "3", "4"}
        point_label = point.get("legend_label")
        if not point_label and not spec.get("legend_explicit"):
            point_label = point.get("label")
        scatter_kw = {
            "s": size, "marker": marker, "color": color,
            "zorder": float(point.get("zorder", 6)),
            "label": str(point_label) if point_label else None,
        }
        if point.get("hollow"):
            scatter_kw.update(facecolor="none", edgecolor=color,
                              linewidths=float(point.get("edge_width", 1.0)))
        elif not unfilled:
            scatter_kw.update(edgecolor=point.get("edge", "white"),
                              linewidth=float(point.get("edge_width", 0.6)))
        ax.scatter([x], [y], **scatter_kw)
        text_value = (point["text"] if "text" in point
                      else point.get("label"))
        if text_value:
            ax.text(x + float(point.get("dx", 0.0)),
                    y + float(point.get("dy", 0.0)),
                    str(text_value),
                    ha=point.get("ha", "left"), va=point.get("va", "center"),
                    fontsize=float(point.get("fontsize",
                                              mpl.rcParams["font.size"] * 0.9)),
                    color=point.get("text_color", color),
                    zorder=float(point.get("zorder", 6)) + 1)

    # angle arcs --------------------------------------------------------------
    for angle in drawing_items(ax, spec.get("angles") or []):
        if not isinstance(angle, Mapping):
            continue
        center = angle.get("center") or (0.0, 0.0)
        radius = float(angle.get("r", 1.0))
        a0 = float(angle.get("a0", 0.0))
        a1 = float(angle.get("a1", 90.0))
        if a1 < a0:
            a0, a1 = a1, a0
        color = _geom_color(ctx, angle.get("color"), muted)
        ax.add_patch(patches.Arc((float(center[0]), float(center[1])),
                                 2 * radius, 2 * radius, theta1=a0, theta2=a1,
                                 color=color, lw=float(angle.get("lw", 1.0)),
                                 zorder=float(angle.get("zorder", 4))))
        if angle.get("text"):
            mid = np.deg2rad((a0 + a1) / 2.0)
            ax.text(float(center[0]) + 1.22 * radius * np.cos(mid),
                    float(center[1]) + 1.22 * radius * np.sin(mid),
                    str(angle["text"]), ha="center", va="center",
                    fontsize=float(angle.get("fontsize",
                                              mpl.rcParams["font.size"] * 0.85)),
                    color=color, zorder=float(angle.get("zorder", 4)) + 1)

    # dimensions --------------------------------------------------------------
    for dim in drawing_items(ax, spec.get("dims") or []):
        if not isinstance(dim, Mapping):
            continue
        p0 = dim.get("p0") or dim.get("start")
        p1 = dim.get("p1") or dim.get("end")
        if not p0 or not p1:
            continue
        color = _geom_color(ctx, dim.get("color"), muted)
        shrink = float(dim.get("shrink", 2.0))
        ax.add_patch(FancyArrowPatch(
            (float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1])),
            arrowstyle="<->", mutation_scale=float(dim.get("scale", 8)),
            color=color, lw=float(dim.get("lw", 0.9)),
            shrinkA=shrink, shrinkB=shrink,
            zorder=float(dim.get("zorder", 4))))
        if dim.get("text"):
            dim_bbox = {"facecolor": "white", "edgecolor": "none",
                        "alpha": 0.78, "pad": 0.5}
            if dim.get("text_x") is not None and dim.get("text_y") is not None:
                tx, ty = float(dim["text_x"]), float(dim["text_y"])
                ax.text(tx, ty, str(dim["text"]),
                        ha=dim.get("ha", "center"), va=dim.get("va", "center"),
                        fontsize=float(dim.get("fontsize",
                                                  mpl.rcParams["font.size"] * 0.85)),
                        color=color, zorder=float(dim.get("zorder", 4)) + 1,
                        bbox=dim_bbox)
                dx, dy = float(p1[0]) - float(p0[0]), float(p1[1]) - float(p0[1])
                length_sq = dx * dx + dy * dy
                if length_sq > 1e-12:
                    t = max(0.0, min(1.0, (
                        (tx - float(p0[0])) * dx + (ty - float(p0[1])) * dy
                    ) / length_sq))
                    cx = float(p0[0]) + t * dx
                    cy = float(p0[1]) + t * dy
                    span = max(abs(float(v)) for v in (p0[0], p1[0],
                                                       p0[1], p1[1])) or 1.0
                    if math.hypot(tx - cx, ty - cy) > 0.03 * span:
                        ax.plot([cx, tx], [cy, ty], color=color, lw=0.5,
                                ls=":", alpha=0.8,
                                zorder=float(dim.get("zorder", 4)))
            else:
                ax.annotate(str(dim["text"]),
                            xy=((float(p0[0]) + float(p1[0])) / 2,
                                (float(p0[1]) + float(p1[1])) / 2),
                            xytext=(0, float(dim.get("offset", 7))),
                            textcoords="offset points",
                            ha=dim.get("ha", "center"),
                            va=dim.get("va", "bottom"),
                            fontsize=float(dim.get("fontsize",
                                                      mpl.rcParams["font.size"] * 0.85)),
                            color=color, zorder=float(dim.get("zorder", 4)) + 1,
                            bbox=dim_bbox)

    # text boxes --------------------------------------------------------------
    for text in drawing_items(ax, spec.get("texts") or []):
        if not isinstance(text, Mapping):
            continue
        # Axes-fraction notes live outside the data rectangle; everything
        # else keeps the historical data-coordinate path untouched.
        extra = {}
        if str(text.get("coords") or "data").lower() == "axes":
            extra = {"transform": ax.transAxes,
                     "clip_on": bool(text.get("clip_on", False))}
        ax.text(float(text["x"]), float(text["y"]), str(text.get("text", "")),
                ha=text.get("ha", "center"), va=text.get("va", "center"),
                fontsize=float(text.get("fontsize",
                                          mpl.rcParams["font.size"] * 0.9)),
                color=_geom_color(ctx, text.get("color"), ink),
                rotation=float(text.get("rotation", 0.0)),
                zorder=float(text.get("zorder", 7)),
                bbox=({"boxstyle": "round,pad=0.30",
                       "facecolor": "white", "edgecolor": _semantic(ctx, "box"),
                       "alpha": 0.92}
                      if text.get("bbox") else None),
                **extra)

    # frame + legend ----------------------------------------------------------
    if spec.get("xlim") is not None:
        ax.set_xlim(*[float(v) for v in spec["xlim"]])
    if spec.get("ylim") is not None:
        ax.set_ylim(*[float(v) for v in spec["ylim"]])
    if spec.get("equal", True):
        ax.set_aspect("equal", adjustable="box")
    if spec.get("ticks", True):
        ax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"])
    else:
        ax.set_xticks([])
        ax.set_yticks([])
    if spec.get("xticks") is not None:
        ax.set_xticks([float(value) for value in spec["xticks"]])
    if spec.get("yticks") is not None:
        ax.set_yticks([float(value) for value in spec["yticks"]])
    if not spec.get("axis", True):
        for spine in ax.spines.values():
            spine.set_visible(False)
    if spec.get("axis", True):
        if grid:
            clean(ax, grid="both" if str(grid) in {"xy", "both"} else str(grid),
                  color=_semantic(ctx, "grid"), linewidth=0.6)
        # A boxed plot is a deliberate reference style; only drop the far spines
        # when the caller did not ask for a frame.  The shared style context
        # hides them at axes creation, so a frame must re-show them explicitly.
        if spec.get("frame"):
            for side in ("top", "right"):
                ax.spines[side].set_visible(True)
        else:
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
        if spec.get("xlabel"):
            ax.set_xlabel(str(spec["xlabel"]))
        if spec.get("ylabel"):
            ax.set_ylabel(str(spec["ylabel"]))
    else:
        ax.axis("off")
    handles, labels = ax.get_legend_handles_labels()
    if handles and spec.get("legend", True):
        bbox = spec.get("legend_bbox")
        if bbox:
            # legend_bbox anchors the legend in axes fraction; loc decides
            # which legend corner sits at the anchor (outside legends need
            # e.g. "upper left" at [1.02, 1.0]).  The old default is kept.
            ax.legend(handles, labels,
                      loc=spec.get("legend_loc") or "upper center",
                      bbox_to_anchor=(float(bbox[0]), float(bbox[1])),
                      ncol=int(spec.get("legend_ncol", 1)), frameon=False,
                      fontsize=mpl.rcParams["legend.fontsize"],
                      handlelength=float(spec.get("legend_handlelength", 1.8)), columnspacing=1.2)
        else:
            ax.legend(handles, labels, loc=spec.get("legend_loc", "best"),
                      ncol=int(spec.get("legend_ncol", 1)), frameon=False,
                      fontsize=mpl.rcParams["legend.fontsize"],
                      handlelength=float(spec.get("legend_handlelength", 1.8)), columnspacing=1.2)
    if (spec.get("scale_bar") and spec.get("xlim") is not None
            and spec.get("ylim") is not None):
        xlim = sorted(float(value) for value in spec["xlim"])
        ylim = sorted(float(value) for value in spec["ylim"])
        xspan, yspan = xlim[1] - xlim[0], ylim[1] - ylim[0]
        target = max(xspan, yspan) / 5.0
        if target > 0.0:
            base = 10.0 ** math.floor(math.log10(target))
            length = base
            for factor in (5.0, 2.0, 1.0):
                if factor * base <= target:
                    length = factor * base
                    break
            unit = str(spec.get("_unit") or "").strip()
            x0 = xlim[0] + 0.04 * xspan
            y0 = ylim[0] + 0.05 * yspan
            ax.plot([x0, x0 + length], [y0, y0], color=ink, lw=1.1,
                    ls="-", solid_capstyle="butt", zorder=8, clip_on=False)
            tick = 0.012 * yspan
            ax.plot([x0, x0], [y0 - tick, y0 + tick], color=ink, lw=1.0,
                    ls="-", solid_capstyle="butt", zorder=8, clip_on=False)
            ax.plot([x0 + length, x0 + length], [y0 - tick, y0 + tick],
                    color=ink, lw=1.0, ls="-", solid_capstyle="butt",
                    zorder=8, clip_on=False)
            ax.text(x0 + length / 2.0, y0 + 0.018 * yspan,
                    f"{length:g} {unit}".strip(), ha="center", va="bottom",
                    fontsize=7.4, color=ink, zorder=8)
    ax.margins(0.03)
    title_text = title or spec.get("title")
    if title_text:
        title_size = spec.get("title_size")
        if title_size is None:
            title_size = mpl.rcParams["axes.labelsize"]
        if not isinstance(title_size, (int, float)):
            title_size = 9.0
        ax.set_title(str(title_text), loc="left", fontweight="bold",
                     fontsize=float(title_size),
                     pad=18 if spec.get("subtitle") else 4)
    if spec.get("subtitle"):
        subtitle_size = spec.get("subtitle_size") or 7.8
        ax.text(0.0, 1.0, str(spec["subtitle"]), transform=ax.transAxes,
                ha="left", va="bottom", fontsize=float(subtitle_size),
                color=ink)
    if spec.get("_outside"):
        # Outside legends/notes are clipped at the declared canvas; catch the
        # overflow here instead of letting savefig silently cut it.  The
        # panel assembler also checks that they do not enter a neighbour.
        ax._fma_outside = True
        fig = ax.figure
        fig.canvas.draw()
        tight = fig.get_tightbbox(fig.canvas.get_renderer())
        limit = fig.bbox_inches
        if tight is not None and limit is not None:
            tolerance = 0.5 / 25.4
            overflow = max(limit.x0 - tight.x0, tight.x1 - limit.x1,
                           limit.y0 - tight.y0, tight.y1 - limit.y1)
            if overflow > tolerance:
                raise ValueError(
                    f"框外图例/注记超出画布 {overflow * 25.4:.1f} mm；"
                    "请在 panel rect 右侧/下方留出空间或缩小图例")
    return ax


def axonometric_panel(ax, spec: Mapping, ctx: Context, *, title: str | None = None):
    """Draw a 3-D sketch with a fixed oblique projection.

    ``spec`` uses the same vocabulary as :func:`geom_panel`, but points carry
    ``x/y/z`` triples.  The projection is ``X = x + kx*z``, ``Y = y + ky*z``;
    this keeps the atlas line-art look instead of a 3-D perspective camera.
    """
    if not isinstance(spec, Mapping):
        raise ValueError("axonometric_panel needs a mapping spec")
    kx, ky = (float(v) for v in (spec.get("projection") or (0.5, 0.28)))
    ink = _semantic(ctx, "ink")
    accent = _series(ctx)[0]

    def prj(point):
        x, y, z = (float(v) for v in point)
        return x + kx * z, y + ky * z

    for polygon in spec.get("polygons") or []:
        pts = [prj(p) for p in polygon.get("points") or []]
        if len(pts) < 3:
            continue
        face = _geom_color(ctx, polygon.get("face"), "#DBEAFE")
        edge = _geom_color(ctx, polygon.get("edge"), accent)
        patch = patches.Polygon(np.asarray(pts, float), closed=True,
                                facecolor=face,
                                edgecolor=edge,
                                alpha=float(polygon.get("alpha", 0.30)),
                                lw=float(polygon.get("lw", 1.0)),
                                ls=polygon.get("ls", "-"),
                                hatch=polygon.get("hatch"),
                                zorder=float(polygon.get("zorder", 1)))
        if polygon.get("label"):
            patch.set_label(str(polygon["label"]))
        ax.add_patch(patch)
        if polygon.get("text"):
            cx = float(np.mean([p[0] for p in pts]))
            cy = float(np.mean([p[1] for p in pts]))
            ax.text(cx, cy, str(polygon["text"]), ha="center", va="center",
                    fontsize=mpl.rcParams["font.size"] * 0.9, color=ink,
                    zorder=4)

    for line in spec.get("lines") or []:
        pts = [prj(p) for p in line.get("points") or []]
        if len(pts) < 2:
            continue
        color = _geom_color(ctx, line.get("color"), ink)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        ax.plot(xs, ys, color=color, lw=float(line.get("lw", 1.2)),
                ls=line.get("ls", "-"), marker=line.get("marker"),
                ms=float(line.get("ms", 4.0)),
                label=str(line["label"]) if line.get("label") else None,
                zorder=float(line.get("zorder", 3)))
        if line.get("arrow"):
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
                        arrowprops={"arrowstyle": "-|>", "color": color,
                                    "lw": float(line.get("lw", 1.2)),
                                    "mutation_scale": 9},
                        zorder=float(line.get("zorder", 3)) + 1)

    for arrow in spec.get("arrows") or []:
        start = arrow.get("start")
        end = arrow.get("end")
        if not start or not end:
            continue
        x0, y0 = prj(start)
        x1, y1 = prj(end)
        color = _geom_color(ctx, arrow.get("color"), accent)
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops={"arrowstyle": arrow.get("style", "-|>"),
                                "color": color,
                                "lw": float(arrow.get("lw", 1.1)),
                                "mutation_scale": 9},
                    zorder=float(arrow.get("zorder", 4)))
        if arrow.get("label"):
            ax.text((x0 + x1) / 2, (y0 + y1) / 2, str(arrow["label"]),
                    ha="center", va="bottom",
                    fontsize=mpl.rcParams["font.size"] * 0.88,
                    color=color, zorder=5)

    for point in spec.get("points") or []:
        x, y = prj((point["x"], point["y"], point["z"]))
        color = _geom_color(ctx, point.get("color"), ink)
        marker = point.get("marker", "o")
        kw = {"s": float(point.get("size", 24)), "marker": marker,
              "color": color, "zorder": float(point.get("zorder", 6)),
              "label": (str(point["label"]) if point.get("label") else None)}
        if marker not in {"x", "+"}:
            kw.update(edgecolor="white", linewidth=0.6)
        ax.scatter([x], [y], **kw)
        text = point.get("text") if "text" in point else point.get("label")
        if text:
            ax.text(x + float(point.get("dx", 0.0)),
                    y + float(point.get("dy", 0.0)), str(text),
                    ha=point.get("ha", "left"), va=point.get("va", "center"),
                    fontsize=mpl.rcParams["font.size"] * 0.88,
                    color=point.get("text_color", color), zorder=7)

    for text in spec.get("texts") or []:
        # Axonometric texts need x/y/z triples; the 2-D axes-fraction
        # convention from geom_panel does not apply here.
        if str(text.get("coords") or "data").lower() != "data":
            raise ValueError("axonometric text cannot use coords='axes'")
        x, y = prj((text["x"], text["y"], text["z"]))
        ax.text(x, y, str(text.get("text", "")),
                ha=text.get("ha", "center"), va=text.get("va", "center"),
                fontsize=float(text.get("fontsize",
                                          mpl.rcParams["font.size"] * 0.88)),
                color=_geom_color(ctx, text.get("color"), ink),
                zorder=float(text.get("zorder", 7)),
                bbox=({"boxstyle": "round,pad=0.28", "facecolor": "white",
                       "edgecolor": _semantic(ctx, "box"), "alpha": 0.92}
                      if text.get("bbox") else None))

    if spec.get("xlim") is not None:
        ax.set_xlim(*[float(v) for v in spec["xlim"]])
    if spec.get("ylim") is not None:
        ax.set_ylim(*[float(v) for v in spec["ylim"]])
    if spec.get("equal", True):
        ax.set_aspect("equal", adjustable="box")
    if spec.get("axis", False):
        if spec.get("grid"):
            clean(ax, grid="both")
        if spec.get("xlabel"):
            ax.set_xlabel(str(spec["xlabel"]))
        if spec.get("ylabel"):
            ax.set_ylabel(str(spec["ylabel"]))
    else:
        ax.axis("off")
    handles, labels = ax.get_legend_handles_labels()
    if handles and spec.get("legend", True):
        ax.legend(handles, labels, loc=spec.get("legend_loc", "upper right"),
                  frameon=False, fontsize=mpl.rcParams["legend.fontsize"],
                  handlelength=1.4)
    ax.margins(0.04)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def ecdf(ax, groups: Mapping[str, Sequence[float]], ctx: Context, *,
         xlabel: str | None = None, ylabel: str | None = None,
         title: str | None = None, logx: bool = False):
    """Empirical CDF per group; directly answers "what fraction is below x"."""
    cols = _series(ctx)
    for i, (name, values) in enumerate(groups.items()):
        vals = np.sort(np.asarray(values, float).ravel())
        vals = vals[np.isfinite(vals)]
        if len(vals) == 0:
            continue
        y = np.arange(1, len(vals) + 1, dtype=float) / len(vals)
        ax.step(vals, y, where="post", color=cols[i % len(cols)],
                lw=1.25, label=str(name), zorder=2)
    if logx:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel or ctx.L("value"))
    ax.set_ylabel(ylabel or ctx.L("probability"))
    ax.set_ylim(0, 1.02)
    if len(groups) > 1:
        ax.legend(loc="lower right", fontsize=mpl.rcParams["legend.fontsize"])
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def ridgeline(ax, groups: Mapping[str, Sequence[float]], order: Sequence[str],
              ctx: Context, *, xlabel: str | None = None, title: str | None = None,
              overlap: float = 1.6, fill: bool = True, logx: bool = False):
    """Ordered KDE ridgelines; use when the distribution *shape* is the story."""
    names = [str(n) for n in order] if order else list(groups)
    vals = []
    for name in names:
        if name not in groups:
            raise ValueError(f"ridgeline order references unknown group: {name!r}")
        v = np.asarray(groups[name], float).ravel()
        vals.append(v[np.isfinite(v)])
    if any(len(v) < 2 for v in vals):
        raise ValueError("ridgeline needs at least two observations per group")
    lo = min(float(v.min()) for v in vals)
    hi = max(float(v.max()) for v in vals)
    if logx:
        vals = [v[v > 0] for v in vals]
        if any(len(v) < 2 for v in vals):
            raise ValueError("ridgeline logx needs at least two positive observations per group")
        lo = max(lo, min(float(v.min()) for v in vals))
        hi = max(float(v.max()) for v in vals)
    grid = np.linspace(lo, hi, 240)
    cols = _series(ctx)
    for i, (name, v) in enumerate(zip(names, vals)):
        try:
            from scipy.stats import gaussian_kde
            dens = np.asarray(gaussian_kde(v)(grid), float)
        except Exception:
            hist, edges = np.histogram(v, bins=28, density=True)
            centers = 0.5 * (edges[:-1] + edges[1:])
            dens = np.interp(grid, centers, hist, left=0, right=0)
        dens = dens / max(float(np.nanmax(dens)), 1e-12)
        y0 = i * float(overlap)
        color = cols[i % len(cols)]
        # The y axis is inverted (first group at the top); drawing the density
        # towards smaller y keeps the ridge above its baseline on screen.
        if fill:
            ax.fill_between(grid, y0 - dens, y0, color=color, alpha=0.55,
                            lw=0.7, edgecolor="white", zorder=2 + i)
        ax.plot(grid, y0 - dens, color=color, lw=0.9, zorder=2 + i)
    ax.set_yticks(np.arange(len(names)) * float(overlap), names)
    ax.set_ylim(len(names) * float(overlap), -0.4)
    if logx:
        ax.set_xscale("log")
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("value"))
    clean(ax, grid="x")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def dotplot_matrix(ax, rows: Sequence[str], columns: Sequence[str], size, color,
                   ctx: Context, *, size_label: str | None = None,
                   color_label: str | None = None, title: str | None = None,
                   size_scale: float = 420.0, cmap: str | None = None):
    """Row × column dot matrix: area = size, hue = colour.

    It is the right encoding when both magnitude and intensity matter; a plain
    heatmap would throw away the second dimension.
    """
    rows = [str(r) for r in rows]
    columns = [str(c) for c in columns]
    size = np.asarray(size, float)
    color = np.asarray(color, float)
    if size.shape == (len(columns), len(rows)) and size.shape != (len(rows), len(columns)):
        size, color = size.T, color.T
    if size.shape != (len(rows), len(columns)) or color.shape != size.shape:
        raise ValueError("dotplot_matrix needs size/color shaped (rows, columns)")
    finite = size[np.isfinite(size)]
    lo, hi = (float(finite.min()), float(finite.max())) if finite.size else (0.0, 1.0)
    span = max(hi - lo, 1e-12)
    areas = float(size_scale) * (0.12 + 0.88 * (np.nan_to_num(size, nan=lo) - lo) / span)
    xx, yy = np.meshgrid(np.arange(len(columns)), np.arange(len(rows)))
    sc = ax.scatter(xx.ravel(), yy.ravel(), s=areas.ravel(), c=color.ravel(),
                    cmap=cmap or "viridis", edgecolor="white", linewidth=0.4,
                    zorder=3)
    cb = ax.figure.colorbar(sc, ax=ax, label=color_label or ctx.L("value"),
                            shrink=.85)
    cb.ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5))
    ax.set_xticks(np.arange(len(columns)), columns, rotation=45, ha="right")
    ax.set_yticks(np.arange(len(rows)), rows)
    ax.invert_yaxis()
    ax.set_xlabel(size_label or "")
    clean(ax, grid=None)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def volcano_plot(ax, features: Sequence[str], effect_size, adjusted_p,
                 ctx: Context, *, p_threshold: float = 0.05,
                 effect_threshold: float = 1.0, title: str | None = None,
                 label_top: int = 8, xlabel: str | None = None,
                 ylabel: str | None = None):
    """Effect size vs -log10(adjusted p), with up/down/not-significant colours."""
    eff = np.asarray(effect_size, float).ravel()
    p = np.asarray(adjusted_p, float).ravel()
    features = [str(f) for f in features]
    if not (len(eff) == len(p) == len(features)):
        raise ValueError("features, effect_size and adjusted_p must have equal length")
    y = -np.log10(np.clip(p, 1e-300, 1.0))
    up = (eff >= float(effect_threshold)) & (p <= float(p_threshold))
    down = (eff <= -float(effect_threshold)) & (p <= float(p_threshold))
    ns = ~(up | down)
    cols = _series(ctx)
    ax.scatter(eff[ns], y[ns], s=14, color=_semantic(ctx, "muted"),
               alpha=0.55, linewidth=0, zorder=2)
    ax.scatter(eff[up], y[up], s=18, color=cols[0], alpha=0.85,
               linewidth=0, zorder=3)
    ax.scatter(eff[down], y[down], s=18, color=cols[3], alpha=0.85,
               linewidth=0, zorder=3)
    ax.axhline(-np.log10(float(p_threshold)), color=_semantic(ctx, "warn"),
               lw=0.8, ls="--", zorder=1)
    for sign in (-1, 1):
        ax.axvline(sign * float(effect_threshold), color=_semantic(ctx, "warn"),
                   lw=0.8, ls=":", zorder=1)
    if label_top > 0:
        order = np.argsort(y)[-int(label_top):]
        # Alternate the vertical offset and put the label on the side away from
        # the centre; volcano points cluster near x=0, so a fixed offset
        # reliably stacked two labels on top of each other.
        label_size = max(7.5, mpl.rcParams["xtick.labelsize"] * 0.90)
        for rank, i in enumerate(order):
            # Put the label on the inside: a point at the far left would push a
            # right-aligned label past the axes and over the y tick labels.
            dx = -4 if eff[i] >= 0 else 4
            dy = 4 if rank % 2 == 0 else -9
            ax.annotate(features[i], (eff[i], y[i]), xytext=(dx, dy),
                        textcoords="offset points", fontsize=label_size,
                        ha="right" if eff[i] >= 0 else "left",
                        color=_semantic(ctx, "ink"), zorder=5,
                        annotation_clip=False)
    ax.set_xlabel(xlabel or ctx.L("effect_size"))
    ax.set_ylabel(ylabel or ctx.L("neg_log10_p"))
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def histogram_distribution(ax, groups: Mapping[str, Sequence[float]], ctx: Context, *,
                           bins: int = 24, density: bool = True,
                           alpha: float = 0.50, xlabel: str | None = None,
                           ylabel: str | None = None, title: str | None = None,
                           logy: bool = False):
    """Overlaid histograms for 1–3 groups; use for shape (bimodal/skew)."""
    names = list(groups)
    if len(names) > 3:
        raise ValueError("histogram_distribution is for 1–3 groups; "
                         "use distribution_box for more")
    cols = _series(ctx)
    for i, name in enumerate(names):
        vals = np.asarray(groups[name], float).ravel()
        vals = vals[np.isfinite(vals)]
        if len(vals) < 2:
            raise ValueError(f"group {name!r} has fewer than two observations")
        ax.hist(vals, bins=int(bins), density=bool(density), alpha=float(alpha),
                color=cols[i % len(cols)], edgecolor="white", linewidth=0.5,
                label=str(name), histtype="stepfilled", zorder=2 + i)
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel or ctx.L("value"))
    ax.set_ylabel(ylabel or (ctx.L("density") if density else ctx.L("frequency")))
    if len(names) > 1:
        # Overlaid histograms can fill every corner when one bin spikes.
        # Keep the key outside the data area; the panel grid provides a row
        # gap or top margin for it.
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=min(len(names), 3), frameon=False,
                  fontsize=mpl.rcParams["legend.fontsize"],
                  handlelength=1.2, columnspacing=0.9, borderaxespad=0.2)
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def waterfall_contribution(ax, steps: Sequence[str], deltas, ctx: Context, *,
                           baseline: float = 0.0, ylabel: str | None = None,
                           title: str | None = None,
                           value_fmt: str = "{:+.2f}",
                           total_label: str | None = None,
                           show_total: bool = True):
    """Cumulative contribution waterfall from a baseline to a final total."""
    steps = [str(s) for s in steps]
    deltas = np.asarray(deltas, float).ravel()
    if len(steps) != len(deltas):
        raise ValueError("steps and deltas must have equal length")
    cols = _series(ctx)
    cum = float(baseline)
    bottoms, heights, colors = [], [], []
    for delta in deltas:
        bottoms.append(min(cum, cum + delta))
        heights.append(abs(delta))
        colors.append(cols[0] if delta >= 0 else cols[3])
        cum += delta
    x = np.arange(len(deltas))
    ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62,
           edgecolor="white", linewidth=0.6, zorder=2)
    for i in range(len(deltas) - 1):
        level = bottoms[i] + heights[i]
        ax.plot([i + 0.31, i + 1 - 0.31], [level, level],
                color=_semantic(ctx, "muted"), lw=0.7, ls=":", zorder=1)
    for i, (bottom, height, delta) in enumerate(zip(bottoms, heights, deltas)):
        ax.annotate(value_fmt.format(delta), xy=(i, bottom + height),
                    xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom",
                    fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.90),
                    color=_semantic(ctx, "ink"), zorder=4)
    ticks = list(steps)
    if show_total:
        total_bottom = min(0.0, cum)
        ax.bar([len(deltas)], [abs(cum)], bottom=[total_bottom],
               color=_semantic(ctx, "muted"), width=0.62,
               edgecolor="white", linewidth=0.6, zorder=2)
        ax.annotate(value_fmt.format(cum), xy=(len(deltas), cum),
                    xytext=(0, 3), textcoords="offset points",
                    ha="center", va="bottom",
                    fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.90),
                    color=_semantic(ctx, "ink"), zorder=4)
        ticks.append(total_label or ctx.L("total"))
    ax.set_xticks(np.arange(len(ticks)), ticks)
    ax.set_ylabel(ylabel or ctx.L("value"))
    ax.axhline(float(baseline), color=_semantic(ctx, "line"), lw=0.8, ls="--",
               zorder=1)
    clean(ax)
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


def sensitivity_tornado(ax, parameters: Sequence[str], low, high,
                        baseline: float, ctx: Context, *,
                        xlabel: str | None = None, title: str | None = None,
                        sort: bool = True, value_fmt: str = "{:+.2f}",
                        top_n: int | None = None):
    """Tornado: each parameter's low/high metric, sorted by swing around baseline."""
    parameters = [str(p) for p in parameters]
    low = np.asarray(low, float).ravel()
    high = np.asarray(high, float).ravel()
    if not (len(parameters) == len(low) == len(high)):
        raise ValueError("parameters, low and high must have equal length")
    lo, hi = np.minimum(low, high), np.maximum(low, high)
    if np.any(lo > baseline) or np.any(hi < baseline):
        raise ValueError("sensitivity_tornado baseline must lie within low/high")
    order = np.argsort(-(hi - lo)) if sort else np.arange(len(parameters))
    if top_n is not None and int(top_n) > 0:
        order = order[:int(top_n)]
    y = np.arange(len(order))
    cols = _series(ctx)
    warn = _semantic(ctx, "warn")
    ax.barh(y, baseline - lo[order], left=lo[order], color=warn, alpha=0.55,
            height=0.62, edgecolor="white", linewidth=0.5, zorder=2)
    ax.barh(y, hi[order] - baseline, left=baseline, color=cols[0], alpha=0.55,
            height=0.62, edgecolor="white", linewidth=0.5, zorder=2)
    ax.scatter(lo[order], y, s=18, color=warn, edgecolor="white",
               linewidth=0.4, zorder=3)
    ax.scatter(hi[order], y, s=18, color=cols[0], edgecolor="white",
               linewidth=0.4, zorder=3)
    ax.axvline(float(baseline), color=_semantic(ctx, "ink"), lw=0.9,
               ls="--", zorder=1)
    span = float(np.nanmax(hi) - np.nanmin(lo))
    for i, idx in enumerate(order):
        # A tiny swing cannot hold two value labels without them colliding;
        # the bar length still shows it, so leave the labels off.
        if (hi[idx] - lo[idx]) < 0.08 * max(span, 1e-12):
            continue
        if abs(float(lo[idx]) - baseline) > 1e-12:
            ax.annotate(value_fmt.format(lo[idx] - baseline), xy=(lo[idx], i),
                        xytext=(3, 0), textcoords="offset points",
                        ha="left", va="center",
                        fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.90),
                        color=warn,
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.85, "pad": 0.3})
        if abs(float(hi[idx]) - baseline) > 1e-12:
            ax.annotate(value_fmt.format(hi[idx] - baseline), xy=(hi[idx], i),
                        xytext=(-3, 0), textcoords="offset points",
                        ha="right", va="center",
                        fontsize=max(7.5, mpl.rcParams["xtick.labelsize"] * 0.90),
                        color=cols[0],
                        bbox={"facecolor": "white", "edgecolor": "none",
                              "alpha": 0.85, "pad": 0.3})
    ax.set_yticks(y, [parameters[i] for i in order])
    ax.invert_yaxis()
    ax.margins(x=0.10)
    ax.set_xlabel(xlabel if xlabel is not None else ctx.L("value"))
    clean(ax, grid="x")
    if title:
        ax.set_title(title, loc="left", fontweight="bold", pad=4)
    return ax


# fig-level composites: custom renderers (no single Axes)
def diagnostic_strip(fig, main: Mapping, diagnostics: Mapping, ctx: Context):
    """Main fit panel plus a residual/error strip on a shared x axis.

    ``main`` supplies ``x``/``y`` (and optional ``kind='line'``); ``diagnostics``
    supplies an aligned ``residual`` array.  Keeping the strip on the same x
    makes a trend in the residual visible instead of hiding it in a table.
    """
    x = np.asarray(main.get("x"), float).ravel()
    y = np.asarray(main.get("y"), float).ravel()
    residual = np.asarray(diagnostics.get("residual"), float).ravel()
    if len(x) != len(y) or len(x) != len(residual):
        raise ValueError("main x/y and diagnostics residual must share a length")
    gs = fig.add_gridspec(2, 1, height_ratios=[3.2, 1.0], hspace=0.08)
    ax = fig.add_subplot(gs[0])
    axr = fig.add_subplot(gs[1], sharex=ax)
    kind = str(main.get("kind") or "scatter")
    if kind == "line":
        ax.plot(x, y, color=_series(ctx)[0], lw=1.2)
    else:
        ax.scatter(x, y, s=12, color=_series(ctx)[0], alpha=0.55, linewidth=0)
    ax.set_ylabel(str(main.get("ylabel") or ctx.L("value")))
    clean(ax)
    ax.tick_params(labelbottom=False)
    axr.axhline(0, color=_semantic(ctx, "line"), lw=0.9)
    axr.scatter(x, residual, s=10, color=_series(ctx)[3], alpha=0.60, linewidth=0)
    axr.margins(y=0.18)
    axr.set_xlabel(str(main.get("xlabel") or "x"))
    axr.set_ylabel(ctx.L("residual"))
    clean(axr)
    return ax, axr


def decomposition_stl(fig, time, observed, trend, seasonal, residual,
                      ctx: Context):
    """Observed/trend, seasonal and residual panels sharing one time axis."""
    t = np.asarray(time, float).ravel()
    obs = np.asarray(observed, float).ravel()
    tr = np.asarray(trend, float).ravel()
    se = np.asarray(seasonal, float).ravel()
    re = np.asarray(residual, float).ravel()
    if not all(len(a) == len(t) for a in (obs, tr, se, re)):
        raise ValueError("time and all decomposition arrays must share a length")
    gs = fig.add_gridspec(3, 1, height_ratios=[2.2, 1.2, 1.0], hspace=0.12)
    axes = [fig.add_subplot(gs[i]) for i in range(3)]
    cols = _series(ctx)
    axes[0].plot(t, obs, color=cols[0], lw=1.1, label=ctx.L("observed"))
    axes[0].plot(t, tr, color=cols[3], lw=1.2, ls="--", label=ctx.L("trend"))
    axes[0].legend(loc="best", fontsize=mpl.rcParams["legend.fontsize"])
    axes[0].set_ylabel(ctx.L("observed"))
    axes[1].plot(t, se, color=cols[2], lw=1.0)
    axes[1].set_ylabel(ctx.L("seasonal"))
    axes[2].plot(t, re, color=cols[4 % len(cols)], lw=0.9)
    axes[2].axhline(0, color=_semantic(ctx, "line"), lw=0.8, ls=":")
    axes[2].set_ylabel(ctx.L("residual"))
    for ax in axes:
        clean(ax)
    for ax in axes[:-1]:
        ax.tick_params(labelbottom=False)
    axes[-1].set_xlabel(ctx.L("time_h"))
    return axes
