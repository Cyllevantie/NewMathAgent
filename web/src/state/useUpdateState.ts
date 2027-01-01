/* Startup, periodic, and manual GitHub branch update checker & safe in-place update state hook. */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiHttpError, applySystemUpdate, checkSystemUpdate } from "../api/client";
import type { SystemUpdateApplyResult, SystemUpdateStatus } from "../types/studio";

const STARTUP_CHECK_DELAY_MS = 2500;
const PERIODIC_CHECK_INTERVAL_MS = 30 * 60 * 1000;

export function useUpdateState(showToast: (msg: string) => void) {
  const [updateStatus, setUpdateStatus] = useState<SystemUpdateStatus | null>(null);
  const [checking, setChecking] = useState(false);
  const [updateCheckError, setUpdateCheckError] = useState("");
  const [lastSuccessfulUpdateCheck, setLastSuccessfulUpdateCheck] = useState("");

  const [applying, setApplying] = useState(false);
  const [applyResult, setApplyResult] = useState<SystemUpdateApplyResult | null>(null);
  const [applyError, setApplyError] = useState("");
  const lastNotifiedShaRef = useRef<string>("");
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const checkNow = useCallback(
    async (opts?: { force?: boolean; silent?: boolean }) => {
      const force = Boolean(opts?.force);
      const silent = Boolean(opts?.silent);
      setChecking(true);
      try {
        const res = await checkSystemUpdate(force);
        if (!mountedRef.current) return res;
        setUpdateStatus(res);
        setUpdateCheckError(res.ok ? "" : res.error || "未能联系更新服务");
        if (res.ok) setLastSuccessfulUpdateCheck(res.checked_at || new Date().toISOString());
        if (res.ok && res.has_update && res.remote_sha) {
          if (lastNotifiedShaRef.current !== res.remote_sha) {
            lastNotifiedShaRef.current = res.remote_sha;
            showToast(
              `发现分支 ${res.branch} 有新更新（领先 ${res.behind_count || 1} 个提交），可点击左下角「更新」查看`,
            );
          }
        } else if (!silent) {
          if (!res.ok) {
            showToast(res.error || "检查更新失败，请检查网络或代理设置");
          } else {
            showToast(`当前分支 ${res.branch} 已是最新版本`);
          }
        }
        return res;
      } catch (err) {
        if (!mountedRef.current) return null;
        const msg = err instanceof Error ? err.message : "检查更新失败";
        setUpdateCheckError(msg);
        if (!silent) {
          showToast(msg.includes("404") ? "当前后端进程尚未加载更新接口，重启本地服务后可用" : msg);
        }
        return null;
      } finally {
        if (mountedRef.current) setChecking(false);
      }
    },
    [showToast],
  );

  // Automatic check on startup + periodic background checks every 30 minutes.
  useEffect(() => {
    const bootTimer = window.setTimeout(() => {
      void checkNow({ force: false, silent: true });
    }, STARTUP_CHECK_DELAY_MS);
    const intervalId = window.setInterval(() => {
      void checkNow({ force: true, silent: true });
    }, PERIODIC_CHECK_INTERVAL_MS);
    return () => {
      window.clearTimeout(bootTimer);
      window.clearInterval(intervalId);
    };
  }, [checkNow]);

  const applyNow = useCallback(async () => {
    setApplying(true);
    setApplyError("");
    setApplyResult(null);
    try {
      const res = await applySystemUpdate(true);
      if (!mountedRef.current) return res;
      setApplyResult(res);
      showToast("更新完成！旧工作区与配置已完整保留");
      // Refresh status snapshot after updating.
      void checkNow({ force: true, silent: true });
      return res;
    } catch (err) {
      if (!mountedRef.current) return null;
      let msg = err instanceof Error ? err.message : "更新失败";
      if (err instanceof ApiHttpError && err.status === 409) {
        msg = err.message || "检测到有进行中的任务，请先暂停任务后再来更新。";
      }
      setApplyError(msg);
      showToast(msg);
      void checkNow({ force: false, silent: true });
      return null;
    } finally {
      if (mountedRef.current) setApplying(false);
    }
  }, [checkNow, showToast]);

  const clearUpdateResult = useCallback(() => {
    setApplyResult(null);
    setApplyError("");
  }, []);

  return useMemo(
    () => ({
      updateStatus,
      updateChecking: checking,
      updateCheckError,
      lastSuccessfulUpdateCheck,
      updateApplying: applying,
      updateApplyResult: applyResult,
      updateApplyError: applyError,
      checkForUpdates: checkNow,
      applySystemUpdateNow: applyNow,
      clearUpdateResult,
    }),
    [applyError, applyNow, applyResult, applying, checkNow, checking, clearUpdateResult, updateStatus, updateCheckError, lastSuccessfulUpdateCheck],
  );
}
