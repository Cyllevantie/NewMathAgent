/* Unit & contract tests for Batch 3 Track B3-1b:
 * - liveCanvasShared.ts shared workbench canvas utilities
 * - Dead scheduleSerialized* removal across HTML & SVG live canvases
 * - figureStudioHelpers.ts pure persistence, migration, undo-stack, constructor & regen helpers
 * - FigureStudioContext.tsx backward-compatible exports and split memo buckets */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let liveShared;
let htmlLiveCanvas;
let svgLiveCanvas;
let fsHelpers;
let figureStudioCtx;

function readSrc(relPath) {
  return readFileSync(new URL(relPath, import.meta.url), "utf8");
}

function makeFakeTarget() {
  const listeners = new Map();
  return {
    listeners,
    addEventListener(type, fn, opts) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push({ fn, opts });
    },
    removeEventListener(type, fn) {
      const arr = listeners.get(type);
      if (!arr) return;
      listeners.set(type, arr.filter((entry) => entry.fn !== fn));
    },
    dispatch(type, ev) {
      for (const entry of [...(listeners.get(type) || [])]) {
        entry.fn(ev);
      }
    },
    count(type) {
      return (listeners.get(type) || []).length;
    },
  };
}

function makeFakeElement() {
  const attrs = new Map();
  const style = {};
  return {
    attrs,
    style,
    getAttribute(k) {
      return attrs.has(k) ? attrs.get(k) : null;
    },
    setAttribute(k, v) {
      attrs.set(k, String(v));
    },
    removeAttribute(k) {
      attrs.delete(k);
    },
  };
}

before(async () => {
  server = await createServer({
    root: process.cwd(),
    configFile: false,
    optimizeDeps: { noDiscovery: true },
    server: { middlewareMode: true, hmr: false },
    appType: "custom",
    logLevel: "error",
  });
  liveShared = await server.ssrLoadModule("/src/components/figureWorkbench/liveCanvasShared.ts");
  htmlLiveCanvas = await server.ssrLoadModule("/src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx");
  svgLiveCanvas = await server.ssrLoadModule("/src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx");
  fsHelpers = await server.ssrLoadModule("/src/state/figureStudioHelpers.ts");
  figureStudioCtx = await server.ssrLoadModule("/src/state/FigureStudioContext.tsx");
});

after(async () => {
  if (server) await server.close();
});

