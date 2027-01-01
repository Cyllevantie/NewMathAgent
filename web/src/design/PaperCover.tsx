import { useEffect, useRef, useState } from "react";
import { fetchWorkspaceDocuments, workspaceDocumentRawUrl } from "../api/client";
import { paperCoverSources } from "../lib/finalPaper";
import type { WorkItem } from "../types/studio";

interface Cover {
  url: string;
  image: string;
  pages: number;
}

// Keep only the flattened first pages in memory. A filter change shouldn't
// require reloading every PDF, or keep a worker and a PDF open per card.
const covers = new Map<string, Cover>();
const pending = new Set<() => void>();
let rendering = 0;

function runNext() {
  const next = pending.values().next().value;
  if (!next || rendering >= 2) return;
  pending.delete(next);
  next();
}

async function firstPage(url: string, signal: AbortSignal): Promise<Cover> {
  const { pdfjs } = await import("../lib/pdf");
  signal.throwIfAborted();
  const task = pdfjs.getDocument({
    url, disableAutoFetch: true, disableStream: true, rangeChunkSize: 256 * 1024, isEvalSupported: false,
  });
  let renderTask: { cancel(): void; promise: Promise<unknown> } | null = null;
  let canvas: HTMLCanvasElement | null = null;
  const onAbort = () => {
    try { renderTask?.cancel(); } catch { /* ignore */ }
    void task.destroy().catch(() => {});
  };
  signal.addEventListener("abort", onAbort, { once: true });
  try {
    const pdf = await task.promise;
    signal.throwIfAborted();
    const page = await pdf.getPage(1);
    signal.throwIfAborted();
    const size = page.getViewport({ scale: 1 });
    const viewport = page.getViewport({ scale: Math.min(560 / size.width, 800 / size.height) });
    canvas = document.createElement("canvas");
    canvas.width = Math.ceil(viewport.width);
    canvas.height = Math.ceil(viewport.height);
    renderTask = page.render({ canvas, viewport });
    await renderTask.promise;
    signal.throwIfAborted();
    const webp = canvas.toDataURL("image/webp", 0.85);
    const image = webp.startsWith("data:image/webp") ? webp : canvas.toDataURL("image/jpeg", 0.85);
    return { url, image, pages: pdf.numPages };
  } finally {
    signal.removeEventListener("abort", onAbort);
    if (canvas) {
      canvas.width = 0;
      canvas.height = 0;
    }
    // Let the current PDF.js operation settle before terminating its worker.
    await task.destroy().catch(() => {});
  }
}

async function loadCover(id: string, signal: AbortSignal) {
  const { documents } = await fetchWorkspaceDocuments(id, signal);
  const sources = paperCoverSources(documents.filter((doc) => doc.size_bytes > 0)
    .map((doc) => ({ ...doc, artifactPath: doc.rel_path })));
  for (const source of sources) {
    const url = workspaceDocumentRawUrl(id, source.rel_path, { version: source.version || source.mtime });
    const prior = covers.get(id);
    if (prior?.url === url) return prior;
    try {
      const cover = await firstPage(url, signal);
      signal.throwIfAborted();
      covers.delete(id);
      covers.set(id, cover);
      if (covers.size > 32) covers.delete(covers.keys().next().value!);
      return cover;
    } catch (error) {
      // A publication may be replaced while the card is visible. Try main.pdf.
      if (signal.aborted || source === sources.at(-1)) throw error;
    }
  }
  covers.delete(id);
  return null;
}

export function PaperCover({ work, leaving = false }: { work: WorkItem; leaving?: boolean }) {
  const { id, isDemo, currentStage, status } = work;
  const sheet = useRef<HTMLSpanElement>(null);
  const [visible, setVisible] = useState(false);
  const [cover, setCover] = useState<Cover | "loading" | "error" | null>(() =>
    isDemo ? null : covers.get(id) ?? "loading",
  );
  const source = paperCoverSources(work.files)[0];

  useEffect(() => {
    if (!sheet.current || isDemo || leaving) return;
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting), { rootMargin: "140px" });
    observer.observe(sheet.current);
    return () => observer.disconnect();
  }, [isDemo, leaving]);

  useEffect(() => {
    if (leaving) {
      // Keep the last frame visible during the exit, without querying a deleted workspace.
      covers.delete(id);
      return;
    }
    if (!visible || isDemo) return;
    const controller = new AbortController();
    const { signal } = controller;
    let timer = 0;
    const refresh = () => {
      pending.add(start);
      runNext();
    };
    const start = async () => {
      rendering++;
      try {
        const next = await loadCover(id, signal);
        if (!signal.aborted) setCover(next);
      } catch {
        if (!signal.aborted) setCover((prev) => (prev && typeof prev === "object" ? prev : "error"));
      } finally {
        rendering--;
        runNext();
        if (!signal.aborted && currentStage === "U5" && status === "running") {
          timer = window.setTimeout(refresh, 20000);
        }
      }
    };
    refresh();
    return () => {
      pending.delete(start);
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [id, visible, isDemo, leaving, currentStage, status, source?.artifactPath, source?.version]);

  return (
    <span ref={sheet} className="folder-sheet folder-cover" aria-busy={cover === "loading"}>
      {cover === null && <span className="paper-abstract">摘　要</span>}
      {cover === "error" && <span className="paper-abstract"><small>首页暂时无法预览</small></span>}
      {cover && typeof cover === "object" && (
        <img className="paper-first-page" src={cover.image} alt={`论文首页，共 ${cover.pages} 页`} draggable={false} />
      )}
    </span>
  );
}
