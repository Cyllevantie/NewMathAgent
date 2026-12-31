/* Ultra-smooth 60fps Atlas template renderer:
 * - Data charts (ChartSvgStage): Off-thread decoded SVG Blob <img> (1 DOM node per card instead of 10,000 SVG paths)
 *   + LRU Blob cache (0ms scroll-back, zero re-loading) + seamless off-thread decode swap on palette/colormap change.
 * - Flowcharts (FlowchartHtmlStage): Detached Shadow-DOM node pool (0ms re-attach on scroll-back, zero re-parse)
 *   + live CSS variable viewport-center-outward progressive recoloring.
 * - Background idle prefetcher pre-warms upcoming templates ahead of scroll position. */

import katex from "katex";
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  applyColormapVars,
  applyDiscretePaletteVars,
  applyPaletteCssVars,
  buildPaletteCssText,
  toDiagramPaletteTokens,
} from "../../lib/figures/paletteEngine";
import type { DerivedPaletteTokens } from "../../types/figures";

// ---------------- Bounded LRU Cache ----------------
class LruCache<V> {
  private map = new Map<string, V>();
  constructor(
    private readonly maxEntries: number,
    private readonly onEvict?: (key: string, val: V) => void,
  ) {}

  get(key: string): V | undefined {
    const val = this.map.get(key);
    if (val === undefined) return undefined;
    this.map.delete(key);
    this.map.set(key, val);
    return val;
  }

  has(key: string): boolean {
    return this.map.has(key);
  }

  set(key: string, value: V): void {
    const prev = this.map.get(key);
    if (prev !== undefined) {
      this.map.delete(key);
      if (prev !== value && this.onEvict) this.onEvict(key, prev);
    }
    this.map.set(key, value);
    if (this.map.size > this.maxEntries) {
      const oldest = this.map.keys().next().value;
      if (oldest !== undefined) {
        const evicted = this.map.get(oldest);
        this.map.delete(oldest);
        if (evicted !== undefined && this.onEvict) this.onEvict(oldest, evicted);
      }
    }
  }
}

// Large enough to hold active working set smoothly across 1,200+ templates
const TEMPLATE_ASSET_VER = "v8";
const htmlCache = new LruCache<string>(420);
const svgCache = new LruCache<string>(450);

// ---------------- Chart Blob URL Cache (Off-Thread GPU Texture Backed) ----------------
interface ChartBlobEntry {
  url: string;
  discreteKey: string;
  cmapKey: string;
  usesDiscrete: boolean;
  usesCmap: boolean;
}

const activeBlobRefCounts = new Map<string, number>();

function retainBlobUrl(url: string): void {
  if (!url) return;
  activeBlobRefCounts.set(url, (activeBlobRefCounts.get(url) || 0) + 1);
}

function releaseBlobUrl(url: string): void {
  if (!url) return;
  const next = (activeBlobRefCounts.get(url) || 0) - 1;
  if (next <= 0) {
    activeBlobRefCounts.delete(url);
    // Defer revocation briefly so any concurrent floating-preview / grid-card mount finishes reading cleanly
    setTimeout(() => {
      if ((activeBlobRefCounts.get(url) || 0) <= 0) {
        try {
          URL.revokeObjectURL(url);
        } catch {
          /* ignore */
        }
      }
    }, 4000);
  } else {
    activeBlobRefCounts.set(url, next);
  }
}

const chartBlobCache = new LruCache<ChartBlobEntry>(320, (_k, entry) => {
  releaseBlobUrl(entry.url);
});

function storeInChartBlobCache(chartId: string, entry: ChartBlobEntry): void {
  const cur = chartBlobCache.get(chartId);
  if (cur && cur.url === entry.url) return;
  retainBlobUrl(entry.url);
  chartBlobCache.set(chartId, entry);
}

const inflightChartBakes = new Map<string, { entry: ChartBlobEntry; promise: Promise<void> }>();

interface ParsedSvgMeta {
  normalizedSvg: string;
  usesDiscrete: boolean;
  usesCmap: boolean;
}

const svgMetaCache = new LruCache<ParsedSvgMeta>(450);

