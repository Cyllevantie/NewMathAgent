# -*- coding: utf-8 -*-
"""实现保真契约：④ 从建模报告提取的公式-规则 → 代码 → ⑤ 独立复核 → ⑩ 论文引用。

拆分职责：

- **④ 编码计算**：从 `ANALYSIS_MODELING_REPORT.md` 提取中心公式/选择规则，写
  `reports/IMPLEMENTATION_CONTRACT.json`；实现后写
  `reports/IMPLEMENTATION_EVIDENCE.json`（代码锚点 + 自检探针 + 实测值）。
- **⑤ 结果可信度审计**：独立读契约与代码，**不信任 ④ 的自检**，自己重写探针并写
  `reports/IMPLEMENTATION_AUDIT.json`。代码实现与公式/规则不一致 → 回 ④；公式本身
  与题面/设计不一致 → 回 ②。
- **⑩ 数学论证门禁**：不再做代码实现审计；只核对**论文公式/措辞**是否与 ⑤ 已认证的
  设计/代码一致，并审论文自己的推导/前提/结论范围。

为什么要有这份契约：⑤ 在 ⑨ 之前，看不到最终论文；如果只读散文，无法机械确认
“代码实现的到底是不是报告里的那条公式”。契约把中心公式/规则变成可逐条核对的对象，
每一条都必须有模型报告原文锚点、可执行的检查类型、容差、代码锚点与独立探针。

本模块只做**结构与覆盖**校验，不判断数学本身是否正确——数学判定必须由 ④ 的探针和
⑤ 的独立复推给出。结构校验能挡住最常见的静默失败：漏一条公式、代码锚点指到不存在的
函数、⑤ 没覆盖某条、代码在 ⑤ 之后被改动、⑩ 的论文报告根本没提某条认证项。
"""
from __future__ import annotations

import json
import math
import re
import time
from collections import Counter
from pathlib import Path

try:  # 支持包导入和同目录 checker 启动
    import audit_probe_execution as probe_execution
    from workflow_quality import atomic_json, fingerprint, read_markdown_verdict
except ImportError:  # pragma: no cover
    from lib.web import audit_probe_execution as probe_execution
    from lib.web.workflow_quality import atomic_json, fingerprint, read_markdown_verdict

CONTRACT_REL = "reports/IMPLEMENTATION_CONTRACT.json"
EVIDENCE_REL = "reports/IMPLEMENTATION_EVIDENCE.json"
AUDIT_REL = "reports/IMPLEMENTATION_AUDIT.json"
MATH_REL = "reports/MATH_PROOF_REPORT.md"
_MATH_TABLE = "MATH_PROOF_REPORT.md 的「实现契约对照」表"
_MATH_ROW_DECISIONS = {"OK", "NEED_REPAIR", "NEED_PROOF", "NEED_DOWNGRADE", "UNVERIFIED"}
# 开关：文件存在 = ④ 必交契约/证据、⑤ 必交独立复核。与 content_quality/innovation/
#   result_contract 同一约定；旧工作区没有这个开关时，阶段产物门禁不因缺新文件而失败。
ENABLED_REL = "config/implementation_contract.json"


def enabled(root) -> bool:
    return (Path(root) / ENABLED_REL).is_file()

# `mathproof` 只验 ⑤ 的认证（⑩ 开工前先跑）；`mathproof-final` 另验 ⑩ 自己的
# 「实现契约对照」表（⑩ 收尾/门禁地板用）。把两者混成一个 stage 会让 ⑩ 在还没
# 写报告时被自己的表判失败，误以为 ⑤ 认证没过。
STAGES = ("code", "audit", "mathproof", "mathproof-final", "all")
CHECK_KINDS = {
    "identity",       # 矩阵/向量恒等式：A Sigma A^T = Sigma_t
    "selection_min",  # 选择规则：Top-k = 指标最小的 k 个（并列规则另写）
    "space",          # 插值/变换所在空间：λ 在浓度空间还是 latent 空间
    "scope",          # 阈值/拟合/统计口径的作用域：全量还是折内
    "equation",       # 标量/向量等式两边可独立重算
    "inequality",     # 上界/下界/单调性/可行性不等式
    "threshold_backsub",   # 推荐门槛/参数回代原约束不等式自洽检验
    "ranking_consistency", # 实体评分与报告排序方向一致性检验
    "custom",         # 其余可执行探针；必须在 statement/invariant 写清判据
}
# 这些检查类型没有数值容差就没有可复核的判据（identity/selection_min 的浮点比较、
# equation/inequality/threshold_backsub 的残差）。space/scope 可以是结构断言，容差可选。
TOLERANCE_REQUIRED = {"identity", "selection_min", "equation", "inequality", "threshold_backsub"}
VERDICTS = {"PASS", "FAIL", "UNVERIFIED"}
TARGETS = {"none", "code", "analysis"}
_ID_RX = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{1,63}$")
_PATH_TOKENS = ("code/", "results/", "reports/", "_tmp/", "figures/")


def _text(value, min_len=1):
    if not isinstance(value, str):
        return False
    v = value.strip()
    return len(v) >= min_len and v.lower() not in {"none", "null", "nan"}


def _num(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _read(path: Path) -> str:
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "gbk", "cp936"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).replace("　", " ")).strip()


def _load(root: Path, rel: str):
    path = root / rel
    if not path.is_file():
        return None, [f"缺 `{rel}`：{rel} 是本轮新增的必交产物（见 ④/⑤/⑩ 的 SKILL）"]
    try:
        data = json.loads(_read(path))
    except Exception as exc:  # noqa: BLE001 - 错误要直接给 agent 看
        return None, [f"`{rel}` 不可读：{exc}"]
    if not isinstance(data, dict):
        return None, [f"`{rel}` 根节点必须是对象，实际是 {type(data).__name__}"]
    return data, []


