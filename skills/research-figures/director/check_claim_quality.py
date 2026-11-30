# -*- coding: utf-8 -*-
"""检查 CLAIMS.json 的 claim 质量。

对应 PHASE1C_CONTRACT.md 的 reports/CLAIMS.json 规则：
claim_type 枚举、evidence_refs 非空、拒绝纯视觉描述、一条 claim 只讲一个命题。
"""
from __future__ import annotations

import re

try:
    from check_common import (
        CLAIM_TYPES,
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        EVIDENCE_SHAPES,
        Report,
        check_schema_version,
        claim_where,
        input_path,
        is_text,
        load_input,
        preferred_families,
        run,
    )
except ModuleNotFoundError:  # 以 director.check_claim_quality 方式导入时
    from director.check_common import (
        CLAIM_TYPES,
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        EVIDENCE_SHAPES,
        Report,
        check_schema_version,
        claim_where,
        input_path,
        is_text,
        load_input,
        preferred_families,
        run,
    )

# 纯审美描述，无论是否带数字都不是命题。
_HARD_VISUAL = re.compile(r"(曲线|配色|排版|图面|图表|图像).{0,6}(好看|漂亮|美观|精美|酷炫)")

# 看/画/展示一类的动词；单独出现时只是描述图上有什么。
_VISUAL_PATTERNS = (
    re.compile(r"如图所示|见图\s*\d|图\s*\d+\s*(展示|显示|给出)"),
    re.compile(r"(可以|能够|能)(清晰|明显)?地?(看到|看出|观察到)"),
    re.compile(r"(展示|显示|呈现|绘制|画出|描绘)(了|出|着)?"),
    re.compile(r"\b(the|this|these)\s+(figure|plot|chart|panel|heatmap|contour)s?\b",
               re.IGNORECASE),
    re.compile(r"\b(is|are)\s+(shown|displayed|plotted|visualized)\b", re.IGNORECASE),
    re.compile(r"\b(visuali[sz]es?|illustrates?|depicts?|displays?|shows?)\b", re.IGNORECASE),
)

# 有这些词才说明 claim 在讲“谁和谁怎么变/差在哪”，而不是“图上画了什么”。
_RELATION_PATTERNS = (
    re.compile(r"高于|低于|大于|小于|多于|少于|优于|劣于|早于|晚于|强于|弱于"),
    re.compile(r"增加|减少|升高|降低|上升|下降|增大|减小|变大|变小|收缩|扩张|增长|衰减|趋于|达到"),
    re.compile(r"导致|引起|造成|使得|因为|由于|因此|从而|说明|表明|意味着|取决于|服从|近似|相关|正比|反比|通过|促进|抑制|提高|增强|削弱"),
    re.compile(r"随(着)?|越.{0,8}越|由.{1,24}(到|至)"),
    re.compile(r"以内|以下|以上|不超过|不低于|不高于|至少|至多"),
    re.compile(r"(中心|表面|内部|外部|边缘|径向|轴向).{0,8}(低|高|大|小)"),
    re.compile(r"(低|高|大|小).{0,8}(中心|表面|内部|外部|边缘|径向|轴向)"),
    re.compile(r"\b(increase[sd]?|decrease[sd]?|higher|lower|greater|less|correlat\w*|"
               r"proportional|leads? to|causes?|because|whereas|than)\b", re.IGNORECASE),
    re.compile(r"\bfrom\b.{1,40}\bto\b", re.IGNORECASE),
)

# 一句话里塞了两个命题的常见连接词；硬规则只针对“；”，这些只提示。
_MULTI_CONJ = re.compile(r"，\s*(与此同时|同时|并且|而且|另外|此外)|，且")


def _has_relation(text: str) -> bool:
    return any(pattern.search(text) for pattern in _RELATION_PATTERNS)


def _has_visual(text: str) -> bool:
    return any(pattern.search(text) for pattern in _VISUAL_PATTERNS)


