# D134 多面板时序总装图（`stacked_time_panels`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：同一时间轴上的 2–3 个不同量纲量上下对齐（价格/负荷/储能）；
每个面板可再放多条序列（负荷/光伏/净负荷）。

**不适用**：单面板多序列用 D51/D95；双轴用 D111；阶段划分用 D112。

**退路**：multi_series_line

## 数据契约

- 必需字段：`x`、`panels`；可选 `xlabel`、`xlim`。
- 每个 panel：`series` 列表，或旧写法单条 `y`。
- 每条 series：`y`，可选 `label`、`color`、`ls`、`lw`、`marker`、`ms`、
  `step`、`drawstyle`、`fill`、`fill_base`、`alpha`。
- 面板级：`tag`（如 `(a)`）、`ylabel`、`ylim`、`hline`、`legend`、
  `legend_loc`、`legend_ncol`、`grid`、`hspan`、`vspan`。
- 所有 panel 共享 x 范围，上方面板隐藏 x 刻度。
- `date_axis=True` 时 `x` 可用 `YYYY-MM-DD` 字符串；`date_format` 控制刻度格式，`date_fmt` 控制输入解析格式。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
