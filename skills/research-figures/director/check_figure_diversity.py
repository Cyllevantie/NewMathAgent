# -*- coding: utf-8 -*-
"""Check claim-type coverage and family dominance, without recipe quotas.

Two rules:

* every claim type that appears in CLAIMS.json has at least one panel in one of
  its preferred families (shape-aware); otherwise ``diversity_exception`` must
  say why in VISUAL_REVIEW.md;
* a single family above 60% of the main-figure panels, with at least three
  claim types in the paper, needs ``why_dominant`` in VISUAL_REVIEW.md.
"""
from __future__ import annotations

import json
from pathlib import Path

try:
    from check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        Report,
        check_schema_version,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        preferred_families,
        run,
    )
    from custom_panels import family_of as custom_family
except ModuleNotFoundError:  # 以 director.check_figure_diversity 方式导入时
    from director.check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        Report,
        check_schema_version,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        preferred_families,
        run,
    )
    from director.custom_panels import family_of as custom_family


def _atlas_family() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "atlas" / "taxonomy.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return {str(row.get("index")): str(row.get("family"))
            for row in (data.get("figures") or []) if isinstance(row, dict)}


def _review_text(map_path: Path | None) -> str:
    if map_path is None:
        return ""
    path = Path(map_path).parent / "VISUAL_REVIEW.md"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def check(args, report: Report) -> None:
    claims_doc = load_input(
        input_path(args.claims, DEFAULT_CLAIMS_PATH), report,
        "CLAIMS.json", "--claims", required=True, default=DEFAULT_CLAIMS_PATH,
    )
    if claims_doc is None:
        return
    check_schema_version(claims_doc, report, "claims")
    map_path = input_path(args.map_path, DEFAULT_MAP_PATH)
    map_doc = load_input(map_path, report, "figure_map.json", "--map",
                         required=True, default=DEFAULT_MAP_PATH)
    if map_doc is None:
        return
    check_schema_version(map_doc, report, "figure_map")

    claims = {str(c.get("claim_id")): c
              for c in (claims_doc.get("claims") or [])
              if isinstance(c, dict) and c.get("claim_id")}
    families = _atlas_family()
    review = _review_text(map_path)
    exception = "diversity_exception" in review

    family_by_claim: dict[str, set[str]] = {cid: set() for cid in claims}
    main_families: list[str] = []
    panels = 0
    for index, figure in enumerate(map_doc.get("figures") or []):
        if not isinstance(figure, dict):
            continue
        level = figure.get("figure_level")
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            atlas = str(panel.get("atlas") or "")
            families_in_panel = families.get(atlas, "") or custom_family(atlas)
            if not families_in_panel:
                continue
            panels += 1
            cid = str(panel.get("claim_id") or "")
            if cid in family_by_claim:
                family_by_claim[cid].add(families_in_panel)
            if level == "main":
                main_families.append(families_in_panel)

    # Standalone geometry/mechanism figures are rendered by 7Route-diagram,
    # not as panels; they still count as the claim's visual family.
    for item in map_doc.get("standalone_figures") or []:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("primary_claim") or "")
        family = str(item.get("family") or "")
        if cid in family_by_claim and family:
            family_by_claim[cid].add(family)

    for cid, claim in claims.items():
        preferred = preferred_families(str(claim.get("claim_type") or ""),
                                       str(claim.get("evidence_shape") or ""))
        if not preferred:
            report.issue("claim_family_mapping_missing", cid,
                         f"{claim.get('claim_type')}/{claim.get('evidence_shape')} "
                         "没有首发家族")
            continue
        if not (family_by_claim.get(cid, set()) & set(preferred)):
            message = (f"claim {cid} 的类型 {claim.get('claim_type')}/"
                       f"{claim.get('evidence_shape')} 没有面板落在首发家族 "
                       f"{preferred}；换一个池内面板，或在 VISUAL_REVIEW.md 写 "
                       "diversity_exception 说明为什么")
            if exception:
                report.advisory("claim_type_uncovered", cid, message)
            else:
                report.issue("claim_type_uncovered", cid, message)

    counts = {"claims": len(claims), "panels": panels,
              "claim_types": len({str(c.get("claim_type")) for c in claims.values()})}
    if main_families:
        top = max(set(main_families), key=main_families.count)
        share = main_families.count(top) / len(main_families)
        counts["dominant_family"] = top
        counts["dominant_share"] = round(share, 3)
        if share > 0.6 and counts["claim_types"] >= 3 and "why_dominant" not in review:
            report.issue(
                "family_dominant", "figure_map",
                f"主图面板有 {share:.0%} 属于 {top} 家族，且全篇 ≥3 类 claim；"
                "在 VISUAL_REVIEW.md 写 why_dominant 说明为什么不是视觉单一")
    report.counts.update(counts)


if __name__ == "__main__":
    raise SystemExit(run("figure_diversity", check))
