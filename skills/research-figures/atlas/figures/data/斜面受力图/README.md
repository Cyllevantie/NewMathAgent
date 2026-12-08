# D82 · 斜面受力图（`inclined_plane_forces`）

**类型**：angle + mass_label + force flags -> schematic
**用途**：说明斜面上一块物块的受力：重力、支持力、摩擦力与可选推力，并标出倾角
**不适用**：需要一般实体、流程或结构示意而非具体受力时用 D42 实体关系示意图
**退路**：schematic_generic

## 数据契约

- 必需字段：angle
- `draw(ax, data)`：`data` 是 `{"angle": 30.0, "mass_label": "m", "show_gravity": true, "show_normal": true, "show_friction": true, "show_applied": false, "force_labels": {"gravity": "mg", "normal": "N", "friction": "f", "applied": "F"}}`；`angle` 取 5°–85°，其余字段可选。
- `show_applied` 默认关闭；打开时推力沿斜面向上、从物块受推面出发，与摩擦力平行错开。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、块体尺寸、箭头长度与线宽在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
