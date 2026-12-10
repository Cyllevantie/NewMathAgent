#!/usr/bin/env bash
set -u

usage() {
  cat <<'EOF'
Usage:
  writing_check.sh [paper-dir]
  writing_check.sh --paper-dir DIR [options]

Options:
  --root-dir DIR          Project root. Defaults to the parent of paper-dir.
  --main FILE            Paper entry file (LaTeX). Defaults to <paper-dir>/main.tex.
  --sections-dir DIR     Section directory. Defaults to <paper-dir>/sections when it exists.
  --references FILE      Reference file. Defaults to <paper-dir>/references.tex when it exists.
  --figures-dir DIR      Figure directory. Defaults to <root-dir>/figures when it exists.
  --results-file FILE    Result summary file. Defaults to <root-dir>/reports/RESULTS_REPORT.md when it exists.
  --problem-analysis FILE
                          Problem analysis file, used only for soft consistency checks.
  --all-results FILE     Aggregated JSON result file. Defaults to <figures-dir>/all_results.json.
  --internal-term TEXT   Extra internal workflow term to reject in paper body. Repeatable.
  --no-internal-check    Skip internal workflow filename leak check.
  -h, --help             Show this help.

The script intentionally accepts paths from the caller. Defaults are convenience
fallbacks only; this manual helper script should be given the actual layout
and files you want checked.
EOF
}

PAPER_DIR="${PAPER_DIR:-}"
ROOT_DIR="${ROOT_DIR:-}"
MAIN_FILE="${MAIN_FILE:-}"
SECTIONS_DIR="${SECTIONS_DIR:-}"
REFERENCES_FILE="${REFERENCES_FILE:-}"
FIGURES_DIR="${FIGURES_DIR:-}"
RESULTS_FILE="${RESULTS_FILE:-}"
PROBLEM_ANALYSIS_FILE="${PROBLEM_ANALYSIS_FILE:-}"
ALL_RESULTS_FILE="${ALL_RESULTS_FILE:-}"
NO_INTERNAL_CHECK="${NO_INTERNAL_CHECK:-0}"
EXTRA_INTERNAL_TERMS=()
POSITIONAL=()

while [ "$#" -gt 0 ]; do
  case "$1" in
    --paper-dir)
      PAPER_DIR="${2:-}"
      shift 2
      ;;
    --root-dir)
      ROOT_DIR="${2:-}"
      shift 2
      ;;
    --main)
      MAIN_FILE="${2:-}"
      shift 2
      ;;
    --sections-dir)
      SECTIONS_DIR="${2:-}"
      shift 2
      ;;
    --references)
      REFERENCES_FILE="${2:-}"
      shift 2
      ;;
    --figures-dir)
      FIGURES_DIR="${2:-}"
      shift 2
      ;;
    --results-file)
      RESULTS_FILE="${2:-}"
      shift 2
      ;;
    --problem-analysis)
      PROBLEM_ANALYSIS_FILE="${2:-}"
      shift 2
      ;;
    --all-results)
      ALL_RESULTS_FILE="${2:-}"
      shift 2
      ;;
    --internal-term)
      EXTRA_INTERNAL_TERMS+=("${2:-}")
      shift 2
      ;;
    --no-internal-check)
      NO_INTERNAL_CHECK=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      while [ "$#" -gt 0 ]; do
        POSITIONAL+=("$1")
        shift
      done
      ;;
    -*)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      POSITIONAL+=("$1")
      shift
      ;;
  esac
done

if [ -z "$PAPER_DIR" ] && [ "${#POSITIONAL[@]}" -gt 0 ]; then
  PAPER_DIR="${POSITIONAL[0]}"
fi

if [ -z "$PAPER_DIR" ]; then
  if [ -f "main.tex" ]; then
    PAPER_DIR="."
  else
    CANDIDATE="$(find . -maxdepth 3 -type f -name main.tex -print 2>/dev/null | head -n 1 || true)"
    if [ -n "$CANDIDATE" ]; then
      PAPER_DIR="$(dirname "$CANDIDATE")"
    else
      PAPER_DIR="paper"
    fi
  fi
fi

if [ -z "$ROOT_DIR" ]; then
  if [ "$PAPER_DIR" = "." ]; then
    ROOT_DIR="."
  else
    ROOT_DIR="$(cd "$PAPER_DIR/.." 2>/dev/null && pwd || dirname "$PAPER_DIR")"
  fi
fi

if [ -z "$MAIN_FILE" ]; then
  if [ -f "$PAPER_DIR/main.tex" ]; then
    MAIN_FILE="$PAPER_DIR/main.tex"
  fi
