"""Count physical PDF pages using an explicit, version-bound page classification.

No automatic deletion, equation rewriting, or guessed appendix boundaries.
"""
from collections import Counter
import json
import re
from pathlib import Path

from lib.paper_profile import extract_contract_contest_year
from lib.publication.task_documents import read_task_documents
from lib.publication.formula_pages import locate_formula_pages
from lib.utils.workspace_io import path_in, sha, write_json

KINDS = {"cover", "summary", "abstract", "contents", "body", "references",
         "ai_statement", "appendix"}
# 纸面尺寸容差（mm）：主 PDF（正文与附录同一 PDF）统一使用同一把尺子。
A4_TOLERANCE_MM = 0.5


def classify(total, mapping, policy):
    if policy.get("schema_version") != 1 or mapping.get("schema_version") != 1:
        raise ValueError("页数规则或页面映射版本无效")
    limit, target = policy["max_counted_pages"], policy["target_counted_pages"]
    if type(limit) is not int or type(target) is not int or not 0 < target <= limit:
        raise ValueError("页数目标须为正整数且不超过上限")
    # 下限（可选）：低于它只出 warning，不判 FAIL —— 国赛规则本身没有下限，
    # 这条是**本项目的写作口径**：宁多不少（多了能压缩，少了是真少）。
    floor = policy.get("min_counted_pages")
    if floor is not None and (type(floor) is not int or not 0 < floor <= target):
        raise ValueError("页数下限须为正整数且不超过目标页数")
    counted = policy["counted_kinds"]
    if not isinstance(counted, list) or not counted or not set(counted) <= KINDS or "body" not in counted:
        raise ValueError("计页类别无效或未包含正文")
    if not isinstance(policy.get("rule_basis"), str) or not policy["rule_basis"].strip():
        raise ValueError("缺少页数口径依据")
    pages = {}
    for span in mapping["spans"]:
        first, last, kind = span["first"], span["last"], span["kind"]
        if type(first) is not int or type(last) is not int or not 1 <= first <= last <= total or kind not in KINDS:
            raise ValueError("页面范围或类别无效（使用从1开始的PDF物理页码）")
        if not isinstance(span.get("title"), str) or not span["title"].strip():
            raise ValueError("每个页面区段须注明内容标题")
        for n in range(first, last + 1):
            if n in pages:
                raise ValueError(f"第{n}页重复分类")
            pages[n] = kind
    if set(pages) != set(range(1, total + 1)):
        raise ValueError("页面映射必须覆盖全部PDF物理页，不能遗漏超限页")
    if "body" not in pages.values():
        raise ValueError("页面映射没有正文")
    counts = {kind: sum(v == kind for v in pages.values()) for kind in sorted(KINDS)}
    max_kind = policy.get("max_kind_pages")
    if max_kind is None:
        max_kind = {}
    elif not isinstance(max_kind, dict):
        raise ValueError("分类页数上限配置无效")
    if "references" not in max_kind and policy.get("enforce_references_one_page") and counts["references"] > 1:
        raise ValueError(
            f"project policy: References ≤1 页（当前 {counts['references']} 页，非官方硬规则）——"
            "写后 PDF 预检（preflight）应已提前发现：请优先删去低价值/重复文献、合并 AI 工具条目并收紧条目间距（严禁缩字号或改行距），再重编论文并更新页码映射")
    forbidden = policy.get("forbidden_kinds", [])
    if not isinstance(forbidden, list) or not set(forbidden) <= KINDS:
        raise ValueError("禁止页面类别配置无效")
    for kind in forbidden:
        if counts[kind]:
            raise ValueError(f"当前提交规范不允许 {kind} 页面")
    if policy.get("first_kind") and pages[1] != policy["first_kind"]:
        raise ValueError("电子版第一页必须是指定的摘要专页")
    for kind, maximum in max_kind.items():
        if kind not in KINDS:
            raise ValueError("分类页数上限无效")
        if maximum is None:
            continue
        if type(maximum) is not int or maximum < 1:
            raise ValueError("分类页数上限无效")
        if counts[kind] > maximum:
            if kind == "references":
                raise ValueError(
                    f"project policy: References ≤{maximum} 页（当前 {counts['references']} 页；这是本项目自设排版门槛而非 COMAP 官方规则）——"
                    f"修复步骤：1) 在写后 PDF 预检（lib/publication/preflight.py）阶段即核对文献页数；"
                    f"2) 保留高相关度期刊/专著条目，删除低价值、重复或弱相关引用以压缩至 {maximum} 页内；"
                    f"3) 严禁缩小正文字号、页边距或改行距；调整后在 outline.page_budget.references 与本文同步并重编译"
                )
            raise ValueError(f"{kind} 超过 {maximum} 页（当前 {counts[kind]} 页，上限 {maximum} 页）")
    # 合计上限：有些类别是**一起**受约束的，单独看每类都合格、合起来超页也算超。
    # 本项目的实例：模板要求「八、AI工具使用声明」与「九、参考文献」加起来不超过 1 页
    # （模板条文「九写在8下面，加起来不超过1页」）—— 用 max_kind_pages 表达不了这层约束。
    # 循环变量**不能**叫 limit/kinds —— 上面 `limit` 是正文页数上限，覆盖它会
    # 静默把 30 页额度改成 1 页（counted_pages=30 却被判超限 29 页）。
    for group in policy.get("max_group_pages", []):
        group_kinds, group_max = group.get("kinds"), group.get("limit")
        if (not isinstance(group_kinds, list) or not group_kinds
                or not set(group_kinds) <= KINDS
                or type(group_max) is not int or group_max < 1):
            raise ValueError("分类页数合计上限配置无效")
        label = group.get("title") or "+".join(sorted(group_kinds))
        grouped = sum(counts[kind] for kind in set(group_kinds))
        if grouped > group_max:
            raise ValueError(f"{label} 合计 {grouped} 页，超过 {group_max} 页")
    if policy.get("require_appendix"):
        appendix = [n for n in pages if pages[n] == "appendix"]
        if not appendix or any(pages[n] != "appendix" for n in range(min(appendix), total+1)):
            raise ValueError(
                "须在正文之后保留附录，仅排入核心建模/算法/求解源程序（不含内部校验/门禁/冻结脚本）并登记支撑材料清单"
            )
    if policy.get("profile") == "cumcm_2026_electronic_user_supplied" and pages.get(2) != "body":
        raise ValueError("国赛电子版摘要之后应开始正文")
    used = sum(counts[k] for k in set(counted))
    return dict(total_pages=total, counts=counts, counted_pages=used, limit=limit,
                target=target, over_limit=max(0, used - limit), above_target=max(0, used - target),
                min_pages=floor, below_min=(max(0, floor - used) if floor else 0))


def boundary_page_issues(pdf, mapping, policy):
    """边界页归属检查 —— 堵「整页判给后一类」那个口子。

    为什么需要：`classify` **只信 `page-map.json` 声明的区间** —— 它校验"区间铺满全部物理页、
    互不重叠"，然后按 `last-first+1` 求和。它**没有办法知道某一页物理上装着两个类别的内容**。
    例：map 声明 `body 2–30`、`ai_statement 31`，而第 31 页**开头仍是正文**（表9 ＋「七」的
    用法段），八/九 从半页才开始 ⇒ 正文实际 30 页、计入额度 31 页，**超限**，
    而机械检查算出来 30 页、判 PASS；另一头第 32 页声明成 appendix，实际开头是
    参考文献 [10]–[17]。三条规则同时破、一条都没报出来。

    判据是**几何**的，不做语义判断：某类别的**起始页**上，**最上面那块文字**必须就是该类别的
    起始标记（容差 `boundary_top_tol`，默认 6pt）。标记上面还有别的文字 ⇒ 上一类没真正收在
    自己那一页 ⇒ 这一页横跨两个类别 ⇒ 映射无法诚实归属。
    找不到标记时**不报**：宁可漏，不可误伤 —— 误报会让一份合规的稿子连映射都绑不上。

    两个调用点：`inspect`（进 issues，判 FAIL）与 `bind_map`（**直接拒绑** ——
    不诚实的映射根本落不了盘）。
    """
    marks = policy.get("kind_start_markers") or {}
    tol = policy.get("boundary_top_tol", 6)
    if not isinstance(marks, dict) or not marks:
        return []
    if not isinstance(tol, (int, float)) or isinstance(tol, bool) or tol < 0:
        tol = 6
    header_band = policy.get("header_band_pt", 0)
    if not isinstance(header_band, (int, float)) or isinstance(header_band, bool) or header_band < 0:
        header_band = 0
    out = []
    for span in (mapping.get("spans") or []):
        kind, first = span.get("kind"), span.get("first")
        if not isinstance(first, int) or isinstance(first, bool) or first <= 1 or first > len(pdf):
            continue                      # 第 1 页没有"前一类"，不判
        wanted = marks.get(kind)
        if not isinstance(wanted, list) or not wanted:
            continue
        page = pdf[first - 1]
        _blocks = [b for b in page.get_text("blocks")
                   if b[6] == 0 and str(b[4]).strip()
                   and (header_band <= 0 or b[1] >= header_band)]
        tops = []
        for needle in wanted:
            if isinstance(needle, str) and needle:
                tops += [r.y0 for r in page.search_for(needle)
                         if header_band <= 0 or r.y1 > header_band]
        if not tops and _blocks:
            for needle in wanted:
                if not (isinstance(needle, str) and needle.strip()):
                    continue
                norm_needle = " ".join(needle.split()).casefold()
                for b in _blocks:
                    if norm_needle in " ".join(str(b[4]).split()).casefold():
                        tops.append(b[1])
        if not tops:
            continue                      # 认不出标记 ⇒ 不判（见上面"宁可漏"）
        top = min(tops)
        # 判据：**这一页最上面那块文字**就得是该类别的起始标记 ——
        #   即"上一类必须真正收在自己那一页"。容差只留给"同一行里块框比字形框高一点"的度量差：
        #   同一行差 **0.0pt**，而"上一类漏两行下来"差 **55.5pt** ⇒ 6pt 分得干净。
        #   按"标记落在页面前 30%"判会放过 2–3 行的漏网 —— p31 的「八、」在 14.9% 处
        #   也判过，于是正文仍到 p31、计入 31 页；按"最上面那块文字"判才收得住。
        if not _blocks:
            continue                      # 整页没有文字块（纯图页）⇒ 不判
        first_y = min(b[1] for b in _blocks)
        if top > first_y + tol:
            out.append(
                f"第{first}页被声明为「{span.get('title') or kind}」的起始页，但它**上面还有文字**"
                f"（页面最上面那块在 y={first_y:.0f}、该标记在 y={top:.0f}，差 {top - first_y:.0f}pt）"
                f"—— 说明**上一类没有收在自己那一页**，这一页横跨两个类别，页面映射无法诚实归属"
                f"（正文会被少数一页、合计上限会被多数一页）。改法二选一：把上一类**精简到真正"
                f"收在自己那一页**，或把这一页归回**前一个类别**、再按真实页数重算")
    return out


