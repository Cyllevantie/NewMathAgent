# 数据图交付协议（与 ⑦ 解耦：bundle/manifest/lock）

## 数据图交付协议（与 ⑦ 解耦）

数据图先读 `../research-figures/data-figures/README.md`；二维场/时空过程题读
`references/evidence-derivation.md`：按数据**结构**（grid / series / sweep / models /
groups）把视图一次交齐。本阶段只交**事实与结构**，不交视觉方案：

- `figures/data/<id>.npz`：数组；
- `figures/DATA_MANIFEST.json` v2 条目：`claims` / `structures` / `fields.roles`；
- `figures/<id>.lock.json`：数据锁；
- `reports/CLAIMS.json` v2：每条 claim 的 `claim_type` + `evidence_shape`。

视觉编码、面板、布局、宽高、配色全部由 ⑦ 决定；④ 不写 `recipe`、`panels`、
`supported_encodings`、`layout`、`width_mm`、`height_mm`、`render`、`field_mapping`。
manifest 里出现这些键直接判失败。
- 若 ④ 在代码实现中新引入了 ② `METHODS.json` 未覆盖的新算法、新坐标系变换或复杂耦合策略，须在 `reports/IMPLEMENTATION_NOTES.json` 的 `added_methods` 中如实登记方法事实（并配 `implemented_as` / `where` 或 `status: "added_in_code"`），供 ⑦ 主动判断是否绘制机理/几何示意图；只写事实，不写图决策键。

`studio.save_data(...)` 的调用口径：

```python
studio.save_data(
    root, "q3_dryfront", arrays,
    claims=["Q3.1"],
    sources=["results/q3.json", "code/q3.py"],
    structures=[{"kind": "event", "field": "C", "level": 0.15,
                 "time": "t", "spatial": "r"}],
    statistics={"interval": {"kind": "none", "method": "不适用"},
                "test": {"kind": "none", "p_values": False},
                "unit": "每条曲线是一个确定性时刻", "paired": False},
    field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "C": ["value"]},
    units={"r": "cm", "t": "h", "C": "kg/kg"},
)
```

manifest 条目示例：

```json
{
  "claims": ["Q3.1"],
  "statistics": {"interval": {}, "test": {}, "unit": "每条曲线是一个确定性时刻", "paired": false},
  "data": {"path": "figures/data/q3_dryfront.npz",
           "fields": {"r": {"unit": "cm", "shape": [81]},
                      "t": {"unit": "h", "shape": [3444]},
                      "C": {"unit": "kg/kg", "shape": [3444, 81]}}},
  "fields": {"r": {"unit": "cm", "shape": [81], "roles": ["x", "spatial"]},
             "t": {"unit": "h", "shape": [3444], "roles": ["y", "time"]},
             "C": {"unit": "kg/kg", "shape": [3444, 81], "roles": ["value"]}},
  "structures": [{"kind": "event", "field": "C", "level": 0.15,
                  "time": "t", "spatial": "r"}],
  "sources": ["results/q3.json", "code/q3.py"]
}
```

- `structures` 说明数据是什么形态；`kind` 取 `grid / series / groups / distribution /
  paired / matrix / ranking / composition / response_surface / geometry / event`。
- `fields.roles` 是字段的语义角色（x/y/value/series/category/group/...）；候选池按
  claim 的用途描述打分，`binder` 才用它匹配模板的 `required_fields`（适配/绑定阶段，
  不是候选池的先验砍池）。