describe("liveCanvasShared: color, font, escaping, KaTeX, zoom & proximity hit math", () => {
  test("rgbToHex normalizes hex, rgb/rgba, and transparent/none paints cleanly", () => {
    assert.equal(liveShared.rgbToHex("#abc"), "#AABBCC");
    assert.equal(liveShared.rgbToHex("#1d4e89ff"), "#1D4E89");
    assert.equal(liveShared.rgbToHex("rgb(15, 23, 42)"), "#0F172A");
    assert.equal(liveShared.rgbToHex("rgba(255, 0, 128, 0.5)"), "#FF0080");
    assert.equal(liveShared.rgbToHex("none"), "");
    assert.equal(liveShared.rgbToHex("transparent"), "");
    assert.equal(liveShared.rgbToHex("rgba(0, 0, 0, 0)"), "");
    assert.equal(liveShared.rgbToHex("currentColor", "#123456"), "#123456");
  });

  test("detectFontFamily and fontStackFor preserve variant stacks and arbitrary passthrough", () => {
    assert.equal(liveShared.detectFontFamily("JetBrains Mono, monospace"), "mono");
    assert.equal(liveShared.detectFontFamily("'Times New Roman', serif"), "serif");
    assert.equal(liveShared.detectFontFamily("'Roboto Serif', serif"), "serif");
    assert.equal(liveShared.detectFontFamily("Inter, sans-serif"), "sans");
    assert.equal(liveShared.detectFontFamily("'Microsoft YaHei', 'PingFang SC', Inter, sans-serif"), "sans");

    assert.match(liveShared.fontStackFor("sans", "html"), /Inter/);
    assert.match(liveShared.fontStackFor("sans", "svg"), /DejaVu Sans/);
    assert.match(liveShared.fontStackFor("sans", "scene"), /^Inter,/);
    assert.equal(liveShared.fontStackFor("CustomFont", "scene"), "CustomFont");
  });

  test("escapeHtml & renderMathHtml render valid KaTeX and safely escape fallbacks", () => {
    assert.equal(
      liveShared.escapeHtml(`<script>"x"&'y'</script>`),
      "&lt;script&gt;&quot;x&quot;&amp;&#39;y&#39;&lt;/script&gt;",
    );
    assert.equal(liveShared.renderMathHtml("   "), "");
    const rendered = liveShared.renderMathHtml("\\alpha + \\beta");
    assert.ok(rendered.includes('class="katex"'));
    // Backward-compatible re-export from WorkbenchHtmlLiveCanvas matches canonical implementation
    assert.equal(htmlLiveCanvas.escapeHtml, liveShared.escapeHtml);
  });

  test("computeWheelZoom and bindNonPassiveWheelZoom clamp zoom, prevent default, and clean up", () => {
    assert.equal(liveShared.computeWheelZoom(1.0, -100, 0.3, 2.2), 1.09);
    assert.equal(liveShared.computeWheelZoom(1.0, 100, 0.3, 2.2), 0.92);
    assert.equal(liveShared.computeWheelZoom(0.3, 100, 0.3, 2.2), 0.3);
    assert.equal(liveShared.computeWheelZoom(2.2, -100, 0.3, 2.2), 2.2);
    assert.equal(liveShared.computeWheelZoom(0, -100, 0.3, 2.2), 1.09);

    const target = makeFakeTarget();
    let zoom = 1.0;
    const unbind = liveShared.bindNonPassiveWheelZoom(target, () => zoom, (z) => { zoom = z; }, 0.4, 2.4);
    assert.equal(target.count("wheel"), 1);
    assert.deepEqual(target.listeners.get("wheel")[0].opts, { passive: false });

    let prevented = false;
    target.dispatch("wheel", { deltaY: -120, preventDefault: () => { prevented = true; } });
    assert.equal(prevented, true);
    assert.equal(zoom, 1.09);

    unbind();
    assert.equal(target.count("wheel"), 0);
  });

  test("computeSnappedOffset, slotRoleColors, clampPaletteSlot, and scoreRectProximityHit", () => {
    assert.equal(liveShared.computeSnappedOffset(10, 15, 2, false), 18);
    assert.equal(liveShared.computeSnappedOffset(10, 15, 2, true, 4), 16);
    assert.equal(liveShared.clampPaletteSlot(0), 1);
    assert.equal(liveShared.clampPaletteSlot(9), 6);

    const slots = Array.from({ length: 6 }, (_, i) => ({
      solid: `#00000${i + 1}`,
      tint: "#eee",
      soft: "#fff",
      ink: "#111",
    }));
    assert.equal(liveShared.slotRoleColors("slot-3", slots).solid, "#000003");
    assert.equal(liveShared.slotRoleColors("unknown", slots).solid, "#000001");

    const rect = { left: 100, right: 140, top: 50, bottom: 70, width: 40, height: 20 };
    const exact = liveShared.scoreRectProximityHit(120, 60, rect, { padX: 8, padY: 8, missPenalty: 100 });
    const padded = liveShared.scoreRectProximityHit(95, 60, rect, { padX: 8, padY: 8, missPenalty: 100 });
    const miss = liveShared.scoreRectProximityHit(80, 60, rect, { padX: 8, padY: 8, missPenalty: 100 });
    assert.ok(exact !== null && padded !== null && exact < padded);
    assert.equal(miss, null);
  });
});

