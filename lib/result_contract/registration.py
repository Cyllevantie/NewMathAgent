"""Bind MCP metrics to solver output, input snapshots, and independent validation."""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

from lib.utils.workspace_io import path_in, write_json
from .core import build, export, metrics, read, report, validate

SPEC = "results/metric-spec.json"
REGISTRY = "results/registry.json"
_SECRET_PLACEHOLDER_RE = re.compile(r"\{\{\s*SECRET_[A-Za-z0-9_]*\s*\}\}", re.I)


def _file(root: Path, value: str) -> str:
    """Normalize file names relative to the unit's work directory."""
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
        raise ValueError("Use a file path relative to work/")
    path = path_in(root, value.replace("\\", "/").removeprefix("work/"))
    if not path.is_file():
        raise ValueError(f"Missing result dependency: {value}")
    return path.relative_to(root).as_posix()


def _candidate(root, args, current):
    key = str(args["key"] or "").strip()
    if _SECRET_PLACEHOLDER_RE.search(key) or "{{" in key or "}}" in key:
        raise ValueError("Result key must be a plain ASCII identifier, not a {{SECRET_*}} placeholder")
    for field in ("description", "unit", "source", "artifact", "pointer"):
        val = args.get(field)
        if val is not None and _SECRET_PLACEHOLDER_RE.search(str(val)):
            raise ValueError(f"Field {field!r} must not contain {{{{SECRET_*}}}} placeholders")
    script = _file(root, args.get("source"))
    artifact = _file(root, args.get("artifact"))
    if not script.startswith("code/") or not artifact.startswith("results/") or not artifact.endswith(".json"):
        raise ValueError("Use a code/ script and a results/ JSON output")
    if artifact in {SPEC, REGISTRY, "results/validation.json", "results/validation-spec.json"}:
        raise ValueError("A result requires a distinct solver output")
    inputs = args.get("inputs") or current.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("Declare solver input files in inputs")
    value = Decimal(str(args["value"]))
    if not value.is_finite():
        raise ValueError("Metric value must be finite")
    raw_precision = args.get("precision")
    if raw_precision is None:
        exp = value.as_tuple().exponent
        precision = min(12, max(0, -exp)) if isinstance(exp, int) else 0
    else:
        precision = raw_precision
    item = {
        "id": key, "label": args.get("description") or key, "scenario": args.get("scenario") or "base",
        "unit": args.get("unit"), "source": artifact, "pointer": args.get("pointer", "/" + key),
        "script": script, "precision": precision,
    }
    spec = dict(current, schema_version=1)
    for name in ("problem_id", "run_id"):
        if name in current and name in args and current[name] != args[name]:
            raise ValueError(f"Inconsistent {name} in the result set")
        spec[name] = args.get(name, current.get(name))
    spec["inputs"] = sorted(set(current.get("inputs", [])) | {_file(root, name) for name in inputs})
    spec["scripts"] = sorted(set(current.get("scripts", [])) | {script})
    by_id = {row["id"]: row for row in current.get("metrics", [])}
    by_id[key] = item
    spec["metrics"] = list(by_id.values())
    computed = metrics(root, spec)
    if Decimal(computed[key]["value"]) != value:
        raise ValueError(f"Declared value differs from {artifact} at {item['pointer']}")
    return spec


def register(root: Path, args: dict) -> dict:
    """Publish a complete metric set only when the source and validation agree."""
    root = Path(root).resolve()
    current = read(root, SPEC) if (root / SPEC).is_file() else {}
    spec = _candidate(root, args, current)
    if (root / REGISTRY).is_file():
        previous = read(root, REGISTRY)
        unknown = set(previous.get("results", {})) | set(previous.get("metrics", {}))
        unknown.difference_update(item["id"] for item in spec["metrics"])
        if unknown:
            raise ValueError("Bind every pending result to a metric: " + ", ".join(sorted(unknown)))
    outputs = (SPEC, REGISTRY, "results/validation.json", "paper/result-values.tex", "paper/result-values.json")
    paths = [path_in(root, name) for name in outputs]
    prior = {p: p.read_bytes() if p.is_file() else None for p in paths}
    try:
        write_json(paths[0], spec)
        registry = build(root)
        validation = read(root, "results/validation-spec.json")
        if validation.get("kind") == "linear":
            validate(root)
        result = report(root)
        if result["status"] != "PASS":
            raise ValueError(" | ".join(result["issues"]))
        export(root)
        return registry
    except Exception:
        for p, content in prior.items():
            if content is None:
                p.unlink(missing_ok=True)
            else:
                p.write_bytes(content)
        raise
