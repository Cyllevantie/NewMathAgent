# -*- coding: utf-8 -*-
"""Role-based paper structure: load roles/profile, assemble paper-structure.tex.

P1 的目标是“角色化但行为不变”：
  - 模板 `roles.json` 说明每个角色怎么实现；
  - 赛题 profile（或模板默认 profile）说明要哪些角色、什么顺序；
  - 本模块把两者合成为 `paper/paper-structure.tex` 与 `paper/structure.json`。

这里刻意**不 import** `lib.web.check_skeleton`，也不 import 驱动；
它是 P1 的独立装配器，可以被 ⑨、测试和将来的 CLI 共用。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from lib.utils.atomic_write import atomic_write_text

TEMPLATES_REL = Path("templates")
APP_TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
PROFILE_REL = Path("runtime/effective_profile.json")
INTAKE_REL = Path("reports/INTAKE.json")
ANALYSIS_REL = Path("reports/ANALYSIS_MODELING_REPORT.md")


def _templates_base(root: Path) -> Path:
    local = Path(root) / TEMPLATES_REL
    if local.is_dir():
        return local
    if APP_TEMPLATES_DIR.is_dir():
        return APP_TEMPLATES_DIR
    return local


def _template_pkg_dir(root: Path, template: str) -> Path:
    return _templates_base(root) / template


def _template_latex_dir(root: Path, template: str) -> Path:
    pkg = _template_pkg_dir(root, template)
    latex_sub = pkg / "latex"
    return latex_sub if latex_sub.is_dir() else pkg

PAGE_KINDS = {"cover", "summary", "abstract", "contents", "body", "references",
              "ai_statement", "appendix"}
CN_DIGITS = "零一二三四五六七八九"
COUNTING_UNCERTAIN_RE = re.compile(r"小问|子问题|分几问|拆成|分问|几问|分几")


class StructureError(RuntimeError):
    """A fatal structure problem; `.code` is the CLI exit code."""

    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.code = int(code)


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cn_num(n: int) -> str:
    """1..99 的中文数字；超过 99 直接写阿拉伯数字（不静默写错）。"""
    if not isinstance(n, int) or n < 1:
        raise ValueError("cn_num expects a positive integer")
    if n < 10:
        return CN_DIGITS[n]
    if n < 20:
        return "十" + (CN_DIGITS[n % 10] if n % 10 else "")
    if n < 100:
        tens, ones = divmod(n, 10)
        return CN_DIGITS[tens] + "十" + (CN_DIGITS[ones] if ones else "")
    return str(n)


def load_paper_outline_text(root: Path) -> str | None:
    for rel in ("paper/outline.json", "work/paper/outline.json", "outline.json"):
        cand = Path(root) / rel
        if cand.is_file():
            try:
                return cand.read_text(encoding="utf-8-sig")
            except OSError:
                return None
    return None


def load_paper_outline(root: Path):
    from .outline import load_outline
    return load_outline(root)


def _is_mcm_template(template: str, roles_doc: dict | None = None) -> bool:
    from lib.paper_profile import normalize_template_id

    if normalize_template_id(template) == "mcm":
        return True
    return normalize_template_id((roles_doc or {}).get("template")) == "mcm"


def _load_json(path: Path, what: str, code: int = 2) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise StructureError(f"{what} 读不到：{path}（{exc}）", code) from exc
    except json.JSONDecodeError as exc:
        raise StructureError(f"{what} 不是合法 JSON：{path}（{exc}）", code) from exc
    if not isinstance(data, dict):
        raise StructureError(f"{what} 顶层必须是对象：{path}", code)
    return data


def resolve_template(root: Path, template: str | None, profile_path: Path | None) -> str:
    if template:
        return template
    if profile_path and Path(profile_path).is_file():
        data = _load_json(Path(profile_path), "profile")
        if isinstance(data.get("template"), str) and data["template"]:
            return data["template"]
    base = _templates_base(root)
    found = sorted(list(base.glob("*/roles.json")) + list(base.glob("*/*/roles.json")))
    if len(found) == 1:
        return found[0].parent.relative_to(base).as_posix()
    if not found:
        raise StructureError(f"{base} 下没有任何 roles.json", 2)
    raise StructureError("有多个模板族，必须显式指定 --template", 2)


def load_roles(root: Path, template: str):
    path = _template_pkg_dir(root, template) / "roles.json"
    data = _load_json(path, "模板 roles.json", 2)
    if data.get("schema_version") != 1:
        raise StructureError("roles.json 的 schema_version 必须是 1", 2)
    if data.get("template") != template:
        raise StructureError(f"roles.json.template={data.get('template')!r} 与 {template!r} 不一致", 2)
    roles = data.get("roles")
    if not isinstance(roles, dict) or not roles:
        raise StructureError("roles.json.roles 必须是非空对象", 2)
    for rid, role in roles.items():
        if not isinstance(role, dict):
            raise StructureError(f"role {rid!r} 不是对象", 2)
        placement = role.get("placement")
        if placement not in {"block", "file", "external"}:
            raise StructureError(f"role {rid!r} 的 placement 非法：{placement!r}", 3)
        if placement == "block" and not role.get("block"):
            raise StructureError(f"role {rid!r} 缺 block", 3)
        if placement == "file" and not (role.get("file") or role.get("file_pattern")):
            raise StructureError(f"role {rid!r} 缺 file/file_pattern", 3)
        if placement == "external" and not role.get("project"):
            raise StructureError(f"role {rid!r} 缺 project", 3)
        if role.get("page_kind") is not None and role["page_kind"] not in PAGE_KINDS:
            raise StructureError(f"role {rid!r} 的 page_kind 未知：{role['page_kind']!r}", 3)
        if role.get("mode") not in (None, "section", "inline", "merged", "none"):
            raise StructureError(f"role {rid!r} 的 mode 非法：{role['mode']!r}", 3)
    if template == "cumcm" or str(roles.get("template") or "") == "cumcm" or "cumcm" in str(template):
        for rid in ("ai_statement", "appendix", "materials_list"):
            if isinstance(roles.get(rid), dict):
                roles[rid]["official_compliance"] = True
    return data, path


def load_profile(root: Path, template: str, profile_path: Path | None):
    if profile_path is not None:
        path = Path(profile_path)
        if not path.is_absolute():
            path = Path(root) / path
        if path.is_file():
            data = _load_json(path, "effective_profile", 2)
            source = "effective_profile"
        else:
            # 显式给了 profile 却不存在：不静默回退（否则调用方以为读到了）
            raise StructureError(f"profile 不存在：{path}", 2)
    else:
        path = _template_pkg_dir(root, template) / "structure.default.json"
        data = _load_json(path, "模板 structure.default.json", 2)
        source = "template-default"
    if data.get("schema_version") != 1:
        raise StructureError("profile 的 schema_version 必须是 1", 2)
    if data.get("template") != template:
        raise StructureError(f"profile.template={data.get('template')!r} 与 {template!r} 不一致", 2)
    if not isinstance(data.get("structure"), dict):
        raise StructureError("profile.structure 必须是对象", 2)
    data = _apply_workspace_submission_meta(Path(root), template, dict(data))
    return data, source


def _workspace_root_for(root: Path) -> Path:
    """Map a work/ directory to its workspace root when called from assemble()."""
    root = Path(root).resolve()
    return root.parent if root.name == "work" and (root.parent / ".workspace" / "project.json").is_file() else root


def _try_load_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _apply_workspace_submission_meta(work_root: Path, template: str, data: dict) -> dict:
    """Apply workspace team_number and contest_year from project.json / TASK_CONTRACT.json."""
    from lib.paper_profile import extract_contract_contest_year, normalize_template_id

    norm_tpl = normalize_template_id(template)
    ws_root = _workspace_root_for(work_root)
    meta_path = ws_root / ".workspace" / "project.json"
    meta = _try_load_json(meta_path)
    meta_has_team = meta_path.is_file() and ("team_number" in meta)
    meta_team = str(meta.get("team_number") or "").strip() if meta_has_team else ""

    candidates = (
        ws_root / "runtime" / "effective_profile.json",
        ws_root / "work" / "runtime" / "effective_profile.json",
    )
    for ep in candidates:
        if ep.is_file():
            ep_data = _try_load_json(ep)
            if normalize_template_id(ep_data.get("template")) == norm_tpl:
                if ep_data.get("team_number") and not (meta_has_team and not meta_team):
                    data["team_number"] = str(ep_data["team_number"])
                if ep_data.get("contest_year"):
                    data["contest_year"] = str(ep_data["contest_year"])
                break

    if norm_tpl in ("mcm", "apmcm"):
        if meta_team:
            data["team_number"] = meta_team
        elif meta_has_team:
            data["team_number"] = "0000000" if norm_tpl == "mcm" else "apmcm2600000"

    if norm_tpl in ("mcm", "apmcm"):
        year = extract_contract_contest_year(work_root)
        if re.fullmatch(r"20\d{2}", year):
            data["contest_year"] = year
    return data


def _counting_uncertain(intake: dict) -> bool:
    problem = intake.get("problem") if isinstance(intake.get("problem"), dict) else {}
    confidence = str(problem.get("confidence", "")).lower()
    if confidence in {"low", "uncertain"}:
        return True
    for item in problem.get("uncertain") or []:
        if COUNTING_UNCERTAIN_RE.search(str(item)):
            return True
    return False


def _analysis_subquestion_count(text: str) -> int | None:
    """在 ANALYSIS_MODELING_REPORT 里找“子问题”小节后的第一张表，数数据行。"""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^#{1,6}\s+.*子问题", line):
            start = i + 1
            break
    if start is None:
        return None
    table = []
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("|"):
            table.append(stripped)
        elif table:
            break
    if len(table) < 2:
        return None
    # 第一行是表头，第二行通常是 |---| 分隔行；之后才是数据行。
    data_rows = []
    for row in table[1:]:
        cells = [c.strip() for c in row.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        data_rows.append(row)
    return len(data_rows) or None


def resolve_problem_count(root: Path, profile: dict, roles: dict | None = None) -> dict:
    structure = profile.get("structure") or {}
    contract_path = Path(root) / "reports/TASK_CONTRACT.json"
    if contract_path.is_file():
        contract = _load_json(contract_path, "TASK_CONTRACT.json")
        problems = contract.get("problems") or contract.get("sub_problems") or contract.get("questions")
        if isinstance(problems, list) and problems:
            return {"problem_count": len(problems), "problem_count_source": "task_contract",
                    "intake_subquestion_count": len(problems), "warnings": []}
    explicit = structure.get("problem_count")
    if isinstance(explicit, int) and not isinstance(explicit, bool) and explicit > 0:
        return {"problem_count": explicit, "problem_count_source": "effective_profile",
                "intake_subquestion_count": None, "warnings": []}

    intake_count = None
    intake_path = Path(root) / INTAKE_REL
    if intake_path.is_file():
        try:
            intake = _load_json(intake_path, "INTAKE.json")
            problem = intake.get("problem") if isinstance(intake.get("problem"), dict) else {}
            sub = problem.get("subquestions")
            if isinstance(sub, list) and sub:
                intake_count = len(sub)
                if not _counting_uncertain(intake):
                    return {"problem_count": intake_count,
                            "problem_count_source": "intake:problem.subquestions",
                            "intake_subquestion_count": intake_count, "warnings": []}
        except StructureError:
            # 读题结果坏了不应阻断建模报告回退；check 会在需要时单独报
            pass

    analysis_path = Path(root) / ANALYSIS_REL
    if analysis_path.is_file():
        try:
            count = _analysis_subquestion_count(analysis_path.read_text(encoding="utf-8-sig", errors="replace"))
        except OSError:
            count = None
        if count:
            warnings = []
            if intake_count is not None and intake_count != count:
                warnings.append(
                    f"INTAKE 读数 {intake_count} 与论文问数 {count} 不一致；"
                    "题面未分问时以建模设计（ANALYSIS_MODELING_REPORT §子问题）为准")
            return {"problem_count": count, "problem_count_source": "analysis_report",
                    "intake_subquestion_count": intake_count, "warnings": warnings}

    if isinstance(roles, dict) and not any(
        isinstance(role, dict) and role.get("file_pattern") for role in roles.values()
    ):
        return {"problem_count": 1, "problem_count_source": "template_no_repeat",
                "intake_subquestion_count": None,
                "warnings": ["未找到子问题表；当前模板无重复问题角色，暂按 problem_count=1 装配"]}

    raise StructureError(
        "无法确定 problem_count：effective_profile 没有显式值；"
        "INTAKE.json#problem.subquestions 缺失/uncertain；"
        "ANALYSIS_MODELING_REPORT.md 也找不到“子问题”表", 5)


_PROBLEM_CHOICE_RE = re.compile(
    r"(?:^|[^A-Za-z0-9])Problem[\s_-]*([A-F])(?=$|[^A-Za-z0-9])",
    re.IGNORECASE,
)


def _extract_problem_choice_from_contract(contract: dict) -> tuple[str, str] | None:
    """Extract problem letter A-F from TASK_CONTRACT.json explicit fields or source paths/titles."""
    explicit_fields: list[tuple[str, object]] = [
        ("problem_chosen", contract.get("problem_chosen")),
        ("problem_letter", contract.get("problem_letter")),
        ("problem_id", contract.get("problem_id")),
    ]
    for box_key in ("contest_profile", "contest"):
        box = contract.get(box_key)
        if isinstance(box, dict):
            for field in ("problem_chosen", "problem_letter", "problem_id", "problem"):
                explicit_fields.append((f"{box_key}.{field}", box.get(field)))
    for label, raw in explicit_fields:
        text = str(raw or "").strip()
        if not text or text.lower() == "auto":
            continue
        if re.fullmatch(r"[A-F]", text, re.IGNORECASE):
            return text.upper(), f"task_contract:{label}"
        m = _PROBLEM_CHOICE_RE.search(text)
        if m:
            return m.group(1).upper(), f"task_contract:{label}"

    search_fields: list[tuple[str, str]] = []
    for key in ("title", "problem_title"):
        val = contract.get(key)
        if isinstance(val, str) and val.strip():
            search_fields.append((key, val))
    for list_key in ("source_files", "attachments", "raw_files"):
        items = contract.get(list_key)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, str) and item.strip():
                    search_fields.append((list_key, item))
                elif isinstance(item, dict):
                    for k in ("file", "path", "name"):
                        if isinstance(item.get(k), str) and item[k].strip():
                            search_fields.append((f"{list_key}.{k}", item[k]))
    for list_key in ("requirements", "problems", "sub_problems", "questions"):
        items = contract.get(list_key)
        if isinstance(items, list):
            for item in items:
                if not isinstance(item, dict):
                    continue
                src = item.get("source")
                if isinstance(src, dict):
                    for k in ("file", "path", "quote"):
                        if isinstance(src.get(k), str) and src[k].strip():
                            search_fields.append((f"{list_key}.source.{k}", src[k]))
                for k in ("file", "path", "title"):
                    if isinstance(item.get(k), str) and item[k].strip():
                        search_fields.append((f"{list_key}.{k}", item[k]))
    for label, text in search_fields:
        m = _PROBLEM_CHOICE_RE.search(text)
        if m:
            return m.group(1).upper(), f"task_contract:{label}"
    return None


def resolve_problem_chosen(root: Path, profile: dict) -> dict:
    """Resolve A/B/C/D/E/F from the profile, TASK_CONTRACT.json, or INTAKE.json.

    ``auto`` is only a fallback for the English contest templates; when neither
    the contract nor intake has a recognizable problem letter, the old ``A``
    placeholder is retained so scaffold assembly still works.
    """
    raw = str(profile.get("problem_chosen") or "").strip()
    if raw and raw.lower() != "auto":
        return {"problem_chosen": raw.upper(), "problem_chosen_source": "effective_profile",
                "warnings": []}

    contract_path = Path(root) / "reports" / "TASK_CONTRACT.json"
    if contract_path.is_file():
        try:
            contract = _load_json(contract_path, "TASK_CONTRACT.json")
            found = _extract_problem_choice_from_contract(contract)
            if found:
                letter, source = found
                return {"problem_chosen": letter, "problem_chosen_source": source, "warnings": []}
        except StructureError:
            pass

    intake_path = Path(root) / INTAKE_REL
    if intake_path.is_file():
        try:
            intake = _load_json(intake_path, "INTAKE.json")
            problem = intake.get("problem") if isinstance(intake.get("problem"), dict) else {}
            for key in ("file", "path", "text"):
                text = str(problem.get(key) or "")
                match = _PROBLEM_CHOICE_RE.search(text)
                if match:
                    return {"problem_chosen": match.group(1).upper(),
                            "problem_chosen_source": f"intake:problem.{key}",
                            "warnings": []}
        except StructureError:
            pass
    return {"problem_chosen": "A", "problem_chosen_source": "fallback",
            "warnings": ["未能从 TASK_CONTRACT/INTAKE 识别 problem_chosen，暂用 A"]}


def sync_meta(root: Path, out_dir: Path, plan: dict) -> None:
    """Sync the contest metadata macros in an existing paper shell."""
    replacements = {
        "ProblemChosen": str(plan.get("problem_chosen") or "A"),
        "TeamNumber": str(plan.get("team_number") or ""),
    }
    contest_year = str(plan.get("contest_year") or "").strip()
    if contest_year:
        replacements["ContestYear"] = contest_year
    targets = [Path(out_dir) / "main.tex"]
    for target in targets:
        if not target.is_file():
            continue
        original = target.read_text(encoding="utf-8-sig", errors="replace")
        text = original
        for name, value in replacements.items():
            text = re.sub(
                rf"(\\newcommand\{{\\{name}\}}\{{)[^}}]*(\}})",
                lambda m, v=value: m.group(1) + v + m.group(2),
                text,
            )
        if text != original:
            atomic_write_text(target, text)


def _validate_structure(roles: dict, structure: dict, *, appendix_mode: str | None = None) -> None:
    order = structure.get("order")
    disabled = structure.get("disabled") or []
    supplement = structure.get("supplement") or []
    if not isinstance(order, list) or not order:
        raise StructureError("structure.order 必须是非空列表", 3)
    if len(set(order)) != len(order):
        raise StructureError("structure.order 有重复角色", 3)
    unknown = [r for r in order if r not in roles]
    if unknown:
        raise StructureError(f"structure.order 引用了未知角色：{unknown}", 3)
    unknown = [r for r in disabled if r not in roles]
    if unknown:
        raise StructureError(f"structure.disabled 引用了未知角色：{unknown}", 3)
    unknown = [r for r in supplement if r not in roles]
    if unknown:
        raise StructureError(f"structure.supplement 引用了未知角色：{unknown}", 3)
    is_external_app = str(appendix_mode or "").strip().lower() == "external_supporting"
    for rid in disabled:
        role = roles[rid]
        if rid == "ai_statement" and (role.get("official_compliance") or not role.get("disablable")):
            raise StructureError("国赛官方合规角色 'ai_statement' 不可禁用（AI 工具使用声明为强制项）", 3)
        if rid in {"appendix", "materials_list"} and role.get("official_compliance"):
            if not is_external_app:
                raise StructureError(
                    f"国赛内置附录模式（appendix_mode=embedded）下角色 {rid!r} 不可禁用；"
                    "若采用 2026 主 PDF 0 页附录规则，请将 appendix_mode 设为 'external_supporting'", 3
                )
            continue
        if not role.get("disablable"):
            raise StructureError(f"角色 {rid!r} 不可禁用（disablable=false）", 3)
    for rid in order:
        if rid in disabled:
            continue
        role = roles[rid]
        mode = role.get("mode", "section")
        if mode in {"inline", "merged"}:
            host = role.get("host")
            if not host or host not in order or host in disabled:
                raise StructureError(f"角色 {rid!r} 的 mode={mode} 需要启用的 host", 3)
        if mode == "none" and not str(role.get("waiver") or "").strip():
            raise StructureError(f"角色 {rid!r} 的 mode=none 需要非空 waiver", 3)
    enabled = [r for r in order if r not in disabled]
    for rid in enabled:
        pinned = roles[rid].get("pinned")
        if pinned == "first" and enabled[0] != rid:
            raise StructureError(f"角色 {rid!r} 必须排第一", 3)
        if pinned == "last" and enabled[-1] != rid:
            raise StructureError(f"角色 {rid!r} 必须排最后", 3)


def _role_files(role: dict, problem_count: int, template_dir: Path) -> tuple[list[str], list[str]]:
    """Return (files, warnings). Paths are relative to the paper workspace."""
    files, warnings = [], []
    placement = role.get("placement")
    if placement == "block":
        files.append(role["block"])
        if not (template_dir / role["block"]).is_file():
            raise StructureError(f"角色 block 缺失：{role['block']}", 3)
        # references / materials_list 的 block 是包装，辅助 file 也要进 files 供孤儿检查
        if role.get("file"):
            files.append(role["file"])
    elif placement == "file":
        if role.get("file_pattern"):
            for i in range(1, problem_count + 1):
                rel = role["file_pattern"].replace("{N}", str(i))
                files.append(rel)
                if not (template_dir / rel).is_file():
                    warnings.append(f"问题文件暂缺（写手稍后创建）：{rel}")
        else:
            files.append(role["file"])
            if not (template_dir / role["file"]).is_file():
                raise StructureError(f"角色 file 缺失：{role['file']}", 3)
        if role.get("wrapper_block"):
            files.insert(0, role["wrapper_block"])
            if not (template_dir / role["wrapper_block"]).is_file():
                raise StructureError(f"角色 wrapper block 缺失：{role['wrapper_block']}", 3)
        if role.get("file") and role.get("block"):
            # references / materials_list: block 是包装，file 是辅助产物
            files.append(role["file"])
    return files, warnings


def build_plan(root: Path, template: str, roles_doc: dict, profile: dict, profile_source: str) -> dict:
    roles = roles_doc["roles"]
    structure = profile.get("structure") or {}
    is_cumcm = (template == "cumcm" or str(roles_doc.get("template") or "") == "cumcm"
                or str(roles_doc.get("template") or "").endswith("/cumcm-latex"))
    paper_plan = None
    if is_cumcm:
        from .plan import load_paper_plan
        paper_plan = load_paper_plan(root)
    cumcm_appendix_mode = (
        str((paper_plan or {}).get("appendix_mode") or profile.get("appendix_mode") or "external_supporting").strip().lower()
        if is_cumcm else None
    )
    _validate_structure(roles, structure, appendix_mode=cumcm_appendix_mode)
    order = list(structure["order"])
    disabled = list(structure.get("disabled") or [])
    supplement = list(structure.get("supplement") or [])
    template_dir = _template_latex_dir(root, template)

    resolved = resolve_problem_count(root, profile, roles)
    problem_count = resolved["problem_count"]
    warnings = list(resolved.get("warnings") or [])

    # CUMCM per-paper narrative contract: read paper/paper-plan.json (or work/paper/paper-plan.json)
    problem_titles: dict[str, str] = {}
    problem_sections: dict[str, list[dict]] = {}
    shared_base: dict | None = None
    check_chapter_plan: dict | None = None
    cumcm_modeling_layout = "unified_section"
    cumcm_validation_layout = "standalone_compact"
    if is_cumcm:
        from .plan import PAPER_PLAN_REL, validate_plan_data
        if paper_plan is not None:
            plan_issues = validate_plan_data(paper_plan)
            if plan_issues:
                raise StructureError(
                    "paper/paper-plan.json 结构契约校验失败：\n  - " + "\n  - ".join(plan_issues), 3
                )
            pp_list = paper_plan["problems"]
            if len(pp_list) != problem_count:
                # Explicit paper-plan.json takes precedence over heuristic intake counts; align problem_count.
                problem_count = len(pp_list)
                warnings.append(
                    f"problem_count 已按 {PAPER_PLAN_REL} 的 problems 数对齐为 {problem_count}"
                )
            for p in pp_list:
                no = int(p["no"])
                problem_titles[str(no)] = str(p["title"]).strip()
                problem_sections[str(no)] = [
                    {"node": s["node"], "title": str(s["title"]).strip()} for s in p["sections"]
                ]
            shared_base = paper_plan.get("shared_base")
            check_chapter_plan = paper_plan.get("global_validation")
            cumcm_modeling_layout = str(paper_plan.get("modeling_layout") or profile.get("modeling_layout") or "unified_section").strip().lower()
            cumcm_validation_layout = str(paper_plan.get("validation_layout") or profile.get("validation_layout") or "standalone_compact").strip().lower()
        else:
            cumcm_modeling_layout = str(profile.get("modeling_layout") or "unified_section").strip().lower()
            cumcm_validation_layout = str(profile.get("validation_layout") or "standalone_compact").strip().lower()
            warnings.append(f"未找到 {PAPER_PLAN_REL}；U5 写作前须先编写并通过 check_skeleton 校验")

        if cumcm_appendix_mode == "external_supporting":
            for rid in ("appendix", "materials_list"):
                if rid in order and rid not in disabled:
                    disabled.append(rid)
                if rid in roles and rid not in supplement:
                    supplement.append(rid)
        if cumcm_validation_layout == "inline" and "check" in order and "check" not in disabled:
            disabled.append("check")

    is_mcm = _is_mcm_template(template, roles_doc)
    mcm_outline = None
    task_files: list[str] = []
    deliverable_docs: list[dict] = []
    deliverable_files: list[str] = []
    if is_mcm:
        from .outline import get_model_chapters, load_outline, uses_thematic_chapters, validate_outline_data
        from lib.publication.task_documents import read_task_documents
        mcm_outline = load_outline(root)
        if mcm_outline is not None:
            try:
                contract_docs = read_task_documents(root)
            except Exception:
                contract_docs = None
            expected_tc = structure.get("problem_count")
            exp_int = expected_tc if (isinstance(expected_tc, int) and not isinstance(expected_tc, bool) and expected_tc > 0) else None
            o_issues = validate_outline_data(
                mcm_outline,
                expected_task_count=exp_int,
                contract_docs=contract_docs,
            )
            if o_issues:
                raise StructureError("paper/outline.json 契约校验失败：\n  - " + "\n  - ".join(o_issues), 3)
            tasks_list = get_model_chapters(mcm_outline)
            problem_count = len(tasks_list)
            resolved["problem_count"] = problem_count
            resolved["problem_count_source"] = (
                "paper/outline.json:model_chapters" if uses_thematic_chapters(mcm_outline) else "paper/outline.json:tasks"
            )
            an_layout = str(mcm_outline.get("assumptions_notations_layout") or "").strip().lower()
            if an_layout == "merged_section":
                if "notations" not in disabled:
                    disabled.append("notations")
            elif an_layout == "notations_in_appendix":
                if "notations" not in disabled:
                    disabled.append("notations")
                if "appendix" in disabled:
                    disabled.remove("appendix")
            sens_cfg = mcm_outline.get("sensitivity") or {}
            if sens_cfg.get("placement") == "separate_section":
                if "sensitivity" in disabled:
                    disabled.remove("sensitivity")
            elif "sensitivity" not in disabled:
                disabled.append("sensitivity")
            if mcm_outline.get("requested_documents"):
                if "letter" in disabled:
                    disabled.remove("letter")
            else:
                if "letter" not in disabled:
                    disabled.append("letter")
            for idx, t in enumerate(tasks_list, 1):
                rel_f = "sections/4_model.tex" if idx == 1 else f"sections/4_model_t{idx}.tex"
                task_files.append(rel_f)
            for d in mcm_outline.get("requested_documents") or []:
                did = str(d["id"]).strip()
                f_rel = f"sections/6_doc_{did}.tex"
                deliverable_files.append(f_rel)
                deliverable_docs.append({
                    "id": did, "type": str(d.get("type") or d.get("role") or "memo"),
                    "audience": str(d.get("audience") or "").strip(),
                    "file": f_rel, "min_pages": d.get("min_pages"),
                    "max_pages": d.get("max_pages"), "counted": d.get("counted", True),
                })
        else:
            warnings.append("未找到 paper/outline.json；MCM 写作前须先生成并通过 outline_check 校验")

    from lib.paper_profile import normalize_template_id

    if normalize_template_id(template) in ("mcm", "apmcm") or template.startswith("en/") or "problem_chosen" in profile:
        chosen = resolve_problem_chosen(root, profile)
        warnings.extend(chosen.get("warnings") or [])
    else:
        chosen = {"problem_chosen": profile.get("problem_chosen"),
                  "problem_chosen_source": "not_applicable", "warnings": []}

    enabled = [r for r in order if r not in disabled]
    files, page_kinds, modes, deliverables = [], {}, {}, set()
    section_numbers = {}
    section_no = 0
    alias = {}
    number_style = str(profile.get("numbering") or roles_doc.get("numbering") or "chinese")
    for rid in enabled:
        role = roles[rid]
        placement = role.get("placement")
        if placement == "external":
            supplement.append(rid) if rid not in supplement else None
        mode = role.get("mode", "section")
        modes[rid] = mode
        if is_mcm and mcm_outline is not None and rid == "model" and task_files:
            files.extend(task_files)
        elif is_mcm and mcm_outline is not None and rid == "letter" and deliverable_files:
            files.extend(deliverable_files)
        elif placement != "external" and mode not in {"inline", "merged", "none"}:
            role_files, role_warn = _role_files(role, problem_count, template_dir)
            if is_cumcm and rid == "model" and cumcm_modeling_layout == "per_problem_sections":
                if not (shared_base or {}).get("enabled") and role.get("wrapper_block") in role_files:
                    role_files = [f for f in role_files if f != role.get("wrapper_block")]
            files.extend(role_files)
            warnings.extend(role_warn)
        if placement != "external" and mode not in {"inline", "merged", "none"}:
            numbering = role.get("numbering")
            if numbering == "section":
                section_no += 1
                section_numbers[rid] = (str(section_no) if number_style == "arabic"
                                        else cn_num(section_no))
                if is_mcm and mcm_outline is not None and rid == "model" and len(task_files) > 1:
                    section_no += len(task_files) - 1
                elif is_cumcm and rid == "model" and cumcm_modeling_layout == "per_problem_sections":
                    extra_secs = problem_count if (shared_base or {}).get("enabled") else max(0, problem_count - 1)
                    section_no += extra_secs
        kind = role.get("page_kind")
        if kind is not None and placement != "external" and mode not in {"inline", "merged", "none"}:
            if rid == "references" and role.get("shares_page_with") == "ai_statement" \
                    and "ai_statement" in enabled:
                kind = "ai_statement"
                alias["references"] = "ai_statement"
            page_kinds.setdefault(kind, []).append(rid)
        for item in role.get("deliverables") or []:
            deliverables.add(item)

    # supplement（外部交付项，可选）不进正文 order，但其声明的交付物要算进来
    for rid in supplement:
        for item in (roles.get(rid) or {}).get("deliverables") or []:
            deliverables.add(item)

    # title 与 summary/abstract 同页：title 自己 page_kind=null，但要进宿主页面组
    for rid in enabled:
        role = roles[rid]
        if role.get("page_kind") is None and role.get("shares_page_with"):
            host_kind = roles.get(role["shares_page_with"], {}).get("page_kind")
            if host_kind in page_kinds and rid not in page_kinds[host_kind]:
                page_kinds[host_kind].insert(0, rid)

    explicit_markers = profile.get("page_markers")
    if isinstance(explicit_markers, dict) and explicit_markers:
        page_markers = {str(k): [str(x) for x in (v if isinstance(v, list) else [v])]
                        for k, v in explicit_markers.items() if v}
    else:
        page_markers = {"abstract": ["摘要"]}
        body_roles = page_kinds.get("body") or []
        if body_roles and body_roles[0] in section_numbers:
            page_markers["body"] = [f"{section_numbers[body_roles[0]]}、"]
        for kind in ("ai_statement", "references"):
            if kind in page_kinds:
                first = page_kinds[kind][0]
                if first in section_numbers:
                    page_markers[kind] = [f"{section_numbers[first]}、"]
        if "appendix" in page_kinds:
            page_markers["appendix"] = ["附录"]
    if is_mcm:
        from .outline import get_model_chapters
        bm = list(page_markers.get("body") or [])
        extra_bm = ["Introduction", "1. Introduction", "1 Introduction", "Introduction: Background and Motivation"]
        if mcm_outline is not None:
            for t in get_model_chapters(mcm_outline):
                if isinstance(t, dict) and t.get("section_title"):
                    extra_bm.append(str(t["section_title"]).strip())
        for x in extra_bm:
            if x and x not in bm:
                bm.append(x)
        page_markers["body"] = bm
    # An explicit marker map still needs a body marker when the first body role
    # is numbered; otherwise page-map binding has nothing to anchor the body.
    if "body" not in page_markers:
        body_roles = page_kinds.get("body") or []
        if body_roles and body_roles[0] in section_numbers:
            marker = section_numbers[body_roles[0]]
            page_markers["body"] = ([marker] if number_style == "arabic"
                                    else [f"{marker}、"])

    # 健全性：5_problemN 只做 warning，不作为 problem_count 来源
    paper_dir = Path(root) / "paper" / "sections"
    if paper_dir.is_dir():
        found = sorted(int(m.group(1)) for p in paper_dir.glob("5_problem*.tex")
                       if (m := re.fullmatch(r"5_problem(\d+)\.tex", p.name)))
        if found and found != list(range(1, problem_count + 1)):
            warnings.append(f"5_problemN 文件编号 {found} 与 problem_count={problem_count} 不一致")

    plan = {
        "schema_version": 1,
        "profile": profile.get("profile") or "unknown",
        "profile_source": profile_source,
        "template": template,
        "language": str(profile.get("language") or roles_doc.get("language") or ("zh" if is_cumcm else "")),
        "report_language": str(profile.get("report_language") or "zh"),
        "numbering": number_style,
        "figure_width_mm": profile.get("figure_width_mm"),
        "figure_half_width_mm": profile.get("figure_half_width_mm"),
        "publication": profile.get("publication"),
        "content_checks": (
            profile["content_checks"]
            if profile.get("content_checks") is not None
            else roles_doc.get("content_checks")
        ),
        "submission": profile.get("submission"),
        "team_number": profile.get("team_number"),
        "problem_chosen": chosen["problem_chosen"],
        "problem_chosen_source": chosen["problem_chosen_source"],
        "template_roles_sha256": sha256_file(_template_pkg_dir(root, template) / "roles.json"),
        "title": None,
        "title_source": "unset",
        "keywords": None,
        "problem_count": problem_count,
        "problem_count_source": resolved["problem_count_source"],
        "intake_subquestion_count": resolved.get("intake_subquestion_count"),
        "enabled": enabled,
        "disabled": disabled,
        "supplement": supplement,
        "order": order,
        "modes": modes,
        "page_kinds": page_kinds,
        "page_kind_aliases": alias,
        "section_numbers": section_numbers,
        "page_markers": page_markers,
        "files": files,
        "roles": {rid: roles[rid] for rid in enabled},
        "deliverables": sorted(deliverables),
        "warnings": warnings,
    }
    if is_mcm:
        plan["task_files"] = task_files
        plan["deliverable_documents"] = deliverable_docs
        plan["outline_file"] = "paper/outline.json"
        _raw_o = load_paper_outline_text(root)
        plan["outline_sha"] = sha256_text(_raw_o) if _raw_o is not None else None
    if is_cumcm:
        plan["problem_titles"] = problem_titles
        plan["problem_sections"] = problem_sections
        plan["shared_base"] = shared_base or {"enabled": False, "title": "共用建模基础", "contents": []}
        plan["check_chapter_plan"] = check_chapter_plan
        plan["appendix_mode"] = cumcm_appendix_mode
        plan["modeling_layout"] = cumcm_modeling_layout
        plan["validation_layout"] = cumcm_validation_layout
    contest_year = str(profile.get("contest_year") or "").strip()
    if contest_year:
        plan["contest_year"] = contest_year
    return plan


def render_tex(plan: dict) -> str:
    bs = chr(92)
    roles = plan.get("roles") or {}
    out = [
        "% generated by lib.paper_structure from <profile>; don't hand-edit",
        f"% template={plan['template']} profile={plan.get('profile', 'unknown')} "
        f"problem_count={plan.get('problem_count', 0)}",
    ]
    for rid in plan.get("enabled") or []:
        role = roles.get(rid, {})
        if role.get("placement") == "external":
            continue
        if role.get("mode") in {"inline", "merged", "none"}:
            continue
        if role.get("barrier_before"):
            out.append("\\FloatBarrier")
        if role.get("placement") == "block":
            out.append(bs + f"input{{{role['block'][:-4]}}}")
            continue
        if rid == "model" and plan.get("task_files"):
            for rel in plan["task_files"]:
                out.append(bs + f"input{{{rel[:-4]}}}")
            continue
        if rid == "letter" and plan.get("outline_sha") and plan.get("deliverable_documents") is not None:
            for d in plan.get("deliverable_documents") or []:
                out.append(bs + f"input{{{d['file'][:-4]}}}")
            continue
        if role.get("file_pattern"):
            use_wrapper = bool(role.get("wrapper_block"))
            if (rid == "model" and plan.get("modeling_layout") == "per_problem_sections"
                    and not (plan.get("shared_base") or {}).get("enabled")):
                use_wrapper = False
            if use_wrapper:
                out.append(bs + f"input{{{role['wrapper_block'][:-4]}}}")
            for i in range(1, int(plan["problem_count"]) + 1):
                rel = role["file_pattern"].replace("{N}", str(i))
                out.append(bs + f"input{{{rel[:-4]}}}")
            continue
        if role.get("file"):
            out.append(bs + f"input{{{role['file'][:-4]}}}")
    return "\n".join(out) + "\n"


def _semantic_digest(plan: dict) -> str:
    keys = ("profile", "template", "language", "report_language", "numbering",
            "figure_width_mm", "figure_half_width_mm", "publication", "content_checks",
            "submission", "team_number", "problem_chosen", "problem_count", "enabled",
            "disabled", "supplement",
            "page_kinds", "page_kind_aliases", "section_numbers", "page_markers", "title")
    if plan.get("outline_file") or plan.get("outline_sha") or plan.get("task_files"):
        keys = keys + ("outline_sha", "task_files", "deliverable_documents")
    if plan.get("problem_titles") or plan.get("problem_sections") or plan.get("check_chapter_plan"):
        keys = keys + ("problem_titles", "problem_sections", "shared_base", "check_chapter_plan")
    for extra_k in ("appendix_mode", "modeling_layout", "validation_layout"):
        if plan.get(extra_k):
            keys = keys + (extra_k,)
    payload = {k: plan.get(k) for k in keys}
    if plan.get("contest_year"):
        payload["contest_year"] = plan.get("contest_year")
    return sha256_text(canonical_json(payload))


def build_deliverable_scaffold(d: dict) -> str:
    from .outline import DOC_TYPE_LABELS
    dtype = str(d.get("type") or "memo").strip().lower()
    did = d["id"]
    aud = d.get("audience") or "Decision Maker"
    label = DOC_TYPE_LABELS.get(dtype, dtype.title())
    if dtype == "memo":
        heading = "Memorandum: <Action-oriented subject>"
    elif dtype == "letter":
        heading = f"Letter to the {aud}"
    else:
        heading = f"{label}: <Subject>"
    b = chr(92)
    header = (
        b + "clearpage\n"
        + b + f"DocumentStart{{{did}}}\n"
        + b + f"section*{{{heading}}}\n"
        + b + f"addcontentsline{{toc}}{{section}}{{{heading}}}\n"
    )
    placeholder = (
        f"<Write {dtype} body here (4-6 paragraphs, zero formulas, rounded actionable targets, anonymous Team # signature).>\n"
    )
    if dtype in ("memo", "brief", "guidance"):
        body = (
            b + f"begin{{memoframe}}{{{aud}}}{{Team " + b + "#" + b + "TeamNumber}{<contest date>}{<specific recommendation>}\n"
            + placeholder
            + b + "end{memoframe}\n"
        )
    elif dtype == "letter":
        body = (
            b + f"begin{{letterframe}}{{{aud}}}{{Team " + b + "#" + b + "TeamNumber}{<contest date>}{<specific recommendation>}\n"
            + placeholder
            + b + "end{letterframe}\n"
        )
    else:
        # article / flyer: clean unboxed prose without memoframe header
        body = placeholder
    return header + body + b + f"DocumentEnd{{{did}}}\n" + b + "clearpage\n"


_STUB_STRUCT_CMD_RE = re.compile(
    r"\\(?:sub)*section\*?\s*\{[^{}]*\}"
    r"|\\(?:clearpage|cleardoublepage|newpage|appendix|phantomsection|FloatBarrier)\b"
    r"|\\(?:addcontentsline|renewcommand|setcounter|input|appendixAcn)(?:\s*\[[^\]]*\])*(?:\s*\{[^{}]*\})*"
)


def _is_unedited_starter_tex(fp: Path, template_dir: Path, rel: str) -> bool:
    """Return True if a disabled role's .tex file still has template placeholders or is an unedited stub."""
    from lib.validators.placeholders import find_placeholders, strip_tex_comment

    try:
        raw = fp.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    body = "\n".join(strip_tex_comment(line) for line in raw.splitlines())
    if find_placeholders(body):
        return True
    tpl_file = template_dir / rel
    if tpl_file.is_file():
        try:
            tpl_raw = tpl_file.read_text(encoding="utf-8-sig", errors="replace")
            if raw.replace("\r\n", "\n").strip() == tpl_raw.replace("\r\n", "\n").strip():
                return True
        except OSError:
            pass
    # Skeleton-only stub with headings/layout directives and no real prose (e.g. 6_check.tex, 5_sensitivity.tex).
    stripped = _STUB_STRUCT_CMD_RE.sub("", body).strip()
    return not stripped


