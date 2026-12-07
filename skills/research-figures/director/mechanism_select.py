# -*- coding: utf-8 -*-
"""Select a mechanism schematic from a claim's description.

The 35 mechanism schematics are illustrations, not data plots.  Their purpose
text is the contract owner: when a claim is a mechanism/geometry claim, the
statement is matched against per-kind signatures and the winning kind becomes
a literal schematic IR (see :mod:`schematic_ir`).

This module is pure: it reads claim text and static signatures, never data
bundles, and never touches matplotlib.  A data claim is not a mechanism claim,
so it cannot acquire a schematic merely because a template slot is empty.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# kind -> atlas template.  One kind per template; the renderer draws the kind.
KIND_TEMPLATES = {
    "incline": "D82",
    "block": "D83",
    "pulley": "D84",
    "force_diagram": "D88",
    "flange": "D100",
    "concentric": "D108",
    "nozzle": "D107",
    "quarter_sphere": "D104",
    "spring": "D86",
    "connected_blocks": "D85",
    "cart": "D87",
    "three_force": "D89",
    "polar_rose": "D92",
    "cycloid": "D93",
    "conic_panels": "D90",
    "conic_section": "D91",
    "entity_graph": "D42",
    "cylinder_assembly": "D101",
    "radial_cylinder": "D109",
    "quadric3d": "D94",
    "transparent_cylinder": "D98",
    "oblique_section": "D102",
    "hollow_cylinder": "D103",
    "sphere_assembly": "D105",
    "quarter_sphere_section": "D106",
    "cylinder_section": "D99",
    "radial_control_volumes": "D130",
    "radial_fv_strip": "D131",
    "radial_fv_pair": "D110",
    "cylinder_radial_pair": "D114",
    "region_overlap": "D115",
    "coverage_layout": "D116",
    "sector_region": "D117",
    "route_map": "D118",
    "geometry_construction": "D119",
    "axonometric_sketch": "D129",
    "process_steps": "D125",
    "graph_count": "D145",
}

# Each term is (regex, weight, label).  Weights are deliberately redundant:
# a distinctive noun may stand alone (斜面, 喷管, 摆线), while a generic one
# (物块, 壁厚) must co-occur with another term to reach the threshold.
SIGNATURES = {
    "incline": ("D82", [
        (r"斜面", 2.0, "斜面"),
        (r"斜坡", 1.6, "斜坡"),
        (r"倾角", 1.2, "倾角"),
        (r"楔块|楔形", 1.4, "楔块"),
        (r"沿斜面", 1.2, "沿斜面"),
        (r"物块", 0.8, "物块"),
        (r"inclined\s+plane", 2.0, "inclined plane"),
        (r"\bramp\b", 1.2, "ramp"),
    ]),
    "block": ("D83", [
        (r"水平(地面|面|桌面)", 1.6, "水平面"),
        (r"支持力", 1.0, "支持力"),
        (r"摩擦力", 1.0, "摩擦力"),
        (r"推力", 1.0, "推力"),
        (r"物块", 0.8, "物块"),
        (r"水平方向", 0.6, "水平方向"),
        (r"block\s+on\s+(a\s+)?horizontal", 2.0, "block on horizontal"),
    ]),
    "pulley": ("D84", [
        (r"滑轮组", 2.5, "滑轮组"),
        (r"滑轮", 2.5, "滑轮"),
        (r"定滑轮", 1.0, "定滑轮"),
        (r"动滑轮", 1.0, "动滑轮"),
        (r"\bpulley\b", 2.0, "pulley"),
    ]),
    "cylinder_section": ("D99", [
        (r"二维剖面", 1.8, "二维剖面"),
        (r"沿轴线剖", 1.8, "沿轴线剖"),
        (r"纵剖", 1.6, "纵剖"),
        (r"壁厚", 1.4, "壁厚"),
        (r"空心圆筒", 1.2, "空心圆筒"),
        (r"内径", 1.0, "内径"),
        (r"外径", 1.0, "外径"),
        (r"tube\s+section", 1.4, "tube section"),
    ]),
    "force_diagram": ("D88", [
        (r"受力分析", 2.2, "受力分析"),
        (r"受力图", 2.0, "受力图"),
        (r"受力示意", 1.6, "受力示意"),
        (r"力的?箭头", 1.4, "力箭头"),
        (r"合力", 1.2, "合力"),
        (r"多个力", 1.0, "多个力"),
        (r"free\s*body", 2.0, "free body"),
    ]),
    "flange": ("D100", [
        (r"法兰", 2.5, "法兰"),
        (r"螺栓孔", 2.2, "螺栓孔"),
        (r"均布孔", 1.8, "均布孔"),
        (r"圆盘零件", 1.2, "圆盘零件"),
        (r"\bflange\b", 2.0, "flange"),
    ]),
    "concentric": ("D108", [
        (r"多层圆筒", 2.2, "多层圆筒"),
        (r"同心", 1.8, "同心"),
        (r"同心环", 1.8, "同心环"),
        (r"各层壁厚", 1.8, "各层壁厚"),
        (r"多层壁", 1.6, "多层壁"),
        (r"concentric", 1.8, "concentric"),
    ]),
    "nozzle": ("D107", [
        (r"喷管", 2.5, "喷管"),
        (r"收敛.?扩张", 2.2, "收敛-扩张"),
        (r"喷嘴", 2.0, "喷嘴"),
        (r"拉瓦尔", 2.0, "拉瓦尔"),
        (r"喉部", 1.8, "喉部"),
        (r"\bnozzle\b", 2.0, "nozzle"),
        (r"\bthroat\b", 1.4, "throat"),
    ]),
    "quarter_sphere": ("D104", [
        (r"球.{0,8}四分之一|四分之一.{0,8}球", 2.2, "球体四分之一"),
        (r"球体剖切", 2.0, "球体剖切"),
        (r"球面经纬", 1.6, "球面经纬线"),
        (r"球心", 1.0, "球心"),
        (r"quarter\s+sphere", 2.0, "quarter sphere"),
    ]),
    "spring": ("D86", [
        (r"弹簧", 2.5, "弹簧"),
        (r"振子", 2.0, "振子"),
        (r"简谐", 1.8, "简谐"),
        (r"回复力", 1.3, "回复力"),
        (r"平衡位置", 1.2, "平衡位置"),
        (r"spring\s+oscillator", 1.8, "spring oscillator"),
    ]),
    "connected_blocks": ("D85", [
        (r"连接体", 2.4, "连接体"),
        (r"桌边滑轮", 1.8, "桌边滑轮"),
        (r"两物块", 1.6, "两物块"),
        (r"绳连接", 1.4, "绳连接"),
        (r"加速度", 0.8, "加速度"),
        (r"connected\s+bodies", 1.8, "connected bodies"),
    ]),
    "cart": ("D87", [
        (r"小车", 2.2, "小车"),
        (r"小车运动", 1.6, "小车运动"),
        (r"速度箭头", 1.6, "速度箭头"),
        (r"位移标记", 1.4, "位移标记"),
        (r"轨道", 1.4, "轨道"),
        (r"\bcart\b", 1.8, "cart"),
    ]),
    "three_force": ("D89", [
        (r"三力平衡", 2.4, "三力平衡"),
        (r"两根绳", 1.8, "两根绳"),
        (r"悬挂", 1.8, "悬挂"),
        (r"静力平衡", 1.8, "静力平衡"),
        (r"汇于", 1.4, "汇于"),
        (r"three.?force", 1.6, "three force"),
    ]),
    "polar_rose": ("D92", [
        (r"极坐标", 2.4, "极坐标"),
        (r"心脏线", 2.0, "心脏线"),
        (r"极角", 1.6, "极角"),
        (r"极轴", 1.4, "极轴"),
        (r"\bpolar\b", 1.4, "polar"),
        (r"rose\s+curve", 1.8, "rose curve"),
    ]),
    "cycloid": ("D93", [
        (r"摆线", 2.6, "摆线"),
        (r"滚动圆", 1.8, "滚动圆"),
        (r"滚轮", 1.6, "滚轮"),
        (r"滚动轨迹", 1.6, "滚动轨迹"),
        (r"圆周上一点", 1.4, "圆周上一点"),
        (r"\bcycloid\b", 2.0, "cycloid"),
    ]),
    "conic_panels": ("D90", [
        (r"圆锥曲线", 2.4, "圆锥曲线"),
        (r"椭圆", 1.0, "椭圆"),
        (r"抛物线", 1.0, "抛物线"),
        (r"双曲线", 1.0, "双曲线"),
        (r"conic\s+sections?", 1.8, "conic sections"),
    ]),
    "conic_section": ("D91", [
        (r"圆锥截面", 2.4, "圆锥截面"),
        (r"双圆锥", 2.0, "双圆锥"),
        (r"斜截面", 1.4, "斜截面"),
        (r"截面曲线", 1.2, "截面曲线"),
        (r"conic\s+section", 1.8, "conic section"),
    ]),
    "entity_graph": ("D42", [
        (r"实体关系", 2.4, "实体关系"),
        (r"结构关系", 1.6, "结构关系"),
        (r"变量关系", 1.6, "变量关系"),
        (r"关系图", 1.2, "关系图"),
        (r"流程", 1.0, "流程"),
        (r"边界条件", 1.0, "边界条件"),
        (r"entity\s+graph", 1.6, "entity graph"),
    ]),
    "cylinder_assembly": ("D101", [
        (r"圆筒外观", 2.0, "圆筒外观"),
        (r"外观整体", 1.6, "外观整体"),
        (r"不剖切", 1.6, "不剖切"),
        (r"渐变", 1.2, "渐变"),
        (r"cylinder\s+exterior", 1.8, "cylinder exterior"),
    ]),
    "radial_cylinder": ("D109", [
        (r"径向场", 2.6, "径向场"),
        (r"圆柱体径向", 2.4, "圆柱体径向"),
        (r"径向(湿度|温度|浓度)", 2.0, "径向物理场"),
        (r"几何与场", 1.6, "几何与场"),
        (r"纵剖", 1.6, "纵剖"),
        (r"radial\s+field", 1.8, "radial field"),
    ]),
    "quadric3d": ("D94", [
        (r"二次曲面", 2.6, "二次曲面"),
        (r"单叶双曲面", 2.2, "单叶双曲面"),
        (r"双叶双曲面", 2.2, "双叶双曲面"),
        (r"椭圆抛物面", 2.0, "椭圆抛物面"),
        (r"双曲抛物面", 2.0, "双曲抛物面"),
        (r"抛物面", 1.2, "抛物面"),
        (r"\bquadric\b", 2.0, "quadric"),
    ]),
    "transparent_cylinder": ("D98", [
        (r"透明线框", 2.2, "透明线框"),
        (r"开窗", 1.8, "开窗"),
        (r"内部贯通", 1.8, "内部贯通"),
        (r"内部结构", 1.4, "内部结构"),
        (r"三维外形", 1.4, "三维外形"),
        (r"transparent", 1.2, "transparent"),
    ]),
    "oblique_section": ("D102", [
        (r"圆柱斜切", 2.6, "圆柱斜切"),
        (r"斜切", 2.2, "斜切"),
        (r"斜截面", 2.0, "斜截面"),
        (r"斜平面", 1.6, "斜平面"),
        (r"oblique\s+section", 2.0, "oblique section"),
    ]),
    "hollow_cylinder": ("D103", [
        (r"空心圆筒", 1.8, "空心圆筒"),
        (r"开窗", 1.4, "开窗"),
        (r"内孔", 1.4, "内孔"),
        (r"壁厚", 1.2, "壁厚"),
        (r"hollow\s+cylinder", 1.8, "hollow cylinder"),
    ]),
    "sphere_assembly": ("D105", [
        (r"半球壳", 2.6, "半球壳"),
        (r"球壳", 2.0, "球壳"),
        (r"内外球面", 2.0, "内外球面"),
        (r"hemisphere", 1.8, "hemisphere"),
    ]),
    "quarter_sphere_section": ("D106", [
        (r"圆环体", 2.6, "圆环体"),
        (r"圆环剖切", 2.2, "圆环剖切"),
        (r"环面", 2.0, "环面"),
        (r"管径", 1.6, "管径"),
        (r"环半径", 1.4, "环半径"),
        (r"\btorus\b", 2.0, "torus"),
    ]),
    "radial_control_volumes": ("D130", [
        (r"控制体", 2.4, "控制体"),
        (r"径向离散", 2.2, "径向离散"),
        (r"环形微元", 2.0, "环形微元"),
        (r"圆截面", 1.2, "圆截面"),
        (r"同心圆", 1.2, "同心圆"),
        (r"annular\s+control", 2.0, "annular control volume"),
    ]),
    "radial_fv_strip": ("D131", [
        (r"有限体积", 2.4, "有限体积"),
        (r"半径展开", 2.2, "半径展开"),
        (r"一维网格", 2.0, "一维网格"),
        (r"展开", 1.2, "展开"),
        (r"节点", 0.9, "节点"),
        (r"finite\s+volume", 2.0, "finite volume"),
    ]),
    "radial_fv_pair": ("D110", [
        (r"径向离散", 2.0, "径向离散"),
        (r"控制体", 1.6, "控制体"),
        (r"有限体积", 1.8, "有限体积"),
        (r"展开", 1.0, "展开"),
        (r"网格离散", 1.4, "网格离散"),
        (r"圆截面", 0.8, "圆截面"),
    ]),
    "cylinder_radial_pair": ("D114", [
        (r"圆柱几何", 2.2, "圆柱几何"),
        (r"径向截面", 2.4, "径向截面"),
        (r"传递方向", 2.0, "传递方向"),
        (r"热量传入", 1.8, "热量传入"),
        (r"水分传出", 1.8, "水分传出"),
        (r"热空气", 1.2, "热空气"),
        (r"环形微元", 1.0, "环形微元"),
        (r"cylinder.*(radial|section)", 2.0, "cylinder radial"),
    ]),
    "region_overlap": ("D115", [
        (r"公共区域", 2.4, "公共区域"),
        (r"交集", 2.2, "交集"),
        (r"交叠", 2.0, "交叠"),
        (r"重叠区域", 2.0, "重叠区域"),
        (r"同时满足", 1.8, "同时满足"),
        (r"排除后", 1.6, "排除后"),
        (r"韦恩|venn", 2.0, "Venn"),
        (r"共同覆盖", 1.8, "共同覆盖"),
    ]),
    "coverage_layout": ("D116", [
        (r"覆盖圆", 2.6, "覆盖圆"),
        (r"覆盖半径", 2.4, "覆盖半径"),
        (r"布点|站点布局", 2.2, "布点"),
        (r"站点", 1.6, "站点"),
        (r"目标区域", 1.2, "目标区域"),
        (r"凸包", 2.0, "凸包"),
        (r"覆盖范围", 1.8, "覆盖范围"),
        (r"环形扫描", 1.6, "环形扫描"),
        (r"coverage\s+(layout|radius)", 2.0, "coverage layout"),
    ]),
    "sector_region": ("D117", [
        (r"扇形|扇区", 2.6, "扇形"),
        (r"张角", 2.2, "张角"),
        (r"方位角", 2.0, "方位角"),
        (r"可行方向", 2.0, "可行方向"),
        (r"环带", 1.8, "环带"),
        (r"角度范围", 1.8, "角度范围"),
        (r"扇面", 1.6, "扇面"),
        (r"sector|angular\s+range", 2.0, "sector"),
    ]),
    "route_map": ("D118", [
        (r"路径规划", 2.6, "路径规划"),
        (r"访问顺序", 2.2, "访问顺序"),
        (r"巡回|航迹", 2.2, "巡回航迹"),
        (r"清扫路径", 2.0, "清扫路径"),
        (r"移动路径", 2.0, "移动路径"),
        (r"路线", 1.6, "路线"),
        (r"路径", 1.2, "路径"),
        (r"route|trajectory", 1.8, "route"),
    ]),
    "geometry_construction": ("D119", [
        (r"几何构造", 2.4, "几何构造"),
        (r"辅助线", 2.2, "辅助线"),
        (r"垂足|垂线", 2.2, "垂足"),
        (r"切线|相切", 2.0, "切线"),
        (r"角平分线", 1.8, "角平分线"),
        (r"相似三角形", 1.8, "相似三角形"),
        (r"几何关系", 1.6, "几何关系"),
        (r"投影", 1.0, "投影"),
        (r"construction|tangent", 1.6, "construction"),
    ]),
    "process_steps": ("D125", [
        (r"分步|逐步", 2.2, "分步"),
        (r"流程", 1.8, "流程"),
        (r"步骤", 1.8, "步骤"),
        (r"策略实施", 2.0, "策略实施"),
        (r"先.*再.*最后", 1.8, "先再最后"),
        (r"step\s+by\s+step", 1.8, "step by step"),
    ]),
    "graph_count": ("D145", [
        (r"图论|图的(计数|枚举)", 2.2, "图论计数"),
        (r"同构|子图|连通图|简单图", 1.6, "图结构"),
        (r"小图", 1.2, "小图"),
        (r"枚举|计数|分类讨论|情形", 1.0, "枚举计数"),
        (r"顶点|节点|边", 0.6, "图要素"),
        (r"\bgraph\b|enumeration", 1.2, "graph"),
    ]),
    "axonometric_sketch": ("D129", [
        (r"轴测", 2.6, "轴测"),
        (r"三维示意", 2.4, "三维示意"),
        (r"空间几何", 2.2, "空间几何"),
        (r"斜投影", 2.2, "斜投影"),
        (r"三维点|空间点", 1.8, "三维点"),
        (r"法向|法向量", 1.2, "法向"),
        (r"axonometric|oblique\s+projection", 2.0, "axonometric"),
    ]),
}

MIN_SCORE = 1.6


def claim_text(claim: dict) -> str:
    """The semantic text a mechanism claim exposes, in priority order."""
    parts = [str((claim or {}).get("statement") or "")]
    for key in ("description", "mechanism", "visual_intent"):
        value = (claim or {}).get(key)
        if isinstance(value, str) and value.strip():
            parts.append(value)
    for ref in (claim or {}).get("evidence_refs") or []:
        if not isinstance(ref, dict):
            continue
        fields = ref.get("fields")
        if isinstance(fields, dict):
            parts.extend(str(name) for name in fields)
    return " ".join(parts)


def is_mechanism_claim(claim: dict) -> bool:
    """True for claims whose evidence is a sketch-level mechanism, not data.

    A mechanism claim either says so in ``claim_type`` or carries geometry
    evidence.  Data claims must never take this path, otherwise a schematic
    would be padding rather than evidence.
    """
    if str((claim or {}).get("claim_type") or "") == "mechanism":
        return True
    if str((claim or {}).get("evidence_shape") or "") == "geometry":
        return True
    for ref in (claim or {}).get("evidence_refs") or []:
        if isinstance(ref, dict) and str(ref.get("structure") or "") in {
                "geometry", "schematic"}:
            return True
    return False


def select_for_text(text: str, profiles: dict | None = None, *,
                    limit: int = 3, min_score: float = MIN_SCORE) -> list[dict]:
    """Rank schematic kinds against free text (claim or method description)."""
    text = str(text or "")
    matches = []
    for kind, (template, terms) in SIGNATURES.items():
        if profiles is not None and template not in profiles:
            continue
        score = 0.0
        hits = []
        for pattern, weight, label in terms:
            if re.search(pattern, text, re.IGNORECASE):
                score += float(weight)
                hits.append(label)
        if score >= float(min_score):
            matches.append({"kind": kind, "template": template,
                            "score": round(score, 2), "hits": hits})
    matches.sort(key=lambda item: (-item["score"], item["template"]))
    return matches[:max(1, int(limit))]


def select(claim: dict, profiles: dict | None = None, *,
           limit: int = 3, min_score: float = MIN_SCORE) -> list[dict]:
    """Rank schematic kinds against one claim's description.

    Returns ``[{kind, template, score, hits}]`` best first.  No match means
    the claim needs prose or a different evidence form, not a decorated
    schematic; callers should keep the candidate pool empty in that case.
    """
    if not is_mechanism_claim(claim):
        return []
    return select_for_text(claim_text(claim), profiles, limit=limit, min_score=min_score)


def signature_templates() -> dict[str, str]:
    """kind -> template, for coverage checks against the profile registry."""
    return dict(KIND_TEMPLATES)


def select_scene_for_text(text: str, *, limit: int = 2) -> list[dict]:
    """Rank ``custom:scene`` presets against free text."""
    try:
        import scene_compiler
    except ImportError:
        here = Path(__file__).resolve().parent
        if str(here) not in sys.path:
            sys.path.insert(0, str(here))
        try:
            import scene_compiler
        except ImportError:
            return []
    raw = scene_compiler.select_scene({"statement": str(text or "")}, limit=limit)
    return [
        {
            "id": str(item.get("id") or ""),
            "score": float(item.get("score") or 0.0),
            "hits": list(item.get("hits") or []),
            "core": list(item.get("core") or []),
            "file": str(item.get("file") or ""),
        }
        for item in raw
    ]


_THREE_D_TEMPLATES = frozenset({"D94", "D98", "D101", "D102", "D103", "D104", "D105", "D106", "D109"})

FRICTION_TRIGGERS: list[tuple[str, str, str]] = [
    ("spatial_boundary",
     r"空间|几何|多区域|移动边界|控制体|截面|接触角|覆盖|交集|边界条件|区域|多边形|圆环|圆柱|球壳|"
     r"\b(spatial|geometry|boundary|interface|control\s+volume|coverage|intersection)\b",
     "空间几何 / 边界条件不直观"),
    ("non_trivial_discretization",
     r"离散|有限体积|有限元|坐标变换|坐标映射|贴体网格|自适应步长|网格划分|半控制体|无量纲坐标|xi\s*=|"
     r"\b(discretiz|finite\s+volume|finite\s+element|mesh|coordinate\s+transform|adaptive\s+step)\b",
     "非平凡离散化或坐标映射"),
    ("coupled_feedback",
     r"耦合|反馈|闭环|双场|状态切换|相互驱动|迭代耦合|"
     r"\b(coupl|feedback|closed[\s-]+loop|state\s+switch)\b",
     "多变量耦合 / 反馈回路"),
    ("added_code_algorithm",
     r"多阶段|混合启发|启发式|重加权|采样|分支|迭代收敛|退火|遗传|粒子群|剪枝|动态规划|"
     r"\b(multi[\s-]stage|heuristic|reweight|iterative|branching|metaheuristic|annealing)\b",
     "代码阶段新引入或复杂/迭代/分支算法"),
    ("layered_architecture",
     r"双层规划|主从博弈|多代理|分层|嵌套|协同框架|上下层|"
     r"\b(bi[\s-]?level|stackelberg|multi[\s-]?agent|hierarchical|nested)\b",
     "多层嵌套模型架构"),
]


def _method_text(method: dict) -> str:
    parts = [
        str(method.get("name") or ""),
        str(method.get("kind") or ""),
        str(method.get("statement") or ""),
        str(method.get("implemented_as") or ""),
        str(method.get("note") or ""),
    ]
    for key in ("objects", "relations", "equations"):
        vals = method.get(key) or []
        if isinstance(vals, str):
            parts.append(vals)
        elif isinstance(vals, list):
            parts.extend(str(v) for v in vals if v)
    return " ".join(p for p in parts if p)


def classify_friction_triggers(method: dict, *, from_added: bool = False) -> list[str]:
    """Identify which of the 5 comprehension-friction triggers apply to a method."""
    text = _method_text(method)
    triggers: list[str] = []
    if from_added or str(method.get("status") or "") == "added_in_code":
        triggers.append("added_code_algorithm")
    for tid, pattern, _ in FRICTION_TRIGGERS:
        if tid in triggers:
            continue
        if re.search(pattern, text, re.IGNORECASE):
            triggers.append(tid)
    return triggers


_SCENE_SKELETON = {
    "design": {"axes": False, "legend": True, "legend_explicit": True},
    "objects": [
        {"id": "A", "type": "circle", "center": [0, 0], "r": 2, "role": "base", "legend_label": "Region A"},
        {"id": "B", "type": "circle", "center": [1.5, 0], "r": 2, "role": "secondary", "legend_label": "Region B"},
        {"id": "AB", "type": "intersection", "of": ["A", "B"], "role": "result", "legend_label": "Feasible overlap"},
    ],
}


def suggest_from_methods(methods_doc: dict | None, notes_doc: dict | None = None, *,
                         profiles: dict | None = None, limit: int = 3) -> dict:
    """Scan ``METHODS.json`` + ``IMPLEMENTATION_NOTES.json`` (including ``added_methods``)
    and recommend schematic templates, ``custom:scene`` presets, or ``draw.io`` blocks."""
    notes_by_id: dict[str, dict] = {}
    for row in ((notes_doc or {}).get("notes") or []):
        if isinstance(row, dict) and row.get("method_id"):
            notes_by_id[str(row["method_id"])] = row

    entries: list[tuple[dict, bool, str]] = []
    for row in ((methods_doc or {}).get("methods") or []):
        if isinstance(row, dict) and row.get("method_id"):
            merged = dict(row)
            note = notes_by_id.get(str(row["method_id"]))
            if note:
                merged.setdefault("status", note.get("status"))
                merged.setdefault("implemented_as", note.get("implemented_as"))
                merged.setdefault("note", note.get("note"))
            entries.append((merged, False, "METHODS.json"))

    for row in ((notes_doc or {}).get("added_methods") or []):
        if isinstance(row, dict) and row.get("method_id"):
            merged = dict(row)
            note = notes_by_id.get(str(row["method_id"]))
            if note:
                merged.setdefault("status", note.get("status"))
                merged.setdefault("implemented_as", note.get("implemented_as"))
                merged.setdefault("note", note.get("note"))
            entries.append((merged, True, "IMPLEMENTATION_NOTES.json:added_methods"))

    suggestions: list[dict] = []
    for method, from_added, source in entries:
        text = _method_text(method)
        triggers = classify_friction_triggers(method, from_added=from_added)
        t_matches = select_for_text(text, profiles, limit=limit)
        s_matches = select_scene_for_text(text, limit=2)

        top_tpl = t_matches[0]["template"] if t_matches else ""
        if top_tpl in _THREE_D_TEMPLATES:
            route = "physical3d"
        elif s_matches:
            route = "custom:scene"
        elif t_matches:
            route = "atlas_schematic"
        elif any(tr in ("spatial_boundary", "non_trivial_discretization") for tr in triggers):
            route = "custom:scene"
        elif any(tr in ("added_code_algorithm", "coupled_feedback", "layered_architecture") for tr in triggers):
            route = "drawio_block"
        else:
            route = "skip_candidate"

        item = {
            "method_id": str(method.get("method_id") or ""),
            "name": str(method.get("name") or ""),
            "problem": str(method.get("problem") or ""),
            "source": source,
            "triggers": triggers,
            "recommended_route": route,
            "template_matches": t_matches,
            "scene_matches": s_matches,
        }
        if route == "custom:scene":
            if s_matches:
                item["scene_preset"] = s_matches[0].get("file") or s_matches[0].get("id")
            else:
                item["scene_skeleton"] = _SCENE_SKELETON
        suggestions.append(item)

    suggested_count = sum(1 for s in suggestions if s["recommended_route"] != "skip_candidate")
    return {
        "schema_version": 1,
        "method_count": len(suggestions),
        "suggested_count": suggested_count,
        "suggestions": suggestions,
    }


def _load_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _markdown_report(doc: dict) -> str:
    lines = [
        "# 机理与几何示意图主动扫描（METHODS + IMPLEMENTATION_NOTES）",
        "",
        f"- 扫描方法数：{doc['method_count']}，建议出图/评估数：{doc['suggested_count']}",
        "",
        "| method_id | 来源 | 触发器 | 推荐路线 | 候选模板 / Scene |",
        "|---|---|---|---|---|",
    ]
    for s in doc.get("suggestions") or []:
        trig = ", ".join(s.get("triggers") or []) or "—"
        tpls = [f"{m['template']}({m['kind']})" for m in (s.get("template_matches") or [])[:2]]
        scns = [f"scene:{m['id']}" for m in (s.get("scene_matches") or [])[:1]]
        cands = ", ".join(tpls + scns) or "—"
        lines.append(
            f"| {s['method_id']} | {s['source']} | {trig} | {s['recommended_route']} | {cands} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Scan METHODS.json + IMPLEMENTATION_NOTES.json for mechanism/geometry diagrams.")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--methods", default="reports/METHODS.json")
    ap.add_argument("--notes", default="reports/IMPLEMENTATION_NOTES.json")
    ap.add_argument("--out", help="Write JSON output to file")
    ap.add_argument("--markdown", action="store_true", help="Print Markdown summary to stdout")
    ap.add_argument("--quiet", action="store_true", help="Suppress stdout")
    args = ap.parse_args(argv)

    root = args.root
    m_path = Path(args.methods) if Path(args.methods).is_absolute() else root / args.methods
    n_path = Path(args.notes) if Path(args.notes).is_absolute() else root / args.notes
    doc = suggest_from_methods(_load_json(m_path), _load_json(n_path))

    if args.out:
        out_path = Path(args.out) if Path(args.out).is_absolute() else root / args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.quiet:
        if args.markdown:
            print(_markdown_report(doc))
        else:
            print(json.dumps(doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
