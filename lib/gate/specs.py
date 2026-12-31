"""Unit-grouped deduplicated mechanical checker registry for `python -m lib.gate`."""

from __future__ import annotations

import dataclasses
from pathlib import Path

TOOL = "tool"
VALID_OUTCOMES = {"pass", "advisory", "fail", "skipped", "needs_input", "unavailable"}


@dataclasses.dataclass(frozen=True)
class Spec:
    """Declarative specification for one mechanical checker invocation."""

    name: str
    step: str
    argv: tuple[str, ...] = ()
    phase: str = "default"
    blocking: bool = True
    mutates: bool = False
    enabled: bool = True
    invocable: bool = True
    exit_meaning: tuple[tuple[int, str], ...] = ((0, "pass"), (1, "fail"))
    nonzero_means: str = "fail"
    exit_code_is_count: bool = False
    status_field: str | None = None
    status_meaning: tuple[tuple[str, str], ...] = ()
    skip_kind: tuple[tuple[int, str], ...] = ()
    skip_kind_by_status: tuple[tuple[str, str], ...] = ()
    honours_skip_text: bool = False
    zero_skip_kind: str = "not-applicable"
    requires: tuple[str, ...] = ()
    requires_kind: str = "needs-input"
    timeout: int = 900
    notes: str = ""

    @property
    def exit_map(self) -> dict[int, str]:
        return dict(self.exit_meaning)

    @property
    def status_map(self) -> dict[str, str]:
        return dict(self.status_meaning)


_STD = ((0, "pass"), (1, "fail"), (2, "skipped"))
_JSON_STATUS = (
    ("PASS", "pass"),
    ("ADVISORY", "advisory"),
    ("FAIL", "fail"),
    ("UNVERIFIED", "unavailable"),
    ("NEEDS_INPUT", "needs_input"),
    ("NOT_APPLICABLE", "skipped"),
)
_JSON_EXIT = ((0, "pass"), (1, "fail"), (2, "needs_input"))


def _s(name: str, unit: str, argv: tuple[str, ...] = (), **kw) -> Spec:
    if unit == "U3":
        kw.setdefault("phase", "solve")
    return Spec(name=name, step=unit, argv=tuple(argv), **kw)


def _v2_check(name: str, unit: str, module: str, check: str, **kw) -> Spec:
    return _s(
        name,
        unit,
        ("-m", module, "--root", ".", "--check", check),
        exit_meaning=_JSON_EXIT,
        status_field="status",
        status_meaning=_JSON_STATUS,
        **kw,
    )


def _deprecated(name: str, unit: str, reason: str) -> Spec:
    return _s(
        name,
        unit,
        (),
        enabled=False,
        invocable=False,
        blocking=False,
        notes=f"candidate_deprecated: {reason}",
    )


