# 圆柱体径向场剖切

纵剖圆柱，右侧画端面椭圆，圆柱内部按径向 profile 镜像铺一层连续场，
上方标蒸发/传质边界，下方标长度，右侧标半径。适合“几何 + 径向场”必须同屏的
机理示意；纯几何用 D102/D103，纯二维场用 D01/D02/D05。

## 数据

- `radius_cm`：圆柱半径（cm）
- `length_cm`：轴向长度（cm）
- `profile`：一维径向序列，从中心线到壁面，至少两个点
- `labels`：字典，键为 `boundary` / `length` / `radius` / `field`
- `cmap`：可选，默认 `Blues`
- `annotate`：是否画边界/尺寸标注，默认 `true`
- `colorbar`：是否加色标，默认 `false`

`draw(ax, data, **kwargs)` 接收一个 data 字典；`labels` 也可通过
`kwargs["labels"]` 覆盖。旧的 `schematic_cylinder` / `cylinder_schematic`
recipe 通过 `data-figures/scripts/atlas_adapter.py` 转到本模板：
`options.radius_cm`、`options.length_cm` 和 `profile` 字段会被搬进 data。

## 样式

颜色、线宽、色阶和字号在 `figure.py` 的 `STYLE` 里；字体族与字号来自
`styles/typography.json` 的 `zh` 档。

## 运行

`python figure.py` → `example.png`
