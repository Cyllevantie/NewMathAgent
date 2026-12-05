# 通用问题契约：坐标、事件、交付、claim、物理约束与图语义

`reports/PROBLEM_CONTRACT.json` 是**每道题一份的数据文件**，由 ④ 从
`reports/ANALYSIS_MODELING_REPORT.md` 提取；`lib/problem_contract/` 是**跨题复用的检查器**。
两者分开，换题只换契约，不改检查器。

## 为什么要有它

同一类错误会在不同题里反复出现：

- 表头写“距离”，列里其实是材料坐标；
- 论文写“60 s 粗网格、1 s 细化”，结果表只有 60 s；
- 表只交 3 h，模型却声称覆盖全过程；
- 把“四位小数”当精度，没有误差带/GCI；
- 可加量画成百分比，空间剖面横轴不是空间坐标；
- 湿球/守恒/非负这类物理约束没有机械核对。

这些都不是某道题的专有知识，而是**模型声明与产物之间的一致性**。契约把声明写成数据，
检查器只负责对照，因此下一道题不需要改代码。

## 契约结构

```json
{
  "schema_version": 2,
  "problem_id": "稳定标识",
  "model_anchor": {"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "原文片段"},
  "registry": "results/registry.json",
  "figure_map": "reports/figure_map.json",
  "paper": "paper/sections",
  "coordinate_fields": ["r_cm", "xi", "t_s"],
  "material_fields": ["xi"],
  "parameters": [
    {"id": "R0", "value": 2.0, "unit": "cm",
     "used_by": ["Q1", "Q3", "Q4"], "source": "题面", "shared": true}
  ],
  "coordinates": [],
  "events": [],
  "delivery": [],
  "claims": [],
  "physical": [],
  "figures": [],
  "benchmarks": [],
  "red_team": []
}
```

- `model_anchor.quote` 必须逐字出现在建模报告里；契约不是另一份“随手写的说明”。
- 八个家族**不适用的就写 `[]`**，不能整份缺省；总数至少一条。
- 每个条目都有稳定 `id`；家族之间也不能重名。
- 所有 `artifact` 都是工作区相对路径；表格式支持 `.xlsx` / `.csv` / `.json`。

### 版本与迁移

- 新契约使用 `schema_version: 2`。版本 1 继续按原范围检查；不因升级检查器而自动启用严格网格、逐时刻空白、可执行变换或实体覆盖。
- 版本 2 仅检查明确声明的扩展。未声明项在覆盖报告中列为 `NOT_APPLICABLE`，不能把基础检查通过说成这些语义已验证；声明缺参数则报告问题。
- 未知、缺失或类型错误的版本标为 `UNVERIFIED`，停止语义推断，不按版本 1 猜测。版本 1 残留扩展字段也会报告，不能靠删除版本号降级检查。
- `lib.problem_contract.migrate_v2(contract)` 返回独立副本，只将版本 1 升为 2，不增加扩展、不自动开启 `strict`。含扩展字段的版本 1 输入须先人工核对，不能直接迁移认证。
- 旧图条目只有 `x_kind`/`x_field` 时仍执行基础检查。图条目出现 `unit`、`xlabel_equals` 或 `transform` 才声明新的轴语义检查；这些字段不能隐藏在版本 1 中。

### 可执行坐标变换

在 `coordinates` 或 `figures` 条目中声明 `transform`：

```json
{
  "expression": "u * length",
  "inputs": {
    "u": {"artifact": "results/coordinates.json", "pointer": "/u", "broadcast": "columns"},
    "length": {"artifact": "results/coordinates.json", "pointer": "/length", "broadcast": "rows"}
  },
  "output": {"artifact": "results/coordinates.json", "pointer": "/physical"},
  "unit": "cm",
  "tolerance": 1e-8
}
```

对应结果可存成带独立单位的记录：

```json
{
  "u": {"value": [0, 0.5, 1], "unit": "1"},
  "length": {"value": [2, 1], "unit": "cm"},
  "physical": {"value": [[0, 1, 2], [0, 0.5, 1]], "unit": "cm"}
}
```

