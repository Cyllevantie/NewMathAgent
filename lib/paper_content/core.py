# -*- coding: utf-8 -*-
"""Build and check a language-neutral paper content plan.

The English paper is written from facts, not by translating a Chinese paper.
This module owns the first half of that contract: it inventories the claims,
evidence bundles, figures, and tables that already exist on disk, and maps them
to the template's content sections.  The writing stage then fills the plan with
rhetorical moves and writes English directly from it.

``scaffold`` never invents English prose or translates Chinese statements.  A
claim stays a claim id; a figure stays a figure id.  ``content_issues`` is the
single validation path used by ``lib.web.check_skeleton`` and the CLI.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from lib.paper_structure.core import canonical_json
from lib.publication.task_documents import read_task_documents

from .ai_report import ai_report_issues
from .coverage import _strip_comments, coverage_issues

PLAN_REL = "reports/PAPER_CONTENT_PLAN.json"
TERMS_REL = "reports/PAPER_TERMS.json"
CLAIMS_REL = "reports/CLAIMS.json"
DATA_MANIFEST_REL = "figures/DATA_MANIFEST.json"
RESULTS_REL = "reports/RESULTS_REPORT.md"
STRUCTURE_REL = "paper/structure.json"
LABELS_REL = "reports/FIGURE_LABELS.json"
CONTEXT_REL = "reports/FIGURE_CONTEXT.json"

SCHEMA_VERSION = 3
CONTENT_PAGE_KINDS = {"summary", "body", "appendix"}
PLAN_KEYS = ("claims", "results", "figures", "tables", "moves")
_MAIN_QUESTION = re.compile(r"^(Q[1-9]\d*)(?!\d)")
EVAL_CLAIM_TYPES = {
    "contrast", "convergence", "sensitivity", "relationship",
    "identifiability", "validation",
}
_SECTION_MOVES = {
    "summary": ["problem", "approach", "key-results", "conclusions"],
    "introduction": ["background", "restatement", "our-work"],
    "assumptions": ["physical-justification"],
    "notations": ["symbol-definition"],
    "model": ["formulation", "discretization", "validation"],
    "evaluation": ["strengths", "limitations", "sensitivity", "generalization"],
    "appendix": ["reproduction", "supplementary-results"],
    "letter": ["problem-specific-response"],
}
_TABLE_RE = re.compile(r"^\s*(?:\*\*)?表\s*([0-9]+)")
_CJK_RE = re.compile(r"[㐀-鿿豈-﫿]")


def _read_json(path: Path, what: str):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValueError(f"{what} 读不到：{path}（{exc}）") from exc
    except ValueError as exc:
        raise ValueError(f"{what} 不是合法 JSON：{path}（{exc}）") from exc


def _structure(root: Path) -> dict:
    path = Path(root) / STRUCTURE_REL
    data = _read_json(path, "paper/structure.json")
    if not isinstance(data, dict):
        raise ValueError("paper/structure.json 顶层必须是对象")
    return data


def _content_roles(structure: dict) -> list[str]:
    """Template roles that receive paper-facing prose, in assembly order."""
    roles = structure.get("roles") if isinstance(structure, dict) else {}
    roles = roles if isinstance(roles, dict) else {}
    out = []
    for rid in structure.get("enabled") or []:
        role = roles.get(rid)
        if not isinstance(role, dict):
            continue
        if role.get("mode") in {"inline", "merged", "none"}:
            continue
        if role.get("placement") == "external":
            continue
        if role.get("page_kind") in CONTENT_PAGE_KINDS:
            out.append(str(rid))
    return out


def _claims(root: Path) -> tuple[dict[str, dict], list[dict]]:
    path = Path(root) / CLAIMS_REL
    if not path.is_file():
        return {}, []
    data = _read_json(path, CLAIMS_REL)
    rows = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError("reports/CLAIMS.json 的 claims 必须是数组")
    by_id, ordered = {}, []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"CLAIMS.claims[{index}] 必须是对象")
        cid = str(row.get("claim_id") or "").strip()
        if not cid:
            raise ValueError(f"CLAIMS.claims[{index}] 缺 claim_id")
        if cid in by_id:
            raise ValueError(f"CLAIMS 的 claim_id 重复：{cid!r}")
        by_id[cid] = row
        ordered.append(row)
    return by_id, ordered


def _figures(root: Path) -> dict[str, dict]:
    path = Path(root) / DATA_MANIFEST_REL
    if not path.is_file():
        return {}
    data = _read_json(path, DATA_MANIFEST_REL)
    figures = data.get("figures") if isinstance(data, dict) else None
    if not isinstance(figures, dict):
        return {}
    return {str(k): v for k, v in figures.items() if isinstance(v, dict)}


def _table_ids(root: Path) -> list[str]:
    """Stable table ids from the Chinese result report (bold captions only)."""
    path = Path(root) / RESULTS_REL
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _TABLE_RE.match(line)
        if m:
            tid = f"T{m.group(1)}"
            if tid not in found:
                found.append(tid)
    return found


def _claim_section(claim: dict, roles: list[str], *, primary_only=False) -> str | None:
    section = str(claim.get("section") or "")
    importance = str(claim.get("importance") or "").lower()
    claim_type = str(claim.get("claim_type") or "").lower()
    if primary_only and importance != "primary":
        return None
    if section.upper().startswith("V") and "evaluation" in roles:
        return "evaluation"
    if claim_type in EVAL_CLAIM_TYPES and "evaluation" in roles:
        return "evaluation"
    for rid in ("model", "introduction", "evaluation", "summary"):
        if rid in roles:
            return rid
    return roles[0] if roles else None


def _figure_section(figure: dict, claims: dict[str, dict], roles: list[str]) -> str:
    ids = [str(x) for x in (figure.get("claims") or []) if str(x).strip()]
    records = [claims.get(cid) for cid in ids if claims.get(cid)]
    if any(str(r.get("importance") or "").lower() == "primary" for r in records):
        return "model" if "model" in roles else (roles[0] if roles else "model")
    if records and all(str(r.get("claim_type") or "").lower() in EVAL_CLAIM_TYPES
                       or str(r.get("section") or "").upper().startswith("V")
                       for r in records) and "evaluation" in roles:
        return "evaluation"
    return "model" if "model" in roles else (roles[0] if roles else "model")


def _moves(role_id: str) -> list[str]:
    return list(_SECTION_MOVES.get(role_id, ["argument"]))


def _claim_bundles(claim: dict) -> list[str]:
    out = []
    refs = claim.get("evidence_refs")
    for ref in refs if isinstance(refs, list) else []:
        if isinstance(ref, dict):
            bundle = str(ref.get("bundle") or "").strip()
            if bundle and bundle not in out:
                out.append(bundle)
    return out


def _headline_claims(claims: list[dict]) -> dict[str, list[dict]]:
    primary = [claim for claim in claims
               if str(claim.get("importance") or "").lower() == "primary"]
    groups = {}
    for claim in primary:
        match = _MAIN_QUESTION.match(str(claim.get("section") or "").strip().upper())
        if match:
            groups.setdefault(match[1], []).append(claim)
    return groups or ({"primary": primary} if primary else {})


def _select_evidence(row: dict, by_id: dict, label: str) -> tuple[set[str], list[str]]:
    try:
        selected = set(_list_strings(row.get("claims"), f"{label}.claims"))
        results = set(_list_strings(row.get("results"), f"{label}.results"))
    except ValueError as exc:
        return set(), [str(exc)]
    issues = []
    expected = set()
    for cid in sorted(selected):
        if cid not in by_id:
            issues.append(f"{label} 引用了不存在的 claim：{cid!r}")
            continue
        bundles = set(_claim_bundles(by_id[cid]))
        expected.update(bundles)
        if bundles and not results.intersection(bundles):
            issues.append(f"{label} 的 {cid} 缺对应结论证据：{' / '.join(sorted(bundles))}")
    if results - expected:
        issues.append(f"{label}.results 含所选 claims 未引用的证据："
                      + "、".join(sorted(results - expected)))
    return selected, issues


def _summary_issues(row: dict, by_id: dict, claims: list[dict]) -> list[str]:
    selected, issues = _select_evidence(row, by_id, "摘要计划")
    missing = [question for question, group in _headline_claims(claims).items()
               if not any(claim["claim_id"] in selected for claim in group)]
    if missing:
        issues.append("摘要计划缺主问代表结论：" + "、".join(missing)
                      + " —— 从已审计的 primary claims 各选一条足以回答主问的结论")
    return issues


def _seed_summary(row: dict, claims: list[dict]) -> None:
    for group in _headline_claims(claims).values():
        selected = [claim for claim in group if claim["claim_id"] in row["claims"]]
        if not selected:
            claim = next((claim for claim in group if _claim_bundles(claim)), group[0])
            row["claims"].append(claim["claim_id"])
            selected = [claim]
        for claim in selected:
            row["results"].extend(bundle for bundle in _claim_bundles(claim)
                                  if bundle not in row["results"])


def _section(role: str) -> dict:
    return {"id": role, "role": role, "claims": [], "results": [],
            "figures": [], "tables": [], "moves": _moves(role)}


def _seed_documents(row: dict, required: dict) -> None:
    documents = row.setdefault("documents", [])
    if not isinstance(documents, list) or any(not isinstance(doc, dict) for doc in documents):
        raise ValueError("letter.documents 必须是对象数组")
    planned = {doc["requirement_id"] for doc in documents
               if isinstance(doc.get("requirement_id"), str)}
    documents.extend({"requirement_id": requirement_id, "claims": [], "results": []}
                     for requirement_id in required if requirement_id not in planned)


def _document_issues(root: Path, required: dict, roles: list[str], structure: dict,
                     letter: dict, by_id: dict) -> list[str]:
    if not required:
        return []
    if "letter" not in roles:
        return ["题面指定文书缺已启用的 letter 结构角色：" + "、".join(required)]
    documents = letter.get("documents")
    if not isinstance(documents, list):
        return ["PAPER_CONTENT_PLAN 的 letter 段须按 requirement_id 登记 documents"]
    seen = set()
    issues = []
    for document in documents:
        requirement_id = document.get("requirement_id") if isinstance(document, dict) else None
        if not isinstance(requirement_id, str) or requirement_id not in required:
            issues.append(f"letter.documents 含未声明的题面文书 ID：{requirement_id!r}")
            continue
        if requirement_id in seen:
            issues.append(f"letter.documents 的题面文书 ID 重复：{requirement_id}")
            continue
        seen.add(requirement_id)
        selected, evidence_issues = _select_evidence(document, by_id, f"题面文书 {requirement_id}")
        issues.extend(evidence_issues)
        if by_id and not selected:
            issues.append(f"题面文书 {requirement_id} 缺正文结论引用")
    if required.keys() - seen:
        issues.append("letter.documents 缺题面文书：" + "、".join(sorted(required.keys() - seen)))

    paper = (root / "paper").resolve()
    role = structure["roles"]["letter"]
    path = (paper / str(role.get("file") or "")).resolve()
    if path.suffix != ".tex" or not path.is_relative_to(paper) or not path.is_file():
        return issues + ["题面指定文书缺 letter 角色所指的 TeX 文件"]
    text = _strip_comments(path.read_text(encoding="utf-8-sig"))
    for requirement_id in required:
        start = rf"\hypertarget{{fma-doc-{requirement_id}-start}}{{}}"
        end = rf"\hypertarget{{fma-doc-{requirement_id}-end}}{{}}"
        if text.count(start) != 1 or text.count(end) != 1:
            issues.append(f"题面文书 {requirement_id} 须各有一个起始和末尾 PDF 锚点")
            continue
        first, last = text.index(start), text.index(end)
        after = text[last + len(end):]
        if (first >= last or not text[:first].rstrip().endswith(r"\clearpage")
                or not re.match(r"(?:\s*\\end\{[A-Za-z*]+\})*\s*\\clearpage\b", after)):
            issues.append(f"题面文书 {requirement_id} 须按起始和末尾锚点顺序单独分页")
    return issues


def scaffold(root, force: bool = False) -> dict:
    """Write the initial plan from existing structured artifacts.

    Reopening a legacy plan upgrades the two new writing roles in place.
    Keep the rest of the authored plan unless ``force`` is true.
    """
    root = Path(root).resolve()
    path = root / PLAN_REL
    existing = None
    if path.is_file() and not force:
        existing = _read_json(path, PLAN_REL)
        if not isinstance(existing, dict):
            raise ValueError("PAPER_CONTENT_PLAN.json 顶层必须是对象")
        if existing.get("schema_version") not in (1, 2):
            return {"status": "EXISTS", "path": PLAN_REL,
                    "sections": len(existing.get("sections") or [])}

    structure = _structure(root)
    if str(structure.get("language") or "") != "en":
        raise ValueError("PAPER_CONTENT_PLAN 只用于英文模板（paper/structure.json.language=en）")
    roles = _content_roles(structure)
    if not roles:
        raise ValueError("paper/structure.json 没有可写的英文内容角色（summary/body）")
    required_documents = read_task_documents(root)
    if required_documents and "letter" not in roles:
        raise ValueError("题面指定文书要求启用现有 letter 结构角色后再 scaffold")
    claims_by_id, claims = _claims(root)
    if existing is not None:
        old_template = existing.get("template")
        if old_template and old_template != structure.get("template"):
            raise ValueError("英文模板已改变；确认后用 scaffold --force 按当前模板重建计划")
        rows = existing.get("sections")
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("PAPER_CONTENT_PLAN.sections 必须是对象数组，修正后重新 scaffold")
        by_section = {row["id"]: row for row in rows if isinstance(row.get("id"), str)}
        if "summary" in roles:
            summary = by_section.get("summary")
            if summary is None:
                summary = _section("summary")
                rows.insert(0, summary)
            for key in ("claims", "results"):
                summary[key] = _list_strings(summary.get(key), f"摘要计划.{key}")
            _seed_summary(summary, claims)
        if required_documents:
            letter = by_section.get("letter")
            if letter is None:
                letter = _section("letter")
                rows.append(letter)
            _seed_documents(letter, required_documents)
        existing.update(schema_version=SCHEMA_VERSION, status="scaffold")
        path.write_text(canonical_json(existing), encoding="utf-8")
        return {"status": "UPGRADED", "path": PLAN_REL, "sections": len(rows)}

    figures = _figures(root)
    tables = _table_ids(root)

    sections = {rid: _section(rid) for rid in roles}

    primary = [c for c in claims if str(c.get("importance") or "").lower() == "primary"]
    summary = sections.get("summary")
    if summary is not None:
        _seed_summary(summary, claims)

    if required_documents:
        _seed_documents(sections["letter"], required_documents)

    for claim in claims:
        cid = str(claim["claim_id"])
        section = str(claim.get("section") or "").upper()
        claim_type = str(claim.get("claim_type") or "").lower()
        targets = []
        if section.startswith("Q") and "model" in roles:
            targets.append("model")
        else:
            fallback = _claim_section(claim, roles, primary_only=False)
            if fallback:
                targets.append(fallback)
        if (section.startswith("V") or claim_type in EVAL_CLAIM_TYPES) \
                and "evaluation" in roles and "evaluation" not in targets:
            targets.append("evaluation")
        for target in targets:
            bucket = sections[target]
            if cid not in bucket["claims"]:
                bucket["claims"].append(cid)
            for bundle in _claim_bundles(claim):
                if bundle not in bucket["results"]:
                    bucket["results"].append(bundle)

    for fid, figure in figures.items():
        target = _figure_section(figure, claims_by_id, roles)
        bucket = sections.get(target)
        if bucket is not None and fid not in bucket["figures"]:
            bucket["figures"].append(fid)

    model = sections.get("model") or sections.get(roles[-1])
    if model is not None:
        model["tables"] = list(tables)

    plan = {
        "schema_version": SCHEMA_VERSION,
        "language": "en",
        "template": str(structure.get("template") or ""),
        "status": "scaffold",
        "sources": {
            "claims": CLAIMS_REL,
            "figures": DATA_MANIFEST_REL,
            "results": RESULTS_REL,
        },
        "sections": [sections[rid] for rid in roles],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_json(plan), encoding="utf-8")
    return {
        "status": "PASS",
        "path": PLAN_REL,
        "sections": roles,
        "claims": len(claims),
        "primary_claims": len(primary),
        "figures": len(figures),
        "tables": len(tables),
    }


def _list_strings(value, where: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{where} 必须是字符串数组")
    out = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"{where} 必须全部是字符串")
        text = item.strip()
        if not text:
            raise ValueError(f"{where} 含空字符串")
        if _CJK_RE.search(text):
            raise ValueError(f"{where} 必须是语言中立的 ASCII id：{text!r}")
        out.append(text)
    return out


def _plan_issues(root: Path, structure: dict | None, stage: str) -> list[str]:
    path = root / PLAN_REL
    if not path.is_file():
        if stage == "verify":
            return ["缺 reports/PAPER_CONTENT_PLAN.json —— 英文稿必须先 scaffold 并改为 final"]
        return []
    try:
        plan = _read_json(path, PLAN_REL)
    except ValueError as exc:
        return [str(exc)]
    if not isinstance(plan, dict):
        return ["PAPER_CONTENT_PLAN.json 顶层必须是对象"]
    issues = []
    version = plan.get("schema_version")
    if version not in (1, 2, SCHEMA_VERSION):
        issues.append(f"PAPER_CONTENT_PLAN.schema_version 必须是 1、2 或 {SCHEMA_VERSION}")
    if str(plan.get("language") or "en") != "en":
        issues.append("PAPER_CONTENT_PLAN.language 必须是 en")
    status = str(plan.get("status") or "final")
    if stage in {"format", "verify"} and status == "scaffold":
        issues.append("PAPER_CONTENT_PLAN.status 仍是 scaffold —— ⑨ 必须按英文稿确认后改为 final")
    rows = plan.get("sections")
    if not isinstance(rows, list) or not rows:
        return issues + ["PAPER_CONTENT_PLAN.sections 必须是非空数组"]

    structure = structure or {}
    roles = _content_roles(structure)
    by_section = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            issues.append(f"PAPER_CONTENT_PLAN.sections[{index}] 必须是对象")
            continue
        sid = str(row.get("id") or "").strip()
        if not sid or _CJK_RE.search(sid):
            issues.append(f"PAPER_CONTENT_PLAN.sections[{index}].id 必须是非空 ASCII id")
            continue
        if sid in by_section:
            issues.append(f"PAPER_CONTENT_PLAN.sections 的 id 重复：{sid!r}")
        by_section[sid] = row
        if roles and sid not in roles:
            issues.append(f"PAPER_CONTENT_PLAN.sections 含模板没有的内容角色：{sid!r}")
        for key in PLAN_KEYS:
            try:
                _list_strings(row.get(key, []), f"PAPER_CONTENT_PLAN.sections[{index}].{key}")
            except ValueError as exc:
                issues.append(str(exc))
    if roles and stage in {"format", "verify"}:
        missing = [rid for rid in roles if rid not in by_section]
        if missing:
            issues.append("PAPER_CONTENT_PLAN 缺模板内容段：" + "、".join(missing))

    try:
        by_id, claims = _claims(root)
    except ValueError as exc:
        issues.append(str(exc))
        by_id, claims = {}, []
    if by_id:
        referenced = set()
        for row in rows:
            if isinstance(row, dict):
                claim_ids = row.get("claims")
                for cid in claim_ids if isinstance(claim_ids, list) else []:
                    if not isinstance(cid, str):
                        continue
                    cid = cid.strip()
                    if cid not in by_id:
                        issues.append(f"PAPER_CONTENT_PLAN 引用了不存在的 claim：{cid!r}")
                    referenced.add(cid)
        primary = {str(c["claim_id"]) for c in claims
                   if str(c.get("importance") or "").lower() == "primary"}
        missing = sorted(primary - referenced)
        if missing:
            issues.append("PAPER_CONTENT_PLAN 未落 primary claim：" + "、".join(missing))

    if stage in {"write", "verify"}:
        issues.extend(_writing_handoff(root, structure, plan, by_id, claims))

    try:
        figures = _figures(root)
    except ValueError as exc:
        issues.append(str(exc))
        figures = {}
    if figures:
        for row in rows:
            if not isinstance(row, dict):
                continue
            figure_ids = row.get("figures")
            for fid in figure_ids if isinstance(figure_ids, list) else []:
                if str(fid) not in figures:
                    issues.append(f"PAPER_CONTENT_PLAN 引用了未登记的图：{fid!r}")
    return issues


def _writing_handoff(root: Path, structure: dict, plan: dict, by_id: dict, claims: list[dict],
                     required: dict | None = None) -> list[str]:
    try:
        if required is None:
            required = read_task_documents(root)
        current = plan.get("schema_version") == SCHEMA_VERSION
        if not current and not required:
            return []
        if structure.get("language") != "en":
            return ["英文摘要及题面文书收尾需要已组装的英文模板"]
        if plan.get("status") != "final":
            return ["确认摘要与题面文书的证据后，将 PAPER_CONTENT_PLAN.status 设为 final"]
        roles = _content_roles(structure)
        by_section = {}
        issues = []
        rows = plan.get("sections")
        if not isinstance(rows, list):
            return ["PAPER_CONTENT_PLAN.sections 必须是对象数组"]
        for row in rows:
            sid = row.get("id") if isinstance(row, dict) else None
            if sid in ("summary", "letter"):
                if sid in by_section:
                    issues.append(f"PAPER_CONTENT_PLAN 中 {sid} 段重复")
                by_section[sid] = row
        if current and "summary" in roles:
            issues.extend(_summary_issues(by_section.get("summary", {}), by_id, claims))
        issues.extend(_document_issues(root, required, roles, structure,
                                       by_section.get("letter", {}), by_id))
        return issues
    except (OSError, TypeError, ValueError) as exc:
        return [str(exc)]


def writing_handoff_issues(root, *, require_current_plan: bool = False) -> list[str]:
    """Check new summary and task-document completion at the end of ⑨."""
    root = Path(root)
    try:
        required = read_task_documents(root)
        path = root / PLAN_REL
        plan = _read_json(path, PLAN_REL) if path.is_file() else {}
        if not isinstance(plan, dict):
            raise ValueError("PAPER_CONTENT_PLAN.json 顶层必须是对象")
        current = plan.get("schema_version") == SCHEMA_VERSION
        structure = None
        if require_current_plan and not current and (root / STRUCTURE_REL).is_file():
            structure = _structure(root)
            if structure.get("language") == "en" and "summary" in _content_roles(structure):
                return ["本次英文写作缺新版 PAPER_CONTENT_PLAN。先运行 "
                        "python -m lib.paper_content scaffold --root .，核对首页证据后设为 final。"]
        if not current and not required:
            return []
        if structure is None:
            structure = _structure(root)
        by_id, claims = _claims(root)
        return _writing_handoff(root, structure, plan, by_id, claims, required)
    except (OSError, ValueError) as exc:
        return [str(exc)]


def _terms_issues(root: Path) -> list[str]:
    path = root / TERMS_REL
    if not path.is_file():
        return []
    try:
        data = _read_json(path, TERMS_REL)
    except ValueError as exc:
        return [str(exc)]
    terms = data.get("terms") if isinstance(data, dict) else None
    if not isinstance(terms, list):
        return ["PAPER_TERMS.json 的 terms 必须是数组"]
    issues, seen = [], set()
    for index, term in enumerate(terms):
        if not isinstance(term, dict):
            issues.append(f"PAPER_TERMS.terms[{index}] 必须是对象")
            continue
        tid = str(term.get("id") or "").strip()
        english = str(term.get("english") or "").strip()
        if not tid or not english:
            issues.append(f"PAPER_TERMS.terms[{index}] 必须有 id 和 english")
        elif _CJK_RE.search(tid):
            issues.append(f"PAPER_TERMS.terms[{index}].id 必须是非空 ASCII id")
        elif _CJK_RE.search(english):
            issues.append(f"PAPER_TERMS.terms[{index}].english 仍含中文：{english!r}")
        if tid in seen:
            issues.append(f"PAPER_TERMS 的 id 重复：{tid!r}")
        seen.add(tid)
        for key in ("symbol", "unit", "definition"):
            value = str(term.get(key) or "").strip()
            if value and _CJK_RE.search(value):
                issues.append(f"PAPER_TERMS.terms[{index}].{key} 仍含中文：{value!r}")
        if "source" in term and (not isinstance(term["source"], str)
                                 or not term["source"].strip()):
            issues.append(f"PAPER_TERMS.terms[{index}].source 必须是非空字符串")
    return issues


def _figure_language_issues(root: Path) -> list[str]:
    """Figure-facing contracts that must follow an English paper template."""
    issues = []
    labels_path = root / LABELS_REL
    if labels_path.is_file():
        try:
            data = _read_json(labels_path, LABELS_REL)
        except ValueError as exc:
            issues.append(str(exc))
            data = {}
        labels = data.get("labels") if isinstance(data, dict) else None
        labels_en = data.get("labels_en") if isinstance(data, dict) else None
        if isinstance(labels, dict) and labels and not (
                isinstance(labels_en, dict) and labels_en):
            issues.append(
                "reports/FIGURE_LABELS.json 有中文 labels 但没有 labels_en；"
                "英文模板的图会回落原始标签")
        if isinstance(labels_en, dict):
            for raw, value in labels_en.items():
                if _CJK_RE.search(str(value)):
                    issues.append(
                        f"reports/FIGURE_LABELS.json.labels_en[{raw!r}] 仍含中文：{value!r}")
    context_path = root / CONTEXT_REL
    if context_path.is_file():
        try:
            data = _read_json(context_path, CONTEXT_REL)
        except ValueError as exc:
            issues.append(str(exc))
            data = {}
        language = str(data.get("language") or "") if isinstance(data, dict) else ""
        if language and language != "en":
            issues.append(
                f"reports/FIGURE_CONTEXT.json.language={language!r}，"
                "英文模板的图内文字必须按 en 重新解析")
        labels_path = str(data.get("labels_path") or "") if isinstance(data, dict) else ""
        if language == "en" and labels_path and Path(labels_path).name != "labels.en.json":
            issues.append(
                "reports/FIGURE_CONTEXT.json.labels_path 不是 labels.en.json；"
                "英文图的轴/图例词表仍是中文")
    return issues


def content_issues(root, structure: dict | None = None, stage: str = "write",
                   *, figure_language: bool = True, coverage: bool = True) -> list[str]:
    """Content-plan / term / MCM AI-report / figure-table coverage issues.

    ``figure_language`` is opt-in at the call site because the figure owner is
    ⑦, not ⑨: ``check_skeleton`` must not route a stale figure context to the
    writing stage.  The standalone CLI keeps it enabled for the format/verify
    handback.
    """
    root = Path(root)
    if structure is None:
        try:
            structure = _structure(root)
        except ValueError:
            structure = {}
    language = str((structure or {}).get("language") or "")
    if language != "en":
        # A frontend English selection outranks a stale Chinese paper until ⑨
        # reassembles it.  Do not silently skip the English checks in that state.
        try:
            from lib.paper_profile import active_language
            active = active_language(root)
        except Exception:
            active = language or "zh"
        if active == "en":
            return ["paper/structure.json 的 language 不是 en（或尚未组装），与当前选中的"
                    "英文模板不一致；先跑 ⑨ 按英文模板重新组装 paper/"]
        return []
    issues = (_plan_issues(root, structure, stage)
              + _terms_issues(root)
              + ai_report_issues(root, structure))
    if figure_language:
        issues += _figure_language_issues(root)
    if coverage:
        issues += coverage_issues(root, structure)
    return issues
