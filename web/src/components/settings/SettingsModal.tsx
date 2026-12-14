/* Centered Settings modal covering output defaults, provider connection, model discovery, and stage/gate efforts. */

import { useEffect, useState } from "react";
import { DEFAULT_CONTESTS, EFFORT_LEVELS, GATE_ROLES, STAGES } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { ApiType, ConfirmMode, ContextWindowPreset, EffortLevel, ModelSettings } from "../../types/studio";
import { ModelComboBox } from "../common/ModelComboBox";

export function SettingsModal() {
  const {
    settingsOpen,
    closeSettings,
    defaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    saveAllSettings,
    runConnectionTest,
    runFetchModels,
    toggleFetchedListOpen,
    openDirPicker,
  } = useStudio();

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(modelSettings);
  const [apiKey, setApiKey] = useState("");
  const [testing, setTesting] = useState(false);
  const [fetching, setFetching] = useState(false);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(modelSettings);
    setApiKey("");
  }, [settingsOpen]);

  /* Keep directory field and async connection/fetched-model results in sync while modal stays open. */
  useEffect(() => {
    if (settingsOpen) setOutDir(defaultOutputDir);
  }, [defaultOutputDir, settingsOpen]);

  useEffect(() => {
    if (!settingsOpen) return;
    setDraft((prev) => ({
      ...prev,
      connStatus: modelSettings.connStatus,
      fetchedModels: modelSettings.fetchedModels,
      fetchedListOpen: modelSettings.fetchedListOpen,
      apiKeyMasked: modelSettings.apiKeyMasked,
      apiKeyBound: modelSettings.apiKeyBound,
    }));
  }, [
    settingsOpen,
    modelSettings.connStatus,
    modelSettings.fetchedModels,
    modelSettings.fetchedListOpen,
    modelSettings.apiKeyMasked,
    modelSettings.apiKeyBound,
  ]);

  if (!settingsOpen) return null;

  const inheritPh = `沿用主模型（${draft.primaryModel || modelSettings.primaryModel}）`;

  const handleTest = async () => {
    setTesting(true);
    try {
      await runConnectionTest({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        modelId: draft.primaryModel,
        apiKey,
      });
    } finally {
      setTesting(false);
    }
  };

  const handleFetch = async () => {
    setFetching(true);
    try {
      await runFetchModels({
        baseUrl: draft.baseUrl,
        apiType: draft.apiType,
        apiKey,
      });
    } finally {
      setFetching(false);
    }
  };

  const handleSave = async () => {
    await saveAllSettings({
      defaultOutputDir: outDir.trim() || defaultOutputDir,
      defaultContest: contest,
      defaultConfirmMode: mode,
      modelSettings: {
        ...draft,
        primaryModel: draft.primaryModel.trim() || modelSettings.primaryModel,
        baseUrl: draft.baseUrl.trim() || modelSettings.baseUrl,
      },
      apiKey,
    });
  };

  return (
    <div
      className="modal-backdrop settings-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="设置"
      onClick={(e) => {
        if (e.target === e.currentTarget) closeSettings();
      }}
    >
      <div className="modal-card settings-modal-card">
        <div className="settings-modal-head">
          <strong style={{ fontSize: 16, fontFamily: "var(--font-display)" }}>⚙ 设置</strong>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => void handleSave()}>
              保存全部设置
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              title="关闭"
              aria-label="关闭设置"
              onClick={closeSettings}
            >
              ✕
            </button>
          </div>
        </div>

        <div className="settings-modal-body">
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            <strong style={{ fontSize: 15 }}>1. 默认产物路径与赛事偏好</strong>
            <div>
              <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认产物保存目录</div>
              <div style={{ display: "flex", gap: 8 }}>
                <input className="input mono" value={outDir} onChange={(e) => setOutDir(e.target.value)} />
                <button type="button" className="btn" onClick={() => openDirPicker("settings")}>
                  浏览
                </button>
              </div>
            </div>
            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认赛事模板</div>
                <select className="select" value={contest} onChange={(e) => setContest(e.target.value)}>
                  {DEFAULT_CONTESTS.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认推进方式</div>
                <select className="select" value={mode} onChange={(e) => setMode(e.target.value as ConfirmMode)}>
                  <option value="manual">关键节点人工确认</option>
                  <option value="auto">全自动连续完成</option>
                </select>
              </div>
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 13 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <strong style={{ fontSize: 15 }}>2. 主模型接入</strong>
                {draft.connStatus && <span className={`badge ${draft.connStatus.cls}`}>{draft.connStatus.text}</span>}
                {draft.fetchedModels.length > 0 && (
                  <button
                    type="button"
                    className="badge badge-brand"
                    style={{ cursor: "pointer" }}
                    title="点击展开或收起已获取的模型列表"
                    onClick={toggleFetchedListOpen}
                  >
                    ✓ 已获取 {draft.fetchedModels.length} 个模型 {draft.fetchedListOpen ? "▴" : "▾"}
                  </button>
                )}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <button type="button" className="btn btn-sm" disabled={testing} onClick={() => void handleTest()}>
                  {testing ? "检测中…" : "检测连通"}
                </button>
                <button type="button" className="btn btn-sm" disabled={fetching} onClick={() => void handleFetch()}>
                  {fetching ? "获取中…" : "获取模型列表"}
                </button>
              </div>
            </div>

            {draft.fetchedModels.length > 0 && draft.fetchedListOpen && (
              <div className="fetched-models-tray">
                {draft.fetchedModels.map((m) => (
                  <button
                    key={m}
                    type="button"
                    className={`fetched-model-chip${draft.primaryModel === m ? " active" : ""}`}
                    title="点击设为主模型"
                    onClick={() => setDraft((p) => ({ ...p, primaryModel: m }))}
                  >
                    {m}
                  </button>
                ))}
              </div>
            )}

            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>API 协议</div>
                <select
                  className="select"
                  value={draft.apiType}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      apiType: e.target.value as ApiType,
                      fetchedModels: [],
                      fetchedListOpen: false,
                      connStatus: null,
                    }))
                  }
                >
                  <option value="anthropic-messages">Anthropic Messages</option>
                  <option value="openai-chat-completions">OpenAI Chat Completions</option>
                  <option value="openai-responses">OpenAI Responses</option>
                  <option value="google-generative-ai">Google Generative AI</option>
                  <option value="google-interactions">Google Interactions</option>
                </select>
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>主模型 ID</div>
                <ModelComboBox
                  value={draft.primaryModel}
                  onChange={(v) => setDraft((p) => ({ ...p, primaryModel: v }))}
                  fetchedModels={draft.fetchedModels}
                  placeholder="输入或选择主模型 ID"
                />
              </div>
            </div>

            <div className="grid-2">
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>请求地址 (Base URL)</div>
                <input
                  className="input mono"
                  value={draft.baseUrl}
                  onChange={(e) =>
                    setDraft((p) => ({
                      ...p,
                      baseUrl: e.target.value,
                      fetchedModels: [],
                      fetchedListOpen: false,
                      connStatus: null,
                    }))
                  }
                />
              </div>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>上下文窗口档位</div>
                <select
                  className="select"
                  value={draft.contextWindow}
                  onChange={(e) => setDraft((p) => ({ ...p, contextWindow: e.target.value as ContextWindowPreset }))}
                >
                  <option value="500k">500K（推荐）</option>
                  <option value="1m">1M（超长任务）</option>
                </select>
              </div>
            </div>

            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 5 }}>
                <span style={{ fontSize: 12.5, fontWeight: 600 }}>API Key</span>
                {draft.apiKeyBound && draft.apiKeyMasked && (
                  <span className="muted mono" style={{ fontSize: 11 }}>
                    已保存：{draft.apiKeyMasked}
                  </span>
                )}
              </div>
              <input
                type="password"
                className="input mono"
                placeholder={draft.apiKeyBound ? "留空则沿用已保存密钥，输入新值可更新" : "输入服务商 API Key"}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                autoComplete="off"
              />
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <strong style={{ fontSize: 15 }}>3. 对话子代理默认配置（前置讨论）</strong>
            <div className="stage-cfg-row">
              <div>
                <strong style={{ fontSize: 13 }}>对话子代理（按需 Fork）</strong>
                <div className="muted" style={{ fontSize: 11 }}>
                  推荐：沿用主模型 · medium
                </div>
              </div>
              <ModelComboBox
                value={draft.chatSubagentModel}
                onChange={(v) => setDraft((p) => ({ ...p, chatSubagentModel: v }))}
                fetchedModels={draft.fetchedModels}
                placeholder={inheritPh}
                allowInherit
              />
              <select
                className="select"
                value={draft.chatSubagentEffort}
                onChange={(e) => setDraft((p) => ({ ...p, chatSubagentEffort: e.target.value as EffortLevel }))}
              >
                {EFFORT_LEVELS.map((lv) => (
                  <option key={lv.id} value={lv.id}>
                    {lv.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
              <strong style={{ fontSize: 15 }}>4. 分阶段默认模型与推理复杂度（U1–U5）</strong>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  const stageEfforts = { ...draft.stageEfforts };
                  STAGES.forEach((s) => {
                    stageEfforts[s.id] = s.recEffort;
                  });
                  const gateEfforts = { ...draft.gateEfforts };
                  GATE_ROLES.forEach((r) => {
                    gateEfforts[r.key] = r.rec;
                  });
                  setDraft((p) => ({
                    ...p,
                    chatSubagentEffort: "medium",
                    stageEfforts,
                    gateEfforts,
                  }));
                }}
              >
                恢复推荐值
              </button>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
              {STAGES.map((s) => (
                <div key={s.id} className="stage-cfg-row">
                  <div>
                    <strong style={{ fontSize: 13 }}>
                      {s.num} {s.title} ({s.id})
                    </strong>
                    <div className="muted" style={{ fontSize: 11 }}>
                      推荐强度：{s.recEffort}
                    </div>
                  </div>
                  <ModelComboBox
                    value={draft.stageModels[s.id] || ""}
                    onChange={(v) =>
                      setDraft((p) => ({ ...p, stageModels: { ...p.stageModels, [s.id]: v } }))
                    }
                    fetchedModels={draft.fetchedModels}
                    placeholder={inheritPh}
                    allowInherit
                  />
                  <select
                    className="select"
                    value={draft.stageEfforts[s.id] || s.recEffort}
                    onChange={(e) =>
                      setDraft((p) => ({
                        ...p,
                        stageEfforts: { ...p.stageEfforts, [s.id]: e.target.value as EffortLevel },
                      }))
                    }
                  >
                    {EFFORT_LEVELS.map((lv) => (
                      <option key={lv.id} value={lv.id}>
                        {lv.label}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 11 }}>
            <strong style={{ fontSize: 15 }}>5. 门禁与审校子角色推理复杂度</strong>
            <div className="grid-2">
              {GATE_ROLES.map((r) => (
                <div key={r.key} className="gate-cfg-row">
                  <div>
                    <div style={{ fontWeight: 600 }}>{r.label}</div>
                    <div className="muted" style={{ fontSize: 11 }}>
                      推荐：{r.rec}
                    </div>
                  </div>
                  <select
                    className="select"
                    style={{ width: 142, flexShrink: 0 }}
                    value={draft.gateEfforts[r.key] || r.rec}
                    onChange={(e) =>
                      setDraft((p) => ({
                        ...p,
                        gateEfforts: { ...p.gateEfforts, [r.key]: e.target.value as EffortLevel },
                      }))
                    }
                  >
                    {EFFORT_LEVELS.map((lv) => (
                      <option key={lv.id} value={lv.id}>
                        {lv.label}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
