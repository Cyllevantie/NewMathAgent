# -*- coding: utf-8 -*-
"""创新台账自检：基线 → 失败模式 → 干预 → 可测增量 → 证伪 → 审计/稳健性。

为什么要有它：建模阶段最常见的“创新”是**方法名清单**（用了 PSO / 机器学习 /
材料坐标 / 灵敏度分析），但评委能感知的创新必须能回答四件事：

1. 基线模型是什么，头条数字/决策是什么；
2. 基线在什么条件下会错（失败模式）；
3. 改了什么，为什么这个改动能修掉它（可证伪命题）；
4. 改完哪个数字变了多少；如果没变，是否诚实降级。

台账拆成四份、各由一个阶段拥有：
`reports/INNOVATION_LEDGER.json`（② design）、
`reports/INNOVATION_MEASUREMENT.json`（④ measurement）、
`reports/INNOVATION_ROBUSTNESS.json`（⑥ robustness）、
`reports/INNOVATION_PAPER.json`（⑨ paper）。
本检查器按 id 把它们合并到**内存视图**里做机械核对：字段是否齐、引用是否存在、
adopted 是否真的测过、测失败是否降级、核心创新是否经过审计与稳健性检验、主答案
是否守住护栏。`kind="contribution"`（模型贡献）与 `kind="innovation"`（性能增量）分开：
contribution 用“朴素基线 + 一致性/差值证据”，不套主答案护栏，但同样要 ⑤ 复核；
⑨ 的创新点小节至少要有一条 innovation 或 contribution，不能为空
（台账槽位名 2.5；三问时正文实际编号是 2.4，检查器两者都收）。它**不**判断创新是否“新”
（那是 ③ 建模评审门禁的活），只保证“创新/贡献”这句话是**可证伪、可追踪、不会把主答案
带偏**的。⑤ 的复核结论写在独立的 `reports/INNOVATION_AUDIT.json`，不写回任何台账。

用法（项目根目录）::

    python lib/web/check_innovation.py --stage design
    python lib/web/check_innovation.py --stage code
    python lib/web/check_innovation.py --stage audit
    python lib/web/check_innovation.py --stage robustness
    python lib/web/check_innovation.py --stage write
    python lib/web/check_innovation.py --stage all

返回码 `0 = 通过`、`1 = 有问题`、`2 = 台账缺失/不可读`。
schema 与示例见 `skills/2Modeling-design/references/innovation-ledger.md`。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lib.check_coverage import row

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LEDGER_REL = "reports/INNOVATION_LEDGER.json"
MEASUREMENT_REL = "reports/INNOVATION_MEASUREMENT.json"
ROBUSTNESS_REL = "reports/INNOVATION_ROBUSTNESS.json"
PAPER_REL = "reports/INNOVATION_PAPER.json"
AUDIT_REL = "reports/INNOVATION_AUDIT.json"
# 设计台账只归 ②；下游三份 sidecar 各归 ④/⑥/⑨。把下游字段写回设计台账会让
#   ② 的产物指纹被下游合法写入打断（② 每轮重跑），所以这里显式禁止。
DESIGN_ONLY = ("measurement", "robustness", "paper", "key_processing",
               "audit", "claim_scope")
SIDE_ALLOWED = {
    MEASUREMENT_REL: {"measurement", "status", "downgrade_reason"},
    ROBUSTNESS_REL: {"robustness", "claim_scope", "core", "status", "downgrade_reason"},
    # key_processing 是 ⑨ 的论文侧登记：只在“合并后没有任何 adopted”时合法，
    #   用来证明 §2.4 仍有关键处理。它必须留在 PAPER_REL，
    #   不能写进设计台账，否则会绕过 ⑨ 的证据并打断 ② 的回执指纹。
    PAPER_REL: {"paper", "key_processing"},
}
STAGES = ("design", "code", "audit", "robustness", "write", "all")
TYPES = {"mechanism", "structure", "criterion", "evidence", "closure"}
LENSES = {"mechanism", "data", "adversarial", "optimization", "closure"}
KINDS = {"innovation", "contribution"}
STATUSES = {"adopted", "rejected", "downgraded"}
DESIGN_FIELDS = (
    "id", "question", "lens", "type", "baseline_id", "failure_mode",
    "intervention", "claim", "predicted_delta", "test", "kill_if", "status",
)
MEASUREMENT_FIELDS = ("source", "passed")
PRIMARY_FIELDS = ("metric", "baseline_value", "intervention_value",
                  "relative_change", "guard_passed")
AUDIT_VERDICTS = {"PASS", "FAIL", "REVISE", "UNVERIFIED"}
# ⑤ 的 evidence 是「复核了没有」的唯一机器凭据：只判非空时写 "x" 就能过。
# 要能追到具体产物（路径样 token），且不是「两列一致」这种没有指认对象的短句。
AUDIT_EVIDENCE_MIN_CHARS = 12
AUDIT_EVIDENCE_PATH_TOKENS = ("reports/", "code/", "results/", "figures/", "paper/")
# ⑥ SKILL 要求 core 项至少做 2 类扰动/重抽样/口径对照，并逐项记 what/result。
ROBUSTNESS_MIN_CHECKS = 2
# 合并 ④/⑤/⑥ 后 adopted 为空时，⑨ 仍可交“诚实的无采纳论文”。
#   首选 INNOVATION_PAPER.json 的 items[<id>].key_processing = {section, claim_id}；
#   退路是顶层 note/unregistered_because。空论文、只写一句空话、把降级项冒充 adopted
#   仍然必须失败（论文不能啥都没有）。
KEY_PROCESSING_MIN_NOTE_CHARS = 60
KEY_PROCESSING_MIN_MENTIONS = 2
KEY_PROCESSING_LABEL_RE = re.compile(r"关键处理[一二三四五六七八九十百0-9]+")
PAPER_KEY_PROCESSING_TITLE = "模型特点与关键处理"
PAPER_KEY_PROCESSING_MARK_RE = re.compile(
    r"\\textbf\{\s*关键处理[一二三四五六七八九十百0-9]+\s*[：:]")
# English template: same section/tag contract, English labels.
PAPER_KEY_PROCESSING_TITLE_EN = "Model Features and Key Treatments"
PAPER_KEY_PROCESSING_MARK_RE_EN = re.compile(
    r"\\textbf\{\s*Key Treatment\s+[A-Za-z0-9]+\s*[:：]")
KEY_PROCESSING_EVIDENCE_TOKENS = ("reports/", "results/", "code/",
                                  "figures/", "paper/")


def _text(value) -> bool:
    if not isinstance(value, str):
        return False
    v = value.strip()
    return bool(v) and v.lower() not in {"none", "null", "nan"}


def _num(value) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


_UNIT_PLACEHOLDERS = {"-", "--", "n/a", "na", "unknown", "tbd", "待定", "无"}


def _guard_unit(value) -> str:
    """Normalize supported unit spellings without converting numeric values."""
    from lib.visualization.field_color import normalize_unit
    name = normalize_unit(value).casefold()
    return {"℃": "degc", "°c": "degc", "celsius": "degc",
            "℉": "degf", "°f": "degf", "fahrenheit": "degf",
            "年": "year", "years": "year"}.get(name, name)


def _check_delta_units(m: dict, tag: str, issues: list) -> None:
    du = m.get("delta_unit")
    if not _text(du) or str(du).strip().casefold() in _UNIT_PLACEHOLDERS:
        issues.append(f"{tag}.delta_unit 必须写明有效单位（如 h、%、kg/m）")
        return
    norm_du = _guard_unit(du)
    for key in ("baseline_unit", "intervention_unit"):
        if key in m:
            val = m.get(key)
            if not _text(val) or _guard_unit(val) != norm_du:
                issues.append(f"{tag}.{key}={val!r} 与 delta_unit={du!r} 不一致；先统一量纲再作差")


def _guard_config(guard: dict, tag: str, issues: list) -> dict | None:
    """Validate the declared comparison scale and return its numeric policy."""
    start = len(issues)
    for key in ("metric", "why"):
        if not _text(guard.get(key)):
            issues.append(f"{tag}.{key} 必须是非空字符串")
    version = guard.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        issues.append(f"{tag}.schema_version 只能是整数 1 或 2；未知版本不能降级")
        return None
    fields = {"mode", "scale_type", "limit", "reference_scale", "zero_tolerance"}
    if version == 1:
        if fields.intersection(guard):
            issues.append(f"{tag} 含 v2 比较字段，必须显式声明 schema_version=2")
        allowed = guard.get("allowed_relative_change")
        if not _num(allowed) or not 0 <= allowed <= 1:
            issues.append(f"{tag}.allowed_relative_change 必须是 0–1 的相对值（10% 写 0.10，不要写 10）")
        return {"version": 1, "mode": "relative", "limit": allowed} if len(issues) == start else None
    mode = guard.get("mode")
    scale = guard.get("scale_type")
    unit = _guard_unit(guard.get("unit"))
    limit = guard.get("limit")
    if mode not in ("absolute", "relative", "task_reference"):
        issues.append(f"{tag}.mode 只能是 absolute、relative 或 task_reference")
    if scale not in ("ratio", "interval"):
        issues.append(f"{tag}.scale_type 只支持 ratio 或 interval；其他尺度需专用口径")
    if not _text(guard.get("unit")):
        issues.append(f"{tag}.unit 必须声明数值单位")
    if unit in {"ph", "ordinal", "grade", "rank", "档", "档位", "等级"}:
        issues.append(f"{tag}.unit={guard.get('unit')!r} 需要专用比较口径")
    if mode == "relative" and (scale != "ratio" or unit in {"degc", "degf"}):
        issues.append(f"{tag}.relative 仅用于比例尺度；任意零点量采用 absolute 或 task_reference")
    if not _num(limit) or limit < 0:
        issues.append(f"{tag}.limit 必须是非负有限数值")
    if "allowed_relative_change" in guard:
        issues.append(f"{tag} 的 v2 护栏使用 limit，不混用 allowed_relative_change")
    if mode == "relative":
        floor = guard.get("zero_tolerance")
        if not _num(floor) or floor < 0:
            issues.append(f"{tag}.zero_tolerance 必须声明同单位的非负有限近零界")
    elif "zero_tolerance" in guard:
        issues.append(f"{tag}.zero_tolerance 只用于 relative")
    if mode == "task_reference":
        reference = guard.get("reference_scale")
        if not _num(reference) or reference <= 0:
            issues.append(f"{tag}.reference_scale 必须是同差值单位的正有限尺度")
    elif "reference_scale" in guard:
        issues.append(f"{tag}.reference_scale 只用于 task_reference")
    if len(issues) != start:
        return None
    return {"version": 2, "mode": mode, "scale_type": scale,
            "unit": unit, "limit": float(limit),
            "reference_scale": guard.get("reference_scale"),
            "zero_tolerance": guard.get("zero_tolerance")}


def _check_primary_v2(primary: dict, policy: dict, tag: str, issues: list) -> None:
    """Recompute a quantitative guard from values expressed in one declared unit."""
    for key in ("metric", "baseline_value", "intervention_value", "unit", "change_value", "guard_passed"):
        if key not in primary:
            issues.append(f"{tag}.{key} 缺失")
    if not _text(primary.get("unit")) or _guard_unit(primary.get("unit")) != policy["unit"]:
        issues.append(f"{tag}.unit 与 primary_guard.unit 不一致；先统一单位再比较")
    if "relative_change" in primary:
        issues.append(f"{tag} 的 v2 测量使用 change_value，不混用 relative_change")
    valid = True
    for key in ("baseline_value", "intervention_value", "change_value"):
        if not _num(primary.get(key)):
            issues.append(f"{tag}.{key} 必须是有限数值")
            valid = False
    if not valid:
        return
    b, i = float(primary["baseline_value"]), float(primary["intervention_value"])
    diff = i - b
    if not math.isfinite(diff):
        issues.append(f"{tag}.change_value 无法重算：baseline/intervention 差值溢出")
        return
    mode = policy["mode"]
    if mode == "relative":
        if abs(b) <= float(policy["zero_tolerance"]):
            issues.append(f"{tag}.baseline_value 为零或近零；改用 absolute 或 task_reference，不截断分母")
            return
        expected = diff / abs(b)
    elif mode == "task_reference":
        expected = diff / float(policy["reference_scale"])
    else:
        expected = diff
    if not math.isfinite(expected):
        issues.append(f"{tag}.change_value 无法重算：比较结果溢出")
        return
    actual = float(primary["change_value"])
    if abs(actual - expected) > 5e-3 * max(1.0, abs(expected)):
        issues.append(f"{tag}.change_value={actual} 与重算 {mode}={expected:.6g} 不一致")
    should_pass = abs(expected) <= policy["limit"] + 1e-12
    if primary.get("guard_passed") is not should_pass:
        issues.append(f"{tag}.guard_passed={primary.get('guard_passed')} 与重算变化={expected:.6g} / limit={policy['limit']} 不一致")


def _answer_text(value) -> bool:
    """定性主答案的非空判定：拒绝 None、空串、'None'/'null'/'nan' 这类占位。"""
    if isinstance(value, str):
        return bool(value.strip()) and value.strip().lower() not in {"none", "null", "nan"}
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return math.isfinite(float(value))
        except (OverflowError, ValueError):
            return False
    return False


def _audit_evidence_ok(value) -> bool:
    """⑤ 复核证据必须可追到具体产物：≥12 字且含路径样 token。

    只判非空挡不住 `"evidence": "x"` —— 一句占位就过，等于没有复核记录；
    长度门槛再挡掉「两列一致」这种没有指认对象的短句。
    """
    if not _text(value):
        return False
    evidence = value.strip().lower()
    return (len(evidence) >= AUDIT_EVIDENCE_MIN_CHARS
            and any(token in evidence for token in AUDIT_EVIDENCE_PATH_TOKENS))


def _load(root: Path):
    path = root / LEDGER_REL
    if not path.is_file():
        return None, [
            f"缺创新台账 `{LEDGER_REL}`：② 建模设计必须先写基线卡与候选台账，"
            "不能只在报告里写一句“创新点”。schema 见 "
            "`skills/2Modeling-design/references/innovation-ledger.md`。"
        ]
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001 - 报错要给 agent 看
        return None, [f"创新台账不可读（{path}）：{exc}"]
    if not isinstance(data, dict):
        return None, [f"创新台账根节点必须是对象，实际是 {type(data).__name__}"]
    return data, []


def _check_design_ownership(data, issues):
    """设计台账不许夹带下游字段：measurement/robustness/paper/audit/claim_scope。

    这四个字段分别由 ④/⑥/⑨/⑤ 写在自己的文件里。若仍塞在 `INNOVATION_LEDGER.json`，
       下游一改，② 的回执 outputs 就变 ⇒ ② 每轮重跑并级联 ③④。
    """
    items = data.get("items")
    if not isinstance(items, list):
        return
    for idx, item in enumerate(items, 1):
        if not isinstance(item, dict):
            continue
        for field in DESIGN_ONLY:
            if field in item:
                issues.append(
                    f"items[{idx}].{field} 不属于设计台账："
                    "measurement→INNOVATION_MEASUREMENT.json（④）、"
                    "robustness/claim_scope→INNOVATION_ROBUSTNESS.json（⑥）、"
                    "paper/key_processing→INNOVATION_PAPER.json（⑨）、"
                    "audit→INNOVATION_AUDIT.json（⑤）；"
                    "写回设计台账会让 ② 的回执每轮自失效"
                )


def _merge_sidecar(root: Path, rel: str, data, issues):
    """把某阶段自己的 sidecar 合并进内存视图；不改盘上的设计台账。"""
    path = root / rel
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        issues.append(f"`{rel}` 不可读：{exc}")
        return None
    if not isinstance(doc, dict):
        issues.append(f"`{rel}` 根节点必须是对象")
        return None
    if type(doc.get("schema_version")) is not int or doc.get("schema_version") != 1:
        issues.append(f"`{rel}` 的 `schema_version` 必须是整数 1")
    raw = doc.get("items")
    if not isinstance(raw, dict):
        issues.append(f"`{rel}` 必须含 `items`（id → 该阶段字段）")
        return None
    items = data.get("items")
    items = items if isinstance(items, list) else []
    by_id = {i.get("id"): i for i in items
             if isinstance(i, dict) and isinstance(i.get("id"), str)}
    allowed = SIDE_ALLOWED[rel]
    for key, val in raw.items():
        if key not in by_id:
            issues.append(f"`{rel}` 的 id={key!r} 不在设计台账里")
            continue
        if not isinstance(val, dict):
            issues.append(f"`{rel}` 的 id={key!r} 必须是对象")
            continue
        for field, value in val.items():
            if field not in allowed:
                issues.append(f"`{rel}` 的 id={key!r} 含不属于本阶段的字段 {field!r}")
                continue
            if field == "status":
                old = str(by_id[key].get("status") or "")
                # Downstream sidecars may only echo the design status or
                # downgrade an adopted item.  A rejected/downgraded candidate
                # must never be flipped to adopted by ④/⑥/⑨.
                if value != old and not (old == "adopted" and value == "downgraded"):
                    issues.append(
                        f"`{rel}` 的 id={key!r} 不能把 status 从 {old!r} 改为 {value!r}："
                        f"下游只能降级（adopted→downgraded），不能翻案")
                    continue
                by_id[key][field] = value
                continue
            by_id[key][field] = value
    return doc


def _check_schema(data, root: Path, issues):
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        issues.append("`schema_version` 必须是整数 1（true/1.0 不算）")
    report = data.get("report")
    if not _text(report):
        issues.append("`report` 必须指向建模报告（通常 reports/ANALYSIS_MODELING_REPORT.md）")
    elif not (root / report).is_file():
        issues.append(f"`report` 指向的文件不存在：{report}")

    panel = data.get("panel")
    if not isinstance(panel, dict):
        issues.append("缺 `panel`：记录本轮跑了哪些视角、共几个候选")
    else:
        lenses = panel.get("lenses")
        if not isinstance(lenses, list) or len({str(x) for x in lenses}) < 4:
            issues.append(
                "`panel.lenses` 至少要有 4 个不同视角"
                "（closure 与 adversarial 各需其一；纯优化/决策题可用 optimization 顶替其中一项）")
        else:
            lens_set = {str(x) for x in lenses}
            if not ({"adversarial", "optimization"} & lens_set):
                issues.append(
                    "`panel.lenses` 至少要有一个对抗/审稿视角或优化视角"
                    "（默认 adversarial；纯优化题可用 optimization 代替）"
                )
            if not ({"closure", "optimization"} & lens_set):
                issues.append(
                    "`panel.lenses` 必须含 closure（闭合/一致性）视角；"
                    "纯优化/决策题可用 optimization 代替。"
                    "无论物理/机理题、数据/统计/评价题还是混合优化/决策题，常存在同一量或口径被多处重复定义、"
                    "校准/删失/防泄漏/可辨识性或可行域/对偶/约束紧致性未闭合的问题，"
                    "不查闭合就只能提出局部假设，提不出模型层贡献"
                )
        candidates = panel.get("candidates")
        if not isinstance(candidates, int) or isinstance(candidates, bool) or candidates < 3:
            issues.append("`panel.candidates` 必须是 ≥3 的整数（至少 3 个候选）")

    baselines = data.get("baselines")
    if not isinstance(baselines, list) or not baselines:
        issues.append("`baselines` 至少要有 1 条基线卡")
        baselines = []
    seen_base = set()
    for idx, base in enumerate(baselines, 1):
        tag = f"baselines[{idx}]"
        if not isinstance(base, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        for key in ("id", "question", "model", "headline"):
            if not _text(base.get(key)):
                issues.append(f"{tag}.{key} 必须是非空字符串")
        bid = base.get("id")
        if _text(bid):
            if bid in seen_base:
                issues.append(f"{tag}.id 重复：{bid}")
            seen_base.add(bid)

    items = data.get("items")
    if not isinstance(items, list):
        issues.append("`items` 必须是数组（至少 3 个候选，含 rejected）")
        items = []
    elif len(items) < 3:
        issues.append("`items` 至少要有 3 个候选（含 rejected），不能只记采用项")
    # A panel that was cut short (stage timeout / a lens agent still running)
    # must not pass just because `panel.lenses` lists four names: every declared
    # lens has to leave at least one candidate in `items`.
    lens_list = (panel.get("lenses") if isinstance(panel, dict) else None) or []
    declared = {str(x) for x in lens_list if str(x).strip()}
    produced = {str(it.get("lens")) for it in items
                if isinstance(it, dict) and _text(it.get("lens"))}
    missing_lenses = sorted(declared - produced)
    if missing_lenses:
        issues.append(
            "`panel.lenses` 声明了 " + "、".join(missing_lenses) +
            "，但 items 里没有这些视角的候选 —— 该视角没跑完/超时被跳过，"
            "不能算多视角通过。重跑缺口视角，或把它从 panel.lenses 删掉"
            "（删后不足 4 个不同视角仍然不通过）")
    return seen_base, items


def _check_design(data, root: Path, issues, stage="design"):
    seen_base, items = _check_schema(data, root, issues)
    baselines = data.get("baselines")
    baselines = baselines if isinstance(baselines, list) else []
    base_q = {
        b.get("id"): b.get("question")
        for b in baselines
        if isinstance(b, dict) and _text(b.get("id"))
    }
    adopted, core = [], []
    seen_item = set()
    for idx, item in enumerate(items, 1):
        tag = f"items[{idx}]"
        if not isinstance(item, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        iid = item.get("id")
        if _text(iid):
            if iid in seen_item:
                issues.append(f"{tag}.id 重复：{iid}（一个 id 只能对应一个候选）")
            seen_item.add(iid)
        for key in DESIGN_FIELDS:
            if not _text(item.get(key)):
                issues.append(f"{tag}.{key} 必须是非空字符串")
        lens = item.get("lens")
        if _text(lens) and lens not in LENSES:
            issues.append(f"{tag}.lens={lens!r} 不在 {sorted(LENSES)}")
        typ = item.get("type")
        if _text(typ) and typ not in TYPES:
            issues.append(f"{tag}.type={typ!r} 不在 {sorted(TYPES)}")
        status = item.get("status")
        if _text(status) and status not in STATUSES:
            issues.append(f"{tag}.status={status!r} 不在 {sorted(STATUSES)}")
        kind = item.get("kind") or "innovation"
        if kind not in KINDS:
            issues.append(f"{tag}.kind={kind!r} 不在 {sorted(KINDS)}")
        bid = item.get("baseline_id")
        if _text(bid) and seen_base and bid not in seen_base:
            issues.append(f"{tag}.baseline_id 指向不存在的基线：{bid}")
        if _text(bid) and bid in base_q and _text(item.get("question")) \
                and base_q[bid] != item.get("question"):
            issues.append(
                f"{tag}.question={item.get('question')!r} 与基线 {bid} 的 question="
                f"{base_q[bid]!r} 不一致"
            )
        if status == "adopted":
            adopted.append(item)
            if kind == "contribution":
                # 模型贡献：基线是“朴素/不完整模型”，不是主模型；不套主答案护栏。
                # 但必须写清贡献本身、朴素基线错在哪、证据在哪（④ 再填 measurement）。
                for key in ("contribution", "baseline_is_naive", "contribution_evidence"):
                    if not _text(item.get(key)):
                        issues.append(
                            f"{tag}.{key} 必须是非空字符串（contribution 项必填）："
                            "contribution=贡献是什么；baseline_is_naive=朴素基线为什么错；"
                            "contribution_evidence=验证证据/路径")
                if item.get("core") is not False:
                    issues.append(
                        f"{tag}.core 必须是 false：contribution 是关键处理，不是核心创新；"
                        "core 只给 kind=innovation")
                if item.get("primary_guard") is not None:
                    issues.append(
                        f"{tag}.primary_guard 不应出现在 contribution：它的基线是朴素模型，"
                        "主答案护栏不适用；请改 kind=innovation 或删除 primary_guard")
            else:
                if not isinstance(item.get("core"), bool):
                    issues.append(f"{tag}.core 必须是 true/false（adopted 项必填）")
                guard = item.get("primary_guard")
                gtag = f"{tag}.primary_guard"
                if not isinstance(guard, dict):
                    issues.append(
                        f"{gtag} 缺失：adopted 必须写主答案护栏（metric / why；"
                        "v1 用 allowed_relative_change，v2 声明 schema_version=2 与 mode/scale_type/unit/limit）。"
                        "创新默认只能让主答案在护栏内变化；超出且无独立证据 = 模型被带偏，不是创新"
                    )
                else:
                    _guard_config(guard, gtag, issues)
                if item.get("core") is True:
                    core.append(item)
        elif status == "rejected" and not _text(item.get("reject_reason")):
            issues.append(f"{tag} 是 rejected，必须写 `reject_reason`")
        elif status == "downgraded" and not _text(item.get("downgrade_reason")):
            issues.append(f"{tag} 是 downgraded，必须写 `downgrade_reason`")
    if len(core) > 1:
        issues.append(
            f"core=true 的 adopted 有 {len(core)} 个（{[i.get('id') for i in core]}）："
            "一篇论文最多 1 个核心创新，其余写成 supporting/关键处理"
        )
    innovations = [i for i in adopted
                   if (i.get("kind") or "innovation") != "contribution"]
    if len(innovations) > 2:
        issues.append(
            f"adopted 有 {len(innovations)} 个创新（{[i.get('id') for i in innovations]}）："
            "最多 1 core + 1 supporting；其余必须 rejected 或写成 kind=contribution（关键处理）"
        )
    contributions = [i for i in adopted
                     if (i.get("kind") or "innovation") == "contribution"]
    if len(contributions) > 3:
        issues.append(
            f"adopted 有 {len(contributions)} 个 contribution（{[i.get('id') for i in contributions]}）："
            "「模型特点与关键处理」最多 3 条；其余必须 rejected 或合并进一条"
        )
    if not any(isinstance(i, dict) and i.get("type") in {"closure", "structure", "criterion"}
               for i in items):
        issues.append(
            "候选里没有模型层（type=closure/structure/criterion）：九条全是机理/参数假设时，"
            "论文只能写“关键处理”却拿不出模型贡献；请补一条闭合/结构/判据候选"
        )
    if not adopted:
        downgraded = [
            i for i in items
            if isinstance(i, dict) and i.get("status") == "downgraded"
            and _text(i.get("downgrade_reason"))
        ]
        if _text(data.get("no_adoption_reason")):
            # ② 明确声明“本题没有值得做的增量”：机械上允许 ②-⑥ 收尾。⑨ 要用已降级
            # contribution 的 key_processing（或满足条件的 note）在 §2.4/2.5 写「关键处理X」；
            # 只有台账本身缺 contribution/证据（design blocker）才回 ②，不是“2.4 为空”就回 ②。
            pass
        elif stage == "design":
            issues.append(
                "没有 adopted 项时必须写 `no_adoption_reason`：说明为什么本题没有值得做的增量，"
                "不能空着让读者以为忘了做"
            )
        elif not downgraded:
            issues.append(
                "没有 adopted，也没有任何 `downgraded + downgrade_reason`："
                "④/⑤ 测失败后必须留下降级记录，不能把候选删掉当没发生"
            )
    return adopted, core


def _source_exists(root: Path, source: str) -> bool:
    if source.startswith(("http://", "https://")):
        return True
    return (root / source).is_file()


def _check_contribution_measurement(root: Path, issues, item):
    """contribution 的验证：不要求主答案 primary/guard，只要求有来源、有结论。

    它可以是定量（朴素基线 vs 本文结构的差值，如某状态量漂移 −10.98% → 0、某关键指标差 −0.0052 h），
    也可以是定性（一致性/必要性证据）。关键是不能只写一句“更好”。
    """
    tag = f"{item.get('id', '?')}.measurement"
    m = item.get("measurement")
    if not isinstance(m, dict):
        issues.append(
            f"{tag} 缺失：contribution 必须在 {MEASUREMENT_REL} 写验证结果"
            "（kind/passed/source/evidence）")
        return
    kind = m.get("kind", "qualitative")
    if kind not in ("quantitative", "qualitative"):
        issues.append(f"{tag}.kind={kind!r} 只能是 quantitative 或 qualitative")
    if "passed" not in m or not isinstance(m.get("passed"), bool):
        issues.append(f"{tag}.passed 必须是 true/false")
    source = m.get("source")
    if not _text(source):
        issues.append(f"{tag}.source 必须是非空路径（不能空串/None）")
    elif not _source_exists(root, source):
        issues.append(f"{tag}.source 指向的文件不存在：{source}")
    if kind == "quantitative":
        for key in ("baseline_value", "intervention_value", "delta"):
            if not _num(m.get(key)):
                issues.append(f"{tag}.{key} 必须是有限数值")
        b, i, d = m.get("baseline_value"), m.get("intervention_value"), m.get("delta")
        if _num(b) and _num(i) and _num(d):
            expect = float(i) - float(b)
            if not math.isfinite(expect):
                issues.append(f"{tag}.delta 无法核对：baseline/intervention 差值溢出浮点范围")
            elif abs(float(d) - expect) > 5e-3 * max(1.0, abs(expect)):
                issues.append(
                    f"{tag}.delta={d} 与 intervention_value - baseline_value="
                    f"{expect:.6g} 不一致；贡献的差值也必须和两列对得上"
                )
        _check_delta_units(m, tag, issues)
    elif not _text(m.get("evidence")):
        issues.append(f"{tag}.evidence 缺失：定性贡献也要写证据/反例/一致性对照")
    if m.get("primary") is not None:
        issues.append(
            f"{tag}.primary 不应出现在 contribution：contribution 的基线不是主模型，"
            "主答案护栏不适用；要报主答案就说明它其实是 innovation，请改 kind")
    if m.get("passed") is False:
        issues.append(
            f"{tag}.passed=false，但 {item.get('id')} 仍是 contribution："
            "必须改成 rejected/downgraded 并写原因，不能把未验证的处理写成贡献")


def _check_measurement(root: Path, issues, adopted):
    for item in adopted:
        if (item.get("kind") or "innovation") == "contribution":
            _check_contribution_measurement(root, issues, item)
            continue
        tag = f"{item.get('id', '?')}.measurement"
        m = item.get("measurement")
        if not isinstance(m, dict):
            issues.append(
                f"{tag} 缺失：adopted 必须在 {MEASUREMENT_REL} 写实测值"
                "（基线/干预/差值/来源）")
            continue
        kind = m.get("kind", "quantitative")
        if kind not in ("quantitative", "qualitative"):
            issues.append(f"{tag}.kind={kind!r} 只能是 quantitative 或 qualitative")
        for key in MEASUREMENT_FIELDS:
            if key not in m:
                issues.append(f"{tag}.{key} 缺失")
        if not isinstance(m.get("passed"), bool):
            issues.append(f"{tag}.passed 必须是 true/false")
        source = m.get("source")
        if not _text(source):
            issues.append(f"{tag}.source 必须是非空路径（不能空串/None）")
        elif not _source_exists(root, source):
            issues.append(f"{tag}.source 指向的文件不存在：{source}")
        if kind == "quantitative":
            for key in ("baseline_value", "intervention_value", "delta"):
                if not _num(m.get(key)):
                    issues.append(f"{tag}.{key} 必须是有限数值")
            b, i, d = m.get("baseline_value"), m.get("intervention_value"), m.get("delta")
            if _num(b) and _num(i) and _num(d):
                expect = float(i) - float(b)
                if not math.isfinite(expect):
                    issues.append(f"{tag}.delta 无法核对：baseline/intervention 差值溢出浮点范围")
                elif abs(float(d) - expect) > 5e-3 * max(1.0, abs(expect)):
                    issues.append(
                        f"{tag}.delta={d} 与 intervention_value - baseline_value="
                        f"{expect:.6g} 不一致；不能自报一个与两列对不上的差值"
                    )
            _check_delta_units(m, tag, issues)
        elif kind == "qualitative":
            if not _text(m.get("evidence")):
                issues.append(f"{tag}.evidence 缺失：定性结果也要写证据/反例测试")
        primary = m.get("primary")
        ptag = f"{tag}.primary"
        if not isinstance(primary, dict):
            issues.append(
                f"{ptag} 缺失：adopted 必须同时报主答案在 baseline/intervention 下的值，"
                "不能只报一个对创新有利的次要指标"
            )
        else:
            guard = item.get("primary_guard")
            guard = guard if isinstance(guard, dict) else {}
            pkind = primary.get("kind", "quantitative")
            if pkind not in ("quantitative", "qualitative"):
                issues.append(f"{ptag}.kind={pkind!r} 只能是 quantitative 或 qualitative")
            if not _text(primary.get("metric")):
                issues.append(f"{ptag}.metric 必须非空")
            if (_text(guard.get("metric")) and _text(primary.get("metric"))
                    and guard.get("metric") != primary.get("metric")):
                issues.append(
                    f"{ptag}.metric={primary.get('metric')!r} 与 primary_guard.metric="
                    f"{guard.get('metric')!r} 不一致：④ 不能换一个主答案来避开护栏"
                )
            if not isinstance(primary.get("guard_passed"), bool):
                issues.append(f"{ptag}.guard_passed 必须是 true/false")
            policy = _guard_config(guard, f"{ptag}.guard", [])
            if pkind == "qualitative":
                if policy is not None and policy["version"] == 2:
                    issues.append(f"{ptag}: v2 数值护栏不能用 qualitative 主答案绕过")
                for key in ("metric", "baseline_value", "intervention_value", "guard_passed"):
                    if key not in primary:
                        issues.append(f"{ptag}.{key} 缺失")
                if not _answer_text(primary.get("baseline_value")):
                    issues.append(f"{ptag}.baseline_value 必须写明基线的主答案（可为文字，不能 None/空）")
                if not _answer_text(primary.get("intervention_value")):
                    issues.append(f"{ptag}.intervention_value 必须写明干预后的主答案（可为文字，不能 None/空）")
            elif policy is not None and policy["version"] == 2:
                _check_primary_v2(primary, policy, ptag, issues)
            elif policy is not None:
                if "change_value" in primary:
                    issues.append(f"{ptag} 的 v2 测量不能配 schema_version=1 护栏")
                if _text(guard.get("unit")) or _text(primary.get("unit")):
                    if not (_text(guard.get("unit")) and _text(primary.get("unit"))) or (
                        _guard_unit(primary.get("unit")) != _guard_unit(guard.get("unit"))
                    ):
                        issues.append(f"{ptag}.unit 与 primary_guard.unit 不一致；先统一单位再比较")
                for key in PRIMARY_FIELDS:
                    if key not in primary:
                        issues.append(f"{ptag}.{key} 缺失")
                for key in ("baseline_value", "intervention_value", "relative_change"):
                    if not _num(primary.get(key)):
                        issues.append(f"{ptag}.{key} 必须是有限数值")
                b, i, rel = (primary.get("baseline_value"),
                             primary.get("intervention_value"),
                             primary.get("relative_change"))
                expected_rel = None
                if _num(b) and _num(i):
                    if float(b) == 0:
                        issues.append(f"{ptag}.baseline_value 不能为 0（无法计算相对变化）")
                    else:
                        diff = float(i) - float(b)
                        expected_rel = diff / abs(float(b)) if math.isfinite(diff) else None
                        if expected_rel is None or not math.isfinite(expected_rel):
                            issues.append(f"{ptag}.relative_change 无法重算：baseline/intervention 差值溢出")
                        elif _num(rel) and abs(float(rel) - expected_rel) > 5e-3 * max(1.0, abs(expected_rel)):
                            issues.append(
                                f"{ptag}.relative_change={rel} 与 "
                                f"(intervention-baseline)/|baseline|={expected_rel:.6g} 不一致；"
                                "不能自报一个与两列对不上的比例"
                            )
                allowed = guard.get("allowed_relative_change")
                checked_rel = expected_rel
                if _num(allowed) and checked_rel is not None:
                    should_pass = abs(checked_rel) <= float(allowed) + 1e-12
                    if primary.get("guard_passed") is not should_pass:
                        issues.append(
                            f"{ptag}.guard_passed={primary.get('guard_passed')} 与 "
                            f"|重算相对变化|={abs(checked_rel):.4g} / allowed={allowed} 不一致"
                        )
            if primary.get("guard_passed") is False and not _text(primary.get("independent_evidence")):
                issues.append(
                    f"{ptag}.guard_passed=false 但没有 `independent_evidence`："
                    "主答案大幅偏离基线时，必须有独立证据（实验/文献/多模型一致/题面给定值）"
                    "证明是基线错了；没有就只能降级，不能把偏离包装成创新"
                )
        if m.get("passed") is False:
            issues.append(
                f"{tag}.passed=false，但 {item.get('id')} 仍是 adopted："
                "必须改成 downgraded 并写 downgrade_reason，不能把失败结果继续叫创新"
            )


def _merge_external_audit(root: Path, data, issues):
    """⑤ 是门禁，不能改自己的输入台账（否则会被判“执行期间输入变更”）。

    所以 ⑤ 把复核结果写到独立的 `reports/INNOVATION_AUDIT.json`，本函数按 id 合并到
    ledger 的内存副本里再校验；台账本身保持 ② 的设计 + ④ 的 measurement。
    """
    path = root / AUDIT_REL
    if not path.is_file():
        return
    try:
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        issues.append(f"创新复核文件不可读（{path}）：{exc}")
        return
    if not isinstance(doc, dict):
        issues.append(f"`{AUDIT_REL}` 根节点必须是对象")
        return
    if type(doc.get("schema_version")) is not int or doc.get("schema_version") != 1:
        issues.append(f"`{AUDIT_REL}` 的 `schema_version` 必须是整数 1")
    items = doc.get("items")
    if not isinstance(items, dict):
        issues.append(f"`{AUDIT_REL}` 必须含 `items`（id → verdict/evidence）")
        return
    ledger_items = data.get("items")
    ledger_items = ledger_items if isinstance(ledger_items, list) else []
    # 台账里的 audit 块一律不算数：⑤ 的复核只能来自外部文件。先清空，
    # 再按外部文件逐 id 覆盖；缺 id 的 adopted 项会在 _check_audit 里报缺失。
    for item in ledger_items:
        if isinstance(item, dict):
            item.pop("audit", None)
    ledger_ids = {i.get("id") for i in ledger_items
                  if isinstance(i, dict) and isinstance(i.get("id"), str)}
    for key, val in items.items():
        if key not in ledger_ids:
            issues.append(f"`{AUDIT_REL}` 的 id={key!r} 不在台账里")
            continue
        if not isinstance(val, dict):
            issues.append(f"`{AUDIT_REL}` 的 id={key!r} 必须是对象")
            continue
        for item in ledger_items:
            if isinstance(item, dict) and item.get("id") == key:
                item["audit"] = val


def _check_audit(issues, adopted, require_pass=False):
    for item in adopted:
        tag = f"{item.get('id', '?')}.audit"
        audit = item.get("audit")
        if not isinstance(audit, dict):
            issues.append(f"{tag} 缺失：⑤ 必须对 adopted 项做独立复核")
            continue
        verdict = audit.get("verdict")
        if not isinstance(verdict, str) or verdict not in AUDIT_VERDICTS:
            issues.append(f"{tag}.verdict={verdict!r} 不在 {sorted(AUDIT_VERDICTS)}")
        if not _audit_evidence_ok(audit.get("evidence")):
            issues.append(
                f"{tag}.evidence 必须是可核对的复核记录：至少 {AUDIT_EVIDENCE_MIN_CHARS} 字，"
                "并含 reports/、code/、results/、figures/、paper/ 之一的路径"
                "（写 \"x\" 这类占位、或只说\"两列一致\"都没法核对）"
            )
        # ⑤ 本阶段允许 FAIL（发现失败正是门禁的职责）；但 ⑥/⑨ 不能在 FAIL 之后继续用该项。
        if require_pass and verdict != "PASS":
            issues.append(
                f"{tag}.verdict={verdict!r}：⑤ 未 PASS，⑥/⑨ 不能继续把该项当作已复核的创新"
            )


def _check_robustness(issues, adopted, core):
    core_ids = {id(x) for x in core}
    for item in adopted:
        if id(item) not in core_ids:
            continue
        tag = f"{item.get('id', '?')}.robustness"
        rob = item.get("robustness")
        if not isinstance(rob, dict):
            issues.append(
                f"{tag} 缺失：core 项必须在 {ROBUSTNESS_REL} 做稳健性检验（⑥）")
            continue
        if not isinstance(rob.get("survives"), bool):
            issues.append(f"{tag}.survives 必须是 true/false")
        if not _text(rob.get("evidence")):
            issues.append(f"{tag}.evidence 必须非空")
        # SKILL ⑥ 要求「至少做 2 类扰动/重抽样/口径对照」，并逐项记 what/result。
        #   只查 survives/evidence 时，一句「三组扰动方向一致」就能过 —— 读者无法知道
        #   到底扰了什么、每项结果如何，稳健性检验退化成一句自述。
        checks = rob.get("checks")
        if not isinstance(checks, list) or len(checks) < ROBUSTNESS_MIN_CHECKS:
            issues.append(
                f"{tag}.checks 必须是长度 ≥{ROBUSTNESS_MIN_CHECKS} 的列表："
                "逐项写做了什么扰动/重抽样/口径对照，以及该条件下的实际结果"
                "（只有一句 evidence 不算做了稳健性检验）"
            )
        else:
            seen_what = set()
            for idx, check in enumerate(checks, 1):
                ctag = f"{tag}.checks[{idx}]"
                if not isinstance(check, dict):
                    issues.append(f"{ctag} 必须是对象（what/result）")
                    continue
                what = check.get("what")
                if not _text(what):
                    issues.append(f"{ctag}.what 必须非空（写清扰动/对照的条件）")
                else:
                    key = " ".join(what.split()).lower()
                    if key in seen_what:
                        issues.append(
                            f"{ctag}.what={what!r} 重复：同一项检查不要重复记，"
                            f"至少要有 {ROBUSTNESS_MIN_CHECKS} 个不同的检查"
                        )
                    seen_what.add(key)
                if not _text(check.get("result")):
                    issues.append(f"{ctag}.result 必须非空（写该条件跑出来的实际结果）")
        if rob.get("survives") is False:
            if not _text(item.get("claim_scope")):
                issues.append(
                    f"{tag}.survives=false 时必须写 `claim_scope`：把结论限定到实际成立的范围内"
                )
            issues.append(
                f"{tag}.survives=false 的 core 项不能继续保留 core=true："
                "⑥ 必须把它改为 core=false（supporting/关键处理）或 status=downgraded，"
                "否则 ⑨ 无法把它放进创新点小节"
            )


def _paper_is_english(root: Path) -> bool:
    try:
        from lib.paper_profile import active_language
        return active_language(root) == "en"
    except Exception:
        try:
            data = json.loads((Path(root) / "paper/structure.json")
                              .read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return False
        return isinstance(data, dict) and str(data.get("language") or "") == "en"


def _innovation_slot(root: Path) -> str:
    """创新点小节的实际编号 = `2.(问题数+1)`：三问 2.4、四问 2.5。

    取不到问题数时沿用旧槽位名 `2.5`（检查器与旧台账的约定）。
    """
    n = 0
    try:
        data = json.loads((root / "paper" / "structure.json")
                          .read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            data = {}
        raw = data.get("problem_count") or data.get("intake_subquestion_count") or 0
        n = 0 if isinstance(raw, bool) else int(raw)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        n = 0
    if not n:
        nums = []
        sections = root / "paper" / "sections"
        if sections.is_dir():
            for p in sections.glob("5_problem*.tex"):
                m = re.match(r"5_problem(\d+)", p.name)
                if m:
                    nums.append(int(m.group(1)))
        n = max(nums or [0])
    return f"2.{n + 1}" if n else "2.5"


def _in_innovation_section(section, slot: str | None) -> bool:
    """接受实际编号（如 2.4）或旧台账槽位名 2.5；英文模板只要求非空节名。"""
    s = str(section or "").strip()
    if slot is None:
        return bool(s)
    for key in (slot, "2.5"):
        if s == key or s.startswith(key + "."):
            return True
    return False


def _mentions_id(text, iid):
    """按 id 边界匹配，避免 INN-1 命中 INN-10。"""
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(str(iid)) + r"(?![A-Za-z0-9_])",
                     str(text)) is not None


def _names_slot(text, slot):
    """note 里的 2.4/2.5 必须是小节编号，不能命中 2.40 / 12.4；英文只要求非空。"""
    if slot is None:
        return bool(str(text or "").strip())
    return re.search(r"(?<![\d.])" + re.escape(str(slot)) + r"(?![\d])",
                     str(text)) is not None


def _downstream_failed(item):
    """④/⑥ 是否留下了失败证据。

    设计台账里自己写一个 status=downgraded 不算：那会绕过 ④/⑤/⑥ 的实测。
    只有 measurement.passed=false 或 robustness.survives=false 才算“测失败后降级”。
    """
    measurement = item.get("measurement")
    if isinstance(measurement, dict) and measurement.get("passed") is False:
        return True
    robustness = item.get("robustness")
    if isinstance(robustness, dict) and robustness.get("survives") is False:
        return True
    return False


def _downgraded_contribution_ids(all_items):
    """合并视图里“下游测失败后降级”的 contribution id。"""
    ids = set()
    for item in all_items:
        if not isinstance(item, dict):
            continue
        iid = item.get("id")
        if (isinstance(iid, str) and _text(iid)
                and item.get("kind") == "contribution"
                and item.get("status") == "downgraded"
                and _text(item.get("downgrade_reason"))
                and _downstream_failed(item)):
            ids.add(iid)
    return ids


def _paper_note_ok(text, slot, downgraded_ids):
    """退路：note/unregistered_because 必须点名小节与至少两处关键处理。

    只看“非空”会被一句“2.4 有关键处理”骗过；这里要求：
      · ≥60 字；· 含小节编号；· 含「关键处理」；
      · ≥2 个不同的「关键处理X」标签或 downgraded 候选 id；
      · 至少一个证据 token（数字，或 reports/results/... 路径）。
    """
    if not _text(text):
        return False
    text = str(text).strip()
    mentions = set(KEY_PROCESSING_LABEL_RE.findall(text))
    mentions |= {iid for iid in downgraded_ids if _mentions_id(text, iid)}
    # 小节编号本身也是数字，不能拿它当“证据 token”：先把它从文本里去掉再找数字。
    evidence_text = re.sub(r"(?<![\d.])" + re.escape(str(slot)) + r"(?![\d])",
                           " ", text)
    has_evidence = bool(re.search(r"\d", evidence_text)) or any(
        tok in text for tok in KEY_PROCESSING_EVIDENCE_TOKENS)
    return (len(text) >= KEY_PROCESSING_MIN_NOTE_CHARS
            and _names_slot(text, slot)
            and "关键处理" in text
            and len(mentions) >= KEY_PROCESSING_MIN_MENTIONS
            and has_evidence)


def _paper_key_processing(root):
    """论文里是否真有「模型特点与关键处理」小节与足够的「关键处理X：」标签。

    只看 sidecar 的 note 会被“sidecar 说有、论文里没有”骗过；必须回正文核。
    返回 (找到小节标题, 标签数)；标签用固定标记 \textbf{关键处理X：}。
    """
    if root is None:
        return False, 0
    root = Path(root)
    texts = []
    for base in (root / "paper", root / "paper_appendix"):
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.tex")):
            try:
                texts.append(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError):
                continue
    body = "\n".join(texts)
    english = _paper_is_english(root)
    title = PAPER_KEY_PROCESSING_TITLE_EN if english else PAPER_KEY_PROCESSING_TITLE
    mark_re = PAPER_KEY_PROCESSING_MARK_RE_EN if english else PAPER_KEY_PROCESSING_MARK_RE
    return title in body, len(mark_re.findall(body))


def _check_write(issues, adopted, all_items=(), slot="2.5", *,
                 root=None, paper_doc=None):
    all_items = all_items if isinstance(all_items, list) else []
    english = bool(root) and _paper_is_english(root)
    slot_arg = None if english else slot
    slot_label = ("Model Features and Key Treatments" if english else
                  ("2.5" if slot == "2.5" else f"{slot}（台账槽位 2.5）"))
    kp_items = [item for item in all_items
                if isinstance(item, dict) and "key_processing" in item]

    # key_processing 只在“合并后一条 adopted 都没有”时才是合法收口；
    #   有 adopted 时它是把 downgraded 项混进创新点小节的后门。
    if adopted and kp_items:
        issues.append(
            "只有在合并后没有任何 adopted 时才允许 key_processing："
            f"当前有 {len(adopted)} 条 adopted，downgraded 项不能和 adopted 创新"
            "一起混进创新点小节；请删除 key_processing，或按现规则把降级项写进局限/负结果"
        )

    for item in all_items:
        if not isinstance(item, dict) or item.get("status") == "adopted":
            continue
        if "key_processing" in item:
            continue
        paper = item.get("paper")
        paper = paper if isinstance(paper, dict) else {}
        if _in_innovation_section(paper.get("section"), slot_arg):
            issues.append(
                f"{item.get('id', '?')} 的状态是 {item.get('status')!r}，却用 paper 登记在 "
                f"{slot_label}：rejected/downgraded 的项不能算作 adopted 创新；"
                "若要在正文里作为「关键处理」如实写，请改用 key_processing"
                "（section/claim_id），否则只能进局限/负结果"
            )

    for item in adopted:
        tag = f"{item.get('id', '?')}.paper"
        paper = item.get("paper")
        if not isinstance(paper, dict):
            issues.append(
                f"{tag} 缺失：⑨ 必须在 {PAPER_REL} 登记它写进哪一节、哪个 claim")
            continue
        if not _text(paper.get("section")):
            issues.append(f"{tag}.section 必须非空（如 {slot_label}）")
        if not _text(paper.get("claim_id")):
            issues.append(f"{tag}.claim_id 必须非空（正文里可核对的 claim 标识）")
        if (item.get("kind") or "innovation") == "contribution":
            audit = item.get("audit")
            audit = audit if isinstance(audit, dict) else {}
            if audit.get("verdict") != "PASS":
                issues.append(
                    f"{tag} 的 ⑤ 复核不是 PASS（{audit.get('verdict')!r}）："
                    "contribution 也不能绕过 ⑤；先回 ②/④ 修")
            if not _in_innovation_section(paper.get("section"), slot_arg):
                issues.append(
                    f"{tag}.section 必须写到 {slot_label}（「模型特点与关键处理」），"
                    "不要塞进负结果/局限")
            continue
        measurement = item.get("measurement")
        measurement = measurement if isinstance(measurement, dict) else {}
        primary = measurement.get("primary")
        primary = primary if isinstance(primary, dict) else {}
        audit = item.get("audit")
        audit = audit if isinstance(audit, dict) else {}
        if audit.get("verdict") != "PASS":
            issues.append(
                f"{tag} 的 ⑤ 复核不是 PASS（{audit.get('verdict')!r}）："
                f"adopted 项不能进入论文 {slot_label}；先回 ④/② 修，或降级为 downgraded"
            )
        if (primary.get("guard_passed") is False
                and _in_innovation_section(paper.get("section"), slot_arg)):
            issues.append(
                f"{tag} 的主答案偏离超 guard：即使有独立证据，也不能写进 {slot_label}；"
                "只能作为条件性对照/局限，或先降级为 downgraded/关键处理"
            )
        rob_any = item.get("robustness")
        rob_any = rob_any if isinstance(rob_any, dict) else {}
        if (_in_innovation_section(paper.get("section"), slot_arg)
                and rob_any.get("survives") is not True):
            issues.append(
                f"{tag} 写进 {slot_label} 但 robustness.survives 不是 true："
                f"{slot_label} 的每一项都必须有通过的稳健性检验；不稳的只能进关键处理/局限"
            )
        if item.get("core") is True:
            if not _in_innovation_section(paper.get("section"), slot_arg):
                issues.append(
                    f"{tag}.section 必须是 {slot_label}（核心创新写在“本文主要创新点”）")
            rob = item.get("robustness")
            rob = rob if isinstance(rob, dict) else {}
            if rob.get("survives") is False:
                issues.append(
                    f"{tag} 是 core 但 robustness.survives=false："
                    f"不能继续放在 {slot_label}，降级为 supporting/关键处理"
                )
    if adopted:
        return

    # 合并后 adopted 为空：允许“诚实的无采纳论文”，但要有论文侧证据

    covered = set()
    for item in kp_items:
        iid = str(item.get("id") or "?")
        if item.get("status") != "downgraded":
            issues.append(
                f"{iid}.key_processing 只对 status=downgraded 的项有效；"
                "adopted/rejected 项不要用 key_processing")
            continue
        reason = str(item.get("downgrade_reason") or "").strip()
        if len(reason) < 12:
            issues.append(
                f"{iid}.downgrade_reason 必须写清降级原因（至少 12 字），不能写 'x'")
        if not _downstream_failed(item):
            issues.append(
                f"{iid}.key_processing 缺少 ④/⑥ 的失败证据"
                "（measurement.passed=false 或 robustness.survives=false）："
                "设计期自述降级不能算关键处理")
            continue
        kp = item.get("key_processing")
        if not isinstance(kp, dict):
            issues.append(f"{iid}.key_processing 必须是对象")
            continue
        if not _in_innovation_section(kp.get("section"), slot_arg):
            issues.append(
                f"{iid}.key_processing.section 必须写 {slot_label}（模型特点与关键处理）")
            continue
        if not _text(kp.get("claim_id")):
            issues.append(f"{iid}.key_processing.claim_id 必须非空")
            continue
        covered.add(iid)

    note = ""
    if isinstance(paper_doc, dict):
        note = str(paper_doc.get("note") or paper_doc.get("unregistered_because") or "")
    downgraded_ids = _downgraded_contribution_ids(all_items)
    note_ok = _paper_note_ok(note, slot_arg, downgraded_ids)

    missing = [iid for iid in sorted(downgraded_ids)
               if iid not in covered and not _mentions_id(note, iid)]
    if missing:
        issues.append(
            "INNOVATION_PAPER.json 没有覆盖这些降级 contribution："
            + "、".join(missing)
            + "；每一条要么写 key_processing（section/claim_id），要么在 note 里点名")
    if not covered and not note_ok:
        issues.append(
            "INNOVATION_PAPER.json 无法证明论文 "
            f"{slot_label} 非空：既没有 key_processing，也没有满足条件的 note/"
            "unregistered_because（≥60 字、点名小节与至少两处关键处理、带证据 token）"
        )

    required = max(2, len(covered) or 2)
    found_section, n_marks = _paper_key_processing(root)
    if not found_section:
        issues.append(
            "INNOVATION_PAPER.json 声称论文有关键处理，但论文里找不到"
            f"「{PAPER_KEY_PROCESSING_TITLE}」小节；不能在 sidecar 里补一段话代替正文")
    elif n_marks < required:
        issues.append(
            f"论文 {slot_label} 只有 {n_marks} 个「关键处理X：」标记，"
            f"至少要有 {required} 个；空小节/只有标题不算"
        )


def validate(root, stage="design"):
    """返回问题列表；空列表 = 通过。

    四份文件各归一个阶段：
      design      `INNOVATION_LEDGER.json`（②）
      measurement `INNOVATION_MEASUREMENT.json`（④）
      robustness  `INNOVATION_ROBUSTNESS.json`（⑥）
      paper       `INNOVATION_PAPER.json`（⑨）
    ⑤ 的 `INNOVATION_AUDIT.json` 仍是外部复核文件。本函数按 stage 只合并**已发生**
    的那些 sidecar，再在同一份内存视图上校验；盘上的设计台账始终不被下游改写。
    """
    root = Path(root).resolve()
    data, issues = _load(root)
    if data is None:
        return issues
    _check_design_ownership(data, issues)
    if stage in ("code", "audit", "robustness", "write", "all"):
        _merge_sidecar(root, MEASUREMENT_REL, data, issues)
    if stage in ("robustness", "write", "all"):
        _merge_sidecar(root, ROBUSTNESS_REL, data, issues)
    paper_doc = None
    if stage in ("write", "all"):
        paper_doc = _merge_sidecar(root, PAPER_REL, data, issues)
    adopted, core = _check_design(data, root, issues, stage=stage)
    if stage in ("code", "audit", "robustness", "write", "all"):
        _check_measurement(root, issues, adopted)
    if stage in ("audit", "robustness", "write", "all"):
        if adopted and not (root / AUDIT_REL).is_file():
            issues.append(
                f"缺 `{AUDIT_REL}`：⑤ 的独立复核必须写在外部文件，"
                "不能把 audit 块塞进台账自证"
            )
        _merge_external_audit(root, data, issues)
        _check_audit(issues, adopted,
                     require_pass=stage in ("robustness", "write", "all"))
    if stage in ("robustness", "write", "all"):
        _check_robustness(issues, adopted, core)
    if stage in ("write", "all"):
        _check_write(issues, adopted, data.get("items", []),
                     slot=_innovation_slot(root), root=root,
                     paper_doc=paper_doc)
    return issues


def report(root, stage="design"):
    """Return validation findings without certifying legacy guards as unit-safe."""
    root = Path(root).resolve()
    issues = validate(root, stage)
    status = "FAIL" if issues else "PASS"
    coverage = [row("innovation", "innovation", status, "ledger_findings" if issues else "declared_ledger_scope")]
    data, load_issues = _load(root)
    if data is not None:
        if stage != "design":
            _merge_sidecar(root, MEASUREMENT_REL, data, load_issues)
        for item in data.get("items", []) if isinstance(data.get("items"), list) else []:
            if not isinstance(item, dict) or item.get("kind", "innovation") != "innovation" or item.get("status") != "adopted":
                continue
            guard = item.get("primary_guard")
            guard = guard if isinstance(guard, dict) else {}
            problems = []
            policy = _guard_config(guard, "primary_guard", problems)
            if policy is None:
                state, reason = "UNVERIFIED", "guard_schema_invalid"
            elif policy["version"] == 1:
                state, reason = "NOT_APPLICABLE", "legacy_scope; original comparison checked, no v2 unit certification"
            elif stage == "design":
                state, reason = "NOT_APPLICABLE", "measurement_stage_scope"
            elif issues:
                state, reason = "UNVERIFIED", "ledger_not_validated"
            else:
                state, reason = "PASS", "v2_declared_scale_and_unit_recomputed"
            coverage.append(row("innovation", f"{item.get('id', 'entry')}.unit_guard", state, reason))
    return {"root": str(root), "stage": stage, "status": status,
            "issues": issues, "coverage": coverage}


def main() -> int:
    ap = argparse.ArgumentParser(description="创新台账自检（基线→失败模式→增量→审计）")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--stage", choices=STAGES, default="design",
                    help="design=②；code=④；audit=⑤；robustness=⑥；write=⑨；all=全链")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出，便于程序消费")
    args = ap.parse_args()
    root = args.root.resolve()
    result = report(root, args.stage)
    issues = result["issues"]
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif issues:
        print(f"创新台账自检不过（stage={args.stage}，{len(issues)} 条）：\n")
        for i, problem in enumerate(issues, 1):
            print(f"  {i}. {problem}")
        print("\n修法：按 `skills/2Modeling-design/references/innovation-ledger.md` 补齐；"
              "不要靠改措辞绕过——innovation 必须有基线、失败模式、可证伪 test、实测 delta；"
              "contribution 必须有朴素基线卡、一致性/差值证据；"
              "测失败就写 downgraded + downgrade_reason。")
    else:
        print(f"创新台账自检通过（stage={args.stage}）：{root}")
    # 只有“台账本身缺失/不可读”才是 rc=2；INNOVATION_AUDIT.json 解析失败是普通问题（rc=1）。
    missing = any(p.startswith("缺创新台账") or "创新台账不可读" in p for p in issues)
    return 0 if not issues else (2 if missing else 1)


if __name__ == "__main__":
    raise SystemExit(main())