- 引用支持 JSON `artifact/pointer`、NPZ `artifact/field`，以及已有图数据 `bundle/field`。JSON 可按 `field`/`column` 提取行值，保留缺值位置；CSV/XLSX 列引用使用 `artifact/column`。
- 输出必须有独立来源单位；图数据从 `DATA_MANIFEST` 取单位，JSON 从结果记录 `{value,unit}` 取单位。只在引用里自报 `unit` 不构成认证；输入引用给 `unit` 时须与独立来源相符。
- 表达式使用现有安全表达式白名单，按输出各点求标量值；标量可广播，同形数组直接对应，一维到二维须显式写 `rows` 或 `columns`。不接受隐式 reshape、丢弃缺值或长度凑齐。
- `tolerance` 是非负绝对数值容差，单位同输出；本检查不实现通用量纲代数或自动单位换算。
- `coordinates.transform` 还要与实际 `coordinate_values` 或 `coordinate_columns` 的数值表头逐点比较；条目 `unit` 必须等于输出单位，不能只验证一个未用于交付的旁路数组。
- 图的轴语义同时要求 `x_kind`、`x_field`、`unit`、`xlabel_equals`。检查器核对真实 `field_map.x`、bundle 字段单位和实际轴标题，声明变换时再核对输出与真实绑定的值、形状和单位。
- 原生 physical 坐标和直接 material 坐标都可以直接绘图。已列入 `material_fields` 的字段若声明为 physical，则必须有可执行变换；文字 `mapping` 不能替代计算。轴标题与元数据的一致性按 `xlabel_equals` 明确检查，不猜中文标签的物理含义。

### parameters（可选的跨问共享参数）

```json
[
  {"id": "R0", "value": 2.0, "unit": "cm",
   "used_by": ["Q1", "Q3", "Q4"], "source": "题面", "shared": true}
]
```

- `id` 唯一；`value` 是有限数值；`unit` 非空；`used_by` 写它用于哪些问/模块。
- `shared=true` 时 `used_by` 至少两项。这是**声明**，不是跨问数值一致的证明；
  一致性仍由 ⑤/⑮ 对照结果与参数表检查。
- 证据矩阵会把这张参数表列在 `reports/EVIDENCE_MATRIX.md` 的“共享参数”一节。

### coordinates

```json
{
  "id": "q4-material-table",
  "artifact": "results/result4.xlsx",
  "system": "material",
  "symbol": "r0",
  "mapping": "r(t) = r0 * R(t) / R0",
  "axis_column": 1,
  "header_row": 1,
  "data_start_row": 2,
  "coordinate_columns": {"start": 2, "end": 21},
  "domain": {"min": 0, "max": 1.9, "unit": "cm"},
  "blank": {"ratio": 0.3278, "tolerance": 0.005},
  "surface_header": "药材表面",
  "header_ambiguous": true,
  "header_contains": ["时间", "药材"],
  "paper_caption_contains": ["材料坐标", "R(t)"],
  "paper_caption_contains_en": ["material coordinate", "R(t)"]
}
```

- `system`：`physical` / `material` / `index` / `normalized` / `other`。
- `material`、`normalized`、`other` 必须写 `mapping`。
- 数值列表头用 `coordinate_columns` 圈定，`domain` 检查上下界；`surface_header` 单独认末列。
- `blank` 只统计 `coordinate_columns` 圈定的二维表数据区：`"none"` 要求无空白；
  `"allow"` 不查；`{"ratio": 0.3278, "tolerance": 0.005}` 要求空白比例落在给定值附近；
  `{"min": 0.30, "max": 0.35}` 给允许区间。题面说“超出 R(t) 留空”时，必须写这条，
  版本 1 的比例只核对总量，不核对空白所在位置；版本 2 用 `domain_by_time` 核对域内/域外位置。
- 长表（坐标在数据行里）用 `coordinate_values`：`{"artifact", "pointer", "field"|"column"}`
  指向坐标值数组，再由 `domain` 检查上下界。
- `header_ambiguous=true` 时，`paper_caption_contains` 是必填：论文表注必须解释列义，
  不能只让结果文件“自己知道”。
- 英文模板用对应的 `_en` 字段：`paper_caption_contains_en`、`paper_tokens_en`、
  `paper_required_tokens_en`、`paper_forbidden_patterns_en`。有 `_en` 时英文稿只查它；
  没有时只保留数字/单位/符号等语言中立锚点，不把中文词硬套到英文稿上。中文稿仍只用
  无后缀字段。

