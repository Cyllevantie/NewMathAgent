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
    settingsOpen,
    closeSettings,
    defaultOutputDir,
    defaultContest,
    defaultConfirmMode,
    modelSettings,
    modelCards,
    createModelCard,
    updateModelCard,
    removeModelCard,
    recommendedUnitEfforts,
    recommendedRoleEfforts,
    saveAllSettings,
    openDirPicker,
    showToast,
  } = useStudio();

  const [outDir, setOutDir] = useState(defaultOutputDir);
  const [contest, setContest] = useState(defaultContest);
  const [mode, setMode] = useState<ConfirmMode>(defaultConfirmMode);
  const [draft, setDraft] = useState<ModelSettings>(modelSettings);
  const [keys, setKeys] = useState<ModelConfigDraftKeys>(createEmptyModelConfigKeys);
  const [resetSignal, setResetSignal] = useState(0);

  useEffect(() => {
    if (!settingsOpen) return;
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(modelSettings);
    setKeys(createEmptyModelConfigKeys());
    setResetSignal((n) => n + 1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsOpen]);

  useEffect(() => {
    if (settingsOpen) setOutDir(defaultOutputDir);
  }, [defaultOutputDir, settingsOpen]);

  if (!settingsOpen) return null;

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
      apiKey: keys.apiKey,
      routeApiKeys: { ...keys.routeApiKeys, ...keys.artistKeys },
      extraSecrets: {
        imageGenApiKey: keys.imageGenApiKey,
        visionApiKey: keys.visionApiKey,
        visionSecondaryApiKey: keys.visionSecondaryApiKey,
      },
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
          <strong style={{ fontSize: 16, fontFamily: "var(--font-display)" }}><Icon name="settings" size={12} /> 设置</strong>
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
              <Icon name="x" size={12} />
            </button>
          </div>
        </div>

        <div className="settings-modal-body">
          {/* 1. Output & Contest Defaults */}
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

          {/* 2-4. Shared Model Cards, Routing & Interfaces, Gate Efforts */}
          <ModelConfigSections
            draft={draft}
            setDraft={setDraft}
            keys={keys}
            setKeys={setKeys}
            fallbackPrimaryModel={modelSettings.primaryModel}
            modelCards={modelCards}
            createModelCard={createModelCard}
            updateModelCard={updateModelCard}
            removeModelCard={removeModelCard}
            recommendedUnitEfforts={recommendedUnitEfforts}
            recommendedRoleEfforts={recommendedRoleEfforts}
            showToast={showToast}
            sectionNumbers={{ cards: "2.", routing: "3.", gates: "4." }}
            resetSignal={resetSignal}
          />
        </div>
      </div>
    </div>
  );
}
