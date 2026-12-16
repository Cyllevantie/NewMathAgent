"""Share the same reference diagnostics between the compiler and publication checks."""
from __future__ import annotations

import re
from pathlib import Path

_UNDEFINED = re.compile(
    r"(?:LaTeX|Package [\w-]+) Warning:\s*(?:Citation|Reference)\s+"
    r"[‘'`]([^'’\r\n]+)['’][^\r\n]*?\bundefined\b", re.I,
)
_RERUN = re.compile(
    r"There were undefined (?:references|citations)|Label\(s\) may have changed|"
    r"Rerun to get (?:cross-references|citations) right|Please \(re\)run Biber", re.I,
)


def reference_warnings(text: str) -> list[str]:
    """Return unresolved keys and rerun warnings, including TeX's wrapped log lines."""
    text = re.sub(r"(?m)^(.{79})\r?\n", r"\1", text)
    keys = [m.group(1) for m in _UNDEFINED.finditer(text)]
    if keys:
        return list(dict.fromkeys(keys))
    return list(dict.fromkeys(m.group(0) for m in _RERUN.finditer(text)))


def reference_error(paper_dir: Path) -> str:
    log = paper_dir / "main.log"
    if not log.is_file():
        return ""
    warnings = reference_warnings(log.read_text(encoding="utf-8", errors="replace"))
    if not warnings:
        return ""
    return "论文引用尚未解析，请修复引用并重新编译。" + "、".join(warnings[:12])
