import { useEffect, useRef, useState } from "react";
import {
  checkRuntime, fetchRuntime, installMatlabMcp, matlabInstallProgress, saveRuntime, testMatlab,
  type RuntimeKey, type RuntimeStatus,
} from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import { Icon, type IconName } from "../common/Icon";

const names: Record<RuntimeKey, [string, IconName, string]> = {
  python: ["Python", "bracket", "求解与绘图脚本 · 3.11+"],
  xelatex: ["XeLaTeX", "formula", "论文编译与 TikZ 图件"],
  matlab: ["MATLAB", "chart", "可选 · 需自行安装并激活"],
  node: ["Node.js", "bolt", "ZCode 运行时 · 20+"],
  browser: ["Chrome / Edge", "window", "图件打印与 PDF 导出"],
  matlab_mcp: ["MATLAB MCP Server", "git-branch", "MathWorks 官方服务 · stdio"],
};
const runtimeKeys: RuntimeKey[] = ["python", "xelatex", "matlab", "node", "browser"];
const repo = "https://github.com/matlab/matlab-mcp-server";

interface PanelProps {
  page: "runtime" | "mcp" | null;
  locked?: boolean;
  onEditing: (value: boolean) => void;
  onBusy: (value: boolean) => void;
  onVisit: (page: "runtime" | "mcp") => void;
}
export function RuntimePanel({ page, onEditing, onBusy, onVisit, locked: externalLock }: PanelProps) {
  const { askConfirm, openDirPicker } = useStudio();
  const [state, setState] = useState<RuntimeStatus>();
  const [editing, setEditing] = useState<RuntimeKey>();
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState("");
  const [notice, setNotice] = useState<{ error?: boolean; text: string; tools?: string[] }>();
  const [noticePage, setNoticePage] = useState<PanelProps["page"]>(null);
  const [percent, setPercent] = useState<number | null>(null);
  const [installing, setInstalling] = useState(false);
  const [checked, setChecked] = useState("");
  const feedback = useRef<HTMLDivElement>(null);

  const receive = (next: RuntimeStatus) => {
    setState(next);
    setChecked(new Date().toLocaleTimeString("zh-CN", { hour12: false }));
  };
  useEffect(() => {
    let disposed = false;
    void fetchRuntime().then((next) => { if (!disposed) receive(next); })
      .catch((err: Error) => { if (!disposed) setNotice({ text: err.message, error: true }); });
    return () => { disposed = true; };
  }, []);

  useEffect(() => {
    if (notice && page) feedback.current?.scrollIntoView({ block: "nearest" });
  }, [notice, page]);

  useEffect(() => {
    if (!installing) return;
    let done = false;
    const timer = window.setInterval(() => {
      void matlabInstallProgress().then((data) => {
        if (!done && data.percent != null) setPercent(data.percent);
      }).catch(() => {});
    }, 1200);
    return () => { done = true; window.clearInterval(timer); };
  }, [installing]);

  const endEdit = () => { setEditing(undefined); onEditing(false); };
  const run = async (
    action: string,
    task: () => Promise<RuntimeStatus | { message: string; tools?: string[] }>,
    message = "",
  ) => {
    if (busy) return;
    setBusy(action);
    setNoticePage(page);
    onBusy(true);
    feedback.current?.scrollIntoView({ block: "nearest" });
    setNotice(undefined);
    try {
      const result = await task();
      if ("settings" in result) {
        receive(result);
        endEdit();
        const failed = result.checks.filter((item) => item.status === "fail" ||
          (["headless_browser", "xelatex"].includes(item.id) && item.status !== "ok")).map((item) => item.label);
        if (!result.resolved.python) failed.push("脚本解释器");
        if (result.deep && failed.length) setNotice({ error: true, text: `未通过检测：${failed.join("、")}。请查看下方详情。` });
        else if (message) setNotice({ text: message });
      } else setNotice({ text: result.message, tools: result.tools });
    } catch (err) {
      setNotice({ text: err instanceof Error ? err.message : "请求失败，请检查本地服务。", error: true });
    } finally {
      setInstalling(false);
      setPercent(null);
      setBusy("");
      onBusy(false);
    }
  };

  if (!page) return null;
  const locked = Boolean(busy || editing || externalLock);
  const toolbar = (
    <div ref={feedback} className="pref-tools">
      <span role="status">{busy || (checked ? `上次检测  ${checked}` : state || notice ? "" : "正在读取本机环境…")}</span>
      <div className="pref-actions">
        <button type="button" className="btn btn-sm" disabled={locked} onClick={() => void run("正在检测…", fetchRuntime)}>
          <Icon name="refresh" size={13} /> 重新检测
        </button>
        {page === "runtime" && (
          <button type="button" className="btn btn-sm" disabled={!state || locked}
            title="实际执行中文公式编译和浏览器打印，不启动 MATLAB"
            onClick={() => void run("正在编译中文公式并测试 PDF 打印…", checkRuntime, "环境自检完成，请查看各项结果。")}>
            <Icon name="shield-check" size={14} /> 深度自检
          </button>
        )}
      </div>
    </div>
  );
  const status = notice && (!state || noticePage === page) && (
    <div role={notice.error ? "alert" : "status"} className={`pref-notice ${notice.error ? "is-error" : ""}`}>
      {notice.text}
      {notice.tools && <small>{notice.tools.join(" · ")}</small>}
    </div>
  );
  if (!state) return <>{toolbar}{status}</>;
  const { settings, versions, resolved, checks, installer } = state;
  const change = (key: keyof typeof settings, next: string | boolean) =>
    void run("正在验证并保存…", () => saveRuntime(settings, key, next),
      key === "matlab_enabled" ? (next ? "握手成功，新的 U3 求解任务可以使用 MATLAB。" : "已关闭 MATLAB MCP。")
        : `${names[key][0]} 已${next ? "使用指定路径" : "恢复自动检测"}。`);
  const install = (method: "release" | "source") => {
    askConfirm({
      title: method === "source" ? "克隆并构建 MATLAB MCP？" : "安装 MATLAB MCP Server？",
      body: `从 MathWorks 官方 GitHub ${method === "source" ? "克隆源码并用本机 Go 构建" : "下载并校验发行包"} ${installer.version}，保存到本项目 config/tools 并选用该路径。不会安装 MATLAB 或修改系统 PATH。`,
      okText: "确认安装",
      onConfirm: () => {
        setInstalling(method === "release");
        void run(method === "source" ? "正在克隆和构建…" : "正在下载并校验发行包…",
          () => installMatlabMcp(settings, method), "官方 MCP 服务已安装并选用，可测试连接。");
      },
    });
  };
  const tool = (key: RuntimeKey) => {
    const [name, icon, desc] = names[key];
    const check = checks.find((item) => item.id === (key === "browser" ? "headless_browser" : key));
    const path = resolved[key];
    const opened = editing === key;
    const hasIssue = !path || (check && check.status !== "ok");
    const deep = state.deep && (key === "browser" || key === "xelatex");
    const statusText = hasIssue ? (path ? "需检查" : settings[key] ? "路径失效" : "未检测到") :
      deep ? "自检通过" : settings[key] ? "指定路径" : "自动检测";
    return (
      <div key={key} className="pref-tool">
        <div className="pref-tool-top">
          <span className="pref-symbol"><Icon name={icon} size={18} /></span>
          <div className="pref-tool-main">
            <div className="pref-line">
              <strong>{name}</strong>
              {path && versions[key] && <span className="pref-version">{versions[key]}</span>}
              <span className={`pref-status ${hasIssue ? "warn" : ""}`}>{statusText}</span>
            </div>
            <small>{desc}</small>
          </div>
          <div className="pref-actions">
            {key === "matlab" && path && (
              <button className="btn btn-sm" type="button" disabled={locked}
                onClick={() => void run("正在启动 MATLAB 并验证计算…", () => testMatlab("matlab"))}>启动测试</button>
            )}
            {!opened && <button className="btn btn-sm" type="button" disabled={locked} aria-label={`更改 ${name} 路径`}
              onClick={() => {
                setValue(settings[key] || path); setEditing(key); onEditing(true); setNotice(undefined);
              }}>更改路径</button>}
          </div>
        </div>
        {opened ? (
          <div className="pref-path-edit">
            <div style={{ display: "flex", gap: 8 }}>
              <input className="input mono" autoFocus aria-label={`${name} 路径`} value={value}
              disabled={Boolean(busy)} placeholder="本机安装目录或可执行文件的绝对路径"
              onKeyDown={(e) => { if (e.key === "Enter" && value.trim()) change(key, value.trim()); }}
              onChange={(e) => setValue(e.target.value)} />
              <button className="btn btn-sm" type="button" disabled={Boolean(busy)}
                onClick={() => openDirPicker("runtime", setValue, path.replace(/[\\/][^\\/]+$/, ""))}>浏览</button>
            </div>
            <div className="pref-actions">
              <button type="button" className="btn btn-sm" disabled={Boolean(busy)} onClick={() => change(key, "")}>恢复自动检测</button>
              <button type="button" className="btn btn-ghost btn-sm" disabled={Boolean(busy)} onClick={endEdit}>取消</button>
              <button type="button" className="btn btn-primary btn-sm" disabled={Boolean(busy) || !value.trim()}
                onClick={() => change(key, value.trim())}>验证并保存</button>
            </div>
          </div>
        ) : (path || settings[key]) && <dl className="runtime-paths">
          <div><dt>{key === "python" ? "检测结果" : "下次任务"}</dt><dd><code>{path || "未找到可用路径"}</code></dd></div>
          <div><dt>配置来源</dt><dd>{settings[key] ? <code title={settings[key]}>{settings[key]}</code> : "自动检测"}</dd></div>
        </dl>}
        {check && (hasIssue || deep) && <small className={hasIssue ? "pref-warn" : ""}>
          {check.detail.replace(path || "", "").replace("()", "").trim()} {check.hint}
        </small>}
        {key === "python" && !path && <small className="pref-warn">{versions.python}</small>}
        {key === "matlab" && !path && <a target="_blank" rel="noreferrer" href="https://www.mathworks.com/downloads/">前往 MathWorks 下载 MATLAB ↗</a>}
      </div>
    );
  };
  const compatible = Boolean(resolved.matlab && (versions.matlab || "") >= "R2021a");
  const ready = compatible && Boolean(resolved.matlab_mcp);
  return <>
    {toolbar}
    {installing && <div className="pref-line">
      <progress aria-label="下载进度" max={100} value={percent ?? undefined} style={{ flex: 1, accentColor: "var(--brand)" }}/>
      {percent !== null && <small>{percent}%</small>}
    </div>}
    {status}
    {page === "runtime" ? (
      <>
        <div className="card pref-list">{runtimeKeys.map(tool)}</div>
        <details className="card pref-details" open={state.deep || checks.some((item) => item.status === "fail")}>
          <summary>服务与依赖检查</summary>
          {checks.filter((item) => !["node", "xelatex", "headless_browser", "model_config"].includes(item.id)).map((item) => (
            <div key={item.id}>
              <span className={`pref-status ${item.status === "ok" ? "" : "warn"}`}>{item.label}</span>
              <small>{item.detail} {item.hint}</small>
            </div>
          ))}
        </details>
      </>
    ) : (
      <>
        <div className="card pref-list">
          <div className="pref-tool">
            <div className="pref-line">
              <strong>U3 求解 · MATLAB</strong>
              <button type="button" className="pref-switch" role="switch" aria-label="启用 MATLAB MCP"
                aria-checked={settings.matlab_enabled} disabled={locked || (!ready && !settings.matlab_enabled)}
                onClick={() => {
                  if (settings.matlab_enabled) change("matlab_enabled", false);
                  else askConfirm({ title: "允许求解阶段调用本机 MATLAB？",
                    body: "启用后，U3 可在新的 MATLAB 会话中执行生成的代码，具有当前用户的文件访问权限。仅对可信项目开启。此设置适用于本机所有工作区。",
                    okText: "验证并启用", onConfirm: () => change("matlab_enabled", true) });
                }}><span />{settings.matlab_enabled ? "已启用" : "未启用"}</button>
            </div>
            <small>按需启动独立的无桌面会话，初始目录为当前工作区的 work 文件夹。已关闭遥测。</small>
            {settings.matlab_enabled && !ready && <small className="pref-warn">服务暂不可用，已跳过加载。请修复路径或关闭开关。</small>}
            <div className="pref-line">
              <span className={`pref-status ${compatible ? "" : "warn"}`}>
                {compatible ? `MATLAB ${versions.matlab}` : "请安装并激活 MATLAB R2021a 或更高版本"}
              </span>
              <button type="button" className="btn btn-ghost btn-sm" disabled={locked} onClick={() => onVisit("runtime")}>运行环境 <Icon name="arrow-right" size={13} /></button>
            </div>
          </div>
          {tool("matlab_mcp")}
          <div className="pref-tool">
            <div className="pref-line">
              <strong>官方安装源 · {installer.version}</strong>
              <a href={repo} target="_blank" rel="noreferrer">GitHub 仓库 <Icon name="external" size={13} /></a>
            </div>
            <small>只安装 MCP 服务。发行版会核验 SHA-256，也可以手动指定下载好的可执行文件。</small>
            <div className="pref-actions">
              <button type="button" className="btn btn-sm btn-primary" disabled={locked || !installer.release} onClick={() => install("release")}>
                <Icon name="download" size={14} /> 一键安装发行版
              </button>
              <button type="button" className="btn btn-sm" disabled={locked || !installer.go || !installer.git} onClick={() => install("source")}>克隆并构建</button>
              <button type="button" className="btn btn-sm" disabled={!ready || locked}
                onClick={() => void run("正在进行 MCP 握手…", () => testMatlab("mcp"))}>测试连接</button>
            </div>
            {!installer.release && <small>当前平台请使用源码构建或手动指定路径。</small>}
            {(!installer.go || !installer.git) && <small>源码构建还需要安装 {[!installer.git && "Git", !installer.go && "Go"].filter(Boolean).join("、")}。</small>}
          </div>
        </div>
        <div className="card pref-section">
          <strong>内置 MCP 工具</strong>
          <small>工作流按阶段加载对应工具，无需额外安装。</small>
          <div className="pref-units">{Object.entries(state.units).map(([unit, count]) => (
            <span key={unit}>{unit} · {count} 项</span>
          ))}</div>
        </div>
      </>
    )}
  </>;
}
