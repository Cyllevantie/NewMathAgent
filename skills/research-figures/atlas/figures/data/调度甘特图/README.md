# D127 调度甘特图（`schedule_gantt`）

**类型**：panel -> `draw(ax, data)`

**用途**：多行任务在时间轴上的先后、重叠、空档与里程碑。

**不适用**：资源占用块用 D121；阶段划分曲线用 D112；只要总量用 D123。

**退路**：horizontal_stacked_bar

## 数据契约

- 必需字段：`tasks`，每项 `label`、`start`、`end`、`group`，可选 `text`、`milestone`。
- 可选 `groups`、`xlabel`、`ylabel`、`bar_height`、`legend_ncol`。
- 任务按数组顺序自上而下排列；`milestone` 画菱形。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
