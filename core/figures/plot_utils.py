"""Academic Matplotlib plotting engine calibrated to contest print widths with anti-occlusion layout."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from cycler import cycler  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.legend import Legend  # noqa: E402

from lib.visualization.quality import audit_figure_canvas, encode_pdf_figure_metadata

CONTEST_PAGE_WIDTH_MM: dict[str, float] = {
    "cumcm": 160.0,
    "mcm": 159.3,
    "apmcm": 146.3,
    "huawei": 165.0,
    "mathorcup": 160.0,
    "huashu": 156.7,
}

# 29 low-saturation publication palettes (never Matplotlib default tab10).
ACADEMIC_PALETTES: dict[str, tuple[str, ...]] = {
    "slate_teal": ("#1f4e79", "#2e7d6f", "#c97b3a", "#7f4f7d", "#5b6c7d", "#a63a50"),
    "oxford_blue": ("#1b365d", "#3d6b99", "#789cc0", "#c26a4a", "#5d737e", "#94a3b8"),
    "forest_ochre": ("#24594a", "#518a74", "#c68b3b", "#8a4f42", "#475569", "#8ea49a"),
    "crimson_steel": ("#8f2d3c", "#355c7d", "#6c5b7b", "#c06c84", "#4f6d7a", "#99b898"),
    "nordic_mist": ("#2e4057", "#4d7c8a", "#7f9c96", "#c2847a", "#8d99ae", "#5c6b73"),
    "editorial_ink": ("#1e293b", "#0f766e", "#b45309", "#6d28d9", "#475569", "#be123c"),
    "cobalt_amber": ("#1d4ed8", "#d97706", "#0d9488", "#64748b", "#9333ea", "#dc2626"),
    "sage_terracotta": ("#3a6b5c", "#c86d51", "#4a6fa5", "#8a7968", "#6b8e78", "#a84a4a"),
    "marine_coral": ("#1c5d99", "#d96b52", "#4a8f8c", "#6b7280", "#8e6c88", "#b38a58"),
    "mineral_gray": ("#334155", "#0284c7", "#059669", "#d97706", "#7c3aed", "#e11d48"),
    "deep_indigo": ("#283655", "#4d648d", "#d09683", "#36688d", "#6c7a89", "#a3485a"),
    "pine_copper": ("#2b5848", "#b86b35", "#3b6e8c", "#7c6a58", "#5f8575", "#944654"),
    "plum_petrol": ("#5c3d6e", "#2b6e75", "#c47d3b", "#4e5d6c", "#8f5d7a", "#4a8976"),
    "cerulean_sand": ("#246a9c", "#c29252", "#3a7d7c", "#5e6a75", "#8f4f5c", "#6c8ebf"),
    "charcoal_jade": ("#2d3748", "#2c7a7b", "#c05621", "#553c9a", "#718096", "#9b2c2c"),
    "baltic_rust": ("#274c77", "#b55d4c", "#6096ba", "#8b8c89", "#4a7c59", "#a37c40"),
    "olive_cobalt": ("#4a6741", "#2b59c3", "#b86f52", "#5c677d", "#829356", "#7a3b69"),
    "burgundy_slate": ("#7d2e46", "#3d5a80", "#52796f", "#bc6c25", "#6c757d", "#98c1d9"),
    "pacific_clay": ("#1d4e89", "#c96f53", "#0081a7", "#6d6875", "#4f772d", "#b5838d"),
    "steel_gold": ("#354f52", "#ca8a04", "#2f6690", "#6b705c", "#9e2a2b", "#52796f"),
    "alpine_violet": ("#3c4f76", "#8c5383", "#3a7d6c", "#c47c48", "#6b7280", "#ab4e68"),
    "denim_sienna": ("#2c5282", "#b75d3b", "#387d7a", "#5f6c7b", "#805ad5", "#975a16"),
    "fjord_moss": ("#1f5673", "#588157", "#bc6c25", "#5a6978", "#7f4f6b", "#3a86a8"),
    "graphite_cyan": ("#374151", "#0e7490", "#b45309", "#4f46e5", "#047857", "#be185d"),
    "harbor_bronze": ("#264653", "#b5743c", "#2a9d8f", "#6c757d", "#8d5b4c", "#457b9d"),
    "ink_print": ("#111827", "#4b5563", "#9ca3af", "#1f2937", "#6b7280", "#374151"),
    "cobalt_teal": ("#1e3a8a", "#0f766e", "#d97706", "#6b21a8", "#475569", "#b91c1c"),
    "storm_rose": ("#334e68", "#a64253", "#3e7cb1", "#5c6f68", "#9f7aea", "#b7791f"),
    "verdigris_umber": ("#2b6cb0", "#2f855a", "#9c4221", "#5a67d8", "#718096", "#97266d"),
}

_CHROMATIC_PALETTE_NAMES: tuple[str, ...] = tuple(k for k in ACADEMIC_PALETTES if k != "ink_print")
_INTERIOR_LEGEND_LOCS: tuple[str, ...] = (
    "upper right",
    "upper left",
    "lower left",
    "lower right",
    "upper center",
    "lower center",
    "center right",
    "center left",
)
_LINE_STYLES: tuple[str, ...] = ("-", "--", "-.", ":", (0, (5, 1.5, 1.5, 1.5)), (0, (3, 1, 1, 1)))
_MARKERS: tuple[str, ...] = ("o", "s", "^", "D", "v", "P")


def select_workspace_palette(seed_key: str | None = None) -> str:
    """Deterministically choose one harmonious academic palette per workspace/paper."""
    env_override = str(os.environ.get("NMA_FIG_PALETTE") or "").strip().lower()
    if env_override in ACADEMIC_PALETTES:
        return env_override

    key = (seed_key or "").strip()
    if not key:
        cwd = Path.cwd().resolve()
        work = cwd.parent if cwd.name == "figures" else cwd
        contract = work / "reports" / "TASK_CONTRACT.json"
        if contract.is_file():
            try:
                data = json.loads(contract.read_text(encoding="utf-8-sig"))
                key = str(data.get("project_id") or data.get("title") or "").strip()
            except (OSError, ValueError):
                key = ""
        if not key:
            key = work.parent.name if work.name == "work" else work.name

    digest = hashlib.sha256(key.encode("utf-8", errors="replace")).digest()
    idx = int.from_bytes(digest[:4], "big") % len(_CHROMATIC_PALETTE_NAMES)
    return _CHROMATIC_PALETTE_NAMES[idx]


def get_palette(name: str = "slate_teal") -> tuple[str, ...]:
    """Return one of 29 curated academic palettes by name (supports 'auto')."""
    cleaned = name.strip().lower()
    if cleaned == "tab10":
        raise ValueError("Default tab10 palette is disallowed; choose a curated academic palette.")
    if cleaned == "auto":
        cleaned = select_workspace_palette()
    return ACADEMIC_PALETTES.get(cleaned, ACADEMIC_PALETTES["slate_teal"])


def resolve_aspect_fraction(aspect: float, *, nrows: int = 1, ncols: int = 1) -> float:
    """Select an aspect-tiered page width fraction so printed text stays readable across layouts."""
    ratio = float(aspect)
    if ratio <= 0.80:
        return 0.94
    if ratio <= 1.20:
        return 0.74
    return 0.58


def set_paper_placement(
    *,
    width_mm: float | None = None,
    contest: str = "cumcm",
    fraction: float | None = None,
    aspect: float = 0.62,
    nrows: int = 1,
    ncols: int = 1,
    lang: str = "zh",
    palette: str = "slate_teal",
    sharex: bool = False,
    sharey: bool = False,
) -> tuple[Figure, Any]:
    """Create a Matplotlib figure sized to real printed millimeters so printed fonts remain >= 8.5pt."""
    cwd = Path.cwd()
    work = cwd.parent if cwd.name == "figures" else cwd
    contract = work / "reports" / "TASK_CONTRACT.json"
    if contract.is_file():
        try:
            profile = json.loads(contract.read_text(encoding="utf-8-sig")).get("contest_profile", {})
            width_mm = width_mm or profile.get("page_width_mm")
            lang = profile.get("lang") or lang
        except (OSError, ValueError):
            pass

    base_mm = float(width_mm) if width_mm else CONTEST_PAGE_WIDTH_MM.get(contest.lower(), 160.0)
    eff_fraction = (
        resolve_aspect_fraction(aspect, nrows=nrows, ncols=ncols)
        if fraction is None
        else max(0.35, min(0.98, float(fraction)))
    )
    placed_mm = base_mm * eff_fraction
    fig_w_in = max(2.6, placed_mm / 25.4)
    fig_h_in = max(1.8, fig_w_in * float(aspect))

    pal_name = select_workspace_palette() if palette.strip().lower() == "auto" else palette
    colors = get_palette(pal_name)

    fonts = (
        ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
        if lang == "zh"
        else ["DejaVu Sans", "Arial", "Liberation Sans"]
    )
    plt.rcParams.update(
        {
            "font.sans-serif": fonts,
            "axes.unicode_minus": False,
            "axes.prop_cycle": cycler(color=list(colors)),
            "font.size": 9.0,
            "axes.titlesize": 10.0,
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
            "axes.linewidth": 0.9,
            "lines.linewidth": 1.6,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(fig_w_in, fig_h_in),
        sharex=sharex,
        sharey=sharey,
        constrained_layout=True,
    )
    setattr(fig, "_nma_placed_width_mm", round(placed_mm, 2))
    setattr(fig, "_nma_palette", pal_name)
    return fig, axes


def declutter_axes(ax: Axes, *, grid_axis: str | None = "y") -> Axes:
    """Remove top/right spines and mirrored ticks, applying subtle grid lines behind data."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(top=False, right=False)
    if grid_axis and str(grid_axis).lower() != "none":
        ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.5, alpha=0.35, color="#94a3b8")
        ax.set_axisbelow(True)
    else:
        ax.grid(False)
    return ax


