"""Rule-table parameterized wording, terminology, abstract, and table-nesting checks for check_skeleton."""

from __future__ import annotations

import re
from pathlib import Path

from lib.validators.skeleton_tex import (
    PAPER_SECTIONS_REL,
    _balanced,
    _strip_comment,
    collect_paper_tex_files,
)

_NON_PROSE_FILES = frozenset({"A1_materials.tex", "materials_list.tex", "ai_statement.tex", "references.tex"})

QUOTE_RE = re.compile(r"[「」『』]")
_PAREN_CONTENT_RE = re.compile(r"（([^（）]*)）")
_ALLOWED_PAREN_UNITS = {"无量纲", "—", "细胞级", "列级", "行级", "记录级", "个体级", "样本级"}
_NUMERIC_UNIT_RE = re.compile(r"\d+\s*(?:维|个|块|次|组|折|类|种|档|%|％)")
_BANNED_AUDIT_PARENS = {"主", "主方案", "主答案", "对照", "对照档", "主档", "交付档"}
_EXPLANATORY_PREFIX_RE = re.compile(
    r"^(?:平均|按|若|即|仅|含|不含|其中|而非|一律|只在|问题[一二三四1-4]|单位[：:])"
)
_CROSS_REF_PAREN_RE = re.compile(
    r"^(?:见|详见|参见|如)?(?:图|表|式|公式|第\s*\d+(?:\.\d+)*\s*节|附录|附表|附图)\s*[A-Za-z0-9.()\-]+$|^下同$"
)

ABSTRACT_LIMIT_RE = re.compile(
    r"时间有限|受条件限制|主要局限|局限是|局限在于|局限性|缺点|不足之处|不足是|不足在于|"
    r"样本量不足|数据量不足|证据不足|未能完成|"
    r"负面结果|负结果|失败"
)
_ABSTRACT_ABSENCE_RE = re.compile(
    r"(?:无|没有|未(?:曾|发生|出现|观察到|发现)?|不(?:存在|曾|出现))"
    r"(?:任何|一例|一次)?$"
)
_ABSTRACT_UNCERTAIN_RE = re.compile(
    r"(?:尚未|未(?:能|曾)?|没有|不能|无法|难以|不)"
    r"(?:充分|完全|明确)?(?:证明|证实|确认|验证|保证|说明|排除)|"
    r"并非|并不|不是|不代表|不意味着"
)

IMPLEMENTATION_WORDS = (
    "登记表",
    "只读",
    "存储底数",
    "transform_base",
    "变量名",
    "工作流",
    "pipeline",
    "台账",
    "结果契约",
    "自检证据",
    "脚本分工",
    "工作簿",
    "模板列",
    "单元格",
    "校验脚本",
    "运行日志",
)

META_WORDS = (
    "软判据",
    "硬判据",
    "预注册",
    "预先声明",
    "同源",
    "主口径",
    "审计",
    "门禁",
    "回执",
    "关卡",
    "降级放行",
    "披露项",
    "复核记录",
    "脚本分工",
    "格式位",
    "创新台账",
    "未跑项",
    "不宣称创新",
    "结果契约",
    "负控制",
    "L0约定",
    "L0 约定",
    "由后续演示阶段产出",
    "未达要求",
    "返修",
    "工单",
    "裁判",
    "本轮",
    "上次",
)

SCOPE_META_PATTERNS = (
    r"交付(?:窗口|范围|口径|件|要求|结果|物|包)",
    r"提交(?:件|包|清单)|验收(?:报告|清单)?|门禁|回执|审计|复核记录|登记表|manifest|spec|结果文件|随附程序|结果追溯|逐项复核|项目(?:侧|层|流程)|工作流|管线|pipeline|脚本分工",
    r"披露(?:性|项|对照|要求|说明)|接受并披露|豁免|waivers?",
    r"(?:题面|附件)(?:提供|给出|只给|仅给|未给|没有给出|未给出)",
)

_META_DOMAIN_ALLOW = {
    "门槛": ("门框", "门槛高度", "入口门槛"),
}

JARGON_PHRASES = (
    (re.compile(r"判合规"), "判定是否合格"),
    (re.compile(r"缺陷合规"), "缺陷约束满足情况 / 缺陷不恶化"),
    (re.compile(r"不合规"), "不满足绝对阈值 / 已超阈"),
    (re.compile(r"检出限合规"), "检出限达标"),
    (re.compile(r"套[^。；，\n]{0,8}绝对阈值"), "按绝对阈值 / 以绝对阈值为标准"),
)

