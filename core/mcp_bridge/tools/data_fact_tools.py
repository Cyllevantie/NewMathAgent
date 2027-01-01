"""Compact data profiling, frozen result registration, fact lookup, and knowledge search tools."""

from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any
from zipfile import BadZipFile

if TYPE_CHECKING:
    import pandas as pd

from core.contracts.schemas import utc_now_iso
from core.knowledge.search import search_knowledge
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from lib.utils.atomic_write import atomic_write_json, atomic_write_text
from lib.utils.safe_walk import walk_files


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
    atomic_write_text(target, "\n".join(lines) + "\n")


def _profile_dataframe(df: pd.DataFrame, max_rows: int) -> dict[str, Any]:
    import pandas as pd

    cols_summary: list[dict[str, Any]] = []
    col_limit = min(len(df.columns), 40)
    for idx in range(col_limit):
        col = df.columns[idx]
        series = df.iloc[:, idx]
        info: dict[str, Any] = {
            "name": str(col)[:160],
            "dtype": str(series.dtype),
            "missing": int(series.isna().sum()),
        }
        if pd.api.types.is_numeric_dtype(series) and series.notna().any():
            for name, value in (("min", series.min()), ("median", series.median()), ("max", series.max())):
                number = float(value)
                info[name] = round(number, 6) if math.isfinite(number) else None
                if not math.isfinite(number):
                    info["nonfinite"] = True
        else:
            info["unique"] = int(series.nunique(dropna=True))
        cols_summary.append(info)
    preview = df.iloc[:max(1, min(max_rows, 5)), :40].astype(object)
    preview_clean = preview.where(preview.notna(), "")
    col_keys: list[str] = []
    seen_keys: dict[str, int] = {}
    for raw_col in preview_clean.columns:
        base = str(raw_col)[:160]
        cnt = seen_keys.get(base, 0)
        seen_keys[base] = cnt + 1
        col_keys.append(base if cnt == 0 else f"{base}#{cnt + 1}")
    sample = [
        {col_keys[c_idx]: str(val)[:128] for c_idx, val in enumerate(row_vals)}
        for row_vals in preview_clean.itertuples(index=False, name=None)
    ]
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
        ws_candidate = ctx.ws.ensure_within_workspace(cleaned)
        if ws_candidate.exists() or cleaned == "work" or cleaned.startswith("work/"):
            return ws_candidate
        work_candidate = ctx.ws.ensure_within_work(cleaned)
        if work_candidate.exists():
            return work_candidate
        return ws_candidate
    ws_candidate = ctx.ws.ensure_within_workspace(cleaned)
    if ws_candidate.exists():
        return ws_candidate
    work_candidate = ctx.ws.ensure_within_work(cleaned)
    if work_candidate.exists():
        return work_candidate
    return ws_candidate


_TABLE_LIMIT = 50_000
_TEXT_LIMIT = 24_000
_MAX_JSON_BYTES = 16 * 1024 * 1024


def _stamp(path: Path) -> tuple:
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def _decode_text_head(head: bytes, *, truncated: bool) -> tuple[str, str]:
    """Decode text preview with utf-8-sig -> gb18030 -> utf-8(replace) fallback."""
    for encoding in ("utf-8-sig", "gb18030"):
        trims = (0, 1, 2, 3) if truncated else (0,)
        for trim in trims:
            chunk = head[:-trim] if trim else head
            if not chunk and head:
                continue
            try:
                return chunk.decode(encoding), encoding
            except UnicodeDecodeError as exc:
                if truncated and exc.start >= len(chunk) - 3:
                    continue
                break
    return head.decode("utf-8", errors="replace"), "utf-8"


def _profile_read_exceptions() -> tuple[type[BaseException], ...]:
    """Collect known file/parser exception types including optional xlrd/openpyxl/pyarrow/pymupdf errors."""
    excs: list[type[BaseException]] = [
        ImportError,
        OSError,
        ValueError,
        UnicodeDecodeError,
        TypeError,
        RuntimeError,
        OverflowError,
        BadZipFile,
    ]
    for mod_name, attr_name in (
        ("xlrd.biffh", "XLRDError"),
        ("openpyxl.utils.exceptions", "InvalidFileException"),
        ("pyarrow", "ArrowException"),
        ("pymupdf", "FileDataError"),
    ):
        try:
            mod = __import__(mod_name, fromlist=[attr_name])
            exc_cls = getattr(mod, attr_name, None)
            if isinstance(exc_cls, type) and issubclass(exc_cls, BaseException):
                excs.append(exc_cls)
        except Exception:
            continue
    return tuple(excs)


