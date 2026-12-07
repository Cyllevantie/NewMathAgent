#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Generate structure-aware atlas candidates for each claim.

Inputs are ④'s facts (``CLAIMS.json`` v2 + ``DATA_MANIFEST.json`` v2), the
atlas catalog and ``config/figure_contract.json``.  For each claim the
generator:

1. resolves the evidence references to available roles and structure kinds;
2. in the default ``pool_mode="intent"``, tags the claim by purpose
   (event/front/profile/paired/sensitivity/convergence/composition/...),
   tags each template from its name/when/description/primitives, and scores
   the overlap with applicability as a prior rather than a gate;
3. asks ``adapt_panel.assess`` how the template can fit the available fields
   (``bind`` / ``degrade`` / ``derive`` / ``synthesize``); only ``blocked``
   leaves the pool;
4. scores survivors by purpose overlap, applicability level, adaptation cost,
   ``when`` keyword hits, family rank and weight.

``pool_mode="applicability"`` keeps the old per-template claim-type filter;
``pool_mode="family"`` keeps the old family-table filter.

The result is a candidate pool, not a figure_map: the director/AI may pick any
candidate in the pool and must record why it rejected the alternatives.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from bind_panel import binder_kind  # noqa: E402
from check_common import applicable_level, preferred_families  # noqa: E402
from custom_panels import PRIMITIVES as CUSTOM_PRIMITIVES, infer_based_on as custom_infer_based_on  # noqa: E402
import adapt_panel  # noqa: E402
import intent as intent_mod  # noqa: E402
import mechanism_select as mech_mod  # noqa: E402
import synthesis_candidates as synth_mod  # noqa: E402
import recipe_readiness  # noqa: E402
from check_synthesis_print import _check_one as _print_issues  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parents[3]
ATLAS = ROOT / "atlas"
CONTAINER_STRUCTURES = {
    "series": {"series", "event", "grid"},
    "groups": {"distribution", "groups", "ranking", "composition"},
    "features": {"distribution", "paired"},
    "panels": {"groups", "ranking", "composition", "distribution"},
    "values": {"distribution", "groups", "ranking", "composition",
               "response_surface", "series"},
    "data": {"grid", "series", "matrix", "distribution", "response_surface"},
    "points": {"grid", "distribution", "series"},
    "curves": {"series", "grid"},
    "matrix": {"matrix"},
    "rows": {"matrix"},
    "columns": {"matrix"},
    "categories": {"groups", "ranking", "composition"},
}
OPTIONAL_REQUIRED = {"labels", "style", "level", "threshold", "note"}
NAME_ROLE_ALIASES = {
    "z": "value", "field": "value", "values": "value",
    "categories": "category", "groups": "group",
}
# Domain words must come from the claim/atlas text or a per-problem config, never from a hardcoded domain list.
KEYWORDS = (
    "时间", "分布", "区间", "类别", "比较", "敏感性", "相关", "预测",
    "残差", "收敛", "轨迹", "路径", "阈值", "前沿", "矩阵", "网络", "几何",
    "圆柱", "剖面", "误差", "排序", "组成", "比例", "频率", "直方", "箱线",
    "云雨", "山脊", "点图", "柱状", "折线", "热力", "等高线", "相图", "事件",
)


def _load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: 顶层必须是 JSON object")
    return data


_PROFILES_CACHE: dict | None = None


def _profiles() -> dict:
    global _PROFILES_CACHE
    if _PROFILES_CACHE is None:
        path = PROJECT / "config" / "template_profiles.json"
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        _PROFILES_CACHE = data.get("profiles") or {}
    return _PROFILES_CACHE


def _catalog(project: Path = PROJECT) -> list[dict]:
    taxonomy = _load(ATLAS / "taxonomy.json")
    registry = _load(ATLAS / "panel_registry.json")
    by_index = {str(entry.get("index")): entry
                for entry in registry.values() if isinstance(entry, dict)}
    rows = []
    for member in taxonomy.get("figures") or []:
        if not isinstance(member, dict):
            continue
        atlas = str(member.get("index") or "")
        entry = by_index.get(atlas) or {}
        medium = str(entry.get("medium") or "")
        if medium not in ("panel", "subfigure", "figure"):
            continue
        manifest = {}
        folder = str(member.get("folder") or "")
        path = ATLAS / folder / "manifest.json"
        if path.is_file():
            try:
                manifest = _load(path)
            except (OSError, ValueError):
                manifest = {}
        rows.append({
            "atlas": atlas,
            "name": str(member.get("name") or entry.get("name") or atlas),
            "folder": folder,
            "family": str(member.get("family") or manifest.get("family") or ""),
            "weight": str(member.get("weight") or manifest.get("weight") or "light"),
            "medium": medium,
            "data_shape": str(manifest.get("data_shape") or ""),
            "description": str(manifest.get("description") or ""),
            "primitives": list(manifest.get("primitives") or []),
            "drawing_mode": list(manifest.get("drawing_mode") or []),
            "required_fields": [str(v).split("[", 1)[0]
                                for v in (manifest.get("required_fields") or [])],
            "optional_fields": [str(v).split("[", 1)[0]
                                for v in (manifest.get("optional_fields") or [])],
            "when": str(member.get("when") or manifest.get("when") or ""),
            "avoid": str(member.get("avoid") or manifest.get("avoid") or ""),
            "kind": binder_kind(project, atlas),
        })
    return rows


