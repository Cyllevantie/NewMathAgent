"""Derive stage identities and ordering while retaining document responsibilities."""
from __future__ import annotations

import re
from pathlib import Path


class StageDocumentError(ValueError):
    """A stage document cannot be matched to the authoritative catalog."""


_ENTRY_SKILL = "0Start-mathmodel"
_CIRCLES = "⓪①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def _read(root, relative):
    """Read without translating line endings."""
    try:
        return (root / relative).read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise StageDocumentError(f"{relative}: cannot read UTF-8 document: {exc}") from exc


def _unique_line(lines, text, relative):
    found = [i for i, line in enumerate(lines) if line.strip() == text]
    if len(found) != 1:
        raise StageDocumentError(f"{relative}: expected one boundary {text!r}, found {len(found)}")
    return found[0]


def _table_rows(lines, header, relative):
    start = _unique_line(lines, header, relative) + 1
    if start >= len(lines) or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+\s*", lines[start]):
        raise StageDocumentError(f"{relative}: missing separator after {header!r}")
    start += 1
    end = start
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    if start == end:
        raise StageDocumentError(f"{relative}: stage table is empty")
    return start, end


def _cell(line, column, relative):
    pipes = [match.start() for match in re.finditer(r"(?<!\\)\|", line)]
    if len(pipes) <= column + 1:
        raise StageDocumentError(f"{relative}: malformed stage row: {line.strip()}")
    start, end = pipes[column] + 1, pipes[column + 1]
    return start, end, line[start:end]


def _replace_cell(line, column, value, relative):
    start, end, cell = _cell(line, column, relative)
    match = re.fullmatch(r"(\s*)(.*?)(\s*)", cell)
    return line[:start] + match[1] + value + match[3] + line[end:]


def _table_skill(line, column, relative, linked=False):
    cell = _cell(line, column, relative)[2].strip()
    if linked:
        match = re.fullmatch(r"\[`([^`]+)`\]\(skills/([^/]+)/SKILL\.md\)", cell)
        if not match or match[1] != match[2]:
            raise StageDocumentError(f"{relative}: invalid stage skill link: {cell}")
        return match[1]
    match = re.fullmatch(r"`([^`]+)`", cell)
    return match[1] if match else cell


def _arrange(rows, stages, relative, key, renumber=None, entry=False):
    """Preserve each keyed row; derive its position and optional numeric prefix."""
    indexes = {stage["skill"]: i for i, stage in enumerate(stages)}
    stored = {}
    for row in rows:
        skill = key(row)
        if skill in stored:
            raise StageDocumentError(f"{relative}: duplicate stage row: {skill}")
        if skill not in indexes and not (entry and skill == _ENTRY_SKILL):
            raise StageDocumentError(f"{relative}: unknown stage row: {skill}")
        stored[skill] = row
    missing = [skill for skill in indexes if skill not in stored]
    if missing:
        raise StageDocumentError(f"{relative}: missing stage rows; fill responsibilities: {', '.join(missing)}")
    ordered = list(indexes)
    if _ENTRY_SKILL in stored:
        intake = next((i for i, stage in enumerate(stages) if stage["id"] == "intake"), None)
        if intake is None:
            raise StageDocumentError(f"{relative}: chain entry requires the intake stage")
        ordered.insert(intake + 1, _ENTRY_SKILL)
    return [renumber(stored[skill], indexes.get(skill)) if renumber else stored[skill]
            for skill in ordered]


def _derive_table(text, header, column, stages, relative, numbered=False, entry=False, linked=False):
    lines = text.splitlines(keepends=True)
    start, end = _table_rows(lines, header, relative)

    def renumber(row, index):
        value = "0" if index is None else ("⓪" if index == 0 else str(index))
        return _replace_cell(row, 0, value, relative)

    rows = _arrange(lines[start:end], stages, relative,
                    lambda row: _table_skill(row, column, relative, linked),
                    renumber if numbered else None, entry)
    return "".join(lines[:start] + rows + lines[end:])


