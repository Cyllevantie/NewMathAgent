#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Resolve the figure context: template language, canvas width, font, labels.

The figure text language follows the paper template, not the author's chat
language.  For ``zh/cumcm-latex`` every explanatory label is Chinese; method
names such as TPE, SHAP and AUC may stay in Latin script.

Usage (from the project root):
    python skills/research-figures/data-figures/scripts/resolve_context.py --write
    python skills/research-figures/data-figures/scripts/resolve_context.py --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[4]
TOKENS_PATH = SKILL_ROOT / "assets" / "style.tokens.json"


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def saved_context(root: Path) -> dict:
    """Read the saved figure context, if it exists."""
    data = _read_json(Path(root) / "reports" / "FIGURE_CONTEXT.json")
    return data if isinstance(data, dict) else {}


def paper_width_issue(ctx: dict, width_mm: float | str | None, field: str) -> str | None:
    """Check the planned or exported canvas against the paper's column widths."""
    allowed = [float(ctx.get("width_mm", 0))]
    if ctx.get("half_width_mm"):
        allowed.append(float(ctx["half_width_mm"]))
    if not any(abs(float(width_mm or 0) - width) <= 0.5 for width in allowed):
        return f"{field}={width_mm} 不是模板允许的宽度 {allowed}"
    return None


def _profile_context(root: Path) -> dict:
    """Template/effective-profile fields that own language and figure width.

    A stale paper/structure.json from the previous template must not override
    the user's current selection; `lib.paper_profile` owns that precedence.
    """
    try:
        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        from lib.paper_profile import active_profile
        return active_profile(root)
    except Exception:
        for rel in ("paper/structure.json", "runtime/effective_profile.json"):
            data = _read_json(Path(root) / rel)
            if isinstance(data, dict):
                return data
        return {}


def _cjk_ratio(text: str) -> float:
    if not text:
        return 0.0
    cjk = len(re.findall(r"[一-鿿]", text))
    return cjk / max(1, len(text))


def _template_from_project(root: Path) -> tuple[str | None, str]:
    """Return (template, reason) from the project's own declarations."""
    for rel, key in (("config/delivery.local.json", "template"),
                     ("paper/structure.json", "template")):
        data = _read_json(root / rel)
        if isinstance(data, dict) and data.get(key):
            return str(data[key]), f"{rel}:{key}"

    tpl_root = root / "skills" / "9Paper-writing" / "templates"
    mains = sorted(tpl_root.glob("*/*/roles.json"))
    if len(mains) == 1:
        return mains[0].parent.relative_to(tpl_root).as_posix(), "single template family"

    # Last resort: inspect the compiled paper source.  This is deliberately
    # conservative: only used when no config/template declaration exists.
    for rel in ("paper/main.tex", "paper/paper-structure.tex"):
        p = root / rel
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")[:4000]
            if _cjk_ratio(text) >= 0.03:
                return "zh/unknown", f"{rel}: CJK text"
            return "en/unknown", f"{rel}: no CJK text"
    return None, "no template declaration found"


def _font_available(name: str) -> bool:
    try:
        from matplotlib import font_manager
        font_manager.findfont(
            font_manager.FontProperties(family=name), fallback_to_default=False
        )
        return True
    except Exception:
        return False


def _choose_font(candidates: list[str]) -> str:
    for name in candidates:
        if _font_available(name):
            return name
    return "DejaVu Sans"


def resolve(root: Path, template: str | None = None, width_mm: float | None = None) -> dict:
    root = Path(root).resolve()
    tokens = _read_json(TOKENS_PATH) or {}
    profile = _profile_context(root)
    saved = {} if template else saved_context(root)
    reason = "explicit --template" if template else ""
    if not template:
        profile_template = str(profile.get("template") or "").strip()
        if profile_template:
            template, reason = profile_template, "paper/structure.json:template"
    if not template:
        template = str(saved.get("template") or "")
        if template:
            reason = "reports/FIGURE_CONTEXT.json"
    if not template:
        template, reason = _template_from_project(root)
    if not template:
        # Standalone skill/demo root: no project declaration to follow.
        template, reason = "zh/cumcm-latex", "default (no declaration found)"

    first = template.split("/", 1)[0].strip().lower()
    if first in {"zh", "en"}:
        language = first
    else:
        low = template.lower()
        language = "zh" if ("cumcm" in low or "zh" in low or _cjk_ratio(template) > 0) else "en"
    saved_language = str(saved.get("language") or "")
    profile_language = str(profile.get("language") or "")
    if profile_language in {"zh", "en"}:
        language = profile_language
        reason = reason or "paper/structure.json:language"
    elif saved_language in {"zh", "en"}:
        language = saved_language

    typo = (tokens.get("typography") or {}).get(language, {})
    canvas = (tokens.get("canvas") or {}).get(language, {})
    labels_path = SKILL_ROOT / "assets" / f"labels.{language}.json"
    fonts = [typo.get("font", "Microsoft YaHei" if language == "zh" else "Arial")]
    fonts += list(typo.get("fallback") or [])
    saved_font = str(saved.get("font") or "")
    # A font chosen for the previous template language must not leak into the
    # new one: Chinese YaHei is available everywhere, so an unconditional
    # insert would win over the English token font (Arial) on every rerun.
    # The token list is the language contract; a saved font outside it is a
    # stale value from the other language, not a user override.
    if saved_font and saved_language == language and saved_font in fonts:
        fonts.insert(0, saved_font)
    font = _choose_font(fonts)

    resolved_width = float(
        width_mm or profile.get("figure_width_mm") or saved.get("width_mm")
        or canvas.get("width_mm", 160 if language == "zh" else 183))
    half_width = profile.get("figure_half_width_mm")
    if half_width is None:
        half_width = saved.get("half_width_mm") or canvas.get("half_width_mm", resolved_width / 2)
    height_mm = float(saved.get("height_mm") or canvas.get("height_mm", 100 if language == "zh" else 110))
    labels = _read_json(labels_path) or {}
    return {
        "schema_version": 1,
        "root": str(root),
        "template": str(template),
        "template_reason": str(reason or saved.get("template_reason") or ""),
        "language": language,
        "language_label": "中文" if language == "zh" else "English",
        "width_mm": resolved_width,
        "half_width_mm": float(half_width),
        "height_mm": height_mm,
        "dpi": int(canvas.get("dpi", 300)),
        "font": font,
        "font_candidates": fonts,
        "labels_path": str(labels_path),
        "labels": labels,
        "tokens_path": str(TOKENS_PATH),
        "tokens": tokens,
        "rule": "图内解释性文字用中文；方法名/模型名/软件名可保留英文；图注在 LaTeX 中写。"
        if language == "zh"
        else "Use English explanatory text; keep method and unit symbols unchanged.",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--template", default=None)
    ap.add_argument("--width", type=float, default=None, help="override final width in mm")
    ap.add_argument("--json", action="store_true", help="print the full context (default: summary)")
    ap.add_argument("--write", action="store_true", help="write reports/FIGURE_CONTEXT.json")
    args = ap.parse_args()

    ctx = resolve(args.root, args.template, args.width)
    if args.write:
        out = Path(args.root).resolve() / "reports" / "FIGURE_CONTEXT.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(ctx, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"wrote {out}")
    if args.json:
        print(json.dumps(ctx, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({
            "template": ctx["template"],
            "template_reason": ctx["template_reason"],
            "language": ctx["language"],
            "width_mm": ctx["width_mm"],
            "font": ctx["font"],
            "labels_path": ctx["labels_path"],
            "rule": ctx["rule"],
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