def _check_statement(statement, report: Report, where: str) -> None:
    if not is_text(statement):
        report.issue("claim_statement_missing", where, "statement 必须是非空字符串")
        return
    text = statement.strip()

    if _HARD_VISUAL.search(text):
        report.issue(
            "claim_pure_visual", where,
            "statement 是审美/版面描述；claim 要写数据事实，不写图好不好看",
        )
    elif _has_visual(text) and not _has_relation(text):
        report.issue(
            "claim_pure_visual", where,
            "statement 只有看/画/展示动词，没有可检验的关系；改写成“对象 + 变化/差异 + 证据”",
        )
    elif _has_visual(text):
        report.advisory(
            "claim_visual_wording", where,
            "statement 仍带看图动词；保留命题，删掉“展示/呈现”一类措辞",
        )

    if "；" in text:
        report.issue(
            "claim_multi_proposition", where,
            "statement 含全角分号；一个 claim_id 只能讲一个独立命题，拆成两条 claim",
        )
    elif ";" in text:
        report.advisory(
            "claim_ascii_semicolon", where,
            "statement 含半角分号；确认它不是把两个命题并在一起",
        )

    if text.rstrip().count("。") > 1:
        report.advisory(
            "claim_multiple_sentences", where,
            "statement 含不止一个句号；确认第二句不是另一个 claim",
        )
    if _MULTI_CONJ.search(text):
        report.advisory(
            "claim_possible_multi_proposition", where,
            "statement 用了“同时/并且/此外”一类连接词；确认仍是同一个命题",
        )

    if not _has_relation(text) and not any(char.isdigit() for char in text):
        report.advisory(
            "claim_weak_proposition", where,
            "既没有关系词也没有数字；确认它断言了可证伪的关系，而不是一句背景",
        )
    if len(text) < 12:
        report.advisory(
            "claim_statement_short", where,
            "statement 过短；补上对象、关系或证据幅度",
        )


def _check_evidence_refs(claim: dict, report: Report, where: str, counts: dict) -> None:
    refs = claim.get("evidence_refs")
    if not isinstance(refs, list):
        report.issue("claim_evidence_refs_not_list", where,
                     "evidence_refs 必须是数组，指向 bundle/structure/fields 或 results")
        return
    if not refs:
        report.issue("claim_evidence_refs_empty", where,
                     "evidence_refs 不能为空；claim 必须能回溯到数据或结果")
        return
    counts["evidence_refs"] += len(refs)
    seen = set()
    for index, ref in enumerate(refs):
        if isinstance(ref, dict):
            bundle = str(ref.get("bundle") or "").strip()
            structure = str(ref.get("structure") or "").strip()
            fields = ref.get("fields")
            if not bundle:
                report.issue("claim_evidence_ref_invalid", where,
                             f"evidence_refs[{index}] 缺 bundle")
            if not structure:
                report.issue("claim_evidence_ref_invalid", where,
                             f"evidence_refs[{index}] 缺 structure")
            elif EVIDENCE_SHAPES and structure not in EVIDENCE_SHAPES:
                report.issue("claim_evidence_ref_invalid", where,
                             f"evidence_refs[{index}].structure={structure!r} 不在 shape 词表")
            if not isinstance(fields, dict) or not fields:
                report.issue("claim_evidence_ref_invalid", where,
                             f"evidence_refs[{index}] 的 fields 必须是非空对象")
            key = (bundle, structure)
            if key in seen:
                report.advisory("claim_evidence_ref_duplicate", where,
                                f"evidence_refs 里 {bundle}/{structure} 重复")
            seen.add(key)
            continue
        if not is_text(ref):
            report.issue("claim_evidence_ref_invalid", where,
                         f"evidence_refs[{index}] 必须是对象或非空字符串")
            continue
        if ref in seen:
            report.advisory("claim_evidence_ref_duplicate", where,
                            f"evidence_refs 里 {ref!r} 重复")
        seen.add(ref)


def _map_referenced_ids(map_doc: dict | None) -> set[str] | None:
    if not isinstance(map_doc, dict):
        return None
    figures = map_doc.get("figures")
    if not isinstance(figures, list):
        return None
    referenced: set[str] = set()
    for figure in figures:
        if not isinstance(figure, dict):
            continue
        primary = figure.get("primary_claim")
        if is_text(primary):
            referenced.add(primary)
        supporting = figure.get("supporting_claim_ids")
        if isinstance(supporting, list):
            referenced.update(item for item in supporting if is_text(item))
        panels = figure.get("panels")
        if isinstance(panels, list):
            for panel in panels:
                if isinstance(panel, dict) and is_text(panel.get("claim_id")):
                    referenced.add(panel["claim_id"])
    return referenced


