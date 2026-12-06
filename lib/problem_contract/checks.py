# -*- coding: utf-8 -*-
"""Generic checks driven by ``reports/PROBLEM_CONTRACT.json``.

Each function consumes only declared data.  There is intentionally no branch on
a problem name, question number, unit string or threshold: those belong in the
contract, so the same code can run on a different competition problem.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from .common import (BOUND_KINDS, issue, missing_tokens, norm, pointer,
                     read_json, read_text, text_has)
from .expr import ExpressionError, evaluate
from .tables import (axis_step, blank_stats, column_span, numeric_column,
                     numeric_headers, read_table)

PAPER_STAGES = {"write", "format", "cross", "verify", "all"}
BOUND_WORDS = ("上界", "下界", "upper bound", "lower bound",
               "upper-bound", "lower-bound")
FIGURE_STAGES = {"drawio", "figreview", "write", "format", "cross", "verify", "all"}
RESULT_STAGES = {"code", "audit", "robustness", "write", "format", "cross", "verify", "all"}


def _num(value, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} is not a number: {value!r}")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{label} is not finite")
    return value


def _finite_float(value, label: str) -> float:
    """Registry values are stored as strings; accept them, but not NaN/inf."""
    if isinstance(value, bool):
        raise ValueError(f"{label} is not a number: {value!r}")
    try:
        value = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} is not a number: {value!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"{label} is not finite")
    return value


def _resolve_num(root: Path, spec, label: str, default_artifact: str | None = None) -> float:
    if isinstance(spec, (int, float)) and not isinstance(spec, bool):
        return _num(spec, label)
    if isinstance(spec, str) and default_artifact:
        value = pointer(read_json(root, default_artifact), spec)
        return _num(value, label)
    if not isinstance(spec, dict):
        raise ValueError(f"{label} must be a number or {{artifact, pointer}}")
    artifact = spec.get("artifact", default_artifact)
    if not artifact:
        raise ValueError(f"{label} needs artifact")
    value = pointer(read_json(root, artifact), spec.get("pointer", ""))
    return _num(value, label)


def _resolve_value(root: Path, spec: dict):
    if not isinstance(spec, dict) or not spec.get("artifact"):
        raise ValueError("input must be {artifact, pointer[, column|field]}")
    value = pointer(read_json(root, spec["artifact"]), spec.get("pointer", ""))
    if "field" in spec:
        field = spec["field"]
        if not isinstance(value, list):
            raise ValueError("field extraction needs a list")
        value = [row.get(field) if isinstance(row, dict) else None for row in value]
    if "column" in spec:
        column = spec["column"]
        if not isinstance(column, int) or column < 1:
            raise ValueError("column must be a positive integer (1-based)")
        if not isinstance(value, list):
            raise ValueError("column extraction needs a list of rows")
        out = []
        for row in value:
            if isinstance(row, (list, tuple)) and len(row) >= column:
                out.append(row[column - 1])
        value = out
    if isinstance(value, list):
        value = [item for item in value if item is not None]
    return value


def _paper_issue(issue_id: str, evidence: str, fix: str) -> dict:
    return issue(issue_id, "write", evidence, fix)


_CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")


def _english_paper(text) -> bool:
    return bool(text) and not _CJK_RE.search(str(text))


def _language_neutral(tokens, text) -> list:
    """English paper cannot match Chinese anchor words; keep numeric/symbol anchors."""
    if not _english_paper(text):
        return list(tokens)
    return [t for t in tokens if not _CJK_RE.search(str(t))]


def _paper_values(entry, key: str, text) -> list:
    """Pick the language-specific anchor list for the current paper.

    Contracts may declare ``<key>_en`` next to the Chinese anchors.  Without
    it, an English paper keeps only the language-neutral numeric/symbol anchors;
    a Chinese paper keeps the original list unchanged.
    """
    raw = entry.get(key) or []
    if not isinstance(raw, list):
        return []
    if not _english_paper(text):
        return raw
    english = entry.get(f"{key}_en")
    if isinstance(english, list) and english:
        return english
    return _language_neutral(raw, text)


def _paper_missing(text, tokens, issue_id: str, where: str) -> list[dict]:
    tokens = _language_neutral(tokens, text)
    missing = missing_tokens(text, tokens)
    if not missing:
        return []
    return [_paper_issue(issue_id,
                         f"{where} 没有覆盖契约要求的表述：{missing}",
                         "在论文对应表注/方法段/结论里写出这些声明；不能只改结果文件")]


# coordinates


def check_coordinates(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    out = []
    for entry in contract.get("coordinates") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        table = None
        try:
            table = read_table(root, entry["artifact"], entry)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            # 长表只声明 coordinate_values 时，artifact 可以不是二维表；只有表头类
            # 检查才强制要求能按表读取。
            needs_table = any(entry.get(key) for key in
                              ("header_contains", "header_forbidden", "surface_header",
                               "coordinate_columns"))
            if needs_table or not isinstance(entry.get("coordinate_values"), dict):
                out.append(issue(f"{eid}.artifact", "code",
                                 f"坐标表读不出来：{exc}",
                                 "修表或修契约的 artifact/sheet/header_row"))
                continue
        headers = table["headers"] if table else []
        joined = "\n".join(headers)
        for token in entry.get("header_contains") or []:
            if not text_has(joined, token):
                out.append(issue(f"{eid}.header", "code",
                                 f"表头缺契约要求的标记 {token!r}；实际表头：{headers[:6]}",
                                 "按题面模板补表头；若模板不同则改契约的 header_contains"))
        for token in entry.get("header_forbidden") or []:
            if text_has(joined, token):
                out.append(issue(f"{eid}.header", "code",
                                 f"表头出现契约禁止的标记 {token!r}；实际表头：{headers[:6]}",
                                 "改表头或修契约；不要让表头暗示另一种坐标口径"))
        system = entry.get("system")
        if system in {"material", "normalized", "other"} and not entry.get("mapping"):
            out.append(issue(f"{eid}.mapping", "code",
                             f"system={system} 必须写 mapping（列坐标与物理坐标的换算）",
                             "在契约里写清列坐标与物理坐标的换算；论文表注也要用同一句"))
        domain = entry.get("domain")
        if isinstance(domain, dict):
            values = []
            if isinstance(entry.get("coordinate_values"), dict):
                try:
                    raw = _resolve_value(root, entry["coordinate_values"])
                    values = []
                    for item in raw if isinstance(raw, list) else [raw]:
                        try:
                            values.append(float(item))
                        except (TypeError, ValueError):
                            continue
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    out.append(issue(f"{eid}.domain", "code",
                                     f"coordinate_values 读不出来：{exc}",
                                     "检查 coordinate_values 的 artifact/pointer/field"))
            else:
                span = entry.get("coordinate_columns")
                if isinstance(span, dict):
                    start, end = span.get("start", 1), span.get("end", len(headers))
                elif isinstance(span, (list, tuple)) and len(span) == 2:
                    start, end = span
                else:
                    start, end = 1, len(headers)
                values = numeric_headers(table, int(start), int(end))
            if not values:
                out.append(issue(f"{eid}.domain", "code",
                                 "坐标列没有可解析的数值",
                                 "检查 coordinate_columns/coordinate_values 是否指到坐标值"))
            else:
                tol = float(entry.get("tolerance", 1e-6))
                lo = domain.get("min")
                hi = domain.get("max")
                if isinstance(lo, (int, float)) and min(values) < lo - tol:
                    out.append(issue(f"{eid}.domain", "code",
                                     f"坐标最小值 {min(values)} 小于契约下界 {lo}",
                                     "修表或修契约的 domain"))
                if isinstance(hi, (int, float)) and max(values) > hi + tol:
                    out.append(issue(f"{eid}.domain", "code",
                                     f"坐标最大值 {max(values)} 大于契约上界 {hi}",
                                     "修表或修契约的 domain（表面列是否被算进数值列？）"))
        surface = entry.get("surface_header")
        if surface:
            nonempty = [h for h in headers if h != ""]
            if not nonempty or nonempty[-1] != surface:
                out.append(issue(f"{eid}.surface", "code",
                                 f"末列表头不是契约声明的 {surface!r}；实际末列 {nonempty[-1:]}",
                                 "按模板把末列写成表面列，或改契约"))
        blank_spec = entry.get("blank")
        if blank_spec is not None:
            if table is None:
                out.append(issue(f"{eid}.blank", "code",
                                 "blank 规则需要二维结果表；当前条目只有 coordinate_values",
                                 "改用二维表，或删除 blank 规则"))
            else:
                span = entry.get("coordinate_columns")
                last = column_span(table)[1]
                if isinstance(span, dict):
                    start = int(span.get("start", 2))
                    end = int(span.get("end", last))
                elif isinstance(span, (list, tuple)) and len(span) == 2:
                    start, end = int(span[0]), int(span[1])
                else:
                    start = 2 if entry.get("axis_column", 1) == 1 else 1
                    end = last
                if end < start:
                    out.append(issue(f"{eid}.blank", "code",
                                     f"blank 统计列区间非法：{start}..{end}",
                                     "修 coordinate_columns 的 start/end"))
                else:
                    blank, total, first = blank_stats(table, start, end)
                    actual = (blank / total) if total else 0.0
                    if blank_spec == "none":
                        if blank:
                            out.append(issue(
                                f"{eid}.blank", "code",
                                f"坐标区有 {blank}/{total} 个空白格（首个在第 {first[0]} 行第 "
                                f"{first[1]} 列），契约要求无空白",
                                "按模板填满，或把 blank 改成允许的空白规则"))
                    elif isinstance(blank_spec, dict):
                        tol = float(blank_spec.get("tolerance", 0.005))
                        expected = blank_spec.get("ratio")
                        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
                            if abs(actual - float(expected)) > tol:
                                out.append(issue(
                                    f"{eid}.blank", "code",
                                    f"坐标区空白比例 {actual:.2%}（{blank}/{total}），"
                                    f"契约要求 {float(expected):.2%} ± {tol:.2%}",
                                    "按题面的留空规则填/留空；不要全填或全空"))
                        low = blank_spec.get("min")
                        high = blank_spec.get("max")
                        if isinstance(low, (int, float)) and not isinstance(low, bool) \
                                and actual < float(low) - tol:
                            out.append(issue(
                                f"{eid}.blank", "code",
                                f"坐标区空白比例 {actual:.2%} 低于契约下限 {float(low):.2%}",
                                "检查是否把域外格也填了值"))
                        if isinstance(high, (int, float)) and not isinstance(high, bool) \
                                and actual > float(high) + tol:
                            out.append(issue(
                                f"{eid}.blank", "code",
                                f"坐标区空白比例 {actual:.2%} 高于契约上限 {float(high):.2%}",
                                "检查是否漏填了域内格"))
        if paper_active:
            caption_tokens = _paper_values(entry, "paper_caption_contains", paper)
            out += _paper_missing(paper, caption_tokens,
                                  f"{eid}.paper_caption", f"坐标表 {eid} 的表注")
            if entry.get("header_ambiguous") and not (
                    entry.get("paper_caption_contains")
                    or entry.get("paper_caption_contains_en")):
                out.append(issue(f"{eid}.paper_caption", "write",
                                 "header_ambiguous=true 但契约没有给 paper_caption_contains(_en)",
                                 "在契约里列出表注必须解释的符号/换算，再由 ⑨ 写进表注"))
        elif entry.get("header_ambiguous"):
            out.append(issue(f"{eid}.paper_caption", "write",
                             "结果表头沿用模板且列义有歧义；论文表注必须解释换算"
                             f"（契约要求 {_paper_values(entry, 'paper_caption_contains', paper)}）",
                             "⑨ 写表注时按契约解释列义；本提示不挡当前阶段",
                             severity="soft"))
    return out


# events


def _bracket_value(root: Path, bracket: dict, key: str, label: str) -> float:
    if key not in bracket:
        raise ValueError(f"{label}.{key} is missing")
    value = bracket[key]
    default = bracket.get("artifact")
    return _resolve_num(root, value, f"{label}.{key}", default_artifact=default)


def check_events(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    out = []
    for entry in contract.get("events") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        try:
            record = _resolve_num(root, entry["record"], f"{eid}.record")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            out.append(issue(f"{eid}.record", "code",
                             f"事件结果读不出来：{exc}", "检查 record 的 artifact/pointer"))
            continue
        bracket = entry.get("bracket")
        if isinstance(bracket, dict):
            try:
                lo = _bracket_value(root, bracket, "lo", f"{eid}.bracket")
                hi = _bracket_value(root, bracket, "hi", f"{eid}.bracket")
                value_lo = _bracket_value(root, bracket, "value_lo", f"{eid}.bracket")
                value_hi = _bracket_value(root, bracket, "value_hi", f"{eid}.bracket")
            except (OSError, ValueError, KeyError, TypeError) as exc:
                out.append(issue(f"{eid}.bracket", "code",
                                 f"事件 bracket 读不出来：{exc}",
                                 "检查 bracket 的 lo/hi/value_lo/value_hi"))
            else:
                tol = float(entry.get("tolerance", 1e-6))
                if hi < lo:
                    out.append(issue(f"{eid}.bracket", "code",
                                     f"bracket 上界 {hi} 小于下界 {lo}", "修事件定位"))
                refine = entry.get("refine_step")
                if isinstance(refine, (int, float)) and not isinstance(refine, bool):
                    width = hi - lo
                    if width > float(refine) * (1 + tol) + tol:
                        out.append(issue(f"{eid}.refine", "code",
                                         f"bracket 宽度 {width} 超过声明的细化步长 {refine} s",
                                         "按声明在最后一个粗步内细化到 refine_step"))
                threshold = entry.get("threshold")
                threshold_ok = (isinstance(threshold, (int, float))
                                and not isinstance(threshold, bool))
                if isinstance(threshold, dict):
                    try:
                        threshold = _resolve_num(root, threshold, f"{eid}.threshold")
                        threshold_ok = True
                    except (OSError, ValueError, KeyError, TypeError) as exc:
                        out.append(issue(f"{eid}.threshold", "code",
                                         f"阈值读不出来：{exc}", "修 threshold"))
                        threshold = None
                relation = entry.get("relation")
                if (relation in {"first_below", "first_above"}
                        and threshold is not None and not threshold_ok):
                    out.append(issue(f"{eid}.threshold", "code",
                                     f"relation={relation} 需要可读的 threshold，"
                                     f"实际是 {entry.get('threshold')!r}",
                                     "补 threshold（数值或 {artifact,pointer}）"))
                elif threshold_ok:
                    ok = True
                    if relation == "first_below":
                        ok = value_lo > threshold >= value_hi
                    elif relation == "first_above":
                        ok = value_lo < threshold <= value_hi
                    if not ok and relation in {"first_below", "first_above"}:
                        out.append(issue(f"{eid}.crossing", "code",
                                         f"bracket 两端没有跨过阈值 {threshold}："
                                         f"lo={value_lo}, hi={value_hi}",
                                         "事件必须夹住首个穿越点；bracket 不能取错区间"))
                match = entry.get("record_matches", "hi")
                if match in {"lo", "hi"}:
                    target = lo if match == "lo" else hi
                    if abs(record - target) > tol * max(1.0, abs(target)):
                        out.append(issue(f"{eid}.record_matches", "code",
                                         f"record={record} 与 bracket {match}={target} 不一致",
                                         "记录的首个事件时刻必须等于 bracket 的对应端"))
        else:
            out.append(issue(f"{eid}.bracket", "code",
                             "事件必须给 bracket（lo/hi/value_lo/value_hi）",
                             "把事件定位的夹逼区间写进契约和结果"))
        step_spec = entry.get("output_step")
        table_step = entry.get("table_step")
        if step_spec is not None and isinstance(table_step, dict):
            try:
                output_step = _resolve_num(root, step_spec, f"{eid}.output_step")
                table = read_table(root, table_step["artifact"], table_step)
                column = int(table_step.get("axis_column", 1))
                step = axis_step(numeric_column(table, column))
                if step is None:
                    raise ValueError("time axis has fewer than two positive steps")
                tol = float(entry.get("step_tolerance", entry.get("tolerance", 1e-6)))
                if abs(step - output_step) > tol * max(1.0, abs(output_step)):
                    out.append(issue(f"{eid}.output_step", "code",
                                     f"结果表时间步长 {step} 与声明 {output_step} 不一致",
                                     "输出网格必须与事件契约的 output_step 一致"))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                out.append(issue(f"{eid}.output_step", "code",
                                 f"输出步长核对失败：{exc}",
                                 "检查 output_step/table_step 的 artifact 与列号"))
        if paper_active:
            out += _paper_missing(paper, _paper_values(entry, "paper_tokens", paper),
                                  f"{eid}.paper", f"事件 {eid} 的方法/结果段")
    return out


# delivery windows


def check_delivery(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    out = []
    for entry in contract.get("delivery") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        try:
            table = read_table(root, entry["artifact"], entry)
            column = int(entry.get("axis_column", 1))
            values = numeric_column(table, column)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            out.append(issue(f"{eid}.artifact", "code",
                             f"交付表读不出来：{exc}", "修交付表或契约"))
            continue
        if not values:
            out.append(issue(f"{eid}.axis", "code", "交付表时间轴没有数值",
                             "检查 axis_column 是否指到时间列"))
            continue
        first, last = min(values), max(values)
        window = entry.get("window") or {}
        tol = float(entry.get("tolerance", 1e-6))
        start, end = window.get("start"), window.get("end")
        if isinstance(start, (int, float)) and first < start - tol:
            out.append(issue(f"{eid}.window", "code",
                             f"交付表从 {first} 开始，早于契约窗口 {start}",
                             "修交付窗口或契约"))
        if isinstance(end, (int, float)) and last > end + tol:
            out.append(issue(f"{eid}.window", "code",
                             f"交付表到 {last} 结束，晚于契约窗口 {end}",
                             "修交付窗口或契约"))
        expected_rows = entry.get("expected_rows")
        if isinstance(expected_rows, int) and len(table["data"]) != expected_rows:
            out.append(issue(f"{eid}.rows", "code",
                             f"交付表数据行 {len(table['data'])}，契约要求 {expected_rows}",
                             "按题面网格补/删行，或修契约"))
        series = entry.get("series")
        if isinstance(series, dict):
            try:
                other = read_table(root, series["artifact"], series)
                other_values = numeric_column(other, int(series.get("axis_column", 1)))
                if other_values:
                    other_last = max(other_values)
                    if entry.get("full_series") is True:
                        if abs(other_last - last) > tol * max(1.0, abs(other_last)):
                            out.append(issue(f"{eid}.series", "code",
                                             f"交付表末端 {last} 与全程序列末端 {other_last} 不一致",
                                             "full_series=true 时两者必须同终点"))
                    elif entry.get("full_series") is False and last >= other_last - tol:
                        out.append(issue(f"{eid}.series", "code",
                                         f"交付表末端 {last} 没有落在全程序列 {other_last} 之前",
                                         "窗口交付必须声明它截到哪，不能冒充全程"))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                out.append(issue(f"{eid}.series", "code",
                                 f"全程序列读不出来：{exc}", "修 series 或契约"))
        scope = entry.get("model_scope")
        if isinstance(scope, dict):
            scope_artifact = scope.get("artifact")
            entry_artifact = entry.get("artifact")
            same_artifact = (
                isinstance(scope_artifact, str) and isinstance(entry_artifact, str)
                and Path(root, scope_artifact).resolve()
                == Path(root, entry_artifact).resolve())
            if same_artifact and entry.get("full_series") is not True:
                out.append(issue(f"{eid}.scope_self", "code",
                                 "窗口表的 model_scope 指向自身，但 full_series 不是 true",
                                 "model_scope 必须指向独立的全程序列，或声明 full_series=true"))
            try:
                value = _resolve_num(root, scope, f"{eid}.model_scope")
                required = scope.get("required_min")
                if isinstance(required, (int, float)) and value < required:
                    out.append(issue(f"{eid}.scope", "code",
                                     f"模型只到 {value}，契约要求至少 {required} 才覆盖全过程",
                                     "把模型/另一问的全程结果接到契约声明的 scope 上"))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                out.append(issue(f"{eid}.scope", "code",
                                 f"模型范围读不出来：{exc}", "修 model_scope"))
        if paper_active:
            out += _paper_missing(paper, _paper_values(entry, "paper_tokens", paper),
                                  f"{eid}.paper", f"交付 {eid} 的表注/方法段")
    return out


# claims and precision


def check_claims(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    out = []
    entries = contract.get("claims") or []
    if not entries:
        return out
    registry_rel = contract.get("registry", "results/registry.json")
    if not isinstance(registry_rel, str) or not registry_rel:
        return [issue("claims.registry", "code",
                      "registry 必须是单个路径字符串",
                      "把 registry 写成 results/registry.json 一类路径")]
    try:
        registry = read_json(root, registry_rel)
        metrics = registry["metrics"]
        if not isinstance(metrics, dict):
            raise ValueError("registry.metrics must be an object")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [issue("claims.registry", "code",
                      f"claim 契约需要可读的 {registry_rel}：{exc}",
                      "先 build 结果登记表，或删掉无依据的 claims 条目")]
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        metric_id = entry.get("metric")
        metric = metrics.get(metric_id)
        if not isinstance(metric, dict):
            out.append(issue(f"{eid}.metric", "code",
                             f"registry 里没有指标 {metric_id!r}", "改 claim.metric 或补登记"))
            continue
        unit = entry.get("unit")
        if unit is not None and str(unit) != str(metric.get("unit")):
            out.append(issue(f"{eid}.unit", "code",
                             f"claim 单位 {unit!r} 与 registry 的 {metric.get('unit')!r} 不一致",
                             "统一单位；相对量与绝对量不能混用同一个 claim"))
        precision = entry.get("precision")
        if isinstance(precision, int) and not isinstance(precision, bool):
            try:
                registered = int(metric.get("precision", 0))
            except (TypeError, ValueError):
                registered = 0
            if precision > registered:
                out.append(issue(f"{eid}.precision", "code",
                                 f"claim 声明 {precision} 位，registry 只保存 {metric.get('precision')} 位",
                                 "不要把显示位数当成精度；claim 的 precision 不能超过登记值"))
        if paper_active:
            out += _paper_missing(paper,
                                  _paper_values(entry, "paper_required_tokens", paper),
                                  f"{eid}.paper", f"claim {eid} 的结论段")
            patterns = _paper_values(entry, "paper_forbidden_patterns", paper)
            for pattern in patterns:
                try:
                    matched = re.search(str(pattern), paper or "")
                except re.error as exc:
                    out.append(issue(f"{eid}.paper_forbidden", "code",
                                     f"契约正则非法 /{pattern}/：{exc}",
                                     "修正 paper_forbidden_patterns"))
                    continue
                if matched:
                    out.append(_paper_issue(f"{eid}.paper_forbidden",
                                            f"论文命中契约禁止的表述 /{pattern}/",
                                            "改写为绝对/相对口径相符的表述，或删掉该句"))
        if entry.get("bound") is None:
            tokens = [str(item) for item in
                      _paper_values(entry, "paper_required_tokens", paper)]
            label = str(metric.get("label") or "")
            haystack = (label + " " + " ".join(tokens)).lower()
            if any(word in haystack for word in BOUND_WORDS):
                out.append(issue(
                    f"{eid}.bound_missing", "code",
                    "claim 的指标/论文措辞含上界或下界，但契约没有 bound.kind/evidence",
                    "补 bound.kind（mathematical/feasible/numerical/empirical）和证据；"
                    "单点解只能叫可行界或数值带"))
        bound = entry.get("bound")
        if isinstance(bound, dict):
            kind = bound.get("kind")
            evidence = bound.get("evidence")
            if isinstance(evidence, dict) and evidence.get("artifact"):
                rel = str(evidence["artifact"])
                try:
                    path = (root / rel).resolve()
                    if not path.is_relative_to(root.resolve()):
                        raise ValueError("evidence.artifact 跑出工作区")
                    if not path.is_file():
                        raise ValueError(f"证据文件不存在：{rel}")
                    pointer_text = evidence.get("pointer")
                    if pointer_text:
                        pointer(read_json(root, rel), str(pointer_text))
                except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                    out.append(issue(f"{eid}.bound.evidence", "code",
                                     f"bound.evidence 读不出来：{exc}",
                                     "补证据文件/指针，或把 kind 降为 numerical/empirical"))
            if kind == "mathematical" and bound.get("verified") is False:
                out.append(issue(f"{eid}.bound.verified", "code",
                                 "mathematical 界的证据标记为 verified=false",
                                 "先完成证明/核验，再标数学界；否则改成 feasible/numerical"))
            if paper_active and kind != "mathematical":
                for phrase in ("数学上界", "数学下界", "严格上界", "严格下界"):
                    if phrase in (paper or ""):
                        out.append(issue(f"{eid}.bound.paper", "write",
                                         f"claim {eid} 的 bound.kind={kind}，"
                                         f"但论文出现「{phrase}」",
                                         "只有 mathematical 才能写数学界；"
                                         "否则改成可行上界/数值带",
                                         severity="soft"))
    if paper_active:
        out += _precision_advisories(paper or "")
    return out


def _precision_advisories(text: str) -> list[dict]:
    """Flag display precision presented as numerical accuracy.

    This is a warning, not a hard gate: a paper may legitimately discuss the
    storage format.  The rule only fires when a sentence claims precision and
    has no display/storage qualifier.
    """
    out = []
    chunks = re.split(r"[。；\n]", text)
    for chunk in chunks:
        if not re.search(r"\d", chunk):
            continue
        display = re.search(r"四位小数|4\s*位小数|四位|four decimal", chunk, re.I)
        claim = re.search(r"精度|精确|稳定|准确|precision|accurate", chunk, re.I)
        qualifier = re.search(r"显示|写盘|格式|存储|输出格式|display|format|storage", chunk, re.I)
        if display and claim and not qualifier:
            out.append(issue("claims.display_precision", "write",
                             f"把显示位数写成精度：{norm(chunk)[:160]}",
                             "改为“结果保留四位小数仅作显示”，精度用误差带/GCI/收敛阶说明",
                             severity="soft"))
            if len(out) >= 3:
                break
    return out


# external benchmarks and red-team coverage


def _source_problem(root: Path, source, label: str) -> str | None:
    if not isinstance(source, dict):
        return f"{label} 的 source 必须是对象"
    rel, quote = source.get("file"), source.get("quote")
    url = source.get("url")
    if isinstance(rel, str) and rel:
        path = (root / rel).resolve()
        try:
            path.relative_to(root.resolve())
        except ValueError:
            return f"{label} 的 source.file 跑出工作区：{rel}"
        if not path.is_file():
            return f"{label} 的 source.file 不存在：{rel}"
        if not isinstance(quote, str) or len(norm(quote)) < 4:
            return f"{label} 的 source 缺 quote：参考值必须有可核对的原文"
        if norm(quote) not in norm(read_text(root, rel)):
            return f"{label} 的 source.quote 在 {rel} 中找不到：{quote[:60]!r}"
        return None
    if isinstance(url, str) and url.startswith(("http://", "https://")):
        return None
    return f"{label} 的 source 需要 file(+quote) 或 http(s) URL"


def check_benchmarks(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    entries = contract.get("benchmarks") or []
    if not entries:
        return []
    registry_rel = contract.get("registry", "results/registry.json")
    if not isinstance(registry_rel, str) or not registry_rel:
        return [issue("benchmarks.registry", "code",
                      "registry 必须是单个路径字符串", "修契约")]
    try:
        metrics = read_json(root, registry_rel)["metrics"]
        if not isinstance(metrics, dict):
            raise ValueError("registry.metrics must be an object")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [issue("benchmarks.registry", "code",
                      f"benchmark 需要可读的 {registry_rel}：{exc}",
                      "先 build 结果登记表")]
    out = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        metric_id = entry.get("metric")
        metric = metrics.get(metric_id)
        if not isinstance(metric, dict):
            out.append(issue(f"{eid}.metric", "code",
                             f"registry 里没有指标 {metric_id!r}", "补登记或修契约"))
            continue
        try:
            actual = _finite_float(metric.get("value"), f"{eid}.actual")
            reference = _finite_float(entry["reference_value"], f"{eid}.reference")
            tol = _finite_float(entry.get("tolerance", 0.0), f"{eid}.tolerance")
            if tol < 0:
                raise ValueError("tolerance 必须是非负数")
        except (TypeError, ValueError, KeyError) as exc:
            out.append(issue(f"{eid}.value", "code",
                             f"benchmark 数值不可读：{exc}",
                             "检查 registry/metric/reference_value/tolerance"))
            continue
        mode = entry.get("mode", "relative")
        diff = abs(actual - reference)
        limit = tol if mode == "absolute" else tol * max(abs(reference), 1e-12)
        if diff > limit + 1e-15:
            out.append(issue(f"{eid}.mismatch", "code",
                             f"指标 {metric_id} 实测 {actual} 与外部参考 {reference} 差 {diff}"
                             f"（{mode} 容差 {tol}）",
                             "修模型/实现，或说明参考值口径不同并改契约"))
        source_problem = _source_problem(root, entry.get("source"), f"{eid}.source")
        if source_problem:
            out.append(issue(f"{eid}.source", "code", source_problem,
                             "参考值必须有可核对来源；不能凭空写 benchmark"))
        if paper_active:
            out += _paper_missing(paper, _paper_values(entry, "paper_tokens", paper),
                                  f"{eid}.paper", f"benchmark {eid} 的对比段")
    return out


def check_red_team(root: Path, contract: dict, paper, paper_active: bool) -> list[dict]:
    entries = contract.get("red_team") or []
    if not entries:
        return []
    claims = {entry.get("id"): entry for entry in (contract.get("claims") or [])
              if isinstance(entry, dict) and entry.get("id")}
    out = []
    covered = set()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        claim_id = entry.get("claim_id")
        if claim_id not in claims:
            out.append(issue(f"{eid}.claim_id", "code",
                             f"red_team 指向不存在的 claim {claim_id!r}",
                             "claim_id 必须是 claims 家族里的 id"))
        else:
            covered.add(claim_id)
        verdict = entry.get("verdict")
        target = entry.get("target", "code")
        if verdict == "refuted":
            out.append(issue(f"{eid}.refuted", target,
                             f"red-team 攻击证伪了 claim {claim_id}：{entry.get('attack')}",
                             "修模型/实现或降级结论；不能把被证伪的 claim 写进论文"))
        elif verdict == "open":
            out.append(issue(f"{eid}.open", target,
                             f"red-team 还有未解决攻击（{entry.get('residual_risk', 'unknown')}）："
                             f"{entry.get('attack')}",
                             "补证据或把残余风险写进论文局限",
                             severity="soft"))
        if paper_active:
            out += _paper_missing(paper, _paper_values(entry, "paper_tokens", paper),
                                  f"{eid}.paper", f"red-team {eid} 的披露段")
    missing = sorted(set(claims) - covered)
    if missing:
        out.append(issue("red_team.coverage", "code",
                         f"red_team 已声明，但以下 claim 没有被攻击覆盖：{missing}",
                         "每条 claim 至少登记一次尝试证伪；攻击质量仍由 ⑤/⑫ 判"))
    return out


# physical constraints


def check_physical(root: Path, contract: dict) -> list[dict]:
    out = []
    for entry in contract.get("physical") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        severity = entry.get("severity", "hard")
        inputs = {}
        try:
            input_specs = entry.get("inputs") or {}
            if not isinstance(input_specs, dict):
                raise ValueError("inputs must be an object")
            for name, spec in input_specs.items():
                inputs[name] = _resolve_value(root, spec)
            if entry.get("expr"):
                result = evaluate(entry["expr"], inputs)
                if isinstance(result, (list, tuple)):
                    result = all(bool(item) for item in result)
                if not bool(result):
                    out.append(issue(f"{eid}.expr", "code",
                                     f"物理约束不成立：{entry['expr']}；"
                                     f"输入摘要 {_summarize(inputs)}",
                                     "修模型/实现，或把该约束降级为有证据的对照",
                                     severity=severity))
            else:
                variable = entry.get("variable")
                if not variable:
                    raise ValueError("physical entry needs expr or variable")
                value = inputs.get(variable)
                if value is None:
                    value = _resolve_value(root, entry["input"])
                values = value if isinstance(value, list) else [value]
                numeric = [float(item) for item in values
                           if isinstance(item, (int, float))
                           and not isinstance(item, bool)
                           and math.isfinite(float(item))]
                lo, hi = entry.get("min"), entry.get("max")
                lo_ok = (isinstance(lo, (int, float)) and not isinstance(lo, bool)
                         and math.isfinite(float(lo)))
                hi_ok = (isinstance(hi, (int, float)) and not isinstance(hi, bool)
                         and math.isfinite(float(hi)))
                if values and not numeric:
                    out.append(issue(f"{eid}.input", "code",
                                     f"{variable} 没有可核对的数值：{_summarize(inputs)}",
                                     "把输入改成数值列，或删掉该物理约束",
                                     severity=severity))
                else:
                    if lo_ok and min(numeric) < lo:
                        out.append(issue(f"{eid}.lower", "code",
                                         f"{variable} 最小值 {min(numeric)} 小于契约下界 {lo}",
                                         "修模型/实现或修契约", severity=severity))
                    if hi_ok and max(numeric) > hi:
                        out.append(issue(f"{eid}.upper", "code",
                                         f"{variable} 最大值 {max(numeric)} 大于契约上界 {hi}",
                                         "修模型/实现或修契约", severity=severity))
        except (OSError, ValueError, TypeError, KeyError, ExpressionError) as exc:
            out.append(issue(f"{eid}.input", "code",
                             f"物理约束无法核对：{exc}",
                             "修 expr/inputs；表达式只允许算术、比较、all/any/min/max/abs 等白名单函数"))
    return out


def _summarize(inputs: dict) -> str:
    parts = []
    for name, value in inputs.items():
        if isinstance(value, list):
            nums = [float(v) for v in value if isinstance(v, (int, float))]
            if nums:
                parts.append(f"{name}∈[{min(nums):.6g},{max(nums):.6g}]")
            else:
                parts.append(f"{name}[{len(value)}]")
        else:
            parts.append(f"{name}={value}")
    return ", ".join(parts[:6])


# figure semantics


def _figure_panels(root: Path, contract: dict) -> dict:
    index = {}
    rel = contract.get("figure_map", "reports/figure_map.json")
    if not isinstance(rel, str) or not rel:
        return index
    try:
        data = read_json(root, rel)
    except (OSError, ValueError):
        return index
    def add(figures):
        if isinstance(figures, dict):
            figures = list(figures.values())
        for figure in figures or []:
            if not isinstance(figure, dict):
                continue
            fid = figure.get("figure_id")
            for panel in figure.get("panels") or []:
                if isinstance(panel, dict):
                    index[(fid, panel.get("panel_id"))] = panel

    add(data.get("figures"))
    add(data.get("standalone_figures"))
    return index


def check_figures(root: Path, contract: dict, paper=None,
                  paper_active: bool = False) -> list[dict]:
    out = []
    panels = _figure_panels(root, contract)
    coordinate_fields = contract.get("coordinate_fields")
    coordinate_fields = set(coordinate_fields) if isinstance(coordinate_fields, list) else set()
    material_fields = contract.get("material_fields")
    material_fields = set(material_fields) if isinstance(material_fields, list) else set()
    for entry in contract.get("figures") or []:
        if not isinstance(entry, dict):
            continue
        eid = entry.get("id") or "entry"
        key = (entry.get("figure_id"), entry.get("panel_id"))
        panel = panels.get(key)
        if panel is None:
            out.append(issue(f"{eid}.panel", "drawio",
                             f"figure_map 里找不到面板 {key}",
                             "改契约的 figure_id/panel_id，或让 ⑦ 补该面板"))
            continue
        field_map = panel.get("field_map") or {}
        if not isinstance(field_map, dict):
            field_map = {}
        for role in ("x", "y", "z"):
            expected = entry.get(f"{role}_field")
            if expected is not None and field_map.get(role) != expected:
                out.append(issue(f"{eid}.{role}_field", "drawio",
                                 f"面板 {key} 的 {role} 轴绑定 {field_map.get(role)!r} "
                                 f"与契约 {expected!r} 不一致",
                                 "修 figure_map/spec 的字段绑定，不能只改轴标题"))
        options = panel.get("options") or {}
        if not isinstance(options, dict):
            options = {}
        for key_name, tokens in (("xlabel", entry.get("xlabel_contains") or []),
                                 ("ylabel", entry.get("ylabel_contains") or []),
                                 ("colorbar_label", entry.get("colorbar_contains") or [])):
            label = str(options.get(key_name) or "")
            missing = [str(t) for t in tokens if not text_has(label, str(t))]
            if missing:
                out.append(issue(f"{eid}.{key_name}", "drawio",
                                 f"面板 {key} 的 {key_name}={label!r} 缺 {missing}",
                                 "轴标题必须写清画的是什么量、什么单位"))
        if entry.get("role") == "spatial_profile":
            x_field = entry.get("x_field") or field_map.get("x")
            if x_field not in coordinate_fields:
                out.append(issue(f"{eid}.spatial_axis", "drawio",
                                 f"空间剖面图的 x 字段 {x_field!r} 不在契约的 coordinate_fields "
                                 f"{sorted(coordinate_fields)} 里",
                                 "空间剖面的横轴必须是半径/距离等空间坐标，不能换成时间或类别"))
        if entry.get("additive") and entry.get("forbid_percent", True):
            for key_name in ("ylabel", "colorbar_label", "zlabel"):
                label = str(options.get(key_name) or "")
                if "%" in label:
                    out.append(issue(f"{eid}.percent", "drawio",
                                     f"可加量面板 {key} 的 {key_name} 画成百分比：{label!r}",
                                     "绝对量用原单位；百分比只能画相对变化量"))
            for field in (entry.get("y_field"), entry.get("z_field")):
                if field and re.search(r"pct|percent", str(field), re.I):
                    out.append(issue(f"{eid}.percent", "drawio",
                                     f"可加量面板 {key} 绑定了百分比字段 {field!r}",
                                     "改绑绝对量字段，或把条目声明为 relative"))
        x_kind = entry.get("x_kind")
        xlabel = str(options.get("xlabel") or "")
        if x_kind == "physical" and entry.get("x_field") in material_fields \
                and not entry.get("mapping"):
            out.append(issue(f"{eid}.mapping", "drawio",
                             "x_kind=physical 但 x_field 不是物理坐标，契约必须写 mapping",
                             "写清列坐标与物理坐标的换算，并在轴标题/图注里体现"))
        if x_kind == "material" and re.search(r"物理|距离|半径|cm", xlabel) \
                and not entry.get("mapping"):
            out.append(issue(f"{eid}.mapping", "drawio",
                             f"x_kind=material 但轴标题写成 {xlabel!r}，契约没有 mapping",
                             "非物理坐标轴必须说明换算；否则轴标题与字段绑定矛盾"))
        if paper_active:
            out += _paper_missing(paper, _paper_values(entry, "paper_tokens", paper),
                                  f"{eid}.paper", f"图 {key} 的图注")
    return out


def run(root: Path, contract: dict, stage: str, paper) -> list[dict]:
    root = Path(root).resolve()
    out = []
    paper_active = stage in PAPER_STAGES and paper is not None
    if stage in RESULT_STAGES:
        out += check_coordinates(root, contract, paper, paper_active)
        out += check_events(root, contract, paper, paper_active)
        out += check_delivery(root, contract, paper, paper_active)
        out += check_claims(root, contract, paper, paper_active)
        out += check_benchmarks(root, contract, paper, paper_active)
        out += check_red_team(root, contract, paper, paper_active)
        out += check_physical(root, contract)
    if stage in FIGURE_STAGES:
        out += check_figures(root, contract, paper, paper_active)
    return out
