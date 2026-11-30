# -*- coding: utf-8 -*-
"""Build one director spec per figure from CLAIMS.json + figure_map.json.

The old `data-figures/build_specs.py` starts from DATA_MANIFEST and emits one
spec per bundle.  This module is the claim-first replacement: a spec is a
figure, and its panels may come from several bundles.  No figure_map owner =
no spec.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parents[3]
DEFAULT_WIDTH = 160.0
DEFAULT_HEIGHT = 100.0
if str(ROOT / "director") not in sys.path:
    sys.path.insert(0, str(ROOT / "director"))

from bind_panel import atlas_manifest, required_fields  # noqa: E402
from color import named_panel_colors  # noqa: E402
from custom_panels import (is_custom, is_literal,  # noqa: E402
                           family_of as custom_family,
                           infer_based_on,
                           required_fields as custom_fields)
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))
from lib.visualization import field_color
from lib.visualization.explanation import validate as validate_explanation

OPTIONAL_FIELDS = {"labels", "style", "threshold", "level", "annotations", "reference",
                   "bands", "markers", "xlabel", "ylabel", "zlabel", "note"}

# Only generic value labels belong here; per-problem labels live in
# CLAIMS.labels / reports/FIGURE_LABELS.json.
_LABEL_FIXES = {
    "values": "值",
    "value": "值",
}
_LABEL_FIXES_EN = {
    "values": "Value",
    "value": "Value",
}


def _normalise_options(options: dict, language: str = "zh") -> dict:
    fixes = _LABEL_FIXES_EN if language == "en" else _LABEL_FIXES
    out = dict(options)
    for key in ("xlabel", "ylabel", "zlabel", "cbar_label",
                "colorbar_label"):
        value = out.get(key)
        if isinstance(value, str) and value in fixes:
            out[key] = fixes[value]
    # A legend is the reader's key to a colour or series encoding.  A panel may
    # choose its placement, but it may not switch the key off; templates decide
    # whether a legend is meaningful (D16 draws one only for >1 series).
    if out.get("legend") is False:
        out.pop("legend", None)
    return out


def _field_refs(spec) -> set[str]:
    """Every bundle field referenced anywhere in a field_map value."""
    if isinstance(spec, str):
        return {spec}
    if isinstance(spec, dict):
        out: set[str] = set()
        for value in spec.values():
            out |= _field_refs(value)
        return out
    if isinstance(spec, (list, tuple)):
        out: set[str] = set()
        for value in spec:
            out |= _field_refs(value)
        return out
    return set()


def _unused_categorical(root, panel) -> tuple[str, list[str]] | None:
    """A categorical bundle field the panel has but its field_map ignores.

    Coloured bars need a group label per bar.  When a panel carries such a
    field (for example ``target``) but binds only categories/values, the
    renderer otherwise falls back to one colour for every bar.  Return the
    field and its row-aligned labels only when the categories are bound
    directly to a same-length bundle column, so the colours cannot drift out
    of order.
    """
    if not root:
        return None
    bundle = str(panel.get("bundle") or "")
    field_map = panel.get("field_map")
    if not bundle or not isinstance(field_map, dict):
        return None
    categories_ref = field_map.get("categories")
    if not isinstance(categories_ref, str):
        return None
    used = _field_refs(field_map)
    fields = [str(name) for name in (panel.get("fields") or [])]
    path = Path(root) / "figures" / "data" / f"{bundle}.npz"
    if not path.is_file():
        return None
    try:
        import numpy as np
        with np.load(path, allow_pickle=False) as data:
            if categories_ref not in data:
                return None
            categories = np.asarray(data[categories_ref])
            for name in fields:
                if name in used or name not in data:
                    continue
                values = np.asarray(data[name])
                if values.ndim != 1 or values.size != categories.size:
                    continue
                if values.dtype.kind in "fiu":
                    continue
                labels = [str(value) for value in values]
                groups = list(dict.fromkeys(labels))
                if 2 <= len(groups) <= 12 and len(groups) < len(labels):
                    return name, labels
    except (KeyError, OSError, ValueError):
        return None
    return None


def _paper_language(root) -> str:
    if not root:
        return "zh"
    try:
        if str(PROJECT) not in sys.path:
            sys.path.insert(0, str(PROJECT))
        from lib.paper_profile import active_language
        return active_language(root)
    except Exception:
        for rel in ("paper/structure.json", "runtime/effective_profile.json"):
            try:
                data = json.loads((Path(root) / rel).read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and data.get("language") in {"zh", "en"}:
                return str(data["language"])
        return "zh"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _candidates_by_claim(root) -> dict[str, list[dict]]:
    """claim_id -> candidate rows from reports/panel_candidates.json."""
    if not root:
        return {}
    path = Path(root) / "reports" / "panel_candidates.json"
    if not path.is_file():
        return {}
    try:
        data = _load(path)
    except (OSError, ValueError):
        return {}
    out: dict[str, list[dict]] = {}
    for claim in data.get("claims") or []:
        if not isinstance(claim, dict):
            continue
        claim_id = str(claim.get("claim_id") or "")
        if not claim_id:
            continue
        out[claim_id] = [row for row in (claim.get("candidates") or [])
                         if isinstance(row, dict) and row.get("atlas")]
    return out


def _atlas_families() -> dict[str, str]:
    path = ROOT / "atlas" / "taxonomy.json"
    try:
        data = _load(path)
    except (OSError, ValueError):
        return {}
    return {str(row.get("index")): str(row.get("family"))
            for row in (data.get("figures") or []) if isinstance(row, dict)}


def _field_color_identity(panel, manifest):
    fields = panel.get("field_map") or {}
    for key in ("z", "matrix", "values", "value"):
        ref = fields.get(key)
        if isinstance(ref, dict):
            ref = ref.get("field")
        if not isinstance(ref, str):
            continue
        bundle = (manifest.get("figures") or {}).get(panel.get("bundle"), {})
        metadata = ((bundle.get("data") or {}).get("fields") or {}).get(ref)
        if isinstance(metadata, dict):
            return {"field": ref, "unit": metadata.get("unit", ""),
                    "quantity": metadata.get("quantity", "")}
    return {}


def _color_registry(root):
    path = Path(root) / "config" / "visualization.json" if root else None
    if not path or not path.is_file():
        return {}
    try:
        return _load(path).get("quantity_cmap") or {}
    except (OSError, ValueError):
        return {}


def _semantic_colors(root) -> dict[str, str]:
    path = Path(root) / "config" / "visualization.json" if root else None
    if not path or not path.is_file():
        return {}
    try:
        return dict(_load(path).get("semantic_colors") or {})
    except (OSError, ValueError):
        return {}


def _field_color_plan(figures, manifest, root):
    identities = []
    for figure in figures:
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            identity = _field_color_identity(panel, manifest)
            if identity:
                identities.append(identity)
    if not identities:
        return {}
    return field_color.plan(identities, _color_registry(root))


def build(claims_doc: dict, map_doc: dict, out_dir: Path, *, root=None) -> list[Path]:
    raw_claims = claims_doc.get("claims")
    if not isinstance(raw_claims, list):
        raise ValueError("CLAIMS.json: claims 必须是数组")
    claims = {c["claim_id"]: c for c in raw_claims
              if isinstance(c, dict) and c.get("claim_id")}
    raw_figures = map_doc.get("figures")
    if not isinstance(raw_figures, list):
        raise ValueError("figure_map.json: figures 必须是数组")
    figures = [f for f in raw_figures if isinstance(f, dict)]
    mapped = {str(f.get("figure_id")) for f in figures}
    candidate_rows = _candidates_by_claim(root)
    atlas_families = _atlas_families()
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    series_colors = named_panel_colors(figures, root)
    manifest_path = Path(root) / "figures" / "DATA_MANIFEST.json" if root else None
    manifest = _load(manifest_path) if manifest_path and manifest_path.is_file() else {}
    planned_colors = _field_color_plan(figures, manifest, root)
    for fig in figures:
        problems = validate_explanation(fig, root)
        if problems:
            raise ValueError("; ".join(problems))
        fid = str(fig.get("figure_id"))
        color_semantics = str(fig.get("color_semantics") or "")
        color_map = dict(fig.get("color_map") or {})
        if color_semantics == "question" and not color_map:
            color_map = _semantic_colors(root)
        primary = str(fig.get("primary_claim") or "")
        if primary not in claims:
            raise ValueError(f"{fid}: primary_claim {primary!r} not in CLAIMS")
        supporting = [str(x) for x in (fig.get("supporting_claim_ids") or [])]
        missing = [c for c in supporting if c not in claims]
        if missing:
            raise ValueError(f"{fid}: supporting claims missing: {missing}")
        panels = []
        raw_panels = fig.get("panels") or []
        if not isinstance(raw_panels, list):
            raise ValueError(f"{fid}: panels 必须是数组")
        for panel_index, panel in enumerate(raw_panels):
            if not isinstance(panel, dict):
                raise ValueError(f"{fid}: panels 里有非对象项")
            pid = str(panel.get("panel_id") or "")
            cid = str(panel.get("claim_id") or "")
            if cid not in claims:
                raise ValueError(f"{fid}/{pid}: claim_id {cid!r} not in CLAIMS")
            atlas = str(panel.get("atlas") or "")
            if not atlas:
                raise ValueError(f"{fid}/{pid}: atlas id required")
            if not str(panel.get("why") or "").strip():
                raise ValueError(f"{fid}/{pid}: why required")
            allowed = {str(row.get("atlas")) for row in candidate_rows.get(cid, [])}
            if allowed and not is_custom(atlas) and atlas not in allowed:
                hero_main = (panel.get("role") == "hero"
                             and str(fig.get("figure_level") or "main") == "main")
                if not (hero_main and str(panel.get("off_pool_reason") or "").strip()):
                    raise ValueError(
                        f"{fid}/{pid}: atlas {atlas!r} 不在 claim {cid!r} 的候选池；"
                        "support 必须从池内选，池内无编码时用 custom:<primitive> + based_on；"
                        "只有主图 hero 才能写 off_pool_reason 后留在池外")
            options = _normalise_options(panel.get("options") or {},
                                         _paper_language(root))
            if color_map:
                # Color semantics are not specific to one figure kind: a
                # metric/series map must reach every template that can draw
                # the same encoding, or the same quantity changes colour
                # between figures.
                options.setdefault("color_map", color_map)
                if color_semantics == "question":
                    question = cid.split(".", 1)[0]
                    if color_map.get(question):
                        options.setdefault("color", color_map[question])
            if str(atlas) in {"D72", "D141"}:
                unused = _unused_categorical(root, panel)
                if unused and "color_by" not in options:
                    # A labelled bar chart whose bars span several physical
                    # quantities must not paint them all with the default blue.
                    options["color_by"] = unused[1]
                    options.setdefault("legend", True)
            for key in ("color_family", "color_scope"):
                if key in panel:
                    options.setdefault(key, panel[key])
                elif key in fig:
                    options.setdefault(key, fig[key])
            colors = series_colors.get((fig.get("figure_id"), panel_index))
            if colors:
                options["series_colors"] = colors
            identity = _field_color_identity(panel, manifest)
            if identity:
                options["_field_color_identity"] = identity
                if "cmap" not in options:
                    key = field_color.identity(
                        identity.get("quantity") or identity.get("field") or "",
                        identity.get("unit") or "", "")
                    if key in planned_colors:
                        options["cmap"] = planned_colors[key]
            synth = panel.get("synth")
            if isinstance(synth, dict) and isinstance(synth.get("ir"), dict):
                ir = synth["ir"]
                expected = "custom:" + str(ir.get("id") or "")
                if atlas != expected:
                    raise ValueError(
                        f"{fid}/{pid}: synth atlas 与 IR id 不一致 "
                        f"({atlas!r} != {expected!r})")
                if not isinstance(ir.get("bindings"), dict) or not ir["bindings"]:
                    raise ValueError(f"{fid}/{pid}: synth.ir.bindings 不能为空")
                if not isinstance(ir.get("mark"), dict):
                    raise ValueError(f"{fid}/{pid}: synth.ir.mark 必填")
                bundle = (panel.get("bundle") or synth.get("bundle")
                          or ir.get("bundle"))
                if not bundle:
                    raise ValueError(f"{fid}/{pid}: synth 面板缺 bundle")
                extra = synth.get("params")
                if isinstance(extra, dict) and extra:
                    # Claim-specific labels/wording override the schematic
                    # defaults without rebuilding the IR in the figure_map.
                    ir = dict(ir)
                    mark = dict(ir.get("mark") or {})
                    mark["params"] = {**(mark.get("params") or {}), **extra}
                    ir["mark"] = mark
                    synth = {**synth, "ir": ir}
                panels.append({
                    "panel_id": pid, "role": panel.get("role"),
                    "claim_id": cid, "atlas": atlas,
                    "bundle": bundle,
                    "evidence_shape": panel.get("evidence_shape"),
                    "fields": list(panel.get("fields") or []),
                    "field_map": dict(panel.get("field_map") or {}),
                    "options": options,
                    "synth": synth,
                    "why": panel.get("why"),
                })
                continue
            if str(atlas).startswith("custom:synth:"):
                raise ValueError(f"{fid}/{pid}: custom:synth 面板必须带 synth.ir")
            based_on = ""
            custom_reason = ""
            if is_custom(atlas) and not is_literal(atlas):
                custom_reason = str(
                    panel.get("custom_reason")
                    or panel.get("single_encoding_reason") or "").strip()
                based_on = str(panel.get("based_on") or "").strip()
                if not based_on and not custom_reason:
                    based_on = infer_based_on(atlas, candidate_rows.get(cid) or [])
                if not based_on and not custom_reason:
                    raise ValueError(
                        f"{fid}/{pid}: custom 面板要写 based_on: Dxx；"
                        "确实没有模板/基元可复用时写 "
                        "custom_reason 或 single_encoding_reason（自写，不复核）")
                if based_on:
                    if is_custom(based_on):
                        raise ValueError(
                            f"{fid}/{pid}: based_on 必须是原子模板 Dxx，不能是 custom")
                    expected_family = custom_family(atlas)
                    actual_family = atlas_families.get(based_on)
                    if actual_family is None:
                        raise ValueError(
                            f"{fid}/{pid}: based_on {based_on!r} 不是已登记模板")
                    if expected_family and actual_family != expected_family:
                        raise ValueError(
                            f"{fid}/{pid}: based_on {based_on} 属 {actual_family} 家族，"
                            f"与 custom 面板的 {expected_family} 家族不一致")
            if is_custom(atlas) and is_literal(atlas):
                scene = panel.get("scene")
                if not isinstance(scene, dict) or not scene.get("objects"):
                    raise ValueError(
                        f"{fid}/{pid}: {atlas} 面板需要非空 scene.objects")
                panels.append({
                    "panel_id": pid, "role": panel.get("role"),
                    "claim_id": cid, "atlas": atlas, "bundle": None,
                    "evidence_shape": panel.get("evidence_shape"),
                    "fields": list(panel.get("fields") or []),
                    "field_map": {},
                    "options": options,
                    "data": scene,
                    "why": panel.get("why"),
                })
                continue
            field_map = panel.get("field_map")
            if not isinstance(field_map, dict) or not field_map:
                raise ValueError(f"{fid}/{pid}: field_map required")
            if is_custom(atlas):
                missing = [name for name in custom_fields(atlas)
                           if name not in field_map]
            else:
                manifest = atlas_manifest(PROJECT, atlas)
                missing = [name for name in required_fields(manifest)
                           if name not in field_map and name not in OPTIONAL_FIELDS]
            if missing:
                raise ValueError(f"{fid}/{pid}: field_map 缺模板必填字段 {missing}")
            entry = {
                "panel_id": pid, "role": panel.get("role"),
                "claim_id": cid, "atlas": atlas,
                "bundle": panel.get("bundle"),
                "evidence_shape": panel.get("evidence_shape"),
                "fields": list(panel.get("fields") or []),
                "field_map": dict(field_map),
                "options": options,
                "why": panel.get("why"),
            }
            if based_on:
                entry["based_on"] = based_on
            if custom_reason:
                entry["custom_reason"] = custom_reason
            panels.append(entry)
        if not panels:
            raise ValueError(f"{fid}: no panels")
        spec = {
            "schema_version": 3,
            "figure_id": fid,
            "figure_level": fig.get("figure_level", "main"),
            "section": fig.get("section", ""),
            "primary_claim": primary,
            "supporting_claim_ids": supporting,
            "absorbed_bundles": list(fig.get("absorbed_bundles") or []),
            "width_mm": float(fig.get("width_mm") or DEFAULT_WIDTH),
            "height_mm": float(fig.get("height_mm") or DEFAULT_HEIGHT),
            "panels": panels,
            "source": "figure_map",
        }
        if color_semantics:
            spec["color_semantics"] = color_semantics
            spec["color_map"] = color_map
        if "explanation" in fig:
            spec["explanation"] = fig["explanation"]
        path = out_dir / f"{fid}.json"
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
        written.append(path)
    if out_dir.is_dir():
        stale = sorted(p.stem for p in out_dir.glob("*.json") if p.stem not in mapped)
        if stale:
            raise ValueError(f"spec without figure_map owner: {stale}")
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    written = build(_load(Path(args.claims)), _load(Path(args.map)), Path(args.out),
                    root=Path(args.map).resolve().parent.parent)
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