def _cleanup_disabled_starter_files(out: Path, plan: dict, roles_doc: dict, template_dir: Path) -> None:
    """Remove unedited starter .tex files for disabled roles across all templates (CUMCM, MCM, APMCM)."""
    active_files = {str(f).replace("\\", "/") for f in (plan.get("files") or []) if isinstance(f, str)}
    roles = roles_doc.get("roles") if isinstance(roles_doc.get("roles"), dict) else {}
    enabled = set(plan.get("enabled") or [])

    # Disabled MCM deliverable/letter starter files are always cleaned when superseded or disabled.
    if ("letter" not in enabled or plan.get("deliverable_documents")) and plan.get("outline_sha"):
        for fname in ("6_deliverable.tex", "6_letter.tex"):
            rel = f"sections/{fname}"
            fp = Path(out) / rel
            if fp.is_file() and rel not in active_files:
                try:
                    fp.unlink()
                except OSError:
                    pass

    for rid in plan.get("disabled") or []:
        role = roles.get(rid) if isinstance(roles.get(rid), dict) else {}
        candidates: list[str] = []
        for key in ("file", "block", "wrapper_block"):
            rel = role.get(key)
            if isinstance(rel, str) and rel:
                candidates.append(rel.replace("\\", "/"))
        if rid == "letter":
            for extra in ("sections/6_deliverable.tex", "sections/6_letter.tex"):
                if extra not in candidates:
                    candidates.append(extra)
        for rel in candidates:
            if rel in active_files:
                continue
            fp = Path(out) / rel
            if not fp.is_file():
                continue
            is_mcm_letter = rel in ("sections/6_deliverable.tex", "sections/6_letter.tex") and _is_mcm_template(
                str(plan.get("template") or ""), roles_doc
            )
            if is_mcm_letter or _is_unedited_starter_tex(fp, template_dir, rel):
                try:
                    fp.unlink()
                except OSError:
                    pass