CHECKER_SPECS: tuple[Spec, ...] = (
    # ---- U1: Intake, literature, and contest contract ----
    # check_contract is the standalone wrapper of the same task_contract_issues function.
    _v2_check("task_contract_issues", "U1", "lib.gate.checks.u1_u2_checks", "task_contract_issues"),
    _v2_check("literature_ledger", "U1", "lib.gate.checks.u1_u2_checks", "literature_ledger"),
    _v2_check("intake_probes", "U1", "lib.gate.checks.u1_u2_checks", "intake_probes"),
    _v2_check("figure_manifest_nonbare", "U1", "lib.gate.checks.u1_u2_checks", "figure_manifest_nonbare"),
    _v2_check("data_profile", "U1", "lib.gate.checks.u1_u2_checks", "data_profile"),

    # ---- U2: Modeling, derivation ledger, and probes ----
    _s(
        "md_formula_wrap",
        "U2",
        ("-m", "lib.gate.checks.md_formula_wrap", "--root", "."),
        exit_meaning=_STD,
    ),
    _s(
        "check_innovation_design",
        "U2",
        ("-m", "lib.validators.check_innovation", "--root", ".", "--stage", "design"),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("reports/INNOVATION_LEDGER.json",),
        requires_kind="not-applicable",
    ),
    _v2_check("modeling_probes", "U2", "lib.gate.checks.u1_u2_checks", "modeling_probes"),
    _v2_check("derivation_ledger_schema", "U2", "lib.gate.checks.u1_u2_checks", "derivation_ledger_schema"),
    _deprecated("mechanism_decisions_legacy", "U2", "superseded by figure template ranker"),

    # ---- U3: Computation, fidelity audit, robustness, and data freeze ----
    _s(
        "preflight_code",
        "U3",
        ("-m", "lib.validators.preflight_code", "--root", ".", "--json"),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("code",),
    ),
    _s(
        "check_implementation_contract",
        "U3",
        ("-m", "lib.validators.check_implementation_contract", "--root", ".", "--stage", "audit", "--json"),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("reports/IMPLEMENTATION_CONTRACT.json",),
        requires_kind="not-applicable",
    ),
    _v2_check("audit_probe_execution", "U3", "lib.gate.checks.u3_checks", "audit_probe_execution"),
    _s(
        "check_receipts",
        "U3",
        ("-m", "lib.validators.check_receipts", "--root", "."),
        exit_meaning=_STD,
        skip_kind=((2, "not-applicable"),),
    ),
    _s(
        "check_innovation_audit",
        "U3",
        ("-m", "lib.validators.check_innovation", "--root", ".", "--stage", "audit"),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("reports/INNOVATION_LEDGER.json",),
        requires_kind="not-applicable",
    ),
    _s(
        "problem_contract_u3",
        "U3",
        ("-m", "lib.problem_contract", "--root", ".", "--stage", "audit", "--json"),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "result_contract_u3",
        "U3",
        ("-m", "lib.result_contract", "--root", ".", "audit"),
        requires=("results/registry.json",),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "robustness_handoff",
        "U3",
        ("-m", "lib.validators.check_robustness_handoff", "--root", "."),
        phase="freeze",
        requires=("reports/DATA_FREEZE.json",),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "check_data_freeze",
        "U3",
        ("-m", "lib.validators.check_data_freeze", "--root", "."),
        phase="freeze",
        requires=("reports/DATA_FREEZE.json",),
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _v2_check("claim_code_check", "U3", "lib.gate.checks.u3_checks", "claim_code_check"),
    _v2_check("constraint_audit", "U3", "lib.gate.checks.u3_checks", "constraint_audit"),
    _v2_check("checkpoint_enforcer", "U3", "lib.gate.checks.u3_checks", "checkpoint_enforcer"),
    _v2_check("knife_edge_screen", "U3", "lib.gate.checks.u3_checks", "knife_edge_screen"),
    _deprecated("legacy_claim_quality", "U3", "superseded by DATA_FREEZE + result_contract"),
    _deprecated("legacy_spec_claims", "U3", "superseded by claim_code_check + DATA_FREEZE"),
    _deprecated("legacy_figure_lock", "U3", "superseded by figure_sources_check AST scan"),

    # ---- U4: 3-track narrative figures ----
    _s(
        "problem_contract_u4",
        "U4",
        ("-m", "lib.problem_contract", "--root", ".", "--stage", "drawio", "--json"),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _v2_check("qa_physical3d", "U4", "lib.gate.checks.u4_checks", "qa_physical3d"),
    _v2_check("figure_sources_check", "U4", "lib.gate.checks.u4_checks", "figure_sources_check"),
    _v2_check("figure_text_budget", "U4", "lib.gate.checks.u4_checks", "figure_text_budget"),
    _v2_check("html_pdf_check", "U4", "lib.gate.checks.u4_checks", "html_pdf_check"),
    _v2_check("figure_pdf_quality_check", "U4", "lib.gate.checks.u4_checks", "figure_pdf_quality_check"),
    _v2_check("latex_includes", "U4", "lib.gate.checks.u4_checks", "latex_includes"),
    _deprecated("visualization_legacy_audit", "U4", "superseded by check_figure + figure_pdf_quality_check"),
    _deprecated("director_legacy_bundle", "U4", "superseded by streaming check_figure pipeline"),

    # ---- U5 phase=write: Post-write checks before Wave 1 review ----
    _s(
        "check_skeleton_write",
        "U5",
        ("-m", "lib.validators.check_skeleton", "--root", ".", "--stage", "write", "--json"),
        phase="write",
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("paper",),
    ),
    _s(
        "problem_contract_u5",
        "U5",
        ("-m", "lib.problem_contract", "--root", ".", "--stage", "write", "--json"),
        phase="write",
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "paper_structure",
        "U5",
        ("-m", "lib.paper_structure", "check", "--root", "."),
        phase="write",
        requires=("paper",),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _v2_check("en_coverage_ai_report", "U5", "lib.gate.checks.u5_checks", "en_coverage_ai_report", phase="write"),
    _v2_check("outline_check", "U5", "lib.gate.checks.u5_checks", "outline_check", phase="write"),
    _v2_check("summary_contract_check", "U5", "lib.gate.checks.u5_checks", "summary_contract_check", phase="write"),
    _v2_check("deliverable_document_check", "U5", "lib.gate.checks.u5_checks", "deliverable_document_check", phase="write"),
    _s(
        "result_contract_rendered",
        "U5",
        ("-m", "lib.result_contract", "--root", ".", "audit", "--rendered"),
        phase="write",
        requires=("results/registry.json", "reports/DATA_FREEZE.json", "paper"),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _v2_check("impl_contract_mathproof", "U5", "lib.gate.checks.u5_checks", "impl_contract_mathproof", phase="write"),
    _s(
        "caption_inventory",
        "U5",
        ("-m", "lib.validators.caption_inventory", "--root", "."),
        phase="write",
        requires=("paper",),
        exit_meaning=_STD,
    ),
    _s(
        "check_citations",
        "U5",
        ("-m", "lib.validators.check_citations", "--root", "."),
        phase="write",
        requires=("paper/references.tex",),
        requires_kind="not-applicable",
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        notes="Negative Crossref results block writing. Unavailable metadata still requires ledger review.",
    ),
    _v2_check("receipt_ledger", "U5", "lib.gate.checks.u5_checks", "receipt_ledger", phase="write"),
    _s(
        "check_innovation_write",
        "U5",
        ("-m", "lib.validators.check_innovation", "--root", ".", "--stage", "write"),
        phase="write",
        requires=("reports/INNOVATION_LEDGER.json",),
        requires_kind="not-applicable",
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "md_formula_wrap_u5",
        "U5",
        ("-m", "lib.gate.checks.md_formula_wrap", "--root", "."),
        phase="write",
        exit_meaning=_STD,
    ),
    _v2_check("citation_ledger_check", "U5", "lib.gate.checks.u5_checks", "citation_ledger_check", phase="write"),
    _v2_check(
        "unregistered_proof_claim_scan",
        "U5",
        "lib.gate.checks.u5_checks",
        "unregistered_proof_claim_scan",
        phase="write",
    ),
    _v2_check("defensive_writing_scan", "U5", "lib.gate.checks.u5_checks", "defensive_writing_scan", phase="write"),
    _v2_check("prose_lint", "U5", "lib.gate.checks.u5_checks", "prose_lint", phase="write"),

    # ---- U5 phase=verify: Tail typesetting verification and delivery packaging ----
    _v2_check("latex_references", "U5", "lib.gate.checks.u5_checks", "latex_references", phase="verify"),
    _v2_check("mcm_pdf_preflight", "U5", "lib.gate.checks.u5_checks", "mcm_pdf_preflight", phase="verify"),
    _v2_check("pdf_text_forensics", "U5", "lib.gate.checks.u5_checks", "pdf_text_forensics", phase="verify"),
    _s(
        "cjk_quotes",
        "U5",
        ("-m", "lib.gate.checks.cjk_quotes", "--root", ".", "--dry-run"),
        phase="verify",
        exit_meaning=_STD,
        requires=("paper",),
    ),
    _v2_check("measure_layout", "U5", "lib.gate.checks.u5_checks", "measure_layout", phase="verify"),
    _v2_check("layout_drift_diff", "U5", "lib.gate.checks.u5_checks", "layout_drift_diff", phase="verify"),
    _s(
        "check_skeleton_verify",
        "U5",
        ("-m", "lib.validators.check_skeleton", "--root", ".", "--stage", "verify", "--json"),
        phase="verify",
        exit_meaning=_STD,
        status_field="status",
        status_meaning=_JSON_STATUS,
        requires=("paper",),
    ),
    _s(
        "publication",
        "U5",
        ("-m", "lib.publication", "--root", ".", "check"),
        phase="verify",
        requires=("paper",),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "pdf_fonts",
        "U5",
        ("-m", "lib.gate.checks.pdf_fonts", "--root", "."),
        phase="verify",
        exit_meaning=_STD,
        requires=("paper/main.pdf",),
    ),
    _s(
        "result_contract_validate",
        "U5",
        ("-m", "lib.result_contract", "--root", ".", "validate", "--no-write"),
        phase="verify",
        requires=("results/registry.json", "results/validation-spec.json"),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),
    _s(
        "delivery_check",
        "U5",
        ("-m", "lib.delivery", "--root", ".", "check"),
        phase="verify",
        requires=("reports/SUBMISSION_MANIFEST.json",),
        exit_meaning=((0, "pass"), (1, "fail")),
        status_field="status",
        status_meaning=_JSON_STATUS,
    ),

    # ---- Standalone off-chain diagnostic tools ----
    _s("asset_manifest", TOOL, ("-m", "lib.gate.checks.asset_manifest", "--root", "."), exit_meaning=_STD),
    _s("check_verdict", TOOL, ("-m", "lib.validators.check_verdict", "--root", ".", "--json"), exit_meaning=_STD),
)


def steps() -> list[str]:
    """Return all registered unit identifiers in declaration order."""
    seen: list[str] = []
    for spec in CHECKER_SPECS:
        if spec.step not in seen:
            seen.append(spec.step)
    return seen


def specs_for_step(step: str, phase: str | None = None) -> tuple[Spec, ...]:
    """Return all enabled checker specs registered under a unit identifier."""
    return tuple(
        s for s in CHECKER_SPECS
        if s.step == step and s.enabled and (phase is None or s.phase == phase)
    )


def spec_by_name(name: str, step: str | None = None) -> Spec:
    """Resolve one checker spec by name and optional unit scope."""
    if name == "check_contract" and step in (None, "U1"):
        return _s(name, "U1", ("-m", "lib.validators.check_contract", "--root", "."),
                  exit_meaning=_STD, skip_kind=((2, "needs-input"),))
    matches = [s for s in CHECKER_SPECS if s.name == name and (step is None or s.step == step)]
    if not matches:
        raise KeyError(name)
    return matches[0]


def _target_exists(root: Path, argv: tuple[str, ...]) -> bool:
    if not argv:
        return False
    if argv[0] == "-m" and len(argv) >= 2:
        mod_rel = Path(*argv[1].split("."))
        return (root / f"{mod_rel}.py").is_file() or (root / mod_rel / "__init__.py").is_file()
    return (root / argv[0]).is_file()


def validate(root: str | Path) -> list[str]:
    """Verify every enabled checker target exists and all outcome mappings are valid."""
    repo_root = Path(__file__).resolve().parents[2]
    work_root = Path(root).resolve()
    problems: list[str] = []
    seen_pairs: set[tuple[str, str]] = set()
    for spec in CHECKER_SPECS:
        pair = (spec.step, spec.name)
        if pair in seen_pairs:
            problems.append(f"重复登记：{spec.step}/{spec.name}")
        seen_pairs.add(pair)
        if spec.enabled and not (_target_exists(repo_root, spec.argv) or _target_exists(work_root, spec.argv)):
            problems.append(f"{spec.step}/{spec.name} 目标不存在：{spec.argv[:2]}")
        for code, outcome in spec.exit_meaning:
            if outcome not in VALID_OUTCOMES:
                problems.append(f"{spec.step}/{spec.name} 退出码 {code} 映射到未知状态 {outcome!r}")
        for status, outcome in spec.status_meaning:
            if outcome not in VALID_OUTCOMES:
                problems.append(f"{spec.step}/{spec.name} 状态 {status} 映射到未知状态 {outcome!r}")
    return problems
