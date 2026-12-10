# 按阶段挂 MCP

驱动只在**文件存在**时给对应阶段加 `--mcp-config`，不存在就完全保持旧行为：

| 阶段 | 文件 | 建议挂什么 |
|---|---|---|
| ① 文献定向 `literature` | `config/mcp/literature.json` | PubMed / Crossref / arXiv / Scopus 等文献 MCP |
| ⑯ 交互 Demo `demo` | `config/mcp/browser.json` | Playwright / 浏览器 MCP（点滑块、拖三维、截图） |

## 怎么写

`literature.json` / `browser.json` 就是 Claude Code 的标准 MCP 配置（`mcpServers` 对象）。
例如（命令与包名按你本机实际安装的改，别照抄占位符）：

```json
{
  "mcpServers": {
    "pubmed": {
      "command": "npx",
      "args": ["-y", "@your/pubmed-mcp"],
      "env": {"NCBI_API_KEY": "${NCBI_API_KEY}"}
    }
  }
}
```

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    }
  }
}
```

## 文献 MCP 启动器（可选）

本机配置 `literature.json` 不出仓库；需要时复制 `literature.json.example`：

```bash
cp config/mcp/literature.json.example config/mcp/literature.json
```

`literature.json` 里的 `arxiv` 走项目内 `runtime/mcp/launch_uvx.py`，不直接调 `uvx`：

- 先试默认 PyPI；下载/安装失败时自动改用清华源；
- 两个源都失败、或机器没有 `uvx` 时，启动器退出，① 回退 WebSearch/公开 API；
- 首次安装 `arxiv` 约 60 MB；`paper-search` 约 87 MB，默认不挂；
- 需要先安装 `uv`（提供 `uvx`）：https://docs.astral.sh/uv/ ；
- 启动器的日志只写 stderr，不污染 MCP 的 stdio。

需要多库检索时，把 `literature.paper-search.json.example` 里的 `paper-search` 段合并进
`literature.json` 的 `mcpServers`（`paper-search` 是可选增强，不要默认打开）。等价片段：

```json
"paper-search": {
  "type": "stdio",
  "command": "python",
  "args": [
    "runtime/mcp/launch_uvx.py",
    "--label", "paper-search",
    "--package", "paper-search-mcp==0.1.4",
    "--with", "mcp<2",
    "--entry", "paper-search-mcp"
  ]
}
```

`paper-search` 只用快源（arXiv/Crossref/OpenAlex/Semantic Scholar/PubMed/Europe PMC），
不要用 `all`/Google Scholar，也不要启用 Sci-Hub；具体检索顺序见 ① 的 SKILL。

硬规则：

- **不要把密钥写进仓库**；用 `${ENV_VAR}` 或 MCP 自己的凭据机制。
- 驱动默认加 `--strict-mcp-config`：**只**加载本阶段 `--mcp-config` 指定的服务器，
  用户自己配置的 MCP 不会混入。要临时用别的服务器，请写进这两个项目文件，
  不要依赖 `~/.claude` 的全局 MCP（否则换台机器结果会变）。
- 写完先单独跑一次对应阶段（或 `claude -p --mcp-config ...`）确认服务器能起；
  起不来就删掉文件，驱动会回到不挂 MCP 的旧行为。
- 其他阶段不挂 MCP；不要为了“统一”给所有阶段塞同一个配置。
