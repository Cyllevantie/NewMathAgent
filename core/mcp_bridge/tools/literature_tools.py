"""Multi-source academic search, DOI verification/citation registration, and bounded web reader."""

from __future__ import annotations

import html
import json
import math
import os
import re
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from core.contracts.schemas import LiteratureEntry
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from core.workspace.citation_versions import publish_verified_append
from lib.utils.atomic_write import atomic_write_json
from lib.utils.env_file import read_env_value

CROSSREF_WORKS_URL = "https://api.crossref.org/works"
SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
DBLP_SEARCH_URL = "https://dblp.org/search/publ/api"
AMINER_SEARCH_URL = "https://datacenter.aminer.cn/gateway/open_platform/api/paper/search"
OPENALEX_WORKS_URL = "https://api.openalex.org/works"
# Crossref queries observed at 3.8-6.1s in run_o; 10s timed out under load.
HTTP_TIMEOUT_S = 20.0
_MAX_RETRY_AFTER_S = 300

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_TAG_RE = re.compile(r"<(?:script|style)[^>]*>.*?</(?:script|style)>|<[^>]+>", re.IGNORECASE | re.DOTALL)

_LATEX_SPECIAL_MAP: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_ESCAPED_OR_SPECIAL_RE = re.compile(
    r"(\\[&%$#_{}])"
    r"|(\\text(?:asciitilde|asciicircum|backslash)\{\})"
    r"|([\\&%$#_{}~^])"
)
_LATEX_URL_OR_HREF_RE = re.compile(
    r"(\\url\{[^{}]*\})|(\\href\{[^{}]*\})\{([^{}]*)\}"
)


