# -*- coding: utf-8 -*-
"""The problem contract is per-run data; this module is the reusable checker.

``reports/PROBLEM_CONTRACT.json`` is written by ④ from the modeling report.
It names the coordinate systems, event definitions, delivery windows, claims,
physical constraints and figure semantics for *this* problem.  The shared code
below never contains a problem name, question number, unit, threshold or
coordinate symbol -- changing problems means replacing the contract, not
editing this package.
"""
from __future__ import annotations

import math
import re
from copy import deepcopy
from pathlib import Path

from lib.check_coverage import record_many, row

from .checks import run
from .common import BOUND_KINDS, issue, norm, read_json, read_text, valid_id
from .semantics import declared_features, run_v2

CONTRACT_REL = "reports/PROBLEM_CONTRACT.json"
ENABLED_REL = "config/problem_contract.json"
STAGES = ("code", "audit", "robustness", "drawio", "figreview", "write",
          "format", "cross", "verify", "all")
PAPER_STAGES = {"write", "format", "cross", "verify", "all"}
CHECK_STAGES = {"code", "audit", "robustness", "drawio", "figreview", "write",
                "format", "cross", "verify", "all"}
FAMILIES = ("coordinates", "events", "delivery", "claims", "physical",
            "figures", "benchmarks", "red_team")
SYSTEMS = {"physical", "material", "index", "normalized", "other"}
RELATIONS = {"first_below", "first_above"}
SEVERITIES = {"hard", "soft"}
BENCHMARK_MODES = {"absolute", "relative"}
RED_TEAM_VERDICTS = {"survived", "refuted", "open"}
RED_TEAM_TARGETS = {"code", "write"}


def enabled(root) -> bool:
    return (Path(root) / ENABLED_REL).is_file()


def _family_entries(contract: dict, name: str) -> list:
    value = contract.get(name)
    return value if isinstance(value, list) else []


def _anchor_problem(root: Path, anchor, label: str) -> str | None:
    if not isinstance(anchor, dict):
        return f"{label} 的 model_anchor 必须是对象 {{file, quote}}"
    rel, quote = anchor.get("file"), anchor.get("quote")
    if not isinstance(rel, str) or not rel.strip():
        return f"{label} 的 model_anchor 缺 file"
    if not isinstance(quote, str) or len(norm(quote)) < 4:
        return f"{label} 的 model_anchor 缺可核对的 quote"
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return f"{label} 的 model_anchor.file 跑出工作区：{rel}"
    if not path.is_file():
        return f"{label} 的 model_anchor.file 不存在：{rel}"
    text = read_text(root, rel)
    if norm(quote) not in norm(text):
        return (f"{label} 的 model_anchor.quote 在 {rel} 中找不到原文："
                f"{quote[:60]!r}")
    return None


def _entry_id(entry, label: str, seen: set, out: list) -> str | None:
    if not isinstance(entry, dict):
        out.append(issue(label, "code", f"{label} 必须是对象", "修契约"))
        return None
    eid = entry.get("id")
    if not valid_id(eid):
        out.append(issue(label, "code", f"{label}.id 非法：{eid!r}",
                         "id 须字母开头，2–64 位字母/数字/._-"))
        return None
    if eid in seen:
        out.append(issue(f"{eid}.duplicate", "code", f"契约 id 重复：{eid!r}",
                         "每个条目用唯一 id；家族之间也不能重名"))
        return None
    seen.add(eid)
    return eid