def _table(target: Path, sheet: str, full: bool) -> dict:
    import pandas as pd

    suffix = target.suffix.lower()
    limit = None if full else _TABLE_LIMIT + 1
    extra: dict[str, Any] = {}
    kind = "table"
    if suffix in (".csv", ".tsv"):
        sep = "\t" if suffix == ".tsv" else ","
        for encoding in ("utf-8-sig", "gb18030"):
            try:
                df = pd.read_csv(target, sep=sep, nrows=limit, encoding=encoding)
                extra["encoding"] = encoding
                break
            except UnicodeDecodeError:
                if encoding == "gb18030":
                    raise
    elif suffix == ".parquet":
        import pyarrow as pa
        import pyarrow.parquet as pq

        with pq.ParquetFile(target) as table:
            total_rows = int(table.metadata.num_rows)
            extra["total_rows"] = total_rows
            if limit and total_rows > _TABLE_LIMIT:
                batches = []
                collected = 0
                for batch in table.iter_batches(batch_size=limit):
                    batches.append(batch)
                    collected += batch.num_rows
                    if collected >= limit:
                        break
                df = pa.Table.from_batches(batches).to_pandas() if batches else table.read().to_pandas()
            else:
                df = table.read().to_pandas()
    else:
        kind = "excel"
        with pd.ExcelFile(target) as xl:
            names = xl.sheet_names
            if not names or sheet and sheet not in names:
                return {"ok": False, "error": "Unknown worksheet. Select an existing name.", "sheets": names[:80]}
            sheet = sheet or names[0]
            df = xl.parse(sheet, nrows=limit)
            extra.update(sheets=names[:80], sheet_count=len(names), active_sheet=sheet)
    total_rows_meta = extra.get("total_rows")
    sampled = not full and (
        len(df) > _TABLE_LIMIT
        or (isinstance(total_rows_meta, int) and total_rows_meta > len(df))
    )
    if not full and len(df) > _TABLE_LIMIT:
        df = df.iloc[:_TABLE_LIMIT]
    summary = _profile_dataframe(df, 5)
    if sampled:
        lower_bound = _TABLE_LIMIT + 1
        if isinstance(total_rows_meta, int):
            lower_bound = min(total_rows_meta, _TABLE_LIMIT + 1)
        summary.update(rows=total_rows_meta, rows_lower_bound=lower_bound,
                       warning="仅统计前段样本。不得将样本行数、缺失值、极值或中位数当成全表结论。需要全表时显式指定 full_scan。")
    return {"ok": True, "kind": kind, **extra, **summary, "rows_profiled": len(df), "sampled": sampled}


def _inspect(target: Path, sheet: str, full: bool, page: int, offset: int) -> dict:
    suffix = target.suffix.lower()
    if suffix in (".csv", ".tsv", ".xlsx", ".xls", ".parquet"):
        return _table(target, sheet, full)
    if suffix == ".pdf":
        import pymupdf

        with pymupdf.open(target) as doc:
            if doc.needs_pass:
                return {"ok": False, "error": "PDF is encrypted. Request a readable source."}
            if not 1 <= page <= len(doc):
                return {"ok": False, "error": "Requested page does not exist.", "page_count": len(doc)}
            text = doc[page - 1].get_text()
            end = min(offset + 5000, len(text))
            return {"ok": True, "kind": "pdf", "page": page, "page_count": len(doc), "text": text[offset:end],
                    "offset": offset, "next_offset": end if end < len(text) else None,
                    "needs_ocr": not text.strip(), "next_page": page + 1 if page < len(doc) else None}
    if suffix == ".json":
        if target.stat().st_size > _MAX_JSON_BYTES and not full:
            return {"ok": False, "error": "JSON exceeds 16 MiB. Use a streaming analysis or request full_scan."}
        data = json.loads(target.read_text(encoding="utf-8-sig"))
        if isinstance(data, list):
            sample = data[:3]
            rendered = json.dumps(sample, ensure_ascii=False, allow_nan=False)
            return {"ok": True, "kind": "json_array", "length": len(data),
                    **({"sample": sample} if len(rendered) <= 5000 else {"sample_preview": rendered[:5000], "truncated": True})}
        if isinstance(data, dict):
            return {"ok": True, "kind": "json_object", "keys": [str(k)[:160] for k in list(data)[:40]]}
    with target.open("rb") as stream:
        raw_head = stream.read(_TEXT_LIMIT + 1)
    truncated = len(raw_head) > _TEXT_LIMIT
    head = raw_head[:_TEXT_LIMIT]
    if b"\x00" in head:
        return {"ok": False, "error": "Unsupported binary file. Choose a suitable format-specific reader."}
    text, encoding = _decode_text_head(head, truncated=truncated)
    return {"ok": True, "kind": "text", "encoding": encoding, "size_bytes": target.stat().st_size,
            "head_lines": [line[:480] for line in text.splitlines()[:15]]}


