"""Typed review coverage and repair routing, independent of any competition."""
import json
import os
import re
import unicodedata
from pathlib import Path

from lib.publication.task_documents import TASK_CONTRACT_PATH, parse_task_document

# 证据锚点按"可核对"而非"逐字节"比对：折叠空白/全角标点/弯引号/Unicode 组合形式，
# 消除 CRLF、全角逗号、弯引号造成的假 UNVERIFIED；"必须真的出现在项目文件里"不变。
_FOLD = str.maketrans({
    "，": ",", "。": ".", "：": ":", "；": ";", "（": "(", "）": ")",
    "【": "[", "】": "]", "“": '"', "”": '"', "‘": "'", "’": "'",
    "　": " ", "、": ",", "－": "-", "—": "-", "％": "%", "～": "~",
})


def _norm(text):
    text = unicodedata.normalize("NFC", text).translate(_FOLD)
    return re.sub(r"\s+", " ", text).strip()

# Producer stages, not the stage that happened to discover a defect.
TARGETS = {
    "task_interpretation": "analysis", "constraint_model": "analysis",
    "stochastic_model": "analysis", "implementation": "code",
    # report_wording 是给 `advisories` 用的**报告层措辞**通道：登记/自述/引用/命名/计数这类
    # 「只需改报告里的几句话」的建议，归**写那份报告的阶段**（analysis）。预注册协议/判据/
    # 阈值/选择规则与代码不符不在此列：那是 implementation（→code）；改协议要走 ② 新版设计
    # + ③ 复评，不能由 ⑤ 改一句报告文字迁就实现。
    # 为什么单开一个：`claim`→write、`presentation`→format、`diagram`→drawio，
    # 三条都**回不到 analysis**，于是"建模报告某句措辞不成立"这类建议只能去 ⑨ 论文撰写绕一圈
    # —— 而 write 不改编报告，那句错话就一直在报告里，下一轮门禁重新记一遍（一轮建议里
    # 常有几条自述是在追前几轮的建议）。
    # 它**只对 advisories 有意义**：作为 `issues` 的 category 时，`_effective_category` 照样按
    # `check_ids` 反推成实质类（review 五个必查项全在反推表里），该拦的一条不会漏。
    "report_wording": "analysis",
    "data_integrity": "code", "validation": "code", "experiment": "robustness",
    "proof": "write", "claim": "write",
    # presentation 是**版式/排版/图文编辑**缺陷，归 format 不归 write：
    # 「图注编号对不上」「浮体位置留下大片空白」「表超页边」这类都是定点手术（秒级），
    # 送回 write 要重跑整篇写作。真正属于措辞的仍归 claim/proof（→ write）。
    "presentation": "format",
    # diagram 是**图本身的产出**缺陷：图画错、缺图、图内容与数据不符 → 回 drawio 重画。
    # 与 presentation 的分界：图**画得对不对**归 diagram（drawio），图**排得好不好**归
    # presentation（format）。审查者按此二选一 —— 故意不放进 RESULT_CHECK_CATEGORY
    # 强制反推，因为 figure_coverage 失败两种都可能（见下方该表注释）。
    "diagram": "drawio",
}
# 错分类防护：这些检查项一旦 failed，根源必在模型/结果/实现——不可能靠改措辞解决。
# 无论审查者把它的 category 填成什么（含 claim/presentation），一律按本表反推类别向后返修。
# 刻意**不含** proof_validity / proof_applicability / narrative_consistency / figure_coverage /
# content_coverage：这些失败可能确实只是文稿措辞问题（可回 write，且它们在门禁序列上本就是向后）。
RESULT_CHECK_CATEGORY = {
    "task_fidelity": "task_interpretation", "quantifiers": "constraint_model",
    "stochastic_semantics": "stochastic_model", "model_assumptions": "constraint_model",
    # 设计层的数学/证明义务在 ③ 判：设计公式/恒等式/前提/端点覆盖不成立 → 回 ②。
    "design_proof": "task_interpretation",
    "implementation_fidelity": "implementation", "feasibility": "validation",
    # 结果层的数学一致性在 ⑤ 判：结果是否满足设计的恒等式/边界/端点/数值上界 → 回 ④。
    "result_proof": "validation",
    "optimality": "validation", "comparison_validity": "validation",
}

# 评分标终审（rubric / 13Repair-by-rubric-verdict）专用

# rubric 的"论文侧"发现走**正向**到紧随其后的 13Repair-by-rubric-verdict 定点改写，而不是回退 write 重跑整篇
# （write 是小时级，改一句话不值当）。只有 claim 算论文侧：措辞、摘要、结论表述、
# 创新点的**表达**、论文侧适配（题意/假设/符号的呈现）。presentation 延后给 ⑭；
# 其余类别不进 ⑫ —— ⑫ 不回退生产阶段，也不让 ⑬ 改事实。
RUBRIC_FORWARD_CATEGORY = "claim"
# `fatal` 专用的反推表。与 RESULT_CHECK_CATEGORY 的区别在**适用条件**：上表对
# 「只是话没说准」这类两可情形网开一面，而 fatal 的定义是**一票否决** ——
# 不存在「只是没讲清楚」这回事。
# 不钉死的话，合规红线/论文侧整节缺失这类 fatal
#   被填成 category=claim 就会路由到 13Repair-by-rubric-verdict —— 改一段措辞把一票否决洗掉，
#   正是这套反洗白机制存在的意义被绕开的地方。
#   只有 rubric_trace（AI 痕迹/措辞）没有 entry：它的 fatal 形态确实是文风问题，
#   重写文稿就能解决，走 fix 是对的。
FATAL_CHECK_CATEGORY = {
    # 红线一票否决 → 生产侧（validation→code）。⑫ 不再回退生产阶段：这条会落进
    # `_rubric_route` 的「前序漏检」分支，停下交人，而不是让 ⑬ 用措辞洗掉。
    "rubric_redline": "validation",
    # 论文侧适配的 fatal（题意/假设/符号整节缺失）仍由 ⑬ 定点补写；不钉死的话，
    #   审查者填成 presentation 就会被当成下游版式项放行 —— 一票否决被延后掉。
    "rubric_paper_adaptation": "claim",
}
# 允许被标成 optional（"轻微/可选，先看成本再定改不改"）的类别。
# 模型/数据/实现类**即使审查者标了 optional 也强制返修**：那正是 RESULT_CHECK_CATEGORY
# 要防的洗白 —— 一份"模型不适配"不该被一句"影响不大"降级成建议。
OPTIONAL_OK = {"claim", "presentation", "diagram", "report_wording"}
TIERS = {"fatal", "must", "optional"}
# ⑩ 是论文层门禁：只判论文文本，只回 ⑨。设计数学由 ③ 判（回 ②），实现/结果由 ⑤ 判
# （回 ④）；上游根因不得作为 ⑩ 的判词类别，否则 ⑩ 又变成设计/实现审计。
MATH_PROOF_CATEGORIES = {"proof", "claim"}


