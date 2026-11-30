# 内部泄漏词表（12Rubric-final 扫成稿 pdf / 13 改稿后复扫用）

`12Rubric-final` 把 ⑭ 之前的成稿 `paper/main.pdf` `pdftotext` 成纯文本，扫下方
【内部词 deny】；13 按判词改稿后，只对 diff 命中的新文本/重编译 PDF 复扫一遍。
命中先当疑点，按 allow/上下文判定；确认泄漏才判硬错误，去对应页改写。
本表是工作流自维护词表，遇到新的内部代号先加进来。对照【题内合法词 allow】避免误伤
题目/模型自带的编号。若 tex 干净而 pdf 有残留，说明 pdf 是旧构建，先重编译再判。

## 内部词（deny：出现即疑点，逐一判定；命中多数判硬错误）

> 本表是下限，不是全集：凡“项目/流程/交付/披露/题面给了什么/数据覆盖到哪”的语义，
> 都按 `9Paper-writing` 的正文边界判；表里没有的新说法不能放行。

- 阶段/流程代号：`9Paper-writing 6Robustness 5Result-credibility-audit 15Verification 5coding 7Route-diagram 10Math-proof-gate 10cross 3analysis 3Modeling-review-gate 2literature 12Rubric-final 13Repair-by-rubric-verdict`、
  门禁 token `REVISE APPROVED NEEDS_FIX REVISE_HARD REVISE_SOFT`、内部文件名 `RESULT_AUDIT_REPORT REVIEW_REPORT MODELING_REVIEW_REPORT VERIFY_REPORT RUBRIC_REVIEW FIX_REPORT`、
  流水线词 `harness 门禁 回执 关卡 降级放行 披露项 审计 复核记录 脚本分工 格式位 有效位 未舍入 SUBMIT`（对照 9Paper-writing 词表，凡软件工程/harness 语义均禁）、
  项目交付/追溯词 `交付 交付窗口 交付范围 交付件 提交清单 验收 披露 披露性 结果文件 随附程序 结果追溯 逐项复核 接受并披露 豁免`、
  范围/覆盖元话语 `超出范围 未要求 不属于本题 不需要 无需 不必 数据覆盖区间 覆盖区间 只覆盖 仅覆盖 题面提供 题面给出 题面只给 题面没有给出 附件提供 附件给出 由问题承载`、
  建模阶段判据话术 `软判据 硬判据 预注册 预先声明 判据 门槛 同源 主口径`（`软阈值/硬阈值` 是方法术语，**不**在此列；
  题目本身的实体门槛/数学“收敛判据”改写成“收敛条件”后保留）、
  附件/文件清单话术 `附件 空白模板 已填写 标准化评分表 主表 阈值表 数据说明 描述符表 校准参考表`（附件是给定的，正文只写建模输入与影响）。
- 内部用例/校验标签（字母+数字 内部 QA 代号）：`C16 A5/H7 C4/C5 N3` 及同类（新增时续）。
- 内部版本/口径串：`v1.1.1 M-2 口径 R2-2 C-2 口径 v1.0 主口径`（口径仅在"统计口径"学术语境可留）。
- 内部路径/文件名残留：`code/outputs …/result_*.json RESULTS §x`（正文不得出现内部路径）。
- 字面 LaTeX 泄漏（与 12Rubric-final「成稿硬错误扫描」第 1 节同源）：`arraybackslash \hline 裸 &`。

## 题内合法词（allow：题目/模型自带编号，不算泄漏，复扫时跳过）

- 无人机：`FY1…FY5`；导弹：`M1 M2 M3`；题目：`Q1…Q5 问题一…五`；官方结果表：`result1 result2 result3`。
- 模型量/判据：`C_cyl F4 OD rim 闭段 严格中间 D_m f5` 及 `D_M1…D_M3`（逐导弹遮蔽时长，合法）。
- 通用英文：`RESULTS` 若属正常英文句义（"results are in §5"）需人看上下文，不加词表误伤。
- `A1_materials` 支撑材料清单表与 `ai_statement` 里的提交件文件名/表名（`附件*.xlsx`、`result*.xlsx`、`口径表`）是提交件元数据，不按正文禁词判；正文（一～七）仍禁。
- 若某题模型自带其它 字母+数字 量名（如算例编号 Case 1…、组件 H7 是题目实体），写该题时先把它们移入本 allow 区，再跑复扫。
