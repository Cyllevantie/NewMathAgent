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
        (r"综上所述|总的来说|总体而言", "模板化收尾"),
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


def _paper_prose_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for sub in ("paper/sections", "paper/blocks"):
        d = root / sub
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.tex")):
            if p.name not in _PROSE_EXCLUDE:
                files.append(p)
    return files


def _is_stub(text: str) -> bool:
    """Template placeholders are skipped so fixture papers can exercise wiring."""
    return bool(_PLACEHOLDER.search(text))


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
        depth, pos = 1, m.end()
        while pos < len(raw) and depth:
            ch = raw[pos]
            if ch == "\\":
                pos += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            pos += 1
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
    text = re.sub(r"\\ResultValue\s*\{[^{}]*\}", " R ", text)
    text = re.sub(r"\\(?:cite|ref|eqref|label)\s*\{[^{}]*\}", " ", text)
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


def _formula_rules(root: Path, files: list[Path], issues: list[str], advisories: list[str]) -> None:
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        for m in re.finditer(r"\\begin\{equation\*?\}(.*?)\\end\{equation\*?\}", text, re.S):
            body = re.sub(r"\\label\s*\{[^{}]*\}", "", m.group(1)).strip()
            if body and body[-1] in ",.;":
                issues.append(_issue("WRITE-01", path, _line_of(text, m.start()),
                                     f"公式末尾带标点 `{body[-1]}`；公式末尾不加逗号/句号/分号"))
            if not body or not re.search(r"[A-Za-z\\]", body):
                continue
            before = text[max(0, m.start() - 240):m.start()]
            before_tail = re.split(r"\n\s*\n", before)[-1].strip()
            if before_tail and not re.search(
                    r"[:：]|定义|满足|给出|表示为|如下|记|设|则|为|"
                    r"\b(?:is|are|given by|satisf\w*|defined as|we define|let|follows)\b", before_tail[-140:], re.I):
                advisories.append(_issue("WRITE-02", path, _line_of(text, m.start()),
                                         "公式前缺少引出句（应写“将其定义为：/满足/给出”）"))
            after = text[m.end():m.end() + 280]
            if not re.search(r"其中|式中|这里|此处|\b(?:where|denotes?|denoting|here)\b", after, re.I):
                advisories.append(_issue("WRITE-03", path, _line_of(text, m.start()),
                                         "公式后缺少“其中，……”符号解释段"))


def _abstract_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    path, body = _abstract(root)
    if path is None or _is_stub(body):
        return
    n = _problem_count(root)
    paragraphs = _abstract_paragraphs(body)
    if n > 0 and len(paragraphs) != n + 2:
        issues.append(_issue("WRITE-04", path, 1,
                             f"摘要正文为 {len(paragraphs)} 段，赛题 {n} 问要求 n+2={n + 2} 段"
                             "（总起段 + 逐问段 + 评估/价值末段）"))
    for idx, para in enumerate(paragraphs, 1):
        if re.search(r"\$|\\begin\{(?:equation|align|figure|table)\}|\\cite|\\ref\b|\\eqref|\\includegraphics", para):
            issues.append(_issue("WRITE-05", path, idx,
                                 "摘要出现公式/图表/文献/交叉引用；摘要只写文字方法、结果与结论"))
        rv = len(re.findall(r"\\ResultValue\s*\{", para))
        if rv > 5:
            issues.append(_issue("WRITE-06", path, idx,
                                 f"摘要段有 {rv} 个 \\ResultValue；每问只保留 1–2 个最关键量化结果"))
        elif rv > 3:
            advisories.append(_issue("WRITE-06", path, idx,
                                     f"摘要段有 {rv} 个 \\ResultValue，建议压缩为 1–2 个主结果"))
        bolds = re.findall(r"\\textbf\s*\{", para)
        label = len(re.findall(r"\\textbf\s*\{\s*针对问题", para))
        if len(bolds) - label > 3:
            issues.append(_issue("WRITE-07", path, idx,
                                 f"摘要段除段首标签外有 {len(bolds) - label} 处加粗，超过 3 处上限"
                                 "（只加粗核心方法名/关键数字/结论词，不整句加粗）"))
        if n > 0 and 2 <= idx <= n + 1 and not re.match(r"\s*(?:\\textbf\s*\{\s*)?针对问题[一二三四五六七八九十\d]+[，,]", para):
            issues.append(_issue("WRITE-04", path, idx,
                                 f"第 {idx} 段未以“针对问题N，”开头（应逐问一段、顺序对应）"))
        if n > 0 and 2 <= idx <= n + 1:
            if not _DIGIT_RE.search(para):
                issues.append(_issue("WRITE-06", path, idx,
                                     "逐问段未给出带口径的定量结果；必须写出方法名 + 数值结果 + 单位"))
            elif not any(_DIGIT_RE.search(block) for block in _textbf_blocks(para)):
                issues.append(_issue("WRITE-07", path, idx,
                                     "逐问段未加粗关键数字；核心结果数字需用 \\textbf{} 加粗（段首标签不计）"))
    words = _word_count(body)
    if words and not 600 <= words <= 900:
        advisories.append(_issue("WRITE-08", path, 1,
                                 f"摘要约 {words} 字，中文赛建议 600–900 字且必须以一页为硬上限"))
    for idx, para in enumerate(paragraphs, 1):
        if _word_count(para) == 0:
            continue
        lo, hi = (80, 180) if idx in (1, len(paragraphs)) else (100, 220)
        if not lo <= _word_count(para) <= hi:
            advisories.append(_issue("WRITE-08", path, idx,
                                     f"摘要第 {idx} 段约 {_word_count(para)} 字，建议 {lo}–{hi} 字"))
    keywords = _abstract_keywords(root)
    if keywords and not 4 <= len(keywords) <= 6:
        advisories.append(_issue("WRITE-18", path, 1,
                                 f"关键词 {len(keywords)} 个；中文赛建议 4–6 个，按对象→模型→算法组织"))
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
                for word in _INTERNAL_WORDS:
                    if word in line:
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
            cleaned = re.sub(r"\\(?:cite|ref|eqref|label)\s*\{[^{}]*\}", "", body)
            nums = re.findall(r"\d+(?:\.\d+)?", cleaned)
            if len(nums) > 2:
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”含 {len(nums)} 个数字（{', '.join(nums[:5])}）；"
                                         "问题分析只写难点、常规为何失效与路线，结果数字留给正文"))
            if not re.search(r"相比|相较|对比|候选|若采用|优于|不足|劣势|优势|改用", body):
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”缺少候选方法对比与选择依据（2–3 个候选的优劣）"))
            if not re.search(r"问题[零一二三四五六七八九十\d]|递进|基础上|输入|输出|下一问|前问", body):
                advisories.append(_issue("WRITE-14", path, 1,
                                         f"“{title}”缺少与下一问的递进/输入输出关系"))
    if len(question_bodies) >= 2 and all("难点" in b and "路线" in b for b in question_bodies):
        advisories.append(_issue("WRITE-14", path, 1,
                                 "各问分析均为“难点……路线……”同构句式；补充“常规做法为何失效”的具体依据"))


