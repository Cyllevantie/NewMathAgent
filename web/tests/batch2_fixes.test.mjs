/* Regression tests for Batch 2 Track B2-5 frontend fixes (Groups 1-5 + P3 polish). */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { after, before, describe, test } from "node:test";
import { createServer } from "vite";

let server;
let adapters;
let client;
let figuresApi;
let flowchartSvg;
let chartSvg;
let paletteEngine;
let figureStudioCtx;
let figureViewerBody;
let dragController;
let discussionActions;
let modelConfigSections;
let windowsState;
let genieAnim;

function readSrc(relPath) {
  return readFileSync(new URL(relPath, import.meta.url), "utf8");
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
  adapters = await server.ssrLoadModule("/src/api/adapters.ts");
  client = await server.ssrLoadModule("/src/api/client.ts");
  figuresApi = await server.ssrLoadModule("/src/api/figuresApi.ts");
  flowchartSvg = await server.ssrLoadModule("/src/lib/figures/flowchartSvg.ts");
  chartSvg = await server.ssrLoadModule("/src/lib/figures/chartSvg.ts");
  paletteEngine = await server.ssrLoadModule("/src/lib/figures/paletteEngine.ts");
  figureStudioCtx = await server.ssrLoadModule("/src/state/FigureStudioContext.tsx");
  figureViewerBody = await server.ssrLoadModule("/src/components/windows/FigureViewerBody.tsx");
  dragController = await server.ssrLoadModule("/src/hooks/useDragController.ts");
  discussionActions = await server.ssrLoadModule("/src/state/useDiscussionActions.ts");
  modelConfigSections = await server.ssrLoadModule("/src/components/settings/ModelConfigSections.tsx");
  windowsState = await server.ssrLoadModule("/src/state/useWindowsState.ts");
  genieAnim = await server.ssrLoadModule("/src/lib/windowGenieAnimation.ts");
});

after(async () => {
  if (server) await server.close();
});

