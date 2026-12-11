"""Observe a declared interaction in the submitted offline HTML."""
from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime, timezone

from lib.problem_contract.common import pointer
from lib.visualization.evidence import path_in, write_json
from lib.utils.workflow_quality import fingerprint

HTML_REL = "demo/demo.html"
SPEC_REL = "demo/BROWSER_PROBE_SPEC.json"
RECEIPT_REL = "demo/BROWSER_PROBE.json"
SCRIPT = Path(__file__).with_suffix(".js")
EVENTS = {"input", "change", "click"}
HTML_PREFIX = re.compile(
    rb"(?:\xef\xbb\xbf)?\s*(?:(?:<!--.*?-->|<!doctype\b[^>]*>)\s*)*"
    rb"(?:<html\b[^>]*>\s*)?(?:<head\b[^>]*>)?", re.I | re.S,
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _finite(value):
    return (type(value) in (int, float) and math.isfinite(value))


def _status(status, reason, **fields):
    return {"schema_version": 1, "status": status, "reason": reason, **fields}


def _number(raw):
    if not isinstance(raw, str):
        raise ValueError("可见结果没有可读文本")
    text = raw.strip().replace("−", "-")
    if not re.fullmatch(r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?", text):
        raise ValueError("可见结果选择器必须指向只含数值的元素")
    value = float(text.replace(",", ""))
    if not math.isfinite(value):
        raise ValueError("可见结果不是有限数")
    return value


def _load_case(root, html):
    spec_bytes = path_in(root, SPEC_REL).read_bytes()
    spec = json.loads(spec_bytes.decode("utf-8-sig"))
    if not isinstance(spec, dict) or type(spec.get("schema_version")) is not int or spec["schema_version"] != 1:
        raise ValueError("浏览器探针计划需要 schema_version=1")
    case = spec.get("case")
    if not isinstance(case, dict):
        raise ValueError("浏览器探针计划需要一个 case")
    for name in ("control", "output"):
        if not isinstance(case.get(name), str) or not case[name].strip():
            raise ValueError(f"case.{name} 需要一个唯一的 CSS 选择器")
    event = case.get("event")
    if not isinstance(event, str) or event not in EVENTS:
        raise ValueError("case.event 必须是 input、change 或 click")
    operation = {name: case[name] for name in ("control", "output", "event")}
    if event != "click":
        if not isinstance(case.get("value"), str):
            raise ValueError("input/change 需要字符串 case.value")
        operation["value"] = case["value"]
    evidence = case.get("expected")
    if not isinstance(evidence, dict):
        raise ValueError("case.expected 需要已落盘的结果来源")
    source = evidence.get("source")
    if not isinstance(source, str) or not source.endswith(".json"):
        raise ValueError("case.expected.source 需要已落盘的 JSON")
    rel = Path(source.replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts or not (
            rel.parts[:1] == ("results",) or rel.parts[:2] == ("code", "outputs")):
        raise ValueError("探针对账来源限定在 results/ 或 code/outputs/")
    source_path = path_in(root, rel)
    if not (source_path.is_relative_to(root / "results")
            or source_path.is_relative_to(root / "code/outputs")):
        raise ValueError("探针对账来源解析后越出结果目录")
    raw_evidence = source_path.read_bytes()
    results = json.loads(raw_evidence.decode("utf-8-sig"))
    before_pointer, after_pointer = evidence.get("before"), evidence.get("after")
    before, after = pointer(results, before_pointer), pointer(results, after_pointer)
    atol = evidence.get("atol", 1e-8)
    if not _finite(before) or not _finite(after) or not _finite(atol) or atol < 0:
        raise ValueError("对账值和容差必须有限，容差须非负")
    if abs(before - after) <= 2 * atol:
        raise ValueError("请选择两个能按声明精度区分的对账状态")
    html_bytes = html.read_bytes()
    bindings = {
        "html_sha256": _sha(html_bytes), "spec_sha256": _sha(spec_bytes),
        "source_sha256": _sha(raw_evidence), "probe_sha256": _sha(SCRIPT.read_bytes()),
    }
    expected = {"source": rel.as_posix(), "before_pointer": before_pointer,
                "after_pointer": after_pointer, "before": before, "after": after, "atol": atol}
    return html_bytes, bindings, operation, expected


class _Marker(HTMLParser):
    """Extract the nonce-tagged observation from the browser's DOM output."""

    def __init__(self, marker):
        super().__init__()
        self.marker = marker
        self.chunks = []
        self.count = 0
        self.reading = False

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and dict(attrs).get("id") == self.marker:
            self.count += 1
            self.reading = True

    def handle_data(self, data):
        if self.reading:
            self.chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "pre":
            self.reading = False


def _observation(dom, marker):
    extractor = _Marker(marker)
    extractor.feed(dom.decode("utf-8"))
    extractor.close()
    if extractor.count != 1:
        return None
    result = json.loads("".join(extractor.chunks))
    return result if isinstance(result, dict) else None


def find_browser():
    for name in ("msedge", "chrome", "chromium"):
        found = shutil.which(name)
        if found:
            return found
    if os.name == "nt":
        for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)")):
            if not base:
                continue
            for rel in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
                candidate = Path(base) / rel
                if candidate.is_file():
                    return str(candidate)
    return None


def _observe(browser, html_bytes, operation, marker):
    payload = json.dumps([operation, marker], ensure_ascii=True).replace("<", "\\u003c")
    script = SCRIPT.read_bytes().rstrip() + b"(..." + payload.encode("ascii") + b");"
    at = HTML_PREFIX.match(html_bytes).end()
    instrumented = (html_bytes[:at] + b'<meta charset="utf-8"><script>' + script
                    + b"</script>" + html_bytes[at:])
    with tempfile.TemporaryDirectory(prefix="fma_demo_probe_") as directory:
        temp = Path(directory)
        page = temp / "demo.html"
        page.write_bytes(instrumented)
        argv = [
            browser, "--headless=new", "--disable-gpu", "--disable-extensions",
            "--disable-background-networking", "--no-first-run", "--no-default-browser-check",
            "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND",
            f"--user-data-dir={temp / 'profile'}", "--window-size=1400,900",
            "--virtual-time-budget=6500", "--dump-dom", page.as_uri(),
        ]
        process = subprocess.run(argv, capture_output=True, timeout=25, cwd=temp,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if process.returncode:
            raise OSError(f"浏览器返回码 {process.returncode}："
                          + process.stderr[-600:].decode(errors="replace"))
        return _observation(process.stdout, marker)


def _matches(observed, expected):
    return all(abs(_number(observed.get(key)) - expected[key]) <= expected["atol"]
               for key in ("before", "after"))


def evidence_version(root):
    return fingerprint(root, ["results", "code/outputs"])


def run(root, html=None, *, browser=None, require_spec=False, frozen_evidence=None):
    """Run a single interaction and return its receipt. Only save via record()."""
    root = Path(root).resolve()
    html = Path(html) if html is not None else root / HTML_REL
    spec = root / SPEC_REL
    if not html.is_file() and not spec.exists():
        return _status("NOT_APPLICABLE", "demo_absent")
    if not spec.is_file():
        return _status("UNVERIFIED", "probe_plan_missing", required=require_spec,
                       detail=f"需要 {SPEC_REL}")
    if not html.is_file():
        return _status("FAIL", "demo_absent", required=True, detail=f"需要 {HTML_REL}")

    fields = {"required": True}
    try:
        html_bytes, bindings, operation, expected = _load_case(root, html)
        fields.update(bindings=bindings, operation=operation, expected=expected)
        if frozen_evidence is not None and evidence_version(root) != frozen_evidence:
            return _status("UNVERIFIED", "frozen_probe_evidence_changed", **fields)
    except OSError as exc:
        return _status("UNVERIFIED", "probe_inputs_unreadable", detail=str(exc), **fields)
    except (ValueError, KeyError, TypeError, OverflowError) as exc:
        return _status("FAIL", "invalid_probe_plan", detail=str(exc), **fields)
    browser = browser or find_browser()
    if not browser:
        return _status("UNVERIFIED", "browser_unavailable", **fields)

    marker = "fma-browser-probe-" + uuid.uuid4().hex
    fields.update(browser=Path(browser).name, completed_at=None)
    try:
        observed = _observe(str(browser), html_bytes, operation, marker)
        fields["completed_at"] = datetime.now(timezone.utc).isoformat()
        if _load_case(root, html)[1] != bindings:
            return _status("UNVERIFIED", "probe_inputs_changed", **fields)
        if frozen_evidence is not None and evidence_version(root) != frozen_evidence:
            return _status("UNVERIFIED", "frozen_probe_evidence_changed", **fields)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, subprocess.TimeoutExpired) as exc:
        return _status("UNVERIFIED", "browser_probe_interrupted", detail=str(exc), **fields)
    if observed is None:
        return _status("UNVERIFIED", "completion_marker_missing", **fields)
    fields["observed"] = observed
    if observed.get("reason") != "completed":
        return _status("FAIL", "interaction_not_completed", **fields)
    try:
        if _matches(observed, expected):
            return _status("PASS", "interaction_verified", **fields)
    except ValueError as exc:
        fields["detail"] = str(exc)
    return _status("FAIL", "visible_output_mismatch", **fields)


def record(root, *, require_spec=False, frozen_evidence=None):
    result = run(root, require_spec=require_spec, frozen_evidence=frozen_evidence)
    if result["status"] != "NOT_APPLICABLE":
        write_json(path_in(root, RECEIPT_REL), result)
    return result


def receipt_status(root, html):
    """Only use a receipt tied to the currently selected candidate HTML and evidence."""
    root = Path(root).resolve()
    html = Path(html)
    if not html.is_file():
        return _status("NOT_APPLICABLE", "demo_absent")
    if not (root / SPEC_REL).exists():
        return _status("UNVERIFIED", "probe_plan_missing")
    try:
        _, bindings, operation, expected = _load_case(root, html)
        data = json.loads(path_in(root, RECEIPT_REL).read_text(encoding="utf-8-sig"))
        if (not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1
                or data.get("status") not in {"PASS", "FAIL", "UNVERIFIED"}):
            raise ValueError("浏览器回执结构无效")
        if data.get("bindings") != bindings:
            return _status("UNVERIFIED", "probe_inputs_changed")
        if data["status"] == "PASS":
            observed = data.get("observed")
            if (not data.get("completed_at") or not data.get("browser") or data.get("operation") != operation
                    or data.get("expected") != expected or not isinstance(observed, dict)
                    or observed.get("reason") != "completed" or not _matches(observed, expected)):
                raise ValueError("通过回执缺少当前的可见结果对账")
        return data
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        return _status("UNVERIFIED", "probe_receipt_unavailable", detail=str(exc))
