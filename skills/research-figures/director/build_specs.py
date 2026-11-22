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
from custom_panels import (is_custom, is_literal,  # noqa: E402
                           required_fields as custom_fields)
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))
from lib.visualization.explanation import validate as validate_explanation

OPTIONAL_FIELDS = {"labels", "style", "threshold", "level", "annotations", "reference",
                   "bands", "markers", "xlabel", "ylabel", "zlabel", "note"}

# Only generic value labels belong here; per-problem labels live in
# CLAIMS.labels / reports/FIGURE_LABELS.json.
_LABEL_FIXES = {
    "values": "值",
    "value": "值",
}


def _normalise_options(options: dict) -> dict:
    out = dict(options)
    for key in ("xlabel", "ylabel", "zlabel", "cbar_label",
                "colorbar_label"):
        value = out.get(key)
        if isinstance(value, str) and value in _LABEL_FIXES:
            out[key] = _LABEL_FIXES[value]
    return out


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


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
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for fig in figures:
        problems = validate_explanation(fig, root)
        if problems:
            raise ValueError("; ".join(problems))
        fid = str(fig.get("figure_id"))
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
        for panel in raw_panels:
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
                    "options": _normalise_options(panel.get("options") or {}),
                    "synth": synth,
                    "why": panel.get("why"),
                })
                continue
            if str(atlas).startswith("custom:synth:"):
                raise ValueError(f"{fid}/{pid}: custom:synth 面板必须带 synth.ir")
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
                    "options": _normalise_options(panel.get("options") or {}),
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
            panels.append({
                "panel_id": pid, "role": panel.get("role"),
                "claim_id": cid, "atlas": atlas,
                "bundle": panel.get("bundle"),
                "evidence_shape": panel.get("evidence_shape"),
                "fields": list(panel.get("fields") or []),
                "field_map": dict(field_map),
                "options": _normalise_options(panel.get("options") or {}),
                "why": panel.get("why"),
            })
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
