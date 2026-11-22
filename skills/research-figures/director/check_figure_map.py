# -*- coding: utf-8 -*-
"""检查 figure_map.json 的结构与 claim 覆盖。

对应 PHASE1C_CONTRACT.md 的 reports/figure_map.json 规则：
每 claim 恰好一张 primary 图、面板 claim_id 存在、main 图恰好一个 hero、
role 取自枚举、每面板有 why、absorbed_bundles 可核对。
"""
from __future__ import annotations

try:
    from check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        FIGURE_LEVELS,
        PANEL_ROLES,
        Report,
        atlas_indexes,
        check_schema_version,
        claim_where,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        run,
    )
    from bind_panel import (atlas_manifest, required_fields, field_roles as atlas_field_roles,
                            option_bindings as atlas_option_bindings)
    from custom_panels import (family_of as custom_family,
                               is_custom, is_literal,
                               field_roles as custom_field_roles,
                               option_bindings as custom_option_bindings,
                               required_fields as custom_required)
except ModuleNotFoundError:  # 以 director.check_figure_map 方式导入时
    from director.check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        FIGURE_LEVELS,
        PANEL_ROLES,
        Report,
        atlas_indexes,
        check_schema_version,
        claim_where,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        run,
    )
    from director.bind_panel import (atlas_manifest, required_fields, field_roles as atlas_field_roles,
                                     option_bindings as atlas_option_bindings)
    from director.custom_panels import (family_of as custom_family,
                                        is_custom, is_literal,
                                        field_roles as custom_field_roles,
                                        option_bindings as custom_option_bindings,
                                        required_fields as custom_required)

import json
from pathlib import Path

from lib.visualization.provenance import check_literals

OPTIONAL_TEMPLATE_FIELDS = {"labels", "style", "threshold", "level", "annotations",
                            "reference", "bands", "markers", "xlabel",
                            "ylabel", "zlabel", "note"}


def _claims_index(claims_doc: dict | None, report: Report) -> dict[str, dict]:
    if claims_doc is None:
        return {}
    raw_claims = claims_doc.get("claims")
    if not isinstance(raw_claims, list):
        report.issue("claims_not_list", "claims", "claims 必须是数组")
        return {}
    index: dict[str, dict] = {}
    for position, claim in enumerate(raw_claims):
        if not isinstance(claim, dict):
            continue
        cid = claim.get("claim_id")
        if is_text(cid) and cid not in index:
            index[cid] = claim
    return index


def _pool_index(map_path: Path | None) -> dict[str, set[str]]:
    """claim_id -> atlases listed in reports/panel_candidates.json."""
    if map_path is None:
        return {}
    path = Path(map_path).parent / "panel_candidates.json"
    data = _load_json(path)
    out: dict[str, set[str]] = {}
    for claim in (data or {}).get("claims") or []:
        if not isinstance(claim, dict):
            continue
        cid = str(claim.get("claim_id") or "")
        if not cid:
            continue
        out[cid] = {str(item.get("atlas")) for item in (claim.get("candidates") or [])
                    if isinstance(item, dict) and item.get("atlas")}
    return out


def _manifest_doc(map_path: Path | None) -> dict:
    if map_path is None:
        return {}
    path = Path(map_path).parent.parent / "figures" / "DATA_MANIFEST.json"
    return _load_json(path) or {}


def _atlas_family() -> dict[str, str]:
    path = Path(__file__).resolve().parents[1] / "atlas" / "taxonomy.json"
    data = _load_json(path) or {}
    return {str(row.get("index")): str(row.get("family"))
            for row in (data.get("figures") or []) if isinstance(row, dict)}


