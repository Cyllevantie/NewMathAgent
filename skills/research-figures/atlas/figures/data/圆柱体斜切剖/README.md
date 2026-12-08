# 圆柱体斜切剖

等轴测透明线框画一段被斜平面切开的圆柱：左端椭圆内侧半与母线用虚线，
外侧半与斜切面轮廓用实线，斜切面淡蓝填充，橙色只标注斜切面；
另标轴长与外径两处尺寸。适合看斜面位置与切开后的立体形状。

## 数据

- `R`：圆柱半径
- `L`：轴线长度（左端面中心到斜切面中心）
- `angle`：斜切面相对横截面的倾角（度）
- `labels`：字典，键为 `length` / `diameter` / `cut` / `gen`（轴长、外径、斜切面、可见母线）

`draw(ax, R, L, angle, labels)` 是位置参数签名。`director.render_panels`
会把一个 data 字典按参数名绑定，所以规格里写
`{"R": 1.2, "L": 4.0, "angle": 30, "labels": {...}}` 即可。
旧 recipe `schematic_cylinder` / `cylinder_schematic` 的径向场由 D109 承载；
D102 不画场。需要纯几何示意时直接用 D102 的 data 契约。

## 样式

所有颜色、线宽、字号都在 `figure.py` 的 `STYLE` 里；字体族和字号来自
`styles/typography.json` 的 `zh` 档。

## 运行

`python figure.py` → `example.png`