版本 2 的逐时刻定义域放在同一条目：

```json
{
  "domain_by_time": {
    "time": {"artifact": "results/domain.json", "pointer": "/time"},
    "bounds": {
      "min": 0,
      "max": {"artifact": "results/domain.json", "pointer": "/radius"}
    },
    "inside": "required",
    "outside": "blank",
    "tolerance": 1e-8
  }
}
```

- `time` 必须与表中 `axis_column` 的真实行时间逐点对齐，且非空、有限、严格递增无重复。不能丢弃坏时间后检查。
- `bounds.min/max` 是有限标量或逐时刻数组；上、下界必须对应每一行，长度不足不能补齐。边界按含端点处理，`tolerance` 为同坐标单位的绝对边界容差。
- 坐标默认来自 `coordinate_columns` 的数值表头。若每行坐标也变化，用可选 `domain_by_time.coordinates` 引用完整二维坐标，或给一维列坐标显式按列对应。
- `inside=required` 要求域内格有有限数值；`outside=blank` 要求域外格为空字符串或空值。NaN/inf 不作空白，行尾缺格按空白检查；表面列必须单独放在 `coordinate_columns` 外。

### events

```json
{
  "id": "q3-dry-time",
  "record": {"artifact": "results/q3.json", "pointer": "/t_dry_s"},
  "bracket": {"artifact": "results/q3.json", "lo": "/bracket_s/lo",
              "hi": "/bracket_s/hi", "value_lo": "/bracket_s/maxC_lo",
              "value_hi": "/bracket_s/maxC_hi"},
  "relation": "first_below",
  "threshold": 0.15,
  "refine_step": 1,
  "output_step": {"artifact": "results/q3.json", "pointer": "/dt_s"},
  "table_step": {"artifact": "results/result3.xlsx", "sheet": "Sheet1", "axis_column": 1},
  "paper_tokens": ["60 s", "1 s"]
}
```

- `relation`：`first_below` / `first_above`；bracket 两端必须跨过 `threshold`。
- `refine_step` 检查 bracket 宽度没有超过声明的细化步长。
- `output_step` 与 `table_step` 的实际时间步长对账；论文 `paper_tokens` 必须出现。

### delivery

```json
{
  "id": "q2-window",
  "artifact": "results/result2.xlsx",
  "axis_column": 1,
  "window": {"start": 1, "end": 10800, "unit": "s"},
  "expected_rows": 10800,
  "model_scope": {"artifact": "results/q3.json", "pointer": "/t_dry_s", "required_min": 172800},
  "series": {"artifact": "results/result3.xlsx", "axis_column": 1},
  "full_series": false,
  "paper_tokens": ["3 h", "整个烘干过程"]
}
```

- `window`/`expected_rows` 检查交付表本身。
- 必须逐实体交付长表时，版本 2 声明 `"entity_coverage": {"column": 2, "ids": ["unit-a", "unit-b"]}`。
  `column` 是实际对象 ID 的列号（1-based），`ids` 从题面或已审设计取得。实际数据行的 ID 去两端空白后必须覆盖并仅包含这些实体，缺值报错。同一实体可有多行。省略该扩展保持原检查范围。
  这项只核实体集合。逐实体时间网格、数据有效性和图件形态仍按单独的交付条件验收。
- `model_scope` 检查“模型真的覆盖了声称的全过程”，而不是只看表的大小；
  它不能指向窗口表自身（除非 `full_series=true`），否则就是自证。
- `series` + `full_series` 区分“窗口交付”和“全程文件”。
- `paper_tokens` 只列**正向描述**；论文不要写“不在交付范围/不需要/超出范围”
  这类范围解释，直接写交付了什么。

版本 2 在交付条目中显式声明时间网格：

```json
{
  "time_grid": {
    "axis_kind": "output",
    "kind": "uniform",
    "strict": true,
    "step": 60,
    "tolerance": 1e-9
  }
}
```

