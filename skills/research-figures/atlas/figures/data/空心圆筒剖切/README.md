# 空心圆筒剖切

等轴测线框画空心圆筒：外筒、内孔与中部开窗，可见边实线、被遮挡边虚线，
不填色；标注长度、外径与壁厚。适合需要看壁厚、内孔与开窗位置，且只要
干净线稿的结构示意。

## 数据

- `R` / `r`：外半径 / 内半径
- `L`：长度
- `w0` / `w1`：开窗沿轴向的起止位置
- `labels`：`length` / `diameter` / `wall` / `core` 四处文字

## 样式

所有颜色、线宽、字号都在 `figure.py` 的 `STYLE` 里；字体族和字号来自
`styles/typography.json` 的 `zh` 档。

## 运行

`python figure.py` → `example.png`
