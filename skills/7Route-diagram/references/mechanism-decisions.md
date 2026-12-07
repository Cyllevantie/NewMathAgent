# 方法事实与机理图决策

机理图只有一个决策点：**⑦ 读 ②/④ 的事实，自己决定画不画、并进哪张图**。
②/④ 不写 `draw/skip/integrate/merge`，也不写 `figure_id/target/necessity`、
`why_diagram`、`visual_kind`、`panel/atlas/layout` 等图决策字段；它们只提供事实。

> 下面 JSON 的方法名、图 id、claim、section 只作字段示意；换题时按本题的
> `METHODS.json` / `FIGURE_PLAN.md` 替换，不要照抄示例名。

## 1. ②：`reports/METHODS.json`

只列需要图/机理判断的模型对象、变换、边界、中心数值方案、事件判据、数据处理链或算法回路
（通常 3–8 条；不是把所有参数都登记）。

```json
{
  "schema_version": 1,
  "methods": [
    {
      "method_id": "M-NUM-EXAMPLE",
      "name": "example numerical method",
      "kind": "numerical",
      "problem": "Q1",
      "statement": "State the method and the relation that a diagram would explain.",
      "equations": ["eq-1", "eq-2"],
      "objects": ["domain", "control volume", "boundary"],
      "relations": ["balance relation", "boundary relation"],
      "where_used": ["Section X"]
    }
  ]
}
```

- `method_id`：字母开头，2–64 位字母/数字/`._-`，全文件唯一。
- `kind`：自由文本，建议 `model|mechanism|transformation|numerical|algorithm|event|data|assumption`。
- `equations/objects/relations` 至少一项非空；`where_used` 必填。
- 没有方法级对象时写 `"methods": []` + `no_methods_reason`。
- 收尾：`python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage analysis`。

## 2. ④：`reports/IMPLEMENTATION_NOTES.json`

逐 `METHODS.json` 的 `method_id` 说明“模型说 X、代码实际 Y”，不重复模型报告原句。

```json
{
  "schema_version": 1,
  "notes": [
    {
      "method_id": "M-NUM-EXAMPLE",
      "status": "implemented",
      "implemented_as": "the code's equivalent implementation",
      "where": "code/example.py:solve",
      "note": "Only note a deviation or a non-obvious implementation choice."
    }
  ]
}
```

- `status`：`implemented` / `equivalent` / `deviates` / `not_implemented` / `added_in_code`。
- 前三种及 `added_in_code` 必须给 `implemented_as` 与 `where`；`not_implemented` 在 `note` 写原因。
- 若 ④ 在求解实现中**新引入了 ② `METHODS.json` 未登记的算法/变换/几何耦合/数值策略**，必须在 `IMPLEMENTATION_NOTES.json` 顶层写 `added_methods`（字段同 `METHODS.json` 的条目，只写事实，不写 `draw/skip/figure_id` 等决策键），并附 `implemented_as` + `where`（或配一条 `status: "added_in_code"` 的 `notes` 条目）。⑦ 会自动将其并入 `METHOD_INVENTORY.json` 并按理解摩擦触发器主动决定是否出机理示意图。
- 有 `METHODS.json` 时必须逐条覆盖；没有时写空 `notes` + `no_methods_reason`（仅有 `added_methods` 时可不写 `no_methods_reason`）。
- 收尾：`python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage code`。

## 3. ⑦：`reports/METHOD_INVENTORY.json`

⑦ 合并 ②/④，仍只写事实，不写决策。每条保留方法字段，并加 `source` 与 `implementation`：

```json
{
  "schema_version": 1,
  "source_status": {"methods": "ok", "implementation_notes": "ok"},
  "methods": [
    {
      "method_id": "M-NUM-EXAMPLE",
      "name": "example numerical method",
      "kind": "numerical",
      "problem": "Q1",
      "statement": "State the method and the relation that a diagram would explain.",
      "equations": ["eq-1", "eq-2"],
      "objects": ["domain", "control volume", "boundary"],
      "relations": ["balance relation", "boundary relation"],
      "where_used": ["Section X"],
      "source": ["reports/METHODS.json", "reports/IMPLEMENTATION_NOTES.json"],
      "implementation": {
        "status": "implemented",
        "implemented_as": "the code's equivalent implementation",
        "where": "code/example.py:solve",
        "note": ""
      }
    }
  ]
}
```

- 有 `METHODS.json` 时，inventory 必须先覆盖它的全部 id；默认 id 集合与它一致。
  已有图的方法 ② 漏了时，可按下一条补一项并标 `supplemented`，不能静默多出无来源方法。
- 已经画出的几何/机理图必须在 inventory 里有对应方法，并在 decisions 里写 `draw`；
  ② 清单漏了它时，⑦ 可补一条 inventory（`source_status.methods="supplemented"` +
  `fallback_reason`，该条 `source` 含 `reports/DRAWIO_REPORT.md`），不能留无主图。
- 没有 `METHODS.json` 时，可以写 `source_status.methods="fallback_extracted"` +
  `fallback_reason`，并从建模报告补提；这是 legacy 兜底，不是默认路径。
- 没有方法时写 `"methods": []` + `no_methods_reason`。

## 4. ⑦：`reports/MECHANISM_DECISIONS.json`

### 主动触发机理/几何示意图的 5 类理解摩擦触发器

不依赖题面硬编码模板；只要 `ANALYSIS_MODELING_REPORT.md`、`RESULTS_REPORT.md`、`METHODS.json` 或 `IMPLEMENTATION_NOTES.json`（含 `added_methods`）出现下列任一结构性理解摩擦，⑦ 就应主动给出 `draw` 或 `integrate` 决策：

