# -*- coding: utf-8 -*-
"""检查全篇证据登记。

对应 PHASE1C_CONTRACT.md：
- 任何两个面板不能共用同一个 (claim_id, atlas, fields) 证据键；
- absorbed_bundles 只有在 bundle 内每条 claim 都被本图面板承载时才允许声明；
- 没有被任何面板承载的 claim 不能被 absorbed_bundles 掩盖。
"""
from __future__ import annotations

try:
    from check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        Report,
        check_schema_version,
        claim_where,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        run,
    )
except ModuleNotFoundError:  # 以 director.check_evidence_registry 方式导入时
    from director.check_common import (
        DEFAULT_CLAIMS_PATH,
        DEFAULT_MAP_PATH,
        Report,
        check_schema_version,
        claim_where,
        figure_where,
        input_path,
        is_text,
        load_input,
        panel_where,
        run,
    )


def _claims_list(claims_doc: dict | None, report: Report) -> list:
    if claims_doc is None:
        return []
    raw_claims = claims_doc.get("claims")
    if not isinstance(raw_claims, list):
        report.issue("claims_not_list", "claims", "claims 必须是数组")
        return []
    return raw_claims


def _build_bundle_map(claims_doc: dict | None, claims: list, report: Report) -> dict[str, list[str]]:
    """bundle 的来源有两处：顶层 claims.bundles，和每条 claim 的 bundle/bundles 字段。"""
    mapping: dict[str, list[str]] = {}
    if claims_doc is None:
        return mapping

    if "bundles" in claims_doc:
        raw_bundles = claims_doc.get("bundles")
        if not isinstance(raw_bundles, dict):
            report.issue("bundles_not_object", "claims",
                         "bundles 必须是 {bundle: [claim_id, ...]} 对象")
        else:
            for bundle, claim_ids in raw_bundles.items():
                bundle_location = f"claims.bundles[{bundle}]"
                if not is_text(bundle):
                    report.issue("bundle_name_invalid", "claims.bundles",
                                 "bundle 名必须是非空字符串")
                    continue
                if not isinstance(claim_ids, list):
                    report.issue("bundle_claims_not_list", bundle_location,
                                 "bundle 的 claim 列表必须是数组")
                    continue
                bucket = mapping.setdefault(bundle, [])
                for index, claim_id in enumerate(claim_ids):
                    if not is_text(claim_id):
                        report.issue("bundle_claim_invalid", bundle_location,
                                     f"claim_ids[{index}] 必须是非空字符串")
                    else:
                        bucket.append(claim_id)

    for claim_index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        claim_id = claim.get("claim_id")
        if not is_text(claim_id):
            continue
        where = claim_where(claim_index, claim)
        names: list[str] = []
        if "bundle" in claim:
            bundle = claim.get("bundle")
            if is_text(bundle):
                names.append(bundle)
            elif bundle is not None:
                report.issue("claim_bundle_invalid", where, "bundle 必须是字符串")
        if "bundles" in claim:
            bundles = claim.get("bundles")
            if isinstance(bundles, list):
                for index, bundle in enumerate(bundles):
                    if is_text(bundle):
                        names.append(bundle)
                    else:
                        report.issue("claim_bundles_invalid_item", where,
                                     f"bundles[{index}] 必须是非空字符串")
            elif bundles is not None:
                report.issue("claim_bundles_not_list", where, "bundles 必须是数组")
        for name in names:
            mapping.setdefault(name, []).append(claim_id)

    for name, claim_ids in list(mapping.items()):
        mapping[name] = list(dict.fromkeys(claim_ids))
    return mapping


