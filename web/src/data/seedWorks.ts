/* Demo seed workspaces used as graceful fallback when no backend workspaces exist yet. */

import type { WorkItem } from "../types/studio";

export function createSeedWorks(): WorkItem[] {
  return [
    {
      id: "work-mcm-c",
      name: "2026 MCM Problem C · 城市微电网弹性调度",
      contestId: "mcm",
      contestLabel: "MCM / ICM",
      status: "running",
      currentStage: "U3",
      focusedStage: "U3",
      asideTab: "stage-detail",
      confirmMode: "manual",
      outputDir: "D:\\MathModeling\\Outputs\\2026_MCM_C_Microgrid",
      isDemo: true,
      cache: { hitRate: 86, savedPct: 68, contextPct: 42, stages: [92, 88, 81, 0, 0] },
      tokens: { input: 24600, cached: 118400, output: 19800, stages: [24800, 56200, 81800, 0, 0] },
      stagesDone: ["U1", "U2"],
      stageDurations: { U1: 134, U2: 248, U3: 342, U4: 0, U5: 0 },
      logCursor: 0,
      stageLogs: {
        U1: [
          { ts: "14:41:08", text: "创建独立本地文件夹：D:\\MathModeling\\Outputs\\2026_MCM_C_Microgrid" },
          { ts: "14:41:45", text: "解析赛题 PDF 与 3 份 CSV/Excel 数据，修复 14 处短时缺失值" },
          { ts: "14:43:22", text: "完成问题一至问题三耦合拆解，输出 01_审题与数据核验报告.md" },
        ],
        U2: [
          { ts: "14:43:35", text: "构建两阶段鲁棒 MILP 数学模型与 SOC 动态约束" },
          { ts: "14:45:12", text: "通过 U2 数学推导与反例门禁校验（无约束冲突与量纲错误）" },
          { ts: "14:47:43", text: "输出 02_两阶段鲁棒模型推导报告.md" },
        ],
        U3: [
          { ts: "14:48:10", text: "加载 8,760 小时负荷与气象矩阵，构建 MILP 求解器实例" },
          { ts: "14:49:15", text: "台风 72h 断网场景收敛（间隙 0.04%），关键负荷保障率 99.2%" },
          { ts: "14:50:42", text: "执行 Γ = 0..12 全局灵敏度扫描，定位拐点 Γ = 8" },
          { ts: "14:52:03", text: "同步写入 03_数值求解与灵敏度分析报告.md 与结果表" },
        ],
        U4: [],
        U5: [],
      },
      stageDocs: {
        U1: {
          sourceFile: "01_审题与数据核验报告.md",
          title: "U1 审题定纲 · 问题拆解与数据核验",
          sections: [
            {
              id: "u1-1",
              heading: "1. 赛题核心目标与假设边界",
              body: "围绕极端天气下城市微电网的供电韧性，建立「风光出力不确定性预测—储能协同调度—切负荷最小化」三级分析框架。假设联络线容量上限为 12 MW，关键负荷（医院、应急基站）优先级权重为普通商业负荷的 5 倍。",
            },
            {
              id: "u1-2",
              heading: "2. 原始数据质量核验结果",
              body: "对 8,760 小时负荷与气象序列执行完整性检查：缺失时段共 14 处（均 ≤ 2 小时），采用三次样条插值修复；剔除光伏辐射传感器夜间漂移异常值 6 条。",
            },
          ],
        },
        U2: {
          sourceFile: "02_两阶段鲁棒模型推导报告.md",
          title: "U2 建模推导 · 两阶段鲁棒优化模型",
          sections: [
            {
              id: "u2-1",
              heading: "1. 目标函数设计",
              body: "综合最小化系统全周期运行成本与极端场景下的失负荷惩罚，平衡日常经济性与灾害韧性。",
            },
            {
              id: "u2-2",
              heading: "2. 储能荷电状态 (SOC) 动态约束",
              body: "考虑充放电效率 ηc = 0.94、ηd = 0.95，以及安全区间 [0.15, 0.90]，确保连续调度周期末状态可衔接。",
            },
          ],
        },
        U3: {
          sourceFile: "03_数值求解与灵敏度分析报告.md",
          title: "U3 求解验证 · 数值结果与灵敏度分析",
          sections: [
            {
              id: "u3-1",
              heading: "1. 基准场景与极端台风场景对比",
              body: "在 72 小时台风断网模拟中，引入移动储能车与分时需求响应后，关键负荷供电保障率由 78.4% 提升至 99.2%，总切负荷量下降 64.7%。",
            },
            {
              id: "u3-2",
              heading: "2. 参数灵敏度与压力测试",
              body: "当不确定性预算系数 Γ 从 0 增至 12 时，系统日均运行成本仅上升 6.8%，但极端断网下的最坏切负荷风险下降 41.3%，建议取 Γ = 8 作为性价比拐点。",
            },
          ],
        },
        U4: {
          sourceFile: "04_论文配图规划.md",
          title: "U4 论文绘图 · 图件规划（待执行）",
          sections: [
            {
              id: "u4-1",
              heading: "1. 拟生成图件清单",
              body: "进入阶段 4 后将自动生成总体技术路线图、72h 调度堆叠图、Γ 灵敏度曲线及帕累托前沿对比图。",
            },
          ],
        },
        U5: {
          sourceFile: "05_论文排版成稿.md",
          title: "U5 排版成稿 · 论文结构（待执行）",
          sections: [
            {
              id: "u5-1",
              heading: "1. 成稿与排版目标",
              body: "完成英文全文排版、Summary Sheet 撰写、附录代码整理与 PDF 编译检查。",
            },
          ],
        },
      },
      messages: [
        { type: "user", text: "已上传 2026 MCM C 题资料与 3 份数据表，请按美赛规范开始建模并重点关注极端断网韧性。" },
        {
          type: "steps",
          stage: "U1-U2",
          title: "已完成阶段 1（审题定纲）与阶段 2（建模推导）",
          open: false,
          live: false,
          logs: [
            { ts: "14:41:08", text: "创建独立本地文件夹：D:\\MathModeling\\Outputs\\2026_MCM_C_Microgrid" },
            { ts: "14:41:45", text: "解析赛题 PDF 与 3 份 CSV/Excel 数据，修复 14 处短时缺失值" },
            { ts: "14:45:12", text: "完成 Q1–Q3 耦合路线图与两阶段鲁棒 MILP 公式推导" },
          ],
        },
        {
          type: "steps",
          stage: "U3",
          title: "正在运行阶段 3（求解验证）",
          open: true,
          live: true,
          logs: [
            { ts: "14:48:10", text: "加载 8,760 小时负荷与气象矩阵，构建 MILP 求解器实例" },
            { ts: "14:49:15", text: "台风 72h 断网场景收敛（间隙 0.04%），关键负荷保障率 99.2%" },
            { ts: "14:50:42", text: "执行 Γ = 0..12 全局灵敏度扫描，定位拐点 Γ = 8" },
            { ts: "14:52:03", text: "同步更新右侧「阶段详情」与「文件产出」报告..." },
          ],
        },
        {
          type: "confirm",
          stage: "U3",
          remainingSec: 300,
          totalSec: 300,
          summary: "阶段 3 核心求解结果已就绪。确认无误后将进入「4 论文绘图」生成学术配图。",
        },
      ],
      figures: [
        { id: "fig1", file: "figures/fig1_roadmap_pipeline.svg", stage: "阶段 1", section: "第 1.2 节", format: "SVG / PDF · 300 DPI", size: "142 KB", title: "图 1：城市微电网三问耦合技术路线图", tplId: "roadmap-pipeline", palette: "blue", caption: "展示数据清洗、负荷预测与鲁棒调度的端到端传递关系。" },
        { id: "fig2", file: "figures/fig2_robust_architecture.svg", stage: "阶段 2", section: "第 2.1 节", format: "SVG / PDF · 300 DPI", size: "156 KB", title: "图 2：两阶段鲁棒优化输入-约束-目标架构", tplId: "optimization-model", palette: "blue", caption: "概括日前调度与实时切负荷的约束边界。" },
        { id: "fig3", file: "figures/fig3_gamma_sensitivity.svg", stage: "阶段 3", section: "第 3.3 节", format: "SVG / PDF · 300 DPI", size: "138 KB", title: "图 3：不确定性预算 Γ 全局灵敏度分析流程", tplId: "sensitivity-workflow", palette: "mist", caption: "定位成本与韧性之间的最佳平衡点 Γ = 8。" },
        { id: "fig4", file: "figures/fig4_monte_carlo_uq.svg", stage: "阶段 3", section: "第 3.4 节", format: "SVG / PDF · 300 DPI", size: "164 KB", title: "图 4：蒙特卡洛极端天气场景抽样与收敛检验", tplId: "monte-carlo-uq", palette: "ink", caption: "验证 100 组台风扰动下 95% 置信区间的收敛性。" },
        { id: "fig5", file: "figures/fig5_data_pipeline.svg", stage: "阶段 1", section: "第 1.3 节", format: "SVG / PDF · 300 DPI", size: "128 KB", title: "图 5：风光荷原始数据清洗与对齐管线", tplId: "data-preprocessing", palette: "blue", caption: "展示 3σ 异常剔除与三次样条缺失插补步骤。" },
      ],
      files: [
        { id: "f-u1", name: "01_审题与数据核验报告.md", kind: "报告", size: "18 KB", stage: "阶段 1", content: "# 01 审题与数据核验报告\n\n- 有效样本：8,760 小时连续负荷与气象序列\n- 缺失修复：14 处 ≤ 2 小时短时缺失采用三次样条插值\n- 异常剔除：6 条光伏夜间漂移噪声\n- 关键负荷权重：医院与应急通信基站设定为 5.0×" },
        { id: "f-u2", name: "02_两阶段鲁棒模型推导报告.md", kind: "报告", size: "24 KB", stage: "阶段 2", content: "# 02 两阶段鲁棒优化模型推导\n\n## 目标函数\nmin Σ(C_grid·P_buy + C_om·P_ess) + λ · max_u Σ w_i·L_shed\n\n## 核心约束\n1. 储能 SOC ∈ [0.15, 0.90]，ηc = 0.94，ηd = 0.95\n2. 联络线潮流上限 12 MW\n3. 不确定性预算约束 Σ|u_t| ≤ Γ" },
        { id: "f-u3", name: "03_数值求解与灵敏度分析报告.md", kind: "报告", size: "31 KB", stage: "阶段 3", content: "# 03 数值求解与灵敏度分析报告\n\n- 传统孤岛运行：日均成本 18.42 万元，关键负荷保障率 78.4%\n- 本方案协同调度 (Γ=8)：日均成本 19.15 万元，关键负荷保障率 99.2%，平均切负荷 3.12 MWh\n- 结论：Γ = 8 为成本与韧性性价比拐点。" },
        { id: "f-code", name: "code/solve_microgrid_robust.py", kind: "源码", size: "14 KB", stage: "阶段 3", content: "# Two-stage robust MILP solver for microgrid resilience\ndef solve_robust_dispatch(load_df, gamma=8):\n    # CCG master-subproblem decomposition\n    return {'cost': 19.15, 'critical_service_rate': 0.992, 'shed_mwh': 3.12}" },
        { id: "f-csv", name: "tables/scenario_comparison.csv", kind: "数据", size: "6 KB", stage: "阶段 3", content: "strategy,daily_cost_w,critical_rate,shed_mwh\nisland_baseline,18.42,78.4%,14.60\nfixed_robust_g8,19.67,96.8%,5.15\ncoordinated_robust,19.15,99.2%,3.12" },
      ],
      revisions: [
        {
          id: "rev-1",
          time: "14:50",
          stage: "U3",
          sectionId: "u3-1",
          sourceFile: "03_数值求解与灵敏度分析报告.md",
          summary: "在阶段 3「基准场景对比」补充了移动储能车与分时需求响应的切负荷降幅 64.7%",
          beforeBody: "在 72 小时台风断网模拟中，关键负荷供电保障率提升至 99.2%。",
          afterBody: "在 72 小时台风断网模拟中，引入移动储能车与分时需求响应后，关键负荷供电保障率由 78.4% 提升至 99.2%，总切负荷量下降 64.7%。",
          undone: false,
        },
      ],
    },
    {
      id: "work-cumcm-a",
      name: "2025 国赛 A 题 · 区域风光储协同优化",
      contestId: "cumcm",
      contestLabel: "CUMCM 国赛",
      status: "completed",
      currentStage: "U5",
      focusedStage: "U5",
      asideTab: "stage-detail",
      confirmMode: "auto",
      outputDir: "D:\\MathModeling\\Outputs\\2025_CUMCM_A_WindSolar",
      isDemo: true,
      cache: { hitRate: 91, savedPct: 74, contextPct: 58, stages: [95, 92, 90, 88, 89] },
      tokens: { input: 36200, cached: 248600, output: 41400, stages: [26400, 68200, 96500, 58100, 77000] },
      stagesDone: ["U1", "U2", "U3", "U4", "U5"],
      stageDurations: { U1: 118, U2: 265, U3: 412, U4: 196, U5: 289 },
      logCursor: 0,
      stageLogs: {
        U1: [{ ts: "20:56:12", text: "完成 6 地市逐小时气象序列清洗与互补度指标定义" }],
        U2: [{ ts: "21:00:35", text: "建立经济性与新能源消纳率双目标混合储能配置模型" }],
        U3: [{ ts: "21:07:20", text: "NSGA-II 收敛，确定最优电化学储能配比 14.5%" }],
        U4: [{ ts: "21:11:48", text: "批量渲染 6 张出版级学术配图" }],
        U5: [{ ts: "21:18:02", text: "中文国赛模板 PDF（24 页 + 附录 4 页）编译通过" }],
      },
      stageDocs: {
        U1: { title: "U1 审题定纲 · 区域风光资源特征分析", sections: [{ id: "c1", heading: "1. 题设背景与评价指标", body: "基于某省 6 个地市的逐小时风速与太阳辐照度实测数据，建立风光互补度指标与弃风弃光率计算模型。" }] },
        U2: { title: "U2 建模推导 · 多目标容量配置模型", sections: [{ id: "c2", heading: "1. 经济性与消纳率双目标", body: "以年化投资运维总成本最低、新能源就地消纳率最高为目标，引入抽水蓄能与电化学储能混合调节。" }] },
        U3: { title: "U3 求解验证 · 帕累托最优配置", sections: [{ id: "c3", heading: "1. 最优容量配比", body: "当电化学储能配比为装机容量的 14.5% 时，弃风弃光率由 16.2% 降至 2.8%。" }] },
        U4: { title: "U4 论文绘图 · 6 张出版级配图已完成", sections: [{ id: "c4", heading: "1. 图件清单", body: "已完成技术路线图、NSGA-II 帕累托前沿图、四季典型日出力平衡图及敏感性龙卷风图。" }] },
        U5: {
          title: "U5 排版成稿 · 完整国赛论文已交付",
          sections: [
            { id: "c5-1", heading: "摘要", body: "针对高比例新能源并网带来的时空波动与弃电问题，构建「风光出力概率建模—混合储能协同调度—多目标容量规划」综合体系，将区域新能源消纳率提升至 97.2%。" },
            { id: "c5-2", heading: "结论与政策建议", body: "建议在北部风电基地优先配置 4 小时磷酸铁锂储能并建立跨市电力互济机制，预计年均减煤 38.6 万吨。" },
          ],
        },
      },
      messages: [
        { type: "user", text: "全自动模式运行 2025 国赛 A 题，生成完整中文论文与 PDF。" },
        {
          type: "steps",
          stage: "U1-U5",
          title: "全部 5 个阶段已自动完成并交付",
          open: true,
          live: false,
          logs: [
            { ts: "20:56:12", text: "完成 6 地市气象序列清洗与多目标建模推导" },
            { ts: "21:08:40", text: "NSGA-II 求解收敛，批量渲染 6 张高清学术配图" },
            { ts: "21:18:02", text: "中文国赛模板 PDF（24 页 + 附录 4 页）编译通过" },
          ],
        },
      ],
      figures: [
        { id: "cf1", file: "figures/fig1_nsga2_flow.svg", stage: "阶段 4", section: "第 3.2 节", format: "SVG / PDF · 300 DPI", size: "148 KB", title: "图 1：多目标 NSGA-II 求解流程", tplId: "nsga2-flow", palette: "blue", caption: "非支配排序与精英保留策略示意图。" },
        { id: "cf2", file: "figures/fig2_decision_matrix.svg", stage: "阶段 4", section: "第 5.1 节", format: "SVG / PDF · 300 DPI", size: "136 KB", title: "图 2：决策建议实施矩阵", tplId: "decision-framework", palette: "mist", caption: "短中长期储能配置与调度建议。" },
      ],
      files: [
        { id: "cf-pdf", name: "paper_cumcm_final.pdf", kind: "论文", size: "3.2 MB", stage: "阶段 5", content: "# 2025 国赛 A 题最终论文预览\n\n标题：高比例新能源并网下的区域风光储多目标协同优化\n页数：正文 24 页 + 附录 4 页\n编译状态：无缺字、无表格溢出、公式编号连续。" },
        { id: "cf-tex", name: "paper_cumcm_final.tex", kind: "源码", size: "68 KB", stage: "阶段 5", content: "\\documentclass{cumcmthesis}\n\\title{区域风光储多目标协同优化研究}\n\\begin{document}\n\\maketitle\n..." },
        { id: "cf-py", name: "code/nsga2_capacity.py", kind: "源码", size: "19 KB", stage: "阶段 3", content: "# NSGA-II capacity optimization\nPOP_SIZE = 120\nMAX_GEN = 300" },
      ],
      revisions: [],
    },
    {
      id: "work-apmcm",
      name: "2026 亚太赛 · 冷链物流多温区路径规划",
      contestId: "apmcm",
      contestLabel: "APMCM 亚太赛",
      status: "paused",
      currentStage: "U2",
      focusedStage: "U2",
      asideTab: "stage-detail",
      confirmMode: "manual",
      outputDir: "D:\\MathModeling\\Outputs\\2026_APMCM_ColdChain",
      isDemo: true,
      cache: { hitRate: 79, savedPct: 61, contextPct: 28, stages: [84, 75, 0, 0, 0] },
      tokens: { input: 16800, cached: 54200, output: 11400, stages: [27600, 54800, 0, 0, 0] },
      stagesDone: ["U1"],
      stageDurations: { U1: 152, U2: 194, U3: 0, U4: 0, U5: 0 },
      logCursor: 0,
      stageLogs: {
        U1: [{ ts: "15:01:12", text: "解析 42 个配送节点坐标、需求量与软硬时间窗" }],
        U2: [{ ts: "15:04:40", text: "完成三温区热传导货损与碳排耦合方程推导，等待确认" }],
        U3: [],
        U4: [],
        U5: [],
      },
      stageDocs: {
        U1: { title: "U1 审题定纲 · 多温区生鲜配送约束梳理", sections: [{ id: "a1", heading: "1. 配送网络与货损函数", body: "考虑冷冻 (-18℃)、冷藏 (4℃) 与常温三温区隔板车厢，货损随开门次数与在途时间呈指数增长。" }] },
        U2: { title: "U2 建模推导 · 带时间窗多温区 VRP 模型", sections: [{ id: "a2", heading: "1. 路径与制冷能耗耦合", body: "构建车厢热负荷与开关门热交换微分方程，将货损惩罚与碳排成本纳入统一目标。" }] },
        U3: { title: "U3 求解验证（待执行）", sections: [{ id: "a3", heading: "等待阶段 2 确认", body: "确认模型后启动混合启发式求解。" }] },
        U4: { title: "U4 论文绘图（待执行）", sections: [{ id: "a4", heading: "等待阶段 3 完成", body: "将生成冷链网络路径图与货损曲线。" }] },
        U5: { title: "U5 排版成稿（待执行）", sections: [{ id: "a5", heading: "等待阶段 4 完成", body: "按亚太赛英文模板成稿。" }] },
      },
      messages: [
        { type: "user", text: "分析冷链多温区车辆路径与碳排放权衡，先完成建模推导。" },
        {
          type: "steps",
          stage: "U2",
          title: "已完成阶段 1，阶段 2 建模推导待确认",
          open: true,
          live: false,
          logs: [
            { ts: "15:01:12", text: "解析 42 个配送节点坐标、需求量与软硬时间窗" },
            { ts: "15:04:40", text: "完成三温区热传导货损与碳排耦合方程推导" },
          ],
        },
        {
          type: "confirm",
          stage: "U2",
          remainingSec: 300,
          totalSec: 300,
          summary: "阶段 2 建模推导已完成，确认后将进入阶段 3 代码求解。",
        },
      ],
      figures: [
        { id: "af1", file: "figures/fig1_coldchain_vrp.svg", stage: "阶段 2", section: "第 2.1 节", format: "SVG / PDF · 300 DPI", size: "152 KB", title: "图 1：冷链网络拓扑与路径调度架构", tplId: "graph-network-flow", palette: "blue", caption: "多温区车辆配送与时间窗约束框架。" },
        { id: "af2", file: "figures/fig2_thermal_ode.svg", stage: "阶段 2", section: "第 2.3 节", format: "SVG / PDF · 300 DPI", size: "144 KB", title: "图 2：车厢热交换动力学模型框图", tplId: "ode-compartment", palette: "mist", caption: "刻画三温区开关门热交换状态转移。" },
      ],
      files: [
        { id: "af-u1", name: "01_审题与路网数据报告.md", kind: "报告", size: "15 KB", stage: "阶段 1", content: "# 01 冷链路网数据报告\n\n- 客户节点：42 个\n- 温区分类：冷冻 / 冷藏 / 常温" },
        { id: "af-u2", name: "02_多温区VRP模型推导.md", kind: "报告", size: "21 KB", stage: "阶段 2", content: "# 02 多温区 VRP 模型推导\n\n综合最小化路径成本、制冷能耗与开关门货损惩罚。" },
      ],
      revisions: [],
    },
  ];
}
