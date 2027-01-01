/* Floating windows, detached panels, minimized dock, and figure pin annotation state synchronized with composer chips. */

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { PANEL_LABELS } from "../data/constants";
import { readSessionUi, uiKey, writeSessionUi } from "../hooks/useSessionUi";
import { fullPathOf } from "../lib/format";
import { playMinimizeAnimation, playRestoreAnimation } from "../lib/windowGenieAnimation";
import { installOpenOriginTracker, playFocusPulse, playOpenAnimation } from "../lib/windowOpenAnimation";

if (typeof window !== "undefined") installOpenOriginTracker();
import type {
  ComposerRegion,
  DetachablePanelId,
  DetachedPanel,
  FigureItem,
  FigurePin,
  FileItem,
  OpenViewerSpec,
  PaletteId,
  ViewerWindow,
  ViewId,
  WorkItem,
} from "../types/studio";
import type { ViewerPatch } from "./workActions";

interface UseWindowsStateArgs {
  activeWorkRef: React.MutableRefObject<WorkItem>;
  atlasPalette: PaletteId;
  setWorks: React.Dispatch<React.SetStateAction<WorkItem[]>>;
  view: ViewId;
  setView: (view: ViewId) => void;
  composerRegionsRef: React.MutableRefObject<ComposerRegion[]>;
  setComposerRegions: React.Dispatch<React.SetStateAction<ComposerRegion[]>>;
  getComposerRegionsForWork?: (workId: string) => ComposerRegion[];
  updateComposerRegionsForWork?: (
    workId: string | undefined,
    updater: (prev: ComposerRegion[]) => ComposerRegion[],
  ) => void;
  showToast: (msg: string) => void;
}

const viewerLayoutKey = uiKey("viewer-layout");
const panelLayoutKey = uiKey("detached-panel-layout");
type DetachedPanels = Partial<Record<DetachablePanelId, DetachedPanel>>;

export function clampWindowRect<T extends { x: number; y: number; w: number; h: number }>(
  rect: T,
  viewportW = typeof window !== "undefined" ? window.innerWidth : 1280,
  viewportH = typeof window !== "undefined" ? window.innerHeight : 800,
): T {
  const safeVW = Math.max(320, viewportW || 1280);
  const safeVH = Math.max(240, viewportH || 800);
  const w = Math.max(220, Math.min(rect.w, safeVW - 24));
  const h = Math.max(160, Math.min(rect.h, safeVH - 24));
  const x = Math.max(8, Math.min(rect.x, Math.max(8, safeVW - Math.min(w, 160))));
  const y = Math.max(8, Math.min(rect.y, Math.max(8, safeVH - 56)));
  return { ...rect, x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) };
}

function hasWindowRect(value: unknown): value is Pick<ViewerWindow, "x" | "y" | "w" | "h" | "z"> {
  if (!value || typeof value !== "object") return false;
  const rect = value as Record<string, unknown>;
  return ["x", "y", "w", "h", "z"].every((key) => Number.isFinite(rect[key])) &&
    (rect.w as number) > 0 && (rect.h as number) > 0;
}

function restoreViewerLayout(): ViewerWindow[] {
  const stored = readSessionUi<ViewerWindow[]>(viewerLayoutKey, [], Array.isArray);
  return stored.filter((row) => hasWindowRect(row) && typeof row.id === "string" &&
    typeof row.title === "string" && (row.kind === "file" || row.kind === "figure"))
    .map((row) => clampWindowRect({ ...row, minimized: Boolean(row.minimized), savedPins: [], draftPin: null, selectedPinId: null }));
}

function restorePanelLayout(): DetachedPanels {
  const stored = readSessionUi<DetachedPanels>(panelLayoutKey, {});
  return Object.fromEntries(Object.entries(stored)
    .filter(([id, panel]) => Object.hasOwn(PANEL_LABELS, id) && hasWindowRect(panel))
    .map(([id, panel]) => [id, clampWindowRect({ ...panel, flash: false })]));
}

/** Minimized chips in the aside dock belong only to the workspace that opened them.
 *  Windows without a projectId (e.g. global atlas template previews) remain visible in every workspace. */
