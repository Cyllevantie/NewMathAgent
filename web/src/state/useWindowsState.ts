/* Floating windows, detached panels, minimized dock, and figure pin annotation state synchronized with composer chips. */

import { useCallback, useMemo, useRef, useState } from "react";
import { fetchArtifactText, fetchWorkspaceDocumentContent } from "../api/client";
import { fullPathOf } from "../lib/format";
import type {
  AtlasTemplate,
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
  setView: React.Dispatch<React.SetStateAction<ViewId>>;
  composerRegionsRef: React.MutableRefObject<ComposerRegion[]>;
  setComposerRegions: React.Dispatch<React.SetStateAction<ComposerRegion[]>>;
  showToast: (msg: string) => void;
}

export function useWindowsState({
  activeWorkRef,
  atlasPalette,
  setWorks,
  setView,
  composerRegionsRef,
  setComposerRegions,
  showToast,
}: UseWindowsStateArgs) {
  const [viewerWindows, setViewerWindows] = useState<ViewerWindow[]>([]);
  const [detachedPanels, setDetachedPanels] = useState<Partial<Record<DetachablePanelId, DetachedPanel>>>({});

  const viewerWindowsRef = useRef(viewerWindows);
  viewerWindowsRef.current = viewerWindows;
  const nextWinZRef = useRef(90);
  const nextPinSeqRef = useRef(1);

  const openViewer = useCallback(
    (spec: OpenViewerSpec) => {
      const z = ++nextWinZRef.current;
      setViewerWindows((prev) => {
        const existing = prev.find((v) => v.id === spec.id);
        if (existing) {
          return prev.map((v) =>
            v.id === spec.id
              ? {
                  ...v,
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
        const restoredPins =
          spec.kind === "figure"
            ? composerRegionsRef.current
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
    [composerRegionsRef],
  );

  const openFileViewer = useCallback(
    (file: FileItem) => {
      const w = activeWorkRef.current;
      const winId = `file-${file.id}`;
      openViewer({
        id: winId,
        kind: "file",
        projectId: w?.id,
        fileId: file.id,
        artifactPath: file.artifactPath,
        title: file.name,
        sourceFile: file.name,
        sourcePath: w && !w.isDemo ? file.artifactPath || file.name : w ? fullPathOf(w, file.name) : file.name,
        content: file.content || (file.artifactPath ? "正在加载文件内容…" : ""),
      });
      if (!file.content && file.artifactPath && w && !w.isDemo) {
        const rel = file.artifactPath;
        fetchWorkspaceDocumentContent(w.id, rel)
          .then((res) => res.content)
          .catch(() => fetchArtifactText(w.id, rel.replace(/^产物\//, "")))
          .then((txt) => {
            setWorks((prev) =>
              prev.map((wk) =>
                wk.id === w.id
                  ? { ...wk, files: wk.files.map((f) => (f.id === file.id ? { ...f, content: txt } : f)) }
                  : wk,
              ),
            );
            setViewerWindows((prev) => prev.map((vw) => (vw.id === winId ? { ...vw, content: txt } : vw)));
          })
          .catch(() => {
            setViewerWindows((prev) =>
              prev.map((vw) =>
                vw.id === winId ? { ...vw, content: "（该文件为二进制格式或暂不支持纯文本预览）" } : vw,
              ),
            );
          });
      }
    },
    [activeWorkRef, openViewer, setWorks],
  );

  const openFigureViewer = useCallback(
    (fig: FigureItem) => {
      const w = activeWorkRef.current;
      const sf = fig.file || `figures/${fig.id}.svg`;
      openViewer({
        id: `fig-${fig.id}`,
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

  const openAtlasViewer = useCallback(
    (tpl: AtlasTemplate) => {
      openViewer({
        id: `atlas-${tpl.id}`,
        kind: "figure",
        title: tpl.title,
        tplId: tpl.id,
        palette: atlasPalette,
        caption: tpl.desc,
        sourceFile: `atlas/${tpl.id}.svg`,
        sourcePath: `atlas/${tpl.id}.svg`,
        stage: "图集模板",
        section: tpl.section,
        format: "SVG 矢量模板",
        size: "可复用",
      });
    },
    [atlasPalette, openViewer],
  );

  const minimizeViewer = useCallback((winId: string) => {
    setViewerWindows((prev) => prev.map((v) => (v.id === winId ? { ...v, minimized: true } : v)));
  }, []);

  const restoreViewer = useCallback((winId: string) => {
    const z = ++nextWinZRef.current;
    setViewerWindows((prev) => prev.map((v) => (v.id === winId ? { ...v, minimized: false, z } : v)));
  }, []);

  const closeViewer = useCallback((winId: string) => {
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
        return { ...prev, [panelId]: { x, y, w, h, z, flash: false } };
      });
      if (panelId === "figures" || panelId === "files" || panelId === "revisions") {
        setWorks((prev) =>
          prev.map((wk) =>
            wk.id === activeWorkRef.current?.id && wk.asideTab === panelId ? { ...wk, asideTab: "stage-detail" } : wk,
          ),
        );
      }
      setView((cur) => (cur === panelId ? "workbench" : cur));
    },
    [activeWorkRef, setView, setWorks],
  );

  const focusDetachedPanel = useCallback((panelId: DetachablePanelId) => {
    const z = ++nextWinZRef.current;
    setDetachedPanels((prev) => {
      const p = prev[panelId];
      return p ? { ...prev, [panelId]: { ...p, z, flash: true } } : prev;
    });
    window.setTimeout(() => {
      setDetachedPanels((prev) => {
        const p = prev[panelId];
        return p ? { ...prev, [panelId]: { ...p, flash: false } } : prev;
      });
    }, 650);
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
      setComposerRegions((prev) => [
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
      showToast(`已提交到输入栏：${vw.sourceFile || vw.title}`);
      return true;
    },
    [setComposerRegions, showToast],
  );

  const updateFigPinNote = useCallback(
    (winId: string, pinId: string, nextNote: string) => {
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId ? { ...v, savedPins: v.savedPins.map((p) => (p.id === pinId ? { ...p, note: nextNote } : p)) } : v,
        ),
      );
      setComposerRegions((prev) =>
        prev.map((rg) =>
          rg.pinId === pinId && rg.winId === winId
            ? { ...rg, note: nextNote, pin: { ...rg.pin, note: nextNote } }
            : rg,
        ),
      );
    },
    [setComposerRegions],
  );

  const updateFigPinGeometry = useCallback(
    (winId: string, pinId: string, patch: Partial<FigurePin>) => {
      setViewerWindows((prev) =>
        prev.map((v) =>
          v.id === winId ? { ...v, savedPins: v.savedPins.map((p) => (p.id === pinId ? { ...p, ...patch } : p)) } : v,
        ),
      );
      setComposerRegions((prev) =>
        prev.map((rg) =>
          rg.pinId === pinId && rg.winId === winId
            ? { ...rg, regionLabel: patch.regionLabel ?? rg.regionLabel, pin: { ...rg.pin, ...patch } }
            : rg,
        ),
      );
    },
    [setComposerRegions],
  );

  const deleteFigPin = useCallback(
    (winId: string, pinId: string) => {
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
      setComposerRegions((prev) => prev.filter((rg) => !(rg.pinId === pinId && (!winId || rg.winId === winId))));
    },
    [setComposerRegions],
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
          if (u.fileId && vw.fileId === u.fileId && u.content !== undefined) next = { ...next, content: u.content };
          if (u.winId && vw.id === u.winId && u.caption !== undefined) next = { ...next, caption: u.caption };
          if (u.figId && vw.figId === u.figId) {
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
  }, []);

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
      openViewer,
      openFileViewer,
      openFigureViewer,
      openAtlasViewer,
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
      openAtlasViewer,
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
