# -*- coding: utf-8 -*-
"""Description-first template ranking.

The old pool filtered by ``claim_type × evidence_shape`` and then by
``required_fields``; a template whose *purpose* matched but whose data
contract did not was never seen.  This module scores a template by what it is
for (name/when/description/primitives) against what the claim says, with the
applicability annotation as a prior rather than a gate.  Data fit is handled
later by :mod:`adapt_panel`.

Tags are deliberately coarse: they describe the visual grammar (profile,
front, timeline, paired, ...), not the domain.  The claim side gets tags from
its statement, its evidence structures and its field names.
"""
from __future__ import annotations

from collections import Counter

# tag -> (terms, weight).  Specific grammar tags outweigh generic ones.
CONCEPTS: dict[str, tuple[tuple[str, ...], float]] = {
    "timeline": (("事件", "时刻", "先后", "阶段", "首次", "时间轴", "穿越",
                  "转折", "推进", "先后顺序"), 1.6),
    "front": (("前沿", "等值线", "阈值", "分区", "扫过", "边界", "锋",
               "已反应", "未反应"), 1.5),
    "profile": (("剖面", "径向", "沿半径", "梯度", "沿有序", "位置",
                 "剖面线", "切片"), 1.3),
    "baseline": (("基线", "对照", "参照", "基准", "参考线"), 1.1),
    "bars": (("柱", "权重", "强度", "贡献", "分量", "条"), 0.9),
    "paired": (("配对", "前后", "同一对象", "成对"), 1.6),
    "sensitivity": (("敏感性", "变体", "相对变化", "偏移", "扰动", "稳健",
                     "龙卷风"), 1.6),
    "convergence": (("收敛", "网格", "步长", "迭代", "平台"), 1.8),
    "composition": (("组成", "占比", "份额", "构成", "总量"), 1.4),
    "surface": (("响应面", "曲面", "地形", "流形", "3d", "三维"), 1.4),
    "mechanism": (("几何", "结构", "边界条件", "示意", "圆柱", "剖切",
                   "结构图", "截面"), 1.0),
    "calibration": (("预测", "观测", "残差", "一致性", "拟合", "r²"), 1.4),
    "correlation": (("相关", "联合", "两两"), 1.3),
    "network": (("网络", "节点", "关联", "和弦"), 1.2),
    "distribution": (("分布", "云雨", "小提琴", "箱线", "直方", "密度",
                      "山脊", "累计", "分位", "核密度"), 0.45),
    "ranking": (("排序", "排名", "类别", "指标", "逐项", "主效应"), 0.5),
    "contrast": (("对比", "差异", "组间", "高于", "低于"), 0.8),
    "field": (("场", "网格", "逐格", "二维", "热力", "等高线", "填色"), 0.4),
    "ordered": (("有序", "随时间", "时间窗", "多组", "逐层", "时程"), 0.6),
    "heatmap": (("热力", "矩阵", "色阶", "格点"), 0.5),
}

CLAIM_TYPE_TAGS = {
    "trend": ("ordered", "profile", "timeline"),
    "spatial_structure": ("field", "profile", "front"),
    "distribution_shift": ("distribution", "ordered"),
    "contrast": ("contrast", "paired"),
    "ranking": ("ranking", "bars"),
    "composition": ("composition", "bars"),
    "threshold_event": ("timeline", "front"),
    "sensitivity": ("sensitivity", "baseline", "ranking"),
    "convergence": ("convergence", "ordered"),
    "mechanism": ("mechanism", "profile"),
    "relationship": ("correlation", "network"),
    "response_surface": ("surface", "field"),
}

STRUCTURE_TAGS = {
    "grid": ("field", "heatmap"),
    "response_surface": ("surface", "field"),
    "series": ("profile", "ordered"),
    "event": ("timeline",),
    "groups": ("distribution", "ranking"),
    "paired": ("paired", "contrast"),
    "matrix": ("heatmap",),
    "distribution": ("distribution",),
}


def _hits(text: str, terms) -> int:
    return sum(1 for term in terms if term in text)


def tags_from_text(text: str) -> dict[str, int]:
    out: dict[str, int] = {}
    text = str(text)
    for tag, (terms, _weight) in CONCEPTS.items():
        count = _hits(text, terms)
        if count:
            out[tag] = count
    return out


