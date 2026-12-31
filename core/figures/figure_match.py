"""Bilingual template and scientific chart catalog scoring matcher for figure selection."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.figures.template_ast import match_query_primitives

_FIGURES_DIR = Path(__file__).resolve().parent
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_STANDALONE_SCRIPT_CACHE: dict[str, bool] = {}
_TEMPLATE_METRICS_CACHE: dict[str, tuple[float, float, int]] = {}
_JSON_CATALOG_CACHE: dict[tuple[str, str], tuple[int, int, list[dict[str, Any]]]] = {}
_CHART_BY_ID_CACHE: dict[str, tuple[int, int, dict[str, dict[str, Any]]]] = {}
_PREPARED_CATALOG_CACHE: dict[str, tuple[int, int, list[dict[str, Any]]]] = {}


def is_standalone_chart_script(ch: dict[str, Any], figures_dir: Path | None = None) -> bool:
    """Return True if a chart catalog entry's Python script is self-contained Matplotlib without external atlas_runtime deps."""
    base = figures_dir or _FIGURES_DIR
    script_rel = str(ch.get("script_file") or f"chart_templates/{ch.get('id', '')}.py").strip()
    if not script_rel:
        return False
    cache_key = f"{base.resolve()}::{script_rel}"
    cached = _STANDALONE_SCRIPT_CACHE.get(cache_key)
    if cached is not None:
        return cached
    path = (base / script_rel).resolve()
    allowed_root = (base / "chart_templates").resolve()
    if allowed_root not in path.parents or not path.is_file():
        _STANDALONE_SCRIPT_CACHE[cache_key] = False
        return False
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        _STANDALONE_SCRIPT_CACHE[cache_key] = False
        return False
    ok = ("atlas_runtime" not in text) and ("atlas_lib" not in text) and ("matplotlib" in text)
    _STANDALONE_SCRIPT_CACHE[cache_key] = ok
    return ok

_EN_STOPWORDS = frozenset({
    "the", "and", "for", "with", "from", "that", "this", "into", "over", "under",
    "chart", "figure", "plot", "diagram", "graph", "fig", "vs", "of", "to", "in",
    "on", "by", "at", "as", "an", "or", "is", "are", "be", "via", "using",
})

_EN_GENERIC_TERMS = frozenset({
    "data", "model", "models", "result", "results", "method", "methods", "analysis",
    "system", "comparison", "compare", "framework", "flow", "process", "structure",
    "evaluation", "performance", "study", "overview", "design", "general",
})

_CN_EDGE_STOPS = frozenset(
    "的和与及在对为由从到中下上将把被以等各其该本总一二三四个类种项第之所而或即若"
)

_CN_STOPWORDS = frozenset({
    "基于", "以及", "及其", "通过", "采用", "进行", "实现", "主要", "不同", "关于",
    "针对", "综合", "研究", "问题", "方法", "结果", "过程", "分析", "展示", "表示",
    "用于", "利用", "结合", "根据", "应用", "情况", "条件", "水平", "程度", "方面",
    "学术", "科研", "论文", "图鉴", "模板",
})

_CN_GENERIC_TERMS = frozenset({
    "规划", "模型", "数据", "系统", "评价", "参数", "指标", "特征", "效果", "优化",
    "框架", "流程", "结构", "方案", "机制", "对比", "变化", "关系", "预测", "计算",
    "实验", "检验", "策略", "目标", "影响", "评估", "表现", "能力", "场景", "任务",
})