def _roles(structures: list[dict], manifest_entry: dict | None) -> set[str]:
    roles = set()
    for name, meta in ((manifest_entry or {}).get("fields") or {}).items():
        if isinstance(meta, dict):
            roles.update(str(r) for r in (meta.get("roles") or []))
    return roles


def _field_values(value) -> set[str]:
    """Flatten ``evidence_refs[].fields`` values; series lists are not hashable."""
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        out: set[str] = set()
        for key, item in value.items():
            if key in {"literal", "label", "reason"}:
                continue
            out |= _field_values(item)
        return out
    if isinstance(value, (list, tuple)):
        out = set()
        for item in value:
            out |= _field_values(item)
        return out
    return set()


def _structure_kinds(refs: list[dict], manifest: dict) -> set[str]:
    kinds = {str(ref.get("structure")) for ref in refs
             if isinstance(ref, dict) and ref.get("structure")}
    # Accept either the full manifest or its ``figures`` mapping: callers
    # differ, and a bundle may declare structures its refs do not repeat.
    figures = manifest.get("figures") if isinstance(manifest, dict) else None
    if not isinstance(figures, dict):
        figures = manifest if isinstance(manifest, dict) else {}
    for ref in refs:
        if not isinstance(ref, dict):
            continue
        entry = figures.get(str(ref.get("bundle") or ""))
        if isinstance(entry, dict):
            kinds.update(str(s.get("kind")) for s in (entry.get("structures") or [])
                         if isinstance(s, dict) and s.get("kind"))
    return kinds


def _bindable(row: dict, roles: set[str], kinds: set[str], fields: set[str],
              series_count: int = 0) -> bool:
    # A template that declares a grid needs a grid-shaped claim.  A response
    # surface is a grid too; a plain series is not, even though its values can
    # be aliased into x/y/z roles.
    shape = str(row.get("data_shape") or "").lower()
    if shape.startswith(("grid", "moving grid")) \
            and not (kinds & {"grid", "response_surface"}):
        return False
    # Paired templates need a paired structure; a plain groups claim is not
    # a before/after pair even when the field names look compatible.
    if "paired" in shape and "paired" not in kinds:
        return False
    # D69's manifest says "only one series -> use a plain line"; enforce it
    # instead of leaving the trap for the director to notice in `avoid`.
    if row.get("atlas") == "D69" and series_count <= 1:
        return False
    for name in row["required_fields"]:
        if name in OPTIONAL_REQUIRED or name in fields:
            continue
        if name in roles or NAME_ROLE_ALIASES.get(name) in roles:
            continue
        allowed = CONTAINER_STRUCTURES.get(name)
        if allowed and (kinds & allowed):
            continue
        return False
    return True


def _claim_group(claim_id: str) -> str:
    return str(claim_id or "").split(".", 1)[0]


def _encoding_key(item: dict) -> str:
    """What the reader sees, not the atlas id.

    A synth copy of D71 still looks like D71, so it keeps the same key;
    only a synth based on another template counts as a new encoding.
    """
    synth = item.get("synth") or {}
    ir = synth.get("ir") if isinstance(synth, dict) else None
    if isinstance(ir, dict):
        return "synth:" + str(ir.get("based_on") or item.get("atlas") or "")
    return str(item.get("atlas") or "")