def _effective_category(issue, stage_order=None, tier=None):
    """错分类防护：结果/模型类检查 failed 时，类别一律以检查项反推为准。

    一条 issue 挂多个 failed 检查时，取 stage_order 上**最早**的生产阶段（与 enforce 的
    target 取"最早的必要返修阶段"一致），否则返修目标会随 check_ids 的书写顺序漂移。

    `tier="fatal"` 时用**并上** `FATAL_CHECK_CATEGORY` 的表：fatal 不接受
    「两侧都可能」那套网开一面，见该表的注释。
    """
    table = RESULT_CHECK_CATEGORY
    if tier == "fatal":
        table = {**RESULT_CHECK_CATEGORY, **FATAL_CHECK_CATEGORY}
    derived = [table[c] for c in issue["check_ids"] if c in table]
    if not derived:
        return issue["category"]
    if stage_order:
        # 顺序表与 TARGETS 同步这件事已由 enforce() 在入口一次性查过（`stage_order_mismatch`），
        # 这里保留一条兜底 raise：本函数也可能被 enforce 以外的调用方直接用。
        missing = [c for c in derived if TARGETS[c] not in stage_order]
        if missing:
            raise _VerdictError(
                f"category {missing} 的返修阶段不在给定的阶段顺序表里（表={list(stage_order)}）——"
                f" 顺序表与 content_quality.TARGETS 不同步，按未定义处理")
        # 取"其 producer 阶段最早"的那个类别（与 enforce 的 target 语义一致）
        return min(derived, key=lambda cat: stage_order.index(TARGETS[cat]))
    return derived[0]


# 五类阶段域（Z1–Z5）单一真相：每域收口后原则上不再跨回前域重跑。
# 仅保留 Z5(verify) → Z4(fix) 的严格限流（1 轮）纯文字小修相邻域通道。
ZONES = (
    ("Z1", "建模与求解冻结域", ("intake", "literature", "analysis", "review", "code", "audit", "robustness")),
    ("Z2", "可视化冻结域", ("drawio", "figreview")),
    ("Z3", "论文与数学论证域", ("write", "mathproof")),
    ("Z4", "论文一致性与打磨域", ("cross", "rubric", "fix")),
    ("Z5", "终版排版与验收交付域", ("format", "verify", "demo")),
)
ZONE_OF = {sid: zid for zid, _label, sids in ZONES for sid in sids}
ZONE_NAMES = {zid: label for zid, label, _sids in ZONES}
ZONE_RANK = {zid: idx for idx, (zid, _label, _sids) in enumerate(ZONES)}
POST_Z1_GATES = {"mathproof", "cross", "rubric", "verify"}


def stage_zone(stage_id):
    """返回阶段所属域 id（Z1–Z5），未知阶段返回 None。"""
    return ZONE_OF.get(str(stage_id or "").strip())


def is_cross_zone_backward(stage_id, target_id, *, allow_verify_to_fix=True):
    """判断 target_id 是否跨出 stage_id 所属域并指向更早的域。

    Z5(verify) → Z4(fix) 是唯一受控的相邻域纯文字小修通道（限 1 轮）；
    其余跨域回退一律拦截为 prior_gate_miss。
    """
    src_z = stage_zone(stage_id)
    tgt_z = stage_zone(target_id)
    if not src_z or not tgt_z:
        return False
    if allow_verify_to_fix and stage_id == "verify" and target_id == "fix":
        return False
    return ZONE_RANK[tgt_z] < ZONE_RANK[src_z]


REQUIRED = {
    "review": ["task_fidelity", "quantifiers", "stochastic_semantics", "model_assumptions",
               # 设计层数学/证明义务：恒等式、前提、端点/覆盖、协议 well-defined；③ 判、② 修。
               "design_proof"],
    "audit": ["task_fidelity", "quantifiers", "stochastic_semantics", "implementation_fidelity",
              "feasibility", "optimality", "comparison_validity",
              # 结果层数学一致性：结果是否满足设计的恒等式/边界/端点/数值上界；⑤ 判、④ 修。
              "result_proof",
              # `claim_scope` 是 audit **唯一**能发 REVISE_CLAIM 的通道，也是它唯一
              #   不被反推表改写的检查项 —— 它**刻意不在** RESULT_CHECK_CATEGORY 里。
              "claim_scope"],
    # Z3(⑩): 只审论文推导与证明有效/适用性及论文内叙述一致；optimality 已在 Z1 ⑤ 收口。
    "mathproof": ["proof_validity", "proof_applicability", "narrative_consistency"],
    # Z4(⑪): 只审论文内跨问一致性（摘要/正文/表/图注/结论的数值与口径自洽）；
    #   task_fidelity / comparison_validity 已在 Z1 出口冻结，不再在 Z4 重开。
    "cross": ["narrative_consistency"],
    # Z5(⑮): 终件确认（版式/页数/图件/提交包与防 ⑭ 越界改坏正文），不再重查 task_fidelity。
    "verify": ["narrative_consistency", "figure_coverage", "content_coverage"],
    # 评分标终审是**风味门禁**，不是第二个内容审计：模型/结果/稳健性/证明/跨问一致性
    #   由 ③/⑤/⑥/⑩/⑪ 各自检查，⑫ 只读它们的最终裁决并信任。⑫ 自己只判三件事：
    #   · rubric_trace：AI 痕迹/文风（只改表达，不改题目取舍、数值、模型与结论）；
    #   · rubric_paper_adaptation：论文呈现层（题目、摘要、假设、符号、结论表述）是否写清写一致；
    #   · rubric_redline：论文侧合规红线（AI 说明、匿名、模板/页数、引用格式）。
    "rubric": ["rubric_paper_adaptation", "rubric_trace", "rubric_redline"],
}
PASS = {"PASS", "APPROVED", "CLEAN"}


