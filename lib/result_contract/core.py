"""Result contract public API combining primitives, execution receipts, and freeze audits."""

from __future__ import annotations

from pathlib import Path

from lib.visualization.evidence import path_in
from .primitives import (
    ID,
    build,
    check_rows,
    metrics,
    pointer,
    read,
    render_text,
    snapshot,
    validate,
)
from .validators import linear


def export(root):
    errors = audit(root, validation=False)
    if errors:
        raise ValueError("; ".join(errors))
    for name, text in render_text(read(root, "results/registry.json")).items():
        path = path_in(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def audit(root, *, rendered=False, validation=True, _execution=True):
    problems = []
    try:
        registry = read(root, "results/registry.json")
        if "results" in registry:
            raise ValueError("Pending metrics require a source artifact and independent validation")
        spec = read(root, registry["spec"])
        current = metrics(root, spec)
        paths = spec["inputs"] + spec["scripts"] + [registry["spec"]] + [v["source"] for v in current.values()]
        if (registry["metrics"] != current or registry["snapshot"] != snapshot(root, paths)
                or registry["problem_id"] != spec["problem_id"] or registry["run_id"] != spec["run_id"]):
            problems.append("结构化结果已过期或被修改，重新build")
        if validation:
            receipt = read(root, "results/validation.json")
            vspec = read(root, receipt["spec"])
            check_rows(receipt["checks"], vspec["checks_required"])
            needed = set(spec["inputs"] + [v["source"] for v in current.values()])
            needed.update([receipt["spec"]] + vspec["inputs"])
            if vspec["kind"] == "linear":
                needed.update([vspec["problem"], vspec["solution"]])
                if receipt["checks"] != linear(read(root, vspec["problem"]), read(root, vspec["solution"])):
                    problems.append("线性约束校验回执与独立重算不一致")
            elif vspec["kind"] == "custom":
                needed.add(vspec["script"])
            else:
                raise ValueError("Unknown validator kind")
            bound = receipt["snapshot"]
            if not needed <= set(bound) or bound != snapshot(root, list(bound)):
                problems.append("独立校验未覆盖全部结果来源，或校验已过期")
            if receipt["status"] != "PASS" or not all(r["passed"] for r in receipt["checks"]):
                problems.append("独立校验未通过")
        if rendered:
            from lib.validators.check_data_freeze import check as check_freeze
            problems.extend(check_freeze(root)["issues"])
            for name, content in render_text(registry).items():
                if path_in(root, name).read_text(encoding="utf-8") != content:
                    problems.append("论文数值引用文件过期: "+name)
        if _execution:
            from .execution import execution_report
            execution = execution_report(root, spec=spec, registry=registry)
            if execution["status"] in {"FAIL", "UNVERIFIED"}:
                problems.extend(execution["issues"])
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, ArithmeticError) as exc:
        problems.append("结果证据无效: "+str(exc))
    return problems


def report(root, *, rendered=False, validation=True):
    """Combine result checks and runner coverage in the existing gate report."""
    from .execution import execution_enabled, execution_report

    problems = audit(root, rendered=rendered, validation=validation, _execution=False)
    execution = execution_report(root)
    status = "FAIL" if problems or execution["status"] == "FAIL" else (
        "UNVERIFIED" if execution["status"] == "UNVERIFIED" else "PASS")
    if (execution["status"] == "UNVERIFIED" and not (Path(root) / "results/registry.json").is_file()
            and execution_enabled(root)):
        status = "UNVERIFIED"
    result = dict(status=status, issues=problems + execution["issues"], coverage=execution["coverage"])
    if rendered:
        from lib.validators.facts_audit import audit_facts
        facts = audit_facts(Path(root))
        result["facts_audit"] = facts
        result["issues"].extend(facts["issues"])
        if facts["issues"] or status == "PASS":
            result["status"] = facts["status"]
    return result


__all__ = [
    "ID",
    "audit",
    "build",
    "check_rows",
    "export",
    "metrics",
    "pointer",
    "read",
    "render_text",
    "report",
    "snapshot",
    "validate",
]
