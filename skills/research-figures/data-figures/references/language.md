# 语言：图内文字跟着论文模板走

## 1. 解析顺序

`scripts/resolve_context.py` 按以下顺序判定：

1. 命令行 `--template zh/cumcm-latex`（显式覆盖）；
2. `config/delivery.local.json` 的 `template`；
3. `paper/structure.json` 的 `template`；
4. `skills/9Paper-writing/templates/*/*/roles.json` 只有一个模板族时；
5. `paper/main.tex` / `paper/paper-structure.tex` 的 CJK 比例（≥3% 判中文）；
6. 都没有：才用仓库默认（本仓库当前只有 CUMCM 模板），并在 `template_reason` 里写“default”；有模板声明时**不得**用默认覆盖。

输出 `reports/FIGURE_CONTEXT.json`：

```json
{
  "template": "zh/cumcm-latex",
  "template_reason": "config/delivery.local.json:template",
  "language": "zh",
  "width_mm": 160.0,
  "half_width_mm": 80.0,
  "font": "Microsoft YaHei",
  "labels_path": "skills/research-figures/data-figures/assets/labels.zh.json",
  "rule": "图内解释性文字用中文；方法名/模型名可保留英文；图注在 LaTeX 中写。"
}
```

## 2. 语言规则

| 模板 | 图内文字 | 全宽 | 半栏 | 字体 |
|---|---|---:|---:|---|
| `zh/cumcm-latex` | 中文 | 160 mm | 80 mm | Microsoft YaHei |
| `en/**`、Nature 系 | English | 183 mm | 88 mm | Arial |
| 未知 | 看正文 CJK 比例 | 160/183 | 80/88 | 对应字体 |

- 一张图只使用一种解释性语言；不要中文标题 + 英文轴标签 + 英文图例混排。
- 方法名/模型名/指标名可保留拉丁写法：TPE、SHAP、AUC、RMSE、R²、p、LSTM、CNN。但解释性文字必须是模板语言。
- 中文单位写法：`时间 / h`、`目标量 A / 单位`、`温度 T / °C`、`扩散系数 D / (m2/s)`。不要用 `$C$` 作为单位；不要把 `kg·kg⁻¹` 写成缺字方框。
- 英文单位写法：`Time (h)`、`Moisture content C (kg kg⁻¹)`、`Temperature T (°C)`、`Diffusivity D (m² s⁻¹)`。
- 图注语言与正文一致；图内短标题与图注不要重复。

## 3. 中文图的常见错误

| 错误 | 例子 | 改法 |
|---|---|---|
| 英文解释句 | `Front moves inward` | `前沿向内推进` |
| 中英混排 | `中心 value` | `中心数值` |
| 单位用数学模式 | `$kg/kg$` | `kg/kg` |
| 上下标缺字 | `kg·kg⁻¹` 显示方框 | `kg/kg` 或确认字体覆盖 |
| 方法名翻译 | `随机森林` 可以；`SHAP` 不译 | 保留 SHAP |
| 内部文件名 | `result3.xlsx`、赛题代号 | `问题三提交版`、`同模型试算` |
| 图内大标题 | 一段话当标题 | 一句短 claim + 图注 |

## 4. 英文图的常见错误

- 中文解释句漏进英文图；
- 单位用中文中点（`kg·kg⁻¹`）而不是空格（`kg kg⁻¹`）；
- 方法名首字母大小写不统一；
- 图注用中文、图内用英文；
- 把 `p` 值写成 `P` 值。

## 5. 词表

`assets/labels.zh.json` 与 `labels.en.json` 是唯一词表。常用键：

```text
time_h, radius_cm, moisture, moisture_short, temperature, diffusivity,
dry_time, front_position, center, surface, mean, stage, shell, caliber,
relative_change, frequency, observed, predicted, residual, correlation,
std_ratio, auc, sample_size, before, after, wet, dry, front, threshold,
q1..q4, model, method, baseline, sensitivity, convergence, mesh, time_step,
feature, importance, contribution, group, paired_change, mean_change,
confidence_interval, standard_deviation, standard_error
```

加新词时同时改中英两份 JSON，不要在图脚本里硬编码翻译。

`reports/FIGURE_LABELS.json` 是**数据显示名规范**，不是中文→英文翻译表：

```json
{
  "labels": {"raw_label": "中文显示名"},
  "labels_en": {"raw_label": "English display name"}
}
```

中文模板取 `labels`，英文模板取 `labels_en`；英文模板缺映射时保留原始标签，
由 `language_check` 的英文分支报 CJK。数据类别优先交语义 id + 显示名，不要在
图脚本里临时翻译中文句子。

## 6. 语言与图型

- 中文图的面板标题可以短到 2–6 字（“径向剖面”“口径敏感性”）；英文图用 sentence case（“Radial profiles”“Caliber sensitivity”）。
- 中文图例条目可以短（“中心”“表面”）；英文用“Centre”“Surface”。
- 中文图里 `t_key` 可以写作 `特征时刻 t_key`；英文写 `Characteristic time t_key`。
- 中文图不要为了“国际范”把全部标签换成英文；CUMCM 评委读的是中文正文。