def _sync_cumcm_model_section_block(out: Path, plan: dict, template_dir: Path) -> None:
    """Manage blocks/model_section.tex for CUMCM per_problem_sections layout."""
    if plan.get("modeling_layout") != "per_problem_sections":
        return
    active_files = {str(f).replace("\\", "/") for f in (plan.get("files") or []) if isinstance(f, str)}
    model_block = Path(out) / "blocks" / "model_section.tex"
    if "blocks/model_section.tex" not in active_files:
        if model_block.is_file():
            try:
                model_block.unlink()
            except OSError:
                pass
        return
    # per_problem_sections + shared_base.enabled=True: use shared-base section title instead of generic wrapper
    sb = plan.get("shared_base") or {}
    if sb.get("enabled"):
        sb_title = str(sb.get("title") or "模型准备与共用基础").strip() or "模型准备与共用基础"
        if not model_block.is_file():
            model_block.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_text(model_block, f"\\section{{{sb_title}}}\n")
        else:
            from lib.validators.placeholders import strip_tex_comment

            raw = model_block.read_text(encoding="utf-8-sig", errors="replace")
            body = "\n".join(strip_tex_comment(line) for line in raw.splitlines()).strip()
            if body == r"\section{模型的建立与求解}":
                updated = raw.replace(r"\section{模型的建立与求解}", f"\\section{{{sb_title}}}", 1)
                atomic_write_text(model_block, updated)


