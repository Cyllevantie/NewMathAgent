"""Validate a figure's explanation plan and its actual rendered object coverage."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .render_facts import anchor_valid

SCALE_KINDS = {"proportional", "schematic", "detail", "subsampled"}
KEYS = {"schema_version", "goal", "source_anchors", "requirements", "views", "scale_kind"}


def validate(figure, root=None):
    """Check the optional local schema, model anchors and panel references."""
    plan = figure.get("explanation")
    if "explanation" not in figure:
        return []
    if not isinstance(plan, dict):
        return ["explanation 必须是对象"]
    issues = []
    if type(plan.get("schema_version")) is not int or plan.get("schema_version") != 1:
        issues.append("explanation.schema_version 必须是 1")
    unknown = set(plan) - KEYS
    if unknown:
        issues.append("explanation 未知字段：" + ", ".join(sorted(unknown)))
    if not isinstance(plan.get("goal"), str) or not plan["goal"].strip():
        issues.append("explanation.goal 必须说明本图解释的关系")
    if not isinstance(plan.get("scale_kind"), str) or plan["scale_kind"] not in SCALE_KINDS:
        issues.append("explanation.scale_kind 必须是 proportional/schematic/detail/subsampled")
    anchors = plan.get("source_anchors")
    if not isinstance(anchors, list) or not anchors:
        issues.append("explanation.source_anchors 必须是非空数组")
    else:
        for index, anchor in enumerate(anchors):
            if not isinstance(anchor, dict) or not anchor.get("file") or not anchor.get("quote"):
                issues.append(f"explanation.source_anchors[{index}] 缺 file/quote")
            elif root is not None and not anchor_valid(root, anchor):
                issues.append(f"explanation.source_anchors[{index}] 模型原文锚点无效")
    raw_panels = figure.get("panels")
    panels = {str(p.get("panel_id")): p for p in (raw_panels if isinstance(raw_panels, list) else [])
              if isinstance(p, dict)}
    views = plan.get("views")
    if not isinstance(views, list) or not views:
        issues.append("explanation.views 必须是非空数组")
    else:
        seen = set()
        for view in views:
            if (not isinstance(view, dict) or not isinstance(view.get("id"), str)
                    or not view["id"].strip() or not isinstance(view.get("purpose"), str)
                    or not view["purpose"].strip()):
                issues.append("explanation.views 每项必须有 id/purpose/panel_ids")
                continue
            if set(view) - {"id", "purpose", "panel_ids"}:
                issues.append(f"explanation.views {view['id']} 含未知字段")
            if view["id"] in seen:
                issues.append(f"explanation.views 重复 id：{view['id']}")
            seen.add(view["id"])
            refs = view.get("panel_ids")
            if not isinstance(refs, list) or not refs or any(not isinstance(p, str) or p not in panels for p in refs):
                issues.append(f"explanation.views {view['id']} 引用了无效 panel_ids")
    requirements = plan.get("requirements")
    if not isinstance(requirements, list) or not requirements:
        issues.append("explanation.requirements 必须是非空数组")
        return issues
    seen = set()
    for requirement in requirements:
        if (not isinstance(requirement, dict) or not isinstance(requirement.get("id"), str)
                or not requirement["id"].strip() or not isinstance(requirement.get("statement"), str)
                or not requirement["statement"].strip()):
            issues.append("explanation.requirements 每项必须有 id/statement/realized_by")
            continue
        rid = requirement["id"]
        if set(requirement) - {"id", "statement", "realized_by"}:
            issues.append(f"explanation.requirements {rid} 含未知字段")
        if rid in seen:
            issues.append(f"explanation.requirements 重复 id：{rid}")
        seen.add(rid)
        refs = requirement.get("realized_by")
        if not isinstance(refs, list) or not refs:
            issues.append(f"explanation {rid} 必须关联实际绘制对象")
            continue
        for ref in refs:
            if (not isinstance(ref, dict) or not isinstance(ref.get("panel_id"), str)
                    or ref["panel_id"] not in panels):
                issues.append(f"explanation {rid} 引用了未知面板")
                continue
            if set(ref) - {"panel_id", "object_ids"}:
                issues.append(f"explanation {rid} realized_by 含未知字段")
            ids = ref.get("object_ids")
            if not isinstance(ids, list) or not ids or any(not isinstance(x, str) or not x.strip() for x in ids):
                issues.append(f"explanation {rid} object_ids 必须是非空字符串数组")
    return issues


def coverage(figure, root):
    """Compare a declared explanation with runtime records, without grading its science."""
    issues = validate(figure, root)
    if "explanation" not in figure:
        return {"status": "NOT_APPLICABLE", "issues": [], "reason": "no_explanation_contract"}
    if issues:
        return {"status": "FAIL", "issues": issues}
    fid = figure.get("figure_id")
    if not isinstance(fid, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", fid):
        return {"status": "FAIL", "issues": ["explanation 缺合法 figure_id"]}
    path = Path(root) / "figures" / f"{fid}.meta.json"
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"status": "UNVERIFIED", "issues": ["explanation 缺实际渲染 meta"]}
    if not isinstance(meta, dict):
        return {"status": "UNVERIFIED", "issues": ["explanation meta 必须是对象"]}
    if meta.get("schema_version") != 2:
        return {"status": "UNVERIFIED", "issues": ["explanation 需要 meta v2 的实际对象记录"]}
    if meta.get("figure_id") != fid:
        return {"status": "FAIL", "issues": ["explanation 渲染记录属于其他图"]}
    if meta.get("fixed_canvas") is False:
        return {"status": "UNVERIFIED", "issues": ["裁切预览没有固定画布对象坐标认证"]}
    facts = meta.get("render_facts") or {}
    if not isinstance(facts, dict) or facts.get("schema_version") != 1:
        return {"status": "UNVERIFIED", "issues": ["explanation 缺有效 render_facts 局部版本"]}
    artifacts = facts.get("artifacts") or {}
    if not isinstance(artifacts, dict) or not artifacts:
        issues.append("explanation 渲染记录缺成品哈希")
        artifacts = {}
    for name, expected in artifacts.items():
        asset = (path.parent / str(name)).resolve()
        if (name not in {f"{fid}.pdf", f"{fid}.png", f"{fid}.svg"}
                or not asset.is_relative_to(path.parent.resolve()) or not asset.is_file()
                or hashlib.sha256(asset.read_bytes()).hexdigest() != expected):
            issues.append(f"explanation 渲染记录与成品不一致：{name}")
    for suffix in (".pdf", ".png", ".svg"):
        asset = path.parent / (fid + suffix)
        if asset.is_file() and asset.name not in artifacts:
            issues.append(f"explanation 渲染记录未覆盖本图成品：{asset.name}")
    objects = {}
    raw_objects = facts.get("objects")
    if not isinstance(raw_objects, list):
        issues.append("explanation 渲染对象记录必须是数组")
        raw_objects = []
    for obj in raw_objects:
        if (isinstance(obj, dict) and isinstance(obj.get("panel_id"), str)
                and isinstance(obj.get("object_id"), str)
                and type(obj.get("visible")) is bool and type(obj.get("clipped")) is bool):
            objects.setdefault((obj.get("panel_id"), obj.get("object_id")), []).append(obj)
        else:
            issues.append("explanation 存在畸形的实际对象记录")
    for item in figure["explanation"]["requirements"]:
        for ref in item["realized_by"]:
            for ident in ref["object_ids"]:
                matches = objects.get((ref["panel_id"], ident), [])
                if not matches or not any(x.get("visible") and not x.get("clipped") for x in matches):
                    issues.append(f"explanation {item['id']} 未实际完整绘制 {ref['panel_id']}/{ident}")
    return {"status": "FAIL" if issues else "PASS", "issues": issues,
            "reason": "object_coverage_only; scientific_meaning_requires_review"}


def report_lines(figure):
    """Render the plan from its single source for the visual review report."""
    plan = figure.get("explanation") or {}
    if not plan:
        return []
    lines = ["", "- 解释目标：" + str(plan.get("goal") or ""),
             "- 比例口径：" + str(plan.get("scale_kind") or "")]
    for item in plan.get("requirements") or []:
        refs = [str(r.get("panel_id")) + "/" + ",".join(r.get("object_ids") or [])
                for r in item.get("realized_by") or []]
        lines.append(f"- 解释项 {item.get('id')}：{item.get('statement')}；对象 {'；'.join(refs)}")
    return lines
