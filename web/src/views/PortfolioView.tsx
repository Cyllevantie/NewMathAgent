/* Filterable portfolio grid shared between the inline Portfolio view and its detached floating window. */

import { fmtDur, statusInfo, totalDur } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import { Icon } from "../components/common/Icon";

const FILTERS = [
  { id: "all", label: "全部" },
  { id: "running", label: "运行中" },
  { id: "paused", label: "已暂停" },
  { id: "completed", label: "已完成" },
  { id: "failed", label: "异常中止" },
];

export function PortfolioContent() {
  const {
    works,
    portfolioFilter,
    setPortfolioFilter,
    portfolioSearch,
    setPortfolioSearch,
    selectWork,
    askDeleteWork,
    openFileLocation,
  } = useStudio();

  const q = portfolioSearch.trim().toLowerCase();
  const filtered = works.filter((w) => {
    if (portfolioFilter !== "all" && w.status !== portfolioFilter) return false;
    if (q) return w.name.toLowerCase().includes(q) || w.contestLabel.toLowerCase().includes(q);
    return true;
  });

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              className={`btn btn-sm${portfolioFilter === f.id ? " btn-soft" : ""}`}
              onClick={() => setPortfolioFilter(f.id)}
            >
              {f.label}
            </button>
          ))}
        </div>
        <input
          className="input"
          style={{ width: 220 }}
          aria-label="搜索作品名称"
          placeholder="搜索作品名称..."
          value={portfolioSearch}
          onChange={(e) => setPortfolioSearch(e.target.value)}
        />
      </div>

      <div className="portfolio-grid">
        {filtered.map((w) => {
          const st = statusInfo(w.status, w.unitStates?.[w.currentStage]?.status);
          return (
            <div
              key={w.id}
              className="card portfolio-card"
              role="button"
              tabIndex={0}
              onClick={() => selectWork(w.id)}
              onKeyDown={(e) => {
                if (e.target !== e.currentTarget) return;
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  selectWork(w.id);
                }
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 700, fontSize: 14.5 }} className="truncate">
                    {w.name}
                  </div>
                  <div className="muted" style={{ fontSize: 11.5, marginTop: 3 }}>
                    {w.contestLabel} · 总耗时 {fmtDur(totalDur(w))}
                  </div>
                </div>
                <span className={`badge ${st.cls}`}>{w.isDemo ? `示例 · ${st.text}` : st.text}</span>
              </div>
              <div className="muted mono truncate" style={{ fontSize: 11 }}>
                <Icon name="folder" size={12} /> {w.outputDir}
              </div>
              <div className="portfolio-card-actions">
                <button
                  type="button"
                  className="btn btn-sm"
                  title={w.isDemo ? "示例作品无本地目录，点击将打开默认工作区目录" : "在系统文件管理器中打开"}
                  onClick={(e) => {
                    e.stopPropagation();
                    openFileLocation(w.outputDir, w.id);
                  }}
                >
                  <Icon name="folder-open" size={12} /> 打开文件位置
                </button>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ minWidth: 34 }}
                  title="删除该工作区"
                  onClick={(e) => {
                    e.stopPropagation();
                    askDeleteWork(w.id);
                  }}
                >
                  <Icon name="trash" size={12} />
                </button>
                <span className="btn btn-soft btn-sm">进入工作区 <Icon name="arrow-right" size={12} /> </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function PortfolioView() {
  const { setView, detachedPanels, focusDetachedPanel } = useStudio();

  return (
    <div className="scroll-page">
      <div className="page-inner" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 10 }}>
          <h1 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 24 }}>作品集</h1>
          <button type="button" className="btn btn-primary" onClick={() => setView("new-chat")}>
            <Icon name="plus" size={12} /> 新对话
          </button>
        </div>

        {detachedPanels.portfolio ? (
          <div className="card" style={{ padding: 28, textAlign: "center" }}>
            <div style={{ fontWeight: 700, marginBottom: 10 }}>已拉出为独立浮窗</div>
            <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel("portfolio")}>
              定位浮窗
            </button>
          </div>
        ) : (
          <PortfolioContent />
        )}
      </div>
    </div>
  );
}