fi

if [ -z "$SECTIONS_DIR" ] && [ -d "$PAPER_DIR/sections" ]; then
  SECTIONS_DIR="$PAPER_DIR/sections"
fi

if [ -z "$REFERENCES_FILE" ]; then
  if [ -f "$PAPER_DIR/references.tex" ]; then
    REFERENCES_FILE="$PAPER_DIR/references.tex"
  fi
fi

if [ -z "$FIGURES_DIR" ] && [ -d "$ROOT_DIR/figures" ]; then
  FIGURES_DIR="$ROOT_DIR/figures"
fi

if [ -z "$RESULTS_FILE" ]; then
  if [ -f "$ROOT_DIR/reports/RESULTS_REPORT.md" ]; then
    RESULTS_FILE="$ROOT_DIR/reports/RESULTS_REPORT.md"
  elif [ -f "$ROOT_DIR/RESULTS_REPORT.md" ]; then
    RESULTS_FILE="$ROOT_DIR/RESULTS_REPORT.md"
  elif [ -f "$ROOT_DIR/RESULTS_REPORT" ]; then
    RESULTS_FILE="$ROOT_DIR/RESULTS_REPORT"
  fi
fi

if [ -z "$PROBLEM_ANALYSIS_FILE" ]; then
  if [ -f "$ROOT_DIR/reports/ANALYSIS_MODELING_REPORT.md" ]; then
    PROBLEM_ANALYSIS_FILE="$ROOT_DIR/reports/ANALYSIS_MODELING_REPORT.md"
  elif [ -f "$ROOT_DIR/PROBLEM_ANALYSIS.md" ]; then
    PROBLEM_ANALYSIS_FILE="$ROOT_DIR/PROBLEM_ANALYSIS.md"
  fi
fi

if [ -z "$ALL_RESULTS_FILE" ] && [ -n "$FIGURES_DIR" ] && [ -f "$FIGURES_DIR/all_results.json" ]; then
  ALL_RESULTS_FILE="$FIGURES_DIR/all_results.json"
fi

export PAPER_DIR ROOT_DIR MAIN_FILE SECTIONS_DIR REFERENCES_FILE FIGURES_DIR
export RESULTS_FILE PROBLEM_ANALYSIS_FILE ALL_RESULTS_FILE NO_INTERNAL_CHECK
if [ "${#EXTRA_INTERNAL_TERMS[@]}" -gt 0 ]; then
  EXTRA_INTERNAL_TERMS_STR="$(printf '%s\n' "${EXTRA_INTERNAL_TERMS[@]}")"
else
  EXTRA_INTERNAL_TERMS_STR=""
fi
export EXTRA_INTERNAL_TERMS_STR

# 解释器回退：Windows 上常无 python3（Microsoft Store 别名），依次尝试
PY_BIN="${PYTHON:-}"
if [ -z "$PY_BIN" ]; then
  for candidate in python3 python py; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys" >/dev/null 2>&1; then
      PY_BIN="$candidate"; break
    fi
  done
fi
if [ -z "$PY_BIN" ]; then
  echo "FAIL: no usable python interpreter found (set PYTHON=...)" >&2
  exit 2
fi
"$PY_BIN" - <<'PY'
import json
import os
import re
import sys
from pathlib import Path

exit_code = 0

def fail(msg):
    global exit_code
    print(f"FAIL: {msg}")
    exit_code = 1

def warn(msg):
    print(f"WARN: {msg}")

def info(msg):
    print(f"INFO: {msg}")

def opt_path(name):
    value = os.environ.get(name, "").strip()
    return Path(value) if value else None

paper = Path(os.environ["PAPER_DIR"])
root = Path(os.environ["ROOT_DIR"])
main = Path(os.environ["MAIN_FILE"])
sections_dir = opt_path("SECTIONS_DIR")
refs = opt_path("REFERENCES_FILE")
figures_dir = opt_path("FIGURES_DIR")
results_file = opt_path("RESULTS_FILE")
problem_analysis = opt_path("PROBLEM_ANALYSIS_FILE")
all_results = opt_path("ALL_RESULTS_FILE")
no_internal_check = os.environ.get("NO_INTERNAL_CHECK") == "1"
extra_internal_terms = [
    item for item in os.environ.get("EXTRA_INTERNAL_TERMS_STR", "").splitlines()
    if item.strip()
]

def read(path):
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="ignore")

def rel(path):
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)

def unique_paths(paths):
    seen = set()
    out = []
    for path in paths:
        key = str(path.resolve()) if path.exists() else str(path)
        if key not in seen:
            out.append(path)
            seen.add(key)
    return out