def boundary_marker_warnings(pdf, mapping, policy):
    """Warn when an English boundary page has prose but matches no configured marker."""
    marks = policy.get("kind_start_markers") or {}
    if not isinstance(marks, dict) or not marks:
        return []
    header_band = policy.get("header_band_pt", 0)
    if not isinstance(header_band, (int, float)) or isinstance(header_band, bool) or header_band < 0:
        header_band = 0
    out = []
    for span in (mapping.get("spans") or []):
        kind, first = span.get("kind"), span.get("first")
        if not isinstance(first, int) or isinstance(first, bool) or first <= 1 or first > len(pdf):
            continue
        wanted = marks.get(kind)
        if not isinstance(wanted, list) or not wanted:
            continue
        if not any(isinstance(w, str) and any(ch.isascii() and ch.isalpha() for ch in w) for w in wanted):
            continue
        page = pdf[first - 1]
        blocks = [b for b in page.get_text("blocks")
                  if b[6] == 0 and str(b[4]).strip()
                  and (header_band <= 0 or b[1] >= header_band)]
        if not blocks:
            continue
        body_text = " ".join(str(b[4]) for b in blocks)
        if not re.search(r"[A-Za-z]{4,}", body_text):
            continue
        tops = []
        for needle in wanted:
            if isinstance(needle, str) and needle:
                tops += [r.y0 for r in page.search_for(needle)
                         if header_band <= 0 or r.y1 > header_band]
        if not tops:
            norm_body = " ".join(body_text.split()).casefold()
            if any(" ".join(n.split()).casefold() in norm_body
                   for n in wanted if isinstance(n, str) and n.strip()):
                tops = [blocks[0][1]]
        if not tops:
            out.append(
                f"第{first}页声明为「{span.get('title') or kind}」起始页，但未识别出任何预设起始标记 "
                f"{wanted} —— 请人工确认该页没有与前一类混排"
            )
    return out


_TEAM_HDR_RE = re.compile(r"\bTeam\s*(?:Control\s*)?(?:Number\s*[:#]?|#)\s*([A-Za-z0-9_-]{4,})\b", re.I)
_PROB_HDR_RE = re.compile(r"\bProblem\s+Chosen\s*[:#]?\s*([A-F])\b", re.I)
_YEAR_HDR_RE = re.compile(r"\b(20\d{2})\s+(?:MCM/ICM|MCM|ICM|APMCM)\b", re.I)


def header_metadata_issues(root, pdf, mapping, policy):
    """Check printed team ID, problem letter, and contest year across PDF pages."""
    structure = _load_structure(root) or {}
    expected_team = str(structure.get("team_number") or "").strip()
    raw_prob = str(structure.get("problem_chosen") or "").strip().upper()
    expected_prob = raw_prob if len(raw_prob) == 1 and "A" <= raw_prob <= "F" else ""
    expected_year = str(structure.get("contest_year") or "").strip()
    if not expected_year:
        expected_year = extract_contract_contest_year(root)
    if not expected_year:
        ym = re.search(r"(20\d{2})", str((policy or {}).get("profile") or ""))
        if ym:
            expected_year = ym.group(1)

    band = max(float((policy or {}).get("header_band_pt") or 60.0), 75.0)
    seen_teams: dict[str, set[str]] = {}
    seen_probs: set[str] = set()
    seen_years: set[str] = set()
    issues = []

    for pno, page in enumerate(pdf, 1):
        blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
        hdr_text = "\n".join(str(b[4]) for b in blocks if b[1] < band)
        scan_text = "\n".join(str(b[4]) for b in blocks) if pno == 1 else hdr_text
        if not scan_text.strip():
            continue
        for m in _TEAM_HDR_RE.finditer(scan_text):
            tid = m.group(1).strip()
            seen_teams.setdefault(tid.casefold(), set()).add(tid)
            if expected_team and tid.casefold() != expected_team.casefold():
                issues.append(
                    f"第 {pno} 页抬头队号为 {tid!r}，与 structure.json 声明的 {expected_team!r} 不一致"
                )
        for m in _PROB_HDR_RE.finditer(scan_text):
            prob = m.group(1).upper()
            seen_probs.add(prob)
            if expected_prob and prob != expected_prob:
                issues.append(
                    f"第 {pno} 页抬头题号为 {prob!r}，与 structure.json 声明的 {expected_prob!r} 不一致"
                )
        for m in _YEAR_HDR_RE.finditer(scan_text):
            yr = m.group(1)
            seen_years.add(yr)
            if expected_year and yr != expected_year:
                issues.append(
                    f"第 {pno} 页抬头年份为 {yr!r}，与预期年份 {expected_year!r} 不一致"
                )

    if len(seen_teams) > 1:
        vals = sorted({next(iter(v)) for v in seen_teams.values()})
        issues.append(f"跨页抬头队号不一致：{vals}")
    if len(seen_probs) > 1:
        issues.append(f"跨页抬头题号不一致：{sorted(seen_probs)}")
    if len(seen_years) > 1:
        issues.append(f"跨页抬头年份不一致：{sorted(seen_years)}")
    return issues


_EN_CAP_RE = re.compile(r"^(Figure|Fig\.|Table)\s+([A-Z]?\d+(?:\.\d+)?)\s*([:.])\s*(.*)$")
_EN_PROSE_START_RE = re.compile(
    r"^(?:The|This|These|That|Those|It|We|Our|As|In|On|From|Based|Here|Furthermore|Moreover|"
    r"However|Therefore|Thus|Hence|Next|Finally|Note|See|Table|Figure|Fig\.|Eq\.|Section)\b"
)
_EN_PROSE_VERB_RE = re.compile(
    r"\b(?:shows?|illustrates?|presents?|summarizes?|lists?|compares?|demonstrates?|indicates?|"
    r"confirms?|depicts?|reveals?|reports?|gives?|provides?|plots?|displays?|suggests?|highlights?|"
    r"is|are|was|were|has|have|had|can|could|will|would|observe[sd]?|find[s]?|found|compute[sd]?|"
    r"obtain(?:s|ed)?|verify|verifies|verified)\b",
    re.I,
)
_EN_WRAP_PREV_END_RE = re.compile(
    r"(?:[,;:]|\b(?:in|see|from|of|to|by|at|with|and|or|as|into|via|per|under|between|"
    r"shows?|shown|depicted|plotted|listed|summarized|given|presented|reported|cf\.?))$",
    re.I,
)
_ZH_CAP_RE = re.compile(r"^(图|表|附图|附表)\s*([A-Za-z]?\d+(?:\.\d+)?)\s*([:：]|\u3000|\s{1,4})(.*)$")
_ZH_PROSE_AFTER_RE = re.compile(
    r"^(?:中|内|里|上|下|的|为|是|与|和|及|将|把|对|从|按|由|以|在|被|可|能|已|也|还|均|都|"
    r"分别|清晰|直观|进一步|系统|全面|详细|完整|汇总|展示|列出|呈现|反映|刻画|绘制|比较|对比|"
    r"统计|记录|报告|说明|揭示|验证|证实|描述|概括|总结|体现|表现|表明|显示|给出|提供|包含|涵盖|对应|所示|如下)"
)
_ZH_NARRATIVE_RE = re.compile(
    r"所示|如下|见图|见表|给出|表明|可知|可见|可以看出|可以看到|可以发现|"
    r"(?:汇总|展示|列出|呈现|反映|刻画|绘制|比较|对比|统计|记录|报告|说明|揭示|验证|证实|描述|概括|总结|体现|显示)了"
)
_ZH_WRAP_PREV_END_RE = re.compile(r"(?:[，、；：]|如|见|在|由|从|与|和|及|对|把|将|于)$")


