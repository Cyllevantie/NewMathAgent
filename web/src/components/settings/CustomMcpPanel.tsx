import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  deleteCustomMcp, fetchCustomMcp, importMcpFile, previewMcpImport, saveCustomMcp,
  setCustomMcpEnabled, testCustomMcp,
  type CustomMcpServer, type McpImportPreview, type McpProbe, type McpServerConfig, type McpTransport,
} from "../../api/client";
import { STAGES } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";

const transports: Record<McpTransport, string> = {
  stdio: "本地命令 (stdio)",
  http: "Streamable HTTP",
  sse: "SSE",
};
const emptyServer: McpServerConfig = {
  name: "", type: "stdio", command: "", args: [], cwd: "", url: "", env: {}, headers: {}, stages: ["U3"],
};

type SecretEntry = { id: number; key: string; value: string | null };
type Catalog = Awaited<ReturnType<typeof fetchCustomMcp>>;

function McpEditor({
  original, busy, onCancel, onSave,
}: {
  original: CustomMcpServer | null;
  busy: boolean;
  onCancel: () => void;
  onSave: (server: McpServerConfig) => void;
}) {
  const [draft, setDraft] = useState<McpServerConfig>(original || emptyServer);
  const [args, setArgs] = useState(() => JSON.stringify(original?.args || []));
  const credentials = original?.type === "stdio" ? original.env : original?.headers;
  const [entries, setEntries] = useState<SecretEntry[]>(() =>
    Object.entries(credentials || {}).map(([key, value], id) => ({ id, key, value })),
  );
  const nextId = useRef(entries.length);
  const [error, setError] = useState("");
  const stdio = draft.type === "stdio";
  const secretLabel = stdio ? "环境变量" : "请求头";
  const targetChanged = () => {
    if (!original) return false;
    if (draft.type !== original.type) return true;
    if (!stdio) return (draft.url || "").trim() !== (original.url || "");
    if ((draft.command || "").trim() !== (original.command || "") || (draft.cwd || "").trim() !== (original.cwd || "")) return true;
    try { return JSON.stringify(JSON.parse(args.trim() || "[]")) !== JSON.stringify(original.args || []); }
    catch { return false; } // The form reports malformed JSON on submit.
  };
  const needsCredentials = entries.some((entry) => entry.value === null) && targetChanged();

  const update = <K extends keyof McpServerConfig>(key: K, value: McpServerConfig[K]) =>
    setDraft((previous) => ({ ...previous, [key]: value }));

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    if (!draft.stages.length) {
      setError("请至少选择一个适用阶段。");
      return;
    }
    let argv: string[] = [];
    if (stdio) {
      try {
        const parsed: unknown = JSON.parse(args.trim() || "[]");
        if (!Array.isArray(parsed) || !parsed.every((arg) => typeof arg === "string")) throw new Error();
        argv = parsed;
      } catch {
        setError('启动参数请填写 JSON 字符串数组，例如 ["-m", "my_server"]。');
        return;
      }
    }
    const keys = entries.map((entry) => entry.key.trim());
    const normalized = stdio ? keys : keys.map((key) => key.toLowerCase());
    if (keys.some((key) => !key) || new Set(normalized).size !== keys.length) {
      setError(`请填写每一项${secretLabel}的名称，且名称不能重复。`);
      return;
    }
    const values = Object.fromEntries(entries.map((entry) => [entry.key.trim(), entry.value]));
    onSave({
      name: draft.name,
      type: draft.type,
      command: stdio ? draft.command : "",
      args: argv,
      cwd: stdio ? draft.cwd : "",
      url: stdio ? "" : draft.url,
      env: stdio ? values : {},
      headers: stdio ? {} : values,
      stages: draft.stages,
    });
  }

  return (
    <form className="pref-tool mcp-editor" onSubmit={submit} aria-label={original ? "编辑 MCP 服务" : "添加 MCP 服务"}>
      <strong>{original ? `编辑 ${original.name}` : "添加 MCP 服务"}</strong>
      <fieldset disabled={busy}>
        <div className="mcp-fields">
          <label>
            服务名称
            <input autoFocus required maxLength={60} className="input mono" name="mcp-name"
              placeholder="例如 research-tools" value={draft.name} onChange={(event) => update("name", event.target.value)} />
          </label>
          <label>
            连接方式
            <select className="input" value={draft.type} onChange={(event) => {
              const type = event.target.value as McpTransport;
              if ((type === "stdio") !== stdio) setEntries([]);
              update("type", type);
            }}>
              {Object.entries(transports).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
          </label>
          {stdio ? <>
            <label className="mcp-full">
              启动命令
              <input required className="input mono" placeholder="例如 npx 或可执行文件的完整路径"
                value={draft.command} onChange={(event) => update("command", event.target.value)} />
            </label>
            <label>
              启动参数 (JSON 数组)
              <textarea rows={2} className="input mono" value={args} spellCheck={false}
                onChange={(event) => setArgs(event.target.value)} />
            </label>
            <label>
              工作目录
              <input className="input mono" placeholder="默认为当前作品的 work 目录"
                value={draft.cwd} onChange={(event) => update("cwd", event.target.value)} />
            </label>
          </> : (
            <label className="mcp-full">
              MCP 服务地址
              <input required type="url" className="input mono" placeholder="例如 https://example.com/mcp"
                value={draft.url} onChange={(event) => update("url", event.target.value)} />
            </label>
          )}
        </div>

        <div className="mcp-settings-row">
          <div className="pref-line">
            <strong>{secretLabel}</strong>
            <button type="button" className="btn btn-sm" onClick={() => {
              const id = nextId.current++;
              setEntries((previous) => [...previous, { id, key: "", value: "" }]);
            }}><Icon name="plus" size={13} /> 添加{secretLabel}</button>
          </div>
          {needsCredentials && <small className="pref-warn" role="status">
            连接目标已更改，请重新填写或移除原有{secretLabel}。已保存的值不会带到新目标。
          </small>}
          {entries.map((entry) => (
            <div key={entry.id} className="mcp-key">
              <input className="input mono" aria-label={`${secretLabel}名称`} placeholder={stdio ? "TOKEN" : "Authorization"}
                required value={entry.key} onChange={(event) => {
                  const key = event.target.value;
                  setEntries((previous) => previous.map((item) =>
                    item.id === entry.id ? { ...item, key, value: item.value ?? "" } : item));
                }} />
              <input className="input mono" type="password" autoComplete="off" aria-label={`${secretLabel}值`}
                placeholder={entry.value === null ? needsCredentials ? "请重新填写" : "已保存，留空沿用" : "输入值或 ${env:变量名}"}
                value={entry.value ?? ""} onChange={(event) => {
                  const value = event.target.value || (credentials?.[entry.key] === null ? null : "");
                  setEntries((previous) => previous.map((item) => item.id === entry.id ? { ...item, value } : item));
                }} />
              <button type="button" className="btn btn-ghost btn-icon" aria-label={`移除 ${entry.key || secretLabel}`}
                onClick={() => setEntries((previous) => previous.filter((item) => item.id !== entry.id))}>
                <Icon name="trash" size={15} />
              </button>
            </div>
          ))}
        </div>

        <div className="mcp-settings-row">
          <strong id="mcp-stages">适用阶段</strong>
          <div className="mcp-stages" role="group" aria-labelledby="mcp-stages">
            {STAGES.map((stage) => {
              const selected = draft.stages.includes(stage.id);
              return <button key={stage.id} type="button" className="btn btn-sm" aria-pressed={selected}
                onClick={() => update("stages", selected ? draft.stages.filter((id) => id !== stage.id) : [...draft.stages, stage.id])}>
                {stage.id} {stage.title}
              </button>;
            })}
          </div>
          {original?.enabled && <small>更改连接参数或凭据后，需要重新启用服务。</small>}
        </div>

        {error && <div className="pref-notice is-error" role="alert">{error}</div>}
        <div className="pref-actions mcp-editor-actions">
          <button type="button" className="btn" onClick={onCancel}>取消编辑</button>
          <button type="submit" className="btn btn-primary" disabled={needsCredentials}>{busy ? "正在保存…" : "保存服务"}</button>
        </div>
      </fieldset>
    </form>
  );
}