- 同一张图的数组放同一 bundle；算过的状态量都进 bundle（T/C 双场、响应面网格等）。
- **证据图 bundle 字段**：⑦ 若用 `custom:ablation` / `bracket` / `time_budget` /
  `invariance` / `table` / `contrast2x2`，④ 必须在 bundle 里直接交下表字段，不能让 ⑦
  现算或手填：

  | 面板 | bundle 字段 |
  |---|---|
  | `custom:ablation` | `categories`、`values`；可选 `baseline`、`low`、`high` |
  | `custom:bracket` | `levels`、`lower`、`upper`；可选 `feasible` |
  | `custom:time_budget` | `stages`、`durations`；可选 `total`（分段之和必须等于它） |
  | `custom:invariance` | `parameters`、`values`、`baseline`；可选 `flip` |
  | `custom:table` | `columns`、`rows`；可选 `highlight`（0-based 行号）、`align`、`col_widths` |
  | `custom:contrast2x2` | `row_labels`、`col_labels`、`values`；可选 `baseline`、`oracle`、`selected`、`capture`、`direction`（`lower`/`higher`，默认 `lower`） |

  数值来自已有结果数组的切片/汇总，不在图数据层重算模型；标签与表格单元格不要写
  `x=y`（`figure_text_guard` 会拦，用「：」或空格）。

`reports/CLAIMS.json` v2 由 `studio.save_claims(...)` 写：每条至少 `claim_id`、`statement`、
`claim_type`（12 类）、`evidence_shape`、`importance`、`evidence_refs`、`falsifier`。
claim_type 由证据结构定，不由句子语法定（例：Q3.1 单值 vs 上界 = `threshold_event(series)`）。
若计划让⑦引用⑥新跑的稳健性标量，按 `docs/ROBUSTNESS_SOURCES.md` 在 supporting claim
预声明字段和单位，并把正式 CLAIMS 作为本阶段 v2 数据锁的来源。

### 数据图任务清单 `reports/FIGURE_TASKS.md`（本阶段必写）

`reports/FIGURE_TASKS.md` 是**交给 ⑦ 的人读索引**，不是最终图计划；最终
`reports/FIGURE_PLAN.md` 由 ⑦ 渲染完成后写（尺寸、正文/附录、被哪张主图/合成图吸收只有 ⑦ 知道）。
本阶段至少写一张表，一行一个 manifest 条目：

```text
| id | 类型 | claim | bundle | structures | 区间/口径 | 备注 |
```

- `类型`：`main`（该问主图）/`support`（支撑面板）/`schematic`（非数据示意图）。
- `structures`：与 `DATA_MANIFEST.json` 的 `structures` 一致（grid / series / ...）。
- `区间/口径`：区间定义、排除规则、n。
- 动过 `config/visualization.json` 配色时，再加一行「受影响的非数据图资产」，
  逐个列 `.drawio` 名与重画判据（见本文件后面「换了配色」那节）。
- **不要**在任务清单里写最终 `placement`/`absorbed_by`：主图/合成图合并与正文/附录分配由 ⑦
  按实际渲染结果定稿；④ 只声明“这张图画什么、claim 是什么、有哪些可用编码”。

### 独立验证图：有证据就必须出图，不能只放表

每问一张主图，但主图不是全部。这里说的“补图”是**补 bundle + draft**，不是补成品；
④ 不按视觉混排删包。结果报告里已有、但当前只有表格的下列**独立证据**，
如果对应结果已经算出来、且现有 manifest 条目没有覆盖同一 claim，必须补一张独立支撑图：

1. **模型对照 / 消融 / 负控制**：如 `q1_metrics.sensitivity.models`、
   `sensitivity.ablation`、`sensitivity.negative_controls`；
2. **生成评价对照 / TSTR / 负控制**：如 `q3_metrics.tstr`、
   `negative_control_*`、`derived_model_residual_*`；
3. **多参数/多阈值敏感性扫描**：只要 ④ 已经算过，且结论不是主图内一个摘要面板能讲清。

规则：

- 每张只回答**一个独立 claim**；同类证据（多个模型/多个指标/多个扰动档）作为一个
  结构交出去，不要一个指标一个 bundle。**④ 不按图型配额砍包**：数据支撑且 claim 独立
  就先交 bundle，视觉混排由 ⑦ 在选编码/吸收时执行，不在数据层删图。
- 先写 CLAIMS/manifest/bundle，再跑 `check_spec_claims`。图级判重/混排
  （`check_figure_mix`）是 ⑦ 选完视觉编码之后的检查，④ 不在数据层做；④ 只保证
  `structures` / `fields.roles` 与真实数据一致。
