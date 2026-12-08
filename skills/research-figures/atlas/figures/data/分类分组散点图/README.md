# D138 分类分组散点图（`grouped_category_points`）

**类型**：panel -> `draw(ax, data)`

**用途**：同一类别下多组观测用不同 marker 并列，不连线、不堆叠。

**不适用**：需要箱线用 D53；配对前后用 D07；柱状比较用 D16。

**退路**：grouped_bars

## 数据契约

- 必需字段：`categories`、`series`（每项 `label`、`values`、可选 `marker`/`color`）
- 可选：`xlabel`、`ylabel`、`group_width`、`alpha`、`rotate`、`legend`。
- 每组横向偏移，marker 与颜色双重区分；不画连接线。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
