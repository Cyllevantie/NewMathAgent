"""Certify preauthorized scalar robustness results using actual execution receipts."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .evidence import path_in, sha


OUTPUTS = "reports/ROBUSTNESS_OUTPUTS.json"
EVIDENCE = "reports/ROBUSTNESS_EVIDENCE.json"
CLAIMS = "reports/CLAIMS.json"
FREEZE = "reports/DATA_FREEZE.json"
_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


def _read(root, relative):
    value = json.loads(path_in(root, relative).read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"⑥来源文件必须是对象：{relative}")
    return value


def _relative_json(value):
    return (isinstance(value, str) and value.startswith("results/")
            and "\\" not in value and ".." not in value.split("/")
            and value.endswith(".json"))


def declaration_issues(claim):
    """Validate stage-④ authorization without certifying any later result."""
    if "robustness" not in claim:
        return []
    block = claim["robustness"]
    if not isinstance(block, dict):
        return ["robustness 必须是对象"]
    issues = []
    if claim.get("importance", "supporting") != "supporting":
        issues.append("robustness 认证首版只支持预声明 supporting claim")
    if (type(block.get("schema_version")) is not int or block["schema_version"] != 1
            or set(block) != {"schema_version", "outputs"}):
        issues.append("robustness 使用 schema_version=1 和 outputs")
    outputs = block.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        return issues + ["robustness.outputs 必须是非空数组"]
    ids = set()
    for output in outputs:
        if not isinstance(output, dict):
            issues.append("robustness.outputs 条目必须是对象")
            continue
        oid = output.get("id")
        if not isinstance(oid, str) or not _ID.fullmatch(oid) or oid in ids:
            issues.append("robustness output id 必须合法且不重复")
        else:
            ids.add(oid)
        if set(output) != {"id", "source", "registry", "fields"}:
            issues.append("robustness output 只接受 id/source/registry/fields")
        if not _relative_json(output.get("source")) or not _relative_json(output.get("registry")):
            issues.append("robustness source/registry 必须是 results/ 下的相对 JSON 路径")
        fields = output.get("fields")
        if not isinstance(fields, dict) or not fields:
            issues.append("robustness output.fields 必须是非空对象")
            continue
        for name, field in fields.items():
            if not isinstance(name, str) or not _ID.fullmatch(name) or not isinstance(field, dict):
                issues.append("robustness 字段名与声明不合法")
                continue
            if set(field) != {"pointer", "metric_id", "unit"}:
                issues.append("robustness 字段只接受 pointer/metric_id/unit")
            if not isinstance(field.get("pointer"), str) or not field["pointer"].startswith("/"):
                issues.append("robustness 字段须声明 JSON pointer")
            for key in ("metric_id", "unit"):
                if not isinstance(field.get(key), str) or not field[key].strip():
                    issues.append(f"robustness 字段缺 {key}")
    return issues


def source_references(document):
    """Find explicit robustness source references in a figure declaration."""
    if isinstance(document, dict):
        if document.get("source_type") == "robustness":
            yield document
        for value in document.values():
            yield from source_references(value)
    elif isinstance(document, list):
        for value in document:
            yield from source_references(value)


def _authorization(root, output_id):
    from .provenance import _validated_lock

    claims = _read(root, CLAIMS)
    matches = []
    for claim in claims.get("claims") or []:
        if not isinstance(claim, dict):
            continue
        block = claim.get("robustness")
        if not isinstance(block, dict):
            continue
        for output in block.get("outputs") or []:
            if isinstance(output, dict) and output.get("id") == output_id:
                errors = declaration_issues(claim)
                if errors:
                    raise ValueError("; ".join(errors))
                matches.append((claim, output))
    if len(matches) != 1:
        raise ValueError("⑥来源需要唯一的预声明 supporting claim 授权")
    certified = False
    for path in sorted((Path(root) / "figures").glob("*.lock.json")):
        lock = _read(root, path.relative_to(root).as_posix())
        sources = lock.get("sources") or {}
        if not isinstance(sources, dict):
            continue
        for relative, digest in sources.items():
            if path_in(root, relative) != path_in(root, CLAIMS):
                continue
            _validated_lock(root, path.name[:-len(".lock.json")])
            if digest != sha(path_in(root, CLAIMS)):
                raise ValueError("⑥预授权 CLAIMS 与④来源锁不一致")
            certified = True
    if not certified:
        raise ValueError("⑥预授权 CLAIMS 未在有效④ v2 lock.sources 中登记")
    return matches[0]


def _frozen(root, claim_id, output):
    freeze = _read(root, FREEZE)
    if (type(freeze.get("schema_version")) is not int or freeze["schema_version"] != 1
            or freeze.get("owner") != "U3:robustness" or not isinstance(freeze.get("claims"), list)
            or claim_id not in freeze["claims"]):
        raise ValueError("⑥来源缺受支持的数据冻结与claim登记")
    required = {"source_hash": [CLAIMS],
                "robustness_outputs": [OUTPUTS, output["source"], output["registry"]],
                "robustness_evidence": [EVIDENCE]}
    for section, paths in required.items():
        records = freeze.get(section)
        if not isinstance(records, dict):
            raise ValueError(f"⑥来源需要 DATA_FREEZE.{section}")
        for relative in paths:
            expected = records.get(relative)
            if not isinstance(expected, str) or expected != sha(path_in(root, relative)):
                raise ValueError(f"⑥来源冻结失效：{section}/{relative}")
    for section in ("source_hash", "derived_contract", "transform_code",
                    "robustness_outputs", "robustness_evidence"):
        records = freeze.get(section)
        if records is None:
            continue
        if not isinstance(records, dict):
            raise ValueError(f"DATA_FREEZE.{section} 必须是对象")
        for relative, expected in records.items():
            if expected != sha(path_in(root, relative)):
                raise ValueError(f"⑥来源冻结依赖失效：{relative}")


def certify(root, reference):
    """Return one authorized scalar after runner, validation and freeze checks."""
    from lib.result_contract.core import metrics, pointer, read, snapshot
    from lib.result_contract.execution import execution_report

    root = Path(root).resolve()
    if (not isinstance(reference, dict)
            or set(reference) != {"source_type", "output_id", "field"}
            or reference.get("source_type") != "robustness"):
        raise ValueError("⑥来源须使用 source_type/output_id/field")
    output_id, field = reference.get("output_id"), reference.get("field")
    if not isinstance(output_id, str) or not isinstance(field, str):
        raise ValueError("⑥来源 output_id/field 必须是字符串")
    claim, authorized = _authorization(root, output_id)
    claim_id = claim["claim_id"]
    declaration = authorized["fields"].get(field)
    if not isinstance(declaration, dict):
        raise ValueError("⑥来源字段未获预授权")
    outputs = _read(root, OUTPUTS)
    if type(outputs.get("schema_version")) is not int or outputs["schema_version"] != 1:
        raise ValueError("ROBUSTNESS_OUTPUTS 使用 schema_version=1")
    records = [row for row in outputs.get("outputs") or []
               if isinstance(row, dict) and row.get("id") == output_id]
    if len(records) != 1:
        raise ValueError("⑥输出必须有唯一登记")
    output = records[0]
    fields = output.get("fields")
    if (output.get("kind") != "new_result" or output.get("claim_id") != claim_id
            or output.get("source") != authorized["source"]
            or output.get("registry") != authorized["registry"]
            or not isinstance(fields, list) or any(not isinstance(name, str) for name in fields)
            or len(fields) != len(set(fields)) or set(fields) != set(authorized["fields"])):
        raise ValueError("⑥输出登记与预授权不一致")
    _frozen(root, claim_id, authorized)
    registry = read(root, authorized["registry"])
    spec = read(root, registry["spec"])
    result = execution_report(root, spec=spec, registry=registry)
    if result["status"] != "PASS":
        raise ValueError("⑥执行证据无效：" + "; ".join(result["issues"]))
    receipt = registry["execution"]
    if receipt.get("stage") != "robustness":
        raise ValueError("⑥来源需要 robustness 阶段的实际execute记录")
    actual_metrics = metrics(root, spec)
    expected_snapshot = snapshot(root, spec["inputs"] + spec["scripts"] + [registry["spec"]]
                                 + [item["source"] for item in actual_metrics.values()])
    if (registry.get("metrics") != actual_metrics or registry.get("snapshot") != expected_snapshot
            or registry.get("problem_id") != spec.get("problem_id")
            or registry.get("run_id") != spec.get("run_id")):
        raise ValueError("⑥结果登记与实际执行输入、指标不一致")
    metric = actual_metrics.get(declaration["metric_id"])
    if (not isinstance(metric, dict) or metric["source"] != authorized["source"]
            or metric["pointer"] != declaration["pointer"] or metric["unit"] != declaration["unit"]
            or receipt["result_sha256"].get(authorized["source"]) != sha(path_in(root, authorized["source"]))):
        raise ValueError("⑥字段必须对应实际execute输出的同源、同pointer、同单位指标")
    value = pointer(read(root, authorized["source"]), declaration["pointer"])
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("⑥来源首版只认证execute登记的有限实数scalar")
    evidence = _read(root, EVIDENCE)
    if type(evidence.get("schema_version")) is not int or evidence["schema_version"] != 1:
        raise ValueError("ROBUSTNESS_EVIDENCE 使用 schema_version=1")
    measurements = [row for row in evidence.get("measurements") or []
                    if isinstance(row, dict) and row.get("output_id") == output_id
                    and row.get("field") == field]
    if len(measurements) != 1:
        raise ValueError("⑥字段缺唯一measurement")
    measured = measurements[0]
    if (measured.get("claim_id") != claim_id or measured.get("source") != authorized["source"]
            or measured.get("execution_id") != receipt["execution_id"]
            or type(measured.get("value")) not in (int, float) or measured["value"] != value):
        raise ValueError("⑥measurement与实际执行结果不一致")
    return value, declaration["unit"]
