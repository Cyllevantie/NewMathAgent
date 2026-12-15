"""Bind unit checkpoints to source bytes, scoped decisions and materialized outputs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

from core.contracts.schemas import DecisionsLedger
from core.workspace.citation_versions import intake_digest
from core.workspace.paths import WorkspacePaths

UNIT_ORDER = ("U1", "U2", "U3", "U4", "U5")
_OUTPUTS = {
    "U1": ("reports/TASK_CONTRACT.json", "reports/INTAKE_REPORT.md", "reports/DATA_PROFILE.json",
           "reports/LITERATURE_LEDGER.json", "reports/FIGURE_MANIFEST.json", "reports/INTAKE_PROBES.json"),
    "U2": ("reports/models", "reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md",
           "reports/DERIVATION_INDEX.json", "reports/MODEL_PROBES.json", "reports/MODEL_SKELETON.json",
           "reports/INNOVATION_LEDGER.json", "reports/ANALYSIS_MODELING_REPORT.md", "models"),
    "U3": ("code", "results", "reports/DATA_FREEZE.json", "reports/KNIFE_EDGE_SCREEN.json",
           "reports/CONSTRAINT_AUDIT.json", "reports/IMPLEMENTATION_CONTRACT.json",
           "reports/COMPUTE_RECEIPTS.json", "reports/ROBUSTNESS_REPORT.md", "reports/CLAIMS.json"),
    "U4": ("figures",),
    "U5": ("paper", "reports/SUBMISSION_MANIFEST.json", "reports/RECEIPT_LEDGER.json",
           "reports/AI_TOOL_USAGE.json", "reports/FORMAT_CONTENT_DIFF.json"),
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


def can_resume_review(ws: WorkspacePaths, unit: str, review_hash: str) -> bool:
    """Pre-review outputs differ from the final freeze, compiled PDF and delivery."""
    if not review_hash or unit not in UNIT_ORDER:
        return False
    if unit == "U1" and not unit_files(ws, unit):
        return False
    if unit == "U2" and not all((ws.work_dir / name).is_file() for name in required_outputs(unit)):
        return False
    return review_hash == review_snapshot(ws, unit)


_FREEZE_ONLY = {"reports/DATA_FREEZE.json", "reports/ROBUSTNESS_REPORT.md", "reports/CLAIMS.json"}
_TEX_BUILD = (".aux", ".log", ".toc", ".fls", ".fdb_latexmk", ".blg", ".synctex.gz", ".xdv")


def review_source(unit: str, name: str) -> bool:
    """Only exclude outputs of a later phase. Never use this filter for terminal checks."""
    if unit == "U3":
        return name not in _FREEZE_ONLY
    if unit == "U5":
        if name.startswith("paper/"):
            return name not in {"paper/main.pdf", "paper/page-map.json"} and not name.endswith(_TEX_BUILD)
        return name not in {"reports/SUBMISSION_MANIFEST.json", "reports/FORMAT_CONTENT_DIFF.json"}
    return True


def review_snapshot(ws: WorkspacePaths, unit: str) -> str:
    """Hash exact production inputs to review, without artifacts of a subsequent freeze or build."""
    paths = (p for p in unit_files(ws, unit) if review_source(unit, p.relative_to(ws.work_dir).as_posix()))
    return hash_files(ws, paths, {"unit": unit})


def final_snapshot(ws: WorkspacePaths, unit: str, review_id: str, settings: dict) -> str:
    """Bind retries of a completed freeze or layout to its exact evidence, baseline and judgments."""
    if unit not in ("U3", "U5") or not review_id:
        return ""
    target = ws.data_freeze_json if unit == "U3" else ws.paper_dir / "main.pdf"
    if not target.is_file() or not target.stat().st_size:
        return ""
    files = [p for p in files_under([ws.work_dir]) if "_tmp" not in p.relative_to(ws.work_dir).parts]
    if unit == "U5":
        baseline = ws.work_dir / "_tmp/format_before/LAYOUT_BASELINE.json"
        if baseline.is_file():
            files.append(baseline)
    gate_names = ("u3_gate2",) if unit == "U3" else ("u5_gate3_wave1", "u5_gate3_wave2")
    for gate in gate_names:
        verdict = ws.verdicts_dir / f"{gate}.verdict.json"
        if not verdict.is_file():
            return ""
        files.append(verdict)
    return hash_files(ws, files, {"unit": unit, "review": review_id, "profile": settings})


def files_under(roots: Iterable[Path]) -> Iterable[Path]:
    """Yield managed files in deterministic order, omitting generated interpreter caches."""
    for root in roots:
        if root.is_file():
            yield root
        elif root.is_dir():
            for path in sorted(root.rglob("*")):
                if path.is_file() and "__pycache__" not in path.parts:
                    yield path


def hash_files(ws: WorkspacePaths, paths: Iterable[Path], parameters: dict, *, intake_view: bool = False) -> str:
    """Include relative filenames and per-file digests so renames invalidate the checkpoint."""
    hasher = hashlib.sha256(json.dumps(parameters, sort_keys=True).encode())
    for path in sorted(set(paths)):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        content = digest.digest()
        if intake_view and path == ws.literature_ledger_json:
            content = intake_digest(ws, content)
            if content is None:
                continue  # The original intake had no literature file.
        hasher.update(path.relative_to(ws.root).as_posix().encode() + b"\0")
        hasher.update(content)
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


def package_snapshot(ws: WorkspacePaths) -> str:
    """Retry a lost verification response without replacing an intact delivery."""
    if not any(ws.deliverable_paper_dir.glob("*.pdf")):
        return ""
    paths = files_under([ws.deliverable_paper_dir, ws.deliverable_ai_statement_dir,
                         ws.deliverable_support_dir, ws.deliverable_other_dir])
    if ws.project_json.is_file():
        meta = json.loads(ws.project_json.read_text(encoding="utf-8-sig"))
        if meta.get("output_dir"):
            return ""  # An external mirror can change independently of the workspace.
    return hash_files(ws, paths, {"type": "delivery"})


def output_hash(ws: WorkspacePaths, unit: str) -> str:
    """Include final deliverables when deciding if a delivery may be reused."""
    files = unit_files(ws, unit)
    if unit == "U5":
        files.extend(files_under([ws.deliverable_paper_dir, ws.deliverable_ai_statement_dir,
                                  ws.deliverable_support_dir, ws.deliverable_other_dir]))
    return hash_files(ws, files, {"unit": unit}, intake_view=unit == "U1")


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
    return hash_files(ws, paths, {"unit": unit, **parameters}, intake_view=unit in ("U2", "U3", "U4"))
