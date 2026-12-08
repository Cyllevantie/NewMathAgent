# D59 · 分组配对云雨图（`grouped_paired_raincloud`）

**类型**：series -> (before, after) paired arrays
**用途**：多组在前后两个条件下的分布对比：外侧半小提琴 + 内侧点/箱线/均值菱形 + 条件括号
**不适用**：只有一组时用 D07 配对云雨；样本太少时
**退路**：paired_raincloud / paired_dumbbell

## 数据契约

- 必需字段：data
- `draw(ax, data)`：`data` 是 `组名 -> (before, after)` 的映射，每组前后数组等长；`conditions`、`colors`、`ylabel`、`xlabel`、`legend_title` 可选。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、色阶在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `serif_display` 档。
