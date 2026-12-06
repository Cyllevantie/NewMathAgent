# 必须产出、裁决侧车与优化队列

## 必须产出

在当前工作目录的 `reports/` 下创建/更新 `FIGURE_REVIEW_REPORT.md`：

```markdown
# 绘图门禁报告

## 结论
PASS / FAIL（与 .verdict.json 的 status 一致）

## 机械地板
（`python -m lib.visualization audit` 与 `python skills/research-figures/director/gate.py .` 的原样输出或逐条摘录；legacy 工作区注明「无 CLAIMS/figure_map，director gate 跳过」）

## 逐张复核
| 图 | 选型 | 读得清 | 不超载 | 与 claim 一致 | 结论 |
|---|---|---|---|---|---|

## 未解决项
| id | figure_id | 严重度 | category | 证据 | 修法 | 复验 |
|---|---|---|---|---|---|---|

## 未打回但可优化（同步写入 reports/FIGURE_POLISH_QUEUE.json）
| figure_id | 现象 | 修法 | 复验 |
|---|---|---|---|
```

Web 裁决侧车：另写 `reports/FIGURE_REVIEW_REPORT.verdict.json`（v2）。结构与通道纪律
**照 `../3Modeling-review-gate/SKILL.md` 的侧车小节写** —— 那里把「`issues` 拦链、`advisories` 不拦链」
讲得最细，别自己发明格式。要点：

- `status`：`PASS` / `FAIL`；`target`：`"drawio"`。你在复核中发现的 spec/claim/
  statistics/bundle/lock 数据问题**不判 FAIL、不路由**：写
  `reports/KNOWN_DATA_ISSUES.json`，严重时该图 `withheld`。机械地板报出的
  `[lock:data]` 由驱动挂起，不作为⑦的作图返修。
- 每条**图面** issue 必须带 `figure_id`（`figures/manifest.json` 的键）、
  `category: "diagram"`、`severity`、`evidence`（具体到哪张图的哪个位置，例如
  “右侧 55% 空白”“图例压住 3 条曲线”）、`fix`（⑦ 能执行的动作：重画/换图型/改 loc/
  拆面板/裁 xlim）、`recheck`。
  **没有 `figure_id` 的图面 issue 不算可执行回执** —— ⑦ 无法判断该动哪张图，只能全量重渲。
- 报告末尾裁决行与 JSON `status` 必须一致；不一致一律判 `verdict_conflict`、整条不放行。
- 本阶段不在 `content_quality.REQUIRED` 里，所以 `enforce()` 不校验你的裁决结构。自己把住：
  塞进 `issues` 的必须是真能让 ⑦ 动手的东西；数据问题只记 `KNOWN_DATA_ISSUES`，
  别把"我觉得这张图不够好看"写成硬伤。

### 未打回但可优化的项：写 `FIGURE_POLISH_QUEUE.json`

使用局部 schema 1；写后运行 `python -m lib.visualization.polish_queue --root .`，修正本阶段队列的结构或引用问题。校验不触发重跑、不执行修改，也不赋予 `severity=soft` 自动放行效力；G13 保持现行裁决通道。

有些问题不值得为它把整个 ⑦ 打回（比如“右侧留白偏多”“色标少了一档”“图例可以再靠左”），
但 ⑦ 下次跑的时候应该顺手改。把它们写进 `reports/FIGURE_POLISH_QUEUE.json`：

```json
{
  "schema_version": 1,
  "generated_by": "8Figure-gate",
  "figures": {
    "q3_dryfront": [
      {"id": "POLISH-q3_dryfront-1", "severity": "soft", "category": "diagram",
       "evidence": "右侧约 55% 空白，色标只用了 3 档",
       "fix": "改半栏或裁 xlim；按 quantity 取 gamma 拉开低端",
       "recheck": "打开 PNG，确认信息密度和色阶档数"}
    ]
  }
}
```

- 只有**不影响 claim 成立**的版面/可读性问题进这个队列；影响结论的进 `issues` 并判 FAIL。
- ⑦ 每次开工先读它：只改 `figures` 里点名的图，改完在 `reports/DRAWIO_REPORT.md`
  写一行“本轮按 polish queue 改了哪些图”；没点名的图保持逐字节不变。
- 队列不会自己触发 ⑦ 重跑（⑧ PASS 后链继续走 ⑨）；它在 ⑦ 下一次因任何原因运行时生效。
