# -*- coding: utf-8 -*-
"""Ordered, level-aware heading and structure checks for MCM/ICM English papers.

Replaces the unordered set-membership `_role_heading_problems` behavior for MCM:
  - parses `(level, title, lineno)` with level 1=section, 2=subsection, 3=subsubsection;
  - validates model task sections against `paper/outline.json` (or a non-generic minimum without outline);
  - validates Evaluation subsections, Sensitivity placement, deliverable documents (anchors, page placement,
    zero equations, no residual Memo when not requested) and Paper Title consistency.
"""
from __future__ import annotations

import re
from pathlib import Path

from lib.paper_structure.outline import (
    RECIPES,
    get_model_chapters,
    is_generic_model_section,
    is_generic_subsection,
    is_generic_title,
    is_mcm_root,
    load_outline,
    load_structure_for_root,
    normalize_heading,
    recipe_matches,
    uses_thematic_chapters,
)
from lib.utils.tex import (
    extract_balanced_braces as _balanced,
    strip_tex_comments as _strip_comments,
)

_BS = chr(92)
_H_RE = re.compile(
    _BS + _BS + r"(section|subsection|subsubsection|subsubsubsection|paragraph)\*?\s*\{"
)
_LEVEL_MAP = {"section": 1, "subsection": 2, "subsubsection": 3, "subsubsubsection": 4, "paragraph": 4}

_MATH_ENV_RE = re.compile(
    _BS + _BS + r"begin\{(?:equation|align|gather|multline|flalign|eqnarray)\*?\}"
)
_PLACEHOLDER_RE = re.compile(r"<[^<>\n]{2,60}>")
_STANDALONE_LAYOUT_DIRECTIVE_RE = re.compile(
    r"\\(?:clearpage|cleardoublepage|newpage|FloatBarrier|BodyStart)\b"
    r"|\\(?:pagebreak|nopagebreak)(?:\s*\[[^\]]*\])?"
    r"|\\(?:vspace\*?|thispagestyle)\s*\{[^{}]*\}"
)
_EVAL_MODIFIERS = frozenset({
    "and", "the", "of", "for", "with", "in", "on", "to", "a", "an",
    "further", "model", "models", "our", "key", "main", "general", "overall", "brief",
})


def _strip_layout_directives(text: str) -> str:
    """Remove standalone pagination/layout directives before checking for orphan unsectioned prose."""
    return _STANDALONE_LAYOUT_DIRECTIVE_RE.sub("", text).strip()


def _eval_stem(word: str) -> str:
    if len(word) >= 5 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


_EVAL_SYNONYMS: dict[str, set[str]] = {
    "limitation": {"limitation", "weakness", "drawback", "shortcoming"},
    "weakness": {"limitation", "weakness", "drawback", "shortcoming"},
    "discussion": {"discussion", "conclusion", "extension", "future"},
    "conclusion": {"discussion", "conclusion", "extension", "future"},
}


def _eval_subsection_matches(cand_norm: str, want_norm: str) -> bool:
    """Match evaluation subsections by substantive heading stems & synonyms (Weaknesses <-> Limitations)."""
    if not want_norm:
        return True
    if cand_norm == want_norm or want_norm in cand_norm:
        return True
    raw_want = re.findall(r"[a-z]+", want_norm)
    want_tokens = [w for w in raw_want if w not in _EVAL_MODIFIERS] or raw_want
    want_stems = {_eval_stem(w) for w in want_tokens}
    cand_stems = {_eval_stem(w) for w in re.findall(r"[a-z]+", cand_norm)}
    if not want_stems:
        return False
    if want_stems <= cand_stems or any(st in cand_norm for st in want_stems):
        return True
    for st in want_stems:
        alts = _EVAL_SYNONYMS.get(st)
        if alts and (alts & cand_stems or any(alt in cand_norm for alt in alts)):
            return True
    return False