- **敏感性/龙卷风类面板优先合并**：同类敏感性/多指标对照
  合并到一个多面板条目；若主图已有敏感性摘要面板，就不要再出同 claim 的支撑图
  （主图合并由 ⑦ 执行，④ 不写主图）；其余敏感性面板的可用编码用 `grouped_bars` /
  `paired_dumbbell` / 配对区间或表，不要按指标/模型拆成多张 `sensitivity_dot` 图。
- 这是**有证据才画**：结果不存在、样本量不足或结论只是描述性时，在 `FIGURE_TASKS.md`
  写「不出图：理由」，不要造数据。

> 例：若 `q1_metrics` 有 `sensitivity.models` / `ablation`，`q3_metrics` 有 `tstr` /
> `negative_control_*`，就各补一张独立验证图；没有这些结果块就不要硬造。
> 这两类图与主图的 claim 不同，能补上「主图 + 验证图」的缺口；
> 不要把它们塞进主图的摘要面板。

成品 PDF/SVG/PNG、`figures/make_figures.py`、`figures/source_data/*`、`figures/<id>.meta.json`
全部由 `7Route-diagram` 渲染和写。**论文主图不由 ④ 规划**：④ 只交 claim（manifest 的
`claim` 与 `reports/FIGURE_TASKS.md`）；`reports/CLAIMS.json` 由 ④ 的
`studio.save_claims` 写（每条 claim 一个命题、`claim_type`、`evidence_refs`、`falsifier`），
⑦ 只读它并写 `reports/figure_map.json`（`figure_level=main|support`、`primary_claim`、
`supporting_claim_ids`、`absorbed_bundles`，面板的 `role`/`atlas`/`fields`/`why`），
再跑 `python skills/research-figures/director/build_specs.py --claims reports/CLAIMS.json --map reports/figure_map.json --out figures/spec` 生成 `figures/spec`，并生成 `reports/panel_plan.json` 与 `reports/VISUAL_REVIEW.md`（⑦ 填具体构图/配色理由；有 scene 面板时骨架自动带 `## 设计检查` 表，改 scene 后用 `--refresh-design` 刷新），主图在
`figures/make_figures.py` 里用 `director/render_panels.py::render_bound`（spec 带 `bundle` + `field_map`）渲染；manifest 里的
支撑条目由 ⑦ 渲染成主图面板、合成图或独立支撑图。几何关系面板可由 ⑦ 直接写
`custom:scene`（对象 + 关系，不写像素），④ 只给 claim/字段；场景文件放
`figures/scenes/`，先跑 `director/check_scene.py`，写法见
`skills/research-figures/director/scenes/README.md`。
图内语言随模板（`reports/FIGURE_CONTEXT.json` 的 `language`；例如 CUMCM 当前模板解析为中文），
构图与图内文字由 ⑦ 按 `research-figures/SKILL.md` 执行；④ 只交 claim 和数据。问数=题目实际问数（不固定四问），每问至少一张主图。

1. 解析模板语言与画布（CUMCM → 中文、160 mm、微软雅黑）：

   ```powershell
   python skills/research-figures/data-figures/scripts/resolve_context.py --write
   ```

2. 写 `reports/CLAIMS.json` v2（`studio.save_claims`）与 `figures/DATA_MANIFEST.json` v2
   （`studio.save_data`）。每条 claim 写 `claim_type` + `evidence_shape`；每个 bundle 写
   `structures` + `fields.roles`。不写任何视觉键。