ATTACHMENT_WORDS = (
    "空白模板",
    "已填写",
    "标准化评分表",
    "主表",
    "阈值表",
)
ATTACHMENT_RESTATEMENT_WORDS = ("描述符表", "校准参考表")


def _select_distinct_hits(hits: list[tuple[int, str, str]], limit: int) -> list[tuple[int, str, str]]:
    """Ensure every distinct matched token appears at least once before filling up to limit."""
    shown_hits: list[tuple[int, str, str]] = []
    seen_words: set[str] = set()
    for hit in hits:
        if hit[1] not in seen_words:
            shown_hits.append(hit)
            seen_words.add(hit[1])
    for hit in hits:
        if hit not in shown_hits and len(shown_hits) < limit:
            shown_hits.append(hit)
    return shown_hits[:limit]


def _paren_is_explanatory(body: str) -> bool:
    """Return True when full-width parenthetical text is an audit tag or explanatory clause."""
    body = body.strip()
    if not body:
        return False
    if re.fullmatch(r"(?:附录|附表|附图)\s*[A-Za-z0-9.]+", body):
        return False
    if body in _ALLOWED_PAREN_UNITS:
        return False
    if re.fullmatch(r"[A-Za-z]", body):
        return False
    if _CROSS_REF_PAREN_RE.fullmatch(body):
        return False
    if not re.search(r"[\u4e00-\u9fff]", body):
        return False
    if _NUMERIC_UNIT_RE.fullmatch(body):
        return False
    if body in _BANNED_AUDIT_PARENS or _EXPLANATORY_PREFIX_RE.search(body):
        return True
    if any(ch in body for ch in "，；。") or re.search(r"而非|一律|只在|档$", body):
        return True
    return len(body) > 10


def _topic_label_problems(root: Path | str) -> list[str]:
    """Flag `\\paragraph` summary tags and period-terminated bold paragraph lead-ins."""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    lead = re.compile(r"^\s*\\(?:textbf|emph)\{([^{}]{1,40})\}")
    para_lead = re.compile(r"\\(?:paragraph|subparagraph)\s*\{")
    hits = []
    for p in sorted(d.glob("*.tex")):
        raw_lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        text = "\n".join(_strip_comment(line) for line in raw_lines)
        for n, raw in enumerate(raw_lines, 1):
            if para_lead.search(_strip_comment(raw)):
                hits.append(
                    f"{p.name}:{n}: 正文用了 `\\paragraph{{...}}`/`\\subparagraph{{...}}` "
                    f"段首标签 —— 直接进入内容，不写总结标签；"
                    f"要分段用空行，要层级用模板给定的 `\\subsubsection`"
                )
        for para in text.split("\n\n"):
            m = lead.match(para)
            if m and m.group(1).rstrip().endswith("。"):
                hits.append(
                    f"{p.name}: 段首标签以句号收尾 —— 「{m.group(1)}」"
                    f"（段首标签用名词短语 + 全角冒号，"
                    f"句号收尾的就是被禁的「总结的一句话」）"
                )
    return hits


def _nested_cell_problems(root: Path | str) -> list[str]:
    """Flag nested tabular environments lacking `[t]` vertical alignment."""
    d = Path(root) / PAPER_SECTIONS_REL
    if not d.is_dir():
        return []
    problems = []
    for p in sorted(d.glob("*.tex")):
        depth = 0
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for m in re.finditer(r"\\(begin|end)\{(?:tabular|longtable|tabularx)\}(\[[^\]]*\])?", line):
                if m.group(1) == "end":
                    depth = max(0, depth - 1)
                    continue
                if depth >= 1 and (m.group(2) or "").replace(" ", "") != "[t]":
                    problems.append(
                        f"{p.name}:{n}: 表格里嵌套了第二层 tabular —— "
                        f"改用模板宏 `\\twolinecell{{第一行}}{{第二行}}`（或带 `[t]` 的嵌套）"
                        f"；不带位置参数的嵌套会在基线上竖直居中，把同行数据挤到两行中间 ✗"
                    )
                depth += 1
    return problems