1. **空间几何 / 边界条件不直观**：存在多区域/移动边界/局部控制体/截面或接触角（`spatial` / `geometry` / `boundary`）；
2. **非平凡离散化或坐标映射**：如 `xi = r/R(t)`、半控制体积分、贴体网格或自适应步长加密；
3. **多变量耦合 / 反馈回路**：双场或多物理量相互驱动、状态切换或闭环约束；
4. **代码阶段新引入的复杂/迭代/分支算法**：④ 在 `added_methods` 或 `RESULTS_REPORT.md` 引入的多阶段求解、混合启发式、采样/重加权或迭代收敛机制；
5. **多层嵌套模型架构**：如双层规划、主从博弈、多代理协同或分层指标耦合。

**问题无关的三类示意图渲染路线**：
- **二维几何/局部离散/坐标映射**：优先 `custom:scene`（场景 JSON）或干净的 2D 矢量图（克制低饱和填充 + 清晰尺寸标注 + 仅突出关键边界）；
- **真实三维物理对象/剖切**：`solid3d`/`style3d`（采用克制学术低饱和色阶，标签不压实体，按 `physical-3d.md` 执行）；
- **新算法/多层耦合/迭代架构**：`draw.io` 或极简矢量框图（节点 ≤ 8、层级 ≤ 3、明确输入/判断分支/反馈回路）。

在 Step 0a 可先跑方法事实自动扫描，直接把 `METHODS.json` + `IMPLEMENTATION_NOTES.json`（含 `added_methods`）映射到 `D82–D145`、`custom:scene` 或 `drawio` 建议：

```powershell
python skills/research-figures/director/mechanism_select.py --root . --markdown
```

若走 `custom:scene`（写入 `figure_map.json` 面板或 `figures/scenes/<id>.json`），可从下列最小骨架改写，并用 `check_scene.py` 校验：

```json
{
  "design": {"axes": false, "legend": true, "legend_explicit": true},
  "objects": [
    {"id": "A", "type": "circle", "center": [0, 0], "r": 2.0, "role": "base", "legend_label": "区域 A"},
    {"id": "B", "type": "circle", "center": [1.5, 0], "r": 2.0, "role": "secondary", "legend_label": "区域 B"},
    {"id": "AB", "type": "intersection", "of": ["A", "B"], "role": "result", "legend_label": "可行交集"},
    {"id": "P", "type": "point", "at": [0.75, 0], "label": "P"},
    {"id": "d1", "type": "dim", "p0": [0, 0], "p1": [1.5, 0], "text": "d", "offset": -0.35}
  ]
}
```

```powershell
python skills/research-figures/director/check_scene.py --scene figures/scenes/foo.json --width-mm 80
```

每个 inventory 方法恰好一条决策。`draw` / `integrate:<figure_id>` / `merge:<figure_id>` / `skip:<reason>` 四选一；无配额，0 张合法。

```json
{
  "schema_version": 1,
  "decisions": [
    {
      "method_id": "M-NUM-EXAMPLE",
      "decision": "merge:fig_geometry_part",
      "target": "fig_geometry_part",
      "view": "overall + local section",
      "question": "Where does the boundary relation apply?",
      "answers": "The boundary condition sits on the outer surface.",
      "complements": "the overview figure",
      "loss_if_skipped": "Readers cannot map the equation to the boundary.",
      "claim": "Q1",
      "necessity": "high",
      "why_diagram": "The diagram shows the object and boundary that the equation alone does not locate.",
      "visual_kind": "physical3d",
      "dedupe_key": "example-geometry"
    },
    {
      "method_id": "M-EVENT-EXAMPLE",
      "decision": "skip:the event is already shown by the main result curve in fig_result",
      "necessity": "low",
      "why_diagram": "A separate event schematic would repeat the main result curve.",
      "loss_if_skipped": "No new loss; the main result curve already labels the event."
    }
  ]
}
```

第二个方法 `M-EVENT-EXAMPLE` 的 inventory 行与上面同构，示例从略；实际每条都要写全。

### 决策落地

- `draw`：写 `figure_id`、`view/question/answers/complements/loss_if_skipped/claim/necessity/
  why_diagram/visual_kind`。图必须进 `reports/FIGURE_PLAN.md` 与 `figures/manifest.json`，
  人读的 `DRAWIO_REPORT.md` 几何/机理表或「非数据图示清单」至少一处要有记录。
  多视图同一图写 `chain`。
- `integrate`：写 `target` + `where_in_figure`。目标必须是正文数据图，且在
  `reports/figure_map.json` / `figures/spec/*.json` 里真有 `role=mechanism` /
  `role=inset` / `atlas=custom:scene` / `mechanism_inset` 面板；只写 JSON 不算并进图。
- `merge`：写 `target`。目标必须在 `FIGURE_PLAN.md`、`figures/manifest.json` 且为正文；
  并入后仍要能回答该方法的问题。
- `draw` / `integrate` / `merge` 的目标都不能是被别的图 `absorbed_by` 吸收的 spec，
  也不能是 `figures/manifest.json` 里 `included=false` 的图：它们没有独立成品，
  不能算真实落地。
- `skip`：写清不画的代价（≥8 字）。`necessity=low` 只能 skip。
- 同一 `question` 只允许一条 materialised 决策；重复就是堆图，改 merge/skip 或删一个。
- `MECHANISM_DECISIONS.json` 是机读权威；`DRAWIO_REPORT.md` 的表是同一轮的人读视图，
  draw 记录必须与 JSON 对齐。

## 5. 门禁

```powershell
python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage drawio
```

`check_figure_plan.py` 已包含这条检查；⑧ 的机械地板也会跑。
门禁只查 ⑦ 的决策，不要求 ②/④ 做图决策；②/④ 的事实清单里出现决策字段会被判
`decision_leaked_into_facts`。
