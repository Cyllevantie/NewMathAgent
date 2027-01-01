import { FigureCompare } from "../../design/FigureCompare";
/* Free-moving, resizable Floating History Window: inspect all historical versions, enlarge any version, open any version in Workbench, or regenerate based on any version. */

import { useEffect, useRef, useState } from "react";
import { fetchFigureCandidates, selectFigureCandidate } from "../../api/figuresApi";
import { type CandidatesModalTarget, useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
import type { FigureCandidateItem } from "../../types/figures";
import { FloatingWindowFrame } from "../windows/FloatingWindowFrame";
import { Icon } from "../common/Icon";

function formatVersionTime(iso?: string): string {
  if (!iso) return "";
  try {
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return "";
    return dt.toLocaleString("zh-CN", { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
  } catch {
    return "";
  }
}

function FigureHistoryWindow({ target, index }: { target: CandidatesModalTarget; index: number }) {
  const fs = useFigureStudio();
  const studio = useStudio();

  const [loading, setLoading] = useState(false);
  const [comparisonId, setComparisonId] = useState("");
  const [switchingVerId, setSwitchingVerId] = useState("");
  const [versions, setVersions] = useState<FigureCandidateItem[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState("");
  const loadedKeyRef = useRef("");
  const [rect, setRect] = useState(() => {
    const vw = typeof window !== "undefined" ? window.innerWidth : 1280;
    const vh = typeof window !== "undefined" ? window.innerHeight : 860;
    const w = Math.min(920, Math.max(580, Math.round(vw * 0.72)));
    const h = Math.min(680, Math.max(440, Math.round(vh * 0.78)));
    const step = index % 6;
    const baseX = Math.max(24, Math.round((vw - w) / 2) + (step - 1) * 32);
    const baseY = Math.max(28, Math.round((vh - h) / 2) + (step - 1) * 26);
    return {
      x: Math.max(20, Math.min(Math.max(20, vw - w - 20), baseX)),
      y: Math.max(24, Math.min(Math.max(24, vh - h - 20), baseY)),
      w,
      h,
      z: studio.allocateWinZ(),
    };
  });

  const targetKey = `${target.workId}:${target.figId}`;
  const figRefreshTick = fs.historyRefreshMap[targetKey] || 0;

  useEffect(() => {
    setComparisonId("");
    setSwitchingVerId("");
    setError("");
  }, [targetKey]);

  useEffect(() => {
    setRect((prev) => ({ ...prev, z: studio.allocateWinZ() }));
  }, [targetKey, target.focusNonce, studio.allocateWinZ]);

  useEffect(() => {
    let alive = true;
    const switchedTarget = loadedKeyRef.current !== targetKey;
    if (switchedTarget) {
      setVersions([]);
      setSelectedId("");
      setLoading(true);
    }
    setError("");
    fetchFigureCandidates(target.workId, target.figId)
      .then((res) => {
        if (!alive) return;
        loadedKeyRef.current = targetKey;
        setVersions(res.candidates || []);
        setSelectedId(res.selected_candidate || "");
      })
      .catch((err) => {
        if (!alive) return;
        setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (alive) setLoading(false);
      });
    return () => {
      alive = false;
    };
  }, [target.workId, target.figId, targetKey, figRefreshTick]);

  const regenKey = `${target.workId}:${target.figId}`;
  const regenState = fs.regeneratingFigs[regenKey];
  const regenBaseId = regenState?.baseArtistId || "";
  const isRegening = Boolean(regenState);
  const regenLabel = regenState && regenState.elapsedSec > 0 ? `生成中 ${regenState.elapsedSec}s` : "生成中...";
  const selectBusy = Boolean(switchingVerId);

  const targetWork = studio.works.find((w) => w.id === target.workId);
  const isPipelineRunning = targetWork?.status === "running";
  const selectedVersion = versions.find((version) => version.artist_id === selectedId) || versions.find((version) => version.selected);
  const comparedVersion = versions.find((version) => version.artist_id === comparisonId);
  const referenceUrl = selectedVersion?.preview_url || targetWork?.figures.find((figure) => figure.id === target.figId)?.previewUrl;

  useEffect(() => {
    if (comparisonId && (selectedId === comparisonId || selectedVersion?.artist_id === comparisonId)) {
      setComparisonId("");
    }
  }, [comparisonId, selectedId, selectedVersion?.artist_id]);


  const handleSelect = async (verId: string) => {
    setSwitchingVerId(verId);
    setError("");
    try {
      const res = await selectFigureCandidate(target.workId, target.figId, verId);
      const nextSelected = res.selected_candidate || (res.ok ? verId : "");
      if (res.ok || res.selected_candidate) {
        setSelectedId(nextSelected);
        setVersions((prev) => prev.map((v) => ({ ...v, selected: v.artist_id === nextSelected })));
        fs.bumpFigureHistory(target.workId, target.figId);
      }
      fs.invalidateWorkbenchFigure(target.workId, target.figId);
      void studio.refreshBackendWorkspace(target.workId);
      studio.showToast(res.paper_synced ? "已切换论文配图版本，并同步重编译成品论文" : `已切换版本但论文未同步完成：${res.paper_sync_note || "请稍后重试同步"}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSwitchingVerId("");
    }
  };

  const handleRegenerateFrom = async (baseArtistId?: string, baseLabel?: string) => {
    setError("");
    try {
      const targetWorkItem = studio.works.find((w) => w.id === target.workId) || studio.activeWork;
      const workFig = targetWorkItem.figures.find((f) => f.id === target.figId);
      const res = await fs.regenerateWorkFigure(target.workId, target.figId, {
        title: target.title,
        section: workFig?.section || "",
        caption: workFig?.caption || target.title,
        paletteId: workFig?.palette || target.paletteId || fs.activePaletteId,
        baseArtistId,
        baseLabel,
      });
      if (res) {
        setVersions(res.candidates || []);
        setSelectedId(res.selected_candidate || "");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleEnlargeVersion = (ver: FigureCandidateItem, label: string) => {
    if (!ver.preview_url) return;
    studio.openViewer({
      id: `hist-${target.workId}-${target.figId}-${ver.artist_id}`,
      kind: "figure",
      projectId: target.workId,
      figId: target.figId,
      artistId: ver.artist_id,
      title: `${target.title} · ${label}`,
      previewUrl: ver.preview_url,
      caption: label,
      sourceFile: ver.png_path || ver.pdf_path || "",
      sourcePath: ver.png_path || ver.pdf_path || "",
      palette: ver.palette_id || target.paletteId,
      tplId: target.tplId,
    });
  };

  const openVersionInWorkbench = (ver: FigureCandidateItem) => {
    const targetWorkItem = studio.works.find((w) => w.id === target.workId) || studio.activeWork;
    const workFig = targetWorkItem.figures.find((f) => f.id === target.figId);
    fs.closeCandidatesModal(targetKey);
    const figToOpen = workFig || {
      id: target.figId,
      file: `figures/${target.figId}.png`,
      stage: "论文配图",
      section: "",
      format: "PNG",
      size: "",
      title: target.title,
      tplId: target.tplId || "",
      palette: target.paletteId || "blue",
      caption: target.title,
    };
    void fs.openWorkFigureInWorkbench(target.workId, figToOpen, true, ver.artist_id);
  };

  return (
    <FloatingWindowFrame
      winType="panel"
      winId={`history-${target.workId}-${target.figId}`}
      icon={<Icon name="archive" size={14} />}
      title={`历史绘图 · ${target.title}`}
      x={rect.x}
      y={rect.y}
      w={rect.w}
      h={rect.h}
      z={rect.z}
      onFocus={() => setRect((prev) => ({ ...prev, z: studio.allocateWinZ() }))}
      onRectCommit={(patch) => setRect((prev) => ({ ...prev, ...patch }))}
      onClose={() => fs.closeCandidatesModal(targetKey)}
    >
      <div className="history-win-root">
        {(isRegening || selectBusy || error) && (
          <div style={{ display: "flex", flexDirection: "column", gap: 6, flexShrink: 0 }}>
            {(isRegening || selectBusy) && (
              <div
                style={{
                  padding: "7px 12px",
                  borderRadius: 7,
                  background: "var(--brand-soft)",
                  color: "var(--brand)",
                  fontSize: 12,
                  fontWeight: 500,
                }}
              >
                <Icon name="hourglass" size={12} /> {" "}
                {selectBusy
                  ? "正在切换论文配图版本..."
                  : `正在基于当前图保持原尺寸重新生成新版本${regenState && regenState.elapsedSec > 0 ? `（已耗时 ${regenState.elapsedSec}s）` : ""}，请稍候...`}
              </div>
            )}
            {error && (
              <div
                style={{
                  padding: "7px 12px",
                  borderRadius: 7,
                  background: "var(--err-callout-bg, var(--red-soft))",
                  color: "var(--err-callout-fg, var(--red))",
                  border: "1px solid var(--red-border)",
                  fontSize: 12,
                }}
              >
                {error}
              </div>
            )}
          </div>
        )}

        <div style={{ flex: 1, minHeight: 0, overflowY: "auto", paddingRight: 2 }}>
          {!!referenceUrl && versions.some((version) => version.preview_url && version.artist_id !== selectedVersion?.artist_id) && (
            <section className="candidate-compare" aria-label="历史图件对照">
              <label>与当前采用对照
                <select className="select" aria-label="选择要对照的图件版本" value={comparedVersion && comparedVersion.artist_id !== selectedVersion?.artist_id ? comparisonId : ""}
                  onChange={(event) => setComparisonId(event.target.value)}>
                  <option value="">选择一个版本</option>
                  {versions.filter((version) => version.preview_url && version.artist_id !== selectedVersion?.artist_id).map((version) => (
                    <option key={version.artist_id} value={version.artist_id}>{version.artist_title || version.artist_id} · {formatVersionTime(version.generated_at)}</option>
                  ))}
                </select>
              </label>
              {comparedVersion?.preview_url && comparedVersion.artist_id !== selectedVersion?.artist_id &&
                <FigureCompare key={`${comparedVersion.artist_id}:${comparedVersion.preview_url}:${referenceUrl}`}
                  before={{ label: comparedVersion.artist_title || "先前版本", url: comparedVersion.preview_url }}
                  after={{ label: "当前采用", url: referenceUrl }} />}
            </section>
          )}
          {loading ? (
            <div className="muted" style={{ padding: 36, textAlign: "center" }}>
              正在载入历史绘图...
            </div>
          ) : versions.length === 0 ? (
            <div style={{ padding: 36, textAlign: "center", display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
              <div className="muted" style={{ fontSize: 13 }}>
                该图件暂无历史记录，可立即基于当前图生成 1 份新版本。
              </div>
              <button type="button" className="btn btn-primary" disabled={isRegening || isPipelineRunning} title={isPipelineRunning ? "主流程运行中暂不可重新生成" : ""} onClick={() => void handleRegenerateFrom()}>
                {isRegening ? <><Icon name="hourglass" size={12} /> {regenLabel}</> : <><Icon name="refresh" size={12} /> 重新生成</>}
              </button>
            </div>
          ) : (
            <div className="cand-grid">
              {versions.map((ver, idx) => {
                const isCur = ver.artist_id === selectedId || ver.selected;
                const isCardRegening = isRegening && (regenBaseId === ver.artist_id || (regenBaseId === "__active__" && isCur));
                const timeStr = formatVersionTime(ver.generated_at);
                const label = ver.artist_title || `版本 ${idx + 1}`;
                return (
                  <div
                    key={ver.artist_id}
                    className={`cand-card${isCur ? " selected" : ""}`}
                    data-drag-kind="figure"
                    data-drag-id={target.figId}
                    data-drag-work={target.workId}
                    data-drag-tpl={target.tplId || "flow-t001"}
                    data-drag-pal={ver.palette_id || target.paletteId}
                    data-drag-title={`${target.title} · ${label}`}
                    data-drag-file={`figures/${target.figId}.png`}
                    data-drag-preview={ver.preview_url || ""}
                    data-drag-artist={ver.artist_id}
                    data-drag-artist-label={label}
                  >
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                      <strong style={{ fontSize: 12.5 }} className="truncate">
                        {label}
                      </strong>
                      <div style={{ display: "flex", alignItems: "center", gap: 5, flexShrink: 0 }}>
                        {timeStr && (
                          <span className="muted" style={{ fontSize: 10.5 }}>
                            {timeStr}
                          </span>
                        )}
                        {isCur && <span className="badge badge-brand">当前采用</span>}
                      </div>
                    </div>
                    <div
                      className={`cand-preview${ver.preview_url ? " cand-preview-clickable" : ""}`}
                      role={ver.preview_url ? "button" : undefined}
                      tabIndex={ver.preview_url ? 0 : undefined}
                      aria-label={ver.preview_url ? "放大预览 " + label : undefined}
                      onKeyDown={ver.preview_url ? (event) => {
                        if (event.key === "Enter" || event.key === " ") {
                          event.preventDefault();
                          handleEnlargeVersion(ver, label);
                        }
                      } : undefined}
                      title={ver.preview_url ? "点击放大查看 · 长按可拖入左侧对话框带描述重新生成" : undefined}
                      onClick={() => {
                        if (studio.suppressNextClickRef.current) return;
                        handleEnlargeVersion(ver, label);
                      }}
                    >
                      {ver.preview_url ? (
                        <img src={ver.preview_url} alt={label} />
                      ) : (
                        <span style={{ color: "#475569", fontSize: 12 }}>无预览图</span>
                      )}
                    </div>
                    <div className="cand-card-actions">
                      <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                        <button
                          type="button"
                          className="btn btn-xs"
                          onClick={() => openVersionInWorkbench(ver)}
                        >
                          <Icon name="pencil" size={12} /> 进图工作台
                        </button>
                        <button
                          type="button"
                          className={`btn btn-xs${isCardRegening ? " btn-regenerating" : ""}`}
                          disabled={isRegening || selectBusy || isPipelineRunning}
                          title={isPipelineRunning ? "主流程运行中暂不可重新生成" : selectBusy ? "正在切换版本并重编译论文，请稍候" : "基于此历史版本重新生成 1 份新版本并追加到历史绘图（同时同步上下文到左侧对话框）"}
                          onClick={() => void handleRegenerateFrom(ver.artist_id, label)}
                        >
                          {isCardRegening ? <><Icon name="hourglass" size={12} /> {regenLabel}</> : <><Icon name="refresh" size={12} /> 重新生成</>}
                        </button>
                      </div>
                      <button
                        type="button"
                        className={`btn btn-xs${isCur ? "" : " btn-primary"}`}
                        disabled={selectBusy || isCur || isPipelineRunning}
                        title={isPipelineRunning ? "主流程运行中暂不可切换版本" : selectBusy ? "正在切换版本并重编译 LaTeX（约数十秒）…" : "切换为该历史版本并重编译论文"}
                        onClick={() => void handleSelect(ver.artist_id)}
                      >
                        {switchingVerId === ver.artist_id ? "切换中（含论文重编译）..." : isCur ? "已采用" : "切换为此版本"}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </FloatingWindowFrame>
  );
}

export function FigureCandidatesModal() {
  const fs = useFigureStudio();
  const studio = useStudio();
  if (!fs.candidatesModals.length) return null;
  const visibleModals = fs.candidatesModals.filter((target) =>
    studio.works.some((w) => w.id === target.workId),
  );
  if (!visibleModals.length) return null;
  return (
    <>
      {visibleModals.map((target, idx) => (
        <FigureHistoryWindow
          key={`${target.workId}:${target.figId}`}
          target={target}
          index={idx}
        />
      ))}
    </>
  );
}