def check_structure(root: Path, contract: dict) -> list[dict]:
    root = Path(root).resolve()
    out = []
    if not isinstance(contract, dict):
        return [issue("contract.root", "code", "PROBLEM_CONTRACT.json 根节点必须是对象",
                      "按 docs/PROBLEM_CONTRACT.md 重写")]
    version = contract.get("schema_version")
    if type(version) is not int or version not in (1, 2):
        finding = issue("contract.schema", "code", "schema_version 必须为整数 1 或 2；未知版本不作语义推断",
                        "迁移到支持的契约版本后重新检查")
        finding["status"] = "UNVERIFIED"
        return [finding]
    problem_id = contract.get("problem_id")
    if not isinstance(problem_id, str) or not problem_id.strip():
        out.append(issue("contract.problem_id", "code",
                         "缺 problem_id", "写当前题目的稳定标识"))
    err = _anchor_problem(root, contract.get("model_anchor"), "contract")
    if err:
        out.append(issue("contract.model_anchor", "code", err,
                         "model_anchor 必须逐字指向建模报告；契约是数据，不能凭空写"))
    for key in ("registry", "figure_map", "paper"):
        value = contract.get(key)
        if value is not None and not isinstance(value, (str, list)):
            out.append(issue(f"contract.{key}", "code",
                             f"{key} 必须是路径字符串或路径列表", "修契约"))
    for key in ("coordinate_fields", "material_fields"):
        fields = contract.get(key)
        if fields is not None and (not isinstance(fields, list)
                                   or any(not isinstance(item, str) or not item
                                          for item in fields)):
            out.append(issue(f"contract.{key}", "code",
                             f"{key} 必须是非空字符串列表", "修契约"))
    seen = set()
    total = 0
    for family in FAMILIES:
        entries = _family_entries(contract, family)
        if contract.get(family) is not None and not isinstance(contract.get(family), list):
            out.append(issue(f"contract.{family}", "code",
                             f"{family} 必须是列表（没有就写 []）", "修契约"))
            continue
        total += len(entries)
        for pos, entry in enumerate(entries, 1):
            label = f"{family}[{pos}]"
            eid = _entry_id(entry, label, seen, out)
            if eid is None:
                continue
            tag = f"{family}.{eid}"
            extension_keys = (("unit", "xlabel_equals", "transform") if family == "figures" else
                              ("transform", "domain_by_time", "time_grid"))
            if version == 1 and any(key in entry for key in extension_keys):
                out.append(issue(f"{tag}.version", "code", "新语义字段需要 schema_version=2",
                                 "显式迁移契约版本；不能删除版本号回落到基础检查"))
            if family == "coordinates":
                _check_coordinate_structure(root, entry, tag, out)
            elif family == "events":
                _check_event_structure(entry, tag, out)
            elif family == "delivery":
                _check_delivery_structure(entry, tag, out)
            elif family == "claims":
                _check_claim_structure(entry, tag, out)
            elif family == "physical":
                _check_physical_structure(entry, tag, out)
            elif family == "figures":
                _check_figure_structure(entry, tag, out)
            elif family == "benchmarks":
                _check_benchmark_structure(entry, tag, out)
            elif family == "red_team":
                _check_red_team_structure(entry, tag, out)
    parameters = contract.get("parameters")
    if parameters is not None:
        if not isinstance(parameters, list):
            out.append(issue("contract.parameters", "code",
                             "parameters 必须是列表", "没有就省略或写 []"))
        else:
            param_seen: set[str] = set()
            for pos, entry in enumerate(parameters, 1):
                _check_parameter_structure(entry, f"parameters[{pos}]",
                                           param_seen, out)
    if total == 0:
        out.append(issue("contract.empty", "code",
                         "契约没有任何检查条目",
                         "每问至少登记能机械核对的一条；不适用的家族写 []"))
    return out


def migrate_v2(contract: dict) -> dict:
    """Copy a version-1 contract to version 2 without enabling extension checks."""
    if not isinstance(contract, dict) or type(contract.get("schema_version")) is not int or contract["schema_version"] != 1:
        raise ValueError("迁移输入必须是 schema_version=1 的契约")
    migrated = deepcopy(contract)
    if any(key in entry for family in ("coordinates", "delivery", "figures")
           for entry in migrated.get(family) or [] if isinstance(entry, dict)
           for key in (("unit", "xlabel_equals", "transform") if family == "figures" else
                       ("transform", "domain_by_time", "time_grid"))):
        raise ValueError("v1 契约含 v2 字段，先核对声明，不能自动迁移认证")
    migrated["schema_version"] = 2
    return migrated