function displayImportTarget(type: McpServerConfig["type"], target: string): string {
  if (type === "stdio") return target;
  try {
    const url = new URL(target);
    return url.origin + (url.pathname === "/" ? "" : "/…");
  } catch {
    return "远程地址";
  }
}

type Draft =
  | { kind: "editor"; original: CustomMcpServer | null }
  | { kind: "import"; file: File; preview: McpImportPreview };

export function CustomMcpPanel({
  projectId, locked, onEditing, onBusy,
}: {
  projectId?: string;
  locked: boolean;
  onEditing: (active: boolean) => void;
  onBusy: (active: boolean) => void;
}) {
  const { askConfirm } = useStudio();
  const [catalog, setCatalog] = useState<Catalog>();
  const [draft, setDraft] = useState<Draft>();
  const [action, setAction] = useState("");
  const [notice, setNotice] = useState<{ text: string; error?: boolean }>();
  const [probes, setProbes] = useState<Record<string, { result?: McpProbe; error?: string }>>({});
  const fileInput = useRef<HTMLInputElement>(null);
  const noticeRef = useRef<HTMLDivElement>(null);
  const processing = useRef(false);

  useEffect(() => {
    let disposed = false;
    void fetchCustomMcp().then((data) => {
      if (!disposed) setCatalog(data);
    }).catch((err: Error) => {
      if (!disposed) setNotice({ text: err.message, error: true });
    });
    return () => { disposed = true; };
  }, []);

  useEffect(() => {
    if (notice?.error) noticeRef.current?.scrollIntoView({ block: "nearest" });
  }, [notice]);

  function changeDraft(next?: Draft) {
    setDraft(next);
    onEditing(Boolean(next));
    setNotice(undefined);
  }

  async function run(label: string, task: () => Promise<void>, onError?: (message: string) => void) {
    if (processing.current) return;
    processing.current = true;
    setNotice(undefined);
    setAction(label);
    onBusy(true);
    try {
      await task();
    } catch (err) {
      const message = err instanceof Error ? err.message : "请求失败，请检查本地服务。";
      if (onError) onError(message);
      else setNotice({ text: message, error: true });
    } finally {
      processing.current = false;
      setAction("");
      onBusy(false);
    }
  }

  async function refresh() {
    setCatalog(await fetchCustomMcp());
    setProbes({});
  }

  async function selectFile(file: File) {
    if (file.size > 256 * 1024) {
      setNotice({ text: "配置文件请控制在 256 KB 以内。", error: true });
      return;
    }
    changeDraft({ kind: "import", file, preview: await previewMcpImport(file) });
  }

  const blocked = Boolean(draft || action || locked);
  return (
    <section className="card pref-list mcp-custom" aria-label="自定义 MCP 服务">
      <div className="pref-tool">
        <div className="mcp-heading">
          <div>
            <strong>自定义服务</strong>
            <small>支持 JSON、JSONC 和 TOML 配置文件。新服务默认停用。</small>
          </div>
          <div className="pref-actions">
            <button type="button" className="btn btn-sm" disabled={blocked} onClick={() => void run("正在刷新服务…", refresh)}>
              <Icon name="refresh" size={14} /> 刷新列表
            </button>
            <button type="button" className="btn btn-sm" disabled={blocked || !catalog} onClick={() => changeDraft({ kind: "editor", original: null })}>
              <Icon name="plus" size={14} /> 添加服务
            </button>
            <button type="button" className="btn btn-primary btn-sm" disabled={blocked || !catalog} onClick={() => fileInput.current?.click()}>
              <Icon name="upload" size={14} /> 导入配置
            </button>
            <input ref={fileInput} type="file" accept=".json,.jsonc,.toml" hidden aria-label="选择 MCP 配置文件"
              onChange={(event) => {
                const file = event.target.files?.[0];
                event.target.value = "";
                if (file) void run("正在检查配置…", () => selectFile(file));
              }} />
          </div>
        </div>
        {action && <small role="status">{action}</small>}
        {notice && <div ref={noticeRef} className={`pref-notice ${notice.error ? "is-error" : ""}`} role={notice.error ? "alert" : "status"}>{notice.text}</div>}
        {!catalog && !notice && <small>正在读取服务…</small>}
        {catalog?.servers.length === 0 && !draft && (
          <div className="mcp-empty"><Icon name="git-branch" size={18} /><span>还没有自定义服务</span></div>
        )}
        {catalog && catalog.servers.length > 0 && (
          <small>测试会连接服务，stdio 服务会启动本地命令。启用后，所选阶段的后续任务可以调用该服务。</small>
        )}
      </div>

      {draft?.kind === "editor" && catalog && (
        <McpEditor original={draft.original} busy={Boolean(action)} onCancel={() => changeDraft()}
          onSave={(server) => void run("正在保存服务…", async () => {
            const oldName = draft.original?.name;
            const next = await saveCustomMcp(catalog.revision, server, oldName);
            setCatalog(next);
            setProbes({});
            changeDraft();
            setNotice({ text: oldName ? "服务配置已更新。" : "服务已添加，可测试连接或启用。" });
          })} />
      )}

      {draft?.kind === "import" && (
        <div className="pref-tool mcp-import">
          <div className="pref-line"><strong>导入预览</strong><small>{draft.file.name}</small></div>
          <div className="scope-legend">
            <span className="badge badge-green">新增 {draft.preview.servers.length}</span>
            <span className="badge badge-gray">跳过 {draft.preview.issues.length}</span>
            <span>同名服务保留现有配置，导入的服务先保持停用。</span>
          </div>
          {draft.preview.servers.length > 0 && <ul>
            {draft.preview.servers.map((server) => (
              <li key={server.name}><strong>{server.name}</strong><small>{transports[server.type]} · {displayImportTarget(server.type, server.target)}</small></li>
            ))}
          </ul>}
          {draft.preview.issues.length > 0 && <ul aria-label="跳过的服务">
            {draft.preview.issues.map((issue, index) => {
              const existing = catalog?.servers.find((server) => server.name.toLowerCase() === issue.name.toLowerCase());
              return <li className="pref-warn" key={index}>
                <strong>{issue.name}</strong><small>{issue.message}</small>
                {existing && <button type="button" className="btn btn-sm" disabled={Boolean(action)}
                  onClick={() => changeDraft({ kind: "editor", original: existing })}>编辑已有服务</button>}
              </li>;
            })}
          </ul>}
          <div className="pref-actions mcp-editor-actions">
            <button type="button" className="btn" disabled={Boolean(action)} onClick={() => changeDraft()}>取消导入</button>
            <button type="button" className="btn btn-primary" disabled={Boolean(action) || draft.preview.servers.length === 0}
              onClick={() => void run("正在保存导入的服务…", async () => {
                const result = await importMcpFile(draft.file, draft.preview.revision);
                setCatalog(result);
                changeDraft();
                setNotice({ text: `已导入 ${result.imported} 个服务，当前处于停用状态。` });
              })}>
              导入 {draft.preview.servers.length} 项
            </button>
          </div>
        </div>
      )}

      {catalog?.servers.map((server) => {
        const probe = probes[server.name];
        return (
          <div className="pref-tool mcp-server" key={server.name} data-mcp-server={server.name}>
            <div className="pref-tool-top">
              <span className="pref-symbol"><Icon name={server.type === "stdio" ? "bracket" : "window"} size={17} /></span>
              <div className="pref-tool-main">
                <div className="pref-line"><strong>{server.name}</strong><small>{transports[server.type]}</small></div>
                <small>{STAGES.filter((stage) => server.stages.includes(stage.id)).map((stage) => stage.id).join(" · ")}</small>
              </div>
              <button type="button" className="pref-switch" role="switch" aria-label={`启用 ${server.name}`} aria-checked={server.enabled}
                disabled={blocked} onClick={() => void run("正在更新服务状态…", async () => {
                  setCatalog(await setCustomMcpEnabled(server.name, catalog.revision, !server.enabled));
                })}><span />{server.enabled ? "已启用" : "已停用"}</button>
            </div>
            <code className="pref-path">{server.command || server.url}</code>
            <div className="pref-actions">
              <button type="button" className="btn btn-sm" disabled={blocked} onClick={() => {
                setProbes((previous) => ({ ...previous, [server.name]: {} }));
                void run(`正在测试 ${server.name}…`, async () => {
                  const result = await testCustomMcp(server.name, catalog.revision, projectId);
                  setProbes((previous) => ({ ...previous, [server.name]: { result } }));
                }, (error) => setProbes((previous) => ({ ...previous, [server.name]: { error } })));
              }}>测试连接</button>
              <button type="button" className="btn btn-sm" disabled={blocked}
                onClick={() => changeDraft({ kind: "editor", original: server })}>编辑</button>
              <button type="button" className="btn btn-ghost btn-sm" disabled={blocked} onClick={() => askConfirm({
                title: `移除 ${server.name}？`,
                body: "将从本机配置中移除该服务，后续任务将停止加载它。",
                okText: "移除服务",
                onConfirm: () => void run("正在移除服务…", async () => {
                  setCatalog(await deleteCustomMcp(server.name, catalog.revision));
                  setProbes({});
                  setNotice({ text: `已移除 ${server.name}。` });
                }),
              })}>移除</button>
            </div>
            {probe?.result && <div role="status" className="pref-notice">
              {probe.result.tools.length > 0 ? `连接成功 · 已读取 ${probe.result.tools.length} 个工具` : "连接成功 · 服务未公布可调用工具"}
              {probe.result.tools.length > 0 && <small>{probe.result.tools.join(" · ")}</small>}
            </div>}
            {probe?.error && <div role="alert" className="pref-notice is-error">{probe.error}</div>}
          </div>
        );
      })}
    </section>
  );
}
