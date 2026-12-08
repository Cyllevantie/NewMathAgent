# D63 · 多面板点区间图（id: multi_panel_dot_interval）

**类型**：panel list × category × point estimate + interval
**用途**：同一批对象在 2–3 个指标上的点估计与区间纵向对照；面板各自 x 轴、共享左侧类别列
**不适用**：只有一个指标时；各面板 x 轴同量纲、应合并成一张图时
**退路**：`dot_interval`（D14）

## 数据契约

- 必需字段：`panels`，其中每个面板必须含 `labels`、`values`、`low`、`high`。
- `draw(fig, panels, ...)`：`panels` 是 2–3 个面板字典的列表，顺序自上而下；每个面板的四个必需字段等长，且 `low <= values <= high`。
- 可选字段：
  - `xlabel`：该面板的 x 轴标题。
  - `note`：面板上方的点线图例注记。
  - `singles`：`{"values": 与 labels 等长的数组, "marker": "s" 或 "o", "note": "面板内注记"}`；`np.nan` 表示该行没有单次样本点。
  - `reference`：竖直虚线参考值（如 0）。
  - `highlight`：需要加粗的类别名列表。
  - `xlim` / `xticks`：固定坐标范围和刻度。
- `demo_data()` 只是合成示例，替换成自己的面板列表即可。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、面板位置、线宽、标记大小、参考线线型在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
