# D144 全场局部放大图（`field_zoom`）

**类型**：subfigure -> `draw(fig, data)`

**用途**：左侧整体场图、右侧局部放大，主图画虚线取景框；
两窗可用不同色标（主图对数、放大窗线性）。

**不适用**：只看全场用 D01/D02；只看局部用 D01；时间-资源占用用 D121。

**退路**：field_heatmap

## 数据契约

- 必需字段：`x`（1D）、`y`（1D）、`z`（`len(y) × len(x)`）、
  `zoom`（`xlim`、`ylim`）。
- 可选：`xlabel`、`ylabel`、`colorbar_label`、`quantity`、`cmap`、
  `lognorm`、`zoom_lognorm`、`main_title`、`zoom_title`、`marks`
  （每项 `x`、`y`，可选 `label`）、`zoom_box`、`vmin_main`、`vmax_main`、
  `vmin_zoom`、`vmax_zoom`、`grid`。
- `marks` 在主图和放大窗内分别按范围裁切；主图默认画取景框。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |
