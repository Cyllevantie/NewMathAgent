# -*- coding: utf-8 -*-
"""P2 renderer for synthesis IR.

The renderer reuses the same studio primitives as the atlas, so a temporary
template does not get a second visual language.  It never chooses a template or
mutates the production map; it only prints one IR to a PNG for review.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402
from matplotlib.patches import (Arc, Circle, FancyArrowPatch, Patch,  # noqa: E402
                                Polygon, Rectangle)
from matplotlib.ticker import MaxNLocator  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
ATLAS = SKILL / "atlas"
for path in (str(HERE), str(SKILL), str(ATLAS)):
    if path not in sys.path:
        sys.path.insert(0, path)

from atlas_runtime import studio  # noqa: E402
import figure_text_guard  # noqa: E402

from synthesis_ir import (SynthesisError, _value, check_ir_literals,
                          literal_roles, materialize)  # noqa: E402
from scene_compiler import localize  # noqa: E402


FIELD_LABEL_KEYS = {
    "r_cm": "radius_cm",
    "r0_cm": "radius_cm",
    "xi": "radius_cm",
    "t_s": "time_s",
    "t_h": "time_h",
    "T_field": "temperature",
    "C_field": "moisture",
    "D_grid": "diffusivity",
    "R_cm": "physical_radius_cm",
    "columns": "variable_1",
    "column": "variable_1",
    "rows": "variable_2",
    "row": "variable_2",
    "matrix": "value",
    "values": "value",
    "value": "value",
    "metric_value": "metric_value",
    "variable1": "variable_1",
    "variable2": "variable_2",
}


def _compact_axis_label(name, unit: str | None = None) -> str:
    text = str(name or "").strip()
    unit = str(unit or "").strip()
    text = {"T_field": "T", "C_field": "C", "D_grid": "D"}.get(text, text)
    if not text:
        text = "value"
    return f"{text} / {unit}" if unit and unit != "1" else text


def _translate_labels(value, ctx):
    """Map raw bundle labels through FIGURE_LABELS at the display layer."""
    if isinstance(value, dict):
        if all(isinstance(key, str) for key in value):
            return {ctx.data_label(key): _translate_labels(item, ctx)
                    for key, item in value.items()}
        return {key: _translate_labels(item, ctx) for key, item in value.items()}
    if isinstance(value, np.ndarray) and value.dtype.kind in "US":
        return np.asarray([ctx.data_label(str(item)) for item in value.tolist()])
    if (isinstance(value, (list, tuple)) and value
            and all(isinstance(item, str) for item in value)):
        return [ctx.data_label(item) for item in value]
    return value


def _axis_label(name, unit: str | None = None, ctx=None) -> str:
    text = str(name or "").strip()
    unit = str(unit or "").strip()
    if ctx is not None and text in FIELD_LABEL_KEYS:
        label = str(ctx.L(FIELD_LABEL_KEYS[text]))
        if unit and unit != "1" and unit not in label:
            label = f"{label} / {unit}"
        return label
    if not text:
        text = "value"
    return f"{text} / {unit}" if unit and unit != "1" else text


def _as_str(values) -> list[str]:
    if values is None:
        return []
    return [str(value) for value in np.asarray(values).reshape(-1).tolist()]


def _group_values(arrays: dict):
    for key in ("category", "group", "value"):
        value = arrays.get(key)
        if value is not None:
            return value
    return None


def _groups(arrays: dict) -> dict[str, np.ndarray]:
    category = np.asarray(arrays.get("category", arrays.get("group"))).reshape(-1)
    value = np.asarray(arrays["value"], float).reshape(-1)
    out: dict[str, np.ndarray] = {}
    for label in category:
        name = str(label)
        if name not in out:
            out[name] = value[category == label]
    return out


def _split_groups(arrays: dict) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    group = np.asarray(arrays["group"]).reshape(-1)
    side = np.asarray(arrays["side"]).reshape(-1)
    value = np.asarray(arrays["value"], float).reshape(-1)
    names = list(dict.fromkeys(str(item) for item in group))
    sides = list(dict.fromkeys(str(item) for item in side))
    if len(sides) != 2:
        raise SynthesisError("split_raincloud 需要恰好两个 side")
    out = {}
    for name in names:
        mask = group == name
        out[name] = (value[mask & (side == sides[0])],
                     value[mask & (side == sides[1])])
    return out


def _kde_density(values, grid) -> np.ndarray:
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(np.asarray(grid, float))
    std = float(np.nanstd(values))
    if std <= 0:
        return np.zeros_like(np.asarray(grid, float))
    bw = 1.06 * std * values.size ** (-0.2)
    grid = np.asarray(grid, float)
    z = (grid[:, None] - values[None, :]) / bw
    return np.exp(-0.5 * z * z).sum(axis=1) / (values.size * bw * np.sqrt(2 * np.pi))


def _kde_overlay(ax, groups: dict[str, np.ndarray], ctx) -> None:
    all_values = np.concatenate([np.asarray(v, float).reshape(-1)
                                 for v in groups.values()])
    all_values = all_values[np.isfinite(all_values)]
    if all_values.size < 2:
        return
    grid = np.linspace(float(all_values.min()), float(all_values.max()), 240)
    for index, (name, values) in enumerate(groups.items()):
        ax.plot(grid, _kde_density(values, grid),
                color=studio._series(ctx)[index % len(studio._series(ctx))],
                lw=1.2, label=str(name))


def _matrix(arrays: dict):
    values = np.asarray(arrays["matrix"], float)
    row_values = arrays.get("rows")
    column_values = arrays.get("columns")
    if row_values is None:
        row_values = arrays.get("variables")
    if column_values is None:
        column_values = arrays.get("variables")
    rows = _as_str(row_values)
    columns = _as_str(column_values)
    if len(rows) != values.shape[0]:
        rows = [f"r{i + 1}" for i in range(values.shape[0])]
    if len(columns) != values.shape[1]:
        columns = [f"c{i + 1}" for i in range(values.shape[1])]
    return values, rows, columns


def _mark_label(mark: dict, key: str) -> str | None:
    labels = mark.get("labels") if isinstance(mark.get("labels"), dict) else {}
    return labels.get(key) or None


def _mark_unit(mark: dict, key: str) -> str | None:
    units = mark.get("units") if isinstance(mark.get("units"), dict) else {}
    return units.get(key) or None


def _light_3d(ax) -> None:
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor((0.975, 0.980, 0.988, 0.94))
        axis.pane.set_edgecolor("#E2E8F0")
        axis.pane.set_linewidth(0.6)
        axis._axinfo["grid"].update({"color": mcolors.to_rgba("#DDE3EA"),
                                     "linewidth": 0.6, "linestyle": "-"})
        axis.line.set_color("#94A3B8")
        axis.line.set_linewidth(0.6)
    ax.tick_params(axis="both", colors="#1F2937", width=0.6, pad=0.5)
    ax.zaxis.set_rotate_label(False)


def _bars3d(ax, arrays: dict, ctx, *, groups=None, mark=None) -> None:
    mark = mark or {}
    values, rows, columns = _matrix(arrays)
    if values.ndim != 2:
        raise SynthesisError("bars3d 需要二维矩阵")
    if not np.all(np.isfinite(values)):
        raise SynthesisError("bars3d 的矩阵含非有限值")
    n_rows, n_cols = values.shape
    xpos, ypos = np.meshgrid(np.arange(n_cols) + 0.12,
                             np.arange(n_rows) + 0.14)
    xpos, ypos = xpos.ravel(), ypos.ravel()
    heights = values.ravel()
    group_values = None
    if groups is not None:
        group_values = np.asarray(_value(groups), float)
        if group_values.shape != values.shape:
            raise SynthesisError("bars3d_grouped 的 groups 形状不匹配")
        group_values = group_values.ravel()
        ids = sorted({int(item) for item in group_values
                      if np.isfinite(item)})
        if not ids or ids[0] < 0:
            raise SynthesisError("bars3d_grouped 的 groups 必须是非负整数")
        palette = studio._series(ctx)
        face = [palette[int(item) % len(palette)] for item in group_values]
    else:
        finite = heights[np.isfinite(heights)]
        lo, hi = float(finite.min()), float(finite.max())
        if hi <= lo:
            hi = lo + 1.0
        norm = mcolors.Normalize(vmin=lo, vmax=hi)
        face = mcolors.LinearSegmentedColormap.from_list(
            "synth_bars3d", matplotlib.colormaps["viridis"](
                np.linspace(0.12, 0.88, 256)))(norm(heights))
    ax.view_init(elev=28, azim=-60)
    ax.set_box_aspect((1.55, 1.0, 0.95), zoom=0.90)
    ax.bar3d(xpos, ypos, np.zeros_like(xpos), 0.62, 0.58, heights,
             color=face, edgecolor="#475569", linewidth=0.28,
             shade=True, zsort="average")
    ax.set_xlim(-0.15, n_cols + 0.15)
    ax.set_ylim(-0.15, n_rows + 0.15)
    z_lo = min(0.0, float(np.nanmin(values)))
    z_hi = max(0.0, float(np.nanmax(values)))
    ax.set_zlim(z_lo, z_hi * 1.04 if z_hi > z_lo else z_lo + 1.0)
    ax.set_xticks(np.arange(n_cols) + 0.5, columns, rotation=0)
    ax.set_yticks(np.arange(n_rows) + 0.5, rows, rotation=0)
    ax.zaxis.set_major_locator(MaxNLocator(5))
    ax.set_xlabel(_axis_label(_mark_label(mark, "x") or "columns",
                              _mark_unit(mark, "x"), ctx), labelpad=9)
    ax.set_ylabel(_axis_label(_mark_label(mark, "y") or "rows",
                              _mark_unit(mark, "y"), ctx), labelpad=9)
    ax.set_zlabel(_axis_label(_mark_label(mark, "z") or "value",
                              _mark_unit(mark, "z"), ctx),
                  rotation=90, labelpad=9)
    _light_3d(ax)
    if group_values is not None:
        handles = [Patch(facecolor=palette[int(item) % len(palette)],
                         edgecolor="#475569", linewidth=0.5,
                         label=f"{ctx.L('group')} {int(item) + 1}")
                   for item in ids]
        ax.legend(handles=handles, loc="upper right", frameon=True,
                  facecolor="white", edgecolor="#334155", framealpha=1.0,
                  fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.8))


def _density_contour(fig, ax, points, ctx, *, mark=None) -> None:
    points = np.asarray(points, float)
    if points.ndim != 2 or points.shape[1] != 2:
        raise SynthesisError("density_contour 的 points 必须是 (N, 2)")
    points = points[np.all(np.isfinite(points), axis=1)]
    if points.shape[0] < 3:
        raise SynthesisError("density_contour 至少需要 3 个有效点")
    std = np.maximum(points.std(axis=0, ddof=1), 1e-9)
    bandwidth = np.maximum(std * points.shape[0] ** (-1.0 / 6.0), std * 0.18)
    lo, hi = points.min(axis=0), points.max(axis=0)
    span = np.where(hi - lo > 0.0, hi - lo, 1.0)
    lo, hi = lo - 0.6 * span, hi + 0.6 * span
    n = 80
    xs = np.linspace(lo[0], hi[0], n)
    ys = np.linspace(lo[1], hi[1], n)
    grid_x, grid_y = np.meshgrid(xs, ys)
    density = np.zeros_like(grid_x)
    for px, py in points:
        density += np.exp(-0.5 * (((grid_x - px) / bandwidth[0]) ** 2
                                  + ((grid_y - py) / bandwidth[1]) ** 2))
    density /= points.shape[0] * 2.0 * np.pi * bandwidth[0] * bandwidth[1]
    peak = float(density.max())
    if peak <= 0:
        raise SynthesisError("density_contour 的密度场全为零")
    fractions = np.asarray([0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 1.0])
    levels = fractions * peak
    levels[-1] = peak * (1.0 + 1e-6)
    colors = matplotlib.colormaps["YlOrRd"](np.linspace(0.15, 0.92, len(levels) - 1))
    filled = ax.contourf(grid_x, grid_y, density, levels=levels, colors=colors,
                         antialiased=False, zorder=1)
    ax.contour(grid_x, grid_y, density, levels=levels[:-1], colors="#7C2D12",
               linewidths=0.6, alpha=0.65, zorder=2)
    row, col = np.unravel_index(int(np.argmax(density)), density.shape)
    ax.scatter([xs[col]], [ys[row]], s=26, marker="*", facecolor="white",
               edgecolor="#B45309", linewidth=0.7, zorder=5)
    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.set_xlabel(_axis_label(_mark_label(mark, "x") or "x",
                              _mark_unit(mark, "x"), ctx))
    ax.set_ylabel(_axis_label(_mark_label(mark, "y") or "value",
                              _mark_unit(mark, "y"), ctx))
    studio.clean(ax, grid=None)
    fig.colorbar(filled, ax=ax, label=ctx.L("density"), shrink=0.86)


def _circular_grouped(ax, arrays: dict, ctx) -> None:
    group = np.asarray(arrays["group"]).reshape(-1)
    label = np.asarray(arrays["label"]).reshape(-1)
    value = np.asarray(arrays["value"], float).reshape(-1)
    groups = list(dict.fromkeys(str(item) for item in group))
    names = list(dict.fromkeys(str(item) for item in label))
    if not groups or not names:
        raise SynthesisError("circular_bars 分组数据为空")
    angles = np.linspace(0, 2 * np.pi, len(names), endpoint=False)
    width = (2 * np.pi / max(len(names), 1)) * 0.82 / max(len(groups), 1)
    palette = studio._series(ctx)
    peak = 0.0
    for g_index, name in enumerate(groups):
        for index, category in enumerate(names):
            mask = (group == name) & (label == category)
            if not np.any(mask):
                continue
            height = abs(float(np.nanmean(value[mask])))
            if not np.isfinite(height):
                continue
            theta = angles[index] + (g_index - (len(groups) - 1) / 2) * width
            ax.bar(theta, height, width=width * 0.9,
                   color=palette[g_index % len(palette)], linewidth=0)
            peak = max(peak, height)
    ax.set_xticks(angles, [str(item)[:10] for item in names])
    for tick, angle in zip(ax.get_xticklabels(), angles):
        tick.set_rotation(np.degrees(angle))
        tick.set_ha("center")
        tick.set_va("center")
    ax.tick_params(axis="x", pad=2,
                   labelsize=max(6.0, matplotlib.rcParams["xtick.labelsize"] * 0.72))
    ax.set_ylim(0, peak * 1.18 if peak > 0 else 1.0)
    handles = [Patch(facecolor=palette[index % len(palette)],
                     edgecolor="none", label=name)
               for index, name in enumerate(groups)]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.16, 1.12),
              frameon=False,
              fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.8))


def _draw_schematic(ax, mark: dict, ctx) -> None:
    kind = str(mark.get("kind") or "")
    params = mark.get("params") or {}
    if kind == "scene":
        from geom_design import audit_spec
        from scene_compiler import compile_scene
        width_mm = getattr(ctx, "width_mm", None)
        spec = compile_scene(params, width_mm=width_mm)
        issues = audit_spec(spec, width_mm=width_mm)
        if issues:
            mark["_design_issues"] = issues
        studio.geom_panel(ax, spec, ctx)
        return
    radial = {
        "radial_control_volumes": studio.radial_control_volumes,
        "radial_fv_strip": studio.radial_fv_strip,
        "radial_fv_pair": studio.radial_fv_pair,
        "cylinder_radial_pair": studio.cylinder_radial_pair,
    }
    if kind in radial:
        allowed = {"radius", "length", "n_rings", "n_cells", "labels",
                   "n_actual", "n_display", "schematic", "label_annotations",
                   "title", "font_scale", "show_flux", "show_env"}
        if kind == "cylinder_radial_pair":
            allowed -= {"n_actual", "n_display", "schematic", "label_annotations"}
        radial[kind](ax, ctx, **{key: value for key, value in params.items()
                                 if key in allowed})
        return
    if kind in {"region_overlap", "coverage_layout", "sector_region",
                "route_map", "geometry_construction"}:
        studio.geom_panel(ax, params, ctx)
        return
    if kind == "axonometric_sketch":
        studio.axonometric_panel(ax, params, ctx)
        return
    if kind == "process_steps":
        steps = params.get("steps") or []
        cols = int(params.get("cols", 3))
        rows = (len(steps) + cols - 1) // cols
        gutter = 0.02
        ax.axis("off")
        for index, step in enumerate(steps):
            row, col = divmod(index, cols)
            sub = ax.inset_axes([col / cols + 0.01,
                                 1 - (row + 1) / rows + 0.01,
                                 1 / cols - gutter, 1 / rows - gutter])
            studio.geom_panel(sub, step.get("spec") or {}, ctx)
            if step.get("label"):
                sub.text(0.02, 0.98, str(step["label"]),
                         transform=sub.transAxes, ha="left", va="top",
                         fontsize=matplotlib.rcParams["font.size"] * 0.85)
            if col == cols - 1 and index + 1 < len(steps):
                # Route the row wrap through the gutter between rows; the
                # cell edges are occupied by tick/label glyph bands.
                y = 1.0 - (row + 1) / rows
                if cols == 1:
                    start = (0.5, y + gutter / 2.0)
                    end = (0.5, y - gutter / 2.0)
                    scale = 6
                else:
                    margin = gutter * 0.18
                    start = (1.0 - 0.01 - margin, y)
                    end = (0.01 + margin, y)
                    scale = 7
                ax.add_patch(FancyArrowPatch(
                    start, end, transform=ax.transAxes, arrowstyle="-|>",
                    mutation_scale=scale,
                    color=studio._semantic(ctx, "muted"), lw=0.8,
                    shrinkA=0, shrinkB=0, zorder=2))
        return
    if kind == "graph_count":
        groups = params.get("groups") or []
        if not groups:
            return
        ink = studio._semantic(ctx, "ink")
        muted = studio._semantic(ctx, "muted")
        accent = studio._series(ctx)[0]
        count = len(groups)
        cell = 3.4 / count
        for index, group in enumerate(groups):
            nodes = group.get("nodes") or []
            if not nodes:
                continue
            keys = [node.get("id", position)
                    for position, node in enumerate(nodes)]
            lookup = {key: position for position, key in enumerate(keys)}
            xs = [float(node.get("x", 0.0)) for node in nodes]
            ys = [float(node.get("y", 0.0)) for node in nodes]
            span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
            scale = 0.40 * cell / span
            cx = cell * (index + 0.5)
            cy = 0.95
            ox = (min(xs) + max(xs)) / 2.0
            oy = (min(ys) + max(ys)) / 2.0
            pos = [(cx + (x - ox) * scale, cy + (y - oy) * scale)
                   for x, y in zip(xs, ys)]
            for edge in group.get("edges") or []:
                if isinstance(edge, dict):
                    a = edge.get("from", edge.get("a"))
                    b = edge.get("to", edge.get("b"))
                else:
                    a, b = edge[0], edge[1]
                left, right = lookup.get(a), lookup.get(b)
                if left is None or right is None:
                    continue
                ax.plot([pos[left][0], pos[right][0]],
                        [pos[left][1], pos[right][1]],
                        color=muted, lw=1.0, ls="-", zorder=1,
                        solid_capstyle="round")
            for node, (px, py) in zip(nodes, pos):
                filled = bool(node.get("filled")
                              or node.get("state") == "filled")
                ax.scatter([px], [py], s=92,
                           facecolor=accent if filled else "white",
                           edgecolor=accent, linewidth=1.1, zorder=3)
                if node.get("label"):
                    ax.text(px, py - 0.12, str(node["label"]),
                            ha="center", va="top", fontsize=7.0,
                            color=ink, zorder=4)
            if group.get("caption"):
                ax.text(cx, 0.42, str(group["caption"]), ha="center",
                        va="top", fontsize=7.0, color=ink, linespacing=1.3)
        if params.get("summary"):
            ax.text(1.7, 0.02, str(params["summary"]), ha="center",
                    va="bottom", fontsize=7.4, color=ink)
        ax.set_xlim(0.0, 3.4)
        ax.set_ylim(-0.12, 1.38)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
        return
    ink = "#1F2937"
    line = "#475569"
    accent = studio._series(ctx)[0]
    warn = "#B45309"
    ax.set_xlim(0, 4)
    ax.set_ylim(0, 3)
    ax.set_aspect("equal")
    ax.axis("off")
    if kind in {"incline", "block"}:
        angle = float(params.get("angle") or 0.0)
        if kind == "incline":
            rad = np.deg2rad(angle)
            ax.plot([0, 4, 4, 0], [0, 0, 4 * np.tan(rad), 0],
                    color=line, lw=1.4)
            bx, by = 2.2, 2.2 * np.tan(rad)
            ax.add_patch(Rectangle((bx, by), 0.55, 0.28, angle=angle,
                                   facecolor="#DBEAFE", edgecolor=ink, lw=0.9))
            ax.add_patch(Arc((0, 0), 1.2, 1.2, theta1=0, theta2=angle,
                             color=warn, lw=1.0))
            ax.text(0.7, 0.12, f"{angle:g}°", color=warn, fontsize=8)
            ax.annotate(str(params.get("mass_label") or "m"), (bx + 0.2, by + 0.35),
                        color=ink, fontsize=9)
            ax.annotate("", xy=(bx + 0.2, by - 0.45), xytext=(bx + 0.2, by + 0.15),
                        arrowprops={"arrowstyle": "->", "color": warn, "lw": 1.1})
            ax.text(bx + 0.3, by - 0.55, "mg", color=warn, fontsize=8)
        else:
            ax.set_ylim(-0.6, 3.0)
            ax.plot([0, 4], [0.35, 0.35], color=line, lw=1.6)
            ax.add_patch(Rectangle((1.55, 0.35), 0.9, 0.55,
                                   facecolor="#DBEAFE", edgecolor=ink, lw=0.9))
            ax.annotate("", xy=(2.0, 1.35), xytext=(2.0, 0.92),
                        arrowprops={"arrowstyle": "->", "color": accent, "lw": 1.1})
            ax.text(2.05, 1.4, "N", color=accent, fontsize=8)
            ax.annotate("", xy=(2.0, -0.25), xytext=(2.0, 0.33),
                        arrowprops={"arrowstyle": "->", "color": warn, "lw": 1.1})
            ax.text(2.05, -0.35, "mg", color=warn, fontsize=8)
            ax.annotate("", xy=(0.9, 0.62), xytext=(1.5, 0.62),
                        arrowprops={"arrowstyle": "->", "color": accent, "lw": 1.1})
            ax.text(0.55, 0.68, "f", color=accent, fontsize=8)
            ax.text(2.0, 0.55, str(params.get("mass_label") or "m"),
                    ha="center", color=ink, fontsize=9)
        return
    if kind == "pulley":
        ax.plot([0.6, 3.4], [2.7, 2.7], color=line, lw=1.6)
        ax.add_patch(Circle((2.0, 2.25), 0.38, facecolor="white",
                            edgecolor=ink, lw=1.1))
        ax.plot([1.62, 1.62], [2.25, 1.2], color=line, lw=1.0)
        ax.plot([2.38, 2.38], [2.25, 1.2], color=line, lw=1.0)
        ax.add_patch(Rectangle((1.35, 0.65), 0.55, 0.55,
                               facecolor="#DBEAFE", edgecolor=ink, lw=0.9))
        ax.add_patch(Rectangle((2.1, 0.65), 0.55, 0.55,
                               facecolor="#FDE68A", edgecolor=ink, lw=0.9))
        ax.text(1.62, 1.32, str(params.get("fixed_label") or ctx.L("fixed_end")),
                ha="center", fontsize=8)
        ax.text(2.38, 0.45, str(params.get("movable_label") or "m"),
                ha="center", fontsize=8)
        return
    if kind == "cylinder_section":
        R = float(params.get("R") or 1.0)
        r = float(params.get("r") or 0.6)
        L = float(params.get("L") or 2.0)
        scale = 2.6 / max(L, 1.0)
        width, height = L * scale, 2 * R * scale
        x0, y0 = (4 - width) / 2, 1.5 - height / 2
        ax.add_patch(Rectangle((x0, y0), width, height,
                               facecolor="#EFF6FF", edgecolor=ink, lw=1.2))
        ax.add_patch(Rectangle((x0, y0 + (R - r) * scale), width,
                               2 * r * scale, facecolor="white",
                               edgecolor=line, lw=0.9, linestyle="--"))
        ax.annotate("", xy=(x0 + width, y0 + height / 2),
                    xytext=(x0, y0 + height / 2),
                    arrowprops={"arrowstyle": "<->", "color": accent, "lw": 0.9})
        ax.text(x0 + width / 2, y0 - 0.22, f"L: {L:g}", ha="center",
                color=accent, fontsize=8)
        ax.annotate("", xy=(x0 + width / 2, y0 + height),
                    xytext=(x0 + width / 2, y0 + height / 2),
                    arrowprops={"arrowstyle": "<->", "color": warn, "lw": 0.9})
        ax.text(x0 + width / 2 + 0.08, y0 + height * 0.72,
                f"R: {R:g}", color=warn, fontsize=8)
        ax.text(x0 + width / 2 + 0.08, y0 + height * 0.38,
                f"r: {r:g}", color=line, fontsize=8)
        return
    if kind == "force_diagram":
        ax.add_patch(Circle((2.0, 1.5), 0.42, facecolor="#DBEAFE",
                            edgecolor=ink, lw=1.0))
        ax.text(2.0, 1.5, str(params.get("body_label") or "m"),
                ha="center", va="center", fontsize=9)
        labels = params.get("force_labels") or ["F1", "F2"]
        for index, label in enumerate(labels[:6]):
            angle = 2 * np.pi * index / max(len(labels), 1)
            dx, dy = 0.95 * np.cos(angle), 0.95 * np.sin(angle)
            ax.annotate("", xy=(2.0 + dx, 1.5 + dy),
                        xytext=(2.0 + 0.42 * np.cos(angle),
                                1.5 + 0.42 * np.sin(angle)),
                        arrowprops={"arrowstyle": "->", "color": accent, "lw": 1.1})
            ax.text(2.0 + dx * 1.08, 1.5 + dy * 1.08, str(label),
                    color=accent, fontsize=8, ha="center", va="center")
        return
    if kind == "flange":
        R = float(params.get("R") or 2.0)
        r = float(params.get("r") or 0.8)
        rb = float(params.get("r_bolt") or 1.4)
        rh = float(params.get("r_hole") or 0.18)
        n = int(params.get("n_bolt") or 8)
        scale = 1.25 / max(R, 1e-9)
        cx, cy = 2.0, 1.5
        ax.add_patch(Circle((cx, cy), R * scale, facecolor="#EFF6FF",
                            edgecolor=ink, lw=1.2))
        ax.add_patch(Circle((cx, cy), r * scale, facecolor="white",
                            edgecolor=line, lw=0.9, linestyle="--"))
        ax.add_patch(Circle((cx, cy), rb * scale, facecolor="none",
                            edgecolor=accent, lw=0.8, linestyle=":"))
        for index in range(n):
            angle = 2 * np.pi * index / max(n, 1)
            ax.add_patch(Circle((cx + rb * scale * np.cos(angle),
                                 cy + rb * scale * np.sin(angle)),
                                rh * scale, facecolor="white",
                                edgecolor=ink, lw=0.7))
        ax.annotate("", xy=(cx + R * scale, cy), xytext=(cx, cy),
                    arrowprops={"arrowstyle": "<->", "color": warn, "lw": 0.9})
        ax.text(cx + R * scale * 0.55, cy + 0.08, f"R: {R:g}",
                color=warn, fontsize=8)
        ax.text(cx + 0.05, cy + r * scale + 0.08, f"r: {r:g}",
                color=line, fontsize=8)
        return
    if kind == "concentric":
        radii = [float(v) for v in params.get("radii") or [2.0, 1.5, 1.0]]
        labels = params.get("labels") or []
        scale = 1.25 / max(radii or [1.0])
        for index, radius in enumerate(radii):
            ax.add_patch(Circle((2.0, 1.5), radius * scale, facecolor="none",
                                edgecolor=ink if index == 0 else line,
                                lw=1.1 - 0.15 * index))
            if index < len(labels):
                side = 1 if index % 2 == 0 else -1
                ax.text(2.0 + side * radius * scale * 0.72,
                        1.5 + side * 0.18, str(labels[index]),
                        fontsize=8, color=ink,
                        ha="left" if side > 0 else "right")
        return
    if kind == "nozzle":
        r_in = float(params.get("r_in") or 1.1)
        r_throat = float(params.get("r_throat") or 0.55)
        r_exit = float(params.get("r_exit") or 1.5)
        L = float(params.get("L") or 3.0)
        scale = 2.8 / max(L, 1.0)
        x0, x1, x2 = 0.6, 0.6 + L * scale * 0.45, 0.6 + L * scale
        top = np.array([[x0, 1.5 + r_in * 0.7], [x1, 1.5 + r_throat * 0.7],
                        [x2, 1.5 + r_exit * 0.7]])
        bottom = top.copy()
        bottom[:, 1] = 1.5 - (top[:, 1] - 1.5)
        ax.plot(top[:, 0], top[:, 1], color=ink, lw=1.3)
        ax.plot(bottom[:, 0], bottom[:, 1], color=ink, lw=1.3)
        ax.plot([x0, x2], [1.5, 1.5], color=line, lw=0.8, linestyle="--")
        ax.annotate("", xy=(x2, 1.5 + r_exit * 0.7),
                    xytext=(x2, 1.5),
                    arrowprops={"arrowstyle": "<->", "color": warn, "lw": 0.8})
        ax.text(x2 + 0.05, 1.5 + r_exit * 0.35, f"R_exit: {r_exit:g}",
                color=warn, fontsize=8)
        ax.text(x1, 3.0 - r_throat * 0.7 - 0.22, f"r_throat: {r_throat:g}",
                ha="center", color=line, fontsize=8)
        return
    if kind == "quarter_sphere":
        R = float(params.get("R") or 2.0)
        scale = 1.25 / max(R, 1e-9)
        ax.add_patch(Arc((2.0, 1.5), 2 * R * scale, 2 * R * scale,
                         theta1=0, theta2=90, color=ink, lw=1.4))
        ax.plot([2.0, 2.0 + R * scale], [1.5, 1.5], color=ink, lw=1.1)
        ax.plot([2.0, 2.0], [1.5, 1.5 + R * scale], color=ink, lw=1.1)
        ax.plot([2.0, 2.0 + R * scale * np.cos(np.pi / 4)],
                [1.5, 1.5 + R * scale * np.sin(np.pi / 4)],
                color=line, lw=0.8, linestyle="--")
        ax.text(2.0 + R * scale * 0.62, 1.5 + 0.06, f"R: {R:g}",
                color=warn, fontsize=8)
        return
    if kind == "spring":
        ax.plot([1.2, 2.8], [2.75, 2.75], color=line, lw=1.6)
        xs = np.linspace(1.55, 2.45, 9)
        ys = [2.7, 2.45, 2.7, 2.45, 2.7, 2.45, 2.7, 2.45, 2.7]
        ax.plot(xs, ys, color=accent, lw=1.2)
        ax.add_patch(Rectangle((1.65, 1.15), 0.7, 0.45,
                               facecolor="#DBEAFE", edgecolor=ink, lw=1.0))
        ax.text(2.0, 1.37, str(params.get("mass_label") or "m"),
                ha="center", va="center", fontsize=9)
        ax.text(2.55, 2.55, str(params.get("spring_label") or "k"),
                color=accent, fontsize=8)
        return
    if kind == "connected_blocks":
        labels = params.get("mass_labels") or ["A", "B"]
        ax.plot([0.2, 3.8], [0.5, 0.5], color=line, lw=1.6)
        ax.add_patch(Rectangle((0.75, 0.5), 0.85, 0.55,
                               facecolor="#DBEAFE", edgecolor=ink, lw=1.0))
        ax.add_patch(Rectangle((2.4, 0.5), 0.85, 0.75,
                               facecolor="#FDE68A", edgecolor=ink, lw=1.0))
        ax.plot([1.6, 2.4], [0.78, 0.78], color=line, lw=1.0)
        ax.text(1.17, 0.78, str(labels[0]), ha="center", va="center", fontsize=9)
        ax.text(2.82, 0.88, str(labels[1]), ha="center", va="center", fontsize=9)
        ax.annotate("", xy=(3.7, 0.78), xytext=(3.25, 0.78),
                    arrowprops={"arrowstyle": "->", "color": accent, "lw": 1.1})
        ax.text(3.35, 0.88, str(params.get("force_label") or "F"),
                color=accent, fontsize=8)
        return
    if kind == "cart":
        ax.plot([0.2, 3.8], [0.55, 0.55], color=line, lw=1.6)
        ax.add_patch(Rectangle((1.1, 0.72), 1.4, 0.58,
                               facecolor="#DBEAFE", edgecolor=ink, lw=1.0))
        for cx in (1.38, 2.22):
            ax.add_patch(Circle((cx, 0.62), 0.15, facecolor="white",
                                edgecolor=ink, lw=0.9))
        ax.plot([1.8, 1.8], [1.30, 1.85], color=line, lw=0.9)
        if params.get("show_flag", True):
            ax.add_patch(Polygon([[1.8, 1.8], [2.25, 1.72], [1.8, 1.62]],
                                 closed=True, facecolor="#FCA5A5",
                                 edgecolor=ink, lw=0.6))
        ax.annotate("", xy=(3.35, 1.0), xytext=(2.6, 1.0),
                    arrowprops={"arrowstyle": "->", "color": accent, "lw": 1.1})
        ax.text(2.9, 1.12, str(params.get("velocity_label") or "v"),
                color=accent, fontsize=8, ha="center")
        return
    if kind == "three_force":
        angle = float(params.get("angle") or 35.0)
        ax.plot([0.6, 3.4], [2.8, 2.8], color=line, lw=1.6)
        ax.plot([1.1, 2.0], [2.8, 1.55], color=line, lw=0.9)
        ax.plot([2.9, 2.0], [2.8, 1.55], color=line, lw=0.9)
        ax.add_patch(Circle((2.0, 1.5), 0.08, facecolor=ink, edgecolor=ink))
        ax.plot([2.0, 2.0], [1.42, 1.03], color=line, lw=0.9)
        ax.add_patch(Rectangle((1.72, 0.55), 0.56, 0.48,
                               facecolor="#DBEAFE", edgecolor=ink, lw=1.0))
        ax.text(2.0, 0.79, str(params.get("mass_label") or "m"),
                ha="center", va="center", fontsize=9)
        ax.add_patch(Arc((2.0, 1.5), 0.9, 0.9, theta1=90, theta2=90 + angle,
                         color=warn, lw=0.9))
        ax.text(2.35, 1.72, f"{angle:g}°", color=warn, fontsize=8)
        return
    if kind == "polar_rose":
        a = float(params.get("a") or 1.0)
        petals = max(1, int(params.get("petals") or 4))
        theta = np.linspace(0, 2 * np.pi, 720)
        radius = np.abs(a * np.cos(petals * theta / 2)) if petals % 2 else             np.abs(a * np.cos(petals * theta))
        scale = 1.2 / max(float(radius.max()), 1e-9)
        ax.plot(2.0 + radius * scale * np.cos(theta),
                1.5 + radius * scale * np.sin(theta), color=accent, lw=1.5)
        ax.axhline(1.5, color=line, lw=0.4, alpha=0.5)
        ax.axvline(2.0, color=line, lw=0.4, alpha=0.5)
        return
    if kind == "cycloid":
        r = float(params.get("r") or 1.0)
        periods = max(1, int(params.get("periods") or 1))
        t = np.linspace(0, 2 * np.pi * periods, 720)
        scale = 1.0 / max(r, 1e-9)
        x = 0.4 + r * (t - np.sin(t)) * scale
        y = 0.45 + r * (1 - np.cos(t)) * scale
        if x.max() > 3.8:
            x = 0.4 + (x - x.min()) * (3.4 / (x.max() - x.min()))
        ax.plot(x, y, color=accent, lw=1.5)
        ax.plot([x.min(), x.max()], [0.45, 0.45], color=line, lw=0.8,
                ls="--", alpha=0.6)
        ax.add_patch(Circle((x[0], y[0] + r * scale * 0.0), r * scale * 0.18,
                            facecolor="none", edgecolor=ink, lw=0.8))
        return
    if kind == "conic_panels":
        names = params.get("kinds") or ["ellipse", "parabola", "hyperbola"]
        for index, name in enumerate(names[:3]):
            cx = 0.8 + index * 1.2
            if name == "ellipse":
                t = np.linspace(0, 2 * np.pi, 240)
                ax.plot(cx + 0.45 * np.cos(t), 1.6 + 0.28 * np.sin(t),
                        color=accent, lw=1.2)
            elif name == "parabola":
                xx = np.linspace(-0.45, 0.45, 120)
                ax.plot(cx + xx, 1.3 + 1.6 * xx ** 2, color=accent, lw=1.2)
            else:
                t = np.linspace(-0.9, 0.9, 160)
                ax.plot(cx + 0.35 * np.cosh(t) * 0.5,
                        1.6 + 0.35 * np.sinh(t), color=accent, lw=1.2)
                ax.plot(cx - 0.35 * np.cosh(t) * 0.5,
                        1.6 + 0.35 * np.sinh(t), color=accent, lw=1.2)
            ax.text(cx, 0.55, str(name), ha="center", fontsize=8, color=ink)
        return
    if kind == "conic_section":
        ax.plot([1.2, 2.0, 2.8], [0.5, 2.6, 0.5], color=line, lw=1.3)
        ax.plot([1.2, 2.0, 2.8], [2.6, 0.5, 2.6], color=line, lw=1.3)
        ax.plot([1.1, 2.9], [1.9, 1.35], color=warn, lw=1.4)
        t = np.linspace(0, 2 * np.pi, 200)
        ax.plot(2.0 + 0.55 * np.cos(t), 1.62 + 0.16 * np.sin(t),
                color=accent, lw=1.2)
        ax.text(2.05, 1.62, str(params.get("section") or "ellipse"),
                color=accent, fontsize=8)
        return
    if kind == "entity_graph":
        entities = params.get("entities") or ["A", "B", "C"]
        relations = params.get("relations") or []
        points = [(2.0, 2.4), (1.1, 1.0), (2.9, 1.0)]
        for index, (label, (x, y)) in enumerate(zip(entities, points)):
            ax.add_patch(Rectangle((x - 0.38, y - 0.18), 0.76, 0.36,
                                   facecolor="#EFF6FF", edgecolor=ink, lw=0.9))
            ax.text(x, y, str(label), ha="center", va="center", fontsize=8)
        pairs = [(0, 1), (1, 2), (2, 0)]
        for index, (left, right) in enumerate(pairs[:len(relations) or 3]):
            ax.annotate("", xy=points[right], xytext=points[left],
                        arrowprops={"arrowstyle": "->", "color": accent,
                                    "lw": 1.0, "shrinkA": 16, "shrinkB": 16})
            if index < len(relations):
                mx = (points[left][0] + points[right][0]) / 2
                my = (points[left][1] + points[right][1]) / 2
                ax.text(mx, my, str(relations[index]), color=accent,
                        fontsize=7, ha="center")
        return
    if kind == "cylinder_assembly":
        R1 = float(params.get("R1") or 1.8)
        R2 = float(params.get("R2") or 1.1)
        L1 = float(params.get("L1") or 1.4)
        L2 = float(params.get("L2") or 1.2)
        scale = 2.4 / max(L1 + L2, 1e-9)
        x0, y0 = 0.8, 1.5
        ax.add_patch(Rectangle((x0, y0 - R1 * 0.55), L1 * scale,
                               2 * R1 * 0.55, facecolor="#EFF6FF",
                               edgecolor=ink, lw=1.0))
        ax.add_patch(Rectangle((x0 + L1 * scale, y0 - R2 * 0.55),
                               L2 * scale, 2 * R2 * 0.55,
                               facecolor="#FDE68A", edgecolor=ink, lw=1.0))
        ax.annotate("", xy=(x0 + (L1 + L2) * scale, y0 - R1 * 0.55 - 0.18),
                    xytext=(x0, y0 - R1 * 0.55 - 0.18),
                    arrowprops={"arrowstyle": "<->", "color": accent, "lw": 0.9})
        ax.text(x0 + (L1 + L2) * scale / 2, y0 - R1 * 0.55 - 0.38,
                f"L: {L1 + L2:g}", ha="center", color=accent, fontsize=8)
        ax.text(x0 + L1 * scale / 2, y0 + R1 * 0.55 + 0.08,
                f"R1: {R1:g}", ha="center", color=warn, fontsize=8)
        ax.text(x0 + L1 * scale + L2 * scale / 2, y0 - R2 * 0.55 - 0.08,
                f"R2: {R2:g}", ha="center", color=warn, fontsize=8)
        return
    if kind == "radial_cylinder":
        R = float(params.get("R") or 2.0)
        L = float(params.get("L") or 25.0)
        labels = params.get("labels") or ["r", "R", "L"]
        scale = 2.8 / max(L, 1e-9)
        x0, x1 = 0.6, 0.6 + L * scale
        yc, half = 1.5, 0.65
        ax.add_patch(Rectangle((x0, yc - half), x1 - x0, 2 * half,
                               facecolor="#EFF6FF", edgecolor=ink, lw=1.1))
        ax.plot([x0, x1], [yc, yc], color=line, lw=0.7, ls="--")
        for frac in (0.25, 0.55, 0.85):
            xx = x0 + (x1 - x0) * frac
            ax.annotate("", xy=(xx, yc + half), xytext=(xx, yc),
                        arrowprops={"arrowstyle": "<->", "color": accent,
                                    "lw": 0.8})
        ax.annotate("", xy=(x1, yc - half - 0.2), xytext=(x0, yc - half - 0.2),
                    arrowprops={"arrowstyle": "<->", "color": warn, "lw": 0.9})
        ax.text((x0 + x1) / 2, yc - half - 0.4, f"{labels[2]}: {L:g}",
                ha="center", color=warn, fontsize=8)
        ax.text(x0 - 0.12, yc, f"{labels[1]}: {R:g}", color=accent,
                fontsize=8, rotation=90, va="center")
        return
    if kind == "quadric3d":
        fig = ax.figure
        position = ax.get_position()
        ax.set_axis_off()
        ax3 = fig.add_axes(position, projection="3d")
        grid = np.linspace(-1.0, 1.0, 40)
        X, Y = np.meshgrid(grid, grid)
        surface = str(params.get("surface") or "paraboloid")
        if surface == "hyperboloid":
            Z = X ** 2 - Y ** 2
        elif surface == "ellipsoid":
            Z = np.sqrt(np.clip(1 - X ** 2 - Y ** 2, 0, None))
        else:
            Z = X ** 2 + Y ** 2
        ax3.plot_surface(X, Y, Z, cmap=matplotlib.colormaps["coolwarm"],
                         linewidth=0, antialiased=False, alpha=0.9)
        ax3.view_init(elev=26, azim=-60)
        ax3.set_axis_off()
        return
    if kind == "transparent_cylinder":
        R = float(params.get("R") or 2.0)
        r = float(params.get("r") or 1.0)
        L = float(params.get("L") or 25.0)
        scale = 2.8 / max(L, 1e-9)
        x0, x1 = 0.6, 0.6 + L * scale
        yc, half = 1.5, 0.75
        ax.add_patch(Rectangle((x0, yc - half), x1 - x0, 2 * half,
                               facecolor=(0.86, 0.92, 1.0, 0.35),
                               edgecolor=ink, lw=1.1))
        ax.add_patch(Arc((x1, yc), 0.36, 2 * half, theta1=-90, theta2=90,
                         color=ink, lw=1.0))
        ax.add_patch(Arc((x0, yc), 0.36, 2 * half, theta1=90, theta2=270,
                         color=line, lw=0.9, linestyle="--"))
        ax.add_patch(Arc((x0, yc), 0.18, 2 * half * r / R, theta1=90,
                         theta2=270, color=line, lw=0.8, linestyle=":"))
        ax.annotate("", xy=(x1, yc - half - 0.2), xytext=(x0, yc - half - 0.2),
                    arrowprops={"arrowstyle": "<->", "color": accent, "lw": 0.9})
        ax.text((x0 + x1) / 2, yc - half - 0.4, f"L: {L:g}",
                ha="center", color=accent, fontsize=8)
        ax.text(x1 + 0.1, yc + half * 0.6, f"R: {R:g}", color=warn, fontsize=8)
        ax.text(x0 - 0.1, yc + half * 0.6, f"r: {r:g}", color=line, fontsize=8)
        return
    if kind == "oblique_section":
        R = float(params.get("R") or 2.0)
        L = float(params.get("L") or 25.0)
        angle = float(params.get("angle") or 25.0)
        scale = 2.8 / max(L, 1e-9)
        x0, x1 = 0.6, 0.6 + L * scale
        yc, half = 1.5, 0.75
        ax.add_patch(Rectangle((x0, yc - half), x1 - x0, 2 * half,
                               facecolor="#EFF6FF", edgecolor=ink, lw=1.1))
        cut = np.tan(np.deg2rad(angle)) * (x1 - x0) * 0.5
        ax.plot([x0, x1], [yc - cut, yc + cut], color=warn, lw=1.4)
        ax.add_patch(Arc((x0 + (x1 - x0) * 0.45, yc), 0.4, 0.18,
                         theta1=0, theta2=360, color=accent, lw=0.9))
        ax.text(x1 - 0.1, yc + cut + 0.1, f"{ctx.L('oblique_section')} {angle:g}°",
                color=warn, fontsize=8, ha="right")
        return
    if kind == "hollow_cylinder":
        R = float(params.get("R") or 2.0)
        r = float(params.get("r") or 1.2)
        L = float(params.get("L") or 25.0)
        scale = 2.8 / max(L, 1e-9)
        x0, x1 = 0.6, 0.6 + L * scale
        yc = 1.5
        ax.add_patch(Rectangle((x0, yc - R * 0.55), x1 - x0, 2 * R * 0.55,
                               facecolor="#EFF6FF", edgecolor=ink, lw=1.1))
        ax.add_patch(Rectangle((x0, yc - r * 0.55), x1 - x0, 2 * r * 0.55,
                               facecolor="white", edgecolor=line, lw=0.9,
                               linestyle="--"))
        ax.annotate("", xy=(x1, yc - R * 0.55 - 0.2),
                    xytext=(x0, yc - R * 0.55 - 0.2),
                    arrowprops={"arrowstyle": "<->", "color": accent, "lw": 0.9})
        ax.text((x0 + x1) / 2, yc - R * 0.55 - 0.4, f"L: {L:g}",
                ha="center", color=accent, fontsize=8)
        ax.text((x0 + x1) / 2, yc + R * 0.55 + 0.08, f"R: {R:g}",
                ha="center", color=warn, fontsize=8)
        ax.text((x0 + x1) / 2, yc + r * 0.55 + 0.08, f"r: {r:g}",
                ha="center", color=line, fontsize=8)
        return
    if kind in {"sphere_assembly", "quarter_sphere_section"}:
        R = float(params.get("R") or 2.0)
        r = float(params.get("r") or 1.0)
        scale = 1.25 / max(R, 1e-9)
        if kind == "sphere_assembly":
            ax.add_patch(Circle((2.0, 1.5), R * scale, facecolor="#EFF6FF",
                                edgecolor=ink, lw=1.2, alpha=0.85))
            ax.add_patch(Circle((2.0, 1.5), r * scale, facecolor="white",
                                edgecolor=line, lw=0.9, linestyle="--"))
            ax.text(2.0, 1.5 + r * scale + 0.08, f"r: {r:g}",
                    ha="center", color=line, fontsize=8)
        else:
            ax.add_patch(Arc((2.0, 1.5), 2 * R * scale, 2 * R * scale,
                             theta1=0, theta2=90, color=ink, lw=1.4))
            ax.add_patch(Arc((2.0, 1.5), 2 * r * scale, 2 * r * scale,
                             theta1=0, theta2=90, color=line, lw=0.9,
                             linestyle="--"))
            ax.plot([2.0, 2.0 + R * scale], [1.5, 1.5], color=ink, lw=1.0)
            ax.plot([2.0, 2.0], [1.5, 1.5 + R * scale], color=ink, lw=1.0)
        ax.text(2.0 + R * scale * 0.55, 1.5 + 0.08, f"R: {R:g}",
                color=warn, fontsize=8)
        return
    raise SynthesisError(f"未知 schematic kind {kind!r}")


def _draw_groups(ax, arrays: dict, variant: str, ctx, labels=None) -> None:
    if variant == "split_raincloud":
        studio.split_raincloud(ax, _split_groups(arrays), ctx, labels=labels)
        return
    groups = _groups(arrays)
    if not groups:
        raise SynthesisError("groups 为空")
    if variant in {"box", "box_mean_line", "raincloud", "violin", "histogram",
                   "hist_kde", "ridgeline"} \
            and all(len(values) < 4 for values in groups.values()):
        raise SynthesisError("分布变体要求每组至少 4 个观测")
    if variant == "box":
        studio.distribution_box(ax, groups, ctx)
    elif variant == "box_mean_line":
        studio.distribution_box(ax, groups, ctx)
        means = [float(np.nanmean(values)) for values in groups.values()]
        ax.plot(np.arange(1, len(means) + 1), means, color=studio._series(ctx)[0],
                marker="o", ms=3.5, lw=1.1, zorder=5)
    elif variant == "raincloud":
        studio.raincloud_groups(ax, groups, ctx)
    elif variant == "violin":
        studio.distribution_violin(ax, groups, ctx)
    elif variant == "histogram":
        studio.histogram_distribution(ax, groups, ctx)
    elif variant == "hist_kde":
        studio.histogram_distribution(ax, groups, ctx)
        _kde_overlay(ax, groups, ctx)
    elif variant == "ecdf":
        studio.ecdf(ax, groups, ctx)
    elif variant == "ridgeline":
        studio.ridgeline(ax, groups, list(groups), ctx)
    else:
        raise SynthesisError(f"未知 distribution variant {variant!r}")


def _reference(ax, ir: dict, root: Path, cache: dict) -> None:
    binding = (ir.get("bindings") or {}).get("reference")
    if not isinstance(binding, dict):
        return
    if binding.get("kind") == "literal":
        ax.axhline(float(binding["value"]), color="#94A3B8", ls="--", lw=0.9)


def _draw_mark(fig, ax, mark: dict, ir: dict, root: Path, ctx, cache: dict,
               *, projection_ax=None) -> None:
    kind = str(mark.get("type") or "")
    bindings = ir.get("bindings") or {}
    default_bundle = str(ir.get("bundle") or "")
    roles = literal_roles(ir)

    def load(key):
        arrays = materialize(bindings[key], root, default_bundle=default_bundle,
                             cache=cache, literal_role=roles.get(key, "empirical"))
        return _translate_labels(arrays, ctx)

    if kind == "series_line":
        binding = bindings[mark["binding"]]
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        series = {str(name): np.asarray(values, float)
                  for name, values in arrays["series"].items()}
        studio.profile_panel(
            ax, x, series, ctx, legend=len(series) > 1,
            xlabel=_axis_label(binding.get("x"), binding.get("x_unit")),
            ylabel=_axis_label(ctx.L("value"), binding.get("unit")))
        _reference(ax, ir, root, cache)
        return

    if kind == "xy":
        xb = bindings[mark["x"]]
        yb = bindings[mark["y"]]
        x = np.asarray(load(mark["x"])["value"], float)
        y = np.asarray(load(mark["y"])["value"], float)
        xlabel = _axis_label(xb.get("name"), xb.get("unit"))
        ylabel = _axis_label(yb.get("name"), yb.get("unit"))
        if mark.get("mode") == "scatter":
            ax.scatter(x, y, s=10, color=studio._series(ctx)[0],
                       alpha=0.7, linewidth=0)
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            studio.clean(ax)
        elif mark.get("mode") == "path":
            # A phase path is not a profile: x may turn back on itself.
            ax.plot(x, y, color=studio._series(ctx)[0], linewidth=1.2)
            ax.set_xlabel(xlabel)
            ax.set_ylabel(ylabel)
            studio.clean(ax)
        else:
            studio.profile_panel(ax, x, {ylabel: y}, ctx,
                                 xlabel=xlabel, ylabel=ylabel)
        _reference(ax, ir, root, cache)
        return

    if kind == "grid_profiles":
        xb = bindings[mark["x"]]
        yb = bindings[mark["y"]]
        zb = bindings[mark["z"]]
        x = np.asarray(load(mark["x"])["value"], float)
        y = np.asarray(load(mark["y"])["value"], float)
        z = np.asarray(load(mark["z"])["value"], float)
        n = max(2, min(int(mark.get("n") or 4), z.shape[0]))
        picks = sorted(set(np.linspace(0, z.shape[0] - 1, n)
                           .round().astype(int).tolist()))
        series = {f"{float(y[index]):g}": z[index, :] for index in picks}
        studio.profile_panel(
            ax, x, series, ctx, legend=True,
            xlabel=_axis_label(xb.get("name"), xb.get("unit")),
            ylabel=_axis_label(zb.get("name"), zb.get("unit")))
        return

    if kind == "groups":
        binding = bindings[mark["binding"]]
        variant = str(mark.get("variant"))
        _draw_groups(ax, load(mark["binding"]), variant, ctx,
                     labels=mark.get("labels"))
        value_label = _axis_label("metric_value", binding.get("unit"), ctx)
        if variant in {"ridgeline", "raincloud", "split_raincloud",
                       "histogram", "hist_kde", "ecdf"}:
            ax.set_xlabel(value_label)
        else:
            ax.set_ylabel(value_label)
        if variant == "split_raincloud":
            ax.set_xlabel(_axis_label(ctx.L("value"), binding.get("unit")))
            legend = ax.get_legend()
            if legend is not None:
                legend.set_loc("upper right")
        _reference(ax, ir, root, cache)
        return

    if kind in {"bars3d", "bars3d_grouped"}:
        arrays = load(mark["binding"])
        groups = load(mark["groups"]) if kind == "bars3d_grouped" else None
        _bars3d(ax, arrays, ctx, groups=groups, mark=mark)
        return

    if kind == "density_contour":
        points = np.asarray(_value(load(mark["binding"]), "points"), float)
        _density_contour(fig, ax, points, ctx, mark=mark)
        return

    if kind == "field":
        x = np.asarray(_value(load(mark["x"])), float)
        y = np.asarray(_value(load(mark["y"])), float)
        z = np.asarray(_value(load(mark["z"])), float)
        variant = str(mark.get("variant") or "heatmap")
        quantity = str(mark.get("quantity") or "value")
        if variant == "surface3d":
            studio.surface3d_panel(
                ax, x, y, z, ctx, quantity=quantity,
                xlabel=_axis_label(bindings[mark["x"]].get("name"),
                                   bindings[mark["x"]].get("unit"), ctx),
                ylabel=_axis_label(bindings[mark["y"]].get("name"),
                                   bindings[mark["y"]].get("unit"), ctx),
                zlabel=(_axis_label(bindings[mark["z"]].get("name"),
                                    bindings[mark["z"]].get("unit"), ctx)
                        if projection_ax is not None else
                        _compact_axis_label(bindings[mark["z"]].get("name"),
                                            bindings[mark["z"]].get("unit"))),
                colorbar_label=_axis_label(bindings[mark["z"]].get("name"),
                                           bindings[mark["z"]].get("unit"), ctx),
                cmap=mark.get("cmap"), gamma=1.0,
                unit=bindings[mark["z"]].get("unit") or "",
                edgecolor="none", linewidth=0.0, shade=False, antialiased=False,
                view=({"elev": 25, "azim": 45} if projection_ax is not None
                      else {"elev": 30, "azim": -60}),
                projection_ax=projection_ax)
            for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
                axis.set_major_locator(MaxNLocator(5))
            if projection_ax is not None:
                # The 2D projection repeats x/y; keeping both sets of labels
                # in a narrow panel collides with the z axis and tick text.
                ax.set_xlabel("")
                ax.set_ylabel("")
                ax.tick_params(labelsize=max(
                    6.0, matplotlib.rcParams["xtick.labelsize"] * 0.75))
                ax.set_zlabel("")
                fig.text(
                    0.012, 0.52,
                    _axis_label(bindings[mark["z"]].get("name"),
                                bindings[mark["z"]].get("unit"), ctx),
                    rotation=90, va="center", ha="left",
                    fontsize=max(6.5,
                                 matplotlib.rcParams["axes.labelsize"] * 0.80))
                projection_ax.tick_params(labelsize=max(
                    6.0, matplotlib.rcParams["xtick.labelsize"] * 0.78))
                for axis in (projection_ax.xaxis, projection_ax.yaxis):
                    axis.label.set_size(
                        max(6.5, matplotlib.rcParams["axes.labelsize"] * 0.82))
                    axis.labelpad = 2
        elif variant == "moving":
            radius = np.asarray(_value(load(mark["radius"])), float)
            studio.field_moving(
                ax, x, y, z, radius, ctx, quantity=quantity,
                unit=bindings[mark["z"]].get("unit") or "",
                cmap=mark.get("cmap"),
                xlabel=_axis_label(bindings[mark["x"]].get("name"),
                                   bindings[mark["x"]].get("unit"), ctx),
                ylabel=_axis_label(bindings[mark["y"]].get("name"),
                                   bindings[mark["y"]].get("unit"), ctx))
        else:
            level = None
            if mark.get("level") and mark["level"] in bindings:
                level = float(np.asarray(
                    _value(load(mark["level"]))).reshape(-1)[0])
            studio.field_panel(
                ax, x, y, z, ctx, kind=variant, quantity=quantity,
                unit=bindings[mark["z"]].get("unit") or "",
                cmap=mark.get("cmap"),
                level=level, label_lines=False,
                lognorm=bool(mark.get("lognorm")),
                isoline_levels=mark.get("isoline_levels"),
                isoline_labels=bool(mark.get("isoline_labels", True)),
                xlabel=_axis_label(bindings[mark["x"]].get("name"),
                                   bindings[mark["x"]].get("unit"), ctx),
                ylabel=_axis_label(bindings[mark["y"]].get("name"),
                                   bindings[mark["y"]].get("unit"), ctx))
        if mark.get("front") and mark["front"] in bindings:
            front = np.asarray(
                _value(load(mark["front"]), "front"), float)
            if front.ndim == 2 and front.shape[1] == 2 and front.size:
                ax.plot(front[:, 0], front[:, 1], color="#B45309",
                        ls="--", lw=1.3, zorder=6, label=ctx.L("criterion"))
                ax.legend(loc="upper right")
        return

    if kind == "waterfall3d":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        series = {str(name): np.asarray(values, float)
                  for name, values in arrays["series"].items()}
        if not series:
            raise SynthesisError("waterfall3d 没有剖面")
        cols = studio._series(ctx)
        for index, (name, values) in enumerate(series.items()):
            y = np.full(x.size, float(index))
            color = cols[index % len(cols)]
            ax.plot(x, y, values, color=color, lw=1.2, zorder=3)
            polygon = list(zip(x, y, values)) + [
                (float(x[-1]), float(index), float(np.nanmin(values))),
                (float(x[0]), float(index), float(np.nanmin(values))),
            ]
            ax.add_collection3d(Poly3DCollection(
                [polygon], facecolor=color, alpha=0.16, edgecolor="none"))
        binding = bindings[mark["binding"]]
        ax.set_yticks(range(len(series)), list(series))
        ax.set_xlabel(_axis_label(binding.get("x"), binding.get("x_unit"), ctx))
        ax.set_zlabel(_axis_label("value", binding.get("unit"), ctx))
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.zaxis.set_major_locator(MaxNLocator(5))
        ax.tick_params(labelsize=max(
            6.5, matplotlib.rcParams["xtick.labelsize"] * 0.85))
        return

    if kind == "field_groups":
        x = np.asarray(load(mark["x"])["value"], float)
        y = np.asarray(load(mark["y"])["value"], float)
        z = np.asarray(load(mark["z"])["value"], float)
        if mark.get("variant") == "field_split_raincloud":
            studio.field_split_raincloud(ax, x, y, z, ctx)
        else:
            studio.field_raincloud(ax, x, y, z, ctx)
        return

    if kind == "events":
        arrays = load(mark["binding"])
        level = float(arrays["level"])
        time = np.asarray(arrays["time"], float)
        value = np.asarray(arrays["value"], float)
        hit = np.flatnonzero(value <= level)
        if not hit.size:
            raise SynthesisError("events: 没有跨越阈值")
        name = ctx.data_label(str(bindings[mark["binding"]].get("value") or "event"))
        studio.timeline_panel(ax, {name: float(time[hit[0]])}, ctx)
        return

    if kind in {"paired_raincloud", "paired_dumbbell"}:
        binding = bindings[mark["before"]]
        before = np.asarray(load(mark["before"])["value"], float)
        after = np.asarray(load(mark["after"])["value"], float)
        row_labels = None
        if binding.get("group"):
            group = materialize(
                {"kind": "field", "name": binding["group"],
                 "bundle": binding.get("bundle") or default_bundle},
                root, default_bundle=default_bundle, cache=cache)["value"]
            row_labels = [ctx.data_label(item) for item in _as_str(group)]
        if kind == "paired_dumbbell":
            studio.paired_dumbbell(
                ax, before, after, ctx, row_labels=row_labels,
                ylabel=_axis_label(ctx.L("value"), binding.get("unit")))
        else:
            studio.paired_raincloud(ax, before, after, ctx)
            ax.set_ylabel(_axis_label("value", binding.get("unit")))
        return

    if kind == "histogram":
        binding = bindings[mark["binding"]]
        values = np.asarray(load(mark["binding"])["value"], float)
        groups = {"": values}
        studio.histogram_distribution(ax, groups, ctx)
        if mark.get("variant") == "kde":
            _kde_overlay(ax, groups, ctx)
        return

    if kind == "features":
        arrays = load(mark["binding"])
        feature = np.asarray(arrays["feature"]).reshape(-1)
        a = np.asarray(arrays["a"], float).reshape(-1)
        b = np.asarray(arrays["b"], float).reshape(-1)
        names = list(dict.fromkeys(str(item) for item in feature))
        if not names:
            raise SynthesisError("features 为空")
        cols = studio._series(ctx)
        for index, name in enumerate(names):
            mask = feature == name
            av, bv = a[mask], b[mask]
            ma = float(np.nanmean(av)) if av.size else np.nan
            mb = float(np.nanmean(bv)) if bv.size else np.nan
            ax.plot([ma, mb], [index, index], color="#94A3B8", lw=1.0, zorder=1)
            ax.scatter([ma], [index], color=cols[0], s=18, zorder=2)
            ax.scatter([mb], [index], color=cols[1], s=18, zorder=2)
        ax.set_yticks(range(len(names)), names)
        ax.invert_yaxis()
        ax.set_xlabel(ctx.L("value"))
        studio.clean(ax, grid="x")
        return

    if kind == "interval":
        arrays = load(mark["labels"]) if mark["labels"] in bindings else None
        if arrays is None:
            raise SynthesisError("interval labels binding 缺失")
        value_arrays = load(mark["values"])
        low_arrays = load(mark["low"])
        high_arrays = load(mark["high"])
        values = np.asarray(value_arrays.get("values", value_arrays.get("value")), float)
        low = np.asarray(low_arrays.get("low", low_arrays.get("value")), float)
        high = np.asarray(high_arrays.get("high", high_arrays.get("value")), float)
        labels = _as_str(arrays.get("labels", arrays.get("value")))
        studio.dot_interval(ax, labels, values, low, high, ctx)
        return

    if kind == "ecdf":
        binding = bindings[mark["binding"]]
        _draw_groups(ax, load(mark["binding"]), "ecdf", ctx)
        ax.set_ylabel(_axis_label("value", binding.get("unit")))
        return

    if kind == "circular_bars":
        arrays = load(mark["binding"])
        if mark.get("variant") == "grouped":
            _circular_grouped(ax, arrays, ctx)
            return
        groups = _groups(arrays)
        names = list(groups)
        values = [float(np.nanmean(item)) for item in groups.values()]
        angles = np.linspace(0, 2 * np.pi, len(names), endpoint=False)
        width = 2 * np.pi / max(len(names), 1) * 0.72
        ax.bar(angles, values, width=width,
               color=[studio._series(ctx)[i % len(studio._series(ctx))]
                      for i in range(len(names))], linewidth=0)
        ax.set_xticks(angles, names)
        ax.set_rlabel_position(54)
        ax.tick_params(axis="y", labelsize=max(
            6.0, matplotlib.rcParams["xtick.labelsize"] * 0.72))
        peak = max(values) if values else 1.0
        ax.set_ylim(0, peak * 1.18 if peak > 0 else 1.0)
        return

    if kind == "step":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        cols = studio._series(ctx)
        for index, (name, values) in enumerate(arrays["series"].items()):
            ax.step(x, np.asarray(values, float), where="post",
                    color=cols[index % len(cols)], lw=1.4, label=str(name))
        if len(arrays["series"]) > 1:
            ax.legend(loc="best", fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.8))
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        ax.set_xlabel(_axis_label("x", binding.get("x_unit"), ctx))
        ax.set_ylabel(_axis_label("value", binding.get("unit"), ctx))
        studio.clean(ax)
        return

    if kind in {"lollipop", "dot_rank"}:
        labels = _as_str(_value(load(mark["labels"]), "labels"))
        values = np.asarray(_value(load(mark["values"]), "values"), float)
        low = (np.asarray(_value(load(mark["low"]), "low"), float)
               if mark.get("low") in bindings else values)
        high = (np.asarray(_value(load(mark["high"]), "high"), float)
                if mark.get("high") in bindings else values)
        order = np.argsort(values)[::-1] if kind == "dot_rank" else np.arange(values.size)
        labels = [labels[index] for index in order]
        values, low, high = values[order], low[order], high[order]
        y = np.arange(values.size)
        color = studio._series(ctx)[0]
        ax.hlines(y, 0, values, color=color, lw=1.0, alpha=0.7)
        ax.errorbar(values, y, xerr=[values - low, high - values],
                    fmt="o", color=color, ecolor="#94A3B8", elinewidth=0.9,
                    capsize=2, ms=4)
        ax.set_yticks(y, labels)
        ax.invert_yaxis()
        ax.axvline(0, color="#94A3B8", lw=0.8, ls="--")
        value_binding = bindings.get(str(mark.get("values") or "")) or {}
        ax.set_xlabel(_axis_label("metric_value",
                                  value_binding.get("unit"), ctx))
        studio.clean(ax, grid="x")
        return

    if kind == "bar_label":
        arrays = load(mark["groups"])
        labels = _as_str(_group_values(arrays))
        values = np.asarray(_value(load(mark["values"])), float)
        x = np.arange(values.size)
        ax.bar(x, values, color=studio._series(ctx)[0], width=0.68)
        for xx, yy in zip(x, values):
            ax.annotate(f"{float(yy):.3g}", xy=(float(xx), float(yy)),
                        xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom",
                        fontsize=max(6.0, matplotlib.rcParams["xtick.labelsize"] * 0.75))
        ax.set_xticks(x, labels, rotation=35, ha="right")
        value_binding = bindings.get(str(mark.get("values") or "")) or {}
        ax.set_ylabel(_axis_label("metric_value",
                                  value_binding.get("unit"), ctx))
        studio.clean(ax)
        return

    if kind == "grouped_bar":
        arrays = load(mark["groups"])
        labels = _as_str(_group_values(arrays))
        series_arrays = load(mark["series"])
        series_binding = bindings.get(str(mark["series"])) or {}
        if "series" in series_arrays:
            series = {str(name): np.asarray(values, float)
                      for name, values in series_arrays["series"].items()}
        else:
            series = {str(series_binding.get(name) or name):
                      np.asarray(series_arrays[name], float)
                      for name in ("a", "b")}
        x = np.arange(len(labels))
        width = 0.8 / max(len(series), 1)
        cols = studio._series(ctx)
        for index, (name, values) in enumerate(series.items()):
            ax.bar(x + (index - (len(series) - 1) / 2) * width, values,
                   width=width * 0.9, color=cols[index % len(cols)],
                   label=str(name), linewidth=0)
        ax.set_xticks(x, labels, rotation=35, ha="right")
        ax.set_ylabel(_axis_label("metric_value",
                                  series_binding.get("unit"), ctx))
        ax.legend(fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.8))
        studio.clean(ax)
        return

    if kind == "dot_grid":
        arrays = load(mark["binding"])
        panel = _as_str(arrays["panel"])
        label = _as_str(arrays["label"])
        values = np.asarray(arrays["value"], float)
        names = list(dict.fromkeys(panel))
        y_all, ticks = [], []
        offset = 0
        color = studio._series(ctx)[0]
        for name in names:
            mask = np.asarray([item == name for item in panel])
            labels = [lab for lab, keep in zip(label, mask) if keep]
            vals = values[mask]
            y = np.arange(vals.size) + offset
            ax.scatter(vals, y, s=24, color=color, zorder=3)
            ax.text(float(np.nanmin(values)), float(y[0]) - 0.9, str(name),
                    ha="left", va="bottom", color="#1F2937",
                    fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.8))
            y_all.extend(y.tolist())
            ticks.extend(labels)
            offset += vals.size + 1
        ax.set_yticks(y_all, ticks)
        ax.invert_yaxis()
        ax.axvline(0, color="#94A3B8", lw=0.8, ls="--")
        ax.set_xlabel(_axis_label("metric_value", None, ctx))
        studio.clean(ax, grid="x")
        return

    if kind == "dual_axis":
        arrays = load(mark["binding"])
        x = np.asarray(arrays["x"], float)
        bars = {str(name): np.asarray(values, float)
                for name, values in arrays["bars"].items()}
        lines = {str(name): np.asarray(values, float)
                 for name, values in arrays["lines"].items()}
        cols = studio._series(ctx)
        labels = arrays.get("labels")
        if labels is not None and len(labels) != x.size:
            labels = None
        keep = (np.arange(x.size) if labels is not None
                else (np.linspace(0, x.size - 1, min(12, x.size))
                      .round().astype(int) if x.size > 12
                      else np.arange(x.size)))
        bar_x = x[keep]
        dx = float(np.nanmedian(np.diff(np.sort(bar_x)))) if bar_x.size > 1 else 1.0
        width = max(dx, 1e-9) * 0.8 / max(len(bars), 1)
        for index, (name, values) in enumerate(bars.items()):
            ax.bar(bar_x + (index - (len(bars) - 1) / 2) * width,
                   np.asarray(values, float)[keep],
                   width=width * 0.9, color=cols[index % len(cols)],
                   alpha=0.55, linewidth=0, label=str(name))
        twin = ax.twinx()
        for index, (name, values) in enumerate(lines.items()):
            twin.plot(x, values, color=cols[(index + len(bars)) % len(cols)],
                      lw=1.4, marker="o", ms=3, label=str(name))
        binding = bindings.get(str(mark["binding"])) or {}
        ax.set_xlabel(_axis_label(binding.get("x"), binding.get("x_unit"), ctx))
        ax.set_ylabel(_axis_label("metric_value",
                                  binding.get("bars_unit"), ctx))
        twin.set_ylabel(_axis_label("metric_value",
                                    binding.get("lines_unit"), ctx))
        if labels is not None:
            ax.set_xticks(x, [str(item) for item in labels],
                          rotation=35, ha="right")
        handles = list(ax.get_legend_handles_labels()[0]) +             list(twin.get_legend_handles_labels()[0])
        labels = list(ax.get_legend_handles_labels()[1]) +             list(twin.get_legend_handles_labels()[1])
        ax.legend(handles, labels, loc="best",
                  fontsize=max(6.5, matplotlib.rcParams["legend.fontsize"] * 0.75))
        studio.clean(ax)
        twin.tick_params(labelsize=max(
            6.0, matplotlib.rcParams["xtick.labelsize"] * 0.78))
        return

    if kind == "schematic":
        _draw_schematic(ax, mark, ctx)
        return

    if kind == "matrix":
        arrays = load(mark["binding"])
        values, rows, columns = _matrix(arrays)
        variant = str(mark.get("variant") or "heatmap")
        if variant == "bubble":
            _bubble_matrix(ax, values, rows, columns, ctx)
        elif variant == "dot":
            _dot_matrix(ax, values, rows, columns, ctx)
        else:
            annotate = mark.get("annotate")
            if annotate:
                texts = [f"{float(value):.3g}" for value in values.ravel()
                         if np.isfinite(value)]
                if values.size > 36 or (texts and max(map(len, texts)) > 5):
                    annotate = False
            colorbar_label = mark.get("colorbar_label")
            if not colorbar_label and mark.get("correlation"):
                colorbar_label = ctx.L("correlation")
            studio.heatmap_panel(ax, values, rows, columns, ctx,
                                 annotate=annotate,
                                 colorbar_label=colorbar_label,
                                 correlation=bool(mark.get("correlation")))
        if mark.get("side") and "side_values" in bindings:
            side_arrays = load("side_values")
            side = side_arrays.get("side_values")
            if side is not None:
                _side_bars(fig, ax, np.asarray(side, float), ctx)
        return

    if kind == "matrix_encoding":
        size = np.asarray(load(mark["size"]).get("size"), float)
        color = np.asarray(load(mark["color"]).get("color"), float)
        rows = _as_str(load(mark["rows"]).get("rows"))
        columns = _as_str(load(mark["columns"]).get("columns"))
        _encoding_matrix(ax, size, color, rows, columns, ctx)
        return

    if kind == "scatter_matrix":
        arrays = load(mark["binding"])
        data = arrays.get("data") if isinstance(arrays.get("data"), dict) else arrays
        if len(data) < 2:
            raise SynthesisError("scatter_matrix 需要至少两个变量")
        studio.scatter_matrix(fig, data, ctx, variables=list(data))
        return

    raise SynthesisError(f"未知 mark type {kind!r}")


def _dot_matrix(ax, values, rows, columns, ctx) -> None:
    yy, xx = np.mgrid[0:values.shape[0], 0:values.shape[1]]
    ax.scatter(xx.ravel(), yy.ravel(), s=18, c=values.ravel(),
               cmap=studio.mpl.colormaps["viridis"], linewidth=0)
    ax.set_xticks(range(len(columns)), columns, rotation=45, ha="right")
    ax.set_yticks(range(len(rows)), rows)
    ax.invert_yaxis()
    studio.clean(ax, grid=None)


def _bubble_matrix(ax, values, rows, columns, ctx) -> None:
    yy, xx = np.mgrid[0:values.shape[0], 0:values.shape[1]]
    size = 20 + 160 * (np.abs(values) / (np.nanmax(np.abs(values)) or 1.0))
    ax.scatter(xx.ravel(), yy.ravel(), s=size.ravel(), c=values.ravel(),
               cmap=studio.mpl.colormaps["RdBu_r"], linewidth=0)
    ax.set_xticks(range(len(columns)), columns, rotation=45, ha="right")
    ax.set_yticks(range(len(rows)), rows)
    ax.invert_yaxis()
    studio.clean(ax, grid=None)


def _side_bars(fig, ax, side: np.ndarray, ctx) -> None:
    side = np.asarray(side, float).reshape(-1)
    others = [item for item in fig.axes if item is not ax]
    main_pos = ax.get_position()
    left = main_pos.x1 + 0.022
    if others:
        cbar = others[-1]
        cpos = cbar.get_position()
        cbar.set_position([left + 0.042, cpos.y0, cpos.width, cpos.height])
    side_ax = fig.add_axes([left, main_pos.y0, 0.032, main_pos.height])
    side_ax.barh(np.arange(side.size), side, height=0.72,
                 color=studio._series(ctx)[0], linewidth=0)
    side_ax.set_ylim(side.size - 0.5, -0.5)
    side_ax.set_yticks([])
    side_ax.tick_params(axis="x",
                        labelsize=max(6.0, matplotlib.rcParams["xtick.labelsize"] * 0.65))
    side_ax.set_xlabel("")
    studio.clean(side_ax, grid="x")


def _encoding_matrix(ax, size, color, rows, columns, ctx) -> None:
    if size.ndim != 2:
        raise SynthesisError("matrix encoding size 不是二维")
    yy, xx = np.mgrid[0:size.shape[0], 0:size.shape[1]]
    s = 12 + 80 * (np.abs(size) / (np.nanmax(np.abs(size)) or 1.0))
    ax.scatter(xx.ravel(), yy.ravel(), s=s.ravel(), c=color.ravel(),
               cmap=studio.mpl.colormaps["viridis"], linewidth=0)
    ax.set_xticks(range(len(columns)), columns, rotation=45, ha="right")
    ax.set_yticks(range(len(rows)), rows)
    ax.invert_yaxis()
    studio.clean(ax, grid=None)


def design_status(ir: dict) -> dict:
    """Design QA status carried by the schematic branch of an IR."""
    issues = list((ir.get("mark") or {}).get("_design_issues") or [])
    return {"design_issues": issues,
            "design_ok": not any(issue.get("severity") == "hard"
                                 for issue in issues)}


def draw_ir(fig, ax, ir: dict, root: str | Path, *, ctx=None,
            cache: dict | None = None, projection_ax=None):
    """Draw one IR onto an existing axes; used by the standalone renderer and
    by ``render_panels`` when a synthesis candidate is selected."""
    root = Path(root)
    issues = check_ir_literals(ir, root=root)
    if issues:
        raise SynthesisError("; ".join(issues))
    cache = cache if cache is not None else {}
    if ctx is None:
        ctx = studio.context(root, template="zh/cumcm-latex",
                             width_mm=float((ir.get("layout") or {}).get("width_mm") or 85.0))
    mark = localize(ir["mark"], getattr(ctx, "language", "zh"))
    _draw_mark(fig, ax, mark, ir, root, ctx, cache,
               projection_ax=projection_ax)
    # 本地化会 copy mark；场景审计写回的是副本，须把裁决带回原 IR。
    if mark.get("_design_issues"):
        ir["mark"]["_design_issues"] = mark["_design_issues"]
    # Panel assembly keeps the IR it handed over, so the gate can read the
    # verdict without a second audit pass.
    ir.update(design_status(ir))
    return ax


def render_ir(ir: dict, root: str | Path, out_path: str | Path, *,
              width_mm: float | None = None) -> dict:
    root = Path(root)
    issues = check_ir_literals(ir, root=root)
    if issues:
        raise SynthesisError("; ".join(issues))
    layout = ir.get("layout") or {}
    width = float(width_mm or layout.get("width_mm") or 85.0)
    ctx = studio.context(root, width_mm=width)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cache: dict = {}
    with studio.style(ctx):
        mark = ir.get("mark") or {}
        bars3d = mark.get("type") in {"bars3d", "bars3d_grouped"}
        is_3d = ((mark.get("type") == "field"
                  and mark.get("variant") == "surface3d")
                 or mark.get("type") == "waterfall3d")
        constrained = (not bool(mark.get("projection")) and not bars3d
                       and not is_3d)
        fig = studio.canvas(ctx, width_mm=width,
                            height_mm=float(layout.get("height_mm") or ctx.height_mm),
                            constrained=constrained)
        projection = "3d" if (
            (mark.get("type") == "field"
             and mark.get("variant") == "surface3d")
            or mark.get("type") in {"waterfall3d", "bars3d",
                                    "bars3d_grouped"}) else (
                "polar" if mark.get("type") == "circular_bars" else None)
        projection_ax = None
        if projection and mark.get("projection"):
            ax = fig.add_axes([0.10, 0.10, 0.47, 0.82], projection="3d")
            projection_ax = fig.add_axes([0.66, 0.14, 0.22, 0.72])
        elif bars3d:
            ax = fig.add_axes([0.045, 0.10, 0.78, 0.85], projection="3d")
        elif projection == "3d":
            ax = fig.add_axes([0.11, 0.16, 0.64, 0.78], projection="3d")
        else:
            ax = fig.add_subplot(111, projection=projection) if projection \
                else fig.add_subplot(111)
        draw_ir(fig, ax, ir, root, ctx=ctx, cache=cache,
                projection_ax=projection_ax)
        figure_text_guard.assert_clean(fig, root, ctx.language, "合成图")
        fig.savefig(out, dpi=ctx.dpi)
        plt.close(fig)
    status = design_status(ir)
    return {"id": ir.get("id"), "path": str(out), "mark": ir["mark"]["type"],
            "dpi": ctx.dpi, **status}