def _check_parameter_structure(entry: dict, tag: str, seen: set, out: list) -> None:
    if not isinstance(entry, dict):
        out.append(issue(tag, "code", "parameter 必须是对象", "修契约"))
        return
    pid = entry.get("id")
    if not isinstance(pid, str) or not pid.strip():
        out.append(issue(f"{tag}.id", "code", "parameter 缺 id", "修契约"))
    elif pid in seen:
        out.append(issue(f"{tag}.id", "code", f"parameter id 重复：{pid!r}",
                         "每个参数唯一"))
    else:
        seen.add(pid)
    value = entry.get("value")
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value))):
        out.append(issue(f"{tag}.value", "code",
                         "parameter.value 必须是有限数值", "修契约"))
    unit = entry.get("unit")
    if not isinstance(unit, str) or not unit.strip():
        out.append(issue(f"{tag}.unit", "code",
                         "parameter.unit 必须是非空字符串", "修契约"))
    used_by = entry.get("used_by")
    if (not isinstance(used_by, list) or not used_by
            or any(not isinstance(item, str) or not item.strip() for item in used_by)):
        out.append(issue(f"{tag}.used_by", "code",
                         "parameter.used_by 必须是非空字符串数组", "写它用于哪些问/模块"))
    shared = entry.get("shared")
    if shared is not None and not isinstance(shared, bool):
        out.append(issue(f"{tag}.shared", "code",
                         "parameter.shared 必须是布尔值", "修契约"))
    if shared is True and isinstance(used_by, list) and len(used_by) < 2:
        out.append(issue(f"{tag}.shared", "code",
                         "shared=true 但 used_by 少于两个", "共享参数至少用于两处"))
    source = entry.get("source")
    if source is not None and (not isinstance(source, str) or not source.strip()):
        out.append(issue(f"{tag}.source", "code",
                         "parameter.source 必须是非空字符串", "修契约"))


def _check_coordinate_structure(root: Path, entry: dict, tag: str, out: list) -> None:
    artifact = entry.get("artifact")
    if not isinstance(artifact, str) or not artifact:
        out.append(issue(f"{tag}.artifact", "code", "坐标条目缺 artifact", "修契约"))
    system = entry.get("system")
    if system not in SYSTEMS:
        out.append(issue(f"{tag}.system", "code",
                         f"system 非法：{system!r}（合法值 {sorted(SYSTEMS)}）", "修契约"))
    if system in {"material", "normalized", "other"} and not entry.get("mapping"):
        out.append(issue(f"{tag}.mapping", "code",
                         f"system={system} 必须写 mapping", "写清列坐标与物理坐标的换算"))
    for key in ("header_row", "data_start_row", "axis_column"):
        value = entry.get(key)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool)
                                  or value < 1):
            out.append(issue(f"{tag}.{key}", "code", f"{key} 必须是正整数", "修契约"))
    values = entry.get("coordinate_values")
    if values is not None and (not isinstance(values, dict)
                               or not values.get("artifact")):
        out.append(issue(f"{tag}.coordinate_values", "code",
                         "coordinate_values 必须是 {artifact, pointer[, field|column]}",
                         "修契约"))
    span = entry.get("coordinate_columns")
    if span is not None:
        if isinstance(span, dict):
            start, end = span.get("start"), span.get("end")
            if not all(isinstance(item, int) and item >= 1 for item in (start, end)):
                out.append(issue(f"{tag}.coordinate_columns", "code",
                                 "coordinate_columns 需要正整数 start/end", "修契约"))
        elif not (isinstance(span, (list, tuple)) and len(span) == 2
                  and all(isinstance(item, int) and item >= 1 for item in span)):
            out.append(issue(f"{tag}.coordinate_columns", "code",
                             "coordinate_columns 需要 [start,end] 或 {start,end}", "修契约"))
    domain = entry.get("domain")
    if domain is not None:
        if not isinstance(domain, dict) or not any(
                isinstance(domain.get(k), (int, float)) and not isinstance(domain.get(k), bool)
                for k in ("min", "max")):
            out.append(issue(f"{tag}.domain", "code",
                             "domain 至少给数值 min 或 max", "修契约"))
    blank = entry.get("blank")
    if blank is not None:
        if isinstance(blank, str):
            if blank not in {"none", "allow"}:
                out.append(issue(f"{tag}.blank", "code",
                                 f"blank 非法：{blank!r}（合法值 'none'/'allow' 或对象）",
                                 "修契约"))
        elif isinstance(blank, dict):
            if not any(k in blank for k in ("ratio", "min", "max")):
                out.append(issue(f"{tag}.blank", "code",
                                 "blank 对象至少给 ratio/min/max", "修契约"))
            for key in ("ratio", "min", "max", "tolerance"):
                if key not in blank:
                    continue
                value = blank[key]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    out.append(issue(f"{tag}.blank.{key}", "code",
                                     f"blank.{key} 必须是非负数", "修契约"))
                elif key != "tolerance" and value > 1:
                    out.append(issue(f"{tag}.blank.{key}", "code",
                                     f"blank.{key} 是比例，必须在 0–1", "修契约"))
            low, high = blank.get("min"), blank.get("max")
            if (isinstance(low, (int, float)) and not isinstance(low, bool)
                    and isinstance(high, (int, float)) and not isinstance(high, bool)
                    and low > high):
                out.append(issue(f"{tag}.blank", "code",
                                 f"blank.min={low} 大于 blank.max={high}", "修契约"))
        else:
            out.append(issue(f"{tag}.blank", "code",
                             "blank 必须是 'none'/'allow' 或对象", "修契约"))
    span = entry.get("coordinate_columns")
    if isinstance(span, dict):
        start, end = span.get("start"), span.get("end")
        if isinstance(start, int) and isinstance(end, int) and end < start:
            out.append(issue(f"{tag}.coordinate_columns", "code",
                             f"coordinate_columns 的 end={end} 小于 start={start}", "修契约"))


