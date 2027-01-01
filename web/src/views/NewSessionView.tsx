/* New modeling session wizard with per-workspace model/effort overrides and save-as-default support. */

import { useEffect, useRef, useState } from "react";
import { StyledSelect } from "../components/common/StyledSelect";
import {
  createEmptyModelConfigKeys,
  ModelConfigSections,
  type ModelConfigDraftKeys,
} from "../components/settings/ModelConfigSections";
import { DEFAULT_CONTESTS } from "../data/constants";
import {
  BASE_LATEX_PACKAGE_NOTE,
  LATEX_PACKAGE_CATEGORIES,
  LATEX_PACKAGE_OPTIONS,
  LATEX_PACKAGE_PRESETS,
} from "../data/latexPackages";
import { fmtBytes } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import type { ConfirmMode, DraftUploadItem, ModelSettings } from "../types/studio";
import { fetchLatexPackageOptions } from "../api/client";
import { Icon } from "../components/common/Icon";
import { LatexPackageShowcaseModal } from "../components/settings/LatexPackageShowcaseModal";

function SectionHead({
  step,
  title,
  collapsed,
  onToggle,
  extra,
}: {
  step: string;
  title: string;
  collapsed: boolean;
  onToggle: () => void;
  extra?: React.ReactNode;
}) {
  return (
    <div className="section-head-row" style={{ marginBottom: collapsed ? 0 : 8 }}>
      <div className="section-head-main">
        <span style={{ fontWeight: 600, fontSize: 13 }}>{step}. {title}</span>
        {extra}
      </div>
      <button
        type="button"
        className="section-collapse-btn"
        aria-expanded={!collapsed}
        title={collapsed ? `展开${title}` : `收起${title}`}
        onClick={onToggle}
      >
        {collapsed ? "展开" : "收起"}
        <Icon name={collapsed ? "chevron-down" : "chevron-up"} size={11} />
      </button>
    </div>
  );
}

