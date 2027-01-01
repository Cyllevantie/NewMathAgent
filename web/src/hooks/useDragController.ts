/* Unified pointer drag controller for figure/atlas cards, reorderable/tearable tabs, nav items, and minimized chips. */

import { useCallback, useEffect, useRef, useState } from "react";
import { useFigureStudio } from "../state/FigureStudioContext";
import { useStudio } from "../state/StudioContext";
import type { AsideTabId, DetachablePanelId, DragItem, FigureItem, NavItemId, PaletteId, WorkItem } from "../types/studio";

export interface DragGhostState {
  visible: boolean;
  tag: string;
  x: number;
  y: number;
  item: DragItem | null;
}

/** Resolve target workspace, figure metadata, and history artistId when dropping a dragged figure
 *  card (including history version cards from another workspace) into the Figure Workbench. */
export function resolveFigureWorkbenchDrop(
  item: DragItem,
  works: Array<Pick<WorkItem, "id" | "figures">>,
  activeWork: Pick<WorkItem, "id" | "figures">,
): { workId: string; fig: FigureItem; forceReload: boolean; artistId?: string } | null {
  if (item.kind !== "figure" || !item.id) return null;
  const targetWork = (item.workId && works.find((w) => w.id === item.workId)) || activeWork;
  const workId = item.workId || targetWork?.id || "";
  if (!workId) return null;
  const indexed = targetWork?.figures.find((f) => f.id === item.id);
  const baseTitle = item.title.split(" · ")[0] || item.title;
  const fig: FigureItem = indexed || {
    id: item.id,
    file: item.file || `figures/${item.id}.png`,
    stage: "论文配图",
    section: "",
    format: "PNG",
    size: "",
    title: baseTitle,
    tplId: item.tplId || "",
    palette: item.palette,
    caption: baseTitle,
    previewUrl: item.previewUrl,
  };
  return {
    workId,
    fig,
    forceReload: Boolean(item.artistId),
    artistId: item.artistId,
  };
}

const HIGHLIGHT_CLASSES = [
  "spring-hover-target",
  "drop-redraw-over",
  "stack-drop-over",
  "drop-active",
  "tab-dragging",
  "tab-swap-over",
  "nav-dragging",
  "nav-swap-over",
  "min-dragging",
  "min-swap-over",
];

function clearHighlights(): void {
  document.body.classList.remove("is-dragging-item");
  document.querySelectorAll(HIGHLIGHT_CLASSES.map((c) => `.${c}`).join(",")).forEach((el) => {
    el.classList.remove(...HIGHLIGHT_CLASSES);
  });
}

function clampGhostPos(cx: number, cy: number, padY: number): { x: number; y: number } {
  const off = padY > 60 ? 14 : 12;
  return {
    x: Math.min(window.innerWidth - 220, cx + off),
    y: Math.min(window.innerHeight - padY, cy + off),
  };
}