def _check_event_structure(entry: dict, tag: str, out: list) -> None:
    if not isinstance(entry.get("record"), dict):
        out.append(issue(f"{tag}.record", "code",
                         "事件缺 record {artifact, pointer}", "修契约"))
    bracket = entry.get("bracket")
    if not isinstance(bracket, dict) or not all(k in bracket for k in
                                                ("lo", "hi", "value_lo", "value_hi")):
        out.append(issue(f"{tag}.bracket", "code",
                         "事件缺 bracket 的 lo/hi/value_lo/value_hi", "修契约"))
    relation = entry.get("relation")
    if relation not in RELATIONS:
        out.append(issue(f"{tag}.relation", "code",
                         f"relation 非法：{relation!r}"
                         f"（合法值 {sorted(RELATIONS)}）", "修契约"))
    elif entry.get("threshold") is None:
        out.append(issue(f"{tag}.threshold", "code",
                         f"relation={relation} 需要 threshold（数值或 {{artifact,pointer}}）",
                         "补 threshold，或删掉 relation"))
    for key in ("refine_step", "step_tolerance", "tolerance"):
        value = entry.get(key)
        if value is not None and (not isinstance(value, (int, float))
                                  or isinstance(value, bool) or value < 0):
            out.append(issue(f"{tag}.{key}", "code", f"{key} 必须是非负数", "修契约"))
    if entry.get("output_step") is None:
        out.append(issue(f"{tag}.output_step", "code",
                         "事件缺 output_step；无法核对输出网格", "修契约"))
    elif not isinstance(entry.get("table_step"), dict):
        out.append(issue(f"{tag}.table_step", "code",
                         "声明 output_step 时必须给 table_step（artifact/axis_column）",
                         "补 table_step，或删掉 output_step"))