# Compact bilingual domain-synonym expansion: bridges common paper terms to catalog terminology.
# Each entry maps trigger substrings (checked in lowercased query) to (expanded_term, weight) pairs.
_SYNONYM_RULES: tuple[tuple[tuple[str, ...], tuple[tuple[str, float], ...]], ...] = (
    (
        ("堆叠", "堆积", "构成", "组成", "占比", "成本结构", "费用构成", "分项成本", "分解", "stacked", "composition"),
        (("堆叠", 0.9), ("堆积", 0.9), ("组成", 0.8), ("构成", 0.8), ("stacked", 0.85), ("composition", 0.75), ("瀑布", 0.65), ("waterfall", 0.6)),
    ),
    (
        ("瀑布", "增减贡献", "因素分解", "增量", "桥接", "waterfall"),
        (("瀑布", 1.0), ("waterfall", 0.95), ("贡献", 0.7)),
    ),
    (
        ("前后", "政策前后", "限行前后", "哑铃", "结构变化", "变化对比", "增减对比", "dumbbell", "diverging", "before"),
        (("哑铃", 0.95), ("dumbbell", 0.95), ("发散", 0.85), ("diverging", 0.85), ("前后", 0.75)),
    ),
    (
        ("敏感", "灵敏", "扰动", "弹性", "龙卷风", "鲁棒", "sensitivity", "tornado", "robust"),
        (("灵敏度", 0.95), ("敏感性", 0.95), ("敏感", 0.85), ("灵敏", 0.85), ("龙卷风", 0.85), ("sensitivity", 0.9), ("tornado", 0.85)),
    ),
    (
        ("车队", "车辆", "配送", "物流", "拆单", "路径规划", "路径优化", "车辆路径", "vrp", "tsp", "routing"),
        (("路径", 0.9), ("车辆路径", 0.95), ("物流", 0.8), ("配送", 0.8), ("vrp", 0.9), ("route", 0.95)),
    ),
    (
        ("空间", "地理", "坐标", "地图", "客户点", "网点", "区域分布", "经纬度", "绿色配送区", "spatial", "map"),
        (("空间", 0.9), ("地图", 0.85), ("坐标", 0.8), ("路径", 0.75), ("spatial", 0.9), ("map", 0.85)),
    ),
    (
        ("跨洲", "大洲", "洲际", "世界地图", "全球地图", "区域定位", "地理分布", "区位", "填色地图", "气泡地图", "海岸", "沿岸", "地标", "国家分布", "choropleth", "basemap", "geospatial", "continent", "world map"),
        (("地图", 1.0), ("全球", 0.9), ("世界", 0.85), ("spatial_map", 0.95), ("地理", 0.9), ("空间", 0.8)),
    ),
    (
        ("空间自相关", "莫兰", "时空面板", "区域年份", "moran", "spacetime"),
        (("moran", 1.0), ("空间自相关", 1.0), ("时空", 0.9), ("spacetime", 0.95), ("热力", 0.65)),
    ),
    (
        ("森林图", "效应量", "置信区间", "点估计", "风险比", "优势比", "forest", "effect size", "odds ratio", "hazard ratio"),
        (("森林", 1.0), ("置信区间", 0.9), ("效应", 0.85), ("点估计", 0.85), ("forest", 1.0), ("dot_interval", 0.9), ("dot_ci", 0.9)),
    ),
    (
        ("斜率图", "凹凸图", "排名变化", "排序演化", "排名稳健", "权重排序", "名次", "slopegraph", "slope", "bump", "rank shift"),
        (("斜率", 1.0), ("排名", 0.95), ("凹凸", 0.95), ("排序", 0.85), ("slope", 1.0), ("bump", 0.95)),
    ),
    (
        ("shap", "特征重要性", "特征贡献", "可解释", "部分依赖", "边际效应", "蜂群", "pdp", "ice", "beeswarm", "feature importance"),
        (("shap", 1.0), ("特征重要性", 0.95), ("蜂群", 0.9), ("beeswarm", 0.95), ("importance", 0.9), ("pdp", 0.9)),
    ),
    (
        ("roc", "auc", "受试者", "混淆矩阵", "分类评估", "校准曲线", "可靠性曲线", "calibration", "confusion"),
        (("roc", 1.0), ("校准", 0.95), ("混淆", 0.95), ("分类", 0.8), ("calibration", 0.95), ("confusion", 0.95)),
    ),
    (
        ("泰勒图", "taylor", "相关误差综合", "多模型误差综合"),
        (("泰勒", 1.0), ("taylor", 1.0), ("多模型", 0.75)),
    ),
    (
        ("生存分析", "生存曲线", "kaplan", "km曲线", "存活率", "风险函数", "survival"),
        (("生存", 1.0), ("kaplan", 0.95), ("survival", 1.0)),
    ),
    (
        ("时间序列分解", "stl", "季节分解", "趋势季节", "周期日历", "脉冲响应", "方差分解", "irf", "vardecomp", "calendar"),
        (("stl", 1.0), ("分解", 0.85), ("脉冲", 0.9), ("方差分解", 0.95), ("日历", 0.9), ("decomposition", 0.95), ("irf", 0.95)),
    ),
    (
        ("残差诊断", "残差", "拟合诊断", "预测一致性", "一致性检验", "bland", "residual", "diagnostic"),
        (("残差", 0.95), ("诊断", 0.9), ("一致性", 0.85), ("拟合", 0.8), ("residual", 0.95), ("diagnostic", 0.9), ("bland", 0.9)),
    ),
    (
        ("双重差分", "平行趋势", "安慰剂", "倾向得分", "事件研究", "系数稳定性", "did", "placebo", "psm", "event study"),
        (("双重差分", 1.0), ("平行趋势", 0.95), ("安慰剂", 0.95), ("倾向得分", 0.95), ("系数稳定", 0.95), ("did", 1.0), ("placebo", 0.95), ("psm", 0.95)),
    ),
    (
        ("聚类", "层次聚类", "树状图", "降维", "主成分", "pca", "umap", "pcoa", "nmds", "kmeans", "dendrogram", "ordination"),
        (("聚类", 0.9), ("降维", 0.9), ("层次", 0.85), ("树", 0.8), ("pca", 0.95), ("umap", 0.95), ("dendrogram", 0.95), ("ordination", 0.95)),
    ),
    (
        ("三元", "三分量", "三组分", "ternary"),
        (("三元", 1.0), ("ternary", 1.0), ("组成", 0.7)),
    ),
    (
        ("平行坐标", "多维指标对比", "parallel coordinates", "parallel"),
        (("平行坐标", 1.0), ("parallel", 0.95), ("多维", 0.7)),
    ),
    (
        ("集合交集", "韦恩", "upset", "venn", "重叠集合"),
        (("交集", 0.95), ("upset", 1.0), ("韦恩", 0.95), ("sets", 0.9), ("venn", 0.95)),
    ),
    (
        ("火山图", "曼哈顿", "差异显著", "volcano", "manhattan"),
        (("火山", 1.0), ("曼哈顿", 1.0), ("volcano", 1.0), ("manhattan", 1.0)),
    ),
    (
        ("贝叶斯", "后验", "mcmc", "参数反演", "param_recovery"),
        (("贝叶斯", 0.95), ("后验", 0.9), ("mcmc", 1.0), ("反演", 0.9)),
    ),
    (
        ("网络", "拓扑", "枢纽", "关联网络", "互作", "邻接", "network", "mantel"),
        (("网络", 0.95), ("关联", 0.8), ("拓扑", 0.85), ("和弦", 0.75), ("network", 0.95), ("mantel", 0.9)),
    ),
    (
        ("滚动", "重规划", "事件驱动", "动态重排", "实时重排", "mpc", "滚动时域", "rolling"),
        (("滚动", 1.0), ("滚动优化", 1.0), ("动态", 0.85), ("mpc", 0.85), ("闭环", 0.75), ("反馈", 0.75), ("调度", 0.7)),
    ),
    (
        ("时间窗", "排程", "排班", "甘特", "作业时段", "装载曲线", "时间线", "gantt", "schedule", "timeline"),
        (("甘特", 0.98), ("调度", 0.85), ("gantt", 0.98), ("schedule", 0.88), ("时间线", 0.75)),
    ),
    (
        ("车速", "能耗", "油耗", "电耗", "u型", "时段速度", "随机速度", "置信带", "分位带", "ribbon", "uncertainty"),
        (("置信带", 0.9), ("折线", 0.85), ("曲线", 0.85), ("带状", 0.8), ("uncertainty", 0.85), ("ribbon", 0.85), ("line", 0.75)),
    ),
    (
        ("技术路线", "总体路线", "总体框架", "总览", "解题思路", "研究路线", "roadmap"),
        (("技术路线", 1.0), ("研究路线", 0.9), ("总览", 0.85), ("总体框架", 0.85), ("roadmap", 0.9)),
    ),
    (
        ("多目标", "帕累托", "前沿", "权衡", "pareto", "tradeoff"),
        (("帕累托", 0.95), ("多目标", 0.9), ("pareto", 0.95), ("权衡", 0.7)),
    ),
    (
        ("消融", "模块贡献", "去掉模块", "ablation"),
        (("消融", 1.0), ("ablation", 1.0), ("瀑布", 0.75), ("waterfall", 0.7)),
    ),
    (
        ("响应面", "二次曲面", "曲面", "三维", "3d", "地形", "流形", "surface"),
        (("曲面", 0.95), ("响应面", 0.95), ("3d", 0.85), ("surface", 0.9)),
    ),
    (
        ("双轴", "柱线", "完成率", "双指标", "dual"),
        (("双轴", 0.95), ("柱线", 0.9), ("dual", 0.85)),
    ),
    (
        ("分布", "小提琴", "箱线", "云雨", "山脊", "核密度", "分位数", "装载率", "松弛", "violin", "boxplot", "raincloud", "ridge", "stairs"),
        (("分布", 0.75), ("小提琴", 0.85), ("箱线", 0.85), ("云雨", 0.85), ("山脊", 0.8), ("violin", 0.8), ("raincloud", 0.85)),
    ),
    (
        ("热力", "相关矩阵", "相关性", "混淆矩阵", "矩阵", "heatmap", "correlation"),
        (("热力", 0.9), ("相关", 0.85), ("矩阵", 0.8), ("heatmap", 0.9), ("corr", 0.8)),
    ),
    (
        ("桑基", "流向", "分配流", "转移流", "能量流", "和弦", "sankey", "chord"),
        (("桑基", 0.95), ("流向", 0.85), ("和弦", 0.8), ("sankey", 0.95), ("chord", 0.8)),
    ),
    (
        ("收敛", "迭代曲线", "局部搜索", "损失曲线", "训练曲线", "趋势", "时序", "convergence", "trajectory"),
        (("收敛", 0.95), ("迭代", 0.85), ("折线", 0.8), ("趋势", 0.75), ("convergence", 0.95), ("curve", 0.75), ("line", 0.7)),
    ),
    (
        ("雷达", "多维评价", "综合评分", "能力画像", "radar"),
        (("雷达", 1.0), ("多维", 0.75), ("radar", 1.0)),
    ),
    (
        ("显著性", "方差分析", "分组对比", "对照组", "柱状", "条形", "anova", "bar"),
        (("柱状", 0.8), ("分组", 0.75), ("显著性", 0.8), ("bar", 0.75)),
    ),
    (
        ("事件响应", "收益", "四类事件", "柱线组合"),
        (("双轴", 0.75), ("柱线", 0.75), ("发散", 0.7), ("甘特", 0.65)),
    ),
    (
        ("两阶段", "双层", "主从", "博弈", "耦合", "bilevel", "coupled", "coupling"),
        (("两阶段", 0.95), ("双层", 0.9), ("耦合", 0.95), ("博弈", 0.8), ("coupled", 0.95), ("coupling", 0.95)),
    ),
    (
        ("决策", "承保", "保护", "政策", "定价", "风险评估", "资源分配", "供应链", "韧性", "decision", "underwriting", "preservation", "policy", "pricing", "allocation", "resilience", "supply chain", "risk", "hazard"),
        (("决策", 0.95), ("耦合决策", 0.9), ("评价", 0.75), ("优化", 0.75), ("风险", 0.85), ("decision", 0.95), ("coupling", 0.85), ("policy", 0.85)),
    ),
    (
        ("methodology", "workflow", "pipeline", "framework", "overview", "architecture", "system"),
        (("技术路线", 0.9), ("总体框架", 0.9), ("研究路线", 0.85), ("系统架构", 0.85), ("流程", 0.8), ("roadmap", 0.9), ("framework", 0.9), ("pipeline", 0.85)),
    ),
    (
        ("传热", "传质", "干燥", "扩散", "对流", "热传导", "相变", "温度场", "含水率", "水分", "pde", "ode", "thermal", "diffusion", "transport"),
        (("物理场", 0.9), ("连续场", 0.9), ("等高线", 0.85), ("剖面", 0.85), ("控制体", 0.8), ("径向", 0.8), ("field", 0.85), ("contour", 0.85)),
    ),
    (
        ("圆柱", "圆筒", "圆截面", "径向", "轴对称", "控制体", "有限体积", "剖切", "横截面", "cylinder", "radial", "cutaway", "axisymmetric"),
        (("圆柱", 1.0), ("径向", 0.95), ("控制体", 0.95), ("有限体积", 0.95), ("圆截面", 0.95), ("剖切", 0.9), ("物理机理", 0.85), ("cylinder", 0.95), ("radial", 0.9)),
    ),
    (
        ("相图", "相平面", "前沿", "推进", "相区", "无量纲", "残差场", "闭合", "contour", "phase", "front", "closure"),
        (("等高线", 0.95), ("等值线", 0.95), ("相区", 0.9), ("前沿", 0.9), ("连续场", 0.85), ("contour", 0.95), ("phase", 0.85), ("surface", 0.8)),
    ),
    (
        ("机理", "示意图", "几何", "受力", "边界条件", "装置", "物理模型", "mechanism", "schematic", "geometry"),
        (("机理", 0.95), ("示意图", 0.95), ("剖面", 0.85), ("边界", 0.8), ("几何", 0.85), ("物理机理", 0.9), ("mechanism", 0.95), ("schematic", 0.9)),
    ),
)

# Specialty-domain markers: if a template title specifically belongs to a narrow specialty
# that does NOT appear in the query, penalize it so generic words like "规划" never hijack ranking.
_NICHE_DOMAIN_MARKERS: tuple[str, ...] = (
    "大模型", "智能体", "潜空间", "latentmas", "llm", "rag", "agent", "transformer", "扩散模型", "diffusion",
    "基因", "rna", "dna", "单细胞", "蛋白", "细胞", "临床", "病理", "手术", "肿瘤",
    "癌症", "胚胎", "生物标志物", "生存分析", "meta 分析", "meta分析",
    "遥感", "卫星", "地震", "气象", "黄河", "水沙", "光刻", "芯片", "量子",
    "联邦学习", "区块链", "波特五力", "swot", "知识图谱", "强化学习", "sarima",
)

# Pre-compiled niche marker rules: ASCII markers require word boundaries so e.g. 'rna' never
# matches 'journal' ("Top-Journal ...") and 'rag' never matches 'average'/'storage'/'coverage'.
_ASCII_MARKER_RE = re.compile(r"^[a-z0-9 _-]+$")
_NICHE_DOMAIN_PATTERNS: tuple[tuple[str, re.Pattern[str] | None], ...] = tuple(
    (
        m,
        re.compile(rf"(?<![a-z0-9]){re.escape(m)}(?![a-z0-9])") if _ASCII_MARKER_RE.fullmatch(m) else None,
    )
    for m in _NICHE_DOMAIN_MARKERS
)

# Map section labels to light semantic hints
_SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "problem_analysis": ("problem_analysis", "overview", "roadmap", "intro", "introduction"),
    "model_formulation": ("model_formulation", "model", "method", "methodology", "architecture"),
    "algorithm": ("algorithm", "solver", "optimization", "scheduling", "routing"),
    "validation": ("validation", "experiment", "experiments", "evaluation", "sensitivity", "results"),
    "data_processing": ("data_processing", "preprocess", "preprocessing", "feature", "eda"),
}


