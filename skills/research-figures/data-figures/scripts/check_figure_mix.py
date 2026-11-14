#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Figure-level duplication and visual-family checks.

Duplicate **evidence** is a hard check in
``director/check_evidence_registry.py`` (``(claim_id, atlas, fields)`` unique
across the figure_map).

A figure counts **once per visual family**, not once per panel: a 2×2 comparison
of four profiles is one line figure, and a composite that mixes a matrix with a
profile is one matrix + one line figure.  Claim-first specs carry ``atlas``
(see ``skills/research-figures/atlas/INDEX.md``); ``figure_map.json`` is the authority and panels are classified
through ``atlas/taxonomy.json``.  Recipe inputs are still accepted for old
workspaces.  A figure whose panels are *all* field maps is rejected.

Family coverage and field-figure counts live in
``director/check_visual_repetition.py``.

Usage:
    python skills/research-figures/data-figures/scripts/check_figure_mix.py --root .
    python skills/research-figures/data-figures/scripts/check_figure_mix.py --root . --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DEFAULT_LINE_RECIPES = {
    "profiles", "profile", "field_waterfall", "field-waterfall",
    "small_multiples", "small-multiples",
    "paired_dumbbell", "paired-dumbbell",
    "roc_curve", "roc-curve", "roc",
}
SURFACE_RECIPES = {
    "surface3d", "surface3d-response", "surface3d_response",
    "trajectory3d", "trajectory-3d", "trajectory_3d",
}
FIELD_RECIPES = {"field_contour", "field-contour", "field_heatmap",
                 "field-heatmap", "field_moving", "field-moving"}
HEATMAP_RECIPES = {"heatmap", "matrix-heatmap", "matrix_heatmap",
                   "composition-heatmap", "composition_heatmap",
                   "annotated-heatmap", "annotated_heatmap",
                   "table-heatmap", "table_heatmap",
                   "correlation_matrix"}
OBSERVATION_RECIPES = {"diagnostic_strip", "diagnostic-strip",
                       "scatter", "hexbin", "density_scatter",
                       "prediction_marginal"}
SCATTER_RECIPES = {"diagnostic_strip", "diagnostic-strip", "scatter",
                   "hexbin", "density_scatter", "density-scatter",
                   "prediction_marginal"}
BAR_RECIPES = {"grouped_bars", "grouped-bars", "sampled_bars",
               "sampled-bars", "stacked_composition", "stacked-composition",
               "ablation_bars", "ablation-bars", "dot_interval",
               "dot-interval", "bars", "bar", "multi_metric_bar_panel",
               "multi-metric-bar-panel", "log_scale_bars", "log-scale-bars",
               "feature_importance", "forest_plot", "sensitivity_dot",
               "sensitivity_tornado"}
DIST_RECIPES = {"raincloud", "field_raincloud", "field-raincloud",
                "split_raincloud", "split-raincloud", "violin", "box",
                "distribution_box", "distribution-box", "group_raincloud",
                "group-raincloud", "field_split_raincloud",
                "field-split-raincloud", "paired_raincloud",
                "paired-raincloud", "distribution_violin",
                "distribution_strip", "ecdf", "ridgeline",
                "histogram_distribution"}
RADAR_RECIPES = {"radar", "polar"}
SENSITIVITY_RECIPES = {"sensitivity_dot", "sensitivity-tornado",
                       "sensitivity_tornado"}
THREE_D_TOKENS = (
    "plot_surface", "surface3d", "Axes3D", "Poly3DCollection",
    'projection="3d"', "projection='3d'", "projection=\"3d\"",
)
# Claim-first specs carry ``atlas`` (atlas D-index) instead of a recipe; recipe
# inputs remain accepted for old workspaces.
ATLAS_TAXONOMY = (Path(__file__).resolve().parents[2]
                  / "atlas" / "taxonomy.json")
ATLAS_SCATTER_IDS = SCATTER_RECIPES | {
    "regression_scatter", "density_scatter_fit", "volcano_plot",
    "residual_panel",
}
ATLAS_BAR_BUDGET_IDS = {
    "sampled_bars", "grouped_bars", "stacked_composition", "ablation_bars",
}