def _check_delivery_structure(entry: dict, tag: str, out: list) -> None:
    if not isinstance(entry.get("artifact"), str) or not entry.get("artifact"):
        out.append(issue(f"{tag}.artifact", "code", "交付条目缺 artifact", "修契约"))
    if not isinstance(entry.get("axis_column"), int) or isinstance(entry.get("axis_column"), bool):
        out.append(issue(f"{tag}.axis_column", "code",
                         "交付条目缺 axis_column（1-based）", "修契约"))
    window = entry.get("window")
    if not isinstance(window, dict) or not any(
            isinstance(window.get(k), (int, float)) for k in ("start", "end")):
        out.append(issue(f"{tag}.window", "code",
                         "交付条目缺 window.start/end", "修契约"))
    rows = entry.get("expected_rows")
    if rows is not None and (not isinstance(rows, int) or isinstance(rows, bool) or rows < 1):
        out.append(issue(f"{tag}.expected_rows", "code",
                         "expected_rows 必须是正整数", "修契约"))


def _check_claim_structure(entry: dict, tag: str, out: list) -> None:
    if not isinstance(entry.get("metric"), str) or not entry.get("metric"):
        out.append(issue(f"{tag}.metric", "code", "claim 缺 metric", "指向 registry 的指标 id"))
    precision = entry.get("precision")
    if precision is not None and (not isinstance(precision, int)
                                  or isinstance(precision, bool) or not 0 <= precision <= 12):
        out.append(issue(f"{tag}.precision", "code",
                         "precision 必须是 0–12 的整数", "修契约"))
    absolute = entry.get("absolute")
    if absolute is not None and not isinstance(absolute, bool):
        out.append(issue(f"{tag}.absolute", "code",
                         "absolute 必须是布尔值", "修契约"))
    for key in ("claim_ids", "verification"):
        value = entry.get(key)
        if value is None:
            continue
        if (not isinstance(value, list) or not value
                or any(not isinstance(item, str) or not item.strip() for item in value)):
            out.append(issue(f"{tag}.{key}", "code",
                             f"{key} 必须是非空字符串数组", "修契约"))
        elif len(set(value)) != len(value):
            out.append(issue(f"{tag}.{key}", "code",
                             f"{key} 有重复项", "每个 claim/check 只写一次"))
    bound = entry.get("bound")
    if bound is not None:
        if not isinstance(bound, dict):
            out.append(issue(f"{tag}.bound", "code",
                             "bound 必须是 {kind, evidence, verified?} 对象", "修契约"))
            return
        kind = bound.get("kind")
        if kind not in BOUND_KINDS:
            out.append(issue(f"{tag}.bound.kind", "code",
                             f"bound.kind 非法：{kind!r}（合法值 {list(BOUND_KINDS)}）",
                             "mathematical 数学界 / feasible 可行界 / numerical 数值带 / empirical 经验界"))
        evidence = bound.get("evidence")
        if evidence is not None and (
                not isinstance(evidence, dict)
                or not isinstance(evidence.get("artifact"), str)
                or not evidence.get("artifact").strip()):
            out.append(issue(f"{tag}.bound.evidence", "code",
                             "bound.evidence 必须是 {artifact, pointer?}", "修契约"))
        if kind in {"mathematical", "feasible"} and evidence is None:
            out.append(issue(f"{tag}.bound.evidence", "code",
                             f"bound.kind={kind} 必须给证据文件；"
                             "数学界要有证明/证书，可行界要有可行构造",
                             "补 evidence.artifact/pointer"))
        if "verified" in bound and not isinstance(bound.get("verified"), bool):
            out.append(issue(f"{tag}.bound.verified", "code",
                             "bound.verified 必须是布尔值", "修契约"))


def _check_physical_structure(entry: dict, tag: str, out: list) -> None:
    if not entry.get("expr") and not entry.get("variable"):
        out.append(issue(f"{tag}.expr", "code",
                         "物理条目需要 expr 或 variable/min/max", "修契约"))
    if entry.get("severity", "hard") not in SEVERITIES:
        out.append(issue(f"{tag}.severity", "code",
                         f"severity 非法：{entry.get('severity')!r}", "hard 或 soft"))
    inputs = entry.get("inputs")
    if inputs is not None and not isinstance(inputs, dict):
        out.append(issue(f"{tag}.inputs", "code", "inputs 必须是 {变量: 输入} 对象", "修契约"))
    elif isinstance(inputs, dict):
        for name, spec in inputs.items():
            if not isinstance(spec, dict) or not spec.get("artifact"):
                out.append(issue(f"{tag}.inputs.{name}", "code",
                                 f"输入 {name!r} 必须是 {{artifact, pointer}}", "修契约"))


