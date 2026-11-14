# 图型家族

共 142 个图型。家族按“视觉主形”分，用于先选族、再选型；视觉重量和拼接角色用于决定单图/叠加/拼接。

| 家族 | key | 数量 | 用途 |
|---|---|---|---|
| 线点趋势 | `line` | 26 | 连续或有序坐标上的线、点、散点与曲线：趋势、拟合、ROC、ECDF、剖面族。 |
| 分布 | `distribution` | 19 | 一组数值的分布与区间：箱线、小提琴、云雨、直方图、KDE、山脊、哑铃。 |
| 类别比较 | `category` | 23 | 离散类别之间的大小、构成与排序：柱、条形、堆叠、点区间、龙卷风、瀑布。 |
| 矩阵相关 | `matrix` | 14 | 二维网格与多特征关系：热图、相关矩阵、散点矩阵、气泡矩阵、SHAP、Mantel。 |
| 场与三维 | `field3d` | 14 | 连续空间与三维体：场热力、等高线、流线、相图、3D 曲面、3D 柱。 |
| 圆周与网络 | `circular` | 8 | 环、极坐标与节点连线：环形条形、环形热图、和弦、环形树、弧形/环形网络。 |
| 机理与几何 | `mechanism` | 38 | 物理受力/运动示意、实体关系、圆柱剖切、圆锥曲线/截面、3D 二次曲面。 |

## 线点趋势 · `line`（26）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D21 | 预测-观测边缘图 | medium | main | stitch | - |
| D95 | 注释折线图 | medium | both | atomic | - |
| D111 | 双轴折线图 | medium | both | atomic | 2–8 |
| D112 | 阶段划分时序图 | medium | both | atomic | 2–8 |
| D122 | 四象限分组散点 | medium | both | atomic | 4–12 |
| D132 | 上下限轨迹图 | medium | both | atomic | 3–8 |
| D134 | 多面板时序总装图 | medium | both | atomic | 4–16 |
| D139 | 单因素敏感性小倍图 | medium | both | atomic | 4–16 |
| D03 | 场剖面瀑布 | light | both | atomic | 2–8 |
| D05 | 多时刻剖面族 | light | both | atomic | 2–8 |
| D06 | 分面小倍图 | light | both | stitch | 2–12 |
| D22 | ROC 曲线 | light | support | atomic | - |
| D27 | 相轨迹 | light | both | atomic | - |
| D28 | 收敛曲线 | light | support | atomic | - |
| D29 | 事件时间轴 | light | support | atomic | 2–10 |
| D30 | CV ROC + 波动带 | light | support | atomic | - |
| D38 | 经验累计分布 | light | support | atomic | - |
| D40 | 残差图 | light | support | atomic | - |
| D44 | 火山图 | light | support | atomic | - |
| D47 | 主图 + 残差条带 | light | both | stitch | - |
| D48 | STL 分解图 | light | both | stitch | - |
| D49 | 回归散点图 | light | support | overlay | - |
| D62 | 剖面曲线 + 背景柱 | light | support | overlay | - |
| D65 | 密度散点 + 拟合线 | light | support | overlay | - |
| D69 | 多序列折线图 | light | support | atomic | 2–8 |
| D70 | 均值点图 | light | support | atomic | - |

## 分布 · `distribution`（19）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D07 | 配对云雨 | medium | both | atomic | 2–2 |
| D10 | 分组云雨 | medium | both | atomic | 2–10 |
| D11 | 场分组云雨 | medium | support | atomic | 2–10 |
| D13 | 场分窗半小提琴 | medium | support | atomic | 2–10 |
| D35 | 分布总装图 | medium | standalone | stitch | 2–6 |
| D36 | 全小提琴 | medium | support | atomic | 2–8 |
| D37 | 叠加直方图 | medium | support | atomic | 2–5 |
| D39 | 山脊线 | medium | support | atomic | 2–8 |
| D52 | 雨云图 | medium | both | atomic | 2–6 |
| D55 | 配对半小提琴组图 | medium | main | stitch | 2–6 |
| D59 | 分组配对云雨图 | medium | both | atomic | 2–8 |
| D137 | 分组散点均值图 | medium | both | atomic | 3–10 |
| D08 | 配对哑铃 | light | support | atomic | 2–12 |
| D09 | 分组箱线 | light | both | atomic | 2–12 |
| D12 | 背靠背半小提琴 | light | support | atomic | 2–8 |
| D53 | 箱线均值折线图 | light | support | overlay | 3–12 |
| D54 | 直方图 + 密度曲线 | light | support | overlay | - |
| D58 | 双分布直方图 + KDE 对比 | light | support | overlay | - |
| D138 | 分类分组散点图 | light | both | atomic | 4–12 |

