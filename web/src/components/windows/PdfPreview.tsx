import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/TextLayer.css";

pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();

const PAGE_RATIO = 297 / 210;

export default function PdfPreview({ url, title }: { url: string; title: string }) {
  const host = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  const [page, setPage] = useState(1);
  const [count, setCount] = useState(0);
  const [browserMode, setBrowserMode] = useState(false);
  const [rendered, setRendered] = useState<Set<number>>(() => new Set([1]));
  const [loadError, setLoadError] = useState(false);

  const pageHeight = useMemo(() => Math.max(260, Math.round(width * PAGE_RATIO)), [width]);

  useLayoutEffect(() => {
    const el = host.current;
    if (!el) return;
    const update = () => setWidth(Math.max(160, el.clientWidth - 24));
    update();
    const observer = new ResizeObserver(update);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  /* Keep only pages near the viewport mounted; a 25-page paper otherwise keeps ~25 canvases in memory. */
  useEffect(() => {
    if (browserMode || !count || !host.current) return;
    const root = host.current;
    const nodes = Array.from(root.querySelectorAll<HTMLElement>(".pdf-page-shell"));
    if (!nodes.length) return;
    if (typeof IntersectionObserver === "undefined") {
      setRendered(new Set(Array.from({ length: count }, (_, i) => i + 1)));
      return;
    }
    const near = new IntersectionObserver((entries) => {
      setRendered((prev) => {
        const next = new Set(prev);
        let changed = false;
        for (const entry of entries) {
          const n = Number((entry.target as HTMLElement).dataset.docPage || 0);
          if (!n) continue;
          if (entry.isIntersecting && !next.has(n)) {
            next.add(n);
            changed = true;
          } else if (!entry.isIntersecting && next.has(n) && next.size > 1) {
            next.delete(n);
            changed = true;
          }
        }
        return changed ? next : prev;
      });
    }, { root, rootMargin: "700px 0px", threshold: 0 });
    for (const node of nodes) near.observe(node);
    return () => near.disconnect();
  }, [browserMode, count]);

  const pageRef = useRef(page);
  pageRef.current = page;

  /* Track the page crossing the middle of the viewport for page numbers and text-selection loc. */
  useEffect(() => {
    const root = host.current;
    if (browserMode || !count || !root) return;
    let frame = 0;
    const measure = () => {
      frame = 0;
      const rootRect = root.getBoundingClientRect();
      const middle = rootRect.top + rootRect.height / 2;
      let best = pageRef.current;      let bestDistance = Number.POSITIVE_INFINITY;
      for (const node of Array.from(root.querySelectorAll<HTMLElement>(".pdf-page-shell"))) {
        const rect = node.getBoundingClientRect();
        const distance = Math.abs(rect.top + rect.height / 2 - middle);
        if (distance < bestDistance) {
          bestDistance = distance;
          best = Number(node.dataset.docPage || 0) || best;
        }
      }
      if (best && best !== pageRef.current) setPage(best);
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(measure);
    };
    root.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      root.removeEventListener("scroll", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [browserMode, count]);

  const go = useCallback((next: number) => {
    const target = Math.min(Math.max(1, count), Math.max(1, next));
    setPage(target);
    setRendered((prev) => {
      const result = new Set(prev);
      for (const n of [target - 1, target, target + 1]) if (n >= 1 && (!count || n <= count)) result.add(n);
      return result;
    });
    const root = host.current;
    const el = root?.querySelector<HTMLElement>(`.pdf-page-shell[data-doc-page="${target}"]`);
    if (!root || !el) return;
    const offset = el.getBoundingClientRect().top - root.getBoundingClientRect().top + root.scrollTop - 8;
    root.scrollTo({ top: Math.max(0, offset), behavior: "smooth" });
  }, [count]);

  const pages = useMemo(() => Array.from({ length: count }, (_, i) => i + 1), [count]);

  return <div className="pdf-reader">
    <div className="preview-controls">
      {!browserMode && <>
        <button className="btn btn-sm" disabled={page <= 1} onClick={() => go(page - 1)}>上一页</button>
        <span>第 {page} / {count || "…"} 页</span>
        <button className="btn btn-sm" disabled={!count || page >= count} onClick={() => go(page + 1)}>下一页</button>
      </>}
      <span className="muted pdf-mode-note">{browserMode ? "浏览器内置预览" : "文本选择模式 · 连续多页"}</span>
      <button className="btn btn-sm" onClick={() => setBrowserMode(v => !v)}>
        {browserMode ? "切换文本选择模式" : "切换浏览器预览"}
      </button>
    </div>
    <div className="pdf-page-host" ref={host} data-doc-page={page}>
      {browserMode ? <iframe className="file-pdf-frame" title={title} src={url + "#page=" + page} /> :
        <Document file={url} loading="正在读取论文…"
          onLoadSuccess={({ numPages }) => { setLoadError(false); setCount(numPages); setRendered(new Set([1])); }}
          onLoadError={() => { setLoadError(true); setBrowserMode(true); }}
          error="无法打开此 PDF，可下载后查看。">
          {!loadError && pages.map((n) => <div className="pdf-page-shell" key={n} data-doc-page={n}
            style={width > 0 ? { width, height: rendered.has(n) ? undefined : pageHeight } : undefined}>
            {rendered.has(n) && width > 0
              ? <Page width={width} pageNumber={n} renderAnnotationLayer={false} renderTextLayer
                  loading="正在绘制页面…" onRenderError={() => setBrowserMode(true)} />
              : <div className="pdf-page-placeholder" style={width > 0 ? { height: pageHeight } : undefined}>第 {n} 页</div>}
          </div>)}
        </Document>}
    </div>
  </div>;
}
