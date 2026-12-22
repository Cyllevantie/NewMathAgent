/* Revision history with expandable before/after diffs and confirmed rollback shared between inline and floating views. */

import { findAtlasTemplate } from "../../data/atlasCatalog";
import { useStudio } from "../../state/StudioContext";
import type { RevisionItem } from "../../types/studio";
import { DiagramSvg } from "../common/DiagramSvg";
import { Icon } from "../common/Icon";

function RevisionDiff({ r }: { r: RevisionItem }) {
  const { atlasTemplates } = useStudio();

  if (r.beforeTplId && r.afterTplId) {
    const bTpl = findAtlasTemplate(atlasTemplates, r.beforeTplId);
    const aTpl = findAtlasTemplate(atlasTemplates, r.afterTplId);
    return (
      <div className="rev-diff-panel">
        <div className="rev-diff-col before">
          <span className="rev-diff-tag">修改前 · {bTpl.title}</span>
          <DiagramSvg tplId={r.beforeTplId} paletteId={r.beforePalette || "blue"} compact />
        </div>
        <div className="rev-diff-col after">
          <span className="rev-diff-tag">修改后 · {aTpl.title}</span>
          <DiagramSvg tplId={r.afterTplId} paletteId={r.afterPalette || "blue"} compact />
        </div>
      </div>
    );
  }

  if (r.beforeContent !== undefined && r.afterContent !== undefined) {
    return (
      <div className="rev-diff-panel">
        <div className="rev-diff-col before">
          <span className="rev-diff-tag">修改前</span>
          <pre className="mono rev-diff-pre">{r.beforeContent}</pre>
        </div>
        <div className="rev-diff-col after">
          <span className="rev-diff-tag">修改后</span>
          <pre className="mono rev-diff-pre">{r.afterContent}</pre>
        </div>
      </div>
    );
  }

  if (r.beforeCaption !== undefined && r.afterCaption !== undefined) {
    return (
      <div className="rev-diff-panel">
        <div className="rev-diff-col before">
          <span className="rev-diff-tag">修改前{r.regionLabel ? ` · ${r.regionLabel}` : ""}</span>
          <div className="rev-diff-pre">{r.beforeCaption}</div>
        </div>
        <div className="rev-diff-col after">
          <span className="rev-diff-tag">修改后</span>
          <div className="rev-diff-pre">{r.afterCaption}</div>
        </div>
      </div>
    );
  }

  return (
    <div className="rev-diff-panel">
      <div className="rev-diff-col before">
        <span className="rev-diff-tag">修改前</span>
        <div className="rev-diff-pre">{r.beforeBody || "（无修改前记录）"}</div>
      </div>
      <div className="rev-diff-col after">
        <span className="rev-diff-tag">修改后</span>
        <div className="rev-diff-pre">{r.afterBody || r.summary}</div>
      </div>
    </div>
  );
}

export function RevisionsPanel() {
  const { activeWork, expandedRevIds, toggleRevExpanded, askUndoRevision } = useStudio();

  return (
    <div style={{ maxWidth: 860, margin: "0 auto", display: "flex", flexDirection: "column", gap: 12 }}>
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <strong style={{ fontSize: 14 }}>修改记录</strong>
          <span className="badge badge-gray">{activeWork.revisions.length} 条</span>
        </div>

        {activeWork.revisions.length === 0 ? (
          <div className="muted" style={{ fontSize: 12.5, padding: "12px 0" }}>
            暂无修改记录
          </div>
        ) : (
          activeWork.revisions.map((r) => {
            const isOpen = Boolean(expandedRevIds[r.id]);
            return (
              <div key={r.id} className="rev-card">
                <div className="rev-card-head" onClick={() => toggleRevExpanded(r.id)}>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", marginBottom: 4 }}>
                      <span className={`badge ${r.undone ? "badge-gray" : "badge-brand"}`}>{r.stage}</span>
                      {r.sourceFile && (
                        <span className="mono muted" style={{ fontSize: 11 }}>
                          {r.sourceFile}
                        </span>
                      )}
                      <span className="muted mono" style={{ fontSize: 11.5 }}>
                        {r.time}
                      </span>
                      {r.undone && <span className="badge badge-gray">已撤销</span>}
                      <span className="muted" style={{ fontSize: 11 }}>
                        {isOpen ? <><Icon name="chevron-down" size={11} /> 收起对比</> : <><Icon name="chevron-right" size={11} /> 查看对比</>}
                      </span>
                    </div>
                    <div style={{ fontSize: 13, color: "var(--text-primary)" }}>{r.summary}</div>
                  </div>
                  <button
                    type="button"
                    className={`btn btn-sm${r.undone ? "" : " btn-danger"}`}
                    disabled={r.undone}
                    onClick={(e) => {
                      e.stopPropagation();
                      askUndoRevision(r.id);
                    }}
                  >
                    {r.undone ? "已撤销" : "撤销"}
                  </button>
                </div>
                {isOpen && <RevisionDiff r={r} />}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
