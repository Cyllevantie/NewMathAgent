# D133 时间片条带图（`time_slot_strip`）

**类型**：panel -> `draw(ax, data)`

**用途**：按离散时间片展示可用/受限/不可用状态，或逐任务剩余时间条带。

**不适用**：连续曲线用 D51/D95；任务甘特用 D127；阶段划分用 D112。

**退路**：horizontal_stacked_bar

## 数据契约

- 必需字段：`slots`，每项 `start`、`end`、`state`，可选 `row`、`label`。
- 可选：`states`（图例顺序）、`state_labels`、`rows`、`xlim`、`xlabel`。
- 每个 slot 在所属行画一段色块；slot 足够宽时写 `label`。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
