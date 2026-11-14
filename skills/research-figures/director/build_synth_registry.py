#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build the independent registry of synthesized IRs.

The registry is content-addressed by ``synth:<family>:<hash>``.  It exists to
make reuse auditable: the same id must always describe the same mark/bindings,
and every synth panel in the figure map or candidate pool must appear here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import synthesis_ir as I  # noqa: E402

REGISTRY_REL = Path("reports") / "synth_registry.json"
CANDIDATES_REL = Path("reports") / "panel_candidates.json"
MAP_REL = Path("reports") / "figure_map.json"


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _digest(ir: dict) -> str:
    payload = {
        "based_on": ir.get("based_on"),
        "family": ir.get("family"),
        "bundle": ir.get("bundle"),
        "mark": ir.get("mark"),
        "bindings": ir.get("bindings"),
        "ops": ir.get("ops") or [],
    }
    return hashlib.sha1(_canonical(payload).encode("utf-8")).hexdigest()


def _map_irs(data: dict):
    for figure in (data or {}).get("figures") or []:
        if not isinstance(figure, dict):
            continue
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            synth = panel.get("synth")
            if isinstance(synth, dict) and isinstance(synth.get("ir"), dict):
                claim = (panel.get("claim_id")
                         or (synth.get("ir") or {}).get("provenance", {}).get("claim_id")
                         or figure.get("claim_id"))
                yield str(claim or ""), synth["ir"]


def _candidate_irs(data: dict):
    for claim in (data or {}).get("claims") or []:
        if not isinstance(claim, dict):
            continue
        for item in claim.get("candidates") or []:
            if not isinstance(item, dict):
                continue
            synth = item.get("synth")
            if isinstance(synth, dict) and isinstance(synth.get("ir"), dict):
                yield str(claim.get("claim_id") or ""), synth["ir"]


def collect(root: str | Path) -> tuple[dict, list[str]]:
    root = Path(root)
    issues: list[str] = []
    entries: dict[str, dict] = {}
    for source, rel, reader in (
            ("figure_map", MAP_REL, _map_irs),
            ("panel_candidates", CANDIDATES_REL, _candidate_irs)):
        data = _load(root / rel)
        if not isinstance(data, dict):
            continue
        for claim_id, ir in reader(data):
            valid = I.validate_ir(ir)
            if not valid["ok"]:
                issues.append(
                    f"{source}/{claim_id}: {ir.get('id')!r} 无效："
                    + "; ".join(valid["issues"]))
                continue
            ident = str(ir["id"])
            digest = _digest(ir)
            current = entries.get(ident)
            if current is None:
                entries[ident] = {
                    "id": ident,
                    "digest": digest,
                    "based_on": ir.get("based_on"),
                    "family": ir.get("family"),
                    "bundle": ir.get("bundle"),
                    "mark": str((ir.get("mark") or {}).get("type") or ""),
                    "claims": sorted({claim_id} if claim_id else set()),
                    "sources": [source],
                }
                continue
            if current["digest"] != digest:
                issues.append(f"{ident}: 同一 id 对应不同 IR 内容")
            current["claims"] = sorted(set(current["claims"])
                                       | ({claim_id} if claim_id else set()))
            if source not in current["sources"]:
                current["sources"].append(source)
    ordered = [entries[key] for key in sorted(entries)]
    summary = {
        "entries": len(ordered),
        "families": len({entry["family"] for entry in ordered}),
        "marks": len({entry["mark"] for entry in ordered}),
        "claims": len({claim for entry in ordered for claim in entry["claims"]}),
    }
    return {"schema_version": 1, "entries": ordered,
            "summary": summary}, issues


def build(root: str | Path) -> dict:
    registry, issues = collect(root)
    registry["issues"] = issues
    registry["ok"] = not issues
    return registry


def write_registry(root: str | Path, registry: dict | None = None) -> Path:
    root = Path(root)
    data = registry if registry is not None else build(root)
    payload = {"schema_version": data.get("schema_version", 1),
               "entries": data.get("entries") or [],
               "summary": data.get("summary") or {}}
    path = root / REGISTRY_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    registry = build(Path(args.root))
    if args.write:
        path = write_registry(args.root, registry)
        if not args.quiet:
            print(json.dumps({"path": str(path),
                              "summary": registry["summary"]},
                             ensure_ascii=False, indent=2))
    elif not args.quiet:
        print(json.dumps(registry, ensure_ascii=False, indent=2))
    return 0 if registry["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
