# 阶段链（编号 ↔ skill ↔ 产出）

> 编排的唯一权威是 `lib/web/server.py` 的 `STAGES` 字面量。
> `lib/web/stage_catalog.py` 通过 AST 读取它，派生前端常量、离线裁决顺序与完整阶段表的顺序、编号。
> 各阶段的职责和额外产物说明仍由维护者编写；每阶段该读哪些 docs 见 `CLAUDE.md` 的阶段读取表。

为什么这张表不在 `CLAUDE.md`/`AGENTS.md` 里：
`CLAUDE.md` 与 `AGENTS.md` 的全文哈希是各阶段「做法要求」指纹的一部分
（`lib/web/server.py:_input_split` 的 `ins` 列表）。加一个阶段、改一次编号就会把
每一个阶段标成 `done(stale-instr)`（面板顶部一条黄条 + 阶段上的提示）——
这些标记对"文献定向怎么读题""编码怎么算"毫无信息量，纯属噪音。
账本放在被哈希的文件之外，改链就不产生 stale 标记；真改 SKILL/规范才照旧触发。
（`docs/` 下的文件只有被 `_input_split` 点名的才进指纹，本文件不在其中。）

| # | Skill | 作用 | 产出 |
|---|---|---|---|
| ⓪ | 0Intake-readproblem | 读题：把上传的整个文件夹读一遍（题面+附件+数据），产出"我读到了什么"，**跑完停下等人确认**（确认页＝左内嵌原 PDF / 右渲染后的题面／可改＋更正说明） | INTAKE_REPORT.md / INTAKE.json |
| 0 | 0Start-mathmodel | 问偏好→plan/todo（链外入口，不在 `STAGES` 里） | plan.md / todo.md |
| 1 | 1Literature-orientation | 文献定向+机理基线（WebSearch） | LITERATURE_DIRECTION.md |
| 2 | 2Modeling-design | 赛题分析+建模设计（三要素+代码契约+创新台账+方法事实清单） | ANALYSIS_MODELING_REPORT.md, INNOVATION_LEDGER.json, METHODS.json |
| 3 | 3Modeling-review-gate | 建模评审门禁（数学/题意/机理/数据设计/创新，独立子 agent 五查；含**设计数学与证明义务**，设计数学错回 ②） | MODELING_REVIEW_REPORT.md |
| 4 | 4Coding-and-computation | 实现/计算/图/溯源 + 创新 baseline/intervention 复算 + 中心公式/规则的实现契约与自检证据 + 方法实现差异 + 本题产物语义契约 | code/, RESULTS_REPORT.md, IMPLEMENTATION_CONTRACT.json, IMPLEMENTATION_EVIDENCE.json, IMPLEMENTATION_NOTES.json, PROBLEM_CONTRACT.json, INNOVATION_MEASUREMENT.json |
| 5 | 5Result-credibility-audit | **先做实现保真**（代码实现 == 建模报告中心公式/规则，独立复推）+ **结果层数学一致性**（恒等/边界/端点/数值上界/逐 split 拟合量）+ 数据与结果可信度审计（防小样本高 AUC/泄漏/口径 + 创新增量复核）+ 坐标/事件/交付/物理契约核对 | RESULT_AUDIT_REPORT.md, IMPLEMENTATION_AUDIT.json, INNOVATION_AUDIT.json |
| 6 | 6Robustness | 稳健性/敏感性（扰动/boot/留组/口径 + 核心创新稳健性）+ 收尾 C/D 窄审与数据冻结 | ROBUSTNESS_REPORT.md, INNOVATION_ROBUSTNESS.json, DATA_FREEZE.json |
| 7 | 7Route-diagram | 技术路线图（**必出图 1 分析流程图**）+ 按需示意图（含第五类 3D 物理立体/剖切，`fig_geometry_3d`）+ 方法清单合并与唯一机理决策 | DRAWIO_REPORT.md, METHOD_INVENTORY.json, MECHANISM_DECISIONS.json |
| 8 | 8Figure-gate | 绘图门禁（⑦ 之后图就全了 —— 机械地板 `visualization audit` + 查机器看不见的选型/可读性；**只判不改**，FAIL→回 7） | FIGURE_REVIEW_REPORT.md |
| 9 | 9Paper-writing | 按角色计划（`roles.json` + `paper/structure.json`）分节撰写论文（模板+图与排版风格参考）+ 收尾交付层（提交清单/末页清单表/运行说明/AI工具使用详情） | paper/（含 paper-structure.tex / structure.json；APMCM 另含由 code/**/*.py 生成的 code-listings.tex）、SUBMISSION_MANIFEST.json、INNOVATION_PAPER.json、运行说明.md、AI工具使用详情.pdf |
| 10 | 10Math-proof-gate | 论文论证门禁（b 证明审计 + c 论文一致性；只判论文侧、只回 ⑨；设计数学由 ③、实现/结果由 ⑤ 认证；禁仿真代证明；不重做上游审计） | MATH_PROOF_REPORT.md |
| 11 | 11Cross-question-check | 跨问一致性审查 | CROSS_QUESTION_REVIEW.md |
| 12 | 12Rubric-final | 评分标终审（中文四份评委视角评分标；英文模板用 rubric_en；先证伪再报；轻微项只给成本估计不返修）+ **成稿硬错误扫描**（文本质量/结构/图表引用/数值一致/数学论证措辞/参考文献真实性）+ **交付内容组预检**（清单/末页表/声明文件/物理三维 QA，从 ⑮ 前移） | RUBRIC_REVIEW.md |
| 13 | 13Repair-by-rubric-verdict | 按评分判词论文侧定点返修（措辞/摘要/结论表述；不属实的记 not_reproduced 不改稿） | FIX_REPORT.md |
| 14 | 14Layout-and-format | 排版与版式验收（独占 `paper/_base/` 导言区；行距/页边距/篇幅/编译/逐页视觉；对账修补 ⑨ 首产的提交清单与末页清单表） | paper/ 版式 + FORMAT_REPORT.md |
| 15 | 15Verification | 验收（终件确认：终件与 ⑫ 认证稿一致/编译/页数模板/PDF 视觉/图件副本与附录 PDF 的提交包完整性；骨架/台账/清单内容组已前移到 ⑫，机械地板只回 ⑭，内容抽查漏检按原路由/人工确认） | VERIFY_REPORT.md |
| 16 | 16Web-demo | 交互式 Demo | DEMO_REPORT.md |