describe("Group 1: Workbench Undo / Flush / Draft-State fixes", () => {
  test("shouldCoalesceUndo coalesces continuous field edits within 600ms and NEVER coalesces discrete/destructive ops", () => {
    const fn = figureStudioCtx.shouldCoalesceUndo;

    // Continuous same-field typing within 600ms coalesces
    assert.equal(
      fn(
        { key: "draft:1", ts: 1000, kind: "node:n1:label" },
        { key: "draft:1", ts: 1350, kind: "node:n1:label", forceSeparate: false },
      ),
      true,
    );

    // Past 600ms window starts a new undo step
    assert.equal(
      fn(
        { key: "draft:1", ts: 1000, kind: "node:n1:label" },
        { key: "draft:1", ts: 1650, kind: "node:n1:label", forceSeparate: false },
      ),
      false,
    );

    // Different field or different draft key never coalesces
    assert.equal(
      fn(
        { key: "draft:1", ts: 1000, kind: "node:n1:label" },
        { key: "draft:1", ts: 1100, kind: "node:n1:fill", forceSeparate: false },
      ),
      false,
    );
    assert.equal(
      fn(
        { key: "draft:1", ts: 1000, kind: "node:n1:label" },
        { key: "draft:2", ts: 1100, kind: "node:n1:label", forceSeparate: false },
      ),
      false,
    );

    // Destructive/discrete actions or omitted undoGroup NEVER coalesce into prior typing/formatting
    for (const kind of ["discrete:delete", "discrete:html-delete", "discrete:svg-delete", "explicit", "", undefined]) {
      assert.equal(
        fn(
          { key: "draft:1", ts: 1000, kind: "node:n1:label" },
          { key: "draft:1", ts: 1050, kind, forceSeparate: false },
        ),
        false,
        `kind=${String(kind)} must never coalesce`,
      );
      // Two consecutive deletes within 100ms also stay distinct undo entries
      assert.equal(
        fn(
          { key: "draft:1", ts: 1000, kind: kind || "explicit" },
          { key: "draft:1", ts: 1050, kind, forceSeparate: false },
        ),
        false,
        `consecutive kind=${String(kind)} must remain separate`,
      );
    }

    // forceSeparate always splits
    assert.equal(
      fn(
        { key: "draft:1", ts: 1000, kind: "node:n1:label" },
        { key: "draft:1", ts: 1050, kind: "node:n1:label", forceSeparate: true },
      ),
      false,
    );
  });

  test("WorkbenchInspector removes double pushWorkbenchUndo on color pickers and records undo for scene color slots", () => {
    const src = readSrc("../src/components/figureWorkbench/WorkbenchInspector.tsx");
    assert.equal(
      src.includes("fs.pushWorkbenchUndo()"),
      false,
      "Color pickers must not call fs.pushWorkbenchUndo() on pointerdown alongside recordUndo updates",
    );
    assert.ok(src.includes("`scene:slot:${idx}`"), "Scene semantic color slots must record undo with granular group");
    assert.ok(src.includes("`data:color:${i}`"), "Data series color slots must record undo with granular group");
    assert.ok(src.includes('"canvas:bg"'), "Canvas background color picker must use granular undoGroup");
  });

  test("WorkbenchLeftPanel flushes pending edits before switching/duplicating, and FigureStudioContext cleans deleted draft stacks outside setWbDrafts", () => {
    const leftSrc = readSrc("../src/components/figureWorkbench/WorkbenchLeftPanel.tsx");
    assert.ok(leftSrc.includes("onBeforeSwitch?: () => void;"));
    assert.ok((leftSrc.match(/onBeforeSwitch\?\.\(\);/g) || []).length >= 4);

    const viewSrc = readSrc("../src/views/FigureWorkbenchView.tsx");
    assert.ok(viewSrc.includes("const flushBeforeItemSwitch = useCallback"));
    assert.ok(viewSrc.includes("onBeforeSwitch={flushBeforeItemSwitch}"));
    assert.ok(viewSrc.includes('"discrete:delete"'));

    const ctxSrc = readSrc("../src/state/FigureStudioContext.tsx");
    const rmStart = ctxSrc.indexOf("const removeWorkbenchDraft =");
    const rmEnd = ctxSrc.indexOf("const workbenchSaveInFlight =", rmStart);
    const rmSlice = ctxSrc.slice(rmStart, rmEnd);
    assert.ok(rmSlice.includes("delete undoMapRef.current[key];"));
    assert.ok(rmSlice.includes("delete redoMapRef.current[key];"));
    // setActiveWbKey must NOT be inside setWbDrafts((prev) => ...)
    const setDraftsIdx = rmSlice.indexOf("setWbDrafts(");
    const setActiveIdx = rmSlice.indexOf("setActiveWbKey(");
    assert.ok(setDraftsIdx > 0 && setActiveIdx > setDraftsIdx);
    const setDraftsLine = rmSlice.slice(setDraftsIdx, rmSlice.indexOf(");", setDraftsIdx) + 2);
    assert.equal(setDraftsLine.includes("setActiveWbKey"), false);

    // HTML & SVG live canvases flush inline editors and tag deletes as discrete
    const htmlSrc = readSrc("../src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx");
    const svgSrc = readSrc("../src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx");
    assert.ok(htmlSrc.includes('"discrete:html-delete"'));
    assert.ok(htmlSrc.includes("activeEdit.blur()"));
    assert.ok(svgSrc.includes('"discrete:svg-delete"'));
    assert.ok(svgSrc.includes("commitInlineTextRef.current("));
  });
});