def _balanced_picks(claims: list[dict]) -> None:
    """Across a question, prefer a different bindable encoding per claim.

    The pick is a suggestion for the director, not a figure_map.  When no
    distinct bindable candidate remains, balanced_pick is empty and the
    reason says to synthesize a new view instead of repeating.
    """
    used: dict[str, set[str]] = {}
    for claim in claims:
        group = _claim_group(str(claim.get("claim_id") or ""))
        used_group = used.setdefault(group, set())
        candidates = claim.get("candidates") or []
        bind = [item for item in candidates
                if (item.get("adapt") or {}).get("mode") == "bind"]
        fresh = [item for item in bind if _encoding_key(item) not in used_group]
        chosen = (max(fresh, key=lambda item: (
            (item.get("readiness") or {}).get("status") == "ready",
            item.get("score", 0), str(item.get("atlas") or "")))
                  if fresh else None)
        if chosen is None:
            synth = [item for item in candidates
                     if isinstance(item.get("synth"), dict)
                     and _encoding_key(item) not in used_group]
            chosen = (max(synth, key=lambda item: (item.get("score", 0),
                                                   str(item.get("atlas") or "")))
                      if synth else None)
        if chosen is None:
            claim["balanced_pick"] = ""
            claim["balanced_reason"] = (
                "no distinct bindable template left in this question; "
                "synthesize a different mark type")
            continue
        claim["balanced_pick"] = str(chosen.get("atlas") or "")
        claim["balanced_reason"] = f"distinct encoding for question {group}"
        used_group.add(_encoding_key(chosen))


def _score(row: dict, claim: dict, families: list[str], intent: str) -> tuple[float, list[str]]:
    score = 0.0
    reasons = []
    if row["family"] in families:
        rank = families.index(row["family"])
        score += (2.0, 1.2, 0.6, 0.2, 0.1)[min(rank, 4)]
        reasons.append(f"family:{row['family']}")
    text = " ".join([str(claim.get("statement") or ""), intent])
    target = " ".join([row["when"], row["data_shape"]])
    hits = [word for word in KEYWORDS if word in text and word in target]
    if hits:
        score += 0.6 * min(len(hits), 4)
        reasons.append("when:" + ",".join(hits[:4]))
    if row["medium"] == "panel":
        score += 0.4
    elif row["medium"] == "subfigure":
        score += 0.2
    score += {"medium": 0.3, "light": 0.0, "heavy": -0.5}.get(row["weight"], 0.0)
    if row["kind"] == "figure":
        score -= 0.3
        reasons.append("figure_only")
    return round(score, 3), reasons