def assemble(root, profile_path=None, template=None, out_dir=None) -> dict:
    root = Path(root).resolve()
    profile_path = Path(profile_path) if profile_path else None
    template = resolve_template(root, template, profile_path)
    roles_doc, roles_path = load_roles(root, template)
    profile, profile_source = load_profile(root, template, profile_path)
    profile = _apply_workspace_submission_meta(root, template, dict(profile))
    settings = _template_pkg_dir(root, template) / "profile.json"
    if settings.is_file():
        profile.setdefault("language", _load_json(settings, "contest profile").get("lang"))
    plan = build_plan(root, template, roles_doc, profile, profile_source)
    tex = render_tex(plan)
    plan["inputs"] = re.findall(r"\\input\{([^{}]+)\}", tex)
    plan["paper_structure_sha256"] = sha256_text(tex)
    plan["structure_sha256"] = _semantic_digest(plan)

    out = Path(out_dir) if out_dir else (root / "paper")
    out.mkdir(parents=True, exist_ok=True)
    template_dir = _template_latex_dir(root, template)
    # Prune stale template starter problem files beyond problem_count (e.g. 5_problem3.tex on a 2-question problem),
    # which would otherwise be flagged as orphan files by check_skeleton.
    stale_secs = out / "sections"
    if stale_secs.is_dir() and not profile.get("keep_extra_problem_templates"):
        for f in stale_secs.glob("5_problem*.tex"):
            m = re.fullmatch(r"5_problem(\d+)\.tex", f.name)
            if m and int(m.group(1)) > int(plan["problem_count"]):
                try:
                    f.unlink()
                except OSError:
                    pass
    if plan.get("task_files"):
        template_model_src = _template_latex_dir(root, "mcm") / "sections" / "4_model.tex"
        starter = template_model_src.read_text(encoding="utf-8") if template_model_src.is_file() else ""
        from .outline import get_model_chapters
        oo = load_paper_outline(root)
        chapters = get_model_chapters(oo)
        for rel in plan["task_files"]:
            fp = out / rel
            if not fp.is_file():
                scaffold = starter
                if rel != "sections/4_model.tex" and chapters:
                    m_tn = re.search(r"_t(\d+)\.tex$", rel)
                    tn = int(m_tn.group(1)) if m_tn else 2
                    o_t = chapters[tn - 1] if len(chapters) >= tn else {}
                    subs = o_t.get("subsections") or []
                    st_title = o_t.get("section_title") or f"Model {tn}: <Framework> for <Domain>"
                    b = chr(92)
                    body = [b + f"section{{{st_title}}}" + "\n"]
                    for st_sub in subs:
                        body.append(b + f"subsection{{{st_sub}}}" + "\n% Write this subsection content.\n")
                    scaffold = "\n".join(body) + "\n"
                fp.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_text(fp, scaffold)
        for f in (out / "sections").glob("4_model_t*.tex"):
            if f"sections/{f.name}" not in plan["task_files"]:
                try:
                    f.unlink()
                except OSError:
                    pass
        for d in plan.get("deliverable_documents") or []:
            fp = out / d["file"]
            if not fp.is_file():
                fp.parent.mkdir(parents=True, exist_ok=True)
                atomic_write_text(fp, build_deliverable_scaffold(d))
    if stale_secs.is_dir() and plan.get("outline_sha"):
        valid_doc_files = {
            str(d["file"]).replace("\\", "/")
            for d in (plan.get("deliverable_documents") or [])
            if isinstance(d, dict) and d.get("file")
        }
        for f in stale_secs.glob("6_doc_*.tex"):
            if f"sections/{f.name}" not in valid_doc_files:
                try:
                    f.unlink()
                except OSError:
                    pass

    _cleanup_disabled_starter_files(out, plan, roles_doc, template_dir)
    _sync_cumcm_model_section_block(out, plan, template_dir)

    for name, text in (("paper-structure.tex", tex), ("structure.json", canonical_json(plan))):
        atomic_write_text(out / name, text)
    from lib.latex_packages import sync_paper_latex_package_flags

    sync_paper_latex_package_flags(root, out, contest=template, project_json=root.parent / ".workspace" / "project.json")
    sync_meta(root, out, plan)
    from lib.paper_profile import normalize_template_id

    if normalize_template_id(template) == "apmcm":
        from .code_listings import render_code_listings
        render_code_listings(root, out)
    return plan