def _load(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _figure_map(root: Path) -> dict:
    """`reports/figure_map.json`, else the first sorted `reports/*/figure_map.json`."""
    direct = root / "reports" / "figure_map.json"
    if direct.is_file():
        return _load(direct, {}) or {}
    reports = root / "reports"
    if reports.is_dir():
        for path in sorted(reports.glob("*/figure_map.json")):
            data = _load(path, {})
            if data:
                return data
    return {}


def _load_recipe_aliases() -> dict[str, str]:
    """`recipes.json` aliases -> canonical id.

    Without this, a spec using `trend-line`/`log-scale-bars` bypasses the
    duplicate family detector.
    """
    path = Path(__file__).resolve().parent.parent / "assets" / "recipes.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        aliases = data.get("aliases") or {}
        return {str(k).strip().lower(): str(v).strip().lower()
                for k, v in aliases.items()
                if isinstance(k, str) and isinstance(v, str)}
    except (OSError, ValueError, AttributeError):
        return {}


_RECIPE_ALIASES = _load_recipe_aliases()


def _recipe(panel) -> str:
    recipe = str((panel or {}).get("recipe") or "").strip().lower()
    return _RECIPE_ALIASES.get(recipe, recipe)


def _iter_specs(root: Path):
    """Yield ``(fid, spec)``; a non-object JSON yields ``(stem, None)``."""
    for spec_path in sorted((root / "figures" / "spec").glob("*.json")):
        spec = _load(spec_path, None)
        if not isinstance(spec, dict):
            yield spec_path.stem, None
            continue
        yield str(spec.get("figure_id") or spec_path.stem), spec


def _composite_plan(root: Path) -> dict:
    """Read ⑦'s composite plan (written by ``composites.py``)."""
    data = _load(root / "figures" / "composite_plan.json", {})
    return data if isinstance(data, dict) else {}


def _panel_id(panel: dict, index: int) -> str:
    return str(panel.get("id") or f"p{index + 1}")


def _recipe_family(recipe: str) -> str:
    """Visual family used by composites and the family counters."""
    recipe = str(recipe or "").strip().lower()
    if recipe in SURFACE_RECIPES:
        return "surface"
    if recipe in FIELD_RECIPES:
        return "field"
    if recipe in HEATMAP_RECIPES:
        return "matrix"
    if recipe in SCATTER_RECIPES:
        return "scatter"
    if recipe in BAR_RECIPES:
        return "bar"
    if recipe in DIST_RECIPES:
        return "distribution"
    if recipe in RADAR_RECIPES:
        return "radar"
    if recipe in DEFAULT_LINE_RECIPES:
        return "line"
    return ""


_ATLAS_META: dict[str, dict] | None = None


def _atlas_meta() -> dict[str, dict]:
    """Atlas id -> taxonomy member (family, template id, primitives)."""
    global _ATLAS_META
    if _ATLAS_META is None:
        data = _load(ATLAS_TAXONOMY, {})
        figures = data.get("figures") if isinstance(data, dict) else []
        _ATLAS_META = {
            str(item.get("index")): item
            for item in (figures or [])
            if isinstance(item, dict) and item.get("index")
        }
    return _ATLAS_META


def _panel_family(panel, line_recipes: set[str],
                  sensitivity_recipes: set[str]) -> str:
    """Visual family for a recipe or atlas panel.

    Atlas families are broad (the ``line`` family also contains scatter
    diagnostics), so the template id is checked before the family fallback.
    Bar and sensitivity stay separate counting buckets.
    """
    panel = panel if isinstance(panel, dict) else {}
    atlas = str(panel.get("atlas") or "").strip().upper()
    meta = _atlas_meta().get(atlas) if atlas else None
    if meta:
        template = str(meta.get("id") or "").strip().lower()
        family = str(meta.get("family") or "").strip().lower()
        if template in sensitivity_recipes or template.startswith("sensitivity"):
            return "sensitivity"
        if template in ATLAS_SCATTER_IDS:
            return "scatter"
        if family == "matrix":
            return "matrix"
        if family in ("field", "field3d"):
            return "field"
        if family == "distribution":
            return "distribution"
        if template in ATLAS_BAR_BUDGET_IDS:
            return "bar"
        if family == "line":
            return "line"
        return ""
    recipe = _recipe(panel)
    if recipe in sensitivity_recipes:
        return "sensitivity"
    if recipe in line_recipes:
        return "line"
    if recipe in ATLAS_BAR_BUDGET_IDS:
        return "bar"
    family = _recipe_family(recipe)
    # Bar is an explicit bucket above; do not let every BAR_RECIPES member
    # (dot_interval, feature_importance, ...) fall into it. Line also honors
    # a narrowed line_recipes config instead of the built-in fallback.
    if family == "line":
        return "line" if recipe in line_recipes else ""
    return family if family in {"field", "matrix", "distribution"} else ""


def _is_annotated_heatmap(panel) -> bool:
    """True for a matrix/heatmap panel that prints values in its cells."""
    panel = panel if isinstance(panel, dict) else {}
    recipe = _recipe(panel)
    if recipe in {"annotated-heatmap", "annotated_heatmap"}:
        return True
    atlas = str(panel.get("atlas") or "").strip().upper()
    meta = _atlas_meta().get(atlas) if atlas else {}
    template = str((meta or {}).get("id") or "").strip().lower()
    family = str((meta or {}).get("family") or "").strip().lower()
    if family == "matrix" and (template == "annotated_heatmap"
                               or template.startswith("annotated_")):
        return True
    if family == "matrix" and "cell_label" in ((meta or {}).get("primitives") or []):
        return True
    options = panel.get("options") or {}
    return bool(recipe in HEATMAP_RECIPES and options.get("annotate"))


def _figure_family_counts(panels, line_recipes: set[str],
                          sensitivity_recipes: set[str]) -> dict:
    """Count a figure once per visual family."""
    panels = [p for p in panels if isinstance(p, dict)]
    families = {_panel_family(p, line_recipes, sensitivity_recipes)
                for p in panels}
    families.discard("")
    return {
        "line": 1 if "line" in families else 0,
        "field": 1 if "field" in families else 0,
        "matrix": 1 if "matrix" in families else 0,
        "distribution": 1 if "distribution" in families else 0,
        "bar": 1 if "bar" in families else 0,
        "sensitivity": 1 if "sensitivity" in families else 0,
        "annotated": 1 if any(_is_annotated_heatmap(p) for p in panels) else 0,
        "all_field": len(panels) >= 2 and all(
            _panel_family(p, line_recipes, sensitivity_recipes) == "field"
            for p in panels),
    }


def _plate_bundles(root: Path) -> dict[str, dict]:
    """Compatibility stub: plate composites are retired."""
    return {}


def _bundle_overlap_advisories(root: Path) -> list[str]:
    """Compatibility stub: evidence duplicates live in director.gate."""
    return []


def duplicate_panel_map(root: Path) -> dict[str, dict[str, dict]]:
    """Duplicate coverage is reported by director/check_evidence_registry."""
    return {}


def duplicate_ids(root: Path) -> list[str]:
    """This checker does not maintain a separate duplicate-id list."""
    return []


def check(root: Path) -> dict:
    root = root.resolve()
    issues: list[str] = []
    advisories: list[str] = []
    cfg = _load(root / "config" / "visualization.json", {}) or {}
    chart_mix = cfg.get("chart_mix") or {}
    mix = chart_mix.get("recipe_groups") or {}
    line_recipes = {_RECIPE_ALIASES.get(str(x).strip().lower(),
                                         str(x).strip().lower())
                    for x in (mix.get("line_recipes")
                              or chart_mix.get("line_recipes") or [])} \
        or DEFAULT_LINE_RECIPES
    sensitivity_recipes = {_RECIPE_ALIASES.get(str(x).strip().lower(),
                                               str(x).strip().lower())
                           for x in (mix.get("sensitivity_recipes")
                                     or chart_mix.get("sensitivity_recipes")
                                     or [])} or SENSITIVITY_RECIPES

    manifest = _load(root / "figures" / "manifest.json", {}) or {}
    figures = manifest.get("figures", {}) if isinstance(manifest, dict) else {}
    plan = _composite_plan(root)
    raw_absorbed = plan.get("absorbed_bundles") or {}
    if not isinstance(raw_absorbed, dict):
        raw_absorbed = {}
    absorbed = {str(k): str(v) for k, v in raw_absorbed.items()}
    claim_first = False
    claim_first_map = False
    atlas_ids: set[str] = set()
    claims_doc = _load(root / "reports" / "CLAIMS.json", {}) or {}
    claim_type = {str(c.get("claim_id")): str(c.get("claim_type") or "")
                  for c in (claims_doc.get("claims") or [])
                  if isinstance(c, dict) and c.get("claim_id")}
    claim_type_counts: dict[str, int] = {}
    figure_map = _figure_map(root)
    for fig in (figure_map.get("figures") or []) if isinstance(figure_map, dict) else []:
        if not isinstance(fig, dict):
            continue
        owner = str(fig.get("figure_id") or "").strip()
        for bundle in fig.get("absorbed_bundles") or []:
            if owner and str(bundle).strip():
                absorbed.setdefault(str(bundle), owner)
        for panel in fig.get("panels") or []:
            atlas = str((panel or {}).get("atlas") or "").strip().upper() \
                if isinstance(panel, dict) else ""
            if atlas:
                claim_first = True
                claim_first_map = True
                atlas_ids.add(atlas)
            ctype = claim_type.get(str((panel or {}).get("claim_id") or ""))
            if ctype:
                claim_type_counts[ctype] = claim_type_counts.get(ctype, 0) + 1
    composites = [c for c in (plan.get("composites") or [])
                  if isinstance(c, dict)]
    # Geometry figures are grouped by model.  If the workspace has included
    # geometry figures, any *other* geometry figure still on disk / in the
    # manifest is a superseded duplicate — no matter what it is called.
    geom_ids = {fid for fid in figures if str(fid).startswith("fig_geometry")}
    included_geom = {fid for fid in geom_ids
                     if bool((figures.get(fid) or {}).get("included", True))}
    disk_geom = {p.stem for p in (root / "figures").glob("fig_geometry*.png")}
    stale_geom = sorted((geom_ids | disk_geom) - included_geom)
    if included_geom and stale_geom:
        issues.append(
            "旧几何图仍在（" + "、".join(stale_geom) + "）：当前已包含 "
            + "、".join(sorted(included_geom))
            + "；删掉旧 PDF/SVG/PNG/scene.json 并从 manifest 移除，"
              "否则同一几何会出现两次")

    total_line = 0
    total_field = 0
    total_field_maps = 0
    total_heatmaps = 0
    total_annotated = 0
    total_dist = 0
    total_bar = 0
    total_sensitivity = 0
    line_rows: list[tuple[str, int, int]] = []
    field_rows: list[tuple[str, int, int]] = []
    heatmap_rows: list[tuple[str, int, int]] = []
    dist_rows: list[tuple[str, int, int]] = []
    bar_rows: list[tuple[str, int, int]] = []
    sensitivity_rows: list[tuple[str, int, int]] = []
    for fid, spec in _iter_specs(root):
        if spec is None:
            issues.append(f"{fid}: spec 不是对象（应为 JSON object）")
            continue
        panels = [p for p in (spec.get("panels") or []) if isinstance(p, dict)]
        if not panels:
            continue
        raw_data = spec.get("data")
        if isinstance(raw_data, list):
            raw_data = raw_data[0] if raw_data else {}
        if not isinstance(raw_data, dict):
            raw_data = {}
        bundle_id = Path(str(raw_data.get("path") or "")).stem
        if fid in absorbed or (bundle_id and bundle_id in absorbed):
            # The claim is carried by a composite; keep bundle/spec/lock,
            # do not render or count a second figure for the same evidence.
            continue
        ids = [_panel_id(p, i) for i, p in enumerate(panels)]
        if len(set(ids)) != len(ids):
            issues.append(f"{fid}: panel id 重复（{ids}）—— 每个 panel 必须有唯一 id，"
                          f"否则判重会把两个 panel 当成一个")
        entry = figures.get(fid) if isinstance(figures, dict) else None
        if isinstance(entry, dict) and not bool(entry.get("included", True)):
            issues.append(
                f"{fid}: 有 spec 的图不能 included=false —— 渲染并登记（正文/附录可选），"
                f"或由 ④ 删除 spec/bundle；不要用 included=false 藏掉独立 panel")
        if claim_first_map:
            # The map is the composition authority; do not let a leftover spec
            # re-open visual checks or inject duplicate advisories.
            continue
        has_atlas = any(str(p.get("atlas") or "").strip() and not _recipe(p)
                        for p in panels)
        if has_atlas:
            claim_first = True
            atlas_ids.update(str(p.get("atlas") or "").strip().upper()
                             for p in panels if str(p.get("atlas") or "").strip())
        panel_families = {_panel_family(p, line_recipes, sensitivity_recipes)
                          for p in panels}
        panel_families.discard("")
        included = True if entry is None else bool(entry.get("included", True))
        if not included:
            # Excluded support figures still appear on disk, so they count in
            # the visual mix; note it so ⑦ can remove them if not needed.
            if entry and (entry.get("artifacts") or []):
                advisories.append(
                    f"{fid}: manifest 标了 included=false 但仍有产物；"
                    f"它会计入视觉混排统计，不需要就移除，不要只改 included")
        if len(panels) >= 2 and all(
                _panel_family(p, line_recipes, sensitivity_recipes) == "field"
                for p in panels):
            if has_atlas:
                field_sets = {
                    tuple(sorted(str(x) for x in (p.get("fields") or [])))
                    for p in panels
                }
                # 字段集合不同 = 两个物理量的场图对照；字段相同才是同一种场图堆叠。
                if len(field_sets) >= 2:
                    advisories.append(
                        f"{fid}: 场图分别是不同字段（"
                        f"{', '.join(str(p.get('atlas') or '') for p in panels)}），"
                        f"按对照保留")
                else:
                    issues.append(
                        f"{fid}: {len(panels)} 个面板全是同字段场图（"
                        f"{', '.join(str(p.get('atlas') or '') for p in panels)}）——"
                        f"论文主图至少要有一个分布/比较面板；若 claim 讲前沿推进或分布移动，"
                        f"把其中一面改成 field_raincloud（sci-box 半小提琴 + 箱线 + 散点）")
            else:
                quantities = {
                    str((p.get("options") or {}).get("quantity") or "").strip()
                    for p in panels
                }
                # 两个不同物理量的场图互为对照（如温度场 vs 浓度场），
                # 不是“同一种场图堆两张”；同一物理量的两张场图仍然退回。
                if len(quantities) >= 2 and "" not in quantities:
                    advisories.append(
                        f"{fid}: 场图分别是不同物理量（{', '.join(sorted(quantities))}），"
                        f"按对照保留")
                else:
                    issues.append(
                        f"{fid}: {len(panels)} 个面板全是场图（{', '.join(_recipe(p) for p in panels)}）——"
                        f"论文主图至少要有一个分布/比较面板；若 claim 讲前沿推进或分布移动，"
                        f"把其中一面改成 field_raincloud（sci-box 半小提琴 + 箱线 + 散点）")
        if not has_atlas:
            for p in panels:
                if _recipe(p) not in SURFACE_RECIPES:
                    continue
                fields = [str(x) for x in (p.get("fields") or [])]
                # Case matters: `T` is a temperature parameter in a C×T→D
                # response surface; only lowercase `t`/`r` are space-time axes.
                if any(("field" in f.lower() or f in ("t", "r")
                        or f.lower() in ("time", "radius"))
                       for f in fields):
                    issues.append(
                        f"{fid}: surface3d 画的是时空场（fields={fields}），不是两参数响应面——"
                        f"温度/浓度分布改用 field_split_raincloud（sci-box 05 拆半小提琴）"
                        f"或 field_raincloud；surface3d 只留给 C×T→D 这类响应面")
        # Count a *figure* once per visual family, not once per panel: a
        # 2×2 comparison of four profiles is one line figure, and a composite
        # that mixes a matrix with a profile is one matrix + one line figure.
        line_panels = 1 if "line" in panel_families else 0
        field_panels = 1 if "field" in panel_families else 0
        heatmap_panels = 1 if "matrix" in panel_families else 0
        heatmap_like_panels = heatmap_panels
        annotated_panels = 1 if any(_is_annotated_heatmap(p) for p in panels) else 0
        dist_panels = 1 if "distribution" in panel_families else 0
        # Budget is "bar / sampled bar" only.  `dot_interval` is a point-
        # interval form, so it stays out of this bucket even though
        # BAR_RECIPES includes it for duplicate-family detection.
        bar_panels = 1 if "bar" in panel_families else 0
        for p in panels:
            if _recipe(p) not in {"annotated-heatmap", "annotated_heatmap"}:
                continue
            opts = p.get("options") or {}
            try:
                cells = int(opts.get("max_rows") or 10) * int(opts.get("max_cols") or 8)
            except (TypeError, ValueError):
                cells = 80
            if cells < 40:
                advisories.append(
                    f"{fid}: annotated_heatmap 只有约 {cells} 格（<40）——"
                    f"格子多一点通常更好读，但不是硬要求；在不挤字的前提下可以增加抽样数")
        total_line += line_panels
        total_field += field_panels + heatmap_panels
        total_field_maps += field_panels
        total_heatmaps += heatmap_like_panels
        total_annotated += annotated_panels
        total_dist += dist_panels
        total_bar += bar_panels
        sensitivity_panels = 1 if "sensitivity" in panel_families else 0
        if sensitivity_panels:
            total_sensitivity += 1
            sensitivity_rows.append((fid, sensitivity_panels, len(panels)))
        if line_panels:
            line_rows.append((fid, line_panels, len(panels)))
        if field_panels:
            field_rows.append((fid, field_panels, len(panels)))
        if heatmap_like_panels:
            heatmap_rows.append((fid, heatmap_like_panels, len(panels)))
        if dist_panels:
            dist_rows.append((fid, dist_panels, len(panels)))
        if bar_panels:
            bar_rows.append((fid, bar_panels, len(panels)))

    if claim_first_map:
        # figure_map is the claim-first authority; a stale spec must not
        # override its composition.
        total_line = total_field = total_field_maps = total_heatmaps = 0
        total_annotated = total_dist = total_bar = total_sensitivity = 0
        line_rows, field_rows, heatmap_rows = [], [], []
        dist_rows, bar_rows, sensitivity_rows = [], [], []
        atlas_ids.clear()
        for fig in figure_map.get("figures") or []:
            if not isinstance(fig, dict):
                continue
            fid = str(fig.get("figure_id") or "").strip()
            panels = [p for p in (fig.get("panels") or []) if isinstance(p, dict)]
            if not fid or not panels:
                continue
            atlas_ids.update(str(p.get("atlas") or "").strip().upper()
                             for p in panels if str(p.get("atlas") or "").strip())
            counts = _figure_family_counts(panels, line_recipes,
                                           sensitivity_recipes)
            if counts["all_field"]:
                field_sets = {
                    tuple(sorted(str(x) for x in (p.get("fields") or [])))
                    for p in panels
                }
                if len(field_sets) >= 2:
                    advisories.append(
                        f"{fid}: 场图分别是不同字段（"
                        f"{', '.join(str(p.get('atlas') or '') for p in panels)}），"
                        f"按对照保留")
                elif not any(fid in item and "全是" in item for item in issues):
                    issues.append(
                        f"{fid}: {len(panels)} 个面板全是同字段场图（"
                        f"{', '.join(str(p.get('atlas') or '') for p in panels)}）——"
                        f"论文主图至少要有一个分布/比较面板")
            total_line += counts["line"]
            total_field += counts["field"] + counts["matrix"]
            total_field_maps += counts["field"]
            total_heatmaps += counts["matrix"]
            total_annotated += counts["annotated"]
            total_dist += counts["distribution"]
            total_bar += counts["bar"]
            total_sensitivity += counts["sensitivity"]
            if counts["line"]:
                line_rows.append((fid, counts["line"], len(panels)))
            if counts["field"]:
                field_rows.append((fid, counts["field"], len(panels)))
            if counts["matrix"]:
                heatmap_rows.append((fid, counts["matrix"], len(panels)))
            if counts["distribution"]:
                dist_rows.append((fid, counts["distribution"], len(panels)))
            if counts["bar"]:
                bar_rows.append((fid, counts["bar"], len(panels)))
            if counts["sensitivity"]:
                sensitivity_rows.append((fid, counts["sensitivity"], len(panels)))

    # `custom:scene` / `custom:synth:*` are ⑦-authored panels; the taxonomy
    # only indexes the D-series atlas ids, so they are not unknown templates.
    unknown = sorted(atlas for atlas in atlas_ids
                     if not atlas.startswith("CUSTOM:")
                     and atlas not in _atlas_meta())
    if unknown:
        issues.append("atlas 编号不在 taxonomy：" + "、".join(unknown))

    for comp in composites:
        if claim_first:
            break
        cid = str(comp.get("id") or "")
        cpanels = [p for p in (comp.get("panels") or []) if isinstance(p, dict)]
        if not cid or not cpanels:
            continue
        fams = {str(p.get("family") or "") for p in cpanels}
        fams.discard("")
        if "line" in fams:
            total_line += 1
            line_rows.append((cid, 1, len(cpanels)))
        if "field" in fams:
            total_field += 1
            total_field_maps += 1
            field_rows.append((cid, 1, len(cpanels)))
        if "matrix" in fams:
            total_heatmaps += 1
            total_field += 1
            heatmap_rows.append((cid, 1, len(cpanels)))
            if any(bool((p.get("options") or {}).get("annotate"))
                   or str(p.get("recipe") or "").startswith("annotated")
                   for p in cpanels):
                total_annotated += 1
        if "bar" in fams:
            total_bar += 1
            bar_rows.append((cid, 1, len(cpanels)))
        if "distribution" in fams:
            total_dist += 1
            dist_rows.append((cid, 1, len(cpanels)))
        if "sensitivity" in fams:
            total_sensitivity += 1
            sensitivity_rows.append((cid, 1, len(cpanels)))

    if claim_first:
        advisories.append(
            "claim-first：本检查按 atlas 家族统计（每族每图计一次）；家族覆盖看 "
            "director/check_visual_review.py，场图/家族数量看 "
            "director/check_visual_repetition.py")
    return {"status": "FAIL" if issues else "PASS", "issues": issues,
            "advisories": advisories,
            "mode": "claim_first" if claim_first else "recipe",
            "atlas_types": len(atlas_ids),
            "line_panels": total_line,
            "field_panels": total_field,
            "field_map_panels": total_field_maps,
            "heatmap_panels": total_heatmaps,
            "annotated_heatmaps": total_annotated,
            "distribution_panels": total_dist,
            "bar_panels": total_bar,
            "sensitivity_figures": total_sensitivity,
            "claim_type_counts": claim_type_counts,
            "sensitivity_rows": sensitivity_rows,
            "line_figures": line_rows, "field_figures": field_rows,
            "heatmap_figures": heatmap_rows,
            "distribution_figures": dist_rows, "bar_figures": bar_rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = check(args.root)
    except Exception as exc:                 # keep --json parseable
        result = {"status": "FAIL", "issues": [f"check_figure_mix 运行失败：{exc}"],
                  "advisories": []}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["status"])
        for x in result["issues"]:
            print(" -", x)
        for x in result["advisories"]:
            print(" ~", x)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
