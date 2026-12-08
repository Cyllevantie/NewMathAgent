# D81 · 环形网络图（`circular_network`）

**类型**：nodes + signed weighted edges
**用途**：对象围成一圈、正负关联呈环形结构时，用圆内连线与点大小同时看枢纽和极性
**不适用**：节点超过约 30 个时标签会拥挤，改用和弦图或分面网络图
**退路**：chord_diagram

## 数据契约

- 必需字段：nodes, edges
- `draw(fig, nodes, edges)`：`nodes` 是节点标签列表；`edges` 是 `(源, 目标, r)`，`r` 为 [-1, 1] 的 Spearman 相关系数，符号决定连线颜色、绝对值决定线宽，节点度由连线数统计。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、起始角、弯曲量、点大小在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
