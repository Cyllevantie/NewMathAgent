# D32 · 和弦图（`chord_diagram`）

**类型**：nodes (label, weight, color) + weighted links
**用途**：展示节点之间的流向或关联强度；节点多、连线密时层次最明显
**不适用**：只有 3-5 个节点时用普通网络图或桑基图更清楚
**退路**：schematic_generic / stacked_composition

## 数据契约

- 必需字段：nodes, links
- `draw(fig, nodes, links)`：`nodes` 是 `(标签, 权重)` 或 `(标签, 权重, 颜色)`；`links` 是 `(源, 目标, 权重)`，端点必须出现在 `nodes` 里。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `serif` 档。
