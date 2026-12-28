/* Centered Settings modal delegating sections 2-4 to the shared ModelConfigSections component. */

import { useEffect, useState } from "react";
import { DEFAULT_CONTESTS } from "../../data/constants";
import { useStudio } from "../../state/StudioContext";
import type { ConfirmMode, ModelSettings } from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";
import { Icon } from "../common/Icon";
import {
  createEmptyModelConfigKeys,
  ModelConfigSections,
  type ModelConfigDraftKeys,
} from "./ModelConfigSections";

export function SettingsModal() {
  const {
    view,
    activeWork,
    settingsOpen,
    closeSettings,
    defaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    activeModelSettings,
    activeWorkspaceHasOverride,
    activeWorkspaceProfileLoaded,
    refreshWorkspaceModelProfile,
    saveAllSettings,
    saveWorkspaceSettings,
    modelCards,
    createModelCard,
    updateModelCard,
    removeModelCard,
    recommendedUnitEfforts,
    recommendedRoleEfforts,
    openDirPicker,
    showToast,
  } = useStudio();

  const workspaceScoped = view === "workbench" && Boolean(activeWork && !activeWork.isDemo);
  const sourceSettings = workspaceScoped ? activeModelSettings : modelSettings;

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(sourceSettings);
  const [draftDirty, setDraftDirty] = useState(false);
  const [keys, setKeys] = useState<ModelConfigDraftKeys>(createEmptyModelConfigKeys);
  const [resetSignal, setResetSignal] = useState(0);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(sourceSettings);
    setDraftDirty(false);
    setKeys(createEmptyModelConfigKeys());
    setResetSignal((n) => n + 1);
    if (workspaceScoped && activeWork) {
      void refreshWorkspaceModelProfile(activeWork.id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsOpen]);

  useEffect(() => {
    if (settingsOpen && !draftDirty) setDraft(sourceSettings);
  }, [sourceSettings, settingsOpen, draftDirty]);

  useEffect(() => {
    if (settingsOpen) setOutDir(defaultOutputDir);
  }, [defaultOutputDir, settingsOpen]);

  if (!settingsOpen) return null;

  const profilePending = workspaceScoped && !activeWorkspaceProfileLoaded;

  const handleSave = async () => {
    const effectiveModelSettings: ModelSettings = {
      ...draft,
      primaryModel: draft.primaryModel.trim() || sourceSettings.primaryModel,
      baseUrl: draft.baseUrl.trim() || sourceSettings.baseUrl,
    };
    const payload = {
      defaultOutputDir: outDir.trim() || defaultOutputDir,
      defaultContest: contest,
      defaultConfirmMode: mode,
      modelSettings: effectiveModelSettings,
      apiKey: keys.apiKey,
      routeApiKeys: { ...keys.routeApiKeys, ...keys.artistKeys },
      extraSecrets: {
        imageGenApiKey: keys.imageGenApiKey,
        visionApiKey: keys.visionApiKey,
        visionSecondaryApiKey: keys.visionSecondaryApiKey,
      },
    };
    if (workspaceScoped && activeWork) {
      await saveWorkspaceSettings(activeWork.id, payload, { successToast: "已保存当前工作区模型配置" });
    } else {
      await saveAllSettings(payload);
    }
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
          <strong style={{ fontSize: 16, fontFamily: "var(--font-display)" }}><Icon name="settings" size={12} /> 设置</strong>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={profilePending}
              title={profilePending ? "正在加载当前工作区模型配置…" : ""}
              onClick={() => void handleSave()}
            >
              {workspaceScoped ? "保存到当前工作区" : "保存全部设置"}
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              title="关闭"
              aria-label="关闭设置"
              onClick={closeSettings}
            >
              <Icon name="x" size={12} />
            </button>
          </div>
        </div>

        <div className="settings-modal-body">
          <div
            className="card"
            style={{
              padding: "10px 14px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 10,
              flexWrap: "wrap",
              borderColor: workspaceScoped ? "var(--brand-border)" : undefined,
              background: workspaceScoped ? "var(--brand-soft)" : undefined,
            }}
          >
            <div style={{ minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: 13 }}>
                {workspaceScoped ? `当前工作区：${activeWork.name}` : "全局默认配置"}
              </div>
              <div className="muted" style={{ fontSize: 11.5, marginTop: 2 }}>
                {workspaceScoped
                  ? profilePending
                    ? "正在加载当前工作区的模型配置…"
                    : activeWorkspaceHasOverride
                      ? "下方模型、接口与推理配置仅作用于当前工作区；其他项目互不影响。"
                      : "当前工作区仍沿用全局默认模型配置；保存后会为当前工作区创建独立配置，不影响其他项目。"
                  : "下方模型与接口配置作为全局默认，作用于新建会话及未设置独立配置的工作区。"}
              </div>
            </div>
            {workspaceScoped && (
              <span className={`badge ${activeWorkspaceHasOverride ? "badge-brand" : "badge-gray"}`}>
                {activeWorkspaceHasOverride ? "工作区独立配置" : "沿用全局默认"}
              </span>
            )}
          </div>

          {/* 1. Output & Contest Defaults (global-only; avoid showing CUMCM defaults inside an MCM workspace settings dialog) */}
          {!workspaceScoped && (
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
                  <StyledSelect
                    value={contest}
                    options={DEFAULT_CONTESTS.map((c) => ({ value: c.id, label: c.name }))}
                    onChange={setContest}
                    ariaLabel="默认赛事模板"
                  />
                </div>
                <div>
                  <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认推进方式</div>
                  <StyledSelect
                    value={mode}
                    options={[
                      { value: "manual", label: "关键节点人工确认" },
                      { value: "auto", label: "全自动连续完成" },
                    ]}
                    onChange={(v) => setMode(v as ConfirmMode)}
                    ariaLabel="默认推进方式"
                  />
                </div>
              </div>
            </div>
          )}

          {/* 2-4. Shared Model Cards, Routing & Interfaces, Gate Efforts */}
          <ModelConfigSections
            draft={draft}
            setDraft={setDraft}
            keys={keys}
            setKeys={setKeys}
            fallbackPrimaryModel={sourceSettings.primaryModel}
            modelCards={modelCards}
            createModelCard={createModelCard}
            updateModelCard={updateModelCard}
            removeModelCard={removeModelCard}
            recommendedUnitEfforts={recommendedUnitEfforts}
            recommendedRoleEfforts={recommendedRoleEfforts}
            showToast={showToast}
            sectionNumbers={
              workspaceScoped
                ? { cards: "1.", routing: "2.", gates: "3." }
                : { cards: "2.", routing: "3.", gates: "4." }
            }
            routingSubtitle={
              workspaceScoped
                ? "仅作用于当前工作区；其他工作区与全局默认互不干扰"
                : undefined
            }
            resetSignal={resetSignal}
            onMutateConfig={() => setDraftDirty(true)}
          />
        </div>
      </div>
    </div>
  );
}
