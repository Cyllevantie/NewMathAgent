# -*- coding: utf-8 -*-
"""检查每个面板的角色分配。

对应 PHASE1C_CONTRACT.md：role 取自枚举；一个面板只有一个 role；
main 图恰好一个 hero，support 图可以为零个 hero。
"""
from __future__ import annotations

try:
    from check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        FIGURE_LEVELS,
        PANEL_ROLES,
        Report,
        check_schema_version,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        applicable_level,
        applicability_enforced,
        preferred_families,
        run,
    )
    from custom_panels import family_of as custom_family, is_custom
except ModuleNotFoundError:  # 以 director.check_panel_roles 方式导入时
    from director.check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        FIGURE_LEVELS,
        PANEL_ROLES,
        Report,
        check_schema_version,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        applicable_level,
        applicability_enforced,
        preferred_families,
        run,
    )
    from director.custom_panels import family_of as custom_family, is_custom

import json
from pathlib import Path


def _claims_index(claims_doc: dict | None) -> dict[str, dict]:
    if not isinstance(claims_doc, dict):
        return {}
    return {str(claim.get("claim_id")): claim
            for claim in (claims_doc.get("claims") or [])
            if isinstance(claim, dict) and claim.get("claim_id")}


def _atlas_family() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "atlas" / "taxonomy.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return {str(row.get("index")): str(row.get("family"))
            for row in (data.get("figures") or []) if isinstance(row, dict)}