export function useDragController(): DragGhostState {
  const studio = useStudio();
  const figStudio = useFigureStudio();
  const studioRef = useRef(studio);
  studioRef.current = studio;
  const figStudioRef = useRef(figStudio);
  figStudioRef.current = figStudio;
  const [ghost, setGhost] = useState<DragGhostState>({ visible: false, tag: "", x: 0, y: 0, item: null });
  const mountedRef = useRef(true);
  const safeSetGhost = useCallback((updater: React.SetStateAction<DragGhostState>) => {
    if (mountedRef.current) setGhost(updater);
  }, []);
  const lastReorderTargetRef = useRef<Record<string, string>>({});

  useEffect(() => {
    mountedRef.current = true;
    let minTabDrag: { winId: string; label: string; sx: number; sy: number; active: boolean; timer: number } | null = null;
    let tabDrag: {
      tabId: AsideTabId;
      label: string;
      tearable: boolean;
      sx: number;
      sy: number;
      active: boolean;
      mode: "reorder" | "detach";
      timer: number;
    } | null = null;
    let navDrag: {
      navId: NavItemId;
      label: string;
      tearable: boolean;
      sx: number;
      sy: number;
      active: boolean;
      mode: "reorder" | "detach";
      timer: number;
    } | null = null;
    let imgDrag: { item: DragItem; sx: number; sy: number; active: boolean; timer: number } | null = null;

    let springTimer: number | null = null;
    let springTargetKey = "";
    let autoScrollRaf: number | null = null;
    let lastPointer = { x: 0, y: 0 };

    const stopAsyncDragHelpers = () => {
      if (springTimer) {
        window.clearTimeout(springTimer);
        springTimer = null;
        springTargetKey = "";
      }
      if (autoScrollRaf) {
        cancelAnimationFrame(autoScrollRaf);
        autoScrollRaf = null;
      }
    };

    const startAutoScroll = () => {
      if (autoScrollRaf) cancelAnimationFrame(autoScrollRaf);
      autoScrollRaf = null;
      const step = () => {
        if (!imgDrag || !imgDrag.active) {
          autoScrollRaf = null;
          return;
        }
        const under = document.elementFromPoint(lastPointer.x, lastPointer.y);
        const scrollables: Element[] = [];
        const asideBody = document.getElementById("aside-body");
        if (asideBody) scrollables.push(asideBody);
        const recentList = document.getElementById("recent-works-list");
        if (recentList) scrollables.push(recentList);
        const winBody = under?.closest(".ps-win-body");
        if (winBody) scrollables.push(winBody);
        scrollables.forEach((box) => {
          const r = box.getBoundingClientRect();
          if (lastPointer.x >= r.left && lastPointer.x <= r.right && lastPointer.y >= r.top && lastPointer.y <= r.bottom) {
            const edge = 58;
            if (lastPointer.y > r.bottom - edge) box.scrollTop += 9;
            else if (lastPointer.y < r.top + edge) box.scrollTop -= 9;
          }
        });
        autoScrollRaf = requestAnimationFrame(step);
      };
      autoScrollRaf = requestAnimationFrame(step);
    };

    const activateImg = (item: DragItem, cx: number, cy: number) => {
      if (!imgDrag) return;
      imgDrag.active = true;
      document.body.classList.add("is-dragging-item");
      const pos = clampGhostPos(cx, cy, 130);
      safeSetGhost({ visible: true, tag: item.title.slice(0, 18), x: pos.x, y: pos.y, item });
      startAutoScroll();
    };

    const activateTab = (td: NonNullable<typeof tabDrag>, cx: number, cy: number) => {
      td.active = true;
      document.body.classList.add("is-dragging-item");
      document.querySelector(`[data-aside-tab="${td.tabId}"]`)?.classList.add("tab-dragging");
      const pos = clampGhostPos(cx, cy, 60);
      safeSetGhost({ visible: true, tag: `${td.label}`, x: pos.x, y: pos.y, item: null });
    };

    const activateNav = (nd: NonNullable<typeof navDrag>, cx: number, cy: number) => {
      nd.active = true;
      document.body.classList.add("is-dragging-item");
      document.querySelector(`[data-nav-drag="${nd.navId}"]`)?.classList.add("nav-dragging");
      const pos = clampGhostPos(cx, cy, 60);
      safeSetGhost({ visible: true, tag: `${nd.label}`, x: pos.x, y: pos.y, item: null });
    };

    const activateMinTab = (md: NonNullable<typeof minTabDrag>, cx: number, cy: number) => {
      md.active = true;
      document.body.classList.add("is-dragging-item");
      document.querySelector(`.min-tab[data-restore-viewer="${CSS.escape(md.winId)}"]`)?.classList.add("min-dragging");
      const pos = clampGhostPos(cx, cy, 60);
      safeSetGhost({ visible: true, tag: `${md.label.slice(0, 20)}`, x: pos.x, y: pos.y, item: null });
    };

    const onPointerDown = (e: PointerEvent) => {
      if (e.button !== 0 || !e.isPrimary) return;
      if (document.querySelector(".modal-backdrop[role='dialog']")) return;
      if (minTabDrag) { window.clearTimeout(minTabDrag.timer); minTabDrag = null; }
      if (tabDrag) { window.clearTimeout(tabDrag.timer); tabDrag = null; }
      if (navDrag) { window.clearTimeout(navDrag.timer); navDrag = null; }
      if (imgDrag) { window.clearTimeout(imgDrag.timer); imgDrag = null; }
      lastReorderTargetRef.current = {};
      const target = e.target as HTMLElement | null;
      if (!target) return;

      const minTabEl = target.closest(".min-tab[data-restore-viewer]") as HTMLElement | null;
      if (minTabEl && !target.closest(".min-tab-close")) {
        const winId = minTabEl.getAttribute("data-restore-viewer") || "";
        const sx = e.clientX;
        const sy = e.clientY;
        minTabDrag = {
          winId,
          label: minTabEl.getAttribute("title") || minTabEl.textContent?.trim() || "",
          sx,
          sy,
          active: false,
          timer: window.setTimeout(() => {
            if (minTabDrag && !minTabDrag.active) activateMinTab(minTabDrag, lastPointer.x || sx, lastPointer.y || sy);
          }, 200),
        };
        return;
      }

      const tabBtn = target.closest("[data-aside-tab]") as HTMLElement | null;
      if (tabBtn) {
        const tabId = tabBtn.getAttribute("data-aside-tab") as AsideTabId;
        const tearable = tabBtn.hasAttribute("data-tear-tab");
        const sx = e.clientX;
        const sy = e.clientY;
        tabDrag = {
          tabId,
          label: tabBtn.textContent?.trim() || "",
          tearable,
          sx,
          sy,
          active: false,
          mode: "reorder",
          timer: window.setTimeout(() => {
            if (tabDrag && !tabDrag.active) activateTab(tabDrag, lastPointer.x || sx, lastPointer.y || sy);
          }, 220),
        };
        return;
      }

      const navEl = target.closest("[data-nav-drag]") as HTMLElement | null;
      if (navEl) {
        const navId = navEl.getAttribute("data-nav-drag") as NavItemId;
        const tearable = navEl.hasAttribute("data-tear-panel");
        const sx = e.clientX;
        const sy = e.clientY;
        navDrag = {
          navId,
          label: (navEl.textContent?.trim() || "").replace(/\d+$/, "").trim(),
          tearable,
          sx,
          sy,
          active: false,
          mode: "reorder",
          timer: window.setTimeout(() => {
            if (navDrag && !navDrag.active) activateNav(navDrag, lastPointer.x || sx, lastPointer.y || sy);
          }, 220),
        };
        return;
      }

      const cardEl = target.closest("[data-drag-kind]") as HTMLElement | null;
      if (cardEl && !target.closest("button")) {
        const item: DragItem = {
          kind: (cardEl.getAttribute("data-drag-kind") as "atlas" | "figure") || "figure",
          id: cardEl.getAttribute("data-drag-id") || "",
          tplId: cardEl.getAttribute("data-drag-tpl") || "flow-t001",
          palette: (cardEl.getAttribute("data-drag-pal") as PaletteId) || studioRef.current.atlasPalette,
          title: cardEl.getAttribute("data-drag-title") || "未命名图片",
          file: cardEl.getAttribute("data-drag-file") || "",
          previewUrl: cardEl.getAttribute("data-drag-preview") || undefined,
          atlasKind: (cardEl.getAttribute("data-atlas-kind") as "flowchart" | "chart" | null) || undefined,
          artistId: cardEl.getAttribute("data-drag-artist") || undefined,
          artistLabel: cardEl.getAttribute("data-drag-artist-label") || undefined,
          workId: cardEl.getAttribute("data-drag-work") || undefined,
        };
        const sx = e.clientX;
        const sy = e.clientY;
        imgDrag = {
          item,
          sx,
          sy,
          active: false,
          timer: window.setTimeout(() => {
            if (imgDrag && !imgDrag.active) activateImg(item, lastPointer.x || sx, lastPointer.y || sy);
          }, 220),
        };
      }
    };

    const onPointerMove = (e: PointerEvent) => {
      lastPointer = { x: e.clientX, y: e.clientY };

      if (minTabDrag) {
        if (!minTabDrag.active) {
          if (Math.hypot(e.clientX - minTabDrag.sx, e.clientY - minTabDrag.sy) > 8) {
            window.clearTimeout(minTabDrag.timer);
            activateMinTab(minTabDrag, e.clientX, e.clientY);
          }
          return;
        }
        const pos = clampGhostPos(e.clientX, e.clientY, 60);
        safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y }));
        document.querySelectorAll(".min-swap-over").forEach((el) => el.classList.remove("min-swap-over"));
        const under = document.elementFromPoint(e.clientX, e.clientY);
        const overMin = under?.closest(".min-tab[data-restore-viewer]") as HTMLElement | null;
        if (overMin) {
          const targetId = overMin.getAttribute("data-restore-viewer");
          if (targetId && targetId !== minTabDrag.winId && lastReorderTargetRef.current.min !== targetId) {
            lastReorderTargetRef.current.min = targetId;
            studioRef.current.reorderMinimizedViewer(minTabDrag.winId, targetId);
          }
          overMin.classList.add("min-swap-over");
        }
        return;
      }

      if (tabDrag) {
        if (!tabDrag.active) {
          if (Math.hypot(e.clientX - tabDrag.sx, e.clientY - tabDrag.sy) > 8) {
            window.clearTimeout(tabDrag.timer);
            activateTab(tabDrag, e.clientX, e.clientY);
          }
          return;
        }
        const pos = clampGhostPos(e.clientX, e.clientY, 60);
        const tabsBar = document.getElementById("aside-tabs-bar");
        const barRect = tabsBar?.getBoundingClientRect();
        const pulledOut = Boolean(barRect && (e.clientY > barRect.bottom + 36 || e.clientY < barRect.top - 36));
        document.querySelectorAll(".tab-swap-over").forEach((el) => el.classList.remove("tab-swap-over"));

        if (pulledOut && tabDrag.tearable) {
          tabDrag.mode = "detach";
          safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y, tag: `松手弹出浮窗：${tabDrag!.label}` }));
        } else {
          tabDrag.mode = "reorder";
          safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y, tag: `${tabDrag!.label}` }));
          const under = document.elementFromPoint(e.clientX, e.clientY);
          const overTab = under?.closest("[data-aside-tab]") as HTMLElement | null;
          if (overTab) {
            const targetId = overTab.getAttribute("data-aside-tab") as AsideTabId;
            if (targetId && targetId !== tabDrag.tabId && lastReorderTargetRef.current.tab !== targetId) {
              lastReorderTargetRef.current.tab = targetId;
              studioRef.current.reorderAsideTab(tabDrag.tabId, targetId);
            }
            overTab.classList.add("tab-swap-over");
          }
        }
        return;
      }

      if (navDrag) {
        if (!navDrag.active) {
          if (Math.hypot(e.clientX - navDrag.sx, e.clientY - navDrag.sy) > 8) {
            window.clearTimeout(navDrag.timer);
            activateNav(navDrag, e.clientX, e.clientY);
          }
          return;
        }
        const pos = clampGhostPos(e.clientX, e.clientY, 60);
        const sbRect = document.getElementById("app-sidebar")?.getBoundingClientRect();
        const pulledRight = e.clientX > (sbRect ? sbRect.right : studioRef.current.sidebarWidth) + 18;
        document.querySelectorAll(".nav-swap-over").forEach((el) => el.classList.remove("nav-swap-over"));

        if (pulledRight && navDrag.tearable) {
          navDrag.mode = "detach";
          safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y, tag: `松手弹出浮窗：${navDrag!.label}` }));
        } else {
          navDrag.mode = "reorder";
          safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y, tag: `${navDrag!.label}` }));
          const under = document.elementFromPoint(e.clientX, e.clientY);
          const overNav = under?.closest("[data-nav-drag]") as HTMLElement | null;
          if (overNav) {
            const targetId = overNav.getAttribute("data-nav-drag") as NavItemId;
            if (targetId && targetId !== navDrag.navId && lastReorderTargetRef.current.nav !== targetId) {
              lastReorderTargetRef.current.nav = targetId;
              studioRef.current.reorderNav(navDrag.navId, targetId);
            }
            overNav.classList.add("nav-swap-over");
          }
        }
        return;
      }

      if (!imgDrag) return;
      if (!imgDrag.active) {
        if (Math.hypot(e.clientX - imgDrag.sx, e.clientY - imgDrag.sy) > 8) {
          window.clearTimeout(imgDrag.timer);
          activateImg(imgDrag.item, e.clientX, e.clientY);
        }
        return;
      }

      const pos = clampGhostPos(e.clientX, e.clientY, 130);
      safeSetGhost((g) => ({ ...g, x: pos.x, y: pos.y }));

      document.querySelectorAll(".spring-hover-target, .drop-redraw-over, .stack-drop-over, .drop-active").forEach((el) => {
        el.classList.remove("spring-hover-target", "drop-redraw-over", "stack-drop-over", "drop-active");
      });

      const under = document.elementFromPoint(e.clientX, e.clientY);
      if (!under) return;

      const workRow = under.closest(".recent-item[data-open-work]") as HTMLElement | null;
      if (workRow) {
        workRow.classList.add("spring-hover-target");
        const wid = workRow.getAttribute("data-open-work") || "";
        const key = `work:${wid}`;
        if (springTargetKey !== key) {
          if (springTimer) window.clearTimeout(springTimer);
          springTargetKey = key;
          springTimer = window.setTimeout(() => studioRef.current.selectWork(wid), 450);
        }
        return;
      }

      const asideTab = under.closest("[data-aside-tab]") as HTMLElement | null;
      if (asideTab) {
        asideTab.classList.add("spring-hover-target");
        const tid = asideTab.getAttribute("data-aside-tab") as AsideTabId;
        const key = `tab:${tid}`;
        if (springTargetKey !== key) {
          if (springTimer) window.clearTimeout(springTimer);
          springTargetKey = key;
          springTimer = window.setTimeout(() => studioRef.current.setAsideTab(tid), 380);
        }
        return;
      }

      if (springTimer) {
        window.clearTimeout(springTimer);
        springTimer = null;
        springTargetKey = "";
      }

      const wbNavTarget = under.closest("[data-drop-figure-workbench]");
      if (wbNavTarget) {
        wbNavTarget.classList.add("spring-hover-target");
        return;
      }

      const figTarget = under.closest("[data-drop-figure-id]");
      if (figTarget && imgDrag.item.kind === "atlas") {
        figTarget.classList.add("drop-redraw-over");
        return;
      }

      const stackSlot = under.closest("[data-drop-stack-slot]");
      if (stackSlot) {
        stackSlot.classList.add("stack-drop-over");
        document.getElementById("composer-drop-zone")?.classList.add("drop-active");
        return;
      }

      under.closest("#composer-drop-zone")?.classList.add("drop-active");
    };

    const onPointerUp = (e: PointerEvent) => {
      if (minTabDrag) {
        const md = minTabDrag;
        window.clearTimeout(md.timer);
        minTabDrag = null;
        if (md.active) {
          studioRef.current.armSuppressClick();
          clearHighlights();
          safeSetGhost((g) => ({ ...g, visible: false, item: null }));
        }
        return;
      }

      if (tabDrag) {
        const td = tabDrag;
        window.clearTimeout(td.timer);
        tabDrag = null;
        if (td.active) {
          studioRef.current.armSuppressClick();
          clearHighlights();
          safeSetGhost((g) => ({ ...g, visible: false, item: null }));
          if (td.mode === "detach" && td.tearable) {
            studioRef.current.detachPanel(td.tabId as DetachablePanelId, e.clientX, e.clientY);
          }
        }
        return;
      }

      if (navDrag) {
        const nd = navDrag;
        window.clearTimeout(nd.timer);
        navDrag = null;
        if (nd.active) {
          studioRef.current.armSuppressClick();
          clearHighlights();
          safeSetGhost((g) => ({ ...g, visible: false, item: null }));
          if (nd.mode === "detach" && nd.tearable) {
            studioRef.current.detachPanel(nd.navId as DetachablePanelId, e.clientX, e.clientY);
          }
        }
        return;
      }

      if (!imgDrag) return;
      window.clearTimeout(imgDrag.timer);
      const wasActive = imgDrag.active;
      const item = imgDrag.item;
      imgDrag = null;
      stopAsyncDragHelpers();
      clearHighlights();
      safeSetGhost((g) => ({ ...g, visible: false, item: null }));

      if (!wasActive) return;
      studioRef.current.armSuppressClick();

      const under = document.elementFromPoint(e.clientX, e.clientY);
      if (!under) return;

      const wbNavDrop = under.closest("[data-drop-figure-workbench]");
      if (wbNavDrop) {
        if (item.kind === "figure") {
          const resolved = resolveFigureWorkbenchDrop(item, studioRef.current.works, studioRef.current.activeWork);
          if (resolved) {
            void figStudioRef.current
              .openWorkFigureInWorkbench(resolved.workId, resolved.fig, resolved.forceReload, resolved.artistId)
              .catch(() => {});
          }
        } else if (item.kind === "atlas") {
          if (item.atlasKind === "chart") {
            const ch = figStudioRef.current.charts.find((c) => c.id === item.id);
            if (ch) figStudioRef.current.openDataChartInWorkbench(ch);
          } else {
            const tpl = figStudioRef.current.flowcharts.find((t) => t.id === item.id);
            if (tpl) figStudioRef.current.openFlowchartInWorkbench(tpl);
          }
        }
        return;
      }

      const figTarget = under.closest("[data-drop-figure-id]") as HTMLElement | null;
      if (figTarget && item.kind === "atlas") {
        const figId = figTarget.getAttribute("data-drop-figure-id") || "";
        if (figId) studioRef.current.askRedrawFigureWithAtlas(figId, item);
        return;
      }

      const stackSlot = under.closest("[data-drop-stack-slot]") as HTMLElement | null;
      if (stackSlot) {
        const sIdx = Number(stackSlot.getAttribute("data-drop-stack-slot"));
        studioRef.current.stackItemIntoSlot(sIdx, item);
        document.getElementById("composer-input")?.focus();
        return;
      }

      if (under.closest("#composer-drop-zone")) {
        studioRef.current.addComposerSlotItem(item);
        document.getElementById("composer-input")?.focus();
      }
    };

    const abortAllDrags = () => {
      if (minTabDrag?.timer) window.clearTimeout(minTabDrag.timer);
      if (tabDrag?.timer) window.clearTimeout(tabDrag.timer);
      if (navDrag?.timer) window.clearTimeout(navDrag.timer);
      if (imgDrag?.timer) window.clearTimeout(imgDrag.timer);
      minTabDrag = null;
      tabDrag = null;
      navDrag = null;
      imgDrag = null;
      lastReorderTargetRef.current = {};
      stopAsyncDragHelpers();
      clearHighlights();
      safeSetGhost((g) => (g.visible ? { ...g, visible: false, item: null } : g));
    };

    const onNativeDragStart = (e: DragEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && t.closest("[data-drag-kind]")) {
        e.preventDefault();
      }
    };
    document.addEventListener("dragstart", onNativeDragStart);
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("pointermove", onPointerMove);
    document.addEventListener("pointerup", onPointerUp);
    document.addEventListener("pointercancel", abortAllDrags);
    window.addEventListener("blur", abortAllDrags);
    return () => {
      mountedRef.current = false;
      abortAllDrags();
      document.removeEventListener("dragstart", onNativeDragStart);
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("pointerup", onPointerUp);
      document.removeEventListener("pointercancel", abortAllDrags);
      window.removeEventListener("blur", abortAllDrags);
    };
  }, []);

  return ghost;
}
