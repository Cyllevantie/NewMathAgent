"""Academic Matplotlib plotting utilities calibrated to contest page width with narrative highlights."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.axes import Axes  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

CONTEST_PAGE_WIDTH_MM: dict[str, float] = {
    "cumcm": 160.0,
    "mcm": 159.3,
    "apmcm": 146.3,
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


def get_palette(name: str = "slate_teal") -> tuple[str, ...]:
    """Return one of 29 curated academic palettes by name."""
    if name.strip().lower() == "tab10":
        raise ValueError("Default tab10 palette is disallowed; choose a curated academic palette.")
    return ACADEMIC_PALETTES.get(name, ACADEMIC_PALETTES["slate_teal"])


def set_paper_placement(
    *,
    width_mm: float | None = None,
    contest: str = "cumcm",
    fraction: float = 0.94,
    aspect: float = 0.62,
    nrows: int = 1,
    ncols: int = 1,
    lang: str = "zh",
) -> tuple[Figure, Any]:
    """Create a Matplotlib figure sized to real printed millimeters so printed fonts remain >= 8.5pt."""
    cwd = Path.cwd()
    work = cwd.parent if cwd.name == "figures" else cwd
    contract = work / "reports" / "TASK_CONTRACT.json"
    if contract.is_file():
        profile = json.loads(contract.read_text(encoding="utf-8-sig")).get("contest_profile", {})
        width_mm = width_mm or profile.get("page_width_mm")
        lang = profile.get("lang") or lang
    base_mm = float(width_mm) if width_mm else CONTEST_PAGE_WIDTH_MM.get(contest.lower(), 160.0)
    fig_w_in = max(2.6, (base_mm * fraction) / 25.4)
    fig_h_in = max(1.8, fig_w_in * aspect)

    fonts = (
        ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
        if lang == "zh"
        else ["DejaVu Sans", "Arial", "Liberation Sans"]
    )
    plt.rcParams.update(
        {
            "font.sans-serif": fonts,
            "axes.unicode_minus": False,
            "font.size": 9.0,
            "axes.titlesize": 10.0,
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
            "axes.linewidth": 0.9,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, axes = plt.subplots(nrows, ncols, figsize=(fig_w_in, fig_h_in), constrained_layout=True)
    return fig, axes


def declutter_axes(ax: Axes, *, grid_axis: str = "y") -> Axes:
    """Remove top/right spines and apply subtle light grid lines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.5, alpha=0.35, color="#94a3b8")
    ax.set_axisbelow(True)
    return ax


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
    """Plot a proposed method curve with emphasis or a baseline curve with muted weight."""
    colors = get_palette(palette)
    color = colors[0] if is_primary else colors[(series_index + 1) % len(colors)]
    lw = 2.2 if is_primary else 1.25
    alpha = 0.98 if is_primary else 0.58
    ls = "-" if is_primary else "--"
    zorder = 5 if is_primary else 2
    return ax.plot(x, y, label=label, color=color, linewidth=lw, alpha=alpha, linestyle=ls, marker=marker, zorder=zorder)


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


def auto_legend(ax: Axes, *, loc: str = "best", ncol: int = 1) -> None:
    """Render a clean frameless or lightly framed legend without obscuring axes borders."""
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, loc=loc, ncol=ncol, frameon=True, framealpha=0.88, edgecolor="#e2e8f0")


def vector_heatmap(
    ax: Axes,
    matrix: np.ndarray,
    *,
    row_labels: Sequence[str] | None = None,
    col_labels: Sequence[str] | None = None,
    cmap: str = "YlGnBu",
    annotate: bool = True,
    fmt: str = "{:.2f}",
) -> Any:
    """Draw a vector-sharp pcolormesh heatmap with adaptive light/dark cell annotations."""
    arr = np.asarray(matrix, dtype=float)
    mesh = ax.pcolormesh(arr, cmap=cmap, edgecolors="#ffffff", linewidth=0.6)
    ax.invert_yaxis()
    if col_labels is not None:
        ax.set_xticks(np.arange(len(col_labels)) + 0.5)
        ax.set_xticklabels(col_labels, rotation=25, ha="right")
    if row_labels is not None:
        ax.set_yticks(np.arange(len(row_labels)) + 0.5)
        ax.set_yticklabels(row_labels)
    if annotate and arr.size <= 100:
        mid = float(np.nanmin(arr) + np.nanmax(arr)) / 2.0
        for r in range(arr.shape[0]):
            for c in range(arr.shape[1]):
                val = arr[r, c]
                if np.isfinite(val):
                    txt_color = "#ffffff" if val > mid else "#0f172a"
                    ax.text(c + 0.5, r + 0.5, fmt.format(val), ha="center", va="center", fontsize=8.5, color=txt_color)
    return mesh


def save_academic_figure(fig: Figure, out_pdf: Path, *, out_png: Path | None = None, dpi: int = 220) -> tuple[Path, Path]:
    """Save figure as vector PDF and high-DPI PNG preview, then close the figure handle."""
    pdf_path = Path(out_pdf).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    png_path = Path(out_png).resolve() if out_png else pdf_path.with_suffix(".png")
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight")
    fig.savefig(png_path, format="png", dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return pdf_path, png_path
