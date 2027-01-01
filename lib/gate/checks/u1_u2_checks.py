"""Deterministic mechanical checks for U1 (intake) and U2 (modeling/derivation)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from lib.validators.derivation_evidence import derivation_hashes, derivation_issues
from typing import Any

from lib.validators.content_quality import task_contract_issues

_DATA_EXTS = {".csv", ".tsv", ".xlsx", ".xls", ".parquet", ".json"}
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
_NUMBER_RE = re.compile(r"(?<![A-Za-z_])(\d+(?:\.\d+)?)(?![A-Za-z_])")
_EQ_ID_RE = re.compile(r"^eq:[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+$")
_SYMBOL_DEF_RE = re.compile(r"^\|\s*`?\$?([A-Za-z\\\u0370-\u03ff][A-Za-z0-9_\\{}(),.^'*\-]*)\$?`?\s*\|\s*([^|]+)\|\s*([^|]*)\|")
_MD_HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.+?)\s*$")
_MD_SEP_ROW_RE = re.compile(r"^\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?$")
_SYMBOL_HEADING_RE = re.compile(r"(?:符号|记号|变量|参数表|symbol|notation|nomenclature|variable|glossary)", re.I)
_SYM_COL0_HDR_RE = re.compile(r"(?:符号|记号|变量|参数|symbol|notation|var(?:iable)?|param(?:eter)?)", re.I)
_SYM_DESC_HDR_RE = re.compile(
    r"(?:含义|意义|说明|描述|定义|名称|单位|量纲|meaning|desc(?:ription)?|def(?:inition)?|unit|dimension|interpretation)",
    re.I,
)
_SYM_TOKEN_RE = re.compile(r"^[A-Za-z\\\u0370-\u03ff][A-Za-z0-9_\\{}(),.^'*\-]*$")
_SYM_HEADER_WORDS = frozenset({"symbol", "符号", "---", "variable", "变量", "notation", "记号", "parameter", "参数"})
_PLACEHOLDER_RE = re.compile(r"^(?:todo|tbd|待补充|无|none|n/a|figure|image|图片\d*)$", re.I)


def _split_md_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", stripped)]


def _normalize_symbol_cell(raw_cell: str) -> tuple[str | None, bool]:
    """Strip surrounding `$...$` and backtick wrappers and validate as a math symbol token."""
    cell = raw_cell.strip()
    had_markup = False
    while len(cell) >= 2:
        if cell.startswith("$$") and cell.endswith("$$") and len(cell) > 4:
            cell = cell[2:-2].strip()
            had_markup = True
        elif (cell[0] == "$" and cell[-1] == "$") or (cell[0] == "`" and cell[-1] == "`"):
            cell = cell[1:-1].strip()
            had_markup = True
        else:
            break
    if not cell or cell.lower() in _SYM_HEADER_WORDS or re.fullmatch(r"[-:\s]+", cell):
        return None, had_markup
    if not _SYM_TOKEN_RE.fullmatch(cell):
        return None, had_markup
    return cell, had_markup


def _is_symbol_table_header(header_cells: list[str]) -> bool:
    if len(header_cells) < 2:
        return False
    col0 = header_cells[0]
    rest = " ".join(header_cells[1:])
    return bool(_SYM_COL0_HDR_RE.search(col0) and _SYM_DESC_HDR_RE.search(rest))


def _extract_symbol_table_rows(text: str) -> list[tuple[str, str]]:
    """Extract (normalized_symbol, meaning_unit_signature) pairs from notation/symbol Markdown tables only."""
    lines = text.splitlines()
    out: list[tuple[str, str]] = []
    in_symbol_section = False
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        stripped = raw.strip()
        hm = _MD_HEADING_RE.match(stripped)
        if hm:
            in_symbol_section = bool(_SYMBOL_HEADING_RE.search(hm.group(1)))
            i += 1
            continue
        if not stripped.startswith("|") or stripped.count("|") < 2:
            i += 1
            continue
        # Collect contiguous Markdown table block.
        block: list[str] = []
        while i < n and lines[i].strip().startswith("|") and lines[i].strip().count("|") >= 2:
            block.append(lines[i].strip())
            i += 1
        has_header = len(block) >= 2 and bool(_MD_SEP_ROW_RE.fullmatch(block[1]))
        if has_header:
            header_cells = _split_md_row(block[0])
            if not (_is_symbol_table_header(header_cells) or in_symbol_section):
                continue
            data_rows = block[2:]
            require_markup = False
        else:
            # Headerless bare pipe rows (e.g. minimal fixtures): accept under a symbol heading
            # or when the first column explicitly uses `$...$` / `` `...` `` symbol markup in a >=3-col row.
            data_rows = block
            require_markup = not in_symbol_section
        for row_line in data_rows:
            if _MD_SEP_ROW_RE.fullmatch(row_line):
                continue
            cells = _split_md_row(row_line)
            if len(cells) < 2:
                continue
            if require_markup and len(cells) < 3:
                continue
            sym, had_markup = _normalize_symbol_cell(cells[0])
            if not sym:
                continue
            if require_markup and not had_markup:
                continue
            meaning = re.sub(r"\s+", " ", cells[1].strip()).lower()
            unit = re.sub(r"\s+", " ", cells[2].strip()).lower() if len(cells) >= 3 else ""
            if not meaning or re.fullmatch(r"[-:\s]+", meaning):
                continue
            sig = f"{meaning}|{unit}" if unit else meaning
            out.append((sym, sig))
    return out


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _raw_data_dir(work_root: Path) -> Path:
    """Resolve raw data directory at workspace/产物/原始数据 or work/data."""
    candidate = work_root.parent / "产物" / "原始数据"
    if candidate.is_dir():
        return candidate
    return work_root / "data"


def _emit(check: str, status: str, issues: list[str], advisories: list[str] | None = None, **extra: Any) -> int:
    payload = {
        "check": check,
        "status": status,
        "issues": issues,
        "advisories": advisories or [],
        **extra,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if status in ("PASS", "ADVISORY", "NOT_APPLICABLE"):
        return 0
    if status in ("NEEDS_INPUT", "UNVERIFIED"):
        return 2
    return 1


def check_task_contract_issues(root: Path) -> int:
    """Run task-contract structural and anchor validation once at U1 exit."""
    contract_path = root / "reports" / "TASK_CONTRACT.json"
    if not contract_path.is_file():
        return _emit("task_contract_issues", "NEEDS_INPUT", ["缺少 reports/TASK_CONTRACT.json"])
    issues = list(task_contract_issues(root))
    if any("缺失或不可读" in issue or "结构错误" in issue for issue in issues):
        return _emit("task_contract_issues", "NEEDS_INPUT", issues)
    return _emit("task_contract_issues", "FAIL" if issues else "PASS", issues)


def check_literature_ledger(root: Path) -> int:
    """Reject unusable records at intake without fetching sources again."""
    path = root / "reports/LITERATURE_LEDGER.json"
    if not path.is_file():
        return _emit("literature_ledger", "NOT_APPLICABLE", [])
    data = _read_json(path)
    entries = data.get("entries") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not entries:
        return _emit("literature_ledger", "FAIL", ["文献台账缺少非空 entries 列表"])
    issues = []
    keys, dois = set(), set()
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            issues.append(f"文献条目 {i} 不是有效对象")
            continue
        key = str(entry.get("cite_key") or "").strip()
        if not key or key in keys or not str(entry.get("title") or "").strip():
            issues.append(f"文献条目 {i} 缺少唯一引用键或标题")
        keys.add(key)
        if entry.get("verified") is not True or entry.get("retracted", False) is not False:
            issues.append(f"文献 {key} 未完成验真或已撤稿")
        doi = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(entry.get("doi") or "").strip().lower())
        if doi and doi in dois:
            issues.append(f"文献 {key} 重复登记 DOI {doi}")
        dois.add(doi)
    return _emit("literature_ledger", "FAIL" if issues else "PASS", issues, checked=len(entries))


def check_intake_probes(root: Path) -> int:
    """Validate contest profile lock, sequential questions, OCR probes, and reverse number coverage."""
    contract = _read_json(root / "reports" / "TASK_CONTRACT.json")
    if not isinstance(contract, dict):
        return _emit("intake_probes", "NEEDS_INPUT", ["缺少或无法解析 reports/TASK_CONTRACT.json"])

    issues: list[str] = []
    advisories: list[str] = []

    profile = contract.get("contest_profile")
    if not isinstance(profile, dict):
        issues.append("TASK_CONTRACT.json 缺少 contest_profile 对象")
    else:
        for key in ("template", "lang", "page_width_mm", "ai_statement_mode", "code_comment_lang"):
            val = profile.get(key)
            if val is None or str(val).strip() == "":
                issues.append(f"contest_profile 缺少必填字段: {key}")
        width = profile.get("page_width_mm")
        if isinstance(width, (int, float)) and not (80.0 <= float(width) <= 250.0):
            issues.append(f"contest_profile.page_width_mm 超出合理区间: {width}")

    problems = contract.get("problems") or contract.get("sub_problems") or contract.get("questions")
    if isinstance(problems, list) and problems:
        nums: list[int] = []
        for idx, item in enumerate(problems, 1):
            if isinstance(item, dict):
                raw_id = str(item.get("id") or item.get("index") or idx)
                m = re.search(r"(\d+)", raw_id)
                if m:
                    nums.append(int(m.group(1)))
        if nums and nums != list(range(1, len(nums) + 1)):
            issues.append(f"题号不连续: {nums}")

    ocr_probe = _read_json(root / "reports" / "INTAKE_PROBES.json")
    if isinstance(ocr_probe, dict):
        if ocr_probe.get("page_count_mismatch"):
            issues.append("OCR 页数校验不一致，需复核原始 PDF")
        if ocr_probe.get("dual_read_conflicts"):
            issues.append(f"OCR 双读存在冲突项: {len(ocr_probe['dual_read_conflicts'])}")

    raw_dir = _raw_data_dir(root)
    if raw_dir.is_dir():
        contract_text = json.dumps(contract, ensure_ascii=False)
        contract_nums = set(_NUMBER_RE.findall(contract_text))
        for txt_path in sorted(raw_dir.glob("*.txt")) + sorted(raw_dir.glob("*.md")):
            raw_text = txt_path.read_text(encoding="utf-8", errors="replace")
            raw_nums = {n for n in _NUMBER_RE.findall(raw_text) if len(n) >= 2 and not n.startswith("202")}
            if raw_nums:
                covered = len(raw_nums & contract_nums)
                ratio = covered / len(raw_nums)
                if ratio < 0.35:
                    advisories.append(
                        f"{txt_path.name} 关键数值在 TASK_CONTRACT.json 覆盖率偏低 ({covered}/{len(raw_nums)})"
                    )

    if issues:
        return _emit("intake_probes", "FAIL", issues, advisories)
    if advisories:
        return _emit("intake_probes", "ADVISORY", [], advisories)
    return _emit("intake_probes", "PASS", [])


def check_figure_manifest_nonbare(root: Path) -> int:
    """Verify attached problem images are described with non-empty, non-placeholder captions."""
    raw_dir = _raw_data_dir(root)
    raw_images = [p for p in raw_dir.rglob("*") if p.is_file() and p.suffix.lower() in _IMAGE_EXTS] if raw_dir.is_dir() else []
    manifest = _read_json(root / "reports" / "FIGURE_MANIFEST.json")
    contract = _read_json(root / "reports" / "TASK_CONTRACT.json")

    declared: list[dict[str, Any]] = []
    if isinstance(manifest, dict) and isinstance(manifest.get("items"), list):
        declared = [x for x in manifest["items"] if isinstance(x, dict)]
    elif isinstance(contract, dict) and isinstance(contract.get("attachments_figures"), list):
        declared = [x for x in contract["attachments_figures"] if isinstance(x, dict)]

    if not raw_images and not declared:
        return _emit("figure_manifest_nonbare", "NOT_APPLICABLE", [])
    if raw_images and not declared:
        return _emit(
            "figure_manifest_nonbare",
            "NEEDS_INPUT",
            [f"原始数据含 {len(raw_images)} 张图片附件，但缺少非裸图清单 (FIGURE_MANIFEST.json)"],
        )

    issues: list[str] = []
    for idx, item in enumerate(declared, 1):
        desc = str(item.get("description") or item.get("summary") or item.get("caption") or "").strip()
        if len(desc) < 8 or _PLACEHOLDER_RE.match(desc):
            issues.append(f"附件图第 {idx} 项说明为空或占位文本: {desc!r}")
    return _emit("figure_manifest_nonbare", "PASS" if not issues else "FAIL", issues)


def check_data_profile(root: Path) -> int:
    """Verify tabular attachments are summarized in reports/DATA_PROFILE.json."""
    raw_dir = _raw_data_dir(root)
    data_files = [p for p in raw_dir.rglob("*") if p.is_file() and p.suffix.lower() in _DATA_EXTS] if raw_dir.is_dir() else []
    profile_path = root / "reports" / "DATA_PROFILE.json"
    if not data_files and not profile_path.is_file():
        return _emit("data_profile", "NOT_APPLICABLE", [])
    if data_files and not profile_path.is_file():
        return _emit(
            "data_profile",
            "NEEDS_INPUT",
            [f"检测到 {len(data_files)} 个原始数据文件，但缺少 reports/DATA_PROFILE.json"],
        )
    data = _read_json(profile_path)
    if not isinstance(data, dict):
        return _emit("data_profile", "FAIL", ["reports/DATA_PROFILE.json 不是合法 JSON 对象"])
    datasets = data.get("datasets") or data.get("files") or data.get("tables")
    if not isinstance(datasets, list) or not datasets:
        return _emit("data_profile", "FAIL", ["DATA_PROFILE.json 缺少非空 datasets/files/tables 列表"])
    return _emit("data_profile", "PASS", [], dataset_count=len(datasets))


def check_modeling_probes(root: Path) -> int:
    """Check U2 modeling dimension/boundary probes and scan cross-question symbol collisions."""
    design_files = [
        p for p in (
            root / "reports" / "MODEL_DESIGN.md",
            root / "reports" / "ANALYSIS_MODELING_REPORT.md",
            root / "reports" / "DERIVATION_LEDGER.md",
        )
        if p.is_file()
    ]
    for models_dir in (root / "reports" / "models", root / "models"):
        if models_dir.is_dir():
            design_files.extend(sorted(models_dir.glob("*.md")))
    if not design_files:
        return _emit("modeling_probes", "NEEDS_INPUT", ["缺少 U2 建模文档 (reports/MODEL_DESIGN.md 或 reports/models/*.md)"])

    issues: list[str] = []
    advisories: list[str] = []

    symbol_defs: dict[str, set[str]] = {}
    for path in design_files:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        for sym, sig in _extract_symbol_table_rows(text):
            symbol_defs.setdefault(sym, set()).add(sig)

    for sym, defs in sorted(symbol_defs.items()):
        if len(defs) > 1:
            issues.append(f"跨问/跨文件符号撞名冲突 `{sym}`: {sorted(defs)[:3]}")

    probes_doc = _read_json(root / "reports" / "MODEL_PROBES.json")
    if isinstance(probes_doc, dict):
        if probes_doc.get("degenerate_solution_detected"):
            issues.append("建模探针检出松弛退化解，需收紧约束或重新定式")
        if probes_doc.get("unexplained_physical_anomaly"):
            issues.append("建模探针存在未解释的物理异常或越界，需先排查输入离散化、守恒律与初始假设")
        if probes_doc.get("dimension_errors"):
            issues.append(f"建模探针检出量纲错误: {len(probes_doc['dimension_errors'])} 项")
        comparisons = probes_doc.get("candidate_comparisons")
        if comparisons is not None:
            if not isinstance(comparisons, list) or not comparisons:
                issues.append("MODEL_PROBES.json 的 candidate_comparisons 必须是非空列表")
            else:
                for idx, comp in enumerate(comparisons, 1):
                    if not isinstance(comp, dict):
                        issues.append(f"candidate_comparisons[{idx}] 必须是对象")
                        continue
                    cid = str(comp.get("id") or comp.get("topic") or f"#{idx}")
                    if comp.get("unresolved_anomaly") is True:
                        issues.append(f"候选假设对照 `{cid}` 存在未解决的物理或数值异常")
                    cands = comp.get("candidates")
                    if cands is not None and (not isinstance(cands, list) or len(cands) < 2):
                        issues.append(f"候选假设对照 `{cid}` 至少需对比 2 组候选方案")
                    if comp.get("selected") and not str(comp.get("rationale") or "").strip():
                        issues.append(f"候选假设对照 `{cid}` 指定了主选方案但缺少选用依据 rationale")
    else:
        advisories.append("未提供 reports/MODEL_PROBES.json，仅完成符号表与文档扫描")

    _check_u2_artifact_count_consistency(root, probes_doc if isinstance(probes_doc, dict) else None, issues)

    if issues:
        return _emit("modeling_probes", "FAIL", issues, advisories)
    if advisories:
        return _emit("modeling_probes", "ADVISORY", [], advisories)
    return _emit("modeling_probes", "PASS", [])


def _extract_declared_int(doc: dict, keys: tuple[str, ...]) -> int | None:
    containers = [doc]
    for sub in ("summary", "derivation_summary", "verification_summary", "counts"):
        val = doc.get(sub)
        if isinstance(val, dict):
            containers.append(val)
    for box in containers:
        for key in keys:
            raw = box.get(key)
            if isinstance(raw, int) and not isinstance(raw, bool):
                return raw
    return None


def _check_entry_verified(val: Any) -> bool:
    if not isinstance(val, dict):
        return False
    if "verified" in val:
        return val.get("verified") is True
    return val.get("ok") is True


def _check_u2_artifact_count_consistency(
    root: Path,
    probes_doc: dict | None,
    issues: list[str],
) -> None:
    """Catch count contradictions across DERIVATION_INDEX.json, MODEL_PROBES.json, and U2_DIGEST.json."""
    index_doc = _read_json(root / "reports" / "DERIVATION_INDEX.json")
    equations = index_doc.get("equations") if isinstance(index_doc, dict) else None
    if not isinstance(equations, dict) or not equations:
        return

    actual_eq = len(equations)
    actual_dim = 0
    actual_prop = 0
    for entry in equations.values():
        if not isinstance(entry, dict):
            continue
        checks = entry.get("checks") if isinstance(entry.get("checks"), dict) else {}
        dim_chk = checks.get("check_dimensions") if isinstance(checks.get("check_dimensions"), dict) else {}
        if entry.get("dimensions_verified") is True or _check_entry_verified(dim_chk):
            actual_dim += 1
        has_prop_check = any(
            _check_entry_verified(v)
            for k, v in checks.items()
            if k == "check_property" or str(k).startswith("check_property:")
        )
        if entry.get("properties_verified") is True or has_prop_check:
            actual_prop += 1

    dim_keys = ("dimensions_verified_count", "dimensions_checked_count", "dim_verified_count", "dimensions_verified")
    prop_keys = ("properties_verified_count", "property_verified_count", "prop_verified_count", "properties_verified")
    eq_keys = ("equations_count", "total_equations", "equation_count")

    digest_doc = _read_json(root / "reports" / "U2_DIGEST.json")
    for label, doc in (("MODEL_PROBES.json", probes_doc), ("U2_DIGEST.json", digest_doc if isinstance(digest_doc, dict) else None)):
        if not isinstance(doc, dict):
            continue
        dec_eq = _extract_declared_int(doc, eq_keys)
        if dec_eq is not None and dec_eq != actual_eq:
            issues.append(f"{label} 声明公式总数={dec_eq}，但 DERIVATION_INDEX.json 实际为 {actual_eq}，请同步修正")
        dec_dim = _extract_declared_int(doc, dim_keys)
        if dec_dim is not None and dec_dim != actual_dim:
            issues.append(f"{label} 声明量纲核验数={dec_dim}，但 DERIVATION_INDEX.json 实际为 {actual_dim}，请同步修正")
        dec_prop = _extract_declared_int(doc, prop_keys)
        if dec_prop is not None and dec_prop != actual_prop:
            issues.append(f"{label} 声明性质核验数={dec_prop}，但 DERIVATION_INDEX.json 实际为 {actual_prop}，请同步修正")

    if isinstance(digest_doc, dict):
        notes_blob = str(digest_doc.get("notes") or "")
        if notes_blob:
            m_dim = re.search(r"(\d+)\s*条通过量纲(?:检查|核验)", notes_blob)
            if m_dim and int(m_dim.group(1)) != actual_dim:
                issues.append(
                    f"U2_DIGEST.json notes 声明 {m_dim.group(1)} 条通过量纲检查，但 DERIVATION_INDEX.json 实际为 {actual_dim} 条"
                )
            m_prop = re.search(r"(\d+)\s*条通过性质(?:检查|核验)", notes_blob)
            if m_prop and int(m_prop.group(1)) != actual_prop:
                issues.append(
                    f"U2_DIGEST.json notes 声明 {m_prop.group(1)} 条通过性质检查，但 DERIVATION_INDEX.json 实际为 {actual_prop} 条"
                )


def check_derivation_ledger_schema(root: Path) -> int:
    """Verify DERIVATION_LEDGER.md and DERIVATION_INDEX.json carry verified eq_id stamps."""
    ledger_md = root / "reports" / "DERIVATION_LEDGER.md"
    index_path = root / "reports" / "DERIVATION_INDEX.json"
    if not ledger_md.is_file() and not index_path.is_file():
        return _emit(
            "derivation_ledger_schema",
            "NEEDS_INPUT",
            ["缺少 reports/DERIVATION_LEDGER.md 与 reports/DERIVATION_INDEX.json"],
        )

    issues: list[str] = []
    if not ledger_md.is_file() or len(ledger_md.read_text(encoding="utf-8-sig", errors="replace").strip()) < 20:
        issues.append("reports/DERIVATION_LEDGER.md 缺失或内容过短")

    idx = _read_json(index_path)
    if not isinstance(idx, dict):
        issues.append("reports/DERIVATION_INDEX.json 缺失或不是合法 JSON")
        return _emit("derivation_ledger_schema", "FAIL", issues)

    equations = idx.get("equations")
    if not isinstance(equations, dict) or not equations:
        issues.append("DERIVATION_INDEX.json 缺少非空 equations 映射")
    else:
        hashes = derivation_hashes(ledger_md)
        for eq_id in sorted(hashes.keys() - equations.keys()):
            issues.append(f"{eq_id} 未登记核验结果")
        for eq_id, entry in equations.items():
            if not _EQ_ID_RE.match(str(eq_id)):
                issues.append(f"公式编号不符合 eq:<scope>:<name> 规范: {eq_id}")
            issues.extend(derivation_issues(eq_id, entry, hashes))

    return _emit("derivation_ledger_schema", "PASS" if not issues else "FAIL", issues)


_HANDLERS = {
    "task_contract_issues": check_task_contract_issues,
    "literature_ledger": check_literature_ledger,
    "intake_probes": check_intake_probes,
    "figure_manifest_nonbare": check_figure_manifest_nonbare,
    "data_profile": check_data_profile,
    "modeling_probes": check_modeling_probes,
    "derivation_ledger_schema": check_derivation_ledger_schema,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="U1/U2 deterministic gate checks")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", required=True, choices=sorted(_HANDLERS))
    args = ap.parse_args(argv)
    return _HANDLERS[args.check](args.root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
