"""Bilingual template and scientific chart catalog scoring matcher for figure selection."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_FIGURES_DIR = Path(__file__).resolve().parent
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_STANDALONE_SCRIPT_CACHE: dict[str, bool] = {}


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
        head = path.read_text(encoding="utf-8-sig", errors="replace")[:4000]
    except OSError:
        _STANDALONE_SCRIPT_CACHE[cache_key] = False
        return False
    ok = ("atlas_runtime" not in head) and ("atlas_lib" not in head) and ("matplotlib" in head)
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
        ("两阶段", "双层", "主从", "博弈", "耦合", "bilevel"),
        (("两阶段", 0.95), ("双层", 0.9), ("耦合", 0.85), ("博弈", 0.8)),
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
    "大模型", "智能体", "llm", "rag", "agent", "transformer", "扩散模型", "diffusion",
    "基因", "rna", "dna", "单细胞", "蛋白", "细胞", "临床", "病理", "手术", "肿瘤",
    "癌症", "胚胎", "生物标志物", "生存分析", "meta 分析", "meta分析",
    "遥感", "卫星", "地震", "气象", "黄河", "水沙", "光刻", "芯片", "量子",
    "联邦学习", "区块链", "波特五力", "swot", "知识图谱", "强化学习", "sarima",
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


def load_templates(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all diagram template descriptors from core/figures/templates.json."""
    base = figures_dir or _FIGURES_DIR
    path = base / "templates.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get("templates") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def load_recipes(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all academic chart recipes from core/figures/recipes.json."""
    base = figures_dir or _FIGURES_DIR
    path = base / "recipes.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get("recipes") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def load_chart_catalog(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load the scientific data, 3D field, and mechanism vector chart catalog."""
    base = figures_dir or _FIGURES_DIR
    path = base / "chart_catalog.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    rows = raw.get("charts") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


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
    """Look up a single scientific chart catalog descriptor by validated ID."""
    cid = str(chart_id or "").strip()
    if not _SAFE_ID_RE.fullmatch(cid):
        return None
    for ch in load_chart_catalog(figures_dir):
        if str(ch.get("id") or "") == cid:
            return ch
    return None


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


# Geographic map guard: prevent world/regional choropleth maps (`spatial_map*`, 全球/南美/流域/海表)
# from hijacking non-geographic PDE/modeling queries unless the query asks for geography/maps.
_GEO_MAP_TEMPLATE_MARKERS: tuple[str, ...] = (
    "spatial_map", "全球", "南美", "北美", "欧洲", "非洲", "亚洲", "流域", "海表", "保护区",
    "大洲", "世界地图", "世界", "纬向", "纬度", "气候带", "海洋", "国别", "choropleth",
)
_GEO_MAP_QUERY_HINTS: tuple[str, ...] = (
    "地图", "地理", "全球", "区域分布", "经纬度", "流域", "省", "城市", "国家", "气候",
    "海表", "海洋", "生态", "保护区", "坐标", "网点", "路径", "配送区", "map", "geo", "global", "region", "country",
)


def chart_sub_archetype(ch: dict[str, Any] | str) -> str:
    """Return canonical visual sub-archetype bucket so visually sibling templates never repeat in one paper."""
    cid = str(ch.get("id") if isinstance(ch, dict) else ch or "").strip().lower()
    if not cid or cid in ("custom", "bespoke", "none"):
        return ""
    m = re.match(r"^sci_\d+_(.+)$", cid)
    slug = m.group(1) if m else re.sub(r"^rc_\d+_", "", cid)
    if "spatial_map" in slug:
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


def _geo_map_mismatch_penalty(cid_low: str, cname_low: str, query_low: str) -> float:
    """Penalize geographic world/regional map charts when the query is non-geographic."""
    hay = f"{cid_low} {cname_low}"
    if any(m in hay for m in _GEO_MAP_TEMPLATE_MARKERS) and not any(h in query_low for h in _GEO_MAP_QUERY_HINTS):
        return 6.0
    return 0.0


def _niche_domain_penalty(candidate_title_low: str, query_low: str, *, penalty: float) -> float:
    """Penalize narrow specialty templates when their specialty marker is absent from the query."""
    for marker in _NICHE_DOMAIN_MARKERS:
        if marker in candidate_title_low and marker not in query_low:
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


