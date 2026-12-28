# APMCM 亚太地区大学生数学建模竞赛评分偏好与写作要点

总结 APMCM 英文论文结构、摘要、图表版心与英文写作规范。

## 核心原则：直接英文写作
- 全英文（`lang="en"`、`code_comment_lang="en"`），正文、摘要、图表、表头、图注、附录代码注释不得出现中文；必须直接以英文写作，禁止中文草稿再翻译成英文。内部中文报告只作证据来源，英文句子围绕方程、冻结数值与结构化证据重写。
- 严格匿名：摘要页与正文只出现队号，不出现姓名、学校、导师、邮箱、Logo；不得抄历年获奖论文句子（查重/抄袭风险）。

## 页数与版式
- 第 1 页为 Summary Sheet（不超过 1 页），第 2 页为目录页（Contents，必需），正文（Body 与 References）不超过 25 页，附录与支撑材料页数不限；页码连续编号，不在目录后重置。
- 版心宽度 `146.3 mm`（左右 31.8 mm）；图与示意图按 140–146 mm 反算字号，保证印刷字号 ≥8pt（官方模板正文可用 11pt/12pt，按模板排版）；图表英文清晰、单位完整。
- AI 使用说明：`standalone_pdf` 模式按需输出到 `产物/AI使用说明/`；若使用任何生成式 AI（含润色/翻译/代码/绘图代码），正文引用 + References 条目 + 说明文件一致披露；不得把 NumPy/Pandas/SciPy/MATLAB 当作 AI 工具，不得选择性披露。

## Summary Sheet（第 1 页）
- 目标约 380–480 词写满一页；开篇直接进入具体决策问题与总体框架（禁 With the rapid development / This paper will solve）；每顶层任务一段：方法/模型 → 选择理由 → 1–2 个带单位、口径、基线对比的量化结果 → 验证/灵敏度发现与判断；结尾写稳健性、可信边界（含不可识别项）与现实价值，不写展望。
- 方法先于数字；优先给出小数/百分比等带口径结果，区分 percent 与 percentage points；用 we/our 写建模选择，用模型/结果作主语写发现，避免首句用 we 与第一人称 I。
- 无公式、图表、文献、交叉引用；每段加粗 ≤3 处（模型名/关键数字/结论词），不整句加粗；Keywords 3–6 个并与正文模型命名一致。

## 结构与论证
- 第 1 页 Summary → 第 2 页 Contents（两级即可）→ Introduction（Background / Restatement / Our Work + 路线图）→ Assumptions & Justifications → Notations（Symbol/Description/Unit 三线表）→ 按顶层任务分节的模型与求解 → Sensitivity/Error Analysis → Model Evaluation（Strengths / Limitations / Further Discussion）→ Memo/Letter（题面要求时）→ References → Appendix（A.1 demo、A.2 补充图、A.3 补充表、A.4 软件说明、A.5 代码清单，正文需引用）。
- 每个任务闭环：问题分解 → 数据/参数来源（来源、时间窗、样本量、预处理、单位、率定）→ 模型选择理由 → 公式与物理/经济直觉 → 求解（算法、规模、收敛/最优间隙、约束/残差核验）→ 结果（数值+单位+基线）→ 本任务判断。写清递进模型的改进主线，并列模型要横向比较。
- 假设 4–7 条：每条必须在同句/下一句给出理由（数据依据、机理或量级）、适用范围及正文使用位置，正文引用“Assumption N”；避免“数据真实可靠”类空假设。
- 公式：从 `DERIVATION_LEDGER.md` 照抄；引出句以冒号结束、公式末无标点、紧跟“where …”段落定义新符号；用编号引用公式；不夸大证明/最优性（feasible ≠ best found ≠ proven optimal）。
- 改编文献模型说明四件事：为何选、改了什么项/假设、增量价值、符号体系统一。
- 灵敏度四步：扰动范围及现实理由 → 输出/决策的量化变化 → 机理/阈值/非单调性 → 决策后果与适用边界；独立报告数值/估计误差分析；至少一张有效图。
- 图表：每图/表正文按编号引用并紧跟读图句（观察/趋势+数值/单位 → 解释/机理 → 含义），不能只写指针句；图注短名词短语，图题在下、表题在上，轴/图例/单位/误差带/样本范围齐全；附录图表必须正文引用。
- 评价：优点 3–5 条挂钩指标、残差、基线增益、闭式性质或可复现性，且条数多于缺点；缺点写“忽略机理→量化/定性后果→失效范围→缓解/扩展”，禁 unfortunately / due to time constraints；Further Discussion 写具体扩展所需数据或数学修改。
- Memo/Letter（若要求）：TO/FROM Team #…/DATE/SUBJECT，4–6 段、零公式、面向决策者含动作/负责人/触发阈值/时间线/成本/收益/失效边界/KPI，数字与摘要正文一致，匿名落款。

## 语言与图表风格
- 直接英文、非翻译腔：避免 based on this basis、can be able to、more better、partial people、reflects the rationality of our model、did sensitivity analysis、are =；用 conduct a sensitivity analysis、compare with a baseline；动词强度按 may/suggest < indicate < show < prove 校准；删无数字空评价（good accuracy / very robust / obviously）与防御性道歉。
- 不搞词汇黑名单：Firstly、only/limited/robust 可用，被动语态可接受，we 可用但禁 I，Figure 可作主语但须紧跟具体趋势/数字；不堆砌对比句式；段末给结论，句子与段落避免超长文字墙。
- 图表颜色与线型/标记双编码，灰度可读；按 146.3 mm 最终落版反算字体，示例：源图 180mm 缩至 146.3mm 约 0.813 倍，10pt 文字落到纸面约 8.1pt；两图并排每幅约 70mm 时需先减刻度/图例再导出。
- 区分 percent 与 percentage points、estimated 与 observed、样本内拟合与样本外验证、相关系数与因果；预测类先定训练/验证/测试时间划分并防前视泄漏，主张跨区域迁移时留出整组地区检验。