describe("Group 2: Viewer & Modal fixes", () => {
  test("computeKeyboardPinResize respects handle axis, upgrades point->box, and recomputes center/regionLabel", () => {
    const fn = figureViewerBody.computeKeyboardPinResize;

    // 1. "nw" handle + ArrowUp only adjusts y1 (x1 must NOT change!)
    const nwUp = fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "nw", "ArrowUp", false);
    assert.ok(nwUp);
    assert.equal(nwUp.mode, "box");
    assert.equal(nwUp.x1, 30);
    assert.equal(nwUp.y1, 29);
    assert.equal(nwUp.x2, 70);
    assert.equal(nwUp.y2, 70);
    assert.equal(nwUp.cx, 50);
    assert.equal(nwUp.cy, 50);
    assert.match(nwUp.regionLabel, /30%–70%.*29%–70%/);

    // 2. "nw" handle + ArrowLeft only adjusts x1 (y1 must NOT change!)
    const nwLeft = fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "nw", "ArrowLeft", true);
    assert.ok(nwLeft);
    assert.equal(nwLeft.x1, 26);
    assert.equal(nwLeft.y1, 30);
    assert.equal(nwLeft.cx, 48);

    // 3. Single-axis handles ignore orthogonal arrow keys
    assert.equal(fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "w", "ArrowUp", false), null);
    assert.equal(fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "e", "ArrowDown", false), null);
    assert.equal(fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "n", "ArrowLeft", false), null);
    assert.equal(fn({ mode: "box", cx: 50, cy: 50, x1: 30, y1: 30, x2: 70, y2: 70 }, "s", "ArrowRight", false), null);

    // 4. Resizing a point pin upgrades it to mode: "box" and recomputes cx/cy/regionLabel
    const ptResize = fn({ mode: "point", cx: 40, cy: 50 }, "se", "ArrowRight", true);
    assert.ok(ptResize);
    assert.equal(ptResize.mode, "box");
    assert.equal(ptResize.x1, 34);
    assert.equal(ptResize.x2, 50); // 34 + 12 + 4
    assert.equal(ptResize.cx, 42);
    assert.equal(ptResize.cy, 50);
    assert.match(ptResize.regionLabel, /框选区域/);
  });

  test("resolveViewerFigureForWorkbench falls back cleanly and resolveHistoryModalTitle preserves base title", () => {
    const works = [
      {
        id: "ws-1",
        figures: [
          {
            id: "fig-1",
            title: "技术路线图",
            file: "figures/fig-1.png",
            stage: "U4",
            section: "3.1",
            format: "PNG",
            size: "120 KB",
            tplId: "flow-t001",
            palette: "cur_npg",
            caption: "完整路线图",
          },
        ],
      },
    ];

    // Found in primary list
    const found = figureViewerBody.resolveViewerFigureForWorkbench(
      { projectId: "ws-1", figId: "fig-1", title: "技术路线图 · 版本 2", sourceFile: "figures/fig-1.png" },
      works,
      "blue",
    );
    assert.equal(found?.title, "技术路线图");
    assert.equal(found?.palette, "cur_npg");

    // Fallback when missing from primary list
    const fallback = figureViewerBody.resolveViewerFigureForWorkbench(
      {
        projectId: "ws-1",
        figId: "fig-legacy",
        title: "旧版灵敏度图 · 版本 3",
        sourceFile: "figures/fig-legacy.png",
        previewUrl: "/api/workspaces/ws-1/fig-legacy.png",
      },
      works,
      "cur_science",
    );
    assert.ok(fallback);
    assert.equal(fallback.id, "fig-legacy");
    assert.equal(fallback.title, "旧版灵敏度图");
    assert.equal(fallback.palette, "cur_science");

    // History modal title stays clean without version suffix
    assert.equal(
      figureViewerBody.resolveHistoryModalTitle(
        { projectId: "ws-1", figId: "fig-1", title: "技术路线图 · 版本 2" },
        works,
      ),
      "技术路线图",
    );
    assert.equal(
      figureViewerBody.resolveHistoryModalTitle(
        { projectId: "ws-1", figId: "fig-legacy", title: "旧版灵敏度图 · 版本 3" },
        works,
      ),
      "旧版灵敏度图",
    );
  });

  test("FileViewerBody allows mdlink- virtual files; dark-theme contrast tokens used in FigureCandidatesModal & preview.css", () => {
    const fileViewerSrc = readSrc("../src/components/windows/FileViewerBody.tsx");
    assert.ok(fileViewerSrc.includes('vw.fileId?.startsWith("mdlink-")'));
    assert.ok(fileViewerSrc.includes("remote && current && !file && !isVirtualMdLink"));

    const candSrc = readSrc("../src/components/workbench/FigureCandidatesModal.tsx");
    assert.equal(candSrc.includes('color: "#dc2626"'), false);
    assert.ok(candSrc.includes("var(--err-callout-bg"));
    assert.ok(candSrc.includes("var(--err-callout-fg"));

    const cssSrc = readSrc("../src/styles/preview.css");
    const placeholderStart = cssSrc.indexOf(".pdf-page-placeholder");
    const placeholderEnd = cssSrc.indexOf("}", placeholderStart);
    const placeholderRule = cssSrc.slice(placeholderStart, placeholderEnd);
    assert.equal(placeholderRule.includes("background: #fff"), false);
    assert.ok(placeholderRule.includes("background: var(--bg-surface)"));
    assert.ok(cssSrc.includes('html[data-theme="blueprint"] .py-tok-kw'));
    assert.ok(cssSrc.includes('html[data-theme="warm-charcoal"] .py-tok-str'));
  });
});

