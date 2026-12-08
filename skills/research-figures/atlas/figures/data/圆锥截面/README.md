# D91 · 圆锥截面（`conic_section_3d`）

**类型**：section type -> projected double cone + cutting plane
**用途**：用二维投影画双圆锥与斜截面的几何示意，强调截面曲线（椭圆）
**不适用**：需要真实三维渲染或精确解析曲线方程时；纯数据分布图
**退路**：schematic_generic

## 数据契约

- 必需字段：section
- `draw(ax, data)`：`data` 是 `{"section": "ellipse"}`；可选 `"ellipse"` / `"parabola"` / `"hyperbola"`，默认 `"ellipse"`。`ax` 由调用方创建，函数负责关闭坐标轴并按等比例设置显示范围。
- `ellipse` 是调好的示例；`parabola` / `hyperbola` 只保证能画出来，不保证构图与标注位置最优。
- `demo_data()` 只是合成示例。

## 文件

| 文件 | 作用 |
|---|---|
| `figure.py` | 本图绘制代码 + 本图 STYLE |
| `manifest.json` | 机器可读契约 |
| `example.png` | 当前示例 |

## 调样式

颜色、画布、线宽、虚线节距、视角、锥体尺寸、截面倾角与位置都在 `figure.py` 的 `STYLE` 里；字体/字号共用 `styles/typography.json` 的 `zh` 档。

- 换视角：改 `STYLE["view"]` 的 `elev_deg` / `azim_deg`。
- 移动截面：改 `STYLE["sections"]["ellipse"]` 的 `slope`（斜面陡度，越大截面越大）与 `z0`（截面在轴上的高度）。
- 改截面方向：改 `STYLE["section_dir_deg"]`。
- 平行四边形斜面的留白：改 `STYLE["plane_pad"]`。