def _iter_caption_candidate_lines(page):
    """Yield `(lno, line, prev_line, block_lines_count, block_text)` using blocks when available."""
    blocks = None
    try:
        raw_blocks = page.get_text("blocks")
        if isinstance(raw_blocks, list) and all(isinstance(b, (tuple, list)) and len(b) >= 7 for b in raw_blocks):
            blocks = [b for b in raw_blocks if b[6] == 0 and str(b[4]).strip()]
    except Exception:
        blocks = None
    if blocks is not None:
        lno = 0
        for blk in blocks:
            blk_lines = [ln.strip() for ln in str(blk[4]).splitlines() if ln.strip()]
            blk_text = " ".join(blk_lines)
            for idx, line in enumerate(blk_lines):
                lno += 1
                prev_line = blk_lines[idx - 1] if idx > 0 else ""
                yield lno, line, prev_line, len(blk_lines), blk_text
        return
    raw_lines = [ln.strip() for ln in str(page.get_text("text") or "").splitlines()]
    non_empty = [(i + 1, ln) for i, ln in enumerate(raw_lines) if ln]
    for pos, (lno, line) in enumerate(non_empty):
        prev_line = non_empty[pos - 1][1] if pos > 0 else ""
        yield lno, line, prev_line, 1, line


def duplicate_caption_issues(pdf, mapping=None):
    """Detect duplicate Figure/Table caption numbers across PDF pages (excluding contents)."""
    contents_pages = {
        page
        for span in ((mapping or {}).get("spans") or [])
        if span.get("kind") == "contents"
        for page in range(int(span.get("first", 0)), int(span.get("last", 0)) + 1)
    }
    seen = {}
    for pno, page in enumerate(pdf, 1):
        if pno in contents_pages:
            continue
        for lno, line, prev_line, blk_lines, blk_text in _iter_caption_candidate_lines(page):
            m_en = _EN_CAP_RE.match(line)
            if m_en:
                raw_kind, num, sep, rest = m_en.group(1), m_en.group(2).upper(), m_en.group(3), m_en.group(4).strip()
                if not rest:
                    continue
                if prev_line and _EN_WRAP_PREV_END_RE.search(prev_line):
                    continue
                if sep == ".":
                    if raw_kind == "Fig.":
                        continue
                    if (
                        _EN_PROSE_START_RE.match(rest)
                        or _EN_PROSE_VERB_RE.search(rest)
                        or re.search(r"[.!?]\s+[A-Z]", rest)
                        or blk_lines >= 4
                    ):
                        continue
                elif blk_lines >= 5 and re.search(r"[.!?]\s+[A-Z]", blk_text):
                    continue
                kind = "Table" if raw_kind == "Table" else "Figure"
                seen.setdefault((kind, num), []).append((pno, lno))
                continue
            m_zh = _ZH_CAP_RE.match(line)
            if m_zh:
                raw_kind, num, sep, rest = m_zh.group(1), m_zh.group(2).upper(), m_zh.group(3), m_zh.group(4).strip()
                if not rest:
                    continue
                if prev_line and _ZH_WRAP_PREV_END_RE.search(prev_line):
                    continue
                if sep not in (":", "："):
                    if (
                        _ZH_PROSE_AFTER_RE.match(rest)
                        or _ZH_NARRATIVE_RE.search(rest)
                        or rest.endswith(("。", "！", "？", "；"))
                        or "。" in blk_text
                        or blk_lines >= 4
                    ):
                        continue
                elif blk_lines >= 5 and "。" in blk_text:
                    continue
                kind = "表" if "表" in raw_kind else "图"
                seen.setdefault((kind, num), []).append((pno, lno))
    issues = []
    for (kind, num), locs in sorted(seen.items()):
        if len(locs) >= 2:
            pages_str = ", ".join(str(p) for p, _ in locs)
            issues.append(f"图/表编号重复：{kind} {num} 在第 {pages_str} 页重复出现")
    return issues


def _task_document_page_issues(root, pdf, mapping):
    required = read_task_documents(root)
    if not required:
        return []
    names = pdf.resolve_names()
    body_pages = {page for span in mapping["spans"] if span["kind"] == "body"
                  for page in range(span["first"], span["last"] + 1)}
    issues = []
    occupied = {}
    for requirement_id, document in required.items():
        label = f"题面文书 {requirement_id}（{document['role']}）"
        start = names.get(f"fma-doc-{requirement_id}-start", {}).get("page")
        end = names.get(f"fma-doc-{requirement_id}-end", {}).get("page")
        if type(start) is not int or type(end) is not int or not 0 <= start <= end < len(pdf):
            issues.append(
                f"{label} 缺有效的 PDF 起止锚点（fma-doc-{requirement_id}-start/end）——"
                f"修复：在该文书 .tex 文件首尾调用 \\DocumentStart{{{requirement_id}}} 与 \\DocumentEnd{{{requirement_id}}}（模板 macros.tex 已内置），"
                f"确保该段以 \\clearpage 独立成页且包含在 \\input 序列中，然后重编译 XeLaTeX 并重新运行页码预检"
            )
            continue
        first, last = start + 1, end + 1
        pages = set(range(first, last + 1))
        expected_kind = str(document.get("page_kind") or "").strip()
        if expected_kind:
            allowed_pages = {
                page for span in mapping["spans"]
                if span["kind"] == expected_kind
                for page in range(span["first"], span["last"] + 1)
            }
            if not pages <= allowed_pages:
                issues.append(f"{label} 的物理页 {first}–{last} 须全部归入计页类别 {expected_kind}")
        elif document.get("counted") is False:
            allowed_pages = {
                page for span in mapping["spans"]
                if span["kind"] in {"body", "appendix"}
                for page in range(span["first"], span["last"] + 1)
            }
            if not pages <= allowed_pages:
                issues.append(f"{label} 的物理页 {first}–{last} 须归入正文或附录页")
        elif not pages <= body_pages:
            issues.append(f"{label} 的物理页 {first}–{last} 须全部归入正文计页类别 body")
        overlap = sorted(pages & occupied.keys())
        if overlap:
            issues.append(f"{label} 和 {occupied[overlap[0]]} 共占物理页 {overlap[0]}，请独立成页")
        occupied.update({page: requirement_id for page in pages})
        count = len(pages)
        low, high = document.get("min_pages"), document.get("max_pages")
        if low is not None and count < low:
            issues.append(f"{label} 实占 {count} 页，题面至少要求 {low} 页")
        if high is not None and count > high:
            issues.append(f"{label} 实占 {count} 页，超过题面上限 {high} 页")
    return issues


_DISPLAY_MATH_BEGIN_RE = re.compile(
    r"\\begin\{(?:equation\*?|align\*?|gather\*?|multline\*?|flalign\*?|alignat\*?|eqnarray\*?|split|cases|dcases)\}"
)
_DISPLAY_MATH_END_RE = re.compile(
    r"\\end\{(?:equation\*?|align\*?|gather\*?|multline\*?|flalign\*?|alignat\*?|eqnarray\*?|split|cases|dcases)\}"
)


def formula_hints(root):
    """Heuristic review candidates only; never silently alter mathematical meaning."""
    hints = []
    for p in sorted((Path(root) / "paper").rglob("*")):
        if p.suffix != ".tex":
            continue
        math_env_depth = 0
        in_bracket_math = False
        for n, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
            text = re.split(r"(?<!\\)%", line, maxsplit=1)[0]
            opens = len(_DISPLAY_MATH_BEGIN_RE.findall(text))
            closes = len(_DISPLAY_MATH_END_RE.findall(text))
            has_open_bracket = r"\[" in text
            has_close_bracket = r"\]" in text
            has_double_dollar = "$$" in text
            is_math_line = (
                math_env_depth > 0
                or in_bracket_math
                or opens > 0
                or has_open_bracket
                or has_double_dollar
            )
            checks = []
            if has_double_dollar:
                checks.append("用标准展示公式环境替代双美元写法")
            if re.search(r"\\(?:resizebox|scalebox)\b", text) and (is_math_line or "$" in text):
                checks.append("检查是否缩放公式；优先按关系符换行，不缩小数学文字")
            if "\\begin{eqnarray}" in text:
                checks.append("用 gather（每行一条）替代 eqnarray；**不要 equation 套 aligned** —— 实测公式后净空 −8.4pt 会压正文")
            if is_math_line and text.count("&") >= 3 and re.search(r"(?:=|\\le|\\ge|\\in)", text):
                checks.append("同一行存在多组对齐关系；独立约束各占一行，保留原索引和不等号")
            if is_math_line and text.count(r"\qquad") >= 2 and re.search(r"(?:=|\\le|\\ge)", text):
                checks.append("多条关系横向拼接；检查是否应拆为约束组")
            if is_math_line and len(text) > 180 and ("=" in text or "\\frac" in text):
                checks.append("检查长公式是否混合定义、推导和数值代入；必要时分组")
            for message in checks:
                hints.append(dict(file=p.relative_to(root).as_posix(), line=n, message=message))
            math_env_depth = max(0, math_env_depth + opens - closes)
            if has_open_bracket and not has_close_bracket:
                in_bracket_math = True
            elif has_close_bracket:
                in_bracket_math = False
    return hints


# 指针：如图/见表/见附录图 A7 ……（含 `\ref{}` 与硬编码编号两种写法）
POINTER_RE = re.compile(
    r"(如|见|参见|详见|汇总于|列于|示于)\s*(附录)?\s*(附图|附表|图|表)\s*"
    r"(~?\s*\\ref\{[^}]*\}|[A-Za-z]?\d+(?:[.-]\d+)*)")
# 续接指针：**第二个及以后的指针不带动词**（`图 1 与图 2`、`表 2 与表 3`）——
# 漏了它会把「…如图 X 与图 Y 所示。」误判成"尾部不干净"⇒ 整类句子漏判。
CONT_POINTER_RE = re.compile(
    r"\s*[与和、，]\s*(?:附录)?\s*(?:附图|附表|图|表)\s*(~?\s*\\ref\{[^}]*\}|[A-Za-z]?\d+(?:[.-]\d+)*)")
