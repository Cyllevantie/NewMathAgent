# -*- coding: utf-8 -*-
"""Check overlay readability by encoding class and stitch layouts by panel profile."""
from __future__ import annotations

import argparse
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "figures" / "data"
RULES = json.loads(
    (ROOT / "grammar" / "overlay_rules.json").read_text(encoding="utf-8"))
RECIPES = json.loads(
    (ROOT / "recipes" / "compositions.json").read_text(encoding="utf-8"))
LAYOUT_DATA = json.loads(
    (ROOT / "grammar" / "layouts.json").read_text(encoding="utf-8"))
LAYOUTS = LAYOUT_DATA["layouts"]
LAYOUT_BY_ID = {item["id"]: item for item in LAYOUTS}
PANEL_RULES = json.loads(
    (ROOT / "grammar" / "panel_rules.json").read_text(encoding="utf-8"))
INTENTS = json.loads(
    (ROOT / "grammar" / "stitch_intents.json").read_text(encoding="utf-8"))["intents"]


def _load_figures() -> dict:
    figures = {}
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        item = {
            "index": data.get("index"),
            "id": data.get("id") or manifest.parent.name,
            "name": data.get("name") or manifest.parent.name,
            "family": data.get("family", ""),
        }
        figures[item["index"]] = item
        figures[item["id"]] = item
        figures[item["name"]] = item
    return figures


FIGURES = _load_figures()
D_RE = re.compile(r"\bD\d{2,3}\b")
_PROFILES = None


def resolve(token: str) -> dict | None:
    token = token.strip()
    if token in FIGURES:
        return FIGURES[token]
    return None


def encoding_class(fig: dict) -> str:
    if fig["id"] in RULES["classes"]:
        return RULES["classes"][fig["id"]]
    return RULES["family_defaults"].get(fig["family"], "unknown")


def _pair_key(a: str, b: str) -> tuple[str, str]:
    return tuple(sorted((a, b)))


ALLOWED = {_pair_key(a, b) for a, b in RULES["allowed_pairs"]}
FORBIDDEN = {_pair_key(a, b) for a, b in RULES["forbidden_pairs"]}
KNOWN_BAD = {tuple(sorted(item["pair"])): item["reason"]
             for item in RULES.get("known_bad_declarations", [])}


def check_pair(token_a: str, token_b: str) -> dict:
    a, b = resolve(token_a), resolve(token_b)
    if not a or not b:
        missing = token_a if not a else token_b
        return {"ok": False, "level": "error", "code": "overlay",
                "reason": f"找不到图：{missing}"}
    known_key = tuple(sorted((a["index"], b["index"])))
    if known_key in KNOWN_BAD:
        return {"ok": False, "level": "error", "code": "overlay", "a": a["index"],
                "b": b["index"], "classes": [encoding_class(a),
                                             encoding_class(b)],
                "reason": KNOWN_BAD[known_key]}
    ca, cb = encoding_class(a), encoding_class(b)
    if "3d" in (ca, cb) and ca != cb:
        return {"ok": False, "level": "error", "code": "overlay", "a": a["index"],
                "b": b["index"], "classes": [ca, cb],
                "reason": "3D 不能和 2D overlay；用 stitch"}
    key = _pair_key(ca, cb)
    if key in FORBIDDEN:
        return {"ok": False, "level": "error", "code": "overlay", "a": a["index"],
                "b": b["index"], "classes": [ca, cb],
                "reason": "编码类组合被禁止（两个填充/矩阵/分布等会互相遮挡）"}
    if key in ALLOWED:
        return {"ok": True, "level": "ok", "code": "overlay", "a": a["index"],
                "b": b["index"], "classes": [ca, cb], "reason": "允许叠加"}
    return {"ok": False, "level": "warn", "code": "overlay", "a": a["index"],
            "b": b["index"], "classes": [ca, cb],
            "reason": "未在允许表；需要人工确认"}


