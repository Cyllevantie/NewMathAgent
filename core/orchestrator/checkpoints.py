"""Bind unit checkpoints to source bytes, scoped decisions and materialized outputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

from core.contracts.schemas import DecisionsLedger
from core.workspace.paths import WorkspacePaths

UNIT_ORDER = ("U1", "U2", "U3", "U4", "U5")
_OUTPUTS = {
    "U1": ("reports/TASK_CONTRACT.json", "reports/INTAKE_REPORT.md", "reports/DATA_PROFILE.json",
           "reports/LITERATURE_LEDGER.json", "reports/FIGURE_MANIFEST.json"),
    "U2": ("reports/models", "reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md",
           "reports/DERIVATION_INDEX.json", "reports/MODEL_PROBES.json", "reports/MODEL_SKELETON.json"),
    "U3": ("code", "results", "reports/DATA_FREEZE.json", "reports/KNIFE_EDGE_SCREEN.json",
           "reports/CONSTRAINT_AUDIT.json", "reports/IMPLEMENTATION_CONTRACT.json"),
    "U4": ("figures",),
    "U5": ("paper", "reports/SUBMISSION_MANIFEST.json"),
}
_REQUIRED = {
    "U1": ("reports/TASK_CONTRACT.json",),
    "U2": ("reports/DERIVATION_LEDGER.md", "reports/DERIVATION_INDEX.json"),
    "U3": ("results/registry.json", "reports/DATA_FREEZE.json"),
    "U4": ("figures/registry.json",),
    "U5": ("paper/main.pdf", "reports/SUBMISSION_MANIFEST.json"),
}


def required_outputs(unit: str) -> tuple[str, ...]:
    """List essential work artifacts that must exist for checkpoint reuse."""
    return _REQUIRED[unit]


def files_under(roots: Iterable[Path]) -> Iterable[Path]:
    """Yield managed files in deterministic order, omitting generated interpreter caches."""
    for root in roots:
        if root.is_file():
            yield root
        elif root.is_dir():
            for path in sorted(root.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    yield path


def hash_files(ws: WorkspacePaths, paths: Iterable[Path], parameters: dict) -> str:
    """Include relative filenames and per-file digests so renames invalidate the checkpoint."""
    hasher = hashlib.sha256(json.dumps(parameters, sort_keys=True).encode())
    for path in sorted(set(paths)):
        hasher.update(path.relative_to(ws.root).as_posix().encode() + b"\0")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        hasher.update(digest.digest())
    return hasher.hexdigest()


def unit_files(ws: WorkspacePaths, unit: str) -> list[Path]:
    """Collect one unit's working files and its handoff digest."""
    roots = [ws.work_dir / rel for rel in _OUTPUTS[unit]]
    roots.append(ws.unit_digest_json(unit))
    return list(files_under(roots))


def upstream_paths(ws: WorkspacePaths, unit: str) -> list[str]:
    """Protect every upstream artifact except the literature ledger shared with writing."""
    return [
        path.relative_to(ws.work_dir).as_posix()
        for previous in UNIT_ORDER[:UNIT_ORDER.index(unit)]
        for path in unit_files(ws, previous)
        if not (unit == "U5" and path == ws.literature_ledger_json)
    ]


def output_hash(ws: WorkspacePaths, unit: str) -> str:
    """Include final deliverables when deciding if a delivery may be reused."""
    files = unit_files(ws, unit)
    if unit == "U5":
        files.extend(files_under([ws.deliverable_paper_dir, ws.deliverable_ai_statement_dir,
                                  ws.deliverable_support_dir, ws.deliverable_other_dir]))
    return hash_files(ws, files, {"unit": unit})


def input_hash(ws: WorkspacePaths, unit: str, decisions: DecisionsLedger, **parameters) -> str:
    """Bind input to immutable uploads, relevant decisions and preceding unit outputs."""
    prior = UNIT_ORDER[:UNIT_ORDER.index(unit)]
    paths = list(files_under([ws.deliverable_raw_data_dir]))
    for prev in prior:
        paths.extend(unit_files(ws, prev))
    if ws.project_json.is_file():
        meta = json.loads(ws.project_json.read_text(encoding="utf-8"))
        parameters["contest"] = meta.get("contest_profile")
    parameters["decisions"] = [
        d.model_dump(mode="json") for d in decisions.entries if d.unit in (*prior, unit)
    ]
    return hash_files(ws, paths, {"unit": unit, **parameters})