# 非散文的正文块：这些环境里的「表 4」「图 2」不是引用，**必须先涂掉**（否则句子会跨表合并、整批漏判）
MASK_ENVS = ("table", "figure", "longtable", "tabular", "minipage", "equation", "align", "verbatim")
BOLD_RE = re.compile(r"\\(?:textbf|emph)\{((?:[^{}]|\{[^{}]*\})*)\}")
# C3 的「结论词」：残留里带上这些就是有信息的句子，不算纯指引。
# 只收**断言类**的词。**属性/方法类**的词（收敛、单调、等价、离散、边界…）不算 ——
# 它们出现在裸指针句里很正常（`网格收敛、步长收敛与场级收敛见图 4、图 5 与表 A3。`
# 是地道的"只在指路"），放进词表会把整类句子漏判。
CONCLUSION_WORDS = ("是", "为", "说明", "表明", "可见", "因此", "由于", "达到", "倍", "下降", "上升",
                    "大于", "小于", "相比", "分别", "意味着", "导致", "满足", "一致", "成立",
                    "取决于", "正比", "反比")
EN_POINTER_RE = re.compile(
    r"\b(?:Fig(?:ure)?\.?|Tab(?:le)?\.?)\s*(?:~?\s*\\ref\{[^}]*\}|[A-Za-z]?\d+(?:[.-]\d+)*)",
    re.I,
)
EN_POINTER_CUE_RE = re.compile(
    r"\b(?:shown|illustrated|presented|depicted|displayed|summarized|listed|given|provided|reported|plotted|visualized)\s+in\b"
    r"|\b(?:see|refer\s+to|as\s+shown\s+in|as\s+in)\b",
    re.I,
)
EN_CONCLUSION_WORDS = frozenset({
    "increase", "increases", "increased", "decrease", "decreases", "decreased",
    "drop", "drops", "dropped", "rise", "rises", "rose",
    "higher", "lower", "exceed", "exceeds", "exceeded",
    "reach", "reaches", "reached", "optimal", "outperform", "outperforms",
    "dominant", "sensitive", "robust", "converge", "converges",
    "confirm", "confirms", "indicate", "indicates", "demonstrate", "demonstrates",
    "reveal", "reveals", "suggest", "suggests", "because", "therefore",
    "thus", "hence", "while", "whereas", "compared",
    "reduce", "reduces", "reduced", "improve", "improves", "improved",
    "times", "fold", "that",
})
_EN_ABBREV_RE = re.compile(r"\b(?:Fig|Tab|Eq|Eqs|Sec|App|No|vs|al|i\.e|e\.g)\.", re.I)


def _has_result_number(text: str) -> bool:
    return bool(re.search(r"\d", text) or re.search(r"\\ResultValue\s*\{", text))


def _mask_nonprose(text):
    """把非散文块涂成空格 —— **保留换行与行长**（行号不失真），并**先查环境配对**。

    用跨行非贪婪正则掩 `table/figure/…` 时，遇到**不配对**的环境（写在注释里、
    或跨文件续写）会一路吃到文件尾 ⇒ 后面的句子**整批漏判**（对比"不掩码"时
    条数一样是巧合：吃的和漏的正好抵消）。所以：某个 env 在本文件里
    `\\begin` 与 `\\end` 数目不等 ⇒ **整个 env 都不掩** —— 宁可有噪声，不吃真句子。
    """
    from lib.utils.tex import strip_tex_comment

    lines = [strip_tex_comment(l) for l in text.splitlines()]
    for env in MASK_ENVS:
        beg = re.compile(r"\\begin\{" + env + r"\*?\}")
        end = re.compile(r"\\end\{" + env + r"\*?\}")
        if sum(bool(beg.search(l)) for l in lines) != sum(bool(end.search(l)) for l in lines):
            continue                                   # 不配对 ⇒ 不掩（安全侧）
        i = 0
        while i < len(lines):
            if beg.search(lines[i]) and not end.search(lines[i]):
                j = i + 1
                while j < len(lines) and not end.search(lines[j]):
                    lines[j] = " " * len(lines[j])
                    j += 1
                i = j
            else:
                if beg.search(lines[i]):
                    lines[i] = " " * len(lines[i])
                i += 1
    return "\n".join(lines)


def _is_bare_pointer(sentence):
    """C1–C4：整句只在指路（把指针整段删掉后，句子不再表达结论/数值/机制）。"""
    hits = list(POINTER_RE.finditer(sentence))
    if not hits:                                                          # C1
        return False
    end_pos = hits[-1].end()
    while True:                                                           # 续接指针（与图 2 / 表 3）
        m = CONT_POINTER_RE.match(sentence, end_pos)
        if not m:
            break
        end_pos = m.end()
    tail = sentence[end_pos:].strip()
    if tail not in ("所示。", "。", "所示", ""):                            # C2 尾部干净
        return False
    residue = POINTER_RE.sub(" ", sentence)
    residue = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", " ", residue)
    residue = re.sub(r"[{}\\&%_^~（）()\[\]、，；：.01-9\s]", "", residue)
    if len(residue) > 30 or any(w in residue for w in CONCLUSION_WORDS):   # C3 残留无信息
        return False
    head = sentence[:hits[0].start()]                                      # C4 前文短且无停顿
    return len(re.findall(r"[\u4e00-\u9fff]", head)) <= 25 and "，" not in head and "：" not in head


def _mask_en_dots(text: str) -> str:
    """Protect abbreviations, decimals, and \\ref{...} dots before sentence splitting."""
    masked = _EN_ABBREV_RE.sub(lambda m: m.group(0).replace(".", "\x00"), text)
    masked = re.sub(r"(?<=\d)\.(?=\d)", "\x00", masked)
    masked = re.sub(r"\\ref\{[^}]*\}", lambda m: m.group(0).replace(".", "\x00"), masked)
    return masked


