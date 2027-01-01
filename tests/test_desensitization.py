"""Repository-wide hygiene checks for clean technical copy and Skill size limits."""

from __future__ import annotations

import re
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]

SCAN_DIRS = (
    "core",
    "lib",
    "api",
    "skills",
    "templates",
    "knowledge",
    "config",
    "runtime",
    "web/src",
)
ROOT_SCAN_FILES = (
    "run.bat",
    "run.ps1",
)

TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".json",
    ".tex",
    ".sty",
    ".cls",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".css",
    ".html",
    ".yml",
    ".yaml",
    ".toml",
    ".txt",
}

FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("external_product_a", re.compile(r"\bmodex\b", re.IGNORECASE)),
    ("external_product_b", re.compile(r"\bmathuu\b", re.IGNORECASE)),
    ("external_tool_a", re.compile(r"dsh[-_]live[-_]compact", re.IGNORECASE)),
    ("external_org_a", re.compile(r"\btranquillitatis\b", re.IGNORECASE)),
    ("external_tool_b", re.compile(r"claude[-_\s]?code", re.IGNORECASE)),
    ("external_tool_c", re.compile(r"\bcordis\b", re.IGNORECASE)),
    ("legacy_folder_ref", re.compile(r"new\s+math\s+agent|nma优化", re.IGNORECASE)),
    ("attribution_cn", re.compile(r"参考了|借鉴自|借鉴了|移植自|抄自|源自旧|旧版|旧仓|老版本|原版架构|原来是|以前是|从⑩前移")),
]

MAX_MAIN_SKILL_BYTES = 8192


def _iter_scanned_files() -> list[Path]:
    files: list[Path] = []
    for rel_dir in SCAN_DIRS:
        base = APP_ROOT / rel_dir
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or "node_modules" in path.parts:
                continue
            rel_posix = path.relative_to(APP_ROOT).as_posix()
            if rel_posix.startswith("runtime/zcode-custom/") or rel_posix.startswith("core/figures/html_templates/katex/"):
                continue
            if path.suffix.lower() in TEXT_SUFFIXES:
                files.append(path)
    for root_file in ROOT_SCAN_FILES:
        cand = APP_ROOT / root_file
        if cand.is_file():
            files.append(cand)
    return sorted(files)


def test_no_forbidden_references_in_business_files() -> None:
    """Assert zero external product names or legacy attribution wording across source files."""
    violations: list[str] = []
    for path in _iter_scanned_files():
        content = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(APP_ROOT).as_posix()
        for lineno, line in enumerate(content.splitlines(), start=1):
            for label, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{rel}:{lineno} [{label}]: {line.strip()[:120]}")
    assert not violations, "Desensitization violations found:\n" + "\n".join(violations[:30])


def test_unit_skills_size_and_focus_header() -> None:
    """Ensure every unit main Skill stays within 8 KB and declares FOCUS_PATCH_SCOPE."""
    skills_dir = APP_ROOT / "skills"
    if not skills_dir.exists():
        return
    for skill_file in sorted(skills_dir.glob("u*/SKILL.md")):
        raw = skill_file.read_bytes()
        rel = skill_file.relative_to(APP_ROOT).as_posix()
        assert len(raw) <= MAX_MAIN_SKILL_BYTES, f"{rel} exceeds {MAX_MAIN_SKILL_BYTES} bytes ({len(raw)})"
        head = "\n".join(raw.decode("utf-8").splitlines()[:15])
        assert "FOCUS_PATCH_SCOPE" in head, f"{rel} missing FOCUS_PATCH_SCOPE declaration near top"
