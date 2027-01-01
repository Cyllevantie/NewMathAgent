"""Capture the ⑭ boundary and describe targeted ⑮ review of source/figure changes."""
from __future__ import annotations

import difflib
import hashlib
import json
import re
from pathlib import Path

from lib.gate.checks.cjk_quotes import normalize_document as _normalize_cjk_quotes
from lib.utils.workspace_io import sha, write_json
from lib.visualization.evidence import load as load_figure_manifest

BASELINE_REL = "_tmp/format_before/LAYOUT_BASELINE.json"
REPORT_REL = "reports/FORMAT_CONTENT_DIFF.json"
_PROJECTS = ("paper",)
_SOURCE_EXT = {".tex", ".sty", ".cls", ".bib"}
_ASSET_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg", ".tif", ".tiff", ".bmp"}
_MACROS = {
    "includegraphics": (0,), "paperfigure": (0,), "appfigure": (0,),
    "paperfigurestack": (0, 3), "paperfigurepair": (0, 3), "paperfigurepairw": (1, 5),
}
_REFERENCE = re.compile(r"\\(" + "|".join(sorted(_MACROS, key=len, reverse=True)) + r")\*?(?![A-Za-z])")
_FLOAT = re.compile(r"\\begin\{(figure\*?|table\*?)\}(?:\s*\[[!htbpH]+\])?.*?\\end\{\1\}", re.S)
_COMMENT = re.compile(r"(?<!\\)%[^\n]*")
_UNSAFE = re.compile(r"\\(?:verb\*?\b|begin\{(?:Verbatim|verbatim\*?|lstlisting|minted)\})")
_DIMENSION = r"(?:[-+]?(?:\d+(?:\.\d*)?|\.\d+)\s*)?(?:pt|mm|cm|in|ex|em|bp|dd|cc|sp|fil{1,3}|\\[A-Za-z@]+)"
_TRIM_TOKEN = r"(?:0(?![\d.])|" + _DIMENSION + r")"
_GLUE_DIMENSION = _DIMENSION + r"(?:\s+(?:plus|minus)\s+" + _DIMENSION + r")*"
_SPACING = re.compile(r"\\(?:vspace|hspace|needspace|Needspace|enlargethispage)\*?\s*\{\s*" + _GLUE_DIMENSION + r"\s*\}")
_SPACING_LENGTH = re.compile(
    r"\\setlength\s*\{\\(?:parskip|parindent|abovecaptionskip|belowcaptionskip|"
    r"textfloatsep|intextsep|floatsep|tabcolsep|arraycolsep|columnsep|"
    r"@fptop|@fpsep|@fpbot|@dblfptop|@dblfpsep|@dblfpbot|"
    r"abovedisplayskip|belowdisplayskip|abovedisplayshortskip|belowdisplayshortskip)\}\s*\{\s*"
    + _GLUE_DIMENSION + r"\s*\}"
)
_ARRAY_STRETCH = re.compile(r"\\renewcommand\s*\{\\arraystretch\}\s*\{\s*\d+(?:\.\d+)?\s*\}")
_PAGE_LAYOUT = re.compile(
    r"\\(?:FloatBarrier|clearpage|newpage|makeatletter|makeatother|raggedbottom|flushbottom|"
    r"smallskip|medskip|bigskip|vfill|samepage|allowdisplaybreaks|par)(?![A-Za-z])"
    r"|\\(?:pagebreak|nopagebreak)(?:\s*\[[0-4]\])?(?![A-Za-z])"
)
_FLOAT_PLACEMENT = re.compile(r"(\\begin\{(?:figure\*?|table\*?)\})\s*\[[!htbpH]+\]")
_GRAPHIC_WIDTH = re.compile(r"(\\(?:includegraphics|paperfigure|paperfigurehere|appfigure)\*?)\s*\[([^\[\]\n]+)\]")
_TRIM_FOUR_RE = re.compile(
    r"\s*" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\s*"
)
_GRAPHIC_OPT_RE = re.compile(
    r"\s*(?:"
    r"(?:width|height|totalheight)\s*=\s*" + _DIMENSION
    + r"|scale\s*=\s*(?:\d+(?:\.\d*)?|\.\d+)"
    + r"|trim\s*=\s*\{?" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\s+" + _TRIM_TOKEN + r"\}?"
    + r"|clip(?:\s*=\s*(?:true|false))?"
    + r"|keepaspectratio(?:\s*=\s*(?:true|false))?"
    + r")\s*"
)
_FIGURE_BRACE_ARITY = {"paperfigure": 3, "paperfigurehere": 3, "appfigure": 3}
_INCLUDEGRAPHICS_PATH = re.compile(r"(\\includegraphics(?:\[[^\]]*\])?\{)([^}]+)(\})")
_TABULAR_ROW_DASH = re.compile(r"(?m)^([^%\n]*&[^%\n]*)\\-\s*$")
_TABULAR_BEGIN = re.compile(r"\\begin\{tabular\*?\}|\\begin\{longtable\}")
_TABULAR_END = re.compile(r"\\end\{tabular\*?\}|\\end\{longtable\}")
_TABULAR_RULE = re.compile(r"^\\(?:hline|midrule|bottomrule|cline\b|cmidrule\b)")
_TABULAR_SKIP_PREV = re.compile(r"\\(?:toprule|midrule|bottomrule|hline|begin\{tabular)")
_LONGTABLE_BLOCK = re.compile(r"\\begin\{longtable\}.*?\\end\{longtable\}", re.S)
_LONGTABLE_BREAK = re.compile(r"\\(?:endfirsthead|endhead|endfoot|endlastfoot)(?![A-Za-z])")
_TABLE_RULE_ANY = re.compile(r"\\(?:toprule|midrule|bottomrule|hline)(?:\s*\[[^\]]*\])?(?![A-Za-z])")