def check(args, report: Report) -> None:
    claims_doc = load_input(
        input_path(args.claims, DEFAULT_CLAIMS_PATH), report,
        "CLAIMS.json", "--claims", required=False, default=DEFAULT_CLAIMS_PATH,
    )
    if claims_doc is not None:
        check_schema_version(claims_doc, report, "claims")

    map_doc = load_input(
        input_path(args.map_path, DEFAULT_MAP_PATH), report,
        "figure_map.json", "--map", required=True, default=DEFAULT_MAP_PATH,
    )
    if map_doc is None:
        return
    check_schema_version(map_doc, report, "figure_map")

    claims = _claims_list(claims_doc, report)
    known_claim_ids = {
        claim["claim_id"]
        for claim in claims
        if isinstance(claim, dict) and is_text(claim.get("claim_id"))
    }
    bundle_map = _build_bundle_map(claims_doc, claims, report)
    bundle_data_present = bool(bundle_map) or (
        isinstance(claims_doc, dict)
        and ("bundles" in claims_doc
             or any(isinstance(claim, dict)
                    and ("bundle" in claim or "bundles" in claim)
                    for claim in claims))
    )

    for bundle, claim_ids in sorted(bundle_map.items()):
        if not claim_ids:
            report.advisory("bundle_empty", f"claims.bundles[{bundle}]",
                            "bundle 没有 claim；不要把它声明为 absorbed")
            continue
        unknown = [claim_id for claim_id in claim_ids if claim_id not in known_claim_ids]
        if unknown:
            report.issue("bundle_unknown_claim", f"claims.bundles[{bundle}]",
                         f"bundle {bundle!r} 引用了 CLAIMS.json 里不存在的 claim："
                         f"{'、'.join(unknown)}", claim_ids=unknown)

    raw_figures = map_doc.get("figures")
    if not isinstance(raw_figures, list):
        report.issue("figures_not_list", "figure_map", "figures 必须是数组")
        return
    if not raw_figures:
        report.issue("figures_empty", "figure_map", "figures 不能为空")
        return

    entries: list[dict] = []
    figure_records: list[dict] = []
    by_atlas: dict[str, int] = {}

    for fig_index, figure in enumerate(raw_figures):
        where = figure_where(fig_index, figure)
        if not isinstance(figure, dict):
            report.issue("figure_not_object", where, "figure 必须是 JSON object")
            continue

        figure_id = figure.get("figure_id")
        display_id = figure_id if is_text(figure_id) else f"figures[{fig_index}]"
        raw_panels = figure.get("panels")
        if not isinstance(raw_panels, list):
            report.issue("panels_not_list", where, "panels 必须是数组")
            raw_panels = []

        record = {
            "id": display_id,
            "where": where,
            "figure": figure,
            "claim_ids": set(),
            "declared": set(),
            "absorbed": [],
        }
        primary = figure.get("primary_claim")
        if is_text(primary):
            record["declared"].add(primary)
        supporting = figure.get("supporting_claim_ids")
        if isinstance(supporting, list):
            record["declared"].update(item for item in supporting if is_text(item))

        for panel_index, panel in enumerate(raw_panels):
            if not isinstance(panel, dict):
                continue
            panel_id = panel.get("panel_id")
            claim_id = panel.get("claim_id")
            atlas = panel.get("atlas")
            raw_fields = panel.get("fields")
            fields = [field for field in raw_fields if is_text(field)] \
                if isinstance(raw_fields, list) else []
            fields_key = tuple(sorted(set(fields)))

            if is_text(claim_id):
                record["claim_ids"].add(claim_id)
            if is_text(atlas):
                by_atlas[atlas] = by_atlas.get(atlas, 0) + 1

            entries.append({
                "where": panel_where(fig_index, figure, panel_index, panel),
                "figure_id": display_id,
                "panel_id": panel_id if is_text(panel_id) else f"panels[{panel_index}]",
                "claim_id": claim_id if is_text(claim_id) else None,
                "atlas": atlas if is_text(atlas) else None,
                "fields": fields,
                "fields_key": fields_key,
            })
        figure_records.append(record)

    by_key: dict[tuple, list[dict]] = {}
    incomplete = 0
    for entry in entries:
        if entry["claim_id"] is None or entry["atlas"] is None:
            incomplete += 1
            continue
        key = (entry["claim_id"], entry["atlas"], entry["fields_key"])
        by_key.setdefault(key, []).append(entry)

    duplicate_keys = 0
    duplicate_panels = 0
    for key, group in sorted(by_key.items(), key=lambda item: (item[0][0], item[0][1], item[0][2])):
        if len(group) < 2:
            continue
        duplicate_keys += 1
        duplicate_panels += len(group) - 1
        locations = "、".join(
            f"{entry['figure_id']}/{entry['panel_id']}" for entry in group
        )
        report.issue(
            "duplicate_evidence_key", group[0]["where"],
            f"(claim_id, atlas, fields) = ({key[0]!r}, {key[1]!r}, {list(key[2])!r}) "
            f"被 {len(group)} 个面板共用：{locations}；同一证据键只能出现一次",
            claim_id=key[0], atlas=key[1], fields=list(key[2]),
        )

    absorbed_figures: dict[str, list[str]] = {}
    for record in figure_records:
        figure = record["figure"]
        raw_absorbed = figure.get("absorbed_bundles", [])
        if raw_absorbed is None:
            raw_absorbed = []
        if not isinstance(raw_absorbed, list):
            report.issue("absorbed_bundles_not_list", record["where"],
                         "absorbed_bundles 必须是数组")
            raw_absorbed = []

        seen: set[str] = set()
        for index, bundle in enumerate(raw_absorbed):
            if not is_text(bundle):
                report.issue("absorbed_bundle_invalid", record["where"],
                             f"absorbed_bundles[{index}] 必须是非空字符串")
                continue
            if bundle in seen:
                report.advisory("absorbed_bundle_repeated", record["where"],
                                f"absorbed_bundles 里 {bundle!r} 重复")
                continue
            seen.add(bundle)
            record["absorbed"].append(bundle)
            absorbed_figures.setdefault(bundle, []).append(record["id"])

            if str(bundle).startswith("derived/"):
                continue
            if bundle not in bundle_map:
                if claims_doc is None or not bundle_data_present:
                    report.advisory(
                        "absorbed_bundle_unverifiable", record["where"],
                        f"没有 bundle → claim 映射，无法核对 {bundle!r} 是否被本图完整承载；"
                        "在 CLAIMS.json 写 bundles 或 claim.bundle",
                    )
                else:
                    report.issue(
                        "absorbed_bundle_unknown", record["where"],
                        f"absorbed_bundles 里的 {bundle!r} 不在 claims.bundles / claim.bundle 中；"
                        "无法证明该 bundle 的 claim 全部被本图覆盖",
                    )
                continue

            bundle_claim_ids = bundle_map[bundle]
            if not bundle_claim_ids:
                continue
            missing = [claim_id for claim_id in bundle_claim_ids
                       if claim_id not in record["claim_ids"]]
            if missing:
                report.issue(
                    "absorbed_bundle_uncovered_claims", record["where"],
                    f"图 {record['id']!r} 声明 absorbed_bundles 含 {bundle!r}，"
                    f"但面板没有承载 claim：{'、'.join(missing)}；"
                    "absorbed_bundles 不能掩盖未覆盖的 claim",
                    bundle=bundle, claim_ids=missing,
                )
            undeclared = [claim_id for claim_id in bundle_claim_ids
                          if claim_id in record["claim_ids"]
                          and claim_id not in record["declared"]]
            if undeclared:
                report.advisory(
                    "bundle_claim_not_declared", record["where"],
                    f"bundle {bundle!r} 的 claim {'、'.join(undeclared)} 在本图有面板，"
                    "但既不是 primary_claim 也不在 supporting_claim_ids",
                )

    for bundle, figure_ids in sorted(absorbed_figures.items()):
        if len(figure_ids) > 1:
            report.advisory(
                "absorbed_bundle_multiple_figures", "figure_map",
                f"bundle {bundle!r} 被多张图声明 absorbed：{'、'.join(figure_ids)}；"
                "确认每张图都完整承载了它",
            )

    carried_claim_ids: set[str] = set()
    for record in figure_records:
        carried_claim_ids.update(record["claim_ids"])
    # Geometry/mechanism figures rendered outside the panel pipeline keep their
    # claim in the delivery manifest; figure_map declares them here so claim
    # coverage and diversity see them without inventing a fake panel.
    for item in map_doc.get("standalone_figures") or []:
        if not isinstance(item, dict):
            continue
        primary = item.get("primary_claim")
        if is_text(primary):
            carried_claim_ids.add(primary)
        for claim_id in item.get("supporting_claim_ids") or []:
            if is_text(claim_id):
                carried_claim_ids.add(claim_id)
    uncovered_claims = [
        claim["claim_id"] for claim in claims
        if isinstance(claim, dict) and is_text(claim.get("claim_id"))
        and claim["claim_id"] not in carried_claim_ids
    ]
    for claim_index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        claim_id = claim.get("claim_id")
        if is_text(claim_id) and claim_id not in carried_claim_ids:
            report.issue(
                "claim_not_carried_by_any_panel", claim_where(claim_index, claim),
                f"claim {claim_id!r} 没有出现在任何面板；absorbed_bundles 不能把它算作已覆盖",
                claim_id=claim_id,
            )

    report.counts.update({
        "figures": len(raw_figures),
        "panels": len(entries),
        "evidence_keys": len(by_key),
        "duplicate_keys": duplicate_keys,
        "duplicate_panels": duplicate_panels,
        "incomplete_keys": incomplete,
        "claims": len(known_claim_ids),
        "claims_carried": len(carried_claim_ids & known_claim_ids),
        "claims_uncovered": len(uncovered_claims),
        "bundles_known": len(bundle_map),
        "bundles_absorbed": len(absorbed_figures),
        "by_atlas": dict(sorted(by_atlas.items())),
    })


if __name__ == "__main__":
    raise SystemExit(run("evidence_registry", check))
