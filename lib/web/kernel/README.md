# 内核层（`lib/web/kernel/`）

把「驱动用哪个 CLI 跑阶段」收敛成一层。**这不是可选抽象**：换内核会连带改指令文件、
hook 契约、子 agent 注册方式、成本字段，任何一处漏掉都是静默失效，所以必须有一处是唯一出处。

## 一个内核算什么

只算四个方法（`base.Kernel`）：

| 方法 | 职责 | 不该做的事 |
|---|---|---|
| `find_executable()` | 找可执行文件 | 找不到**不要抛异常**，返回 `None` |
| `prepare(spec)` | spawn 前物化配置（幂等写） | 不要读驱动状态 |
| `build_argv(spec)` | 拼 argv | 不要把判据写进 flag 分支 |
| `parse_line(obj)` | 一行 stdout → `StreamNote` | **不要**改 `sh`、不要判收尾 |

再加两个可选钩子：`late_argv(env)`（要读 env 才算得出的 arg）、`env_overrides(spec)`（环境变量）。

## 状态机在哪

在驱动：`server.py:_absorb_note()`。内核只报 kind，驱动决定
「回合结束时间、result_seen、用量累加」。

为什么：回合结束是看门狗与兜底的**共同起点**。两个内核各写一遍，迟早出现
「claude 认 Stop hook、zcode 认 turn.completed，兜底只认其中一个」——
这种故障表现为「阶段一直 running、每 10 分钟自动延长」，不报错，最难查。

## kind 对照表（两个内核都是这 7 个）

| kind | 含义 | 驱动的动作 |
|---|---|---|
| `main_message` | 主 agent 又说话了 | `turn_end_at = 0`（上一个回合结束作废） |
| `turn_end` | 回合结束 | 记 `turn_end_at`，按 `session_id` 过滤子 agent |
| `result` | 会话终止 | `result_seen = True` + 记用量 |
| `text` | 正文片段 | 追加 `tail`（**不**动计时） |
| `tool` | 一次工具调用 | 记 `🛠` 日志行 |
| `tool_error` | 工具报错 | 记 `✗` 日志行 |
| `usage` | 只带用量/上下文 | 累进 `sh`，供成本计量 |

## 两个内核的差异（写在这里，避免以后再猜）

| 事项 | claude | zcode |
|---|---|---|
| 回合结束 | Stop hook 事件（`--include-hook-events`） | `turn.completed` 独立事件 |
| 等后台任务 | 靠 `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` + 看门狗 | **进程自己等**（`waitForHeadlessSettle`，不设超时） |
| 提前收尾（`_result_exit_ready`） | 允许（回合结束 + 报告落盘） | 只允许 `result_seen` 后（否则会杀掉正在等的子 agent） |
| 模型/推理档 | `--model` / `--effort` / `--settings` | 配置文件（`provider_config.json`） |
| 子 agent 注册 | `--agents`（**只认内联 JSON**） | `.zcode/agents/*.md` frontmatter |
| 美元成本 | `total_cost_usd` | **没有**，按 token × 单价算 |
| 指令文件 | `CLAUDE.md`（注入句点名） | `AGENTS.md`（自动装配，不读 CLAUDE.md） |

## 怎么选

```text
FMA_KERNEL=zcode    # 缺省
FMA_KERNEL=claude   # 回退
```

找不到可执行文件时 `choose(allow_fallback=True)` 会退到另一个可用的，并在驱动日志里写一行
「xxx 未找到，本次回退到 yyy」。**不许静默降级**：产物会因此换一套行为。

## 证据（ZCode 侧）

| 事项 | 位置 |
|---|---|
| argv 全集 | `项目理解/zcode/apps/zcode-cli/docs/usage/02-cli-reference.md` |
| stream-json 信封 | `packages/bootstrap/src/zcode-protocol/session-mapper.ts:325-335` |
| 线上 type 闭集 | 同上 `:1507-1558` |
| `result` 行字段 | `packages/cli/src/prompt-command.ts:397-415` |
| `-p` 自己等后台 | `packages/cli/src/headless-workflow.ts:314-329` |
| 工具事件 payload | `packages/contracts/src/events/session.events.ts:960-1020` |
| 回合完成 payload | 同上 `:682-698` |
| `contextWindow` 可编辑 | `packages/provider/src/config/manual-model-config.ts:11-16` |
| 没有美元成本 | 全仓库 `costUsd/totalCost/cost_usd/total_cost` 命中 **0** |

## 加一个新内核（比如以后的 dsh）

1. 新建 `dsh.py`，继承 `base.Kernel`，实现四个方法；
2. 在 `__init__.py` 的 `KERNELS` 里登记；
3. 在 `regression/` 加一条「argv 有我需要的 flag + 事件能翻成 7 个 kind」的用例；
4. 用 ⓪ intake 真跑一遍再改 `FMA_KERNEL` 缺省值。

## 已知缺口（不藏）