def _anchor_problem(root: Path, anchor, label: str):
    if not isinstance(anchor, dict):
        return f"{label} 的 model_anchor 必须是对象 {{file, quote}}"
    name, quote = anchor.get("file"), anchor.get("quote")
    if not _text(name) or not _text(quote):
        return f"{label} 的 model_anchor 缺 file 或 quote"
    path = (root / name).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return f"{label} 的 model_anchor.file 跑出了工作区：{name}"
    if not path.is_file():
        return f"{label} 的 model_anchor.file 不存在：{name}"
    if path.suffix.lower() not in {".md", ".txt", ".tex", ".py", ".json", ".csv"}:
        return f"{label} 的 model_anchor.file 不是文本文件：{name}"
    if _norm(quote) not in _norm(_read(path)):
        return (f"{label} 的 model_anchor.quote 在 `{name}` 中找不到原文："
                f"{quote[:60]!r}（模型报告被改写后必须同步更新契约锚点）")
    return None


def _resolve_scalar(root: Path, spec, label: str) -> float:
    if _num(spec):
        return float(spec)
    if isinstance(spec, dict):
        from lib.visualization.provenance import read_reference
        val, _unit = read_reference(root, spec)
        if _num(val):
            return float(val)
        raise ValueError(f"{label} 引用返回非有限标量：{val!r}")
    raise ValueError(f"{label} 必须是有限数值或 {{artifact,pointer}}/{{bundle,field}} 引用")


def _check_backsub_spec(root: Path, entry: dict, eid: str, issues: list) -> None:
    spec = entry.get("backsub_spec")
    if spec is None:
        return
    if entry.get("check_kind") not in {"threshold_backsub", "inequality"}:
        issues.append(f"{eid}.backsub_spec 仅支持 check_kind=threshold_backsub 或 inequality")
        return
    if not isinstance(spec, dict):
        issues.append(f"{eid}.backsub_spec 必须是对象")
        return
    raw_params = spec.get("params")
    constraints = spec.get("constraints")
    if not isinstance(raw_params, dict) or not raw_params:
        issues.append(f"{eid}.backsub_spec.params 必须是非空对象")
        return
    if not isinstance(constraints, list) or not constraints:
        issues.append(f"{eid}.backsub_spec.constraints 必须是非空数组")
        return
    env = {}
    for pname, pspec in raw_params.items():
        if not isinstance(pname, str) or not pname.isidentifier():
            issues.append(f"{eid}.backsub_spec.params 键名无效：{pname!r}")
            return
        try:
            env[pname] = _resolve_scalar(root, pspec, f"{eid}.backsub_spec.params.{pname}")
        except (OSError, ValueError, KeyError, TypeError, LookupError) as exc:
            issues.append(f"{eid}.backsub_spec.params.{pname} 解析失败：{exc}")
            return
    from lib.problem_contract.expr import evaluate
    tol = float(entry.get("tolerance") or 0.0)
    for pos, row in enumerate(constraints, 1):
        if not isinstance(row, dict):
            issues.append(f"{eid}.backsub_spec.constraints[{pos}] 必须是对象")
            continue
        cid = str(row.get("id") or f"C{pos}")
        expr = row.get("expression")
        rel = row.get("relation")
        rhs = row.get("rhs", 0.0)
        if not _text(expr) or rel not in {">=", "<=", ">", "<", "=="} or not _num(rhs):
            issues.append(f"{eid}.backsub_spec.constraints[{cid}] 缺有效 expression/relation/rhs")
            continue
        rhs = float(rhs)
        try:
            val = float(evaluate(expr, env))
        except Exception as exc:  # noqa: BLE001
            issues.append(f"{eid}.backsub_spec.constraints[{cid}] 表达式求值失败：{exc}")
            continue
        if not math.isfinite(val):
            issues.append(f"{eid}.backsub_spec.constraints[{cid}] 求得非有限值：{val!r}")
            continue
        ok = (
            val - rhs >= -tol if rel == ">="
            else (val > rhs - tol if tol > 0 else val > rhs) if rel == ">"
            else rhs - val >= -tol if rel == "<="
            else (rhs > val - tol if tol > 0 else rhs > val) if rel == "<"
            else abs(val - rhs) <= tol
        )
        if not ok:
            issues.append(
                f"[FINDING] {eid}: 推荐门槛回代约束 {cid} 失败"
                f"（{expr} = {val:.6g}, 要求 {rel} {rhs:.6g}, 容差 {tol:g}；参数={env}）"
            )