def dynamic_limits(
    ax: Axes,
    values: Sequence[float] | None = None,
    *,
    axis: str = "y",
    pad: float = 0.08,
    include_zero: bool = False,
) -> tuple[float, float]:
    """Set data-driven axis limits with clean headroom while respecting log scales."""
    scale = ax.get_yscale() if axis == "y" else ax.get_xscale()
    if values is not None:
        arr = np.asarray(values, dtype=float).ravel()
        arr = arr[np.isfinite(arr)]
        if scale == "log":
            arr = arr[arr > 0]
        if arr.size == 0:
            return ax.get_ylim() if axis == "y" else ax.get_xlim()
        lo, hi = float(arr.min()), float(arr.max())
    else:
        lo, hi = ax.get_ylim() if axis == "y" else ax.get_xlim()

    if scale == "log":
        lo = max(lo, 1e-12)
        hi = max(hi, lo * 1.1)
        factor = 1.0 + max(0.02, float(pad))
        new_lo, new_hi = lo / factor, hi * factor
    else:
        if include_zero:
            lo = min(0.0, lo)
            hi = max(0.0, hi)
        span = hi - lo
        margin = (span if span > 1e-12 else max(1.0, abs(hi) * 0.1)) * max(0.02, float(pad))
        new_lo = 0.0 if (include_zero and lo == 0.0) else lo - margin
        new_hi = hi + margin

    if axis == "y":
        ax.set_ylim(new_lo, new_hi)
    else:
        ax.set_xlim(new_lo, new_hi)
    return new_lo, new_hi


