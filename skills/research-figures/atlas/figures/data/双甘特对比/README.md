# D136 双甘特对比（`gantt_pair`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：两幅调度甘特（全局/局部、两种策略、两个时段）并排比较。

**不适用**：单幅甘特用 D127；资源占用块用 D121；只要总量用 D123。

**退路**：horizontal_stacked_bar

## 数据契约

- 必需字段：`panels`，每项 `tasks`、`groups`、`title`、`xlabel`、`ylabel`。
- 可选 `group_labels`；两幅共享组颜色。
- 每个 task：`label`、`start`、`end`、`group`，可选 `text`、`milestone`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