def section_sort_key(path):
    match = re.match(r"^(\d+)[_-](.*)$", path.name)
    if match:
        return (0, int(match.group(1)), match.group(2))
    return (1, path.name)

info(f"paper dir: {paper}")
info(f"root dir: {root}")
info(f"main file: {main}")
if sections_dir:
    info(f"sections dir: {sections_dir}")
if figures_dir:
    info(f"figures dir: {figures_dir}")
if results_file:
    info(f"results file: {results_file}")

if not paper.exists():
    fail(f"paper directory not found: {paper}")

if not main.exists():
    fail(f"missing main paper file: {main}")
    sys.exit(exit_code)

main_text = read(main)

# Section file extension
section_ext = "*.tex"
if sections_dir and sections_dir.exists():
    section_files = sorted(sections_dir.glob(section_ext), key=section_sort_key)
elif paper.exists():
    excluded = {main.resolve()}
    if refs:
        excluded.add(refs.resolve())
    section_files = [
        path for path in sorted(paper.rglob(section_ext), key=section_sort_key)
        if path.resolve() not in excluded
    ]
    if section_files:
        warn(f"sections dir not supplied/found; using other {section_ext} files under paper dir as body sections")
else:
    section_files = []

info(f"section file count: {len(section_files)}")
if not section_files:
    warn(f"no separate section {section_ext} files detected; treating paper as a single-file LaTeX document")

# Include/input detection: \input{...} or \include{...}
include_re = re.compile(r'\\(?:input|include)\s*\{([^}]+)\}')


def collect_includes(path, stack=None):
    """Recursively expand \input: main.tex -> paper-structure.tex -> blocks/sections.

    All paths are resolved relative to the main document dir (TeX's cwd), not the
    including file's dir — `_base/preamble.tex` itself says `\input{_base/math-style.tex}`.
    """
    stack = stack or []
    if path in stack:
        return []
    out = []
    for inc in include_re.findall(read(path)):
        inc = inc.strip()
        if not inc or "#" in inc:
            continue
        norm = inc if inc.endswith(".tex") else inc + ".tex"
        # Optional \IfFileExists 桩：文件不存在是正常设计，不算缺 include。
        if norm in ("labels_appendix.tex", "labels-appendix.tex"):
            continue
        out.append(norm)
        child = (main.parent / norm).resolve()
        # 只递归正文结构（paper-structure.tex / blocks / sections），不钻进 _base：
        # macros.tex 里的 \input{sections/#2} 是宏定义，不是真实 include。
        if child.is_file() and child.suffix == ".tex" and "_base" not in child.parts:
            out.extend(collect_includes(child, stack + [path]))
    return out


includes = collect_includes(main)
include_paths = [(main.parent / inc).resolve() for inc in includes]
include_names = [Path(inc).name for inc in includes]

info(f"main include count: {len(includes)}")
seen = set()
for name in include_names:
    if name in seen:
        fail(f"duplicate LaTeX include: {name}")
    seen.add(name)

for inc, path in zip(includes, include_paths):
    if not path.exists():
        fail(f"included LaTeX file does not exist: {inc}")

actual_names = [path.name for path in section_files]
if includes:
    included_set = set(include_names)
    for name in actual_names:
        if name not in included_set and not name.startswith("A_"):
            warn(f"body section file not included by main: {name}")
else:
    warn(f"main has no include/input calls; skip include order checks")

def leading_number(name):
    match = re.match(r"^(\d+)[_-]", name)
    return int(match.group(1)) if match else None

numbers = [leading_number(name) for name in include_names if leading_number(name) is not None]
if numbers and numbers != sorted(numbers):
    fail(f"section include order is not ascending: {numbers}")
if numbers:
    expected = list(range(min(numbers), max(numbers) + 1))
    missing = [num for num in expected if num not in numbers]
    if missing:
        warn(f"numbered section sequence has gaps: {missing}")

if problem_analysis and problem_analysis.exists():
    pa = read(problem_analysis)
    problem_hits = re.findall(r"(?:子问题|问题)\s*[一二三四五六七八九十0-9]+", pa)
    expected_problem_count = len(set(problem_hits))
    paper_problem_sections = [name for name in include_names or actual_names if re.search(r"problem|问题|q\d", name, re.I)]
    if expected_problem_count and paper_problem_sections and len(paper_problem_sections) < min(expected_problem_count, 3):
        warn(
            "paper problem sections may be fewer than analysis subproblems: "
            f"paper={len(paper_problem_sections)}, analysis={expected_problem_count}"
        )
