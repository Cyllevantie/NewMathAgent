# 颜色家族

> 十个 `C1–C10` 是**参考母版**，不是白名单。AI 可以参照母版生成新家族，但只能通过
> `tools/generate_color_family.py` 的受控参数生成，并过 `check_color_families.py`；
> 不允许手写一组 hex 直接进论文。

## 十个参考家族

| id | 名称 | 锚点 | 适合 |
|---|---|---|---|
| C1 | 蓝赭 | 蓝 / 赭 | 当前库默认，零迁移 |
| C2 | 金蓝 | 深金 / 蓝 | D21 RF 风格，两序列对照 |
| C3 | 珊瑚绿 | 珊瑚 / 绿 | D21 XGBoost 风格；红绿需配合线型/标记 |
| C4 | 紫琥珀 | 紫 / 琥珀 | D21 LightGBM 风格 |
| C5 | 青红 | 青 / 红 | D21 CatBoost 风格 |
| C6 | 蓝橙 | Okabe-Ito 蓝 / 朱红 | 色盲友好；浅色档只做填充/大标记 |
| C7 | 鲑青 | ggplot2 鲑红 / 青 | 柱/面积/分布；整组低对比，线图必须叠线型/标记 |
| C8 | 砖青 | Economist 砖红 / 深青 | 两序列对照；红绿并列时叠线型/标记 |
| C9 | 海蓝 | Seaborn 深蓝 / 青 | 有序序列（明度即顺序），不适合无序类别 |
| C10 | 红蓝 | Set1 红 / 蓝 | 高对比类别；黄档只做填充/大标记 |

C2–C5 是 D21 的四组模型对；C6–C10 是从五套画风测试里取的**系列色**，只换数据色，
背景/网格/spine/字号仍走同一条 `statistical` 画风，不进论文。D21 自身只读写
`STYLE["colors"]`，四组模型对就是 C2–C5 的普通家族锚点（`anchor_pair`），
不读取 `color_pairs` 选择器。

**C1 是基线，不是一次重新上色**：`resolve(figure, "C1", STYLE)` 永远返回空更新，
所以 C1 变体与库里的 `example.png` 逐像素一致；C2–C10 才真正改数据色。

每个家族只有“数据色”：

- `categorical_line`：线/点/文字档，白底对比度尽量 ≥3:1；
- `categorical_fill` / `bar_series`：柱、小提琴、云雨、面积填充；
- `anchor_pair` / `anchor_pair_fill`：两序列身份色，D21 这类图直接取前两色；
- `semantic`：`positive/warn/ink/line/grid/box/highlight/muted/paper`，语义槽全家族一致；
- `sequential/diverging/surface`：候选色阶，**不覆盖**图里的 `quantity_cmap`；连续量仍按物理量取色阶。

## 新家族怎么生成

```bash
python tools/generate_color_family.py --seed C2 --id C11 --label 青金 \
  --rotation 10 --categorical-base okabe --paper-id paper_2026
```

- `--seed`：从哪个参考家族出发。锚点必须过 3:1；C7/C9/C10 是填充型母版，不能当 seed，
  生成器会直接拒绝；
- `--rotation`：锚点色相旋转角度，限制在 ±30°；
- `--categorical-base`：`okabe` / `tableau` / `dark2` / `set2` / `brewer`；
- 生成后写 `generated/C11_*.json`，带 `provenance`，并立即跑校验；
- 校验不过就拒绝写入，AI 不能“先生成再手动改”。

## 硬规则

- 一个家族内语义槽固定；换家族只换色相，不换 `positive/warn` 的含义。
- 发散色阶全篇统一正=暖/红；不允许把未反转的 Spectral 混进来。
- 连续场/矩阵/3D 的 cmap 由物理量决定，不由家族决定；同量同 cmap。
- 分类色至少 6 个，前两个是锚点；>=3 条序列必须另有线型/标记编码。
- 生成的家族 line 档必须过白底对比度 ≥3:1、相邻色 ΔE、灰度/色盲检查；
  C1 的 `#60A5FA` 等历史色是已知例外，只用于 fill/背景，不用于新家族线档。
- C6–C10 是参照母版，保留原画风系列色；C7/C9/C10 的浅色档不过 3:1，已在各自
  `notes` 里写明“只做填充/大标记”。论文用它们时先看 `notes`，不要默认整组都能当线色。
- 家族 JSON 是生成期输入；交付 `figure.py` 运行时不得 import 本目录或读取 JSON。