def build(claims_doc: dict, manifest_doc: dict, *, top: int = 3,
          claim_ids: list[str] | None = None, intent: str = "",
          pool_mode: str = "intent",
          used_atlas: dict[str, int] | None = None,
          avoid_atlas: set[str] | None = None,
          diverse: bool = False, workspace: str | Path | None = None) -> dict:
    if top < 1:
        raise ValueError("top 必须 >= 1")
    if pool_mode not in ("family", "applicability", "intent"):
        raise ValueError(f"pool_mode={pool_mode!r} 必须是 family、applicability 或 intent")
    used_atlas = {str(k): int(v) for k, v in (used_atlas or {}).items()}
    avoid_atlas = {str(x) for x in (avoid_atlas or set())}
    used_so_far = dict(used_atlas)
    raw_claims = claims_doc.get("claims")
    if not isinstance(raw_claims, list):
        raise ValueError("CLAIMS.json: claims 必须是数组")
    if not raw_claims:
        raise ValueError("CLAIMS.json: claims 不能为空")
    figures = manifest_doc.get("figures") if isinstance(manifest_doc, dict) else {}
    catalog = _catalog()
    wanted = set(claim_ids or [])
    out = []
    seen = set()
    for index, claim in enumerate(raw_claims):
        if not isinstance(claim, dict):
            raise ValueError(f"claims[{index}] 不是对象")
        cid = str(claim.get("claim_id") or "")
        if not cid:
            raise ValueError(f"claims[{index}] 缺 claim_id")
        if cid in seen:
            raise ValueError(f"claim_id {cid!r} 重复")
        seen.add(cid)
        if wanted and cid not in wanted:
            continue
        claim_type = str(claim.get("claim_type") or "")
        shape = str(claim.get("evidence_shape") or "")
        if not claim_type or not shape:
            raise ValueError(f"{cid}: claim_type 与 evidence_shape 都必填")
        families = preferred_families(claim_type, shape)
        if not families:
            raise ValueError(f"{cid}: {claim_type}/{shape} 没有家族映射")
        refs = [ref for ref in (claim.get("evidence_refs") or [])
                if isinstance(ref, dict)]
        kinds = _structure_kinds(refs, figures)
        roles: set[str] = set()
        fields: set[str] = set()
        for ref in refs:
            entry = (figures or {}).get(str(ref.get("bundle") or ""))
            roles |= _roles([], entry)
            fields |= _field_values(ref.get("fields") or {})
            if isinstance(entry, dict):
                fields |= set((entry.get("fields") or {}).keys())
        series_names = set()
        for ref in refs:
            entry = (figures or {}).get(str(ref.get("bundle") or ""))
            for name, meta in ((entry or {}).get("fields") or {}).items():
                if isinstance(meta, dict) and "series" in (meta.get("roles") or []):
                    series_names.add(str(name))
        series_count = len(series_names) or (1 if "series" in roles else 0)
        sources = recipe_readiness.inputs(workspace, refs, figures or {})
        by_family: dict[str, list[dict]] = {}
        rejected = []
        for row in catalog:
            if row["family"] == "mechanism" \
                    and not mech_mod.is_mechanism_claim(claim):
                rejected.append({"atlas": row["atlas"],
                                 "reason": "mechanism:not_a_mechanism_claim"})
                continue
            level = (applicable_level(row["atlas"], claim_type)
                     if pool_mode in ("applicability", "intent") else "")
            if pool_mode == "applicability" and not level:
                continue
            if pool_mode == "family" and row["family"] not in families:
                continue
            if pool_mode == "intent" and row["medium"] == "figure":
                rejected.append({"atlas": row["atlas"],
                                 "reason": "figure-only：不能作为面板渲染"})
                continue
            direct = None
            available = fields
            if pool_mode == "intent" and row["atlas"] in recipe_readiness.DIRECT_PREDICATES:
                direct = recipe_readiness.candidate(row["atlas"], "bind", "", sources)
                if direct["status"] == "ready":
                    available = fields | direct["bindings"]["field_map"].keys()
            assessment = adapt_panel.assess(
                row["atlas"], row, roles, kinds, available, series_count)
            if pool_mode == "intent":
                if assessment["mode"] == "blocked":
                    rejected.append({
                        "atlas": row["atlas"],
                        "reason": "适配失败：" + "；".join(assessment["reasons"]),
                    })
                    continue
                family_rank = (families.index(row["family"])
                               if row["family"] in families else None)
                score, reasons = intent_mod.score_row(
                    row, claim, figures, level=level,
                    adapt_mode=assessment["mode"], family_rank=family_rank)
                if intent:
                    hint_score, hint_tags = intent_mod.overlap(
                        intent_mod.tags_from_text(intent), intent_mod.template_tags(row))
                    if hint_tags:
                        score = round(score + min(hint_score, 3.0), 3)
                        reasons.append("hint:" + ",".join(hint_tags))
            else:
                if not _bindable(row, roles, kinds, fields, series_count):
                    rejected.append({"atlas": row["atlas"],
                                     "reason": "required_fields 无法满足"})
                    continue
                score, reasons = _score(row, claim, families, intent)
                if level == "hero":
                    score += 0.5
                    reasons.append("applicability:hero")
                elif level == "support":
                    score -= 0.2
                    reasons.append("applicability:support")
            if row["atlas"] in avoid_atlas:
                score -= 3.0
                reasons.append("diversity:avoid")
            else:
                repeats = used_so_far.get(row["atlas"], 0)
                if repeats:
                    score -= min(1.5, 0.6 * repeats)
                    reasons.append(f"diversity:used×{repeats}")
            item = dict(row, score=score, reasons=reasons,
                        applicable=level or "family",
                        adapt=assessment,
                        readiness=direct or adapt_panel.readiness(row["atlas"], assessment, sources),
                        purpose=adapt_panel.purpose(row["atlas"], row))
            by_family.setdefault(row["family"], []).append(item)
        if pool_mode == "intent" and synth_mod.pool_enabled():
            profiles = _profiles()
            for item in synth_mod.candidates_for_claim(
                    claim, figures or {}, preferred_families=families):
                synth = item.get("synth") or {}
                ir = synth.get("ir") if isinstance(synth, dict) else None
                if isinstance(ir, dict):
                    profile = profiles.get(str(synth.get("template") or "")) or {}
                    issues = _print_issues(ir, Path(workspace) if workspace is not None else PROJECT,
                                           profile)
                    if issues:
                        rejected.append({
                            "atlas": item["atlas"],
                            "reason": "print:" + "；".join(issues),
                        })
                        continue
                by_family.setdefault(item["family"], []).append(item)
        # The atlas has no second bindable view for a series-only threshold
        # claim (D29 needs events, D02 needs a grid).  Offer a custom view
        # built from the same studio primitives; the director can still pick
        # D95, but the pool is no longer a single template.
        if claim_type == "threshold_event" and "series" in roles:
            for name, score in (("threshold_timeline", 2.2), ("ecdf", 1.8)):
                meta = CUSTOM_PRIMITIVES[name]
                by_family.setdefault(meta["family"], []).append({
                    "atlas": f"custom:{name}",
                    "name": meta["name"],
                    "family": meta["family"],
                    "weight": meta.get("weight", "light"),
                    "medium": meta.get("medium", "panel"),
                    "data_shape": "series + level",
                    "required_fields": [],
                    "when": meta["when"],
                    "avoid": meta["avoid"],
                    "kind": "custom",
                    "score": score,
                    "reasons": ["custom:threshold_event"],
                    "applicable": "support" if name == "ecdf" else "hero",
                    "purpose": str(meta.get("when") or ""),
                    "adapt": {"mode": "bind", "missing": [], "drop": [],
                              "fallback": "", "reasons": []},
                })
        # 证据图：消融与时间预算只在“类别/分组 + 数值”都可用时才有意义。
        # 上下界阶梯需要 levels/lower/upper，roles 表达不了，留给 director 手写。
        if "values" in roles and ({"categories", "groups"} & roles):
            for claim_types, name, score, shape in (
                    ({"sensitivity", "contrast"}, "ablation", 2.2,
                     "categories + values"),
                    ({"sensitivity"}, "invariance", 2.0,
                     "parameters + values + baseline"),
                    ({"contrast"}, "invariance", 1.8,
                     "parameters + values + baseline"),
                    ({"contrast"}, "contrast2x2", 2.1,
                     "row_labels + col_labels + values"),
                    ({"composition"}, "time_budget", 2.2,
                     "stages + durations")):
                if claim_type not in claim_types:
                    continue
                meta = CUSTOM_PRIMITIVES[name]
                by_family.setdefault(meta["family"], []).append({
                    "atlas": f"custom:{name}",
                    "name": meta["name"],
                    "family": meta["family"],
                    "weight": meta.get("weight", "light"),
                    "medium": meta.get("medium", "panel"),
                    "data_shape": shape,
                    "required_fields": list(meta["required"]),
                    "when": meta["when"],
                    "avoid": meta["avoid"],
                    "kind": "custom",
                    "score": score,
                    "reasons": ["custom:evidence"],
                    "applicable": "hero",
                    "purpose": str(meta.get("when") or ""),
                    "adapt": {"mode": "bind", "missing": [], "drop": [],
                              "fallback": "", "reasons": []},
                })
        # 上下界与通用表不要求 categories/groups，但默认只作 support；
        # 要拿它们做 hero 时，director 在 figure_map 里写 off_pool_reason。
        if "values" in roles:
            for claim_types, name, score, shape in (
                    ({"threshold_event", "convergence"}, "bracket", 1.7,
                     "levels + lower + upper"),
                    ({"sensitivity", "convergence", "composition", "contrast"},
                     "table", 1.4, "columns + rows")):
                if claim_type not in claim_types:
                    continue
                meta = CUSTOM_PRIMITIVES[name]
                by_family.setdefault(meta["family"], []).append({
                    "atlas": f"custom:{name}",
                    "name": meta["name"],
                    "family": meta["family"],
                    "weight": meta.get("weight", "light"),
                    "medium": meta.get("medium", "panel"),
                    "data_shape": shape,
                    "required_fields": list(meta["required"]),
                    "when": meta["when"],
                    "avoid": meta["avoid"],
                    "kind": "custom",
                    "score": score,
                    "reasons": ["custom:evidence"],
                    "applicable": "support",
                    "purpose": str(meta.get("when") or ""),
                    "adapt": {"mode": "bind", "missing": [], "drop": [],
                              "fallback": "", "reasons": []},
                })
        candidates = []
        portfolio = list(families)
        if pool_mode in ("applicability", "intent"):
            portfolio += sorted(set(by_family) - set(families))
        # Intent mode keeps more per family: the point is to let an
        # adaptation-capable template (D66 in field3d, D62 in line) survive
        # the portfolio cap even when a generic template scores slightly
        # higher on the claim-type prior.
        per_family = top if pool_mode != "intent" else max(top, 5)
        for family in portfolio:
            ranked = sorted(by_family.get(family, []),
                            key=lambda item: (
                                (item.get("readiness") or {}).get("status") != "ready",
                                -item["score"], item["atlas"]))
            candidates.extend(ranked[:per_family])
        if pool_mode == "intent":
            # Custom primitives are few and deliberate; the per-family cap
            # must not hide the only non-atlas encoding of a claim.
            seen_atlas = {item["atlas"] for item in candidates}
            for items in by_family.values():
                for item in items:
                    if str(item["atlas"]).startswith("custom:") \
                            and item["atlas"] not in seen_atlas:
                        candidates.append(item)
                        seen_atlas.add(item["atlas"])
        if pool_mode == "intent":
            # Keep a few lower-scored but directly bindable alternatives in
            # the pool.  Without them the director sees only the top template
            # and repeats it across every figure of the same question.
            present = {str(item.get("atlas") or "") for item in candidates}
            reserve = []
            for family in families:
                for item in by_family.get(family, []):
                    atlas_id = str(item.get("atlas") or "")
                    if (not atlas_id or atlas_id in present
                            or atlas_id.startswith("custom:")
                            or (item.get("adapt") or {}).get("mode") != "bind"):
                        continue
                    reserve.append(item)
            reserve.sort(key=lambda item: (-item.get("score", 0),
                                           str(item.get("atlas") or "")))
            for item in reserve[:3]:
                item = dict(item)
                item["reasons"] = list(item.get("reasons") or []) + [
                    "diversity:reserve"]
                candidates.append(item)
                present.add(str(item.get("atlas") or ""))
        for item in candidates:
            item.setdefault("readiness", {
                "status": "needs_binding", "reasons": ["panel_binding_not_checked"],
                "bindings": {}})
        candidates.sort(key=lambda item: (
            pool_mode == "intent" and item["readiness"]["status"] != "ready",
            -item["score"], item["family"], item["atlas"]))
        shortlist = [item["atlas"] for item in candidates
                     if item["readiness"]["status"] == "ready"
                     and item["readiness"]["bindings"].get("field_map")][:min(top, 3)]
        picks = None
        if diverse:
            # Greedy paper-level pass: prefer an atlas this paper has not used
            # yet, then the highest score.  The pick is a suggestion, not a
            # figure_map; the director still writes field_map/why.
            def _pick(level: str) -> dict | None:
                pool = [x for x in candidates if x["applicable"] == level]
                if not pool and level == "support" and pool_mode == "intent":
                    pool = [x for x in candidates if x["applicable"] == "family"]
                if not pool:
                    return None
                return sorted(pool, key=lambda x: (x["readiness"]["status"] != "ready",
                                                   used_so_far.get(x["atlas"], 0) > 0,
                                                   -x["score"], x["atlas"]))[0]
            hero, support = _pick("hero"), _pick("support")
            picks = {"hero": hero["atlas"] if hero else "",
                     "support": support["atlas"] if support else ""}
            for item in (hero, support):
                if item:
                    used_so_far[item["atlas"]] = used_so_far.get(item["atlas"], 0) + 1
        adaptation_hints = adapt_panel.inspect_mismatches(refs, figures or {})
        out.append({
            "claim_id": cid,
            "claim_type": claim_type,
            "evidence_shape": shape,
            "section": str(claim.get("section") or ""),
            "preferred_families": families,
            "pool_mode": pool_mode,
            "diverse_picks": picks,
            "shortlist": shortlist,
            "adaptation_hints": adaptation_hints,
            "structures": sorted(kinds),
            "roles": sorted(roles),
            "candidates": candidates,
            "rejected": rejected,
        })
    _balanced_picks(out)
    return {"schema_version": 2, "claims": out}


