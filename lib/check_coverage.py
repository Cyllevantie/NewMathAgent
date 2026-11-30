"""Collect checker coverage in the existing gate decision, without a separate ledger."""
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from pathlib import Path


STATUSES = {"PASS", "FAIL", "UNVERIFIED", "NOT_APPLICABLE"}
_CURRENT = ContextVar("check_coverage", default=None)


def row(checker, check_id, status, reason, *, required=False):
    """Describe one actual check or a stated applicability boundary."""
    if status not in STATUSES or not str(reason).strip():
        raise ValueError("coverage needs a known status and a nonempty reason")
    return {"checker": checker, "id": check_id, "status": status,
            "reason": str(reason), "required": bool(required)}


def record(item):
    """Publish checker-owned facts to the current gate context when present."""
    if not isinstance(item, dict):
        raise ValueError("coverage row must be an object")
    value = row(item["checker"], item["id"], item["status"], item["reason"],
                required=item.get("required", False))
    current = _CURRENT.get()
    if current is not None:
        current[(value["checker"], value["id"])] = value
    return value


def record_many(items):
    for item in items:
        record(item)


@contextmanager
def capture():
    """Provide an isolated collector for an existing checker report."""
    rows = {}
    token = _CURRENT.set(rows)
    try:
        yield rows
    finally:
        _CURRENT.reset(token)


def _expected(root, stage):
    root, sid = Path(root), stage.get("id")
    gate = bool(stage.get("gate")) or sid == "analysis"
    from lib.problem_contract.core import CHECK_STAGES

    declarations = {
        # ⑮ 的机械地板已不再跑这三项（内容判据前移）；期望表必须跟地板一起搬，
        # 否则真实工作区的 ⑮ 会被「要求跑但没跑」改判成 UNVERIFIED。
        "problem_contract": gate and sid in (CHECK_STAGES - {"verify"})
                            and (root / "config/problem_contract.json").is_file(),
        "innovation": gate and sid in {"analysis", "review", "audit", "rubric"}
                      and (root / "config/innovation.json").is_file(),
        "figure_plan": gate and sid == "figreview" and (root / "config/visualization.json").is_file(),
        "figure_binding": gate and sid == "figreview" and (root / "config/visualization.json").is_file(),
    }
    for checker, applicable in declarations.items():
        required = applicable
        if checker in {"figure_plan", "figure_binding"}:
            required = applicable and any((root / rel).exists() for rel in
                                         ("reports/FIGURE_PLAN.md", "reports/figure_map.json",
                                          "reports/CLAIMS.json", "figures/manifest.json"))
        yield row(checker, checker, "UNVERIFIED" if applicable else "NOT_APPLICABLE",
                  "not_executed" if applicable else "stage_or_configuration_scope", required=required)


def gate(root_getter):
    """Attach isolated coverage to a gate decision while preserving hard-failure routing."""
    def decorate(function):
        @wraps(function)
        def wrapped(stage, *args, **kwargs):
            rows = {(item["checker"], item["id"]): item for item in _expected(root_getter(), stage)}
            token = _CURRENT.set(rows)
            try:
                decision = dict(function(stage, *args, **kwargs))
                decision["coverage"] = list(rows.values())
                missing = [item for item in rows.values()
                           if item["required"] and item["status"] == "UNVERIFIED"]
                if missing and decision.get("status") in {"PASS", "APPROVED", "CLEAN"}:
                    decision.update(status="UNVERIFIED", reason="check_coverage_unverified",
                                    issues=[{"id": item["id"], "severity": "hard",
                                             "evidence": item["reason"],
                                             "fix": "补齐检查器及输入后重跑本阶段机械检查",
                                             "recheck": "按 coverage.checker 复核检查状态"}
                                            for item in missing])
                return decision
            finally:
                _CURRENT.reset(token)
        return wrapped
    return decorate