- `axis_kind=output|integration` 分别表示交付时间和求解器内部时间；`kind=uniform|explicit|adaptive` 分别表示等步、明确点列和自适应点列。用途和网格类型分开声明。
- `strict` 默认 `false`，只核对声明结构，不认证严格网格；覆盖报告标 `NOT_APPLICABLE(strict_disabled)`。旧契约迁移不自动把它改为 true。
- uniform 必须给正的 `step`（有限数值或 JSON `artifact/pointer` 引用）；严格检查将实际时间逐点对照 `window.start + n*step`，窗口闭区间末点必须落在网格上。容差必须小于半步长。
- explicit 必须给非空严格递增的 `values`（列表或 JSON `artifact/pointer` 引用）；严格检查实际时间与之逐点一致。
- adaptive 严格检查非空、有限、严格递增无重复，不强制等步；内部自适应网格不会被当成交付 uniform 网格。
- 严格检查保留真实行序和缺值，拒绝重复、倒序、坏时间、缺行和错位；不使用正差中位数证明整个网格正确。
- 容差为同时间单位的非负绝对值；不自动进行秒/小时换算。声明的步长、点列、窗口和实际轴须先统一单位。

### claims

```json
{
  "id": "q3-t-dry",
  "metric": "q3_t_dry",
  "unit": "h",
  "absolute": true,
  "precision": 4,
  "error_basis": "GCI",
  "bound": {"kind": "feasible",
            "evidence": {"artifact": "results/q3_bracket.json", "pointer": "/feasible"}},
  "claim_ids": ["Q3.1"],
  "verification": ["q3-water-balance"],
  "paper_required_tokens": ["GCI"],
  "paper_forbidden_patterns": ["四位小数[^。；]{0,12}(精度|精确|稳定)"]
}
```

- `metric` 必须存在于 `results/registry.json`；单位与位数不能超过登记值。
- `paper_required_tokens` / `paper_forbidden_patterns` 是论文措辞契约。
- `bound.kind`：`mathematical`（数学界）、`feasible`（可行界）、`numerical`（数值带）、
  `empirical`（经验界）。`mathematical`/`feasible` 必须给 `evidence.artifact`；
  `mathematical` 的证据不能标 `verified=false`。非 `mathematical` 的 claim 若论文出现
  “数学上界/数学下界/严格上界/严格下界”，检查器给软提示——单点解只能叫可行界或数值带。
- `claim_ids` 指向 `reports/CLAIMS.json` 的 claim；`verification` 指向
  `results/validation.json` 的 check id。两者都是可选的，但证据矩阵靠它们把
  “指标—主张—图—核验”连起来。运行
  `python -m lib.problem_contract.matrix --root .` 生成
  `reports/EVIDENCE_MATRIX.md`（`--csv` 另出表，`--strict` 有缺链接时返回非零）。
- 检查器另有一条**软提示**：同句出现“四位小数/四位”与“精度/精确/稳定”又没有
  “显示/写盘/格式”限定词时，提醒这是显示精度，不是数值精度。

### benchmarks（可选的外部参考值）

```json
{
  "id": "reference-t-dry",
  "metric": "q3_t_dry",
  "reference_value": 57.4,
  "mode": "relative",
  "tolerance": 0.01,
  "source": {"url": "https://example.org/reference", "quote": "该文给出 t_dry=57.4 h"},
  "paper_tokens": ["57.4"]
}
```

- `metric` 必须是 `results/registry.json` 的指标 id；检查器读 `value` 与参考值比较。
- `mode=absolute` 用绝对差，`mode=relative` 用相对差；`tolerance` 是非负数。
- `source` 必须有 `file(+quote)` 或 `http(s)` URL；本地文件要逐字核对 quote。
- 没有外部参考值就写 `[]`；不要为了凑 P2 编参考值。

### red_team（可选的证伪覆盖）

```json
{
  "id": "q3-grid-attack",
  "claim_id": "q3-t-dry",
  "attack": "换网格 N=80→320",
  "evidence": "results/sensitivity.json grid_N80_vs_N320_pct",
  "verdict": "survived",
  "residual_risk": "low",
  "paper_tokens": ["网格"]
}
```

- `claim_id` 必须是 `claims` 家族的 id；只要 `red_team` 非空，每条 claim 至少一次攻击。
- `verdict=survived` 通过；`refuted` 是 hard（回 `target`，默认 code）；`open` 是 soft，要求写 `residual_risk`。
- 检查器只保证**覆盖与留痕**，不判断攻击本身的质量；攻击设计仍由 ⑤/⑪ 负责。

### physical

