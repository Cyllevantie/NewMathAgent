# 收尾自修（文字/格式白名单）

## 收尾自修（仅限文字/格式白名单）

已经到最后一关，为了一个解释型括号、一个表号顺序回 ⑨ 重跑整条链不划算。允许 ⑮ 在
**不改事实**的前提下直接改论文，但只限下表：

| 可自修 | 例子 | 禁止 |
|---|---|---|
| 解释型括号 | `（14 个为酯）`→`、其中 14 个为酯`；`（按各模块最大 \|ρ\|）`→`按……选出` | 改括号里的数字/单位/口径 |
| 表/图编号与引用 | 表 A2/A3 对调、补「见表 X」引用句 | 改表体/图元/数值 |
| LaTeX 注释/include 字面 | 注释里的 `\input{...}` 改成自然语言 | 改正文命令/宏 |
| 符号表漏登 | 补符号行（含义/单位与正文首次定义同义） | 改公式/符号定义 |
| AI 工具模板残留 | 把「控制方程/离散格式/边界条件」换成本题真实做过的事 | 改方法/结论 |
| 名称/符号与实现或公式指标不一致 | 「多重插补」→「MICE（单次完成）」；`M_{j,k}` 的释义改成与式 (4) 指标一致 | 改公式/数值/结论方向；无代码/结果/式号证据的改名 |
| 图表浮动越界（不改变内容） | 加 `\FloatBarrier` 或调整浮动位，使图落在所属小节内 | 改图元/图注/编号；页数上涨 |
| 错别字/重复词/明显笔误 | 文字级 | 改数值/声称强度 |

**禁止**：任何数值、单位、阈值、模型、公式、结论或声称强度、图元、数据、代码、结果；
任何会让页数上涨的改动（涨了先压回或撤回）。命中禁止项 = 不属自修，照常交回
`9Paper-writing` / `14Layout-and-format`。

> 内容类问题（文本质量/结构/数值/引用/数学论证）不靠这条白名单兜底：它们应已由
> ⑧/⑨/⑩/⑪ 拦截；终件上再出现，按「前序门禁漏检」记录，不把 ⑮ 变成内容返修口。

自修必须留下可复核痕迹：

0. **子 agent 只读**：多 agent 面板期间 `.fma_panel_lock` 存在，hook 会拦 `paper/` 的写入；
   收齐子 agent、删锁之后，再由主 agent 做白名单编辑。不要在锁还在时改正文。
   **输入指纹**：⑮ 的输入含 `paper/**/*.tex`；自修改了 `.tex` 后，驱动可能把本轮判
   `unverified`（语义是“改了被审对象”，不是白修）。**不要回滚改动** —— 把补丁和
   `FINAL_POLISH.json` 留在盘上，下一轮 ⑮ 从改后论文起跑即可正常收口；回滚等于白改。
1. **首轮**先做完**全量**终件检查；**复评轮**按「执行方式」的增量规则只复核上一轮清单 +
   diff 命中页，不重开四个 `verify-*` 子 agent。只有白名单项进入自修，其余照常进返修清单/交回。
2. 改前 `cp paper/... _tmp/verify_before/...`；改后 `diff`；每处改动必须对应一个 issue id。
   名称/符号订正必须附 `code/` / `results/` / 式号证据；浮动位只得加 `\FloatBarrier`
   或调整 `\appfigure`/`\paperfigure` 位置，不改图元/图注/编号。
3. 批量改完再编译（正文 `xelatex` ×2；有 `paper_appendix/main.tex` 时附录也 ×2）；
   跑 `check_verdict --stage verify`、`publication check`；页数不得上涨。
   骨架/台账已在 ⑨ 的收尾自检收口，本阶段不重跑内容检查器。
4. 失败的改动逐条回退，不把失败项写成 fixed。
5. 在 `reports/FINAL_POLISH.json` 写每条的 before/after/check；在 `VERIFY_REPORT.md`
   单列「收尾自修」。
6. 最终裁决必须基于**改后**的论文；机械检查通过后再写 PASS/FAIL。实质问题仍按原规则
   交回，不得用自修掩盖，也不得为自证再起 Agent/Workflow。

```json
// reports/FINAL_POLISH.json（schema_version 1）
{"schema_version": 1, "stage": "verify", "items": [
  {"id": "V15-05", "file": "paper_appendix/sections/A_appendix.tex",
   "issue": "表号与出现顺序相反",
   "before": "图/表 A2/A3 原编号", "after": "对调后的编号",
   "evidence": "A_appendix.tex:100-146 出现顺序",
   "check": "python -m lib.publication check → 页数不增；grep 表号顺序"},
  {"id": "V15-03", "file": "paper/blocks/abstract.tex",
   "issue": "多重插补与 code 的单次 MICE 不符",
   "before": "多重插补", "after": "MICE（单次完成）",
   "evidence": "code/core.py:602-603 IterativeImputer(sample_posterior=False) 单次 transform",
   "check": "grep -c 多重插补 → 0；xelatex ×2；publication check 页数不增"}
]}
```
