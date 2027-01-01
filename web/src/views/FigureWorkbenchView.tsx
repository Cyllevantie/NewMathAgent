import { findFinalPaper } from "../lib/finalPaper";
import type { WorkbenchSaveResult } from "../state/FigureStudioContext";
/* Full 3-column Figure Workbench matching prototype 1:1 (topbar, floating tool capsule, smart pop, zoom pill, statusbar). */

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { WorkbenchCanvas, type WbSelection } from "../components/figureWorkbench/WorkbenchCanvas";
import {
  WorkbenchHtmlLiveCanvas,
  type HtmlDomStylePatch,
  type WorkbenchHtmlLiveHandle,
} from "../components/figureWorkbench/WorkbenchHtmlLiveCanvas";
import {
  WorkbenchSvgLiveCanvas,
  type WorkbenchSvgLiveHandle,
} from "../components/figureWorkbench/WorkbenchSvgLiveCanvas";
import { WorkbenchInspector } from "../components/figureWorkbench/WorkbenchInspector";
import { WorkbenchLeftPanel } from "../components/figureWorkbench/WorkbenchLeftPanel";
import { fetchChartTemplateSvg } from "../components/atlas/TemplateVectorStage";
import { composeDataArtwork, placeChartOnArtboard, placeRasterOnArtboard, svgImageUrl } from "../lib/figures/workbenchArtwork";
import { readWorkbenchProject, serializeWorkbenchProject } from "../lib/figures/workbenchProject";
import { renderChartSvg } from "../lib/figures/chartSvg";
import { renderIconSvg, renderSceneToSvg } from "../lib/figures/flowchartSvg";
import { deriveWorkbenchItemTokens } from "../lib/figures/paletteEngine";
import { useFigureStudio } from "../state/FigureStudioContext";
import { useStudio } from "../state/StudioContext";
import { placeWorkbenchAnnotation } from "../lib/figures/annotationPlacement";
import type { DataChartOverlayAnnotation, HtmlDomElementInfo } from "../types/figures";
import { Icon } from "../components/common/Icon";

let idCounter = 0;
function nextLocalId(prefix: string): string {
  idCounter += 1;
  const rand = typeof crypto !== "undefined" && typeof crypto.randomUUID === "function"
    ? crypto.randomUUID().replace(/-/g, "").slice(0, 8)
    : Math.random().toString(36).slice(2, 10);
  return `${prefix}_${rand}${idCounter.toString(36)}`;
}

