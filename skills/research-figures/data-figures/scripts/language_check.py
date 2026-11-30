# -*- coding: utf-8 -*-
"""Shared rendered-figure language check.

The paper template owns the figure language (``reports/FIGURE_CONTEXT.json``).
Resolving that context is not enough: a custom plate/flowchart/SCI-template
script can still hard-code English explanatory labels.  This module reads the
*rendered* PDF spans, so the check sees what the reader sees.

It is deliberately conservative:
  * ``Panel a:`` sentences and source/note footnotes are rejected in every
    language; lowercase ``(a)``/``a.`` panel letters are checked by
    ``panel_letter_problem`` on title-like text, not on data ticks; uppercase
    A/B/C… labels are allowed;
  * data labels / chemical names / style names (strings stored in
    ``figures/data/*.npz``) are allowed verbatim;
  * a short technical allowlist (DMS, StyleFid, LOSO, ...) is allowed;
  * for a Chinese template, a small list of explanatory English terms and any
    multi-word pure-Latin span not covered by the allowlists is reported;
  * for an English template, any CJK span is reported.

The checkers (``audit_studio.py`` and ``check_roadmap_design.py``, plus
``director.gate``'s figure-map validation) call into this module so there is
one rule, not several drifting copies.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

try:
    from lib.visualization import render_facts
except ModuleNotFoundError as exc:
    if exc.name not in {"lib", "lib.visualization"}:
        raise
    # Standalone atlas demos still use the unannotated text rules.
    render_facts = None

RULES_REL = "skills/research-figures/data-figures/assets/language_rules.json"
LABEL_MAP_REL = "reports/FIGURE_LABELS.json"
CONTEXT_REL = "reports/FIGURE_CONTEXT.json"

# Unit products are the only place a middle dot is allowed.  Keep the
# alternation longest-first so ``mg`` is not read as ``m`` + ``g``.
_UNIT = (r"(?:μmol|mmol|kg⁻¹|m⁻¹|s⁻¹|m⁻²|m⁻³|L⁻¹|mL⁻¹|cm³|dm³|mm³|"
         r"kJ|MJ|kW|kWh|MPa|mPa|kPa|mg|μg|mL|μL|mm|cm|km|nm|μm|ms|"
         r"min|mol|atm|bar|ppm|ppb|kg|Pa|Hz|rad|m²|s²|m2|s2|m³|"
         r"°C|J|W|K|N|L|h|d|g|m|s|A|V)")
_UNIT_PRODUCT_RE = re.compile(
    rf"(?<![A-Za-z0-9]){_UNIT}(?:·{_UNIT})+(?![A-Za-z0-9])")
_PANEL_LETTER = re.compile(
    r"^(?:[（(]\s*[a-d]\s*[)）]|[a-d]\s*[)）.．、:：])")
_PANEL_LETTER_UPPER = re.compile(
    r"^(?:[（(]\s*[A-Z]\s*[)）]|[A-Z]\s*(?:[.)）.．、:：])?$)")
_PANEL_WORD_START = re.compile(r"^[a-d]\s+\S")
_PANEL_WORD = re.compile(r"\bPanel\s+[A-Za-z]\b|面板\s*[A-Za-z]\s*[:：]", re.I)
_FOOTNOTE = re.compile(r"(?:数据来源|来源|Source|Note|注)\s*[:：]", re.I)


def panel_letter_problem(text: str, *, allow_uppercase: bool = True) -> str:
    """Return a problem for lowercase ``(a)``/``a.``/``a 主结果``/``a``.

    Callers apply this to title-like objects (axes titles, figure text,
    drawio cells), not to tick labels: a category tick ``a`` is a data label,
    not a panel letter.  Bare letters are limited to lowercase a–d so
    ``R: 2`` and ``C 阈值 2.0`` stay legitimate dimension labels; uppercase
    A/B/C… labels are the multi-panel convention and pass.
    """
    value = _norm(text)
    if (_PANEL_LETTER.match(value) or _PANEL_WORD_START.match(value)
            or re.fullmatch(r"[a-d]", value)):
        return f"图内不要小写 a/b/c 面板字母「{value}」"
    if not allow_uppercase and _PANEL_LETTER_UPPER.match(value):
        return f"图内不要面板字母「{value}」"
    return ""


def load_rules(root: Path) -> dict:
    try:
        return json.loads((Path(root) / RULES_REL).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def context_language(root: Path) -> str:
    """Template language from ``reports/FIGURE_CONTEXT.json`` (empty if absent)."""
    try:
        data = json.loads((Path(root) / CONTEXT_REL).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    value = data.get("language") if isinstance(data, dict) else ""
    return str(value or "")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _bundle_strings(root: Path) -> set[str]:
    labels: set[str] = set()
    try:
        import numpy as np
    except Exception:
        return labels
    for path in sorted((Path(root) / "figures" / "data").glob("*.npz")):
        try:
            with np.load(path, allow_pickle=True) as data:
                for key in data.files:
                    arr = data[key]
                    if getattr(arr, "ndim", 0) != 1:
                        continue
                    for value in (arr.tolist() if hasattr(arr, "tolist") else []):
                        if isinstance(value, str):
                            v = _norm(value)
                            if v:
                                labels.add(v)
        except Exception:
            continue
    return labels


def data_labels(root: Path) -> set[str]:
    """Lower-cased bundle labels (back-compat for the allowlists/tests)."""
    return {v.lower() for v in _bundle_strings(root)}


def data_labels_exact(root: Path) -> set[str]:
    """Bundle labels with their original case (for the zh display map)."""
    return _bundle_strings(root)


def load_label_map(root: Path) -> dict[str, str]:
    """``reports/FIGURE_LABELS.json``: raw data label -> template-language display."""
    try:
        data = json.loads((Path(root) / LABEL_MAP_REL).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    labels = data.get("labels") if isinstance(data, dict) else None
    if not isinstance(labels, dict):
        return {}
    return {str(k): str(v) for k, v in labels.items() if str(k).strip() and str(v).strip()}


def _token_hit(text: str, raw: str) -> bool:
    return bool(re.search(r"(?<![A-Za-z0-9_])" + re.escape(raw) +
                          r"(?![A-Za-z0-9_])", text, flags=re.IGNORECASE))


def _label_like(raw: str) -> bool:
    if len(raw) < 3 or "," in raw or not re.search(r"[A-Za-z]", raw):
        return False
    return True


def _covered_by_longer(text: str, raw: str, mapping: dict[str, str]) -> bool:
    """True when every hit of ``raw`` sits inside a longer mapped label.

    ``Flanders old brown`` contains the key ``Brown``; when the longer
    display 弗兰德老棕 is present, the word Brown is already explained by its
    parent phrase.  Same for ``Low/No alcohol`` and the key ``alcohol``.
    """
    for other, translated in mapping.items():
        if len(other) <= len(raw) or raw.lower() not in other.lower():
            continue
        if not _token_hit(text, other):
            continue
        if translated in text:
            return True
        if re.search(re.escape(translated) + r"\s*[（(]\s*" +
                     re.escape(other) + r"\s*[）)]", text):
            return True
    return False


def _data_label_issues(text: str, raw_labels: set[str], label_map: dict[str, str],
                       allowed_terms: set[str]) -> list[str]:
    """zh figures must not show raw style/compound/sensory labels.

    ``二甲基硫（DMS）`` is allowed: the Chinese display is present and the raw
    ID is only a parenthetical traceability tag.  A bare ``DMS`` / ``Tripel`` /
    ``isopentyl_acetate`` is rejected.
    """
    issues: list[str] = []
    seen: set[str] = set()
    for raw, translated in label_map.items():
        if not translated or raw == translated:
            continue
        if not _token_hit(text, raw):
            continue
        if translated in text:
            continue
        if re.search(re.escape(translated) + r"\s*[（(]\s*" +
                     re.escape(raw) + r"\s*[）)]", text):
            continue
        if _covered_by_longer(text, raw, label_map):
            continue
        key = f"trans:{translated.lower()}"
        if key not in seen:
            seen.add(key)
            issues.append(f"图内数据标签「{raw}」应显示为「{translated}」")
    mapped_lower = {k.lower() for k in label_map}
    for raw in raw_labels:
        if raw.lower() in mapped_lower or raw.lower() in allowed_terms:
            continue
        if not _label_like(raw):
            continue
        if _token_hit(text, raw):
            key = f"raw:{raw}"
            if key not in seen:
                seen.add(key)
                issues.append(f"图内数据标签「{raw}」缺中文映射"
                              f"（{LABEL_MAP_REL}）")
    return issues


def span_problems(text: str, language: str | None, rules: dict,
                  labels: set[str] | None = None,
                  raw_labels: set[str] | None = None,
                  label_map: dict[str, str] | None = None, *,
                  annotation=None, root=None) -> list[str]:
    text = _norm(text)
    if not text:
        return []
    labels = labels or set()
    raw_labels = raw_labels or set()
    label_map = label_map or {}
    # Panel words and source notes are text-shape rules, not language rules.
    # ``(a)`` letters are object-aware: ``panel_letter_problem`` is applied to
    # titles/cells so a legitimate category tick ``a`` is not rejected.
    if _PANEL_WORD.search(text):
        return [f"图内不要 Panel a: 这类说明句「{text}」"]
    if _FOOTNOTE.search(text):
        return [f"图内不要来源/注脚「{text}」"]
    # Figure text is facts, not equations.  "迁移后 = 源值", "J = 0.5",
    # "λ=1", "点位置=值" are all descriptions that read better with a colon
    # or prose.  Equations belong in the paper body / LaTeX caption, not in
    # the pixels.  This is language-independent, so check it before the
    # zh/en branches and before the data-label allowlist.
    if "=" in text:
        if render_facts is None or not render_facts.annotation_valid(root, annotation, text=text):
            return [f"图内文字含等号「{text}」；几何对象的必要数学标注须绑定用途和模型来源"]
    # The middle dot is a separator the user rejected in figure labels
    # ("是·达标", "M4·alcohol", "A · B").  Keep it only for real unit
    # products such as kg·kg⁻¹ / N·m.  Anything left after removing unit
    # products is a label separator -> reject.
    if "·" in text and "·" in _UNIT_PRODUCT_RE.sub("", text):
        return [f"图内文字用「·」作分隔「{text}」；改用冒号/分号"
                f"（单位 kg·kg⁻¹ 这类写法除外）"]
    # Internal file names and run codes belong in the appendix, not the pixels.
    # ``csv``/``xlsx`` are allowed as method words, but ``1.csv``/``3.xlsx``
    # and year-tagged run codes (e.g. ``2024B``) are internal artifacts.
    if re.search(r"(?<![A-Za-z0-9_.])(?:\d+\.(?:csv|xlsx|xls|json|py)|"
                 r"result\d*\.[A-Za-z0-9]+|(?:19|20)\d{2}[A-Z])(?![A-Za-z0-9_])"
                 r"|(?<![A-Za-z0-9_.])(?:code/|figures/|tmp/)",
                 text, flags=re.IGNORECASE):
        return [f"图内文字出现内部文件名/试算代号「{text}」；"
                f"改成论文里的数据名或口径名"]
    if language not in {"zh", "en"}:
        return []
    low = text.lower()
    if language == "en":
        return [f"图内出现中文「{text}」，但模板语言是英文"] if re.search(r"[一-鿿]", text) else []

    allowed_terms = {str(x).strip().lower() for x in (rules.get("zh_allowed_terms") or [])}
    allowed_phrases = {str(x).strip().lower() for x in (rules.get("zh_allowed_phrases") or [])}
    # Data labels (styles/compounds/sensory dimensions) are NOT exempt: zh
    # figures must use the Chinese display from reports/FIGURE_LABELS.json.
    # This runs before the data-label allowlist below.
    if raw_labels and label_map:
        data_issues = _data_label_issues(text, raw_labels, label_map, allowed_terms)
        if data_issues:
            return data_issues
    if low in labels or low in allowed_terms:
        return []
    if any(label and (low == label or low.startswith(label + " ") or low.endswith(" " + label))
           for label in labels):
        return []

    problems: list[str] = []
    for term in (rules.get("zh_forbidden_terms") or []):
        term = str(term).strip()
        if not term:
            continue
        if re.search(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", text,
                     flags=re.IGNORECASE):
            problems.append(f"图内英文说明「{text}」含应中文化的词「{term}」")
            break
    if problems:
        return problems

    if low in allowed_phrases or any(phrase and phrase in low for phrase in allowed_phrases):
        return []

    # A pure-Latin phrase with at least two *explanatory* words is almost
    # always an English label.  Single-letter variables, uppercase
    # abbreviations (FV, N, SD) and units are technical, not explanatory:
    # "t ≤ T？" and "FV N 320，Δt 1 s" must pass.
    # Data labels (style names such as "Flanders old brown") were filtered above.
    words = re.findall(r"[A-Za-z]+", text)
    explanatory = [w for w in words
                   if len(w) >= 3 and any(ch.islower() for ch in w)]
    if (re.search(r"[A-Za-z]", text) and not re.search(r"[一-鿿]", text)
            and not re.search(r"[_.·×/]", text)
            and len(explanatory) >= 2):
        problems.append(f"图内多词英文标签「{text}」在中文模板里应改成中文")
    return problems


def pdf_text_spans(path: Path) -> list[str]:
    try:
        import pymupdf as fitz  # PyMuPDF >= 1.24
    except Exception:
        try:
            import fitz  # older PyMuPDF
        except Exception:
            return []
    out: list[str] = []
    try:
        with fitz.open(str(path)) as doc:
            for page in doc:
                for block in page.get_text("dict").get("blocks", []):
                    for line in block.get("lines", []):
                        for span in line.get("spans", []):
                            t = _norm(span.get("text", ""))
                            if t:
                                out.append(t)
    except Exception:
        return []
    return out


def pdf_problems(root: Path, pdf: Path, language: str | None = None,
                 rules: dict | None = None, labels: set[str] | None = None) -> list[str]:
    language = language or context_language(root)
    rules = rules if rules is not None else load_rules(root)
    labels = labels if labels is not None else data_labels(root)
    raw_labels = data_labels_exact(root)
    label_map = load_label_map(root)
    problems: list[str] = []
    seen: set[str] = set()
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        with fitz.open(pdf) as doc:
            spans = [span for page in doc for block in page.get_text("dict").get("blocks", [])
                     for line in block.get("lines", []) for span in line.get("spans", [])]
    except Exception:
        spans = [{"text": text, "bbox": []} for text in pdf_text_spans(pdf)]
    for span in spans:
        text = _norm(span.get("text", ""))
        annotation = (render_facts.pdf_annotation(root, pdf, text, span.get("bbox", []))
                      if render_facts is not None and "=" in text else None)
        for problem in span_problems(text, language, rules, labels,
                                     raw_labels, label_map, annotation=annotation, root=root):
            key = problem.lower()
            if key in seen:
                continue
            seen.add(key)
            problems.append(f"{pdf.name}: {problem}")
    return problems