function getSvgMeta(cacheKey: string, rawSvg: string): ParsedSvgMeta {
  const hit = svgMetaCache.get(cacheKey);
  if (hit) return hit;

  let norm = rawSvg;
  // Ensure explicit viewBox pixel width/height on root <svg> so <img> always gets exact intrinsic aspect ratio
  const vbM = /<svg\b[^>]*\bviewBox=["']\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)\s*["']/i.exec(norm);
  if (vbM) {
    const vbW = vbM[1];
    const vbH = vbM[2];
    norm = norm.replace(/<svg\b([^>]*)>/i, (_full, attrs: string) => {
      let a = attrs.replace(/\bwidth=["'][^"']*["']/i, `width="${vbW}"`);
      if (!/\bwidth=/i.test(a)) a += ` width="${vbW}"`;
      a = a.replace(/\bheight=["'][^"']*["']/i, `height="${vbH}"`);
      if (!/\bheight=/i.test(a)) a += ` height="${vbH}"`;
      return `<svg${a}>`;
    });
  }

  const meta: ParsedSvgMeta = {
    normalizedSvg: norm,
    usesDiscrete: /var\(--c[1-6]\b/i.test(norm),
    usesCmap: /var\(--cmap-/i.test(norm),
  };
  svgMetaCache.set(cacheKey, meta);
  return meta;
}

function tokenKeys(tokens: DerivedPaletteTokens): { discreteKey: string; cmapKey: string } {
  return {
    discreteKey: tokens.colors.join(","),
    cmapKey: (tokens.cmap?.stops || []).join(","),
  };
}

function isBlobEntryFresh(entry: ChartBlobEntry, tokens: DerivedPaletteTokens): boolean {
  const { discreteKey, cmapKey } = tokenKeys(tokens);
  if (entry.usesDiscrete && entry.discreteKey !== discreteKey) return false;
  if (entry.usesCmap && entry.cmapKey !== cmapKey) return false;
  return true;
}

function bakeChartBlob(chartId: string, rawSvg: string, tokens: DerivedPaletteTokens): ChartBlobEntry {
  const meta = getSvgMeta(`svg:${chartId}`, rawSvg);
  const { discreteKey, cmapKey } = tokenKeys(tokens);
  const css = buildPaletteCssText(tokens);
  const coloredSvg = meta.normalizedSvg.replace(/(<svg\b[^>]*>)/i, `$1<style>${css}</style>`);
  const blob = new Blob([coloredSvg], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  retainBlobUrl(url);
  return {
    url,
    discreteKey,
    cmapKey,
    usesDiscrete: meta.usesDiscrete,
    usesCmap: meta.usesCmap,
  };
}

function decodeImageOffThread(url: string): Promise<void> {
  if (typeof Image === "undefined") return Promise.resolve();
  return new Promise((resolve) => {
    const img = new Image();
    img.decoding = "async";
    img.src = url;
    if (typeof img.decode === "function") {
      img.decode().then(resolve, resolve);
    } else {
      img.onload = () => resolve();
      img.onerror = () => resolve();
    }
  });
}

// ---------------- Detached Shadow-DOM Pool for Flowcharts (0ms Scroll-Back) ----------------
interface CachedFlowchartHost {
  hostEl: HTMLDivElement;
  wrapEl: HTMLDivElement;
  usesDiscrete: boolean;
  usesCmap: boolean;
  naturalW: number;
  naturalH: number;
}

const flowchartHostPool = new LruCache<CachedFlowchartHost>(220);

// ---------------- Viewport-Center-Outward Progressive Recolor Engine ----------------
export type RecolorMode = "discrete" | "cmap" | "both";

interface AtlasColorTarget {
  el: HTMLElement;
  usesDiscrete: boolean;
  usesCmap: boolean;
  heavy: boolean;
  priorityBias: number; // 0 = floating preview / eager, 1 = atlas grid card
  onRecolor?: (tokens: DerivedPaletteTokens, mode: RecolorMode, gen: number) => void;
}

const atlasColorTargets = new Set<AtlasColorTarget>();
let latestAtlasTokens: DerivedPaletteTokens | null = null;
let recolorGen = 0;
let recolorRafId: number | null = null;

function applyByMode(el: HTMLElement, tokens: DerivedPaletteTokens, mode: RecolorMode): void {
  if (mode === "discrete") applyDiscretePaletteVars(el, tokens);
  else if (mode === "cmap") applyColormapVars(el, tokens);
  else applyPaletteCssVars(el, tokens);
}

export function primeAtlasTokens(tokens: DerivedPaletteTokens): void {
  latestAtlasTokens = tokens;
}

export function isRecolorGenCurrent(gen: number): boolean {
  return gen === recolorGen;
}

/** Synchronize global latest tokens (used immediately by newly mounted cards) and launch a
 *  viewport-center-outward progressive recolor wave across currently mounted cards. */
export function scheduleOutwardRecolor(
  tokens: DerivedPaletteTokens,
  mode: RecolorMode,
  scrollContainer: HTMLElement | null,
): void {
  latestAtlasTokens = tokens;
  recolorGen += 1;
  const myGen = recolorGen;
  if (recolorRafId !== null) {
    cancelAnimationFrame(recolorRafId);
    recolorRafId = null;
  }

  recolorRafId = requestAnimationFrame(() => {
    recolorRafId = null;
    if (myGen !== recolorGen) return;

    const vp = scrollContainer
      ? scrollContainer.getBoundingClientRect()
      : { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight, width: window.innerWidth, height: window.innerHeight };
    const cx = vp.left + vp.width * 0.5;
    const cy = vp.top + vp.height * 0.5;

    const ranked: Array<{ target: AtlasColorTarget; group: number; dist: number }> = [];
    for (const target of atlasColorTargets) {
      if (mode === "discrete" && !target.usesDiscrete) continue;
      if (mode === "cmap" && !target.usesCmap) continue;
      if (!target.el.isConnected) continue;

      if (target.priorityBias === 0) {
        ranked.push({ target, group: 0, dist: 0 });
        continue;
      }
      const r = target.el.getBoundingClientRect();
      const inView = r.bottom > vp.top && r.top < vp.bottom && r.right > vp.left && r.left < vp.right;
      const dx = (r.left + r.right) * 0.5 - cx;
      const dy = (r.top + r.bottom) * 0.5 - cy;
      ranked.push({
        target,
        group: inView ? 1 : 2,
        dist: dx * dx + dy * dy,
      });
    }

    if (ranked.length === 0) return;
    ranked.sort((a, b) => a.group - b.group || a.dist - b.dist);

    let cursor = 0;
    const runSlice = () => {
      recolorRafId = null;
      if (myGen !== recolorGen) return;
      const t0 = typeof performance !== "undefined" ? performance.now() : Date.now();
      let painted = 0;

      while (cursor < ranked.length) {
        const { target } = ranked[cursor];
        cursor += 1;
        if (!target.el.isConnected) continue;
        if (target.onRecolor) {
          target.onRecolor(tokens, mode, myGen);
        } else {
          applyByMode(target.el, tokens, mode);
        }
        painted += 1;
        const dt = (typeof performance !== "undefined" ? performance.now() : Date.now()) - t0;
        if (painted >= 6 || dt > 4.5) break;
      }

      if (cursor < ranked.length && myGen === recolorGen) {
        recolorRafId = requestAnimationFrame(runSlice);
      }
    };

    runSlice();
  });
}

// ---------------- Concurrency-Limited Priority Fetch Queue ----------------
const MAX_CONCURRENT_FETCH = 5;
interface FetchJob {
  key: string;
  url: string;
  priority: number;
  resolve: (txt: string) => void;
  aborted: boolean;
  controller?: AbortController;
}

const fetchQueue: FetchJob[] = [];
const inflightByKey = new Map<string, { promise: Promise<string>; refs: number; controller: AbortController }>();
let activeFetches = 0;

function pumpFetchQueue(): void {
  while (activeFetches < MAX_CONCURRENT_FETCH && fetchQueue.length > 0) {
    let bestIdx = -1;
    let bestPrio = -Infinity;
    for (let i = 0; i < fetchQueue.length; i++) {
      const j = fetchQueue[i];
      if (j.aborted) continue;
      if (j.priority > bestPrio) {
        bestPrio = j.priority;
        bestIdx = i;
      }
    }
    if (bestIdx < 0) {
      fetchQueue.length = 0;
      return;
    }
    // Keep background prefetches gentle when user-visible fetches are active
    if (bestPrio < 0 && activeFetches >= 2) return;

    const job = fetchQueue.splice(bestIdx, 1)[0];
    if (job.aborted) continue;

    const existing = inflightByKey.get(job.key);
    if (existing) {
      existing.refs += 1;
      void existing.promise.then(job.resolve);
      continue;
    }

    const controller = new AbortController();
    job.controller = controller;
    activeFetches += 1;

    const promise = fetch(job.url, { signal: controller.signal })
      .then(async (r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return await r.text();
      })
      .catch(() => "")
      .finally(() => {
        activeFetches = Math.max(0, activeFetches - 1);
        inflightByKey.delete(job.key);
        pumpFetchQueue();
      });

    inflightByKey.set(job.key, { promise, refs: 1, controller });
    void promise.then(job.resolve);
  }
}

function enqueueCancellableFetch(
  key: string,
  url: string,
  cache: LruCache<string>,
  priority: number,
  onDone: (txt: string) => void,
): () => void {
  const cached = cache.get(key);
  if (cached !== undefined) {
    onDone(cached);
    return () => {};
  }

  let cancelled = false;
  const job: FetchJob = {
    key,
    url,
    priority,
    aborted: false,
    resolve: (txt) => {
      if (txt) cache.set(key, txt);
      if (!cancelled) onDone(txt);
    },
  };

  fetchQueue.push(job);
  pumpFetchQueue();

  return () => {
    cancelled = true;
    job.aborted = true;
    const idx = fetchQueue.indexOf(job);
    if (idx >= 0) fetchQueue.splice(idx, 1);
    const inf = inflightByKey.get(key);
    if (inf) {
      inf.refs -= 1;
      if (inf.refs <= 0) {
        inf.controller.abort();
        inflightByKey.delete(key);
      }
    }
  };
}

// ---------------- Background Idle Prefetcher ----------------
const queuedPrefetchKeys = new Set<string>();

function scheduleIdle(fn: () => void): void {
  const w = typeof window !== "undefined" ? (window as unknown as { requestIdleCallback?: (cb: () => void, opts?: { timeout: number }) => number }) : null;
  if (w && typeof w.requestIdleCallback === "function") {
    w.requestIdleCallback(fn, { timeout: 300 });
  } else {
    setTimeout(fn, 60);
  }
}

export function prefetchFlowchartTemplates(ids: string[]): void {
  if (!ids.length) return;
  scheduleIdle(() => {
    for (const id of ids) {
      const key = `html:${id}`;
      if (htmlCache.has(key) || queuedPrefetchKeys.has(key)) continue;
      queuedPrefetchKeys.add(key);
      enqueueCancellableFetch(
        key,
        `/api/figures/templates/html/${encodeURIComponent(id)}?v=${TEMPLATE_ASSET_VER}`,
        htmlCache,
        -2,
        (txt) => {
          queuedPrefetchKeys.delete(key);
          if (txt) extractHeadStylesAndBody(key, txt);
        },
      );
    }
  });
}

export function prefetchChartTemplates(ids: string[]): void {
  if (!ids.length) return;
  scheduleIdle(() => {
    for (const id of ids) {
      const key = `svg:${id}`;
      if (svgCache.has(key)) {
        // Also pre-bake its Blob URL if missing & tokens are ready so scroll-down is 0ms instant!
        if (latestAtlasTokens && !chartBlobCache.has(id)) {
          const raw = svgCache.get(key);
          if (raw) {
            const entry = bakeChartBlob(id, raw, latestAtlasTokens);
            chartBlobCache.set(id, entry);
            void decodeImageOffThread(entry.url);
          }
        }
        continue;
      }
      if (queuedPrefetchKeys.has(key)) continue;
      queuedPrefetchKeys.add(key);
      enqueueCancellableFetch(
        key,
        `/api/figures/charts/svg/${encodeURIComponent(id)}?v=${TEMPLATE_ASSET_VER}`,
        svgCache,
        -2,
        (txt) => {
          queuedPrefetchKeys.delete(key);
          if (txt && latestAtlasTokens && !chartBlobCache.has(id)) {
            const entry = bakeChartBlob(id, txt, latestAtlasTokens);
            chartBlobCache.set(id, entry);
            void decodeImageOffThread(entry.url);
          }
        },
      );
    }
  });
}

export async function fetchFlowchartTemplateHtml(templateId: string): Promise<string> {
  const key = `html:${templateId}`;
  const cached = htmlCache.get(key);
  if (cached !== undefined) return cached;
  return await new Promise<string>((resolve) => {
    enqueueCancellableFetch(
      key,
      `/api/figures/templates/html/${encodeURIComponent(templateId)}?v=${TEMPLATE_ASSET_VER}`,
      htmlCache,
      10,
      resolve,
    );
  });
}

export async function fetchChartTemplateSvg(chartId: string): Promise<string> {
  const key = `svg:${chartId}`;
  const cached = svgCache.get(key);
  if (cached !== undefined) return cached;
  return await new Promise<string>((resolve) => {
    enqueueCancellableFetch(
      key,
      `/api/figures/charts/svg/${encodeURIComponent(chartId)}?v=${TEMPLATE_ASSET_VER}`,
      svgCache,
      10,
      resolve,
    );
  });
}

// ---------------- Frame-Budgeted Staggered Mount Queue (Flowchart Shadow DOMs) ----------------
type MountTask = { run: () => void; cancelled: boolean; priority: number };
const mountQueue: MountTask[] = [];
let mountRafId: number | null = null;

function flushMountQueue(): void {
  mountRafId = null;
  const start = typeof performance !== "undefined" ? performance.now() : Date.now();
  let executed = 0;

  while (mountQueue.length > 0 && executed < 3) {
    let bestIdx = -1;
    let bestPrio = -Infinity;
    for (let i = 0; i < mountQueue.length; i++) {
      const t = mountQueue[i];
      if (t.cancelled) continue;
      if (t.priority > bestPrio) {
        bestPrio = t.priority;
        bestIdx = i;
      }
    }
    if (bestIdx < 0) {
      mountQueue.length = 0;
      return;
    }
    const task = mountQueue.splice(bestIdx, 1)[0];
    if (task.cancelled) continue;
    task.run();
    executed += 1;
    const elapsed = (typeof performance !== "undefined" ? performance.now() : Date.now()) - start;
    if (elapsed > 6.5) break;
  }

  if (mountQueue.some((t) => !t.cancelled)) {
    mountRafId = requestAnimationFrame(flushMountQueue);
  } else {
    mountQueue.length = 0;
  }
}

function scheduleHeavyMount(run: () => void, priority = 1): () => void {
  const task: MountTask = { run, cancelled: false, priority };
  mountQueue.push(task);
  if (mountRafId === null) {
    mountRafId = requestAnimationFrame(flushMountQueue);
  }
  return () => {
    task.cancelled = true;
  };
}

// ---------------- HTML Style Extraction (cached by templateId) ----------------
const PALETTE_VAR_RE =
  /^--(c[1-8](?:-(?:tint|soft|ink|solid|light|mid|dark))?|cmap-[a-z0-9_-]+|canvas-bg|ink-[a-z0-9_-]+|wire-stroke|grid-line)$/i;
const parsedHtmlCache = new LruCache<{ styles: string; body: string; usesDiscrete: boolean; usesCmap: boolean }>(420);

const MATH_DELIM_RE = /\\\(([\s\S]*?)\\\)|\$\$([\s\S]*?)\$\$|\\\[([\s\S]*?)\\\]/g;

function decodeBasicHtmlEntities(expr: string): string {
  return expr
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&amp;/g, "&")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

/** Pre-render KaTeX math (`\(...\)`, `$$...$$`, `\[...\]`) in template HTML bodies because
 *  `<script>` auto-render tags do not execute when mounted inside Shadow DOM via innerHTML. */
function renderKatexInTemplateBody(rawBody: string): { html: string; hasKatex: boolean } {
  // Always strip inert <script> tags so auto-render delimiter strings inside JS are never touched
  const stripped = rawBody.replace(/<script\b[\s\S]*?<\/script>/gi, "");
  if (!stripped.includes("\\(") && !stripped.includes("$$") && !stripped.includes("\\[")) {
    return { html: stripped, hasKatex: stripped.includes('class="katex') };
  }
  let renderedAny = false;
  const html = stripped.replace(MATH_DELIM_RE, (full, inlineExpr, dollarExpr, bracketExpr) => {
    const expr = inlineExpr !== undefined ? inlineExpr : dollarExpr !== undefined ? dollarExpr : bracketExpr;
    const displayMode = inlineExpr === undefined;
    try {
      renderedAny = true;
      return katex.renderToString(decodeBasicHtmlEntities(expr), {
        displayMode,
        output: "html",
        throwOnError: false,
        strict: false,
      });
    } catch {
      return full;
    }
  });
  return { html, hasKatex: renderedAny || html.includes('class="katex') };
}

function extractHeadStylesAndBody(
  cacheKey: string,
  rawHtml: string,
): { styles: string; body: string; usesDiscrete: boolean; usesCmap: boolean } {
  const hit = parsedHtmlCache.get(cacheKey);
  if (hit) return hit;

  const styleMatches = Array.from(rawHtml.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)).map((m) => m[1]);
  const linkMatches = Array.from(rawHtml.matchAll(/<link\b[^>]*rel=["']stylesheet["'][^>]*>/gi)).map((m) => m[0]);
  const bodyM = /<body\b[^>]*>([\s\S]*?)<\/body>/i.exec(rawHtml);
  const rawBody = bodyM ? bodyM[1] : rawHtml;
  const { html: body, hasKatex } = renderKatexInTemplateBody(rawBody);
  if (hasKatex && !linkMatches.some((l) => /katex\.min\.css/i.test(l))) {
    linkMatches.push('<link rel="stylesheet" href="/api/figures/html-assets/katex/katex.min.css">');
  }

  const cleanedStyles = styleMatches
    .join("\n")
    // Strip CSS comments first so comments before `:root` or `--cN:` never block palette token stripping
    .replace(/\/\*[\s\S]*?\*\//g, "")
    // Strip palette variable declarations from ANY CSS block (:root, .fig, body, etc.) so live :host tokens always win
    .replace(/([^{}@]+)\{([^{}]*)\}/g, (_m, sel: string, decls: string) => {
      const kept = decls
        .split(";")
        .map((s) => s.trim())
        .filter((decl) => {
          if (!decl) return false;
          const prop = decl.split(":")[0]?.trim() || "";
          return !PALETTE_VAR_RE.test(prop);
        });
      const trimmedSel = sel.trim();
      if (/^:root$/i.test(trimmedSel)) {
        return kept.length ? `:host { ${kept.join("; ")}; }` : "";
      }
      return kept.length ? `${sel}{ ${kept.join("; ")}; }` : "";
    });

  const rewrittenStyles = cleanedStyles
    .replace(/\bhtml\s*,\s*body\b/gi, ":host, .nma-tpl-wrap")
    .replace(/(^|[}\s,])html(?=\s*[{,])/gim, "$1:host")
    .replace(/(^|[}\s,])body(?=\s*[{,])/gim, "$1.nma-tpl-wrap");

  const combined = rewrittenStyles + "\n" + body;
  const usesDiscrete = /var\(--(?:c[1-6]|accent|soft|line|badge)/i.test(combined);
  const usesCmap = /var\(--cmap-/i.test(combined);

  const result = {
    styles: `${linkMatches.join("\n")}<style>
      ${rewrittenStyles}
      :host {
        display: block !important;
        width: 100% !important;
        height: 100% !important;
        min-height: 0 !important;
        min-width: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
      }
      .nma-tpl-wrap {
        display: block !important;
        position: relative !important;
        min-height: 0 !important;
        min-width: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        transform-origin: top left !important;
        background: var(--canvas-bg, #ffffff);
        box-sizing: border-box !important;
      }
      .nma-tpl-wrap > .fig {
        margin: 0 !important;
      }
    </style>`,
    body,
    usesDiscrete,
    usesCmap,
  };

  parsedHtmlCache.set(cacheKey, result);
  return result;
}

function positionFlowchartWrap(wrapEl: HTMLDivElement, bw: number, bh: number, natW: number, natH: number): void {
  const pad = 6;
  const availW = Math.max(40, bw - pad * 2);
  const availH = Math.max(40, bh - pad * 2);
  const scale = Math.min(availW / natW, availH / natH);
  const dx = Math.max(0, (bw - natW * scale) / 2);
  const dy = Math.max(0, (bh - natH * scale) / 2);
  wrapEl.style.width = `${natW}px`;
  wrapEl.style.height = `${natH}px`;
  wrapEl.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) scale(${scale.toFixed(4)})`;
}

// ---------------- Flowchart Shadow DOM Stage (With Detached DOM Node Pool) ----------------
interface FlowchartHtmlStageProps {
  templateId: string;
  widthPx?: number;
  heightPx?: number;
  tokens?: DerivedPaletteTokens;
  eager?: boolean;
  deferLoad?: boolean;
  stageWidth?: number;
  stageHeight?: number;
}

export const FlowchartHtmlStage: React.FC<FlowchartHtmlStageProps> = React.memo(
  ({ templateId, widthPx = 720, heightPx = 420, tokens, eager = false, deferLoad = false, stageWidth, stageHeight }) => {
    const hostWrapRef = useRef<HTMLDivElement>(null);
    const slotRef = useRef<HTMLDivElement>(null);
    const skelRef = useRef<HTMLDivElement>(null);
    const activeWrapRef = useRef<HTMLDivElement | null>(null);
    const colorTargetRef = useRef<AtlasColorTarget | null>(null);
    const cacheKey = `html:${templateId}`;

    const pooledOnInit = !eager ? flowchartHostPool.get(templateId) : undefined;
    const [html, setHtml] = useState<string>(() => (pooledOnInit ? "__POOLED__" : htmlCache.get(cacheKey) || ""));
    const [measuredBox, setMeasuredBox] = useState<{ w: number; h: number }>({
      w: stageWidth || 0,
      h: stageHeight || 0,
    });
    const natRef = useRef<{ w: number; h: number }>({
      w: pooledOnInit ? pooledOnInit.naturalW : Math.max(240, widthPx || 720),
      h: pooledOnInit ? pooledOnInit.naturalH : Math.max(160, heightPx || 420),
    });

    const boxW = stageWidth && stageWidth > 10 ? stageWidth : measuredBox.w;
    const boxH = stageHeight && stageHeight > 10 ? stageHeight : measuredBox.h;
    const boxSizeRef = useRef<{ w: number; h: number }>({ w: boxW, h: boxH });
    boxSizeRef.current = { w: boxW, h: boxH };

    // Register isolated stage in outward-recolor registry (uses calm-first diagram slot order)
    useEffect(() => {
      const el = hostWrapRef.current;
      if (!el) return;
      if (tokens) {
        applyPaletteCssVars(el, toDiagramPaletteTokens(tokens));
        return;
      }
      if (latestAtlasTokens) {
        applyPaletteCssVars(el, toDiagramPaletteTokens(latestAtlasTokens));
      }
      const target: AtlasColorTarget = {
        el,
        usesDiscrete: pooledOnInit ? pooledOnInit.usesDiscrete : true,
        usesCmap: pooledOnInit ? pooledOnInit.usesCmap : false,
        heavy: false,
        priorityBias: eager ? 0 : 1,
        onRecolor: (nextTokens, mode) => {
          applyByMode(el, toDiagramPaletteTokens(nextTokens), mode);
        },
      };
      colorTargetRef.current = target;
      atlasColorTargets.add(target);
      return () => {
        atlasColorTargets.delete(target);
        colorTargetRef.current = null;
      };
    }, [tokens, eager, templateId]);

    // Fetch HTML (only if not already pooled or cached)
    useEffect(() => {
      if (!eager && flowchartHostPool.has(templateId)) {
        setHtml("__POOLED__");
        return;
      }
      const cached = htmlCache.get(cacheKey);
      if (cached !== undefined) {
        setHtml(cached);
        return;
      }
      setHtml("");
      if (!eager && deferLoad) return;
      return enqueueCancellableFetch(
        cacheKey,
        `/api/figures/templates/html/${encodeURIComponent(templateId)}?v=${TEMPLATE_ASSET_VER}`,
        htmlCache,
        eager ? 10 : 3,
        (txt) => {
          if (txt) setHtml(txt);
        },
      );
    }, [cacheKey, templateId, eager, deferLoad]);

    // Attach per-card ResizeObserver only for standalone/floating stages
    useEffect(() => {
      if (stageWidth && stageHeight) return;
      const el = hostWrapRef.current;
      if (!el) return;
      const measure = () => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 10 && rect.height > 10) {
          setMeasuredBox({ w: rect.width, h: rect.height });
        }
      };
      measure();
      if (typeof ResizeObserver === "undefined") return;
      const ro = new ResizeObserver(measure);
      ro.observe(el);
      return () => ro.disconnect();
    }, [stageWidth, stageHeight]);

    // Synchronously re-attach pooled Shadow DOM (0ms!) OR build via staggered mount queue
    useLayoutEffect(() => {
      const slot = slotRef.current;
      if (!slot) return;

      const hideSkeleton = () => {
        if (skelRef.current) skelRef.current.style.display = "none";
      };
      const showSkeleton = () => {
        if (skelRef.current) skelRef.current.style.display = "flex";
      };

      // Fast path 1: Pooled live Shadow DOM node -> synchronous 0ms re-attach!
      if (!eager) {
        const pooled = flowchartHostPool.get(templateId);
        if (pooled) {
          slot.replaceChildren(pooled.hostEl);
          activeWrapRef.current = pooled.wrapEl;
          natRef.current = { w: pooled.naturalW, h: pooled.naturalH };
          if (colorTargetRef.current) {
            colorTargetRef.current.usesDiscrete = pooled.usesDiscrete;
            colorTargetRef.current.usesCmap = pooled.usesCmap;
          }
          if (!tokens && latestAtlasTokens && hostWrapRef.current) {
            applyPaletteCssVars(hostWrapRef.current, toDiagramPaletteTokens(latestAtlasTokens));
          }
          const bw = boxSizeRef.current.w || hostWrapRef.current?.clientWidth || 320;
          const bh = boxSizeRef.current.h || hostWrapRef.current?.clientHeight || 200;
          positionFlowchartWrap(pooled.wrapEl, bw, bh, pooled.naturalW, pooled.naturalH);
          hideSkeleton();
          return () => {
            // Detach cleanly back to pool without destroying Shadow DOM
            if (pooled.hostEl.parentElement === slot) {
              slot.removeChild(pooled.hostEl);
            }
          };
        }
      }

      if (!html || html === "__POOLED__") {
        slot.replaceChildren();
        activeWrapRef.current = null;
        showSkeleton();
        return;
      }

      const initW = Math.max(240, widthPx || 720);
      const initH = Math.max(160, heightPx || 420);

      const doMount = () => {
        if (!slotRef.current) return;
        const { styles, body, usesDiscrete, usesCmap } = extractHeadStylesAndBody(cacheKey, html);
        const hostEl = document.createElement("div");
        hostEl.style.width = "100%";
        hostEl.style.height = "100%";
        hostEl.style.pointerEvents = "none";
        const root = hostEl.attachShadow({ mode: "open" });

        if (colorTargetRef.current) {
          colorTargetRef.current.usesDiscrete = usesDiscrete;
          colorTargetRef.current.usesCmap = usesCmap;
          colorTargetRef.current.heavy = html.length > 80_000;
        }
        if (!tokens && latestAtlasTokens && hostWrapRef.current) {
          applyPaletteCssVars(hostWrapRef.current, toDiagramPaletteTokens(latestAtlasTokens));
        }

        root.innerHTML = `${styles}<div class="nma-tpl-wrap">${body}</div>`;
        const wrapEl = root.querySelector(".nma-tpl-wrap") as HTMLDivElement;
        const bw = boxSizeRef.current.w || hostWrapRef.current?.clientWidth || 320;
        const bh = boxSizeRef.current.h || hostWrapRef.current?.clientHeight || 200;
        if (wrapEl) {
          positionFlowchartWrap(wrapEl, bw, bh, initW, initH);
          activeWrapRef.current = wrapEl;
        }

        slotRef.current.replaceChildren(hostEl);
        hideSkeleton();

        let pooledEntry: CachedFlowchartHost | null = null;
        if (!eager && wrapEl) {
          pooledEntry = {
            hostEl,
            wrapEl,
            usesDiscrete,
            usesCmap,
            naturalW: initW,
            naturalH: initH,
          };
          flowchartHostPool.set(templateId, pooledEntry);
        }

        if (wrapEl) {
          requestAnimationFrame(() => {
            const inner = (root.querySelector(".fig") || wrapEl.firstElementChild) as HTMLElement | null;
            const iw = inner ? Math.max(inner.offsetWidth || 0, inner.scrollWidth || 0) || initW : initW;
            const ih = inner ? Math.max(inner.offsetHeight || 0, inner.scrollHeight || 0) || initH : initH;
            if (iw >= 200 && ih >= 120 && (Math.abs(iw - natRef.current.w) > 4 || Math.abs(ih - natRef.current.h) > 4)) {
              natRef.current = { w: iw, h: ih };
              if (pooledEntry) {
                pooledEntry.naturalW = iw;
                pooledEntry.naturalH = ih;
              }
              const cw = hostWrapRef.current?.clientWidth || bw;
              const ch = hostWrapRef.current?.clientHeight || bh;
              positionFlowchartWrap(wrapEl, cw, ch, iw, ih);
            }
          });
        }
      };

      if (eager) {
        doMount();
        return;
      }
      return scheduleHeavyMount(doMount, 1);
    }, [html, cacheKey, templateId, widthPx, heightPx, eager]);

    // Update scale when box resizes
    useEffect(() => {
      const wrap = activeWrapRef.current;
      if (!wrap || boxW <= 0 || boxH <= 0) return;
      positionFlowchartWrap(wrap, boxW, boxH, natRef.current.w, natRef.current.h);
    }, [boxW, boxH]);

    return (
      <div
        ref={hostWrapRef}
        style={{
          position: "relative",
          width: "100%",
          height: "100%",
          overflow: "hidden",
          contain: "strict",
          background: "var(--canvas-bg, #ffffff)",
        }}
      >
        <div ref={slotRef} style={{ width: "100%", height: "100%", pointerEvents: "none" }} />
        <div
          ref={skelRef}
          className="atlas-stage-skeleton"
          aria-hidden="true"
          style={{ display: pooledOnInit ? "none" : "flex" }}
        >
          <div className="sk-bar sk-title" />
          <div className="sk-grid">
            <div className="sk-box" />
            <div className="sk-box" />
            <div className="sk-box" />
          </div>
        </div>
      </div>
    );
  },
);

// ---------------- Real Matplotlib SVG Chart Stage (Off-Thread Decoded Blob <img>) ----------------
interface ChartSvgStageProps {
  chartId: string;
  scope?: "live" | "cmap" | "locked";
  tokens?: DerivedPaletteTokens;
  eager?: boolean;
  deferLoad?: boolean;
}

export const ChartSvgStage: React.FC<ChartSvgStageProps> = React.memo(
  ({ chartId, scope, tokens, eager = false, deferLoad = false }) => {
    const wrapRef = useRef<HTMLDivElement>(null);
    const imgRef = useRef<HTMLImageElement>(null);
    const skelRef = useRef<HTMLDivElement>(null);
    const colorTargetRef = useRef<AtlasColorTarget | null>(null);
    const displayedBlobUrlRef = useRef<string>("");
    const cacheKey = `svg:${chartId}`;

    const initialBlob = !tokens ? chartBlobCache.get(chartId) : undefined;
    const [rawSvg, setRawSvg] = useState<string>(() => svgCache.get(cacheKey) || "");
    const [imgSrc, setImgSrc] = useState<string>(() => initialBlob?.url || "");
    const [ready, setReady] = useState<boolean>(() => Boolean(initialBlob?.url));

    // Keep an explicit ref-count hold on whichever Blob URL this mounted <img> displays
    // so LRU eviction or concurrent floating-preview/card recolors can NEVER revoke a live image!
    const commitDisplayedBlob = (url: string) => {
      if (displayedBlobUrlRef.current !== url) {
        const prev = displayedBlobUrlRef.current;
        if (url) retainBlobUrl(url);
        displayedBlobUrlRef.current = url;
        if (prev) releaseBlobUrl(prev);
      }
      if (imgRef.current && imgRef.current.src !== url) {
        imgRef.current.src = url;
      }
      setImgSrc(url);
      setReady(Boolean(url));
      if (url && skelRef.current) skelRef.current.style.display = "none";
    };

    // Retain initial cached blob on mount and release on unmount
    useEffect(() => {
      if (initialBlob?.url && displayedBlobUrlRef.current !== initialBlob.url) {
        const prev = displayedBlobUrlRef.current;
        retainBlobUrl(initialBlob.url);
        displayedBlobUrlRef.current = initialBlob.url;
        if (prev) releaseBlobUrl(prev);
      }
      return () => {
        if (displayedBlobUrlRef.current) {
          releaseBlobUrl(displayedBlobUrlRef.current);
          displayedBlobUrlRef.current = "";
        }
      };
    }, []);

    // Synchronously swap blob URL with off-thread decode (zero blank flicker, zero main-thread SVG recalc!)
    const applyColoredBlob = (svgText: string, effTokens: DerivedPaletteTokens, genCheck?: number) => {
      const existing = !tokens ? chartBlobCache.get(chartId) : undefined;
      if (existing && isBlobEntryFresh(existing, effTokens)) {
        if (colorTargetRef.current) {
          colorTargetRef.current.usesDiscrete = existing.usesDiscrete;
          colorTargetRef.current.usesCmap = existing.usesCmap;
        }
        commitDisplayedBlob(existing.url);
        return;
      }

      const { discreteKey, cmapKey } = tokenKeys(effTokens);
      const bakeKey = !tokens ? `${chartId}|${discreteKey}|${cmapKey}` : "";
      let shared = bakeKey ? inflightChartBakes.get(bakeKey) : undefined;
      let entry: ChartBlobEntry;
      let decodePromise: Promise<void>;

      if (shared) {
        entry = shared.entry;
        decodePromise = shared.promise;
      } else {
        entry = bakeChartBlob(chartId, svgText, effTokens);
        decodePromise = decodeImageOffThread(entry.url);
        if (bakeKey) {
          const created = { entry, promise: decodePromise };
          shared = created;
          inflightChartBakes.set(bakeKey, created);
          // Transfer the bake's initial ref to the shared in-flight entry and release once settled
          void decodePromise.finally(() => {
            if (inflightChartBakes.get(bakeKey) === created) {
              inflightChartBakes.delete(bakeKey);
            }
            releaseBlobUrl(entry.url);
          });
        }
      }

      // Hold a transient reference until this caller finishes decoding/committing
      retainBlobUrl(entry.url);
      if (colorTargetRef.current) {
        colorTargetRef.current.usesDiscrete = entry.usesDiscrete;
        colorTargetRef.current.usesCmap = entry.usesCmap;
      }

      void decodePromise.then(() => {
        try {
          if (genCheck !== undefined && !isRecolorGenCurrent(genCheck)) {
            return;
          }
          if (!tokens) {
            storeInChartBlobCache(chartId, entry);
          }
          if (!wrapRef.current?.isConnected) {
            return;
          }
          commitDisplayedBlob(entry.url);
        } finally {
          releaseBlobUrl(entry.url);
          // Private bake (no bakeKey) has no shared .finally(), so drop its initial bake ref here
          if (!bakeKey) releaseBlobUrl(entry.url);
        }
      });
    };

    // Register target in viewport-center-outward progressive recolor engine
    useEffect(() => {
      const el = wrapRef.current;
      if (!el) return;
      if (tokens) {
        applyPaletteCssVars(el, tokens);
        return;
      }
      if (latestAtlasTokens) {
        applyPaletteCssVars(el, latestAtlasTokens);
      }
      const meta = svgCache.has(cacheKey) ? getSvgMeta(cacheKey, svgCache.get(cacheKey)!) : null;
      const target: AtlasColorTarget = {
        el,
        usesDiscrete: meta ? meta.usesDiscrete : scope !== "locked" && scope !== "cmap",
        usesCmap: meta ? meta.usesCmap : scope === "cmap",
        heavy: false,
        priorityBias: eager ? 0 : 1,
        onRecolor: (nextTokens, mode, gen) => {
          // Keep host CSS vars synced (e.g. for inspection/tests) while swapping decoded SVG Blob off-thread
          applyByMode(el, nextTokens, mode);
          const curRaw = svgCache.get(cacheKey);
          if (curRaw) {
            applyColoredBlob(curRaw, nextTokens, gen);
          }
        },
      };
      colorTargetRef.current = target;
      atlasColorTargets.add(target);
      return () => {
        atlasColorTargets.delete(target);
        colorTargetRef.current = null;
      };
    }, [tokens, eager, scope, chartId, cacheKey]);

    // Fetch raw SVG (never stalls if cached or prefetched!)
    useEffect(() => {
      const cached = svgCache.get(cacheKey);
      if (cached !== undefined) {
        setRawSvg(cached);
        return;
      }
      if (!eager && deferLoad) return;
      return enqueueCancellableFetch(
        cacheKey,
        `/api/figures/charts/svg/${encodeURIComponent(chartId)}?v=${TEMPLATE_ASSET_VER}`,
        svgCache,
        eager ? 10 : 3,
        (txt) => {
          if (txt) setRawSvg(txt);
        },
      );
    }, [cacheKey, chartId, eager, deferLoad]);

    // Bake colored SVG Blob whenever rawSvg or explicit tokens change
    useEffect(() => {
      if (!rawSvg) return;
      const effTokens = tokens || latestAtlasTokens;
      if (!effTokens) return;
      applyColoredBlob(rawSvg, effTokens);
    }, [rawSvg, tokens, chartId]);

    return (
      <div
        ref={wrapRef}
        data-chart-id={chartId}
        style={{
          position: "relative",
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
          contain: "strict",
          background: "var(--canvas-bg, #ffffff)",
          padding: 4,
          boxSizing: "border-box",
        }}
      >
        <img
          ref={imgRef}
          src={imgSrc || undefined}
          alt=""
          decoding="async"
          draggable={false}
          onLoad={() => {
            setReady(true);
            if (skelRef.current) skelRef.current.style.display = "none";
          }}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "contain",
            display: imgSrc ? "block" : "none",
            pointerEvents: "none",
            userSelect: "none",
          }}
        />
        <div
          ref={skelRef}
          className="atlas-stage-skeleton"
          aria-hidden="true"
          style={{ display: ready ? "none" : "flex" }}
        >
          <div className="sk-chart-bars">
            <span style={{ height: "42%" }} />
            <span style={{ height: "76%" }} />
            <span style={{ height: "58%" }} />
            <span style={{ height: "88%" }} />
            <span style={{ height: "64%" }} />
          </div>
        </div>
      </div>
    );
  },
);