export function FigureWorkbenchContent() {
  const fs = useFigureStudio();
  const studio = useStudio();
  const item = fs.activeWbItem;

  const [selection, setSelection] = useState<WbSelection>(null);
  const [htmlDomSelection, setHtmlDomSelection] = useState<HtmlDomElementInfo | null>(null);
  const [htmlDomElements, setHtmlDomElements] = useState<HtmlDomElementInfo[]>([]);
  const htmlLiveRef = useRef<WorkbenchHtmlLiveHandle>(null);
  const svgLiveRef = useRef<WorkbenchSvgLiveHandle>(null);
  const isSvgDataLive = item?.mode === "data" && Boolean(item.svgContent);
  const chart = item?.mode === "data" && !isSvgDataLive && !item.previewUrl
    ? fs.charts.find((entry) => entry.id === item.chartId)
    : undefined;
  const templateAsset = chart?.svg_file ? chart.id : "";
  const previewAsset = item?.mode === "data" && !isSvgDataLive ? item.previewUrl || "" : "";
  const canRestyleChart = Boolean(chart && !templateAsset);
  const canApplySmartOp = item?.mode === "scene" || item?.mode === "html_live" || isSvgDataLive || canRestyleChart;
  const assetKey = templateAsset || previewAsset;
  const [chartAsset, setChartAsset] = useState({ id: "", svg: "", error: "" });
  const [chartAttempt, setChartAttempt] = useState(0);
  useEffect(() => {
    if (!assetKey) return;
    let current = true;
    const fetchPreview = async () => {
      const response = await fetch(previewAsset);
      if (!response.ok) throw new Error("暂时无法读取已归档底图");
      const blob = await response.blob();
      if (blob.type.includes("svg")) return placeChartOnArtboard(await blob.text(), 960, 600, 0);
      if (!blob.type.startsWith("image/")) throw new Error("归档底图格式无法导出");
      const dataUrl = await new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result));
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(blob);
      });
      return placeRasterOnArtboard(dataUrl, 960, 600);
    };
    setChartAsset({ id: assetKey, svg: "", error: "" });
    const load = templateAsset
      ? fetchChartTemplateSvg(templateAsset).then((svg) => {
          if (!svg) throw new Error("暂时无法读取模板底图");
          return placeChartOnArtboard(svg, 960, 600, 4);
        })
      : fetchPreview();
    void load.then((svg) => {
      if (current) setChartAsset({ id: assetKey, svg, error: "" });
    }).catch((error: unknown) => {
      if (current) setChartAsset({ id: assetKey, svg: "", error: error instanceof Error ? error.message : "无法读取底图" });
    });
    return () => { current = false; };
  }, [assetKey, templateAsset, previewAsset, chartAttempt]);
  const palette = fs.findPalette(item?.paletteId || fs.activePaletteId);
  const colormap = fs.findColormap(item?.cmapId || fs.activeCmapId);
  const tokens = useMemo(() => deriveWorkbenchItemTokens(item, palette, colormap), [item, palette, colormap]);
  const chartBase = useMemo(() => {
    if (assetKey) return chartAsset.id === assetKey ? chartAsset.svg : "";
    return chart ? placeChartOnArtboard(renderChartSvg(chart, tokens, item?.styleOpts || {}), 960, 600, 0) : "";
  }, [chart, chartAsset, item?.styleOpts, assetKey, tokens]);
  const chartImage = useMemo(() => chartBase ? svgImageUrl(composeDataArtwork(chartBase, tokens, [], 960, 600)) : "", [chartBase, tokens]);
  const saveTarget = studio.works.find((work) => !work.isDemo && work.id === (item?.sourceWorkId || studio.activeWork.id));
  const canRenderArtwork = Boolean(item && (
    item.mode === "data" ? item.svgContent || chartBase :
      item.mode === "scene" ? item.scene : item.htmlContent
  ));

  const getActiveLiveHandle = useCallback(
    () => (item?.mode === "html_live" ? htmlLiveRef.current : isSvgDataLive ? svgLiveRef.current : null),
    [item?.mode, isSvgDataLive],
  );
  const flushBeforeItemSwitch = useCallback(() => {
    const activeEl = document.activeElement as HTMLElement | null;
    if (
      activeEl &&
      shellRef.current?.contains(activeEl) &&
      (activeEl.tagName === "INPUT" || activeEl.tagName === "TEXTAREA" || activeEl.isContentEditable)
    ) {
      activeEl.blur();
    }
    getActiveLiveHandle()?.flushPending();
  }, [getActiveLiveHandle]);
  const [tool, setTool] = useState<"select" | "connect">("select");
  const [connectFromId, setConnectFromId] = useState<string | null>(null);
  const [connectFromPort, setConnectFromPort] = useState<"top" | "right" | "bottom" | "left" | null>(null);

  const [leftHidden, setLeftHidden] = useState(false);
  const [rightHidden, setRightHidden] = useState(false);
  const [compact, setCompact] = useState(false);
  const [openDrawer, setOpenDrawer] = useState<"left" | "right" | null>(null);
  const leftCollapsed = compact ? openDrawer !== "left" : leftHidden;
  const rightCollapsed = compact ? openDrawer !== "right" : rightHidden;
  const [zoom, setZoom] = useState(0.82);
  const [fitMode, setFitMode] = useState(true);
  const changeZoom = useCallback((next: number | ((zoom: number) => number)) => {
    setFitMode(false);
    setZoom(next);
  }, []);
  const [showGrid, setShowGrid] = useState(true);
  const [snap, setSnap] = useState(true);
  const [grayscale, setGrayscale] = useState(false);
  const [editingStyle, setEditingStyle] = useState(false);

  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const [exporting, setExporting] = useState("");
  const exportInFlight = useRef(false);
  const [saveResult, setSaveResult] = useState<(WorkbenchSaveResult & { sourceKey: string }) | null>(null);
  const [preparingWriteback, setPreparingWriteback] = useState(false);
  const writebackInFlight = useRef(false);
  const [smartPopOpen, setSmartPopOpen] = useState(false);
  const [palPopOpen, setPalPopOpen] = useState(false);
  const [palPopSearch, setPalPopSearch] = useState("");

  const viewportRef = useRef<HTMLDivElement>(null);
  const shellRef = useRef<HTMLDivElement>(null);
  const projectInput = useRef<HTMLInputElement>(null);
  const loadProject = async (file?: File) => {
    if (!file) return;
    try {
      fs.addWorkbenchProject(readWorkbenchProject(await file.text()));
      studio.showToast("已将工程打开为新草稿");
    } catch (error) {
      studio.showToast(error instanceof Error ? error.message : "工程文件无法打开");
    }
  };
  const projectChooser = (
    <input ref={projectInput} accept=".json,application/json" type="file" hidden onChange={(event) => {
      const file = event.currentTarget.files?.[0];
      event.currentTarget.value = "";
      void loadProject(file);
    }} />
  );
  const pointerInCanvasRef = useRef(false);
  const styleTimerRef = useRef<number | null>(null);

  const pulseEditingStyle = useCallback(() => {
    setEditingStyle(true);
    if (styleTimerRef.current) window.clearTimeout(styleTimerRef.current);
    styleTimerRef.current = window.setTimeout(() => {
      styleTimerRef.current = null;
      setEditingStyle(false);
    }, 750);
  }, []);

  const clearEditingStyle = useCallback(() => {
    if (styleTimerRef.current) {
      window.clearTimeout(styleTimerRef.current);
      styleTimerRef.current = null;
    }
    setEditingStyle((prev) => (prev ? false : prev));
  }, []);

  useEffect(() => {
    return () => {
      if (styleTimerRef.current) {
        window.clearTimeout(styleTimerRef.current);
        styleTimerRef.current = null;
      }
    };
  }, []);

  const deleteByKindId = useCallback(
    (kind: "node" | "group" | "edge" | "annotation", id: string) => {
      if (!item) return;
      fs.updateActiveWbItem((prev) => {
        if (kind === "node" && prev.scene) {
          prev.scene.nodes = prev.scene.nodes.filter((n) => n.id !== id);
          prev.scene.edges = prev.scene.edges.filter((e) => e.from !== id && e.to !== id);
        } else if (kind === "group" && prev.scene) {
          prev.scene.groups = prev.scene.groups.filter((g) => g.id !== id);
        } else if (kind === "edge" && prev.scene) {
          prev.scene.edges = prev.scene.edges.filter((e) => e.id !== id);
        } else if (kind === "annotation") {
          prev.annotations = prev.annotations.filter((a) => a.id !== id);
        }
        return prev;
      }, true, undefined, "discrete:delete");
      setSelection((cur) => (cur && cur.id === id ? null : cur));
    },
    [item, fs],
  );

  const deleteSelection = useCallback(() => {
    if (selection) {
      deleteByKindId(selection.type, selection.id);
      return;
    }
    if ((item?.mode === "html_live" || isSvgDataLive) && htmlDomSelection) {
      getActiveLiveHandle()?.deleteElement(htmlDomSelection.eid);
      setHtmlDomSelection(null);
    }
  }, [selection, deleteByKindId, item?.mode, isSvgDataLive, htmlDomSelection, getActiveLiveHandle]);

  const cw = item?.mode === "html_live" ? item.htmlWidthPx || 605
    : isSvgDataLive ? item?.svgWidthPx || 900 : item?.scene?.canvas.w || 960;
  const ch = item?.mode === "html_live" ? item.htmlHeightPx || 406
    : isSvgDataLive ? item?.svgHeightPx || 560 : item?.scene?.canvas.h || 600;
  const longestSide = Math.max(cw, ch, 1);
  const exportScale = Math.min(Math.max(2400 / longestSide, 3), 8192 / longestSide, Math.sqrt(32_000_000 / (cw * ch)));
  const exportWidth = Math.round(cw * exportScale);
  const exportHeight = Math.round(ch * exportScale);
  const resultMatches = saveResult && saveResult.workId === saveTarget?.id &&
    (saveResult.sourceKey === item?.key || saveResult.figureId === item?.sourceFigId);
  const proofFile = resultMatches ? findFinalPaper(saveTarget?.files || []) : undefined;
  const workbenchIdentity = `${item?.key || ""}:${item?.mode || ""}`;

  // Keep pointer presence over the workbench shell up to date so window-level shortcuts only act when this view owns them.
  useEffect(() => {
    const el = shellRef.current;
    if (!el) return;
    const onEnter = () => { pointerInCanvasRef.current = true; };
    const onLeave = () => { pointerInCanvasRef.current = false; };
    el.addEventListener("pointerenter", onEnter);
    el.addEventListener("pointerleave", onLeave);
    return () => {
      el.removeEventListener("pointerenter", onEnter);
      el.removeEventListener("pointerleave", onLeave);
    };
  }, [workbenchIdentity, fs.wbDraftsReady]);
  useLayoutEffect(() => {
    // The live canvas discovers the new layers in its passive effect.
    setHtmlDomElements([]);
  }, [workbenchIdentity]);
  useEffect(() => {
    setHtmlDomSelection(null);
    setSelection(null);
    setFitMode(true);
  }, [workbenchIdentity]);

  useLayoutEffect(() => {
    const shell = shellRef.current;
    if (!shell) return;
    const update = () => setCompact(shell.clientWidth < 940);
    const observer = new ResizeObserver(update);
    observer.observe(shell);
    update();
    return () => observer.disconnect();
  }, [workbenchIdentity, fs.wbDraftsReady]);

  const fitZoom = useCallback(() => {
    const viewport = viewportRef.current;
    if (!viewport || !viewport.clientWidth || !viewport.clientHeight) return;
    const css = getComputedStyle(viewport);
    const horizontal = parseFloat(css.paddingLeft) + parseFloat(css.paddingRight);
    const vertical = parseFloat(css.paddingTop) + parseFloat(css.paddingBottom) + 30;
    const ratio = Math.min((viewport.clientWidth - horizontal - 4) / cw, (viewport.clientHeight - vertical) / ch, 1.45);
    setZoom(Math.max(0.03, Math.floor(ratio * 1000) / 1000));
    viewport.scrollTo(0, 0);
  }, [cw, ch]);
  useLayoutEffect(() => {
    const viewport = viewportRef.current;
    if (!fitMode || !viewport) return;
    const observer = new ResizeObserver(fitZoom);
    observer.observe(viewport);
    fitZoom();
    return () => observer.disconnect();
  }, [fitMode, fitZoom, workbenchIdentity]);

  // Close transient popovers on outside click
  useEffect(() => {
    const onDocClick = () => {
      setExportMenuOpen(false);
      setSmartPopOpen(false);
      setPalPopOpen(false);
    };
    window.addEventListener("click", onDocClick);
    return () => window.removeEventListener("click", onDocClick);
  }, []);

  // Keyboard shortcuts: Ctrl+Z / Ctrl+Y / Arrow nudge (Shift x5) / Delete / Escape
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const targetEl = e.target as HTMLElement | null;
      const tag = (targetEl?.tagName || "").toUpperCase();
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || targetEl?.isContentEditable) return;
      // Never intercept keys belonging to an open modal/dialog outside this workbench.
      if (document.querySelector(".modal-backdrop[role='dialog']")) return;
      const insideShell = Boolean(shellRef.current && targetEl && shellRef.current.contains(targetEl));
      const ownsFocus = insideShell || (document.activeElement === document.body && pointerInCanvasRef.current);
      if (!ownsFocus) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !e.shiftKey) {
        e.preventDefault();
        fs.undoWorkbench();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) {
        e.preventDefault();
        fs.redoWorkbench();
        return;
      }
      if (e.key === "Escape") {
        setConnectFromId(null);
        setConnectFromPort(null);
        setTool("select");
        setPalPopOpen(false);
        setExportMenuOpen(false);
        setSmartPopOpen(false);
        return;
      }
      if ((e.key === "Delete" || e.key === "Backspace") && (selection || htmlDomSelection)) {
        e.preventDefault();
        deleteSelection();
        return;
      }
      if ((selection || htmlDomSelection) && ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) {
        e.preventDefault();
        const step = e.shiftKey ? 5 : 1;
        const dx = e.key === "ArrowLeft" ? -step : e.key === "ArrowRight" ? step : 0;
        const dy = e.key === "ArrowUp" ? -step : e.key === "ArrowDown" ? step : 0;
        if ((item?.mode === "html_live" || isSvgDataLive) && htmlDomSelection && !selection) {
          getActiveLiveHandle()?.nudge(htmlDomSelection.eid, dx, dy);
          return;
        }
        if (!selection) return;
        fs.updateActiveWbItem((prev) => {
          if (selection.type === "node" && prev.scene) {
            const n = prev.scene.nodes.find((x) => x.id === selection.id);
            if (n && !n.locked) {
              n.x = Math.round(n.x + dx);
              n.y = Math.round(n.y + dy);
            }
          } else if (selection.type === "group" && prev.scene) {
            const g = prev.scene.groups.find((x) => x.id === selection.id);
            if (g && !g.locked) {
              g.x = Math.round(g.x + dx);
              g.y = Math.round(g.y + dy);
            }
          } else if (selection.type === "annotation") {
            const a = prev.annotations.find((x) => x.id === selection.id);
            if (a) {
              a.x = Math.round(a.x + dx);
              a.y = Math.round(a.y + dy);
            }
          }
          return prev;
        }, true, undefined, `nudge:${selection.type}:${selection.id}`);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [fs, selection, htmlDomSelection, item?.mode, isSvgDataLive, deleteSelection, getActiveLiveHandle]);

  const handleAddNode = (kind: "rect" | "card" | "pill" | "diamond" | "cylinder" | "formula", iconId?: string) => {
    if (item?.mode === "html_live") {
      const ic = iconId ? fs.iconMap.get(iconId) : undefined;
      htmlLiveRef.current?.insertNode(kind, {
        label: ic?.name,
        iconSvg: ic ? renderIconSvg(ic, 16, "currentColor") : undefined,
      });
      return;
    }
    const id = nextLocalId("n");
    fs.updateActiveWbItem((prev) => {
      if (!prev.scene) return prev;
      const off = (prev.scene.nodes.length % 5) * 24;
      prev.scene.nodes.push({
        id,
        kind: kind === "formula" ? "card" : kind,
        x: 260 + off,
        y: 140 + off,
        w: 196,
        h: kind === "formula" ? 88 : 74,
        label: kind === "formula" ? "目标函数模块" : kind === "diamond" ? "条件判定?" : "新增建模模块",
        secondary: kind === "formula" ? "" : "双击编辑说明",
        formula: kind === "formula" ? "\\min_x \\sum_t c_t x_t" : "",
        icon: iconId || (kind === "cylinder" ? "database" : kind === "formula" ? "sigma" : ""),
        role: `slot-${(prev.scene.nodes.length % 4) + 1}`,
        style: { fontSize: 13, bold: true, r: kind === "pill" ? 28 : 9 },
      });
      return prev;
    }, true);
    setSelection({ type: "node", id });
  };

  const handleAddGroup = (dashed: boolean) => {
    if (item?.mode === "html_live") {
      htmlLiveRef.current?.insertGroup(dashed);
      return;
    }
    const id = nextLocalId("g");
    fs.updateActiveWbItem((prev) => {
      if (!prev.scene) return prev;
      prev.scene.groups.push({
        id,
        label: dashed ? "新增迭代子环" : "新增阶段分区",
        x: 180,
        y: 90,
        w: 320,
        h: 240,
        role: "slot-2",
        dashed,
      });
      return prev;
    }, true);
    setSelection({ type: "group", id });
  };

  const addAnnotation = (spec: Omit<DataChartOverlayAnnotation, "id">) => {
    const id = nextLocalId("ov");
    const bounds = placeWorkbenchAnnotation(
      spec, { w: cw, h: ch },
      viewportRef.current?.querySelector(".wb-artboard") || null, item?.annotations || [],
    );
    fs.updateActiveWbItem((previous) => ({
      ...previous,
      annotations: [...previous.annotations, { ...spec, id, ...bounds }],
    }), true);
    setSelection({ type: "annotation", id });
  };

  const handleAddOverlay = (kind: "badge" | "formula" | "highlight" | "bracket") => {
    const primary = fs.activeTokens.slots[0].solid;
    if (kind === "highlight") {
      addAnnotation({
        kind, x: 320, y: 150, w: 190, h: 120, text: "关键转折区间",
        color: primary, bg: "rgba(37,99,235,0.08)", fontSize: 12,
      });
    } else if (kind === "bracket") {
      addAnnotation({
        kind, x: 340, y: 110, w: 220, h: 46, text: "p < 0.001 (***)",
        color: "#0F172A", fontSize: 12,
      });
    } else {
      addAnnotation({
        kind: "badge", x: 460, y: kind === "formula" ? 270 : 130, w: 186, h: 46,
        text: kind === "formula" ? "边际增益" : "关键结论标注",
        formula: kind === "formula" ? "R^2 = 0.984" : "",
        color: primary, bg: "#FFFFFF", fontSize: 12.5,
      });
    }
  };

  const handleAddPresetOverlay = (preset: "peak" | "sig" | "zone") => {
    const c1 = fs.activeTokens.slots[0].solid;
    const c3 = fs.activeTokens.slots[2].solid;
    if (preset === "peak") {
      addAnnotation({ kind: "badge", x: 520, y: 110, w: 186, h: 46, text: "最优拐点 +18.4%", color: c1, bg: "#FFFFFF", fontSize: 12.5 });
    } else if (preset === "sig") {
      addAnnotation({ kind: "bracket", x: 310, y: 95, w: 230, h: 46, text: "p < 0.001 (***)", color: "#0F172A", fontSize: 12 });
    } else {
      addAnnotation({ kind: "highlight", x: 280, y: 150, w: 210, h: 130, text: "敏感性临界区间", color: c3, bg: "rgba(217,119,6,0.09)", fontSize: 12 });
    }
  };

  const handleApplyIcon = (iconId: string) => {
    if (item?.mode === "html_live") {
      if (!iconId) return;
      const ic = fs.iconMap.get(iconId);
      if (ic) {
        htmlLiveRef.current?.insertNode("card", {
          label: ic.name,
          iconSvg: renderIconSvg(ic, 16, "currentColor"),
        });
        studio.showToast(`已插入带「${ic.name}」图标的节点`);
      }
      return;
    }
    if (selection?.type === "node") {
      fs.updateActiveWbItem((prev) => {
        const n = prev.scene?.nodes.find((x) => x.id === selection.id);
        if (n) n.icon = iconId;
        return prev;
      }, true);
    } else if (iconId) {
      const ic = fs.iconMap.get(iconId);
      const id = nextLocalId("n");
      fs.updateActiveWbItem((prev) => {
        if (!prev.scene) return prev;
        const off = (prev.scene.nodes.length % 5) * 24;
        prev.scene.nodes.push({
          id,
          kind: "card",
          x: 280 + off,
          y: 160 + off,
          w: 188,
          h: 78,
          label: ic?.name || "新节点",
          secondary: "双击编辑说明",
          icon: iconId,
          role: `slot-${(prev.scene.nodes.length % 4) + 1}`,
          style: { fontSize: 13, bold: true, r: 9 },
        });
        return prev;
      }, true);
      setSelection({ type: "node", id });
      studio.showToast(`已新建带「${ic?.name || iconId}」图标的节点`);
    }
  };

  const createEdge = (from: string, to: string, fp?: "top" | "right" | "bottom" | "left" | null, tp?: "top" | "right" | "bottom" | "left" | null) => {
    const id = nextLocalId("e");
    fs.updateActiveWbItem((prev) => {
      if (!prev.scene) return prev;
      prev.scene.edges.push({
        id,
        from,
        to,
        fromPort: fp || undefined,
        toPort: tp || undefined,
        kind: "ortho",
        arrow: "end",
        sw: 1.7,
      });
      return prev;
    }, true);
    setConnectFromId(null);
    setConnectFromPort(null);
    setTool("select");
    setSelection({ type: "edge", id });
    studio.showToast("已添加正交连线");
  };

  const handlePortClick = (nodeId: string, port: "top" | "right" | "bottom" | "left") => {
    if (!connectFromId) {
      setTool("connect");
      setConnectFromId(nodeId);
      setConnectFromPort(port);
      studio.showToast("已选起点，请再点击目标节点或端口完成连线");
    } else if (connectFromId !== nodeId) {
      createEdge(connectFromId, nodeId, connectFromPort, port);
    }
  };

  const handleNodeConnectClick = (nodeId: string) => {
    if (!connectFromId) {
      setConnectFromId(nodeId);
      setConnectFromPort(null);
    } else if (connectFromId !== nodeId) {
      createEdge(connectFromId, nodeId, connectFromPort, null);
    }
  };

  const applySmartOp = (op: string) => {
    if (!canApplySmartOp) return;
    if (item?.mode === "html_live" || isSvgDataLive) {
      getActiveLiveHandle()?.applyGlobalOp(op);
      setSmartPopOpen(false);
      return;
    }
    fs.updateActiveWbItem((prev) => {
      if (prev.mode === "scene" && prev.scene) {
        prev.scene.nodes.forEach((n) => {
          n.style = n.style || {};
          if (op === "serif") n.style.fontFamily = "serif";
          if (op === "sans") n.style.fontFamily = "sans";
          if (op === "mono") n.style.fontFamily = "mono";
          if (op === "bigger-font") n.style.fontSize = Math.min(26, (n.style.fontSize || 13) + 1.5);
          if (op === "smaller-font") n.style.fontSize = Math.max(9, (n.style.fontSize || 13) - 1);
        });
        prev.scene.edges.forEach((e) => {
          if (op === "ortho-all") e.kind = "ortho";
          if (op === "curve-all") e.kind = "curve";
          if (op === "straight-all") e.kind = "straight";
        });
      } else {
        prev.styleOpts = prev.styleOpts || {};
        if (op === "serif") prev.styleOpts.fontFamily = "serif";
        if (op === "sans") prev.styleOpts.fontFamily = "sans";
        if (op === "mono") prev.styleOpts.fontFamily = "mono";
        if (op === "bigger-font") prev.styleOpts.fontSize = Math.min(16, (prev.styleOpts.fontSize || 11) + 1);
        if (op === "smaller-font") prev.styleOpts.fontSize = Math.max(8, (prev.styleOpts.fontSize || 11) - 1);
        if (op === "thicker-line") prev.styleOpts.lineWidth = Number(((prev.styleOpts.lineWidth || 2.2) + 0.6).toFixed(1));
        if (op === "clean-grid") prev.styleOpts.gridMode = "none";
      }
      return prev;
    }, true);
    setSmartPopOpen(false);
  };

  const getDataBase = () => svgLiveRef.current?.flushPending() || item?.svgContent || chartBase;

  const buildSvgString = async (base = "") => {
    if (item?.mode === "data") {
      const svg = base || getDataBase();
      if (!svg) return "";
      const renderFormula = item.annotations.some((ann) => ann.formula)
        ? (await import("../lib/figures/formulaSvg")).renderFormulaSvg
        : undefined;
      return composeDataArtwork(svg, tokens, item.annotations, cw, ch, renderFormula);
    }
    return item?.scene ? renderSceneToSvg(item.scene, tokens, { useCssVars: false, iconMap: fs.iconMap }) : "";
  };

  const downloadBlob = (filename: string, content: BlobPart, mime: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 30000);
  };

  const exportFile = async (format: "svg" | "html" | "png" | "json") => {
    if (!item || !canRenderArtwork || exportInFlight.current) return;
    exportInFlight.current = true;
    setExporting(format);
    setExportMenuOpen(false);
    const baseName = (item.title || "figure").replace(/[^\w\u4e00-\u9fff-]+/g, "_");
    try {
      if (format === "json") {
        const contents = item.mode === "html_live"
          ? { htmlContent: htmlLiveRef.current?.flushPending() || item.htmlContent }
          : item.mode === "data"
            ? { svgContent: getDataBase(), svgWidthPx: cw, svgHeightPx: ch, svgColorScope: item.svgColorScope || chart?.scope }
            : {};
        const project = serializeWorkbenchProject(item, {
          ...contents,
          customColors: item.customColors?.length ? item.customColors : palette.colors,
          customCmapStops: item.customCmapStops?.length ? item.customCmapStops : colormap.stops,
        });
        downloadBlob(baseName + ".json", project, "application/json;charset=utf-8");
        studio.showToast("已导出可重新打开的图件工程");
        return;
      }

      if (item.mode === "html_live") {
        const html = htmlLiveRef.current?.flushPending() || item.htmlContent || "";
        if (format === "png") await fs.exportActiveWbPng?.(html);
        else {
          downloadBlob(baseName + ".html", html, "text/html;charset=utf-8");
          studio.showToast("已导出精绘矢量 HTML 源码");
        }
        return;
      }

      const artwork = await buildSvgString();
      if (!artwork) throw new Error("图件底图尚未就绪");
      const document = new DOMParser().parseFromString(artwork, "image/svg+xml");
      if (document.documentElement.localName !== "svg") throw new Error("生成的 SVG 无法读取");
      document.documentElement.setAttribute("width", String(cw));
      document.documentElement.setAttribute("height", String(ch));
      const svg = new XMLSerializer().serializeToString(document.documentElement);
      if (format === "svg") {
        downloadBlob(baseName + ".svg", svg, "image/svg+xml;charset=utf-8");
        studio.showToast("已导出矢量 SVG 文件");
        return;
      }
      if (format === "html") {
        const html = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">' +
          '<meta name="viewport" content="width=device-width,initial-scale=1">' +
          '<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;; img-src data:">' +
          '<title>图件预览</title><style>body{margin:0;background:#fff}svg{display:block;max-width:100%;height:auto}</style>' +
          '</head><body>' + svg + '</body></html>';
        downloadBlob(baseName + ".html", html, "text/html;charset=utf-8");
        studio.showToast("已导出离线 HTML 预览");
        return;
      }

      const imageUrl = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
      try {
        const image = new Image();
        image.src = imageUrl;
        await image.decode();
        const canvas = window.document.createElement("canvas");
        canvas.width = exportWidth;
        canvas.height = exportHeight;
        const context = canvas.getContext("2d");
        if (!context) throw new Error("浏览器无法绘制 PNG");
        context.fillStyle = "#FFFFFF";
        context.fillRect(0, 0, exportWidth, exportHeight);
        context.drawImage(image, 0, 0, exportWidth, exportHeight);
        const png = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
        if (!png) throw new Error("PNG 编码失败，请重试");
        downloadBlob(baseName + "_高清.png", png, "image/png");
        studio.showToast("已导出 PNG · " + exportWidth + " × " + exportHeight);
      } finally {
        URL.revokeObjectURL(imageUrl);
      }
    } catch (error) {
      studio.showToast(error instanceof Error ? "导出失败：" + error.message : "导出失败，请重试");
    } finally {
      exportInFlight.current = false;
      setExporting("");
    }
  };

  const saveFigure = async () => {
    if (!item || writebackInFlight.current) return;
    writebackInFlight.current = true;
    setPreparingWriteback(true);
    try {
      const html = item.mode === "html_live" ? htmlLiveRef.current?.flushPending() : null;
      const base = item.mode === "data" ? getDataBase() : null;
      const artwork = base ? await buildSvgString(base) : null;
      const result = await fs.saveActiveWorkbenchToPaper(false, html, base, artwork);
      if (result) setSaveResult({ ...result, sourceKey: item.key });
    } catch (error) {
      const message = error instanceof Error ? "保存失败：" + error.message : "保存失败，请重试";
      if (saveTarget) setSaveResult({ workId: saveTarget.id, figureId: item.sourceFigId || "", sourceKey: item.key,
        paperSynced: false, error: true, message });
      studio.showToast(message);
    } finally {
      writebackInFlight.current = false;
      setPreparingWriteback(false);
    }
  };

  const popPalettes = useMemo(() => {
    const q = palPopSearch.trim().toLowerCase();
    if (q) {
      return fs.allPalettes
        .filter((p) => `${fs.getPaletteName(p)} ${p.id} ${p.source}`.toLowerCase().includes(q))
        .slice(0, 60);
    }
    const favs = fs.favoritePalettes.map((id) => fs.allPalettes.find((p) => p.id === id)).filter(Boolean) as typeof fs.allPalettes;
    const rest = fs.allPalettes.filter((p) => !fs.favoritePalettes.includes(p.id)).slice(0, 22);
    return [...favs, ...rest];
  }, [fs, palPopSearch]);

  const htmlDomCounts = useMemo(
    () => ({
      editable: htmlDomElements.filter((el) => !el.protected).length,
      protected: htmlDomElements.filter((el) => el.protected).length,
    }),
    [htmlDomElements],
  );

  if (!fs.wbDraftsReady) {
    return <div className="wb-shell" role="status">正在恢复图工作区…</div>;
  }
  if (!item) {
    return (
      <div ref={shellRef} className="wb-shell" style={{ alignItems: "center", justifyContent: "center" }}>
        {projectChooser}
        <button type="button" className="btn btn-primary" onClick={fs.createBlankFlowchartDraft}>
          <Icon name="plus" size={12} /> 新建流程图草稿
        </button>
        <button type="button" className="btn" onClick={() => projectInput.current?.click()}>打开图件工程</button>
      </div>
    );
  }

  const elemSummary =
    item.mode === "html_live"
      ? `${htmlDomCounts.editable} 可编块 · ${htmlDomCounts.protected} 受保护插画`
      : isSvgDataLive
        ? `${htmlDomCounts.editable} 可编文字/图例 · ${htmlDomCounts.protected} 数据系列 · ${item.annotations.length} 批注`
        : item.mode === "scene" && item.scene
          ? `${item.scene.nodes.length} 节点 · ${item.scene.edges.length} 连线`
          : `1 数据底图 · ${item.annotations.length} 批注`;

  return (
    <div ref={shellRef} className={compact ? "wb-shell wb-compact" : "wb-shell"}>
      {/* Single-line crisp Topbar matching prototype 1:1 */}
      <header className="wb-topbar">
        <div className="wb-top-left">
          <button
            type="button"
            className={`btn btn-xs${!leftCollapsed ? " btn-soft" : ""}`}
            title="展开/收起左侧面板"
            onClick={() => {
              if (!leftCollapsed) setPalPopOpen(false);
              if (compact) setOpenDrawer(openDrawer === "left" ? null : "left");
              else setLeftHidden((hidden) => !hidden);
            }}
          >
            <Icon name="panel-left" size={14} />
          </button>
          <span className={`badge ${item.mode === "data" ? "badge-green" : "badge-brand"}`}>
            {item.mode === "html_live" ? "精绘流程" : item.mode === "scene" ? "流程图" : "数据图"}
          </span>
          <input
            type="text"
            className="wb-title-edit"
            value={item.title}
            title="点击编辑图名"
            aria-label="图纸名称"
            onChange={(e) => fs.updateActiveWbItem((prev) => ({ ...prev, title: e.target.value }))}
          />
          <select
            className="wb-fig-select"
            title="快速切换图工作区中的图纸"
            aria-label="切换图纸"
            value={item.key}
            onChange={(e) => {
              flushBeforeItemSwitch();
              fs.switchWorkbenchItem(e.target.value);
            }}
          >
            {fs.wbItems.map((it) => (
              <option key={it.key} value={it.key}>
                {(it.mode === "html_live" ? "[精绘] " : it.mode === "scene" ? "[流程] " : "[数据] ") + it.title}
              </option>
            ))}
          </select>
          {fs.wbLoading && (
            <span className="muted" style={{ fontSize: 11 }}>
              载入中...
            </span>
          )}
        </div>

        <div className="wb-top-right">
          {projectChooser}
          <button type="button" className="btn btn-sm" onClick={() => projectInput.current?.click()}>打开工程</button>
          <button
            type="button"
            className={`btn btn-sm wb-gray-toggle${grayscale ? " btn-soft" : ""}`}
            title="模拟黑白印刷灰度"
            onClick={() => setGrayscale((v) => !v)}
          >
            <Icon name="contrast" size={13} /> 灰度预览
          </button>

          <div className="wb-export-wrap">
            <button
              type="button"
              className="btn btn-sm"
              disabled={!canRenderArtwork || Boolean(exporting)}
              aria-expanded={exportMenuOpen}
              aria-busy={Boolean(exporting)}
              title={!canRenderArtwork ? "图件底图尚未就绪" : undefined}
              onClick={(e) => {
                e.stopPropagation();
                setExportMenuOpen((v) => !v);
                setPalPopOpen(false);
              }}
            >
              {exporting ? "正在导出 " + exporting.toUpperCase() : "导出"} <Icon name="chevron-down" size={12} />
            </button>
            <div className={`wb-export-menu${exportMenuOpen ? " open" : ""}`} onClick={(e) => e.stopPropagation()}>
              <div className="export-spec">
                画板 {cw} × {ch} px
                {item.mode !== "html_live" && <><br />PNG {exportWidth} × {exportHeight} px · 白底</>}
                <br />{saveTarget?.name || "本地图件"}
              </div>
              <button type="button" className="wb-menu-btn" onClick={() => void exportFile(item.mode === "html_live" ? "html" : "svg")}>
                <span>{item.mode === "html_live" ? "矢量源码 HTML" : "矢量图 SVG"}</span>
                <span className="muted">无损</span>
              </button>
              <button type="button" className="wb-menu-btn" onClick={() => exportFile("png")}>
                <span>高清 PNG</span>
                <span className="muted">等比高清</span>
              </button>
              <button type="button" className="wb-menu-btn" onClick={() => exportFile("json")}>
                <span>图件工程 JSON</span>
                <span className="muted">可重新编辑</span>
              </button>
              {item.mode !== "html_live" && <button type="button" className="wb-menu-btn" onClick={() => void exportFile("html")}>
                <span>网页 HTML</span><span className="muted">离线预览</span>
              </button>}
              {compact && <button type="button" className="wb-menu-btn" onClick={() => {
                setGrayscale((value) => !value);
                setExportMenuOpen(false);
              }}>{grayscale ? "退出灰度预览" : "灰度预览"}</button>}
            </div>
          </div>

          <button
            type="button"
            className="btn btn-sm btn-primary"
            disabled={preparingWriteback || fs.wbSaving || !canRenderArtwork || !saveTarget}
            title={saveTarget ? "将图件回写到 " + saveTarget.name : "打开作品后可回写图件"}
            onClick={saveFigure}
          >
            {preparingWriteback || fs.wbSaving ? "保存中…" : <><Icon name="check" size={12} /> 保存回写</>}
          </button>

          <button
            type="button"
            className={`btn btn-xs${!rightCollapsed ? " btn-soft" : ""}`}
            title="展开/收起右侧属性栏"
            onClick={() => compact ? setOpenDrawer(openDrawer === "right" ? null : "right") : setRightHidden((hidden) => !hidden)}
          >
            <Icon name="panel-right" size={14} />
          </button>
        </div>
      </header>

      {/* Main 3-Column Body */}
      {resultMatches && <div className={"save-note" + (saveResult.error ? " is-error" : "")} role="status">
        <b>{saveResult.error ? "保存未完成" : saveResult.paperSynced ? "图件与论文已更新" : "图件已保存"}</b>
        <span>{saveResult.message}</span>
        {proofFile && saveTarget && <button type="button" className="btn btn-sm" onClick={() => studio.openFileViewer(proofFile, saveTarget)}>
          {saveResult.paperSynced ? "核对终稿" : "查看现有终稿"}
        </button>}
        <button type="button" className="btn btn-sm btn-ghost" onClick={() => setSaveResult(null)}>收起结果</button>
      </div>}
      <div className="wb-body">
        {compact && openDrawer && <button type="button" className="drawer-shade wb-drawer-shade" aria-label="关闭图工作台面板" onClick={() => setOpenDrawer(null)} />}
        <WorkbenchLeftPanel
          collapsed={leftCollapsed}
          selection={selection}
          onSelect={setSelection}
          onDeleteLayer={deleteByKindId}
          onBeforeSwitch={flushBeforeItemSwitch}
          htmlDomElements={htmlDomElements}
          selectedHtmlEid={htmlDomSelection?.eid || null}
          onSelectHtmlDom={(eid) => getActiveLiveHandle()?.selectElement(eid)}
          onToggleHtmlDomHidden={(eid) => getActiveLiveHandle()?.toggleHidden(eid)}
          onDeleteHtmlDom={(eid) => getActiveLiveHandle()?.deleteElement(eid)}
          onAddNode={handleAddNode}
          onAddGroup={handleAddGroup}
          onAddOverlay={handleAddOverlay}
          onAddPresetOverlay={handleAddPresetOverlay}
          onApplyIcon={handleApplyIcon}
          palPopoverOpen={palPopOpen}
          onTogglePalPopover={() => {
            setPalPopOpen((v) => !v);
            setExportMenuOpen(false);
          }}
        />

        {/* Unclipped Theme Palette Popover placed directly inside .wb-body (only populate list when open) */}
        <div
          className={`wb-pal-popover${palPopOpen ? " open" : ""}`}
          id="wb-pal-popover"
          onClick={(e) => e.stopPropagation()}
        >
          {palPopOpen && (
            <>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                <strong style={{ fontSize: 12.5 }}>切换主题配色（含收藏与自定义）</strong>
                <button type="button" className="btn btn-xs btn-ghost" onClick={() => setPalPopOpen(false)}>
                  <Icon name="x" size={12} />
                </button>
              </div>
              <input
                type="text"
                className="wb-search-pill"
                placeholder="搜索 232 套科研色板..."
                value={palPopSearch}
                onChange={(e) => setPalPopSearch(e.target.value)}
              />
              <div className="wb-pal-pop-list">
                {popPalettes.length === 0 ? (
                  <div className="muted" style={{ padding: 12, textAlign: "center", fontSize: 12 }}>
                    未找到匹配色板
                  </div>
                ) : (
                  popPalettes.map((p) => (
                    <div
                      key={p.id}
                      className={`pal-lib-item${item.paletteId === p.id ? " active" : ""}`}
                      onClick={() => {
                        fs.selectPalette(p.id);
                        fs.updateActiveWbItem((prev) => ({ ...prev, paletteId: p.id, customColors: [...p.colors], alphaPct: 0 }), true);
                        setPalPopOpen(false);
                      }}
                    >
                      <div className="pal-lib-head">
                        <strong className="truncate">{fs.getPaletteName(p)}</strong>
                        <span className="muted" style={{ fontSize: 10.5 }}>
                          {p.colors.length}色
                        </span>
                      </div>
                      <div className="pal-bar">
                        {p.colors.slice(0, 8).map((h, i) => (
                          <span key={i} style={{ background: h }} />
                        ))}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </>
          )}
        </div>

        {/* Center Spacious Dotted Canvas Stage */}
        <section className="wb-center">
          {/* Compact Floating Top Tool Capsule */}
          <div className="wb-floating-dock">
            <button type="button" className="dock-tool" disabled={!fs.wbCanUndo} title="撤销 (Ctrl+Z)" onClick={fs.undoWorkbench}>
              <Icon name="undo" size={12} />
            </button>
            <button type="button" className="dock-tool" disabled={!fs.wbCanRedo} title="恢复 (Ctrl+Y)" onClick={fs.redoWorkbench}>
              <Icon name="redo" size={12} />
            </button>
            <span className="dock-sep" />
            {item.mode === "scene" || item.mode === "html_live" ? (
              <>
                <button
                  type="button"
                  className={`dock-tool${tool === "select" ? " active" : ""}`}
                  onClick={() => {
                    setTool("select");
                    setConnectFromId(null);
                    setConnectFromPort(null);
                  }}
                >
                  <Icon name="cursor" size={12} /> 选择
                </button>
                <button
                  type="button"
                  className={`dock-tool${tool === "connect" ? " active" : ""}`}
                  onClick={() => {
                    setTool("connect");
                    setConnectFromId(null);
                    setConnectFromPort(null);
                    if (item.mode === "html_live") {
                      studio.showToast("连线模式：请在画布上依次点击起点和终点");
                    }
                  }}
                >
                  <Icon name="line" size={12} /> 连线
                </button>
                <span className="dock-sep" />
                <button type="button" className="dock-tool" onClick={() => handleAddNode("rect")}>
                  <Icon name="square" size={12} /> 节点
                </button>
                <button type="button" className="dock-tool" onClick={() => handleAddNode("formula")}>
                  <Icon name="formula" size={12} /> 公式
                </button>
                <button type="button" className="dock-tool" onClick={() => handleAddGroup(false)}>
                  <Icon name="square" size={12} /> 分区
                </button>
              </>
            ) : (
              <>
                <button type="button" className="dock-tool" onClick={() => handleAddOverlay("badge")}>
                  <Icon name="tag" size={12} /> 徽章
                </button>
                <button type="button" className="dock-tool" onClick={() => handleAddOverlay("formula")}>
                  <Icon name="formula" size={12} /> 公式
                </button>
                <button type="button" className="dock-tool" onClick={() => handleAddOverlay("highlight")}>
                  <Icon name="square" size={12} /> 高亮
                </button>
                <button type="button" className="dock-tool" onClick={() => handleAddOverlay("bracket")}>
                  <Icon name="bracket" size={12} /> 括号
                </button>
              </>
            )}
          </div>

          {item.mode === "html_live" ? (
            <WorkbenchHtmlLiveCanvas
              ref={htmlLiveRef}
              item={item}
              tool={tool}
              onToolDone={() => setTool("select")}
              selectedEid={htmlDomSelection?.eid || null}
              selectedAnnId={selection?.type === "annotation" ? selection.id : null}
              onSelectDom={setHtmlDomSelection}
              onSelectAnn={(id) => setSelection(id ? { type: "annotation", id } : null)}
              onElementsChange={setHtmlDomElements}
              zoom={zoom}
              onZoomChange={changeZoom}
              showGrid={showGrid}
              snap={snap}
              grayscale={grayscale}
              editingStyle={editingStyle}
              onCanvasInteract={clearEditingStyle}
              viewportRef={viewportRef}
            />
          ) : isSvgDataLive ? (
            <WorkbenchSvgLiveCanvas
              ref={svgLiveRef}
              item={item}
              selectedEid={htmlDomSelection?.eid || null}
              selectedAnnId={selection?.type === "annotation" ? selection.id : null}
              onSelectDom={setHtmlDomSelection}
              onSelectAnn={(id) => setSelection(id ? { type: "annotation", id } : null)}
              onElementsChange={setHtmlDomElements}
              zoom={zoom}
              onZoomChange={changeZoom}
              showGrid={showGrid}
              snap={snap}
              grayscale={grayscale}
              editingStyle={editingStyle}
              onCanvasInteract={clearEditingStyle}
              viewportRef={viewportRef}
            />
          ) : (
            <WorkbenchCanvas
              item={item}
              chartImage={chartImage}
              chartError={chartAsset.id === assetKey ? chartAsset.error : ""}
              retryChart={() => setChartAttempt((value) => value + 1)}
              selection={selection}
              onSelect={setSelection}
              tool={tool}
              zoom={zoom}
              onZoomChange={changeZoom}
              showGrid={showGrid}
              snap={snap}
              grayscale={grayscale}
              editingStyle={editingStyle}
              connectFromId={connectFromId}
              onPortClick={handlePortClick}
              onNodeConnectClick={handleNodeConnectClick}
              viewportRef={viewportRef}
            />
          )}

          {canApplySmartOp && (
            <>
              <div className={`wb-smart-pop${smartPopOpen ? " open" : ""}`} onClick={(e) => e.stopPropagation()}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                  <strong style={{ fontSize: 12 }}><Icon name="sparkle" size={12} /> 一键智能排版调整</strong>
                  <button type="button" className="btn btn-xs btn-ghost" onClick={() => setSmartPopOpen(false)}>
                    <Icon name="x" size={12} />
                  </button>
                </div>
                <button type="button" className="btn btn-xs" onClick={() => applySmartOp("serif")}>
                  统一切换学术衬线体
                </button>
                <button type="button" className="btn btn-xs" onClick={() => applySmartOp("bigger-font")}>
                  全图字号 +1.5px
                </button>
                {item.mode === "scene" ? (
                  <button type="button" className="btn btn-xs" onClick={() => applySmartOp("ortho-all")}>
                    连线全部正交对齐
                  </button>
                ) : item.mode === "html_live" ? (
                  <button type="button" className="btn btn-xs" onClick={() => applySmartOp("reset-transforms")}>
                    复位全图元素位移缩放
                  </button>
                ) : (
                  <button type="button" className="btn btn-xs" onClick={() => applySmartOp("clean-grid")}>
                    关闭网格切换极简期刊风
                  </button>
                )}
              </div>

              <div className="wb-float-bl">
                <button
                  type="button"
                  className="btn btn-sm"
                  style={{ boxShadow: "var(--shadow-sm)" }}
                  onClick={(e) => {
                    e.stopPropagation();
                    setSmartPopOpen((v) => !v);
                  }}
                >
                  <Icon name="sparkle" size={12} /> 智能调整
                </button>
              </div>
            </>
          )}

          {/* Floating Bottom-Right Zoom Pill */}
          <div className="wb-float-br">
            <button
              type="button"
              className="btn btn-xs btn-ghost"
              title="缩小"
              onClick={() => changeZoom((z) => Math.max(0.3, Number((z - 0.1).toFixed(2))))}
            >
              －
            </button>
            <span className="mono" style={{ minWidth: 40, textAlign: "center", fontSize: 11.5 }}>
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              className="btn btn-xs btn-ghost"
              title="放大"
              onClick={() => changeZoom((z) => Math.min(2.2, Number((z + 0.1).toFixed(2))))}
            >
              <Icon name="plus" size={12} />
            </button>
            <button type="button" className="btn btn-xs btn-ghost" title="适应窗口" onClick={() => { setFitMode(true); fitZoom(); }}>
              <Icon name="fit" size={12} />
            </button>
          </div>
        </section>

        <WorkbenchInspector
          collapsed={rightCollapsed}
          item={item}
          selection={selection}
          onDeleteSelection={deleteSelection}
          onEditingStylePulse={pulseEditingStyle}
          onApplySmartOp={applySmartOp}
          canApplySmartOp={canApplySmartOp}
          canRestyleChart={canRestyleChart}
          htmlDomSelection={htmlDomSelection}
          htmlDomCounts={htmlDomCounts}
          onPatchHtmlDom={(eid: string, patch: HtmlDomStylePatch, recordUndo?: boolean) =>
            getActiveLiveHandle()?.applyPatch(eid, patch, recordUndo)
          }
          onResetHtmlDomTransform={(eid: string) => getActiveLiveHandle()?.resetTransform(eid)}
          onDeleteHtmlDom={(eid: string) => getActiveLiveHandle()?.deleteElement(eid)}
        />
      </div>

      {/* Slim Full-Width Bottom Status Bar matching prototype 1:1 */}
      <footer className="wb-statusbar">
        <div className="wb-status-group">
          <span>
            画布 {cw}×{ch}px
          </span>
          <span>·</span>
          <span>{elemSummary}</span>
          <span>·</span>
          <span>{item.dirty ? "未回写" : item.sourceFigId ? "已归档" : "本地草稿"}</span>
        </div>
        <div className="wb-status-group" style={{ opacity: 0.86 }}>
          <span>{item.mode === "data" ? "数据几何锁定 · 可改样式、图注与批注"
            : item.mode === "html_live" ? "插画组受保护 · 双击文字编辑"
            : "方向键微调 · Shift ×5 · Ctrl+Z / Y · 双击改字"}</span>
        </div>
        <div className="wb-status-group">
          <button type="button" className={`wb-status-toggle${snap ? " active" : ""}`} onClick={() => setSnap((v) => !v)}>
            <Icon name="magnet" size={12} /> 吸附
          </button>
          <button type="button" className={`wb-status-toggle${showGrid ? " active" : ""}`} onClick={() => setShowGrid((v) => !v)}>
            # 网格
          </button>
        </div>
      </footer>
    </div>
  );
}

export function FigureWorkbenchView() {
  const { detachedPanels, focusDetachedPanel } = useStudio();
  if (detachedPanels["figure-workbench"]) {
    return (
      <div className="scroll-page">
        <div className="page-inner">
          <div className="card" style={{ padding: 28, textAlign: "center" }}>
            <div style={{ fontWeight: 700, marginBottom: 10 }}>图工作台已拉出为独立浮窗</div>
            <button type="button" className="btn btn-soft btn-sm" onClick={() => focusDetachedPanel("figure-workbench")}>
              定位浮窗
            </button>
          </div>
        </div>
      </div>
    );
  }
  return <FigureWorkbenchContent />;
}
