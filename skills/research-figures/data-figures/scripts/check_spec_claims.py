# -*- coding: utf-8 -*-
"""Check the figure claim/statistics contract before ⑦ renders it.

The figure is split into two layers:

* ④ owns the facts: ``figures/data/<id>.npz`` + ``figures/DATA_MANIFEST.json``
  + ``figures/<id>.lock.json``.  ``claims`` / ``structures`` / ``fields.roles`` /
  ``statistics`` / ``unit`` are the scientific contract.
* ⑦ owns the canvas: atlas, field mapping, layout, labels, caption, pixels.

With a manifest present this checker validates the manifest (④'s gate and ⑤'s
independent audit).  Legacy workspaces fall back to ``figures/spec``.  ⑦ is not
asked to judge whether the data is sufficient; that is ⑤/⑥'s job, so rendering
never turns into a hidden data audit.

It is deliberately generic:
* p-values in claim statements must be registered in ``statistics`` and may
  not mix scopes;
* a multi-panel ``statistics.unit`` that names one exclusive granularity
  (cell/column/row/...) must use ``panel_units`` or name every scope;
* a claim that talks about ranks must say whether it means π rank or the
  delivered AggRank;
* ``structures`` may only name fields the bundle contains, and every field
  carries a role from ``config/figure_contract.json``; a structure channel
  must also be compatible with the bound field's roles;
* the manifest's ``claims`` must exist in ``reports/CLAIMS.json``, and every
  claim's ``evidence_refs`` bundle must register that claim and resolve its
  structure/fields.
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

ROOT_DEFAULT = Path(__file__).resolve().parents[4]
if str(ROOT_DEFAULT) not in sys.path:
    sys.path.insert(0, str(ROOT_DEFAULT))
from lib.visualization.event_contract import event_issues, evidence_set_issues
from lib.visualization.manifest_contract import role_issues
P_RE = re.compile(
    r"(?<![A-Za-z])[pP](?:\s*[-_]?value|\s*值)?\s*"
    r"(<=|>=|≤|≥|=|≈|<|>)\s*"
    r"(\d*\.?\d+(?:[eE][-+]?\d+)?)")
EXCLUSIVE_SCOPES = ("细胞级", "列级", "行级", "记录级", "个体级", "样本级",
                    "每列", "每行",
                    "per cell", "cell-level", "per column", "column-level",
                    "per row", "row-level", "per record", "record-level",
                    "per subject", "subject-level", "per sample", "sample-level")
RANK_WORDS = ("第1名", "第 1 名", "名次", "Top-1", "Top1")
RANK_QUALIFIERS = ("π", "入选频率", "AggRank", "交付", "按 π", "按π")


def _load(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _norm(text) -> str:
    return " ".join(str(text or "").split())


def _p_entries(text) -> list[tuple[str, float]]:
    out = []
    for op, raw in P_RE.findall(str(text or "")):
        try:
            out.append((op, round(float(raw), 12)))
        except ValueError:
            continue
    return out


def _structured_p_entries(obj) -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            name = str(key).strip().lower().replace("-", "_").replace(" ", "")
            if name in {"p", "p_value", "p值"}:
                if isinstance(value, bool):
                    pass
                elif isinstance(value, (int, float)):
                    out.append(("=", round(float(value), 12)))
                elif isinstance(value, str):
                    try:
                        out.append(("=", round(float(value.strip()), 12)))
                    except ValueError:
                        out.extend(_p_entries(value))
            out.extend(_structured_p_entries(value))
    elif isinstance(obj, list):
        for value in obj:
            out.extend(_structured_p_entries(value))
    return out


def _stats_p_entries(stats: dict) -> list[tuple[str, float]]:
    entries = _structured_p_entries(stats)
    entries.extend(_p_entries(json.dumps(stats, ensure_ascii=False)))
    return sorted(set(entries))


def _p_satisfies(claim_op: str, claim_value: float,
                 stats_entries: list[tuple[str, float]]) -> bool:
    claim_op = {"≤": "<=", "≥": ">="}.get(claim_op, claim_op)
    for stats_op, stats_value in stats_entries:
        stats_op = {"≤": "<=", "≥": ">="}.get(stats_op, stats_op)
        if claim_op in ("=", "≈"):
            if stats_op in ("=", "≈") and abs(stats_value - claim_value) <= 1e-12:
                return True
        elif claim_op == "<":
            if stats_op in ("=", "≈") and stats_value < claim_value:
                return True
            if stats_op in ("<", "<=") and stats_value <= claim_value:
                return True
        elif claim_op == "<=":
            if stats_op in ("=", "≈") and stats_value <= claim_value:
                return True
            if stats_op in ("<", "<=") and stats_value <= claim_value:
                return True
        elif claim_op == ">":
            if stats_op in ("=", "≈") and stats_value > claim_value:
                return True
            if stats_op in (">", ">=") and stats_value >= claim_value:
                return True
        elif claim_op == ">=":
            if stats_op in ("=", "≈") and stats_value >= claim_value:
                return True
            if stats_op in (">", ">=") and stats_value >= claim_value:
                return True
    return False


def _panel_text(panel: dict) -> str:
    parts = [str(panel.get("claim") or ""), str(panel.get("title") or "")]
    options = panel.get("options") or {}
    if isinstance(options, dict):
        parts.extend(str(v) for v in options.values() if isinstance(v, (str, int, float)))
    mapping = panel.get("field_mapping") or {}
    if isinstance(mapping, dict):
        for value in mapping.values():
            if isinstance(value, (list, tuple, set)):
                parts.extend(str(x) for x in value)
            else:
                parts.append(str(value))
    return _norm(" ".join(parts))


def _panel_has_rank(panel: dict) -> bool:
    text = _panel_text(panel)
    raw_fields = panel.get("fields") or []
    if isinstance(raw_fields, str):
        raw_fields = [raw_fields]
    fields = " ".join(str(x) for x in raw_fields)
    return any(w in text for w in RANK_WORDS) or "rank" in fields.lower()


def _claim_issues(root: Path, spec: dict, figure_id: str) -> list[str]:
    issues: list[str] = []
    claim = _norm(spec.get("claim"))
    stats = spec.get("statistics") or {}
    if not isinstance(stats, dict):
        issues.append(f"{figure_id}: statistics 必须是对象")
        stats = {}
    raw_panels = spec.get("panels")
    if raw_panels is None:
        panels = []
    elif not isinstance(raw_panels, list):
        issues.append(f"{figure_id}: panels 必须是数组")
        panels = []
    else:
        panels = [p for p in raw_panels if isinstance(p, dict)]
        if len(panels) != len(raw_panels):
            issues.append(f"{figure_id}: panels 里有非对象项")
    if not claim:
        issues.append(f"{figure_id}: claim 为空")
        return issues
    if not panels:
        issues.append(f"{figure_id}: 没有 panel —— 图 spec 至少要有一个可渲染面板")
    else:
        panel_ids = [str(p.get("id") or "").strip() for p in panels]
        if any(not pid for pid in panel_ids):
            issues.append(f"{figure_id}: panel id 不能为空")
        if len(set(panel_ids)) != len(panel_ids):
            issues.append(f"{figure_id}: panel id 重复：{panel_ids}")

    # p-values: one claim must not mix scopes

    claim_entries: list[tuple[str, float]] = []
    for text in [claim] + [_panel_text(p) for p in panels]:
        claim_entries.extend(_p_entries(text))
    claim_ps = {value for _, value in claim_entries}
    stats_entries = _stats_p_entries(stats)
    stats_ps = {value for _, value in stats_entries}
    if claim_entries:
        if not stats_entries:
            issues.append(
                f"{figure_id}: claim/面板写了 p 值 {sorted(claim_ps)}，但 statistics "
                "里没有登记；把检验名与 p 值写进 statistics.test，或删掉 claim 里的 p")
        else:
            missing = [(op, value) for op, value in claim_entries
                       if not _p_satisfies(op, value, stats_entries)]
            if missing:
                pretty = "、".join(f"p{op}{value:g}" for op, value in missing)
                issues.append(
                    f"{figure_id}: claim/面板的 p 值 {pretty} 不在 statistics 的 p 值 "
                    f"{sorted(stats_ps)} 里；同一 claim 不能混用两个口径")
            if len(claim_ps) > 1 and len(stats_ps) == 1:
                issues.append(
                    f"{figure_id}: claim 出现 {len(claim_ps)} 个不同 p 值，但 statistics "
                    "只登记一个；把每个 p 的作用域写清或统一到一个口径")

    # unit: multi-panel granularity

    unit = _norm(stats.get("unit"))
    panel_units = stats.get("panel_units")
    if not unit and panels:
        issues.append(f"{figure_id}: statistics.unit 为空；至少写清每根条/每个点的单位")
    if panel_units is None and "panel_units" in unit.lower():
        issues.append(f"{figure_id}: statistics.unit 指向 panel_units，但 panel_units 不存在")
    if panel_units is not None:
        if not isinstance(panel_units, dict):
            issues.append(f"{figure_id}: statistics.panel_units 必须是 {{panel_id: unit}}")
        else:
            panel_ids = {str(p.get("id")) for p in panels}
            missing = sorted(panel_ids - {str(k) for k in panel_units})
            extra = sorted({str(k) for k in panel_units} - panel_ids)
            if missing:
                issues.append(f"{figure_id}: statistics.panel_units 缺面板 {missing}")
            if extra:
                issues.append(f"{figure_id}: statistics.panel_units 有未知面板 {extra}")
            for key, value in panel_units.items():
                if not _norm(value):
                    issues.append(f"{figure_id}: panel_units[{key}] 为空")
    elif len(panels) > 1 and unit:
        unit_lower = unit.lower()
        scopes = [w for w in EXCLUSIVE_SCOPES
                  if w in unit or w in unit_lower]
        if len(scopes) == 1:
            issues.append(
                f"{figure_id}: 多面板 spec 的 statistics.unit 只写了一个粒度 `{scopes[0]}`；"
                "用 statistics.panel_units 分面板写，或在 unit 里写清每个面板的粒度")

    # rank wording: π rank vs delivered AggRank

    rank_texts = [claim] + [_panel_text(p) for p in panels]
    rank_hit = any(any(w in text for w in RANK_WORDS) for text in rank_texts) or \
        any(_panel_has_rank(p) for p in panels)
    if rank_hit:
        all_text = " ".join(rank_texts)
        if not any(q in all_text for q in RANK_QUALIFIERS):
            issues.append(
                f"{figure_id}: claim/面板写了「第 1 名/名次」，但没说明是 π 名次还是交付 "
                "AggRank 名次；至少在一个 claim 或轴标题里加限定")

    # the same claim must be in the lock

    lock_path = root / "figures" / f"{figure_id}.lock.json"
    lock = _load(lock_path, None)
    if isinstance(lock, dict) and lock.get("claim"):
        if _norm(lock.get("claim")) != claim:
            issues.append(
                f"{figure_id}: spec.claim 与 figures/{figure_id}.lock.json 的 claim 不一致；"
                "重签 lock 前先统一 claim")
    return issues


def _contract(root: Path) -> dict:
    return _load(root / "config" / "figure_contract.json", {}) or {}


def _claims_index(root: Path) -> dict[str, dict]:
    doc = _load(root / "reports" / "CLAIMS.json", {}) or {}
    out = {}
    for claim in doc.get("claims") or []:
        if isinstance(claim, dict) and str(claim.get("claim_id") or "").strip():
            out[str(claim["claim_id"])] = claim
    return out


def _manifest_issues(root: Path, entry: dict, figure_id: str) -> list[str]:
    """Validate the ④-owned manifest before ⑦ chooses a visual encoding."""
    issues: list[str] = []
    contract = _contract(root)
    shapes = set(contract.get("evidence_shapes") or [])
    roles_allowed = set(contract.get("roles") or [])

    claims = entry.get("claims")
    if not isinstance(claims, list) or not claims:
        issues.append(f"{figure_id}: claims 必须是非空数组（claim_id 列表）")
        claims = []
    else:
        claims = [str(x) for x in claims]
        known = _claims_index(root)
        if known:
            missing = sorted(set(claims) - set(known))
            if missing:
                issues.append(f"{figure_id}: claims 引用了 CLAIMS.json 里没有的 id {missing}")

        claim_text = " ".join(str((known.get(cid) or {}).get("statement") or "")
                              for cid in claims)
        stats_entries = _stats_p_entries(entry.get("statistics") or {})
        claim_entries = _p_entries(claim_text)
        if claim_entries:
            if not stats_entries:
                issues.append(
                    f"{figure_id}: claim 写了 p 值，但 statistics 里没有登记")
            else:
                missing = [(op, value) for op, value in claim_entries
                           if not _p_satisfies(op, value, stats_entries)]
                if missing:
                    pretty = "、".join(f"p{op}{value:g}" for op, value in missing)
                    issues.append(f"{figure_id}: claim 的 p 值 {pretty} 不在 statistics 里")

    data_fields = set((((entry.get("data") or {}).get("fields") or {})).keys())
    fields_meta = entry.get("fields")
    if not isinstance(fields_meta, dict) or not fields_meta:
        issues.append(f"{figure_id}: fields 必须是对象（字段 -> unit/shape/roles）")
        fields_meta = {}
    for name, meta in fields_meta.items():
        if not isinstance(meta, dict):
            issues.append(f"{figure_id}: fields[{name}] 必须是对象")
            continue
        missing = sorted({"unit", "shape", "roles"} - set(meta))
        if missing:
            issues.append(f"{figure_id}: fields[{name}] 缺 {missing}")
        roles = meta.get("roles")
        if not isinstance(roles, list) or not roles:
            issues.append(f"{figure_id}: fields[{name}].roles 必须是非空数组")
        elif roles_allowed:
            bad = sorted(set(str(r) for r in roles) - roles_allowed)
            if bad:
                issues.append(f"{figure_id}: fields[{name}] 含未知角色 {bad}")
    missing_fields = sorted(data_fields - set(fields_meta))
    if missing_fields:
        issues.append(f"{figure_id}: bundle 字段没有 fields 元数据 {missing_fields}")

    structures = entry.get("structures")
    if not isinstance(structures, list) or not structures:
        issues.append(f"{figure_id}: structures 必须是非空数组（数据是什么结构）")
        structures = []
    for index, structure in enumerate(structures):
        if not isinstance(structure, dict):
            issues.append(f"{figure_id}: structures[{index}] 必须是对象")
            continue
        kind = str(structure.get("kind") or "")
        if shapes and kind not in shapes:
            issues.append(f"{figure_id}: structures[{index}].kind={kind!r} 不在 shape 词表")
        for key, value in structure.items():
            if key == "kind" or key in {"level", "label", "note", "threshold"}:
                continue
            names = value if isinstance(value, list) else [value]
            missing = sorted(str(v) for v in names if str(v) not in data_fields)
            if missing:
                issues.append(
                    f"{figure_id}: structures[{index}].{key} 引用了 bundle 里没有的字段 {missing}")
    issues.extend(role_issues(figure_id, structures, fields_meta))

    stats = entry.get("statistics") or {}
    if not isinstance(stats, dict):
        issues.append(f"{figure_id}: statistics 必须是对象")
    elif not _norm(stats.get("unit")):
        issues.append(f"{figure_id}: statistics.unit 为空；至少写清单位口径")
    return issues


def _claim_ref_issues(root: Path, figures: dict) -> list[str]:
    """A claim's evidence_refs must resolve inside the named bundle.

    This is the reverse direction of the manifest's own ``claims`` list: if a
    claim says bundle X is its evidence, X must register that claim, and the
    referenced structure/fields must exist.
    """
    issues: list[str] = []
    for cid, claim in _claims_index(root).items():
        refs = claim.get("evidence_refs")
        if not isinstance(refs, list):
            continue
        for index, ref in enumerate(refs):
            if not isinstance(ref, dict):
                continue
            bundle = str(ref.get("bundle") or "").strip()
            if not bundle or bundle.startswith("derived/"):
                # 派生视图由 ⑥ 的 derived_manifest 管，不在 DATA_MANIFEST 里。
                continue
            entry = figures.get(bundle)
            if not isinstance(entry, dict):
                issues.append(
                    f"{cid}: evidence_refs[{index}] 指向不存在的 bundle {bundle!r}")
                continue
            raw_claims = entry.get("claims")
            entry_claims = {str(x) for x in raw_claims} if isinstance(raw_claims, list) else set()
            if cid not in entry_claims:
                issues.append(
                    f"{cid}: evidence_refs 指向 {bundle}，但 "
                    f"DATA_MANIFEST[{bundle}].claims 没登记它")
            structure = str(ref.get("structure") or "").strip()
            structures = [s for s in (entry.get("structures") or [])
                          if isinstance(s, dict)]
            if structure and structure not in {str(s.get("kind") or "")
                                              for s in structures}:
                issues.append(
                    f"{cid}: evidence_refs[{index}].structure={structure!r} "
                    f"在 {bundle} 的 structures 里不存在")
            fields = ref.get("fields")
            if not isinstance(fields, dict):
                continue
            data_fields = set((((entry.get("data") or {}).get("fields"))
                               or entry.get("fields") or {}).keys())
            for key, value in fields.items():
                names = value if isinstance(value, list) else [value]
                missing = sorted(str(name) for name in names
                                 if isinstance(name, str) and name not in data_fields)
                if missing:
                    issues.append(
                        f"{cid}: evidence_refs[{index}].fields.{key} 指向 "
                        f"{bundle} 里没有的字段 {missing}")
            if structure:
                issues.extend(role_issues(
                    cid, [{"kind": structure, **fields}], entry.get("fields") or {}))
    return issues


def check_manifest(root: Path) -> dict:
    root = root.resolve()
    path = root / "figures" / "DATA_MANIFEST.json"
    data = _load(path, None)
    if not isinstance(data, dict):
        return {"status": "FAIL", "issues": [f"{path.as_posix()} 不可读"], "checked": 0,
                "figures": []}
    figures = data.get("figures") if isinstance(data.get("figures"), dict) else {}
    issues = []
    for cid, claim in _claims_index(root).items():
        issues.extend(f"{cid}: {message}" for message in
                      event_issues(claim) + evidence_set_issues(claim))
    if data.get("schema_version") != 2:
        issues.append(f"{path.as_posix()}: schema_version 必须是 2")
    for fid, entry in sorted(figures.items()):
        if not isinstance(entry, dict):
            issues.append(f"{fid}: manifest 条目必须是对象")
            continue
        issues.extend(_manifest_issues(root, entry, str(fid)))
    issues.extend(_claim_ref_issues(root, figures))
    if not figures:
        issues.append("DATA_MANIFEST.json 里没有图；④ 还没有交图数据层")
    return {"status": "FAIL" if issues else "PASS", "issues": issues,
            "checked": len(figures), "figures": sorted(figures)}


def check(root: Path, *, stage: str = "code") -> dict:
    root = root.resolve()
    if stage in ("code", "audit") and (root / "figures" / "DATA_MANIFEST.json").is_file():
        return check_manifest(root)
    issues: list[str] = []
    specs = []
    for path in sorted((root / "figures" / "spec").glob("*.json")):
        spec = _load(path, None)
        if not isinstance(spec, dict):
            fid = path.stem
            specs.append(fid)
            issues.append(f"{fid}: spec 不是对象（应为 JSON object）")
            continue
        fid = str(spec.get("figure_id") or path.stem)
        specs.append(fid)
        if spec.get("source") == "figure_map":
            # ⑦'s director spec: claims/roles are checked by director.gate,
            # not by ④'s manifest claim contract.
            continue
        issues.extend(_claim_issues(root, spec, fid))
    if not specs:
        issues.append("figures/spec/ 下没有 spec，figures/DATA_MANIFEST.json 也没有；"
                      "④ 还没有交图数据层")
    return {"status": "FAIL" if issues else "PASS", "issues": issues,
            "checked": len(specs), "specs": specs}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check figure spec claim/statistics consistency")
    ap.add_argument("--root", default=str(ROOT_DEFAULT))
    ap.add_argument("--stage", default="code",
                    choices=("code", "audit", "figreview"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = check(Path(args.root), stage=args.stage)
    except Exception as exc:            # noqa: BLE001 - a crash must stay a FAIL
        result = {"status": "FAIL",
                  "issues": [f"check_spec_claims 运行失败："
                             f"{type(exc).__name__}: {exc}"],
                  "checked": 0, "specs": []}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"图 spec claim/statistics 检查：{result['status']}"
              f"（{result['checked']} 张）")
        for issue in result.get("issues") or []:
            print(f"  FAIL {issue}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