def _wording_problems(root: Path | str) -> list[str]:
    """Check full paper prose for corner quotes and explanatory full-width parentheses."""
    files = collect_paper_tex_files(root, main_before_blocks=True)
    if not files:
        return []
    problems = []
    for p in files:
        quotes, parens = [], []
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            if not line.strip():
                continue
            if QUOTE_RE.search(line):
                quotes.append((n, line.strip()))
            for m in _PAREN_CONTENT_RE.finditer(line):
                if _paren_is_explanatory(m.group(1)):
                    parens.append((n, m.group(0)))
        if quotes:
            shown = "；".join(f"L{n} {t[:34]}" for n, t in quotes[:3])
            problems.append(
                f"{p.name}: {len(quotes)} 处**直角引号**（禁止使用「」『』）—— "
                f"要强调用粗体或标准弯引号，书名/文件题名用书名号。例：{shown}"
            )
        if parens:
            shown = "；".join(f"L{n} {t}" for n, t in parens[:3])
            problems.append(
                f"{p.name}: {len(parens)} 处**解释型括号**（括号只放数字/误差、附录引用、"
                f"单位/缩写；解释/限定/对比/点名一律不要）—— 例：{shown}"
            )
    return problems


def _abstract_context(body: str, hit: re.Match[str]) -> tuple[str, str]:
    """Extract normalized clause text before and after an abstract regex match."""
    start = max(body.rfind(mark, 0, hit.start()) for mark in "。！？；;，,") + 1
    ends = [body.find(mark, hit.end()) for mark in "。！？；;，,"]
    end = min((pos for pos in ends if pos >= 0), default=len(body))
    parts = [
        re.sub(r"\\ResultValue\s*\{[^{}]*\}", "[RESULT]", part)
        for part in (body[start : hit.start()], body[hit.end() : end])
    ]
    cleaned = [re.sub(r"\\[A-Za-z]+\*?|[{}\s]", "", part) for part in parts]
    return cleaned[0], cleaned[1]


def _abstract_result_context(body: str, hit: re.Match[str]) -> bool:
    """Return True when an abstract match describes verified absence of failure or numeric failure rate."""
    prefix, suffix = _abstract_context(body, hit)
    if hit.group(0) == "失败" and re.match(
        r"(?:率|概率|次数|数量)(?:由|从|为|降至|降低至|下降至|低至|等于|低于|小于|不超过|达到|约为|仅为|仅|控制在)?"
        r"(?:[+-]?\d+(?:\.\d+)?|\[RESULT\])",
        suffix,
    ):
        return not _ABSTRACT_UNCERTAIN_RE.search(prefix + suffix)
    absence = _ABSTRACT_ABSENCE_RE.search(prefix)
    if absence is None:
        return False
    if _ABSTRACT_UNCERTAIN_RE.search(prefix[: absence.start()]):
        return False
    if _ABSTRACT_UNCERTAIN_RE.search(suffix) or re.search(r"不(?:成立|属实|正确)", suffix):
        return False
    return True


def _abstract_limit_problems(root: Path | str) -> list[str]:
    """Flag explicit limitation wording in the Chinese abstract while permitting verified zero-failure results."""
    base = Path(root)
    path = text = m = None
    for cand in (base / "paper" / "blocks" / "abstract.tex", base / "paper" / "main.tex"):
        if not cand.is_file():
            continue
        try:
            raw = cand.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        found_match = re.search(r"\\abstractcn\s*\{", raw)
        if found_match:
            path, text, m = cand, raw, found_match
            break
    if path is None or text is None or m is None:
        return []
    raw_body = _balanced(text, m.end())
    body = "\n".join(_strip_comment(line).ljust(len(line)) for line in raw_body.splitlines())
    found = []
    seen = set()
    for hit in ABSTRACT_LIMIT_RE.finditer(body):
        phrase = hit.group(0)
        if _abstract_result_context(body, hit):
            continue
        if phrase in seen:
            continue
        seen.add(phrase)
        line = text[: m.end()].count("\n") + raw_body[: hit.start()].count("\n") + 1
        found.append(f"「{phrase}」L{line}")
    if not found:
        return []
    return [
        f"{path.relative_to(base).as_posix()}: 摘要里出现局限/负面表述 "
        f"{'；'.join(found[:6])} —— 摘要只写方法、结果、结论；"
        f"笼统不足与内部流程问题移至第七节；但“在……条件下成立/适用范围/结论边界”等客观限定允许且鼓励保留"
    ]