def _check_ranking_spec(root: Path, entry: dict, eid: str, issues: list) -> None:
    spec = entry.get("ranking_spec")
    if spec is None:
        return
    if entry.get("check_kind") not in {"ranking_consistency", "selection_min"}:
        issues.append(f"{eid}.ranking_spec 仅支持 check_kind=ranking_consistency 或 selection_min")
        return
    if not isinstance(spec, dict):
        issues.append(f"{eid}.ranking_spec 必须是对象")
        return
    direction = spec.get("direction")
    if direction not in {"desc", "asc"}:
        issues.append(f"{eid}.ranking_spec.direction 必须是 'desc' 或 'asc'")
        return
    order = spec.get("reported_order")
    if (not isinstance(order, list) or not order
            or any(not isinstance(item, str) or not item.strip() for item in order)):
        issues.append(f"{eid}.ranking_spec.reported_order 必须是非空实体名数组")
        return
    if len(set(order)) != len(order):
        issues.append(f"{eid}.ranking_spec.reported_order 含重复实体")
        return
    raw_scores = spec.get("scores")
    if isinstance(raw_scores, dict) and "artifact" in raw_scores and "pointer" in raw_scores:
        try:
            from lib.visualization.provenance import read_reference
            raw_scores, _unit = read_reference(root, raw_scores)
        except (OSError, ValueError, KeyError, TypeError, LookupError) as exc:
            issues.append(f"{eid}.ranking_spec.scores 读取失败：{exc}")
            return
    if not isinstance(raw_scores, dict) or not raw_scores:
        issues.append(f"{eid}.ranking_spec.scores 必须是非空 {{实体: 数值}} 对象")
        return
    scores = {}
    for ent in order:
        if ent not in raw_scores:
            issues.append(f"{eid}.ranking_spec.scores 缺实体 {ent!r}")
            return
        if not _num(raw_scores[ent]):
            issues.append(f"{eid}.ranking_spec.scores[{ent!r}] 必须是有限数值")
            return
        scores[ent] = float(raw_scores[ent])
    tol = float(entry.get("tolerance") or 0.0)
    for u, v in zip(order, order[1:]):
        ok = (scores[u] + tol >= scores[v]) if direction == "desc" else (scores[u] - tol <= scores[v])
        if not ok:
            issues.append(
                f"[FINDING] {eid}: 排序一致性失败（direction={direction}）："
                f"{u}({scores[u]:.6g}) 排在 {v}({scores[v]:.6g}) 之前"
            )


