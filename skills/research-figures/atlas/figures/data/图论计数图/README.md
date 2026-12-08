# D145 图论计数图（`graph_count`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：几个小图并排说明分组计数/覆盖选择，每图下方写组数与总数，
底部一行写求和。

**不适用**：单个关系网络用 D42/D80/D81；流程图用 D125。

**退路**：schematic_generic

## 数据契约

- 必需字段：`groups`，每项：
  - `nodes`：每项 `x`、`y`，可选 `id`、`filled`（或 `state: "filled"`）、`label`；
  - `edges`：每项 `[a, b]`，节点引用用 `id` 或下标；
  - `caption`：图下多行文字。
- 可选：`summary`（底部求和行）、`node_color`、`node_size`、`edge_color`、
  `edge_lw`、`caption_size`。
- 实心点表示覆盖选择，空心点为未选。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