def _escape_latex_plain(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        if match.group(1) or match.group(2):
            return match.group(0)
        return _LATEX_SPECIAL_MAP[match.group(3)]

    return _LATEX_ESCAPED_OR_SPECIAL_RE.sub(_repl, text)


def _escape_latex_text(text: str) -> str:
    """Escape LaTeX special characters in bibliography text without double-escaping or mangling \\url/\\href."""
    if not text:
        return ""
    parts: list[str] = []
    cursor = 0
    for match in _LATEX_URL_OR_HREF_RE.finditer(text):
        if match.start() > cursor:
            parts.append(_escape_latex_plain(text[cursor:match.start()]))
        if match.group(1) is not None:
            parts.append(match.group(1))
        else:
            parts.append(f"{match.group(2)}{{{_escape_latex_plain(match.group(3))}}}")
        cursor = match.end()
    if cursor < len(text):
        parts.append(_escape_latex_plain(text[cursor:]))
    return "".join(parts)


def _parse_retry_after_seconds(raw: str, default_s: int) -> int:
    """Parse an HTTP Retry-After numeric header and clamp it to [default_s, _MAX_RETRY_AFTER_S]."""
    text = (raw or "").strip()
    if not text:
        return default_s
    if text.isdigit():
        parsed = _MAX_RETRY_AFTER_S if len(text) > 6 else int(text)
        return min(_MAX_RETRY_AFTER_S, max(default_s, parsed))
    try:
        val = float(text)
    except ValueError:
        return default_s
    if not math.isfinite(val) or val < 0:
        return default_s
    return min(_MAX_RETRY_AFTER_S, max(default_s, int(math.ceil(val))))


def _detect_lang(text: str) -> str:
    return "zh" if _CJK_RE.search(text or "") else "en"


def _format_crossref_item(item: dict[str, Any]) -> dict[str, Any]:
    titles = item.get("title") or []
    title = str(titles[0] if isinstance(titles, list) and titles else titles or "").strip()
    authors: list[str] = []
    for a in item.get("author") or []:
        if isinstance(a, dict):
            full = " ".join(p for p in (a.get("given"), a.get("family")) if p).strip()
            if full:
                authors.append(full)
    year = None
    for key in ("published-print", "published-online", "issued", "created"):
        parts = ((item.get(key) or {}).get("date-parts") or [[]])[0]
        if parts and isinstance(parts[0], int):
            year = parts[0]
            break
    containers = item.get("container-title") or []
    venue = str(containers[0] if isinstance(containers, list) and containers else containers or "").strip()
    doi = str(item.get("DOI") or "").strip()
    retracted = _is_retracted_crossref(item)
    return {
        "title": title,
        "authors": authors[:8],
        "year": year,
        "venue": venue,
        "doi": doi,
        "url": str(item.get("URL") or (f"https://doi.org/{doi}" if doi else "")),
        "lang": _detect_lang(title),
        "source": "crossref",
        "retracted": retracted,
    }


def _is_retracted_crossref(item: dict[str, Any]) -> bool:
    for upd in item.get("update-to") or []:
        if isinstance(upd, dict) and "retract" in str(upd.get("type") or "").lower():
            return True
    rel = item.get("relation")
    if isinstance(rel, dict) and ("is-retracted-by" in rel or "has-retraction" in rel):
        return True
    titles = item.get("title") or []
    title = (" ".join(str(x) for x in titles) if isinstance(titles, list) else str(titles)).strip().lower()
    return title.startswith("retracted:") or title.startswith("retraction:")


def _build_bibtex_and_bibitem(entry: LiteratureEntry) -> tuple[str, str]:
    authors_str = " and ".join(entry.authors) if entry.authors else "Anonymous"
    authors_short = ", ".join(entry.authors[:3]) + (" et al." if len(entry.authors) > 3 else "")
    year_str = str(entry.year or "n.d.")
    bib = (
        f"@article{{{entry.cite_key},\n"
        f"  author = {{{authors_str}}},\n"
        f"  title = {{{entry.title}}},\n"
        f"  journal = {{{entry.venue}}},\n"
        f"  year = {{{year_str}}},\n"
        f"  doi = {{{entry.doi}}}\n"
        "}"
    )
    authors_tex = _escape_latex_text(authors_short)
    title_tex = _escape_latex_text(entry.title)
    venue_tex = _escape_latex_text(entry.venue)
    year_tex = _escape_latex_text(year_str)
    doi_tex = _escape_latex_text(entry.doi)
    doi_part = f" DOI: {doi_tex}." if doi_tex else ""
    venue_part = f" \\textit{{{venue_tex}}}," if venue_tex else ""
    bibitem = f"\\bibitem{{{entry.cite_key}}} {authors_tex}. {title_tex}.{venue_part} {year_tex}.{doi_part}"
    return bib, bibitem


def _resolve_aminer_key(ctx: MCPBridgeContext) -> str:
    env_key = os.environ.get("AMINER_API_KEY", "").strip()
    if env_key:
        return env_key
    return read_env_value("AMINER_API_KEY", ctx.app_paths.env_file, fallback_environ=False)


class _SourceError(Exception):
    def __init__(self, reason: str, retry_after: int = 0, *, blocked_by_cooldown: bool = False) -> None:
        self.reason = reason
        self.retry_after = retry_after
        self.blocked_by_cooldown = blocked_by_cooldown
        super().__init__(reason)


def _http_get_json(ctx: MCPBridgeContext, url: str, *, params: dict[str, Any] | None = None,
                   client: httpx.Client | None = None, extra_headers: dict[str, str] | None = None,
                   skip_statuses: tuple[int, ...] = ()) -> dict:
    """One request per attempt. Respect a failing source across queries, including DOI validation.

    ``skip_statuses`` lists non-200 codes that mean "this source declined to answer" rather than
    an outage (DBLP answers automated clients with HTTP 202 + a bot-check page).
    """
    headers = {"User-Agent": "NewMathAgent/2.0 (academic-citation-verification)", "Accept": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    source = (urlsplit(url).hostname, client, hash(headers.get("Authorization", "")))
    # Check cooldown after acquiring this source, so parallel synonyms cannot race a 429.
    with ctx.lock_for("academic:" + str(source[0])):
        remaining, reason = ctx.read_memo.paused(source)
        if remaining:
            raise _SourceError(reason, remaining, blocked_by_cooldown=True)

        def pause(reason: str, seconds: int) -> None:
            ctx.read_memo.cool_down(source, seconds, reason)
            raise _SourceError(reason, seconds)

        try:
            if client is not None:
                resp = client.get(url, params=params, headers=headers)
            else:
                with httpx.Client(timeout=HTTP_TIMEOUT_S, follow_redirects=True) as own:
                    resp = own.get(url, params=params, headers=headers)
            if resp.status_code != 200:
                code = resp.status_code
                if code in skip_statuses:
                    return {"__skipped_http__": code}
                if code in (401, 403, 429) or code >= 500:
                    seconds = 60 if code in (401, 403, 429) else 15
                    seconds = _parse_retry_after_seconds(resp.headers.get("retry-after", ""), seconds)
                    pause(f"HTTP {code}", seconds)
                raise _SourceError(f"HTTP {code}")
            data = resp.json()
            if not isinstance(data, dict):
                raise ValueError
            return data
        except httpx.HTTPError as exc:
            pause(type(exc).__name__, 15)
        except ValueError:
            pause("invalid_json", 15)


def _doi(value: Any) -> str:
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(value or "").strip().lower()).strip()


def _title(value: Any) -> str:
    return re.sub(r"[\W_]+", "", str(value or "").casefold())


def _identity(rec: dict) -> str:
    return _doi(rec.get("doi")) or _title(rec.get("title"))


def _ledger(ctx: MCPBridgeContext) -> dict:
    path = ctx.ws.literature_ledger_json
    if not path.is_file():
        return {"schema_version": 1, "entries": []}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(data, dict) or not isinstance(data.get("entries"), list)
            or not all(isinstance(row, dict) for row in data["entries"])):
        raise ValueError("invalid literature ledger")
    return data


