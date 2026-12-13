"""Compact data profiling, frozen result registration, fact lookup, and knowledge search tools."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd

from core.contracts.schemas import utc_now_iso
from core.knowledge.search import search_knowledge
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from lib.result_contract.registration import register


def _sanitize_latex_macro_value(val: Any, unit: str) -> str:
    text = f"{val} {unit}".strip() if unit else str(val)
    return text.replace("%", "\\%").replace("_", "\\_")


def _export_result_values_tex(ctx: MCPBridgeContext, registry: dict[str, Any]) -> None:
    if not ctx.ws.paper_dir.is_dir():
        return
    entries = registry.get("results") if isinstance(registry.get("results"), dict) else {}
    lines = [
        "% Auto-generated frozen result values from work/results/registry.json.",
        "\\makeatletter",
        "\\newcommand{\\NMA@DefVal}[2]{\\@namedef{NMA@val@#1}{#2}}",
        "\\providecommand{\\ResultValue}[1]{\\@ifundefined{NMA@val@#1}{\\textbf{[MISSING:\\detokenize{#1}]}}{\\@nameuse{NMA@val@#1}}}",
    ]
    for key, rec in sorted(entries.items()):
        if not isinstance(rec, dict):
            continue
        rendered = _sanitize_latex_macro_value(rec.get("value", ""), str(rec.get("unit") or ""))
        lines.append(f"\\NMA@DefVal{{{key}}}{{{rendered}}}")
    lines.append("\\makeatother")
    target = ctx.ws.paper_dir / "result-values.tex"
    tmp = target.with_suffix(".tex.tmp")
    tmp.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    os.replace(tmp, target)


def _profile_dataframe(df: pd.DataFrame, max_rows: int) -> dict[str, Any]:
    cols_summary: list[dict[str, Any]] = []
    for col in list(df.columns)[:40]:
        series = df[col]
        info: dict[str, Any] = {
            "name": str(col),
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
        }
        if pd.api.types.is_numeric_dtype(series) and series.notna().any():
            info["min"] = round(float(series.min()), 6)
            info["median"] = round(float(series.median()), 6)
            info["max"] = round(float(series.max()), 6)
        else:
            info["unique"] = int(series.nunique(dropna=True))
        cols_summary.append(info)
    sample = df.head(max(1, min(max_rows, 5))).fillna("").astype(str).to_dict(orient="records")
    return {
        "rows": int(len(df)),
        "cols": int(len(df.columns)),
        "columns": cols_summary,
        "sample_rows": sample,
    }


def _resolve_profile_target(ctx: MCPBridgeContext, rel: str) -> Path:
    """Resolve workspace-relative or work-relative paths (including ../产物/...) within workspace bounds."""
    cleaned = rel.strip().replace("\\", "/")
    if Path(rel).is_absolute() or rel.startswith(("\\\\", "//")):
        return ctx.ws.ensure_within_workspace(rel)
    if cleaned == ".." or cleaned.startswith("../"):
        return ctx.ws.ensure_within_workspace(ctx.ws.work_dir / cleaned)
    if cleaned in ("work", ".workspace", "产物") or cleaned.startswith(("work/", ".workspace/", "产物/")):
        return ctx.ws.ensure_within_workspace(cleaned)
    ws_candidate = ctx.ws.ensure_within_workspace(cleaned)
    if ws_candidate.exists():
        return ws_candidate
    work_candidate = ctx.ws.ensure_within_work(cleaned)
    if work_candidate.exists():
        return work_candidate
    return ws_candidate


def handle_profile_data(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Return a compact schema summary for CSV, Excel, JSON, or image directory data inside the workspace."""
    rel = str(args.get("path") or "").strip()
    if not rel:
        return {"ok": False, "error": "path is required."}
    target = _resolve_profile_target(ctx, rel)
    if not target.exists():
        return {"ok": False, "error": f"Path not found inside workspace: {rel}"}

    if target.is_dir():
        files = sorted(p for p in target.rglob("*") if p.is_file())
        exts: dict[str, int] = {}
        for p in files:
            ext = p.suffix.lower() or "(none)"
            exts[ext] = exts.get(ext, 0) + 1
        return {
            "ok": True,
            "kind": "directory",
            "path": target.relative_to(ctx.ws.root).as_posix(),
            "file_count": len(files),
            "extensions": exts,
            "sample_files": [p.relative_to(target).as_posix() for p in files[:15]],
        }

    suffix = target.suffix.lower()
    max_rows = int(args.get("max_rows") or 3)
    if suffix in (".csv", ".tsv"):
        sep = "\t" if suffix == ".tsv" else ","
        df = pd.read_csv(target, sep=sep)
        return {"ok": True, "kind": "table", "path": rel, **_profile_dataframe(df, max_rows)}
    if suffix in (".xlsx", ".xls"):
        xl = pd.ExcelFile(target)
        sheet = str(args.get("sheet") or xl.sheet_names[0])
        df = xl.parse(sheet)
        return {
            "ok": True,
            "kind": "excel",
            "path": rel,
            "sheets": xl.sheet_names,
            "active_sheet": sheet,
            **_profile_dataframe(df, max_rows),
        }
    if suffix == ".json":
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return {"ok": True, "kind": "json_array", "path": rel, "length": len(data), "sample": data[:3]}
        if isinstance(data, dict):
            return {"ok": True, "kind": "json_object", "path": rel, "keys": list(data.keys())[:40]}
    text_head = target.read_text(encoding="utf-8", errors="replace").splitlines()[:15]
    return {
        "ok": True,
        "kind": "text",
        "path": rel,
        "size_bytes": target.stat().st_size,
        "head_lines": text_head,
    }


