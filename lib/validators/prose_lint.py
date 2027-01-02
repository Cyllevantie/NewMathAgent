"""Writing-craft lint for U5: formulas, abstract structure, language, tables, figures, and references.

Rules are documented in ``skills/_references/writing_craft.md``.  The checker is
read-only and reports ``WRITE-xx`` codes so repair tickets can map back to the
writing specification.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.paper_profile import active_language
from lib.paper_structure.code_listings import is_internal_appendix_script
from lib.utils.tex import extract_balanced_braces, extract_macro_args, iter_figure_macro_calls
from lib.validators.placeholders import find_placeholders, strip_tex_comment
from lib.validators.skeleton_tex import _balanced, _strip_comment

_PROSE_EXCLUDE = frozenset({
    "A1_materials.tex",
    "materials_list.tex",
    "ai_statement.tex",
    "ai_report.tex",
    "references.tex",
})

_PLACEHOLDER = re.compile(r"<(?![^<>\n]*[\\$])[^<>\n{}]{1,40}>")
_BANNED_PHRASES = [
    (re.compile(p), label)
    for p, label in (
        (r"效果良好|表现优异|较为理想", "无指标评价词"),
        (r"众所周知|不难发现|显而易见", "套话"),
        (r"具有(?:重要|重大)的?理论意义|广泛的应用前景", "空泛意义表述"),
        (r"由于时间有限|受条件限制|为了使得论文更加完善|为了更加完善", "防御性自白"),
        (r"首先[^。]{0,80}其次[^。]{0,80}最后", "首先/其次/最后结构提示"),
        (r"也可以采用", "未使用备选方法"),
        (r"时间有限未|条件限制未|未能考虑", "防御性自白"),
    )
]
_VAGUE_WORDS = ("显著", "明显", "非常", "十分", "良好", "大幅", "较大", "极大", "有效")
_INTERNAL_WORDS = (
    "工作簿", "模板列", "表头", "单元格", "冻结结果", "校验脚本", "运行日志",
    "返修", "工单", "裁判", "本轮", "上次", "流水线", "管线", "台账", "登记表",
    "工作流", "pipeline",
    "刀刃快筛", "保守探针", "受控探针", "探针检验", "治理性陈述", "生产口径", "报送结果",
)
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_DIGIT_RE = re.compile(r"\d|\\ResultValue\s*\{")
_EN_CHINGLISH = (
    (re.compile(r"\bdid (?:a |the )?sensitivity analysis\b", re.I),
     "did sensitivity analysis → performed/conducted a sensitivity analysis"),
    (re.compile(r"\bbased on this basis\b", re.I), "based on this basis → on this basis / based on this"),
    (re.compile(r"\bcan be able to\b", re.I), "can be able to → can / are able to"),
    (re.compile(r"\bmore (?:better|easier|faster|higher|lower|larger|smaller)\b", re.I),
     "double comparative → better/easier/…"),
    (re.compile(r"\bpartial people\b", re.I), "partial people → some people"),
    (re.compile(r"\breflects? the rationality of\b", re.I),
     "reflects the rationality → supports the validity"),
    (re.compile(r"\b(?:is|are|was|were) depended on\b", re.I),
     "is depended on → depends on / is dependent on"),
    (re.compile(r"\bare\s*=", re.I), "are = → are equal to"),
    (re.compile(r"\bisolately\b", re.I), "isolately → in isolation / independently"),
    (re.compile(r"\bdue to the fact that\b", re.I), "wordy → since / because"),
    (re.compile(r"\ba large number of\b", re.I), "wordy → many"),
    (re.compile(r"\bcarry out an investigation of\b", re.I), "wordy → investigate"),
)
_EN_DEFENSIVE_RE = re.compile(
    r"\b(?:unfortunately|due to (?:the )?(?:time|time constraints?|limited time)|"
    r"owing to (?:the )?time constraints?|limited by (?:the )?time|time[- ]limited)\b", re.I)
_EN_EMPTY_CLAIM_RES = (
    re.compile(r"\b(?:very|highly) robust\b", re.I),
    re.compile(r"\bgood (?:accuracy|performance)\b", re.I),
    re.compile(r"\bexcellent (?:performance|accuracy|results?)\b", re.I),
    re.compile(r"\bperforms? (?:very )?well\b", re.I),
    re.compile(r"\b(?:very|highly) accurate\b", re.I),
    re.compile(r"\bremarkable performance\b", re.I),
    re.compile(r"\bobviously\b|\bit is obvious\b|\bas we all know\b", re.I),
)
_EN_INTERNAL_HARD = re.compile(
    r"\b(?:workbook|worksheet|template column|repair ticket|solver pipeline|"
    r"validation script|frozen result)\b", re.I)
_EN_INTERNAL_SOFT = re.compile(r"\b(?:pipeline|workflow|rubric)\b", re.I)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _clean(text: str) -> str:
    return "\n".join(_strip_comment(line) for line in text.splitlines())


_FALLBACK_DISABLED_ROLE_FILES: dict[str, tuple[str, ...]] = {
    "check": ("sections/6_check.tex",),
    "appendix": ("sections/A1_appendix.tex", "blocks/appendix.tex"),
    "materials_list": ("sections/A1_materials.tex", "blocks/materials_list.tex"),
    "notations": ("sections/3_notations.tex",),
    "sensitivity": ("sections/5_sensitivity.tex",),
    "letter": ("sections/6_letter.tex", "sections/6_deliverable.tex"),
    "ai_statement": ("blocks/ai_report.tex", "blocks/ai_statement.tex"),
}


def _load_structure_doc(root: Path) -> dict:
    st_path = root / "paper" / "structure.json"
    if not st_path.is_file():
        return {}
    try:
        data = json.loads(st_path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _disabled_role_rels(root: Path, structure: dict) -> set[str]:
    disabled = list(structure.get("disabled") or [])
    if not disabled:
        return set()
    rels: set[str] = set()
    roles: dict = {}
    tpl = str(structure.get("template") or "").strip()
    if tpl:
        try:
            from lib.paper_profile import normalize_template_id
            from lib.paper_structure.core import _templates_base

            base = _templates_base(root)
            norm_tpl = normalize_template_id(tpl) or tpl
            for cand_name in (norm_tpl, tpl):
                rpath = base / cand_name / "roles.json"
                if rpath.is_file():
                    rdata = json.loads(rpath.read_text(encoding="utf-8-sig"))
                    if isinstance(rdata, dict) and isinstance(rdata.get("roles"), dict):
                        roles = rdata["roles"]
                        break
        except (OSError, ValueError, Exception):
            roles = {}
    for rid in disabled:
        spec = roles.get(rid) if isinstance(roles.get(rid), dict) else {}
        for key in ("file", "block", "wrapper_block"):
            rel = spec.get(key)
            if isinstance(rel, str) and rel:
                rels.add(rel.replace("\\", "/"))
        for extra in _FALLBACK_DISABLED_ROLE_FILES.get(str(rid), ()):
            rels.add(extra)
    return rels


def _paper_prose_files(root: Path) -> list[Path]:
    structure = _load_structure_doc(root)
    disabled_rels = _disabled_role_rels(root, structure)
    raw_files = structure.get("files")
    active_files = (
        {str(f).replace("\\", "/") for f in raw_files if isinstance(f, str) and f}
        if isinstance(raw_files, list) and raw_files
        else set()
    )
    files: list[Path] = []
    for sub_short in ("sections", "blocks"):
        d = root / "paper" / sub_short
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.tex")):
            if p.name in _PROSE_EXCLUDE:
                continue
            rel_paper = f"{sub_short}/{p.name}"
            if rel_paper in disabled_rels and rel_paper not in active_files:
                continue
            if sub_short == "sections" and active_files and rel_paper not in active_files:
                continue
            files.append(p)
    return files


def _is_stub(text: str) -> bool:
    """Text still containing angle-bracket placeholders.

    These files are not silently ignored: ``_placeholder_rules`` emits a hard
    WRITE-22 finding for every placeholder, and the per-rule checks skip the
    half-written body to avoid cascading noise on an incomplete draft.
    """
    return bool(_PLACEHOLDER.search(text))


def _placeholder_rules(root: Path, files: list[Path], issues: list[str]) -> None:
    """Fail closed on any unreplaced template placeholder in paper-facing files."""
    seen: dict[str, int] = {}
    candidates = list(files)
    for extra in ("paper/main.tex", "paper/references.tex"):
        path = root / extra
        if path.is_file():
            candidates.append(path)
    for path in candidates:
        try:
            text = _read(path)
        except OSError:
            continue
        body = "\n".join(strip_tex_comment(line) for line in text.splitlines())
        hits = find_placeholders(body)
        if not hits:
            continue
        seen[path.as_posix()] = len(hits)
        for line, token in hits[:6]:
            issues.append(_issue("WRITE-22", path, line,
                                 f"模板占位符未替换：{token} —— 所有 <...> 占位文本必须改写为本题真实内容"))


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _problem_count(root: Path) -> int:
    structure = root / "paper" / "structure.json"
    if structure.is_file():
        try:
            data = json.loads(structure.read_text(encoding="utf-8-sig"))
            count = data.get("problem_count")
            if isinstance(count, int) and not isinstance(count, bool) and count > 0:
                return count
        except (OSError, ValueError):
            pass
    nums = [int(m.group(1)) for p in (root / "paper" / "sections").glob("5_problem*.tex")
            if (m := re.match(r"5_problem(\d+)\.tex$", p.name))]
    return max(nums) if nums else 0


def _abstract(root: Path) -> tuple[Path | None, str]:
    cands = [root / "paper" / "blocks" / "abstract.tex", root / "paper" / "main.tex"]
    for path in cands:
        if not path.is_file():
            continue
        raw = _read(path)
        m = re.search(r"\\abstractcn\s*\{", raw)
        if m:
            body = _balanced(raw, m.end())
            body = "\n".join(_strip_comment(line) for line in body.splitlines())
            return path, body
    return None, ""


def _abstract_keywords(root: Path) -> list[str]:
    """Return the second \\abstractcn argument (keywords) split on Chinese/ASCII separators."""
    for path in (root / "paper" / "blocks" / "abstract.tex", root / "paper" / "main.tex"):
        if not path.is_file():
            continue
        raw = _read(path)
        m = re.search(r"\\abstractcn\s*\{", raw)
        if not m:
            continue
        _, pos = extract_balanced_braces(raw, m.end())
        rest = raw[pos:]
        nxt = re.search(r"\{", rest)
        if not nxt:
            return []
        kw = _balanced(rest, nxt.end())
        kw = "\n".join(_strip_comment(line) for line in kw.splitlines())
        return [k.strip() for k in re.split(r"[;；,，]", _plain(kw)) if k.strip()]
    return []


def _textbf_blocks(para: str) -> list[str]:
    return [_balanced(para, m.end()) for m in re.finditer(r"\\textbf\s*\{", para)]


def _abstract_paragraphs(body: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", body)
            if p.strip() and not p.strip().startswith("%")]


def _plain(text: str) -> str:
    text = re.sub(r"\\ResultValue\s*\{[^{}]*\}", " 12.34 ", text)
    text = re.sub(r"\\(?:cite[a-zA-Z]*|ref|eqref|label)(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}", " ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?", " ", text)
    return re.sub(r"[{}$]", " ", text)


def _word_count(text: str) -> int:
    plain = _plain(text)
    return len(_CJK_RE.findall(plain)) + len(re.findall(r"[A-Za-z0-9]+(?:\.[0-9]+)?", plain))


def _paragraphs(text: str) -> list[tuple[str, int]]:
    out, pos = [], 0
    for m in re.finditer(r"\n\s*\n", text):
        chunk = text[pos:m.start()]
        if chunk.strip():
            out.append((chunk.strip(), pos + len(chunk) - len(chunk.lstrip())))
        pos = m.end()
    chunk = text[pos:]
    if chunk.strip():
        out.append((chunk.strip(), pos + len(chunk) - len(chunk.lstrip())))
    return out


def _issue(code: str, path: Path, line: int, message: str) -> str:
    rel = path.as_posix()
    return f"[{code}] {rel}:{line}: {message}"


_CN_NUM_FOR_DIGIT = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}
_ABSTRACT_SELF_NEG_RE = re.compile(
    r"时间有限|受条件限制|未能完成|主要局限|局限(?:性|是|在于)|缺点|不足之处|不足是|不足在于|"
    r"样本量不足|数据量不足|证据不足|负面结果|负结果"
)


def _formula_rules(root: Path, files: list[Path], issues: list[str], advisories: list[str], lang: str = "zh") -> None:
    from lib.validators.package_integration import extract_empheq_bodies
    env_re = re.compile(
        r"\\begin\{(equation|align|gather|multline|empheq)\*?\}(?:\s*\[[^\]]*\])*(?:\{(?:align|gather)\})?([\s\S]*?)\\end\{\1\*?\}|\\\[([\s\S]*?)\\\]",
        re.S,
    )
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        iter_items = [
            (m.start(), m.group(2) if m.group(2) is not None else (m.group(3) or ""), m.end())
            for m in env_re.finditer(text)
        ]
        iter_items.extend(
            (pos, inner, end_pos) for pos, inner, end_pos in extract_empheq_bodies(text)
        )
        iter_items.sort(key=lambda x: x[0])
        dedup: list[tuple[int, str, int]] = []
        for st, bd, en in iter_items:
            if dedup and st < dedup[-1][2]:
                continue
            dedup.append((st, bd, en))

        class _PosMatch:
            def __init__(self, s: int, e: int) -> None:
                self._s, self._e = s, e

            def start(self) -> int:
                return self._s

            def end(self) -> int:
                return self._e

        for m_start, raw_body, m_end in dedup:
            m = _PosMatch(m_start, m_end)
            # strip trailing \\ (line breaks) and \nonumber / \label before checking final punctuation
            body_clean = re.sub(r"\\label\s*\{[^{}]*\}", "", raw_body)
            body_clean = re.sub(r"\\nonumber\b|\\notag\b", "", body_clean)
            body_clean = re.sub(r"\\\\(?:\[[^\]]*\])?\s*$", "", body_clean).strip()
            body = body_clean
            if body and body[-1] in ",.;":
                if lang == "en":
                    # English contests allow inline sentence punctuation style (Belanger); project policy configurable.
                    advisories.append(_issue(
                        "WRITE-01", path, _line_of(text, m.start()),
                        f"[MCM-C-01] 公式末尾带标点 `{body[-1]}`（英文风格建议）：若全文采用公式作为句子成分的句式可保留逗号/句号，但须全篇一致"
                    ))
                else:
                    issues.append(_issue("WRITE-01", path, _line_of(text, m.start()),
                                         f"公式末尾带标点 `{body[-1]}`；公式末尾不加逗号/句号/分号"))
            if not body or not re.search(r"[A-Za-z\\]", body):
                continue
            before = text[max(0, m.start() - 240):m.start()]
            before_tail = re.split(r"\n\s*\n", before)[-1].strip()
            before_tail = re.sub(r"\\(?:sub)*section\*?\s*\{[^{}]*\}", "", before_tail).strip()
            if before_tail and not re.search(
                    r"[:：]|定义|满足|给出|表示为|如下|记|设|则|为|"
                    r"\b(?:is|are|given by|satisf\w*|defined as|we define|let|follows)\b", before_tail[-140:], re.I):
                advisories.append(_issue("WRITE-02", path, _line_of(text, m.start()),
                                         "公式前缺少引出句（应写“将其定义为：/满足/给出”）"))
            after = text[m.end():m.end() + 280]
            if not re.search(r"其中|式中|这里|此处|\b(?:where|denotes?|denoting|here)\b", after, re.I):
                advisories.append(_issue("WRITE-03", path, _line_of(text, m.start()),
                                         "公式后缺少“其中/where”符号解释段"))


def _para_mentions_problem(para: str, k: int) -> bool:
    cn = _CN_NUM_FOR_DIGIT.get(k, str(k))
    rx = re.compile(rf"(?:第\s*(?:{k}|{cn})\s*问|问题\s*(?:{k}|{cn})(?![\d一二三四五六七八九十])|[Pp]roblem\s*{k}\b)")
    return bool(rx.search(_plain(para)[:90]))


def _abstract_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    path, body = _abstract(root)
    if path is None or _is_stub(body):
        return
    n = _problem_count(root)
    paragraphs = _abstract_paragraphs(body)
    if n > 0 and len(paragraphs) < n:
        issues.append(_issue("WRITE-04", path, 1,
                             f"摘要正文仅 {len(paragraphs)} 段，赛题 {n} 问——至少要有 {n} 段以上以便逐问给出方法、定量结果与结论"))
    elif n > 0 and len(paragraphs) not in (n + 1, n + 2):
        advisories.append(_issue("WRITE-04", path, 1,
                                 f"摘要正文为 {len(paragraphs)} 段，建议 n+2={n + 2} 或紧凑 n+1={n + 1} 段（只要逐问清晰可辨即可）"))

    # Locate per-question paragraphs by flexible markers, with positional fallback for n+1/n+2 layouts
    used_idx: set[int] = set()
    q_paras: dict[int, tuple[int, str]] = {}
    for k in range(1, n + 1):
        found = None
        for idx, para in enumerate(paragraphs, 1):
            if idx in used_idx:
                continue
            if _para_mentions_problem(para, k):
                found = (idx, para)
                break
        if found is not None:
            used_idx.add(found[0])
            q_paras[k] = found

    if len(paragraphs) in (n + 1, n + 2):
        middle = paragraphs[1: 1 + n]
        for offset, para in enumerate(middle):
            k = offset + 1
            if k not in q_paras:
                pos_idx = offset + 2
                for j, candidate in enumerate(paragraphs, 1):
                    if candidate is para:
                        pos_idx = j
                        break
                q_paras[k] = (pos_idx, para)

    for k in range(1, n + 1):
        if k not in q_paras:
            issues.append(_issue("WRITE-04", path, 1,
                                 f"摘要未识别出「问题{_CN_NUM_FOR_DIGIT.get(k, str(k))}」的逐问段；每问需单独清晰可辨"))
            continue
        idx, para = q_paras[k]
        if not _DIGIT_RE.search(para):
            issues.append(_issue("WRITE-06", path, idx,
                                 f"问题 {k} 对应段落未给出定量结果（数字或 \\ResultValue）——必须写方法名 + 1–2 个带单位/口径的关键结果 + 结论"))

    for idx, para in enumerate(paragraphs, 1):
        para_no_currency = re.sub(r"((?:^|[^\\])(?:\\\\)*)\\\$", r"\1", para)
        if re.search(
            r"\$|\\begin\{(?:equation|align|figure|table)\}|\\cite|\\ref\b|\\eqref|\\cref\b|\\Cref\b|\\autoref\b|\\includegraphics",
            para_no_currency,
        ):
            issues.append(_issue("WRITE-05", path, idx,
                                 "摘要出现公式/图表/文献/交叉引用；摘要只写文字方法、结果与结论"))
        rv = len(re.findall(r"\\ResultValue\s*\{", para))
        if rv > 5:
            issues.append(_issue("WRITE-06", path, idx,
                                 f"摘要单段含 {rv} 个 \\ResultValue，塞入过多指标；每问保留 1–2 个核心量化结果即可"))
        elif rv > 3:
            advisories.append(_issue("WRITE-06", path, idx,
                                     f"摘要单段含 {rv} 个 \\ResultValue，建议压缩为 1–2 个核心结果"))
        bolds = re.findall(r"\\textbf\s*\{([^}]*)\}", para)
        non_label_bolds = [b for b in bolds if not re.match(r"^\s*(?:针对|对于)?\s*问题", b.strip())]
        if len(non_label_bolds) > 3:
            advisories.append(_issue("WRITE-07", path, idx,
                                     f"摘要第 {idx} 段非标签加粗 {len(non_label_bolds)} 处（建议 ≤3 处，突出核心方法/关键数字）"))
        for b in non_label_bolds:
            if len(_CJK_RE.findall(b)) > 35:
                issues.append(_issue("WRITE-07", path, idx,
                                     "摘要出现整句加粗（>35 汉字）；加粗只用于关键数字/方法名等短信息块"))
        from lib.validators.skeleton_wording import (
            ABSTRACT_LIMIT_RE,
            _ABSTRACT_UNCERTAIN_RE,
            _abstract_context,
            _abstract_result_context,
        )
        for hit in ABSTRACT_LIMIT_RE.finditer(para):
            if _abstract_result_context(para, hit):
                continue
            prefix, suffix = _abstract_context(para, hit)
            if hit.group(0) == "失败" and not _ABSTRACT_UNCERTAIN_RE.search(prefix + suffix):
                if re.match(
                    r"(?:率|概率|次数|数量)(?:低至|等于)?(?:[+-]?\d+(?:\.\d+)?|\[RESULT\])",
                    suffix,
                ):
                    continue
                if re.search(r"不出现(?:任何|一例|一次)?$", prefix) and not re.search(r"不(?:成立|属实|正确)", suffix):
                    continue
            issues.append(_issue("WRITE-07", path, idx,
                                 f"摘要含自我否定/防御性表述「{hit.group(0)}」——请写“结论成立条件/适用范围/检验边界”，不要写时间有限或笼统不足"))
            break

    words = _word_count(body)
    if words and not 650 <= words <= 950:
        advisories.append(_issue("WRITE-08", path, 1,
                                 f"摘要约 {words} 字，建议 650–950 字；只要摘要不溢出 1 页即满足官方硬上限"))
    keywords = _abstract_keywords(root)
    if keywords and not 4 <= len(keywords) <= 6:
        advisories.append(_issue("WRITE-18", path, 1,
                                 f"关键词 {len(keywords)} 个；建议 4–6 个，按对象→模型→算法组织"))
    if any(k in {"数学建模", "优化", "模型"} for k in keywords):
        advisories.append(_issue("WRITE-18", path, 1,
                                 "关键词含“数学建模/优化/模型”等泛词；改为具体对象、模型名与算法名"))


def _language_rules(root: Path, files: list[Path], lang: str, issues: list[str], advisories: list[str]) -> None:
    if lang == "zh":
        corpus_parts: list[str] = []
        for path in files:
            text = _clean(_read(path))
            if _is_stub(text):
                continue
            corpus_parts.append(_plain(text))
            for lineno, line in enumerate(text.splitlines(), 1):
                for rx, label in _BANNED_PHRASES:
                    m = rx.search(line)
                    if m:
                        issues.append(_issue("WRITE-09", path, lineno,
                                             f"禁用表达（{label}）：「{m.group(0)[:40]}」"))
                # "表头" in "斜线表头" / "三线表表头" is standard Chinese typesetting terminology,
                # not an internal workflow reference; use a negative lookbehind for "斜线".
                for word in _INTERNAL_WORDS:
                    if word == "表头":
                        hit = re.search(r"(?<!斜线)表头", line) is not None
                    else:
                        hit = word in line
                    if hit:
                        issues.append(_issue("WRITE-10", path, lineno,
                                             f"正文出现内部流程/实现话语「{word}」；改写成论文语言或删除"))
                        break
            if path.name == "7_evaluation.tex":
                for lineno, line in enumerate(text.splitlines(), 1):
                    if re.search(r"与(?:实际)?求解器严格一致|求解器严格一致", line):
                        advisories.append(_issue("WRITE-11", path, lineno,
                                                 "评价节不宜用“与实际求解器严格一致”作为模型优点"))
            # Vague adjectives without evidence (advisory only).
            for sent in re.split(r"[。！？\n]", text):
                if not sent.strip():
                    continue
                for word in _VAGUE_WORDS:
                    if word in sent and not _DIGIT_RE.search(sent):
                        advisories.append(_issue("WRITE-09", path, 0,
                                                 f"判断句含“{word}”但同句无数字/引用，缺少证据：{sent.strip()[:40]}"))
                        break
        if corpus_parts:
            corpus = "\n".join(corpus_parts)
            words = max(1, _word_count(corpus))
            checks = (
                (r"由此可见", 2, "每篇 ≤2 次"),
                (r"值得注意的是", 1, "每篇 ≤1 次"),
                (r"不仅[^。]{0,60}而且", 1, "每篇 ≤1 次"),
                (r"综上所述|总的来说|总体而言", 1, "每篇最多 ≤1 次（建议仅在全篇收束处用）"),
            )
            for pattern, limit, rule in checks:
                count = len(re.findall(pattern, corpus))
                if count > limit:
                    advisories.append(_issue("WRITE-09", root / "paper", 0,
                                             f"AI 腔高频词「{pattern}」出现 {count} 次（{rule}）"))
            for pattern, rate, rule in ((r"因此", 5, "≤5 次/千字"), (r"此外", 3, "≤3 次/千字")):
                count = len(re.findall(pattern, corpus))
                if count / (words / 1000) > rate:
                    advisories.append(_issue("WRITE-09", root / "paper", 0,
                                             f"连接词「{pattern}」约 {count} 次 / {words} 字（{rule}），建议改用公式与逻辑衔接"))
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if not stripped:
                continue
            if re.fullmatch(r"(?:如图|见表|由图|由表)[^，；。]{0,40}所示[。.]?", stripped):
                issues.append(_issue("WRITE-12", path, lineno,
                                     "整句只在指路（如图/见表 X 所示）；补上该图支撑的结论、机制或量级"))
            if re.search(r"(?:\\caption\s*\{|\\threelinetable\s*\{|表\s*\d+\s*\\quad)[^\n]*[（(]\s*表\s*\d+\s*格式\s*[）)]", stripped):
                advisories.append(_issue(
                    "WRITE-12", path, lineno,
                    "表题机械附带了“（表 N 格式）”题面交付字样；表题请用简洁名词短语，在表前引出句说明对应题面表格式即可",
                ))


def _analysis_rules(root: Path, files: list[Path], advisories: list[str]) -> None:
    path = root / "paper" / "sections" / "2_analysis.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    pieces = re.split(r"\\subsection\*?\{([^{}]*)\}", text)
    question_bodies = []
    for i in range(1, len(pieces) - 1, 2):
        title, body = pieces[i], pieces[i + 1]
        if re.match(r"问题[零一二三四五六七八九十\d]+的", title):
            question_bodies.append(body)
            cleaned = re.sub(r"\\(?:cite[a-zA-Z]*|ref|eqref|label)(?:\s*\[[^\]]*\])*\s*\{[^{}]*\}", "", body)
            nums = re.findall(r"\d+(?:\.\d+)?", cleaned)
            if len(nums) > 12:
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”含 {len(nums)} 个数字（{', '.join(nums[:5])}）；"
                                         "问题分析可引题给规模参数，但不要堆砌求解结果数字（结果留给第五节）"))
            if not re.search(r"相比|相较|对比|候选|若采用|优于|不足|劣势|优势|改用|选择|故采用|因此采用|适用于", body):
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”缺少路线选择依据（为什么选这条路，而非直接搬常规做法）"))
            if not re.search(r"问题[零一二三四五六七八九十\d]|递进|基础上|输入|输出|下一问|前问", body):
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”缺少与下一问的递进/输入输出关系"))
    if len(question_bodies) >= 2 and all("难点" in b and "路线" in b for b in question_bodies):
        advisories.append(_issue("WRITE-14", path, 1,
                                 "各问分析均为“难点……路线……”同构句式；补充“常规做法为何失效”的具体依据"))


def _assumption_rules(root: Path, files: list[Path], advisories: list[str]) -> None:
    """CUMCM assumptions: 3–8 load-bearing items with concise justification (aligns with Wave 2)."""
    path = root / "paper" / "sections" / "3_assumptions.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    items = re.findall(r"\\item\b", text)
    if items and not 3 <= len(items) <= 8:
        advisories.append(_issue("WRITE-15", path, 1,
                                 f"模型假设 {len(items)} 条，建议 3–8 条载荷假设（全节 ≤1 页，删未被正文引用的次要假设）"))
    others = "\n".join(_clean(_read(p)) for p in files if p.name != "3_assumptions.tex")
    if items and "假设" not in others and not re.search(r"假设[一二三四五六七八九十\d]", others):
        advisories.append(_issue("WRITE-15", path, 1,
                                 "正文建模处未引用任何假设条目；每条假设应有对应方程或约束的引用"))
    for idx, item in enumerate(re.split(r"\\item\b", text)[1:], 1):
        body = re.sub(r"^\s*\[[^\]]*\]", "", item).strip()
        cjk_len = len(re.findall(r"[\u4e00-\u9fff]", body))
        if cjk_len > 180 or (r"\par" in body and cjk_len > 25):
            advisories.append(_issue("WRITE-15", path, 1,
                                     f"假设{idx}约 {cjk_len} 字或拆成多段（建议单段 ≤180 字内写清假设+依据，长推导移入正文）"))


def _figure_rules(root: Path, files: list[Path], advisories: list[str]) -> None:
    labels: dict[str, Path] = {}
    refs: set[str] = set()
    contexts: list[tuple[Path, str]] = []
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        for item in iter_figure_macro_calls(text, include_appendix=False, skip_comments=True):
            if item.label:
                labels[f"fig:{item.label.strip()}"] = path
        for label in re.findall(r"\\label\s*\{(fig:[^}]+)\}", text):
            labels.setdefault(label, path)
        for m in re.finditer(r"\\ref\s*\{(fig:[^}]+)\}", text):
            refs.add(m.group(1))
            contexts.append((path, text[max(0, m.start() - 120):m.end() + 120]))
    for label, path in labels.items():
        if label not in refs:
            advisories.append(_issue("WRITE-13", path, 1,
                                     f"图 {label} 未在正文被引用；每张图必须被正文引用并解释"))
    for path, context in contexts:
        if _DIGIT_RE.search(context) or re.search(
                r"说明|表明|可见|高于|低于|增加|减少|下降|上升|揭示|反映|"
                r"\b(?:show|shows|reveal|reveals|indicate|indicates|increase|increases|decrease|decreases|"
                r"higher|lower|compare|compared|peak|drop|rise|fall|gain|reduction|decline|outperform|improve|improves)\b",
                context, re.I):
            continue
        advisories.append(_issue("WRITE-13", path, 0,
                                 "图/表引用附近没有数字或结论性解读；引用句应带论点或量级"))


def _validation_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    """Type-aware verification matrix (from paper-plan.json when present).

    FAIL: completely non-quantitative 'it is stable' talk, or prediction problems lacking error metrics.
    No global ±20% or R²/RMSE/MAPE mandate for optimization/mechanism problems.
    """
    from lib.paper_structure.plan import load_paper_plan
    st = _load_structure_doc(root)
    check_disabled = (
        "check" in (st.get("disabled") or [])
        or str(st.get("validation_layout") or "").strip().lower() == "inline"
    )
    path = root / "paper" / "sections" / "6_check.tex"
    text = "" if check_disabled else (_clean(_read(path)) if path.is_file() else "")
    plan = load_paper_plan(root)
    corpus_parts = [text]
    prob_types: set[str] = set()
    if isinstance(plan, dict):
        for p in plan.get("problems") or []:
            if not isinstance(p, dict):
                continue
            prob_types.add(str(p.get("type") or ""))
            if p.get("validation_owner") == "problem":
                f = root / "paper" / "sections" / f"5_problem{p.get('no')}.tex"
                if f.is_file():
                    corpus_parts.append(_clean(_read(f)))
    corpus = "\n".join(corpus_parts)
    if not corpus.strip():
        if not check_disabled:
            advisories.append(_issue("WRITE-19", path, 1, "未找到检验章或检验内容"))
        return

    quant_hits = re.findall(
        r"(?:±|\\pm|\d+(?:\.\d+)?\s*[%％]|扰动|变化率|误差|残差|间隙|gap|RMSE|MAE|MAPE|R²|R\^2|收敛|"
        r"变异系数|覆盖|可行|满足|复算|核对|偏差|标准差|区间|阈值)",
        corpus, re.I,
    )
    digits = re.findall(r"\d+(?:\.\d+)?", _plain(corpus))
    bare_stable_only = (
        not digits
        and len(quant_hits) <= 3
        and bool(re.search(r"稳定|稳健|可靠|良好", corpus))
    )
    if bare_stable_only or (len(digits) == 0 and not re.search(r"\d+", corpus)):
        issues.append(_issue("WRITE-19", path, 1,
                             "模型检验缺少任何量化证据（只有“结果稳定/模型可靠”等定性断言）——"
                             "至少给出扰动幅度与输出变化量、误差/残差值、成本复算偏差或约束满足读数"))

    if "prediction" in prob_types:
        if not re.search(r"RMSE|MAE|MAPE|误差|残差|样本外|交叉验证|精度|准确率|coverage|error", corpus, re.I):
            issues.append(_issue("WRITE-19", path, 1,
                                 "预测/统计类问题必须在检验中给出误差或残差指标（如 RMSE/MAE/MAPE/残差诊断/样本外误差）"))

    if prob_types & {"optimization", "mechanism", "simulation", "evaluation"} and not (
        re.search(r"可行|约束|守恒|量纲|成本|复算|扰动|间隙|收敛|边界|权重|灵敏度|敏感", corpus)
        or re.search(r"RMSE|MAE|MAPE|误差|残差", corpus)
    ):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "检验方法未体现题型适配性；优化题建议用约束可行性/成本复算/参数扰动，机理题用守恒/收敛校核"))

    if not re.search(r"结论|边界|区间|范围|适用|稳健|成立|敏感|可信", corpus):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "检验未写明量化结论的适用边界或成立条件（阈值、适用区间、失效范围）"))
    if text:
        ch6_cjk = len(_CJK_RE.findall(_plain(text)))
        ch6_tables = len(re.findall(r"\\begin\{(?:tableblock|table\*?|longtable)\}|\\threelinetable\b|\\notedtable\b", text))
        ch6_figs = (
            len(re.findall(r"\\paperfigure(?:here)?\b|\\appfigure\b|\\begin\{figure\*?\}", text))
            + 2 * len(re.findall(r"\\paperfigure(?:pairw|pair|stack)\b", text))
        )
        if ch6_cjk > 2600 or ch6_tables > 2 or ch6_figs > 2:
            issues.append(_issue(
                "WRITE-19", path, 1,
                f"独立检验章 6_check.tex 膨胀超限（约 {ch6_cjk} 字、{ch6_tables} 表、{ch6_figs} 图；硬上限 ≤2.5 页且 ≤2 表 ≤2 图）——"
                "请只扰动最关键的外推参数，用 1 张综合图 + 1–2 张紧凑表汇总，已内嵌部分用“见 §5.x，此处从略”引用",
            ))
        elif ch6_cjk > 2000:
            advisories.append(_issue(
                "WRITE-19", path, 1,
                f"第六章偏长（约 {ch6_cjk} 字，建议控制在 1.0–2.0 页内）；请删去与建模章重复的结果汇总表",
            ))

    # Detect vacuous deterministic CV=0 / 10-rerun filler in validation prose
    _vacuous_cv_re = re.compile(
        r"(?:(?:变异系数|CV)\s*(?:为|等于|=|≈)\s*0(?:\.0+)?\s*(?:\\%|%|％)?(?![\d.])"
        r"|(?:独立)?重跑\s*(?:10|十)\s*次[^。]{0,30}(?:完全一致|零偏差|CV\s*=\s*0|1\.\d+e-1[3-6])"
        r"|\b\d+(?:\.\d+)?e-1[3-6]\s*(?:\\%|%))"
    )
    if _vacuous_cv_re.search(corpus):
        issues.append(_issue(
            "WRITE-19", path if text else (root / "paper"), 1,
            "检验中出现对确定性求解器的无效稳定性凑数（如重跑 10 次完全一致 / CV=0 / 1e-14% 浮点舍入）；"
            "请替换为有实质意义的物理/参数扰动、网格收敛或异构算法互验",
        ))

    # Extend INVALID_STAT_METRICS_FOR from paper-plan.json to actual .tex validation prose
    if prob_types and not (prob_types & {"prediction", "data", "hybrid"}):
        from lib.paper_structure.plan import INVALID_STAT_METRICS_FOR
        common_bad = set.intersection(*(set(INVALID_STAT_METRICS_FOR.get(pt, ())) for pt in prob_types)) if prob_types else set()
        for metric in sorted(common_bad):
            if metric in corpus:
                issues.append(_issue(
                    "WRITE-19", path if text else (root / "paper"), 1,
                    f"当前题型 {sorted(prob_types)} 不适用统计指标「{metric}」，却出现在检验正文中；请改用本领域原生检验方法",
                ))


def _problem_title_and_closure_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    """Check per-problem subsection headings for generic placeholders and empty subsections."""
    from lib.paper_structure.plan import subsection_is_generic, title_is_generic
    bs = chr(92)
    bs2 = bs + bs
    sub_re = re.compile(bs2 + "(?:sub)?section" + bs + "*?" + bs + "{" + "([^{}]*)" + bs + "}")
    subsub_re = re.compile(bs2 + "sub(?:sub)?section" + bs + "*?" + bs + "{" + "([^{}]*)" + bs + "}")
    from lib.paper_structure.plan import load_paper_plan, load_structure_json
    _pp = load_paper_plan(root) or {}
    _st = load_structure_json(root) or {}
    per_prob = str(_pp.get("modeling_layout") or _st.get("modeling_layout") or "unified_section").lower() == "per_problem_sections"
    top_re = re.compile(bs2 + ("section" if per_prob else "subsection") + bs + "*?" + bs + "{" + "([^{}]*)" + bs + "}")
    node_re = re.compile(bs2 + ("subsection" if per_prob else "subsubsection") + bs + "*?" + bs + "{" + "([^{}]*)" + bs + "}")
    d = root / "paper" / "sections"
    if not d.is_dir():
        return
    for p in sorted(d.glob("5_problem*.tex")):
        text = _clean(_read(p))
        if _is_stub(text):
            continue
        m_sub = top_re.search(text)
        if m_sub:
            stitle = m_sub.group(1).strip()
            reason = title_is_generic(stitle)
            if reason or re.fullmatch(
                r"问题[零一二三四五六七八九十\d]+\s*(?:的|[：:])?\s*(?:模型(?:的)?建立(?:[与和]求解)?|模型的求解|模型求解|求解)",
                stitle,
            ):
                issues.append(_issue("WRITE-21", p, 1,
                                     f"问题级标题「{stitle}」是泛词占位标题——须写成“问题N：基于<方法>的<对象>模型”"))
        heads = list(node_re.finditer(text))
        for i, hm in enumerate(heads):
            ht = hm.group(1).strip()
            if subsection_is_generic(ht):
                issues.append(_issue("WRITE-21", p, _line_of(text, hm.start()),
                                     f"小节标题「{ht}」为通用流程格子名；应按 plan 用具体内容命名（如模型名/算法名/结果对象）"))
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            body = text[hm.end():end]
            sub_next = top_re.search(body)
            if sub_next:
                body = body[:sub_next.start()]
            from lib.validators.package_integration import TABLE_FIG_PRESENCE_RE
            has_block = bool(TABLE_FIG_PRESENCE_RE.search(body)) or ("\\begin{algorithm" in body) or (bs + "corebox" in body)
            if _prose_chars_count(body) < 10 and (bs + "ResultValue") not in body and not has_block:
                issues.append(_issue("WRITE-17", p, _line_of(text, hm.start()),
                                     f"小节「{ht}」为空壳（正文少于 10 个汉字且无表格或结果宏），请补实质内容或合并"))


def _prose_chars_count(text: str) -> int:
    t = re.sub(chr(92) + "[a-zA-Z]+", "", text)
    t = t.replace("{", "").replace("}", "")
    return len(_CJK_RE.findall(t))


def _reference_rules(root: Path, lang: str, advisories: list[str]) -> None:
    path = root / "paper" / "references.tex"
    if not path.is_file():
        return
    raw = _read(path)
    lines = [line.strip() for line in raw.splitlines() if line.strip().startswith("\\bibitem")]
    if not lines:
        return
    for line in lines:
        for marker in ("[J]", "[M]", "[C]", "[D]", "[R]"):
            if marker in line:
                prefix = line.split(marker, 1)[0]
                prefix = re.sub(r"^\\bibitem(?:\[[^\]]*\])?\{[^}]*\}", "", prefix).strip()
                if prefix and not re.search(r"[.．。]", prefix):
                    advisories.append(_issue("WRITE-16", path, 0,
                                             f"参考文献条目疑缺作者：{line[:60]}"))
                break
    if lang == "zh":
        from lib.utils.ai_usage import is_ai_tool_bibitem
        ai_lines = [line for line in lines if is_ai_tool_bibitem(line)]
        lit_lines = [line for line in lines if not is_ai_tool_bibitem(line)]
        if not ai_lines:
            advisories.append(_issue("WRITE-16", path, 0,
                                     "中文赛参考文献未登记 AI 工具条目（建议写成 \\bibitem{ai_tool_...} 工具名称，版本型号，开发机构，使用日期）"))
        zh = sum(1 for line in lit_lines if _CJK_RE.search(line))
        en = len(lit_lines) - zh
        if not 5 <= len(lit_lines) <= 15:
            advisories.append(_issue("WRITE-16", path, 0,
                                     f"参考文献 {len(lit_lines)} 篇（不含 AI 工具条目），中文赛建议 5–15 篇（期刊为主、中文优先）"))
        elif not 2 <= en <= 4:
            advisories.append(_issue("WRITE-16", path, 0,
                                     f"英文文献 {en} 篇（不含 AI 工具条目），中文赛建议 2–4 篇"))
        journals = sum(1 for line in lit_lines if "[J]" in line)
        if lit_lines and journals / len(lit_lines) < 0.6:
            advisories.append(_issue("WRITE-16", path, 0,
                                     f"期刊文献 {journals}/{len(lit_lines)} 篇（不含 AI 工具条目），建议 ≥60% 为期刊 [J]"))


_NON_PROSE_RHYTHM_RE = re.compile(
    r"\\begin\{(table\*?|tableblock|longtable|tabularx?|tblr|threeparttable|figure\*?|"
    r"equation\*?|align\*?|gather\*?|multline\*?|flalign\*?|eqnarray\*?|empheq\*?|"
    r"verbatim\*?|lstlisting|minted|algorithm\d?|algorithmic|thebibliography|"
    r"keyfinding|limitation|reproducibility)\}(?:\[[^\]]*\])?(?:\{[^}]*\})?"
    r".*?\\end\{\1\}"
    r"|\\corebox\s*\{(?:[^{}]|\{[^{}]*\})*\}"
    r"|\\\[.*?\\\]",
    re.S,
)


def _mask_non_prose_rhythm(text: str) -> str:
    """Replace tables, figures, display math and code blocks with spaces while preserving line numbers."""
    return _NON_PROSE_RHYTHM_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def _rhythm_rules(files: list[Path], advisories: list[str]) -> None:
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        prose_only = _mask_non_prose_rhythm(text)
        for para, pos in _paragraphs(prose_only):
            if para.startswith("\\") and re.match(r"\\(?:sub)*section\b", para):
                continue
            cjk = len(_CJK_RE.findall(_plain(para)))
            if cjk > 550:
                advisories.append(_issue("WRITE-17", path, _line_of(prose_only, pos),
                                         f"连续段落约 {cjk} 个汉字，建议分段或插入图表锚点"))
            for sent in re.split(r"[。！？]|\\item(?:\[[^\]]*\])?", para):
                n = len(_CJK_RE.findall(_plain(sent)))
                if n > 120:
                    advisories.append(_issue("WRITE-17", path, _line_of(prose_only, pos),
                                             f"单句约 {n} 个汉字，建议拆句"))
                    break


_EMPTY_CLAIM_EXTRA_RES = (
    re.compile(r"\bstrong robustness\b", re.I),
    re.compile(r"\bsatisfactory (?:performance|accuracy|results?)\b", re.I),
    re.compile(r"\bhigh precision\b", re.I),
    re.compile(r"\bgood generalization\b", re.I),
    re.compile(r"\bremarkable robustness\b", re.I),
)


def _english_summary_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    path = root / "paper" / "blocks" / "summary.tex"
    if not path.is_file():
        return
    raw = _clean(_read(path))
    if _is_stub(raw):
        return
    plain = _plain(raw)
    words = len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", plain))
    # Word count 380-480 is empirical advisory, never a hard FAIL (Appendix E rule 8)
    if words < 280 or words > 560:
        advisories.append(_issue("WRITE-E02", path, 1,
                                 f"[MCM-C-03] Summary 约 {words} 词（实证参考中位约 394–475 词；仅建议参考不作硬上限，以 1 页为硬约束）"))
    if re.search(r"(?<!\\)\$|\\begin\{(?:equation|align|gather|figure|table|longtable)\}|\\cite|\\ref\b|\\eqref|\\cref\b|\\includegraphics", raw):
        issues.append(_issue("WRITE-E02", path, 1,
                             "Summary 出现公式/图表/文献/交叉引用；Summary 只用文字与数字讲清方法、结果与结论"))
    if not re.search(r"\d", plain) and not re.search(r"\\ResultValue\s*\{", raw):
        advisories.append(_issue("WRITE-E03", path, 1,
                                 "Summary 没有任何数字；每个主结果应给出带单位与基线的量化结果"))
    for idx, para in enumerate([p for p in re.split(r"\n\s*\n", raw) if p.strip()], 1):
        bolds = len(re.findall(r"\\textbf\s*\{", para))
        if bolds > 6:
            advisories.append(_issue("WRITE-E02", path, idx,
                                     f"Summary 第 {idx} 段有 {bolds} 处加粗；建议每段最多 6 处（只标关键数字/方法名，不整句加粗）"))
    m = re.search(r"Keywords?\s*[:：]\s*(.+)", plain, re.I)
    if m:
        kws = [k.strip() for k in re.split(r"[;,]", m.group(1)) if k.strip()]
        if not 3 <= len(kws) <= 6:
            advisories.append(_issue("WRITE-E02", path, 1,
                                     f"Keywords 约 {len(kws)} 个；建议 3–6 个并与正文模型名一致"))
    else:
        advisories.append(_issue("WRITE-E12", path, 1, "Summary 未检测到 Keywords 行（请补 3–6 个关键词）"))

    # Opening cliche check (advisory)
    opening = plain[:200].lower()
    if "with the rapid development" in opening or "this paper will solve" in opening or "in today's world" in opening:
        advisories.append(_issue("WRITE-E12", path, 1,
                                 "Summary 开头使用通用背景套话（With the rapid development / This paper will solve）；"
                                 "建议直接写具体问题张力与决策冲突（opening tension）"))

    # outline summary_plan consistency (soft advisory to avoid duplicate with summary_contract_check)
    from lib.paper_structure.outline import load_outline, is_mcm_root
    if is_mcm_root(root):
        oo = load_outline(root) or {}
        sp = oo.get("summary_plan") or {}
        for k in (sp.get("keywords") or []):
            kl = str(k).lower()
            if m and kl not in m.group(1).lower():
                advisories.append(_issue("WRITE-E12", path, 1,
                                         f"Summary 关键词未包含 outline.summary_plan.keywords 中的「{k}」"))


def _english_assumption_rules(root: Path, advisories: list[str]) -> None:
    path = root / "paper" / "sections" / "2_assumptions.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    items = re.split(r"(?:\\item\b|\\assumptionitem\b)", text)[1:]
    if items and not 3 <= len(items) <= 7:
        advisories.append(_issue("WRITE-E08", path, 1,
                                 f"假设 {len(items)} 条；英文赛建议 4–7 条载荷假设"))
    cues = re.compile(
        r"\b(?:justif\w*|because|since|due to|given|evidence|observed|measured|range|"
        r"test|data|record|sample|physical|estimated|calibrat\w*|assume[sd]?\s+because)\b", re.I)
    for idx, item in enumerate(items, 1):
        if not cues.search(item):
            advisories.append(_issue("WRITE-E08", path, 1,
                                     f"假设 {idx} 未在同句/下句给出成立理由（数据依据、机理或量级）；O/M 差距最大的指标"))


def _english_rhythm_rules(files: list[Path], advisories: list[str]) -> None:
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        prose = _mask_non_prose_rhythm(text)
        for para, pos in _paragraphs(prose):
            if para.startswith("\\") and re.match(r"\\(?:sub)*section\b", para):
                continue
            plain = _plain(para)
            words = len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", plain))
            if words > 150:
                advisories.append(_issue("WRITE-E11", path, _line_of(prose, pos),
                                         f"连续段落约 {words} 词；英文赛建议每段一个论点（约 35–80 词）"))
            for sent in re.split(r"(?<=[.!?])\s+", plain):
                sw = len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", sent))
                if sw > 65:
                    advisories.append(_issue("WRITE-E11", path, _line_of(prose, pos),
                                             f"单句约 {sw} 词，建议拆句"))
                    break


def _bibitem_blocks(raw: str) -> list[tuple[str, str]]:
    """Return [(key, full_entry_text), ...] handling multi-line bibitems correctly."""
    lines = raw.splitlines()
    blocks: list[tuple[str, list[str]]] = []
    cur_key, cur_lines = None, []
    for line in lines:
        m = re.match(r"\s*\\bibitem(?:\[[^\]]*\])?\s*\{([^}]+)\}", line)
        if m:
            if cur_key is not None:
                blocks.append((cur_key, cur_lines))
            cur_key, cur_lines = m.group(1).strip(), [line]
        elif re.search(r"\\end\{thebibliography\}", line):
            if cur_key is not None:
                blocks.append((cur_key, cur_lines))
            cur_key, cur_lines = None, []
        elif cur_key is not None:
            cur_lines.append(line)
    if cur_key is not None:
        blocks.append((cur_key, cur_lines))
    return [(k, " ".join(v)) for k, v in blocks]


def _english_reference_lint(root: Path, issues: list[str], advisories: list[str]) -> None:
    """English reference format lint: GB/T [J]/[M] tags, closure, advisory count."""
    rpath = next(
        (p for p in (root / "paper" / "references.tex", root / "paper" / "blocks" / "references.tex") if p.is_file()),
        None,
    )
    if rpath is None:
        return
    raw = _clean(_read(rpath))
    if _is_stub(raw):
        return
    entries = _bibitem_blocks(raw)
    if not entries:
        return
    # Severity for GB/T [J]/[M]: hard FAIL by default in English papers (override only if references_gbt_fail=False)
    from lib.paper_structure.outline import load_structure_for_root
    st = load_structure_for_root(root)
    severity_fail = st.get("references_gbt_fail") is not False
    for key, text in entries:
        if re.search(r"\[\s*[JMC]\s*\]", text, re.I) or re.search(r"\.[ ]*\[J\]", text):
            msg = (
                f"英文参考文献 {{{key}}} 含中文 GB/T 文献类型标识（[J]/[M]/[C]），不符合英文竞赛常用格式。替换示例："
                "IEEE: A. A. Author, \"Title,\" Journal, vol. 1, no. 2, pp. 10–20, Year. / "
                "APA: Author, A. A. (Year). Title. Journal, Vol(Issue), pages. / "
                "Chicago: Author. \"Title.\" Journal Volume, no. Issue (Year): pages."
            )
            if severity_fail:
                issues.append(_issue("WRITE-E12", rpath, 1, msg))
            else:
                advisories.append(_issue("WRITE-E12", rpath, 1, msg))
    # Closure with \cite / \cref
    cited = set()
    for p in (root / "paper").rglob("*.tex"):
        if "references" in p.name:
            continue
        txt = _clean(_read(p))
        for cm in re.finditer(r"\\cite[a-zA-Z]*(?:\s*\[[^\]]*\])*\s*\{([^}]+)\}", txt):
            cited.update(k.strip() for k in cm.group(1).split(",") if k.strip())
    keys = {k for k, _ in entries}
    uncited = sorted(keys - cited)
    if uncited and cited:
        advisories.append(_issue("WRITE-E16", rpath, 1,
                                 f"References 中条目未被正文 \\cite 引用：{', '.join(uncited[:8])}（请引用或删除以闭合）"))
    if not 8 <= len(entries) <= 12:
        advisories.append(_issue("WRITE-16", rpath, 0,
                                 f"References 共 {len(entries)} 条（建议 8–12 篇为经验参考非硬阈值）；"
                                 "注意 project policy: References ≤1 页，请控制总篇幅"))


def _english_precision_and_deai_rules(files: list[Path], advisories: list[str]) -> None:
    """High-precision language hints + structural de-AI rubric (never blanket word bans)."""
    for path in files:
        raw = _clean(_read(path))
        if _is_stub(raw):
            continue
        for para, pos in _paragraphs(raw):
            _clean_para = re.sub(r"^\s*\\(?:sub)*section\*?\{[^{}]*\}", "", para).strip()
            if not _clean_para:
                continue
            sents = re.split(r"(?<=[.!?])\s+", _plain(_clean_para))
            for sent in sents:
                st = sent.strip()
                if not st:
                    continue
                for rx in _EMPTY_CLAIM_EXTRA_RES:
                    if rx.search(st) and not _DIGIT_RE.search(st):
                        advisories.append(_issue("WRITE-E06", path, _line_of(raw, pos),
                                                 f"[MCM-C-04] 空泛评价词缺少同句数字/基线支撑：{st[:80]}——补量化证据或删去"))
                        break
                # percent vs percentage points check for rate indicators reported with %
                if re.search(r"\b(?:accuracy|precision|recall|rate|share|proportion|coverage|completion)\b[^.]{0,40}(?:increase|decrease|improve|rise|drop|fall|gain)\w*\s+(?:by\s+)?\d+(?:\.\d+)?\s*%", st, re.I):
                    if "percentage point" not in st.lower() and "pp" not in st.lower():
                        advisories.append(_issue("WRITE-E13", path, _line_of(raw, pos),
                                                 f"[MCM-C-05] 比率类指标的差值请区分百分比（%）与百分点（percentage points）：{st[:90]}"))
                # correlation vs causation conflation
                if re.search(r"\bcorrelat\w+\b", st, re.I) and re.search(r"\b(?:causes?|caused by|drives?|leads? to)\b", st, re.I):
                    advisories.append(_issue("WRITE-E14", path, _line_of(raw, pos),
                                             f"[MCM-C-06] 同句同时出现相关性与强因果表述，请核对是否把相关说成因果：{st[:90]}"))

        # Structural de-AI signals (advisory only): repetitive paragraph-ending summaries or bold density
        plain_body = _plain(raw)
        summary_enders = len(re.findall(r"(?:These results (?:show|demonstrate|confirm)|This (?:shows|demonstrates|confirms) that)\b", plain_body, re.I))
        if summary_enders >= 5:
            advisories.append(_issue("WRITE-E15", path, 1,
                                     f"[MCM-C-07] 段末总结套话重复出现 {summary_enders} 次（These results show / This demonstrates）；"
                                     "建议改为具体的数值边界或决策含义"))
        for para, _ in _paragraphs(raw):
            bolds = len(re.findall(r"\\textbf\s*\{", para))
            if bolds > 6:
                advisories.append(_issue("WRITE-E15", path, 1,
                                         f"单段行内 \\textbf 加粗达 {bolds} 处，密度偏高（建议每段 ≤3 处核心信息）"))


def _english_rules(root: Path, files: list[Path], issues: list[str], advisories: list[str]) -> None:
    _english_summary_rules(root, issues, advisories)
    for path in files:
        raw = _clean(_read(path))
        if _PLACEHOLDER.search(raw):
            advisories.append(_issue("WRITE-E01", path, 1,
                                     "论文仍含未清理的模板占位符 <...>；全部替换为真实内容"))
        if _is_stub(raw):
            continue
        for lineno, line in enumerate(raw.splitlines(), 1):
            for rx, message in _EN_CHINGLISH:
                if rx.search(line):
                    issues.append(_issue("WRITE-E04", path, lineno, f"中式英语/翻译腔：{message}"))
            if _EN_DEFENSIVE_RE.search(line):
                issues.append(_issue("WRITE-E05", path, lineno,
                                     "防御性自白/道歉（unfortunately / due to time constraints）；改写为范围、后果与缓解"))
            if _EN_INTERNAL_HARD.search(line):
                issues.append(_issue("WRITE-E07", path, lineno,
                                     "正文出现内部流程/实现词汇（workbook/ledger/repair ticket/pipeline 等）；删除或改写"))
            elif _EN_INTERNAL_SOFT.search(line):
                advisories.append(_issue("WRITE-E07", path, lineno,
                                         "正文出现流程词汇（workflow/pipeline/gate/ledger 等）；确认是否必要"))
            if re.match(
                    r"^\s*(?:Figure|Fig\.?|Table)\s*~?\s*(?:\\ref\{[^}]+\}|\d+)\s*"
                    r"(?:shows?|presents?|gives?|displays?|illustrates?)?\s*"
                    r"(?:the\s+)?(?:results?|figure|table|data)?\s*[.]?\s*$", line, re.I):
                issues.append(_issue("WRITE-E09", path, lineno,
                                     "整句只在指路（Figure/Table X shows the result）；补上趋势/数值/单位与解读"))
        for sent in re.split(r"(?<=[.!?])\s+", raw):
            if not sent.strip():
                continue
            if any(rx.search(sent) for rx in _EN_EMPTY_CLAIM_RES) and not _DIGIT_RE.search(sent):
                advisories.append(_issue("WRITE-E06", path, _line_of(raw, raw.find(sent[:40]) if sent[:40] in raw else 0),
                                         f"无数字支撑的空泛评价：{sent.strip()[:80]}；改为具体数值/基线"))
        # Strip heading commands so section numbers like "12.1 Sensitivity" do not spoof quantified perturbation evidence.
        body_no_headings = re.sub(r"^\s*\\(?:sub)*section\*?\{[^{}]*\}\s*$", "", raw, flags=re.M)
        is_sens_file = "sensitivity" in path.name.lower()
        sens_matches = list(re.finditer(r"\bsensitivity\b", body_no_headings, re.I))
        quant_sens_re = re.compile(
            r"(?:±|\\pm|%|percent|elasticit\w*|sobol|\b\d+(?:\.\d+)?\s*(?:\\%|%|x|fold|times|pp|points?)\b)",
            re.I,
        )
        if sens_matches:
            has_quantified_sens = False
            for m in sens_matches:
                ctx = body_no_headings[max(0, m.start() - 260):m.end() + 420]
                if quant_sens_re.search(ctx):
                    has_quantified_sens = True
                    break
            if not has_quantified_sens:
                first_m = sens_matches[0]
                msg = "提到 sensitivity 但附近缺少量化扰动幅度（±/%/Sobol/弹性）与输出变化；请写清扰动范围、杠杆排序与失效边界"
                if is_sens_file:
                    issues.append(_issue("WRITE-E10", path, _line_of(body_no_headings, first_m.start()), msg))
                else:
                    advisories.append(_issue("WRITE-E10", path, _line_of(body_no_headings, first_m.start()), msg))
        elif is_sens_file and body_no_headings.strip() and not quant_sens_re.search(body_no_headings):
            issues.append(_issue(
                "WRITE-E10",
                path,
                1,
                "独立灵敏度章节缺少量化扰动幅度（±/%/Sobol/弹性）与输出变化；请写清扰动范围、杠杆排序与失效边界",
            ))
    _english_assumption_rules(root, advisories)
    _english_rhythm_rules(files, advisories)
    _english_reference_lint(root, issues, advisories)
    _english_precision_and_deai_rules(files, advisories)


_CODE_ENV_RE = re.compile(
    r"\\begin\{(verbatim\*?|lstlisting|minted)\}[\s\S]*?\\end\{\1\}",
    re.S,
)
_PERCENT_BEFORE_RE = re.compile(r"(?:\d|\\ResultValue\s*\{[^{}]*\})$")
_PERCENT_PROSE_AFTER_RE = re.compile(
    r"^(?:[，。；、：,.;:）)】\]\u4e00-\u9fff]|"
    r"\s*(?:[，。；、：,.;:）)】\]\u4e00-\u9fff]|"
    r"(?:and|or|of|to|in|for|with|which|that|while|from|by|at|as|higher|lower|more|less)\b))",
    re.I,
)
_ESCAPED_SLASH_TYPO_RE = re.compile(r"(?<!\\)\\/(?=\s*[\(\[\$%A-Za-z\u4e00-\u9fff])")


def _mask_code_envs(text: str) -> str:
    return _CODE_ENV_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def _raw_tex_typo_rules(files: list[Path], issues: list[str]) -> None:
    """Catch unescaped inline `%` that silently truncates prose and accidental `\\/` unit typos."""
    for path in files:
        raw = _read(path)
        if _is_stub(raw):
            continue
        masked = _mask_code_envs(raw)
        for lineno, line in enumerate(masked.splitlines(), 1):
            # Find first unescaped `%` (even count of preceding backslashes)
            pos = 0
            comment_pos = -1
            while pos < len(line):
                idx = line.find("%", pos)
                if idx < 0:
                    break
                bs = 0
                j = idx - 1
                while j >= 0 and line[j] == "\\":
                    bs += 1
                    j -= 1
                if bs % 2 == 0:
                    comment_pos = idx
                    break
                pos = idx + 1
            if comment_pos > 0:
                before = line[:comment_pos]
                after = line[comment_pos + 1:]
                if _PERCENT_BEFORE_RE.search(before):
                    # Case 1: unescaped `%` directly after number/\ResultValue with trailing prose eaten
                    if after.strip() and (_PERCENT_PROSE_AFTER_RE.match(after) or not after.startswith(" ")):
                        snippet = (before[-18:] + "%" + after[:24]).strip()
                        issues.append(_issue(
                            "WRITE-22", path, lineno,
                            f"句中数字后出现未转义 `%`，导致同行后续正文被 LaTeX 注释吞没（「{snippet}」）；请改为 `\\%`",
                        ))
                    # Case 2: unescaped `%` at end of Chinese prose line (e.g. `提升0.0819%` drops `%` in PDF)
                    elif not after.strip() and _CJK_RE.search(before):
                        snippet = (before[-18:] + "%").strip()
                        issues.append(_issue(
                            "WRITE-22", path, lineno,
                            f"行尾数字后出现未转义 `%`（「{snippet}」），编译后会丢失百分号并与下一行粘连；请改为 `\\%`",
                        ))
            clean_line = line[:comment_pos] if comment_pos >= 0 else line
            m_slash = _ESCAPED_SLASH_TYPO_RE.search(clean_line)
            if m_slash:
                start = max(0, m_slash.start() - 10)
                end = min(len(clean_line), m_slash.end() + 14)
                issues.append(_issue(
                    "WRITE-22", path, lineno,
                    f"出现误转义斜杠 `\\/`（「{clean_line[start:end].strip()}」），TeX 会吞掉斜杠（`\\/` 为斜体修正）；请直接写 `/`",
                ))


def _appendix_internal_script_rules(root: Path, files: list[Path], issues: list[str]) -> None:
    """Block embedding internal U3 validation/gate/audit/receipt scripts in paper appendix listings."""
    scan_paths: list[Path] = []
    seen_paths: set[Path] = set()
    for p in files:
        rp = p.resolve()
        if rp not in seen_paths:
            seen_paths.add(rp)
            scan_paths.append(p)
    code_listings_path = root / "paper" / "code-listings.tex"
    if code_listings_path.is_file():
        rp = code_listings_path.resolve()
        if rp not in seen_paths:
            seen_paths.add(rp)
            scan_paths.append(code_listings_path)

    for path in scan_paths:
        raw = _read(path)
        for call in extract_macro_args(raw, "lstinputlisting", 1, allow_optional=True, skip_comments=True):
            target = call.args[0].strip().replace("\\", "/")
            if is_internal_appendix_script(target):
                issues.append(_issue(
                    "WRITE-20", path, call.line,
                    f"附录严禁通过 \\lstinputlisting 排入内部校验/门禁/登记脚本「{target}」"
                    "（会导致附录异常膨胀并泄露内部工程词）；仅保留核心建模与求解源程序（如 preprocess/problem_*/solver*.py）",
                ))


def lint(root: str | Path) -> dict:
    root = Path(root).resolve()
    files = _paper_prose_files(root)
    code_listings_path = root / "paper" / "code-listings.tex"
    issues: list[str] = []
    advisories: list[str] = []
    if not files and not code_listings_path.is_file():
        return {"issues": [], "advisories": [], "checked": 0, "lang": ""}
    lang = active_language(root, default="zh")
    _raw_tex_typo_rules(files, issues)
    _appendix_internal_script_rules(root, files, issues)
    if not files:
        return {"issues": issues, "advisories": advisories, "checked": 1, "lang": lang}
    _formula_rules(root, files, issues, advisories, lang=lang)
    _placeholder_rules(root, files, issues)
    if lang == "zh":
        _abstract_rules(root, issues, advisories)
    _language_rules(root, files, lang, issues, advisories)
    if lang == "zh":
        _analysis_rules(root, files, advisories)
        _assumption_rules(root, files, advisories)
        _validation_rules(root, issues, advisories)
    else:
        _english_rules(root, files, issues, advisories)
    _figure_rules(root, files, advisories)
    _reference_rules(root, lang, advisories)
    if lang == "zh":
        _rhythm_rules(files, advisories)
        _problem_title_and_closure_rules(root, issues, advisories)
    return {"issues": issues, "advisories": advisories, "checked": len(files), "lang": lang}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="U5 writing-craft lint")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", default="prose_lint")
    args = ap.parse_args(argv)
    result = lint(args.root)
    status = "FAIL" if result["issues"] else ("ADVISORY" if result["advisories"] else "PASS")
    payload = {"check": "prose_lint", "status": status,
               "issues": result["issues"], "advisories": result["advisories"],
               "checked": result["checked"], "lang": result["lang"]}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if status == "PASS" or status == "ADVISORY":
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
