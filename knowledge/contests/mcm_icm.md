# MCM/ICM 美国大学生数学建模竞赛评分偏好与写作规范

总结 MCM/ICM 评阅视角、Summary Sheet、英文论证与 O 奖实证写作要点。

## 核心原则：直接英文写作
- 论文正文、摘要、图表、标题、表头、附录代码注释必须直接以英文写作；禁止先写中文再翻译/让模型翻译成英文。内部报告可用中文记录事实与数字，但英文成稿须围绕方程、冻结数值与证据重新组织。
- 全篇英文（`lang="en"`、`code_comment_lang="en"`），严禁中文字符、占位符、模板示例句；禁止抄历年 O 论文句子。

## Summary Sheet（第 1 页，独立成篇）
- 真 O 摘要中位约 431–461 词（2026 约 394 词，更短更密）；写满约一页，不要按过时的 200–300 词砍掉结果句；Keywords 3–6 个。
- 信息顺序：开篇用具体问题矛盾 + 总体框架（不用 With the rapid development / This paper will solve）；每个顶层任务一段：模型/方法 → 选择理由 → 1–2 个带单位、口径与基线对比的量化结果 → 验证/灵敏度发现与判断；结尾写稳健性、可信边界与现实价值，不写展望。
- 方法先于数字（真 O 96.9%）；摘要含小数结果 O 71.2% vs M 50.0%、提机理 62.0% vs 44.7%、说明方法选择 66.3% vs 55.3%、条件限定 19.0% vs 5.3%。
- 用 we/our 写建模选择，用模型/结果作主语写发现；首句尽量不用 we，禁用 I。无公式、图表、文献、交叉引用；每段加粗 ≤3 处（模型名/关键数字/结论词），不整句加粗。可用模型分块、任务编号、序列词、内嵌小标题或命名框架，前后一致。

## 章节结构与论证闭环
- 官方十条是内容清单不是固定章名：Summary、Contents、问题重述、变量/假设、假设辩护、模型动机、模型设计/检验、结果与结论、References/Appendix、Memo/Letter。标题层级 2–3 级即可。
- 推荐骨架：Summary → Contents（第 2 页）→ Introduction（Background / Restatement / Our Work + 路线图）→ Assumptions & Justifications → Notations（三线表）→ 按任务分节的模型章节 → Sensitivity/Error → Evaluation（Strengths / Limitations / Further Discussion）→ Memo/Letter → References → Appendix（计入 25 页且须正文引用）→ Report on Use of AI（25 页后不计页）。
- 每个顶层任务闭环：问题分解 → 数据/参数来源 → 模型选择理由 → 公式与直觉 → 求解、规模、收敛/最优间隙与残差核验 → 结果（数值+单位+基线）→ 本任务结论。递进模型写改进主线，并列模型要比较，不罗列。
- 假设 4–7 条：每条同句/下句给出理由（数据依据/机理/量级）、适用范围及正文使用处，正文引用“Assumption N”；不写“数据准确”空假设（假设后紧跟理由 O 60.0% vs M 23.7%）。
- 公式从 `DERIVATION_LEDGER.md` 照抄；引出句以冒号结束、公式末无标点、紧跟“where …”定义新符号；不用符号开头句子；feasible ≠ best found ≠ proven optimal。改编文献模型四交代：为何选、改了什么、增量价值、符号统一。

## O 与 M 的实证差距（同句/邻句关系）
- 假设→理由 60.0% vs 23.7%；摘要含小数 71.2% vs 50.0%；摘要提机理 62.0% vs 44.7%；图引用→读图变化 57.6% vs 47.4%；灵敏度扰动→输出影响、局限→后果、建议→理由、方法选择→理由、数据操作→处理说明、符号→含义同理。仅出现“sensitivity/limitation/strength”不区分 O/M，证据必须紧贴主张。
- 图表：每图/表正文按编号引用并紧跟读图句（趋势/数值+单位→解释/机理→含义），不能只写 Figure X shows the result；图注短名词短语；轴/单位/误差带/样本范围齐全；附录内容正文引用。
- 灵敏度四步：参数与现实扰动范围及理由 → 输出/决策的量化变化 → 机理/阈值/非单调性 → 决策后果与适用边界；区分误差分析与参数/结构灵敏度。
- 评价：优点 3–5 条挂指标、残差、基线增益或可复现性，条数多于缺点即可；缺点写“机理→后果/影响→失效范围→缓解/扩展”，禁 unfortunately / due to time constraints。
- Memo/Letter（题面要求）：TO / FROM Team #… / DATE / SUBJECT，4–6 段、零公式、面向决策者：动作、负责人、触发阈值、时间线、收益/成本、失效边界与 KPI；数字与摘要一致，落款 Sincerely, Team #…。

## 语言与反谣言
- 直接英文、非翻译腔：避免 based on this basis、can be able to、more better、partial people、reflects the rationality of our model、did sensitivity analysis、are =；用 conduct a sensitivity analysis、compare with a baseline；动词强度按 may/suggest < indicate < show < prove 校准；区分 percent 与 percentage points、estimated 与 observed。
- 不用词汇黑名单：Firstly、only/limited/robust 在真 O 中常见；被动语态 GAIMME 明确可接受；we 可用，禁 I；Figure 可作主语但须紧跟趋势/数字；删无数字空评价（good accuracy / very robust / obviously）与套话。
- 时态：模型/方程/图表规律现在时，实验与具体文献工作过去时，预测将来时；单句一个意思，段末给结论；不用工作簿/台账/流水线/门禁等过程词。

## 规则与合规
- 2026/2027 规则：25 页上限覆盖整个提交（Summary Sheet、Contents、正文、References、Appendices、Code）；目录必加并计入；页码从 Summary 起连续且不在目录后重置；正文 ≥12pt；AI 使用报告附在 25 页后不计页。使用任何 AI（含润色/翻译/代码/绘图）须正文引用 + References 条目 + 报告三处如实披露，不得把 NumPy/Pandas/SciPy/MATLAB 列为 AI 工具或选择性披露；完全未用可填 No。
- 匿名：正文、图表、致谢、Memo 落款、PDF 属性均不得出现姓名、学校、导师、邮箱、Logo，只用 Team #；引用须与已验证台账闭环且格式统一。