def _iter_en_sentences(masked_text: str):
    """Yield (start_line, sentence) for English prose sentences."""
    buf, start = "", 1
    for n, line in enumerate(masked_text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or re.match(r"^\\(?:(?:sub)*section|chapter)\b", stripped):
            if buf.strip():
                yield start, buf.replace("\x00", ".").strip()
            buf, start = "", n + 1
            continue
        if not buf:
            start = n
        safe = _mask_en_dots(stripped)
        buf = f"{buf} {safe}".strip() if buf else safe
        while True:
            m = re.search(r"\.(?=\s|$)", buf)
            if not m:
                break
            sent = buf[:m.end()].replace("\x00", ".").strip()
            buf = buf[m.end():].lstrip()
            if sent:
                yield start, sent
            start = n
    if buf.strip():
        yield start, buf.replace("\x00", ".").strip()


def _is_en_bare_pointer(sentence: str) -> bool:
    """Detect English sentences that only point to a figure/table without substantive claims."""
    if re.search(r"[\u4e00-\u9fff]", sentence):
        return False
    if not (EN_POINTER_RE.search(sentence) and EN_POINTER_CUE_RE.search(sentence)):
        return False
    without_ptr = EN_POINTER_RE.sub(" ", sentence)
    without_ptr = re.sub(r"\\ref\{[^}]*\}", " ", without_ptr)
    if "\\ResultValue" in without_ptr or any(ch in without_ptr for ch in ("%", ";", ":")):
        return False
    if re.search(r"\d", without_ptr):
        return False
    residue = EN_POINTER_CUE_RE.sub(" ", without_ptr)
    residue = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", " ", residue)
    words = re.findall(r"[A-Za-z]+", residue.lower())
    if any(w in EN_CONCLUSION_WORDS for w in words):
        return False
    return len(words) <= 10


def style_hints(root):
    """文字层面的两条检查 —— 只给定位线索，不改任何东西。

    硬性写作规则（公式标点/解释段、摘要段数与纯度、内部话语、禁用表达、图表引用）
    由 ``lib/validators/prose_lint.py`` 在 U5 写后门禁中强制；这里保留主观提示。

    · **纯指引句**：一份真稿里有 18 处（`...路线如图 1 所示。` 这类，删掉后全文信息量为零）。
      判据只按「。」切句、**不按逗号/分号切** —— 否则 `…；结果如图 X 所示。` 会被切成裸指针，
      每一处尾部引用都成假阳性。**尾部引用不算缺陷。**
    · **结果型加粗**：`\\textbf{}` / `\\emph{}` 里**含数字**的那种。本模板把 `\\emph` 重定义成
      `\\textbf`（避 ctex 的 KaiTi），**不认它就漏检**。真稿里 74 处加粗**全是结构标签**，
      结果型 = **0** ⇒ 读者要逐字找结论数字。
    """
    hints = []
    for p in sorted((Path(root) / "paper").rglob("*.tex")):
        raw = p.read_text(encoding="utf-8-sig")
        rel = p.relative_to(Path(root)).as_posix()
        # 逐句扫，但**记的是源文件行号**（与 `formula_hints` 的 `line` 同口径）——
        # 记"第几句"会误导（行号才能直接跳过去看）。
        buf, start = "", 1
        for n, line in enumerate(_mask_nonprose(raw).splitlines(), 1):
            if not buf:
                start = n
            buf += line
            while "。" in buf:
                sent, buf = buf.split("。", 1)
                if _is_bare_pointer(sent + "。"):
                    hints.append({"file": rel, "line": start, "message":
                                  "整句只在指路（如图/见表 X 所示）：把图要支撑的结论/机制/量级写进正文，"
                                  "指针只作句尾出处（见 skills/_references/writing_craft.md 的「图表规范」一节）"})
        for start, sent in _iter_en_sentences(_mask_nonprose(raw)):
            if _is_en_bare_pointer(sent):
                hints.append({"file": rel, "line": start, "message":
                              "整句只在指路（shown in / see Figure/Table X）：把图要支撑的结论/机制/量级写进正文，"
                              "指针只作句尾出处（见 skills/_references/writing_craft.md 的「图表规范」一节）"})
    bold = [m.group(1) for p in sorted((Path(root) / "paper").rglob("*.tex"))
            for m in BOLD_RE.finditer(p.read_text(encoding="utf-8-sig"))]
    numbered = [b for b in bold if _has_result_number(b)]
    if bold and not numbered:
        hints.append({"file": "paper/", "line": 0, "message":
                      f"加粗 {len(bold)} 处**全是结构标签**，没有任何一处包住结果数字 ⇒ "
                      "关键结论数字要加粗，让读者一眼看到（见 skills/_references/writing_craft.md）"})
    # **按小问**核加粗：关键的比较、重要词汇与结果数字要让评委一眼看到。
    # 只要求"全文至少有一处含数字的加粗"不够 —— 某个小问一处都没有照样过。
    # 判据：每个 `5_problemN.tex` 至少 1 处；摘要（`\\abstractcn` 那段）至少 N 处
    # （N = 小问数）—— 摘要里每个小问的结论都要能被一眼看到。
    sections_dir = Path(root) / "paper" / "sections"
    problem_files = sorted(sections_dir.glob("5_problem*.tex")) if sections_dir.is_dir() else []
    if not problem_files and sections_dir.is_dir():
        problem_files = sorted(sections_dir.glob("4_model*.tex"))
    for p in problem_files:
        got = [m.group(1) for m in BOLD_RE.finditer(p.read_text(encoding="utf-8-sig"))]
        if not any(_has_result_number(b) for b in got):
            hints.append({"file": str(p.relative_to(Path(root))).replace("\\", "/"), "line": 0,
                          "message": "本小问**一处结果数字都没加粗** ⇒ 结论数字（带单位/百分号的那个值）"
                                     "要 `\\textbf{}` 让评委一眼看到"})
    abstract_tex = Path(root) / "paper" / "blocks" / "abstract.tex"
    is_summary_block = False
    if not abstract_tex.is_file():
        summary_tex = Path(root) / "paper" / "blocks" / "summary.tex"
        if summary_tex.is_file():
            abstract_tex = summary_tex
            is_summary_block = True
        else:
            abstract_tex = Path(root) / "paper" / "main.tex"
    if problem_files and abstract_tex.is_file():
        text = abstract_tex.read_text(encoding="utf-8-sig")
        m = re.search(r"\\abstractcn\{(.{100,})", text, re.S)
        body_text = m.group(1) if m else (text if is_summary_block else "")
        if body_text:
            abs_bold = [x.group(1) for x in BOLD_RE.finditer(body_text)]
            n_num = sum(1 for b in abs_bold if _has_result_number(b))
            if n_num < len(problem_files):
                hints.append({"file": abstract_tex.relative_to(Path(root)).as_posix(), "line": 0,
                              "message": f"摘要里含数字的加粗只有 {n_num} 处，少于小问数 "
                                         f"{len(problem_files)} ⇒ 每个小问的结论数字在摘要里各要加粗一次"})
    return hints


def formula_review_issues(root, hints, pdf_hash, *, total_pages=None, review=None):
    """Bind explicit editorial decisions to current source and rendered PDF."""
    if not hints:
        return []
    root = Path(root)
    try:
        if review is None:
            review = json.loads(path_in(root, "paper/formula-review.json").read_text(encoding="utf-8-sig"))
        if review.get("pdf_sha256") != pdf_hash:
            return ["公式复核记录未绑定当前PDF，需编译后逐项复核"]
        if not isinstance(review.get("items"), list):
            raise ValueError("复核项必须是数组")
        expected = {(h["file"], h["line"], h["message"]) for h in hints}
        locations = locate_formula_pages(root, hints)
        seen = set()
        for item in review["items"]:
            key = (item["file"], item["line"], item["message"])
            if type(item["line"]) is not int or key in seen or key not in expected:
                raise ValueError("重复或过期的公式复核项")
            if item["source_sha256"] != sha(path_in(root, item["file"])):
                raise ValueError("公式源文件已变化")
            if (item["decision"] not in {"retain", "reformatted"}
                    or not isinstance(item.get("reason"), str)
                    or item["reason"].strip().casefold() in {"", "ok", "pass", "通过", "无", "已检查", "具体复核依据"}):
                raise ValueError("缺少逐项保留或整理理由")
            if type(item.get("page")) is not int or item["page"] < 1:
                raise ValueError("缺少实际PDF物理页码")
            end = item.get("end_page", item["page"])
            if type(end) is not int or end < item["page"]:
                raise ValueError("公式复核页码范围无效")
            if total_pages is not None and end > total_pages:
                raise ValueError(f"复核页码 {end} 超出 PDF 总页数 {total_pages}")
            located = locations[item["file"], item["line"]]
            if not located:
                raise ValueError(f"{item['file']}:{item['line']} 未能在 PDF 中定位，需核对源文与页面")
            if located[0] != item["page"] or located[-1] != end:
                raise ValueError(f"{item['file']}:{item['line']} 复核范围与 PDF 定位页 {located} 不一致")
            seen.add(key)
        if seen != expected:
            raise ValueError("公式复核未覆盖全部排版提示")
    except FileNotFoundError:
        return [f"缺少公式复核记录，共 {len(hints)} 项待核对"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return ["公式排版待复核，" + str(exc)]
    return []


def _read_registry_display(root: Path) -> dict[str, str]:
    path = root / "results" / "registry.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    raw = data.get("metrics")
    out: dict[str, str] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, dict):
                val = v.get("display") or v.get("formatted") or v.get("value")
                if val is not None:
                    out[str(k)] = str(val)
            elif v is not None:
                out[str(k)] = str(v)
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("id"):
                val = item.get("display") or item.get("formatted") or item.get("value")
                if val is not None:
                    out[str(item["id"])] = str(val)
    return out


def _as_str_items(val) -> list[str]:
    if isinstance(val, str):
        return [val.strip()] if val.strip() else []
    if isinstance(val, list):
        return [str(x).strip() for x in val if isinstance(x, str) and x.strip()]
    return []


def _zh_token_present(norm_text: str, token: str) -> bool:
    t = " ".join(str(token or "").split())
    if not t:
        return True
    if t.casefold() in norm_text.casefold():
        return True
    stripped = t.rstrip("%").strip()
    if stripped != t and stripped and stripped in norm_text:
        return True
    return False


def chinese_abstract_binding_issues(root) -> list[str]:
    """Verify \\ResultValue ids and cited primary-claim subset/entity bindings in abstract.tex."""
    root = Path(root).resolve()
    abs_path = root / "paper" / "blocks" / "abstract.tex"
    if not abs_path.is_file():
        return []
    try:
        raw = abs_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return []
    from lib.utils.tex import strip_tex_comments

    stripped = strip_tex_comments(raw)
    m = re.search(r"\\abstractcn\{(.*)", stripped, re.S)
    body = m.group(1) if m else stripped
    norm_body = " ".join(body.split())
    registry = _read_registry_display(root)
    issues: list[str] = []

    used_metrics = re.findall(r"\\ResultValue\s*\{([^{}]+)\}", body)
    if registry:
        for mid in used_metrics:
            key = mid.strip()
            if key not in registry:
                issues.append(f"中文摘要引用了 results/registry.json 中不存在的指标：\\ResultValue{{{key}}}")

    claims_path = root / "reports" / "CLAIMS.json"
    if not claims_path.is_file():
        return issues
    try:
        cdata = json.loads(claims_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return issues
    claims = cdata.get("claims") if isinstance(cdata, dict) else None
    if not isinstance(claims, list):
        return issues

    for claim in claims:
        if not isinstance(claim, dict):
            continue
        cid = str(claim.get("claim_id") or "").strip()
        if not cid:
            continue
        mids = _as_str_items(claim.get("metric_ids"))
        if not mids:
            continue
        subsets = _as_str_items(claim.get("subset")) + _as_str_items(claim.get("scope_keywords"))
        entities = _as_str_items(claim.get("entity")) + _as_str_items(claim.get("entities"))
        if not subsets and not entities:
            continue
        cited = any(
            re.search(rf"\\ResultValue\s*\{{\s*{re.escape(mid)}\s*\}}", body)
            or (mid in registry and registry[mid].strip() and _zh_token_present(norm_body, registry[mid]))
            for mid in mids
        )
        if not cited:
            continue
        for sub in subsets:
            if not _zh_token_present(norm_body, sub):
                issues.append(f"中文摘要引用了 {cid} 的指标，但漏写子集/范围限定：{sub!r}")
        for ent in entities:
            if not _zh_token_present(norm_body, ent):
                issues.append(f"中文摘要引用了 {cid} 的指标，但漏写适用实体：{ent!r}")
    return issues


# 「写满那一页」：版心填充率

# （另见 inspect 内的长注释：只设**字符数下限**不够 —— 阈值容易落在坏样本之下，又只出 warning。）
FOOTER_BAND = 60.0        # 距纸底这么多 pt 以内只可能是页脚（页码），不算正文
MIN_FRAME_HEIGHT = 400.0  # 版心高不足此数 ⇒ 量不准（单页样张/整页是图），判据自动让位
DEFAULT_PITCH = 19.9      # 本模板行距；只在本稿量不出行距时兜底


def _text_frame(pdf):
    """本文**实际版心**的上下沿：所有页里排除页脚块之后的最小 top 与最大 bottom。

    不读 `paper/_base/preamble.tex` 的 geometry —— 判据要独自成立（换个模板族、拿到别人的稿子
    都不该失灵）。本稿量得 66.2~780.4pt（高 714.2），与 geometry 自报的 68.6~777.6 差不到
    3pt，够判"写满没写满"。量不出返回 None（此后由字符数下限兜底）。
    """
    top = bottom = None
    for page in pdf:
        for block in page.get_text("blocks"):
            if block[1] >= page.rect.height - FOOTER_BAND:
                continue
            top = block[1] if top is None else min(top, block[1])
            bottom = block[3] if bottom is None else max(bottom, block[3])
    if top is None or bottom - top < MIN_FRAME_HEIGHT:
        return None
    return top, bottom


def _line_pitch(pages):
    """行距估计：块 top 排序后取相邻差的**中位数**（行间公式会插队，所以不能取最小值）。"""
    tops = sorted({round(b[1], 1) for page in pages for b in page.get_text("blocks")
                   if b[1] < page.rect.height - FOOTER_BAND})
    gaps = [b - a for a, b in zip(tops, tops[1:]) if 8 <= b - a <= 40]
    return sorted(gaps)[len(gaps) // 2] if len(gaps) >= 4 else DEFAULT_PITCH


FORMULA_MIN_CLEARANCE = 3.0   # pt：编号 display 公式的「下净空」下限（正常档 11.68–18.96）


_EQNUM_RE = re.compile(r"^\([A-Za-z]?\d+(?:\.\d+)*\)$")
_MATH_FONT_RE = re.compile(r"cmmi|cmsy|cmex|msam|msbm|math|symbol|mtmi|mtsy|courier|cmtt|mono", re.I)
_INLINE_EQ_REF_TAIL_RE = re.compile(
    r"(?:式|公式|方程|条件|约束|关系|不等式|详见|参见|见|如|"
    r"\b(?:eqs?\.?|equations?|formulas?|constraints?|conditions?|see|in|by|from|into|and|or|to))\s*$",
    re.I,
)
_MATH_OP_RE = re.compile(r"[=<>≤≥≠≈±×÷∑∏∫∂∇∞∈∀∃→←↔+\-*/^_]")


def _prefix_is_prose_eq_ref(prefix_chars: list[tuple[str, tuple, str]], prefix_text: str) -> bool:
    """Return True when text preceding a trailing `(N)` is inline prose (e.g. `式 (1)` / `Eq. (1)`)."""
    trimmed = prefix_text.strip()
    if not trimmed:
        return False
    if _INLINE_EQ_REF_TAIL_RE.search(trimmed):
        return True
    math_font_chars = sum(1 for f, _, _ in prefix_chars if _MATH_FONT_RE.search(f))
    if math_font_chars == 0 and not _MATH_OP_RE.search(trimmed):
        cjk_non_math = sum(1 for f, _, ch in prefix_chars if "\u4e00" <= ch <= "\u9fff" and not _MATH_FONT_RE.search(f))
        if cjk_non_math >= 4:
            return True
        latin_non_math = sum(
            1 for f, _, ch in prefix_chars
            if ("A" <= ch <= "Z" or "a" <= ch <= "z") and not _MATH_FONT_RE.search(f)
        )
        if latin_non_math >= 6 and len(re.findall(r"[A-Za-z]{2,}", trimmed)) >= 2:
            return True
    return False


def _detect_dominant_cjk_font(pages_rows: list[tuple[int, list[dict]]]) -> str | None:
    """Detect the dominant non-math CJK body font across all pages."""
    counts: Counter[str] = Counter()
    for _, rows in pages_rows:
        for row in rows:
            if row["eqnum"]:
                continue
            for font_name, ch in row["font_chars"]:
                if "\u4e00" <= ch <= "\u9fff" and not _MATH_FONT_RE.search(font_name):
                    counts[font_name] += 1
    return counts.most_common(1)[0][0] if counts else None


def formula_clearance_issues(pdf):
    """编号 display 公式的**下净空**：紧随其后的**正文行**顶 − 公式块底，< 3pt 即失败。

    为什么按几何判、不按环境名：本稿 19/20 条编号公式的下净空在 **11.68–18.96pt**，
    唯独式 (8) = **−8.36pt**（压住下一行正文）；成因是多行 display 写成了 `equation` 套
    `aligned` —— `aligned` 把整块包成**一个**盒子，公式后的净空不再落回常规档
    （同内容改 `gather` 就是 +13.78pt）。**「aligned 一律坏」不成立**：
    三行的 aligned 是 +11.09/+13.32pt ⇒ 判据只能量净空。
    **必须靠右边的公式编号 `(N)` 认定公式块**：动态识别文档主正文字体（兼容 SimSun 及其他
    CJK/英文字体），加上「块内要有 `(N)`」且校验 `(N)` 与前文水平间距与正文上下文后，
    可避免把表格/代码行及行尾 `式 (1)` / `\\eqref` 误判成独立公式。
    """
    problems = []
    pages_rows: list[tuple[int, list[dict]]] = []
    for pno, page in enumerate(pdf, 1):
        rows = []
        for block in page.get_text("rawdict")["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                chars = [(s["font"], c["bbox"], c["c"])
                         for s in line["spans"] for c in s["chars"] if c["c"].strip()]
                if not chars:
                    continue
                txt = "".join(c for _, _, c in chars)
                spaced_parts = []
                prev_x1 = None
                last_big_gap_idx = None
                last_big_gap_char_idx = None
                for ci, (_, bbox, ch) in enumerate(chars):
                    if prev_x1 is not None and bbox[0] - prev_x1 > 1.5:
                        if bbox[0] - prev_x1 > 12.0:
                            last_big_gap_idx = len(spaced_parts) + 1
                            last_big_gap_char_idx = ci
                        spaced_parts.append(" ")
                    spaced_parts.append(ch)
                    prev_x1 = bbox[2]
                spaced_txt = "".join(spaced_parts)
                prose_alpha = sum(
                    1 for f, _, ch in chars
                    if ("A" <= ch <= "Z" or "a" <= ch <= "z") and not _MATH_FONT_RE.search(f)
                )
                en_prose = (
                    not _EQNUM_RE.match(txt.strip())
                    and prose_alpha >= 6
                    and len(re.findall(r"[A-Za-z]{2,}", spaced_txt)) >= 2
                )
                span_entries = []
                for s in line["spans"]:
                    s_chars = [(s["font"], c["bbox"], c["c"]) for c in s["chars"] if c["c"].strip()]
                    if s_chars:
                        span_entries.append((
                            "".join(c for _, _, c in s_chars).strip(),
                            min(b[0] for _, b, _ in s_chars),
                            max(b[2] for _, b, _ in s_chars),
                            s_chars,
                        ))
                tail_after_gap = (
                    spaced_txt[last_big_gap_idx:].strip()
                    if last_big_gap_idx is not None else ""
                )
                standalone_eqnum = False
                if _EQNUM_RE.match(txt.strip()):
                    eqnum = txt.strip()
                    standalone_eqnum = True
                elif len(span_entries) >= 2 and _EQNUM_RE.match(span_entries[-1][0]):
                    last_x0 = span_entries[-1][1]
                    prev_max_x1 = max(e[2] for e in span_entries[:-1])
                    prev_chars = [ch for e in span_entries[:-1] for ch in e[3]]
                    prev_txt = " ".join(e[0] for e in span_entries[:-1])
                    if last_x0 - prev_max_x1 > 12.0 and not _prefix_is_prose_eq_ref(prev_chars, prev_txt):
                        eqnum = span_entries[-1][0]
                    else:
                        eqnum = ""
                elif tail_after_gap and _EQNUM_RE.match(tail_after_gap):
                    before_gap_txt = spaced_txt[:last_big_gap_idx].strip() if last_big_gap_idx is not None else ""
                    before_gap_chars = chars[:last_big_gap_char_idx] if last_big_gap_char_idx is not None else []
                    if not _prefix_is_prose_eq_ref(before_gap_chars, before_gap_txt):
                        eqnum = tail_after_gap
                    else:
                        eqnum = ""
                else:
                    eqnum = ""
                if eqnum:
                    en_prose = False
                rows.append({"x0": min(b[0] for _, b, _ in chars),
                             "x1": max(b[2] for _, b, _ in chars),
                             "y0": min(b[1] for _, b, _ in chars),
                             "y1": max(b[3] for _, b, _ in chars),
                             "font_chars": [(f, ch) for f, _, ch in chars],
                             "full_chars": chars,
                             "spaced_txt": spaced_txt,
                             "en_prose": en_prose,
                             "standalone_eqnum": standalone_eqnum,
                             "eqnum": eqnum,
                             "txt": txt})
        # Clear standalone `(N)` rows sitting directly adjacent (<=12pt) to a prose line on the same horizontal band.
        for r in rows:
            if not r["standalone_eqnum"]:
                continue
            for p in rows:
                if p is r or p["standalone_eqnum"]:
                    continue
                if min(r["y1"], p["y1"]) - max(r["y0"], p["y0"]) <= 0:
                    continue
                if p["x1"] <= r["x0"] + 2.0 and (r["x0"] - p["x1"]) <= 12.0:
                    if p["en_prose"] or _prefix_is_prose_eq_ref(p["full_chars"], p["spaced_txt"]):
                        r["eqnum"] = ""
                        break
        rows.sort(key=lambda r: r["y0"])
        pages_rows.append((pno, rows))

    dominant_cjk_font = _detect_dominant_cjk_font(pages_rows)
    for pno, rows in pages_rows:
        page_cjk_counts: Counter[str] = Counter()
        for r in rows:
            if r["eqnum"]:
                continue
            for f, ch in r["font_chars"]:
                if "\u4e00" <= ch <= "\u9fff" and not _MATH_FONT_RE.search(f):
                    page_cjk_counts[f] += 1
        body_font = (
            dominant_cjk_font
            if dominant_cjk_font and any(
                not r["eqnum"] and sum(1 for f, _ in r["font_chars"] if f == dominant_cjk_font) >= 4
                for r in rows
            )
            else (page_cjk_counts.most_common(1)[0][0] if page_cjk_counts else None)
        )
        if body_font and any(
            not r["eqnum"] and sum(1 for f, _ in r["font_chars"] if f == body_font) >= 4
            for r in rows
        ):
            body = [
                r for r in rows
                if not r["eqnum"] and sum(1 for f, _ in r["font_chars"] if f == body_font) >= 4
            ]
            non_body = [
                r for r in rows
                if r["eqnum"] or sum(1 for f, _ in r["font_chars"] if f == body_font) < 4
            ]
        else:
            body = [r for r in rows if r["en_prose"]]
            non_body = [r for r in rows if not r["en_prose"]]
        # 公式块 = 连续的非正文行（行距 < 9pt 合并）
        runs = []
        for r in non_body:
            if runs and r["y0"] - runs[-1][-1]["y1"] < 9.0:
                runs[-1].append(r)
            else:
                runs.append([r])
        for run in runs:
            numbers = [r for r in run if r.get("eqnum")]
            if not numbers:                      # 没有编号 ⇒ 不是编号公式（表格/代码/文件名）
                continue
            foot = max(r["y1"] for r in run)
            nline = numbers[0]
            after = [r for r in body if r["y0"] > nline["y0"]]
            if not after:
                continue
            nxt = min(after, key=lambda r: r["y0"])
            gap = nxt["y0"] - foot
            if gap < FORMULA_MIN_CLEARANCE:
                label = " ".join(r["txt"] for r in run)[:40]
                problems.append(
                    f"第 {pno} 页公式 {nline['eqnum']}「{label}」的下净空只有 {gap:.2f}pt"
                    f"（正常档 11.7–19.0pt）—— 压到下一行正文上了。多行公式多因写成 `equation` 套 "
                    f"`aligned`（净空被右侧盒子吃掉），或末行带 `\\frac`；改成 `gather` + 逐行 "
                    f"`\\notag\\\\[-12pt]`、末行改平（配方见 skills/_references/writing_craft.md）")
    return problems


def kind_fills(pdf, mapping, policy):
    """{kind: {"fill": 填充率, "rows": 还差几行, "chars": 非空白字符数}}。

    口径 = 该 kind 各页里**最低的那个非页脚块底边**，相对本文版心（`_text_frame`）占多少 ——
    即「尽量写满那一页」的机械形式。字数只是它的粗代理 —— 同样字数，标题占两行
    就少一行正文 —— 所以量得出填充率时**不再看字数下限**（`inspect` 里二者互斥）。
    """
    spec = policy.get("min_kind_fill")
    if not isinstance(spec, dict) or not spec:
        return {}
    frame = _text_frame(pdf)
    if frame is None:
        return {}
    top, bottom = frame
    height = bottom - top
    spans = {s.get("kind"): (s.get("first"), s.get("last"))
             for s in (mapping.get("spans") or [])}
    out = {}
    for kind, rule in spec.items():
        if kind not in spans or not isinstance(rule, dict):
            continue
        first, last = spans[kind]
        pages = [pdf[i - 1] for i in range(int(first), min(int(last), len(pdf)) + 1)]
        lows = [b[3] for page in pages for b in page.get_text("blocks")
                if b[1] < page.rect.height - FOOTER_BAND]
        if not lows:
            continue
        fill = (max(lows) - top) / height
        target = rule.get("target")
        rows = (round((target - fill) * height / _line_pitch(pages))
                if isinstance(target, (int, float)) else 0)
        out[kind] = {"fill": fill, "rows": max(0, rows),
                     "chars": sum(len(re.sub(r"\s", "", page.get_text())) for page in pages)}
    return out


def _load_structure(root):
    """Load the active paper profile; malformed files are ignored here.

    `lib.paper_profile.active_profile` applies the same frontend-selection
    precedence as the server, so switching templates updates page policy even
    before ⑨ rewrites a stale `paper/structure.json`. Legacy workspaces have
    neither file and keep the old policy.
    """
    from lib.paper_profile import active_profile
    data = active_profile(root)
    return data or None


def policy_path(root):
    """Resolve the publication policy from the active paper structure.

    Templates declare ``publication`` in ``structure.default.json``; the
    generated ``paper/structure.json`` carries it into the run.  Legacy CUMCM
    workspaces keep ``config/publication.json``.
    """
    root = Path(root)
    structure = _load_structure(root) or {}
    if not structure:
        try:
            profile = json.loads((root / "runtime/effective_profile.json")
                                 .read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            profile = {}
        if isinstance(profile, dict):
            structure = profile
    rel = str(structure.get("publication") or "").strip()
    if rel:
        candidate = Path(rel)
        if not candidate.is_absolute():
            candidate = root / candidate
        if candidate.is_file():
            return candidate
    return root / "config/publication.json"


def load_policy(root):
    path = policy_path(root)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.as_posix()} 必须是对象")
    return data


def effective_policy(root, policy):
    """Apply role-plan overrides to the publication policy (P1: markers/kinds)."""
    structure = _load_structure(root)
    if not structure:
        return policy
    out = dict(policy)
    kinds = structure.get("page_kinds")
    if isinstance(kinds, dict):
        out["require_appendix"] = bool(policy.get("require_appendix")) and "appendix" in kinds
        groups = []
        for group in policy.get("max_group_pages") or []:
            kept = [k for k in group.get("kinds", []) if k in kinds]
            if kept:
                groups.append({**group, "kinds": kept})
        out["max_group_pages"] = groups
        for key in ("max_kind_pages", "min_kind_fill", "min_kind_chars"):
            value = policy.get(key)
            if isinstance(value, dict):
                out[key] = {k: v for k, v in value.items() if k in kinds}
    markers = structure.get("page_markers")
    if isinstance(markers, dict):
        out["kind_start_markers"] = {k: list(v) for k, v in markers.items()}
    return out


def inspect(root):
    root = Path(root).resolve()
    result = {"schema_version": 1, "status": "UNVERIFIED", "issues": [], "warnings": [],
              "prose_issues": [], "kind_fills": {}}
    try:
        import pymupdf as fitz
        mapping_path = path_in(root, "paper/page-map.json")
        pdf_path = path_in(root, "paper/main.pdf")
        if not mapping_path.is_file():
            result["status"] = "NEEDS_INPUT"
            result["issues"].append("缺少 paper/page-map.json；请先运行 publication prepare 或 map 绑定物理页范围")
            return result
        if not pdf_path.is_file():
            result["status"] = "NEEDS_INPUT"
            result["issues"].append("缺少 paper/main.pdf；请先编译论文")
            return result
        policy = effective_policy(root, load_policy(root))
        mapping = json.loads(mapping_path.read_text(encoding="utf-8-sig"))
        pdf_hash = sha(pdf_path)
        if mapping.get("pdf_sha256") != pdf_hash:
            raise ValueError("页面映射未绑定当前PDF；编译后需重新核对物理页范围")
        structure = _load_structure(root)
        if structure and structure.get("structure_sha256") and mapping.get("structure_sha256") \
                and mapping["structure_sha256"] != structure["structure_sha256"]:
            raise ValueError("页面映射未绑定当前结构；改结构/顺序后需重新 map")
        with fitz.open(pdf_path) as pdf:
            count = classify(len(pdf), mapping, policy)
            result.update(count)
            # 边界页归属（见 `boundary_page_issues`）：`classify` 只信声明的区间，
            # 看不出"某一页物理上横跨两个类别"。这一条就是来堵那个口子的。
            result["issues"].extend(boundary_page_issues(pdf, mapping, policy))
            result["warnings"].extend(boundary_marker_warnings(pdf, mapping, policy))
            result["issues"].extend(header_metadata_issues(root, pdf, mapping, policy))
            result["issues"].extend(duplicate_caption_issues(pdf, mapping))
            result["issues"].extend(_task_document_page_issues(root, pdf, mapping))
            # 「写满那一页」的机械判据：
            # 字符数下限不能反映版心填充：阈值可能落在坏样本之下，而且 warning
            # 在本仓库里不被消费 —— `_manual_checks` 与 `_mechanical_floor` 都只看
            # `issues`。所以直接量**版心填充率**，分两档：
            #   < hard     ⇒ 进 `issues`，`lib/web/server.py::_mechanical_floor` 会判死；它据
            #                `prose_issues` 把回退目标由 ⑭排版改指 ⑨论文撰写（摘要文字只有 ⑨ 能改）
            #   [hard, target) ⇒ 只出 warning（差一点就别把小时级的链拖回去）
            _fills = kind_fills(pdf, mapping, policy)
            result["kind_fills"] = _fills          # 量出来的数就摆在这儿，省得人再去数
            # 公式净空的**几何判据**：
            # 量的是"编号公式块底 → 紧随其后正文行顶"的距离；本稿正常档 11.7–19.0pt、式(8) 是 −8.36pt。
            # 必须在 `with fitz.open(...)` **块内**算（pdf 出块就 close 了，否则报 "document closed"）。
            # **不**打 `prose_issues`：这不是措辞问题，改法是排版层的（换 `gather`/改末行）⇒
            # 按 `_mechanical_floor` 的路由判给 ⑭排版与版式，正是改 (14) 的那一方。
            # 判据零误报（本稿正文命中 1 条、附录 0 条；靠右边的 `(N)` 认公式块，不会把表格/代码行算进来）。
            _clearance = formula_clearance_issues(pdf)
            for _kind, _info in _fills.items():
                _rule = policy["min_kind_fill"][_kind]
                _target, _hard = _rule.get("target"), _rule.get("hard")
                if not isinstance(_target, (int, float)) or _info["fill"] >= _target:
                    continue
                _msg = (f"{_kind} 只填满版心的 {_info['fill']:.1%}（目标 ≥{_target:.0%}，"
                        f"现在 {_info['chars']} 个非空白字符"
                        + (f"，约需再补 {_info['rows']} 行" if _info["rows"] else "") +
                        "）—— 写满的办法是**加实质内容**（每问的方法要点、结论数字、"
                        "检验与灵敏度各写足），不是放大字号/加行距")
                if isinstance(_hard, (int, float)) and _info["fill"] < _hard:
                    _msg += f"；低于 {_hard:.0%} 属必须返修"
                    result["issues"].append(_msg)
                    result["prose_issues"].append(_msg)   # ← 文字层面的缺陷，归 ⑨
                else:
                    result["warnings"].append(_msg)
            # 字符数下限：只在**量不出填充率**的 kind 上兜底（量得出时上面那条更准，不重复报）
            _floors = policy.get("min_kind_chars")
            if isinstance(_floors, dict):
                _spans = {s.get("kind"): (s.get("first"), s.get("last"))
                          for s in (mapping.get("spans") or [])}
                for _kind, _floor in _floors.items():
                    if _kind in _fills or _kind not in _spans or type(_floor) is not int or _floor <= 0:
                        continue
                    _a, _b = _spans[_kind]
                    _chars = sum(len(re.sub(r"\s", "", pdf[i - 1].get_text()))
                                 for i in range(int(_a), min(int(_b), len(pdf)) + 1))
                    if _chars < _floor:
                        result["warnings"].append(
                            f"{_kind} 只有 {_chars} 个非空白字符，低于下限 {_floor}"
                            f"（配置 config/publication.json:min_kind_chars）—— 写满的办法是**加实质内容**"
                            "（每问的结论数字、方法要点、检验与灵敏度各写足），不是放大字号/加行距")
            for n, page in enumerate(pdf, 1):
                if policy.get("paper_size_mm"):
                    expected = policy["paper_size_mm"]
                    if (abs(page.rect.width * 25.4 / 72 - expected[0]) > A4_TOLERANCE_MM or
                            abs(page.rect.height * 25.4 / 72 - expected[1]) > A4_TOLERANCE_MM):
                        result["issues"].append(f"第{n}页不是规范要求的A4纸面")
                for block in page.get_text("blocks"):
                    if block[0] < -1 or block[1] < -1 or block[2] > page.rect.width + 1 or block[3] > page.rect.height + 1:
                        result["issues"].append(f"第{n}页存在超出纸面的内容，需检查裁切")
                        break
        result["pdf_bytes"] = pdf_path.stat().st_size
        if "max_pdf_bytes" in policy:
            maximum = policy["max_pdf_bytes"]
            if type(maximum) is not int or maximum <= 0:
                raise ValueError("PDF大小上限配置无效")
            if result["pdf_bytes"] > maximum:
                result["issues"].append("PDF文件大小超过提交上限；应优化图片编码，保留文字和核心证据")
        if count["over_limit"]:
            result["issues"].append(f"计页内容{count['counted_pages']}页，上限{count['limit']}页；超出{count['over_limit']}页")
        elif count["above_target"]:
            result["warnings"].append("已超过初稿目标，仍在正式上限内；保留排版余量")
        if count.get("below_min"):
            result["warnings"].append(
                f"正文 {count['counted_pages']} 页，低于 {count['min_pages']} 页 —— "
                "篇幅不足**无法靠压缩弥补**（超了可以压，少了是真少），宁可写满不要留白。"
                "检查：每问的建模过程/求解细节/结果分析是否写足、图是否够、对照与检验是否只在附录")
        result["formula_hints"] = formula_hints(root)
        result["style_hints"] = style_hints(root)
        if result["style_hints"]:
            # 只提示、不进 issues：指引句与加粗都是**论文措辞**层面的活；硬性写作规则由
            # prose_lint 在 U5 write 门禁中检查，这里只保留主观提示。
            result["warnings"].append(
                f"文字层提示 {len(result['style_hints'])} 条（纯指引句 / 结果型加粗）；"
                "硬性写作规则见 U5 prose_lint，其余逐条按 skills/_references/writing_craft.md 处理")
        # 公式复核也是**文字/阅读**层面的活：逐条读公式、翻到物理页核对、再签这份记录。
        # 只有 ⑨ 做得了（⑭ 既不能读公式语义、也无权重签），故一并打 `prose_issues` 标记 ——
        # 否则它被判给 ⑭排版 ⇒ ⑭ 下一轮照样报同一条 ⇒ `_mechanical_floor` 死循环。
        _formula = formula_review_issues(root, result["formula_hints"], pdf_hash, total_pages=count["total_pages"])
        _zh_abs = chinese_abstract_binding_issues(root)
        result["issues"].extend(_formula)
        result["prose_issues"].extend(_formula)
        result["issues"].extend(_zh_abs)
        result["prose_issues"].extend(_zh_abs)
        result["issues"].extend(_clearance)      # 几何净空（见上面 with 块内的说明）
        result["rule_basis"] = policy["rule_basis"]
        result["pdf_sha256"] = pdf_hash
        result["status"] = "FAIL" if result["issues"] else "PASS"
    except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        result["issues"].append(f"篇幅验收未完成: {exc}")
    return result


def audit(root, detail=False):
    """默认返回**问题清单**（谁拦门禁就看它）；`detail=True` 返回完整报告。

    需要 detail 的是 `lib/web/server.py::_mechanical_floor` —— 它得看 `prose_issues` 才知道这批问题
    该判给 ⑨（能改文字）还是 ⑭（只能改版式）。其余调用点（人工认证的 `_manual_checks`、
    各阶段自查）继续拿字符串清单，行为不变。
    """
    result = inspect(root)
    return result if detail else result["issues"]


def bind_map(root, spec):
    """An explicit author attestation after checking physical page boundaries."""
    root = Path(root).resolve()
    import pymupdf as fitz
    pdf = root / "paper/main.pdf"
    data = dict(spec) if isinstance(spec, dict) else json.loads(Path(spec).read_text(encoding="utf-8-sig"))
    policy = effective_policy(root, load_policy(root))
    with fitz.open(pdf) as document:
        classify(len(document), data, policy)
        # 边界页归属也在这里拦：**不诚实的映射根本绑不上盘**（见 `boundary_page_issues`）。
        # 只放进 inspect 的话，一份"整页判给后一类"的映射照样能绑上、照样显示 30 页 PASS。
        boundary = (boundary_page_issues(document, data, policy)
                    + _task_document_page_issues(root, document, data))
        if boundary:
            raise ValueError("；".join(boundary))
    data["pdf_sha256"] = sha(pdf)
    structure = _load_structure(root)
    if structure and structure.get("structure_sha256"):
        data["structure_sha256"] = structure["structure_sha256"]
    write_json(root / "paper/page-map.json", data)


def _parse_page_spec(spec: str | None, total_pages: int) -> list[int]:
    """Parse 1-based comma/range page spec (e.g. '1,3-5') into sorted unique page numbers."""
    if total_pages <= 0:
        raise ValueError("PDF 页数必须为正整数")
    if spec is None or not str(spec).strip():
        return list(range(1, total_pages + 1))
    selected: set[int] = set()
    for part in str(spec).split(","):
        token = part.strip()
        if not token:
            raise ValueError(f"无效的页码片段：{spec!r}")
        if "-" in token:
            pieces = token.split("-", 1)
            try:
                start = int(pieces[0].strip())
                end = int(pieces[1].strip())
            except ValueError as exc:
                raise ValueError(f"无效的页码范围：{token!r}") from exc
            if start < 1 or end < start or end > total_pages:
                raise ValueError(f"页码范围越界：{token!r}（总页数 {total_pages}）")
            selected.update(range(start, end + 1))
        else:
            try:
                pno = int(token)
            except ValueError as exc:
                raise ValueError(f"无效的页码：{token!r}") from exc
            if pno < 1 or pno > total_pages:
                raise ValueError(f"页码越界：{pno}（总页数 {total_pages}）")
            selected.add(pno)
    return sorted(selected)


def render_pdf_pages(
    pdf_path: str | Path,
    out_dir: str | Path,
    *,
    dpi: int = 160,
    prefix: str = "page",
    pages: str | None = None,
) -> dict:
    """Render PDF pages to PNG using PyMuPDF (replaces external pdftoppm)."""
    pdf = Path(pdf_path)
    if not pdf.is_file():
        raise FileNotFoundError(f"PDF 不存在：{pdf}")
    if int(dpi) <= 0:
        raise ValueError(f"dpi 必须为正整数，实际：{dpi}")
    import pymupdf as fitz

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with fitz.open(str(pdf)) as document:
        total_pages = len(document)
        target_pages = _parse_page_spec(pages, total_pages)
        for pno in target_pages:
            page = document[pno - 1]
            pix = page.get_pixmap(dpi=int(dpi), alpha=False)
            dest = out / f"{prefix}-{pno:03d}.png"
            pix.save(str(dest))
            written.append(dest)
    return {
        "pdf": str(pdf),
        "sha256": sha(pdf),
        "total_pages": total_pages,
        "rendered_pages": target_pages,
        "dpi": int(dpi),
        "out_dir": str(out),
        "files": [str(p) for p in written],
    }