def handle_profile_data(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Inspect a source version once, reusing its bounded profile for different sample display lengths."""
    rel = str(args.get("path") or "").strip()
    if not rel:
        return {"ok": False, "error": "path is required."}
    target = _resolve_profile_target(ctx, rel)
    if not target.exists():
        resolved = target.relative_to(ctx.ws.root).as_posix() if target.is_relative_to(ctx.ws.root) else str(target)
        return {"ok": False, "error": f"Path not found inside workspace: {rel}",
                "resolved": resolved,
                "hint": "path 相对工作区根（如 产物/原始数据/data.csv）或 work/（如 ../产物/原始数据/data.csv）解析。"}
    if target.is_dir():
        exts: dict[str, int] = {}
        samples = []
        for path, name in walk_files(target):
            ext = path.suffix.lower() or "(none)"
            exts[ext] = exts.get(ext, 0) + 1
            if len(samples) < 15:
                samples.append(name)
        return {"ok": True, "kind": "directory", "path": target.relative_to(ctx.ws.root).as_posix(),
                "file_count": sum(exts.values()), "extensions": exts, "sample_files": samples}

    sheet = str(args.get("sheet") or "") if target.suffix.lower() in (".xlsx", ".xls") else ""
    full = args.get("full_scan") is True
    is_pdf = target.suffix.lower() == ".pdf"
    page = int(args.get("page") or 1) if is_pdf else 1
    offset = max(0, int(args.get("offset") or 0)) if is_pdf else 0

    def read() -> dict:
        try:
            return _inspect(target, sheet, full, page, offset)
        except _profile_read_exceptions() as exc:
            return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:240]}",
                    "hint": "检查文件格式、编码、工作表或读取依赖，未修复前不要重复扫描。"}

    version = _stamp(target)
    data, hit = ctx.read_memo.get(("profile", target, version, sheet, full, page, offset), read,
                                  lambda item: 900 if item["ok"] else 30)
    if version != _stamp(target):
        return {"ok": False, "error": "Source changed during profiling. Recheck the new version."}
    if "sample_rows" in data:
        data["sample_rows"] = data["sample_rows"][:max(1, min(5, int(args.get("max_rows") or 3)))]
    return {**data, "path": rel, "cached": hit}


_SECRET_PLACEHOLDER_RE = re.compile(r"\{\{\s*SECRET_[A-Za-z0-9_]*\s*\}\}", re.I)


def handle_register_result(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Register one verified numerical result in work/results/registry.json and update result-values.tex."""
    key = str(args.get("key") or "").strip()
    if _SECRET_PLACEHOLDER_RE.search(key) or "{{" in key or "}}" in key:
        return {
            "ok": False,
            "error": (
                "Invalid result key: placeholder tokens such as {{SECRET_*}} are forbidden. "
                "Use a plain ASCII identifier such as q1_total_cost."
            ),
        }
    for field in ("description", "unit", "source", "artifact", "pointer", "value"):
        raw_val = args.get(field)
        if raw_val is not None and _SECRET_PLACEHOLDER_RE.search(str(raw_val)):
            return {
                "ok": False,
                "error": f"Invalid {field}: secret placeholder tokens ({{{{SECRET_*}}}}) are forbidden in registered results.",
            }
    pattern = r"[A-Za-z][A-Za-z0-9_.-]*" if "artifact" in args else r"[A-Za-z0-9_.-]+"
    if not key or not re.fullmatch(pattern, key):
        bad_chars = ''.join(sorted({ch for ch in key if not (ch.isascii() and (ch.isalnum() or ch in '_.-'))}))
        hint = f" Disallowed characters: {bad_chars!r}." if bad_chars else ''
        suggestion = re.sub(r'[^A-Za-z0-9_.-]', '_', key).lstrip('0123456789_.-') or 'q1_result'
        if not re.match(r'[A-Za-z]', suggestion):
            suggestion = f"q_{suggestion}"
        return {"ok": False, "error": (
            f"Invalid result key {key!r}.{hint} Must start with an ASCII letter (A-Z or a-z) "
            f"and contain only ASCII letters (uppercase allowed), digits, _, . or -. Suggested key: {suggestion}"
        )}
    if "value" not in args:
        return {"ok": False, "error": "value is required."}

    reg_path = ctx.ws.results_registry_json
    if "artifact" in args:
        try:
            from lib.result_contract.registration import register

            registry = register(ctx.ws.work_dir, dict(args, key=key))
        except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
            return {"ok": False, "audited": False, "error": str(exc)}
        record = registry["metrics"][key]
        return {"ok": True, "audited": True, "entry": record, "total_results": len(registry["metrics"])}
    registry: dict[str, Any] = {"schema_version": 1, "results": {}}
    if reg_path.is_file():
        try:
            loaded = json.loads(reg_path.read_text(encoding="utf-8-sig"))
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
    atomic_write_json(reg_path, registry)
    _export_result_values_tex(ctx, registry)
    return {"ok": True, "audited": False, "entry": entry, "total_results": len(registry["results"]),
            "requires_action": "Bind artifact, pointer, inputs and an independent validation spec before U3 review."}


def _safe_stamp(path: Path) -> tuple | None:
    try:
        return _stamp(path) if path.is_file() else None
    except OSError:
        return None


def _load_json_dict(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return loaded if isinstance(loaded, dict) else None


def handle_lookup_fact(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Search frozen facts across results/registry.json, DERIVATION_INDEX.json, and LITERATURE_LEDGER.json."""
    query = str(args.get("query") or "").strip().lower()
    if not query:
        return {"ok": False, "error": "query is required."}

    deriv_idx = ctx.ws.reports_dir / "DERIVATION_INDEX.json"
    version = tuple(
        _safe_stamp(p)
        for p in (ctx.ws.results_registry_json, deriv_idx, ctx.ws.literature_ledger_json)
    )

    def _scan_facts() -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        reg = _load_json_dict(ctx.ws.results_registry_json)
        if reg is not None:
            records = reg.get("metrics") or reg.get("results")
            if isinstance(records, dict):
                for key, rec in records.items():
                    blob = f"{key} {json.dumps(rec, ensure_ascii=False)}".lower()
                    if query in blob:
                        found.append({"source": "results_registry", "id": key, "data": rec})

        ddata = _load_json_dict(deriv_idx)
        if ddata is not None:
            equations = ddata.get("equations")
            if isinstance(equations, dict):
                for eq_id, rec in equations.items():
                    blob = f"{eq_id} {json.dumps(rec, ensure_ascii=False)}".lower()
                    if query in blob:
                        found.append({"source": "derivation_index", "id": eq_id, "data": rec})

        ldata = _load_json_dict(ctx.ws.literature_ledger_json)
        if ldata is not None:
            entries = ldata.get("entries")
            if isinstance(entries, list):
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    blob = json.dumps(entry, ensure_ascii=False).lower()
                    if query in blob:
                        found.append({"source": "literature_ledger", "id": entry.get("cite_key", ""), "data": entry})
        return found[:20]

    matches, _hit = ctx.read_memo.get(("lookup_fact", ctx.ws.root, version, query), _scan_facts, 300)
    return {"ok": True, "query": query, "count": len(matches), "matches": matches}


def handle_search_knowledge(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Query the local structured knowledge base and return Top-K card paths and summaries."""
    root = ctx.app_paths.knowledge_dir
    version = tuple((rel, _stamp(path)) for path, rel in walk_files(root) if path.suffix in (".md", ".json"))
    fields = {name: " ".join(str(args.get(name) or "").split())
              for name in ("keywords", "problem_type", "contest", "category")}
    limit = max(1, int(args.get("top_k") or 3))
    results, hit = ctx.read_memo.get(
        ("knowledge", root, version, tuple(fields.values()), limit),
        lambda: [r.to_dict() for r in search_knowledge(**fields, top_k=limit, knowledge_dir=root)], 300,
    )
    return {"ok": True, "cached": hit, "count": len(results), "cards": results}


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for mcp_profile_data, mcp_register_result, mcp_lookup_fact, and mcp_search_knowledge."""
    return [
        ToolSpec(
            name="mcp_profile_data",
            description="Profile CSV, Excel, Parquet, JSON, folders or a 1-based PDF page. Reuse cached previews. Check sampled before quoting table statistics.",
            input_schema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path relative to the workspace root (e.g. 产物/原始数据/data.csv) or to work/ (e.g. ../产物/原始数据/data.csv)."},
                    "sheet": {"type": "string"},
                    "max_rows": {"type": "integer", "default": 3, "maximum": 5},
                    "page": {"type": "integer", "minimum": 1, "description": "PDF page, starting at 1."},
                    "offset": {"type": "integer", "minimum": 0, "description": "PDF text offset."},
                    "full_scan": {"type": "boolean", "description": "Explicitly request exact full-file statistics for a large table."},
                },
                "required": ["path"],
            },
            handler=handle_profile_data,
            is_write=False,
        ),
        ToolSpec(
            name="mcp_register_result",
            description="Bind a numerical result to its solver JSON output and independent validation. Check audited before review.",
            input_schema={
                "type": "object",
                "properties": {
                    "key": {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_.-]*$",
                            "description": "Short ASCII metric ID, e.g. q3cost_total."},
                    "value": {"type": "number", "description": "Exact solver JSON value. Use precision only for display."},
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
            name="mcp_lookup_fact",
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
            name="mcp_search_knowledge",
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