def check(root, out_dir=None) -> dict:
    root = Path(root).resolve()
    out = Path(out_dir) if out_dir else (root / "paper")
    issues = []
    structure_path = out / "structure.json"
    tex_path = out / "paper-structure.tex"
    if not structure_path.is_file():
        return {"status": "FAIL", "issues": ["缺 paper/structure.json"]}
    if not tex_path.is_file():
        return {"status": "FAIL", "issues": ["缺 paper/paper-structure.tex"]}
    try:
        plan = json.loads(structure_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "FAIL", "issues": [f"structure.json 不可读：{exc}"]}
    tex = tex_path.read_text(encoding="utf-8-sig")
    if plan.get("paper_structure_sha256") != sha256_text(tex):
        issues.append("paper-structure.tex 与 structure.json.paper_structure_sha256 不一致")
    if "inputs" in plan:
        actual_inputs = re.findall(r"\\input\{([^{}]+)\}", tex)
        if actual_inputs != plan["inputs"]:
            issues.append("paper-structure.tex 的 \\input 序列与 structure.json.inputs 不一致")
    if plan.get("structure_sha256") != _semantic_digest(plan):
        issues.append("structure.json 的语义摘要不一致（手改过？）")
    for rel in plan.get("files") or []:
        if not (out / rel).is_file():
            issues.append(f"缺文件：{rel}")
    for shell in (out / "main.tex",):
        if not shell.is_file():
            continue
        shell_text = shell.read_text(encoding="utf-8", errors="replace")
        for macro, key in (("ProblemChosen", "problem_chosen"),
                           ("TeamNumber", "team_number"),
                           ("ContestYear", "contest_year")):
            want = plan.get(key)
            if not want:
                continue
            match = re.search(rf"\\newcommand\{{\\{macro}\}}\{{([^}}]*)\}}", shell_text)
            if match and match.group(1) != str(want):
                where = shell.relative_to(root) if shell.is_relative_to(root) else shell
                issues.append(f"{where} 的 \\{macro} 与 structure.json 不一致")
    from lib.paper_profile import normalize_template_id

    if normalize_template_id(plan.get("template")) == "apmcm":
        from .code_listings import LISTINGS_NAME, is_internal_appendix_script, source_files
        sources = [p for p in source_files(root) if not is_internal_appendix_script(p.relative_to(root / "code").as_posix())]
        listing_path = out / LISTINGS_NAME
        if sources and not listing_path.is_file():
            issues.append(f"缺文件：{LISTINGS_NAME}（跑 "
                          "`python -m lib.paper_structure code-listings` 重生成）")
        elif listing_path.is_file():
            listing = listing_path.read_text(encoding="utf-8-sig", errors="replace")
            missing = [p.relative_to(root / "code").as_posix()
                       for p in sources
                       if f"{{../code/{p.relative_to(root / 'code').as_posix()}}}"
                       not in listing]
            if missing:
                issues.append("code-listings.tex 未覆盖核心建模/求解源码：" + ", ".join(missing))
            appendix_path = out / "sections" / "A1_appendix.tex"
            if ("appendix" in (plan.get("enabled") or [])
                    and appendix_path.is_file()
                    and "code-listings.tex" not in appendix_path.read_text(
                        encoding="utf-8-sig", errors="replace")):
                issues.append("A1_appendix.tex 未引入 code-listings.tex")
    problem_count = plan.get("problem_count")
    if not isinstance(problem_count, int) or problem_count < 1:
        issues.append("structure.json.problem_count 不是正整数")
    else:
        found = sorted(int(m.group(1)) for p in (out / "sections").glob("5_problem*.tex")
                       if (m := re.fullmatch(r"5_problem(\d+)\.tex", p.name)))
        if found and found != list(range(1, problem_count + 1)):
            issues.append(f"5_problemN 编号 {found} 与 problem_count={problem_count} 不一致")

    is_cumcm = plan.get("language") == "zh" and "cumcm" in str(plan.get("template") or "cumcm").lower()
    if is_cumcm or (out / "paper-plan.json").is_file():
        from .plan import PAPER_PLAN_REL, load_paper_plan, validate_plan_data
        pp = load_paper_plan(root)
        if not isinstance(pp, dict):
            issues.append(f"缺 {PAPER_PLAN_REL}（国赛第五节须按 paper-plan.json 声明的内容节点写作）")
        else:
            issues.extend(validate_plan_data(pp, expected_count=problem_count if isinstance(problem_count, int) else None))
            is_ext_app = str(plan.get("appendix_mode") or "").strip().lower() == "external_supporting"
            req_roles = ("ai_statement",) if is_ext_app else ("ai_statement", "appendix", "materials_list")
            roles_plan = {rid: (plan.get("roles") or {}).get(rid) for rid in req_roles}
            disabled_set = set(plan.get("disabled") or [])
            for rid in req_roles:
                if rid in disabled_set or rid not in (plan.get("enabled") or []):
                    issues.append(f"国赛官方合规角色 {rid} 未启用（不可禁用）")
                elif roles_plan.get(rid) is None:
                    issues.append(f"structure.json.roles 缺 {rid}（疑似被从启用角色移除）")
    if _is_mcm_template(str(plan.get("template") or ""), plan):
        from .outline import load_outline, validate_outline_data
        from lib.publication.task_documents import read_task_documents
        oo = load_outline(root)
        if isinstance(oo, dict):
            try:
                _cd = read_task_documents(root)
            except Exception:
                _cd = None
            issues.extend(validate_outline_data(oo, contract_docs=_cd))
            _otxt = load_paper_outline_text(root)
            want_osh = sha256_text(_otxt) if _otxt is not None else None
            if plan.get("outline_sha") and plan.get("outline_sha") != want_osh:
                issues.append("paper/outline.json 自装配后被修改（outline_sha 不一致）；请同步正文后重跑 assemble")
        # Reverse-parse \input order and verify canonical sequence
        inps = [x[:-4] if x.endswith(".tex") else x for x in re.findall(r"\\input\{([^{}]+)\}", tex)]
        def _find_input(rel):
            return next((i for i, v in enumerate(inps) if v == rel or v.endswith('/' + rel)), -1)
        p_intro = _find_input("sections/1_introduction")
        p_model = _find_input("sections/4_model")
        model_indices = [
            i for i, v in enumerate(inps)
            if v == "sections/4_model" or v.endswith("/sections/4_model")
            or re.search(r"(?:^|/)sections/4_model_t\d+$", v)
        ]
        p_model_last = max(model_indices) if model_indices else p_model
        p_sens = _find_input("sections/5_sensitivity")
        p_eval = _find_input("sections/5_evaluation")
        p_refs = _find_input("blocks/references")
        if 0 <= p_model < p_intro:
            issues.append("paper-structure.tex 顺序错误：Introduction 必须在模型章节之前")
        if 0 <= p_eval < p_model:
            issues.append("paper-structure.tex 顺序错误：Evaluation 必须在模型章节之后")
        if "sensitivity" in (plan.get("enabled") or []):
            if p_sens < 0:
                issues.append("paper-structure.tex 缺少已启用的 Sensitivity 章节输入（sections/5_sensitivity）")
            else:
                if p_model_last >= 0 and p_sens < p_model_last:
                    issues.append("paper-structure.tex 顺序错误：Sensitivity 必须在全部模型章节之后")
                if p_eval >= 0 and p_sens > p_eval:
                    issues.append("paper-structure.tex 顺序错误：Sensitivity 必须在 Evaluation 之前")
        if 0 <= p_refs < p_eval and p_eval >= 0:
            issues.append("paper-structure.tex 顺序错误：References 必须在 Evaluation 之后")
        if p_eval >= 0 and p_refs >= 0 and p_eval > p_refs:
            issues.append("paper-structure.tex 顺序错误：Evaluation 必须在 References 之前")
        for d in plan.get("deliverable_documents") or []:
            di = _find_input(str(d["file"]).removesuffix(".tex"))
            if di < 0:
                issues.append(f"交付文书 {d['id']} 未在 paper-structure.tex 中被 \\input")
            elif (p_eval >= 0 and di < p_eval) or (p_refs >= 0 and di > p_refs):
                issues.append(f"交付文书 {d['id']} 位置错误：必须在 Evaluation 之后、References 之前")
        if "letter" not in (plan.get("enabled") or []):
            for bad_m in ("6_deliverable", "6_letter"):
                if any(v.endswith(bad_m) for v in inps):
                    issues.append("题面未要求交付文书，但 paper-structure.tex 仍包含 Memo/Letter 输入（残留）")
        from lib.validators.mcm_structure_checks import mcm_role_heading_problems
        for _msg in mcm_role_heading_problems(root, plan, include_outline_gates=bool(plan.get("outline_sha"))):
            if _msg not in issues:
                issues.append(_msg)
    return {"status": "PASS" if not issues else "FAIL", "issues": issues}


