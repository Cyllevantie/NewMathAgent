# -*- coding: utf-8 -*-
"""Small table adapters for the contract checks.

The contract describes a table, not a particular file format.  XLSX, CSV and
JSON tables are normalized to ``{"headers": [...], "data": [[...], ...]}`` so
the checks can stay format-agnostic.
"""
from __future__ import annotations

import csv
import statistics
from pathlib import Path

from .common import pointer, read_json


def read_table(root: Path, rel: str, spec: dict | None = None) -> dict:
    spec = spec or {}
    path = Path(root) / rel
    if not path.is_file():
        raise ValueError(f"table does not exist: {rel}")
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        rows, sheet = _read_xlsx(path, spec.get("sheet"))
        return _from_rows(rows, spec, sheet=sheet, rel=rel)
    if suffix == ".csv":
        with path.open("r", encoding=spec.get("encoding", "utf-8-sig"),
                       newline="") as handle:
            rows = [row for row in csv.reader(handle)]
        return _from_rows(rows, spec, sheet=None, rel=rel)
    if suffix == ".json":
        return _from_json(read_json(root, rel), spec, rel=rel)
    raise ValueError(f"unsupported table format: {rel}")


def _read_xlsx(path: Path, sheet: str | None):
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover - dependency is in requirements
        raise ValueError("openpyxl is required to read XLSX tables") from exc
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        name = sheet or workbook.sheetnames[0]
        if name not in workbook.sheetnames:
            raise ValueError(f"sheet not found: {name}")
        worksheet = workbook[name]
        rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
    finally:
        workbook.close()
    return rows, name


def _from_rows(rows: list[list], spec: dict, *, sheet, rel: str) -> dict:
    header_row = spec.get("header_row", 1)
    if not isinstance(header_row, int) or isinstance(header_row, bool) or header_row < 1:
        raise ValueError(f"{rel}: header_row must be a positive integer")
    data_start = spec.get("data_start_row", header_row + 1)
    if not isinstance(data_start, int) or isinstance(data_start, bool) or data_start < header_row:
        raise ValueError(f"{rel}: data_start_row must be at or after header_row")
    if len(rows) < header_row:
        raise ValueError(f"{rel}: table has no header row {header_row}")
    headers = [_cell_text(value) for value in rows[header_row - 1]]
    data = rows[data_start - 1:]
    return {"headers": headers, "data": data, "sheet": sheet, "path": rel}


def _normalize_json_rows(rows: list, headers, rel: str) -> dict:
    if headers is not None and not isinstance(headers, list):
        raise ValueError(f"{rel}: headers must be a list")
    ordered: list[str] = []
    for h in headers or []:
        text = str(h)
        if text not in ordered:
            ordered.append(text)
    if all(isinstance(row, dict) for row in rows):
        for row in rows:
            for key in row:
                text = str(key)
                if text not in ordered:
                    ordered.append(text)
        data = [[row.get(h, row.get(str(h))) for h in ordered] for row in rows]
        return {"headers": ordered, "data": data, "sheet": None, "path": rel}
    data = [list(row) for row in rows]
    if not ordered:
        ordered = ["" for _ in range(max((len(r) for r in data), default=0))]
    return {"headers": ordered, "data": data, "sheet": None, "path": rel}


def _from_json(data, spec: dict, *, rel: str) -> dict:
    rows_pointer = spec.get("rows_pointer", "")
    rows = pointer(data, rows_pointer) if rows_pointer else data
    if isinstance(rows, dict) and "rows" in rows:
        headers = rows.get("headers")
        rows = rows.get("rows")
        if not isinstance(rows, list):
            raise ValueError(f"{rel}: rows must be a list")
        return _normalize_json_rows(rows, headers, rel)
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{rel}: JSON table must be a non-empty list")
    if all(isinstance(row, dict) for row in rows):
        return _normalize_json_rows(rows, None, rel)
    if all(isinstance(row, (list, tuple)) for row in rows):
        return _from_rows([list(row) for row in rows], spec, sheet=None, rel=rel)
    raise ValueError(f"{rel}: unsupported JSON table shape")


def _cell_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def numeric_column(table: dict, column: int) -> list[float]:
    """1-based column; blanks are skipped, non-numeric cells are ignored."""
    if not isinstance(column, int) or column < 1:
        raise ValueError("column index must be a positive integer")
    values = []
    for row in table["data"]:
        if len(row) < column or row[column - 1] in (None, ""):
            continue
        try:
            values.append(float(row[column - 1]))
        except (TypeError, ValueError):
            continue
    return values


def numeric_headers(table: dict, start: int = 1, end: int | None = None) -> list[float]:
    """Numeric column labels in ``headers[start-1:end]``; non-numeric labels skipped."""
    headers = table["headers"]
    end = len(headers) if end is None else min(end, len(headers))
    values = []
    for value in headers[max(0, start - 1):end]:
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue
    return values


def axis_step(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    diffs = [b - a for a, b in zip(values, values[1:]) if b > a]
    return statistics.median(diffs) if diffs else None


def column_span(table: dict) -> tuple[int, int]:
    """1-based inclusive span of columns, ignoring trailing empty headers."""
    headers = table["headers"]
    end = len(headers)
    while end > 0 and headers[end - 1] == "":
        end -= 1
    return 1, max(1, end)


def blank_stats(table: dict, start: int = 1, end: int | None = None) -> tuple[int, int, tuple[int, int] | None]:
    """Blank cells in a 1-based column span over data rows.

    Returns ``(blank, total, first_cell)``.  A row shorter than ``end`` counts
    the missing cells as blank: the table's declared column span is the
    contract, not whatever the exporter happened to write.  ``first_cell`` is
    the 1-based ``(row_in_data, column)`` of the first blank, for a concrete
    error message.
    """
    headers = table["headers"]
    if end is None:
        end = len(headers)
    if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
        raise ValueError("column span must be positive and ordered")
    blank = total = 0
    first = None
    for r_index, row in enumerate(table["data"], start=1):
        for c_index in range(start, end + 1):
            total += 1
            value = row[c_index - 1] if c_index <= len(row) else None
            if value is None or (isinstance(value, str) and not value.strip()):
                blank += 1
                if first is None:
                    first = (r_index, c_index)
    return blank, total, first
