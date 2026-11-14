# -*- coding: utf-8 -*-
"""P3 bridge: turn synthesis plans into panel-candidate items.

The pool is on by default (``config/synth_budget.json``); set
``FMA_SYNTHESIS_POOL=0`` to disable it for a run.  P4 field3d/circular
templates remain opt-in via ``FMA_SYNTHESIS_P4=1`` or ``options.allow_p4``.
A candidate carries its plan and IR, so the renderer can reproduce it without
guessing.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import intent as intent_mod  # noqa: E402
import mechanism_select as M  # noqa: E402
import scene_compiler as SC  # noqa: E402
import schematic_ir as S  # noqa: E402
import synthesis_ir as I  # noqa: E402
import synthesis_planner as P  # noqa: E402
from check_common import applicable_level  # noqa: E402

PROJECT = HERE.parents[2]
BUDGET_REL = Path("config") / "synth_budget.json"
_BUDGET: dict | None = None


def _load(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _budget() -> dict:
    global _BUDGET
    if _BUDGET is None:
        data = _load(PROJECT / BUDGET_REL)
        _BUDGET = data if isinstance(data, dict) else {}
    return _BUDGET


def _env_flag(name: str) -> bool | None:
    value = os.environ.get(name)
    if value is None:
        return None
    return value == "1"


def pool_enabled() -> bool:
    """Synthesis pool defaults on; an env flag can still disable it."""
    override = _env_flag("FMA_SYNTHESIS_POOL")
    if override is not None:
        return override
    return bool(_budget().get("pool_enabled", True))


def p4_enabled() -> bool:
    """field3d/circular templates remain opt-in even when the pool is on."""
    override = _env_flag("FMA_SYNTHESIS_P4")
    if override is not None:
        return override
    return bool(_budget().get("p4_enabled", False))


def _binding_signature(binding: dict | None) -> str:
    binding = binding or {}
    params = (binding.get("derive") or {}).get("params") or {}
    source = binding.get("source") or params.get("source")
    if source:
        if params:
            return str(source) + "|" + json.dumps(params, ensure_ascii=False,
                                                   sort_keys=True)
        return str(source)
    if binding.get("category") or binding.get("value"):
        return f"{binding.get('category')}:{binding.get('value')}"
    return str(binding.get("name") or binding.get("matrix") or "")


def _visual_key(item: dict):
    """Collapse templates that would draw the same pixels for one claim."""
    synth = item.get("synth") or {}
    ir = synth.get("ir") or {}
    mark = ir.get("mark") or {}
    bindings = ir.get("bindings") or {}
    kind = str(mark.get("type") or "")
    if kind == "series_line":
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        names = tuple(str(name) for name in binding.get("names") or [])
        if len(names) == 1:
            return ("line", str(binding.get("x") or ""), names[0])
        return ("multiline", str(binding.get("x") or ""), names)
    if kind == "xy":
        x = bindings.get(str(mark.get("x") or "")) or {}
        y = bindings.get(str(mark.get("y") or "")) or {}
        return ("line", str(x.get("name") or x.get("source") or ""),
                str(y.get("name") or y.get("source") or ""))
    if kind == "scatter_matrix":
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        params = (binding.get("derive") or {}).get("params") or {}
        return ("scatter_matrix", tuple(params.get("sources") or []))
    if kind == "matrix" and str(mark.get("variant") or "") == "heatmap":
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        params = (binding.get("derive") or {}).get("params") or {}
        return ("heatmap", _binding_signature(binding),
                params.get("n_rows"), params.get("n_cols"))
    if kind in {"groups", "field_groups"}:
        binding = bindings.get(str(mark.get("binding") or mark.get("x") or "")) or {}
        return (kind, str(mark.get("variant") or ""),
                _binding_signature(binding))
    if kind in {"bars3d", "bars3d_grouped"}:
        return (kind, _binding_signature(bindings.get(str(mark.get("binding") or ""))))
    if kind in {"dot_rank", "bar_label", "lollipop"}:
        # A groups binding and a (category field, value field) pair can draw
        # the same ranked labels; compare the semantic pair, not the wrapper.
        labels = bindings.get(str(mark.get("labels") or mark.get("groups")
                                  or "")) or {}
        values = bindings.get(str(mark.get("values") or "")) or {}
        label_key = (labels.get("category") or labels.get("name")
                     or labels.get("source") or "")
        value_key = (labels.get("value") or values.get("name")
                     or values.get("source") or "")
        return (kind, str(label_key), str(value_key))
    if kind == "step":
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        return (kind, _binding_signature(binding))
    if kind == "density_contour":
        return (kind, _binding_signature(bindings.get(str(mark.get("binding") or ""))))
    if kind == "circular_bars":
        return (kind, str(mark.get("variant") or ""),
                _binding_signature(bindings.get(str(mark.get("binding") or ""))))
    return None


def _is_sparse_line(item: dict) -> bool:
    """A single curve, or a two-level line, reads as an empty chart."""
    ir = (item.get("synth") or {}).get("ir") or {}
    mark = ir.get("mark") or {}
    bindings = ir.get("bindings") or {}
    kind = str(mark.get("type") or "")
    if kind == "xy":
        return str(mark.get("mode") or "") == "line"
    if kind == "series_line":
        binding = bindings.get(str(mark.get("binding") or "")) or {}
        return len(binding.get("names") or []) < 3
    return False


def _drop_sparse_lines(items: list[dict]) -> list[dict]:
    if not any(not _is_sparse_line(item) for item in items):
        return items
    return [item for item in items if not _is_sparse_line(item)]


def _dedupe_visual(items: list[dict]) -> list[dict]:
    kept: dict[tuple, dict] = {}
    unkeyed: list[dict] = []
    for item in items:
        key = _visual_key(item)
        if key is None:
            unkeyed.append(item)
            continue
        rank = (-float(item.get("score") or 0.0),
                int(((item.get("synth") or {}).get("plan") or {}).get("cost") or 0),
                str(item.get("atlas") or ""))
        current = kept.get(key)
        if current is None or rank < current[0]:
            kept[key] = (rank, item)
    return unkeyed + [value[1] for value in kept.values()]


def _claim_structures(claim: dict) -> set[str]:
    return {str(ref.get("structure") or "")
            for ref in (claim or {}).get("evidence_refs") or []
            if isinstance(ref, dict)}


def _claim_series_count(claim: dict) -> int:
    counts = []
    for ref in (claim or {}).get("evidence_refs") or []:
        if not isinstance(ref, dict) or ref.get("structure") != "series":
            continue
        fields = ref.get("fields") or {}
        counts.append(len(fields.get("series") or []))
    return max(counts, default=0)


def _suppress_synth(claim: dict) -> bool:
    """Claims whose only honest synth options are empty or misleading.

    This is a claim-level semantic guard, not a hand-written figure list:
    the templates stay in the registry, but these claim shapes get no synth
    candidate until a richer adapter exists.
    """
    claim_type = str((claim or {}).get("claim_type") or "")
    kinds = _claim_structures(claim)
    series = _claim_series_count(claim)
    if claim_type == "threshold_event" and kinds <= {"series", "event"} \
            and series <= 1:
        return True
    if claim_type == "trend" and not (kinds & {"grid", "matrix"}) \
            and series <= 1:
        return True
    if claim_type == "convergence" and series <= 2:
        return True
    if claim_type == "contrast" and kinds <= {"groups", "matrix"}:
        return True
    return False


def _views(claim: dict, figures: dict):
    seen = set()
    for ref in claim.get("evidence_refs") or []:
        if not isinstance(ref, dict):
            continue
        bundle = str(ref.get("bundle") or "")
        entry = figures.get(bundle)
        if not isinstance(entry, dict) or bundle in seen:
            continue
        seen.add(bundle)
        yield bundle, P.build_view(entry)


def _profile_row(profile: dict) -> dict:
    return {
        "name": profile.get("name"),
        "when": profile.get("when"),
        "avoid": profile.get("avoid"),
        "description": profile.get("purpose"),
        "data_shape": profile.get("data_shape"),
        "primitives": profile.get("primitives") or [],
        "drawing_mode": profile.get("drawing_mode") or [],
        "medium": profile.get("medium"),
        "weight": profile.get("weight"),
    }


def _claim_bundle(claim: dict) -> str:
    for ref in (claim or {}).get("evidence_refs") or []:
        if isinstance(ref, dict) and ref.get("bundle"):
            return str(ref["bundle"])
    return ""


def _prefer_grid(view: dict, hint: dict | None) -> dict:
    """Move the claim-named grid first; other structure selectors stay global.

    A global ``structure`` option would also filter series/groups lookups and
    block transforms such as dual-axis.  Reordering only the view is local to
    the grid binding.
    """
    value = str((hint or {}).get("value") or "")
    if not value:
        return view
    structures = list(view.get("structures") or [])
    preferred = [structure for structure in structures
                 if str(structure.get("kind") or "") in {"grid",
                                                         "response_surface"}
                 and str(structure.get("value") or "") == value]
    if not preferred:
        return view
    rest = [structure for structure in structures
            if structure not in preferred]
    out = dict(view)
    out["structures"] = preferred + rest
    return out


def _filter_series_for_hint(view: dict, hint: dict | None) -> dict:
    """Drop series from a different quantity than the claim-named grid.

    q1_field carries a C_* series family and a T_field grid.  A Q1.1
    temperature claim must not bind that C_* series to a profile slot; after
    dropping it the planner derives profiles from T_field instead.
    """
    value = str((hint or {}).get("value") or "")
    if "_" not in value:
        return view
    hint_prefix = value.split("_", 1)[0] + "_"
    grid_prefixes = {
        str(structure.get("value")).split("_", 1)[0] + "_"
        for structure in view.get("structures") or []
        if str(structure.get("kind") or "") in {"grid", "response_surface"}
        and "_" in str(structure.get("value") or "")
    }
    kept = []
    for structure in view.get("structures") or []:
        if str(structure.get("kind") or "") != "series":
            kept.append(structure)
            continue
        names = [str(name) for name in structure.get("series") or []]
        prefixes = {name.split("_", 1)[0] + "_" for name in names
                    if "_" in name}
        matches_hint = hint_prefix in prefixes
        matches_other = any(prefix != hint_prefix for prefix in prefixes
                            if prefix in grid_prefixes)
        if matches_other and not matches_hint:
            continue
        kept.append(structure)
    if len(kept) == len(view.get("structures") or []):
        return view
    out = dict(view)
    out["structures"] = kept
    return out


def _structure_hint(claim: dict, bundle: str, view: dict) -> dict | None:
    """Pick the grid the claim's evidence names, not just the first grid.

    A bundle often carries several grids (T_field and C_field in q1_profiles).
    Without this hint every synth candidate for Q1.2 would bind T_field.
    """
    grids = [structure for structure in view.get("structures") or []
             if str(structure.get("kind") or "") in {"grid",
                                                     "response_surface"}]
    if not grids:
        return None
    grid_values = [str(structure.get("value") or "") for structure in grids]
    for ref in (claim or {}).get("evidence_refs") or []:
        if not isinstance(ref, dict) \
                or str(ref.get("bundle") or "") != str(bundle):
            continue
        fields = ref.get("fields") if isinstance(ref.get("fields"), dict) else {}
        value = str(fields.get("value") or "")
        kind = str(ref.get("structure") or "")
        if value and kind in {"grid", "response_surface"} \
                and value in grid_values:
            return {"kind": kind, "value": value}
        names = ([value] if value else []) + [
            str(name) for name in fields.get("series") or []]
        for name in names:
            if name in grid_values:
                return {"kind": "grid", "value": name}
            if "_" not in name:
                continue
            prefix = name.split("_", 1)[0] + "_"
            match = next((candidate for candidate in grid_values
                          if candidate.startswith(prefix)), "")
            if match:
                return {"kind": "grid", "value": match}
    return None


def _mechanism_items(claim: dict, profiles: dict, figures: dict, *,
                     limit: int) -> list[dict]:
    """Literal schematics chosen from the claim's own description."""
    claim_type = str((claim or {}).get("claim_type") or "")
    bundle = _claim_bundle(claim or {})
    items = []
    for match in M.select(claim, profiles, limit=limit):
        template = str(match["template"])
        profile = profiles.get(template) or {}
        if str(profile.get("family") or "") != "mechanism":
            continue
        try:
            ir = S.build_schematic(match["kind"], template=template,
                                   claim_id=(claim or {}).get("claim_id"))
        except ValueError:
            continue
        plan = {
            "atlas": template,
            "bundle": bundle,
            "family": "mechanism",
            "shape_kind": profile.get("shape_kind") or "geometry",
            "eligible": True,
            "bindings": ir.get("bindings") or {},
            "missing": [],
            "drop": [],
            "ops": [],
            "cost": 0,
            "mode": "synthesize",
            "reasons": ["schematic:kind=" + str(match["kind"])],
            "warnings": [],
        }
        level = applicable_level(template, claim_type) if claim_type else ""
        base, reasons = intent_mod.score_row(
            _profile_row(profile), claim or {}, figures or {}, level=level,
            adapt_mode="synthesize")
        # The signature is the selector; intent overlap only breaks ties
        # between schematics whose keywords are nearly equally specific.
        score = (float(match["score"]) + min(1.5, 0.25 * max(base, 0.0))
                 + (0.5 if level == "hero" else 0.0))
        reasons = list(reasons) + [
            "schematic:kind=" + str(match["kind"]),
            f"schematic:match={float(match['score']):.2f}",
            "schematic:hits=" + ",".join(match["hits"]),
        ]
        items.append({
            "atlas": "custom:" + str(ir.get("id") or ""),
            "name": f"{profile.get('name') or template}（示意图合成）",
            "family": "mechanism",
            "weight": str(profile.get("weight") or "light"),
            "medium": "panel",
            "data_shape": "schematic: " + str(match["kind"]),
            "required_fields": [],
            "when": str(profile.get("when") or ""),
            "avoid": str(profile.get("avoid") or ""),
            "kind": "synth",
            "score": round(score, 3),
            "reasons": reasons,
            "applicable": level or "family",
            "purpose": str(profile.get("purpose") or ""),
            "adapt": {"mode": "synthesize", "missing": [], "drop": [],
                      "fallback": "", "reasons": list(plan["reasons"])},
            "synth": {"plan": plan, "ir": ir, "bundle": bundle,
                      "template": template},
        })
    for entry in SC.select_scene(claim or {}, limit=limit):
        scene_id = str(entry.get("id") or "scene")
        try:
            ir = SC.build_scene_ir(
                SC.scene_payload(entry), scene_id=scene_id,
                claim_id=(claim or {}).get("claim_id"))
        except (KeyError, ValueError):
            continue
        hits = [str(hit) for hit in entry.get("hits") or []]
        score = 1.4 * len(hits) + 0.4
        plan = {
            "atlas": "scene:" + scene_id,
            "bundle": bundle,
            "family": "mechanism",
            "shape_kind": "geometry",
            "eligible": True,
            "bindings": ir.get("bindings") or {},
            "missing": [],
            "drop": [],
            "ops": [],
            "cost": 0,
            "mode": "synthesize",
            "reasons": ["scene:id=" + scene_id,
                        "scene:hits=" + ",".join(hits)],
            "warnings": [],
        }
        items.append({
            "atlas": "custom:" + str(ir.get("id") or ""),
            "name": f"{entry.get('use_when') or scene_id}（场景合成）",
            "family": "mechanism",
            "weight": "light",
            "medium": "panel",
            "data_shape": "schematic: scene",
            "required_fields": [],
            "when": str(entry.get("use_when") or ""),
            "avoid": "",
            "kind": "synth",
            "score": round(score, 3),
            "reasons": ["scene:id=" + scene_id,
                        "scene:hits=" + ",".join(hits)],
            "applicable": "family",
            "purpose": str(entry.get("use_when") or ""),
            "adapt": {"mode": "synthesize", "missing": [], "drop": [],
                      "fallback": "", "reasons": list(plan["reasons"])},
            "synth": {"plan": plan, "ir": ir, "bundle": bundle,
                      "template": "scene:" + scene_id},
        })
    return items