def _unavailable(error: _SourceError) -> dict:
    payload = {"ok": False, "status": "unavailable", "error": error.reason, "retry_after_s": error.retry_after,
               "hint": "服务未返回可核验结果。保留已有记录，暂停本轮重试，不得将其视为查无文献。"}
    if error.blocked_by_cooldown:
        payload["blocked_by_cooldown"] = True
        payload["hint"] = "该文献源正处于冷却期，本轮未发出请求；冷却结束后再查，不要立即重试。"
    return payload


def _format_openalex_item(item: dict[str, Any]) -> dict[str, Any]:
    title = str(item.get("display_name") or item.get("title") or "").strip()
    authors: list[str] = []
    for a in item.get("authorships") or []:
        if isinstance(a, dict):
            author = a.get("author") if isinstance(a.get("author"), dict) else {}
            nm = str(author.get("display_name") or "").strip()
            if nm:
                authors.append(nm)
    venue = ""
    primary = item.get("primary_location")
    if isinstance(primary, dict) and isinstance(primary.get("source"), dict):
        venue = str(primary["source"].get("display_name") or "").strip()
    return {
        "title": title,
        "authors": authors[:8],
        "year": item.get("publication_year") if isinstance(item.get("publication_year"), int) else None,
        "venue": venue,
        "doi": _doi(item.get("doi")),
        "url": str(item.get("doi") or item.get("id") or ""),
        "lang": _detect_lang(title),
        "source": "openalex",
        "retracted": bool(item.get("is_retracted")),
    }