def highlight_method(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    *,
    label: str,
    is_primary: bool = True,
    palette: str = "slate_teal",
    series_index: int = 0,
    marker: str | None = None,
) -> Any:
    """Plot a proposed method curve with emphasis or a baseline curve with grayscale-safe style."""
    colors = get_palette(palette)
    color = colors[0] if is_primary else colors[(series_index + 1) % len(colors)]
    lw = 2.2 if is_primary else 1.3
    alpha = 0.98 if is_primary else 0.65
    ls = "-" if is_primary else _LINE_STYLES[(series_index % (len(_LINE_STYLES) - 1)) + 1]
    zorder = 5 if is_primary else 2
    return ax.plot(x, y, label=label, color=color, linewidth=lw, alpha=alpha, linestyle=ls, marker=marker, zorder=zorder)


def uncertainty_band(
    ax: Axes,
    x: Sequence[float],
    mean: Sequence[float],
    lower: Sequence[float],
    upper: Sequence[float],
    *,
    label: str = "",
    band_label: str | None = None,
    is_primary: bool = True,
    palette: str = "slate_teal",
    series_index: int = 0,
    alpha: float = 0.20,
) -> Any:
    """Plot a center trend curve with a synchronized confidence or inter-quantile shaded band."""
    colors = get_palette(palette)
    color = colors[0] if is_primary else colors[(series_index + 1) % len(colors)]
    line = highlight_method(
        ax,
        x,
        mean,
        label=label or "_nolegend_",
        is_primary=is_primary,
        palette=palette,
        series_index=series_index,
    )
    ax.fill_between(
        np.asarray(x, dtype=float),
        np.asarray(lower, dtype=float),
        np.asarray(upper, dtype=float),
        color=color,
        alpha=alpha,
        linewidth=0.0,
        label=band_label or "_nolegend_",
        zorder=3 if is_primary else 1,
    )
    return line


def auto_extrema(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    *,
    mode: str = "max",
    fmt: str = "{:.3g}",
    label_prefix: str = "",
    color: str = "#0f766e",
) -> tuple[float, float]:
    """Annotate an extremum or the knee farthest from the normalized front endpoint chord."""
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    if mode == "knee":
        if len(xa) < 3 or len(xa) != len(ya):
            raise ValueError("A knee requires at least three paired observations.")
        coords = np.column_stack((xa, ya))
        span = np.ptp(coords, axis=0)
        if not np.isfinite(coords).all() or np.any(span == 0):
            return float("nan"), float("nan")
        offset = (coords - coords[0]) / span
        distance = np.abs(offset[:, 0] * offset[-1, 1] - offset[:, 1] * offset[-1, 0])
        idx = int(np.argmax(distance))
        if distance[idx] < 1e-10:
            return float("nan"), float("nan")
    elif mode in ("max", "min"):
        idx = int(np.argmax(ya) if mode == "max" else np.argmin(ya))
    else:
        raise ValueError(f"Unknown extrema mode: {mode}")
    px, py = float(xa[idx]), float(ya[idx])
    ax.scatter([px], [py], color=color, s=36, zorder=6, edgecolor="white", linewidth=0.8)
    dx = -34 if idx > len(xa) * 0.65 else 18
    dy = -22 if mode == "max" else 18
    tag = f"{label_prefix}{fmt.format(py)}"
    ax.annotate(
        tag,
        xy=(px, py),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold",
        color=color,
        bbox={"boxstyle": "round,pad=0.22", "facecolor": "#ffffff", "edgecolor": color, "alpha": 0.9},
        arrowprops={"arrowstyle": "->", "color": color, "lw": 0.9},
        zorder=7,
    )
    return px, py