def _adapted_entry(item: dict) -> dict:
    atlas = str(item.get("atlas") or "")
    if item.get("kind") == "synth":
        synth = item.get("synth") or {}
        return {
            "atlas": atlas,
            "kind": "synth",
            "source_template": str(synth.get("template") or ""),
            "family": str(item.get("family") or ""),
            "bundle": str(synth.get("bundle") or ""),
            "adapt_mode": "synthesize",
            "applicable": str(item.get("applicable") or ""),
            "purpose": str(item.get("purpose") or ""),
            "how_to_use": "copy synth block from panel_candidates.json",
        }
    adapt = item.get("adapt") or {}
    readiness = item.get("readiness") or {}
    bindings = readiness.get("bindings") or {}
    entry = {
        "atlas": atlas,
        "kind": "atlas",
        "family": str(item.get("family") or ""),
        "adapt_mode": str(adapt.get("mode") or ""),
        "drop": list(adapt.get("drop") or []),
        "recipe": str(adapt_panel.template_config(atlas).get("recipe") or ""),
        "readiness_status": str(readiness.get("status") or "needs_binding"),
        "applicable": str(item.get("applicable") or ""),
        "purpose": str(item.get("purpose") or ""),
    }
    if readiness.get("bundle"):
        entry["bundle"] = readiness["bundle"]
    if bindings.get("field_map"):
        entry["field_map"] = bindings["field_map"]
    return entry