def _normalize_longtable_layout(text: str) -> str:
    """Ignore table rule commands and repeated longtable header rows moved during layout polish."""
    def repl(match: re.Match[str]) -> str:
        block = _TABLE_RULE_ANY.sub(" ", match.group(0))
        block = _LONGTABLE_BREAK.sub(" ", block)
        lines = [re.sub(r"\s+", " ", line).strip() for line in block.splitlines()]
        lines = [line for line in lines if line]
        deduped: list[str] = []
        for line in lines:
            # Moving the header into endfirsthead/endhead duplicates the same '&' row right
            # after \begin{longtable}; collapse only that leading repeated header.
            if deduped and line == deduped[-1] and "&" in line and len(deduped) <= 2:
                continue
            deduped.append(line)
        return "\n".join(deduped)

    return _LONGTABLE_BLOCK.sub(repl, text)


def _normalize_tabular_breaks(text: str) -> str:
    """Normalize deterministic precompile table-row break fixes so layout drift ignores them."""
    lines = _TABULAR_ROW_DASH.sub(r"\1\\\\", text).splitlines()
    in_tabular = False
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if _TABULAR_BEGIN.search(stripped):
            in_tabular = True
            continue
        if _TABULAR_END.search(stripped):
            in_tabular = False
            continue
        if not in_tabular or not _TABULAR_RULE.match(stripped):
            continue
        prev = idx - 1
        while prev >= 0 and (not lines[prev].strip() or lines[prev].lstrip().startswith("%")):
            prev -= 1
        if prev >= 0:
            prev_code = re.sub(r"(?<!\\)%.*$", "", lines[prev]).rstrip()
            if (
                "&" in prev_code
                and not prev_code.endswith("\\\\")
                and not re.search(r"\\\\\s*\[[^\]]*\]$", prev_code)
                and not _TABULAR_SKIP_PREV.search(prev_code)
            ):
                lines[prev] = prev_code + " \\\\"
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _sources(root):
    return {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8-sig")
            for project in _PROJECTS for path in sorted((root / project).rglob("*"))
            if path.suffix.lower() in _SOURCE_EXT and path.is_file()
            and path.resolve().is_relative_to(root)}


def _group(text, start, opening, closing):
    """Read one literal TeX group. The caller handles unresolved macro arguments."""
    if start == len(text) or text[start] != opening:
        return "", start
    depth = 1
    cursor = start + 1
    while cursor < len(text):
        ch = text[cursor]
        if ch == "\\":
            cursor += 2
            continue
        if ch == opening:
            depth += 1
        elif ch == closing:
            depth -= 1
            if depth == 0:
                return text[start + 1:cursor], cursor + 1
        cursor += 1
    return "", len(text)