else:
    info("problem analysis file not supplied/found; skip subproblem count check")

placeholder_re = re.compile(r"PLACEHOLDER|TODO|TBD|XXX|待补充|待续写|这里补|示例数据|待完善")
default_internal_terms = [
    "RESULTS_REPORT",
    "ANALYSIS_MODELING_REPORT.md",
    "PROBLEM_ANALYSIS.md",
    "AGENTS.md",
    "figures/*.json",
    "_tmp/",
]
internal_terms = default_internal_terms + extra_internal_terms
if results_file:
    internal_terms.append(results_file.name)
if problem_analysis:
    internal_terms.append(problem_analysis.name)
if all_results:
    internal_terms.append(all_results.name)
internal_terms = sorted(set(term for term in internal_terms if term))
internal_re = re.compile("|".join(re.escape(term) for term in internal_terms)) if internal_terms else None

blocks_dir = paper / "blocks"
paper_files = unique_paths(
    [main] + section_files
    + ([refs] if refs and refs.exists() else [])
    + sorted(paper.glob(section_ext))
    + (sorted(blocks_dir.glob(section_ext)) if blocks_dir.is_dir() else []))
file_texts = []
combined = []
section_titles = []

for path in paper_files:
    if not path.exists():
        continue
    text = read(path)
    file_texts.append((path, text))
    combined.append(text)
    path_rel = rel(path)

    if placeholder_re.search(text):
        fail(f"placeholder text remains in {path_rel}")

    is_appendix = (path.name.startswith("A_") or path.name.startswith("A1")
                   or "appendix" in path.name.lower())
    if not no_internal_check and internal_re and internal_re.search(text):
        if is_appendix:
            warn(f"internal workflow term appears in appendix: {path_rel}")
        else:
            fail(f"internal workflow term leaked into paper text: {path_rel}")

    if path in section_files:
        body = text.strip()
        info(f"section length: {path.name} {len(body)} chars")
        if len(body) < 800 and not path.name.startswith("A_"):
            warn(f"section is short: {path.name} ({len(body)} chars)")

        # Auxiliary sections (appendix code, abstracts, appendices) may
        # legitimately omit a level-1 heading because the title is rendered
        # by main.tex directly.
        lower_name = path.name.lower()
        is_aux_section = (
            path.name.startswith("A_")
            or path.name.startswith("A1")
            or lower_name.startswith("abstract")
            or lower_name.startswith("appendices")
        )

        # LaTeX heading check: \section{...}
        section_headings = re.findall(r"\\section\{([^}]*)\}", text)
        subsection_headings = re.findall(r"\\subsection\{([^}]*)\}", text)
        if not section_headings and not subsection_headings and not is_aux_section:
            fail(f"section has no \\section{{}} heading: {path.name}")
        for title in section_headings:
            section_titles.append((path.name, title))
            if re.search(r"problem\d+|q\d", path.name, re.I) and not re.search(r"问题|Problem|Question", title, re.I):
                warn(f"problem section title may not match filename: {path.name} -> {title}")
        list_count = len(re.findall(r"\\begin\{(?:itemize|enumerate)\}", text))
        if list_count >= 3:
            warn(f"many lists in section, consider prose: {path.name} ({list_count})")
        figure_env_count = len(re.findall(r"\\begin\{figure\}", text))
        if figure_env_count >= 2 and len(text) < 2000:
            warn(f"many figures but little surrounding prose: {path.name}")

paper_text = "\n".join(combined)

if section_titles:
    info("section title order:")
    for idx, (name, title) in enumerate(section_titles, 1):
        info(f"  {idx}. {name} -> {title}")
    titles = [title for _, title in section_titles]
    if len(titles) != len(set(titles)):
        fail("duplicate level-1 section titles detected")

# Image reference check: \includegraphics{...}
image_re = re.compile(r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}')
for path, text in file_texts:
    for ref in image_re.findall(text):
        target = (path.parent / ref).resolve()
        if not target.exists():
            fail(f"referenced image does not exist from {rel(path)}: {ref}")

if figures_dir and figures_dir.exists():
    for fig in sorted(figures_dir.glob("*.pdf")):
        if fig.name not in paper_text:
            warn(f"figure PDF not referenced in paper: {fig.name}")
else:
    info("figures dir not supplied/found; skip unused figure check")