describe("Group 3: Drag/Animation Listener Cleanup & History Dragging", () => {
  test("all 5 drag/resize components clean up window pointer listeners on unmount and pointercancel", () => {
    const targets = [
      "../src/components/figureWorkbench/WorkbenchCanvas.tsx",
      "../src/components/figureWorkbench/WorkbenchHtmlLiveCanvas.tsx",
      "../src/components/figureWorkbench/WorkbenchSvgLiveCanvas.tsx",
      "../src/components/atlas/AtlasFloatingPreviews.tsx",
      "../src/components/atlas/AtlasPaletteDock.tsx",
    ];
    for (const rel of targets) {
      const src = readSrc(rel);
      assert.ok(src.includes('addEventListener("pointercancel"'), `${rel} must listen for pointercancel`);
      assert.ok(src.includes('removeEventListener("pointercancel"'), `${rel} must remove pointercancel`);
      assert.ok(/CleanupRef\.current\?\.\(\)/.test(src), `${rel} must invoke active drag/resize cleanup on unmount`);
    }

    // AtlasFloatingPreviews must register hooks before its early return
    const afpSrc = readSrc("../src/components/atlas/AtlasFloatingPreviews.tsx");
    assert.ok(afpSrc.indexOf("useEffect(") < afpSrc.indexOf("if (!visible.length) return null;"));
  });

  test("windowGenieAnimation clears reveal timer and resets inline transition/opacity/transform on cancel", () => {
    const origDoc = globalThis.document;
    const origWin = globalThis.window;
    const origRaf = globalThis.requestAnimationFrame;
    const origCancelRaf = globalThis.cancelAnimationFrame;

    const rafCallbacks = [];
    const timers = new Map();
    let timerSeq = 1;
    let clearedTimers = 0;

    const chipEl = {
      style: { opacity: "", transform: "", transition: "" },
      getAttribute: (k) => (k === "data-restore-viewer" ? "vw-1" : null),
      getBoundingClientRect: () => ({ left: 10, top: 10, width: 120, height: 28 }),
      animate: () => ({ cancel() {} }),
    };
    const cloneEl = {
      style: {},
      removeAttribute() {},
      querySelectorAll: () => [],
      remove() {},
      animate: () => ({ onfinish: null, oncancel: null, cancel() {} }),
    };
    const winEl = {
      style: {},
      getAttribute: (k) => (k === "data-win-id" ? "vw-1" : null),
      getBoundingClientRect: () => ({ left: 100, top: 100, width: 400, height: 300 }),
      cloneNode: () => cloneEl,
      animate: () => ({ onfinish: null, oncancel: null, cancel() {} }),
    };

    try {
      globalThis.window = {
        innerWidth: 1280,
        innerHeight: 800,
        matchMedia: () => ({ matches: false }),
        setTimeout: (fn) => {
          const id = timerSeq++;
          timers.set(id, fn);
          return id;
        },
        clearTimeout: (id) => {
          if (timers.delete(id)) clearedTimers++;
        },
      };
      globalThis.requestAnimationFrame = (cb) => {
        rafCallbacks.push(cb);
        return rafCallbacks.length;
      };
      globalThis.cancelAnimationFrame = () => {};
      globalThis.document = {
        body: { appendChild() {} },
        getElementById: (id) =>
          id === "minimized-dock" ? { querySelectorAll: () => [chipEl] } : null,
        querySelectorAll: (sel) => (sel.includes("ps-win") ? [winEl] : []),
        querySelector: () => null,
        createElement: () => ({ style: { cssText: "" }, remove() {}, animate: () => ({ cancel() {} }) }),
      };

      genieAnim.playMinimizeAnimation("vw-1");
      // Run scheduled rAF so chip gets opacity: 0, transition: none and timer starts
      rafCallbacks.shift()();
      assert.equal(chipEl.style.opacity, "0");
      assert.equal(chipEl.style.transition, "none");
      assert.equal(timers.size, 1);

      // Re-trigger / restore cancels in-flight minimize -> timer cleared & inline styles reset cleanly
      genieAnim.playRestoreAnimation("vw-1", { left: 10, top: 10, width: 120, height: 28 });
      assert.equal(clearedTimers, 1, "chip reveal timer must be cleared on cancel");
      assert.equal(chipEl.style.opacity, "");
      assert.equal(chipEl.style.transform, "");
      assert.equal(chipEl.style.transition, "");
    } finally {
      globalThis.document = origDoc;
      globalThis.window = origWin;
      globalThis.requestAnimationFrame = origRaf;
      globalThis.cancelAnimationFrame = origCancelRaf;
    }
  });

  test("resolveFigureWorkbenchDrop preserves workId and artistId for history cards from any workspace", () => {
    const works = [
      { id: "ws-active", figures: [] },
      {
        id: "ws-other",
        figures: [
          {
            id: "fig-arch",
            title: "架构图",
            file: "figures/fig-arch.png",
            stage: "U4",
            section: "2",
            format: "PNG",
            size: "80KB",
            tplId: "flow-t001",
            palette: "cur_npg",
            caption: "架构图",
          },
        ],
      },
    ];
    const resolved = dragController.resolveFigureWorkbenchDrop(
      {
        kind: "figure",
        id: "fig-arch",
        workId: "ws-other",
        artistId: "artist_v2",
        artistLabel: "版本 2",
        tplId: "flow-t001",
        palette: "cur_npg",
        title: "架构图 · 版本 2",
        file: "figures/fig-arch.png",
      },
      works,
      works[0],
    );
    assert.ok(resolved);
    assert.equal(resolved.workId, "ws-other");
    assert.equal(resolved.artistId, "artist_v2");
    assert.equal(resolved.forceReload, true);
    assert.equal(resolved.fig.title, "架构图");

    const candSrc = readSrc("../src/components/workbench/FigureCandidatesModal.tsx");
    assert.ok(candSrc.includes("data-drag-work={target.workId}"));
    const dragSrc = readSrc("../src/hooks/useDragController.ts");
    assert.ok(dragSrc.includes('cardEl.getAttribute("data-drag-work")'));
    assert.ok(dragSrc.includes("openWorkFigureInWorkbench(resolved.workId, resolved.fig, resolved.forceReload, resolved.artistId)"));
  });
});