def threshold_band(
    ax: Axes,
    y_threshold: float,
    *,
    label: str = "Threshold",
    direction: str = "above",
    color: str = "#b45309",
) -> None:
    """Draw a dashed threshold reference line with a subtle shaded warning or safe band."""
    ymin, ymax = ax.get_ylim()
    ax.axhline(y_threshold, color=color, linestyle=":", linewidth=1.2, zorder=3)
    if direction == "above":
        ax.axhspan(y_threshold, max(ymax, y_threshold), color=color, alpha=0.07, zorder=1)
    else:
        ax.axhspan(min(ymin, y_threshold), y_threshold, color=color, alpha=0.07, zorder=1)
    xmin, xmax = ax.get_xlim()
    ax.text(
        xmin + 0.02 * (xmax - xmin),
        y_threshold,
        f" {label}: {y_threshold:g}",
        va="bottom",
        ha="left",
        fontsize=8.5,
        color=color,
        fontweight="bold",
    )


def auto_stat_note(ax: Axes, text: str, *, loc: str = "upper right") -> None:
    """Place a compact bordered summary callout inside the axes corner."""
    pos_map = {
        "upper right": (0.97, 0.95, "right", "top"),
        "upper left": (0.03, 0.95, "left", "top"),
        "lower right": (0.97, 0.06, "right", "bottom"),
        "lower left": (0.03, 0.06, "left", "bottom"),
    }
    x, y, ha, va = pos_map.get(loc, pos_map["upper right"])
    ax.text(
        x,
        y,
        text,
        transform=ax.transAxes,
        ha=ha,
        va=va,
        fontsize=8.5,
        color="#1e293b",
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#f8fafc", "edgecolor": "#cbd5e1", "alpha": 0.92},
        zorder=8,
    )


def auto_zoom(
    ax: Axes,
    x: Sequence[float],
    y: Sequence[float],
    *,
    x_range: tuple[float, float],
    bounds: tuple[float, float, float, float] = (0.52, 0.45, 0.42, 0.42),
    color: str = "#1f4e79",
) -> Axes:
    """Add an inset zoomed axes highlighting a dense local region."""
    inset = ax.inset_axes(list(bounds))
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    mask = (xa >= x_range[0]) & (xa <= x_range[1])
    inset.plot(xa[mask], ya[mask], color=color, linewidth=1.6)
    inset.set_xlim(x_range[0], x_range[1])
    inset.tick_params(labelsize=8.0)
    inset.grid(True, linestyle="--", linewidth=0.4, alpha=0.35)
    ax.indicate_inset_zoom(inset, edgecolor="#64748b", alpha=0.65)
    return inset


def _densify_display_polyline(xy: np.ndarray, step_px: float = 5.0) -> np.ndarray:
    if len(xy) < 2:
        return xy
    seg = np.diff(xy, axis=0)
    lengths = np.hypot(seg[:, 0], seg[:, 1])
    total = float(lengths.sum())
    if total <= 0.0 or not np.isfinite(total):
        return xy
    n = max(int(total / step_px), len(xy))
    s = np.concatenate(([0.0], np.cumsum(lengths)))
    want = np.linspace(0.0, total, n)
    return np.column_stack([np.interp(want, s, xy[:, 0]), np.interp(want, s, xy[:, 1])])


def _bbox_intersection_area(a: Any, b: Any) -> float:
    w = min(float(a.x1), float(b.x1)) - max(float(a.x0), float(b.x0))
    h = min(float(a.y1), float(b.y1)) - max(float(a.y0), float(b.y0))
    if w <= 0.0 or h <= 0.0:
        return 0.0
    return w * h