def rank_chart_catalog(
    *,
    family: str = "",
    keywords: str = "",
    top_k: int = 5,
    prefer_standalone: bool = True,
    figures_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Score all scientific chart catalog entries by family, bilingual n-grams, synonyms, and standalone runnability."""
    charts = load_chart_catalog(figures_dir)
    if not charts:
        return []
    raw_query = f"{family} {keywords}".strip().lower()
    weighted_terms = _extract_weighted_terms(raw_query, expand_synonyms=True)
    fam_low = family.strip().lower()

    scored: list[tuple[float, int, int, str, dict[str, Any]]] = []
    for ch in charts:
        score = 1.0
        cfam = str(ch.get("family_key") or "").lower()
        cfam_cn = str(ch.get("family") or "").lower()
        cid = str(ch.get("id") or "")
        cname = str(ch.get("name") or "").lower()
        cen = str(ch.get("en") or "").lower()
        cwhen = str(ch.get("when") or "").lower()
        cdesc = str(ch.get("desc") or "").lower()
        cshape = str(ch.get("data_shape") or "").lower()
        cprims = " ".join(str(p).lower() for p in (ch.get("primitives") or []))

        title_hay = f"{cid.lower()} {cname} {cen}"
        desc_hay = f"{cwhen} {cdesc}"
        meta_hay = f"{cfam} {cfam_cn} {cshape} {cprims}"

        if fam_low and (fam_low in cfam or fam_low in cfam_cn or cfam in fam_low):
            score += 3.5

        matched_terms: list[str] = []
        semantic_hits = 0
        sorted_terms = sorted(weighted_terms.items(), key=lambda kv: (-len(kv[0]), -kv[1][0]))
        accepted_spans: list[str] = []
        title_used: list[tuple[int, int]] = []
        desc_used: list[tuple[int, int]] = []
        meta_used: list[tuple[int, int]] = []

        for term, (weight, is_specific) in sorted_terms:
            if any(term in longer for longer in accepted_spans):
                continue
            hit_score = 0.0
            if _find_non_overlapping(title_hay, term, title_used):
                hit_score = 2.6 * weight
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

        standalone = is_standalone_chart_script(ch, figures_dir)
        if prefer_standalone:
            if standalone and (semantic_hits >= 1 or fam_low):
                score += 3.2
            elif not standalone:
                score -= 1.5

        # Structural richness boost: reward multi-panel / 3D / inset / publication-grade templates when semantically relevant
        if semantic_hits >= 1 or fam_low:
            tier = str(ch.get("richness_tier") or "").lower()
            if tier == "high":
                score += 0.75
            elif tier == "medium":
                score += 0.30
            if bool(ch.get("has_3d")) and any(k in raw_query for k in ("3d", "三维", "曲面", "响应面", "立体", "surface")):
                score += 1.25
            if int(ch.get("panel_count") or 1) >= 2 and any(
                k in raw_query for k in ("多联", "组合", "分面", "联合", "panel", "inset", "放大", "残差", "双联", "对照")
            ):
                score += 0.55

        niche_pen = _niche_domain_penalty(f"{cname} {cen}", raw_query, penalty=2.0)
        geo_pen = _geo_map_mismatch_penalty(cid.lower(), cname, raw_query)
        score -= niche_pen
        score -= geo_pen

        # Calibrated top-journal 1:1 scientific template boost: elevate matched multi-panel sci_* charts
        # without overriding specialized exact legacy templates (e.g. tornado / route / convergence).
        if (
            str(ch.get("source_group") or "") == "sci_topjournal_1to1"
            and semantic_hits >= 2
            and niche_pen == 0.0
            and geo_pen == 0.0
        ):
            is_rich = int(ch.get("panel_count") or 1) >= 2 or bool(ch.get("has_inset")) or bool(ch.get("has_3d"))
            score += 4.2 if is_rich else 3.2

        # Prevent pure physical-object schematics from hijacking generic data queries containing words like "结构"
        # unless the query explicitly asks for physical/PDE/geometry/mechanism diagrams.
        if (
            (cfam == "mechanism" or cfam_cn == "物理机理")
            and "物理" not in fam_low
            and "机理" not in fam_low
            and "mechanism" not in fam_low
            and not any(tok in raw_query for tok in _PHYSICAL_MECHANISM_QUERY_HINTS)
        ):
            score -= 3.2 if str(ch.get("scope") or "").lower() == "locked" else 1.8
        score = max(0.1, score)
        scored.append(
            (
                score,
                1 if standalone else 0,
                semantic_hits,
                cid,
                {
                    **ch,
                    "score": round(score, 2),
                    "semantic_hits": semantic_hits,
                    "standalone_matplotlib": standalone,
                    "matched_terms": matched_terms[:6],
                },
            )
        )
    scored.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]))
    return [row[4] for row in scored[: max(1, int(top_k))]]


def rank_templates(
    *,
    scene: str = "",
    section: str = "",
    keywords: str = "",
    top_k: int = 3,
    figures_dir: Path | None = None,
) -> list[TemplateMatch]:
    """Score HTML diagram templates by semantic bilingual n-grams, niche-domain guard, and gated section affinity."""
    templates = load_templates(figures_dir)
    if not templates:
        return []

    raw_query = f"{scene} {keywords}".strip().lower()
    full_query_low = f"{scene} {section} {keywords}".strip().lower()
    weighted_terms = _extract_weighted_terms(raw_query or full_query_low, expand_synonyms=True)
    sec_low = section.strip().lower()

    ranked: list[TemplateMatch] = []
    for tpl in templates:
        score = 1.0
        reasons: list[str] = []
        tpl_sec = str(tpl.get("section") or "").lower()
        tpl_title = str(tpl.get("title") or "")
        tpl_title_low = tpl_title.lower()
        tpl_cat_low = str(tpl.get("category") or "").lower()
        tpl_desc_low = str(tpl.get("desc") or tpl.get("description") or "").lower()
        tpl_kws = [str(k).lower().strip() for k in (tpl.get("keywords") or []) if str(k).strip()]
        tpl_kws_joined = " ".join(tpl_kws)

        matched_terms: list[str] = []
        semantic_hits = 0
        accepted_spans: list[str] = []
        title_used: list[tuple[int, int]] = []
        kws_used: list[tuple[int, int]] = []
        desc_used: list[tuple[int, int]] = []

        # 1) Direct full-keyword phrase hits inside the query (e.g. "技术路线" inside "总体技术路线")
        for kw in sorted(tpl_kws, key=len, reverse=True):
            if len(kw) < 2 or _is_cn_stop_ngram(kw) or kw in _EN_STOPWORDS:
                continue
            if kw in raw_query and not any(kw in longer for longer in accepted_spans):
                is_gen = kw in _CN_GENERIC_TERMS or kw in _EN_GENERIC_TERMS
                w = 0.4 if is_gen else (1.45 if len(kw) >= 4 else 1.15)
                score += 2.2 * w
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
                hit_score = 2.6 * weight
            elif _find_non_overlapping(tpl_kws_joined, term, kws_used):
                hit_score = 2.0 * weight
            elif term in tpl_cat_low:
                hit_score = 1.4 * weight
            elif _find_non_overlapping(tpl_desc_low, term, desc_used):
                hit_score = 1.25 * weight
            if hit_score > 0.0:
                score += hit_score
                matched_terms.append(term)
                accepted_spans.append(term)
                if is_specific:
                    semantic_hits += 1

        # 3) Penalize narrow specialty templates (e.g., LLM/biomedical) when absent from query
        niche_pen = _niche_domain_penalty(f"{tpl_title_low} {tpl_kws_joined}", full_query_low, penalty=3.5)
        if niche_pen > 0.0:
            score -= niche_pen

        # 3.5) Calibrated top-journal 1:1 flowchart boost when genuinely semantically matched
        if (
            str(tpl.get("source_group") or "") == "sci_topjournal_1to1"
            and semantic_hits >= 2
            and niche_pen == 0.0
        ):
            score += 1.8 if semantic_hits >= 3 else 1.4

        # 4) Gate section bonus on genuine semantic overlap so blind section matching never hijacks ranking
        if sec_low and _sections_match(sec_low, tpl_sec):
            if semantic_hits >= 1 and niche_pen == 0.0:
                score += 1.2
                reasons.append(f"匹配章节类型 {tpl_sec}")
            else:
                score += 0.35

        score = max(0.1, score)
        if matched_terms:
            reasons.append("命中关键词：" + "、".join(list(dict.fromkeys(matched_terms))[:5]))
        elif not reasons:
            reasons.append("通用建模流程图候选")

        ranked.append(
            TemplateMatch(
                id=str(tpl.get("id") or ""),
                title=tpl_title,
                section=tpl_sec,
                file=str(tpl.get("file") or ""),
                palettes=[str(p) for p in (tpl.get("palettes") or ["ink", "blue", "mist", "print"])],
                score=score,
                reasons=reasons,
                semantic_hits=semantic_hits,
            )
        )

    ranked.sort(key=lambda m: (-m.score, -m.semantic_hits, m.id))
    return ranked[: max(1, int(top_k))]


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
