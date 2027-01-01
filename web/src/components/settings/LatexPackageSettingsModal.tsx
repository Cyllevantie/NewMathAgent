/* Workspace-level optional LaTeX package selection modal (syncs backend config + U5 organic guide). */

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { fetchWorkspaceLatexPackages, updateWorkspaceLatexPackages } from "../../api/client";
import {
  LATEX_PACKAGE_CATEGORIES,
  LATEX_PACKAGE_OPTIONS,
  LATEX_PACKAGE_PRESETS,
} from "../../data/latexPackages";
import { useModalA11y } from "../../hooks/useModalA11y";
import { Icon } from "../common/Icon";
import { LatexPackageShowcaseModal } from "./LatexPackageShowcaseModal";

export function LatexPackageSettingsModal({
  projectId,
  onClose,
  onSaved,
}: {
  projectId: string;
  onClose: () => void;
  onSaved: (msg: string) => void;
}) {
  const [selected, setSelected] = useState<string[]>([]);
  const [initial, setInitial] = useState<string[]>([]);
  const [paperUsage, setPaperUsage] = useState<Record<string, string[]>>({});
  const [pkgStatus, setPkgStatus] = useState<Record<string, { installed?: boolean | null; hasFallback?: boolean }>>({});
  const [loading, setLoading] = useState(true);
  const [loaded, setLoaded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [retryNonce, setRetryNonce] = useState(0);
  const [previewId, setPreviewId] = useState<string | null>(null);

  const dialogRef = useModalA11y(true, onClose, { closeOnEscape: !previewId && !saving });

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setLoaded(false);
    setError(null);
    fetchWorkspaceLatexPackages(projectId)
      .then((res) => {
        if (cancelled) return;
        const ordered = LATEX_PACKAGE_OPTIONS.map((p) => p.id).filter((id) => res.selected.includes(id));
        setSelected(ordered);
        setInitial(ordered);
        setPaperUsage(res.paper_usage || {});
        const statusMap: Record<string, { installed?: boolean | null; hasFallback?: boolean }> = {};
        for (const item of res.options || []) {
          statusMap[item.id] = { installed: item.installed, hasFallback: item.has_fallback };
        }
        setPkgStatus(statusMap);
        setLoaded(true);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [projectId, retryNonce]);

  const togglePackage = (id: string) => {
    setSelected((prev) => {
      const opt = LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === id);
      if (!prev.includes(id)) {
        const next = new Set(prev);
        next.add(id);
        for (const req of opt?.requires || []) next.add(req);
        return LATEX_PACKAGE_OPTIONS.filter((pkg) => next.has(pkg.id)).map((pkg) => pkg.id);
      }
      const dependents = LATEX_PACKAGE_OPTIONS.filter((pkg) => pkg.requires?.includes(id)).map((pkg) => pkg.id);
      return prev.filter((item) => item !== id && !dependents.includes(item));
    });
  };

  const applyPreset = (presetId: string) => {
    const preset = LATEX_PACKAGE_PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    const next = new Set(preset.packages);
    for (const id of preset.packages) {
      const opt = LATEX_PACKAGE_OPTIONS.find((pkg) => pkg.id === id);
      for (const req of opt?.requires || []) next.add(req);
    }
    setSelected(LATEX_PACKAGE_OPTIONS.filter((pkg) => next.has(pkg.id)).map((pkg) => pkg.id));
  };

  const dirty =
    selected.length !== initial.length || selected.some((id, idx) => initial[idx] !== id);

  const excludedInUse = Object.keys(paperUsage).filter((id) => !selected.includes(id));

  const handleSave = async () => {
    if (saving || !dirty || !loaded) return;
    setSaving(true);
    setError(null);
    try {
      const res = await updateWorkspaceLatexPackages(projectId, selected);
      setSelected(res.selected);
      setInitial(res.selected);
      const note = excludedInUse.length ? "。请先更新正文中仍在使用的宏包命令" : "，下次写作或编译时生效";
      onSaved(`已保存 ${res.selected.length} 个 LaTeX 宏包${note}`);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  const previewOption = previewId ? LATEX_PACKAGE_OPTIONS.find((p) => p.id === previewId) || null : null;

  return createPortal(
    <div
      className="modal-backdrop latex-pkg-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="工作区 LaTeX 宏包设置"
      onClick={(e) => {
        if (e.target === e.currentTarget && !saving) onClose();
      }}
    >
      <div ref={dialogRef} className="modal-card latex-pkg-modal" tabIndex={-1}>
        <div className="latex-pkg-modal-head">
          <div style={{ minWidth: 0 }}>
            <div className="muted latex-pkg-modal-kicker">工作区级配置 · 仅作用于当前论文</div>
            <div className="latex-pkg-modal-title">
              <strong>LaTeX 宏包</strong>
              <span className={`badge ${selected.length ? "badge-brand" : "badge-gray"}`}>
                已选 {selected.length} 个{dirty ? " · 未保存" : ""}
              </span>
            </div>
            <div className="muted" style={{ fontSize: 11.5, marginTop: 4 }}>
              选择排版时加载的宏包，核对正文引用位置和模板适用范围。
            </div>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" disabled={saving} onClick={onClose} aria-label="关闭">
            <Icon name="x" size={12} />
          </button>
        </div>

        <div className="latex-pkg-settings-body" style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "14px 20px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center", marginBottom: 12 }}>
          <span className="muted" style={{ fontSize: 11.5, fontWeight: 600 }}>一键组合：</span>
          {LATEX_PACKAGE_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className="btn btn-ghost btn-sm"
              title={preset.description} disabled={saving || !loaded}
              onClick={() => applyPreset(preset.id)}
            >
              {preset.label}
            </button>
          ))}
          <span style={{ marginLeft: "auto" }} />
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSelected([])} disabled={saving || !loaded || !selected.length}>
            清空
          </button>
        </div>

        {error ? (
          <div className="badge badge-red" role="alert" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, marginBottom: 10, padding: 8 }}>
            <span>{error}</span>
            {!loaded && (
              <button
                type="button"
                className="btn btn-sm"
                disabled={loading}
                onClick={() => setRetryNonce((n) => n + 1)}
              >
                重试
              </button>
            )}
          </div>
        ) : null}
        {loading ? <div className="muted" style={{ padding: "24px 0", textAlign: "center" }}>正在读取工作区宏包配置…</div> : null}

        {loaded && excludedInUse.length > 0 && (
          <div className="badge badge-yellow" role="status" style={{ display: "block", marginBottom: 12, padding: 8 }}>
            <strong>正文中仍在使用这些宏包</strong>
            <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
              {excludedInUse.map((id) => <li key={id}><code>{id}</code> · {paperUsage[id].join("、")}</li>)}
            </ul>
            <span>下次编译前，请恢复勾选或调整这些文件中的命令。</span>
          </div>
        )}

        {loaded && LATEX_PACKAGE_CATEGORIES.map((cat) => (
          <div key={cat} style={{ marginBottom: 12 }}>
            <div className="muted" style={{ fontSize: 11.5, fontWeight: 600, marginBottom: 6 }}>{cat}</div>
            <div className="latex-pkg-grid">
              {LATEX_PACKAGE_OPTIONS.filter((pkg) => pkg.category === cat).map((pkg) => {
                const checked = selected.includes(pkg.id);
                return (
                  <div key={pkg.id} className={`latex-pkg-card${checked ? " is-checked" : ""}`}>
                    <label className="latex-pkg-main">
                      <input type="checkbox" disabled={saving} checked={checked} onChange={() => togglePackage(pkg.id)} />
                      <span style={{ minWidth: 0 }}>
                        <span style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", fontSize: 12, fontWeight: 600 }}>
                          {pkg.label}
                          {pkg.requires?.length ? (
                            <span className="muted" style={{ fontSize: 10, fontWeight: 400 }}>依赖 {pkg.requires.join("、")}</span>
                          ) : null}
                          {pkgStatus[pkg.id]?.installed !== false && (
                            <span className={"badge " + (pkgStatus[pkg.id]?.installed ? "badge-green" : "badge-gray")}>
                              {pkgStatus[pkg.id]?.installed ? "已安装" : "未检测"}
                            </span>
                          )}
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
                        {pkg.when ? (
                          <span className="muted" style={{ display: "block", fontSize: 11, lineHeight: 1.4, marginTop: 3 }}>
                            <strong style={{ fontWeight: 600 }}>适用：</strong>{pkg.when}
                          </span>
                        ) : null}
                      </span>
                    </label>
                    <button
                      type="button"
                      className="latex-pkg-preview-btn"
                      disabled={saving} onClick={() => setPreviewId(pkg.id)}
                    >
                      <Icon name="eye" size={12} /> 效果
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        ))}

        </div>

        <div className="latex-pkg-modal-foot" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, padding: "12px 20px", borderTop: "1px solid var(--border)", background: "var(--bg-surface)", flexShrink: 0 }}>
          <span className="muted" style={{ fontSize: 11 }}>
            保存后，下次 U5 写作或论文重编译使用这份配置。
          </span>
          <div style={{ display: "flex", gap: 8, flexShrink: 0 }}>
            <button type="button" className="btn btn-ghost btn-sm" disabled={saving} onClick={onClose}>取消</button>
            <button type="button" className="btn btn-primary btn-sm" disabled={saving || !dirty || !loaded} onClick={() => void handleSave()}>
              {saving ? "保存中…" : "保存到本工作区"}
            </button>
          </div>
        </div>
      </div>

      {previewOption ? (
        <LatexPackageShowcaseModal
          option={previewOption}
          checked={selected.includes(previewOption.id)}
          onToggle={togglePackage}
          onClose={() => setPreviewId(null)}
        />
      ) : null}
    </div>,
    document.body,
  );
}