def measure_legend_occlusion(ax: Axes, legend: Legend, renderer: Any) -> float:
    """Quantify pixel-level occlusion between a legend box and curves, bars, scatter, texts, and insets."""
    lbox = legend.get_window_extent(renderer)
    if lbox.width <= 0 or lbox.height <= 0:
        return 0.0

    score = 0.0

    # 1. Densified visible polylines inside legend bbox.
    for line in ax.lines:
        if not line.get_visible():
            continue
        xy = line.get_xydata()
        if xy is None or len(xy) < 2:
            continue
        arr = np.asarray(xy, dtype=float)
        finite = np.isfinite(arr).all(axis=1)
        arr = arr[finite]
        if len(arr) < 2:
            continue
        disp = _densify_display_polyline(ax.transData.transform(arr), step_px=5.0)
        inside = (
            (disp[:, 0] >= lbox.x0)
            & (disp[:, 0] <= lbox.x1)
            & (disp[:, 1] >= lbox.y0)
            & (disp[:, 1] <= lbox.y1)
        )
        hits = int(inside.sum())
        if hits >= 2:
            score += hits * 10.0

    # 2. Visible bar/histogram patches belonging to data containers or labeled patches.
    container_patch_ids: set[int] = set()
    for container in ax.containers:
        for patch in getattr(container, "patches", []) or []:
            container_patch_ids.add(id(patch))
    for patch in ax.patches:
        if not patch.get_visible():
            continue
        lbl = str(patch.get_label() or "")
        if id(patch) not in container_patch_ids and (not lbl or lbl.startswith("_")):
            continue
        try:
            pbox = patch.get_window_extent(renderer)
        except Exception:
            continue
        area = _bbox_intersection_area(lbox, pbox)
        if area >= 12.0:
            score += area / 8.0

    # 3. Scatter / marker clouds.
    for coll in ax.collections:
        if not coll.get_visible():
            continue
        try:
            offsets = coll.get_offsets()
        except (AttributeError, TypeError):
            continue
        if offsets is None or len(offsets) == 0:
            continue
        try:
            pts = ax.transData.transform(np.asarray(offsets, dtype=float))
        except (TypeError, ValueError):
            continue
        inside = (
            (pts[:, 0] >= lbox.x0)
            & (pts[:, 0] <= lbox.x1)
            & (pts[:, 1] >= lbox.y0)
            & (pts[:, 1] <= lbox.y1)
        )
        count = int(inside.sum())
        if count > 0:
            score += count * 14.0

    # 4. In-axes explicit annotations / text labels.
    for txt in ax.texts:
        if not txt.get_visible() or not str(txt.get_text() or "").strip():
            continue
        try:
            tbox = txt.get_window_extent(renderer)
        except Exception:
            continue
        area = _bbox_intersection_area(lbox, tbox)
        if area >= 8.0:
            score += 45.0 + area / 12.0

    # 5. Inset child axes (e.g., auto_zoom panels).
    for child in getattr(ax, "child_axes", []) or []:
        if not child.get_visible():
            continue
        try:
            cbox = child.get_window_extent(renderer)
        except Exception:
            continue
        area = _bbox_intersection_area(lbox, cbox)
        if area >= 16.0:
            score += 80.0 + area / 10.0

    return round(score, 2)


def auto_legend(
    ax: Axes,
    *,
    loc: str = "auto",
    ncol: int = 1,
    outside_fallback: bool = True,
    frameon: bool = True,
    fontsize: float = 8.5,
) -> Legend | None:
    """Place a legend using measured data/text/inset occlusion with clean outside fallback."""
    handles, labels = ax.get_legend_handles_labels()
    if not handles:
        return None

    style_kw: dict[str, Any] = {
        "ncol": ncol,
        "frameon": frameon,
        "framealpha": 0.90,
        "edgecolor": "#cbd5e1",
        "facecolor": "#ffffff",
        "fontsize": fontsize,
    }
    preferred = (loc or "auto").strip().lower()
    candidates: list[str] = []
    if preferred not in ("auto", "best"):
        candidates.append(preferred)
    for cand in _INTERIOR_LEGEND_LOCS:
        if cand not in candidates:
            candidates.append(cand)

    fig = ax.figure
    best_loc = candidates[0]
    best_score = float("inf")

    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        for cand in candidates:
            leg = ax.legend(handles, labels, loc=cand, **style_kw)
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            occ = measure_legend_occlusion(ax, leg, renderer)
            if occ < best_score:
                best_score = occ
                best_loc = cand
            if occ == 0.0:
                return leg
    except Exception:
        return ax.legend(handles, labels, loc="best" if preferred == "auto" else preferred, **style_kw)

    if best_score > 0.0 and outside_fallback:
        has_title = bool(ax.get_title().strip())
        if not has_title and len(handles) <= 4:
            out_kw = {**style_kw, "ncol": min(len(handles), 4), "frameon": False}
            return ax.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 1.02), **out_kw)
        out_kw = {**style_kw, "ncol": 1, "frameon": False}
        return ax.legend(handles, labels, loc="upper left", bbox_to_anchor=(1.02, 1.0), borderaxespad=0.0, **out_kw)

    return ax.legend(handles, labels, loc=best_loc, **style_kw)