def _select_adapted(candidates: list[dict], shortlist_set: set[str], limit: int = 2) -> list[dict]:
    synth_items = []
    atlas_items = []
    for item in candidates:
        atlas = str(item.get("atlas") or "")
        if not atlas or atlas in shortlist_set:
            continue
        if item.get("kind") == "synth" and isinstance((item.get("synth") or {}).get("ir"), dict):
            synth_items.append(item)
        elif not atlas.startswith("custom:"):
            mode = str((item.get("adapt") or {}).get("mode") or "")
            status = str((item.get("readiness") or {}).get("status") or "")
            if mode in ("degrade", "derive") and status != "unsupported":
                atlas_items.append(item)
    picked: list[dict] = []
    seen_atlas: set[str] = set()
    seen_families: set[str] = set()
    # When both exist, include 1 synth and 1 derive/degrade first for variety
    if synth_items and atlas_items:
        s0 = synth_items[0]
        picked.append(s0)
        seen_atlas.add(str(s0.get("atlas") or ""))
        seen_families.add(str(s0.get("family") or ""))
        a_diff = [a for a in atlas_items if str(a.get("family") or "") not in seen_families]
        a0 = a_diff[0] if a_diff else atlas_items[0]
        picked.append(a0)
        return [_adapted_entry(it) for it in picked[:limit]]
    combined = synth_items + atlas_items
    combined.sort(key=lambda it: (-float(it.get("score") or 0.0), str(it.get("atlas") or "")))
    for it in combined:
        atlas = str(it.get("atlas") or "")
        fam = str(it.get("family") or "")
        if atlas in seen_atlas:
            continue
        if len(picked) > 0 and fam in seen_families and any(
                str(x.get("family") or "") not in seen_families for x in combined):
            continue
        picked.append(it)
        seen_atlas.add(atlas)
        seen_families.add(fam)
        if len(picked) >= limit:
            break
    return [_adapted_entry(it) for it in picked]


