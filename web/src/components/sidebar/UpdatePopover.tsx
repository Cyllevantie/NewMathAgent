/* GitHub branch update popover anchored above the sidebar footer update button. */

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useStudio } from "../../state/StudioContext";
import { Icon } from "../common/Icon";

interface UpdatePopoverProps {
  anchorEl: HTMLElement | null;
  onClose: () => void;
}

function fmtShortTime(iso?: string): string {
  if (!iso) return "";
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso.slice(0, 16);
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
  } catch {
    return iso.slice(0, 16);
  }
}

export function UpdatePopover({ anchorEl, onClose }: UpdatePopoverProps) {
  const {
    works,
    updateStatus,
    updateChecking,
    updateApplying,
    updateApplyResult,
    updateApplyError,
    checkForUpdates,
    applySystemUpdateNow,
    clearUpdateResult,
    askConfirm,
  } = useStudio();

  const popRef = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number }>({ left: 12, top: 12 });

  useLayoutEffect(() => {
    if (!anchorEl) return;
    const rect = anchorEl.getBoundingClientRect();
    const popW = popRef.current?.offsetWidth || 352;
    const popH = popRef.current?.offsetHeight || 320;
    setPos({
      left: Math.min(window.innerWidth - popW - 12, Math.max(12, rect.left - 40)),
      top: Math.max(14, rect.top - popH - 10),
    });
  }, [anchorEl, updateStatus, updateApplyResult, updateApplyError, updateChecking, updateApplying]);

  useEffect(() => {
    const onDown = (e: MouseEvent) => {
      const t = e.target as Node;
      if (popRef.current?.contains(t) || anchorEl?.contains(t)) return;
      if (t instanceof Element && t.closest(".confirm-modal-backdrop")) return;
      onClose();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (document.querySelector(".confirm-modal-backdrop[role='dialog']")) return;
        onClose();
      }
    };
    document.addEventListener("mousedown", onDown);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("keydown", onKey);
    };
  }, [anchorEl, onClose]);

  // Refresh active task & remote status whenever the popover opens if idle.
  useEffect(() => {
    if (!updateStatus && !updateChecking) {
      void checkForUpdates({ force: false, silent: true });
    }
  }, [checkForUpdates, updateChecking, updateStatus]);

  const frontendRunningWorks = works.filter(
    (w) => !w.isDemo && (w.status === "running" || Boolean(w.activeRunId) || Boolean(w.activeOpId)),
  );
  const backendActiveTasks = updateStatus?.active_tasks || [];
  const hasActiveTasks = backendActiveTasks.length > 0 || frontendRunningWorks.length > 0;

  const activeTaskNames = Array.from(
    new Set([
      ...backendActiveTasks.map((t) => t.project_name || t.project_id || t.kind),
      ...frontendRunningWorks.map((w) => w.name),
    ]),
  ).filter(Boolean);

  const handleApply = () => {
    if (hasActiveTasks || updateApplying) return;
    const branch = updateStatus?.branch || "V3.0-zcode";
    askConfirm({
      title: `确认从 GitHub 分支「${branch}」原地更新？`,
      body:
        `更新目录：${updateStatus?.install_dir || "当前项目目录"}。` +
        `自动完整保留 workspaces/（所有工作区）、config/（设置与模型卡片）、.env（所有密钥）；` +
        `若有未提交代码改动将先自动备份至 .nma_update_backups/。`,
      highlight: `分支 ${branch}${updateStatus?.remote_short_sha ? ` · ${updateStatus.remote_short_sha}` : ""}`,
      okText: "确认更新",
      onConfirm: () => {
        void applySystemUpdateNow();
      },
    });
  };

  return (
    <div
      ref={popRef}
      className="popover update-popover-menu"
      role="dialog"
      aria-label="检查更新"
      style={{ left: pos.left, top: pos.top }}
    >
      <div className="theme-pop-header">
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <span><Icon name="refresh" size={12} /> 软件更新</span>
          {updateStatus?.branch && (
            <span className="badge badge-brand mono" style={{ fontSize: 10 }}>
              {updateStatus.branch}
            </span>
          )}
        </div>
        <button
          type="button"
          className="btn btn-xs"
          disabled={updateChecking || updateApplying}
          onClick={() => {
            clearUpdateResult();
            void checkForUpdates({ force: true, silent: false });
          }}
        >
          {updateChecking ? "检查中…" : "立即检查"}
        </button>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 9, fontSize: 12 }}>
        {!updateStatus && updateChecking && (
          <div className="muted" style={{ padding: "8px 0" }}>
            正在连接 GitHub 检查分支最新提交…
          </div>
        )}

        {updateStatus && !updateStatus.ok && (
          <div className="update-warn-box">
            <strong>检查失败</strong>
            <div style={{ marginTop: 3 }}>{updateStatus.error || "无法连接 GitHub，请检查网络或代理设置"}</div>
          </div>
        )}

        {updateStatus && updateStatus.ok && (
          <>
            <div className="update-meta-box">
              <div className="update-meta-row">
                <span className="muted">本地版本</span>
                <span className="mono" style={{ fontWeight: 600 }}>
                  {updateStatus.local_short_sha || "未记录"}
                  {updateStatus.local_date ? ` · ${fmtShortTime(updateStatus.local_date)}` : ""}
                </span>
              </div>
              <div className="update-meta-row">
                <span className="muted">远程最新</span>
                <span className="mono" style={{ fontWeight: 600 }}>
                  {updateStatus.remote_short_sha || "-"}
                  {updateStatus.remote_date ? ` · ${fmtShortTime(updateStatus.remote_date)}` : ""}
                </span>
              </div>
              <div className="update-meta-row">
                <span className="muted">更新状态</span>
                {updateStatus.has_update ? (
                  <span className="badge badge-brand" style={{ fontSize: 10.5 }}>
                    发现 {updateStatus.behind_count || 1} 个新提交
                  </span>
                ) : (
                  <span className="badge badge-green" style={{ fontSize: 10.5 }}>
                    <Icon name="check" size={12} /> 已是最新
                  </span>
                )}
              </div>
            </div>

            {updateStatus.has_update && updateStatus.commits.length > 0 && (
              <div className="update-commit-list">
                <div className="muted" style={{ fontSize: 11, fontWeight: 600, marginBottom: 4 }}>
                  最新推送内容：
                </div>
                {updateStatus.commits.slice(0, 6).map((c) => (
                  <div key={c.sha} className="update-commit-item">
                    <span className="mono" style={{ color: "var(--brand)", fontSize: 10.5, flexShrink: 0 }}>
                      {c.short_sha}
                    </span>
                    <span className="truncate" title={c.message}>
                      {c.message}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </>
        )}

        {hasActiveTasks && (
          <div className="update-warn-box">
            <strong><Icon name="alert" size={12} /> 有进行中的任务，暂不可更新</strong>
            <div style={{ marginTop: 3 }}>
              运行中：{activeTaskNames.slice(0, 3).join("、") || "后台任务"}。请先暂停或等待任务完成后再来更新。
            </div>
          </div>
        )}

        {updateApplyError && (
          <div className="update-err-box">
            <strong>更新未执行</strong>
            <div style={{ marginTop: 2 }}>{updateApplyError}</div>
          </div>
        )}

        {updateApplyResult && updateApplyResult.ok && (
          <div className="update-ok-box">
            <strong><Icon name="check" size={12} /> 更新完成（更新 {updateApplyResult.updated_files} 个文件）</strong>
            <div style={{ marginTop: 3 }}>
              已完整保留：{updateApplyResult.preserved.join("、")}
            </div>
            {updateApplyResult.web_note && (
              <div className="muted" style={{ marginTop: 2, fontSize: 11 }}>
                {updateApplyResult.web_note}
              </div>
            )}
            <div style={{ marginTop: 6, display: "flex", gap: 6 }}>
              <button
                type="button"
                className="btn btn-primary btn-xs"
                onClick={() => window.location.reload()}
              >
                刷新页面
              </button>
              <span className="muted" style={{ fontSize: 10.5, alignSelf: "center" }}>
                重启服务后后端更新生效
              </span>
            </div>
          </div>
        )}

        <div className="muted" style={{ fontSize: 10.5, lineHeight: 1.45 }}>
          原目录原地更新（保留工作区、模型卡片与密钥）
          {updateStatus?.checked_at ? ` · 上次检查 ${fmtShortTime(updateStatus.checked_at)}` : ""}
        </div>

        {updateStatus?.has_update && !updateApplyResult?.ok && (
          <button
            type="button"
            className="btn btn-primary btn-sm"
            style={{ width: "100%", justifyContent: "center" }}
            disabled={updateApplying || hasActiveTasks}
            title={hasActiveTasks ? "请先暂停进行中的任务后再更新" : "从 GitHub 自动克隆并原地更新"}
            onClick={handleApply}
          >
            {updateApplying
              ? "正在克隆并原地更新…"
              : hasActiveTasks
                ? "请先暂停进行中的任务"
                : "一键从 GitHub 克隆更新"}
          </button>
        )}
      </div>
    </div>
  );
}