def consolidate_shared_legends(
    fig: Figure,
    axes: Sequence[Axes] | None = None,
    *,
    loc: str = "top",
    ncol: int | None = None,
    frameon: bool = False,
) -> Legend | None:
    """Merge identical legends across multi-panel subplots into one non-overlapping shared bar."""
    flat_axes = list(np.ravel(axes)) if axes is not None else list(fig.axes)
    labeled_axes: list[tuple[Axes, dict[str, Any]]] = []
    for ax in flat_axes:
        handles, labels = ax.get_legend_handles_labels()
        mapping = {
            str(lbl).strip(): h
            for h, lbl in zip(handles, labels)
            if str(lbl).strip() and not str(lbl).strip().startswith("_")
        }
        if mapping:
            labeled_axes.append((ax, mapping))

    if len(labeled_axes) < 2:
        return None

    first_keys = set(labeled_axes[0][1].keys())
    shared_count = sum(1 for _, m in labeled_axes[1:] if len(first_keys & set(m.keys())) >= max(1, len(first_keys) - 1))
    if shared_count == 0:
        return None

    merged: dict[str, Any] = {}
    for ax, mapping in labeled_axes:
        for lbl, handle in mapping.items():
            merged.setdefault(lbl, handle)
        existing = ax.get_legend()
        if existing is not None:
            existing.remove()

    labels_list = list(merged.keys())
    handles_list = [merged[lbl] for lbl in labels_list]
    eff_ncol = ncol or (min(len(labels_list), 4) if loc == "top" else 1)
    fig_loc = "outside upper center" if loc == "top" else "outside center right"
    try:
        return fig.legend(handles_list, labels_list, loc=fig_loc, ncol=eff_ncol, frameon=frameon, fontsize=8.5)
    except ValueError:
        anchor = (0.5, 1.02) if loc == "top" else (1.01, 0.5)
        fallback_loc = "lower center" if loc == "top" else "center left"
        return fig.legend(
            handles_list,
            labels_list,
            loc=fallback_loc,
            bbox_to_anchor=anchor,
            ncol=eff_ncol,
            frameon=frameon,
            fontsize=8.5,
        )


def label_panels(
    axes: Sequence[Axes] | np.ndarray,
    *,
    labels: Sequence[str] | None = None,
    x: float = -0.10,
    y: float = 1.06,
    fontsize: float = 10.0,
) -> None:
    """Add crisp bold panel identifiers ('a', 'b', 'c', ...) without distracting boxes or dots."""
    flat = list(np.ravel(axes))
    tags = list(labels) if labels is not None else [chr(ord("a") + i) for i in range(len(flat))]
    for ax, tag in zip(flat, tags):
        ax.text(
            x,
            y,
            tag,
            transform=ax.transAxes,
            fontsize=fontsize,
            fontweight="bold",
            va="bottom",
            ha="left",
            color="#0f172a",
        )


def bar_compare(
    ax: Axes,
    categories: Sequence[str],
    series: Mapping[str, Sequence[float]],
    *,
    errors: Mapping[str, Sequence[float]] | None = None,
    palette: str = "slate_teal",
    show_values: bool = False,
    fmt: str = "{:.2g}",
) -> Axes:
    """Draw a grouped comparison bar chart with optional error bars and zero-based axes."""
    declutter_axes(ax, grid_axis="y")
    colors = get_palette(palette)
    names = list(series.keys())
    n_cat = len(categories)
    n_ser = max(1, len(names))
    x = np.arange(n_cat, dtype=float)
    width = min(0.76 / n_ser, 0.36)
    offsets = (np.arange(n_ser) - (n_ser - 1) / 2.0) * width

    all_vals: list[float] = []
    for idx, name in enumerate(names):
        vals = np.asarray(series[name], dtype=float)
        err = np.asarray(errors[name], dtype=float) if (errors and name in errors) else None
        all_vals.extend(vals.tolist())
        if err is not None:
            all_vals.extend((vals + err).tolist())
        bars = ax.bar(
            x + offsets[idx],
            vals,
            width=width * 0.92,
            yerr=err,
            capsize=3 if err is not None else 0,
            color=colors[idx % len(colors)],
            alpha=0.90,
            label=name,
            zorder=3,
        )
        if show_values and n_cat * n_ser <= 16:
            for bar, v in zip(bars, vals):
                if np.isfinite(v):
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        bar.get_height(),
                        fmt.format(v),
                        ha="center",
                        va="bottom",
                        fontsize=8.0,
                        color="#1e293b",
                    )

    ax.set_xticks(x)
    ax.set_xticklabels(list(categories))
    dynamic_limits(ax, all_vals, axis="y", pad=0.14 if show_values else 0.10, include_zero=True)
    return ax


