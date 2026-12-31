/* Centered Settings modal delegating sections 2-4 to the shared ModelConfigSections component. */

import { useCallback, useEffect, useRef, useState } from "react";
import { DEFAULT_CONTESTS } from "../../data/constants";
import { updateWorkspaceTeamNumber } from "../../api/client";
import { useStudio } from "../../state/StudioContext";
import type { ConfirmMode, ModelSettings } from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";
import { useModalA11y } from "../../hooks/useModalA11y";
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
    askConfirm,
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
    refreshBackendWorkspace,
  } = useStudio();

  const workspaceScoped = view === "workbench" && Boolean(activeWork && !activeWork.isDemo);
  const isEnglishTeamContest = workspaceScoped && (activeWork.contestId === "mcm" || activeWork.contestId === "apmcm");
  const sourceSettings = workspaceScoped ? activeModelSettings : modelSettings;

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(sourceSettings);
  const [draftDirty, setDraftDirty] = useState(false);
  const lastSyncedSourceRef = useRef<ModelSettings>(sourceSettings);
  const draftRef = useRef<ModelSettings>(draft);
  draftRef.current = draft;
  const [saving, setSaving] = useState(false);
  const backdropDownRef = useRef(false);
  const [keys, setKeys] = useState<ModelConfigDraftKeys>(createEmptyModelConfigKeys);
  const [resetSignal, setResetSignal] = useState(0);
  const [teamNumberDraft, setTeamNumberDraft] = useState("");
  const [teamSaving, setTeamSaving] = useState(false);
  const savedTeamNumber = activeWork?.teamNumber || "";
  const hasChanges = draftDirty || (
    workspaceScoped
      ? teamNumberDraft !== savedTeamNumber
      : outDir !== defaultOutputDir || contest !== defaultContest || mode !== defaultConfirmMode
  );
  const handleCloseSafe = useCallback(() => {
    if (saving || teamSaving) return;
    if (hasChanges) {
      askConfirm({
        title: "放弃未保存的设置？",
        body: "选择取消可返回设置继续编辑。",
        okText: "放弃更改",
        onConfirm: closeSettings,
      });
      return;
    }
    closeSettings();
  }, [askConfirm, closeSettings, hasChanges, saving, teamSaving]);
  const dialogRef = useModalA11y(settingsOpen, handleCloseSafe);

  useEffect(() => {
    if (settingsOpen) setTeamNumberDraft(activeWork?.teamNumber || "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsOpen, activeWork?.id]);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(sourceSettings);
    lastSyncedSourceRef.current = sourceSettings;
    setDraftDirty(false);
    setKeys(createEmptyModelConfigKeys());
    setResetSignal((n) => n + 1);
    if (workspaceScoped && activeWork) {
      void refreshWorkspaceModelProfile(activeWork.id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsOpen]);

  useEffect(() => {
    if (!settingsOpen) return;
    if (!draftDirty) {
      setDraft(sourceSettings);
      lastSyncedSourceRef.current = sourceSettings;
      return;
    }
    // Merge a late-arriving profile refresh without clobbering fields the user already edited.
    const prevSynced = lastSyncedSourceRef.current as unknown as Record<string, unknown>;
    const curDraft = draftRef.current as unknown as Record<string, unknown>;
    const nextSource = sourceSettings as unknown as Record<string, unknown>;
    const merged: Record<string, unknown> = { ...nextSource };
    for (const key of Object.keys(curDraft)) {
      if (curDraft[key] !== prevSynced[key]) merged[key] = curDraft[key];
    }
    const mergedDraft = merged as unknown as ModelSettings;
    setDraft(mergedDraft);
    lastSyncedSourceRef.current = sourceSettings;
  }, [sourceSettings, settingsOpen, draftDirty]);

  useEffect(() => {
    if (settingsOpen) setOutDir(defaultOutputDir);
  }, [defaultOutputDir, settingsOpen]);

  if (!settingsOpen) return null;

  const profilePending = workspaceScoped && !activeWorkspaceProfileLoaded;

  const handleSave = async () => {
    if (saving) return;
    setSaving(true);
    try {
      await handleSaveInner();
    } finally {
      setSaving(false);
    }
  };

  const handleSaveInner = async () => {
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
    const ok = workspaceScoped && activeWork
      ? await saveWorkspaceSettings(activeWork.id, payload, { closeModal: false, successToast: "已保存当前工作区模型配置" })
      : await saveAllSettings(payload, { closeModal: false });
    if (ok) {
      setDraftDirty(false);
      setKeys(createEmptyModelConfigKeys());
      closeSettings();
    }
  };

  return (
    <div
      className="modal-backdrop settings-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="设置"
      onMouseDown={(e) => {
        backdropDownRef.current = e.target === e.currentTarget;
      }}
      onClick={(e) => {
        const onBackdrop = e.target === e.currentTarget;
        const startedOnBackdrop = backdropDownRef.current;
        backdropDownRef.current = false;
        if (onBackdrop && startedOnBackdrop) handleCloseSafe();
      }}
    >
      <div ref={dialogRef} className="modal-card settings-modal-card" tabIndex={-1}>
        <div className="settings-modal-head">
          <strong style={{ fontSize: 16, fontFamily: "var(--font-display)" }}><Icon name="settings" size={12} /> 设置</strong>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={profilePending || saving}
              title={profilePending ? "正在加载当前工作区模型配置…" : ""}
              onClick={() => void handleSave()}
            >
              {saving ? "保存中…" : workspaceScoped ? "保存到当前工作区" : "保存全部设置"}
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              title="关闭"
              aria-label="关闭设置"
              onClick={handleCloseSafe}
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
                  <input className="input mono" aria-label="默认产物保存目录"
                    value={outDir} onChange={(e) => setOutDir(e.target.value)} />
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
                    ariaLabel={`默认赛事模板 · ${DEFAULT_CONTESTS.find((option) => option.id === contest)?.name || ""}`}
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
                    ariaLabel={mode === "auto" ? "默认推进方式 · 全自动连续完成" : "默认推进方式 · 关键节点人工确认"}
                  />
                </div>
              </div>
            </div>
          )}

          {isEnglishTeamContest && activeWork && (
            <div className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                <strong style={{ fontSize: 15 }}>参赛队号（Team Control Number）</strong>
                {!savedTeamNumber && (
                  <span className="badge badge-gray settings-team-warn">
                    未填写 · 论文抬头当前为占位 0000000
                  </span>
                )}
              </div>
              <div className="muted" style={{ fontSize: 12 }}>
                填入真实队号后点击右侧按钮，会直接改写 LaTeX 的 \TeamNumber、重编译并刷新产物 PDF，不会重跑建模阶段。
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <input
                  className="input mono"
                  aria-label="工作区参赛队号"
                  placeholder="如 1234567"
                  maxLength={32}
                  style={{ maxWidth: 220, flex: 1 }}
                  value={teamNumberDraft}
                  onChange={(e) => setTeamNumberDraft(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={teamSaving || teamNumberDraft.trim() === savedTeamNumber}
                  onClick={() => {
                    setTeamSaving(true);
                    void updateWorkspaceTeamNumber(activeWork.id, teamNumberDraft)
                      .then(async (res) => {
                        showToast(res.note || "队号已更新");
                        await refreshBackendWorkspace(activeWork.id);
                      })
                      .catch((err: unknown) => showToast(`队号同步失败：${err instanceof Error ? err.message : String(err)}`))
                      .finally(() => setTeamSaving(false));
                  }}
                >
                  {teamSaving ? "正在写入并重编译…" : "写入论文并刷新 PDF"}
                </button>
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
              isEnglishTeamContest
                ? { cards: "2.", routing: "3.", gates: "4." }
                : workspaceScoped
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