describe("Group 4: SVG Preview Helper Bugs", () => {
  test("renderSceneToSvg emits distinct color-matched markers for custom edge colors", () => {
    const tokens = paletteEngine.derivePaletteTokens(
      paletteEngine.FALLBACK_PALETTES[0].colors,
      paletteEngine.FALLBACK_COLORMAPS[0],
      0,
    );
    const scene = {
      schema_version: 1,
      canvas: { w: 500, h: 200, paper_width_mm: 140, bg: "#FFFFFF" },
      groups: [],
      nodes: [
        { id: "a", kind: "rect", x: 20, y: 60, w: 100, h: 50, label: "A", role: "slot-1" },
        { id: "b", kind: "rect", x: 200, y: 60, w: 100, h: 50, label: "B", role: "slot-2" },
        { id: "c", kind: "rect", x: 380, y: 60, w: 100, h: 50, label: "C", role: "slot-3" },
      ],
      edges: [
        { id: "e1", from: "a", to: "b", arrow: "end", color: "#E64B35" },
        { id: "e2", from: "b", to: "c", arrow: "both", color: "#2A9D8F" },
        { id: "e3", from: "a", to: "c", arrow: "end" },
      ],
    };
    const svg = flowchartSvg.renderSceneToSvg(scene, tokens, { useCssVars: false, markerPrefix: "t" });
    assert.ok(svg.includes('<marker id="t_end_1"'), "First custom color must have dedicated marker id");
    assert.ok(svg.includes('fill="#E64B35"/></marker>'), "First custom marker must match #E64B35");
    assert.ok(svg.includes('marker-end="url(#t_end_1)"'), "Red edge must reference #t_end_1");
    assert.ok(svg.includes('<marker id="t_end_2"'), "Second custom color must have dedicated marker id");
    assert.ok(svg.includes('<marker id="t_start_2"'), "Second custom color start marker must exist");
    assert.ok(svg.includes('fill="#2A9D8F"/></marker>'), "Second custom marker must match #2A9D8F");
    assert.ok(svg.includes('marker-start="url(#t_start_2)" marker-end="url(#t_end_2)"'));
    assert.ok(svg.includes('marker-end="url(#t_end)"'), "Default wire edge still uses #t_end");
  });

  test("renderChartSvg defines #ink_arr marker whenever referenced by physics_force or mech_schematic", () => {
    const tokens = paletteEngine.derivePaletteTokens(
      paletteEngine.FALLBACK_PALETTES[0].colors,
      paletteEngine.FALLBACK_COLORMAPS[0],
      0,
    );
    for (const preview_kind of ["physics_force", "mech_schematic"]) {
      const svg = chartSvg.renderChartSvg({ id: "c1", name: "Force", preview_kind, scope: "palette", seed: 1 }, tokens);
      assert.ok(svg.includes('marker-end="url(#ink_arr)"'));
      assert.ok(svg.includes('<marker id="ink_arr"'), `${preview_kind} must define #ink_arr marker`);
    }
  });
});

