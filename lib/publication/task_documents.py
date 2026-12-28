"""Read the paper documents explicitly required by the statement."""
import json
import re
from pathlib import Path


TASK_CONTRACT_PATH = Path("reports/TASK_CONTRACT.json")
DOCUMENT_ROLES = ("letter", "memo", "flyer", "guidance", "article", "brief")
_DOCUMENT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
_PAGE_FIELDS = ("min_pages", "max_pages")
_DOCUMENT_FIELDS = {"role", "audience", "page_kind", "counted", *_PAGE_FIELDS}


def parse_task_document(requirement):
    """Validate the optional declaration on a task requirement."""
    if "paper_document" not in requirement:
        return None

    document = requirement["paper_document"]
    if not isinstance(document, dict):
        raise ValueError("paper_document 必须是对象")
    requirement_id = requirement.get("id")
    if not isinstance(requirement_id, str) or not _DOCUMENT_ID.fullmatch(requirement_id):
        raise ValueError("paper_document 的 requirement id 只用 ASCII 字母、数字、下划线、点或连字符，且以字母或数字开头")

    unknown_fields = document.keys() - _DOCUMENT_FIELDS
    if unknown_fields:
        raise ValueError(f"paper_document 含未知字段：{', '.join(sorted(unknown_fields))}")
    if document.get("role") not in DOCUMENT_ROLES:
        raise ValueError(f"paper_document.role 取值：{' / '.join(DOCUMENT_ROLES)}")
    audience = document.get("audience")
    if not isinstance(audience, str) or not audience.strip():
        raise ValueError("paper_document.audience 必须填写题面指定的读者")
    for field in _PAGE_FIELDS:
        if field in document and (type(document[field]) is not int or document[field] < 1):
            raise ValueError(f"paper_document.{field} 必须是正整数")
    if "min_pages" in document and "max_pages" in document and document["min_pages"] > document["max_pages"]:
        raise ValueError("paper_document.min_pages 大于 max_pages")
    if "page_kind" in document and (not isinstance(document["page_kind"], str) or not document["page_kind"].strip()):
        raise ValueError("paper_document.page_kind 必须是非空字符串")
    if "counted" in document and type(document["counted"]) is not bool:
        raise ValueError("paper_document.counted 必须是布尔值")
    return document


def read_task_documents(root):
    """Return task documents from TASK_CONTRACT.json merged with MCM outline.requested_documents."""
    path = Path(root) / TASK_CONTRACT_PATH
    documents = {}
    try:
        contract = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        contract = None
    except (OSError, UnicodeError, ValueError) as exc:
        raise ValueError(f"无法读取 {TASK_CONTRACT_PATH}：{exc}") from exc

    if isinstance(contract, dict):
        requirements = contract.get("requirements")
        declared = [
            requirement for requirement in (requirements or [])
            if isinstance(requirement, dict) and "paper_document" in requirement
        ] if isinstance(requirements, list) else []
        if declared:
            if contract.get("schema_version") != 1:
                raise ValueError(f"{TASK_CONTRACT_PATH} 的独立文书声明要求 schema_version 为 1")
            for requirement in declared:
                try:
                    document = parse_task_document(requirement)
                except ValueError as exc:
                    raise ValueError(f"{requirement.get('id')!r}：{exc}") from exc
                requirement_id = requirement["id"]
                if requirement_id in documents:
                    raise ValueError(f"{TASK_CONTRACT_PATH} 重复登记文书 {requirement_id}")
                documents[requirement_id] = document
    # Merge requested_documents from MCM paper/outline.json when not already declared in TASK_CONTRACT.
    # Explicit TASK_CONTRACT entries win on conflicting IDs (and mismatches are flagged by outline_check).
    from lib.paper_structure.outline import is_mcm_root, load_outline
    outline = load_outline(root) if is_mcm_root(root) else None
    if isinstance(outline, dict) and isinstance(outline.get("requested_documents"), list):
        for item in outline["requested_documents"]:
            if not isinstance(item, dict):
                continue
            did = str(item.get("id") or "").strip()
            if not did or did in documents:
                continue
            dtype = str(item.get("type") or item.get("role") or "memo").strip()
            if dtype not in DOCUMENT_ROLES:
                continue
            doc_entry = {"role": dtype, "audience": str(item.get("audience") or "").strip()}
            for k in _PAGE_FIELDS + ("page_kind", "counted"):
                if k in item and item[k] is not None:
                    doc_entry[k] = item[k]
            try:
                parse_task_document({"id": did, "paper_document": doc_entry})
            except ValueError:
                continue
            documents[did] = doc_entry
    return documents