def _skip_space(text, cursor):
    while cursor < len(text) and text[cursor].isspace():
        cursor += 1
    return cursor


def _literal_figures(text):
    text = _COMMENT.sub("", text)
    for match in _REFERENCE.finditer(text):
        slots = _MACROS[match[1]]
        cursor = _skip_space(text, match.end())
        _, cursor = _group(text, cursor, "[", "]")
        for slot in range(max(slots) + 1):
            cursor = _skip_space(text, cursor)
            value, end = _group(text, cursor, "{", "}")
            if end == cursor:
                break
            cursor = end
            if slot in slots and value.strip() and not any(ch in value for ch in "#\\{}"):
                yield value.strip(), match[1] != "includegraphics"


def _safe_image(root, path):
    resolved = path.resolve()
    if (resolved.is_relative_to(root) and path.is_file() and path.suffix.lower() in _ASSET_EXT
            and path.name.lower() not in {"main.pdf", "demo_shot.pdf"}):
        return path.relative_to(root).as_posix() if path.is_relative_to(root) else resolved.relative_to(root).as_posix()
    return None


def _recorder_figures(root, project):
    paths = set()
    for fls in sorted(project.glob("*.fls")):
        cwd = project
        for line in fls.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if line.startswith("PWD "):
                cwd = Path(line[4:].strip('"'))
            elif line.startswith("INPUT "):
                path = _safe_image(root, cwd / line[6:].strip('"'))
                if path:
                    paths.add(path)
    return paths


def _source_figures(root, project, sources):
    paths = set()
    for rel, text in sources.items():
        if not rel.startswith(project.name + "/"):
            continue
        for value, macro in _literal_figures(text):
            name = Path("figures") / (value if Path(value).suffix else value + ".pdf") if macro else Path(value)
            names = [name] if name.suffix else [name.with_suffix(ext) for ext in sorted(_ASSET_EXT)]
            for path in names:
                for base in (project, (root / rel).parent, project / "figures", root):
                    candidate = _safe_image(root, base / path)
                    if candidate:
                        paths.add(candidate)
    return paths


