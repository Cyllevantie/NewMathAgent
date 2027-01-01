"""Shared LaTeX comment stripping, balanced-delimiter, and macro-argument parsing utilities."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterator, Sequence

_UNESCAPED_PERCENT_RE = re.compile(r"((?:^|[^\\])(?:\\\\)*)%.*")

DEFAULT_FIGURE_WIDTH = r"\textwidth"
GROUP_FIGURE_WIDTHS: dict[str, str] = {
    "paperfigurepair": r"0.49\textwidth",
    "paperfigurestack": r"0.85\textwidth",
}
_FIGURE_MACRO_SPECS: dict[str, tuple[bool, int, int]] = {
    # macro_name: (allow_optional_bracket, min_braced_args, max_braced_args)
    "paperfigure": (True, 3, 3),
    "paperfigurehere": (True, 3, 3),
    "appfigure": (True, 2, 3),
    "paperfigurepair": (False, 6, 6),
    "paperfigurestack": (False, 6, 6),
    "paperfigurepairw": (False, 8, 8),
}


@dataclass(frozen=True)
class MacroCall:
    """One parsed LaTeX macro invocation with source span and arguments."""

    macro: str
    args: tuple[str, ...]
    optional: str
    start: int
    end: int
    line: int


@dataclass(frozen=True)
class FigureMacroItem:
    """One flattened figure entry parsed from a paper or appendix figure macro call."""

    macro: str
    file: str
    caption: str
    label: str
    width: str
    start: int
    end: int
    line: int
    group: str | None = None


def strip_tex_comment(line: str) -> str:
    """Strip unescaped `%` comments from one LaTeX line while preserving `\\%` and `\\\\%` semantics.

    Examples:
        `95\\% ok % note` -> `95\\% ok `
        `line \\\\% note` -> `line \\\\`
        `% full comment`  -> ``
    """
    return _UNESCAPED_PERCENT_RE.sub(r"\1", line)


def strip_tex_comments(text: str) -> str:
    """Strip unescaped `%` comments line-by-line, preserving line breaks."""
    return "\n".join(strip_tex_comment(line) for line in text.splitlines())


def is_in_tex_comment(text: str, pos: int) -> bool:
    """Return True when character index `pos` lies inside an unescaped `%` comment on its line."""
    line_start = text.rfind("\n", 0, pos) + 1
    prefix = text[line_start:pos]
    return len(strip_tex_comment(prefix)) < len(prefix)


def skip_tex_ws_and_comments(text: str, pos: int) -> int:
    """Advance `pos` past whitespace, newlines, and `%...` LaTeX line comments."""
    n = len(text)
    while pos < n:
        if text[pos].isspace():
            pos += 1
            continue
        if text[pos] == "%":
            nl = text.find("\n", pos)
            pos = n if nl < 0 else nl + 1
            continue
        break
    return pos


def _scan_balanced(
    text: str,
    pos: int,
    open_ch: str,
    close_ch: str,
    *,
    skip_comments: bool = False,
) -> tuple[str, int, bool]:
    """Scan balanced `open_ch`/`close_ch` starting immediately after `open_ch` at `pos`."""
    depth, i, n = 1, pos, len(text)
    while i < n and depth > 0:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if skip_comments and ch == "%":
            nl = text.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[pos:i], i + 1, True
        i += 1
    return text[pos:], n, False


def extract_balanced_braces(text: str, pos: int) -> tuple[str, int]:
    """Extract brace-balanced text starting immediately after an opening `{` at `pos`.

    Returns `(content, end_pos)` where `end_pos` is the index immediately after the
    matching closing `}` (or `len(text)` if unclosed).
    """
    content, end_pos, _ = _scan_balanced(text, pos, "{", "}")
    return content, end_pos


def read_braced_arg(text: str, pos: int, *, skip_comments: bool = True) -> tuple[str, int]:
    """Read one required `{...}` argument starting at `pos` (skipping whitespace/comments)."""
    k = skip_tex_ws_and_comments(text, pos) if skip_comments else _skip_ws(text, pos)
    if k >= len(text) or text[k] != "{":
        raise ValueError(f"Expected '{{' at offset {k}, got {text[k:k + 20]!r}")
    content, end_pos, closed = _scan_balanced(text, k + 1, "{", "}", skip_comments=skip_comments)
    if not closed:
        raise ValueError(f"Unclosed '{{' starting at offset {k}")
    return content, end_pos


def read_optional_arg(text: str, pos: int, *, skip_comments: bool = True) -> tuple[str, int]:
    """Read an optional `[...]` argument starting at `pos`, or return `('', pos)` if absent."""
    k = skip_tex_ws_and_comments(text, pos) if skip_comments else _skip_ws(text, pos)
    if k >= len(text) or text[k] != "[":
        return "", pos
    content, end_pos, closed = _scan_balanced(text, k + 1, "[", "]", skip_comments=skip_comments)
    if not closed:
        raise ValueError(f"Unclosed '[' starting at offset {k}")
    return content, end_pos


def _skip_ws(text: str, pos: int) -> int:
    n = len(text)
    while pos < n and text[pos].isspace():
        pos += 1
    return pos


def _macro_pattern(macro_names: Sequence[str]) -> re.Pattern[str]:
    ordered = sorted({name.lstrip("\\") for name in macro_names if name}, key=len, reverse=True)
    if not ordered:
        raise ValueError("macro_names must contain at least one macro name")
    return re.compile(r"\\(" + "|".join(re.escape(name) for name in ordered) + r")(?![A-Za-z])")


def extract_macro_args(
    text: str,
    macro_names: str | Sequence[str],
    arg_count: int,
    *,
    allow_optional: bool = False,
    min_args: int | None = None,
    skip_comments: bool = True,
) -> list[MacroCall]:
    """Extract balanced-brace arguments for one or more LaTeX macros in document order.

    Skips whitespace, newlines, and `%...` comments between optional `[...]` and `{...}`
    arguments, and ignores macro invocations inside `%` line comments when `skip_comments=True`.
    """
    names = [macro_names] if isinstance(macro_names, str) else list(macro_names)
    pattern = _macro_pattern(names)
    required = arg_count if min_args is None else min_args
    calls: list[MacroCall] = []
    for match in pattern.finditer(text):
        if skip_comments and is_in_tex_comment(text, match.start()):
            continue
        pos = match.end()
        try:
            opt = ""
            if allow_optional:
                opt, pos = read_optional_arg(text, pos, skip_comments=skip_comments)
            args: list[str] = []
            for idx in range(arg_count):
                if idx >= required:
                    peek = skip_tex_ws_and_comments(text, pos) if skip_comments else _skip_ws(text, pos)
                    if peek >= len(text) or text[peek] != "{":
                        break
                arg, pos = read_braced_arg(text, pos, skip_comments=skip_comments)
                if skip_comments:
                    arg = strip_tex_comments(arg)
                args.append(arg)
        except ValueError:
            continue
        if len(args) < required:
            continue
        if skip_comments and opt:
            opt = strip_tex_comments(opt)
        calls.append(
            MacroCall(
                macro=match.group(1),
                args=tuple(args),
                optional=opt,
                start=match.start(),
                end=pos,
                line=text.count("\n", 0, match.start()) + 1,
            )
        )
    return calls


def iter_figure_macro_calls(
    text: str,
    *,
    include_appendix: bool = True,
    skip_comments: bool = True,
) -> Iterator[FigureMacroItem]:
    """Yield flattened `FigureMacroItem` entries for paper and optional appendix figure macros.

    Supports single-figure macros (`\\paperfigure`, `\\paperfigurehere`, `\\appfigure` with
    2 or 3 braced arguments) and multi-figure macros (`\\paperfigurepair`, `\\paperfigurestack`,
    `\\paperfigurepairw`), skipping whitespace, newlines, and `%...` comments between arguments.
    """
    names = [
        name for name in _FIGURE_MACRO_SPECS
        if include_appendix or name != "appfigure"
    ]
    pattern = _macro_pattern(names)
    for match in pattern.finditer(text):
        if skip_comments and is_in_tex_comment(text, match.start()):
            continue
        macro = match.group(1)
        allow_opt, min_args, max_args = _FIGURE_MACRO_SPECS[macro]
        pos = match.end()
        try:
            opt = ""
            if allow_opt:
                opt, pos = read_optional_arg(text, pos, skip_comments=skip_comments)
            args: list[str] = []
            for idx in range(max_args):
                if idx >= min_args:
                    peek = skip_tex_ws_and_comments(text, pos) if skip_comments else _skip_ws(text, pos)
                    if peek >= len(text) or text[peek] != "{":
                        break
                arg, pos = read_braced_arg(text, pos, skip_comments=skip_comments)
                if skip_comments:
                    arg = strip_tex_comments(arg)
                args.append(arg.strip())
        except ValueError:
            continue
        if len(args) < min_args:
            continue
        if skip_comments and opt:
            opt = strip_tex_comments(opt)
        line = text.count("\n", 0, match.start()) + 1
        start, end = match.start(), pos
        if macro in ("paperfigure", "paperfigurehere", "appfigure"):
            width = opt.strip() or DEFAULT_FIGURE_WIDTH
            yield FigureMacroItem(
                macro=macro,
                file=args[0],
                caption=args[1],
                label=args[2] if len(args) >= 3 else "",
                width=width,
                start=start,
                end=end,
                line=line,
                group=None,
            )
        elif macro in ("paperfigurepair", "paperfigurestack"):
            width = GROUP_FIGURE_WIDTHS[macro]
            yield FigureMacroItem(
                macro=macro,
                file=args[0],
                caption=args[1],
                label=args[2],
                width=width,
                start=start,
                end=end,
                line=line,
                group=macro,
            )
            yield FigureMacroItem(
                macro=macro,
                file=args[3],
                caption=args[4],
                label=args[5],
                width=width,
                start=start,
                end=end,
                line=line,
                group=macro,
            )
        elif macro == "paperfigurepairw":
            yield FigureMacroItem(
                macro=macro,
                file=args[1],
                caption=args[2],
                label=args[3],
                width=args[0] or DEFAULT_FIGURE_WIDTH,
                start=start,
                end=end,
                line=line,
                group=macro,
            )
            yield FigureMacroItem(
                macro=macro,
                file=args[5],
                caption=args[6],
                label=args[7],
                width=args[4] or DEFAULT_FIGURE_WIDTH,
                start=start,
                end=end,
                line=line,
                group=macro,
            )