def check(args, report: Report) -> None:
    claims_doc = load_input(
        input_path(args.claims, DEFAULT_CLAIMS_PATH), report,
        "CLAIMS.json", "--claims", required=False, default=DEFAULT_CLAIMS_PATH,
    )
    if claims_doc is not None:
        check_schema_version(claims_doc, report, "claims")
    claims = _claims_index(claims_doc)
    families = _atlas_family()

    map_doc = load_input(
        input_path(args.map_path, DEFAULT_MAP_PATH), report,
        "figure_map.json", "--map", required=True, default=DEFAULT_MAP_PATH,
    )
    if map_doc is None:
        return
    check_schema_version(map_doc, report, "figure_map")

    raw_figures = map_doc.get("figures")
    if not isinstance(raw_figures, list):
        report.issue("figures_not_list", "figure_map", "figures 必须是数组")
        return
    if not raw_figures:
        report.issue("figures_empty", "figure_map", "figures 不能为空")
        return

    counts = {
        "figures": len(raw_figures),
        "main_figures": 0,
        "support_figures": 0,
        "panels": 0,
        "duplicate_panel_ids": 0,
        "invalid_roles": 0,
        "role_counts": {role: 0 for role in PANEL_ROLES},
        "main_figures_with_one_hero": 0,
        "support_figures_without_hero": 0,
    }

    for fig_index, figure in enumerate(raw_figures):
        where = figure_where(fig_index, figure)
        if not isinstance(figure, dict):
            report.issue("figure_not_object", where, "figure 必须是 JSON object")
            continue

        level = figure.get("figure_level")
        if not is_text(level):
            report.issue("figure_level_missing", where,
                         f"figure_level 必须是 {'|'.join(FIGURE_LEVELS)} 之一")
            level = None
        elif level not in FIGURE_LEVELS:
            report.issue("figure_level_invalid", where,
                         f"figure_level {level!r} 不在 {'|'.join(FIGURE_LEVELS)} 中")
            level = None
        elif level == "main":
            counts["main_figures"] += 1
        else:
            counts["support_figures"] += 1

        raw_panels = figure.get("panels")
        if not isinstance(raw_panels, list):
            report.issue("panels_not_list", where, "panels 必须是数组")
            continue
        if not raw_panels:
            report.issue("panels_empty", where, "一张图至少要有一个面板")
            continue

        seen_panel_ids: dict[str, int] = {}
        hero_panels: list[tuple[int, dict]] = []
        hero_count = 0

        for panel_index, panel in enumerate(raw_panels):
            panel_location = panel_where(fig_index, figure, panel_index, panel)
            if not isinstance(panel, dict):
                report.issue("panel_not_object", panel_location,
                             "panel 必须是 JSON object")
                continue
            counts["panels"] += 1

            panel_id = panel.get("panel_id")
            if not is_text(panel_id):
                report.issue("panel_id_missing", panel_location,
                             "panel_id 必须是非空字符串")
            elif panel_id in seen_panel_ids:
                counts["duplicate_panel_ids"] += 1
                report.issue(
                    "panel_id_duplicate", panel_location,
                    f"panel_id {panel_id!r} 在本图重复（首次在 panels[{seen_panel_ids[panel_id]}]）",
                )
            else:
                seen_panel_ids[panel_id] = panel_index

            role = panel.get("role")
            if isinstance(role, (list, tuple)):
                counts["invalid_roles"] += 1
                report.issue("panel_role_not_scalar", panel_location,
                             "role 必须是单个值；一个面板只能有一个 role")
            elif not is_text(role):
                counts["invalid_roles"] += 1
                report.issue("panel_role_missing", panel_location,
                             f"role 必须是 {'|'.join(PANEL_ROLES)} 之一")
            elif role not in PANEL_ROLES:
                counts["invalid_roles"] += 1
                report.issue("panel_role_invalid", panel_location,
                             f"role {role!r} 不在 {'|'.join(PANEL_ROLES)} 中")
            else:
                counts["role_counts"][role] += 1
                if role == "hero":
                    hero_count += 1
                    hero_panels.append((panel_index, panel))

        if level == "main":
            if hero_count == 1:
                counts["main_figures_with_one_hero"] += 1
            else:
                report.issue(
                    "main_hero_count", where,
                    f"main 图必须恰好一个 hero，实际有 {hero_count} 个",
                )
        elif level == "support":
            if hero_count == 0:
                counts["support_figures_without_hero"] += 1
            elif hero_count > 1:
                report.advisory(
                    "support_multiple_heroes", where,
                    f"support 图可以有零个 hero，但这里有 {hero_count} 个",
                )

        primary = figure.get("primary_claim")
        if is_text(primary):
            for panel_index, panel in hero_panels:
                claim_id = panel.get("claim_id")
                if is_text(claim_id) and claim_id != primary:
                    report.advisory(
                        "hero_claim_not_primary",
                        panel_where(fig_index, figure, panel_index, panel),
                        f"hero 面板的 claim_id={claim_id!r}，图的 primary_claim={primary!r}",
                    )
                claim = claims.get(primary) or {}
                preferred = preferred_families(
                    str(claim.get("claim_type") or ""),
                    str(claim.get("evidence_shape") or ""))
                atlas = str(panel.get("atlas") or "")
                family = families.get(atlas, "") or custom_family(atlas)
                if (level == "main" and preferred and family
                        and family not in preferred
                        and not is_text(figure.get("hero_exception"))):
                    report.issue(
                        "hero_family_mismatch",
                        panel_where(fig_index, figure, panel_index, panel),
                        f"hero 的 atlas {panel.get('atlas')!r} 属于 {family} 家族，"
                        f"不在 {claim.get('claim_type')}/{claim.get('evidence_shape')} "
                        f"的首发家族 {preferred}；写 hero_exception 说明为什么")
                if applicability_enforced():
                    claim_type = str(claim.get("claim_type") or "")
                    atlas = str(panel.get("atlas") or "")
                    rank = ("hero" if is_custom(atlas)
                            else applicable_level(atlas, claim_type))
                    if rank != "hero":
                        message = (
                            f"hero 的 atlas {panel.get('atlas')!r} 对 "
                            f"{claim_type}/{claim.get('evidence_shape')} 的适用性是 "
                            f"{rank or '未标注'}，不能单独承载主结论；换一个 "
                            f"hero 模板，或写 hero_exception 说明为什么")
                        if is_text(figure.get("hero_exception")):
                            report.advisory("hero_template_mismatch",
                                            panel_where(fig_index, figure,
                                                        panel_index, panel),
                                            message)
                        else:
                            report.issue("hero_template_mismatch",
                                         panel_where(fig_index, figure,
                                                     panel_index, panel),
                                         message)

    report.counts.update(counts)


if __name__ == "__main__":
    raise SystemExit(run("panel_roles", check))