def check(args, report: Report) -> None:
    claims_doc = load_input(
        input_path(args.claims, DEFAULT_CLAIMS_PATH), report,
        "CLAIMS.json", "--claims", required=True, default=DEFAULT_CLAIMS_PATH,
    )
    if claims_doc is None:
        return
    check_schema_version(claims_doc, report, "claims")

    raw_claims = claims_doc.get("claims")
    if not isinstance(raw_claims, list):
        report.issue("claims_not_list", "claims", "claims 必须是数组")
        return
    if not raw_claims:
        report.issue("claims_empty", "claims", "claims 不能为空")
        return

    # ④/⑤ 显式传入工作区 CLAIMS 时只查命题；⑧ 显式传入两份文件时才对账。
    map_doc = None
    if args.map_path or not args.claims:
        map_doc = load_input(
            input_path(args.map_path, DEFAULT_MAP_PATH), report,
            "figure_map.json", "--map", required=False, default=DEFAULT_MAP_PATH,
        )
    referenced = _map_referenced_ids(map_doc) if map_doc is not None else None

    by_type = {claim_type: 0 for claim_type in CLAIM_TYPES}
    by_type["invalid"] = 0
    by_section: dict[str, int] = {}
    counts = {"claims": len(raw_claims), "evidence_refs": 0, "with_falsifier": 0}
    seen_ids: set[str] = set()

    for index, claim in enumerate(raw_claims):
        where = claim_where(index, claim)
        if not isinstance(claim, dict):
            report.issue("claim_not_object", where, "claim 必须是 JSON object")
            continue

        cid = claim.get("claim_id")
        if not is_text(cid):
            report.issue("claim_id_missing", where, "claim_id 必须是非空字符串")
        elif cid in seen_ids:
            report.issue("claim_id_duplicate", where, f"claim_id {cid!r} 重复")
        else:
            seen_ids.add(cid)
            if referenced is not None and cid not in referenced:
                report.advisory("claim_not_referenced", where,
                                f"claim {cid!r} 没有被 figure_map 的任何图或面板引用")

        claim_type = claim.get("claim_type")
        if not is_text(claim_type):
            if CLAIM_TYPES:
                report.issue("claim_type_missing", where,
                             f"claim_type 必须是 {'|'.join(CLAIM_TYPES)} 之一")
            by_type["invalid"] += 1
        elif CLAIM_TYPES and claim_type not in CLAIM_TYPES:
            report.issue("claim_type_invalid", where,
                         f"claim_type {claim_type!r} 不在 {'|'.join(CLAIM_TYPES)} 中")
            by_type["invalid"] += 1
        else:
            by_type[claim_type] = by_type.get(claim_type, 0) + 1

        shape = claim.get("evidence_shape")
        if not is_text(shape):
            if EVIDENCE_SHAPES:
                report.issue("claim_evidence_shape_missing", where,
                             f"evidence_shape 必须是 {'|'.join(EVIDENCE_SHAPES)} 之一")
        elif EVIDENCE_SHAPES and shape not in EVIDENCE_SHAPES:
            report.issue("claim_evidence_shape_invalid", where,
                         f"evidence_shape {shape!r} 不在 shape 词表")
        elif is_text(claim_type) and not preferred_families(claim_type, shape):
            report.issue("claim_family_mapping_missing", where,
                         f"{claim_type}/{shape} 在 figure_contract 里没有家族映射")

        statement = str(claim.get("statement") or "")
        if (claim_type == "contrast" and shape == "series"
                and any(word in statement for word in ("上界", "阈值", "低于", "高于", "穿越"))):
            report.advisory(
                "claim_threshold_event_hint", where,
                "单值对上界/阈值按 threshold_event(series) 判，不按 contrast")

        section = claim.get("section")
        if "section" not in claim:
            report.advisory("claim_section_missing", where, "section 缺失；图与 claim 无法按节对账")
        elif not is_text(section):
            report.issue("claim_section_invalid", where, "section 必须是非空字符串")
        else:
            by_section[section] = by_section.get(section, 0) + 1

        importance = claim.get("importance")
        if "importance" not in claim:
            report.advisory("claim_importance_missing", where,
                            "importance 缺失；至少标明该 claim 是主证据还是支撑")
        elif not is_text(importance):
            report.issue("claim_importance_invalid", where, "importance 必须是非空字符串")

        _check_statement(claim.get("statement"), report, where)
        _check_evidence_refs(claim, report, where, counts)

        falsifier = claim.get("falsifier")
        if not is_text(falsifier):
            report.issue("claim_falsifier_missing", where,
                         "falsifier 缺失；每条 claim 必须写清什么观测会推翻它")
        else:
            counts["with_falsifier"] += 1

    report.counts.update(counts)
    report.counts["by_type"] = by_type
    report.counts["by_section"] = dict(sorted(by_section.items()))


if __name__ == "__main__":
    raise SystemExit(run("claim_quality", check))