def _load_figure_registry_entries(root: Path) -> dict:
    """Load modern figures/registry.json entries, falling back to legacy figures/manifest.json."""
    entries: dict = {}
    legacy = load_figure_manifest(root).get("figures")
    if isinstance(legacy, dict):
        entries.update(legacy)
    reg_path = Path(root) / "figures" / "registry.json"
    if reg_path.is_file():
        try:
            raw = json.loads(reg_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            raw = None
        if isinstance(raw, dict):
            figs = raw.get("figures")
            if isinstance(figs, list):
                figs = {str(it.get("fig_id") or ""): it for it in figs if isinstance(it, dict) and it.get("fig_id")}
            if isinstance(figs, dict):
                for key, row in figs.items():
                    if not isinstance(row, dict):
                        continue
                    arts = list(row.get("artifacts") or [])
                    for field in ("pdf_path", "png_path", "src_path", "pdf", "png", "svg"):
                        val = row.get(field)
                        if isinstance(val, str) and val.strip():
                            rel = val.strip().replace("\\", "/")
                            if rel.startswith("work/"):
                                rel = rel[5:]
                            if rel not in arts:
                                arts.append(rel)
                    entries[str(key)] = {
                        **row,
                        "artifacts": arts,
                        "included": row.get("included", True),
                    }
    return entries


def _manifest_bindings(root, used):
    bindings = {}
    used_names = {Path(path).name.casefold() for path in used}
    used_stems = {Path(path).stem.casefold() for path in used}
    entries = _load_figure_registry_entries(Path(root))
    for key, row in entries.items():
        artifacts = [Path(rel).as_posix() for rel in row.get("artifacts", [])]
        if key.casefold() in used_stems or any(Path(rel).name.casefold() in used_names for rel in artifacts):
            bindings[key] = {"artifacts": sorted(artifacts), "claim": row.get("claim"),
                             "caption": row.get("caption"), "included": row.get("included", True)}
    return bindings


def _asset_hash(root, path):
    actual = (root / path).resolve()
    return sha(actual) if actual.is_relative_to(root) and actual.is_file() else None


def _graphics(root, sources):
    used = set()
    methods = {}
    for name in _PROJECTS:
        project = root / name
        if not project.is_dir():
            continue
        recorded = _recorder_figures(root, project)
        declared = _source_figures(root, project, sources)
        used.update(recorded | declared)
        methods[name] = "recorder+source" if recorded else "source+possible-copies"
        if not recorded:
            # 未产 recorder 时同时保全可能由自定义宏引用的工程图件。
            fallback = (_safe_image(root, p) for p in (project / "figures").rglob("*"))
            used.update(path for path in fallback if path)
    assets = used | {"figures/" + Path(path).name for path in used}
    bindings = _manifest_bindings(root, assets)
    assets.update(path for row in bindings.values() for path in row["artifacts"]
                  if Path(path).suffix.lower() in _ASSET_EXT)
    return {"assets": {path: _asset_hash(root, path) for path in sorted(assets)},
            "manifest": bindings, "coverage": methods}


def _capture(root):
    sources = _sources(root)
    if not sources:
        return None
    graphics = _graphics(root, sources)
    return {"sources": sources, **graphics, "version": _digest({"sources": sources, **graphics})}


def begin(root, *, source_digest, author_receipts):
    """Preserve the original content while retrying ⑭ on the same authoring receipts."""
    root = Path(root).resolve()
    path = root / BASELINE_REL
    scope = _digest({"source": source_digest, "author_receipts": author_receipts})
    if path.is_file():
        before = _read_json(path)
        if before.get("schema_version") == 1 and before.get("scope") == scope:
            return before
    before = _capture(root)
    if before is not None:
        before = {"schema_version": 1, "scope": scope, **before}
        write_json(path, before)
    return before


def _is_safe_graphic_opt_list(raw: str) -> bool:
    parts = [part for part in raw.split(",") if part.strip()]
    return bool(parts) and all(_GRAPHIC_OPT_RE.fullmatch(part) for part in parts)


def _strip_trailing_figure_trim(text: str) -> str:
    """Strip pure-layout trailing `[l b r t]` trim brackets on \\paperfigure / \\appfigure."""
    out: list[str] = []
    pos = 0
    for match in re.finditer(r"\\(paperfigurehere|paperfigure|appfigure)\*?(?![A-Za-z])", text):
        if match.start() < pos:
            continue
        arity = _FIGURE_BRACE_ARITY[match.group(1)]
        cursor = _skip_space(text, match.end())
        if cursor < len(text) and text[cursor] == "[":
            _, cursor = _group(text, cursor, "[", "]")
        ok = True
        for _ in range(arity):
            cursor = _skip_space(text, cursor)
            _, end = _group(text, cursor, "{", "}")
            if end == cursor:
                ok = False
                break
            cursor = end
        if not ok:
            continue
        after_braces = cursor
        opt_start = _skip_space(text, after_braces)
        if opt_start < len(text) and text[opt_start] == "[":
            opt_val, opt_end = _group(text, opt_start, "[", "]")
            if opt_end > opt_start and (
                not opt_val.strip()
                or _TRIM_FOUR_RE.fullmatch(opt_val)
                or _is_safe_graphic_opt_list(opt_val)
            ):
                out.append(text[pos:after_braces])
                pos = opt_end
    out.append(text[pos:])
    return "".join(out)


def _tex_normal_form(text):
    text, _ = _normalize_cjk_quotes(text)
    if _UNSAFE.search(text):
        return text
    text = _INCLUDEGRAPHICS_PATH.sub(lambda m: m.group(1) + m.group(2).replace("\\", "/") + m.group(3), text)
    text = _normalize_tabular_breaks(text)
    text = _COMMENT.sub("", text)
    text = _TABLE_RULE_ANY.sub(" ", text)
    text = _normalize_longtable_layout(text)
    text = _SPACING.sub(" ", text)
    text = _SPACING_LENGTH.sub(" ", text)
    text = _ARRAY_STRETCH.sub(" ", text)
    text = _PAGE_LAYOUT.sub(" ", text)
    text = _FLOAT_PLACEMENT.sub(r"\1", text)
    text = _strip_trailing_figure_trim(text)

    def safe_width(match):
        if match[1].startswith(r"\includegraphics"):
            return match[1] if _is_safe_graphic_opt_list(match[2]) else match[0]
        if re.fullmatch(r"\s*" + _DIMENSION + r"\s*", match[2]) or _is_safe_graphic_opt_list(match[2]):
            return match[1]
        return match[0]

    text = _GRAPHIC_WIDTH.sub(safe_width, text)
    floats = tuple(" ".join(match.group().split()) for match in _FLOAT.finditer(text))
    return " ".join(_FLOAT.sub(" ", text).split()), floats


def _source_changes(before, after):
    for rel in sorted(set(before) | set(after)):
        old, new = before.get(rel), after.get(rel)
        if old == new:
            continue
        if (old is not None and new is not None and Path(rel).suffix == ".tex"
                and _tex_normal_form(old) == _tex_normal_form(new)):
            yield {"kind": "layout", "file": rel}
            continue
        diff = list(difflib.unified_diff((old or "").splitlines(), (new or "").splitlines(), n=1))
        delta = [line for line in diff[2:] if line[:1] in "+-"]
        kind = "figure_reference" if any(_REFERENCE.search(line) for line in delta) else "content_or_unclassified"
        if kind == "content_or_unclassified" and any(re.search(r"\$|\\\[|\\begin\{(?:align|equation)", line) for line in delta):
            kind = "formula"
        elif kind == "content_or_unclassified" and any(re.search(r"[0-9]+(?:\.[0-9]+)?", line) for line in delta):
            kind = "numeric_literal"
        yield {"kind": kind, "file": rel, "excerpt": [line[:500] for line in diff[2:30]]}


def _describe(root, before):
    after = _capture(root)
    if after is None:
        raise ValueError("没有可与⑭改前基线比对的正文或附录源")
    changes = list(_source_changes(before["sources"], after["sources"]))
    for key, kind in (("assets", "figure_asset"), ("manifest", "figure_manifest")):
        old, new = before[key], after[key]
        for name in sorted(set(old) | set(new)):
            if name not in old or name not in new or old[name] != new[name]:
                change = {"kind": kind, "file": name, "before": old.get(name), "after": new.get(name)}
                if key == "manifest":
                    change.update(file="figures/manifest.json", figure_id=name)
                changes.append(change)
    result = {"schema_version": 1, "status": "REVIEW" if any(row["kind"] != "layout" for row in changes) else "CLEAR",
              "baseline_version": before["version"], "current_version": after["version"],
              "coverage": after["coverage"], "asset_paths": sorted(after["assets"]), "changes": changes,
              "source_version": _digest(after["sources"]),
              "asset_version": _asset_version(after["assets"], after["manifest"])}
    return result


def finish(root, before):
    root = Path(root).resolve()
    result = _describe(root, before)
    write_json(root / REPORT_REL, result)
    return result


def _asset_version(assets, manifest):
    return _digest({"assets": assets, "manifest": manifest})


def current_asset_version(root):
    """Bind ⑮ to the actual compiled assets listed by ⑭, including local PDF copies."""
    root = Path(root).resolve()
    doc = _read_json(root / REPORT_REL)
    paths = doc.get("asset_paths", [])
    if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
        raise ValueError("版式差异的图件路径无效")
    return _asset_version({path: _asset_hash(root, path) for path in paths}, _manifest_bindings(root, paths))


def verify_note(root):
    """Read the accepted delta or report post-layout asset drift using the same baseline."""
    root = Path(root).resolve()
    doc = _read_json(root / REPORT_REL)
    source_changed = doc.get("source_version") and _digest(_sources(root)) != doc["source_version"]
    assets_changed = doc.get("asset_version") and current_asset_version(root) != doc["asset_version"]
    if source_changed or assets_changed:
        updated = _describe(root, _read_json(root / BASELINE_REL))
        changes = [(row["kind"], row["file"], row.get("figure_id"))
                   for row in updated["changes"] if row["kind"] != "layout"]
        return (f"正文源或图件版本在⑭后改变，按 `{BASELINE_REL}` 定点核对最新事实。"
                f"定位 {len(changes)} 项，前 20 项：{json.dumps(changes[:20], ensure_ascii=False)}。")
    return (f"读取 `{REPORT_REL}`，按 Step 1 的版式差异协议处理状态 {doc.get('status', 'UNVERIFIED')}。"
            "纯版式不触发内容复评；定点核对列出的正文、附录或图件改动。")