def scan_overlay_ok() -> list[dict]:
    results = []
    for manifest in DATA.glob("*/manifest.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        partners = data.get("overlay_ok")
        if partners is None:
            partners = data.get("overlay_with") or []
        for partner in partners:
            result = check_pair(data.get("index", ""), partner)
            result["source"] = data.get("index")
            result["partner"] = partner
            results.append(result)
    return results


def check_recipes() -> list[dict]:
    results = []
    for recipe in RECIPES["recipes"]:
        if recipe.get("mode") != "overlay":
            continue
        refs = []
        for component in recipe.get("components", []):
            refs += D_RE.findall(component)
        if len(refs) < 2:
            results.append({"ok": None, "level": "skip", "code": "overlay",
                            "recipe": recipe.get("id"),
                            "reason": "components 没有两个 D 引用，跳过"})
            continue
        for i, left in enumerate(refs):
            for right in refs[i + 1:]:
                result = check_pair(left, right)
                result["recipe"] = recipe.get("id")
                results.append(result)
    return results


def _profiles() -> dict:
    global _PROFILES
    if _PROFILES is not None:
        return _PROFILES
    profiles = {}
    path = ROOT / "grammar" / "index.json"
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("figures", []):
            profiles[item.get("index")] = item
            if item.get("id"):
                profiles[item["id"]] = item
            if item.get("name"):
                profiles[item["name"]] = item
    else:
        for manifest in DATA.glob("*/manifest.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            weight = data.get("weight") or ""
            item = {
                "index": data.get("index"),
                "id": data.get("id") or manifest.parent.name,
                "name": data.get("name") or manifest.parent.name,
                "weight": weight,
                "stitch_role": data.get("stitch_role") or "",
                "aspect": "unknown",
                "aspect_ratio": None,
                "min_panel_mm": PANEL_RULES["min_panel_mm"]["standard"].get(weight),
                "min_panel_mm_compact": PANEL_RULES["min_panel_mm"]["compact"].get(weight),
            }
            profiles[item["index"]] = item
            profiles[item["id"]] = item
            if item.get("name"):
                profiles[item["name"]] = item
    _PROFILES = profiles
    return profiles


def _profile_for(token: str) -> dict | None:
    token = (token or "").strip()
    return _profiles().get(token)


def _res(ok: bool | None, level: str, code: str, reason: str, **extra) -> dict:
    result = {"ok": ok, "level": level, "code": code, "reason": reason}
    result.update(extra)
    return result


def _rects_overlap(a: list[float], b: list[float], eps: float = 1e-6) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return (min(ax + aw, bx + bw) - max(ax, bx) > eps
            and min(ay + ah, by + bh) - max(ay, by) > eps)


def check_layouts() -> list[dict]:
    results = []
    valid_weights = {"heavy", "medium", "light"}
    valid_sizes = {"standard", "compact"}
    valid_requires = {"all_flat", "band_flat"}
    for layout in LAYOUTS:
        lid = layout.get("id") or "?"
        issues = []
        panel_count = layout.get("panel_count")
        slots = layout.get("slots") or []
        if not isinstance(panel_count, int) or not 2 <= panel_count <= 6:
            issues.append(f"panel_count={panel_count!r}")
        if len(slots) != panel_count:
            issues.append(f"slots={len(slots)} != panel_count={panel_count}")
        for slot in slots:
            rect = slot.get("rect")
            if not isinstance(rect, list) or len(rect) != 4:
                issues.append(f"{slot.get('id')}: rect 不是 4 元组")
                continue
            x, y, w, h = rect
            if min(rect) < 0 or x + w > 1.0001 or y + h > 1.0001:
                issues.append(f"{slot.get('id')}: rect 越界 {rect}")
            if not set(slot.get("weights") or []) <= valid_weights:
                issues.append(f"{slot.get('id')}: weights={slot.get('weights')!r}")
            if slot.get("size_class") not in valid_sizes:
                issues.append(f"{slot.get('id')}: size_class={slot.get('size_class')!r}")
        for left, right in itertools.combinations(slots, 2):
            if _rects_overlap(left.get("rect") or [0, 0, 0, 0],
                              right.get("rect") or [0, 0, 0, 0]):
                issues.append(f"{left.get('id')} 与 {right.get('id')} 重叠")
        total = sum((slot.get("rect") or [0, 0, 0, 0])[2] *
                    (slot.get("rect") or [0, 0, 0, 0])[3] for slot in slots)
        if total > 1.0001:
            issues.append(f"槽面积和 {total:.3f} > 1")
        canvas = layout.get("canvas_mm")
        if (not isinstance(canvas, dict)
                or not isinstance(canvas.get("width"), (int, float))
                or not isinstance(canvas.get("height"), (int, float))
                or canvas["width"] <= 0 or canvas["height"] <= 0):
            issues.append(f"canvas_mm={canvas!r}")
        constraints = layout.get("constraints") or {}
        max_heavy = constraints.get("max_heavy")
        if not isinstance(max_heavy, int) or max_heavy < 0:
            issues.append(f"max_heavy={max_heavy!r}")
        elif max_heavy > sum(1 for slot in slots if "heavy" in (slot.get("weights") or [])):
            issues.append("max_heavy 大于能放 heavy 的槽数")
        if not set(constraints.get("requires") or []) <= valid_requires:
            issues.append(f"requires={constraints.get('requires')!r}")
        band_min = constraints.get("band_min_aspect")
        if band_min is not None and (not isinstance(band_min, (int, float))
                                     or band_min <= 0):
            issues.append(f"band_min_aspect={band_min!r}")
        if issues:
            results.append(_res(False, "error", "layout", f"{lid}: " + "；".join(issues),
                                layout=lid))
        else:
            results.append(_res(True, "ok", "layout",
                                f"{lid}: {panel_count} 面板，槽面积 {total:.2f}",
                                layout=lid))
    return results


def _slot_mm(rect: list[float], layout: dict | None = None) -> tuple[float, float]:
    canvas = (layout or {}).get("canvas_mm") or PANEL_RULES["canvas_mm"]
    return rect[2] * canvas["width"], rect[3] * canvas["height"]


def _min_size(profile: dict, slot: dict) -> list[int] | None:
    size_class = slot.get("size_class", "standard")
    table = PANEL_RULES["min_panel_mm"].get(size_class, {})
    if profile.get("aspect") == "flat":
        return table.get("flat_strip")
    key = "min_panel_mm_compact" if size_class == "compact" else "min_panel_mm"
    if profile.get(key):
        return profile[key]
    return table.get(profile.get("weight"))


def _size_result(profile: dict, slot: dict, layout: dict | None = None) -> dict | None:
    rect = slot.get("rect")
    if not rect:
        return None
    required = _min_size(profile, slot)
    if not required:
        return None
    width, height = _slot_mm(rect, layout)
    if width + 0.5 >= required[0] and height + 0.5 >= required[1]:
        return None
    level = "error" if profile.get("weight") == "heavy" else "warn"
    return _res(
        False, level, "size",
        f"{slot.get('id')} 槽 {width:.0f}×{height:.0f} mm < {required[0]}×{required[1]} mm",
        slot=slot.get("id"), ref=profile.get("index"))


def _contain_area(profile: dict, slot: dict,
                  layout: dict | None = None) -> tuple[float, dict | None]:
    rect = slot.get("rect") or [0, 0, 1, 1]
    slot_area = rect[2] * rect[3]
    ratio = profile.get("aspect_ratio")
    if not ratio:
        return slot_area, _res(False, "warn", "aspect",
                               f"{slot.get('id')} 缺少 aspect_ratio，按满格计",
                               slot=slot.get("id"), ref=profile.get("index"))
    width, height = _slot_mm(rect, layout)
    content_w = min(width, height * ratio)
    content_h = content_w / ratio
    canvas = (layout or {}).get("canvas_mm") or PANEL_RULES["canvas_mm"]
    area = (content_w * content_h) / (canvas["width"] * canvas["height"])
    return area, None


def _fit_result(profile: dict, slot: dict, fit: str,
                layout: dict | None = None) -> dict | None:
    if fit == "contain":
        return None
    ratio = profile.get("aspect_ratio")
    if not ratio:
        return None
    rect = slot.get("rect")
    if not rect:
        return None
    width, height = _slot_mm(rect, layout)
    slot_ratio = width / height
    distortion = max(slot_ratio / ratio, ratio / slot_ratio)
    if distortion <= PANEL_RULES["distortion"]["warn"]:
        return None
    level = "error" if distortion > PANEL_RULES["distortion"]["max"] else "warn"
    return _res(
        False, level, "distortion",
        f"{slot.get('id')} 槽宽高比 {slot_ratio:.2f} vs 图 {ratio:.2f}，"
        f"偏差 {distortion:.2f}；改 fit=contain 或换版式",
        slot=slot.get("id"), ref=profile.get("index"))


def _axis_for(panel: dict, variable: str) -> str | None:
    axis = panel.get("axis") or {}
    for key in ("x", "y"):
        if axis.get(key) == variable:
            return key
    return None


def _adjacency(a: dict, b: dict) -> str | None:
    ra, rb = a.get("rect") or [0, 0, 0, 0], b.get("rect") or [0, 0, 0, 0]
    overlap_y = min(ra[1] + ra[3], rb[1] + rb[3]) - max(ra[1], rb[1])
    overlap_x = min(ra[0] + ra[2], rb[0] + rb[2]) - max(ra[0], rb[0])
    eps = 0.06
    if overlap_y > 0.05 and (abs(ra[0] + ra[2] - rb[0]) < eps
                             or abs(rb[0] + rb[2] - ra[0]) < eps):
        return "horizontal"
    if overlap_x > 0.05 and (abs(ra[1] + ra[3] - rb[1]) < eps
                             or abs(rb[1] + rb[3] - ra[1]) < eps):
        return "vertical"
    return None


def _shared_var_results(pairs: list[tuple[dict, dict]]) -> list[dict]:
    results = []
    for (panel_a, slot_a), (panel_b, slot_b) in itertools.combinations(pairs, 2):
        var_a, var_b = panel_a.get("shared_var"), panel_b.get("shared_var")
        if not var_a or var_a != var_b:
            continue
        axis_a, axis_b = _axis_for(panel_a, var_a), _axis_for(panel_b, var_b)
        if not axis_a or not axis_b:
            results.append(_res(False, "warn", "shared-var",
                                f"共享变量 {var_a} 缺少 axis 映射，无法检查方向",
                                ref=panel_a.get("ref")))
            continue
        if axis_a != axis_b:
            results.append(_res(
                False, "warn", "shared-var",
                f"共享变量 {var_a} 在 {panel_a.get('ref')} 是 {axis_a}、"
                f"在 {panel_b.get('ref')} 是 {axis_b}；转置一张或改上下布局",
                ref=panel_a.get("ref")))
            continue
        adjacency = _adjacency(slot_a, slot_b)
        if adjacency == "horizontal" and axis_a != "y":
            results.append(_res(
                False, "warn", "shared-var",
                f"{panel_a.get('ref')} 与 {panel_b.get('ref')} 左右相邻，"
                f"共享变量 {var_a} 却在 {axis_a} 轴；应让共享变量落在相邻竖边",
                ref=panel_a.get("ref")))
        elif adjacency == "vertical" and axis_a != "x":
            results.append(_res(
                False, "warn", "shared-var",
                f"{panel_a.get('ref')} 与 {panel_b.get('ref')} 上下相邻，"
                f"共享变量 {var_a} 却在 {axis_a} 轴；应让共享变量落在相邻横边",
                ref=panel_a.get("ref")))
    return results


def check_plan(path: str | Path) -> list[dict]:
    try:
        plan = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [_res(False, "error", "plan", f"读不了 plan：{exc}")]
    results = []
    if plan.get("mode") != "stitch":
        return [_res(False, "error", "plan",
                     f"mode={plan.get('mode')!r}；--plan 只收 stitch plan")]
    intent = plan.get("intent")
    if intent not in INTENTS:
        results.append(_res(False, "error", "intent",
                            f"intent={intent!r}；应为 {sorted(INTENTS)}"))
    layout_id = plan.get("layout")
    panels = plan.get("panels") or []
    if not 2 <= len(panels) <= 6:
        results.append(_res(False, "error", "panels",
                            f"panels={len(panels)}；stitch 只做 2–6 个面板"))
        return results
    if len(panels) >= 5 and not str(plan.get("overflow_reason") or "").strip():
        results.append(_res(
            False, "warn", "capacity",
            "5/6 拼是 overflow 版式；写 overflow_reason 说明 4 个为什么放不下"))
    if layout_id == "custom":
        valid_pairs = []
        for index, panel in enumerate(panels):
            if not _profile_for(panel.get("ref", "")):
                results.append(_res(False, "error", "ref",
                                    f"找不到图：{panel.get('ref')!r}"))
            else:
                valid_pairs.append((panel, {"id": panel.get("slot") or f"p{index}",
                                            "rect": None}))
        if intent in {"compare", "mixed"}:
            if plan.get("shared_scale") is not True:
                results.append(_res(
                    False, "warn", "shared-scale",
                    "多体对比应声明 shared_scale: true；若确实各自量程，改用 intent=showcase"))
            if plan.get("shared_legend") is not True:
                results.append(_res(
                    False, "warn", "shared-legend",
                    "多体对比应声明 shared_legend: true；同一编码只保留一个图例/色标"))
        if intent in {"views", "mixed"}:
            results += _shared_var_results(valid_pairs)
        results.append(_res(True, "ok", "layout",
                            "custom 版式：跳过槽位/尺寸自动校验，按面板规则目检"))
        return results
    layout = LAYOUT_BY_ID.get(layout_id)
    if not layout:
        results.append(_res(False, "error", "layout",
                            f"未知版式 {layout_id!r}；见 grammar/layouts.json"))
        return results
    if len(panels) != layout["panel_count"]:
        results.append(_res(False, "error", "panels",
                            f"panel 数 {len(panels)} != {layout_id} 的 "
                            f"{layout['panel_count']}"))
        return results

    slots = layout["slots"]
    slot_ids = [slot["id"] for slot in slots]
    explicit = any("slot" in panel for panel in panels)
    if explicit and not all("slot" in panel for panel in panels):
        results.append(_res(False, "error", "slot",
                            "slot 字段要么每个面板都写，要么都不写"))
        return results
    if explicit:
        assigned = [panel.get("slot") for panel in panels]
        if len(set(assigned)) != len(assigned) or set(assigned) != set(slot_ids):
            results.append(_res(False, "error", "slot",
                                f"slot 分配不完整/重复：{assigned}"))
            return results
        pairs = [(panel, slot) for panel in panels
                 for slot in slots if slot["id"] == panel.get("slot")]
    else:
        pairs = list(zip(panels, slots))

    heavy = 0
    aspects = []
    content_area = 0.0
    slot_area = sum(slot["rect"][2] * slot["rect"][3] for slot in slots)
    detail = any(panel.get("detail") for panel in panels)
    for panel, slot in pairs:
        ref = panel.get("ref", "")
        profile = _profile_for(ref)
        if not profile:
            results.append(_res(False, "error", "ref", f"找不到图：{ref!r}",
                                slot=slot.get("id")))
            continue
        weight = profile.get("weight")
        aspects.append(profile.get("aspect"))
        if weight not in (slot.get("weights") or []):
            results.append(_res(
                False, "error", "weight",
                f"{ref} 的 weight={weight} 不能放 {slot.get('id')} 槽；"
                f"该槽只收 {slot.get('weights')}",
                ref=ref, slot=slot.get("id")))
        if weight == "heavy":
            heavy += 1
        size = _size_result(profile, slot, layout)
        if size:
            results.append(size)
        fit = panel.get("fit", "contain")
        if fit not in {"contain", "redraw", "stretch"}:
            results.append(_res(False, "error", "fit",
                                f"{ref} fit={fit!r}；应为 contain/redraw/stretch",
                                ref=ref))
        if fit == "contain":
            area, issue = _contain_area(profile, slot, layout)
            content_area += area
            if issue:
                results.append(issue)
        else:
            content_area += slot["rect"][2] * slot["rect"][3]
            distortion = _fit_result(profile, slot, fit, layout)
            if distortion:
                results.append(distortion)

    max_heavy = layout["constraints"].get("max_heavy", 0)
    if heavy > max_heavy:
        if max_heavy == 0 and layout_id.startswith("S4"):
            reason = (f"{layout_id} 是 4 拼，禁止 heavy；"
                      "场图/热力图/3D 缩到 1/4 会读不清")
        else:
            reason = f"{layout_id} 最多 {max_heavy} 个 heavy，实际 {heavy}"
        results.append(_res(False, "error", "heavy", reason))

    requires = layout["constraints"].get("requires") or []
    if "all_flat" in requires:
        bad = [panel.get("ref") for panel, _ in pairs
               if _profile_for(panel.get("ref", ""))
               and _profile_for(panel.get("ref", "")).get("aspect") not in
               (None, "flat")]
        if bad:
            results.append(_res(False, "error", "aspect",
                                f"{layout_id} 要求全部 flat；{bad} 不是 flat"))
    if "band_flat" in requires:
        for panel, slot in pairs:
            if slot.get("kind") != "band":
                continue
            profile = _profile_for(panel.get("ref", ""))
            if profile and profile.get("aspect") not in (None, "flat"):
                results.append(_res(
                    False, "error", "aspect",
                    f"{slot.get('id')} 是横带，但 {panel.get('ref')} "
                    f"aspect={profile.get('aspect')}；改 S2_h/S3_1p2 或换 flat 图",
                    ref=panel.get("ref"), slot=slot.get("id")))
    band_min = layout["constraints"].get("band_min_aspect")
    if band_min:
        for panel, slot in pairs:
            if slot.get("kind") != "band":
                continue
            profile = _profile_for(panel.get("ref", ""))
            ratio = (profile or {}).get("aspect_ratio")
            if ratio is None:
                results.append(_res(False, "warn", "band",
                                    f"{slot.get('id')} 横带缺少 aspect_ratio，无法核对",
                                    ref=panel.get("ref"), slot=slot.get("id")))
            elif ratio < band_min:
                results.append(_res(
                    False, "error", "band",
                    f"{slot.get('id')} 横带要求宽高比 ≥{band_min}，"
                    f"{panel.get('ref')} 只有 {ratio:.2f}；改用 S2_v/S3_1p2",
                    ref=panel.get("ref"), slot=slot.get("id")))

    if intent in {"views", "mixed"}:
        if not layout["constraints"].get("equal_weight") and not heavy and not detail:
            results.append(_res(
                False, "warn", "equal-weight",
                f"{layout_id} 不是等权版式；{intent} 默认等权，"
                "除非有 heavy 或 detail 面板"))
        results += _shared_var_results(pairs)
    if intent in {"compare", "mixed"}:
        if plan.get("shared_scale") is not True:
            results.append(_res(
                False, "warn", "shared-scale",
                "多体对比应声明 shared_scale: true；若确实各自量程，改用 intent=showcase"))
        if plan.get("shared_legend") is not True:
            results.append(_res(
                False, "warn", "shared-legend",
                "多体对比应声明 shared_legend: true；同一编码只保留一个图例/色标"))
    if slot_area < PANEL_RULES["coverage"]["slot_min"]:
        results.append(_res(False, "warn", "coverage",
                            f"槽面积 {slot_area:.2f} < {PANEL_RULES['coverage']['slot_min']}；版式偏空"))
    if content_area and content_area < PANEL_RULES["coverage"]["content_min"]:
        results.append(_res(
            False, "warn", "coverage",
            f"有效内容覆盖 {content_area:.2f} < {PANEL_RULES['coverage']['content_min']}；"
            "面板里有大片留白，调比例或换版式"))
    if not results:
        results.append(_res(True, "ok", "plan", f"{layout_id} / {intent} 通过"))
    return results


def check_stitch_recipes() -> list[dict]:
    results = []
    for recipe in RECIPES["recipes"]:
        if recipe.get("mode") != "stitch":
            continue
        rid = recipe.get("id")
        intent = recipe.get("intent")
        if intent not in INTENTS:
            results.append(_res(False, "error", "recipe",
                                f"{rid}: intent={intent!r}", recipe=rid))
        layout_id = recipe.get("layout_id")
        if not layout_id:
            results.append(_res(False, "error", "recipe",
                                f"{rid}: 缺 layout_id", recipe=rid))
            continue
        panel_count = recipe.get("panel_count")
        if layout_id == "custom":
            if not (isinstance(panel_count, int) or panel_count == "dynamic"):
                results.append(_res(False, "error", "recipe",
                                    f"{rid}: panel_count={panel_count!r}",
                                    recipe=rid))
            else:
                results.append(_res(True, "ok", "recipe",
                                    f"{rid}: custom / {panel_count}", recipe=rid))
            continue
        layout = LAYOUT_BY_ID.get(layout_id)
        if not layout:
            results.append(_res(False, "error", "recipe",
                                f"{rid}: 未知 layout_id={layout_id!r}", recipe=rid))
            continue
        if panel_count != layout["panel_count"]:
            results.append(_res(False, "error", "recipe",
                                f"{rid}: panel_count={panel_count!r} != "
                                f"{layout_id} 的 {layout['panel_count']}",
                                recipe=rid))
            continue
        refs = []
        for req in recipe.get("requires") or []:
            refs += D_RE.findall(req)
        refs = list(dict.fromkeys(refs))
        profiles = []
        for ref in refs:
            profile = _profile_for(ref)
            if not profile:
                results.append(_res(False, "error", "recipe",
                                    f"{rid}: requires 未知 {ref}", recipe=rid))
            else:
                profiles.append(profile)
        if profiles:
            heavy = [p for p in profiles if p.get("weight") == "heavy"]
            if len(heavy) > layout["constraints"].get("max_heavy", 0):
                results.append(_res(
                    False, "error", "recipe",
                    f"{rid}: {len(heavy)} 个 heavy > {layout_id} 允许的 "
                    f"{layout['constraints'].get('max_heavy', 0)}",
                    recipe=rid))
            if "all_flat" in (layout["constraints"].get("requires") or []):
                bad = [p.get("index") for p in profiles
                       if p.get("aspect") not in (None, "flat")]
                if bad:
                    results.append(_res(False, "warn", "recipe",
                                        f"{rid}: {layout_id} 要求 all_flat；{bad} 不是",
                                        recipe=rid))
        results.append(_res(True, "ok", "recipe",
                            f"{rid}: {layout_id} / {intent}", recipe=rid))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pair", nargs=2, metavar=("A", "B"))
    ap.add_argument("--scan-overlay-ok", "--scan-overlay-with",
                    dest="scan_overlay_ok", action="store_true")
    ap.add_argument("--all-recipes", action="store_true")
    ap.add_argument("--plan", metavar="JSON")
    ap.add_argument("--layouts", action="store_true",
                    help="validate grammar/layouts.json")
    ap.add_argument("--strict", action="store_true",
                    help="also fail on warnings")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not (args.pair or args.scan_overlay_ok or args.all_recipes
            or args.plan or args.layouts):
        ap.error("give --pair, --scan-overlay-ok, --all-recipes, --plan or --layouts")

    results = []
    if args.pair:
        results.append(check_pair(*args.pair))
    if args.scan_overlay_ok:
        results += scan_overlay_ok()
    if args.all_recipes:
        results += check_recipes()
        results += check_stitch_recipes()
    if args.layouts:
        results += check_layouts()
    if args.plan:
        results += check_plan(args.plan)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for result in results:
            if result.get("level") == "skip":
                print(f"SKIP {result.get('recipe') or result.get('label') or ''}: "
                      f"{result['reason']}")
                continue
            tag = "OK  " if result.get("ok") else (
                "WARN" if result.get("level") == "warn" else "FAIL")
            label = result.get("label") or result.get("layout") or result.get("recipe") or ""
            if not label and result.get("a"):
                label = f"{result.get('a')} + {result.get('b')}"
            code = result.get("code") or ""
            print(f"{tag} {label} [{code}] {result.get('reason', '')}")
        fails = sum(1 for r in results if r.get("level") == "error")
        warns = sum(1 for r in results if r.get("level") == "warn")
        skips = sum(1 for r in results if r.get("level") == "skip")
        print(f"\nchecked={len(results)} fail={fails} warn={warns} skip={skips}")
    has_error = any(r.get("level") == "error" for r in results)
    has_warn = any(r.get("level") == "warn" for r in results)
    return 1 if has_error or (args.strict and has_warn) else 0


if __name__ == "__main__":
    raise SystemExit(main())