def sync_title(root, out_dir=None) -> dict:
    root = Path(root).resolve()
    out = Path(out_dir) if out_dir else (root / "paper")
    structure_path = out / "structure.json"
    title_path = out / "blocks" / "title.tex"
    if not structure_path.is_file():
        raise StructureError("sync-title：缺 paper/structure.json", 6)
    if not title_path.is_file():
        raise StructureError("sync-title：缺 paper/blocks/title.tex", 6)
    text = title_path.read_text(encoding="utf-8-sig", errors="replace")
    m = re.search(r"\\papertitle\s*\{([^{}]*)\}", text)
    if not m:
        raise StructureError("sync-title：title.tex 里没有 \\papertitle{...}", 6)
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    if (not title or title.startswith("<") or "论文标题" in title
            or "Paper Title" in title):
        plan = json.loads(structure_path.read_text(encoding="utf-8-sig"))
        plan.setdefault("warnings", []).append("title 仍是占位符，未回填")
        atomic_write_text(structure_path, canonical_json(plan))
        return plan
    plan = json.loads(structure_path.read_text(encoding="utf-8-sig"))
    plan["title"] = title
    plan["title_source"] = "blocks/title.tex"
    plan["structure_sha256"] = _semantic_digest(plan)
    atomic_write_text(structure_path, canonical_json(plan))
    return plan
