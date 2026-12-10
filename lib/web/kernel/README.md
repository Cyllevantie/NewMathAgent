# ZCode 阶段执行内核

NewMathAgent 的阶段调用固定使用 ZCode CLI。模型、provider、推理档、上下文窗口、MCP、Hook
与子 agent 角色均由项目配置物化到阶段隔离目录。项目不通过其他 CLI 执行阶段，也不把模型
API 当作阶段执行入口。

## 运行契约

内核实现位于 `lib/web/kernel/zcode.py`，驱动在 `server.py::_call()` 中负责构造阶段输入、
启动 CLI、消费事件流并裁定阶段结束。ZCode 内核负责四项执行适配：

| 方法 | 职责 |
|---|---|
| `find_executable()` | 定位可执行启动器；找不到时返回 `None` |
| `prepare(spec)` | spawn 前将模型、运行时、MCP、Hook 和角色配置写入阶段隔离目录 |
| `build_argv(spec)` | 构造无头 CLI 参数 |
| `parse_line(obj)` | 将一行 CLI 事件映射为驱动共用的 `StreamNote` |

可选接口 `late_argv(env)`、`env_overrides(spec)` 和 `scan_content(obj)` 由基类提供安全默认值。
内核不管理阶段状态机，也不自行决定重试、门禁或交付裁决。

## 事件与状态

驱动的 `server.py::_absorb_note()` 根据事件 kind 更新回合状态、结束时间、用量和子 agent 台账。
ZCode 的 `turn.completed` 是独立的回合结束事件，`result` 是会话终止事件；ZCode CLI 在
`-p` 模式下等待后台 Workflow 收尾，因此驱动不能仅凭回合结束提前结束调用。

| kind | 含义 | 驱动动作 |
|---|---|---|
| `main_message` | 主 agent 新一轮开始 | 清除此前的 `turn_end_at` |
| `turn_end` | 当前回合结束 | 记录结束时间并按 `session_id` 过滤子 agent |
| `result` | 会话终止 | 设置 `result_seen` 并记用量 |
| `text` | 正文片段 | 追加正文，不改变计时 |
| `tool` | 工具调用 | 记录工具日志 |
| `tool_error` | 工具错误 | 记录错误日志 |
| `subagent` | 子 agent 派遣、回复或结束 | 更新子 agent 台账 |
| `usage` | 用量或上下文变化 | 累进阶段用量，供成本核算 |
| `turn_failed` | 主会话回合失败 | 记录失败原因并判阶段失败 |

不能用退出码单独确认成功。阶段需要同时核验 CLI 事件、产物和对应门禁结果。

## 配置与隔离

模型档案由 `config/model_profile.json` 提供，模板为 `config/model_profile.json.example`。
`provider.apiType` 指定上游协议，例如 `anthropic-messages`、`openai-chat-completions`、
`openai-responses`、`google-generative-ai` 或 `google-interactions`。协议类型描述 provider
接口，不会改变本项目使用 ZCode CLI 执行阶段的事实。

`prepare()` 为每个阶段设置独立的 `HOME`、`USERPROFILE` 与 `ZCODE_DATA_BASE_DIR`，并为
ZCode 配置独立的 personal provider 文件。模型、端点、上下文窗口和推理档落在该隔离副本，
不会改动本机 provider 文件。密钥优先来自 `provider.apiKeyEnv` 指定的环境变量；未提供密钥时，
只有本机 provider 中存在匹配档案 `providerId` 的配置才可以复用其凭据。无法满足档案时应报告
配置错误，不能把 CLI 登录态当作档案配置成功。

`config/mcp/<阶段>.json` 仅对指定阶段生效。`prepare()` 将 MCP 配置转换为 ZCode CLI 的
`mcp.servers` 格式。角色定义位于 `.zcode/agents/*.md`，项目级阶段指令入口是根目录
`AGENTS.md`。阶段隔离同时阻止用户目录下的 skills、plugins、memory 或 provider 配置混入。

`contextWindow` 会写入匹配模型的 provider model rule，并作为驱动自动压缩阈值计算的一项配置。
上游 provider 决定实际模型窗口；长上下文运行触发点尚未完成验证，因此不能仅凭配置值保证实际窗口。

## CLI 启动与证据

项目可通过以下位置发现 ZCode CLI：`.env` 的 `WEBDRIVER_ZCODE`、PATH，或 ZCode 桌面版内置
`resources/glm/zcode.cjs`。桌面版安装目录中的 `zcode.exe` 是 Electron 图形界面程序，不是无头
CLI。`.cjs` 启动方式需要 Node.js。CLI 参数和事件协议应以当前安装版本的 ZCode 文档为准。

协议参考位置：

| 事项 | ZCode 源码 / 文档 |
|---|---|
| argv 全集 | `项目理解/zcode/apps/zcode-cli/docs/usage/02-cli-reference.md` |
| stream-json 信封与事件类型 | `packages/bootstrap/src/zcode-protocol/session-mapper.ts` |
| `result` 事件字段 | `packages/cli/src/prompt-command.ts` |
| 等待后台任务 | `packages/cli/src/headless-workflow.ts` |
| 工具事件 payload | `packages/contracts/src/events/session.events.ts` |
| `contextWindow` 配置 | `packages/provider/src/config/manual-model-config.ts` |

本机 2026-12-10 的 ZCode 桌面版 CLI 观测记录在 `docs/KNOWN_GAPS.md` 的 G17。观测到桌面版
内置 CLI 路径、`turn.failed` 错误事件、非 JSON stdout 和成功阶段调用。该记录是特定机器和版本
上的运行证据，新机器应通过 doctor 和探针重新核实。

## 诊断入口

```powershell
python runtime/doctor.py
python runtime/kernel_probe.py
python runtime/kernel_probe.py --live
```

`doctor.py` 检查 ZCode CLI、provider 档案、Python 依赖、外部工具和字体。默认探针检查启动器、
argv、隔离环境、CLI doctor、skills、Hook 信任和角色文件；`--live` 会发出一次短 prompt 并使用模型
token。面板的 `GET /api/kernel` 返回当前启动器、模型档案和可用性，不含密钥。

运行账本位于 `runtime/cost.jsonl`，包含调用 token、上下文、单价估算和 `run_id`；模型价格缺失时
成本标为未估算。`runtime/sessions.json` 保存阶段到 `session_id` 的映射，
`runtime/subagents.jsonl` 保存子 agent 台账。

开屏「测试连接」会使用当前表单中的模型、provider 端点、凭据和上下文窗口构造临时隔离配置，
验证配置确实进入本次探测后再启动 CLI。探测结束会清理临时配置，不改写 `model_profile.json`
或 `.env`；错误消息会遮盖已知凭据。
