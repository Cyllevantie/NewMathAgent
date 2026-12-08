# D86 · 弹簧振子（`spring_mass`）

**类型**：labels + equilibrium toggle -> schematic
**用途**：弹簧振子的结构示意图：竖直墙经水平弹簧连接地面物块，可用虚线标出平衡位置并画出水平位移 x，适合讲解简谐振动、回复力与位移关系
**不适用**：需要多自由度耦合、弹簧串并联或多个振子对比时用实体关系示意图另行组织；需要位移-时间或相平面曲线时用相轨迹/多序列折线图
**退路**：schematic_generic

## 数据契约

- 必需字段：mass_label, spring_label, show_equilibrium
- `draw(ax, data)`：在给定 `Axes` 上绘制，`data` 是 `{"mass_label": "m", "spring_label": "k", "show_equilibrium": true}`；`mass_label`/`spring_label` 传空字符串可隐藏对应标签，`show_equilibrium` 为 False 时只省略平衡位置虚线与标注，位移箭头保留。
- 画布、墙体/地面位置、弹簧圈数与振幅、物块尺寸都在 `figure.py` 的 `STYLE` 里。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、墙体高度、弹簧圈数/振幅、物块尺寸与箭头参数在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
