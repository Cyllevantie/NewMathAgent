"""Prepare contest page policy and bind physical page spans to the compiled paper."""
from __future__ import annotations

import json
import re
from pathlib import Path

from lib.paper_profile import normalize_template_id
from lib.paper_structure.core import _templates_base
from lib.utils.workspace_io import path_in, sha, write_json
from .checks import KINDS, bind_map, classify, effective_policy


def _object(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} must be an object")
    return data


def contest_profile(root: Path, structure: dict) -> dict:
    """Resolve the template contract and reject a changed language or disclosure mode."""
    raw_name = structure.get("template")
    name = normalize_template_id(raw_name) if isinstance(raw_name, str) else ""
    if not name or not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        raise ValueError("Missing or invalid contest template in paper/structure.json")
    profile = _object(path_in(_templates_base(root), f"{name}/profile.json"))
    if (normalize_template_id(profile.get("contest_id")) != name or profile.get("lang") not in {"zh", "en"}
            or profile.get("ai_statement_mode") not in {"standalone_pdf", "both", "in_paper"}):
        raise ValueError("Invalid contest profile")
    if structure.get("language") and structure["language"] != profile["lang"]:
        raise ValueError("Paper structure language does not match the contest")
    contract = root / "reports/TASK_CONTRACT.json"
    if contract.is_file():
        selected = _object(contract).get("contest_profile")
        selected_tpl = normalize_template_id(selected.get("template")) if isinstance(selected, dict) else ""
        if not isinstance(selected, dict) or selected_tpl != name:
            raise ValueError("Paper template does not match TASK_CONTRACT.json")
        for field in ("lang", "ai_statement_mode"):
            if selected.get(field) != profile[field]:
                raise ValueError(f"Contest {field} does not match TASK_CONTRACT.json")
    return profile


def _policy(profile: dict, structure: dict) -> dict:
    limit = profile.get("page_limit")
    if type(limit) is not int or limit < 1:
        raise ValueError("Contest profile requires a positive page_limit")
    contest = profile["contest_id"]
    if contest == "cumcm":
        # 2026 CUMCM electronic paper: page 1 is the abstract page (≤1 page), no TOC;
        # body (including references and the in-paper AI statement) is ≤30 pages;
        # the appendix has no page limit.
        counted = {"body", "references", "ai_statement"}
    elif contest == "apmcm":
        # APMCM: summary (page 1, ≤1 page) + contents (page 2) precede the main body;
        # body (including references) is ≤25 pages; the appendix has no page limit.
        counted = {"body", "references"}
    else:
        counted = set(KINDS)
        if profile["ai_statement_mode"] == "in_paper":
            counted.discard("ai_statement")
    # max_kind_pages: official ceilings are abstract/summary <=1 and contents <=1 when project keeps TOC.
    # References <=1 page is a PROJECT POLICY (configurable), applied to MCM by default and NOT forced onto APMCM.
    max_kind_pages = {"abstract": 1, "summary": 1}
    max_group_pages: list[dict] = []
    if contest == "mcm":
        max_kind_pages["contents"] = 1
        if profile.get("references_max_pages", 1) is not None:
            max_kind_pages["references"] = int(profile.get("references_max_pages", 1))
    elif contest == "apmcm":
        max_kind_pages["contents"] = 1
        if profile.get("references_max_pages") is not None:
            max_kind_pages["references"] = int(profile["references_max_pages"])
    elif contest == "cumcm":
        # 2026 CUMCM empirical rule: AI statement (0.15-0.25p) + References (0.5-1.3p) fit within <=2 pages.
        group_limit = profile.get("ai_references_group_max_pages", 2)
        if isinstance(group_limit, int) and group_limit >= 1:
            max_group_pages.append({
                "kinds": ["ai_statement", "references"], "limit": group_limit,
                "title": "AI工具使用声明+参考文献", "policy_source": "project policy",
            })
    policy = {
        "schema_version": 1, "profile": contest,
        "rule_basis": f"templates/{contest}/profile.json",
        "max_counted_pages": limit, "target_counted_pages": limit,
        "counted_kinds": sorted(counted), "paper_size_mm": [210, 297],
        "max_kind_pages": max_kind_pages,
        "max_group_pages": max_group_pages,
        "references_policy_source": "project policy" if "references" in max_kind_pages else "contest profile",
        "kind_start_markers": structure.get("page_markers", {}), "header_band_pt": 55,
    }
    # Page count is an official ceiling (<=30 for CUMCM), never a minimum KPI:
    # no min_counted_pages floor (removes the 28-page fill requirement).
    return policy


def _normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def _block_heading(block: tuple) -> str:
    text = str(block[4]).strip()
    return _normalize(text.splitlines()[0]) if text else ""


