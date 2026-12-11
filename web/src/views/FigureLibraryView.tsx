/** Figure template library browsing 15 HTML+KaTeX templates x 4 palettes and 30 runnable chart recipes. */

import { useEffect, useState } from "react";
import { Code2, Copy, Palette, Search, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { FigureTemplatesResponse } from "../api/types";

interface FigureLibraryViewProps {
  activeProjectId: string | null;
}

const PALETTE_SWATCHES: Record<string, string[]> = {
  ink: ["#1e293b", "#475569", "#94a3b8", "#f8fafc"],
  blue: ["#1d4ed8", "#3b82f6", "#bfdbfe", "#eff6ff"],
  mist: ["#0f766e", "#14b8a6", "#99f6e4", "#f0fdfa"],
  print: ["#111827", "#6b7280", "#d1d5db", "#ffffff"],
};

export function FigureLibraryView({ activeProjectId }: FigureLibraryViewProps) {
  const [data, setData] = useState<FigureTemplatesResponse | null>(null);
  const [tab, setTab] = useState<"templates" | "recipes">("templates");
  const [palette, setPalette] = useState("blue");
  const [query, setQuery] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [expandedRecipe, setExpandedRecipe] = useState<string | null>(null);

  useEffect(() => {
    api.getFigureTemplates().then(setData).catch(() => {});
  }, []);

  const templates = (data?.templates || []).filter((t) => {
    const label = t.title || t.name || t.id;
    const sec = t.section || t.category || "";
    const text = `${label} ${sec} ${t.description || ""} ${(t.keywords || []).join(" ")} ${t.id}`.toLowerCase();
    return query.trim() ? text.includes(query.trim().toLowerCase()) : true;
  });

  const recipes = (data?.recipes || []).filter((r) => {
    const label = r.title || r.name || r.id;
    const text = `${label} ${r.category || ""} ${r.description || ""} ${(r.keywords || []).join(" ")} ${(r.highlights || []).join(" ")} ${r.id}`.toLowerCase();
    return query.trim() ? text.includes(query.trim().toLowerCase()) : true;
  });

  const applyTemplate = async (templateId: string) => {
    if (!activeProjectId) {
      setStatusMsg("请先在「全自动工作流」打开一个项目工作区，再一键套用模板。");
      return;
    }
    try {
      const res = await api.figureRedo(activeProjectId, `fig_${templateId.replace(/[^a-zA-Z0-9_]/g, "_")}`, {
        template_id: templateId,
        palette,
        instruction: `使用模板 ${templateId} 与 ${palette} 配色在沙盒生成图表`,
        adopt: false,
      });
      if (res.accepted === false && res.error) {
        setStatusMsg(`沙盒渲染失败：${String(res.error)}`);
      } else {
        setStatusMsg(`已在工作区 ${activeProjectId} 沙盒完成模板「${templateId}」(${palette}) 矢量渲染与质检。`);
      }
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : String(err));
    }
  };

  const copyCode = async (recipeId: string, code: string) => {
    try {
      await navigator.clipboard.writeText(code);
      setStatusMsg(`已复制配方 ${recipeId} 的 plot_utils 可运行代码。`);
    } catch {
      setStatusMsg(`请手动展开并复制配方 ${recipeId} 代码。`);
    }
  };

  return (
    <div data-testid="figure-library-view">
      <div className="page-header">
        <div>
          <h1 className="page-title" style={{ fontSize: 22 }}>图表模板库</h1>
          <div className="muted" style={{ fontSize: 12.5 }}>
            {data?.count || 0} 套离线 HTML+KaTeX 矢量流程图模板 × 4 学术配色 · {data?.recipe_count || 0} 套可运行数据图配方
          </div>
        </div>

        <div style={{ position: "relative" }}>
          <Search
            size={14}
            style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--text-muted)" }}
          />
          <input
            className="input"
            style={{ paddingLeft: 32, width: 240 }}
            placeholder="搜索模板、题型或图表配方..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>

      <div className="toolbar-row">
        <div className="pill-group">
          <button className={`pill ${tab === "templates" ? "active" : ""}`} onClick={() => setTab("templates")}>
            HTML+KaTeX 流程图模板 ({data?.count || 0})
          </button>
          <button className={`pill ${tab === "recipes" ? "active" : ""}`} onClick={() => setTab("recipes")}>
            学术数据图配方 ({data?.recipe_count || 0})
          </button>
        </div>

        {tab === "templates" && (
          <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Palette size={14} className="muted" />
            {(data?.palettes || ["ink", "blue", "mist", "print"]).map((p) => (
              <button
                key={p}
                className={`pill ${palette === p ? "active" : ""}`}
                onClick={() => setPalette(p)}
                style={{ display: "inline-flex", alignItems: "center", gap: 5 }}
              >
                <span
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: 3,
                    background: (PALETTE_SWATCHES[p] || PALETTE_SWATCHES.blue)[0],
                    display: "inline-block",
                  }}
                />
                {p}
              </button>
            ))}
          </div>
        )}
      </div>

      {statusMsg && (
        <div className="card" style={{ marginBottom: 14, padding: "9px 14px", borderColor: "var(--brand)", fontSize: 13 }}>
          {statusMsg}
        </div>
      )}

      {tab === "templates" ? (
        <div className="grid-cards">
          {templates.map((tpl) => {
            const swatch = PALETTE_SWATCHES[palette] || PALETTE_SWATCHES.blue;
            const label = tpl.title || tpl.name || tpl.id;
            const sec = tpl.section || tpl.category || "diagram";
            return (
              <div key={tpl.id} className="card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <strong>{label}</strong>
                  <span className="badge badge-gray">{sec}</span>
                </div>
                <div
                  style={{
                    height: 64,
                    borderRadius: 8,
                    background: swatch[3],
                    border: `1px solid ${swatch[2]}`,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    gap: 8,
                    padding: "0 12px",
                  }}
                >
                  <span style={{ padding: "4px 10px", borderRadius: 6, background: swatch[0], color: "#fff", fontSize: 11 }}>
                    节点 A
                  </span>
                  <span style={{ color: swatch[1], fontWeight: 700 }}>→</span>
                  <span style={{ padding: "4px 10px", borderRadius: 6, background: swatch[1], color: "#fff", fontSize: 11 }}>
                    KaTeX 公式
                  </span>
                </div>
                <div className="muted" style={{ fontSize: 12.5, flex: 1 }}>{tpl.description}</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                  {(tpl.keywords || []).slice(0, 4).map((kw) => (
                    <span key={kw} className="badge badge-gray" style={{ fontSize: 10.5 }}>
                      {kw}
                    </span>
                  ))}
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className="mono muted" style={{ fontSize: 11 }}>{tpl.id}</span>
                  <button className="btn btn-sm" onClick={() => applyTemplate(tpl.id)}>
                    <Sparkles size={12} /> 沙盒套用
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="grid-cards">
          {recipes.map((rec) => {
            const label = rec.title || rec.name || rec.id;
            const isOpen = expandedRecipe === rec.id;
            return (
              <div key={rec.id} className="card" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <strong>{label}</strong>
                  <span className="badge badge-blue">{rec.category}</span>
                </div>
                <div className="muted" style={{ fontSize: 12.5, flex: 1 }}>{rec.description}</div>
                {rec.highlights && rec.highlights.length > 0 && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
                    {rec.highlights.map((h) => (
                      <span key={h} className="badge badge-gray" style={{ fontSize: 10.5 }}>
                        {h}
                      </span>
                    ))}
                  </div>
                )}
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                  <span className="mono muted" style={{ fontSize: 11 }}>{rec.id}</span>
                  {rec.code && (
                    <div style={{ display: "flex", gap: 6 }}>
                      <button
                        className="btn btn-sm"
                        onClick={() => setExpandedRecipe(isOpen ? null : rec.id)}
                      >
                        <Code2 size={12} /> {isOpen ? "收起代码" : "查看代码"}
                      </button>
                      <button className="btn btn-sm" onClick={() => copyCode(rec.id, rec.code || "")}>
                        <Copy size={12} /> 复制
                      </button>
                    </div>
                  )}
                </div>
                {isOpen && rec.code && (
                  <pre
                    className="mono"
                    style={{
                      margin: 0,
                      padding: 10,
                      borderRadius: 6,
                      background: "var(--bg-subtle)",
                      fontSize: 11,
                      overflowX: "auto",
                      maxHeight: 220,
                    }}
                  >
                    {rec.code}
                  </pre>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
