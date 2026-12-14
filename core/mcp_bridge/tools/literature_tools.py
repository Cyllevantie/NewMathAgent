"""Multi-source academic search, DOI verification/citation registration, and bounded web reader."""

from __future__ import annotations

import html
import json
import os
import re
from typing import Any
from urllib.parse import quote

import httpx

from core.contracts.schemas import LiteratureEntry
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from lib.utils.atomic_write import atomic_write_json

CROSSREF_WORKS_URL = "https://api.crossref.org/works"
SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
DBLP_SEARCH_URL = "https://dblp.org/search/publ/api"
AMINER_SEARCH_URL = "https://datacenter.aminer.cn/gateway/open_platform/api/paper/search"
HTTP_TIMEOUT_S = 10.0

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_TAG_RE = re.compile(r"<(?:script|style)[^>]*>.*?</(?:script|style)>|<[^>]+>", re.IGNORECASE | re.DOTALL)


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
    title = " ".join(str(x) for x in (item.get("title") or [])).lower()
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
    doi_part = f" DOI: {entry.doi}." if entry.doi else ""
    venue_part = f" \\textit{{{entry.venue}}}," if entry.venue else ""
    bibitem = f"\\bibitem{{{entry.cite_key}}} {authors_short}. {entry.title}.{venue_part} {year_str}.{doi_part}"
    return bib, bibitem


def _resolve_aminer_key(ctx: MCPBridgeContext) -> str:
    env_key = os.environ.get("AMINER_API_KEY", "").strip()
    if env_key:
        return env_key
    env_file = ctx.app_paths.env_file
    if env_file.is_file():
        try:
            for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                k, v = stripped.split("=", 1)
                if k.strip() == "AMINER_API_KEY":
                    return v.strip().strip('"').strip("'")
        except OSError:
            pass
    return ""


