#!/usr/bin/env python3
"""Check LaTeX bibliography entries against Crossref.

The checker is read-only: it parses ``\\bibitem`` entries, looks up each DOI
(or a bibliographic query when no DOI is present), and writes a Markdown
report.  It never edits the paper and never fills a DOI from model memory.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from lib.utils.tex import strip_tex_comments

CROSSREF = "https://api.crossref.org/works"
USER_AGENT = "NewMathAgent/1.0 (citation-check)"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s,;]+", re.IGNORECASE)
BIB_RE = re.compile(
    r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}(.*?)(?=\\bibitem|\\end\{thebibliography\})",
    re.DOTALL,
)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
VOLUME_RE = re.compile(r",\s*(\d+)\s*(?:\((\d+)\))?\s*:\s*([0-9]+(?:\s*[-–—]+\s*[0-9]+)?)")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"\\[A-Za-z]+", " ", text)
    text = re.sub(r"[^a-z0-9\u3400-\u9fff]+", " ", text.lower())
    return " ".join(text.split())


def extract_doi(raw: str) -> str:
    match = DOI_RE.search(raw)
    if not match:
        return ""
    doi = re.sub(r"\\([_&#%])", r"\1", match.group(0)).rstrip(".,;]}")
    while doi.endswith(")") and doi.count(")") > doi.count("("):
        doi = doi[:-1]
    return doi


def entry_years(raw: str) -> list[int]:
    return [int(value) for value in YEAR_RE.findall(raw)]


def first_author(raw: str) -> str:
    text = raw.strip()
    text = re.sub(r"^\\textit\{([^}]*)\}", r"\1", text)
    # Keep initials and multiword family names. Never search later authors or the title.
    return re.split(r"[,，;；。]|\s+(?:and|et al\b|&)\s*|(?<!\b[A-Za-z])\.\s+", text, maxsplit=1)[0].strip()


def crossref_year(message: dict) -> int | None:
    for key in ("issued", "published-print", "published-online", "published"):
        parts = (message.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            return int(parts[0][0])
    return None


def title_match(crossref_title: str, raw: str) -> bool:
    if re.search(r"[\u3400-\u9fff]", crossref_title):
        return normalize(crossref_title).replace(" ", "") in normalize(raw).replace(" ", "")
    title_tokens = set(normalize(crossref_title).split())
    if not title_tokens:
        return False
    raw_tokens = set(normalize(raw).split())
    overlap = len(title_tokens & raw_tokens) / len(title_tokens)
    return overlap >= 0.8


def author_match(raw: str, family: str) -> bool:
    left = normalize(first_author(raw))
    right = normalize(re.split(r"[,，;；]", family)[0])
    if not left or not right:
        return False
    return left == right or left.startswith(right + " ") or left.endswith(" " + right)


def _different_scripts(raw: str, family: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff]", first_author(raw))) != bool(re.search(r"[\u3400-\u9fff]", family))


def volume_page(raw: str) -> tuple[str, str]:
    match = VOLUME_RE.search(raw)
    if not match:
        return "", ""
    return match.group(1), match.group(3).replace("–", "-").replace("—", "-")


def is_retraction(message: dict) -> bool:
    for update in message.get("update-to") or []:
        if str(update.get("type", "")).lower() == "retraction":
            return True
    return False


def fetch_json(url: str, timeout: float) -> dict:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def check_doi(doi: str, raw: str, timeout: float) -> tuple[str, str, str]:
    url = f"{CROSSREF}/{urllib.parse.quote(doi, safe='')}"
    try:
        payload = fetch_json(url, timeout)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return "NOT_FOUND", doi, "Crossref DOI 404"
        return "UNVERIFIED", doi, f"Crossref HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return "UNVERIFIED", doi, f"Crossref 请求失败: {exc}"

    message = payload.get("message") or {}
    if is_retraction(message):
        return "RETRACTED", doi, "Crossref 记录含撤稿声明"
    title = (message.get("title") or [""])[0]
    authors = message.get("author") or []
    family = authors[0].get("family", "") if authors else ""
    year = crossref_year(message)
    years = entry_years(raw)
    notes = []
    if not title_match(title, raw):
        notes.append(f"标题不匹配: {title[:120]}")
    if family and not _different_scripts(raw, family) and not author_match(raw, family):
        notes.append(f"第一作者不匹配: {family}")
    if year and years and year not in years:
        notes.append(f"年份不匹配: 条目 {years}, Crossref {year}")
    volume, page = volume_page(raw)
    crossref_volume = str(message.get("volume") or "")
    crossref_page = str(message.get("page") or "")
    if volume and crossref_volume and volume != crossref_volume:
        notes.append(f"卷号不匹配: 条目 {volume}, Crossref {crossref_volume}")
    if page and crossref_page and page.split("-")[0] != crossref_page.split("-")[0]:
        notes.append(f"起始页不匹配: 条目 {page}, Crossref {crossref_page}")
    if notes:
        return "MISMATCH", doi, "; ".join(notes)
    if family and _different_scripts(raw, family):
        return "UNVERIFIED", doi, "第一作者姓名文字系统不同，需人工核验"
    return "VERIFIED", doi, f"Crossref: {title[:120]} ({year})"


def check_query(raw: str, timeout: float) -> tuple[str, str, str]:
    query = re.sub(r"\[[JMP]\]", " ", raw)
    query = re.sub(r"https?://\S+", " ", query)
    query = " ".join(query.split())[:300]
    if not query:
        return "UNVERIFIED", "", "条目无可检索文本"
    url = f"{CROSSREF}?rows=1&query.bibliographic={urllib.parse.quote(query)}"
    try:
        payload = fetch_json(url, timeout)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return "UNVERIFIED", "", f"Crossref 请求失败: {exc}"
    items = (payload.get("message") or {}).get("items") or []
    if not items:
        return "NOT_FOUND", "", "Crossref 检索无结果"
    message = items[0]
    if is_retraction(message):
        return "RETRACTED", str(message.get("DOI") or ""), "Crossref 记录含撤稿声明"
    title = (message.get("title") or [""])[0]
    authors = message.get("author") or []
    family = authors[0].get("family", "") if authors else ""
    year = crossref_year(message)
    years = entry_years(raw)
    if not title_match(title, raw):
        return "MISMATCH", str(message.get("DOI") or ""), f"标题不匹配: {title[:120]}"
    if family and _different_scripts(raw, family):
        return "UNVERIFIED", str(message.get("DOI") or ""), "第一作者姓名文字系统不同，需人工核验"
    if family and not author_match(raw, family):
        return "MISMATCH", str(message.get("DOI") or ""), f"第一作者不匹配: {family}"
    if year and years and year not in years:
        return "MISMATCH", str(message.get("DOI") or ""), f"年份不匹配: 条目 {years}, Crossref {year}"
    return "VERIFIED", str(message.get("DOI") or ""), f"Crossref: {title[:120]} ({year})"


def parse_bibitems(text: str) -> list[tuple[str, str]]:
    cleaned = strip_tex_comments(text)
    items = []
    for match in BIB_RE.finditer(cleaned):
        key = match.group(1).strip()
        raw = " ".join(match.group(2).split())
        if key and raw:
            items.append((key, raw))
    return items


def render(rows: list[tuple[str, str, str, str]], source: Path) -> str:
    counts: dict[str, int] = {}
    for _, status, _, _ in rows:
        counts[status] = counts.get(status, 0) + 1
    lines = [
        "# Citation Check Report",
        "",
        f"来源：`{source.as_posix()}`；检查器：`lib/validators/check_citations.py`。",
        "",
        "## Summary",
        "",
        "| 状态 | 条数 |",
        "|---|---|",
    ]
    for status in ("VERIFIED", "MISMATCH", "NOT_FOUND", "RETRACTED", "UNVERIFIED"):
        lines.append(f"| {status} | {counts.get(status, 0)} |")
    lines += [
        "",
        "## Entries",
        "",
        "| bibitem key | 状态 | DOI | 证据 |",
        "|---|---|---|---|",
    ]
    for key, status, doi, evidence in rows:
        evidence = evidence.replace("|", "\\|")
        lines.append(f"| `{key}` | {status} | {doi or '—'} | {evidence} |")
    lines += [
        "",
        "## 处理规则",
        "",
        "- `VERIFIED`：Crossref 存在，标题、第一作者、年份与 `\\bibitem` 原文匹配；",
        "- `MISMATCH`/`NOT_FOUND`/`RETRACTED`：⑨ 修正或删除，不能用模型记忆补 DOI/页码；",
        "- `UNVERIFIED`：外部源失败或条目无 DOI/网址，保留但标未核验，人工打开链接核验；",
        "- 无 DOI 的专利、网址、标准、软件条目逐条打开链接核验，不因无 DOI 判错。",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="项目根目录")
    parser.add_argument("--references", default="paper/references.tex", help="参考文献文件")
    parser.add_argument("--out", default="reports/CITATION_CHECK.md", help="报告输出路径")
    parser.add_argument("--timeout", type=float, default=20.0, help="单次请求超时秒数")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    references = root / args.references
    if not references.exists():
        print(f"找不到参考文献文件: {references}", file=sys.stderr)
        return 2
    text = references.read_text(encoding="utf-8-sig", errors="replace")
    items = parse_bibitems(text)
    if not items:
        print(f"没有解析到 \\bibitem: {references}", file=sys.stderr)
        return 2

    from lib.utils.ai_usage import is_ai_tool_bibitem

    rows = []
    for key, raw in items:
        if is_ai_tool_bibitem(f"\\bibitem{{{key}}} {raw}"):
            rows.append((key, "VERIFIED", "", "AI 工具条目（非学术文献，免 Crossref 检索）"))
            print(f"{key}: AI_TOOL", file=sys.stderr)
            continue
        doi = extract_doi(raw)
        if doi:
            status, found_doi, evidence = check_doi(doi, raw, args.timeout)
        elif re.search(r"\[(?:P|S|D|EB|DB|CP|N)(?:/[A-Z]+)?\]", raw) or "http" in raw.lower() or "accessed" in raw.lower():
            status, found_doi, evidence = "UNVERIFIED", "", "无 DOI（标准/学位论文/专利/网页等非 Crossref 文献）；人工核验"
        else:
            status, found_doi, evidence = check_query(raw, args.timeout)
        rows.append((key, status, found_doi or doi, evidence))
        print(f"{key}: {status}", file=sys.stderr)

    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(rows, references), encoding="utf-8")
    print(f"报告已写入: {out}", file=sys.stderr)
    issues = [f"{key} {state} {evidence}" for key, state, _, evidence in rows
              if state in {"MISMATCH", "NOT_FOUND", "RETRACTED"}]
    unverified = [key for key, state, _, _ in rows if state == "UNVERIFIED"]
    print(json.dumps({"status": "FAIL" if issues else "ADVISORY" if unverified else "PASS",
                      "issues": issues, "unverified": unverified}, ensure_ascii=False))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