export function NewSessionView() {
  const {
    draftUploads,
    setDraftUploads,
    newWorkName,
    setNewWorkName,
    newTeamNumber,
    setNewTeamNumber,
    newContest,
    setNewContest,
    newOutputDir,
    setNewOutputDir,
    newConfirmMode,
    setNewConfirmMode,
    defaultOutputDir,
    modelSettings,
    modelCards,
    createModelCard,
    updateModelCard,
    removeModelCard,
    recommendedUnitEfforts,
    recommendedRoleEfforts,
    saveAllSettings,
    openDirPicker,
    startNewModeling,
    showToast,
  } = useStudio();

  const folderInputRef = useRef<HTMLInputElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [fileConflicts, setFileConflicts] = useState<DraftUploadItem[]>([]);
  const [uploadFeedback, setUploadFeedback] = useState("");

  const [modelDraft, setModelDraft] = useState<ModelSettings>(modelSettings);
  const [modelKeys, setModelKeys] = useState<ModelConfigDraftKeys>(createEmptyModelConfigKeys);
  const [modelCustomized, setModelCustomized] = useState(false);
  const [resetSignal, setResetSignal] = useState(0);
  const [savingDefault, setSavingDefault] = useState(false);
  const [starting, setStarting] = useState(false);
  const [selectedLatexPackages, setSelectedLatexPackages] = useState<string[]>([]);
  const [pkgStatus, setPkgStatus] = useState<Record<string, { installed?: boolean | null; hasFallback?: boolean }>>({});
  const [previewPackageId, setPreviewPackageId] = useState<string | null>(null);
  const [collapsedSections, setCollapsedSections] = useState<Record<string, boolean>>({ "6": true });
  const isEnglishContest = newContest === "mcm" || newContest === "apmcm";
  const visibleLatexPackageOptions = LATEX_PACKAGE_OPTIONS;
  const visibleLatexPackageCategories = LATEX_PACKAGE_CATEGORIES;
  const visibleSelectedLatexPackages = selectedLatexPackages;
  const previewPackage = previewPackageId
    ? LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === previewPackageId) || null
    : null;

  const toggleLatexPackage = (id: string) => {
    setSelectedLatexPackages((prev) => {
      const opt = LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === id);
      if (!prev.includes(id)) {
        const next = new Set(prev);
        next.add(id);
        for (const req of opt?.requires || []) next.add(req);
        return LATEX_PACKAGE_OPTIONS.filter((pkg) => next.has(pkg.id)).map((pkg) => pkg.id);
      }
      // Removing a package also removes packages that solely depend on it (e.g. mathtools is independent, keep it).
      const dependents = LATEX_PACKAGE_OPTIONS.filter((pkg) => pkg.requires?.includes(id)).map((pkg) => pkg.id);
      return prev.filter((item) => item !== id && !dependents.includes(item));
    });
  };
  const applyLatexPreset = (presetId: string) => {
    const preset = LATEX_PACKAGE_PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    const set = new Set(preset.packages);
    for (const id of preset.packages) {
      const opt = LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === id);
      for (const req of opt?.requires || []) set.add(req);
    }
    setSelectedLatexPackages(LATEX_PACKAGE_OPTIONS.filter((pkg) => set.has(pkg.id)).map((pkg) => pkg.id));
  };
  const activeLatexPresetId = LATEX_PACKAGE_PRESETS.find((preset) => {
    if (preset.packages.length !== selectedLatexPackages.length) return false;
    return preset.packages.every((id) => selectedLatexPackages.includes(id));
  })?.id;
  const toggleSection = (key: string) => {
    setCollapsedSections((prev) => ({ ...prev, [key]: !prev[key] }));
  };
  const isCollapsed = (key: string) => Boolean(collapsedSections[key]);

  useEffect(() => {
    let cancelled = false;
    fetchLatexPackageOptions()
      .then((res) => {
        if (cancelled) return;
        const map: Record<string, { installed?: boolean | null; hasFallback?: boolean }> = {};
        for (const item of res.packages || []) {
          map[item.id] = { installed: item.installed, hasFallback: item.has_fallback };
        }
        setPkgStatus(map);
      })
      .catch(() => {
        /* ignore probe failure when offline */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!modelCustomized) {
      setModelDraft(modelSettings);
    }
  }, [modelCustomized, modelSettings]);

  const acceptFiles = (files: FileList | File[]) => {
    const names = new Set([...draftUploads, ...fileConflicts].map((file) => file.name));
    const added: DraftUploadItem[] = [];
    const conflicts: DraftUploadItem[] = [];
    for (const file of Array.from(files)) {
      const name = file.webkitRelativePath || file.name;
      const incoming = { name, size: fmtBytes(file.size), file };
      (names.has(name) ? conflicts : added).push(incoming);
      names.add(name);
    }
    setDraftUploads((prev) => [...prev, ...added]);
    setFileConflicts((prev) => [...prev, ...conflicts]);
    setUploadFeedback(`已添加 ${added.length} 个文件${conflicts.length ? `，${conflicts.length} 个同名待处理` : ""}`);
  };

  const resolveFileConflicts = (choice: "replace" | "both" | "skip") => {
    if (choice !== "skip") {
      setDraftUploads((previous) => {
        const byName = new Map(previous.map((file) => [file.name, file]));
        for (const incoming of fileConflicts) {
          let name = incoming.name;
          if (choice === "both" && byName.has(name)) {
            const dot = name.lastIndexOf(".");
            const split = dot > name.lastIndexOf("/") ? dot : name.length;
            let copy = 2;
            do {
              name = `${incoming.name.slice(0, split)} (${copy++})${incoming.name.slice(split)}`;
            } while (byName.has(name));
          }
          byName.set(name, { ...incoming, name });
        }
        return [...byName.values()];
      });
    }
    const action = { replace: "已替换", both: "已保留两份", skip: "已跳过" }[choice];
    setUploadFeedback(`${action} ${fileConflicts.length} 个同名文件`);
    setFileConflicts([]);
  };

  const buildEffectiveModelDraft = (): ModelSettings => ({
    ...modelDraft,
    primaryModel: modelDraft.primaryModel.trim() || modelSettings.primaryModel,
    baseUrl: modelDraft.baseUrl.trim() || modelSettings.baseUrl,
  });

  const handleResetModelToDefault = () => {
    setModelDraft(modelSettings);
    setModelKeys(createEmptyModelConfigKeys());
    setModelCustomized(false);
    setResetSignal((n) => n + 1);
    showToast("已恢复为设置中的默认模型配置");
  };

  const handleSaveAsDefault = async () => {
    if (savingDefault) return;
    setSavingDefault(true);
    try {
      const ok = await saveAllSettings(
        {
          defaultOutputDir: newOutputDir.trim() || defaultOutputDir,
          defaultContest: newContest,
          defaultConfirmMode: newConfirmMode,
          modelSettings: buildEffectiveModelDraft(),
          apiKey: modelKeys.apiKey,
          routeApiKeys: { ...modelKeys.routeApiKeys, ...modelKeys.artistKeys },
          extraSecrets: {
            visionApiKey: modelKeys.visionApiKey,
            visionSecondaryApiKey: modelKeys.visionSecondaryApiKey,
          },
        },
        { closeModal: false, successToast: "已将当前所有配置保存到默认配置" },
      );
      if (ok) {
        setModelKeys(createEmptyModelConfigKeys());
        setModelCustomized(false);
      }
    } finally {
      setSavingDefault(false);
    }
  };

  const handleStart = async () => {
    if (starting) return;
    if (draftUploads.length === 0) {
      showToast("请先在“上传赛题与数据文件”中上传至少一个题目文件，再开始建模。");
      return;
    }
    setStarting(true);
    try {
      const ok = await startNewModeling(
        modelCustomized
          ? {
              modelSettings: buildEffectiveModelDraft(),
              apiKey: modelKeys.apiKey,
              routeApiKeys: { ...modelKeys.routeApiKeys, ...modelKeys.artistKeys },
              extraSecrets: {
                    visionApiKey: modelKeys.visionApiKey,
                visionSecondaryApiKey: modelKeys.visionSecondaryApiKey,
              },
            }
          : null,
        visibleSelectedLatexPackages,
      );
      if (ok) {
        setModelCustomized(false);
        setModelKeys(createEmptyModelConfigKeys());
        setModelDraft(modelSettings);
        setSelectedLatexPackages([]);
        setPreviewPackageId(null);
        setResetSignal((n) => n + 1);
      }
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="new-session-page">
      <div className="scroll-page">
      <div className="page-inner" style={{ maxWidth: 980, display: "flex", flexDirection: "column", gap: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 12, flexWrap: "wrap" }}>
          <h1 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 24 }}>新建建模</h1>
          <span className="muted" style={{ fontSize: 12 }}>
            下方模型与推理配置默认沿用「设置」，按需修改仅作用于本次论文，支持多篇论文按不同配置并行运行
          </span>
        </div>

        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div>
            <SectionHead
              step="1"
              title="选择赛事模板"
              collapsed={isCollapsed("1")}
              onToggle={() => toggleSection("1")}
            />
            {!isCollapsed("1") && (
              <div className="grid-3">
                {DEFAULT_CONTESTS.map((c) => {
                  const picked = newContest === c.id;
                  return (
                    <button
                      key={c.id}
                      type="button"
                      className="card"
                      style={{
                        textAlign: "left",
                        cursor: "pointer",
                        padding: 13,
                        borderColor: picked ? "var(--brand)" : "var(--border)",
                        background: picked ? "var(--brand-soft)" : "var(--bg-surface)",
                      }}
                      onClick={() => setNewContest(c.id)}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 5 }}>
                        <strong style={{ fontSize: 13.5 }}>{c.short}</strong>
                        <span className={`badge ${picked ? "badge-brand" : "badge-gray"}`}>{c.lang}</span>
                      </div>
                      <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.45 }}>
                        {c.desc}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <div>
            <SectionHead
              step="2"
              title="上传赛题与数据文件"
              collapsed={isCollapsed("2")}
              onToggle={() => toggleSection("2")}
              extra={draftUploads.length > 0 ? (
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setDraftUploads([]); setFileConflicts([]); setUploadFeedback(""); }}>
                  清空列表
                </button>
              ) : undefined}
            />
            {!isCollapsed("2") && (
              <>
                <div
                  className={`dropzone${dragOver ? " is-drag-over" : ""}`}
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOver(true);
                  }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragOver(false);
                    const items = Array.from(e.dataTransfer.items);
                    if (items.some((it) => it.webkitGetAsEntry?.()?.isDirectory)) {
                      showToast("拖入的内容包含文件夹。请用“选择文件夹”上传整个目录，或单独拖入文件。");
                      return;
                    }
                    if (e.dataTransfer.files?.length) acceptFiles(e.dataTransfer.files);
                  }}
                >
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>拖拽赛题文件到此处，或点击下方按钮选择文件 / 文件夹</div>
                  <div className="muted" style={{ fontSize: 12, marginBottom: 10 }}>
                    支持 PDF 题干、CSV / Excel 附件、代码、图片，以及单个 .zip 赛题压缩包自动解包导入
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    multiple
                    style={{ display: "none" }}
                    onChange={(e) => {
                      if (e.target.files) acceptFiles(e.target.files);
                      e.target.value = "";
                    }}
                  />
                  <input
                    ref={folderInputRef}
                    type="file"
                    multiple
                    style={{ display: "none" }}
                    {...({ webkitdirectory: "" } as React.InputHTMLAttributes<HTMLInputElement>)}
                    onChange={(e) => {
                      if (e.target.files) acceptFiles(e.target.files);
                      e.target.value = "";
                    }}
                  />
                  <div style={{ display: "inline-flex", gap: 8 }}>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        fileInputRef.current?.click();
                      }}
                    >
                      选择文件
                    </button>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        folderInputRef.current?.click();
                      }}
                    >
                      选择文件夹
                    </button>
                  </div>
                </div>

                {uploadFeedback && <p className="muted" role="status">{uploadFeedback}</p>}
                {fileConflicts.length > 0 && (
                  <div className="upload-conflicts">
                    <strong>发现同名文件</strong>
                    <ul>{fileConflicts.map((file, index) => <li key={index}>{file.name} · {file.size}</li>)}</ul>
                    <div className="upload-conflict-actions">
                      <button type="button" className="btn btn-sm" onClick={() => resolveFileConflicts("replace")}>替换同名文件</button>
                      <button type="button" className="btn btn-sm" onClick={() => resolveFileConflicts("both")}>保留两份</button>
                      <button type="button" className="btn btn-sm" onClick={() => resolveFileConflicts("skip")}>跳过新版</button>
                    </div>
                  </div>
                )}
                <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
                  {draftUploads.map((f, idx) => (
                    <div
                      key={`${f.name}-${idx}`}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        padding: "7px 10px",
                        border: "1px solid var(--border)",
                        borderRadius: "var(--radius-sm)",
                        background: "var(--bg-surface)",
                        fontSize: 12.5,
                      }}
                    >
                      <span className="mono">
                        <Icon name="file" size={12} /> {f.name}
                        {draftUploads.length === 1 && f.name.toLowerCase().endsWith(".zip") && (
                          <span className="badge badge-brand" style={{ marginLeft: 8, fontSize: 10.5 }}>
                            ZIP 自动导入
                          </span>
                        )}
                      </span>
                      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <span className="muted mono">{f.size}</span>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => setDraftUploads(draftUploads.filter((_, i) => i !== idx))}
                        >
                          移除
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>

          <div className="grid-2">
            <div>
              <SectionHead
                step="3"
                title="作品名称"
                collapsed={isCollapsed("3")}
                onToggle={() => toggleSection("3")}
              />
              {!isCollapsed("3") && (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  <input
                    className="input"
                    aria-label="作品名称"
                    placeholder="例如：2026 美赛 C 题 · 城市微电网"
                    value={newWorkName}
                    onChange={(e) => setNewWorkName(e.target.value)}
                  />
                  {newContest !== "cumcm" && (
                    <div>
                      <input
                        className="input mono"
                        placeholder="参赛队号 Team Control Number（可选，美赛建议填写）"
                        aria-label="参赛队号（可选）"
                        value={newTeamNumber}
                        onChange={(e) => setNewTeamNumber(e.target.value)}
                      />
                      <div className="muted" style={{ fontSize: 11.5, marginTop: 4 }}>
                        美赛队号会写入论文抬头 Team Control Number 与交付 PDF 文件名；留空则文件名使用论文标题，不会用 0000000 作文件名。
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
            <div>
              <SectionHead
                step="4"
                title="推进方式"
                collapsed={isCollapsed("4")}
                onToggle={() => toggleSection("4")}
              />
              {!isCollapsed("4") && (
                <StyledSelect
                  value={newConfirmMode}
                  options={[
                    { value: "manual", label: "关键节点人工确认" },
                    { value: "auto", label: "全自动连续完成" },
                  ]}
                  onChange={(v) => setNewConfirmMode(v as ConfirmMode)}
                  ariaLabel={newConfirmMode === "auto" ? "推进方式 · 全自动连续完成" : "推进方式 · 关键节点人工确认"}
                />
              )}
            </div>
          </div>

          <div>
            <SectionHead
              step="5"
              title="保存位置"
              collapsed={isCollapsed("5")}
              onToggle={() => toggleSection("5")}
            />
            {!isCollapsed("5") && (
              <div style={{ display: "flex", gap: 8 }}>
                <input
                  className="input mono"
                  aria-label="保存位置"
                  value={newOutputDir}
                  onChange={(e) => setNewOutputDir(e.target.value)}
                />
                <button type="button" className="btn" onClick={() => openDirPicker("new")}>
                  浏览
                </button>
              </div>
            )}
          </div>

          <div>
            <SectionHead
              step="6"
              title="LaTeX 宏包（可选，默认关闭）"
              collapsed={isCollapsed("6")}
              onToggle={() => toggleSection("6")}
              extra={(
                <>
                  <span className={`badge ${visibleSelectedLatexPackages.length > 0 ? "badge-brand" : "badge-gray"}`}>
                    {visibleSelectedLatexPackages.length > 0 ? `已选 ${visibleSelectedLatexPackages.length} 个` : "不加载可选宏包"}
                  </span>
                  {visibleSelectedLatexPackages.length > 0 && (
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setSelectedLatexPackages([])}
                    >
                      清空选择
                    </button>
                  )}
                </>
              )}
            />
            {!isCollapsed("6") && (
              <>
                <div className="muted" style={{ fontSize: 11.5, lineHeight: 1.5, marginBottom: 10 }}>
                  {BASE_LATEX_PACKAGE_NOTE}
                  {isEnglishContest ? "" : "点击每项右侧「效果」可查看排版示例、适用场景与精确签名并直接开关。"}
                </div>
                <div className="latex-pkg-presets" style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center", marginBottom: 12 }}>
                  <span className="muted" style={{ fontSize: 11.5, fontWeight: 600, marginRight: 2 }}>一键组合：</span>
                  {LATEX_PACKAGE_PRESETS.map((preset) => {
                    const active = activeLatexPresetId === preset.id;
                    return (
                      <button
                        key={preset.id}
                        type="button"
                        className={`btn btn-sm ${active ? "btn-primary" : "btn-ghost"}`}
                        title={preset.description}
                        onClick={() => applyLatexPreset(preset.id)}
                      >
                        {preset.label}
                      </button>
                    );
                  })}
                </div>
                {visibleLatexPackageCategories.map((category) => {
                  const options = visibleLatexPackageOptions.filter((pkg) => pkg.category === category);
                  return (
                    <div key={category} style={{ marginBottom: 10 }}>
                      <div className="muted" style={{ fontSize: 11.5, fontWeight: 600, marginBottom: 6 }}>
                        {category}
                      </div>
                      <div className="latex-pkg-grid">
                        {options.map((pkg) => {
                          const checked = selectedLatexPackages.includes(pkg.id);
                          return (
                            <div key={pkg.id} className={`latex-pkg-card${checked ? " is-checked" : ""}`}>
                              <label className="latex-pkg-main">
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => toggleLatexPackage(pkg.id)}
                                />
                                <span style={{ minWidth: 0 }}>
                                  <span style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", fontSize: 12.5, fontWeight: 600 }}>
                                    {pkg.label}
                                    <span className="badge badge-gray" style={{ fontSize: 10, padding: "0 5px" }}>
                                      {pkg.packageName}
                                    </span>
                                    {pkg.requires?.length ? (
                                      <span className="muted" style={{ fontSize: 10.5, fontWeight: 400 }}>
                                        依赖 {pkg.requires.join("、")}
                                      </span>
                                    ) : null}
                                    {pkgStatus[pkg.id]?.installed === false ? (
                                      pkgStatus[pkg.id]?.hasFallback ? (
                                        <span className="badge badge-gray" style={{ fontSize: 9.5, padding: "1px 5px" }} title="本机 TeX 未安装该 .sty，模板已内置纯 LaTeX 等效实现，可直接选用">
                                          内置兜底
                                        </span>
                                      ) : (
                                        <span className="badge badge-yellow" style={{ fontSize: 9.5, padding: "1px 5px" }} title="本机 TeX 发行版未检测到该宏包，勾选后编译可能失败">
                                          本机未装
                                        </span>
                                      )
                                    ) : null}
                                  </span>
                                  <span className="muted" style={{ display: "block", fontSize: 11.5, lineHeight: 1.45, marginTop: 3 }}>
                                    {pkg.description}
                                  </span>
                                  {pkg.when ? (
                                    <span className="latex-pkg-when" style={{ display: "block", fontSize: 11, lineHeight: 1.45, marginTop: 3, opacity: 0.9 }}>
                                      <strong style={{ fontWeight: 600 }}>适用：</strong>
                                      {pkg.when}
                                    </span>
                                  ) : null}
                                </span>
                              </label>
                              <button
                                type="button"
                                className="latex-pkg-preview-btn"
                                aria-label={`查看 ${pkg.label} 的排版效果`}
                                title={`查看 ${pkg.label} 的排版效果`}
                                onClick={() => setPreviewPackageId(pkg.id)}
                              >
                                <Icon name="eye" size={12} /> 效果
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  );
                })}
              </>
            )}
          </div>
        </div>

        {/* 7-9. Per-Session Model Cards, Model Routing & Custom Interfaces, Gate & Sub-role Efforts */}
        <ModelConfigSections
          draft={modelDraft}
          setDraft={setModelDraft}
          keys={modelKeys}
          setKeys={setModelKeys}
          fallbackPrimaryModel={modelSettings.primaryModel}
          modelCards={modelCards}
          createModelCard={createModelCard}
          updateModelCard={updateModelCard}
          removeModelCard={removeModelCard}
          recommendedUnitEfforts={recommendedUnitEfforts}
          recommendedRoleEfforts={recommendedRoleEfforts}
          showToast={showToast}
          sectionNumbers={{ cards: "7.", routing: "8.", gates: "9." }}
          routingSubtitle="不修改则沿用「设置」默认配置；修改后仅应用于本次新建的论文，互不干扰"
          routingHeaderExtra={
            <>
              <span className={`badge ${modelCustomized ? "badge-brand" : "badge-gray"}`}>
                {modelCustomized ? "本次独立配置" : "沿用默认配置"}
              </span>
              {modelCustomized && (
                <button type="button" className="btn btn-sm" onClick={handleResetModelToDefault}>
                  恢复默认配置
                </button>
              )}
            </>
          }
          resetSignal={resetSignal}
          onMutateConfig={() => setModelCustomized(true)}
          collapsible
          initiallyCollapsed
        />

        <LatexPackageShowcaseModal
          option={previewPackage}
          checked={Boolean(previewPackage && selectedLatexPackages.includes(previewPackage.id))}
          onToggle={toggleLatexPackage}
          onClose={() => setPreviewPackageId(null)}
        />

      </div>
      </div>
      <div className="new-session-footer">
        <div className="card new-session-actions">
          <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn"
              disabled={savingDefault || starting}
              onClick={() => void handleSaveAsDefault()}
            >
              {savingDefault ? "保存中…" : "设为新任务默认值"}
            </button>
            <span className="muted" style={{ fontSize: 12 }}>
              保存赛事、路径、推进方式与模型为全局默认。宏包选择用于本次任务。
            </span>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            disabled={starting || savingDefault || draftUploads.length === 0 || fileConflicts.length > 0}
            title={draftUploads.length === 0 ? "请先上传题目附件（PDF/文本/表格或 .zip 赛题包）" : ""}
            onClick={() => void handleStart()}
          >
            {starting ? "创建中…" : <><Icon name="play" size={12} /> 开始建模并进入工作区</>}
          </button>
        </div>
      </div>
    </div>
  );
}
