# D137 分组散点均值图（`grouped_jitter_mean`）

**类型**：panel -> `draw(ax, data)`

**用途**：每组有多个原始观测，要看散点分布 + 组均值趋势与误差。

**不适用**：只要箱线用 D53；只要均值点用 D70；分组柱用 D16。

**退路**：box_mean_line

## 数据契约

- 必需字段：`categories`、`observations`（每项一组观测数组）
- 可选：`errors`（与组等长的误差）、`error`（`sd`/`se`/`ci`）、`mean_label`、`point_label`、`jitter`、`show_points`、`xlabel`、`ylabel`。
- `trajectories=True` 按观测序号跨组连线（场景轨迹）；`range_band=True` 画每组 min–max 带；`value_labels=True` 在均值点旁标数值。
- 散点横向抖动；均值用菱形 + 折线，误差棒按 `error` 计算或显式给 `errors`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
