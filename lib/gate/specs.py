"""Unit-grouped mechanical checker registry for `python -m lib.gate`."""

from __future__ import annotations

import dataclasses
from pathlib import Path

TOOL = "tool"
VALID_OUTCOMES = {"pass", "fail", "skipped", "unavailable", "advisory"}


@dataclasses.dataclass(frozen=True)
class Spec:
    """Declarative specification for one mechanical checker invocation."""

    name: str
    step: str
    argv: tuple[str, ...] = ()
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
    ("FAIL", "fail"),
    ("UNVERIFIED", "unavailable"),
    ("NOT_APPLICABLE", "skipped"),
)


def _s(name: str, unit: str, argv: tuple[str, ...] = (), **kw) -> Spec:
    return Spec(name=name, step=unit, argv=tuple(argv), **kw)


CHECKER_SPECS: tuple[Spec, ...] = (
    # ---- U1: Intake, literature, and contest contract ----
    _s("check_contract", "U1", ("-m", "lib.validators.check_contract", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),

    # ---- U2: Modeling, derivation ledger, and probes ----
    _s("md_formula_wrap", "U2", ("-m", "lib.gate.checks.md_formula_wrap", "--root", "."),
       exit_meaning=_STD),
    _s("check_innovation_design", "U2",
       ("-m", "lib.validators.check_innovation", "--root", ".", "--stage", "design"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS,
       requires=("reports/INNOVATION_LEDGER.json",)),

    # ---- U3: Computation, fidelity audit, robustness, and data freeze ----
    _s("preflight_code", "U3", ("-m", "lib.validators.preflight_code", "--root", ".", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS,
       requires=("code",)),
    _s("check_implementation_contract", "U3",
       ("-m", "lib.validators.check_implementation_contract", "--root", ".", "--stage", "audit", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS,
       requires=("reports/IMPLEMENTATION_CONTRACT.json",)),
    _s("check_receipts", "U3", ("-m", "lib.validators.check_receipts", "--root", "."),
       exit_meaning=_STD, skip_kind=((2, "needs-input"),)),
    _s("problem_contract_u3", "U3",
       ("-m", "lib.problem_contract", "--root", ".", "--stage", "audit", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("result_contract_u3", "U3",
       ("-m", "lib.result_contract", "--root", ".", "audit"),
       requires=("results/registry.json",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("check_data_freeze", "U3",
       ("-m", "lib.validators.check_data_freeze", "--root", "."),
       requires=("reports/DATA_FREEZE.json",),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS),
    _s("robustness_handoff", "U3",
       ("-m", "lib.validators.check_robustness_handoff", "--root", "."),
       requires=("reports/DATA_FREEZE.json",),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS),

    # ---- U4: Figures ----
    _s("problem_contract_u4", "U4",
       ("-m", "lib.problem_contract", "--root", ".", "--stage", "drawio", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),

    # ---- U5: Paper writing, verification, and final delivery ----
    _s("check_skeleton_write", "U5",
       ("-m", "lib.validators.check_skeleton", "--root", ".", "--stage", "write", "--json"),
       exit_meaning=_STD, status_field="status", status_meaning=_JSON_STATUS,
       requires=("paper",)),
    _s("paper_structure", "U5",
       ("-m", "lib.paper_structure", "check", "--root", "."),
       requires=("paper",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("problem_contract_u5", "U5",
       ("-m", "lib.problem_contract", "--root", ".", "--stage", "write", "--json"),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("cjk_quotes", "U5", ("-m", "lib.gate.checks.cjk_quotes", "--root", "."),
       exit_meaning=_STD, requires=("paper",)),
    _s("pdf_fonts", "U5", ("-m", "lib.gate.checks.pdf_fonts", "--root", "."),
       exit_meaning=_STD, requires=("paper/main.pdf",)),
    _s("publication", "U5", ("-m", "lib.publication", "--root", ".", "check"),
       requires=("paper",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),
    _s("delivery_check", "U5", ("-m", "lib.delivery", "--root", ".", "check"),
       requires=("reports/SUBMISSION_MANIFEST.json",),
       exit_meaning=((0, "pass"), (1, "fail")), status_field="status", status_meaning=_JSON_STATUS),

    # ---- Standalone diagnostic tools ----
    _s("check_verdict", TOOL, ("-m", "lib.validators.check_verdict", "--root", ".", "--json"),
       exit_meaning=_STD),
)


def steps() -> list[str]:
    """Return all registered unit identifiers in declaration order."""
    seen: list[str] = []
    for spec in CHECKER_SPECS:
        if spec.step not in seen:
            seen.append(spec.step)
    return seen


def specs_for_step(step: str) -> tuple[Spec, ...]:
    """Return all enabled checker specs registered under a unit identifier."""
    return tuple(s for s in CHECKER_SPECS if s.step == step and s.enabled)


def spec_by_name(name: str, step: str | None = None) -> Spec:
    """Resolve one checker spec by name and optional unit scope."""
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
    """Verify every registered checker target exists and maps only to valid outcomes."""
    repo_root = Path(__file__).resolve().parents[2]
    work_root = Path(root).resolve()
    problems: list[str] = []
    seen_pairs: set[tuple[str, str]] = set()
    for spec in CHECKER_SPECS:
        pair = (spec.step, spec.name)
        if pair in seen_pairs:
            problems.append(f"重复登记：{spec.step}/{spec.name}")
        seen_pairs.add(pair)
        if not (_target_exists(repo_root, spec.argv) or _target_exists(work_root, spec.argv)):
            problems.append(f"{spec.step}/{spec.name} 目标不存在：{spec.argv[:2]}")
        for code, outcome in spec.exit_meaning:
            if outcome not in VALID_OUTCOMES:
                problems.append(f"{spec.step}/{spec.name} 退出码 {code} 映射到未知状态 {outcome!r}")
        for status, outcome in spec.status_meaning:
            if outcome not in VALID_OUTCOMES:
                problems.append(f"{spec.step}/{spec.name} 状态 {status} 映射到未知状态 {outcome!r}")
    return problems