def _assumption_rules(root: Path, files: list[Path], advisories: list[str]) -> None:
    path = root / "paper" / "sections" / "3_assumptions.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    items = re.findall(r"\\item\b", text)
    if items and not 4 <= len(items) <= 8:
        advisories.append(_issue("WRITE-15", path, 1,
                                 f"模型假设 {len(items)} 条，中文赛建议 4–8 条（超过 8 条先删未被引用的）"))
    others = "\n".join(_clean(_read(p)) for p in files if p.name != "3_assumptions.tex")
    if items and "假设" not in others and not re.search(r"假设[一二三四五六七八九十\d]", others):
        advisories.append(_issue("WRITE-15", path, 1,
                                 "正文建模处未引用任何假设条目；每条假设应有对应方程或约束的引用"))
    for idx, item in enumerate(re.split(r"\\item\b", text)[1:], 1):
        if not re.search(r"理由|依据|因为|由于|使|若|放宽|影响|来源|对应", item):
            advisories.append(_issue("WRITE-15", path, 1,
                                     f"假设{idx}未写依据或放宽影响（格式：假设 n（短名）：限制。理由：……）"))


def _brace_args(text: str, start: int, count: int) -> list[str]:
    args, pos = [], start
    for _ in range(count):
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        if pos >= len(text) or text[pos] != "{":
            return []
        end, depth = pos + 1, 1
        while end < len(text) and depth:
            ch = text[end]
            if ch == "\\":
                end += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            end += 1
        args.append(text[pos + 1:end - 1])
        pos = end
    return args


def _figure_rules(root: Path, files: list[Path], advisories: list[str]) -> None:
    labels: dict[str, Path] = {}
    refs: set[str] = set()
    contexts: list[tuple[Path, str]] = []
    fig_re = re.compile(r"\\(paperfigure(?:pairw|pair|stack|here)?)\b\s*(?:\[[^\]]*\])?\s*")
    for path in files:
        text = _clean(_read(path))
        if _is_stub(text):
            continue
        for m in fig_re.finditer(text):
            macro = m.group(1)
            need = 6 if macro in ("paperfigurepair", "paperfigurestack") else (8 if macro == "paperfigurepairw" else 3)
            args = _brace_args(text, m.end(), need)
            if macro == "paperfigurepairw" and len(args) == 8:
                for label in (args[3], args[7]):
                    labels[f"fig:{label.strip()}"] = path
            elif macro in ("paperfigurepair", "paperfigurestack") and len(args) == 6:
                for label in (args[2], args[5]):
                    labels[f"fig:{label.strip()}"] = path
            elif len(args) == 3:
                labels[f"fig:{args[2].strip()}"] = path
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


