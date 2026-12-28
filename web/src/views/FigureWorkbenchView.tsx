/* Full 3-column Figure Workbench matching prototype 1:1 (topbar, floating tool capsule, smart pop, zoom pill, statusbar). */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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
import { renderChartSvg } from "../lib/figures/chartSvg";
import { renderIconSvg, renderSceneToSvg } from "../lib/figures/flowchartSvg";
import { derivePaletteTokens } from "../lib/figures/paletteEngine";
import { useFigureStudio } from "../state/FigureStudioContext";
import { useStudio } from "../state/StudioContext";
import type { HtmlDomElementInfo } from "../types/figures";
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
  const getActiveLiveHandle = useCallback(
    () => (item?.mode === "html_live" ? htmlLiveRef.current : isSvgDataLive ? svgLiveRef.current : null),
    [item?.mode, isSvgDataLive],
  );
  const [tool, setTool] = useState<"select" | "connect">("select");
  const [connectFromId, setConnectFromId] = useState<string | null>(null);
  const [connectFromPort, setConnectFromPort] = useState<"top" | "right" | "bottom" | "left" | null>(null);

  const [leftCollapsed, setLeftCollapsed] = useState(false);
  const [rightCollapsed, setRightCollapsed] = useState(false);
  const [zoom, setZoom] = useState(0.82);
  const [showGrid, setShowGrid] = useState(true);
  const [snap, setSnap] = useState(true);
  const [grayscale, setGrayscale] = useState(false);
  const [editingStyle, setEditingStyle] = useState(false);

  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const [smartPopOpen, setSmartPopOpen] = useState(false);
  const [palPopOpen, setPalPopOpen] = useState(false);
  const [palPopSearch, setPalPopSearch] = useState("");

  const viewportRef = useRef<HTMLDivElement>(null);
  const shellRef = useRef<HTMLDivElement>(null);
  const pointerInCanvasRef = useRef(false);
  const styleTimerRef = useRef<number | null>(null);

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
  }, []);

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
      }, true);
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

  // Reset DOM selection ONLY when switching figure/mode; auto-fit zoom cleanly on switch or initial async SVG load.
  // Never depend on raw `item?.svgContent` string, otherwise live color-picker/text edits clear selection and unmount inputs mid-drag.
  const prevItemIdentityRef = useRef<string>("");
  const hasSvgContent = Boolean(item?.svgContent);
  useEffect(() => {
    const identity = `${item?.key || ""}::${item?.mode || ""}`;
    const switched = prevItemIdentityRef.current !== identity;
    prevItemIdentityRef.current = identity;
    if (switched) {
      setHtmlDomSelection(null);
      setHtmlDomElements([]);
      setSelection(null);
    }
    if (item?.mode === "html_live" || (item?.mode === "data" && hasSvgContent)) {
      const vp = viewportRef.current;
      const cw0 = item.mode === "html_live" ? item.htmlWidthPx || 605 : item.svgWidthPx || 900;
      const ch0 = item.mode === "html_live" ? item.htmlHeightPx || 499 : item.svgHeightPx || 560;
      const maxFit = item.mode === "html_live" ? 1.25 : 1.45;
      if (vp && vp.clientWidth > 120 && vp.clientHeight > 120) {
        const fit = Math.min((vp.clientWidth - 44) / cw0, (vp.clientHeight - 134) / ch0, maxFit);
        setZoom(Math.max(0.45, Number(fit.toFixed(2))));
      } else {
        setZoom(0.95);
      }
    }
  }, [item?.key, item?.mode, item?.htmlWidthPx, item?.htmlHeightPx, item?.svgWidthPx, item?.svgHeightPx, hasSvgContent]);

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
        });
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

  const handleAddOverlay = (kind: "badge" | "formula" | "highlight" | "bracket") => {
    const id = nextLocalId("ov");
    const primary = fs.activeTokens.slots[0].solid;
    fs.updateActiveWbItem((prev) => {
      prev.annotations.push(
        kind === "highlight"
          ? { id, kind: "highlight", x: 320, y: 150, w: 190, h: 120, text: "关键转折区间", color: primary, bg: "rgba(37,99,235,0.08)", fontSize: 12 }
          : kind === "bracket"
            ? { id, kind: "bracket", x: 340, y: 110, w: 220, h: 46, text: "p < 0.001 (***)", color: "#0F172A", fontSize: 12 }
            : {
                id,
                kind: "badge",
                x: 460,
                y: 130,
                w: 186,
                h: 46,
                text: kind === "formula" ? "边际增益" : "关键结论标注",
                formula: kind === "formula" ? "R^2 = 0.984" : "",
                color: primary,
                bg: "#FFFFFF",
                fontSize: 12.5,
              },
      );
      return prev;
    }, true);
    setSelection({ type: "annotation", id });
  };

  const handleAddPresetOverlay = (preset: "peak" | "sig" | "zone") => {
    const id = nextLocalId("ov");
    const c1 = fs.activeTokens.slots[0].solid;
    const c3 = fs.activeTokens.slots[2].solid;
    fs.updateActiveWbItem((prev) => {
      if (preset === "peak") {
        prev.annotations.push({ id, kind: "badge", x: 520, y: 110, w: 186, h: 46, text: "最优拐点 +18.4%", color: c1, bg: "#FFFFFF", fontSize: 12.5 });
      } else if (preset === "sig") {
        prev.annotations.push({ id, kind: "bracket", x: 310, y: 95, w: 230, h: 46, text: "p < 0.001 (***)", color: "#0F172A", fontSize: 12 });
      } else {
        prev.annotations.push({ id, kind: "highlight", x: 280, y: 150, w: 210, h: 130, text: "敏感性临界区间", color: c3, bg: "rgba(217,119,6,0.09)", fontSize: 12 });
      }
      return prev;
    }, true);
    setSelection({ type: "annotation", id });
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

  const buildSvgString = () => {
    if (!item) return "";
    const pal = fs.findPalette(item.paletteId || fs.activePaletteId);
    const cm = fs.findColormap(item.cmapId || fs.activeCmapId);
    const tok = derivePaletteTokens(item.customColors?.length ? item.customColors : pal.colors, cm, item.alphaPct || 0);
    if (item.mode === "data" && item.svgContent) {
      return svgLiveRef.current?.flushPending() || item.svgContent;
    }
    if (item.mode === "scene" && item.scene) {
      return renderSceneToSvg(item.scene, tok, { useCssVars: false, iconMap: fs.iconMap });
    }
    const ch = fs.charts.find((c) => c.id === item.chartId) || fs.charts[0];
    return ch ? renderChartSvg(ch, tok, item.styleOpts || {}) : "";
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
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const exportFile = (fmt: "svg" | "png" | "json") => {
    if (!item) return;
    setExportMenuOpen(false);
    const baseName = (item.title || "figure").replace(/[^\w\u4e00-\u9fff-]+/g, "_");
    if (item.mode === "html_live") {
      if (fmt === "png") {
        const latestHtml = htmlLiveRef.current?.flushPending() || item.htmlContent || "";
        void fs.exportActiveWbPng?.(latestHtml);
        return;
      }
      if (fmt === "svg") {
        const latestHtml = htmlLiveRef.current?.flushPending() || item.htmlContent || "";
        downloadBlob(`${baseName}.html`, latestHtml, "text/html;charset=utf-8");
        studio.showToast("已导出精绘矢量 HTML 源码");
        return;
      }
      if (fmt === "json") {
        downloadBlob(
          `${baseName}.json`,
          JSON.stringify({ title: item.title, caption: item.caption, paletteId: item.paletteId, annotations: item.annotations }, null, 2),
          "application/json;charset=utf-8",
        );
        studio.showToast("已导出图件配置 JSON");
        return;
      }
      return;
    }
    if (fmt === "svg") {
      downloadBlob(`${baseName}.svg`, buildSvgString(), "image/svg+xml;charset=utf-8");
      studio.showToast("已导出矢量 SVG 文件");
      return;
    }
    if (fmt === "json") {
      const payload = item.mode === "scene" ? item.scene : { styleOpts: item.styleOpts, annotations: item.annotations };
      downloadBlob(`${baseName}.json`, JSON.stringify(payload, null, 2), "application/json;charset=utf-8");
      studio.showToast("已导出可复现结构 JSON");
      return;
    }
    // High-resolution PNG export from SVG: preserve original aspect ratio (short side >= 1600px, target long side ~3200px).
    const svg = buildSvgString();
    if (!svg) return;
    const outW = cw;
    const outH = ch;
    const longSide = Math.max(outW, outH, 1);
    const scaleFactor = Math.max(2400 / longSide, 3);
    const canvasW = Math.round(outW * scaleFactor);
    const canvasH = Math.round(outH * scaleFactor);
    const img = new Image();
    const blob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = canvasW;
      canvas.height = canvasH;
      const ctx = canvas.getContext("2d");
      if (ctx) {
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, canvasW, canvasH);
        ctx.drawImage(img, 0, 0, canvasW, canvasH);
      }
      URL.revokeObjectURL(url);
      canvas.toBlob((b) => {
        if (!b) {
          studio.showToast("PNG 编码失败，请重试");
          return;
        }
        downloadBlob(`${baseName}_高清.png`, b, "image/png");
        studio.showToast("已按原图比例导出高清 PNG 位图");
      }, "image/png");
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      studio.showToast("导出失败：SVG 图像无法加载");
    };
    img.src = url;
  };

  const fitZoom = () => {
    const vp = viewportRef.current;
    const cw =
      item?.mode === "html_live"
        ? item.htmlWidthPx || 605
        : item?.mode === "data" && item.svgContent
          ? item.svgWidthPx || 900
          : item?.mode === "scene" && item.scene
            ? item.scene.canvas.w
            : 960;
    const ch =
      item?.mode === "html_live"
        ? item.htmlHeightPx || 406
        : item?.mode === "data" && item.svgContent
          ? item.svgHeightPx || 560
          : item?.mode === "scene" && item.scene
            ? item.scene.canvas.h
            : 600;
    if (vp) {
      const fit = Math.min((vp.clientWidth - 72) / cw, (vp.clientHeight - 116) / ch, 1.45);
      setZoom(Math.max(0.42, Number(fit.toFixed(2))));
    } else {
      setZoom(0.95);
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

  if (!item) {
    return (
      <div ref={shellRef} className="wb-shell" style={{ alignItems: "center", justifyContent: "center" }}>
        <button type="button" className="btn btn-primary" onClick={fs.createBlankFlowchartDraft}>
          <Icon name="plus" size={12} /> 新建流程图草稿
        </button>
      </div>
    );
  }

  const cw =
    item.mode === "html_live"
      ? item.htmlWidthPx || 605
      : isSvgDataLive
        ? item.svgWidthPx || 900
        : item.mode === "scene" && item.scene
          ? item.scene.canvas.w
          : 960;
  const ch =
    item.mode === "html_live"
      ? item.htmlHeightPx || 406
      : isSvgDataLive
        ? item.svgHeightPx || 560
        : item.mode === "scene" && item.scene
          ? item.scene.canvas.h
          : 600;
  const elemSummary =
    item.mode === "html_live"
      ? `${htmlDomCounts.editable} 可编块 · ${htmlDomCounts.protected} 受保护插画`
      : isSvgDataLive
        ? `${htmlDomCounts.editable} 可编文字/图例 · ${htmlDomCounts.protected} 数据系列 · ${item.annotations.length} 批注`
        : item.mode === "scene" && item.scene
          ? `${item.scene.nodes.length} 节点 · ${item.scene.edges.length} 连线`
          : `1 数据底图 · ${item.annotations.length} 批注`;

  return (
    <div ref={shellRef} className="wb-shell">
      {/* Single-line crisp Topbar matching prototype 1:1 */}
      <header className="wb-topbar">
        <div className="wb-top-left">
          <button
            type="button"
            className={`btn btn-xs${!leftCollapsed ? " btn-soft" : ""}`}
            title="展开/收起左侧面板"
            onClick={() => {
              setLeftCollapsed((v) => {
                if (!v) setPalPopOpen(false);
                return !v;
              });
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
            onChange={(e) => fs.updateActiveWbItem((prev) => ({ ...prev, title: e.target.value }))}
          />
          <select
            className="wb-fig-select"
            title="快速切换图工作区中的图纸"
            value={item.key}
            onChange={(e) => {
              getActiveLiveHandle()?.flushPending();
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
          <button
            type="button"
            className={`btn btn-sm${grayscale ? " btn-soft" : ""}`}
            title="模拟黑白印刷灰度"
            onClick={() => setGrayscale((v) => !v)}
          >
            <Icon name="contrast" size={13} /> 灰度预览
          </button>

          <div className="wb-export-wrap">
            <button
              type="button"
              className="btn btn-sm"
              onClick={(e) => {
                e.stopPropagation();
                setExportMenuOpen((v) => !v);
                setPalPopOpen(false);
              }}
            >
              导出 <Icon name="chevron-down" size={12} />
            </button>
            <div className={`wb-export-menu${exportMenuOpen ? " open" : ""}`} onClick={(e) => e.stopPropagation()}>
              <button type="button" className="wb-menu-btn" onClick={() => exportFile("svg")}>
                <span>{item.mode === "html_live" ? "矢量源码 HTML" : "矢量图 SVG"}</span>
                <span className="muted">无损</span>
              </button>
              <button type="button" className="wb-menu-btn" onClick={() => exportFile("png")}>
                <span>高清 PNG</span>
                <span className="muted">等比高清</span>
              </button>
              <button type="button" className="wb-menu-btn" onClick={() => exportFile("json")}>
                <span>结构 JSON</span>
                <span className="muted">可复现</span>
              </button>
            </div>
          </div>

          <button
            type="button"
            className="btn btn-sm btn-primary"
            disabled={fs.wbSaving}
            onClick={() => {
              const flushedHtml = item.mode === "html_live" ? htmlLiveRef.current?.flushPending() : null;
              const flushedSvg = isSvgDataLive ? svgLiveRef.current?.flushPending() : null;
              void fs.saveActiveWorkbenchToPaper(false, flushedHtml, flushedSvg);
            }}
          >
            {fs.wbSaving ? "保存中..." : <><Icon name="check" size={12} /> 保存回写</>}
          </button>

          <button
            type="button"
            className={`btn btn-xs${!rightCollapsed ? " btn-soft" : ""}`}
            title="展开/收起右侧属性栏"
            onClick={() => setRightCollapsed((v) => !v)}
          >
            <Icon name="panel-right" size={14} />
          </button>
        </div>
      </header>

      {/* Main 3-Column Body */}
      <div className="wb-body">
        <WorkbenchLeftPanel
          collapsed={leftCollapsed}
          selection={selection}
          onSelect={setSelection}
          onDeleteLayer={deleteByKindId}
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
              onZoomChange={setZoom}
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
              onZoomChange={setZoom}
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
              selection={selection}
              onSelect={setSelection}
              tool={tool}
              zoom={zoom}
              onZoomChange={setZoom}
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

          {/* Smart Adjust Popover */}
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

          {/* Floating Bottom-Left Smart Trigger */}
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

          {/* Floating Bottom-Right Zoom Pill */}
          <div className="wb-float-br">
            <button
              type="button"
              className="btn btn-xs btn-ghost"
              title="缩小"
              onClick={() => setZoom((z) => Math.max(0.3, Number((z - 0.1).toFixed(2))))}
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
              onClick={() => setZoom((z) => Math.min(2.2, Number((z + 0.1).toFixed(2))))}
            >
              <Icon name="plus" size={12} />
            </button>
            <button type="button" className="btn btn-xs btn-ghost" title="适应窗口" onClick={fitZoom}>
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
        </div>
        <div className="wb-status-group" style={{ opacity: 0.86 }}>
          <span>滚轮缩放 · 方向键微调 (Shift×5) · Ctrl+Z/Y 撤销恢复 · 双击改字</span>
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