def _template_rows(lines, heading, relative, workflow):
    section = _unique_line(lines, heading, relative)
    start = next((i for i in range(section + 1, len(lines))
                  if lines[i].strip() == "```markdown"), None)
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].strip() == "```"), None) if start is not None else None
    if end is None:
        raise StageDocumentError(f"{relative}: missing markdown example under {heading!r}")
    if workflow:
        marker = _unique_line(lines[start + 1:end], "workflow:", relative) + start + 1
        if marker + 1 >= end or not re.fullmatch(r"\s*step\s+skills\s*", lines[marker + 1]):
            raise StageDocumentError(f"{relative}: missing workflow columns")
        start = marker + 2
    else:
        start = next((i for i in range(start + 1, end) if lines[i].startswith("- [")), end)
    if start == end or any(not line.strip() for line in lines[start:end]):
        raise StageDocumentError(f"{relative}: empty or interrupted stage example under {heading!r}")
    return start, end


def _derive_template(text, heading, stages, relative, workflow=False, entry=False):
    lines = text.splitlines(keepends=True)
    start, end = _template_rows(lines, heading, relative, workflow)

    def skill(row):
        match = re.match(r"(?:- \[[ xX]\] )?[⓪①-⑳\d]+\.?\s+.*?`([^`]+)`", row)
        if not match:
            raise StageDocumentError(f"{relative}: malformed stage example: {row.strip()}")
        return match[1]

    def renumber(row, index):
        number = "0." if index is None else ("⓪" if index == 0 else f"{index}.")
        return re.sub(r"^((?:- \[[ xX]\] )?)[⓪①-⑳\d]+\.?", lambda match: match[1] + number, row, count=1)

    rows = _arrange(lines[start:end], stages, relative, skill, renumber, entry)
    return "".join(lines[:start] + rows + lines[end:])


def derive_documents(root: Path, stages: list[dict]) -> dict[str, str]:
    """Return ordered stage documents without writing or changing responsibility text."""
    readme, ledger, startup = "README.md", "docs/STAGE_CHAIN.md", "skills/0Start-mathmodel/SKILL.md"
    outputs = {
        readme: _derive_table(_read(root, readme), "| Skill | 用途 | 主要产物 |", 0,
                              stages, readme, entry=True, linked=True),
        ledger: _derive_table(_read(root, ledger), "| # | Skill | 作用 | 产出 |", 1,
                              stages, ledger, numbered=True, entry=True),
    }
    text = _derive_template(_read(root, startup), "### 2. 制定方案", stages, startup, workflow=True)
    text = _derive_template(text, "### 3. 生成待办", stages, startup, entry=True)
    outputs[startup] = _derive_table(text, "| 阶段 | Skill | 作用 | 主要产物 |", 1, stages, startup)
    return outputs


#: 阶段读取表所在文件。表放在 docs/，避免把阶段目录编号混入阶段指令指纹。
READING_MAP = "docs/READING_MAP.md"


def validate_reading_map(root: Path, stages: list[dict]) -> None:
    """Validate the reading map as keyed responsibilities, independent of row order."""
    relative = READING_MAP
    lines = _read(root, relative).splitlines(keepends=True)
    start, end = _table_rows(lines, "| 阶段 | 核心必读（≤2份） | 备注 |", relative)
    catalog = {stage["id"]: (i, stage["skill"]) for i, stage in enumerate(stages)}
    seen = set()
    for line in lines[start:end]:
        cell = _cell(line, 0, relative)[2].strip()
        match = re.fullmatch(r"([⓪①-⑳])\s+([\w-]+)(?:（([^）]+)）)?", cell)
        if not match or match[2] not in catalog:
            raise StageDocumentError(f"{relative}: unknown reading-map stage: {cell}")
        circle, sid, skill = match.groups()
        if sid in seen:
            raise StageDocumentError(f"{relative}: duplicate reading-map stage: {sid}")
        seen.add(sid)
        reading_items = [item.strip() for item in _cell(line, 1, relative)[2].split("；") if item.strip()]
        if not reading_items:
            raise StageDocumentError(f"{relative}: stage {sid} must list at least one required reading item")
        if len(reading_items) > 2:
            raise StageDocumentError(f"{relative}: stage {sid} has more than two required reading items")
        index, expected_skill = catalog[sid]
        if index >= len(_CIRCLES) or circle != _CIRCLES[index] or (skill and skill != expected_skill):
            raise StageDocumentError(f"{relative}: reading-map identity disagrees with catalog: {cell}")
    agents = _read(root, "AGENTS.md")
    for reference in ("docs/STAGE_CHAIN.md", READING_MAP):
        if reference not in agents:
            raise StageDocumentError(f"AGENTS.md: missing {reference} reference")
