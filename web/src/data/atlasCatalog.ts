/* Built-in catalog of 15 academic modeling diagram templates with backend template merging. */

import type { AtlasTemplate } from "../types/studio";

export const BUILTIN_ATLAS_TEMPLATES: AtlasTemplate[] = [
  { id: "roadmap-pipeline", title: "总体建模技术路线图", section: "问题分析", desc: "串联审题假设、多问耦合、求解验证与政策建议的全局框架。", nodes: ["赛题与数据输入", "问题一：机理建模", "问题二：多目标优化", "灵敏度与鲁棒验证", "决策建议成稿"] },
  { id: "optimization-model", title: "优化模型输入-约束-目标架构图", section: "模型建立", desc: "展示决策变量、物理约束集与多目标权衡结构。", nodes: ["边界参数输入", "决策变量定义", "安全容量约束", "成本/碳排目标", "最优调度方案"] },
  { id: "nsga2-flow", title: "多目标优化 NSGA-II / ε-约束求解流程", section: "算法求解", desc: "非支配排序、拥挤度计算与帕累托前沿筛选流程。", nodes: ["初始化可行种群", "快速非支配排序", "拥挤度距离计算", "交叉变异精英保留", "帕累托折衷解集"] },
  { id: "milp-architecture", title: "混合整数规划分解与割平面架构", section: "算法求解", desc: "主问题与子问题协同迭代，保障全局最优性。", nodes: ["整数决策主问题", "连续松弛子问题", "有效割平面生成", "上下界收敛检验", "全局最优整数解"] },
  { id: "ode-compartment", title: "动力学微分方程仓室转移图", section: "模型建立", desc: "刻画多状态群体随时间演化的转移速率与反馈。", nodes: ["初始状态存量", "核心转移速率项", "外部干预调节", "微分方程积分", "稳态与阈值分析"] },
  { id: "control-feedback", title: "闭环反馈控制与预测控制 (MPC) 框图", section: "模型建立", desc: "滚动时域优化与实时观测误差修正闭环体系。", nodes: ["参考轨迹设定", "滚动优化控制器", "受控物理系统", "状态估计与滤波", "扰动前馈补偿"] },
  { id: "prediction-ensemble", title: "时间序列分解与多模型集成预测框架", section: "模型建立", desc: "融合趋势分解、时序学习与动态加权残差修正。", nodes: ["趋势/周期分解", "统计基线模型", "非线性学习模型", "误差倒数加权", "区间预测输出"] },
  { id: "mcdm-hierarchy", title: "主客观组合赋权与综合评价层次图", section: "综合评价", desc: "结合专家层次判断与熵权客观离散度的多层评价。", nodes: ["多维原始指标", "主观层次赋权", "客观熵权修正", "博弈论组合权重", "TOPSIS 排序"] },
  { id: "graph-network-flow", title: "复杂网络拓扑与物流路径调度架构", section: "模型建立", desc: "节点容量、弧段阻抗与多车协同路径图论框架。", nodes: ["路网拓扑抽象", "节点供需约束", "时间窗载重限制", "路径邻域搜索", "鲁棒配送方案"] },
  { id: "survival-cohort", title: "生存分析删失队列与风险评估流程", section: "模型建立", desc: "处理右删失样本、比例风险检验与曲线外推。", nodes: ["队列删失标注", "KM 曲线估计", "Cox 比例风险", "风险比分层检验", "长期生存预测"] },
  { id: "monte-carlo-uq", title: "蒙特卡洛不确定性传播与收敛流程", section: "检验验证", desc: "对随机参数拉丁超立方抽样并量化置信区间。", nodes: ["参数分布拟合", "拉丁超立方抽样", "批量模型仿真", "均值方差收敛", "95% 置信区间"] },
  { id: "sensitivity-workflow", title: "全局敏感性与极端压力测试验证架构", section: "检验验证", desc: "识别关键主导参数并验证极端扰动下的稳定性。", nodes: ["基准稳态解", "Sobol 方差分解", "单参数摄动扫描", "极端场景压力测试", "稳定性边界结论"] },
  { id: "data-preprocessing", title: "原始数据清洗、对齐与特征工程管线", section: "数据准备", desc: "统一缺失值插补、异常点剔除与跨表时间对齐。", nodes: ["多源异构表读取", "3σ/IQR 异常检测", "样条插值对齐", "量纲归一化", "建模特征矩阵"] },
  { id: "system-coupling", title: "多子问题跨尺度耦合与反馈传递图", section: "问题分析", desc: "呈现多问之间的数据传递与参数耦合闭环。", nodes: ["问题一特征提取", "问题二机理预测", "问题三协同调度", "问题四政策评估", "跨问一致校验"] },
  { id: "decision-framework", title: "决策建议与政策落地实施矩阵图", section: "结论建议", desc: "将定量最优解转化为分阶段可执行的政策清单。", nodes: ["模型量化结论", "成本收益权衡", "短期应急措施", "中长期规划建议", "预期改善成效"] },
];

export interface BackendFigureTemplate {
  id: string;
  title?: string;
  name?: string;
  section?: string;
  description?: string;
  keywords?: string[];
}

const SECTION_LABELS: Record<string, string> = {
  problem_analysis: "问题分析",
  data_preparation: "数据准备",
  model_formulation: "模型建立",
  algorithm: "算法求解",
  solver: "算法求解",
  evaluation: "综合评价",
  validation: "检验验证",
  sensitivity: "检验验证",
  conclusion: "结论建议",
  diagram: "模型建立",
};

function localizeSection(raw?: string, fallback = "模型建立"): string {
  const s = String(raw || "").trim();
  if (!s) return fallback;
  return SECTION_LABELS[s.toLowerCase()] || s;
}

export function mergeAtlasTemplates(backendItems: BackendFigureTemplate[]): AtlasTemplate[] {
  if (!backendItems.length) return BUILTIN_ATLAS_TEMPLATES;
  const byId = new Map(BUILTIN_ATLAS_TEMPLATES.map((t) => [t.id, t]));
  const result: AtlasTemplate[] = [];
  const seen = new Set<string>();

  for (const item of backendItems) {
    const id = String(item.id || "").trim();
    if (!id || seen.has(id)) continue;
    seen.add(id);
    const preset = byId.get(id);
    if (preset) {
      result.push({
        ...preset,
        title: item.title || preset.title,
        section: preset.section,
        desc: item.description || preset.desc,
      });
    } else {
      const kws = (item.keywords || []).slice(0, 5);
      result.push({
        id,
        title: item.title || item.name || id,
        section: localizeSection(item.section),
        desc: item.description || "学术建模结构图模板。",
        nodes: kws.length >= 3 ? kws : ["输入参数", "核心机理", "约束求解", "灵敏度校验", "结果输出"],
      });
    }
  }

  for (const preset of BUILTIN_ATLAS_TEMPLATES) {
    if (!seen.has(preset.id)) result.push(preset);
  }
  return result;
}

export function findAtlasTemplate(list: AtlasTemplate[], tplId?: string): AtlasTemplate {
  return list.find((t) => t.id === tplId) || BUILTIN_ATLAS_TEMPLATES[0];
}