def _check_figure_structure(entry: dict, tag: str, out: list) -> None:
    for key in ("figure_id", "panel_id"):
        if not isinstance(entry.get(key), str) or not entry.get(key):
            out.append(issue(f"{tag}.{key}", "code", f"图条目缺 {key}", "修契约"))
    if entry.get("x_kind") is not None and entry.get("x_kind") not in SYSTEMS:
        out.append(issue(f"{tag}.x_kind", "code",
                         f"x_kind 非法：{entry.get('x_kind')!r}", "修契约"))
    if entry.get("additive") is not None and not isinstance(entry.get("additive"), bool):
        out.append(issue(f"{tag}.additive", "code", "additive 必须是布尔值", "修契约"))


def _check_benchmark_structure(entry: dict, tag: str, out: list) -> None:
    if not isinstance(entry.get("metric"), str) or not entry.get("metric"):
        out.append(issue(f"{tag}.metric", "code", "benchmark 缺 metric", "指向 registry 的指标 id"))
    value = entry.get("reference_value")
    if (not isinstance(value, (int, float)) or isinstance(value, bool)
            or not math.isfinite(float(value))):
        out.append(issue(f"{tag}.reference_value", "code",
                         "benchmark 缺有限数值 reference_value", "修契约"))
    mode = entry.get("mode", "relative")
    if mode not in BENCHMARK_MODES:
        out.append(issue(f"{tag}.mode", "code",
                         f"mode 非法：{mode!r}（absolute/relative）", "修契约"))
    tol = entry.get("tolerance")
    if (not isinstance(tol, (int, float)) or isinstance(tol, bool)
            or not math.isfinite(float(tol)) or tol < 0):
        out.append(issue(f"{tag}.tolerance", "code",
                         "benchmark 的 tolerance 必须是非负有限数", "修契约"))
    source = entry.get("source")
    if not isinstance(source, dict) or not any(
            isinstance(source.get(key), str) and source.get(key).strip()
            for key in ("file", "url")):
        out.append(issue(f"{tag}.source", "code",
                         "benchmark 必须有 source.file 或 source.url", "参考值不能无来源"))
    elif source.get("file") and not (isinstance(source.get("quote"), str)
                                     and source.get("quote").strip()):
        out.append(issue(f"{tag}.source.quote", "code",
                         "source.file 必须配 quote；参考值要能逐字核对", "补原文片段"))


def _check_red_team_structure(entry: dict, tag: str, out: list) -> None:
    if not isinstance(entry.get("claim_id"), str) or not entry.get("claim_id"):
        out.append(issue(f"{tag}.claim_id", "code", "red_team 缺 claim_id", "指向 claims 的 id"))
    for key in ("attack", "evidence"):
        if not isinstance(entry.get(key), str) or not entry.get(key).strip():
            out.append(issue(f"{tag}.{key}", "code", f"red_team 缺 {key}", "修契约"))
    verdict = entry.get("verdict")
    if verdict not in RED_TEAM_VERDICTS:
        out.append(issue(f"{tag}.verdict", "code",
                         f"verdict 非法：{verdict!r}（survived/refuted/open）", "修契约"))
    target = entry.get("target")
    if target is not None and target not in RED_TEAM_TARGETS:
        out.append(issue(f"{tag}.target", "code",
                         f"target 非法：{target!r}（code/write）", "修契约"))
    if verdict in {"refuted", "open"} and entry.get("residual_risk") not in {"low", "medium", "high"}:
        out.append(issue(f"{tag}.residual_risk", "code",
                         "refuted/open 必须写 residual_risk=low/medium/high", "修契约"))


