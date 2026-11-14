# -*- coding: utf-8 -*-
"""Soft visual-repetition report (never a hard FAIL).

Counts atlas families, individual templates and layout signatures across the
figure map.  Repeating a family, a template or a layout is allowed when the
figure map (or VISUAL_REVIEW.md) says why.  When ``panel_candidates.json`` is
available, a repeated template also lists the unused in-pool alternatives of
the claims that picked it.  This script only reports; the hard duplicate check
is ``check_evidence_registry.py``.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from custom_panels import family_of as custom_family
except ModuleNotFoundError:
    from director.custom_panels import family_of as custom_family

HERE = Path(__file__).resolve().parent
TAXONOMY = HERE.parent / "atlas" / "taxonomy.json"


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


def _taxonomy() -> tuple[list[str], dict, dict[str, str]]:
    try:
        data = json.loads(TAXONOMY.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return [], {}, {}
    order = [str(item) for item in (data.get("family_order") or [])]
    meta = data.get("families") if isinstance(data.get("families"), dict) else {}
    family_of = {str(f.get("index")): str(f.get("family") or "")
                 for f in (data.get("figures") or []) if isinstance(f, dict)}
    return order, meta, family_of


def check(map_doc: dict, plan_doc: dict | None = None,
          claims_doc: dict | None = None,
          candidates_doc: dict | None = None) -> dict:
    family_order, family_meta, family_of = _taxonomy()
    claim_type = {}
    if isinstance(claims_doc, dict):
        claim_type = {str(c.get("claim_id")): str(c.get("claim_type") or "")
                      for c in (claims_doc.get("claims") or [])
                      if isinstance(c, dict) and c.get("claim_id")}
    type_family: dict[str, dict[str, int]] = {}
    families: dict[str, list[str]] = {}
    family_panels = {family: 0 for family in family_order}
    family_types = {family: set() for family in family_order}
    field_figures: set[str] = set()
    all_types: set[str] = set()
    atlas_uses: dict[str, int] = {}
    atlas_figures: dict[str, list[str]] = {}
    used_by_claim: dict[str, set[str]] = {}
    layouts: dict[str, list[str]] = {}
    figures = [f for f in map_doc.get("figures") or [] if isinstance(f, dict)]
    for figure in figures:
        fid = str(figure.get("figure_id") or "")
        if not fid:
            continue
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            atlas = str(panel.get("atlas") or "")
            cid = str(panel.get("claim_id") or "")
            family = family_of.get(atlas, "") or custom_family(atlas)
            if family:
                families.setdefault(family, []).append(fid)
                family_panels[family] = family_panels.get(family, 0) + 1
                family_types.setdefault(family, set()).add(atlas)
                ctype = claim_type.get(cid, "")
                if ctype:
                    row = type_family.setdefault(ctype, {})
                    row[family] = row.get(family, 0) + 1
                if family == "field3d":
                    field_figures.add(fid)
            if atlas:
                all_types.add(atlas)
                atlas_uses[atlas] = atlas_uses.get(atlas, 0) + 1
                atlas_figures.setdefault(atlas, []).append(fid)
                if cid:
                    used_by_claim.setdefault(cid, set()).add(atlas)
    if plan_doc:
        for figure in plan_doc.get("figures") or []:
            if not isinstance(figure, dict):
                continue
            fid = str(figure.get("figure_id") or "")
            sig = str(figure.get("layout_signature") or "").strip()
            if fid and sig:
                layouts.setdefault(sig, []).append(fid)

    advisories: list[str] = []
    counts = {"families": {}, "layouts": 0, "repeated_layouts": 0}
    for family, fids in sorted(families.items()):
        unique = sorted(set(fids))
        counts["families"][family] = len(unique)
        if len(unique) > 1:
            missing = [fid for fid in unique
                       if not _has_reason(map_doc, fid)]
            advisories.append(
                f"视觉家族 {family} 出现在 {len(unique)} 张图：{', '.join(unique)}"
                + (f"；{', '.join(missing)} 没写 why_repeated" if missing else ""))
    order = family_order or sorted(families)
    unused = [family for family in order if not family_types.get(family)]
    for family in unused:
        meta = family_meta.get(family) or {}
        label = meta.get("label") or family
        total = meta.get("count") or 0
        advisories.append(
            f"视觉家族 {label}（{family}）未使用（{total} 型）；"
            "先看 atlas/FAMILIES.md 的 when/avoid，数据支持就补面板，"
            "否则在 VISUAL_REVIEW 写未用理由")
    # A repeated template is a missed pool alternative, not a contract error:
    # only report it, and only point at the candidates that were available.
    repeated_atlas = {atlas: uses for atlas, uses in atlas_uses.items()
                      if uses > 1}
    pool_unused: dict[str, list[str]] = {}
    if isinstance(candidates_doc, dict):
        for claim in candidates_doc.get("claims") or []:
            if not isinstance(claim, dict):
                continue
            cid = str(claim.get("claim_id") or "")
            pool = [str(item.get("atlas") or "")
                    for item in (claim.get("candidates") or [])
                    if isinstance(item, dict) and item.get("atlas")]
            unused = [atlas for atlas in pool
                      if atlas not in used_by_claim.get(cid, set())]
            if cid and unused:
                pool_unused[cid] = unused
    for atlas, uses in sorted(repeated_atlas.items()):
        fids = sorted(set(atlas_figures.get(atlas, [])))
        missing = [fid for fid in fids if not _has_reason(map_doc, fid)]
        hint = ""
        rows = [f"{cid}→{', '.join(unused[:3])}"
                for cid, unused in pool_unused.items()
                if atlas in used_by_claim.get(cid, set())]
        if rows:
            hint = "；池内未用备选：" + "，".join(rows[:3])
        advisories.append(
            f"模板 {atlas} 用了 {uses} 次（{', '.join(fids)}）"
            + (f"；{', '.join(missing)} 没写 why_repeated" if missing else "")
            + hint)
    counts["atlas_types"] = len(all_types)
    counts["atlas_uses"] = dict(sorted(atlas_uses.items()))
    counts["repeated_atlas"] = sorted(repeated_atlas)
    counts["unused_pool"] = {cid: len(unused)
                             for cid, unused in sorted(pool_unused.items())}
    counts["family_panels"] = {family: family_panels.get(family, 0)
                               for family in order}
    counts["family_types"] = {family: sorted(family_types.get(family, set()))
                              for family in order}
    counts["unused_families"] = unused
    counts["claim_type_family"] = type_family
    field_list = sorted(field_figures)
    counts["field_figures"] = field_list
    if len(field_list) > 2:
        advisories.append(
            f"field3d 出现在 {len(field_list)} 张图：{', '.join(field_list)}；"
            "混排预算为 2 张，先检查能否用剖面/分布/相图替代，"
            "确认保留时在 VISUAL_REVIEW 写 why")
    for sig, fids in layouts.items():
        unique = sorted(set(fids))
        if len(unique) <= 1:
            continue
        counts["repeated_layouts"] += 1
        missing = [fid for fid in unique
                   if not _has_layout_exception(plan_doc, fid)]
        advisories.append(
            f"布局签名重复：{', '.join(unique)}"
            + (f"；{', '.join(missing)} 没写 layout_exception" if missing else ""))
    counts["layouts"] = len(layouts)
    return {"checker": "check_visual_repetition", "issues": [],
            "advisories": advisories, "counts": counts, "ok": True}


def _has_reason(map_doc: dict, fid: str) -> bool:
    for figure in map_doc.get("figures") or []:
        if isinstance(figure, dict) and str(figure.get("figure_id")) == fid:
            return bool(str(figure.get("why_repeated") or "").strip())
    return False


def _has_layout_exception(plan_doc: dict | None, fid: str) -> bool:
    if not plan_doc:
        return False
    for figure in plan_doc.get("figures") or []:
        if isinstance(figure, dict) and str(figure.get("figure_id")) == fid:
            return bool(str(figure.get("layout_exception") or "").strip())
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True, dest="map_path")
    ap.add_argument("--plan")
    ap.add_argument("--claims")
    ap.add_argument("--candidates")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    try:
        plan_doc = _load(Path(args.plan)) if args.plan else None
        claims_path = Path(args.claims) if args.claims else (
            Path(args.map_path).parent / "CLAIMS.json")
        claims_doc = _load(claims_path) if claims_path.is_file() else None
        candidates_path = Path(args.candidates) if args.candidates else (
            Path(args.map_path).parent / "panel_candidates.json")
        candidates_doc = (_load(candidates_path)
                          if candidates_path.is_file() else None)
        result = check(_load(Path(args.map_path)), plan_doc, claims_doc,
                       candidates_doc)
    except (OSError, ValueError) as exc:
        result = {"checker": "check_visual_repetition", "issues": [str(exc)],
                  "advisories": [], "counts": {}, "ok": False}
    text = json.dumps(result, ensure_ascii=True, indent=2, default=str)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