## 类别比较 · `category`（23）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D72 | 带数值标签的条形图 | medium | both | atomic | 3–30 |
| D78 | 双轴柱线组合图 | medium | both | overlay | 3–16 |
| D121 | 时频占用图 | medium | both | atomic | 4–12 |
| D123 | 时间分解条形图 | medium | both | atomic | 4–12 |
| D127 | 调度甘特图 | medium | both | atomic | 4–12 |
| D136 | 双甘特对比 | medium | both | atomic | 6–14 |
| D140 | 分面柱状图 | medium | both | atomic | 4–12 |
| D142 | 正负堆叠柱图 | medium | both | atomic | 4–12 |
| D14 | 点区间图 | light | support | atomic | 2–15 |
| D15 | 抽样柱 | light | support | atomic | 2–8 |
| D16 | 分组柱 | light | support | atomic | 2–12 |
| D17 | 堆叠组成 | light | support | atomic | 2–8 |
| D45 | 贡献瀑布 | light | support | atomic | 2–10 |
| D46 | 敏感性龙卷风 | light | support | atomic | 2–12 |
| D51 | 水平堆积条形图 | light | support | atomic | 2–10 |
| D56 | 多系列水平堆叠条形图 | light | support | atomic | 2–10 |
| D63 | 多面板点区间图 | light | support | stitch | 2–8 |
| D68 | 敏感性点图小倍图 | light | support | stitch | 2–8 |
| D71 | 敏感性点图 | light | support | atomic | 2–12 |
| D128 | 前后对比条形图 | light | both | atomic | 4–10 |
| D133 | 时间片条带图 | light | both | atomic | 3–8 |
| D141 | 横向数值条形图 | light | both | atomic | 4–12 |
| D143 | 网格占用图 | light | both | atomic | 4–16 |

## 矩阵相关 · `matrix`（14）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D61 | 多分类 SHAP 组合 | heavy | main | stitch | 3–30 |
| D77 | 热图 + 侧条形图 | heavy | main | stitch | 4–45 |
| D79 | 相关矩阵 + Mantel 连线 | heavy | main | atomic | 4–25 |
| D135 | 双热图对比 | heavy | both | atomic | 4–10 |
| D18 | 带数字矩阵热力图 | medium | main | atomic | 2–20 |
| D19 | 相关矩阵 | medium | both | atomic | 2–12 |
| D20 | 散点矩阵 | medium | main | atomic | 4–8 |
| D31 | SHAP 组合图 | medium | main | stitch | 3–15 |
| D34 | 相关矩阵 + 半边小提琴 | medium | both | atomic | 2–10 |
| D43 | 行列点阵 | medium | main | atomic | 3–12 |
| D50 | 下三角相关矩阵 | medium | both | atomic | 3–10 |
| D57 | SHAP 蜂群图 | medium | both | atomic | 3–12 |
| D60 | 小型散点矩阵 | medium | standalone | stitch | 2–4 |
| D64 | 气泡矩阵图 | medium | both | atomic | 4–60 |

## 场与三维 · `field3d`（14）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D01 | 场热力图 | heavy | main | atomic | - |
| D02 | 场等高线 | heavy | main | atomic | - |
| D04 | 动域物理场 | heavy | main | atomic | - |
| D25 | 3D 响应面 | heavy | main | atomic | - |
| D26 | 3D 曲面 + 投影 | heavy | main | stitch | - |
| D41 | 流线场 | heavy | main | atomic | - |
| D66 | 场图 + 前沿曲线 | heavy | main | overlay | - |
| D67 | 相图 + 时间轨迹 | heavy | main | overlay | - |
| D73 | 3D 柱状矩阵 | heavy | main | atomic | 4–24 |
| D75 | 3D 分组柱图 | heavy | main | atomic | 4–30 |
| D96 | 3D 瀑布剖面 | heavy | main | atomic | 4–10 |
| D97 | 二维密度等高线 | medium | main | atomic | - |
| D113 | 截面场云图 | medium | both | atomic | 2–6 |
| D144 | 全场局部放大图 | medium | both | atomic | 4–16 |