def _heading_matches(heading: str, titles: list[str]) -> bool:
    if any(heading == t or (t.endswith("、") and heading.startswith(t)) for t in titles):
        return True
    # Flexible English heading prefix match (e.g. 'Introduction' also matches 'Introduction: Background and Motivation')
    for t in titles:
        tn = str(t or "").strip()
        if not tn:
            continue
        if heading.startswith(tn + ":") or heading.startswith(tn + " —") or heading.startswith(tn + " –"):
            return True
        tn_low = tn.lower()
        if tn_low in ("introduction", "references", "appendix", "contents", "summary"):
            # Match Arabic ('1 Introduction', '6. References', '7.1 Appendix') and
            # Roman-numeral ('I. Introduction', 'VI. References', 'VII. Appendix', 'VI References') headings.
            if re.match(
                r"^(?:\d+(?:\.\d+)*|[ivxlc]+)\.?\s+" + re.escape(tn_low) + r"(?:\s|:|$)",
                heading,
                re.I,
            ):
                return True
            # Match standalone lettered/numbered appendix headings ('Appendix A', 'Appendix A: Proofs', 'Appendix 1')
            # without matching body prose sentences like 'Appendix A presents ...'.
            if tn_low == "appendix" and re.match(
                r"^appendix\s+[a-z0-9]{1,3}(?:$|\s*[:—–.-])",
                heading,
                re.I,
            ):
                return True
    return False


def _spans(document, structure: dict, policy: dict) -> list[dict]:
    """Only exclude pages starting at a distinct heading in the declared role order."""
    markers = policy.get("kind_start_markers", {})
    groups = structure.get("page_kinds", {})
    order = [kind for role in structure.get("enabled", []) for kind, roles in groups.items() if role in roles]
    order = list(dict.fromkeys(order))
    if "body" not in order:
        raise ValueError("Missing body role in paper/structure.json")
    kind = order[0]
    spans = []
    for number, page in enumerate(document, 1):
        blocks = sorted((b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()
                         and b[1] >= policy.get("header_band_pt", 0)), key=lambda b: (b[1], b[0]))
        heading = _block_heading(blocks[0]) if blocks else ""
        if number > 1:
            for candidate in order[order.index(kind) + 1:]:
                titles = [_normalize(t) for t in markers.get(candidate, []) if t.strip()]
                if _heading_matches(heading, titles):
                    kind = candidate
                    break
            # An uncounted role marker (e.g. CUMCM/APMCM appendix) appearing below another
            # role's content on the same page means its pages were silently counted as body;
            # counted sections such as the in-paper AI statement may legitimately flow mid-page.
            # Skip this scan on the Table of Contents page itself, where TOC lines list section
            # titles (e.g. "Appendix") with page numbers rather than starting those sections.
            if kind != "contents":
                counted = set(policy.get("counted_kinds", []))
                page_headings = {_block_heading(b) for b in blocks}
                for candidate in order[order.index(kind) + 1:]:
                    if candidate in counted:
                        continue
                    titles = [_normalize(t) for t in markers.get(candidate, []) if t.strip()]
                    if any(_heading_matches(h, titles) for h in page_headings):
                        raise ValueError(
                            f"第 {number} 页在页中出现了 {candidate} 起始标题；"
                            "请让附录等不计页数的部分从新页开始（在块前加 \\clearpage），"
                            "或提供经审核的 paper/page-spec.json。"
                        )
        if spans and spans[-1]["kind"] == kind:
            spans[-1]["last"] = number
        else:
            spans.append({"first": number, "last": number, "kind": kind, "title": kind})
    seen = {s["kind"] for s in spans}
    required = {"body"}
    if "ai_statement" not in policy["counted_kinds"] and "ai_statement" in order:
        required.add("ai_statement")
    if not required <= seen:
        raise ValueError("Cannot locate physical page boundaries. Supply paper/page-spec.json with reviewed spans.")
    return spans


def prepare(root: Path) -> dict:
    """Bind the current PDF through the publication validator, or raise ValueError."""
    root = Path(root).resolve()
    try:
        import pymupdf

        pdf = path_in(root, "paper/main.pdf")
        structure = _object(path_in(root, "paper/structure.json"))
        profile = contest_profile(root, structure)
        policy_path = path_in(root, structure.get("publication") or "config/publication.json")
        if policy_path.parent != (root / "config") or not policy_path.name.startswith("publication"):
            raise ValueError("Paper publication policy must reside in config/")
        policy = _policy(profile, structure)
        if policy_path.is_file():
            configured = _object(policy_path)
            if (configured.get("max_counted_pages", 0) > policy["max_counted_pages"]
                    or not set(policy["counted_kinds"]).intersection(structure["page_kinds"]).issubset(
                        configured.get("counted_kinds", []))):
                raise ValueError("Publication policy conflicts with the contest page budget")
            policy = configured
        else:
            write_json(policy_path, policy)
        policy = effective_policy(root, policy)
        explicit = path_in(root, "paper/page-spec.json")
        if explicit.is_file():
            bind_map(root, explicit)
        else:
            digest = sha(pdf)
            with pymupdf.open(pdf) as document:
                if not document.is_pdf or not len(document):
                    raise ValueError("Expected a nonempty PDF")
                data = {"schema_version": 1, "spans": _spans(document, structure, policy)}
                classify(len(document), data, policy)
            if digest != sha(pdf):
                raise ValueError("PDF changed during page classification")
            bind_map(root, data)
        return _object(path_in(root, "paper/page-map.json"))
    except (OSError, ImportError, RuntimeError, KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError(f"Cannot bind publication evidence: {exc}") from exc
