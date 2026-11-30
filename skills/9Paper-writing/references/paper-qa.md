# 成稿只读 QA（英文文字审稿 + 文献核验）

本文件是 ⑨ 收尾的只读 QA 清单。QA 只产出报告；采纳后的文字/文献修正仍由 ⑨ 执行。

## A. 英文文字审稿

对象：`paper/sections/*.tex`、`paper/blocks/summary.tex`。跳过 references、表格单元、代码 listing、作者/致谢。

逐条输出：

```text
文件:行 | 原句 | 类型 | 建议 | 是否改 claim/数值
```

检查维度：

1. clutter：冗余短语、空开头、重复修饰；
2. voice：被动语态、名词化、动词 vitality；
3. sentence/paragraph architecture：长句拆分、主线是否清楚；
4. terminology/acronym consistency：同一概念同一写法，缩写首次定义；
5. numbers/citations consistency：只报告数字/引用是否与正文、结果表、图注一致。

硬边界：

- 不改科学主张强弱：`associated with` 不改成 `causes`，`may` 不改成 `does`；
- 不改数值、公式、`\cite`、`\ref`、`\label`、宏；
- 不发明结果或引用；
- 发现数字不一致时标为 `numbers`，交 ⑩/⑫ 判，QA 不改数。

## B. 文献核验（项目内脚本）

对象：`paper/references.tex` 与项目内 `.bib`。

运行项目内检查器（只读，不联网时自动记 `UNVERIFIED`）：

```powershell
python skills/9Paper-writing/scripts/check_citations.py --root . --out reports/CITATION_CHECK.md
```

脚本按 `\bibitem` 原文逐条核验：有 DOI 的直接查 Crossref，无 DOI 的用
`query.bibliographic` 检索；专利/网址/标准/软件条目没有 DOI 时标记为待人工打开链接核验。
报告字段与状态：

```text
bibitem key | 状态 | DOI | 证据
```

状态：

- `VERIFIED`：Crossref 存在，标题、第一作者、年份与 `\bibitem` 原文匹配；
- `MISMATCH`：存在但任一字段不一致；
- `NOT_FOUND`：查不到；
- `RETRACTED`：撤稿/关注声明；
- `UNVERIFIED`：外部源失败或条目无 DOI/网址，保留但标未核验。

处理：

- `MISMATCH`/`NOT_FOUND`/`RETRACTED` → ⑨ 修正或删除；
- `UNVERIFIED` → 保留但标未核验，不得写成已核验；专利/网址/标准/软件条目逐条打开链接核验，
  有作者/年份/编号即可，不因无 DOI 判错；
- 不用模型记忆补 DOI、卷页或作者。

## C. 引用支持性抽查（只读）

对每条 `\cite` 取正文上下文 1–2 句，与所引论文的题名/摘要对照，标：

- `SUPPORTED`：摘要/题名直接支持该句；
- `UNSUPPORTED`：主题相关但结论方向或范围不支持；
- `UNVERIFIED`：拿不到摘要或语义不清。

`UNSUPPORTED` 只写进 `reports/PAPER_QA_REVIEW.md`，由 ⑨ 决定改写、换引或降级；不改 claim/数值，
也不把“找不到摘要”当成不支持。无摘要时以题名、期刊和上下文判断，拿不准就标 `UNVERIFIED`。

## 验收

- `reports/PAPER_QA_REVIEW.md` 的每条英文文字审稿 finding 带文件与行；
- `reports/CITATION_CHECK.md` 或等价表覆盖全部 `\bibitem`，每条有状态；
- 没有任何“模型补全”的 DOI、页码或作者；
- claim/数值问题只标记并交 ⑩/⑫，不在 QA 里改。