def forest_plot(
    ax: Axes,
    labels: Sequence[str],
    estimates: Sequence[float],
    ci_low: Sequence[float],
    ci_high: Sequence[float],
    *,
    ref_value: float = 1.0,
    show_values: bool = True,
    value_header: str = "Estimate [95% CI]",
    palette: str = "slate_teal",
) -> Axes:
    """Draw a publication forest plot with aligned numeric confidence intervals on the right."""
    declutter_axes(ax, grid_axis="x")
    colors = get_palette(palette)
    est = np.asarray(estimates, dtype=float)
    lo = np.asarray(ci_low, dtype=float)
    hi = np.asarray(ci_high, dtype=float)
    y = np.arange(len(labels), dtype=float)

    ax.axvline(ref_value, color="#64748b", linestyle="--", linewidth=1.0, zorder=2)
    xerr = np.vstack([np.maximum(0.0, est - lo), np.maximum(0.0, hi - est)])
    ax.errorbar(
        est,
        y,
        xerr=xerr,
        fmt="o",
        color=colors[0],
        ecolor=colors[1],
        elinewidth=1.4,
        capsize=3,
        markersize=5.0,
        zorder=4,
    )
    ax.set_yticks(y)
    ax.set_yticklabels(list(labels))
    ax.invert_yaxis()

    x_min, x_max = dynamic_limits(ax, np.concatenate([lo, hi, [ref_value]]), axis="x", pad=0.12)
    if show_values:
        span = max(1e-6, x_max - x_min)
        text_x = x_max + 0.04 * span
        ax.set_xlim(x_min, x_max + 0.42 * span)
        ax.text(text_x, -0.65, value_header, fontsize=8.5, fontweight="bold", color="#334155", va="bottom", ha="left")
        for yi, e, l_val, h_val in zip(y, est, lo, hi):
            ax.text(
                text_x,
                yi,
                f"{e:.2f} [{l_val:.2f}, {h_val:.2f}]",
                fontsize=8.2,
                color="#1e293b",
                va="center",
                ha="left",
            )
    return ax


def distribution_plot(
    ax: Axes,
    groups: Sequence[Sequence[float]],
    *,
    labels: Sequence[str] | None = None,
    kind: str = "raincloud",
    palette: str = "slate_teal",
    show_points: bool = True,
) -> Axes:
    """Draw a clean raincloud (half-violin + slim box + jittered points) or box distribution comparison."""
    declutter_axes(ax, grid_axis="y")
    colors = get_palette(palette)
    cleaned = [np.asarray(g, dtype=float) for g in groups]
    cleaned = [g[np.isfinite(g)] for g in cleaned]
    positions = np.arange(1, len(cleaned) + 1, dtype=float)
    rng = np.random.default_rng(42)

    if kind == "raincloud":
        vp = ax.violinplot(cleaned, positions=positions, widths=0.55, showmeans=False, showextrema=False, showmedians=False)
        for idx, body in enumerate(vp["bodies"]):
            verts = body.get_paths()[0].vertices
            center = positions[idx]
            verts[:, 0] = np.clip(verts[:, 0], center, center + 0.35)
            body.set_facecolor(colors[idx % len(colors)])
            body.set_edgecolor(colors[idx % len(colors)])
            body.set_alpha(0.32)
            body.set_zorder(2)

    bp = ax.boxplot(
        cleaned,
        positions=positions - (0.08 if kind == "raincloud" else 0.0),
        widths=0.14 if kind == "raincloud" else 0.36,
        patch_artist=True,
        showfliers=not show_points,
        medianprops={"color": "#0f172a", "linewidth": 1.3},
        whiskerprops={"color": "#475569", "linewidth": 1.0},
        capprops={"color": "#475569", "linewidth": 1.0},
    )
    for idx, box in enumerate(bp["boxes"]):
        box.set_facecolor(colors[idx % len(colors)])
        box.set_alpha(0.65)
        box.set_edgecolor("#334155")

    if show_points:
        for idx, vals in enumerate(cleaned):
            sample = vals if len(vals) <= 120 else rng.choice(vals, size=120, replace=False)
            jitter = rng.uniform(-0.22, -0.12, size=len(sample)) if kind == "raincloud" else rng.uniform(-0.12, 0.12, size=len(sample))
            ax.scatter(
                positions[idx] + jitter,
                sample,
                s=10,
                alpha=0.45,
                color=colors[idx % len(colors)],
                edgecolors="none",
                zorder=4,
            )

    ax.set_xticks(positions)
    ax.set_xticklabels(list(labels) if labels is not None else [f"G{i}" for i in range(1, len(cleaned) + 1)])
    return ax


