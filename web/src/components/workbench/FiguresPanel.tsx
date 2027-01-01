/* Figures grid shared between the inline Figures tab and its detached floating window. */

import { fullPathOf } from "../../lib/format";
import { useFigureStudio } from "../../state/FigureStudioContext";
import { useStudio } from "../../state/StudioContext";
import type { FigureItem } from "../../types/studio";
import { DiagramSvg } from "../common/DiagramSvg";
import { Icon } from "../common/Icon";

export function FiguresPanel({ targetWork }: { targetWork?: import("../../types/studio").WorkItem } = {}) {
  const {
    activeWork: currentWork,
    atlasPalette,
    openFigureViewer,
    openFileLocation,
    suppressNextClickRef,
  } = useStudio();
  const activeWork = targetWork || currentWork;
  const figStudio = useFigureStudio();

  const handleRegenerateOne = async (f: FigureItem) => {
    try {
      await figStudio.regenerateWorkFigure(activeWork.id, f.id, {
        title: f.title,
        section: f.section,
        caption: f.caption,
        paletteId: f.palette || atlasPalette || figStudio.activePaletteId,
      });
    } catch {
      /* toast already shown in regenerateWorkFigure */
    }
  };

  if (activeWork.figures.length === 0) {
    return (
      <div className="card" style={{ padding: 28, textAlign: "center" }}>
        <div className="muted" style={{ fontSize: 13 }}>
          当前工作区尚无已生成的论文配图
        </div>
      </div>
    );
  }

  return (
    <div className="grid-2 figures-uniform-grid">
      {activeWork.figures.map((f) => {
        const rel = f.file || `figures/${f.id}.svg`;
        const fp = activeWork.isDemo ? fullPathOf(activeWork, rel) : rel;
        const regenState = figStudio.regeneratingFigs[`${activeWork.id}:${f.id}`];
        const isRegening = Boolean(regenState);
        const regenLabel = regenState && regenState.elapsedSec > 0 ? `生成中 ${regenState.elapsedSec}s` : "生成中...";
        return (
          <div
            key={f.id}
            className="card drag-fig-card fig-uniform-card"
            data-drag-kind="figure"
            data-drag-id={f.id}
            data-drag-work={activeWork.id}
            data-drag-tpl={f.tplId}
            data-drag-pal={f.palette || atlasPalette}
            data-drag-title={f.title}
            data-drag-file={rel}
            data-drag-preview={f.previewUrl || ""}
            data-drop-figure-id={f.id}
            onClick={() => {
              if (suppressNextClickRef.current) return;
              openFigureViewer(f, activeWork);
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, flexShrink: 0 }}>
              <strong style={{ fontSize: 13 }} className="truncate">
                {f.title}
              </strong>
              <div style={{ display: "flex", alignItems: "center", gap: 5, flexShrink: 0 }}>
                <span className="badge badge-gray" style={{ fontSize: 10.5 }}>
                  {f.stage || "配图"}
                </span>
                <button
                  type="button"
                  className="btn icon-btn-xs"
                  title="打开文件位置"
                  onClick={(e) => {
                    e.stopPropagation();
                    openFileLocation(fp, activeWork.id);
                  }}
                >
                  <Icon name="folder-open" size={12} />
                </button>
              </div>
            </div>

            <div className="fig-card-media" role="button" tabIndex={0} aria-label={"浮窗预览 " + f.title}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  openFigureViewer(f, activeWork);
                }
              }}>
              <DiagramSvg
                tplId={f.tplId}
                paletteId={f.palette || atlasPalette}
                previewUrl={f.previewUrl}
                alt={f.title}
                fitContain
              />
            </div>

            <div className="fig-card-footer">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <span className="muted truncate" style={{ fontSize: 11.5 }}>
                  {f.caption}
                </span>
                <span className="muted mono" style={{ fontSize: 10.5, flexShrink: 0 }}>
                  {f.section || ""}
                </span>
              </div>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6, flexWrap: "wrap" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-xs btn-primary"
                    onClick={(e) => {
                      e.stopPropagation();
                      void figStudio.openWorkFigureInWorkbench(activeWork.id, f);
                    }}
                  >
                    <Icon name="pencil" size={12} /> 进图工作台
                  </button>
                  {!activeWork.isDemo && (
                    <button
                      type="button"
                      className="btn btn-xs btn-soft"
                      title="查看并切换该图件的所有历史版本与修改记录"
                      onClick={(e) => {
                        e.stopPropagation();
                        const isFlow =
                          String(f.stage || "").includes("流程") ||
                          String(f.stage || "").includes("架构") ||
                          String(f.file || "").endsWith(".html") ||
                          Boolean(f.tplId);
                        figStudio.openCandidatesModal({
                          workId: activeWork.id,
                          figId: f.id,
                          title: f.title,
                          paletteId: f.palette || atlasPalette,
                          tplId: f.tplId,
                          kind: isFlow ? "first_figure" : "experiment",
                        });
                      }}
                    >
                      {f.candidatesCount && f.candidatesCount > 0 ? `历史绘图 (${f.candidatesCount})` : "历史绘图"}
                    </button>
                  )}
                </div>
                {!activeWork.isDemo && (
                  <button
                    type="button"
                    className={`btn btn-xs${isRegening ? " btn-regenerating" : ""}`}
                    disabled={isRegening || activeWork.status === "running"}
                    title={activeWork.status === "running"
                      ? "主流程运行中暂不可重新生成配图（避免并发改图与哈希回退）；请等当前阶段结束后再试"
                      : "基于当前图保持原论文尺寸不变，重新生成 1 份新版本并追加到历史绘图（支持多图并行，上下文同步到左侧对话框）"}
                    onClick={(e) => {
                      e.stopPropagation();
                      void handleRegenerateOne(f);
                    }}
                  >
                    {isRegening ? <><Icon name="hourglass" size={12} /> {regenLabel}</> : <><Icon name="refresh" size={12} /> 重新生成</>}
                  </button>
                )}
              </div>
            </div>

            <div className="drop-redraw-banner">
              <span>松手强制替换为此模板</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
