"""Bind unit checkpoints to source bytes, scoped decisions and materialized outputs."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import DecisionsLedger
from core.contracts.state_io import CorruptStateFileError, backup_corrupt_file
from core.workspace.citation_versions import intake_digest
from core.workspace.paths import WorkspacePaths
from lib.validators.check_data_freeze import SECTIONS

UNIT_ORDER = ("U1", "U2", "U3", "U4", "U5")
_OUTPUTS = {
    "U1": ("reports/TASK_CONTRACT.json", "reports/INTAKE_REPORT.md", "reports/DATA_PROFILE.json",
           "reports/LITERATURE_LEDGER.json", "reports/FIGURE_MANIFEST.json", "reports/INTAKE_PROBES.json"),
    "U2": ("reports/models", "reports/MODEL_DESIGN.md", "reports/DERIVATION_LEDGER.md",
           "reports/DERIVATION_INDEX.json", "reports/MODEL_PROBES.json", "reports/MODEL_SKELETON.json",
           "reports/INNOVATION_LEDGER.json", "reports/ANALYSIS_MODELING_REPORT.md", "models",
           "reports/digest_sources"),  # Protect originals referenced by older, shortened U2 handoffs.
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


def expand_skill_text(app_paths: AppPaths, skill_dir: str, unit: str) -> tuple[str, list[str]]:
    """Read a unit's SKILL.md and recursively expand explicit ``<!-- @include: skills/... -->`` directives."""
    skill_path = app_paths.skills_dir / skill_dir / "SKILL.md"
    if not skill_path.is_file():
        return f"# {unit} Unit Skill\nExecute {unit} deliverables inside work/ strictly following contract rules.", []
    skills_root = app_paths.skills_dir.resolve()
    loaded: dict[Path, str] = {}

    def load(path: Path) -> str:
        resolved = path.resolve()
        if resolved in loaded:
            return ""
        if skills_root != resolved and skills_root not in resolved.parents:
            raise ValueError(f"Skill reference escapes the skills directory: {path}")
        loaded[resolved] = resolved.relative_to(skills_root).as_posix()
        text = resolved.read_text(encoding="utf-8")
        blocks = [text]
        for relative in re.findall(r"<!--\s*@include:\s*(skills/[^>\s]+\.md)\s*-->", text):
            target = (app_paths.root / relative).resolve()
            if skills_root != target and skills_root not in target.parents:
                raise ValueError(f"Skill reference escapes the skills directory: {relative}")
            if not target.is_file():
                raise FileNotFoundError(f"Skill reference was not found: {relative}")
            referenced = load(target)
            if referenced:
                blocks.append(referenced)
        return "\n\n".join(blocks)

    text = load(skill_path)
    return text, list(loaded.values())