```json
{
  "id": "q1-surface-above-wetbulb",
  "expr": "T_surface >= wetbulb",
  "inputs": {
    "T_surface": {"artifact": "results/q1.json", "pointer": "/T_1800_detail/T_surface"},
    "wetbulb": {"artifact": "results/sensitivity.json", "pointer": "/q1_latent/wetbulb_window_C"}
  },
  "severity": "hard"
}
```

- `expr` 只允许算术、比较、布尔、下标和白名单函数
  `min/max/abs/all/any/len/sum/round/isfinite/sqrt/exp/log`；不允许属性访问或任意调用。
- 输入可以是标量、数组，或用 `column`/`field` 从二维数组/字典行里取一列。
- `severity=soft` 只给提示，不挡门禁；`hard` 才失败。
- 约束表达式、阈值、单位全部在契约里，检查器不知道“湿球”是什么。

### figures

```json
{
  "id": "q4-shrinkage-field",
  "figure_id": "fig_q4_shrinkage",
  "panel_id": "c",
  "x_field": "xi",
  "y_field": "t_h",
  "z_field": "C_field",
  "x_kind": "physical",
  "mapping": "r = xi * R(t)",
  "xlabel_contains": ["物理半径", "cm"],
  "colorbar_contains": ["C", "kg/kg"],
  "role": "field_mapped",
  "additive": true,
  "forbid_percent": true
}
```

- 检查 `figure_map.json` 的 `field_map` 绑定与轴标题/色标文字。
- `role=spatial_profile` 时，x 字段必须在 `coordinate_fields` 里（空间剖面横轴不能是时间/类别）。
- `additive=true` 时，轴/色标不能出现 `%`，也不能绑定 `pct/percent` 字段。
- `x_kind=physical` 但 x 字段属于 `material_fields` 时，必须有 `mapping`。
- 可选 `paper_tokens`：`write`/`verify` 阶段要求图注里出现这些词。

## 运行

```bash
python -m lib.problem_contract --root . --stage code|audit|robustness|drawio|figreview|write|format|cross|verify|all
```

- `code` / `audit` / `robustness`：坐标、事件、交付、claim 登记、物理约束。
- `drawio` / `figreview`：图语义（⑦ 出图后、⑧ 门禁各跑一次）。
- `write` / `format` / `cross` / `verify`：以上全部 + 论文表注/措辞。
- 门禁只拦 `severity=hard`；`soft` 留在 CLI 输出里，供 ⑤/⑨ 判断。
- 返回码：有 hard 问题为 1，否则 0。

启用开关是 `config/problem_contract.json`（存在即启用）。缺契约时，`code` 及之后阶段
直接回 ④；删除开关即回到旧行为。

## 解耦验收

`regression/test_problem_contract.py` 用两道题证明同一套代码：

1. **合成 2D 平板题**：笛卡尔坐标、K、`first_above` 事件、7200 s 窗口、25 行表；
   同一检查器逐项通过。
2. **2026A 示例**：`reports/PROBLEM_CONTRACT.json` 是真实题的契约数据，
   `docs/examples/PROBLEM_CONTRACT_2026A.json` 是可提交示例（不参与测试/运行）；
   同一检查器在 `audit` 阶段通过。

测试还做**变异检查**（改坐标上界、事件步长、阈值穿越、物理表达式、图百分比/字段绑定），
每条都必须失败；另有 `test_shared_code_has_no_problem_literals` 扫描
`lib/problem_contract/*.py`，禁止出现题号、题面实体、阈值等字面量。

新增一道题时：

1. ④ 按本题建模报告写 `reports/PROBLEM_CONTRACT.json`；
2. 不适用的家族写 `[]`，不要删键；
3. 跑 `--stage code` 和 `--stage audit`，有 hard 问题先修数据/契约；
4. 不需要改 `lib/problem_contract/`；如果非要改，说明抽象漏了，先把新字段做成通用数据。

## 边界

- 机械检查只能证明“声明与产物一致”，不能证明声明本身忠于题意；题意仍由 ②/③/⑤ 审。
- `paper_tokens` 是关键词存在性检查，不判断论证质量；⑨/⑪/⑮ 仍要读上下文。
- `physical.expr` 只做数值求值，不推导方程；表达式由 ②/④ 对建模报告负责。