def candidates_for_claim(claim: dict, figures: dict, *,
                         profiles: dict | None = None,
                         grammar: dict | None = None,
                         preferred_families: list[str] | None = None,
                         options: dict | None = None,
                         limit: int | None = None,
                         per_family: int | None = None) -> list[dict]:
    """Best synthesis plan per template across the claim's evidence bundles."""
    mechanism = M.is_mechanism_claim(claim or {})
    if _suppress_synth(claim or {}) and not mechanism:
        return []
    profiles = profiles if profiles is not None else P.load_profiles(PROJECT)
    grammar = grammar if grammar is not None else P.load_grammar(PROJECT)
    budget = _budget()
    limit = int(limit or budget.get("per_claim") or 6)
    per_family = int(per_family or budget.get("per_family") or 3)
    options = dict(options or {})
    allow_p4 = bool(options.get("allow_p4")) or p4_enabled()
    preferred = list(preferred_families or [])
    claim_type = str((claim or {}).get("claim_type") or "")
    best: dict[str, tuple] = {}
    for bundle, view in _views(claim or {}, figures or {}):
        for atlas, profile in profiles.items():
            synthesis = profile.get("synthesis") or {}
            if not (synthesis.get("eligible")
                    or (allow_p4 and synthesis.get("p4_eligible"))
                    or P.has_fallback(profile)):
                continue
            plan_options = dict(options)
            plan_options.setdefault("claim_text",
                                    str((claim or {}).get("statement") or ""))
            plan_options.setdefault("claim_type", claim_type)
            hint = _structure_hint(claim or {}, bundle, view)
            plan_view = _filter_series_for_hint(
                _prefer_grid(view, hint), hint)
            plan = P.plan(profile, plan_view, plan_options, grammar,
                          allow_p4=allow_p4)
            if plan["mode"] == "blocked":
                continue
            try:
                ir_options = dict(options)
                for key in ("labels", "units"):
                    if isinstance((claim or {}).get(key), dict):
                        ir_options[key] = claim[key]
                ir = I.build_ir(plan, profile, claim_id=claim.get("claim_id"),
                                options=ir_options)
            except I.SynthesisError:
                continue
            key = atlas
            current = best.get(key)
            rank = (int(plan.get("cost") or 0), str(bundle), str(atlas))
            if current is None or rank < current[0]:
                best[key] = (rank, bundle, profile, plan, ir)
    items = _mechanism_items(
        claim or {}, profiles, figures or {},
        limit=max(1, int(per_family))) if mechanism else []
    for rank, bundle, profile, plan, ir in best.values():
        family = str(plan.get("family") or profile.get("family") or "")
        level = (applicable_level(profile.get("atlas"), claim_type)
                 if claim_type else "")
        base, reasons = intent_mod.score_row(
            _profile_row(profile), claim or {}, figures or {}, level=level,
            adapt_mode="synthesize")
        score = base - 0.25 * int(plan.get("cost") or 0)
        reasons = list(reasons) + [
            f"synth:{profile.get('atlas')}",
            f"synth:cost={int(plan.get('cost') or 0)}",
        ]
        if family in preferred:
            score += 1.2
            reasons.append(f"synth:family={family}")
        items.append({
            "atlas": "custom:" + str(ir.get("id") or ""),
            "name": f"{plan.get('display_name') or profile.get('name') or profile.get('atlas')}（合成）",
            "family": family,
            "weight": str(profile.get("weight") or "light"),
            "medium": "panel",
            "data_shape": f"synth: {profile.get('data_shape') or profile.get('shape_kind') or ''}".strip(),
            "required_fields": [],
            "when": str(profile.get("when") or ""),
            "avoid": str(profile.get("avoid") or ""),
            "kind": "synth",
            "score": round(score, 3),
            "reasons": reasons,
            "applicable": level or ("family" if family in preferred else "support"),
            "purpose": str(plan.get("fallback_note") or profile.get("purpose") or ""),
            "adapt": {"mode": "synthesize", "missing": [], "drop": [],
                      "fallback": "", "reasons": list(plan.get("reasons") or [])},
            "synth": {"plan": plan, "ir": ir, "bundle": bundle,
                      "template": profile.get("atlas")},
        })
    items = _drop_sparse_lines(_dedupe_visual(items))
    grouped: dict[str, list[dict]] = {}
    for item in items:
        grouped.setdefault(str(item["family"]), []).append(item)
    for values in grouped.values():
        values.sort(key=lambda item: (-float(item["score"]), str(item["atlas"])))
    order = list(dict.fromkeys(preferred + sorted(grouped)))
    picked: list[dict] = []
    counts: dict[str, int] = {}
    while len(picked) < max(1, int(limit)):
        added = False
        for family in order:
            if counts.get(family, 0) >= max(1, int(per_family)):
                continue
            pool = grouped.get(family) or []
            index = counts.get(family, 0)
            if index >= len(pool):
                continue
            picked.append(pool[index])
            counts[family] = index + 1
            added = True
            if len(picked) >= max(1, int(limit)):
                break
        if not added:
            break
    picked.sort(key=lambda item: (-float(item["score"]), str(item["atlas"])))
    return picked