def _read_text(path):
    """按 UTF-8 → GBK/cp936 → 替换符 依次尝试解码。

    为什么不能只认 UTF-8：Windows 中文环境下 agent 自己 `open(p,'w')` 写的 json/csv（或
    题面附件）常是 GBK；严格 utf-8-sig 解码遇 GBK 会抛 UnicodeDecodeError → 被 enforce
    的宽 except 吞成 UNVERIFIED/verdict_malformed → 重试一次仍失败 → **整链挂起**，
    而 reason/evidence 里只留一句 codec 报错，人工看不出是编码问题。
    """
    raw = Path(path).read_bytes()
    for encoding in ("utf-8-sig", "gbk", "cp936"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _evidence(root, anchors, *, texts=None):
    if not isinstance(anchors, list) or not anchors:
        raise ValueError("Check needs source anchors")
    root = Path(root).resolve()
    for anchor in anchors:
        name, quote = anchor["file"], anchor["quote"]
        if not isinstance(name, str) or not isinstance(quote, str) or not quote.strip():
            raise ValueError("Invalid evidence anchor")
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Evidence file missing/outside project")
        normalized = texts.get(path) if texts is not None else None
        if normalized is None:
            if path.suffix.lower() == ".pdf":
                import pymupdf
                with pymupdf.open(path) as document:
                    text = "\n".join(page.get_text() for page in document)
            elif path.suffix.lower() in {".md", ".txt", ".tex", ".py", ".json", ".csv"}:
                text = _read_text(path)
            else:
                raise ValueError("Use a text source anchor, not binary evidence")
            normalized = _norm(text)
            if texts is not None:
                texts[path] = normalized
        if _norm(quote) not in normalized:
            raise ValueError(f"Evidence quote does not match source: {name}"
                             "（已按 NFC/空白折叠/全角标点比对，仍不匹配；多为改写而非原文）")


def task_contract_issues(root):
    """Check declared task-to-model semantics; interpretation still needs review.

    Distinguishes "missing/unreadable" from "structurally wrong" from "semantically
    inconsistent with the problem", so the routed analysis stage gets an actionable
    reason instead of one generic string.
    """
    root = Path(root).resolve()
    path = root / TASK_CONTRACT_PATH
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        return [f"题意契约缺失或不可读: reports/TASK_CONTRACT.json（{exc}）。"
                "content-quality 已启用，analysis（② 建模设计）必须先写该契约并随建模报告更新。"]
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        return ["题意契约结构错误: schema_version 必须为 1"]
    if not isinstance(spec.get("requirements"), list) or not spec["requirements"]:
        return ["题意契约结构错误: requirements 必须是非空列表"]
    ids, issues = set(), []
    texts = {}  # One invocation only. Every quote still has to match.
    fields = {"quantifier", "scope", "unit", "time_reference"}
    try:
        for requirement in spec["requirements"]:
            if not isinstance(requirement, dict):
                issues.append("题意契约结构错误: requirement 必须是对象")
                continue
            key = requirement.get("id")
            if not isinstance(key, str) or not key.strip() or key in ids:
                issues.append(f"题意契约结构错误: 无效或重复的 requirement id={key!r}")
                continue
            ids.add(key)
            source = requirement.get("source")
            if not isinstance(source, dict) or not isinstance(source.get("file"), str):
                issues.append(f"{key}: source.file 缺失")
                continue
            raw_dir = root.parent / "产物" / "原始数据"
            try:
                name = Path(source["file"])
                base = root.parent if name.parts[:2] == ("产物", "原始数据") else root
                source_path = (base / name).resolve()
            except (OSError, ValueError):
                issues.append(f"{key}: source.file 路径非法")
                continue
            if not source_path.is_relative_to(raw_dir) or name.is_absolute():
                issues.append(f"{key}: 题面锚点必须使用产物/原始数据/下的相对路径")
                continue
            try:
                _evidence(raw_dir, [dict(source, file=source_path.relative_to(raw_dir).as_posix())], texts=texts)
                _evidence(root, [requirement.get("model_anchor") or {}], texts=texts)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                issues.append(f"{key}: {exc}")
                continue
            try:
                parse_task_document(requirement)
            except ValueError as exc:
                issues.append(f"{key}: {exc}")
            given, model = requirement.get("source_semantics"), requirement.get("model_semantics")
            if (not isinstance(given, dict) or not isinstance(model, dict)
                    or set(given) != fields or set(model) != fields):
                issues.append(f"{key}: source_semantics/model_semantics 必须含 "
                              "quantifier/scope/unit/time_reference 四字段")
                continue
            empty = [f"{kind}.{f}" for kind, block in
                     (("source_semantics", given), ("model_semantics", model))
                     for f in sorted(fields) if not isinstance(block[f], str) or not block[f].strip()]
            if empty:
                issues.append(f"{key}: 语义字段为空或非字符串 -> {', '.join(empty)}"
                              "（无对应概念时写 not_applicable）")
                continue
            if given != model:
                issues.append(f"{key}: 题面与模型的量词/范围/单位/时间基准不一致"
                              f"（source={given} model={model}）")
            if requirement.get("status") != "mapped":
                issues.append(f"{key}: 题面要求尚未映射到模型（status={requirement.get('status')!r}）")
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as exc:
        issues.append(f"题意契约结构错误: {exc}")
    return issues


FIX_DISPOSITIONS = {"fixed", "not_reproduced", "deferred", "out_of_scope"}


def read_fix_dispositions(root, required_ids):
    """Read and validate ⑬'s report without treating accepted records as closed issues."""
    root = Path(root).resolve()
    try:
        spec = json.loads((root / "reports/FIX_REPORT.json").read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        # 没有判词要处置时**不强制**交表：13Repair-by-rubric-verdict 每次全链都会跑，rubric 全过时它无事可做，
        #   为一次"什么都没做"的调用强收一张空表只会凭空多一条挂起路径。
        #   判据与这道校验的目的自洽：要查的是"每条判词都有处置"，没有判词就没什么可查。
        if not required_ids:
            return {}, []
        return {}, [f"逐条处置表缺失或不可读: reports/FIX_REPORT.json（{exc}）。"
                f"本轮有 {len(required_ids)} 条 must/fatal 判词要处置，13Repair-by-rubric-verdict 必须逐条交代。"]
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        return {}, ["逐条处置表结构错误: schema_version 必须为 1"]
    if spec.get("stage") != "fix":
        return {}, [f"逐条处置表 stage 必须为 'fix'，收到 {spec.get('stage')!r}"]
    items = spec.get("items")
    if not isinstance(items, list):
        return {}, ["逐条处置表结构错误: items 必须是列表"]
    seen, issues = {}, []
    for item in items:
        if not isinstance(item, dict):
            issues.append("逐条处置表结构错误: item 必须是对象")
            continue
        key = item.get("id")
        if not isinstance(key, str) or not key.strip() or key in seen:
            issues.append(f"逐条处置表结构错误: 无效或重复的判词 id={key!r}")
            continue
        seen[key] = item
        if not isinstance(item.get("disposition"), str) or item["disposition"] not in FIX_DISPOSITIONS:
            issues.append(f"{key}: disposition 非法 {item.get('disposition')!r}"
                          f"（合法值 {sorted(FIX_DISPOSITIONS)}）")
            continue
        if not str(item.get("evidence") or "").strip():
            issues.append(f"{key}: 缺 evidence —— 处置必须带证据：「改了」要能指认改动位置，"
                          "「没改」要能指认论文里本来就有")
        if item["disposition"] == "fixed" and not str(item.get("recheck") or "").strip():
            issues.append(f"{key}: disposition=fixed 缺 recheck（复验方式与真实输出）")
    missing = sorted(set(required_ids) - seen.keys())
    if missing:
        issues.append(f"这些判词没有处置记录: {missing} —— "
                      "每条 must/fatal 判词都必须在 items 里出现一次")
    return seen, issues

def fix_disposition_issues(root, required_ids):
    return read_fix_dispositions(root, required_ids)[1]


def _fix_anchor_paths(root, anchors, *, verify=True):
    """Validate quotes and return the resolved paths of their current sources."""
    root = Path(root).resolve()
    try:
        if verify:
            _evidence(root, anchors)
        return {(root / anchor["file"]).resolve().relative_to(root) for anchor in anchors}
    except (KeyError, TypeError, ValueError, OSError, RuntimeError):
        return set()


def _fix_paper_anchors_match(root, anchors, original):
    root = Path(root).resolve()
    paper_dirs = {"paper", "paper_appendix"}
    current = {path for path in _fix_anchor_paths(root, anchors) if path.parts[0] in paper_dirs}
    # 原判有论文锚点时，返修必须复核那个文件；另一节确有原文也不能代为证伪。
    basis = {path for anchor in original.get("basis") or []
             for path in _fix_anchor_paths(root, [anchor], verify=False)
             if path.parts and path.parts[0] in paper_dirs}
    return bool(current & basis if basis else current)


def unresolved_fix_items(root, required, dispositions):
    """Find obligations that cannot be closed by ⑬ alone when the manuscript is unchanged."""
    issues = []
    for original in required:
        if original.get("tier") == "optional":
            continue
        key = original["id"]
        item = dispositions.get(key, {})
        status = item.get("disposition")
        anchors = item.get("anchors")
        audit = original.get("category") in {"implementation", "data_integrity", "validation"}
        audit = audit or (status == "out_of_scope" and item.get("review_stage") == "audit"
                          and any(path.parts[0] == "code" for path in _fix_anchor_paths(root, anchors)))
        if audit:
            detail = "实现或结果判词待⑤独立复核，由⑤判断是否回④。"
        elif status == "not_reproduced":
            if _fix_paper_anchors_match(root, anchors, original):
                continue
            detail = "缺可核对的原判所在正文或附录锚点，仍需复核。"
        elif status == "fixed":
            detail = "登记为已修改，但仍需原门禁复核修改或确认已存在正确表述。"
        elif status in {"deferred", "out_of_scope"}:
            detail = f"{status} 仅记录处置情况，这条必做判词仍未关闭。"
        else:
            detail = "尚无有效处置。"
        issues.append(dict(original, severity="hard", target="audit" if audit else None,
                           evidence=original.get("evidence") or str(item.get("evidence") or detail),
                           fix=detail))
    return issues


def _rubric_route(decision, typed, stage_order, current):
    """⑫ 的风味路由：论文侧（`claim`）交 ⑬，版式（`presentation`）延后给 ⑭。

    ⑫ 不再回退任何生产阶段。模型/结果/实现/证明类缺陷由 ③/⑤/⑥/⑩/⑪ 各自负责；
    它们已经 PASS 才轮到 ⑫，所以这里出现那类判词只有两种可能：
      · 审查者越界（⑫ 的必查项里根本没有它们）；
      · 前序门禁漏检。
    两种都不该由 ⑫ 修：不把 ⑬ 当内容返修工，也不让 ⑫ 变成第二个内容审计。
    处理是**停下交人**（`hold_for_user`），把证据留在 issues 里，由人决定重开哪一关。
    """
    minor, seen = [], set()
    for item in ([i for i in typed if i["tier"] == "optional"]
                 + [a for a in (decision.get("advisories") or []) if isinstance(a, dict)]):
        key = str(item.get("id") or "")
        if key and key in seen:
            continue
        seen.add(key)
        minor.append(dict(item, deferred=True))
    hard = [i for i in typed if i["tier"] != "optional"]
    if not hard:
        return dict(decision, issues=[], status="PASS", reason="only_optional_remain",
                    advisories=minor)
    forward = [i for i in hard if i["category"] == RUBRIC_FORWARD_CATEGORY]
    # `presentation` → format，排在 ⑫ 之后：此刻修不了，放行留痕，驱动投递给 ⑭。
    downstream = [i for i in hard
                  if i["category"] != RUBRIC_FORWARD_CATEGORY
                  and TARGETS[i["category"]] == "format"]
    offscope = [i for i in hard if i not in forward and i not in downstream]
    if offscope:
        # 只允许 claim/presentation。其余（模型/数值/实现/证明/图）一律视为前序漏检：
        #   ⑫ 无权回退生产阶段，也不能让 ⑬ 改事实。转人工，证据全部保留。
        return dict(decision, issues=hard, status="FAIL",
                    reason="prior_gate_miss_requires_human", target=None,
                    hold_for_user=True, advisories=minor)
    deferred = minor + [dict(i, deferred=True) for i in downstream]
    # fatal 版式项不能落进「下游可延后」被 ⑫ 判 PASS；转人工，同批 claim 一并保留。
    fatal_downstream = [i for i in downstream if i.get("tier") == "fatal"]
    if fatal_downstream:
        keep = fatal_downstream + forward
        rest = minor + [dict(i, deferred=True) for i in downstream
                        if i not in fatal_downstream]
        return dict(decision, issues=keep, advisories=rest,
                    status="FAIL", reason="fatal_downstream_requires_human",
                    target=None, hold_for_user=True)
    if forward:
        # issues 只放 claim；下游项进 advisories —— ⑬ 只改论文侧，不接版式判词。
        return dict(decision, issues=forward, target="fix", status="NEEDS_FIX",
                    reason="paper_repair_required", advisories=deferred)
    # 硬项全是 presentation：本关放行、全部留痕，等 ⑭ 处理。
    return dict(decision, issues=[], status="PASS", reason="advisories_deferred",
                advisories=deferred)


class _VerdictError(Exception):
    """Malformed typed verdict: the stage must re-emit the sidecar, not redo the review."""


def enforce(root, stage, decision, stage_order):
    """Validate review coverage; substantive defects cannot be claim-only handoffs.

    Anchors establish traceability, not the truth of the reviewer's interpretation.
    Malformed/missing evidence stays UNVERIFIED, never implies a passed review.
    """
    if stage not in REQUIRED:
        return decision
    # 「裁决过期」**原样放行**，绝不能落进下面那条 `!= "structured"` 的分支。
    #   那条分支会把它改写成 `verdict_malformed` + 「去补 .verdict.json」——
    #   可这份裁决的正文是完整的，只是**按旧要求**写的。改 JSON 修不动这件事，
    #   而且会让驱动把回执发给改不了它的上游阶段、丢掉全部 findings。
    #   正确处置由驱动做：判「重跑本门禁」，findings 放在 `stale_issues` 里仅供人看。
    if decision.get("reason") == "verdict_stale":
        return decision
    # 「报告裁决行与侧车 status 冲突」也要**原样放行 + 给对处方**：
    #   若落到下面那条 `!= "structured"` 分支 ⇒ 会被改写成 `verdict_malformed`
    #   + 「按 docs/CONTENT_QUALITY.md 修正裁决 JSON」—— 而这条路上**改 JSON 永远无效**：
    #   冲突的定义就是"两边不一致"，只改一边仍然是冲突。agent 照着办会白跑一轮门禁重跑
    #   再转黄灯（`workflow_quality.read_verdict` 早就把 reason 定成了 `conflicting_verdict`，
    #   是这里没认它）。
    if decision.get("reason") == "conflicting_verdict":
        return {"status": "UNVERIFIED", "reason": "conflicting_verdict",
                "issues": [{"id": "verdict_conflict", "severity": "hard",
                            "evidence": "报告末尾的裁决行与 `.verdict.json` 的 status 不是同一个结论",
                            "fix": "**这不是「JSON 格式错」，别去重写结构**：两边都读一遍，"
                                   "把**报告末尾那行「整题门禁裁决」**或**侧车的 `status`**"
                                   "改成同一个结论（驱动按侧车路由，报告那行是给人核对的）。",
                            "recheck": "重读报告末尾裁决行与侧车 status，两者必须是同一个裁决词"}]}
    # **先查调用方的阶段顺序表，再查裁决**。
    #   顺序表与 `TARGETS` 不同步时（最典型：调用方拿着的是旧的那张 STAGES），
    #   后面 `stage_order.index(...)` 会抛 `list.index(x): x not in list` —— 被下面的宽
    #   except 吞成 `verdict_malformed`，而那条 fix 文案让 agent「去改裁决 JSON」，
    #   根本不是这里的问题。分开判、报错才指得准。
    # rubric 多一个正向目标 `fix`（不在 TARGETS 里，它是阶段而不是类别），一并纳入对账 ——
    # 否则阶段表漏了 fix 时这里查不出来，后面 `stage_order.index("fix")` 才炸成一团。
    extra = {"fix"} if stage == "rubric" else set()
    missing = sorted((set(TARGETS.values()) | {stage} | extra) - set(stage_order or []))
    if missing:
        return {"status": "UNVERIFIED", "reason": "stage_order_mismatch",
                "issues": [{"id": "stage_order", "severity": "hard",
                            "evidence": f"调用方给的阶段顺序表缺 {missing}（表={list(stage_order or [])}）",
                            "fix": "这是**驱动侧**的问题，不是裁决 JSON 的问题："
                                   "把调用 content_quality.enforce() 时传入的 stage_order "
                                   "更新成与 lib/web/server.py 的 STAGES 同一份（**id 集合与顺序都要一致**）。注意本检查只比集合，顺序错了它**抓不到** —— 顺序错了会让 backward/forward 判定漂移，实测能把本该返修的缺陷降级成 advisory 静默放行。",
                            "recheck": "同步顺序表后重跑门禁复评"}]}
    try:
        if decision.get("reason") != "structured" or decision.get("schema_version") != 2:
            raise _VerdictError("内容审查需要 version 2 结构化裁决（含 checks 与 typed issues）")
        checks, issues = decision["checks"], decision["issues"]
        if not isinstance(checks, list):
            raise _VerdictError("checks 必须是列表")
        # `advisories` 是**轻微/可选**那条通道，而「能不能算轻微」由 category 定，
        #   不由审查者自己说了算 —— 与 `issues` 的 tier 同一套反洗白哲学。
        #   漏掉这一步就等于开了一扇没人校验的侧门：直接往 advisories 里塞东西即可绕开拦截
        #   —— 会出现十几条 category 全是 constraint_model（实质类）的 advisory，
        #   其中有的明写「会改变论文报出的不确定性」—— 那本该是拦链的 must 项。
        #   允许留在 advisories 的只有 OPTIONAL_OK 那几类（claim/presentation/diagram/
        #   report_wording）—— 分别是论文措辞、版式、图、以及**报告层措辞**：
        #   引用编号对不上、措辞过强、图注错位这类确实是"看成本决定加不加"的。
        for adv in decision.get("advisories") or []:
            if not isinstance(adv, dict):
                raise _VerdictError("advisories 的每一项必须是对象")
            cat = adv.get("category")
            # 后序域门禁（⑩/⑪/⑫/⑮）的「前序门禁漏检」专用 advisory：允许用生产类别
            # （validation/constraint_model…）描述上游域负责的问题；它不路由、不拦链，只作硬建议留痕。
            if stage in POST_Z1_GATES and adv.get("prior_gate_miss"):
                if str(adv.get("severity") or "").lower() not in {"hard", "must", "fatal"}:
                    raise _VerdictError(
                        f"advisory {adv.get('id')!r} 标了 prior_gate_miss，severity 必须是 hard"
                        f"（否则 PASS 时会被当作可选建议过滤掉，没人看得到）")
                why = adv.get("why_not_blocking")
                if not isinstance(why, str) or not why.strip():
                    raise _VerdictError(
                        f"advisory {adv.get('id')!r} 标了 prior_gate_miss，必须写 "
                        f"`why_not_blocking`（说明它由哪一关负责、{stage} 为何不跨域回退）")
                continue
            if cat not in OPTIONAL_OK:
                raise _VerdictError(
                    f"advisory {adv.get('id')!r} 的 category 是 {cat!r}，"
                    f"不属于可降级的类别 {sorted(OPTIONAL_OK)} —— 实质类缺陷不能塞进 `advisories`"
                    f"绕开拦截。把它挪进 `issues`（那里会按 category 判它拦不拦链，"
                    f"check_ids 指向确已 failed 的必查项），或者它确实只是措辞/版式问题就改 category。")
            # `why_not_blocking` 必填。不是形式主义：这条要求的作用是**逼审查者为「不拦链」
            #   明确给出理由** —— 说得出「哪个数值/方程/判据不会变」，它就真是文稿类；
            #   说不出来，它就该回 `issues` 去拦链。没有这一句，advisories 就退回成一句
            #   无成本的"这条不重"，而这正是反洗白要防的东西。
            #     rubric 不适用这条：它的轻微项由 `tier: optional` 走 `_rubric_route` 生成，
            #     文档对它的等价强制是「必须附成本估计」（见 docs/CONTENT_QUALITY.md）。
            why = adv.get("why_not_blocking") if stage != "rubric" else "n/a(rubric)"
            if not isinstance(why, str) or not why.strip():
                raise _VerdictError(
                    f"advisory {adv.get('id')!r} 缺 `why_not_blocking`：必须一句话说清"
                    f"「为什么不影响交付」（哪个数值/方程/判据**不会**变）。写不出来，"
                    f"说明它其实是实质缺陷 —— 那就该放进 `issues`，让它拦链。")
        seen, failed = set(), set()
        for check in checks:
            key = check["id"]
            if key in seen or key not in REQUIRED[stage]:
                raise _VerdictError(f"检查项 id 重复或未知: {key!r}（本阶段必查 {sorted(REQUIRED[stage])}）")
            seen.add(key)
            if check["status"] not in {"passed", "failed", "not_applicable"}:
                raise _VerdictError(f"检查项 {key} 的 status 非法: {check['status']!r}")
            if not isinstance(check.get("reason"), str) or not check["reason"].strip():
                raise _VerdictError(f"检查项 {key} 缺 reason")
            _evidence(root, check["evidence"])
            if check["status"] == "failed":
                failed.add(key)
        if seen != set(REQUIRED[stage]):
            raise _VerdictError(f"缺少必查项: {sorted(set(REQUIRED[stage]) - seen)}")
        issue_ids, typed = set(), []
        for issue in issues:
            if issue["id"] in issue_ids:
                raise _VerdictError(f"issue id 重复: {issue['id']}")
            issue_ids.add(issue["id"])
            # 注：`severity: "info"` 塞在 `issues` 里**不判不符、也不起作用** —— 本门禁的 severity
            # 由 category 反推，一律 hard。不在这里判 `verdict_malformed` 逼它挪去 advisories，
            # 因为那会**开一个口子**：agent 从此有了一个"这项不影响交付"的合法表达，
            # 而它可能判错，判错就少一道兜底。**不要这个口子**：
            # 宁可白拖一轮，也不放过一条。想省这一轮，靠 SKILL 里那句
            # 「登记/自述类走 advisories」的自觉。
            category = issue["category"]
            ids = issue["check_ids"]
            if category not in TARGETS:
                raise _VerdictError(f"issue {issue['id']} 的 category 非法: {category!r}"
                                    f"（合法值 {sorted(TARGETS)}）")
            if not isinstance(ids, list) or not ids or not set(ids) <= failed:
                raise _VerdictError(f"issue {issue['id']} 的 check_ids 必须非空且指向 failed 检查"
                                    f"（failed={sorted(failed)}）")
            # tier 必须在 category **之前**解析：fatal 会换一张反推表（见
            #    _effective_category），顺序反了 fatal 就享受不到那层加固。
            tier = issue.get("tier", "must")
            if tier not in TIERS:
                raise _VerdictError(f"issue {issue['id']} 的 tier 非法: {tier!r}"
                                    f"（合法值 {sorted(TIERS)}）")
            # `tier` 是 rubric 独有的三级判词（fatal/must/optional）。别的门禁写它没有意义，
            # 而且会让人误以为"标了 optional 就不拦" —— 直接拒掉，不给这个错觉。
            if stage != "rubric" and tier != "must":
                raise _VerdictError(f"issue {issue['id']}: tier 只对 rubric 阶段有效"
                                    f"（本阶段 {stage} 不接受 tier={tier!r}）")
            # The category fixes routing even when the reviewer calls it soft/info；
            # 错分类防护：实质检查失败却被填成 claim/presentation → 取实质类别。
            # 例外：⑩ 是论文层门禁，proof/claim 就是它的正规类别；不能再被全局
            #   RESULT_CHECK_CATEGORY（如 optimality→validation）掰回上游。上游根因
            #   由 ③/⑤ 认证，⑩ 只判论文，guard 见下。
            category = (issue["category"] if stage == "mathproof"
                        else _effective_category(issue, stage_order, tier))
            if stage == "mathproof" and category not in MATH_PROOF_CATEGORIES:
                raise _VerdictError(
                    f"issue {issue['id']}: ⑩ 只判论文侧（category=proof/claim，回 ⑨）；"
                    f"设计数学回 ③（② 修），实现/结果回 ⑤（④ 修）；"
                    f"不要把 {category!r} 塞进 mathproof")
            # 反洗白：模型/数据/实现类**不许**被降级成"建议"。
            if tier == "optional" and category not in OPTIONAL_OK:
                tier = "must"
            # ⑫ 的 fatal/must 判词必须带 `basis`：题面/模型/结果或论文原句的锚点。
            #   只验「引文存在」不能证明推理正确，但至少把「依据是什么」变成可机器核对的
            #   字段；没有依据的判词只能记 optional，不能拦链，也不能交 ⑬ 照改。
            #   这一步必须放在 `optional → must` 升级**之后**：否则一条模型类判词标
            #   optional 就能绕过 basis 检查，随后又被反洗白升回 must。
            if stage == "rubric" and tier != "optional":
                basis = issue.get("basis")
                if not isinstance(basis, list) or not basis:
                    raise _VerdictError(
                        f"issue {issue['id']}: ⑫ 的 fatal/must 判词必须带 `basis`"
                        f"（锚点列表：[{{file, quote}}]，说明题面/模型/结果或论文原句依据）；"
                        f"没有依据的只能记 optional。")
                try:
                    _evidence(root, basis)
                    # 判词不许自证：拿 ⑫ 自己的报告/侧车当依据，等于用「我这么判」证明「这么判对」。
                    # 必须按 resolve 后的真实路径比 —— 只比字面拼写时，`reports/../reports/…`
                    # 或项目内绝对路径都能绕过（`_evidence` 会 resolve 后放行）。
                    rootp = Path(root).resolve()

                    def _real_key(name):
                        return os.path.normcase(str((rootp / str(name)).resolve()))

                    self_ref = {_real_key(rel) for rel in (
                        "reports/RUBRIC_REVIEW.md", "reports/RUBRIC_REVIEW.json",
                        "reports/RUBRIC_REVIEW.verdict.json")}
                    used = {_real_key(a.get("file") or "")
                            for a in basis if isinstance(a, dict)}
                    if used & self_ref:
                        raise _VerdictError(
                            f"issue {issue['id']}: basis 不能引用 RUBRIC_REVIEW 自身"
                            f"（判词自证）；引题面/模型/结果或论文原句")
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    raise _VerdictError(
                        f"issue {issue['id']}: basis 锚点不可核对：{exc}"
                        f"（basis 必须是项目内真实存在的原文锚点）")
            severity = ("soft" if tier == "optional"
                        or (tier != "fatal" and category in {"claim", "presentation"})
                        else "hard")
            typed.append(dict(issue, category=category, severity=severity, tier=tier))
        # 覆盖率校验必须在 `if typed:` **之外**：issues 为空时 typed 也为空，若整段被跳过，
        # 一份「某必查项 failed + issues: [] + status: PASS」的侧车会被原样放行——failed 与 PASS
        # 自相矛盾却静默过关（v2 没有 v1 那条"批准不能与未解决项矛盾"的兜底）。
        covered = {cid for i in typed for cid in i["check_ids"]}
        if covered != failed:
            raise _VerdictError(f"failed 检查未关联返修 issue: {sorted(failed - covered)}")
        if typed and stage == "rubric":
            try:
                from lib.paper_profile import active_language
                english = active_language(root) == "en"
            except Exception:
                english = False
            if english:
                # English compliance redlines (language/page/anonymity/AI placement)
                # are paper-side; the generic fatal redline route would send them to
                # code and 13Repair would never see them.
                for item in typed:
                    if (item.get("tier") == "fatal"
                            and "rubric_redline" in item.get("check_ids", [])):
                        item["category"] = "claim"
                        item["severity"] = "hard"
        if typed:
            current = stage_order.index(stage)
            if stage == "rubric":
                return _rubric_route(decision, typed, stage_order, current)
            # Z4 统一（⑪ cross）：只处理论文内一致性。
            #   · claim/proof → REVISE_CLAIM（由驱动交 ⑬ fix 域内定点修）；
            #   · presentation → 延后给 Z5(⑭ format)；
            #   · 任何指向 Z1/Z2/Z3 的上游类别 → prior_gate_miss_requires_human（绝不自动回退前域）。
            if stage == "cross":
                claim_items = [i for i in typed if i["category"] in {"claim", "proof"}]
                pres_items = [i for i in typed if i["category"] == "presentation"]
                upstream_items = [i for i in typed if i not in claim_items and i not in pres_items]
                if upstream_items:
                    first_tgt = min((TARGETS[i["category"]] for i in upstream_items),
                                    key=stage_order.index)
                    return dict(decision, issues=typed, status="FAIL",
                                reason="prior_gate_miss_requires_human", target=None,
                                hold_for_user=True, prior_gate_miss=True,
                                prior_gate_miss_target=first_tgt,
                                prior_gate_miss_zone=stage_zone(first_tgt))
                deferred = [dict(i, deferred=True) for i in pres_items]
                existing_adv = [dict(a, deferred=True)
                                for a in (decision.get("advisories") or []) if isinstance(a, dict)]
                if claim_items:
                    result = dict(decision, issues=claim_items, status="REVISE_CLAIM",
                                  reason="content_repair_required")
                    if deferred or existing_adv:
                        result["advisories"] = existing_adv + deferred
                    result.pop("target", None)
                    return result
                return dict(decision, issues=[], status="PASS",
                            reason="advisories_deferred",
                            advisories=existing_adv + deferred)
            # Z5 选 B（⑮ verify）：绝不回 ⑨ 及以前。
            #   · 纯 claim → REVISE_CLAIM（由驱动走 ⑮→⑬ 相邻域限 1 轮小修）；
            #   · presentation（或混合 presentation + claim）→ NEEDS_FIX target="format"；
            #   · 任何 Z1/Z2/Z3（及非 claim 上游类别）→ prior_gate_miss_requires_human。
            if stage == "verify":
                claim_items = [i for i in typed if i["category"] == "claim"]
                pres_items = [i for i in typed if i["category"] == "presentation"]
                upstream_items = [i for i in typed if i not in claim_items and i not in pres_items]
                if upstream_items:
                    first_tgt = min((TARGETS[i["category"]] for i in upstream_items),
                                    key=stage_order.index)
                    return dict(decision, issues=typed, status="FAIL",
                                reason="prior_gate_miss_requires_human", target=None,
                                hold_for_user=True, prior_gate_miss=True,
                                prior_gate_miss_target=first_tgt,
                                prior_gate_miss_zone=stage_zone(first_tgt))
                if not pres_items and claim_items:
                    result = dict(decision, issues=claim_items, status="REVISE_CLAIM",
                                  reason="content_repair_required")
                    result.pop("target", None)
                    return result
                return dict(decision, issues=typed, target="format", status="NEEDS_FIX",
                            reason="content_repair_required")
            # `claim` 只能从「检查项不在 RESULT_CHECK_CATEGORY 里」产生，
            #   而 audit 的 REQUIRED 里有 `claim_scope`（唯一一项非反推类）——
            #   审查者对它填 category=claim 时会落到这里，交出有条件放行而不是回退重算。
            claim_only = all(i["category"] == "claim" for i in typed)
            if stage == "audit" and claim_only:
                # 纯 claim：显式交接给写作（不是向后返修请求）
                result = dict(decision, issues=typed, status="REVISE_CLAIM",
                              reason="content_repair_required")
                result.pop("target", None)
                return result
            backward = [i for i in typed if stage_order.index(TARGETS[i["category"]]) < current]
            forward = [i for i in typed if stage_order.index(TARGETS[i["category"]]) >= current]
            if not backward:
                return dict(decision, issues=[], status="PASS", reason="advisories_deferred",
                            advisories=[dict(i, deferred=True) for i in forward])
            pool = [i for i in backward if i["category"] != "claim"] or backward
            target = min((TARGETS[i["category"]] for i in pool), key=stage_order.index)
            if is_cross_zone_backward(stage, target):
                return dict(decision, issues=backward, status="FAIL",
                            reason="prior_gate_miss_requires_human", target=None,
                            hold_for_user=True, prior_gate_miss=True,
                            prior_gate_miss_target=target,
                            prior_gate_miss_zone=stage_zone(target),
                            **({"advisories": [dict(i, deferred=True) for i in forward]} if forward else {}))
            result = dict(decision, issues=backward, target=target, status="NEEDS_FIX",
                          reason="content_repair_required")
            if forward:
                result["advisories"] = [dict(i, deferred=True) for i in forward]
            return result
        if decision["status"] == "REVISE_CLAIM":
            raise _VerdictError("claim 交接必须有具体 failed 检查与修复项")
        return decision
    except _VerdictError as exc:
        return {"status": "UNVERIFIED", "reason": "verdict_malformed",
                "issues": [{"id": "verdict_schema", "severity": "hard",
                            "evidence": str(exc),
                            "fix": "按 docs/CONTENT_QUALITY.md 修正裁决 JSON（只补/改 .verdict.json，"
                                   "不要重做审查、不要改动报告本体）",
                            "recheck": "重写 reports/<REPORT>.verdict.json 后由门禁复评"}]}
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return {"status": "UNVERIFIED", "reason": "verdict_malformed",
                "issues": [{"id": "verdict_schema", "severity": "hard",
                            "evidence": str(exc),
                            "fix": "按 docs/CONTENT_QUALITY.md 修正裁决 JSON",
                            "recheck": "重写 reports/<REPORT>.verdict.json"}]}