## 7. 验收

- [ ] 图内解释性文字与模板语言一致；
- [ ] 方法名/单位/符号没有被误译；
- [ ] 没有缺字方框；
- [ ] 中文标点使用全角（，。；：），英文用半角；
- [ ] 图内没有整图标题（`figure_text_guard` 拦；标题/图注都在 LaTeX）；面板短描述与图注不重复；
- [ ] 图内没有 `x=y` 这种等号描述（见 §9）；
- [ ] 没有内部文件名/试算代号。

## 8. 全图种适用（主图 / 支撑图 / 流程图 / atlas 模板）

同一个 `reports/FIGURE_CONTEXT.json` 管所有图，不是只管 `data-figures` 的折线图：

- **主图**：`director/render_panels.py` 给每个 atlas 面板套同一个 `ctx`；
  模板内的 `STYLE`/`studio.style(ctx)` 负责字体字号，轴标签/图例一律走
  `ctx.language` 与 `ctx.data_label`，不要先写中文/英文再回头逐字改，也不要硬编码字体。
- **支撑图**：`make_figures.py` 的 custom 函数同样要读 `ctx.language`；`data-figures`
  的 `labels.zh.json` / `labels.en.json` 是词表，不在脚本里另写一套英文。
- **流程图**：`7Route-diagram` 的框/菱形/「是/否」标签也受同一规则；
  固定词用 `roadmap_style.T("中文","English")`；技术名可保留，
  解释性词（`held at source`、`binding`、`Top-3`、`generic`、`SD`）必须中文。
- **atlas 模板**：142 个模板的 demo 英文/示例标签只是演示；拼进论文前全部替换为
  模板语言（`ctx.data_label`），不能直接把 demo 的 `Sepal Width` / `Pre` / `Post`
  抄进图。
- **机械抓手**：`audit_studio.py`、`language_check.py`、`check_roadmap_design.py` 会读
  渲染后的 PDF/drawio 文字，并加载 `assets/language_rules.json`；中文模板里出现
  `held at source`、`binding`、`truncation`、`frozen`、`violations`、`macro`、`micro`、
  `generic`、`Aroma`、`Flavour`、`SD`、`i.i.d.`、`Top-3` 等说明性英文会被打回。
  数据名/化学名/风格名/方法名可保留原文。

## 9. 等号描述与对象数学标注

普通数据标签、roadmap 顶点不写 `x = y` / `x=y` 这种描述；长公式和推导留正文或图注。
几何或机理图的实际对象标签可通过 `label_kind` 与 `source_anchor` 使用必要短数学标注，
具体对象、来源和渲染记录按 `skills/7Route-diagram/references/explanation.md` 关联；不按字符串全局豁免。

| 不要写 | 改成 |
|---|---|
| `迁移后 = 源值` | `迁移后不高于源值` / `迁移后：源值` |
| `J = 0.5` | `J 阈值 0.5` / `J：0.5` |
| `n = 12,500` | `n 12,500` / `12,500 个样本` |
| `λ=1` | `λ 取 1` / `完整 OT（λ 取 1）` |
| `点位置=值` | `点越靠右超标率越高` |
| `p = 0.411` | `p 值 0.411`（或把检验细节留给正文） |

`language_check.span_problems` 默认拦 ASCII `=`，只有绑定实际几何对象和有效来源的短标签可豁免。
生成时按文字 artist 核验，PDF 复核按成品哈希和具体标签位置匹配。全角 `＝` 维持现有口径。
drawio 当前明确覆盖 roadmap 顶点；其他流程图和边标签未因本规则获得全量覆盖保证。

同样，图内不要用 `·` 作分隔（`是·达标`、`A · B`、`k=15 · 500 条`）；改用冒号/分号。
单位写法 `kg·kg⁻¹` 例外；数据标签也要按下一节翻译，不能保留 `M4·alcohol`。

## 10. 数据标签不是“专有名词豁免”

风格名、化合物列名、感官维度、模块名也是图内文字：中文模板显示中文，英文模板显示英文。
来源是 `reports/FIGURE_LABELS.json` 的 `labels` 映射（原始标签 → 模板语言显示）；
生成器用 `ctx.data_label("Tripel")`（data-figures 与 atlas 主图统一入口）取译文，
**不要直接把 `b["style_labels"]` / `b["dim_labels"]` /
`b["features"]` / `b["module_labels"]` 塞进 tick/legend**。原始 ID 只留在
`figures/source_data/*.csv` 与 `meta` 里，供追溯。

示例：

| 原始标签 | 图内中文 |
|---|---|
| `Tripel` | `三料` |
| `Pils/Lager` | `皮尔森/拉格` |
| `isopentyl_acetate` | `乙酸异戊酯` |
| `DMS` | `二甲基硫` |
| `alcohol` | `酒精感` |

`二甲基硫（DMS）` 这种“中文 + 括号缩写”允许；裸 `DMS` / `Tripel` /
`isopentyl_acetate` 会被 `language_check` 判 FAIL。`FIGURE_LABELS.json` 缺某个
原始标签时，先补映射再出图；不要用“数据标签可保留原文”当借口。
