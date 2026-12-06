# 建模报告模板骨架与收尾自检清单

推荐结构：

```markdown
# 建模报告
## 1. 总体建模框架
## 2. 数据处理方案
## 3. 符号说明
## 4. 问题一模型
## 5. 问题二模型
## 6. 问题三模型
    .... 
## 7. 灵敏度分析与检验方案
## 8. 代码实现任务清单
```

如果子问题数量不是 3 个，按实际题面调整章节，不要硬凑。

### Step 5: 给代码阶段的接口

在 `ANALYSIS_MODELING_REPORT.md` 末尾写一个“代码实现任务清单”，格式如下：

```markdown
## 代码实现任务清单

| 任务 | 输入 | 输出 | 方法 | 校验 |
| --- | --- | --- | --- | --- |
| 问题一 | ... | ... | ... | ... |
| 问题二 | ... | ... | ... | ... |
```

- 代码任务清单里把“验证任务”单列：解析/制造解、网格/时间、事件根、守恒残差、降维配对各由谁跑、输出什么、失败怎么判。不要只写“跑出结果”。


## 收尾自检（交出去之前自己跑一遍）

本阶段产出的多个文件互相关联却按必然矛盾的顺序写出来，所以收尾前必须自己跑一遍对账，
别留给下游门禁 —— agent 的上下文到那时早没了，人也被拦在几十分钟之后。

### ① 题意契约锚点

```bash
python lib/web/check_contract.py      # 契约里每条 quote 还逐字指得到报告原文吗（与门禁同一函数）
```

不过就当场修（把 quote 换成新报告里的原文，或改引一个确实存在的段落）。

### ② 创新台账

```bash
python lib/web/check_innovation.py --stage design
```

不过就当场修：补基线/失败模式/test/kill_if；`kind=innovation` 再补主答案护栏，
`kind=contribution` 补 `contribution / baseline_is_naive / contribution_evidence`；
测不了的项写 rejected + 理由。尤其检查 innovation 的主答案护栏：如果创新会让主答案
大幅偏离基线又拿不出独立证据，先按模型没闭合处理，不要写成“创新点”。

### ③ 方法事实清单

```bash
python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage analysis
```

不过就当场修 `reports/METHODS.json`：漏了对象/关系/公式、method_id 重复、或把
`draw/skip/figure_id` 等图决策写进事实层，都会被打回。

### ④ 返修台账（被门禁退回过的轮次必做）

```bash
python lib/web/check_receipts.py
```

典型失效：返修记录里写「已改为 X」，这句话本身就是 X 的一次出现；拿全文检索当自检等于自证。
探针必须落在版本/修订/返修/变更这类记录节之外；细则与四条硬规则见
`../_references/stage_discipline.md` 六·6.3。

**交 `reports/RECEIPT_LEDGER.json`**：回执里每一条都要交代，且 `applied` 的必须给
probes（一串「改完之后才会出现在正文里」的检索串）：

```json
{
  "schema_version": 1,
  "receipt": "runtime/quality/feedback/<run_id>/<hex>/gate_decision.json",
  "report": "reports/ANALYSIS_MODELING_REPORT.md",
  "items": [
    {"id": "MA-1", "disposition": "applied",
     "probes": ["χ_i = ρ_d(C_i) + C_i·ρ_d'(C_i)", "2|Ṙ|/R 均值/峰值 3.6×10⁻⁵–7.1×10⁻⁵ s⁻¹",
                "min_t[C_s − C_air] > 0", "必修披露清单（6 项）"]},
    {"id": "MA-2", "disposition": "partial",
     "probes": ["≤0.98%"], "remaining": "§9.9 T4 的量级 O(10%) 未写"},
    {"id": "MA-3", "disposition": "not_applied", "reason": "登记表待重排"}
  ]
}
```

登记规则与四条硬规则见 `../_references/stage_discipline.md` 六·6.3；本阶段只要求回执逐条交代：
`applied` 给 probes，`partial` 给 remaining，`not_applied` 给 reason。

判据与本检查共用一份代码（`lib/web/receipt_ledger.py`），门禁侧读的是同一份台账，不另写一套。
