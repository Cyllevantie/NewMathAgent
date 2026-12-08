# D88 · 受力分析图（`free_body_diagram`）

**类型**：body_label + forces[{label, angle, length}]
**用途**：单个物体的受力分析示意：中心小球代表研究对象，力箭头从物体中心按角度与长度向外画出，斜向力自动标出与水平方向的夹角
**不适用**：需要画出斜面、接触面或多物体系统的完整场景时用 D42 实体关系示意图
**退路**：schematic_generic

## 数据契约

- 必需字段：body_label, forces
- `draw(ax, data)`：`data` 是 `{"body_label": "m", "forces": [{"label": "N", "angle": 90, "length": 1.45}]}`；`angle` 是力方向与 +x 轴的夹角（度，逆时针），`length` 是从物体中心量起的箭头长度，必须大于球半径。
- 斜向力会自动在它与最近水平方向之间画弧并标注度数；水平力与竖直力不画弧。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、球半径、箭头线宽、虚线与角度弧在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
