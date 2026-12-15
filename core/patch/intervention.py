"""User natural-language intervention parser, decisions ledger store, and pin anchor sync."""

from __future__ import annotations

import re
import uuid
from typing import Iterable, Literal

from core.context.pin_anchors import refresh_pin_anchors
from core.contracts.schemas import DecisionEntry, DecisionsLedger, utc_now_iso
from core.contracts.state_io import load_validated_json, save_validated_json
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths

_CLAUSE_SPLIT_RE = re.compile(r"[；;。\n]+")
_REJECT_HINT_RE = re.compile(
    r"(?:不要|别用|不用|禁止|禁用|放弃|剔除|移去|改掉|换成别的|do not use|don't use|avoid|forbid|reject|drop)",
    re.I,
)
_ACCEPT_HINT_RE = re.compile(
    r"(?:改用|采用|使用|保留|必须|增加|加上|优先|use|adopt|keep|require|switch to|prefer)",
    re.I,
)


def parse_intervention_clauses(raw_text: str) -> tuple[list[str], list[str]]:
    """Heuristically split natural-language guidance into (accepted, rejected) preference clauses."""
    accepted: list[str] = []
    rejected: list[str] = []
    for clause in _CLAUSE_SPLIT_RE.split(raw_text.strip()):
        part = clause.strip(" ,，")
        if not part:
            continue
        has_reject = bool(_REJECT_HINT_RE.search(part))
        has_accept = bool(_ACCEPT_HINT_RE.search(part))
        if has_reject and not has_accept:
            rejected.append(part)
        elif has_accept and not has_reject:
            accepted.append(part)
        elif has_reject and has_accept:
            # Handle combined sentences such as "不要用遗传算法，改用 MILP".
            sub_parts = re.split(r"[,，]+", part)
            for sub in sub_parts:
                s = sub.strip()
                if not s:
                    continue
                if _REJECT_HINT_RE.search(s):
                    rejected.append(s)
                else:
                    accepted.append(s)
        else:
            accepted.append(part)
    return accepted, rejected


def load_decisions(ws: WorkspacePaths) -> DecisionsLedger:
    """Load .workspace/decisions.json, failing closed if the existing file is corrupt."""
    return load_validated_json(ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)


def record_intervention(
    ws: WorkspacePaths,
    *,
    unit: str,
    user_raw_text: str,
    scope: Iterable[str] = (),
    accepted: Iterable[str] = (),
    rejected: Iterable[str] = (),
    entry_type: Literal["confirmation", "intervention", "figure_override", "patch"] = "intervention",
    reference_id: str = "",
) -> DecisionEntry:
    """Persist one user decision into decisions.json and immediately refresh pin_anchors.json."""
    acc_list = [str(x).strip() for x in accepted if str(x).strip()]
    rej_list = [str(x).strip() for x in rejected if str(x).strip()]
    if not acc_list and not rej_list and user_raw_text.strip():
        acc_list, rej_list = parse_intervention_clauses(user_raw_text)

    with workspace_lock_for(ws.root):
        ledger = load_decisions(ws)
        ref = str(reference_id or "").strip()
        if ref:
            for existing in reversed(ledger.entries):
                if existing.reference_id == ref and existing.type == entry_type:
                    return existing
        entry = DecisionEntry(
            id=f"dec_{uuid.uuid4().hex[:8]}",
            unit=unit.upper() if unit.upper().startswith("U") else unit,
            scope=[str(s).strip() for s in scope if str(s).strip()],
            type=entry_type,
            user_raw_text=user_raw_text.strip(),
            accepted=acc_list,
            rejected=rej_list,
            timestamp=utc_now_iso(),
            reference_id=ref,
        )
        ledger.entries.append(entry)
        save_validated_json(ws.decisions_json, ledger)
        refresh_pin_anchors(ws)
        return entry