def paper_text(root: Path, contract: dict) -> str | None:
    # English templates put the Summary in blocks/summary.tex; CUMCM uses
    # blocks/abstract.tex.  Both are paper-facing prose and must be covered by
    # the contract's paper_* checks.
    value = contract.get("paper", ["paper/sections", "paper/blocks/summary.tex",
                                   "paper/blocks/abstract.tex"])
    paths = value if isinstance(value, list) else [value]
    chunks = []
    for rel in paths:
        if not isinstance(rel, str) or not rel:
            continue
        path = Path(root) / rel
        if path.is_file():
            chunks.append(read_text(root, rel))
        elif path.is_dir():
            for item in sorted(path.rglob("*.tex")):
                chunks.append(read_text(root, item.relative_to(root).as_posix()))
    if not chunks:
        return None
    text = "\n".join(chunks)
    # Contract tokens must be visible prose, not a LaTeX comment.
    return re.sub(r"(?<!\\)%.*$", "", text, flags=re.MULTILINE)


def _has_paper_checks(contract: dict) -> bool:
    for family in FAMILIES:
        for entry in _family_entries(contract, family):
            if not isinstance(entry, dict):
                continue
            if any(str(key).startswith("paper_") and value
                   for key, value in entry.items()):
                return True
            if entry.get("header_ambiguous") and (
                    entry.get("paper_caption_contains")
                    or entry.get("paper_caption_contains_en")):
                return True
    return False


def load(root) -> tuple[dict | None, list[dict]]:
    root = Path(root).resolve()
    path = root / CONTRACT_REL
    if not path.is_file():
        return None, []
    try:
        data = read_json(root, CONTRACT_REL)
    except Exception as exc:  # noqa: BLE001 - report the real decoding problem
        return None, [issue("contract.read", "code",
                            f"{CONTRACT_REL} 不可读：{exc}",
                            "重写为合法 JSON（UTF-8）")]
    return data, []


def validate(root, stage: str = "all", contract_rel: str | None = None) -> list[dict]:
    root = Path(root).resolve()
    stage = str(stage or "all").lower()
    if stage not in STAGES:
        raise ValueError(f"stage 必须是 {STAGES} 之一，收到 {stage!r}")
    rel = contract_rel or CONTRACT_REL
    if rel != CONTRACT_REL:
        path = root / rel
        if not path.is_file():
            return [issue("contract.missing", "code", f"缺 {rel}", "写问题契约")]
        try:
            contract = read_json(root, rel)
        except Exception as exc:  # noqa: BLE001
            return [issue("contract.read", "code", f"{rel} 不可读：{exc}",
                          "重写为合法 JSON（UTF-8）")]
        issues = []
    else:
        contract, issues = load(root)
    if contract is None:
        if issues:
            return issues
        if enabled(root) and stage in CHECK_STAGES:
            return [issue("contract.missing", "code",
                          f"启用了问题契约但缺 {CONTRACT_REL}",
                          "④ 从建模报告写 reports/PROBLEM_CONTRACT.json；"
                          "不适用的家族写 []，不能整份缺省")]
        return []
    issues = check_structure(root, contract) + issues
    if not isinstance(contract, dict):
        return issues
    if any(item.get("id") == "contract.schema" for item in issues):
        return issues
    paper = paper_text(root, contract)
    if stage in PAPER_STAGES and paper is None and _has_paper_checks(contract):
        issues.append(issue("contract.paper", "write",
                            "契约声明了论文表注/措辞检查，但找不到 paper/sections",
                            "⑨ 先写论文正文；或在契约里删掉尚未要求的 paper_* 字段"))
    issues += run(root, contract, stage, paper)
    issues += run_v2(root, contract, stage)
    return issues


def problems(root, stage: str = "all", contract_rel: str | None = None,
             hard_only: bool = False) -> list[str]:
    return [f"[{item['severity']}/{item['target']}] {item['id']}: {item['evidence']}"
            for item in validate(root, stage, contract_rel)
            if not hard_only or item["severity"] == "hard"]


def hard_problems(root, stage: str = "all", contract_rel: str | None = None) -> list[str]:
    return problems(root, stage, contract_rel, hard_only=True)


