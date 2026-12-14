/* Figures grid shared between the inline Figures tab and its detached floating window. */

import { fullPathOf } from "../../lib/format";
import { useStudio } from "../../state/StudioContext";
import { DiagramSvg } from "../common/DiagramSvg";

export function FiguresPanel() {
  const { activeWork, atlasPalette, openFigureViewer, openFileLocation, suppressNextClickRef } = useStudio();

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
    <div className="grid-2">
      {activeWork.figures.map((f) => {
        const rel = f.file || `figures/${f.id}.svg`;
        const fp = activeWork.isDemo ? fullPathOf(activeWork, rel) : rel;
        return (
          <div
            key={f.id}
            className="card drag-fig-card"
            data-drag-kind="figure"
            data-drag-id={f.id}
            data-drag-tpl={f.tplId}
            data-drag-pal={f.palette || atlasPalette}
            data-drag-title={f.title}
            data-drag-file={rel}
            data-drag-preview={f.previewUrl || ""}
            data-drop-figure-id={f.id}
            style={{ display: "flex", flexDirection: "column", gap: 9, cursor: "pointer" }}
            onClick={() => {
              if (suppressNextClickRef.current) return;
              openFigureViewer(f);
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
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
                    openFileLocation(fp);
                  }}
                >
                  📂
                </button>
              </div>
            </div>
            <div>
              <DiagramSvg tplId={f.tplId} paletteId={f.palette || atlasPalette} previewUrl={f.previewUrl} alt={f.title} />
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <span className="muted truncate" style={{ fontSize: 11.5 }}>
                {f.caption}
              </span>
              <span className="muted mono" style={{ fontSize: 10.5, flexShrink: 0 }}>
                {f.section || ""}
              </span>
            </div>
            <div className="drop-redraw-banner">
              <span>松手使用该模板重绘</span>
            </div>
          </div>
        );
      })}
    </div>
  );
}
