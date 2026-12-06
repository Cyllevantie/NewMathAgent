# -*- coding: utf-8 -*-
"""Generate the English terminology convention from structured sources.

This is not a translation table.  It reads only English/structured evidence:

* the English Notations table in ``paper/sections/3_notations.tex`` (after ⑨
  has authored it);
* field names and units in ``figures/DATA_MANIFEST.json``, resolved through the
  project's optional ``config/paper_terms_vocabulary.json`` seed table.

Every generated row keeps a stable ``id``, the canonical English ``english``,
an optional ``symbol`` and ``unit``.  Unknown fields are returned in
``unresolved``; the writer determines the concept from reports/data and writes
the domain's standard English name directly, adding ``source`` when external
evidence is used.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

TERMS_REL = "reports/PAPER_TERMS.json"
NOTATION_REL = "paper/sections/3_notations.tex"
DATA_MANIFEST_REL = "figures/DATA_MANIFEST.json"
VOCAB_REL = "config/paper_terms_vocabulary.json"
_CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
_PLACEHOLDER_RE = re.compile(r"<[^<>\n]{3,}>|\b(?:TODO|TBD)\b")


def _vocabulary(root: Path) -> dict:
    """Load the project's English term seeds.

    The table lives in ``config/`` because symbol→concept is contest-owned, not
    a property of this library.  A project that has no table gets no guesses:
    every DATA_MANIFEST field is reported as unresolved for the writer.
    """
    data = _read_json(root / VOCAB_REL)
    if not isinstance(data, dict):
        data = {}

    def pairs(name):
        out = {}
        section = data.get(name)
        if not isinstance(section, dict):
            return out
        for key, value in section.items():
            if isinstance(value, list) and len(value) >= 2:
                out[str(key)] = tuple(str(x) for x in value)
        return out

    skip = data.get("skip")
    return {
        "bases": pairs("bases"),
        "modifiers": pairs("modifiers"),
        "special": pairs("special"),
        "skip": {str(x) for x in skip} if isinstance(skip, list) else set(),
    }


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def _slug(text: str) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "_", text.strip().lower()).strip("_")
    return value


def _clean_cell(text: str) -> str:
    value = text.strip()
    value = re.sub(r"\\\\+$", "", value).rstrip()
    value = re.sub(r"^\\+[A-Za-z]+\s*", "", value)
    value = value.strip("$ {}")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _clean_unit(text: str) -> str:
    value = _clean_cell(text)
    value = value.replace("$", "")
    value = value.replace("^\\circ", "°").replace("\\circ", "°")
    return re.sub(r"\s+", " ", value).strip()


def _notation_terms(root: Path) -> tuple[list[dict], list[dict]]:
    path = root / NOTATION_REL
    if not path.is_file():
        return [], []
    text = _strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    terms, unresolved = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if "&" not in line or line.startswith(("\\toprule", "\\midrule", "\\bottomrule")):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)&", line)]
        if len(cells) < 2:
            continue
        symbol = _clean_cell(cells[0])
        english = _clean_cell(cells[1])
        unit = _clean_unit(cells[2]) if len(cells) > 2 else ""
        if english.lower() in {"description", "meaning", "symbol", "unit"}:
            continue
        if not english:
            continue
        if _CJK_RE.search(english) or _PLACEHOLDER_RE.search(english):
            unresolved.append({"source": NOTATION_REL, "key": symbol or english,
                               "why": "描述为中文或占位符；按语义直接写学科惯用英文名"})
            continue
        term_id = _slug(english)
        if not term_id:
            continue
        row = {"id": term_id, "english": english}
        if symbol:
            row["symbol"] = symbol
        if unit and not _CJK_RE.search(unit) and not _PLACEHOLDER_RE.search(unit):
            row["unit"] = unit
        terms.append(row)
    return terms, unresolved


def _data_term(key: str, unit: str, vocab: dict) -> dict | None:
    if key in vocab["skip"]:
        return None
    special = vocab["special"].get(key)
    if special:
        english, symbol = special[0], special[1]
        fixed_unit = special[2] if len(special) > 2 else unit
        unit = fixed_unit if fixed_unit is not None else unit
        row = {"id": _slug(english), "english": english, "symbol": symbol}
        if unit:
            row["unit"] = unit
        return row
    bases, modifiers = vocab["bases"], vocab["modifiers"]
    base = key
    suffix = ""
    if "_" in key:
        maybe_base, maybe_suffix = key.rsplit("_", 1)
        if maybe_base in bases and maybe_suffix in modifiers:
            base, suffix = maybe_base, maybe_suffix
    if base not in bases:
        return None
    english, symbol = bases[base]
    if suffix:
        word, mark = modifiers[suffix]
        english = f"{word} {english}"
        symbol = f"{symbol}{mark}"
    return {"id": _slug(english), "english": english, "symbol": symbol,
            **({"unit": unit} if unit else {})}


def _data_terms(root: Path) -> tuple[list[dict], list[dict]]:
    data = _read_json(root / DATA_MANIFEST_REL)
    figures = data.get("figures") if isinstance(data, dict) else None
    if not isinstance(figures, dict):
        return [], []
    vocab = _vocabulary(root)
    terms, seen = [], set()
    unresolved, unknown = [], set()
    for entry in figures.values():
        if not isinstance(entry, dict):
            continue
        fields = entry.get("fields") or {}
        if not isinstance(fields, dict):
            continue
        for key, meta in fields.items():
            key = str(key)
            unit = str((meta or {}).get("unit") or "").strip() if isinstance(meta, dict) else ""
            row = _data_term(key, unit, vocab)
            if row:
                if row["id"] not in seen:
                    seen.add(row["id"])
                    terms.append(row)
            elif key not in vocab["skip"] and key not in unknown:
                unknown.add(key)
                unresolved.append({"source": DATA_MANIFEST_REL, "key": key,
                                   "why": "生成器未覆盖；按论文含义直接写学科惯用英文名"})
    return terms, unresolved


def _merge(existing: list[dict], generated: list[dict]) -> tuple[list[dict], list[dict]]:
    out = [dict(x) for x in existing if isinstance(x, dict)]
    by_id = {str(x.get("id") or ""): x for x in out}
    conflicts = []
    for row in generated:
        rid = str(row.get("id") or "")
        if not rid:
            continue
        if rid in by_id:
            old = str(by_id[rid].get("english") or "").strip()
            new = str(row.get("english") or "").strip()
            if old.casefold() != new.casefold():
                conflicts.append({"id": rid, "kept": old, "generated": new})
            continue
        out.append(row)
        by_id[rid] = row
    return out, conflicts


def generate_terms(root, force: bool = False) -> dict:
    """Merge notation/data terms into ``reports/PAPER_TERMS.json``.

    Existing hand-authored rows win unless ``force`` is true.  Every generated
    row comes from an English notation row or a structured field/unit, never
    from a Chinese sentence.
    """
    root = Path(root).resolve()
    path = root / TERMS_REL
    existing = []
    if path.is_file() and not force:
        data = _read_json(path)
        if isinstance(data, dict) and isinstance(data.get("terms"), list):
            existing = data["terms"]
    notation, notation_unresolved = _notation_terms(root)
    data_terms, data_unresolved = _data_terms(root)
    generated = notation + data_terms
    terms, conflicts = _merge(existing, generated)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "terms": terms},
                               ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    return {
        "status": "PASS",
        "path": TERMS_REL,
        "terms": len(terms),
        "notation": len(notation),
        "data_manifest": len(data_terms),
        "added": len(terms) - len(existing),
        "conflicts": conflicts,
        # The writer determines the concept from reports/data and writes the
        # domain's standard English name directly; this is not a translation
        # table and an unknown field is not left out of the paper.
        "unresolved": notation_unresolved + data_unresolved,
    }