def _read_clean(path: Path) -> str:
    try:
        return _strip_comments(path.read_text(encoding="utf-8-sig", errors="replace"))
    except OSError:
        return ""


def parse_headings_ordered(text: str) -> list[dict]:
    """Return list of {level, starred, title, line, pos}."""
    out = []
    for m in _H_RE.finditer(text):
        env = m.group(1)
        # subsubsubsection or paragraph treated as level 4 (forbidden)
        kind = env
        tail = text[m.end():]
        # Detect if original had \section* (star between } and { is inside m before '{', check raw slice)
        raw_prefix = text[m.start():m.end()]
        starred = "*" in raw_prefix.split("{", 1)[0]
        title, _ = _balanced(text, m.end())
        line = text.count("\n", 0, m.start()) + 1
        out.append({
            "level": _LEVEL_MAP[kind],
            "kind": kind,
            "starred": starred,
            "title": title.strip(),
            "line": line,
            "pos": m.start(),
        })
    return out


def _section_chunks(text: str) -> list[dict]:
    """Split text into top-level \\section blocks; returns [{'title':..., 'body':..., 'line':..., 'pos':...}]."""
    heads = [h for h in parse_headings_ordered(text) if h["kind"] == "section"]
    chunks = []
    if not heads:
        return [{"title": None, "body": text, "line": 1}] if _strip_layout_directives(text) else []
    if _strip_layout_directives(text[:heads[0]["pos"]]):
        chunks.append({"title": None, "body": text[:heads[0]["pos"]], "line": 1})
    for i, h in enumerate(heads):
        start = text.find("{", h["pos"])
        _, end_after_brace = _balanced(text, start + 1) if start >= 0 else (h["title"], h["pos"] + 10)
        end = heads[i + 1]["pos"] if i + 1 < len(heads) else len(text)
        chunks.append({
            "title": h["title"], "body": text[end_after_brace:end],
            "line": h["line"], "pos": h["pos"],
        })
    return chunks


def _subsection_chunks(body_text: str) -> list[tuple[str, int, str, bool]]:
    """Return [(title, line_rel, sub_body_content_only, starred), ...] for \\subsection in body_text."""
    subs = [h for h in parse_headings_ordered(body_text) if h["kind"] == "subsection"]
    res = []
    for i, h in enumerate(subs):
        start = body_text.find("{", h["pos"])
        _, end_after_brace = _balanced(body_text, start + 1) if start >= 0 else (h["title"], h["pos"] + 10)
        end = subs[i + 1]["pos"] if i + 1 < len(subs) else len(body_text)
        res.append((h["title"], h["line"], body_text[end_after_brace:end], h["starred"]))
    return res


def _has_placeholder(text: str) -> bool:
    return bool(_PLACEHOLDER_RE.search(text))


def _check_titles_for_level(text: str, relname: str, allow_no_level1: bool = False) -> list[str]:
    issues = []
    for h in parse_headings_ordered(text):
        if h["level"] >= 4:
            issues.append(
                f"{relname}:{h['line']} [MCM-S-03] 出现四级编号/嵌套标题命令 \\{h['kind']}「{h['title']}」——"
                "最多使用三级标题 \\section → \\subsection → \\subsubsection，禁止四级编号层级"
            )
    # Level-skipping check: subsection before first section when file is expected to start with \section
    if not allow_no_level1:
        for h in parse_headings_ordered(text):
            if h["kind"] == "subsection":
                before = text[:h["pos"]]
                if not re.search(r"\\section\*?\s*\{", before):
                    issues.append(f"{relname}:{h['line']} [MCM-S-03] 在顶层 \\section 之前直接出现 \\subsection")
                break
    return issues


