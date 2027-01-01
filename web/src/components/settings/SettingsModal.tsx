/* Scoped model drafts and local machine settings share navigation, not persistence. */

import { useCallback, useEffect, useRef, useState } from "react";
import { DEFAULT_CONTESTS, THEMES } from "../../data/constants";
import { updateWorkspaceTeamNumber } from "../../api/client";
import { teamNumberHint, validTeamNumber } from "../../lib/newSessionDraft";
import { visionConfigIssue } from "./slotHelpers";
import { useStudio } from "../../state/StudioContext";
import { STAGES } from "../../data/constants";
import type { ConfirmMode, ModelSettings } from "../../types/studio";
import { StyledSelect } from "../common/StyledSelect";
import { useModalA11y } from "../../hooks/useModalA11y";
import { CustomMcpPanel } from "./CustomMcpPanel";
import { RuntimePanel } from "./RuntimePanel";
import { LatexPackageSettingsModal } from "./LatexPackageSettingsModal";
import { Icon, type IconName } from "../common/Icon";
import {
  createEmptyModelConfigKeys,
  ModelConfigSections,
  type ModelConfigDraftKeys,
  type ModelPanel,
} from "./ModelConfigSections";

type Page = "general" | ModelPanel | "runtime" | "mcp";
const pages: Record<Page, [IconName, string, string]> = {
  general: ["settings", "常规偏好", "设置新建作品的默认选项，选择工作室的外观。"],
  primary: ["sparkle", "主模型与对话", "选择模型卡片或直接填写模型 ID，未单独指定的阶段沿用主模型。"],
  cards: ["card", "模型库", "卡片全局共享，修改会同步到使用该卡片的工作区。"],
  stages: ["split", "分阶段模型", "为 U1 到 U5 分别指定模型、推理强度和接口。"],
  figures: ["image", "绘图与视觉", "配置绘图画手、视觉审图和双盲复核模型。"],
  gates: ["shield-check", "审校强度", "按审校角色设置推理强度，推荐值显示在角色名称下方。"],
  runtime: ["window", "运行环境", "自动识别本机工具。路径更改用于后续任务，服务解释器保持不变。"],
  mcp: ["git-branch", "MCP 服务", "设置建模阶段可调用的工具服务。"],
};
const groups: [string, Page[]][] = [
  ["工作室", ["general"]],
  ["模型配置", ["primary", "cards", "stages", "figures", "gates"]],
  ["本机工具", ["runtime", "mcp"]],
];

