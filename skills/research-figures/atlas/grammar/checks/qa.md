# 检查清单：机器地板 + 目检

> 机器全绿不等于图没问题；生成图必须打开 `example.png` 看一遍。

## 1. 机器检查

```bash
python grammar/checks/check_figure.py --folder figures/data/<图名>
python grammar/checks/check_figure.py --mechanism --render
python grammar/checks/check_composition.py --pair <图A> <图B>
python grammar/checks/check_composition.py --layouts
python grammar/checks/check_composition.py --plan <plan.json>
python grammar/checks/check_composition.py --all-recipes
python tools/check_catalog.py
python tools/check_taxonomy.py
python tools/render_all.py
```

`check_figure.py` 查：

- 四个文件是否齐全（figure.py / manifest.json / README.md / example.png）；
- `figure.py` 是否有 STYLE、INDEX/NAME 是否与 manifest 一致；
- 是否用 jet/rainbow/hsv；
- 是否 `bbox_inches='tight'`（告警）；
- `style_pack` 是否存在；
- 渲染图是否几乎全白、内容包围盒是否过小、是否贴边、是否近乎单色。

## 2. 目检：选型

- [ ] 二维场用场图/等高线，不是只有折线；
- [ ] 有阈值/前沿的场用了等高线或带判据线的热图；
- [ ] 配对数据保留配对结构，不是两组独立柱；
- [ ] 有真实区间才画区间；没有就写“无区间”；
- [ ] 二分类有真实标签才画 ROC；
- [ ] 第三维真有变量才用 3D；3D 配了二维投影；
- [ ] 没有 3D 柱/3D 饼/瀑布替代曲面。

## 3. 目检：读得清

- [ ] 图例不压曲线；文字不压文字；轴标签没有被裁；
- [ ] 字号 ≥ 模板下限（中文 7.5/7 pt，英文 6 pt）；
- [ ] 信息密度：有效绘图区占画布大部分，没有“一大片空白只用上很小一块”；
- [ ] 灰度打印下 ≥5 条序列仍能区分（线型/标记）；
- [ ] 场图不是一片死色；低值平台有 gamma 或改剖面；
- [ ] 色标有量与单位；同图多栏共用范围；
- [ ] 面板短描述/标题对齐，不压数据；3+ 个异质面板按顺序用大写 A/B/C… 角标，2 个对比或同 claim 同字段不加；整图标题和小写 a/b/c 面板字母由 `figure_text_guard` 拦截。

## 4. 目检：说到做到

- [ ] 图里的数值与 results/ 对得上；
- [ ] 图支撑 claim，不是“图很漂亮但证明不了”；
- [ ] 图注写清 n、单位、区间定义、排除规则；
- [ ] 图内没有内部文件名/试算代号；
- [ ] 中文图没有英文解释句；英文图没有中文解释句。

## 5. 目检：叙事与构图

- [ ] 一张图只回答一个问题；
- [ ] 每个面板有不同 role；
- [ ] 面板顺序是论证顺序，不是数据表顺序；
- [ ] 拼版大图有一句叙事条（不写主标题）；
- [ ] 没有重复面板（同一证据换图型再画一遍）；
- [ ] hero 占 40–60%；没有 2×2 等分四宫格抢主次；
- [ ] 4 拼没有场图/热力图/3D/密集网络；有 heavy 就改 3 拼或拆图；
- [ ] 3 拼最多 1 个 heavy，且 heavy 单独占一边；
- [ ] 横带只放 flat（≥1.8）；D53 这类 2.0 的图放横带会留白，优先主图区或 `S2_v`；
- [ ] `views` 的共享变量同向且落在相邻边；转置一张或改上下排；
- [ ] 面板没有大片留白；`contain` 覆盖率 ≥68%，`redraw/stretch` 的比例偏差 ≤1.6。

## 6. 阻断规则（FAIL）

- 图与 claim/正文数值不一致；
- 没有真实区间却画误差棒/CI，或把 SD 叫 CI；
- 没有真实标签却画 ROC/PR/校准；
- 图内出现内部文件名/试算代号；
- 图内出现整图标题或小写 a/b/c 面板字母；3+ 个异质面板缺少大写 A/B/C… 角标；
- 中文模板图内全是英文解释句（或反之）；
- 3D 曲面没有二维投影且遮挡严重；
- 图例压数据/文字互压/轴标签被裁，且不是轻微；
- 来源数据缺失且无法追溯。

以下只记 advisory：面板标题略长、图例位置不是最优但没压数据、色阶不是最理想但语义正确、单张图视觉不够“惊艳”。