- ZCode 侧**没有在真机跑过**：本机没有 Node 24 + pnpm，源码只读未构建。
- `prepare()` 的配置物化只在「有 `apiKeyEnv` 且环境里有值」时隔离；否则退回用户全局配置并靠日志提醒。
- `FMA_ZCODE_DISALLOWED` / `FMA_ZCODE_WORKFLOW_MODE` 两个逃生口还没在文档里同步（等阶段 2 实测后一起写）。
## 实测记录（2026-12-10，真机）

本机装有 ZCode **桌面版**，它自带一份真的 Agent CLI，因此契约的以下几条从「源码推断」升级为「运行观测」：

| 事项 | 实测结果 |
|---|---|
| CLI 在哪 | `%LOCALAPPDATA%\Programs\ZCode\resources\glm\zcode.cjs`（`node <cjs>` 跑，`--version` = **0.18.3**） |
| ⚠️ 陷阱 | 同目录 `zcode.exe` 是 **246 MB 的 Electron 桌面壳**，拿它当 CLI 跑会静默起 GUI。发现逻辑必须优先 cjs |
| ⚠️ 陷阱 | 它旁边没有 `provider\zcode-builtin.json`；不设 `ZCODE_BUILTIN_PROVIDER_CONFIG_FILE` 时 CLI 直接退出 1：「无法定位 CLI ZCode Built-in Provider Config」 |
| 事件信封 | 与 `session-mapper.ts:325-335` 逐字段一致：`eventId, payload, seq, sessionId, timestamp, traceId, turnId, type` |
| 线上 type | 实测命中 `session.updated`（hook 运行事件落这里，验证了「未映射类型走 catch-all」）、`session.titleUpdated`、`turn.started`、`turn.failed` |
| stdout 有非 JSON 行 | 有：`ZCode Built-in updated revision=52 source=CDN` 与 provider 异常的堆栈。所以流解析必须容忍非 JSON（我们的 worker 一直这么做） |
| 回合失败长什么样 | `turn.failed` 且 `payload.error.message` 带 provider 原文（实测 `[1309][您的GLM Coding Plan套餐已到期…]`） |

**端到端验证到哪一步**：内核的 `_resolve_launcher` / `build_argv` / `parse_line` / builtin 注入全部按真 CLI 跑通；
`turn.failed` 被正确解析成 `KIND_TURN_FAILED` 并带上原文。**唯一没过的是「一次成功回合」** ——
本机 ZCode 账号的 GLM Coding Plan 已到期（provider 侧 1309），换 provider 又受内置配置覆盖，属于账号状态，
不是代码问题。要关掉最后这一格：续订/换可用 provider 后重跑 ⓪ intake。
### 还有一条坑：两个 provider-config env 必须同时给

```text
provider-node/src/runtime-paths.ts:21-30
  ZCODE_BUILTIN_PROVIDER_CONFIG_FILE + ZCODE_PERSONAL_PROVIDER_CONFIG_FILE
  只给一个 ⇒ throw ⇒ CLI 退回真实用户配置 ⇒ 报 Select a model before sending a message
```

所以 `env_overrides()` 在隔离时**两个都设**；并且 `prepare()` 在缺 `modelId`/`baseUrl` 时
直接**不隔离**（写半截配置比不隔离更糟：症状是「选不到模型」，看不出根因）。
## 体检：`runtime/kernel_probe.py`

换内核的失败大多不是报错，而是「某个能力静默没了」。这个脚本**不花模型费**地问清楚：

```bash
.venv/Scripts/python.exe runtime/kernel_probe.py            # 本地核对
.venv/Scripts/python.exe runtime/kernel_probe.py --live      # 另跑一次极短 prompt（花 token）
.venv/Scripts/python.exe runtime/kernel_probe.py --kernel claude
```

它报：启动器（可能是 node + cjs 两段）、我们**注入**了哪些 env（不是继承来的）、argv、
以及 CLI 自己的 `doctor` / `skills list` / `hooks trust status`。

2026-12-10 的实测样张（本机）：

```text
注入 env: HOME / USERPROFILE / ZCODE_DATA_BASE_DIR / ZCODE_PERSONAL_PROVIDER_CONFIG_FILE
          / ZCODE_BUILTIN_PROVIDER_CONFIG_FILE / FMA_STAGE
skills list    rc=0  skills=0  diagnostics=0      ← 隔离前是 110
hooks trust    rc=0  {}
.zcode/agents/*.md: 28 个
```

**`skills=0` 这一条是重点**：隔离不做，用户机器上的 110 个技能会进阶段上下文；
本项目的纪律是「阶段只读仓库 skills/<name>/SKILL.md」。
## 排障入口（换内核之后「现在跑的是谁」不该靠翻日志）

```text
GET  /api/kernel            面板/脚本问一次：内核、启动器、可用性、模型档案（不含密钥）
python runtime/kernel_probe.py    体检：启动器 / 注入的 env / argv / doctor / skills / hooks trust
python runtime/kernel_probe.py --live   另跑一次极短 prompt（花 token）
runtime/cost.jsonl          每次调用的 token / 上下文 / 美元（没配单价写 null）
runtime/sessions.json       阶段 -> session_id（--resume 的唯一依据）
runtime/subagents.jsonl     子 agent 台账（多 agent 编排只读这一份）
```



