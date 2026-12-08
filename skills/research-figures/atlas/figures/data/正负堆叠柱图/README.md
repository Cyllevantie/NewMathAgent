# D142 正负堆叠柱图（`signed_stacked_bar`）

**类型**：panel -> `draw(ax, data)`

**用途**：同一类别下正/负分量分向堆叠，并用菱形标总变化。

**不适用**：全正堆叠用 D17；前后两根对比用 D128；瀑布用 D45。

**退路**：stacked_composition

## 数据契约

- 必需字段：`categories`、`components`（每项 `label`、`values`，值可为负）
- 可选：`totals`、`total_label`、`ylabel`、`bar_width`、`rotate`。
- 正分量向上、负分量向下；`totals` 缺省时按分量和计算。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