def _check_contract(root: Path, contract: dict, issues: list) -> dict:
    if contract.get("schema_version") != 1:
        issues.append("IMPLEMENTATION_CONTRACT.json 的 schema_version 必须为 1")
    entries = contract.get("entries")
    if not isinstance(entries, list) or not entries:
        issues.append("IMPLEMENTATION_CONTRACT.json 的 entries 必须是非空列表："
                      "每问至少把**会进论文的中心公式/选择规则**登记一条；"
                      "只做数值统计、没有公式的题也要登记选择/汇总规则")
        return {}
    index = {}
    for pos, entry in enumerate(entries, 1):
        tag = f"entries[{pos}]"
        if not isinstance(entry, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        eid = entry.get("id")
        if not isinstance(eid, str) or not _ID_RX.match(eid):
            issues.append(f"{tag}.id 非法（须字母开头，2–64 位字母/数字/._-）：{eid!r}")
            continue
        tag = f"{eid}"
        if eid in index:
            issues.append(f"{tag}: id 重复")
            continue
        index[eid] = entry
        if "strength" in entry and entry["strength"] not in probe_execution.STRENGTHS:
            issues.append(f"{tag}.strength 须为 primary、strong 或 supporting")
        for field in ("problem", "label", "statement", "invariant"):
            if not _text(entry.get(field), 2):
                issues.append(f"{tag}.{field} 必须是非空字符串")
        kind = entry.get("check_kind")
        if kind not in CHECK_KINDS:
            issues.append(f"{tag}.check_kind 非法：{kind!r}（合法值 {sorted(CHECK_KINDS)}）")
        tol = entry.get("tolerance")
        if kind in TOLERANCE_REQUIRED:
            if not _num(tol) or float(tol) <= 0:
                issues.append(f"{tag}: check_kind={kind} 必须给正数 tolerance")
        elif tol is not None and (not _num(tol) or float(tol) < 0):
            issues.append(f"{tag}.tolerance 必须是非负数")
        err = _anchor_problem(root, entry.get("model_anchor"), tag)
        if err:
            issues.append(err)
        _check_backsub_spec(root, entry, tag, issues)
        _check_ranking_spec(root, entry, tag, issues)
    return index


def code_fingerprint(root: Path) -> str:
    """与驱动 `_code_fp()` 同一口径：`code/` 源码，排除 `code/outputs/`。"""
    try:
        return fingerprint(Path(root), ["code"], exclude=("code/outputs",))[:12]
    except Exception:  # noqa: BLE001 - 指纹算不出时交给调用方报“无法认证”
        return ""


def _code_anchor_problem(root: Path, anchor, label: str) -> str:
    if not isinstance(anchor, dict):
        return f"{label} 的 code_anchor 必须是对象 {{file, symbol}}"
    name, symbol = anchor.get("file"), anchor.get("symbol")
    if not _text(name) or not _text(symbol):
        return f"{label} 的 code_anchor 缺 file 或 symbol"
    path = (root / name).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return f"{label} 的 code_anchor.file 跑出了工作区：{name}"
    if not path.is_file():
        return f"{label} 的 code_anchor.file 不存在：{name}"
    if path.suffix.lower() != ".py":
        return f"{label} 的 code_anchor.file 必须是 .py：{name}"
    text = _read(path)
    leaf = symbol.rsplit(".", 1)[-1]
    pattern = (r"(?m)^\s*(?:async\s+)?(?:def|class)\s+" + re.escape(leaf) + r"\b"
               r"|^\s*" + re.escape(leaf) + r"\s*=")
    if not re.search(pattern, text):
        return (f"{label} 的 code_anchor.symbol 在 `{name}` 里找不到定义：{symbol!r}"
                "（代码改名/搬文件后必须同步契约证据）")
    return None


def _probe_problem(root: Path, rel, label: str) -> str:
    if not _text(rel):
        return f"{label} 缺探针路径"
    path = (root / rel).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return f"{label} 的探针路径跑出了工作区：{rel}"
    if not path.is_file():
        return f"{label} 的探针不存在：{rel}"
    if path.suffix.lower() != ".py":
        return f"{label} 的探针必须是 .py：{rel}"
    return None


def _evidence_ok(value) -> bool:
    if not _text(value, 8):
        return False
    low = value.lower()
    return any(tok in low for tok in _PATH_TOKENS) or bool(re.search(r"\d", value))


def _check_evidence(root: Path, index: dict, evidence: dict, issues: list) -> None:
    if evidence.get("schema_version") != 1:
        issues.append("IMPLEMENTATION_EVIDENCE.json 的 schema_version 必须为 1")
    if evidence.get("stage") not in (None, "code"):
        issues.append("IMPLEMENTATION_EVIDENCE.json 的 stage 必须是 'code'")
    noted_fp = evidence.get("code_fingerprint")
    current_fp = code_fingerprint(root)
    if not _text(noted_fp):
        issues.append("IMPLEMENTATION_EVIDENCE.json 缺 code_fingerprint："
                      "写证据时把驱动注入的 code/ 指纹抄进去")
    elif current_fp and noted_fp != current_fp:
        issues.append(f"IMPLEMENTATION_EVIDENCE.json 的 code_fingerprint={noted_fp!r} "
                      f"与当前 code/ 指纹 {current_fp!r} 不一致：代码在证据之后改过，"
                      "必须重跑探针并重写证据")
    rows = evidence.get("entries")
    if not isinstance(rows, dict):
        issues.append("IMPLEMENTATION_EVIDENCE.json 的 entries 必须是 {id: 证据} 对象")
        return
    missing = sorted(set(index) - set(rows))
    extra = sorted(set(rows) - set(index))
    if missing:
        issues.append(f"IMPLEMENTATION_EVIDENCE.json 漏了这些契约项：{missing}")
    if extra:
        issues.append(f"IMPLEMENTATION_EVIDENCE.json 有契约里不存在的项：{extra}")
    for eid in sorted(set(index) & set(rows)):
        row = rows[eid]
        tag = f"{eid}（IMPLEMENTATION_EVIDENCE）"
        if not isinstance(row, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        err = _code_anchor_problem(root, row.get("code_anchor"), tag)
        if err:
            issues.append(err)
        err = _probe_problem(root, row.get("probe"), tag)
        if err:
            issues.append(err)
        if not isinstance(row.get("passed"), bool):
            issues.append(f"{tag}.passed 必须是布尔值")
        if not _evidence_ok(row.get("evidence")):
            issues.append(f"{tag}.evidence 太短或没有可核对的数值/路径；"
                          "写清探针输出的实际残差/集合/端点值")
        tol = row.get("tolerance")
        want = index[eid].get("tolerance")
        if tol is not None and (not _num(tol) or float(tol) < 0):
            issues.append(f"{tag}.tolerance 必须是非负数")
        elif _num(tol) and _num(want) and float(tol) > float(want):
            issues.append(f"{tag}.tolerance={tol} 比契约要求 {want} 更松："
                          "自检不能放宽容差")
        if row.get("passed") is False:
            issues.append(f"[FINDING] {eid}: ④ 自检未通过："
                          f"{str(row.get('evidence') or '')[:160]}")


def _check_audit(root: Path, index: dict, audit: dict, issues: list, evidence=None) -> None:
    ev_rows = evidence.get("entries") if isinstance(evidence, dict) else {}
    ev_rows = ev_rows if isinstance(ev_rows, dict) else {}
    if audit.get("schema_version") != 1:
        issues.append("IMPLEMENTATION_AUDIT.json 的 schema_version 必须为 1")
    if audit.get("stage") not in (None, "audit"):
        issues.append("IMPLEMENTATION_AUDIT.json 的 stage 必须是 'audit'")
    noted_fp = audit.get("code_fingerprint")
    current_fp = code_fingerprint(root)
    if not _text(noted_fp):
        issues.append("IMPLEMENTATION_AUDIT.json 缺 code_fingerprint："
                      "⑤ 独立复核的是哪一版代码必须可追")
    elif current_fp and noted_fp != current_fp:
        issues.append(f"IMPLEMENTATION_AUDIT.json 的 code_fingerprint={noted_fp!r} "
                      f"与当前 code/ 指纹 {current_fp!r} 不一致：⑤ 审的不是当前代码")
    rows = audit.get("entries")
    if not isinstance(rows, dict):
        issues.append("IMPLEMENTATION_AUDIT.json 的 entries 必须是 {id: 复核} 对象")
        return
    missing = sorted(set(index) - set(rows))
    extra = sorted(set(rows) - set(index))
    if missing:
        issues.append(f"IMPLEMENTATION_AUDIT.json 漏了这些契约项：{missing} "
                      "（⑤ 必须逐条独立复核，不能只抽几条）")
    if extra:
        issues.append(f"IMPLEMENTATION_AUDIT.json 有契约里不存在的项：{extra}")
    for eid in sorted(set(index) & set(rows)):
        row = rows[eid]
        tag = f"{eid}（IMPLEMENTATION_AUDIT）"
        if not isinstance(row, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        verdict = row.get("verdict")
        if verdict not in VERDICTS:
            issues.append(f"{tag}.verdict 非法：{verdict!r}（合法值 {sorted(VERDICTS)}）")
        err = _probe_problem(root, row.get("independent_probe"), tag)
        if err:
            issues.append(err)
        ev = ev_rows.get(eid) if isinstance(ev_rows.get(eid), dict) else {}
        if (ev.get("probe") and row.get("independent_probe")
                and str(ev.get("probe")) == str(row.get("independent_probe"))):
            issues.append(f"{tag}: independent_probe 与 ④ 的 probe 是同一个文件"
                          "（⑤ 必须自己重写探针，不能复用 ④ 的自检脚本）")
        if not _evidence_ok(row.get("evidence")):
            issues.append(f"{tag}.evidence 太短或没有可核对的数值/路径；"
                          "写清独立探针输出的实际残差/集合/端点值")
        target = row.get("target")
        if target not in TARGETS:
            issues.append(f"{tag}.target 非法：{target!r}（合法值 {sorted(TARGETS)}）")
        elif verdict == "PASS" and target != "none":
            issues.append(f"{tag}: PASS 项的 target 必须是 'none'")
        elif verdict in {"FAIL", "UNVERIFIED"} and target not in {"code", "analysis"}:
            issues.append(f"{tag}: {verdict} 项必须指明 target=code（实现错/证据缺）"
                          "或 analysis（设计错/设计缺）——不能写 none")
        if verdict == "UNVERIFIED":
            issues.append(f"[FINDING] {eid}: ⑤ 未能完成独立复核："
                          f"{str(row.get('evidence') or '')[:160]}")
        elif verdict == "FAIL":
            issues.append(f"[FINDING] {eid}: ⑤ 判定实现/设计与契约不符（target={target}）："
                          f"{str(row.get('evidence') or '')[:160]}")
    gaps = audit.get("gaps")
    if gaps is not None:
        if not isinstance(gaps, list):
            issues.append("IMPLEMENTATION_AUDIT.json 的 gaps 必须是列表")
        else:
            for pos, gap in enumerate(gaps, 1):
                tag = f"gaps[{pos}]"
                if not isinstance(gap, dict):
                    issues.append(f"{tag} 必须是对象")
                    continue
                if not _text(gap.get("id"), 2):
                    issues.append(f"{tag}.id 必须是非空字符串")
                elif gap.get("id") in index:
                    issues.append(f"{tag}.id 与已登记契约项重复：{gap.get('id')!r}"
                                  "（漏项要用新 id；重复会掩盖覆盖关系）")
                if not _evidence_ok(gap.get("evidence")):
                    issues.append(f"{tag}.evidence 太短或没有可核对的数值/路径")
                if gap.get("target") not in {"code", "analysis"}:
                    issues.append(f"{tag}.target 必须是 code 或 analysis")
                issues.append(f"[FINDING] {gap.get('id') or tag}: ⑤ 发现 ④ 漏登记的中心公式/规则"
                              f"（target={gap.get('target')}）：{str(gap.get('evidence') or '')[:160]}")


def _mathproof_table(text):
    """Read the comparison table in its named section, outside fenced examples."""
    in_section, fence = False, None
    headings = []
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(("```", "~~~")):
            marker = line[:3]
            if fence is None or marker == fence:
                fence = None if fence else marker
            continue
        if fence:
            continue
        if re.match(r"^#{1,6}\s+", line):
            if in_section:
                break
            in_section = "实现契约对照" in line
            continue
        if not in_section:
            continue
        if line.startswith("|") and line.endswith("|"):
            cells = [cell.strip().strip("`*") for cell in re.split(r"(?<!\\)\|", line[1:-1])]
            if not headings:
                labels = [re.sub(r"\s+", "", cell).lower() for cell in cells]
                if ("契约id" in labels or "契约项" in labels) and "判定" in labels:
                    headings = labels
            elif not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                rows.append(cells)
        elif headings:
            break
    return headings, rows


def _check_mathproof(root: Path, index: dict, issues: list) -> None:
    path = root / MATH_REL
    if not path.is_file():
        issues.append(f"缺 `{MATH_REL}`：⑩ 必须先写论文数学论证报告")
        return
    headings, rows = _mathproof_table(_read(path))
    covered = Counter()
    needs_revision = []
    if headings:
        id_column = headings.index("契约id" if "契约id" in headings else "契约项")
        verdict_column = headings.index("判定")
        for position, cells in enumerate(rows, 1):
            if len(cells) != len(headings):
                issues.append(f"{_MATH_TABLE}第 {position} 行的列数不符。")
                continue
            eid, verdict = cells[id_column], cells[verdict_column].upper()
            covered[eid] += 1
            if verdict not in _MATH_ROW_DECISIONS:
                issues.append(f"{_MATH_TABLE} {eid!r} 缺有效判定（{', '.join(sorted(_MATH_ROW_DECISIONS))}）。")
            elif verdict != "OK":
                needs_revision.append(eid)
    missing = sorted(index.keys() - covered.keys())
    extra = sorted(covered.keys() - index.keys())
    repeated = sorted(eid for eid, count in covered.items() if count > 1)
    if missing or not headings:
        issues.append(f"{_MATH_TABLE}没有逐条登记：{missing}。在该节用「契约 id」和「判定」列逐项登记。")
    if extra:
        issues.append(f"{_MATH_TABLE}出现未登记的契约 id：{extra}。论文新增表述放到论文侧回查。")
    if repeated:
        issues.append(f"{_MATH_TABLE}出现重复的契约 id：{repeated}。每个 id 只写一次。")
    overall = read_markdown_verdict(path)
    if overall["reason"] in {"missing_verdict", "conflicting_verdict"}:
        issues.append(f"{_MATH_TABLE}无法和整题裁决核对，请补唯一且明确的最终判词。")
    elif overall["status"] == "PASS" and needs_revision:
        issues.append(f"{_MATH_TABLE}有未关闭项 {needs_revision}，整题裁决却写成通过。")


def _selected_audit_rows(contract, audit):
    if not contract or not audit:
        return []
    entries, rows = contract.get("entries"), audit.get("entries")
    if not isinstance(entries, list) or not isinstance(rows, dict):
        return []
    selected = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not probe_execution.selected(entry):
            continue
        eid = entry["id"]
        row = rows.get(eid)
        if isinstance(row, dict) and row.get("verdict") == "PASS":
            selected.append((eid, row))
    return selected


def _probe_execution_problems(root, contract, audit, *, require_execution):
    problems = []
    for eid, row in _selected_audit_rows(contract, audit):
        try:
            current = probe_execution.binding(root, row, CONTRACT_REL, AUDIT_REL)
            detail = probe_execution.receipt_issue(root, row.get("probe_execution"), eid, current) if require_execution else ""
        except (OSError, RuntimeError, ValueError) as exc:
            detail = str(exc)
        if detail:
            problems.append(f"{eid}（IMPLEMENTATION_AUDIT）.probe_execution：{detail}")
    return problems


def audit_probe_execution_issues(root):
    root = Path(root).resolve()
    contract, _ = _load(root, CONTRACT_REL)
    audit, _ = _load(root, AUDIT_REL)
    return _probe_execution_problems(root, contract, audit, require_execution=True)


def run_audit_probes(root):
    """Seal measured runs into the existing ⑤ artifact after the reviewer exits."""
    root = Path(root).resolve()
    path = root / AUDIT_REL
    if not path.is_file():
        return {}
    original = path.read_bytes()
    contract, _ = _load(root, CONTRACT_REL)
    audit, _ = _load(root, AUDIT_REL)
    selected = _selected_audit_rows(contract, audit)
    if not selected or structural_issues(root, "audit", require_probe_execution=False):
        return {}
    deadline = time.monotonic() + probe_execution.TOTAL_TIMEOUT_SECONDS
    statuses = {}
    for eid, row in selected:
        receipt = probe_execution.execute(root, eid, row, CONTRACT_REL, AUDIT_REL,
                                          deadline - time.monotonic())
        row["probe_execution"] = receipt
        statuses[eid] = receipt["status"]
    if path.read_bytes() != original:
        raise ValueError("独立探针执行期间审计产物被改动，无法写执行回执")
    atomic_json(path, audit)
    return statuses


def validate(root, stage="code", *, require_probe_execution=True):
    """返回问题列表；空列表 = 通过。

    以 `[FINDING]` 开头的是**实质发现**（④ 自检失败 / ⑤ 判定不符），不是格式错：
    ⑤ 要把它写进 `RESULT_AUDIT_REPORT` 与侧车并回 ④/②。其余是结构/覆盖问题。
    """
    root = Path(root).resolve()
    stage = str(stage or "code").lower()
    if stage not in STAGES:
        raise ValueError(f"stage 必须是 {STAGES} 之一，收到 {stage!r}")
    contract, issues = _load(root, CONTRACT_REL)
    if contract is None:
        return issues
    index = _check_contract(root, contract, issues)
    if stage in ("code", "audit", "mathproof", "mathproof-final", "all"):
        evidence, more = _load(root, EVIDENCE_REL)
        issues += more
        if evidence is not None:
            _check_evidence(root, index, evidence, issues)
    if stage in ("audit", "mathproof", "mathproof-final", "all"):
        audit, more = _load(root, AUDIT_REL)
        issues += more
        if audit is not None:
            _check_audit(root, index, audit, issues, evidence=evidence)
            issues += _probe_execution_problems(root, contract, audit, require_execution=require_probe_execution)
    if stage in ("mathproof-final", "all"):
        _check_mathproof(root, index, issues)
    return issues


def structural_issues(root, stage="code", *, require_probe_execution=True):
    """只要格式/覆盖问题；`[FINDING]` 留给门禁路由。"""
    return [p for p in validate(root, stage, require_probe_execution=require_probe_execution)
            if not p.startswith("[FINDING]")]


def findings(root):
    """⑤ 审计里的 FAIL/UNVERIFIED 条目（不依赖契约是否格式完美）。"""
    root = Path(root).resolve()
    audit, issues = _load(root, AUDIT_REL)
    if audit is None or not isinstance(audit.get("entries"), dict):
        return []
    out = []
    for eid, row in sorted(audit["entries"].items()):
        if not isinstance(row, dict):
            continue
        if row.get("verdict") in {"FAIL", "UNVERIFIED"}:
            out.append({"id": eid, "verdict": row.get("verdict"),
                        "target": row.get("target"),
                        "evidence": str(row.get("evidence") or "")})
    for pos, gap in enumerate(audit.get("gaps") or [], 1):
        if isinstance(gap, dict):
            out.append({"id": str(gap.get("id") or f"gap{pos}"), "verdict": "GAP",
                        "target": gap.get("target"),
                        "evidence": str(gap.get("evidence") or "")})
    return out


def evidence_findings(root):
    """④ 自检里 `passed=false` 的条目。

    ⑤ 不能因为自己的 audit 写了 PASS 就把 ④ 明确标失败的自检盖过去；代码在 ④ 之后
    若改过，指纹已经先拦；没改过却一个说 FAIL、一个说 PASS，只能说明至少一方没做对。
    """
    root = Path(root).resolve()
    evidence, issues = _load(root, EVIDENCE_REL)
    if evidence is None or not isinstance(evidence.get("entries"), dict):
        return []
    out = []
    for eid, row in sorted(evidence["entries"].items()):
        if isinstance(row, dict) and row.get("passed") is False:
            out.append({"id": eid, "verdict": "FAIL", "target": "code",
                        "evidence": str(row.get("evidence") or "")})
    return out


def audit_floor(root):
    """⑤ 门禁的机械地板：④ 证据必须齐、⑤ 审计必须齐且不得有未通过项。

    返回 decision dict 或 None。启用开关（`config/implementation_contract.json`）时，
    缺契约直接回 ④；没有开关且没有契约的老工作区跳过，不受影响。
    ⑤ 自己没写 `IMPLEMENTATION_AUDIT.json` 时返回 UNVERIFIED，让 ⑤ 重跑而不是回退 ④。
    """
    root = Path(root).resolve()
    if not (root / CONTRACT_REL).is_file():
        if not enabled(root):
            return None
        return {"status": "NEEDS_FIX", "reason": "implementation_contract_missing",
                "target": "code",
                "issues": [{"id": "implementation_contract", "severity": "hard",
                            "category": "implementation",
                            "evidence": "启用了实现保真契约，但缺 reports/IMPLEMENTATION_CONTRACT.json",
                            "fix": "回 ④ 从建模报告提取中心公式/选择规则并写契约；"
                                   "⑤ 不能在“没有契约”的情况下声称实现保真已审",
                            "recheck": "python lib/web/check_implementation_contract.py --stage code"}]}
    if not (root / EVIDENCE_REL).is_file():
        return {"status": "NEEDS_FIX", "reason": "implementation_evidence_missing",
                "target": "code",
                "issues": [{"id": "implementation_evidence", "severity": "hard",
                            "category": "implementation",
                            "evidence": "缺 reports/IMPLEMENTATION_EVIDENCE.json："
                                        "④ 没有交付实现契约的自检证据",
                            "fix": "回 ④ 按 IMPLEMENTATION_CONTRACT.json 逐条实现，"
                                   "写 code 探针并产出 IMPLEMENTATION_EVIDENCE.json；"
                                   "跑 check_implementation_contract.py --stage code",
                            "recheck": "python lib/web/check_implementation_contract.py --stage code"}]}
    if not (root / AUDIT_REL).is_file():
        return {"status": "UNVERIFIED", "reason": "implementation_audit_missing",
                "issues": [{"id": "implementation_audit", "severity": "hard",
                            "evidence": "缺 reports/IMPLEMENTATION_AUDIT.json："
                                        "⑤ 没有交付实现保真的独立复核",
                            "fix": "⑤ 必须按契约逐条独立复推并写 IMPLEMENTATION_AUDIT.json；"
                                   "不要用 ④ 的自检结果代替独立复核",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    audit, _audit_load_issues = _load(root, AUDIT_REL)
    if audit is None:
        # 文件在但读不出来：这是 ⑤ 自己的产物坏了，让 ⑤ 重写，不要回退 ④。
        return {"status": "UNVERIFIED", "reason": "implementation_audit_unreadable",
                "issues": [{"id": "implementation_audit", "severity": "hard",
                            "evidence": "; ".join(_audit_load_issues[:3]),
                            "fix": "⑤ 重写 reports/IMPLEMENTATION_AUDIT.json（合法 JSON、含 entries/gaps）",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    structural = structural_issues(root, "audit")
    execution_issues = [p for p in structural if "（IMPLEMENTATION_AUDIT）.probe_execution：" in p]
    problems = [p for p in structural if p not in execution_issues]
    audit_problems = [p for p in problems if "IMPLEMENTATION_AUDIT" in p]
    upstream_problems = [p for p in problems if p not in audit_problems]
    if audit_problems and not upstream_problems:
        # 契约/证据都没问题，只有 ⑤ 自己的审计文件结构不对 → 让 ⑤ 重写。
        return {"status": "UNVERIFIED", "reason": "implementation_audit_structure",
                "issues": [{"id": "implementation_audit", "severity": "hard",
                            "evidence": "; ".join(audit_problems[:8]),
                            "fix": "⑤ 修 IMPLEMENTATION_AUDIT.json：逐条覆盖契约、"
                                   "每条给独立探针/实际证据/target/code_fingerprint",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    if upstream_problems:
        return {"status": "NEEDS_FIX", "reason": "implementation_contract_structure",
                "target": "code",
                "issues": [{"id": "implementation_contract", "severity": "hard",
                            "category": "implementation",
                            "evidence": "; ".join(upstream_problems[:8]),
                            "fix": "按 IMPLEMENTATION_CONTRACT.json 的 schema 修契约/证据结构；"
                                   "④ 不能漏项，⑤ 不能只抽审",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    bad = evidence_findings(root) + findings(root)
    if bad:
        targets = {b.get("target") for b in bad}
        target = "analysis" if "analysis" in targets else "code"
        # 面板/HIL 要逐条看到**具体哪几条**：旧的 `[:6]` + 每行 120 字会把 7 条
        # 缺口截成 6 行半句，用户只能看到一个“去某个文件里没通过”的转述。
        # `details` 保留每条的 id/kind/target/原文；`evidence` 也不再截断。
        # 注意：GAP 与 FAIL 的返修动作不同 —— GAP 是“补登记”，不是“改实现”。
        details = []
        for b in bad:
            kind = str(b.get("verdict") or "")
            detail_fix = {
                "GAP": ("在 reports/IMPLEMENTATION_CONTRACT.json 补登记该条"
                        "（model_anchor 指向建模报告原文），并在 IMPLEMENTATION_EVIDENCE.json "
                        "补 code_anchor + 探针 + 实测值；⑤ 已独立验证实现正确 ⇒ 不改代码、不重算。"),
                "FAIL": "按该条的 FAIL 证据修实现并重跑探针；根因在公式/设计则回 ②。",
                "UNVERIFIED": "补独立探针/复算，不能用 ④ 自检代替；再交 ⑤ 复核。",
            }.get(kind, "按该条证据处理；根因在公式/设计则回 ②。")
            if b.get("id") == "Q2-PI-BOOT":
                detail_fix += (" 这条还含 ② 的报告口径（§5.6 写 B=1000、实现 B=100）："
                               "④ 只登记实际 B=100 并 HANDBACK ②，不要在 ④ 里改设计。")
            details.append({"id": b.get("id"), "kind": kind,
                            "target": b.get("target"), "evidence": b.get("evidence"),
                            "fix": detail_fix})
        return {"status": "NEEDS_FIX", "reason": "implementation_fidelity_failed",
                "target": target,
                "issues": [{"id": "implementation_fidelity", "severity": "hard",
                            "category": "implementation" if target == "code" else "task_interpretation",
                            "evidence": "; ".join(f"{b['id']}={b['verdict']}: {b['evidence']}"
                                                  for b in bad),
                            "fix": ("按 details 逐条处理：GAP 补契约+证据（实现已 PASS，不改代码、不重算），"
                                    "FAIL 修实现并重跑探针，UNVERIFIED 补独立复核；"
                                    "根因在建模报告公式/设计则回 ②，不要让 ⑨ 用论文措辞掩盖。"),
                            "details": details,
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    if execution_issues:
        return {"status": "UNVERIFIED", "reason": "implementation_audit_probe_unverified",
                "hold_for_user": True,
                "issues": [{"id": "implementation_audit_probe", "severity": "hard",
                            "evidence": "\n".join(execution_issues),
                            "fix": "在⑤补齐声明输入与独立短探针，再交驱动执行。",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit --probe-plan"}]}
    return None


def mathproof_floor(root):
    """⑩ 门禁的机械地板：⑤ 的认证必须存在且对应当前代码。

    ⑩ 不再重做代码实现审计；但也不能在“⑤ 从未认证/认证的是旧代码”时给论文背书。
    审计文件缺失时不在这里拦（可能是 ⑤ 被人工豁免）——⑩ 的 SKILL 会要求它显式处理。
    """
    root = Path(root).resolve()
    if not (root / CONTRACT_REL).is_file():
        if not enabled(root):
            return None
        return {"status": "NEEDS_FIX", "reason": "implementation_contract_missing",
                "target": "code",
                "issues": [{"id": "implementation_contract", "severity": "hard",
                            "category": "implementation",
                            "evidence": "启用了实现保真契约，但缺 reports/IMPLEMENTATION_CONTRACT.json",
                            "fix": "回 ④ 补实现契约/证据，再回 ⑤ 认证；⑩ 不能在无契约时给论文背书",
                            "recheck": "python lib/web/check_implementation_contract.py --stage mathproof-final"}]}
    if not (root / AUDIT_REL).is_file():
        return None
    audit, _ = _load(root, AUDIT_REL)
    if audit is None:
        return {"status": "NEEDS_FIX", "reason": "implementation_audit_unreadable",
                "target": "audit",
                "issues": [{"id": "implementation_audit", "severity": "hard",
                            "category": "implementation",
                            "evidence": "reports/IMPLEMENTATION_AUDIT.json 不可读",
                            "fix": "回 ⑤ 重写实现保真复核；⑩ 不能用一份读不出的认证给论文背书",
                            "recheck": "python lib/web/check_implementation_contract.py --stage audit"}]}
    noted_fp = audit.get("code_fingerprint")
    current_fp = code_fingerprint(root)
    if current_fp and noted_fp and noted_fp != current_fp:
        return {"status": "NEEDS_FIX", "reason": "implementation_audit_stale",
                "target": "audit",
                "issues": [{"id": "implementation_audit_stale", "severity": "hard",
                            "category": "implementation",
                            "evidence": f"⑤ 认证的 code_fingerprint={noted_fp!r}，"
                                        f"当前 code/ 指纹={current_fp!r}：代码在认证后改过",
                            "fix": "回 ⑤ 对当前 code/ 重新独立复核；若 ④ 的证据也过期，"
                                   "⑤ 的门禁会再回 ④ 补证据。不能用旧认证给新代码/新论文背书",
                            "recheck": "python lib/web/check_implementation_contract.py --stage mathproof-final"}]}
    bad = evidence_findings(root) + findings(root)
    if bad:
        targets = {b.get("target") for b in bad}
        target = "analysis" if "analysis" in targets else "code"
        return {"status": "NEEDS_FIX", "reason": "implementation_fidelity_failed",
                "target": target,
                "issues": [{"id": "implementation_fidelity", "severity": "hard",
                            "category": "implementation" if target == "code" else "task_interpretation",
                            "evidence": "; ".join(f"{b['id']}={b['verdict']}: {b['evidence'][:120]}"
                                                  for b in bad[:6]),
                            "fix": "⑤ 已有 FAIL 项：先回 ④/② 修实现或设计，再重跑 ⑤/⑩；"
                                   "⑩ 不得对未通过实现认证的公式做证明背书",
                            "recheck": "python lib/web/check_implementation_contract.py --stage mathproof-final"}]}
    problems = structural_issues(root, "mathproof-final")
    math_rows = [p for p in problems
                 if p.startswith(_MATH_TABLE) or p.startswith(f"缺 `{MATH_REL}`")]
    other = [p for p in problems if p not in math_rows]
    if other:
        # 认证/证据结构本身有问题：先回 ④/⑤，不要让 ⑩ 反复重写报告。
        target = "code" if any("EVIDENCE" in p for p in other) else "audit"
        return {"status": "NEEDS_FIX", "reason": "implementation_contract_structure",
                "target": target,
                "issues": [{"id": "implementation_contract", "severity": "hard",
                            "category": "implementation",
                            "evidence": "; ".join(other[:8]),
                            "fix": ("回 ④ 修实现契约/证据结构；" if target == "code"
                                    else "回 ⑤ 修实现审计结构（逐条覆盖、探针、指纹）；")
                                   + "再让 ⑩ 重判",
                            "recheck": "python lib/web/check_implementation_contract.py --stage mathproof-final"}]}
    if math_rows:
        # 认证结构没问题、但 ⑩ 自己的报告没逐条登记契约项：这是本阶段产物不完整，
        #   应让 ⑩ 重跑（UNVERIFIED），不要回退上游或直接判论文失败。
        return {"status": "UNVERIFIED", "reason": "mathproof_contract_rows_missing",
                "issues": [{"id": "mathproof_contract_rows", "severity": "hard",
                            "evidence": "; ".join(math_rows),
                            "fix": "在⑩报告的「实现契约对照」表登记每个契约 id 一次，"
                                    "填论文位置、论文表达、⑤认证和判定，再写相符的整题裁决。",
                            "recheck": "python lib/web/check_implementation_contract.py --stage mathproof-final"}]}
    return None