3. 把**图要用的数组**原样存进 bundle，不在这里做“为了好看”的裁剪/平滑/抽稀；
   claim 引用、数据结构、字段角色、统计口径一次性写进 manifest：

   ```python
   import sys
   sys.path.insert(0, "skills/research-figures/data-figures/scripts")
   import studio
   studio.save_claims(".", [
       {"claim_id": "Q3.1",
        "statement": "目标量由表面推进到中心，表面与中心达到阈值相差约 T。",
        "claim_type": "threshold_event", "evidence_shape": "series",
        "section": "Q3", "importance": "primary",
        "evidence_refs": [{"bundle": "q3_front", "structure": "series",
                           "fields": {"x": "t", "series": "front"}}],
        "falsifier": "若设定时间窗内前沿没有推进到中心，则 claim 不成立。"},
   ])
   studio.save_data(
       ".", "q3_dryfront", {"r": r, "t": t, "C": C},
       claims=["Q3.1"],
       sources=["results/q3.json", "code/q3.py"],
       structures=[{"kind": "grid", "x": "r", "y": "t", "value": "C"}],
       statistics={"interval": {"kind": "none", "method": "不适用"},
                   "test": {"kind": "none", "p_values": False},
                   "unit": "每条曲线是一个确定性模拟时刻", "paired": False},
       field_roles={"r": ["x", "spatial"], "t": ["y", "time"], "C": ["value"]},
       units={"r": "cm", "t": "h", "C": "kg/kg"},
   )
   ```

   字段名就是 ⑦ 能用的名字；`field_roles` 决定模板匹配，`structures` 决定候选池。
   只作坐标/索引、不作为绘图目标的序列标 `auxiliary`（如半径列、时间列本身）；
   渲染器不会把它当目标 series。同一张图的所有数组放同一个 bundle，不要跨文件引用。
   **算过的状态量都要进 bundle**：一个问同时解了状态量 A 和 B，就同时存
   `A_field`/`B_field`（含对应的坐标/时间），哪怕本轮只想画 B。只存 B 会让 ⑦
   永远画不出 A/B 双场对照或 3D 响应面，事后为补一个字段回 ④ 重出 bundle + lock 很贵。

