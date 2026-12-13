/* Draggable academic diagram atlas shared between the inline Atlas view and its detached floating window. */

import { PALETTES } from "../data/constants";
import { useStudio } from "../state/StudioContext";
import type { PaletteId } from "../types/studio";
import { DiagramSvg } from "../components/common/DiagramSvg";

export function AtlasContent() {
  const {
    atlasTemplates,
    atlasPalette,
    setAtlasPalette,
    atlasSearch,
    setAtlasSearch,
    openAtlasViewer,
    suppressNextClickRef,
  } = useStudio();

  const q = atlasSearch.trim().toLowerCase();
  const list = atlasTemplates.filter((t) => !q || `${t.title} ${t.section} ${t.desc}`.toLowerCase().includes(q));

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
          <span className="muted" style={{ fontSize: 12 }}>
            配色：
          </span>
          {(Object.entries(PALETTES) as Array<[PaletteId, (typeof PALETTES)[PaletteId]]>).map(([id, p]) => (
            <button
              key={id}
              type="button"
              className={`btn btn-sm${atlasPalette === id ? " btn-soft" : ""}`}
              onClick={() => setAtlasPalette(id)}
            >
              <span className="theme-dot" style={{ background: p.main }} />
              {p.label}
            </button>
          ))}
        </div>
        <input
          className="input"
          style={{ width: 220 }}
          placeholder="搜索模板或模型..."
          value={atlasSearch}
          onChange={(e) => setAtlasSearch(e.target.value)}
        />
      </div>

      <div className="grid-3">
        {list.map((t) => (
          <div
            key={t.id}
            className="card drag-fig-card"
            data-drag-kind="atlas"
            data-drag-id={t.id}
            data-drag-tpl={t.id}
            data-drag-pal={atlasPalette}
            data-drag-title={t.title}
            data-drag-file={`atlas/${t.id}.svg`}
            style={{ display: "flex", flexDirection: "column", gap: 9, cursor: "pointer" }}
            onClick={() => {
              if (suppressNextClickRef.current) return;
              openAtlasViewer(t);
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
              <strong style={{ fontSize: 13 }} className="truncate">
                {t.title}
              </strong>
              <span className="badge badge-gray" style={{ fontSize: 10.5 }}>
                {t.section}
              </span>
            </div>
            <div>
              <DiagramSvg tplId={t.id} paletteId={atlasPalette} />
            </div>
            <span className="muted truncate" style={{ fontSize: 11.5 }}>
              {t.desc}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function AtlasView() {
  const { detachedPanels, focusDetachedPanel } = useStudio();

  return (
    <div className="scroll-page">
      <div className="page-inner" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 10 }}>
          <h1 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 24 }}>图集</h1>
        </div>

        {detachedPanels.atlas ? (
          <div className="card" style={{ padding: 28, textAlign: "center" }}>
            <div style={{ fontWeight: 700, marginBottom: 10 }}>已拉出为独立浮窗</div>
            <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel("atlas")}>
              定位浮窗
            </button>
          </div>
        ) : (
          <AtlasContent />
        )}
      </div>
    </div>
  );
}
