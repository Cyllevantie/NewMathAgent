# U2 建模设计、符号推导账本与快速探针

本单元完成分问数学建模、全量显式公式推导验真与小规模机理探针，为求解与写作提供可照抄的单一公式真源。

> 聚焦覆盖声明：注入 `FOCUS_PATCH_SCOPE` 时，只修改白名单路径并仅执行对应子集检查。
> 严禁修改白名单外的锁定问题模型或上游契约，否则会触发字节守卫还原。
> 局部重建模仅重推受影响 `eq_id` 并保持其余公式编号稳定。

## 阶段边界

- 负责范围：假设体系、共享符号表、分问模型建立、显式公式推导与符号验真、5 分钟内机理探针。
- 禁止越界：不运行长程全量数值求解、不冻结最终数据、不生成正式论文 `.tex`。
- 审阅协同：出口接受独立只读 AI 裁判（证明反例、题意机理、跨问符号口径三路并发）与软审阅干预。

## 输入与产出

- 输入：`work/reports/TASK_CONTRACT.json`、`work/reports/U1_DIGEST.json`、`work/reports/DATA_PROFILE.json`、`.workspace/decisions.json`。
- 产出：
  - `work/reports/models/shared_symbols.md` 与 `work/reports/models/shared_assumptions.md`
  - `work/reports/models/q{k}.md` 与 `work/reports/MODEL_DESIGN.md`
  - `work/reports/DERIVATION_LEDGER.md` 与 `work/reports/DERIVATION_INDEX.json`
  - `work/reports/MODEL_PROBES.json`（量纲、边界退化与快速探针结论）
  - `work/reports/U2_DIGEST.json`（完整保留方法、约束、风险、决策和否决理由，不按篇幅删减）

## 工作流程

1. 先核对 `.workspace/decisions.json` 中的 `accepted[]` 与 `rejected[]`，严禁复用已被否决的模型路线。
2. 调用 `mcp_search_knowledge` 读取对应题型、方法防错与数值避坑卡片。
3. 建立全题统一的 `shared_symbols.md`，确保跨问同一符号只表达唯一物理量与量纲，否则会触发跨问符号冲突。
4. 逐问构建主模型、约束、边界条件与对比基线，把完整推导步骤与所有核心公式写入 `DERIVATION_LEDGER.md`，每条分配唯一编号 `eq:<scope>:<name>`。
5. 对每条核心公式调用 `mcp_verify_derivation`、`mcp_check_dimensions` 与 `mcp_check_property`（500 点数值反例采样），由工具自动登记核验结果。先写好各编号对应的推导块，再核验。修改推导后重新调用工具，禁止手填核验章。
6. 对复杂优化或微分模型，经 `mcp_start_bg_task` / `mcp_wait_task` 在 `.workspace/_tmp/probes/` 运行小规模松弛与退化探针，写入 `MODEL_PROBES.json`。

## 判据与自检

- `md_formula_wrap` 无裸露未包裹公式，`modeling_probes` 无跨问符号撞名与未处理退化解。
- `derivation_ledger_schema` 通过：每条核心公式均含合法 `eq_id` 与核验章。
- 所有推导结论均经反例采样或显式数学证明支撑，无跳过推导步骤的跳跃断言。

## 交回与失败处理

- 交回前将每问最终采用的模型、关键假设和已否决的备选方案与 U2_DIGEST.json 逐一对齐。有差异时先改对应段落并保存，再检查受影响的公式和探针。
- 续跑遇到返修单时，从第一条阻断问题的文件和位置开始。先写入修订再核验，未改变的公式沿用有效核验记录。若证据不足，说明缺口，禁止凭猜测改写。
- 产物齐备、当前问题已核验后结束回合。编排器会运行机械检查并发起三路独立评审，无需自行反复运行门禁、查阅校验器源码或重新通读全套文档。
- 若 `mcp_check_property` 返回反例点或 AI 裁判检出前提漏洞，立即在当前暖会话修订对应 `eq_id` 与假设边界并重验。
- 若发现赛题契约本身歧义，暂停并标记上游契约问题，严禁私自篡改 `TASK_CONTRACT.json`。

## 参考

- 公共纪律：`skills/_references/stage_discipline.md`
- 写作规范：`skills/_references/writing_craft.md`
- 知识库方法与避坑卡片：`knowledge/methods/`、`knowledge/pitfalls/`
