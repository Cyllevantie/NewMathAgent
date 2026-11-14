# -*- coding: utf-8 -*-
"""Phase 1c 检查器的公共外壳。

规则写在 PHASE1C_CONTRACT.md；这里只放枚举、JSON 读取、报告结构和 CLI。
四个检查器共用同一份，避免判据各写一套后慢慢漂移。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONTRACT_PATH = PROJECT_ROOT / "config" / "figure_contract.json"
DEFAULT_CLAIMS_PATH = SKILL_ROOT / "reports" / "CLAIMS.json"
DEFAULT_MAP_PATH = SKILL_ROOT / "reports" / "figure_map.json"
ATLAS_REGISTRY_PATH = SKILL_ROOT / "atlas" / "panel_registry.json"

_CONTRACT: dict | None = None


def load_contract() -> dict:
    """Read ``config/figure_contract.json`` once; the checker rules share it."""
    global _CONTRACT
    if _CONTRACT is None:
        try:
            data = json.loads(CONTRACT_PATH.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        _CONTRACT = data if isinstance(data, dict) else {}
    return _CONTRACT


def contract_claim_types() -> tuple[str, ...]:
    return tuple(str(x) for x in (load_contract().get("claim_types") or ()))


def contract_shapes() -> tuple[str, ...]:
    return tuple(str(x) for x in (load_contract().get("evidence_shapes") or ()))


def contract_families() -> dict:
    data = load_contract().get("claim_families")
    return data if isinstance(data, dict) else {}


def contract_min_data() -> dict:
    data = load_contract().get("claim_min_data")
    return data if isinstance(data, dict) else {}


def preferred_families(claim_type: str, shape: str | None = None) -> list[str]:
    """Families for one claim type at one evidence shape (shape beats default)."""
    by_shape = contract_families().get(str(claim_type)) or {}
    if not isinstance(by_shape, dict):
        return []
    if shape and isinstance(by_shape.get(shape), list):
        return [str(x) for x in by_shape[shape]]
    return [str(x) for x in (by_shape.get("default") or [])]


APPLICABILITY_PATH = PROJECT_ROOT / "config" / "atlas_applicability.json"
_APPLICABILITY: dict | None = None


def load_applicability() -> dict:
    """Read the per-template claim-type table once (empty when absent)."""
    global _APPLICABILITY
    if _APPLICABILITY is None:
        try:
            data = json.loads(APPLICABILITY_PATH.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = {}
        _APPLICABILITY = data if isinstance(data, dict) else {}
    return _APPLICABILITY


def applicability_for(atlas: str) -> dict:
    entry = (load_applicability().get("templates") or {}).get(str(atlas))
    return entry if isinstance(entry, dict) else {}


def applicable_level(atlas: str, claim_type: str) -> str:
    """``hero``, ``support`` or ``""`` for one template/claim-type pair."""
    claim_type = str(claim_type)
    if str(atlas).startswith("custom:synth:mechanism:"):
        return "hero" if claim_type == "mechanism" else ""
    entry = applicability_for(atlas)
    if claim_type in [str(x) for x in (entry.get("hero") or [])]:
        return "hero"
    if claim_type in [str(x) for x in (entry.get("support") or [])]:
        return "support"
    return ""


def applicability_enforced() -> bool:
    return bool(load_applicability().get("enforce"))


CLAIM_TYPES = contract_claim_types()
EVIDENCE_SHAPES = contract_shapes()
FAMILY_PREFS = contract_families()
MIN_DATA = contract_min_data()
FIGURE_LEVELS = ("main", "support")
PANEL_ROLES = (
    "hero",
    "comparison",
    "distribution",
    "diagnostic",
    "mechanism",
    "robustness",
    "support",
)


class Report:
    """issues 是硬失败，advisories 只提示，counts 记录可复核的数量。"""

    def __init__(self, checker: str) -> None:
        self.checker = checker
        self.issues: list[dict] = []
        self.advisories: list[dict] = []
        self.counts: dict = {}

    def _add(self, bucket: list[dict], code: str, where: str, message: str, **extra) -> None:
        entry = {"code": code, "where": where, "message": message}
        for key, value in extra.items():
            if value is not None:
                entry[key] = value
        bucket.append(entry)

    def issue(self, code: str, where: str, message: str, **extra) -> None:
        self._add(self.issues, code, where, message, **extra)

    def advisory(self, code: str, where: str, message: str, **extra) -> None:
        self._add(self.advisories, code, where, message, **extra)

    def as_dict(self) -> dict:
        return {
            "checker": self.checker,
            "issues": self.issues,
            "advisories": self.advisories,
            "counts": self.counts,
            "issue_count": len(self.issues),
            "advisory_count": len(self.advisories),
            "ok": not self.issues,
        }


def is_text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def input_path(explicit, default: Path) -> Path | None:
    """显式路径原样返回；默认路径只在文件存在时启用，缺省不算错误。"""
    if explicit:
        return Path(explicit)
    return default if default.exists() else None


def load_input(path: Path | None, report: Report, label: str, flag: str, *,
               required: bool, default: Path | None = None) -> dict | None:
    if path is None:
        if required:
            suffix = f"（默认 {default}）" if default else ""
            report.issue("input_missing", label, f"没有找到 {label}；用 {flag} PATH 指定{suffix}")
        return None
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        report.issue("input_missing", label, f"{label} 不存在：{path}")
        return None
    except OSError as exc:
        report.issue("input_unreadable", label, f"{label} 读不了：{path}：{exc}")
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        report.issue(
            "input_invalid_json", label,
            f"{label} 不是合法 JSON：{path}：{exc.msg}（第 {exc.lineno} 行）",
        )
        return None
    if not isinstance(data, dict):
        report.issue("input_not_object", label, f"{label} 顶层必须是 JSON object：{path}")
        return None
    return data


def check_schema_version(doc: dict | None, report: Report, where: str) -> None:
    if not isinstance(doc, dict):
        return
    if "schema_version" not in doc:
        report.advisory(
            "schema_version_missing", where,
            "schema_version 缺失；契约文件应写 schema_version: 1",
        )
    elif doc.get("schema_version") not in (1, 2):
        report.issue(
            "schema_version_invalid", where,
            f"schema_version 必须是 1 或 2（claim-first 用 2），"
            f"实际是 {doc.get('schema_version')!r}",
        )


def claim_where(index: int, claim) -> str:
    cid = claim.get("claim_id") if isinstance(claim, dict) else None
    return f"claims[{index}]" + (f"（{cid}）" if is_text(cid) else "")


def figure_where(index: int, figure) -> str:
    fid = figure.get("figure_id") if isinstance(figure, dict) else None
    return f"figures[{index}]" + (f"（{fid}）" if is_text(fid) else "")


def panel_where(fig_index: int, figure, panel_index: int, panel) -> str:
    fid = figure.get("figure_id") if isinstance(figure, dict) else None
    pid = panel.get("panel_id") if isinstance(panel, dict) else None
    head = f"figures[{fig_index}]" + (f"（{fid}）" if is_text(fid) else "")
    return f"{head} panels[{panel_index}]" + (f"（{pid}）" if is_text(pid) else "")


def atlas_indexes() -> set[str] | None:
    """只读 panel_registry.json 的 index 集合；读不到就跳过 atlas 存在性检查。"""
    try:
        data = json.loads(ATLAS_REGISTRY_PATH.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    indexes = {
        entry["index"]
        for entry in data.values()
        if isinstance(entry, dict) and is_text(entry.get("index"))
    }
    return indexes or None


def _utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def run(checker: str, check_fn, argv: list[str] | None = None) -> int:
    _utf8_stdio()
    parser = argparse.ArgumentParser(description=f"Phase 1c contract checker: {checker}")
    parser.add_argument("--claims", metavar="PATH",
                        help=f"CLAIMS.json（默认 {DEFAULT_CLAIMS_PATH}）")
    parser.add_argument("--map", dest="map_path", metavar="PATH",
                        help=f"figure_map.json（默认 {DEFAULT_MAP_PATH}）")
    parser.add_argument("--out", metavar="PATH", help="把完整 JSON 报告写到这里")
    parser.add_argument("--quiet", action="store_true", help="不把报告打到 stdout")
    args = parser.parse_args(argv)

    report = Report(checker)
    try:
        check_fn(args, report)
    except Exception as exc:  # 检查器自己崩了也必须给门禁一个 FAIL，而不是空输出
        report.issue("checker_error", checker, f"{type(exc).__name__}: {exc}")

    payload = report.as_dict()
    text = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    if args.out:
        out_path = Path(args.out)
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(text + "\n", encoding="utf-8")
        except OSError as exc:
            report.issue("output_unwritable", "--out", f"报告写不出去：{out_path}：{exc}")
            payload = report.as_dict()
            text = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    if not args.quiet:
        print(text)
    return 1 if payload["issues"] else 0
