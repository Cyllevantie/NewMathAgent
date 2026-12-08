# D125 分步流程示意图（`process_steps`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：把一个策略/算法拆成 4–6 步，每步一个几何小图；2×3 排列，按阅读顺序讲完。

**不适用**：只有文字流程用 D42；单步几何用 D115–D119；时间顺序用 D29/D112。

**退路**：schematic_generic

## 数据契约

- 必需字段：`steps`，每项 `{label, spec}`；`spec` 是 `studio.geom_panel` 的 shape 描述。
- 可选 `cols`，默认 3。
- 每格默认 `axis=False`、`ticks=False`、`equal=True`；跨格共享同一尺度时在 `xlim`/`ylim` 里写同一组值。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