def _implementation_word_problems(root: Path | str) -> list[str]:
    """Flag internal implementation or workflow terms leaked into paper prose."""
    problems = []
    for p in collect_paper_tex_files(root, exclude_names=_NON_PROSE_FILES):
        hits, seen = [], set()
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for word in IMPLEMENTATION_WORDS:
                if word in line and (n, word) not in seen:
                    seen.add((n, word))
                    hits.append((n, word, line.strip()))
        if hits:
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in hits[:3])
            problems.append(
                f"{p.name}: 出现代码/实现层话语（{shown}）——正文改用"
                f"「列定义表/列定义、共用、存储形式、数据准备、支撑材料表」等读者语言；"
                f"不要把登记表/只读/存储底数/CSV/T0/字段/脚本/代码写进论文"
            )
    return problems


def _meta_word_problems(root: Path | str) -> list[str]:
    """Flag internal review/gate/delivery terminology leaked into paper prose."""
    problems = []
    for p in collect_paper_tex_files(root, exclude_names=_NON_PROSE_FILES):
        hits = []
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            matched = [w for w in META_WORDS if w in line]
            matched = [
                w
                for w in matched
                if not (w in _META_DOMAIN_ALLOW and any(x in line for x in _META_DOMAIN_ALLOW[w]))
            ]
            matched = [w for w in matched if not any(w != other and w in other for other in matched)]
            for pattern in SCOPE_META_PATTERNS:
                m = re.search(pattern, line)
                if m:
                    matched.append(m.group(0))
            for word in dict.fromkeys(matched):
                hits.append((n, word, line.strip()))
        if hits:
            shown_hits = _select_distinct_hits(hits, limit=6)
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in shown_hits)
            problems.append(
                f"{p.name}: 出现内部流程/判据/交付/披露/题面覆盖话语（{shown}）——"
                f"项目/交付/披露话术直接删；数据只写建模输入与值，不写“题目给没给、覆盖到哪”；"
                f"判据/门槛改“参考线/判定条件”，或直接报结果"
            )
    return problems


def _jargon_phrase_problems(root: Path | str) -> list[str]:
    """Flag internal threshold-compliance jargon across main paper and appendix sections."""
    problems = []
    for p in collect_paper_tex_files(root, include_appendix=True, exclude_names=_NON_PROSE_FILES):
        hits = []
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            seen = set()
            for rx, repl in JARGON_PHRASES:
                m = rx.search(line)
                if m and m.group(0) not in seen:
                    seen.add(m.group(0))
                    hits.append((n, m.group(0), repl, line.strip()))
        if hits:
            shown = "；".join(f"L{n} [{phrase}]→{repl}（{s[:34]}）" for n, phrase, repl, s in hits[:6])
            problems.append(
                f"{p.name}: 出现模型判据口语（{shown}）——论文正文/附录不要写"
                f"“判合规/缺陷合规/不合规/套绝对阈值”；改成"
                f"“判定是否合格/是否达标/是否满足约束/缺陷不恶化/按绝对阈值”。"
            )
    return problems


def _attachment_word_problems(root: Path | str) -> list[str]:
    """Flag attachment inventory phrasing in paper prose and problem restatement."""
    problems = []
    for p in collect_paper_tex_files(root, exclude_names=_NON_PROSE_FILES):
        words = list(ATTACHMENT_WORDS)
        if p.name == "1_restatement.tex":
            words += list(ATTACHMENT_RESTATEMENT_WORDS)
        hits = []
        for n, raw in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = _strip_comment(raw)
            for word in words:
                if word in line:
                    hits.append((n, word, line.strip()))
        if hits:
            shown_hits = _select_distinct_hits(hits, limit=8)
            shown = "；".join(f"L{n} [{w}] {s[:42]}" for n, w, s in shown_hits)
            problems.append(
                f"{p.name}: 出现附件/文件清单话术（{shown}）——附件是给定的，"
                f"正文只写建模输入与它对模型的影响，不要写“哪个文件里有什么/"
                f"空白模板/已填写/标准化评分表”；问题重述里也不要列主表/描述符表/参考表"
            )
    return problems
