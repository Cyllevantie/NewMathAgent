# 机械地板检查与静态审计

## 两道检查

### 一、机械地板（驱动会自己跑，你不必代劳，但要读结果）

```bash
python -m lib.visualization audit     # 必须 PASS
python -m lib.visualization --root . review-packet --out reports/FIGURE_REVIEW_PACKET.json  # 汇总 PDF/SVG 文本、空图体、设计锁、source_data 极值证据包
python skills/research-figures/data-figures/scripts/figure_lock.py verify --root .   # 数据层契约
python skills/research-figures/director/gate.py .   # CLAIMS / figure_map / panel roles / spec ownership + visual_quality + figure_design 一致性
python skills/research-figures/data-figures/scripts/check_figure_mix.py --root .     # atlas 家族计数 + 吸收记录
python skills/7Route-diagram/scripts/check_figure_plan.py --root . --stage drawio  # 图计划覆盖/body_must/absorbed_by（可选图放置不判错）
python skills/7Route-diagram/scripts/check_mechanism_decisions.py --root . --stage drawio  # ②/④事实→⑦唯一机理决策的覆盖与落地（有 METHODS/INVENTORY 时）
python -m lib.problem_contract --root . --stage figreview  # 图语义：字段绑定/轴标题/空间轴/可加量百分比（契约见 docs/PROBLEM_CONTRACT.md）
python skills/research-figures/diagrams/scripts/check_layout.py figures/fig_roadmap.drawio --flow  # 流程图连通性
python skills/7Route-diagram/scripts/check_renderer.py --root .                       # fig_roadmap 的渲染器留痕
python skills/7Route-diagram/scripts/check_roadmap_design.py --root .  # 是否仍为参考骨架
python skills/research-figures/director/check_visual_repetition.py --map reports/figure_map.json --plan reports/panel_plan.json  # 软统计，不 FAIL
python skills/research-figures/director/check_panel_aspect.py --map reports/figure_map.json --plan reports/panel_plan.json        # 宽高比/稀疏表软提醒（已接入 build_visual_review 与 gate）
```

`review-packet` 会把每张图导出 `PDF/SVG` 的实际文本、最小字号 `min_pdf_pt`、越界文本 `outside_pdf_labels`、空图体标志 `empty_body`、单图设计锁一致性 `design_stale`、`reports/FIGURE_LAYOUT_<id>.json` 遥测以及 `source_data` 数值极值范围集中打包，供你直接与 `CLAIMS.json` / `RESULTS_REPORT.md` 对账（重点核对空图体、最优符号/正负号相反与坐标轴范围一致性）。

驱动在 `_gate_decision` 里对本阶段直接跑这些检查（含 `director/gate.py` 的
**claim 覆盖/面板 role/重复证据/spec 归属/图例·配色·密度·末行居中**、`check_figure_mix.py`
的**重复图/atlas 家族计数**、`check_figure_plan.py` 的
图计划覆盖/`body_must`/`absorbed_by`、`check_layout.py --flow` 的流程图连通性）：
机械检查报问题即判 FAIL。当前版本的侧车若有上游阻塞项，驱动同时保留两类证据并挂起。`director/gate.py` 对**既无 `CLAIMS.json` 又无
`figure_map.json`** 的工作区按 legacy 跳过；两者缺一即硬失败（半张图映射不许过）。

缺成图时按实际缺失项写裁决，图面目检记为未验证。机械检查读驱动结果，权限失败的命令不反复重试。

**数据契约不是 ⑧ 的判据**：`check_spec_claims`（spec/claim/statistics/unit）与
robustness claim 的同步由 **⑤/⑥** 负责；⑧ 只判图。若你在图面复核时自己发现数据层问题，
不判 FAIL、不回 ⑤/④：记入 `reports/KNOWN_DATA_ISSUES.json`。机械地板报出的
`[lock:data]` 表示冻结后输入异常，驱动会挂起等待人工确认。问题严重到影响主 claim 时，
把该图标为 `withheld`（不进论文）；问题轻微时保留图，由 ⑦ 在图上补 `limitation`。
数据问题不影响图面本身时，图照常判；收尾报告必须列出全部 KNOWN_DATA_ISSUES。
`source_data` 表头/`make_figures.py` 硬编码轴题与 spec 不一致，属于 ⑦ 的图面交付问题，
按 `diagram` 处理。
`figure_lock` 的三类输出要分清：

- `[lock:data]`：bundle/source 在锁之后变了 ⇒ **停止使用该证据，驱动挂起等待人工确认**。
  报告中留下受影响的图和原始报错。
- `[lock:contract]`：spec 的 claim/statistics 与 manifest 不一致 ⇒ **回 ⑦** 改 spec。
  manifest 自身被改是 `[lock:data]`，按冻结后输入异常处理。
- `[lock:advisory]`：旧图迁移提示或 caption 数字提示，不拦链。

再跑统一绘图 skill 的静态检查（语言/来源数据/meta 侧车）：

```bash
python skills/research-figures/data-figures/scripts/audit_studio.py --root .
```

它查 `reports/FIGURE_CONTEXT.json` 的模板语言与每张图 `figures/<id>.meta.json` 是否一致、
每个面板的 `figures/source_data/<id>__<panel>.csv` 是否存在、`claim/caption` 有没有内部文件名、
脚本有没有 `cmap=jet/rainbow` 或绕过 `studio.style`，以及 `figure_lock`；
`audit_studio.py` / `check_roadmap_design.py` 还会读渲染后的 PDF/drawio 文字，按
`skills/research-figures/data-figures/assets/language_rules.json` 抓中文模板里的英文说明句。驱动在本阶段的机械
地板里也会跑同一个脚本；它只查静态项，不替代下面的目检。