4. 交付前跑数据锁、**claim/statistics 与命题质量自检**：

   ```powershell
   python skills/research-figures/data-figures/scripts/figure_lock.py verify --root . --no-meta
   python skills/research-figures/data-figures/scripts/check_spec_claims.py --root . --stage code
   python skills/research-figures/director/check_claim_quality.py --claims reports/CLAIMS.json
   ```

   `check_claim_quality` 只读本阶段的 CLAIMS，无须等 ⑦ 的 figure_map。每个 claim 只写一个
   可证伪的命题，多项独立结论拆开并分别绑证据。修生成源并重新导出；只换标点不能补证据。
   `figure_lock` 应 PASS（旧图迁移期的 `[lock:advisory]` 不算失败）。**必须加 `--no-meta`**：
   `figures/<id>.meta.json` 与 `figures/manifest.json` 的 claim 是 ⑦ 的渲染产物，④ 改了
   claim 后它们仍写着上一轮的值；带 meta 的默认校验留给 ⑦/⑧/⑮。
   例外：若 `[lock:contract]` 只说「`有 figures/data/ 产物但没有 lock`」而**没有对应的
   `figures/DATA_MANIFEST.json` 条目**，这是可能由主图渲染器直接读取的 bundle
   （`figures/make_figures.py` 还没生成时验锁认不出来），不要硬给它编一个条目；**有 manifest 条目却没有 lock** 才是
   ④ 的硬失败。
   **不要**在这里跑 `python -m lib.visualization audit` —— 那是 ⑦ 渲染完之后的检查；
   ④ 交完数据层就结束。

   `check_spec_claims` 是 ④ 的图契约主闸（⑤ 会独立复核，但只判、不替 ④ 改；⑧ 只判图）。
   有 `DATA_MANIFEST.json` 时它查 manifest；旧工作区才回退查 spec。查的是 ⑦ 只能照抄、
   ⑤ 只判不改的事实字段：

   - claim statement 里的 p 值必须在 `statistics.test` 登记，且**一个 claim 不能混用两个 p 口径**
     （例如 226 单列 `p=0.411` 与 73 细胞 `p=0.344` 只能二选一，或分开写清作用域）；
   - `statistics.unit` 必须写出观测单位；多面板图由 ⑦ 决定面板，④ 在 claim 里写清口径
     （需要分面板粒度时用 `statistics.panel_units`，键是数据层可核对的口径名）；
   - claim 写「第 1 名 / 名次」时，必须说明是 **π 名次**还是交付 **AggRank**；
   - `manifest.claims` 里的每个 id 必须在 `reports/CLAIMS.json` 中存在；claim 的
     `claim_type` / `evidence_shape` 必须在 `config/figure_contract.json` 的词表里；
   - `structures` 只能引用 bundle 里真实存在的字段；`fields` 必须覆盖全部 bundle 字段并带
     `roles`；manifest 里出现 `panels` / `recipe` / `supported_encodings` / `layout` /
     宽高 / `render` / `field_mapping` 任一视觉键即判失败；
   - **派生量口径自检**：每个 claim 的 statement、字段单位、`statistics.unit` 必须写出实际
     计算量（分子、分母、变换、统计量）。凡写「率 / 比例 / 占比 / 均值」等词，先在 `code/`
     里找到生成该字段的表达式（通常在 `code/figures_data.py`），逐字对照；
     **manifest/CLAIMS/lock 三处一致不等于正确** —— 三处一起把「每列最小值细胞占比」写成
     「列级删失率」时，机械检查会 PASS，但图与代码/结果是矛盾的。**代码实际表达式 + 结果
     报告里的数值/复算结果是事实基准；报告里的口径措辞不作数（措辞与代码冲突时以代码计算
     为准）。若代码本身与题意不符，先修代码并重算，不能把错误代码固化成 manifest。**
     `figures/<id>.meta.json` 是 ⑦ 的产物，只作旁证：它若与 manifest 相反，先确认它对应当前
     bundle（不是上一轮的旧 meta），再按事实基准修 manifest、重签 lock；不要反过来改 meta
     或让 ⑦ 改锁内语义。**若代码/结果经题意核对无误、且与 manifest 一致，只有当前 meta
     caption 相反，才判为 meta-only 错：meta 归 ⑦，不要为对齐它改 manifest，在
     `FIGURE_TASKS.md` 标给 ⑦ 修 caption。** 不要等 ⑤ 的图数据契约复核才发现。

   失败就在本阶段修 manifest/CLAIMS/statistics 并重签 lock（`studio.save_data` 会一起
   重签），同时同步 `reports/RESULTS_REPORT.md` 里同名图数据口径（如 FIG-06）；
   **返修重跑时读当前 `gate_decision` 的全部 issues（含 soft），并回溯 ⑤/⑥ 回执里指向
   `figures/DATA_MANIFEST.json` / claim / 统计口径的 AUD/ADV；不要只修 hard。** 能在数据层
   一次改完的全部清掉再交 ⑦/⑧，否则 ⑧ 会再挖出下一层，形成 8→4 循环。
   **若根因是代码/数值，先修代码并重算，再重签 manifest/lock**，不要只改文字。
   若改了字段/量的单位或口径，在 `reports/FIGURE_TASKS.md` 里点名 ⑦：
   `figures/make_figures.py` 的 xlabel/ylabel 与 `source_data/<id>__<panel>.csv`
   表头必须同步改；只重跑渲染不会自动把旧词换掉。
   **不要交给 ⑦，也不要等到 ⑧**。这条规则的教训：⑦ 只能改图面，改不了锁内 claim；⑤ 会
   独立复核图契约（必做项），但它只判、不替你改；如果 ④ 不自检，问题会经 ⑤ 再回到 ④，
   返修链会被拉长。

**边界**：manifest/CLAIMS 里的 claim/数值/统计口径/字段/结构属于本阶段；⑦ 决定视觉编码、
面板、布局、配色、宽高与 caption 文字，不能改 claim、统计口径、字段集合或 bundle。若数据本身
撑不起某类图（没有配对 ID、没有真实区间、没有响应面网格），在本阶段就把该限制写进 claim 的
`falsifier`/统计口径或不要立这条 claim；⑦ 不写 HANDBACK：缺字段/数据时停止渲染并在
`DRAWIO_REPORT.md` 记账，由 ⑧/⑤ 按数据路由处理，不直接回 ④。