def _load_json(path: Path) -> dict | None:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _field_names(value) -> list[str]:
    """Collect bundle field names from a field_map value; literals are not fields."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        if "literal" in value:
            return []
        out = []
        for key, item in value.items():
            if key in {"literal", "label", "reason", "form"}:
                continue
            out.extend(_field_names(item))
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            out.extend(_field_names(item))
        return out
    return []


def _check_binding(panel: dict, figure: dict, where: str, *,
                   pool: dict[str, set[str]], manifest: dict,
                   project_root: Path, report: Report, counts: dict) -> None:
    atlas = str(panel.get("atlas") or "")
    claim_id = str(panel.get("claim_id") or "")
    allowed = pool.get(claim_id)
    if allowed is not None and atlas and atlas not in allowed:
        if is_text(panel.get("off_pool_reason")):
            report.advisory("panel_off_pool", where,
                            f"atlas {atlas!r} 不在 claim {claim_id!r} 的候选池；"
                            "已写 off_pool_reason")
        elif panel.get("role") == "hero" and figure.get("figure_level") == "main":
            report.issue("panel_off_pool", where,
                         f"hero 的 atlas {atlas!r} 不在 claim {claim_id!r} 的候选池；"
                         "换池内模板，或在面板写 off_pool_reason")
        else:
            report.advisory("panel_off_pool", where,
                            f"atlas {atlas!r} 不在 claim {claim_id!r} 的候选池；"
                            "补 off_pool_reason 说明原因")
    synth = panel.get("synth")
    literal_map = panel.get("field_map") or {}
    metadata = {}
    if not is_custom(atlas):
        for template_root in (project_root, Path(__file__).resolve().parents[3]):
            try:
                metadata = atlas_manifest(template_root, atlas)
                break
            except (KeyError, OSError, ValueError):
                continue
    roles = custom_field_roles(atlas) if is_custom(atlas) else atlas_field_roles(atlas, metadata)
    if isinstance(literal_map, dict):
        for message in check_literals(literal_map, roles, root=project_root):
            report.issue("panel_literal_provenance", where, message)
    for channel in ("options", "kwargs"):
        options = panel.get(channel) or {}
        if not isinstance(options, dict):
            continue
        if is_custom(atlas):
            semantic = custom_option_bindings(atlas, options)
            option_roles = {**roles, "reference": "sourced_constant_or_empirical",
                            "threshold": "constant_or_empirical", "level": "constant_or_empirical"}
        else:
            semantic = atlas_option_bindings(options, metadata)
            option_roles = atlas_field_roles(atlas, metadata)
        for message in check_literals(semantic, option_roles, root=project_root):
            report.issue("panel_literal_provenance", where, f"{channel}: {message}")
    if isinstance(synth, dict) and isinstance(synth.get("ir"), dict):
        from synthesis_ir import check_ir_literals
        ir = synth["ir"]
        for message in check_ir_literals(ir, root=project_root):
            report.issue("panel_literal_provenance", where, message)
        expected = "custom:" + str(ir.get("id") or "")
        if atlas != expected:
            report.issue("panel_synth_atlas_mismatch", where,
                         f"atlas {atlas!r} 与 IR id 对应的 {expected!r} 不一致")
        if not isinstance(ir.get("bindings"), dict) or not ir["bindings"]:
            report.issue("panel_synth_bindings_missing", where,
                         "synth.ir.bindings 不能为空")
        if not isinstance(ir.get("mark"), dict):
            report.issue("panel_synth_mark_missing", where,
                         "synth.ir.mark 必填")
        chosen = str(panel.get("bundle") or synth.get("bundle")
                     or ir.get("bundle") or "")
        bundles = [str(x) for x in (figure.get("absorbed_bundles") or [])]
        if chosen and bundles and chosen not in bundles:
            report.issue("panel_bundle_not_absorbed", where,
                         f"panel.bundle={chosen!r} 不在 absorbed_bundles {bundles} 里")
        counts["panels_with_synth"] = counts.get("panels_with_synth", 0) + 1
        return
    if str(atlas).startswith("custom:synth:"):
        report.issue("panel_synth_missing", where,
                     "custom:synth 面板必须带 synth.ir")
        return
    if is_custom(atlas) and is_literal(atlas):
        scene = panel.get("scene")
        if not isinstance(scene, dict) or not scene.get("objects"):
            report.issue("panel_scene_missing", where,
                         f"{atlas} 面板需要非空 scene.objects")
        counts["panels_with_scene"] = counts.get("panels_with_scene", 0) + 1
        return
    field_map = panel.get("field_map")
    if not isinstance(field_map, dict) or not field_map:
        report.issue("panel_field_map_missing", where,
                     "field_map 必填：键是模板字段名，值是 bundle 字段名")
        return
    if not atlas:
        return
    try:
        if is_custom(atlas):
            manifest_fields = custom_required(atlas)
        else:
            manifest_fields = required_fields(atlas_manifest(project_root, atlas))
    except (KeyError, OSError, ValueError):
        manifest_fields = None
        report.advisory("panel_atlas_manifest_missing", where,
                        f"读不到 atlas {atlas!r} 的 manifest，跳过 field_map 覆盖检查")
    if manifest_fields is not None:
        missing = [name for name in manifest_fields
                   if name not in field_map and name not in OPTIONAL_TEMPLATE_FIELDS]
        if missing:
            report.issue("panel_field_map_incomplete", where,
                         f"field_map 缺模板 {atlas} 的必填字段 {missing}")
            return
    bundles = [str(x) for x in (figure.get("absorbed_bundles") or [])]
    chosen = str(panel.get("bundle") or "")
    if chosen and bundles and chosen not in bundles:
        report.issue("panel_bundle_not_absorbed", where,
                     f"panel.bundle={chosen!r} 不在 absorbed_bundles {bundles} 里")
        return
    entries = (manifest.get("figures") or {}) if isinstance(manifest, dict) else {}
    if not chosen:
        if len(bundles) == 1:
            chosen = bundles[0]
        else:
            names = [name for value in field_map.values()
                     for name in _field_names(value)]
            matches = []
            for bundle in bundles:
                entry = entries.get(bundle) or {}
                data_fields = set((entry.get("data") or {}).get("fields") or {})
                if all(name in data_fields for name in names):
                    matches.append(bundle)
            if len(matches) == 1:
                chosen = matches[0]
            elif matches:
                report.issue("panel_bundle_ambiguous", where,
                             f"字段可同时来自 {matches}；写 panel.bundle 指定")
                return
    if not chosen:
        report.advisory("panel_bundle_unresolved", where,
                        "无法从 absorbed_bundles 唯一确定 bundle；写 panel.bundle")
        return
    if str(chosen).startswith("derived/"):
        derived_path = Path(project_root) / "figures" / "derived_manifest.json"
        derived = _load_json(derived_path) or {}
        derived_entry = (derived.get("entries") or {}).get(
            str(chosen).split("/", 1)[-1]) or {}
        data_fields = set(derived_entry.get("fields") or [])
    else:
        entry = entries.get(chosen) or {}
        data_fields = set((entry.get("data") or {}).get("fields") or {})
    for key, value in field_map.items():
        for name in _field_names(value):
            if name not in data_fields:
                report.issue("panel_field_unknown", where,
                             f"field_map.{key} 引用的 {name!r} 不在 bundle {chosen} 里")
    counts["panels_with_field_map"] += 1


def _check_alternatives(figure: dict, where: str, report: Report, counts: dict,
                        families: dict[str, str]) -> None:
    if figure.get("figure_level") != "main":
        return
    alternatives = figure.get("alternatives")
    if not isinstance(alternatives, list) or len(alternatives) < 2:
        if not is_text(figure.get("single_encoding_reason")):
            report.issue("alternatives_missing", where,
                         "主图至少记录 2 个不同家族的 atlas 候选 + 淘汰理由；"
                         "只有一个合理编码时写 single_encoding_reason")
        return
    seen = set()
    for index, alt in enumerate(alternatives):
        if not isinstance(alt, dict):
            report.issue("alternative_invalid", where,
                         f"alternatives[{index}] 必须是对象")
            continue
        atlas = str(alt.get("atlas") or "")
        if not atlas:
            report.issue("alternative_atlas_missing", where,
                         f"alternatives[{index}] 缺 atlas")
        else:
            seen.add(families.get(atlas) or custom_family(atlas) or atlas)
        if not is_text(alt.get("reason")) and not is_text(alt.get("why")):
            report.issue("alternative_reason_missing", where,
                         f"alternatives[{index}] 缺淘汰理由（reason/why）")
    if len(seen) < 2:
        report.issue("alternatives_same_family", where,
                     f"alternatives 只覆盖 {sorted(seen)}；至少要有两个不同家族")
    counts["main_figures_with_alternatives"] += 1


def _check_panel(panel, figure, fig_index: int, panel_index: int, *,
                 claims: dict[str, dict], atlas_ids: set[str] | None,
                 seen_panel_ids: dict[str, int], counts: dict,
                 report: Report) -> str | None:
    where = panel_where(fig_index, figure, panel_index, panel)
    if not isinstance(panel, dict):
        report.issue("panel_not_object", where, "panel 必须是 JSON object")
        return None

    counts["panels"] += 1
    panel_id = panel.get("panel_id")
    if not is_text(panel_id):
        report.issue("panel_id_missing", where, "panel_id 必须是非空字符串")
    elif panel_id in seen_panel_ids:
        report.issue(
            "panel_id_duplicate", where,
            f"panel_id {panel_id!r} 在本图重复（首次在 panels[{seen_panel_ids[panel_id]}]）",
        )
    else:
        seen_panel_ids[panel_id] = panel_index

    role = panel.get("role")
    if isinstance(role, (list, tuple)):
        report.issue("panel_role_not_scalar", where,
                     "role 必须是单个值；一个面板只能有一个 role")
    elif not is_text(role):
        report.issue("panel_role_missing", where,
                     f"role 必须是 {'|'.join(PANEL_ROLES)} 之一")
    elif role not in PANEL_ROLES:
        report.issue("panel_role_invalid", where,
                     f"role {role!r} 不在 {'|'.join(PANEL_ROLES)} 中")
    else:
        counts["role_counts"][role] += 1

    claim_id = panel.get("claim_id")
    if not is_text(claim_id):
        report.issue("panel_claim_id_missing", where, "panel 必须写 claim_id")
    elif claims and claim_id not in claims:
        report.issue("panel_claim_unknown", where,
                     f"claim_id {claim_id!r} 不在 CLAIMS.json 中", claim_id=claim_id)

    atlas = panel.get("atlas")
    if not is_text(atlas):
        report.issue("panel_atlas_missing", where, "panel 必须写 atlas（如 D01）")
    else:
        counts["by_atlas"][atlas] = counts["by_atlas"].get(atlas, 0) + 1
        if atlas_ids is not None and atlas not in atlas_ids and not is_custom(atlas):
            report.advisory("panel_atlas_unknown", where,
                            f"atlas {atlas!r} 不在 atlas/panel_registry.json 的 index 中")

    fields = panel.get("fields")
    if "fields" not in panel:
        report.advisory("panel_fields_missing", where,
                        "fields 缺失；证据键会变成空字段，难以和别的面板区分")
    elif not isinstance(fields, list):
        report.issue("panel_fields_not_list", where, "fields 必须是数组")
    else:
        for field_index, field in enumerate(fields):
            if not is_text(field):
                report.issue("panel_field_invalid", where,
                             f"fields[{field_index}] 必须是非空字符串")

    if not is_text(panel.get("why")):
        report.issue("panel_why_missing", where,
                     "why 必填：说明这个编码为什么能支撑该 claim")
        counts["panels_missing_why"] += 1

    return claim_id if is_text(claim_id) else None


def check(args, report: Report) -> None:
    claims_doc = load_input(
        input_path(args.claims, DEFAULT_CLAIMS_PATH), report,
        "CLAIMS.json", "--claims", required=False, default=DEFAULT_CLAIMS_PATH,
    )
    if claims_doc is not None:
        check_schema_version(claims_doc, report, "claims")
    else:
        report.advisory("claims_not_provided", "figure_map",
                        "没有 claims 文件；跳过 claim 存在性与唯一主图检查")

    map_path = input_path(args.map_path, DEFAULT_MAP_PATH)
    map_doc = load_input(
        map_path, report,
        "figure_map.json", "--map", required=True, default=DEFAULT_MAP_PATH,
    )
    if map_doc is None:
        return
    check_schema_version(map_doc, report, "figure_map")

    claims = _claims_index(claims_doc, report)
    atlas_ids = atlas_indexes()
    pool = _pool_index(map_path)
    manifest = _manifest_doc(map_path)
    project_root = Path(map_path).parent.parent if map_path else Path(".")
    atlas_families = _atlas_family()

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
        "panels_missing_why": 0,
        "hero_panels": 0,
        "panels_with_field_map": 0,
        "panels_with_synth": 0,
        "main_figures_with_alternatives": 0,
        "role_counts": {role: 0 for role in PANEL_ROLES},
        "by_atlas": {},
    }
    seen_figure_ids: dict[str, int] = {}
    primary_counts: dict[str, int] = {}
    primary_figures: dict[str, list[str]] = {}
    supporting_ids: set[str] = set()
    bundle_figures: dict[str, list[str]] = {}

    for fig_index, figure in enumerate(raw_figures):
        where = figure_where(fig_index, figure)
        if not isinstance(figure, dict):
            report.issue("figure_not_object", where, "figure 必须是 JSON object")
            continue

        figure_id = figure.get("figure_id")
        if not is_text(figure_id):
            report.issue("figure_id_missing", where, "figure_id 必须是非空字符串")
            figure_id = None
        elif figure_id in seen_figure_ids:
            report.issue(
                "figure_id_duplicate", where,
                f"figure_id {figure_id!r} 重复（首次在 figures[{seen_figure_ids[figure_id]}]）",
            )
        else:
            seen_figure_ids[figure_id] = fig_index
        display_id = figure_id or f"figures[{fig_index}]"
        from lib.visualization.explanation import validate as validate_explanation
        for message in validate_explanation(figure, project_root):
            report.issue("explanation_contract", where, message)

        level = figure.get("figure_level")
        if not is_text(level):
            report.issue("figure_level_missing", where,
                         f"figure_level 必须是 {'|'.join(FIGURE_LEVELS)} 之一")
        elif level not in FIGURE_LEVELS:
            report.issue("figure_level_invalid", where,
                         f"figure_level {level!r} 不在 {'|'.join(FIGURE_LEVELS)} 中")
        elif level == "main":
            counts["main_figures"] += 1
        else:
            counts["support_figures"] += 1

        primary = figure.get("primary_claim")
        if isinstance(primary, (list, tuple)):
            report.issue("primary_claim_not_single", where,
                         "primary_claim 只能是单个 claim_id；多个主 claim 应拆图")
            primary = None
        elif not is_text(primary):
            report.issue("primary_claim_missing", where, "primary_claim 必须是非空字符串")
            primary = None
        else:
            primary_counts[primary] = primary_counts.get(primary, 0) + 1
            primary_figures.setdefault(primary, []).append(display_id)
            if claims and primary not in claims:
                report.issue("primary_claim_unknown", where,
                             f"primary_claim {primary!r} 不在 CLAIMS.json 中",
                             claim_id=primary)

        section = figure.get("section")
        if "section" not in figure:
            report.advisory("figure_section_missing", where,
                            "section 缺失；无法和 claim.section 对账")
        elif not is_text(section):
            report.issue("figure_section_invalid", where, "section 必须是非空字符串")
        elif claims and primary in claims:
            claim_section = claims[primary].get("section")
            if is_text(claim_section) and claim_section != section:
                report.advisory(
                    "figure_section_mismatch", where,
                    f"图的 section={section!r}，primary claim 的 section={claim_section!r}",
                )

        raw_supporting = figure.get("supporting_claim_ids", [])
        supporting: list[str] = []
        if raw_supporting is None:
            raw_supporting = []
        if not isinstance(raw_supporting, list):
            report.issue("supporting_claim_ids_not_list", where,
                         "supporting_claim_ids 必须是数组")
            raw_supporting = []
        seen_supporting: set[str] = set()
        for support_index, claim_id in enumerate(raw_supporting):
            if not is_text(claim_id):
                report.issue("supporting_claim_invalid", where,
                             f"supporting_claim_ids[{support_index}] 必须是非空字符串")
                continue
            if claim_id == primary:
                report.issue("supporting_equals_primary", where,
                             f"claim {claim_id!r} 同时是 primary 和 supporting")
            if claim_id in seen_supporting:
                report.advisory("supporting_claim_duplicate", where,
                                f"supporting_claim_ids 里 {claim_id!r} 重复")
                continue
            seen_supporting.add(claim_id)
            supporting.append(claim_id)
            supporting_ids.add(claim_id)
            if claims and claim_id not in claims:
                report.issue("supporting_claim_unknown", where,
                             f"supporting claim {claim_id!r} 不在 CLAIMS.json 中",
                             claim_id=claim_id)

        raw_panels = figure.get("panels")
        panels: list = []
        if not isinstance(raw_panels, list):
            report.issue("panels_not_list", where, "panels 必须是数组")
        elif not raw_panels:
            report.issue("panels_empty", where, "一张图至少要有一个面板")
        else:
            panels = raw_panels

        panel_claims: list[tuple[str, str]] = []
        seen_panel_ids: dict[str, int] = {}
        for panel_index, panel in enumerate(panels):
            claim_id = _check_panel(
                panel, figure, fig_index, panel_index,
                claims=claims, atlas_ids=atlas_ids,
                seen_panel_ids=seen_panel_ids, counts=counts, report=report,
            )
            if isinstance(panel, dict):
                _check_binding(
                    panel, figure, panel_where(fig_index, figure, panel_index, panel),
                    pool=pool, manifest=manifest, project_root=project_root,
                    report=report, counts=counts)
            if claim_id is not None:
                panel_claims.append((panel_where(fig_index, figure, panel_index, panel), claim_id))

        if panels:
            hero_panels = [
                (panel_index, panel)
                for panel_index, panel in enumerate(panels)
                if isinstance(panel, dict) and panel.get("role") == "hero"
            ]
            counts["hero_panels"] += len(hero_panels)
            if level == "main" and len(hero_panels) != 1:
                report.issue(
                    "main_hero_count", where,
                    f"main 图必须恰好一个 hero，实际有 {len(hero_panels)} 个",
                )
            elif level == "support" and len(hero_panels) > 1:
                report.advisory("support_multiple_heroes", where,
                                f"support 图可以有零个 hero，但这里有 {len(hero_panels)} 个")
            if is_text(primary):
                for panel_index, panel in hero_panels:
                    if panel.get("claim_id") != primary:
                        report.advisory(
                            "hero_claim_not_primary",
                            panel_where(fig_index, figure, panel_index, panel),
                            f"hero 面板的 claim_id={panel.get('claim_id')!r}，图的 primary_claim={primary!r}",
                        )

        declared = {primary} if is_text(primary) else set()
        declared.update(supporting)
        panel_claim_ids = {claim_id for _, claim_id in panel_claims}
        for claim_id in supporting:
            if claim_id not in panel_claim_ids:
                report.advisory("supporting_claim_without_panel", where,
                                f"supporting claim {claim_id!r} 没有对应面板；图并未承载它")
        for panel_location, claim_id in panel_claims:
            if claim_id not in declared:
                report.advisory("panel_claim_undeclared", panel_location,
                                f"面板 claim {claim_id!r} 既不是 primary_claim 也不在 supporting_claim_ids")

        _check_alternatives(figure, where, report, counts, atlas_families)
        if "hero_exception" in figure and not is_text(figure.get("hero_exception")):
            report.issue("hero_exception_empty", where,
                         "hero_exception 必须写明为什么最大面板不是该 claim 的首发家族")

        raw_bundles = figure.get("absorbed_bundles", [])
        if raw_bundles is None:
            raw_bundles = []
        if not isinstance(raw_bundles, list):
            report.issue("absorbed_bundles_not_list", where,
                         "absorbed_bundles 必须是数组")
            raw_bundles = []
        seen_bundles: set[str] = set()
        for bundle_index, bundle in enumerate(raw_bundles):
            if not is_text(bundle):
                report.issue("absorbed_bundle_invalid", where,
                             f"absorbed_bundles[{bundle_index}] 必须是非空字符串")
                continue
            if bundle in seen_bundles:
                report.issue("absorbed_bundle_duplicate_entry", where,
                             f"absorbed_bundles 里 {bundle!r} 重复")
                continue
            seen_bundles.add(bundle)
            bundle_figures.setdefault(bundle, []).append(display_id)

    for claim_id, figure_list in sorted(primary_figures.items()):
        if len(figure_list) > 1:
            report.issue(
                "claim_multiple_primary_figures", "figure_map",
                f"claim {claim_id!r} 被 {len(figure_list)} 张图声明为 primary_claim："
                f"{'、'.join(figure_list)}；每 claim 只能有一个主图",
                claim_id=claim_id, figures=figure_list,
            )

    if claims:
        for claim_id, claim in claims.items():
            # 支撑型 claim 的落点是 supporting_claim_ids，不必再单独开主图；
            # 它是否真的被某个面板承载由 evidence_registry 的 claim_not_carried_by_any_panel 把关。
            if claim_id in primary_counts or claim_id in supporting_ids:
                continue
            position = next(
                (index for index, item in enumerate(claims_doc.get("claims") or [])
                 if isinstance(item, dict) and item.get("claim_id") == claim_id),
                0,
            )
            report.issue(
                "claim_without_primary_figure", claim_where(position, claim),
                f"claim {claim_id!r} 既没有 primary 图，也没有出现在任何图的 supporting_claim_ids；"
                "补一张主图，或把它并入已有主图的 supporting_claim_ids",
                claim_id=claim_id,
            )

    for bundle, figure_list in sorted(bundle_figures.items()):
        if len(figure_list) > 1:
            report.advisory(
                "absorbed_bundle_multiple_figures", "figure_map",
                f"bundle {bundle!r} 被多张图声明 absorbed：{'、'.join(figure_list)}；"
                "确认每张图都完整承载了它",
            )

    counts["claims"] = len(claims)
    counts["claims_with_primary"] = sum(1 for cid in claims if cid in primary_counts)
    counts["claims_without_primary"] = sum(1 for cid in claims if cid not in primary_counts)
    counts["absorbed_bundles"] = len(bundle_figures)
    report.counts.update(counts)


if __name__ == "__main__":
    raise SystemExit(run("figure_map", check))