## 圆周与网络 · `circular`（8）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D32 | 和弦图 | heavy | standalone | atomic | 8–30 |
| D33 | 环形热图 | heavy | standalone | atomic | 8–40 |
| D76 | 环形树 + 注释环 | heavy | main | atomic | 20–120 |
| D23 | Taylor 图 | medium | main | atomic | - |
| D74 | 环形条形图 | medium | main | atomic | 10–45 |
| D80 | 弧形网络图 | medium | main | atomic | 6–30 |
| D81 | 环形网络图 | medium | main | atomic | 6–30 |
| D24 | 雷达图 | light | support | atomic | 3–8 |

## 机理与几何 · `mechanism`（38）

| 索引 | 名称 | 重量 | 拼接角色 | 组合 | 标签数 |
|---|---|---|---|---|---|
| D94 | 3D 二次曲面 | heavy | main | atomic | - |
| D98 | 透明线框结构图 | medium | both | atomic | 2–8 |
| D100 | 等轴测线框结构图 | medium | both | atomic | 2–8 |
| D101 | 渐变蓝结构图 | medium | main | atomic | 2–4 |
| D102 | 圆柱体斜切剖 | medium | both | atomic | 2–8 |
| D103 | 空心圆筒剖切 | medium | both | atomic | 2–8 |
| D104 | 球体四分之一剖切 | medium | both | atomic | 2–8 |
| D105 | 半球壳剖切 | medium | both | atomic | 2–8 |
| D106 | 圆环体四分之一剖切 | medium | both | atomic | 2–8 |
| D109 | 圆柱体径向场剖切 | medium | both | atomic | 2–8 |
| D110 | 径向离散双联图 | medium | standalone | stitch | 2–10 |
| D114 | 圆柱径向传递双联图 | medium | both | atomic | 2–12 |
| D115 | 区域交叠图 | medium | both | atomic | 4–12 |
| D116 | 覆盖布局图 | medium | both | atomic | 3–14 |
| D117 | 扇形区间图 | medium | both | atomic | 4–10 |
| D118 | 路径规划图 | medium | both | atomic | 4–12 |
| D119 | 几何构造图 | medium | both | atomic | 3–10 |
| D125 | 分步流程示意图 | medium | standalone | atomic | 6–12 |
| D129 | 轴测几何草图 | medium | both | atomic | 4–10 |
| D42 | 实体关系示意图 | light | support | atomic | 2–10 |
| D82 | 斜面受力图 | light | support | atomic | 2–8 |
| D83 | 水平受力图 | light | support | atomic | 2–6 |
| D84 | 滑轮组 | light | support | atomic | 2–4 |
| D85 | 连接体 | light | support | atomic | 2–4 |
| D86 | 弹簧振子 | light | support | atomic | 2–4 |
| D87 | 小车轨道 | light | support | atomic | 1–3 |
| D88 | 受力分析图 | light | support | atomic | 2–8 |
| D89 | 悬挂平衡 | light | support | atomic | 2–6 |
| D90 | 圆锥曲线 | light | support | stitch | 3–9 |
| D91 | 圆锥截面 | light | support | atomic | 1–3 |
| D92 | 极坐标图 | light | support | atomic | - |
| D93 | 滚轮轨迹图 | light | support | atomic | 2–4 |
| D99 | 2D 剖切结构图 | light | support | atomic | 2–6 |
| D107 | 收敛-扩张喷管剖面 | light | support | atomic | 2–6 |
| D108 | 同心多层圆筒截面 | light | support | atomic | 2–6 |
| D130 | 圆截面控制体图 | light | both | atomic | 2–8 |
| D131 | 半径展开有限体积图 | light | both | atomic | 2–8 |
| D145 | 图论计数图 | light | support | atomic | 4–16 |