def mcm_role_heading_problems(root: Path | str, data: dict | None = None, include_outline_gates: bool = True) -> list[str]:
    root = Path(root)
    st = load_structure_for_root(root)
    data = data or st
    roles_cfg = _load_roles_cfg(root, data)
    roles = roles_cfg.get("roles") or {}

    # Run only for MCM template (never APMCM or CUMCM)
    from lib.paper_profile import normalize_template_id
    tpl = normalize_template_id(data.get("template") or st.get("template") or roles_cfg.get("template"))
    if tpl != "mcm" and normalize_template_id(roles_cfg.get("template")) != "mcm":
        return []

    issues: list[str] = []
    from lib.validators.placeholders import scan_files

    paper_dir = root / "paper"
    disabled_set = set(data.get("disabled") or st.get("disabled") or [])
    raw_active = data.get("files") if isinstance(data.get("files"), list) else st.get("files")
    active_files = (
        {str(f).replace("\\", "/") for f in raw_active if isinstance(f, str) and f}
        if isinstance(raw_active, list) and raw_active
        else set()
    )
    disabled_rels: set[str] = set()
    for rid in disabled_set:
        spec = roles.get(rid) if isinstance(roles.get(rid), dict) else {}
        for key in ("file", "block", "wrapper_block"):
            rel = spec.get(key)
            if isinstance(rel, str) and rel:
                disabled_rels.add(rel.replace("\\", "/"))
        if rid == "letter":
            disabled_rels.update({"sections/6_letter.tex", "sections/6_deliverable.tex"})
        elif rid == "notations":
            disabled_rels.add("sections/3_notations.tex")
        elif rid == "sensitivity":
            disabled_rels.add("sections/5_sensitivity.tex")
        elif rid == "appendix":
            disabled_rels.add("sections/A1_appendix.tex")
    if data.get("deliverable_documents") or st.get("deliverable_documents"):
        disabled_rels.update({"sections/6_letter.tex", "sections/6_deliverable.tex"})

    scan_targets: list[Path] = []
    if paper_dir.is_dir():
        for sub in ("sections", "blocks"):
            sub_dir = paper_dir / sub
            if not sub_dir.is_dir():
                continue
            for p in sorted(sub_dir.glob("*.tex")):
                rel_paper = f"{sub}/{p.name}"
                if rel_paper in disabled_rels and rel_paper not in active_files:
                    continue
                if sub == "sections" and active_files and rel_paper not in active_files:
                    continue
                scan_targets.append(p)
    for extra in ("main.tex", "references.tex"):
        if (paper_dir / extra).is_file():
            scan_targets.append(paper_dir / extra)
    for rel, line, token in scan_files(scan_targets, root):
        issues.append(f"{rel}:{line} [MCM-S-11] 模板占位符未替换：{token} —— 所有 <...> 占位文本必须改写为本题真实内容")
    outline = load_outline(root)
    order = list(data.get("order") or data.get("enabled") or [])
    enabled = list(data.get("enabled") or order)

    if include_outline_gates:
        # ---- 1. Title consistency (G-10) ----
        title_tex = _read_clean(root / "paper/blocks/title.tex")
        m_title = re.search(_BS + _BS + r"papertitle\s*\{", title_tex)
        chosen_title_tex = ""
        if m_title:
            chosen_title_tex, _ = _balanced(title_tex, m_title.end())
        if not chosen_title_tex.strip() or chosen_title_tex.strip().startswith("<") or chosen_title_tex.strip().lower() == "paper title":
            issues.append(
                "paper/blocks/title.tex: [MCM-O-02] \\papertitle{} 为空或仍为 <Paper Title> 占位符；"
                "请按 outline.chosen_title 填写具体标题"
            )
        elif outline and outline.get("chosen_title") and not _has_placeholder(title_tex):
            if normalize_heading(chosen_title_tex) != normalize_heading(outline["chosen_title"]):
                issues.append(
                    f"paper/blocks/title.tex: [MCM-S-01] \\papertitle「{chosen_title_tex.strip()}」与 "
                    f"outline.chosen_title「{outline['chosen_title']}」不一致"
                )


    # ---- 2. Model sections (task sections) ----
    task_files = list(data.get("task_files") or [])
    if not task_files:
        task_files = sorted(
            str(p.relative_to(root)).replace("\\", "/").replace("paper/", "")
            for p in (root / "paper/sections").glob("4_model*.tex")
        ) if (root / "paper/sections").is_dir() else []
        task_files = [t if t.startswith("sections/") else f"sections/{Path(t).name}" for t in task_files]
        if "sections/4_model.tex" not in task_files and not task_files:
            task_files = ["sections/4_model.tex"]

    # Collect concatenated model text in task_files order, but skip non-existent files
    model_parts = []
    for rel in task_files:
        p = root / "paper" / rel
        if p.is_file():
            model_parts.append((rel, _read_clean(p)))
    combined_model = "\n\n".join(t for _, t in model_parts if t.strip())

    if not combined_model.strip() and "model" in enabled:
        issues.append("model 角色对应的 5_problem / 4_model 文件为空或缺失")
    else:
        for rel, t in model_parts:
            if t.strip() and not _has_placeholder(t):
                issues.extend(_check_titles_for_level(t, rel))

        # Parse model sections across all model files in order
        parsed_blocks: list[dict] = []
        for rel, t in model_parts:
            for ch in _section_chunks(t):
                if ch["title"] is not None:
                    parsed_blocks.append({
                        "file": rel, "title": ch["title"], "body": ch["body"], "line": ch["line"],
                        "subs": _subsection_chunks(ch["body"]),
                    })
                elif ch["body"].strip():
                    # Text before first \section in a model file (unsectioned content) -> check if generic headings exist
                    parsed_blocks.append({"file": rel, "title": None, "body": ch["body"], "line": 1, "subs": []})

        outline_chapters = get_model_chapters(outline)
        is_thematic = uses_thematic_chapters(outline)

        # Any un-sectioned model blocks when outline has chapters/tasks -> flag
        if outline_chapters and any(
            b["title"] is None and _strip_layout_directives(b["body"]) and not b["subs"]
            for b in parsed_blocks
        ):
            issues.append(
                "paper/sections/4_model*.tex: [MCM-S-02] 模型章存在未归入任何 \\section{...} 的正文；"
                "每个主题模型章/任务必须是一个独立的 \\section"
            )

        # Check banned generic subsubsection/heading names anywhere in model files (report line numbers)
        for rel, t in model_parts:
            for h in parse_headings_ordered(t):
                if is_generic_subsection(h["title"]):
                    issues.append(
                        f"{rel}:{h['line']} [MCM-S-04] generic heading：模板通用工序占位小节名「{h['title']}」禁止作为固定模板标题；"
                        "请按 outline 的领域子节标题改写"
                    )
                if h["level"] == 1 and is_generic_model_section(h["title"]):
                    issues.append(
                        f"{rel}:{h['line']} [MCM-S-04] generic heading：模型顶层标题「{h['title']}」不含具体模型/对象信息"
                    )

        if outline_chapters:
            tasks = outline_chapters
            named_blocks = [b for b in parsed_blocks if b["title"] is not None]
            expected_titles = [str(t.get("section_title") or "").strip() for t in tasks]
            actual_titles = [b["title"] for b in named_blocks]
            label_kind = "model_chapters" if is_thematic else "tasks"
            if len(actual_titles) != len(expected_titles):
                issues.append(
                    f"model \\section 数量为 {len(actual_titles)}，与 outline.{label_kind} 的 {len(expected_titles)} 个章节不一致"
                    f"（实际：{actual_titles}）"
                )
            for idx, t in enumerate(tasks):
                want = str(t.get("section_title") or "").strip()
                if idx >= len(named_blocks):
                    break
                blk = named_blocks[idx]
                unit_tag = str(t.get("id") or f"Chapter {idx+1}") if is_thematic else f"Task {idx+1}"
                if normalize_heading(blk["title"]) != normalize_heading(want):
                    issues.append(
                        f"{blk['file']}:{blk['line']} [MCM-S-02] {unit_tag} 标题「{blk['title']}」与 "
                        f"outline.section_title「{want}」不一致"
                    )
                want_subs = [str(s).strip() for s in (t.get("subsections") or []) if str(s).strip()]
                got_subs = [s[0] for s in blk["subs"]]
                if want_subs:
                    if [normalize_heading(s) for s in got_subs] != [normalize_heading(s) for s in want_subs]:
                        if not _has_placeholder(blk["body"]):
                            issues.append(
                                f"{blk['file']} [MCM-S-04] {unit_tag} 的子节序列与 outline.subsections 不一致：\n"
                                f"    实际：{got_subs}\n    期望：{want_subs}"
                            )
                # Substantive prose + math/evidence anchor floor (prevents hollow 1-sentence stubs)
                prose_chars = re.sub(_BS + _BS + r"[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", " ", blk["body"])
                prose_chars = re.sub(r"\$[^$]*\$", " ", prose_chars)
                if not _has_placeholder(blk["body"]):
                    if len(prose_chars.strip()) < 120:
                        issues.append(
                            f"{blk['file']}:{blk['line']} [MCM-S-05] {unit_tag}「{blk['title']}」正文过于单薄（仅 {len(prose_chars.strip())} 字符，需至少包含模型机制、数学表达与量化解读）"
                        )
                    else:
                        has_anchor = bool(
                            _MATH_ENV_RE.search(blk["body"])
                            or re.search(r"\$[^$]+\$", blk["body"])
                            or re.search(r"\\(?:paperfigure|paperfigurepair|threelinetable|notedtable|ResultValue|begin\{table\}|includegraphics|cite|ref|cref|eqref)\b", blk["body"])
                            or re.search(r"\d+(?:\.\d+)?\s*(?:\\%|%|kg|km|m|s|h|days?|years?|USD|CNY|\$)", blk["body"], re.I)
                        )
                        if not has_anchor:
                            issues.append(
                                f"{blk['file']}:{blk['line']} [MCM-S-05] {unit_tag}「{blk['title']}」缺少数学公式、图表、文献或带单位量化结果锚点"
                            )
                # data_owner consistency
                if not t.get("data_owner"):
                    for st_t, s_ln, _, _ in blk["subs"]:
                        sn = normalize_heading(st_t)
                        if "data collection and preprocessing" in sn or sn.startswith("data preprocessing"):
                            issues.append(
                                f"{blk['file']}:{s_ln} [MCM-S-06] {unit_tag} 的 data_owner=false，却包含数据预处理小节「{st_t}」"
                            )
        else:
            # Without outline: still reject template generic headings and unsectioned Task 1 missing (already reported generic above)
            # Phase 0 requirement: model must have at least Task 1 heading when model enabled and non-placeholder
            has_task_label = any(
                re.match(r"^\s*(?:task|problem)\s*1\b", h["title"], re.I) or re.match(r"^\s*task\s*1\b", normalize_heading(h["title"]))
                for h in parse_headings_ordered(combined_model)
            ) or bool(outline is None and not re.search(r"<[^>]+>", combined_model) and not parsed_blocks)
            if outline is None and not _has_placeholder(combined_model):
                top_or_sub_heads = parse_headings_ordered(combined_model)
                if not top_or_sub_heads:
                    issues.append("paper/sections/4_model.tex: 缺少模型小节标题")

    # ---- 3. Evaluation subsections (G-05) ----
    ev_rel = "sections/5_evaluation.tex"
    ev_path = root / "paper" / ev_rel
    if "evaluation" in enabled and ev_path.is_file():
        ev_text = _read_clean(ev_path)
        for rel_issue in _check_titles_for_level(ev_text, ev_rel):
            issues.append(rel_issue)
        want_ev = ["Strengths", "Limitations", "Further Discussion"]
        want_ev_title = "Model Evaluation and Further Discussion"
        has_custom_ev_title = False
        if outline and isinstance(outline.get("evaluation"), dict):
            want_ev = list(outline["evaluation"].get("required_subsections") or want_ev)
            raw_ev_title = str(outline["evaluation"].get("section_title") or "").strip()
            if raw_ev_title:
                want_ev_title = raw_ev_title
                has_custom_ev_title = True

        if not _has_placeholder(ev_text):
            ev_heads = parse_headings_ordered(ev_text)
            sec_titles = [normalize_heading(h["title"]) for h in ev_heads if h["kind"] == "section"]
            allowed_ev_titles = (
                [normalize_heading(want_ev_title)]
                if has_custom_ev_title
                else [
                    normalize_heading("Model Evaluation and Further Discussion"),
                    normalize_heading("Model Evaluation and Conclusions"),
                    normalize_heading("Strengths and Limitations"),
                    normalize_heading("Strengths and Weaknesses"),
                    normalize_heading("Evaluation of the Model"),
                ]
            )
            if want_ev_title and not any(allowed in st for allowed in allowed_ev_titles for st in sec_titles):
                issues.append(
                    f"{ev_rel}: [MCM-S-07] 缺顶层标题 \\section{{{want_ev_title}}}"
                    "（或未在 outline.evaluation.section_title 中同步声明）"
                )
            subs_got = [h["title"] for h in ev_heads if h["kind"] == "subsection"]
            subs_got_n = [normalize_heading(s) for s in subs_got]
            missing_subs = []
            pos = 0
            for w in want_ev:
                wn = normalize_heading(w)
                found_idx = None
                for scan in range(pos, len(subs_got_n)):
                    if _eval_subsection_matches(subs_got_n[scan], wn):
                        found_idx = scan
                        break
                if found_idx is not None:
                    pos = found_idx + 1
                else:
                    missing_subs.append(w)
            if missing_subs:
                issues.append(
                    f"{ev_rel}: [MCM-S-07] 缺少必需评价子节：{missing_subs}（必须包含 Strengths / Limitations / Further Discussion）"
                )

    # ---- 4. Sensitivity section ----
    sens_placement = str(((outline or {}).get("sensitivity") or {}).get("placement") or "separate_section")
    sens_rel = "sections/5_sensitivity.tex"
    sens_path = root / "paper" / sens_rel
    if sens_placement == "separate_section" and ("sensitivity" in enabled or outline):
        if not sens_path.is_file():
            if "sensitivity" in enabled:
                issues.append(f"缺独立敏感性章节文件 {sens_rel}（outline.sensitivity.placement=separate_section）")
        else:
            st_text = _read_clean(sens_path)
            if not _has_placeholder(st_text):
                issues.extend(_check_titles_for_level(st_text, sens_rel))
                sec_h = [h for h in parse_headings_ordered(st_text) if h["kind"] == "section"]
                if not sec_h:
                    issues.append(f"{sens_rel}: [MCM-S-08] 作为独立 section 时必须包含顶层 \\section{{...}} 标题")

    # ---- 5. Deliverable documents (G-02, G-09) & Memo residual (G-01) ----
    reqs_docs = list((outline or {}).get("requested_documents") or [])
    if reqs_docs:
        # Verify order in structure inputs
        inps = list(data.get("inputs") or [])
        ev_i = next((i for i, v in enumerate(inps) if "5_evaluation" in str(v)), -1)
        ref_i = next((i for i, v in enumerate(inps) if "references" in str(v)), -1)
        for d in reqs_docs:
            did = str(d.get("id") or "").strip()
            f_rel = f"sections/6_doc_{did}.tex"
            f_path = root / "paper" / f_rel
            if not f_path.is_file():
                issues.append(f"缺交付文书文件 {f_rel}（requested_documents id={did}）")
                continue
            dtext = _read_clean(f_path)
            rel_inp = f"sections/6_doc_{did}"
            d_i = next((i for i, v in enumerate(inps) if str(v).replace(".tex", "") == rel_inp), -1)
            if d_i < 0:
                issues.append(f"交付文书 {did}（{f_rel}）未被 paper-structure.tex \\input 引用")
            elif (ev_i >= 0 and d_i < ev_i) or (ref_i >= 0 and d_i > ref_i):
                issues.append(f"{f_rel}: [MCM-S-10] 交付文书 {did} 顺序错误——必须位于 Evaluation 之后、References 之前")

            # Anchors check
            has_start = (f"DocumentStart{{{did}}}" in dtext)
            has_end = (f"DocumentEnd{{{did}}}" in dtext)
            if not has_start or not has_end:
                issues.append(
                    f"{f_rel}: [MCM-S-09] 缺少锚点宏 \\DocumentStart{{{did}}} 或 \\DocumentEnd{{{did}}}（首尾必须成对出现）"
                )
            # Zero display math / formula check (runs even with placeholders if formula is present)
            if _MATH_ENV_RE.search(dtext) or re.search(_BS + _BS + r"\[", dtext) or "$$" in dtext:
                issues.append(f"{f_rel}: [MCM-O-05] 交付文书（memo/letter 等）正文不得包含公式环境或 $$ 公式")

            if not _has_placeholder(dtext):
                # Must not have a top-level numbered \section (should be \section* or unnumbered heading)
                for h in parse_headings_ordered(dtext):
                    if h["level"] >= 4:
                        issues.append(f"{f_rel}:{h['line']} 标题层级超过 3 级")
                # Zero inline formula check for memo/letter/brief/flyer/guidance (decision docs)
                if str(d.get("type") or "memo") in ("memo", "letter", "flyer", "guidance", "brief"):
                    dtext_no_currency = re.sub(r"(?<!\\)\\\$", "", dtext)
                    if re.search(r"\$[^$]+\$", dtext_no_currency):
                        issues.append(f"{f_rel}: [MCM-O-05] {d.get('type')} 文书正文不得包含 $...$ 数学公式，请用文字与数值陈述")
                # Audience check
                aud = str(d.get("audience") or "").strip()
                if aud and str(d.get("type") or "memo") in ("letter",):
                    pass
    else:
        # Not requested: ensure paper-structure.tex and section files have NO residual template Memo/Letter heading
        inps = list(data.get("inputs") or [])
        if any("6_letter" in str(x) or "6_deliverable" in str(x) or "6_doc_" in str(x) for x in inps):
            issues.append("题面未要求交付文书（requested_documents 为空），但 paper-structure.tex 仍引用 Memo/Letter 文件（Memo 残留）")
        # Scan other section files for leftover placeholder title "Memo / Letter to the Decision Maker"
        sec_dir = root / "paper/sections"
        if sec_dir.is_dir():
            for p in sorted(sec_dir.glob("*.tex")):
                if p.name.startswith("6_doc_"):
                    continue
                t = _read_clean(p)
                if "Memo / Letter to the Decision Maker" in t:
                    issues.append(f"{p.relative_to(root).as_posix()}: 题面未要求 Memo/Letter，但正文中残留占位标题“Memo / Letter to the Decision Maker”")

    return issues


def _load_roles_cfg(root: Path, data: dict) -> dict:
    import json
    base = Path(root)
    # Prefer repo templates/mcm/roles.json or local templates/mcm/roles.json
    for cand in (base / "templates/mcm/roles.json", Path(__file__).resolve().parents[2] / "templates/mcm/roles.json"):
        if cand.is_file():
            try:
                return json.loads(cand.read_text(encoding="utf-8-sig"))
            except Exception:
                pass
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    return {"template": data.get("template", "mcm"), "roles": roles}