describe("liveCanvasShared: attachWindowPointerDrag & NMA DOM helpers", () => {
  test("attachWindowPointerDrag handles multi-target listeners, pointercancel, replacement, and unmount cleanup", () => {
    const winA = makeFakeTarget();
    const winB = makeFakeTarget();
    const cleanupRef = { current: null };
    const events = [];

    const cleanup1 = liveShared.attachWindowPointerDrag({
      targets: [winA, winB],
      cleanupRef,
      onMove: (e) => events.push(["move", e.clientX]),
      onUp: () => events.push(["up"]),
      onCancel: () => events.push(["cancel"]),
      onCleanup: () => events.push(["cleanup1"]),
    });

    assert.equal(cleanupRef.current, cleanup1);
    assert.equal(winA.count("pointermove"), 1);
    assert.equal(winA.count("pointercancel"), 1);
    assert.equal(winB.count("pointerup"), 1);

    winA.dispatch("pointermove", { clientX: 42 });
    winB.dispatch("pointercancel", {});
    assert.deepEqual(events, [["move", 42], ["cleanup1"], ["cancel"]]);
    assert.equal(cleanupRef.current, null);
    assert.equal(winA.count("pointermove"), 0);
    assert.equal(winB.count("pointercancel"), 0);

    // Second drag replaced by a third cleans up the second automatically
    const events2 = [];
    liveShared.attachWindowPointerDrag({
      targets: [winA],
      cleanupRef,
      onMove: () => {},
      onUp: () => {},
      onCleanup: () => events2.push("cleanup2"),
    });
    const cleanup3 = liveShared.attachWindowPointerDrag({
      targets: [winA],
      cleanupRef,
      onMove: () => {},
      onUp: () => {},
      onCleanup: () => events2.push("cleanup3"),
    });
    assert.deepEqual(events2, ["cleanup2"]);
    assert.equal(winA.count("pointermove"), 1);

    // Unmount cleanup is idempotent
    cleanup3();
    cleanup3();
    assert.deepEqual(events2, ["cleanup2", "cleanup3"]);
    assert.equal(winA.count("pointermove"), 0);
    assert.equal(cleanupRef.current, null);
  });

  test("transform, hidden, meta-list, and overlay-annotation helpers behave identically across HTML & SVG modes", () => {
    const htmlEl = makeFakeElement();
    liveShared.applyDomElementTransform(htmlEl, 12.34, -5.67, 1.256, "html");
    assert.deepEqual(liveShared.readNmaTransform(htmlEl), { dx: 12.3, dy: -5.7, scale: 1.26 });
    assert.equal(htmlEl.style.transform, "translate(12.3px, -5.7px) scale(1.26)");
    assert.equal(htmlEl.style.transformOrigin, "center center");

    const svgEl = makeFakeElement();
    liveShared.applyDomElementTransform(svgEl, 4, 8, 1.5, "svg");
    assert.equal(svgEl.style.transformBox, "fill-box");
    assert.equal(svgEl.style.transformOrigin, "center");
    liveShared.applyDomElementTransform(svgEl, 0, 0, 1, "svg");
    assert.equal(svgEl.style.transform, "");

    liveShared.setNmaElementHidden(htmlEl, true);
    assert.equal(htmlEl.getAttribute("data-nma-hidden"), "1");
    assert.equal(htmlEl.style.visibility, "hidden");
    liveShared.setNmaElementHidden(htmlEl, false);
    assert.equal(htmlEl.getAttribute("data-nma-hidden"), null);
    assert.equal(htmlEl.style.visibility, "");

    const list = [{ eid: "e_1", text: "a" }, { eid: "e_2", text: "b" }];
    const updated = liveShared.replaceElementMetaInList(list, { eid: "e_2", text: "updated" });
    assert.equal(updated[1].text, "updated");
    assert.equal(liveShared.replaceElementMetaInList(list, { eid: "missing", text: "x" }), null);

    const styleSel = liveShared.computeOverlayAnnotationStyle(
      { id: "a1", kind: "highlight", x: 10, y: 20, text: "focus" },
      "#1D4E89",
      true,
      false,
    );
    assert.match(styleSel.border, /dashed #1D4E89/);
    assert.match(styleSel.boxShadow, /#2563EB/);

    const styleEditing = liveShared.computeOverlayAnnotationStyle(
      { id: "a1", kind: "badge", x: 10, y: 20, text: "note" },
      "#1D4E89",
      true,
      true,
    );
    assert.equal(styleEditing.boxShadow.includes("#2563EB"), false);
  });
});

describe("Dead scheduleSerialized* removal & shared module wiring", () => {
  test("no scheduleSerialized* functions remain in workbench canvas modules and all 3 canvases use liveCanvasShared", () => {
    const htmlSrc = readSrc("../src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx");
    const svgSrc = readSrc("../src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx");
    const canvasSrc = readSrc("../src/components/figureWorkbench/WorkbenchCanvas.tsx");
    const sharedSrc = readSrc("../src/components/figureWorkbench/liveCanvasShared.ts");

    for (const [name, src] of [
      ["WorkbenchHtmlLiveCanvas.tsx", htmlSrc],
      ["WorkbenchSvgLiveCanvas.tsx", svgSrc],
      ["WorkbenchCanvas.tsx", canvasSrc],
      ["liveCanvasShared.ts", sharedSrc],
    ]) {
      assert.equal(src.includes("scheduleSerialized"), false, `${name} must not contain dead scheduleSerialized*`);
    }

    assert.ok(htmlSrc.includes('from "./liveCanvasShared"'));
    assert.ok(svgSrc.includes('from "./liveCanvasShared"'));
    assert.ok(canvasSrc.includes('from "./liveCanvasShared"'));
    // Legacy exports stay available for existing consumers/tests
    assert.equal(typeof htmlLiveCanvas.preparePreviewSrcDoc, "function");
    assert.equal(typeof htmlLiveCanvas.renderMathHtml, "function");
    assert.equal(typeof svgLiveCanvas.parseUseMatrix, "function");
    assert.equal(typeof svgLiveCanvas.isNonRecolorablePaint, "function");
  });
});

describe("figureStudioHelpers: keys, persistence, bounded undo/redo, migration & regen mapping", () => {
  test("work/draft key parsing, hydration merges, and persistable item filtering", () => {
    assert.equal(fsHelpers.makeWorkItemKey("ws_1", "fig_01"), "work:ws_1:fig_01");
    assert.deepEqual(fsHelpers.parseWorkItemKey("work:ws_1:fig_01"), { workId: "ws_1", figId: "fig_01" });
    assert.deepEqual(fsHelpers.parseWorkItemKey("work:ws_1:fig:extra"), { workId: "ws_1", figId: "fig:extra" });
    assert.equal(fsHelpers.parseWorkItemKey("draft:blank:1"), null);
    assert.equal(fsHelpers.parseWorkItemKey("work::fig"), null);

    const draftA = { key: "draft:a", title: "A", caption: "A", mode: "scene", paletteId: "p", cmapId: "c", annotations: [] };
    const draftB = { key: "draft:b", title: "B", caption: "B", mode: "scene", paletteId: "p", cmapId: "c", annotations: [] };
    const workClean = { key: "work:w1:f1", title: "F1", caption: "F1", mode: "data", paletteId: "p", cmapId: "c", annotations: [], dirty: false };
    const workDirty = { key: "work:w1:f2", title: "F2", caption: "F2", mode: "data", paletteId: "p", cmapId: "c", annotations: [], dirty: true };

    const mergedDrafts = fsHelpers.mergeHydratedDraftItems([draftA], [draftA, draftB, workDirty]);
    assert.deepEqual(mergedDrafts.map((d) => d.key), ["draft:a", "draft:b"]);

    const liveF2 = { ...workDirty, title: "F2 live" };
    const mergedCache = fsHelpers.mergeHydratedWorkCache({ "work:w1:f2": liveF2 }, [draftB, workClean, workDirty]);
    assert.equal(mergedCache["work:w1:f1"].title, "F1");
    assert.equal(mergedCache["work:w1:f2"].title, "F2 live", "existing in-memory cache entry must win over hydrated");

    const toPersist = fsHelpers.collectPersistableWorkbenchItems([draftA], {
      "work:w1:f1": workClean,
      "work:w1:f2": workDirty,
    });
    assert.deepEqual(toPersist.map((i) => i.key), ["draft:a", "work:w1:f2"]);
  });

  test("bounded undo/redo stack operations enforce depth limit, isolate snapshots, and round-trip dirty flag", () => {
    assert.equal(figureStudioCtx.shouldCoalesceUndo, fsHelpers.shouldCoalesceUndo);

    const undoMap = {};
    const redoMap = {};
    const mk = (n) => ({
      key: "draft:1",
      title: `v${n}`,
      caption: "",
      mode: "scene",
      paletteId: "cur_npg",
      cmapId: "parula",
      annotations: [{ id: "a1", kind: "badge", x: n, y: 0, text: `t${n}` }],
      scene: fsHelpers.defaultBlankScene(),
    });

    for (let i = 1; i <= 5; i++) {
      fsHelpers.pushBoundedUndoStack(undoMap, redoMap, "draft:1", mk(i), 3);
    }
    assert.equal(undoMap["draft:1"].length, 3);
    assert.deepEqual(undoMap["draft:1"].map((s) => s.title), ["v3", "v4", "v5"]);
    assert.deepEqual(redoMap["draft:1"], []);

    const cur = mk(6);
    const undone = fsHelpers.popUndoSnapshot(undoMap, redoMap, "draft:1", cur);
    assert.equal(undone.title, "v5");
    assert.equal(undone.dirty, true);
    assert.equal(redoMap["draft:1"].length, 1);
    assert.equal(redoMap["draft:1"][0].title, "v6");

    const redone = fsHelpers.popRedoSnapshot(undoMap, redoMap, "draft:1", undone);
    assert.equal(redone.title, "v6");
    assert.equal(redone.dirty, true);
    assert.equal(undoMap["draft:1"].at(-1).title, "v5");
  });

  test("draft-to-work migration helpers preserve concurrent edits and rekey undo/redo stacks", () => {
    const activeItem = {
      key: "draft:blank:1",
      title: "路线图",
      caption: "路线图",
      mode: "html_live",
      paletteId: "cur_npg",
      cmapId: "parula",
      htmlContent: "<html>old</html>",
      annotations: [],
      dirty: true,
    };
    const migratedSame = fsHelpers.buildMigratedDraftItem({
      baseDraft: activeItem,
      activeItem,
      stillSame: true,
      workKey: "work:ws1:fig_9",
      workId: "ws1",
      targetFigId: "fig_9",
      htmlToSave: "<html>saved</html>",
      svgToSave: null,
      resPreviewUrl: "/preview/fig_9.png",
    });
    assert.equal(migratedSame.key, "work:ws1:fig_9");
    assert.equal(migratedSame.dirty, false);
    assert.equal(migratedSame.htmlContent, "<html>saved</html>");
    assert.equal(migratedSame.previewUrl, "/preview/fig_9.png");

    const newerDraft = { ...activeItem, htmlContent: "<html>newer edit during save</html>", dirty: true };
    const migratedConcurrent = fsHelpers.buildMigratedDraftItem({
      baseDraft: newerDraft,
      activeItem,
      stillSame: false,
      workKey: "work:ws1:fig_9",
      workId: "ws1",
      targetFigId: "fig_9",
      htmlToSave: "<html>saved</html>",
      svgToSave: null,
      resPreviewUrl: "/preview/fig_9.png",
    });
    assert.equal(migratedConcurrent.dirty, true, "concurrent edits must stay dirty");
    assert.equal(migratedConcurrent.htmlContent, "<html>newer edit during save</html>");

    const rekeyed = fsHelpers.rekeyHistoryStack([activeItem], "work:ws1:fig_9", "ws1", "fig_9");
    assert.equal(rekeyed[0].key, "work:ws1:fig_9");
    assert.equal(rekeyed[0].sourceWorkId, "ws1");
    assert.equal(rekeyed[0].sourceFigId, "fig_9");
  });

  test("regen polling state helpers skip no-op elapsed ticks and map composer slots + regions cleanly", () => {
    const figures = [
      { id: "fig1", title: "技术路线图", file: "figures/fig1.png", palette: "cur_npg", tplId: "flow-1" },
      { id: "fig2", title: "灵敏度分析", file: "figures/fig2.png", palette: "cur_science", tplId: "" },
    ];
    const entry = fsHelpers.buildRegenJobEntry(
      "ws1",
      { job_id: "j1", fig_id: "fig1", base_artist_id: "", base_label: "", topic: "", instruction: "调大字号", elapsed_s: 4.4 },
      figures,
    );
    assert.equal(entry.title, "技术路线图");
    assert.equal(entry.baseArtistId, "__active__");
    assert.equal(entry.elapsedSec, 4);

    const map = { "ws1:fig1": entry };
    assert.equal(fsHelpers.patchRegenJobElapsed(map, "ws1:fig1", 4), null, "identical elapsedSec must no-op");
    const ticked = fsHelpers.patchRegenJobElapsed(map, "ws1:fig1", 6);
    assert.equal(ticked["ws1:fig1"].elapsedSec, 6);
    assert.equal(fsHelpers.patchRegenJobId(ticked, "ws1:fig1", "j1"), null);
    assert.equal(fsHelpers.patchRegenJobId(ticked, "ws1:fig1", "j2")["ws1:fig1"].jobId, "j2");
    assert.deepEqual(fsHelpers.removeRegenJob(ticked, "ws1:fig1"), {});

    const regions = [
      {
        figId: "fig1",
        sourceFile: "figures/fig1.png",
        note: "右上角图例太挤",
        regionLabel: "框选区域",
        pin: { mode: "box", cx: 70, cy: 20, x1: 80, x2: 60, y1: 30, y2: 10 },
      },
      {
        figId: "fig2",
        sourceFile: "figures/fig2.png",
        note: "峰值标注",
        regionLabel: "定点标注",
        pin: { mode: "point", cx: 45.126, cy: 55.5 },
      },
    ];
    const apiRegions = fsHelpers.serializeRegionsForApi(regions);
    assert.deepEqual(apiRegions[0], {
      fig_id: "fig1",
      file_path: "figures/fig1.png",
      x: 60,
      y: 10,
      width: 20,
      height: 20,
      note: "右上角图例太挤",
      region_label: "框选区域",
    });
    assert.equal(apiRegions[1].x, 45.13);
    assert.equal(apiRegions[1].width, 0);

    const slots = [
      {
        items: [
          { kind: "figure", id: "fig1", title: "技术路线图", file: "figures/fig1.png", artistId: "v2", artistLabel: "版本 2" },
          { kind: "atlas", id: "t9", tplId: "flow-9", palette: "cur_lancet", title: "双栏架构" },
        ],
      },
    ];
    const targets = fsHelpers.collectComposerRegenTargets(slots, regions, figures);
    assert.equal(targets.length, 2);
    assert.equal(targets[0].figId, "fig1");
    assert.equal(targets[0].tplId, "flow-9");
    assert.equal(targets[0].paletteId, "cur_lancet");
    assert.equal(targets[0].baseArtistId, "v2");
    assert.equal(targets[0].regions.length, 1);
    assert.equal(targets[1].figId, "fig2");
    assert.equal(targets[1].regions.length, 1);

    const pres = fsHelpers.buildComposerRegenPresentation("", slots, regions, targets);
    assert.equal(pres.displaySlots[0].stackNo, 1);
    assert.equal(pres.apiStacks[0].label, "叠放 1");
    assert.match(pres.displayText, /定点标注/);
  });

  test("storage helpers, preview/modal transitions, and FigureStudioContext split memo buckets", () => {
    const prevStorage = Object.getOwnPropertyDescriptor(globalThis, "localStorage");
    const store = new Map();
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: {
        getItem: (k) => (store.has(k) ? store.get(k) : null),
        setItem: (k, v) => store.set(k, String(v)),
        removeItem: (k) => store.delete(k),
      },
    });
    try {
      const many = Object.fromEntries(Array.from({ length: 8 }, (_, i) => [`ws${i}`, []]));
      fsHelpers.writeCachedWorkFigures(many);
      assert.equal(Object.keys(fsHelpers.readCachedWorkFigures()).length, 6, "cached work figures must cap at 6");

      fsHelpers.mergeAndWriteLocalPrefs({ active_palette_id: "cur_npg" });
      fsHelpers.mergeAndWriteLocalPrefs({ active_cmap_id: "viridis" });
      assert.deepEqual(fsHelpers.readLocalPrefs(), { active_palette_id: "cur_npg", active_cmap_id: "viridis" });

      assert.equal(fsHelpers.readPersistedActiveWbKey(), fsHelpers.DEFAULT_ACTIVE_WB_KEY);
      fsHelpers.writePersistedActiveWbKey("work:ws1:fig1");
      assert.equal(fsHelpers.readPersistedActiveWbKey(), "work:ws1:fig1");
    } finally {
      if (prevStorage) Object.defineProperty(globalThis, "localStorage", prevStorage);
      else delete globalThis.localStorage;
    }

    const previews = fsHelpers.upsertFloatingPreview([], "flowchart", "fc1", "路线图", 81, 1440, 900);
    const previews2 = fsHelpers.upsertFloatingPreview(previews, "chart", "ch1", "柱状图", 82, 1440, 900);
    const reordered = fsHelpers.reorderFloatingPreviews(previews2, "fp:chart:ch1", "fp:flowchart:fc1");
    assert.deepEqual(reordered.map((p) => p.id), ["fp:chart:ch1", "fp:flowchart:fc1"]);

    const modals1 = fsHelpers.upsertCandidatesModal([], { workId: "w1", figId: "f1", title: "图1", paletteId: "p" }, 10);
    const modals2 = fsHelpers.upsertCandidatesModal(modals1, { workId: "w1", figId: "f1", title: "图1新", paletteId: "p" }, 20);
    assert.equal(modals2.length, 1);
    assert.equal(modals2[0].focusNonce, 20);
    assert.equal(modals2[0].title, "图1新");

    const ctxSrc = readSrc("../src/state/FigureStudioContext.tsx");
    assert.ok(ctxSrc.includes('export { shouldCoalesceUndo } from "./figureStudioHelpers"'));
    for (const bucket of ["catalogBucket", "colorBucket", "atlasUiBucket", "workbenchBucket", "regenAndHistoryBucket"]) {
      assert.ok(ctxSrc.includes(`const ${bucket} = useMemo`), `FigureStudioContext should define memoized ${bucket}`);
    }
    assert.ok(ctxSrc.includes("window.clearTimeout(saveTimerRef.current)"));
  });
});