# Figure caption check: \begin{figure}...\end{figure} blocks must contain \caption{}
figure_blocks = re.findall(r"\\begin\{figure\}.*?\\end\{figure\}", paper_text, re.S)
for block in figure_blocks:
    cap_match = re.search(r"\\caption\{([^}]*)\}", block)
    if not cap_match:
        fail("LaTeX figure without \\caption{}")
        continue
    cap = re.sub(r"\s+", " ", cap_match.group(1)).strip()
    if len(cap) > 80:
        warn(f"long figure caption: {cap[:80]}...")
    if len(cap) < 4:
        warn("very short figure caption")

if refs and refs.exists():
    refs_text = read(refs)
    if len(refs_text.strip()) < 80:
        warn(f"{rel(refs)} looks very short")
    citation_re = r"\\cite\w*\{[^}]+\}"
    if re.search(citation_re, paper_text):
        info("citation markers detected")
    else:
        warn(f"{rel(refs)} exists but no citation markers detected in paper")
else:
    warn("references file not supplied/found; skip reference completeness check")

if results_file and results_file.exists():
    results_text = read(results_file)
    metric_names = re.findall(
        r"(?i)\b(?:rmse|mae|mape|r2|score|objective|accuracy|precision|recall|f1|"
        r"权重|目标值|误差|得分)\b",
        results_text,
    )
    if metric_names and not any(name.lower() in paper_text.lower() for name in metric_names[:20]):
        warn("metrics appear in result file but are hard to find in paper text")
else:
    info("results file not supplied/found; skip metric consistency scan")

# ---- 公式质量机器检查（B 类：符号表闭环 / 跨处数值疑似不一致）----
symbol_file = next((path for path, _ in file_texts
                    if "symbol" in path.name.lower() or "notation" in path.name.lower()), None)
if symbol_file:
    sym_text = read(symbol_file)
    STOP = {"e", "i", "j", "d", "f", "x", "y", "z", "t", "n", "k", "m", "c", "b", "p", "q",
            "a", "r", "s", "u", "v", "w", "h", "g", "l", "o"}
    def symbols_of(text):
        found = set()
        for m in re.finditer(r"\\bar\s*\{?([A-Za-z])\}?", text):
            found.add("\\bar " + m.group(1))
        for m in re.finditer(r"(?<![A-Za-z\\])([A-Za-z])\s*[_^]", text):
            found.add(m.group(1))
        return found
    declared = symbols_of(sym_text)
    used_elsewhere = set()
    for path, text in file_texts:
        if path == symbol_file or path.name.startswith("A_"):
            continue
        used_elsewhere |= symbols_of(text)
    missing = sorted(used_elsewhere - declared)
    unused = sorted(s for s in declared - used_elsewhere)
    if missing:
        warn(f"symbols used in formulas but absent from the symbol table ({len(missing)}): "
             + ", ".join(missing[:12]))
    if unused:
        warn(f"symbol table entries never used in the body ({len(unused)}): " + ", ".join(unused[:12]))
else:
    info("no symbol/notation file found; skip symbol-table closure check")

nums = {}
for m in re.finditer(r"(?<![\d.])(\d{1,3}(?:[,，{]\d{3})+|\d{5,})(?!\d)", paper_text):
    raw = m.group(1)
    value = re.sub(r"[,，{}]", "", raw)
    if value.startswith("0"):
        continue
    nums.setdefault(value, []).append(m.start())
if nums:
    suspicious = []
    keys = sorted(nums)
    for a, b in zip(keys, keys[1:]):
        if len(a) == len(b) and a[:-2] == b[:-2] and a != b:
            suspicious.append((a, b))
    if suspicious:
        pairs = ", ".join(f"{a} vs {b}" for a, b in suspicious[:5])
        warn(f"near-duplicate large numbers that may be inconsistent ({len(suspicious)} pairs): {pairs}")
    else:
        info(f"large-number scan: {len(nums)} distinct values, no near-duplicate pairs")

if all_results and all_results.exists():
    try:
        data = json.loads(read(all_results))
        nums = []

        def walk(value):
            if isinstance(value, dict):
                for item in value.values():
                    walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)
            elif isinstance(value, (int, float)):
                nums.append(value)

        walk(data)
        key_nums = []
        for num in nums[:100]:
            if abs(num) >= 1:
                key_nums.append(str(round(num, 4)).rstrip("0").rstrip("."))
        if key_nums and not any(num and num in paper_text for num in key_nums[:30]):
            warn("numeric values from all-results JSON are hard to find in paper")
    except Exception as exc:
        warn(f"cannot parse all-results JSON: {exc}")
else:
    info("all-results JSON not supplied/found; skip JSON numeric scan")

if exit_code == 0:
    print("PASS: writing text gate passed")
else:
    print("FAIL: writing text gate failed")

sys.exit(exit_code)
PY
