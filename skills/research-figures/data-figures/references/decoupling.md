# ④/⑦ 解耦契约（claim-first）

## 1. 分工

| 层 | 负责 | 不负责 |
|---|---|---|
| ④ | 数值、口径、claim、字段角色、数据结构、派生量 | recipe、atlas、panel、布局、宽高、编码白名单 |
| ⑤ | 源数据、变换定义、claim-data 充分性、数据冻结 | 图面表达 |
| ⑥ | 稳健性与敏感性 | 图面表达 |
| ⑦ | claim → 编码、面板拆分/合并、合成、布局、配色、渲染 | 改 claim、跑模型/新实验、新增源数据 |
| ⑧ | 图面/表达复核 | 数据审计、数据回退 |

流水线：

```text
CLAIMS.json
  → panel_candidates.json
  → figure_map.json
  → figures/spec/*
  → panel_plan.json
  → VISUAL_REVIEW.md
  → render
  → director gate
```

## 2. ④ 交什么

- `figures/data/<id>.npz`：数组；
- `figures/DATA_MANIFEST.json` v2：`claims` / `structures` / `fields.roles` / `statistics` / `sources`；
- `figures/<id>.lock.json`：数据锁（claims/structures/fields 的语义哈希 + bundle/source 哈希）；
- `reports/CLAIMS.json` v2：`claim_type`（12 类）+ `evidence_shape`（11 种）+ `evidence_refs` + `falsifier`。

④ 不写 `panels`、`recipe`、`supported_encodings`、`layout`、`width_mm`、`height_mm`、
`render`、`field_mapping`、`encoding_options`；manifest 里出现任一视觉键即失败。
也不写 brief、draft、`figures/spec`。

## 3. ⑦ 交什么

- `reports/panel_candidates.json`（由 `director/recommend_panels.py` 生成）；
- `reports/figure_map.json`：每个面板 `atlas` / `bundle` / `field_map` / `why` / `evidence_shape`；
  主图另写 `alternatives`（≥2 个不同家族 + 淘汰理由）；
- `figures/spec/*.json`（由 `director/build_specs.py` 从 figure_map 生成）；
- `reports/panel_plan.json`、`reports/VISUAL_REVIEW.md`、`figures/make_figures.py`、
  `figures/composite_plan.json`、PDF/SVG/PNG、source data、meta。

⑦ 的边界：只做 `derive_views.py` 的 allowed ops；不跑 `code/q*.py`、不新增源数据、
不写数据/实验 backlog。缺数据按 allowed op → 换编码 → 图级 `claim_support: limited` 处理。

## 4. 数据锁

`figure_lock.py verify --root .` 在 ⑦ 渲染前运行：

| 前缀 | 含义 | 处理 |
|---|---|---|
| `[lock:data]` | bundle/source 变了，或 manifest 的 claims/structures/fields 与锁不一致 | 冻结前回 ④ 重建；冻结后机械地板由驱动转 ⑤ 复核（⑤ 回 ④）；⑧ 复核自己发现的数据问题记 `KNOWN_DATA_ISSUES` |
| `[lock:contract]` | spec 的 claim/statistics 与 manifest 不一致 | 回 ⑦ 改 spec |
| `[lock:advisory]` | 旧图未接 bundle/manifest/lock，或 caption 数字提示 | 迁移/提示，不拦链 |

`save_figure` 渲染前会再验一次锁；锁不过直接拒绝渲染。

## 5. 数据冻结与零回退

⑥ 收尾、⑦ 之前签 `figures/DATA_FREEZE.json`（`lib/web/check_data_freeze.py`，owner=⑥）：

- `source_hash`：源 `results/` / `figures/data/*.npz`；
- `derived_contract`：派生视图；
- `transform_code`：自定义变换代码；
- `robustness_outputs` / `robustness_evidence`：⑥ 的 sidecar；
- `claims`：冻结时认证的 claim ids。

冻结后：

- ⑦ 不回 ④；
- ⑧ 的机械地板 `[lock:data]` 由驱动转 ⑤ 复核（⑤ 回 ④）；⑧ 复核自己发现的数据问题不回 ⑤，
  记 `reports/KNOWN_DATA_ISSUES.json`，严重时该图 `withheld`；
- ⑨ 的数据问题不回 ④/⑤；只为 `claim_support: limited` 写一句短局限性。

## 6. 视觉复核

`reports/VISUAL_REVIEW.md` 必须有两张表：

- **家族覆盖**：7 族逐行写用/不用理由；未用族写 why_not；
- **claim 类型覆盖**：出现的类型逐行写落在哪个家族、为什么。

`_待填_` 硬失败。单一家族 >60% 主图面板且 ≥3 类 claim 时写 `why_dominant`。
