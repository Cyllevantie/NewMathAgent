# D139 单因素敏感性小倍图（`sensitivity_facets`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：2–3 个单因素各有自己的 x 轴，要看相对变化、参数扫描线族、
误差棒与零线。

**不适用**：共享 x 的剖面族用 D68；只要一张敏感性曲线用 D95；龙卷风用 D46。

**退路**：small_multiples

## 数据契约

- 必需字段：`panels`；可选 `zero`（默认画零线）。
- 每个 panel：旧写法 `x`、`y`、`yerr`，或新的 `series` 列表。
- 每条 series：`y`，可选 `x`、`label`、`color`、`yerr`、`ls`、`lw`、
  `marker`、`ms`、`alpha`、`zorder`、`highlight`。
- `highlight: true` 的序列用面板主色加粗；其余序列默认灰色细线，
  用于参数扫描线族。
- 面板级：`title`、`xlabel`、`ylabel`（仅首面板）、`annotations`（每项
  `x`、`y`、`text`）、`legend`、`legend_loc`、`legend_ncol`。
- 首面板写 y 轴标签，其余面板只保留刻度线。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
