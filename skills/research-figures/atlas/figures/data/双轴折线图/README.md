# D111 双轴折线图

同一有序 x 上两组不同量纲的折线：左轴一组、右轴一组，各自带标记。
适合收敛曲线、双指标随时间变化、物性随含水率变化等场景。

与 D78 的分工：D78 是“柱 + 线”的混合双轴；本模板两边都是折线。

`left_step` / `right_step` 画阶梯线，`left_fill` / `right_fill` 画填充，
`ls_left` / `ls_right` 改线型；适合“阶梯功率 + 填充面积 + 平滑价格”这类图。

`date_axis=True` 时 `x` 可用 `YYYY-MM-DD` 字符串，`date_format` / `date_fmt` / `date_rotate` 控制输出格式、输入格式与刻度旋转。