def compact_shortlist(doc: dict) -> dict:
    """The drawing agent reads this first; gates still consume the full pool."""
    claims = []
    for claim in doc["claims"]:
        candidates = claim.get("candidates") or []
        by_atlas = {item["atlas"]: item for item in candidates}
        shortlist_ids = list(claim.get("shortlist") or [])
        ready = []
        for atlas in shortlist_ids:
            item = by_atlas[atlas]
            verified = item["readiness"]
            ready.append({
                "atlas": atlas,
                "bundle": verified["bundle"],
                "fields": verified["bindings"]["fields"],
                "field_map": verified["bindings"]["field_map"],
                "family": item["family"],
                "applicable": item["applicable"],
                "purpose": item["purpose"],
            })
        adapted = _select_adapted(candidates, set(shortlist_ids), limit=2)
        custom_candidates = sorted(
            [item for item in candidates
             if item.get("kind") == "custom"
             and not str(item.get("atlas") or "").startswith("custom:synth:")],
            key=lambda it: (-float(it.get("score") or 0.0), str(it.get("atlas") or "")),
        )
        custom_evidence = []
        for item in custom_candidates[:2]:
            atlas = str(item.get("atlas") or "")
            req = list(item.get("required_fields") or [])
            based_on = custom_infer_based_on(atlas, candidates)
            custom_evidence.append({
                "atlas": atlas,
                "name": str(item.get("name") or ""),
                "family": str(item.get("family") or ""),
                "applicable": str(item.get("applicable") or ""),
                "required_fields": req,
                "based_on_hint": based_on,
                "based_on_meta": adapt_panel.template_hints(based_on) if based_on else {},
                "field_map_skeleton": {k: "<field>" for k in req},
                "purpose": str(item.get("purpose") or ""),
            })
        claims.append({
            "claim_id": claim["claim_id"],
            "ready": ready,
            "adapted": adapted,
            "custom_evidence": custom_evidence,
            "adaptation_hints": list(claim.get("adaptation_hints") or []),
        })
    return {"schema_version": 1, "claims": claims}


