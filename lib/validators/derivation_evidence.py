"""Identify the current text of each derivation for verification and scoped edits."""

import hashlib
import re
from pathlib import Path

EQUATION_ID = re.compile(r"\beq:[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]*[A-Za-z0-9_-]\b")


def derivation_hashes(ledger: Path) -> dict[str, str]:
    """Hash each numbered block, including repeated mentions of the same formula."""
    if not ledger.is_file():
        return {}
    source = ledger.read_text(encoding="utf-8-sig")
    matches = list(EQUATION_ID.finditer(source))
    blocks: dict[str, list[str]] = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(source)
        blocks.setdefault(match.group(), []).append(source[match.start():end].strip())
    return {key: hashlib.sha256("\n".join(parts).encode()).hexdigest() for key, parts in blocks.items()}


def derivation_issues(eq_id: str, entry: object, hashes: dict[str, str]) -> list[str]:
    """Check a verification receipt against the current ledger block."""
    if not isinstance(entry, dict):
        return [f"{eq_id} 条目必须是对象"]
    issues = []
    if not hashes.get(eq_id) or hashes[eq_id] != entry.get("ledger_sha256"):
        issues.append(
            f"{eq_id} 缺少对应推导或推导内容已变化（DERIVATION_LEDGER.md 该 eq 块哈希与核验记录不一致；"
            "若刚修改过该块，请重新调用 mcp_nma_U2_verify_derivation 核验并更新 DERIVATION_INDEX.json）"
        )
    checks = entry.get("checks")
    if not isinstance(checks, dict) or not checks:
        return issues + [f"{eq_id} 缺少工具核验记录"]
    if any(not isinstance(v, dict) or v.get("verified") is not True or not v.get("inputs")
           for v in checks.values()):
        issues.append(f"{eq_id} 存在失败或不完整的核验记录")
    if entry.get("sympy_verified") is not True or "verify_derivation" not in checks:
        issues.append(f"{eq_id} 缺少推导核验章")
    return issues