def report(root, stage="all", contract_rel=None):
    """Return findings and the scope actually covered by this validation call."""
    root = Path(root).resolve()
    findings = validate(root, stage, contract_rel)
    rel = contract_rel or CONTRACT_REL
    contract, read_error = None, None
    try:
        if (root / rel).is_file():
            contract = read_json(root, rel)
    except (OSError, ValueError, TypeError) as exc:
        read_error = str(exc)
    hard = [item for item in findings if item["severity"] == "hard"]
    unverified = any(item.get("status") == "UNVERIFIED" for item in hard)
    if contract is None and not findings:
        status, reason = "NOT_APPLICABLE", "not_enabled_and_not_declared"
    elif read_error:
        status, reason = "UNVERIFIED", f"contract_read_error: {read_error}"
    elif unverified:
        status, reason = "UNVERIFIED", "; ".join(item["evidence"] for item in hard)
    else:
        status, reason = ("FAIL", "contract_findings") if hard else ("PASS", "declared_contract_scope")
    coverage = [row("problem_contract", "problem_contract", status, reason,
                    required=enabled(root))]
    schema_known = (isinstance(contract, dict) and type(contract.get("schema_version")) is int
                    and contract.get("schema_version") in (1, 2))
    if schema_known and not any(item["id"] == "contract.schema" for item in findings):
        for feature in declared_features(contract, stage):
            matches = [item for item in hard
                       if item["id"] == feature["id"] or item["id"].startswith(feature["id"] + ".")]
            if matches:
                state = "UNVERIFIED" if any(item.get("status") == "UNVERIFIED" for item in matches) else "FAIL"
                why = "; ".join(item["evidence"] for item in matches)
            elif not feature["applicable"] or feature["reason"] == "strict_disabled":
                state, why = "NOT_APPLICABLE", feature["reason"]
            else:
                state, why = "PASS", "declared_values_checked"
            coverage.append(row("problem_contract", feature["id"], state, why,
                                required=feature["applicable"] and feature["reason"] != "strict_disabled"))
    return {"stage": stage, "status": status, "ok": not hard,
            "issues": findings, "coverage": coverage}


def floor(root, stage: str):
    """Gate decision: hard findings only; soft advisories stay in the CLI output."""
    if not enabled(root):
        return None
    if str(stage).lower() not in CHECK_STAGES:
        return None
    try:
        result = report(root, stage)
        record_many(result["coverage"])
        hard = [item for item in result["issues"] if item["severity"] == "hard"]
    except Exception as exc:  # noqa: BLE001 - a checker crash must not kill the driver
        record_many([row("problem_contract", "problem_contract", "UNVERIFIED",
                         f"checker_error: {exc}", required=True)])
        return {"status": "FAIL", "reason": "problem_contract_error", "target": "code",
                "issues": [{"id": "problem_contract_error", "severity": "hard",
                            "category": "implementation",
                            "evidence": f"problem contract checker failed: {exc}",
                            "fix": "修 reports/PROBLEM_CONTRACT.json 的结构或 checker 的输入适配",
                            "recheck": f"python -m lib.problem_contract --root . --stage {stage}"}]}
    if not hard:
        return None
    targets = {item["target"] for item in hard}
    if "code" in targets:
        target = "code"
    elif "drawio" in targets:
        target = "drawio"
    else:
        target = "write"
    return {
        "status": "UNVERIFIED" if any(item.get("status") == "UNVERIFIED" for item in hard) else "NEEDS_FIX",
        "reason": "problem_contract_unverified" if any(item.get("status") == "UNVERIFIED" for item in hard) else "problem_contract_failed",
        "target": target,
        "issues": [{
            "id": item["id"],
            "severity": "hard",
            "category": {"code": "implementation", "drawio": "diagram",
                         "write": "claim"}.get(item["target"], "implementation"),
            "evidence": item["evidence"],
            "fix": item["fix"],
            "recheck": f"python -m lib.problem_contract --root . --stage {stage}",
        } for item in hard],
    }
