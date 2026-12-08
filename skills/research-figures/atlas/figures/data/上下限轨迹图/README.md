# D132 上下限轨迹图（`bounded_trajectory`）

**类型**：panel -> `draw(ax, data)`

**用途**：一条轨迹同时对照上下两条限值（SOC、温度、压力安全区间）。

**不适用**：只有一条参考线用 D95；多条轨迹用 D51/D69；只要区间带用 D95。

**退路**：annotated_line

## 数据契约

- 必需字段：`x`、`y`
- 可选：`upper`/`lower`（标量或与 x 等长）、`upper_label`/`lower_label`、`band`、`label`、`xlabel`、`ylabel`。
- 上下限画虚线，`band=True` 时在两条限之间填淡色。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