def _http_get_json(
    url: str,
    params: dict[str, Any] | None = None,
    client: httpx.Client | None = None,
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, Any]:
    headers = {"User-Agent": "NewMathAgent/2.0 (academic-citation-verification)", "Accept": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    if client is not None:
        resp = client.get(url, params=params, headers=headers)
        return resp.status_code, (resp.json() if resp.status_code == 200 else {})
    with httpx.Client(timeout=HTTP_TIMEOUT_S, follow_redirects=True) as own:
        resp = own.get(url, params=params, headers=headers)
        return resp.status_code, (resp.json() if resp.status_code == 200 else {})


def _search_aminer(
    query: str,
    *,
    limit: int,
    year_from: int | None,
    api_key: str,
    http_client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    code, data = _http_get_json(
        AMINER_SEARCH_URL,
        params={"title": query, "page": 0, "size": limit},
        client=http_client,
        extra_headers={"Authorization": api_key},
    )
    if code != 200 or not isinstance(data, dict):
        return []
    raw_items = data.get("data")
    if isinstance(raw_items, dict):
        raw_items = raw_items.get("items") or raw_items.get("list") or []
    if not isinstance(raw_items, list):
        return []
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


def handle_search_papers(
    ctx: MCPBridgeContext,
    args: dict[str, Any],
    *,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Query Crossref, Semantic Scholar, and DBLP and return deduplicated academic paper candidates."""
    query = str(args.get("query") or "").strip()
    if not query:
        return {"ok": False, "error": "query is required."}
    limit = max(1, min(int(args.get("limit") or 8), 20))
    year_from = args.get("year_from")
    results: list[dict[str, Any]] = []
    sources_tried: list[str] = []

    # 0. Optional AMiner Chinese academic channel when AMINER_API_KEY is configured.
    aminer_key = _resolve_aminer_key(ctx)
    if aminer_key and (_detect_lang(query) == "zh" or str(args.get("source") or "").lower() == "aminer"):
        try:
            sources_tried.append("aminer")
            results.extend(
                _search_aminer(
                    query,
                    limit=limit,
                    year_from=year_from if isinstance(year_from, int) else None,
                    api_key=aminer_key,
                    http_client=http_client,
                )
            )
        except Exception:
            pass

    # 1. Crossref
    try:
        sources_tried.append("crossref")
        params: dict[str, Any] = {"query": query, "rows": limit}
        if isinstance(year_from, int):
            params["filter"] = f"from-pub-date:{year_from}"
        code, data = _http_get_json(CROSSREF_WORKS_URL, params=params, client=http_client)
        if code == 200:
            for item in (data.get("message") or {}).get("items") or []:
                if isinstance(item, dict):
                    rec = _format_crossref_item(item)
                    if rec["title"] and not rec["retracted"]:
                        results.append(rec)
    except Exception:
        pass

    # 2. Semantic Scholar fallback/enrichment
    if len(results) < limit:
        try:
            sources_tried.append("semantic_scholar")
            params = {"query": query, "limit": limit, "fields": "title,authors,year,venue,externalIds,url"}
            code, data = _http_get_json(SEMANTIC_SCHOLAR_URL, params=params, client=http_client)
            if code == 200:
                for item in data.get("data") or []:
                    if not isinstance(item, dict):
                        continue
                    yr = item.get("year")
                    if isinstance(year_from, int) and isinstance(yr, int) and yr < year_from:
                        continue
                    ext = item.get("externalIds") or {}
                    title = str(item.get("title") or "").strip()
                    if not title:
                        continue
                    results.append(
                        {
                            "title": title,
                            "authors": [str(a.get("name") or "") for a in (item.get("authors") or []) if a.get("name")][:8],
                            "year": yr,
                            "venue": str(item.get("venue") or ""),
                            "doi": str(ext.get("DOI") or ""),
                            "url": str(item.get("url") or ""),
                            "lang": _detect_lang(title),
                            "source": "semantic_scholar",
                            "retracted": False,
                        }
                    )
        except Exception:
            pass

    # 3. DBLP fallback
    if len(results) < limit:
        try:
            sources_tried.append("dblp")
            code, data = _http_get_json(DBLP_SEARCH_URL, params={"q": query, "format": "json", "h": limit}, client=http_client)
            if code == 200:
                hits = ((data.get("result") or {}).get("hits") or {}).get("hit") or []
                for h in hits:
                    info = h.get("info") if isinstance(h, dict) else None
                    if not isinstance(info, dict):
                        continue
                    title = str(info.get("title") or "").strip().rstrip(".")
                    yr_raw = info.get("year")
                    yr = int(yr_raw) if str(yr_raw or "").isdigit() else None
                    if isinstance(year_from, int) and yr is not None and yr < year_from:
                        continue
                    raw_auth = (info.get("authors") or {}).get("author") or []
                    if isinstance(raw_auth, dict):
                        raw_auth = [raw_auth]
                    authors = [str(a.get("text") if isinstance(a, dict) else a) for a in raw_auth][:8]
                    if title:
                        results.append(
                            {
                                "title": title,
                                "authors": authors,
                                "year": yr,
                                "venue": str(info.get("venue") or ""),
                                "doi": str(info.get("doi") or ""),
                                "url": str(info.get("ee") or info.get("url") or ""),
                                "lang": _detect_lang(title),
                                "source": "dblp",
                                "retracted": False,
                            }
                        )
        except Exception:
            pass

    # Deduplicate by normalized DOI or lowercase title.
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rec in results:
        key = (rec["doi"].lower() if rec["doi"] else rec["title"].lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(rec)
        if len(deduped) >= limit:
            break

    return {"ok": True, "query": query, "sources_tried": sources_tried, "count": len(deduped), "papers": deduped}


def handle_register_citation(
    ctx: MCPBridgeContext,
    args: dict[str, Any],
    *,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Verify a DOI or bibliographic query via Crossref, reject fake/retracted items, and write LITERATURE_LEDGER.json."""
    cite_key = str(args.get("cite_key") or "").strip()
    doi = str(args.get("doi") or "").strip()
    query = str(args.get("query") or "").strip()
    summary = str(args.get("summary") or "").strip()
    if not cite_key or not re.fullmatch(r"[A-Za-z0-9_:\-]+", cite_key):
        return {"ok": False, "error": f"Invalid cite_key: {cite_key!r}"}
    if not doi and not query:
        return {"ok": False, "error": "Either doi or query must be provided to verify a citation."}

    verified_rec: dict[str, Any] | None = None
    try:
        if doi:
            url = f"{CROSSREF_WORKS_URL}/{quote(doi, safe='')}"
            code, data = _http_get_json(url, client=http_client)
            if code != 200 or not isinstance(data.get("message"), dict):
                return {"ok": False, "verified": False, "error": f"DOI not found or unverifiable: {doi}"}
            verified_rec = _format_crossref_item(data["message"])
        else:
            code, data = _http_get_json(CROSSREF_WORKS_URL, params={"query.bibliographic": query, "rows": 1}, client=http_client)
            items = (data.get("message") or {}).get("items") or [] if code == 200 else []
            if not items or not isinstance(items[0], dict):
                return {"ok": False, "verified": False, "error": f"No verifiable Crossref match for query: {query}"}
            verified_rec = _format_crossref_item(items[0])
    except Exception as exc:
        return {"ok": False, "verified": False, "error": f"Verification network error: {exc}"}

    if verified_rec["retracted"]:
        return {
            "ok": False,
            "verified": False,
            "retracted": True,
            "error": f"Rejected retracted publication: {verified_rec['title']}",
        }

    lang_override = str(args.get("lang") or "").strip().lower()
    lang = lang_override if lang_override in ("zh", "en", "other") else verified_rec["lang"]
    entry = LiteratureEntry(
        cite_key=cite_key,
        title=verified_rec["title"],
        authors=verified_rec["authors"],
        year=verified_rec["year"],
        venue=verified_rec["venue"],
        doi=verified_rec["doi"] or doi,
        url=verified_rec["url"],
        lang=lang,  # type: ignore[arg-type]
        source=verified_rec["source"],
        verified=True,
        retracted=False,
        summary=summary,
    )
    bibtex, bibitem = _build_bibtex_and_bibitem(entry)
    entry = entry.model_copy(update={"bibtex": bibtex, "bibitem": bibitem})

    ledger_path = ctx.ws.literature_ledger_json
    ledger: dict[str, Any] = {"schema_version": 1, "entries": []}
    if ledger_path.is_file():
        try:
            loaded = json.loads(ledger_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("entries"), list):
                ledger = loaded
        except (OSError, ValueError):
            pass

    entries = [e for e in ledger["entries"] if isinstance(e, dict) and e.get("cite_key") != cite_key]
    entries.append(entry.model_dump(mode="json"))
    ledger["entries"] = entries
    atomic_write_json(ledger_path, ledger)

    zh_count = sum(1 for e in entries if e.get("lang") == "zh")
    en_count = sum(1 for e in entries if e.get("lang") == "en")
    return {
        "ok": True,
        "verified": True,
        "entry": entry.model_dump(mode="json"),
        "bibitem": bibitem,
        "total_count": len(entries),
        "zh_count": zh_count,
        "en_count": en_count,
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


def handle_web_read(
    _ctx: MCPBridgeContext,
    args: dict[str, Any],
    *,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Fetch a public HTTP(S) page as clean text with SSRF checks, byte caps, and bounded slicing."""
    from urllib.parse import urljoin

    url = str(args.get("url") or "").strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return {"ok": False, "error": "url must start with http:// or https://"}
    err = _validate_public_http_url(url, resolve_dns=(http_client is None))
    if err:
        return {"ok": False, "error": err}

    offset = max(0, int(args.get("offset") or 0))
    limit = max(200, min(int(args.get("limit") or 4000), 12_000))
    find = str(args.get("find") or "").strip()

    try:
        headers = {"User-Agent": "NewMathAgent/2.0"}
        if http_client is not None:
            resp = http_client.get(url, headers=headers)
            if resp.status_code >= 400:
                return {"ok": False, "error": f"HTTP {resp.status_code}"}
            raw_text = resp.content[:_MAX_WEB_READ_BYTES].decode(resp.encoding or "utf-8", errors="replace")
        else:
            current_url = url
            raw_text = ""
            with httpx.Client(timeout=HTTP_TIMEOUT_S, follow_redirects=False) as own:
                for hop in range(_MAX_WEB_REDIRECTS + 1):
                    with own.stream("GET", current_url, headers=headers) as resp:
                        if resp.status_code in (301, 302, 303, 307, 308):
                            loc = resp.headers.get("location") or ""
                            if not loc or hop >= _MAX_WEB_REDIRECTS:
                                return {"ok": False, "error": "Too many or invalid redirects"}
                            next_url = urljoin(current_url, loc)
                            hop_err = _validate_public_http_url(next_url, resolve_dns=True)
                            if hop_err:
                                return {"ok": False, "error": hop_err}
                            current_url = next_url
                            continue
                        if resp.status_code >= 400:
                            return {"ok": False, "error": f"HTTP {resp.status_code}"}
                        buf = bytearray()
                        for chunk in resp.iter_bytes(chunk_size=16_384):
                            remaining = _MAX_WEB_READ_BYTES - len(buf)
                            if remaining <= 0:
                                break
                            buf.extend(chunk[:remaining])
                        raw_text = buf.decode(resp.encoding or "utf-8", errors="replace")
                        break
    except Exception as exc:
        return {"ok": False, "error": f"Request failed: {exc}"}

    cleaned = html.unescape(_TAG_RE.sub(" ", raw_text))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    total_len = len(cleaned)
    if find:
        pos = cleaned.lower().find(find.lower(), offset)
        if pos < 0:
            return {"ok": True, "url": url, "total_chars": total_len, "found": False, "content": ""}
        start = max(0, pos - 200)
        chunk = cleaned[start : start + limit]
        return {"ok": True, "url": url, "total_chars": total_len, "found": True, "offset": start, "content": chunk}

    return {
        "ok": True,
        "url": url,
        "total_chars": total_len,
        "offset": offset,
        "content": cleaned[offset : offset + limit],
        "has_more": offset + limit < total_len,
    }


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for search_papers, register_citation, and web_read."""
    return [
        ToolSpec(
            name="search_papers",
            description="Search academic literature across Crossref, Semantic Scholar, and DBLP.",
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
            name="register_citation",
            description="Verify a citation via Crossref (rejecting fake/retracted DOIs), write LITERATURE_LEDGER.json, and return bibitem.",
            input_schema={
                "type": "object",
                "properties": {
                    "cite_key": {"type": "string"},
                    "doi": {"type": "string"},
                    "query": {"type": "string"},
                    "lang": {"type": "string", "enum": ["zh", "en", "other"]},
                    "summary": {"type": "string"},
                },
                "required": ["cite_key"],
            },
            handler=handle_register_citation,
            is_write=True,
            lock_key_fn=lambda _a: "literature_ledger",
        ),
        ToolSpec(
            name="web_read",
            description="Read a web URL as clean paginated text with optional keyword find.",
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