def _search_aminer(
    ctx: MCPBridgeContext,
    query: str,
    *,
    limit: int,
    year_from: int | None,
    api_key: str,
    http_client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    data = _http_get_json(
        ctx, AMINER_SEARCH_URL,
        params={"title": query, "page": 0, "size": limit},
        client=http_client,
        extra_headers={"Authorization": api_key},
    )
    raw_items = data.get("data")
    if isinstance(raw_items, dict):
        raw_items = raw_items.get("items") or raw_items.get("list") or []
    if not isinstance(raw_items, list):
        raise ValueError
    out: list[dict[str, Any]] = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title_zh") or item.get("title") or "").strip()
        if not title:
            continue
        yr_raw = item.get("year")
        yr = int(yr_raw) if str(yr_raw or "").isdigit() else None
        if isinstance(year_from, int) and yr is not None and yr < year_from:
            continue
        raw_auth = item.get("authors") or []
        authors: list[str] = []
        for a in raw_auth:
            if isinstance(a, dict):
                nm = str(a.get("name_zh") or a.get("name") or "").strip()
                if nm:
                    authors.append(nm)
            elif isinstance(a, str) and a.strip():
                authors.append(a.strip())
        venue_obj = item.get("venue")
        venue = (
            str(venue_obj.get("raw_zh") or venue_obj.get("raw") or "")
            if isinstance(venue_obj, dict)
            else str(venue_obj or "")
        ).strip()
        doi = str(item.get("doi") or "").strip()
        out.append(
            {
                "title": title,
                "authors": authors[:8],
                "year": yr,
                "venue": venue,
                "doi": doi,
                "url": str(item.get("url") or (f"https://doi.org/{doi}" if doi else "")),
                "lang": _detect_lang(title),
                "source": "aminer",
                "retracted": False,
            }
        )
    return out


def _candidates(ctx: MCPBridgeContext, source: str, query: str, limit: int, year: int | None,
                aminer_key: str, client: httpx.Client | None) -> list[dict]:
    if source == "aminer":
        return _search_aminer(ctx, query, limit=limit, year_from=year, api_key=aminer_key, http_client=client)
    if source == "crossref":
        params: dict[str, Any] = {"query": query, "rows": limit}
        if year is not None:
            params["filter"] = f"from-pub-date:{year}"
        data = _http_get_json(ctx, CROSSREF_WORKS_URL, params=params, client=client)
        items = data["message"]["items"]
        if not isinstance(items, list):
            raise ValueError
        return [_format_crossref_item(item) for item in items if isinstance(item, dict)]
    if source == "semantic_scholar":
        params = {"query": query, "limit": limit, "fields": "title,authors,year,venue,externalIds,url"}
        data = _http_get_json(ctx, SEMANTIC_SCHOLAR_URL, params=params, client=client)
        items = data["data"]
        if not isinstance(items, list):
            raise ValueError
        return [
            {"title": str(item.get("title") or "").strip(),
             "authors": [str(a["name"]) for a in item.get("authors") or [] if isinstance(a, dict) and a.get("name")][:8],
             "year": item.get("year"), "venue": str(item.get("venue") or ""),
             "doi": str((item.get("externalIds") or {}).get("DOI") or ""), "url": str(item.get("url") or ""),
             "lang": _detect_lang(str(item.get("title") or "")), "source": source, "retracted": False}
            for item in items if isinstance(item, dict)
        ]
    if source == "openalex":
        params: dict[str, Any] = {"search": query, "per-page": max(1, min(limit, 25))}
        if year is not None:
            params["filter"] = f"from_publication_date:{year}-01-01"
        data = _http_get_json(ctx, OPENALEX_WORKS_URL, params=params, client=client)
        if "__skipped_http__" in data:
            return []
        items = data.get("results")
        if not isinstance(items, list):
            raise ValueError
        return [_format_openalex_item(item) for item in items if isinstance(item, dict)]
    data = _http_get_json(ctx, DBLP_SEARCH_URL, params={"q": query, "format": "json", "h": limit},
                          client=client, skip_statuses=(202,))
    if "__skipped_http__" in data:
        return []
    hits = data["result"]["hits"].get("hit") or []
    out = []
    for hit in hits:
        info = hit.get("info") if isinstance(hit, dict) else None
        if not isinstance(info, dict):
            continue
        title = str(info.get("title") or "").strip().rstrip(".")
        authors = (info.get("authors") or {}).get("author") or []
        if isinstance(authors, dict):
            authors = [authors]
        yr = str(info.get("year") or "")
        out.append({
            "title": title, "authors": [str(a.get("text") if isinstance(a, dict) else a) for a in authors][:8],
            "year": int(yr) if yr.isdigit() else None, "venue": str(info.get("venue") or ""),
            "doi": str(info.get("doi") or ""), "url": str(info.get("ee") or info.get("url") or ""),
            "lang": _detect_lang(title), "source": source, "retracted": False,
        })
    return out


def _search(ctx: MCPBridgeContext, query: str, limit: int, year: int | None, key: str,
            client: httpx.Client | None) -> dict:
    papers: list[dict] = []
    seen, titles, blocked = set(), set(), set()
    tried: list[str] = []
    failures = {}
    sources = (["aminer"] if key else []) + ["crossref", "semantic_scholar", "openalex", "dblp"]
    for source in sources:
        tried.append(source)
        try:
            candidates = _candidates(ctx, source, query, limit, year, key, client)
        except _SourceError as exc:
            failures[source] = {"reason": exc.reason, "retry_after_s": exc.retry_after,
                                "blocked_by_cooldown": exc.blocked_by_cooldown}
            continue
        except (ValueError, TypeError, KeyError, IndexError, AttributeError):
            failures[source] = {"reason": "invalid_response"}
            continue
        for rec in candidates:
            identifier = _identity(rec)
            title = _title(rec["title"])
            if rec["retracted"]:
                blocked.add(identifier)
                continue
            if (not title or identifier in blocked or identifier in seen or title in titles
                    or (year and isinstance(rec.get("year"), int) and rec["year"] < year)):
                continue
            seen.add(identifier)
            titles.add(title)
            papers.append(rec)
            if len(papers) >= limit:
                break
        if len(papers) >= limit:
            break
    result = {"sources_tried": tried, "source_errors": failures, "count": len(papers), "papers": papers}
    if not papers and failures:
        blocked_only = all(bool(f.get("blocked_by_cooldown")) for f in failures.values())
        result.update(ok=False, status="unavailable", error="No usable matches while academic sources were unavailable.",
                      cooldown_only=blocked_only,
                      hint="检索未完整执行，保留待查关键词和已验真文献。请勿轮换近义词重试同一故障源。")
    else:
        result.update(ok=True, status="partial" if failures else "ok" if papers else "empty")
    return result


def handle_search_papers(ctx: MCPBridgeContext, args: dict[str, Any], *,
                         http_client: httpx.Client | None = None) -> dict[str, Any]:
    """Retrieve, deduplicate and report candidate progress, separately from verified citations."""
    query = " ".join(str(args.get("query") or "").split())
    if not query:
        return {"ok": False, "error": "query is required."}
    limit = max(1, min(int(args.get("limit") or 8), 20))
    year = args.get("year_from") if isinstance(args.get("year_from"), int) else None
    use_aminer = _detect_lang(query) == "zh" or str(args.get("source") or "").lower() == "aminer"
    key = _resolve_aminer_key(ctx) if use_aminer else ""
    result, cached = ctx.read_memo.get(
        ("papers", query.casefold(), year, limit, hash(key), http_client),
        lambda: _search(ctx, query, limit, year, key, http_client),
        lambda value: 10 if value["source_errors"] else 300 if value["papers"] else 60,
    )
    result.update(query=query, cached=cached)
    if not result["ok"]:
        return result
    try:
        known = {_identity(r) for r in _ledger(ctx)["entries"] if r.get("verified") is True and not r.get("retracted")}
    except (ValueError, OSError):
        known = set()
        result["ledger_warning"] = "台账不可读取，请修复原文件。"
    with ctx.lock_for("candidate_history"):
        seen = ctx.seen_papers | known
        fresh = [p for p in result["papers"] if _identity(p) not in seen]
        ctx.seen_papers.update(_identity(p) for p in fresh)
        result.update(new_candidates=len(fresh), seen_candidates=len(ctx.seen_papers), verified_count=len(known))
    if len(known) >= 8:
        result["hint"] = "已登记至少 8 篇。核对相关性与语言覆盖，仅补具体缺口，勿按关键词重复扫库。"
    elif not fresh:
        result["hint"] = "本次没有新增候选。优先验真已有候选，缺口仍在时再换检索方向。"
    elif result["seen_candidates"] >= 20:
        result["hint"] = "候选已足够初筛，先对照题目筛选并逐条 mcp_register_citation 验真。"
    return result


def _verify(ctx: MCPBridgeContext, doi: str, query: str, client: httpx.Client | None) -> dict:
    candidates: list[dict[str, Any]] = []
    try:
        if doi:
            data = _http_get_json(ctx, f"{CROSSREF_WORKS_URL}/{quote(doi, safe='')}", client=client)
            item = data["message"]
        else:
            data = _http_get_json(ctx, CROSSREF_WORKS_URL,
                                  params={"query.bibliographic": query, "rows": 3}, client=client)
            items = data["message"]["items"]
            if not isinstance(items, list):
                raise ValueError
            if not items:
                return {"ok": False, "status": "not_found", "error": "No bibliographic match."}
            item = items[0]
            for cand in items[:3]:
                if isinstance(cand, dict):
                    try:
                        rec_c = _format_crossref_item(cand)
                    except (KeyError, TypeError, AttributeError, IndexError, ValueError):
                        continue
                    candidates.append({"title": rec_c["title"][:160], "doi": rec_c["doi"],
                                       "year": rec_c["year"], "venue": rec_c["venue"][:80]})
        rec = _format_crossref_item(item)
    except _SourceError as exc:
        if exc.reason in ("HTTP 404", "HTTP 410"):
            return {"ok": False, "status": "not_found", "error": "No Crossref match. Correct the DOI before retrying."}
        return _unavailable(exc)
    except (KeyError, AttributeError, TypeError, IndexError, ValueError):
        return _unavailable(_SourceError("invalid_response"))
    if rec["retracted"]:
        return {"ok": False, "status": "retracted", "retracted": True, "error": "Rejected retracted publication."}
    if not rec["title"] or doi and _doi(rec["doi"]) != doi:
        return {"ok": False, "status": "mismatch", "error": "Crossref title missing or DOI mismatch.",
                "candidates": candidates}
    title = _title(rec["title"])
    if not doi and (not title or title != _title(query)):
        payload = {"ok": False, "status": "mismatch",
                   "error": "First search result is not an exact title match. Check the title and use its DOI.",
                   "candidates": candidates,
                   "hint": "核对 candidates 中的首条命中：若确为同篇，改传其 doi；否则用更精确的原标题再次登记。"}
        if rec["title"]:
            payload["top"] = {"title": rec["title"][:160], "doi": rec["doi"], "year": rec["year"]}
        return payload
    return {"ok": True, "record": rec}


_SECRET_PLACEHOLDER_RE = re.compile(r"\{\{\s*SECRET_[A-Za-z0-9_]*\s*\}\}", re.I)


def handle_register_citation(ctx: MCPBridgeContext, args: dict[str, Any], *,
                             http_client: httpx.Client | None = None) -> dict[str, Any]:
    """Independently verify a candidate, then upsert it without changing an existing reference's identity."""
    cite_key = str(args.get("cite_key") or "").strip()
    doi = _doi(args.get("doi"))
    query = " ".join(str(args.get("query") or "").split())
    summary_raw = str(args.get("summary") or "")
    if _SECRET_PLACEHOLDER_RE.search(cite_key) or "{{" in cite_key or "}}" in cite_key:
        return {
            "ok": False,
            "error": (
                "Invalid cite_key: placeholder tokens such as {{SECRET_*}} are forbidden. "
                "Use an author+year ASCII slug such as smith2024drying."
            ),
        }
    if _SECRET_PLACEHOLDER_RE.search(query) or _SECRET_PLACEHOLDER_RE.search(summary_raw):
        return {
            "ok": False,
            "error": "Citation query/summary must not contain {{SECRET_*}} placeholder tokens.",
        }
    if not re.fullmatch(r"[A-Za-z0-9_:\-]+", cite_key):
        return {"ok": False, "error": f"Invalid cite_key: {cite_key!r}"}
    if not doi and not query:
        return {"ok": False, "error": "Either doi or query must be provided to verify a citation."}

    result, cached = ctx.read_memo.get(
        ("doi" if doi else "title", doi or query.casefold(), http_client),
        lambda: _verify(ctx, doi, query, http_client),
        lambda val: 10 if val.get("status") == "unavailable" else 300,
    )
    if not result["ok"]:
        return {**result, "verified": False, "cached": cached}
    verified = result["record"]
    with ctx.lock_for("citation_commit"):
        try:
            ledger = _ledger(ctx)
        except (OSError, ValueError):
            return {"ok": False, "verified": False, "status": "invalid_ledger",
                    "error": "Existing LITERATURE_LEDGER.json is unreadable. Original file preserved."}
        entries = ledger["entries"]
        existing = next((r for r in entries if r.get("cite_key") == cite_key), None)
        duplicate = next((r for r in entries if _identity(r) == _identity(verified)), None)
        if existing is not None and existing is not duplicate:
            return {"ok": False, "verified": False, "status": "key_conflict",
                    "error": "cite_key already identifies a different paper. Choose a new key."}
        if duplicate is not None and existing is None:
            if (not duplicate.get("cite_key") or duplicate.get("verified") is not True or duplicate.get("retracted")
                    or _title(duplicate.get("title")) != _title(verified["title"])):
                return {"ok": False, "verified": False, "status": "key_conflict",
                        "error": "Existing record needs verification with its original cite_key."}
            return _registered(entries, duplicate, cached=cached, reused=True,
                               hint=f"该文献已登记，请引用已有键 {duplicate['cite_key']}。")
        if ctx.unit == "U5" and existing is not None:
            return _registered(
                entries,
                existing,
                cached=cached,
                reused=True,
                hint=f"该文献已登记，U5 复用已有只读记录 {existing.get('cite_key', cite_key)}，不改写上游台账。",
            )
        previous = existing or {}
        lang = str(args.get("lang") or previous.get("lang") or "").strip().lower()
        entry = LiteratureEntry(
            cite_key=cite_key, title=verified["title"], authors=verified["authors"], year=verified["year"],
            venue=verified["venue"], doi=verified["doi"], url=verified["url"],
            lang=lang if lang in ("zh", "en", "other") else verified["lang"],
            source=verified["source"], verified=True, retracted=False,
            summary=str(args.get("summary") or previous.get("summary") or "").strip(),
        )
        bibtex, bibitem = _build_bibtex_and_bibitem(entry)
        row = {**previous, **entry.model_dump(mode="json"), "bibtex": bibtex, "bibitem": bibitem}
        if previous != row:
            if existing is None:
                entries.append(row)
            else:
                entries[entries.index(existing)] = row
            if ctx.unit == "U5" and existing is None:
                publish_verified_append(ctx.ws, ledger)
            else:
                atomic_write_json(ctx.ws.literature_ledger_json, ledger)
        return _registered(entries, row, cached=cached, reused=previous == row)


def _registered(entries: list[dict], row: dict, *, cached: bool, reused: bool, hint: str = "") -> dict:
    verified = {_identity(e): e for e in entries if e.get("verified") is True and not e.get("retracted")}
    return {
        "ok": True, "verified": True, "cached": cached, "reused": reused, "entry": row, "bibitem": row.get("bibitem", ""),
        "total_count": len(verified),
        "zh_count": sum(1 for e in verified.values() if e.get("lang") == "zh"),
        "en_count": sum(1 for e in verified.values() if e.get("lang") == "en"),
        "hint": hint or ("达到初筛目标，核对题意与语言覆盖后交回，避免为凑数反复检索。" if len(verified) >= 8 else ""),
    }


_MAX_WEB_READ_BYTES = 2 * 1024 * 1024
_MAX_WEB_REDIRECTS = 3


def _validate_public_http_url(url: str, *, resolve_dns: bool) -> str | None:
    """Reject non-HTTP(S), credentialed, loopback, private, link-local, or reserved targets."""
    import ipaddress
    import socket
    from urllib.parse import urlsplit

    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "url must be a valid http:// or https:// URL"
    if parsed.username is not None or parsed.password is not None:
        return "credentials in url are not permitted"
    host = parsed.hostname.strip().lower().rstrip(".")
    if host in ("localhost", "localhost.localdomain") or host.endswith(".localhost"):
        return "access to local loopback hosts is forbidden"

    def _is_blocked_ip(raw_ip: str) -> bool:
        try:
            ip = ipaddress.ip_address(raw_ip.split("%", 1)[0])
        except ValueError:
            return False
        mapped = getattr(ip, "ipv4_mapped", None)
        target_ip = mapped if mapped is not None else ip
        return bool(
            target_ip.is_loopback
            or target_ip.is_private
            or target_ip.is_link_local
            or target_ip.is_multicast
            or target_ip.is_reserved
            or target_ip.is_unspecified
        )

    if _is_blocked_ip(host):
        return "access to private or loopback IP addresses is forbidden"

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        except OSError as exc:
            return f"DNS resolution failed: {exc}"
        for info in infos:
            addr = info[4][0]
            if _is_blocked_ip(str(addr)):
                return "target host resolved to a private or loopback IP address"
    return None


def _page(url: str, client: httpx.Client | None) -> dict:
    from contextlib import nullcontext
    from urllib.parse import urljoin

    headers = {"User-Agent": "NewMathAgent/2.0"}
    try:
        with (nullcontext(client) if client is not None else httpx.Client(timeout=HTTP_TIMEOUT_S)) as http:
            current = url
            for hop in range(_MAX_WEB_REDIRECTS + 1):
                error = _validate_public_http_url(current, resolve_dns=client is None)
                if error:
                    return {"ok": False, "error": error}
                with http.stream("GET", current, headers=headers, follow_redirects=False) as resp:
                    if resp.status_code in (301, 302, 303, 307, 308):
                        location = resp.headers.get("location")
                        if not location or hop == _MAX_WEB_REDIRECTS:
                            return {"ok": False, "error": "Too many or invalid redirects"}
                        current = urljoin(current, location)
                        continue
                    if resp.status_code >= 400:
                        return {"ok": False, "error": f"HTTP {resp.status_code}"}
                    buf = bytearray()
                    for chunk in resp.iter_bytes(chunk_size=16_384):
                        buf.extend(chunk[:_MAX_WEB_READ_BYTES + 1 - len(buf)])
                        if len(buf) > _MAX_WEB_READ_BYTES:
                            break
                    raw = buf[:_MAX_WEB_READ_BYTES].decode(resp.encoding or "utf-8", errors="replace")
                    text = re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", raw))).strip()
                    return {"ok": True, "text": text, "truncated": len(buf) > _MAX_WEB_READ_BYTES}
    except (httpx.HTTPError, LookupError, ValueError, OSError) as exc:
        return {"ok": False, "error": f"Request failed: {type(exc).__name__}"}
    return {"ok": False, "error": "Invalid redirect"}


def handle_web_read(_ctx: MCPBridgeContext, args: dict[str, Any], *,
                    http_client: httpx.Client | None = None) -> dict[str, Any]:
    """Fetch once for paginated reading, keeping URL validation and the byte cap on every network hop."""
    url = str(args.get("url") or "").strip()
    try:
        error = _validate_public_http_url(url, resolve_dns=False)
    except ValueError:
        error = "Invalid HTTP URL"
    if error:
        return {"ok": False, "error": error}
    offset = max(0, int(args.get("offset") or 0))
    limit = max(200, min(int(args.get("limit") or 4000), 12_000))
    find = str(args.get("find") or "").strip()
    page, hit = _ctx.read_memo.get(("web", url.partition("#")[0], http_client),
                                   lambda: _page(url, http_client), lambda r: 60 if r["ok"] else 10)
    if not page["ok"]:
        return {**page, "cached": hit}
    text = page["text"]
    result = {"ok": True, "url": url, "total_chars": len(text), "cached": hit, "truncated": page["truncated"]}
    if find:
        match = re.compile(re.escape(find), re.I).search(text, offset)
        if not match:
            return {**result, "found": False, "content": "", "has_more": False}
        offset = max(offset, match.start() - min(200, max(0, limit - len(find))))
        result.update(found=True, next_offset=match.end())
    end = min(offset + limit, len(text))
    result.setdefault("next_offset", end)
    return {**result, "offset": offset, "content": text[offset:end], "has_more": result["next_offset"] < len(text)}


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for mcp_search_papers, mcp_register_citation, and mcp_web_read."""
    return [
        ToolSpec(
            name="mcp_search_papers",
            description="Search literature by topic. Review new_candidates and verified_count before expanding. Candidates require mcp_register_citation.",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "year_from": {"type": "integer"},
                    "limit": {"type": "integer", "default": 8, "maximum": 20},
                },
                "required": ["query"],
            },
            handler=handle_search_papers,
            is_write=False,
        ),
        ToolSpec(
            name="mcp_register_citation",
            description="Verify via Crossref with a DOI or exact title. Use the returned cite_key for existing papers. Never register a guessed title.",
            input_schema={
                "type": "object",
                "properties": {
                    "cite_key": {"type": "string"},
                    "doi": {"type": "string"},
                    "query": {"type": "string"},
                    "lang": {"type": "string", "description": "Document language: zh, en, or other; non-Chinese/English ISO codes are normalized to the verified record language."},
                    "summary": {"type": "string"},
                },
                "required": ["cite_key"],
            },
            handler=handle_register_citation,
            is_write=True,
            lock_key_fn=lambda _a: "literature_ledger",
        ),
        ToolSpec(
            name="mcp_web_read",
            description="Read paginated text or find a keyword. Advance using next_offset and stop when has_more is false.",
            input_schema={
                "type": "object",
                "properties": {
                    "url": {"type": "string"},
                    "offset": {"type": "integer", "default": 0},
                    "limit": {"type": "integer", "default": 4000},
                    "find": {"type": "string"},
                },
                "required": ["url"],
            },
            handler=handle_web_read,
            is_write=False,
        ),
    ]
