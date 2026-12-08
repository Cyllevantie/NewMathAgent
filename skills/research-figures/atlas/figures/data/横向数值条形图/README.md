# D141 横向数值条形图（`horizontal_labeled_bar`）

**类型**：panel -> `draw(ax, data)`

**用途**：类别名较长、要横向排列并逐条读出数值。

**不适用**：竖向柱用 D72；分组柱用 D16；只要排名点图用 D70。

**退路**：labeled_bar

## 数据契约

- 必需字段：`categories`、`values`
- 可选：`xlabel`、`highlight_index`、`highlight_color`、`bar_height`。
- 条端标数值；`highlight_index` 单独高亮一条。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