@dataclass(frozen=True)
class TemplateMatch:
    """Ranked HTML diagram template candidate with score, semantic hit count, and explanation reasons."""

    id: str
    title: str
    section: str
    file: str
    palettes: list[str]
    score: float
    reasons: list[str]
    semantic_hits: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "section": self.section,
            "file": self.file,
            "palettes": self.palettes,
            "score": round(self.score, 2),
            "semantic_hits": int(self.semantic_hits),
            "reasons": self.reasons,
        }


def _load_cached_json_rows(path: Path, key: str) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        st = path.stat()
    except OSError:
        return []
    cache_key = (str(path.resolve()), key)
    cached = _JSON_CATALOG_CACHE.get(cache_key)
    if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
        return list(cached[2])
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get(key) if isinstance(raw, dict) else raw
    cleaned = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    _JSON_CATALOG_CACHE[cache_key] = (st.st_mtime_ns, st.st_size, cleaned)
    return list(cleaned)


def load_templates(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all diagram template descriptors from core/figures/templates.json."""
    base = figures_dir or _FIGURES_DIR
    return _load_cached_json_rows(base / "templates.json", "templates")


def load_recipes(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all academic chart recipes from core/figures/recipes.json."""
    base = figures_dir or _FIGURES_DIR
    return _load_cached_json_rows(base / "recipes.json", "recipes")


def load_chart_catalog(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load the scientific data, 3D field, and mechanism vector chart catalog (mtime-cached)."""
    base = figures_dir or _FIGURES_DIR
    return _load_cached_json_rows(base / "chart_catalog.json", "charts")


def get_template_by_id(template_id: str, figures_dir: Path | None = None) -> dict[str, Any] | None:
    """Look up a single HTML flowchart template descriptor by validated ID."""
    tid = str(template_id or "").strip()
    if not _SAFE_ID_RE.fullmatch(tid):
        return None
    for tpl in load_templates(figures_dir):
        if str(tpl.get("id") or "") == tid:
            return tpl
    return None


def get_chart_by_id(chart_id: str, figures_dir: Path | None = None) -> dict[str, Any] | None:
    """Look up a single scientific chart catalog descriptor by validated ID (O(1) mtime-cached index)."""
    cid = str(chart_id or "").strip()
    if not _SAFE_ID_RE.fullmatch(cid):
        return None
    base = figures_dir or _FIGURES_DIR
    path = base / "chart_catalog.json"
    if not path.is_file():
        return None
    try:
        st = path.stat()
    except OSError:
        return None
    ckey = str(path.resolve())
    cached = _CHART_BY_ID_CACHE.get(ckey)
    if cached is None or cached[0] != st.st_mtime_ns or cached[1] != st.st_size:
        rows = load_chart_catalog(figures_dir)
        by_id = {str(ch.get("id") or ""): ch for ch in rows if ch.get("id")}
        _CHART_BY_ID_CACHE[ckey] = (st.st_mtime_ns, st.st_size, by_id)
        return by_id.get(cid)
    return cached[2].get(cid)


def load_template_scene(template_id: str, figures_dir: Path | None = None) -> dict[str, Any] | None:
    """Load the structured DiagramScene v1 JSON associated with one flowchart template ID."""
    base = figures_dir or _FIGURES_DIR
    if not _SAFE_ID_RE.fullmatch(str(template_id or "")):
        return None
    scene_path = (base / "scenes" / f"{template_id}.scene.json").resolve()
    scenes_root = (base / "scenes").resolve()
    if scenes_root not in scene_path.parents or not scene_path.is_file():
        return None
    try:
        return json.loads(scene_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _is_cn_stop_ngram(gram: str) -> bool:
    if gram in _CN_STOPWORDS:
        return True
    if not gram:
        return True
    if gram[0] in _CN_EDGE_STOPS or gram[-1] in _CN_EDGE_STOPS:
        return True
    return False


def _extract_weighted_terms(text: str, *, expand_synonyms: bool = True) -> dict[str, tuple[float, bool]]:
    """Extract weighted bilingual terms as {term: (weight, is_specific)}.

    Uses English sub-tokens + Chinese 2/3/4-grams + curated scientific synonyms so continuous
    Chinese titles like '成本结构堆叠对比' cleanly match '堆叠组成' and '分组堆积柱形图'.
    """
    low = (text or "").lower()
    terms: dict[str, tuple[float, bool]] = {}

    def _put(tok: str, weight: float, specific: bool) -> None:
        if not tok:
            return
        prev = terms.get(tok)
        if prev is None or weight > prev[0] or (specific and not prev[1]):
            terms[tok] = (max(weight, prev[0]) if prev else weight, specific or (prev[1] if prev else False))

    # 1) English / alphanumeric tokens (split compound_names too)
    for raw_en in re.findall(r"[a-z0-9][a-z0-9_\-]*", low):
        parts = [p for p in re.split(r"[_\-]+", raw_en) if p]
        candidates = [raw_en, *parts] if len(parts) > 1 else parts
        for tok in candidates:
            if len(tok) < 2 or tok in _EN_STOPWORDS or tok.isdigit():
                continue
            if tok in _EN_GENERIC_TERMS:
                _put(tok, 0.35, False)
            else:
                _put(tok, 1.0, True)

    # 2) Chinese runs -> full short phrase + 2/3/4-grams
    for run in re.findall(r"[\u4e00-\u9fff]{2,}", low):
        n = len(run)
        if n <= 5 and not _is_cn_stop_ngram(run):
            if run in _CN_GENERIC_TERMS:
                _put(run, 0.35, False)
            else:
                _put(run, 1.35 if n >= 3 else 1.0, True)
        for gram_len in (2, 3, 4):
            if n < gram_len:
                continue
            for idx in range(0, n - gram_len + 1):
                gram = run[idx : idx + gram_len]
                if _is_cn_stop_ngram(gram):
                    continue
                if gram in _CN_GENERIC_TERMS:
                    _put(gram, 0.35, False)
                else:
                    w = 1.0 if gram_len == 2 else (1.35 if gram_len == 3 else 1.65)
                    _put(gram, w, True)

    # 3) Bilingual scientific synonym expansion (slightly lower weight than literal hits)
    if expand_synonyms and low.strip():
        for triggers, expansions in _SYNONYM_RULES:
            if any(trig in low for trig in triggers):
                for exp_term, exp_w in expansions:
                    is_spec = exp_term not in _CN_GENERIC_TERMS and exp_term not in _EN_GENERIC_TERMS
                    _put(exp_term, exp_w * 0.78, is_spec)

    return terms


def _split_terms(text: str) -> list[str]:
    """Return deduplicated bilingual query tokens (including Chinese n-grams)."""
    return list(_extract_weighted_terms(text, expand_synonyms=False).keys())


_PHYSICAL_MECHANISM_QUERY_HINTS: tuple[str, ...] = (
    "物理", "机理", "剖面", "截面", "几何", "力学", "受力", "光路", "光学", "折射", "反射",
    "电路", "管道", "圆柱", "圆筒", "球面", "流场", "声场", "磁场", "热传导", "相平面", "向量场",
    "传热", "传质", "干燥", "扩散", "对流", "控制体", "有限体积", "径向", "轴对称", "边界条件",
    "剖切", "热力学", "流体", "相变", "示意图", "pde", "ode", "fvm", "fem", "constitutive",
    "heat", "mass", "diffusion", "radial", "boundary", "cylinder", "fluid", "thermal", "transport",
    "mechanism", "geometry", "optics", "circuit", "cross-section", "cutaway", "schematic", "physical",
)


# Geographic map guard: prevent world/country/state/hexmap templates (`spatial_map*`, 中国/美国/全球/南美/流域)
# from hijacking non-geographic PDE/optimization/evaluation queries unless the query genuinely asks for geography/maps.
_GEO_MAP_TEMPLATE_MARKERS: tuple[str, ...] = (
    "spatial_map", "全球", "中国", "美国", "加州", "秘鲁", "极地", "南美", "北美", "欧洲", "非洲", "亚洲",
    "流域", "海表", "保护区", "大洲", "世界地图", "世界", "纬向", "纬度", "气候带", "海洋", "国别",
    "省界", "省份", "南海", "六边形热力", "choropleth", "hexmap", "cartogram", "china", "usa",
)
_REAL_GEO_NAME_MARKERS: tuple[str, ...] = (
    "地图", "全球", "世界", "中国", "美国", "加州", "秘鲁", "欧洲", "非洲", "南美", "北美", "亚洲",
    "流域", "海表", "保护区", "大洲", "气候", "极地", "海洋", "国别", "地形", "高程", "毁林",
    "省界", "省份", "南海", "六边形热力", "大气", "地下水", "土壤", "choropleth", "world", "basemap", "basin",
)
_EMBEDDING_NAME_MARKERS: tuple[str, ...] = (
    "umap", "tsne", "t-sne", "pca", "pcoa", "nmds", "特征空间", "聚类", "降维", "embedding", "亚群",
)
# Strict geographic query triggers: avoid bare ASCII substrings like 'map' (heatmap/roadmap),
# 'lat' (simulation/relative), 'lon' (along), 'geo' (geometry), 'state' (steady state),
# 'region' (phase region), or bare Chinese '省' (节省).
_GEO_MAP_QUERY_HINTS_ZH: tuple[str, ...] = (
    "地图", "地理", "全球", "世界", "跨洲", "大洲", "洲际", "区位", "经纬度",
    "流域", "省市", "省界", "省份", "国家分布", "多国", "多地区", "海岸", "沿岸",
    "海表", "海洋", "保护区", "中国地图", "美国地图", "世界定位",
)
_GEO_MAP_QUERY_HINTS_EN: tuple[str, ...] = (
    "world map", "global map", "spatial map", "spatial_map", "choropleth", "basemap",
    "geospatial", "geographic", "geography", "cartogram", "hexmap", "worldwide",
    "global", "continent", "continents", "country", "countries", "coastal",
    "latitude", "longitude", "lon/lat", "lat/lon",
)
_GEO_MAP_QUERY_EN_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])") for tok in _GEO_MAP_QUERY_HINTS_EN
)


def _query_requests_geo_map(query_low: str) -> bool:
    """Return True only when the query genuinely asks for a geographic/country/world map."""
    if not query_low:
        return False
    if any(h in query_low for h in _GEO_MAP_QUERY_HINTS_ZH):
        return True
    return any(pat.search(query_low) for pat in _GEO_MAP_QUERY_EN_PATTERNS)


def _is_real_geo_map_chart(cid_low: str, cname_low: str, ast_prims: set[str] | None = None) -> bool:
    """Distinguish true geographic maps from UMAP/embedding charts whose slug contains 'spatial_map'."""
    if ast_prims and "world_map" in ast_prims:
        return True
    hay = f"{cid_low} {cname_low}"
    has_geo_marker = any(m in hay for m in _GEO_MAP_TEMPLATE_MARKERS)
    if not has_geo_marker:
        return False
    is_embedding = any(e in hay for e in _EMBEDDING_NAME_MARKERS)
    has_real_geo_name = any(g in cname_low for g in _REAL_GEO_NAME_MARKERS)
    if is_embedding and not has_real_geo_name:
        return False
    return True


def chart_sub_archetype(ch: dict[str, Any] | str) -> str:
    """Return canonical visual sub-archetype bucket so visually sibling templates never repeat in one paper."""
    cid = str(ch.get("id") if isinstance(ch, dict) else ch or "").strip().lower()
    cname = str(ch.get("name") if isinstance(ch, dict) else "" or "").strip().lower()
    ast_prims = {str(p).lower() for p in (ch.get("ast_primitives") or [])} if isinstance(ch, dict) else set()
    if not cid or cid in ("custom", "bespoke", "none"):
        return ""
    m = re.match(r"^sci_\d+_(.+)$", cid)
    slug = m.group(1) if m else re.sub(r"^rc_\d+_", "", cid)
    if "spatial_map" in slug or "world_map" in ast_prims:
        if not _is_real_geo_map_chart(cid, cname, ast_prims):
            if "network" in slug:
                return "network"
            return "embedding"
        return "spatial_map"
    if (
        "surface3d" in slug
        or "field3d" in slug
        or "pareto_front" in slug
        or "layer_map" in slug
        or slug in ("quadric_surface", "waterfall3d")
    ):
        return "surface3d"
    if "polar_field" in slug:
        return "polar_field"
    if "heatmap_line_curve" in slug or "heatmap_timeseries" in slug or "heatmap_trajectory" in slug:
        return "heatmap_line_curve"
    if "phase_diagram" in slug or "contour" in slug or slug in ("field_front", "field_moving", "field_zoom", "kde_contour"):
        return "contour_phase_field"
    if "corr" in slug or "dendrogram" in slug:
        return "corr_heatmap"
    if "heatmap" in slug:
        return "heatmap"
    if "tornado" in slug or slug in ("sensitivity", "sensitivity_tornado"):
        return "tornado_sensitivity"
    if "convergence" in slug or "training" in slug:
        return "convergence_curve"
    if "timeseries" in slug or "decay_curve" in slug:
        return "timeseries"
    if "trajectory" in slug:
        return "trajectory"
    if "line_curve" in slug or slug in ("line", "profiles", "annotated_line", "sensitivity_facets", "dose_response"):
        return "line_curve"
    if "raincloud" in slug or "violin" in slug:
        return "violin_raincloud"
    if "boxplot" in slug:
        return "boxplot"
    if "ridge" in slug:
        return "ridge_density"
    if "density" in slug:
        return "density"
    if "forest" in slug or "dot_interval" in slug or "dot_grid" in slug:
        return "forest_dot_interval"
    if "dot_matrix" in slug:
        return "dot_matrix"
    if "scatter_fit" in slug or "scatter" in slug:
        return "scatter_fit"
    if "waterfall" in slug:
        return "waterfall"
    if "stacked_bar" in slug or "stacked_composition" in slug:
        return "stacked_bar"
    if "bar_line" in slug or "dual_axis" in slug:
        return "bar_line_dual"
    if "bar" in slug or slug in ("compare", "ablation", "faceted_bars"):
        return "bar_compare"
    if "sankey" in slug:
        return "sankey"
    if "chord" in slug:
        return "chord"
    if "radar" in slug or "polar_rose" in slug:
        return "radar_polar"
    if "network" in slug:
        return "network"
    if "volcano" in slug:
        return "volcano"
    if "manhattan" in slug:
        return "manhattan"
    if "dumbbell" in slug:
        return "dumbbell"
    if "gantt" in slug:
        return "gantt"
    if "route" in slug:
        return "route_map"
    return slug


_EXACT_FORM_MARKERS: tuple[tuple[str, ...], ...] = (
    ("moran", "莫兰"),
    ("ternary", "三元"),
    ("upset",),
    ("roc", "auc"),
    ("shap",),
    ("sankey", "桑基"),
    ("gantt", "甘特"),
    ("taylor", "泰勒"),
    ("did", "双重差分"),
    ("placebo", "安慰剂"),
    ("psm", "倾向得分"),
    ("survival", "kaplan", "生存曲线"),
    ("stl", "decomposition_stl"),
    ("bland", "bland_altman"),
    ("pdp", "部分依赖"),
    ("mcmc", "贝叶斯"),
    ("volcano", "火山"),
    ("manhattan", "曼哈顿"),
    ("slope", "斜率"),
    ("bump", "凹凸"),
    ("dumbbell", "哑铃"),
    ("tornado", "龙卷风"),
    ("pareto", "帕累托"),
    ("waterfall", "瀑布"),
    ("chord", "和弦"),
    ("forest", "森林"),
    ("dendrogram", "层次聚类"),
    ("raincloud", "云雨"),
    ("ridgeline", "山脊"),
    ("calibration", "校准曲线"),
    ("confusion", "混淆矩阵"),
    ("beeswarm", "蜂群"),
    ("swimmer", "泳道"),
    ("funnel", "漏斗"),
    ("irf", "脉冲响应"),
    ("vardecomp", "方差分解"),
    ("convergence", "收敛"),
    ("route", "配送路径", "车辆路径"),
)
_EXACT_FORM_PATTERNS: tuple[tuple[tuple[str, re.Pattern[str] | None], ...], ...] = tuple(
    tuple(
        (m, re.compile(rf"(?<![a-z0-9]){re.escape(m)}(?![a-z0-9])") if _ASCII_MARKER_RE.fullmatch(m) else None)
        for m in group
    )
    for group in _EXACT_FORM_MARKERS
)


def _exact_form_bonus(title_hay: str, keywords_low: str) -> float:
    """Reward exact specialized chart-form matches so family-bucket mismatch never hides specialized templates."""
    if not keywords_low:
        return 0.0
    for group in _EXACT_FORM_PATTERNS:
        if any(_marker_present(m, pat, keywords_low) for m, pat in group) and any(
            _marker_present(m, pat, title_hay) for m, pat in group
        ):
            return 5.5
    return 0.0


_SPECIALIZED_AST_PRIMITIVES: frozenset[str] = frozenset({
    "world_map", "surface3d", "contour_field", "violin", "boxplot", "raincloud",
    "ridgeline", "stacked_bar", "barh", "twinx_dual_axis", "inset_zoom", "polar_radar",
    "quiver_stream", "hexbin", "dendrogram", "sig_bracket", "survival_km", "roc_auc",
    "sankey_flow", "gantt_timeline", "waterfall", "forest_ci", "network_graph",
    "broken_axis", "pie_donut",
})


def _parse_panel_spec_bounds(panel_spec: str) -> tuple[int, int] | None:
    """Map a planned panel_spec string to its target panel count range (min, max)."""
    s = (panel_spec or "").strip().lower()
    if not s or s in ("auto", "custom", "bespoke"):
        return None
    if s in ("single", "1", "1-panel", "1x1"):
        return (1, 1)
    if s in ("1x2", "2x1", "2", "2-panel"):
        return (1, 2)
    if s in ("1x3", "3x1", "1+2", "2+1", "3", "3-panel"):
        return (2, 3)
    if s in ("2x2", "1+3", "3+1", "4", "4-panel"):
        return (2, 4)
    if s in ("2x3", "3x2", "3+2", "2+3", "5", "5-panel", "6", "6-panel"):
        return (4, 8)
    m_grid = re.fullmatch(r"(\d+)\s*[x×]\s*(\d+)", s)
    if m_grid:
        n = max(1, int(m_grid.group(1)) * int(m_grid.group(2)))
        return (max(1, n - 1), n + 1)
    m_num = re.search(r"(\d+)", s)
    if m_num:
        n = max(1, int(m_num.group(1)))
        return (max(1, n - 1), n)
    return None


def _seed_unit_hash(seed: str, cid: str) -> float:
    """Return a deterministic float in [0.0, 1.0) for (seed, chart_id)."""
    digest = hashlib.blake2b(f"{seed}::{cid}".encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big") / float(1 << 32)


def _geo_map_mismatch_penalty(
    cid_low: str,
    cname_low: str,
    query_low: str,
    ast_prims: set[str] | None = None,
) -> float:
    """Bidirectional guard: keep geographic maps out of non-geo queries, and UMAP charts out of geo map queries."""
    is_real_geo = _is_real_geo_map_chart(cid_low, cname_low, ast_prims)
    has_geo_hint = _query_requests_geo_map(query_low)
    if is_real_geo and not has_geo_hint:
        return 14.0
    # Prevent UMAP templates whose slug contains 'spatial_map' from crashing real geographic map searches
    if (
        "spatial_map" in cid_low
        and not is_real_geo
        and has_geo_hint
        and not any(e in query_low for e in _EMBEDDING_NAME_MARKERS)
    ):
        return 6.0
    return 0.0


def _marker_present(marker: str, pat: re.Pattern[str] | None, text: str) -> bool:
    return bool(pat.search(text)) if pat is not None else (marker in text)


def _niche_domain_penalty(candidate_title_low: str, query_low: str, *, penalty: float) -> float:
    """Penalize narrow specialty templates when their specialty marker is absent from the query."""
    for marker, pat in _NICHE_DOMAIN_PATTERNS:
        if _marker_present(marker, pat, candidate_title_low) and not _marker_present(marker, pat, query_low):
            return penalty
    return 0.0


def _sections_match(query_sec: str, tpl_sec: str) -> bool:
    if not query_sec or not tpl_sec:
        return False
    if query_sec in tpl_sec or tpl_sec in query_sec:
        return True
    for canon, aliases in _SECTION_ALIASES.items():
        if any(a in query_sec for a in aliases) and (canon == tpl_sec or any(a in tpl_sec for a in aliases)):
            return True
    return False


def _find_non_overlapping(hay: str, term: str, used_ranges: list[tuple[int, int]]) -> bool:
    """Return True and record span if `term` occurs in `hay` without heavily overlapping already-matched spans."""
    start = 0
    tlen = len(term)
    while True:
        pos = hay.find(term, start)
        if pos < 0:
            return False
        end = pos + tlen
        # Reject if >= 2 characters overlap an existing matched span in the same field
        overlaps = any(max(0, min(end, u_end) - max(pos, u_start)) >= min(2, tlen) for u_start, u_end in used_ranges)
        if not overlaps:
            used_ranges.append((pos, end))
            return True
        start = pos + 1


def _get_prepared_chart_index(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Return pre-lowercased, standalone-resolved catalog entries cached by (catalog_path, mtime_ns, size)."""
    base = figures_dir or _FIGURES_DIR
    path = base / "chart_catalog.json"
    if not path.is_file():
        return []
    try:
        st = path.stat()
    except OSError:
        return []
    ckey = str(path.resolve())
    cached = _PREPARED_CATALOG_CACHE.get(ckey)
    if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
        return cached[2]

    charts = load_chart_catalog(figures_dir)
    prepared: list[dict[str, Any]] = []
    for ch in charts:
        cfam = str(ch.get("family_key") or "").lower()
        cfam_cn = str(ch.get("family") or "").lower()
        cid = str(ch.get("id") or "")
        cid_low = cid.lower()
        cname = str(ch.get("name") or "").lower()
        cen = str(ch.get("en") or "").lower()
        cwhen = str(ch.get("when") or "").lower()
        cdesc = str(ch.get("desc") or "").lower()
        cshape = str(ch.get("data_shape") or "").lower()
        cprims = " ".join(str(p).lower() for p in (ch.get("primitives") or []))
        ast_prims = frozenset(str(p).lower() for p in (ch.get("ast_primitives") or []))
        eff_panels = max(int(ch.get("panel_count") or 1), int(ch.get("panel_count_ast") or 1))
        standalone = is_standalone_chart_script(ch, figures_dir)
        prepared.append(
            {
                "ch": ch,
                "cid": cid,
                "cid_low": cid_low,
                "cfam": cfam,
                "cfam_cn": cfam_cn,
                "cname": cname,
                "cname_cen": f"{cname} {cen}",
                "title_hay": f"{cid_low} {cname} {cen}",
                "desc_hay": f"{cwhen} {cdesc}",
                "meta_hay": f"{cfam} {cfam_cn} {cshape} {cprims}",
                "ast_prims": ast_prims,
                "standalone": standalone,
                "eff_panels": eff_panels,
                "tier": str(ch.get("richness_tier") or "").lower(),
                "has_3d": bool(ch.get("has_3d")),
                "has_inset": bool(ch.get("has_inset")),
                "source_group": str(ch.get("source_group") or ""),
                "scope_low": str(ch.get("scope") or "").lower(),
            }
        )
    _PREPARED_CATALOG_CACHE[ckey] = (st.st_mtime_ns, st.st_size, prepared)
    return prepared


def rank_chart_catalog(
    *,
    family: str = "",
    keywords: str = "",
    panel_spec: str = "",
    seed: str = "",
    top_k: int = 5,
    prefer_standalone: bool = True,
    figures_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Score all scientific chart catalog entries by family, bilingual n-grams, AST primitives, layout fit, and optional workspace rotation."""
    prepared = _get_prepared_chart_index(figures_dir)
    if not prepared:
        return []
    keywords_low = (keywords or "").strip().lower()
    fam_low = family.strip().lower()
    raw_query = f"{fam_low} {keywords_low}".strip()
    # Extract semantic terms from keywords (falling back to family only when keywords is empty)
    # so broad family labels like "空间与3D场" never inject spurious "3d"/"曲面" terms into 2D map/route/Moran queries.
    term_source = keywords_low or fam_low
    weighted_terms = _extract_weighted_terms(term_source, expand_synonyms=True)
    sorted_terms = sorted(weighted_terms.items(), key=lambda kv: (-len(kv[0]), -kv[1][0]))
    query_prims = match_query_primitives(term_source)
    panel_bounds = _parse_panel_spec_bounds(panel_spec)
    seed_clean = (seed or "").strip()

    has_3d_kw = any(k in keywords_low for k in ("3d", "三维", "曲面", "响应面", "立体", "surface"))
    has_multi_kw = any(
        k in keywords_low for k in ("多联", "组合", "分面", "联合", "panel", "inset", "放大", "残差", "双联", "对照")
    )
    has_phys_kw = (
        "物理" in fam_low
        or "机理" in fam_low
        or "mechanism" in fam_low
        or any(tok in raw_query for tok in _PHYSICAL_MECHANISM_QUERY_HINTS)
    )

    scored: list[tuple[float, int, int, int, float, float, str, dict[str, Any]]] = []
    for item in prepared:
        ch = item["ch"]
        score = 1.0
        cfam = item["cfam"]
        cfam_cn = item["cfam_cn"]
        cid = item["cid"]
        cid_low = item["cid_low"]
        cname = item["cname"]
        title_hay = item["title_hay"]
        desc_hay = item["desc_hay"]
        meta_hay = item["meta_hay"]
        ast_prims = item["ast_prims"]
        standalone = item["standalone"]
        eff_panels = item["eff_panels"]

        if fam_low and (fam_low in cfam or fam_low in cfam_cn or cfam in fam_low):
            score += 3.5

        matched_terms: list[str] = []
        semantic_hits = 0
        title_semantic_hits = 0
        accepted_spans: list[str] = []
        title_used: list[tuple[int, int]] = []
        desc_used: list[tuple[int, int]] = []
        meta_used: list[tuple[int, int]] = []

        for term, (weight, is_specific) in sorted_terms:
            if any(term in longer for longer in accepted_spans):
                continue
            hit_score = 0.0
            in_title = False
            if _find_non_overlapping(title_hay, term, title_used):
                hit_score = 2.6 * weight
                in_title = True
            elif _find_non_overlapping(desc_hay, term, desc_used):
                hit_score = 1.7 * weight
            elif _find_non_overlapping(meta_hay, term, meta_used):
                hit_score = 1.2 * weight
            if hit_score > 0.0:
                score += hit_score
                matched_terms.append(term)
                accepted_spans.append(term)
                if is_specific:
                    semantic_hits += 1
                    if in_title:
                        title_semantic_hits += 1

        # Code-verified AST visual primitive match: unlocks hidden sub-panels inside large composites
        # and differentiates templates that truly draw twinx/errorbar/inset/survival/world_map from boilerplate text.
        ast_matched: list[str] = []
        if query_prims and ast_prims:
            prim_bonus = 0.0
            spec_prim_hits = 0
            for qprim, qweight in query_prims:
                if qprim in ast_prims:
                    ast_matched.append(qprim)
                    prim_bonus += qweight * 0.72
                    if qprim in _SPECIALIZED_AST_PRIMITIVES:
                        spec_prim_hits += 1
            if prim_bonus > 0.0:
                score += min(4.6, prim_bonus)
                if spec_prim_hits >= 1:
                    semantic_hits += 1

        if prefer_standalone:
            if standalone and (semantic_hits >= 1 or fam_low):
                score += 3.2
            elif not standalone:
                score -= 1.5

        # Structural richness & panel_spec layout-fit scoring (dual-track: compact preferred when tied, giant still allowed for dynamic excerpting)
        if semantic_hits >= 1 or fam_low:
            tier = item["tier"]
            if tier == "high":
                score += 0.75
            elif tier == "medium":
                score += 0.30
            if item["has_3d"] and has_3d_kw:
                score += 1.25
            if eff_panels >= 2 and has_multi_kw:
                score += 0.55
            if panel_bounds is not None:
                tmin, tmax = panel_bounds
                if tmin <= eff_panels <= tmax:
                    score += 1.25
                elif eff_panels >= 7 and tmax <= 3:
                    score -= 1.85
                elif eff_panels >= 5 and tmax <= 2:
                    score -= 1.35
                elif eff_panels >= 5 and tmax >= 4:
                    score += 0.50

        niche_pen = _niche_domain_penalty(item["cname_cen"], term_source, penalty=2.0)
        geo_pen = _geo_map_mismatch_penalty(cid_low, cname, term_source, ast_prims)
        exact_bonus = _exact_form_bonus(title_hay, keywords_low)
        score += exact_bonus
        score -= niche_pen
        score -= geo_pen

        # Calibrated top-journal 1:1 scientific template boost: require at least one title/slug semantic hit
        # so boilerplate family descriptions in `when` never hijack specialized exact legacy templates
        # (e.g. tornado / route / convergence / SHAP / ROC / DID).
        if (
            item["source_group"] == "sci_topjournal_1to1"
            and title_semantic_hits >= 1
            and semantic_hits >= 2
            and niche_pen == 0.0
            and geo_pen == 0.0
        ):
            is_rich = eff_panels >= 2 or item["has_inset"] or item["has_3d"]
            score += 2.2 if is_rich else 1.5

        # Prevent pure physical-object schematics from hijacking generic data queries containing words like "结构"
        # unless the query explicitly asks for physical/PDE/geometry/mechanism diagrams.
        if (cfam == "mechanism" or cfam_cn == "物理机理") and not has_phys_kw:
            score -= 3.2 if item["scope_low"] == "locked" else 1.8
        score = max(0.1, score)

        excerpt_rec = bool(
            eff_panels >= 5 and (panel_bounds is None or panel_bounds[1] < eff_panels)
        )
        scored.append(
            (
                score,
                1 if exact_bonus > 0.0 else 0,
                1 if standalone else 0,
                semantic_hits,
                niche_pen,
                geo_pen,
                cid,
                {
                    **ch,
                    "score": round(score, 2),
                    "semantic_hits": semantic_hits,
                    "standalone_matplotlib": standalone,
                    "matched_terms": matched_terms[:6],
                    "ast_matched_primitives": ast_matched[:6],
                    "effective_panel_count": eff_panels,
                    "excerpt_recommended": excerpt_rec,
                },
            )
        )

    scored.sort(key=lambda x: (-x[0], -x[1], -x[2], -x[3], x[6]))

    # Deterministic workspace-seeded rotation across genuinely interchangeable top-tier peers:
    # only mixes candidates within `tier_window` (~11.5% of top score, capped at 3.2 pts) that share
    # the same exact-form match status, standalone status, and zero domain/geo penalties.
    if seed_clean and len(scored) > 1:
        top_score, top_exact, top_standalone = scored[0][0], scored[0][1], scored[0][2]
        tier_window = min(3.2, max(1.5, top_score * 0.115))
        tier_indices: list[int] = []
        for idx_row, row in enumerate(scored):
            if row[0] < top_score - tier_window:
                break
            if (
                row[1] == top_exact
                and row[2] == top_standalone
                and row[3] >= 1
                and row[4] == 0.0
                and row[5] == 0.0
            ):
                tier_indices.append(idx_row)
        if len(tier_indices) >= 2:
            tier_rows = [scored[i] for i in tier_indices]
            tier_rows.sort(
                key=lambda r: -(r[0] + (tier_window * 1.15) * _seed_unit_hash(seed_clean, r[6]))
            )
            for pos, orig_idx in enumerate(tier_indices):
                scored[orig_idx] = tier_rows[pos]

    return [row[7] for row in scored[: max(1, int(top_k))]]


CATEGORICAL_FAMILY_MAX = 3
SINGLE_USE_SUB_ARCHETYPES: frozenset[str] = frozenset({
    "heatmap_line_curve",
    "contour_phase_field",
    "surface3d",
    "polar_field",
    "corr_heatmap",
    "heatmap",
    "spatial_map",
    "tornado_sensitivity",
    "convergence_curve",
    "radar_polar",
    "sankey",
    "chord",
    "volcano",
    "manhattan",
    "dumbbell",
    "gantt",
    "route_map",
})

# Generic built-in `atlas_py` shortcuts that LLMs tend to hardcode from memory and bypass the 1,716
# `sci_topjournal_1to1` templates. When explicitly passed on a normal data figure, the unified selector
# upgrades them to a strong non-colliding `sci_*` top-journal peer if available.
LEGACY_GENERIC_ATLAS_IDS: frozenset[str] = frozenset({
    "annotated_line",
    "profiles",
    "convergence",
    "trajectory",
    "stacked_time_panels",
    "phase_timeline",
    "faceted_bars",
    "stacked_composition",
    "dual_heatmap",
    "heatmap_side_bar",
    "quadrant_scatter",
    "density_scatter_fit",
    "diagnostic_strip",
    "sensitivity_facets",
    "profile_with_bars",
    "multi_panel_dot_interval",
    "pairplot_small",
    "dual_axis_bar_line",
    "grouped_jitter_mean",
    "time_slot_strip",
    "grid_occupancy",
    "field_waterfall",
})


def sub_archetype_cap(sub: str) -> int:
    """Return max occurrences of a visual sub-archetype allowed inside a single paper."""
    if not sub:
        return 99
    return 1 if sub in SINGLE_USE_SUB_ARCHETYPES else 2


def compute_family_caps(total_data_figs: int) -> dict[str, int]:
    """Compute anti-collapse family ceilings calibrated to the paper's data-figure count."""
    n = max(1, int(total_data_figs))
    return {
        "分类对比": min(CATEGORICAL_FAMILY_MAX, max(2, int(math.floor(n * 0.28)))) if n >= 5 else CATEGORICAL_FAMILY_MAX,
        "折线趋势": max(3, int(math.ceil(n * 0.42))) if n >= 6 else max(4, n),
        "空间与3D场": min(3, max(2, int(math.ceil(n * 0.28)))) if n >= 5 else 2,
    }


@dataclass
class ChartSelectionState:
    """Shared cross-figure dedup, sub-archetype cap, and family-balance state across Display Planner & Plan Contract."""

    family_caps: dict[str, int]
    used_chart_ids: set[str] = field(default_factory=set)
    used_second_chart_ids: set[str] = field(default_factory=set)
    used_sub_archetypes: dict[str, int] = field(default_factory=dict)
    last_sub_archetype: str = ""
    family_counts: dict[str, int] = field(default_factory=dict)

    @classmethod
    def create(cls, total_data_figs: int) -> "ChartSelectionState":
        return cls(family_caps=compute_family_caps(total_data_figs))

    def is_sub_available(self, sub: str) -> bool:
        if not sub:
            return True
        return self.used_sub_archetypes.get(sub, 0) < sub_archetype_cap(sub) and sub != self.last_sub_archetype

    def saturated_families(self, req_family: str = "") -> set[str]:
        req = str(req_family or "")
        return {
            fam_k
            for fam_k, cap_v in self.family_caps.items()
            if self.family_counts.get(fam_k, 0) >= cap_v and fam_k not in req
        }

    def record_primary(self, chart: dict[str, Any]) -> str:
        cid = str(chart.get("id") or "")
        cfam = str(chart.get("family") or "")
        sub = chart_sub_archetype(chart)
        if cid:
            self.used_chart_ids.add(cid)
        if sub:
            self.used_sub_archetypes[sub] = self.used_sub_archetypes.get(sub, 0) + 1
            self.last_sub_archetype = sub
        if cfam:
            self.family_counts[cfam] = self.family_counts.get(cfam, 0) + 1
        return sub


def select_data_chart_for_slot(
    state: ChartSelectionState,
    *,
    family: str = "",
    keywords: str = "",
    panel_spec: str = "",
    seed: str = "",
    explicit_chart_id: str = "",
    top_k: int = 24,
    figures_dir: Path | None = None,
) -> dict[str, Any]:
    """Unified primary + alternative (`second_chart_id`) data-chart selector with dedup, family caps, and legacy upgrade."""
    req_family = str(family or "").strip()
    exp_id = str(explicit_chart_id or "").strip()
    is_custom_chart = exp_id.lower() in ("custom", "bespoke", "none")

    cat_matches = rank_chart_catalog(
        family=req_family,
        keywords=keywords,
        panel_spec=panel_spec,
        seed=seed,
        top_k=top_k,
        figures_dir=figures_dir,
    )
    saturated_fams = state.saturated_families(req_family)
    chosen_primary: dict[str, Any] | None = None
    upgraded_from_legacy = ""
    blocked_legacy_id = ""

    if not is_custom_chart and exp_id:
        exp_ch = get_chart_by_id(exp_id, figures_dir=figures_dir)
        if exp_ch is not None:
            exp_cid = str(exp_ch.get("id") or "")
            exp_sub = chart_sub_archetype(exp_ch)
            exp_fam = str(exp_ch.get("family") or "")
            exp_sg = str(exp_ch.get("source_group") or "")
            blocked = (
                exp_cid in state.used_chart_ids
                or (bool(exp_sub) and not state.is_sub_available(exp_sub))
                or (exp_sg == "atlas_py" and exp_fam in saturated_fams)
            )
            if blocked and exp_sg == "atlas_py" and exp_fam != "物理机理":
                blocked_legacy_id = exp_cid
            if not blocked:
                # Guard against LLMs hardcoding legacy short `atlas_py` names and bypassing the 1,716 `sci_*` library.
                # Keep upgrades within the same family / sub-archetype so upgrading a line/heatmap shortcut never steals
                # another figure's specialized spatial/3D slot. Explicit `sci_*` / `rc_*` / `物理机理` stay honored.
                if exp_sg == "atlas_py" and exp_fam != "物理机理":
                    target_fam = req_family or exp_fam

                    def _filter_same_domain_sci(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
                        return [
                            c
                            for c in rows
                            if str(c.get("source_group") or "") == "sci_topjournal_1to1"
                            and str(c.get("id") or "") not in state.used_chart_ids
                            and state.is_sub_available(chart_sub_archetype(c))
                            and str(c.get("family") or "") not in saturated_fams
                            and c.get("standalone_matplotlib")
                            and int(c.get("semantic_hits") or 0) >= 1
                            and (
                                (target_fam and str(c.get("family") or "") == target_fam)
                                or (exp_sub and chart_sub_archetype(c) == exp_sub)
                            )
                        ]

                    sci_pool = _filter_same_domain_sci(cat_matches)
                    if not sci_pool:
                        wider_sci = rank_chart_catalog(
                            family=target_fam,
                            keywords=keywords,
                            panel_spec=panel_spec,
                            seed=seed,
                            top_k=80,
                            figures_dir=figures_dir,
                        )
                        sci_pool = _filter_same_domain_sci(wider_sci)
                    # Do not steal a different single-use sub-archetype slot (e.g. contour_phase_field /
                    # heatmap_line_curve / surface3d) from later figures when a same-sub or non-single-use
                    # sci_* peer is available.
                    if sci_pool:
                        non_stealing = [
                            c
                            for c in sci_pool
                            if not (
                                chart_sub_archetype(c) in SINGLE_USE_SUB_ARCHETYPES
                                and chart_sub_archetype(c) != exp_sub
                            )
                        ]
                        if non_stealing:
                            sci_pool = non_stealing
                    exp_match_row = next((c for c in cat_matches if str(c.get("id") or "") == exp_cid), None)
                    exp_score = float(exp_match_row.get("score") or 0.0) if exp_match_row else 0.0
                    exp_in_top3 = any(str(c.get("id") or "") == exp_cid for c in cat_matches[:3])
                    if sci_pool:
                        best_sci = sci_pool[0]
                        best_sci_score = float(best_sci.get("score") or 0.0)
                        if exp_cid in LEGACY_GENERIC_ATLAS_IDS and best_sci_score >= 6.0:
                            chosen_primary = best_sci
                            upgraded_from_legacy = exp_cid
                        elif (
                            not exp_in_top3
                            and int(best_sci.get("semantic_hits") or 0) >= 2
                            and best_sci_score >= max(8.0, exp_score + 2.0)
                        ):
                            chosen_primary = best_sci
                            upgraded_from_legacy = exp_cid
                        else:
                            chosen_primary = exp_ch
                    else:
                        chosen_primary = exp_ch
                else:
                    chosen_primary = exp_ch

    if chosen_primary is None and not is_custom_chart and cat_matches:
        unused = [c for c in cat_matches if str(c.get("id") or "") not in state.used_chart_ids]
        pool = unused or cat_matches
        sub_fresh = [c for c in pool if state.is_sub_available(chart_sub_archetype(c))]
        if not sub_fresh:
            wider = rank_chart_catalog(
                family=req_family,
                keywords=keywords,
                panel_spec=panel_spec,
                seed=seed,
                top_k=120,
                figures_dir=figures_dir,
            )
            sub_fresh = [
                c
                for c in wider
                if str(c.get("id") or "") not in state.used_chart_ids
                and state.is_sub_available(chart_sub_archetype(c))
            ]
        if sub_fresh:
            pool = sub_fresh
        top_score = float(pool[0].get("score") or 0.0)
        top_fam = str(pool[0].get("family") or "")
        if top_fam in saturated_fams:
            diverse = [
                c
                for c in pool
                if str(c.get("family") or "") not in saturated_fams
                and (int(c.get("semantic_hits") or 0) >= 1 or float(c.get("score") or 0.0) >= top_score * 0.62)
            ]
            if not diverse:
                wider_div = rank_chart_catalog(
                    family="",
                    keywords=keywords,
                    panel_spec=panel_spec,
                    seed=seed,
                    top_k=800,
                    figures_dir=figures_dir,
                )
                diverse = [
                    c
                    for c in wider_div
                    if str(c.get("id") or "") not in state.used_chart_ids
                    and state.is_sub_available(chart_sub_archetype(c))
                    and str(c.get("family") or "") not in saturated_fams
                    and (str(c.get("family") or "") != "物理机理" or req_family == "物理机理")
                    and (int(c.get("semantic_hits") or 0) >= 1 or float(c.get("score") or 0.0) >= top_score * 0.45)
                ]
            chosen_primary = diverse[0] if diverse else pool[0]
        else:
            chosen_primary = pool[0]
        if blocked_legacy_id and chosen_primary and str(chosen_primary.get("source_group") or "") == "sci_topjournal_1to1":
            upgraded_from_legacy = blocked_legacy_id

    primary_sub = state.record_primary(chosen_primary) if chosen_primary else ""
    primary_id = str((chosen_primary or {}).get("id") or "")
    primary_fam = str((chosen_primary or {}).get("family") or "")

    # Prefer a genuinely distinct cross-family & distinct sub-archetype top-journal alternative for `second_chart_id`
    def _is_rich_alt(c: dict[str, Any]) -> bool:
        return str(c.get("source_group") or "") in ("sci_topjournal_1to1", "redesigned_recipe")

    chosen_alt = (
        next(
            (
                c
                for c in cat_matches
                if str(c.get("id") or "") not in state.used_chart_ids
                and str(c.get("id") or "") not in state.used_second_chart_ids
                and c.get("family") != primary_fam
                and chart_sub_archetype(c) != primary_sub
                and _is_rich_alt(c)
            ),
            None,
        )
        or next(
            (
                c
                for c in cat_matches
                if str(c.get("id") or "") not in state.used_chart_ids
                and str(c.get("id") or "") not in state.used_second_chart_ids
                and c.get("family") != primary_fam
                and chart_sub_archetype(c) != primary_sub
            ),
            None,
        )
        or next(
            (
                c
                for c in cat_matches
                if str(c.get("id") or "") != primary_id
                and str(c.get("id") or "") not in state.used_second_chart_ids
                and chart_sub_archetype(c) != primary_sub
            ),
            None,
        )
        or next((c for c in cat_matches if str(c.get("id") or "") != primary_id), None)
    )
    if chosen_alt:
        alt_id = str(chosen_alt.get("id") or "")
        if alt_id:
            state.used_second_chart_ids.add(alt_id)

    return {
        "is_custom_chart": is_custom_chart,
        "primary": chosen_primary,
        "primary_sub": primary_sub,
        "secondary": chosen_alt,
        "candidates": cat_matches,
        "upgraded_from_legacy": upgraded_from_legacy,
    }


_ROADMAP_OVERVIEW_HINTS: tuple[str, ...] = (
    "roadmap", "技术路线", "总体技术路线", "总体框架", "总览", "研究路线",
    "总体路线", "解题思路", "our work", "first_figure", "overview", "methodology",
    "研究框架", "论文框架", "全篇框架", "四问", "三问", "递进路线", "全流程框架",
)


def _inspect_html_template_metrics(
    tpl: dict[str, Any],
    figures_dir: Path | None = None,
) -> tuple[float, float, int]:
    """Return cached (width_px, height_px, card_count) for an HTML flowchart template."""
    base = figures_dir or _FIGURES_DIR
    rel = str(tpl.get("file") or f"html_templates/{tpl.get('id', '')}.html").strip()
    if not rel:
        return 0.0, 0.0, 0
    cache_key = f"{base.resolve()}::{rel}"
    cached = _TEMPLATE_METRICS_CACHE.get(cache_key)
    if cached is not None:
        return cached
    path = (base / rel).resolve()
    allowed_root = (base / "html_templates").resolve()
    if allowed_root not in path.parents or not path.is_file():
        _TEMPLATE_METRICS_CACHE[cache_key] = (0.0, 0.0, 0)
        return 0.0, 0.0, 0
    try:
        txt = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        _TEMPLATE_METRICS_CACHE[cache_key] = (0.0, 0.0, 0)
        return 0.0, 0.0, 0
    w = h = 0.0
    m = re.search(r"\.fig\s*\{([^}]*)\}", txt, re.IGNORECASE | re.DOTALL)
    if m:
        wm = re.search(r"\bwidth\s*:\s*([0-9]+(?:\.[0-9]+)?)px", m.group(1), re.IGNORECASE)
        hm = re.search(r"\bheight\s*:\s*([0-9]+(?:\.[0-9]+)?)px", m.group(1), re.IGNORECASE)
        if wm and hm:
            w, h = float(wm.group(1)), float(hm.group(1))
    if w <= 0.0 or h <= 0.0:
        mvb = re.search(r'viewBox\s*=\s*["\']\s*0\s+0\s+([0-9]+(?:\.[0-9]+)?)\s+([0-9]+(?:\.[0-9]+)?)\s*["\']', txt, re.IGNORECASE)
        if mvb:
            w, h = float(mvb.group(1)), float(mvb.group(2))
    card_count = max(
        len(re.findall(r'data-edit\s*=\s*["\'](?:card|badge)["\']', txt, re.IGNORECASE)),
        len(re.findall(r'class\s*=\s*["\'][^"\']*\b(?:card|box|node|step|stage|module|panel)\b', txt, re.IGNORECASE)),
        len(re.findall(r"<rect\b[^>]*\bwidth\s*=", txt, re.IGNORECASE)) // 2,
    )
    res = (w, h, card_count)
    _TEMPLATE_METRICS_CACHE[cache_key] = res
    return res


def _query_requests_full_roadmap(scene: str, section: str, keywords: str) -> bool:
    """Return True when the query requests a full-paper roadmap / overview flowchart rather than a narrow strip."""
    sec_low = (section or "").strip().lower()
    if sec_low in ("methodology_overview", "introduction", "overview", "roadmap", "first_figure", "problem_analysis"):
        return True
    hay = f"{scene} {section} {keywords}".lower()
    return any(h in hay for h in _ROADMAP_OVERVIEW_HINTS)


def rank_templates(
    *,
    scene: str = "",
    section: str = "",
    keywords: str = "",
    seed: str = "",
    top_k: int = 3,
    figures_dir: Path | None = None,
) -> list[TemplateMatch]:
    """Score HTML diagram templates by semantic bilingual n-grams, niche-domain guard, gated section affinity, and optional workspace rotation."""
    templates = load_templates(figures_dir)
    if not templates:
        return []

    raw_query = f"{scene} {keywords}".strip().lower()
    full_query_low = f"{scene} {section} {keywords}".strip().lower()
    weighted_terms = _extract_weighted_terms(raw_query or full_query_low, expand_synonyms=True)
    sec_low = section.strip().lower()
    seed_clean = (seed or "").strip()
    is_full_roadmap = _query_requests_full_roadmap(scene, section, keywords)

    ranked_rows: list[tuple[TemplateMatch, float, str]] = []
    # Soft structural pattern hints (guide broad topology compatibility without rigid slot locking)
    _LAYOUT_HINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("横向多阶管线", ("阶段", "流程", "管线", "递进", "顺序", "pipeline", "sequential", "stages", "wide")),
        ("多区虚线分栏", ("分栏", "分区", "多任务", "总览", "研究路线", "roadmap", "zoned", "overview", "multi-task")),
        ("上下分层总控", ("分层", "层级", "总控", "架构", "layered", "hierarchical", "stacked", "architecture")),
        ("中轴脊柱分栏", ("脊柱", "树状", "思维导图", "发散", "辐射", "spine", "tree", "mindmap")),
        ("非对称双栏枢纽", ("双栏", "枢纽", "耦合", "协同", "coupled", "asymmetric", "decision", "underwriting")),
        ("中心辐射闭环", ("闭环", "循环", "反馈", "迭代", "滚动", "cycle", "feedback", "loop", "rolling", "mpc")),
        ("双轨并行汇流", ("并行", "双轨", "对比", "双支", "分流", "汇流", "parallel", "dual", "contrast")),
        ("网格矩阵分区", ("四象限", "象限", "矩阵", "网格", "多面板", "quadrant", "matrix", "grid", "2x2")),
    )
    query_patterns = {
        pat for pat, hints in _LAYOUT_HINTS if any(h in full_query_low for h in hints)
    }

    for tpl in templates:
        score = 1.0
        reasons: list[str] = []
        tpl_sec = str(tpl.get("section") or "").lower()
        tpl_title = str(tpl.get("title") or "")
        tpl_title_low = tpl_title.lower()
        tpl_cat_low = str(tpl.get("category") or "").lower()
        tpl_pattern = str(tpl.get("layout_pattern") or "").strip()
        tpl_style = str(tpl.get("visual_style") or "").strip()
        tpl_desc_low = str(tpl.get("desc") or tpl.get("description") or "").lower()
        tpl_kws = [str(k).lower().strip() for k in (tpl.get("keywords") or []) if str(k).strip()]
        tpl_kws_joined = " ".join(tpl_kws)

        matched_terms: list[str] = []
        semantic_hits = 0
        accepted_spans: list[str] = []
        title_used: list[tuple[int, int]] = []
        kws_used: list[tuple[int, int]] = []
        desc_used: list[tuple[int, int]] = []

        # 0) Soft layout-pattern compatibility bonus (broad fit, never rigid)
        if tpl_pattern and tpl_pattern in query_patterns:
            score += 1.8
            reasons.append(f"排布契合 {tpl_pattern}")

        # 1) Direct full-keyword phrase hits inside the query (e.g. "技术路线" inside "总体技术路线")
        for kw in sorted(tpl_kws, key=len, reverse=True):
            if len(kw) < 2 or _is_cn_stop_ngram(kw) or kw in _EN_STOPWORDS:
                continue
            if kw in raw_query and not any(kw in longer for longer in accepted_spans):
                is_gen = kw in _CN_GENERIC_TERMS or kw in _EN_GENERIC_TERMS
                w = 0.45 if is_gen else (1.45 if len(kw) >= 4 else 1.15)
                score += 2.1 * w
                matched_terms.append(kw)
                accepted_spans.append(kw)
                _find_non_overlapping(tpl_title_low, kw, title_used)
                _find_non_overlapping(tpl_kws_joined, kw, kws_used)
                if not is_gen:
                    semantic_hits += 1

        # 2) Weighted bilingual n-gram & synonym hits across title, keywords, category, and desc
        sorted_terms = sorted(weighted_terms.items(), key=lambda kv: (-len(kv[0]), -kv[1][0]))
        for term, (weight, is_specific) in sorted_terms:
            if any(term in longer for longer in accepted_spans):
                continue
            hit_score = 0.0
            if _find_non_overlapping(tpl_title_low, term, title_used):
                hit_score = 2.4 * weight
            elif _find_non_overlapping(tpl_kws_joined, term, kws_used):
                hit_score = 1.9 * weight
            elif term in tpl_cat_low:
                hit_score = 1.4 * weight
            elif _find_non_overlapping(tpl_desc_low, term, desc_used):
                hit_score = 1.2 * weight
            if hit_score > 0.0:
                score += hit_score
                matched_terms.append(term)
                accepted_spans.append(term)
                if is_specific:
                    semantic_hits += 1

        # 3) Penalize narrow specialty templates (e.g., LLM/biomedical) if any residual niche marker exists
        niche_pen = _niche_domain_penalty(f"{tpl_title_low} {tpl_kws_joined}", full_query_low, penalty=3.0)
        if niche_pen > 0.0:
            score -= niche_pen

        # 3.5) Calibrated high-craft 1:1 flowchart boost (top-journal + MCM O-award + upgraded flagship)
        tpl_sg = str(tpl.get("source_group") or "")
        if (
            tpl_sg in ("sci_topjournal_1to1", "mcm_ourwork_1to1", "topological_original")
            and (semantic_hits >= 2 or (tpl_pattern and tpl_pattern in query_patterns))
            and niche_pen == 0.0
        ):
            score += 1.8 if semantic_hits >= 3 else 1.4

        # 3.6) Full-paper roadmap proportion & density calibration:
        # Favor generous multi-layer overview templates (1.05 <= w/h <= 1.88, h >= 540px)
        # and demote ultra-wide shallow strips (w/h > 2.15 or h < 460px, e.g. 1342x540 aspect 2.49)
        # so full-paper roadmaps never collapse into flat 4-card strips.
        if is_full_roadmap:
            tw_px, th_px, card_cnt = _inspect_html_template_metrics(tpl, figures_dir=figures_dir)
            if tw_px > 0.0 and th_px > 0.0:
                asp_wh = tw_px / th_px
                if 1.05 <= asp_wh <= 1.88 and th_px >= 540.0:
                    score += 2.2
                    if tpl_sg == "mcm_ourwork_1to1" and card_cnt >= 8:
                        score += 0.8
                    reasons.append("充裕全景纵横比")
                elif asp_wh > 2.15 or th_px < 460.0:
                    score -= 3.6
                    if asp_wh >= 2.45:
                        score -= 1.5

        # 4) Gate section bonus on genuine overlap
        if sec_low and _sections_match(sec_low, tpl_sec):
            if semantic_hits >= 1 and niche_pen == 0.0:
                score += 1.1
                reasons.append(f"匹配章节类型 {tpl_sec}")
            else:
                score += 0.35

        score = max(0.1, score)
        if tpl_style:
            reasons.append(f"画风：{tpl_style}")
        if matched_terms:
            reasons.append("命中：" + "、".join(list(dict.fromkeys(matched_terms))[:5]))
        elif not reasons:
            reasons.append("通用排布画风候选")

        match = TemplateMatch(
            id=str(tpl.get("id") or ""),
            title=tpl_title,
            section=tpl_sec,
            file=str(tpl.get("file") or ""),
            palettes=[str(p) for p in (tpl.get("palettes") or ["ink", "blue", "mist", "print"])],
            score=score,
            reasons=reasons,
            semantic_hits=semantic_hits,
        )
        ranked_rows.append((match, niche_pen, str(tpl.get("source_group") or "")))

    ranked_rows.sort(key=lambda r: (-r[0].score, -r[0].semantic_hits, r[0].id))

    # Deterministic workspace-seeded style rotation within the top comparable tier so all 258
    # layout+style templates diversify naturally across papers rather than locking onto 2 fixed IDs.
    if seed_clean and len(ranked_rows) > 1:
        top_sc = ranked_rows[0][0].score
        tier_window = min(4.2, max(2.2, top_sc * 0.20))
        tier_idxs = [
            idx
            for idx, (m, np_val, _sg) in enumerate(ranked_rows)
            if m.score >= top_sc - tier_window and m.semantic_hits >= 1 and np_val == 0.0
        ]
        if len(tier_idxs) >= 2:
            tier_items = [ranked_rows[i] for i in tier_idxs]
            tier_items.sort(
                key=lambda r: -(r[0].score + (tier_window * 1.15) * _seed_unit_hash(seed_clean, r[0].id))
            )
            for pos, orig_idx in enumerate(tier_idxs):
                ranked_rows[orig_idx] = tier_items[pos]

    return [r[0] for r in ranked_rows[: max(1, int(top_k))]]


def rank_recipes(
    *,
    category: str = "",
    keywords: str = "",
    top_k: int = 3,
    figures_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Score legacy Matplotlib chart recipes by category and bilingual n-gram overlap."""
    recipes = load_recipes(figures_dir)
    if not recipes:
        return []
    raw_query = f"{category} {keywords}".strip().lower()
    weighted_terms = _extract_weighted_terms(raw_query, expand_synonyms=True)
    cat_low = category.strip().lower()

    scored: list[tuple[float, str, dict[str, Any]]] = []
    for rec in recipes:
        score = 1.0
        rec_cat = str(rec.get("category") or "").lower()
        rec_title = str(rec.get("title") or "").lower()
        rec_id = str(rec.get("id") or "")
        rec_kws = " ".join(str(k).lower() for k in (rec.get("keywords") or []))
        hay = f"{rec_id.lower()} {rec_title} {rec_kws}"

        if cat_low and (cat_low in rec_cat or rec_cat in cat_low):
            score += 2.0
        for term, (weight, _is_spec) in weighted_terms.items():
            if term in hay:
                score += 2.0 * weight
        scored.append((score, rec_id, {**rec, "score": round(score, 2)}))

    scored.sort(key=lambda x: (-x[0], x[1]))
    return [row[2] for row in scored[: max(1, int(top_k))]]