describe("Group 5: Discussion / Workspace / Settings / API Polling / P3 Polish", () => {
  test("recordFinishedOpId maintains a bounded FIFO Set for fast-completing async ops", () => {
    const set = new Set();
    discussionActions.recordFinishedOpId(set, "", 3);
    assert.equal(set.size, 0);
    discussionActions.recordFinishedOpId(set, "op-1", 3);
    discussionActions.recordFinishedOpId(set, "op-2", 3);
    discussionActions.recordFinishedOpId(set, "op-3", 3);
    discussionActions.recordFinishedOpId(set, "op-4", 3);
    assert.equal(set.size, 3);
    assert.equal(set.has("op-1"), false, "Oldest entry must be evicted when exceeding bound");
    assert.deepEqual(Array.from(set), ["op-2", "op-3", "op-4"]);

    // Re-recording op-2 refreshes its recency
    discussionActions.recordFinishedOpId(set, "op-2", 3);
    discussionActions.recordFinishedOpId(set, "op-5", 3);
    assert.equal(set.has("op-3"), false);
    assert.deepEqual(Array.from(set), ["op-4", "op-2", "op-5"]);

    const src = readSrc("../src/state/useDiscussionActions.ts");
    assert.ok(src.includes("finishedOpIdsRef.current.has(opId)"));
    assert.ok(src.includes("finishedOpIdsRef.current.has(rawAsyncOpId)"));
  });

  test("mergeHydratedChatMessages preserves local network-error agent bubbles across workspace refreshes", () => {
    const existing = [
      { type: "user", clientMsgId: "cm-1", text: "请修改图1配色", sendStatus: "failed", sendError: "Failed to fetch" },
      { type: "agent", text: "无法完成本次讨论：Failed to fetch", isError: true, localOnly: true, forClientMsgId: "cm-1" },
    ];
    const hydrated = [
      { type: "agent", text: "早前的正常回复" },
    ];
    const merged = adapters.mergeHydratedChatMessages(existing, hydrated);
    assert.equal(merged.length, 3);
    assert.equal(merged[1].type, "user");
    assert.equal(merged[1].clientMsgId, "cm-1");
    assert.equal(merged[2].type, "agent");
    assert.equal(merged[2].isError, true);
    assert.equal(merged[2].localOnly, true);

    // Deduplicates if the server eventually persisted an identical error bubble
    const hydratedWithErr = [
      ...hydrated,
      { type: "agent", text: "无法完成本次讨论：Failed to fetch", isError: true },
    ];
    const deduped = adapters.mergeHydratedChatMessages(existing, hydratedWithErr);
    assert.equal(deduped.filter((m) => m.type === "agent" && m.isError).length, 1);
  });

  test("StudioContext leaves works empty on deleting last real workspace and tracks directory pick", () => {
    const src = readSrc("../src/state/StudioContext.tsx");
    const delStart = src.indexOf("const askDeleteWork =");
    const delEnd = src.indexOf("const setSidebarWidth =", delStart);
    const delSlice = src.slice(delStart, delEnd);
    assert.equal(delSlice.includes("createSeedWorks()"), false, "Deleting last workspace must not inject demo seed works");
    assert.match(delSlice, /setWorks\(\(previous\) => previous\.filter\(\(work\) => work\.id !== workId\)\)/, "A completed deletion filters the latest list by its captured workspace id");
    assert.ok(delSlice.includes('const nextId = remaining[0]?.id || "";'));

    const pickStart = src.indexOf("const pickDirectory =");
    const pickEnd = src.indexOf("const closeConfirm =", pickStart);
    const pickSlice = src.slice(pickStart, pickEnd);
    assert.ok(pickSlice.includes('if (dirPickerTarget === "new") setNewOutputDirTracked(dir);'));
  });

  test("ModelCardModal clears copyKeyFromCardId on apiType/baseUrl change; ModelConfigSections skips dirtying on unreferenced card delete", () => {
    const modalSrc = readSrc("../src/components/settings/ModelCardModal.tsx");
    const apiIdx = modalSrc.indexOf('ariaLabel="API 协议"');
    const urlIdx = modalSrc.indexOf('aria-label="请求地址 (Base URL)"');
    assert.ok(modalSrc.slice(apiIdx, urlIdx).includes('setCopyKeyFromCardId("")'));
    assert.ok(modalSrc.slice(urlIdx, urlIdx + 500).includes('setCopyKeyFromCardId("")'));
    assert.ok(modalSrc.includes("const validCopyKeyFromCardId ="));

    // Functional check of stripDeletedCardFromSlotRefs
    const unchanged = modelConfigSections.stripDeletedCardFromSlotRefs({ primary: "card-a", U4: "card-b" }, "card-unused");
    assert.equal(unchanged.changed, false);
    assert.deepEqual(unchanged.nextRefs, { primary: "card-a", U4: "card-b" });

    const changed = modelConfigSections.stripDeletedCardFromSlotRefs({ primary: "card-a", U4: "card-b" }, "card-b");
    assert.equal(changed.changed, true);
    assert.deepEqual(changed.nextRefs, { primary: "card-a" });

    const secSrc = readSrc("../src/components/settings/ModelConfigSections.tsx");
    const delStart = secSrc.indexOf("const handleDeleteCard =");
    const delEnd = secSrc.indexOf("const primaryCardId =", delStart);
    const delSlice = secSrc.slice(delStart, delEnd);
    assert.ok(delSlice.includes("if (!changed) return;"));
  });

  test("StageRibbon resets previous button transform on fast switches; ReviewTree scopes specialists by index", () => {
    const ribbonSrc = readSrc("../src/components/workbench/StageRibbon.tsx");
    assert.ok(ribbonSrc.includes("const poppedElRef = useRef<HTMLElement | null>(null);"));
    assert.ok(ribbonSrc.includes('poppedElRef.current.style.transform = ""'));

    const treeSrc = readSrc("../src/components/workbench/ReviewTree.tsx");
    assert.ok(treeSrc.includes('scope={uiKey(scope, "specialists", i)}'));
    assert.ok(treeSrc.includes("scope={uiKey(scope, idx)}"));
  });

  test("pollFigureRegenerationJob supports AbortSignal, bounded transient retries, and fails cleanly on done without result", async () => {
    const originalFetch = globalThis.fetch;
    try {
      // 1. Pre-aborted signal rejects immediately with AbortError without calling fetch
      let calls = 0;
      globalThis.fetch = async () => {
        calls++;
        return Response.json({ status: "running", elapsed_s: 1 });
      };
      const ac1 = new AbortController();
      ac1.abort();
      await assert.rejects(
        figuresApi.pollFigureRegenerationJob("ws1", "fig1", "job1", undefined, { signal: ac1.signal, pollIntervalMs: 1 }),
        (err) => err instanceof Error && err.name === "AbortError",
      );
      assert.equal(calls, 0);

      // 2. Bounded transient network errors retry and succeed when backend recovers
      let attempt = 0;
      globalThis.fetch = async () => {
        attempt++;
        if (attempt === 1) throw new TypeError("Failed to fetch");
        if (attempt === 2) return new Response("Bad Gateway", { status: 502 });
        return Response.json({
          job_id: "job2",
          status: "done",
          elapsed_s: 3,
          result: { ok: true, fig_id: "fig1", selected_candidate: "v2", candidates: [] },
        });
      };
      const okRes = await figuresApi.pollFigureRegenerationJob("ws1", "fig1", "job2", undefined, {
        pollIntervalMs: 1,
        maxTransientErrors: 3,
      });
      assert.equal(okRes.ok, true);
      assert.equal(okRes.selected_candidate, "v2");
      assert.equal(attempt, 3);

      // 3. Exceeding maxTransientErrors fails cleanly
      let failAttempts = 0;
      globalThis.fetch = async () => {
        failAttempts++;
        throw new TypeError("offline");
      };
      await assert.rejects(
        figuresApi.pollFigureRegenerationJob("ws1", "fig1", "job3", undefined, {
          pollIntervalMs: 1,
          maxTransientErrors: 2,
        }),
        /offline/,
      );
      assert.equal(failAttempts, 3); // 1 initial + 2 retries

      // 4. Permanent HTTP 404 fails immediately without retrying
      let notFoundAttempts = 0;
      globalThis.fetch = async () => {
        notFoundAttempts++;
        return Response.json({ detail: "job not found" }, { status: 404 });
      };
      await assert.rejects(
        figuresApi.pollFigureRegenerationJob("ws1", "fig1", "job4", undefined, {
          pollIntervalMs: 1,
          maxTransientErrors: 5,
        }),
        /job not found/,
      );
      assert.equal(notFoundAttempts, 1);

      // 5. Done payload lacking result fails immediately instead of spinning
      let doneAttempts = 0;
      globalThis.fetch = async () => {
        doneAttempts++;
        return Response.json({ job_id: "job5", status: "done", elapsed_s: 5 });
      };
      await assert.rejects(
        figuresApi.pollFigureRegenerationJob("ws1", "fig1", "job5", undefined, { pollIntervalMs: 1 }),
        /未返回图件结果/,
      );
      assert.equal(doneAttempts, 1);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  test("createWorkspace always posts multipart FormData (aligned with cleaned-up contract even with 0 files)", async () => {
    const originalFetch = globalThis.fetch;
    let seenBody = null;
    let seenHeaders = null;
    try {
      globalThis.fetch = async (url, init) => {
        assert.equal(url, "/api/workspaces");
        seenBody = init?.body;
        seenHeaders = init?.headers;
        return Response.json({ workspace: { project_id: "ws-empty", name: "demo" } });
      };
      const ws = await client.createWorkspace({
        name: "demo",
        contest: "mcm",
        confirmMode: "manual",
        files: [],
        teamNumber: "2600123",
      });
      assert.equal(ws.project_id, "ws-empty");
      assert.ok(seenBody instanceof FormData, "POST /api/workspaces must always send FormData");
      assert.equal(seenBody.get("name"), "demo");
      assert.equal(seenBody.get("team_number"), "2600123");
      assert.equal(seenHeaders?.["Content-Type"], undefined);
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  test("P3 polish: clampWindowRect keeps restored windows on-screen; SidebarRail & UpdatePopover polish verified", () => {
    const clamped = windowsState.clampWindowRect({ x: 3000, y: 2000, w: 1800, h: 1200, z: 10 }, 1024, 700);
    assert.ok(clamped.w <= 1000 && clamped.h <= 676);
    assert.ok(clamped.x >= 8 && clamped.x <= 1024 - 160);
    assert.ok(clamped.y >= 8 && clamped.y <= 700 - 56);

    const negClamped = windowsState.clampWindowRect({ x: -500, y: -200, w: 50, h: 50, z: 10 }, 1024, 700);
    assert.equal(negClamped.x, 8);
    assert.equal(negClamped.y, 8);
    assert.equal(negClamped.w, 220);
    assert.equal(negClamped.h, 160);

    const winSrc = readSrc("../src/state/useWindowsState.ts");
    assert.ok(winSrc.includes("restoreRafsRef"));
    assert.ok(winSrc.includes("cancelAnimationFrame(pendingRaf)"));

    const sidebarSrc = readSrc("../src/components/sidebar/Sidebar.tsx");
    assert.ok(sidebarSrc.includes("function fmtSidebarCreatedAt("));
    const railIdx = sidebarSrc.indexOf("export function SidebarRail");
    const railSlice = sidebarSrc.slice(railIdx);
    assert.match(railSlice, /setThemePopOpen\(false\);\s+setUpdatePopOpen\(false\);/);
    assert.ok(railSlice.includes('data-open-work={w.id}'));

    const updateSrc = readSrc("../src/components/sidebar/UpdatePopover.tsx");
    assert.equal(updateSrc.includes("window.confirm("), false, "UpdatePopover should use ConfirmModal via askConfirm");
    assert.ok(updateSrc.includes("askConfirm({"));
  });
});
