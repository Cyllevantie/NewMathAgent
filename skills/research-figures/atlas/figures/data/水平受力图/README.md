# D83 · 水平受力图（`block_forces`）

**类型**：one block on a horizontal floor -> {angle, mass_label, stacked, top_label, show_*, force_labels}
**用途**：画水平地面上单个物块的受力示意：N 竖直向上、mg 竖直向下、f 水平向左、F 与水平线成 θ 向右上，并标出 θ 角；可叠一块标 m 的小物块
**不适用**：斜面受力、多物体连接或三维立体受力示意；这些需要各自的几何示意，不是水平面上的单块受力
**退路**：schematic_generic

## 数据契约

- 必需字段：无；所有字段都有默认值，`draw(ax, {})` 也能画出默认图。
- `draw(ax, data)`：`data` 是一个 dict，字段如下。

| 字段 | 默认 | 说明 |
|---|---|---|
| `angle` | 37 | 拉力 F 与水平线的夹角（度），取值 0–90 |
| `mass_label` | `"M"` | 主方块标注 |
| `stacked` | `False` | 是否在主方块上再叠一块小物块 |
| `top_label` | `"m"` | 上方小物块的标注 |
| `show_normal` / `show_gravity` / `show_friction` / `show_applied` | `True` | N / mg / f / F 四支箭头的开关 |
| `force_labels` | `N` / `mg` / `f` / `F` | 覆盖力标签，键为 `normal` / `gravity` / `friction` / `applied` |

- 角度弧、水平虚线与 F 的箭头绑定：`show_applied=False` 时三者一起隐藏。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、箭头长度与粗细、剖面线间距、角度弧半径在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