## 阶段元数据同步

在项目根目录使用配置中的 Python 执行：

```bash
python lib/web/stage_catalog.py --check
python lib/web/stage_catalog.py --write
```

`--check` 只读检查；`--write` 只更新发生漂移的受管内容。阶段源不可读、结构未知、身份重复，
或文档缺少新阶段的职责行时明确失败，不沿用另一份静态顺序。

- `lib/web/healthcheck.py` 的 `workflow` 与 `lib/web/check_verdict.py` 的离线 `FALLBACK_ORDER`
  直接读取同一份阶段元数据，无需手填顺序。
- 前端 `STAGE_ORDER` / `STAGE_NAME` / `STAGE_GATE` 保留单行常量格式，由同步命令生成。
  UI 显示别名由 `stage_catalog` 的展示规则维护，不改变运行阶段字典。
- 同步命令整理 `README.md`、本表及 `skills/0Start-mathmodel/SKILL.md` 的完整阶段表与示例。
  它按 skill 身份保留职责、额外产物和其余正文；新增阶段须先补齐这些人工说明。
- `CLAUDE.md` 的阶段读取表是部分阶段的职责映射，行序不表示运行顺序。
  工具只校验其中的编号、id、skill 与重复项，不重排、不补写；`AGENTS.md` 也保持只读。

## 改链时要维护的职责

1. 在 `lib/web/server.py` 的 `STAGES` 修改阶段身份、顺序或门禁声明，每个条目**显式**写 `gate`。
   补齐文档职责行后运行元数据同步与检查。
