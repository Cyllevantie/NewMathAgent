# -*- coding: utf-8 -*-
"""Early post-compile PDF preflight for U5 (runs before Wave 2 and final publication gates).

Produces a structured report so references 1-page / Summary 1-page / memo anchor / anonymity
failures are caught immediately after compilation instead of surfacing for the first time
as cryptic publication ValueErrors.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.paper_structure.outline import (
    get_model_chapters,
    is_mcm_root,
    load_outline,
    load_structure_for_root,
    normalize_heading,
)

_CJK_RE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uf900-\ufaff]")
_PLACEHOLDER_RE = re.compile(r"<(?:Paper Title|Name|keyword[^>]*|Summary[^>]*|Model[^>]*|Outcome[^>]*|Audience[^>]*|Action-oriented[^>]*)[^>]*>")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
_IDENTITY_META_RE = re.compile(r"(?:university|college|school|institute|author|导师|大学|学院|学校|姓名)", re.I)

_FIG_MACRO_SPECS: dict[str, tuple[bool, int, tuple[int, ...]]] = {
    # macro: (has_optional_arg, total_required_args, 0-based indices of figure-stem args)
    "paperfigure": (True, 1, (0,)),
    "paperfigurehere": (True, 1, (0,)),
    "appfigure": (True, 1, (0,)),
    "paperfigurepair": (False, 6, (0, 3)),
    "paperfigurestack": (False, 6, (0, 3)),
    "paperfigurepairw": (False, 8, (1, 5)),
    "includegraphics": (True, 1, (0,)),
}
_FIG_MACRO_START_RE = re.compile(
    r"\\(" + "|".join(sorted(_FIG_MACRO_SPECS, key=len, reverse=True)) + r")(?![A-Za-z])"
)


def _strip_tex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def _read_balanced_group(text: str, pos: int, open_ch: str, close_ch: str) -> tuple[str, int] | None:
    n = len(text)
    while pos < n and text[pos].isspace():
        pos += 1
    if pos >= n or text[pos] != open_ch:
        return None
    depth = 0
    j = pos
    while j < n:
        ch = text[j]
        if ch == "\\":
            j += 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[pos + 1 : j], j + 1
        j += 1
    return None


def _extract_fig_stems(text: str) -> list[str]:
    clean = _strip_tex_comments(text)
    stems: list[str] = []
    for m in _FIG_MACRO_START_RE.finditer(clean):
        name = m.group(1)
        has_opt, needed, stem_indices = _FIG_MACRO_SPECS[name]
        pos = m.end()
        if has_opt:
            opt = _read_balanced_group(clean, pos, "[", "]")
            if opt is not None:
                _, pos = opt
        args: list[str] = []
        max_need = max(max(stem_indices) + 1, needed)
        for _ in range(max_need):
            grp = _read_balanced_group(clean, pos, "{", "}")
            if grp is None:
                break
            val, pos = grp
            args.append(val)
        for idx in stem_indices:
            if idx < len(args):
                stem = Path(args[idx].strip()).stem
                if stem:
                    stems.append(stem)
    return stems


def _load_p1_figure_ids(work_dir: Path) -> set[str]:
    p1: set[str] = set()
    plan_path = work_dir / "reports" / "FIGURE_PLAN.json"
    if plan_path.is_file():
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
            for item in (plan.get("figures") or []) if isinstance(plan, dict) else []:
                if not isinstance(item, dict):
                    continue
                fid = str(item.get("fig_id") or "").strip()
                kind = str(item.get("kind") or "").strip().lower()
                prio = str(item.get("priority") or "").strip().upper()
                if fid and (kind in ("first_figure", "roadmap", "mechanism") or prio == "P1"):
                    p1.add(fid)
        except (OSError, ValueError):
            pass
    return p1


def inspect_appendix_figure_placement(
    work_dir: Path | str,
    *,
    counted_pages: int | None = None,
    page_limit: int | None = None,
) -> dict:
    """Audit main vs appendix figure counts and flag misplaced appendix figures when body headroom exists."""
    base = Path(work_dir).resolve()
    sec_dir = base / "paper" / "sections"
    main_figs: list[str] = []
    app_figs: list[str] = []
    if sec_dir.is_dir():
        for tex in sorted(sec_dir.glob("*.tex")):
            if tex.name.lower() == "a1_materials.tex":
                continue
            text = tex.read_text(encoding="utf-8-sig", errors="replace")
            is_app_file = bool(re.match(r"^a\d+_appendix", tex.name, re.I) or "appendix" in tex.name.lower())
            if is_app_file:
                app_figs.extend(_extract_fig_stems(text))
            elif r"\appendix" in text:
                before, _, after = text.partition(r"\appendix")
                main_figs.extend(_extract_fig_stems(before))
                app_figs.extend(_extract_fig_stems(after))
            else:
                main_figs.extend(_extract_fig_stems(text))

    # APMCM A.1 Interactive Demo screenshot (fig_demo) legitimately lives in Appendix A.1.
    app_analysis_figs = [f for f in app_figs if f.lower() != "fig_demo"]
    p1_ids = _load_p1_figure_ids(base)
    misplaced_p1 = [
        f for f in app_analysis_figs
        if f in p1_ids or f.lower() == "fig_roadmap" or "mechanism" in f.lower() or "mech_" in f.lower()
    ]

    warnings: list[str] = []
    if misplaced_p1:
        warnings.append(
            f"[FIG-PLACE-01] 核心主图（总路线图/机理图/P1）{misplaced_p1} 被放入了附录；"
            "评委优先审阅正文，请立即迁回正文对应章节（窄图可用 \\paperfigurepair 并排）"
        )

    headroom = (page_limit - counted_pages) if (counted_pages is not None and page_limit is not None) else None
    if app_analysis_figs and headroom is not None and headroom >= 2:
        warnings.append(
            f"[FIG-PLACE-02] 当前计页 {counted_pages}/{page_limit} 页（正文尚余 {headroom} 页空间），"
            f"但附录中仍放有 {len(app_analysis_figs)} 张图（{', '.join(app_analysis_figs[:6])}）；"
            "请优先将这些图迁回正文对应章节（可用 \\paperfigurepair 并排控页），仅在正文逼近/超过上限时才下放 1–2 张次要辅助图"
        )
    elif len(app_analysis_figs) > 2 and (headroom is None or headroom >= 0):
        warnings.append(
            f"[FIG-PLACE-03] 附录放图共 {len(app_analysis_figs)} 张（超过建议上限 2 张：{', '.join(app_analysis_figs[:6])}）；"
            "请核查哪些高价值分析图可提回正文或改用 \\paperfigurepair 紧凑并排"
        )

    return {
        "main_figure_count": len(main_figs),
        "appendix_figure_count": len(app_analysis_figs),
        "appendix_figures": app_analysis_figs,
        "misplaced_p1_figures": misplaced_p1,
        "counted_pages": counted_pages,
        "page_limit": page_limit,
        "headroom_pages": headroom,
        "warnings": warnings,
    }


_EN_TOP_SEC_RE = re.compile(r"^\s*(?:\d+\.?|[IVXLCDM]+\.)\s+([A-Za-z][^\n]{1,90})$")
_EN_UNNUM_SEC_RE = re.compile(
    r"^\s*(References|Appendix(?:\s+[A-Z0-9]+(?:\s*[:—–.-].*)?)?|Report\s+on\s+Use\s+of\s+AI|"
    r"Memorandum\s*:.*|Letter\s+to\s+.*|Policy\s+Brief\s*:.*|"
    r"Guidance(?:\s+for|\s*:).*|Article\s*:.*|Flyer\s*:.*)$",
    re.I,
)
_ZH_TOP_SEC_RE = re.compile(r"^\s*([一二三四五六七八九十]+)、\s*([^\n]{2,60})$")
_ZH_UNNUM_SEC_RE = re.compile(r"^\s*(参考文献|附录(?:\s*[A-Z0-9].*)?)$")
_TOC_DOTS_RE = re.compile(r"\.{3,}|\s+\d{1,2}\s*$")
_EN_MODEL_PREFIX_RE = re.compile(
    r"^(?:task\s*(?:\d+|[ivx]+)\b|part\s*(?:\d+|[ivx]+)\b|sub[-\s]?model\b|"
    r"problem\s*(?:\d+|[ivx]+)\b|model\s*(?:\d+|[ivx]+)\b|"
    r"model\s+(?:development|formulation|construction|establishment|building|framework|design)\b)",
    re.I,
)


def _classify_en_section_bucket(
    title: str,
    seen_modeling: bool,
    model_titles: set[str] | None = None,
) -> str:
    low = title.strip().lower()
    if low.startswith("report on use of ai"):
        return "ai_report"
    if low.startswith("references"):
        return "references"
    if low.startswith("appendix"):
        return "appendix"
    if re.match(r"^(?:memorandum\b|letter\s+to\b|policy\s+brief\b|guidance(?:\s+for\b|\s*:)|article\s*:|flyer\s*:)", low):
        return "deliverable"
    if model_titles:
        norm_t = normalize_heading(title)
        if norm_t in model_titles or any(
            mt and len(mt) >= 6 and (mt in norm_t or norm_t in mt) for mt in model_titles
        ):
            return "modeling"
    if _EN_MODEL_PREFIX_RE.match(low):
        return "modeling"
    if not seen_modeling and any(k in low for k in ("introduction", "assumption", "notation", "nomenclature", "symbol", "problem background", "problem restatement")):
        return "front_matter"
    if any(k in low for k in ("sensitivity", "robustness", "error analysis", "stability analysis")):
        return "sensitivity"
    if any(k in low for k in ("evaluation", "strength", "weakness", "limitation", "conclusion", "further discussion")):
        return "evaluation"
    return "modeling"


def _classify_zh_section_bucket(title: str, seen_modeling: bool) -> str:
    t = title.strip()
    if re.match(r"^(?:问题\s*[一二三四五六七八九十\d]+|模型(?:的)?(?:建立|求解|构建))", t):
        return "modeling"
    if "附录" in t and (t == "附录" or t.startswith("附录")):
        return "appendix"
    if "参考文献" in t:
        return "references"
    if "AI" in t.upper() and ("声明" in t or "工具" in t):
        return "ai_statement"
    if not seen_modeling and any(k in t for k in ("问题重述", "问题分析", "模型假设", "符号说明", "基本假设")):
        return "front_matter"
    if seen_modeling and any(k in t for k in ("模型检验", "灵敏度", "稳健性", "敏感性", "误差分析")):
        return "check"
    if seen_modeling and any(k in t for k in ("评价", "推广", "优缺点", "结论与展望")):
        return "evaluation"
    return "modeling"


def measure_section_page_budgets(
    doc,
    *,
    is_mcm: bool,
    is_cumcm: bool,
    kinds: dict[int, str],
    header_band_pt: float = 55.0,
    model_titles: set[str] | None = None,
) -> dict:
    """Measure fractional PDF page spans for every top-level section phase (precision ~0.05p)."""
    events: list[dict] = []
    seen_modeling = False
    for pno, page in enumerate(doc, 1):
        pkind = kinds.get(pno, "")
        if pkind in ("summary", "abstract", "contents", "cover"):
            continue
        if pno == 1:
            continue
        page_h = float(page.rect.height or 841.89)
        usable_h = max(1.0, page_h - header_band_pt)
        blocks = sorted(
            (b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip() and b[1] >= header_band_pt),
            key=lambda b: (b[1], b[0]),
        )
        for blk in blocks:
            first_line = str(blk[4]).strip().splitlines()[0].strip()
            if not first_line or len(first_line) > 105:
                continue
            if _TOC_DOTS_RE.search(first_line) and pno <= 3:
                continue
            if is_mcm:
                if re.match(r"^(?:Figure|Fig\.|Table|Algorithm|Listing)\s+\d", first_line, re.I):
                    continue
                m_num = _EN_TOP_SEC_RE.match(first_line)
                m_un = _EN_UNNUM_SEC_RE.match(first_line) if not m_num else None
                if m_num:
                    title = m_num.group(1).strip()
                    if title.endswith(".") or len(title.split()) > 16:
                        continue
                    bucket = _classify_en_section_bucket(title, seen_modeling, model_titles=model_titles)
                elif m_un:
                    title = m_un.group(1).strip()
                    bucket = _classify_en_section_bucket(title, seen_modeling, model_titles=model_titles)
                else:
                    continue
            elif is_cumcm:
                m_zh = _ZH_TOP_SEC_RE.match(first_line)
                m_un = _ZH_UNNUM_SEC_RE.match(first_line) if not m_zh else None
                if m_zh:
                    title = m_zh.group(2).strip()
                    bucket = _classify_zh_section_bucket(title, seen_modeling)
                elif m_un:
                    title = m_un.group(1).strip()
                    bucket = _classify_zh_section_bucket(title, seen_modeling)
                else:
                    continue
            else:
                continue
            if bucket == "modeling":
                seen_modeling = True
            frac = max(0.0, min(1.0, (float(blk[1]) - header_band_pt) / usable_h))
            pos = (pno - 1) + frac
            events.append({"pos": pos, "page": pno, "bucket": bucket, "title": title})

    phase_pages: dict[str, float] = {}
    end_pos = float(len(doc))
    for idx, ev in enumerate(events):
        nxt = events[idx + 1]["pos"] if idx + 1 < len(events) else end_pos
        span = max(0.0, nxt - ev["pos"])
        ev["span"] = round(span, 2)
        b = ev["bucket"]
        phase_pages[b] = round(phase_pages.get(b, 0.0) + span, 2)

    # Check trailing sparse page immediately before References (if References starts top-of-page)
    sparse_before_refs: float | None = None
    ref_ev = next((e for e in events if e["bucket"] == "references"), None)
    if ref_ev and ref_ev["page"] >= 4 and (ref_ev["pos"] - (ref_ev["page"] - 1)) < 0.12:
        prev_page = doc[ref_ev["page"] - 2]
        prev_h = float(prev_page.rect.height or 841.89)
        prev_blocks = [b for b in prev_page.get_text("blocks") if b[6] == 0 and str(b[4]).strip() and b[1] >= header_band_pt]
        prev_imgs = prev_page.get_image_info() or []
        if prev_blocks and not prev_imgs:
            max_y = max(float(b[3]) for b in prev_blocks)
            fill = max(0.0, min(1.0, (max_y - header_band_pt) / max(1.0, prev_h - header_band_pt - 50.0)))
            sparse_before_refs = round(fill, 2)

    return {
        "phase_pages": phase_pages,
        "sections": events,
        "sparse_before_refs_fill": sparse_before_refs,
    }


def _check_section_page_budgets(
    base: Path,
    doc,
    *,
    is_mcm: bool,
    is_cumcm: bool,
    outline: dict | None,
    kinds: dict[int, str],
    counted_pages: int,
    header_band_pt: float,
    hard: list[str],
    warn: list[str],
) -> dict:
    """Enforce per-phase fractional PDF page budgets for MCM and CUMCM."""
    model_titles: set[str] = set()
    if isinstance(outline, dict):
        for ch in get_model_chapters(outline):
            st_title = str(ch.get("section_title") or "").strip()
            if st_title:
                model_titles.add(normalize_heading(st_title))
    info = measure_section_page_budgets(
        doc,
        is_mcm=is_mcm,
        is_cumcm=is_cumcm,
        kinds=kinds,
        header_band_pt=header_band_pt,
        model_titles=model_titles or None,
    )
    pp = info["phase_pages"]
    body_pages = sum(1 for k in kinds.values() if k == "body")
    modeling_p = pp.get("modeling", 0.0)

    if is_mcm and counted_pages >= 8 and body_pages >= 5 and modeling_p > 0:
        front_p = pp.get("front_matter", 0.0)
        sens_p = pp.get("sensitivity", 0.0)
        eval_p = pp.get("evaluation", 0.0)
        if front_p > 5.0:
            hard.append(
                f"[MCM-BUDGET-01] 前置部分（Introduction + Assumptions + Notations）占 {front_p:.2f} 页，超过 5.0 页硬上限——"
                "建议将 Assumptions 与 Notations 合并为 1 章（outline.assumptions_notations_layout='merged_section'）并精简至 2.8–4.2 页"
            )
        elif front_p > 4.2:
            warn.append(f"[MCM-BUDGET-01] 前置部分占 {front_p:.2f} 页（建议 2.8–4.2 页，给核心建模留足 55%+ 空间）")

        body_eff = max(1.0, float(body_pages))
        ratio = modeling_p / body_eff
        if body_pages >= 10 and ratio < 0.45:
            hard.append(
                f"[MCM-BUDGET-02] 核心建模章节仅占正文 {ratio*100:.1f}%（{modeling_p:.2f}/{body_pages} 页，低于 45% 硬底线）——"
                "请压缩前置与辅助章节、充实核心数学模型与真实数据验证"
            )
        elif ratio < 0.55:
            warn.append(f"[MCM-BUDGET-02] 核心建模占正文 {ratio*100:.1f}%（O 奖标杆为 55%–66%）")

        sens_explicit = bool(((outline or {}).get("sensitivity") or {}).get("explicit_prompt_task"))
        sens_cap = 3.0 if sens_explicit else 2.2
        if sens_p > sens_cap:
            hard.append(
                f"[MCM-BUDGET-03] 独立 Sensitivity 章节占 {sens_p:.2f} 页，超过上限 {sens_cap:.1f} 页——"
                "请浓缩为 1 张综合龙卷风/敏感性图 + 1 张紧凑杠杆排序表（严禁把建模章表格搬到灵敏度章复读）"
            )
        if eval_p > 2.2:
            hard.append(
                f"[MCM-BUDGET-04] Evaluation/Conclusions 章节占 {eval_p:.2f} 页，超过上限 2.2 页——"
                "请用精炼的 Limitation/When/Mitigation 三元组收束至 1.2–1.8 页"
            )
        if info["sparse_before_refs_fill"] is not None and info["sparse_before_refs_fill"] < 0.22:
            warn.append(
                f"[MCM-LAYOUT-01] References 前一页正文填充率仅 {info['sparse_before_refs_fill']*100:.0f}%（大块留白）——"
                "请微调 Evaluation/图位置以均衡收尾版面"
            )

    if is_cumcm and counted_pages >= 8 and body_pages >= 5 and modeling_p > 0:
        front_p = pp.get("front_matter", 0.0)
        check_p = pp.get("check", 0.0)
        eval_p = pp.get("evaluation", 0.0)
        ai_refs_p = pp.get("ai_statement", 0.0) + pp.get("references", 0.0)
        if front_p > 5.0:
            hard.append(
                f"[CUMCM-BUDGET-01] 前置部分（问题重述/分析/假设/符号）占 {front_p:.2f} 页，超过 5.0 页硬上限——"
                "请压缩前置说明至 2.5–4.2 页，把篇幅留给核心建模与求解"
            )
        elif front_p > 4.3:
            warn.append(f"[CUMCM-BUDGET-01] 前置部分占 {front_p:.2f} 页（国奖标杆为 2.5–4.3 页）")

        body_eff = max(1.0, float(body_pages))
        ratio = modeling_p / body_eff
        if body_pages >= 10 and ratio < 0.45:
            hard.append(
                f"[CUMCM-BUDGET-02] 核心建模与求解仅占正文 {ratio*100:.1f}%（{modeling_p:.2f}/{body_pages} 页，低于 45% 硬底线）——"
                "请把核心推导与数值求解充实为主体"
            )
        elif ratio < 0.58:
            warn.append(f"[CUMCM-BUDGET-02] 核心建模与求解占正文 {ratio*100:.1f}%（2026 国奖标杆为 62%–78%）")

        if check_p > 2.5:
            hard.append(
                f"[CUMCM-BUDGET-03] 独立检验/稳健性章节占 {check_p:.2f} 页，超过 2.5 页硬上限（严防稳健性写炸 5–6 页！）——"
                "请只扰动最关键的外推参数，用 1 张综合图 + 1–2 张紧凑表汇总，已内嵌在建模章的检验用“见 §5.x，此处从略”交叉引用"
            )
        if eval_p > 1.3:
            hard.append(
                f"[CUMCM-BUDGET-04] 模型的评价与推广占 {eval_p:.2f} 页，超过 1.3 页硬上限——"
                "真实国奖评价节严格精炼在 0.4–0.9 页，请删除空泛自夸与重复表述"
            )
        if ai_refs_p > 2.0:
            hard.append(
                f"[CUMCM-BUDGET-05] AI工具使用声明 + 参考文献合计占 {ai_refs_p:.2f} 页，超过 2.0 页上限"
            )

    # CUMCM standalone 6_check.tex table/figure cap (<=2 tables and <=2 figures)
    if is_cumcm:
        st_check = load_structure_for_root(base)
        check_disabled = (
            "check" in (st_check.get("disabled") or [])
            or str(st_check.get("validation_layout") or "").strip().lower() == "inline"
        )
        chk_tex = base / "paper" / "sections" / "6_check.tex"
        if not check_disabled and chk_tex.is_file():
            raw_chk = _strip_tex_comments(chk_tex.read_text(encoding="utf-8-sig", errors="replace"))
            n_tables = len(re.findall(r"\\begin\{(?:tableblock|table\*?|longtable)\}|\\threelinetable\b|\\notedtable\b", raw_chk))
            n_figs = len(_extract_fig_stems(raw_chk))
            if n_tables > 2 or n_figs > 2:
                hard.append(
                    f"[CUMCM-BUDGET-03] 独立检验章 6_check.tex 含 {n_tables} 张表、{n_figs} 张图，超过紧凑上限（≤2 表且 ≤2 图）——"
                    "请合并为 1 张综合扰动汇总表 + 1 张龙卷风/敏感性复合图，禁止复贴建模章表格"
                )

    return info


def run_preflight(root: Path | str, pdf_path: Path | str | None = None) -> dict:
    """Inspect compiled paper/main.pdf and return structured preflight report."""
    import pymupdf

    base = Path(root).resolve()
    st = load_structure_for_root(base)
    outline = load_outline(base)
    is_mcm = is_mcm_root(base, st)
    from lib.paper_profile import normalize_template_id
    is_cumcm = (not is_mcm) and (
        normalize_template_id(st.get("template")) == "cumcm"
        or str(st.get("language") or "").lower() == "zh"
    )
    # APMCM/CUMCM references policy differs: project policy References<=1 only for MCM (unless profile overrides)
    refs_max = None
    if is_mcm:
        refs_max = 1
    elif outline and isinstance(outline.get("page_budget"), dict) and outline["page_budget"].get("references"):
        refs_max = int(outline["page_budget"]["references"])

    pdf_file = Path(pdf_path) if pdf_path else base / "paper" / "main.pdf"
    report: dict = {
        "schema_version": 1,
        "checker": "preflight",
        "pdf": str(pdf_file),
        "status": "PASS",
        "issues": [],
        "warnings": [],
        "metrics": {},
    }
    if not pdf_file.is_file():
        report["status"] = "NEEDS_INPUT"
        report["issues"] = [f"缺少编译后的 PDF：{pdf_file}"]
        return report

    policy_limit = 25 if is_mcm else int(st.get("page_limit") or 30)
    hard: list[str] = []
    warn: list[str] = []

    pol: dict | None = None
    has_structure_file = (base / "paper" / "structure.json").is_file()
    if st or has_structure_file:
        try:
            from lib.publication.checks import effective_policy
            from lib.publication.prepare import _policy, contest_profile

            prof = contest_profile(base, st)
            pol = _policy(prof, st)
            policy_limit = int(prof.get("page_limit") or policy_limit)
            pub_rel = str(st.get("publication") or "config/publication.json").strip()
            pub_path = Path(pub_rel) if Path(pub_rel).is_absolute() else (base / pub_rel)
            if pub_path.is_file():
                configured = json.loads(pub_path.read_text(encoding="utf-8-sig"))
                if isinstance(configured, dict):
                    pol = dict(configured)
                    if isinstance(pol.get("max_counted_pages"), int) and not isinstance(pol.get("max_counted_pages"), bool):
                        policy_limit = int(pol["max_counted_pages"])
            pol = effective_policy(base, pol)
            if st.get("page_markers"):
                pol["kind_start_markers"] = st["page_markers"]
            max_kind_cfg = pol.get("max_kind_pages") if isinstance(pol.get("max_kind_pages"), dict) else {}
            if "references" in max_kind_cfg:
                refs_max = int(max_kind_cfg["references"]) if max_kind_cfg["references"] is not None else None
        except Exception as exc:
            hard.append(f"[PREFLIGHT] 赛制/页数策略解析失败：{exc}")

    # Honor explicit paper/page-spec.json (reviewed spans and/or page limits/rules) when present.
    page_spec_path = base / "paper" / "page-spec.json"
    page_spec: dict | None = None
    if page_spec_path.is_file():
        try:
            raw_spec = json.loads(page_spec_path.read_text(encoding="utf-8-sig"))
            if not isinstance(raw_spec, dict):
                raise ValueError("paper/page-spec.json 顶层必须是 JSON 对象")
            page_spec = raw_spec
            for lim_key in ("max_counted_pages", "page_limit"):
                raw_lim = page_spec.get(lim_key)
                if raw_lim is not None:
                    if type(raw_lim) is not int or raw_lim < 1:
                        raise ValueError(f"paper/page-spec.json 的 {lim_key} 必须为正整数")
                    policy_limit = raw_lim
            raw_ref_max = page_spec.get("references_max_pages")
            if raw_ref_max is not None:
                if type(raw_ref_max) is not int or raw_ref_max < 1:
                    raise ValueError("paper/page-spec.json 的 references_max_pages 必须为正整数")
                refs_max = raw_ref_max
            raw_mk = page_spec.get("max_kind_pages")
            if raw_mk is not None:
                if not isinstance(raw_mk, dict):
                    raise ValueError("paper/page-spec.json 的 max_kind_pages 必须为对象")
                if "references" in raw_mk:
                    val = raw_mk["references"]
                    if val is not None and (type(val) is not int or val < 1):
                        raise ValueError("paper/page-spec.json 的 max_kind_pages.references 无效")
                    refs_max = val
            if isinstance(pol, dict):
                pol = dict(pol)
                pol["max_counted_pages"] = policy_limit
                if isinstance(page_spec.get("counted_kinds"), list) and page_spec["counted_kinds"]:
                    pol["counted_kinds"] = list(page_spec["counted_kinds"])
                if isinstance(raw_mk, dict):
                    merged_mk = dict(pol.get("max_kind_pages") or {})
                    merged_mk.update(raw_mk)
                    pol["max_kind_pages"] = merged_mk
                if isinstance(page_spec.get("forbidden_kinds"), list):
                    pol["forbidden_kinds"] = list(page_spec["forbidden_kinds"])
                if isinstance(page_spec.get("max_group_pages"), list):
                    pol["max_group_pages"] = list(page_spec["max_group_pages"])
        except Exception as exc:
            hard.append(f"[PREFLIGHT] paper/page-spec.json 读取或校验失败：{exc}")
            page_spec = None

    try:
        doc_ctx = pymupdf.open(pdf_file)
    except Exception as exc:
        report["status"] = "FAIL"
        report["issues"] = hard + [f"[PREFLIGHT] 无法打开或解析 PDF（{pdf_file}）：{exc}"]
        return report

    with doc_ctx as doc:
        total_pages = len(doc)
        if total_pages <= 0:
            report["status"] = "FAIL"
            report["issues"] = hard + [f"[PREFLIGHT] PDF 为空（0 页）：{pdf_file}"]
            return report

        kinds: dict[int, str] = {}
        counted_pages = total_pages
        classification_error = ""
        counted_set = set((pol or {}).get("counted_kinds") or [])
        if isinstance(page_spec, dict) and isinstance(page_spec.get("counted_kinds"), list) and page_spec["counted_kinds"]:
            counted_set = set(page_spec["counted_kinds"])

        if isinstance(page_spec, dict) and "spans" in page_spec:
            try:
                from lib.publication.checks import KINDS

                raw_spans = page_spec.get("spans")
                if not isinstance(raw_spans, list) or not raw_spans:
                    raise ValueError("paper/page-spec.json 的 spans 必须为非空数组")
                page_kind: dict[int, str] = {}
                for sp in raw_spans:
                    if not isinstance(sp, dict):
                        raise ValueError("paper/page-spec.json 的每个 span 必须是对象")
                    first, last, kind = sp.get("first"), sp.get("last"), sp.get("kind")
                    if (
                        type(first) is not int
                        or type(last) is not int
                        or not (1 <= first <= last <= total_pages)
                        or kind not in KINDS
                    ):
                        raise ValueError(f"paper/page-spec.json 的页面范围或类别无效：{sp!r}（总页数 {total_pages}）")
                    for p in range(first, last + 1):
                        if p in page_kind:
                            raise ValueError(f"paper/page-spec.json 第 {p} 页重复分类")
                        page_kind[p] = kind
                if set(page_kind) != set(range(1, total_pages + 1)):
                    raise ValueError("paper/page-spec.json 必须覆盖全部 PDF 物理页（1..total_pages）")
                if "body" not in page_kind.values():
                    raise ValueError("paper/page-spec.json 未包含正文 body 类别")
                kinds = page_kind
                counted_pages = sum(1 for k in page_kind.values() if k in counted_set) if counted_set else total_pages
            except Exception as exc:
                classification_error = str(exc)
                hard.append(f"[PREFLIGHT] paper/page-spec.json 页面分区校验失败：{exc}")
        else:
            try:
                if pol is None:
                    raise ValueError("缺少有效的 paper/structure.json 或页面策略，无法自动识别物理页分区")
                from lib.publication.prepare import _spans

                spans = _spans(doc, st, pol)
                page_kind = {}
                for sp in spans:
                    for p in range(sp["first"], sp["last"] + 1):
                        page_kind[p] = sp["kind"]
                kinds = page_kind
                counted_pages = sum(1 for k in page_kind.values() if k in counted_set) if counted_set else total_pages
            except Exception as exc:
                classification_error = str(exc)
                hard.append(f"[PREFLIGHT] PDF 页面分区识别失败：{exc}")
                # Best-effort partial span diagnostic when only a trailing uncounted marker (e.g. ai_statement)
                # is missing in an early draft; the hard error above still ensures preflight never passes silently.
                if pol is not None and isinstance(st.get("page_kinds"), dict) and "Cannot locate physical page boundaries" in classification_error:
                    try:
                        from lib.publication.prepare import _block_heading, _heading_matches, _normalize

                        markers = pol.get("kind_start_markers", {})
                        groups = st.get("page_kinds", {})
                        order = list(dict.fromkeys(
                            kind for role in st.get("enabled", [])
                            for kind, roles in groups.items() if role in roles
                        ))
                        if order:
                            cur = order[0]
                            partial: dict[int, str] = {}
                            for pno, pg in enumerate(doc, 1):
                                blks = sorted(
                                    (b for b in pg.get_text("blocks")
                                     if b[6] == 0 and str(b[4]).strip() and b[1] >= pol.get("header_band_pt", 0)),
                                    key=lambda b: (b[1], b[0]),
                                )
                                hdg = _block_heading(blks[0]) if blks else ""
                                if pno > 1:
                                    for cand in order[order.index(cur) + 1:]:
                                        titles = [_normalize(t) for t in markers.get(cand, []) if str(t).strip()]
                                        if _heading_matches(hdg, titles):
                                            cur = cand
                                            break
                                partial[pno] = cur
                            if "body" in partial.values():
                                kinds = partial
                                counted_pages = sum(1 for k in partial.values() if k in counted_set) if counted_set else total_pages
                    except Exception:
                        pass

        has_classified_kinds = bool(kinds)
        summary_pages: int | None = sum(1 for k in kinds.values() if k == "summary") if has_classified_kinds else None
        abstract_pages: int | None = sum(1 for k in kinds.values() if k == "abstract") if has_classified_kinds else None
        contents_pages: int | None = sum(1 for k in kinds.values() if k == "contents") if has_classified_kinds else None
        refs_pages: int | None = sum(1 for k in kinds.values() if k == "references") if has_classified_kinds else None

        fig_place = inspect_appendix_figure_placement(
            base,
            counted_pages=counted_pages,
            page_limit=policy_limit,
        )
        warn.extend(fig_place["warnings"])

        budget_info = _check_section_page_budgets(
            base,
            doc,
            is_mcm=is_mcm,
            is_cumcm=is_cumcm,
            outline=outline,
            kinds=kinds,
            counted_pages=counted_pages,
            header_band_pt=float((pol or {}).get("header_band_pt", 55.0)),
            hard=hard,
            warn=warn,
        )

        report["metrics"] = {
            "total_pages": total_pages,
            "counted_pages": counted_pages,
            "summary_pages": summary_pages,
            "abstract_pages": abstract_pages,
            "contents_pages": contents_pages,
            "references_pages": refs_pages,
            "page_limit": policy_limit,
            "headroom_pages": fig_place["headroom_pages"],
            "main_figure_count": fig_place["main_figure_count"],
            "appendix_figure_count": fig_place["appendix_figure_count"],
            "appendix_figures": fig_place["appendix_figures"],
            "phase_pages": budget_info["phase_pages"],
            **({"classification_error": classification_error} if classification_error else {}),
        }

        # Enforce explicit kind/group rules from policy or page-spec.json when page classification succeeded.
        if not classification_error and kinds:
            kind_counts: dict[str, int] = {}
            for k in kinds.values():
                kind_counts[k] = kind_counts.get(k, 0) + 1
            for fk in (pol or {}).get("forbidden_kinds") or []:
                if kind_counts.get(fk, 0) > 0:
                    hard.append(f"[PREFLIGHT] 当前规范禁止出现 {fk} 页面（实占 {kind_counts[fk]} 页）")
            for kname, kmax in ((pol or {}).get("max_kind_pages") or {}).items():
                if kname in ("summary", "references") or kmax is None:
                    continue
                if type(kmax) is int and kmax >= 1 and kind_counts.get(kname, 0) > kmax:
                    hard.append(f"[PREFLIGHT] {kname} 实占 {kind_counts[kname]} 页，超过上限 {kmax} 页")
            for grp in (pol or {}).get("max_group_pages") or []:
                if not isinstance(grp, dict):
                    continue
                gkinds = grp.get("kinds")
                glimit = grp.get("limit")
                if isinstance(gkinds, list) and type(glimit) is int and glimit >= 1:
                    gsum = sum(kind_counts.get(k, 0) for k in set(gkinds))
                    if gsum > glimit:
                        glabel = grp.get("title") or "+".join(sorted(gkinds))
                        hard.append(f"[PREFLIGHT] {glabel} 合计 {gsum} 页，超过上限 {glimit} 页")

        # Page 1 must be Summary (MCM) or Abstract (CUMCM); MCM Contents <= 1 page
        if has_classified_kinds:
            if is_mcm and summary_pages == 1 and kinds.get(1) != "summary":
                hard.append(
                    "[MCM-O-03] Summary Sheet 未位于物理第 1 页（第 1 页判定为 "
                    f"{kinds.get(1)!r}）—— Summary 必须从第 1 页开始，正文用 \\clearpage 起新页"
                )
            if is_mcm and summary_pages != 1:
                hard.append(
                    f"[MCM-O-03] Summary Sheet 实际页数为 {summary_pages} 页（要求恰好 1 页且位于物理第 1 页）——"
                    "请精简 Summary 至约 380–480 词并确保正文从第 2 页开始（\\clearpage）"
                )
            if is_mcm and contents_pages is not None and contents_pages > 1:
                hard.append(
                    f"[MCM-P-02] Contents 目录占 {contents_pages} 页（要求 ≤1 页）——"
                    "请保持 \\setcounter{tocdepth}{2}、合并过细子节并将核心建模整合为 2–4 个主题大章"
                )
            if is_cumcm and abstract_pages is not None and (abstract_pages != 1 or kinds.get(1) != "abstract"):
                hard.append(
                    f"[CUMCM-O-03] 国赛摘要页实占 {abstract_pages} 页（第 1 页判定为 {kinds.get(1)!r}），"
                    "要求严格占第 1 页（1 页），正文从第 2 页开始"
                )

            # References project policy (MCM <=1 page) reported EARLY here, not as a late publication ValueError
            if refs_max is not None and refs_pages is not None and refs_pages > refs_max:
                hard.append(
                    f"[MCM-P-01] project policy: References ≤{refs_max} 页（当前 PDF 中参考文献约 {refs_pages} 页；"
                    "这是项目自设排版策略而非 COMAP 官方规则）——写后预检已提前拦截：请优先删除低价值/重复文献、"
                    "合并同厂商 AI 工具条目并调整条目间距（严禁缩小正文字号、页边距或行距），重新编译后更新 outline.page_budget"
                )

        if counted_pages > policy_limit:
            if is_cumcm:
                hard.append(
                    f"[CUMCM-O-01] 正文计页共 {counted_pages} 页，超过国赛 {policy_limit} 页硬上限（含参考文献与 AI 声明）——"
                    "请优先压缩独立检验章（≤2.5 页）、前置章节（≤5 页）或用 \\paperfigurepair 并排窄图"
                )
            else:
                hard.append(
                    f"[MCM-O-01] 计页内容共 {counted_pages} 页，超过官方 {policy_limit} 页上限（非 AI 报告部分）——"
                    "请压缩正文冗余或移除非必要图表（附录同样计入美赛 25 页）"
                )

        # Scan all pages for CJK, placeholders and unresolved ??
        cjk_pages = []
        ph_pages = []
        qq_pages = []
        for n, page in enumerate(doc, 1):
            t = page.get_text("text")
            # Strip PDF form placeholders? None expected after compile
            if _CJK_RE.search(t):
                cjk_pages.append(n)
            if _PLACEHOLDER_RE.search(t):
                ph_pages.append(n)
            if "??" in t:
                qq_pages.append(n)
        if cjk_pages and (is_mcm or st.get("language") == "en"):
            hard.append(f"[MCM-O-01] PDF 第 {cjk_pages[:10]} 页含中文（CJK）残留——所有论文面文本须为英文")
        if ph_pages:
            hard.append(f"[MCM-S-11] PDF 第 {ph_pages[:10]} 页仍含模板占位文本 <...>——请替换全部占位符")
        if qq_pages:
            hard.append(f"[MCM-S-11] PDF 第 {qq_pages[:10]} 页含未解析交叉引用 '??'——请检查 \\\\label 与 \\\\cref/\\\\ref 并重编两遍")

        # PDF metadata anonymity
        meta = doc.metadata or {}
        for k in ("author", "title", "subject", "creator"):
            val = str(meta.get(k) or "")
            if k == "author" and val and val.lower() not in ("", "anonymous"):
                hard.append(f"[MCM-O-02] PDF metadata 的 author 非空：{val!r}，请清空作者元数据以符合匿名要求")
            if k in ("title", "subject") and _EMAIL_RE.search(val):
                hard.append(f"[MCM-O-02] PDF metadata {k} 含邮箱地址，存在泄露身份风险")

        # Deliverable document anchors (from merged task_documents / outline)
        if is_mcm:
            from lib.publication.task_documents import read_task_documents
            try:
                req_docs = read_task_documents(base)
            except Exception as exc:
                req_docs = {}
                hard.append(f"[MCM-S-09] TASK_CONTRACT paper_document 解析失败：{exc}")
            if req_docs:
                names = doc.resolve_names()
                for did, dspec in req_docs.items():
                    st_n = names.get(f"fma-doc-{did}-start", {}).get("page")
                    en_n = names.get(f"fma-doc-{did}-end", {}).get("page")
                    if type(st_n) is not int or type(en_n) is not int:
                        hard.append(
                            f"[MCM-S-09] 交付文书 {did}（{dspec.get('role')}）缺 PDF 起止锚点 fma-doc-{did}-start/end——"
                            "请确认该文书由当前 outline 生成且包含 \\DocumentStart/\\DocumentEnd 后已重编译"
                        )
                        continue
                    cnt = en_n - st_n + 1
                    lo, hi = dspec.get("min_pages"), dspec.get("max_pages")
                    if lo is not None and cnt < lo:
                        hard.append(f"[MCM-S-09] 交付文书 {did} 实占 {cnt} 页，少于题面要求的 min_pages={lo}")
                    if hi is not None and cnt > hi:
                        hard.append(f"[MCM-S-09] 交付文书 {did} 实占 {cnt} 页，超过题面上限 max_pages={hi}")

                    # Physical page isolation: deliverable must not share start/end page with Evaluation/References/etc.
                    start_p1 = st_n + 1
                    end_p1 = en_n + 1
                    reported_overlap: set[tuple[int, str]] = set()
                    non_deliv_kinds = {"references", "appendix", "ai_statement", "summary", "contents"}
                    for pg in (start_p1, end_p1):
                        pk = kinds.get(pg)
                        if pk in non_deliv_kinds and (pg, pk) not in reported_overlap:
                            reported_overlap.add((pg, pk))
                            hard.append(
                                f"[MCM-O-05] 交付文书 {did} 与非文书分区（{pk}）共享物理第 {pg} 页——"
                                "交付文书首尾必须加 \\clearpage 独立成页，不得与 Evaluation 或 References 共页"
                            )
                    sec_events = budget_info.get("sections") or []
                    for idx_ev, ev in enumerate(sec_events):
                        ev_page = int(ev.get("page") or 0)
                        ev_bucket = str(ev.get("bucket") or "")
                        if ev_bucket != "deliverable" and ev_page in (start_p1, end_p1):
                            if (ev_page, ev_bucket) not in reported_overlap:
                                reported_overlap.add((ev_page, ev_bucket))
                                hard.append(
                                    f"[MCM-O-05] 交付文书 {did} 与「{ev.get('title') or ev_bucket}」（{ev_bucket}）"
                                    f"共享物理第 {ev_page} 页——请在文书首尾使用 \\clearpage 独立起页与收尾"
                                )
                        elif ev_bucket == "deliverable" and ev_page == start_p1 and idx_ev > 0:
                            frac_on_page = float(ev.get("pos", 0.0)) - (start_p1 - 1)
                            prev_ev = sec_events[idx_ev - 1]
                            prev_bucket = str(prev_ev.get("bucket") or "")
                            if frac_on_page >= 0.12 and prev_bucket != "deliverable":
                                if (start_p1, prev_bucket) not in reported_overlap:
                                    reported_overlap.add((start_p1, prev_bucket))
                                    hard.append(
                                        f"[MCM-O-05] 交付文书 {did} 起始于物理第 {start_p1} 页中下部，"
                                        f"与前序章节「{prev_ev.get('title') or prev_bucket}」（{prev_bucket}）共享同页——"
                                        "请在文书前加 \\clearpage 独立起页"
                                    )

    report["issues"] = hard
    report["warnings"] = warn
    report["status"] = "FAIL" if hard else ("ADVISORY" if warn else "PASS")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="U5 early PDF preflight check")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--optional", action="store_true", help="Treat NEEDS_INPUT as exit 0")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    rep = run_preflight(args.root)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    status = rep["status"]
    if status in ("PASS", "ADVISORY"):
        return 0
    if status == "NEEDS_INPUT":
        return 0 if args.optional else 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
