# D94 · 3D 二次曲面（`quadric_surface`）

**类型**：kind + (a, b, c) -> one 3D quadric surface
**用途**：数学、几何或机理示意需要展示标准二次曲面形状时，如单叶双曲面、双叶双曲面、椭圆抛物面、双曲抛物面
**不适用**：真实数据驱动的三维响应面/地形用 D25 3D 响应面；需要二维投影、切片或等高线配套时用 D26 3D 曲面 + 投影
**退路**：surface3d / contour

## 数据契约

- 必需字段：无；`kind` 缺省为 `hyperboloid_one`，`draw(fig, {})` 也能画出默认的单叶双曲面。
- `draw(fig, data, ...)`：`data` 是
  `{"kind": "...", "a": float, "b": float, "c": float, "z_range": [lo, hi], "x_range": [lo, hi], "y_range": [lo, hi], "xlabel": "...", "ylabel": "...", "zlabel": "..."}`。
- 四种 `kind` 与默认参数：
  - `hyperboloid_one`：单叶双曲面 `x²/a² + y²/b² − z²/c² = 1`，默认 a=4, b=2, c=3，z 默认取 `[−c, c]`。
  - `hyperboloid_two`：双叶双曲面 `x²/a² + y²/b² − z²/c² = −1`，默认 a=2, b=3, c=5，z 默认取 `[−2.4c, 2.4c]`；代码按 `|z|max` 截断并同时画两叶，需满足 `|z|max > c`。
  - `elliptic_paraboloid`：椭圆抛物面 `x²/a² + y²/b² = z`，默认 a=5, b=3，x/y 默认取 `[−2a, 2a]`、`[−2b, 2b]`。
  - `hyperbolic_paraboloid`：双曲抛物面（马鞍面）`x²/a² − y²/b² = z`，默认 a=5, b=3，x/y 默认取 `[−1.5a, 1.5a]`、`[−1.5b, 1.5b]`。
- `z_range` 用于双曲面，`x_range` / `y_range` 用于抛物面；不传则按上表默认。
- 曲面按 z 值用 parula 色阶画成彩色细网格（不填充面），不画色标；`xlabel` / `ylabel` / `zlabel` 默认是 `x` / `y` / `z`。
- `demo_data()` 只是默认的单叶双曲面示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

色阶、网格线宽、墙角与网格、视角、`box_aspect`、曲面分辨率在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。
