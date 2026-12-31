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
    r"Rerun to get (?:cross-references|citations|outlines) right|"
    r"Package rerunfilecheck Warning:\s*File [`'‘][^'\r\n]+['’] has changed|"
    r"Please \(re\)run Biber", re.I,
)
_FATAL = re.compile(r"^!\s*.+|Emergency stop\.?|Fatal error occurred|no output PDF file produced|"
                    r"^.+?\.tex:\d+:\s*(?:LaTeX Error|Undefined control sequence|Package .+? Error)",
                    re.I | re.M)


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
    text = log.read_text(encoding="utf-8", errors="replace")
    failure = _FATAL.search(text)
    if failure:
        return "论文编译失败，旧 PDF 不可用于终验。请修复并重新编译。" + failure[0][:220]
    warnings = reference_warnings(text)
    if not warnings:
        return ""
    return "论文引用尚未解析，请修复引用并重新编译。" + "、".join(warnings[:12])