export function SettingsModal() {
  const {
    view,
    theme,
    setTheme,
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

  const workspaceAvailable = view === "workbench" && Boolean(activeWork && !activeWork.isDemo);
  const [globalDefaults, setGlobalDefaults] = useState(false);
  const workspaceScoped = workspaceAvailable && !globalDefaults;
  const isEnglishTeamContest = workspaceScoped && (activeWork.contestId === "mcm" || activeWork.contestId === "apmcm");
  const sourceSettings = workspaceScoped ? activeModelSettings : modelSettings;

  const [page, setPage] = useState<Page>("general");
  const [runtimeEdit, setRuntimeEdit] = useState(false);
  const [mcpEdit, setMcpEdit] = useState(false);
  const [mcpBusy, setMcpBusy] = useState(false);
  const [runtimeBusy, setRuntimeBusy] = useState(false);
  const machineBusy = runtimeBusy || mcpBusy;
  const machineEdit = runtimeEdit || mcpEdit;
  const [packagesOpen, setPackagesOpen] = useState(false);
  const scroll = useRef<HTMLDivElement>(null);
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
  const defaultsDirty = !workspaceScoped && (outDir !== defaultOutputDir || contest !== defaultContest || mode !== defaultConfirmMode);
  const teamDirty = isEnglishTeamContest && teamNumberDraft.trim() !== savedTeamNumber;
  const invalidTeam = !validTeamNumber(teamNumberDraft);
  const formDirty = draftDirty || defaultsDirty;
  const hasChanges = formDirty || teamDirty || machineEdit;
  const changedGroups = Number(draftDirty) + Number(defaultsDirty) + Number(teamDirty) + Number(runtimeEdit) + Number(mcpEdit);
  const handleCloseSafe = useCallback(() => {
    if (saving || teamSaving || machineBusy) return;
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
  }, [askConfirm, closeSettings, hasChanges, saving, teamSaving, machineBusy]);
  const dialogRef = useModalA11y(settingsOpen, handleCloseSafe);

  useEffect(() => {
    if (settingsOpen) setTeamNumberDraft(activeWork?.teamNumber || "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settingsOpen, activeWork?.id, savedTeamNumber]);

  useEffect(() => {
    if (!settingsOpen) { setGlobalDefaults(false); setKeys(createEmptyModelConfigKeys()); return; }
    setPage(workspaceAvailable ? "primary" : "general");
    setRuntimeEdit(false);
    setRuntimeBusy(false);
    setMcpBusy(false);
    setMcpEdit(false);
    setPackagesOpen(false);
    setOutDir(defaultOutputDir);
    setContest(defaultContest);
    setMode(defaultConfirmMode);
    setDraft(sourceSettings);
    lastSyncedSourceRef.current = sourceSettings;
    setDraftDirty(false);
    setKeys(createEmptyModelConfigKeys());
    setResetSignal((n) => n + 1);
    if (workspaceAvailable && activeWork) {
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

  const syncedDefaults = useRef({ defaultOutputDir, defaultContest, defaultConfirmMode });
  useEffect(() => {
    const prior = syncedDefaults.current;
    syncedDefaults.current = { defaultOutputDir, defaultContest, defaultConfirmMode };
    if (!settingsOpen) return;
    setOutDir((value) => value === prior.defaultOutputDir ? defaultOutputDir : value);
    setContest((value) => value === prior.defaultContest ? defaultContest : value);
    setMode((value) => value === prior.defaultConfirmMode ? defaultConfirmMode : value);
  }, [defaultOutputDir, defaultContest, defaultConfirmMode, settingsOpen]);

  useEffect(() => {
    if (scroll.current) scroll.current.inert = saving;
  }, [saving]);

  useEffect(() => { scroll.current?.scrollTo({ top: 0 }); }, [page]);

  if (!settingsOpen) return null;

  const localPage = page === "runtime" || page === "mcp";
  const globalPage = localPage || page === "cards";
  const modelPage = page === "general" || page === "runtime" || page === "mcp" ? undefined : page;
  const visit = (next: Page) => {
    if (saving || teamSaving) return;
    if (machineEdit || machineBusy) {
      showToast(machineBusy ? "请等待本机设置操作完成" : "请先保存或取消当前编辑");
      return;
    }
    setPage(next);
  };

  const changeScope = (global: boolean) => {
    if (globalDefaults === global || saving || teamSaving) return;
    const apply = () => {
      const next = global ? modelSettings : activeModelSettings;
      setGlobalDefaults(global);
      setDraft(next);
      lastSyncedSourceRef.current = next;
      setDraftDirty(false);
      setKeys(createEmptyModelConfigKeys());
      setOutDir(defaultOutputDir);
      setContest(defaultContest);
      setMode(defaultConfirmMode);
      setTeamNumberDraft(savedTeamNumber);
      setResetSignal((n) => n + 1);
    };
    if (hasChanges) {
      askConfirm({ title: "切换设置范围？", body: "切换会丢弃当前范围内未保存的修改。", okText: "放弃并切换", onConfirm: apply });
    } else apply();
  };

  const profilePending = workspaceScoped && !activeWorkspaceProfileLoaded;

  const handleSave = async () => {
    if (saving || !formDirty || machineEdit || machineBusy) return;
    if (draftDirty && (!draft.primaryModel.trim() || !draft.baseUrl.trim())) {
      visit("primary");
      showToast("请填写主模型 ID 和请求地址");
      return;
    }
    const issue = draftDirty && visionConfigIssue(draft);
    if (issue) {
      visit("figures");
      showToast(issue);
      return;
    }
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
      defaultOutputDir: outDir.trim(),
      defaultContest: contest,
      defaultConfirmMode: mode,
      modelSettings: effectiveModelSettings,
      apiKey: keys.apiKey,
      routeApiKeys: { ...keys.routeApiKeys, ...keys.artistKeys },
      extraSecrets: {
        visionApiKey: keys.visionApiKey,
        visionSecondaryApiKey: keys.visionSecondaryApiKey,
      },
    };
    const ok = workspaceScoped && activeWork
      ? await saveWorkspaceSettings(activeWork.id, payload, { closeModal: false, successToast: "已保存当前工作区模型配置" })
      : await saveAllSettings(payload, { closeModal: false, saveDefaults: defaultsDirty, saveModel: draftDirty });
    if (ok) {
      setDraftDirty(false);
      setKeys(createEmptyModelConfigKeys());
      if (!teamDirty) closeSettings();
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
        <aside className="pref-rail">
          <div className="pref-title"><Icon name="settings" size={20}/> 设置</div>
          <nav aria-label="设置分类">
            {groups.map(([group, items]) => (
              <div key={group}>
                <div className="pref-group">{group}</div>
                {items.map((id) => (
                  <button key={id} type="button" aria-label={pages[id][1]} aria-current={id === page ? "page" : undefined}
                    onClick={() => visit(id)}>
                    <Icon name={pages[id][0]} size={16}/>{pages[id][1]}
                    {id === "cards" && <small>{modelCards.length}</small>}
                  </button>
                ))}
              </div>
            ))}
          </nav>
          <div className="pref-mobile-select">
            <StyledSelect ariaLabel="设置分类" value={page} onChange={(next) => visit(next as Page)}
              options={groups.flatMap(([, ids]) => ids.map((id) => ({ value: id, label: pages[id][1] })))}/>
          </div>
        </aside>
        <div className="pref-main">
          <header className="pref-header">
            <div className="pref-heading-text">
              <div className="pref-line">
                <h2 id="pref-heading">{pages[page][1]}</h2>
                <span className="pref-scope">
                  {localPage ? "本机共享" : page === "cards" ? "全局共享" : !workspaceScoped ? "全局默认" :
                    page === "general" ? "当前工作区" : profilePending ? "加载中" : activeWorkspaceHasOverride ? "工作区独立配置" : "沿用全局默认"}
                </span>
              </div>
              <p>{workspaceScoped && page === "general" ? `当前作品 · ${activeWork.name}` : pages[page][2]}</p>
            </div>
            {workspaceAvailable && !globalPage && (
              <div className="pref-scopes" role="group" aria-label="设置范围">
                <button type="button" aria-pressed={workspaceScoped} onClick={() => changeScope(false)}>当前作品</button>
                <button type="button" aria-pressed={globalDefaults} onClick={() => changeScope(true)}>全局默认</button>
              </div>
            )}
            <button type="button" className="btn btn-ghost btn-icon" aria-label="关闭设置"
              disabled={saving || teamSaving || machineBusy} onClick={handleCloseSafe}><Icon name="x" size={16}/></button>
          </header>
          <div ref={scroll} className="settings-modal-body" role="region" aria-labelledby="pref-heading">
            {workspaceScoped && !globalPage && page !== "general" && (
              <div className="scope-legend"><b>当前作品</b><span>{activeWork.name}</span></div>
            )}
            {page === "stages" && (
              <div className="route-ruler" aria-label="各阶段生效模型">
                {STAGES.map((stage) => {
                  const override = draft.stageModels[stage.id];
                  return <div key={stage.id}>
                    <b>{stage.id}　{stage.title}</b>
                    <span>{profilePending ? "正在读取配置…" : override || draft.primaryModel || "尚未选择模型"}</span>
                    {!profilePending && <small>{override ? "指定模型" : "继承主模型"} · {draft.stageEfforts[stage.id] || stage.recEffort}</small>}
                  </div>;
                })}
              </div>
            )}
          {page === "general" && <>
          {!workspaceScoped && (
            <div className="card pref-section">
              <strong><Icon name="folder-open" size={16} /> 新建作品</strong>
              <div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 5 }}>默认产物保存目录</div>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="input mono" aria-label="默认产物保存目录"
                    placeholder="默认使用项目 workspaces 目录" value={outDir} onChange={(e) => setOutDir(e.target.value)} />
                  <button type="button" className="btn" onClick={() => openDirPicker("settings", setOutDir, outDir)}>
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

          {workspaceScoped && (
            <div className="card pref-section">
              <div className="pref-line">
                <strong><Icon name="formula" size={16}/> 论文排版</strong>
                <button type="button" className="btn btn-sm" onClick={() => setPackagesOpen(true)}>LaTeX 宏包</button>
              </div>
              <small>选择这篇论文的可选宏包，查看写作示例及正文中的引用位置。</small>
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
                  aria-invalid={invalidTeam}
                  disabled={teamSaving}
                  placeholder="如 1234567"
                  maxLength={32}
                  style={{ maxWidth: 220, flex: 1 }}
                  value={teamNumberDraft}
                  onChange={(e) => setTeamNumberDraft(e.target.value)}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={teamSaving || invalidTeam || !teamDirty}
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
                {invalidTeam && <small role="alert">{teamNumberHint}</small>}
              </div>
            </div>
          )}

          <div className="card pref-section">
            <div className="pref-line">
              <strong><Icon name="palette" size={16} /> 界面主题</strong>
              <small>立即应用到此浏览器</small>
            </div>
            <div className="pref-themes">
              {THEMES.map((option) => (
                <button key={option.id} type="button" aria-pressed={theme === option.id}
                  onClick={() => setTheme(option.id)}>
                  <span className="pref-mini" style={{ background: option.bg, color: option.dot }}>
                    <i style={{ background: option.surface }} /><i style={{ background: option.surface }} />
                    {theme === option.id && <b><Icon name="check" size={11}/></b>}
                  </span>{option.label}
                </button>
              ))}
            </div>
          </div>
          </>}
          {page === "mcp" && (
            <CustomMcpPanel
              projectId={workspaceAvailable ? activeWork.id : undefined}
              locked={runtimeEdit || runtimeBusy}
              onEditing={setMcpEdit}
              onBusy={setMcpBusy}
            />
          )}
          <RuntimePanel page={localPage ? page : null} onEditing={setRuntimeEdit} onBusy={setRuntimeBusy}
            onVisit={visit} locked={mcpEdit || mcpBusy} />
          {modelPage && <ModelConfigSections
            key={workspaceScoped ? activeWork.id : "global"}
            panel={modelPage}
            projectId={workspaceScoped ? activeWork.id : undefined}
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
            sectionNumbers={{ cards: "", routing: "", gates: "" }}
            resetSignal={resetSignal}
            onMutateConfig={() => setDraftDirty(true)}
          />}
          </div>
          <footer className="pref-footer">
            {changedGroups > 0 && <span className="badge badge-brand">{changedGroups} 组更改</span>}
            <small role="status">
              {machineBusy ? "正在处理本机设置…" : machineEdit ? "当前编辑需单独保存" : teamDirty ? "队号需在常规偏好中单独写入论文" :
                formDirty ? (workspaceScoped ? "当前作品有未保存的更改" : "全局设置有未保存的更改") :
                page === "mcp" ? "服务在本机共享，按选定阶段加载" : localPage ? "环境配置单独保存，适用于所有工作区" :
                page === "cards" ? "模型卡片单独保存" : workspaceScoped ? `保存模型后仅用于「${activeWork.name}」` : "新作品和未单独配置的工作区沿用全局设置"}
            </small>
            <button type="button" className="btn" disabled={saving || teamSaving || machineBusy} onClick={handleCloseSafe}>
              {hasChanges ? "取消" : "完成"}
            </button>
            {((!globalPage && !(page === "general" && workspaceScoped)) || formDirty) && <button type="button" className="btn btn-primary"
              disabled={!formDirty || profilePending || saving || teamSaving || machineEdit || machineBusy} onClick={() => void handleSave()}>
              {saving ? "保存中…" : workspaceScoped ? "保存到当前工作区" : "保存全局设置"}
            </button>}
          </footer>
        </div>
        {packagesOpen && activeWork && <LatexPackageSettingsModal projectId={activeWork.id}
          onClose={() => setPackagesOpen(false)} onSaved={showToast}/>}
      </div>
    </div>
  );
}