export function minimizedViewersForWork(windows: ViewerWindow[], workId: string): ViewerWindow[] {
  return windows.filter((vw) => vw.minimized && (!vw.projectId || vw.projectId === workId));
}

export function useWindowsState({
  activeWorkRef,
  atlasPalette,
  setWorks,
  view,
  setView,
  composerRegionsRef,
  setComposerRegions,
  getComposerRegionsForWork,
  updateComposerRegionsForWork,
  showToast,
}: UseWindowsStateArgs) {
  const applyRegionsForWork = useCallback(
    (workId: string | undefined, updater: (prev: ComposerRegion[]) => ComposerRegion[]) => {
      if (updateComposerRegionsForWork) {
        updateComposerRegionsForWork(workId, updater);
      } else {
        setComposerRegions(updater);
      }
    },
    [setComposerRegions, updateComposerRegionsForWork],
  );
  const [viewerWindows, setViewerWindows] = useState(restoreViewerLayout);
  const [detachedPanels, setDetachedPanels] = useState(restorePanelLayout);

  useLayoutEffect(() => {
    const layout = viewerWindows
      .filter((row) => !row.projectId?.startsWith("work-"))
      .map(({ content: _content, savedPins: _pins, draftPin: _draft, selectedPinId: _selected, previewUrl, ...row }) => ({
        ...row, previewUrl: previewUrl?.startsWith("/api/") ? previewUrl : undefined,
      }));
    writeSessionUi(viewerLayoutKey, layout);
  }, [viewerWindows]);
  useLayoutEffect(() => { writeSessionUi(panelLayoutKey, detachedPanels); }, [detachedPanels]);

  const viewerWindowsRef = useRef(viewerWindows);
  viewerWindowsRef.current = viewerWindows;
  const pendingOpenIdsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (!pendingOpenIdsRef.current.size) return;
    const ids: string[] = [];
    for (const vw of viewerWindows) {
      if (!vw.minimized && pendingOpenIdsRef.current.has(vw.id)) {
        pendingOpenIdsRef.current.delete(vw.id);
        ids.push(vw.id);
      }
    }
    if (!ids.length) return;
    const raf = requestAnimationFrame(() => {
      ids.forEach((id) => playOpenAnimation(id));
    });
    return () => cancelAnimationFrame(raf);
  }, [viewerWindows]);
  const nextWinZRef = useRef(Math.max(90, ...viewerWindows.map((window) => window.z), ...Object.values(detachedPanels).map((panel) => panel.z)));
  const nextPinSeqRef = useRef(1);
  const focusTimersRef = useRef<Set<number>>(new Set());
  const restoreRafsRef = useRef<Map<string, number>>(new Map());
  useEffect(() => {
    const timers = focusTimersRef.current;
    const rafs = restoreRafsRef.current;
    return () => {
      timers.forEach((id) => window.clearTimeout(id));
      timers.clear();
      rafs.forEach((rafId) => cancelAnimationFrame(rafId));
      rafs.clear();
    };
  }, []);
  const allocateWinZ = useCallback(() => ++nextWinZRef.current, []);

  const openViewer = useCallback(
    (spec: OpenViewerSpec) => {
      const z = ++nextWinZRef.current;
      const existingNow = viewerWindowsRef.current.find((v) => v.id === spec.id);
      if (existingNow) {
        if (existingNow.minimized) pendingOpenIdsRef.current.add(spec.id);
        else playFocusPulse(spec.id);
      } else {
        pendingOpenIdsRef.current.add(spec.id);
      }
      setViewerWindows((prev) => {
        const existing = prev.find((v) => v.id === spec.id);
        if (existing) {
          return prev.map((v) =>
            v.id === spec.id
              ? {
                  ...v,
                  ...spec,
                  minimized: false,
                  z,
                  tplId: spec.tplId ?? v.tplId,
                  palette: spec.palette ?? v.palette,
                  previewUrl: spec.previewUrl ?? v.previewUrl,
                  content: spec.content !== undefined ? spec.content : v.content,
                }
              : v,
          );
        }
        const offset = (prev.length % 5) * 26;
        const w = Math.min(spec.kind === "figure" ? 780 : 660, window.innerWidth - 64);
        const h = Math.min(spec.kind === "figure" ? 560 : 500, window.innerHeight - 64);
        const x = Math.max(32, Math.round((window.innerWidth - w) / 2) + offset);
        const y = Math.max(32, Math.round((window.innerHeight - h) / 2) + offset);
        const regionsForViewer =
          spec.kind === "figure"
            ? (spec.projectId && spec.projectId !== activeWorkRef.current?.id && getComposerRegionsForWork
                ? getComposerRegionsForWork(spec.projectId)
                : composerRegionsRef.current)
            : [];
        const restoredPins =
          spec.kind === "figure"
            ? regionsForViewer
                .filter((rg) => rg.winId === spec.id && rg.pin)
                .map((rg) => ({ ...rg.pin }))
            : [];
        return [
          ...prev,
          {
            ...spec,
            savedPins: restoredPins,
            draftPin: null,
            selectedPinId: null,
            minimized: false,
            x,
            y,
            w,
            h,
            z,
          },
        ];
      });
    },
    [activeWorkRef, composerRegionsRef, getComposerRegionsForWork],
  );

  const openFileViewer = useCallback(
    (file: FileItem, sourceWork?: WorkItem) => {
      const w = sourceWork || activeWorkRef.current;
      const winId = `file-${w?.id || "demo"}-${file.id}`;
      const isDemo = Boolean(w?.isDemo);
      openViewer({
        id: winId,
        kind: "file",
        projectId: w?.id,
        fileId: file.id,
        artifactPath: file.artifactPath,
        ext: file.ext,
        readableText: file.readableText,
        previewKind: file.previewKind,
        sizeBytes: file.sizeBytes,
        title: file.name,
        sourceFile: file.name,
        sourcePath: w && !w.isDemo ? file.artifactPath || file.name : w ? fullPathOf(w, file.name) : file.name,
        content: isDemo ? file.content || "" : "",
      });
    },
    [activeWorkRef, openViewer],
  );

  const openFigureViewer = useCallback(
    (fig: FigureItem, sourceWork?: WorkItem) => {
      const w = sourceWork || activeWorkRef.current;
      const sf = fig.file || `figures/${fig.id}.svg`;
      openViewer({
        id: `fig-${w?.id || "demo"}-${fig.id}`,
        kind: "figure",
        projectId: w?.id,
        figId: fig.id,
        title: fig.title,
        tplId: fig.tplId,
        palette: fig.palette || atlasPalette,
        previewUrl: fig.previewUrl,
        caption: fig.caption,
        sourceFile: sf,
        sourcePath: w && !w.isDemo ? sf : w ? fullPathOf(w, sf) : sf,
        stage: fig.stage || "论文配图",
        section: fig.section || "",
        format: fig.format || "SVG / PDF · 300 DPI",
        size: fig.size || "140 KB",
      });
    },
    [activeWorkRef, atlasPalette, openViewer],
  );

  const minimizeViewer = useCallback((winId: string) => {
    const pendingRaf = restoreRafsRef.current.get(winId);
    if (pendingRaf !== undefined) {
      cancelAnimationFrame(pendingRaf);
      restoreRafsRef.current.delete(winId);
    }
    // Start Genie suction animation using the live DOM element, then remove it from the layout.
    playMinimizeAnimation(winId);
    setViewerWindows((prev) => prev.map((v) => (v.id === winId ? { ...v, minimized: true } : v)));
  }, []);

  const restoreViewer = useCallback((winId: string) => {
    const existing = viewerWindowsRef.current.find((v) => v.id === winId);
    if (!existing || !existing.minimized) return;
    // Capture minimized chip rect synchronously (before React unmounts the chip), then animate window out.
    const chipEl = document.querySelector<HTMLElement>(
      `#minimized-dock .min-tab[data-restore-viewer="${CSS.escape(winId)}"]`,
    );
    const rect = chipEl?.getBoundingClientRect();
    const chipRect = rect
      ? { left: rect.left, top: rect.top, width: rect.width, height: rect.height }
      : null;
    if (chipEl) {
      // Shrink the chip into place immediately so the visual handoff feels continuous.
      chipEl.style.transition = "transform 160ms ease, opacity 160ms ease";
      chipEl.style.transform = "scale(0.6)";
      chipEl.style.opacity = "0";
    }
    const z = ++nextWinZRef.current;
    setViewerWindows((prev) => prev.map((v) => (v.id === winId ? { ...v, minimized: false, z } : v)));
    // Defer one frame so the minimized chip has unmounted and the viewer is mounted at its real rect.
    const prevRaf = restoreRafsRef.current.get(winId);
    if (prevRaf !== undefined) cancelAnimationFrame(prevRaf);
    const rafId = requestAnimationFrame(() => {
      restoreRafsRef.current.delete(winId);
      playRestoreAnimation(winId, chipRect);
    });
    restoreRafsRef.current.set(winId, rafId);
  }, []);

  const closeViewer = useCallback((winId: string) => {
    const pendingRaf = restoreRafsRef.current.get(winId);
    if (pendingRaf !== undefined) {
      cancelAnimationFrame(pendingRaf);
      restoreRafsRef.current.delete(winId);
    }
    setViewerWindows((prev) => prev.filter((v) => v.id !== winId));
  }, []);

  const reorderMinimizedViewer = useCallback((fromId: string, toId: string) => {
    if (fromId === toId) return;
    setViewerWindows((prev) => {
      const f = prev.findIndex((v) => v.id === fromId);
      const t = prev.findIndex((v) => v.id === toId);
      if (f < 0 || t < 0) return prev;
      const next = [...prev];
      const [moved] = next.splice(f, 1);
      next.splice(t, 0, moved);
      return next;
    });
  }, []);

  const detachPanel = useCallback(
    (panelId: DetachablePanelId, startX?: number, startY?: number) => {
      const z = ++nextWinZRef.current;
      setDetachedPanels((prev) => {
        if (prev[panelId]) return { ...prev, [panelId]: { ...prev[panelId]!, z } };
        const isWide = panelId === "atlas" || panelId === "portfolio";
        const w = isWide ? 620 : 540;
        const h = isWide ? 500 : 440;
        const x = Math.min(window.innerWidth - w - 20, Math.max(30, (startX || 320) - 80));
        const y = Math.min(window.innerHeight - h - 20, Math.max(50, (startY || 120) - 20));
        const wId = activeWorkRef.current?.id;
        return { ...prev, [panelId]: { x, y, w, h, z, flash: false, workId: wId } };
      });
      if (panelId === "figures" || panelId === "files" || panelId === "revisions") {
        setWorks((prev) =>
          prev.map((wk) =>
            wk.id === activeWorkRef.current?.id && wk.asideTab === panelId ? { ...wk, asideTab: "stage-detail" } : wk,
          ),
        );
      }
      if (view === panelId) setView("workbench");
    },
    [activeWorkRef, setView, setWorks, view],
  );

  const focusDetachedPanel = useCallback((panelId: DetachablePanelId) => {
    const z = ++nextWinZRef.current;
    setDetachedPanels((prev) => {
      const p = prev[panelId];
      return p ? { ...prev, [panelId]: { ...p, z, flash: true } } : prev;
    });
    const timerId = window.setTimeout(() => {
      focusTimersRef.current.delete(timerId);
      setDetachedPanels((prev) => {
        const p = prev[panelId];
        return p ? { ...prev, [panelId]: { ...p, flash: false } } : prev;
      });
    }, 650);
    focusTimersRef.current.add(timerId);
  }, []);

  const closeDetachedPanel = useCallback((panelId: DetachablePanelId) => {
    setDetachedPanels((prev) => {
      if (!prev[panelId]) return prev;
      const next = { ...prev };
      delete next[panelId];
      return next;
    });
  }, []);

  const bringWindowToFront = useCallback((type: "viewer" | "panel", id: string) => {
    if (type === "viewer") {
      setViewerWindows((prev) => {
        const target = prev.find((v) => v.id === id);
        if (!target || target.z >= nextWinZRef.current) return prev;
        const z = ++nextWinZRef.current;
        return prev.map((v) => (v.id === id ? { ...v, z } : v));
      });
    } else {
      setDetachedPanels((prev) => {
        const key = id as DetachablePanelId;
        const p = prev[key];
        if (!p || p.z >= nextWinZRef.current) return prev;
        const z = ++nextWinZRef.current;
        return { ...prev, [key]: { ...p, z } };
      });
    }
  }, []);

  const updateWindowRect = useCallback(
    (type: "viewer" | "panel", id: string, rect: { x?: number; y?: number; w?: number; h?: number }) => {
      if (type === "viewer") {
        setViewerWindows((prev) =>
          prev.map((v) =>
            v.id === id ? { ...v, x: rect.x ?? v.x, y: rect.y ?? v.y, w: rect.w ?? v.w, h: rect.h ?? v.h } : v,
          ),
        );
      } else {
        setDetachedPanels((prev) => {
          const key = id as DetachablePanelId;
          const p = prev[key];
          return p
            ? { ...prev, [key]: { ...p, x: rect.x ?? p.x, y: rect.y ?? p.y, w: rect.w ?? p.w, h: rect.h ?? p.h } }
            : prev;
        });
      }
    },
    [],
  );

  const setViewerDraftPin = useCallback((winId: string, draftPin: Omit<FigurePin, "id"> | null) => {
    setViewerWindows((prev) =>
      prev.map((v) => (v.id === winId ? { ...v, draftPin, selectedPinId: draftPin ? null : v.selectedPinId } : v)),
    );
  }, []);

  const selectViewerPin = useCallback((winId: string, pinId: string | null) => {
    setViewerWindows((prev) =>
      prev.map((v) => (v.id === winId ? { ...v, selectedPinId: pinId, draftPin: pinId ? null : v.draftPin } : v)),
    );
  }, []);

  const confirmFigPin = useCallback(
    (winId: string, note: string): boolean => {
      const trimmed = note.trim();
      if (!trimmed) {
        showToast("请先输入想修改的内容");
        return false;
      }
      const vw = viewerWindowsRef.current.find((v) => v.id === winId);
      if (!vw || !vw.draftPin) return false;
      const pin: FigurePin = { id: `pin-${nextPinSeqRef.current++}`, ...vw.draftPin, note: trimmed };
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId ? { ...v, savedPins: [...v.savedPins, pin], draftPin: null, selectedPinId: null } : v,
        ),
      );
      const targetWorkId = vw.projectId;
      applyRegionsForWork(targetWorkId, (prev) => [
        ...prev,
        {
          pinId: pin.id,
          winId: vw.id,
          figId: vw.figId || null,
          sourceFile: vw.sourceFile || vw.title,
          regionLabel: pin.regionLabel,
          note: trimmed,
          pin: { ...pin },
        },
      ]);
      const isCrossWorkspace = Boolean(targetWorkId && targetWorkId !== activeWorkRef.current?.id);
      showToast(
        isCrossWorkspace
          ? `已暂存到所属作品输入栏：${vw.sourceFile || vw.title}`
          : `已提交到输入栏：${vw.sourceFile || vw.title}`,
      );
      return true;
    },
    [activeWorkRef, applyRegionsForWork, showToast],
  );

  const updateFigPinNote = useCallback(
    (winId: string, pinId: string, nextNote: string) => {
      const vw = viewerWindowsRef.current.find((v) => v.id === winId);
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId ? { ...v, savedPins: v.savedPins.map((p) => (p.id === pinId ? { ...p, note: nextNote } : p)) } : v,
        ),
      );
      applyRegionsForWork(vw?.projectId, (prev) =>
        prev.map((rg) =>
          rg.pinId === pinId && rg.winId === winId
            ? { ...rg, note: nextNote, pin: { ...rg.pin, note: nextNote } }
            : rg,
        ),
      );
    },
    [applyRegionsForWork],
  );

  const updateFigPinGeometry = useCallback(
    (winId: string, pinId: string, patch: Partial<FigurePin>) => {
      const vw = viewerWindowsRef.current.find((v) => v.id === winId);
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId ? { ...v, savedPins: v.savedPins.map((p) => (p.id === pinId ? { ...p, ...patch } : p)) } : v,
        ),
      );
      applyRegionsForWork(vw?.projectId, (prev) =>
        prev.map((rg) =>
          rg.pinId === pinId && rg.winId === winId
            ? { ...rg, regionLabel: patch.regionLabel ?? rg.regionLabel, pin: { ...rg.pin, ...patch } }
            : rg,
        ),
      );
    },
    [applyRegionsForWork],
  );

  const deleteFigPin = useCallback(
    (winId: string, pinId: string) => {
      const vw = viewerWindowsRef.current.find((v) => v.id === winId);
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId
            ? {
                ...v,
                savedPins: v.savedPins.filter((p) => p.id !== pinId),
                selectedPinId: v.selectedPinId === pinId ? null : v.selectedPinId,
              }
            : v,
        ),
      );
      applyRegionsForWork(vw?.projectId, (prev) =>
        prev.filter((rg) => !(rg.pinId === pinId && (!winId || rg.winId === winId))),
      );
    },
    [applyRegionsForWork],
  );

  const clearSentPins = useCallback((sentPinIds: Set<string>) => {
    if (!sentPinIds.size) return;
    setViewerWindows((prev) =>
      prev.map((vw) => ({
        ...vw,
        savedPins: vw.savedPins.filter((p) => !sentPinIds.has(p.id)),
        selectedPinId: vw.selectedPinId && sentPinIds.has(vw.selectedPinId) ? null : vw.selectedPinId,
      })),
    );
  }, []);

  const applyViewerPatches = useCallback((patches: ViewerPatch[]) => {
    if (!patches.length) return;
    setViewerWindows((prev) =>
      prev.map((vw) => {
        let next = vw;
        patches.forEach((u) => {
          if (vw.projectId && vw.projectId !== (u.projectId || activeWorkRef.current.id)) return;
          if (u.fileId && vw.fileId === u.fileId && u.content !== undefined) next = { ...next, content: u.content };
          if (u.winId && vw.id === u.winId && u.caption !== undefined) next = { ...next, caption: u.caption };
          if (u.figId && vw.figId === u.figId && !vw.artistId) {
            next = {
              ...next,
              tplId: u.tplId ?? next.tplId,
              palette: u.palette ?? next.palette,
              caption: u.caption !== undefined ? u.caption : next.caption,
              previewUrl: u.previewUrl !== undefined ? u.previewUrl : next.previewUrl,
            };
          }
        });
        return next;
      }),
    );
  }, [activeWorkRef]);

  const focusComposerRegion = useCallback(
    (idx: number) => {
      const rg = composerRegionsRef.current[idx];
      if (!rg) return;
      const existing = viewerWindowsRef.current.find((v) => v.id === rg.winId);
      if (!existing && rg.figId) {
        const fig = activeWorkRef.current?.figures.find((f) => f.id === rg.figId);
        if (fig) openFigureViewer(fig);
      }
      const z = ++nextWinZRef.current;
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === rg.winId ? { ...v, minimized: false, z, draftPin: null, selectedPinId: rg.pinId || null } : v,
        ),
      );
    },
    [activeWorkRef, composerRegionsRef, openFigureViewer],
  );

  const closeProjectViewers = useCallback((projectId: string) => {
    setViewerWindows((prev) => prev.filter((v) => v.projectId !== projectId));
  }, []);

  return useMemo(
    () => ({
      viewerWindows,
      viewerWindowsRef,
      detachedPanels,
      allocateWinZ,
      openViewer,
      openFileViewer,
      openFigureViewer,
      minimizeViewer,
      restoreViewer,
      closeViewer,
      closeProjectViewers,
      reorderMinimizedViewer,
      detachPanel,
      focusDetachedPanel,
      closeDetachedPanel,
      bringWindowToFront,
      updateWindowRect,
      setViewerDraftPin,
      selectViewerPin,
      confirmFigPin,
      updateFigPinNote,
      updateFigPinGeometry,
      deleteFigPin,
      clearSentPins,
      applyViewerPatches,
      focusComposerRegion,
    }),
    [
      allocateWinZ,
      applyViewerPatches,
      bringWindowToFront,
      clearSentPins,
      closeDetachedPanel,
      closeProjectViewers,
      closeViewer,
      confirmFigPin,
      deleteFigPin,
      detachPanel,
      detachedPanels,
      focusComposerRegion,
      focusDetachedPanel,
      minimizeViewer,
      openFigureViewer,
      openFileViewer,
      openViewer,
      reorderMinimizedViewer,
      restoreViewer,
      selectViewerPin,
      setViewerDraftPin,
      updateFigPinGeometry,
      updateFigPinNote,
      updateWindowRect,
      viewerWindows,
    ],
  );
}
