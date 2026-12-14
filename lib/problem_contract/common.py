# -*- coding: utf-8 -*-
"""Shared primitives for the generic problem-contract checker.

Nothing in this package knows a specific competition problem.  Coordinate
systems, event definitions, physical constraints, delivery windows, claims and
figure semantics all come from ``reports/PROBLEM_CONTRACT.json``; this module
only reads that data and applies the same rules to every run.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_ID = re.compile(r"^[a-z][a-z0-9_.-]{1,63}$")
BOUND_KINDS = ("mathematical", "feasible", "numerical", "empirical")
STAGES = ("code", "audit", "robustness", "drawio", "figreview", "write",
          "format", "cross", "verify", "all")
PAPER_STAGES = {"write", "format", "cross", "verify", "all"}
CHECK_STAGES = {"code", "audit", "robustness", "drawio", "figreview", "write",
                "format", "cross", "verify", "all"}


def read_json(root: Path, rel: str):
    """Read project JSON with the encoding fallbacks the rest of the repo uses."""
    path = Path(root) / rel
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "gbk", "cp936"):
        try:
            return json.loads(raw.decode(encoding))
        except UnicodeDecodeError:
            continue
    return json.loads(raw.decode("utf-8", errors="replace"))


def read_text(root: Path, rel: str) -> str:
    path = Path(root) / rel
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "gbk", "cp936"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def pointer(data, key: str):
    """Resolve a JSON pointer (``/a/b/0``); same syntax as the result contract."""
    if key == "":
        return data
    if not isinstance(key, str) or not key.startswith("/"):
        raise ValueError("Use a JSON pointer, e.g. /objective")
    for part in key[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(data, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", part):
                raise ValueError(f"Invalid JSON pointer array index: {part!r}")
            try:
                data = data[int(part)]
            except IndexError as exc:
                raise ValueError(
                    f"JSON pointer array index out of range: {part!r}") from exc
        elif isinstance(data, dict):
            data = data[part]
        else:
            raise ValueError(f"JSON pointer walks through a scalar at {part!r}")
    return data


def norm(value) -> str:
    return re.sub(r"\s+", " ", str(value).replace("　", " ")).strip()


def valid_id(value) -> bool:
    return isinstance(value, str) and bool(_ID.fullmatch(value))


def issue(issue_id: str, target: str, evidence: str, fix: str,
          severity: str = "hard") -> dict:
    """One machine-readable finding.

    ``target`` is the stage that can fix it: ``code`` for results/contract,
    ``drawio`` for figure semantics, ``write`` for paper wording.
    """
    return {"id": issue_id, "severity": severity, "target": target,
            "evidence": evidence, "fix": fix}


def text_has(text: str, token: str) -> bool:
    return norm(token) in norm(text)


def missing_tokens(text: str, tokens) -> list[str]:
    return [str(t) for t in (tokens or []) if not text_has(text, str(t))]