def _validation_rules(root: Path, advisories: list[str]) -> None:
    path = root / "paper" / "sections" / "6_check.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    if not re.search(r"±|\\pm|%|％|扰动|灵敏度|敏感", text):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "模型检验缺少量化扰动幅度（如 ±20%）与情景设定"))
    elif not re.search(r"±\s*20|20\s*%|20\\%", text):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "灵敏度主扰动建议取 ±20%（2–3 个最不确定参数，给表或龙卷风图）"))
    if not re.search(r"R²|R\^2|RMSE|MAPE|残差|Ljung|收敛|变异系数|蒙特卡洛|误差", text):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "检验缺少误差/稳定性量化（R²/RMSE/MAPE+残差，或收敛/10 次 CV/蒙特卡洛 ≥1000）"))
    if not re.search(r"稳健|稳定|敏感|区间|边界|结论", text):
        advisories.append(_issue("WRITE-19", path, 1,
                                 "检验只列表/图而无量化结论；补一句“目标值仅变化 ±x%，说明方案稳健”"))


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
        from core.ai_usage import is_ai_tool_bibitem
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
    else:
        if not 8 <= len(lines) <= 12:
            advisories.append(_issue("WRITE-16", path, 0,
                                     f"参考文献 {len(lines)} 篇，英文赛建议 8–12 篇"))


_NON_PROSE_RHYTHM_RE = re.compile(
    r"\\begin\{(table\*?|tableblock|longtable|tabularx?|figure\*?|"
    r"equation\*?|align\*?|gather\*?|multline\*?|flalign\*?|eqnarray\*?|"
    r"verbatim\*?|lstlisting|minted|algorithm\d?|algorithmic|thebibliography)\}"
    r".*?\\end\{\1\}"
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


def _english_summary_rules(root: Path, issues: list[str], advisories: list[str]) -> None:
    path = root / "paper" / "blocks" / "summary.tex"
    if not path.is_file():
        return
    raw = _clean(_read(path))
    if _is_stub(raw):
        return
    plain = _plain(raw)
    words = len(re.findall(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*", plain))
    if words < 280 or words > 560:
        advisories.append(_issue("WRITE-E02", path, 1,
                                 f"Summary 约 {words} 词；获奖论文常见区间约 380–480 词（须一页内）"))
    if re.search(r"(?<!\\)\$|\\begin\{(?:equation|align|gather|figure|table|longtable)\}|"
                 r"\\cite|\\ref\b|\\eqref|\\includegraphics", raw):
        issues.append(_issue("WRITE-E02", path, 1,
                             "Summary 出现公式/图表/文献/交叉引用；Summary 只用文字与数字讲清方法、结果与结论"))
    if not re.search(r"\d", plain) and not re.search(r"\\ResultValue\s*\{", raw):
        advisories.append(_issue("WRITE-E03", path, 1,
                                 "Summary 没有任何数字；每个主结果应给出带单位与基线的量化结果"))
    for idx, para in enumerate([p for p in re.split(r"\n\s*\n", raw) if p.strip()], 1):
        bolds = len(re.findall(r"\\textbf\s*\{", para))
        if bolds > 3:
            advisories.append(_issue("WRITE-E02", path, idx,
                                     f"Summary 第 {idx} 段有 {bolds} 处加粗；每段最多 3 处（模型名/关键数字/结论词）"))
    m = re.search(r"Keywords?\s*[:：]\s*(.+)", plain)
    if m:
        kws = [k.strip() for k in re.split(r"[;,]", m.group(1)) if k.strip()]
        if not 3 <= len(kws) <= 6:
            advisories.append(_issue("WRITE-E02", path, 1,
                                     f"Keywords 约 {len(kws)} 个；英文赛建议 3–6 个并与正文模型名一致"))


def _english_assumption_rules(root: Path, advisories: list[str]) -> None:
    path = root / "paper" / "sections" / "2_assumptions.tex"
    if not path.is_file():
        return
    text = _clean(_read(path))
    if _is_stub(text):
        return
    items = re.split(r"\\item\b", text)[1:]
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
        for m in re.finditer(r"sensitivity", raw, re.I):
            ctx = raw[max(0, m.start() - 220):m.end() + 320]
            if not re.search(r"%|±|\\pm|\d", ctx):
                advisories.append(_issue("WRITE-E10", path, _line_of(raw, m.start()),
                                         "提到 sensitivity 但附近无扰动幅度/数值变化；写清扰动范围、输出变化与决策边界"))
            break
    _english_assumption_rules(root, advisories)
    _english_rhythm_rules(files, advisories)


def lint(root: str | Path) -> dict:
    root = Path(root).resolve()
    files = _paper_prose_files(root)
    issues: list[str] = []
    advisories: list[str] = []
    if not files:
        return {"issues": [], "advisories": [], "checked": 0, "lang": ""}
    lang = active_language(root, default="zh")
    _formula_rules(root, files, issues, advisories)
    if lang == "zh":
        _abstract_rules(root, issues, advisories)
    _language_rules(root, files, lang, issues, advisories)
    if lang == "zh":
        _analysis_rules(root, files, advisories)
        _assumption_rules(root, files, advisories)
        _validation_rules(root, advisories)
    else:
        _english_rules(root, files, issues, advisories)
    _figure_rules(root, files, advisories)
    _reference_rules(root, lang, advisories)
    if lang == "zh":
        _rhythm_rules(files, advisories)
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