def residual_diagnostic(
    residuals: Sequence[float],
    *,
    fitted: Sequence[float] | None = None,
    contest: str = "cumcm",
    lang: str = "zh",
    palette: str = "slate_teal",
) -> tuple[Figure, tuple[Axes, Axes]]:
    """Build a 1x2 residual diagnostic figure (sequence/vs-fitted + lag ACF with 95% bounds)."""
    fig, (ax1, ax2) = set_paper_placement(contest=contest, aspect=0.46, ncols=2, lang=lang, palette=palette)
    colors = get_palette(palette)
    res = np.asarray(residuals, dtype=float)
    res = res[np.isfinite(res)]
    x_vals = np.asarray(fitted, dtype=float)[: len(res)] if fitted is not None else np.arange(len(res), dtype=float)

    declutter_axes(ax1, grid_axis="both")
    if fitted is not None:
        ax1.scatter(x_vals, res, s=16, alpha=0.72, color=colors[0], edgecolors="none", zorder=3)
    else:
        ax1.plot(x_vals, res, color=colors[0], linewidth=1.3, zorder=3)
    ax1.axhline(0.0, color="#334155", linewidth=0.9, zorder=2)
    sigma = float(np.std(res)) if res.size else 1.0
    if sigma > 0:
        threshold_band(ax1, 2.0 * sigma, label="+2σ", direction="above")
    ax1.set_xlabel("Fitted Value" if fitted is not None else "Sample Index")
    ax1.set_ylabel("Residual")

    declutter_axes(ax2, grid_axis="y")
    max_lag = min(15, max(3, len(res) // 3))
    lags = np.arange(1, max_lag + 1)
    centered = res - (float(np.mean(res)) if res.size else 0.0)
    denom = float(np.dot(centered, centered)) or 1.0
    acf = [float(np.dot(centered[:-k], centered[k:]) / denom) if k < len(centered) else 0.0 for k in lags]
    ci = 1.96 / np.sqrt(max(1, len(res)))
    ax2.bar(lags, acf, width=0.55, color=colors[1], alpha=0.88, zorder=3)
    ax2.axhline(ci, color=colors[2], linestyle="--", linewidth=1.0)
    ax2.axhline(-ci, color=colors[2], linestyle="--", linewidth=1.0)
    auto_stat_note(ax2, f"95% CI: ±{ci:.2f}", loc="upper right")
    ax2.set_xlabel("Lag")
    ax2.set_ylabel("ACF")

    label_panels((ax1, ax2))
    return fig, (ax1, ax2)


def vector_heatmap(
    ax: Axes,
    matrix: np.ndarray,
    *,
    row_labels: Sequence[str] | None = None,
    col_labels: Sequence[str] | None = None,
    cmap: str = "YlGnBu",
    annotate: bool | str = True,
    fmt: str = "{:.2f}",
) -> Any:
    """Draw a vector-sharp pcolormesh heatmap with true luminance-adaptive cell annotations."""
    declutter_axes(ax, grid_axis=None)
    arr = np.asarray(matrix, dtype=float)
    mesh = ax.pcolormesh(arr, cmap=cmap, edgecolors="#ffffff", linewidth=0.6)
    ax.invert_yaxis()
    if col_labels is not None:
        ax.set_xticks(np.arange(len(col_labels)) + 0.5)
        ax.set_xticklabels(col_labels, rotation=25, ha="right")
    if row_labels is not None:
        ax.set_yticks(np.arange(len(row_labels)) + 0.5)
        ax.set_yticklabels(row_labels)

    should_annotate = (arr.size <= 100) if annotate == "auto" else (bool(annotate) and arr.size <= 100)
    if should_annotate:
        cmap_obj = plt.get_cmap(cmap)
        finite_vals = arr[np.isfinite(arr)]
        vmin = float(finite_vals.min()) if finite_vals.size else 0.0
        vmax = float(finite_vals.max()) if finite_vals.size else 1.0
        span = (vmax - vmin) or 1.0
        for r in range(arr.shape[0]):
            for c in range(arr.shape[1]):
                val = arr[r, c]
                if np.isfinite(val):
                    rgba = cmap_obj(max(0.0, min(1.0, (float(val) - vmin) / span)))
                    lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
                    txt_color = "#ffffff" if lum < 0.52 else "#0f172a"
                    ax.text(c + 0.5, r + 0.5, fmt.format(val), ha="center", va="center", fontsize=8.5, color=txt_color)
    return mesh


def save_academic_figure(
    fig: Figure,
    out_pdf: Path | str,
    *,
    out_png: Path | str | None = None,
    dpi: int = 220,
    placed_width_mm: float | None = None,
    check_layout: bool = True,
) -> tuple[Path, Path]:
    """Save figure as vector PDF (with print width & layout audit metadata) and high-DPI PNG preview."""
    pdf_path = Path(out_pdf).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    png_path = Path(out_png).resolve() if out_png else pdf_path.with_suffix(".png")

    eff_width_mm = (
        float(placed_width_mm)
        if placed_width_mm is not None and placed_width_mm > 0
        else float(getattr(fig, "_nma_placed_width_mm", 0.0) or (fig.get_figwidth() * 25.4))
    )
    layout_issues = audit_figure_canvas(fig) if check_layout else []
    palette_name = str(getattr(fig, "_nma_palette", "") or "")
    meta_keywords = encode_pdf_figure_metadata(
        placed_width_mm=eff_width_mm,
        layout_issues=layout_issues,
        palette=palette_name,
    )

    fig.savefig(pdf_path, format="pdf", bbox_inches="tight", metadata={"Keywords": meta_keywords})
    fig.savefig(png_path, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return pdf_path, png_path