2. 核对 `lib/web/server.py` 的 `ARTIFACTS` 与 `_default_repair_target`。
   产物归属影响镜像、回退暂存和接管，门禁 `FAIL->x` 必须与默认返修路由一致。
3. 补齐 `skills/<新 skill>/SKILL.md`：frontmatter `name` 等于目录名、声明 `allowed-tools`、引用
   `_references/stage_discipline.md`；同步 `skills/skills.sh.json` 的技能索引。
4. 按职责核对条件语义表：`lib/web/content_quality.py` 的 `REQUIRED`、
   `lib/web/server.py` 的 `_MANUAL_CHECK_FOR`、`_CONTENT_SIDE_STAGES` / `_CONTENT_JUDGE_STAGES` /
   `_polisher_owners` / `_FIX_HANDOFF_JUDGES`、`lib/delivery/checks.py` 的 `LATE_ITEMS` 与
   `lib/delivery/core.py` 的 `FIXED_SOURCES`。这些语义不由阶段元数据推断。
5. 核对开屏页的阶段数量、`GUARDRAILS`、`docs/CONTENT_QUALITY.md` 的阶段责任表、
   `docs/PUBLICATION.md` 与 `skills/_references/internal_leak_words.md` 的职责引用。
   新增 lib 模块时同步 `healthcheck.py` 的 `py_compile` 清单。
6. 保留 `test_content_quality`、`test_defect_fixtures`、`test_check_verdict` 与 `test_intake` 的
   阶段及行为守卫；只有有意改变编排时才更新对应期望，不删除暂停、续跑、披露、认证和旧契约回归。

指纹与别名：`_input_split` 里新阶段自己的 `skills/<skill>` 目录**自动**进 instructions；共享的
`_references` 与 `lib/*` 依赖要按 `_REFERENCE_USERS` / `_LIB_INSTRUCTION_USERS` **显式**加
（漏了 = 改那些共享文件不会让它标 stale）。`_target_index` / `_resolve_stage_id` 共用**同一张别名表**（`_stage_aliases`：skill 名从
`STAGES` 自动派生，少量历史别名在 `_LEGACY_STAGE_ALIASES` 手维护）；加阶段不用改这两个函数。

## 改目录布局时要同步的地方

阶段 agent 的做事依据就是 skill 里写着的那些命令（`python lib/web/check_skeleton.py`、
`python -m lib.publication check`）—— 这些字符串没有类型检查，漏改一处，
全套单测照样绿（测试自己会把 `lib/web` 加进 `sys.path`），要到那个阶段真跑起来才炸。

⇒ `regression/test_lib_layout.py` 是这件事的哨兵：它扫全部 skill/文档/配置，断言
「点名的路径真的存在」「没人按旧的扁平位置写」「`-m` 调用的包都有 `__main__.py`」，
并自带一条对照组（种一条旧式引用进去，检查器必须红 —— 防它变成恒真的摆设）。
搬动 `lib/` 下的任何东西、或往 skill 里新写一条命令之后，跑它就够了。

### ⓪ 读题的两条地基（改上传/确认前先读）

- **agent 绝不能在阶段内搬文件**：`run_stage` 入口与收尾各取一次 `_source_digest()`
  （= `request/` + `data/` 的内容哈希），不等就判 `unverified` 硬挂。⇒ AI 只提案
  （`reports/INTAKE.json`），搬文件由服务端在链外做（`/api/decision` 的 `confirm`）。
- 确认时的搬运会让下一次 ▶ 触发换题轮转：`_prepare_workspace` 会把 `reports/` 整份
  搬进 `cache/`（`RELS` 见 `lib/web/server.py`）⇒ 读题产物另存一份在 `runtime/quality/intake/`
  （轮转搬不走），intake 短路时幂等恢复；① 还会拿到一条指向那份快照的 seed hint。

> **别给阶段重新编号**：⓪ 是插在链首的读题，①…⑯ 的编号固定。重排编号会牵连全仓
> 上千处引用（`13Repair-by-rubric-verdict` 这类名字本身就是编号）。
