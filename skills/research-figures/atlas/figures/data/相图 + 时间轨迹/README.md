# D67 · 相图 + 时间轨迹（id: phase_trajectory）

**类型**：x 为对数浓度、y 为温度的二维相图，叠加一条参数轨迹

**用途**：填充相区打底，白色虚线画第二套等值线，红色轨迹按时间推进

**不适用**：只有一个标量场、没有轨迹时用场等高线；轨迹点没有先后顺序、或点云本身是重点时用回归散点图

**退路**：field_contour / trajectory

## 数据契约

- 必需字段：`x`、`y`、`field`、`path`。
- `x`：1D 浓度数组，必须全为正数；x 轴按 log10 排布。
- `y`：1D 温度数组。
- `field`：形状 `(len(y), len(x))` 的二维相区指标，按 `STYLE["fills"]` 的 16 档浅→深蓝填充。
- `path`：`{"x": [...], "y": [...]}`，轨迹折线；`draw` 不插值，调用方负责给出足够密的采样点。
- 可选：
  - `isoline`：与 `field` 同形状的第二套标量场，画白色虚线等值线；`isoline_levels` 指定层级。
  - `isoline_label_levels` / `isoline_label_positions`：只标注选定层级，并手动给标注落点。
  - `critical`：`{"x": 0.15, "label": "$C_{\mathrm{crit}}$", "label_x", "label_y"}`，画白色竖虚线与斜体标注。
  - `xlabel` / `ylabel`：覆盖默认轴标题。
  - `xlim` / `ylim` / `xticks` / `yticks`：覆盖默认范围与刻度；范围默认取 `field` 网格的首尾值，刻度默认只保留落在范围内的项。
- `demo_data()` 只是合成示例：相区指标随浓度快速上升、在高浓度端饱和，等值线取对数判据，轨迹为一条折返参数曲线。

## 文件

| 文件 | 作用 |
| --- | --- |
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、标记、默认刻度和临界线粗细都在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。换配色直接改 `STYLE["fills"]` 的 16 个色值，顺序为浅→深。