def handle_register_result(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Register one verified numerical result in work/results/registry.json and update result-values.tex."""
    key = str(args.get("key") or "").strip()
    if not key or not re.fullmatch(r"[A-Za-z0-9_.\-]+", key):
        return {"ok": False, "error": f"Invalid result key: {key!r}"}
    if "value" not in args:
        return {"ok": False, "error": "value is required."}

    reg_path = ctx.ws.results_registry_json
    if "artifact" in args:
        try:
            registry = register(ctx.ws.work_dir, dict(args, key=key))
        except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
            return {"ok": False, "audited": False, "error": str(exc)}
        record = registry["metrics"][key]
        return {"ok": True, "audited": True, "entry": record, "total_results": len(registry["metrics"])}
    registry: dict[str, Any] = {"schema_version": 1, "results": {}}
    if reg_path.is_file():
        try:
            loaded = json.loads(reg_path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict) or not isinstance(loaded.get("results"), dict) or "spec" in loaded:
                return {"ok": False, "error": "A source-bound registry requires artifact and pointer"}
            registry = loaded
        except (OSError, ValueError):
            return {"ok": False, "error": "Unreadable results/registry.json"}

    entry = {
        "key": key,
        "value": args["value"],
        "unit": str(args.get("unit") or ""),
        "source": str(args.get("source") or ""),
        "description": str(args.get("description") or ""),
        "latex_macro": f"\\ResultValue{{{key}}}",
        "updated_at": utc_now_iso(),
    }
    registry["results"][key] = entry
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = reg_path.with_suffix(".json.tmp")
    tmp.write_bytes((json.dumps(registry, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    os.replace(tmp, reg_path)
    _export_result_values_tex(ctx, registry)
    return {"ok": True, "audited": False, "entry": entry, "total_results": len(registry["results"]),
            "requires_action": "Bind artifact, pointer, inputs and an independent validation spec before U3 review."}


def handle_lookup_fact(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Search frozen facts across results/registry.json, DERIVATION_INDEX.json, and LITERATURE_LEDGER.json."""
    query = str(args.get("query") or "").strip().lower()
    if not query:
        return {"ok": False, "error": "query is required."}

    matches: list[dict[str, Any]] = []
    if ctx.ws.results_registry_json.is_file():
        reg = json.loads(ctx.ws.results_registry_json.read_text(encoding="utf-8"))
        for key, rec in (reg.get("metrics") or reg.get("results") or {}).items():
            blob = f"{key} {json.dumps(rec, ensure_ascii=False)}".lower()
            if query in blob:
                matches.append({"source": "results_registry", "id": key, "data": rec})

    deriv_idx = ctx.ws.reports_dir / "DERIVATION_INDEX.json"
    if deriv_idx.is_file():
        ddata = json.loads(deriv_idx.read_text(encoding="utf-8"))
        for eq_id, rec in (ddata.get("equations") or {}).items():
            blob = f"{eq_id} {json.dumps(rec, ensure_ascii=False)}".lower()
            if query in blob:
                matches.append({"source": "derivation_index", "id": eq_id, "data": rec})

    if ctx.ws.literature_ledger_json.is_file():
        ldata = json.loads(ctx.ws.literature_ledger_json.read_text(encoding="utf-8"))
        for entry in ldata.get("entries") or []:
            blob = json.dumps(entry, ensure_ascii=False).lower()
            if query in blob:
                matches.append({"source": "literature_ledger", "id": entry.get("cite_key", ""), "data": entry})

    return {"ok": True, "query": query, "count": len(matches), "matches": matches[:20]}


def handle_search_knowledge(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Query the local structured knowledge base and return Top-K card paths and summaries."""
    results = search_knowledge(
        keywords=str(args.get("keywords") or ""),
        problem_type=str(args.get("problem_type") or ""),
        contest=str(args.get("contest") or ""),
        category=str(args.get("category") or ""),
        top_k=int(args.get("top_k") or 3),
        knowledge_dir=ctx.app_paths.knowledge_dir,
    )
    return {"ok": True, "count": len(results), "cards": [r.to_dict() for r in results]}


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for profile_data, register_result, lookup_fact, and search_knowledge."""
    return [
        ToolSpec(
            name="profile_data",
            description="Inspect CSV, Excel, JSON, or file folders in the workspace as a compact schema summary.",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "sheet": {"type": "string"},
                    "max_rows": {"type": "integer", "default": 3},
                },
                "required": ["path"],
            },
            handler=handle_profile_data,
            is_write=False,
        ),
        ToolSpec(
            name="register_result",
            description="Bind a numerical result to its solver JSON output and independent validation. Check audited before review.",
            input_schema={
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "value": {"type": "number"},
                    "unit": {"type": "string"},
                    "source": {"type": "string"},
                    "artifact": {"type": "string", "description": "Solver JSON output under results/"},
                    "pointer": {"type": "string", "description": "JSON pointer into the solver output"},
                    "inputs": {"type": "array", "items": {"type": "string"}, "minItems": 1},
                    "problem_id": {"type": "string"},
                    "run_id": {"type": "string"},
                    "scenario": {"type": "string"},
                    "precision": {"type": "integer", "minimum": 0, "maximum": 12},
                    "description": {"type": "string"},
                },
                "required": ["key", "value", "source", "unit", "artifact", "pointer", "inputs", "problem_id", "run_id"],
            },
            handler=handle_register_result,
            is_write=True,
            lock_key_fn=lambda _a: "results_registry",
        ),
        ToolSpec(
            name="lookup_fact",
            description="Look up frozen numbers, verified equations, or verified citations by keyword or ID.",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
            handler=handle_lookup_fact,
            is_write=False,
        ),
        ToolSpec(
            name="search_knowledge",
            description="Search local modeling, method, contest, and pitfall knowledge cards (returns Top 2-3).",
            input_schema={
                "type": "object",
                "properties": {
                    "keywords": {"type": "string"},
                    "problem_type": {"type": "string"},
                    "contest": {"type": "string"},
                    "category": {"type": "string"},
                    "top_k": {"type": "integer", "default": 3},
                },
            },
            handler=handle_search_knowledge,
            is_write=False,
        ),
    ]