def signed_u3_digest(ws: WorkspacePaths) -> bool:
    """A digest included in the freeze must remain byte-identical, even across finalization."""
    if not ws.data_freeze_json.is_file():
        return False
    try:
        data = json.loads(ws.data_freeze_json.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ValueError("U3 的 DATA_FREEZE.json 损坏，请重新核验并冻结。") from exc
    path = ws.unit_digest_json("U3")
    target = path.resolve()
    pinned = False
    for section in SECTIONS:
        records = data.get(section) if isinstance(data, dict) else None
        if not isinstance(records, dict):
            continue
        for name, expected in records.items():
            if (ws.work_dir / name).resolve() != target:
                continue
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != str(expected).lower():
                raise ValueError("U3 冻结清单与 reports/U3_DIGEST.json 不一致，请从 U3 重新核验并冻结。")
            pinned = True
    return pinned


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
        receipt = ws.verdicts_dir / "u5_formula_receipt.json"
        if receipt.is_file():
            files.append(receipt)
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


def _is_figure_history_state(rel_posix: str) -> bool:
    """Read-only history listing may lazily persist v1 metadata; it is not an output change."""
    parts = Path(rel_posix).parts
    return (
        len(parts) == 4
        and parts[0] == "figures"
        and parts[1] in ("candidates", "studios")
        and parts[3] in ("manifest.json", "studio.json")
    )


def _upstream_unit_files(ws: WorkspacePaths, unit: str) -> list[Path]:
    return [
        p for p in unit_files(ws, unit)
        if not _is_figure_history_state(p.relative_to(ws.work_dir).as_posix())
    ]


def hash_files(ws: WorkspacePaths, paths: Iterable[Path], parameters: dict, *, intake_view: bool = False) -> str:
    """Include relative filenames and per-file digests so renames invalidate the checkpoint."""
    return _fingerprints(ws, paths, [parameters], intake_view=intake_view)[0]


def _fingerprints(ws: WorkspacePaths, paths: Iterable[Path], variants: list[dict], *, intake_view: bool) -> list[str]:
    """Compute related fingerprints with one read of each potentially large input."""
    hashers = [hashlib.sha256(json.dumps(params, sort_keys=True).encode()) for params in variants]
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
        block = path.relative_to(ws.root).as_posix().encode() + b"\0" + content
        for hasher in hashers:
            hasher.update(block)
    return [h.hexdigest() for h in hashers]


def unit_files(ws: WorkspacePaths, unit: str) -> list[Path]:
    """Collect one unit's working files and its handoff digest."""
    roots = [ws.work_dir / rel for rel in _OUTPUTS[unit]]
    roots.append(ws.unit_digest_json(unit))
    return list(files_under(roots))

def upstream_paths(ws: WorkspacePaths, unit: str) -> list[str]:
    """Protect every upstream artifact; verified U5 citation appends are allowed by the guard."""
    return [
        path.relative_to(ws.work_dir).as_posix()
        for previous in UNIT_ORDER[:UNIT_ORDER.index(unit)]
        for path in _upstream_unit_files(ws, previous)
        # An absent shared ledger is not an upstream artifact; U5 may create it via a verified append.
        if not (unit == "U5" and path == ws.literature_ledger_json and not path.is_file())
    ]


def output_hash(ws: WorkspacePaths, unit: str) -> str:
    """Include final deliverables when deciding if a delivery may be reused."""
    files = _upstream_unit_files(ws, unit)
    if unit == "U5":
        files.extend(files_under([ws.deliverable_paper_dir, ws.deliverable_ai_statement_dir,
                                  ws.deliverable_support_dir, ws.deliverable_other_dir]))
        # These are terminal evidence, not inputs to the writing or upstream stages.
        files.extend(files_under([
            ws.work_dir / "config", ws.work_dir / "submission",
            ws.work_dir / "运行说明.md", ws.work_dir / "_tmp/format_before/LAYOUT_BASELINE.json",
            ws.verdicts_dir / "u5_gate3_wave1.verdict.json", ws.verdicts_dir / "u5_gate3_wave2.verdict.json",
            ws.verdicts_dir / "u5_formula_receipt.json",
        ]))
    return hash_files(ws, files, {"unit": unit}, intake_view=unit == "U1")


def input_hash(ws: WorkspacePaths, unit: str, decisions: DecisionsLedger, **parameters) -> str:
    """Bind input to immutable uploads, relevant decisions and preceding unit outputs."""
    return input_fingerprints(ws, unit, decisions, **parameters)[0]


def input_fingerprints(ws: WorkspacePaths, unit: str, decisions: DecisionsLedger, **parameters) -> tuple[str, str]:
    """Distinguish a prompt-only upgrade from changed evidence on downstream continuation."""
    prior = UNIT_ORDER[:UNIT_ORDER.index(unit)]
    paths = list(files_under([ws.deliverable_raw_data_dir]))
    for prev in prior:
        paths.extend(_upstream_unit_files(ws, prev))
    if ws.project_json.is_file():
        try:
            meta = json.loads(ws.project_json.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            backup = backup_corrupt_file(ws.project_json)
            raise CorruptStateFileError(ws.project_json, backup_path=backup, cause=exc) from exc
        if not isinstance(meta, dict):
            backup = backup_corrupt_file(ws.project_json)
            raise CorruptStateFileError(
                ws.project_json,
                backup_path=backup,
                cause=ValueError("project.json must contain a JSON object."),
            )
        parameters["contest"] = meta.get("contest_profile")
    parameters["decisions"] = [
        d.model_dump(mode="json") for d in decisions.entries if d.unit in (*prior, unit)
    ]
    # This size-only relaxation leaves already reviewed U2 work valid. Keep its
    # original input fingerprint, while every other skill edit still invalidates it.
    if unit == "U2" and "skill" in parameters:
        parameters["skill"] = parameters["skill"].replace(
            "U2_DIGEST.json`（完整保留方法、约束、风险、决策和否决理由，不按篇幅删减）",
            "U2_DIGEST.json`（≤6 KB 交接摘要）",
        )
    full = {"unit": unit, **parameters}
    evidence = {k: v for k, v in full.items() if k != "skill"}
    complete, material = _fingerprints(ws, paths, [full, evidence], intake_view=unit in ("U2", "U3", "U4"))
    return complete, material
