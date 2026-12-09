# 阶段读取表（唯一权威）

> 2026-12 从 `CLAUDE.md` 搬到这里。两条约束同时成立，所以只能落 `docs/`：
>  · ZCode 只装配 `AGENTS.md`，**不读** `CLAUDE.md`（依据：ZCode 源码 usage 指南的「指令与记忆」一节）⇒ 表不能只留在 CLAUDE.md；
>  · 但 `AGENTS.md` 与 `CLAUDE.md` **都进指纹**（`lib/web/server.py` 的 `_input_split` 的 `ins` 列表）
>    ⇒ 表放 AGENTS.md 里的话，加一个阶段就把每个阶段标成 `done(stale-instr)`，面板一片黄条。
> 放 `docs/` 之后：改链不再产生 stale 噪音，真改 SKILL/规范才照旧触发。

**每个阶段只读下表列出的 1–2 份；其余 docs 仅在对应命令报错时按需查。** 各 SKILL 不再重复声明读哪些 docs——需要领域判断时才查 `skills/_references/math_modeling_norms.md` 的对应小节。

| 阶段 | 必读（≤2） | 备注 |
|---|---|---|
| ① literature | norms「模型大分类与选型速查」 | |
| ② analysis | `docs/CONTENT_QUALITY.md`「题意契约」；norms「题型防错速查」 | **必须写 `reports/TASK_CONTRACT.json`** |
| ③ review | `docs/CONTENT_QUALITY.md`「阶段责任 + 问题分类与机器裁决」；norms 评审 Checklist A/B/C | 必查 ID 由驱动注入；**设计数学/证明义务（`design_proof`）在 ③ 判，失败回 ②** |
| ④ code | `python -m lib.result_contract` / `python -m lib.visualization` 的报错即规范 | 环境用 `config/runtime.local.json` 的 python；**必交 `IMPLEMENTATION_CONTRACT.json` / `IMPLEMENTATION_EVIDENCE.json` / `PROBLEM_CONTRACT.json`**，收尾跑 `check_implementation_contract.py --stage code` 与 `python -m lib.problem_contract --stage code` |
| ⑥ robustness | 同上（两个 CLI） | 排在 ⑤ 结果可信度审计之后：便宜的结果可信度审计先筛一遍，不可信就不白跑昂贵的扰动计算 |
| ⑤ audit | `docs/CONTENT_QUALITY.md`「实现保真契约」；`docs/PROBLEM_CONTRACT.md`；`python -m lib.result_contract audit` | **先做实现保真**：逐条独立复核 `IMPLEMENTATION_CONTRACT.json`，写 `IMPLEMENTATION_AUDIT.json`；**再做结果层数学一致性**（恒等/边界/端点/数值上界/逐 split 拟合量，`result_proof`）；不采信 ④ 的自检；收尾跑 `check_implementation_contract.py --stage audit` 与 `python -m lib.problem_contract --stage audit` |
| ⑦ drawio | `docs/VISUALIZATION.md`；`docs/GEOMETRY.md`；`docs/PROBLEM_CONTRACT.md` | 收尾跑 `python -m lib.problem_contract --stage drawio`（图字段/轴/空间剖面/可加量百分比） |
| ⑨ write（9Paper-writing） | `docs/PUBLICATION.md`；`docs/VISUALIZATION.md`；`docs/PAPER_ROLES.md`；`docs/PROBLEM_CONTRACT.md`；英文模板另读 `skills/9Paper-writing/references/english-writing.md` | 篇幅预算读 `paper/structure.json.publication`（CUMCM 30 页；英文 APMCM/MCM 25 页口径不同）；**写 `sections/`、`blocks/` 与结构生成物 `paper-structure.tex`，不碰 `paper/_base/`、`paper/base/` 与 `main.tex` 稳定外壳**；步骤 2.5 先跑 `lib.paper_structure assemble`；英文稿先 `lib.paper_content scaffold/terms`、计划改 final；收尾跑 `python -m lib.problem_contract --stage write`；产出提交清单 `reports/SUBMISSION_MANIFEST.json` 与正文末页清单表、运行说明.md、AI工具使用详情.pdf（英文模板按 `submission` profile，不套 CUMCM 四件套） |
| ⑭ format（14Layout-and-format） | 模板层即规范（中文 `paper/_base/*.tex`、英文 `paper/base/*.tex` 的注释）；`docs/PUBLICATION.md`；`docs/VISUALIZATION.md` | **独占排版层（`paper/_base/` 或 `paper/base/` 与 `main.tex` 稳定外壳）**；`paper/paper-structure.tex` 归 ⑨，只读；对账并修补 ⑨ 首产的提交清单与末页清单表（塞不下/叠印归它）；机器判据 `skills/14Layout-and-format/scripts/measure_layout.py`（英文按 `LAYOUT_PROFILES` 的模板参数与单侧页边距，不套 CUMCM 口径） |
| ⑩ mathproof（10Math-proof-gate） | `docs/CONTENT_QUALITY.md`「最优性与数学论证」；norms「证明-措辞契约」 | **只判论文侧（b 证明 + c 论文一致性），只回 ⑨**：论文方法句/公式/定义/数值上界 vs ⑤ 认证契约/结果 + 论文推导；设计数学由 ③、实现/结果由 ⑤ 认证；认证缺失/过期由机械前置回 audit/code |
| ⑪ cross（11Cross-question-check） | `docs/CONTENT_QUALITY.md`；`docs/PROBLEM_CONTRACT.md`；norms 评审 Checklist | 收尾跑 `python -m lib.problem_contract --stage cross`（跨问单位/口径/窗口/坐标） |
| ⑮ verify（15Verification） | `docs/PUBLICATION.md`（CLI）；`docs/VISUALIZATION.md`（CLI） | **终件确认**：终件与 ⑨/⑩/⑪ 认证稿一致/编译/页数模板/PDF 视觉/图件副本与附录 PDF 的提交包完整性；内容审查已前移到 ③/⑤/⑥/⑧/⑨/⑩/⑪。必查 ID 由驱动注入；机械地板只回 ⑭，内容抽查漏检按原路由/人工确认 |
| ⑫ rubric（12Rubric-final） | CUMCM 先读 `skills/12Rubric-final/references/precedence.md`，再按子 agent 分读 `rubric_trace.md` / `rubric_redline.md` / `rubric_official.md` 的写作维度；英文模板直接读 `references/rubric_en.md`（不套 R1–R17） | **成稿风味门禁**：只读 ③/⑤/⑥/⑩/⑪ 的最终裁决并信任，不重做模型/结果/证据/结构审计；只判 AI 痕迹、论文呈现、论文侧合规红线。必查 ID 由驱动注入；判词带 `tier`；每条先证伪再报。论文侧 `claim` 交 ⑬，`presentation` 延后给 ⑭；需要生产阶段的问题只记「前序门禁漏检」并交人，**不回退生产阶段** |
| ⑬ fix（13Repair-by-rubric-verdict） | 驱动注入的【本轮交接单】：⑪ `CROSS_QUESTION_REVIEW.md` / ⑫ `RUBRIC_REVIEW.md` / ⑮ `VERIFY_REPORT.md` 中**交出判词的那一份**；`skills/_references/stage_discipline.md` 第五节 | **只改论文侧**；按交接单点名的 id 逐条复核属实；主观第一人称按论文语言（中文「本文」，英文 this paper/we）；页数读 `paper/structure.json.publication` |

## 谁读这张表

- **阶段 agent**：每个阶段只读这里列出的 1–2 份；其余 docs 仅在对应命令报错时按需查。
- **驱动**：`prompt_for()` 的注入句点名 `AGENTS.md` 与本文件（`lib/web/server.py` 里那句「先读取工作区根 …」）。
- **校验**：`lib/web/stage_documents.py` 的 `validate_reading_map()` 逐行核这张表与 `STAGES` 一致；
  任何一行对不上都抛 `StageDocumentError`（表搬走但校验器没跟着改，就是最难查的一种不一致）。
