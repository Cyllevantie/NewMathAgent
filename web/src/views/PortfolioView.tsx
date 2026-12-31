/* Filterable portfolio grid shared between the inline Portfolio view and its detached floating window. */

import { fmtDur, statusInfo, totalDur } from "../lib/format";
import { useStudio } from "../state/StudioContext";
import { Icon } from "../components/common/Icon";

export function PortfolioContent() {
  const {
    works,
    workspaceListStatus,
    lastWorkspaceSync,
    retryWorkspaceList,
    setView,
    portfolioFilter,
    setPortfolioFilter,
    portfolioSearch,
    setPortfolioSearch,
    selectWork,
    askDeleteWork,
    openFileLocation,
  } = useStudio();

  const q = portfolioSearch.trim().toLowerCase();
  const entries = works.map((work) => ({
    work, status: statusInfo(work.status, work.unitStates?.[work.currentStage]?.status, work.unitStates?.[work.currentStage]?.repairRounds),
  }));
  const filters = new Map([["all", entries.length]]);
  for (const { status } of entries) filters.set(status.text, (filters.get(status.text) || 0) + 1);
  if (portfolioFilter !== "all" && !filters.has(portfolioFilter)) filters.set(portfolioFilter, 0);
  const filtered = entries.filter(({ work, status }) => (
    (portfolioFilter === "all" || status.text === portfolioFilter) &&
    (!q || work.name.toLowerCase().includes(q) || work.contestLabel.toLowerCase().includes(q))
  ));
  const clearFilters = () => { setPortfolioSearch(""); setPortfolioFilter("all"); };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {[...filters].map(([label, count]) => (
            <button
              key={label}
              type="button"
              className={`btn btn-sm${portfolioFilter === label ? " btn-soft" : ""}`}
              aria-pressed={portfolioFilter === label}
              onClick={() => setPortfolioFilter(label)}
            >
              {label === "all" ? "全部" : label} ({count})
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

      {workspaceListStatus === "error" && (
        <div className="card portfolio-notice" role="status">
          无法同步作品。{lastWorkspaceSync > 0 && "上次同步 " + new Date(lastWorkspaceSync).toLocaleTimeString()}
          <button type="button" className="btn btn-sm" onClick={retryWorkspaceList}>重新加载作品</button>
        </div>
      )}
      {workspaceListStatus === "loading" && !entries.length && <div className="card" role="status">正在载入作品…</div>}
      {workspaceListStatus === "ready" && filtered.length === 0 && (
        <div className="card portfolio-notice" role="status">
          {entries.length ? "没有符合当前搜索和状态的作品。" : "还没有作品。"}
          <button type="button" className="btn btn-sm" onClick={entries.length ? clearFilters : () => setView("new-chat")}>
            {entries.length ? "清空筛选" : "新建建模"}
          </button>
        </div>
      )}
      <div className="portfolio-grid">
        {filtered.map(({ work: w, status: st }) => {
          return (
            <article key={w.id} className="card portfolio-card">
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
                  onClick={() => openFileLocation(w.outputDir, w.id)}
                >
                  <Icon name="folder-open" size={12} /> 打开文件位置
                </button>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  style={{ minWidth: 34 }}
                  title="删除该工作区"
                  onClick={() => askDeleteWork(w.id)}
                >
                  <Icon name="trash" size={12} />
                </button>
                <button type="button" className="btn btn-soft btn-sm" aria-label={"进入工作区 " + w.name} onClick={() => selectWork(w.id)}>
                  进入工作区 <Icon name="arrow-right" size={12} />
                </button>
              </div>
            </article>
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
