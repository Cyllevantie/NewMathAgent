# D66 · 场图 + 前沿曲线（id: field_front）

**类型**：grid: x × y -> z，外加掩膜边界与前沿两条曲线

**用途**：二维场里有一条阈值前沿，前沿把域分成已反应区与未反应区；前沿以外无观测数据，用灰底掩膜留白，并可在核心区和前沿加文字标注

**不适用**：只需要场的逐格读数、或只有一条等值线而没有掩膜时，用 field_contour / field_heatmap 更直接

**退路**：field_contour

## 数据契约

- 必需字段：`x`（1D，长度 nx）、`y`（1D，长度 ny）、`z`（2D，形状 `(ny, nx)`）、`mask_boundary`、`front`
- `mask_boundary` / `front` 均为 `{"x": [...], "y": [...]}` 的单调曲线（也可写成 `(x, y)` 元组）；`mask_boundary` 以上填灰，`front` 画红色实线
- 可选字段：`annotations`，键为 `core` / `front`，各含 `x`、`y`、`text`
- `draw(fig, data, *, title=None, annotations=None, cmap=None, levels=None, show_colorbar=True)`
- `demo_data()` 只是合成示例：浓度场 + 掩膜边界 + 前沿 + 两处标注

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

色阶、分级、色标位置、掩膜底色、前沿线宽、字号档位都在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