def template_text(row: dict) -> str:
    parts = [row.get("name"), row.get("when"), row.get("description"),
             row.get("data_shape")]
    for key in ("primitives", "drawing_mode"):
        value = row.get(key)
        if isinstance(value, (list, tuple)):
            parts.extend(str(x) for x in value)
    return " ".join(str(x) for x in parts if x)


def template_tags(row: dict) -> dict[str, int]:
    return tags_from_text(template_text(row))


def _bundle_entries(claim: dict, figures: dict) -> list[dict]:
    out = []
    for ref in claim.get("evidence_refs") or []:
        if not isinstance(ref, dict):
            continue
        entry = figures.get(str(ref.get("bundle") or "")) or {}
        out.append({"ref": ref, "entry": entry,
                    "bundle": str(ref.get("bundle") or "")})
    return out


def claim_tags(claim: dict, figures: dict) -> dict[str, int]:
    parts = [str(claim.get("statement") or "")]
    for ref in claim.get("evidence_refs") or []:
        if not isinstance(ref, dict):
            continue
        parts.extend(str(k) for k in (ref.get("fields") or {}))
    tags = tags_from_text(" ".join(parts))
    for tag in CLAIM_TYPE_TAGS.get(str(claim.get("claim_type") or ""), ()):
        tags[tag] = tags.get(tag, 0) + 1
    for bundle in _bundle_entries(claim, figures):
        entry = bundle["entry"]
        for structure in entry.get("structures") or []:
            if not isinstance(structure, dict):
                continue
            for tag in STRUCTURE_TAGS.get(str(structure.get("kind") or ""), ()):
                tags[tag] = tags.get(tag, 0) + 1
        name = bundle["bundle"].lower()
        if "convergence" in name:
            tags["convergence"] = tags.get("convergence", 0) + 2
        if "sensitivity" in name:
            tags["sensitivity"] = tags.get("sensitivity", 0) + 2
        fields = entry.get("fields") or {}
        if "level" in fields:
            tags["front"] = tags.get("front", 0) + 1
        series = [key for key, meta in fields.items()
                  if isinstance(meta, dict) and "series" in (meta.get("roles") or [])]
        if len(series) >= 2:
            tags["profile"] = tags.get("profile", 0) + 1
            tags["ordered"] = tags.get("ordered", 0) + 1
    return tags


def overlap(claim: dict[str, int], template: dict[str, int]) -> tuple[float, list[str]]:
    score = 0.0
    hits = []
    for tag, count in claim.items():
        if tag not in template:
            continue
        weight = CONCEPTS[tag][1]
        # Repetition in a claim or template is a weak signal; cap it.
        score += weight * (1.0 + 0.25 * (min(count, 3) - 1)) \
            * (1.0 + 0.20 * (min(template[tag], 3) - 1))
        hits.append(tag)
    return score, hits


def score_row(row: dict, claim: dict, figures: dict, *,
              level: str = "", adapt_mode: str = "bind",
              family_rank: int | None = None) -> tuple[float, list[str]]:
    """Rank one template against one claim.  Higher is better."""
    claim_tag_map = claim_tags(claim, figures)
    score, hits = overlap(claim_tag_map, template_tags(row))
    reasons = ["intent:" + ",".join(hits[:6])] if hits else []
    if level == "hero":
        score += 2.2
        reasons.append("applicability:hero")
    elif level == "support":
        score += 0.7
        reasons.append("applicability:support")
    else:
        score -= 0.5
        reasons.append("applicability:none")
    bonus = {"bind": 0.5, "degrade": 0.35, "derive": 0.25,
             "synthesize": 0.1}.get(adapt_mode, 0.0)
    if bonus:
        score += bonus
        reasons.append(f"adapt:{adapt_mode}")
    if family_rank is not None and family_rank < 4:
        score += (0.6, 0.4, 0.2, 0.1)[family_rank]
        reasons.append(f"family_rank:{family_rank}")
    medium = str(row.get("medium") or "")
    score += {"panel": 0.3, "subfigure": 0.1, "figure": -0.6}.get(medium, 0.0)
    score += {"medium": 0.2, "light": 0.0, "heavy": -0.4}.get(
        str(row.get("weight") or "light"), 0.0)
    return round(score, 3), reasons


def top_tags(tags: dict[str, int], limit: int = 6) -> list[str]:
    return [tag for tag, _ in Counter(tags).most_common(limit)]