def _cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def _markdown(doc: dict) -> str:
    lines = ["# 面板候选（生成器）", "",
             "> 默认按 claim 的用途描述（statement/claim_type/structure/字段名）对模板的 "
             "name/when/description/primitives 打分；`atlas_applicability` 只作排序先验，"
             "`adapt_panel` 判 bind/degrade/derive/synthesize，只有 blocked 出池。"
             "这是候选池，不是 figure_map。", ""]
    for claim in doc.get("claims") or []:
        lines += [f"## {claim['claim_id']} · {claim['claim_type']} / "
                  f"{claim['evidence_shape']}", "",
                  f"- 首发家族：{', '.join(claim.get('preferred_families') or [])}",
                  f"- structures：{', '.join(claim.get('structures') or []) or '—'}",
                  f"- roles：{', '.join(claim.get('roles') or []) or '—'}", "",
                  f"- 已就绪首选：{', '.join(claim.get('shortlist') or []) or '无；先完成绑定核验'}", "",
                  "| 家族 | id | 名称 | score | readiness | medium | weight | data_shape | when | avoid |",
                  "|---|---|---|---:|---|---|---|---|---|---|"]
        for item in claim.get("candidates") or []:
            lines.append(
                f"| {_cell(item['family'])} | {_cell(item['atlas'])} | "
                f"{_cell(item['name'])} | {item['score']:.2f} | "
                f"{_cell((item.get('readiness') or {}).get('status', 'needs_binding'))} | "
                f"{_cell(item['medium'])} | {_cell(item['weight'])} | "
                f"{_cell(item['data_shape'])[:48]} | "
                f"{_cell(item['when'])[:64]} | {_cell(item['avoid'])[:40]} |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _load_used(path: str | None) -> dict[str, int]:
    """Atlas usage from a figure_map or a plain ``{atlas: count}`` mapping."""
    if not path:
        return {}
    data = _load(Path(path))
    if isinstance(data.get("figures"), list):
        counts: dict[str, int] = {}
        for figure in data["figures"]:
            for panel in figure.get("panels") or []:
                atlas = str(panel.get("atlas") or "")
                if atlas:
                    counts[atlas] = counts.get(atlas, 0) + 1
        return counts
    return {str(k): int(v) for k, v in data.items()
            if isinstance(v, (int, float))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--manifest", default="figures/DATA_MANIFEST.json")
    ap.add_argument("--root", type=Path, help="用于只读核对实际 bundle 的工作区")
    ap.add_argument("--claim", action="append", default=[])
    ap.add_argument("--intent", default="", help="可选的构图意图提示")
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--pool-mode", choices=("family", "applicability", "intent"),
                    default="intent",
                    help="intent=按用途描述排序（默认，可降级/派生）；"
                         "applicability=按模板适用性筛；family=按家族表筛")
    ap.add_argument("--used", help="已有 figure_map 或 {atlas: 次数}；重复模板降权")
    ap.add_argument("--avoid", action="append", default=[],
                    help="强制降权的 atlas，可重复")
    ap.add_argument("--diverse", action="store_true",
                    help="逐 claim 贪心选未用过的 hero/support，写 diverse_picks")
    ap.add_argument("--out", help="写 JSON 候选池")
    ap.add_argument("--shortlist-out", help="写每条 claim 最多三个试绑通过的候选")
    ap.add_argument("--quiet", action="store_true", help="只写文件，省略标准输出")
    ap.add_argument("--markdown", action="store_true", help="stdout 打 Markdown")
    args = ap.parse_args(argv)
    try:
        claims_path, manifest_path = Path(args.claims), Path(args.manifest)
        if args.root is not None:
            if not claims_path.is_absolute():
                claims_path = args.root / claims_path
            if not manifest_path.is_absolute():
                manifest_path = args.root / manifest_path
        doc = build(_load(claims_path), _load(manifest_path),
                    top=args.top, claim_ids=args.claim, intent=args.intent,
                    pool_mode=args.pool_mode,
                    used_atlas=_load_used(args.used),
                    avoid_atlas=set(args.avoid),
                    diverse=args.diverse,
                    workspace=args.root or manifest_path.resolve().parent.parent)
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        if args.root is not None and not out_path.is_absolute():
            out_path = args.root / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
    if args.shortlist_out:
        shortlist_path = Path(args.shortlist_out)
        if args.root is not None and not shortlist_path.is_absolute():
            shortlist_path = args.root / shortlist_path
        shortlist_path.parent.mkdir(parents=True, exist_ok=True)
        shortlist_path.write_text(
            json.dumps(compact_shortlist(doc), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    if not args.quiet:
        if args.markdown:
            print(_markdown(doc))
        else:
            print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
