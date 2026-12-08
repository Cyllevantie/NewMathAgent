# D128 前后对比条形图（`before_after_bar`）

**类型**：panel -> `draw(ax, data)`

**用途**：只有改前/改后两组构成，要同时读各段变化与总差值。

**不适用**：多方案多阶段用 D123；只要总量排名用 D72；连续时间用 D51。

**退路**：horizontal_stacked_bar

## 数据契约

- 必需字段：`before`、`after`，各含 `label` 与 `segments`（每段 `label`、`value`、可选 `text`）。
- 可选 `xlabel`；右端双向箭头标总差值。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
